# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Unit tests for diag_ws.py (needs numpy, scipy and the pinned within_song.py and
repeat_links.py that gate_diag.py fetches)."""
import unittest

import numpy as np

import diag_ws as dg
import repeat_links as rl
import within_song as ws


def rank_deficient_bird():
    """Syllable d is sung once per song, always first: its occurrence and position columns are
    constant, so the per-syllable design matrix is rank deficient."""
    rng = np.random.default_rng(5)
    files = []
    for _ in range(80):
        toks = [("d", int(rng.integers(1, 5)))]
        for _ in range(int(rng.integers(4, 9))):
            toks.append(("abc"[int(rng.integers(3))], int(rng.integers(1, 6))))
        files.append(toks)
    return rl.Bird(0, files)


class TestDiag(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = rl.synthetic_bird(np.random.default_rng(7), n_files=400)
        cls.rel = ws.rel_positions(cls.b)
        cls.keys = ws.eligible_keys(cls.b)

    def test_keybank_matches_within_r(self):
        self.assertGreater(len(self.keys), 5)
        r = np.random.default_rng(1).standard_normal(len(self.b.syl))
        got = dg.KeyBank(self.keys).rho(r)
        want = np.array([ws.within_r(r, k) for k in self.keys])
        np.testing.assert_allclose(got, want, rtol=0, atol=1e-10)

    def test_resid_matches_residuals(self):
        cnt = ws.sim_counts(self.b, "C0", np.random.default_rng(2), self.rel)
        R = dg.Resid(self.b, self.rel)
        ns = ws.normal_scores(self.b, cnt)
        for d in (True, False):
            np.testing.assert_allclose(R(ns, d), ws.residuals(self.b, cnt, self.rel, detrend=d),
                                       rtol=0, atol=1e-9)

    def test_resid_rank_deficient(self):
        b = rank_deficient_bird()
        rel = ws.rel_positions(b)
        R = dg.Resid(b, rel)
        ns = ws.normal_scores(b, b.cnt)
        np.testing.assert_allclose(R(ns, True), ws.residuals(b, b.cnt, rel, detrend=True),
                                   rtol=0, atol=1e-9)

    def test_resid_null_reproduces_stage2_draws(self):
        cnt = ws.sim_counts(self.b, "CD", np.random.default_rng(3), self.rel)
        r = ws.residuals(self.b, cnt, self.rel)
        obs1, null1 = ws.test_keys(self.b, r, self.keys, 12, np.random.default_rng(9))
        gid, gsort = ws.perm_groups(self.b)
        bank = dg.KeyBank(self.keys)
        null2 = dg.null_resid(bank, r, gid, gsort, 12, np.random.default_rng(9))
        np.testing.assert_allclose(bank.rho(r), obs1, rtol=0, atol=1e-10)
        np.testing.assert_allclose(null2, null1, rtol=0, atol=1e-10)

    def test_exact_permutation_keeps_song_syllable_multisets(self):
        ns = ws.normal_scores(self.b, self.b.cnt)
        gid, gsort = ws.perm_groups(self.b)
        p = ws.permute(ns, gid, gsort, np.random.default_rng(4))
        for g in np.unique(gid)[:200]:
            m = gid == g
            np.testing.assert_allclose(np.sort(p[m]), np.sort(ns[m]))

    def test_exact_null_shape_and_range(self):
        gid, gsort = ws.perm_groups(self.b)
        bank = dg.KeyBank(self.keys)
        R = dg.Resid(self.b, self.rel)
        ns = ws.normal_scores(self.b, self.b.cnt)
        null = dg.null_exact(bank, R, ns, gid, gsort, 5, np.random.default_rng(6))
        self.assertEqual(null.shape, (5, len(self.keys)))
        fin = null[np.isfinite(null)]
        self.assertTrue(fin.size > 0 and np.all(np.abs(fin) <= 1.0 + 1e-12))

    def test_run_bird_small(self):
        table, per_bird = dg.new_table(), {}
        info = dg.run_bird(self.b, 1, 1, 10, table, per_bird)
        self.assertEqual(info["keys"], len(self.keys))
        S = dg.summarize(table)
        for kind, _, methods in dg.PLAN:
            for m in methods:
                self.assertEqual(S[kind][m]["worlds"], 1)
                self.assertGreater(S[kind][m]["tests"], 0)
        self.assertIn("0", per_bird)
        self.assertEqual(set(per_bird["0"]), {"resid", "resid_nodetrend", "exact"})
        self.assertGreaterEqual(S["CS"]["exact"]["true_tested"], 1)

    def test_tally_counts(self):
        a = dg.new_acc()
        obs = np.array([0.9, 0.0, np.nan])
        null = np.zeros((19, 3))
        null[:, 1] = np.linspace(-1, 1, 19)
        dg.tally(a, obs, null, np.array([2000, 10, 10]), np.array(["true", "off", "off"]))
        self.assertEqual(a["tests"], 2)
        self.assertEqual(a["up05"], 1)
        self.assertEqual(a["true_tested"], 1)
        self.assertEqual(a["true_up05"], 1)
        self.assertEqual(a["tests_big"], 1)
        f = dg.finalize(a)
        self.assertAlmostEqual(f["up05_rate"], 0.5)

    def test_decide_rules(self):
        def acc(worlds, any_, p05, tests, up=0, down=0, true_tested=0, true_up=0, true_flag=0):
            a = dg.new_acc()
            a.update({"worlds": worlds, "any": any_, "p05": p05, "tests": tests, "up05": up,
                      "down05": down, "true_tested": true_tested, "true_up05": true_up,
                      "true_flag": true_flag})
            return dg.finalize(a)

        good = acc(80, 2, 500, 10000)
        bad = acc(80, 39, 2500, 10000, up=600, down=1900)
        S = {"C0": {"resid": bad, "resid_nodetrend": good, "exact": good},
             "CD": {"resid_nodetrend": good, "exact": good},
             "CL": {"resid_nodetrend": good, "exact": good},
             "CW": {"resid_nodetrend": bad, "exact": bad},
             "CS": {"resid_nodetrend": good, "exact": acc(80, 5, 600, 10000, true_tested=200,
                                                          true_up=190, true_flag=10)}}
        d = dg.decide(S, 1, 8)
        self.assertEqual(d["verdict"], "DETREND_LEAK_CONFIRMED")
        self.assertTrue(d["outcomes"]["F2"] and d["outcomes"]["F6"])
        self.assertFalse(d["outcomes"]["F5"] or d["outcomes"]["F7"])
        self.assertNotIn("F8", d["outcomes"])
        S["C0"]["resid_nodetrend"] = bad
        self.assertEqual(dg.decide(S, 1, 8)["verdict"], "EXACT_NULL_FIXES_OTHER_CAUSE")
        S["CL"]["exact"] = bad
        self.assertEqual(dg.decide(S, 1, 8)["verdict"], "EXACT_NULL_NOT_ENOUGH")
        S["C0"]["resid"] = good
        self.assertEqual(dg.decide(S, 1, 8)["verdict"], "NOT_REPRODUCED")
        S["C0"]["resid"] = acc(80, 39, 2500, 10000)
        S["C0"]["resid"]["flags"] = 2453
        self.assertTrue(dg.decide(S, dg.SEED_V1, 8)["outcomes"]["F8"])


if __name__ == "__main__":
    unittest.main()

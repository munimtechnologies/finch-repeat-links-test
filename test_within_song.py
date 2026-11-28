# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Unit tests for within_song.py (stage 2 of the finch repeat-link re-test). Need numpy/scipy."""
import math
import unittest

import numpy as np

import repeat_links as rl
import within_song as ws


def toy_bird():
    """Three songs a b a b (2 informative a->b pairs each) and one song a b (1 pair)."""
    songs = [[("a", 2), ("b", 3), ("a", 1), ("b", 4)],
             [("a", 3), ("b", 2), ("a", 2), ("b", 1)],
             [("a", 1), ("b", 1), ("a", 4), ("b", 5)],
             [("a", 2), ("b", 2)]]
    return rl.Bird(0, songs)


class TestWithinSong(unittest.TestCase):
    def test_rel_positions(self):
        b = rl.Bird(0, [[("a", 1), ("b", 2), ("a", 1), ("b", 3)], [("a", 2)]])
        rel = ws.rel_positions(b)
        self.assertTrue(np.allclose(rel, [0, 1 / 3, 2 / 3, 1, 0]))

    def test_keyw_counts(self):
        b = toy_bird()
        k = ws.KeyW(b, (0, 1, 0))
        self.assertEqual(k.n_all, 7)
        self.assertEqual(k.n, 6)
        self.assertEqual(k.n_songs, 3)
        self.assertFalse(k.eligible())

    def test_within_r_ignores_song_constants(self):
        b = toy_bird()
        k = ws.KeyW(b, (0, 1, 0))
        rng = np.random.default_rng(3)
        r = rng.standard_normal(len(b.syl))
        base = ws.within_r(r, k)
        shifted = r + 5.0 * rng.standard_normal(b.n_files)[b.fil]
        self.assertAlmostEqual(ws.within_r(shifted, k), base, places=10)
        self.assertAlmostEqual(ws.within_r(3.0 * r, k), base, places=10)
        self.assertTrue(-1.0 <= base <= 1.0)

    def test_song_detrend_removes_linear_trend(self):
        b = toy_bird()
        rel = ws.rel_positions(b)
        a = np.array([1.0, -2.0, 0.5, 3.0])
        s = np.array([2.0, 0.3, -1.0, 4.0])
        r = a[b.fil] + s[b.fil] * rel
        out = ws.song_detrend(r, b.starts, rel)
        self.assertTrue(np.allclose(out, 0.0))

    def test_permute_keeps_groups(self):
        b = toy_bird()
        gid, gsort = ws.perm_groups(b)
        r = np.arange(len(b.syl), dtype=float)
        for seed in range(5):
            p = ws.permute(r, gid, gsort, np.random.default_rng(seed))
            for g in np.unique(gid):
                m = gid == g
                self.assertEqual(sorted(p[m]), sorted(r[m]))
        last = len(b.syl) - 2  # the one-pair song: singleton groups never move
        self.assertEqual(p[last], r[last])
        self.assertEqual(p[last + 1], r[last + 1])

    def test_perm_pvalues(self):
        pu, pd, p2 = ws.perm_pvalues([0.5, float("nan")], [[0.1, 0.0], [0.6, 0.0], [float("nan"), 0.0]])
        self.assertAlmostEqual(pu[0], 0.5)
        self.assertAlmostEqual(pd[0], 0.5)
        self.assertAlmostEqual(p2[0], 1.0)
        self.assertEqual((pu[1], pd[1], p2[1]), (1.0, 1.0, 1.0))
        pu, pd, p2 = ws.perm_pvalues([0.9], [[0.0]] * 99)
        self.assertAlmostEqual(pu[0], 0.01)
        self.assertAlmostEqual(p2[0], 0.02)

    def test_cs_class(self):
        self.assertEqual(ws.cs_class((0, 1, 5), (0, 1)), "true")
        self.assertEqual(ws.cs_class((0, 1, 6), (0, 1)), "off")
        self.assertEqual(ws.cs_class((1, 1, 0), (0, 1)), "induced")
        self.assertEqual(ws.cs_class((1, 0, 0), (0, 1)), "off")
        self.assertEqual(ws.cs_class((0, 0, 2), (0, 1)), "off")

    def test_sim_counts_use_real_values(self):
        b = rl.synthetic_bird(np.random.default_rng(5), n_files=60)
        rel = ws.rel_positions(b)
        for kind in ws.KINDS:
            c = ws.sim_counts(b, kind, np.random.default_rng(9), rel)
            self.assertEqual(c.shape, b.cnt.shape)
            for s, idx in b.by_syl.items():
                self.assertTrue(set(c[idx].tolist()) <= set(b.cnt[idx].tolist()))

    def test_residuals_finite(self):
        b = rl.synthetic_bird(np.random.default_rng(6), n_files=60)
        rel = ws.rel_positions(b)
        for flag in (True, False):
            r = ws.residuals(b, b.cnt, rel, detrend=flag)
            self.assertEqual(len(r), len(b.syl))
            self.assertTrue(np.all(np.isfinite(r)))

    def test_grade_rules(self):
        real = {"n_testable": 100, "S_W": 0.6, "S_W_far": 0.1, "n_testable_far": 40,
                "by_distance": {"d0": {"testable": 20, "in_LW": 18}}, "secondary_flags_new": 2}
        g = ws.grade({}, True, real, 8, True)
        self.assertEqual(g["grade"], "LINKS_WITHIN_SONG")
        self.assertEqual(g["grade_far"], "FAR_LINKS_SONG_LEVEL")
        self.assertEqual(g["outcomes"], {"Q1": True, "Q2": True, "Q3": True, "Q4": False,
                                         "Q5": False, "Q6": True, "Q7": False})
        self.assertTrue(math.isclose(g["brier"]["Q3"], (0.65 - 1.0) ** 2))
        g = ws.grade({}, False, dict(real, S_W=0.1), 8, True)
        self.assertEqual(g["grade"], "UNCALIBRATED_LINKS_SONG_LEVEL")
        g = ws.grade({}, True, dict(real, S_W=0.3, n_testable=10), 8, True)
        self.assertEqual(g["grade"], "TOO_FEW_TESTABLE")
        self.assertNotIn("Q3", g["outcomes"])
        self.assertEqual(ws.grade({}, True, real, 3, True), {"grade": "LOADER_STOP"})
        self.assertEqual(ws.grade({}, True, real, 8, False), {"grade": "LOADER_STOP"})

    def test_load_stage1(self):
        blob = b'{"real": {"n_LP": 2, "keys": [{"in_LP": true, "bird": 1}, {"in_LP": false}, {"in_LP": true, "bird": 2}]}}'
        _, real, keys = ws.load_stage1(blob)
        self.assertEqual(real["n_LP"], 2)
        self.assertEqual([k["bird"] for k in keys], [1, 2])


if __name__ == "__main__":
    unittest.main()

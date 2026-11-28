# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Unit tests for repeat_links.py (need numpy and scipy; run inside the job)."""
import unittest

import numpy as np
from scipy import stats

import repeat_links as rl


class TestRepeatLinks(unittest.TestCase):
    def test_compress(self):
        self.assertEqual(rl.compress("aaabb-cc"), [("a", 3), ("b", 2), ("c", 2)])
        self.assertEqual(rl.compress("aa-aa"), [("a", 2), ("a", 2)])
        self.assertEqual(rl.compress("IIab"), [("I", 2), ("a", 1), ("b", 1)])
        self.assertEqual(rl.compress(""), [])

    def test_natural_key(self):
        names = ["x_part10.wav", "x_part2.wav", "x_part1.wav"]
        self.assertEqual(sorted(names, key=rl.natural_key),
                         ["x_part1.wav", "x_part2.wav", "x_part10.wav"])

    def test_parse_csv(self):
        text = "﻿wav_file,song,onsets\n" \
               "b_2.wav,aaabba,\"1,2\"\nb_1.wav,ccy,\"3\"\nb_3.wav,,\n"
        files, rep = rl.parse_csv(text, 3)
        self.assertEqual(rep["rows"], 3)
        self.assertEqual(len(files), 2)
        self.assertEqual(files[0][2], [("a", 3), ("b", 2), ("a", 1)])
        self.assertEqual(files[1][2], [("c", 2), ("d", 1)])  # bird 3: y relabelled d
        bad, rep2 = rl.parse_csv("name,seq\nx,aa\n", 1)
        self.assertIsNone(bad)
        self.assertIn("error", rep2)
        bad2, rep3 = rl.parse_csv("wav_file,song\nx,\"['a', 'b']\"\n", 1)
        self.assertIsNone(bad2)

    def test_pairs(self):
        # one song a3 b2 a1 b4  (labels a=0, b=1)
        b = rl.Bird(1, [[("a", 3), ("b", 2), ("a", 1), ("b", 4)]])
        keys = {k: (list(v[0]), list(v[1])) for k, v in b.pairs.items()}
        self.assertEqual(keys[(0, 1, 0)], ([0, 2], [1, 3]))
        self.assertEqual(keys[(0, 0, 1)], ([0], [2]))
        self.assertEqual(keys[(1, 0, 0)], ([1], [2]))
        self.assertEqual(keys[(1, 1, 1)], ([1], [3]))
        self.assertEqual(len(keys), 4)
        self.assertEqual(list(b.occ), [0, 0, 1, 1])
        self.assertEqual(b.repeat_syllables, [0, 1])
        self.assertEqual(b.link_pair, (0, 1))

    def test_bh(self):
        self.assertEqual(list(rl.bh([0.01, 0.02, 0.03, 0.5])), [True, True, True, False])
        self.assertEqual(list(rl.bh([0.5, 0.04, float("nan")])), [False, False, False])
        self.assertEqual(list(rl.bh([0.03, 0.01])), [True, True])

    def test_spearman(self):
        rng = np.random.default_rng(3)
        x = rng.integers(1, 6, 300)
        y = x + rng.integers(0, 3, 300)
        r = rl.spearman_rho(x, y)
        ref = stats.spearmanr(x, y)
        self.assertAlmostEqual(r, ref[0], places=10)
        self.assertAlmostEqual(rl.spearman_p(r, 300), ref[1], places=8)
        self.assertTrue(np.isnan(rl.spearman_rho(np.ones(5), np.arange(5))))

    def test_z_p(self):
        self.assertAlmostEqual(rl.z_p(0.5, [0.0, 0.2, -0.2]), stats.norm.sf(2.5), places=10)
        self.assertAlmostEqual(rl.z_p(-0.5, [0.0, 0.2, -0.2]), stats.norm.cdf(-2.5), places=10)
        self.assertTrue(np.isnan(rl.z_p(0.3, [0.1, 0.1])))

    def test_nearest(self):
        self.assertEqual(sorted(rl.nearest([0, 1, 2, 5, 9], 2, 2)), [0, 1])
        self.assertEqual(rl.nearest([0, 1, 2, 5, 9], 4, 2), [5, 2])
        self.assertEqual(rl.nearest([4], 0, 3), [])

    def test_time_local_null_stays_local(self):
        # 30 songs, one phrase of x each with repeat number t + 1; m = 1 -> 2 nearest songs
        files = [[("x", t + 1)] for t in range(30)]
        b = rl.Bird(1, files)
        opts = b.opts(1)
        rng = np.random.default_rng(5)
        for _ in range(20):
            new = rl.time_local_null(b, b.cnt, opts, rng)
            for t in range(1, 29):
                self.assertIn(int(new[t]), (t, t + 2))
            self.assertIn(int(new[0]), (2, 3))
            self.assertIn(int(new[29]), (29, 28))

    def test_time_local_null_occurrence(self):
        # donor song has x twice; the second x phrase must take the donor's second x
        files = [[("x", 1), ("y", 1), ("x", 9)], [("x", 2), ("y", 1), ("x", 7)]]
        b = rl.Bird(1, files)
        opts = b.opts(1)
        new = rl.time_local_null(b, b.cnt, opts, np.random.default_rng(1))
        self.assertEqual([int(v) for v in new], [2, 1, 7, 1, 1, 9])

    def test_paper_null_support(self):
        files = [[("x", 2), ("y", 5)], [("x", 3), ("y", 6)]]
        b = rl.Bird(1, files)
        new = rl.paper_null(b, b.cnt, np.random.default_rng(2))
        self.assertIn(int(new[0]), (2, 3))
        self.assertIn(int(new[1]), (5, 6))

    def test_sim_counts_support(self):
        rng = np.random.default_rng(4)
        b = rl.synthetic_bird(rng, 60)
        for kind in rl.KINDS:
            new = rl.sim_counts(b, kind, np.random.default_rng(9))
            for s, idx in b.by_syl.items():
                self.assertTrue(set(new[idx].tolist()) <= set(b.cnt[idx].tolist()))

    def test_link_world_detected(self):
        rng = np.random.default_rng(7)
        b = rl.synthetic_bird(rng, 300)
        cnt = rl.sim_counts(b, "CL", np.random.default_rng(11), lam=0.8)
        tested, sel, lp, lt = rl.run_world(b, cnt, np.random.default_rng(12), 30)
        pair = set(b.link_pair)
        hits = [t for t, k in zip(sel, lt) if k and t["key"][0] in pair and t["key"][1] in pair]
        self.assertGreater(len(hits), 0)


if __name__ == "__main__":
    unittest.main()

# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Stdlib tests for readout_splits.py (hand-traced fixture)."""
import json
import os
import tempfile
import unittest

import readout_splits as rs


def key(bird, s1, s2, d, lp, lt):
    return {"bird": bird, "syl1": s1, "syl2": s2, "d": d, "in_LP": lp, "in_LT": lt}


FIXTURE = [
    key(1, "a", "a", 0, True, False),
    key(1, "a", "a", 1, True, False),
    key(1, "b", "b", 0, True, True),
    key(1, "a", "b", 0, True, True),
    key(1, "b", "c", 2, True, True),
    key(2, "i", "c", 0, True, False),
    key(2, "c", "d", 0, True, True),
    key(2, "c", "d", 3, False, True),
]


class TestReadout(unittest.TestCase):
    def test_splits(self):
        out = rs.readout(FIXTURE)
        self.assertEqual((out["all"]["n_LP"], out["all"]["survive"]), (7, 4))
        self.assertAlmostEqual(out["all"]["S"], 4 / 7)
        self.assertEqual((out["self"]["n_LP"], out["self"]["survive"]), (3, 1))
        self.assertEqual((out["distinct"]["n_LP"], out["distinct"]["survive"]), (4, 3))
        self.assertAlmostEqual(out["distinct"]["S"], 0.75)
        self.assertEqual((out["rep"]["n_LP"], out["rep"]["survive"]), (6, 4))
        self.assertEqual(list(out["per_bird"].keys()), ["1"])
        self.assertEqual(out["per_bird"]["1"]["n_LP"], 5)
        self.assertAlmostEqual(out["per_bird"]["1"]["S"], 0.6)
        self.assertTrue(out["intro_keys_present"])
        self.assertEqual(out["outcomes"], {"F8": True, "F9": True})
        self.assertAlmostEqual(out["brier"]["F8"], 0.09)
        self.assertAlmostEqual(out["brier"]["F9"], 0.04)

    def test_empty(self):
        out = rs.readout([])
        self.assertIsNone(out["all"]["S"])
        self.assertEqual(out["per_bird"], {})
        self.assertFalse(out["intro_keys_present"])
        self.assertEqual(out["outcomes"], {})
        self.assertEqual(out["brier"], {})

    def test_main_reads_results_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "repeat_links_results.json")
            dst = os.path.join(tmp, "splits.json")
            with open(src, "w", encoding="utf-8") as fh:
                json.dump({"real": {"keys": FIXTURE}}, fh)
            self.assertEqual(rs.main(["readout_splits.py", src, dst]), 0)
            with open(dst, encoding="utf-8") as fh:
                got = json.load(fh)
            self.assertEqual(got["distinct"]["survive"], 3)

    def test_no_args(self):
        self.assertEqual(rs.main(["readout_splits.py"]), 2)


if __name__ == "__main__":
    unittest.main()

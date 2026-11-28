# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Checks every number quoted in READING-REPEAT-LINKS.md against
results/repeat_links_results.json (stdlib only).
Run: python -m unittest -v test_reading_repeat_links
"""
import json
import os
import statistics
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results", "repeat_links_results.json")
READING = os.path.join(HERE, "READING-REPEAT-LINKS.md")


def load():
    with open(RES, encoding="utf-8") as fh:
        return json.load(fh)


def count(keys, pred):
    sub = [k for k in keys if k["in_LP"] and pred(k)]
    return len(sub), sum(1 for k in sub if k["in_LT"])


class TestReading(unittest.TestCase):
    def setUp(self):
        self.r = load()
        self.real = self.r["real"]
        self.keys = self.real["keys"]

    def test_grade(self):
        g = self.r["grade"]
        self.assertEqual(g["grade"], "UNCALIBRATED_LINKS_SURVIVE_LOCAL_STATE")
        self.assertEqual(g["grade_distant"], "UNCALIBRATED_DISTANT_LINKS_SURVIVE")
        self.assertFalse(self.r["calibration_ok"])
        self.assertEqual(self.r["birds_loaded"], 8)
        self.assertAlmostEqual(g["brier_mean"], 0.1667857142857143, places=9)

    def test_calibration(self):
        c = self.r["calibration"]
        self.assertEqual((c["C0"]["worlds"], c["C0"]["any_LP"], c["C0"]["any_LT"]), (48, 4, 4))
        self.assertEqual((c["CD"]["worlds"], c["CD"]["any_LP"], c["CD"]["any_LT"]), (48, 42, 13))
        self.assertEqual((c["CL"]["true_tested"], c["CL"]["true_LP"], c["CL"]["true_LT"]),
                         (525, 460, 460))
        self.assertEqual(c["CL"]["offtarget_LT_worlds"], 13)
        self.assertEqual((c["CDL"]["true_tested"], c["CDL"]["true_LP"], c["CDL"]["true_LT"]),
                         (513, 493, 481))

    def test_headline_counts(self):
        self.assertEqual(self.real["tested_keys"], 674)
        self.assertEqual(self.real["n_LP"], 110)
        self.assertEqual(count(self.keys, lambda k: True), (110, 92))
        self.assertEqual(count(self.keys, lambda k: k["d"] >= 2), (55, 43))
        for (lo, hi), want in {(0, 0): (27, 25), (1, 1): (28, 24), (2, 5): (33, 22),
                               (6, 20): (22, 21)}.items():
            self.assertEqual(count(self.keys, lambda k, lo=lo, hi=hi: lo <= k["d"] <= hi), want)
        want_m = {"1": 82, "2": 91, "5": 92, "10": 93, "25": 93}
        for m, n in want_m.items():
            self.assertAlmostEqual(self.real["S_by_m"][m], n / 110, places=9)

    def test_signs(self):
        self.assertEqual(count(self.keys, lambda k: k["rho"] > 0), (63, 53))
        self.assertEqual(count(self.keys, lambda k: k["rho"] <= 0), (47, 39))

    def test_splits(self):
        self.assertEqual(count(self.keys, lambda k: k["syl1"] == k["syl2"]), (27, 24))
        self.assertEqual(count(self.keys, lambda k: k["syl1"] != k["syl2"]), (83, 68))
        intro = lambda k: k["syl1"] in ("i", "I") or k["syl2"] in ("i", "I")  # noqa: E731
        self.assertEqual(count(self.keys, intro), (31, 27))
        self.assertEqual(count(self.keys, lambda k: not intro(k)), (79, 65))
        self.assertEqual(count(self.keys, lambda k: k["bird"] not in (7, 8)), (101, 84))

    def test_per_bird(self):
        want = {1: (46, 37), 2: (9, 9), 3: (10, 9), 4: (14, 10), 5: (4, 1), 6: (18, 18),
                7: (2, 1), 8: (7, 7)}
        for b, w in want.items():
            self.assertEqual(count(self.keys, lambda k, b=b: k["bird"] == b), w)

    def test_failures_are_weak(self):
        fail = [abs(k["rho"]) for k in self.keys if k["in_LP"] and not k["in_LT"]]
        self.assertEqual(len(fail), 18)
        self.assertAlmostEqual(statistics.median(fail), 0.121, delta=0.0005)
        self.assertLess(max(fail), 0.27)
        strong = [k for k in self.keys if k["in_LP"] and abs(k["rho"]) > 0.27]
        self.assertTrue(all(k["in_LT"] for k in strong))
        self.assertAlmostEqual(max(abs(k["rho"]) for k in self.keys), 0.709, delta=0.0005)

    def test_partial_gain(self):
        for k in self.keys:
            self.assertGreater(k["rho"] * k["partial_gain"], 0)
            self.assertLessEqual(abs(k["rho"] - k["partial_gain"]), 0.0675)

    def test_reading_quotes(self):
        with open(READING, encoding="utf-8") as fh:
            md = fh.read()
        for s in ("UNCALIBRATED_LINKS_SURVIVE_LOCAL_STATE", "13 of 48", "42 of 48",
                  "92 / 110 = 0.836", "43 / 55", "24 / 27 = 0.889", "68 / 83 = 0.819",
                  "65 / 79 = 0.823", "84 of 101", "0.1668", "0.1886"):
            self.assertIn(s, md)
        briers = [0.01, 0.36, 0.0625, 0.25, 0.04, 0.4225, 0.0225, 0.49, 0.04]
        self.assertAlmostEqual(sum(briers) / 9, 0.18861, places=4)


if __name__ == "__main__":
    unittest.main()

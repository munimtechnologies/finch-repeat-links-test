# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Checks that READING-DIAGNOSTIC.md matches results/diagnostic/diag_results.json and the
registered verdict rules and forecasts of DIAGNOSTIC-WS.md (stdlib only).

Run: python -m unittest -v test_reading_diagnostic
"""
import json
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results", "diagnostic", "diag_results.json")
ROWS = (("C0", "resid"), ("C0", "resid_nodetrend"), ("C0", "exact"),
        ("CD", "resid_nodetrend"), ("CD", "exact"),
        ("CL", "resid_nodetrend"), ("CL", "exact"),
        ("CW", "resid_nodetrend"), ("CW", "exact"),
        ("CS", "resid_nodetrend"), ("CS", "exact"))
PRIORS = (("F1", 0.95), ("F2", 0.75), ("F3", 0.60), ("F4", 0.70), ("F5", 0.30),
          ("F6", 0.80), ("F7", 0.15), ("F8", 0.85))


def passes(c):
    return c["any"] / float(c["worlds"]) <= 0.10 and c["p05"] / float(c["tests"]) <= 0.07


class TestReadingDiagnostic(unittest.TestCase):
    def setUp(self):
        with open(RES, encoding="utf-8") as f:
            self.d = json.load(f)
        with open(os.path.join(HERE, "READING-DIAGNOSTIC.md"), encoding="utf-8") as f:
            self.text = f.read()
        self.s = self.d["summary"]

    def test_setup(self):
        self.assertEqual(self.d["seed"], 20261129)
        self.assertEqual(self.d["B"], 200)
        self.assertEqual(self.d["worlds"], 10)
        self.assertEqual(self.d["birds_loaded"], 8)
        self.assertEqual(sum(b["keys"] for b in self.d["birds"]), 983)
        self.assertIn("983", self.text)

    def test_table(self):
        for kind, null in ROWS:
            c = self.s[kind][null]
            self.assertAlmostEqual(c["p05_rate"], c["p05"] / float(c["tests"]), places=12)
            self.assertAlmostEqual(c["up05_rate"], c["up05"] / float(c["n_shift"]), places=12)
            self.assertAlmostEqual(c["down05_rate"], c["down05"] / float(c["n_shift"]),
                                   places=12)
            line = "| %s | %s | %d | %d | %d | %d | %.1f%% | %.1f%% | %.1f%% | %d of %d | %s |" % (
                kind, null, c["worlds"], c["any"], c["flags"], c["tests"],
                100.0 * c["p05_rate"], 100.0 * c["up05_rate"], 100.0 * c["down05_rate"],
                c["p05_big"], c["tests_big"], "pass" if passes(c) else "fail")
            self.assertIn(line, self.text, (kind, null))

    def test_verdict(self):
        s = self.s
        self.assertGreaterEqual(s["C0"]["resid"]["any"] / 80.0, 0.30)
        exact_ok = all(passes(s[k]["exact"]) for k in ("C0", "CD", "CL"))
        nd_ok = passes(s["C0"]["resid_nodetrend"])
        self.assertTrue(exact_ok)
        self.assertFalse(nd_ok)
        dec = self.d["decision"]
        self.assertEqual(dec["exact_null_passes_C0_CD_CL"], exact_ok)
        self.assertEqual(dec["nodetrend_passes_C0"], nd_ok)
        self.assertEqual(dec["verdict"], "EXACT_NULL_FIXES_OTHER_CAUSE")
        self.assertIn("## Verdict: EXACT_NULL_FIXES_OTHER_CAUSE", self.text)
        nd = s["C0"]["resid_nodetrend"]
        self.assertEqual(nd["flags"], 0)
        self.assertIn("left %.1f%% of key tests" % (100.0 * nd["p05_rate"]), self.text)

    def test_bh_floor(self):
        for b in self.d["birds"]:
            m = b["keys"]
            k = -(-20 * m // 201)
            self.assertEqual(b["min_keys_for_any_bh_flag"], k, b["bird"])
            self.assertIn("| %d | %d | %d |" % (b["bird"], m, k), self.text, b["bird"])
        ex, nd = self.s["CS"]["exact"], self.s["CS"]["resid_nodetrend"]
        self.assertEqual((ex["true_up05"], ex["true_tested"], ex["true_flag"]), (130, 200, 0))
        self.assertEqual((nd["true_up05"], nd["true_tested"], nd["true_flag"]), (133, 182, 0))
        self.assertIn("130 of 200 true keys (%.1f%%)" % (100.0 * ex["true_up05_rate"]), self.text)
        self.assertIn("133 of 182, %.1f%%" % (100.0 * nd["true_up05_rate"]), self.text)

    def test_forecasts(self):
        s = self.s
        c0r = s["C0"]["resid"]
        cs = s["CS"]["exact"]
        out = {
            "F1": c0r["any"] / 80.0 >= 0.30,
            "F2": c0r["down05"] > c0r["up05"],
            "F3": passes(s["C0"]["resid_nodetrend"]),
            "F4": all(passes(s[k]["exact"]) for k in ("C0", "CD", "CL")),
            "F5": passes(s["CW"]["exact"]),
            "F6": cs["true_up05"] >= 0.5 * cs["true_tested"],
            "F7": cs["true_flag"] >= 0.5 * cs["true_tested"],
            "F8": abs(c0r["flags"] - 2453) <= 0.05 * 2453 and abs(c0r["any"] - 39) <= 2,
        }
        self.assertEqual(out, self.d["decision"]["outcomes"])
        briers = []
        for fid, p in PRIORS:
            b = (p - (1.0 if out[fid] else 0.0)) ** 2
            briers.append(b)
            self.assertAlmostEqual(b, self.d["decision"]["brier"][fid], places=12)
            self.assertIn("| %.2f | %s | %.4f |" % (p, "true" if out[fid] else "false", b),
                          self.text, fid)
        mean = sum(briers) / len(briers)
        self.assertAlmostEqual(mean, self.d["decision"]["brier_mean"], places=12)
        self.assertIn("Mean Brier **%.3f** over 8 graded" % mean, self.text)


if __name__ == "__main__":
    unittest.main()

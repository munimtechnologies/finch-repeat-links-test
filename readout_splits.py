# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Descriptive split readouts for finch-repeat-links-test, fixed in NOTE-FULLTEXT.md on
2026-11-28 BEFORE any result of the job finch-repeat-links-v1 existed. They change no grade.

Reads the "keys" list of repeat_links_results.json (each key: bird, syl1, syl2, d, in_LP,
in_LT) and reports the survival share S = |L_P and L_T| / |L_P| on subsets:
  self      syl1 == syl2 (a phrase and the next phrase of the same syllable)
  distinct  syl1 != syl2 (links between different phrases, the paper's headline claim)
  rep       neither syllable labelled i or I (introductory notes, which the authors merge
            into one state 'I' and do not count as repeat phrases)
  per bird  birds with at least 3 L_P keys
plus Brier scores for forecasts F8 and F9. Stdlib only.
Usage: python readout_splits.py repeat_links_results.json [out.json]"""
import json
import sys

INTRO = ("i", "I")
MIN_SPLIT = 3
FORECASTS = {"F8": 0.70, "F9": 0.80}


def share(keys, pred):
    """(n_LP in subset, n surviving, share or None)."""
    lp = [k for k in keys if k.get("in_LP") and pred(k)]
    n = len(lp)
    s = sum(1 for k in lp if k.get("in_LT"))
    return n, s, (s / n if n else None)


def is_self(k):
    return k["syl1"] == k["syl2"]


def is_distinct(k):
    return k["syl1"] != k["syl2"]


def is_rep(k):
    return k["syl1"] not in INTRO and k["syl2"] not in INTRO


def readout(keys):
    out = {}
    for name, pred in (("all", lambda k: True), ("self", is_self),
                       ("distinct", is_distinct), ("rep", is_rep)):
        n, s, sh = share(keys, pred)
        out[name] = {"n_LP": n, "survive": s, "S": sh}
    birds = sorted({k["bird"] for k in keys})
    out["per_bird"] = {}
    for b in birds:
        n, s, sh = share(keys, lambda k, b=b: k["bird"] == b)
        if n >= MIN_SPLIT:
            out["per_bird"][str(b)] = {"n_LP": n, "survive": s, "S": sh}
    outcomes = {}
    if out["self"]["n_LP"] >= MIN_SPLIT and out["distinct"]["n_LP"] >= MIN_SPLIT:
        outcomes["F8"] = out["self"]["S"] < out["distinct"]["S"]
    has_intro = any(k["syl1"] in INTRO or k["syl2"] in INTRO for k in keys if k.get("in_LP"))
    if has_intro and out["all"]["S"] is not None and out["rep"]["S"] is not None:
        outcomes["F9"] = abs(out["rep"]["S"] - out["all"]["S"]) <= 0.1
    out["intro_keys_present"] = has_intro
    out["outcomes"] = outcomes
    out["brier"] = {q: (FORECASTS[q] - float(v)) ** 2 for q, v in outcomes.items()}
    return out


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    with open(argv[1], encoding="utf-8") as fh:
        res = json.load(fh)
    keys = (res.get("real") or {}).get("keys") or []
    out = readout(keys)
    text = json.dumps(out, indent=1, sort_keys=True)
    if len(argv) > 2:
        with open(argv[2], "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

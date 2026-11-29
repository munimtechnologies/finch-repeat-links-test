# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Diagnostic for the failed stage-2 calibration of the finch repeat-link re-test.

READING-WITHIN-SONG.md: the registered within-song test flagged keys in about half of simulated
worlds that hold no link (2,453 of 9,830 key tests in independent worlds). The leading, untested
explanation is that the per-song detrend makes residuals of nearby phrases dependent, and that
permuting residuals inside song x syllable groups does not keep that dependence. This script
tests it. SIMULATION ONLY: it never computes a statistic on the birds' real repeat numbers (they
are used only, as in stage 2 calibration, to map simulated scores to each syllable's real
repeat-number quantiles). Plan, decision rules and forecasts: DIAGNOSTIC-WS.md.

Three nulls on the SAME simulated worlds as stage 2 (seed 20261129 reproduces them):
  resid            stage 2 as registered: residuals with detrend, permuted in song x syllable
  resid_nodetrend  the same without the per-song detrend (song centring in the statistic stays)
  exact            permute normal scores (equivalently raw repeat numbers) in song x syllable,
                   then rebuild residuals AND detrend for every permutation; exact for worlds
                   whose repeat numbers are exchangeable inside songs (C0, CD, CL)

Usage:
  python diag_ws.py selftest
  python diag_ws.py run --out-dir /out --seed 20261129
"""
import json
import math
import os
import sys
import time
import warnings

import numpy as np

import repeat_links as rl
import within_song as ws

B_DIAG = 200
WORLDS = 10
BIG = 1000
SEED_V1 = 20261129
V1_C0 = {"any": 39, "flags": 2453}
PLAN = (("C0", 0, ("resid", "resid_nodetrend", "exact")),
        ("CD", 1, ("resid_nodetrend", "exact")),
        ("CL", 2, ("resid_nodetrend", "exact")),
        ("CW", 3, ("resid_nodetrend", "exact")),
        ("CS", 4, ("resid_nodetrend", "exact")))
FORECASTS = {"F1": 0.95, "F2": 0.75, "F3": 0.60, "F4": 0.70, "F5": 0.30, "F6": 0.80,
             "F7": 0.15, "F8": 0.85}
PASS_ANY = 0.10
PASS_P05 = 0.07
REPRODUCE_ANY = 0.30


# ----------------------------------------------------------------------------- fast forms
class KeyBank:
    """All keys of one bird at once: same value as ws.within_r for every key, vectorised."""

    def __init__(self, keys):
        self.K = len(keys)
        ix, iy, g, kid, n = [], [], [], [], []
        off = 0
        for j, k in enumerate(keys):
            ix.append(np.asarray(k.ix, dtype=np.int64))
            iy.append(np.asarray(k.iy, dtype=np.int64))
            g.append(np.asarray(k.g, dtype=np.int64).ravel() + off)
            kid.append(np.full(k.n, j, dtype=np.int64))
            off += int(k.n_songs)
            n.append(int(k.n))
        empty = np.zeros(0, dtype=np.int64)
        self.ix = np.concatenate(ix) if ix else empty
        self.iy = np.concatenate(iy) if iy else empty
        self.g = np.concatenate(g) if g else empty
        self.kid = np.concatenate(kid) if kid else empty
        self.n_groups = off
        self.gsize = np.maximum(np.bincount(self.g, minlength=off), 1).astype(float)
        self.n = np.array(n, dtype=np.int64)

    def rho(self, r):
        x = r[self.ix]
        y = r[self.iy]
        mx = np.bincount(self.g, weights=x, minlength=self.n_groups) / self.gsize
        my = np.bincount(self.g, weights=y, minlength=self.n_groups) / self.gsize
        xc = x - mx[self.g]
        yc = y - my[self.g]
        sxy = np.bincount(self.kid, weights=xc * yc, minlength=self.K)
        sxx = np.bincount(self.kid, weights=xc * xc, minlength=self.K)
        syy = np.bincount(self.kid, weights=yc * yc, minlength=self.K)
        den = np.sqrt(sxx * syy)
        out = np.full(self.K, np.nan)
        ok = (den > 1e-12) & (self.n >= 3)
        out[ok] = sxy[ok] / den[ok]
        return out


class Resid:
    """Same values as ws.residuals(bird, cnt, rel, detrend) given normal scores, but with the
    per-syllable projections and the per-song detrend precomputed (fast enough to rebuild for
    every permutation)."""

    def __init__(self, bird, rel):
        self.n = len(bird.syl)
        self.groups = []
        for s, idx in bird.by_syl.items():
            o = bird.occ[idx]
            x = rel[idx]
            X = np.column_stack([np.ones(len(idx)), o == 1, o >= 2, x, x * x]).astype(float)
            U, S, _ = np.linalg.svd(X, full_matrices=False)
            tol = (S.max() * max(X.shape) * np.finfo(float).eps) if S.size else 0.0
            self.groups.append((idx, U[:, S > tol]))
        self.fil = np.asarray(bird.fil, dtype=np.int64)
        self.F = int(bird.n_files)
        cnt = np.bincount(self.fil, minlength=self.F).astype(float)
        self.cnt = np.maximum(cnt, 1.0)
        xm = np.bincount(self.fil, weights=rel, minlength=self.F) / self.cnt
        self.xc = rel - xm[self.fil]
        self.sxx = np.bincount(self.fil, weights=self.xc * self.xc, minlength=self.F)
        self.has_slope = self.sxx > 1e-12
        self.sxx_safe = np.where(self.has_slope, self.sxx, 1.0)

    def syl_resid(self, v):
        r = np.empty(self.n)
        for idx, Q in self.groups:
            w = v[idx]
            r[idx] = w - Q @ (Q.T @ w)
        return r

    def detrend(self, r):
        m = np.bincount(self.fil, weights=r, minlength=self.F) / self.cnt
        y = r - m[self.fil]
        sxy = np.bincount(self.fil, weights=self.xc * y, minlength=self.F)
        slope = np.where(self.has_slope, sxy / self.sxx_safe, 0.0)
        return y - self.xc * slope[self.fil]

    def __call__(self, v, detrend=True):
        r = self.syl_resid(v)
        return self.detrend(r) if detrend else r


# ----------------------------------------------------------------------------- nulls
def null_resid(bank, r, gid, gsort, B, rng):
    """Stage 2's null: residuals shuffled inside song x syllable groups (same draws as
    ws.test_keys for the same rng)."""
    null = np.empty((B, bank.K))
    for b in range(B):
        null[b] = bank.rho(ws.permute(r, gid, gsort, rng))
    return null


def null_exact(bank, R, ns, gid, gsort, B, rng, detrend=True):
    """Exact null: normal scores shuffled inside song x syllable groups, then the whole
    residual pipeline rebuilt for every permutation."""
    null = np.empty((B, bank.K))
    for b in range(B):
        null[b] = bank.rho(R(ws.permute(ns, gid, gsort, rng), detrend))
    return null


# ----------------------------------------------------------------------------- tallies
def new_acc():
    return {"worlds": 0, "any": 0, "flags": 0, "tests": 0, "p05": 0, "up05": 0, "down05": 0,
            "sum_p2": 0.0, "sum_shift": 0.0, "n_shift": 0, "tests_big": 0, "p05_big": 0,
            "true_tested": 0, "true_flag": 0, "true_up05": 0, "off_flag": 0, "induced_flag": 0,
            "fdp_sum": 0.0, "fdp_worlds": 0}


def new_table():
    return {kind: {m: new_acc() for m in methods} for kind, _, methods in PLAN}


def tally(a, obs, null, nkey, cls=None):
    pu, pd, p2 = ws.perm_pvalues(obs, null)
    rej = np.asarray(rl.bh(list(p2)), dtype=bool)
    fin = np.isfinite(obs)
    a["worlds"] += 1
    a["any"] += int(rej.any())
    a["flags"] += int(rej.sum())
    a["tests"] += int(fin.sum())
    a["p05"] += int(np.sum((p2 <= 0.05) & fin))
    a["up05"] += int(np.sum((pu <= 0.05) & fin))
    a["down05"] += int(np.sum((pd <= 0.05) & fin))
    a["sum_p2"] += float(np.sum(p2[fin]))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        nm = np.nanmean(null, axis=0)
    ok = fin & np.isfinite(nm)
    a["sum_shift"] += float(np.sum(obs[ok] - nm[ok]))
    a["n_shift"] += int(ok.sum())
    big = fin & (nkey >= BIG)
    a["tests_big"] += int(big.sum())
    a["p05_big"] += int(np.sum((p2 <= 0.05) & big))
    if cls is not None:
        true = (cls == "true") & fin
        a["true_tested"] += int(true.sum())
        a["true_flag"] += int(np.sum(rej & true))
        a["true_up05"] += int(np.sum((pu <= 0.05) & true))
        off = int(np.sum(rej & (cls == "off")))
        a["off_flag"] += off
        a["induced_flag"] += int(np.sum(rej & (cls == "induced")))
        counted = int(np.sum(rej & (cls != "induced")))
        if counted:
            a["fdp_sum"] += off / counted
            a["fdp_worlds"] += 1


def finalize(a):
    def rate(x, n):
        return x / n if n else float("nan")

    out = dict(a)
    out["rate_any"] = rate(a["any"], a["worlds"])
    out["p05_rate"] = rate(a["p05"], a["tests"])
    out["up05_rate"] = rate(a["up05"], a["tests"])
    out["down05_rate"] = rate(a["down05"], a["tests"])
    out["mean_p2"] = rate(a["sum_p2"], a["tests"])
    out["mean_shift"] = rate(a["sum_shift"], a["n_shift"])
    out["p05_big_rate"] = rate(a["p05_big"], a["tests_big"])
    out["power_bh"] = rate(a["true_flag"], a["true_tested"])
    out["true_up05_rate"] = rate(a["true_up05"], a["true_tested"])
    out["mean_fdp"] = a["fdp_sum"] / a["fdp_worlds"] if a["fdp_worlds"] else 0.0
    return out


def summarize(table):
    return {kind: {m: finalize(a) for m, a in ms.items()} for kind, ms in table.items()}


# ----------------------------------------------------------------------------- driver
def run_bird(bird, seed, worlds, B, table, per_bird):
    rel = ws.rel_positions(bird)
    keys = ws.eligible_keys(bird)
    info = {"bird": int(bird.bird), "keys": len(keys), "phrases": int(len(bird.syl)),
            "songs": int(bird.n_files), "keys_ge_%d_pairs" % BIG: int(sum(1 for k in keys if k.n >= BIG)),
            "link_pair": None if bird.link_pair is None else [bird.labels[s] for s in bird.link_pair]}
    if not keys:
        return info
    # with B permutations the smallest p is 1/(B+1); BH at level ALPHA over m keys can flag only
    # when at least this many keys reach it together
    info["min_keys_for_any_bh_flag"] = int(math.ceil(len(keys) / ((B + 1) * ws.ALPHA) - 1e-9))
    bank = KeyBank(keys)
    R = Resid(bird, rel)
    gid, gsort = ws.perm_groups(bird)
    nkey = np.array([k.n for k in keys], dtype=np.int64)
    for kind, ki, methods in PLAN:
        if kind in ("CL", "CS") and bird.link_pair is None:
            continue
        cls = None
        if kind == "CS":
            cls = np.array([ws.cs_class(k.key, bird.link_pair) for k in keys])
        for wi in range(worlds):
            rng = np.random.default_rng([seed, bird.bird, ki, wi])
            cnt = ws.sim_counts(bird, kind, rng, rel)
            ns = ws.normal_scores(bird, cnt)
            r = R(ns, True)
            for method in methods:
                if method == "resid":  # continues the world's own rng, exactly as stage 2 did
                    obs = bank.rho(r)
                    null = null_resid(bank, r, gid, gsort, B, rng)
                elif method == "resid_nodetrend":
                    r0 = R(ns, False)
                    obs = bank.rho(r0)
                    null = null_resid(bank, r0, gid, gsort, B,
                                      np.random.default_rng([seed, bird.bird, ki, wi, 1]))
                elif method == "exact":
                    obs = bank.rho(r)
                    null = null_exact(bank, R, ns, gid, gsort, B,
                                      np.random.default_rng([seed, bird.bird, ki, wi, 2]))
                else:
                    raise ValueError(method)
                tally(table[kind][method], obs, null, nkey, cls)
                if kind == "C0":
                    pb = per_bird.setdefault(str(bird.bird), {})
                    tally(pb.setdefault(method, new_acc()), obs, null, nkey, None)
    return info


def pass_null(s):
    return bool(s["worlds"] > 0 and s["rate_any"] <= PASS_ANY and s["p05_rate"] <= PASS_P05)


def decide(S, seed, n_birds):
    """Registered decision rules (DIAGNOSTIC-WS.md)."""
    c0r = S["C0"]["resid"]
    exact_ok = all(pass_null(S[k]["exact"]) for k in ("C0", "CD", "CL"))
    nod_ok = pass_null(S["C0"]["resid_nodetrend"])
    if not (c0r["worlds"] > 0 and c0r["rate_any"] >= REPRODUCE_ANY):
        verdict = "NOT_REPRODUCED"
    elif exact_ok and nod_ok:
        verdict = "DETREND_LEAK_CONFIRMED"
    elif exact_ok:
        verdict = "EXACT_NULL_FIXES_OTHER_CAUSE"
    else:
        verdict = "EXACT_NULL_NOT_ENOUGH"
    cse = S["CS"]["exact"]
    outcomes = {
        "F1": bool(c0r["worlds"] > 0 and c0r["rate_any"] >= REPRODUCE_ANY),
        "F2": bool(c0r["down05_rate"] > c0r["up05_rate"]),
        "F3": nod_ok,
        "F4": exact_ok,
        "F5": pass_null(S["CW"]["exact"]),
        "F6": bool(cse["true_tested"] > 0 and cse["true_up05_rate"] >= 0.5),
        "F7": bool(cse["true_tested"] > 0 and cse["power_bh"] >= 0.5),
    }
    if seed == SEED_V1 and n_birds == 8:
        outcomes["F8"] = bool(abs(c0r["flags"] - V1_C0["flags"]) <= 0.05 * V1_C0["flags"]
                              and abs(c0r["any"] - V1_C0["any"]) <= 2)
    brier = {q: (FORECASTS[q] - float(v)) ** 2 for q, v in outcomes.items()}
    return {"verdict": verdict, "exact_null_passes_C0_CD_CL": exact_ok,
            "nodetrend_passes_C0": nod_ok, "outcomes": outcomes, "brier": brier,
            "brier_mean": sum(brier.values()) / len(brier)}


def fmt(x, nd=3):
    if isinstance(x, float):
        return "nan" if not np.isfinite(x) else ("%." + str(nd) + "f") % x
    return str(x)


def write_md(path, S, dec, birds_info, per_bird, seed, B, worlds, runtime):
    L = ["# Stage-2 calibration diagnostic: results", "",
         "MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in his name; no human "
         "expert has checked this output. Simulation only: no statistic was computed on real repeat "
         "numbers. Plan and rules: DIAGNOSTIC-WS.md.", "",
         "seed %d, %d worlds per bird and kind, %d permutations, runtime %.0f s" % (seed, worlds, B, runtime), "",
         "**Verdict: %s**" % dec["verdict"], "",
         "| kind | null | worlds | any BH flag | flags | key tests | p2 <= 0.05 | up <= 0.05 | down <= 0.05 | mean p2 | mean shift | p2 <= 0.05, keys >= %d pairs |" % BIG,
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for kind, _, methods in PLAN:
        for m in methods:
            s = S[kind][m]
            L.append("| %s | %s | %d | %d (%s) | %d | %d | %s | %s | %s | %s | %s | %s of %d |" % (
                kind, m, s["worlds"], s["any"], fmt(s["rate_any"]), s["flags"], s["tests"],
                fmt(s["p05_rate"]), fmt(s["up05_rate"]), fmt(s["down05_rate"]), fmt(s["mean_p2"]),
                fmt(s["mean_shift"], 4), fmt(s["p05_big_rate"]), s["tests_big"]))
    L += ["", "## True links (CS worlds)", "",
          "| null | true keys tested | p_up <= 0.05 | BH flags on true keys | off-target flags | mean FDP |",
          "|---|---|---|---|---|---|"]
    for m in PLAN[4][2]:
        s = S["CS"][m]
        L.append("| %s | %d | %s | %d (%s) | %d | %s |" % (m, s["true_tested"], fmt(s["true_up05_rate"]),
                                                     s["true_flag"], fmt(s["power_bh"]), s["off_flag"],
                                                     fmt(s["mean_fdp"])))
    L += ["", "## Independent worlds (C0) by bird", "",
          "| bird | keys | min keys for a BH flag | null | any | flags | p2 <= 0.05 |", "|---|---|---|---|---|---|---|"]
    for info in birds_info:
        pb = per_bird.get(str(info["bird"]), {})
        for m in PLAN[0][2]:
            if m in pb:
                s = finalize(pb[m])
                L.append("| %d | %d | %s | %s | %d | %d | %s |" % (info["bird"], info["keys"],
                                                              info.get("min_keys_for_any_bh_flag", "-"),
                                                              m, s["any"], s["flags"], fmt(s["p05_rate"])))
    L += ["", "## Forecasts", "", "| id | prior | outcome |", "|---|---|---|"]
    for q, v in dec["outcomes"].items():
        L.append("| %s | %.2f | %s |" % (q, FORECASTS[q], v))
    L += ["", "Brier: %.4f over %d graded." % (dec["brier_mean"], len(dec["outcomes"]))]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def run(out_dir, seed, worlds=WORLDS, B=B_DIAG):
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    birds, _, reports = rl.load_all(os.path.join(out_dir, "data"))
    result = {"seed": seed, "B": B, "worlds": worlds, "loader": reports, "birds_loaded": len(birds),
              "pinned_commit_of_data": rl.COMMIT}
    if len(birds) != 8:
        result["decision"] = {"verdict": "LOADER_STOP"}
        with open(os.path.join(out_dir, "diag_results.json"), "w") as fh:
            json.dump(result, fh, indent=1, default=float)
        print("LOADER_STOP: %d of 8 birds loaded" % len(birds), flush=True)
        return 0
    table, per_bird, infos = new_table(), {}, []
    for bird in birds:
        tb = time.time()
        infos.append(run_bird(bird, seed, worlds, B, table, per_bird))
        S = summarize(table)
        c0 = S["C0"]
        print("bird %d done in %.0f s: %d keys | C0 p2<=0.05 resid %s nodetrend %s exact %s" % (
            bird.bird, time.time() - tb, infos[-1]["keys"], fmt(c0["resid"]["p05_rate"]),
            fmt(c0["resid_nodetrend"]["p05_rate"]), fmt(c0["exact"]["p05_rate"])), flush=True)
        with open(os.path.join(out_dir, "diag_partial.json"), "w") as fh:
            json.dump({"birds_done": [i["bird"] for i in infos], "summary": S}, fh, indent=1,
                      default=float)
    S = summarize(table)
    dec = decide(S, seed, len(birds))
    runtime = time.time() - t0
    result.update({"birds": infos, "summary": S,
                   "per_bird_C0": {b: {m: finalize(a) for m, a in ms.items()} for b, ms in per_bird.items()},
                   "decision": dec, "runtime_s": runtime})
    with open(os.path.join(out_dir, "diag_results.json"), "w") as fh:
        json.dump(result, fh, indent=1, default=float)
    write_md(os.path.join(out_dir, "DIAG-RESULTS.md"), S, dec, infos, per_bird, seed, B, worlds, runtime)
    print("decision %s" % json.dumps(dec), flush=True)
    print(dec["verdict"], flush=True)
    return 0


def selftest():
    b = rl.synthetic_bird(np.random.default_rng(7), n_files=400)
    rel = ws.rel_positions(b)
    keys = ws.eligible_keys(b)
    r = np.random.default_rng(1).standard_normal(len(b.syl))
    d1 = float(np.nanmax(np.abs(KeyBank(keys).rho(r) - np.array([ws.within_r(r, k) for k in keys]))))
    cnt = ws.sim_counts(b, "C0", np.random.default_rng(2), rel)
    d2 = float(np.max(np.abs(Resid(b, rel)(ws.normal_scores(b, cnt)) - ws.residuals(b, cnt, rel))))
    print("selftest: %d keys; max |KeyBank - within_r| %.2e; max |Resid - residuals| %.2e" % (
        len(keys), d1, d2), flush=True)
    if not (d1 < 1e-9 and d2 < 1e-8):
        print("SELFTEST_FAILED", flush=True)
        return 1
    table, per_bird = new_table(), {}
    run_bird(b, 5, 2, 50, table, per_bird)
    S = summarize(table)
    for kind, _, methods in PLAN:
        for m in methods:
            s = S[kind][m]
            print("selftest %s %s: worlds %d, flags %d, p2<=0.05 %s" % (kind, m, s["worlds"], s["flags"],
                                                                    fmt(s["p05_rate"])), flush=True)
    return 0


def main(argv):
    if len(argv) > 1 and argv[1] == "selftest":
        return selftest()
    if len(argv) > 1 and argv[1] == "run":
        out_dir, seed = "out", SEED_V1
        if "--out-dir" in argv:
            out_dir = argv[argv.index("--out-dir") + 1]
        if "--seed" in argv:
            seed = int(argv[argv.index("--seed") + 1])
        return run(out_dir, seed)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

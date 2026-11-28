# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Pre-registered re-test of repeat-number links in Bengalese finch song.

Claim tested (Binwal and Veit 2026, bioRxiv 10.64898/2026.05.12.724669): repeat numbers of
adjacent and distant repeat phrases are correlated for specific phrase pairs, beyond a null in
which each phrase's repeat number is redrawn independently from its syllable's distribution
pooled over all of a bird's songs. That null ignores when songs were sung. This script asks
whether the links survive a TIME-LOCAL null that keeps slow state (drift over neighbouring
songs) and occurrence-order effects, and calibrates both nulls in simulated worlds built on the
birds' real phrase sequences. Plan: PREREG-REPEAT-LINKS.md.

Usage:
  python repeat_links.py selftest
  python repeat_links.py run --out-dir /out --seed 20261128
"""
import csv
import hashlib
import io
import json
import math
import os
import re
import sys
import time
import urllib.request

import numpy as np
from scipy import stats

COMMIT = "145f087ae345db72ee54a3e2054eeebceec9d16b"
RAW = "https://raw.githubusercontent.com/pbinwal/BV_2026/" + COMMIT + "/data/bird_%d_df.csv"
BIRDS = tuple(range(1, 9))
DMAX = 20
SAMPLE_MIN = 100
ALPHA = 0.05
M_PRIMARY = 5
M_SENS = (1, 2, 5, 10, 25)
N_NULL_REAL = 100
N_NULL_CAL = 50
WORLDS_PER_KIND = 6
KINDS = ("C0", "CD", "CL", "CDL")
PHI = 0.99
LAM = 0.6
FORECASTS = {"Q1": 0.90, "Q2": 0.60, "Q3": 0.75, "Q4": 0.50, "Q5": 0.20, "Q6": 0.35, "Q7": 0.85}


# ----------------------------------------------------------------------------- loading
def compress(song):
    """Runs of one character -> [(label, count)]. Runs of non-letters are dropped after
    compression, as the authors' token regex ([a-zA-Z])(\\d+) does."""
    out = []
    i, n = 0, len(song)
    while i < n:
        j = i
        while j < n and song[j] == song[i]:
            j += 1
        c = song[i]
        if ("a" <= c <= "z") or ("A" <= c <= "Z"):
            out.append((c, j - i))
        i = j
    return out


def natural_key(name):
    return [int(t) if k % 2 else t for k, t in enumerate(re.split(r"(\d+)", name))]


def parse_csv(text, bird):
    """Return (files, report). files: list of (wav_file, csv_row, tokens) with tokens non-empty."""
    csv.field_size_limit(1 << 30)
    text = text.lstrip("﻿")
    reader = csv.DictReader(io.StringIO(text))
    cols = [c.strip() for c in (reader.fieldnames or [])]
    report = {"bird": bird, "columns": cols}
    if "wav_file" not in cols or "song" not in cols:
        report["error"] = "missing wav_file or song column"
        return None, report
    files, nchar, nletter, nrows = [], 0, 0, 0
    for k, row in enumerate(reader):
        row = {(a or "").strip(): b for a, b in row.items()}
        nrows += 1
        s = (row.get("song") or "").strip()
        nchar += len(s)
        nletter += sum(1 for c in s if ("a" <= c <= "z") or ("A" <= c <= "Z"))
        toks = compress(s)
        if bird == 3:  # the authors relabel y as d after compression (z_test_corr.py)
            toks = [("d" if c == "y" else c, m) for c, m in toks]
        if toks:
            files.append(((row.get("wav_file") or "").strip(), k, toks))
    report.update({"rows": nrows, "files_with_phrases": len(files),
                   "letter_fraction": (nletter / nchar) if nchar else 0.0})
    if nchar == 0 or report["letter_fraction"] < 0.8:
        report["error"] = "song column is not a plain string of syllable letters"
        return None, report
    return files, report


class Bird:
    def __init__(self, bird, token_files):
        """token_files: list of token lists in analysis (time) order."""
        self.bird = bird
        labels = sorted({c for toks in token_files for c, _ in toks})
        self.labels = labels
        lab = {c: i for i, c in enumerate(labels)}
        syl, cnt, fil, occ, starts = [], [], [], [], [0]
        for f, toks in enumerate(token_files):
            seen = {}
            for c, m in toks:
                s = lab[c]
                syl.append(s)
                cnt.append(m)
                fil.append(f)
                occ.append(seen.get(s, 0))
                seen[s] = seen.get(s, 0) + 1
            starts.append(len(syl))
        self.syl = np.array(syl, dtype=np.int64)
        self.cnt = np.array(cnt, dtype=np.int64)
        self.fil = np.array(fil, dtype=np.int64)
        self.occ = np.array(occ, dtype=np.int64)
        self.starts = starts
        self.n_files = len(token_files)
        self.by_syl = {int(s): np.nonzero(self.syl == s)[0] for s in np.unique(self.syl)}
        self.pairs = build_pairs(self.syl, starts)
        rep = [s for s, idx in sorted(self.by_syl.items()) if self.cnt[idx].max() >= 2]
        self.repeat_syllables = rep
        self.loaded = set(rep[0::2])
        top = sorted(rep, key=lambda s: (-len(self.by_syl[s]), s))
        self.link_pair = tuple(top[:2]) if len(top) >= 2 else None
        self._opts = {}

    def opts(self, m):
        if m not in self._opts:
            self._opts[m] = donor_options(self, m)
        return self._opts[m]


def build_pairs(syl, starts, dmax=DMAX):
    """Keys (s1, s2, d): d = phrases in between (0 = adjacent). From each phrase, scan forward
    in the same song; record every phrase of another syllable until s1 recurs; record that
    next s1 phrase as the same-syllable pair and stop (the authors' fig_2_synth_control.py)."""
    keys = {}
    for f in range(len(starts) - 1):
        a, b = starts[f], starts[f + 1]
        for i in range(a, b):
            s1 = int(syl[i])
            for j in range(i + 1, b):
                d = j - i - 1
                if d > dmax:
                    break
                s2 = int(syl[j])
                ent = keys.setdefault((s1, s2, d), ([], []))
                ent[0].append(i)
                ent[1].append(j)
                if s2 == s1:
                    break
    return {k: (np.array(v[0], dtype=np.int64), np.array(v[1], dtype=np.int64))
            for k, v in sorted(keys.items())}


# ----------------------------------------------------------------------------- statistics
def spearman_rho(x, y):
    rx = stats.rankdata(x)
    ry = stats.rankdata(y)
    rx = rx - rx.mean()
    ry = ry - ry.mean()
    den = math.sqrt(float((rx * rx).sum()) * float((ry * ry).sum()))
    return float((rx * ry).sum() / den) if den > 0 else float("nan")


def spearman_p(r, n):
    if not np.isfinite(r):
        return float("nan")
    if abs(r) >= 1.0:
        return 0.0
    t = r * math.sqrt((n - 2) / (1.0 - r * r))
    return float(2.0 * stats.t.sf(abs(t), n - 2))


def bh(pvals, alpha=ALPHA):
    p = np.array([1.0 if not np.isfinite(v) else v for v in pvals], dtype=float)
    m = len(p)
    rej = np.zeros(m, dtype=bool)
    if m == 0:
        return rej
    order = np.argsort(p, kind="mergesort")
    passed = p[order] <= alpha * np.arange(1, m + 1) / m
    if passed.any():
        k = int(np.max(np.nonzero(passed)[0])) + 1
        rej[order[:k]] = True
    return rej


def z_p(obs, null_vals):
    v = np.asarray(null_vals, dtype=float)
    v = v[np.isfinite(v)]
    if len(v) < 2:
        return float("nan")
    sd = float(v.std(ddof=1))
    if sd == 0:
        return float("nan")
    z = (obs - float(v.mean())) / sd
    return float(stats.norm.sf(z)) if obs > 0 else float(stats.norm.cdf(z))


# ----------------------------------------------------------------------------- nulls
def nearest(files_s, i, k):
    """The k files in files_s (sorted positions) nearest to files_s[i], excluding it; ties go
    to the earlier file."""
    out, n, f = [], len(files_s), files_s[i]
    lo, hi = i - 1, i + 1
    while len(out) < k and (lo >= 0 or hi < n):
        if hi >= n or (lo >= 0 and f - files_s[lo] <= files_s[hi] - f):
            out.append(files_s[lo])
            lo -= 1
        else:
            out.append(files_s[hi])
            hi += 1
    return out


def donor_options(bird, m):
    """For each phrase: a list of 2m donor options from the 2m nearest songs (in time order)
    that contain the same syllable. Each option is a tuple of phrase indices: the donor song's
    phrase of that syllable with the same occurrence number if it has one, else all of the
    donor song's phrases of that syllable."""
    opts = [()] * len(bird.syl)
    for s, idx in bird.by_syl.items():
        per_file = {}
        for p in idx:
            per_file.setdefault(int(bird.fil[p]), []).append(int(p))
        files_s = sorted(per_file)
        pos = {f: i for i, f in enumerate(files_s)}
        for p in idx:
            f, o = int(bird.fil[p]), int(bird.occ[p])
            donors = nearest(files_s, pos[f], 2 * m)
            opts[int(p)] = tuple((per_file[g][o],) if o < len(per_file[g]) else tuple(per_file[g])
                                 for g in donors)
    return opts


def paper_null(bird, cnt, rng):
    """Each phrase's repeat number redrawn independently from its syllable's distribution
    pooled over all of the bird's songs; phrase order kept (the authors' synthetic control)."""
    new = np.empty_like(cnt)
    for s, idx in bird.by_syl.items():
        new[idx] = rng.choice(cnt[idx], size=len(idx), replace=True)
    return new


def time_local_null(bird, cnt, opts, rng):
    n = len(cnt)
    u = rng.random((n, 2))
    new = np.empty_like(cnt)
    for p in range(n):
        ol = opts[p]
        if ol:
            o = ol[int(u[p, 0] * len(ol))]
            new[p] = cnt[o[int(u[p, 1] * len(o))]]
        else:  # syllable sung in one song only: fall back to the pooled draw
            idx = bird.by_syl[int(bird.syl[p])]
            new[p] = cnt[idx[int(u[p, 0] * len(idx))]]
    return new


# ----------------------------------------------------------------------------- pipeline
def observed(bird, cnt):
    tested = []
    for key, (ix, iy) in bird.pairs.items():
        if len(ix) < SAMPLE_MIN:
            continue
        x, y = cnt[ix], cnt[iy]
        if len(np.unique(x)) < 2 or len(np.unique(y)) < 2:
            continue
        r = spearman_rho(x, y)
        tested.append({"key": key, "n": int(len(ix)), "rho": r, "p": spearman_p(r, len(ix))})
    return tested


def null_matrix(bird, cnt, sel, gen, n_null, rng):
    out = np.full((n_null, len(sel)), np.nan)
    for b in range(n_null):
        c = gen(cnt, rng)
        for j, t in enumerate(sel):
            ix, iy = bird.pairs[t["key"]]
            out[b, j] = spearman_rho(c[ix], c[iy])
    return out


def run_world(bird, cnt, rng, n_null, m=M_PRIMARY):
    """One single-bird analysis: step 1 BH on Spearman p, then z tests of step-1 keys
    against the paper null and the time-local null, each with BH over the step-1 keys."""
    tested = observed(bird, cnt)
    rej1 = bh([t["p"] for t in tested])
    sel = [t for t, k in zip(tested, rej1) if k]
    if not sel:
        return tested, sel, np.zeros(0, bool), np.zeros(0, bool)
    opts = bird.opts(m)
    nP = null_matrix(bird, cnt, sel, lambda c, r: paper_null(bird, c, r), n_null, rng)
    nT = null_matrix(bird, cnt, sel, lambda c, r: time_local_null(bird, c, opts, r), n_null, rng)
    lp = bh([z_p(t["rho"], nP[:, j]) for j, t in enumerate(sel)])
    lt = bh([z_p(t["rho"], nT[:, j]) for j, t in enumerate(sel)])
    return tested, sel, lp, lt


def sim_counts(bird, kind, rng, phi=PHI, lam=LAM):
    """Simulated repeat numbers on the bird's real phrase sequence and song order. Each phrase
    gets a Gaussian score mapped to its syllable's real repeat-number quantiles.
    C0: independent. CD: slow AR(1) state over songs (phi) loading lam on every other repeat
    syllable. CL: a song-level factor, independent across songs, loading lam on the link pair
    only. CDL: both, with the link pair also loaded on the slow state."""
    n, F = len(bird.syl), bird.n_files
    e = rng.standard_normal(n)
    g = e.copy()
    z = w = None
    if kind in ("CD", "CDL"):
        z = np.empty(F)
        z[0] = rng.standard_normal()
        eps = rng.standard_normal(F)
        sh = math.sqrt(1.0 - phi * phi)
        for t in range(1, F):
            z[t] = phi * z[t - 1] + sh * eps[t]
    if kind in ("CL", "CDL"):
        w = rng.standard_normal(F)
    pair = bird.link_pair or ()
    a1 = math.sqrt(1.0 - lam * lam)
    a2 = math.sqrt(max(1.0 - 2.0 * lam * lam, 0.0))  # CDL needs lam <= 0.707
    for p in range(n):
        s, f = int(bird.syl[p]), int(bird.fil[p])
        if kind == "CD" and s in bird.loaded:
            g[p] = lam * z[f] + a1 * e[p]
        elif kind == "CL" and s in pair:
            g[p] = lam * w[f] + a1 * e[p]
        elif kind == "CDL":
            if s in pair:
                g[p] = lam * z[f] + lam * w[f] + a2 * e[p]
            elif s in bird.loaded:
                g[p] = lam * z[f] + a1 * e[p]
    u = stats.norm.cdf(g)
    new = np.empty_like(bird.cnt)
    for s, idx in bird.by_syl.items():
        srt = np.sort(bird.cnt[idx])
        k = np.minimum((u[idx] * len(srt)).astype(np.int64), len(srt) - 1)
        new[idx] = srt[k]
    return new


def calibrate(birds, seed, worlds=WORLDS_PER_KIND, n_null=N_NULL_CAL):
    res = {k: {"worlds": 0, "any_LP": 0, "any_LT": 0, "true_tested": 0, "true_LT": 0,
               "true_LP": 0, "offtarget_LT_worlds": 0} for k in KINDS}
    for b in birds:
        for ki, kind in enumerate(KINDS):
            if kind in ("CL", "CDL") and b.link_pair is None:
                continue
            for wi in range(worlds):
                rng = np.random.default_rng([seed, b.bird, ki, wi])
                cnt = sim_counts(b, kind, rng)
                tested, sel, lp, lt = run_world(b, cnt, rng, n_null)
                r = res[kind]
                r["worlds"] += 1
                r["any_LP"] += int(lp.any())
                r["any_LT"] += int(lt.any())
                if kind in ("CL", "CDL"):
                    pair = set(b.link_pair)
                    is_true = lambda key: key[0] in pair and key[1] in pair  # noqa: E731
                    r["true_tested"] += sum(1 for t in tested if is_true(t["key"]))
                    r["true_LT"] += sum(1 for t, k in zip(sel, lt) if k and is_true(t["key"]))
                    r["true_LP"] += sum(1 for t, k in zip(sel, lp) if k and is_true(t["key"]))
                    r["offtarget_LT_worlds"] += int(any(k and not is_true(t["key"])
                                                        for t, k in zip(sel, lt)))
    for kind, r in res.items():
        nw = max(r["worlds"], 1)
        r["rate_any_LP"] = r["any_LP"] / nw
        r["rate_any_LT"] = r["any_LT"] / nw
        if kind in ("CL", "CDL"):
            r["power_LT"] = r["true_LT"] / r["true_tested"] if r["true_tested"] else float("nan")
            r["power_LP"] = r["true_LP"] / r["true_tested"] if r["true_tested"] else float("nan")
    ok = (res["C0"]["rate_any_LT"] <= 0.10 and res["CD"]["rate_any_LT"] <= 0.10
          and np.isfinite(res["CL"].get("power_LT", float("nan")))
          and res["CL"]["power_LT"] >= 0.50)
    return res, bool(ok)


def gain_partial(bird, cnt, key):
    """Descriptive: Spearman partial correlation of a key's pair given the song's mean normal
    score of all OTHER phrases (a song-level gain)."""
    ns = np.empty(len(cnt))
    for s, idx in bird.by_syl.items():
        ns[idx] = stats.norm.ppf(stats.rankdata(cnt[idx]) / (len(idx) + 1.0))
    F = bird.n_files
    fsum = np.bincount(bird.fil, weights=ns, minlength=F)
    fcnt = np.bincount(bird.fil, minlength=F)
    ix, iy = bird.pairs[key]
    f = bird.fil[ix]
    other = fcnt[f] - 2
    ok = other > 0
    if ok.sum() < 10:
        return float("nan")
    g = (fsum[f] - ns[ix] - ns[iy])[ok] / other[ok]
    x, y = cnt[ix][ok], cnt[iy][ok]
    rxy, rxg, ryg = spearman_rho(x, y), spearman_rho(x, g), spearman_rho(y, g)
    den = math.sqrt(max((1 - rxg * rxg) * (1 - ryg * ryg), 0.0))
    return float((rxy - rxg * ryg) / den) if den > 0 else float("nan")


def real_analysis(birds, birds_csv, seed):
    rng = np.random.default_rng([seed, 999])
    allt = []
    for b in birds:
        for t in observed(b, b.cnt):
            t["bird"] = b.bird
            allt.append(t)
    rej1 = bh([t["p"] for t in allt])
    sel = [t for t, k in zip(allt, rej1) if k]
    byb = {b.bird: b for b in birds}
    zp = {"paper": [], **{"tl%d" % m: [] for m in M_SENS}, "csv5": []}
    csvb = {b.bird: b for b in birds_csv}
    for b in birds:
        bs = [t for t in sel if t["bird"] == b.bird]
        if not bs:
            continue
        nP = null_matrix(b, b.cnt, bs, lambda c, r, b=b: paper_null(b, c, r), N_NULL_REAL, rng)
        for j, t in enumerate(bs):
            t["zp_paper"] = z_p(t["rho"], nP[:, j])
        for m in M_SENS:
            opts = b.opts(m)
            nT = null_matrix(b, b.cnt, bs, lambda c, r, b=b, o=opts: time_local_null(b, c, o, r),
                             N_NULL_REAL, rng)
            for j, t in enumerate(bs):
                t["zp_tl%d" % m] = z_p(t["rho"], nT[:, j])
        bc = csvb[b.bird]
        # the same keys in CSV row order (same songs, different time order)
        oc = bc.opts(M_PRIMARY)
        nC = null_matrix(bc, bc.cnt, bs, lambda c, r, b=bc, o=oc: time_local_null(b, c, o, r),
                         N_NULL_REAL, rng)
        for j, t in enumerate(bs):
            t["zp_csv5"] = z_p(t["rho"], nC[:, j])
        for t in bs:
            t["partial_gain"] = gain_partial(b, b.cnt, t["key"])
    for name in zp:
        rej = bh([t.get("zp_" + name, float("nan")) for t in sel])
        for t, k in zip(sel, rej):
            t["in_" + name] = bool(k)
    LP = [t for t in sel if t["in_paper"]]

    def surv(name, subset):
        return (sum(1 for t in subset if t["in_" + name]) / len(subset)) if subset else float("nan")

    far = [t for t in LP if t["key"][2] >= 2]
    out = {"tested_keys": len(allt), "step1_keys": len(sel), "n_LP": len(LP),
           "n_LP_far": len(far), "S": surv("tl%d" % M_PRIMARY, LP),
           "S_far": surv("tl%d" % M_PRIMARY, far),
           "S_by_m": {str(m): surv("tl%d" % m, LP) for m in M_SENS},
           "S_csv_order": surv("csv5", LP),
           "LP_positive": sum(1 for t in LP if t["rho"] > 0),
           "LP_negative": sum(1 for t in LP if t["rho"] <= 0),
           "by_distance": {}}
    for lab, lo, hi in (("d0", 0, 0), ("d1", 1, 1), ("d2-5", 2, 5), ("d6-20", 6, 20)):
        sub = [t for t in LP if lo <= t["key"][2] <= hi]
        out["by_distance"][lab] = {"n_LP": len(sub), "survive": surv("tl%d" % M_PRIMARY, sub)}
    out["keys"] = [{"bird": t["bird"], "syl1": byb[t["bird"]].labels[t["key"][0]],
                    "syl2": byb[t["bird"]].labels[t["key"][1]], "d": t["key"][2], "n": t["n"],
                    "rho": t["rho"], "p": t["p"], "zp_paper": t.get("zp_paper"),
                    **{"zp_tl%d" % m: t.get("zp_tl%d" % m) for m in M_SENS},
                    "zp_csv5": t.get("zp_csv5"), "partial_gain": t.get("partial_gain"),
                    "in_LP": t["in_paper"], "in_LT": t["in_tl%d" % M_PRIMARY]} for t in sel]
    return out


def grade(cal, cal_ok, real, n_loaded):
    if n_loaded < 4:
        return {"grade": "LOADER_STOP"}
    nLP, S, Sf = real["n_LP"], real["S"], real["S_far"]
    if nLP == 0:
        base = "NO_PAPER_LINKS"
    elif S >= 0.5:
        base = "LINKS_SURVIVE_LOCAL_STATE"
    elif S < 0.2:
        base = "LOCAL_STATE_EXPLAINS_MOST"
    else:
        base = "PARTIAL_SURVIVAL"
    if real["n_LP_far"] < 5:
        far = "TOO_FEW_DISTANT"
    elif Sf >= 0.5:
        far = "DISTANT_LINKS_SURVIVE"
    elif Sf < 0.2:
        far = "DISTANT_LINKS_LOCAL_STATE"
    else:
        far = "DISTANT_PARTIAL"
    pre = "" if cal_ok else "UNCALIBRATED_"
    outcomes = {"Q1": cal["CD"]["rate_any_LP"] >= 0.5, "Q2": cal_ok, "Q3": nLP >= 10,
                "Q4": bool(nLP and S >= 0.5), "Q5": bool(nLP and S < 0.2)}
    if real["n_LP_far"] >= 5:
        outcomes["Q6"] = Sf >= 0.5
    s1, s25 = real["S_by_m"]["1"], real["S_by_m"]["25"]
    if nLP:
        outcomes["Q7"] = s1 <= s25
    brier = {q: (FORECASTS[q] - float(v)) ** 2 for q, v in outcomes.items()}
    return {"grade": pre + base, "grade_distant": pre + far, "calibrated": cal_ok,
            "outcomes": {q: bool(v) for q, v in outcomes.items()}, "brier": brier,
            "brier_mean": sum(brier.values()) / len(brier)}


# ----------------------------------------------------------------------------- driver
def fetch(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                return r.read()
        except Exception as exc:  # noqa: BLE001
            err = exc
            time.sleep(10 * (k + 1))
    raise err


def load_all(data_dir):
    birds, birds_csv, reports = [], [], []
    os.makedirs(data_dir, exist_ok=True)
    for n in BIRDS:
        rep = {"bird": n, "url": RAW % n}
        try:
            blob = fetch(RAW % n)
        except Exception as exc:  # noqa: BLE001
            rep["error"] = "download failed: %s" % exc
            reports.append(rep)
            continue
        with open(os.path.join(data_dir, "bird_%d_df.csv" % n), "wb") as fh:
            fh.write(blob)
        rep["sha256"] = hashlib.sha256(blob).hexdigest()
        files, r2 = parse_csv(blob.decode("utf-8", errors="replace"), n)
        rep.update(r2)
        if files is None:
            reports.append(rep)
            continue
        srt = sorted(files, key=lambda t: (natural_key(t[0]), t[1]))
        rep["sorted_equals_csv_order"] = sum(1 for a, b in zip(srt, srt[1:]) if b[1] == a[1] + 1) / max(len(srt) - 1, 1)
        b = Bird(n, [t[2] for t in srt])
        bc = Bird(n, [t[2] for t in files])
        rep.update({"phrases": int(len(b.syl)), "syllables": len(b.labels),
                    "repeat_syllables": [b.labels[s] for s in b.repeat_syllables],
                    "link_pair_for_calibration": [b.labels[s] for s in b.link_pair] if b.link_pair else None,
                    "keys_with_n_ge_100": sum(1 for v in b.pairs.values() if len(v[0]) >= SAMPLE_MIN)})
        birds.append(b)
        birds_csv.append(bc)
        reports.append(rep)
    return birds, birds_csv, reports


def run(out_dir, seed):
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    birds, birds_csv, reports = load_all(os.path.join(out_dir, "data"))
    result = {"commit": COMMIT, "seed": seed, "loader": reports, "birds_loaded": len(birds)}
    if len(birds) < 4:
        result["grade"] = {"grade": "LOADER_STOP"}
        with open(os.path.join(out_dir, "repeat_links_results.json"), "w") as fh:
            json.dump(result, fh, indent=1)
        print("LOADER_STOP: %d birds loaded" % len(birds), flush=True)
        return 0
    cal, cal_ok = calibrate(birds, seed)
    result["calibration"] = cal
    result["calibration_ok"] = cal_ok
    print("calibration %s" % json.dumps(cal), flush=True)
    real = real_analysis(birds, birds_csv, seed)
    result["real"] = real
    result["grade"] = grade(cal, cal_ok, real, len(birds))
    result["runtime_s"] = time.time() - t0
    with open(os.path.join(out_dir, "repeat_links_results.json"), "w") as fh:
        json.dump(result, fh, indent=1, default=float)
    print("grade %s" % json.dumps(result["grade"]), flush=True)
    return 0


def synthetic_bird(rng, n_files=300):
    """A made-up bird for the self-test: 4 syllables, first-order phrase chain."""
    labs = "abcd"
    files = []
    for _ in range(n_files):
        toks, s = [], int(rng.integers(4))
        for _ in range(int(rng.integers(6, 12))):
            toks.append((labs[s], int(rng.integers(1, 6))))
            s = (s + 1 + int(rng.integers(3))) % 4
        files.append(toks)
    return Bird(0, files)


def selftest():
    rng = np.random.default_rng(7)
    b = synthetic_bird(rng)
    for kind in ("C0", "CL"):
        cnt = sim_counts(b, kind, np.random.default_rng(11))
        tested, sel, lp, lt = run_world(b, cnt, np.random.default_rng(12), 30)
        print("selftest %s: tested %d, step1 %d, LP %d, LT %d" % (kind, len(tested), len(sel),
                                                                   int(lp.sum()), int(lt.sum())),
              flush=True)
    return 0


def main(argv):
    if len(argv) > 1 and argv[1] == "selftest":
        return selftest()
    if len(argv) > 1 and argv[1] == "run":
        out_dir, seed = "out", 20261128
        if "--out-dir" in argv:
            out_dir = argv[argv.index("--out-dir") + 1]
        if "--seed" in argv:
            seed = int(argv[argv.index("--seed") + 1])
        return run(out_dir, seed)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

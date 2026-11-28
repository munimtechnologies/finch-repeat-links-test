# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Stage 2 of the finch repeat-link re-test: are the links pair-specific INSIDE a song?

Stage 1 (PREREG-REPEAT-LINKS.md, READING-REPEAT-LINKS.md) found that 92 of the 110 links the
rebuilt preprint pipeline reports survive a between-song time-local null, but that null leaked in
strong slow-state worlds, and no between-song null can separate a link between two phrase
instances from a factor shared by the whole song (the preprint's "joint factor"). This stage uses
only variation INSIDE songs, so anything constant within a song (slow state across songs, a
song-level gain or factor, song order) cannot produce it. Plan: AMENDMENT-1-WITHIN-SONG.md.

Statistic for a key (s1, s2, d) (pairs built exactly as in stage 1):
  1. normal scores of repeat numbers per syllable; residuals after a per-syllable regression on
     occurrence number (0, 1, 2+) and relative position in the song (linear and squared);
  2. per-song linear detrend over relative position (all phrases of the song);
  3. keep pairs from songs holding at least 2 pairs of the key; centre both sides on the song's
     mean over those pairs; Pearson correlation of the centred values = rho_W.
Null: residuals permuted among phrases of the same syllable inside the same song.

Usage:
  python within_song.py selftest
  python within_song.py run --out-dir /out --seed 20261129
"""
import hashlib
import json
import math
import os
import sys
import time

import numpy as np
from scipy import stats

import repeat_links as rl

STAGE1_URL = ("https://raw.githubusercontent.com/munimtechnologies/finch-repeat-links-test/"
              "main/results/repeat_links_results.json")
STAGE1_N_LP = 110
MIN_PAIRS = 30
MIN_SONGS = 10
B_REAL = 1000
B_CAL = 200
WORLDS = 10
KINDS = ("C0", "CD", "CL", "CW", "CS")
NULL_KINDS = ("C0", "CD", "CL", "CW")
LAM_S = 0.4
DLINK = 5
ALPHA = 0.05
FORECASTS = {"Q1": 0.60, "Q2": 0.70, "Q3": 0.65, "Q4": 0.10, "Q5": 0.50, "Q6": 0.70, "Q7": 0.40}


# ----------------------------------------------------------------------------- residuals
def rel_positions(bird):
    """Relative position of each phrase in its song: index / (phrases in song - 1)."""
    rel = np.zeros(len(bird.syl))
    for f in range(bird.n_files):
        a, b = bird.starts[f], bird.starts[f + 1]
        n = b - a
        rel[a:b] = np.arange(n) / max(n - 1, 1)
    return rel


def normal_scores(bird, cnt):
    ns = np.empty(len(cnt))
    for s, idx in bird.by_syl.items():
        ns[idx] = stats.norm.ppf(stats.rankdata(cnt[idx]) / (len(idx) + 1.0))
    return ns


def syllable_residuals(bird, v, rel):
    """Residuals of v after a per-syllable least-squares fit on [1, occ==1, occ>=2, rel, rel^2]."""
    r = np.empty(len(v))
    for s, idx in bird.by_syl.items():
        o = bird.occ[idx]
        x = rel[idx]
        X = np.column_stack([np.ones(len(idx)), o == 1, o >= 2, x, x * x]).astype(float)
        beta = np.linalg.lstsq(X, v[idx], rcond=None)[0]
        r[idx] = v[idx] - X @ beta
    return r


def song_detrend(r, starts, rel):
    """Remove each song's own mean and linear trend over relative position."""
    out = r.copy()
    for f in range(len(starts) - 1):
        a, b = starts[f], starts[f + 1]
        if b - a == 0:
            continue
        y = out[a:b] - out[a:b].mean()
        x = rel[a:b] - rel[a:b].mean()
        den = float(x @ x)
        out[a:b] = y - x * (float(x @ y) / den) if den > 0 else y
    return out


def residuals(bird, cnt, rel, detrend=True):
    r = syllable_residuals(bird, normal_scores(bird, cnt), rel)
    return song_detrend(r, bird.starts, rel) if detrend else r


# ----------------------------------------------------------------------------- statistic
class KeyW:
    """Pairs of one key from songs that hold at least 2 pairs of it."""

    def __init__(self, bird, key):
        self.key = key
        ix, iy = bird.pairs[key]
        f = bird.fil[ix]
        _, inv, cnts = np.unique(f, return_inverse=True, return_counts=True)
        keep = cnts[inv] >= 2
        self.n_all = int(len(ix))
        self.ix, self.iy = ix[keep], iy[keep]
        songs, self.g = np.unique(f[keep], return_inverse=True)
        self.n = int(keep.sum())
        self.n_songs = int(len(songs))
        self.gsize = np.bincount(self.g, minlength=self.n_songs).astype(float) if self.n else None

    def eligible(self):
        return self.n >= MIN_PAIRS and self.n_songs >= MIN_SONGS


def within_r(r, k):
    """Pearson correlation of song-centred residuals over the key's informative pairs."""
    if k.n < 3:
        return float("nan")
    x, y = r[k.ix], r[k.iy]
    xc = x - (np.bincount(k.g, weights=x, minlength=k.n_songs) / k.gsize)[k.g]
    yc = y - (np.bincount(k.g, weights=y, minlength=k.n_songs) / k.gsize)[k.g]
    den = math.sqrt(float(xc @ xc) * float(yc @ yc))
    return float(xc @ yc / den) if den > 1e-12 else float("nan")


def perm_groups(bird):
    gid = bird.fil * (len(bird.labels) + 1) + bird.syl
    return gid, np.argsort(gid, kind="stable")


def permute(r, gid, gsort, rng):
    """Shuffle values among members of the same group (same song and syllable)."""
    order = np.lexsort((rng.random(len(r)), gid))
    out = np.empty_like(r)
    out[gsort] = r[order]
    return out


def perm_pvalues(obs, null):
    """obs: (K,), null: (B, K). Returns (p_up, p_down, p_two); nan obs -> 1."""
    obs = np.asarray(obs, dtype=float)
    null = np.asarray(null, dtype=float)
    B = null.shape[0]
    nan = np.isnan(null)
    with np.errstate(invalid="ignore"):
        ge = np.sum(np.where(nan, -np.inf, null) >= obs[None, :], axis=0)
        le = np.sum(np.where(nan, np.inf, null) <= obs[None, :], axis=0)
    pu = (1.0 + ge) / (1.0 + B)
    pd = (1.0 + le) / (1.0 + B)
    p2 = np.minimum(1.0, 2.0 * np.minimum(pu, pd))
    bad = ~np.isfinite(obs)
    pu[bad], pd[bad], p2[bad] = 1.0, 1.0, 1.0
    return pu, pd, p2


def test_keys(bird, r, keys, B, rng):
    """Observed rho_W and B within-song permutation replicates for a list of KeyW."""
    gid, gsort = perm_groups(bird)
    obs = np.array([within_r(r, k) for k in keys])
    null = np.full((B, len(keys)), np.nan)
    for b in range(B):
        rp = permute(r, gid, gsort, rng)
        for j, k in enumerate(keys):
            null[b, j] = within_r(rp, k)
    return obs, null


# ----------------------------------------------------------------------------- simulation
def to_counts(bird, g):
    """Map Gaussian scores to each syllable's real repeat-number quantiles (as in stage 1)."""
    u = stats.norm.cdf(g)
    new = np.empty_like(bird.cnt)
    for s, idx in bird.by_syl.items():
        srt = np.sort(bird.cnt[idx])
        k = np.minimum((u[idx] * len(srt)).astype(np.int64), len(srt) - 1)
        new[idx] = srt[k]
    return new


def sim_counts(bird, kind, rng, rel):
    """C0, CD, CL: stage-1 worlds (rl.sim_counts). CW: within-song drift with a random slope per
    song shared by all syllables, plus an occurrence-number decline (no pair link). CS: each
    phrase of the second link syllable b loads LAM_S on the nearest preceding phrase of the first
    link syllable a in the same song, if at most DLINK phrases lie between them (a true
    pair-specific link)."""
    if kind in ("C0", "CD", "CL"):
        return rl.sim_counts(bird, kind, rng)
    n, F = len(bird.syl), bird.n_files
    e = rng.standard_normal(n)
    if kind == "CW":
        w = rng.standard_normal(F)
        g = 0.6 * w[bird.fil] * (2.0 * rel - 1.0) - 0.3 * np.minimum(bird.occ, 2) + 0.8 * e
        return to_counts(bird, g)
    if kind == "CS":
        g = e.copy()
        a, b = bird.link_pair
        sh = math.sqrt(1.0 - LAM_S * LAM_S)
        for f in range(F):
            last_a = -1
            for p in range(bird.starts[f], bird.starts[f + 1]):
                s = int(bird.syl[p])
                if s == a:
                    last_a = p
                elif s == b and last_a >= 0 and p - last_a - 1 <= DLINK:
                    g[p] = LAM_S * g[last_a] + sh * e[p]
        return to_counts(bird, g)
    raise ValueError(kind)


def cs_class(key, pair):
    """'true', 'induced' or 'off' for a key in a CS world with link pair (a, b)."""
    a, b = pair
    if key[0] == a and key[1] == b and key[2] <= DLINK:
        return "true"
    if key[0] == b and key[1] == b:
        return "induced"
    return "off"


def eligible_keys(bird):
    out = []
    for key, (ix, _) in bird.pairs.items():
        if len(ix) < rl.SAMPLE_MIN:
            continue
        k = KeyW(bird, key)
        if k.eligible():
            out.append(k)
    return out


def run_world(bird, keys, cnt, rel, B, rng):
    r = residuals(bird, cnt, rel)
    obs, null = test_keys(bird, r, keys, B, rng)
    p2 = perm_pvalues(obs, null)[2]
    return obs, rl.bh(list(p2))


def calibrate(birds, seed, worlds=WORLDS, B=B_CAL):
    res = {k: {"worlds": 0, "any": 0, "flags": 0} for k in KINDS}
    res["CS"].update({"true_tested": 0, "true_flag": 0, "off_flag": 0, "induced_flag": 0,
                      "fdp_sum": 0.0, "fdp_worlds": 0})
    for bird in birds:
        rel = rel_positions(bird)
        keys = eligible_keys(bird)
        if not keys:
            continue
        for ki, kind in enumerate(KINDS):
            if kind in ("CL", "CS") and bird.link_pair is None:
                continue
            for wi in range(worlds):
                rng = np.random.default_rng([seed, bird.bird, ki, wi])
                cnt = sim_counts(bird, kind, rng, rel)
                obs, rej = run_world(bird, keys, cnt, rel, B, rng)
                r = res[kind]
                r["worlds"] += 1
                r["any"] += int(rej.any())
                r["flags"] += int(rej.sum())
                if kind == "CS":
                    cls = [cs_class(k.key, bird.link_pair) for k in keys]
                    tested = [c == "true" and np.isfinite(o) for c, o in zip(cls, obs)]
                    r["true_tested"] += int(sum(tested))
                    r["true_flag"] += int(sum(1 for t, x in zip(tested, rej) if t and x))
                    off = int(sum(1 for c, x in zip(cls, rej) if c == "off" and x))
                    r["off_flag"] += off
                    r["induced_flag"] += int(sum(1 for c, x in zip(cls, rej) if c == "induced" and x))
                    counted = int(sum(1 for c, x in zip(cls, rej) if c != "induced" and x))
                    if counted:
                        r["fdp_sum"] += off / counted
                        r["fdp_worlds"] += 1
        print("calibrated bird %d (%d keys)" % (bird.bird, len(keys)), flush=True)
    for kind, r in res.items():
        r["rate_any"] = r["any"] / r["worlds"] if r["worlds"] else float("nan")
    cs = res["CS"]
    cs["power"] = cs["true_flag"] / cs["true_tested"] if cs["true_tested"] else float("nan")
    cs["mean_fdp"] = cs["fdp_sum"] / cs["fdp_worlds"] if cs["fdp_worlds"] else 0.0
    ok = all(res[k]["worlds"] > 0 and res[k]["rate_any"] <= 0.10 for k in NULL_KINDS)
    ok = ok and np.isfinite(cs["power"]) and cs["power"] >= 0.5 and cs["mean_fdp"] <= 0.10
    return res, bool(ok)


# ----------------------------------------------------------------------------- real data
def load_stage1(blob):
    """Stage-1 paper links (L_P) from the committed results file."""
    data = json.loads(blob.decode("utf-8"))
    real = data.get("real") or {}
    keys = [k for k in real.get("keys", []) if k.get("in_LP")]
    return data, real, keys


def real_analysis(birds, lp_keys, seed):
    byb = {b.bird: b for b in birds}
    primary, secondary = [], []
    for bird in birds:
        rel = rel_positions(bird)
        lab = {c: i for i, c in enumerate(bird.labels)}
        mine = [k for k in lp_keys if k["bird"] == bird.bird]
        elig = eligible_keys(bird)
        ekeys = {k.key: k for k in elig}
        lpk = []
        for k in mine:
            key = (lab.get(k["syl1"], -1), lab.get(k["syl2"], -1), int(k["d"]))
            kw = ekeys.get(key)
            if kw is None and key in bird.pairs:
                kw = KeyW(bird, key)
            lpk.append((k, kw))
        union = list(elig)
        for _, kw in lpk:
            if kw is not None and kw.key not in ekeys:
                union.append(kw)
        if not union:
            continue
        pos = {kw.key: j for j, kw in enumerate(union)}
        rng = np.random.default_rng([seed, 777, bird.bird])
        r = residuals(bird, bird.cnt, rel)
        obs, null = test_keys(bird, r, union, B_REAL, rng)
        pu, pd, p2 = perm_pvalues(obs, null)
        # descriptive: no per-song detrend (song mean still removed by centring)
        r0 = residuals(bird, bird.cnt, rel, detrend=False)
        lp_union = [kw for _, kw in lpk if kw is not None]
        obs0, null0 = test_keys(bird, r0, lp_union, B_REAL, np.random.default_rng([seed, 778, bird.bird]))
        pu0, pd0, _ = perm_pvalues(obs0, null0)
        pos0 = {kw.key: j for j, kw in enumerate(lp_union)}
        for k, kw in lpk:
            row = {"bird": bird.bird, "syl1": k["syl1"], "syl2": k["syl2"], "d": int(k["d"]),
                   "rho_stage1": k["rho"], "n_stage1": k["n"], "in_LT_stage1": bool(k.get("in_LT")),
                   "n_within": kw.n if kw else 0, "songs_within": kw.n_songs if kw else 0,
                   "testable": bool(kw is not None and kw.eligible())}
            if kw is not None:
                j = pos[kw.key]
                sgn = 1.0 if k["rho"] > 0 else -1.0
                row["rho_W"] = float(obs[j])
                row["p_dir"] = float(pu[j] if sgn > 0 else pd[j])
                j0 = pos0[kw.key]
                row["rho_W_nodetrend"] = float(obs0[j0])
                row["p_dir_nodetrend"] = float(pu0[j0] if sgn > 0 else pd0[j0])
            primary.append(row)
        for kw in elig:
            j = pos[kw.key]
            secondary.append({"bird": bird.bird, "syl1": bird.labels[kw.key[0]],
                              "syl2": bird.labels[kw.key[1]], "d": int(kw.key[2]),
                              "n_within": kw.n, "songs_within": kw.n_songs,
                              "rho_W": float(obs[j]), "p_two": float(p2[j])})
        print("real bird %d: %d L_P keys, %d eligible keys" % (bird.bird, len(lpk), len(elig)),
              flush=True)
    # primary family: testable L_P keys of all birds, one-sided in the stage-1 sign
    test = [row for row in primary if row["testable"]]
    rej = rl.bh([row["p_dir"] for row in test])
    for row, x in zip(test, rej):
        row["in_LW"] = bool(x)
    rej0 = rl.bh([row["p_dir_nodetrend"] for row in test])
    for row, x in zip(test, rej0):
        row["in_LW_nodetrend"] = bool(x)
    rej2 = rl.bh([row["p_two"] for row in secondary])
    lp_set = {(k["bird"], k["syl1"], k["syl2"], int(k["d"])) for k in lp_keys}
    for row, x in zip(secondary, rej2):
        row["flag"] = bool(x)
        row["in_LP_stage1"] = (row["bird"], row["syl1"], row["syl2"], row["d"]) in lp_set

    def share(rows, field="in_LW"):
        return (sum(1 for x in rows if x[field]) / len(rows)) if rows else float("nan")

    far = [x for x in test if x["d"] >= 2]
    out = {"n_LP": len(primary), "n_testable": len(test), "n_LW": sum(1 for x in test if x["in_LW"]),
           "S_W": share(test), "n_testable_far": len(far), "S_W_far": share(far),
           "S_W_nodetrend": share(test, "in_LW_nodetrend"),
           "same_sign": sum(1 for x in test if np.isfinite(x["rho_W"]) and x["rho_W"] * x["rho_stage1"] > 0),
           "by_distance": {}, "by_bird": {},
           "secondary_eligible": len(secondary), "secondary_flags": sum(1 for x in secondary if x["flag"]),
           "secondary_flags_new": sum(1 for x in secondary if x["flag"] and not x["in_LP_stage1"]),
           "keys": primary, "secondary": secondary}
    for lab, lo, hi in (("d0", 0, 0), ("d1", 1, 1), ("d2-5", 2, 5), ("d6-20", 6, 20)):
        sub = [x for x in test if lo <= x["d"] <= hi]
        out["by_distance"][lab] = {"testable": len(sub), "in_LW": sum(1 for x in sub if x["in_LW"])}
    for b in sorted(byb):
        sub = [x for x in test if x["bird"] == b]
        out["by_bird"][str(b)] = {"testable": len(sub), "in_LW": sum(1 for x in sub if x["in_LW"])}
    return out


def grade(cal, cal_ok, real, n_birds, stage1_ok):
    if n_birds < 4 or not stage1_ok:
        return {"grade": "LOADER_STOP"}
    nt, S, Sf = real["n_testable"], real["S_W"], real["S_W_far"]
    if nt < 20:
        base = "TOO_FEW_TESTABLE"
    elif S >= 0.5:
        base = "LINKS_WITHIN_SONG"
    elif S < 0.2:
        base = "LINKS_SONG_LEVEL"
    else:
        base = "MIXED_WITHIN_AND_SONG_LEVEL"
    if real["n_testable_far"] < 5:
        far = "TOO_FEW_FAR"
    elif Sf >= 0.5:
        far = "FAR_LINKS_WITHIN_SONG"
    elif Sf < 0.2:
        far = "FAR_LINKS_SONG_LEVEL"
    else:
        far = "FAR_MIXED"
    pre = "" if cal_ok else "UNCALIBRATED_"
    outcomes = {"Q1": cal_ok, "Q2": nt >= 60}
    if nt >= 20:
        outcomes["Q3"] = S >= 0.5
        outcomes["Q4"] = S < 0.2
    if real["n_testable_far"] >= 5:
        outcomes["Q5"] = Sf >= 0.5
        d0 = real["by_distance"]["d0"]
        if d0["testable"] >= 5:
            outcomes["Q6"] = d0["in_LW"] / d0["testable"] >= Sf
    outcomes["Q7"] = real["secondary_flags_new"] >= 5
    brier = {q: (FORECASTS[q] - float(v)) ** 2 for q, v in outcomes.items()}
    return {"grade": pre + base, "grade_far": pre + far, "calibrated": cal_ok,
            "outcomes": {q: bool(v) for q, v in outcomes.items()}, "brier": brier,
            "brier_mean": sum(brier.values()) / len(brier)}


# ----------------------------------------------------------------------------- driver
def run(out_dir, seed):
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    result = {"seed": seed, "stage1_url": STAGE1_URL}
    stage1_ok, lp_keys = False, []
    try:
        blob = rl.fetch(STAGE1_URL)
        result["stage1_sha256"] = hashlib.sha256(blob).hexdigest()
        _, s1real, lp_keys = load_stage1(blob)
        stage1_ok = s1real.get("n_LP") == STAGE1_N_LP and len(lp_keys) == STAGE1_N_LP
        result["stage1_n_LP"] = s1real.get("n_LP")
    except Exception as exc:  # noqa: BLE001
        result["stage1_error"] = str(exc)
    birds, _, reports = rl.load_all(os.path.join(out_dir, "data"))
    result["loader"] = reports
    result["birds_loaded"] = len(birds)
    if len(birds) < 4 or not stage1_ok:
        result["grade"] = {"grade": "LOADER_STOP"}
        with open(os.path.join(out_dir, "within_song_results.json"), "w") as fh:
            json.dump(result, fh, indent=1, default=float)
        print("LOADER_STOP: %d birds, stage-1 file ok %s" % (len(birds), stage1_ok), flush=True)
        return 0
    cal, cal_ok = calibrate(birds, seed)
    result["calibration"] = cal
    result["calibration_ok"] = cal_ok
    print("calibration %s ok %s" % (json.dumps(cal), cal_ok), flush=True)
    real = real_analysis(birds, lp_keys, seed)
    result["real"] = real
    result["grade"] = grade(cal, cal_ok, real, len(birds), stage1_ok)
    result["runtime_s"] = time.time() - t0
    with open(os.path.join(out_dir, "within_song_results.json"), "w") as fh:
        json.dump(result, fh, indent=1, default=float)
    print("grade %s" % json.dumps(result["grade"]), flush=True)
    print("S_W %s of %s testable" % (real["n_LW"], real["n_testable"]), flush=True)
    return 0


def selftest():
    rng = np.random.default_rng(7)
    b = rl.synthetic_bird(rng, n_files=400)
    rel = rel_positions(b)
    keys = eligible_keys(b)
    print("selftest: %d eligible keys, link pair %s" % (len(keys), b.link_pair), flush=True)
    for kind in ("C0", "CW", "CS"):
        cnt = sim_counts(b, kind, np.random.default_rng(11), rel)
        obs, rej = run_world(b, keys, cnt, rel, 100, np.random.default_rng(12))
        extra = ""
        if kind == "CS":
            cls = [cs_class(k.key, b.link_pair) for k in keys]
            extra = ", true keys %d flagged %d" % (cls.count("true"),
                                                   sum(1 for c, x in zip(cls, rej) if c == "true" and x))
        print("selftest %s: flagged %d of %d%s" % (kind, int(rej.sum()), len(keys), extra), flush=True)
    return 0


def main(argv):
    if len(argv) > 1 and argv[1] == "selftest":
        return selftest()
    if len(argv) > 1 and argv[1] == "run":
        out_dir, seed = "out", 20261129
        if "--out-dir" in argv:
            out_dir = argv[argv.index("--out-dir") + 1]
        if "--seed" in argv:
            seed = int(argv[argv.index("--seed") + 1])
        return run(out_dir, seed)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

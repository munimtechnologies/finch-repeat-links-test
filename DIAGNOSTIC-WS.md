# Diagnostic of the failed stage-2 calibration (registered 2026-11-29, before any run)

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in his name; no human expert
has checked this plan. Text CC BY 4.0, code Apache-2.0.

## Why

Stage 2 ([AMENDMENT-1-WITHIN-SONG.md](AMENDMENT-1-WITHIN-SONG.md), graded in
[READING-WITHIN-SONG.md](READING-WITHIN-SONG.md)) failed its own calibration: worlds with
independent repeat numbers (C0) flagged keys in 39 of 80 cases, 2,453 of 9,830 key tests. That
reading named a leading explanation without testing it: the per-song linear detrend makes
residuals of nearby phrases dependent (the residual covariance inside a song is minus
\(1/n + x_i x_j / S_{xx}\)), and permuting residuals inside song x syllable groups does not keep
that dependence. For pairs a few phrases apart, \(x_i x_j > 0\), so the observed within-song
correlation is pushed below its permutation null; keys with thousands of pairs can see a shift
of a few hundredths.

This is a **diagnostic, not an amendment.** It registers no new test of the birds and computes
nothing on their real repeat numbers. Those are used only as in stage 2's calibration: simulated
Gaussian scores are mapped to each syllable's real repeat-number quantiles. A new amendment (a
fixed within-song test) will be registered only after this diagnostic is read.

## What runs (diag_ws.py)

- Code under test: `within_song.py` and `repeat_links.py` exactly as they ran in job
  finch-within-song-v1. `gate_diag.py` refuses to run unless the copies on GitHub main have the
  pinned SHA-256 (0cf7a58c... and 0f39cfff..., CRLF normalised), and unless this file,
  `diag_ws.py`, `test_diag_ws.py` and `gate_diag.py` on GitHub equal the job's copies.
- Data: the eight birds at the authors' pinned commit 145f087 (downloaded, not redistributed).
  All 8 must load, or the run stops with LOADER_STOP.
- Worlds: the **same** simulated worlds as stage 2's calibration (seed 20261129, 10 worlds per
  bird and kind, kinds C0, CD, CL, CW, CS as defined in within_song.py; CL and CS only for
  birds with a link pair). The same eligible keys (983 over 8 birds). 200 permutations.
- Three nulls on each world:
  - `resid`: stage 2 as registered (residuals with detrend, permuted inside song x syllable),
    continuing the world's own random stream, so it should repeat stage 2's C0 numbers. Run on
    C0 only.
  - `resid_nodetrend`: the same without the per-song detrend (the statistic still centres each
    song). All kinds.
  - `exact`: normal scores (equivalently raw repeat numbers) permuted inside song x syllable,
    then residuals and detrend rebuilt for every permutation. This is an exact permutation test
    whenever repeat numbers are exchangeable inside each song x syllable group, which holds in
    C0, CD and CL (not in CW). All kinds.
- Measures per kind and null: worlds with any Benjamini-Hochberg flag (two-sided, level 0.05,
  over a bird's keys, as stage 2); flags; key tests; the share of key tests with two-sided
  p <= 0.05 (about 0.05 for a valid null with 200 permutations); the shares with one-sided
  p <= 0.05 upward and downward; mean p; mean shift (observed minus permutation mean); the
  p <= 0.05 share among keys with at least 1,000 pairs. For CS: true keys tested, share with
  upward p <= 0.05, BH flags on true keys, off-target flags, mean false-discovery proportion.
  Also, per bird, the smallest number of keys that must reach p = 1/201 together before BH can
  flag anything (with m keys: m / (201 x 0.05)).
- Speed: residuals and the statistic are computed in a vectorised form that the unit tests
  check against within_song.py's own functions (agreement to 1e-9), and the `resid` null
  reproduces within_song.py's permutation draws exactly.

## Decision rules (fixed now)

A null **passes** in a kind if at most 10% of worlds have any BH flag AND at most 7% of key tests
have two-sided p <= 0.05.

1. If `resid` in C0 has a BH flag in fewer than 30% of worlds: **NOT_REPRODUCED** (stage 2's
   failure did not repeat; nothing else is read).
2. Else, if `exact` passes in C0, CD and CL, and `resid_nodetrend` passes in C0:
   **DETREND_LEAK_CONFIRMED**.
3. Else, if `exact` passes in C0, CD and CL: **EXACT_NULL_FIXES_OTHER_CAUSE**.
4. Else: **EXACT_NULL_NOT_ENOUGH**.

CW (within-song drift) and CS (a true link) are reported but do not enter the verdict: no
within-song permutation is exact in CW, and stage 2's BH power is limited by 200 permutations
(above). What any later amendment must do with them (for example many more permutations, or a
key-level rather than family-level calibration) will be decided from these numbers and
registered before real data are read again.

## Forecasts (graded by diag_ws.py)

| id | statement | prior |
|---|---|---|
| F1 | `resid` in C0 flags in at least 30% of worlds (stage 2's failure repeats) | 0.95 |
| F2 | in C0 under `resid`, downward p <= 0.05 is more common than upward (the shift is negative) | 0.75 |
| F3 | `resid_nodetrend` passes in C0 | 0.60 |
| F4 | `exact` passes in C0, CD and CL | 0.70 |
| F5 | `exact` passes in CW | 0.30 |
| F6 | in CS under `exact`, at least half of true keys have upward p <= 0.05 | 0.80 |
| F7 | in CS under `exact`, BH flags at least half of true keys | 0.15 |
| F8 | with seed 20261129 and 8 birds, `resid` in C0 repeats stage 2 (flags within 5% of 2,453, worlds with a flag within 2 of 39) | 0.85 |

## Run

On MV2's own Inspiron runner (not the sealed container): `python gate_diag.py OUT`,
`python -m unittest -v test_diag_ws`, `python diag_ws.py selftest`,
`python diag_ws.py run --out-dir OUT --seed 20261129`. Outputs: `diag_results.json`,
`DIAG-RESULTS.md` and `diag_partial.json` (written after each bird). Results will be committed
under `results/diagnostic/` with a reading, whatever they show.

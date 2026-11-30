# Reading of the stage-2 calibration diagnostic

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human
expert has checked this reading yet. Text CC BY 4.0, code Apache-2.0.

Plan and rules: [DIAGNOSTIC-WS.md](DIAGNOSTIC-WS.md), committed before the job ran. Raw output:
`results/diagnostic/diag_results.json` (simulation only; it holds no repeat numbers from the
birds, only the loader's file hashes and counts). Every number below is re-derived from that
file by `test_reading_diagnostic.py`. Seed 20261129, 10 worlds per bird and kind, 8 birds, 200
permutations.

## Verdict: EXACT_NULL_FIXES_OTHER_CAUSE

Stage 2's within-song test ([READING-WITHIN-SONG.md](READING-WITHIN-SONG.md)) failed its own
calibration. This diagnostic first repeated that failure exactly (the registered `resid` null
flagged 39 of 80 independent worlds and 2453 key tests, the same as stage 2), then tried two
replacements. The exact null, which permutes the normal scores inside each song and syllable
and recomputes the whole statistic for every permutation, passed in all three exchangeable
kinds (C0, CD, CL). Dropping only the per-song detrend (`resid_nodetrend`) removed every
Benjamini-Hochberg flag but left 7.2% of key tests at two-sided p <= 0.05 in C0, just over the
7% the plan allowed, so by the registered rule the detrend is not the whole story.

A null passes in a kind if at most 10% of worlds have any BH flag and at most 7% of key tests
have two-sided p <= 0.05.

| kind | null | worlds | worlds with a flag | flags | key tests | two-sided p <= 0.05 | upward p <= 0.05 | downward p <= 0.05 | keys with 1000+ pairs at p <= 0.05 | passes |
|---|---|---|---|---|---|---|---|---|---|---|
| C0 | resid | 80 | 39 | 2453 | 9830 | 33.7% | 23.7% | 15.3% | 407 of 880 | fail |
| C0 | resid_nodetrend | 80 | 0 | 0 | 6303 | 7.2% | 6.3% | 5.8% | 38 of 702 | fail |
| C0 | exact | 80 | 0 | 0 | 9830 | 4.9% | 4.4% | 4.8% | 40 of 880 | pass |
| CD | resid_nodetrend | 80 | 0 | 0 | 5934 | 6.7% | 6.3% | 5.4% | 33 of 667 | pass |
| CD | exact | 80 | 0 | 0 | 9830 | 4.6% | 3.8% | 4.8% | 34 of 880 | pass |
| CL | resid_nodetrend | 80 | 0 | 0 | 6347 | 6.5% | 6.8% | 5.2% | 36 of 700 | pass |
| CL | exact | 80 | 0 | 0 | 9830 | 5.4% | 5.5% | 4.7% | 52 of 880 | pass |
| CW | resid_nodetrend | 80 | 24 | 519 | 4814 | 30.2% | 35.7% | 1.4% | 488 of 589 | fail |
| CW | exact | 80 | 0 | 0 | 9830 | 14.6% | 6.2% | 13.8% | 204 of 880 | fail |
| CS | resid_nodetrend | 80 | 0 | 0 | 6298 | 8.8% | 8.3% | 5.1% | 91 of 703 | fail |
| CS | exact | 80 | 0 | 0 | 9830 | 6.3% | 5.7% | 5.3% | 108 of 880 | pass |

C0: repeat numbers independent. CD and CL: other structure, still exchangeable within song and
syllable. CW: drift within a song (no within-song permutation is exact there). CS: a genuine
link. CW and CS are reported but do not enter the verdict.

## What we learned

1. **The registered null leaked in the opposite direction to our explanation.** We expected the
   detrend to push observed correlations below the null (forecast F2, 0.75). Under `resid` in
   C0 upward p <= 0.05 was the more common side (23.7% against 15.3%), and the leak sat mainly
   in keys with 1000 or more pairs (407 of 880 at p <= 0.05). Removing the detrend removed
   nearly all of it, but the mechanism we wrote down was wrong in sign.
2. **The exact null is calibrated where it should be,** at 4.6% to 5.4% in C0, CD and CL, and
   fails under within-song drift (CW, 14.6%, mostly downward), as forecast (F5 at 0.30).
3. **With 200 permutations the per-bird BH step can never flag a single key.** The smallest
   permutation p-value is 1/201, so BH at 0.05 over m keys flags nothing unless at least
   20m/201 keys (rounded up) all reach that floor at once. In worlds with a genuine link the
   exact null gave upward p <= 0.05 for 130 of 200 true keys (65.0%), yet BH flagged none
   (`resid_nodetrend`: 133 of 182, 73.1%, also none).

| bird | keys tested | keys that must reach p = 1/201 before BH flags any |
|---|---|---|
| 1 | 137 | 14 |
| 2 | 99 | 10 |
| 3 | 66 | 7 |
| 4 | 44 | 5 |
| 5 | 32 | 4 |
| 6 | 155 | 16 |
| 7 | 271 | 27 |
| 8 | 179 | 18 |

`resid_nodetrend` also returned results for fewer key tests than the other nulls (6303 of 9830
in C0); the output does not record why, and that must be understood before the null is used.

## What happens next

No new test of the birds' repeat numbers has been run. A corrected stage 2 can now be
registered with the exact null, restricted to the stage-1 links (about 100 keys across 8 birds
instead of 983), and with enough permutations that BH can act: at least 20m permutations for m
keys per bird. Its full-size calibration must pass before any real statistic is read. Stage 1
(READING-REPEAT-LINKS.md) is unchanged.

## Forecasts

| id | forecast (short) | prior | outcome | Brier |
|---|---|---|---|---|
| F1 | resid flags at least 30% of C0 worlds | 0.95 | true | 0.0025 |
| F2 | downward more common than upward under resid in C0 | 0.75 | false | 0.5625 |
| F3 | resid_nodetrend passes in C0 | 0.60 | false | 0.3600 |
| F4 | exact passes in C0, CD and CL | 0.70 | true | 0.0900 |
| F5 | exact passes in CW | 0.30 | false | 0.0900 |
| F6 | exact finds at least half of true keys at upward p <= 0.05 | 0.80 | true | 0.0400 |
| F7 | BH flags at least half of true keys under exact | 0.15 | false | 0.0225 |
| F8 | resid repeats stage 2 exactly | 0.85 | true | 0.0225 |

Mean Brier **0.149** over 8 graded forecasts.

## Limits

Simulation only, with Gaussian scores mapped onto each syllable's real quantiles; the world
kinds are ours, not a model of real finch song. The job ran on MV2's own machine with the
registered code. Carried out with AI agents working in MV2's name; no human expert has checked
it, and no author of the preprint has been contacted.

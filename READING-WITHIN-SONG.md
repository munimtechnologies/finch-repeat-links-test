# Reading stage 2 (within-song links): graded 2026-11-29

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in his name; no human expert
has checked this reading. Text CC BY 4.0.

**Registered grade: UNCALIBRATED_MIXED_WITHIN_AND_SONG_LEVEL (far keys: UNCALIBRATED_FAR_MIXED).**
The within-song test registered in [AMENDMENT-1-WITHIN-SONG.md](AMENDMENT-1-WITHIN-SONG.md) failed
its own calibration, and badly. Worlds with no link of any kind, including worlds where every
repeat number is independent, flagged links in about half of all cases. The real-data numbers
below are therefore descriptive only. **They are not evidence for or against links inside songs.**
The failure is in our statistic and its null, not in the preprint (Binwal and Veit 2026, bioRxiv
10.64898/2026.05.12.724669). Stage 1 ([READING-REPEAT-LINKS.md](READING-REPEAT-LINKS.md)) is
unchanged.

Job finch-within-song-v1 ran on MV2's own runner on the Inspiron (Ubuntu), 2026-11-28 20:01-21:33
UTC, not the sealed container. The public-code gate matched all five files on GitHub (SHA-256 in
the log). All 11 unit tests and the self-test passed. Eight birds loaded from the authors' pinned
commit 145f087 (not redistributed), seed 20261129. Results:
[results/within-song/within_song_results.json](results/within-song/within_song_results.json) (per-key
statistics only) and [results/within-song/gate_ws.json](results/within-song/gate_ws.json).

## Calibration (registered pass rule: at most 10% of null worlds with any flag; true-link power at least 0.5 with mean false-discovery proportion at most 0.10)

| world kind | what it holds | worlds | worlds with any flag | flags |
|---|---|---|---|---|
| C0 | independent repeat numbers | 80 | 39 (49%) | 2,453 |
| CD | slow state across songs | 80 | 40 (50%) | 2,532 |
| CL | a factor shared by the whole song | 80 | 38 (48%) | 2,299 |
| CW | within-song drift over position | 80 | 44 (55%) | 3,818 |
| CS | a true link inside songs | 80 | 43 (54%) | 2,521 (49 of 200 true keys; mean FDP 0.95) |

Each bird contributes 10 worlds per kind; the 8 birds hold 983 eligible keys in all. So in the
independent worlds, 2,453 of 9,830 key tests (25%) were flagged. With 200 permutations the smallest
p is 1/201, so Benjamini-Hochberg can only flag a bird's keys when many of them have very small
p-values at once. A rate near one half, with dozens of flags whenever there is one, therefore
points to a systematic shift that affects whole birds, not to chance.

**Leading explanation (not yet tested).** The statistic removes each song's mean and linear trend
over position from all of its phrases (step 3) before permuting. That makes residuals of phrases
close together in a song slightly dependent on each other. A null that shuffles the residuals among
phrases of the same syllable inside a song, at different positions, does not keep that dependence.
Keys with thousands of pairs can detect a shift of a few hundredths. If this is right, the fix is
an exact null: permute the raw repeat numbers inside each song-and-syllable group, then rebuild the
whole statistic (normal scores, residuals, detrend) for every permutation. That null is exact for
worlds C0, CD and CL, which are exchangeable inside songs. A diagnostic run must show this before
any new amendment is registered.

## Real data (descriptive only)

| quantity | value |
|---|---|
| stage-1 paper links (L_P) / testable inside songs | 110 / 101 |
| flagged inside songs (one-sided, BH 0.05): S_W | 45 of 101 (0.446) |
| far keys (distance at least 2): S_W_far | 16 of 49 (0.327) |
| without the per-song detrend: S_W | 0.465 |
| same sign as the stage-1 correlation | 76 of 101 |
| flagged by distance: 0 / 1 / 2-5 / 6-20 | 13 of 26 / 16 of 26 / 13 of 32 / 3 of 17 |
| secondary (all eligible keys, two-sided): flags / keys / not stage-1 links | 321 / 983 / 277 |

The secondary flag rate on real songs (321 of 983, 33%) is not far above the 25% that the same
procedure flags in independent worlds. No reading of how links work inside songs should be built
on these numbers.

## Forecasts, graded

| id | forecast | prior | outcome |
|---|---|---|---|
| Q1 | calibration passes | 0.60 | false |
| Q2 | at least 60 of the 110 keys testable | 0.70 | true (101) |
| Q3 | S_W at least 0.5 | 0.65 | false (0.446) |
| Q4 | S_W below 0.2 | 0.10 | false |
| Q5 | S_W_far at least 0.5 | 0.50 | false (0.327) |
| Q6 | adjacent share at least S_W_far | 0.70 | true (0.50 vs 0.327) |
| Q7 | at least 5 secondary flags not stage-1 links | 0.40 | true (277) |

Mean Brier 0.226 over 7. Q3, Q5 and Q7 are graded as registered, but with an uncalibrated test
they say nothing about the birds.

## What we learned

The registered calibration did its job: it stopped an invalid test before anyone read meaning into
it. The unit tests and the small self-test (21 keys, no flags in null worlds) passed. They could
not see a shift that only shows up with thousands of pairs on real song structure. Next time, the
calibration has to run at full size before the real data are read. That was the order here too:
the job computed calibration first and the grade marks everything uncalibrated.

## Limits

- The explanation above is a hypothesis; the diagnostic has not been run.
- The question this stage asked is still open: are the published repeat-number links between
  phrases inside a song, or between songs?
- The authors' data are not redistributed. No author has been contacted.

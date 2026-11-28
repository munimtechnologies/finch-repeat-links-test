# Reading: do the repeat-number links in Bengalese finch song survive slow state?

MV2, Munim, Inc. (mv2@munimtech.com). Written 2026-11-28 by AI agents working in MV2's name, after
the registered job finished. Not checked by a human expert. Text CC BY 4.0, code Apache-2.0.
Plan: [PREREG-REPEAT-LINKS.md](PREREG-REPEAT-LINKS.md) (registered before any data file was
opened); descriptive splits fixed before results: [NOTE-FULLTEXT.md](NOTE-FULLTEXT.md).
Raw output: [results/repeat_links_results.json](results/repeat_links_results.json); run log,
environment and gate record in `results/`. `python -m unittest -v test_reading_repeat_links`
checks every number below against the results file.

## Registered grade

**UNCALIBRATED_LINKS_SURVIVE_LOCAL_STATE**, distant keys **UNCALIBRATED_DISTANT_LINKS_SURVIVE**.

Calibration failed, so under the registered rules both grades are read as descriptive. Our
time-local null reported at least one link in 13 of 48 simulated slow-state worlds (0.271; the
limit was 0.10).

## How it was run

Run on the Inspiron (Ubuntu laptop) with MV2's own runner (`results/run-log.txt`), not in the sealed
MV2-Compete container. Same code, same pins (Python 3.12.16, numpy 2.1.3, scipy 1.14.1) and same
seed (20261128). The registration gate confirmed that the plan and all four code files were public
and byte-identical before the job ran (`results/gate_rl.json`). All 13 unit tests and the self-test
passed. The job ran from 11:36:07Z to 13:32:12Z on 2026-11-28. A sealed copy is not queued, so
there is nothing to compare against yet. All 8 birds in the authors' repository loaded (commit
145f087), 657, 500, 985, 788, 501, 300, 285 and 228 songs. The authors' data are not
redistributed here.

## Calibration (simulated worlds on each bird's real phrase sequences and song order)

| world | worlds | paper pipeline found any link | time-local pipeline found any link | power on true keys (paper / time-local) |
|---|---|---|---|---|
| C0: independent repeat numbers | 48 | 4 (0.083) | 4 (0.083) | - |
| CD: slow AR(1) state over songs only (phi 0.99, loading 0.6) | 48 | 42 (0.875) | 13 (0.271) | - |
| CL: true within-song link (song-level factor on one pair) | 48 | 48 | 48 | 460 / 460 of 525 (0.876 / 0.876) |
| CDL: both | 48 | 48 | 48 | 493 / 481 of 513 (0.961 / 0.938) |

Two things follow.

1. **The published test cannot tell slow state from a link.** The rebuilt preprint pipeline (the
   synthetic control, then BH) reported links in 42 of 48 worlds that had no link inside any song,
   only a state that drifts slowly from song to song. This is a calibrated result in its own right
   (forecast Q1, 0.90, came true).
2. **Our time-local null removes most of that, but not enough.** It cut the false-link rate in
   slow-state worlds from 0.875 to 0.271. That is still above the registered 0.10. With a state
   this persistent (phi 0.99), donor songs within 5 positions still differ a little from the
   song itself, and with thousands of phrase pairs per key a small leftover correlation is enough
   to pass. In CL worlds, 13 of 48 also had an off-target link. That fits BH, which controls the
   false-discovery rate rather than the chance of any single false link. Power to find a real
   within-song link was the same for both pipelines (0.876).

## Real data

- 674 keys (bird, syllable 1, syllable 2, distance) were tested. 110 passed step 1 and all 110
  passed the paper-null z test: **|L_P| = 110** (63 positive, 47 negative correlations).
- **S = 92 / 110 = 0.836** survive the time-local null (m = 5, 10 donor songs). **S_far = 43 / 55
  = 0.782** for keys 2 or more phrases apart.
- By distance: adjacent (d 0) 25 of 27, d 1 24 of 28, d 2-5 22 of 33, d 6-20 21 of 22.
- Window size (descriptive): S = 82, 91, 92, 93 and 93 of 110 for m = 1, 2, 5, 10 and 25. The
  narrower the window of donor songs, the more links the null absorbs (Q7 true), but even with
  only the 2 nearest songs as donors, 82 of 110 survive.
- Song order from CSV rows instead of file names: S = 0.836, unchanged.
- Sign: 53 of 63 positive and 39 of 47 negative links survive. A song-level gain explains little:
  for every key, the partial correlation given the song's mean score of all other phrases has
  the same sign as the raw rho and is at most 0.067 away from it (`partial_gain` in the keys
  list).
- The 18 links that did not survive are weak ones: their median |rho| is 0.121, and none is above
  0.27. The strongest links all survive, for example b to e adjacent in bird 1 (rho 0.674,
  n 5,349) and the negative adjacent links of -0.709 and -0.663.
- Per bird (birds with at least 3 links): bird 1 37 of 46, bird 2 9 of 9, bird 3 9 of 10, bird 4
  10 of 14, bird 5 1 of 4, bird 6 18 of 18, bird 8 7 of 7 (bird 7: 1 of 2). Bird 5 is the one bird
  where most links look like slow state.
- Without birds 7 and 8 (the repository holds 8 birds; the preprint analyses 6): 84 of 101 =
  0.832.

### Splits fixed before results (NOTE-FULLTEXT.md)

- **S_self = 24 / 27 = 0.889** (a phrase and the next phrase of the same syllable) against
  **S_distinct = 68 / 83 = 0.819**. We expected same-syllable keys, the ones slow state should
  inflate most, to survive *less*. They survived more. F8 (0.70) was false.
- **S_rep = 65 / 79 = 0.823** after dropping the 31 keys with a syllable labelled i. |S_rep - S| =
  0.014, so F9 (0.80) was true. Caution: label i is a repeat syllable in birds 3, 4, 5 and 6, and
  the data do not say whether it marks introductory notes. As fixed in the note, we used the label
  and did not substitute another.
- These split counts were tallied from the keys list by the agents writing this reading.
  `test_reading_repeat_links.py` recomputes them from the results file, and `readout_splits.py`
  (committed before results) gives the same quantities.

## Forecasts (Brier)

| forecast | p | outcome | Brier |
|---|---|---|---|
| Q1 paper pipeline fires in at least 50% of CD worlds | 0.90 | true | 0.0100 |
| Q2 calibration passes | 0.60 | false | 0.3600 |
| Q3 at least 10 paper links | 0.75 | true | 0.0625 |
| Q4 S at least 0.5 | 0.50 | true | 0.2500 |
| Q5 S below 0.2 | 0.20 | false | 0.0400 |
| Q6 S_far at least 0.5 | 0.35 | true | 0.4225 |
| Q7 S at m 1 at most S at m 25 | 0.85 | true | 0.0225 |
| F8 S_self below S_distinct | 0.70 | false | 0.4900 |
| F9 S_rep within 0.1 of S | 0.80 | true | 0.0400 |

Mean Brier 0.1668 over the registered Q1-Q7, and 0.1886 over all nine. Our largest misses: we gave
distant links only a 35% chance of surviving, and we expected same-syllable links to be the weak
ones.

## What it means

- **New and calibrated:** the published statistical evidence on its own cannot separate links
  inside a song from a state shared by songs sung close in time. In simulated worlds on these
  birds' own phrase sequences, the rebuilt published pipeline reported links in 87.5% of
  slow-state-only worlds.
- **New but not calibrated:** on the real songs, most links (92 of 110), including 43 of 55
  distant ones, are far stronger than anything a null that keeps the state of the 10 nearest songs
  produces. The links that fail are the weakest. Our null leaks in strong slow-state worlds, so
  this is evidence leaning toward real within-song links, not a calibrated confirmation. The
  surviving links include every link with |rho| above 0.27 (up to 0.71). We think slow state of
  the simulated strength is an unlikely explanation for most of them, but that judgement was not
  registered.
- **Not tested:** whether a link is specific to a pair of phrase instances, or is a song-wide
  factor shared by several phrases (the preprint's "joint factor"). Both survive a between-song
  null. A within-song test (shuffling repeat numbers among phrases of the same syllable inside each
  song, with occurrence-order effects modelled) would separate them. It is not registered yet.

## Limits

Six worlds per kind per bird. Song order comes from file names. We reimplemented the pipeline
from the authors' public code, and our distance-resolved keys differ from the preprint's counts
(13 of 28 adjacent pairs, 40 of 94 any-distance pairs), so the comparison is descriptive. One
model of slow state was simulated (one AR(1) state, same-sign loadings), and real state could be
stronger or structured differently. The job ran outside the sealed container. Work carried out
with AI agents working in MV2's name; no human expert has checked it.

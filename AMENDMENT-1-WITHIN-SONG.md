# Amendment 1 (stage 2): are the finch repeat-number links pair-specific inside a song?

MV2, Munim, Inc. (mv2@munimtech.com). Registered 2026-11-28 by AI agents working in MV2's name.
Text CC BY 4.0, code Apache-2.0. Not checked by a human expert.

**Registered AFTER the stage-1 results were seen.** We know the 110 stage-1 paper links (L_P),
their raw Spearman rho and which survived the between-song time-local null
([READING-REPEAT-LINKS.md](READING-REPEAT-LINKS.md)). No within-song statistic of any kind has been
computed on the real songs, by us or by the job, before this file and the code were made public.
The job's gate (`gate_ws.py`) refuses to download data or compute anything until this file and the
code on GitHub main match the job's copies.

## 1. Why a stage 2

Stage 1 left two things open. (a) The between-song null leaked in strong slow-state worlds (13 of
48), so "92 of 110 links survive" is descriptive. (b) No between-song null can separate a link
between two phrase instances (this phrase of b is long because the phrase of e just before it was
long) from a factor that is shared by the whole song (the preprint's "joint factor"). Both answer
the same way to anything that differs between songs. A test that only uses variation **inside**
songs is immune to (a) by construction and separates (b): anything constant within a song cannot
produce a within-song correlation.

## 2. Statistic

Pairs for a key (bird, s1, s2, d) are built exactly as in stage 1 (`repeat_links.build_pairs`,
d <= 20, songs from the authors' pinned commit 145f087).

1. Repeat numbers become normal scores within each syllable (ranks / (n + 1)).
2. Per syllable, least-squares residuals on [1, occurrence = 1, occurrence >= 2, relative
   position, relative position squared] (relative position = phrase index / (phrases in song - 1);
   the preprint reports position effects on repeat number).
3. Per song, the residuals of all phrases lose their song mean and their linear trend over relative
   position.
4. Only pairs from songs that hold at least 2 pairs of the key are used. Both sides are centred on
   the song's mean over those pairs; rho_W is the Pearson correlation of the centred values.
5. A key is **testable** if it has at least 30 such pairs from at least 10 songs.

**Null:** the step-3 residuals are permuted among phrases of the same syllable inside the same
song (1,000 permutations on real data, 200 in calibration), and rho_W is recomputed. P values are
(1 + count as or more extreme) / (1 + B).

## 3. Tests

- **Primary family:** the testable keys among the 110 stage-1 L_P keys (read by the job from
  `results/repeat_links_results.json` on main; it must hold n_LP = 110 or the job stops). One-sided
  p in the direction of the key's stage-1 rho. Benjamini-Hochberg at 0.05 over the family, all birds
  pooled. Flagged keys = L_W. **S_W = |L_W| / testable keys**; **S_W_far** for keys with d >= 2.
- **Secondary (descriptive):** every key with at least 100 pairs that is testable, two-sided p,
  BH at 0.05 pooled over birds; how many flags are keys that were not stage-1 links.
- **Descriptive only:** S_W without step 3's per-song detrend (the song mean is still removed by
  centring); counts by distance class (0, 1, 2-5, 6-20) and by bird; how many testable keys have
  rho_W of the same sign as stage-1 rho.

## 4. Calibration (same job, before the grade is read)

Simulated repeat numbers on each bird's real phrase sequences, 10 worlds per kind per bird, seed
20261129. Each world: all testable keys of the bird, two-sided p, BH at 0.05 within the bird.
- **C0** independent; **CD** slow AR(1) state over songs (phi 0.99, loading 0.6 on every other
  repeat syllable); **CL** a song-level factor on the link pair (loading 0.6). C0, CD and CL are the
  stage-1 generators. Here CL is a NULL world: a factor shared by the whole song.
- **CW** (null): within-song drift, a random slope per song over relative position shared by all
  syllables (score 0.6 w (2 x - 1), w ~ N(0, 1) per song) plus an occurrence decline (-0.3 per
  occurrence, up to 2), noise 0.8.
- **CS** (true link): each phrase of b (second syllable of the link pair) loads 0.4 on the score of
  the nearest preceding phrase of a in the same song if at most 5 phrases lie between them. True
  keys: (a, b, d <= 5). Keys (b, b, any d) share an a and are "induced": counted neither as true
  nor as false. Every other key is off-target.

Calibration passes if in each of C0, CD, CL and CW at most 10% of worlds have any flagged key, and
in CS at least 50% of tested true keys are flagged and the mean false-discovery proportion
(off-target flags / non-induced flags, over worlds with a flag) is at most 0.10. (Stage 1 lesson:
we calibrate the family-wise rate only in worlds with no link, and the FDR where links exist.)

## 5. Grades (exact rules)

- Fewer than 4 birds load, or the stage-1 file does not give 110 L_P keys: **LOADER_STOP**.
- Fewer than 20 testable keys: **TOO_FEW_TESTABLE**.
- S_W >= 0.5: **LINKS_WITHIN_SONG** (most links work between phrase instances inside songs).
  S_W < 0.2: **LINKS_SONG_LEVEL** (most links are not visible inside songs: a song-level factor,
  slow state, or too little power inside songs). Otherwise **MIXED_WITHIN_AND_SONG_LEVEL**.
- Secondary on S_W_far (at least 5 testable far keys, else TOO_FEW_FAR): FAR_LINKS_WITHIN_SONG
  (>= 0.5), FAR_LINKS_SONG_LEVEL (< 0.2), FAR_MIXED.
- If calibration fails, every grade gets the prefix UNCALIBRATED_ and is read as descriptive.

## 6. Forecasts (Brier-scored)

Q1 calibration passes: 0.60. Q2 at least 60 of the 110 keys are testable: 0.70. Q3 S_W >= 0.5
(scored if at least 20 testable): 0.65. Q4 S_W < 0.2: 0.10. Q5 S_W_far >= 0.5 (scored if at least 5
testable far keys): 0.50. Q6 the share flagged among testable adjacent (d 0) keys is at least S_W_far
(scored if at least 5 of each): 0.70. Q7 at least 5 secondary flags are keys that were not stage-1
links: 0.40.

Why these numbers: in stage 1, a song-level gain moved no key's partial correlation by more than
0.067, which points to links below the song level, and our stage-1 lesson is that strong effects
usually survive stricter nulls. Against that, only songs that repeat a key at least twice carry
information here, so power is lower than in stage 1.

## 7. What would be new

No published test separates within-song from between-song repeat-number links in Bengalese finch
song (searches on 2026-11-28 found only the preprint, Binwal and Veit 2026, bioRxiv
10.64898/2026.05.12.724669, its code, our stage 1, and older syntax models: Jin and Kozhevnikov
2011, PLoS Comput Biol, and Wittenbach et al. 2015, PLoS Comput Biol, which model repeats one
phrase at a time). LINKS_WITHIN_SONG would be the first evidence that the links act between phrase
instances inside a song, which no song-level "joint factor" and no slow state can produce. And a
first-order syntax model with independent repeat numbers cannot produce them either.
LINKS_SONG_LEVEL would say the published links live between songs, which fits a song-level factor
and leaves slow state open.

## 8. Limits fixed in advance

Calibration covers linear within-song drift only; a strongly curved drift that differs from song
to song could leak. The residual permutation (residuals computed once, then permuted) is an
approximation. Only songs with repeated keys carry information, so a song-level verdict can also
mean low power; the CS power and the per-key n are reported to judge that. The job runs on MV2's
Inspiron runner, not the sealed container. The authors' data are downloaded from their pinned
commit and never redistributed.

## 9. Files and job

`within_song.py` (statistic, calibration, grade), `test_within_song.py` (unit tests, run in the
job), `gate_ws.py`, and stage 1's `repeat_links.py` (imported, unchanged). Job: gate, unit tests,
self-test, then `python within_song.py run --out-dir <out> --seed 20261129`.

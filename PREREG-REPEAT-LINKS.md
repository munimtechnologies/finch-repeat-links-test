# Pre-registration: do the repeat-number links in Bengalese finch song survive slow state?

MV2, Munim, Inc. (mv2@munimtech.com). Registered 2026-11-28 by AI agents working in MV2's name,
BEFORE any data file was opened, by us or by the job. Text CC BY 4.0, code Apache-2.0. Not yet
checked by a human expert. Part of MV2's calibrated re-tests of animal-communication claims
(github.com/munimtechnologies/calibrated-animal-claims) and a follow-up to his birdsong study
(github.com/munimtechnologies/birdsong-mi-decay-test), where each Bengalese finch's own
finite-memory syntax reproduced the "hierarchy" signature in mutual-information decay.

## 1. The claim

Binwal and Veit 2026, "Syllable repetition reveals links between distant phrases in birdsong",
bioRxiv 10.64898/2026.05.12.724669 (CC BY), report that the repeat numbers of adjacent and
distant repeat phrases in Bengalese finch song "can be correlated across specific pairs of
phrases", which challenges syntax models where each phrase's repeat number is set
independently, and they propose a joint factor that controls several nonadjacent phrases. If
true, this is a long-range dependency in a species whose syntax is usually modelled as a Markov
chain.

What we have read: the abstract (Europe PMC PPR1209728) and the public code at
github.com/pbinwal/BV_2026, commit 145f087ae345db72ee54a3e2054eeebceec9d16b (scripts
fig_2_synth_control.py, z_test_corr.py, fig_2_c.py, get_repeat_data.py, fig_3_gh_time.py, the
README and data/NOTES.txt). We have NOT read the full text (bioRxiv refused automated access on
2026-11-27/28) and have NOT opened any data file; we know only file names and byte sizes. If the
full text shows a control that already answers our question, we will say so in the reading and
grade the registered test anyway.

## 2. Why the existing control may not answer it

In the public code, the synthetic control keeps each song's phrase order and redraws every
phrase's repeat number independently from that syllable's repeat distribution pooled over all
of the bird's songs (100 datasets), and each observed Spearman correlation is z-tested against
it after a Benjamini-Hochberg (BH) step on the raw p values. That null removes everything that
links phrases within a song, but it also removes everything songs sung close together share:
slow drift in arousal, motivation or time of day, and effects of a phrase's occurrence number in
the song. Any of these makes repeat numbers of two syllables co-vary across songs without any
link between phrases inside a song. The authors test time of day separately (2-hour blocks,
Bonferroni), but the correlation tests do not condition on when a song was sung.

## 3. Question and nulls

Do the links found with the authors' null (L_P) survive a **time-local null** (L_T)?

- **Paper null (P):** as above (redraw from the pooled per-syllable distribution).
- **Time-local null (T, m songs):** songs are put in time order by a natural sort of `wav_file`
  (digit runs compared as numbers). For each phrase of syllable X in song t, a donor song is
  drawn uniformly from the 2m songs nearest to t in that order that contain X (excluding t;
  ties to the earlier song). The phrase takes the donor's repeat number of its X phrase with the
  same occurrence number, or of a uniformly drawn X phrase if the donor has fewer. Each phrase
  draws its own donor. This keeps slow state on the scale of m songs and occurrence-order
  effects, and removes every link inside a song. Primary m = 5 (10 donors).

## 4. Pipeline (mirrors the authors' code)

1. Each song string is compressed to phrases (runs of one letter; runs of non-letters dropped
   after compression). Bird 3: label y is relabelled d after compression, as in z_test_corr.py.
2. Keys (bird, s1, s2, d), d = phrases in between (0 = adjacent), d <= 20: from each phrase of
   s1, scan forward in the song, recording every phrase of another syllable until s1 recurs;
   record that next s1 phrase as the same-syllable pair and stop.
3. A key is tested if it has at least 100 pairs and both sides vary. Spearman rho and its
   t-approximation p value.
4. Step 1: BH at 0.05 over all tested keys of all birds pooled.
5. Step 2: for step-1 keys, z = (rho - null mean) / null SD over 100 null datasets, one-sided by
   the sign of rho; BH at 0.05 over the step-1 keys of all birds. With the paper null this gives
   L_P; with the time-local null (m = 5) it gives L_T. A z p value that cannot be computed counts
   as 1.
6. **Primary statistic:** S = |L_P and L_T| / |L_P|, the share of paper-style links that survive.
   **Secondary:** S_far, the same for keys with d >= 2 ("distant").

## 5. Calibration (same job, before the grade is read)

Simulated repeat numbers on each loaded bird's real phrase sequences and song order. Each
phrase gets a Gaussian score mapped to its syllable's real repeat-number quantiles. 6 worlds per
kind per bird, 50 null datasets per null, single-bird BH families, seed 20261128.
- **C0:** independent scores (the paper null itself).
- **CD (slow state only):** AR(1) state over songs, phi = 0.99, loading 0.6 on every other
  repeat syllable (sorted labels, starting with the first). No link inside a song beyond the
  shared state.
- **CL (true link):** a song-level factor, independent across songs, loading 0.6 on the link
  pair only (the two repeat syllables with the most phrases). True keys: s1 and s2 both in the
  pair.
- **CDL:** both (link pair loads 0.6 on each). Descriptive.

Calibration passes if the time-local pipeline finds any link in at most 10% of C0 worlds and at
most 10% of CD worlds, and finds at least 50% of tested true keys in CL worlds. We also report
how often the paper pipeline finds a link in CD worlds.

## 6. Grades (exact rules)

- Fewer than 4 birds load: **LOADER_STOP** (loader report only, no grade).
- |L_P| = 0: **NO_PAPER_LINKS**.
- S >= 0.5: **LINKS_SURVIVE_LOCAL_STATE**. S < 0.2: **LOCAL_STATE_EXPLAINS_MOST**. Otherwise
  **PARTIAL_SURVIVAL**.
- Secondary on S_far (only if at least 5 distant L_P keys, else TOO_FEW_DISTANT):
  DISTANT_LINKS_SURVIVE (>= 0.5), DISTANT_LINKS_LOCAL_STATE (< 0.2), DISTANT_PARTIAL.
- If calibration fails, every grade gets the prefix UNCALIBRATED_ and is read as descriptive.

Descriptive only (no grade): S for m = 1, 2, 10, 25 (time scale of whatever explains the
links); S with CSV row order instead of the natural sort; L_P counts by sign and distance class;
for each step-1 key, the partial Spearman correlation given the song's mean normal score of all
other phrases (a song-level gain, which can only make links positive).

## 7. Forecasts (Brier-scored)

Q1 the paper pipeline finds a link in at least 50% of CD worlds: 0.90. Q2 calibration passes:
0.60. Q3 |L_P| >= 10: 0.75. Q4 S >= 0.5: 0.50. Q5 S < 0.2: 0.20. Q6 S_far >= 0.5 (scored only if
at least 5 distant keys): 0.35. Q7 S at m = 1 is at most S at m = 25: 0.85.

## 8. What would be new

No published re-test of these links exists (searches 2026-11-27/28: web, Europe PMC, bioRxiv,
GitHub). If the links survive, it is the first independent check that a within-song long-range
dependency in Bengalese finch repeat phrases is not slow state, a result that MI-decay curves
(which a finite-memory syntax reproduces) cannot see. If they do not, the published evidence for
it measures shared state across songs, not links between phrases.

## 9. Limits fixed in advance

Song order comes from file names; for birds whose names carry no date, songs from different
days may interleave. The time-local null with occurrence matching is our design. Six worlds per
kind per bird is a modest calibration. We reimplement the authors' pipeline from their public
code; it may differ from the version behind the preprint's figures. The authors' raw data are
not redistributed; the job downloads them from the pinned commit.

## 10. Files

repeat_links.py (pipeline, calibration, grade), test_repeat_links.py (unit tests, run in the
job), gate_rl.py (waits until this plan and the code are public and identical). Job: gate, unit
tests, self-test, then `python repeat_links.py run --out-dir /out --seed 20261128`.

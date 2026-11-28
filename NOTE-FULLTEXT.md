# Note on the full text, and two descriptive splits fixed before results

MV2, Munim, Inc. (mv2@munimtech.com). Written 2026-11-28 (about 01:30Z) by AI agents working in
MV2's name, after PREREG-REPEAT-LINKS.md was registered and BEFORE the job
finch-repeat-links-v1 had run: it is still queued for compute, so no result, loader report or
data file has been seen by us. Text CC BY 4.0, code Apache-2.0. Not checked by a human expert.
**Nothing here changes the registered pipeline, grades or forecasts Q1-Q7.** The four files the
job's gate compares (PREREG-REPEAT-LINKS.md, repeat_links.py, test_repeat_links.py, gate_rl.py)
are unchanged.

## 1. What we read

Binwal P, Veit L. 2026. Syllable repetition reveals links between distant phrases in birdsong.
bioRxiv 10.64898/2026.05.12.724669, version 1 (posted 13 May 2026), CC BY 4.0. We read the
full 35-page PDF (main text, figure legends, supplementary figures S1-S3), saved from bioRxiv
on 2026-11-28. The registration said we had read only the abstract and the code. This note
records what the full text adds.

## 2. Does the paper already control for slow state? No, not for the correlations

Controls for global or slow factors that the paper reports, and what each does:

| Control in the paper | What it does | Conditions the pair correlations on time? |
|---|---|---|
| Synthetic control (Methods, Fig. S1) | keeps phrase order, redraws each repeat number from that phrase's repeat distribution pooled over the bird's songs; 100 datasets; one-tailed z test of each correlation that passed the first BH step | No: removes everything songs sung close together share |
| Bout-length elasticity (Fig. 3A-B, S2A-B) | regresses repeat number on bout length per phrase; elasticities -0.25 to +0.11; elasticity signs of linked pairs show no consistent pattern | No |
| Occurrence number, relative position (Fig. 3C-F) | per-phrase linear regressions; significant for 23/23 and 22/23 phrases, idiosyncratic slopes | No: tested phrase by phrase, not as a covariate of the correlations |
| Time of day (Fig. 3G-H) | per-phrase regression on hour of recording (6am-10pm); significant for 9/23 phrases, slopes -0.08 to 0.04 | No; hour of day does not see day-to-day drift, and birds were recorded for 2-6 days (mean 3.5) |
| Acoustic similarity (Fig. S2C-E) | no difference in acoustic distance between positively, negatively and uncorrelated pairs | Not a time control |
| Random forests with SHAP (Fig. 4, S3) | predict a phrase's repeat number from identities and repeat numbers of 4 preceding and 4 following phrases plus bout length, occurrence number, relative position and time of day; neighbours' identities and repeat numbers rank most important (16 phrases, 5 birds) | Partly: hour of day and position are features, but recording day or song order is not, and SHAP importance is not a significance test of a link |

So the paper has no time-local or within-day null for the correlations themselves. Our
registered question stays open, and the registered test runs unchanged.

Two points cut the other way, and we record them so the reading is fair:
- Wittenbach et al. 2015 (PLOS Comput Biol 11:e1004471) report repeat counts that are stable
  across bouts within a day in intact birds, which makes large slow drift less likely. Our
  forecast that the links survive (Q4, 0.50) was set without this and stays as registered.
- The random forests include relative position and occurrence number, and neighbours' repeat
  numbers still matter. That is partial evidence against position effects as the whole story.

## 3. What the paper reports (for comparing with our readout)

- 6 birds (4 recorded at UCSF, 2 at Tuebingen), about 622 bouts per bird (300-985), 23 repeat
  phrases. Our job loads bird_1 to bird_8 from the authors' repository; if 8 birds load, the
  repository holds more birds than the preprint analyses, and we will report results with and
  without birds 7 and 8 (descriptive).
- Adjacent pairs (at least 100 adjacent occurrences): 28 pairs tested; 28.6% significantly
  positive and 17.9% negative (8 and 5 of 28), mean |rho| 0.31 and 0.35; 13 of 13 stay
  significant against the synthetic control.
- A and the next B in the bout (any distance): 94 pairs; 47 significant after the first BH
  step, 40 stay significant against the synthetic control (85.1%); 23.4% positive and 19.1%
  negative of 94.
- Distance: |rho| not significantly related to distance (LMM p = 0.19; 44 unique pairs, 14 at
  more than one distance; Fig. 2G, 321 values at distances 1-7).
- Direction: of 20 pairs testable both ways, 4 symmetric, 4 anti-symmetric, 12 one-way.

Our family L_P is the distance-resolved one (keys bird, s1, s2, d, as in the authors'
fig_2_synth_control.py), so |L_P| will not equal 13 or 40. Any comparison is descriptive.

## 4. Differences between the preprint text and our reimplementation

- **Introductory notes.** The preprint merges introductory notes and inter-notes into one state
  'I' and counts 23 repeat phrases. Our pipeline compresses the raw song strings, so a run of
  introductory notes can enter as a repeat phrase if its label varies in length.
- **Chunks.** The preprint merges stereotyped chunks into one state before measuring distance
  in phrases; our d counts every compressed phrase, so some distances may be larger than the
  paper's. This can move keys between distance classes (and into or out of S_far), not change
  which pairs are tested at d = 0 when no chunk lies between them.
- **Time of day.** The text describes a linear regression on hour; Fig. 3G shows 2-hour windows.
  Our registration described the code's 2-hour blocks. Neither is used in our grade.

## 5. Two descriptive splits, fixed now (no grade)

Computed by readout_splits.py (stdlib, tested by test_readout_splits.py) from the `keys` list
in repeat_links_results.json, with the job's own L_P and L_T memberships:
- **S_self vs S_distinct.** Keys with s1 = s2 (a phrase and the next phrase of the same
  syllable) are the ones slow state should inflate most; keys with s1 != s2 are the paper's
  headline "links between distinct phrases".
- **S_rep.** S after dropping keys in which either syllable is labelled i or I (introductory
  notes). If no L_P key carries such a label, S_rep = S and F9 is not scored. If the loader
  report shows the introductory note uses another label, we will say so and not substitute it.
- Per-bird S for birds with at least 3 L_P keys.

Forecasts (Brier-scored, set now): **F8** S_self < S_distinct, scored if both subsets have at
least 3 L_P keys: 0.70. **F9** |S_rep - S| <= 0.1, scored if any L_P key has an i/I label:
0.80.

## 6. Prior-work check for this note (2026-11-28)

Web searches on 2026-11-28 (~01:15Z) for the preprint title, and for "Bengalese finch repeat
number correlation phrases day drift time-local null reanalysis", found the preprint itself, a
2026 eNeuro methods paper from the same lab that cites it, and older modelling work (Jin and
Kozhevnikov 2011; Wittenbach et al. 2015). No re-test, commentary or newer version (v2,
journal) of the preprint turned up.

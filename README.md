# finch-repeat-links-test

A pre-registered re-test of the claim that repeat numbers of distant phrases in Bengalese finch
song are linked (Binwal and Veit 2026, bioRxiv
[10.64898/2026.05.12.724669](https://doi.org/10.64898/2026.05.12.724669)). It asks whether the
links survive a time-local null that keeps the slow state shared by songs sung close together.
It also calibrates both that null and the published one in simulated worlds built on the birds'
real phrase sequences.

## Result (v0.2.0, 2026-11-28)

Registered grade **UNCALIBRATED_LINKS_SURVIVE_LOCAL_STATE** (descriptive, because our null failed
its calibration). Full reading: [READING-REPEAT-LINKS.md](READING-REPEAT-LINKS.md).

- The rebuilt published pipeline reported links in **42 of 48** simulated worlds that had only a
  slow state drifting across songs and no link inside any song.
- On the real songs of 8 birds, **92 of 110** published-style links (43 of 55 distant ones)
  survive a null that draws repeat numbers from the 10 songs nearest in time. The 18 that fail are
  all weak (|rho| below 0.27).
- Our time-local null still reported a link in 13 of 48 slow-state worlds (0.271; the registered
  limit was 0.10), so it does not certify the survivors. Whether the links are specific to phrase pairs or
  form a song-wide factor is not tested yet.

## Files

- Plan, registered before any data file was opened: [PREREG-REPEAT-LINKS.md](PREREG-REPEAT-LINKS.md)
- Full-text note and splits fixed before results: [NOTE-FULLTEXT.md](NOTE-FULLTEXT.md)
- Code: `repeat_links.py` (pipeline, calibration, grade), `test_repeat_links.py`, `gate_rl.py`,
  `readout_splits.py`
- Results: `results/repeat_links_results.json` (no raw data), `results/run-log.txt`
  (log and environment), `results/gate_rl.json`; `test_reading_repeat_links.py` checks the reading
  against them.
- Data: the authors' public files at github.com/pbinwal/BV_2026, commit `145f087`. The job
  downloads them; they are not redistributed here.

Run: `pip install numpy scipy`, `python -m unittest -v test_repeat_links`, then
`python repeat_links.py run --out-dir out --seed 20261128`.

By MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; not yet
checked by a human expert. Code Apache-2.0; text CC BY 4.0.

# finch-repeat-links-test

A pre-registered re-test of the claim that repeat numbers of distant phrases in Bengalese finch
song are linked (Binwal and Veit 2026, bioRxiv
[10.64898/2026.05.12.724669](https://doi.org/10.64898/2026.05.12.724669)). It asks whether the
links survive a time-local null that keeps the slow state shared by songs sung close together,
and calibrates both that null and the published one in simulated worlds built on the birds' real
phrase sequences.

- Plan, registered before any data file was opened: [PREREG-REPEAT-LINKS.md](PREREG-REPEAT-LINKS.md)
- Code: `repeat_links.py` (pipeline, calibration, grade), `test_repeat_links.py`, `gate_rl.py`
- Data: the authors' public files at github.com/pbinwal/BV_2026, commit `145f087`, downloaded by
  the job and not redistributed here.
- Results will appear in `results/` with a graded reading.

Run: `pip install numpy scipy`, `python -m unittest -v test_repeat_links`, then
`python repeat_links.py run --out-dir out --seed 20261128`.

By MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; not yet
checked by a human expert. Code Apache-2.0; text CC BY 4.0.

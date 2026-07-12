# Paper package

- `eqls_preprint.tex` — LaTeX source (standard `article` class; adapt to
  `elsarticle` / IAC template at submission time).
- `eqls_preprint.pdf` — compiled draft (12 pp., 7 figures).
- `eqls_preprint.md` — markdown twin of the draft.
- `figures/` — simulation figures, regenerable via the commands in the
  Reproducibility section (never edit these by hand).

## How to compile

Any of:

1. **Overleaf**: upload `eqls_preprint.tex` + the `figures/` folder; compile
   with pdfLaTeX. No extra packages beyond TeX Live defaults.
2. **Tectonic** (no TeX installation needed):
   `tectonic eqls_preprint.tex` — downloads packages on first run.
3. **TeX Live / MiKTeX**: `pdflatex eqls_preprint.tex` (run twice for refs).

## Pending before submission

- Author name/affiliation and acknowledgments placeholders.
- Table 4 rows for azimuths 193–200° (sweep in execution; update from
  `experiments/corridors/full_sweep_s1_sso500_mc2000.json` via
  `scripts/merge_corridor_sweep.py`, then re-render Fig. 5 with
  `scripts/render_corridor_map.py`).
- Campaign C1–C5 results and formal H1–H4 verdicts (Sections 5, 7).
- DOI for the code + dataset release (Zenodo).

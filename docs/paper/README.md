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

This preprint is the technical companion to the essay
[`docs/blog/ecuador_spaceport_aeon.md`](../blog/ecuador_spaceport_aeon.md),
which presents the same findings for a general audience.

## Pending before submission

- Affiliation (currently "Independent researcher, Ecuador") and the
  acknowledgments funding line.
- Campaign C1–C5 results and formal H1–H4 verdicts (Sections 5, 7).
- DOI for the code + dataset release (Zenodo).

The full corridor sweep (Table 4, azimuths 185–200° at N = 2000) and its
map (Fig. 5) are complete; regenerate with
`python scripts/merge_corridor_sweep.py` and
`python scripts/render_corridor_map.py`.

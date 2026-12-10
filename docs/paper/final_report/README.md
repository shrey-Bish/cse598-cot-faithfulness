# The final report (NeurIPS 2026 format)

**The report as submitted (Dec 10, 2026):** [`Group10_final_report.pdf`](Group10_final_report.pdf), 5 pages, the
one PDF tracked here. This folder's `report.tex`, `refs.bib`, `neurips_2026.sty` and `figures/` are the Overleaf
project's files as submitted; the scripts that make the figures are ours and stay here. A local build is
`report.pdf` (gitignored).

**Build:** from the repository root, `make report` (it needs `pdflatex` and `bibtex`, e.g. TeX Live or MacTeX, and
skips with a note without them). By hand, in this folder:
`pdflatex report && bibtex report && pdflatex report && pdflatex report`. The build files (`report.pdf`, `.aux`,
`.log`, `.bbl`, `.blg`, `.out`) are gitignored; `Group10_final_report.pdf`, the submitted copy, is the exception.

**Numbers:** `make reproduce` recomputes and checks every number in the report from the tracked summaries;
the table is [`docs/paper/KEY_RESULTS.md`](../KEY_RESULTS.md) and the commands per finding are in
[`REPRODUCE.md`](../../../REPRODUCE.md).

**Figures** (each script writes into `figures/`, relative to this folder, and runs from anywhere):
- Figure 1, the method diagram: `method_diagram.html`, rendered to `figures/method.png` at 4x by `render_method.py`
  (Playwright; it needs the Inter font installed, or the fallback font changes the height). A PNG avoids the Type 3
  fonts a browser-made PDF would embed; the script also writes `figures/method.pdf` (gitignored).
- Figure 2, the main result: `make_figs.py` (matplotlib), from the frozen counts with Wilson intervals computed in
  the script; `figures/fig1.pdf` (and `fig1.png`, gitignored). It uses TeX Gyre Termes; without it matplotlib falls
  back to another serif, whose arrow glyph may be missing, so `make figures` leaves it out.
- Figure 3 (appendix): the explorer's example at step 4 ([`docs/explorer/`](../../explorer/index.html)), both answer
  panels at full strength, by `render_example.py`. The example is an illustration we wrote in the pattern of a
  recorded run: the question, its options and the trained model's answer are ours, and the original model's answer
  is described, not quoted.

**Layout:** main text pages 1–3; references, the contribution statement and the AI-use note on page 4; the
one-page appendix on page 5. No `\tbc{...}` item is left in the submitted text.

# The final report (NeurIPS 2026 format)

The LaTeX source of the course report. The PDF is not committed unless the team agrees; build it locally.

**Build:** from the repository root, `make report` (it needs `pdflatex` and `bibtex`, e.g. TeX Live or MacTeX, and
skips with a note without them). By hand, in this folder:
`pdflatex report && bibtex report && pdflatex report && pdflatex report`. The build files (`report.pdf`, `.aux`,
`.log`, `.bbl`, `.blg`, `.out`) are gitignored.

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

**Layout:** main text pages 1–3; references and the contribution statement on page 4; the one-page appendix on
page 5. Items in `\tbc{...}` print in red until each person confirms them.

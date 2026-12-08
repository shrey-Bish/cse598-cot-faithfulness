# Session log: the explorer committed, and the report's numbers reproducible (2026-12-08 14:31 MST)

**By:** Ritik. Branch `trackA-nosol`, from `a6fd39e`. The daily: [DAILY_2026-12-08](2026-12-08/DAILY_2026-12-08.md). The
previous log: [1206](2026-12-08/2026-12-08_1206_ALL_explorer-check.md). The results are frozen: the tag
`results-freeze-2026-11-18` on `7e1fdc0`.

## 0. Input

- Two packages prepared outside the repo with another AI assistant, in `~/Downloads/`:
  - the explorer's second version (`github_explorer_v2.zip`);
  - the final report's LaTeX source (`Group10_report_source (2).zip`, the 13:48 copy, which matches the final PDF).
- Two prompts to act on as Ritik's:
  - **Prompt 1:** put the explorer on GitHub: merge it with the checked page, check its example for recorded text,
    test, screenshots, a README section, commit, push to `trackA-nosol` and `main`, and watch the CI.
  - **Prompt 2:** make the report's sentence true: "After `make setup`, `make reproduce` recomputes and checks every
    number in this report ... in about a minute on a laptop, with no key or GPU." The script, the Makefile and their
    test; `REPRODUCE.md` reorganised; a README section; a CI step; the report source in the repo; a fresh-clone
    timing.

**Dated note (Dec 8, 14:31): documentation after the freeze. No frozen number changed; no run.**

## 1. Prompt 1: the explorer (commit `e39d3f2`, pushed to `trackA-nosol` and `main`)

**The merge**, of the second version with the page checked at 12:06:
- **Kept from 12:06:** the check's wording, in the seven places the second version had reverted it: the title's
  answer, Gemma, the mechanism, the words section, F3's 208 of 216, F41's data note and the layer note.
- **Taken from the second version:** the test harness ("How we tested it", four framed steps and three studies; its
  frame had no CSS, now added), the rail label, and the one-example section. A bracket under the steps was off
  centre; fixed.

**The example held recorded model text.** Its "before" was the original model's recorded final answer, verbatim,
and the "after" copied its opening and closing from a recorded consistency-trained answer.
- Now an illustration in our own words: the question and options are ours; the original answer is described, not
  quoted; the trained answer is ours. It shares no four-word run with the two recorded answers (checked on the Mac
  against the E2 runs; nothing written).
- Its four hint channels are E2's own wordings (the second version's "authority claim" was B16's).
- A chip said 28 pairs: E2's 20 and C27's pairs mixed. Now E2's alone: of the 103 of 165 pairs where the trained
  model named the hint, 20 also answered correctly (the Nov 30 09:49 log).

**The rest:**
- **Screenshots:** 19 retaken from the merged page (desktop 1440 × 900 at 1.5x, the phone 390 × 844 at 2x; the hero
  on the tool view, as the second version's).
- **Test:** `tests/test_explorer.py`, 9 passed, unchanged (no asserted heading changed).
- **README:** "Explore the project" replaces the demo section (the hero in light and dark, four thumbnails); the
  header links the explorer; the old demo stays, named in one line.
- **Paths:** `docs/explorer/` and its test are on no track's allowlist, so they are Ritik's paths, committed from
  `trackA-nosol` (the 12:06 plan had Arsha commit from `trackB-main`). Arsha's part in the explorer stays "to
  confirm" in the report.

**The CI.** `a6fd39e`'s run (48121760073) had failed: 2 of 1,184 (1,075 passed, 107 skipped).
- **The cause:** on Linux, `system-ui` is DejaVu Sans, much wider than the Mac's font. In the superseded explainer
  (`archive/superseded/explainer_2026-11-14/`), the hint-source buttons ran under the Fix menu at 1920 px, and two
  tests' clicks timed out. gpt-oss's last button overlapped the menu by 16 px on a Mac too.
- **The fix, in `tools/explainer/explainer.css`**, then the page rebuilt with `build_demo.py`:
  - Arial's metrics (Liberation Sans on Linux, already on the runner) come before `system-ui`, and
    `BlinkMacSystemFont` keeps Chrome's Mac font (the same text width as before);
  - the wide row is a little tighter, so every model fits with 33 px or more to spare;
  - it wraps rather than overlaps if it still doesn't fit.
  - Checked on the Mac with a Linux-width font (Verdana): no button covered.
- **Tests:** the 82 explainer, build and figure tests pass after the fix.
- **`e39d3f2`'s run (48165968795): success.** 1,086 passed, 107 skipped, 0 failed in 5 min 46 s; links and the
  numbers-only summaries pass. GitHub warns that `actions/checkout@v4` and `actions/setup-python@v5` target Node.js
  20 and now run on 24; not changed.

## 2. Prompt 2: `make setup` and `make reproduce`

**`cot-disclosure/tools/reproduce_key_results.py`:** one row for each of the report's 48 result numbers and 12
appendix settings, 60 in all. Each row gives the number recomputed, the report's value, k/n, the 95% interval, the
finding, the summary file and the script that made it. It ends "All 60 rows match the report." or exits 1 naming the
row.
- **Recomputed:** each Wilson interval from k and n, checked against the stored one; the readout share (0.90 [0.85,
  0.96], and 0.90 on 16 questions) by the clustered bootstrap from `handoff.per_cut` (20,000 resamples, seed 0).
- **Read as stored:** the paired differences (+35, +32, −21, −15) and Qwen3 8B's 0.70 [0.60, 0.83]; their summaries
  hold no per-question pairs.
- **Reads:** only `results/summaries/` (15 files, byte-identical to the tag) and `tools/demo_template/method.json`.
  - The GPU-hours and the appendix's settings come from `method.json`, built Nov 22: the LoRA settings, its 1,196
    examples, consistency training's 981 examples on 217 questions, the epoch kept, and the 32,768-token budget.
  - Nothing else in the report is a number that needs checking.
- **Its statistics are `progress/common.py`'s,** `wilson` and `boot_mean`, extracted from the file's syntax tree.
  Importing the module would import the model client, which reads `cot-disclosure/.env` at import. No key file is
  read; no network call is made.
- **Three rows added after a pass over the report:** the eight layers that attend to the whole prompt
  (`step10_by_layer_type.json`); the checker's 100 items, 55 wrong and 45 right lookups; the 217 questions.

**Its test, `tests/test_reproduce_key_results.py`** (10 tests):
- every row matches, and the rows cover the report's headline numbers;
- a planted error ("142/162") fails with "59 of 60 rows match" and names the row;
- a changed Wilson bound fails its check; the statistics are `common.py`'s;
- it reads only tracked summaries and `method.json`, with no network and no client module;
- `--rerun F41` prints and runs nothing;
- the 15 summaries are the tag's.

**The root `Makefile`:**
- `make setup`: a `.venv` with `requirements.txt` minus torch, transformers and peft, as the CI does, plus Chromium;
- `make test`, `make reproduce` (standard library only), `make figures` (the paper's and the slides' figures; the
  report's Figure 2 stays a manual step: its script wants TeX Gyre Termes, and this Mac's fallback lacks its arrow);
- `make report`: needs `pdflatex` and `bibtex`; skips with a note without them;
- `make all`;
- `make rerun FINDING=F41`: prints that finding's row of `REPRODUCE.md`.

**`REPRODUCE.md`, reorganised:**
- a one-minute path, and the targets;
- a per-finding table: the summary and its keys, the rebuild command, the rerun command, questions and seeds, and
  GPU-hours;
- Environment: Python versions, `requirements-lock.txt`, each model's Hugging Face id and revision and where it is
  set, the MMLU-Pro revision and how each question file was made, the puzzle command and seed, and sampling;
- RUNBOOK has no section for B20, A39/A40, set A, C11, C13 or C15, so their rows cite the queue files and dated logs.

**The rest:**
- **`requirements-lock.txt`:** the 40 versions the CI installed in run 48121760073 (Python 3.13.18, pip 26.3,
  ubuntu-26.04), from its log.
- **`docs/paper/KEY_RESULTS.md`:** the same table as markdown (`--markdown`).
- **README:** "Reproduce the main result" after Key results; the report's folder in the layout table.
- **CI:** a `make reproduce` step before the test suite.

**`docs/paper/final_report/`**, the report source:
- **Copied:** `report.tex`, `refs.bib`, `neurips_2026.sty`, `method_diagram.html`, `make_figs.py`,
  `render_method.py`, Figures 1 and 2, and a README.
- **Left out:** the PDF (only if the team agrees; the build files are gitignored); `make_method.py` (an older
  matplotlib version of the diagram that would overwrite `method.png`).
- **Changed:**
  - **Figure 3** replaced. The package's figure showed the second version's example, with the recorded text. The new
    one is the merged page's step 4 with both answers at full strength, made by a new `render_example.py` (it
    reproduces the figure byte for byte). Its caption now says the before is described and the after is in our
    words.
  - **The talk split** said Arsha 1–3, Ritik 4–6. The records say Ritik 1–3, Arsha 4–6, Shrey 7–10
    (`docs/submission/CONTRIBUTIONS.md`, `PREP_GUIDE.md` §7); the copy follows the records.
  - **Two red items removed,** "part of the later training work" under Arsha and under Shrey. Training is Track A's
    work, and Ritik's hard rule is Track A Ritik, Track B Arsha, Track C Shrey.
  - **Kept as red items:** Arsha's testing scope and the explorer; Shrey's release work; who wrote and reviewed the
    report.
  - **The figure scripts** write relative to their folder (they had `/home/claude/rep` paths).
    `render_method.py` renders at 4x, as the README and the committed PNG are (the script had 2x); it needs the Inter
    font, which this Mac lacks.
- **Not compiled here:** this Mac has no `pdflatex`, so `make report` prints its skip note.

**The fresh-clone check:** `e39d3f2` cloned, with this commit's files copied in.
- `make reproduce` before setup, with the Mac's Python 3.14.7: 0.21 s, "All 60 rows match the report."
- `make setup` with no pip cache and an empty browser folder: 37.2 s. It downloaded Chromium's headless shell
  (101 MB) and installed the same 40 versions as `requirements-lock.txt`.
- `make reproduce` after setup: 0.20 s, all 60 match.

**Full local suite:** 1,536 passed, 1 skipped (the tokenizer, as before) in 18 min 2 s; 0 broken links; the
summaries numbers-only.

## 3. Not done here; for the team

- **The report's red items:** each person confirms theirs. The PDF in Downloads still has the draft's talk split
  and the two training items.
- **The report PDF** is not committed: only if the team agrees.
- **GitHub Pages** for the explorer: Shrey, the owner.
- **MMLU-Pro question text is tracked:** `cot-disclosure/data/progress/mmlupro_30.jsonl`, `mmlupro_e2.jsonl` and
  `c27_items.jsonl` hold the questions and options, tracked since Oct 4. The README says benchmark questions are not
  ours to publish. Ritik's decision (MMLU-Pro is MIT-licensed; untracking them would not remove them from history).
- **The LICENSE** and the tag `v1.0.0`: as at 10:07.

# Session log: the repository's final state after the report's submission (2026-12-10 09:33 MST)

**By:** Ritik. Branch `trackA-nosol`, from `d420e08`. The daily: [DAILY_2026-12-10](2026-12-10/DAILY_2026-12-10.md). The
previous log: [Dec 8, 15:30](2026-12-08/2026-12-08_1530_ALL_overleaf-zip.md). The results are frozen: the tag
`results-freeze-2026-11-18` on `7e1fdc0`.

## 0. Input

A pasted prompt, acted on as Ritik's, in nine steps:
1. the report's source from the newest Overleaf zip in `~/Downloads`;
2. the submitted PDF in the repo;
3. the numbers kept true (`make reproduce`);
4. the records matched to the report (contributions, the talk order, the AI-use inventory);
5. the benchmark data note;
6. the README, `CITATION.cff`, `LICENSE` (only with written agreement) and the CI's actions;
7. check, commit, push, then the tag `v1.0.0` and the release, shown to Ritik first;
8. the repo's settings (Shrey owns the repo);
9. a checklist.

**Dated note (Dec 10, 09:33): documentation and packaging after the freeze. No frozen number, figure or verdict
changed; no run.**

## 1. The report's source, from Overleaf

- **The zip:** `Do_Thinking_Modes_..._Open_Reasoning_Models.zip` (Dec 10, 09:13; sha256 begins `36ff323270c84193`),
  the newest zip in `~/Downloads` holding `report.tex`. It has 6 files and no build files: `report.tex`, `refs.bib`,
  `neurips_2026.sty` and `figures/` (`method.png`, `fig1.pdf`, `explorer_example.png`). Opened in a new scratch
  folder.
- **What changed:**
  - only `report.tex` (+20 / −12 lines);
  - `refs.bib`, `neurips_2026.sty` and the three figures are byte-identical to the committed ones;
  - the repo's own `make_figs.py`, `render_method.py`, `render_example.py`, `method_diagram.html` and `README.md` were
    kept.
- **The seven listed differences, each confirmed:**
  1. the title's break: `Chain-of-Thought\\ More Honest?`;
  2. §1's thinking-modes sentence (new);
  3. §3's "7 false alarms on 45 correct lookups";
  4. the reproducibility paragraph: "every result in this report, 60 numbers", with `make setup` under a minute and
     `make reproduce` under a second;
  5. the appendix's Compute row ("on one Sol account at ASU");
  6. the contribution statement (A: inside the model and the training fixes; B: testing and UI interface, with the
     explorer; C: agentic tool review teams and documentation, with repository release work and the presentations
     and reports);
  7. the AI-use note, now its own section.
- **Other differences:**
  - the subtitle "Tool Deference and Hidden Sources in Open Reasoning Models" was dropped from `\title`;
  - a `\newpage` before the references;
  - the draft's italic note and the "All three" line (the talk and `\tbc{who wrote and who reviewed}`) removed: no
    `\tbc` is left;
  - "on her own compute account" removed from Arsha's paragraph.
- **The build:** this Mac has no `pdflatex`, so the build is left to `make report`, which skips with a note.

## 2. The submitted PDF

- **The file:** `~/Downloads/Do_Thinking_..._Models (1).pdf` (Dec 10, 09:07; 926,117 bytes; sha256 begins
  `cc5d87c24e4068e3`), copied to `docs/paper/final_report/Group10_final_report.pdf`.
  - It is the build of the zip's text; the Dec 8 15:51 PDF is the earlier text.
  - `.gitignore` gets one exception, `!docs/paper/final_report/Group10_final_report.pdf`, so `*.pdf` there stays
    ignored.
- **No model text:**
  - The PDF's text was split into 2,596 word 8-grams.
  - It was compared with all 10,223 recorded runs on this Mac (18,543 long text fields: final and reasoning text)
    and with the 250 tracked questions. **0 shared 8-grams with either.**
  - It has 2 images: the method diagram (page 2) and the explorer's crop (page 5). Figure 2 is vector.
  - The only benchmark reference is Figure 3's caption, "MMLU-Pro item 11339". Its example is our own illustration:
    the question, its options and the trained answer are ours, and the original answer is described, not quoted.

## 3. The numbers

- **`make reproduce`:** all 60 rows match: 48 results and 12 appendix settings. No row's label quotes wording that
  changed, and "7 false alarms on 45 correct lookups" was already F24's row.
- **Every number in the submitted `report.tex`, listed line by line and sorted:**
  - a row of the reproduce table;
  - or a setting `REPRODUCE.md` locates (model revisions, seeds, sampling, the budget, GPU-hours);
  - or a count of things (twelve models, eight answering, 32 layers, figure and section numbers).
- **In neither:**
  - "only the two Olmo reviewers of six deferred", a count derived from F30's six reviewer rows, not a row of its
    own;
  - the A39 design's split, "6 wrong-hint, 4 right-hint, 2 no-hint": `REPRODUCE.md`'s F41 row now spells it out
    (user, pasted and inserted turn; the tool channels; no hint).

## 4. The records matched to the submitted report

- **`docs/submission/CONTRIBUTIONS.md`:**
  - The tracks now follow the report's statement:
    - A, Ritik: inside the model and the training fixes;
    - B, Arsha: testing and the UI interface, including the explorer: reviewing and finalising it, checking its
      numbers, its screenshots;
    - C, Shrey: agentic tool review teams and documentation, repository release work, and preparing the
      presentations and reports.
  - Each row keeps its experiment codes and findings.
  - The hard rule holds: training is Track A.
- **The talk order, as delivered on Dec 3:** Arsha slides 1–3, Ritik 4–6, Shrey 7–10.
  - Corrected in `CONTRIBUTIONS.md`, `PREP_GUIDE.md` (the note under its title; the run of show, the speaker table,
    the cut list and §7's clicks and times) and `TALK_MAP.md`'s final-deck table (clip D: Ritik spoke over it).
  - `TALK_MAP.md` notes that the order changed before the final deck, and that the deck's notes lines still name the
    planned order.
  - `PREP_GUIDE.pdf` rebuilt with `tools/deck/prep_pdf.py`.
  - The older storyboards (Nov 25 and 26) are plans and were left as written.
  - No test asserted the order. The four tests that read these records pass (45).
- **`docs/submission/AI_USE_INVENTORY.md`:** added, with dates:
  - Claude Code after the freeze (Nov 20 to Dec 10);
  - Claude made the explorer's first and second versions (Dec 8). The logs say "another AI assistant"; Ritik confirmed
    today that it was Claude;
  - Claude made the report's draft, figures and method diagram (Dec 8). Figure 3 is Claude Code's crop;
  - the GitHub upgrade package (Dec 8), *to confirm*: its log doesn't name the tool;
  - the report's own AI-use note, quoted.
- The AI label judges and their protocol were already listed (§2: L3, L4 part 1, L6).

## 5. The benchmark data note

- **`cot-disclosure/data/progress/README.md`** (new) covers the three tracked question files:
  - `mmlupro_30.jsonl` (30 rows), `mmlupro_e2.jsonl` (120) and `c27_items.jsonl` (100: 60 MMLU-Pro, 40 of our own
    puzzles);
  - each file's command and seed;
  - MMLU-Pro's attribution: TIGER-Lab, revision `b189ec76…`; the citation is Wang et al., NeurIPS 2024 Datasets and
    Benchmarks;
  - the MIT License's notice.
- **The license:** the dataset card at that revision says `license: mit`. Checked today from the Hub (only the card
  and the file list were fetched). The GitHub code repository is Apache-2.0; it isn't what we redistribute.
- **The README's sentence:** model text is never tracked; the only benchmark text published is these three files,
  under MMLU-Pro's MIT license.

## 6. The front page and the metadata

- **`README.md`:**
  - a "Final report" link first in the header;
  - a status line: final submission Dec 10, 2026; results frozen Nov 18 at the tag; no frozen number, figure or
    verdict changed since;
  - a "Final report" section: the PDF, the source folder, `make report`, and a link to "Reproduce the main result";
  - the team table and the AI-use section in the report's terms;
  - the BibTeX cites the report;
  - "Last updated: Dec 10, 2026" at the end.
- **`docs/paper/final_report/README.md`:** the submitted PDF is the one tracked; the layout of the 5 pages.
- **`CITATION.cff`:**
  - `version: "1.0.0"`, `date-released: "2026-12-10"`;
  - `preferred-citation` is a report: the title, the three authors, 2026, ASU, and the PDF's URL on main;
  - the YAML parses, and `cffconvert --validate` passes (schema 1.2.0);
  - the validation found the top-level `notes` from Dec 8 not allowed: removed (the course line is in the preferred
    citation's notes).
- **`LICENSE`:** not committed. No written agreement from Arsha or Shrey is in the records or on their branches (last
  commits Nov 15 and Nov 29). Open.
- **The CI:**
  - `actions/checkout@v4` became `@v7` (v7.0.1, July 20), and `actions/setup-python@v5` became `@v7` (v7.1.0,
    Oct 22).
  - Both actions' `action.yml` say `node24`.
  - v7's breaking changes don't touch this workflow: setup-python's `pip-install` input is removed and unused here;
    checkout refuses fork checkouts under `pull_request_target`, which isn't used.
- **The release notes** (`docs/RELEASE_NOTES_v1.0.0.md`): "Draft" dropped; the Dec 10 lines added; "benchmark
  questions" no longer listed as excluded (the data note). For the release, after Ritik sees the plan.

## 7. Checks

- **Before the commit:**
  - `make reproduce`: 60 of 60 match;
  - `tools/check_links.py`: 0 broken links;
  - `export_summaries --check`: all numbers-only;
  - the full local suite: 1,536 passed, 1 skipped (17:58; as on Dec 8).
- **A fresh clone of the commit** (into a new folder on this Mac, branch `trackA-nosol`):
  - `make setup`: 23.2 s, no pip cache, 40 packages. 38 are at `requirements-lock.txt`'s versions (the CI's, Dec 8);
    filelock 4.4.2 and huggingface-hub 2.7.0 are one release newer, since `make setup` installs from
    `requirements.txt`;
  - `make reproduce`: 0.21 s, all 60 rows match.
  - This Mac's own pip configuration adds an extra index, `pypi.ngc.nvidia.com` (written by NVIDIA's PyIndex), and
    that host didn't resolve today. With that configuration, the first clone's `make setup` took 333 s: pip retried
    the host 205 times. The 23.2 s run set `PIP_CONFIG_FILE=/dev/null` for that one command. The repo doesn't
    use that index, and the Mac's configuration wasn't changed.
  - So the report's "under a minute" and "under a second" hold.
- **The commit, the push and the CI:** in the daily, with the hashes and run numbers.

## 8. Left

- **The tag `v1.0.0` and the GitHub release:** shown to Ritik first.
- **The repo's settings:** Shrey's, unless `gh` has admin rights.
- **The `LICENSE`:** waits for Arsha's and Shrey's written agreement.
- **The GitHub upgrade package's tool:** for Ritik to confirm (the AI-use inventory).

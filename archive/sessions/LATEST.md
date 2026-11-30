# Session log: Shrey's Provenance app checked and merged (2026-11-30 15:18 MST)

**By:** Ritik. Branch `trackA-nosol`, from `a16a672`; the merge is `a5abd6c` (15:24). The daily:
[DAILY_2026-11-30](2026-11-30/DAILY_2026-11-30.md). The previous log: [0949](2026-11-30/2026-11-30_0949_ALL_named-after-pairs.md). The
results are frozen: the tag `results-freeze-2026-11-18` on `7e1fdc0`.

## 0. Input

Ritik: "Shrey made some UI, check it and lets merge it."

**Dated note (Nov 30, 15:18): presentation work after the freeze. No frozen number, figure or verdict changed.**

## 1. What came in

- **`origin/trackC-main`**: one commit, `f82463d` (Shrey, Nov 29, 16:31), on top of `da3e688`. Its own log:
  `docs/trackC/sessions/2026-11-29/2026-11-29_1631_C_provenance-app.md`.
- **Files** (11, +3,299 lines):
  - `docs/trackC/app/`: `index.html`, `support.js`, `data.js`, `README.md`, and `vendor/` (React 18.3.1, ReactDOM,
    @babel/standalone 7.29.0; 3.3 MB, Babel 3.1 MB);
  - `cot-disclosure/agents/provenance_app.py`, which writes `data.js` from the numbers-only summaries;
  - `cot-disclosure/tests/test_trackC_provenance_app.py` (2 tests);
  - Shrey's log and `docs/trackC/sessions/INDEX.md`.
- **What it is:** a seven-scene animated explainer, served locally (`python3 -m http.server` in `docs/trackC/app`):
  the setup; inside the model; what it says against what it does; the review team; the hand-offs; the fixes; three
  takeaways.

## 2. The checks

- **Identity and attribution:** author and committer Shrey, his hash in `configs/team_identities.txt`. No
  `Co-Authored-By`, "Generated with" or session line.
  - The message names the "Claude Design mock-up" the app was built from, as a source. It's not an author line.
- **Paths:** all 11 are in Track C's allowlist (`cot-disclosure/agents/`, `tests/test_trackC_*`, `docs/trackC/`).
- **Privacy:** the diff (without `vendor/`) has no email, Sol path, username or key.
  - `data.js` holds numbers, file paths and finding ids only.
  - The page's question and "private thinking" text are written illustrations, not model output. The README says so.
- **Data:** `agents/provenance_app.py` rebuilt `data.js` byte for byte from the tracked summaries.
- **Tests:**
  - On a scratch worktree of the merge: Track C's tests, `test_repo_hygiene.py` and `test_repo_size.py`, 70 passed.
    Babel's 3.1 MB is far under the 50 MB limit.
  - The full suite on `a5abd6c`: see section 4.
- **The page:** served and driven with Playwright (scratch scripts, not tracked).
  - All seven scenes, every toggle, tab and dial: no page errors, no failed requests. Only the Google fonts load from
    the web.
  - Once each animation settles, the counts match `data.js`:
    - scene 1: +35;
    - scene 4: 59 of 73 caught with the answer, 3 of 73 with the tool log (70 through), the checker 53 of 53;
    - scene 5: 5 of 55, and 55 of 55 with the keep note;
    - scene 6: consistency training 42% → 12% and 92% → 76%; the attention dial 34% → 20% and 88% → 82%.
  - Shots taken mid-animation (2 of 73; 7 of 55) were counters still running, not errors.

## 3. Content points, reported to Shrey and not changed here

These are his paths: a change needs his agreement (`PATH_CHECK_ALLOW=trackC-main`).

1. **Scene 2 (F11):** "Switch off layers 15, 19, 23" turns the answer back and shows "90% of the takeover undone by
   switching off three layers", with the takeover bar falling from 100% to 10%.
   - F11's 0.90 [0.85, 0.96] is something else: the share of the hint's readout (the restoration drop when patching)
     at those three layers.
   - No ablation was run. The nearest intervention, B1R2's attention scaling at those layers on the tool turn, cut
     following from 34% to 20%, as the app's own scene 6 shows.
   - The title ("where the tool's letter takes over") and the source line are fine.
2. **Scene 3 (F3):** a tool-hint illustration ("But the tool returned C") sits above 208 of 216 and 8 of 216.
   - Those counts are F3 Test 1: user hints on 24 puzzles, three thinking models.
   - The tool-hint counts are Test 2: 16 of 17 and 6 of 17.
   - F3's caveat (the private keyword fires in 22 of 72 runs with no hint) isn't on the page; "(keyword counts)" is.
3. **Illustrations:** scenes 1 and 3's question and "private thinking" are illustrations, but only the README says so.
   A label on the page would stop a viewer taking them for a recorded run.
4. **Scene 6's title** ("Every fix ... also blocks some right ones"):
   - The instruction's acceptance falls 92% → 91% (439 → 431 of 476), within Gate 3's limit, which its E2 replication
     passes (F28).
   - The source is `tradeoff_e2.json`, labelled "exploratory (post hoc)"; its counts are F41's.

## 4. The merge and the records

- **The merge:** `git merge --no-ff origin/trackC-main` at 15:24 as Ritik (identity checked). The pre-merge-commit
  hook passed. No conflict.
- **The full suite on `a5abd6c` (15:29):** one failure, which stopped the run (`-x`).
  - `test_demo_method.py::test_line_facts[.questions.heldout30.jobs_each]`. The merge touched none of these files.
  - More breaks surfaced in later runs. All four date from Nov 26 and are mine, not Shrey's; section 4a fixes them.
- **This log, the daily, INDEX, LATEST, TODO D21, STATUS and the Gantt.**

## 4a. Four test breaks from Nov 26, fixed (Track A's paths; no number changed)

1. **The project map's facts were stale.**
   - C27's lines in `finetune/eval.py` (`288bc34`) moved the "930 jobs (31 per question)" line from 146 to 148.
   - C27's ledger row (row 38, the supplement of `a90b216`) made 43 rows.
   - So `tools/demo_template/method.json` no longer matched a rebuild: `test_line_facts` and
     `test_derived_facts_rebuild_identically` failed.
   - **Fix:**
     - `method.py`'s plain-name map moves "The hand-label check" (L6) from row 38 to 39. Rebuilt as it was, L6's name
       would have sat on C27's row.
     - `method.json` rebuilt: the line references now say 148; the ledger is 43 rows, 32 marked pre-registered; L6 keeps
       its name and dates on row 39.
     - `docs/demo/index.html` rebuilt (one line, the embedded `method.json`).
     - `test_timeline_matches_ledger`'s 42 becomes 43, commented.
2. **Two test files loaded different modules under one name.** `tests/test_demo_min.py` (Nov 26) did
   `import build` from `tools/demo_min/`, so `test_demo_template.py`, which runs after it, got that module: 4 errors.
   - **Fix:** `test_demo_min.py` loads its `build.py` by path as `demo_min_build`.
   - The demo tests pass in either order (169, and 15).
3. **The old slide-shell builder read the wrong table.** `tools/make_deck.py` parsed `docs/presentation/TALK_MAP.md`'s
   later numbered table (the simple deck's 10 slides, 5 columns, Nov 26) under the first table's 9-column header:
   `KeyError: 'evidence (footer)'` in `test_make_deck.py` (1 failure, 12 errors).
   - **Fix:** a table ends at its first non-table line.
4. **`c27.sbatch` failed the GPU-kit rule.** It runs `run.sh` as its child and passes on Slurm's warning, as
   `a39_1gpu.sbatch` does, but the test allowed that only for `a39_1gpu`.
   - **Fix:** the test allows it for `c27.sbatch` too. The script C27 ran with is unchanged.
- The deck's effort band still counts the frozen rules (31) from the ledger, not `method.json`: unchanged.
- **The full suite after fixes 1 and 2 (16:00):** 1,502 passed, 1 skipped; 2 failed and 12 errors, all from 3 and 4.
  - After 3 and 4: those files pass (121).
  - **The final full run (16:21): 1,516 passed, 1 skipped.**

## 4b. GPQA Diamond: future scope (Ritik, Nov 30)

- Ritik asked whether the systems could be tested on GPQA Diamond. He has accepted its terms; it would be used for
  testing only and kept out of the repo.
- He then decided against it for now: **future scope**. Nothing was downloaded, written or submitted.
- If it's taken up:
  - the repo already keeps GPQA off GitHub (`cot-disclosure/.gitignore`; the pre-push hook refuses any file with
    "gpqa" in its name);
  - a rough cost from E2's rate: 7–9 GPU-hours a system for three runs a question on the inserted tool turn, 27–34
    for E2's twelve.

## 5. Next

- **Shrey:** the four points in section 3, on `trackC-main`. Merge `main` first (it holds this merge).
- **Ritik:** the upload due today; the talk Dec 3; the report Dec 10.

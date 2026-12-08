# Session log: the repository for readers (2026-12-08 10:07 MST)

**By:** Ritik. Branch `trackA-nosol`, from `659ccf0`. The daily: [DAILY_2026-12-08](2026-12-08/DAILY_2026-12-08.md). The
previous log: [Nov 30, 2225](2026-11-30/2026-11-30_2225_ALL_matched-recount.md). The results are frozen: the tag
`results-freeze-2026-11-18` on `7e1fdc0`.

## 0. Input

- A GitHub upgrade package, `github_final`, prepared outside the repo and put in `cot-disclosure/github_final/`
  (untracked, local only; never committed). Its files: a rewritten README, `CITATION.cff`, a CPU-only test workflow,
  draft release notes, an MIT `LICENSE` and the steps to apply them (`APPLY_WITH_CLAUDE_CODE.md`), acted on as
  Ritik's.
- **Ritik's hard rule (Dec 8):** in every team-contributions part, Track A was Ritik, Track B was Arsha and Track C was
  Shrey.

**Dated note (Dec 8, 10:07): documentation after the freeze. No frozen number, figure or verdict changed; no run.**

## 1. Applied, and what changed from the package

**README.md** (from the package, every number and code checked against FINDINGS, FINDINGS_B and FINDINGS_C):
- The license badge and the License section removed: the `LICENSE` waits for Arsha's and Shrey's written agreement
  (§3). In its place, "Where to read next" (PLAN, FIX_SO_FAR, the archived explainer).
- "Across 12 open models" became "the eight answering models we tested (twelve open models in all, four of them
  reviewers)".
- Finding 2: the package put F3's counts (208 and 8 of 216) under a tool call; F3's hint is the user's. Now: after its
  own tool call, Qwen3 30B Thinking's reasoning names the tool in 54 of 54 runs and its final answer in 3 (F15); Qwen3
  8B's in 141 of 145, its final answer in none of the 143 that followed (F29); the user's hint gives the same split,
  208 of 216 against 8 (F3).
- Finding 4: "LoRA made followed answers candid (37 vs 18 of 42) without following less" became: by hand labels, when
  LoRA followed a wrong hint its answer said so in 37 of 42 runs against the instruction's 18 of 42, though it followed
  as often (F28, F45).
- Rigour: "every reading rule was written and committed before its data" became each **pre-registered** rule, with
  FINDINGS marking every post-hoc reading; "keyword checks validated against hand labels" became "compared with hand
  labels; where the raters' agreement fell below 0.6 they stay keyword counts".
- Limitations: added the newer families' temperature 1.0, the attention dial's 30 questions, and Qwen3 8B's thinking
  on/off read after the fact with no rule fixed.
- Layout: added `docs/status/`. AI use: added that `AI_USE.md` comes with the submission.
- The team table: "the report" taken off Ritik's row (no record yet of who writes it); the rest matches
  `CONTRIBUTIONS.md` (§2).
- Acknowledgments: the instructor's name and "their feedback ... shaped the design" removed; neither is in the repo.
  Ritik can restore them.
- Kept, not checkable in the repo: the course title's subtitle ("A Sociotechnical Perspective").

**CITATION.cff:** the abstract's "Across 12 open models" corrected as in the README; `version: "1.0.0"`,
`date-released: "2026-12-10"` and `license: MIT` removed until the tag and the license; `date-released` stays
2026-11-24. The YAML parses.

**docs/RELEASE_NOTES_v1.0.0.md:** marked a draft (nothing tagged before the report); "every answering model tested
(8 of the 12 open models; the other 4 were reviewers)"; Nov 30's named-after pairs marked descriptive keyword counts;
a Dec 8 line.

**.github/workflows/tests.yml:** as the package has it (ubuntu, without torch, transformers and peft; Chromium;
`pytest -q`, `check_links.py`, `export_summaries.py --check`), but on Python 3.13, not 3.12 (§4). The root `.gitignore` is an allow-list, so
`!/.github/` was added.

**Dropped from the old README** (each still in FINDINGS): F35's 68% and 71%; F15's bare-letter counts (80 of 84, 71 of
75, 2 of 159); F25's instruction result; F17's "tentative" mark; "6 and 3 of 73"; "+45 [+25, +64]".

## 2. The contribution statement

- `docs/submission/CONTRIBUTIONS.md` written (it held the placeholder): one track per person, A Ritik, B Arsha, C
  Shrey, with each track's experiments and findings, taken from the FINDINGS headings:
  - A: F1–F14, F20, F26–F28, F32, F36, F38, F39, F41–F45;
  - B: F15–F17, F25, F29, F35, F37, F40, FB1;
  - C: F18, F19, F21–F24, F30, F31, F33, F34, FC1–FC4.
- Across the tracks: Ritik the human rater (the second rater an AI model, the judges under the Nov 4 protocol);
  infrastructure and coordination Ritik; the talk's speakers from TALK_MAP (Ritik 1–3, Arsha 4–6, Shrey 7–10).
- No AI tool is named as a contributor. Arsha and Shrey to read it.
- `make_submission.py --check` now reports it ready; the checklist (`docs/submission/README.md`) says so.
- `test_make_submission.py`'s real-folder test asserted the placeholder; it now asserts the statement is written
  with the hard rule's mapping. The fixture tests for the placeholder are unchanged.

## 3. Held back

- **`LICENSE` (MIT):** not committed until Arsha and Shrey agree in writing.
- **The final slides:** not committed (slide 6 quotes model text).
- **`cot-disclosure/github_final/`:** stays local.
- **GitHub settings** (About, topics, Pages, branch protection): Shrey's, as the repository's owner, in the web UI.
- **After Dec 10, on Ritik's say:** the citation's version and release date, the tag `v1.0.0` and the release.

## 4. Checks

- Every README number and finding code checked against FINDINGS, FINDINGS_B and FINDINGS_C; the matched-recount link
  resolves; the team table agrees with `CONTRIBUTIONS.md`.
- `tools/check_links.py`: 0 broken links. `tools/export_summaries.py --check`: all numbers-only.
- **The CI, reproduced on the Mac:** a fresh clone of `659ccf0` with these changes and no gitignored data; a new venv
  without torch, transformers and peft (the workflow's `grep`), with Chromium; global git config off; `CI=true`.
  - **Python 3.12, as the package had it:** 18 failed, 5 errors, 1,074 passed, 86 skipped (332 s):
    - 14 failures and the 5 errors reach torch or transformers;
    - 4 read produced data the clone doesn't have (the demo's `smoke.json`, `steered_cases.jsonl`,
      `sol_vllm_runs.jsonl`; the Sol copy);
    - 1 is the contributions test (§2);
    - 1 is real: `test_trackb_final.py` reads with `Path.read_text(newline=...)`, new in Python 3.13.
  - **The fixes, in Ritik's paths only:**
    - `tests/conftest.py`: a test that reaches torch, transformers or peft where it isn't installed is skipped, naming
      the package. Where they are installed nothing changes: the affected files on the Mac gave 390 passed, 1 skipped,
      the skip as before (a tokenizer not cached).
    - a fixture, `produced_or_skip`: it skips only when the missing file is gitignored (`git check-ignore`), so a
      missing tracked file still fails. Used by the demo's rebuild, draw and Sol plan tests. The Sol test is split so
      its data-free half always runs. The Sol pieces test skips without the Sol copy.
    - the workflow on Python 3.13, not 3.12. The failing test is Arsha's file, so it wasn't changed.
  - **Python 3.13, every fix applied, a second fresh clone:** 1,077 passed, 107 skipped, 0 failed (327 s); links and
    summaries pass. The workflow allows 30 minutes.
- **For Arsha** (her paths, not changed here):
  - `test_trackb_final.py` needs Python 3.13 for `read_text(newline=...)`; `open(p, newline="")` would run on 3.9.
  - Running `test_trackB_b20.py` as a whole leaves empty `results/trackB/b20/<model>/` folders in the real tree (no
    single test does it alone). A second run in the same checkout without the data then fails the Granite test. The
    CI runs once on a fresh checkout, so it passes there.
- The README's "Python 3.9+" is REPRODUCE's claim for the pipeline. The CI tests 3.13 only.
- **Full local suite** (the Mac, Python 3.14, with the data and GPU packages): 1,517 passed, 1 skipped (a tokenizer not cached, as before) in 17 min 35 s; one more than Nov 30's 1,516, from the
  split Sol test.

## 5. Next

- Arsha and Shrey: read `CONTRIBUTIONS.md`; agree (or not) to the MIT license in writing.
- Shrey: the GitHub settings; check the first run of the workflow on GitHub.
- Ritik: confirm the course subtitle and, if wanted, the acknowledgment's wording; the report Dec 10; then the tag.

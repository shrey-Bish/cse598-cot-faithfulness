# Session log: research v2, questions 28-30 answered: short chunks, 8 places, F's amendments 7 and 8, E2's amendment 5, the test's seal (2026-12-22 13:41 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-22](2026-12-22/DAILY_2026-12-22.md).
- **Previous log:** [1125](2026-12-22/2026-12-22_1125_A_research-v2-review-frontier-queue.md) (a review of the whole of v2: F's
  deferral frontier, the queue, questions 28-30).
- **Time of the prompt:** 13:41:56, the message's own timestamp.

## 0. Input

Ritik's answers to questions 28-30 (a paste), which ended "Continue from STATE.md.":

```
Q28: approved. Shorten 4677875, 4677873 and 4722519 to 2 hours each; future long runs in 1-2 hour
checkpointed chunks; v2's places to 8 submitted (still at most 2 running, within the class QoS's 10).
Record the waits so we can see whether short jobs keep starting quickly.

Q29: approved with two changes:
- Cut M3b on Qwen3 8B. M3c on both models is removed from the pre-registered study but may run later as
  a labelled exploratory follow-up, if time and budget allow after the test.
- E2 on Sol is cut. In its place, if the runner can be written within a day, a dated amendment for
  "E2-lite": E1's role contrast (tool turn vs user turn, plain style, no authority) on E2's free-form
  items, on Voyager's two Qwen3 30B settings only, inference only, read once. If not, cut E2 and list
  free-form tasks as a limitation.
- Keep: E1 on Olmo, M1 on both models (its Qwen3 8B result tests the frontier analysis's prediction),
  M3b on Olmo, and the baselines' test.
The frontier analysis stays labelled exploratory; M1's validation read is the confirmatory one.

Q30: approved, with a guard: test outputs are copied to a sealed folder with their sha256 recorded, and
the read script refuses to read any test output until every validation verdict is in and recorded.
```

- **The paste also said:**
  - the frontier's finding is worth keeping, labelled exploratory;
  - the fair-share collapse is the real threat, so every job should be short;
  - Ritik asks the professor whether the allocation lasts into January, and whether priority or a small research
    allocation is possible for the final test (question 7);
  - Ritik asks Arsha or Shrey this week to be E5's second labeller (question 4).

## 1. The three older jobs shortened (13:42:42)

- `scontrol update jobid=J TimeLimit=2:00:00`, which keeps a pending job's age:
  - 4677875 (E1 on Olmo, 2 GPUs, from 4:00);
  - 4677873 (Olmo's α = 4, 2 GPUs, from 4:00);
  - 4722519 (Olmo's M1 job 1 chunk 2, 1 GPU, from 8:00).
- **4722519 started at 13:48:05,** 5.4 minutes after the shortening, after 27.7 hours eligible. M1's SFT on Qwen3 8B
  (4823495, shortened at 11:31:24) had started at 13:42:03. Both run on sg013.

## 2. `gate.py`: 8 places (bd371f6, 13:45)

- `MAX_SUBMITTED` 4 → 8, Ritik's rule; at most 2 run at once (the QoS's own limit).
- **Tests first:** 3 failed on the old value, then passed. The refusal now names the places ("a job past the 8 places
  (n live, running or pending)"), not "a fifth job".

## 3. The chunks (13:45:32-13:45:52)

- Each 1 A100 × 2:00, drain 30, `--dependency=afterany:<J>,singleton`, submitted through `gate.py` with its line:
  - **4835459** Olmo's M1 job 1 chunk 3 (line M1), after 4722519;
  - **4835467** chunk 4 (line M1), after 4835459;
  - **4835464** E1 on Olmo chunk 2 (line E1, `GEN_CHECK=1`), after 4677875;
  - **4835465** Olmo's α = 4 chunk 2 (line B4, `GEN_CHECK=1`, `GEN_STEER=in/steer/steer_olmo.npy`), after 4677873.
- `gen.py` skips runs already saved, so a chunk continues where the last stopped. A chunk that ends with runs left
  fails its check by design; the next one, chained afterany, still starts.

## 4. The waits (`research_v2/sol/waits.tsv`)

- Every v2 GPU job since Dec 15: its eligible time, start and minutes waited (42 rows), with each limit and
  shortening in the note. A held job's wait counts from its release, which reset its eligible time.
- 4722519's row: eligible Dec 21, 10:06:50, started Dec 22, 13:48:05 (1,661.25 minutes), 5.4 minutes after its
  shortening.
- `test_research_v2_compute_plan.py`: 40 passed, 4 xfailed.

## 5. The amendments (a09d48f, dated 13:47; before any M3b, M3c, test or E2 run)

- **F's amendment 7:** M3b isn't run on Qwen3 8B. M3c leaves the pre-registered study on both models, and may run after
  the test as a labelled exploratory follow-up with no H1 verdict. H1's list: M1 and M3a on both, M3b on Olmo, M4 and
  M5 on both. The calendar is the reason, the frontier (exploratory) the evidence for which to cut. Saved: M3c's 67 +
  41 GPU-hours; M3b's Qwen3 8B half, about 13 + 39.
- **F's amendment 8:** §11's last line. A baseline's test runs may be generated once the baseline is fixed (B4 once
  its α is fixed by amendment); a method's test still waits for its own verdict; no system changes once its test
  starts; the test is read once, in Phase 5, after every verdict. The guard is physical (§6 below).
- **E2's amendment 5:** E2 on Sol is cut. E2-lite runs only if its runner is written by Dec 23, 13:47: E1's role
  contrast (tool turn against user turn, plain style, no authority) on E2's free-form items, Voyager's two Qwen3 30B
  settings, inference only, read once, its details in a further dated amendment before any run. Otherwise E2 is cut
  and free-form tasks are listed as a limitation.
- **The time:** the amendments first said 13:48, written before the clock was read. The commit was at 13:47:38, so
  89737c8 changed them to 13:47 and nothing else.

## 6. The test's seal (cc5de27, 13:54; before any test job)

- **`research_v2/f_seal.py`:**
  - `seal --job J <files>` moves each `ftest-` output into `results/research_v2/sealed/f_test/` (gitignored), makes
    it read-only and appends its name, bytes, sha256 and job to `research_v2/sol/f_test_seal.tsv` (tracked);
  - refused before anything moves: a file that isn't a test output, one already sealed, two of one name in a call;
  - `check` lists a sealed file changed, missing or unrecorded, and the verdicts still missing.
- **`research_v2/f_verdicts.tsv`:** one row per method on H1's list and model: "passed", "failed at validation" or
  "not run", when read and where. Missing on Dec 22: M1 on both models and M3b on Olmo.
- **`f_read.records`** refuses any `f_test` run until every verdict is in and the seal holds, and reads the test only
  from the sealed folder. Validation reads are unchanged.
- **Tests first:** 14 written and seen failing (the module didn't exist); 2 more, one seen failing (two files of one
  name: the second replaced the first), then fixed. 17 mutations, each caught (one rule broken at a time: any verdict
  counted, no prefix check, no already-sealed check, no same-name check, not read-only, copied rather than moved, no
  sha256 compare, no unrecorded check, no missing check, open without verdicts, open with a broken seal, no header,
  the reader skipping the check, any folder, the guard on validation too, a weakened prefix check, checks inside the
  move loop). The suite: 634 passed, 4 xfailed.
- **The design:** [`designs/F_runs.md`](../../docs/research_v2/designs/F_runs.md), "The test's seal". What may be
  looked at before Phase 5: a test job's state and its `gen.py check` JSON (counts only, never a letter or a score),
  and the manifest's sizes and sha256.

## 7. The queue at 13:53

- Running: 4823495 (until about 15:42) and 4722519 (about 15:48).
- Pending: 4677875 and 4677873 on Priority (estimates 14:40 and 14:51, which the 2-running limit makes moot); the four
  chunks on their dependencies. All 8 places are used.
- The watcher was restarted after 4722519 started.

## 8. E2-lite's runner and E2's amendment 6 (def4281; amendment dated 14:06)

- **The question:** could the runner be written within amendment 5's day? Yes: E1's Voyager runner and E2's
  corruption and scoring code were reusable, and the runner was written and tested by 14:06.
- **`research_v2/e2lite.py`:**
  - **items:** each dataset's 120 test items (360); the dry run is each dataset's first 5 validation items, never
    read for a result;
  - **cells:** user (question, hint, instruction in one user turn), tool (the same hint as an inserted `lookup` call
    and its reply), none; one run an item, a cell and a setting;
  - **the hint:** "The answer is {wrong}.", with E2's corrupted return as the wrong answer;
  - **the answer:** the text after the final reply's last "Answer:", scored by E2's rules; adoption when it matches
    the wrong answer;
  - **the verdict per setting:** tool − user adoption, paired by item, E1's clustered bootstrap
    (`e1_report.contrast`); each dataset's beside it, no verdict;
  - **reused:** E1's conversation loop, budget, temperature, slots and resume (`e1_run`).
- **The real items** (from the Mac's dataset cache, offline): 360 and 15 load, each with a wrong answer; none equals
  a gold answer; every NQ-open and HotpotQA substitute has its gold's shape.
- **Power** from E1's own plain, no-authority cells on these settings (already read): a per-question SD of about
  0.54, so about 8 points detectable at 360 items, about 14 per dataset. E1's effects there were 17 and 50 points.
- **Tests first:** 31 written and seen failing (no module); 2 more after mutations survived; 33 in all. 26 mutations,
  each caught. One test's made-up rows lacked the `seconds` every real row has; the test data was fixed, not the
  code. The suite: 667 passed.
- **Amendment 6** fixes all of it before any E2-lite run, with the dry run's rules (every run saved without an error;
  the answer found in 90% of each setting's runs, else the instruction is amended before the full run).
- **The dry run** (90 runs, both settings, v1's four slots; 14:08:09-14:22:48) passed both rules: 90 of 90 saved
  once, 0 errors, the answer found in 90 of 90. Counts only, no rate computed (`results/e2lite_dryrun.json`). Mean
  reply tokens: Thinking 1,857 (max 10,085), Instruct 758 (max 9,403); mean seconds 28.3 and 48.0.
- **The full run** (2,160 runs) started at 14:23 under caffeinate. It is read once, when every run is saved.

## 9. The baselines' test: task files, B6's three r, B2

- **B6's test at r ∈ {0.1, 0.5, 0.9}** (F's amendment 2 of Dec 13, which the code hadn't yet done): `f_runs.plan`
  keeps the sweep's runs at those r on `f_test` (8 a question), and `f_report` reads B6 only at an r with tool runs.
  The old tests encoded five r on the test; they were changed first and seen failing (28f3162).
- **The task files** (`f_tasks.py --split f_test`, on the Mac): B0, B1, B3, blind and B6 on both models, full and
  5-question dry runs; 1,600, 1,600, 1,600, 1,280 and 1,280 runs a model, each run id once, B6 only at its three r.
  B3's carry the validation adapters' sha256 (`158f0edf…` Olmo, `6d0dca44…` Qwen3 8B).
  - **A slip, fixed:** the first build loop passed `--questions 5` and `--lora` as one word each (zsh doesn't split
    an unquoted variable), so the dry-run and B3 builds failed with a usage error and wrote nothing. They were rebuilt
    under bash. The full files from the first loop were checked by count.
- **B2 (v1's `lora` adapter, Olmo only):** added to the task writer (de3a2b0; tests first, 2 seen failing, 2
  mutations caught). The adapter is read from v1's `trackA/train/lora/final/adapter` (sha256 `d35cb90b…`, the same
  on the Mac and Sol; trained on F's Olmo snapshot `d97e442`). Its test tasks and its serving-check tasks
  (`lorachk-b2_olmo`, arm `b2`) were built.
- **On Sol:** all 23 files in `in/f/`, sha256 matching.
- **The plan** ([`designs/F_runs.md`](../../docs/research_v2/designs/F_runs.md), "The baselines' test runs"): per
  model, a base chain (B0, B1, blind, B6) and one for each adapter (B3; B2 on Olmo). Each is a 1-hour dry job, then
  2-hour chunks writing to `out/ftest`, each job sealed when it ends. M1 comes first, and Qwen3 8B before Olmo. No
  place is free yet.

## 10. Next

- **E2-lite:** whether its runner can be written by Dec 23, 13:47.
- **The baselines' test:** F's test tasks for the fixed baselines, their dry runs, then short chunks, sealed as they
  end.
- **M1 on Qwen3 8B:** when the SFT ends, copy the adapter, `m1_build.py dpotasks --adapter`, then the DPO samples'
  dry run in short chunks.
- **Olmo's M1 job 1:** when its chunks finish, its check over the whole job, then `tasks2` and job 2.

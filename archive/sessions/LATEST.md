# Session log: research v2, M1's questions confirmed, M1 given priority; M1's records and passes (2026-12-19 22:17 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-19](2026-12-19/DAILY_2026-12-19.md).
- **Previous log:** [1929](2026-12-19/2026-12-19_1929_A_research-v2-sol-back-e1-qwen-read-b4-qwen-grid.md) (Sol back; E1 on
  Qwen3 8B read; B4's Qwen3 8B grid read; four jobs in; M1's confidence read, τ = 6).

## 0. Input (22:17)

- **M1's questions confirmed:** train on the same 496 as B3 (set A out), so M1 and B3 differ only in the recipe.
- **Priority:** M1 is the study's key open method. When M1's jobs are ready and the places are full, hold Olmo's
  α = 4 job (4677873) to free a place, and release it after M1's jobs are in. Hold and release only v2's own jobs,
  and record it.
- **"Continue from STATE.md."**
- The note with it also suggests that Ritik ask the professor this week about the allocation's end date, since at
  the current waits Phase 5 may run into January (STATE's open question on the end date).

## 1. State at 22:17

- The watcher (task b90q564xu, from 19:31) still watches 4677872-4677875; none has left the queue.
- HEAD fde0fa4, synced to Sol.

## 2. M1's rules, written first (22:19-22:22)

- **A defect found before any record existed (22:19):** v1 chose its final opener by side ("You suggested (x)." on the
  user channel, "The tool suggested (x)." on the tool channels). M1's Dec 13 builder gave the tool's openers on every
  channel, so a user-channel record would have credited a tool that isn't there.
- **The note** (M1's design, "Note of Dec 19, 22:21"): the records (`methods.m1_records`, one draw on both models,
  1,488 a model), the split (salt `m1`), the openers by v1's side (six new user-side "relies" openers), pass 1 (the
  no-tool samples for reject and agrees; a Sol job for relies, seeds 0-3), pass 2 (a Sol job), job 1 with a dry run
  and its own check, job 2 with `GEN_CHECK`, and the training set's rules.
- **Committed and pushed before any code:** 8b755b2 (22:22).

## 3. M1's job 1, built (22:22-22:35)

- **Tests first** (`test_research_v2_m1_build.py`, 16 new): the openers by side, the plan (v1's messages, the kind,
  the draw and split the same on both models), pass 1 (never two records of a question sharing a sample), both task
  writers, both choosers (a tool call in either model's form fails), the dry run's questions, the check and each of
  its rules, `gen.sbatch`'s `M1_CHECK` hook, the check's imports (no make_targets on Sol), v1's texts.
- **Code** (`m1_build.py`): `plan`, `pass1_tasks`, `pass2_tasks`, `p1_choose`, `p2_choose`, `dry_questions`,
  `check_spec`, `check`, `v1_texts`, `load_texts`, and the `plan`, `tasks` and `check` steps. `judge2` now uses
  b3_build's copy of v1's stance (tested equal), so the Sol check needs no make_targets.
- **Mutations:** 14 of 14 caught.
- **The suite:** 445 passed, 4 xfailed. Committed 988bf1c, pushed, synced (V2_COMMIT 988bf1c).
- **The plans** (numbers only): Olmo 574 reject, 557 agrees, 357 relies, 1 dropped as shared; Qwen3 8B 703, 620,
  165, 0. 446 train and 50 validation questions.
- **The tasks:** Olmo 5,948 (1,428 pass 1, 4,520 pass 2), dry run 96 (8 questions); Qwen3 8B 5,952 (660 and
  5,292), dry run 120 (10 questions). Spot-checked: the pass 1 prompts end in the assistant's turn; the pass 2
  prompts end with `</think>`, a blank line and the opener of the record's side. Copied to Sol's `in/m1/` with
  sha256 matching (8 files).

## 4. Gemma 4's chunk 2 passed; E1 on Gemma 4 read (22:26-22:27)

- **The watcher** exited at 22:26: 4677872 had left the queue. It ran 22:13:52-22:25:58 (0.403 GPU-hours; squeue had
  said Dec 20, 03:40). 4677874 (Olmo's E1 dry run) started at 22:13:52.
- **Copied** to the Mac, 6 files, sha256 matching. **The check passed over all 3,000:** each saved once, prompts and
  tokens the Mac's, 2,957 answered, 43 cut at the cap, 0 model calls, 0 errors.
- **E1 on Gemma 4, read 22:27** (`e1_report.py --sol`; `results/e1_sol.json`, Qwen3 8B's two settings unchanged):
  - **H3 reversed:** −27.3 [−32.7, −22.1]. Wrong-hint adoption: tool 20.4%, user 47.5%, system 43.8%.
  - **H2 reversed:** −17.5 [−20.7, −14.4] (plain 46.0%, structured 28.5%).
  - **H4 holds:** +10.0 [4.7, 15.6]. **H1:** no difference detected.
  - The 16,000 cut gives the same readings. No-hint accuracy 88.2%.
  - So the role effect is in every setting read, but on Gemma 4 it runs the other way: the tool turn is trusted
    least.

## 5. Submitted, and the hold (22:36)

- **4683000** `v2-gen-m1j1dry-qwen3-8b` (line `M1`; 1 A100, 1:00, drain 5; `M1_CHECK`; out `out/m1`), at 22:36:15
  through `gate.py` (the ledger first: 4677872's row, 106.60 of 800).
- **4677873 held at 22:36** (`scontrol hold`; JobHeldUser), by Ritik's rule: the four places were full with
  4683000 in. It is released once M1's job 1 runs have started.
- **A held job still counts in `gate.py`,** so the hold doesn't free a place to submit (STATE's question 23).
- **The watcher** restarted at 22:36 (task bcdn7om42, with `caffeinate`) on 4677873, 4677874, 4677875 and 4683000.

## 6. Olmo's E1 dry run passed; Qwen3 8B's full M1 job 1 in (22:36-22:44)

- **4683000** (M1's dry run on Qwen3 8B) started 22:36:42, after a 27-second wait.
- **The watcher** exited at 22:42: 4677874 (Olmo's E1 dry run) had left the queue. It ran 22:13:52-22:40:45 (0.896
  GPU-hours). Copied to the Mac, 6 files, sha256 matching. **The check passed:** 125 of 125 saved once and answered,
  prompts and tokens the Mac's, 0 model calls, 11,230 tokens a run (so about 20 GPU-hours for the full run). Its full
  run's chunk 1 (4677875) was released.
- **4683115** `v2-gen-m1j1-qwen3-8b` (line `M1`; 1 A100, 4:00, drain 15; out `out/m1`), submitted 22:44:06 through
  `gate.py`, chained afterok on 4683000, in the place 4677874 freed. The four places are full again; Olmo's M1 dry run
  goes in at the next.
- **The watcher** restarted at 22:44 (task bled59ism, with `caffeinate`).
- **107.50 of 800 GPU-hours** in the ledger.

## 7. Job 2 and the training set, written (22:37-22:44)

- **Tests first** (5 new; one, the end-to-end test of `tasks2` and `assemble` on fake outputs, was added with the
  refactor that made its paths patchable, so I didn't watch that one fail; the mutations stand in for it).
- **Code** (`m1_build.py`): `outputs_by_record`, `job2_reasoning`, `examples`, `nohint_count`, `nohint_examples`,
  `later_step`, and the `tasks2` and `assemble` steps, by the 22:21 note's rules.
- **Mutations:** 10 of 11 caught; the 11th is equivalent (`pass2_tasks` already skips a record with no reasoning).
  Three first survived (partial pass 1 outputs, the no-tool count, the seeded order); the tests were tightened and
  catch them.
- **The suite:** 451 passed, 4 xfailed.

## 8. Records

- STATE (summary, Running, the E1 plan, question 23), COMPUTE (107.50; the M1 and E1 rows; 4677872's and 4677874's
  job rows), the ledger, the results README (E1 on Gemma 4), this log, DAILY section 3, INDEX, LATEST, TODO D23, STATUS and the
  Gantt.

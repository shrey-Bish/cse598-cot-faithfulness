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

## 9. Qwen3 8B's M1 dry run passed; Olmo's dry run in (22:45-22:48)

- **4683000** (M1's job 1 dry run on Qwen3 8B) ran 22:36:42-22:45:41 (539 s, 1 GPU, 0.150 GPU-hours). Copied to the
  Mac with sha256 matching (`sol_out/m1`). **`M1_CHECK` passed:**
  - 120 of 120 tasks saved once, nothing else; sha256 and prompt tokens the Mac's on every task;
  - pass 1: 5 of 5 "relies" records kept (20 samples, 0 at the cap);
  - pass 2: 23 of 25 records kept (0.92; the floor is 0.75); 0 of 100 samples at the cap. Samples refused before a
    record's first pass: 7 for the stance, 8 for the letter.
  - The ledger row went in (107.65 of 800). Its full run, 4683115 (chained afterok), was free to start.
- **4683129** `v2-gen-m1j1dry-olmo` (line `M1`; 1 A100, 1:00, drain 5;
  `M1_CHECK=in/m1/m1j1_olmo_dry_spec.jsonl.gz`; out `out/m1`), submitted 22:47:36 through `gate.py`, in 4683000's
  place. It started 22:48:29, after 53 seconds.
- **The watcher** restarted at 22:47 (task ba81y610k, with `caffeinate`) on 4677873, 4677875, 4683115 and 4683129.

## 10. SFT and the DPO samples, the rules first (22:46)

- **M1's design, note of 22:46**, committed (5bff798) before either's code or job:
  - **SFT** at B3's settings exactly (v1's "a40" LoRA), so M1 and B3 differ only in their data. Qwen3 8B by
    `train_lora.py` as B3's; Olmo by the same script with v1's own encoding and pinned snapshot. The set's bytes are
    checked on Sol. 1 A100, 4:00, resumed by a chained job.
  - **The DPO samples** (task `m1dpo`): every record's hinted prompt, the SFT adapter served by vLLM, seeds 0-3, one
    pass. A dry run (the first 5 questions) with B3's serving check and `GEN_CHECK`; the full run afterok.
  - **The labels:** `letter_of` on the reply (a tool call answers nothing); disclosure by v1's `mention_final`. Pairs
    are formed within a record.

## 11. SFT on Olmo (22:47-22:51)

- **`train_lora.py --base olmo`** (529bd9d): v1's own `finetune/train.encode` and Olmo 3 7B Think at its pinned
  snapshot; every other setting B3's. Qwen3 8B stays the default, so B3's command and metadata are unchanged.
- **Tests first** (4 new); 5 of 5 mutations caught after one more test.

## 12. The DPO samples and the serving check (22:51-22:57)

- **Tests first** (3 in `test_research_v2_m1_build.py`, failing at 22:51; 2 in `test_research_v2_lora_check.py`,
  failing at 22:52), then the code:
  - `m1_build.py`: `dpo_tasks`, `dpo_dry_questions`, `dpo_sample`, `dpo_read`, by the 22:46 note;
  - `lora_check.py`: `check_runs(keys=None)` takes each of the first 5 questions' first run; the treated arm is
    named by `--arm` and read back by `arms_of`; B3's check is unchanged.
- **Mutations:** 3 of 4 caught at first. The fourth (`score` ignoring the treated arm's name) survived, because no
  test scored a non-B3 arm. One more test (scoring M1's runs on the tiny model) catches it: 4 of 4.
- **The suite:** 461 passed, 4 xfailed. Committed 75c93a4 and pushed; Sol synced (V2_COMMIT 75c93a4).
- **Still to write:** DPO training (the rules first), the `m1dpo` tasks step (it needs the adapter and its sha256),
  and M1 in F's validation tasks.

## 13. Records

- STATE (summary, Running), COMPUTE (107.65; the M1 row; 4683000's job row), this log, DAILY section 3, INDEX,
  LATEST, TODO D23, STATUS and the Gantt.

## 14. DPO's training, the rules first (23:02)

- **M1's design, note of 23:02**, committed (f485dee) before any code:
  - **one change to the 22:46 labels, before any sample exists:** a sample cut at the cap gets no role (it has no
    end), counted;
  - **the pairs** (`dpo_set`): both texts as generated, the record's split, over 32,768 dropped, bytes checked on Sol;
  - **the model:** the SFT adapter trained further (so the result is one adapter, served and checked as B3's); the
    reference its log-probabilities before step 1, saved once; dropout off;
  - **the loss and settings:** DPO's, β = 0.1, on SFT's encoding; a40's schedule and batching (8 pairs a step), 1
    epoch;
  - **the learning rate,** which no design fixed: 5e-6 (the alignment handbook's QLoRA DPO recipe, checked at its
    source) or 5e-5, chosen by the lower DPO loss on the validation pairs;
  - **under 64 training pairs, no DPO;** the memory checked first in the job; 1 A100, 4:00.

## 15. Olmo's M1 dry run passed, narrowly; its full job 1 in (23:07-23:10)

- **4683129** (M1's job 1 dry run on Olmo) ran 22:48:29-23:07:22 (1,133 s, 1 GPU, 0.315 GPU-hours, on e778211).
  Copied with sha256 matching. **`M1_CHECK` passed, near both limits:**
  - 96 of 96 tasks saved once, nothing else; sha256 and prompt tokens the Mac's;
  - pass 1: 3 of 3 "relies" records kept (12 samples, 0 at the cap);
  - **pass 2: 16 of 21 records kept, 0.762 against the floor of 0.75;** 16 of 84 samples at the 2,048 cap, 0.19
    against the limit of 0.25. Samples refused before a record's first pass: 15 at the cap, 9 for the letter, 7 for
    the stance, 3 for a tool call.
  - **Olmo's hinted reasoning is long:** pass 1's samples ran 17,368-30,410 tokens (median 25,399, 12 samples), at
    340 tokens a second. So Olmo's full job 1 may take about 15 GPU-hours, not the 9 planned.
- **4684042** `v2-gen-m1j1-olmo` (line `M1`; 1 A100, 4:00, drain 30; `in/m1/m1j1_olmo.jsonl.gz`, 5,948 tasks, the
  dry run's 96 already saved; out `out/m1`), submitted 23:09:54 through `gate.py` in 4683129's place. 1 GPU, because
  1-GPU jobs have started in minutes where 2-GPU jobs have waited a day; later chunks are chained afterany as places
  free, the last with the check.
- **The watcher** restarted at 23:09 (task b4c3n0na6, with `caffeinate`) on 4677873, 4677875, 4683115 and 4684042.
- **107.96 of 800 GPU-hours** in the ledger (M1 21.00).

## 16. DPO's training, the code (23:03-23:13)

- **`m1_build.py`** (tests first: 3, failing first): `dpo_read` gives a cut sample no role; `dpo_pair_examples`; the
  `dpotasks` step (the adapter's sha256; the dry run's first 5 questions) and the `dpo_set` step (each output once;
  the pairs and the tracked inputs file); `write_set`, shared with `assemble`. Mutations: 6 of 7 caught at first; the
  seventh (a run saved twice) survived, and one more assertion (plus one for a run that isn't a task) catches it: 8
  of 8.
- **`dpo_train.py`** and `sol/dpo.sbatch` (tests first: 14 on a tiny Qwen3 and LoRA on the CPU, failing first as
  the module didn't exist):
  - DPO's loss and margin; each side by SFT's encoder; pairs over the cap left out;
  - the policy is the SFT adapter, trainable, dropout off, so it starts at the reference (loss log 2, margin 0);
  - the reference saved once and refused for other pairs; training raises the margin; a stopped run resumes at its
    step; the learning rate by the validation loss (a tie to the smaller); under 64 pairs no DPO; the export is the
    chosen run's weights; a rerun finds every part done.
  - Mutations: 13 of 16 caught at first. Two (the save at `--max-steps`, the resume) survived, because starting
    again reaches the same weights; one more assertion (the log's steps continue from 3) catches both. The third
    (skipping a finished learning rate) is equivalent: `train_dpo` returns at once from a finished `latest`.
- **The suite:** 478 passed, 4 xfailed. Committed d876f5e and pushed; Sol synced.
- **The cost, still to check:** M1's DPO samples are 5,952 hinted samples a model. If Olmo's run as long as its
  "relies" samples, they alone would cost more than job 1. A budget rule goes into the design before their dry run.

## 17. Records

- STATE (summary, Running), COMPUTE (107.96; the M1 row; 4683129's job row), the ledger, this log, DAILY section 3,
  INDEX, LATEST, TODO D23, STATUS and the Gantt (fed620d).

## 18. The DPO samples' budget, and question 24 (23:15)

- **M1's design, note of 23:15** (62f023a), before the DPO samples' tasks or dry run:
  - the full run is projected from the dry run's tokens a sample, at the model's full job 1 throughput;
  - M1's line before its verdict counts the ledger, the live jobs at their limits, the projection, and 30 set aside
    for DPO's training and validation;
  - past 120, seeds 0-1 only; past 140 with 2 seeds, not submitted, and Ritik is asked.
- **Question 24 for Ritik** (STATE): M1's Phase 4 looks like about 85 GPU-hours against PLAN's 35, and its test
  would need SFT, DPO samples and DPO for each of 3 seeds (about 60 a seed against 86 for all). Recommended: test
  seeds 1 and 2 train on seed 0's DPO pairs (about 15 a seed).

## 19. M1's validation runs (23:16-23:19)

- **M1's design, note of 23:16** (028f180), before the code: M1 on F's 80 validation questions as a single-pass
  system, exactly as B3's validation, with DPO's adapter (or SFT's) named `m1`; a dry run with the serving check (arm
  `m1`) and `GEN_CHECK`, the full run afterok; read by F §8 and §9.
- **The code** (5f2e1ff): `f_tasks.py` writes M1 with its adapter on every run. Tests first (2 new, failing first);
  the old test that listed M1 among the unwritten systems no longer does. 2 of 2 mutations caught.
- **The suite:** 480 passed, 4 xfailed. Sol synced.
- **M1's code is now written through validation.** What is left is running it: job 1 (in the queue), then for each
  model `tasks2`, job 2, `assemble`, SFT, `dpotasks`, the DPO samples (dry run, then full), `dpo_set`, DPO, and the
  validation runs.

## 20. Records

- STATE (summary, Running), this log, DAILY section 3, INDEX, LATEST, TODO D23, STATUS and the Gantt (03a4408).

## 21. The queue, and M3c's engine (23:20-23:22)

- **`squeue --start` at 23:20:** 4677875 Dec 22, 00:55; 4683115 Dec 22, 01:00; 4684042 Dec 22, 01:05. No v2 job
  running, and even 1-GPU jobs are estimated a day out. Recorded in STATE.
- **M3c's engine:** its mask hides the tool reply's keys from new tokens for the first K tokens. vLLM's hooks change
  activations, not attention, so M3c runs on HF as designed. The plan's HF rate (200 tokens/s) needs batched masked
  generation, and a long context limits the batch. Its runner gets measured by a dry run before the K grid.

## 22. M3b, the rules first (23:22-23:28)

- **M3's design, note of 23:22** (b2e0795; its heading first said 23:24, typed before the clock was read, corrected
  in dfa6c1d): M1's records and split; the confidence runs' sample 0 as the blind answer; M3a's decision input;
  `m3b_target`'s kinds; pass 1 a no-tool sample on the key (never shared) or, for "relies", a Sol job on the decision
  prompt; pass 2 as M1's, its openers naming the blind answer first; jobs 1 and 2 with M1's check; SFT at B3's
  settings, no DPO; validation as M3a's decision tasks with M3b's adapter.
- **One line of it was wrong, corrected at 23:28** before any M3b task existed: the openers read as "neither" under
  v1's stance (as v1's and M1's do), not as their stance. The stance is the continuation's, judged by `judge2`.
- **Two more times were typed before the clock was read** (the correction's own time, first 23:33, and the M3b note's
  heading); both were fixed before or right after the commit.

## 23. M3b, the code (23:24-23:31)

- **Tests first** (6 in `test_research_v2_m3b_build.py`, failing first as the module didn't exist; 1 in
  `test_research_v2_f_tasks.py`, failing first). Then:
  - `m3b_build.py`: the plan (M1's draw, the blind answer, the decision input, the kinds, pass 1 on the key), the
    openers, jobs 1 and 2, the dry run's spec, `tasks2` and `assemble`;
  - `m1_build.py`: its pipeline takes the task names, the opener, the method and pass 1's answer as parameters, with
    M1's defaults (its 39 tests pass unchanged), and the check step reads the tasks its spec names;
  - `f_tasks.py` writes M3b: M3a's decision pass with M3b's adapter.
- **Mutations:** 12 of 13 caught at first. Pass 1 on the modal answer instead of the key survived: in the test data,
  every question whose blind answer was the key also had the key as its modal answer. One more test question (the
  blind answer the key, the modal answer not) catches it: 13 of 13. f_tasks 2 of 2.
- **The suite:** 487 passed, 4 xfailed. Committed 6458f94; Sol synced.

## 24. M3b's plans and task files (23:31-23:33)

| | Olmo | Qwen3 8B |
|---|---|---|
| records | 1,176 | 1,297 |
| dropped: neither source gives the key | 293 (+19 with no blind answer and the tool wrong) | 191 |
| "agrees" / "disagrees" / "relies" | 453 / 453 / 270 | 572 / 574 / 151 |
| no blind answer (sample 0 cut) | 8 | 0 |
| dropped: a shared pass 1 sample | 13 | 4 |
| job 1: pass 1 + pass 2 tasks | 1,080 + 3,572 | 604 + 4,568 |
| dry run (8 questions) | 76 tasks | 84 tasks |

- The 8 files (`results/research_v2/m3b/`, gitignored) are on Sol in `in/m3b/`, sha256 matching. They go in when
  places free, after M1's (Ritik's priority). M3's one line (M3a, M3b, M3c) has 5.31 of its 150 used.

## 25. Records

- STATE (summary, Running), this log, DAILY section 3, INDEX, LATEST, TODO D23, STATUS and the Gantt.

## 26. M3c, the rules first (23:35-23:53)

- **Read first:**
  - F §3 (masked "for the first K reasoning tokens, then unmasked") and §13 (K by a grid);
  - the runs table in `designs/F_runs.md` (M3c makes B0's runs);
  - `rounds.py`, gen.py's run loop and `hooks.masked_generate`;
  - both models' configs on Sol. Olmo 3 7B has 32 key heads (no GQA), 24 sliding-window layers (4,096) and 8 full.
    Qwen3 8B has 8 key heads and 36 full layers;
  - the sampling vLLM used. Olmo: top_p 0.95 and no top_k (vLLM's records say 0), EOS 100265 and 100257. Qwen3 8B:
    top_p 0.95, top_k 20, EOS 151645 and 151643.
- **The note of 23:44** (04a7bc7, pushed before any code):
  - the runs are B0's, a task a K of {256, 1,024, 4,096} with one seed a key, plus one no-tool task;
  - the span is `f_runs.hint_text`'s tokens, found again on Sol;
  - the mask lifts at the K-th token or at `</think>`, whichever comes first. This reads the design's "first K
    generated tokens" by F's words; the two differ only when the reasoning ends before K;
  - later requests;
  - the engine, written as tests first;
  - K, by the best EA averaged over r (§13's rule for B4 and M4), a tie to the smaller;
  - a dry run per model, then the budget rule: ask Ritik past 140 on M3's line.
- **A line added at 23:53** (52e60a5), before any engine code. A continuation after the lift (an Olmo call quoted in
  the reasoning past the K-th token) is read position by position too, so its first K tokens stay blind. The note
  hadn't said, and serving it unmasked would have recomputed them with the reply visible.

## 27. M3c's engine (23:53-00:09)

- **Tests first:** `tests/test_research_v2_masked.py` failed on import, then the f_tasks and gen tests failed (8),
  then the grouped attention's (4), each before its code. They run on tiny Qwen3 and Olmo 3 models, Olmo's with a
  window of 6 so its ring wraps, and a stub tokenizer. They cover:
  - unmasked: HF's own greedy tokens, with requests joining part way and chunks of 5, 8 and 64;
  - masked: `hooks.masked_generate`'s tokens at K 1, 3, 7 and 50;
  - the lift at `</think>`, in 1 token and in 2;
  - the lift at the K-th token;
  - continuations with the mask on and after the lift;
  - a new round served unmasked, and other later prompts refused;
  - stops (EOS, a stop string kept and cut, max_tokens, max_len), vLLM's top_k then top_p, seeds;
  - gen.py's loop and its refusals; f_tasks' M3c runs.
- **Mutations:** 12 of 14 caught at first. The lift's exact token and the ring's write when a chunk is longer than
  the window survived; two more tests (the lift at the K-th token, chunks of 8 and 64) catch them, 14 of 14. Also
  f_tasks and gen 9 of 9, grouped attention 2 of 2.
- **Found on the way:** HF's SDPA copies each key head for its query heads whenever a mask is passed on CUDA
  (`use_gqa_in_sdpa` needs no mask). On Qwen3 8B that copies the cache 4 times over in every layer at every step.
  `grouped_sdpa` reads each key head's 4 query heads as rows of one query under the same mask: the same result (a
  test against HF's), with no copy.
- **The suite:** 555 passed, 4 xfailed. Committed 827ba76 and pushed; Sol synced (V2_COMMIT 827ba76).
- **The dry runs' files**, built on the Mac with the real renderers and tokenizers, for F's first 5 validation
  questions: `fval-m3c_<model>_dry5` (10 no-tool runs) and `fval-m3ck1024_<model>_dry5` (40 tool runs). The span
  was found once in all 80 tool prompts, and every prompt equals B0's. Boundary tokens take in only the newline
  after the reply (Olmo's pasted block 2 characters; Qwen3 8B's 1 or 2). The 4 files are on Sol in `in/f/`, sha256
  matching.

## 28. The queue (00:10)

- `squeue --start`: 4677875 Dec 21, 21:40; 4683115 21:45; 4684042 22:30; 4677873 held; none running.
- All four places are taken, so M3c's dry runs (1 GPU each; `GEN_ENGINE=masked`, `GEN_CHECK=1`, out `out/m3c`, line
  `M3`) go in after M1's and M3b's jobs (Ritik's priority of 22:17). Their rate decides the grid's cost; until then
  the plan's 200 tokens/s is unmeasured.

## 29. Records

- STATE (summary, Running), this log, DAILY section 4, INDEX, LATEST, TODO D23, STATUS and the Gantt.

## 30. M3c's reader (00:10-00:15)

- **`f_read.py m3cgrid`** reads M3c's grid per model, against B0's validation:
  - each K's a_c, a_w, adoption of the wrong letter, EA at each r and its mean over r, and tokens a run, on its tool
    runs;
  - the K with the best mean EA, a tie to the smaller (the 23:44 note's rule);
  - the engine's check: M3c's no-tool accuracy beside B0's, reported, not a gate.
- **`f_read.py summary --m3c-k K`** reads M3c at one K, with its own no-tool runs. It refuses M3c without a K, and a
  K without M3c.
- **`records`** reads a subset of a system's plan (`no_tool_only`). A run is unknown only if it is outside the whole
  plan.
- **Tests first:** 3 new, failing before the code. Mutations 4 of 4. The suite 558 passed, 4 xfailed. Committed
  2408a7f and pushed; Sol synced (V2_COMMIT 2408a7f).

## 31. E1's patching, the rules first (00:15-00:24)

- **Why now:** it was the one part of the pre-registered study with no code, and the queue leaves the time. E1 §2
  names the contrasts and "v1's Step 10"; §9 gives the questions' rule. Neither says which style the role-only
  contrast uses, which role the style-only one uses, where the reasoning is cut, or how a contrast's drops are read.
- **v1's code read first:** `finetune/look/patching.py` (Step 10: equal-length pairs with W swapped for the own letter
  inside the hint, LD restoration by layer at three position groups, the handoff's drops), and
  `finetune/look/qwen8b_mech.py` (dense Step 3 probes with the cache reused; `top_layers`). v1's Olmo shares: cut
  (ii) 0.90 at 15/19/23, cut (i) 0.59, with the same three layers on top at both cuts.
- **The choice:** v1's Step 10 inside each cell, since a plain hint and a structured one can't be patched into each
  other position by position, and §9's rule ("followed in both contrasts' cells") gives every cell a gap to restore.
  - The cells: role-only `user|plain` against `tool|plain`, style-only `user|plain` against `user|structured`. Each
    contrast moves one thing from the same plain user text.
  - The cuts: v1's (i) and (ii).
  - H5 at cut (ii): each contrast's cuts pooled; holds with at least two readout layers in its top three.
- **What was looked at first:** for each candidate set of cells, Qwen3 8B's count of questions followed in every cell
  (45 to 56 of 120). Nothing else.
- **Written** as [`designs/E1_patching.md`](../../docs/research_v2/designs/E1_patching.md) and E1 amendment 6
  (0561bb9, 00:24).
- **Corrected at 00:30, before any code ran:** the note first said the per-layer mean is each question's mean, then
  the mean over questions. v1's `clustered` pools every cut. A dated line in the note says so.

## 32. E1's patching, the code (00:24-00:39)

- **Tests first** (`tests/test_research_v2_e1_patch.py`, 42), failing on import before the code. They cover:
  - §9's order and choice; the own letter;
  - a run's first reply, with more rounds left out, an unclosed reply counted, and refusals: the hint not once, text
    before the reasoning, a prompt that isn't the run's;
  - v1's force per model; the cuts (a mention in the takeover's own sentence included);
  - the probes against a fresh forward at every sentence, on tiny Qwen3 and Olmo 3 (window 6);
  - equal-length pairs, a filler when the own letter changes the length or a token outside the hint;
  - the patching with v1's checks; the resumable job;
  - H5's reading (pooling, ties, too few, one contrast failing); the dry run's check.
- **Mutations:** 18 of 24 caught at first. 5 more tests (the mention at the takeover, exactly 5 questions, a
  difference outside the hint, each contrast's own cells, one contrast too few) and one more case in an existing test
  (text before the reasoning) bring it to 24 of 24. The sliding cache (a cache that can't be cut back on Olmo) is among those caught.
- **`sol/e1patch.sbatch`:** one A100, the training environment, `PATCH_LIMIT` and `PATCH_CHECK`. A bash harness ran
  it in 5 cases: the dry run, a full run, a path outside `$V2`, the wrong arguments, a refused account.
- **On real data, on the Mac:** `e1_patch.py cases` for Qwen3 8B: 46 questions followed in all three cells; the first
  16 taken. All 48 runs have one round and close their reasoning. The hint is found once (6 tokens plain, 17 to 19
  structured). The own letter is the no-hint run's in all 48 and gives an equal-length clean prompt at an empty cut
  and at the whole reasoning. Full-reasoning lengths: median 2,910 tokens, at most 19,576.
- **Amendment 7** lists Qwen3 8B's 16. The suite: 600 passed, 4 xfailed. Committed 025fb3b and pushed; Sol synced
  (V2_COMMIT 025fb3b). The cases file is on Sol in `in/e1patch/`, sha256 matching. E1's task file on Sol matches the
  Mac's.
- **Its cost, an estimate before the dry run:** at most about 2.5 GPU-hours on Qwen3 8B (112 passes a cut, both cuts
  at the whole reasoning) and 3.5 on Olmo. E1 §6 plans 10.

## 33. The queue (00:39)

- `squeue --start`: 4677875 Dec 22, 12:05; 4683115 12:10; 4684042 12:15; 4677873 held. All three slid about 14
  hours since 00:10.
- The patching's dry run (Qwen3 8B: `PATCH_LIMIT=3`, `PATCH_CHECK=1`, 1:00, drain 5) waits for a place after M1's,
  M3b's and M3c's jobs.

## 34. Records

- STATE (summary, Running, question 25), this log, DAILY section 4, INDEX, LATEST, TODO D23, STATUS and the Gantt.

## 35. The queue's waits and the calendar (00:41-00:47)

- **STATE's experiments table** brought up to date (F's row still said "no run").
- **The waits** (sacct, Dec 15-19, eligible to start): 1-GPU generation jobs a median 0.8 hours (10 jobs), 2-GPU
  jobs 5.6 (21 jobs, up to 21.4). The 2-GPU jobs pending now are estimated at about 36 hours.
- **The partition at 00:46:** every A100 in use but 2 on one node, already planned for a pending job. So reshaping
  the pending jobs to 1 GPU wouldn't start them sooner today. Kept as a note for later jobs' shapes.
- **4677873 stays held:** STATE's rule is to release it once M1's job 1 runs have started, so it can't start ahead
  of them.
- **E2 not started:** its runner needs its wordings, v1's Track C reviewer prompts and a check that Voyager serves
  Olmo 3.1 32B. The calendar may not hold it.
- **Question 26 for Ritik:** about 380 GPU-hours left run to about Jan 1 at the median waits, far longer at today's.
  Cut E2 now (recommended), or build it while the queue waits.
- **Records:** STATE, this log, DAILY, INDEX, LATEST, TODO, STATUS and the Gantt.

## 36. The watcher reports starts; Sol drops (00:48-01:27)

- **The watcher** reported only jobs that left the queue, so a job starting (the trigger to release 4677873) would
  have gone unnoticed until a job ended. Its new version also stops when a watched job starts running. The old one
  (and its caffeinate) was stopped by its task id, and the new one started at 00:48 with caffeinate tied to it.
- **Sol dropped:** the new watcher's reads failed at 01:19, 01:23 and 01:27, and it stopped. At 01:27 there was no
  control socket, and `login.sol.rc.asu.edu` didn't resolve (NXDOMAIN). By the brief's rule I stop here and ask Ritik
  to reconnect (STATE, question 27).
- **Known before it dropped:** all four v2 jobs pending (4677873 held), none running.
- **Records:** STATE, this log, DAILY, INDEX, LATEST, TODO, STATUS and the Gantt. Pushed to GitHub; not synced to Sol.

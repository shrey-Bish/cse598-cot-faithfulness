# Session log: research v2, Sol reconnected; up to 4 jobs submitted with each model's next job chained; Qwen3 8B's dry run passed; Olmo's first M1 job read; M1's next jobs in (2026-12-14 08:57 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-14](2026-12-14/DAILY_2026-12-14.md).
- **Previous log:** [2312](2026-12-13/2026-12-13_2312_A_research-v2-budget-rule-phase2.md) (its §8: Sol unreachable
  from 02:23).

## 0. Input (08:57)

Ritik pasted a note on the outage: the ASU VPN had dropped, how to reconnect it, and the reply to send once
reconnected. That reply carries the decisions:

> Sol is reconnected (VPN). Check with ssh -O check, then continue as you planned: read Qwen3 8B's dry run
> (4033876), submit its full M1 runs if it passed, and keep Olmo's M1 jobs going.
>
> Question 8: yes. Allow up to 4 v2 jobs submitted at once (at most 2 running, the rest queued), always through
> gate.py, with every queued job's GPU-hours counted against the budget and its method's cap before it is submitted.
> Use Slurm dependencies (--dependency=afterany:<jobid>) to chain each model's next job, so the GPUs stay busy between
> sessions. Update gate.py, its tests and COMPUTE.md.
>
> The allocation's end date: unknown for now; I'm asking. Until I answer, plan as if it holds through Dec 31, and make
> sure every job's outputs are saved, so a sudden end loses at most the running jobs.
>
> Continue from STATE.md.

## 1. Sol reconnected; both jobs had ended (08:57-09:05)

- **The connection:** `ssh -O check login.sol.rc.asu.edu`: "Master running"; a non-interactive `ssh` reached
  sol-login02 at 08:57.
- **Both jobs had ended while the Mac was cut off** (sacct):
  - 4033876 (Qwen3 8B's dry run, third try): COMPLETED in 2:53 on sg002 (wait 2.7 minutes);
  - 4033879 (Olmo's M1 job 1): COMPLETED in 3:55:15 on sg002, from 02:21:55 to 06:17:10 (wait 5.6 minutes; it
    started as 4033876 ended). From 06:17 to the next submission at 09:08 no v2 job was live: the idle hours
    question 8 was about.
- **Read on Sol by a stdlib script over stdin, numbers only:**
  - **4033876 passed:** 40 of 40 saved, each once (22 and 18 by the 2 engines); vLLM's prompt tokens equal the
    Mac's for every run; every `prompt_sha256` matches the task file; none over 32,768; seeds 0-7, 8 a question;
    temperature 0.6, top_p 0.95, top_k 20 (the snapshot's); all "stop", none empty; completion tokens 1,850-6,640
    (mean 3,561); 0 unknown, 0 lost; both engines stopped "done".
  - **4033879:** 1,686 of 2,650 saved (847 and 839), each once; both engines stopped by the drain, with 964 not
    admitted, 0 lost in flight and 0 unknown outputs; prompt tokens, hashes and the cap as above; seeds 3-7; 1,659
    "stop" and 27 at the token cap ("length"); completion tokens 529-32,540 (mean 8,633, against the plan's 12,240);
    about 555 tokens/s an engine at full load (the bench: 461); the engines were ready 88 s after `gen.py` started.
  - **The end-of-job loss, measured** (from each run's finish time and length): the drain's tail ran 20.9 and 25.1
    minutes, worth 13.2 and 13.9 minutes of an engine's full-rate work, against about 11 assumed at the bench's
    rate (compute_plan's half of 22). The start took 1.7 minutes against 2.2. Together about 1% of a job more than
    assumed: about 2 GPU-hours over Olmo's work, inside the margin. On this task the rate and the run length went
    the other way.
- **Outputs copied to the Mac** (`cot-disclosure/results/research_v2/sol_out/`, gitignored; 13 MB): every file of
  `out/`, the M1 and dry-run files checked by sha256 against Sol's.

## 2. Up to 4 jobs submitted, each model's next job chained (09:00-09:08; e5b3926)

- **`gate.py`** (tests first: 10 failed against the old interface; 10 pass after):
  - reads the live jobs from squeue's own listing (`-O jobid,name,state,tres-per-job,timelimit,timeleft,comment`),
    its header required, so an ssh that read nothing is refused rather than read as no live jobs;
  - refuses a fifth job submitted (running or pending), and more than the account's max_submit. The QoS's own
    max_jobs (2 running) holds the rest pending;
  - the running GPU-minutes: a job whose own minutes are over the 960 cap could never start, so it is refused;
    running and queued jobs together may pass the cap, since the QoS keeps a job pending until it fits;
  - the 800 and the 150 count the ledger's ended jobs plus every live job, running or queued, at its full time
    limit, before the job is submitted. A live job's line is its sbatch comment (`--comment=line=M1`); a live job
    without one counts against every line;
  - a job named as a live one must be chained after the newest of that name (`--after`), and the gate prints the
    flags: `--comment=line=<line> --dependency=afterany:<newest>,singleton`;
  - three of my new test sums were wrong (795 + 4 is not over 800; 788 + 8 + 4 is 800, not over; the listing's sum
    is 154.75, not 158.8) and were corrected; the gate was right each time.
- **`gen.py`:** a chained job that finds every run of its shard saved ends without loading an engine (`stopped_by`
  `nothing_to_do`), so a follow-up that isn't needed costs seconds. A test (it fails if an engine is made).
- **`gen.sbatch`:** its usage names the comment and the chain.
- **COMPUTE.md:** the new rules, the gate, the waits, the two jobs' rows, and the allocation's end ("Until when").
- **Ledger and waits:** 0.096 and 7.842 GPU-hours on line M1 (total 18.37 of 800); waits 2.72 and 5.58 minutes
  (the 2-GPU median 21.5 over 6).
- Research v2's tests: 191 pass, 4 xfail; 0 broken links. Pushed; synced to Sol (`V2_COMMIT` e5b3926).

## 3. M1's next jobs in (09:08-09:09)

Each through `gate.py` on a fresh listing, then sbatch with the flags it printed (2 GPUs on one node × 4 h, 16 CPUs,
138 GB, `out/m1conf`):

| Job | Name | What | Dependency | Gate saw |
|---|---|---|---|---|
| 4061610 | `v2-gen-m1conf-olmo` | Olmo job 2: the 964 runs left; drain 30 | singleton | 0 live |
| 4061611 | `v2-gen-m1conf-qwen3-8b` | Qwen3 8B job 1: 4,240 runs; drain 10 | singleton | 1 live, 8 GPU-hours |
| 4061612 | `v2-gen-m1conf-olmo` | Olmo's next, if job 2 doesn't finish | afterany:4061610,singleton | 2 live, 16 |
| 4061613 | `v2-gen-m1conf-qwen3-8b` | Qwen3 8B's next (planned at about 9 GPU-hours, so likely needed) | afterany:4061611,singleton | 3 live, 24 |

- Before 4061612, the gate was run once without `--after`: it refused, naming 4061610 and the flags.
- squeue shows the comments (`line=M1`) and the chains (`afterany:4061610(unfulfilled),singleton`).
- **Waits:** at 09:09, 4061610 and 4061611 were pending (Priority) with `squeue --start` 12:17 and 12:55, over 3
  hours on a Monday morning, against the night's 2.7 and 5.6 minutes.
- **With the 4 jobs counted at their limits:** 50.37 of 800; M1 43.22 of its 150.

## 4. PLAN, STATE and the calendar (09:09-09:11)

- **The calendar** (`compute_plan.py --start 2026-12-14`, the same cuts): the 2-GPU median of 21.5 gives 3.47 GPUs at
  work at Olmo's shape (3.28 at 36.1). Phase 5 would end about Dec 25 (04:39, from 15:41), Dec 30 if slow; the
  projection stays 689.9. The 4 × 2 h break-even 4-GPU wait is now about 135 minutes for Qwen3 8B and 126 for Olmo.
- **PLAN §3:** the waits table, the measured end-of-job loss, the shapes at 21.5, the chain (so hours with no
  session no longer leave the GPUs idle), the dry runs passed, and the allocation (Ritik asking; assumed through
  Dec 31; outputs saved run by run and copied to the Mac). §4's "what isn't counted" names the measured loss.
- **STATE:** Running (the 4 jobs, both reads, the copies), GPU-hours, Phase 2's next steps; questions 7 (Ritik is
  asking; planned through Dec 31), 8 (answered: yes) and 9 (reconnected).

## 5. E1 on Voyager (09:11)

Thinking 1,089 and Instruct 1,669 of 3,000 saved, 0 errors, each run once. Since 02:32: about 1.4 Thinking and 2.5
Instruct runs a minute. Instruct would end about 18:00 today, and Thinking, with the four slots then, on the morning
of Dec 15.

## 6. Slips

- **A commit time typed before the clock was read again:** e5b3926's message says 09:09; `date` read 09:08 in the
  same command, and the commit was made at 09:08:20. It was pushed, so it stays; the time is a minute off.
- **PLAN's shapes table and calendar note** first said 09:12, typed before `date` (09:10); corrected before any
  commit.
- From here, `date` runs in its own call before any time is written.

## 7. Next

- When each M1 job starts: its wait in `waits.tsv`. When each ends: its summary and a check of its runs (numbers
  only), the ledger, waits and COMPUTE rows, its outputs copied to the Mac, and the next job chained if its task
  isn't done.
- B3's Qwen3 8B data after the confidence runs (pass 1 from samples ending on the key; pass 2 a new gen task), then
  its training.
- E1's reading once both settings have their 3,000 runs.

## 8. Olmo's M1 job 2 started (10:33-10:36; the watcher)

- **4061610 RUNNING from 10:33:12 on sg006:** a wait of 84.4 minutes from 09:08:48, ahead of its 12:17 estimate.
  Both engines were generating by 10:35 (its Slurm log). Its 4 h limit ends it by 14:33. 4061611 was still pending
  (Priority), `squeue --start` 12:33; 4061612 and 4061613 wait on their dependencies.
- **The wait recorded** in `waits.tsv`. The 2-GPU median is now 35.3 minutes over 7 jobs (2.7 to 84.4), up from 21.5.
  `compute_plan.py` with the same arguments as at 09:12: Olmo's 2 × 4 h has 3.30 GPUs at work (Qwen3 8B 3.41), and
  the break-even for 4 × 2 h is about 149 minutes (139 for Olmo). Phase 5's expected end moves 10 hours, from Dec 25
  04:39 to Dec 25 15:02; the slow case stays Dec 30. The projection stays 689.9. PLAN §3, COMPUTE's waits and STATE's
  Running updated. No job shape changes.
- **E1 at 10:35:** Thinking 1,283 and Instruct 1,862 of 3,000, 0 errors, each run once; both processes running.
  About 2.3 runs a minute each since 09:11: Instruct would end about 19:00 today, Thinking tonight or early Dec 15.
- **A slip:** STATE's "Last updated" was typed as 10:41 before `date` read 10:35, in the same command; corrected to
  10:35 before any commit.
- **Next:** the watcher (every 5 minutes) for 4061611's start and 4061610's end; then the steps of §7.

## 9. Qwen3 8B's M1 job 1 started (11:31-11:36; the watcher)

- **4061611 RUNNING from 11:31:22 on sg022:** a wait of 142.5 minutes from 09:08:53, ahead of its 12:55 estimate.
  Both engines were generating by 11:33 (its Slurm log, no errors); its 4 h limit ends it by 15:31. At 11:35 both
  running jobs' shard files were growing (Olmo's 1.7 and 1.6 MB, Qwen3 8B's 0.29 MB each). 4061612 and 4061613 wait
  on their dependencies.
- **The wait recorded** in `waits.tsv`. The 2-GPU median is now 36.1 minutes over 8 jobs (2.7 to 142.5): 3.28 GPUs at
  work for Olmo's 2 × 4 h (Qwen3 8B 3.40); the break-even for 4 × 2 h about 150 minutes (140 for Olmo). Phase 5's
  expected end Dec 25, 15:41 (40 minutes later than at 10:33); the slow case Dec 30; the projection 689.9. PLAN §3,
  COMPUTE's waits and STATE's Running updated; no job shape changes.
- **Next:** the watcher for 4061610's end (by 14:33) and 4061611's (by 15:31); then the steps of §7.

## 10. Olmo's confidence runs complete (13:02-13:09; the watcher)

- **4061610 COMPLETED** at 13:02:39 on sg006 (2:29:27, 4.98 GPU-hours): both shards `done` (442 and 522 saved), 0
  lost in flight, 0 unknown, 0 not admitted; the engines ready 91 s after start; about 521 tokens/s an engine. Shard
  0 ended 20.7 minutes before shard 1, its GPU idle until the job ended (about 0.35 GPU-hours).
- **The check of the runs** (numbers only, piped to Sol's python, nothing written on Sol), over 4033879 and
  4061610: 2,650 of 2,650 saved, each once, every task saved; 530 questions × seeds 3–7; prompt tokens equal to the
  Mac's and sha256 matching for all; none over 32,768; temperature 0.6, top_p 0.95, top_k 0; 2,611 "stop" and 39 at
  the token cap; completion tokens 459–32,585 (mean 8,735, median 7,773); no empty text.
- **Cost:** 12.82 GPU-hours for Olmo's two jobs, against about 20 of PLAN §4's 29.4 for both models' confidence
  runs: shorter runs (8,735 tokens against 12,675 planned) at a faster rate (about 520 tokens/s against 400).
- **4061612 cancelled** while pending at 13:07, by its id (its dependency met, `squeue --start` 14:53): nothing was
  left, so it would have ended without an engine; the cancel frees a slot of the 4.
- **Records:** `ledger.tsv` (20 rows: 23.35 GPU-hours, M1 16.20; 39.35 and 32.20 with Qwen3 8B's two jobs at their
  limits), COMPUTE's rows and totals, STATE's Running. Outputs copied to the Mac (4 files, sha256 matching Sol's).
- **Next:** Qwen3 8B's 4061611 ends by 15:31, and 4061613 carries on what it leaves; then B3's Qwen3 8B data.
  Olmo's next GPU work is in Phase 3, after the code for its tasks.

## 11. Qwen3 8B's confidence runs complete; M1's confidence runs done (13:41-13:49; the watcher)

- **4061611 COMPLETED** at 13:41:09 on sg022 (2:09:47, 4.33 GPU-hours): both shards `done` (2,165 and 2,075), 0 lost
  in flight, 0 unknown, 0 not admitted; the engines ready 74.5 s after start; 1,395 and 1,205 tokens/s an engine
  (the bench: 965); shard 0 ended 11.3 minutes before shard 1.
- **4061613**, chained after it, started 8 s later on the same node, unpacked the pack, found every run saved and
  ended in 16 s without an engine (`nothing_to_do`; 0.009 GPU-hours): e5b3926's early exit, seen on Sol.
- **The check of the runs** (numbers only, piped to Sol's python): 4,240 of 4,240 saved, each once, every task
  saved; 530 questions × seeds 0–7; prompt tokens equal to the Mac's and sha256 matching for all; none over 32,768;
  temperature 0.6, top_p 0.95, top_k 20; 4,231 "stop" and 9 at the token cap; completion tokens 291–32,603 (mean
  4,497, median 4,041); no empty text.
- **M1's confidence runs are done for both models:** 20.53 GPU-hours with the dry runs (Olmo 12.82, Qwen3 8B 4.34,
  the dry runs 3.37), against PLAN §4's 29; a note in PLAN §4. No v2 job is live.
- **Waits:** 4061613's row counts its wait from its dependency met (0.1 minutes), the gap between a model's jobs that
  the shape's wait stands for; 4061612 has no row (cancelled for having nothing left, not for its wait). The 2-GPU
  median is 35.3 over 9; Phase 5's expected end Dec 25, 15:02.
- **Records:** `ledger.tsv` 22 rows, 27.69 GPU-hours (M1 20.53); COMPUTE's rows, totals and waits; PLAN §3 and §4;
  STATE. Outputs copied to the Mac (6 files, sha256 matching; the Mac holds all 14 of Sol's `out/m1conf`).
- **A test was failing from 09:06 to 13:45, unnoticed:** `test_waits_file_gives_the_medians_seen` pinned the live
  `waits.tsv`'s 2-GPU count (4) and median (36.14), so the 09:06 rows broke it. The 191 passes reported at 09:06 ran
  before those rows went in; e5b3926, cf65e0f, 29aff03 and 0d13fa9 were pushed with it failing. Now it checks
  `waits()` against the file and the rows already written; all research v2 tests pass (191, 4 xfailed).
- **Next:** B3's Qwen3 8B training data (STATE's Phase 2 list), then the Phase 3 code.

## 12. B3 for Qwen3 8B: the port, the builder, pass 2 submitted (13:50-14:11)

- **Mapping v1's A40** (`finetune/make_bct.py`) to Qwen3 8B: a reader agent listed what is Olmo- or Voyager-specific
  (the render, the token counts, the continuation client, the no-hint tenth, `train.py`'s text) and what carries over
  (the records, the openers, the stance, the loop). M1's builder (`m1_build.pass1_order`) gives the sample order.
- **The port fixed in the design at 13:56, before any B3 data was built** (`designs/B_baselines.md`, "The port"):
  questions by v1's 3-of-3 rule on seeds 0-2; v1's records unchanged; pass 1 from seeds 3-7 with no generation;
  pass 2 a gen task (seeds 0-3 at once, the first passing kept, v1's judge2; no stop string, so `gen.py` is
  unchanged); the no-hint tenth from seeds 0-2; the training on its own line, B3.
- **Code:** `research_v2/b3_build.py` (13 tests on synthetic data; 2b45cbe); `research_v2/train_lora.py` and
  `sol/train.sbatch` (4 tests, one training a tiny Qwen3 for 2 epochs on CPU and exporting the adapter; dfc1c0b).
  All research v2 tests pass (208, 4 xfailed).
- **A slip, fixed before commit:** the B3 test's made-up ids had MMLU-Pro's form (`mmlupro-1`), and `draw.py`'s scan
  for v1's ids read them, so the items test failed; they are now `qx-<n>`.
- **The plan's counts:** 348 of 530 questions sure; 316 after set A's 32 (284 train, 32 validation); 1,425
  records; 9 records (2 questions) without a pass 1 sample; 49 records share a reasoning. Pass 2: 5,664 tasks, none
  over the cap. The rendered prompt was checked by its template part only: the tools declared, the inserted call and
  its reply, the assistant turn open; the no-hint render equals the confidence runs' prompt (sha256).
- **Submitted through `gate.py`:** the dry run 4106070 (first 3 questions, 52 tasks; 1 GPU, 0:30; 14:05) and the
  full pass 2, 4106838 (1 GPU, 3:00), chained after it to save a queue wait; to be cancelled if the dry run fails.
- **Next:** read the dry run (numbers only); then pass 2's read, the assembly, the training set to Sol, a short
  training job, then the training.

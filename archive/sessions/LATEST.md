# Session log: research v2, Ritik's budget rule (four cuts, about 690 GPU-hours), queue waits in the job shape, the calendar, then Phase 2 (2026-12-13 23:12 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-13](2026-12-13/DAILY_2026-12-13.md).
- **Previous log:** [2044](2026-12-13/2026-12-13_2044_A_research-v2-caches-resume-startup.md).

## 0. Input: Ritik's budget rule (23:12)

The projection is approved if all of these hold. If any fails, apply the cut order (M2 first, keep M1, M3 and M4
whole) until they do, then go:
- the projected total, using the measured rates for both models, is at most 700 GPU-hours (leaving room for reruns
  and failures);
- the job shape accounts for queue wait as well as startup: record the waits seen so far for 1-GPU and 4-GPU jobs, and
  use their medians;
- the per-method cap of 150 GPU-hours before each validation verdict still holds;
- the calendar estimate is written in PLAN, with the date Phase 5 would end.

Report the final projection, what (if anything) was cut, and the expected end date, then start Phase 2. Continue from
STATE.md.

## 1. The projection and the cuts (23:12-23:25)

- **`research_v2/compute_plan.py`:**
  - `CUTS` and `ORDER`, Ritik's order: M2, then PLAN §4's list without M3c's test;
  - `projection`: the lines with the cuts, Phase 0 at what it used, and the jobs' start and end (`job_overhead`: each
    model's vLLM generation at its shape, `SHAPES`, with the measured start, 134.5 s, and half the estimated end
    loss for the drain);
  - `before_verdict`: each method's GPU-hours before its validation verdict;
  - the CLI's `--cut` and `--phase0-used`.
- **The inputs:**
  - the bench's rates (Olmo 461.2, Qwen3 8B 965.3 tokens/s at 64 in flight);
  - each model's pooled tokens a run (12,675 and 7,541);
  - Phase 0 at about 7.7 (the ledger's 7.16 and the pending 4-GPU job).

| Step | Projection | Saves |
|---|---|---|
| No cut | 895.2 | |
| 1. M2 isn't run | 758.6 | 136.6 |
| 2. E2's reading (a) on Qwen3 8B only | 713.3 | 45.4 |
| 3. B6 on the test at r ∈ {0.1, 0.5, 0.9} only | 706.7 | 6.6 |
| 4. B4's test on Qwen3 8B isn't run | **689.9** | 16.8 |

- **Every cut was needed:** each step short of the fourth is over 700 (a test).
- **Cut 2 on Olmo instead** would leave 711.9: about 22 more.
- **M3c's test** (PLAN's cut 2) is skipped, since Ritik's order keeps M3 whole. It alone would save about 45.
- **Each method before its verdict** (F §9's cap is 150):

  | M1 | M3a | M3b | M3c | M4 |
  |---|---|---|---|---|
  | 64.0 | 12.5 | 27.1 | 67.4 | 6.3 |

- **The amendments, dated before any run:**
  - [F's amendment 2](../../docs/research_v2/prereg/F_fix-study.md): M2 not run; B6's test at three r, its EA
    reported at those three only (B6 isn't in H1's rule); B4's test on Olmo only; H3's average at r = 0.5 keeps B6, and
    on Qwen3 8B has no B4.
  - [E2's amendment 4](../../docs/research_v2/prereg/E2_free-form-corrupted-returns.md): reading (a) on Qwen3 8B
    only, for B1, B3 and the best method. "The best method" is the F method with the highest EA averaged over r on
    F's test on Qwen3 8B. Reading (b) is unchanged.

## 2. Queue waits (23:15-23:24)

- **From `sacct`,** submit to start, every v2 job: `research_v2/sol/waits.tsv`, read by `compute_plan.waits` and
  `median_wait`. A pending job's wait so far is a lower bound.
  - **1-GPU:** 10 jobs, median 0.25 minutes (0 to 8.1).
  - **4-GPU:** 1 job, 3994383, still pending, at least 70.4 minutes at 23:22. `squeue --start` moved from 23:40 to
    00:14, then to 00:35.
  - **2-GPU:** none yet.
  - 3994020 (cancelled at 2.5 minutes) isn't counted.
- **Why 4-GPU jobs wait:** an A100 node has 4 GPUs, 48 CPUs and 515 GB (`scontrol show node`, read-only). So a 4-GPU
  job needs a whole free node.
- **3994383's reason** alternates between Resources and `QOSMaxCpuPerJobLimit`, though it asks for 16 CPUs under the
  QoS's 32. No `MaxMemPerCPU` is set (`scontrol show config`, the partition). The 1-GPU jobs at 74 GB got their 8
  CPUs, not more. Not explained.
- **`shape`'s `effective_gpus`:** the GPUs at once × (1 − the share lost) × the job's length / (its length + the wait).

  | Shape, at the median wait of | Olmo | Qwen3 8B |
  |---|---|---|
  | 4 × 2 h, the 4-GPU median | 4.49 | 4.82 |
  | 2 × 4 h, the 1-GPU median | 3.78 | 3.91 |
  | 2 × 4 h, the 4-GPU median | 2.92 | 3.02 |
  | 1 × 8 h, the 1-GPU median | 1.94 | 1.98 |

- **Olmo stays 2 × 4 h:** 4 × 2 h loses 11%, about 17 GPU-hours more, which takes the projection to 706.9.
- **Qwen3 8B: 4 × 2 h while the 4-GPU median wait stays under about 115 minutes;** otherwise 2 × 4 h (688.1). At
  3994383's estimated start, the wait would be about 143 minutes.

## 3. The calendar (23:20-23:27)

- **`compute_plan`:**
  - `phase_hours`: each phase's GPU-hours after the cuts, with the jobs' start and end;
  - `calendar`: the phases in turn, each its days of code, dry runs and verdicts plus its GPU-hours at the GPUs at
    work;
  - the CLI's `--start`.
- **The inputs:**
  - each phase's GPU-hours: Phase 2 36, Phase 3 133 (E1's Sol part in it), Phase 4 130, Phase 5 383 (E2 in it);
  - the days of code that the jobs don't overlap: 0.5, 1, 1, 0.5.

| Phase | Expected (3.8 GPUs at work) | Slow (2.9; code twice as long) |
|---|---|---|
| 2 | Dec 14 | Dec 14 – Dec 15 |
| 3 | Dec 14 – Dec 17 | Dec 15 – Dec 19 |
| 4 | Dec 17 – Dec 19 | Dec 19 – Dec 23 |
| 5 | Dec 19 – Dec 24 | Dec 23 – Dec 29 |

- **Phase 5 would end about Dec 24 (by Dec 29 if slow; about Dec 31 if reruns use the whole margin).**
- **The allocation's end date:**
  - Sol doesn't show it: `sacctmgr show account` is refused, and `myaccounts` lists no dates.
  - The spring 2026 CSE 579 class account is still among Ritik's associations, a sign that class accounts outlast
    their semester.
  - It's a question for Ritik (STATE's question 7).

## 4. Tests and records

- **Tests:** `tests/test_research_v2_compute_plan.py`, 9 more, covering:
  - the rule's four cuts, each needed;
  - the job overhead;
  - 150 a method;
  - a wait's effect;
  - the median of a pending wait;
  - the waits file;
  - the calendar;
  - phase hours summing to the projection;
  - the CLI.

  39 pass, 4 strict xfail. Research v2's tests: 168 pass, 4 xfail.
- **PLAN:**
  - §3: the targets, the queue waits, the shapes with them, the calendar, the allocation;
  - §4: an "after the cuts" column, Ritik's rule and its result.
- **COMPUTE:** its header (7.16 used, written at 02:10 as 0), the projection, the queue waits, and 3994383's row.
- **STATE:** the phase, the running jobs, E1's counts, the next steps, question 7.
- **E1 at 23:29:**
  - Thinking 287, Instruct 392; 0 errors, each run saved once;
  - about 1.2 and 1.75 runs a minute.

## 5. The idle hours, and Phase 2 begun (23:30-23:41)

- **The calendar's assumption, corrected:**
  - `gate.py` counts running and pending jobs against Ritik's cap of 2, so nothing can wait in the queue. The GPUs
    stay busy only while a session submits the next job when one ends.
  - At 16 hours of sessions a day, Phase 5 would end about Dec 28 (Dec 31 at the slow case's waits).
  - PLAN §3 says so; STATE's question 8 asks Ritik whether jobs may wait in the queue beyond the 2 running.
- **The runner** (`research_v2/gen.py`, `sol/gen.sbatch`; commit 07bd2c1, synced to Sol, `V2_COMMIT`):
  - it serves one model for several tasks, adding runs one at a time up to 64 in flight, with prefix caching off and
    the bench's engine settings;
  - the drain: no new run from `--drain-min` before the job's end (squeue's), and a stop 60 s before it;
  - each finished run is its own gzip member in the process's own file; shards by run id; resume from every saved file;
  - a job's summary counts the runs lost in flight and their tokens: the end-of-job loss, measured;
  - one job a task at a time (singleton);
  - 11 tests with a fake engine and clock; research v2's 179 pass, 4 xfail.
  - Its commit message says 23:41, but it was made at 23:39 (composed before `date` was read).
- **M1's confidence tasks** (gitignored, `results/research_v2/gen/tasks/`; copied to `cse598-v2/in/m1conf/`, sha256
  matching):
  - Olmo: 2,650 runs (530 questions × seeds 3-7);
  - Qwen3 8B: 4,240 (seeds 0-7);
  - dry sets of 5 questions (25 and 40 runs).
  - **All 530 Olmo prompts match v1's Step 6 prompts by sha256 and by token count.**
- **3994383, cancelled** at 23:39:44, still pending (87.8 minutes; reason by then: nodes down, drained or reserved).
  Its wait is in `waits.tsv` as a lower bound; the 4-GPU median is now at least 87.8. Qwen3 8B's Phase 2 jobs run at
  2 × 4 h.
- **The dry runs,** through `gate.py`, line M1, 2 GPUs × 0:45, drain 10 minutes:
  - 4009175 `v2-gen-m1dry-olmo`, submitted 23:40:11;
  - 4009187 `v2-gen-m1dry-qwen3-8b`, submitted 23:40:16.
  - They also measure the first 2-GPU waits.
- **B3's Qwen3 8B data** comes after the confidence runs: its pass 1 uses their samples that end on the key.

## 6. The dry runs failed; the runner fixed; the dry runs again (Dec 14, 01:21-01:32)

- **The first dry runs ran to their 45-minute limit and saved nothing** (sacct TIMEOUT; no run file, no summary):
  - 4009175 (Olmo): wait 7.7 minutes, start 23:47:51, engine ready 23:50:29, ended 00:33:02;
  - 4009187 (Qwen3 8B): wait 55.1 minutes (it started 2.4 minutes after 4009175 ended, on the same nodes), engine
    ready 00:38:17, ended 01:20:33;
  - 3.01 GPU-hours on line M1 between them. The ledger is now 10.17 of 800.
- **Why** (read in vLLM 0.31's own source on Sol, `v1/engine/llm_engine.py`, `input_processor.py`,
  `output_processor.py`, `core_client.py`):
  - `LLMEngine.add_request` returns an internal id, the id passed plus 8 random characters
    (`assign_request_id`, "to ensure uniqueness"). Each `RequestOutput` carries the id passed in.
  - `gen.py` keyed its live runs by the returned id. So every output was unknown and no run was saved.
  - Once the engine had finished every run, `step()` → `get_output()` waited on an empty queue for ever. So the
    runner never came back to its deadline check, and wrote no summary.
  - The tests' fake engine returned the id it was given, so they didn't catch it.
  - A separate problem: with `-G a100:2` and no `-N 1`, each job got one GPU on each of two nodes (sg005, sg016),
    with `-c` and `--mem` counted per node. The script saw one GPU and ran one engine.
- **The fix** (commit 426151d; pushed; synced to Sol, `V2_COMMIT`):
  - runs are keyed by the id passed in;
  - an output the loop didn't add stops the job at once (`stopped_by` "unknown_output");
  - the loop never calls `step()` while the engine has nothing unfinished (`stopped_by` "engine_empty"), as vLLM's
    own `LLM.generate` does;
  - `gen.sbatch` and `startup.sbatch` ask for one node (`#SBATCH -N 1`).
  - The fake engine now returns an internal id and raises where vLLM would block. With it, 11 of the 14 runner tests
    failed before the fix; all pass after. Research v2's tests: 182 pass, 4 xfail.
- **The dry runs again,** through `gate.py` (ok; live jobs 0, then 1), 2 GPUs on one node × 0:45, drain 10 minutes:
  4027367 `v2-gen-m1dry-olmo` (submitted 01:27:00) and 4027395 `v2-gen-m1dry-qwen3-8b` (01:27:06). Both were pending
  at 01:27. A watcher reports when they end.
- **The waits and the calendar:**
  - the first 2-GPU waits are 7.7 and 55.1 minutes, a median of 31.4 (`waits.tsv`). They were for any two GPUs, so a
    one-node job may wait longer;
  - `compute_plan._calendars` now waits each job its own size's median (2-GPU), not the 1-GPU one; test added;
  - Phase 5 would end about Dec 25 (Dec 30 if slow, Dec 31 with reruns); at 16 hours of sessions a day, about Dec 29
    (Jan 1 at the slow waits). Each is a day later than on Dec 13.
  - Against 2 × 4 h at the 2-GPU median, 4 × 2 h breaks even at a 4-GPU wait of about 145 minutes for Qwen3 8B and
    136 for Olmo. The one 4-GPU wait, at least 87.8, is a lower bound, so Qwen3 8B stays at 2 × 4 h.
- **The projection** with the 3.0 spent: about 693, 7 under 700 and 107 under 800. M1 before its verdict, about 67.
- **E1 at 01:30:** Thinking 461 and Instruct 593 saved, 0 errors. Instruct would end about Dec 15 02:00, and
  Thinking on the morning of Dec 15.
- **Slips:** two times were written before `date` was read and then corrected: COMPUTE's header (01:31 → 01:30) and
  PLAN's shapes table (01:30 → 01:29). An `ssh sol` (the alias doesn't resolve here) failed with "Host key
  verification failed"; the session's form, `ssh -o BatchMode=yes login.sol.rc.asu.edu`, worked. Nothing was changed
  in `known_hosts`.

## 7. The second dry runs: Olmo passed; Qwen3 8B's unpack race fixed; Olmo's full run submitted (Dec 14, 02:10-02:18)

- **4027367 (Olmo) passed** (sg009, one node, 2 engines; wait 35.3 minutes; 7:50, 0.261 GPU-hours). Read on Sol by a
  stdlib script over stdin, numbers only:
  - 25 of 25 runs saved, each once, 5 a question, seeds 3-7;
  - vLLM's prompt token count equals the Mac's for every run (difference 0); every `prompt_sha256` matches the task
    file; none over 32,768;
  - temperature 0.6, top_p 0.95, top_k off (the snapshot's default);
  - all 25 finished "stop", none empty; completion tokens 4,217-18,326 (mean 6,973, median 6,205), against the
    plan's 12,675 for Olmo: 5 questions only, so the plan isn't changed;
  - 0 unknown outputs, 0 lost in flight; both engines stopped "done".
- **4027395 (Qwen3 8B) failed** after 11 s on sg041 (wait 37.0 minutes; 0.006 GPU-hours), at the unpack. Three of
  the 27 parallel tars: "Cannot mkdir: No such file or directory", on children of `site-packages`.
- **Why** (the systematic-debugging steps: the log, the pack's structure, then a test):
  - `pack_env.sh`'s parts are disjoint, but they share parents that no part holds (`olmo-vllm/lib/python3.11/site-packages`
    and the folders above it). Every tar makes them when it starts.
  - GNU tar 1.30 (Sol: Rocky 8.10) can give up when another tar makes a missing parent first.
  - A test on Sol, in `cse598-v2/tmp-tarrace` (removed after): 16 one-file parts under a shared parent no part holds,
    extracted 16 at once, 40 times: 37 of 40 failed without the parent made first, 0 of 40 with it. On a node's
    `/dev/shm` the race is rarer, which is why the earlier jobs unpacked.
- **The fix** (44cea84; pushed; synced, `V2_COMMIT`): `jobenv.sh`'s `v2_unpack` makes the shared parents, then
  extracts 8 parts at once, each under `pipefail`. The new behavioral test found that a part `lz4` can't read had
  passed, since tar exits 0 on an empty stream. `gen.sbatch` and `startup.sbatch` use it. Two tests; research v2's
  185 pass, 4 xfail.
- **Submitted through `gate.py`** (ok each time):
  - 4033876 `v2-gen-m1dry-qwen3-8b`, Qwen3 8B's dry run, third try, 02:16:19;
  - 4033879 `v2-gen-m1conf-olmo`, M1's confidence runs for Olmo, job 1: 2,650 runs, 2 GPUs on one node × 4 h,
    drain 30 minutes, out `out/m1conf`, 02:16:20.
  - A watcher reports when either ends.
- **Waits:** the 2-GPU median is 36.1 minutes over 4 jobs. The calendar barely moves: Phase 5 about Dec 25 (Dec 30
  slow, Dec 31 with reruns), about Dec 30 at 16 hours of sessions a day. The 4 × 2 h break-even is about 150 minutes
  for Qwen3 8B and 140 for Olmo.
- **GPU-hours:** 10.43 of 800 (line M1 3.27, of which 3.02 saved nothing).
- **Slips:** COMPUTE's header time was typed before `date` was read again (02:18 → 02:17), and the slow case's
  16-hour end was first worked at the wrong shape (4 × 2 h); both were corrected before anything was committed.

## 8. Sol unreachable (Dec 14, 02:23-02:33)

- The watcher saw 4033876 (Qwen3 8B's dry run, third try) **running on sg002 from 02:19** (wait 2.7 minutes) and
  4033879 (Olmo's first full M1 job) pending, last at 02:21.
- At 02:23 the shared connection closed ("mux_client_request_session: read from master failed: Broken pipe"). From
  then `login.sol.rc.asu.edu` doesn't resolve on the Mac ("nodename nor servname provided"). `asu.edu` and
  `github.com` resolve, and E1 keeps saving (Thinking 523, Instruct 670 at 02:32, 0 errors; last saves 02:31-02:32),
  so the Mac's internet is up and only Sol's login host is out of reach. The watcher gave up after 10 tries (02:32).
- **Stopped, per the brief:** Sol work waits until Ritik reconnects; nothing was tried beyond one `ssh -o BatchMode=yes`
  check. STATE's question 9 asks for the reconnection. The jobs on Sol run regardless: the dry run ends by its
  45-minute limit (03:04 at the latest); Olmo's job runs 4 hours from its start (`squeue --start` said 03:17).

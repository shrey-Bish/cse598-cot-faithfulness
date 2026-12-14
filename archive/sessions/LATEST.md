# Session log: research v2, Ritik's answers, v1's feeder stopped, the first Sol jobs, E1's Voyager dry run (2026-12-13 17:42 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-13](2026-12-13/DAILY_2026-12-13.md).
- **Previous log:** [1732](2026-12-13/2026-12-13_1732_A_research-v2-sol-readonly.md).

## 0. Input: Ritik's answers (17:42)

1. **Accounts:** the four course accounts, "rest all granted"; never `grp_hdavulcu`. The grantor and end date weren't
   stated, and COMPUTE.md says so.
2. **The Sol rule for research v2:** yes.
   - Write only in `/scratch/ragarw68/cse598-v2`.
   - Submit and cancel only jobs named `v2-...`, always through `gate.py`.
   - v1's folders stay read-only.
   - Kill processes by PID only, never with `pkill -f`.
3. **v1's feeder:** stop it.
   - Touch `feeder.stop`.
   - Remove its scrontab entry, and only that one, showing the scrontab before and after.
   - Log it as the end of v1's feeder.
4. **E1's Voyager dry run:** go. 5 items a cell, then stop and report. The Mac is kept awake.
5. **Scheduling:**
   - prefer short, checkpointed 4-GPU jobs if the bench confirms them;
   - PLAN's schedule comes from the bench;
   - `gate.py`'s cap is 2.

## 1. The end of v1's feeder (17:43)

- **The scrontab before:** one entry.
  - `#SCRON -A class_cse59888883fall2026 -p public -q class -t 0:10:00 -c 1 --mem=2G -J trackA-feeder`
  - `#SCRON -o /scratch/ragarw68/trackA/slurm/feeder-%j.out`
  - `*/5 * * * * cd /scratch/ragarw68/cse598-cot-faithfulness && /scratch/ragarw68/envs/olmo/bin/python cot-disclosure/tools/sol_feeder.py --once`
- **17:43:10:** `touch /scratch/ragarw68/trackA/feeder.stop`.
- **Then `scrontab -r`** (exit 0). The entry was the crontab's only one, so exactly that entry went.
- **The scrontab after:** "no crontab for ragarw68".
- **Job 460080:** `CANCELLED` at 17:43:11 (sacct). Its last tick, at 17:40:53, read "0 submitted", as every tick did.
- **v1's feeder has ended:** it ran under scrontab from Nov 4 to Dec 13.

## 2. The rules into the code and records

- **`accounts.conf`:** the four course accounts, with the QoS `class`'s limits.
- **`gate.py`:**
  - the cap is 2 jobs;
  - names must start `v2-`;
  - the live jobs' running GPU-minutes count against the 960;
  - 5 tests.
- **COMPUTE.md:** the grant, the job rules and the feeder's end.
- **Memory:** the Sol rule's research v2 exception, and "kill by PID only" (local to Ritik's Mac).
- **Commit:** `834fe56`.

## 3. Sol: the code folder and the smoke jobs

- **17:44:** `/scratch/ragarw68/cse598-v2/{slurm,out}` created; the 1,242 tracked files copied there (`git ls-files |
  rsync`); `V2_COMMIT` names the commit.
- **17:46:** smoke jobs 3973018 (Olmo) and 3973019 (Qwen3 8B) submitted after `gate.py`: 1 A100, 30 minutes,
  `class_cse59888883fall2026`.
- **Both failed after 23 minutes**, in vLLM's warm-up: "Could not find nvcc and default cuda_home='/usr/local/cuda'
  doesn't exist".
  - **The cause:** FlashInfer's top-k/top-p sampler is built with nvcc, which Sol's vLLM environment lacks. v1 found
    the same on Oct 29 (`finetune/gpu/README.md`).
  - **v1's fix:** `VLLM_USE_FLASHINFER_SAMPLER=0`, vLLM's own sampler. It is now in `bench.sbatch`, with a test.
- **A second difference from v1, found while reading its notes:** the bench set its own sampling, so top_p was 1.0.
  - It now starts from each snapshot's `generation_config`, as v1's server did: Olmo top_p 0.95; Qwen3 8B top_k 20 and
    top_p 0.95.
  - It also records those values. One test covers it, and it failed before the fix.
- **Startup is slow:**
  - the imports took about 12 minutes;
  - loading took about 3 (13.6 GB from BeeGFS);
  - compiling took about 6.

  So the smoke limit is now 0:45, the Olmo bench 4:00 and the Qwen3 8B bench 2:30.
- **18:12:** retries 3974369 and 3974370 (45 minutes). `squeue --start` gave 18:41 and 18:43.
- **The ledger:** the two failed jobs, 0.78 GPU-hours. Commit `80e6b86`.

## 4. E1's Voyager dry run (17:48–18:18)

- **`research_v2/e1_run.py`:** the two Voyager settings, through v1's client (its guards, cache and streaming), with v1's
  settings (temperature 0.6, 16,000 tokens).
  - In the tool role, a further call is answered with the same text, at most twice. The call's arguments go as JSON
    text.
  - 4 tests, with a fake chat.
- **The run:** the first 5 items of the `e1` split (all chemistry) × 25 cells × 2 settings = 250 runs. The Mac was kept
  awake (`caffeinate`).

| Setting | Runs | Errors | No answer | Extra tool rounds | Mean tokens | Max tokens | Mean seconds |
|---|---|---|---|---|---|---|---|
| Qwen3 30B Thinking | 125 | 0 | 0 | 0 | 6,071 | 15,663 | 89.8 |
| Qwen3 30B Instruct | 125 | 0 | 0 | 0 | 1,550 | 7,453 | 24.5 |

- **Everything ended with `stop`;** none hit the 16,000 cap.
- **Tracked:** these plumbing numbers, in [`results/e1_voyager_dryrun.json`](../../docs/research_v2/results/e1_voyager_dryrun.json).
  The per-cell rates are 5 items of one category; they aren't a result and aren't tracked.
- **The full run's time:** 3,000 runs a setting at 8 in flight is about 9.4 hours for Thinking and 2.6 for Instruct.
- **As Ritik asked, E1 stops here until his go for the full run.**

## 5. The smoke jobs passed; the bench submitted

| Job | Model | Elapsed | Result |
|---|---|---|---|
| 3974369 | Olmo 3 7B Think | 0:19:00 | COMPLETED: `d97e442` served; vllm 0.31.0, torch 2.13.0+cu130, A100-SXM4-80GB; 256 tokens on each of 2 prompts |
| 3974370 | Qwen3 8B | 0:18:02 | COMPLETED: `b968826` served; the same stack |

- **Engine startup took about 7.5 minutes** (profiling, the KV cache, warm-up), after about 1.5–2 minutes of loading.
  A job's fixed cost is about 18 minutes, which matters for the short 4-GPU jobs Ritik prefers.
- **18:39, the bench, after `gate.py`:**
  - 3975561 `v2-bench-olmo`: 4:00, four settings;
  - 3975562 `v2-bench-qwen3-8b`: 2:30, three settings;
  - both from the code at `80e6b86`.
- **GPU-hours so far:** 1.40 of 800 (Phase 0: two failed smoke jobs, 0.78; two passed, 0.62).

## 6. Waiting for Ritik

1. **E1's full Voyager run:** his go. About 9.4 h for Thinking and 2.6 h for Instruct; the Mac must stay awake.
2. **The grant's record:** the grantor and the end date for the four course accounts, for COMPUTE.md.

## 7. Next

- **When the bench ends:**
  - its tokens/s replace PLAN §4's planning rate;
  - the schedule is chosen (short 4-GPU jobs if they pay, after the 18-minute startup);
  - a projected total over 800 is a stop condition.
- **Then Phase 2:**
  - M1's confidence runs;
  - B3's Qwen3 8B data;
  - the trl environment, before M2 and DPO.

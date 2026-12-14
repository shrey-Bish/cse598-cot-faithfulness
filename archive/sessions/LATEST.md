# Session log: research v2, the account record corrected, E1's full Voyager run, the startup measurements (2026-12-13 18:58 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-13](2026-12-13/DAILY_2026-12-13.md).
- **Previous log:** [1742](2026-12-13/2026-12-13_1742_A_research-v2-sol-first-jobs.md).

## 0. Input: Ritik's instructions (18:58)

1. **E1's full Voyager run:** go. Both settings at once if Voyager's rate limits allow it, otherwise one after the
   other; caffeinate on. Read it once, by the pre-registered rules.
2. **Accounts, recorded only as they are:**
   - CSE 598's two accounts: any project from the course may use the course's Sol allocation, with no separate
     permission, and he isn't to be asked again;
   - CSE 572's and CSE 579's: not confirmed, so never submitted to;
   - `accounts.conf` and `gate.py` to match: submit only to accounts with a recorded basis.
3. **Before Phase 2, cut the job startup of about 18 minutes,** measuring each change on a smoke job:
   - (a) a packed copy of the environment, unpacked to node-local disk at job start;
   - (b) persistent `VLLM_CACHE_ROOT` and `TORCHINDUCTOR_CACHE_DIR` in `/scratch/ragarw68/cse598-v2/cache`;
   - (c) several tasks per job against one served model.

   Then pick the job shape (GPUs, length) from the bench and the new startup cost, and update PLAN's schedule.

## 1. The account record (18:58)

- **COMPUTE.md's accounts table** now gives the basis for each account as recorded:
  - CSE 598's two accounts: Ritik's statement of the course's terms; may submit;
  - CSE 572's and CSE 579's: not confirmed; may not submit;
  - `grp_hdavulcu`: never.
- **A correction paragraph** replaces the 17:42 entry ("rest all granted").
- **`accounts.conf`:** only `class_cse59888883fall2026` and `class_cse598fall2026`.
- **`gate.py`:** refuses CSE 572's and CSE 579's accounts (a test).
- **Sol's copy of `accounts.conf`:** updated.
- **Memory (local):** the Sol rule's accounts.
- **Commit:** `0e39f93`, pushed.

## 2. E1's full Voyager run (19:01)

- **Voyager's limit:** v1's rule is at most 4 Voyager requests in flight per machine, shared by every process
  (RUNBOOK, "Rules that apply to every step"; `progress/common.slot`, lock files in `cot-disclosure/logs/.slots/`).
  - **The dry run (17:48–18:18) had 8 in flight,** over that rule. Found at 19:00 and recorded in E1's amendment 3
    and in `e1_run.py`'s docstring.
  - **The fix:** every request now holds one of v1's four slots (`e1_run.slotted`), and `--settings` runs one setting
    per process. 2 tests.
- **Both settings run at once** (19:01), one process each, under `caffeinate -i`. The Mac was on AC power, and no
  other Voyager process was running.
  - **Processes:** Thinking PID 26135 and Instruct PID 26157. Logs: `cot-disclosure/logs/e1_full_<setting>.log`.
  - **Runs to make:** 2,875 each. The dry run's 125 per setting are the first 5 items' runs.
  - **The identity canary** passed for both models in the dry run (`results/voyager_canary.jsonl`); the client
    reruns it hourly.
  - **Expected:** about 23 h at 4 in flight (from the dry run's mean seconds per run).
  - **At 19:14:** 18 new Thinking runs and 22 new Instruct runs. Thinking's longer requests hold most of the slot
    time, which changes nothing in the total.
- **E1's reading, fixed before any rate is read:** E1's amendment 3 and `research_v2/e1_report.py`.
  - **Answered runs** as in v1.
  - **H1's two differences:** H1 holds when both hold.
  - **H3's system turn:** reported with no verdict.
  - **H4's labels:** "holds", "holds, larger" and "reversed".
  - **The two-factor tables.**
  - **One disclosure keyword pattern** for every role.
  - **v1's bootstrap draws:** tested equal to `boot_diff`.
  - **A setting is read only when its 3,000 runs are saved.**
  - 6 tests.
- **Commit:** `411d598`, pushed.
- **Stopped at 19:33 and restarted at 19:35 at v1's token budget (E1's amendment 4).**
  - **What was found (19:32):** the new runs were far longer than the dry run's chemistry items: Thinking about 10,900
    tokens on average, Instruct about 6,300. 8 of 31 new Thinking runs were cut at 16,000 with no answer.
  - **The runner had sent v1's pilot cap,** 16,000 tokens a reply (`experiments.py`).
    - v1's runs of these models in the studies E1 builds on used one budget of 32,768 tokens for the prompt and every
      reply: Track B (`configs/trackB.yaml`), B16 and B24.
    - Each reported a 16,000 cut beside its reading.
    - E1's §2 says "as in v1", and Sol's settings use 32,768 too.
  - **Stopped by PID** (26135, 26157, their caffeinates and resource trackers). No rate had been read.
  - **The runs at 16,000** (156 Thinking, 176 Instruct, the dry run's included) are moved to
    `results/research_v2/e1/voyager_cap16000/`: kept, gitignored, never read.
  - **The fix:**
    - each call may use 32,768 minus the prompt (counted by v1's `run_trackB.prompt_tokens`) and the run's earlier
      replies;
    - a run cut at its budget has no answer (v1's `no_answer_if_cut`);
    - the report reads the 16,000 cut beside, with no verdict;
    - 5 new or changed tests.
  - **Restarted at 19:35:** 3,000 runs a setting. Thinking is PID 58866, Instruct PID 58867. Both canaries passed
    (0 top-token mismatches).
  - **Time:** not known yet. At these lengths and 4 in flight it may take two days or more. v1's rule of 4 in flight
    is what binds.

## 3. The startup: what it is made of

From the jobs' own logs (sacct's start times; vLLM's lines, MST):

| Job | Start | vLLM's first line | Engine process | Weights loaded (weights alone) | Compile | Ready | Startup |
|---|---|---|---|---|---|---|---|
| smoke 3974369 (Olmo) | 18:19:41 | 18:28:20 | 18:28:24 | 18:30:27 (43 s) | 38 s | 18:38:14 | 18.5 min |
| smoke 3974370 (Qwen3 8B) | 18:20:39 | 18:28:20 | 18:28:25 | 18:30:50 (67 s) | 133 s | 18:38:13 | 17.6 min |
| bench 3975561 (Olmo) | 18:39:20 | 18:54:28 | 18:57:28 | 19:00:30 (44 s) | 51 s | 19:07:15 | 27.9 min |
| bench 3975562 (Qwen3 8B) | 18:39:30 | 18:54:28 | 18:57:28 | 19:00:39 (54 s) | 104 s | 19:07:15 | 27.8 min |

- **The two jobs of each pair reached the same line in the same second,** though they started apart and serve
  different models: 18:28:20 and 18:38:13–14 for the smokes, and 18:54:28, 18:57:28 and 19:07:15 for the benches.
  - That points to a wait both shared (the file system, or a lock), not to each job's own work.
  - The benches' start took 10 minutes longer than the smokes', with the same code.

- **Most of it is waiting, not computing.** The parts are the imports before vLLM's first line, the engine process's
  start, and gaps of minutes before torch.compile starts. Compiling takes under 2 minutes, and the weights about
  1 minute.
  - The likely cause is reading v1's environment, 87,333 files, from /scratch (BeeGFS). The measurements test it.
- **So (a), the packed environment, targets the largest part.** (b) targets the compile and Inductor's kernels.
  Inductor's cache sits in node-local /tmp by default, so it starts cold in every job. (c) pays the startup once per
  job.
- **vLLM's compile cache was in `~/.cache/vllm`** (its default), outside `cse598-v2`. The six v2 jobs wrote 12 new
  folders there, all created Dec 13. No earlier file was changed (checked by modification time, 19:14).
  - Recorded in COMPUTE.md.
  - From the startup jobs on, every cache goes in `cse598-v2/cache`.

## 4. The startup measurements: the kit

- **`research_v2/startup.py`:** one model served once, then N smoke tasks. Each phase is timed (environment,
  imports, prompts, serving, each task), and each task is checked to give the same tokens as the first.
  - Writes `out/phase0/startup_<label>_<model>.json`. Numbers only.
- **`research_v2/sol/startup.sbatch`:** each change has its own switch.
  - `--packed` (a): unpacks to /tmp when it has room, else /dev/shm. The job prints both disks: Slurm lists the GPU
    nodes' TmpDisk as 4,096 MB, and the environment is 8.4 GB.
  - `--cache` (b): the persistent caches.
  - `--tasks N` (c).
  - **Every write stays in `cse598-v2`** or the job's node-local folder: without `--cache`, the caches go in a
    folder of the job's own, removed at the end.
- **`research_v2/sol/pack_env.sh`:** packs v1's vLLM environment (8.4 GB, 87,333 files; read-only) into
  `cse598-v2/envpack/` with lz4.
  - It runs on the login node: it is file copying, not a job, and the two job slots are the benches'.
  - **The first version, one tar, ran from 19:11:43** (`nice -n 19 ionice -c3`). It read 76 MB in 3 minutes: BeeGFS
    reads small files one at a time, the same cost the jobs pay.
    - It was stopped by PID at 19:17 (660285, 660291, 661202, 661203), and its partial file removed.
    - Its "file changed as we read it" warning (a terminfo file; BeeGFS's attributes) would also have failed it under
      `pipefail`.
  - **The second version, from 19:18:35:** 27 disjoint parts (each top-level folder, lib, the standard library, and
    site-packages' 388 entries over 16 parts), up to 16 tars at once.
    - About 15 times faster: 26 parts in 12 minutes, and the last (the nvidia libraries, 2.5 GB) by 19:35.
    - **Done in 1,102 s:** 27 parts, 4.7 GB. The manifest has 87,333 files (the environment's own count), 1,154 links
      and 8.81 GB.
    - tar's status 1 ("a file changed") is allowed.
    - A manifest counts the files, links and bytes over every part.
    - The job unpacks the parts 8 at a time and refuses to start if the file count differs.
    - A test checks that the split covers a small tree exactly once, dotfiles included.
- **Tests:** 3.

## 5. The trl environment (Phase 0's last piece, 19:22)

- **What:** `/scratch/ragarw68/cse598-v2/envs/train`, a venv over v1's `olmo` environment (`--system-site-packages`
  `--without-pip`; v1's environment is only read).
- **trl 1.20.0** (the newest on PyPI), installed `--no-deps --no-cache-dir`, so nothing else changed and nothing was
  written outside `cse598-v2`.
- **trl's requirements are all met by v1's versions:**
  - torch 2.14.1+cu130, transformers 5.18.0 (trl excludes only 5.25.0), accelerate 1.15.0;
  - datasets 5.0.1, huggingface_hub 1.33.0, numpy 2.4.6, pandas 3.1.0, pyarrow 26.0.0.
- **The checks:**
  - torch and transformers load from v1's environment;
  - `GRPOTrainer`, `GRPOConfig`, `DPOTrainer` and `DPOConfig` import;
  - the check took over 6 minutes on the login node: the same BeeGFS reads.

## 6. PLAN's compute, rebuilt as a script (in progress)

- **The 951 GPU-hours had no recorded arithmetic.** A subagent rebuilt each line from the designs and pre-registrations
  as `research_v2/compute_plan.py`, with tests. Not committed yet.
- **At the planning rates it gives 966.**
  - B4's grid (+6) and M3c's grid (+17) come out above PLAN's numbers. M3a's test line comes out below (−8.5).
  - About 174 GPU-hours are "unexplained remainders" (mostly training), kept fixed.
- **When the benches end,** their rates go into the generation parts only.

## 7. Running at the end of this log

- **Benches** 3975561 (Olmo, 4:00) and 3975562 (Qwen3 8B, 2:30), from 18:39. No setting saved at 19:08.
- **E1 on Voyager:** both settings, from 19:35 (PIDs 58866, 58867).
- **The pack:** done (19:37).

## 8. Next

1. **When the benches end:**
   - read their tokens/s and sampling;
   - add the ledger rows.
2. **The startup measurements** (Qwen3 8B, 0:45 each, 3 tasks each), two at a time:
   - round 1: `base` (environment on /scratch, the persistent caches cold, so it fills them) and `packed`;
   - round 2: `cache` (the caches warm) and `all` ((a), (b) and (c)).
3. **The job shape and PLAN's schedule:** from the bench and the measured startup.
4. **E1's reading:** once both settings have their 3,000 runs.

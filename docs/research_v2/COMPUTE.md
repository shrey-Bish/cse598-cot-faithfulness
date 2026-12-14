# Research v2: compute

**Last updated:** 2026-12-13 02:10 MST, by Ritik.

**Used so far:** 0 of 800 GPU-hours. No job has been submitted.

## Budget

| Line | Cap (A100 GPU-hours) | Used |
|---|---|---|
| The whole phase | 800 | 0 |
| M1, before its validation verdict | 150 | 0 |
| M2, before its validation verdict | 150 | 0 |
| M3 (b, c), before its validation verdict | 150 | 0 |
| M4, before its validation verdict | 150 | 0 |

- At most 4 GPU jobs at once in total, or fewer where an account's QoS says so.
- **GPU-hours per job** come from `sacct -j <id> -X -P -o JobID,Account,ElapsedRaw,AllocTRES`: elapsed seconds × GPUs ÷
  3,600.
- **Before submitting:** a job that would push a line past its cap is not submitted. Ritik is asked instead.
- **The gate:** `cot-disclosure/research_v2/sol/gate.py` runs before every sbatch and checks:
  - the account against `research_v2/sol/accounts.conf`; `grp_hdavulcu` is refused always;
  - at most 4 live GPU jobs;
  - the account's wall time, GPU and running-minute limits;
  - the 800 and 150 caps, counting `research_v2/sol/ledger.tsv`'s finished jobs plus every live job's request.
- **The job scripts name no account.** Each checks its own account against `accounts.conf` before running.

## Accounts

**Listed Dec 13, 17:33, read-only** (`sacctmgr show assoc user=ragarw68`, `sacctmgr show qos class`). Five
associations. The four course accounts all use the QoS `class`, and none has limits of its own.

| Account | Partition | QoS | Basis for use (as recorded) | May submit |
|---|---|---|---|---|
| `class_cse59888883fall2026` | public | class | CSE 598's course allocation, which this project belongs to. Ritik, Dec 13, 18:58: any project from the course may use the course's Sol allocation, with no separate permission ("We can do any project from the course Sol, no need of separate permission"). Recorded as his statement of the course's terms; no further grantor is named, and none is to be asked for again. v1 used it | **yes**; used first |
| `class_cse598fall2026` | public | class | CSE 598's course allocation, which this project belongs to. Ritik, Dec 13, 18:58: any project from the course may use the course's Sol allocation, with no separate permission ("We can do any project from the course Sol, no need of separate permission"). Recorded as his statement of the course's terms; no further grantor is named, and none is to be asked for again | **yes** |
| `class_cse57268549fall2026` | public | class | another course's allocation (CSE 572). **Not confirmed:** no grantor recorded | **no** |
| `class_cse579spring2026` | public | class | another course's allocation (CSE 579). **Not confirmed:** no grantor recorded | **no** |
| `grp_hdavulcu` | debug, private, public | — | the lab account. **Never submitted to.** The brief's "grp_davalcu" is read as this one | **never** |

**Correction (Dec 13, 18:58).** The 17:42 entry ("rest all granted") was corrected on Ritik's instruction, so that the
record says only what is true.
- **The CSE 598 accounts:** his statement of the course's terms.
- **CSE 572's and CSE 579's accounts:** not confirmed. They come out of `accounts.conf`, so `gate.py` refuses them.
  They would add no capacity anyway, because the limits below are per user.
- **What ran:** only `class_cse59888883fall2026`.

**The QoS `class`'s limits apply per user, across all four course accounts:**
- 2 running jobs (`MaxJobsPU`), counting any job in the QoS, CPU-only ones included;
- 10 submitted (`MaxSubmitPU`);
- 960 running GPU-minutes (`MaxTRESRunMinsPU`): the sum over running jobs of GPUs × time left;
- per job: 24 h, 4 GPUs, 32 CPUs, 320 GB (`MaxWall`, `MaxTRES`).

**So more course accounts add no concurrency.**
- At most 2 jobs run at once, below the brief's 4.
- The 960 GPU-minutes bound what those jobs may hold: for example, two 1-GPU jobs of 8 hours, or two 4-GPU jobs of
  2 hours.
- **At 2 GPUs running all day,** the 800-hour budget takes at least 17 days of queue time. Shorter jobs with more
  GPUs could go faster.
- **This bears on PLAN's schedule:** the bench should measure the per-job rate at 1 and at 4 GPUs.

**v1's feeder was stopped on Dec 13 at 17:43, on Ritik's order.**
- **Before:** its scrontab entry (since Nov 4) ran `sol_feeder.py --once` every 5 minutes, as job 460080 (1 CPU, 10
  minutes), and its log showed "0 submitted" at every tick.
- **The steps:**
  1. `touch /scratch/ragarw68/trackA/feeder.stop`;
  2. `scrontab -r`. The entry was the crontab's only one, so this removed exactly that entry.
- **After:** `scrontab -l` reads "no crontab for ragarw68", and sacct shows 460080 as `CANCELLED` at 17:43:11.
- Both of v2's running slots are now free.

**The rules for research v2's jobs (Ritik, Dec 13):**
- at most 2 jobs at once, the QoS's running limit (`gate.py`'s cap);
- every job named `v2-...`;
- every job through `gate.py`, which checks:
  - the account;
  - the cap;
  - the name;
  - the account's limits, with the live jobs' running GPU-minutes;
  - the 800 and 150 budgets;
- research v2 submits and cancels only its own jobs, and writes only in `/scratch/ragarw68/cse598-v2`;
- processes are killed by PID, never by pattern.

**Writes outside `cse598-v2`, found Dec 13, 19:10.** vLLM keeps its compile cache in `~/.cache/vllm` by default. So
the six v2 jobs so far (the four smoke jobs and the two benches) wrote compile-cache entries there, beside v1's (the
folder is v1's too, 3.6 GB): 12 new folders, all created Dec 13 (6 in `torch_compile_cache/`, 6 in its
`torch_aot_compile/`). No earlier file there was changed (checked by modification time, 19:14). From the startup jobs on, every job sets `VLLM_CACHE_ROOT`,
`TORCHINDUCTOR_CACHE_DIR` and `TRITON_CACHE_DIR` inside `cse598-v2/cache` (`sol/startup.sbatch`), and Phase 2's jobs
will too.

**Login-node work (file copying and installing, not jobs):**
- **The pack:** `sol/pack_env.sh` packs v1's vLLM environment once (8.4 GB, 87,333 files, read-only) into
  `cse598-v2/envpack/` for startup change (a).
  - A single tar from 19:11 (`nice -n 19 ionice -c3`) read 0.4 MB/s, so it was stopped by PID at 19:17.
  - The parallel version (27 disjoint parts, up to 16 at once, `nice -n 19`) ran from 19:18.
- **The trl environment (19:22):** `cse598-v2/envs/train`, a venv over v1's `olmo` with trl 1.20.0 alone
  (`--no-deps --no-cache-dir`, so nothing was written outside `cse598-v2`).

**The job shape:** if the bench confirms it, prefer short (about 2 h), checkpointed 4-GPU jobs. Under the
960-minute cap, two of them hold 8 GPUs at once, where two 1-GPU jobs hold 2.

## Jobs

One row per job, retries included (at most 2 per job).

| Date | Job id | Account | Experiment / step | GPUs | Elapsed | GPU-hours | State | Retry of |
|---|---|---|---|---|---|---|---|---|
| Dec 13 | 3973018 | class_cse59888883fall2026 | Phase 0, smoke, Olmo (`v2-smoke-olmo`) | 1 | 0:23:23 | 0.39 | FAILED: FlashInfer's sampler needs nvcc (v1's Oct 29 cause); fixed by `VLLM_USE_FLASHINFER_SAMPLER=0` | |
| Dec 13 | 3973019 | class_cse59888883fall2026 | Phase 0, smoke, Qwen3 8B (`v2-smoke-qwen3-8b`) | 1 | 0:23:08 | 0.39 | FAILED: the same | |
| Dec 13 | 3974369 | class_cse59888883fall2026 | Phase 0, smoke, Olmo | 1 | 0:19:00 | 0.32 | COMPLETED: `d97e442` served, vllm 0.31.0, A100-SXM4-80GB, 256 tokens on 2 prompts | 3973018 |
| Dec 13 | 3974370 | class_cse59888883fall2026 | Phase 0, smoke, Qwen3 8B | 1 | 0:18:02 | 0.30 | COMPLETED: `b968826` served, the same | 3973019 |
| Dec 13 | 3975561 | class_cse59888883fall2026 | Phase 0, bench, Olmo (`v2-bench-olmo`, 4:00) | 1 | | | submitted 18:39, running from 18:39 | |
| Dec 13 | 3975562 | class_cse59888883fall2026 | Phase 0, bench, Qwen3 8B (`v2-bench-qwen3-8b`, 2:30) | 1 | | | submitted 18:39, running from 18:39 | |

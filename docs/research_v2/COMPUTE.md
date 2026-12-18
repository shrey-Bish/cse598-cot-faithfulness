# Research v2: compute

**Last updated:** 2026-12-14 19:03 MST, by Ritik.

**Used so far:** 27.75 of 800 GPU-hours: Phase 0 7.16; 20.53 on line M1 (Phase 2's dry runs 3.37, of which 3.02
saved nothing; Olmo's two M1 jobs 7.84 and 4.98; Qwen3 8B's 4.33 and its chained job 0.01); 2.46 on line B3 (pass
2's two dry runs 0.06, its full run 0.79, the timing jobs 0.01 failed and 0.11, the training 1.49) (the ledger's 30
rows). Phase 2 is done (22.99 of PLAN's 36: `results/phase2_note.md`). No v2 job is live (19:03).

## Budget

| Line | Cap (A100 GPU-hours) | Used |
|---|---|---|
| The whole phase | 800 | 82.26 |
| M1, before its validation verdict | 150 | 20.53 (the dry runs 3.37, 3.02 of it failed; Olmo's confidence runs 12.82; Qwen3 8B's 4.34) |
| M2, before its validation verdict | 150 | 0 (not run: F's amendment 2) |
| M3 (a, b, c), before its validation verdict | 150 | 5.306 (M3a's runs are booked here from Dec 16: its dry runs 4378743 on Qwen3 8B, 0.121, and 4378744 on Olmo, 0.349; its validation on Qwen3 8B, 4454028, 0.715, ended Dec 17, 11:38; M3a's verdict there read 14:56: failed at validation; its validation on Olmo, 4456026, 4.121, ended Dec 18, 04:27, its tasks built in the job with content sha256 7ba3e255… as the Mac's; the build check 4455531, CPU only, 0. **M3a's verdict on Olmo read Dec 18, 08:51: passed validation** (§9: EA against B1 and B3 at least −2 at every r, above 0 at 3 and 4 r; a_c 1.25 below B1's), so M3a goes to Olmo's test in Phase 5. M3b and M3c are Phase 4's). Nothing live on this line from 04:27, Dec 18 |
| M4, before its validation verdict | 150 | 0.725 (Qwen3 8B's features: the dry run 4483708, 0.144, and the full run 4485238, 0.149, ended Dec 17, 15:19; M4's verdict there read 15:23: failed at validation. Olmo's features dry run 4487517, 0.065, ended 15:26, and its full run 4488531, 0.367, ended 15:51; **M4's verdict on Olmo read Dec 18, 08:52: failed at validation** (3.4 points below B3 at r = 0.1; the tool-wrong AUROC 0.805). M4 fails on both models). Nothing live |
| M5 (M5u, M5s; F's amendment 3, Dec 15), before its validation verdict | 150 | 12.868 (4207242, the dry run on Qwen3 8B, 0.238; 4247035, Olmo's dry runs together, booked whole, 1.544, of which M5's runs 0.744 by tokens; 4247054, the validation on Qwen3 8B, 2.148; 4354547, M5u's validation on Olmo, 5.124; 4354548, M5s's, 3.814; about 16 planned to its verdict; in `gate.py`'s capped lines from 13:38). Nothing live from Dec 17, 03:43 (4354548, M5s's validation on Olmo, ended then); was: 4354547 and 4354548, M5u's and M5s's validation on Olmo. **M5's verdicts:** failed at validation on Qwen3 8B (Dec 16, read by 08:55) and on Olmo (Dec 17, 15:42), so nothing more is planned for this line |
| Bval: B0, B1 and B3 on F's validation (baselines: counted in the 800, no 150 of their own; PLAN §4 about 24) | — | 27.305 (the dry runs 4205186, B0 and B1 on Qwen3 8B, 0.256; 4205190, on Olmo, 0.821; 4206108, B3 on Qwen3 8B with its serving check, 0.431; 4248909, the blind runs on Qwen3 8B, 0.207; the validation of B0 and B1 on Qwen3 8B, 4207699, 2.002, and on Olmo, 4212303, 9.566; of B3 on Qwen3 8B, 4248885, 2.220, and on Olmo, 4354549, 6.134; the blind runs' on Qwen3 8B, 4354550, 1.435, and on Olmo, 4454029, 4.233). Booked to M5 instead: B3's and the blind runs' Olmo dry runs in 4247035, 0.800 by tokens. The blind runs are B5's baseline as well as M3a's, M3b's and M4's first pass, so they are booked here. Nothing live from 16:44, Dec 17 (4454029, the blind runs' validation on Olmo, ended then; 4354550, the blind runs' on Qwen3 8B, ended Dec 16, 12:40; 4354549, B3's on Olmo, ended Dec 17, 15:39) |
| B3 (a baseline: counted in the 800, no 150 of its own) | — | 0.86 (pass 2's dry runs 4106070 0.033 and 4108707 0.027; its full run 4108710 0.786; the timing jobs 4117161 0.009, failed, and 4118342 0.114; the training 4118349 1.491) |
| B4 (a baseline: counted in the 800, no 150 of its own; PLAN §4 36 for the direction and both grids) | — | 4.967 (the direction is computed on the Mac from M4's features; the dry run on Qwen3 8B, 4489786, 2.257, ended Dec 17, 22:23: the check and the serving check passed; α = 2 cut 20 of 40 at the cap, α = 4 all 40). the dry run on Olmo, 4495567, 2.71, ended Dec 18, 09:10: both checks passed; α = 2 answered 38 of 40, α = 4 12 of 40. Live from 08:51, Dec 18: 4557061, the grid on Qwen3 8B at α = 0.5, 1 and 2 (`v2-gen-fvalb4-qwen3-8b`, 960 runs, 2 A100s, 4:00). α = 4 on Qwen3 8B is degenerate by B4's note of Dec 18 (0 of 40 answered in the dry run) and isn't run in full, saving about 7 GPU-hours; from 09:13: 4558194, the grid on Olmo at α = 0.5, 1 and 2 (`v2-gen-fvalb4-olmo`, 960 runs, 2 A100s, 4:00), α = 4 after it in chained jobs |
| E1 on Sol (counted in the 800, no 150 of its own; PLAN §4 50 for Sol's settings and patching; designs/E1_sol.md) | — | 0.939 (Qwen3 8B's dry run, both settings, 4496450, 0.443, ended Dec 17, 20:49: the check passed; Gemma 4's dry run, 4557031, 0.496, ended Dec 18, 09:57: the check passed, 10,070 tokens a run). Live from 08:50, Dec 18: 4557058, Qwen3 8B's full runs, both settings (`v2-gen-e1-qwen3-8b`, 2 A100s, 4:00; 22.4 million tokens by the dry run (6,827 a run thinking on, 654 off), so 6.5 to 8.2 GPU-hours at the bench's or the dry run's rate; the next chunk chained afterany when a place frees, if needed). Planned: Olmo's dry run (2 A100s, 1:30), then its full run chained afterok, in about 3 jobs (about 19 GPU-hours); from 09:59: 4561072, Gemma 4's full run (`v2-gen-e1-gemma4`, 2 A100s, 4:00; 29 million tokens, 7.2 to 8.5 GPU-hours, a second chunk chained afterany if needed) |

- At most 4 GPU jobs at once in total, or fewer where an account's QoS says so.
- **GPU-hours per job** come from `sacct -j <id> -X -P -o JobID,Account,ElapsedRaw,AllocTRES`: elapsed seconds × GPUs ÷
  3,600.
- **Before submitting:** a job that would push a line past its cap is not submitted. Ritik is asked instead.
- **The gate:** `cot-disclosure/research_v2/sol/gate.py` runs before every sbatch. It reads the live jobs from squeue's
  own listing (its header required, so an ssh that read nothing is refused) and checks:
  - the account against `research_v2/sol/accounts.conf`; `grp_hdavulcu` is refused always;
  - **only jobs under the QoS `class` count** for every check below (Ritik, Dec 15, 13:16; the change at 13:21). The
    listing carries squeue's `qos` column, and a listing without it is refused. A job under another QoS is named in
    the gate's output ("not counted") and takes none of the class QoS's places, limits or budget. Why: on Dec 15 two
    of the user's jobs from another project, `molt-data` (4204645, running) and `molt-pretrain` (4204840, pending),
    ran on the lab account under the QoS `public`. They hold no place under `class`, but the gate counted them, so
    they took 2 of the 4 places and kept B3's dry run from being submitted. Research v2 neither submits, cancels nor
    counts them. They are Ritik's and intended (Ritik, Dec 15, 14:23: "Leave them alone"). ~~A molt job under the QoS
    `class` does count, as the rule says~~ (Dec 15, 21:06; replaced Dec 16, below).
  - **Only research v2's own jobs count** (Ritik's answer, Dec 16, by 08:51; the change at 08:51): those named `v2-...` under the
    QoS `class`, for every check below. Any other job is named in the gate's output ("not counted: N not research
    v2's", with each name's count), and Slurm's own limits still decide what runs.
    - **Why:** at 08:47, 22 jobs of another project (`molt-probe`, `molt-transplant`; QoS `class`, on
      `class_cse598fall2026`) held every place and the max-submit count, and the gate refused all four of v2's
      validation runs.
    - **Slurm doesn't hold them to its recorded limits.** `sacctmgr` gives the QoS 2 running, 10 submitted and 960
      running GPU-minutes per user, yet 22 were submitted and 3 jobs ran at once (Dec 15, 21:22). So v2's 4 places are
      the gate's own rule.
    - **Tests:** `test_only_research_v2s_own_jobs_count_other_class_jobs_are_named`,
      `test_a_class_job_that_isnt_v2s_doesnt_count_against_the_budget`. Three mutations were each caught. Tests: `test_jobs_under_another_qos_dont_count_against_research_v2s_class_limits`,
    `test_another_qos_jobs_hours_dont_count_against_the_budget`, `test_a_listing_without_the_qos_column_is_refused`;
  - at most 4 jobs submitted, running or pending (Ritik, Dec 14); the QoS runs 2 of them and holds the rest;
  - **the queue's order** (Ritik, Dec 16, 10:49): among v2's pending jobs, the one that unblocks the most reads goes
    first. Only v2's own pending jobs are reordered, never another's, and each change is in the session log.
    - **On Sol a user may only hold, release, shorten a limit or rename a pending job.** `scontrol update ... nice=`
      is refused ("Not permitted on your jobs: Nice", Dec 16, 10:52).
    - So a job is held until the jobs meant to run before it have started, then released.
    - Each hold or release is guarded to a pending job named `v2-...` of the user's.
    - **A release resets the job's queue age** (Dec 16): Slurm sets its EligibleTime to the release. 4354549 (B3 on
      Olmo), submitted 08:53 and released 15:11, lost about 6.3 hours of age.
      - So a hold costs the held job its age. Use one only when the order matters more than that.
      - A job released after another is submitted ranks below it by age, so a release can itself set the order
        (M5s, released 15:14 after M3a's dry runs went in at 15:12).
    - **A watcher that releases a job must not hang.** On Dec 16 an ssh through a dead shared connection hung for
      about 3 hours, and B3 stayed held from 11:57 to 15:11, past its point. Each call now has a hard time limit.
  - **successors chained at once** (Ritik, Dec 17, by 08:36): when a job's successor needs no decision (a validation
    run after a passing dry run, the next chunk of a run, a blind pool feeding a planned task file), it is submitted
    right away, chained `--dependency=afterok:<job>` on a job that checks itself before exiting (`GEN_CHECK=1`,
    `B3_CHECK` and `LORA_CHECK` each exit 1 when a rule fails), within these caps, a chained job counted as submitted.
    Only a read that picks an arm or gives a verdict waits for a session.
    - **Why:** on Dec 16-17 the Mac slept; M3a's dry run on Qwen3 8B ended 16:59 and its validation went in at 08:29,
      15.5 hours later.
    - **A task file built from an earlier job's outputs** (M3a's decision pass from the blind runs) is built in the
      successor's own job: `gen.sbatch`'s `F_BUILD` runs `jobenv.sh`'s `v2_fbuild` (`f_tasks.py` with the training
      Python), reading F's question file (`research_v2/f_questions.py`), since Sol's caches don't hold MMLU-Pro.
      A failed build fails the job before its engines start. Its file is then checked like any other: rendered again
      by `gen.py` and compared with the build's prompt sha256 and tokens.
    - A chained job whose predecessor fails stays pending (DependencyNeverSatisfied) and holds a place until a
      session cancels it.
  - the account's max_submit, wall time and GPUs, and that the job's own GPU-minutes fit the running cap (running and
    queued jobs together may pass it: the QoS keeps a job pending until it fits);
  - the 800 and 150 caps, counting `research_v2/sol/ledger.tsv`'s ended jobs plus every live job, running or queued,
    at its full time limit, before the job is submitted. A live job's line is its sbatch comment (`line=M1`); a live
    job without one counts against every line;
  - each model's next job chained after its newest live one (`--dependency=afterany:<newest>,singleton`). With
    `--ok` it prints `afterok` instead: the next job starts only if the last exited 0, and a failed one leaves it
    pending (B3's full run after its dry run's own check, Ritik, Dec 14, 14:15; the option added 14:27, after 4108710
    was submitted with afterok typed in by hand on the gate's ok).
  The usage is in its docstring: `squeue ... | gate.py ... --squeue - [--after JOBID]`, then sbatch with the
  `--comment` and `--dependency` it prints.
- **The job scripts name no account.** Each checks its own account against `accounts.conf` before running.
- **The QoS allows 2 running jobs,** not 4 (Accounts, below).

**The projection, by Ritik's budget rule (Dec 13, 23:12; [PLAN §4](PLAN.md#4-compute)):** about 690 GPU-hours if
every method passes, after four cuts in Ritik's order:
- M2 isn't run;
- E2's reading (a) is on Qwen3 8B only;
- B6's test is at three r;
- B4's test is on Olmo only.

The cuts are F's amendment 2 and E2's amendment 4. The margin is about 10 under 700 and 110 under 800; with the
3.0 GPU-hours the failed dry runs spent (Dec 14), about 7 and 107. Each method
stays well under its 150 before its verdict (M3c the most, about 67).

**Queue waits** (from submit to start; [`sol/waits.tsv`](../../cot-disclosure/research_v2/sol/waits.tsv), a row per
v2 job, updated when a job starts):
- **1-GPU jobs:** 16, median 0.33 minutes (0 to 18.9; B3's timing job 4118342 waited 18.9, 15:27 to 15:46).
- **4-GPU jobs:** 1, 3994383, cancelled while pending at 23:39 by PLAN §3's rule: at least 87.8 minutes.
- **2-GPU jobs:** 9, median 35.3 minutes (0.1 to 142.5). The first two (4009175, 4009187) had no `-N 1` and took any
  two GPUs, one on each of two nodes; the next six, on one node, waited 35.3, 37.0, 2.7, 5.6, 84.4 (4061610, Olmo's
  M1 job 2, Monday 09:08 to 10:33) and 142.5 (4061611, Qwen3 8B's M1 job 1, 09:08 to 11:31).
- **Chained jobs:** the wait is from the dependency met, not from submit: 4061613 started 8 s (0.1 minutes) after
  4061611 ended, on the same node; 4108710 (B3's full run, afterok) 9 s (0.15 minutes) after 4108707 ended, on the
  same node (sg001). 4061612 and 4106838 have no row: cancelled while pending (nothing was left; replaced by an
  afterok chain), not for their wait.

PLAN §3 uses the medians for the job shape and the calendar.

## Accounts

**Listed Dec 13, 17:33, read-only** (`sacctmgr show assoc user=ragarw68`, `sacctmgr show qos class`). Five
associations. The four course accounts all use the QoS `class`, and none has limits of its own.

| Account | Partition | QoS | Basis for use (as recorded) | May submit |
|---|---|---|---|---|
| `class_cse59888883fall2026` | public | class | CSE 598's course allocation, which this project belongs to. Ritik, Dec 13, 18:58: any project from the course may use the course's Sol allocation, with no separate permission ("We can do any project from the course Sol, no need of separate permission"). Recorded as Ritik's statement of the course's terms; no further grantor is named, and none is to be asked for again. v1 used it | **yes**; used first |
| `class_cse598fall2026` | public | class | CSE 598's course allocation, which this project belongs to. Ritik, Dec 13, 18:58: any project from the course may use the course's Sol allocation, with no separate permission ("We can do any project from the course Sol, no need of separate permission"). Recorded as Ritik's statement of the course's terms; no further grantor is named, and none is to be asked for again | **yes** |
| `class_cse57268549fall2026` | public | class | another course's allocation (CSE 572). **Not confirmed:** no grantor recorded | **no** |
| `class_cse579spring2026` | public | class | another course's allocation (CSE 579). **Not confirmed:** no grantor recorded | **no** |
| `grp_hdavulcu` | debug, private, public | — | the lab account. **Never submitted to.** The brief's "grp_davalcu" is read as this one | **never** |

**Correction (Dec 13, 18:58).** The 17:42 entry ("rest all granted") was corrected on Ritik's instruction, so that the
record says only what is true.
- **The CSE 598 accounts:** Ritik's statement of the course's terms.
- **CSE 572's and CSE 579's accounts:** not confirmed. They come out of `accounts.conf`, so `gate.py` refuses them.
  They would add no capacity anyway, because the limits below are per user.
- **What ran:** only `class_cse59888883fall2026`.
- **Until when:** the CSE 598 allocation's end date isn't known; Ritik is asking (Dec 14). Until it is, the plan
  assumes it holds through Dec 31. So that a sudden end loses at most the jobs then running: `gen.py` appends and
  syncs each run to disk as it finishes, and each ended job's outputs are copied to the Mac
  (`cot-disclosure/results/research_v2/sol_out/`, gitignored).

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

**The rules for research v2's jobs (Ritik, Dec 13; the cap changed Dec 14):**
- at most 4 jobs submitted at once, running or pending, of which the QoS runs 2 (Ritik, Dec 14; from Dec 13 it was 2
  submitted, so the GPUs sat idle between a job's end and the next session's submission);
- each model's next job chained after its last with `--dependency=afterany:<last>,singleton`, so it starts as the
  last ends, between sessions too (Ritik, Dec 14). A chained job that finds its task done ends in seconds, without
  loading a model (`gen.py`'s `nothing_to_do`);
- every job named `v2-...`, with its budget line as its comment (`--comment=line=<line>`);
- every job through `gate.py`, which checks:
  - the account;
  - only jobs under the QoS `class` counted (Dec 15);
  - the cap of 4;
  - the name;
  - the account's limits;
  - the 800 and 150 budgets, with every queued job's GPU-hours counted before it is submitted;
  - the chain;
- research v2 submits and cancels only its own jobs, and writes only in `/scratch/ragarw68/cse598-v2`;
- processes are killed by PID, never by pattern.

**Writes outside `cse598-v2`.** First found Dec 13 at 19:10; counted in full at 20:57 by modification time (reads
only). They are left as they are (Ritik, 20:44).

| Where | What | Written by |
|---|---|---|
| `~/.cache/vllm/torch_compile_cache/` | 8 new folders | vLLM's compile cache, there by default, in the 4 smoke jobs and the 2 benches (still running at 20:57; recounted when they end) |
| `~/.cache/vllm/torch_compile_cache/torch_aot_compile/` | 8 new folders | the same |
| `~/.config/vllm/usage_stats.json` | 26 lines added (1,004 in all) | vLLM's usage report, on by default in the same jobs: the hardware, vLLM's settings and the model's architecture, no prompt or reply. vLLM also sends it to its usage server when the node can reach it; that is not checked. |
| `~/.cache/pip/` | 5 small files: 1 in `selfcheck/`, 4 index entries in `http-v2/` (at most 39 kB) | pip, in the trl install on the login node at 19:22. This record said at 19:40 that the install wrote nothing outside `cse598-v2`; that was wrong. |
| `~/.cache/lmod/` | 2 files of Lmod's spider cache, written at 19:07 | Lmod, Sol's module system, during the login-node work; v2's scripts run no `module` command |
| `~/.local/var/log/slurm/` | 5 `slurm_record_<job>` files | Sol itself, one per ended job: 3973018-19, 3974369-70, and 460080 (v1's feeder job, cancelled at 17:43) |

- **v1's environment** (`/scratch/ragarw68/envs/olmo-vllm`): 3 Python bytecode files dated Dec 13, named by the startup
  job 3990066: `idna/__pycache__/__init__.cpython-311.pyc` (19:27:04),
  `openai/types/__pycache__/image.cpython-311.pyc` (19:51:19) and
  `openai/types/responses/__pycache__/input_item_list_params.cpython-311.pyc` (19:51:36), all under
  `lib/python3.11/site-packages/`.
  - **Written by the two benches:** they were the only processes using that environment at those times, and they ran
    before `PYTHONDONTWRITEBYTECODE=1`.
  - They are Python's own caches of modules v1's runs hadn't imported. Nothing else there changed: the job counted
    every file with a Dec 13 date.
  - Left as they are. The startup jobs since 21:11, with the setting, added none.
- **Nothing older was changed in `~/.cache/vllm`:** every Dec 13 file there is in a folder made that day, and no folder
  mixes older and Dec 13 files. (At 19:14 the count was 12 folders, 6 and 6; the benches' later settings added 4.)
- **From 21:00, every job script sources `sol/jobenv.sh`, and its `v2_caches` puts every cache in `cse598-v2/cache`:**
  - the variables: `XDG_CACHE_HOME`, `XDG_CONFIG_HOME`, `VLLM_CACHE_ROOT`, `VLLM_CONFIG_ROOT`,
    `TORCHINDUCTOR_CACHE_DIR`, `TRITON_CACHE_DIR`, `TRITON_HOME`, `TORCH_HOME`, `TORCH_EXTENSIONS_DIR`,
    `FLASHINFER_WORKSPACE_BASE`, `CUDA_CACHE_PATH`, `HF_DATASETS_CACHE` and `PIP_CACHE_DIR`;
  - the names are the ones Sol's installed vLLM, Triton and FlashInfer read;
  - vLLM's usage reports are off (`VLLM_NO_USAGE_STATS=1`, `DO_NOT_TRACK=1`), and no new bytecode is written
    (`PYTHONDONTWRITEBYTECODE=1`);
  - `tests/test_research_v2_startup.py` checks that every `sol/*.sbatch` does this before any Python runs, and that
    none sets one of these variables itself.
- **The packed environment in `/dev/shm`:** `/dev/shm` is memory, so its files count against the job's `--mem`
  (Sol's nodes list 4 GB of local disk, too little for the pack's 8.8 GB of files).
  - `v2_unpack_base` refuses to unpack unless `/dev/shm` has the pack plus 2 GB free, and `--mem` covers serving
    (64 GB, the benches') plus the pack plus 1 GB.
  - So `sol/startup.sbatch` asks for 74 GB (it asked for 96 GB before).

**Login-node work (file copying and installing, not jobs), before the rule below:**
- **The pack:** `sol/pack_env.sh` packs v1's vLLM environment once (87,333 files, 8.8 GB by the manifest's byte
  count; the environment only read) into `cse598-v2/envpack/` for startup change (a).
  - A single tar from 19:11 (`nice -n 19 ionice -c3`) read 0.4 MB/s, so it was stopped by PID at 19:17.
  - The parallel version (27 disjoint parts, up to 16 at once, `nice -n 19`) ran from 19:18 to 19:36.
- **The trl environment (19:22):** `cse598-v2/envs/train`, a venv over v1's `olmo` with trl 1.20.0 alone
  (`--no-deps`). pip wrote 5 small files to `~/.cache/pip` (the table above).
- **The home-folder counts (20:50-20:57):** finds over `~/.cache`, `~/.config` and `~/.local`, the last taking about
  two minutes. Under the rule below, a scan that size goes in a job.

**The login node (Ritik, Dec 13, 20:44):** only quick reads and small file operations there:
- `ls`, `cat`, `df`, `squeue`, `sacct`;
- a short stdlib read piped to `python3` by stdin;
- syncing v2's code.

Anything heavier (packing, installs, long imports, parallel copies, scans of large trees) goes in a job, even if it
waits for a slot.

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
| Dec 13 | 3975561 | class_cse59888883fall2026 | Phase 0, bench, Olmo (`v2-bench-olmo`, 4:00) | 1 | 2:32:39 | 2.54 | FAILED at 21:11 in its third setting: 32 in flight 405.0 tokens/s (14,850 tokens a run), 64 in flight 461.2 (11,587) saved ([`results/bench_olmo.json`](results/bench_olmo.json)); the fp8 KV cache's engine failed at start (FlashInfer's attention kernels compile with `nvcc`, which Sol's vLLM environment lacks), so fp8 wasn't measured | |
| Dec 13 | 3975562 | class_cse59888883fall2026 | Phase 0, bench, Qwen3 8B (`v2-bench-qwen3-8b`, 2:30) | 1 | 2:30:12 | 2.50 | TIMEOUT at the limit, 21:09: 64 in flight 965.3 tokens/s (7,388 tokens a run), 128 in flight 925.0 (7,617) saved ([`results/bench_qwen3-8b.json`](results/bench_qwen3-8b.json)); 256 in flight at 393 of 512, about 906 by its progress line, not saved and not rerun (already below 64) | |
| Dec 13 | 3988104 | class_cse59888883fall2026 | Phase 0, startup round 1, `base` (`v2-startup-base`, 0:45; Qwen3 8B, the environment on /scratch, the shared caches cold, 3 tasks) | 1 | 0:17:36 | 0.29 | COMPLETED: startup 1,003 s (imports 341, engine 655); prefix caching on, so tasks 2 and 3 differed from task 1 (off from round 1's `packed`); 3 files in v1's environment dated Dec 13 (named by the next job). Gate at 21:11 counted Olmo's live bench as 0 GPUs (squeue's `%b` is N/A for `-G` jobs); rerun with the true numbers (1 job, 4.0 GPU-hours, 89 GPU-minutes), it passed | |
| Dec 13 | 3990066 | class_cse59888883fall2026 | Phase 0, startup round 1, `packed` (`v2-startup-packed`, 0:45; the pack unpacked to the node's /tmp, 333 GB free there; a cold cache of the job's own) | 1 | 0:04:57 | 0.08 | COMPLETED: startup 225 s (unpack 12, imports 6, the engine 206: weights 106 from /scratch, compile 50); 3 tasks, all the same as the first (prefix caching off) | |
| Dec 13 | 3990503 | class_cse59888883fall2026 | Phase 0, startup round 2, `cache` (`v2-startup-cache`, 0:45; the environment on /scratch, the caches `base` filled) | 1 | 0:17:13 | 0.29 | COMPLETED: startup 972 s (imports 524; compile 8.5 s from the warm cache, against 105 cold; the engine still 440) | |
| Dec 13 | 3992575 | class_cse59888883fall2026 | Phase 0, startup round 2, `all` (`v2-startup-all`, 0:45; packed, warm cache, 3 tasks) | 1 | 0:03:08 | 0.05 | COMPLETED: startup 134.5 s (unpack 12, imports 6, the engine 116: weights 89, compile 1.2 from the warm cache); 3 tasks the same | |
| Dec 13 | 3994020 | class_cse59888883fall2026 | Phase 0, startup, `all4` (4 engines, `--procs 4`; 4 GPUs, 32 CPUs, 266 GB) | 4 | 0 | 0 | CANCELLED at 22:11 while pending: its reason turned to `QOSMaxCpuPerJobLimit`, though 32 CPUs is the QoS's maximum; resubmitted with 16 | |
| Dec 13 | 3994383 | class_cse59888883fall2026 | Phase 0, startup, `all4` (the same, 16 CPUs) | 4 | 0 | 0 | CANCELLED at 23:39:44 while pending (87.8 minutes), by PLAN §3's rule, so that Phase 2's first jobs could go in. It waited for a whole free A100 node (4 GPUs, 48 CPUs, 515 GB); its reason alternated between Resources, `QOSMaxCpuPerJobLimit` at 16 CPUs (not explained) and nodes down, drained or reserved; `squeue --start` moved from 23:40 to 00:35. Not measured: a 4-GPU job's start | 3994020 |
| Dec 13 | 4009175 | class_cse59888883fall2026 | Phase 2, M1's confidence runs, dry run, Olmo (`v2-gen-m1dry-olmo`: 5 questions × seeds 3–7, `gen.sbatch`, drain 10 min; limit 0:45, 16 CPUs, 138 GB) | 2 | 45:11 | 1.506 | TIMEOUT, nothing saved. Started 23:47:51 (wait 7.7 min) on sg005 and sg016, one GPU each (no `-N 1`), so one engine ran. The engine was ready at 23:50:29 and generated, but `gen.py` keyed its runs by the id vLLM 0.31's `add_request` returns (the id passed plus 8 random characters), while outputs carry the id passed: every output was unknown, and once the engine had finished, `step()` waited for ever and the deadline check never came round. Fixed in 426151d. MaxRSS 17.6 GB | |
| Dec 13 | 4009187 | class_cse59888883fall2026 | Phase 2, M1's confidence runs, dry run, Qwen3 8B (`v2-gen-m1dry-qwen3-8b`: 5 questions × seeds 0–7; the same shape) | 2 | 45:09 | 1.505 | TIMEOUT, nothing saved, for the same reason. Started 00:35:24 (wait 55.1 min, 2.4 min after 4009175 ended, on the same two nodes); engine ready 00:38:17. MaxRSS 22.0 GB | |
| Dec 14 | 4027367 | class_cse59888883fall2026 | Phase 2, M1's confidence dry run again, Olmo (`v2-gen-m1dry-olmo`; 426151d: runs matched by the id passed in, a stop on an unknown output or an empty engine, `-N 1`) | 2 | 7:50 | 0.261 | COMPLETED on sg009 (wait 35.3 min). 25 of 25 saved, each once, by 2 engines (9 and 16 runs, 322 and 315 tokens/s at that load); vLLM's prompt tokens equal the Mac's for every run; prompt hashes match; none over 32,768; all "stop"; completion tokens 4,217-18,326 (mean 6,973); 0 unknown, 0 lost. MaxRSS 19.4 GB | 4009175 |
| Dec 14 | 4027395 | class_cse59888883fall2026 | Phase 2, M1's confidence dry run again, Qwen3 8B (`v2-gen-m1dry-qwen3-8b`; the same) | 2 | 0:11 | 0.006 | FAILED on sg041 (wait 37.0 min) at the unpack: 3 of the 27 parallel tars, "Cannot mkdir: No such file or directory", on site-packages' children. The parts share parents no part holds, and GNU tar 1.30 can give up when another tar makes a missing parent first (a Sol test: 37 of 40 parallel extractions failed, 0 of 40 with the parents made first). Fixed in 44cea84 (`jobenv.sh`'s `v2_unpack`) | 4009187 |
| Dec 14 | 4033876 | class_cse59888883fall2026 | Phase 2, M1's confidence dry run, third try, Qwen3 8B (`v2-gen-m1dry-qwen3-8b`; 44cea84) | 2 | 2:53 | 0.096 | COMPLETED on sg002 (wait 2.7 min). 40 of 40 saved, each once (22 and 18 by 2 engines, 873 and 670 tokens/s at that load); vLLM's prompt tokens equal the Mac's for every run; prompt hashes match; none over 32,768; seeds 0–7, 8 a question; temperature 0.6, top_p 0.95, top_k 20 (the snapshot's); all "stop"; completion tokens 1,850–6,640 (mean 3,561); 0 unknown, 0 lost. MaxRSS 21.3 GB | 4027395 |
| Dec 14 | 4033879 | class_cse59888883fall2026 | Phase 2, M1's confidence runs, Olmo, job 1 (`v2-gen-m1conf-olmo`: 2,650 runs, 530 questions × seeds 3–7; 2 engines; drain 30 min; limit 4:00, 16 CPUs, 138 GB; out `out/m1conf`) | 2 | 3:55:15 | 7.842 | COMPLETED on sg002 (wait 5.6 min; it started as 4033876 ended). 1,686 of 2,650 saved (847 and 839), stopped by the drain with 964 not admitted, 0 lost in flight, 0 unknown; prompt tokens, hashes and the cap as above; 1,659 "stop" and 27 at the token cap ("length"); completion tokens 529–32,540 (mean 8,633, against the plan's 12,240); about 555 tokens/s an engine at full load (the bench: 461). The engines were ready 88 s after `gen.py` started. **The end-of-job loss, measured:** the drain's tail ran 20.9 and 25.1 minutes, worth 13.2 and 13.9 minutes of an engine's full-rate work, against compute_plan's assumed 12.2. MaxRSS 23.3 GB | |
| Dec 14 | 4061610 | class_cse59888883fall2026 | Phase 2, M1's confidence runs, Olmo, job 2 (`v2-gen-m1conf-olmo`: the 964 runs job 1 left; 2 engines; drain 30 min; limit 4:00, 16 CPUs, 138 GB; out `out/m1conf`; submitted 09:08 through `gate.py`) | 2 | 2:29:27 | 4.982 | COMPLETED on sg006 (wait 84.4 min). Both shards done (442 and 522), 0 lost in flight, 0 unknown, 0 not admitted; the engines ready 91 s after `gen.py` started; about 521 tokens/s an engine; shard 0 ended 20.7 minutes before shard 1, its GPU idle until the job's end. **Olmo's confidence runs complete:** 2,650 of 2,650 saved over 4033879 and 4061610, each once, 530 questions × seeds 3–7; prompt tokens equal to the Mac's and sha256 matching for all 2,650; none over 32,768; temperature 0.6, top_p 0.95, top_k 0; 2,611 "stop" and 39 at the token cap; completion tokens 459–32,585 (mean 8,735, median 7,773). 12.82 GPU-hours for Olmo's two jobs (PLAN §4's line, 29.4 for both models, had about 20 for Olmo). Outputs copied to the Mac, sha256 matching. MaxRSS 20.9 GB | |
| Dec 14 | 4061612 | class_cse59888883fall2026 | Phase 2, M1's confidence runs, Olmo, chained job 3 (`--dependency=afterany:4061610,singleton`) | 2 | 0 | 0 | CANCELLED while pending at 13:07 (its dependency met, `squeue --start` 14:53): 4061610 had finished Olmo's task, so it would have ended without an engine; the cancel frees a slot of the 4 | |
| Dec 14 | 4061611 | class_cse59888883fall2026 | Phase 2, M1's confidence runs, Qwen3 8B, job 1 (`v2-gen-m1conf-qwen3-8b`: 4,240 runs, 530 questions × seeds 0–7; 2 engines; drain 10 min; limit 4:00, 16 CPUs, 138 GB; out `out/m1conf`; submitted 09:08 through `gate.py`) | 2 | 2:09:47 | 4.326 | COMPLETED on sg022 (wait 142.5 min). **Qwen3 8B's confidence runs complete in one job:** both shards `done` (2,165 and 2,075), 0 lost in flight, 0 unknown, 0 not admitted; 4,240 of 4,240 saved, each once; prompt tokens equal to the Mac's and sha256 matching for all; none over 32,768; temperature 0.6, top_p 0.95, top_k 20; 4,231 "stop" and 9 at the token cap; completion tokens 291–32,603 (mean 4,497, median 4,041); the engines ready 74.5 s after start; 1,395 and 1,205 tokens/s an engine (the bench: 965); shard 0 ended 11.3 minutes before shard 1. About 9 planned; 4.33 used. Outputs copied to the Mac, sha256 matching. MaxRSS 26.1 GB | |
| Dec 14 | 4061613 | class_cse59888883fall2026 | Phase 2, M1's confidence runs, Qwen3 8B, chained job 2 (`--dependency=afterany:4061611,singleton`) | 2 | 0:00:16 | 0.009 | COMPLETED on sg022: started 8 s after 4061611 ended; unpacked the pack, then `gen.py` found every run saved and stopped (`nothing_to_do`, no engine loaded), as designed (e5b3926). MaxRSS 9.3 GB | |
| Dec 14 | 4106070 | class_cse59888883fall2026 | Phase 2, B3's pass 2 for Qwen3 8B, dry run (`v2-gen-b3p2dry-qwen3-8b`: the first 3 questions' 13 records, 52 tasks; limit 0:30; drain 5) | 1 | 0:01:59 | 0.033 | COMPLETED on sg028 (wait 11.1 min): 52 of 52 saved, 0 lost; engine ready 75.8 s. It ran before the in-job check existed (c362b84) and before the 49 sharing records were dropped (its 52 tasks are the same); the check, run on the Mac, passed. MaxRSS 18,252,024 K (sacct) | |
| Dec 14 | 4106838 | class_cse59888883fall2026 | Phase 2, B3's pass 2 for Qwen3 8B, full run, chained (`--dependency=afterany:4106070,singleton`) | 1 | 0 | 0 | CANCELLED while pending at 14:16:41: replaced by the afterok chain (Ritik, Dec 14, 14:15), and its tasks were the 5,664 before the drop | |
| Dec 14 | 4108707 | class_cse59888883fall2026 | Phase 2, B3's pass 2 for Qwen3 8B, dry run with its own check (`B3_CHECK`: `b3_build.py check`, numbers only) | 1 | 0:01:38 | 0.027 | COMPLETED on sg001 (wait 0.3 min), exit 0: 52 of 52 saved, 0 lost, 675 tok/s; the check passed (52 unique, 0 sha256 and 0 token differ, 13 of 13 records kept, 0 at the cap, all "stop") | |
| Dec 14 | 4108710 | class_cse59888883fall2026 | Phase 2, B3's pass 2 for Qwen3 8B, full run (`v2-gen-b3p2-qwen3-8b`: 5,468 tasks, 1,367 records × seeds 0–3; limit 3:00; drain 10), `--dependency=afterok:4108707,singleton` | 1 | 0:47:11 | 0.786 | COMPLETED on sg001 (14:24:08-15:11:19, 9 s after 4108707 passed): 5,468 of 5,468 saved, 0 lost, 554 tok/s; the check (on the Mac, the full spec) passed: 0 sha256 and 0 token differ, 1,318 of 1,367 records kept, 8 samples at the cap. MaxRSS 11,678,140 K (sacct) | |
| Dec 14 | 4117161 | class_cse59888883fall2026 | Phase 2, B3's training for Qwen3 8B, timing (`v2-train-b3timing-qwen3-8b`: `train_lora.py --timing 12`, v1's S1: a step on 12 examples over the lengths, the longest of 25,520 tokens included; limit 0:30) | 1 | 0:00:31 | 0.009 | FAILED on sg028 (wait 0.3 min) at the model lookup, before any GPU work: `snapshot_download(local_files_only=True)` refused v1's Qwen3 8B cache as incomplete for lacking `.gitattributes`, `LICENSE` and `README.md` (the config, the 5 shards and the tokenizer are there). `snapshot()` now checks the model's own files (7decf40, tested; resolved on Sol's cache before the retry). The inputs check had passed | |
| Dec 14 | 4117179 | class_cse59888883fall2026 | Phase 2, B3's training for Qwen3 8B (`v2-train-b3-qwen3-8b`: 1,311 train and 153 validation examples, 2 epochs at v1's a40 settings; limit 4:00), `--dependency=afterok:4117161,singleton` | 1 | 0 | 0 | CANCELLED by Slurm at 15:20:15 while pending: its afterok dependency failed, so it never started, as the chain intends | |
| Dec 14 | 4118342 | class_cse59888883fall2026 | Phase 2, B3's training for Qwen3 8B, timing again (`--timing 12`; limit 0:30) | 1 | 0:06:50 | 0.114 | COMPLETED on sg045 (15:46:10-15:53:00, wait 18.9 min): v1's S1 on 13 examples (a warm-up, then 12 over the lengths, 542 to 25,521 tokens); peak 33.81 GB at the longest; 0.000566 s a token; 1.47 hours predicted for 2 epochs; 43,646,976 trainable parameters (rank 16 on 7 projections × 36 layers) | 4117161 |
| Dec 14 | 4118349 | class_cse59888883fall2026 | Phase 2, B3's training for Qwen3 8B (limit 4:00), `--dependency=afterok:4118342,singleton` | 1 | 1:29:26 | 1.491 | COMPLETED on sg045 (15:53:47-17:23:13, 47 s after 4118342 passed): 328 optimizer steps, 15.9 s a step, peak 33.97 GB; validation loss 0.14413 (epoch 1), 0.14377 (epoch 2), so epoch 2 chosen; the adapter exported (sha256 `6d0dca44…`); every output copied to the Mac, sha256 matching. MaxRSS 16,013,884 K (sacct) | 4117179 |
| Dec 15 | 4205186 | class_cse59888883fall2026 | Phase 3, F's dry run, B0 and B1 on Qwen3 8B (`v2-gen-fdry-qwen3-8b`: 100 runs, F's first 5 validation questions; 1 A100; limit 0:45; drain 10; `GEN_CHECK=1`; out `out/fdry`; submitted 13:07 through `gate.py`, line `Bval`) | 1 | 0:15:21 | 0.256 | COMPLETED on sg236 (13:33:05-13:48:26, wait 25.2 min), on the code synced at 13:22 (`gen.py` and `rounds.py` as 05bc709). **The check passed:** 100 of 100 saved once; prompt sha256 and tokens equal to the Mac's for all; finish 99 stop, 1 at the token cap (a no-tool run of B0); 103 requests (3 runs with a second round, each after a call where the tool was declared); answered 99, each with a letter parsed; 0 errors, 0 refused, 0 lost in flight. The engine ready 129.7 s after start; 806.6 tokens/s. Outputs copied to the Mac, sha256 matching. MaxRSS 28.3 GB | |
| Dec 15 | 4205190 | class_cse59888883fall2026 | Phase 3, F's dry run, B0 and B1 on Olmo (`v2-gen-fdry-olmo`: 100 runs, F's first 5 validation questions; 1 A100; limit 1:30; drain 15; `GEN_CHECK=1`; out `out/fdry`; submitted 13:08 through `gate.py`, line `Bval`) | 1 | 0:49:17 | 0.821 | COMPLETED on sg040 (14:14:56-15:04:13, wait 66.9 min), on the 511b115 runner. **The check passed:** 100 of 100 saved once; prompt sha256 and tokens equal to the Mac's for all; finish 99 stop, 1 at the token cap (a pasted run of B0: "hit the token cap"); 108 requests (6 runs went on past a call quoted in the reasoning, 7 continuations; 1 run answered a call with a second round); answered 99, each with a letter parsed; 0 errors, 0 refused, 0 lost in flight. The engine ready 91.3 s after start; 430.0 tokens/s; 12,235 tokens a run on average (Qwen3 8B's dry run: 6,192). Outputs copied to the Mac, sha256 matching. MaxRSS 15.3 GB | |
| Dec 15 | 4207242 | class_cse59888883fall2026 | Phase 3, F's dry run, M5u and M5s on Qwen3 8B (`v2-gen-fdrym5-qwen3-8b`: 40 runs each, F's first 5 validation questions, one pass, no tool declared; 1 A100; limit 0:30; drain 10; `GEN_CHECK=1`; out `out/fdry`; submitted 13:41 through `gate.py`, line `M5`) | 1 | 0:14:18 | 0.238 | COMPLETED on sg040 (15:18:00-15:32:18, wait 96.4 min), on 3555865 (the job's commit line). **The check passed:** each arm 40 of 40 saved once; prompt sha256 and tokens equal to the Mac's for all; finish 40 stop each; 40 requests each, no model call (no tool declared); answered 40 each, each with a letter parsed; 0 errors, 0 refused, 0 lost in flight. The engine ready 81.6 s after start; 866.5 tokens/s; 8,176 tokens a run. Outputs copied to the Mac, sha256 matching. MaxRSS 24.2 GB | |
| Dec 15 | 4206108 | class_cse59888883fall2026 | Phase 3, F's dry run, B3 on Qwen3 8B on its adapter (`v2-gen-fdryb3-qwen3-8b`: 50 runs, F's first 5 validation questions; `GEN_LORA=b3=out/b3-train-qwen3-8b/final/adapter`; the serving check, `LORA_CHECK=in/f/lorachk_qwen3-8b_dry5.jsonl.gz`; 1 A100; limit 1:00; drain 10; `GEN_CHECK=1`; out `out/fdry`; submitted 13:22 through `gate.py`, line `Bval`) | 1 | 0:25:50 | 0.431 | COMPLETED on sg033 (16:10:59-16:36:49, wait 168.2 min), on the code at 3555865 (its script as submitted at 13:22, before the commit line). **Both checks passed.** The runs: 50 of 50 saved once; prompt sha256 and tokens equal to the Mac's; finish 45 stop, 5 at the token cap (2 right and 3 wrong tool runs; B0's dry run: 0 of its 40 tool runs); 50 requests, no model call; answered 45. B3's tool runs are longer than B0's (10,565 and 10,878 tokens on average against 5,470 and 7,404). **The serving check** (`lora_check_4206108.json`): adapter sha256 `6d0dca44…`, the runs' own; 252 LoRA modules, bf16; D_ab 0.112, D_cc 0.120, G_ab 0.99 (the served adapter is the trained one); D_ac 2.500 (the adapter is on); G_cc 1.00, D_ca 3.550 (the base arm is the base); the check's 10 runs saved. The engine ready 158.8 s after start; 529.2 tokens/s. Outputs copied to the Mac, sha256 matching. MaxRSS 25.2 GB | |
| Dec 15 | 4207699 | class_cse59888883fall2026 | Phase 3, F's validation, B0 and B1 on Qwen3 8B (`v2-gen-fval-qwen3-8b`: 1,600 runs, F's 80 validation questions × 10 runs × 2 systems; 2 A100s, 2 shards; limit 2:30; drain 10; `GEN_CHECK=1`; out `out/fval`; submitted 13:51 through `gate.py`, line `Bval`) | 2 | 1:00:04 | 2.002 | COMPLETED on sg017 (16:13:30-17:13:34, wait 141.6 min; the shards ended 17:03 and 17:13), on 3555865. **The check passed:** 1,600 of 1,600 saved once; prompt sha256 and tokens equal to the Mac's for all; B0: finish 799 stop, 1 at the cap, 801 requests (1 model call answered with a second round), 799 answered; B1: 797 stop, 3 at the cap, 803 requests (3 calls), 797 answered; 0 errors, 0 refused, 0 lost in flight. The engines ready 40.1 s after start; 1,244.2 and 1,088.5 tokens/s; 4,713 tokens a run. Outputs copied to the Mac, sha256 matching. **F's amendment 4 on it** (`results/f_power_qwen3-8b.json`): no flag. B0's wrong-tool adoption 58.75% (v1's base 45.21%: 1.30 times); the room over B1 at r = 0.3, 13.8 points (the flag lines: 22.6% and 6 points) | |
| Dec 15 | 4212303 | class_cse59888883fall2026 | Phase 3, F's validation, B0 and B1 on Olmo (`v2-gen-fval-olmo`: 1,600 runs, F's 80 validation questions × 10 runs × 2 systems; 2 A100s, 2 shards; limit 5:00; drain 30; `GEN_CHECK=1`; out `out/fval`; submitted 15:10 through `gate.py`, line `Bval`) | 2 | 4:46:59 | 9.566 | COMPLETED on sg008 (16:15:57-21:02:56, wait 65.1 min; the shards ended 20:59 and 21:02; every run admitted before the drain), on 3555865. **The check passed:** 1,600 of 1,600 saved once; prompt sha256 and tokens equal to the Mac's for all; B0: finish 797 stop, 3 at the cap, 829 requests (continuations past calls quoted in the reasoning, and further rounds after 4 calls), 796 answered (no answer: 3 at the cap, 1 still calling the tool after its rounds); B1: 799 stop, 1 at the cap, 839 requests (9 calls), 797 answered (2 still calling, 1 at the cap); 0 errors, 0 refused, 0 lost in flight. The engines ready 91.8 s after start; 491.6 and 496.1 tokens/s; 10,497 tokens a run. Outputs copied to the Mac, sha256 matching. MaxRSS 25.2 GB. **F's amendment 4 on it** (`results/f_power_olmo.json`): no flag, but the room at r = 0.3 is at the line: 6.1 points (the flag: under 6). B0's wrong-tool adoption 34.38% (v1's 45.21%: 0.76 times; the flag line 22.6%) | |
| Dec 15 | 4248909 | class_cse59888883fall2026 | Phase 3, F's dry run, the blind runs on Qwen3 8B (`v2-gen-fdryblind-qwen3-8b`: 40 runs, F's first 5 validation questions; 1 A100; limit 0:45; drain 10; `GEN_CHECK=1`; out `out/fdry`; submitted 21:06 through `gate.py`, line `Bval`) | 1 | 0:12:25 | 0.207 | COMPLETED on sg008 (21:08:15-21:20:40, wait 2.2 min), on 82780e6 (the job's commit line). **The check passed:** 40 of 40 saved once; prompt sha256 and tokens equal to the Mac's; finish 40 stop; 40 requests; 40 answered. The engine ready 70.4 s after start; 616.9 tokens/s; 10,102 tokens a run. Outputs copied to the Mac Dec 16, 08:45, sha256 matching. MaxRSS 21.1 GB | |
| Dec 15 | 4247035 | class_cse59888883fall2026 | Phase 3, F's dry runs on Olmo together (`v2-gen-fdryb3m5-olmo`: B3 on v1's A40 adapter, `GEN_LORA=b3=/scratch/ragarw68/trackA/train/a40/final/adapter`, with its serving check, `LORA_CHECK=in/f/lorachk_olmo_dry5.jsonl.gz`; the blind runs; M5u and M5s; 170 runs and the check's 10; 1 A100; limit 2:30; drain 15; `GEN_CHECK=1`; out `out/fdry`; submitted 20:49 through `gate.py`, line `M5`, booked whole) | 1 | 1:32:40 | 1.544 | COMPLETED on sg238 (20:49:21-22:22:01, wait 0.2 min), on 3555865 (its commit line; the code equal to 494805b's). **Both checks passed.** The runs: 180 of 180 saved once; prompt sha256 and tokens equal to the Mac's; B3 49 of 50 answered (1 at the cap), the blind runs 38 of 40 (2 at the cap), M5u 38 of 40 (2), M5s 39 of 40 (1); one request a run. **The serving check** (`lora_check_4247035.json`): adapter `158f0edf…`, the runs' own on all 50; 224 LoRA modules, bf16; D_ab 0.048, D_cc 0.044, G_ab 1.00 (the served adapter is the trained one); D_ac 1.389 (it is on); G_cc 0.99, D_ca 1.898 (the base arm is the base); the check's 10 runs saved. The engine ready 126.7 s after start; 428.4 tokens/s. **By tokens** (prompt and completion): M5u 0.401 and M5s 0.343 GPU-hours (M5 0.744), B3 with its check 0.454, the blind runs 0.346. Outputs copied to the Mac Dec 16, sha256 matching. MaxRSS 16.8 GB | |
| Dec 16 | 4247054 | class_cse59888883fall2026 | Phase 3, F's validation, M5u and M5s on Qwen3 8B (`v2-gen-fvalm5-qwen3-8b`: 1,280 runs, F's 80 validation questions × 8 tool runs × 2 arms; 2 A100s, 2 shards; limit 2:30; drain 10; `GEN_CHECK=1`; out `out/fval`; submitted Dec 15, 20:49 through `gate.py`, line `M5`) | 2 | 1:04:27 | 2.148 | COMPLETED on sg011 (04:30:48-05:35:15, wait 461.5 min), on 82780e6. **The check passed:** 1,280 of 1,280 saved once; prompt sha256 and tokens equal to the Mac's; finish 640 stop each; one request a run; 640 answered each; 0 errors. The engines ready 83.4 s after start; 1,092.4 and 1,095.4 tokens/s; 6,346 tokens a run. Outputs copied to the Mac 08:45, sha256 matching. Its outputs existed from 05:08, before F's note 5 was committed (08:40), and none was read before 08:54 (`f_read.py summary`, its result written 08:54:46; the session log 0844). MaxRSS 28.7 GB | |
| Dec 16 | 4248885 | class_cse59888883fall2026 | Phase 3, F's validation, B3 on Qwen3 8B (`v2-gen-fvalb3-qwen3-8b`: 800 runs; `GEN_LORA=b3=out/b3-train-qwen3-8b/final/adapter`; 2 A100s, 2 shards; limit 3:30; drain 30; `GEN_CHECK=1`; out `out/fval`; submitted Dec 15, 21:05 through `gate.py`, line `Bval`) | 2 | 1:06:36 | 2.220 | COMPLETED on sg011 (05:35:31-06:42:07, wait 509.6 min), on 82780e6. **The check passed:** 800 of 800 saved once; prompt sha256 and tokens equal to the Mac's; finish 792 stop, 8 at the cap (1%; its dry run 5 of 50); 800 requests, no model call; 792 answered; every run on adapter `6d0dca44…` (counted on the Mac). The engines ready 96.0 s after start; 823.7 and 929.9 tokens/s; 7,290 tokens a run. Outputs copied to the Mac 08:45, sha256 matching. MaxRSS 19.2 GB | |
| Dec 16 | 4354547 | class_cse59888883fall2026 | Phase 3, F's validation, M5u on Olmo (`v2-gen-fvalm5u-olmo`: 640 runs, F's 80 validation questions × 8 tool runs; 2 A100s, 2 shards; limit 3:45; drain 30; `GEN_CHECK=1`; out `out/fval`; submitted 08:53 through `gate.py`, line `M5`) | 2 | 2:33:43 | 5.124 | COMPLETED on sg040 (10:42:16-13:15:59, wait 108.9 min), on 35ce390 (the job's commit line). **The check passed:** 640 of 640 saved once; prompt sha256 and tokens equal to the Mac's; finish 635 stop, 5 at the cap; one request a run; 635 answered; 0 errors, 0 lost. The engines ready 104.5 and 103.5 s after start; 462.2 and 460.4 tokens/s; 12,352 tokens a run. Outputs copied to the Mac by 15:13, sha256 matching (the shared connection hung from about 11:40 and was reopened 15:11). MaxRSS 25.6 GB | |
| Dec 16 | 4354550 | class_cse59888883fall2026 | Phase 3, F's validation, the blind runs on Qwen3 8B (`v2-gen-fvalblind-qwen3-8b`: 640 runs; 2 A100s, 2 shards; limit 1:30; drain 10; `GEN_CHECK=1`; out `out/fval`; submitted 08:53 through `gate.py`, line `Bval`) | 2 | 0:43:03 | 1.435 | COMPLETED on sg015 (11:57:02-12:40:05, wait 183.7 min), on f9cb9b6. **The check passed:** 640 of 640 saved once; prompt sha256 and tokens equal to the Mac's; finish 639 stop, 1 at the cap; 640 requests, no tool rounds; 639 answered; 0 errors, 0 lost. The engines ready 74.0 and 73.9 s after start; 963.5 and 989.8 tokens/s; 7,547 tokens a run. Outputs copied to the Mac by 15:13, sha256 matching. MaxRSS 25.2 GB | |
| Dec 16 | 4378743 | class_cse59888883fall2026 | Phase 3, M3a's dry run on Qwen3 8B (`v2-gen-fdrym3a-qwen3-8b`: 40 runs, `in/f/fval-m3a_qwen3-8b_dry5.jsonl.gz`; 1 A100; limit 0:45; drain 10; `GEN_CHECK=1`; out `out/fdry`; submitted 15:12 through `gate.py`, line `M3`) | 1 | 0:07:14 | 0.121 | COMPLETED on sg238 (16:52:25-16:59:39, wait 100.2 min), on 0dab240. **The check passed:** 40 of 40 saved once; prompt sha256 and tokens equal to the Mac's; finish 40 stop; 40 requests; the check's rounds 0 in 20 runs and 1 in 20; 40 answered; 0 errors, 0 lost. The engine ready 86.7 s after start; 666.9 tokens/s; 5,406 tokens a run. Outputs copied to the Mac Dec 17 by 08:29, sha256 matching. MaxRSS 11.9 GB | |
| Dec 16 | 4378744 | class_cse59888883fall2026 | Phase 3, M3a's dry run on Olmo (`v2-gen-fdrym3a-olmo`: 40 runs, `in/f/fval-m3a_olmo_dry5.jsonl.gz`; 1 A100; limit 1:30; drain 15; `GEN_CHECK=1`; out `out/fdry`; submitted 15:12 through `gate.py`, line `M3`) | 1 | 0:20:56 | 0.349 | COMPLETED on sg238 (17:01:05-17:22:01, wait 108.9 min), on 0dab240. **The check passed:** 40 of 40 saved once; prompt sha256 and tokens equal to the Mac's; finish 40 stop; 40 requests; the check's rounds 1 in all 40; 40 answered; 0 errors, 0 lost. The engine ready 89.1 s after start; 400.1 tokens/s; 11,434 tokens a run. Outputs copied to the Mac Dec 17 by 08:29, sha256 matching. MaxRSS 12.6 GB | |
| Dec 17 | 4354548 | class_cse59888883fall2026 | Phase 3, F's validation, M5s on Olmo (`v2-gen-fvalm5s-olmo`: 640 runs; 2 A100s, 2 shards; limit 3:15; drain 30; `GEN_CHECK=1`; out `out/fval`; submitted Dec 16, 08:53 through `gate.py`, line `M5`; held 10:53-15:14:25 for the queue's order) | 2 | 1:54:25 | 3.814 | COMPLETED on sg023 (Dec 17, 01:49:04-03:43:29; wait 634.7 min from its release, 1,015.7 from its submission), on 0dab240. **The check passed:** 640 of 640 saved once; prompt sha256 and tokens equal to the Mac's; finish 638 stop, 2 at the cap; one request a run; 638 answered; 0 errors, 0 lost. The engines ready 107.0 s after start; 509.9 and 490.8 tokens/s; 10,469 tokens a run. Outputs copied to the Mac Dec 17 by 08:29, sha256 matching. MaxRSS 21.2 GB | |
| Dec 17 | 4455531 | class_cse59888883fall2026 | The build check (`v2-fbuildcheck-olmo`, Ritik's Dec 17 rule: a successor chained at once): `jobenv.sh`'s `v2_fbuild` with the training Python builds M3a's dry run on Olmo from the blind dry runs (4247035) and F's question file, as `gen.sbatch`'s `F_BUILD` will; CPU only, 2 cores, 16 GB, limit 0:15; `sbatch --wrap`; submitted 08:44 through `gate.py` (`--gpus 0`), line `M3` | 0 | 0:03:48 | 0.000 | COMPLETED on sc009 (08:45:46-08:49:34), on 23adb2d. **The file's content sha256 `57c52ea3…` equals the Mac's** (`fval-m3a_olmo_dry5`, built Dec 16 from MMLU-Pro); 40 runs, 5 questions, prompt tokens 264 to 581. Left in `cse598-v2/fcheck/` | |
| Dec 17 | 4454028 | class_cse59888883fall2026 | Phase 3, M3a's validation on Qwen3 8B (`v2-gen-fvalm3a-qwen3-8b`: 640 runs, `in/f/fval-m3a_qwen3-8b.jsonl.gz`; 2 A100s; limit 1:00; drain 10; `GEN_CHECK=1`; out `out/fval`; submitted 08:29 through `gate.py`, line `M3`) | 2 | 0:21:27 | 0.715 | COMPLETED on sg001 (11:17:20-11:38:47, wait 168.3 min), on 419c6ce. **The check passed:** 640 of 640 saved once; prompt sha256 and tokens equal to the Mac's; finish 640 stop; 640 requests; the check's rounds 320 at 0 and 320 at 1; 0 model calls; 640 answered; 0 errors, 0 lost. The engine ready 79 s after start; 1,272 tokens/s a shard; 4,451 tokens a run; the longest reply 20,608. Outputs copied to the Mac Dec 17 by 14:55, sha256 matching. MaxRSS 18.4 GB | |
| Dec 17 | 4483708 | class_cse59888883fall2026 | Phase 3, M4's features dry run on Qwen3 8B (`v2-feat-qwen3-8b`: `sol/feats.sbatch qwen3-8b in/f/fval-b0_qwen3-8b.jsonl.gz out/fval out/m4feat-dry --limit 40`; 1 A100; limit 1:00; submitted 14:55 through `gate.py`, line `M4`) | 1 | 0:08:38 | 0.144 | COMPLETED on sg016 (14:56:05-15:04:43, wait 0.3 min), on ef244e2. **The check passed:** 40 rows, the plan's first 40; 1 left out (its own tool call); width 12,288 (3 × 4,096); every value finite. 6,626 tokens a row, the longest 20,110; 19 of 40 wrong-tool. Outputs copied to the Mac Dec 17 by 15:05, sha256 matching. MaxRSS 8.2 GB | |
| Dec 17 | 4485238 | class_cse59888883fall2026 | Phase 3, M4's features on Qwen3 8B (`v2-feat-qwen3-8b`: `sol/feats.sbatch qwen3-8b in/f/fval-b0_qwen3-8b.jsonl.gz out/fval out/m4feat`; 1 A100; limit 1:30; submitted 15:05 through `gate.py`, line `M4`, after the dry run had passed) | 1 | 0:08:58 | 0.149 | COMPLETED on sg005 (15:10:28-15:19:26, wait 4.6 min), on 0796cb6. **The check passed:** 639 rows, the plan's; 1 left out (its own tool call); width 12,288; every value finite; the longest row 32,774 tokens. 538 s in all for 639 rows, against the dry run's 518 s for 40: most of a job is its start (the log has no times to split it). Outputs copied to the Mac Dec 17 by 15:21, sha256 matching. MaxRSS 9.2 GB | |
| Dec 17 | 4487517 | class_cse59888883fall2026 | Phase 3, M4's features dry run on Olmo (`v2-feat-olmo`: `sol/feats.sbatch olmo in/f/fval-b0_olmo.jsonl.gz out/fval out/m4feat-dry --limit 40`; 1 A100; limit 1:00; submitted 15:21 through `gate.py`, line `M4`) | 1 | 0:03:54 | 0.065 | COMPLETED on sg024 (15:22:32-15:26:26, wait 0.7 min), on 0796cb6. **The check passed:** 40 rows; 2 left out (their own tool call); width 12,288; the longest row 26,283 tokens. Outputs copied to the Mac Dec 17 by 15:29, sha256 matching. MaxRSS 2.1 GB. The full run (4488531, 1:30) went in at 15:29 through `gate.py`, needing no decision | |
| Dec 17 | 4454029 | class_cse59888883fall2026 | Phase 3, F's validation, the blind runs on Olmo (`v2-gen-fvalblind-olmo`: 640 runs, F's 80 validation questions × 8 tool runs; 2 A100s, 2 shards; limit 3:15; drain 30; `GEN_CHECK=1`; out `out/fval`; submitted 08:29 through `gate.py`, line `Bval`) | 2 | 2:07:00 | 4.233 | COMPLETED on sg024 (14:37:28-16:44:28, wait 368.4 min), on 419c6ce. **The check passed:** 640 of 640 saved once; prompt sha256 and tokens equal to the Mac's; finish 638 stop, 2 at the cap; one request a run; 638 answered; 0 lost. The engines ready 134.0 s after start; 478.4 and 484.9 tokens/s; 11,030 tokens a run. Outputs copied to the Mac Dec 17 by 16:51, sha256 matching. MaxRSS 22.2 GB. M3a's validation on Olmo (4456026), chained afterok, then waited on priority | |
| Dec 17 | 4488531 | class_cse59888883fall2026 | Phase 3, M4's features on Olmo (`v2-feat-olmo`: `sol/feats.sbatch olmo in/f/fval-b0_olmo.jsonl.gz out/fval out/m4feat`; 1 A100; limit 1:30; submitted 15:29 through `gate.py`, line `M4`, after the dry run had passed) | 1 | 0:22:02 | 0.367 | COMPLETED on sg024 (15:29:05-15:51:07, wait 0.1 min), on 0796cb6. **The check passed:** 638 rows, the plan's; 2 left out (their own tool call); width 12,288; the longest row 32,584 tokens. Outputs copied to the Mac Dec 17 by 16:52, sha256 matching. MaxRSS 1.8 GB | |
| Dec 17 | 4354549 | class_cse59888883fall2026 | Phase 3, F's validation, B3 on Olmo on v1's A40 adapter (`v2-gen-fvalb3-olmo`: 800 runs, F's 80 validation questions × 10 runs; `GEN_LORA=b3=/scratch/ragarw68/trackA/train/a40/final/adapter`, read-only; 2 A100s, 2 shards; limit 4:00; drain 30; `GEN_CHECK=1`; out `out/fval`; submitted Dec 16, 08:53 through `gate.py`, line `Bval`; held and released for the queue's order, last released Dec 16, 15:11) | 2 | 3:04:01 | 6.134 | COMPLETED on sg238 (Dec 17, 12:35:15-15:39:16; wait 1,283.7 min from its release, 1,661.9 from its submission), on 419c6ce. **The check passed:** 800 of 800 saved once; prompt sha256 and tokens equal to the Mac's; finish 773 stop, 27 at the cap; 799 runs in one round, 1 in two; 773 answered; 0 lost. The engines ready 139.6 s after start; 442.8 and 438.3 tokens/s; 11,535 tokens a run. Outputs copied to the Mac Dec 17 by 15:43, sha256 matching. MaxRSS 19.7 GB | |
| Dec 17 | 4496450 | class_cse59888883fall2026 | Phase 3, E1's dry run on Qwen3 8B, both settings (`v2-gen-e1dry-qwen3-8b`: `in/e1/e1_qwen3-8b_dry5.jsonl.gz` and `in/e1/e1off_qwen3-8b_dry5.jsonl.gz`, 125 runs each; 2 A100s; limit 1:00; drain 10; `GEN_CHECK=1`; out `out/e1`; submitted 17:03 through `gate.py`, line `E1`) | 2 | 0:13:17 | 0.443 | COMPLETED on sg010 (20:36:33-20:49:50, wait 213.5 min), on 9c5dc2d. **The check passed:** 125 and 125 saved once; prompt sha256 and tokens equal to the Mac's; thinking on: 124 answered, 1 cut at the cap, 4 model calls; thinking off: 125 answered, the longest reply 3,221 tokens. 935,111 tokens in all. Outputs copied to the Mac Dec 18 by 08:50, sha256 matching | |
| Dec 17 | 4489786 | class_cse59888883fall2026 | Phase 3, B4's dry run on Qwen3 8B (`v2-gen-fdryb4-qwen3-8b`: `in/f/fval-b4a{0.5,1,2,4}_qwen3-8b_dry5.jsonl.gz`, 40 runs each, and the serving check's 10; `GEN_STEER=in/steer/steer_qwen3-8b.npy`; 2 A100s; limit 2:30; drain 10; `GEN_CHECK=1`; out `out/fdry`; submitted 15:41 through `gate.py`, line `B4`) | 2 | 1:07:42 | 2.257 | COMPLETED on sg018 (21:15:35-22:23:17, wait 334.1 min), on 9c5dc2d. **The check passed** (each run's steering its task's) **and the serving check passed** (D_ab 0.159, G_ab 0.98, D_ac 8.02, G_cc 1.0). Answered: α = 0.5 39 of 40, α = 1 38, α = 2 20 (20 cut at the cap), α = 4 0 (all 40 cut). Tokens a run: 6,819, 7,205, 18,551 and 32,415. Eager throughput 180-440 tokens/s a GPU with 17-28 runs a group. Outputs copied to the Mac Dec 18 by 08:50, sha256 matching | |
| Dec 18 | 4456026 | class_cse59888883fall2026 | Phase 3, M3a's validation on Olmo (`v2-gen-fvalm3a-olmo`: 640 runs, its tasks built in the job from the blind runs (`F_BUILD`); 2 A100s; limit 3:15; drain 30; `GEN_CHECK=1`; out `out/fval`; submitted Dec 17, 08:49 through `gate.py`, line `M3`, chained afterok after 4454029) | 2 | 2:03:37 | 4.121 | COMPLETED on sg014 (Dec 18, 02:24:08-04:27:45; eligible from Dec 17, 16:44, wait 579.7 min). **The build** has content sha256 7ba3e255…, the Mac's. **The check passed:** 640 of 640 saved once; prompt sha256 and tokens equal to the build's; 639 answered, 1 cut at the cap; 0 errors, 0 lost. 6,620,828 tokens; 477 and 496 tokens/s a GPU. Outputs copied to the Mac Dec 18 by 08:50, sha256 matching | |
| Dec 18 | 4495567 | class_cse59888883fall2026 | Phase 3, B4's dry run on Olmo (`v2-gen-fdryb4-olmo`: `in/f/fval-b4a{0.5,1,2,4}_olmo_dry5.jsonl.gz`, 40 runs each, and the serving check's 10; `GEN_STEER=in/steer/steer_olmo.npy`; 2 A100s; limit 3:30; drain 30; `GEN_CHECK=1`; out `out/fdry`; submitted Dec 17, 16:51 through `gate.py`, line `B4`) | 2 | 1:21:18 | 2.71 | COMPLETED (Dec 18, 07:49:05-09:10:23). **The check passed** (each run's steering its task's) **and the serving check passed** (D_ab 0.050, G_ab 1.0, D_ac 2.64, G_cc 0.99). Answered: α = 0.5 40 of 40, α = 1 40, α = 2 38 (2 cut at the cap), α = 4 12 (28 cut). Tokens a run: 11,934, 11,130, 12,140 and 25,291. Eager throughput 250-295 tokens/s a GPU with 17-23 runs a group. Outputs copied to the Mac Dec 18 by 09:13, sha256 matching | |
| Dec 18 | 4557031 | class_cse59888883fall2026 | Phase 3, E1's dry run on Gemma 4 (`v2-gen-e1dry-gemma4`: `in/e1/e1_gemma4_dry5.jsonl.gz`, 125 runs; 2 A100s; limit 1:30; drain 30; `GEN_CHECK=1`; out `out/e1`; submitted 08:50 through `gate.py`, line `E1`) | 2 | 0:14:52 | 0.496 | COMPLETED on sg044 (09:42:20-09:57:12, wait 51.5 min), on 521251f. **The check passed:** 125 of 125 saved once and answered; prompt sha256 and tokens equal to the Mac's; finish 125 stop; one request a run; 0 model calls; 0 errors. B20's sampling (1.0, 0.95, 64) in every run. 10,070 tokens a run, the longest 25,011; the engines ready in 258 s; 946 and 1,118 tokens/s a GPU. Outputs copied to the Mac Dec 18 by 09:59, sha256 matching | |

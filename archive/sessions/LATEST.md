# Session log: research v2, every cache in cse598-v2, /dev/shm's memory, the login node, E1's resume, the startup rounds (2026-12-13 20:44 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-13](2026-12-13/DAILY_2026-12-13.md).
- **Previous log:** [1858](2026-12-13/2026-12-13_1858_A_research-v2-e1-full-startup.md).

## 0. Input: Ritik's instructions (20:44)

1. **Caches:** every sbatch sets `XDG_CACHE_HOME`, `TRITON_CACHE_DIR`, `HF_DATASETS_CACHE`, `VLLM_CACHE_ROOT` and
   `TORCHINDUCTOR_CACHE_DIR` inside `/scratch/ragarw68/cse598-v2/cache`, so no tool writes to `~/.cache` again; a test
   that every sbatch sets them; COMPUTE.md records which home-folder entries v2 created, left as they are.
2. **Memory:** a pack unpacked to `/dev/shm` counts against the job's memory, so about 10 GB more `--mem` for those
   jobs, and the job checks the free space before unpacking.
3. **The login node:** from now on only quick reads and small file operations there; anything heavier goes in a job,
   even if it waits for a slot. In the Sol rule in memory and in COMPUTE.md.
4. **E1's resume:** test once that a setting stopped mid-run (by PID) resumes from its saved replies without redoing
   or double-counting runs, and that the progress counts match afterwards. If the Mac ever can't stay up, propose E1
   on Sol as a dated amendment with its GPU-hour cost, and wait for his go.

Then: the startup rounds, the job shape, PLAN's compute from the measured rates.

## 1. Caches (20:50-21:00)

- **`research_v2/sol/jobenv.sh`** (new), sourced by every job script:
  - `v2_caches <root>` refuses a root outside `$V2/cache`;
  - it sets `XDG_CACHE_HOME`, `XDG_CONFIG_HOME`, `VLLM_CACHE_ROOT`, `VLLM_CONFIG_ROOT`, `TORCHINDUCTOR_CACHE_DIR`,
    `TRITON_CACHE_DIR`, `TRITON_HOME`, `TORCH_HOME`, `TORCH_EXTENSIONS_DIR`, `FLASHINFER_WORKSPACE_BASE`,
    `CUDA_CACHE_PATH`, `HF_DATASETS_CACHE` and `PIP_CACHE_DIR` under it;
  - it turns vLLM's usage reports off (`VLLM_NO_USAGE_STATS=1`, `DO_NOT_TRACK=1`) and writes no new bytecode
    (`PYTHONDONTWRITEBYTECODE=1`).
- **The names** are the ones Sol's installed packages read (`vllm/envs.py`, `triton/knobs.py`,
  `flashinfer/jit/env.py`, read on Sol). Three beyond the five asked for would otherwise have gone to the home folder:
  - FlashInfer's `FLASHINFER_WORKSPACE_BASE` (default: the home folder);
  - Triton's `TRITON_HOME`;
  - vLLM's `VLLM_CONFIG_ROOT`, where its usage reports go.
- **`bench.sbatch` and `startup.sbatch`** source it before any Python runs.
- **Tests** (`tests/test_research_v2_startup.py`):
  - every `sol/*.sbatch` sources it and calls `v2_caches` before its Python;
  - none sets one of these variables (or `HOME`) itself;
  - run in bash, every variable lands under the root, and a root outside is refused.
- **The home folder on Sol**, counted 20:50-20:57 by modification time (reads only), is in COMPUTE.md's table:
  - `~/.cache/vllm`: 16 new folders (8 in `torch_compile_cache/`, 8 in its `torch_aot_compile/`); no folder mixes
    older and Dec 13 files, so nothing older was changed. At 19:14 the count was 12; the benches' later settings
    added 4, and the benches (submitted before the fix) may add more until they end;
  - `~/.config/vllm/usage_stats.json`: 26 lines added (vLLM's usage report: hardware, settings, the model's
    architecture; no prompt or reply). vLLM also sends it to its server when the node can reach it; not checked;
  - `~/.cache/pip`: 5 small files from the trl install at 19:22. The 19:40 record said nothing was written outside
    `cse598-v2`; corrected;
  - `~/.cache/lmod`: 2 spider-cache files at 19:07 (Lmod itself; v2's scripts run no `module` command);
  - `~/.local/var/log/slurm`: Sol's own record of each ended job (5).
- **All left as they are.** v1's environment is counted by the first startup job (files changed since Dec 13).

## 2. Memory for `/dev/shm` (20:55)

- **`v2_unpack_base`** (in `jobenv.sh`):
  - `/tmp` when it has the pack plus 2 GB free;
  - else `/dev/shm`, only if it has the pack plus 2 GB free and `--mem` covers serving (64 GB, the benches') plus the
    pack plus 1 GB;
  - otherwise it refuses with the numbers.
- **`startup.sbatch`:** `--mem` 74 GB (it was 96); it passes `df`'s free space for both folders and
  `SLURM_MEM_PER_NODE`.
- **Tests:** the four cases, and that the startup job asks at least the bench's memory plus 10 GB.

## 3. The login node (20:58)

- **The rule** is in COMPUTE.md and the Sol rule in local memory: only `ls`, `cat`, `df`, `squeue`, `sacct`, a short
  stdlib read piped to `python3`, and syncing v2's code; anything heavier in a job.
- **Before it:** the pack (16 tars at once, 19:18-19:36) and the trl install ran there.
- **During this session:** the home-folder counts above included a find over `~/.local` that took about two minutes.
  Under the rule, a scan that size now goes in a job.

## 4. E1's resume test (20:48-21:00)

- **Found first:** each run is appended as its own gzip member. A hard stop in mid-write (power loss, a crash) could
  leave the last member cut short, and the next start would then fail on reading the file.
- **Fixed** in `e1_run.py`:
  - `saved()` reads member by member and leaves out a cut-short last member, with a note;
  - `--run` sets it aside (`<file>.cut-<time>`) and cuts the file back to its whole members before appending;
  - one process per setting (`hold`, a lock file).
- **Tests** with a fake chat:
  - a stop in mid-run (an exception after 20 requests), then a rerun: every run saved once, and none asked again;
  - a member cut at three places;
  - a second process for the same setting refused.
- **The live test:** the Instruct setting, stopped by PID.

  | Step | Time | Saved (lines = distinct runs; errors; cut bytes) | The log |
  |---|---|---|---|
  | before the stop | 20:48:53 | 127 = 127; 0; 0 | "125/3000" |
  | `kill -TERM 58867` (the process; its caffeinate 58869 ended with it) | 20:48:57 | 127 = 127; 0; 0 | |
  | restart (new code) | 20:49:09 | | "2873 runs to make (127 saved)" |
  | stopped again by PID (17698): the restart lacked the 19:35 launch's `HF_HUB_OFFLINE`, `HF_DATASETS_OFFLINE`, `TRANSFORMERS_OFFLINE` | 20:52:05 | 128 = 128; 0; 0 | |
  | restart, offline as at 19:35 (PID 20402, caffeinate 20404) | 20:52:13 | | "2872 runs to make (128 saved)" |
  | check | 21:02:26 | 141 = 141; 0; 0 | |
  | the progress line | 21:14:13 | 154 = 154; 0; 0 | "25/2872": 128 + 25 = 153 at that line, one more written since |

  - **Results:**
    - each start skipped exactly the saved runs (3,000 − 127, then 3,000 − 128);
    - every saved run appears once, and the progress count matches the file (saved = 128 + the runs counted);
    - no member was cut;
    - v1's slot locks (`flock`) were released by the kernel when the process ended.
  - **The run saved by the online restart** (line 128): its prompt count equals the offline count (345 = 345). Only
    two lock files changed in the local Hugging Face cache, so it used the same tokenizer and data.
  - The Thinking process (58866) ran on untouched.

## 5. The compute plan (21:00)

- **`research_v2/compute_plan.py`** (rebuilt by a subagent from PLAN's sources, reviewed here):
  - HF-engine lines keep their own planning rate (200 tokens/s), so a measured vLLM rate doesn't move them;
  - `from_bench` reads each model's fastest setting of a KV-cache dtype (auto by default; fp8 needs an amendment);
  - `--tokens` takes tokens a run.
- **Tests:** the three lines that don't reproduce from the docs (B4's grid +6.0, M3c +16.8, Phase 5's M3a −8.5) are
  strict expected failures. 27 pass, 4 xfail.
- **Commit:** `aa66298` (caches, memory, resume; 128 tests), pushed and synced to Sol (`V2_COMMIT`).

## 6. The bench read (21:10-21:17)

| Job | Ended | Settings saved | GPU-hours |
|---|---|---|---|
| 3975562 Qwen3 8B | 21:09, TIMEOUT at 2:30 | 64 in flight 965.3 tokens/s (7,388 a run), 128 in flight 925.0 (7,617) | 2.50 |
| 3975561 Olmo | 21:11, FAILED | 32 in flight 405.0 (14,850), 64 in flight 461.2 (11,587) | 2.54 |

- **Qwen3 8B at 256 in flight** reached 393 of 512 runs by the limit, at about 906 tokens/s by its progress line; not
  saved. Not rerun (about 1.5 GPU-hours): it was already below 64 and 128.
- **Olmo's fp8 KV cache failed at start.** With fp8, vLLM picks FlashInfer's attention kernels, which compile with
  `nvcc`; Sol's vLLM environment has none (the smoke jobs' first failure, in the sampler). Not measured. Using it would
  need a CUDA toolkit in the job, and an amendment (PLAN §4: it changes the generation settings).
- **PLAN §4** has a bench column (`compute_plan.py`, the rates above, tokens a run pooled over each model's bench runs:
  Olmo 12,675, Qwen3 8B 7,541):
  - per run: Olmo 0.0076 GPU-hours (plan 0.0085), Qwen3 8B 0.0022 (plan 0.0044);
  - **about 877 GPU-hours if every method passes** (range 840-947), against 951 planned and the 800 budget;
  - of the script's 871: vLLM generation 365 (Olmo 276), HF-engine generation 193 (a planning figure), fixed 313.
- **Under PLAN, the cut list applies after the validation verdicts, and only with Ritik's go.** The projection
  exceeding 800 is reported to him before Phase 2 starts.
- **The gate at 21:11** counted Olmo's live bench as 0 GPUs: squeue's `%b` prints N/A for a job submitted with `-G`.
  Rerun with the true numbers (1 job, 4.0 GPU-hours, 89 GPU-minutes), it passed. The helper and `gate.py`'s note now
  use `-O tres-per-job`.
- **Ledger:** 6.44 of 800 GPU-hours.
- **Commit:** `21f2334`, pushed.

## 7. The startup rounds (from 21:11)

- **Round 1, `base`:** 3988104, 21:11-21:29 (Qwen3 8B; the environment on /scratch; the shared caches in
  `cse598-v2/cache`, cold; 3 tasks). 1,056 s in all, 0.29 GPU-hours.
  - **Its startup took 1,003 s:**
    - imports 341;
    - prompts 6;
    - the engine 655 (its own imports, the weights, a cold compile).
  - **Each task took about 3 s** (2 prompts × 256 tokens).
  - **Tasks 2 and 3 differed from task 1** at temperature 0. `startup.py` had left vLLM's prefix caching on, its
    default, so they reused task 1's cached prompt. F's runs, the bench and v1 serve with it off, so from `packed` on
    the startup job does too, and "same as the first" tests (c) as F would use it.
  - **3 files in v1's environment are dated Dec 13** (`/scratch/ragarw68/envs/olmo-vllm`). The job printed only the
    count, so from `packed` on it names them.
  - **Commit:** `5b98758`, pushed and synced. Its message says 21:33; it was made at about 21:30, written before the
    clock was checked.
- **Rounds 1 and 2,** each job alone on Sol (Qwen3 8B, 1 GPU, 3 tasks; seconds from the job's start to the model
  served):

  | Job | Environment | Caches | Startup | Imports | The engine | Of which: weights, compile | Tasks the same as the first |
  |---|---|---|---|---|---|---|---|
  | `base` 3988104 | /scratch | shared, cold | 1,003 | 341 | 655 | 59, 105 | no (prefix caching on) |
  | `packed` 3990066 | unpacked to /tmp (12 s) | the job's own, cold | 225 | 6 | 206 | 106, 50 | yes, 3 of 3 |
  | `cache` 3990503 | /scratch | shared, warm | 972 | 524 | 440 | 56, 8.5 | yes |
  | `all` 3992575 | unpacked to /tmp (12 s) | shared, warm | **134.5** | 6 | 116 | 89, 1.2 | yes |

  - **(a), the packed environment, is the change that matters:**
    - imports drop from 341-524 s to 6;
    - the engine's own process starts in seconds, not minutes;
    - the shared filesystem's small-file waits were the startup.
  - **(b), the warm cache, saves the compile** (105 s to 1-8 s): small on /scratch, where waiting dominates; about
    50 s next to (a).
  - **(c), several tasks against one served model:** each task took about 3 s, and with prefix caching off, all gave
    the same greedy output as the first.
  - **What is left:** reading the weights from /scratch, 56-106 s.
  - **The nodes' /tmp had 333 GB free** (Slurm lists 4 GB), so the pack went to disk, not `/dev/shm`.
  - **v1's environment:** the 3 files dated Dec 13 are Python bytecode files from 19:27 and 19:51, written by the
    benches before `PYTHONDONTWRITEBYTECODE` (COMPUTE.md). Left as they are. None added since.
- **A 4-GPU job's start (`all4`, 3994020,** 4 engines from one unpacked environment, `--procs 4`; 4 GPUs, 32 CPUs,
  266 GB): submitted 22:09. Pending: "Nodes required for job are DOWN, DRAINED or reserved", no start time.
- **Peak host memory** (sacct MaxRSS): 12-21 GB a job, one engine each.
- **Commits:** `fd12b84` (`--procs`, shapes), pushed and synced.

## 8. The job shape (22:15)

- **`compute_plan.shape`:** under the QoS (2 jobs, 960 GPU-minutes), the GPUs at once and the share lost at each
  job's start and end.
- **The end of a job now costs more than its start (2.2 minutes).**
  - Olmo's runs get about 7 tokens/s each at 64 in flight: about 29 minutes for an average run, 76 at the cap.
  - Qwen3 8B's get about 15: 8 and 36 minutes.
  - A job ending at its limit loses its runs in flight: about 22 minutes of an engine's work for Olmo and 6 for
    Qwen3 8B, if each in-flight run is three quarters of an average run (an assumption, to be measured), and about
    half that if the job stops admitting runs before the limit (a drain).

  | Shape | GPUs at once | Olmo: lost, GPU-hours, wall hours (drain) | Qwen3 8B: the same |
  |---|---|---|---|
  | 4 GPUs × 2 h | 8 | 11.0%, 34, 39 | 4.5%, 4, 10 |
  | 2 GPUs × 4 h (or 4 × 4 h, one at a time) | 4 | 5.5%, 16, 73 | 2.2%, 2, 20 |
  | 1 GPU × 8 h | 2 | 2.8%, 8, 142 | 1.1%, 1, 39 |

# Session log: research v2, successors chained at once; M3a on Olmo builds its own tasks, chained afterok after the blind runs (2026-12-17 08:36 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-17](2026-12-17/DAILY_2026-12-17.md).
- **Previous log:** [0827](2026-12-17/2026-12-17_0827_A_research-v2-m3a-dry-runs-and-m5s-olmo-read-m3a-validation-in.md) (the
  overnight jobs read; M3a's validation on Qwen3 8B and the blind runs on Olmo in).

## 0. Input (by 08:36)

- Ritik's reply, pasted: "Yes: start caffeinate -i -w <watcher's PID>. I'll keep the Mac plugged in, lid open, VPN
  on."
- And: "whenever a job's successor needs no decision from you or me (a validation run after a passing dry run, the
  next chunk of a run, a blind pool feeding a planned task file), submit the successor right away, chained with
  --dependency=afterok on a job that checks itself before exiting (as B3 does). Keep within gate.py's caps, counting
  chained jobs as submitted. Only reads that pick an arm or give a verdict wait for a session. Continue from
  STATE.md."

## 1. caffeinate

- **08:36:16:** `caffeinate -i -w 93985` (the queue watcher's PID), as PID 8462. `pmset -g assertions` shows its
  PreventUserIdleSystemSleep "on behalf of Process ID 93985". It ends when the watcher does.
- It stops idle sleep only. A closed lid on battery, or a dropped VPN, still cuts the watcher off.

## 2. Which successors need no decision now

- `GEN_CHECK=1` makes `gen.sbatch` exit 1 when the check fails, so `afterok` is safe on F's jobs.
- **M3a on Olmo after the blind runs on Olmo (4454029):** a blind pool feeding a planned task file. This is the only
  one now.
- **Not chained, since each is a read:** M3a's verdict on Qwen3 8B (after 4454028), and Olmo's M5 verdict (after B3,
  4354549).
- **The obstacle:** M3a's tasks are built from the blind runs' parsed answers plus MMLU-Pro's question blocks and
  option counts. Sol's caches hold no MMLU-Pro (`/scratch/ragarw68/hf` has models only, and it is v1's, read-only).
  The build so far ran on the Mac.

## 3. A task file built in its own job (23adb2d; tests first)

- **`research_v2/f_questions.py`:** F's question file, the split's 80 question blocks and option counts from
  MMLU-Pro at v1's revision, written on the Mac. It refuses another revision or a missing question.
- **`f_tasks.py --questions-file FILE`** reads it in place of MMLU-Pro. Each summary now also gives `content_sha256`,
  the hash of the uncompressed runs, which is the same wherever they are written (the gzip header holds a time).
- **`jobenv.sh`'s `v2_fbuild <spec> <python>`** runs `f_tasks.py` with the spec's arguments (one a line). It fails on
  a missing spec, an empty spec, a missing Python, or a failed build.
- **`gen.sbatch`'s `F_BUILD=<spec>`** calls it with the training Python, after the caches are set and before the tasks
  are checked. The engines then render each prompt again and compare it with the build's, as for any task file.
- **Tests:** 11 new (5 for the question file, 3 for `f_tasks`, 2 for `v2_fbuild`, 1 for `gen.sbatch`). Each failed
  before its code. Six mutations were each caught. Research v2's suite: 345 passed, 4 xfailed, with hygiene and links.

## 4. The build checked, on the Mac and on Sol

- **On the Mac,** rebuilt from the question file:
  - M3a's Olmo dry file: content `57c52ea3…`, equal to the original's (built Dec 16 from MMLU-Pro);
  - M3a's Qwen3 8B validation file (640 runs): content `411507f4…`, equal to the original's.
- **On Sol, 4455531** (`v2-fbuildcheck-olmo`, CPU only, through `gate.py` with `--gpus 0`, `sbatch --wrap`), ran
  08:45:46-08:49:34 on sc009, exit 0. It built the same Olmo dry file from the blind dry runs (4247035) with the
  training Python: content `57c52ea3…`, the Mac's. 0 GPU-hours.
- The question file and both specs are on Sol in `in/f/`, sha256 matching.

## 5. Submitted, 08:50

- **4456026** `v2-gen-fvalm3a-olmo`, line `M3`: M3a's validation on Olmo, 2 A100s, 3:15, drain 30, `GEN_CHECK=1`.
  - `--dependency=afterok:4454029,singleton`, as `gate.py` printed with `--after 4454029 --ok`.
  - `F_BUILD=in/f/fval-m3a_olmo.build`, writing `in/f/fval-m3a_olmo.jsonl.gz` from `out/fval`'s blind runs.
  - squeue: Dependency, `afterok:4454029(unfulfilled)`.
- **Four v2 jobs live, none held.** squeue's estimates at 08:50: B3 17:20, M3a on Qwen3 8B 15:50, the blind runs on
  Olmo 20:05.
- **If 4454029 fails its check,** 4456026 stays pending and holds a place until a session cancels it.
- **Once 4454029's outputs are on the Mac,** the Mac rebuilds M3a's Olmo tasks and compares `content_sha256` with
  4456026's log.

## 6. Records

- STATE: the summary line, Running, Next on Sol, and the rule under Rules (Jobs).
- COMPUTE: the gate rule "successors chained at once", the M3 line, and 4455531's row.
- The ledger: 4455531 (0 GPUs, 228 s, 0.000); still 60.425.
- Memory: the Sol rule, with the chaining rule and `caffeinate`.

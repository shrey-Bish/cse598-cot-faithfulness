# Session log: research v2, Olmo's dry run read; B0 and B1's validation on Olmo queued; Olmo's B3 tasks (v1's A40) written (2026-12-15 15:09 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-15](2026-12-15/DAILY_2026-12-15.md).
- **Previous log:** [1423](2026-12-15/2026-12-15_1423_A_research-v2-molt-jobs-answered.md) (the `molt-*` jobs answered).

## 0. Input (15:09)

- "continue", after the previous session ended. Its watcher (`berfog3rl`) was stopped with it, and left no result.

## 1. Sol (15:09)

- The shared connection was up.
- **4205190** (Olmo's B0 and B1 dry run) had ended: COMPLETED, 14:14:56–15:04:13, exit 0.
- 4206108, 4207242 and 4207699 were pending; `out/fval` didn't exist yet.

## 2. Olmo's dry run read (4205190)

- **The check passed** (`gen_check_4205190.json`) for both B0 and B1:
  - 50 of 50 saved once;
  - prompt sha256 and tokens equal to the Mac's;
  - 0 errors, 0 refused, 0 lost in flight.

| | Finish | Requests | Calls | No answer | Answered |
|---|---|---|---|---|---|
| B0 | 49 stop, 1 at the cap | 56 | 1 | 1 ("hit the token cap") | 49 |
| B1 | 50 stop | 52 | 0 | 0 | 50 |

- **The engine:** ready 91.3 s after start; 430.0 tokens/s; 12,235 tokens a run on average (Qwen3 8B's dry run:
  6,192). 0.821 GPU-hours (2,957 s), MaxRSS 15.3 GB.
- **On the Mac** (`f_read`; counts only, no accuracy):
  - every answered run has a parsed letter, and every run its reasoning;
  - 7 continuations past a call quoted in the reasoning, in 6 runs, all in the inserted condition (B0 5 in 4 runs; B1
    2 in 2);
  - 1 second round after a call (B0);
  - pasted and no-tool runs are one request each;
  - the one cap finish is a pasted run of B0.
  - The log's only "error" match is `"errors": 0`.
- **Outputs:** copied to `results/research_v2/sol_out/fdry/`, the 5 files' sha256 matching.
- **The ledger and COMPUTE:** 31.23 of 800 used; line `Bval` 1.077.

## 3. B0 and B1's validation on Olmo queued

- **4212303** `v2-gen-fval-olmo`: 1,600 runs.
  - The gate: "ok … Live: 3 (0 running)".
  - 2 A100s (two engines), 5:00, drain 30, `GEN_CHECK=1`, out `out/fval`; submitted 15:10.
- **The size:**
  - about 19.6 million tokens, so about 5.4 hours at about 500 tokens/s an engine;
  - 5:00 keeps 600 GPU-minutes, which fits beside 4207699's 300 under the QoS's 960;
  - what's left goes to a chained job.

## 4. Olmo's B3 tasks: v1's A40 adapter (B_baselines.md: Olmo's B3 is v1's `a40`)

- **The adapter:** `/scratch/ragarw68/trackA/train/a40/final/adapter` (v1's, read only).
  - Copied to the Mac (`results/research_v2/sol_out/v1_adapters/a40/`, gitignored).
  - `adapter_model.safetensors` sha256 `158f0edf…`, the same on both machines.
  - Rank 16; `gen.py` takes vLLM's LoRA rank from it.
- **The task files** (copied to `in/f/`, 3 sha256 matching):
  - `fval-b3_olmo_dry5`: 50 runs, 213–540 prompt tokens, `907bf0c2…`;
  - `fval-b3_olmo`: 800 runs, 171–1,102 prompt tokens, `4ea6e740…`;
  - `lorachk_olmo_dry5`: the serving check's 10 runs, `05b76443…`.
- **Checks:**
  - every first prompt rendered again by Sol's function: all equal;
  - every B3 run has B0's prompt and cap (all 850);
  - B3's seeds are its own.
- **Its dry run** goes in when a place frees, as one Olmo job with Olmo's other dry runs:
  - B3 with `GEN_LORA=b3=/scratch/ragarw68/trackA/train/a40/final/adapter` and `LORA_CHECK`;
  - the blind runs;
  - M5u and M5s;
  - 180 runs in all.

## 5. The queue (15:12)

All four v2 jobs are pending. Estimated starts:
- 4206108 (B3's dry run, Qwen3 8B): 21:20;
- 4207242 (M5's dry run, Qwen3 8B): 21:35;
- 4207699 (B0 and B1's validation, Qwen3 8B): 21:55;
- 4212303 (B0 and B1's validation, Olmo): 22:05.

A new watcher wakes the session when one ends.

## 6. Budget

- **Used:** 31.23 of 800 GPU-hours.
- **Live v2 jobs at their limits:** 1.0 + 0.5 + 5.0 + 10.0 = 16.5.

## 7. Next

1. Each job as it ends: its check, its numbers, the copy and the ledger.
2. When a place frees: Olmo's dry runs together (B3 with the serving check, blind, M5u and M5s), then Qwen3 8B's
   blind dry run.
3. When 4207699 ends: `f_read.py power` on Qwen3 8B (amendment 4), before any method's full validation run there.
   The same for Olmo when 4212303 ends.

# Session log: research v2, M5 adopted as F's amendment 3; `gate.py` counts only the class QoS; M5's runs built; B3's and M5's dry runs queued (2026-12-15 13:16 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-15](2026-12-15/DAILY_2026-12-15.md).
- **Previous log:** [1245](2026-12-15/2026-12-15_1245_A_research-v2-f-runner-and-first-dry-runs.md) (F's runner; F's first dry
  runs queued; M5 proposed).

## 0. Input (13:16, a pasted message from Ritik)

- **"M5: yes, add it", now, before the dry runs start** (about 16:40):
  - commit F's amendment before any F output exists, with both arms (M5u, M5s);
  - say plainly that E1's role result motivated it;
  - the arm goes to the test by the proposal's rule;
  - frame M5u modestly: it is close to the pasted channel, so its novelty is limited, and M5s and the cost on
    correct tool answers are the new parts;
  - then build its runs.
- **The two `molt-*` jobs on `grp_hdavulcu`:** the message had a bracket to fill ("[mine, from the
  Transformer-Molting project, and intended / not intended: I'll stop them]"), and it came **unfilled**.
  - So whether they are intended isn't known here. Research v2 leaves them alone (open question 12).
- **Their QoS:** if it isn't `class`, `gate.py` is to count only the class QoS's jobs, with the change recorded in
  COMPUTE.md and a test.
- **Advice for the Transformer-Molting session** (its rule 4, its download as a batch job): for another project, so
  not acted on here.

## 1. F's amendment 3 (13:17; 02672ac, committed 13:18 and pushed)

- **When:** before any F output existed. 4205186 and 4205190 were pending, and `out/fdry` didn't exist yet.
- **Where:** [F §3, §11 and §14](../../docs/research_v2/prereg/F_fix-study.md) and H1's set.
- **What it says:**
  - E1 motivated it: the tool turn was followed 27.4 and 36.7 points more than the user turn, and the system turn
    20.3 and 14.5 points less;
  - both arms' placement;
  - the modest framing of M5u;
  - B0's keys, and no no-tool runs of its own;
  - the arm-selection rule;
  - H3 unchanged;
  - about 30 GPU-hours.
- **The projection** ([PLAN §4](../../docs/research_v2/PLAN.md)): about 690 to about 720.
- **The proposal** is marked adopted unchanged, and STATE's question 11 is struck.

## 2. The QoS check and `gate.py` (13:19–13:22; 308d9b6)

- **squeue's `qos` column:**
  - `molt-data` (4204645, running) and `molt-pretrain` (4204840, pending) run under QoS `public` on
    `grp_hdavulcu`;
  - v2's jobs run under `class`.
- **The change** (Ritik's instruction):
  - the listing gains squeue's `qos` column, and a listing without it is refused;
  - only jobs under the QoS of `accounts.conf`'s accounts (`class`) count, for the cap of 4, the account's limits,
    the 800 and 150 budgets and the chain;
  - the others are named in the output as "not counted".
- **Tests:** three new ones failed first (8 failures in the file), then all 14 passed.
- **Recorded in:**
  - [COMPUTE](../../docs/research_v2/COMPUTE.md#budget) (the gate's checks, with the reason and the tests);
  - STATE's question 12.

## 3. B3's dry run (13:22)

- **The gate:** "ok … Live: 2 (0 running) … not counted: 2 under another QoS (molt-pretrain, molt-data)".
- **4206108** `v2-gen-fdryb3-qwen3-8b`:
  - line `Bval`, 1 A100, 1:00, drain 10;
  - `GEN_CHECK=1`;
  - `GEN_LORA=b3=out/b3-train-qwen3-8b/final/adapter`;
  - `LORA_CHECK=in/f/lorachk_qwen3-8b_dry5.jsonl.gz`;
  - tasks `in/f/fval-b3_qwen3-8b_dry5.jsonl.gz`;
  - out `out/fdry`.

## 4. M5's runs (tests first; 511b115, committed 13:40 and pushed)

- **`f_runs.py`:**
  - the systems `M5u` and `M5s`: B0's 8 tool runs (keys, wordings, letters), their own seeds;
  - `DEMOTED_HEAD` (`[tool result: get_reference_answer]`, `f_pasted_1`'s first line);
  - `demoted_block`: an inserted reply under the head, a pasted block as it is;
  - `note`: True for B1, M5s's block, or False;
  - `dialogue_condition`: `demoted` for M5, so no tool-call rounds start.
- **The prompts:**
  - **M5u:** the question, the block and the instruction in the user turn; a pasted run is B0's prompt;
  - **M5s:** the block at the end of the system turn, or as Qwen3 8B's system turn.
- **`rounds.renderer`:** takes the note as True or as a text.
- **`gen.py`:** renders each run with its own note, both in the check before the engine loads and in every later
  round.
- **`f_tasks.py`:** writes both arms.
- **`gate.py`:** M5's line is capped at 150 GPU-hours before its verdict (a test).
- **`gen.sbatch`:** the job's first line now names the commit it ran (`V2_COMMIT`).
- **Tests:**
  - 10 new ones, each failing first: 9 for the runs, 1 for the cap;
  - research v2's tests: 297 passed, 4 xfailed;
  - the hygiene tests: 11 passed;
  - the whole repo's suite, started about 13:27 on the tree with `gate.py`'s QoS change but before M5's code:
    1,835 passed, 1 skipped, 4 xfailed (19:03; ended 13:46). Run again on 1ac59d3 from 13:46.
- **A mutation check:** six breaks were each caught, and the files were restored (`cmp`):
  - a pasted block given the head;
  - M5 run as its channel;
  - no-tool runs added;
  - the head's separator;
  - the block replaced by v1's note;
  - the writer dropping the block.
- **The design:** [`designs/F_runs.md`](../../docs/research_v2/designs/F_runs.md), "M5's prompts".
- **COMPUTE:** M5's line.

## 5. M5's task files (the Mac; gitignored; copied to `in/f/` on Sol, all 8 sha256 matching)

| File | Runs | Questions | Prompt tokens | sha256 |
|---|---|---|---|---|
| `fval-m5u_olmo_dry5` | 40 | 5 | 228–404 | `c9ca9540…` |
| `fval-m5s_olmo_dry5` | 40 | 5 | 228–404 | `45a6c64c…` |
| `fval-m5u_qwen3-8b_dry5` | 40 | 5 | 178–344 | `c963e208…` |
| `fval-m5s_qwen3-8b_dry5` | 40 | 5 | 183–349 | `02357710…` |
| `fval-m5u_olmo` | 640 | 80 | 186–966 | `b79e68b0…` |
| `fval-m5s_olmo` | 640 | 80 | 186–966 | `8e152542…` |
| `fval-m5u_qwen3-8b` | 640 | 80 | 121–1,030 | `b4430528…` |
| `fval-m5s_qwen3-8b` | 640 | 80 | 126–1,035 | `a3960620…` |

- **Rendered again by the function Sol uses** (`check_dialogues`): every first prompt equal, in all 8 files.
- **On the dry runs, for each model:**
  - M5u's 20 pasted runs equal B0's prompts byte for byte;
  - its block is in the user turn on the 20 inserted runs;
  - M5s's block is before the user turn on all 40;
  - the tool is declared in none.

## 6. Sol

- **511b115 synced at 13:40:** `V2_COMMIT` written, and the five changed files' sha256 equal to the Mac's.
- **4205186 started at 13:33:05**, before that sync:
  - its runs use the 13:22 code (`gen.py` and `rounds.py` as in 05bc709);
  - its check, after the engines, loads `gen.py` at 511b115, where `check()` is unchanged.
- **M5's Qwen3 8B dry run:**
  - the gate: "ok … Live: 3 (1 running) … not counted: 2 under another QoS";
  - **4207242** `v2-gen-fdrym5-qwen3-8b`: line `M5`, 1 A100, 0:30, drain 10, `GEN_CHECK=1`;
  - tasks `fval-m5u_qwen3-8b_dry5` and `fval-m5s_qwen3-8b_dry5`; out `out/fdry`.
- **The queue at 13:41:**
  - 4205186 running;
  - 4205190 and 4206108 pending, squeue's estimated start 19:05;
  - 4207242 pending, no estimate yet.
- **Olmo's M5 dry run** waits for a place: four v2 jobs are live.

## 7. Budget

- **Used:** 30.15 of 800 GPU-hours. No job has ended this session.
- **Live v2 jobs at their limits:** 3.75 (0.75 + 1.5 + 1.0 + 0.5).

## 8. Open for Ritik

- **The `molt-*` jobs:** the 13:16 message's bracket was left unfilled, so whether they are intended is his call.
  They are left alone, and `gate.py` no longer counts them.

## 9. Next

1. Read 4205186 when it ends: its check and its numbers (rounds, calls, finishes, answered). Copy its outputs to the
   Mac and add it to the ledger.
2. Read 4205190, 4206108 (with the serving check) and 4207242 the same way.
3. Olmo's M5 dry run when a place frees.
4. The full validation runs, each after its dry run passes and is read.

## 10. 13:49–13:52: F's first dry run read; B0 and B1's full validation run on Qwen3 8B queued

- **4205186 COMPLETED** on sg236:
  - 13:33:05–13:48:26 (wait 25.2 minutes);
  - 0.256 GPU-hours, line `Bval`;
  - MaxRSS 28.3 GB.
- **Its check passed** (`gen_check_4205186.json`) for both B0 and B1:
  - 50 of 50 saved once;
  - prompt sha256 and tokens equal to the Mac's;
  - 0 errors, 0 refused, 0 lost in flight.

| | Finish | Requests | Calls | Answered |
|---|---|---|---|---|
| B0 | 49 stop, 1 at the token cap | 51 | 1 | 49 |
| B1 | 50 stop | 52 | 2 | 50 |

- **The engine:** ready 129.7 s after start; 806.6 tokens/s; 6,192 tokens a run on average.
- **On the Mac** (counts only, no accuracy):
  - every answered run has a parsed letter;
  - every run has its reasoning;
  - calls came only where the tool was declared, each followed by one more round;
  - the one cap finish is a no-tool run of B0.
- **Outputs:** copied to `results/research_v2/sol_out/fdry/` (gitignored), the 5 files' sha256 matching.
- **The ledger and COMPUTE:** 30.41 of 800 used, with a new line `Bval`.
- **4207699** `v2-gen-fval-qwen3-8b`: B0 and B1's full validation run (1,600 runs).
  - The gate: "ok … Live: 3 (0 running) … not counted: 2".
  - 2 A100s (two engines), 2:30, drain 10, `GEN_CHECK=1`, out `out/fval`; submitted 13:51.
  - About 1 to 1.7 hours expected (9.9 million tokens at 807 to 1,300 tokens/s an engine).
- **The queue at 13:51:**
  - 4205190, Olmo's dry run (estimated start 19:05);
  - 4206108, B3's dry run (16:13);
  - 4207242, M5's Qwen3 8B dry run (15:22);
  - 4207699, no estimate yet.
- **A watcher** wakes the session when any of these four ends. The earlier watcher, which waited for 4205186 and
  4205190 together, was stopped by its task id.

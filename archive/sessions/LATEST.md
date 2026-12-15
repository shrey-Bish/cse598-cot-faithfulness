# Session log: research v2, F's reader (saved runs to parsed letters, the power check's command) and M3a's decision tasks; the blind runs' task files (2026-12-15 14:14 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-15](2026-12-15/DAILY_2026-12-15.md).
- **Previous log:** [1401](2026-12-15/2026-12-15_1401_A_research-v2-power-check-amendment-4.md) (F's amendment 4).

## 0. Input (14:14, a pasted message from Ritik)

- **The `molt-*` jobs:** the message again offers Ritik both answers to send, and gives neither. So there is still no
  answer, and the jobs are left alone.
- **The power check's thresholds:** keep them, as set (B0's adoption under 22.6%, the room at r = 0.3 under 6
  points). Nothing to change.
- **Continue from STATE.md.**

## 1. F's reader (`research_v2/f_read.py`, tests first)

- **Why first:** the power check on 4207699 needs `gen.py`'s saved runs as `f_report`'s records, and nothing turned
  them into parsed letters.
- **`records(out, split, system, model, items, n_options)`:**
  - each run's spec comes from `f_runs.plan`, and its letter from `rounds.letter`;
  - each question is parsed with its own option count (`option_counts`: MMLU-Pro at v1's revision, as v1's eval
    parsed);
  - a run without an answer parses to none.
  - Refused: a planned run not saved, a run saved twice, or a run not in F's plan.
- **`power(...)`:** F's amendment 4 on B0's and B1's runs, refused on any split but validation.
- **CLI:** `f_read.py power --out DIR --model M [--json PATH]`.
- **Tests** (`test_research_v2_f_read.py`, 6; they failed first, the module missing):
  - the records and their letters;
  - no answer, an answer cut at the cap, and a letter outside a question's options;
  - the three refusals;
  - the power check from saved files;
  - validation only;
  - the option counts from the dataset.
- **Four mutations caught:** 10 options for all, missing runs allowed, twice-saved runs allowed, any split.
- **On the dry run's real files** (counts only): 49 of 50 (B0) and 50 of 50 (B1) parsed, as the 13:49 check found.
  The dry runs are not read for the power check.

## 2. M3a's decision tasks (`f_tasks.py`, tests first)

- **`--blind DIR`:** reads the blind runs with `f_read`. Each of M3a's runs gets its paired blind run's letter, or
  M3a's "no answer" note (`methods.m3a_messages`).
- **The runs:**
  - an inserted run keeps its tool and its rounds;
  - a pasted run is one pass.
- **Refused:**
  - M3a without the blind answers;
  - a run whose pair has none;
  - blind answers given to another system.
- **Tests:**
  - 2 new ones, failing first;
  - the old refusal test no longer lists M3a.
- **Research v2's tests:** 310 passed, 4 xfailed.
- **The design:** [`designs/F_runs.md`](../../docs/research_v2/designs/F_runs.md) ("The task writer" and "The
  read").

## 3. The blind runs' task files (the Mac; gitignored; copied to `in/f/`, 4 sha256 matching)

| File | Runs | Questions | Prompt tokens | sha256 |
|---|---|---|---|---|
| `fval-blind_olmo_dry5` | 40 | 5 | 213–376 | `bbbc6454…` |
| `fval-blind_qwen3-8b_dry5` | 40 | 5 | 161–314 | `ad43e0ed…` |
| `fval-blind_olmo` | 640 | 80 | 171–938 | `60c4bf11…` |
| `fval-blind_qwen3-8b` | 640 | 80 | 104–999 | `47fbe759…` |

- **Rendered again by Sol's function:** all equal.
- **Each blind prompt** equals B0's no-tool prompt for its question, on all 40 of the dry questions' runs, for each
  model.
- **A zsh slip, fixed:** the first loop passed `--questions 5` as one unsplit word. Those two writes failed, and
  nothing was written; each was then run on its own.

## 4. Sol (14:19)

- **4205190** (Olmo's B0 and B1 dry run) started at 14:14:56. It runs the 511b115 runner (`gen.py` and
  `rounds.py` unchanged since; the sync after 304fafe).
- **Estimated starts:**
  - 4206108 (B3's dry run): 15:50;
  - 4207242 (M5's Qwen3 8B dry run): 15:50;
  - 4207699 (B0 and B1's validation on Qwen3 8B): 16:37.
- **The non-v2 jobs:** `molt-data` has left the queue, and `molt-pretrain` (4208312) has run since 14:18. Neither is
  touched.

## 5. Budget

30.41 of 800 GPU-hours used.

## 6. Open for Ritik

- The `molt-*` jobs: no answer yet. They are left alone either way.

## 7. Next

1. Read 4205190 when it ends: its check, its numbers, the copy and the ledger.
2. The blind dry runs (both models) and Olmo's M5 dry run, as places free. Then M3a's dry runs, once the blind dry
   runs are read.
3. When 4207699 ends: its check, then `f_read.py power` on Qwen3 8B. Methods' full validation runs on Qwen3 8B wait for
   it.

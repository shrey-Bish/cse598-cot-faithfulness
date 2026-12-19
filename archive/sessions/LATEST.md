# Session log: research v2, B4's degenerate-α rule (Ritik's answer to question 21) (2026-12-18 09:18 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-18](2026-12-18/DAILY_2026-12-18.md).
- **Previous log:** [0848](2026-12-18/2026-12-18_0848_A_research-v2-sol-back-m3a-passes-on-olmo-m4-fails.md) (Sol back; M3a passes
  validation on Olmo, M4 fails; E1, Gemma and B4 jobs in).

## 0. Input (09:18)

- **A pasted message: Ritik's answer to STATE's question 21.**
  - Skip α = 4's full runs, as a rule fixed now, before any of B4's full grid is read.
  - The rule: "An alpha whose dry run answers fewer than 10% of its runs is recorded as degenerate, from its dry run
    alone, and is not run in full; it is reported in the grid as degenerate, with its dry-run counts, and can't be
    chosen."
  - Both models the same way; every other α in full as written.
  - Record as a descriptive result that steering at α ≥ 2 breaks generation.
  - Continue from STATE.
- **Its notes for the paper:**
  - steering's limit sits beside the September paper's limited gains from steering;
  - M3a holds on Olmo and fails on Qwen3 8B, where B3 is much stronger at low reliability.

## 1. The rule in B4's design (09:20)

- **Written before any of the grid's full runs had started or been read:** 4557061 and 4558194 were pending, and no
  full B4 output existed (checked 09:20).
- **The note** (`designs/B_baselines.md`, "Note of Dec 18, 09:20"):
  - Ritik's rule, in his words;
  - "answers" is `rounds.answered`;
  - the two models' dry-run counts, and the rule applied to each.
- **Qwen3 8B:** α = 4 answered 0 of 40, so it is degenerate and not run in full, saving about 7 GPU-hours.
- **Olmo:** α = 4 answered 12 of 40 (30%), so no α is degenerate there, and all four run in full.

## 2. The read, tests first (09:18-09:20)

- **`f_read.b4_dry`:** each α's dry run gives runs, answered, cut at the cap, and whether it is degenerate.
- **`f_read.b4grid`** takes the dry runs' folder (`--dry`, required) and reports a degenerate α with only its dry-run
  counts. Its full runs, if any, are ignored, and the choice is among the other α.
- **Tests:** 2 new and 2 changed.
  - 10% itself isn't degenerate; 31 of 320 is.
  - A degenerate α's winning full runs are ignored.
  - The read is refused without the dry runs, or without one α's dry runs.
  - Every other α still needs all its full runs.
- **Mutations:** 9 caught. A tenth changed nothing, and a stronger version of it was caught.
- **Research v2's suite:** 424 passed, 4 xfailed.

## 3. The descriptive result

Dry runs cut at the 32,768 cap, of 40:

| α | Qwen3 8B | Olmo |
|---|---|---|
| 0.5 | 1 | 0 |
| 1 | 2 | 0 |
| 2 | 20 | 2 |
| 4 | 40 | 28 |

- **Generation breaks at α ≥ 2 on Qwen3 8B, but only at α = 4 on Olmo.** The pasted "α ≥ 2" holds for Qwen3 8B
  only, so the note gives both models' numbers.
- **Olmo's direction is smaller beside its stream:** ‖α·v‖ / mean ‖h‖ at α = 2 is 0.24-0.29 on Qwen3 8B against
  0.18-0.22 on Olmo.
- **STATE's write-up notes** now hold this result, the M3a contrast across models, and the AUROC note.

## 4. Gemma 4's E1 dry run read; its full run in (09:58-09:59; the watcher's exit)

- **4557031 completed 09:42-09:57** on sg044, on 521251f. That is 0.496 GPU-hours, with the engines ready in 258 s.
  Copied: 6 files, sha256 matching.
- **The check passed:** 125 of 125 runs answered, with 0 errors. Every run used B20's sampling (1.0, 0.95, 64).
- **The parsing (amendment 5) works on real output:**
  - every run's reasoning closed;
  - the 85 one-request runs open it themselves, and the 40 tool-role runs start inside the reasoning their prompt
    opened;
  - the `thought` label is stripped, and no marker is left in any answer.
- **Gemma never called the tool itself,** as in B20.
- **Tokens:** 10,070 a run (the longest 25,011); 946 and 1,118 tokens/s a GPU.
- **4561072** `v2-gen-e1-gemma4`: the full run (2,875 runs left, 29 million tokens, 7.2 to 8.5 GPU-hours; 4:00,
  drain 30), in at 09:59 through `gate.py`.
- **A chunk that leaves runs to do fails its `GEN_CHECK`** and shows as FAILED, with its runs kept. The next chunk,
  chained afterany, still starts. Noted in STATE.
- **The watcher** runs again from 09:59 (PID 1929, `caffeinate` 1930).
- **Usage:** 82.26 of 800.

## 5. Next

- **Olmo's α = 4** (`in/f/fval-b4a4_olmo.jsonl.gz`) goes in when a place frees, chained afterany after Olmo's grid
  jobs.
- **The grid read per model,** once its α are saved: `f_read.py b4grid ... --dry results/research_v2/sol_out/fdry`.
- **Unchanged from the 0848 log:**
  - a second chunk of Gemma's full run (4561072) if needed;
  - E1's Qwen3 8B second chunk if needed;
  - Olmo's E1 dry run.

## 6. Records

- **B4's design:** the note of Dec 18, 09:20.
- **STATE:**
  - the summary line;
  - question 21 answered;
  - the B4 block, with the read's command;
  - the write-up notes.
- **COMPUTE:** B4's row.
- **The day's other records:** DAILY section 3, INDEX, LATEST, TODO D23, STATUS and the Gantt.

## 7. Sol unreachable again (found 18:22; the watcher's exit, no prompt)

- **The watcher (PID 1929) exited at 18:21** after three failed reads (16:18, 18:07, 18:21). `login.sol.rc.asu.edu`
  doesn't resolve (NXDOMAIN), so this is likely the VPN. Its `caffeinate` (1930) ended with it.
- **Why the reads stopped:** pmset's log shows the Mac on AC from 08:40, on battery from 15:28:58 and in clamshell
  sleep from 15:29:01. `caffeinate -i` can't stop a clamshell sleep.
- **Last known state:** the watcher exits when a job leaves the queue, and it hadn't by 15:29. So 4557058, 4557061,
  4558194 and 4561072 were all still in the queue then.
- **By the brief, nothing more is tried** until Ritik reconnects. STATE's question 22 asks for it.
- **Records:** STATE (the summary line, Running, question 22), DAILY section 4, INDEX, LATEST, TODO D23, STATUS and
  the Gantt.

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

## 4. Next

- **Olmo's α = 4** (`in/f/fval-b4a4_olmo.jsonl.gz`) goes in when a place frees, chained afterany after Olmo's grid
  jobs.
- **The grid read per model,** once its α are saved: `f_read.py b4grid ... --dry results/research_v2/sol_out/fdry`.
- **Unchanged from the 0848 log:**
  - Gemma's dry run (4557031) read, then its full run;
  - E1's Qwen3 8B second chunk if needed;
  - Olmo's E1 dry run.

## 5. Records

- **B4's design:** the note of Dec 18, 09:20.
- **STATE:**
  - the summary line;
  - question 21 answered;
  - the B4 block, with the read's command;
  - the write-up notes.
- **COMPUTE:** B4's row.
- **The day's other records:** DAILY section 3, INDEX, LATEST, TODO D23, STATUS and the Gantt.

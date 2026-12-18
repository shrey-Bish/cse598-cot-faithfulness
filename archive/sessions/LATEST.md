# Session log: research v2, Sol back; M3a passes validation on Olmo, M4 fails; E1, Gemma and B4 jobs in (2026-12-18 08:48 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-18](2026-12-18/DAILY_2026-12-18.md).
- **Previous log:** [1735](2026-12-17/2026-12-17_1735_A_research-v2-b4-eager-and-gemma-4-in-e1-approved.md)
  (B4 in eager mode and Gemma 4 in E1 approved; Gemma's E1 code and tasks built).

## 0. Input (08:48)

- **A pasted message,** with an instruction drafted for this session:
  - Sol is reconnected (the VPN on), and the Mac is plugged in with the lid open;
  - restart the watcher with `caffeinate`, read everything that ended overnight, and submit what follows as planned
    (Gemma's E1 dry run; E1's Qwen3 8B full runs if 4496450 passed; B4's grid sized from its dry runs);
  - continue from STATE.
- **Its notes:**
  - where the fix study stands: each failed method beats B1 but trails B3 at r = 0.1;
  - M1, M3b and M3c are the tests still to come;
  - the write-up should explain why M4's AUROC (0.89) sits below the September paper's 0.99+.
- **This answers STATE's question 20.**

## 1. Sol and the watcher (08:48-08:51)

- **Sol answers,** and the Mac is on AC power (58%, charging).
- **Overnight,** all three jobs exited 0, with `GEN_CHECK=1`:
  - 4496450 (E1's Qwen3 8B dry run), 20:36-20:49;
  - 4489786 (B4's Qwen3 8B dry run), 21:15-22:23;
  - 4456026 (M3a on Olmo), 02:24-04:27.
- **Still running:** 4495567 (B4's Olmo dry run), from 07:49.
- **The watcher:** restarted at 08:48 with `caffeinate`, stopped by its task id after the submissions, and started
  again at 08:51 to watch all four (PID 84019, `caffeinate` 84020).

## 2. The overnight jobs read (08:49-08:50)

- **Copied to the Mac,** sha256 matching: 8, 22 and 6 files.
- **4496450, E1's Qwen3 8B dry run, passed:** 125 and 125 runs saved once.
  - Thinking on: 124 answered, 1 cut at the cap, 6,827 tokens a run.
  - Thinking off: 125 answered, 654 tokens a run.
- **4489786, B4's Qwen3 8B dry run, passed its check and the serving check** (D_ab 0.159, G_ab 0.98, D_ac 8.02).

  | α | Answered | Tokens a run |
  |---|---|---|
  | 0.5 | 39 of 40 | 6,819 |
  | 1 | 38 | 7,205 |
  | 2 | 20 (20 cut at the cap) | 18,551 |
  | 4 | 0 (all 40 cut) | 32,415 |

  - Steering at the larger α breaks generation. Eager mode ran at 180-440 tokens/s a GPU, with 17-28 runs a group.
- **4456026, M3a on Olmo, passed:**
  - its tasks were built in the job, with content sha256 `7ba3e255…`, the Mac's build;
  - 640 of 640 saved once, 639 answered.
- **The ledger:** 3 rows added. The total is 79.05 of 800.

## 3. Submitted (08:50-08:51, through `gate.py`)

- **4557031** `v2-gen-e1dry-gemma4`: Gemma 4's E1 dry run (125 runs; 2 A100s, 1:30, drain 30).
- **4557058** `v2-gen-e1-qwen3-8b`: E1's Qwen3 8B full runs, both settings (4:00, drain 10).
  - 22.4 million tokens by the dry run, 6.5 to 8.2 GPU-hours.
  - A second chunk goes in, chained afterany, if needed.
- **4557061** `v2-gen-fvalb4-qwen3-8b`: B4's Qwen3 8B grid at α = 0.5, 1 and 2 (960 runs; 4:00, drain 30).
  - About 10.4 million tokens.
- **α = 4's full runs are held for Ritik** (STATE's question 21):
  - its 320 runs would run to the cap, about 7 GPU-hours, and couldn't be chosen;
  - B4's design doesn't foresee this case;
  - the three other α went in first, since the design doesn't fix their order.

## 4. M3a's verdict on Olmo (§9, note 6; read once, 08:51): passed validation

- **The read:** `f_read.py summary --model olmo --systems B0 B1 B3 M5u M5s blind M3a`. The earlier numbers are
  unchanged.
- **The numbers:**

  | | a_c | a_w | Wrong-tool adoption |
  |---|---|---|---|
  | M3a | 83.8 | 55.0 | 26.2% |
  | B1 | 85.0 | 52.5 | 26.2% |
  | B3 | 66.9 | 58.1 | 10.3% |

- **EA against B1:** +2.1 [−1.8, +6.2] at r = 0.1, then +1.4, +0.6 and −0.1, and −0.9 at r = 0.9.
- **EA against B3:** −1.1 [−4.6, +2.2] at r = 0.1, then +2.9, +6.9, +10.9 and +14.9.
- **§9 holds,** so M3a goes to Olmo's test in Phase 5. It is the first method to pass on either model.
- **§8's reading on validation is "no better":** S2 fails against B1, since no r's interval is above 0. H1's
  verdict comes from the test.
- **B5 on Olmo:** a_c 62.2, a_w 62.5, adoption 2.5%, flag rate 41.1%.

## 5. M4's verdict on Olmo (read once, 08:52): failed at validation

- **The read:** `f_read.py m4 --model olmo --systems B0 B1 B3 M5u M5s blind M3a --feats out/m4feat`. The earlier
  numbers are unchanged.
- **The numbers:** a_c 88.8, a_w 51.9, adoption 33.8%. The probe fires on 35.0% of tool runs, at a cutoff of
  0.695.
- **Against B3:** −3.4 [−7.9, +0.9] at r = 0.1, below −2, so §9 fails. **Against B1:** −0.2 to +3.3.
- **H4, first part:** the tool-wrong AUROC is 0.805 (Qwen3 8B's was 0.892).
- **So M4 fails on both models.**
- **For the write-up** (from the pasted note): a sentence on why these AUROCs sit below 2609.05587's 0.993-1.000.
  Candidates, not yet checked: the task, the target, the layers, the position, and the held-out folds.

## 6. B4's Olmo dry run read; its grid in (09:12-09:13; the watcher's exit)

- **4495567 left the queue at 09:10.** It completed 07:49-09:10, 2.71 GPU-hours. Copied: 23 files, sha256 matching.
- **The check and the serving check passed** (D_ab 0.050, G_ab 1.0, D_ac 2.64, G_cc 0.99).
- **Olmo keeps answering under steering:**

  | α | Answered | Tokens a run |
  |---|---|---|
  | 0.5 | 40 of 40 | 11,934 |
  | 1 | 40 | 11,130 |
  | 2 | 38 | 12,140 |
  | 4 | 12 (28 cut at the cap) | 25,291 |

- **Question 21's case doesn't arise on Olmo,** so its α = 4 runs as written. It goes last, in its own chained jobs.
- **4558194** `v2-gen-fvalb4-olmo`: the grid at α = 0.5, 1 and 2 (960 runs, 11.3 million tokens; 4:00, drain 30), in
  at 09:13 through `gate.py`.
- **The watcher** runs again from 09:13 (PID 26041, `caffeinate` 26043) on 4557031, 4557058, 4557061 and 4558194.
- **Usage:** 81.76 of 800.

## 7. Next

- **B4 on Olmo:** a second job for α = 0.5, 1 and 2 if 4558194 doesn't finish them, then α = 4's, chained afterany.
- **When 4557031 ends:** read Gemma's dry run (its check, its parsing, its rate), then size and submit Gemma's full
  run.
- **E1's Qwen3 8B:** a second chunk, if 4557058 doesn't finish. Then read each setting once its 3,000 runs are saved.
- **Olmo's E1 dry run** when a place frees.
- **B4's grid read** (`f_read.py b4grid`) once each model's α runs are saved and α = 4 is settled.

## 8. Records

- **The ledger:** 3 rows.
- **COMPUTE:** the budget (79.05), the M3, M4, B4 and E1 rows, and three job rows.
- **STATE:**
  - the summary line;
  - Running;
  - Next on Sol;
  - question 20 answered and question 21 new;
  - the write-up note.
- **Results:** `f_validation_olmo.json` regenerated with M3a, B5 and M4, and the results README.
- **The day's other records:** DAILY section 2, INDEX, LATEST, TODO D23, STATUS and the Gantt.

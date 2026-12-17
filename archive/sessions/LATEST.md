# Session log: research v2, Sol back; M3a fails §9 on Qwen3 8B; M4's features dry run in (2026-12-17 14:54 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-17](2026-12-17/DAILY_2026-12-17.md).
- **Previous log:** [0903](2026-12-17/2026-12-17_0903_A_research-v2-m4-features-job-and-read.md) (M4's features job and its
  read on validation).

## 0. Input (14:54)

- "Sol is reconnected, continue".
- **Sol at 14:54:** the shared connection is up again, and STATE's question 17 is answered.
  - 4454028 (M3a on Qwen3 8B) ended 11:38.
  - 4354549 (B3 on Olmo) has been running since 12:35, and 4454029 (the blind runs on Olmo) since 14:37.
  - 4456026 (M3a on Olmo) is waiting on its dependency.
- **Synced** ef244e2 to Sol and wrote `V2_COMMIT`.

## 1. M3a's validation on Qwen3 8B (4454028) read

- **The check passed:** 640 of 640 saved once and 640 answered. Prompt sha256 and tokens match the Mac's. There were
  0 model calls, 0 errors and 0 lost.
- **The run:** 11:17-11:38 on sg001, on 419c6ce. That is 0.715 GPU-hours, at 4,451 tokens a run; the longest reply
  was 20,608 tokens.
- **Copied:** 6 files to the Mac, sha256 matching.
- **Recorded:** a ledger row and COMPUTE's row. The total is now 61.14 of 800, of which M3 is 1.185.

## 2. M3a's verdict on Qwen3 8B (F §9, note 6; read 14:56)

- **The read:** `f_read.py summary --model qwen3-8b --systems B0 B1 B3 M5u M5s blind M3a`.
  - The results file is regenerated with M3a added, and B5 with it, since the blind runs are now included.
  - B0's, B1's, B3's, M5u's and M5s's numbers (systems, methods, channels) are unchanged.
- **M3a against the two baselines:**

  | | a_c | a_w | Wrong-tool adoption |
  |---|---|---|---|
  | M3a | 95.9 | 56.6 | 35.9% |
  | B1 | 96.2 | 50.9 | 40.9% |

  - **Against B1:** EA +5.0 [+1.3, +9.0] at r = 0.1, then +3.8, +2.7, +1.5, and +0.3 [−1.7, +2.3] at r = 0.9. a_c
    differs by −0.3.
  - **Against B3:** −10.0 [−16.1, −4.4] at r = 0.1, −3.1 at 0.3, then +3.7, +10.6 and +17.5 at 0.9.
- **The verdict:** the reading is "moves along the trade-off", and **§9 fails**: M3a is below B3 by more than 2 points at
  some r. **So M3a is "failed at validation" on Qwen3 8B.** It captures 0.28 to 0.14 of B1's room.
- **B5** (the blind runs with B0): a_c 69.4, a_w 73.4, adoption 3.8%, flag rate 43.4%.
- **The channel split** (§10, descriptive):
  - M3a's a_w is 51.9 on the inserted runs and 61.3 on the pasted ones.
  - Its pasted − inserted EA runs from +7.9 at r = 0.1 to −4.1 at r = 0.9, against B0's +35.7 at r = 0.1.
- **What still uses these runs:** M3a's decision runs feed M4 on Qwen3 8B. M3a on Olmo gets its own verdict.

## 3. M4's features dry run on Qwen3 8B in (4483708)

- **The command:** `sol/feats.sbatch qwen3-8b in/f/fval-b0_qwen3-8b.jsonl.gz out/fval out/m4feat-dry --limit 40`.
  - Line `M4`, 1 A100, limit 1:00, `--dependency=singleton`, through `gate.py` (submitted 14:55, on ef244e2).
- **It started at 14:56:05,** as the third v2 job running at once.
- **The full run** goes in once a place frees: `gate.py` allows 4 submitted, and these are 4.
- **The watcher** is running again (PID 28624, from 14:55), with `caffeinate -i -w` on that PID (28625). It is watching
  4354549, 4454029, 4456026 and 4483708.

## 4. Next

- **When 4483708 ends:** read its check, then submit the full features run on Qwen3 8B.
- **Then M4's verdict on Qwen3 8B,** a verdict read in a session.
- **When 4354549 (B3 on Olmo) ends:** Olmo's M5 verdict, read once.
- **When 4454029 (the blind runs on Olmo) ends:** M3a on Olmo starts by itself. Its tasks are compared with a rebuild
  on the Mac.

## 5. Records

- STATE:
  - the summary line;
  - Running;
  - Next on Sol;
  - question 17 answered.
- COMPUTE: the budget and 4454028's row.
- The ledger.
- The results README.
- `results/f_validation_qwen3-8b.json`.

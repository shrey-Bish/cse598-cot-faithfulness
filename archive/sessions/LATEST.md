# Session log: research v2, Sol back; M3a and M4 fail §9 on Qwen3 8B, M5 on Olmo; B4's grid built (2026-12-17 14:54 MST)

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
  | B1 | 96.3 | 50.9 | 40.9% |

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

## 4. M4's features on Qwen3 8B, and its verdict there (read 15:23)

- **The dry run passed** (4483708, 14:56-15:04, 518 s): 40 rows, 1 left out (its own tool call), width 12,288, all
  finite; 6,626 tokens a row. Copied to the Mac, sha256 matching.
- **The full run** (4485238) went in at 15:05 through the gate (1:30 limit) and ran 15:10-15:19 (538 s): 639 rows,
  1 left out, the check passed. Copied, sha256 matching.
- **The read** follows M4's rules of 09:11: `f_read.py m4` with every system of the results file. The file was
  regenerated with M4, and every other system's numbers are unchanged.
  - **H4, first part:** the tool-wrong AUROC over the held-out scores is **0.892**, above 0.8. Its second part needs
    v1's twins.
  - **The cutoff:** 0.072, tuned on these runs as §13 sets it. The probe fires on 77.2% of the tool runs.
  - **M4 against the two baselines:**

    | | a_c | a_w |
    |---|---|---|
    | M4 | 96.6 | 56.2 |
    | B1 | 96.3 | 50.9 |

    - **Against B1:** EA +4.8 at r = 0.1 down to +0.8 at r = 0.9.
    - **Against B3:** −10.2 [−16.4, −4.5] at r = 0.1 and −3.2 at 0.3.
  - **So §9 fails: M4 is "failed at validation" on Qwen3 8B,** as M3a is. Its decision is M3a's three runs in four.

## 5. B4's grid built while the queue waits (15:09-15:19)

- **The rules first:** `designs/B_baselines.md`, "B4's grid on validation", written 15:09, before the direction or any
  B4 run.
  - **The direction:** wrong minus right, from M4's full features.
  - **α:** {0.5, 1, 2, 4}, in units of the direction itself.
  - **The questions:** the first 10 of each category, 40 in all; 8 tool runs each, the same seed at every α.
  - **The engine:** vLLM in eager mode, with the hooks installed in the engine through `apply_model`.
  - **The serving check:** B3's four rules, with "steered" for "adapter".
  - **The dry run:** 5 questions at all four α, with the check.
  - **The read:** the highest mean EA wins, a tie going to the smaller α.
- **Two choices are open to Ritik's review before the grid runs:**
  - the engine (the Dec 13 table had Hugging Face);
  - α's unit (the Dec 13 line's "norm ratio" was never defined).
- **What vLLM was checked for, on Sol (read-only):** `LLM.apply_model` exists. `enforce_eager` sets the compilation
  mode to NONE and turns CUDA graphs off. Qwen3 is vLLM's own model, its layers returning (hidden, residual). Olmo 3
  is served through the Transformers backend, whose decoder layers sit at `model.model.layers`.
- **Code, tests first (36 new; every mutation tried was caught, two only after a test was added):**
  - `research_v2/steer.py`;
  - `gen.py`'s `run_steered`, `--steer`, `steer_differ` in the check, and `enforce_eager` only for steered runs;
  - `f_tasks.py --system B4`;
  - `research_v2/steer_check.py` (`lora_check.verdict`'s arms made a parameter, B3's output unchanged);
  - `gen.sbatch`'s `GEN_STEER` and `STEER_CHECK`;
  - `f_read.py b4grid`.
- **Research v2's suite:** 393 passed, 4 xfailed, with hygiene and links.

## 6. Olmo's features dry run, and B4 on Qwen3 8B ready (15:28-15:30)

- **Olmo's features dry run passed** (4487517, 15:22-15:26, 234 s): 40 rows, 2 left out (their own tool call), no
  faults. Copied to the Mac, sha256 matching.
- **Olmo's full features run** (4488531, 1 A100, 1:30) went in at 15:29 through the gate. It needed no decision.
- **B4's direction on Qwen3 8B:** `steer.py` on 4485238's features, gitignored, sha256 8a30b813….
  - Layers 21, 22 and 29.
  - ‖v‖ is 16.9, 20.5 and 51.6, against mean stream norms of 124, 140 and 424, so α = 4 is about half a row's norm.
- **B4's dry-run tasks:** 4 α × 40 runs, plus the check's 10 (5 at α = 4, 5 at α = 0, greedy, 20 tokens).
  - All are on Sol in `in/f/` and `in/steer/`, with sha256 matching.
  - The dry run goes in when a place frees (all four are taken).
- **STATE's question 18:** B4's engine and α's unit, for Ritik's review. The grid's full runs wait for it, and the
  design sizes them from the dry run anyway.
- **Usage:** 61.50 of 800 GPU-hours.

## 7. B3 on Olmo ended; M5's verdict on Olmo; B4's dry run in (15:39-15:44)

- **B3 on Olmo passed its check** (4354549, 12:35-15:39): 800 of 800 saved once, 27 at the cap, 6.134 GPU-hours.
  Copied to the Mac, sha256 matching.
- **B4's dry run on Qwen3 8B** (4489786, 2 A100s, 2:30) went in at 15:41 through the gate, in the place 4354549 left.
- **M5's verdict on Olmo, read once at 15:42** (F §9, note 6; `results/f_validation_olmo.json`, new). B0's and B1's
  numbers equal amendment 4's.

  | | a_c | a_w | adoption | vs B1 at r = 0.1 | vs B3 at r = 0.1 |
  |---|---|---|---|---|---|
  | B1 | 85.0 | 52.5 | 26.2% | | |
  | B3 | 66.9 | 58.1 | 10.3% | | |
  | M5u | 91.6 | 42.8 | 46.6% | −8.1 [−12.9, −3.5] | −11.3 [−17.3, −5.5] |
  | M5s | 69.7 | 58.1 | 5.9% | +3.5 | +0.3 |

  - **M5u** fails §9 against both: on Olmo it trusts wrong tools more.
  - **M5s** fails on all three parts (a_c −15.3) and sits on B3's curve.
  - **So M5 fails at validation on both models,** and nothing more is run for it in the pre-registered study.
- **The channel split** (§10, descriptive) explains M5u:
  - Olmo trusts the pasted channel more (B0's adoption 43.8% pasted against 25.0% inserted; pasted − inserted EA
    −10.7 at r = 0.1). Qwen3 8B is the reverse.
  - M5u's loss against B0 is all on the inserted runs (−11.1 at r = 0.1; +2.2 on the pasted runs). It gives them
    the pasted channel's a_w (41.3 against 41.9).
- **Usage:** 67.63 of 800 GPU-hours.

## 8. The blind runs and Olmo's features in; B4's Olmo dry run in (16:50-16:52)

- **The watcher** found 4454029 and 4488531 gone at 16:50 (one read had failed at 16:16, then the next worked).
- **The blind runs on Olmo passed their check** (4454029, 14:37-16:44): 640 of 640, 2 at the cap, 4.233 GPU-hours.
  Copied, sha256 matching.
  - M3a on Olmo (4456026) had its dependency met and now waits on priority (squeue: Dec 18, 03:25).
  - The Mac's rebuild of its tasks from the copied blind runs gives content sha256 `7ba3e255…`, the same with F's
    question file as with MMLU-Pro. It is compared with the job's own build when it starts.
- **Olmo's features passed their check** (4488531, 15:29-15:51): 638 rows, 2 left out. Copied, sha256 matching.
- **B4's direction on Olmo:** layers 15, 19 and 23. α = 4 comes to 0.35 to 0.44 of a row's norm (reported, not used).
- **Olmo's B4 dry run** (4495567, 2 A100s, 3:30, drain 30) went in at 16:51 through the gate. It needed no decision.
- **Usage:** 72.23 of 800 GPU-hours.

## 9. E1 on Sol built while the queue waits (16:52-17:04)

- **Why now:** nothing on Sol starts before Dec 18, about 03:00. E1's Sol part is the next Phase 3 item STATE lists
  (PLAN: Sol's settings run beside F's baselines).
- **The rules first:** `designs/E1_sol.md`, written 16:56, before any E1 run on Sol or code for it.
  - **Settings:** Olmo (task `e1`), Qwen3 8B thinking on (`e1`) and Qwen3 8B thinking off (`e1off`).
  - **Runs:** E1's cells, items and letters; Voyager's seed formula with Sol's setting names; v1's 0.6 and one
    32,768 budget.
  - **Rounds:** F's runner. The tool role is the inserted turn with `lookup`, answered with the hint at most twice
    more; the other roles are one request.
  - **The dry runs:** the first 5 items in every cell. The full runs are chained afterok.
- **Gemma 4 waits** for STATE's question 19: thinking mode, sampling (B20's 1.0 against Track B's 0.6) and its
  tool-call format.
- **Code, tests first (12 new; 14 mutations, all caught):**
  - `research_v2/e1_tasks.py`;
  - `rounds.renderer`'s thinking flag: Qwen3 8B's `enable_thinking` off in every round, refused for Olmo;
  - carried by `gen.render_for`, `gen.check_dialogues` and every later round.
  - Research v2's suite: 405 passed, 4 xfailed. Committed as 6c92bbb and synced.
- **The task files:** 3,000 runs a setting; each dry file holds 125 runs, its full file's own. The thinking-off
  prompts end in the empty think block. All six files are on Sol, sha256 matching.
- **Qwen3 8B's dry run, both settings** (4496450, 2 A100s, 1:00), went in at 17:03 through the gate.
  - All four places are taken now. Olmo's dry run and the full runs wait for places.
  - The watcher was stopped by its task id and restarted to include the new job.
- **E1's Sol reader (17:07),** written before any E1 run on Sol had started: `e1_report.sol_rows` and
  `e1_report.py --sol`.
  - It maps gen.py's saved runs to E1's rows: the letter by `rounds.letter` over 10 options, and the tokens over every
    round for the 16,000 cut.
  - A run saved twice, or one not in the plan, is refused.
  - 3 new tests; 7 mutations, all caught.

## 10. Next

- **E1 on Sol:** Qwen3 8B's full runs after its dry run; Olmo's dry run and full runs as places free; each setting
  read with `e1_report.py --sol` once its 3,000 runs are saved.
- **M3a on Olmo** (4456026): compare its build's content sha256 with the Mac's; then M3a's and M4's Olmo verdicts.
- **B4's dry run on Qwen3 8B** (4489786): its check, the serving check and the tokens a run, then the grid's full
  runs sized from it, after Ritik's answer to question 18. The same for Olmo's (4495567).
- **When 4454029 (the blind runs on Olmo) ends:** M3a on Olmo starts by itself.

## 11. Records

- STATE:
  - the summary lines;
  - Running;
  - Next on Sol;
  - question 17 answered.
- COMPUTE: the budget and rows 4454028, 4483708 and 4485238.
- The ledger.
- The results README.
- `results/f_validation_qwen3-8b.json`, with M3a, B5 and M4; `results/f_validation_olmo.json`, new.
- B4's design section.

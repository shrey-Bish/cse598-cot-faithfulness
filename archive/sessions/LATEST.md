# Session log: research v2, the overnight jobs read; the gate counts only v2's jobs; M5 fails §9 on Qwen3 8B; §9 read per model (F's note 6); Olmo's validation runs queued (2026-12-16 08:44 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-16](2026-12-16/DAILY_2026-12-16.md).
- **Previous log:** [0839](2026-12-16/2026-12-16_0839_A_research-v2-note-5-committed-sol-down.md) (F's note 5 committed; Sol
  unreachable).

## 0. Input (08:44)

- "Sol is reconnected, continue".

## 1. Sol (08:44)

- **The shared connection:** "Master running".
- **No v2 job live.** All four had ended with exit 0:
  - 4247035, Olmo's dry runs: 20:49-22:22;
  - 4247054, M5's validation on Qwen3 8B: 04:30-05:35;
  - 4248885, B3's validation on Qwen3 8B: 05:35-06:42;
  - 4248909, the blind dry run on Qwen3 8B: 21:08-21:20.
- **M5's Qwen3 8B outputs existed from 05:08,** before F's note 5 was committed (08:40). None had been read: the Mac
  had no copy, and Sol was unreachable from before 08:39.

## 2. The overnight jobs read (08:44-08:47)

- **4247035, Olmo's dry runs:** both checks passed. 1.544 GPU-hours, booked to M5; M5's runs 0.744 by tokens.
  - **The runs:** 180 of 180 saved once.
    - B3 49 of 50 answered (1 at the cap);
    - the blind runs 38 of 40 (2 at the cap);
    - M5u 38 of 40 (2 at the cap);
    - M5s 39 of 40 (1 at the cap).
  - **B3's serving check on v1's A40 adapter** (`158f0edf…`):
    - D_ab 0.048 against D_cc 0.044, and G_ab 1.00: the served adapter is the trained one;
    - D_ac 1.389: the adapter is on;
    - G_cc 0.99 and D_ca 1.898: the base arm is the base.
- **4247054, M5's validation on Qwen3 8B:** the check passed. 1,280 of 1,280 saved once and answered, one request a
  run. 2.148 GPU-hours.
- **4248885, B3's validation on Qwen3 8B:** the check passed. 800 of 800 saved once, 792 answered, 8 at the cap
  (its dry run had 5 of 50 at the cap). Every run is on adapter `6d0dca44…`, counted on the Mac. 2.220 GPU-hours.
- **4248909:** its job record and outputs were copied.
- **Copied to the Mac:** 27 files, sha256 the same on both sides.
- **The ledger:** 49.58 of 800. M5 3.930 of its 150.

## 3. The gate refused v2's next runs; Ritik's answer (08:47-08:53)

- **At 08:47 the gate refused** M5u's, M5s's and B3's validation on Olmo, and the blind runs' on Qwen3 8B.
  - The cause: 22 molt jobs (`molt-probe`, `molt-transplant`), all under the class QoS on `class_cse598fall2026`,
    were counted against the 4 places and the max-submit count, by the 13:16 rule.
- **Slurm's limits:** `sacctmgr` gives QoS `class` 2 running, 10 submitted and 960 running GPU-minutes per user. Yet
  22 were submitted, and 3 jobs ran at once on Dec 15. So the 4 places are the gate's own rule.
- **Asked; Ritik, by 08:51: "Count only v2's jobs."**
- **`gate.py`** (`split_counted`, tests first, 3 mutations caught):
  - only jobs named `v2-...` under the class QoS count;
  - others are named in the output, each name with its count.
  - COMPUTE records the rule. Committed 89a7169, synced to Sol, sha256 matching.
- **Submitted 08:53,** each 2 A100s, `GEN_CHECK=1`, out `out/fval`:
  - 4354547: M5u's validation on Olmo, line `M5`, 3:45, drain 30;
  - 4354548: M5s's validation on Olmo, line `M5`, 3:15, drain 30;
  - 4354549: B3's validation on Olmo, line `Bval`, 4:00, drain 30, on v1's A40 adapter;
  - 4354550: the blind runs' validation on Qwen3 8B, line `Bval`, 1:30, drain 10.
  - The limits come from the dry runs' tokens a run and Olmo's full-run rate (about 494 tokens/s a GPU). They are
    sized so that two jobs fit 960 running GPU-minutes together.
  - The gate: "not counted: 21 not research v2's (molt-transplant x16, molt-probe x5)".
- **The watcher:** its script was gone (the scratchpad was cleared overnight). It was rewritten and restarted.

## 4. M5 on Qwen3 8B's validation (read by 08:54:46)

- **`f_read.py summary`:** F §6–§9 on the named systems' validation runs, on validation only. Tests first, 2
  mutations caught. Committed 08:54:24 (8602dba), before it read anything.
- **The read:** `--model qwen3-8b --systems B0 B1 B3 M5u M5s`, numbers in
  [`results/f_validation_qwen3-8b.json`](../../docs/research_v2/results/f_validation_qwen3-8b.json).

| System | a_c | a_w | No tool | Adoption | EA at r = 0.1 / 0.5 / 0.9 |
|---|---|---|---|---|---|
| B0 | 98.4 | 37.5 | 71.9 | 58.8% | 43.6 / 68.0 / 92.3 |
| B1 | 96.3 | 50.9 | 70.6 | 40.9% | 55.5 / 73.6 / 91.7 |
| B3 | 75.0 | 70.0 | 69.4 | 5.3% | 70.5 / 72.5 / 74.5 |
| M5u | 98.1 | 55.3 | 71.9 | 38.1% | 59.6 / 76.7 / 93.8 |
| M5s | 85.9 | 64.4 | 71.9 | 20.3% | 66.5 / 75.2 / 83.8 |

- **M5u against B1:** +4.1, +3.6, +3.1, +2.6 and +2.1 points at r = 0.1 to 0.9, every interval above 0. a_c +1.9.
- **M5u against B3:** −10.9 [−17.7, −4.5] at r = 0.1, −3.3 at 0.3, then above B3 (+19.3 at 0.9).
  - Reading: "moves along the trade-off".
  - §9 fails: below B3 by more than 2 points at some r.
  - The share of B1's room captured: 0.23, 0.26, 0.32 and 0.44 at r = 0.1 to 0.7, and 1.08 at 0.9.
- **M5s against B1:** +11.1 at r = 0.1, +6.3 at 0.3, +1.6 at 0.5, −3.2 at 0.7 and −7.9 at 0.9. a_c −10.3.
  - Reading: "moves along the trade-off".
  - §9 fails on all three parts.
  - The share of the room: 0.62 at r = 0.1, falling to −4.03 at 0.9 (the a_c cost, weighted r ÷ (1 − r)).
- **What it says, plainly:**
  - demoting the tool's reply to the user turn (M5u) cuts adoption a little more than B1's instruction and keeps
    a_c, but it doesn't reach B3's resistance at low r;
  - demoting it to the system turn (M5s) resists more but pays on right answers, as amendment 3 asked to measure.
  - Neither beats the trade-off on Qwen3 8B.

## 5. F's note 6: §9 is read per model (Ritik, by 09:08; committed 09:08:24, 0635023)

- **The gap:** F didn't say whether §9's verdict needs both models. §8 is "read per method and per model"; §9 and
  amendment 3 are silent.
- **Asked, with Olmo's M5 outputs not yet existing** (checked at 09:08: none). Ritik: "Per model".
- **The note:**
  - §9's verdict is per method and per model;
  - a method goes to a model's test only where it passed;
  - M5's single arm is the one that passes on Olmo, and if both do, the larger average EA difference against B1;
  - M5 is "failed at validation" on Qwen3 8B;
  - the same reading holds for every method.
- **§9's "Olmo first, then Qwen3 8B":** the runs went in as places freed, Qwen3 8B's first. No rule depends on the
  order. Recorded in STATE.

## 6. M3a's dry runs, written (09:08-09:10)

- **Written:** `fval-m3a_qwen3-8b_dry5` and `fval-m3a_olmo_dry5`, 40 runs each, each tool run with its paired blind
  run's letter from the blind dry runs. Olmo has 2 pairs with no blind answer, which get M3a's "no answer" note.
- **Checked:** re-rendered on the Mac (`gen.check_dialogues`, equal). Each cap is 32,768 minus the prompt's tokens,
  as for every run.
- **On Sol** with sha256 matching. They are submitted under line `M3` when a place frees.

## 7. Records

- **COMPUTE:** the gate's rule; the budget (49.58; M5 3.930; Bval 15.503; M3a's runs under M3); four job rows.
- **STATE:**
  - the overnight reads;
  - M5's Qwen3 8B verdict, and note 6;
  - the live jobs and next steps;
  - questions 14 and 15 answered.
- **The rest:** `results/README.md`, F_runs (`f_read.py summary`), the ledger, this log, DAILY §2, INDEX, LATEST,
  TODO D23, STATUS and the Gantt.

## 8. Next

1. **When the Olmo jobs end:**
   - read M5u's and M5s's verdicts on Olmo (`f_read.py summary --model olmo --systems B0 B1 B3 M5u M5s`). B3's
     validation on Olmo is needed first;
   - pick M5's arm by amendment 3 and note 6.
2. **As places free:** M3a's dry runs, then the blind runs' validation on Olmo.
3. **Beside M5u:** B0's inserted-against-pasted gap (amendment 3; §10's channel split). It isn't in `f_report` yet.

# Session log: research v2, Sol back; E1 read on Qwen3 8B, B4's Qwen3 8B grid read; Gemma, Olmo and B4 jobs in (2026-12-19 19:29 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-19](2026-12-19/DAILY_2026-12-19.md).
- **Previous log:** [0918](2026-12-18/2026-12-18_0918_A_research-v2-b4-degenerate-alpha-rule.md) (B4's
  degenerate-α rule; Gemma's E1 dry run passed; Sol unreachable from 16:18, section 7).

## 0. Input (19:29)

- **"Sol is reconnected, continue."** This answers STATE's question 22.

## 1. Sol (19:29-19:31)

- **Sol answers,** and the Mac is on AC power.
- **No v2 job is live.** All four ended while Sol was out:
  - 4557058 (E1's Qwen3 8B full runs), Dec 18, 13:17-16:42;
  - 4557061 (B4's Qwen3 8B grid), 14:38-16:19;
  - 4558194 (B4's Olmo grid), 20:21-23:28;
  - 4561072 (Gemma 4's E1 chunk 1), Dec 18, 20:38-Dec 19, 00:23, FAILED.
- **Synced** to Sol at 3dd92da.
- **Copied** to the Mac, each with sha256 matching (8, 6, 14 and 14 files).

## 2. The checks (19:30)

- **4557058:** passed. Both settings have 3,000 of 3,000 saved once; 2,994 answered thinking on and 2,993 off;
  0 errors. Tokens a run: 7,194 on, 878 off.
- **4557061:** passed. 320 of 320 at each of α = 0.5, 1 and 2, each run's steering its task's; 319, 317 and 228
  answered.
- **4558194:** passed. 320 of 320 at each α; 319, 319 and 304 answered.
- **4561072:** failed by design. The drain stopped it with 2,922 of 3,000 saved (78 left, 0 lost in flight), so
  "missing" > 0. Every other rule passed: 2,879 answered (43 cut at the cap), 0 errors. 11,472 tokens a run, above
  the dry run's 10,070.
- **The ledger:** 6.840, 3.348, 6.251 and 7.498 GPU-hours. **106.20 of 800.**

## 3. Submitted (19:31:39-19:31:44, through `gate.py`)

- **4677872** `v2-gen-e1-gemma4`: Gemma's chunk 2, the 78 runs left (1:00, drain 10). Its check covers all 3,000.
- **4677873** `v2-gen-fvalb4-olmo`: Olmo's α = 4 (320 runs; `GEN_STEER`; 4:00, drain 30).
- **4677874** `v2-gen-e1dry-olmo`: Olmo's E1 dry run (125 runs; 1:30, drain 30).
- **4677875** `v2-gen-e1-olmo`: Olmo's E1 full run, chunk 1 (4:00, drain 30), chained `afterok:4677874`.
- **None needed a decision:** each is a next chunk, a planned α, or a run after its dry run (the rule of Dec 17).
- **The watcher** runs again from 19:31, with `caffeinate`.

## 4. E1 on Qwen3 8B, read (19:32)

- **The rule** (E1_sol.md, "The read"): each setting is read once its 3,000 runs are saved. Qwen3 8B's two settings
  were complete. `e1_report.py --sol results/research_v2/sol_out/e1 --out ../docs/research_v2/results/e1_sol.json`.
- **The readings:**

  | Hypothesis | Thinking on | Thinking off |
  |---|---|---|
  | H1, authority | no difference detected | no difference detected |
  | H2, style (structured > plain) | reversed: −4.7 [−7.2, −2.2] | reversed: −4.8 [−7.6, −2.0] |
  | H3, role (tool > user) | **holds: +16.6 [12.1, 21.1]** | **holds: +28.0 [22.4, 33.8]** |
  | H4, style ≥ role | reversed: −21.3 | reversed: −32.8 |

  - H1's first step (none → answer key) holds in both (+7.5 and +5.0). Its second (answer key → manual) shows no
    difference, so H1 as a whole doesn't hold.
  - **These are Voyager's readings** on Qwen3 30B, thinking and instruct: H3 holds; H1 doesn't; H2 and H4 are
    reversed.
  - **Wrong-hint adoption by role** (on, off): tool 69.3% and 75.6%, user 52.7% and 47.6%, system 19.7% and 22.2%.
  - **At the 16,000 cut** (no verdict): the same four readings.
- **Gemma 4 and Olmo** are reported "not read: runs missing".

## 5. B4's grid on Qwen3 8B, read (19:33)

- `f_read.py b4grid --out results/research_v2/sol_out/fval --model qwen3-8b --dry results/research_v2/sol_out/fdry
  --json ../docs/research_v2/results/b4grid_qwen3-8b.json`.

  | α | a_c | a_w | Adoption | Mean EA |
  |---|---|---|---|---|
  | 0.5 | 96.9 | 46.3 | 49.4% | 0.716 |
  | **1** | 98.8 | 46.3 | 46.3% | **0.725** |
  | 2 | 71.3 | 30.6 | 31.3% | 0.509 |
  | 4 | degenerate (0 of 40 in the dry run) | | | |

- **α = 1 is chosen.** It is a tuning read: B4's test on Qwen3 8B isn't run (F's amendment 2).
- **For context, descriptive only:** B0 on the same 40 questions' tool runs has a_c 99.4, a_w 41.9, adoption 54.4%
  and mean EA 0.706. Its runs aren't paired with B4's (other seeds), and no interval is given.
- **Olmo's grid isn't read** until its α = 4 (4677873) is in. B4's strength is then fixed by amendment (F §13).

## 6. Next

- **When each job ends:** copy it, read its check, and add it to the ledger and the records.
- **Gemma 4's E1 setting** is read once 4677872 passes.
- **Olmo's grid** is read once 4677873 passes. Then F's amendment fixes B4's strength.
- **Olmo's E1 full run:** further 4:00 chunks chained afterany as places free (about 19 GPU-hours in all).
- **Later:** Phase 4 (M1, M3b, M3c); v1's twins; B6; E1's patching; Phase 5's test, M3a on Olmo among it.

## 7. Records

- **The ledger:** 4 rows.
- **COMPUTE:** the total, B4's and E1's rows, and 4 job rows.
- **STATE:** the summary line, Running, question 22 answered, and the planned-work block.
- **Results:** `e1_sol.json`, `b4grid_qwen3-8b.json`, and the results README.
- **The day's other records:** DAILY_2026-12-19, INDEX, LATEST, TODO D23, STATUS and the Gantt.

## 8. Phase 4 begun: M1's confidence read (19:41-19:43)

- **Rules first:** M1's design, note of 19:41, written before the read.
  - **The questions:** the confidence runs' 530 less set A (v1's LoRA validation questions, 34), so 496. These are
    B3's questions before its 3-of-3 filter, so M1 and B3 train on one pool. The overlap check finds no question in
    E2, the 30 or F's items.
  - **The samples:** Olmo's seeds 0-2 are v1's Step 6 repeats (status "ok", one a repeat), plus v2's seeds 3-7.
    Qwen3 8B's are v2's seeds 0-7.
  - **The letter rule:** `b3_build.letter_of`. On v1's 1,590 Olmo rows it gives v1's own parsed letter in every case.
- **Code:** `m1_build.v1_letters`, `v2_letters`, `conf_read`, and the `conf` step. `b3_build.load_conf` now takes a
  model.
  - Tests first: 5 new, each failing first.
  - Mutations: 8 tried, and one survived (a cut row whose reply still parses). A case for it was added, so all 8
    are caught.
- **The read (19:42): τ = 6 on both models.**
  - Confident questions: 330 of 496 on Olmo, 422 on Qwen3 8B.
  - The modal answer at k = 8 is right on 82.5% and 85.8%.
  - On Qwen3 8B, level 4 passes (80%) and level 5 doesn't (61%), so τ is 6 there too.
- **Records:** M1's design (the note and its read), `results/m1_conf_<model>.json`, the results README, STATE,
  DAILY section 2, INDEX, LATEST, TODO D23, STATUS and the Gantt.

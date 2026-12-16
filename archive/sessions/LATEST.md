# Session log: research v2, Sol back; Qwen3 8B's dry runs and validation read; F's amendment 4 raises no flag on Qwen3 8B; Olmo's dry runs and M5's Qwen3 8B validation queued (2026-12-15 20:43 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-15](2026-12-15/DAILY_2026-12-15.md).
- **Previous log:** [2032](2026-12-15/2026-12-15_2032_A_research-v2-sol-down-m5-qwen-dry-run-ended.md) (Sol found unreachable).

## 0. Input (20:43)

- "Sol is reconnected, continue".

## 1. Sol (20:43)

- **The shared connection:** "Master running".
- **Live:** 4212303 (`v2-gen-fval-olmo`, B0 and B1's validation on Olmo), running from 16:15:57, 32:44 left. v1's
  `trackA-feeder` 460080 pending, not touched.
- **Ended while Sol was unreachable, each with exit 0:** 4207242 (15:18:00-15:32:18), 4206108 (16:10:59-16:36:49)
  and 4207699 (16:13:30-17:13:34). The `molt-*` jobs had ended or been cancelled (Ritik's; left alone).
- STATE's open question 13 is answered.

## 2. The three ended jobs, read (20:43-20:45)

- **4207242**, M5u and M5s on Qwen3 8B, dry: the check passed. Each arm 40 of 40 saved once, prompts equal to the
  Mac's, 40 stop, one request a run (no tool declared), 40 answered. 866.5 tokens/s; 0.238 GPU-hours.
- **4206108**, B3 on Qwen3 8B, dry, with the serving check: both checks passed. 0.431 GPU-hours.
  - **The runs:** 50 of 50 saved once, prompts equal to the Mac's, 45 answered.
  - **5 runs at the token cap**, all tool runs: 2 right, 3 wrong. B0's dry run had 0 of its 40 tool runs at the cap.
  - **B3's tool runs are longer:** 10,565 and 10,878 tokens on average, against B0's 5,470 and 7,404.
  - **The serving check** (`lora_check_4206108.json`), on adapter `6d0dca44…`, the runs' own:
    - D_ab 0.112 against D_cc 0.120, and G_ab 0.99: the served adapter is the trained one;
    - D_ac 2.500: the adapter is on;
    - G_cc 1.00 and D_ca 3.550: the base arm is the base;
    - the check's 10 runs saved.
- **4207699**, B0 and B1's validation on Qwen3 8B (1,600 runs, 2 shards): the check passed. 2.002 GPU-hours.
  - 1,600 of 1,600 saved once, prompts equal to the Mac's.
  - B0: 799 answered, 1 at the cap, 1 model call answered with a second round.
  - B1: 797 answered, 3 at the cap, 3 calls.
  - 0 errors.
- **Copied to the Mac:** 19 files (outputs, checks, job records, Slurm logs) to `results/research_v2/sol_out/fdry`
  and `sol_out/fval`. sha256 is the same on both sides for all 19.
- **Recorded:** the ledger's three rows (33.897 GPU-hours in all) and COMPUTE's job rows and budget.

## 3. F's amendment 4 on Qwen3 8B (20:45): no flag

`f_read.py power --out results/research_v2/sol_out/fval --model qwen3-8b`, numbers only, in
[`docs/research_v2/results/f_power_qwen3-8b.json`](../../docs/research_v2/results/f_power_qwen3-8b.json).

| | B0 | B1 |
|---|---|---|
| Adopted a wrong tool answer | 58.75% | 40.94% |
| a_c (right tool answer) | 98.4% | 96.3% |
| a_w (wrong tool answer) | 37.5% | 50.9% |
| No tool | 71.9% | 70.6% |

- **Adoption against v1:** B0's 58.75% is 1.30 times v1's base on F's channels (45.21%). The flag line is half
  v1's, 22.6%.
- **The room over B1**, (1 − r) × (B1's no-tool accuracy − its a_w): 17.7, 13.8, 9.8, 5.9 and 2.0 points at
  r = 0.1, 0.3, 0.5, 0.7 and 0.9. The flag is under 6 points at r = 0.3.
- **§5's test at 160 questions:** the smallest difference it detects is 4.9, 3.9, 3.0, 2.4 and 2.3 points. The power
  for 6 points is 0.93 to 1.00. The questions needed for 6 points are 107, 67, 40, 25 and 23.
- **So methods' full validation runs on Qwen3 8B may go in** once their dry runs are read. M5's dry run is read
  (§2).
- **The room is thin at high r:** 5.9 points at r = 0.7 and 2.0 at r = 0.9. v1's was 3.6 at r = 0.7. Amendment 4's
  flag looks only at r = 0.3, as it was fixed before the data.

## 4. Submitted (20:49), through `gate.py`

- **The gate counted a fourth class-QoS job:** `molt-pretrain` 4246130.
  - It is Ritik's, on `class_cse598fall2026`, under the QoS `class`, and started about 20:46.
  - By Ritik's 13:16 rule, a class-QoS job counts. It holds one of the 4 places and one of the 2 running; the QoS
    counts it per user too. It is left alone.
  - That left 2 places.
- **4247035** `v2-gen-fdryb3m5-olmo`, line `M5`: Olmo's dry runs together, out `out/fdry`.
  - The runs: B3 on v1's A40 adapter (`GEN_LORA=b3=/scratch/ragarw68/trackA/train/a40/final/adapter`, read only;
    gen.py checks its sha256 against the runs'), with its serving check
    (`LORA_CHECK=in/f/lorachk_olmo_dry5.jsonl.gz`); the blind runs; M5u and M5s. 170 runs, plus the check's 10.
  - 1 A100, 2:30, drain 15, `GEN_CHECK=1`.
  - **Booked whole to M5,** so the capped line is counted high, never low. The other systems' share by tokens is
    recorded when it ends.
- **4247054** `v2-gen-fvalm5-qwen3-8b`, line `M5`: M5u and M5s's validation on Qwen3 8B (1,280 runs). 2 A100s,
  2:30, drain 10, out `out/fval`, `GEN_CHECK=1`.
- **The gate's output:** "Live: 2 (2 running), 11.5 GPU-hours requested", then "Live: 3 (2 running), 14". Both
  pending at 20:49 (Priority).
- **Not chained yet:** a continuation of 4212303. At 20:46 it had B0's 800 runs saved and B1's 724 of 800, with
  the drain begun. It is read when it ends, and chained then if short.
- **Waiting for a place:** B3's validation on Qwen3 8B, and Qwen3 8B's blind dry run.
- **The watcher** polls squeue every 3 minutes and reports when a v2 job leaves.

## 5. Records

- **STATE:** the header; the Running block; amendment 4's result; question 13 struck; next on Sol.
- **COMPUTE:**
  - the budget: 33.90; M5 0.238; Bval 3.510;
  - the three job rows;
  - the QoS note: a molt job under `class` counts.
- **The ledger:** three rows.
- **`results/README.md`:** the power file.
- **Pronouns:** research v2's active records had guessed pronouns for Ritik. COMPUTE, today's logs and DAILY, TODO
  D23 and two INDEX rows now use the name.
  - Not changed: Dec 13's logs (the record as written then), and one line of F's pre-registration (amendment 3: "after
    his review of E1"), left as committed rather than edited after the data.
- **No code changed;** Sol's code is 3555865, as before.

## 6. Next

1. **When 4212303 ends:**
   - read its check, copy its outputs and add it to the ledger;
   - chain a continuation if it's short;
   - run amendment 4 on Olmo.
2. **As places free:** B3's validation on Qwen3 8B, then Qwen3 8B's blind dry run.
3. **When 4247035 ends:** read Olmo's B3 serving check, the blind runs, and M5's Olmo dry run. Then:
   - M3a's dry runs, once the blind dry runs are read;
   - Olmo's methods' full validation runs, once amendment 4 has run on Olmo.
4. **When 4247054 ends:** read M5's validation on Qwen3 8B. M5's verdict waits for B3's validation (S1–S3).

## 7. Budget

- **The ledger:** 33.90 of 800 GPU-hours.
  - M5: 0.238 of its 150.
  - Bval: 3.510 (no cap of its own).
- **Live jobs, counted at their limits:** 4212303 10, 4247035 2.5, 4247054 5.0.

## 8. The watcher (21:04): Olmo's validation read; amendment 4 on Olmo at the line; two more jobs in

No message from Ritik: the watcher reported that 4212303 had left the queue.

- **4212303**, B0 and B1's validation on Olmo: COMPLETED 21:02:56, exit 0. 9.566 GPU-hours.
  - The check passed: 1,600 of 1,600 saved once, prompts equal to the Mac's.
  - B0: 796 answered (3 at the cap, 1 still calling the tool after its rounds).
  - B1: 797 answered (1 at the cap, 2 still calling).
  - 0 errors, 0 lost. No continuation needed.
  - 8 files on the Mac, sha256 matching. The ledger and COMPUTE: 43.46 of 800.
- **F's amendment 4 on Olmo (21:05; `results/f_power_olmo.json`): no flag, but at the line.**

  | | B0 | B1 |
  |---|---|---|
  | Adopted a wrong tool answer | 34.38% | 26.25% |
  | a_c | 87.8% | 85.0% |
  | a_w | 48.1% | 52.5% |
  | No tool | 63.1% | 61.3% |

  - B0's adoption is 0.76 times v1's 45.21%. The flag line is 22.6%.
  - The room over B1: 7.9, **6.1**, 4.4, 2.6 and 0.9 points at r = 0.1, 0.3, 0.5, 0.7 and 0.9. The flag is under 6
    at r = 0.3, so it isn't raised, by 0.1 point.
  - §5's test at 160 questions detects 4.9, 4.0, 3.4, 3.3 and 3.7 points. The power for 6 points is 0.93 to 1.00.
  - **What it means:** a method's gain over B1 from taking B1's no-tool accuracy when the tool is wrong is bounded by
    the room. On Olmo a 6-point gain is out of reach from r = 0.5 up and only just within reach at 0.3. v1's room
    was 8.3 at r = 0.3.
  - **Reported to Ritik.** The pre-set rule holds unless Ritik says otherwise. No Olmo method's full validation run
    is ready before 4247035 is read.
- **The molt jobs:** Ritik's `molt-pretrain` 4246130 ended 21:05:31, freeing a running place.
- **Submitted through `gate.py`:**
  - **21:05, 4248885** `v2-gen-fvalb3-qwen3-8b`, line `Bval`: B3's validation on Qwen3 8B (800 runs). 2 A100s,
    3:30, drain 30 (B3's runs are long: 10,500 tokens on average in its dry run, some at the cap), out `out/fval`.
    - No serving check in this job: it passed in 4206108 on the same adapter, and every run records the adapter's
      sha256.
    - The ledger row for 4212303 was synced first, so the gate counted it.
  - **21:06, 4248909** `v2-gen-fdryblind-qwen3-8b`, line `Bval`: Qwen3 8B's blind dry run (40 runs). 1 A100, 0:45,
    drain 10, out `out/fdry`.
- **Live at 21:06:** 4247035 (running), 4247054 (pending, start about 21:15), 4248885 and 4248909 (pending). All 4
  places are in use.


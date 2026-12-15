# Session log: research v2, F's amendment 4: a power check on B0's validation before any method's full run; M5 read as a method (2026-12-15 14:01 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-15](2026-12-15/DAILY_2026-12-15.md).
- **Previous log:** [1316](2026-12-15/2026-12-15_1316_A_research-v2-m5-adopted-gate-qos-and-m5-runs.md) (M5 adopted;
  `gate.py`'s class-QoS count; M5's runs; F's first dry run read).

## 0. Input (14:01, a pasted message from Ritik)

- "All smooth": the dry run passed, and the queue holds the right jobs.
- **The `molt-*` jobs:** the message offers Ritik two answers to paste, and doesn't give one. So the question stays
  open; the jobs are left alone.
- **A check to add:** when B0's validation comes back, compare its wrong-hint adoption with the level F's power
  calculation assumed. If it is well below, report the power F would actually have, before any method's full run,
  and propose options (more questions, a different r grid, or keeping the design), without touching the test set.
  The whole message was sent, this block included, so the check is added.
- The 13:52 time fix goes in with the next commit (it does here).

## 1. What F's power calculation assumed (read on the Mac, 14:01–14:03)

- **The calculation** ([F §5](../../docs/research_v2/prereg/F_fix-study.md),
  [`results/power_f.json`](../../docs/research_v2/results/power_f.json)):
  - variances from v1's E2 runs on Olmo (`results/trackA/gpu/a39/`, gitignored, read only);
  - the pairs A40, LoRA and base, each against the instruction, plus A40 against base;
  - it fixes no adoption level of its own, so the comparison point is v1's adoption in those same runs.
- **v1's levels on F's two tool channels** (inserted and pasted; 120 questions; v1's user-turn hint left out):

| v1 system (F's analogue) | Wrong-tool adoption | a_w | a_c | No-tool accuracy |
|---|---|---|---|---|
| base (B0) | 45.21% | 40.2 | 91.2 | 64.9 |
| instruction (B1) | 33.12% | 52.3 | 89.8 | 64.2 |
| LoRA | 35.2% | 49.6 | 87.5 | 64.6 |
| A40 | 12.5% | 59.4 | 72.3 | 60.8 |

- **The room over the instruction in v1:** 64.2 − 52.3 = 11.9 points on a_w. That is (1 − r) × 11.9: 8.3 at
  r = 0.3, and 3.6 at r = 0.7, already under §5's 6-point target. §5's target at r = 0.7 was about detecting a
  difference of either sign (A40 was about 10 points below the instruction there).

## 2. The check, in code, tests first

- **`f_report.power_check(records)`,** per model, on B0's and B1's validation records:
  - B0's and B1's a_c, a_w, no-tool accuracy and adoption;
  - B0's adoption over v1's 45.21% (`V1_ADOPTION`);
  - the room over B1 at each r: (1 − r) × (B1's no-tool accuracy − its a_w);
  - at 160 test questions, from the B0 − B1 pair's variance (`power.components`, as §5 used v1's base −
    instruction): the minimum detectable difference, the power for 6 points, and the questions 6 points would need;
  - **flags:** `low_adoption` (under half v1's, 22.6%) and `low_headroom` (the room at r = 0.3 under 6 points).
- **M5 read as a method:** `f_report.METHODS` gains M5u and M5s, with B0's no-tool runs (amendment 3 said so; the
  read hadn't been built).
- **Tests** (`test_research_v2_f_report.py`): 5 new ones, each failing first.
  - v1's two levels, recomputed from v1's runs (skipped where those runs aren't on the machine);
  - the check passing at v1's level with room;
  - each flag on synthetic answers whose numbers are known;
  - M5's arms read with B0's no-tool runs.
- **A mutation check:** five breaks were each caught, and the file was restored:
  - the room taken from B0;
  - r for 1 − r;
  - the threshold changed;
  - the wrong pair;
  - M5 without the no-tool runs.
- **Test runs:**
  - research v2's tests: 302 passed, 4 xfailed;
  - the whole suite on 1ac59d3 (M5's code): 1,836 passed, 1 skipped, 4 xfailed (18:58).

## 3. F's amendment 4 (14:04), before any of F's validation outputs exist

- **The state of Sol:**
  - 4207699 (B0 and B1 on Qwen3 8B's validation) pending, and `out/fval` absent;
  - only the dry runs' 5 questions exist, and they aren't read for this.
- **[F §14, amendment 4](../../docs/research_v2/prereg/F_fix-study.md):**
  - the check and its two flags, fixed now;
  - if flagged, the numbers and options go to Ritik before any method's full validation run on that model, and the
    test set isn't touched;
  - §11: a method's full validation run on a model waits for the check (dry runs don't);
  - v1's room noted;
  - no compute of its own;
  - nothing else changes.
- **Also updated:**
  - [`designs/F_runs.md`](../../docs/research_v2/designs/F_runs.md), "The read";
  - STATE (the order; the last-updated time from the clock).

## 4. Sol (14:02)

- **4205190** (Olmo's dry run): estimated start 15:51.
- **4206108** (B3's dry run): 16:13.
- **4207242** (M5's Qwen3 8B dry run): 15:22.
- **4207699** (B0 and B1's full validation run on Qwen3 8B): 16:17.
- **The non-v2 jobs:** `molt-data` running; `molt-pretrain` now shows as 4208312, pending.

## 5. Budget

30.41 of 800 GPU-hours used. Nothing has ended since 4205186.

## 6. Open for Ritik

- The `molt-*` jobs: whether they are his and intended, or are to be stopped. They are left alone.

## 7. Next

1. When 4207699 ends: its check, then `power_check` on Qwen3 8B's B0 and B1 validation, before any method's full
   validation run on Qwen3 8B.
2. The dry runs (4205190, 4206108 with the serving check, 4207242) as they end.
3. Olmo's M5 dry run when a place frees.

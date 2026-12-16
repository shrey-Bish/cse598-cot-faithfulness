# Session log: research v2, Olmo not flagged (Ritik); F's note 5: the room over B1 and the share of it captured, descriptive only (2026-12-15 21:19 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-15](DAILY_2026-12-15.md).
- **Previous log:** [2043](2026-12-15_2043_A_research-v2-sol-back-qwen-read-power-check-no-flag.md) (Sol back;
  Qwen3 8B read; amendment 4 on both models).
- **Next log:** [Dec 16, 0839](../2026-12-16/2026-12-16_0839_A_research-v2-note-5-committed-sol-down.md). This session
  stopped at about 21:25, before its commit. The work below was committed there.

## 0. Input (21:19)

A pasted message, acted on as Ritik's:
- **"Keep the rule: don't treat Olmo as flagged."** 6.1 passes the line fixed before any data.
- **Two additions, before any method's Olmo validation is read, changing no rule:**
  1. a dated note in F: Olmo's room over B1 at each r, and that "with 160 questions, detectable gains on Olmo are
     limited to r <= 0.3";
  2. a descriptive measure for both models, the share of the room captured = (method − B1) / room at each r, with
     intervals. It is reported beside the pre-registered read and never used for a verdict.

## 1. Checked first (21:19-21:22)

- **No method validation output existed.** M5's Qwen3 8B validation (4247054) was pending, with squeue's estimated
  start 00:20, and `out/fval` held only B0's and B1's runs.
- **The paste's "limited to r <= 0.3" was close but not exact.** On Olmo:
  - at r = 0.5 the room (4.4 points) is above the smallest difference 160 questions detect (3.4);
  - so a method that captures about 78% of the room or more is still detectable there;
  - at r = 0.7 (room 2.6, MDE 3.3) and r = 0.9 (0.9, 3.7) it isn't.
  - The note says so exactly. A 6-point gain fits within the room only at r ≤ 0.3.

## 2. The share of the room captured: `f_report.room_share` (tests first)

- **The measure:** (EA_M(r) − EA_B1(r)) / room(r), where room(r) = (1 − r) × (B1's no-tool accuracy − its a_w),
  amendment 4's room.
- **Its interval:** the same questions as `ea.boot_ea_diff`, with its resamples (seed 0, the same draw order). So it
  sits beside S1–S3's differences.
- **No share** when the room is 0.
- **No interval** when more than 2.5% of the resamples have no room. Within that, a resample with no room counts as
  an infinite share of its difference's sign.
- **It can pass 1 or fall below 0,** since the numerator carries r × (a_c(M) − a_c(B1)).
- **`summary`** adds it to each method's numbers as `room_share`. The reading and the verdict are unchanged, which a
  test checks.
- **`f_read.py room --out DIR --model M`:** B1's room with its interval, on validation only.
- **Tests:** 5 in `test_research_v2_f_report.py` and 1 in `test_research_v2_f_read.py`, each seen failing first.
- **Mutations:** 7 (5 of `room_share`, 2 of `f_read.room`), each caught.
- **research v2's tests and the record checks:** 329 passed, 4 xfailed.

## 3. F's note 5 (written 21:23)

- **Recorded:**
  - B1's room with 95% intervals and the MDE, on both models (`results/f_room_olmo.json`,
    `f_room_qwen3-8b.json`): Olmo 7.9 [2.5, 13.8], 6.1 [2.0, 10.7], 4.4 [1.4, 7.7], 2.6 [0.8, 4.6] and 0.9 [0.3, 1.5]
    points at r = 0.1 to 0.9; Qwen3 8B 17.7 to 2.0;
  - what it means for Olmo, and the limits of that reading (the a_c channel; the MDE from the B0 − B1 pair; 80
    questions);
  - the measure.
- **Nothing changes:** §8, §9 and amendment 4's flags.
- **F_runs.md** describes the measure.

## 4. On Sol, 21:22-21:24 (read only)

- **4248909** (Qwen3 8B's blind dry run) COMPLETED 21:08:15-21:20:40. The check passed: 40 of 40 saved once and
  answered.
- **Six new `molt-pretrain` jobs of Ritik's,** under the QoS `class` on `class_cse598fall2026`: two running, four
  pending.
  - `gate.py` counts them, by Ritik's 13:16 rule. With 9 class-QoS jobs live, it refuses any new v2 job.
  - Three jobs ran at once (two molt jobs and 4247035), so the QoS's running limit isn't 2 per user, as assumed.
- **4247035** was running; 4247054 and 4248885 were pending.

## 5. Stopped

The session stopped at about 21:25: the tests had passed and the note was written, but nothing was committed. The
commit and the records are in the [next log](../2026-12-16/2026-12-16_0839_A_research-v2-note-5-committed-sol-down.md).

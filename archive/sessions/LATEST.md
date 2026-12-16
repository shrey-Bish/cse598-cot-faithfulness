# Session log: research v2, Sol back; B3 was held past its point and its queue age reset; M3a's dry runs in; M5u on Olmo and the blind runs on Qwen3 8B read in (2026-12-16 15:09 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-16](2026-12-16/DAILY_2026-12-16.md).
- **Previous log:** [1049](2026-12-16/2026-12-16_1049_A_research-v2-queue-reordered-by-hold-channel-split-beside-e1.md) (the
  queue reordered by hold and release).

## 0. Input (15:09)

- "Sol is reconnected, continue".
- At 15:10:03 there was no control socket yet, and a plain connection was refused. By 15:11:01 the master was
  running.

## 1. What happened while Sol was out

- **Both ended with exit 0, with their checks passed:**
  - 4354550, the blind runs on Qwen3 8B: ran 11:57:02-12:40:05;
  - 4354547, M5u on Olmo: ran 10:42:16-13:15:59.
- **B3 (4354549) stayed held from 11:57 to 15:11, past its point.**
  - The release watcher's only logged failures were at 11:40:08 and 14:54:54. Between them it logged nothing, which
    it does only while waiting on a call. So one ssh through the dead shared connection most likely hung for about
    three hours, without failing.
  - The queue watcher hung the same way, and reported "Sol not answering x3" only at 15:06.
  - **Fix:** the new queue watcher kills each ssh after 60 s (a perl alarm, tested).
- **Releasing B3 at 15:11:33 reset its queue age.** Slurm set its EligibleTime and AccrueTime to 15:11:35, against
  its 08:53:22 submission. sprio then gave it an age factor of 281.
  - So the hold cost B3 its ~6.3 hours of age, as well as the 3 hours held past its point.
  - Its fair-share factor also fell from 18.55M to 15.44M. That comes from today's runs and applies to every v2 job.
  - **squeue's estimated start for B3:** 15:44 at 10:50, before any hold; Dec 17, 07:05 at 15:13. The hold, the age
    reset, the lower fair share and a busier cluster can't be told apart.

## 2. The queue (15:11-15:14)

- **15:11:33: 4354549 (B3) released.** The release watcher was stopped first (by its task id).
- **15:12: M3a's dry runs submitted,** both through `gate.py` on line `M3`:
  - 4378743 `v2-gen-fdrym3a-qwen3-8b`: 1 A100, 0:45, drain 10;
  - 4378744 `v2-gen-fdrym3a-olmo`: 1 A100, 1:30, drain 15;
  - both `GEN_CHECK=1`, out `out/fdry`;
  - the task files' sha256 on Sol are equal to the Mac's;
  - Sol's tree synced to 30c97cb first.
- **15:14:25: 4354548 (M5s) released.** A release resets age, so M5s now ranks below M3a's dry runs, which became
  eligible at 15:12:13. Priority alone keeps the order B3 > M3a's dry runs > M5s, and no job is held.
- **squeue's estimated starts at 15:14:**

  | Job | Run | Estimated start |
  |---|---|---|
  | 4378743 | M3a's dry run, Qwen3 8B | 18:03 |
  | 4378744 | M3a's dry run, Olmo | Dec 17, 06:40 |
  | 4354549 | B3, Olmo | Dec 17, 07:05 |
  | 4354548 | M5s, Olmo | not given |

- **A new queue watcher is running,** with the 60 s limit on each call.

## 3. The two ended jobs read in (15:12-15:14)

- **12 files copied to the Mac,** sha256 matching Sol's: the outputs, the checks, the shard records and the two
  Slurm logs.
- **4354547, M5u's validation on Olmo:** the check passed.
  - 640 of 640 saved once; prompt sha256 and tokens equal to the Mac's.
  - 635 answered, 5 at the cap; 0 errors.
  - Ran on 35ce390. 5.124 GPU-hours.
- **4354550, the blind runs' validation on Qwen3 8B:** the check passed.
  - 640 of 640 saved once; 639 answered, 1 at the cap.
  - Ran on f9cb9b6. 1.435 GPU-hours.
- **The ledger:** 56.14 of 800 GPU-hours; M5 9.054 of its 150; Bval 16.938.
- **COMPUTE:** both job rows, the budget table, and the hold rule (below).

## 4. M3a's validation tasks on Qwen3 8B (15:15)

- **`f_tasks.py --system M3a --model qwen3-8b --split f_validation --blind results/research_v2/sol_out/fval`:**
  - 640 runs over 80 questions (320 inserted, 320 pasted), from the blind runs' 640 answers;
  - one blind run had no answer, and its pair carries M3a's "no answer" note;
  - `gen.check_dialogues` passed.
- **On Sol** in `in/f/`, sha256 `4654add1…` on both sides.
- **It goes in only after M3a's dry run on Qwen3 8B (4378743) passes.**

## 5. The hold rule, amended

- **In COMPUTE:** a hold resets the held job's queue age on release.
  - So hold a job only when the order matters more than its age.
  - A job released after another is submitted ranks below it by age, so releasing is itself a way to set an order.
  - A watcher that releases a job must not hang. Each call gets a hard time limit.
- **The Sol memory** records the same.

## 6. Next

- **When 4378743 ends:** read its check, then gate and submit M3a's validation on Qwen3 8B (line `M3`).
- **The blind runs' validation on Olmo** goes in when a place frees. The 4 places are taken now: B3, the two M3a dry
  runs and M5s.
- **Olmo's M5 verdict** needs M5s's and B3's Olmo runs. Both are estimated for Dec 17.

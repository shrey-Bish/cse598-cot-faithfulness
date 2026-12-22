# Session log: research v2, a review of the whole of v2: F's deferral frontier, the queue, questions 28-30 (2026-12-22 11:25 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-22](2026-12-22/DAILY_2026-12-22.md).
- **Previous log:** [1112](2026-12-22/2026-12-22_1112_A_research-v2-m1-qwen-job2-sft.md) (Qwen3 8B's M1 job 2 passed; its training
  set assembled; its SFT in).
- **Time of the prompt:** it came after the last commit (e076604, 11:20:48). The review's first timed read was at
  11:25:27, so the log is named for that.

## 0. Input

- "Recheck the whole V2 again and see if we are going in the right direction or not, are we able to do anything
  worthy or improving anything, we need to do our best."

## 1. An independent read

- **The setup:** an agent given only the documents (PLAN, STATE, the pre-registrations, results, the M1 and M3
  designs, COMPUTE, RELATED, v1's one-page summary). It was read-only, with no Sol access, no git changes and no keys.
- **Its verdict:** the direction is sound and the question answerable.
  - **The strongest findings in hand:** E1 (role, not style or authority, drives deference, in 5 of 6 settings read)
    and the trade-off's replication on fresh items.
  - **The calendar is the main risk.**
- **Its ranking by value:** the baselines' test, E1 (Olmo and the patching) and M1 on Qwen3 8B high; M1 on Olmo
  medium; M3a's Olmo test, M3b, M3c and E2 low.
- **Its proposals:**
  - an amendment to §11 so the test needn't wait for every verdict;
  - cuts by amendment;
  - analysis that needs no GPU.
- **Checked against the files:**
  - §9's gate and §11's order match `prereg/F_fix-study.md` (lines 213-222, 231-242);
  - M3a's Olmo margins (+2.1 against B1 and −1.1 against B3 at r = 0.1; −0.9 against B1 at 0.9) match
    `results/f_validation_olmo.json`.
- **Stale or wrong:**
  - it put Olmo's M1 job 1 at about 20 GPU-hours left; it's about 4-7 (log 1002, section 7);
  - it ranked M1 on Olmo below Qwen3 8B. The frontier below says Olmo is where M1 can pass.

## 2. F's deferral frontier (11:29-11:35; exploratory, validation only, no GPU)

- **The question:** how far could "defer only when unsure" get? That is M1's target policy and the idea behind M3.
- **First run:** a scratchpad script (11:29).
- **Then made a tracked analysis:**
  - the tests first (`tests/test_research_v2_f_frontier.py`), seen failing (the module didn't exist);
  - then `research_v2/f_frontier.py`: 14 tests passed;
  - mutations: 10 of 14 caught at first. 4 more tests (only B1 failing; both baselines in the worst margin; `best` on
    policies that differ; `sample(0)`) brought it to 14 of 14, and 18 tests.
- **The numbers:** `results/f_frontier_qwen3-8b.json`, `f_frontier_olmo.json`, and the note
  `results/f_frontier_note.md`.
- **Qwen3 8B: no policy passes §9.** That covers modal(1-10) and sample(0-9). The best is sample(6), whose worst margin
  is −6.1 points; the gate allows −2. To accept a right tool as often as B1, a policy defers on about a third of the
  runs, and a_w falls to 0.60, where the gate needs about 0.66. The oracle passes (a_c 1.000, a_w 0.734).
- **Olmo: 5 of 20 policies pass,** with worst margins from −1.3 to +0.25. M1's τ (6 of 8) lies between modal(7)
  (passes) and modal(8) (−2.6).
- **Mistakes fixed in the note before the commit:**
  - "passes by 0 to 3 points" was wrong: the passing margins are −1.3 to +0.25;
  - "M3a and M4 sit below this frontier" didn't hold, since their a_c is above every frontier point.

## 3. The queue (11:25-11:31)

- **GPU-hours v2 got a day** (sacct, by each job's run time): Dec 13-18: 7.6, 22.6, 15.1, 11.4, 18.3, 30.5. Dec 19-21:
  2.6, 5.8, 0.1.
- **Priority** (`scontrol show config`):
  - QoS weight 2×10^8 (`class` scores 0), fair-share 10^8, age 10^7 at 7 days;
  - usage halves every 7 days.
- **Fair-share** (`sshare`): v2's account 0.093; the other course account 0.047. Top pending A100 jobs score about
  99.8 million, v2's 9.3-12.9 million (`sprio`).
- **Waits since Dec 19:**
  - every 1-hour 1-GPU job started within 30 minutes (27 s, 53 s, 28.5 min);
  - the 4-hour 1-GPU jobs waited about 20 hours;
  - the 8-hour and 2-GPU ones have waited 25-60 hours so far. So v2 starts mainly by backfill.
- **The molt jobs** use the other course account but the same QoS, so its per-user limits (2 running) are shared. None
  runs now.
- **4823495's limit shortened to 2:00 at 11:31:24.**
  - The rule allows it: `scontrol update ... TimeLimit`, allowed for a pending job by the Sol rule; it keeps the job's
    age.
  - Why it's safe: the training should take about 1:40, and Slurm's warning signal saves a checkpoint 5 minutes before
    the limit.
  - The older pending jobs are left as they are, for question 28.

## 4. Questions for Ritik (STATE)

- **28:** shorten the three older pending jobs to 2:00, cut long work into 1-2 hour chunks, and raise v2's places
  from 4 to 8 (recommended), or keep the shapes.
- **29:** cut M3c on both models, M3b on Qwen3 8B and E2, by dated amendments (recommended), or keep them.
- **30:** an amendment to §11 so the baselines' test runs may be generated before every verdict, unread until Phase 5
  (recommended), or keep §11.
- **Still open:** 4 (E5's second labeller, needed before F's test is read), 7 (the allocation's end), 24, 25 and 26.

## 5. Records

- STATE (summary, the review in Running, questions 28-30, the experiments table), COMPUTE (the SFT's limit),
  `results/README.md`, the frontier's note and JSONs, this log, DAILY, INDEX, LATEST, TODO D23, STATUS and the Gantt.

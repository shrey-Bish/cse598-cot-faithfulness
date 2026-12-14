# Session log: research v2, Sol reconnected, the read-only checks (2026-12-13 17:32 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-13](2026-12-13/DAILY_2026-12-13.md).
- **Previous log:** [0211](2026-12-13/2026-12-13_0211_A_research-v2-phase1.md).
- **On Sol, only reads:** no submit, no cancel, no file written. No GPU-hour (0 of 800).

## 0. Input

**Ritik:** "done Reconnect Sol: run ssh -fN login.sol.rc.asu.edu". This is question 1 of STATE.md. Questions 2 (the
accounts) and 3 (the Sol rule) are still open, so only reads were done.

## 1. What was read

- **The connection:** `ssh -O check login.sol.rc.asu.edu`: "Master running". Every command used `BatchMode`, so
  nothing could ask for a password.
- **The accounts**
  - **Associations:** `grp_hdavulcu` (never used), plus four course accounts:
    - `class_cse59888883fall2026`;
    - `class_cse598fall2026`;
    - `class_cse57268549fall2026`;
    - `class_cse579spring2026`.
  - **None has limits of its own.** All four use the QoS `class`. Its limits apply per user, across the four:
    - 2 running jobs;
    - 10 submitted;
    - 960 running GPU-minutes;
    - per job: 24 h, 4 GPUs, 32 CPUs, 320 GB.
  - These are written into [`COMPUTE.md`](../../docs/research_v2/COMPUTE.md) and `accounts.conf`'s comments. No
    account row was added: none has a permission noted.
- **The queue:** one job, 460080 `trackA-feeder`. This is v1's scrontab feeder (Nov 4).
  - It runs `sol_feeder.py --once` every 5 minutes on `class_cse59888883fall2026`, with 1 CPU for 10 minutes.
  - Its log shows "0 submitted" at every tick up to 17:35.
  - It is v1's, so it was left alone (STATE question 6).
- **v1's kit** (versions from the installed packages' metadata):
  - `envs/olmo-vllm`: vllm 0.31.0, torch 2.13.0, transformers 5.17.0;
  - `envs/olmo`: torch 2.14.1+cu130, transformers 5.18.0, peft 0.21.2, accelerate 1.15.0. No trl.
- **The weights** (`/scratch/ragarw68/hf`):
  - Olmo 3 7B Think `d97e442` and Qwen3 8B `b968826`: F §4's revisions, so no amendment.
  - Gemma 4 26B-A4B-it `4d7ae49`, downloaded Nov 3, with both weight files present. This went into E1's amendment 2.
    No login is needed.
- **`/scratch`:** 95% full, 199 TB free. `/scratch/ragarw68/cse598-v2` doesn't exist.

## 2. One slip, no harm done

- **What happened:** importing vLLM on the login node to read its version ran past 2 minutes. I stopped that check. To
  clear its leftover remote Python, I ran `pkill -u $USER -f` with the import's text.
- **The effect:** that pattern also matched the shell running the `pkill` itself, so the ssh call ended with code
  255.
- **No harm:** the shared connection stayed up, and no process of mine is left on Sol. Only my own processes could
  match.
- **Then:** the versions were read from the packages' metadata instead.

## 3. What it means for the plan

- **Concurrency:** at most 2 jobs run at once, not the brief's 4, and other course accounts don't change that.
- **Throughput:** with 1-GPU jobs, at most 48 GPU-hours a day, so at least 17 days for the 800-hour budget. 4-GPU jobs
  of 2 hours could go up to four times faster, if the queue lets them.
- **The bench should measure the rate per job at 1 and at 4 GPUs.** PLAN's schedule is replaced by what it measures.

## 4. Waiting for Ritik

1. **Question 2, the accounts.**
   - Which of the four course accounts may research v2 submit to?
   - Who gave the permission, and until when?
2. **Question 3, the Sol rule.** Research v2 would:
   - write in `/scratch/ragarw68/cse598-v2` (the code folder, a new trl environment there);
   - submit and cancel its own jobs.

   v1's folders stay read-only.
3. **Question 6, v1's feeder.** Stop it, or keep it?
4. **E1's Voyager dry run:** his go.

## 5. Next, once 1–2 are answered

STATE.md's steps:
1. (c) the code folder and the trl environment;
2. (d) the smoke jobs, through `gate.py`;
3. (e) the bench.

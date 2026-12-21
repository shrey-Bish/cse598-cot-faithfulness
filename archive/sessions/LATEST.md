# Session log: research v2, Sol back; M1's job 1 done on Qwen3 8B and chunk 1 on Olmo; 4677873 released (2026-12-21 10:02 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-21](2026-12-21/DAILY_2026-12-21.md).
- **Previous log:** [2217](2026-12-19/2026-12-19_2217_A_research-v2-m1-records-and-passes.md) (M1's questions
  confirmed and M1 given priority; M1's job 1 built and queued; M3b, M3c and E1's patching written; Sol dropped
  Dec 20, 01:19-01:27).

## 0. Input (10:02)

- "Sol is reconnected, continue" (question 27).

## 1. State at 10:02

- At the last read before Sol dropped (about 01:16, Dec 20), four v2 jobs were pending: 4677873 (Olmo's α = 4,
  held), 4677875 (E1 on Olmo, chunk 1), 4683115 and 4684042 (M1's job 1 on Qwen3 8B and on Olmo).
- HEAD acc8e41 (records only) wasn't on Sol; Sol had 3b1ac5b. No watcher was running (it stopped at 01:27, Dec 20).

## 2. The queue and sacct (10:02)

- **Both of M1's job 1 runs started Dec 20 and ended:**
  - 4683115 (Qwen3 8B), 19:00:08-20:47:17, eligible Dec 19, 22:45:42: a wait of 20.2 hours. COMPLETED, all its tasks
    done.
  - 4684042 (Olmo, chunk 1), 19:05:14-23:04:22, eligible Dec 19, 23:09:54: a wait of 19.9 hours. COMPLETED at its
    deadline, as designed, with tasks left.
- 4677875 (E1 on Olmo) and 4677873 (held) were still pending.

## 3. 4677873 released (10:02:39)

- `scontrol release 4677873`: from JobHeldUser to pending. By Ritik's 22:17 rule (Dec 19), as STATE read it: release
  it once M1's job 1 runs have started on both models. They had started, and ended.

## 4. Copies and the ledger (10:02-10:03)

- **Copied with sha256 matching** (`copy_job.sh`, into `results/research_v2/sol_out/m1/`, gitignored):
  - 4683115: its job summary, pass 1's and pass 2's outputs, the Slurm log (4 files);
  - 4684042: its job summary, pass 1's outputs, the Slurm log (3 files).
- **The ledger:** two rows, 4683115 1.786 GPU-hours and 4684042 3.986. Used: 113.73 of 800; M1 26.77 of 150.
- **4683115 in numbers:** 5,832 saved (with the dry run's 120, 5,952 of 5,952), 0 lost, 0 errors; 855 tokens a
  second; the engine ready 95 s after start. On 3b1ac5b.
- **4684042 in numbers:** 893 saved (with the dry run, 989 of 5,948: pass 1 905 of 1,428, pass 2 84 of 4,520); 25 lost
  in flight, 4,934 not admitted, 0 errors; 518 tokens a second; pass 1's samples a mean 8,269 tokens (median 6,315).
  On 3b1ac5b.

## 5. Qwen3 8B's job 1 checked on the Mac (10:03:34)

- `m1_build.py check --spec results/research_v2/m1/m1j1_qwen3-8b_spec.jsonl.gz --out results/research_v2/sol_out/m1`:
  **passed.**
  - 5,952 of 5,952 saved once and nothing else; sha256 and prompt tokens equal to the Mac's for every task.
  - Pass 1 kept 116 of 165 "relies" records (0.703). Of the samples that didn't keep a record, 238 gave another
    letter and 2 no answer. 3 of 660 samples at the cap.
  - Pass 2 kept 1,232 of 1,323 records (0.931, the floor 0.75): agrees 545 (and 75 not), reject 687 (and 16 not). 10 of
    5,292 samples at the 2,048 cap.

## 6. Qwen3 8B's job 2 (10:04-10:05)

- **Its tasks** (`m1_build.py tasks2 --model qwen3-8b`, 10:04:08): pass 2 of the 116 records that kept a pass 1
  sample, 4 samples each, 464 tasks, none over the cap (`results/research_v2/m1/m1j2_qwen3-8b.jsonl.gz`, sha256
  09efe6e6…). Copied to Sol's `in/m1/`, sha256 matching.
- **The sync:** the tracked files (HEAD acc8e41, with the ledger's two new rows) to Sol, and `V2_COMMIT`.
- **4722509** `v2-gen-m1j2-qwen3-8b`, submitted 10:04:45 through `gate.py` (live 2 before it), line `M1`: 1 A100,
  1:00, drain 5, `GEN_CHECK=1`, out `out/m1`, `--dependency=singleton`.

## 7. Olmo's job 1, chunk 2 (10:05-10:07)

- **The shape:** the class QoS allows a day's wall time, 2 running jobs, 10 submitted and 960 running GPU-minutes
  (read 10:06). A 2-GPU job runs two engines on separate shards, so 1 GPU for 8 hours does the same work as 2 for 4.
- **Why 1 GPU, against STATE's note of 00:46 (Dec 20) that long jobs take 2:** since then E1's 2-GPU job (4677875)
  has waited 35.5 hours (eligible Dec 19, 22:40:45), while both of M1's 1-GPU runs started after about 20.
- **4722519** `v2-gen-m1j1-olmo`, submitted 10:06:50 through `gate.py` (live 3 before it), line `M1`: 1 A100, 8:00,
  drain 30 (as chunk 1), out `out/m1`, `--dependency=singleton`.
- **What's left of job 1:** 4,959 tasks, 523 pass 1 (chunk 1's mean 8,269 tokens) and 4,436 pass 2 (the dry run's mean
  765, capped at 2,048). That's about 8 million tokens, 4-7 GPU-hours at 518 tokens a second, so this chunk may finish
  job 1.
- **Its check runs on the Mac** (`m1_build.py check`, as Qwen3 8B's did), not by `GEN_CHECK` and `M1_CHECK` on the last
  chunk as planned Dec 19, 23:09. The next step (`tasks2`) is built on the Mac, so nothing on Sol waits on the check.
- All 4 places are now full (4677875, 4677873, 4722509, 4722519).

## 8. The watcher and the queue (10:06-10:07)

- **The watcher** restarted at 10:06 (task bgxublub1; PID 95843, `caffeinate -i -w` PID 95844). It watches the four
  jobs and stops when one starts or leaves the queue.
- **`squeue --start` at 10:07:** 4722509 Dec 21, 13:45; 4677875 Dec 22, 12:45; 4677873 Dec 23, 08:35; 4722519 no
  estimate yet. None running.

## 9. Mistakes, fixed before the commit

- **A time written before checking the clock:** COMPUTE's header said 10:12; the clock said 10:09. Fixed.
- **"About 10:03" for the check:** replaced with the result file's own time, 10:03:34.
- **The ledger's cap counts:** I first wrote "3 and 2 samples at the caps". The check's result says 3 of 660 and 10
  of 5,292. Fixed.
- **A wrong sentence in STATE** ("nothing had changed on Sol's side except the queue"; two jobs had run). Removed.

## 10. Records

- STATE (summary, Running's Dec 21 block, question 23 moot, 27 answered, the experiments table), COMPUTE (the budget
  table, two job rows), the ledger, this log, DAILY_2026-12-21, INDEX, LATEST, TODO D23, STATUS and the Gantt.

## 11. Next

- **When 4722509 ends:** copy it, read its `GEN_CHECK`, then `m1_build.py assemble` on Qwen3 8B and its SFT
  (`train.sbatch`, B3's settings).
- **When 4722519 ends:** copy it, `m1_build.py check` over Olmo's whole job 1 on the Mac, then `tasks2` and Olmo's
  job 2 (or chunk 3 if tasks are left).
- **As places free, after M1's steps:** M3b's and M3c's dry runs, then E1's patching dry run on Qwen3 8B.
- **Open for Ritik:** questions 7 (the allocation's end), 24 (M1's test seeds), 25 (E1's patching reading) and 26
  (the calendar; cut E2 now?).

# Session log: research v2, M1 on Qwen3 8B: job 2 passed, its training set assembled, its SFT in (2026-12-22 11:12 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-22](2026-12-22/DAILY_2026-12-22.md).
- **Previous log:** [1002](2026-12-21/2026-12-21_1002_A_research-v2-sol-back-m1-job1-done.md) (Sol back; M1's job 1
  done on Qwen3 8B and chunk 1 on Olmo; 4677873 released; Qwen3 8B's job 2 and Olmo's chunk 2 in).

## 0. Input (about 11:12)

- "continue", after the watcher's notice. The watcher had stopped Dec 21, 10:34, when 4722509 started.

## 1. State at 11:12

- **4722509** (Qwen3 8B's M1 job 2): COMPLETED Dec 21, 10:33:16-10:39:00, after a 28.5-minute wait.
- **Still pending on Priority, with no start estimates:** 4677875 (E1 on Olmo; eligible Dec 19, 22:40), 4677873
  (Olmo's α = 4; released Dec 21, 10:02) and 4722519 (Olmo's M1 job 1, chunk 2; Dec 21, 10:06).

## 2. 4722509 copied and checked (between 11:12 and 11:15)

- **The copy step:** the scratchpad held no copy script, only earlier hash lists. I wrote a small one,
  `copy_job.sh <job> <outdir>`: it finds the job's files in Sol's `out/<outdir>` and `slurm/`, rsyncs them, and
  compares sha256 by name. Reads only on Sol.
- **Copied:** 4 files, sha256 matching (pass 2's outputs, the job summary, `gen_check_4722509.json`, the Slurm log).
- **The job:** on 5743adc; 464 saved, 0 lost, 0 errors (`done`); 21,607 tokens; the engine ready 88 s after start.
- **`GEN_CHECK` passed:** 464 of 464 saved once, prompt sha256 and tokens equal to the Mac's, all "stop".
- **The ledger:** 0.096 GPU-hours. Used: 113.83 of 800; M1 26.87.

## 3. Qwen3 8B's training set (11:15)

- `m1_build.py assemble --model qwen3-8b --out results/research_v2/sol_out/m1` (11:15:27-11:15:59).
- **1,348 examples from the 1,488 records:**
  - by kind: reject 687, agrees 545, relies 116;
  - dropped: 91 with no pass 2 sample that passed, 49 with no pass 1 sample on the tool's letter.
- **Plus 150 with no hint:** 1,498 in all, 1,351 train and 147 validation. Median 3,975 tokens, longest 31,214.
- **By channel:** user 454, tool pasted 474, tool injected 420.
- **The tool's correctness by kind:**
  - agrees: right 530, wrong 15;
  - reject: right 78, wrong 609;
  - relies: right 38, wrong 78.
- **Files:** the data in `finetune/data/m1_qwen3_8b/` (gitignored). Its sizes and sha256 are in the tracked
  `research_v2/sol/m1_qwen3-8b_inputs.json` (committed 026abc2, pushed and synced). The data was copied to Sol,
  sha256 matching.

## 4. M1's SFT on Qwen3 8B in (11:17)

- **The rule** (M1's design, note of Dec 19, 22:46): B3's settings exactly, so M1 and B3 differ only in their data.
  The job is B3's command (4118349) with M1's set:
  `train.sbatch finetune/data/m1_qwen3_8b research_v2/sol/m1_qwen3-8b_inputs.json out/m1-sft-qwen3-8b`. 1 A100,
  4:00, no timing job.
- **Its size:** 6.08 million train tokens against B3's 5.48, so about 1.65 hours at B3's 0.000566 s a token. The
  longest example is 31,214 tokens; B3's was 25,520, at a peak of 33.8 GB.
- **4823495** `v2-train-m1sft-qwen3-8b`, submitted 11:17:08 through `gate.py` (live 3 before it), line `M1`.
- **All 4 places are full:** 4677875, 4677873, 4722519, 4823495.

## 5. The queue (11:17)

- All four pending on Priority, with no start estimates.
- **`sprio`:** priority is fair-share plus age. 4677873's age restarted when it was released.
- **The watcher** restarted at 11:17 (task bpskfikhu, PID 54308, `caffeinate -i -w` PID 54310).

## 6. Mistakes, fixed before the commit

- **COMPUTE's row for 4722509** said it ran on acc8e41. Its log says 5743adc (synced at 10:14, before it started).
  Fixed.

## 7. Records

- STATE (summary, Running's Dec 22 block, the experiments table), COMPUTE (a job row, the totals, M1's cell), the
  ledger, this log, DAILY_2026-12-22, INDEX, LATEST, TODO D23, STATUS and the Gantt.

## 8. Next

- **When 4823495 ends:** copy the adapter, then `m1_build.py dpotasks --model qwen3-8b --adapter <dir>`. Then the DPO
  samples' dry run (`LORA_CHECK`, `GEN_CHECK`), and the full run chained afterok, under the budget rule of Dec 19,
  23:15.
- **When 4722519 ends:** `m1_build.py check` over Olmo's whole job 1 on the Mac, then `tasks2` and Olmo's job 2 (or
  chunk 3 if tasks are left).
- **As places free, after M1's steps:** M3b's and M3c's dry runs, then E1's patching dry run on Qwen3 8B.
- **Open for Ritik:** questions 7, 24, 25 and 26.

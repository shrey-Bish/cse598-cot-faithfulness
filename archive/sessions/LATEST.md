# Session log: research v2, B3's dry run gates its full run (its own numbers check in the job, the full run chained afterok); the 49 records that would share a reasoning dropped, as v1's A40 never allowed it; the gated dry run passed and pass 2's full run is running (2026-12-14 14:15 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-14](2026-12-14/DAILY_2026-12-14.md).
- **Previous log:** [0857](2026-12-14/2026-12-14_0857_A_research-v2-reconnect-queue-chain.md) (its §12: B3's port built, pass 2
  submitted at 14:05 as a dry run and an afterany full run).

## 0. Input (14:15)

Ritik's message (pasted) asked for two changes before the full run:
1. **Let the dry run gate the full run.** Add the numbers-only check to the end of the dry run's job, exiting
   non-zero on a failure, and chain the full run with `--dependency=afterok`, not `afterany`. If the full run is
   already queued, cancel it and resubmit it that way.
2. **The 49 records that reuse a reasoning.** Check whether v1's A40 build allowed the same reuse:
   - if it did, note it in `designs/B_baselines.md`;
   - if it didn't, either drop those 49 records, or keep them and record the deviation there.
   Tell Ritik which, and why, before training.

It ended "Continue from STATE.md."

## 1. The 49 records: v1 never allowed it, so they are dropped (14:15-14:21)

- **v1's rule:** `finetune/make_bct.plan` gives each record of a question its own pass 1 seeds
  (`PASS1_SEED0 + 4j + s`, the record's index j). So no two records of a question start from one reasoning, and
  `tests/test_a40.py` checks the seeds are unique.
- **The decision: dropped.** Each would have shared a reasoning with an earlier record of its question.
  - Keeping them would train Qwen3 8B on one reasoning twice for a question, which Olmo's A40 never did.
  - Drawing them fresh samples would be a second change: new generation beyond the port.
- **By channel:** user 28 (22 wrong hints, 6 correct), pasted tool 14 (10, 4), inserted tool 7 (0, 7).
- **What goes to pass 2:** 1,367 records, so pass 2 has 5,468 tasks (1,367 × seeds 0-3), none over the cap. The plan's
  sha256 is `a1ae12d0…`.
- **Fixed in the design at 14:20,** before any pass 2 output was read: `designs/B_baselines.md`, the bullet "No two
  records of a question share a reasoning".

## 2. The gate (14:15-14:22)

- **`research_v2/b3_build.py check`** works from numbers only:
  - every task saved once;
  - each output's sha256 and vLLM's prompt tokens equal to the Mac's;
  - at least 75% of records keep a seed;
  - at most 25% of samples at the cap.
  It exits 1 on a failed rule. It loads neither `providers` nor `yaml`, which a subprocess test checks.
- **The rules were fixed in the design at 14:20,** before any output was read.
- **`sol/gen.sbatch`** runs the check at the end of the job when `B3_CHECK` names a spec. The check's failure fails
  the job.
- **Tests:** 18 for B3, all research v2 tests passing (213 then). Commit c362b84, pushed; Sol's code is at c362b84.
- **The old pair:**
  - 4106838 (the afterany full run, with the 5,664 tasks from before the drop) was cancelled while pending at
    14:16:41;
  - 4106070, the first dry run, had run 14:16:32-14:18:31 with the old script. The same 52 tasks. The new check,
    run on the Mac against the new dry spec, passed.
- **The new pair, submitted at 14:22:01 through `gate.py`:**
  - the dry run **4108707** with `B3_CHECK` (1 GPU, 0:30, drain 5, out `out/b3p2-dry2`);
  - the full run **4108710** (1 GPU, 3:00, drain 10, out `out/b3p2`), `Dependency=afterok:4108707`, which scontrol
    confirmed.

## 3. The gated dry run passed; the full run is running (14:22-14:27)

- **4108707** ran 14:22:21-14:23:59 on sg001 and COMPLETED, exit 0. Its in-job check report:
  - passed: 52 of 52 saved, 52 unique;
  - 0 sha256 and 0 prompt tokens differ;
  - 13 of 13 records kept, 0 samples at the cap, all "stop";
  - one sample failed: its final answer says neither stance.
  These are the same numbers as 4106070's. Its outputs are on the Mac, sha256 matching Sol's.
- **4108710** started at 14:24:08 on sg001, 9 s after 4108707 ended. No error in its log at 14:27.

## 4. Two faults found on the way, fixed (14:24-14:27)

- **The compute_plan tests still pinned the live 1-GPU median (0.25).** The 13:45 rewrite fixed only the 2-GPU part.
  The three new 1-GPU wait rows (11.12, 0.33, 0.15) moved the median to 0.32, so 2 tests failed. Both now take the
  median from the file, and the first two 1-GPU rows are pinned as the 2-GPU ones are. Nothing was committed while
  they failed.
- **`gate.py` printed only `afterany`.** 4108710 was submitted with `afterok` typed in by hand after the gate's ok.
  The gate's checks don't depend on the chain's kind, but the printed line didn't match what was submitted.
  `gate.py --ok` now prints `afterok` and refuses `--ok` without `--after`; the gate has 11 tests. The submit helper
  takes the dependency from the gate's output.
- **Tests:** all research v2 tests pass (214, 4 xfailed).

## 5. Records

- **`research_v2/sol/ledger.tsv`:** 25 rows, with 4106070 (0.033), 4106838 (cancelled, 0) and 4108707 (0.027) added.
  The total is 27.75 of 800: phase0 7.16, M1 20.53, B3 0.06.
- **`research_v2/sol/waits.tsv`:** rows for 4106070 (11.12 minutes), 4108707 (0.33) and 4108710 (0.15, from its
  dependency met).
- **COMPUTE:** the totals, a B3 line in the budget table (counted in the 800, no 150 of its own), the `--ok` rule,
  the 1-GPU waits (13, median 0.32) and the job rows.
- **STATE:** B3's section and the GPU-hours.
- **TODO** D23, STATUS and the Gantt.

## 6. Judgment calls

- **Dropped, not kept with a deviation,** for the two reasons in §1. Ritik's message allowed either.
- **The check's thresholds** (75% of records keep a seed, 25% of samples at the cap) were set by this session and
  fixed in the design before any output was read. They aren't v1's: v1's A40 had no dry run gate.

## 7. Waiting for Ritik

- Nothing blocks the work.
- **Training waits for:** 4108710's check, the assembly, and the training set copied to Sol. A short training job
  goes first.
- **Still open:** question 7 (the allocation's end date; planned through Dec 31) and question 4 (E5's second
  labeller).

## 8. Pass 2 done; the training set; the training queued (15:11-15:20; the watcher)

- **4108710 COMPLETED** (14:24:08-15:11:19 on sg001; 0.79 GPU-hours): 5,468 of 5,468 saved, 0 lost, 554 tok/s.
  - Its check on the Mac, against the full spec, **passed**:
    - 0 sha256 and 0 prompt tokens differ;
    - 1,318 of 1,367 records kept (96.4%);
    - 8 samples at the cap (0.1%);
    - every hinted kind kept, the fewest the inserted tool's correct hints (118 of 155).
  - Outputs on the Mac, sha256 matching Sol's.
- **The set** (`b3_build.py assemble`):
  - 1,464 examples: 1,311 train and 153 validation, from 283 and 32 questions with none in both;
  - 146 no-hint examples (a tenth);
  - tokens: median 3,590.5, max 25,520, none over 32,768;
  - plan sha256 unchanged (`a1ae12d0…`).
  - Its tracked inputs file was committed (e7ea51a) and the set copied to Sol, sha256 matching.
- **A label fault, fixed before the commit:** the assembly named the 49 sharing records "no pass 1 sample on the
  key", since both have no pass 1 seed, and `records_no_pass1` counted 58. `skip_reason` now tells them apart by
  the sample order (TDD; the plan's rows and sha256 unchanged).
  - Now: 9 with no pass 1 sample, 49 sharing a reasoning, 49 where no pass 2 sample passed.
  - The training set itself was right before the fix: neither kind was in it.
- **One target has a second `</think>`** in its final answer (an inserted-tool record, train; 1 of 1,464). v1's
  judge2 had no rule on it and changing a rule after the read would break the fixed-before-read rule, so it is
  kept, as v1 would have kept it.
- **The short job is v1's S1 timing:** `train_lora.py --timing N`, added with a test (020d80a). A `--max-steps` job
  reads the first steps in the shuffled order and may never meet the longest example (25,520 tokens), which sets the
  memory peak. The timing includes it and predicts the hours for 2 epochs.
- **Queued at 15:19 through `gate.py`:**
  - the timing 4117161 (1 GPU, 0:30, `--timing 12`);
  - the training 4117179 (1 GPU, 4:00), chained `afterok:4117161` (`gate.py --ok`), so it starts only if the
    longest fit. A resume job (afterany) is to be chained if the timing predicts more than about 3.5 hours.
- **GPU-hours:** 28.54 of 800 (B3 0.85).
- **Training started before Ritik's reply on the 49:** the 14:15 message asked to be told which, and why, before
  training, and the report at 14:31 did so. Proceeding was judged within Phase 2's go; if Ritik prefers keeping the
  49 with a deviation, the training is rerun (about 5 GPU-hours, PLAN §4).

## 9. The timing job failed at the model lookup; fixed and resubmitted (15:24-15:29; the watcher)

- **4117161 FAILED at 31 s** (15:19:44-15:20:15 on sg028; 0.009 GPU-hours), before any GPU work:
  - the inputs check passed (1,311 and 153 examples read);
  - then `snapshot()` raised: `snapshot_download(local_files_only=True)` (huggingface_hub 1.33.0) refuses a cached
    snapshot missing any repo file, and v1's Qwen3 8B cache lacks `.gitattributes`, `LICENSE` and `README.md`;
  - the config, the index, its 5 shards and the tokenizer are all there.
- **The afterok chain held:** Slurm cancelled the training 4117179 at 15:20:15 while it was pending, so it never
  started.
- **Why the tests missed it:** the end-to-end test passed `--model`, so `snapshot()` was never run.
- **Fix (TDD, 7decf40):** `snapshot()` takes the cached folder (`try_to_load_from_cache` on `config.json`) and
  checks the files the model needs, naming any that is missing. Two tests use a fake cache. It resolved Sol's real
  cache to `b968826d…` on the login node (a quick read, no bytecode written) before the retry.
- **Also fixed:** the 14:24 CLI test compared the printed median (2 places) with the unrounded one. An even count of
  1-GPU rows gave 0.325 against the printed 0.33. It now rounds as printed.
- **Tests:** all research v2 tests pass (217, 4 xfailed).
- **Resubmitted at 15:27 through `gate.py`** (each a first retry):
  - the timing 4118342 (1 GPU, 0:30);
  - the training 4118349 (1 GPU, 4:00), `afterok:4118342`.
- **GPU-hours:** 28.54 of 800 (B3 0.86).
- **A time slip:** e5b09ec's message says 15:21, but `date` read 15:20:38 before it.

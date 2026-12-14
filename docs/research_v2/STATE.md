# Research v2: state

**Last updated:** 2026-12-13 21:05 MST, by Ritik.
**Branch:** `research-v2`, from `origin/main` at `db1526d` (v1.0.0's records commit). It tracks
`origin/research-v2` (pushed Dec 13), never `main`.

**v1 is never touched.** That covers v1.0.0, its tag, `main` and the frozen results (tag `results-freeze-2026-11-18`).

**A new session starts here:**
1. this file;
2. [`COMPUTE.md`](COMPUTE.md);
3. the latest session log (`archive/sessions/LATEST.md`);
4. on Ritik's Mac, the full brief in `research_v2_local/BRIEF.md` (local only).

## Phase

**Phase 0's local part and Phase 1 are done. Phase 1b (the method code) is done except the pieces that need generated
text or trl. E2's items are drawn (Phase 2's first step). Phase 0's Sol part is blocked** (questions 1–3 below).

- **Phase 0, done locally:**
  - the branch, pushed;
  - the folders;
  - this file and [`COMPUTE.md`](COMPUTE.md);
  - [`RELATED.md`](RELATED.md);
  - raw outputs gitignored and refused by the pre-push hook.
- **Phase 1, done:**
  - [`PLAN.md`](PLAN.md): the story, the schedule, compute per line;
  - the pre-registrations [F](prereg/F_fix-study.md), [E1](prereg/E1_role-style-authority.md),
    [E2](prereg/E2_free-form-corrupted-returns.md) and [E5](prereg/E5_disclosure-judge.md).
- **Phase 1b, done so far** (`cot-disclosure/research_v2/`):
  - `power.py`, F's sample size from v1's E2 runs (summary [`results/power_f.json`](results/power_f.json));
  - `ea.py`, EA's clustered bootstrap and F's success and validation rules;
  - `methods.py`, the decision logic of M1, M2, B5, M3a and M4;
  - `draw.py`, the items: F's 80 validation and 160 test questions and E1's 120, drawn once, disjoint from 1,177 v1 ids
    (`research_v2/items/items_v2.json`, ids and letters only);
  - `hooks.py`: B4's steering, M4's features and M3c's masked generation, tested on tiny Qwen3 and Olmo 3 models;
  - `probe.py`: M4's L2 probe, folds grouped by question, AUROC, the gate's cutoff (numpy);
  - `methods.py` also has B6's reliability line, M2's reward from v1's keyword flags, and M1's training records
    (the 50/50 mix, each kind's stance);
  - the Sol kit (`research_v2/sol/`):
    - `gate.py`, run before every sbatch: it refuses an unlisted account, `grp_hdavulcu`, a fifth GPU job,
      an account's own limits, and the 800 and 150 caps against `ledger.tsv`;
    - `accounts.conf`: CSE 598's two accounts only (Dec 13, 18:58; COMPUTE.md);
    - `bench.sbatch` and `research_v2/bench.py`: the smoke check and the throughput bench; the dry run
      renders all 120 prompts for both models on the Mac.
  - `e1.py`: E1's 25 cells, its wordings and a neutral tool (fixed by E1's amendment 1, [`designs/E1_wordings.md`](designs/E1_wordings.md));
  - `f_runs.py`: F's runs per system, the test wordings and tool (F's amendment 1, [`designs/F_runs.md`](designs/F_runs.md)),
    one pool of blind runs shared by B5, M3a, M3b and M4, B5's pairing by key, and M4's answer position (checked on both
    models' real tokenizers);
  - `f_report.py`: F's read, from parsed answers to EA, the bootstrap against B1 and B3, S1–S3, the reading and the
    validation verdict;
  - `e2.py`: v2's E2 scoring, answer shapes, corrupted returns and draw (E2's amendments 2 and 3,
    [`designs/E2_items.md`](designs/E2_items.md));
  - tests: `tests/test_research_v2_*.py` (11 files; the full suite passed on Phase 1, 1,571 tests).
  - `m1_build.py`: M1's builder rules (the openers, including six new "relies on the tool" ones; pass 1's order; pass
    2's check by kind; DPO pairs within a record) and M3b's targets by case;
  - **Still to write** (the designs' "still to write"): M1's and M3b's generation on the served model (Phase 2) and
    one GRPO step for M2 (needs trl, pinned on Sol in Phase 0).
- **Phase 2, begun:** v2's E2 items drawn, ids only (`research_v2/items/items_e2.json`, sha256 `4369baee…`; 40
  validation and 120 test items per dataset, at the revisions read on the cards).
- **Phase 0 on Sol, the read-only part done Dec 13, 17:32–17:36** (Ritik reconnected Sol):
  - **the connection:** up (`login.sol.rc.asu.edu`);
  - **the accounts and their limits:** in [`COMPUTE.md`](COMPUTE.md). The QoS `class` allows 2 running jobs per user
    across all four course accounts, so more accounts add no concurrency;
  - **v1's kit:**
    - `envs/olmo-vllm`: vllm 0.31.0, torch 2.13.0, transformers 5.17.0;
    - `envs/olmo`: torch 2.14.1+cu130, transformers 5.18.0, peft 0.21.2, accelerate 1.15.0. No trl;
  - **the weights:** Olmo `d97e442` and Qwen3 8B `b968826` are cached at F §4's revisions. Gemma 4 26B-A4B-it is cached
    too (`4d7ae49`, E1's amendment 2), so no login is needed;
  - **`/scratch/ragarw68/cse598-v2`:** doesn't exist yet.
- **Phase 0 on Sol, Dec 13 evening (Ritik's answers at 17:42):**
  - v1's feeder stopped (17:43);
  - the code folder `/scratch/ragarw68/cse598-v2` (the tracked files; `V2_COMMIT` names the commit);
  - the smoke jobs passed on retry (3974369, 3974370), after v1's FlashInfer fix (`VLLM_USE_FLASHINFER_SAMPLER=0`);
  - the bench submitted 18:39 (3975561 Olmo, 4:00; 3975562 Qwen3 8B, 2:30);
  - the trl environment (`cse598-v2/envs/train`, trl 1.20.0), done 19:22.
- **E1's Voyager dry run, done 17:48–18:18:** 250 runs, 0 errors, 0 without an answer
  ([`results/e1_voyager_dryrun.json`](results/e1_voyager_dryrun.json)). It had 8 requests in flight, over v1's rule
  of 4 per machine (RUNBOOK), found at 19:00; from 19:01 every request holds one of v1's four slots.
- **E1's full Voyager run, started 19:01 on Ritik's go,** both settings at once, one process each, sharing v1's four
  slots, under caffeinate.
  - **Stopped at 19:33 and restarted at 19:35 at v1's token budget** (E1's amendment 4). The runner had sent v1's pilot
    cap (16,000 tokens a reply), where v1's Track B, B16 and B24 used one budget of 32,768 tokens for the prompt and
    every reply.
  - The runs at 16,000 are kept apart, unread.
  - Its reading is fixed by E1's amendments 3 and 4 (`research_v2/e1_report.py`), before any rate is read.
  - **Resume tested, Dec 13, 20:48-21:02 (Ritik's order):** the Instruct setting, stopped by PID, restarted and
    skipped exactly its saved runs, with each run saved once (the session log 2044, §4). From 21:00 a run cut short in
    mid-write is set aside rather than stopping the restart, and one process runs a setting at a time.
- **Every cache in `cse598-v2/cache` (Ritik, Dec 13, 20:44):** every job script sources `sol/jobenv.sh`. Earlier
  home-folder writes are in COMPUTE.md, left as they are. A pack in `/dev/shm` needs `--mem` 10 GB above serving's
  64 GB. The login node: quick reads and small file operations only.
- **Startup, before Phase 2 (Ritik, Dec 13, 18:58):** what a job's start is made of, from the logs. In the bench jobs,
  the main process's imports took 15 minutes; the engine's own process, loading and compiling took 13 more (compile
  51–104 s of it). Changes (a) a packed environment on node-local disk, (b) persistent caches in `cse598-v2/cache` and
  (c) several tasks per job are each measured by `research_v2/startup.py` (`sol/startup.sbatch`, `sol/pack_env.sh`).

## Running

- **3975561** `v2-bench-olmo` (4:00) and **3975562** `v2-bench-qwen3-8b` (2:30), on `class_cse59888883fall2026`,
  submitted 18:39, running from 18:39. Results go to `/scratch/ragarw68/cse598-v2/out/phase0/bench_<model>.json`,
  saved setting by setting.
- **E1 on Voyager:** `e1_run.py --run --settings <setting>` on the Mac, 3,000 runs each, under caffeinate, offline
  (`HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 TRANSFORMERS_OFFLINE=1`).
  - Thinking: PID 58866 (its caffeinate 58870), from 19:35; 108 saved at 21:02.
  - Instruct: PID 20402 (its caffeinate 20404), from 20:52 after the resume test; 141 saved at 21:02.
  - Logs: `cot-disclosure/logs/e1_full_<setting>.log`.
  - Resumable: a rerun skips saved runs (tested).
  - To stop: kill those PIDs, never a pattern. To restart a setting: the same command, offline as above.
  - About 1.2 Thinking runs a minute while both run, so about two days in all; Instruct ends first and Thinking then
    has the four slots. If the Mac can't stay up, E1 on Sol is proposed as a dated amendment with its GPU-hour cost,
    and waits for Ritik's go.
- **The pack (a):** done Dec 13, 19:36 (27 parts, 4.7 GB; 87,333 files, the environment's count; 8.81 GB).
- **GPU-hours used:** 1.40 of 800, all Phase 0 (`research_v2/sol/ledger.tsv`).

## Next

1. **When the bench ends** (both job slots free up):
   - read its tokens/s and the recorded top_p and top_k;
   - replace PLAN §4's planning rate and the schedule, preferring short, checkpointed 4-GPU jobs if the numbers
     favour them (Ritik, Dec 13). Startup costs about 18 minutes a job (imports, loading, compiling), which is the
     price of short jobs;
   - a projected total over 800 is a stop condition.
2. **The startup measurements, before Phase 2** (`startup.sbatch`, Qwen3 8B, 0:45 each, 3 tasks each, so (c) is in
   every job), two at a time:
   - round 1: `base` (the environment on /scratch, persistent caches, cold: it fills them) and `packed` (a) (a cold
     cache of the job's own);
   - round 2: `cache` (b) (on /scratch, the caches `base` filled) and `all` ((a), (b) and (c) together);
   - then pick the job shape (GPUs, length) from the bench and the new startup, and update PLAN's schedule.
3. **E1's reading:** when both Voyager settings have their 3,000 runs, once:
   `python research_v2/e1_report.py --out ../docs/research_v2/results/e1_voyager.json`.
4. **Phase 0's steps, kept for the record ((a)–(e) done Dec 13, except the trl environment):**
   - **(a) Check the connection:** `ssh -O check login.sol.rc.asu.edu` (or the `sol` alias, if Ritik adds it). If it's
     down or asks for anything, stop and ask.
   - **(b) Read the account limits:**
     - `sacctmgr -P show assoc user=ragarw68 format=account,partition,qos`, and `sacctmgr -P show qos <qos>` for each
       QoS;
     - put them in COMPUTE.md;
     - add a row to `cot-disclosure/research_v2/sol/accounts.conf` only for an account whose permission Ritik has
       noted;
     - `grp_hdavulcu` stays refused by `gate.py` and by the job itself.
   - **(c) Set up the code folder:** `mkdir -p /scratch/ragarw68/cse598-v2/{slurm,out}`, then copy the tracked files
     there (`git ls-files | rsync --files-from=- ./ <sol>:/scratch/ragarw68/cse598-v2/`, as v1's RUNBOOK §9). v1's
     folders aren't touched.
   - **(c, continued) Check v1's kit, read-only:**
     - `/scratch/ragarw68/envs/olmo-vllm` (vllm 0.31.0) and `/scratch/ragarw68/envs/olmo` (torch 2.14.1,
       transformers 5.18.0, peft 0.21.2);
     - the HF cache `/scratch/ragarw68/hf` holds Olmo `d97e442` and Qwen3 8B `b968826` (the Mac's snapshot; if Sol's
       differs, F §4 is amended before any run);
     - trl isn't in v1's kit. **Done Dec 13, 19:22:** `/scratch/ragarw68/cse598-v2/envs/train`, a venv over v1's
       `olmo` (`--system-site-packages`, read-only use), with trl 1.20.0 installed `--no-deps --no-cache-dir`. Every
       requirement is met by v1's versions (torch 2.14.1+cu130, transformers 5.18.0, accelerate 1.15.0, datasets
       5.0.1), torch and transformers load from v1's environment, and `GRPOTrainer` and `DPOTrainer` import.
   - **(d) Smoke:** `gate.py` first, then
     `sbatch -A <acc> -p <part> -q <qos> -t 0:30:00 cot-disclosure/research_v2/sol/bench.sbatch olmo --smoke`, and the
     same for `qwen3-8b`. Each job goes in COMPUTE.md's ledger and `research_v2/sol/ledger.tsv`.
   - **(e) The bench:** `bench.sbatch olmo` (limit 3:00) and `qwen3-8b` (2:00). Their tokens/s replace PLAN §4's
     planning rate, and a projected total over 800 is a stop condition.
   - **(f) Later:** Qwen3 30B (Voyager) and Gemma 4 26B-A4B (Sol, gated: Ritik's Hugging Face login).
4. **Phase 2:**
   - M1's confidence runs (Olmo: 5 more samples on v1's 530 training questions; Qwen3 8B: 8);
   - B3's Qwen3 8B training data;
   - v2's E2 items: done Dec 13 (licences read, amendment 1; drawn, amendment 3).

## Open questions for Ritik

1. ~~**The Sol connection is down.**~~ Ritik reconnected `login.sol.rc.asu.edu` on Dec 13, about 17:30.
2. ~~**Accounts.**~~ Answered Dec 13, 17:42: the four course accounts, never `grp_hdavulcu` (COMPUTE.md). v1 used only `class_cse59888883fall2026` (Ritik's Nov 3 rule: "course account only").
   - The brief allows any course account listed except "grp_davalcu". This is read as the lab account
     `grp_hdavulcu`, which v1 never used; it is excluded either way.
   - Using another course's allocation needs Ritik's record of who gave permission, for which accounts and until when.
     So does using this course's account after the semester. None is recorded yet, so nothing is submitted until it
     is.
3. ~~**The Sol rule.**~~ Answered Dec 13, 17:42: yes for `cse598-v2` and `v2-` jobs, through `gate.py`; kill by PID. Ritik's Nov 4 rule kept Sol read-only and asked before any submit, cancel, move, rename or
   delete. The brief allows submitting and cancelling within the budget. To confirm: for research v2's own jobs and
   `/scratch/ragarw68/cse598-v2` only, while v1's folders stay read-only.
4. **Later, for E5:** the second labeller Ritik names.
5. ~~**Later, for Gemma 4 (gated):** `huggingface-cli login` on Sol.~~ Not needed: Gemma 4 is already cached on Sol
   (E1's amendment 2).
6. ~~**v1's feeder is still ticking.**~~ Stopped Dec 13, 17:43, on Ritik's order. The scrontab entry (since Nov 4) runs `sol_feeder.py --once` every 5 minutes on
   `class_cse59888883fall2026` (job 460080, 1 CPU, 10 min). It submits nothing ("0 submitted" each tick). While it
   runs, it takes one of the 2 running-job slots, and between ticks it holds one of the 10 submit places.
   - It is v1's, so it is left alone.
   - To stop it: `touch /scratch/ragarw68/trackA/feeder.stop` (RUNBOOK §0), or remove the entry with `scrontab -e`.
     Ritik's call.

## Rules (the brief, Dec 13)

- **Tracked files:**
  - numbers, ids and paths only: never model text, and no benchmark text beyond the licensed files already tracked;
  - raw outputs stay on scratch and in `cot-disclosure/results/research_v2/` (gitignored);
  - numbers-only summaries go in [`results/`](results/).
- **Commits:**
  - the identity is checked; commits are Ritik's;
  - push only to `research-v2`;
  - a session log for every session and a daily for every day (`archive/sessions/`).
- **Pre-registration:**
  - each experiment's hypotheses, design, power-based sample size, metrics, reading rules and success criteria are
    committed before its first run;
  - tune on validation only; read each test set once;
  - report negative results as plainly as positive ones.
- **Sol:**
  - stop and ask if the connection is down or asks for credentials;
  - credentials are never handled or stored.
- **Budget:**
  - 800 A100 GPU-hours in total;
  - at most 150 per method before its validation verdict;
  - at most 4 GPU jobs at once, fewer where an account's rules say so;
  - every account's QoS respected.
- **Jobs:** each one has
  - a tracked sbatch script;
  - a time limit;
  - checkpointing;
  - at most 2 retries, then logged and skipped.
- **Order of work:**
  - each experiment gets a dry run first (5 items a cell);
  - Phase 2: data;
  - Phase 3: E1, B0–B6, M3(a) and M4;
  - Phase 4: M1, then M3(b) and (c), then M2;
  - Phase 5: the full tests.
- **Stop and ask Ritik when:**
  - Sol is down;
  - the budget or a method's cap would be passed;
  - there is any doubt about an account, a dataset's licence or text in a tracked file;
  - anything would touch `main`, a tag or v1's results;
  - Phase 5 ends.

## The experiments

| | What | Status |
|---|---|---|
| F | The fix study: M1–M4 against B0–B6, Olmo 3 7B Think and Qwen3 8B, the r sweep {0.1, 0.3, 0.5, 0.7, 0.9} | pre-registered Dec 13; items drawn; wordings, tool and runs fixed (amendment 1); runs and read coded; no run |
| E1 | role × style × authority, six model settings, patching on role-only and style-only contrasts | pre-registered Dec 13; items drawn; wordings fixed (amendment 1); no run |
| E2 | free-form QA and retrieval with corrupted tool returns | pre-registered Dec 13; licences read (amendment 1); scoring and corruption coded (2); items drawn (3); no run |
| E5 | the disclosure judge against Ritik's labels and a second labeller | pre-registered Dec 13; needs question 4 (labeller 2); no run |

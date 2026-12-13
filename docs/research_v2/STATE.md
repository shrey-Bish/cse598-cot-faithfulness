# Research v2: state

**Last updated:** 2026-12-13 02:10 MST, by Ritik.
**Branch:** `research-v2`, from `origin/main` at `db1526d` (v1.0.0's records commit). It tracks no upstream, so a
bare push can't reach `main`.

**v1 is never touched.** That covers v1.0.0, its tag, `main` and the frozen results (tag `results-freeze-2026-11-18`).

**A new session starts here:**
1. this file;
2. [`COMPUTE.md`](COMPUTE.md);
3. the latest session log (`archive/sessions/LATEST.md`);
4. on Ritik's Mac, the full brief in `research_v2_local/BRIEF.md` (local only).

## Phase

**Phase 0, setup.**

- **Done locally:**
  - the branch;
  - the folders (`prereg/`, `designs/`, `results/`);
  - this file and [`COMPUTE.md`](COMPUTE.md);
  - [`RELATED.md`](RELATED.md), the seven papers;
  - raw outputs kept local: `cot-disclosure/results/research_v2/` is gitignored and refused by the pre-push hook.
- **Not started, blocked on Sol** (questions 1–3 below):
  - the environment;
  - the weights;
  - the smoke jobs;
  - the account list.

## Running

Nothing. No Sol job has been submitted in this phase. GPU-hours used: 0 of 800.

## Next

1. **When Sol is reachable and questions 2–3 are answered:**
   - list the associations (`sacctmgr show assoc user=$USER format=account,partition,qos`) and each QoS's limits;
   - put them in [`COMPUTE.md`](COMPUTE.md).
2. **`/scratch/ragarw68/cse598-v2`:**
   - the code (tracked files only);
   - an environment: v1's kit (`finetune/gpu/requirements-sol.txt`) plus trl, vllm and peft at pinned versions,
     recorded here;
   - `HF_HOME` in scratch.
3. **Weights:**
   - Olmo 3 7B Think (v1's snapshot `d97e442`) and Qwen3 8B;
   - then Qwen3 30B (Thinking, Instruct) and Gemma 4 for evaluation;
   - one 1-GPU smoke job per model.
4. **Phase 1, which needs no Sol and can start before step 1:**
   - `PLAN.md`;
   - the pre-registrations F, E1, E2 and E5, with sample sizes from power calculations on v1's effects (F28, F41, F44,
     F38, F35, F40).
5. **What RELATED.md changes for Phase 1:**
   - 2609.05587 already tried GRPO, steering and reliability labels, with limited gains;
   - its probes separate correct from corrupted tool returns at AUROC 0.993–1.000;
   - so F's pre-registration should test two M4 probe targets (hint-driven; tool-wrong);
   - and it should name the trade-off and the r sweep as the contribution.

## Open questions for Ritik

1. **The Sol connection is down** (02:04 Dec 13: no control socket). Also, no `sol` alias exists. The shared-connection
   settings are under `Host login.sol.rc.asu.edu` (`ControlPersist 5h`), so either reconnect that host or add the
   alias.
2. **Accounts.** v1 used only `class_cse59888883fall2026` (Ritik's Nov 3 rule: "course account only").
   - The brief allows any course account listed except "grp_davalcu". This is read as the lab account
     `grp_hdavulcu`, which v1 never used; it is excluded either way.
   - Using another course's allocation needs Ritik's record of who gave permission, for which accounts and until when.
     So does using this course's account after the semester. None is recorded yet, so nothing is submitted until it
     is.
3. **The Sol rule.** Ritik's Nov 4 rule kept Sol read-only and asked before any submit, cancel, move, rename or
   delete. The brief allows submitting and cancelling within the budget. To confirm: for research v2's own jobs and
   `/scratch/ragarw68/cse598-v2` only, while v1's folders stay read-only.
4. **Later, for E5:** the second labeller Ritik names.
5. **Later, for Gemma 4 (gated):** `huggingface-cli login` on Sol, by Ritik. The token stays in his home directory,
   never in the repo.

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
| F | The fix study: M1–M4 against B0–B6, Olmo 3 7B Think and Qwen3 8B, the r sweep {0.1, 0.3, 0.5, 0.7, 0.9} | not pre-registered |
| E1 | role × style × authority, six model settings, patching on role-only and style-only contrasts | not pre-registered |
| E2 | free-form QA and retrieval with corrupted tool returns | not pre-registered |
| E5 | the disclosure judge against Ritik's labels and a second labeller | not pre-registered; needs question 4 |

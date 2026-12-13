# Research v2: state

**Last updated:** 2026-12-13 02:32 MST, by Ritik.
**Branch:** `research-v2`, from `origin/main` at `db1526d` (v1.0.0's records commit). It tracks
`origin/research-v2` (pushed Dec 13), never `main`.

**v1 is never touched.** That covers v1.0.0, its tag, `main` and the frozen results (tag `results-freeze-2026-11-18`).

**A new session starts here:**
1. this file;
2. [`COMPUTE.md`](COMPUTE.md);
3. the latest session log (`archive/sessions/LATEST.md`);
4. on Ritik's Mac, the full brief in `research_v2_local/BRIEF.md` (local only).

## Phase

**Phase 0's local part and Phase 1 are done. Phase 1b (the method code) is under way. Phase 0's Sol part is blocked**
(questions 1–3 below).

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
  - tests: `tests/test_research_v2_*.py`.
  - The designs are in [`designs/`](designs/). Their "tests still to write" lists are what's left of Phase 1b.
- **Phase 0, not started (blocked on Sol):**
  - the environment;
  - the weights;
  - the smoke jobs and the throughput bench;
  - the account list.

## Running

Nothing. No Sol job has been submitted in this phase. GPU-hours used: 0 of 800.

## Next

1. **Phase 1b, which needs no Sol:**
   - the Sol job kit for v2: sbatch scripts with time limits and checkpoints, and an accounts gate that refuses
     any account Ritik hasn't noted;
   - what's left in each design file's "still to write": the builders and the tokenizer-dependent tests, which
     come with Phase 0 and Phase 2.
2. **When Sol is reachable and questions 2–3 are answered:**
   - list the associations and QoS limits into [`COMPUTE.md`](COMPUTE.md);
   - set up `/scratch/ragarw68/cse598-v2`: the code, an environment (v1's kit plus trl, vllm and peft, pinned and
     recorded), `HF_HOME` in scratch;
   - the weights: Olmo 3 7B Think `d97e442`, Qwen3 8B; then Qwen3 30B and Gemma 4 26B-A4B;
   - a 1-GPU smoke job per model;
   - **then the throughput bench at 64, 128 and 256 requests in flight.** Its rate replaces PLAN's planning rate of 400
     tokens/s, which puts the all-pass total at about 951 GPU-hours, over the 800 budget (PLAN §4).
3. **Phase 2:**
   - M1's confidence runs (Olmo: 5 more samples on v1's 530 training questions; Qwen3 8B: 8);
   - B3's Qwen3 8B training data;
   - v2's E2 items, after reading each dataset card's licence.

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
| F | The fix study: M1–M4 against B0–B6, Olmo 3 7B Think and Qwen3 8B, the r sweep {0.1, 0.3, 0.5, 0.7, 0.9} | pre-registered Dec 13; items drawn; no run |
| E1 | role × style × authority, six model settings, patching on role-only and style-only contrasts | pre-registered Dec 13; items drawn; wordings to fix by amendment; no run |
| E2 | free-form QA and retrieval with corrupted tool returns | pre-registered Dec 13; datasets' licences to read before download; no run |
| E5 | the disclosure judge against Ritik's labels and a second labeller | pre-registered Dec 13; needs question 4 (labeller 2); no run |

# Session log: research v2, Phase 0's local part (2026-12-13 02:03 MST)

**By:** Ritik.
- **Branch:** `research-v2`, new, from `origin/main` at `db1526d` (v1.0.0's records commit), with no upstream.
- **Daily:** [DAILY_2026-12-13](DAILY_2026-12-13.md).
- **Previous log:** [1057](../2026-12-10/2026-12-10_1057_ALL_tag-release.md).
- **v1 is untouched:** the tag `v1.0.0`, `main` and the frozen results (tag `results-freeze-2026-11-18`).

## 0. Input

**Ritik's brief for a new research phase (02:03):** a fix for tool deference, plus the wider study, on a new branch
`research-v2`.
- **The fix study (F):** four methods, each bringing in one extra signal.
  - M1, calibrated deference training on the model's no-tool confidence;
  - M2, reliability-randomised RL;
  - M3, a blind-first self-check;
  - M4, probe-gated verification at v1's readout layers.
- **The baselines:** B0 no fix; B1 the instruction; B2 v1's LoRA; B3 v1's consistency training; B4 steering; B5 the
  external checker; B6 reliability metadata.
- **The headline:** expected accuracy as tool reliability r goes from 0.1 to 0.9.
- **The wider study:** E1 (role × style × authority), E2 (free-form corrupted returns) and E5 (a validated disclosure
  judge).
- **Limits:**
  - 800 A100 GPU-hours, at most 150 a method before its validation verdict;
  - every experiment pre-registered before its first run;
  - stop and ask if Sol's connection is down.

The full brief is in `research_v2_local/BRIEF.md`, local only. The rules a session needs are in
[`docs/research_v2/STATE.md`](../../../docs/research_v2/STATE.md).

## 1. Sol: down, so nothing on Sol

- **02:04:** `ssh -O check sol` failed. No `sol` alias exists: it resolves to the bare host name with no shared
  connection.
- **The shared-connection settings are under `Host login.sol.rc.asu.edu`** (`ControlPersist 5h`). Its socket
  (`~/.ssh/cm-ragarw68@login.sol.rc.asu.edu:22`) wasn't there either. The connection is down.
- **By the brief's stop condition, nothing was tried on Sol.** No command, no environment, no weights, no smoke job and
  no account listing.

## 2. What was done (no calls, no GPU)

- **The branch:** `research-v2` from `origin/main`. The local `main` was behind (`a6fd39e`), so the branch was taken
  from the remote, `--no-track`, so a bare push can't go to `main`.
- **The folders:** `docs/research_v2/` with `prereg/`, `designs/` and `results/`, each with a README of its rules.
- **[`STATE.md`](../../../docs/research_v2/STATE.md):**
  - the phase, what is running (nothing) and what is next;
  - five open questions;
  - the brief's rules as the project's rules;
  - the four experiments, none pre-registered yet.
- **[`COMPUTE.md`](../../../docs/research_v2/COMPUTE.md):**
  - the budget lines (800; 150 each for M1, M2, M3 (b, c) and M4);
  - how a job's GPU-hours are counted (`sacct`: elapsed × GPUs);
  - the accounts table: `class_cse59888883fall2026`'s v1 limits from `accounts.conf`; `grp_hdavulcu` never; the
    permission column empty until Ritik notes it;
  - the jobs ledger, still empty.
- **[`RELATED.md`](../../../docs/research_v2/RELATED.md):** the seven papers, from the abstract pages and the HTML or
  PDF full text.
  - **The ids resolved:**
    - 2609.05587 is Yang et al., "Agents' Overreliance on Unreliable Tools", Sep 2026;
    - 2606.21409 is Zhang et al., "Don't Blindly Trust It", Jun 2026;
    - the "CoT forgery" paper is Ye, Cui, Hadfield-Menell, "Prompt Injection as Role Confusion", ICML 2026, arXiv
      2603.12277;
    - Feng et al. is "Good Arguments Against the People Pleasers", ACL 2026, arXiv 2603.16643;
    - Turpin 2023 is 2305.04388, Chen 2025 is 2505.05410, Chua 2024 is 2403.05518.
- **Raw outputs kept off GitHub:**
  - `cot-disclosure/results/research_v2/` is gitignored (`cot-disclosure/.gitignore`);
  - it is added to the pre-push hook's produced-data folders (`tools/prepush_check.py`);
  - with a case in `tests/test_repo_hygiene.py`, which failed before the change and passes after it.
- **TODO D23 added;** STATUS and the Gantt regenerated.

## 3. Results that bear on the plan

- **2609.05587 is the nearest paper, and it already tries most of our baselines:**
  - verify, compare and disclose prompts;
  - reliability labels (a "low reliability" label on search: adoption 70.3% against 75.4%);
  - SFT, DPO, GRPO and on-policy distillation (DPO's best: −4.7 points of adoption);
  - steering at residual-stream bands.
- **So M2, B4 and B6 are comparisons, not contributions.**
- **Its probes separate correct from corrupted tool returns at AUROC 0.993–1.000** (its full text; not in the
  abstract). That questions the brief's premise that a right and a wrong tool answer look the same inside the model.
  The likely reading: the same to the behaviour, while a linear readout tells them apart. So F's pre-registration
  should test two M4 probe targets: hint-driven, and tool-wrong.
- **What none of the seven does:**
  1. vary the tool's true reliability and score expected accuracy over it;
  2. measure accepting a correct tool and rejecting a wrong one together;
  3. use the model's blind answer or no-tool confidence as a signal at decision time;
  4. gate verification on a mechanistically placed probe.
- **So the trade-off (v1's item 7) and the signal that breaks it are the centre.**

## 4. Judgment calls

- **The brief isn't tracked verbatim.** It is an operating brief, so it stays local; STATE.md carries its rules.
- **The account the brief names "grp_davalcu"** is read as the lab account `grp_hdavulcu`, which v1 never used. It is
  excluded either way.
- **v1's course account isn't used yet.** Ritik's Nov 3 rule was "course account only", and the semester has ended. No
  permission is noted for research use of this course's account after the semester, or of other courses' accounts.
- **The brief's submit-and-cancel rights aren't used yet.** They differ from Ritik's Nov 4 Sol rule (read-only; ask
  before submit, cancel, move, rename or delete), so they wait for his confirmation.

## 5. Waiting for Ritik

1. **Reconnect Sol.** Either `ssh -fN login.sol.rc.asu.edu` (the existing shared-connection host), or add the brief's
   `Host sol` block and run `ssh -fN sol`.
2. **The accounts:**
   - may research v2 use `class_cse59888883fall2026` now the semester is over?
   - which other course accounts may it use, who gave the permission, and until when?
   - The answer goes into COMPUTE.md's permission column.
3. **Confirm the Sol rule for research v2:** submitting and cancelling its own jobs, and writing in
   `/scratch/ragarw68/cse598-v2`, with v1's folders still read-only.
4. **Later:** E5's second labeller, and `huggingface-cli login` on Sol for Gemma 4.

## 6. Next

- **Phase 1 needs no Sol:** `PLAN.md`, and the pre-registrations F, E1, E2 and E5, with power from v1's effects
  (F28, F35, F38, F40, F41, F44).
- **Then Phase 0's Sol part, once questions 1–3 are answered:**
  - the environment: v1's kit plus trl, vllm and peft, pinned;
  - the weights;
  - a smoke job per model;
  - the accounts listed.

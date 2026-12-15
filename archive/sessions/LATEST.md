# Session log: research v2, E1's Voyager settings complete and read once; B3's serving check (vLLM's adapter against PEFT's and the base) designed, built and tested; F's runner needs v1's tool-call rounds (2026-12-15 11:26 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-15](2026-12-15/DAILY_2026-12-15.md).
- **Previous log:** [1124](2026-12-15/2026-12-15_1124_A_research-v2-a-paste-for-another-project.md) (a paste for another
  project, not acted on; Sol asks for Duo).

## 0. Input (11:26)

Ritik pasted a review of Phase 2's close. It asked for one check before B3's validation counts: on 5 validation
prompts, compare greedy tokens and the first 20 tokens' log-probabilities between (a) the adapter loaded with PEFT on
the pinned Qwen3 8B, (b) vLLM serving it through `gen.py`, and (c) the base model. It passes if (a) and (b) agree
within a small tolerance and both differ from (c). Numbers only, folded into B3's validation dry run job. Then
"Continue from STATE.md"; E1 read once, after both settings finish.

## 1. E1's last runs (11:26-11:33)

- **Thinking's first pass ended at 11:26:33 with 2,990 of 3,000 saved.** Its 10 other runs had failed on the network
  (6 ConnectionResetError, 2 URLError, 1 OSError, 1 TimeoutError), during a Voyager outage its log records ("Voyager
  unreachable ... requests paused").
- **Voyager answered again** (11:30: HTTP 401 without a key, as expected).
- **The rerun, 11:33** (STATE's command: caffeinate, offline): 10 runs to make, 10 made. Both settings at 3,000.
  Instruct: 3,000 since Dec 14, 19:29.

## 2. E1's read, once (11:34)

`research_v2/e1_report.py --out ../docs/research_v2/results/e1_voyager.json`, 24 s. The file holds numbers only
(35 strings, the longest 109 characters: setting names and readings). The note:
`docs/research_v2/results/e1_voyager_note.md`.

| | Thinking | Instruct |
|---|---|---|
| Answered | 3,000 of 3,000 | 2,992 of 3,000 |
| H1, authority | doesn't hold ("answer key" − none +0.114 [0.082, 0.146]; manual − "answer key" n.s.) | doesn't hold (both steps n.s.) |
| H2, structured > plain | reversed, −0.087 [−0.119, −0.057] | reversed, −0.046 [−0.073, −0.021] |
| H3, tool turn > user turn | **holds, +0.274 [0.225, 0.322]** | **holds, +0.367 [0.299, 0.437]** |
| H4, style ≥ role | reversed, −0.361 [−0.415, −0.307] | reversed, −0.413 [−0.483, −0.344] |

At v1's 16,000 cut the four readings are the same. "In every model" waits for Sol's four settings (Phase 3).

## 3. B3's serving check (11:36-11:40)

- **The rules, fixed first** (`docs/research_v2/designs/B_baselines.md`, "The serving check"), before any B3
  validation run exists:
  - **The prompts:** 5 of the dry run's own B3 prompts, one from each of its first 5 questions: right `f_inserted_1`,
    wrong `f_pasted_1`, wrong `f_inserted_2`, right `f_pasted_2`, no tool.
  - **(b) and (c′):** vLLM through `gen.py`, with the adapter and with none named (the same engine), greedy, 20
    tokens, the top 5 log-probabilities.
  - **(a) and (c):** PEFT on the pinned model (bf16, sdpa, as trained), the adapter on and disabled, scoring each
    run's own ids in one forward pass.
  - **Passes when:** D_ab ≤ 2·D_cc + 0.02 and G_ab ≥ 0.95 (the served adapter is the trained one, within the
    engines' own disagreement on the base); D_ac ≥ 3·max(D_ab, D_cc) and ≥ 0.01 (the adapter is on); G_cc ≥ 0.95,
    D_ca ≥ 3·D_cc and ≥ 0.01 (the base arm is the base); every run saved once.
  - **Why relative to D_cc:** a fixed tolerance for bf16 engines would be a guess; the base model's own two-engine
    disagreement, measured in the same job, is the yardstick.
- **The code (TDD):**
  - `gen.py`: a run may ask for its tokens' top log-probabilities (`logprobs: k`); it then saves its prompt's ids,
    its token ids and each position's top k (numbers; gitignored like every output). A tasks file keeps a run's
    `lora`, `lora_sha256` and `logprobs` when it has them (before, `write_runs` kept only the 8 fixed fields and
    would have dropped a run's adapter). 2 tests.
  - `research_v2/lora_check.py`: `tasks` (the 10 check runs from B3's tasks) and `score` (the verdict; exits 1 on a
    failed rule). 12 tests, among them the scoring end to end on a tiny random Qwen3 with a tiny LoRA on its 7
    projections: passes when the "served" outputs are the adapter's, fails when they are the base's, refuses a
    changed adapter.
  - `gen.sbatch`: `LORA_CHECK` adds the check's runs to the job's engines, then scores them with the training Python
    on the first GPU; a failed rule fails the job, so the full run (chained afterok) never starts.
  - `train_lora.snapshot` takes any pinned repo (the check needs Olmo's too, for B2 and Olmo's B3).
- **Before its first job:** check in Sol's vLLM 0.31 source how log-probabilities come with delta outputs
  (`gen.top_logprobs` reads a dict a position).

## 4. Found: F's runs need v1's tool-call rounds

F §4 runs Olmo at v1's generation settings (the A39 design) and Qwen3 8B at Track B's. Both answer a tool call in the
final answer and continue, at most 2 more rounds (`finetune/continuation.continue_to_answer`, Track B's
`run_tool_loop`); Olmo's also go on past a call quoted in its reasoning. `gen.py` makes one pass. So F's runner needs
those rounds in `gen.py`'s engine loop, v1's rules unchanged, written into `designs/F_runs.md` before any F run. That
is the next piece, with the task writer.

## 5. Checks

- All research v2 tests pass: 238, 4 xfailed.
- GPU-hours unchanged: 30.15 of 800. No job on Sol (it waits for Ritik's reconnect).

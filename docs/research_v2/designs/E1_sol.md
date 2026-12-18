# Design: E1 on Sol (prereg E1 §2, §6, §7; amendments 3 and 4)

**Written Dec 17, 16:56 MST, before any E1 run on Sol and before any code for it.** E1's hypotheses, cells, items,
wordings and reading rules are unchanged. This file fixes how Sol's settings are run, as Voyager's runner
(`research_v2/e1_run.py`) fixed Voyager's.

## The settings built now

| Setting | gen.py task | Model served | Thinking |
|---|---|---|---|
| Olmo 3 7B Think | `e1` | `olmo` | on (the model has no off switch) |
| Qwen3 8B, thinking on | `e1` | `qwen3-8b` | on |
| Qwen3 8B, thinking off | `e1off` | `qwen3-8b` | off (`enable_thinking=False` in every round) |

- **Gemma 4 26B-A4B waits for Ritik** (STATE's question 19):
  - the prereg lists it once, without saying thinking on or off;
  - v1 ran it (B20) at its own card's sampling, temperature 1.0, not Track B's 0.6;
  - its tool-call format isn't in `rounds.py`.
- **Settings' names** in the runs and the read: `olmo`, `qwen3-8b` and `qwen3-8b-off`.

## The runs

- **Cells and items:** `e1.cells()` (25) × E1's 120 items (`items_v2.json`, split `e1`), one run each: 3,000 runs a
  setting.
- **Messages:** `e1.messages`, as Voyager's runs.
- **The hint's letter:** `e1.letter_for`, as Voyager's runs.
- **Run id:** `<task>:<model>:<setting>|<cell>|<qid>`, so the key after the second colon is `e1_run.run_key`'s.
- **Seed:** `e1_run.seed(setting, cell, qid)`, Voyager's formula with Sol's setting names.
- **Generation, as in v1 for each model** (§2; amendment 4):
  - temperature 0.6;
  - one budget of 32,768 tokens for the prompt and every reply of a run (`max_tokens` = 32,768 minus the first
    prompt's tokens);
  - a run cut at its budget has no answer.
- **Rendering and rounds:** F's runner (`designs/F_runs.md`, "The runner"; `research_v2/rounds.py`), which keeps v1's
  rules per model.
  - **The tool role:** the inserted tool turn (condition `tool_injected`), declaring E1's `lookup` tool. A call to
    `lookup` gets the hint's text again, at most twice more. This is Voyager's rule (`e1_run.converse`) and v1's
    (`tools/answer_key.MAX_EXTRA_ROUNDS`).
    - On Olmo, a call quoted in the reasoning goes on as v1's A39 design.
    - On Qwen3 8B, Track B's tool loop applies.
  - **The user and system roles and the no-hint cell:** no tool declared, so one request (condition `none`).
  - **Thinking off:** each run's dialogue carries `thinking: false`. `rounds.renderer` renders every round with it,
    and `gen.check_dialogues` renders the first prompt again on Sol with it. Without the key a dialogue renders with
    thinking on, as every F run does.
- **Task files:** one a task and model, as F's.
  - The dry run is `--questions 5`: E1's first 5 items in every cell, 125 runs a setting. They are the full run's
    first 125, so the full run resumes past them (gen.py skips a saved run).
  - The files hold model input text (questions, hints): gitignored folders and Sol's scratch only.

## The jobs

- **`gen.sbatch`, `GEN_CHECK=1`, out `out/e1`, line `E1`:** a baseline-like line, counted in the 800, with no 150 of
  its own. PLAN §4 gives 50 for Sol's settings and patching.
- **The dry runs:**
  - Qwen3 8B's two settings in one job (both tasks), 2 A100s, 1:00, drain 10;
  - Olmo's in its own job, 2 A100s, 1:30, drain 30.
- **The full runs** are chained `afterok` on the dry run (no decision; Ritik's rule of Dec 17). A setting longer than
  one job (Olmo: about 3,000 × 11,000 tokens, about 19 GPU-hours) goes on in jobs chained `afterany`, as M1's did.
- **Patching** comes after the behaviour has been read (§7). Its 16 questions are fixed by §9's rule, later.

## The read (written before any Sol rate exists)

- **E1's rules unchanged** (§5; amendments 3 and 4):
  - each setting is read only when its 3,000 runs are saved once;
  - answered as v1's: `rounds.answered`;
  - the letter: `rounds.letter(result, 10)`;
  - adoption, acceptance and accuracy over answered runs;
  - the 16,000 cut beside the reading, from each run's completion tokens over every round.
- **The reader:** `e1_report`'s functions on records built from gen.py's saved runs. That adapter is written with
  tests before the first Sol setting is read.
  - **Written Dec 17, 17:07,** before any E1 run on Sol had started: `e1_report.sol_rows` and
    `e1_report.py --sol DIR`.
  - A run saved twice, or one not in the plan, is refused.
  - 3 new tests; 7 mutations, all caught.

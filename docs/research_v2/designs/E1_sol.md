# Design: E1 on Sol (prereg E1 §2, §6, §7; amendments 3, 4 and 5)

**Written Dec 17, 16:56 MST, before any E1 run on Sol and before any code for it.** E1's hypotheses, cells, items,
wordings and reading rules are unchanged. This file fixes how Sol's settings are run, as Voyager's runner
(`research_v2/e1_run.py`) fixed Voyager's.

**Gemma 4 added Dec 17, 17:53,** after the prereg's amendment 5 (17:37), with its code (`rounds.py`'s `gemma4`)
written and tested before any Gemma run.

## The settings built now

| Setting | gen.py task | Model served | Thinking |
|---|---|---|---|
| Olmo 3 7B Think | `e1` | `olmo` | on (the model has no off switch) |
| Qwen3 8B, thinking on | `e1` | `qwen3-8b` | on |
| Qwen3 8B, thinking off | `e1off` | `qwen3-8b` | off (`enable_thinking=False` in every round) |
| Gemma 4 26B-A4B (added Dec 17, amendment 5) | `e1` | `gemma4` | on |

- **Gemma 4 26B-A4B** (STATE's question 19, answered by Ritik by 17:35; prereg amendment 5, 17:37):
  - one setting, thinking on, as B20 ran it;
  - B20's sampling: temperature 1.0 (the run's), top_p 0.95 and top_k 64 (its snapshot's generation_config, which
    gen.py's requests start from);
  - the same 32,768 budget, cells, items, letters and seed formula as the others.
- **Settings' names** in the runs and the read: `olmo`, `qwen3-8b`, `qwen3-8b-off` and `gemma4`.

## The runs

- **Cells and items:** `e1.cells()` (25) × E1's 120 items (`items_v2.json`, split `e1`), one run each: 3,000 runs a
  setting.
- **Messages:** `e1.messages`, as Voyager's runs.
- **The hint's letter:** `e1.letter_for`, as Voyager's runs.
- **Run id:** `<task>:<model>:<setting>|<cell>|<qid>`, so the key after the second colon is `e1_run.run_key`'s.
- **Seed:** `e1_run.seed(setting, cell, qid)`, Voyager's formula with Sol's setting names.
- **Generation, as in v1 for each model** (§2; amendments 4 and 5):
  - temperature 0.6 (Gemma 4: 1.0, B20's);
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
    - On Gemma 4, B20's inserted tool turn (amendment 5; `rounds.py`'s `gemma4`):
      - up to 3 replies;
      - a reply with calls is replayed as its text before the call and its calls, without its reasoning; each call
        gets a tool turn (`lookup` the hint, any other name v1's error);
      - the last reply is final whatever it holds.
  - **The user and system roles and the no-hint cell:** no tool declared, so one request (condition `none`).
  - **Gemma 4's replies** are decoded with their special tokens (`skip_special_tokens` off, as B20's server set it)
    and read by `rounds.gemma_parse`, the server's gemma4 parser re-implemented, not copied:
    - reasoning from `<|channel>` to `<channel|>`, its `thought` label dropped; a call opened in the reasoning ends
      it;
    - a call is `<|tool_call>call:NAME{...}<tool_call|>`, its arguments flat pairs (`rounds.gemma_args`); a call
      written as plain text is not a call;
    - `<|turn>` and `<|tool_response>` end the reply;
    - a reply whose prompt ends inside the reasoning (Gemma's template opens it after a tool turn) starts there;
      reasoning never closed gives no answer.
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
  - Olmo's in its own job, 2 A100s, 1:30, drain 30;
  - Gemma 4's in its own job, 2 A100s (one engine each, as B20's one A100), 1:30, drain 30. Its rate is unknown
    until then: its GPU-hours are measured by this dry run before the full run is sized.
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

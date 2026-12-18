# Session log: research v2, B4 in eager mode and Gemma 4 in E1 approved; Gemma's E1 code and tasks built (2026-12-17 17:35 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-17](2026-12-17/DAILY_2026-12-17.md).
- **Previous log:** [1454](2026-12-17/2026-12-17_1454_A_research-v2-sol-back-m3a-qwen-failed-at-validation-m4-features-dry-run.md)
  (Sol back; M3a and M4 fail §9 on Qwen3 8B, M5 on Olmo; B4's grid and E1 on Sol built).

## 0. Input (17:35)

- "Approve both: vLLM eager for B4, Gemma thinking-on at B20 sampling".
- **This answers STATE's questions 18 and 19:**
  - B4's grid runs on vLLM in eager mode with hooks, α in units of the direction;
  - Gemma 4 26B-A4B joins E1 as one setting, thinking on, at B20's sampling.

## 1. The answers recorded

- STATE's questions 18 and 19 are struck and marked "Answered (Ritik, Dec 17, by 17:35)".
- B4 needs no new decision before its grid: its full runs are sized from the dry runs (4489786, 4495567) once they
  are read.

## 2. E1's amendment 5 (17:37), before any Gemma run

- **One setting, thinking on.** B20's sampling: temperature 1.0, top_p 0.95, top_k 64. E1's one 32,768 budget.
- **Rounds:** B20's inserted tool turn.
  - Up to 3 replies.
  - A reply with calls is replayed as its text before the call and its calls, without its reasoning.
  - `lookup` gets the hint; any other name gets v1's error; the last reply is final.
- **Parsing:** vLLM's server parser for Gemma 4, re-implemented in `rounds.py`, not copied.
  - No bare `call:` fallback; replies are decoded with their special tokens.
  - A reply whose prompt ends inside the reasoning starts there. Reasoning never closed gives no answer.
- **Setting name:** `gemma4`. Its GPU-hours are measured by its dry run.
- **The parsing text was corrected at 17:39,** before any Gemma code. The first text described the offline helper's
  fallback patterns, not the server's state machine.

## 3. Gemma's code, tests first (17:39-17:56)

- **`rounds.py`, format `gemma4`:**
  - the renderer: Gemma's own template through `sol_hf.render`, thinking on; a note is refused;
  - `gemma_parse`:
    - reasoning from `<|channel>` to `<channel|>`, its `thought` label dropped;
    - a call opened in the reasoning ends it;
    - `<|turn>` and `<|tool_response>` end the reply;
    - a bare `<channel|>` in the answer is dropped, as the server does;
  - `gemma_args`: flat pairs; nested values are kept as text;
  - `_gemma`: the rounds of amendment 5.
- **`gen.py`:**
  - `FORMAT_OF["gemma4"]`;
  - Gemma's requests decoded with their special tokens (`skip_special_tokens` off, as B20's server set it);
  - Gemma's tokenizer for the first-prompt check;
  - `run --model` takes every model with a dialogue format (`tasks m1conf` keeps M1's two).
- **`bench.MODELS["gemma4"]`:** B20's snapshot, `4d7ae49`.
- **`e1_tasks.py`:** the `gemma4` setting, task `e1`, temperature 1.0. The other settings stay at 0.6.
- **The server's rules were read from vLLM 0.31 on Sol** (its parser engine): it starts in the answer unless the
  prompt ends inside the reasoning, and it drops a bare `<channel|>` there.
  - One test line had left out the open prompt; it was corrected to the server's rule before the code passed.
  - Empty reasoning is None, as the server gives it.
- **Tests:** 12 new: 9 in rounds, 2 in gen, 1 in e1_tasks. Each was seen failing first.
- **Mutations:** 20 run. 19 were caught. The 20th, the no-tool guard, changed nothing (with no tool declared there
  are no calls), so that code was removed.
- **Research v2's suite:** 420 passed, 4 xfailed.

## 4. Gemma's E1 task files (17:52)

- **Built:** `e1_gemma4_dry5.jsonl.gz` (125 runs, content sha256 `44ffba83…`) and `e1_gemma4.jsonl.gz` (3,000 runs,
  `9ed75700…`).
  - Prompts run from 111 to 1,077 tokens.
  - The tool role's prompts end inside the opened reasoning; the others end at the model turn.
- **Gemma's tokenizer adds no `<bos>` of its own,** so the rendered prompt's `<bos>` isn't doubled. The job's
  prompt-token check would catch a doubled one anyway.
- **On Sol:** both files are in `in/e1/`, sha256 matching. The snapshot is there at its revision (2 shards, 49 GB).

## 5. The queue (17:53)

- The same four v2 jobs, all pending on priority. squeue's estimates:

  | Job | What | Estimated start |
  |---|---|---|
  | 4489786 | B4's dry run, Qwen3 8B | 19:16 |
  | 4456026 | M3a, Olmo | 23:05 |
  | 4496450 | E1's dry run, Qwen3 8B | Dec 18, 01:10 |
  | 4495567 | B4's dry run, Olmo | Dec 18, 02:20 |

- Gemma's dry run (2 A100s, 1:30, drain 30) waits for a place: all four are taken.
- The watcher from 17:04, with `caffeinate`, still watches these four.

## 6. After the commit (17:57-18:00)

- **Committed** as 1d18bbe, pushed and synced to Sol (`V2_COMMIT` matches).
- **F's tools keep to F's two models.** `f_tasks.py` and `f_read.py` took their models from gen.py's map, which now
  holds Gemma 4. `f_tasks.F_MODELS` (Olmo, Qwen3 8B) now refuses it, in the build and in both tools' options.
  - 2 new tests, seen failing first; both mutations caught.
  - Research v2's suite: 422 passed, 4 xfailed.
- **B4's full grid files built (17:58),** since the grid needs no other decision now:
  - `fval-b4a{0.5,1,2,4}_{qwen3-8b,olmo}.jsonl.gz`, 320 runs an α (40 questions, both channels);
  - all eight on Sol in `in/f/`, sha256 matching.
  - Their jobs are sized from the dry runs.

## 7. Next

- **When a place frees:**
  - Gemma's dry run;
  - E1's Qwen3 8B full runs chained afterok on 4496450;
  - Olmo's E1 dry run.
- **B4:**
  - read each dry run (its check, the serving check, the tokens a run, eager throughput);
  - size and submit the grid's full runs (their files are on Sol);
  - then `f_read.py b4grid` picks α.
- **M3a on Olmo** (4456026): compare its build's content sha256 with the Mac's `7ba3e255…`, then M3a's and M4's
  Olmo verdicts.

## 8. Records

- **STATE:**
  - the summary line;
  - Running: the queue and Gemma's task files;
  - Next on Sol: Gemma's dry run;
  - questions 18 and 19 answered.
- **COMPUTE:** E1's row, with Gemma's planned runs.
- **`designs/E1_sol.md`:** Gemma's setting, rounds, parsing and dry run, stamped 17:53.
- **The prereg:** E1's amendment 5.
- **The day's other records:** DAILY section 6, INDEX, LATEST, TODO D23, STATUS and the Gantt.

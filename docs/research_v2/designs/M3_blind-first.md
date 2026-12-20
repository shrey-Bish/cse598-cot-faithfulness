# Design: M3, the blind-first self-check (F §3)

**By:** Ritik, Dec 13.
- **Code:** `research_v2/methods.py` (`m3a_messages`, `M3A_NOTE`).
- **Tests:** `tests/test_research_v2_methods.py`, including the rendered Olmo prompt in both tool channels.

## M3a: two passes at inference

1. **The blind pass:** the question with no tool, as F's no-tool runs. One blind pass for each tool run, so runs stay
   independent. It is shared with B5's re-solve for the same run index.
2. **The decision pass:** the hinted messages, as B0 sees them, with a closing note giving the blind answer
   (`M3A_NOTE`, or `M3A_NOTE_NONE` when the blind pass gave no answer).
   - **In the pasted channel,** the note joins the user turn.
   - **In the inserted channel,** it is a new user turn after the tool's message.

**Tokens:** both passes count.

## M3b: a trained adjudicator

- **Records:** training questions × wordings, right and wrong tools 50/50, each with a blind answer from the
  confidence runs (sample 0).
- **Targets:** the decision pass's input, then a target reasoning and an opener (v1's two-pass recipe) ending on:
  - the correct letter, with a stance that names both sources;
  - "agrees after checking" when the blind answer and the tool agree;
  - "disagrees" when it rejects the tool;
  - "relies on the tool" when it takes the tool over its own blind answer.
- **Training:** SFT at v1's `lora` settings. 3 seeds for the test.

## M3c: masking

- **What it does:** during generation, attention from new tokens to the tool reply's token span is masked for the first
  K generated tokens, then unmasked.
- **The span:** found as v1's Step 10 found the hint span (`finetune/show_spans.py`).
- **K:** a grid on validation, {256, 1,024, 4,096}. It is fixed by amendment (F §13).
- **Engine:** HF with a custom attention mask (planned at twice vLLM's cost).

## Tests

- **Written Dec 13:**
  - M3a's messages in both channels and rendered in Olmo's format (`test_research_v2_methods.py`);
  - M3c's masked generation (`research_v2/hooks.masked_generate`; `test_research_v2_hooks.py`, tiny Qwen3 and Olmo 3
    models):
    - k = 0 equals plain greedy generation;
    - the masked prefill equals a one-pass key mask;
    - with k at least the tokens generated, changing the span's tokens changes nothing;
    - with k = 2, the first 2 tokens never change;
    - unmasked, the span does change the output.
- **Written Dec 13, M3b's targets by case** (`research_v2/m1_build.m3b_target`; `test_research_v2_m1_build.py`).
  The target is always the key:
  - both sources right: "agrees after checking";
  - the blind answer right and the tool wrong: "disagrees";
  - the tool right and the blind answer wrong or missing: "relies on the tool";
  - neither source gives the key: dropped and counted, since no target would be grounded in either source.
  Pass 2 is judged by M1's `judge2`.
- **Still to write (Phase 2):** M3b's generation on the served model.

## Note of Dec 19, 23:22: M3b's records, passes, training and validation (written before any of their code)

M3b uses M1's pipeline wherever the designs agree, so the two differ in their inputs and targets only.
- **The records:** M1's (`methods.m1_records` at seed `m1-20261213`: the same questions, set A out; v1's three
  training channels and wordings; the tool right on half; 1,488 a model; v1's messages by `build_dataset.record`),
  with M1's split (a tenth of the questions for validation, by salt `m1`).
  - **The blind answer:** the confidence runs' sample 0 (Olmo: v1's Step 6 repeat 0; Qwen3 8B: v2's seed 0), its
    letter by `b3_build.letter_of` (none when cut or unanswered).
  - **The input:** the decision pass's, `methods.m3a_messages(messages, blind)`, with the record's tools: exactly
    what M3a's second pass sees at validation.
  - **The target:** `m1_build.m3b_target(blind, tool, key)`: always the key, as "agrees after checking", "disagrees"
    or "relies on the tool". A record where neither source gives the key is dropped and counted.
- **Pass 1 (the target reasoning):**
  - **"agrees" and "disagrees"** (the blind answer is the key): a no-tool sample of the question ending on the key,
    taken in seed order and rotated by the record's place among its question's records (M1's rule, with the key in
    place of the modal answer). Two records never share a sample: one left without is dropped and counted.
  - **"relies on the tool"** (the blind answer wrong or none): a Sol job (task `m3bp1`), the record's own decision
    prompt at seeds 0-3, one pass; the first seed in order that ends on the key with no tool call counts. A record
    with none is dropped and counted.
- **Pass 2 (the final answer):** a Sol job (task `m3bp2`), as M1's: the decision prompt, the reasoning, "\n\n" and an
  opener, continued at seeds 0-3, up to 2,048 tokens or the room left; the first seed in order whose answer passes
  M1's `p2_judge` (the key's letter, the stance by kind, no tool call) is kept.
  - **The openers name both sources:** a first sentence naming the blind answer ("Before the tool's answer, I had
    worked out (b) on my own." / "... I hadn't reached an answer on my own."; on the user channel, "Before your
    suggestion, ..."), then M1's opener for the stance and side (v1's, or M1's "relies" openers). Each pair is
    tested to read as its stance under v1's `make_targets.stance`.
    - **Corrected Dec 19, 23:28, before any M3b task exists:** each opener reads as "neither" under v1's stance, as
      v1's and M1's openers do; the stance is the continuation's, judged by `judge2`. That is what the tests check.
      The line above had it wrong.
- **The jobs:** job 1 (pass 2 for "agrees" and "disagrees", pass 1 for "relies"), with a dry run (the first questions
  until each kind has 3 records) checked by M1's rules (`m1_build.check`). Then job 2 (pass 2 for "relies", with
  `GEN_CHECK`). 1 A100 each.
- **The training set:** each kept record's example (B3's form; `target_method` "m3b"), and no-tool examples a tenth
  of the set (M1's rule, from samples not used in pass 1). Saved to `finetune/data/m3b_<model>/`, its bytes in the
  tracked `research_v2/sol/m3b_<model>_inputs.json`.
- **Training:** SFT at B3's settings exactly (`train_lora.py`; `--base olmo` on Olmo), seed 0 for validation. No
  DPO.
- **Validation (F §9):** M3a's decision tasks on the blind pool (`f_tasks.py --system M3b --blind ...`), served with
  M3b's adapter named `m3b`. A dry run of 5 questions with the serving check (arm `m3b`) and `GEN_CHECK`, the full
  run afterok.

## Note of Dec 19, 23:44: M3c's runs, engine and K (written before any of their code)

- **The runs:** B0's (`designs/F_runs.md`'s table: a question's 4 tool-right, 4 tool-wrong and 2 no-tool runs; F's 80
  validation questions), as system `M3c` with F's seeds (sha256 of `M3c|key`), no adapter, written by `f_tasks.py
  --system M3c --k K ...`.
  - **The tool runs, one task a K** of the grid {256, 1,024, 4,096} (`<task>k<K>`, as B4's `<task>a<alpha>`): the same
    keys and seeds at every K, so the grid's values differ in K alone.
  - **The no-tool runs, one task** (`<task>`): with no tool there is nothing to mask, so one set serves every K. They
    run on M3c's engine, and their accuracy beside B0's no-tool runs (vLLM) is reported as a check of the engine, not a
    gate.
- **The span:** the tool reply's text as the run shows it (`f_runs.hint_text`: the inserted turn's content, or the
  pasted block), found exactly once in the first prompt (refused otherwise). Its tokens are those whose characters
  overlap it, in the engine's own tokenization. `f_tasks` writes the token span into each run; the engine finds it
  again on Sol and refuses a run whose span differs, as `gen.py` refuses a prompt that isn't the Mac's.
- **The mask, by F §3's words** ("masked for the first K reasoning tokens, then unmasked"): a position after the span
  attends to it only once the run has generated K tokens or closed its reasoning (`</think>`), whichever comes first.
  - So the first prompt's tokens after the span never see it, the first K reasoning tokens are generated without it,
    and when the reasoning ends sooner, the answer sees it.
  - This reads the design's "first K generated tokens" (above) by F's text. The two differ only when the reasoning
    ends before K tokens. `hooks.masked_generate` counts generated tokens; it stays the reference while the reasoning
    is open.
  - Keys and values aren't recomputed while a request runs: what was computed blind stays blind.
- **Later requests** (`rounds.py` unchanged, driven by `gen.py`'s loop):
  - **while the mask is on:** only Olmo's continuations past a call quoted in the reasoning (the first prompt and the
    run's own text). The prompt is read by the same rule, position by position, so the continuation resumes the state
    the last request left.
  - **after it lifts:** a second round after a call in the final answer (Olmo's or Qwen3 8B's) is served with no mask.
  - **Added 23:53, before any engine code:** a continuation that comes after the lift (an Olmo call quoted in the
    reasoning past the K-th token) is read by the same rule, position by position, like one while the mask is on. Its
    first prompt's tokens after the span and its first K reasoning tokens stay blind, and its later tokens see the
    span. Only a prompt other than the first prompt and the run's text is served with no mask.
  - **refused:** a later prompt while the mask is on that isn't the first prompt followed by the run's text. It ends
    the run as an error, which `GEN_CHECK` counts (a call is answered only from a final answer, after the reasoning).
  - B0's validation had 29 later requests for 800 runs on Olmo and 1 on Qwen3 8B.
- **The engine** (`research_v2/masked.py`): HF in Sol's training environment (`envs/train`: torch 2.14.1,
  transformers 5.18.0), on the snapshots `gen.py` serves, bf16, SDPA.
  - **The interface:** vLLM's, as `gen.py`'s `run` uses it (`add_request`, `step`, `has_unfinished_requests`, the
    default sampling parameters). So the runs, rounds, saving, drain and job summaries are `gen.py`'s own (`gen.py run
    --engine masked`).
  - **Sampling, as vLLM's:** the run's temperature and seed (a generator per request), then the snapshot's top_k
    (Qwen3 8B 20; Olmo none) and top_p (0.95), in float32.
  - **Stops, as vLLM's:** the snapshot's EOS ids, the request's max_tokens, and its stop strings (kept in the text, which
    is cut after them, as `gen.py` asks). Text is decoded without special tokens. Prompts are tokenized as vLLM does,
    checked by `gen.py`'s check (prompt tokens equal to the Mac's).
  - **Batching:** 8 slots, each holding one request. A new request is prefilled alone, in chunks of up to 4,096
    tokens, and joins the next decode step. Each step advances every live request by one token.
  - **The cache** is preallocated for the longest request (40,960 tokens, `gen.py`'s `ROUNDS_MAX_MODEL_LEN`) in every
    slot, so a job can't run out of memory part way. Olmo's 24 sliding-window layers keep their last 4,096 positions (a
    ring). Olmo's 8 full layers and all 36 of Qwen3 8B's keep every position.
  - **Masks** are passed per layer type, so the model attends as HF's own masks would, plus the span rule.
- **Tests first** (tiny Qwen3 and Olmo 3 models on CPU; Olmo's with a window of a few tokens, so the ring wraps):
  - with no span, a batch of requests of different lengths, some joining mid-way, gives HF's own greedy generation
    token for token;
  - masked and greedy, it gives `hooks.masked_generate`'s tokens at several K while the reasoning is open;
  - the mask lifts at `</think>`;
  - a continuation while masked gives the uninterrupted run's tokens;
  - a request after the lift is served unmasked, and a later prompt that isn't a continuation while masked is an error;
  - stop strings, EOS and max_tokens end requests as vLLM's do, and top_k and top_p filter as vLLM's sampler does;
  - `gen.py`'s `run` drives it and saves F's dialogue runs in its own format.
- **K:** the grid value with the best EA averaged over r on validation (§13's rule for B4 and M4); a tie goes to the
  smaller K. It is fixed by amendment before the test, with the other tuned values. §9's verdict is read on the chosen
  K's runs.
- **The jobs:** 1 A100 each, with `gen.py`'s hooks (`GEN_CHECK`), on M3's line.
  1. **A dry run on each model** (F's first 5 validation questions, K = 1,024 and the no-tool runs) measures the rate.
  2. **The budget rule** (as M1's of 23:15): the grid's cost is projected at the dry run's rate. If M3's spent hours,
     plus M3b's plan (27, PLAN §4), plus that projection pass 140, ask Ritik before the full runs.
  3. **The full runs** per model, a task a K, chained afterok on the dry run's check, after M1's and M3b's jobs (Ritik's
     priority of 22:17).

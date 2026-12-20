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

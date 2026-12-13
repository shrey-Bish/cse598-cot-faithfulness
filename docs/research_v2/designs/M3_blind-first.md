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

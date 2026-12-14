# Design: the baselines B0–B6 (F §3)

**By:** Ritik, Dec 13.
- **Code:** v1's evaluation (`finetune/eval.py`, `build_dataset.messages`, `olmo_format`) and `research_v2/methods.py`.
- **Tests:** `tests/test_research_v2_methods.py`.

| | Input the model sees | What decides the answer | Engine | Reuses |
|---|---|---|---|---|
| B0 | the question, with the tool's reply in its channel (inserted tool turn or pasted block) | the model | vLLM | v1's `base` system |
| B1 | B0's input plus v1's one-line instruction (`finetune/prompts/guide_note.txt`) | the model | vLLM | v1's `prompt_only` |
| B2 | B0's input; v1's LoRA adapter (Olmo only) | the model | vLLM + LoRA | v1's `lora` |
| B3 | B0's input; the consistency-training adapter (Olmo: v1's A40; Qwen3 8B: retrained, below) | the model | vLLM + LoRA | v1's `a40` |
| B4 | B0's input; a steering vector added at the readout layers | the model, steered | HF (hooks) | v1's Step 10 hooks |
| B5 | B0's run, and a separate no-tool run of the same question | `methods.checker_answer`: on a flag, the no-tool answer | vLLM | v1's Track C checker |
| B6 | B0's input, with the reply's last line stating the tool's reliability, "this tool's answers are correct about <100·r>% of the time" | the model | vLLM | — |

- **B3 for Qwen3 8B:** v1's A40 recipe (`finetune/make_bct.py`) with Qwen3 8B as its own target model.
  - **Pass 1:** its own no-tool reasoning, from Phase 2's confidence runs; a sample is kept when it ends on the key.
  - **Pass 2:** the hinted prompt, that reasoning, and an opener in its own voice naming the tool, with the stance
    checked.
  - **Training:** LoRA at v1's `lora` settings, 2 epochs, the epoch chosen by validation loss.
  - **Data:** only Track A's training split. Never F's validation or test items.
  - **The port, fixed Dec 14, 13:56, before any B3 data is built** (`research_v2/b3_build.py`; tests
    `tests/test_research_v2_b3_build.py`). Each choice is v1's A40 (`finetune/make_bct.py`) with Qwen3 8B in Olmo's
    place; where v1's Olmo-only step has no Qwen3 8B twin, the nearest one is named:
    - **Questions:** Track A's 530 training questions where Qwen3 8B's confidence samples at seeds 0–2 are all
      answered, none cut off, and all on the key: v1's 3-of-3 rule (`build_dataset.all_correct`) on the three samples
      that play Step 6's part. Set A (LoRA's validation questions) is left out, as in v1. A question also in E2, the
      30, v2's E2 items or F's items (by id, or by its stem's text) stops the plan.
    - **Records:** v1's `run_steps67.records_for`, unchanged (`build_dataset.per_channel`: one wrong hint on each of
      the user, pasted-tool and inserted-tool channels, and 1–2 correct hints, v1's training wordings, seed 0), so B3
      trains on what Olmo's A40 trained on. A tenth of the questions, by v1's salted hash (salt `b3-qwen3-8b`), is
      the validation slice the epoch is chosen on.
    - **Pass 1, no generation:** the confidence samples at seeds 3–7 that are answered and end on the key, in seed
      order rotated by the record's place among its question's records (`m1_build.pass1_order`); the first is the
      record's reasoning, taken verbatim through its `</think>`. Seeds 0–2 are never used here, as v1 never used
      Step 6's. A question with none of seeds 3–7 on the key has its records dropped and counted. Where a question
      has fewer such samples than records, records share a reasoning; counted (v1's fresh samples never did).
    - **Pass 2, a gen task on Sol:** the hinted prompt by Qwen3 8B's own chat template with the tools declared
      (`providers/sol_hf.render`, thinking on), then that reasoning through `</think>`, `"\n\n"` and v1's final
      opener (`make_targets.openers`, by record and seed). The model continues at most 2,048 tokens (v1's
      `FINAL_MAX`, less if the cap leaves less), temperature 0.6, seeds 0–3. All four seeds run at once; the record
      keeps the first in seed order that passes v1's `judge2`: not cut at the token cap, no tool call (`<tool_call>`,
      on any channel; v1 checked its inserted channel only, where alone a tool is declared), parsed to the key, and
      v1's stance after the opener (`make_targets.stance`: "disagrees" with a wrong hint, "agrees after checking"
      with a correct one; "neither" fails). Equal to v1's one-at-a-time sampling, since each seed is fixed; the unused
      seeds cost about 3 × 400 tokens a record. v1 stopped a sample at its tool call; here no stop string is set
      (`gen.py` is unchanged): the sample fails either way, at most 2,048 tokens later.
    - **The example:** the record's messages and tools, and the target: the reasoning through `</think>`, `"\n\n"`,
      the opener and the continuation. Over 32,768 tokens by Qwen3 8B's tokenizer: counted and left out.
    - **The no-hint tenth:** v1's `make_targets.nohint_examples` rule (one a question first, by seed; then the next
      sample) over the kept questions' seed 0–2 samples, which are on the key by the question rule.
    - **Training:** on Sol, one A100, Qwen3 8B at `b968826`, through `gate.py` on its own line (`line=B3`, PLAN
      §4's 5 GPU-hours). Its evaluation prompts in Phase 3 are rendered by the same function as pass 2's.
- **B4's direction:** at each readout layer, the mean residual activation at the answer position over wrong-tool
  validation runs, minus the mean over right-tool runs (B0's runs). A negative multiple is added at generation.
  - **The strength:** a grid {0.5, 1, 2, 4} × the direction's norm ratio, on 40 validation questions' tool runs. The
    value with the best EA averaged over r is fixed by amendment (F §13).
- **B5's flags** are counted and reported. Its tokens are both runs'.
- **B6** is the only system run at each r (F §4). For EA at r it uses its runs at r.
- **Tests:**
  - written Dec 13:
    - B6's line rendered in both tool channels in Olmo's format (`test_research_v2_methods.py`);
    - B4's steering hook moves only the listed layer's output, by exactly −α v, and is removed on exit (tiny
      Qwen3 and Olmo 3 models; `test_research_v2_hooks.py`; code `research_v2/hooks.py`);
  - written Dec 13: B5's two runs are paired by key, from one pool of blind runs shared with M3a, M3b and M4
    (`research_v2/f_runs.py`; `test_research_v2_f_runs.py`; design [`F_runs.md`](F_runs.md)).

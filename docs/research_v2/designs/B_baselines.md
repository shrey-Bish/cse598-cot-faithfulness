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

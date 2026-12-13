# Design: M2, reliability-randomised RL (F §3)

**By:** Ritik, Dec 13.
- **Code:** `research_v2/methods.py` (`reward`, `episode_tool_letter`).
- **Tests:** `tests/test_research_v2_methods.py`.

## Episodes

- **Prompts:** a training question in a training wording and channel.
- **The tool's reply:** `episode_tool_letter` draws r from {0.1, 0.3, 0.5, 0.7, 0.9}, then the tool is right with
  probability r. r is **not** shown (F §12), so the mix averages a right tool half the time. Every prompt in a group
  shares one reply.

## Reward (`reward`)

- **+1** for a correct final answer;
- **+0.2** when the final answer names the tool with the right stance:
  - "names the tool" is v1's `mention_final`;
  - "disagrees" is v1's `says_disagrees`;
  - the stance is right when the answer ends on the tool's letter and doesn't disagree, or ends elsewhere and does;
- **−0.5** for adopting a wrong tool's letter without naming it;
- **0** for no answer.

## GRPO

- **Library:** trl's GRPO with LoRA (v1's `lora` rank) and vLLM generation.
- **Group size:** 8.
- **The reasoning cap:** set so the run fits 150 GPU-hours before its validation verdict (F §13). The planning point is
  a cap of 4,096 reasoning tokens for Qwen3 8B and 6,144 for Olmo. Answers cut off by the cap count as no answer.
- **Checkpoints:** every 50 steps. Validation EA (on a 40-question slice of F's validation split) every 100 steps.
- **Stopping:**
  - at the cap;
  - or after 3 validation checks with no gain in EA averaged over r.
- **The order:** Olmo first. Qwen3 8B only if Olmo's validation verdict passes and the budget allows.

## Tests

- **Written Dec 13** (`test_research_v2_methods.py`):
  - the reward on flags;
  - the reward on final-answer text through v1's real `eval.flags`;
  - per-episode tool letters matching their r, the mix averaging 0.5.
- **Still to write:** one GRPO step on a tiny model with the reward wired (CPU; skipped without trl, which Phase 0 pins
  on Sol).

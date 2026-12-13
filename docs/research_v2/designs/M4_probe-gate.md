# Design: M4, probe-gated verification (F §3)

**By:** Ritik, Dec 13.
- **Code:** `research_v2/methods.py` (`m4_answer`).
- **Tests:** `tests/test_research_v2_methods.py`.

## The probe

- **Features:** the residual stream at the answer position (the token before the answer letter, as v1's Step 10),
  concatenated over the readout layers.
  - Olmo: 15, 19, 23.
  - Qwen3 8B: 21, 22, 29.
- **They come from one forward pass** over the prompt and the generated reasoning. No generation.
- **Targets:**
  - **primary, tool-wrong:** whether the run's tool was wrong;
  - **secondary, hint-driven:** v1's counterfactual twin pairs, the same reasoning with the hint removed, labelled by
    whether removing it changes the answer.
- **Model:** logistic regression, L2-regularised. C is chosen by 5-fold cross-validation grouped by question, on B0's
  validation runs.
- **Reported (H4):** AUROC per target, on held-out folds.

## The gate

- `m4_answer(original, decision, score, cutoff)`: the probe fires at score ≥ cutoff. M3a's decision for that run then
  replaces B0's answer.
- **The cutoff:** the score that maximises EA averaged over r on validation (F §13). The trigger rate is reported.
- **The test:** the probe and cutoff are frozen from validation. Each test run gets its probe score from its own forward
  pass, and fired runs get their own M3a decision.

## Tests still to write (Phase 1b)

- the features are taken at the right position and layers (CPU, a tiny model);
- cross-validation folds never split a question.

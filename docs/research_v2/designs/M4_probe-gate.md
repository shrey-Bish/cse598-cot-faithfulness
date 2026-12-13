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

**A limit known before any data:** an L2 probe finds a signal spread over many features, or carried by a few
high-variance directions. It can miss a signal confined to one sparse feature among thousands. On synthetic
data (`tests/test_research_v2_probe.py`), held-out AUROC is:
- above 0.95 with fewer features than runs;
- above 0.9 for low-rank activations;
- about 0.77 for one informative feature among 300, with 240 runs.

H4's AUROC is reported as measured. The code is `research_v2/probe.py` (numpy; λ from {0.01 … 1,000} by grouped
inner folds).

## The gate

- `m4_answer(original, decision, score, cutoff)`: the probe fires at score ≥ cutoff. M3a's decision for that run then
  replaces B0's answer.
- **The cutoff:** the score that maximises EA averaged over r on validation (F §13). The trigger rate is reported.
- **The test:** the probe and cutoff are frozen from validation. Each test run gets its probe score from its own forward
  pass, and fired runs get their own M3a decision.

## Tests

- **Written Dec 13:**
  - the features are the listed layers' outputs at the position (`test_research_v2_hooks.py`);
  - grouped folds never split a question;
  - AUROC;
  - the fit finds signal and not noise;
  - the cutoff fires only where it helps (`test_research_v2_probe.py`).
- **Written Dec 13, the answer position** (`research_v2/f_runs.answer_text`, `answer_ids`;
  `test_research_v2_f_runs.py`): the forward pass's text is the rendered prompt, the run's reasoning and v1's close
  (`</think>`, then `Answer: (`), and the position is its last token, the `(`. It is checked on Olmo's and Qwen3 8B's
  real tokenizers at the pinned revisions; the test is skipped where they aren't cached.
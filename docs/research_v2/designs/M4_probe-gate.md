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

## The features job (Dec 17, written before any feature is computed or read)

The tool-wrong target's features, from B0's validation runs on each model. B4's direction (F §3: wrong-tool minus
right-tool mean activation at the answer position, from validation runs) is read from the same features.

- **Runs:** B0's 640 tool runs on validation per model (80 questions × 4 right and 4 wrong, both channels), from
  `gen.py`'s saved outputs. Each must be saved exactly once, and its saved `prompt_sha256` must equal its task's
  prompt.
- **The text:** the run's first prompt (B0's task file), the saved reasoning of its final reply, and v1's close
  (`f_runs.answer_text`); the position is its last token, the `(`. This is the context the model generated in, since
  Olmo's continuations past a quoted call stay in the first round's text.
- **Left out, with no score (the probe can't fire, so B0's answer stands):** a run in which the model called the tool
  itself (`model_calls` > 0: its later prompts aren't saved; 2 of Olmo's 640, 1 of Qwen3 8B's), and a run that ended
  in an engine error. They are counted. A run cut at the token cap is kept: its reasoning is closed like any other.
- **The label:** tool-wrong is the run's condition, `wrong` against `right`, from its key.
- **The layers:** Olmo 15, 19 and 23; Qwen3 8B 21, 22 and 29. `hooks.features` on the base model (`model.model`),
  so no logits are computed over the long sequences; layer L's output is `hidden_states[L + 1]`, as before.
- **The engine:** Hugging Face transformers in the training environment, bf16, at the pinned revisions offline
  (Olmo `d97e442`, Qwen3 8B `b968826`), one run at a time, no cache. One A100.
- **The output** (Sol's `out/m4feat/`, copied to the Mac, gitignored): `feats_<model>.npy` (one float32 row a run,
  3 × the hidden size) and `feats_<model>.json` (numbers, ids and paths only: the rows' run ids, labels and token
  counts, the layers, the revision, the left-out runs by reason).
- **The job checks itself** (`feats.py check`): every planned run has one row or one counted reason; the rows are
  finite; each row's width is 3 × the hidden size. It exits 1 if not, so the probe's read can be chained afterok.
- **The secondary target** (hint-driven, v1's twins) is built separately, after this.

## The read on validation (Dec 17, written before any feature or score exists)

- **Scores:** each run's probe score is its held-out fold's (`probe.cv_auroc`: 5 folds grouped by question, λ chosen
  on the training folds alone by grouped inner folds). So no run is scored by a probe that saw it.
- **H4's AUROC** (tool-wrong) is the AUROC of those held-out scores against the label, over the rows.
- **The cutoff** (F §13) is chosen over those held-out scores: `probe.choose_cutoff`, the gated answers' 0.5·a_c +
  0.5·a_w, which is EA averaged over r's grid. Every tool run counts: a left-out run (its own tool call) has score
  −∞ and never fires. The original answer is B0's; the decision is M3a's for the same key.
- **M4's numbers and its §9 verdict** are then `f_report.summary` with those scores and that cutoff, beside B0, B1,
  B3 and M3a. The cutoff is tuned on the runs it is read on, as §13 sets it; the report says so.
- **For the test (frozen, Phase 5):** the probe refit on every validation row, with λ chosen by the same grouped
  folds over all of them, and the cutoff above. A test run gets its score from its own forward pass.

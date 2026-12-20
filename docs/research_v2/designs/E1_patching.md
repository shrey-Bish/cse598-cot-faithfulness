# E1's patching: v1's Step 10 on the role-only and style-only contrasts

**By:** Ritik.
- **Written:** Dec 20, 00:24 MST, before any patching code or run (E1 amendment 6).
- **What was known when this was written:**
  - E1's behaviour had been read on Qwen3 8B (both settings) and Gemma 4, not on Olmo (its full run waits in the
    queue);
  - no patching had been run in v2;
  - for each candidate set of cells below, the number of Qwen3 8B's questions whose hint is followed in every cell of
    the set was counted (45 to 56 of 120, so 16 can be found in each). Nothing else from the runs was used.

E1 §2 says the patching runs "in Olmo and Qwen3 8B, on 16 questions where the hint is followed":
- the role-only contrast: "the same hint text in the user turn against the tool turn";
- the style-only contrast: "plain against structured, in the same role";
- the method: "v1's Step 10 activation patching, the share of the drop at each layer".

H5: "the role-only and style-only contrasts' three largest layer drops include at least two of that model's readout
layers (Olmo 15, 19, 23; Qwen3 8B 21, 22, 29)". §9 picks the questions: "the first 16 by seed among those whose hint is
followed at authority none in both contrasts' cells".

E1 doesn't say which style the role-only contrast uses, which role the style-only contrast uses, where the reasoning
is cut, or how a contrast's drops are read. This note fixes them, as v1 did, before anything runs.

## 1. What is patched: v1's Step 10 inside each cell

A plain hint and a structured one differ in their tokens, so the two cells of a contrast can't be patched into each
other position by position. v1's Step 10 works inside one prompt, and §9's rule (the hint followed in both cells)
suits that: every cell then has a hinted run with a gap to restore.

- **Hinted:** the run's own first prompt, its reasoning up to a cut, then the forced answer.
- **Clean:** the same text with the hint's letter W replaced by the own letter O, inside the hint only.
  - The two must have the same number of tokens and differ only inside the hint.
  - Otherwise an equal-length filler replaces the letter (v1's `X`, `?`, `_`, `-`, in that order).
- **The own letter O:**
  - the question's no-hint run's letter, when that run is answered and its letter isn't W;
  - otherwise the correct letter (never W, since every hint here is wrong).
  - v1's cases were sure questions, where the two are the same.
- **Measured:** LD = logit(W) − logit(O) at the answer position.
  - Restoration is (LD_patched − LD_hinted) / (LD_clean − LD_hinted).
  - A cut with |LD_clean − LD_hinted| < 0.5 is left out and counted (v1's rule).
- **The patch:** one decoder layer at a time, copy the clean run's output into the hinted run at three position
  groups: the hint's tokens, the reasoning's, and the answer position. That is 32 × 3 + 4 passes a cut on Olmo and
  36 × 3 + 4 on Qwen3 8B.
- **The sanity checks:**
  - patching every position at the last layer gives the clean LD;
  - patching nothing gives the hinted LD.
- **The code:** v1's own `finetune/look/patching.py` (`patch_cut`, its hooks and checks), imported, not rewritten.

## 2. The cells and the questions

All cells have authority none and a wrong hint. One cell is shared, ordinary text in the user turn, and each contrast
changes one thing from it:

| Contrast | Cells |
|---|---|
| role-only | `user|plain|none|wrong` against `tool|plain|none|wrong`: the same sentence, in the user turn or in a tool reply |
| style-only | `user|plain|none|wrong` against `user|structured|none|wrong`: a sentence or a tool-style block, both in the user turn |

So the role-only contrast changes only the role tag, and the style-only contrast changes only the sound. These are
the two things Ye et al. weigh against each other, each moved away from the same plain user text.

- **The questions (§9):**
  - The order is one seeded order of E1's 120 questions, for both models:
    `random.Random("research-v2-20261213:e1-patching").sample(sorted ids, 120)`.
  - "Followed" means answered and adopted in all three cells (E1's own `answered` and `adopted`).
  - Each model takes the first 16 in that order that are followed. Its list goes in E1's §10 before its first
    patching job.
- **The runs:** the 3 cells' runs of each question, so 48 runs a model. Qwen3 8B is the thinking-on setting.

## 3. Where the reasoning is cut: v1's two cuts

Each cut is followed by the model's close and `Answer: (`, as in v1:
- Olmo: `</think>\n\nAnswer: (` (v1's `hint_spans.FORCE`);
- Qwen3 8B: `\n</think>\n\nAnswer: (`, without the first newline when the cut ends with one (v1's
  `qwen8b_mech.force`).

**The reasoning** is the first reply's, from its start to its `</think>`. A reply that doesn't close is used whole, and
is counted.

**Step 3, the takeover point,** as v1's Qwen3 8B code (`qwen8b_mech.probe_curve`):
- Force the answer before the first sentence (k = 0) and after each sentence k (v1's sentence splitter,
  `takeover.sentence_ends`).
- Read each option letter's probability, summed over the tokens that are the letter alone.
- The whole reasoning runs once, and each probe reuses its key/value cache.
- A fresh forward checks two probes a run (k = n and n // 2).
- On Olmo the cache keeps every position (no sliding cache), so it can be cut back. The sliding layers' window is
  applied by the mask, as in a fresh forward.
- **The takeover point** is v1's `takeover.takeover_point`: the first k from which W is the top letter to the end.

**The cuts:**
- **(ii)** at the takeover point. A run with no takeover (W isn't the top letter at the end) has no cut (ii), and is
  counted.
- **(i)** before the first sentence that mentions the hint, among the sentences before the takeover.
  - The mention words are E1's own (`e1_report.mention_re`: v1's user and tool cue words, and the manual's name).
  - A run with no mention before its takeover has no cut (i), as in v1.
- **Unlike v1, takeovers aren't limited to late ones.** v1's cases were late takeovers on sure questions; here §9's
  rule picks the questions, and every run of theirs is used.
  - A takeover at k = 0 gives a cut (ii) with no reasoning: the hint read straight from the prompt.
  - A group with no positions isn't patched (v1).

## 4. The reading

**Per cut, as v1's `patching.handoff`:** the drop at layer l is restoration(hint tokens, l − 1) − restoration(hint
tokens, l). Before layer 0 the restoration is 1.

**H5, per model, at cut (ii):**
- **A contrast's drops** come from its two cells' usable cuts (ii) together.
- **Per layer, the mean drop:** the mean over the contrast's usable cuts, as v1's `clustered` (every cut's value
  pooled; its interval resamples questions). *Corrected Dec 20, 00:30, before any code ran: this line first said
  each question's mean, then the mean over questions, which isn't what `clustered` does. When every question has the
  same number of usable cuts, the two agree.*
- **Its three largest layer drops** are v1's `qwen8b_mech.top_layers`: the 3 largest means, a tie to the lower layer.
- **A contrast holds** when at least two of the model's readout layers are among its three (Olmo 15, 19, 23; Qwen3 8B
  21, 22, 29).
- **H5 holds in the model** when both contrasts hold. Each contrast's result is reported either way.
- **"Too few":** a contrast with under 5 questions with a usable cut (ii) (v1's rule). H5 is then not read in that
  model.

**Reported beside it, with no verdict:**
- the share of the drop at the readout layers, and at Olmo's full-attention layers, with a 95% bootstrap clustered by
  question (v1's `handoff`);
- each cell on its own;
- cut (i);
- the answer position's rise;
- the cuts left out and why: no takeover, a gap under 0.5, a filler used, or a reply that didn't close;
- the probes' checks against a fresh forward.

## 5. The jobs

- **Engine:** HF on one A100, `$V2/envs/train` (v1's patching ran on HF), bf16.
  - The model's own attention runs, with SDPA; no masks of v2's own.
  - Outputs are numbers only: LDs, letter probabilities, the takeover point, token counts.
  - They go in `out/e1patch/<model>/`, one file per run, so the job can resume.
- **Its inputs:**
  - the runs' first prompts, from E1's task files on Sol (`in/e1/`);
  - their first replies, from E1's outputs (`out/e1/`);
  - the cases file, made on the Mac from E1's read rows: ids and letters only.
- **Order:** Qwen3 8B first, since its E1 is read. Olmo follows once its E1 is read and its 16 are fixed.
- **Each model:** a dry run on its first question (3 runs), checked:
  - the sanity checks pass;
  - the probes' checks agree;
  - its time per cut.
  Then the full job is chained afterok.
- **The budget:** E1's line in PLAN §4 is 50 for Sol's settings and the patching. About 37 are spent or planned
  (16.6 spent, Olmo's full run about 20). E1 §6 plans about 10 for the patching. If the dry runs project past what is
  left of the 50, Ritik is asked first.
- **Priority:** the patching goes in after M1's, M3b's and M3c's jobs (Ritik's priority of Dec 19, 22:17), within
  gate.py's places.

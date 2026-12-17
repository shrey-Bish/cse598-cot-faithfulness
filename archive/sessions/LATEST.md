# Session log: research v2, M4's features job and its read on validation, written while Sol's queue waits (2026-12-17 09:03 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-17](2026-12-17/DAILY_2026-12-17.md).
- **Previous log:** [0836](2026-12-17/2026-12-17_0836_A_research-v2-successors-chained-afterok-m3a-olmo-builds-its-tasks.md)
  (successors chained at once; M3a on Olmo builds its own tasks).

## 0. Input (09:03)

- "continue from STATE.md".
- **Sol at 09:03:** nothing has ended. All four v2 places are taken. squeue's estimates: M3a on Qwen3 8B 20:25, B3
  on Olmo 21:25, the blind runs on Olmo 21:35 (22:50 at the read after 8a68c26's sync). 4456026 waits on its dependency.
- The watcher (93985) and `caffeinate` (8462) are running.

## 1. What next (STATE: Phase 3)

- Phase 3 still has B4's grid, M4 on validation, and E1's Sol part. Each needs a runner on the Hugging Face model,
  and none exists yet.
- **M4 first,** for three reasons:
  - its verdict needs M3a's validation, due tonight;
  - its features are also B4's direction (F §3: wrong-tool minus right-tool mean at the answer position);
  - its features job is cheap.
- **What a saved run holds:** the final reply's reasoning only, not each round's prompt.
  - So a forward pass over "the prompt and the generated reasoning" is fully defined only for runs where the model
    made no tool call of its own.
  - Counted on the Mac (numbers only): 2 of Olmo's 640 B0 tool runs made such a call, and 1 of Qwen3 8B's.
- **v1's twins (the secondary target):** the same prompt with the hint's letter replaced by the model's own no-hint
  letter, kept at an equal token count (`finetune/look/patching.py`), labelled by forced answers. Built separately,
  later.

## 2. M4's features job (8a68c26)

- **Rules written first** (M4's design, "The features job", 09:05):
  - **runs:** B0's 640 validation tool runs a model, each saved once with its task's prompt;
  - **text:** the first prompt, the final reasoning and v1's close; the position is the `(`;
  - **left out and counted, no score:** the model's own tool call, or an engine error;
  - **label:** tool-wrong, from the run's key;
  - **model:** the base model, so no logits over 30k-token texts;
  - **environment:** the training environment, offline, at the pinned snapshot (as `lora_check.py` loads it);
  - **check:** the job's own, exit 1 on a fault.
- **Code:**
  - `research_v2/feats.py`: `plan`, `extract`, `check`, and `run` and `check` commands;
  - `research_v2/sol/feats.sbatch`: run, then check.
- **Tests:** 9 new. Seven mutations were each caught, one of them only after a test was added: the LM head must not
  run.
- **On the real B0 runs** (the Mac, numbers only):

  | Model | Rows | Left out (own tool call) | Wrong-tool rows | Mean tokens | Max tokens |
  |---|---|---|---|---|---|
  | Olmo | 638 | 2 | 318 | 10,951 | 32,584 |
  | Qwen3 8B | 639 | 1 | 319 | 5,138 | 32,774 |

## 3. M4's read on validation (5c854b0)

- **Rules written first** (M4's design, "The read on validation", 09:11):
  - **scores:** each run's held-out fold score (5 folds grouped by question, λ by inner folds);
  - **H4's AUROC:** taken over those scores;
  - **F §13's cutoff:** chosen over those scores and every B0 tool run, with M3a's decision. A run with no forward pass
    scores −∞ and never fires;
  - **then** `f_report.summary` with M4. The report says the cutoff is tuned on the runs it is read on, as §13 sets
    it;
  - **for the test:** the probe is refit on every validation row.
- **Code:** `f_read.py m4` (`m4_scores`, `m4_cutoff`, `m4_summary`). `probe.choose_cutoff` now considers only finite
  scores and +∞ as cutoffs: before, a −∞ score made −∞ a candidate, which fired every run.
- **Tests:** 3 new. Of six mutations, four were caught. The other two are equivalent: swapping the tool-right labels
  leaves 0.5·a_c + 0.5·a_w unchanged.
- **Research v2's suite:** 357 passed, 4 xfailed, with hygiene and links.

## 4. Next

- **M4's features jobs as places free** (line `M4`, 1 A100): a dry run (`--limit 40`), then the full run chained
  afterok. Qwen3 8B's first.
- **M4's verdict on a model** once its features and M3a's validation are in: a verdict, read in a session.
- **Then:** v1's twins (H4's secondary target), B4's steered generation, and E1's Sol settings.

## 5. Records

- STATE: the summary line and Next on Sol.
- M4's design: two sections.
- Commits 8a68c26 and 5c854b0, each pushed and synced to Sol.

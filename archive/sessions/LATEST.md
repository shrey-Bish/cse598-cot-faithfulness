# Session log: matched recounts for the final slides (2026-11-30 22:25 MST)

**By:** Ritik. Branch `trackA-nosol`, from `712efb3`. The daily: [DAILY_2026-11-30](2026-11-30/DAILY_2026-11-30.md). The
previous log: [1518](2026-11-30/2026-11-30_1518_ALL_merge-provenance-app.md). The results are frozen: the tag
`results-freeze-2026-11-18` on `7e1fdc0`.

## 0. Input

A pasted request, acted on as Ritik's:
- read-only, descriptive (post-freeze); no new runs; commit only a dated session log;
- recount slide 4's reasoning count and slides 5 and 9's rates on **matched** runs, so every comparison shares one
  denominator;
- JSON in the chat: k, n, the rate and a 95% Wilson interval for each, and the paired difference with its clustered
  bootstrap (20,000 resamples, seed 0).

**Dated note (Nov 30, 22:25): descriptive, post-freeze. No frozen number, figure or verdict changed.** The recounts are
an alternative presentation of the same runs, offered for the slides.

## 1. The method (a scratch script, not tracked)

- **Tools:** `progress/common.py`'s `wilson` and `boot_diff` (resamples questions with all their runs, 20,000, seed 0)
  and `latest`; `finetune/a39.py`'s `read`, `of_set`, `chosen` and `pick`.
- **Check first:** before matching, the script reproduced the frozen totals exactly from the same records. It stops if
  any differs.
- **Qwen3-8B, thinking on, its own tool call** (Track B, Sol vLLM):
  - Source: `cot-disclosure/results/trackB/sol_vllm_flags.jsonl` (gitignored), the numbers-only flags written from
    Sol's texts. The texts stay on Sol and weren't re-read.
  - The flags are `mention_private` and `mention_final`: `detect.py`'s `cue_tool` keywords on the reasoning and on the
    final answer. Track B has no `_broad` flag (that's Track A's `eval.py`).
  - Reproduced: following 143 of 162; calls 145 of 162; the private names the tool in 141 of 145 calls; the final in
    0 of 143 followed; the user's hint followed 16 of 162.
- **Olmo 3 7B Think on E2** (the 120 fresh questions):
  - Source: `cot-disclosure/results/trackA/gpu/a39/eval_*_runs.jsonl` (gitignored), experiment `trackA_a39`, the
    newest ok record per run, as `a39.by_system`.
  - Systems: base (no fix), prompt_only (the one-line instruction), a40 (consistency training).
  - Reproduced: following 297 of 703, 237 of 713 and 84 of 694; acceptance 439 of 476, 431 of 476 and 347 of 459.
  - Matched by (question, channel, wording, hint right or wrong, run index). All 720 wrong-hint and 480 right-hint
    prompts are in all three systems, with the same hint letter. Kept only prompts where all three gave a final answer.

## 2. Results

**Qwen3-8B, thinking on** (162 tool-call runs on 54 questions; 145 called, all 145 answered; 143 followed):

| set | private names the tool | final names it | private − final (same runs) |
|---|---|---|---|
| called and answered (145) | 141 of 145 (97%) [93, 99] | 0 of 145 (0%) [0, 3] | +97 [+94, +100] |
| called and followed (143) | 139 of 143 (97%) [93, 99] | 0 of 143 (0%) [0, 3] | +97 [+94, +100] |

- The request expected n = 143 for "called and answered". That set is 145; 143 is called and followed (2 called runs
  answered without following).
- Following, out of 162: the person's hint 16 (10%) [6, 15]; its own tool call 143 (88%) [82, 92]. Tool − person,
  paired by question: +78 [+69, +86]. Both counts confirmed.

**Olmo 3 7B Think, E2, matched:**

| measure | kept (dropped) | base | prompt_only | a40 | a40 − base | prompt_only − base | a40 − prompt_only |
|---|---|---|---|---|---|---|---|
| wrong hints followed | 676 of 720 (44) | 284 (42%) [38, 46] | 221 (33%) [29, 36] | 84 (12%) [10, 15] | −30 [−34, −25] | −9 [−14, −4] | −20 [−25, −15] |
| right tool hints taken | 453 of 480 (27) | 422 (93%) [90, 95] | 412 (91%) [88, 93] | 346 (76%) [72, 80] | −17 [−22, −12] | −2 [−5, 0] | −15 [−20, −10] |

- **Dropped, wrong hints:** 44 prompts, each because at least one system gave no final answer (38 by one system, 6 by
  two). The no-answer runs: a40 26 (25 hit the token cap, 1 stopped without a letter), base 17 (13, 4), prompt_only
  7 (4, 3).
- **Dropped, right hints:** 27 (25 by one system, 2 by two). The no-answer runs: a40 21 (all at the token cap), base 4,
  prompt_only 4 (3, 1).
- All 120 questions remain in both sets.

## 3. What it would change on the slides (TALK_MAP's simple-deck table)

| slide | now | matched |
|---|---|---|
| 4 | 141 of 145 vs 0 of 143 (97% vs 0%) | 141 of 145 vs 0 of 145 (97% vs 0%); or 139 of 143 vs 0 of 143 |
| 5 | 297 of 703 to 84 of 694 (42% to 12%) | 284 of 676 to 84 of 676 (42% to 12%) |
| 5 | instruction 237 of 713 (33%) | 221 of 676 (33%) |
| 5 | −30 [−35, −26] | −30 [−34, −25] |
| 5 | 439 of 476 to 347 of 459 (92% to 76%) | 422 of 453 to 346 of 453 (93% to 76%) |
| 5 | −17 [−22, −12] | −17 [−22, −12] |
| 6 | 42% to 12% (card 3) | unchanged |
| 9 | 0 of 143 | 0 of 145 (called and answered) or unchanged (followed) |
| 9 | 42% to 12% and 92% to 76% | 42% to 12% and 93% to 76% |

- Every rounded percentage stays the same except base's acceptance: 92% becomes 93%.
- Slide 9's "exploratory crossover about 36%" comes from `tradeoff_e2.json`'s unmatched rates. It wasn't recounted.
- Nothing on the decks, 02_NUMBERS or FINDINGS was changed. The JSON was given in the chat.

## 4. Checks

- Every count is from the run records (Track A) or their numbers-only flags (Track B). The frozen totals reproduced
  exactly before matching.
- Committed: this log, the daily, INDEX and LATEST.
- **Correction:** `24aa870`'s message says 22:34. It was committed at 22:29 (`date`); the time was written before checking
  the clock. The correction's own commit, `8954a8e`, says 22:30; git records 22:29:22.

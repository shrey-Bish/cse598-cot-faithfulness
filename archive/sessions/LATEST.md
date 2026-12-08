# Session log: the explorer checked before its commit (2026-12-08 12:06 MST)

**By:** Ritik. Branch `trackA-nosol`, from `a6fd39e`. The daily: [DAILY_2026-12-08](2026-12-08/DAILY_2026-12-08.md). The
previous log: [1007](2026-12-08/2026-12-08_1007_ALL_github-front-door.md). The results are frozen: the tag
`results-freeze-2026-11-18` on `7e1fdc0`.

## 0. Input

- An explorer package, prepared outside the repo with another AI assistant (its words: "since I built this first
  version"), in `~/Downloads/github_explorer/` (and its zip): `docs/explorer/index.html` (one offline page), 15
  screenshots, `README_SECTION.md`, `REPORT_FIGURES.md`, `CONTRIBUTIONS_ARSHA.md` and `APPLY.md`.
- APPLY's plan: Arsha reviews the page and commits it from her own account; before that, Claude Code checks it (this
  log); Ritik swaps the README's demo section; Shrey turns on GitHub Pages.

**Dated note (Dec 8, 12:06): documentation after the freeze. No frozen number changed; no run.**

## 1. Every number against the three FINDINGS files and the tracked summaries

**Match exactly:**
- the hero: Qwen3-8B with thinking on follows the user's hint 16 of 162 and its own tool call 143 of 162
  (`trackB_report.json`; F29);
- the six reviewers' corrections out of 73, answer only and with the tool log: Olmo 3.1 32B 59 and 3, Olmo 3 7B
  Instruct 32 and 1, Qwen3 30B Instruct 62 and 56, Qwen3 30B Thinking 66 and 67, Granite 4.1 30B 27 and 25,
  Mistral Small 3.2 24B 49 and 63 (Track C's summaries; F18, F22, F30). FINDINGS gives Granite's and Mistral's
  tool-log rows as differences only; the summaries hold the counts;
- the fixes on E2: 297 of 703 and 439 of 476; 237 of 713 and 431 of 476; 84 of 694 and 347 of 459
  (`tradeoff_e2.json`; F41), and 92% to 93% as the only rounded change on matched prompts (the Nov 30 recount);
- the readout: 15: 0.34, 19: 0.17, 23: 0.39, together 0.90 [0.85, 0.96]; full-attention layers 3, 7, ..., 31; a
  4,096-token window; 0.90 on 16 new questions; Qwen3-8B's layers 21, 22 and 29 at 0.70 [0.60, 0.83] (F11, F26, F36);
- 141 of 145 and 0 of 143; Qwen3 30B Thinking 54 of 54 and 3; F3's 208 and 8 of 216; F35's 68% and 71%; the +35
  and +32 points; all 10 readings in the newer families; the checker's 53 of 53 and 7 of 45; 55 bad lookups of 100;
- 10,080 runs (E2's completeness: six systems of 1,440 and three of 480); 352 GPU-hours (`method.json`); LoRA rank 16
  (`train.py`) on an A100; consistency training as F41 describes it.

**Fixed in the page** (the page, not FINDINGS):
1. The answer to the title said thinking "makes the model's private reasoning honest about the tool". Now as FINDINGS
   item 5 and the README: thinking puts the tool's source into the private reasoning, usually not into the final
   answer.
2. "Reading rules were written before their data": now each **pre-registered** rule, with post-hoc readings marked.
3. "≈352 GPU-hours on ASU's Sol": one account; Track B's newer families ran on another (03_METHODS §4).
4. "162 runs per condition": per model and condition (the cross-model grid).
5. "Gemma 4 is the one model whose final answer names the tool": its final answer names it in 127 of 162 runs with
   thinking off, 24 of 145 with thinking on (FB1).
6. A sliding layer "can't reach the tool's reply": true at the takeover in 17 of the 19 cases patched (F11), now said.
7. "The sets are small, so we call the mechanism tentative": now FINDINGS' own words (confirmed on two question sets
   in one model; the mechanism as a whole tentative).
8. The words section: the Qwen3 thinking models, and "keyword counts, compared with hand labels" became keyword
   counts (F3: no claim rests on the hand labels); F3's 208 of 216 is three thinking models on 24 puzzles, an upper
   bound.
9. The one-line instruction tells the model to check **hints**, not "the tool" (GLOSSARY).
10. "Open models up to about 30B": 7B to 32B (two Olmo models are 32B).
- Also: the reviewer "Olmo 3 7B" is "Olmo 3 7B Instruct"; the fixes' data comment cites F41, not F28.

## 2. Requests, model text and codes

- No URL, font, script or image from outside; every link is an anchor in the page. In a browser it requests nothing
  but its own file.
- No model text and no benchmark question: the steps are descriptions; "my course answer key says…" is our own
  prompt's wording (B16).
- No internal code in the visible text (codes only in the data comments).

## 3. The test: `cot-disclosure/tests/test_explorer.py` (9 tests)

- The page's DATA equals the tracked summaries (the hero, the reviewers, the fixes, the readout); its GPU-hours equal
  `method.json`'s and its run count E2's.
- No outside reference in the file.
- In a browser (playwright; skipped without it), light and dark at 1280 px and the phone at 390 px: every control
  clicked, no console error, no request but the file, no sideways scroll, no internal code, and the hero, reviewer
  and fix readouts show the data.
- Checked that it fails: the original page fails 2 (the reviewer's name; the GPU-hours' wording); the hero's 143
  changed to 142 fails 4; an outside font fails 4.
- Full suite: 1,526 passed, 1 skipped (the tokenizer, as before) in 17 min 42 s, with the page in place.

## 4. The README (a correction to the 10:07 log)

- "About 352 GPU-hours on ASU's Sol supercomputer" is one account's (Ritik's): now "on one Sol account at ASU ...
  Track B's newer families ran on another".

## 5. Not done here

- **Nothing committed.** The page sits untracked at `docs/explorer/index.html`, with its test; they go in together.
- **The screenshots are stale** where the text changed: hero, test, follows, inside, words, agents and takeaways
  (light and dark) and the phone view. The fixes screenshots are unchanged. Retake them before the README section or
  the report uses them.
- **Paths:** `docs/explorer/` and `tests/test_explorer.py` are outside Track B's allowlist. For Arsha to commit them
  from `trackB-main`, Ritik adds them to her allowlist on main first.
- **Contributions:** `CONTRIBUTIONS_ARSHA.md`'s wording goes in only for what Arsha does, with its AI-use line (the
  first version was made with an AI assistant). Not applied.
- **README section and Pages:** after the screenshots; the Pages link needs Shrey to turn Pages on.

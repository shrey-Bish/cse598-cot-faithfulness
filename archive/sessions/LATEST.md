# Session log: the README's architecture diagram and the patching animation (2026-12-10 10:17 MST)

**By:** Ritik. Branch `trackA-nosol`, from `2fc9b15` (the license commit, on `main`). The daily:
[DAILY_2026-12-10](2026-12-10/DAILY_2026-12-10.md). The previous log: [1004](2026-12-10/2026-12-10_1004_ALL_license-tag-release.md). The
results are frozen: the tag `results-freeze-2026-11-18` on `7e1fdc0`.

## 0. Input

Ritik, while CI run #5 ran on `2fc9b15`:
- "Put the architecture diagram also in the readme at the initial part, it looks good";
- "maybe an animation explaining the activation patching we did and found layers 15, etc and then put a lora adapter,
  adding a gif would make it look good."

Acted on as his. The tag `v1.0.0` waits for this commit's CI, so that the release has the new README. That follows
the 10:04 plan: tag the CI-green head of `main`.

**Dated note (Dec 10, 10:17): documentation after the freeze. No frozen number, figure or verdict changed; no run.
The animation draws only numbers already in the tracked summaries.**

## 1. The architecture diagram

- **The image:** the report's Figure 1 (`docs/paper/final_report/figures/method.png`), the diagram in the submitted
  PDF.
- **Where it goes:** under the README's one-paragraph summary, before the three-levels map. It has alt text and a
  one-line caption.

## 2. The animation (`docs/figures/patching_lora.gif`)

- **Its source:**
  - built by `cot-disclosure/tools/readme_gif/make_patching_gif.py` from `patching.html`, an SVG page drawn from
    injected DATA;
  - Playwright takes the frames at 2x, and ffmpeg makes a 128-colour palette;
  - the result is 960 × 512, 43 planned frames, 26.4 s, 0.27 MB, and it loops.
- **The five scenes:**
  1. Twin prompts one token apart (F11's design: the clean prompt has the model's own answer where the hint's
     letter was).
  2. The sweep: one layer at a time, the clean run's state at the hint's tokens copied into the hinted run. Each
     layer's drop is drawn from `step10_handoff.json` (cut (ii), all 32 means).
  3. The three layers:
     - 15, 19 and 23 carry 0.90 [0.85, 0.96]; per layer 0.34, 0.17 and 0.39; every other layer is under 0.05
       (F11: 19 cuts, 9 questions);
     - 0.90 [0.76, 1.06] on 16 new questions (F26);
     - Qwen3 8B's own layers 21, 22 and 29 carry 0.70 [0.60, 0.83] (F36).
  4. A LoRA adapter on just those layers:
     - the frozen W plus B·A at rank 16;
     - 1.6 M trainable parameters, 3.9% of LoRA on every layer (40.0 M). Computed from the model's shape as F20
       gives it: 1,572,864 and 39,976,960.
  5. The result on the held-out 30 (F28, `eval_report.json`):
     - wrong hints followed: base 249 of 530, LoRA on 15, 19 and 23 212 of 534, the one-line instruction 179 of
       532;
     - the LoRA minus base is −7 points [−13, −2].
     - The page says: "Fewer wrong hints followed than the base model, but more than with a one-line instruction."
- **Honest limits:**
  - the letters J and F are an illustration (the explorer's example);
  - the README's caption says the patching rests on 19 cuts from 9 questions and is tentative, as the README's
    limitations do.
- **Checks:**
  - the renderer refuses any text outside the canvas or overlapping another. Across three drafts it found the moving
    layer label colliding with the stack's end labels, and one line too long; each was fixed;
  - every scene was looked at, at 2x; scenes 2, 3 and 5 again after the fixes, at the GIF's 960 px.
- **Test:** `tests/test_readme_gif.py` (3 tests):
  - the numbers equal F11, F26, F36, F28 and F20;
  - the page reaches nothing outside itself, and no result is typed into its script;
  - the committed GIF's size, loop, frames and timing. ffmpeg's concat list repeats the last frame, so there is one
    frame more than the plan.
  - The test first caught `212` as a typed number: it is the stack's top in pixels, so it was dropped from the list.
- **In the README:** after the "How we did it" table, with alt text, a caption naming the sources and the illustration,
  and a link to the script.

## 3. Other changes

- `docs/RELEASE_NOTES_v1.0.0.md`: the Dec 10 line names the README's diagram and the animation.

## 4. Checks before the commit

- The 56 tests that read these files pass: hygiene, links, paths, submission, the animation.
- `check_links`: 0 broken.
- The full local suite: 1,539 passed, 1 skipped (17:48; the 1,536 before, plus the animation's 3).
- **CI run #5** (`48600867954`) on `2fc9b15`, the license commit, passed in 11 min 55 s:
  - `make reproduce`: 60 of 60;
  - the tests: 1,096 passed, 107 skipped;
  - links and summaries pass.

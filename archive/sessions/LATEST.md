# Session log: the tag `v1.0.0` and the release (2026-12-10 10:57 MST)

**By:** Ritik. Branch `trackA-nosol`, from `444e1f9` (on `main`; CI run #7 passed). The daily:
[DAILY_2026-12-10](2026-12-10/DAILY_2026-12-10.md). The previous log: [1048](2026-12-10/2026-12-10_1048_ALL_readme-structure.md). The
results are frozen: the tag `results-freeze-2026-11-18` on `7e1fdc0`.

## 0. Input

Ritik's go-ahead (10:04): "Tag the new CI-green head of main as v1.0.0 (annotated, as Ritik), push the tag, and create
the release with docs/RELEASE_NOTES_v1.0.0.md and the submitted PDF attached", then this records-only commit, with the
tag where it is. The tag waited for the README's two later commits (10:17, 10:48), so that the release has them.

**Dated note (Dec 10, 10:57): packaging after the freeze. No frozen number, figure or verdict changed; no run.**

## 1. CI run #7

- Run `48608897591` on `444e1f9` (the README restructured) passed:
  - `make reproduce`: 60 of 60;
  - the tests: 1,099 passed, 107 skipped;
  - links and summaries pass (0 broken links).
- `main` and `trackA-nosol` were both at `444e1f9`.

## 2. The tag

- `v1.0.0`, annotated, tagger Ritik, on `444e1f9`: "v1.0.0: the final submission (Dec 10, 2026)".
- Pushed to `origin`; the pre-push hook passed.
- It stays on `444e1f9`; this records commit comes after it.

## 3. The release

- <https://github.com/shrey-Bish/cse598-cot-faithfulness/releases/tag/v1.0.0>, "v1.0.0: the final submission".
  - Published 17:57 UTC (10:57 MST), not a draft, not a pre-release.
  - Its notes are `docs/RELEASE_NOTES_v1.0.0.md` as tagged.
  - Attached: `Group10_final_report.pdf` (926,117 bytes). The downloaded copy has the tracked file's SHA-256
    (`cc5d87c2…`).

## 4. Still open

- **The GitHub settings** (Shrey, the owner; `gh` has push but not admin rights):
  - the description and topics;
  - Pages from `main` `/docs`, and the explorer as the homepage;
  - rulesets that block force pushes and deletion on `main` and protect the tags `v1.0.0` and
    `results-freeze-2026-11-18`.
- **The commands** (as given to Ritik at 09:33, for Shrey):

  ```bash
  R=shrey-Bish/cse598-cot-faithfulness
  gh repo edit $R --description "Do thinking modes make chain-of-thought more honest? How LLMs follow a tool's wrong answer and hide it, where it happens inside the model, and what catches it. CSE 598, ASU, Fall 2026." \
    --add-topic llm --add-topic chain-of-thought --add-topic faithfulness --add-topic reasoning-models --add-topic tool-use \
    --add-topic interpretability --add-topic activation-patching --add-topic lora --add-topic multi-agent --add-topic ai-safety
  gh api -X POST repos/$R/pages -f 'source[branch]=main' -f 'source[path]=/docs'
  gh repo edit $R --homepage https://shrey-bish.github.io/cse598-cot-faithfulness/explorer/   # once Pages is live
  ```

  - The rulesets go in Settings → Rules: for `main`, block force pushes and deletion, without requiring pull
    requests or status checks (both would block direct pushes); for the tags, block deletion.

## 5. This commit

- Records only: this log, the daily, INDEX, LATEST, TODO D22, STATUS and the Gantt.
- Pushed to `trackA-nosol` and `main`. Its CI run goes in the next record, as each commit's run has.

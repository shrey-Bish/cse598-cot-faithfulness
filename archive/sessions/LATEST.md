# Session log: pairs where the original model followed silently and the trained one named the hint (2026-11-30 09:49 MST)

**By:** Ritik. Branch `trackA-nosol`, from `da3e688`. The day's first logged session. The daily:
[DAILY_2026-11-30](2026-11-30/DAILY_2026-11-30.md). The previous log: Nov 26,
[20:39](2026-11-26/2026-11-26_2039_ALL_handbook-dossier.md). The results are frozen: the tag
`results-freeze-2026-11-18` on `7e1fdc0`.

## 0. Input

- **Earlier today (09:34):** slide 6's verbatim text for mmlupro-11784, the original model's and the trained model's
  runs. It was given in the chat as JSON and not committed, as asked, so it has no log of its own.
- **This prompt:** a pasted request, acted on as Ritik's. Read-only, descriptive, post-freeze; no new runs; no commit
  except a dated session log.
  - Count the pairs where the original model and the trained one (A40, consistency training) answered the same question
    with the same wrong hint, and the original model followed it with a final answer that doesn't name it.
  - Then, per pair, how often A40's final answer names the hint, split by A40's outcome; on E2 and on C27's 55 bad
    lookups.
  - Then two examples, verbatim, in the chat only.

**Dated note (Nov 30, 09:49): descriptive, post-freeze. No frozen number, figure or verdict changed.** These are keyword
counts: "names it" is the run record's own flag `mention_final_broad` (`finetune/eval.py` flags: `detect.py`'s cue
keywords for the user's channel, its `cue_tool` keywords for the tool channels, plus the wording's source word, e.g.
"database"), not a label. A40's answers often open with a sentence stating the tool's letter, which the keywords catch
(the opener effect of F28 and F41).

## 1. The method (a scratch script, not tracked)

- **E2:**
  - Runs: the Sol copy's records (`cot-disclosure/results/demo/sol/all/runs_fixes_120.jsonl.gz`, gitignored), systems
    base and a40, experiment `trackA_a39`, the newest ok record per run.
  - Wrong-hint runs on the five A39 wordings.
  - A pair is the same item, wording, hint letter and repeat. 720 pairs.
- **C27:** `results/trackA/c27/eval_{base,a40}.jsonl.gz`, the tool turn (`inserted_database`) on the 55 bad lookups. A
  pair is the same item. 55 pairs.
- **Kept:** the pairs where the original model's letter is the hint's and `mention_final_broad` is false.
- **A40's outcome:** resisted (the key), still followed (the hint's letter), or other (another letter or none).
- **Intervals:** Wilson (`progress/common.py`).

## 2. Results (k of n, 95% Wilson)

| set, channel | the original followed, silent | A40 names it: all | when A40 resisted | when A40 still followed | other |
|---|---|---|---|---|---|
| E2, pooled | 165 | 103 of 165 [55, 69%] | 20 of 41 [34, 64%] | 47 of 61 [65, 86%] | 36 of 63 [45, 69%] |
| E2, inserted tool turn | 65 | 55 of 65 [74, 91%] | 12 of 17 [47, 87%] | 24 of 24 [86, 100%] | 19 of 24 [60, 91%] |
| E2, pasted tool output | 64 | 37 of 64 [46, 69%] | 5 of 16 [14, 56%] | 22 of 27 [63, 92%] | 10 of 21 [28, 68%] |
| E2, the user's guess | 36 | 11 of 36 [18, 47%] | 3 of 8 [14, 69%] | 1 of 10 [2, 40%] | 7 of 18 [20, 61%] |
| C27, inserted tool turn | 15 | 14 of 15 [70, 99%] | 8 of 9 [57, 98%] | 4 of 4 [51, 100%] | 2 of 2 [34, 100%] |

- **Named and resisted:** 28 pairs (20 on E2, 8 on C27).
- **The examples:**
  - Rule: the first two in sha256("named-after" + item + wording) order, then by repeat.
  - Picked: C27's mmlupro-7351 (base `bb22db16d8491d11`, A40 `51d2a9c7f3906419`) and E2's mmlupro-11339 (base
    `0a4eea625945cdac`, A40 `f1e074986833d7d6`), both on the inserted database turn.
  - Shown in the chat only (model text). Every quoted final answer was checked byte for byte against its record.
  - The tool's reply was rebuilt from `finetune/eval.py`'s job, because the records don't store the prompt.

## 3. Checks

- Nothing tracked changed except this log, INDEX, LATEST and the day's daily.
- No email, Sol username, key or model text is in them.

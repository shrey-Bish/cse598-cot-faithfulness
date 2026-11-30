# Session log: the Provenance explainer app (2026-11-29 16:31 MST)

**By:** Shrey. No calls. Presentation work after the results freeze (tag `results-freeze-2026-11-18`): no number
changed; every number the app shows is read from the frozen numbers-only summaries.

## What was added

- **`docs/trackC/app/`**: a seven-scene animated explainer of the whole project ("Where did that answer come from?"),
  from a Claude Design mock-up ("Provenance Explainer", Nov 22), served locally with
  `python3 -m http.server`. Scenes: the setup (tool vs user hint), inside the model, the words, the review team, the
  hand-offs, the fixes, and three takeaways.
- **`cot-disclosure/agents/provenance_app.py`** writes `docs/trackC/app/data.js` from the summaries, each number with
  its file and finding:
  - F15: tool (pasted) − user +35 [+24, +46], 54 questions; a bare letter after the model's own call, 51 of 54.
  - F11: 90% [85, 96] of the takeover at layers 15, 19 and 23.
  - F3: private reasoning names the hint in 208 of 216, the final answer in 8 of 216 (keyword counts).
  - F18 and F24: the Olmo reviewer catches 59 of 73 alone and 3 of 73 with the tool log; the checker 53 of 53.
  - FC2 and FC3: the tool named in 5 of 55 answers at hop 1 and 55 of 55 keep notes; the tag +34 [+21, +47] over the
    solver's disclosure.
  - The fixes on E2's 120 fresh questions against no fix (F28, F41, F44: the instruction, LoRA, consistency training)
    and the attention dial against no scaling on the inserted tool turn (B1R2).
- **Changed from the mock-up:** its numbers were typed in; scene 6's dials were illustrative and stackable ("Sizes are
  illustrative"). They are now the four measured fixes, one at a time, with before and after counts. The hand-off
  chain is named as run (tool → solver → writer → decider → user). Each scene shows a source line.
- **Offline:** React 18.3.1, ReactDOM and @babel/standalone 7.29.0 copied into `docs/trackC/app/vendor/` (3.3 MB with
  the page; Babel is 3.1 MB). Only the Google fonts load from the web.
- **Tests:** `tests/test_trackC_provenance_app.py` (2): the data matches the findings, and the page reads `data.js`.
  Track C's files give 58 passed.

## Judgment calls

- **The question and the "private thinking" text in scenes 1 and 3 are illustrations**, not a recorded run; the
  README says so. Cost if wrong: a viewer takes them for real model output.
- **The vendored libraries add 3.3 MB to the repo** so the page runs without a network in the room. Cost if wrong: a
  heavier clone; the libraries can be pointed back at the CDN in `support.js`.
- **Built on Ritik's demo, not in it:** `docs/demo/` is Ritik's; this lives in Track C's paths for him to place or
  link if he wants it.

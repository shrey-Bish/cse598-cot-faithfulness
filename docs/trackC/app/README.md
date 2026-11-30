# Provenance: the project as a guided simulation

A seven-scene animated explainer of the whole project ("Where did that answer come from?"), from the Claude Design
mock-up "Provenance Explainer", wired to the frozen results. Track C's; local for now.

- **Run it:** `cd docs/trackC/app && python3 -m http.server 8600`, then open http://127.0.0.1:8600/ (it must be served,
  not opened as a file). Arrow keys or Next/Back step through the scenes.
- **Its numbers** are in `data.js`, written by `cot-disclosure/agents/provenance_app.py` from the numbers-only
  summaries (no calls). Each scene shows its source line (finding, model, set). Rebuild after any summary change:
  `../.venv/bin/python agents/provenance_app.py` from `cot-disclosure/`.
- **Offline:** React, ReactDOM and Babel are in `vendor/` (react 18.3.1, @babel/standalone 7.29.0); only the Google
  fonts load from the web (it falls back to system fonts without them).
- **Changed from the mock-up:** every result number reads from `data.js`; the hand-off chain is named as run (tool →
  solver → writer → decider → user); scene 6's dials were illustrative and stackable, and are now the four measured
  fixes, one at a time, each with its before/after counts. The question and the "private thinking" text in scenes 1
  and 3 are illustrations, not a recorded run.

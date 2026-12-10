# v1.0.0: the final submission

CSE 598, Arizona State University, Fall 2026. Group 10: Ritik Agarwal, Arsha Jindal and Shrey Bishnoi.

Released Dec 10, 2026, after the report's submission: the tag `v1.0.0` on main, with the submitted report
(`Group10_final_report.pdf`) attached.

## What this release is

The final state of the project: the submitted report and its source, the code, the numbers-only results, the
findings, the report material, the explorer and the demo, and the reproduction guide. The results themselves were frozen on Nov 18 at the tag `results-freeze-2026-11-18`; this
release adds only presentation and documentation work after that date, each change recorded in a dated session log.

## The answer to the title

Mixed. Thinking puts a tool's source into the private reasoning, but usually not into the final answer the user
reads, and it does not stop the model from following a tool's wrong answer.

## Highlights

- **Tools pull harder than people:** the same wrong answer is taken far more often from a tool, in every answering
  model tested (8 of the 12 open models; the other 4 were reviewers).
- **The answer hides the source:** after a tool call, reasoning names the tool far more often than the final answer.
- **Mechanism:** layers 15, 19 and 23 of Olmo 3 7B Think carry 0.90 [0.85, 0.96] of the hint's effect; replicated in
  Qwen3 8B (0.70).
- **Fixes trade off:** consistency training cuts wrong hints followed but also correct tool answers taken.
- **Downstream:** reviewers can defer to the tool's log; an independent checker stopped 53 of 53 wrong answers.

## What's in the repo

- `docs/paper/final_report/`: the report as submitted (`Group10_final_report.pdf`, 5 pages) and its LaTeX source;
  `make report` builds it.
- `make setup` then `make reproduce`: recomputes and checks the report's 60 numbers (48 results, 12 settings) from
  the tracked summaries, on a laptop with no key or GPU.
- `docs/FINDINGS.md`: every result with its numbers, intervals and status.
- `docs/paper/`: report material, claims with evidence and objections, related work, figures and the supplement.
- `docs/explorer/index.html`: the project explorer, one offline page; `docs/demo/index.html`, the earlier demo.
- `cot-disclosure/`: all code, configs and 1,500+ CPU tests.
- `REPRODUCE.md`: how to rerun everything, on a laptop or from the runs.

## Not included

Model outputs, checkpoints and caches: they are large, and model text is not ours to publish. They travel as three
checksummed bundles (`docs/submission/BUNDLES.sha256`). The only benchmark text included is the three question files
in `cot-disclosure/data/progress/` (MMLU-Pro questions under MMLU-Pro's MIT license, and our own puzzles; its README
gives the attribution).

## Since the freeze (descriptive, no frozen number changed)

- Nov 26: the trained model as the solver in the pipeline (pre-registered, exploratory).
- Nov 30: the named-after pairs (descriptive keyword counts); the matched recount used on the final slides; Track C's
  Provenance app merged.
- Dec 3: the final talk.
- Dec 8: the README, citation metadata, continuous integration and the contribution statement; the explorer; `make
  reproduce`; the report's LaTeX source.
- Dec 10: the report submitted; its PDF and its source as submitted (from Overleaf) in the repo; the contributions,
  the talk order as delivered (Arsha slides 1–3, Ritik 4–6, Shrey 7–10) and the AI-use inventory matched to the
  report; the benchmark data note; `CITATION.cff` at 1.0.0 with the report as the preferred citation; the CI's
  actions on Node 24; the README restructured for readers, with the architecture diagram and an animation of the patching and the LoRA
  adapter on layers 15, 19 and 23. The MIT license (`LICENSE`), agreed in writing by all three of us; the files that come from
  others keep their own licenses (the README's License section).

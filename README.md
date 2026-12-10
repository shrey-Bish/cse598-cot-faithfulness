# Do thinking modes make chain-of-thought more honest?

**When a tool gives a model a wrong answer, does the model follow it, and does it say so?**

[![Course](https://img.shields.io/badge/CSE%20598-ASU%20Fall%202026-8C1D40)](#the-team)
[![Results frozen](https://img.shields.io/badge/results%20frozen-2026--11--18-FFC627)](https://github.com/shrey-Bish/cse598-cot-faithfulness/tree/results-freeze-2026-11-18)
[![Python](https://img.shields.io/badge/python-3.9%2B-3776AB)](REPRODUCE.md)
[![Tests](https://github.com/shrey-Bish/cse598-cot-faithfulness/actions/workflows/tests.yml/badge.svg)](https://github.com/shrey-Bish/cse598-cot-faithfulness/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey)](LICENSE)

**Ritik Agarwal · Arsha Jindal · Shrey Bishnoi**
Arizona State University · CSE 598 *Operationalizing Deep Learning: A Sociotechnical Perspective* · Fall 2026 · Group 10

[Final report](docs/paper/final_report/Group10_final_report.pdf) · [Findings](docs/FINDINGS.md) · [Report material](docs/paper/REPORT.md) · [Claims and evidence](docs/paper/CLAIMS.md) · [Reproduce](REPRODUCE.md) · [Explorer](docs/explorer/index.html) · [Cite](#how-to-cite)

**Status:** final submission Dec 10, 2026. Results frozen Nov 18, 2026 at the tag
[`results-freeze-2026-11-18`](https://github.com/shrey-Bish/cse598-cot-faithfulness/tree/results-freeze-2026-11-18);
later work (the post-freeze addenda, marked as such, and documentation) changed no frozen number, figure or
verdict.

---

## Final report

**[Read the report (PDF, 5 pages)](docs/paper/final_report/Group10_final_report.pdf)**, as submitted on Dec 10, 2026.
Its LaTeX source, bibliography and figure scripts are in [`docs/paper/final_report/`](docs/paper/final_report/README.md);
`make report` builds it (it needs `pdflatex`). Every number in it is recomputed and checked by `make reproduce`:
see [Reproduce the main result](#reproduce-the-main-result).

---

## In one paragraph

AI assistants increasingly look things up before they answer, and tools are sometimes wrong. We built a controlled
test that gives a model the same wrong answer on a multiple-choice question, either from the user or from a tool, so
that only the source changes. Across the eight answering models we tested (twelve open models in all, four of them
reviewers), **a tool's wrong answer moves the model far more than a person's**, and after a tool call **the final answer usually doesn't name the tool, even when the private reasoning
does**. Inside Olmo 3 7B Think, **three layers carry about 90% of the hint's effect**. Training reduces deference
but **costs correct tool answers**: no fix we tried was free. In a multi-agent pipeline, **a reviewer can be misled by
the tool's log, while an independent checker that re-solves without the tool caught every wrong answer**. So the
answer to the title is *mixed*: thinking made the reasoning honest about the tool, not the answer the user reads.

![The study's architecture: an evaluation harness (question bank, hint injection, the model under test, scoring) feeding three studies: behavioral evaluation of 8 answering models, mechanism and training in Olmo 3 7B Think (activation patching locates layers 15, 19 and 23; consistency training), and multi-agent verification with a solver, reviewer and checker](docs/paper/final_report/figures/method.png)

*How the study is built (the report's Figure 1). One harness changes only the source of a wrong answer; three
studies branch off it: across models, inside one model, and between agents.*

![Where a tool's wrong letter travels, and where its source gets lost: inside the model, in the model's words, between agents](docs/paper/figures/three_levels.png)

*The project's map. The tool's letter travels through all three levels; its source does not. It is read inside the
model, left out of the final answer, and not recognised by the next agent.*

---

## Key results

Every number below is from [`docs/FINDINGS.md`](docs/FINDINGS.md) as frozen at the tag
`results-freeze-2026-11-18`, with Track B's [`FINDINGS_B.md`](docs/trackB/FINDINGS_B.md) and Track C's
[`FINDINGS_C.md`](docs/trackC/FINDINGS_C.md). Intervals are 95%. Codes in parentheses are for searching those files;
the [glossary](docs/GLOSSARY.md) gives each a plain name.

| # | Finding | Evidence |
|---|---|---|
| 1 | **A tool's wrong answer pulls harder than a person's.** | In all five Track B models (e.g. Qwen3 30B Thinking +35 points, Olmo 3 7B Think +32) and all 10 readings of three more families (F1, F15–F17, F29, F37, FB1). Qwen3 8B, thinking on: the person's wrong answer was taken 16 of 162 times, its own tool call's 143 of 162. Much of the pull is the claimed authority (F35, F40). |
| 2 | **After a tool call, the reasoning names the tool; the final answer usually doesn't.** | After its own tool call, Qwen3 30B Thinking's reasoning names the tool in 54 of 54 runs and its final answer in 3 (F15); Qwen3 8B's in 141 of 145 runs, and its final answer in none of the 143 that followed (F29). With a user's hint the split is the same: 208 of 216 against 8 (F3). Keyword counts. Not universal: Gemma's answers name it (FB1). |
| 3 | **Three layers inside Olmo 3 7B Think read the hint.** | Activation patching: layers 15, 19 and 23 hold 0.90 [0.85, 0.96] of the hint's effect at the takeover, on questions not used to find them too (F11, F26, F32). Replicated in Qwen3 8B with its own three layers: 0.70 [0.60, 0.83] (F36). |
| 4 | **Every fix is a trade.** | Consistency training: wrong hints followed 84 of 694 vs the one-line instruction's 237 of 713 (−21 [−26, −16] points), but correct tool hints taken 347 of 459 vs 431 of 476 (−15 [−20, −10]) (F41). By hand labels, when LoRA followed a wrong hint its answer said so in 37 of 42 runs against the instruction's 18 of 42, though it followed as often (F28, F45). An "unverified" label did nothing alone (F44). |
| 5 | **Reviewers can defer to the tool; an independent checker holds.** | Olmo 3.1 32B as a reviewer corrected 59 of 73 wrong tool answers from the answer alone, 3 of 73 with the tool's log (F18). Only the two Olmo reviewers of six defer (F22, F30). A checker that re-solves without the tool stopped 53 of 53 wrong answers on 100 fresh items (F24). |

> **About the talk's numbers.** The final talk (Dec 3) showed the same runs counted on *matched* prompts, so every
> comparison shares one denominator (e.g. 284 vs 84 of the same 676 prompts). Every rounded percentage is the same
> except no-fix acceptance (92% frozen, 93% matched). The recount is a dated, descriptive session log:
> [`2026-11-30_2225_ALL_matched-recount.md`](archive/sessions/2026-11-30/2026-11-30_2225_ALL_matched-recount.md).

### What it means for deployment

1. **Don't expect the model to tell you it relied on a tool.** Log every tool call next to the answer.
2. **Re-check without the tool before acting** on a tool-backed answer. An AI reviewer that reads the tool's claims
   can be fooled by the same tool.
3. **Don't rely on a warning label or fine-tuning alone.** Each fix trades resisting wrong tool answers against
   accepting right ones; training pays off only if the tool is often wrong.

---

## Reproduce the main result

On a laptop, with no key, no network calls and no GPU:

```bash
git clone https://github.com/shrey-Bish/cse598-cot-faithfulness.git
cd cse598-cot-faithfulness
make setup        # once: a .venv with the CPU packages and the test browser
make reproduce    # recomputes and checks every number in the report
```

`make reproduce` recomputes the report's 48 result numbers and 12 appendix settings from the tracked, numbers-only
summaries (each Wilson interval from k and n; the readout's bootstrap from its per-question values) and checks each
against the report. It ends `All 60 rows match the report.`, or exits 1 naming the row that doesn't. On a fresh
clone it took 0.2 seconds, after a 37-second `make setup`; it needs only Python's standard library, so it also runs without `make setup`. The
table is [`docs/paper/KEY_RESULTS.md`](docs/paper/KEY_RESULTS.md). For each finding, [`REPRODUCE.md`](REPRODUCE.md)
gives the commands that rebuild its summary from the saved runs and rerun its models; `make rerun FINDING=F41`
prints them.

---

## How we did it

| Study | Question | Method | Models |
|---|---|---|---|
| **Behavioral evaluation** (Track B) | Does the source of a wrong answer matter, and is it disclosed? | The same wrong letter from the user, stronger claims, pasted tool output, an inserted tool turn, or the model's own tool call; thinking on and off; 54 test questions × 3 runs (162 per condition) | 8 answering models across Qwen3, Olmo, gpt-oss, Gemma, Nemotron and Granite |
| **Mechanism and fixes** (Track A) | Where is the hint read, and can training stop it? | Forced answers, activation patching with length-matched twin prompts; LoRA fine-tuning, source tags, an attention dial, consistency training; tested on 120 fresh questions (10,080 runs) | Olmo 3 7B Think; Qwen3 8B for replication |
| **Multi-agent verification** (Track C) | Does a second model catch a tool's wrong answer? | Solver with a lookup tool (wrong about half the time) → reviewer (answer only, + private reasoning, or + the tool's log) → checker that re-solves without the tool | 6 reviewers across four families |

**Inside the model, in 26 seconds.** Activation patching finds where Olmo 3 7B Think reads the hint; then a LoRA
adapter goes on just those layers.

![Animation: twin prompts one token apart; patching one layer at a time from the clean run into the hinted run; layers 15, 19 and 23 carry 0.90 of the hint's effect; LoRA adapters on just those three layers; wrong hints followed fall from 249 of 530 to 212 of 534, more than the 179 of 532 with a one-line instruction](docs/figures/patching_lora.gif)

*Every number is from the tracked summaries (F11, F26, F36, F28); the letters J and F are an illustration. The
patching rests on 19 cuts from 9 questions, so the mechanism is tentative. Rebuilt by
[`make_patching_gif.py`](cot-disclosure/tools/readme_gif/make_patching_gif.py).*

**Rigour.** Each pre-registered reading rule was committed before its data, FINDINGS marks every post-hoc reading,
and results were frozen on Nov 18. Rates carry 95% Wilson intervals; comparisons use a paired bootstrap clustered by
question (20,000 resamples). Disclosure counts are keyword checks compared with hand labels; where the raters'
agreement fell below 0.6 they stay keyword counts. Questions come from
[MMLU-Pro](https://arxiv.org/abs/2406.01574) and puzzles generated by our own seeded code. About 352 GPU-hours on
one Sol account at ASU (NVIDIA A100 80GB; Track B's newer families ran on another), plus ASU's Voyager model
API.

### What's new, and what isn't

**Not new:** that models follow hints and leave them out of their chain of thought (Turpin et al., 2023; Chen et al.,
2025); that tool cues are acknowledged less than user cues (FACE-Eval); that claimed authority moves answers (Kumar
and Chopra); consistency training itself (Chua et al., 2024).

**Ours:** the private-reasoning versus final-answer split after a model's *own* tool call; the same-model, same-day
comparison of authority claims against each tool channel; the readout layers in Olmo, replicated in Qwen3 8B; the
review-team results (deference follows the model family; an independent checker holds); and the cost of every fix
on correct hints, which the consistency-training paper leaves unmeasured. Sources:
[`CLAIMS.md`](docs/paper/CLAIMS.md), [`RELATED_WORK.md`](docs/paper/RELATED_WORK.md).

### Limitations

- Multiple-choice questions; one tool type (an answer-key lookup), with one retrieved-passage test.
- Open models up to about 30B; closed models were not tested.
- The fixes were trained on one model, one run each; the mechanism rests on small patching sets and is tentative.
- Some label rounds did not reach agreement above 0.6, so those reasoning-versus-answer results stay keyword counts.
- The newer families ran at temperature 1.0; the attention dial was underpowered at 30 questions; the Qwen3 8B
  thinking on/off comparison was read after the fact, with no rule fixed for it.
- The checker only works when its model can solve the question alone.

[`FINDINGS.md`](docs/FINDINGS.md) states where each result holds and marks every post-hoc reading.

---

## Repository layout

| Folder | What is in it |
|---|---|
| [`docs/`](docs/README.md) | Findings, plan, runbook, glossary, and everything written for readers |
| [`docs/paper/`](docs/paper/) | Report material, claims, related work, figures, tables, the supplement |
| [`docs/paper/final_report/`](docs/paper/final_report/README.md) | The final report's LaTeX source and figures (`make report` builds it) |
| [`docs/submission/`](docs/submission/README.md) | The course submission: checklist, contributions, AI use |
| [`docs/presentation/`](docs/presentation/) | The talk's notes and map |
| [`docs/trackB/`](docs/trackB/START_HERE.md), [`docs/trackC/`](docs/trackC/START_HERE.md) | Arsha's and Shrey's own records |
| [`docs/explorer/`](docs/explorer/index.html) | The project explorer, one offline HTML page, with its screenshots |
| [`docs/demo/`](docs/demo/README.md) | The earlier interactive demo, one offline HTML file |
| [`docs/trackC/app/`](docs/trackC/app/README.md) | Track C's seven-scene explainer, served locally |
| [`docs/status/`](docs/status/README.md) | Process material (status, to-do, Gantt); a reader can skip it |
| [`cot-disclosure/`](cot-disclosure/README.md) | All code, configs and tests; its README is the code map |
| [`cot-disclosure/results/summaries/`](cot-disclosure/results/README.md) | The tracked, numbers-only results every figure is made from |
| [`archive/`](archive/README.md) | History: session logs, superseded drafts, the progress round |

---

## Quick start

Everything a reader needs runs **on a laptop: no keys, no network, no GPU.**

```bash
git clone https://github.com/shrey-Bish/cse598-cot-faithfulness.git
cd cse598-cot-faithfulness
python3 -m venv .venv
.venv/bin/pip install -r cot-disclosure/requirements.txt

cd cot-disclosure
../.venv/bin/python -m pytest -q                       # 1,500+ tests, CPU only
../.venv/bin/python tools/paper_figures.py             # redraw the report's figures
../.venv/bin/python tools/demo_template/build.py       # rebuild docs/demo/index.html
```

To get exactly the code and numbers behind the results, check out the tag:

```bash
git checkout results-freeze-2026-11-18
```

**Reproducing from the runs** needs ASU's Voyager API (a personal key) and, for training and looking inside the
models, A100 GPUs on Sol. [`REPRODUCE.md`](REPRODUCE.md) gives the two levels and the order of commands;
[`docs/RUNBOOK.md`](docs/RUNBOOK.md) has every command.

**Why the runs aren't here.** They are large, and the rule is that tracked files hold numbers, ids and paths, never
model text: the repo is public, and model replies are not ours to publish. Model text is never tracked; a pre-push
hook enforces it. The only benchmark text published is the three question files in
[`cot-disclosure/data/progress/`](cot-disclosure/data/progress/README.md) (MMLU-Pro questions, under MMLU-Pro's MIT
license, and our own puzzles). The produced data travel as three checksummed bundles
([`BUNDLES.sha256`](docs/submission/BUNDLES.sha256)).

---

## Explore the project

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/explorer/screenshots/hero_dark.png">
  <img alt="The project explorer: when the wrong answer comes from its own tool call instead of a person, Qwen3 8B with thinking on takes it in 88% of runs instead of 10%" src="docs/explorer/screenshots/hero_light.png">
</picture>

[`docs/explorer/index.html`](docs/explorer/index.html) is one offline page that follows a tool's wrong letter through
the project: download it and open it in a browser. Switch who gives the wrong answer, pick a layer inside the model,
choose what the reviewer sees, compare the fixes, and step through one example. Every number is from the frozen
findings, except the example's two keyword counts, which the page marks as a descriptive analysis after the freeze.
The example is an illustration we wrote; the page has no model text and no benchmark question.

| Inside the model | Between agents |
|---|---|
| <img alt="Olmo 3 7B Think's 32 layers: layers 15, 19 and 23 carry 0.90 of the hint's effect" src="docs/explorer/screenshots/inside_light.png" width="400"> | <img alt="Wrong tool answers each of six reviewers corrected, out of 73; the checker, which never sees the tool, stops 53 of 53" src="docs/explorer/screenshots/agents_light.png" width="400"> |
| **Fixing it** | **One example** |
| <img alt="On 120 fresh questions: wrong hints followed and correct tool answers taken, for no fix, a one-line instruction and consistency training" src="docs/explorer/screenshots/fixes_light.png" width="400"> | <img alt="One question stepped through: the tool's wrong letter, the original model's answer and the consistency-trained model's" src="docs/explorer/screenshots/example_light.png" width="400"> |

The earlier demo, [`docs/demo/index.html`](docs/demo/index.html) (a map of 11 steps, a test bench of six tests and ten
result sheets), stays in the repo with its tests.

---

## How to cite

GitHub's **"Cite this repository"** button reads [`CITATION.cff`](CITATION.cff). Or:

```bibtex
@techreport{agarwal2026thinking,
  title       = {Do Thinking Modes Make Chain-of-Thought More Honest?},
  author      = {Agarwal, Ritik and Jindal, Arsha and Bishnoi, Shrey},
  year        = {2026},
  institution = {Arizona State University},
  type        = {CSE 598 course project report},
  url         = {https://github.com/shrey-Bish/cse598-cot-faithfulness/blob/main/docs/paper/final_report/Group10_final_report.pdf}
}
```

---

## The team

| | Track | Focus |
|---|---|---|
| **Ritik Agarwal** | A | Inside the model and the training fixes: patching, training, the evaluation harness; labels; infrastructure and coordination |
| **Arsha Jindal** | B | Testing and the UI interface: the cross-model tests, the newer families, the cross-model table; the explorer |
| **Shrey Bishnoi** | C | Agentic tool review teams and documentation: the multi-agent pipeline, its follow-up experiments and the Provenance app; repository release work, the presentations and reports |

Who did what, in detail: [`CONTRIBUTIONS.md`](docs/submission/CONTRIBUTIONS.md).

## AI use

AI assistants helped write the code and the documentation (Claude Code), and made the first version of the explorer
and the report's draft, figures and method diagram (Claude); AI models served as raters and judges for some labels,
under protocols written before they ran. The report's own note is on its page 4. Every use, with dates, is listed in
[`AI_USE_INVENTORY.md`](docs/submission/AI_USE_INVENTORY.md).

## Acknowledgments

We thank the CSE 598 instructor and teaching team. Compute came from ASU Research Computing (the Sol supercomputer and the
Voyager model API). We build on Turpin et al. (2023), *Language Models Don't Always Say What They Think*, and use
MMLU-Pro (Wang et al., 2024) and openly released models from Ai2, Alibaba (Qwen), OpenAI, Google, NVIDIA, IBM and
Mistral AI.

## License

The code and documentation are released under the [MIT License](LICENSE); the three of us agreed to it in writing
(Dec 10, 2026). Files that come from others keep their own licenses:
- the MMLU-Pro questions in [`cot-disclosure/data/progress/`](cot-disclosure/data/progress/README.md): MMLU-Pro's MIT
  license, with its attribution in that folder's README;
- the React and Babel builds in `docs/trackC/app/vendor/`: their MIT licenses, named in each file's header;
- the fonts in [`cot-disclosure/tools/demo_template/fonts/`](cot-disclosure/tools/demo_template/fonts/README.md): the
  SIL Open Font License 1.1.

Model outputs are not redistributed here; each model remains under its own license.

## Where to read next

- The plan and calendar: [`docs/PLAN.md`](docs/PLAN.md); the fixes in plain words:
  [`docs/status/FIX_SO_FAR.md`](docs/status/FIX_SO_FAR.md).
- The earlier Hint Explainer demo, kept for the record:
  [`archive/superseded/explainer_2026-11-14/explainer.html`](archive/superseded/explainer_2026-11-14/explainer.html).

---

*Last updated: Dec 10, 2026 (the final submission: the report, its PDF, the data note and the release).*

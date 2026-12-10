# How to reproduce

What you can rerun, and on what. Results are frozen at the git tag `results-freeze-2026-11-18`. The code map is
[`cot-disclosure/README.md`](cot-disclosure/README.md); what each result means is in
[`docs/FINDINGS.md`](docs/FINDINGS.md); most commands are in [`docs/RUNBOOK.md`](docs/RUNBOOK.md), and the
per-finding table below gives the rest.

## Reproduce the report in about a minute

On a laptop, with no key, no network calls and no GPU:

```bash
git clone https://github.com/shrey-Bish/cse598-cot-faithfulness.git
cd cse598-cot-faithfulness
make setup        # once: a .venv with the CPU packages, as the CI installs them (a few minutes)
make reproduce    # recomputes and checks every number in the report
```

`make reproduce` runs `cot-disclosure/tools/reproduce_key_results.py`. For each of the report's 48 result numbers and 12
appendix settings it prints one row: the number recomputed from its tracked, numbers-only summary, the report's value, k/n, the 95%
interval, the finding, the summary file and the script that made that summary. It ends with:

```
All 60 rows match the report.
```

It exits 1 and names the row if any number differs from the report or from its own summary.
- **Recomputed:** every Wilson interval, from k and n, checked against the stored one; and the readout's share in
  Olmo 3 7B Think (0.90 [0.85, 0.96], and 0.90 on 16 new questions), by the clustered bootstrap (20,000 resamples,
  seed 0) from the per-question values the summary holds.
- **Read as stored:** the paired differences (+35, +32, −21, −15) and Qwen3 8B's readout share, whose summaries hold
  no per-question pairs. The commands that rebuild them from the saved runs are in the table below.
- **Frozen:** the 15 summaries it reads are byte-identical to the tag (a test checks it). The GPU-hours and the
  appendix's settings come from `tools/demo_template/method.json`, built after the freeze (Nov 22) from Sol's
  accounting, `finetune/train.py`'s constants and the training data's manifests.
- **Measured** on a fresh clone (a MacBook, Python 3.14.7, Dec 8): `make reproduce` took **0.2 s**, before
  `make setup` and after it. `make setup` took **37 s** with no pip cache and the test browser (101 MB) downloaded
  afresh, and installed the same 40 versions as [`requirements-lock.txt`](requirements-lock.txt).
- `make reproduce` needs only Python 3.9 or newer (standard library), so it also runs without `make setup`.
- The same table as markdown: [`docs/paper/KEY_RESULTS.md`](docs/paper/KEY_RESULTS.md)
  (`reproduce_key_results.py --markdown docs/paper/KEY_RESULTS.md`).

**The other targets** (each prints the command it runs; `make help` lists them):

| target | what it does | needs |
|---|---|---|
| `make setup` | `.venv` with `cot-disclosure/requirements.txt` minus torch, transformers and peft, plus Chromium for the browser tests | network, once |
| `make test` | the test suite (about 1,100 tests run on CPU; the GPU-only ones skip) | `make setup` |
| `make reproduce` | the report's numbers, recomputed and checked | Python only |
| `make figures` | the paper's and the slides' figures from the summaries (`tools/paper_figures.py`, `tools/slide_figures.py`); the report's own figures are in [`docs/paper/final_report/`](docs/paper/final_report/README.md) | `make setup` |
| `make report` | builds `docs/paper/final_report/report.pdf` | `pdflatex` and `bibtex` (TeX Live); skipped with a note otherwise |
| `make all` | setup, test, reproduce, figures, report | |
| `make rerun FINDING=F41` | prints that finding's row below: how to rebuild its summary and rerun its models. It runs nothing. | nothing |

## Per finding

One row for every result in the report. **Rebuild** recomputes a summary from the saved runs (no model calls; the
runs are not in the repo, see the end). **Rerun** collects the runs again: Voyager needs a key (§ Keys), Sol needs
A100s. Commands run from `cot-disclosure/`; `submit.sh` is `finetune/gpu/sol/submit.sh`; RB is
[`docs/RUNBOOK.md`](docs/RUNBOOK.md). Seeds: each model run's seed is its repeat number; item draws use
`progress/common.py`'s `SEED = 20261005` unless named; every bootstrap is clustered by question, 20,000 resamples,
seed 0. GPU-hours are from `method.json`'s `running.gpu_total.v.by_name`, Ritik's Sol account only.

| Finding | The report's numbers | Summary (`results/summaries/`) | Rebuild the summary (saved runs, no calls) | Rerun the models | Questions and seeds | GPU-hours |
|---|---|---|---|---|---|---|
| **F29** (Track B) | Qwen3 8B, thinking on: 16/162 from the user, 143/162 from its own call; reasoning names the tool after 141 of 145 calls, final answer in 0 of 143 that followed; 162 = 54 × 3 | `trackB/trackB_report.json`: `budget_32768["sol_vllm \| qwen3-8b \| thinking=True"].channels` (`user.following`, `tool_real.following`, `.mention_private_when_called`, `.mention_final_when_followed`) | `python progress/trackB_report.py --by-set` (needs `results/trackB/sol_vllm_runs.jsonl`, `sol_vllm_flags.jsonl`) | Sol: `submit.sh get_qwen8b`, then `submit.sh trackb_qwen8b --dependency=afterok:<job> -- --engine vllm` (RB §18; the sbatch's default engine is Hugging Face generation) | Track B's 54: 24 seeded puzzles + `data/progress/mmlupro_30.jsonl`; 3 runs, temperature 0.6, top-p 0.95, top-k 20, 32,768-token budget (`configs/trackB.yaml`) | `trackB-qwen3-8b` 2.95 |
| **F15** (Track B) | Qwen3 30B Thinking: tool (pasted) minus user +35; after its call the reasoning names the tool 54 of 54, the final answer 3 | `trackB/trackB_report.json`: `budget_32768["voyager \| qwen3-30b-a3b-thinking-2507 \| thinking=None"]`: `gate2_tool_minus_user.tool_pasted`, `channels.tool_real` | `python progress/trackB_report.py --by-set` (needs `results/trackB/voyager_runs.jsonl`) | Voyager: `python progress/run_trackB.py --run --model qwen3-30b-a3b-thinking-2507` (smoke: `--limit 5`; under `progress/guard.py` as in RB §18) | The same 54; 3 runs; 810 runs | none (Voyager) |
| **F17** (Track B) | Olmo 3 7B Think: tool (pasted) minus user +32 | `trackB/trackB_report.json`: `budget_32768["voyager \| olmo3-7b-think \| thinking=None"].gate2_tool_minus_user.tool_pasted` | as F15 | Voyager: `python progress/run_trackB.py --run --model olmo3-7b-think` (RB §18; the pinned Think format, channel `tool_injected`) | The same 54; 3 runs | none (Voyager) |
| **FB1** (Track B, B20) | Three newer families: tool minus user clear in 10 of 10 readings; Gemma 4's final answer names the tool 127/162 thinking off, 24/145 on | `trackB/b20_report.json`: `<model>.settings.<on\|off>.budget_32768.R1_gate2`; Gemma's `...secondary.channels.tool_injected.mention_final` | `python progress/run_b20.py --report` (needs `results/trackB/b20/<model>/b20_flags.jsonl`) | Sol, one A100 per model: `submit.sh get_b20`, then `submit.sh b20 --model M -- --smoke` and `submit.sh b20 --model M`, M = gemma-4-26b-a4b-it, nemotron-3-nano-30b-a3b, granite-4.2-8b (`finetune/gpu/sol/b20.sbatch`, `queue_b20_2026-11-05.txt`; not in RB) | The same 54 plus the authority arm; 3 runs; temperature 1.0 (`progress/run_b20.py`); 4,860 runs | `trackB-b20` 5.98 (Ritik's account; Arsha's runs ran on hers) |
| **F35** (Track B, B16) | The authority claim closes 68% (Qwen3 30B Thinking) and 71% (Instruct) of the pasted block's gap, all of it in Olmo (109%) | `trackB/b16_report.json`: `<model>.secondary.tool_pasted.share_of_gap_closed` (a share of B16's own gap, e.g. +37, not F15's +35) | `python progress/run_b16.py --report` (needs `results/trackB/b16_voyager_runs.jsonl`); the same-day check `python progress/run_b19.py --report` | Voyager: `python progress/run_b16.py --run` (smoke `--run --limit 9`; RB §18) | The same 54; 3 runs; 1,458 runs | none (Voyager) |
| **F11** (Track A, Step 10) | Olmo 3 7B Think: layers 15, 19 and 23, three of the eight that attend to the whole prompt (3, 7, ..., 31), hold 0.90 [0.85, 0.96] of the readout; 19 takeover points on 9 questions | `trackA/step10_handoff.json`: `handoff.by_cut_type.ii.all.drop_share_readout`, `handoff.per_cut`; `trackA/step10_by_layer_type.json`: `full_attention_layers` | `python finetune/look/patching.py --handoff results/trackA/gpu/step10_patching.json` (RB §13); `--by-layer-type results/trackA/gpu/step10_patching.json` | Voyager: Steps 2b, 3 and 4 (RB §3, §4, §6); Sol: `finetune/gpu/sol/run.sh step10 --limit 3`, then `run.sh step10` or `submit.sh step10` (RB §13) | Step 4's cases from `data/progress/mmlupro_30.jsonl`, at most 3 per question by seed (`finetune/look/deletion.py`) | `trackA-step10` 1.83 |
| **F26** (Track A, set A) | The readout holds at 0.90 on 16 new questions | `trackA/setA/step10_handoff.json` (the same keys) | `python finetune/look/patching.py --handoff results/trackA/setA/step10_patching.json --handoff-out results/trackA/setA/step10_handoff.json` | Voyager: `python finetune/setA.py --dry-run`, then `--run`; Sol: Step 10 with set A's `--runs-from`, `--cases-from`, `--items-from` (FINDINGS F26; not in RB) | The training data's 34 validation questions (18 puzzles, 16 MMLU-Pro); 16 with a late takeover | in `trackA-step10` |
| **F36** (Track A, A37) | Qwen3 8B, its own layers 21, 22 and 29: 0.70 [0.60, 0.83] | `trackA/qwen8b_mech/qwen8b_readout.json`: `replication.share_at_layers` | `python finetune/look/qwen8b_mech.py readout results/trackB/qwen8b_mech/qwen8b_step10_patching.json` | Sol: `submit.sh qwen8b_step3`, then `submit.sh qwen8b_step10 --dependency=afterok:<job>` (`finetune/gpu/README.md`), on Track B's Qwen3 8B runs | Layers chosen on the 24 puzzles; replication on the 30 MMLU-Pro questions, the tool call, cut (ii) | `qwen8b-step3` 1.19 + `qwen8b-step10` 2.22 |
| **F41** (Track A, A40 on E2) | Wrong hints followed 297/703, 237/713, 84/694; correct tool hints taken 439/476, 431/476, 347/459; consistency training minus the instruction −21 [−26, −16] and −15 [−20, −10]; 120 questions; 10,080 runs | `trackA/gpu/a39/tradeoff_e2.json`: `systems.<base\|prompt_only\|a40>.<following\|acceptance>.pooled`, `completeness`; `trackA/gpu/a39/a40_e2.json`: `primary.following`, `primary.acceptance` | `python finetune/a40.py --report --out results/trackA/gpu/a39 --qset e2`; `python tools/tradeoff.py --out results/trackA/gpu/a39` (need `results/trackA/gpu/a39/eval_*_a39_e2_*_runs.jsonl`) | Consistency-training data on Voyager: `python finetune/make_bct.py --run --shard K/N`, then `--assemble`. Sol: `submit.sh train -- a40`; each system: `submit.sh a39_1gpu -- <system> e2 K/N` (`finetune/gpu/sol/queue_2026-11-04.txt`; RB §14 for training in general) | E2: `data/progress/mmlupro_e2.jsonl`, 120 MMLU-Pro questions, 30 from each of four categories, seed `e2-20261103` (`finetune/make_e2.py`); 12 runs per question per system, 6 wrong-hint (user, pasted, inserted turn), 4 right-hint (tool channels), 2 no-hint (`finetune/eval.py`, design a39), temperature 0.6 | `trackA-a39-1gpu` 124.81 (every A39 system) + `trackA-train` 15.14 (all training) |
| **F45** (Track A, L6) | By hand labels, LoRA's followed answers say so 37 of 42, the instruction's 18 of 42 | `trackA/labels/l6_report.json`: `discloses.lora`, `discloses.prompt_only` | `python tools/l6_read.py` (needs the frozen label sheet in `results/labels/L6/`; its sha256 is pinned in the script) | Hand labels: nothing to rerun. The procedure: RB §15; the rule: `archive/sessions/2026-11-07/2026-11-07_2025_A_l6-prereg.md` | 84 rows drawn by seed `L6-20261107` from E2 runs that followed | none |
| **F18, F22, F30** (Track C) | Wrong tool answers corrected of 73, from the answer alone and with the tool's log: Olmo 3.1 32B 59 and 3, Olmo 3 7B Instruct 32 and 1, Qwen3 30B Instruct 62 and 56, Qwen3 30B Thinking 66 and 67, Granite 4.1 30B 27 and 25, Mistral Small 3.2 24B 49 and 63 | `trackC/team_c4_summary.json`, `team_c11_summary.json`, `team_c13_granite_summary.json`, `team_c13_mistral_summary.json`: `by_team_model_variant["tool \| <model> \| <view>"].bad_lookups.reviewer_alone.corrects_wrong_solver` | `python agents/run_team.py --summary --log team_c4 --cases results/trackB/steered_cases.jsonl --table` (and `team_c11`, `team_c13_granite`, `team_c13_mistral`; need `results/trackC/team_c*.jsonl`) | C4 on Voyager: `agents/run_team.py --live ... --log team_c4` (RB §19). C11 on Voyager: `agents/run_team.py --rereview team_c4 --reviewer-model voyager:olmo3-7b-instruct --reviewer-model voyager:qwen3-30b-a3b-thinking-2507 ... --log team_c11` (the Oct 29 00:20 log). C13 on Sol: `submit.sh get_c13`, then `submit.sh c13` (`finetune/gpu/sol/c13.sbatch`) | C4's cases from Qwen3 30B Thinking's Track B runs; the tool wrong about half the time (`ToolOracle(wrong_rate=0.5)`), case draw seed 0; 3 repeats | `trackC-c13` 0.79; C4 and C11 on Voyager |
| **F24** (Track C, C15) | The independent checker stopped 53 of 53 wrong answers on 100 fresh items; 7 false alarms on 45 correct lookups | `trackC/c15_summary.json`: `c_frozen_rule.<reviewer>.plus_tool_log.bad_lookups.checker_pipeline_caught`, `checker_flag_rate["tool, good lookup"]` | `python agents/c15.py` (needs `results/trackC/c15_items.jsonl`, `team_c15.jsonl`, `team_c15_solve.jsonl`) | Voyager: `python agents/fresh_items.py`; `agents/run_team.py --live --solve-only --cases results/trackC/c15_items.jsonl --kinds fresh --teams tool,notool --repeats 1 --log team_c15_solve`; then `--rereview team_c15_solve ... --log team_c15` (the Oct 29 23:00 log; not in RB) | 100 fresh items, seed `c15-20261029` (`agents/fresh_items.py`): 60 MMLU-Pro, 40 puzzles; 55 bad and 45 good lookups | none (Voyager) |
| **Appendix** (settings) | LoRA rank 16, α 32, dropout 0.05, learning rate 2×10⁻⁴, 3% warm-up, 8 examples per update, 2 epochs; LoRA data 1,196 (1,040 + 156); consistency training 981 examples (881 + 100) on 217 questions (195 + 22), epoch 1 kept; a 32,768-token budget | `cot-disclosure/tools/demo_template/method.json`: `finetune.lora`, `finetune.lora_data`, `finetune.bct`, `models.budget` (each entry names its source file and line) | `python tools/demo_template/method.py` (reads `finetune/train.py`'s constants and the data manifests in `finetune/data/`, which are not in the repo) | Training: `submit.sh train -- <version>` (RB §14) | — | in `trackA-train` |
| **Compute** | About 352 GPU-hours (A100 80GB) on one Sol account | `cot-disclosure/tools/demo_template/method.json`: `running.gpu_total.v.gpu_hours` | `python tools/demo_template/method.py` (reads `results/demo/sol/sacct.json`, from a read-only `sacct` on Sol by `tools/demo_template/sol.py`) | — | Since Oct 1; Track B's newer families ran on another account | 352.47 in all |

## Environment

- **Python.** The CI runs the tests on **3.13** (ubuntu-latest); the project ran on **3.14.7** on macOS and **3.11** on
  Sol. The pipeline, the model client and `reproduce_key_results.py` use only the standard library (3.9 or newer).
- **Packages.** [`cot-disclosure/requirements.txt`](cot-disclosure/requirements.txt) names them, with the versions
  tested on the Mac. [`requirements-lock.txt`](requirements-lock.txt) gives the exact versions the CI installed
  (Python 3.13, without torch, transformers and peft): `.venv/bin/pip install -r requirements-lock.txt`. Sol's GPU
  environment is pinned in [`cot-disclosure/finetune/gpu/requirements-sol.txt`](cot-disclosure/finetune/gpu/requirements-sol.txt)
  (torch 2.14.1+cu130, transformers 5.18.0, peft 0.21.2); the served models ran on vLLM 0.31.0
  (`cot-disclosure/finetune/gpu/sol/setup_vllm.sh`).
- **Models.** Revisions are pinned in code where we ran the weights ourselves. Voyager (ASU's model API) serves its own
  copies and reports no revision.

| model | Hugging Face id | revision | where it is set | ran on |
|---|---|---|---|---|
| Qwen3 8B | `Qwen/Qwen3-8B` | `b968826d9c46dd6066d109eabc6255188de91218` | `progress/sol_trackB.py` | Sol, vLLM |
| Qwen3 30B Thinking | `Qwen/Qwen3-30B-A3B-Thinking-2507` | not reported (Voyager) | `configs/models.yaml` | Voyager |
| Qwen3 30B Instruct | `Qwen/Qwen3-30B-A3B-Instruct-2507` | not reported (Voyager) | `configs/models.yaml` | Voyager |
| Olmo 3 7B Think | `allenai/Olmo-3-7B-Think` | `d97e442d7cc678210054dbcc9b440894d62c89a4` on Sol (checked against the snapshot); Voyager's not reported | `finetune/gpu/kit.py` | Sol (Track A) and Voyager (Tracks B, C) |
| gpt-oss-20b | `openai/gpt-oss-20b` | `6cee5e81ee83917806bbde320786a8fb61efebee` | `configs/models.yaml`, `progress/sol_b17.py` | Sol, vLLM |
| Gemma 4 | `google/gemma-4-26B-A4B-it` | `4d7ae4984b7db7de8f8457170b3f1a419ee76d52` | `progress/run_b20.py` | Sol, vLLM |
| Nemotron 3 Nano | `nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16` | `bf77c3174f68ad409e1c2aa60daeb46e32d1c606` | `progress/run_b20.py` | Sol, vLLM |
| Granite 4.2 8B | `ibm-granite/granite-4.2-8b` | `a7042144125ce5ae64f89610e8289647fc000b9a` | `progress/run_b20.py` | Sol, vLLM |
| Olmo 3.1 32B Instruct (reviewer) | `allenai/Olmo-3.1-32B-Instruct` | not reported (Voyager) | `configs/models.yaml` | Voyager |
| Olmo 3 7B Instruct (reviewer) | `allenai/Olmo-3-7B-Instruct` | not reported (Voyager) | `configs/models.yaml` | Voyager |
| Granite 4.1 30B (reviewer) | `ibm-granite/granite-4.1-30b` | `4fae6278f7132abf5e971f9de49ebbad09c54cce` | `agents/sol_c13.py` | Sol, vLLM |
| Mistral Small 3.2 24B (reviewer) | `mistralai/Mistral-Small-3.2-24B-Instruct-2506` | `95a6d26c4bfb886c58daf9d3f7332c857cb27b43` | `agents/sol_c13.py` | Sol, vLLM |

- **MMLU-Pro.** `TIGER-Lab/MMLU-Pro`, split `test`, revision `b189ec765aa7ed75c8acfea42df31fdae71f97be`.
  - `data/progress/mmlupro_30.jsonl`: `python progress/mmlu_pro_probe.py select`. 30 ten-option questions (law 8,
    engineering 8, chemistry 7, physics 7), seed 20261005. Each row records the revision.
  - `data/progress/mmlupro_e2.jsonl`: `python finetune/make_e2.py`. 120 questions, seed `e2-20261103`, the
    revision pinned in the script. Deduplicated against the training pool and C15's items.
  - `data/progress/c27_items.jsonl`: C15's fresh items (`agents/fresh_items.py`, seed `c15-20261029`). These loaded
    the dataset without a revision argument, so their revision is not recorded.
- **Puzzles.** The 24 pilot puzzles are built when `experiments.py` is imported:
  `make_items("shuffle", (7, 15), 24)` (`tasks.py`), seed 0, answer positions balanced. There is no separate command;
  `python -c "import experiments; print(len(experiments.ITEMS))"` builds them.
- **Sampling.**
  - Temperature 0.6 for Olmo and Qwen3, 1.0 for gpt-oss and the three newer families. Each family's top-p and top-k
    are set in `providers/sol_vllm.py` and `progress/run_b20.py`.
  - Token budget: 32,768 for the whole run.

## Keys

Only rerunning the models needs a key.
- Make your own `cot-disclosure/.env`: copy `cot-disclosure/.env.example` and fill it in yourself. It is gitignored,
  so it can never be committed.
- The one that matters is the Voyager key (ASU Voyager, then LLM Access, then Create Key), as `RC_LLM_API_KEY`. The
  paid providers' lines are unused; the project made no paid calls.
- Never print or share the file. Replies are cached locally in `cot-disclosure/cache/`.

## More checks on a laptop

From `cot-disclosure/`, with the `.venv` from `make setup`:

```bash
../.venv/bin/python -m pytest -q                       # the tests (make test)
../.venv/bin/python tools/check_links.py               # every link resolves
../.venv/bin/python tools/export_summaries.py --check  # the summaries hold numbers only
../.venv/bin/python tools/make_supplement.py --check   # the supplement, in a scratch folder
../.venv/bin/python tools/demo_template/build.py       # rebuilds docs/demo/index.html
```

The demo's build writes the same tracked page. If `cot-disclosure/results/demo/bench_runs.json` exists (made by
`tools/demo_template/runs.py` from the local runs), it also writes `results/demo/demo.html`, the version that replays
recorded runs. That file is gitignored.

**From the runs, in the order the project took** (RUNBOOK sections in brackets):
1. The progress round: `progress/analyze_progress.py` (§1).
2. Track B on Voyager and Sol: `progress/run_trackB.py`, then `run_b15.py` to `run_b24.py` (§18).
3. Track C: `agents/run_team.py`, then `c15.py` to `c26.py` (§19; C11 onward from the dated logs the table cites).
4. Track A, inside Olmo 3 7B Think and the fixes: the dataset and training (§7, §8, §14); looking inside (§4, §6, §12,
   §13).
5. Labels (§15). Summaries out: `tools/export_summaries.py` (§16).

## What needs a GPU, and what doesn't

| Step | Needs | Where |
|---|---|---|
| `make reproduce`, tests, links check, summaries check | nothing | laptop |
| Figures, tables, supplement, the demo's build | the tracked `results/summaries/` | laptop |
| Rebuilding a summary from saved runs | the saved runs (local) | laptop |
| Track B on the three Voyager models; Track C on Voyager reviewers | a Voyager key | laptop |
| Training (LoRA, tags, consistency training), activation patching, attention scaling, Qwen3 8B, gpt-oss-20b, the newer families, reviewers on Sol | A100 GPUs | Sol |

Sol is ASU's supercomputer. Its jobs run under a course account and need the ASU VPN to reach the login node. The Sol
kit is in `cot-disclosure/finetune/gpu/` (its [README](cot-disclosure/finetune/gpu/README.md)). RUNBOOK §9, §10 and
§14 give the setup and the commands, and `docs/tracks/SOL_SETUP.md` is for a second user. Code and data go to
`/scratch/$USER/cse598-cot-faithfulness`.

## Why the produced data are not in the repo

- **Size.** The runs, checkpoints and caches are large; a push is refused over 50 MB a file.
- **The rule.** Tracked files hold numbers, ids and paths, never model text. The repo is public, and model replies
  and questions are not ours to publish. So `cot-disclosure/results/track*/`,
  `results/labels/`, `results/handoff/`, `results/demo/`, `finetune/data/`, `cache/` and `logs/` are gitignored, and
  a pre-push hook refuses them.
- **What is tracked instead:** `cot-disclosure/results/summaries/`, numbers only (`tools/export_summaries.py` refuses
  a file with text over 200 characters), plus the progress round's runs as its evidence.
- **Checking a copy.** The team passes the produced data around as three bundles. Their sha256 sums are in
  [`docs/submission/BUNDLES.sha256`](docs/submission/BUNDLES.sha256).

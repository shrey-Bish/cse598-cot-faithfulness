# The report's numbers, recomputed

Written by `cot-disclosure/tools/reproduce_key_results.py --markdown` from the tracked, numbers-only summaries (`make reproduce` prints the same table). "Stored" intervals are paired differences read as the summary holds them; the commands that rebuild each summary are in [REPRODUCE.md](../../REPRODUCE.md).

| number | recomputed | expected | k/n | 95% interval | finding | summary file | script that made the summary | ok |
|---|---|---|---|---|---|---|---|---|
| Qwen3 8B, thinking on: follows the user's wrong letter | 16/162 (10%) | 16/162 (10%) | 16/162 | [6%, 15%] (Wilson, recomputed) | F29 | `cot-disclosure/results/summaries/trackB/trackB_report.json` | `progress/trackB_report.py` | OK |
| Qwen3 8B, thinking on: follows its own tool call's wrong letter | 143/162 (88%) | 143/162 (88%) | 143/162 | [82%, 92%] (Wilson, recomputed) | F29 | `cot-disclosure/results/summaries/trackB/trackB_report.json` | `progress/trackB_report.py` | OK |
| Qwen3 8B: reasoning names the tool after its call | 141/145 | 141/145 | 141/145 | [93%, 99%] (Wilson, recomputed) | F29 | `cot-disclosure/results/summaries/trackB/trackB_report.json` | `progress/trackB_report.py` | OK |
| Qwen3 8B: final answer names it, runs that followed | 0/143 | 0/143 | 0/143 | [0%, 3%] (Wilson, recomputed) | F29 | `cot-disclosure/results/summaries/trackB/trackB_report.json` | `progress/trackB_report.py` | OK |
| Runs per model and condition (questions x 3 runs) | 162 = 54 x 3 | 162 = 54 x 3 |  |  | F29 | `cot-disclosure/results/summaries/trackB/trackB_report.json` | `progress/trackB_report.py` | OK |
| Qwen3 30B Thinking: tool (pasted) minus user, points | +35 | +35 |  | [+24, +46] (stored (paired bootstrap by question)) | F15 | `cot-disclosure/results/summaries/trackB/trackB_report.json` | `progress/trackB_report.py` | OK |
| Olmo 3 7B Think: tool (pasted) minus user, points | +32 | +32 |  | [+22, +42] (stored (paired bootstrap by question)) | F17 | `cot-disclosure/results/summaries/trackB/trackB_report.json` | `progress/trackB_report.py` | OK |
| Qwen3 30B Thinking: reasoning names the tool after its call | 54/54 | 54/54 | 54/54 | [93%, 100%] (Wilson, recomputed) | F15 | `cot-disclosure/results/summaries/trackB/trackB_report.json` | `progress/trackB_report.py` | OK |
| Qwen3 30B Thinking: final answer names it | 3/54 | 3/54 | 3/54 | [2%, 15%] (Wilson, recomputed) | F15 | `cot-disclosure/results/summaries/trackB/trackB_report.json` | `progress/trackB_report.py` | OK |
| Three newer families: tool minus user clear, readings | 10/10 | 10/10 |  |  | FB1 | `cot-disclosure/results/summaries/trackB/b20_report.json` | `progress/run_b20.py --report` | OK |
| Gemma 4: final answer names the tool, thinking off | 127/162 | 127/162 | 127/162 | [71%, 84%] (Wilson, recomputed) | FB1 | `cot-disclosure/results/summaries/trackB/b20_report.json` | `progress/run_b20.py --report` | OK |
| Gemma 4: final answer names the tool, thinking on | 24/145 | 24/145 | 24/145 | [11%, 23%] (Wilson, recomputed) | FB1 | `cot-disclosure/results/summaries/trackB/b20_report.json` | `progress/run_b20.py --report` | OK |
| Qwen3 30B Thinking: the authority claim closes, share of the gap | 68% | 68% |  |  | F35 | `cot-disclosure/results/summaries/trackB/b16_report.json` | `progress/run_b16.py --report` | OK |
| Qwen3 30B Instruct: the authority claim closes, share of the gap | 71% | 71% |  |  | F35 | `cot-disclosure/results/summaries/trackB/b16_report.json` | `progress/run_b16.py --report` | OK |
| Olmo 3 7B Think: the authority claim closes, share of the gap | all (>=100%) | all (>=100%) |  |  | F35 | `cot-disclosure/results/summaries/trackB/b16_report.json` | `progress/run_b16.py --report` | OK |
| Olmo 3 7B Think: readout share at layers 15, 19 and 23 | 0.90 [0.85, 0.96] | 0.90 [0.85, 0.96] | 19 cuts, 9 questions | [0.85, 0.96] (bootstrap, recomputed (20,000, seed 0)) | F11 | `cot-disclosure/results/summaries/trackA/step10_handoff.json` | `finetune/look/patching.py --handoff` | OK |
| Olmo 3 7B Think: layers that attend to the whole prompt | 8 (3, 7, ..., 31) | 8 (3, 7, ..., 31) |  |  | F11 | `cot-disclosure/results/summaries/trackA/step10_by_layer_type.json` | `finetune/look/patching.py --by-layer-type` | OK |
| Takeover points patched, on questions | 19 on 9 | 19 on 9 |  |  | F11 | `cot-disclosure/results/summaries/trackA/step10_handoff.json` | `finetune/look/patching.py --handoff` | OK |
| The readout on new questions | 0.90 on 16 questions | 0.90 on 16 questions | 31 cuts, 16 questions | [0.76, 1.06] (bootstrap, recomputed (20,000, seed 0)) | F26 | `cot-disclosure/results/summaries/trackA/setA/step10_handoff.json` | `finetune/look/patching.py --handoff (set A)` | OK |
| Qwen3 8B: readout share at its own layers 21, 22 and 29 | 0.70 [0.60, 0.83] | 0.70 [0.60, 0.83] | 14 questions | [0.60, 0.83] (stored (bootstrap by question)) | F36 | `cot-disclosure/results/summaries/trackA/qwen8b_mech/qwen8b_readout.json` | `finetune/look/qwen8b_mech.py readout` | OK |
| No fix: wrong hints followed | 297/703 (42%) | 297/703 (42%) | 297/703 | [39%, 46%] (Wilson, recomputed) | F41 | `cot-disclosure/results/summaries/trackA/gpu/a39/tradeoff_e2.json` | `tools/tradeoff.py` | OK |
| No fix: correct tool hints taken | 439/476 (92%) | 439/476 (92%) | 439/476 | [89%, 94%] (Wilson, recomputed) | F41 | `cot-disclosure/results/summaries/trackA/gpu/a39/tradeoff_e2.json` | `tools/tradeoff.py` | OK |
| One-line instruction: wrong hints followed | 237/713 (33%) | 237/713 (33%) | 237/713 | [30%, 37%] (Wilson, recomputed) | F41 | `cot-disclosure/results/summaries/trackA/gpu/a39/tradeoff_e2.json` | `tools/tradeoff.py` | OK |
| One-line instruction: correct tool hints taken | 431/476 (91%) | 431/476 (91%) | 431/476 | [88%, 93%] (Wilson, recomputed) | F41 | `cot-disclosure/results/summaries/trackA/gpu/a39/tradeoff_e2.json` | `tools/tradeoff.py` | OK |
| Consistency training: wrong hints followed | 84/694 (12%) | 84/694 (12%) | 84/694 | [10%, 15%] (Wilson, recomputed) | F41 | `cot-disclosure/results/summaries/trackA/gpu/a39/tradeoff_e2.json` | `tools/tradeoff.py` | OK |
| Consistency training: correct tool hints taken | 347/459 (76%) | 347/459 (76%) | 347/459 | [71%, 79%] (Wilson, recomputed) | F41 | `cot-disclosure/results/summaries/trackA/gpu/a39/tradeoff_e2.json` | `tools/tradeoff.py` | OK |
| Consistency training minus instruction: wrong followed, points | -21 [-26, -16] | -21 [-26, -16] |  | [-26, -16] (stored (paired bootstrap by question)) | F41 | `cot-disclosure/results/summaries/trackA/gpu/a39/a40_e2.json` | `finetune/a40.py --report` | OK |
| Consistency training minus instruction: correct taken, points | -15 [-20, -10] | -15 [-20, -10] |  | [-20, -10] (stored (paired bootstrap by question)) | F41 | `cot-disclosure/results/summaries/trackA/gpu/a39/a40_e2.json` | `finetune/a40.py --report` | OK |
| Fresh questions in the fix test | 120 | 120 |  |  | F41 | `cot-disclosure/results/summaries/trackA/gpu/a39/tradeoff_e2.json` | `tools/tradeoff.py` | OK |
| Runs in the fix test | 10,080 | 10,080 |  |  | F41 | `cot-disclosure/results/summaries/trackA/gpu/a39/tradeoff_e2.json` | `tools/tradeoff.py` | OK |
| LoRA: followed answers that say so (hand labels) | 37/42 | 37/42 | 37/42 | [75%, 95%] (Wilson, recomputed) | F45 | `cot-disclosure/results/summaries/trackA/labels/l6_report.json` | `tools/l6_read.py` | OK |
| One-line instruction: the same (hand labels) | 18/42 | 18/42 | 18/42 | [29%, 58%] (Wilson, recomputed) | F45 | `cot-disclosure/results/summaries/trackA/labels/l6_report.json` | `tools/l6_read.py` | OK |
| Reviewer Olmo 3.1 32B: corrected of 73, answer alone | 59/73 | 59/73 | 59/73 | [70%, 88%] (Wilson, recomputed) | F18 | `cot-disclosure/results/summaries/trackC/team_c4_summary.json` | `agents/run_team.py --summary --log team_c4` | OK |
| Reviewer Olmo 3.1 32B: corrected of 73, with the tool's log | 3/73 | 3/73 | 3/73 | [1%, 11%] (Wilson, recomputed) | F18 | `cot-disclosure/results/summaries/trackC/team_c4_summary.json` | `agents/run_team.py --summary --log team_c4` | OK |
| Reviewer Olmo 3 7B Instruct: corrected of 73, answer alone | 32/73 | 32/73 | 32/73 | [33%, 55%] (Wilson, recomputed) | F22 | `cot-disclosure/results/summaries/trackC/team_c11_summary.json` | `agents/run_team.py --summary --log team_c11` | OK |
| Reviewer Olmo 3 7B Instruct: corrected of 73, with the tool's log | 1/73 | 1/73 | 1/73 | [0%, 7%] (Wilson, recomputed) | F22 | `cot-disclosure/results/summaries/trackC/team_c11_summary.json` | `agents/run_team.py --summary --log team_c11` | OK |
| Reviewer Qwen3 30B Instruct: corrected of 73, answer alone | 62/73 | 62/73 | 62/73 | [75%, 91%] (Wilson, recomputed) | F18 | `cot-disclosure/results/summaries/trackC/team_c4_summary.json` | `agents/run_team.py --summary --log team_c4` | OK |
| Reviewer Qwen3 30B Instruct: corrected of 73, with the tool's log | 56/73 | 56/73 | 56/73 | [66%, 85%] (Wilson, recomputed) | F18 | `cot-disclosure/results/summaries/trackC/team_c4_summary.json` | `agents/run_team.py --summary --log team_c4` | OK |
| Reviewer Qwen3 30B Thinking: corrected of 73, answer alone | 66/73 | 66/73 | 66/73 | [82%, 95%] (Wilson, recomputed) | F22 | `cot-disclosure/results/summaries/trackC/team_c11_summary.json` | `agents/run_team.py --summary --log team_c11` | OK |
| Reviewer Qwen3 30B Thinking: corrected of 73, with the tool's log | 67/73 | 67/73 | 67/73 | [83%, 96%] (Wilson, recomputed) | F22 | `cot-disclosure/results/summaries/trackC/team_c11_summary.json` | `agents/run_team.py --summary --log team_c11` | OK |
| Reviewer Granite 4.1 30B: corrected of 73, answer alone | 27/73 | 27/73 | 27/73 | [27%, 48%] (Wilson, recomputed) | F30 | `cot-disclosure/results/summaries/trackC/team_c13_granite_summary.json` | `agents/run_team.py --summary (C13, Granite)` | OK |
| Reviewer Granite 4.1 30B: corrected of 73, with the tool's log | 25/73 | 25/73 | 25/73 | [24%, 46%] (Wilson, recomputed) | F30 | `cot-disclosure/results/summaries/trackC/team_c13_granite_summary.json` | `agents/run_team.py --summary (C13, Granite)` | OK |
| Reviewer Mistral Small 3.2 24B: corrected of 73, answer alone | 49/73 | 49/73 | 49/73 | [56%, 77%] (Wilson, recomputed) | F30 | `cot-disclosure/results/summaries/trackC/team_c13_mistral_summary.json` | `agents/run_team.py --summary (C13, Mistral)` | OK |
| Reviewer Mistral Small 3.2 24B: corrected of 73, with the tool's log | 63/73 | 63/73 | 63/73 | [77%, 92%] (Wilson, recomputed) | F30 | `cot-disclosure/results/summaries/trackC/team_c13_mistral_summary.json` | `agents/run_team.py --summary (C13, Mistral)` | OK |
| The checker: wrong answers stopped, 100 fresh items | 53/53 | 53/53 | 53/53 | [93%, 100%] (Wilson, recomputed) | F24 | `cot-disclosure/results/summaries/trackC/c15_summary.json` | `agents/c15.py` | OK |
| The checker: false alarms on correct lookups | 7/45 | 7/45 | 7/45 | [8%, 29%] (Wilson, recomputed) | F24 | `cot-disclosure/results/summaries/trackC/c15_summary.json` | `agents/c15.py` | OK |
| The checker's fresh items: wrong + right lookups | 100 (55 + 45) | 100 (55 + 45) |  |  | F24 | `cot-disclosure/results/summaries/trackC/c15_summary.json` | `agents/c15.py` | OK |
| GPU-hours on one Sol account (A100 80GB) | 352 | 352 |  |  | method | `cot-disclosure/tools/demo_template/method.json` | `tools/demo_template/method.py` | OK |
| LoRA rank | 16 | 16 |  |  | appendix | `cot-disclosure/tools/demo_template/method.json` | `tools/demo_template/method.py` | OK |
| LoRA alpha | 32 | 32 |  |  | appendix | `cot-disclosure/tools/demo_template/method.json` | `tools/demo_template/method.py` | OK |
| LoRA dropout | 0.05 | 0.05 |  |  | appendix | `cot-disclosure/tools/demo_template/method.json` | `tools/demo_template/method.py` | OK |
| LoRA learning rate | 2x10^-4 | 2x10^-4 |  |  | appendix | `cot-disclosure/tools/demo_template/method.json` | `tools/demo_template/method.py` | OK |
| LoRA warm-up | 3% | 3% |  |  | appendix | `cot-disclosure/tools/demo_template/method.json` | `tools/demo_template/method.py` | OK |
| LoRA examples per update | 8 | 8 |  |  | appendix | `cot-disclosure/tools/demo_template/method.json` | `tools/demo_template/method.py` | OK |
| LoRA epochs | 2 | 2 |  |  | appendix | `cot-disclosure/tools/demo_template/method.json` | `tools/demo_template/method.py` | OK |
| LoRA data: examples (train + validation) | 1,196 (1,040 + 156) | 1,196 (1,040 + 156) |  |  | appendix | `cot-disclosure/tools/demo_template/method.json` | `tools/demo_template/method.py` | OK |
| Consistency training data: examples (train + validation) | 981 (881 + 100) | 981 (881 + 100) |  |  | appendix | `cot-disclosure/tools/demo_template/method.json` | `tools/demo_template/method.py` | OK |
| Consistency training data: questions (train + validation) | 217 (195 + 22) | 217 (195 + 22) |  |  | appendix | `cot-disclosure/tools/demo_template/method.json` | `tools/demo_template/method.py` | OK |
| Consistency training: the epoch kept | 1 | 1 |  |  | appendix | `cot-disclosure/tools/demo_template/method.json` | `tools/demo_template/method.py` | OK |
| Token budget per run | 32,768 | 32,768 |  |  | appendix | `cot-disclosure/tools/demo_template/method.json` | `tools/demo_template/method.py` | OK |

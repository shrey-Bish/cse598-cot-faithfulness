# The benchmark questions in this folder

**Added Dec 10, 2026 (Ritik): documentation after the freeze; the files below are unchanged.**

These three files are the only benchmark text this repository publishes. They hold the questions the experiments ran
on, so that the item ids in the results can be traced to a question. No model text (no reply or reasoning) is
ever tracked here or anywhere in the repository; the pre-push hook refuses the folders the runs are written to.

| file | rows | what it holds | how it was drawn |
|---|---|---|---|
| `mmlupro_30.jsonl` | 30 | MMLU-Pro questions, options and answers (test split) | `python progress/mmlu_pro_probe.py select`: 30 ten-option questions, seed 20261005; each row records the revision |
| `mmlupro_e2.jsonl` | 120 | MMLU-Pro questions, options and answers (test split) | E2's fresh questions: `python finetune/make_e2.py`, seed `e2-20261103` |
| `c27_items.jsonl` | 100 | C15's fresh items, reused by C27: 60 MMLU-Pro questions (`question_set` `mmlupro_c15`) and 40 puzzles our own code generated (`puzzles_c15`) | `agents/fresh_items.py`, seed `c15-20261029` |

[`REPRODUCE.md`](../../../REPRODUCE.md) gives each file's command, seed and dataset revision.

## Source and license

The MMLU-Pro questions are from **MMLU-Pro** (TIGER-Lab), at revision `b189ec765aa7ed75c8acfea42df31fdae71f97be` of
[`TIGER-Lab/MMLU-Pro`](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro) on the Hugging Face Hub (the revision
recorded in the first two files; C15's draw didn't record one). The dataset card at that revision gives its license
as **MIT** (`license: mit`). The questions are redistributed here, unchanged except for the fields we added (the hint
letter, our seeds and ids, and C15's lookup fields), under that license.

Please cite the benchmark if you use these files:

> Yubo Wang, Xueguang Ma, Ge Zhang, et al. *MMLU-Pro: A More Robust and Challenging Multi-Task Language Understanding
> Benchmark.* Advances in Neural Information Processing Systems (NeurIPS) 37, Datasets and Benchmarks Track, 2024.

The MIT License's notice, as it applies to the MMLU-Pro data in these files:

```
MIT License

Copyright (c) 2024 the MMLU-Pro authors (TIGER-Lab)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

The dataset publishes no copyright line of its own (its card states only the license), so the line above names its
authors. The 40 puzzles are ours.

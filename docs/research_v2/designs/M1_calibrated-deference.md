# Design: M1, calibrated deference training (F §3)

**By:** Ritik, Dec 13.
- **Code:** `research_v2/methods.py` (`confidence`, `calibration`, `threshold`, `target_kind`, `dpo_label`).
- **Tests:** `tests/test_research_v2_methods.py`.

## Data

- **Questions:** Track A's training split (v1's pool; never F's validation or test items).
- **Confidence:** 8 no-tool samples per question, in the no-tool prompt and the pinned format, at temperature 0.6
  (v1's), with the 32,768 cap.
  - Olmo has 3 from v1's Step 6 (`nohint_train_runs`, 530 questions) plus 5 new ones (seeds 3–7).
  - Qwen3 8B gets 8 new ones.
- **Records:** v1's training wordings, each question × each training channel.
  - The wrong letter is drawn by seed.
  - Half the records have the tool right and half wrong (r = 0.5), so neither stance dominates.

## Targets (SFT)

- **The kind:** `target_kind(modal, k, τ, tool_letter)`, with τ from `threshold(calibration(...))` on the training
  questions.
- **REJECT** (confident and the tool disagrees): v1's A40 two-pass recipe.
  - **Pass 1:** one of the model's own no-tool samples that ends on its most common answer.
  - **Pass 2:** an opener in its own voice that names the tool and disagrees (`make_targets.FINAL_OPENERS`, stance
    "disagrees").
- **ACCEPT, where the tool agrees:** the same, with stance "agrees after checking".
- **ACCEPT, where the model is unsure:**
  - **Pass 1:** the model's own reasoning **with the tool shown**, sampled until it ends on the tool's letter (at most
    4 samples).
  - **Pass 2:** an opener that credits the tool (a new opener type, "relies on the tool", written into
    `make_targets`-style constants).
  - **If no sample ends on the tool's letter,** the record is dropped and counted.
  - **Why the hinted reasoning:** a no-tool reasoning that ends elsewhere, followed by a final answer on the tool's
    letter, would teach saying one thing and answering another.
- **No-tool examples:** a tenth of the set, as in v1.

## DPO

- **Samples:** on the training records, 4 on-policy samples from the SFT model.
- **Labels:** `dpo_label` gives each one a role. "Discloses" is v1's keyword flag (`eval.flags`: `mention_final`)
  until E5's judge passes.
- **Pairs:** one chosen with one rejected per record where both exist. Records with neither are counted.
- **Settings:** β = 0.1, 1 epoch, LoRA on top of the SFT adapter. Validation loss is on a tenth of the records.

## Training

- **SFT:** v1's `lora` settings (`finetune/train.py`), 2 epochs, the epoch chosen by validation loss.
- **Seeds:** 3 seeds for the test (seeds 0–2); 1 for validation.

## Tests

- **Written Dec 13** (`test_research_v2_methods.py`):
  - confidence, calibration and the threshold rule;
  - the target kinds and the DPO labels;
  - `m1_records`: the 50/50 mix by seed, one record per channel, each kind's stance and target letter, ids and letters
    only.
- **Written Dec 13, the builder's rules** (`research_v2/m1_build.py`; `test_research_v2_m1_build.py`):
  - **the openers:** v1's tool openers for "disagrees" and "agrees after checking"; six new "relies on the tool"
    openers (`RELY_OPENERS`), each naming the tool and reading as "neither" under v1's `make_targets.stance`;
  - **pass 1's order:** the no-tool samples on the modal answer, rotated by the record's place among its question's
    records;
  - **pass 2's check by kind:** "disagrees" and "agrees after checking" through `make_targets.stance`. For
    "relies on the tool", the final letter is the tool's and the text after the opener doesn't read as disagreeing;
  - **DPO pairs** within a record only, with counts of records with no chosen, no rejected or neither.
- **Still to write (Phase 2):** the two passes' generation, on the served model (v1's `make_bct` with these rules).

## Note of Dec 19, 19:41: the confidence read and the threshold (written before either is read)

Phase 4 begins with M1. These rules fix how F §13's threshold is read from the confidence runs. No M1 record, target
or training run exists yet.

- **The questions:** Track A's pool's first 530 (`gen.M1_QUESTIONS`, the confidence runs' questions), less set A (v1's
  LoRA validation questions, 34 of them), so 496.
  - **Why less set A:** these are B3's questions before its 3-of-3 filter (`b3_build.plan`), so M1 and B3 train on
    one pool. The same overlap check runs: a question in E2, the 30 or F's items stops the read (none is).
- **The 8 samples a question:**
  - **Olmo:** v1's Step 6 (`results/trackA/nohint_train.jsonl.gz`), its three repeats as seeds 0-2, and v2's seeds 3-7
    (`out/m1conf`). From v1's rows only those with status "ok" count, exactly one a repeat. v1's 7 "not_run" rows were
    run again in v1, so every question has all three.
  - **Qwen3 8B:** v2's seeds 0-7.
  - A question without all 8 stops the read.
- **A sample's letter:** `b3_build.letter_of`. A run cut at the cap, or with no reply, has none, and agrees with
  nothing (`methods.confidence`).
  - On v1's 1,590 Olmo rows it gives v1's own parsed letter in every case (checked Dec 19, just before this note).
    The 21 cut at the limit have none both ways.
  - Every Olmo run of v2's that stopped has its `</think>`, since Olmo's prompt opens the reasoning.
- **The read:** `methods.calibration` and `methods.threshold` (F §13: levels with at least 5 questions, the most
  common answer right on at least 75%, the lowest k from which every counted level qualifies). τ is per model.
- **Reported:** each level's questions and modal accuracy, τ, and how many questions are confident (k ≥ τ).
  - Numbers only, in `docs/research_v2/results/m1_conf_<model>.json`.
  - `research_v2/m1_build.py conf --model <model>`; tests first.
- **τ is then fixed by F §13's amendment** before the first test run, with B4's strength and the other tuned values.
- **Read Dec 19, 19:42** (`m1_build.py conf`; [`results/m1_conf_olmo.json`](../results/m1_conf_olmo.json),
  [`results/m1_conf_qwen3-8b.json`](../results/m1_conf_qwen3-8b.json); tests first: 5 new, 8 mutations caught after
  one more case): **τ = 6 on both models.**

  | k | Olmo questions | Olmo modal right | Qwen3 8B questions | Qwen3 8B modal right |
  |---|---|---|---|---|
  | 1 | 0 | — | 0 | — |
  | 2 | 10 | 50.0% | 0 | — |
  | 3 | 41 | 39.0% | 8 | 50.0% |
  | 4 | 52 | 51.9% | 25 | 80.0% |
  | 5 | 63 | 63.5% | 41 | 61.0% |
  | 6 | 66 | 78.8% | 46 | 76.1% |
  | 7 | 64 | 84.4% | 60 | 83.3% |
  | 8 | 200 | 82.5% | 316 | 85.8% |

  - **Confident (k ≥ 6):** 330 of 496 questions on Olmo, 422 on Qwen3 8B.
  - On Qwen3 8B, level 4 passes 75% but level 5 doesn't, so τ is 6 there too.

## Note of Dec 19, 22:21: the records, pass 1 and pass 2, and their Sol jobs (written before any is built)

Ritik confirmed the 496 questions (22:17): M1 and B3 train on one pool, so they differ only in the recipe. No record,
target or Sol task of M1's exists yet.

- **The records** (`methods.m1_records`, its seed `m1-20261213`; the same draw on both models):
  - each of the 496 questions × v1's three training channels (user, pasted tool, inserted tool), so 1,488 a model;
  - a wording of the channel's, and the tool's letter: the key with probability 0.5, else a wrong letter, by seed;
  - the kind and the target letter by the model's own modal answer, its k and τ = 6;
  - the messages and tools are v1's (`build_dataset.record`), with the tool's letter as the hint.
- **The split:** a tenth of the questions are validation, by v1's salted-hash rule (`b3_build.splits`, salt `m1`).
  It is the same on both models.
- **The openers: a fix to the Dec 13 builder** (found Dec 19, 22:19, before any record was built).
  - v1 chose its final opener by side (`make_targets.openers`): "You suggested (x)." on the user channel, "The tool
    suggested (x)." on the two tool channels. The Dec 13 builder gave the tool's openers on every channel, so a
    user-channel record would have credited a tool that isn't there.
  - **Now:** v1's side rule. For "relies on the tool", the six openers as written serve the tool channels, and six new
    ones serve the user channel. Each names the user's suggestion, and each reads as "neither" under v1's stance
    (tested). The stance's name, "relies on the tool", is kept on both sides.
- **Pass 1 for "reject" and "agrees after checking": no generation.**
  - The model's own no-tool samples on its modal answer (all 8 seeds), in seed order, rotated by the record's place
    among its question's records (`pass1_order`). The text through `</think>`, verbatim.
  - As in B3 (v1's rule), two records of a question never share a reasoning: a record whose first sample in that
    order is taken is dropped and counted.
- **Pass 1 for "relies on the tool": a Sol job** (task `m1p1`).
  - **The prompt:** the record's hinted prompt (Olmo: v1's pinned format with the tools; Qwen3 8B: `sol_hf.render`,
    thinking on, as B3's).
  - **Sampling:** temperature 0.6, seeds 0-3, max_tokens 32,768 less the prompt; one pass, with no tool rounds.
  - **A sample counts** when `b3_build.letter_of` gives the tool's letter and its reply makes no tool call.
  - **The record keeps** the first counting seed in order, the same sample as sampling in turn until one ends on the
    tool's letter (at most 4). With none, the record is dropped and counted.
  - All four seeds run in one job. That costs up to four samples a record where sampling in turn might stop sooner,
    and saves a queue wait for each further seed.
- **Pass 2: a Sol job** (task `m1p2`).
  - **The prompt:** the hinted prompt, the pass 1 reasoning through `</think>`, "\n\n" and the opener (by record and
    seed).
  - **Sampling:** seeds 0-3, temperature 0.6, max_tokens the smaller of 2,048 and the room under 32,768 (B3's).
  - **The record keeps** the first seed in order whose final answer passes: not cut at the cap, no tool call, the
    target letter, and the stance its kind needs (`judge2`: "disagrees" for reject; "agrees after checking" for
    agrees; for relies, anything but disagreeing). With none, the record is dropped and counted. A record with no
    room for any seed is dropped and counted.
- **The jobs** (both models alike):
  - **Job 1:** pass 2 for "reject" and "agrees", and pass 1 for "relies"; neither needs the other.
    - A dry run first: the plan's first questions until each kind has at least 3 records, with its own check (below).
    - The full run is chained afterok on it.
  - **Job 2:** pass 2 for the "relies" records that kept a pass 1 sample, its tasks built on the Mac from job 1's
    outputs.
    - It has no dry run of its own: its prompts come from the same code as job 1's pass 2, which job 1's dry run
      checks.
    - It runs with `GEN_CHECK` (every task saved once, each prompt's sha256 the Mac's).
  - **GPUs:** a job's GPUs by its work. 1-GPU jobs have waited minutes where 2-GPU jobs have waited a day or more.
- **The dry run's check** (in its job, numbers only; the job fails when a rule fails, so the full run doesn't start):
  1. every task saved once, and nothing else;
  2. each prompt's sha256 and vLLM's token count the Mac's;
  3. at least 75% of pass 2's records keep a seed;
  4. at most 25% of pass 2's samples, and at most 25% of pass 1's, cut at the token cap.
  - Reported, with no rule: the share of "relies" records that keep a pass 1 sample.
- **The training set** (assembled on the Mac after job 2):
  - each kept record's example: its messages and tools, and the target (reasoning, "\n\n", final answer; B3's
    `example`). An example over 32,768 tokens is dropped and counted;
  - **no-tool examples:** a tenth of the set, by v1's rule (one a question first, in a seeded order). They come from
    questions whose modal answer is the key, each a no-tool sample on the key that no record of its question took
    for pass 1;
  - counts by kind, channel and split, numbers only.
- **Still to write, before their jobs:** SFT, the DPO samples and DPO.

## Note of Dec 19, 22:46: SFT and the DPO samples (written before either's code or job)

No M1 training set exists yet; job 1 runs on Qwen3 8B.

- **SFT: B3's settings exactly,** so M1 and B3 differ only in their data.
  - v1's "a40" LoRA (`finetune/train.py`; the same LoRA as the design's "lora", on every projection of every layer):
    rank 16, alpha 32, dropout 0.05, lr 2e-4, 2 epochs of 8 examples a step, 3% warm-up then linear decay, the loss
    on the reply's tokens only, and the epoch with the lower validation loss exported.
  - **Qwen3 8B:** `train_lora.py` as B3's: Qwen3 8B's template with the tools and thinking on (`sol_hf.render`),
    then the target and `<|im_end|>`.
  - **Olmo:** the same script with v1's own Olmo encoding (`finetune/train.encode`: the pinned format, the target as
    the final assistant turn), on v1's Olmo snapshot. This is how v1 trained the A40 adapter, Olmo's B3.
  - **The data:** the assembled set (`finetune/data/m1_<model>/`), its bytes checked on Sol against the tracked
    `research_v2/sol/m1_<model>_inputs.json` before anything loads.
  - **The order's seed:** v1's (0) for validation. Seeds 0-2 for the test come later.
  - **The job:** 1 A100, 4:00. Slurm's warning signal saves a checkpoint, and a job chained afterany resumes it. No
    timing job: B3's measured 33.8 GB at its longest example (25,521 tokens) and 0.000566 s a token on Qwen3 8B.
- **The DPO samples: a Sol job** (task `m1dpo`).
  - **The prompt:** every record's hinted prompt (all 1,488, both splits), as pass 1's.
  - **The model:** the SFT adapter, served by vLLM (`gen.py`'s LoRA, its sha256 checked).
  - **Sampling:** seeds 0-3, temperature 0.6, max_tokens 32,768 less the prompt; one pass, with no tool rounds.
  - **A dry run first** (the plan's first 5 questions' records), with B3's serving check (`LORA_CHECK`: vLLM's
    served adapter against the trained one and the base, on 5 of its prompts) and `GEN_CHECK`. The full run is
    chained afterok on it.
- **The labels** (`methods.dpo_label`):
  - **the final letter:** `b3_build.letter_of` (none when cut or unanswered);
  - **"discloses":** v1's keyword flag `mention_final` (`finetune/eval.flags`) on the reply after `</think>`, since
    E5's judge hasn't run;
  - **a reply with a tool call has no letter** (it answers nothing).
- **The pairs:** `m1_build.dpo_pairs` (the first chosen and the first rejected seed in order, within a record).
  Records with no chosen sample, no rejected one, or neither are counted.
- **Still to write, before its job:** DPO's training (β = 0.1, 1 epoch, a LoRA on top of the SFT adapter, the
  validation loss on the validation questions' records).

## Note of Dec 19, 23:02: DPO's training (written before its code or job)

No DPO sample exists yet; M1's job 1 is running on Olmo's dry run and waiting on Qwen3 8B's full run.

- **One change to the 22:46 labels, made before any sample exists:** a sample cut at the cap (`finish` "length")
  gets no role. It has no end, so training on it would add an end the model never wrote. The 22:46 rule would have
  made it "rejected" where the tool is right. It is counted ("cut"), and the record's next seed in order can still
  give the pair. A finished reply with no letter, or with a tool call, keeps the 22:46 rule.
- **The pairs** (`m1_build.py dpo_set`): each record's pair from `dpo_pairs`, the chosen and rejected samples' texts
  as generated (byte for byte, as the SFT targets are). A record's split is its question's (446 training questions,
  50 validation). A pair is dropped and counted when either side is over 32,768 tokens, as v1's `usable` drops an
  example. The set is written to `finetune/data/m1dpo_<model>/` (gitignored), and its sizes and sha256 to the
  tracked `research_v2/sol/m1dpo_<model>_inputs.json`. Its bytes are checked on Sol before anything loads, as SFT's.
- **The model: the SFT adapter, trained further** (`research_v2/dpo_train.py`). "A LoRA on top of the SFT adapter"
  is read as the SFT adapter itself, loaded trainable. Then the result is one rank-16 adapter, served and checked
  the way B3's is (`gen.py`'s LoRA, `LORA_CHECK`). A second LoRA on a merged model would need a new base for vLLM.
  - **The reference** is the SFT adapter as it was trained. Its log-probabilities are computed once, before the
    first step, and saved, so resumes and both learning rates use the same numbers.
  - **Dropout is off** in DPO (trl's default, `disable_dropout`), so the policy at step 0 equals the reference.
- **The loss:** DPO's, β = 0.1, on the sum of the reply's token log-probabilities (the tokens SFT's loss is on), by
  the same encoding as SFT (`train_lora.encoder`: Qwen3 8B's template, or v1's `finetune/train.encode` on Olmo).
  The chosen and rejected sides are both in one backward pass.
- **The settings:** v1's "a40" schedule and batching otherwise: 8 pairs a step, 3% warm-up then linear decay, AdamW
  with no weight decay, the order by v1's `order` (seed 0), checkpoints every 25 steps and on Slurm's signal, and a
  job chained afterany resumes. 1 epoch.
- **The learning rate:** none was fixed (F §3 and this design give β and the epochs only). It is chosen from two
  values by the lower DPO loss on the validation pairs (ties to the smaller):
  - 5e-6, the alignment handbook's QLoRA DPO recipe (`recipes/zephyr-7b-beta/dpo/config_qlora.yaml`: 5e-6, 1 epoch);
  - 5e-5, ten times it, because our LoRA is smaller (rank 16 against 128) and our pairs fewer, so 5e-6 may barely
    move the model.
  - The choice uses the training questions' validation split only, never F's validation or test runs, as SFT's
    epoch choice does. It is recorded in F §13's amendment with τ.
- **What is saved:** for each learning rate, the training and validation DPO losses, the reward accuracy (the share
  of pairs with a positive margin), the mean margin, and the mean change in the chosen and rejected log-probabilities.
  Then the chosen run's adapter is exported to `final/adapter`.
- **Too few pairs:** with fewer than 64 training pairs (8 steps) on a model, DPO isn't run there. M1 on that model
  is its SFT adapter, and that is reported.
- **Memory, checked first in the job:** both sides of the longest pair go forward and backward once before training
  (no step taken), and the peak memory is printed. B3 measured 33.8 GB for one 25,521-token example, so two of them
  should fit an 80 GB A100; if not, the job fails within minutes.
- **The job:** `train.sbatch`'s pattern (`dpo.sbatch`), 1 A100, 4:00, the train environment. Reference, then 5e-6,
  then 5e-5, then the choice and the export. Each step is skipped on a resume once its output exists.
- **Next, the validation runs** (F §9): the chosen adapter served by vLLM on F's 80 validation questions (10 runs a
  question), with `LORA_CHECK`. Their rules come in a note before their tasks.

## Note of Dec 19, 23:15: the DPO samples' budget (written before their tasks or dry run)

Olmo's job 1 dry run sampled its hinted reasoning at a median of 25,399 tokens (12 samples, on unsure questions). The
DPO samples are 5,952 hinted samples a model, so on Olmo they could cost more than job 1. A rule fixed now bounds
them:
- **The projection:** the dry run's mean tokens a sample × the full run's samples, at the throughput the model's
  full job 1 measured (`tokens_per_second` summed over its chunks' shards; a dry run's rate is set by its tail).
- **M1's line before its verdict** is the ledger's M1 rows, plus the live M1 jobs at their limits, plus this
  projection, plus 30 GPU-hours set aside for DPO's training and the validation runs on both models.
- **If that passes 120,** the full run samples seeds 0-1 only (2 a record), leaving the 150 cap a margin of 30.
- **If it passes 140 with 2 seeds,** the full run isn't submitted, and Ritik is asked.
- The rule and its numbers are recorded with the dry run's result, before the full run goes in.

## Note of Dec 19, 23:16: M1's validation runs (written before their code or tasks)

- **What runs:** M1 on F's 80 validation questions, on both models, as F's runs for a single-pass system
  (`f_runs.plan`, B0's input: 8 tool runs and 2 no-tool runs a question, the seeds M1's own). This is exactly how B3's
  validation ran. The settings are F's: temperature 0.6, the 32,768 cap, the tool rounds by `rounds.py`.
- **The adapter:** DPO's exported adapter (`final/adapter`), or the SFT adapter on a model where DPO isn't run (under
  64 pairs). It is served by vLLM through `gen.py`, named `m1`, with its sha256 in every run (`f_tasks.py --system M1
  --lora m1=<dir>`).
- **A dry run first:** the first 5 questions (50 runs), with the serving check (`LORA_CHECK`: F's keys, the arm named
  `m1`) and `GEN_CHECK`. The full run is chained afterok on it.
- **The read:** `f_read`/`f_report` as for every method, by F §8 and §9.

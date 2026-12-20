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

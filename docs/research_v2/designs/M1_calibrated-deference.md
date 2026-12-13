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

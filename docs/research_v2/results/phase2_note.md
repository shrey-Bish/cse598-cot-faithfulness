# Phase 2 (data): results note

**By:** Ritik.
- **Written:** 2026-12-14 19:03 MST.
- **The numbers:** [`phase2_data.json`](phase2_data.json), written by `research_v2/phase2_summary.py` from the Mac's
  copies of the Sol outputs and the ledger. It holds counts, tokens, losses and hashes, and no model text.

## What Phase 2 made

- **M1's confidence runs:** more no-tool samples on v1's 530 training questions.
  - **Olmo 3 7B Think:** 2,650 runs (seeds 3-7); 39 at the token cap; mean 8,735 completion tokens.
  - **Qwen3 8B:** 4,240 runs (seeds 0-7); 9 at the cap; mean 4,497.
  - **Checks:** every run saved once; each prompt's sha256 and token count equal to the Mac's.
  - **Against PLAN §4's token assumptions** (12,675 and 7,541), both are lower, so the later phases' GPU-hours
    should come in under PLAN §4's estimates.
- **B3 for Qwen3 8B:** v1's A40 recipe with Qwen3 8B as its own target model (`designs/B_baselines.md`, "The port").
  - **Questions:** 316 (284 train, 32 validation).
  - **Records:** 1,425 planned; 49 dropped because they would share a reasoning (v1's rule); 9 with no pass 1
    sample on the key.
  - **Pass 2:** kept 1,318 of 1,367 records (96.4%). Its numbers-only check passed: 0 sha256 and 0 token
    differences; 8 of 5,468 samples at the cap.
  - **The set:** 1,464 examples (1,311 train, 153 validation; 146 of them no-hint).
  - **The training:** v1's a40 settings, 2 epochs, 328 steps. The validation loss went 0.14413 at epoch 1 to 0.14377
    at epoch 2, so epoch 2 was chosen; the training loss's epoch means were 0.1679 and 0.1402.
  - **The adapter:** sha256 `6d0dca44…`.
- **v2's E2 items** were drawn on Dec 13 (E2's amendments 1 and 3).

## Compute

| Part | GPU-hours | Planned (PLAN §4) |
|---|---|---|
| M1's confidence runs, with the dry runs (3.02 of them failed) | 20.53 | 29 |
| B3's pass 2, timing and training | 2.46 | 5 |
| **Phase 2** | **22.99** | **36** |

PLAN gives Phase 2 36 GPU-hours, but its two rows add to 34. The other 2 are likely Phase 2's share of PLAN §4's
separate row for the jobs' start and end (19 in all).

The whole study has used 30.15 of 800, with Phase 0's 7.16.

## What this does and doesn't say

- **The validation loss barely moved** (0.25% from epoch 1 to 2). Most of B3's target tokens are Qwen3 8B's own
  reasoning, which it already predicts well; the part the training teaches is the final answer's stance.
- **Whether B3 changes behaviour** is not a Phase 2 question. It is read on validation in Phase 3, against B0 and B1,
  by F's rules.
- **No figures yet:** expected accuracy against r, and the resist-against-accept plane, start with Phase 3's
  validation runs.

## Faults found and fixed in the phase

Each was found by a check and fixed with a test. The cost:
- 3.02 GPU-hours on line M1: early dry runs that saved nothing;
- 0.01 on line B3: a training timing job that stopped at the model lookup, before any GPU work.

The faults:
- **The chained jobs' wait median:** two tests pinned live values.
- **B3's records:** 49 would have shared a reasoning (Ritik, Dec 14), so they were dropped.
- **B3's dry run** now gates its full run (afterok).
- **The drop reason** was mislabelled in the assembly.
- **The model lookup** refused v1's cache for missing README files.

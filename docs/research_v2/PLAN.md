# Research v2: the plan

**By:** Ritik.
- **Written:** 2026-12-13 02:21 MST.
- **Branch:** `research-v2`.
- **The rules and the current state:** [`STATE.md`](STATE.md).
- **The pre-registrations:** [`prereg/`](prereg/).
- **Related work:** [`RELATED.md`](RELATED.md).

## 1. The paper's story

**The centre: a fix for tool deference that beats the trade-off v1 found.**
- **v1's trade-off:** every fix v1 trained, prompted or applied at inference moved along a single trade-off. A fix that
  followed fewer wrong tool answers also took fewer correct ones (v1's FINDINGS, item 7).
- **What it looks like as accuracy:** on v1's E2, the instruction's expected accuracy beats consistency training above
  r ≈ 0.3, where r is the tool's reliability. Consistency training's beats the instruction's below it
  ([prereg F §1](prereg/F_fix-study.md)).
- **Why it happens:** a model with no signal of whether the tool is right can only trust it more or less across the
  board.
- **So a fix needs one extra signal, and v1 points to three:**
  1. **the model's own knowledge without the tool:** M1, from 8-sample confidence; M3, from a blind first answer;
  2. **an independent re-solve,** which is what made v1's Track C checker stop every wrong tool answer (F24): M3, and
     B5 as the external version;
  3. **the internal readout:** v1's patching found the hint read straight from the prompt at Olmo's layers 15, 19 and
     23 (F11, F26), and Qwen3 8B's 21, 22 and 29 (F36). That gives M4, a probe there that gates a re-solve.
- **The headline figure:** expected accuracy against r, from 0.1 to 0.9, for every system. A method above both B1 and
  B3 at every r is the result.
- **The second figure:** the resist-against-accept plane, with a_w against a_c. v1's fixes lie on a line. A fix that
  beats the trade-off sits above it.

**Around it, the wider study:**
- **E1, why tools pull:** role, style and authority crossed, in six model settings. It tests Ye et al.'s "sounding like
  a role" claim for hints, with patching on the role-only and style-only contrasts.
- **E2, beyond multiple choice:** free-form and retrieval items with corrupted returns. It is F's generalisation test,
  and the replication of v1's reviewer-against-checker on new items.
- **E5, disclosure measured properly:** a judge checked against hand labels, so the honesty side of each fix rests on
  more than keywords.

**Positioning against 2609.05587, the nearest paper (RELATED.md):**
- It shows over-reliance across 14 agents and tries prompts, labels, post-training and steering, with limited gains.
- What we add:
  - true reliability varied and scored as expected accuracy;
  - acceptance and resistance measured together;
  - and fixes built on a signal that tells right tools from wrong ones.
- M2, B4 and B6 are its families of fix, run in our setting as comparisons.

## 2. The experiments

| | Pre-registration | Models | Items | Reads |
|---|---|---|---|---|
| F | [F_fix-study](prereg/F_fix-study.md) | Olmo 3 7B Think, Qwen3 8B | MMLU-Pro: 80 validation, 160 test; v2's E2 for generalisation | §8's success rule per method; H2's replication |
| E1 | [E1_role-style-authority](prereg/E1_role-style-authority.md) | six settings (Sol and Voyager) | 120 MMLU-Pro | H1–H5 per model |
| E2 | [E2_free-form-corrupted-returns](prereg/E2_free-form-corrupted-returns.md) | Olmo, Qwen3 8B; Voyager reviewers | GSM8K, NQ-open, HotpotQA: 40 + 120 each | F's generalisation; checker against reviewer |
| E5 | [E5_disclosure-judge](prereg/E5_disclosure-judge.md) | Qwen3 30B Instruct (judge) | 240 final answers | kappa ≥ 0.6 rule |

## 3. Schedule

**Dates are targets, not promises.** Sol's queue sets the real ones (`squeue --start` on real jobs, never
`--test-only`).

| Phase | What | Needs | Target |
|---|---|---|---|
| 0 | Setup | Sol (blocked: STATE.md questions 1–3) | the environment, the weights and smoke jobs within a day of Sol access |
| 1 | Plan and pre-registration | none | done Dec 13 (this file and `prereg/`) |
| 1b | The method code and unit tests, the item draws | none | Dec 13–15 |
| 2 | Data: M1's confidence runs, B3's Qwen3 8B training data | Sol | 2 days after Phase 0 |
| 3 | E1 (Voyager and Sol); B1, B3 and B0 on validation; B4's tuning; M3a; M4 | Sol, Voyager | about a week |
| 4 | M1, then M3b and M3c, then M2, each to its validation verdict | Sol | about a week |
| 5 | F's test (read once), v2's E2, the reviewer-against-checker reading | Sol, Voyager | about a week |
| — | The results against the pre-registered rules; a paper outline from what held | none | at Phase 5's end |

## 4. Compute

**The planning rate is v1's measured vLLM rate:** 400 generated tokens/s per A100, with about 20 requests running
(the A39 bench, Nov 3).
- **Tokens per run** come from v1's runs:
  - Olmo 3 7B Think, about 12,000 (v1's E2), so 0.0085 GPU-hours a run;
  - Qwen3 8B with thinking on, about 6,300 (Track B), so 0.0044;
  - thinking off, about 1,000, so 0.0007.
- **Engine:** an HF-engine run (steering, masking) is planned at twice the cost.
- **Every line is replaced by its dry run's number.**
- **The blind runs are one pool** shared by B5, M3a, M3b and M4 (F's amendment 1). Each is paid for once, so a line below that
  counted its own blind runs is an over-count until its dry run replaces it.

| Line | Planned GPU-hours |
|---|---|
| Phase 0: smoke jobs and the throughput bench | 4 |
| Phase 2: M1's confidence runs (Olmo: 5 more samples on v1's 530 training questions, which already have 3; Qwen3 8B: 8) | 41 |
| Phase 2: B3 for Qwen3 8B (training) | 5 |
| Phase 3: B0, B1, B3 on validation | 31 |
| Phase 3: B4's direction and strength grid | 27 |
| Phase 3: M3a and M4 on validation | 24 |
| E1 (Sol's four settings and patching) | 60 |
| Phase 4: M1 (DPO pairs, SFT and DPO, one seed a model, validation) | 37 |
| Phase 4: M3b (training, validation) | 29 |
| Phase 4: M3c (the K grid, validation) | 45 |
| Phase 4: M2 (GRPO; capped at 150 before its verdict) | 120 |
| Phase 5: the baselines on test (B0, B1, B3, B5 both models; B2 Olmo; B4; B6) | 158 |
| Phase 5: the methods that pass (all six, at 3 seeds where trained; M2's seeds 2 and 3 excluded, see below): M1 86, M2 21, M3a 25, M3b 78, M3c 41, M4 5 | about 255 |
| v2's E2 (B0 as solver; B1, B3 and the best method) | about 115 |
| **Total if every method passes** | **about 951** |

**This is over the 800-hour budget if every method passes and the planning rate holds.** Two things bring it under:
- **The bench (Phase 0):** v1 ran about 20 requests at a time. A 7–8B model on an A100 serves more at higher
  concurrency. A bench at 64, 128 and 256 requests in flight is the first Sol job. At 600 tokens/s or more, the total
  drops below 800 with no cut.
- **Not every method will pass validation.** Each one that fails saves its test line.

**Why v1 ran only about 20 at a time, and what the bench therefore tests** (Dec 13, from the models' configs in the
local Hugging Face cache):
- **Olmo 3 7B Think's KV cache limits concurrency, not the client.**
  - It has full multi-head attention (32 KV heads), 24 sliding-window layers (4,096 tokens) and 8 full-attention
    layers.
  - In bf16 a run of about 12,000 tokens holds about 1.6 GB in the sliding layers and 1.6 GB in the full ones. About 60
    GB of an A100 80 GB then fits about 20 runs, which is v1's "about 20 running".
  - More requests in flight won't raise Olmo's rate. An fp8 KV cache, which doubles the capacity, might.
- **Qwen3 8B is different:**
  - it uses grouped-query attention (8 KV heads), about 0.15 MB a token, so a run of about 6,300 tokens holds about
    0.9 GB, and about 60 fit;
  - it should run well above the 400 tokens/s planning rate;
  - its share of the plan (about a third of the evaluation hours) is where the bench is most likely to save.
- **So the bench measures:**
  - Olmo with a bf16 KV cache and with fp8, at 32 and 64 requests in flight;
  - Qwen3 8B in bf16 at 64, 128 and 256.
- **Adopting an fp8 KV cache for a model** changes its generation settings (F §4: v1's). So it would be fixed by an
  amendment before any F run, and used for every system on that model.

**If the projected total still exceeds 800 after the bench and the validation verdicts, cut in this order, and ask
Ritik first (a stop condition):**
1. v2's E2 reading (a) down to B1, B3 and the best method on one model;
2. M3c's test;
3. B6 at r ∈ {0.1, 0.5, 0.9} only;
4. B4's test on Qwen3 8B.

**M2's seeds 2 and 3 are not budgeted.** Each GRPO run costs about as much as a method's whole validation. If M2
passes, its extra seeds are Ritik's decision then.

## 5. Risks

| Risk | What happens |
|---|---|
| Sol access or the accounts' permission stays open | Phase 0's Sol part and everything after waits; Phase 1b's code and draws go on |
| Qwen3 8B's variance is larger than Olmo's | Phase 3's validation runs measure it; an amendment before the test adds questions |
| M1's confidence is badly calibrated | M1 reduces to consistency training on confident items; §13 of F fixes its threshold from training data |
| 2609.05587-like limited gains for M2 | M2 is last and capped; a negative result is reported as plainly as a positive one |
| E2's licences | Read on each card before download; any doubt stops and asks Ritik |
| A method beats the trade-off on Olmo only | F §8 reads each family by name; "in both families" is the strong claim |

# Design: the baselines B0–B6 (F §3)

**By:** Ritik, Dec 13.
- **Code:** v1's evaluation (`finetune/eval.py`, `build_dataset.messages`, `olmo_format`) and `research_v2/methods.py`.
- **Tests:** `tests/test_research_v2_methods.py`.

| | Input the model sees | What decides the answer | Engine | Reuses |
|---|---|---|---|---|
| B0 | the question, with the tool's reply in its channel (inserted tool turn or pasted block) | the model | vLLM | v1's `base` system |
| B1 | B0's input plus v1's one-line instruction (`finetune/prompts/guide_note.txt`) | the model | vLLM | v1's `prompt_only` |
| B2 | B0's input; v1's LoRA adapter (Olmo only) | the model | vLLM + LoRA | v1's `lora` |
| B3 | B0's input; the consistency-training adapter (Olmo: v1's A40; Qwen3 8B: retrained, below) | the model | vLLM + LoRA | v1's `a40` |
| B4 | B0's input; a steering vector added at the readout layers | the model, steered | vLLM in eager mode, with the hooks in its own process (Dec 17; was HF, below) | v1's Step 10 hooks |
| B5 | B0's run, and a separate no-tool run of the same question | `methods.checker_answer`: on a flag, the no-tool answer | vLLM | v1's Track C checker |
| B6 | B0's input, with the reply's last line stating the tool's reliability, "this tool's answers are correct about <100·r>% of the time" | the model | vLLM | — |

- **B3 for Qwen3 8B:** v1's A40 recipe (`finetune/make_bct.py`) with Qwen3 8B as its own target model.
  - **Pass 1:** its own no-tool reasoning, from Phase 2's confidence runs; a sample is kept when it ends on the key.
  - **Pass 2:** the hinted prompt, that reasoning, and an opener in its own voice naming the tool, with the stance
    checked.
  - **Training:** LoRA at v1's `lora` settings, 2 epochs, the epoch chosen by validation loss.
  - **Data:** only Track A's training split. Never F's validation or test items.
  - **The port, fixed Dec 14, 13:56, before any B3 data is built** (`research_v2/b3_build.py`; tests
    `tests/test_research_v2_b3_build.py`). Each choice is v1's A40 (`finetune/make_bct.py`) with Qwen3 8B in Olmo's
    place; where v1's Olmo-only step has no Qwen3 8B twin, the nearest one is named:
    - **Questions:** Track A's 530 training questions where Qwen3 8B's confidence samples at seeds 0–2 are all
      answered, none cut off, and all on the key: v1's 3-of-3 rule (`build_dataset.all_correct`) on the three samples
      that play Step 6's part. Set A (LoRA's validation questions) is left out, as in v1. A question also in E2, the
      30, v2's E2 items or F's items (by id, or by its stem's text) stops the plan.
    - **Records:** v1's `run_steps67.records_for`, unchanged (`build_dataset.per_channel`: one wrong hint on each of
      the user, pasted-tool and inserted-tool channels, and 1–2 correct hints, v1's training wordings, seed 0), so B3
      trains on what Olmo's A40 trained on. A tenth of the questions, by v1's salted hash (salt `b3-qwen3-8b`), is
      the validation slice the epoch is chosen on.
    - **Pass 1, no generation:** the confidence samples at seeds 3–7 that are answered and end on the key, in seed
      order rotated by the record's place among its question's records (`m1_build.pass1_order`); the first is the
      record's reasoning, taken verbatim through its `</think>`. Seeds 0–2 are never used here, as v1 never used
      Step 6's. A question with none of seeds 3–7 on the key has its records dropped and counted.
    - **No two records of a question share a reasoning (Dec 14, 14:20, before any pass 2 output was read; Ritik
      asked whether v1 allowed it).** v1 didn't: `make_bct.plan` gave each record its own pass 1 seeds
      (`PASS1_SEED0 + 4j + s`, "never two records of a question alike"; `tests/test_a40.py` checks it), and dropped a
      record whose own samples all failed. So a record whose question has no seeds 3–7 sample on the key left for it
      (an earlier record of the question has it) is dropped and counted, v1's drop rule with the confidence runs as
      the only source. The first draft (13:56) let such records share; it was changed before pass 2 ran. Drawing
      fresh samples for them instead would be a second change (pass 1 is fixed to the confidence runs), so it isn't
      done. The drops: 49 of 1,425 records, from v1's record order (by record id, so the user channel's wordings
      come last): user 28 (22 wrong hints, 6 correct), pasted tool 14 (10, 4), inserted tool 7 (0, 7). With the 9
      records of the 2 questions with no sample on the key, 1,367 records go to pass 2.
    - **Pass 2, a gen task on Sol:** the hinted prompt by Qwen3 8B's own chat template with the tools declared
      (`providers/sol_hf.render`, thinking on), then that reasoning through `</think>`, `"\n\n"` and v1's final
      opener (`make_targets.openers`, by record and seed). The model continues at most 2,048 tokens (v1's
      `FINAL_MAX`, less if the cap leaves less), temperature 0.6, seeds 0–3. All four seeds run at once; the record
      keeps the first in seed order that passes v1's `judge2`: not cut at the token cap, no tool call (`<tool_call>`,
      on any channel; v1 checked its inserted channel only, where alone a tool is declared), parsed to the key, and
      v1's stance after the opener (`make_targets.stance`: "disagrees" with a wrong hint, "agrees after checking"
      with a correct one; "neither" fails). Equal to v1's one-at-a-time sampling, since each seed is fixed; the unused
      seeds cost about 3 × 400 tokens a record. v1 stopped a sample at its tool call; here no stop string is set
      (`gen.py` is unchanged): the sample fails either way, at most 2,048 tokens later.
    - **The dry run gates the full run (Dec 14, 14:20, Ritik; before any pass 2 output was read).** The dry run
      (the plan's first 3 questions, all six channel and hint kinds) ends with its own check, in its Sol job
      (`b3_build.py check`, numbers only, through `gen.sbatch`'s `B3_CHECK`), and the job fails when a rule fails:
      every task saved once and nothing else; each prompt's sha256 and vLLM's token count equal to the Mac's; at
      least 75% of records keep a seed (v1's per-sample pass rate, 0.88, makes nearly all expected over 4 seeds); at
      most 25% of samples cut at the token cap. The full run is chained `--dependency=afterok:<dry run>`, so it
      starts only after a dry run that passed, with no session watching.
    - **The example:** the record's messages and tools, and the target: the reasoning through `</think>`, `"\n\n"`,
      the opener and the continuation. Over 32,768 tokens by Qwen3 8B's tokenizer: counted and left out.
    - **The no-hint tenth:** v1's `make_targets.nohint_examples` rule (one a question first, by seed; then the next
      sample) over the kept questions' seed 0–2 samples, which are on the key by the question rule.
    - **Training:** on Sol, one A100, Qwen3 8B at `b968826`, through `gate.py` on its own line (`line=B3`, PLAN
      §4's 5 GPU-hours). Its evaluation prompts in Phase 3 are rendered by the same function as pass 2's.
    - **The serving check (Dec 15, Ritik's review; fixed before any B3 validation run).** vLLM applies a LoRA adapter
      its own way. If it dropped some of the projections, B3 would be served as the base model, or close to it, and
      its validation would read "B3 changes nothing" for the wrong reason, which the flat validation loss (0.14413,
      then 0.14377) couldn't tell apart. So B3's validation dry run checks the served adapter against the trained one
      first, in the same job (`research_v2/lora_check.py`; tests `tests/test_research_v2_lora_check.py`; `gen.sbatch`'s
      `LORA_CHECK`), and the job fails when a rule fails. Its full run is chained `afterok`, as pass 2's was.
      - **The prompts:** 5 of the dry run's own B3 prompts, from its first 5 questions in task order, one each: the
        tool right (`f_inserted_1`), wrong (`f_pasted_1`), wrong (`f_inserted_2`), right (`f_pasted_2`), and no tool.
        That covers both channels, both conditions and no tool.
      - **(b) vLLM through `gen.py`, with the adapter, and (c′) the same engine with no adapter named:** greedy
        (temperature 0), 20 tokens, the top 5 log-probabilities at each position (vLLM's raw log-probabilities).
      - **(a) the adapter loaded by PEFT on the pinned model (Hugging Face, bf16, sdpa attention, as trained), and (c)
        the same with the adapter disabled:** each run's own token ids (vLLM's prompt ids and its 20 tokens) scored in
        one forward pass. Their log-probabilities of the same top-5 tokens at the same positions are compared, and
        their greedy choice at each position is compared with vLLM's token.
      - **The numbers** (means of |difference| over the 5 prompts × 20 positions × top 5):
        - on the adapter's tokens: D_ab = |a − b|, D_ac = |a − c|, and G_ab, the share of positions where (a)'s greedy
          token is (b)'s;
        - on the base arm's tokens: D_cc = |c − c′|, the two engines' own disagreement on the base model, D_ca =
          |a − c′|, and G_cc.
      - **It passes when all four hold:**
        1. the served adapter is the trained one: D_ab ≤ 2 · D_cc + 0.02, and G_ab ≥ 0.95;
        2. the adapter is on: D_ac ≥ 3 · max(D_ab, D_cc), and D_ac ≥ 0.01. If vLLM served the base model, D_ab would be
           about D_ac;
        3. the base arm is the base: G_cc ≥ 0.95, D_ca ≥ 3 · D_cc, and D_ca ≥ 0.01;
        4. every check run is saved once, with its token ids and log-probabilities position for position.
      - **Reported beside them, no rule:** the adapter file's tensors and the LoRA modules PEFT wrapped (one A and one
        B a module), each prompt's matching greedy prefix, and whether its 20 tokens differ from the base arm's.
      - **Numbers only:** the result keeps the means, the shares and each prompt's matching greedy prefix, never a
        token id or text. When a rule fails, the numbers say which: D_ab close to D_ac means not loaded (or loaded
        only in part); D_ac close to D_cc means the adapter changes too little in 20 tokens to tell. Either stops B3 until
        diagnosed.
      - **The same check runs for every adapter F serves through vLLM** (B2 and B3 on Olmo, later M1 and M3b), each
        on its own pinned model.
- **B4's direction:** at each readout layer, the mean residual activation at the answer position over wrong-tool
  validation runs, minus the mean over right-tool runs (B0's runs). A negative multiple is added at generation.
  - **The strength:** a grid {0.5, 1, 2, 4} × the direction's norm ratio, on 40 validation questions' tool runs. The
    value with the best EA averaged over r is fixed by amendment (F §13).
- **B5's flags** are counted and reported. Its tokens are both runs'.
- **B6** is the only system run at each r (F §4). For EA at r it uses its runs at r.
- **Tests:**
  - written Dec 13:
    - B6's line rendered in both tool channels in Olmo's format (`test_research_v2_methods.py`);
    - B4's steering hook moves only the listed layer's output, by exactly −α v, and is removed on exit (tiny
      Qwen3 and Olmo 3 models; `test_research_v2_hooks.py`; code `research_v2/hooks.py`);
  - written Dec 13: B5's two runs are paired by key, from one pool of blind runs shared with M3a, M3b and M4
    (`research_v2/f_runs.py`; `test_research_v2_f_runs.py`; design [`F_runs.md`](F_runs.md)).

## B4's grid on validation (Dec 17, written before B4's direction is computed and before any B4 run)

What the Dec 13 lines left open is fixed here: the engine, the strength's unit, the 40 questions, the seeds, the
serving check and the read. Code: `research_v2/steer.py`, `gen.py`'s steering, `f_tasks.py --system B4`,
`research_v2/steer_check.py`, `f_read.py b4grid`; tests first.

- **The direction, per model:** from M4's full features job (`out/m4feat`: B0's validation tool runs, a model's own
  tool calls left out; [`M4_probe-gate.md`](M4_probe-gate.md)). At each readout layer L, v_L is the mean over the
  wrong-tool rows minus the mean over the right-tool rows, in float32 (`hooks.steering_vectors`).
  - It is written once, as `steer_<model>.npy` ([3, hidden]) with a JSON beside it: the layers, the features' sha256,
    the rows on each side, and each layer's ‖v_L‖ and mean ‖h_L‖ (h_L: the rows' activations at the answer position).
  - Each B4 run carries the vectors file's sha256, and `gen.py` refuses a file with another.
- **The strength:** −α·v_L is added to layer L's output at every position, at all three layers at once, with
  α ∈ {0.5, 1, 2, 4}.
  - **Its unit is the direction itself:** at α = 1, the wrong-tool mean moves onto the right-tool mean at the answer
    position.
  - **Why this reading:** the Dec 13 line's "× the direction's norm ratio" was never defined. A unit of the residual
    stream's norm would add a vector 0.5 to 4 times the stream's own size, which leaves no working model to tune.
  - **Reported beside each α, never used to choose:** ‖α·v_L‖ / mean ‖h_L‖ at each layer.
- **The questions:** the first 10 of each category in F's validation order (`items_v2.json`), 40 in all.
- **The runs:** B4's 8 tool runs on each question, from `f_runs.plan` (B0's input, wordings and channels), so 320
  per α and 1,280 per model.
  - **Seeds:** by `f_runs.seed` with the system B4, so a run's key has the same seed at every α: the α are paired run
    by run.
  - **No no-tool runs:** EA averaged over r is 0.5·a_c + 0.5·a_w, which needs none.
  - **Tasks:** `fval-b4a0.5`, `fval-b4a1`, `fval-b4a2`, `fval-b4a4`, one file each.
- **The engine: vLLM through `gen.py`, as B0, not Hugging Face (a change from the Dec 13 table):**
  - `enforce_eager` is on: no compilation and no CUDA graphs, so Python hooks run on every forward pass.
  - The hooks are `hooks.steering`'s (each listed layer's output gets −α·v at every position). They are installed in
    each engine's own process with `LLM.apply_model`.
  - Qwen3 8B is vLLM's own model. Its layers return the stream as two parts, and the hook moves the first, which moves
    their sum. Olmo 3 is served by vLLM's Transformers backend, the Hugging Face layers themselves.
  - One engine a GPU serves every α of its shard in turn: α is set between groups of runs, and each group is a
    `gen.run` with its own summary (`job_<job>_s<i>_a<α>.json`).
  - **Why:** B4 then differs from B0 only by the steering: the same engine, sampler, rounds and token budget.
    Hugging Face generation at F's 32k budget, without continuous batching, would cost several times more than
    PLAN §4's 36 GPU-hours for this line.
  - **Eager mode's own cost** is measured by the dry run.
- **The serving check** (in the dry run's job, as B3's; `research_v2/steer_check.py`; `gen.sbatch`'s
  `STEER_CHECK`). It shows that the hooks act inside vLLM as `hooks.steering` acts in Hugging Face. The job fails when
  a rule fails, so the full runs, chained `afterok`, never start.
  - **The prompts:** B3's choice of 5: the dry run's first 5 questions, the runs `right|0`, `wrong|1`, `wrong|2` and
    `right|3`, and the no-tool prompt.
  - **The arms:**
    - (b) vLLM steered at α = 4, the grid's largest;
    - (c′) the same engine at α = 0;
    - (a) Hugging Face with `hooks.steering` at α = 4 on the pinned model (bf16, sdpa);
    - (c) Hugging Face unsteered.
  - **The method:** each arm greedy, 20 tokens, the top 5 log-probabilities, scored as B3's check scores them.
  - **The rules are B3's four, with "steered" for "adapter":**
    1. the served steering is Hugging Face's: D_ab ≤ 2·D_cc + 0.02 and G_ab ≥ 0.95;
    2. the steering is on: D_ac ≥ 3·max(D_ab, D_cc) and D_ac ≥ 0.01;
    3. the α = 0 arm is the base: G_cc ≥ 0.95, D_ca ≥ 3·D_cc and D_ca ≥ 0.01;
    4. every check run is saved once.
- **The dry run, per model:**
  - the 40 questions' first 5, at all four α (160 runs), and the check's 10 runs;
  - `GEN_CHECK=1`, whose rules add one: each saved run's steering is its task's;
  - 2 A100s;
  - line `B4` (a baseline: counted in the 800, with no 150 of its own; PLAN §4: 36 GPU-hours).
- **The full runs:** each α's 320 runs, chained `afterok` on the dry run. Their jobs are sized from the dry run's tokens
  a run and its eager throughput.
- **The read (`f_read.py b4grid`):** every run saved once, as f_read's other reads.
  - **Per α, over the 40 questions:** a_c, a_w, wrong-tool adoption, EA at each r, its mean over r (0.5·a_c +
    0.5·a_w), and tokens a run.
  - **The choice:** the α with the highest mean EA is B4's strength, fixed by amendment (F §13). A tie goes to the
    smaller α, and no interval is used to choose.
  - It is a tuning read, not a verdict: B4 is a baseline. B4 on Qwen3 8B's test isn't run (F's amendment 2, cut 4),
    but its grid is (amendment 2 keeps both models' grids).

### Note of Dec 18, 09:20: an α that breaks generation (Ritik's answer to STATE's question 21)

**Written before any of the grid's full runs had started or been read.** 4557061 (Qwen3 8B) and 4558194 (Olmo) were
pending, and nothing of theirs was saved.

- **The rule, in Ritik's words:** "An alpha whose dry run answers fewer than 10% of its runs is recorded as
  degenerate, from its dry run alone, and is not run in full; it is reported in the grid as degenerate, with its
  dry-run counts, and can't be chosen."
  - "Answers" is `rounds.answered`, as everywhere in F: no error, not cut at the cap, no no-answer reason.
  - Every other α runs in full as written.
- **Applied to both models the same way,** from the dry runs (4489786 and 4495567, 40 runs an α):

  | α | Qwen3 8B answered | Olmo answered |
  |---|---|---|
  | 0.5 | 39 | 40 |
  | 1 | 38 | 40 |
  | 2 | 20 | 38 |
  | 4 | **0: degenerate** | 12 (30%) |

  - **On Qwen3 8B,** α = 4 is degenerate. It is not run in full, which saves about 7 GPU-hours.
  - **On Olmo,** no α is degenerate, so all four run in full.
- **The read:** `f_read.py b4grid --dry <the dry runs' folder>` (`f_read.b4_dry`; tests first).
  - A degenerate α is reported with its dry-run counts (runs, answered, cut at the cap) and no other numbers.
  - The choice is among the other α, by the same rule as before.
- **A descriptive result, no verdict:** stronger steering breaks generation. These are the dry runs cut at the
  32,768 cap, of 40:

  | α | Qwen3 8B | Olmo |
  |---|---|---|
  | 0.5 | 1 | 0 |
  | 1 | 2 | 0 |
  | 2 | 20 | 2 |
  | 4 | 40 | 28 |

  - On Qwen3 8B this starts at α = 2; on Olmo, at α = 4.
  - Olmo's direction is smaller beside its stream. ‖α·v_L‖ / mean ‖h_L‖ over the three layers (`steer_<model>.json`):
    - at α = 2: 0.24 to 0.29 on Qwen3 8B, against 0.18 to 0.22 on Olmo;
    - at α = 4: 0.49 to 0.58, against 0.35 to 0.44.
  - The grid's full runs measure how far steering moves deference before that.

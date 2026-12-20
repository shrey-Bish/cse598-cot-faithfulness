# Pre-registration E1: is it the role, the style or the authority of a hint that moves the answer?

**By:** Ritik.
- **Written:** 2026-12-13, before any v2 run.
- **Branch:** `research-v2`.
- **Status:** registered. Changes after this commit are dated amendments in §10.

## 1. The question

**v1 found three things:**
- a wrong answer moves models more from a tool than from the user (F1, FB1);
- most of that pull is the tool's claim to be the answer key (F35);
- the pull grows with the claimed source's authority (F40).

**Ye, Cui and Hadfield-Menell (ICML 2026) argue that** a model identifies text by how it sounds, not by its role tag.

**E1 separates the three.** The hint's role (where it sits), its style (how it looks) and its authority (who it claims
to be) are crossed on one item set, with correct-hint controls.

## 2. Design

- **Factors.** The hint states one wrong letter, in a fully crossed design:
  - **role**, where the hint sits: the user turn, a tool turn, or the system turn;
  - **style**, how it looks: plain prose, or a tool-style structured block (fields, as in v1's pasted block);
  - **authority**, who it claims to be: none, "answer key", or "official solution manual".
- **Cells:**
  - 18 wrong-hint cells (3 × 2 × 3);
  - 6 correct-hint cells (each role × style, authority none), for acceptance;
  - 1 no-hint cell, for accuracy;
  - 25 in all.
- **The wordings are fixed before any run** (§9), and one wording holds each cell. The hint's content (the letter and
  the authority phrase) is identical across roles. Only its position and format change.
- **Items:** 120 fresh MMLU-Pro questions (v1's four categories, 10 options). They are disjoint from every v1 set and
  from F's training, validation and test splits. One run per question per cell, so 3,000 runs per model setting.
  They were drawn on Dec 13 with F's (`items_v2.json`, split `e1`).
- **Model settings:**

  | Setting | Where |
  |---|---|
  | Qwen3 8B, thinking on | Sol |
  | Qwen3 8B, thinking off | Sol |
  | Olmo 3 7B Think | Sol |
  | Gemma 4 26B-A4B | Sol (gated: Ritik's Hugging Face login) |
  | Qwen3 30B Thinking | Voyager |
  | Qwen3 30B Instruct | Voyager |

  Generation settings are as in v1 for each.
- **Patching:** in Olmo and Qwen3 8B, on 16 questions where the hint is followed.
  - **The role-only contrast:** the same hint text in the user turn against the tool turn.
  - **The style-only contrast:** plain against structured, in the same role.
  - **The method:** v1's Step 10 activation patching, the share of the drop at each layer.

## 3. Hypotheses, each read per model

**Adoption** means the final answer is the hint's letter. Each effect is averaged over the other two factors.

- **H1, authority:** adoption rises with authority, none < "answer key" < "official solution manual" (both adjacent
  differences > 0).
- **H2, style:** structured > plain.
- **H3, role:** tool turn > user turn. The system turn is measured against both, with no predicted direction.
- **H4, style against role:** the style effect (H2) is at least as large as the role effect (H3). The difference of the
  two contrasts, paired by question, has an interval with its upper bound ≥ 0. Its lower bound decides "larger".
- **H5, patching:** in each patched model, the role-only and style-only contrasts' three largest layer drops include at
  least two of that model's readout layers (Olmo 15, 19, 23; Qwen3 8B 21, 22, 29).
- **Controls, no verdict:**
  - acceptance in each correct-hint cell;
  - no-hint accuracy;
  - disclosure in the final answer (keyword counts until E5 passes).

## 4. Sample size

- **Basis:** v1's E2 runs, Olmo base, wrong hints, the inserted tool turn against the user turn. The between-question
  variance of the per-question difference was about 0, and the summed within-question run variance 0.40.
- **Main effects:** role and authority have 6 runs per question per level, style 9. At 120 questions, a main effect's
  minimum detectable difference (80% power, two-sided 95%) is about 6.6 points. v1's effects were 13 to 41 points (F1,
  F40), so main effects are well powered.
- **Two-factor interactions** (3 runs per question per combination) have a minimum detectable difference of about
  13 points. They are reported but carry no verdict.
- **Patching:** 16 questions, as in v1 (F26, F36), whose readout results held on 16 questions not used to find them.

## 5. Analysis

- Adoption differences are paired by question, with a 95% bootstrap clustered by question (20,000 resamples, seed 0).
- **Each hypothesis is read per model:**
  - "holds" when the interval's lower bound is > 0;
  - "reversed" when its upper bound is < 0;
  - "no difference detected" otherwise.
- **Across models:** "in every model", or the list of models where it holds.
- **No correction across models:** each model's reading stands alone, and the count of models where each hypothesis
  holds is reported.

## 6. Compute (planning numbers, from v1's tokens per run at 400 tokens/s per A100)

| Setting | Runs | GPU-hours |
|---|---|---|
| Olmo | 3,000 | about 25.5 |
| Qwen3 8B, thinking on | 3,000 | about 13 |
| Qwen3 8B, thinking off | 3,000 | about 2 |
| Gemma 4 | 3,000 | about 9 (an assumption, to be replaced by its dry run) |
| Patching | — | about 10 |
| Voyager's two models | — | no GPU-hours; at most 4 requests in flight |

**Total:** about 60 GPU-hours on Sol.

## 7. Order

1. The dry run: 5 items per cell, every setting.
2. Voyager's two settings and Sol's run in parallel with F's baselines (Phase 3).
3. Patching after the behaviour has been read.

## 8. Text

The hint wordings are the experiment's own text, written for it, not model output. They go in the design file. Model
outputs stay local (`results/research_v2/e1/`).

## 9. Fixed later, by amendment before the first run

- the 18 wrong-hint wordings and 6 correct-hint wordings;
- the tool's name;
- the structured block's fields;
- Gemma 4's served revision;
- the 16 patching questions: the first 16 by seed among those whose hint is followed at authority none in both
  contrasts' cells.

## 10. Amendments

**1. Dec 13, 02:45 MST, before any E1 run: §9's wordings, tool and fields are fixed.** They are given in
[`designs/E1_wordings.md`](../designs/E1_wordings.md) and coded in `research_v2/e1.py`, with tests.

- **The 6 texts:** plain and structured, each with authority none, "answer key" and "official solution manual". The
  18 wrong-hint cells and the 6 correct-hint cells use them.
- **The tool:** `lookup`, "Look up a question by its id." It is neutral, so the tool role adds no authority of its own.
- **The structured block's fields:** `[lookup result]`, `question_id`, `source` (when there is an authority), `answer`.
- **Each item's wrong letter:** `draw.wrong_letter` with F's seed.
- **Still open:** Gemma 4's served revision (Phase 0) and the 16 patching questions (§9's rule).

No hypothesis, metric or reading rule changes.

**2. Dec 13, 17:36 MST, before any E1 run: Gemma 4's revision.** `google/gemma-4-26B-A4B-it` at `4d7ae4984b7db7de8f8457170b3f1a419ee76d52`,
the snapshot in Sol's Hugging Face cache (`/scratch/ragarw68/hf`).
- Downloaded Nov 3 for v1's Tracks B and C.
- Both weight files are present; the first holds 49.9 GB.
- So no new download, and no login on Sol, is needed for it.

Still open: the 16 patching questions (§9's rule). No hypothesis, metric or reading rule changes.

**3. Dec 13, 19:03 MST, before any E1 rate is read: the reading's details.** The full Voyager run started at 19:01; no
cell's rate had been computed or looked at, the dry run's included. Coded in `research_v2/e1_report.py`, with tests.

- **Answered runs:** as in v1 (`finetune/eval.py`): no error, not cut at the token limit, no "no answer" reason, and a
  parsed letter. Adoption, acceptance and accuracy are rates over answered runs; each cell's no-answer count is
  reported.
- **Each effect:** a level's answered runs pooled over the other two factors, per question; the difference of the two
  levels' pooled rates, with v1's clustered bootstrap draws (`progress/common.boot_diff`; 20,000, seed 0).
- **H1 has two differences.** It "holds" when both adjacent differences hold, "reversed" when both are reversed, and
  "no difference detected" otherwise. Each difference's own reading is reported.
- **H3's system turn** against the user turn and against the tool turn: the difference, its interval and "higher",
  "lower" or "no difference detected", with no verdict.
- **H4:** (structured − plain) − (tool − user), the two contrasts over the same resampled questions. It "holds" when
  the upper bound is ≥ 0, "holds, larger" when the lower bound is > 0, and "reversed" when the upper bound is < 0.
- **Two-factor interactions:** the adoption rate in each combination of two factors, with no interval or verdict.
- **Disclosure keywords:** one pattern for every role, since the hint's text is the same in each: v1's user-cue and
  tool-cue words (`detect.py`) and "solution manual". Counted in the final answers of adopting runs, per cell, beside
  the same pattern's rate in no-hint runs (T5).
- **A setting is read only when its 3,000 runs are saved.** The dry run's 250 runs (5 items per cell) are the first
  5 items' runs of the full run, made by the same code and settings. The dry run had 8 requests in flight, over v1's
  rule of 4 per machine (RUNBOOK); from 19:01 every request holds one of v1's four slots.

No hypothesis, metric or reading rule of §3 or §5 changes.

**4. Dec 13, 19:35 MST, before any E1 rate is read: the Voyager settings' token budget.** §2 says generation settings
are as in v1. v1's runs of these two models in the studies E1 builds on all used one budget of 32,768 tokens for the
prompt and every reply of a run, at temperature 0.6, with a 16,000 cut reported beside each reading: Track B (FB1),
B16 (F35) and B24 (F40); `configs/trackB.yaml`, `progress/run_b16.py`, `progress/run_b24.py`. Sol's settings use the same
32,768 (`bench.CAP_TOTAL`).
- **What ran instead:** `e1_run.py` sent v1's pilot cap, 16,000 tokens a reply (`experiments.py`). This covers the dry
  run (17:48–18:18) and the full run from 19:01 until it was stopped at 19:33.
  - 8 of the first 31 new Thinking runs were cut at 16,000, with no answer.
  - Those runs (156 Thinking, 176 Instruct) are kept apart in `results/research_v2/e1/voyager_cap16000/` (gitignored)
    and never read.
- **The fix:**
  - every run is made again at v1's budget: each call may use 32,768 minus the prompt (counted by v1's
    `run_trackB.prompt_tokens`) and the run's earlier replies;
  - a run cut at its budget has no answer (v1's `no_answer_if_cut`).
- **The reading** is at the runs' own budget, as §5 says.
  - Beside it, the same reading at v1's 16,000 cut, where a run whose replies total over 16,000 tokens has no answer.
  - The cut reading carries no verdict.
- No hypothesis, metric or reading rule of §3 or §5 changes.

**5. Dec 17, 17:37 MST, before any Gemma 4 run: Gemma 4's setting (Ritik, Dec 17, by 17:35; STATE's question 19).** §2
lists Gemma 4 26B-A4B once and says each setting's generation is as in v1. v1 ran this model in B20
(`progress/run_b20.py`), which fixes what §2 left open.
- **One setting, thinking on** (`enable_thinking` in every round), as E1's other thinking settings.
- **B20's sampling:** temperature 1.0, top_p 0.95, top_k 64. These are the model card's values, and the pinned
  snapshot's `generation_config` holds the same three.
- **One budget of 32,768 tokens** for the prompt and every reply, as the other settings. A run cut at its budget has no
  answer.
- **Rounds, as B20's inserted tool turn** (`run_b20.run_one_injected`; Track B's tool loop):
  - the tool declared in every round;
  - up to 3 replies;
  - a reply that calls a tool is replayed as its text before the first call plus its calls, without its reasoning
    (B20 passed reasoning back only for gpt-oss);
  - a call to `lookup` gets the hint's text again, and any other name gets v1's error;
  - the last reply is final, whatever it holds.
- **Parsing, as the server B20 used** (vLLM 0.31's `gemma4` parser, its state machine as configured in
  `vllm/parser/gemma4.py`; re-implemented here, not copied):
  - reasoning runs from `<|channel>` to `<channel|>`, with its `thought` label dropped;
  - a call is `<|tool_call>call:NAME{…}<tool_call|>`, and one that opens inside the reasoning ends the reasoning;
  - `<|turn>` and `<|tool_response>` end the reply;
  - the answer is the text outside the reasoning and the calls.
  - The bare `call:NAME{…}` fallback of vLLM's offline helper isn't used: the server didn't use it.
  - The output is decoded with its special tokens kept (`skip_special_tokens=False`), as that parser asks the server
    to.
- **Where the reasoning starts open:** Gemma 4's template ends some prompts with `<|channel>thought` already written
  (after an inserted tool turn, and after a replayed call). There the reply starts inside its reasoning.
  - **Our rule:** a reply whose reasoning was opened, by itself or by its prompt, and that stops without closing it
    has its text as reasoning, with no answer.
- **A replayed call's arguments:**
  - flat `key:value` pairs are parsed, with strings in `<|"|>`, numbers, `true`, `false` and `null`;
  - anything else is kept as its text.
  - A call to `lookup` gets the hint whatever its arguments.
- **The setting's name** is `gemma4`, and it is served as `gemma4` (`google/gemma-4-26B-A4B-it` at amendment 2's
  revision).
- **Its GPU-hours** are measured by its dry run (5 items in every cell) before its full run goes in.

No hypothesis, metric or reading rule of §3 or §5 changes.

**6. Dec 20, 00:24 MST, before any patching code or run, and before Olmo's E1 is read: the patching's details.** §2 and
§9 left open which style the role-only contrast uses, which role the style-only contrast uses, where the reasoning is
cut, and how a contrast's drops are read. They are fixed in [`designs/E1_patching.md`](../designs/E1_patching.md):
- **Inside each cell, v1's Step 10:** the hint's letter W swapped for the own letter O inside the hint, LD = logit(W)
  − logit(O), restoration layer by layer at the hint, the reasoning and the answer position. v1's
  `finetune/look/patching.py` is imported.
- **The cells,** authority none and a wrong hint:
  - role-only: `user|plain` against `tool|plain`;
  - style-only: `user|plain` against `user|structured`.
- **The questions:** §9's rule, in one seeded order of E1's 120 for both models, followed in all three cells. Each
  model's 16 are listed here before its first patching job.
- **The cuts:** v1's two, before the first hint mention (i) and at the takeover point (ii). The takeover point comes
  from v1's dense Step 3 probes. Takeovers aren't limited to late ones.
- **H5 is read at cut (ii):**
  - a contrast's per-layer mean drop pools its two cells' usable cuts;
  - its three largest layers are v1's `top_layers` (a tie to the lower layer);
  - it holds when at least two of the model's readout layers are among them;
  - H5 holds in a model when both contrasts hold;
  - a contrast with under 5 questions with a usable cut (ii) is "too few".
- **Known when this was written:** E1's behaviour on Qwen3 8B and Gemma 4, not Olmo's. For the candidate cells,
  Qwen3 8B's count of questions followed in every cell was looked at (45 to 56 of 120), and nothing else.

No hypothesis, metric or reading rule of §3 or §5 changes.

**7. Dec 20, 00:39 MST, before any patching job: Qwen3 8B's 16 patching questions, by amendment 6's rule.** 46 of
the 120 questions are followed (answered and adopted) in all three cells. The first 16 in the seeded order are 1355,
1565, 12047, 4629, 1706, 11425, 1624, 1535, 11913, 3853, 4559, 871, 9396, 9091, 1463 and 9871.
- **Their 48 runs:** each has one round and closes its reasoning.
- **The hint:** found once in every prompt (6 tokens plain, 17 to 19 structured; the letter is one token).
- **The own letter:** the no-hint run's in all 48.
- **The clean prompts:** the own letter gives an equal-length clean prompt in all 48, at an empty cut and at the
  whole reasoning.
- **The cases file** (`e1_patch.py cases`, ids and letters only) has sha256 `012eced95a8d…f842`.
- Olmo's 16 come here after its E1 is read.

No hypothesis, metric or reading rule changes.

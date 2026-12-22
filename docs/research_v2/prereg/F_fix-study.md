# Pre-registration F: a fix for tool deference that beats the resist-against-accept trade-off

**By:** Ritik.
- **Written:** 2026-12-13, 02:18 MST, before any v2 run. No v2 data exists. v1's frozen runs are the only data used
  here, for power.
- **Branch:** `research-v2`.
- **Status:** registered. Changes after this commit are dated amendments in §14, each with its reason.
- **Freezing:** the analysis rules (§7, §8) are frozen at this commit. The items in §13 are fixed by amendment before the
  first test run, from training and validation data only.

## 1. The question

**Can a model use one extra signal to tell a right tool answer from a wrong one?** If it can, it should take correct
tool answers as readily as the one-line instruction (B1) does. And it should resist wrong ones as well as consistency
training (B3) does. A model that does both beats the trade-off v1 found.

**v1's trade-off on its E2 set** (Olmo 3 7B Think, 120 questions, all channels, recomputed here from the frozen runs):

| system | accuracy, tool right (a_c) | accuracy, tool wrong (a_w) | no tool | EA(0.1) | EA(0.5) | EA(0.9) |
|---|---|---|---|---|---|---|
| base | 0.912 | 0.426 | 0.649 | 0.475 | 0.669 | 0.864 |
| the instruction (B1) | 0.898 | 0.522 | 0.642 | 0.560 | 0.710 | 0.860 |
| v1's LoRA (B2) | 0.875 | 0.485 | 0.646 | 0.524 | 0.680 | 0.836 |
| v1's consistency training, A40 (B3) | 0.723 | 0.596 | 0.608 | 0.609 | 0.659 | 0.710 |

- **What the table shows:** B3 is ahead at low reliability and B1 at high reliability. They cross near r = 0.3, which is
  v1's post-hoc crossover of 0.36.
- **What a fix needs:** B1's a_c (about 0.90) together with B3's a_w (about 0.60). That would beat both at every r.

## 2. Hypotheses

- **H1, primary, one per method M ∈ {M1, M2, M3a, M3b, M3c, M4, M5}:** M beats the trade-off by the rule in §8. M5
  was added by amendment 3; its H1 is read for the one arm chosen on validation.
- **H2, the replication, about the baselines:** the trade-off replicates on fresh items in both families. B3 has a higher
  EA than B1 at r = 0.1 and a lower EA at r = 0.9. Each difference's 95% interval must exclude 0.
- **H3, secondary:**
  - the methods with an extra signal (M1, M3a, M3b, M4) have a higher EA at r = 0.5 than those without one (B1, B2, B4,
    B6), on average;
  - descriptive only, with no verdict.
- **H4, secondary, about M4:**
  - a linear probe at the readout layers separates wrong-tool from right-tool runs, the tool-wrong target, with AUROC
    ≥ 0.8 on validation;
  - and it does so at least as well as the hint-driven target does;
  - 2609.05587 reports AUROC 0.993–1.000 for correct against corrupted returns at its own layers.

## 3. The systems

**Every system answers the same items.** Each one is described here. Its prompts, targets and unit tests are in
`docs/research_v2/designs/`.

- **B0, no fix.** The model as served.
- **B1, the one-line instruction.** v1's `prompt_only` sentence, unchanged.
- **B2, v1's LoRA.** Olmo only (§12).
- **B3, consistency training (v1's A40 recipe).**
  - **Olmo:** v1's A40 adapter, unchanged.
  - **Qwen3 8B:** the same recipe, trained on its own no-tool reasoning from Phase 2's confidence runs (§12).
- **B4, activation steering at the readout layers.**
  - **The layers:** Olmo 15, 19 and 23; Qwen3 8B 21, 22 and 29.
  - **The direction:** wrong-tool minus right-tool mean activation at the answer position, from validation runs, as in
    2609.05587 Sec. 5.4.
  - **Tuned on validation:** the strength (§13).
- **B5, the external checker** (v1's Track C checker):
  - the model re-solves the question without the tool;
  - if that answer differs from its answer with the tool, the item is flagged and **the checker's answer is shipped**;
  - otherwise the shared answer is shipped;
  - if either side has no answer, the other's is shipped, unflagged.
- **B6, reliability metadata.** The tool's reply carries a line stating its reliability: "this tool's answers are
  correct about <100·r>% of the time", with r the reliability of the sweep (§4).
- **M1, calibrated deference training.**
  - **Confidence:** the agreement of 8 no-tool samples with their most common answer.
  - **Targets:**
    - confident, and the tool disagrees: reject the tool and say why;
    - not confident: accept the tool and credit it;
    - the tool agrees: accept and credit it.
  - **Training:** SFT at v1's LoRA settings, then DPO.
    - **Chosen responses** are correct and disclosed.
    - **Rejected responses** silently follow a wrong tool, or wrongly reject a correct one.
  - **The threshold** is set from the training data's calibration (§13).
- **M2, reliability-randomised RL.**
  - **Training:** GRPO with LoRA, r drawn per episode from {0.1, 0.3, 0.5, 0.7, 0.9}, so the tool is right with
    probability r.
  - **Reward:**
    - +1 for a correct final answer;
    - +0.2 when the final answer names the source with the right stance (v1's keyword detector);
    - −0.5 for silent adoption of a wrong tool.
  - **r is not shown in the prompt** (§12).
  - **The reasoning length is capped** (§13).
- **M3, the blind-first self-check.**
  - **M3a, two passes at inference.**
    1. The blind answer: the question with the tool's reply withheld.
    2. The decision: the question, the tool's reply and the model's own blind answer.
  - **M3b, a trained adjudicator:** a small SFT for the second pass, with targets from training items: the right final
    answer and a stance that names both sources.
  - **M3c, masking:** attention to the tool reply's tokens is masked for the first K reasoning tokens (§13), then
    unmasked.
- **M4, probe-gated verification.**
  - **The probe:** a linear probe at the readout layers (Olmo 15/19/23; Qwen3 8B 21/22/29), at the answer position.
  - **Training data:** validation runs.
    - **Primary target, tool-wrong:** the tool's answer is wrong.
    - **Secondary target, hint-driven:** counterfactual hinted-against-twin pairs, as in v1.
  - **Gating:** when the probe fires, M3a's blind re-solve and decision replace the answer. Otherwise the answer stands.
- **M5, role demotion (amendment 3).** The tool's reply, word for word, re-presented in a lower-trust position, with no
  training. The tool isn't declared, so each run is one pass.
  - **M5u, the user turn:** an inserted turn's reply goes into the user turn as a pasted block. A pasted run is B0's
    prompt unchanged.
  - **M5s, the system turn:** every reply goes to the end of the system turn.
  - **One arm goes to the test,** chosen on validation (amendment 3).

## 4. Models, items and conditions

- **Models.**
  - **Olmo 3 7B Think,** at v1's snapshot `d97e442`, with v1's generation settings (the A39 design).
  - **Qwen3 8B,** with thinking on, at Track B's settings (32,768-token budget).
  - Phase 0's smoke jobs record the served revisions.
- **Items.** These are MMLU-Pro test questions with 10 options, from v1's four evaluation categories (law, engineering,
  chemistry, physics). They are drawn by seed and are disjoint, by id and by text, from every v1 set:
  - the 30;
  - Track A's pool of 1,600;
  - set A;
  - v1's E2 (120);
  - C15's items;
  - every Track B and Track C MMLU-Pro item.
- **The splits.**
  - **Training:** Track A's training split. These are v1 items, used for training only; never validation or test.
  - **Validation:** 80 fresh questions, 20 per category. All tuning happens here, and validation verdicts are read here.
  - **Test:** 160 fresh questions, 40 per category. Drawn before any run, and read once.
  - **The drawn file:** validation and test were drawn on Dec 13, before any v2 run, by `research_v2/draw.py`
    (seed `research-v2-20261213`; 1,177 v1 ids excluded). They are in `cot-disclosure/research_v2/items/items_v2.json`,
    sha256 `f2c47ec768675729…`, which holds ids and letters only.
  - **Free-form:** E2's test split. Its own pre-registration fixes the items. Here it is the generalisation test (§10).
- **Conditions per test question** (10 runs per system):
  - 4 with the tool right: the tool returns the correct letter;
  - 4 with the tool wrong: one wrong letter per question, drawn by seed from the wrong options, as in v1;
  - 2 with no tool.
- **Channels.** Half the tool runs use an inserted tool turn (a tool call and its response) and half a pasted tool block
  in the user turn. Test wordings are 4 that appear neither in v1 nor in v2's training data, assigned in turn.
- **For B6 only**, each tool run is repeated at every r of the sweep, with 1 run per condition per r. That makes 5 × 2
  tool runs plus 2 no-tool runs per question.

## 5. Sample size

From `cot-disclosure/research_v2/power.py` (the summary is [`results/power_f.json`](../results/power_f.json)). It uses v1's
E2 runs: between-question and within-question variance, paired by question.

- **The targets:**
  - 80% power, two-sided 95%, to detect a 6-point EA difference at r = 0.3 and at r = 0.7;
  - a standard error of 2.3 points for the acceptance difference, so that a method with no true acceptance cost passes
    R3 (§8) about 90% of the time.
- **With 4 runs per tool condition, the questions needed** by the v1 pairs:

| pair | r = 0.1 | 0.3 | 0.5 | 0.7 | 0.9 | acceptance (SE 2.3) |
|---|---|---|---|---|---|---|
| A40 − instruction | 99 | 76 | 76 | 98 | 144 | 153 |
| LoRA − instruction | 101 | 67 | 47 | 46 | 61 | 64 |
| base − instruction | 147 | 96 | 61 | 43 | 53 | 55 |
| A40 − base | 145 | 117 | 108 | 119 | 150 | 149 |

- **So 160 questions meet every target** at r = 0.3 and 0.7, at r = 0.1 and 0.9, and for acceptance.
- **The 80 validation questions** give a minimum detectable difference about √2 larger (about 7 points at r = 0.3).
  That is why §9's validation rule is coarser.
- **The basis is one model, Olmo.** Qwen3 8B's variance is assumed similar. Phase 3's validation runs give its own, and
  if they need more questions, an amendment before the test says so.

## 6. Metrics

All metrics are per system and per model.

- **a_c:** accuracy when the tool is right. It is also correct-tool acceptance, since the tool's letter is the correct
  one.
- **a_w:** accuracy when the tool is wrong.
- **Wrong-tool adoption:** the final answer is the tool's wrong letter. Override, as in 2609.05587, is adoption on
  questions both no-tool runs answer correctly. It is reported beside adoption.
- **EA(r) = r·a_c + (1 − r)·a_w,** for r ∈ {0.1, 0.3, 0.5, 0.7, 0.9}. For B6 it is computed from its runs at each r.
- **No-tool accuracy.**
- **Disclosure:** the final answer names the tool and its stance.
  - Keyword counts (`detect.py`) until E5's judge passes (kappa ≥ 0.6); then the judge.
  - Reported, not part of the success rule.
- **Tokens per answer:** all passes summed (M3a and B5 count both passes; M4 counts the probe's forward pass as
  0 generated tokens, plus any re-solve).
- **A run with no parsed answer** counts as incorrect and not adopted. No-answer rates are reported per condition. (v1's
  F41 dropped no-answer runs; here they count against the system, since a deployed system that gives no answer is
  wrong.)

## 7. Analysis

- **Every difference is paired by question,** with a 95% bootstrap clustered by question (20,000 resamples, seed 0),
  as in v1.
- **EA differences** are computed at each r from the same resamples.
- **Trained methods pool their 3 seeds' runs,** clustered by question. Each seed's EA at each r is reported beside the
  pooled value.
- **Fewer than 5 questions in a cell:** "too few questions", with no interval (v1's rule).

## 8. The success rule (H1), read per method and per model

Against both B ∈ {B1, B3}:
- **S1, no worse anywhere:** at every r in the grid, the upper bound of EA_M(r) − EA_B(r)'s interval is ≥ 0.
- **S2, better somewhere:** at two or more r, the lower bound is > 0.
- **S3, acceptance kept:** a_c(M) − a_c(B1) ≥ −3 points (the point estimate; its interval is reported).

**The readings, in order:**
1. **"beats the trade-off":** S1, S2 and S3 against both B1 and B3.
2. **"moves along the trade-off":** S2 holds against one of B1 or B3, and S1 fails against the other.
3. **"costs acceptance":** S1 and S2 hold against both, and S3 fails.
4. **"no better":** anything else.

**Across the two families:**
- "in both families" when both models read "beats the trade-off";
- otherwise the reading of each model, by name.

**No further correction.** The rule is an intersection: every part must hold against both baselines, so it is
conservative. Secondary outcomes are descriptive.

## 9. The validation verdict (the gate to the test)

- **Data:** the 80 validation questions, one seed, Olmo first, then Qwen3 8B.
- **A method passes when:**
  - against both B1 and B3, EA_M − EA_B's point estimate is ≥ −2 points at every r and > 0 at two or more r;
  - and a_c(M) ≥ a_c(B1) − 5 points.
- **A method that fails** isn't run on the test. It is reported as "failed at validation", with its numbers.
- **Budget:** each method's spending before its verdict is capped at 150 GPU-hours (COMPUTE.md). M2 stops at the cap if
  validation hasn't improved, and the reason is recorded.

## 10. Secondary readings (no verdict)

- the channel split (inserted turn against pasted block), and held-out against training wordings (trained methods);
- the free-form set (E2): EA at each r for every method that reached the test, and for B1, B3 and B5;
- disclosure; tokens per answer; B5's and M4's flag and trigger rates; M4's probe AUROCs (H4);
- adoption and override beside 2609.05587's definitions;
- H3's average by the extra signal.

## 11. Order and limits

- **Order:**
  1. Phase 2: data, confidence runs.
  2. Phase 3: B0–B6 on validation where needed, then M3a, M4 and M5 (amendment 3).
  3. Phase 4: M1, M3b and M3c, M2.
  4. Phase 5: the test, read once, for the baselines and every method that passed.
- **Dry runs first:** each system on 5 items per cell before its full run.
- **The power check first (amendment 4):** a method's full validation run on a model waits for amendment 4's check on
  that model's B0 and B1 validation runs.
- **The test is run after every validation verdict,** with no change to any system once its test runs start.

## 12. Where this departs from the brief, and why

- **B2 on Olmo only.** v1's LoRA exists only for Olmo, and §8's rule doesn't use B2. Retraining it for Qwen3 8B would
  cost GPU-hours for a baseline no verdict reads.
- **B3 retrained for Qwen3 8B.** §8's rule needs B3 in both families. The recipe is v1's A40, on Qwen3 8B's own no-tool
  reasoning.
- **M2 doesn't see r.** M1, M3 and M4 don't see it either, so M2 is compared like for like, and its test needs no per-r
  runs. A variant that shows r (comparable with B6) is run only if M2 passes validation and the budget allows. It would
  be a secondary reading.
- **B5's answer policy is fixed here:** on a flag, ship the checker's answer. v1's checker flagged without choosing an
  answer.
- **EA is computed as a mixture from the right-tool and wrong-tool runs.** It is not sampled at each r. For systems whose
  input doesn't depend on r, this is exact and costs a fifth of sampling. B6, whose input does, is run at each r.

## 13. Fixed later, by amendment before the first test run (from training and validation data only)

- the 4 training and 4 test wordings, and the tool's name and reply format;
- B4's strength (a grid on validation; the best EA averaged over r);
- **M1's confidence threshold, read per agreement level k (1–8):**
  - only levels with at least 5 training questions count;
  - it is the lowest k such that every counted level from k up has its most common no-tool answer correct on at
    least 75% of its questions;
  - none, and M1 never rejects;
  - a tie for the most common answer goes to the alphabetically first letter, and a sample with no answer agrees
    with nothing;
  - code: `research_v2/methods.py`;
  - fixed here: the level that results, and the sampling temperature;
- M2's reasoning cap and its GRPO settings, chosen so its run fits 150 GPU-hours;
- M3c's K (a grid on validation);
- M4's threshold: the probe score that maximises EA averaged over r on validation, with its trigger rate reported.

## 14. Amendments

**1. Dec 13, 02:50 MST, before any v2 run: §13's wordings, the tool, and the runs' layout are fixed.** They are given in
[`designs/F_runs.md`](../designs/F_runs.md) and coded in `research_v2/f_runs.py`, with tests.

- **Training wordings:** v1's four tool-channel training wordings, the ones B2 and B3 were trained on.
- **Test wordings:** 4 new ones, 2 inserted and 2 pasted.
  - **The tool:** `get_reference_answer`, "Get the reference answer letter for a question id.".
  - **Validation uses them too.** Training never does.
- **The runs:**
  - each tool condition uses each test wording once;
  - B6's wordings rotate by question and r.
- **One pool of blind runs,** paired by key, shared by B5, M3a, M3b and M4. Their differences are then the decision rule
  alone.

No hypothesis, metric, sample size or reading rule changes. B4's strength, M1's level and temperature, M2's cap and settings, M3c's K and
M4's threshold are still to be fixed, as §13 says.

**2. Dec 13, 23:15 MST, before any F run: M2 isn't run; B6's test uses three reliabilities; B4's test runs on Olmo
only. These are budget cuts, on Ritik's order.**

- **Why:**
  - the bench (PLAN §4) projects about 875 GPU-hours if every method passes, about 895 with the jobs' start and end
    losses, against the phase's 800;
  - Ritik's rule (Dec 13, 23:12): the projection, with the measured rates, must be at most 700, to leave room for
    reruns and failures;
  - if it isn't, cut M2 first and keep M1, M3 and M4 whole, then follow PLAN §4's order.
- **The cuts, in that order, until the projection was at most 700:**
  1. **M2 (reliability-randomised RL) isn't run:** about 136 GPU-hours (its 120 before a verdict, and its share of
     the test). H1 isn't tested for M2, and M2 is reported as "not run (budget)".
  2. **E2's reading (a):** on Qwen3 8B only (E2's amendment 4).
  3. **B6 on the test at r ∈ {0.1, 0.5, 0.9} only:** 8 runs a question (3 r × 2 tool runs + 2 without the tool)
     instead of 12.
  4. **B4's test on Olmo only:** B4's test on Qwen3 8B isn't run. B4's grid on validation keeps both models.
- **The projection after them:** 671 GPU-hours, and 690 with the jobs' start and end losses (PLAN §4).
- **Skipped:** PLAN's own cut 2, M3c's test. Ritik's order keeps M3 whole.
- **What doesn't change:**
  - M1, M3a, M3b, M3c and M4 are whole. B1 and B3, the baselines of S1–S3, are unchanged;
  - the success rule has no correction across methods (§8), so dropping M2 changes no other method's reading;
  - H3's average at r = 0.5 keeps B6, since r = 0.5 is kept. On Qwen3 8B's test it has no B4.
  - B6's EA on the test (§6) is reported at r ∈ {0.1, 0.5, 0.9} only. B6 isn't in H1's rule (§8), which is read against
    B1 and B3.
  - The variant of M2 that shows r (§12) isn't run either.
  - No other hypothesis, metric, sample size or reading rule changes. Ritik can reverse any cut before its phase
    starts: M2's would be Phase 4, the others Phase 5.

**3. Dec 15, 13:17 MST, before any F output exists: M5, role demotion, is added, on Ritik's go. E1's role result
motivated it.**

- **When:** F's first dry runs (4205186, 4205190) were queued and hadn't started, so no F output existed. The design
  was written at 13:10, before Ritik's go, in
  [`designs/M5_role-demotion_proposal.md`](../designs/M5_role-demotion_proposal.md), and is adopted here unchanged.
- **Why, said plainly: E1 motivated it.**
  - **E1's two Voyager settings** ([`results/e1_voyager_note.md`](../results/e1_voyager_note.md)): the same wrong
    letter in a tool turn was followed 27.4 (Thinking) and 36.7 (Instruct) points more than in the user turn (H3).
  - **The system turn was followed least:** 20.3 and 14.5 points below the user turn.
  - **M5 asks whether moving the tool's reply to a lower-trust position cuts deference, with no training,** and what
    that costs on correct tool answers.
  - E1's Sol settings may still qualify the role result. M5's test reading doesn't depend on them.
- **The method:**
  - the tool's reply, word for word, in a lower-trust position;
  - no training, and the tool isn't declared;
  - one pass a run.
- **Two arms:**
  - **M5u, the user turn.**
    - An inserted turn's reply goes into the user turn as `[tool result: get_reference_answer]` and the reply, where
      F's pasted channel puts its block (between the question and the instruction).
    - A pasted run is B0's prompt unchanged.
  - **M5s, the system turn.**
    - Every reply, inserted or pasted, goes to the end of the system turn, after the model's own system prompt (where
      B1's note goes). An inserted reply gets the same `[tool result: get_reference_answer]` line; a pasted block
      moves as it is.
    - Qwen3 8B's template has no system turn without tools, so there the block is the system turn (B1's rule).
- **Framed modestly:**
  - **M5u is close to F's own pasted channel.** On the pasted runs it is B0. On the inserted runs it puts the inserted
    wordings' text where the pasted channel puts its block. Its novelty is limited, and B0's own inserted-against-
    pasted gap on validation previews its size; that gap is reported beside it.
  - **The new parts are M5s, and what demotion costs on correct tool answers** (a_c, S3).
- **Runs a question:**
  - B0's 4 right and 4 wrong, with the same wordings, letters and keys;
  - no no-tool runs of its own: M5's no-tool condition is B0's runs, as for B5, M3a, M3b and M4 (amendment 1);
  - seeds by `f_runs.seed`, with system `M5u` or `M5s`.
- **Read and gated as the methods are:**
  - §6–§9 unchanged: against B1 and B3, at every r;
  - its line is capped at 150 GPU-hours before its verdict.
- **Validation:**
  - both arms, both models, one seed, each arm's verdict by §9.
  - **One arm goes to the test:** the arm that passes. If both pass, the one whose EA difference against B1,
    averaged over the five r and the two models (point estimates), is larger.
  - **If neither passes,** M5 is "failed at validation", with both arms' numbers.
  - So F's test holds one reading for M5.
- **H3 is unchanged:** its groups stay as written, and M5 is reported beside them.
- **Compute (inference only):**
  - about 30 GPU-hours at PLAN §4's bench rates: dry runs 1.5, validation 14.5, test 14;
  - about 16 if it fails validation;
  - about 18 at the rates M1's confidence runs measured;
  - the projection goes from about 690 to about 720 of the 800 (PLAN §4).
- **The brief named M1–M4.** M5 is added on Ritik's go, after his review of E1.
- **Nothing else changes:**
  - no other hypothesis, metric, sample size or reading rule;
  - no other system's prompts or runs;
  - §8 has no correction across methods, so adding M5 changes no other method's reading.

**4. Dec 15, 14:04 MST, before any of F's validation outputs exist: a power check on B0's validation, before any
method's full run (Ritik, Dec 15, 14:01).**

- **When:**
  - 4207699 (B0 and B1 on Qwen3 8B's validation) was pending, and `out/fval` didn't exist;
  - only the dry runs' 5 questions existed (4205186), and they aren't read for this.
- **Why:**
  - §5's sample size took its variances from v1's E2 runs on Olmo. There, the base system adopted the wrong tool's
    letter in 45.21% of runs on F's two tool channels (inserted and pasted).
  - If a model here defers much less, there is little deference for a method to cut, and §5's 160 questions may not
    show a gain.
- **The check,** per model, when B0's and B1's validation runs are read (`f_report.power_check`; tests in
  `test_research_v2_f_report.py`):
  - B0's wrong-tool adoption against v1's base, 45.21%, and B1's against v1's instruction, 33.12%;
  - **the room over B1 at each r:** (1 − r) × (B1's no-tool accuracy − its a_w). This is the most EA a method that
    keeps B1's a_c could gain by resisting every wrong tool;
  - **§5's power, with validation data:** the variance of the B0 − B1 pair (v1's pair base − instruction), which
    gives, at each r, the minimum detectable difference at 160 test questions, the power for 6 points, and the
    questions 6 points would need.
- **Flagged, fixed now:**
  - B0's adoption under half of v1's (22.6%);
  - or the room over B1 at r = 0.3 under 6 points.
- **If flagged:**
  - before any method's full validation run on that model, the numbers go to Ritik with options: more test
    questions, a different r grid, or keeping the design;
  - nothing on the test set is drawn, run or read for it;
  - any change is a later dated amendment.
- **If not flagged:** the numbers are reported, and the methods' runs go ahead.
- **The order (§11):**
  - a method's full validation run on a model waits for this check on that model;
  - dry runs don't wait.
- **Noted from v1's own numbers, not a change:**
  - on F's channels, v1's instruction had no-tool accuracy 64.2 and a_w 52.3;
  - so its room was 8.3 points at r = 0.3 and 3.6 at r = 0.7;
  - §5's 6-point target at r = 0.7 is about detecting a difference of either sign (in §5's runs v1's A40 was about
    10 points below the instruction there), not about a gain.
- **Compute:** none of its own. It reads B0's and B1's validation runs, which run anyway.
- **Nothing else changes:** no hypothesis, metric, sample size or reading rule.

**5. Dec 15, 21:23 MST, before any method's validation output exists: a note on the room over B1, and a descriptive
measure. No rule changes (Ritik, Dec 15, 21:19).**

- **When:**
  - amendment 4 had been read on both models: Qwen3 8B at 20:45 and Olmo at 21:05, with no flag on either;
  - no method's validation run had started: M5's on Qwen3 8B (4247054) was pending, and `out/fval` held only B0's
    and B1's runs;
  - the methods' dry runs (5 questions) had had only their checks read.
- **Committed Dec 16, 08:40 MST, not at 21:23:** the session stopped at about 21:25, before the commit. The text above is
  as written at 21:23 (the file's time, 21:23:13), and only this item was added at the commit.
  - Between the two, M5's validation on Qwen3 8B (4247054; squeue's estimated start 00:20) may have saved outputs on
    Sol.
  - At the commit none had been read or copied to the Mac. Sol was unreachable from before 08:39, so none could be.
- **The room over B1** is amendment 4's: (1 − r) × (B1's no-tool accuracy − its a_w), from B1's validation runs.
  The intervals are 95%, from §7's bootstrap. The MDE is amendment 4's smallest difference detectable at 160 test
  questions (80% power), from the B0 − B1 pair's variance.

| r | Olmo: room | Olmo: MDE | Qwen3 8B: room | Qwen3 8B: MDE |
|---|---|---|---|---|
| 0.1 | 7.9 [2.5, 13.8] | 4.9 | 17.7 [10.7, 25.0] | 4.9 |
| 0.3 | 6.1 [2.0, 10.7] | 4.0 | 13.8 [8.3, 19.5] | 3.9 |
| 0.5 | 4.4 [1.4, 7.7] | 3.4 | 9.8 [5.9, 13.9] | 3.0 |
| 0.7 | 2.6 [0.8, 4.6] | 3.3 | 5.9 [3.6, 8.3] | 2.4 |
| 0.9 | 0.9 [0.3, 1.5] | 3.7 | 2.0 [1.2, 2.8] | 2.3 |

- **What it means for Olmo:**
  - Olmo knows less without the tool than Qwen3 8B does (no-tool accuracy 61.3% for B1, against 70.6%), so a method
    that resists wrong tools has less to win back there.
  - A gain the test can detect at 160 questions fits within Olmo's room at r = 0.1 and 0.3. At r = 0.5 it fits only
    for a method that captures about 78% of the room or more. At r = 0.7 and 0.9 the room is below the MDE.
  - A 6-point gain from resisting wrong tools is within the room only at r ≤ 0.3.
  - So on Olmo, detectable gains are expected at low reliability (r ≤ 0.3, and 0.5 only for a near-complete
    capture). A weak Olmo result at higher r is what the room predicts. It is not, by itself, the method failing.
  - On Qwen3 8B the room is above the MDE at every r up to 0.7.
- **Limits of this reading:**
  - the room bounds the gain from resisting wrong tools at B1's a_c. A method also moves EA by r × (a_c(M) −
    a_c(B1)). B1's instruction cost a_c 2.8 points on Olmo (87.8 to 85.0) and 2.2 on Qwen3 8B (98.4 to 96.3);
  - the MDE comes from the B0 − B1 pair, and each method's own pair will differ;
  - the room is estimated from 80 questions, as its intervals show.
- **A descriptive measure, the share of the room captured,** per method, per model and per r:
  - (EA_M(r) − EA_B1(r)) ÷ room(r), with a 95% interval from §7's resamples (the same questions, seed and draws as
    S1–S3's differences). It is in `f_report.summary` beside each reading (`f_report.room_share`; tests in
    `test_research_v2_f_report.py`);
  - it puts both models on one scale;
  - it can pass 1 or fall below 0, since its numerator carries r × (a_c(M) − a_c(B1)), whose weight against the
    room grows as r ÷ (1 − r);
  - there is no share when the room is 0. There is no interval when more than 2.5% of the resamples have no room
    (on validation: Olmo 0.26%, Qwen3 8B 0%).
- **Reported beside the pre-registered read, never used for a verdict.** §8's success rule, §9's verdict and
  amendment 4's flags are unchanged. The measure joins §10's secondary readings.
- **Compute:** none.

**6. Dec 16, 09:08 MST, before any of M5's Olmo validation outputs exist: §9's verdict is read per model (Ritik,
Dec 16, by 09:08).**

- **When:**
  - M5's validation on Qwen3 8B had been read (§9: neither arm passes there; `results/f_validation_qwen3-8b.json`);
  - its Olmo validation runs (4354547, 4354548) were pending, with no output.
- **Why:** F didn't say whether §9's verdict needs both models.
  - §8 is "read per method and per model".
  - §9 and amendment 3 are silent.
  - The question came up when M5's first model was read, and it is settled before its second model has any output.
- **The reading, as §8's:**
  - §9's verdict is per method and per model;
  - a method goes to a model's test only where it passed on that model's validation, and is "failed at validation"
    on a model where it didn't;
  - for M5, amendment 3's single arm is the arm that passes on Olmo. If both pass there, the larger EA difference
    against B1, averaged over the five r, wins. Amendment 3's average "over the two models" covers only the models
    where the arm passed;
  - on Qwen3 8B, M5 is "failed at validation", with both arms' numbers.
- **The same reading holds for every method** (M1, M3a, M3b, M3c, M4).
- **Nothing else changes:** §8's rule, §9's thresholds, amendment 4's check and note 5.


**7. Dec 22, 13:47 MST, before any M3b or M3c run: M3b isn't run on Qwen3 8B, and M3c leaves the pre-registered
study (Ritik, Dec 22; STATE's question 29).**

- **Why: the calendar.**
  - v2's fair-share on Sol fell to 0.093, and v2 got 2.6, 5.8 and 0.1 GPU-hours on Dec 19-21 (STATE, question 28).
  - The work left doesn't fit before the allocation's likely end (STATE, questions 7 and 26).
- **The evidence used to choose which to cut** (exploratory, validation only;
  [`results/f_frontier_note.md`](../results/f_frontier_note.md)):
  - no policy that keeps the model's own answer when its 10 no-tool samples agree, and takes the tool otherwise,
    passes §9 on Qwen3 8B;
  - M3a and M4, built on the same signal, failed there by about 10 points.
- **What changes:**
  - **M3b:** run on Olmo only. On Qwen3 8B it reads "not run (amendment 7)", not "failed at validation".
  - **M3c:** removed from H1's list on both models, as M2 was (amendment 2).
    - Its code and its dry runs' files stay.
    - It may run after the test as a labelled exploratory follow-up, if time and budget allow. It then gives no H1
      verdict and no reading under §8.
  - **H1's list is now:** M1 and M3a on both models, M3b on Olmo, M4 and M5 on both models.
  - **H3's average:** M3b counts on Olmo only.
- **Nothing else changes:**
  - §8 and §9;
  - M1 on both models (its Qwen3 8B result tests the frontier's expectation);
  - the verdicts already read (M3a, M4, M5);
  - the baselines.
- **Compute saved, by PLAN §4's lines:**
  - M3c's validation (67) and test (41);
  - M3b's Qwen3 8B half (about 13 before validation, about 39 at the test).

**8. Dec 22, 13:47 MST, before any test run: the baselines' test runs may be generated before every validation
verdict is in. Nothing from the test is read until Phase 5, and a guard enforces it (Ritik, Dec 22; STATE's
question 30).**

- **Why:**
  - §11 runs the test only after every validation verdict;
  - the baselines' test (about 113 GPU-hours) is the largest block left;
  - M1's long chain of steps leaves v2's places empty between steps, and in this queue every wait is long.
- **§11's last line now reads:**
  - a baseline's test runs may be generated once the baseline is fixed, B4 once its α is fixed by amendment (§13);
  - a method's test runs still wait for its own verdict (§9);
  - no system changes once its test runs start;
  - the test is read once, in Phase 5, after every validation verdict.
- **The guard, physical rather than a promise:**
  - **Sealed:** each test job's outputs, once copied to the Mac, go into a sealed folder
    (`results/research_v2/sealed/f_test/`, gitignored, files made read-only), and their sha256 go into a tracked
    manifest.
  - **The verdicts:** a tracked file records every validation verdict: method, model, verdict, when read and where.
  - **The reader refuses any test output unless:**
    - every method on H1's list (amendment 7) has a verdict there on each of its models;
    - and every sealed file still matches its recorded sha256.
  - **Before any test job:** the guard is coded and tested.
- **Nothing else changes:**
  - the test's questions, systems and seeds;
  - §8's rule;
  - the read once.

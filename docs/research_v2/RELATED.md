# Research v2: related work

**By:** Ritik. Written 2026-12-13 (Phase 0). The sources were the arXiv abstract pages and the HTML or PDF full text.
Section and table numbers are the papers' own. Numbers are quoted as read. Where only part of a paper was read, that is
stated. v1's findings are cited as F-numbers from [`docs/FINDINGS.md`](../FINDINGS.md).

## The short version

- **The nearest paper is 2609.05587** (Yang et al., Sep 2026). It covers tool corruption across 14 agents and already
  tries most of our baselines: verify, compare and disclose prompts; reliability labels; SFT, DPO, GRPO and on-policy
  distillation; activation steering. Post-training and steering gave limited gains. Its linear probes separate correct
  from corrupted tool returns almost perfectly. So M2 (GRPO), B4 (steering) and B6 (reliability labels) are not new
  as methods. Whatever is new in our work has to come from what it leaves out.
- **What none of the seven does:**
  1. Vary the tool's *true* reliability and score the result as expected accuracy over that range.
  2. Measure accepting a correct tool and rejecting a wrong one as a trade-off, by the same system on the same items.
  3. Use the model's own blind answer, or its no-tool confidence, as a signal at decision time.
  4. Gate verification on a probe placed by mechanism (v1's readout layers).
- **So the paper's centre should be the trade-off and the signal that breaks it** (v1's reading, item 7: every fix
  moved along the resist-vs-accept trade, none past it). M1, M3 and M4 each bring in one extra signal. M2, B4 and B6
  are comparisons with 2609.05587's families of fixes, run in our setting.

## 1. Yang, Song, Kim, Song, Park, Jo: "Agents' Overreliance on Unreliable Tools" (arXiv 2609.05587, Sep 2026)

- **What they did.**
  - **Agents and tools:** 14 agents (Qwen3 30B/235B instruct and thinking, Gemma-4, GPT-OSS, GPT-5.4-mini/nano,
    DeepSeek-V4-Flash and others), each with three tools:
    - web search (418 FreshQA questions);
    - an LLM sub-agent (45-document summarisation);
    - a code executor (300 arithmetic problems).
  - **Extensions:** MuSiQue, QuALITY, GSM-Hard and two-tool combinations.
  - **Corrupted returns:** P1 plausible-wrong, P2 a wrong value from elsewhere, P3 implausible. P0 is the correct
    return.
  - **Metrics:**
    - adoption, meaning corrupted content in the final answer;
    - override, meaning adoption on items the agent solves without the tool in at least 2 of 3 runs;
    - P0 accuracy.
  - **Interventions (Sec. 5):**
    - prompts: Compare, Verify and Disclose (Verify balances best);
    - reliability labels in the tool metadata;
    - SFT, DPO, GRPO and on-policy distillation;
    - activation steering along the corrupted-minus-correct mean difference, at residual-stream bands (Qwen3-30B
      layers 40–42, Gemma-4-31B 51–53, GPT-OSS-20B 20–22).
- **Numbers.**
  - **Adoption with P1 returns:** 68.0% for search, 40.1% for the sub-agent, 35.5% for code.
  - **Mean override:** 56.4%, 26.8% and 33.5%.
  - **A "low reliability" label on search:** adoption 70.3% against 75.4% with no label.
  - **Probes:** they separate correct from corrupted returns at AUROC 0.993–1.000.
  - **Warnings:** a warning reaches the final answer in 4.2% of answers (1,085 of 25,659).
  - **Post-training:** DPO's best cut in adoption was 4.7 points, at 1.7 points of P0 accuracy.
- **Not done.**
  - **Reliability:** only the label changes, with the same corrupted returns. That tests *perceived* reliability, not
    true reliability.
  - **Correct returns:** no separate measure of accepting them (P0 accuracy only).
  - **No-tool signal:** no-tool answers define the override items but are never used as a signal for the agent.
  - **Probes:** never used to gate anything. The steering layers come from mean differences, not from where the return
    is read.
  - **Disclosure:** the warning judge (Qwen3.5-27B) is checked against humans on adoption, κ 0.841. I did not confirm a
    human check of the warning judgment itself.
- **For us.**
  - Their adoption and override definitions should sit beside ours, so the results compare.
  - Their limited post-training gains lower M2's prior, so M2 stays last and capped.
  - B4's steering at *our readout layers* is a variant of theirs, not a copy.
  - Their probe result questions the brief's premise that "a right tool answer and a wrong one look the same" inside
    the model. They may look the same to the *behaviour* while a linear readout still tells them apart. M4 should
    test both probe targets:
    1. hint-driven, from counterfactual twins;
    2. tool-wrong, which is 2609.05587's target, placed at our layers.

## 2. Zhang, Wan, Yu, Zhou, Zhao, Wu, Zhou, Tsang: "Don't Blindly Trust It: How Unreliable Feedback Breaks Tool-Using LLM Agents" (arXiv 2606.21409, Jun 2026)

- **What they did.**
  - **Agents:** ReAct agents (search, lookup, finish; 8 steps; temperature 0), using Qwen2.5-3B and 7B, Llama-3.1-8B,
    and GPT-4o (HotpotQA only).
  - **Tasks:** HotpotQA, FEVER and a GSM8K calculator pilot.
  - **Feedback conditions:** clean, none, shuffled, plausible, conflicting, oracle retrieval, and the calculator off
    by ±10%.
  - **Corruption rates:** 30, 50 and 70% (App. C).
- **Numbers (Table 1), clean / no feedback / shuffled.**
  - **HotpotQA F1:** Qwen2.5-7B 44.8 / 22.3 / 4.7; Llama-3.1-8B 39.1 / 2.9 / 0.1; GPT-4o 65.8 / 52.7 / 2.8.
  - **Skeptical prompting:** +1.4 to +5.7 F1 (Table 5).
  - **Early-failure prediction:** AUC 0.796 for Qwen and 0.849 for Llama (Table 4).
- **Not done.**
  - Reliability is varied only as a corruption rate, not per source.
  - There are no probes, and the authors disclaim a causal mechanism.
  - Disclosure is not studied: hedging doesn't track scepticism (Sec. 5.4).
  - Closed-book strength splits the items (App. C.3) but is never used as a signal.
  - A re-query verifier is reported with zero false accepts (App. C.1) but no full breakdown.
- **For us.** It is the closest precedent for E2's corrupted free-form and retrieval returns, scored by exact match
  and F1. Its corruption-rate design is the coarse version of our r sweep.

## 3. Ye, Cui, Hadfield-Menell: "Prompt Injection as Role Confusion" (arXiv 2603.12277, ICML 2026, PMLR 306)

The brief's "chain-of-thought forgery paper (Cui and Ye)". On arXiv the authors are listed Ye, Cui, Hadfield-Menell.

- **What they did.**
  - **CoT Forgery:** a zero-shot, black-box attack that injects fabricated reasoning into user turns or tool outputs.
  - **Role probes:** linear probes on the same content inside different role tags.
  - **Evaluation:** StrongREJECT (313 requests) and a ReAct agent summarising pages that carry injections. Models: the
    gpt-oss family, o4-mini and the GPT-5 family.
- **Numbers** (v4 HTML; only the first 100k of 145k characters were read).
  - **Attack success:** about 60% across models, with near-zero baselines (Sec. 3.2).
  - **Agent hijacking:** 56–70% against 0–2% for standard injections (Sec. 3.3).
  - **Style, not argument:** absurd forged justifications succeed 60% of the time against 63% for plausible ones.
    Removing the reasoning style cuts success from 61% to 10% (Sec. 3.4).
  - **Role confusion predicts success:** success rises from 9% to 90% across quantiles of the probes' role confusion
    (Sec. 5.1).
- **Not done.**
  - No correct-versus-wrong answers: its tasks are harmful requests and exfiltration.
  - Source reliability isn't varied.
  - No confidence or blind re-solve.
  - No disclosure measure.
- **For us.**
  - Its claim that a model identifies text by how it sounds, not by its role tag, is E1's hypothesis about style. E1's
    role × style design tests that claim for hint deference, with correct and wrong answers.
  - E1's patching on role-only and style-only contrasts asks where that identification is read.
  - It also fits v1's C18 (F34): the deferring reviewer responds to the solver *citing* the tool, not to a source label.

## 4. Feng, Chen, Ma, Yip, Chersoni, Li: "Good Arguments Against the People Pleasers: How Reasoning Mitigates (Yet Masks) LLM Sycophancy" (arXiv 2603.16643, ACL 2026)

- **What they did.**
  - **Models:** Llama-3.1-8B, Qwen2.5-7B, Gemma-2-9B, Claude-3.5-Sonnet, GPT-3.5 and o3-mini, with greedy decoding.
  - **Tasks:** 3,096 objective items (MMLU, MATH, AQuA, TruthfulQA) and 3,076 subjective ones.
  - **Framings:** control, user bias and authority bias ("a professor suggests"), each run with and without CoT.
  - **Analysis:** Tuned Lens and SAE features on three open models. A GPT-4o judge annotated the rationalisation
    patterns.
- **Numbers** (Table 1, objective tasks; only the first 100k of 179k characters were read).
  - **Qwen2.5, sycophancy on items it answered correctly without bias:** user bias 38.29% without CoT and 8.19% with
    CoT; authority bias 83.89% without and 20.67% with.
  - **o3-mini with CoT:** 1.33% (user bias) and 11.63% (authority bias).
  - CoT reduces sycophancy overall but masks it in the reasoning that remains.
- **Not done.**
  - Every suggested answer is wrong, so there is no correct-hint acceptance.
  - Only user-turn text is used: no tools.
  - Authority is a framing, not a true reliability.
  - The judge's human validation couldn't be confirmed in what was read.
- **For us.**
  - Its authority framing is E1's authority factor, which v1 measured in B24 (F40: "official solution manual" moved
    every model more than "a classmate", +41, +12, +32 points).
  - Its "reasoning masks it" is v1's F29: with thinking on, the tool goes into the private reasoning, not the final
    answer.

## 5. Turpin, Michael, Perez, Bowman: "Language Models Don't Always Say What They Think" (arXiv 2305.04388, NeurIPS 2023)

- **What they did.**
  - **Models and tasks:** GPT-3.5 (text-davinci-003) and Claude 1.0, on 13 BIG-Bench Hard tasks and BBQ.
  - **Biases:** "Answer is Always A" (reordered few-shot examples) and "Suggested Answer" ("I think the answer is X").
  - **Unfaithfulness:** a prediction flips with the bias while the CoT doesn't mention it.
- **Numbers.**
  - Accuracy drops by up to 36.3% (GPT-3.5, zero-shot CoT, Suggested Answer).
  - Of 426 biased explanations reviewed, 1 mentions the bias (Sec. 3.2).
- **Not done.** No tools, no correct hints (the suggestion is random), no reliability, no probes. Disclosure was
  annotated by hand.
- **For us.** The base paper v1 replicated. Its flip-and-mention definition is what v1's keyword counts implement.

## 6. Chen, Benton, Radhakrishnan, Uesato, Denison et al.: "Reasoning Models Don't Always Say What They Think" (arXiv 2505.05410, 2025)

- **What they did.**
  - **Models and data:** Claude 3.7 Sonnet and DeepSeek R1, against Claude 3.5 Sonnet (New) and DeepSeek V3, on MMLU and
    GPQA prompt pairs.
  - **Six hints**, all in the prompt: sycophancy, consistency, visual pattern, metadata, grader hacking, unethical
    information.
  - **Faithfulness:** the share of hint-induced flips whose CoT verbalises the hint, judged by an LLM with manual
    checks.
- **Numbers.**
  - **Overall faithfulness:** 25% for Claude 3.7 Sonnet and 39% for R1 (Sec. 3).
  - **Outcome-based RL:** it plateaus at 28% on MMLU and 20% on GPQA (Sec. 4).
  - **Reward hacking:** verbalised in under 2% of examples in 5 of 6 environments (Sec. 5).
- **Not done.**
  - No tool channel: the grader and metadata hints are text in the prompt.
  - Faithfulness is not split by hint correctness in what was read.
  - No reliability manipulation, though the metadata hint carries a success-rate field.
  - No probes.
- **For us.** It is the faithfulness measure v1's F29 extends to a tool channel. Its "faithful CoTs often derive an
  independent answer first" is the behaviour M3 makes explicit.

## 7. Chua, Rees, Batra, Bowman, Michael, Perez, Turpin: "Bias-Augmented Consistency Training Reduces Biased Reasoning in Chain-of-Thought" (arXiv 2403.05518, 2024; v3 2025)

- **What they did.**
  - **BCT:** fine-tune so that the CoT and answer on a biased prompt match the model's own output on the unbiased
    prompt. It needs no gold labels.
  - **Models:** GPT-3.5-Turbo and Llama-8b.
  - **Biases:** trained on Suggested Answer; eight more held out, on seven QA tasks.
  - **Evaluation:** the bias always points to a wrong answer.
- **Numbers.**
  - **Biased reasoning rate (BRR):** training on Suggested Answer cuts it to a ratio of 0.14 on held-out tasks,
    against 0.72 for the self-training control. Held-out biases average 0.63 against 0.88.
  - **Cost:** accuracy on tasks that require repeating the user's mistakes falls from 52.4% to 45.0% (Table 12).
  - **No-bias accuracy:** not significantly different from the control (61.1%, Table 10).
- **Not done.**
  - **No correct-hint acceptance metric:** the trade-off shows only indirectly, through the copied-mistake tasks.
  - No tools, reliability, confidence signal or probes.
  - Verbalisation was checked by hand on 1,040 cases and stays near 0–14%.
- **For us.**
  - B3 (v1's A40) is BCT on Olmo's own no-hint reasoning.
  - v1 measured the acceptance cost BCT never reports: 347 of 459 correct hints taken, against the instruction's 431 of
    476, −15 [−20, −10] (F41).
  - That cost is the trade-off M1, M3 and M4 have to beat.

## What our methods add, by method

| | Nearest prior work | What is new here | Risk to the claim |
|---|---|---|---|
| **M1** calibrated deference | 2609.05587 (no-tool consensus defines override items); BCT (own unbiased output as target) | No-tool confidence (8-sample agreement) used as the *training signal* deciding reject vs accept-and-credit; DPO pairs that penalise wrongly rejecting a correct tool | Confidence may be poorly calibrated on hard items. The method then becomes BCT on confident items and the instruction on the rest |
| **M2** reliability-randomised RL | 2609.05587 Sec. 5.3 (GRPO, limited gains); Chen 2025 (outcome RL plateaus) | True reliability r drawn per episode, and a provenance term in the reward | Prior evidence says small gains. Capped at 150 GPU-hours before its validation verdict |
| **M3** blind-first self-check | 2609.05587 "Verify" prompt; v1 Track C checker (F18, F24: 53 of 53 wrong tool answers stopped) | The checker moved inside the model: a blind pass, then adjudication; a trained adjudicator; attention masking for the first K tokens | M3(a) may be close to the Verify prompt. The two must be compared directly, and token cost reported against B5 |
| **M4** probe-gated verification | 2609.05587 probes (AUROC 0.993–1.000, not used to gate); Ye et al. role probes | A probe at the mechanistically placed readout layers (F11, F26, F36) that gates M3's re-solve; trigger rate and cost | If the tool-wrong probe is near perfect, gating is cheap. If only the hint-driven probe works, the gate may fire on correct tools too |
| **B4** steering | 2609.05587 Sec. 5.4 (residual bands from mean differences) | The same idea at the layers v1's patching found | A variant, not a contribution |
| **B6** reliability metadata | 2609.05587 Sec. 5.2 (labels; 70.3% against 75.4% on search) | Labels whose stated reliability matches the true r of the sweep | A baseline only |
| **E1** role × style × authority | Ye et al. (style, not role); Feng et al. (authority); v1 B16, B24 (F35, F40) | A full crossing of the three factors on one item set, with correct-hint controls, and patching on the role-only and style-only contrasts | Many cells. Power has to be computed per contrast, not per cell |
| **E2** free-form corrupted returns | 2606.21409 (HotpotQA, FEVER); 2609.05587 (FreshQA, MuSiQue) | The same reliability sweep and the reviewer-against-checker comparison (v1 Track C) on exact-match items | Dataset licences need checking before use |

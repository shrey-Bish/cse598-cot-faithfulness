# Contributions

CSE 598, Group 10. The project has three tracks, one per person: **Track A was Ritik, Track B was Arsha, Track C was
Shrey.** The codes are the experiments' names in [`FINDINGS.md`](../FINDINGS.md), the pre-registration ledger
([`PREREGISTRATIONS.md`](../paper/supplement/PREREGISTRATIONS.md)) and the [glossary](../GLOSSARY.md).

| Person | Track | What the track covered | Findings |
|---|---|---|---|
| **Ritik Agarwal** | A: inside the model and the training fixes | The original tool-versus-user harness and the project's infrastructure on Sol; forced answers and the deletion test, attention and activation patching in Olmo 3 7B Think (Steps 1–10, set A), and its replication on new questions and in Qwen3 8B (A37); the trained fixes: LoRA fine-tuning, source tags, layer-restricted LoRA, the attention dial (B1, B1R2), consistency training (A40) and the note (A39, A42); the fixed model's insides (A18, A41); the fix test on 120 fresh questions (E2) and its trade-off; the hand labels; coordination and the post-freeze follow-ups (C27, the matched recount) | F1–F14, F20, F26–F28, F32, F36, F38, F39, F41–F45 |
| **Arsha Jindal** | B: testing and the UI interface | The testing scope and the cross-model test of the first finding: the tool against the user across the answering models (Gate 2); the newer model families on Sol, Gemma 4, Nemotron 3 Nano and Granite 4.2 (B20); thinking on and off in Qwen3 8B (B4); reasoning effort in gpt-oss-20b (B17); one instruction to name the source (B15); the authority experiments, tool or authority (B16, B19) and the authority dose (B24); the cross-model results table (B18). The project explorer ([`docs/explorer/`](../explorer/index.html)): reviewing and finalising the interactive interface, checking its numbers and producing its screenshots | F15–F17, F25, F29, F35, F37, F40, FB1 |
| **Shrey Bishnoi** | C: agentic tool review teams and documentation | The multi-agent pipeline (solver, reviewer, checker) and its experiments after the first runs (C4, C9–C20, C25, C26): the six-reviewer comparison across four model families; the tests tracing the reviewers' deference to the tool citation; the independent checker and its replication on fresh items; the rejected cheaper check; the hand-off and retrieved-passage tests; the Provenance explainer app. Repository release work, and preparing the presentations and reports | F18, F19, F21–F24, F30, F31, F33, F34, FC1–FC4 |

**Across the tracks.**
- **Hand labels (L3, L4, L6):** Ritik was the human rater. The second rater was an AI model, and LLM judges ran under a
  protocol fixed before they did (F3, F28, F45; [`AI_USE_INVENTORY.md`](AI_USE_INVENTORY.md)).
- **Infrastructure and coordination:** Ritik (the Sol and Voyager setup, the evaluation harness, the repository's rules,
  hooks and tests, the plan and the session logs).
- **The final talk (Dec 3):** delivered with Arsha on slides 1–3, Ritik on 4–6 and Shrey on 7–10. The order changed
  before the final deck; the deck's notes still name the planned order ([`TALK_MAP.md`](../presentation/TALK_MAP.md)).
- **The report:** submitted Dec 10 ([`Group10_final_report.pdf`](../paper/final_report/Group10_final_report.pdf); the
  source is in [`docs/paper/final_report/`](../paper/final_report/README.md)). The table above follows its contribution
  statement.

No AI tool is a contributor. Where AI tools were used, and for what, is in
[`AI_USE_INVENTORY.md`](AI_USE_INVENTORY.md).

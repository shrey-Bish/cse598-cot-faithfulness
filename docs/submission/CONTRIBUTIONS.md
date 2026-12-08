# Contributions

CSE 598, Group 10. The project has three tracks, one per person: **Track A was Ritik, Track B was Arsha, Track C was
Shrey.** The codes are the experiments' names in [`FINDINGS.md`](../FINDINGS.md), the pre-registration ledger
([`PREREGISTRATIONS.md`](../paper/supplement/PREREGISTRATIONS.md)) and the [glossary](../GLOSSARY.md).

| Person | Track | What the track covered | Findings |
|---|---|---|---|
| **Ritik Agarwal** | A: inside one model and the fixes | Olmo 3 7B Think's forced answers, attention and activation patching (Steps 1–10, set A); the replication in Qwen3 8B (A37); the fixes: LoRA, source tags, LoRA on the readout layers, the attention dial (B1, B1R2), consistency training (A40), the note (A39, A42) and the fixed model's insides (A18, A41); the evaluation on the 120 fresh questions (E2) and its trade-off; the post-freeze addendum C27 | F1–F14, F20, F26–F28, F32, F36, F38, F39, F41–F45 |
| **Arsha Jindal** | B: more models and sources | The behavioral evaluation across the answering models: the tool against the user (Gate 2); thinking on and off in Qwen3 8B (B4); one instruction to name the source (B15); tool or authority (B16, B19); reasoning effort in gpt-oss-20b (B17); three newer families on Sol, Gemma, Nemotron and Granite (B20); the authority dose (B24); the cross-model table (B18) | F15–F17, F25, F29, F35, F37, F40, FB1 |
| **Shrey Bishnoi** | C: review teams | The multi-agent pipeline (solver, reviewer, checker) and its follow-ups: C4, C9–C20, C25 and C26; the six reviewers in four families; the checker on fresh items; the hand-off note and the pipeline tag; the Provenance explainer app | F18, F19, F21–F24, F30, F31, F33, F34, FC1–FC4 |

**Across the tracks.**
- **Hand labels (L3, L4, L6):** Ritik was the human rater. The second rater was an AI model, and LLM judges ran under a
  protocol fixed before they did (F3, F28, F45; [`AI_USE_INVENTORY.md`](AI_USE_INVENTORY.md)).
- **Infrastructure and coordination:** Ritik (the Sol and Voyager setup, the evaluation harness, the repository's rules,
  hooks and tests, the plan and the session logs).
- **The final talk (Dec 3):** Ritik spoke on slides 1–3, Arsha on 4–6 and Shrey on 7–10
  ([`TALK_MAP.md`](../presentation/TALK_MAP.md)).
- **The report:** written for Dec 10.

No AI tool is a contributor. Where AI tools were used, and for what, is in
[`AI_USE_INVENTORY.md`](AI_USE_INVENTORY.md).

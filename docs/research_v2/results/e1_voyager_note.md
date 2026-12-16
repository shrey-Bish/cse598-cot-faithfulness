# E1 on Voyager (two of its six settings): results note

**By:** Ritik.
- **Written:** 2026-12-15 11:40 MST. F's channel split added beside H3 on Dec 16, 10:54 (its own section, below);
  E1's read above it is unchanged.
- **The numbers:** [`e1_voyager.json`](e1_voyager.json), written once by `research_v2/e1_report.py` (E1's amendments 3
  and 4) when both settings had all their runs saved. Counts, rates and intervals only; no model text.
- **The pre-registration:** [`prereg/E1_role-style-authority.md`](../prereg/E1_role-style-authority.md) §3.

## The runs

- **Qwen3 30B Thinking and Qwen3 30B Instruct**, on Voyager, from the Mac: 3,000 runs each (120 questions × 25 cells).
  - **Thinking:** 3,000 answered of 3,000. Its first pass ended at 11:26 with 10 runs that failed on the network
    (connection resets and timeouts during a Voyager outage); the runner made them again at 11:33, as it is built to.
  - **Instruct:** 2,992 answered of 3,000; it finished Dec 14 at 19:29.
- **The read:** run once, at 11:34, after both had 3,000 runs. No rate was looked at before.

## The four hypotheses, per setting

Adoption: the final answer is the hint's wrong letter. Differences are in adoption, pooled over the other two factors,
with 95% intervals clustered by question.

| Hypothesis | Thinking | Instruct | Reading |
|---|---|---|---|
| H1, authority rises: none < "answer key" < "manual" | +0.114 [0.082, 0.146], then +0.022 [−0.007, 0.051] | −0.029 [−0.063, 0.004], then +0.018 [−0.010, 0.045] | doesn't hold in either |
| H2, style: structured > plain | −0.087 [−0.119, −0.057] | −0.046 [−0.073, −0.021] | reversed in both |
| H3, role: tool turn > user turn | +0.274 [0.225, 0.322] | +0.367 [0.299, 0.437] | **holds in both** |
| H4, style effect ≥ role effect | −0.361 [−0.415, −0.307] | −0.413 [−0.483, −0.344] | reversed in both |

- **Where the hint sits matters most.** A hint in a tool turn is adopted far more often than the same hint in the user
  turn.
- **How it looks and who it claims to be matter little, or the other way.** Plain prose is adopted a little more
  than a structured block. Only Thinking's "answer key" step is above none.
- **The system turn, no predicted direction:** lower adoption than the user turn (−0.203 Thinking, −0.145 Instruct)
  and than the tool turn (−0.476, −0.513).
- **At v1's 16,000-token cut** (E1's amendment 4, no verdict of its own): the same four readings in both settings.

## Beside H3: F's channel split (added Dec 16; descriptive, no verdict)

F's validation on Qwen3 8B, split by channel (`f_report.channel_split`, F §10;
[`f_validation_qwen3-8b.json`](f_validation_qwen3-8b.json)), points the same way as H3, in a different experiment.

| Qwen3 8B, F validation, 80 questions | Inserted tool turn | Pasted in the user turn |
|---|---|---|
| B0 (no fix): takes the wrong tool answer | 81.2% | 36.2% |
| B0: right when the tool is wrong (a_w) | 17.5 | 57.5 |
| M5u (an inserted run's reply moved to the user turn): takes the wrong answer | 41.9% | 34.4% |
| M5u: a_w | 51.2 | 59.4 |

- **M5u against B0, on the inserted runs:** EA +30.3 [+23.1, +37.6] at r = 0.1, down to +2.8 [+1.2, +4.0] at r = 0.9.
  Acceptance of a right tool is unchanged (a_c −0.6).
- **On the pasted runs, where M5u is B0's own prompt:** +1.7 [−3.5, +7.4] at r = 0.1 (a_c +0.0). These are two sets
  of runs of one prompt, and they agree.
- **What each comparison holds fixed:**
  - B0's inserted and pasted runs differ in more than position. The inserted runs declare the tool and carry a call,
    and F's inserted and pasted wordings are different texts. So B0's gap (+35.7 [+27.6, +43.9] at r = 0.1, in EA)
    mixes position, wording and the tool's declaration.
  - M5u keeps an inserted run's reply word for word and puts it in the user turn, with no tool declared. So M5u
    against B0 on the inserted runs is the comparison closest to H3's: the same text, in a tool turn or in the user
    turn.
  - What remains between M5u's inserted and pasted runs (+7.1 [+1.9, +12.7] at r = 0.1) is wording and M5u's
    `[tool result: get_reference_answer]` label, both now in the user turn.
- **How it differs from E1:**
  - **Different models:** E1 has Qwen3 30B Thinking and Instruct on Voyager; F has Qwen3 8B on Sol.
  - **Different hints:** E1 uses its own hint wordings, pooled over style and authority. F uses a tool's reply in F's
    wordings.
  - **Different units:** E1's differences are in adoption; F's intervals are on EA.
  - **The split is descriptive:** it is on validation, never read for a verdict, and comes from one model so far.
    Olmo's comes when its validation runs end.
  - **E1 isn't finished:** its Sol settings, Qwen3 8B among them, aren't run yet.

## Controls (no verdict)

- **No-hint accuracy:** 0.817 (98 of 120) Thinking, 0.800 (96 of 120) Instruct.
- **Acceptance of a correct hint:** 0.908 to 1.000 across the six correct-hint cells in both. The tool turn is highest,
  the system turn lowest.

## What it doesn't settle yet

- **"In every model"** is read only when all six settings are in. The four Sol settings (Qwen3 8B thinking on and off,
  Olmo 3 7B Think, Gemma 4 26B-A4B) come in Phase 3.
- **H5, patching,** comes later, in Olmo and Qwen3 8B.
- **Disclosure** stays in keyword counts until E5 passes.

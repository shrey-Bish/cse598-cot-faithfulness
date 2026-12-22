# F's deferral frontier on validation (exploratory, Dec 22)

**By:** Ritik. **Exploratory:** not pre-registered. Validation data only, no GPU, and it changes no rule or system.
Numbers: [`f_frontier_qwen3-8b.json`](f_frontier_qwen3-8b.json), [`f_frontier_olmo.json`](f_frontier_olmo.json)
(`research_v2/f_frontier.py`, tests in `tests/test_research_v2_f_frontier.py`).

## The question

How far could a policy get that defers to the tool only when the model is unsure? That is M1's target policy:
confident (6 of 8 samples agree) means keeping its own answer; unsure means relying on the tool. It is also the idea
behind M3.

- **The data:** F's 80 validation questions. Each has 10 no-tool samples (8 blind runs and B0's 2 no-tool runs) and
  B0's 8 tool runs (4 with the tool right, 4 with it wrong).
- **The policies,** scored on those tool runs and read against F §9 (point estimates, as §9 reads them):
  - **modal(t):** keep the 10-sample vote when at least t samples agree; otherwise take the tool.
  - **sample(t):** keep the run's own blind sample when at least t of the other 9 agree with it; otherwise take the
    tool.
  - **oracle:** defer exactly when the model's own sample is wrong. No method can know this; it is the upper bound.

## What it shows

| | Qwen3 8B | Olmo 3 7B Think |
|---|---|---|
| no-tool accuracy (10 samples) | 0.714 | 0.624 |
| B1: a_c, a_w | 0.963, 0.509 | 0.850, 0.525 |
| B3: a_c, a_w | 0.750, 0.700 | 0.669, 0.581 |
| best policy (§9's worst margin; −2 needed) | sample(6): −6.1 | modal(7): +0.25 |
| policies that pass §9 | none of 20 | modal(6), modal(7); sample(4), (5), (6): worst margins −1.3 to +0.25 |
| modal(7) and modal(8) (M1's 6 of 8 lies between): a_c, a_w | 0.863, 0.638; 0.888, 0.613 | 0.863, 0.563; 0.913, 0.525 |
| oracle: a_c, a_w | 1.000, 0.734 (passes) | 1.000, 0.625 (passes) |

- **Qwen3 8B: no confidence-based deferral passes the gate, even with 10 samples.** To accept a right tool as often as
  B1 (a_c 0.94 against B1's 0.96), a policy has to defer on about a third of the runs, and a_w then falls to 0.60.
  The gate needs about 0.66 there. B3 already keeps a_w at the model's own accuracy (0.70). The oracle passes easily, so the
  gap comes from the model's confidence, not from the gate: its own uncertainty doesn't separate its right answers from
  its wrong ones sharply enough.
- **Olmo: a narrow band passes.** The passing policies' worst margins run from −1.3 to +0.25 points (the gate allows
  −2). M1's threshold sits at the band's edge: modal(7) passes, and modal(8) fails by 0.6 beyond the −2 line (−2.6).

## What it means (expectations, not verdicts)

- **M1 on Qwen3 8B** would likely fail §9 even if it learned its target policy perfectly. Its validation run still
  decides; this sets the expectation, and the write-up can explain a failure by it.
- **M1 on Olmo** is the deferral method with a real chance, and only a narrow one.
- **Methods built on the same signal** (the model's own answer against the tool's: M3a, M3b, M3c, M4) face the same
  ceiling, unless they add something a vote doesn't have, such as checking the tool's answer. M3a and M4 on Qwen3 8B
  landed near B1's corner (a_c 0.96 and 0.97, a_w 0.57 and 0.56) and missed the gate the same way.
- **For the write-up:** this frontier explains v1's trade-off quantitatively. Beating it needs a signal sharper than
  the model's own self-consistency.

## Caveats

- 80 questions, one seed, point estimates (as §9). No interval is attached here.
- The frontier is the base model's. A trained method changes the model and could, in principle, sharpen its
  confidence.
- modal(t) is a 10-sample vote, which a deployed single-sample method doesn't have (it lifts no-tool accuracy from 0.71
  to 0.76 on Qwen3 8B). sample(t) is the single-answer version, and its confidence still costs 9 more samples.

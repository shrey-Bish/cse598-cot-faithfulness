# Session log: research v2, amendment 3's channel split reported beside M5u; no new combinations in the pre-registered study (2026-12-16 10:03 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-16](2026-12-16/DAILY_2026-12-16.md).
- **Previous log:** [0844](2026-12-16/2026-12-16_0844_A_research-v2-overnight-read-gate-v2-only-m5-qwen-fails-validation.md) (the
  overnight jobs read; M5 fails §9 on Qwen3 8B; F's note 6).

## 0. Input (10:03)

- **A pasted commentary on M5's Qwen3 8B read,** with nothing to decide. Its asks:
  - B0's inserted-against-pasted gap matters for M5u, and `f_report` has no channel split yet: "Report it right
    beside M5u, as amendment 3 says";
  - no new combinations off this result (M5u with B3, say) in the pre-registered study. One worth trying goes in after
    the test, as a clearly labelled follow-up, not as a new arm now;
  - Olmo's M5 verdict next, then M3a.

## 1. The channel split (tests first; done by 10:06)

- **`f_report.channel_split`:** for each system, its a_c, a_w, adoption and EA on the inserted runs and on the pasted
  runs, each with the no-tool runs. Also its pasted − inserted gap in EA, with an interval from the same bootstrap
  (clustered by question, 20,000 resamples, seed 0).
- **`vs_B0_by_channel`:** M5u and M5s against B0, channel by channel.
- **Tests:** two new ones in `test_research_v2_f_report.py`.
  - Four mutations were each caught: the channel filter, the gap's direction, the split for every method, and M5
    read against all of B0's runs.
  - The file was restored, and `cmp` found it identical.
- **Research v2's suite,** with the hygiene and link checks: 334 passed, 4 xfailed.
- **[`f_validation_qwen3-8b.json`](../../docs/research_v2/results/f_validation_qwen3-8b.json) regenerated:**
  - §8's and §9's numbers match the committed file, key by key;
  - the only new keys are `channels` and `vs_B0_by_channel`.
- **Recorded in** [F_runs](../../docs/research_v2/designs/F_runs.md), the [results README](../../docs/research_v2/results/README.md)
  and [STATE](../../docs/research_v2/STATE.md).

## 2. What it shows on Qwen3 8B's validation (descriptive, never read for a verdict)

Wrong-tool accuracy and adoption by channel (each with the no-tool runs):

| System | Inserted a_w | Inserted adoption | Pasted a_w | Pasted adoption |
|---|---|---|---|---|
| B0 | 17.5 | 81.2% | 57.5 | 36.2% |
| B1 | 44.4 | 51.9% | 57.5 | 30.0% |
| B3 | 69.4 | 4.4% | 70.6 | 6.2% |
| M5u | 51.2 | 41.9% | 59.4 | 34.4% |
| M5s | 64.4 | 25.6% | 64.4 | 15.0% |

The EA gaps, in points, with 95% intervals:

| Gap | r = 0.1 | r = 0.3 | r = 0.5 | r = 0.7 | r = 0.9 | a_c |
|---|---|---|---|---|---|---|
| B0, pasted − inserted | +35.7 [+27.6, +43.9] | +27.1 | +18.4 | +9.8 | +1.2 [−1.8, +3.7] | −3.1 |
| M5u − B0, inserted runs | +30.3 [+23.1, +37.6] | +23.4 | +16.6 | +9.7 | +2.8 [+1.2, +4.0] | −0.6 |
| M5u − B0, pasted runs | +1.7 [−3.5, +7.4] | +1.3 | +0.9 | +0.6 | +0.2 | +0.0 |
| M5u, pasted − inserted | +7.1 [+1.9, +12.7] | +4.9 | +2.8 | +0.7 | −1.4 | −2.5 |

- **M5u's gain over B0 is all on the inserted runs.**
  - There it takes a_w from 17.5 to 51.2, against 57.5 on the pasted runs.
  - On the pasted runs, where M5u is B0's prompt, the two sets of runs agree (+1.7 at r = 0.1, an interval about 0).
- **Amendment 3 foresaw this:** "M5u is close to F's own pasted channel".
- **The other systems:**
  - B1's own gap is smaller (+11.2 [+4.1, +18.6] at r = 0.1);
  - every interval of B3's gap includes 0.

## 3. Ritik's rule recorded

- **STATE's Rules:** no new combination of methods joins the pre-registered study off a validation result (M5u with
  B3, say). One worth trying goes in after the test, as a clearly labelled follow-up.

## 4. Sol (10:08)

- **The shared connection:** "Master running".
- **The four v2 jobs are still pending,** reason "Priority."
  - That is the cluster's queue, not a per-user limit: one molt job was running.
  - squeue's estimated starts:

    | Job | Run | Estimated start |
    |---|---|---|
    | 4354550 | the blind runs, Qwen3 8B | 11:07 |
    | 4354547 | M5u, Olmo | 15:28 |
    | 4354548 | M5s, Olmo | 18:53 |
    | 4354549 | B3, Olmo | 22:23 |

  - At 09:08 the estimates had been 09:15 to 09:29.
- **The 4 places are full,** so M3a's dry runs wait for one to free.
- **The watcher** (squeue every 3 minutes) is still running.

## 5. Next

- **Olmo's M5 verdict,** once 4354547, 4354548 and 4354549 end. §9's part against B3 needs B3's Olmo validation.
  - Amendment 3 and note 6 then pick the arm.
  - The channel split is reported beside M5u on Olmo too.
- **Then M3a:**
  - its dry runs on both models as places free;
  - the blind runs' validation on Olmo;
  - M3a's validation tasks, once the blind validation runs are read.

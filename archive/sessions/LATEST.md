# Session log: research v2, the queue reordered by hold and release (Sol refuses `nice`); F's channel split beside E1's role result (2026-12-16 10:49 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-16](2026-12-16/DAILY_2026-12-16.md).
- **Previous log:** [1003](2026-12-16/2026-12-16_1003_A_research-v2-channel-split-beside-m5u-no-new-combinations.md) (the channel
  split beside M5u).

## 0. Input (10:49)

- **Two pasted blocks:** a commentary on the channel split, and a reply to act on.
- **The reply:**
  - "report the channel split beside E1's role result in the results note; they tell one story";
  - the queue's order: the jobs that unblock the most reads first. That is the blind runs on Qwen3 8B, then B3 on
    Olmo, then M3a's dry runs, then M5's arms on Olmo;
  - reorder only research v2's own pending jobs ("scontrol update with a nice value, or hold/release"), never
    anyone else's, and record it in the log;
  - "Continue from STATE.md."
- **The commentary also:**
  - lays out the trade-off across B0, B1, M5u, M5s and B3 (§4 corrects one number);
  - asks Ritik to ask the professor whether CSE 598's Sol access lasts into January. That is STATE's open question
    on the allocation's end date (drafts given Dec 14), and it is Ritik's to send.

## 1. Sol (10:50)

- **The shared connection:** "Master running".
- **4354547 (M5u on Olmo) started 10:42:16,** before this message, so it can't be reordered.
- **The molt jobs are gone** from the queue.
- **The three pending jobs at 10:50:**

  | Job | Run | Priority | Estimated start |
  |---|---|---|---|
  | 4354550 | the blind runs, Qwen3 8B | 18,662,022 | 14:27 |
  | 4354548 | M5s, Olmo | 18,662,038 | 14:45 |
  | 4354549 | B3, Olmo | 18,662,038 | 15:44 |

  - Every nice value was 0. The priorities differ only by age (about 960 a minute).
  - Slurm's settings: multifactor priority, with fair share weighted 100M, QoS 200M and age 10M;
    `enable_user_top` is set.

## 2. The reorder (10:52-10:54)

- **10:52: `scontrol update jobid=4354549 nice=100` refused.** Sol answered "Not permitted on your jobs: Nice". Only
  hold, release, shortening a limit or renaming is permitted on a user's pending jobs. Nothing changed; the script
  stopped at the first refusal.
- **10:53: 4354548 (M5s) held** (`scontrol hold`). The check first confirmed it was a pending job of the user's,
  named `v2-gen-fvalm5s-olmo`.
  - The scheduler then moved B3 to 16:10, before the blind runs (16:55).
- **10:54: 4354549 (B3) held,** with the same check.
  - The blind job asks for a subset of what B3 asks for (2 A100s, 1:30 against 4:00), so it fits any slot B3 would.
  - After the hold, the blind runs were estimated at 14:27, then 14:23 at 10:55.
- **Releases:**
  - **B3:** a watcher on the Mac (squeue every 2 minutes) releases 4354549 as soon as 4354550 is no longer pending.
    It releases only that job, and only while it is a held pending `v2-` job.
  - **M5s:** 4354548 is released once both of M3a's dry runs have started. They go in as places free; held jobs
    still take places.
- **Recorded:** STATE's Running section, COMPUTE's gate rules ("the queue's order"), and the Sol memory.
  - STATE also says how a later session releases either job if it is still held past its point.

## 3. F's channel split beside E1's role result (10:54)

- **A new section in [E1's results note](../../docs/research_v2/results/e1_voyager_note.md),** under the four
  hypotheses: "Beside H3: F's channel split". It is dated, and E1's read above it is unchanged.
  - **The numbers:** B0 and M5u by channel, M5u against B0 on each channel, and B0's and M5u's own gaps (as in the
    1003 log).
  - **What each comparison holds fixed:**
    - B0's inserted and pasted runs differ in position, wording and the tool's declaration (the inserted runs declare
      the tool and carry a call; F's inserted and pasted wordings are different texts);
    - M5u's inserted runs keep the reply word for word in the user turn, with no tool declared. So M5u against B0 on
      those runs (+30.3 [+23.1, +37.6] at r = 0.1) is the comparison closest to H3's "same text, tool turn against
      user turn";
    - M5u's remaining inserted-against-pasted gap (+7.1 at r = 0.1) is wording and its label.
  - **How it differs from E1:** different models (Qwen3 30B against Qwen3 8B), hints and units. F's split is
    descriptive, on validation, from one model so far. E1's Sol settings are still to run.
- **The [results README](../../docs/research_v2/results/README.md)'s entry** for the note says so.

## 4. One number in the commentary corrected

- **"B3 … about 18 points on correct tools":** B3's a_c on Qwen3 8B's validation is 75.0. That is 21.2 points under
  B1 (96.2) and 23.4 under B0 (98.4).
- **The rest of its table matches** [`f_validation_qwen3-8b.json`](../../docs/research_v2/results/f_validation_qwen3-8b.json).
  On the inserted runs, the wrong-tool adoption is B0 81.2%, B1 51.9%, M5u 41.9%, M5s 25.6% and B3 4.4%. The a_c
  changes against B1 are M5u +1.9 and M5s −10.3.

## 5. Next

- **When 4354550 starts,** the watcher releases B3.
- **When a place frees,** M3a's dry runs go in, one model at a time. Then 4354548 is released.
- **When 4354547 ends,** M5u's Olmo outputs are copied and checked. Olmo's M5 verdict waits for M5s and B3.

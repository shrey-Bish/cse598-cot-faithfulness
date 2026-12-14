# Session log: research v2, the two open questions (the allocation's end date, E5's labeller 2): drafts for Ritik, checked against the pre-registrations; E1's read rule kept (2026-12-14 15:31 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-14](2026-12-14/DAILY_2026-12-14.md).
- **Previous log:** [1415](2026-12-14/2026-12-14_1415_A_research-v2-b3-gate-and-no-shared-reasoning.md) (B3's gate, pass 2, the
  training queued).

## 0. Input (15:31)

Ritik pasted a review of the 14:15 work. It agreed with both decisions, then:
- named the two open questions as Ritik's own: the allocation's end date (question 7) and E5's second labeller
  (question 4);
- asked that no one read E1's partial rates before a setting's runs are all saved;
- offered two short drafts: an email to the instructor (the allocation, and a first pitch of the paper) and a note
  asking a teammate to be labeller 2.

The drafts were the one thing to do here.

## 1. Checked against the records before drafting

- **E5's labeller 2** (prereg E5 §4-5):
  - labeller 2 may be an AI model, every kappa with it then reported as human-against-AI, as in v1;
  - the judge passes on its kappa with Ritik alone (≥ 0.6 on the four labels and on "discloses", over 200 rows);
  - Ritik against labeller 2 is reported with no threshold, and below 0.6 only adds a caveat;
  - so the paste's "can't be validated without a second human labeller" is not what E5 says. A human labeller 2
    makes the label-reliability check human-against-human, which v1 never had.
- **Who:** the note is to Arsha only. Ritik's Nov 4 rule on labelling (the 2026-11-04 17:42 log) rules out the
  paste's other name.
- **When:** after F's validation runs exist and before F's test is read (E5 §7): about Dec 17-20 by PLAN's calendar
  (slow: to Dec 23).
- **E1's rule** (prereg E1, amendment 3): "a setting is read only when its 3,000 runs are saved"; `e1_report.py` marks
  an incomplete setting "not read: runs missing". Today's checks read only the progress counts, never a rate.
- **The numbers:** 28.54 of 800 GPU-hours, not the paste's 27.75. E1 at 15:32: Thinking 1,775 of 3,000; Instruct
  2,625 of the 2,872 left at its restart.

## 2. Done

- **Two drafts, given in the reply only.** They are messages for Ritik to edit and send, and they aren't in the repo.
  - **To the instructor:** when the class allocation ends; the plan's dates and GPU-hours; a short pitch.
  - **To Arsha:** labeller 2 for E5, the task, the window and the data rule, with the AI option if she declines.
- **STATE:** questions 4 and 7 note the drafts and E5's facts.
- **Records:** INDEX, LATEST, DAILY, TODO, STATUS and the Gantt.

## 3. Sol, meanwhile

- **The timing job** 4118342: pending, `squeue --start` 16:23:41.
- **The training** 4118349: chained afterok on it.

## 4. Waiting for Ritik

- **The two messages:** whether to send them, and labeller 2's name. An AI model is allowed by E5 §4. The name is
  recorded in E5 §8 by amendment before labelling starts.

## 5. B3's timing passed; the training is running (15:46-15:58; the watcher)

- **4118342, v1's S1 timing** (15:46:10-15:53:00 on sg045, after a wait of 18.9 minutes; 0.11 GPU-hours): COMPLETED,
  exit 0. The model lookup fixed at 15:26 found the snapshot.
  - **The examples:** a warm-up, then 12 over the lengths, 542 to 25,521 tokens.
  - **Memory:** 33.81 GB at the longest, of the A100's 80.
  - **Speed:** 0.000566 s a token; 1.47 hours predicted for 2 epochs.
  - **Trainable parameters:** 43,646,976, which is rank 16 on the 7 projections of 36 layers.
- **No resume job:** the prediction is well inside the 4-hour limit.
- **4118349, the training,** started at 15:53:47 on sg045, 47 s after the timing ended (`afterok`). At 15:58: 15 of
  328 optimizer steps, about 10.5 s a step, 28.24 GB.
- **GPU-hours:** 28.66 of 800 (B3 0.97).
- **Next:** when it ends, the epoch chosen by validation loss, the adapter, the records; then B3 on validation
  (Phase 3).

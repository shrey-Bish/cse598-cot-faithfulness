# Session log: research v2, Sol answering again; M3a's dry runs and M5s on Olmo read; M3a's validation on Qwen3 8B and the blind runs on Olmo in (2026-12-17 08:27 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-17](2026-12-17/DAILY_2026-12-17.md).
- **Previous log:** [1509](2026-12-16/2026-12-16_1509_A_research-v2-sol-back-b3-held-past-its-point-m3a-dry-runs-in.md)
  (Dec 16: Sol back; M3a's dry runs in).

## 0. Input (08:27)

- No prompt. The queue watcher had stopped after three failed reads: "Sol not answering x3", at Dec 16, 17:14, 18:16
  and 18:20. The gaps between them are longer than its 3 minutes, so the Mac was likely asleep.
- At 08:27 the shared connection was up, and a read with a 60 s limit answered.

## 1. What ended overnight

- **All three exited 0, with their checks passed, on 0dab240:**
  - **4378743,** M3a's dry run on Qwen3 8B (Dec 16, 16:52:25-16:59:39): 40 of 40 saved once, 40 answered;
  - **4378744,** M3a's dry run on Olmo (Dec 16, 17:01:05-17:22:01): 40 of 40, 40 answered;
  - **4354548,** M5s's validation on Olmo (Dec 17, 01:49:04-03:43:29): 640 of 640, 638 answered, 2 at the cap.
- **The watcher didn't report 4378743's end at 16:59.** Its reads failed from 17:14, and the Mac was likely asleep
  before that. So M3a's validation on Qwen3 8B went in about 15.5 hours after its dry run ended.
- **14 files copied to the Mac,** sha256 matching Sol's: the outputs, the checks, the shard records and the three
  logs.
- **M5s on Olmo isn't read for M5's verdict yet.** Olmo's verdict is read once, with B3's runs, which are still
  pending.

## 2. Submitted, 08:29, through `gate.py`

- **4454028** `v2-gen-fvalm3a-qwen3-8b`, line `M3`: M3a's validation on Qwen3 8B.
  - 640 runs, 2 A100s, limit 1:00, drain 10, `GEN_CHECK=1`, out `out/fval`.
  - The task file's sha256 is `4654add1…` on both sides.
  - Sized from its dry run: 5,406 tokens a run, against the blind dry run's 10,102, whose validation took 43 minutes.
    So about 25 minutes.
- **4454029** `v2-gen-fvalblind-olmo`, line `Bval`: the blind runs' validation on Olmo.
  - 640 runs, 2 A100s, limit 3:15, drain 30.
  - The task file's sha256 is `60c4bf11…` on both sides.
  - Its dry run's 12,319 tokens a run are about M5s's 12,176, whose validation took 1:54.
- **The gate said:** "Live: 1 (0 running), 8 GPU-hours requested" before the first; "Live: 2 (0 running), 10" before
  the second.
- **The queue at 08:29:08:** B3 (4354549) estimated 18:18 today (07:05 at 15:14 yesterday); both new jobs with no
  estimate yet. By age the two rank below B3, so Ritik's order (Dec 16, 10:49) holds without a hold.
- **The class QoS's 960 running GPU-minutes:** B3 with the blind runs on Olmo is 870; B3 with M3a is 600.

## 3. Compute

- **The ledger:** 45 rows, 60.425 GPU-hours.
  - 4378743: 0.121 (1 A100, 434 s);
  - 4378744: 0.349 (1 A100, 1,256 s);
  - 4354548: 3.814 (2 A100s, 6,865 s).
- **Lines:** M5 12.868 of 150; M3 0.470 of 150; Bval 16.938.
- **COMPUTE's rows** have each job's engine start-up, tokens per second, tokens a run and MaxRSS.

## 4. Next

- **When 4454028 ends:** read its check, then M3a's verdict on Qwen3 8B per §9, with M3a beside B0, B1 and B3.
- **When 4454029 ends:** read its check, then build M3a's validation tasks on Olmo from its answers
  (`f_tasks.py --system M3a --blind DIR`), copy them to Sol with sha256 checked, and submit them (line `M3`).
- **When 4354549 (B3 on Olmo) ends:** Olmo's M5 verdict, read once, with M5u, M5s, B0, B1 and B3, and the channel split
  beside M5u.
- **The rule kept:** no new combinations in the pre-registered study (Ritik, Dec 16).

## 5. Files

- [`docs/research_v2/STATE.md`](../../docs/research_v2/STATE.md): the summary line, Running and Next on Sol.
- [`docs/research_v2/COMPUTE.md`](../../docs/research_v2/COMPUTE.md): the budget and three job rows.
- `cot-disclosure/research_v2/sol/ledger.tsv`: three rows.
- Gitignored: `cot-disclosure/results/research_v2/sol_out/fdry/` (8 files) and `sol_out/fval/` (6 files).

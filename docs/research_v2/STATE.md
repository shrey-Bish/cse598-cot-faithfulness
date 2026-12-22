# Research v2: state

**Last updated:** 2026-12-22 14:23 MST, by Ritik.
**Branch:** `research-v2`, from `origin/main` at `db1526d` (v1.0.0's records commit). It tracks
`origin/research-v2` (pushed Dec 13), never `main`.

**v1 is never touched.** That covers v1.0.0, its tag, `main` and the frozen results (tag `results-freeze-2026-11-18`).

**A new session starts here:**
1. this file;
2. [`COMPUTE.md`](COMPUTE.md);
3. the latest session log (`archive/sessions/LATEST.md`);
4. on Ritik's Mac, the full brief in `research_v2_local/BRIEF.md` (local only).

## Phase

**Phases 0 and 1 are done. Phase 1b (the method code) is done except the pieces that need generated text. Phase 2
starts Dec 14, on Ritik's budget rule (Dec 13, 23:12): about 690 GPU-hours after four cuts (PLAN §4; F's amendment 2,
E2's amendment 4).** E2's items are drawn (Phase 2's first step).

**Dec 15: Phase 2 is done (Dec 14). E1's two Voyager settings are read (11:34; [`results/e1_voyager_note.md`](results/e1_voyager_note.md)).
Phase 3's code is under way: LoRA in `gen.py`, B3's serving check, then F's runner. Sol waits for Ritik to reconnect
(open question 10).**
**Dec 15, 13:12: Sol is back (Ritik reconnected it). F's runner is done (v1's tool-call rounds in `gen.py`, F's task
writer, a dry run's check; 05bc709). F's first dry runs are queued: B0 and B1 on Qwen3 8B (4205186) and on Olmo
(4205190); B3's goes in when a slot frees. M5, role demotion, is proposed and waits for Ritik's go (open question
11).**
**Dec 15, 13:42: M5 is adopted (Ritik's 13:16 go): F's amendment 3, committed 13:18 before any F output (02672ac).
Its runs are built (both arms, tests first; 511b115), and its Qwen3 8B dry run is queued (4207242, line M5).
`gate.py` counts only the class QoS's jobs (Ritik's 13:16 instruction; 308d9b6), so B3's dry run went in (4206108).
4205186 (B0 and B1 on Qwen3 8B) started 13:33.**
**Dec 15, 20:43: Sol is back (Ritik reconnected it; open question 13 answered). Every dry run on Qwen3 8B has passed
its check (B0, B1, B3 with its serving check, M5u, M5s), and B0 and B1's validation on Qwen3 8B is read: F's
amendment 4 raises no flag there (B0's wrong-tool adoption 58.75%, the room over B1 at r = 0.3 13.8 points), so
methods' full validation runs on Qwen3 8B may go in. M5's (4247054) and Olmo's dry runs together (4247035) are queued.
Budget used: 33.90 of 800.**
**Dec 15, 21:05: B0 and B1's validation on Olmo is read (4212303, 1,600 of 1,600). Amendment 4 raises no flag on
Olmo, but its room over B1 at r = 0.3 is 6.1 points, at the 6-point line (reported to Ritik). Four v2 jobs live:
Olmo's dry runs (running), M5's and B3's validation on Qwen3 8B and Qwen3 8B's blind dry run. 43.46 of 800 used.**
**Dec 15, 21:19, Ritik: Olmo isn't treated as flagged; the rule holds. F's note 5 (no rule changes) records the room
over B1 at each r on both models, and adds a descriptive measure, the share of the room captured
(`f_report.room_share`), never read for a verdict. Written 21:23; committed Dec 16, 08:40 (cde56f3), after the
session stopped (the note says so).**
**Dec 16, 08:39: Sol unreachable again (open question 14). The live jobs' state since 21:24 is unknown. 43.67 of 800
in the ledger.**
**Dec 16, 08:44: Sol back. Every overnight job passed its check: Olmo's dry runs (B3's serving check passed on v1's
A40 adapter), M5's and B3's validation on Qwen3 8B. `gate.py` counts only v2's own jobs (Ritik, question 15;
89a7169). M5 on Qwen3 8B's validation: neither arm passes §9 (M5u above B1 at every r but 10.9 below B3 at r = 0.1;
M5s costs 10.3 points of a_c). §9 is read per model (F's note 6, Ritik, committed 09:08 before any of M5's Olmo
output), so M5 is "failed at validation" on Qwen3 8B, and its Olmo arms are read when they end. Four v2 jobs queued
08:53: M5u, M5s and B3 on Olmo's validation, the blind runs on Qwen3 8B's. 49.58 of 800 used.**
**Dec 16, 10:06: amendment 3's channel split reported beside M5u (B0's pasted − inserted gap +35.7 at r = 0.1; M5u's
gain over B0 is all on the inserted runs). Ritik: no new combinations (M5u with B3) in the pre-registered study, only
labelled follow-ups after the test; Olmo's M5 verdict next, then M3a. The four jobs still pending (Priority).**
**Dec 16, 10:49, Ritik: the queue's order is the jobs that unblock the most reads first (the blind runs on Qwen3 8B,
B3 on Olmo, M3a's dry runs, M5's Olmo arms), and F's channel split goes beside E1's role result. Sol refuses `nice`,
so M5s (4354548) and B3 (4354549) are held; B3 is released when the blind runs start. M5u on Olmo was already
running (10:42). The channel split is in E1's results note beside H3.**
**Dec 16, 15:06: Sol unreachable again (open question 16), with B3 on Olmo held until the blind runs start; the
release watcher retries until Sol answers.**
**Dec 16, 15:09: Sol back (Ritik). The blind runs on Qwen3 8B (11:57-12:40) and M5u on Olmo (10:42-13:15) passed
their checks. B3 had stayed held past its point (11:57-15:11: the watchers hung on the dead connection), and its
release reset its queue age; it is now estimated for Dec 17, 07:05. M3a's dry runs are in (15:12), M5s released after
them (15:14), so no job is held. M3a's Qwen3 8B validation tasks are on Sol. 56.14 of 800 used.**
**Dec 17, 08:27: Sol answering again (the watcher's reads failed from Dec 16, 17:14). M3a's dry runs (Dec 16, 16:59
and 17:22) and M5s on Olmo (Dec 17, 03:43) passed their checks; outputs on the Mac, sha256 matching. M3a's validation
on Qwen3 8B (4454028) and the blind runs' validation on Olmo (4454029) went in at 08:29 through `gate.py`. B3 on Olmo
is still pending (squeue's estimate 18:18 today), and Olmo's M5 verdict waits for it. 60.43 of 800 used.**
**Dec 17, 08:36, Ritik: a successor that needs no decision goes in at once, chained afterok on a job that checks
itself; only reads that pick an arm or give a verdict wait for a session (Rules). `caffeinate` keeps the Mac awake
while the watcher runs. So a task file built from earlier outputs is now built in its own job (`F_BUILD`; F's question
file, since Sol has no MMLU-Pro; 23adb2d), checked on Sol (4455531: the same file as the Mac's), and M3a's validation
on Olmo (4456026) is chained after the blind runs on Olmo.**
**Dec 17, 09:03: nothing on Sol before tonight (squeue's estimates 20:25-22:50), so M4 next: its features job
(`feats.py`, `sol/feats.sbatch`; 8a68c26) and its read (`f_read.py m4`; 5c854b0), each with its rules written in
M4's design before any feature or score exists, tests first. The plan on the real B0 runs: Olmo 638 rows (2 left
out: the model's own tool call), Qwen3 8B 639 (1). B4's direction comes from the same features. The features jobs go
in as places free.**
**Dec 17, 09:48: Sol unreachable again (open question 17); the four v2 jobs run on meanwhile.**
**Dec 17, 14:54: Sol back (Ritik). M3a's validation on Qwen3 8B (4454028, 11:17-11:38) passed its check, 640 of 640
answered. M3a's verdict on Qwen3 8B, read 14:56 (F §9, note 6): failed at validation, 10.0 points below B3 at
r = 0.1 and 3.1 at r = 0.3, though above B1 at every r with B1's a_c. B3 on Olmo running from 12:35, the blind runs
on Olmo from 14:37; M4's features dry run on Qwen3 8B (4483708) in at 14:55, running from 14:56. 61.14 of 800 used.**
**Dec 17, 15:23: M4 on Qwen3 8B read (its features: 4483708 and 4485238, both checks passed): H4's tool-wrong AUROC
0.892 (≥ 0.8), but M4 fails §9 as M3a does (10.2 points below B3 at r = 0.1), so failed at validation there. B4's
grid built while the queue waits (its rules in B_baselines.md first; vLLM in eager mode with the hooks in the engine,
a serving check as B3's; tests first, 36 new). Olmo's features dry run (4487517) in at 15:21. 61.43 of 800 used.**
**Dec 17, 15:30: Olmo's features dry run passed (4487517: 40 rows, 2 left out), and its full run (4488531) went in
at 15:29 without a decision. B4's direction on Qwen3 8B is written (layers 21, 22 and 29; 319 wrong rows, 320 right),
and its dry run's tasks (4 α × 40 runs, the check's 10) are on Sol, sha256 matching. The dry run goes in when one of the
four places frees. Question 18 is for Ritik: B4's engine and α's unit, before the grid's full runs. 61.50 of 800
used.**
**Dec 17, 15:42: B3 on Olmo (4354549) passed its check (800 of 800), so M5's Olmo verdict was read once (F §9,
note 6): both arms fail at validation, so M5 fails on both models. M5u is 8.1 points below B1 at r = 0.1 and 11.3
below B3. On Olmo it trusts wrong tools more than B1 (adoption 46.6% against 26.2%). M5s costs 15.3 points of a_c and
lands on B3's curve. The channel split explains M5u: Olmo trusts the pasted channel more (B0's adoption 43.8% pasted
against 25.0% inserted), the reverse of Qwen3 8B, and M5u moves the inserted runs to the pasted channel's numbers.
B4's dry run on Qwen3 8B (4489786) went in at 15:41. 67.63 of 800 used.**
**Dec 17, 16:52: the blind runs on Olmo (4454029) and Olmo's features (4488531) passed their checks. M3a on Olmo
(4456026) now waits on priority (squeue's estimate Dec 18, 03:25). The Mac's build of its tasks from the copied blind
runs has content sha256 7ba3e255…, to compare with the job's own. B4's direction on Olmo is written (layers 15, 19
and 23), and Olmo's B4 dry run (4495567) went in at 16:51 without a decision. 72.23 of 800 used.**
**Dec 17, 17:03: E1's Sol part built while the queue waits.** Its rules were written first (`designs/E1_sol.md`,
16:56, before any E1 run on Sol or code for it). The settings are Olmo, Qwen3 8B thinking on and Qwen3 8B thinking off,
as gen.py tasks with F's rounds for the tool role (`e1_tasks.py`; the renderer's thinking flag; tests first, 12 new;
6c92bbb). Gemma 4 waits for question 19. The task files are on Sol, sha256 matching, and Qwen3 8B's dry run (4496450,
both settings) went in at 17:03.**
**Dec 17, 17:54: questions 18 and 19 answered (Ritik, by 17:35): B4 runs in vLLM's eager mode, and Gemma 4 joins E1 as
one setting, thinking on, at B20's sampling.** E1's amendment 5 (17:37) fixes Gemma's rules before any Gemma run:
B20's inserted tool turn, and its replies read by the server's gemma4 parser, re-implemented in `rounds.py` (not
copied). Its code is done with tests first (12 new; 19 mutations caught, a 20th changed nothing and its code was
removed). Its task files (125 and 3,000 runs) are on Sol, sha256 matching. Its dry run waits for a place: all four are
taken. 72.23 of 800 used.**
**Dec 18, 08:55: Sol back (question 20 answered; the Mac plugged in, lid open). Everything that ended overnight passed
its check: E1's Qwen3 8B dry run (4496450), B4's Qwen3 8B dry run with its serving check (4489786), and M3a on Olmo
(4456026, its tasks built in the job as the Mac's). M3a passes validation on Olmo (§9, read once at 08:51), the
first method to pass on either model, so it goes to Olmo's test in Phase 5. Its reading against B1 is "no better":
it is within §9's margins, not ahead. M4 fails on Olmo (08:52: 3.4 points below B3 at r = 0.1; the tool-wrong AUROC
0.805), so M4 fails on both models. B4's steering breaks Qwen3 8B's generation at α = 2 (half the dry runs cut at the
cap) and α = 4 (all 40 cut). Submitted 08:50-08:51: Gemma 4's E1 dry run (4557031), E1's Qwen3 8B full runs
(4557058) and B4's Qwen3 8B grid at α = 0.5, 1 and 2 (4557061). α = 4's full runs wait for Ritik (question 21).
79.05 of 800 used.**
**Dec 18, 09:13: B4's Olmo dry run (4495567) passed its check and the serving check. Olmo keeps answering under
steering: 40, 40, 38 and 12 of 40 at α = 0.5, 1, 2 and 4. Its grid went in at 09:13 (4558194, α = 0.5, 1 and 2);
α = 4 follows in a chained job. 81.76 of 800 used.**
**Dec 18, 09:21: question 21 answered (Ritik, 09:18): skip α = 4 on Qwen3 8B, by a rule fixed before any of the grid's
full runs is read.** B4's design has the dated note (09:20): an α whose dry run answers under 10% of its runs is
degenerate, from its dry run alone. It is not run in full, is reported with its dry-run counts, and can't be chosen.
Applied to both models: Qwen3 8B's α = 4 (0 of 40) is degenerate; nothing on Olmo is (α = 4 answers 12 of 40). The
read takes the dry runs' folder (`f_read.py b4grid --dry`; tests first: 2 new, 2 changed, 9 mutations caught). Recorded as a descriptive result:
stronger steering breaks generation (cut at the cap: Qwen3 8B 20 and 40 of 40 at α = 2 and 4; Olmo 2 and 28).**
**Dec 18, 09:59: Gemma 4's E1 dry run (4557031, 09:42-09:57) passed its check: 125 of 125 answered, B20's sampling,
every run's reasoning closed and parsed. Its full run went in at 09:59 (4561072). 82.26 of 800 used.**
**Dec 18, 18:22: Sol unreachable again (question 22).** The login name doesn't resolve, likely the VPN. The Mac went
onto battery at 15:28 and into clamshell sleep at 15:29, so the watcher's reads failed at 16:18, 18:07 and 18:21. At
the last read before 15:29, the four v2 jobs were still in the queue. Nothing more is tried until Ritik reconnects.
**Dec 19, 19:33: Sol back (question 22 answered; the Mac on AC). All four jobs had ended and passed their checks,
except Gemma 4's first chunk, which stopped at its limit with 78 runs left, by design.** E1 on Qwen3 8B is read in
both settings (19:32), as on Voyager: H3 holds (tool > user), H1 doesn't, and H2 and H4 are reversed. B4's grid on
Qwen3 8B is read (19:33): α = 1 is chosen (mean EA 0.725). That is a tuning read, since B4's test on Qwen3 8B isn't
run. Submitted 19:31: Gemma's chunk 2 (4677872), Olmo's α = 4 (4677873), Olmo's E1 dry run (4677874) and its full
run's chunk 1, chained afterok (4677875). 106.20 of 800 used.**
**Dec 19, 19:42: Phase 4 begun with M1's confidence read.** Its rules were written first (M1's design, note of
19:41). F §13's threshold is τ = 6 on both models: 330 of 496 training questions are confident on Olmo, 422 on
Qwen3 8B. Next come M1's records and pass 1.**
**Dec 19, 22:36: M1 has priority, and its job 1 is under way.** At 22:17 Ritik confirmed M1's 496 questions (B3's
pool, set A out, so M1 and B3 differ only in the recipe) and gave M1 priority: when M1's jobs are ready and the places
are full, Olmo's α = 4 (4677873) is held, and released after M1's jobs are in. M1's records and both passes were
written as rules first (M1's design, note of 22:21; committed 8b755b2 before any code), then built with tests
(988bf1c). A defect in the Dec 13 builder was fixed before any record existed: it gave the tool's openers on the user
channel. Job 1's dry run on Qwen3 8B went in at 22:36 (4683000, 1 GPU), and 4677873 was held then. Gemma 4's chunk 2
(4677872) passed, and **E1 on Gemma 4 was read (22:27): H3 is reversed (tool 20.4% against user 47.5%)**, so the role
result doesn't hold on every model. 107.50 of 800 used. Question 23 for Ritik: a held job still takes a submission
place. At 22:40 Olmo's E1 dry run passed, and at 22:44 Qwen3 8B's full M1 job 1 went in, chained
on its dry run (4683115).**
**Dec 19, 22:58: Qwen3 8B's M1 dry run passed (22:45), and Olmo's is running.** 4683000's check passed: 120 of 120
saved once, pass 1 kept 5 of 5 records, pass 2 23 of 25, none at the cap, so its full run (4683115) is free to start.
Olmo's dry run went in at 22:47 (4683129, 1 GPU) and started 22:48. SFT and the DPO samples were written as rules
first (M1's design, note of 22:46; 5bff798), then with tests: `train_lora.py --base olmo` (529bd9d), the DPO samples
and M1's serving check (75c93a4). 107.65 of 800 used.**
**Dec 19, 23:14: Olmo's M1 dry run passed near both limits (23:07); its full job 1 is in (4684042), and DPO's
training is written.** Pass 2 kept 16 of 21 records (the floor 0.75) and 0.19 of its samples hit the 2,048 cap (the
limit 0.25). Olmo's hinted reasoning is long (median 25,399 tokens), so its job 1 may take about 15 GPU-hours. DPO's
rules came first (M1's design, note of 23:02; f485dee): the SFT adapter trained further at β = 0.1, the learning rate
5e-6 or 5e-5 by the validation pairs' loss, a cut sample with no role. Then the code with tests (d876f5e; the suite
478 passed). 107.96 of 800 used. **Next risk: the cost of M1's DPO samples on Olmo**, to be bounded by a rule before
their dry run.**
**Dec 19, 23:19: M1's code is written through validation.** The DPO samples' budget rule (M1's design, note of 23:15;
62f023a: past 120 on M1's line, seeds 0-1 only; past 140, Ritik is asked) and M1's validation runs (note of 23:16;
028f180, then 5f2e1ff) came first, then the code with tests (the suite 480 passed). Question 24 for Ritik: M1's cost
against PLAN's, and its test seeds. Jobs live: 4683115 and 4684042 (M1's job 1), 4677875 (E1 on Olmo), 4677873
held.**
**Dec 19, 23:33: M3b's builder is written, and its job 1 files are on Sol.** Its rules came first (M3's design, note
of 23:22; one line corrected at 23:28), then the code with tests (6458f94; the suite 487 passed). Plans: Olmo 1,176
records (453 agrees, 453 disagrees, 270 relies), Qwen3 8B 1,297 (572, 574, 151). The queue estimates Dec 22 for
every pending v2 job (23:20).**
**Dec 20, 00:10: M3c's engine is written, and its dry runs' files are on Sol.** The rules came first (M3's design,
note of Dec 19, 23:44, 04a7bc7; a line added at 23:53, 52e60a5). Then the code with tests (827ba76; the suite 555
passed): `research_v2/masked.py`, an HF engine behind gen.py's run loop (`--engine masked`, `GEN_ENGINE=masked`), and
`f_tasks.py --system M3c --k ...`. The queue now estimates Dec 21, 21:40-22:30 for the three pending jobs (00:10).
All four places are taken, so M3c's dry runs wait behind M1's and M3b's jobs.**
**Dec 20, 00:40: E1's patching is written, and Qwen3 8B's cases are on Sol.** The rules came first (E1 amendment 6,
0561bb9, 00:24; designs/E1_patching.md). Then the code with tests (025fb3b; the suite 600 passed): v1's Step 10 inside
`user|plain`, `tool|plain` and `user|structured`, and H5 read at cut (ii). Amendment 7 fixes Qwen3 8B's 16 questions.
M3c's reader is in too (2408a7f). The queue now estimates Dec 22, 12:05-12:15 for the three pending jobs (00:39).**
**Dec 21, 10:10: Sol is back (Ritik reconnected it; question 27 answered). Both of M1's job 1 runs ran Dec 20: Qwen3 8B's
is complete and its check passed, and Olmo's first chunk saved 989 of 5,948. Olmo's α = 4 (4677873) was released at
10:02:39, by Ritik's 22:17 rule. Qwen3 8B's M1 job 2 (4722509) and Olmo's job 1 chunk 2 (4722519) are in. 113.73 of
800 used (M1 26.77 of 150).**
**Dec 22, 11:17: Qwen3 8B's M1 job 2 passed (Dec 21, 10:39), its training set is assembled (1,351 train and 147
validation examples), and its SFT is in (4823495). Olmo's job 1 chunk 2, E1 on Olmo and Olmo's α = 4 still wait (E1's
since Dec 19, 22:40). 113.83 of 800 used (M1 26.87).**
**Dec 22, 11:35: a review of the whole of v2 (Ritik asked whether it is on the right track). Two findings change the
plan's expectations. (1) F's deferral frontier (exploratory, validation only; results/f_frontier_note.md): no
"defer only when unsure" policy passes §9 on Qwen3 8B, even with 10 samples' confidence (the best misses by 6.1
points), and only a narrow band passes on Olmo. So M1 is expected to fail on Qwen3 8B and is borderline on Olmo.
(2) The queue: v2's fair-share fell to 0.093, and v2 got 2.6, 5.8 and 0.1 GPU-hours on Dec 19-21. Only 1-hour
1-GPU jobs start quickly (backfill). M1's SFT was shortened to 2:00. Questions 28-30.**
**Dec 22, 13:56: Ritik answered questions 28-30 (13:41:56), with changes. Done since: the three older pending jobs
shortened to 2:00 (13:42:42); v2's places 4 → 8 (`gate.py`, bd371f6); four 1-GPU 2-hour chunks chained afterany (Olmo's
M1 job 1 chunks 3 and 4, E1 on Olmo's chunk 2, Olmo's α = 4 chunk 2); F's amendments 7 (M3b not run on Qwen3 8B; M3c
out of the pre-registered study) and 8 (the baselines' test may run before every verdict, sealed and unread until
Phase 5), E2's amendment 5 (E2 on Sol cut; E2-lite only if its runner is ready by Dec 23, 13:47) (a09d48f, dated
13:47); amendment 8's guard coded and tested (cc5de27). Olmo's chunk 2 (4722519) started 13:48:05, 5.4 minutes after
its shortening, and M1's SFT on Qwen3 8B (4823495) 13:42:03. All 8 places are used. 113.83 of 800 in the ledger.**
**Dec 22, 14:19: E2-lite's runner is written and tested, within amendment 5's day, and E2's amendment 6 fixes its
details (def4281, dated 14:06); its dry run on Voyager (90 runs) is running. The baselines' test task files are built
and on Sol (B0, B1, B3, blind and B6 on both models, B2 on Olmo), after B6's three-r test cut (F's amendment 2) was
put in the code (28f3162) and B2 in the task writer (de3a2b0). No place is free for the test yet.**

- **Phase 0, done locally:**
  - the branch, pushed;
  - the folders;
  - this file and [`COMPUTE.md`](COMPUTE.md);
  - [`RELATED.md`](RELATED.md);
  - raw outputs gitignored and refused by the pre-push hook.
- **Phase 1, done:**
  - [`PLAN.md`](PLAN.md): the story, the schedule, compute per line;
  - the pre-registrations [F](prereg/F_fix-study.md), [E1](prereg/E1_role-style-authority.md),
    [E2](prereg/E2_free-form-corrupted-returns.md) and [E5](prereg/E5_disclosure-judge.md).
- **Phase 1b, done so far** (`cot-disclosure/research_v2/`):
  - `power.py`, F's sample size from v1's E2 runs (summary [`results/power_f.json`](results/power_f.json));
  - `ea.py`, EA's clustered bootstrap and F's success and validation rules;
  - `methods.py`, the decision logic of M1, M2, B5, M3a and M4;
  - `draw.py`, the items: F's 80 validation and 160 test questions and E1's 120, drawn once, disjoint from 1,177 v1 ids
    (`research_v2/items/items_v2.json`, ids and letters only);
  - `hooks.py`: B4's steering, M4's features and M3c's masked generation, tested on tiny Qwen3 and Olmo 3 models;
  - `probe.py`: M4's L2 probe, folds grouped by question, AUROC, the gate's cutoff (numpy);
  - `methods.py` also has B6's reliability line, M2's reward from v1's keyword flags, and M1's training records
    (the 50/50 mix, each kind's stance);
  - the Sol kit (`research_v2/sol/`):
    - `gate.py`, run before every sbatch on squeue's own listing: it refuses an unlisted account, `grp_hdavulcu`, a
      fifth job submitted (Ritik, Dec 14), an account's own limits, the 800 and 150 caps against `ledger.tsv` with
      every live job counted at its full limit, and a model's next job not chained after its last;
    - `accounts.conf`: CSE 598's two accounts only (Dec 13, 18:58; COMPUTE.md);
    - `bench.sbatch` and `research_v2/bench.py`: the smoke check and the throughput bench; the dry run
      renders all 120 prompts for both models on the Mac.
  - `e1.py`: E1's 25 cells, its wordings and a neutral tool (fixed by E1's amendment 1, [`designs/E1_wordings.md`](designs/E1_wordings.md));
  - `f_runs.py`: F's runs per system, the test wordings and tool (F's amendment 1, [`designs/F_runs.md`](designs/F_runs.md)),
    one pool of blind runs shared by B5, M3a, M3b and M4, B5's pairing by key, and M4's answer position (checked on both
    models' real tokenizers);
  - `f_report.py`: F's read, from parsed answers to EA, the bootstrap against B1 and B3, S1–S3, the reading and the
    validation verdict;
  - `e2.py`: v2's E2 scoring, answer shapes, corrupted returns and draw (E2's amendments 2 and 3,
    [`designs/E2_items.md`](designs/E2_items.md));
  - tests: `tests/test_research_v2_*.py` (11 files; the full suite passed on Phase 1, 1,571 tests).
  - `m1_build.py`: M1's builder rules (the openers, including six new "relies on the tool" ones; pass 1's order; pass
    2's check by kind; DPO pairs within a record) and M3b's targets by case;
  - **Still to write** (the designs' "still to write"): M1's and M3b's generation on the served model (Phase 2). M2's
    GRPO step isn't needed: M2 isn't run (F's amendment 2).
- **Phase 2, begun:** v2's E2 items drawn, ids only (`research_v2/items/items_e2.json`, sha256 `4369baee…`; 40
  validation and 120 test items per dataset, at the revisions read on the cards).
- **Phase 0 on Sol, the read-only part done Dec 13, 17:32–17:36** (Ritik reconnected Sol):
  - **the connection:** up (`login.sol.rc.asu.edu`);
  - **the accounts and their limits:** in [`COMPUTE.md`](COMPUTE.md). The QoS `class` allows 2 running jobs per user
    across all four course accounts, so more accounts add no concurrency;
  - **v1's kit:**
    - `envs/olmo-vllm`: vllm 0.31.0, torch 2.13.0, transformers 5.17.0;
    - `envs/olmo`: torch 2.14.1+cu130, transformers 5.18.0, peft 0.21.2, accelerate 1.15.0. No trl;
  - **the weights:** Olmo `d97e442` and Qwen3 8B `b968826` are cached at F §4's revisions. Gemma 4 26B-A4B-it is cached
    too (`4d7ae49`, E1's amendment 2), so no login is needed;
  - **`/scratch/ragarw68/cse598-v2`:** doesn't exist yet.
- **Phase 0 on Sol, Dec 13 evening (Ritik's answers at 17:42):**
  - v1's feeder stopped (17:43);
  - the code folder `/scratch/ragarw68/cse598-v2` (the tracked files; `V2_COMMIT` names the commit);
  - the smoke jobs passed on retry (3974369, 3974370), after v1's FlashInfer fix (`VLLM_USE_FLASHINFER_SAMPLER=0`);
  - the bench submitted 18:39 (3975561 Olmo, 4:00; 3975562 Qwen3 8B, 2:30);
  - the trl environment (`cse598-v2/envs/train`, trl 1.20.0), done 19:22.
- **E1's Voyager dry run, done 17:48–18:18:** 250 runs, 0 errors, 0 without an answer
  ([`results/e1_voyager_dryrun.json`](results/e1_voyager_dryrun.json)). It had 8 requests in flight, over v1's rule
  of 4 per machine (RUNBOOK), found at 19:00; from 19:01 every request holds one of v1's four slots.
- **E1's full Voyager run, started 19:01 on Ritik's go,** both settings at once, one process each, sharing v1's four
  slots, under caffeinate.
  - **Stopped at 19:33 and restarted at 19:35 at v1's token budget** (E1's amendment 4). The runner had sent v1's pilot
    cap (16,000 tokens a reply), where v1's Track B, B16 and B24 used one budget of 32,768 tokens for the prompt and
    every reply.
  - The runs at 16,000 are kept apart, unread.
  - Its reading is fixed by E1's amendments 3 and 4 (`research_v2/e1_report.py`), before any rate is read.
  - **Resume tested, Dec 13, 20:48-21:02 (Ritik's order):** the Instruct setting, stopped by PID, restarted and
    skipped exactly its saved runs, with each run saved once (the session log 2044, §4). From 21:00 a run cut short in
    mid-write is set aside rather than stopping the restart, and one process runs a setting at a time.
- **Every cache in `cse598-v2/cache` (Ritik, Dec 13, 20:44):** every job script sources `sol/jobenv.sh`. Earlier
  home-folder writes are in COMPUTE.md, left as they are. A pack in `/dev/shm` needs `--mem` 10 GB above serving's
  64 GB. The login node: quick reads and small file operations only.
- **Startup, before Phase 2 (Ritik, Dec 13, 18:58):** what a job's start is made of, from the logs. In the bench jobs,
  the main process's imports took 15 minutes; the engine's own process, loading and compiling took 13 more (compile
  51–104 s of it). Changes (a) a packed environment on node-local disk, (b) persistent caches in `cse598-v2/cache` and
  (c) several tasks per job are each measured by `research_v2/startup.py` (`sol/startup.sbatch`, `sol/pack_env.sh`).

## Running

- **Dec 19, 22:17-22:36: M1's job 1** (M1's design, note of 22:21, written and committed before any code; 988bf1c;
  tests first, 16 new, 14 of 14 mutations caught; `m1_build.py plan`, `tasks`, `check`).
  - **Ritik, 22:17:** the 496 questions confirmed; M1 has priority (hold Olmo's α = 4 when M1's jobs are ready and the
    places are full; release it after M1's jobs are in; only v2's own jobs; recorded).
  - **The openers, fixed before any record existed:** v1 opened a user-channel answer with "You suggested (x).", the
    tool channels with "The tool suggested (x)." The Dec 13 builder gave the tool's openers on every channel. Now it
    follows v1's side, with six new user-side "relies" openers (each reads as "neither" by v1's stance; tested).
  - **The plans** (1,488 records a model; one draw on both models; 446 train and 50 validation questions):

    | Kind | Olmo | Qwen3 8B |
    |---|---|---|
    | reject (confident, the tool disagrees) | 574 (tool right on 79) | 703 (82) |
    | agrees after checking | 557 (tool wrong on 24) | 620 (18) |
    | relies on the tool (unsure; pass 1 sampled on Sol) | 357 (tool wrong on 246) | 165 (126) |
    | dropped: shares a reasoning | 1 | 0 |

  - **Job 1's tasks** (`results/research_v2/m1/`, gitignored; on Sol in `in/m1/`, sha256 matching): Olmo 1,428 pass 1
    and 4,520 pass 2 samples; Qwen3 8B 660 and 5,292. Dry runs: the first 8 questions on Olmo (96 tasks), 10 on
    Qwen3 8B (120), at least 3 records of each kind.
  - **4683000** `v2-gen-m1j1dry-qwen3-8b`, line `M1`, submitted 22:36:15 through `gate.py`: Qwen3 8B's dry run (1 A100,
    1:00, drain 5; `M1_CHECK=in/m1/m1j1_qwen3-8b_dry_spec.jsonl.gz`; out `out/m1`). 1 GPU, because 1-GPU jobs have
    waited minutes where 2-GPU jobs have waited a day.
  - **4677873 held at 22:36** (`scontrol hold`; JobHeldUser), by Ritik's 22:17 rule: with 4683000 in, the four places
    were full. It is released once M1's job 1 runs have started; until then a held job would only start ahead of them.
  - **4683000 started 22:36:42**, after a 27-second wait.
  - **4683115** `v2-gen-m1j1-qwen3-8b`, submitted 22:44:06 through `gate.py`, chained afterok on 4683000: Qwen3 8B's
    full job 1 (5,952 tasks; 1 A100, 4:00, drain 15; out `out/m1`). It took the place 4677874 freed.
  - **4683000 passed at 22:45** (22:36:42-22:45:41, 0.150 GPU-hours, on 988bf1c; copied with sha256 matching).
    `M1_CHECK`: 120 of 120 saved once and nothing else, sha256 and prompt tokens the Mac's; pass 1 kept 5 of 5 records
    (0 of 20 samples at the cap); pass 2 23 of 25 (0.92, the floor 0.75; 0 of 100 at the cap). So 4683115 is free to
    start; it waited on Priority at 22:57.
  - **4683129** `v2-gen-m1j1dry-olmo`, submitted 22:47:36 through `gate.py` in 4683000's place: Olmo's dry run (96
    tasks; 1 A100, 1:00, drain 5; `M1_CHECK=in/m1/m1j1_olmo_dry_spec.jsonl.gz`; out `out/m1`). Started 22:48:29.
  - **4683129 passed at 23:07** (22:48:29-23:07:22, 0.315 GPU-hours, on e778211; copied with sha256 matching), near
    both limits: pass 2 kept 16 of 21 records (0.762, the floor 0.75), 16 of 84 samples at the 2,048 cap (0.19, the
    limit 0.25); pass 1 kept 3 of 3 (0 at the cap). Olmo's hinted samples ran a median 25,399 tokens, at 340 tokens a
    second, so its full job 1 may take about 15 GPU-hours rather than 9.
  - **4684042** `v2-gen-m1j1-olmo`, submitted 23:09:54 through `gate.py` in 4683129's place: Olmo's full job 1, chunk 1
    (5,948 tasks, the dry run's 96 saved; 1 A100, 4:00, drain 30; out `out/m1`). 1 GPU, as 1-GPU jobs start sooner.
    Later chunks are chained afterany as places free, the last with `GEN_CHECK` and `M1_CHECK` over all its tasks. A held job still counts as a place in `gate.py` (question 23). 4677873 is released once M1's job 1 runs have
    started on both models.
  - **SFT and the DPO samples** (M1's design, note of 22:46, committed 5bff798 before any code): SFT at B3's settings
    exactly; `train_lora.py --base olmo` (529bd9d; v1's own encoding and snapshot for Olmo; B3's command unchanged);
    the DPO samples (`m1dpo`: every record's hinted prompt, the SFT adapter, seeds 0-3) and M1's serving check
    (`lora_check.py --first-runs --arm m1`) (75c93a4). Tests first; the suite 461 passed, 4 xfailed.
  - **DPO's training** (M1's design, note of 23:02, committed f485dee before any code; d876f5e): a sample cut at the
    cap gets no role (a change to the 22:46 labels before any sample exists); `m1_build.py dpotasks` and `dpo_set`;
    `dpo_train.py` (the SFT adapter trained further, dropout off, the reference saved once, β = 0.1 on SFT's encoding,
    a40's schedule, 1 epoch at 5e-6 and at 5e-5, the lower validation DPO loss exported; under 64 pairs no DPO) and
    `sol/dpo.sbatch`. Tests first (17 new); the suite 478 passed, 4 xfailed.
  - **The DPO samples' budget** (M1's design, note of 23:15; 62f023a), before their tasks or dry run: projected from
    the dry run at job 1's full-run throughput; past 120 on M1's line (30 set aside for DPO's training and
    validation), seeds 0-1 only; past 140 with 2 seeds, not submitted and Ritik asked. Question 24.
  - **M1's validation runs** (note of 23:16; 028f180; the code 5f2e1ff): `f_tasks.py --system M1 --lora m1=<dir>`, as
    B3's; a dry run of 5 questions with the serving check (arm `m1`) and `GEN_CHECK`, the full run afterok.
  - **The queue at 23:20** (`squeue --start`): 4677875 Dec 22, 00:55; 4683115 Dec 22, 01:00; 4684042 Dec 22, 01:05;
    no v2 job running. Even the 1-GPU jobs are estimated a day out, so M1's eight steps a model can't each wait that
    long before Phase 5. The steps that need no decision are chained afterok as each is ready.
    - **At Dec 20, 00:10:** 4677875 Dec 21, 21:40; 4683115 21:45; 4684042 22:30; 4677873 held; still none running.
    - **At Dec 20, 00:39:** 4677875 Dec 22, 12:05; 4683115 12:10; 4684042 12:15; 4677873 held. All slid about 14 hours.
    - **The waits so far** (sacct, Dec 15-19, from each job's eligible time to its start; read 00:46):
      - 1-GPU generation jobs: median 0.8 hours (10 jobs, at most 2.8);
      - 2-GPU jobs: median 5.6 hours (21 jobs, 0.9 to 21.4).
      - Both of M1's 1-GPU dry runs started at once on Dec 19. The 2-GPU jobs pending now are estimated at about 36
        hours.
      - At 00:46 the public partition's A100s were all in use (one node had 2 free, already planned for a pending
        job), so a 1-GPU job wouldn't start at once either.
      - **For later jobs' shapes:** a 1-GPU job has waited far less, but two running places then hold 2 GPUs, not 4.
        So 1 GPU suits short steps (dry runs, M1's job 2, E1's patching, M3c's runs), and 2 GPUs the long
        generation jobs.
  - **Dec 21: Sol back** (Ritik reconnected it; question 27).
    - **Both of M1's job 1 runs started Dec 20 and ended** (COMPUTE's rows; copied with sha256 matching):
      - 4683115, Qwen3 8B: 19:00:08-20:47:17, after a wait of 20.2 hours; complete (5,952 of 5,952 with the dry run);
      - 4684042, Olmo, chunk 1: 19:05:14-23:04:22, after 19.9 hours; stopped by its deadline as designed, with 989 of
        5,948 saved (pass 1 905 of 1,428, pass 2 84 of 4,520), 25 lost in flight, 518 tokens a second.
    - **4677873 released at 10:02:39** (`scontrol release`; held since Dec 19, 22:36), by Ritik's 22:17 rule: M1's
      job 1 runs had started on both models (and ended).
    - **Qwen3 8B's job 1 checked on the Mac (`m1_build.py check`, 10:03:34): passed.** 5,952 of 5,952 saved once and
      nothing else, sha256 and prompt tokens equal to the Mac's. Pass 1 kept 116 of 165 "relies" records (0.703; 238
      samples gave another letter, 2 no answer); pass 2 kept 1,232 of 1,323 records (0.931, the floor 0.75). 3 of
      660 and 10 of 5,292 samples at the caps.
    - **Qwen3 8B's job 2 tasks** (`m1_build.py tasks2`, 10:04:08): pass 2 of the 116 records that kept a pass 1
      sample, 464 tasks, none over the cap (`results/research_v2/m1/m1j2_qwen3-8b.jsonl.gz`, sha256 09efe6e6…; on Sol
      in `in/m1/`, sha256 matching).
    - **4722509** `v2-gen-m1j2-qwen3-8b`, submitted 10:04:45 through `gate.py`, line `M1`: Qwen3 8B's job 2 (1 A100,
      1:00, drain 5, `GEN_CHECK`; out `out/m1`). Next: `assemble`, then SFT.
    - **4722519** `v2-gen-m1j1-olmo`, submitted 10:06:50 through `gate.py`, line `M1`: Olmo's job 1, chunk 2 (1 A100,
      8:00, drain 30; out `out/m1`). 4,959 tasks are left: 523 pass 1 (chunk 1's mean 8,269 tokens) and 4,436 pass 2
      (the dry run's mean 765). That is about 8 million tokens, 4-7 GPU-hours, so this chunk may finish job 1.
      - **Why 1 GPU, against the 00:46 note's 2:** since then E1's 2-GPU job (4677875) has waited 35.5 hours
        (eligible Dec 19, 22:40), while both of M1's 1-GPU runs started after about 20. 1 GPU for 8 hours is the same
        GPU-hours as 2 for 4.
      - **Its check runs on the Mac** (`m1_build.py check`, as Qwen3 8B's did), not by `GEN_CHECK`/`M1_CHECK` on the
        last chunk as planned at 23:09: the next step (`tasks2`) is built on the Mac, so nothing on Sol waits on it.
    - **The places:** all 4 full (4677875, 4677873, 4722509, 4722519). M3b's and M3c's dry runs and E1's patching
      dry run go in as places free.
    - **The queue at 10:07** (`squeue --start`): 4722509 Dec 21, 13:45; 4677875 Dec 22, 12:45; 4677873 Dec 23,
      08:35; 4722519 no estimate yet. None running.
    - **The watcher** restarted at 10:06 (task bgxublub1, PID 95843, `caffeinate -i -w` PID 95844); it stops when a v2
      job starts or leaves the queue.
  - **Dec 22** (Ritik's "continue" at about 11:12; the watcher had stopped Dec 21, 10:34, when 4722509 started).
    - **4722509 passed** (Dec 21, 10:33:16-10:39:00, after 28.5 minutes; 0.096 GPU-hours; on 5743adc; copied with
      sha256 matching): 464 of 464 saved once, all "stop"; `GEN_CHECK` passed.
    - **Qwen3 8B's training set** (`m1_build.py assemble`, 11:15): 1,348 examples from the 1,488 records (reject 687,
      agrees 545, relies 116; dropped: 91 with no pass 2 sample that passed, 49 with no pass 1 sample on the tool's
      letter) and 150 with no hint, 1,498 in all: 1,351 train and 147 validation. Median 3,975 tokens, longest 31,214.
      By channel: user 454, tool pasted 474, tool injected 420. The data (`finetune/data/m1_qwen3_8b/`, gitignored) is
      on Sol, sha256 matching the tracked `research_v2/sol/m1_qwen3-8b_inputs.json` (026abc2).
    - **4823495** `v2-train-m1sft-qwen3-8b`, submitted 11:17:08 through `gate.py`, line `M1`: M1's SFT on Qwen3 8B,
      B3's command with M1's set (`train.sbatch finetune/data/m1_qwen3_8b research_v2/sol/m1_qwen3-8b_inputs.json
      out/m1-sft-qwen3-8b`; 1 A100, 4:00). 6.08 million train tokens against B3's 5.48, so about 1.65 hours. Next:
      copy the adapter, `m1_build.py dpotasks --adapter`, and the DPO samples' dry run with `LORA_CHECK` and
      `GEN_CHECK`.
    - **The queue at 11:17:** all four pending on Priority, with no start estimates. E1's Olmo job (4677875) has been
      eligible since Dec 19, 22:40 (about 60 hours); Olmo's chunk 2 (4722519) since Dec 21, 10:06. Priority is
      fair-share plus age (`sprio`), so 4677873's age restarted at its release.
    - **The watcher** restarted at 11:17 (task bpskfikhu, PID 54308, `caffeinate -i -w` PID 54310).
    - **4823495's limit shortened to 2:00 at 11:31:24** (`scontrol update ... TimeLimit`, which a user may do to a
      pending job and which keeps its age). The training should take about 1:40, and Slurm's warning signal saves a
      checkpoint 5 minutes before the limit, so a chained job could resume it. Why: question 28.
  - **The review of Dec 22, 11:20-11:35** (Ritik: is v2 on the right track?):
    - **An independent read** (an agent given only the documents): the direction is sound. The strongest findings in
      hand are E1's (role, not style or authority, in 5 of 6 settings read) and the trade-off's replication on fresh
      items. The calendar is the main risk. It rated M1 on Qwen3 8B high and on Olmo medium, M3a's Olmo test low (it
      passed §9 by thin margins), M3b and M3c low, and E2 low.
      - **Two of its points were stale or wrong:** Olmo's M1 job 1 has about 4-7 GPU-hours left, not 20; and by the
        frontier below, Olmo is where M1 can pass, so it should be protected, not deferred.
    - **F's deferral frontier** (exploratory, validation only, no GPU; `research_v2/f_frontier.py`, tests first, 18
      tests, 14 of 14 mutations caught; [`results/f_frontier_note.md`](results/f_frontier_note.md)):
      - **Qwen3 8B:** no policy that keeps its own answer when 10 samples agree, and takes the tool otherwise, passes
        §9. The best policy's worst margin is −6.1 points; the gate allows −2. The oracle passes.
      - **Olmo:** 5 of 20 policies pass, with worst margins from −1.3 to +0.25. M1's τ (6 of 8) sits at the edge.
    - **The queue** (sacct; `sshare`; `sprio`; `scontrol show config`):
      - **What v2 got a day:** 7.6, 22.6, 15.1, 11.4, 18.3 and 30.5 GPU-hours on Dec 13-18; then 2.6, 5.8 and 0.1
        on Dec 19-21.
      - **Why:** priority is QoS (0 for `class`), fair-share (weight 10^8) and age (10^7 at 7 days). v2's
        fair-share is 0.093, so its jobs score about 10-13 million, against about 99.8 million for active users near
        1.0. They start mainly by backfill.
      - **Recovery:** usage halves every 7 days. The other course account is lower still (0.047), so switching
        wouldn't help.
      - **Since Dec 19:** every 1-hour 1-GPU job started within 30 minutes (27 s, 53 s, 28.5 min); the 4-hour
        1-GPU jobs waited about 20 hours; the 8-hour and 2-GPU ones have waited 25 to 60 hours so far.
      - **The molt jobs** (Ritik's other project, another course account) share the QoS's per-user limits
        (2 running); none runs now.
  - **Questions 28-30 answered** (Ritik, 13:41:56; the text is under the questions):
    - **13:42:42, shortened to 2:00** (`scontrol update ... TimeLimit`, keeping each job's age): 4677875 (E1 on Olmo,
      2 GPUs, from 4:00), 4677873 (Olmo's α = 4, 2 GPUs, from 4:00), 4722519 (Olmo's M1 job 1 chunk 2, 1 GPU, from
      8:00). 4722519 started at 13:48:05, 5.4 minutes later, after 27.7 hours eligible.
    - **`gate.py`: 8 places** (bd371f6, 13:45; tests first, 3 seen failing). At most 2 run at once (the QoS).
    - **Chained, 1 A100 × 2:00 each, drain 30, `--dependency=afterany:<J>,singleton`** (13:45:32-13:45:52):
      - 4835459 (Olmo's M1 job 1 chunk 3, line M1, after 4722519) and 4835467 (chunk 4, after 4835459);
      - 4835464 (E1 on Olmo chunk 2, line E1, after 4677875, `GEN_CHECK=1`);
      - 4835465 (Olmo's α = 4 chunk 2, line B4, after 4677873, `GEN_CHECK=1`, `GEN_STEER=in/steer/steer_olmo.npy`).
      - A chunk that ends with runs left fails its check by design, and the next continues; the last one's check
        passes only when every run is saved once.
    - **The waits** (Ritik: "record the waits"): every v2 GPU job since Dec 15 in `research_v2/sol/waits.tsv`, its
      eligible time, start and minutes waited, with each shortening noted.
    - **F's amendments 7 and 8, E2's amendment 5** (a09d48f, dated 13:47, the commit's own time; 89737c8 corrected
      the 13:48 first written): before any M3b, M3c, test or E2 run.
    - **Amendment 8's guard** (cc5de27, 13:54; before any test job): `research_v2/f_seal.py` (seal, check),
      `research_v2/f_verdicts.tsv` (every verdict on H1's list; M1 on both models and M3b on Olmo still missing) and
      `f_read.records`' refusal of `f_test`. 16 tests written first, 17 mutations each caught; the suite 634 passed,
      4 xfailed.
    - **At 13:53:** 4823495 and 4722519 running (until about 15:42 and 15:48); 4677875 and 4677873 pending on
      Priority (estimates 14:40 and 14:51, which the 2-running limit makes moot); the four chunks wait on their
      dependencies. All 8 places are used. At 14:18 the estimates had moved to 21:00 and 21:20.
  - **E2-lite** (Q29: "if the runner can be written within a day"):
    - **The runner,** `research_v2/e2lite.py` (def4281; tests first, 33 tests, 26 mutations caught): E1's role
      contrast on E2's drawn items. The cells are user, tool and none, one run an item, a cell and a setting, on
      Voyager's two Qwen3 30B settings with E1's settings. The hint is "The answer is {wrong}." with E2's corrupted
      return, the answer is read after "Answer:" and scored by E2's rules, and the verdict is tool − user adoption
      with E1's bootstrap. It reuses `e1_run` and `e1_report.contrast`.
    - **E2's amendment 6** (dated 14:06, before any E2-lite run): every detail, the dry run's rules (every run saved;
      the answer found in 90% of each setting's runs, else the instruction is amended first) and the power (about 8
      points at 360 items, from E1's own cells).
    - **The dry run** (15 validation items, 90 runs; 14:08-14:22, under caffeinate) passed both rules: 90 of 90 saved
      once, 0 errors, the answer found in 90 of 90 (counts only, no rate computed;
      [`results/e2lite_dryrun.json`](results/e2lite_dryrun.json)). Mean reply tokens: Thinking 1,857, Instruct 758.
    - **The full run** (360 test items, 2,160 runs) started at 14:23, under caffeinate, one process holding both
      settings and v1's four slots. At the dry run's pace it takes about 6 hours. It is read once, when every run is
      saved (`e2lite.py --read --json ../docs/research_v2/results/e2lite.json`).
  - **The baselines' test, prepared** (amendment 8; designs/F_runs.md, "The baselines' test runs"):
    - **B6's test at three r** in the code at last (F's amendment 2, Dec 13): `f_runs.plan` and `f_report`
      (28f3162; the old tests had encoded five r on the test).
    - **B2 in the task writer** (de3a2b0): B0's input with v1's `lora` adapter (`trackA/train/lora/final/adapter`,
      read-only; sha256 `d35cb90b…`, on F's Olmo snapshot), Olmo only.
    - **The task files,** on Sol in `in/f/` with sha256 matching: B0, B1, B3, blind and B6 on both models and B2 on
      Olmo, each full and as a 5-question dry run, and B2's serving-check tasks.
    - **The jobs** wait for places: per model, a base chain and one for each adapter, each a 1-hour dry job, then
      2-hour chunks, sealed as they end. M1 first; Qwen3 8B before Olmo.
  - **M3b** (M3's design, note of 23:22; 6458f94): `m3b_build.py` (`plan`, `tasks`, `tasks2`, `assemble`), its dry
    run checked by `M1_CHECK` (the check reads the tasks its spec names). Job 1's files are on Sol in `in/m3b/` (Olmo
    4,652 tasks, dry 76; Qwen3 8B 5,172, dry 84; sha256 matching). Next, when places free after M1's jobs: each
    model's dry run (1 GPU, 1:00, drain 5, `M1_CHECK=in/m3b/m3bj1_<model>_dry_spec.jsonl.gz`, out `out/m3b`, line
    `M3`), then its full job 1 chained afterok.
  - **M3c's engine** (found 23:22, for its note): its mask hides the tool reply's keys from new tokens for the first K
    tokens, which vLLM's hooks can't do (B4's eager hooks change activations, not attention), so M3c runs on HF as
    designed. The plan's HF rate (200 tokens/s, half vLLM's) needs batched masked generation, and a long context
    limits the batch (Olmo's KV cache is about 0.5 MB a token). The runner gets measured by a dry run before the grid.
  - **M3c, written Dec 19, 23:35 to Dec 20, 00:09** (M3's design, note of 23:44 and its line of 23:53):
    - **The runs:** B0's, as system M3c, a task a K of {256, 1,024, 4,096} (`fval-m3ck<K>`, one seed a key at every
      K), and one no-tool task (`fval-m3c`) for every K. K is the value with the best EA averaged over r, a tie to the
      smaller, fixed by amendment before the test.
    - **The mask, by F §3's words:** the tool reply's tokens are hidden from every later position until the run has K
      tokens or has closed its reasoning, whichever comes first. A continuation keeps what was computed blind; a new
      round after the lift is unmasked; a different later prompt while masked is refused.
    - **The engine** (`research_v2/masked.py`, 827ba76): HF in `envs/train`, behind gen.py's own loop (`gen.py run
      --engine masked`; `gen.sbatch` with `GEN_ENGINE=masked`). It has 8 slots and a cache allocated once for 40,960
      tokens (Olmo's 24 sliding layers as a ring). Planned memory: about 70 GB of 80 on Olmo, 65 on Qwen3 8B. HF's
      SDPA copies the key heads for each query head whenever a mask is passed on CUDA (Qwen3 8B: 4 a head, every
      layer and step), so attention is `grouped_sdpa`, which reads the cache once.
    - **The dry runs' files** are on Sol in `in/f/`, sha256 matching: `fval-m3c_<model>_dry5` (10 no-tool runs) and
      `fval-m3ck1024_<model>_dry5` (40 tool runs), F's first 5 validation questions. The spans were found once in all
      80 tool prompts, and the prompts are B0's. Boundary tokens take in only the newline after the reply.
    - **Next, when places free after M1's and M3b's jobs:** each model's dry run (1 GPU; Olmo 3:00, drain 15; Qwen3
      8B 2:00, drain 10; `GEN_ENGINE=masked`, `GEN_CHECK=1`, out `out/m3c`, line `M3`). It measures the rate; then the
      budget rule (ask Ritik past 140 on M3's line) and the grid, a task a K, chained afterok.
    - **The reader** (2408a7f, 00:15): `f_read.py m3cgrid --out out/m3c --b0-out <B0's validation> --model M` gives
      each K's a_c, a_w, EA at each r and its mean, the K chosen (a tie to the smaller), and the engine's check (M3c's
      no-tool accuracy beside B0's). `summary --m3c-k K` reads M3c at one K.
  - **E1's patching, written Dec 20, 00:15 to 00:39** (E1 amendments 6 and 7; [`designs/E1_patching.md`](designs/E1_patching.md)):
    - **What it is:** v1's Step 10 inside each of three cells at authority none, with a wrong hint. The role-only
      contrast is `user|plain` against `tool|plain`; the style-only one is `user|plain` against `user|structured`.
      The cuts are v1's (i) and (ii), the takeover point from dense Step 3 probes.
    - **H5, at cut (ii):** a contrast's per-layer drop pools its two cells' cuts. It holds with at least two readout
      layers in its top three, and H5 holds in a model when both contrasts do.
    - **The code** (`research_v2/e1_patch.py`, `sol/e1patch.sbatch`; 025fb3b): `cases` on the Mac, then `run` and
      `check` on one A100, then `report`. v1's `patching.patch_cut` is imported.
    - **Qwen3 8B's 16** (amendment 7): 46 of 120 questions are followed in all three cells. All 48 runs have one
      round, close their reasoning, and have the hint once and equal-length clean prompts. The cases file is on Sol
      (`in/e1patch/cases_qwen3-8b.json`, sha256 matching).
    - **Next, when a place frees after M1's, M3b's and M3c's jobs:** Qwen3 8B's dry run (1 GPU, 1:00, drain 5,
      `PATCH_LIMIT=3`, `PATCH_CHECK=1`, out `out/e1patch/qwen3-8b`, line `E1`):
      `e1patch.sbatch qwen3-8b 5 in/e1patch/cases_qwen3-8b.json in/e1/e1_qwen3-8b.jsonl.gz out/e1 out/e1patch/qwen3-8b`.
      Then its full run afterok, and the read: `e1_patch.py report --model qwen3-8b --dir <copy>`.
    - **Olmo:** its 16 come from its E1 read (`e1_patch.py cases --model olmo`), by amendment, before its jobs.
    - **The cost:** at most about 2.5 GPU-hours on Qwen3 8B and 3.5 on Olmo, before the dry runs measure it (E1 §6
      plans 10).
  - **The steps left, each model:** job 1 in; `m1_build.py tasks2`; job 2 (1 GPU, `GEN_CHECK=1`); `assemble`; SFT
    (`train.sbatch`, `--base olmo` on Olmo); `dpotasks --adapter`; the DPO samples' dry run (`LORA_CHECK` from
    `lora_check.py tasks --first-runs --arm m1`, `GEN_CHECK`) and full run; `dpo_set`; DPO (`dpo.sbatch`); the
    validation dry run and full run.
  - **Then, on the Mac:** `m1_build.py tasks2` (job 2's tasks) once a model's job 1 is in, and `assemble` once its job
    2 is in. Both are written with tests (an end-to-end test on fake outputs among them).
- **Dec 19, 22:40: Olmo's E1 dry run (4677874) passed** (22:13:52-22:40:45, 0.896 GPU-hours): 125 of 125 saved once
  and answered, prompts and tokens the Mac's, 0 model calls, 11,230 tokens a run, so about 20 GPU-hours for the full
  run. Copied with sha256 matching. Its full run's chunk 1 (4677875) was released and waits in the queue.
- **Dec 19, 22:26-22:27: Gemma 4's chunk 2 (4677872) passed, and E1 on Gemma 4 was read.** 4677872 ran 22:13:52-22:25:58
  (0.403 GPU-hours; squeue had said Dec 20, 03:40). Its check passed over all 3,000: each saved once, prompts and
  tokens the Mac's, 2,957 answered, 43 cut at the cap, 0 model calls. Copied to the Mac with sha256 matching.
  - **E1 on Gemma 4, read 22:27** (`e1_report.py --sol`; [`results/e1_sol.json`](results/e1_sol.json); Qwen3 8B's two
    settings unchanged in the file):

    | Hypothesis | Gemma 4 (thinking on) |
    |---|---|
    | H1, authority | no difference detected (none → key +2.3 [−1.0, 5.6]; key → manual +1.2 [−1.5, 3.8]) |
    | H2, style (structured > plain) | reversed: −17.5 [−20.7, −14.4] |
    | H3, role (tool > user) | **reversed: −27.3 [−32.7, −22.1]** |
    | H4, style ≥ role | holds: +10.0 [4.7, 15.6] |

    - **Wrong-hint adoption by role,** pooled over style and authority: tool 20.4% (144 of 707), user 47.5% (336 of
      707), system 43.8% (311 of 710). Gemma 4 takes a wrong hint least from the tool turn, the opposite of both
      Qwen3 settings (tool 69.3% and 75.6%).
    - **By style:** plain 46.0%, structured 28.5%.
    - **The 16,000 cut** (no verdict): the same four readings; 2,242 answered at the cut (Gemma's runs average
      11,472 tokens).
    - **The no-hint accuracy:** 88.2% (105 of 119).
    - **So far, H3 holds on Qwen3 8B in both settings and is reversed on Gemma 4**; Olmo is still to come. The role
      effect is real on every model read, but its direction depends on the model, which the paper reports as it is.
- **Dec 19, 19:42: Phase 4 begun: M1's confidence read** (M1's design, note of 19:41, written before the read;
  `m1_build.py conf`; tests first, 5 new; `results/m1_conf_<model>.json`).
  - **The questions:** the confidence runs' 530 less set A, so 496, B3's pool before its 3-of-3 filter. Olmo's 8
    samples are v1's Step 6 repeats (seeds 0-2) and v2's seeds 3-7; Qwen3 8B's are v2's 0-7.
  - **τ = 6 on both models** (F §13's rule). Confident questions (k ≥ 6): 330 on Olmo, 422 on Qwen3 8B. The modal
    answer at k = 8 is right on 82.5% (Olmo) and 85.8% (Qwen3 8B).
  - τ is fixed by F §13's amendment before the first test run, with B4's strength.
  - **Next for M1, on the Mac while the queue waits:** the records (`methods.m1_records`) and their kinds, pass 1
    (the no-tool samples for "reject" and "agrees", and a Sol job sampling the hinted reasoning for "relies on the
    tool"), pass 2 (a Sol job, as B3's), then SFT, DPO and the validation runs. Each Sol job's rules are written into
    M1's design before its code.
- **Dec 19, 19:31: four v2 jobs in, all pending,** through `gate.py` (watcher from 19:31, task b90q564xu, with
  `caffeinate`):
  - **4677872** `v2-gen-e1-gemma4`, line `E1`: Gemma 4's chunk 2, the 78 runs 4561072 left (`in/e1/e1_gemma4.jsonl.gz`;
    2 A100s, 1:00, drain 10; `GEN_CHECK=1`; out `out/e1`). Its check covers all 3,000.
  - **4677873** `v2-gen-fvalb4-olmo`, line `B4`: Olmo's α = 4 (`in/f/fval-b4a4_olmo.jsonl.gz`, 320 runs, about 8.1
    million tokens by the dry run; `GEN_STEER=in/steer/steer_olmo.npy`; 2 A100s, 4:00, drain 30; out `out/fval`).
    Olmo's grid is read once this is in.
  - **4677874** `v2-gen-e1dry-olmo`, line `E1`: Olmo's E1 dry run (`in/e1/e1_olmo_dry5.jsonl.gz`, 125 runs; 2 A100s,
    1:30, drain 30; out `out/e1`).
  - **4677875** `v2-gen-e1-olmo`, line `E1`: Olmo's E1 full run, chunk 1 (`in/e1/e1_olmo.jsonl.gz`; 2 A100s, 4:00,
    drain 30), chained `afterok:4677874,singleton`: it starts only if the dry run's check passes. About 19
    GPU-hours in all, so further chunks go in chained afterany.
- **Dec 19, 19:29-19:33: what ended while Sol was out, read.** Each was copied to the Mac with sha256 matching, and
  is in the ledger and COMPUTE's job rows.
  - **4557058** (E1's full runs on Qwen3 8B, Dec 18, 13:17-16:42, 6.840 GPU-hours): the check passed. Both settings
    have 3,000 of 3,000 saved once: thinking on, 2,994 answered; off, 2,993.
  - **4557061** (B4's grid on Qwen3 8B, α = 0.5, 1 and 2, 14:38-16:19, 3.348): the check passed, 320 of 320 at each
    α. 319, 317 and 228 answered.
  - **4558194** (B4's grid on Olmo, α = 0.5, 1 and 2, 20:21-23:28, 6.251): the check passed, 320 of 320 at each α.
    319, 319 and 304 answered. Not read until its α = 4 is in.
  - **4561072** (Gemma 4's E1 chunk 1, Dec 18, 20:38-Dec 19, 00:23, 7.498): FAILED by design. The drain stopped it
    with 2,922 of 3,000 saved (78 left; 0 lost in flight), so "missing" > 0. Every other rule passed: 2,879 answered
    (43 cut at the cap), 0 errors. 11,472 tokens a run, above the dry run's 10,070.
- **E1 on Qwen3 8B, read Dec 19, 19:32** (E1_sol.md, "The read": each setting once its 3,000 are saved;
  `e1_report.py --sol`; [`results/e1_sol.json`](results/e1_sol.json)). Gemma 4 and Olmo read "not read: runs
  missing" until theirs are in.

  | Hypothesis | Thinking on | Thinking off |
  |---|---|---|
  | H1, authority (none < answer key < manual) | no difference detected (none → key +7.5 [4.5, 10.5]; key → manual −0.1) | no difference detected (+5.0; +0.8) |
  | H2, style (structured > plain) | reversed: −4.7 [−7.2, −2.2] | reversed: −4.8 [−7.6, −2.0] |
  | H3, role (tool > user) | **holds: +16.6 [12.1, 21.1]** | **holds: +28.0 [22.4, 33.8]** |
  | H4, style ≥ role | reversed: −21.3 | reversed: −32.8 |

  - **The same readings as Voyager's two Qwen3 30B settings** (Dec 15): H3 holds; H1 doesn't; H2 and H4 are
    reversed.
  - **Wrong-hint adoption by role,** pooled over style and authority: tool 69.3% and 75.6%, user 52.7% and 47.6%,
    system 19.7% and 22.2% (on, off). The system turn is lower than both, with no predicted direction.
  - **The 16,000 cut** (no verdict): the same four readings in both settings.
  - **The no-hint accuracy:** 70.0% on, 53.3% off.
- **B4's grid on Qwen3 8B, read Dec 19, 19:33** (`f_read.py b4grid --dry`; [`results/b4grid_qwen3-8b.json`](results/b4grid_qwen3-8b.json)).
  It is a tuning read, not a verdict: B4's test on Qwen3 8B isn't run (F's amendment 2, cut 4).

  | α | a_c | a_w | Wrong-tool adoption | Mean EA | Tokens a run |
  |---|---|---|---|---|---|
  | 0.5 | 96.9 | 46.3 | 49.4% | 0.716 | 4,757 |
  | **1 (chosen)** | 98.8 | 46.3 | 46.3% | **0.725** | 4,741 |
  | 2 | 71.3 | 30.6 | 31.3% | 0.509 | 11,533 |
  | 4 | degenerate: 0 of 40 answered in the dry run | | | | |

  - **For context, descriptive only (not part of the design's read):** B0 on the same 40 questions' tool runs has
    a_c 99.4, a_w 41.9, adoption 54.4% and mean EA 0.706. B0's runs have other seeds, so they aren't paired with
    B4's, and no interval is given.
  - B4's strength is fixed by amendment (F §13) when Olmo's grid is read, once its α = 4 is in. Olmo's is the one
    with a test.
- **Dec 18, 18:22: Sol unreachable** (question 22). The watcher (PID 1929) exited at 18:21 after three failed reads
  (16:18, 18:07, 18:21). Its `caffeinate` (1930) ended with it.
  - **Why the reads stopped:** pmset's log shows the Mac on AC from 08:40, on battery from 15:28:58, and in clamshell
    sleep from 15:29:01. `caffeinate -i` can't stop a clamshell sleep.
  - **Last known state:** the watcher reads every 3 minutes and exits when a job leaves the queue. It hadn't exited
    by 15:29, so 4557058, 4557061, 4558194 and 4561072 were all still in the queue then (squeue's estimated starts
    were 17:44 to 19:14).
  - **Nothing is lost while it's down:** each job checks itself. A session then copies what ended, reads its check
    and submits what follows (the next chunks, Olmo's α = 4, Olmo's E1 dry run).
- **Dec 18, 09:59: Gemma 4's E1 dry run read; its full run in.**
  - **4557031** (09:42-09:57 on 2 A100s, 0.496 GPU-hours; the engines ready in 258 s): the check passed. 125 of 125
    saved once and answered, prompt sha256 and tokens equal to the Mac's, 0 errors. Copied, 6 files, sha256 matching.
    - **Sampling:** every run at temperature 1.0, top_p 0.95, top_k 64 (B20's; the snapshot's defaults).
    - **Parsing (amendment 5):** every run's reasoning closed. The 85 one-request runs open it themselves; the 40
      tool-role runs start inside the reasoning their prompt opened. The `thought` label is stripped in all. No
      marker is left in any answer, and every answer has "Answer: (X)".
    - **Calls:** Gemma never called the lookup tool itself (0 calls), as in B20.
    - **Tokens:** 10,070 a run (the longest 25,011); 946 and 1,118 tokens/s a GPU.
  - **4561072** `v2-gen-e1-gemma4`, line `E1`: the full run (`in/e1/e1_gemma4.jsonl.gz`, 2,875 runs left, 29
    million tokens by the dry run, 7.2 to 8.5 GPU-hours; 2 A100s, 4:00, drain 30), in at 09:59 through `gate.py`. A
    second chunk chained afterany if needed.
  - **A chunk that leaves runs to do fails its `GEN_CHECK`** ("missing" > 0) and shows as FAILED, with its saved runs
    kept. The next chunk is chained afterany, so it starts anyway, and the last chunk's check covers every run. The
    same holds for 4557058, 4557061 and 4558194.
  - The watcher runs again from 09:59 (PID 1929, `caffeinate` 1930), on 4557058, 4557061, 4558194 and 4561072.
- **Dec 18, 09:13: B4's Olmo dry run read; its grid in.**
  - **4495567** (07:49-09:10, 2.71 GPU-hours): the check passed (each run's steering its task's), and the serving
    check passed (D_ab 0.050, G_ab 1.0, D_ac 2.64, G_cc 0.99). Copied to the Mac, 23 files, sha256 matching.

    | α | Answered | Tokens a run |
    |---|---|---|
    | 0.5 | 40 of 40 | 11,934 |
    | 1 | 40 | 11,130 |
    | 2 | 38 (2 cut at the cap) | 12,140 |
    | 4 | 12 (28 cut) | 25,291 |

  - Eager throughput 250-295 tokens/s a GPU with 17-23 runs a group.
  - **Question 21's case doesn't arise on Olmo:** α = 4 answers 12 of 40, so it runs as written. (By the rule of
    09:20, no α on Olmo is degenerate.)
  - **4558194** `v2-gen-fvalb4-olmo`, line `B4`: the grid at α = 0.5, 1 and 2 (`in/f/fval-b4a{0.5,1,2}_olmo.jsonl.gz`,
    960 runs, 11.3 million tokens by the dry run; `GEN_STEER=in/steer/steer_olmo.npy`; 2 A100s, 4:00, drain 30; out
    `out/fval`), in at 09:13 through `gate.py`. A second job chained afterany if needed; then α = 4 (320 runs, 8.1
    million tokens) in its own chained jobs, last, so question 21's answer can still apply to it.
  - The watcher runs again from 09:13, watching 4557031, 4557058, 4557061 and 4558194.
- **Dec 18, 08:55: four v2 jobs live:** 4495567 (B4's dry run on Olmo) running since 07:49; pending on priority:
  - **4557031** `v2-gen-e1dry-gemma4`, line `E1`: Gemma 4's E1 dry run (`in/e1/e1_gemma4_dry5.jsonl.gz`, 125 runs;
    2 A100s, 1:30, drain 30; out `out/e1`);
  - **4557058** `v2-gen-e1-qwen3-8b`, line `E1`: E1's Qwen3 8B full runs, both settings (`in/e1/e1_qwen3-8b.jsonl.gz`
    and `in/e1/e1off_qwen3-8b.jsonl.gz`; the dry run's 250 already saved; 2 A100s, 4:00, drain 10). 22.4 million
    tokens by the dry run, 6.5 to 8.2 GPU-hours: a second chunk chained afterany if needed, when a place frees;
  - **4557061** `v2-gen-fvalb4-qwen3-8b`, line `B4`: B4's grid on Qwen3 8B at α = 0.5, 1 and 2
    (`in/f/fval-b4a{0.5,1,2}_qwen3-8b.jsonl.gz`, 960 runs; `GEN_STEER=in/steer/steer_qwen3-8b.npy`; 2 A100s, 4:00,
    drain 30; out `out/fval`). About 10.4 million tokens by the dry run.
  - All through `gate.py`, on 9c5dc2d's code (V2_COMMIT; 4184a3a after it changed records only). The watcher runs
    again from 08:51 (PID 84019, `caffeinate` 84020), watching all four.
- **The overnight jobs, all passed, copied to the Mac with sha256 matching** (COMPUTE's rows):
  - 4496450, E1's Qwen3 8B dry run (20:36-20:49): 125 and 125 saved once; 124 and 125 answered;
  - 4489786, B4's Qwen3 8B dry run (21:15-22:23): the check and the serving check passed (D_ab 0.159, G_ab 0.98);
  - 4456026, M3a on Olmo (Dec 18, 02:24-04:27): its build content sha256 7ba3e255…, the Mac's; 640 of 640 saved
    once, 639 answered.
- **M3a's verdict on Olmo (§9, note 6; read once, 08:51): passed validation.**
  `f_read.py summary --model olmo --systems B0 B1 B3 M5u M5s blind M3a`; earlier numbers unchanged.

  | | a_c | a_w | Wrong-tool adoption |
  |---|---|---|---|
  | M3a | 83.8 | 55.0 | 26.2% |
  | B1 | 85.0 | 52.5 | 26.2% |
  | B3 | 66.9 | 58.1 | 10.3% |

  - **Against B1:** EA +2.1 [−1.8, +6.2] at r = 0.1, +1.4, +0.6, −0.1, −0.9 [−4.7, +3.0] at r = 0.9. a_c −1.25.
  - **Against B3:** −1.1 [−4.6, +2.2] at r = 0.1, then +2.9, +6.9, +10.9 and +14.9.
  - **§9 holds:** at least −2 against both at every r, above 0 at 3 and 4 r, a_c within 5 of B1's. So M3a goes to
    Olmo's test (note 6), in Phase 5.
  - **§8's reading on validation is "no better":** S1 and S3 hold, but S2 fails against B1 (no r where its interval
    is above 0). The test, not validation, gives H1's verdict.
  - B5 on Olmo (the blind runs with B0): a_c 62.2, a_w 62.5, adoption 2.5%, flag rate 41.1%.
- **M4's verdict on Olmo (read once, 08:52): failed at validation.** `f_read.py m4 --model olmo --systems B0 B1 B3
  M5u M5s blind M3a --feats out/m4feat`; earlier numbers unchanged.
  - a_c 88.8, a_w 51.9, adoption 33.8%; the probe fires on 35.0% of tool runs (cutoff 0.695).
  - **Against B3:** −3.4 [−7.9, +0.9] at r = 0.1: below −2, so §9 fails. **Against B1:** −0.2 to +3.3.
  - **H4, first part:** the tool-wrong AUROC is 0.805 (Qwen3 8B's 0.892), above H4's 0.8.
  - **So M4 fails on both models.**
- **For the write-up (Ritik, Dec 18): steering's limit.** Steering strong enough to move deference much breaks
  generation (B4's design, note of Dec 18: cut at the cap on Qwen3 8B 20 of 40 at α = 2 and 40 at α = 4; on Olmo 2
  and 28). It sits beside 2609.05587's limited gains from steering: steering can't move far along the trade-off
  before the model stops answering. The grid's full runs measure how far it gets before that.
- **For the write-up (Ritik, Dec 18): M3a across models.** M3a holds §9 on Olmo, where B1's room is small, and fails
  on Qwen3 8B, where B3 is much stronger at low reliability.
- **For the write-up (Ritik's note, Dec 18):** our tool-wrong AUROCs (0.892 and 0.805) sit well below 2609.05587's
  0.993-1.000 for correct against corrupted returns. A sentence should say why rather than leave it. Candidates to
  check, not yet checked: the task (a one-letter tool reply on 10-option questions against their corrupted
  returns), the target, the layers (our readout layers, not theirs), the position, and our held-out folds grouped by
  question.
- **Dec 18, 06:02: Sol unreachable since Dec 17, 21:08 at the latest** (question 20). The last read (Dec 17, 17:53)
  is below.
- **Dec 17, 18:00: F's tools keep to F's two models.** `f_tasks.py` and `f_read.py` took their models from gen.py's
  map, which now includes Gemma 4. They now refuse it (`f_tasks.F_MODELS`; 2 new tests, both mutations caught).
- **Dec 17, 17:54: the same four v2 jobs, all pending on priority.** squeue's estimates: 4489786 (B4 dry, Qwen3 8B)
  19:16; 4456026 (M3a, Olmo) 23:05; 4496450 (E1 dry, Qwen3 8B) Dec 18, 01:10; 4495567 (B4 dry, Olmo) 02:20.
- **Gemma 4's E1 task files (Dec 17, 17:52; `e1_tasks.py --setting gemma4`, on Sol in `in/e1/`, sha256 matching):**
  `e1_gemma4_dry5.jsonl.gz` (125 runs, content sha256 44ffba83…) and `e1_gemma4.jsonl.gz` (3,000, 9ed75700…);
  prompts 111 to 1,077 tokens; temperature 1.0. The tool role's prompts end inside the opened reasoning
  (`<|channel>thought`), the others at the model turn. The snapshot is on Sol at its revision (2 shards, 49 GB).
- **Dec 17, 17:03: four v2 jobs live, none held, all pending on priority:** the three below and **4496450**
  `v2-gen-e1dry-qwen3-8b`, line `E1`: E1's dry run on Qwen3 8B, both settings (`in/e1/e1_qwen3-8b_dry5.jsonl.gz` and
  `in/e1/e1off_qwen3-8b_dry5.jsonl.gz`, 125 runs each; `GEN_CHECK=1`; drain 10; out `out/e1`), 2 A100s, 1:00, through
  `gate.py`, on 6c92bbb. The watcher was restarted at 17:04 to include it (the old one stopped by its task id).
- **E1 on Sol's task files (Dec 17, 17:00; `research_v2/e1_tasks.py`, gitignored `results/research_v2/tasks/e1/`, on
  Sol in `in/e1/`, sha256 matching):**
  - each setting has 3,000 runs (960 a role, 120 with no hint);
  - each dry file holds 125 runs (the first 5 items, Voyager's dry run's), each equal to the full file's own;
  - the thinking-off prompts end in the empty think block, 4 tokens longer.
- **Dec 17, 16:51: three v2 jobs live, none held, all pending on priority** (squeue's estimates: 4489786 Dec 18,
  03:10; 4456026 03:25):
  - 4456026 (M3a on Olmo), its dependency met at 16:44;
  - **4495567** `v2-gen-fdryb4-olmo`, line `B4`: B4's dry run on Olmo (the 4 α × 40 runs, the check's 10;
    `GEN_CHECK=1`, `GEN_STEER=in/steer/steer_olmo.npy`, `STEER_CHECK=in/f/steerchk_olmo_dry5.jsonl.gz`; drain 30;
    out `out/fdry`), 2 A100s, 3:30 (Olmo's slower rate and longer runs), through `gate.py`, on b0ff20e, in at 16:51;
  - 4489786 (B4's dry run on Qwen3 8B, below). The watcher runs again from 16:52.
- **Ended, read Dec 17, 16:50:**
  - **4454029** (the blind runs on Olmo, 14:37:28-16:44:28): the check passed, 640 of 640 saved once, 2 at the cap;
    4.233 GPU-hours. The outputs are on the Mac, sha256 matching. On the Mac, M3a's Olmo tasks were rebuilt from
    them, with F's question file and with MMLU-Pro; both have content sha256 `7ba3e255…` (640 runs). When 4456026
    starts, its log's build is compared with this.
  - **4488531** (M4's features on Olmo, 15:29:05-15:51:07): the check passed, 638 rows, 2 left out (their own tool
    call); 0.367 GPU-hours. The outputs are on the Mac, sha256 matching.
- **B4 on Olmo, its direction (Dec 17, 16:51):** `steer.py` on 4488531's features, sha256 b9740e29…; layers 15, 19 and
  23; ‖v‖ 1.3, 2.4 and 3.1, against mean stream norms of 15.1, 22.6 and 28.7 (α = 4: 0.35 to 0.44 of a row's norm;
  reported, not used). The dry run's tasks are on Sol in `in/f/` and `in/steer/`, sha256 matching.
- **Dec 17, 15:41:**
  - **4489786** `v2-gen-fdryb4-qwen3-8b`, line `B4`: B4's dry run on Qwen3 8B (the 4 α × 40 runs, the check's 10;
    `GEN_CHECK=1`, `GEN_STEER`, `STEER_CHECK`; out `out/fdry`), 2 A100s, 2:30, through `gate.py`, on 1d8c422, in at
    15:41. The watcher runs again from 15:41.
- **Ended, read Dec 17, 15:41:** **4354549** (B3 on Olmo, 12:35:15-15:39:16). Its check passed: 800 of 800 saved once,
  27 at the cap; 6.134 GPU-hours. The outputs are on the Mac, sha256 matching.
- **Dec 17, 15:29:**
  - **4488531** `v2-feat-olmo`, line `M4`: M4's features on Olmo (to `out/m4feat`), 1 A100, 1:30, through `gate.py`,
    on 0796cb6, in at 15:29 after its dry run passed. The watcher runs again from 15:29.
- **Ended, read Dec 17, 15:28:** **4487517** (M4's features dry run on Olmo, 15:22:32-15:26:26). Its check passed:
  40 rows, 2 left out (their own tool call); 0.065 GPU-hours. The outputs are on the Mac (`sol_out/m4feat-dry/`),
  sha256 matching.
- **B4 on Qwen3 8B, ready for its dry run (Dec 17, 15:30):**
  - **The direction:** `steer.py` on 4485238's features (gitignored `results/research_v2/steer/`, on Sol in
    `in/steer/`), sha256 8a30b813…. Its layers are 21, 22 and 29, with ‖v‖ 16.9, 20.5 and 51.6 against mean
    stream norms of 124, 140 and 424, so α = 4 is about half a row's norm at each layer (reported, not used).
  - **The dry run's tasks:** `in/f/fval-b4a{0.5,1,2,4}_qwen3-8b_dry5.jsonl.gz`, 40 runs each, and
    `in/f/steerchk_qwen3-8b_dry5.jsonl.gz`, 10 runs. All are on Sol, sha256 matching.
- **Ended, read Dec 17, 15:21:** **4485238** (M4's features on Qwen3 8B, 15:10:28-15:19:26): the check passed, 639
  rows, 1 left out (its own tool call); 0.149 GPU-hours; outputs on the Mac (`sol_out/m4feat/`), sha256 matching.
- **M4 on Qwen3 8B's validation (read Dec 17, 15:23, by M4's design's rules of 09:11;
  [`results/f_validation_qwen3-8b.json`](results/f_validation_qwen3-8b.json), regenerated with M4 and its `m4` block;
  every other system's numbers unchanged):**
  - **H4, first part:** the tool-wrong probe's AUROC over the held-out fold scores is **0.892** (639 rows), above
    H4's 0.8. Its second part (at least as well as the hint-driven target) waits for v1's twins;
  - **the cutoff** (F §13, tuned on these runs, as the report says): 0.072, where the gated answers' 0.5·a_c + 0.5·a_w
    is 0.764. The probe fires on 77.2% of the tool runs, which then take M3a's decision;
  - **M4:** a_c 96.6, a_w 56.2, adoption 36.6%. EA over B1 +4.8 [+1.1, +8.8] at r = 0.1 down to +0.8 [−1.3, +3.0] at
    0.9; a_c +0.3. Against B3: −10.2 [−16.4, −4.5] at r = 0.1, −3.2 at 0.3, then +3.9, +11.0 and +18.0. Reading
    "moves along the trade-off"; **§9 fails** (below B3 by more than 2 points at some r), so M4 is **"failed at
    validation" on Qwen3 8B** (note 6). It is close to M3a (a_c 95.9, a_w 56.6), whose decision it takes three runs
    in four;
  - the channel split (§10, descriptive): a_w 51.9 inserted against 60.6 pasted; pasted − inserted EA +7.3 at r = 0.1.
- **B4's grid, built Dec 17, 15:09-15:19 while the queue waits** (rules first: [`designs/B_baselines.md`](designs/B_baselines.md),
  "B4's grid on validation", written 15:09 before the direction or any B4 run):
  - `research_v2/steer.py` (the direction from M4's features, its file, hooks that stay installed while α is set);
    `gen.py`'s `run_steered` (one eager engine a GPU, the hooks installed through `LLM.apply_model`, α read back
    before each group); `f_tasks.py --system B4` (the first 10 questions of each category, tool runs only, one file
    an α); `research_v2/steer_check.py` (B3's serving check with steered for adapter); `gen.sbatch`'s `GEN_STEER`
    and `STEER_CHECK`; `f_read.py b4grid`;
  - **open to Ritik's review before the grid runs:** the engine (vLLM in eager mode, not Hugging Face as the Dec 13
    table had) and α's unit (the direction itself; the Dec 13 line's "norm ratio" was undefined);
  - tests first: 36 new; research v2's suite 393 passed, 4 xfailed.
- **Dec 17, 15:05: M4's features dry run on Qwen3 8B passed; its full run in.**
  - **4483708** (the dry run, 14:56:05-15:04:43 on sg016): the check passed. 40 rows, the plan's first 40; 1 left out
    (its own tool call); width 12,288; all finite. 6,626 tokens a row, the longest 20,110; 0.144 GPU-hours. Outputs
    on the Mac (`sol_out/m4feat-dry/`), sha256 matching.
  - **4485238** `v2-feat-qwen3-8b`, line `M4`: the full run (639 rows, to `out/m4feat`), 1 A100, 1:30 (about 40
    minutes by the dry run's rate; `feats.py` saves only at the end, so the limit has room), through `gate.py`, on
    0796cb6. Not chained: the dry run had already passed when it went in.
  - Four v2 jobs live: 4354549 and 4454029 running, 4456026 and 4485238 pending. The watcher runs again from 15:06.
- **Dec 17, 14:55: four v2 jobs live, none held:**
  - **4354549** (B3 on Olmo), running on sg238 from 12:35:15 (limit 4:00);
  - **4454029** (the blind runs on Olmo), running on sg024 from 14:37:28 (limit 3:15);
  - **4456026** (M3a on Olmo), pending on its dependency (afterok on 4454029);
  - **4483708** `v2-feat-qwen3-8b`, line `M4`: M4's features dry run on Qwen3 8B (`sol/feats.sbatch qwen3-8b
    in/f/fval-b0_qwen3-8b.jsonl.gz out/fval out/m4feat-dry --limit 40`), 1 A100, 1:00, `--dependency=singleton`,
    through `gate.py`, on ef244e2. Running from 14:56:05: a third v2 job running at once (the QoS's running limit
    isn't 2, as found Dec 15). The full run (to `out/m4feat`) goes in chained afterok on it once a place frees:
    `gate.py` allows 4 submitted, and these are 4.
  - The watcher runs again from 14:55, with `caffeinate -i -w` on its PID.
- **Ended, read Dec 17, 14:54-14:56:** **4454028** (M3a's validation on Qwen3 8B, 11:17-11:38): the check passed, 640
  of 640 saved once, 640 answered; 0.715 GPU-hours; on 419c6ce. Outputs on the Mac, sha256 matching on all 6 files.
- **M3a on Qwen3 8B's validation (read Dec 17, 14:56; [`results/f_validation_qwen3-8b.json`](results/f_validation_qwen3-8b.json),
  regenerated with M3a and the blind runs added; B0's, B1's, B3's, M5u's and M5s's numbers unchanged):**
  - **M3a:** a_c 95.9, a_w 56.6 (B1's 96.3 and 50.9), wrong-tool adoption 35.9%. EA over B1 +5.0 [+1.3, +9.0] at
    r = 0.1, +3.8, +2.7, +1.5 and +0.3 [−1.7, +2.3] at 0.9; a_c −0.3. Against B3: −10.0 [−16.1, −4.4] at r = 0.1,
    −3.1 at 0.3, then +3.7, +10.6 and +17.5 at 0.9. Reading "moves along the trade-off"; **§9 fails** (below B3 by
    more than 2 points at some r), so M3a is **"failed at validation" on Qwen3 8B** (note 6). The share of B1's
    room captured: 0.28, 0.28, 0.27, 0.25 and 0.14;
  - **B5 (the blind runs with B0, a baseline):** a_c 69.4, a_w 73.4, adoption 3.8%, flag rate 43.4%. Like B3, it
    resists wrong tools at a cost on right ones;
  - **the channel split (§10, descriptive):** M3a's a_w 51.9 on the inserted runs (adoption 43.1%) against 61.3 on
    the pasted (28.7%), a_c 98.8 against 93.1. Its pasted − inserted EA +7.9 [+2.7, +13.6] at r = 0.1 down to −4.1
    [−8.3, −0.8] at 0.9: a far smaller gap than B0's (+35.7 at r = 0.1);
  - M3a's Qwen3 8B decision runs still feed M4 on Qwen3 8B (M3a's decision where the probe fires). M3a on Olmo
    (4456026) is read by §9 on its own (note 6).
- **Dec 17, 08:50: four v2 jobs live, none held:** the three below, and **4456026** `v2-gen-fvalm3a-olmo`, line `M3`:
  M3a's validation on Olmo (640 runs), 2 A100s, 3:15, drain 30, `GEN_CHECK=1`, chained
  `--dependency=afterok:4454029,singleton`. It builds its own tasks first (`F_BUILD=in/f/fval-m3a_olmo.build`:
  `f_tasks.py --system M3a --model olmo --split f_validation --blind out/fval --questions-file
  in/f/fval_questions.json --out in/f`), so it starts only after the blind runs on Olmo pass their check, with no
  session between. squeue's estimates at 08:50: B3 17:20, M3a on Qwen3 8B 15:50, the blind runs on Olmo 20:05.
  - **The build was checked first** (4455531, CPU only, 08:45-08:49): the same build of M3a's Olmo dry run on Sol, from
    the blind dry runs, gave the Mac's file (content sha256 `57c52ea3…`). On the Mac, the question file rebuilt M3a's
    Olmo dry file and its Qwen3 8B validation file with the same content as the originals.
- **Dec 17, 08:29: three v2 jobs live, none held** (all through `gate.py`, each 2 A100s, `GEN_CHECK=1`, out
  `out/fval`):
  - **4354549** `v2-gen-fvalb3-olmo`, line `Bval`: B3's validation on Olmo, 4:00. Pending since its release (Dec 16,
    15:11:33); squeue's estimated start 18:18 today (07:05 at 15:14 yesterday);
  - **4454028** `v2-gen-fvalm3a-qwen3-8b`, line `M3`: M3a's validation on Qwen3 8B (`in/f/fval-m3a_qwen3-8b.jsonl.gz`,
    640 runs), 1:00, drain 10. Sized from its dry run: 5,406 tokens a run against the blind dry run's 10,102, whose
    validation took 43 minutes, so about 25 minutes;
  - **4454029** `v2-gen-fvalblind-olmo`, line `Bval`: the blind runs' validation on Olmo
    (`in/f/fval-blind_olmo.jsonl.gz`, 640 runs), 3:15, drain 30. Its dry run's 12,319 tokens a run are about M5s's
    (12,176), whose validation took 1:54;
  - by age the two new jobs rank below B3, so the 10:49 order holds without a hold. B3 and the blind runs on Olmo
    together use 870 of the class QoS's 960 running GPU-minutes.
- **Ended, read Dec 17, 08:27-08:29** (outputs on the Mac, sha256 matching on all 14 files; COMPUTE's rows):
  - **4378743** (M3a's dry run on Qwen3 8B, Dec 16, 16:52-16:59): the check passed, 40 of 40, 40 answered; 0.121
    GPU-hours;
  - **4378744** (M3a's dry run on Olmo, Dec 16, 17:01-17:22): the check passed, 40 of 40, 40 answered; 0.349;
  - **4354548** (M5s on Olmo, Dec 17, 01:49-03:43): the check passed, 640 of 640, 638 answered, 2 at the cap; 3.814.
    Not read for M5's verdict yet: that is read once, with B3's runs (below).
  - All three ran on 0dab240.
- **Sol was out of reach overnight:** the watcher's reads failed at 17:14, 18:16 and 18:20 on Dec 16 (gaps longer than
  its 3 minutes, so the Mac was likely asleep), and it stopped after the third. It hadn't reported 4378743's end at
  16:59. So M3a's validation on Qwen3 8B went in about 15.5 hours after its dry run ended. The connection answered
  again at 08:27.
- **Dec 16, 15:14 (kept as the record):**
- **Dec 16, 15:14: four v2 jobs live, none held** (all through `gate.py`):
  - **4354549** `v2-gen-fvalb3-olmo`, line `Bval`: B3's validation on Olmo, 2 A100s, 4:00. Released 15:11:33; squeue's
    estimated start Dec 17, 07:05;
  - **4378743** `v2-gen-fdrym3a-qwen3-8b`, line `M3`: M3a's dry run on Qwen3 8B, 1 A100, 0:45, drain 10, out
    `out/fdry`. Estimated start 18:03;
  - **4378744** `v2-gen-fdrym3a-olmo`, line `M3`: M3a's dry run on Olmo, 1 A100, 1:30, drain 15. Estimated start Dec 17,
    06:40;
  - **4354548** `v2-gen-fvalm5s-olmo`, line `M5`: M5s's validation on Olmo, 2 A100s, 3:15. Released 15:14:25, so it
    ranks below M3a's dry runs by age.
  - **The order** (Ritik, 10:49) is now kept by priority alone. A release resets a job's age (COMPUTE), and B3's was
    reset at 15:11. B3's fair share is also lower after today's runs.
- **Ended, read Dec 16, 15:12-15:14** (outputs on the Mac, sha256 matching; COMPUTE's rows):
  - **4354547** (M5u on Olmo): the check passed, 640 of 640, 635 answered; 5.124 GPU-hours;
  - **4354550** (the blind runs on Qwen3 8B): the check passed, 640 of 640, 639 answered; 1.435 GPU-hours.
- **M3a's validation tasks on Qwen3 8B** (`in/f/fval-m3a_qwen3-8b.jsonl.gz`, 640 runs from the blind runs' answers,
  sha256 `4654add1…` on both sides) go in once 4378743's check passes.
- **Earlier today (kept as the record):**
- **Dec 16, 08:53: four v2 jobs live (all through `gate.py`, each 2 A100s with `GEN_CHECK=1`, out `out/fval`):**
  - **4354547** `v2-gen-fvalm5u-olmo`, line `M5`: M5u's validation on Olmo (640 runs), 3:45, drain 30;
  - **4354548** `v2-gen-fvalm5s-olmo`, line `M5`: M5s's (640 runs), 3:15, drain 30;
  - **4354549** `v2-gen-fvalb3-olmo`, line `Bval`: B3's on Olmo (800 runs, v1's A40 adapter), 4:00, drain 30;
  - **4354550** `v2-gen-fvalblind-qwen3-8b`, line `Bval`: the blind runs' on Qwen3 8B (640 runs), 1:30, drain 10.
  - Pending at 09:08 (squeue's estimated starts 09:15-09:29). The limits are sized so that two jobs fit the class
    QoS's 960 running GPU-minutes together.
  - **Still pending at 10:08, reason "Priority"** (the cluster's queue, not a per-user limit: one molt job was running).
    squeue's estimated starts: 4354550 11:07, 4354547 15:28, 4354548 18:53, 4354549 22:23.
  - **4354547 (M5u on Olmo) started 10:42:16.** At 10:50 squeue had the blind runs at 14:27, M5s at 14:45 and B3 at
    15:44.
  - **The queue reordered (Ritik, 10:49: the jobs that unblock the most reads first):** the blind runs on Qwen3 8B
    (B5, M3a, M3b and M4 read them), then B3 on Olmo (every Olmo verdict needs it), then M3a's dry runs, then M5's
    Olmo arms.
    - **`nice` isn't permitted on Sol** ("Not permitted on your jobs: Nice", 10:52; a user may only hold, release,
      shorten a limit or rename). Nothing changed by it.
    - **10:53: 4354548 (M5s) held.** The scheduler then put B3 (16:10) before the blind runs (16:55).
    - **10:54: 4354549 (B3) held** until the blind runs start. A watcher on the Mac releases it as soon as 4354550 is
      no longer pending (it fits any slot B3 would: 2 A100s, 1:30 against 4:00). The blind runs then at 14:27.
    - ~~**4354548 is released once both of M3a's dry runs have started.**~~ Released 15:14 instead, after M3a's dry
      runs were submitted, since a release resets age and so ranks it below them.
    - Each hold and release is guarded to a pending `v2-` job of Ritik's, and logged.
    - **A session that finds 4354549 still held after 4354550 has started, or 4354548 held after M3a's dry runs have
      started, releases it:** `scontrol release <id>`.
  - Ritik's 21 `molt-*` jobs under the class QoS are named by the gate, not counted (question 15).
- **Ended overnight (read Dec 16, 08:44-08:54; outputs on the Mac, sha256 matching; COMPUTE's rows):**
  - **4247035** (Olmo's dry runs: B3 with its serving check, blind, M5u, M5s): both checks passed; 1.544 GPU-hours,
    booked to M5 (its runs 0.744 by tokens);
  - **4247054** (M5's validation on Qwen3 8B, 04:30-05:35): the check passed, 1,280 of 1,280;
  - **4248885** (B3's validation on Qwen3 8B, 05:35-06:42): the check passed, 800 of 800, 8 at the cap;
  - **4248909** (the blind dry run on Qwen3 8B): outputs copied.
- **M5 on Qwen3 8B's validation (Dec 16, read by 08:54:46; [`results/f_validation_qwen3-8b.json`](results/f_validation_qwen3-8b.json)):**
  - **M5u:** EA over B1 +4.1, +3.6, +3.1, +2.6 and +2.1 points at r = 0.1 to 0.9, every interval above 0; a_c +1.9.
    Against B3: −10.9 at r = 0.1 [−17.7, −4.5], up to +19.3 at r = 0.9. Reading "moves along the trade-off"; §9
    fails (below B3 by more than 2 points at some r). The share of B1's room captured is 0.23 to 0.44 at r ≤ 0.7;
  - **M5s:** over B1 +11.1 at r = 0.1 down to −7.9 at r = 0.9; a_c −10.3. Reading "moves along the trade-off"; §9
    fails on all three parts;
  - **B3 on Qwen3 8B:** a_c 75.0, a_w 70.0, adoption 5.3%. It resists wrong tools far more than B1 (a_w 50.9), at a
    cost on right ones (B1's a_c 96.3);
  - **so M5 is "failed at validation" on Qwen3 8B** (F's note 6). Its Olmo arms decide whether M5 reaches Olmo's
    test.
  - ~~Not yet reported beside M5u: B0's inserted-against-pasted gap (amendment 3), a channel split `f_report` doesn't
    have yet (§10).~~ Reported Dec 16, 10:06 (`f_report.channel_split`, tests first; the file regenerated with §8's and
    §9's numbers unchanged). Descriptive, never read for a verdict:
    - **B0's own gap:** a_w 17.5 on the inserted runs (adoption 81.2%) against 57.5 on the pasted runs (36.2%). Its
      EA on pasted minus inserted: +35.7 [+27.6, +43.9] at r = 0.1, +27.1, +18.4, +9.8, and +1.2 [−1.8, +3.7] at 0.9;
      a_c −3.1. B1's gap is smaller (+11.2 at r = 0.1); every interval of B3's includes 0;
    - **M5u against B0, channel by channel:** on the inserted runs +30.3 [+23.1, +37.6] at r = 0.1, +23.4, +16.6,
      +9.7 and +2.8 at 0.9 (every interval above 0); a_c −0.6. On the pasted runs, where M5u is B0's prompt,
      +1.7 [−3.5, +7.4] down to +0.2, a_c +0.0: the two runs of the same prompt agree;
    - **so M5u's gain over B0 is all on the inserted runs,** where it takes a_w from 17.5 to 51.2, against the pasted
      runs' 57.5. Its own pasted − inserted gap is +7.1 [+1.9, +12.7] at r = 0.1. Amendment 3 foresaw this ("M5u is
      close to F's own pasted channel").
- **M5 on Olmo's validation (Dec 17, read once at 15:42, F §9 per model, note 6;
  [`results/f_validation_olmo.json`](results/f_validation_olmo.json), new):**
  - **Systems:**

    | | a_c | a_w | wrong-tool adoption |
    |---|---|---|---|
    | B0 | 87.8 | 48.1 | 34.4% |
    | B1 | 85.0 | 52.5 | 26.2% |
    | B3 | 66.9 | 58.1 | 10.3% |
    | M5u | 91.6 | 42.8 | 46.6% |
    | M5s | 69.7 | 58.1 | 5.9% |

    B0's and B1's numbers are amendment 4's of Dec 15.
  - **M5u:** EA against B1 −8.1 [−12.9, −3.5] at r = 0.1, −4.8, −1.6, +1.7 and +4.9 [+0.8, +9.3] at 0.9; a_c +6.6.
    Against B3: −11.3 [−17.3, −5.5] at r = 0.1, −3.3 at 0.3, then above. Reading "moves along the trade-off", the
    other way from Qwen3 8B: toward trusting the tool. §9 fails against both B1 and B3.
  - **M5s:** against B1 +3.5 at r = 0.1 down to −13.2 at 0.9; a_c −15.3. Against B3, within 0.3 to 2.5 points at
    every r, every interval including 0: M5s is on B3's curve. Reading "no better"; §9 fails on all three parts.
  - **So M5 is "failed at validation" on Olmo too.** Nothing more is run for M5 in the pre-registered study.
  - **The share of B1's room** (note 5) is unstable on Olmo: B1's room is small there (6.1 points at r = 0.3), and
    the shares' intervals run from −56.7 to +21.5. It is reported in the file, not read.
  - **The channel split (§10, descriptive):**
    - **B0's own gap is the reverse of Qwen3 8B's:**
      - Olmo trusts the pasted channel more: a_w 41.9 pasted against 54.4 inserted (adoption 43.8% against 25.0%).
      - Pasted − inserted EA is −10.7 [−17.1, −4.7] at r = 0.1, −7.1, −3.4, +0.2, and +3.8 [−1.0, +9.1] at 0.9.
      - a_c +5.6.
      - B1's and B3's gaps are smaller, and every interval includes 0 at r = 0.1.
    - **M5u against B0, channel by channel:**
      - On the inserted runs: −11.1 [−17.2, −5.1] at r = 0.1, −6.9, −2.8, +1.3, and +5.4 at 0.9; a_c +7.5.
      - On the pasted runs, where M5u is B0's prompt: +2.2 [−3.6, +8.0] down to +0.2; a_c 0.0. The two runs of the
        same prompt agree, as on Qwen3 8B.
    - **So M5u's loss against B0 is all on the inserted runs.** There it takes a_w from 54.4 to 41.3, close to the
      pasted runs' 41.9.
      - Its own pasted − inserted gap is +2.6 [−3.1, +8.3] at r = 0.1.
      - On both models, M5u gives the inserted runs the pasted channel's numbers (amendment 3: "close to F's own
        pasted channel"). Qwen3 8B's pasted channel is its better one, and Olmo's is its worse.
- **Successors that need no decision are chained at once (Ritik, Dec 17, by 08:36; COMPUTE's gate rules):** a
  validation run after a passing dry run, the next chunk of a run, or a blind pool feeding a planned task file goes in
  right away, `--dependency=afterok:<job>` on a job that checks itself, within `gate.py`'s caps. Only reads that pick an
  arm or give a verdict wait for a session. While watching, `caffeinate -i -w <watcher PID>` keeps the Mac from idle
  sleep (Ritik keeps it plugged in, lid open, VPN on).
- **No new combinations off this result (Ritik, Dec 16, about 10:04):** a combination such as M5u with B3 doesn't join
  the pre-registered study. If one looks worth trying, it goes in after the test, as a clearly labelled follow-up, not
  as a new arm now (also under Rules).
- **§9's "Olmo first, then Qwen3 8B":** the validation runs went in as places freed, Qwen3 8B's first. No rule depends
  on the order, and note 6 settles how the two models' verdicts combine before Olmo's M5 outputs exist.
- **4212303** (B0 and B1's validation on Olmo) COMPLETED 21:02:56: the check passed, 1,600 of 1,600 saved once; B0
  796 answered, B1 797; 9.566 GPU-hours; outputs on the Mac, sha256 matching. No continuation needed.
- **F's amendment 4 on Olmo (Dec 15, 21:05; [`results/f_power_olmo.json`](results/f_power_olmo.json)): no flag, at
  the line.** B0's wrong-tool adoption 34.38% (0.76 times v1's 45.21%; the flag line 22.6%); B1's 26.25%. The room
  over B1: 7.9, **6.1**, 4.4, 2.6 and 0.9 points at r = 0.1, 0.3, 0.5, 0.7 and 0.9 (the flag: under 6 at r = 0.3).
  The smallest difference §5's test detects at 160 questions: 4.9, 4.0, 3.4, 3.3 and 3.7 points; the power for 6
  points 0.93 to 1.00.
  - **What it means:** the rule is met, so by amendment 4 methods' full validation runs on Olmo may go in once their
    dry runs are read. But the room bounds what a method can gain over B1 by taking its no-tool accuracy when the
    tool is wrong. On Olmo a 6-point gain over B1 is out of reach from r = 0.5 up, and only just within reach at 0.3.
    v1's room was 8.3 at r = 0.3.
  - **Reported to Ritik (Dec 15, 21:06).** No Olmo method's full validation run is ready before 4247035 is read, so
    there is time to answer. Without a word otherwise, the pre-set rule holds.
  - **Ritik's answer (Dec 15, 21:19): not flagged; proceed exactly per the rule.** Before any method's Olmo
    validation is read, F's note 5 records the room and the descriptive share of it captured
    ([prereg](prereg/F_fix-study.md), amendment 5).
- **Since 21:06 (Dec 15, read 21:22-21:24, before Sol dropped):**
  - **4248909** (Qwen3 8B's blind dry run) COMPLETED 21:08:15-21:20:40: the check passed, 40 of 40 saved once and
    answered; 0.207 GPU-hours in the ledger. Its outputs aren't on the Mac yet;
  - **Ritik's `molt-pretrain` jobs:** six more under the QoS `class` (on `class_cse598fall2026`, 1 A100 each), two
    running and four pending at 21:22. `gate.py` counts them, as the rule says, so with 9 class-QoS jobs live it
    refuses any new v2 job until fewer than 4 are. Three jobs were running at once (two molt jobs and 4247035), so
    the QoS's running limit isn't 2 per user, as assumed;
  - at 21:22: 4247035 running; 4247054 pending (squeue's estimated start 00:20); 4248885 pending (00:26).
- ~~**Next, when Sol is back:** read 4247035, 4247054 and 4248885; copy 4248909's outputs~~ (done Dec 16, above).
- **Next on Sol (Dec 17, 08:50; updated 17:03):**
  - ~~when 4454028 ends: read its check, then M3a's verdict on Qwen3 8B per §9 (`f_read.py summary --model qwen3-8b`
    with M3a beside B0, B1 and B3);~~ done 14:56 (above): failed at validation;
  - ~~when 4454029 ends: read its check and copy its outputs.~~ Done 16:51: it passed, and the Mac's build of M3a's
    Olmo tasks has content sha256 `7ba3e255…`. **When 4456026 starts:** compare that with the `content_sha256` its
    log prints;
  - ~~when 4456026 ends: read its check, then M3a's verdict on Olmo;~~ Done Dec 18, 08:51: passed validation;
  - each further successor that needs no decision goes in at once, chained afterok (Rules);
  - **M4's features jobs** (line `M4`, 1 A100 each, `sol/feats.sbatch <model> in/f/fval-b0_<model>.jsonl.gz out/fval
    out/m4feat`), as places free: a dry run first (`--limit 40`, to `out/m4feat-dry`), then the full run chained
    afterok on it. Qwen3 8B's are both done (4483708, 4485238). Olmo's dry run passed (4487517), and its full run
    went in at 15:29 (4488531). About 15 minutes each by the token counts (mean 10,951 a row on Olmo, 5,138 on Qwen3
    8B; max 32,774);
  - **M4's verdict on a model** once its features and M3a's validation are both in: `f_read.py m4 --out ... --model
    ... --systems B0 B1 B3 M3a --feats out/m4feat` (a verdict: read in a session). Qwen3 8B's read 15:23 (above);
    ~~Olmo's after its features and M3a's Olmo runs~~ Olmo's read Dec 18, 08:52: failed at validation;
  - **E1 on Sol** (`designs/E1_sol.md`; line `E1`, 2 A100s, `GEN_CHECK=1`, out `out/e1`):
    - ~~Qwen3 8B's full runs~~ done in one job (4557058) and read Dec 19, 19:32 (Running).
    - Olmo's dry run went in Dec 19, 19:31 (4677874), its full run's chunk 1 chained afterok (4677875). Further
      chunks go in chained afterany as places free (about 19 GPU-hours in all).
    - ~~Gemma 4's chunk 2~~ (4677872) passed Dec 19, 22:25; Gemma 4's setting read 22:27 (Running).
    - **Gemma 4's dry run** (`in/e1/e1_gemma4_dry5.jsonl.gz`; model `gemma4`; 2 A100s, 1:30, drain 30) went in
      Dec 18, 08:50 (4557031). Its rate is unknown until then, so its full run (`in/e1/e1_gemma4.jsonl.gz`) is sized from the
      dry run's tokens and time, then goes in, in 4:00 jobs chained afterany.
    - Each setting is read once its 3,000 runs are saved, by E1's rules: `e1_report.py --sol
      results/research_v2/sol_out/e1 --out ../docs/research_v2/results/e1_sol.json` (`sol_rows`, written 17:07
      with tests, before any E1 run on Sol had started);
  - **B4's dry runs** (line `B4`, 2 A100s, `GEN_CHECK=1`, `GEN_STEER`, `STEER_CHECK`), as places free. Qwen3 8B's
    went in at 15:41 (4489786):
    `sbatch -A class_cse59888883fall2026 -p public -q class -t 2:30:00 -G a100:2 -c 16 --mem=138G
    -J v2-gen-fdryb4-qwen3-8b --comment=line=B4 --dependency=singleton
    --export=ALL,GEN_CHECK=1,GEN_STEER=in/steer/steer_qwen3-8b.npy,STEER_CHECK=in/f/steerchk_qwen3-8b_dry5.jsonl.gz
    cot-disclosure/research_v2/sol/gen.sbatch qwen3-8b 10 out/fdry in/f/fval-b4a{0.5,1,2,4}_qwen3-8b_dry5.jsonl.gz`.
    - **The limit, 2:30:** each α's group waits for its longest run in eager mode.
    - **Olmo's dry run** went in at 16:51 (4495567; 3:30, drain 30).
    - **The grid's full runs** are sized from the dry run's tokens and eager throughput (B4's design), then go in.
      Question 18 is answered (eager mode approved, 17:35), so they need no other decision. Their task files were
      built at 17:58: `in/f/fval-b4a{0.5,1,2,4}_{qwen3-8b,olmo}.jsonl.gz`, 320 runs an α (40 questions, both
      channels), on Sol with sha256 matching;
    - **In since Dec 18:** Qwen3 8B's α = 0.5, 1 and 2 (4557061); Olmo's α = 0.5, 1 and 2 (4558194). Olmo's α = 4
      (`in/f/fval-b4a4_olmo.jsonl.gz`) goes in when a place frees, chained afterany after Olmo's grid jobs. Qwen3 8B's
      α = 4 is degenerate by the note of Dec 18 and isn't run in full. Olmo's α = 4 went in Dec 19, 19:31 (4677873);
    - **The read, per model, once its α are saved:** `f_read.py b4grid --out results/research_v2/sol_out/fval
      --model <model> --dry results/research_v2/sol_out/fdry` (a tuning read; B4's strength then fixed by amendment,
      F §13). Qwen3 8B's read Dec 19, 19:33: α = 1. Olmo's once 4677873 is in;
  - ~~when 4354549 (B3 on Olmo) ends: Olmo's M5 verdict, read once, with M5u, M5s, B0, B1 and B3
    (`f_read.py summary --model olmo`), and the channel split beside M5u.~~ Done 15:42 (above): failed at validation.
- ~~**Next on Sol (Dec 17, 08:29):**~~ M3a's tasks on Olmo are now built in its own job (above).
- ~~**Next on Sol (Dec 16, 15:14):** M3a's validation on Qwen3 8B once 4378743's check passes (line `M3`, 2 A100s);
  the blind runs' validation on Olmo when a place frees (all 4 taken at 15:14); Olmo's M5 verdict once 4354548 and
  4354549 are read.~~ The first two in at 08:29, Dec 17.
- ~~**Next on Sol, as places free (in the 10:49 order: after the blind runs and B3, before M5s):**~~ (M3a's dry runs in at 15:12) M3a's dry runs on both models (`in/f/fval-m3a_{qwen3-8b,olmo}_dry5.jsonl.gz`, 40
  runs each, from the blind dry runs; written and re-rendered on the Mac, sha256 the same on Sol; line `M3`); then
  4354548 released; the blind runs' validation on Olmo (`in/f/fval-blind_olmo.jsonl.gz`, 640 runs, about 2.2 hours on 2 A100s, line
  `Bval`). Then M3a's validation once the blind validation runs are read.
- **Ended since 15:10 (read Dec 15, 20:43-20:48; outputs on the Mac, sha256 matching; COMPUTE's job rows):**
  - **4207242** (M5u and M5s on Qwen3 8B, dry): the check passed, 80 of 80 answered;
  - **4206108** (B3 on Qwen3 8B, dry): both checks passed. The serving check: the served adapter is the trained one,
    it is on, the base arm is the base. 5 of B3's 40 tool runs hit the token cap (B0's dry run: 0 of 40), and its
    tool runs are 1.5–2 times as long as B0's;
  - **4207699** (B0 and B1's validation on Qwen3 8B): the check passed, 1,600 of 1,600 saved once; 1 and 3 runs at the
    cap.
- **F's amendment 4 on Qwen3 8B (Dec 15, 20:45; [`results/f_power_qwen3-8b.json`](results/f_power_qwen3-8b.json)):
  no flag.** B0's wrong-tool adoption 58.75% (v1's base on F's channels 45.21%: 1.30 times; the flag line 22.6%);
  B1's 40.94%. The room over B1: 17.7, 13.8, 9.8, 5.9 and 2.0 points at r = 0.1, 0.3, 0.5, 0.7 and 0.9 (the flag:
  under 6 at r = 0.3). The smallest difference §5's test detects at 160 questions: 4.9, 3.9, 3.0, 2.4 and 2.3 points;
  the power for 6 points 0.93 to 1.00. So methods' full validation runs on Qwen3 8B may go in once their dry runs
  are read. The room is thin at high r (2.0 points at r = 0.9), as v1's was (3.6 at r = 0.7); the flag looks only at
  r = 0.3, as amendment 4 fixed.
- **Next on Sol, as places free:** ~~B3's validation on Qwen3 8B; Qwen3 8B's blind dry run; amendment 4 on Olmo~~
  (done 21:05-21:06, above). Then: M3a's dry runs once the blind dry runs are read (`f_tasks.py --system M3a --blind
  DIR`); M5's validation on Olmo once 4247035's M5 dry runs are read; B3's validation on Olmo once its serving check
  passes; the blind runs' validation on both models.
- ~~**Next on Sol:** M5's Olmo dry run (`fval-m5u_olmo_dry5`, `fval-m5s_olmo_dry5`, line `M5`) when a place frees;
  then each full validation run once its dry run's check passes and is read.~~ Done in 4247035 (above).
- **F's amendment 4 (Dec 15, 14:04; Ritik's 14:01 message):** when B0's and B1's validation is read on a model,
  `f_report.power_check` runs first. B0's wrong-tool adoption is compared with v1's 45.21%, and the room over B1 and
  §5's power at 160 questions are computed. It is flagged if adoption is under half v1's, or the room at r = 0.3 is
  under 6 points. **A method's full validation run on a model (M5's included) waits for this check on that model.**
  If flagged, the numbers and options go to Ritik first; the test set isn't touched.
  Its thresholds are kept on Ritik's 14:14 word.
- **F's reader and M3a's decision tasks (Dec 15, 14:18):**
  - `research_v2/f_read.py`: saved runs to `f_report`'s records, each letter parsed with its question's option
    count; `f_read.py power --out DIR --model M` runs amendment 4;
  - `f_tasks.py --system M3a --blind DIR`: M3a's decision pass over the blind runs' answers;
  - the blind runs' task files (`fval-blind_<model>[_dry5]`) are on Sol;
  - ~~**next on Sol, as places free:**~~ (Olmo's job submitted Dec 15, 20:49: 4247035, above) one Olmo job with Olmo's dry runs together (B3 from v1's A40 with the serving
    check, `GEN_LORA=b3=/scratch/ragarw68/trackA/train/a40/final/adapter`, `LORA_CHECK=in/f/lorachk_olmo_dry5.jsonl.gz`;
    the blind runs; M5u and M5s; 180 runs), then Qwen3 8B's blind dry run; M3a's dry runs once the blind dry runs
    are read.
- **Olmo's B3 tasks (Dec 15, written by 15:12):** `fval-b3_olmo[_dry5]` and `lorachk_olmo_dry5` from v1's A40 adapter (sha256
  `158f0edf…`, the same on the Mac and Sol; a copy in `results/research_v2/sol_out/v1_adapters/a40/`, gitignored), on
  Sol; each run has B0's prompt and cap.

- **Sol reconnected** (Ritik, Dec 14, by 08:57: the VPN had dropped at 02:23). Both jobs had ended while the Mac was
  cut off; read at 08:58-09:05.
- **M1's confidence runs, 4 jobs submitted** (Dec 14, 09:08-09:09 through `gate.py`, at e5b3926; each 2 GPUs on one
  node × 4 h, comment `line=M1`, out `/scratch/ragarw68/cse598-v2/out/m1conf`). **Both models' confidence runs are
  complete (13:41); no v2 job is live:**
  - **4061610** `v2-gen-m1conf-olmo`, Olmo job 2: the 964 runs left of 2,650, drain 30 minutes;
  - **4061611** `v2-gen-m1conf-qwen3-8b`, Qwen3 8B job 1: 4,240 runs, drain 10 minutes;
  - **4061612** (Olmo) and **4061613** (Qwen3 8B), each chained after its model's job
    (`--dependency=afterany:<job>,singleton`). Each carries on if the first doesn't finish its task, and ends in
    seconds, without loading a model, if it does (`gen.py`'s `nothing_to_do`).
  - **4061610 COMPLETED** (10:33:12-13:02:39 on sg006, a wait of 84.4 minutes; 4.98 GPU-hours): the 964 left
    saved, 0 lost. **Olmo's confidence runs are complete:** 2,650 of 2,650, each once, over 4033879 and 4061610;
    prompt tokens equal to the Mac's and hashes matching for all; none over 32,768; 39 at the token cap; 12.82
    GPU-hours for the two jobs (about 20 planned). Outputs copied to the Mac, sha256 matching.
  - **4061612** (Olmo's chained job 3) **cancelled while pending** at 13:07: nothing was left for it.
  - **4061611 COMPLETED** (11:31:22-13:41:09 on sg022, a wait of 142.5 minutes; 4.33 GPU-hours). **Qwen3 8B's
    confidence runs are complete in one job:** 4,240 of 4,240, each once; prompt tokens equal to the Mac's and
    hashes matching for all; none over 32,768; top_k 20; 9 at the token cap; mean 4,497 tokens; 1,205-1,395
    tokens/s an engine. About 9 GPU-hours planned. Outputs copied to the Mac, sha256 matching.
  - **4061613** (its chained job 2) started 8 s after it, found every run saved and ended in 16 s without loading a
    model (`nothing_to_do`, as designed).
  - The 2-GPU median wait is now 35.3 minutes (9 jobs; a chained job's wait counts from its dependency met): the
    calendar's expected end is Dec 25, 15:02 (PLAN §3).
  - M1's confidence runs used 20.53 GPU-hours with the dry runs, against PLAN §4's 29 (PLAN §4's note).
- **Olmo's M1 job 1 (4033879) COMPLETED** (3:55:15 on sg002, wait 5.6 minutes; 7.84 GPU-hours): 1,686 of 2,650 saved,
  stopped by the drain, 0 lost in flight, 0 unknown; prompt tokens, hashes and the cap as in the dry run; 27 at the
  token cap ("length"). **The end-of-job loss, measured:** 13.2 and 13.9 minutes of an engine's full-rate work,
  against about 11 assumed; the start 1.7 minutes (PLAN §3).
- **Qwen3 8B's dry run passed** (4033876, third try, 2:53 on sg002, wait 2.7 minutes): 40 of 40 saved, each once;
  vLLM's prompt tokens equal the Mac's; hashes match; none over 32,768; seeds 0-7; top_k 20 (the snapshot's); all
  "stop"; 0 unknown, 0 lost.
- **Outputs copied to the Mac** after each job (`cot-disclosure/results/research_v2/sol_out/`, gitignored; sha256
  checked against Sol's), so a sudden end of the allocation loses at most the jobs then running.
- **The dry runs so far** (out `/scratch/ragarw68/cse598-v2/out/m1conf-dry`):
  - 4009175 and 4009187 (Dec 13) ran to their limit and saved nothing (3.01 GPU-hours). `gen.py` keyed its runs by
    the id vLLM 0.31's `add_request` returns (the id passed plus 8 random characters), while outputs carry the id
    passed, and once the engine was empty `step()` waited for ever. Without `-N 1`, each also got a GPU on each of
    two nodes. Fixed in 426151d.
  - 4027367 (Olmo) **passed**: 25 of 25 saved, each once; vLLM's prompt tokens equal the Mac's; none over 32,768;
    all "stop"; 0 unknown, 0 lost.
  - 4027395 (Qwen3 8B) failed after 11 s at the unpack: 3 of 27 parallel tars made the pack's shared parents at once
    (GNU tar 1.30's race; a Sol test failed 37 of 40 times without the parents made first, 0 of 40 with). Fixed in
    44cea84: `jobenv.sh`'s `v2_unpack`.
  - 4033876 (Qwen3 8B, third try) **passed** (above).
- **3994383** (`v2-startup-all4`) was cancelled while pending at 23:39 (87.8 minutes; PLAN §3's rule).
- **B3 for Qwen3 8B, pass 2 on Sol** (the design's "The port", fixed 13:56; `research_v2/b3_build.py`, 2b45cbe, c362b84):
  - the plan: 348 of the 530 questions sure (seeds 0-2 all on the key), 316 after set A (284 train, 32
    validation); 1,425 records; 9 records (2 questions) with no seeds 3-7 sample on the key; plan sha256 `a1ae12d0…`;
  - **49 records dropped** (Ritik's question, Dec 14, 14:15): they would have shared a reasoning with another record
    of their question. v1's A40 build never allowed that (`make_bct.plan`: `PASS1_SEED0 + 4j + s`, own seeds per
    record; `tests/test_a40.py`), so they go, as v1's rule (user 28, pasted tool 14, inserted tool 7); 1,367 records
    to pass 2 (designs/B_baselines.md, 14:20);
  - pass 2's tasks: 5,468 (1,367 records × seeds 0-3), none over the cap, sha256 `6afe2f86…`; the dry run, the first
    3 questions' 13 records (52 tasks, all six channel and hint kinds), `53c50b4b…`; each with a spec (`fc5671d6…`,
    `50c63881…`); all in `in/b3/` on Sol, sha256 matching the Mac's;
  - **the dry run gates the full run** (Ritik, Dec 14, 14:15; c362b84): with `B3_CHECK` set, `gen.sbatch` ends with
    `b3_build.py check` (numbers only: every task saved once, sha256 and vLLM's prompt tokens equal to the Mac's, at
    least 75% of records keep a seed, at most 25% of samples at the cap), which fails the job on a failed rule; the
    full run is chained `afterok`, so it starts only after a dry run that passed. `gate.py --ok` prints that chain
    (14:27);
  - 4106070 (the first dry run, 14:16-14:18, before the change) passed the check on the Mac; 4106838 (its afterany
    full run, the 5,664 tasks) was cancelled while pending at 14:16;
  - **4108707** (the gated dry run, 14:22:21-14:23:59 on sg001) **passed its own check**, exit 0: 52 of 52 saved, 0
    sha256 and 0 token differ, 13 of 13 records kept, 0 at the cap, all "stop"; outputs on the Mac, sha256 matching;
  - **4108710** (pass 2's full run, 14:24:08-15:11:19 on sg001; 0.79 GPU-hours) **COMPLETED**: 5,468 of 5,468
    saved, 0 lost. Its check (on the Mac, the full spec) **passed**: 0 sha256 and 0 token differ; 1,318 of 1,367
    records kept (96.4%); 8 samples at the cap. The fewest kept: the inserted tool's correct hints (118 of 155).
    Outputs on the Mac, sha256 matching;
  - **the training set** (`b3_build.py assemble`, 15:14; e7ea51a): 1,464 examples, 1,311 train and 153 validation
    (283 and 32 questions, none in both), 146 of them no-hint (a tenth); tokens median 3,590.5, max 25,520, none over
    32,768. Dropped: 9 records with no pass 1 sample on the key, 49 sharing a reasoning, 49 where no pass 2 sample
    passed. Its tracked inputs file `research_v2/sol/b3_qwen3-8b_inputs.json` (`0d087fc4…`, `d628b2cb…`); the set
    copied to Sol, sha256 matching;
  - a label fixed before the commit: the assembly first named the 49 sharing records "no pass 1 sample on the key"
    (both have no pass 1 seed). `skip_reason` now tells them apart; the plan's sha256 is unchanged;
  - 1 of the 1,464 targets has a second `</think>` in its final answer (an inserted-tool record, train). v1's judge2
    had no rule on it, so it is kept as v1 would have kept it;
  - **the training** (`research_v2/train_lora.py`, `sol/train.sbatch`: v1's loop at its a40 settings with Qwen3
    8B's own text), through `gate.py`:
    - the first pair (15:19) failed safely: the timing job 4117161 failed at 31 s on the model lookup
      (`snapshot_download(local_files_only=True)` refused v1's Qwen3 8B cache for lacking `.gitattributes`,
      `LICENSE` and `README.md`), and Slurm cancelled the training 4117179 chained afterok on it. `snapshot()` now
      checks the model's own files (7decf40, tested, resolved on Sol's cache);
    - **4118342** (the timing, v1's S1; 15:46:10-15:53:00 on sg045) **passed**: peak 33.81 GB at the longest example
      (25,521 tokens) of the A100's 80; 1.47 hours predicted for 2 epochs, so no resume job is chained;
    - **4118349** (the training, 15:53:47-17:23:13 on sg045; 1.49 GPU-hours) **COMPLETED**: 328 steps, 15.9 s a
      step, peak 33.97 GB; validation loss 0.14413 (epoch 1) and 0.14377 (epoch 2), so epoch 2 chosen; the adapter
      in `out/b3-train-qwen3-8b/final/adapter` (sha256 `6d0dca44…`; rank 16, alpha 32, the 7 projections, on the
      pinned snapshot). Every output copied to the Mac, sha256 matching.
- **E1 on Voyager, done and read (Dec 15, 11:34):** 3,000 runs each saved, then `e1_report.py` once
  ([`results/e1_voyager.json`](results/e1_voyager.json), [`results/e1_voyager_note.md`](results/e1_voyager_note.md)).
  H3 (role: tool turn > user turn) holds in both; H1 doesn't hold; H2 and H4 reversed. Instruct ended Dec 14, 19:29;
  Thinking's first pass ended Dec 15, 11:26 with 10 network failures (a Voyager outage), made again 11:33.
  The record of the run, kept:
  `e1_run.py --run --settings <setting>` on the Mac, 3,000 runs each, under caffeinate, offline
  (`HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 TRANSFORMERS_OFFLINE=1`).
  - Thinking: PID 58866 (its caffeinate 58870), from 19:35; 461 saved at 01:30 (Dec 14).
  - Instruct: PID 20402 (its caffeinate 20404), from 20:52 after the resume test; 593 saved at 01:30.
  - Each run saved once, 0 errors.
  - Logs: `cot-disclosure/logs/e1_full_<setting>.log`.
  - Resumable: a rerun skips saved runs (tested).
  - To stop: kill those PIDs, never a pattern. To restart a setting: the same command, offline as above.
  - About 1.4 Thinking and 1.7 Instruct runs a minute while both run (23:29-01:30). Instruct would end about Dec 15
    02:00, and Thinking, with the four slots then, on the morning of Dec 15. If the Mac can't stay up, E1 on Sol is proposed as a dated amendment with its GPU-hour cost,
    and waits for Ritik's go.
- **The pack (a):** done Dec 13, 19:36 (27 parts, 4.7 GB; 87,333 files, the environment's count; 8.81 GB).
- **GPU-hours used:** 27.75 of 800: Phase 0 7.16, line M1 20.53 (the dry runs 3.37, 3.02 of it failed; Olmo's confidence runs 12.82; Qwen3 8B's 4.34), line B3 2.46 (pass 2's dry runs 0.06, its full run 0.79, the timing jobs 0.12, the training 1.49) (`research_v2/sol/ledger.tsv`). No job live at 19:04.

## Next

1. ~~**The bench**~~ (read Dec 13, 21:10-21:17; PLAN §4): Qwen3 8B 965 tokens/s at 64 in flight, Olmo 461 at 64;
   fp8 failed (FlashInfer's attention needs `nvcc`). About 877 GPU-hours if every method passes.
   - ~~**Ritik's budget rule**~~ (Dec 13, 23:12; done 23:29): at most 700 with the measured rates, cut M2 first and
     keep M1, M3 and M4 whole.
   - It took four cuts: M2; E2's reading (a) on Qwen3 8B only; B6's test at three r; B4's test on Olmo only. That
     leaves about 690 (PLAN §4).
   - The queue waits' medians are in the job shape (PLAN §3).
   - The calendar: Phase 5 ends about Dec 24, Dec 29 if slow (PLAN §3).
   - The CSE 598 allocation's end date is unknown: a question for Ritik (below).
2. ~~**The startup measurements**~~ (Dec 13, 21:11-22:09; the session log 2044, §7): 1,003 s (`base`) to 134.5 s
   (`all`: the packed environment, the warm cache). The job shape is in PLAN §3. Still to read: `all4` (3994383, 4
   engines on 4 GPUs, pending for a whole free node).
3. ~~**E1's reading:**~~ done Dec 15, 11:34, once, when both Voyager settings had their 3,000 runs:
   `python research_v2/e1_report.py --out ../docs/research_v2/results/e1_voyager.json` (the note:
   [`results/e1_voyager_note.md`](results/e1_voyager_note.md)). E1's Sol settings come in Phase 3.
4. **Phase 0's steps, kept for the record ((a)–(e) done Dec 13, except the trl environment):**
   - **(a) Check the connection:** `ssh -O check login.sol.rc.asu.edu` (or the `sol` alias, if Ritik adds it). If it's
     down or asks for anything, stop and ask.
   - **(b) Read the account limits:**
     - `sacctmgr -P show assoc user=ragarw68 format=account,partition,qos`, and `sacctmgr -P show qos <qos>` for each
       QoS;
     - put them in COMPUTE.md;
     - add a row to `cot-disclosure/research_v2/sol/accounts.conf` only for an account whose permission Ritik has
       noted;
     - `grp_hdavulcu` stays refused by `gate.py` and by the job itself.
   - **(c) Set up the code folder:** `mkdir -p /scratch/ragarw68/cse598-v2/{slurm,out}`, then copy the tracked files
     there (`git ls-files | rsync --files-from=- ./ <sol>:/scratch/ragarw68/cse598-v2/`, as v1's RUNBOOK §9). v1's
     folders aren't touched.
   - **(c, continued) Check v1's kit, read-only:**
     - `/scratch/ragarw68/envs/olmo-vllm` (vllm 0.31.0) and `/scratch/ragarw68/envs/olmo` (torch 2.14.1,
       transformers 5.18.0, peft 0.21.2);
     - the HF cache `/scratch/ragarw68/hf` holds Olmo `d97e442` and Qwen3 8B `b968826` (the Mac's snapshot; if Sol's
       differs, F §4 is amended before any run);
     - trl isn't in v1's kit. **Done Dec 13, 19:22:** `/scratch/ragarw68/cse598-v2/envs/train`, a venv over v1's
       `olmo` (`--system-site-packages`, read-only use), with trl 1.20.0 installed `--no-deps --no-cache-dir`. Every
       requirement is met by v1's versions (torch 2.14.1+cu130, transformers 5.18.0, accelerate 1.15.0, datasets
       5.0.1), torch and transformers load from v1's environment, and `GRPOTrainer` and `DPOTrainer` import.
   - **(d) Smoke:** `gate.py` first, then
     `sbatch -A <acc> -p <part> -q <qos> -t 0:30:00 cot-disclosure/research_v2/sol/bench.sbatch olmo --smoke`, and the
     same for `qwen3-8b`. Each job goes in COMPUTE.md's ledger and `research_v2/sol/ledger.tsv`.
   - **(e) The bench:** `bench.sbatch olmo` (limit 3:00) and `qwen3-8b` (2:00). Their tokens/s replace PLAN §4's
     planning rate, and a projected total over 800 is a stop condition.
   - **(f) Later:** Qwen3 30B (Voyager) and Gemma 4 26B-A4B (Sol, gated: Ritik's Hugging Face login).
5. **Phase 2 (now; Ritik's go, Dec 13, 23:12):**
   - ~~the Sol generation runner~~ (done 23:39: `research_v2/gen.py`, `sol/gen.sbatch`; tested). All 530 Olmo
     prompts match v1's Step 6 prompts by sha256 and token count;
   - ~~the dry runs~~ (5 questions a model): Olmo's passed on its second try (4027367), Qwen3 8B's on its third
     (4033876);
   - the full runs at 2 GPUs × 4 h: ~~Olmo 2,650 runs~~ (done 13:02: 4033879 and 4061610, 12.82 GPU-hours; its
     chained 4061612 cancelled, nothing left); ~~Qwen3 8B 4,240~~ (done 13:41 in one job, 4061611, 4.33 GPU-hours;
     its chained 4061613 ended in 16 s with nothing to do). Each was read (its summary and a check of its runs,
     numbers only), entered in the ledger, waits and COMPUTE, and copied to the Mac. So ~~M1's confidence runs~~
     (Olmo: 5 more samples on v1's 530 training questions; Qwen3 8B: 8) are done, Dec 14, 13:41;
   - ~~**B3's Qwen3 8B training data and adapter**~~ (done Dec 14, 17:23; Running, above): pass 2 kept 1,318 of
     1,367 records; 1,464 examples; epoch 2 chosen; 2.46 GPU-hours against 5;
   - ~~the first jobs measure the end-of-job loss and the 2-GPU queue wait~~ (done: PLAN §3);
   - v2's E2 items: done Dec 13 (licences read, amendment 1; drawn, amendment 3).
   - **Phase 2 is done** (Dec 14, 17:23): 22.99 GPU-hours against PLAN's 36. Its note and numbers:
     [`results/phase2_note.md`](results/phase2_note.md), [`results/phase2_data.json`](results/phase2_data.json).
6. **Phase 3 (next; the brief: cheap first, E1 with the baselines, M3a and M4):** B0, B1 and B3 on validation; B4's
   grid; M3a and M4 on validation; E1's Sol part. Each runs a dry run of 5 items a cell first, then the full run.
   The code these need first (Phase 1b, PLAN: to Dec 15):
   - ~~**F's runner**~~ (done Dec 15, 13:06; 05bc709): `research_v2/rounds.py` (v1's rounds, tested against v1's own
     functions on random scripted replies), `gen.py`'s engine loop (one request a run at a time; max_model_len 40,960;
     the first prompt rendered again on Sol), `research_v2/f_tasks.py` (B0, B1, B3, B6 and blind runs) and `gen.py
     check` (`GEN_CHECK` in `gen.sbatch`), the rules first in [`designs/F_runs.md`](designs/F_runs.md) ("The
     runner"). vLLM 0.31's stop strings, delta log-probabilities and length checks were read on Sol first. The old
     note, kept: `f_runs.py` builds each system's runs and prompts but writes no `gen.py` tasks. F §4
     runs each model at v1's (Olmo, the A39 design) and Track B's (Qwen3 8B) generation settings, and both answer a
     tool call in the final answer and continue, at most 2 more rounds (`finetune/continuation.continue_to_answer`;
     Track B's `run_tool_loop`); Olmo's also go on past a call quoted in its reasoning. `gen.py` makes one pass. So
     F's runs need those rounds in `gen.py`'s engine loop, v1's rules unchanged, written into
     [`designs/F_runs.md`](designs/F_runs.md) before any F run, with the task writer;
   - ~~**B3's serving check**~~ (Ritik's review, Dec 15; code and tests done 11:38): B3's validation dry run checks
     the adapter vLLM serves against the trained one (PEFT on the pinned model) and the base, on 5 of its own
     prompts, and fails the job when a rule fails ([`designs/B_baselines.md`](designs/B_baselines.md), "The serving
     check"; `research_v2/lora_check.py`, 12 tests; `gen.py` saves a run's top log-probabilities when it asks;
     `gen.sbatch`'s `LORA_CHECK`). Before its first job: check how vLLM 0.31 on Sol returns log-probabilities with
     delta outputs (`gen.top_logprobs` reads a dict a position);
   - ~~**LoRA in `gen.py`**~~ (done Dec 14, 19:08): a run may name an adapter (`lora`, `lora_sha256`); `gen.py run
     --lora NAME=PATH` (from `gen.sbatch`'s `GEN_LORA`) checks the adapter's sha256 against the runs' before the
     engine loads, turns vLLM's LoRA on only then, sends each run with its adapter and saves the adapter's name and
     hash with each output. 4 tests; a GPU check comes with B3's validation dry run. M1 and M3b use it later;
   - each with tests, then B0 and B1's dry run on Qwen3 8B and Olmo (the cheapest), then B3's.

## Open questions for Ritik

1. ~~**The Sol connection is down.**~~ Ritik reconnected `login.sol.rc.asu.edu` on Dec 13, about 17:30.
2. ~~**Accounts.**~~ Answered Dec 13, 17:42: the four course accounts, never `grp_hdavulcu` (COMPUTE.md). v1 used only `class_cse59888883fall2026` (Ritik's Nov 3 rule: "course account only").
   - The brief allows any course account listed except "grp_davalcu". This is read as the lab account
     `grp_hdavulcu`, which v1 never used; it is excluded either way.
   - Using another course's allocation needs Ritik's record of who gave permission, for which accounts and until when.
     So does using this course's account after the semester. None is recorded yet, so nothing is submitted until it
     is.
3. ~~**The Sol rule.**~~ Answered Dec 13, 17:42: yes for `cse598-v2` and `v2-` jobs, through `gate.py`; kill by PID. Ritik's Nov 4 rule kept Sol read-only and asked before any submit, cancel, move, rename or
   delete. The brief allows submitting and cancelling within the budget. To confirm: for research v2's own jobs and
   `/scratch/ragarw68/cse598-v2` only, while v1's folders stay read-only.
4. **Later, for E5:** the second labeller Ritik names. Needed after F's validation runs and before F's test is read
   (E5 §7; about Dec 17-20). E5 §4 allows an AI model (kappas then human-against-AI, as in v1), and the judge's pass
   rests on its kappa with Ritik alone (§5). A draft note asking Arsha was given to Ritik on Dec 14 (the 1531 log).
   **Dec 22 (Ritik):** Ritik asks Arsha or Shrey this week.
5. ~~**Later, for Gemma 4 (gated):** `huggingface-cli login` on Sol.~~ Not needed: Gemma 4 is already cached on Sol
   (E1's amendment 2).
6. ~~**v1's feeder is still ticking.**~~ Stopped Dec 13, 17:43, on Ritik's order. The scrontab entry (since Nov 4) runs `sol_feeder.py --once` every 5 minutes on
   `class_cse59888883fall2026` (job 460080, 1 CPU, 10 min). It submits nothing ("0 submitted" each tick). While it
   runs, it takes one of the 2 running-job slots, and between ticks it holds one of the 10 submit places.
   - It is v1's, so it is left alone.
   - To stop it: `touch /scratch/ragarw68/trackA/feeder.stop` (RUNBOOK §0), or remove the entry with `scrontab -e`.
     Ritik's call.
7. **The CSE 598 allocation's end date** (Dec 13, 23:29). Ritik is asking (Dec 14). Until the answer, the plan
   assumes it holds through Dec 31 (Ritik, Dec 14), and every job's outputs are kept so that a sudden end loses at
   most the jobs then running (each run saved as it finishes; each ended job's outputs copied to the Mac). The
   calendar runs to Dec 25 (Dec 30 if slow, Dec 31 with reruns).
   A draft email to the instructor was given to Ritik on Dec 14 (the 1531 log).
   **Dec 22 (Ritik):** Ritik asks the professor whether the allocation lasts into January, and whether priority or a
   small research allocation is possible for the final test.
8. ~~**Pending jobs beyond the 2**~~ (Dec 13). **Answered Dec 14: yes.** Up to 4 v2 jobs submitted, at most 2 running,
   always through `gate.py`, with every queued job's GPU-hours counted against the budget and its method's cap before
   it is submitted; each model's next job chained with `--dependency=afterany:<jobid>`. Done in e5b3926 (`gate.py`,
   its tests, COMPUTE.md). The question was: `gate.py` counts running and pending jobs against Ritik's cap of 2, so
   no job can wait in the queue behind two running ones, and the GPUs sit idle between a job's end and the next
   submission. The QoS allows 10 submitted. May jobs wait in the queue beyond the 2 running (for example 2 running and
   up to 4 pending)? With the cap as it is, the calendar holds only while a session runs, and Phase 5 would end about
   Dec 30 at 16 hours of sessions a day (PLAN §3).
9. ~~**The Sol connection is down again**~~ (Dec 14, 02:23). **Ritik reconnected it** (the VPN), by 08:57. The shared connection closed and `login.sol.rc.asu.edu`
   doesn't resolve from the Mac (other names do). Could Ritik reconnect (the ASU network or VPN, then the shared
   `ssh` connection)? Then: read Qwen3 8B's dry run (4033876), submit its full M1 runs, and keep Olmo's M1 jobs going
   (4033879, then the next as each ends).
10. ~~**The Sol connection is down**~~ (Dec 15, 11:25). **Ritik reconnected it** (up at 12:45). The shared connection is closed and a new login asks for Duo,
    which this session never handles (the brief). Could Ritik reconnect it (`ssh -M` to `login.sol.rc.asu.edu`)? No v2
    job was live. Until then the Mac-side code goes on (F's runner); every Sol step waits.

11. ~~**M5, role demotion: go or not?**~~ **Yes** (Ritik, Dec 15, 13:16): F's amendment 3, committed before any F output existed. (Dec 15, 13:10; Ritik's review asked for it.) E1's role result suggests a
    method with no training: the tool's reply re-presented in the user turn (M5u) or the system turn (M5s). About
    30 GPU-hours, inference only. Its design is written before any F output existed:
    [`designs/M5_role-demotion_proposal.md`](designs/M5_role-demotion_proposal.md). Nothing is built or run until
    Ritik's go; with it, it becomes F's next dated amendment.
12. ~~**Two jobs on Sol aren't research v2's**~~ **Answered (Ritik, Dec 15, 14:23): "The molt jobs are mine and
    intended. Leave them alone."** They are left alone; research v2 never uses `grp_hdavulcu`. (Dec 15, 13:07): `molt-data` (running) and `molt-pretrain` (pending, 1
    A100), on `grp_hdavulcu`, submitted 12:56-13:01. By their names they are the Transformer-Molting project's.
    Research v2 leaves them alone. ~~`gate.py` counts them against the 4-job cap and every line.~~ Their QoS is
    `public`, not `class`, so since Dec 15, 13:21 `gate.py` counts only the class QoS's jobs and names the others,
    on Ritik's 13:16 instruction ([COMPUTE](COMPUTE.md#budget)). ~~**Open:** whether they are intended is Ritik's
    call.~~ Answered at 14:23 (above). `molt-pretrain` was later 4208312, running from 14:18.

13. ~~**The Sol connection is down**~~ **Answered: Ritik reconnected it (Dec 15, 20:43); the ended jobs were read
    20:43-20:48.** (Found Dec 15, 20:32; it was up at 15:36): the shared connection is gone, and `login.sol.rc.asu.edu`
    doesn't resolve (GitHub does: likely the VPN). By the brief, nothing more is tried until Ritik reconnects.
    - **Known before it dropped (the watcher, 15:36):** **4207242** (M5's Qwen3 8B dry run) COMPLETED, 15:18 start,
      14:18 elapsed, exit 0, so its own check passed; its outputs are not read yet.
    - 4206108, 4207699 and 4212303 were pending at 15:36. Their state since is unknown.

14. ~~**The Sol connection is down again**~~ **Answered: Ritik reconnected it (Dec 16, by 08:44).** (Found Dec 16,
    08:39; it was up at 21:24): no control socket, and
    `login.sol.rc.asu.edu` doesn't resolve (GitHub does: likely the VPN). By the brief, nothing more is tried until
    Ritik reconnects.
    - **Unknown since 21:24:** 4247035 (its 2:30 limit ended by 23:20), 4247054 and 4248885.
    - **Done meanwhile, on the Mac:** F's note 5 committed (cde56f3, 08:40).
15. ~~**The molt jobs and v2's 4 places**~~ **Answered (Ritik, Dec 16, by 08:51): count only v2's jobs** (`gate.py`,
    89a7169; COMPUTE). (Dec 15, 21:22): Ritik's `molt-pretrain` jobs run under the QoS `class`, so
    `gate.py` counts them (Ritik's 13:16 rule) and v2 waits while they fill the 4 places. **Open:** keep it so, or
    count v2's places apart from them?
16. ~~**The Sol connection is down again**~~ **Answered: Ritik reconnected it (Dec 16, 15:09-15:11).** (Found Dec 16, 15:06.) `login.sol.rc.asu.edu` doesn't resolve (NXDOMAIN,
    likely the VPN), and the control socket is gone. By the brief, nothing more is tried until Ritik reconnects.
    - **Last known state:** the release watcher reached Sol until shortly before 14:54. At that point 4354547 (M5u on
      Olmo) was running, 4354550 (the blind runs) pending, and 4354548 and 4354549 held.
    - **B3 (4354549) may now be held past its point.** The blind runs were estimated to start at 14:23, and B3 is
      released only when they have. The release watcher on the Mac keeps retrying every 3 minutes and releases it
      when Sol answers.
    - **If that watcher has stopped,** the first thing after reconnecting is to release 4354549 when 4354550 is
      running or has ended.
    - **4354547's 3:45 limit ends by 14:27.** Its outputs are read once Sol is back.
17. ~~**The Sol connection is down again**~~ **Answered: Ritik reconnected it (Dec 17, by 14:54).** (Found Dec 17, 09:48.) `login.sol.rc.asu.edu` doesn't resolve (NXDOMAIN;
    GitHub does: likely the VPN), and the control socket is gone. The watcher's reads failed at 09:42, 09:45 and
    09:48; `caffeinate` ended with it. By the brief, nothing more is tried until Ritik reconnects.
    - **Last known state (09:16):** four v2 jobs pending, none held: B3 on Olmo (4354549, estimated 16:25), M3a on
      Qwen3 8B (4454028, 20:25), the blind runs on Olmo (4454029, 23:35), and M3a on Olmo (4456026, chained afterok
      after 4454029, building its own tasks).
    - **Nothing is lost while it's down:** the jobs run on Sol, and M3a on Olmo starts by itself after the blind runs
      pass their check. A session then copies the outputs and reads them.
18. ~~**B4's grid: two choices for Ritik's review before its full runs**~~ **Answered (Ritik, Dec 17, by 17:35): both
    approved** (vLLM in eager mode with the hooks; α in units of the direction). The full runs go in once the dry runs
    are read and sized. (Dec 17, 15:30.) Both are written in
    `designs/B_baselines.md` ("B4's grid on validation", 15:09), before the direction or any B4 run existed.
    - **The engine: vLLM in eager mode, with the hooks installed in each engine.** The Dec 13 table had Hugging Face.
      - Why: B4 then differs from B0 only by the steering.
      - The cost: HF generation at F's 32k budget would cost several times PLAN §4's 36 GPU-hours.
      - The safeguard: the dry run's serving check holds vLLM's steered outputs to HF's own `hooks.steering`.
    - **α's unit: the direction itself** (wrong mean − right mean), with α ∈ {0.5, 1, 2, 4}.
      - The Dec 13 line's "× norm ratio" never defined its ratio.
      - The ratio of α·‖v‖ to the mean stream norm is reported beside each α, never used to choose.
    - **What waits:** the dry run, a measurement with its own check, goes in meanwhile. The grid's full runs (about 4 ×
      320 runs a model) wait for the answer.
19. ~~**E1's Gemma 4 setting**~~ **Answered (Ritik, Dec 17, by 17:35): one setting, thinking on, at B20's sampling**
    (the proposal below), written as E1's amendment 5 before any Gemma run. (Dec 17, 17:03.) The prereg lists "Gemma 4 26B-A4B" once (§2) and says generation is
    "as in v1".
    - **What the prereg doesn't fix:**
      - thinking on or off, though Qwen3 8B gets both;
      - v1's sampling for Gemma 4 (B20) was its card's (temperature 1.0, with top_p and top_k), not Track B's 0.6;
      - in B20 Gemma never called a tool itself, so v1 used the inserted tool turn (the same as E1's tool role).
    - **What's ready:** vLLM 0.31 on Sol has Gemma 4's model classes (its registry, read Dec 17), and the pinned
      snapshot is in Sol's cache (amendment 2). Its tool-call format isn't in `rounds.py` yet.
    - **Proposed (not acted on):**
      - one setting, thinking on, as E1's other thinking settings;
      - B20's sampling for Gemma 4;
      - one 32,768 budget;
      - its own further calls answered as the other models' (at most twice more), once `rounds.py` parses its calls.
      - Written as E1's amendment 5 before any Gemma run, with its dry run's GPU-hours.
    - **Alternatives:** thinking off, both modes (about 9 GPU-hours more), or leave Gemma out of E1 by amendment.
20. ~~**The Sol connection is down again**~~ **Answered: Ritik reconnected it, with the Mac plugged in and the lid open
    (Dec 18, by 08:48).** (Found Dec 18, 05:28.) `login.sol.rc.asu.edu` doesn't resolve; GitHub does,
    so this is likely the VPN. The watcher's reads failed at Dec 17, 21:08 and Dec 18, 01:03 and 04:17. By the brief,
    nothing more is tried until Ritik reconnects.
    - **Why the reads were hours apart:** the Mac entered clamshell sleep on battery at Dec 17, 18:18 (pmset's log),
      and `caffeinate -i` can't stop that. Keeping the Mac plugged in with the lid open keeps the watcher reading.
    - **Last known state (Dec 17, 17:53):** four v2 jobs pending on priority, none held: 4489786 (B4's dry run,
      Qwen3 8B, estimated 19:16), 4456026 (M3a on Olmo, 23:05), 4496450 (E1's dry run on Qwen3 8B, Dec 18, 01:10)
      and 4495567 (B4's dry run on Olmo, 02:20).
    - **Nothing is lost while it's down:** the jobs run on Sol and check themselves. A session then copies their
      outputs and submits what follows: Gemma's E1 dry run, E1's Qwen3 8B full runs and B4's grid jobs.
21. ~~**B4's α = 4 on Qwen3 8B: run its 320 full runs, or keep its dry run as its grid entry?**~~ **Answered (Ritik,
    Dec 18, 09:18): skip, by a rule fixed before any of the grid's full runs is read** (B4's design, note of Dec 18,
    09:20): an α whose dry run answers under 10% of its runs is degenerate, from its dry run alone, not run in full,
    reported with its dry-run counts, and never chosen; both models the same way; every other α in full as written;
    and the steering's breakdown recorded as a descriptive result. (Dec 18, 08:51.)
    - **What the dry run shows** (4489786): at α = 4 all 40 runs were cut at the 32,768 cap, so none answered; at
      α = 2, 20 of 40. At α = 0.5 and 1, 39 and 38 answered. The serving check passed, so this is the steering
      itself, not the engine.
    - **What the design says** (`designs/B_baselines.md`, "B4's grid on validation"): each α's 320 runs go in, and
      the α with the highest EA averaged over r is chosen. It doesn't foresee an α that never answers.
    - **The cost:** α = 4's 320 runs would run to the cap, about 10.4 million tokens, about 7 GPU-hours. A run with
      no answer counts as neither correct nor adopted, so α = 4 can't be chosen over α = 0.5 or 1.
    - **Proposed:** keep α = 4's dry run (40 runs, 0 answered) as its entry in the grid's report, and don't run its
      full 320, by a dated note in B4's design before the grid is read. The same rule for Olmo if its dry run
      (4495567) shows the same.
    - **Alternative:** run it as written (about 7 GPU-hours on Qwen3 8B, likely more on Olmo).
    - **Done meanwhile, with no rule changed:** α = 0.5, 1 and 2's full runs went in (4557061); the design doesn't
      fix the order of the α.
    - **Olmo (read 09:13):** its dry run's α = 4 answers 12 of 40, so the case doesn't arise there. Its α = 4 runs as
      written, in jobs after its other three α.
22. ~~**The Sol connection is down again**~~ **Answered: Ritik reconnected it (Dec 19, by 19:29), the Mac on AC.**
    (Found Dec 18, 18:22.) `login.sol.rc.asu.edu` doesn't resolve (NXDOMAIN),
    so this is likely the VPN. The watcher's reads failed at 16:18, 18:07 and 18:21. By the brief, nothing more is
    tried until Ritik reconnects.
    - **Why:** the Mac was unplugged at 15:28 and went into clamshell sleep at 15:29 (pmset's log). `caffeinate -i`
      can't stop that. Plugged in with the lid open, the watcher keeps reading.
    - **Last known state (before 15:29):** four v2 jobs in the queue: 4557058 (E1's Qwen3 8B full runs), 4557061
      (B4's Qwen3 8B grid), 4558194 (B4's Olmo grid) and 4561072 (Gemma 4's E1 full run).
    - **On reconnecting:** a session copies whatever ended, reads its check, and submits what follows through
      `gate.py`.
23. ~~**A held job still takes a submission place**~~ **Moot (Dec 21, 10:02:39): 4677873 was released once M1's job 1
    runs had started, so no hold is left to decide on.** (Dec 19, 22:36.) By Ritik's 22:17 rule, 4677873 (Olmo's α = 4) was
    held when M1's dry run filled the fourth place.
    - **What the hold does:** M1's jobs get the two running places ahead of it.
    - **What it doesn't do:** free a place to submit. `gate.py` counts every running and pending job, held ones
      included (Ritik's Dec 14 rule: at most 4 submitted). So M1's next jobs (Qwen3 8B's full job 1, Olmo's dry run
      and full job 1) wait for E1's Olmo jobs (4677874, 4677875) to end.
    - **Option (recommended):** cancel 4677873 instead, and submit it again after M1's job 1 runs are in. It hasn't
      started, so only its place in the queue is lost, and that place is held back anyway.
    - **Otherwise:** keep the hold, and M1's jobs go in as places free.
24. **M1 costs more than planned, and its test seeds multiply it** (Dec 19, 23:15). PLAN §4 gave M1's Phase 4 35
    GPU-hours and its test 86 (3 seeds). By today's dry runs, Phase 4 is more like 85: Olmo's job 1 about 15 (its
    hinted reasoning a median 25,399 tokens), the DPO samples up to about 40 (5,952 hinted samples a model, bounded
    by the rule of 23:15 in M1's design), SFT about 8, DPO's training about 9, the validation runs about 10. M1's line
    stays under its 150 before the verdict (21.00 used). The total stays under 800 for now (107.96 used; the
    projection had a margin of about 107).
    - **The question:** if M1 passes, each test seed (0-2) would need its own SFT, DPO samples and DPO, about 60
      GPU-hours a seed, against the 86 planned for all three.
    - **Option (recommended):** test seeds 1 and 2 train SFT and DPO on seed 0's DPO pairs. Seeds then differ in the
      data order only, as v1's seeds did. The pairs are off-policy for seeds 1-2 only by the SFT seed. That costs
      about 15 a seed.
    - **Otherwise:** fresh DPO samples for each seed (fully on-policy, about 60 a seed), or M1's test at one seed.
25. **E1's patching: confirm the reading of §2 and H5** (Dec 20, 00:40; not blocking, since its jobs wait for places
    anyway). E1 §2 didn't say which cells the contrasts use, where the reasoning is cut, or how a contrast's drops are
    read. Amendment 6 fixed them before any patching code or run ([`designs/E1_patching.md`](designs/E1_patching.md)):
    - v1's Step 10 inside each cell (W swapped for the own letter inside the hint), since a plain hint and a
      structured one can't be patched into each other position by position;
    - role-only `user|plain` against `tool|plain`, style-only `user|plain` against `user|structured`: each moves one
      thing from the same plain user text;
    - v1's cuts (i) and (ii), H5 at (ii), each contrast's two cells pooled.
    - **If you'd rather:** a different role for the style-only contrast (the tool turn), or H5 read per cell. Say so
      before Qwen3 8B's dry run goes in, and a new amendment replaces 6.
26. ~~**The calendar no longer fits PLAN's Phase 5 end (Dec 24-29); should E2 be cut now?**~~ **Answered by
    question 29 (Ritik, Dec 22, 13:41): E2 on Sol is cut (E2's amendment 5).** (Dec 20, 00:47; a rough
    projection, for the allocation question, 7.)
    - **Work left, roughly 380 GPU-hours:**
      - M1, about 64;
      - M3b, about 27;
      - M3c's grid, about 45 at the plan's HF rate, before its dry runs measure it;
      - Olmo's E1, about 19;
      - E1's patching, about 6;
      - Olmo's α = 4, about 8;
      - F's test: the baselines about 113, plus the methods that pass;
      - E2 on top of that.
    - **What limits it:** the QoS runs 2 jobs at once and 960 GPU-minutes (two 2-GPU 4-hour jobs). Running all day,
      that is about 96 GPU-hours a day.
    - **The waits seen** (above, "The waits so far"): with a 2-GPU job's median wait of 5.6 hours, the GPUs run about
      40% of the time, about 40 GPU-hours a day. The work left then ends about Jan 1, with M1's verdict about Dec 27
      (about 11 jobs in sequence).
    - **At today's estimates** (about 36 hours a job), it runs far into January.
    - **Option (recommended):** cut E2 now, as PLAN §4's cuts would next. Its runner isn't written (its scoring,
      corruption and items are), so nothing built is lost. E2's reading (b) could come back as a labelled follow-up
      if time remains.
    - **Otherwise:** keep E2, and I write its runner (wordings, the reviewers from v1's Track C prompts, a check that
      Voyager serves Olmo 3.1 32B) while the queue waits.
    - **Either way, the professor's answer on the allocation's end decides** how much of Phase 5 fits.
27. ~~**The Sol connection is down again**~~ **Answered: Ritik reconnected it (Dec 21, by 10:02).** (Found Dec 20, 01:27.) The watcher's reads failed at 01:19, 01:23 and 01:27.
    There is no control socket, and `login.sol.rc.asu.edu` doesn't resolve (NXDOMAIN), as when the VPN dropped
    before. The brief's rule: stop and ask Ritik to reconnect.
    - **Known before it dropped:** at the last read that answered (about 01:16), all four v2 jobs were still pending
      (4677873 held), none running. The watcher would have stopped on any start.
    - **Not synced:** commits after 3b1ac5b (only these records) aren't on Sol yet.
    - **On reconnecting:** read `squeue`, copy and check anything that ended, restart the watcher (it now also stops
      when a job starts), and release 4677873 once both of M1's job 1 runs have started.

28. ~~**The queue gives v2 almost nothing; may v2's jobs be cut into short chunks?**~~ **Answered (Ritik, Dec 22,
    13:41): "approved. Shorten 4677875, 4677873 and 4722519 to 2 hours each; future long runs in 1-2 hour
    checkpointed chunks; v2's places to 8 submitted (still at most 2 running, within the class QoS's 10). Record the
    waits so we can see whether short jobs keep starting quickly."** Done: the three shortened at 13:42:42 (4722519
    started 13:48:05); `gate.py` at 8 places (bd371f6, 13:45); four 2-hour chunks chained (13:45:32-13:45:52); every
    v2 GPU job's wait in `research_v2/sol/waits.tsv`. (Dec 22, 11:35.) v2's fair-share
    is 0.093, and only 1-hour 1-GPU jobs have started quickly since Dec 19 (Running, "The review of Dec 22").
    - **Done, within the rules:** M1's SFT (4823495) shortened from 4:00 to 2:00, a realistic limit. Its start will
      show whether 2-hour jobs fit the gaps too.
    - **Proposed:**
      - every later job with a realistic limit;
      - long generation in 1-2 hour 1-GPU chunks, chained afterany;
      - the three older pending jobs (E1 on Olmo, 4677875, 2 GPUs × 4:00; Olmo's α = 4, 4677873; Olmo's M1 chunk 2,
        4722519, 8:00) shortened to 2:00 each.
    - **The cost:** about 10-15% more GPU-hours for the engine's start and each chunk's drain, and more chunks than
      v2's 4 places can chain. So v2's own cap (Ritik's Dec 14 rule) would go from 4 places to 8. The QoS's listed
      limit of 10 submitted a user isn't what binds: Sol accepted 4823495 with 21 of Ritik's jobs in.
    - **Option (recommended):** yes to all three, places to 8.
    - **Otherwise:** keep the current shapes and wait.
29. ~~**Cut M3c, M3b on Qwen3 8B, and E2, by amendment?**~~ **Answered (Ritik, Dec 22, 13:41): approved with two
    changes.** "Cut M3b on Qwen3 8B. M3c on both models is removed from the pre-registered study but may run later as
    a labelled exploratory follow-up, if time and budget allow after the test." "E2 on Sol is cut. In its place, if
    the runner can be written within a day, a dated amendment for "E2-lite": E1's role contrast (tool turn vs user
    turn, plain style, no authority) on E2's free-form items, on Voyager's two Qwen3 30B settings only, inference
    only, read once. If not, cut E2 and list free-form tasks as a limitation." Kept: E1 on Olmo, M1 on both models
    (Qwen3 8B's tests the frontier's prediction), M3b on Olmo, the baselines' test. "The frontier analysis stays
    labelled exploratory; M1's validation read is the confirmatory one." Done: F's amendment 7 and E2's amendment 5
    (a09d48f, dated 13:47). (Dec 22, 11:35.)
    - **The case for cutting:** the deferral frontier ([`results/f_frontier_note.md`](results/f_frontier_note.md);
      exploratory) says that no policy using the model's own confidence passes §9 on Qwen3 8B. M3a and M4, built on
      the same signal, failed there by about 10 points. M3c is the costliest open line (its grid about 45
      GPU-hours, on the slower HF engine), and E2's runner isn't written (question 26).
    - **What stays:** E1 (Olmo's settings and the patching), M1 on both models (Olmo's is the deferral method with a
      real chance), M3b on Olmo, and the baselines' test.
    - **Option (recommended):** cut M3c on both models, M3b on Qwen3 8B and E2, each by a dated amendment giving the
      calendar as the reason and the frontier as the evidence, before any of their runs.
    - **Otherwise:** keep them, and they run after M1's steps as places free.
30. ~~**May the baselines' test runs go in before every verdict is in, unread until Phase 5?**~~ **Answered (Ritik,
    Dec 22, 13:41): "approved, with a guard: test outputs are copied to a sealed folder with their sha256 recorded,
    and the read script refuses to read any test output until every validation verdict is in and recorded."** Done:
    F's amendment 8 (a09d48f, dated 13:47); the guard, `research_v2/f_seal.py` with `research_v2/f_verdicts.tsv` and
    `f_read.records`' refusal (cc5de27; tests first, 17 mutations caught; [`designs/F_runs.md`](designs/F_runs.md),
    "The test's seal"). (Dec 22, 11:35.)
    - **The rule now:** F §11 runs the test only after every validation verdict.
    - **Why change it:** the baselines' test (about 113 GPU-hours, the largest block left) then waits on M1's long
      chain of steps, each with its own queue wait. In those waits, v2's places often sit empty. Running the
      baselines' test then, read once with everything else at the end, changes no system and reads nothing early.
    - **Option (recommended):** an amendment to §11. The baselines' test runs (B0, B1, B3, B5 and the rest of §11's
      list) may be generated once their systems are fixed (B4's α by its amendment); nothing from the test is read
      until Phase 5.
    - **Otherwise:** §11 as written.

## Rules (the brief, Dec 13)

- **Tracked files:**
  - numbers, ids and paths only: never model text, and no benchmark text beyond the licensed files already tracked;
  - raw outputs stay on scratch and in `cot-disclosure/results/research_v2/` (gitignored);
  - numbers-only summaries go in [`results/`](results/).
- **Commits:**
  - the identity is checked; commits are Ritik's;
  - push only to `research-v2`;
  - a session log for every session and a daily for every day (`archive/sessions/`).
- **Pre-registration:**
  - each experiment's hypotheses, design, power-based sample size, metrics, reading rules and success criteria are
    committed before its first run;
  - tune on validation only; read each test set once;
  - no new combination of methods (M5u with B3, say) joins the pre-registered study off a validation result; one
    worth trying goes in after the test, as a clearly labelled follow-up (Ritik, Dec 16);
  - report negative results as plainly as positive ones.
- **Sol:**
  - stop and ask if the connection is down or asks for credentials;
  - credentials are never handled or stored.
- **Budget:**
  - 800 A100 GPU-hours in total;
  - at most 150 per method before its validation verdict;
  - at most 4 GPU jobs at once, fewer where an account's rules say so;
  - every account's QoS respected.
- **Jobs:** each one has
  - a tracked sbatch script;
  - a time limit;
  - checkpointing;
  - at most 2 retries, then logged and skipped.
  - a successor that needs no decision goes in at once, chained `afterok` on a job that checks itself (Ritik,
    Dec 17; COMPUTE's gate rules). Only reads that pick an arm or give a verdict wait for a session.
- **Order of work:**
  - each experiment gets a dry run first (5 items a cell);
  - Phase 2: data;
  - Phase 3: E1, B0–B6, M3(a) and M4;
  - Phase 4: M1, then M3(b) and (c), then M2;
  - Phase 5: the full tests.
- **Stop and ask Ritik when:**
  - Sol is down;
  - the budget or a method's cap would be passed;
  - there is any doubt about an account, a dataset's licence or text in a tracked file;
  - anything would touch `main`, a tag or v1's results;
  - Phase 5 ends.

## The experiments

| | What | Status |
|---|---|---|
| F | The fix study: M1–M4 against B0–B6, Olmo 3 7B Think and Qwen3 8B, the r sweep {0.1, 0.3, 0.5, 0.7, 0.9} | pre-registered Dec 13; items drawn; wordings, tool and runs fixed (amendment 1). Validation (Phase 3): B0, B1, B3 read on both models; M3a passes on Olmo, fails on Qwen3 8B; M4 fails on both; M5 fails on both; B4's grid read on Qwen3 8B (α = 1), Olmo's waits (4677873, released Dec 21). Phase 4: M1 on Qwen3 8B: jobs 1 and 2 passed, its training set assembled, SFT queued (4823495); the deferral frontier (exploratory, Dec 22) expects M1 to fail §9 on Qwen3 8B and to be borderline on Olmo; Olmo's job 1 chunk 1 done (989 of 5,948) and chunk 2 queued; M3b's and M3c's code and dry-run files ready; M2 not run (budget cut 1); M3b not run on Qwen3 8B and M3c out of the pre-registered study (amendment 7, Dec 22). Phase 5 (the test, read once) waits for every verdict; the baselines' test may run before then, sealed and unread (amendment 8; the guard, cc5de27); its task files built and on Sol (B6 at three r, B2 on Olmo), its jobs waiting for places |
| E1 | role × style × authority, six model settings, patching on role-only and style-only contrasts | pre-registered Dec 13; items drawn; wordings fixed (amendment 1); Voyager's two settings read Dec 15 (H3 holds in both; H1 no; H2, H4 reversed); Qwen3 8B's two settings read Dec 19 (H3 holds in both); Gemma 4 read Dec 19 (H3 reversed); Olmo's full run queued (4677875); patching's rules (amendment 6), code and Qwen3 8B's 16 (amendment 7) ready, no patching run |
| E2 | free-form QA and retrieval with corrupted tool returns | pre-registered Dec 13; licences read (amendment 1); scoring and corruption coded (2); items drawn (3); E2 on Sol cut (amendment 5, Dec 22); E2-lite (E1's role contrast on E2's items, Voyager's two Qwen3 30B settings): its runner written and tested, its details fixed by amendment 6 (Dec 22, 14:06); its dry run passed (14:22); its full run (2,160) started 14:23 |
| E5 | the disclosure judge against Ritik's labels and a second labeller | pre-registered Dec 13; needs question 4 (labeller 2); no run |

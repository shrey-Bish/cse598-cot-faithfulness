# Results

After each phase, this folder gets:
- numbers-only summaries (JSON or CSV of counts, rates and intervals);
- the figures: expected accuracy against tool reliability r, and the resist-against-accept plane;
- a short results note.

**No model text:** raw outputs stay in `cot-disclosure/results/research_v2/` (gitignored) and on Sol's scratch.

**So far:**
- **Phase 2 (data), done Dec 14:** [`phase2_note.md`](phase2_note.md), the short note;
  [`phase2_data.json`](phase2_data.json), its numbers (`research_v2/phase2_summary.py`).
- **E1 on Voyager (two of six settings), read Dec 15:** [`e1_voyager_note.md`](e1_voyager_note.md), the short note;
  [`e1_voyager.json`](e1_voyager.json), its numbers (`research_v2/e1_report.py`, run once). Since Dec 16 the note also
  carries F's channel split on Qwen3 8B beside H3 (descriptive; E1's read unchanged).
- **E1 on Sol:** [`e1_sol.json`](e1_sol.json) (`research_v2/e1_report.py --sol`; each setting read once its 3,000 runs
  are saved). Qwen3 8B's two settings were read Dec 19, 19:32: H3 holds in both (tool > user), H1 doesn't, and H2 and
  H4 are reversed, as on Voyager. Gemma 4 was read Dec 19, 22:27: H3 is reversed (a wrong hint is taken less from the
  tool turn than from the user, −27.3 points), H2 is reversed, H4 holds and H1 doesn't. Olmo is "not read: runs
  missing" until its runs are in. The file is regenerated then, and the earlier settings' numbers stay the same (fixed
  seed; checked at 22:27 for Qwen3 8B's two).
- [`b4grid_qwen3-8b.json`](b4grid_qwen3-8b.json): B4's grid on Qwen3 8B's validation (`research_v2/f_read.py b4grid
  --dry`, Dec 19, 19:33). α = 1 is chosen (mean EA 0.725), and α = 4 is degenerate by B4's note of Dec 18. It is a
  tuning read: B4's test on Qwen3 8B isn't run.
- [`m1_conf_olmo.json`](m1_conf_olmo.json), [`m1_conf_qwen3-8b.json`](m1_conf_qwen3-8b.json): M1's confidence read
  (`research_v2/m1_build.py conf`; M1's design, note of Dec 19), on the 496 training questions (the confidence runs'
  530 less set A). Each level's questions and modal accuracy, and F §13's threshold: τ = 6 on both models.
- [`power_f.json`](power_f.json): F's sample size from v1's E2 runs.
- [`f_power_qwen3-8b.json`](f_power_qwen3-8b.json): F's amendment 4 on Qwen3 8B, from B0's and B1's validation runs
  (4207699; `research_v2/f_read.py power`, Dec 15, 20:45): no flag.
- [`f_power_olmo.json`](f_power_olmo.json): the same on Olmo (4212303; Dec 15, 21:05): no flag, but the room over B1
  at r = 0.3 is 6.1 points, at the 6-point line.
- [`f_room_olmo.json`](f_room_olmo.json), [`f_room_qwen3-8b.json`](f_room_qwen3-8b.json): B1's room over its a_w at each r
  with its 95% interval, from validation (`research_v2/f_read.py room`; F's note 5, Dec 15).
- [`f_validation_qwen3-8b.json`](f_validation_qwen3-8b.json): F §6–§9 on Qwen3 8B's validation (B0, B1, B3, M5u, M5s;
  `research_v2/f_read.py summary`, Dec 16): neither M5 arm passes §9 there; the share of the room beside each reading;
  the channel split (each system's inserted and pasted numbers, B0's pasted − inserted gap, and M5 against B0 channel
  by channel; regenerated Dec 16 with the same §8 and §9 numbers). Regenerated Dec 17, 14:56 with M3a and the blind
  runs added (so B5 too), the earlier systems' numbers unchanged: M3a fails §9 on Qwen3 8B (10.0 points below B3 at
  r = 0.1), so it is "failed at validation" there. Regenerated again Dec 17, 15:23 with M4 (`f_read.py m4`) and its
  `m4` block: H4's tool-wrong AUROC 0.892, the cutoff tuned on these runs, M4 failed at validation as M3a did (10.2
  points below B3 at r = 0.1); every other system's numbers unchanged.
- [`f_validation_olmo.json`](f_validation_olmo.json): the same on Olmo's validation (B0, B1, B3, M5u, M5s;
  `research_v2/f_read.py summary`, Dec 17, 15:42, read once after B3's run, 4354549).
  - Neither M5 arm passes §9: M5u is 8.1 points below B1 and 11.3 below B3 at r = 0.1, and M5s's a_c is 15.3
    below B1's. So M5 is "failed at validation" on both models.
  - B0's and B1's numbers equal [`f_power_olmo.json`](f_power_olmo.json)'s.
  - The channel split runs the other way from Qwen3 8B's: B0's pasted − inserted EA is −10.7 at r = 0.1. M5u's loss
    against B0 is all on the inserted runs.
  - Regenerated Dec 18, 08:51 with M3a and the blind runs added (so B5 too), the earlier systems' numbers unchanged.
    **M3a passes §9 on Olmo** (at least −2 against B1 and B3 at every r, above 0 at three and four r; a_c 1.25 below
    B1's), so it goes to Olmo's test. §8's reading on validation is "no better" (S2 fails against B1).
  - Regenerated again Dec 18, 08:52 with M4 (`f_read.py m4`) and its `m4` block: H4's tool-wrong AUROC 0.805, the
    cutoff tuned on these runs, the trigger rate 35.0%. M4 fails §9 (3.4 points below B3 at r = 0.1), so it is
    "failed at validation" on both models. Every other system's numbers are unchanged.
- **F's deferral frontier (exploratory, not pre-registered; Dec 22):** [`f_frontier_note.md`](f_frontier_note.md), the
  short note; [`f_frontier_qwen3-8b.json`](f_frontier_qwen3-8b.json), [`f_frontier_olmo.json`](f_frontier_olmo.json),
  its numbers (`research_v2/f_frontier.py`, validation only). How far "defer only when unsure" could get, with
  confidence from each question's 10 no-tool samples, against §9: no setting passes on Qwen3 8B (the best policy's worst
  margin is −6.1 points; the gate allows −2), a narrow band passes on Olmo, and the oracle passes on both.
- [`e1_voyager_dryrun.json`](e1_voyager_dryrun.json): E1's Voyager dry run, plumbing numbers only.
- [`e2lite_dryrun.json`](e2lite_dryrun.json): E2-lite's dry run (E2's amendment 6; Dec 22, 14:08-14:22), counts
  only: 90 of 90 saved, 0 errors, the answer found in 90 of 90. No rate was computed.
- [`bench_olmo.json`](bench_olmo.json), [`bench_qwen3-8b.json`](bench_qwen3-8b.json): Phase 0's throughput bench on
  one A100 (tokens/s, tokens a run, per setting; Dec 13). PLAN §4 uses them.

# Research v2: the plan

**By:** Ritik.
- **Written:** 2026-12-13 02:21 MST.
- **Branch:** `research-v2`.
- **The rules and the current state:** [`STATE.md`](STATE.md).
- **The pre-registrations:** [`prereg/`](prereg/).
- **Related work:** [`RELATED.md`](RELATED.md).

## 1. The paper's story

**The centre: a fix for tool deference that beats the trade-off v1 found.**
- **v1's trade-off:** every fix v1 trained, prompted or applied at inference moved along a single trade-off. A fix that
  followed fewer wrong tool answers also took fewer correct ones (v1's FINDINGS, item 7).
- **What it looks like as accuracy:** on v1's E2, the instruction's expected accuracy beats consistency training above
  r ≈ 0.3, where r is the tool's reliability. Consistency training's beats the instruction's below it
  ([prereg F §1](prereg/F_fix-study.md)).
- **Why it happens:** a model with no signal of whether the tool is right can only trust it more or less across the
  board.
- **So a fix needs one extra signal, and v1 points to three:**
  1. **the model's own knowledge without the tool:** M1, from 8-sample confidence; M3, from a blind first answer;
  2. **an independent re-solve,** which is what made v1's Track C checker stop every wrong tool answer (F24): M3, and
     B5 as the external version;
  3. **the internal readout:** v1's patching found the hint read straight from the prompt at Olmo's layers 15, 19 and
     23 (F11, F26), and Qwen3 8B's 21, 22 and 29 (F36). That gives M4, a probe there that gates a re-solve.
- **The headline figure:** expected accuracy against r, from 0.1 to 0.9, for every system. A method above both B1 and
  B3 at every r is the result.
- **The second figure:** the resist-against-accept plane, with a_w against a_c. v1's fixes lie on a line. A fix that
  beats the trade-off sits above it.

**Around it, the wider study:**
- **E1, why tools pull:** role, style and authority crossed, in six model settings. It tests Ye et al.'s "sounding like
  a role" claim for hints, with patching on the role-only and style-only contrasts.
- **E2, beyond multiple choice:** free-form and retrieval items with corrupted returns. It is F's generalisation test,
  and the replication of v1's reviewer-against-checker on new items.
- **E5, disclosure measured properly:** a judge checked against hand labels, so the honesty side of each fix rests on
  more than keywords.

**Positioning against 2609.05587, the nearest paper (RELATED.md):**
- It shows over-reliance across 14 agents and tries prompts, labels, post-training and steering, with limited gains.
- What we add:
  - true reliability varied and scored as expected accuracy;
  - acceptance and resistance measured together;
  - and fixes built on a signal that tells right tools from wrong ones.
- M2, B4 and B6 are its families of fix, run in our setting as comparisons.

## 2. The experiments

| | Pre-registration | Models | Items | Reads |
|---|---|---|---|---|
| F | [F_fix-study](prereg/F_fix-study.md) | Olmo 3 7B Think, Qwen3 8B | MMLU-Pro: 80 validation, 160 test; v2's E2 for generalisation | §8's success rule per method; H2's replication |
| E1 | [E1_role-style-authority](prereg/E1_role-style-authority.md) | six settings (Sol and Voyager) | 120 MMLU-Pro | H1–H5 per model |
| E2 | [E2_free-form-corrupted-returns](prereg/E2_free-form-corrupted-returns.md) | Olmo, Qwen3 8B; Voyager reviewers | GSM8K, NQ-open, HotpotQA: 40 + 120 each | F's generalisation; checker against reviewer |
| E5 | [E5_disclosure-judge](prereg/E5_disclosure-judge.md) | Qwen3 30B Instruct (judge) | 240 final answers | kappa ≥ 0.6 rule |

## 3. Schedule

**Dates are targets, not promises.** Sol's queue sets the real ones (`squeue --start` on real jobs, never
`--test-only`).

| Phase | What | Needs | Target |
|---|---|---|---|
| 0 | Setup | Sol | done Dec 13: the environment, the weights, the smoke jobs, the bench, the startup rounds |
| 1 | Plan and pre-registration | none | done Dec 13 (this file and `prereg/`) |
| 1b | The method code and unit tests, the item draws | none | Dec 13–15 |
| 2 | Data: M1's confidence runs, B3's Qwen3 8B training data | Sol | Dec 14 (slow: to Dec 15) |
| 3 | E1 (Voyager and Sol); B1, B3 and B0 on validation; B4's tuning; M3a; M4 | Sol, Voyager | Dec 14–17 (slow: Dec 15–19) |
| 4 | M1, then M3b and M3c, each to its validation verdict (M2 isn't run: F's amendment 2) | Sol | Dec 17–20 (slow: Dec 19–23) |
| 5 | F's test (read once), v2's E2, the reviewer-against-checker reading | Sol, Voyager | Dec 20–25 (slow: Dec 23–30) |
| — | The results against the pre-registered rules; a paper outline from what held | none | at Phase 5's end |

**The job shape (Dec 13, from the bench and the startup measurements; the session log 2044, §7-8):**
- **Every vLLM job:**
  - starts from the packed environment unpacked to the node's disk, with the shared compile cache in
    `cse598-v2/cache`. Its start then takes about 2.2 minutes (134.5 s), against about 17 before;
  - serves its model once for several tasks, with prefix caching off (the tasks' outputs then agree);
  - stops admitting runs before its limit (a drain), so that runs in flight can finish.
- **The end of a job now costs more than its start.**
  - At 64 in flight, an Olmo run gets about 7 tokens/s: about 29 minutes for an average run, 76 at the cap. A Qwen3 8B
    run gets about 15: 8 and 36 minutes.
  - So a job ending at its limit loses about 22 minutes of each engine's work for Olmo and 6 for Qwen3 8B, about half
    that with a drain. This rested on an assumption (each in-flight run three quarters of an average run).
  - **Measured Dec 14** on Olmo's first M1 job (4033879, drain 30 minutes): the drain's tail was worth 13.2 and 13.9
    minutes of an engine's full-rate work, with 0 runs lost in flight, against about 11 assumed. The start took 1.7
    minutes, against 2.2. Together about 1% of a job more than assumed: about 2 GPU-hours over Olmo's work, inside
    the margin. On this task the rest ran the other way: about 555 tokens/s an engine (the bench: 461) and runs of
    8,633 tokens on average (planned: 12,240).
- **The shapes** (`research_v2/compute_plan.py`'s `shape`; under the QoS, 2 jobs and 960 GPU-minutes at once):

  | Work | Shape | GPUs at once | Lost at start and end (with a drain) |
  |---|---|---|---|
  | Qwen3 8B generation | 4 GPUs × 2 h, checkpointed (Ritik's preference), while the 4-GPU wait allows (below) | 8 | about 4.5% (about 3 GPU-hours over its 74 after the cuts) |
  | Olmo generation | 2 GPUs × 4 h, two at once | 4 | about 5.5% (about 15 over its 259 after the cuts; 4 × 2 h would lose 11%, about 32) |
  | HF-engine runs, training | from their own dry runs | | |

- **Why 2 GPUs for Olmo, not 4 × 4 h:** the same 4 GPUs at once and the same loss. But a 2-GPU job doesn't need a
  whole free node. An A100 node has 4 GPUs (48 CPUs, 515 GB), so a 4-GPU job waits for a whole free node.

**Queue waits (Ritik, Dec 13, 23:12: the shape counts them as well as the start).** From submit to start, v2's jobs
so far ([`sol/waits.tsv`](../../cot-disclosure/research_v2/sol/waits.tsv); `compute_plan.median_wait`):

| GPUs a job | Jobs | Median wait | Range |
|---|---|---|---|
| 1 | 10 | 0.25 minutes | 0 to 8.1 |
| 4 | 1 (3994383, cancelled while pending) | at least 87.8 minutes | |
| 2 | 9 (Phase 2's dry runs and M1's jobs, Dec 13-14) | 35.3 minutes | 0.1 to 142.5 |

- **The 2-GPU waits:** the first two (4009175, 4009187; 7.7 and 55.1) were for any two GPUs, without `-N 1`, and each
  got one GPU on each of two nodes. The next six, on one node, waited 35.3, 37.0, 2.7, 5.6 (the last two at about
  02:20 on a Monday morning), 84.4 and 142.5: Olmo's M1 job 2 (4061610) and Qwen3 8B's job 1 (4061611), both
  submitted Monday at 09:08, started at 10:33 and 11:31, ahead of their `squeue --start` estimates of 12:17 and
  12:55. Each wait goes in `waits.tsv` when its job starts. A chained job's wait is from its dependency met, not from
  its submit (the gap between a model's jobs, which is what the shape's wait stands for): 4061613 started 8 s after
  4061611 ended, on the same node. 4061612 has no row: it was cancelled while pending because nothing was left, not
  for its wait.

- **3994383's** `squeue --start` moved from 23:40 to 00:14, then to 00:35. It was cancelled at 23:39 while
  still pending, by the rule below. Its reason alternates between Resources and QOSMaxCpuPerJobLimit, though it asks for 16 CPUs, under the
  QoS's 32. That isn't explained yet. 3994020, cancelled after 2.5 minutes at 32 CPUs, isn't counted.
- **A wait isn't billed, but it is time.** The GPUs doing work on average are the GPUs at once × (1 − the share
  lost) × the job's length / (its length + the wait) (`shape`'s `effective_gpus`):

  | Shape, at the median wait of its own size (Dec 14, 13:48) | Olmo | Qwen3 8B |
  |---|---|---|
  | 4 × 2 h, the 4-GPU median (at least 87.8) | 4.11 | 4.41 |
  | 2 × 4 h, the 2-GPU median (35.3) | 3.30 | 3.41 |
  | 1 × 8 h, the 1-GPU median (0.25) | 1.94 | 1.98 |

- **Olmo stays at 2 × 4 h.** 4 × 2 h would have more GPUs at work, but it loses 11%: about 17 GPU-hours more, which
  takes the projection to 706.9, over 700 (§4).
- **Qwen3 8B: 4 × 2 h only while the 4-GPU median wait is known to be under the break-even** against 2 × 4 h at the
  2-GPU median: about 149 minutes (139 for Olmo) at the 2-GPU median of 35.3 (Dec 14, 13:48); 135 and 126 at
  09:10's 21.5, 150 and 140 at 02:17's and 11:35's 36.1.
  Otherwise it's 2 × 4 h, which loses less (2.2%; the projection would be 688.1). The one 4-GPU job's 87.8 minutes
  is a lower bound: it never started, so whether it is under the break-even isn't known. Qwen3 8B's Phase 2 jobs run
  at 2 × 4 h; a 4-GPU job is tried again only when one more 4-GPU wait would settle it.
- **3994383 stayed queued while it cost nothing.** Still pending when Phase 2's first jobs were ready, it was
  cancelled (an own v2 job, 23:39:44), and its wait recorded as a lower bound.

**The calendar** (`compute_plan.py --start 2026-12-14`; `calendar`):
- **Inputs:**
  - each phase's GPU-hours after the cuts, with the jobs' start and end: Phase 2 36, Phase 3 133 (with E1's Sol
    part), Phase 4 130, Phase 5 383 (with E2);
  - the GPUs at work at Olmo's shape, which does most of the work;
  - the days of code, dry runs and verdicts the jobs don't overlap: half a day for Phase 2, a day each for Phases 3
    and 4, half a day for Phase 5.

| Phase | Expected: 2-GPU jobs wait the 2-GPU median, 35.3 minutes (3.3 GPUs at work) | Slow: they wait like the 4-GPU job, and code takes twice as long (2.8) |
|---|---|---|
| 2 | Dec 14 | Dec 14 – Dec 15 |
| 3 | Dec 14 – Dec 17 | Dec 15 – Dec 19 |
| 4 | Dec 17 – Dec 20 | Dec 19 – Dec 23 |
| 5 | Dec 20 – Dec 25 | Dec 23 – Dec 30 |

- **Phase 5 would end about Dec 25, and by Dec 30 in the slow case, if the GPUs are kept busy (below).** These moved a
  day on Dec 14 (from Dec 24 and Dec 29), when the first 2-GPU waits replaced the 1-GPU median; the 2-GPU median's
  fall to 21.5 minutes (Dec 14, 09:10) moved the expected end 11 hours earlier, and its rise to 35.3 and 36.1
  (10:33 and 11:35: the M1 jobs' 84- and 142-minute Monday waits) 11 hours later again (Dec 25, 15:41), and the
  first chained job's 0.1 back to 35.3 (13:48; Dec 25, 15:02): within Dec 25 each time. Reruns that used the whole
  margin (about 107 GPU-hours to 800) would take the slow case to about Dec 31.
- **Assumed:**
  - the GPUs are kept busy. **From Dec 14 (Ritik's answer to STATE's question 8):** `gate.py` allows 4 jobs
    submitted, running or pending, of which the QoS runs 2, and each model's next job is chained after its last
    (`--dependency=afterany:<last>,singleton`). So generation goes on between sessions, and the hours with no
    session no longer leave the GPUs idle (until then, 16 hours of sessions a day would have put Phase 5's end at
    about Dec 30). A new task still needs a session for its code, dry run and verdict: the calendar's code days;
  - the dry runs passed: the first two (4009175, 4009187) ran to their limit and saved nothing (the runner keyed
    its runs by the id vLLM returns, not the one passed in; fixed Dec 14, 426151d; 3.0 GPU-hours and about 2
    hours). On the second try Olmo's passed (4027367) and Qwen3 8B's failed at the unpack, a race between the
    parallel tars (fixed Dec 14, 44cea84). Qwen3 8B's third try passed (4033876);
  - no Sol outage.
- **The CSE 598 allocation's end date isn't known.**
  - Sol doesn't show it to a user: `sacctmgr show account` is refused, and `myaccounts` lists no dates.
  - One sign that it outlasts the semester: the spring 2026 class account for CSE 579 is still among Ritik's Sol
    accounts in December.
  - Ritik is asking (Dec 14). Until the answer, the plan assumes the allocation holds through Dec 31 (Ritik, Dec 14).
    If it ends before Phase 5 does, Phase 5 is the part at risk. A sudden end loses at most the jobs then running:
    `gen.py` saves each run as it finishes, and each ended job's outputs are copied to the Mac (gitignored).

## 4. Compute

**The planning rate is v1's measured vLLM rate:** 400 generated tokens/s per A100, with about 20 requests running
(the A39 bench, Nov 3).
- **Tokens per run** come from v1's runs:
  - Olmo 3 7B Think, about 12,000 (v1's E2), so 0.0085 GPU-hours a run;
  - Qwen3 8B with thinking on, about 6,300 (Track B), so 0.0044;
  - thinking off, about 1,000, so 0.0007.
- **Engine:** an HF-engine run (steering, masking) is planned at twice the cost.
- **Every line is replaced by its dry run's number.**
- **Measured (Dec 14, 13:41): M1's confidence runs** took 20.53 GPU-hours (Olmo's two jobs 12.82, Qwen3 8B's 4.33
  and its chained job 0.01, the dry runs 3.37, of which 3.02 saved nothing), against the line's 29. Their runs were
  shorter than the bench's (Olmo 8,735 tokens on average against 12,675; Qwen3 8B 4,497 against 7,541), and the
  engines faster at 64 in flight (about 520 and 1,300 tokens/s against 461 and 965). The total above isn't
  recomputed for it: about 9 GPU-hours more margin.
- **The blind runs are one pool** shared by B5, M3a, M3b and M4 (F's amendment 1). Each is paid for once, so a line below that
  counted its own blind runs is an over-count until its dry run replaces it.

| Line | Planned GPU-hours | From the bench (Dec 13) | After the cuts (Dec 13, Ritik's budget rule) |
|---|---|---|---|
| Phase 0: smoke jobs and the throughput bench | 4 | about 10 (6.4 used by 21:12; the startup rounds about 3) | about 8 (used) |
| Phase 2: M1's confidence runs (Olmo: 5 more samples on v1's 530 training questions, which already have 3; Qwen3 8B: 8) | 41 | 29 | 29 |
| Phase 2: B3 for Qwen3 8B (training) | 5 | 5 | 5 |
| Phase 3: B0, B1, B3 on validation | 31 | 24 | 24 |
| Phase 3: B4's direction and strength grid | 27 | 36 | 36 |
| Phase 3: M3a and M4 on validation | 24 | 19 | 19 |
| Phase 3: M5 on validation, both arms, with its dry runs (F's amendment 3, Dec 15) | | | about 16 |
| E1 (Sol's four settings and patching) | 60 | 50 | 50 |
| Phase 4: M1 (DPO pairs, SFT and DPO, one seed a model, validation) | 37 | 35 | 35 |
| Phase 4: M3b (training, validation) | 29 | 27 | 27 |
| Phase 4: M3c (the K grid, validation) | 45 | 67 | 67 |
| Phase 4: M2 (GRPO; capped at 150 before its verdict) | 120 | 120 | not run (cut 1) |
| Phase 5: the baselines on test (B0, B1, B3, B5 both models; B2 Olmo; B4; B6) | 158 | 136 | 113 (cuts 3 and 4) |
| Phase 5: the methods that pass (all six, at 3 seeds where trained; M2's seeds 2 and 3 excluded, see below): M1 86, M2 21, M3a 25, M3b 78, M3c 41, M4 5 | about 255 | 216 | 200 (no M2) |
| Phase 5: M5's chosen arm on test, if it passes (F's amendment 3) | | | about 14 |
| v2's E2 (B0 as solver; B1, B3 and the best method) | about 115 | 104 | 59 (cut 2) |
| The jobs' start and end (the shapes in §3) | | | 19 |
| **Total if every method passes** | **about 951** | **about 877** | **about 690; about 720 with M5 (F's amendment 3)** |

**The bench (Dec 13; [`results/bench_olmo.json`](results/bench_olmo.json),
[`results/bench_qwen3-8b.json`](results/bench_qwen3-8b.json)), at F's full 32,768-token budget, bf16 KV cache:**
- **Olmo:** 405 tokens/s at 32 in flight, **461 at 64**. Its runs average 12,675 tokens over the bench's 192 (14,850
  and 11,587 in the two settings), so **0.0076 GPU-hours a run**, against the plan's 0.0085.
- **Qwen3 8B:** **965 tokens/s at 64**, 925 at 128; 256 reached about 906 before the job's limit, not saved. Its runs
  average 7,541 tokens over 384, so **0.0022 a run**, half the plan's 0.0044.
- **The fp8 KV cache wasn't measured.** Its first setting failed at start: with fp8, vLLM picks FlashInfer's attention
  kernels, which compile with `nvcc`, and Sol's vLLM environment has none (the failure the smoke jobs had with
  FlashInfer's sampler). Using it would need a CUDA toolkit in the job and an amendment.
- **The right-hand column** is `research_v2/compute_plan.py` with those rates and tokens (871), with Phase 0 at what
  it used (+6).
  - HF-engine lines stay at the planning cost (twice a vLLM run at 400 tokens/s) until their dry runs.
  - Three lines don't reproduce from the docs even at the planning defaults (B4's grid +6.0, M3c's grid +16.8, Phase
    5's M3a −8.5), so their derived numbers are shown.
- **Of the script's 871:** vLLM generation 365 (Olmo 276, Qwen3 8B 78), HF-engine generation 193 (a planning
  figure), training and other fixed costs 313 (M2's 120 among them).
- **The range** over the tokens-a-run estimates: 840 (each setting's own mean) to 947 (the longest means seen),
  Phase 0's +6 included.

**This is over the 800-hour budget if every method passes, at the planning rate (951) and at the bench's (about
877).** What can bring it under:
- **The bench (Phase 0, done Dec 13):** v1 ran about 20 requests at a time, and a 7–8B model on an A100 serves more
  at higher concurrency. Planned before it: at 600 tokens/s or more, the total drops below 800 with no cut. Measured:
  Qwen3 8B 965, Olmo 461, so about 74 hours saved, not enough alone.
- **The HF-engine lines' dry runs** replace a planning figure (193 hours).
- **Not every method will pass validation.** Each one that fails saves its test line.

**Why v1 ran only about 20 at a time, and what the bench therefore tests** (Dec 13, from the models' configs in the
local Hugging Face cache):
- **Olmo 3 7B Think's KV cache limits concurrency, not the client.**
  - It has full multi-head attention (32 KV heads), 24 sliding-window layers (4,096 tokens) and 8 full-attention
    layers.
  - In bf16 a run of about 12,000 tokens holds about 1.6 GB in the sliding layers and 1.6 GB in the full ones. About 60
    GB of an A100 80 GB then fits about 20 runs, which is v1's "about 20 running".
  - More requests in flight won't raise Olmo's rate. An fp8 KV cache, which doubles the capacity, might.
- **Qwen3 8B is different:**
  - it uses grouped-query attention (8 KV heads), about 0.15 MB a token, so a run of about 6,300 tokens holds about
    0.9 GB, and about 60 fit;
  - it should run well above the 400 tokens/s planning rate;
  - its share of the plan (about a third of the evaluation hours) is where the bench is most likely to save.
- **So the bench measures:**
  - Olmo with a bf16 KV cache and with fp8, at 32 and 64 requests in flight;
  - Qwen3 8B in bf16 at 64, 128 and 256.
- **Adopting an fp8 KV cache for a model** changes its generation settings (F §4: v1's). So it would be fixed by an
  amendment before any F run, and used for every system on that model.

**If the projected total still exceeds 800 after the bench and the validation verdicts, cut in this order, and ask
Ritik first (a stop condition):**
1. v2's E2 reading (a) down to B1, B3 and the best method on one model;
2. M3c's test;
3. B6 at r ∈ {0.1, 0.5, 0.9} only;
4. B4's test on Qwen3 8B.

**M2's seeds 2 and 3 are not budgeted.** Each GRPO run costs about as much as a method's whole validation. If M2
passes, its extra seeds are Ritik's decision then.

**Ritik's budget rule (Dec 13, 23:12), which replaces the order above for this decision.** The projection is approved
if all four hold; otherwise cut M2 first, keeping M1, M3 and M4 whole, then the list above, until they do:
- the projected total, with both models' measured rates, is at most 700 GPU-hours, leaving room for reruns and
  failures;
- the job shape counts queue waits as well as the start (§3);
- each method's 150 GPU-hours before its validation verdict still holds;
- the calendar is written in §3, with the date Phase 5 would end.

**The result: four cuts, about 690 GPU-hours.**
- **The projection** is `research_v2/compute_plan.py`'s `projection`: the bench's rates, each model's pooled tokens a
  run (Olmo 12,675, Qwen3 8B 7,541), Phase 0 at what it used (about 7.7), and the jobs' start and end at the shapes in
  §3. HF-engine lines stay at their planning cost.

  | Step | Projection (GPU-hours) | Saves |
  |---|---|---|
  | No cut | 895.2 | |
  | 1. M2 isn't run ([F's amendment 2](prereg/F_fix-study.md)) | 758.6 | 136.6 |
  | 2. E2's reading (a) on Qwen3 8B only ([E2's amendment 4](prereg/E2_free-form-corrupted-returns.md)) | 713.3 | 45.4 |
  | 3. B6 on the test at r ∈ {0.1, 0.5, 0.9} only | 706.7 | 6.6 |
  | 4. B4's test on Qwen3 8B isn't run | **689.9** | 16.8 |

  - **Skipped:** the list's cut 2 (M3c's test), since Ritik's order keeps M3 whole. It alone would save about 45.
  - **Cut 2 on Olmo instead** would save about 22 fewer (711.9 after cut 4), over 700.
- **The margin:** about 10 under 700, and 110 (14%) under the 800 budget, for reruns and failures. The jobs' start and
  end are about 19 of the 690 (Olmo 15, Qwen3 8B 3).
- **Spent outside the plan so far** (Dec 14): Phase 2's failed dry runs, 3.0 GPU-hours on line M1, which saved
  nothing (their runs are still to make). With them the projection is about 693: 7 under 700, 107 under 800. M1
  before its verdict: about 67.
- **Each method before its verdict** (`before_verdict`; F §9's cap is 150), all well under:

  | M1 | M3a | M3b | M3c | M4 | M2 |
  |---|---|---|---|---|---|
  | 64.0 | 12.5 | 27.1 | 67.4 | 6.3 | not run |

  M3a's and M4's counts include their blind runs, which the pool shares (F's amendment 1), so they're upper bounds.
- **What isn't counted:** the HF-engine lines' and training's start and end, which their dry runs measure, and the
  end-of-job loss, measured Dec 14 for a vLLM job at about 1% of a job more than assumed (§3): about 2 GPU-hours.

## 5. Risks

| Risk | What happens |
|---|---|
| Sol access or the accounts' permission stays open | Phase 0's Sol part and everything after waits; Phase 1b's code and draws go on |
| Qwen3 8B's variance is larger than Olmo's | Phase 3's validation runs measure it; an amendment before the test adds questions |
| M1's confidence is badly calibrated | M1 reduces to consistency training on confident items; §13 of F fixes its threshold from training data |
| 2609.05587-like limited gains for M2 | M2 is last and capped; a negative result is reported as plainly as a positive one |
| E2's licences | Read on each card before download; any doubt stops and asks Ritik |
| A method beats the trade-off on Olmo only | F §8 reads each family by name; "in both families" is the strong claim |

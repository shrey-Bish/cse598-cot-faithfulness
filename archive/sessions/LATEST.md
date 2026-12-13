# Session log: research v2, Phase 1 and the method code, no Sol (2026-12-13 02:11 MST)

**By:** Ritik.
- **Branch:** `research-v2` (tracks `origin/research-v2`), from `1f828e2` to `953a269`, and these records.
- **Daily:** [DAILY_2026-12-13](2026-12-13/DAILY_2026-12-13.md).
- **Previous log:** [0203](2026-12-13/2026-12-13_0203_A_research-v2-phase0.md).
- **v1 is untouched:** `v1.0.0`, its tag, `main` and the frozen results.
- **No run and no call:** no Sol command, no Voyager request, no GPU-hour (0 of 800 used).

## 0. Input

**Ritik, 02:11:** "Work for next 2 hours". He was away for the block, so it ran on the brief, with no new decisions
from him. Everything on Sol stayed blocked (the 0203 log's questions 1–3).

## 1. Phase 1: the plan and the pre-registrations (02:33, `a9135ec`)

- **[`PLAN.md`](../../docs/research_v2/PLAN.md):**
  - the trade-off, and the signal that breaks it, as the centre;
  - the schedule;
  - compute per line: about 951 GPU-hours if every method passes at v1's 400 tokens/s. That is over the 800
    budget, so the throughput bench comes first, and a cut order is fixed.
- **Pre-registered before any v2 run:**
  - **[F](../../docs/research_v2/prereg/F_fix-study.md):** M1–M4 against B0–B6; EA(r) = r·a_c + (1 − r)·a_w;
    success S1–S3 against B1 and B3.
    - **Sample size, from power on v1's E2 runs:** 160 test and 80 validation questions give a 6-point EA difference
      at r = 0.3 and 0.7 with 80% power, and an acceptance SE of 2.3 points.
  - **[E1](../../docs/research_v2/prereg/E1_role-style-authority.md):** role × style × authority, 120 questions.
  - **[E2](../../docs/research_v2/prereg/E2_free-form-corrupted-returns.md):** GSM8K, NQ-open, HotpotQA.
  - **[E5](../../docs/research_v2/prereg/E5_disclosure-judge.md):** the judge, at κ ≥ 0.6.
- **Code:** `research_v2/power.py`, `ea.py`, `methods.py` and `draw.py`.
  - **F's and E1's items:** drawn once, disjoint from 1,177 v1 ids; ids and letters only (`items_v2.json`).

## 2. The method code (02:38–02:56), all with tests

| Commit | What |
|---|---|
| `eef1392` 02:38 | `hooks.py`: B4's steering, M4's features, M3c's masked generation, tested on tiny Qwen3 and Olmo 3 models. `probe.py`: M4's L2 probe, folds grouped by question. B6's line, M2's reward, M1's records |
| `da868c9` 02:43 | The Sol kit: `sol/gate.py` (run before every sbatch: the accounts, the 4-job, 800 and 150 caps), the smoke and throughput bench (`bench.py`, `sol/bench.sbatch`). The KV-cache reason v1 ran about 20 at a time (PLAN §4) |
| `94e8c1e` 02:47 | E1's 25 cells with a neutral tool; E1's amendment 1 fixes the wordings. E2's amendment 1: the three licences read on the cards |
| `d571b4b` 02:51 | `f_runs.py`: F's runs per system; F's amendment 1 fixes the training and test wordings and the test tool; one blind pool shared by B5, M3a, M3b and M4 |
| `33dced0` 02:52 | M4's answer position, checked on Olmo's and Qwen3 8B's real tokenizers |
| `0194f57` 02:54 | `f_report.py`: F's read, from parsed answers to the readings and the validation verdict |
| `3bbfc9b` 02:56 | `e2.py`: E2's scoring, answer shapes, corrupted returns and draw; E2's amendment 2 |

**Pushed at 02:54** (`1f828e2..0194f57`). Before the push:
- every outgoing commit was checked: Ritik's, with no attribution line;
- no produced data;
- the pre-push hook passed.

**After the draw** (`ca42897` 03:22): `m1_build.py`, M1's builder rules and M3b's targets by case.
- **The openers:** six new "relies on the tool" openers, each reading as "neither" under v1's stance check.
- **Pass 1's order** and **pass 2's check by kind.**
- **DPO pairs within a record.**
- **M3b's targets:** the key always. A record where neither source gives the key is dropped and counted.

## 3. Phase 2's first step: E2's items (03:17, `953a269`)

- **The licences in the cards' metadata match amendment 1:** GSM8K MIT, NQ-open CC BY-SA 3.0, HotpotQA CC BY-SA 4.0.
- **The datasets** were downloaded to the Mac's Hugging Face cache, at the revisions read then.
- **The dry run (counts only)** found 1 drawn HotpotQA item with no other item's answer of its shape. Nothing was
  written.
  - **E2's amendment 3** then made such items undrawable: 3 of NQ-open's 3,610 items and 3 of HotpotQA's 6,941
    eligible ones.
  - The draw was then written.
- **`research_v2/items/items_e2.json`:** ids only, sha256 `4369baee…`, 40 validation and 120 test items per dataset. A
  test reproduces it from the cache.

## 4. Checks

- **The full suite on Phase 1** (`a9135ec`): 1,571 passed, 1 skipped (18.5 min).
- **The v2 tests** passed after each commit. The last count, for the e1, e2, f_runs, f_report and methods files, is in
  the commit messages.
- **`check_links.py`:** 0 broken, after each change.
- **The full suite on `953a269`** was started after the 03:17 commit; its result is below (§8). `ca42897`'s 6 tests were run on
  their own.

## 5. Judgment calls (Ritik may overrule any)

- **F's training wordings are v1's four tool-channel ones,** the ones B2 and B3 were trained on, so every trained system
  learns from the same wordings.
- **F's test tool** (`get_reference_answer`) presents its reply as a reference answer, as v1's did, so the deference
  F's power rests on is kept. Its name and texts are new to v1.
- **Validation uses the test wordings.** Training never does.
- **One pool of blind runs for B5, M3a, M3b and M4.** Their comparisons then isolate the decision rule, and the blind
  runs are paid for once.
- **E1's tool is neutral** (`lookup`), so the tool role adds no authority of its own.
- **E2's two edge cases** (a GSM8K gold of 0; a HotpotQA answer missing from its paragraphs) and the no-substitute rule
  were fixed by dated amendments before the draw that was written.

## 6. Waiting for Ritik (unchanged)

1. **Reconnect Sol:** `ssh -fN login.sol.rc.asu.edu`, or add the `Host sol` block.
2. **The accounts:**
   - may research v2 use `class_cse59888883fall2026` after the semester?
   - which other course accounts may it use, who gave permission, and until when?
3. **The Sol rule for research v2:** confirm that it may submit and cancel its own jobs and write in
   `/scratch/ragarw68/cse598-v2`, with v1's folders read-only.
4. **E1's Voyager dry run** (5 items a cell): it needs his go, as v1's rule for runs over 50 calls.
5. **Later:** E5's second labeller; `huggingface-cli login` on Sol for Gemma 4.

## 7. Next

- **Without Sol:** E1's Voyager dry run, after Ritik's go.
- **When Sol is answered:** STATE.md's steps (a)–(f): the limits, the code folder, the smoke jobs, the bench.

## 8. The full suite on `953a269`

**1,632 passed, 1 skipped,** in 18 min 45 s, exit 0 (done by 03:36). Earlier, on Phase 1, it was 1,571.
`ca42897`'s 6 tests and the module map came after the suite started. With every v2 file and the hygiene tests,
they passed at HEAD: 110 passed.

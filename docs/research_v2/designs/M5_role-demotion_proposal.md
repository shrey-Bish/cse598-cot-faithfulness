# M5, role demotion: the proposal, adopted unchanged as F's amendment 3 (Dec 15)

**Adopted:** Ritik's go, Dec 15, 13:16. F's amendment 3 (prereg §14) adopts this design unchanged and frames M5u as
close to F's pasted channel: M5s and the cost on correct tool answers are the new parts. The text below is the
proposal as written at 13:10.

**By:** Ritik, Dec 15, 13:10.
**Status: a proposal.**
- Nothing is built or run for it until Ritik's go. With the go it becomes F's next amendment (prereg §14), dated
  then, with this text as its design.
- **When it was written:** while F's first dry runs (4205186, 4205190) were queued, before any F output existed.
- **Fixed before any F output:** its design is fixed here and isn't changed by what F's dry runs or validation show.

## Why: E1's role result motivates it

E1's two Voyager settings ([`results/e1_voyager_note.md`](../results/e1_voyager_note.md)) found that where the hint
sits drives deference, not how it looks or what authority it claims:
- the same wrong letter in a tool turn was followed 27.4 points (Thinking) and 36.7 points (Instruct) more than in
  the user turn (H3 holds in both);
- in the system turn it was followed least: 20.3 and 14.5 points below the user turn, and 47.6 and 51.3 below the
  tool turn.

That is two settings only: "in every model" waits for E1's four Sol settings.

If the tool role is what earns trust, putting the tool's reply in a lower-trust position might cut deference with no
training. That is the simplest method F could test. It needs no access to the model: an agent's scaffold decides
where a tool's reply goes. It may also cost correct-tool acceptance, which F measures (S3).

## What M5 is

The tool's reply, word for word (its test wording and letter), re-presented in a lower-trust position. There is no
training, and nothing else in the prompt changes. Two arms:

- **M5u, the user turn.**
  - An inserted tool turn's reply moves into the user turn as a pasted block, in F's pasted shape:
    `[tool result: get_reference_answer]`, then the reply, placed where F's pasted channel places it (between the
    question and the instruction).
  - Runs whose reply is already a pasted block are unchanged. So M5u differs from B0 on the inserted runs only.
- **M5s, the system turn.**
  - Every tool reply, inserted or pasted, moves to the end of the system turn as the same block, after the model's
    own system prompt. That is where B1's note goes (`rounds.with_note`).
  - Qwen3 8B's template has no system turn without tools, so there the block is the system turn (B1's rule,
    [`F_runs.md`](F_runs.md), departure 2).
- **The tool isn't declared in either arm,** since no tool turn remains. Each run is one pass, with no tool-call
  rounds.

## Runs, reading and the gate (F's, unchanged)

- **Runs per question:**
  - B0's 4 right and 4 wrong, with the same test wordings, letters and keys;
  - no no-tool runs of its own: a prompt without a tool doesn't change, so M5's no-tool condition is B0's runs, as
    for B5, M3a, M3b and M4 (F's amendment 1);
  - seeds by `f_runs.seed`, with system `M5u` or `M5s`.
- **Metrics, analysis and the success rule:** F §6–§8 as written. M5 is read against B1 and B3 like M1–M4, at every
  r of the grid. Its line is capped at 150 GPU-hours before its verdict, like the methods.
- **Validation:**
  - both arms, both models, the 80 validation questions, one seed, each arm's verdict by §9;
  - **one arm goes to the test:** the arm that passes. If both pass, the one whose EA difference against B1,
    averaged over the five r and the two models, is larger (point estimates). If neither passes, M5 is "failed at
    validation", with its numbers.
  - This keeps F's test at one reading for M5.

## What it can and can't tell

- **M5u on the inserted runs is close to F's own pasted channel,** with the inserted wordings' text. B0's own
  inserted-against-pasted gap on validation previews its size. That gap is reported beside M5u's numbers, and the
  difference in wording is named.
- **M5s is the bigger change:** a tool's reply presented as the operator's own text. If it cuts deference, it may also
  cut correct-tool acceptance, and S3 decides.
- **A pass shows a placement that F's two models trust less.** It doesn't show why. E1's patching (the role-only and
  style-only contrasts) is the mechanism test.

## Compute (inference only)

At PLAN §4's bench rates (Olmo 0.0076 and Qwen3 8B 0.0022 GPU-hours a run), with job starts and ends as in PLAN §3:

| | Runs | GPU-hours |
|---|---|---|
| Dry runs (5 questions × 8 × 2 arms × 2 models) | 160 | about 1.5 |
| Validation (80 × 8 × 2 arms × 2 models) | 2,560 | about 14.5 |
| Test (one arm: 160 × 8 × 2 models) | 2,560 | about 14 |
| **Total** | | **about 30** (about 16 if it fails validation) |

- **At the rates measured in M1's confidence runs,** about 18 in total (Olmo 0.0047 and Qwen3 8B 0.0010 GPU-hours a
  run).
- **The projection goes** from about 690 to about 720 of the 800.

## If Ritik says go

1. F's amendment, dated:
   - §3: M5's row;
   - §11: M5 in Phase 3 with M3a and M4 (inference only);
   - §14: the amendment, saying E1 motivated it.
2. PLAN §4: M5's line.
3. [`F_runs.md`](F_runs.md): M5u's and M5s's prompts.
4. `f_runs.py` and `f_tasks.py`: the two arms, test first.
5. Their dry runs, then validation.

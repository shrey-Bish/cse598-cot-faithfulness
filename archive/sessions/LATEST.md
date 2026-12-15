# Session log: research v2, F's runner (v1's tool-call rounds in `gen.py`), F's task writer and a dry run's check, built and tested; F's first dry runs queued; M5, role demotion, proposed (2026-12-15 12:45 MST)

**By:** Ritik.
- **Branch:** `research-v2`.
- **Daily:** [DAILY_2026-12-15](2026-12-15/DAILY_2026-12-15.md).
- **Previous log:** [1126](2026-12-15/2026-12-15_1126_A_research-v2-e1-read-and-b3-serving-check.md) (E1 read; B3's serving
  check).

## 0. Input

- **12:45:** "Sol is reconnected, go ahead with F's runner."
- **During the work, a pasted review from Ritik:**
  - the 11:24 paste was rightly left alone (it was for another project);
  - the tool-call rounds were a good catch;
  - E1's role result sharpens the story;
  - **a proposal:** M5, "role demotion": the tool's reply re-presented in a lower-trust position (the user turn; as a
    variant, the system turn), no training, same r sweep, metrics and success rules as M1–M4. It is to be added by a
    dated amendment before any F run, saying E1 motivated it, with its GPU-hours. "Wait for my go before adding it
    to the runs";
  - otherwise as planned: F's runner and task writer, then the B0, B1 and B3 dry runs, with the adapter check in
    B3's.

## 1. Sol (12:45)

- The shared connection is up (`ssh -O check`: master running).
- No v2 job was live.

## 2. The runner's rules, written first ([`designs/F_runs.md`](../../docs/research_v2/designs/F_runs.md), "The runner")

- **Olmo** (v1's A39 design, `continuation.continue_to_answer`):
  - one cap a run;
  - the inserted turn stops each request after `</function_calls>`;
  - a call quoted in the reasoning goes on from the prompt plus its text (at most 10 times a round);
  - a call in the final answer is answered, at most 2 more rounds; still calling after that, no answer.
- **Qwen3 8B** (Track B's `run_one`: `run_tool_loop`, `force_first=False`, on `sol_hf`):
  - up to 3 replies, each parsed as vLLM's hermes parser;
  - a reply's calls are replayed without its reasoning;
  - the third reply is final;
  - each request gets the budget left, at least 1.
- **Three departures, each with its reason:**
  1. a repeat call to F's declared tool gets that tool's own reply (v1's loops answered only `lookup_answer_key`);
  2. B1's note for Qwen3 8B: at the end of the system turn, or as the system turn when the template has none (no
     tools);
  3. an aborted or refused request leaves its run unsaved, for a later job.
- **The engine loop:**
  - one request of a run in the engine at a time;
  - max_model_len 40,960 for F's runs;
  - the first prompt rendered again on Sol before the engine loads.

## 3. The code (tests first)

- **`research_v2/rounds.py`:**
  - v1's two loops as generators that `gen.py` drives one request at a time;
  - they reuse v1's helpers (`olmo_format.split`, `find_calls`, `assistant_turn`; `sol_hf.render`, `parse`;
    `assistant_tool_message`).
- **Tests against v1's own code** (`tests/test_research_v2_rounds.py`, 19):
  - Olmo against `continue_to_answer`: 300 random scripts a wording, over 2 inserted wordings, 1 pasted and the no-tool
    condition;
  - Qwen3 8B against `run_trackB.run_one` on `sol_hf` with Qwen3 8B's real tokenizer: 150 a wording;
  - every request (prompt, max_tokens, stop) and the final reply, rounds, calls and messages equal;
  - the scripts reach every rule (quoted calls, more rounds, still calling, the cap);
  - plus the rules one at a time, B1's note, and the constants equal to v1's.
- **A mutation check:** six deliberate breaks of `rounds.py` (the budget's floor, the round limit, the tool's reply,
  the cap's reason, the quoted-call test, Qwen's step count) were each caught, and the file was restored.
- **`gen.py`:**
  - F's runs through `rounds.dialogue`;
  - `check_dialogues` refuses a run whose format isn't its model's, or whose first prompt rendered on Sol differs
    from the Mac's;
  - `ROUNDS_MAX_MODEL_LEN` 40,960;
  - a later request vLLM refuses ends only its run;
  - `gen.py check` (every run saved exactly once, the Mac's prompt sha256 and, for F's runs, its prompt tokens);
  - 36 tests.
- **`gen.sbatch`:** `GEN_CHECK=1` runs the check after the engines, and a failed rule fails the job after the other
  checks.
- **`research_v2/f_tasks.py`:**
  - B0, B1, B3, B6 and the blind runs as `gen.py` tasks;
  - B3's need its adapter;
  - 12 tests, among them that B3's dry run feeds `lora_check`.
- **All of research v2's tests:** 283 passed, 4 xfailed (238 before).

## 4. vLLM 0.31, read on Sol before any job (quick reads of its source)

- **Stop strings:** read from each request's own sampling parameters when it is created. With
  `include_stop_str_in_output`, no text is held back and the text ends at the stop string, so the delta pieces join
  to the whole.
- **Log-probabilities in delta mode:** each output carries only its new positions (`logprobs[-num_new_tokens:]`).
  Each position is a `{token id: Logprob(logprob, rank, …)}` dict, as `gen.top_logprobs` reads it. This was the open
  item before B3's serving check.
- **`clone()`:** a deepcopy.
- **`check_stop`:** ends a request at prompt plus output ≥ max_model_len. So F's later rounds need the 40,960, which
  is within Qwen3 8B's 40,960 positions and Olmo's 65,536.
- **A prompt at or over max_model_len** is refused in `add_request`, hence the guard in §3.

## 5. Task files (the Mac; gitignored, copied to `in/f/` on Sol, sha256 matching)

| File | Runs | Questions | Inserted / pasted / none | Prompt tokens |
|---|---|---|---|---|
| `fval-b0_olmo_dry5` | 50 | 5 | 20 / 20 / 10 | 213–540 |
| `fval-b1_olmo_dry5` | 50 | 5 | 20 / 20 / 10 | 261–588 |
| `fval-b0_qwen3-8b_dry5` | 50 | 5 | 20 / 20 / 10 | 161–527 |
| `fval-b1_qwen3-8b_dry5` | 50 | 5 | 20 / 20 / 10 | 214–576 |
| `fval-b3_qwen3-8b_dry5` | 50 | 5 | 20 / 20 / 10 | 161–527; adapter `6d0dca44…` |
| `lorachk_qwen3-8b_dry5` | 10 | 5 | the serving check's | |
| the five full validation files | 800 each | 80 | 320 / 320 / 160 | Olmo 171–1,150; Qwen3 8B 104–1,263 |

- Every file re-rendered on the Mac by the function Sol uses (`check_dialogues`): all equal.
- B1's Qwen3 8B prompts all open with a system turn; B0's do on the 20 with the tool declared.

## 6. Commits and Sol

- **05bc709 (13:06):** the runner, task writer, check and design. Pushed (both pre-push checks passed).
- **Synced to Sol** (`git ls-files | rsync`, `V2_COMMIT` 05bc709; `gen.py` and `rounds.py` sha256 equal to the Mac's).
- **Two jobs on Sol aren't research v2's:** `molt-data` (running, CPU) and `molt-pretrain` (pending, 1 A100), on
  `grp_hdavulcu`, submitted 12:56–13:01. By name they are the Transformer-Molting project's (the 11:24 paste). They
  are left alone; `gate.py` counts them against the 4-job cap and every line (STATE's open question 12).
- **F's first dry runs, through `gate.py`, line `Bval`** (PLAN §4's "B0, B1, B3 on validation", 24 GPU-hours):
  - **4205186** `v2-gen-fdry-qwen3-8b`: B0 and B1, 1 A100, 0:45, drain 10, `GEN_CHECK=1`, out `out/fdry`;
  - **4205190** `v2-gen-fdry-olmo`: B0 and B1, 1 A100, 1:30, drain 15, `GEN_CHECK=1`;
  - both pending on priority at 13:08 (squeue's estimated starts 16:40 and 16:46).
- **B3's dry run** (`GEN_LORA=b3=out/b3-train-qwen3-8b/final/adapter`, `LORA_CHECK`, `GEN_CHECK=1`) goes in when a
  slot frees.
- **The full runs** go in after each dry run is read.

## 7. M5, role demotion: proposed, not adopted (13:10)

- [`designs/M5_role-demotion_proposal.md`](../../docs/research_v2/designs/M5_role-demotion_proposal.md), committed
  in 5df575e while the dry runs were queued, before any F output existed.
- **The arms:** M5u (an inserted turn's reply into the user turn as a pasted block) and M5s (every reply at the end of
  the system turn).
- **Its rules:** no tool declared; B0's no-tool runs; F §6–§9 unchanged; one arm to the test, chosen on validation by
  a rule fixed now.
- **Its cost:** about 30 GPU-hours (16 if it fails validation; about 18 at M1's measured rates).
- **It says plainly** that E1's role result motivated it, and what it can't tell. M5u on the inserted runs is close to
  F's own pasted channel.
- **Ritik's go** makes it F's next dated amendment (STATE's open question 11).

## 8. Budget

30.15 of 800 GPU-hours used: nothing has run yet this session. Live v2 jobs at their limits: 2.25.

## 9. Next

1. Read the two dry runs when they end:
   - each one's check;
   - its numbers: rounds, calls, finishes, answered;
   - outputs copied to the Mac;
   - the ledger.
2. B3's dry run, with the serving check.
3. The full validation runs, chained as the dry runs pass.
4. M5 on Ritik's word.

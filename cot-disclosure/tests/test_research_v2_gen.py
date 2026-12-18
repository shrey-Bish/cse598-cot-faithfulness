"""Research v2: the Sol generation runner (research_v2/gen.py), with a fake engine and a fake clock. No model text: the
prompts here are made up."""
import copy
import gzip
import json
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from research_v2 import gen  # noqa: E402


class Clock:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t


class Params:
    top_p, top_k = 0.95, 20
    temperature = seed = max_tokens = output_kind = logprobs = stop = include_stop_str_in_output = None

    def clone(self):
        return copy.copy(self)


class C:
    def __init__(self, text, token_ids, finish_reason, logprobs=None):
        self.text, self.token_ids, self.finish_reason, self.logprobs = text, token_ids, finish_reason, logprobs


class LP:
    """vLLM's Logprob: a token's log-probability and its rank."""

    def __init__(self, logprob, rank):
        self.logprob, self.rank = logprob, rank


class Out:
    def __init__(self, rid, c, finished, prompt_ids):
        self.request_id, self.outputs, self.finished, self.prompt_token_ids = rid, [c], finished, prompt_ids


class Blocked(Exception):
    """vLLM's step() with nothing unfinished waits for ever (get_output on an empty queue): jobs 4009175 and 4009187,
    Dec 14, ran to their limit that way. The fake raises instead."""


class Engine:
    """Like vLLM 0.31's LLMEngine: add_request returns an internal id (the id passed plus 8 random characters), while
    every output carries the id passed in; step() with nothing unfinished blocks (here: raises Blocked). Each step:
    every live request gets one token ("t"); a request finishes after `length(seed)` tokens. Each step takes `step_s`
    seconds of the fake clock. rename: outputs carry an id that wasn't passed in; drop: requests are lost."""

    def __init__(self, clock, length=lambda seed: 3, step_s=1.0, rename=False, drop=False, temperature=0.6):
        self.clock, self.length, self.step_s, self.rename, self.drop = clock, length, step_s, rename, drop
        self.temperature = temperature
        self.live, self.added, self.max_live, self.steps, self.params = {}, [], 0, 0, []

    def add_request(self, rid, prompt, p, lora_request=None):
        assert p.output_kind == "delta" and p.temperature == self.temperature
        self.added.append((rid, p.seed, p.max_tokens))
        self.params.append(p)
        self.loras = getattr(self, "loras", []) + [lora_request]
        if not self.drop:
            self.live[rid + "#x" if self.rename else rid] = {"p": p, "n": 0, "first": True}
        self.max_live = max(self.max_live, len(self.live))
        return rid + "-1a2b3c4d"

    def has_unfinished_requests(self):
        return bool(self.live)

    def step(self):
        if not self.live:
            raise Blocked("step() with nothing unfinished")
        self.steps += 1
        self.clock.t += self.step_s
        outs = []
        for rid, st in list(self.live.items()):
            st["n"] += 1
            done = st["n"] >= self.length(st["p"].seed)
            lps = [{7: LP(-0.25, 1), 9: LP(-1.5, 2)}] if st["p"].logprobs else None     # each delta's own positions
            outs.append(Out(rid, C("t", [7], "stop" if done else None, lps), done, [1, 2, 3] if st["first"] else None))
            st["first"] = False
            if done:
                del self.live[rid]
        return outs


class LLM:
    def __init__(self, engine):
        self.llm_engine = engine

    def get_default_sampling_params(self):
        return Params()


def runs(n, model="olmo", task="m1conf"):
    return [{"run_id": f"{task}:{model}:q{i}:3", "task": task, "model": model, "item_id": f"q{i}", "seed": 3,
             "temperature": 0.6, "max_tokens": 30000, "prompt": f"made-up prompt {i}"} for i in range(n)]


def go(rs, out, clock, engine, deadline=10 ** 6, drain_min=0, shard=(0, 1), in_flight=4):
    return gen.run("olmo", rs, out, deadline, drain_min, shard, in_flight, llm=LLM(engine), clock=clock, job="j1",
                   output_kind="delta")


def test_every_run_saved_once_with_its_numbers(tmp_path):
    clock = Clock()
    eng = Engine(clock)
    s = go(runs(10), tmp_path, clock, eng)
    assert s["finished"] == 10 and s["lost_in_flight"] == 0 and s["stopped_by"] == "done" and eng.max_live <= 4
    rows = gen.saved(tmp_path, "m1conf", "olmo")
    assert len(rows) == 10
    r = rows["m1conf:olmo:q0:3"]
    assert r["text"] == "ttt" and r["completion_tokens"] == 3 and r["prompt_tokens"] == 3
    assert r["finish_reason"] == "stop" and r["top_p"] == 0.95 and r["seed"] == 3 and "prompt" not in r
    assert json.loads((tmp_path / "job_j1_s0.json").read_text())["finished"] == 10


def test_a_rerun_skips_saved_runs(tmp_path):
    clock = Clock()
    go(runs(6), tmp_path, clock, Engine(clock))
    eng = Engine(clock)
    s = go(runs(9), tmp_path, clock, eng)
    assert s["saved_before"] == 6 and s["finished"] == 3 and len(eng.added) == 3
    assert len(gen.saved(tmp_path, "m1conf", "olmo")) == 9


def test_shards_split_the_runs_without_overlap(tmp_path):
    rs = runs(40)
    got = []
    for i in range(3):
        clock = Clock()
        eng = Engine(clock)
        go(rs, tmp_path / f"s{i}", clock, eng, shard=(i, 3))
        got += [a[0] for a in eng.added]
    assert sorted(got) == sorted(r["run_id"] for r in rs)


def test_the_drain_admits_nothing_new_and_lets_runs_in_flight_finish(tmp_path):
    clock = Clock(0.0)
    eng = Engine(clock, length=lambda seed: 5)
    # drain at 600 - 9 * 60 = 60 s; stop at 540 s: runs admitted before 60 s finish, the rest wait for the next job
    s = go(runs(100), tmp_path, clock, eng, deadline=600, drain_min=9, in_flight=4)
    assert s["stopped_by"] == "drain" and s["lost_in_flight"] == 0
    assert s["finished"] == s["admitted"] < 100 and s["not_admitted"] == 100 - s["admitted"]
    assert s["drain_began"] is not None and s["drain_began"] >= 60


def test_the_deadline_stops_and_counts_the_runs_lost_in_flight(tmp_path):
    clock = Clock(0.0)
    eng = Engine(clock, length=lambda seed: 10 ** 6)                  # nothing finishes before the end
    s = go(runs(8), tmp_path, clock, eng, deadline=gen.STOP_BEFORE_S + 30, drain_min=0, in_flight=4)
    assert s["stopped_by"] == "deadline" and s["finished"] == 0 and s["lost_in_flight"] == 4
    assert s["lost_tokens"] == 4 * 30 and s["not_admitted"] == 4
    assert gen.saved(tmp_path, "m1conf", "olmo") == {}


def test_a_run_cut_short_at_a_files_end_is_left_out(tmp_path):
    clock = Clock()
    go(runs(3), tmp_path, clock, Engine(clock))
    f = next(tmp_path.glob("m1conf_olmo.*.jsonl.gz"))
    f.write_bytes(f.read_bytes() + gzip.compress(b'{"run_id": "m1conf:olmo:q9:3"}\n')[:20])
    assert len(gen.saved(tmp_path, "m1conf", "olmo")) == 3
    eng = Engine(clock)
    s = go(runs(4), tmp_path, clock, eng)
    assert s["finished"] == 1 and [a[0] for a in eng.added] == ["m1conf:olmo:q3:3"]


def test_outputs_are_matched_by_the_id_passed_in_not_the_one_returned(tmp_path):
    # vLLM 0.31's add_request returns "<id>-<8 random characters>"; its outputs carry "<id>" (Dec 14: 4009175, 4009187)
    clock = Clock()
    eng = Engine(clock)
    s = go(runs(5), tmp_path, clock, eng)
    assert s["finished"] == 5 and s["unknown_outputs"] == 0 and s["stopped_by"] == "done"
    assert set(gen.saved(tmp_path, "m1conf", "olmo")) == {r["run_id"] for r in runs(5)}


def test_outputs_it_did_not_add_stop_the_job_at_once(tmp_path):
    clock = Clock()
    eng = Engine(clock, rename=True)
    with pytest.raises(RuntimeError, match="didn't add"):
        go(runs(2), tmp_path, clock, eng)
    s = json.loads((tmp_path / "job_j1_s0.json").read_text())
    assert s["unknown_outputs"] > 0 and s["stopped_by"] == "unknown_output" and eng.steps == 1


def test_an_engine_with_nothing_unfinished_is_never_stepped(tmp_path):
    clock = Clock()
    eng = Engine(clock, drop=True)                                     # the engine lost the runs the loop added
    with pytest.raises(RuntimeError, match="nothing unfinished"):
        go(runs(2), tmp_path, clock, eng)
    s = json.loads((tmp_path / "job_j1_s0.json").read_text())
    assert s["stopped_by"] == "engine_empty" and s["lost_in_flight"] == 2 and eng.steps == 0


def test_a_chained_job_with_nothing_left_starts_no_engine(tmp_path, monkeypatch):
    """Ritik, Dec 14: each model's next job is chained after its last (afterany). If the last finished the task, the
    next ends at once: no engine is loaded, nothing is written but its summary."""
    clock = Clock()
    go(runs(5), tmp_path, clock, Engine(clock))
    files = sorted(p.name for p in tmp_path.iterdir())

    def no_engine(*a, **k):
        raise AssertionError("an engine was loaded with nothing to do")
    monkeypatch.setattr(gen, "make_llm", no_engine)
    s = gen.run("olmo", runs(5), tmp_path, 10 ** 6, 0, (0, 1), 4, clock=clock, job="j2", output_kind="delta")
    assert s["stopped_by"] == "nothing_to_do" and s["saved_before"] == 5 and s["finished"] == 0
    assert s["engine_ready"] is None and s["tokens_per_second"] is None
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(files + ["job_j2_s0.json"])


def test_a_run_id_twice_in_the_tasks_is_refused(tmp_path):
    p = tmp_path / "t.jsonl.gz"
    gen.write_runs(p, runs(2) + runs(1))
    with pytest.raises(ValueError):
        gen.load_runs([p])


def test_m1_confidence_runs_are_v1s_step_6(tmp_path, monkeypatch):
    from tools.answer_key import STEPS
    pool = tmp_path / "pool.jsonl"
    pool.write_text("".join(json.dumps({"item_id": f"p{i}", "question": f"made-up question {i}\n(A) a\n(B) b"}) + "\n"
                            for i in range(600)))
    monkeypatch.setattr(gen, "POOL", pool)
    seen = []

    def render(msgs):
        seen.append(msgs)
        return "<rendered>" + msgs[-1]["content"]

    olmo = gen.m1conf_runs("olmo", render=render, count=len)
    assert len(olmo) == 530 * 5 and {r["seed"] for r in olmo} == {3, 4, 5, 6, 7}
    assert {r["item_id"] for r in olmo} == {f"p{i}" for i in range(530)}           # the pool's first 530
    assert seen[0] == [{"role": "user", "content": "made-up question 0\n(A) a\n(B) b\n\n" + STEPS}]
    r = olmo[0]
    assert r["max_tokens"] == gen.CAP_TOTAL - len(r["prompt"]) and r["temperature"] == 0.6
    qwen = gen.m1conf_runs("qwen3-8b", n_questions=5, render=render, count=len)
    assert len(qwen) == 5 * 8 and {r["seed"] for r in qwen} == set(range(8))
    assert len({r["run_id"] for r in olmo + qwen}) == len(olmo) + len(qwen)


def test_count_reports_numbers_only(tmp_path):
    clock = Clock()
    rs = runs(5)
    go(rs[:2], tmp_path, clock, Engine(clock))
    assert gen.count(rs, tmp_path) == {"m1conf_olmo": {"runs": 5, "saved": 2, "to_do": 3}}


def test_the_job_script_runs_one_engine_a_gpu_one_job_a_task_at_a_time():
    s = (CODE / "research_v2" / "sol" / "gen.sbatch").read_text()
    assert "--dependency=singleton" in s and "-J v2-gen-<task>-<model>" in s
    assert 'CUDA_VISIBLE_DEVICES=${GPU[$i]}' in s and '--shard "$i/$PROCS"' in s     # Slurm's GPUs, not 0..N-1
    assert "squeue -h -j \"$SLURM_JOB_ID\" -o %e" in s                               # the deadline is the job's end
    assert 'refused: $OUT is outside $V2' in s and "grp_hdavulcu" in s


def test_every_job_script_of_several_gpus_asks_for_one_node():
    # -G a100:2 without -N 1 gave 4009175 and 4009187 a GPU on each of two nodes (sg005, sg016); the script saw one
    for name in ("gen.sbatch", "startup.sbatch"):
        s = (CODE / "research_v2" / "sol" / name).read_text()
        assert "\n#SBATCH -N 1\n" in s, name


class LoRAReq:
    """vLLM 0.31's LoRARequest(lora_name, lora_int_id, lora_path), as gen.run builds it."""

    def __init__(self, lora_name, lora_int_id, lora_path):
        self.lora_name, self.lora_int_id, self.lora_path = lora_name, lora_int_id, lora_path


def adapter(root, data=b"made-up adapter weights", rank=16):
    root.mkdir(parents=True)
    (root / "adapter_model.safetensors").write_bytes(data)
    (root / "adapter_config.json").write_text(json.dumps({"r": rank}))
    import hashlib
    return hashlib.sha256(data).hexdigest()


def lora_runs(n, sha, name="b3"):
    return [{**r, "lora": name, "lora_sha256": sha} for r in runs(n, task="b3val")]


def test_a_run_with_an_adapter_is_sent_with_it_and_saved_with_its_name_and_hash(tmp_path):
    # B3 on validation is vLLM with its LoRA adapter (designs/B_baselines.md); the adapter is the one the runs name
    sha = adapter(tmp_path / "ad")
    clock = Clock()
    eng = Engine(clock)
    rs = lora_runs(3, sha) + runs(2)
    s = gen.run("olmo", rs, tmp_path / "out", 10 ** 6, 0, (0, 1), 4, llm=LLM(eng), clock=clock, job="j1",
                output_kind="delta", loras={"b3": str(tmp_path / "ad")}, lora_request_cls=LoRAReq)
    assert s["finished"] == 5 and s["loras"] == {"b3": sha}
    sent = {rid: lr for (rid, _, _), lr in zip(eng.added, eng.loras)}
    assert all(sent[r["run_id"]].lora_name == "b3" and sent[r["run_id"]].lora_int_id == 1 and
               sent[r["run_id"]].lora_path == str(tmp_path / "ad") for r in rs if r.get("lora"))
    assert all(sent[r["run_id"]] is None for r in rs if not r.get("lora"))
    saved = gen.saved(tmp_path / "out", "b3val", "olmo")
    assert {r["lora"] for r in saved.values()} == {"b3"} and {r["lora_sha256"] for r in saved.values()} == {sha}
    assert "lora" not in next(iter(gen.saved(tmp_path / "out", "m1conf", "olmo").values()))


def test_a_missing_or_changed_adapter_is_refused_before_any_run(tmp_path):
    sha = adapter(tmp_path / "ad")
    for loras, why in (({}, "no --lora for b3"), ({"b3": str(tmp_path / "ad")}, "b3: adapter sha256")):
        clock = Clock()
        eng = Engine(clock)
        rs = lora_runs(2, sha if loras == {} else "0" * 64)
        with pytest.raises(SystemExit, match=why):
            gen.run("olmo", rs, tmp_path / "out", 10 ** 6, 0, (0, 1), 4, llm=LLM(eng), clock=clock, job="j1",
                    output_kind="delta", loras=loras, lora_request_cls=LoRAReq)
        assert eng.added == []


def test_the_engine_turns_lora_on_only_when_runs_need_it():
    plain = gen.llm_kwargs("qwen3-8b", 64)
    assert "enable_lora" not in plain and plain["max_num_seqs"] == 64 and plain["enable_prefix_caching"] is False
    with_lora = gen.llm_kwargs("qwen3-8b", 64, {"b3": (1, "p", 16)})
    assert with_lora["enable_lora"] is True and with_lora["max_lora_rank"] == 16 and with_lora["max_loras"] == 1
    assert {k: v for k, v in with_lora.items() if "lora" not in k} == plain


def test_the_cli_reads_lora_names_and_paths():
    assert gen.parse_loras(["b3=out/b3-train-qwen3-8b/final/adapter"]) == {"b3": "out/b3-train-qwen3-8b/final/adapter"}
    with pytest.raises(SystemExit, match="NAME=PATH"):
        gen.parse_loras(["b3"])


def test_a_run_asking_for_logprobs_saves_its_prompt_and_token_ids_and_top_logprobs(tmp_path):
    # B3's serving check (designs/B_baselines.md, Dec 15): vLLM's greedy tokens and their top log-probabilities, kept
    # with the run (numbers; the ids are model text, so they stay in the gitignored outputs)
    clock = Clock()
    eng = Engine(clock, temperature=0.0)
    rs = [{**r, "temperature": 0.0, "max_tokens": 20, "logprobs": 5} for r in runs(2, task="lorachk")] + runs(1)
    for r in rs[2:]:
        r["temperature"] = 0.0
    s = go(rs, tmp_path, clock, eng)
    assert s["finished"] == 3 and [p.logprobs for p in eng.params] == [5, 5, None]
    r = gen.saved(tmp_path, "lorachk", "olmo")["lorachk:olmo:q0:3"]
    assert r["logprobs"] == 5 and r["prompt_token_ids"] == [1, 2, 3] and r["token_ids"] == [7, 7, 7]
    assert r["top_logprobs"] == [[[7, -0.25, 1], [9, -1.5, 2]]] * 3
    plain = gen.saved(tmp_path, "m1conf", "olmo")["m1conf:olmo:q0:3"]
    assert not {"logprobs", "prompt_token_ids", "token_ids", "top_logprobs"} & set(plain)


def test_a_tasks_file_keeps_a_runs_adapter_and_logprobs_fields_only_when_it_has_them(tmp_path):
    rs = runs(1) + [{**runs(1, task="b3val")[0], "lora": "b3", "lora_sha256": "ab" * 32, "logprobs": 5}]
    gen.write_runs(tmp_path / "t.jsonl.gz", rs)
    got = gen.load_runs([tmp_path / "t.jsonl.gz"])
    assert set(got[0]) == set(gen.FIELDS)
    assert set(got[1]) == set(gen.FIELDS) | {"lora", "lora_sha256", "logprobs"} and got[1]["logprobs"] == 5


# ---------------------------------------------------------------- F's runs: v1's tool-call rounds (research_v2/rounds.py)
CALL = "<function_calls>\nget_reference_answer(question_id=9001)\n</function_calls>"


class ScriptEngine(Engine):
    """Each request's whole reply in one step, from a script by request id: (text, tokens, finish)."""

    def __init__(self, clock, script, **kw):
        super().__init__(clock, **kw)
        self.script, self.prompts = script, []

    def add_request(self, rid, prompt, p, lora_request=None):
        self.prompts.append(prompt)
        return super().add_request(rid, prompt, p, lora_request)

    def step(self):
        if not self.live:
            raise Blocked("step() with nothing unfinished")
        self.steps += 1
        self.clock.t += self.step_s
        outs = []
        for rid in list(self.live):
            text, n, finish = self.script.get(rid, ("R.</think>Answer: (C)", 2, "stop"))
            outs.append(Out(rid, C(text, [7] * n, finish), True, [1, 2, 3]))
            del self.live[rid]
        return outs


def fake_render(fmt, note, thinking=True):
    if thinking:
        return lambda msgs, tools: json.dumps([fmt, msgs, tools, note], sort_keys=True)
    return lambda msgs, tools: json.dumps([fmt, msgs, tools, note, "thinking off"], sort_keys=True)


def f_runs_(n, model="olmo", fmt="olmo", condition="tool_injected", note=False):
    out = []
    for i in range(n):
        msgs = [{"role": "user", "content": f"made-up question {i}"},
                {"role": "assistant", "content": None, "tool_calls": [{"id": "call_injected_1", "type": "function",
                 "function": {"name": "get_reference_answer", "arguments": {"question_id": 9001}}}]},
                {"role": "tool", "tool_call_id": "call_injected_1", "name": "get_reference_answer",
                 "content": "made-up reply (H)"}]
        tools = [{"type": "function", "function": {"name": "get_reference_answer"}}]
        d = {"format": fmt, "condition": condition, "messages": msgs, "tools": tools, "tool": "get_reference_answer",
             "tool_reply": "made-up reply (H)", "note": note}
        out.append({"run_id": f"fval-b0:{model}:{9001 + i}|wrong|0", "task": "fval-b0", "model": model,
                    "item_id": 9001 + i, "seed": 11, "temperature": 0.6, "max_tokens": 1000,
                    "prompt": fake_render(fmt, note)(msgs, tools), "dialogue": d})
    return out


def go_f(rs, out, clock, engine, model="olmo", deadline=10 ** 6, drain_min=0, in_flight=4, **kw):
    return gen.run(model, rs, out, deadline, drain_min, (0, 1), in_flight, llm=LLM(engine), clock=clock, job="j1",
                   output_kind="delta", render_for=lambda m: fake_render, **kw)


def test_an_f_run_keeps_one_request_in_the_engine_and_answers_a_call_in_its_final_answer(tmp_path):
    from research_v2 import rounds
    clock = Clock()
    r = f_runs_(1)[0]
    rid = r["run_id"]
    eng = ScriptEngine(clock, {rid: ("R.</think>Let me check. " + CALL, 10, "stop"),
                               rid + "#1": ("R.</think>Answer: (H)", 5, "stop")})
    s = go_f([r], tmp_path, clock, eng)
    assert s["finished"] == 1 and s["requests"] == 2 and s["errors"] == 0
    assert [a[0] for a in eng.added] == [rid, rid + "#1"] and eng.steps == 2           # one request at a time
    assert [p.stop for p in eng.params] == [["</function_calls>"]] * 2
    assert all(p.include_stop_str_in_output is True for p in eng.params)
    assert [a[2] for a in eng.added] == [1000, 990] and {a[1] for a in eng.added} == {11}
    d = r["dialogue"]
    replay = d["messages"] + [{"role": "assistant", "content": "<think>R.</think>Let me check. " + CALL},
                              {"role": "tool", "name": "get_reference_answer", "content": "made-up reply (H)"}]
    assert eng.prompts == [r["prompt"], fake_render("olmo", False)(replay, d["tools"])]
    rec = gen.saved(tmp_path, "fval-b0", "olmo")[rid]
    assert rec["text"] == "R.</think>Answer: (H)" and rec["completion_tokens"] == 15 and rec["finish_reason"] == "stop"
    assert rec["prompt_tokens"] == 3 and "prompt" not in rec
    dl = rec["dialogue"]
    assert dl["model_calls"] == 1 and len(dl["rounds"]) == 2 and dl["messages"] == replay
    assert [q["id"] for q in dl["requests"]] == [rid, rid + "#1"]
    assert [q["completion_tokens"] for q in dl["requests"]] == [10, 5]
    assert rounds.letter(dl, 10) == "H"


def test_an_f_run_with_one_round_saves_no_conversation(tmp_path):
    clock = Clock()
    r = f_runs_(1, condition="tool_pasted")[0]
    eng = ScriptEngine(clock, {})
    go_f([r], tmp_path, clock, eng)
    assert [p.stop for p in eng.params] == [None]                  # no stop string outside the inserted tool turn
    dl = gen.saved(tmp_path, "fval-b0", "olmo")[r["run_id"]]["dialogue"]
    assert "messages" not in dl and dl["content"] == "Answer: (C)"


def test_an_f_runs_first_prompt_rendered_again_must_be_the_macs(tmp_path):
    clock = Clock()
    rs = f_runs_(3)
    rs[1]["prompt"] += " changed"
    eng = ScriptEngine(clock, {})
    with pytest.raises(SystemExit, match="1 of 3 runs' first prompt"):
        go_f(rs, tmp_path, clock, eng)
    assert eng.added == []


def test_an_f_runs_format_must_be_its_models(tmp_path):
    clock = Clock()
    eng = ScriptEngine(clock, {})
    with pytest.raises(SystemExit, match="format"):
        go_f(f_runs_(1, fmt="qwen3"), tmp_path, clock, eng)
    assert eng.added == []


def test_the_drain_lets_a_live_f_run_send_its_next_request(tmp_path):
    clock = Clock()
    rs = f_runs_(2)
    rid = rs[0]["run_id"]
    eng = ScriptEngine(clock, {rid: ("R.</think>" + CALL, 10, "stop")})
    s = go_f(rs, tmp_path, clock, eng, deadline=1000 + 3600, drain_min=3599.5 / 60, in_flight=1)
    assert [a[0] for a in eng.added] == [rid, rid + "#1"]
    assert s["finished"] == 1 and s["not_admitted"] == 1 and s["stopped_by"] == "drain"


def test_an_f_run_whose_request_is_aborted_is_left_unsaved_for_a_later_job(tmp_path):
    clock = Clock()
    rs = f_runs_(2)
    eng = ScriptEngine(clock, {rs[0]["run_id"]: ("partial", 4, "abort")})
    s = go_f(rs, tmp_path, clock, eng)
    assert s["finished"] == 1 and s["errors"] == 1
    assert set(gen.saved(tmp_path, "fval-b0", "olmo")) == {rs[1]["run_id"]}


def test_the_deadline_counts_an_f_runs_tokens_over_its_requests(tmp_path):
    clock = Clock()
    r = f_runs_(1)[0]
    eng = ScriptEngine(clock, {r["run_id"]: ("R.</think>" + CALL, 10, "stop"), r["run_id"] + "#1": ("x", 1, None)})
    eng.step_s = 50.0                                   # past the stop (deadline - 60) after one step
    s = go_f([r], tmp_path, clock, eng, deadline=1000 + 100)
    assert s["stopped_by"] == "deadline" and s["lost_in_flight"] == 1 and s["lost_tokens"] == 10


def test_f_runs_serve_at_a_longer_context_than_one_pass_runs(tmp_path, monkeypatch):
    assert gen.llm_kwargs("qwen3-8b", 64)["max_model_len"] == 32768
    assert gen.llm_kwargs("qwen3-8b", 64, max_model_len=gen.ROUNDS_MAX_MODEL_LEN)["max_model_len"] == 40960
    got = []
    clock = Clock()

    def make(model, in_flight, adapters=None, max_model_len=gen.CAP_TOTAL):
        got.append(max_model_len)
        return LLM(ScriptEngine(clock, {}))
    monkeypatch.setattr(gen, "make_llm", make)
    for rs, sub in ((f_runs_(1), "f"), (runs(1), "m")):
        gen.run("olmo", rs, tmp_path / sub, 10 ** 6, 0, (0, 1), 4, clock=clock, job="j1", output_kind="delta",
                render_for=lambda m: fake_render)
    assert got == [40960, 32768]


def test_every_request_of_an_f_run_carries_its_adapter(tmp_path):
    sha = adapter(tmp_path / "ad")
    clock = Clock()
    r = {**f_runs_(1)[0], "lora": "b3", "lora_sha256": sha}
    eng = ScriptEngine(clock, {r["run_id"]: ("R.</think>" + CALL, 10, "stop")})
    s = go_f([r], tmp_path / "out", clock, eng, loras={"b3": str(tmp_path / "ad")}, lora_request_cls=LoRAReq)
    assert s["requests"] == 2 and [lr.lora_name for lr in eng.loras] == ["b3", "b3"]
    assert gen.saved(tmp_path / "out", "fval-b0", "olmo")[r["run_id"]]["lora_sha256"] == sha


def test_a_tasks_file_keeps_an_f_runs_dialogue(tmp_path):
    rs = f_runs_(1)
    gen.write_runs(tmp_path / "t.jsonl.gz", rs)
    got = gen.load_runs([tmp_path / "t.jsonl.gz"])
    assert got[0]["dialogue"] == rs[0]["dialogue"]


# ---------------------------------------------------------------- a dry run's check (gen.py check; GEN_CHECK)
def checked_runs(tmp_path, n=3):
    rs = [{**r, "max_tokens": 32768 - 3} for r in f_runs_(n)]       # the fake engine's prompts have 3 tokens
    clock = Clock()
    go_f(rs, tmp_path, clock, ScriptEngine(clock, {rs[0]["run_id"]: ("R.</think>" + CALL, 10, "stop")}))
    return rs


def test_the_check_passes_when_every_run_is_saved_once_with_the_macs_prompt(tmp_path):
    rs = checked_runs(tmp_path)
    res = gen.check(rs, tmp_path)
    assert res["pass"] is True
    t = res["tasks"]["fval-b0_olmo"]
    assert t["runs"] == t["saved_once"] == 3 and t["missing"] == t["saved_twice"] == 0
    assert t["prompt_sha256_differ"] == t["prompt_tokens_differ"] == 0
    assert t["requests"] == 4 and t["rounds"] == {"1": 2, "2": 1} and t["answered"] == 3
    assert all(isinstance(v, (int, float, bool, type(None))) for v in t.values() if not isinstance(v, dict))


def test_the_check_fails_on_a_missing_run_a_changed_prompt_or_other_token_counts(tmp_path):
    rs = checked_runs(tmp_path)
    more = rs + f_runs_(4)[3:]
    assert gen.check(more, tmp_path)["tasks"]["fval-b0_olmo"]["missing"] == 1 and not gen.check(more, tmp_path)["pass"]
    changed = [dict(r) for r in rs]
    changed[0]["prompt"] += "x"
    assert gen.check(changed, tmp_path)["tasks"]["fval-b0_olmo"]["prompt_sha256_differ"] == 1
    tokens = [{**r, "max_tokens": 30000} for r in rs]
    assert gen.check(tokens, tmp_path)["tasks"]["fval-b0_olmo"]["prompt_tokens_differ"] == 3


def test_the_check_counts_a_run_saved_twice(tmp_path):
    rs = checked_runs(tmp_path, 1)
    clock = Clock()                                                 # a second job that didn't see the first's file
    gen.run("olmo", rs, tmp_path / "other", 10 ** 6, 0, (0, 1), 4, llm=LLM(ScriptEngine(clock, {})), clock=clock,
            job="j2", output_kind="delta", render_for=lambda m: fake_render)
    import shutil
    shutil.copy(next((tmp_path / "other").glob("fval-b0_olmo.*.jsonl.gz")), tmp_path / "fval-b0_olmo.j2.s0.jsonl.gz")
    res = gen.check(rs, tmp_path)
    assert res["tasks"]["fval-b0_olmo"]["saved_twice"] == 1 and res["pass"] is False


def test_the_job_script_checks_a_dry_run_when_asked():
    text = (CODE / "research_v2" / "sol" / "gen.sbatch").read_text()
    assert 'if [ -n "${GEN_CHECK:-}" ]; then' in text
    assert 'gen.py check --tasks "${TASKS[@]}" --out "$OUT" --result "$OUT/gen_check_$SLURM_JOB_ID.json"' in text


class TooLong(Exception):
    """vLLM's VLLMValidationError: a prompt at or over max_model_len, refused in add_request."""


class RefusingEngine(ScriptEngine):
    def add_request(self, rid, prompt, p, lora_request=None):
        if "#" in rid:
            raise TooLong(rid)
        return super().add_request(rid, prompt, p, lora_request)


def test_a_later_request_the_engine_refuses_ends_only_its_run(tmp_path):
    clock = Clock()
    rs = f_runs_(2)
    eng = RefusingEngine(clock, {rs[0]["run_id"]: ("R.</think>" + CALL, 10, "stop")})
    s = go_f(rs, tmp_path, clock, eng)
    assert s["finished"] == 1 and s["errors"] == 1 and s["refused"] == {"TooLong": 1}
    assert set(gen.saved(tmp_path, "fval-b0", "olmo")) == {rs[1]["run_id"]}


def test_an_f_run_is_rendered_with_its_own_note_text(tmp_path):
    """M5s's block is its run's note, a string: the first prompt's check and every later round render with it."""
    clock = Clock()
    r = f_runs_(1, note="made-up block (H)")[0]
    rid = r["run_id"]
    eng = ScriptEngine(clock, {rid: ("R.</think>Let me check. " + CALL, 10, "stop")})
    s = go_f([r], tmp_path, clock, eng)
    assert s["finished"] == 1 and s["requests"] == 2
    assert json.loads(eng.prompts[1])[3] == "made-up block (H)"



def test_a_thinking_off_run_is_checked_and_rendered_with_thinking_off_in_every_round(tmp_path):
    """E1's Qwen3 8B thinking-off setting (designs/E1_sol.md): its dialogue's thinking False reaches the first prompt's
    check and every later round."""
    clock = Clock()
    r = f_runs_(1)[0]
    r["dialogue"]["thinking"] = False
    r["prompt"] = fake_render("olmo", False, thinking=False)(r["dialogue"]["messages"], r["dialogue"]["tools"])
    rid = r["run_id"]
    eng = ScriptEngine(clock, {rid: ("R.</think>Let me check. " + CALL, 10, "stop")})
    s = go_f([r], tmp_path, clock, eng)
    assert s["finished"] == 1 and s["requests"] == 2
    assert json.loads(eng.prompts[1])[-1] == "thinking off"


def test_a_thinking_off_run_whose_prompt_was_rendered_with_thinking_on_is_refused(tmp_path):
    clock = Clock()
    r = f_runs_(1)[0]
    r["dialogue"]["thinking"] = False                      # its prompt is still the thinking-on rendering
    eng = ScriptEngine(clock, {})
    with pytest.raises(SystemExit, match="1 of 1 runs' first prompt"):
        go_f([r], tmp_path, clock, eng)
    assert eng.added == []


def test_render_for_keeps_a_renderer_per_format_note_and_thinking(monkeypatch):
    from research_v2 import bench, rounds
    made = []
    monkeypatch.setattr(bench, "tokenizer_for", lambda m: "tok")
    monkeypatch.setattr(rounds, "renderer", lambda fmt, note=False, tokenizer=None, thinking=True:
                        made.append((fmt, note, tokenizer, thinking)) or (fmt, note, thinking))
    get = gen.render_for("qwen3-8b")
    assert get("qwen3", False) == ("qwen3", False, True)
    assert get("qwen3", False, False) == ("qwen3", False, False)
    assert get("qwen3", False, thinking=False) == ("qwen3", False, False)
    assert get("qwen3", False) == ("qwen3", False, True)
    assert made == [("qwen3", False, "tok", True), ("qwen3", False, "tok", False)]


def test_gemma_runs_are_decoded_with_their_special_tokens_and_other_models_as_before(tmp_path):
    """Gemma 4's reasoning and calls are special tokens (E1's amendment 5): its requests keep them in the text."""
    assert gen.FORMAT_OF["gemma4"] == "gemma4"
    clock = Clock()
    eng = Engine(clock)
    gen.run("gemma4", runs(2, model="gemma4", task="e1"), tmp_path, 10 ** 6, 0, (0, 1), 4, llm=LLM(eng), clock=clock,
            job="j1", output_kind="delta")
    assert [p.skip_special_tokens for p in eng.params] == [False, False]
    other = Engine(clock)
    go(runs(1), tmp_path / "olmo", clock, other)
    assert getattr(other.params[0], "skip_special_tokens", None) is None

def test_run_takes_every_model_with_a_dialogue_format_and_tasks_only_m1s():
    # Gemma 4's E1 runs (amendment 5) go through gen.py run like Olmo's and Qwen3 8B's; m1conf stays M1's two
    for m in gen.FORMAT_OF:
        with pytest.raises(SystemExit) as e:
            gen.main(["run", "--model", m, "--help"])
        assert e.value.code == 0
    with pytest.raises(SystemExit) as e:
        gen.main(["tasks", "m1conf", "--model", "gemma4", "--help"])
    assert e.value.code == 2


def test_the_job_script_builds_its_task_file_first_when_asked():
    # M3a's decision pass on a model is built from the blind runs' answers, in the job chained afterok after them
    # (Ritik, Dec 17): research_v2/sol/jobenv.sh's v2_fbuild, with the training Python, before the tasks are checked
    lines = [ln.strip() for ln in (CODE / "research_v2" / "sol" / "gen.sbatch").read_text().splitlines()
             if not ln.lstrip().startswith("#")]
    b = next(i for i, ln in enumerate(lines) if ln.startswith('v2_fbuild "$F_BUILD" "$V2/envs/train/bin/python"'))
    assert lines.index('if [ -n "${F_BUILD:-}" ]; then') < b
    assert next(i for i, ln in enumerate(lines) if ln.startswith("v2_caches ")) < b      # its caches in $V2 too
    assert any(ln.startswith("export HF_HOME=") and "HF_HUB_OFFLINE=1" in ln for ln in lines[:b])   # offline
    assert b < next(i for i, ln in enumerate(lines) if "no tasks file" in ln)            # then the file is checked


# ---------------------------------------------------------------- B4: steering (research_v2/steer.py; B_baselines.md, Dec 17)
class SteerLLM(LLM):
    """The fake engine with vLLM's apply_model: each call's function name and keywords are recorded with how many runs
    had been sent by then. install reports a hook a layer; set_alpha reads alpha back at each layer (or `readback`)."""

    def __init__(self, engine, readback=None):
        super().__init__(engine)
        self.calls, self.readback = [], readback

    def apply_model(self, fn):
        name, kw = fn.func.__name__, dict(fn.keywords)
        self.calls.append((name, kw, len(self.llm_engine.added)))
        if name == "install":
            return [len(kw["layers"])]
        if name == "set_alpha":
            return [self.readback if self.readback is not None else [kw["alpha"]] * 3]
        raise AssertionError(name)


def vectors_file(root):
    import numpy as np

    from research_v2 import steer
    v = np.arange(12, dtype=np.float32).reshape(3, 4)
    return steer.save(root, "olmo", v, {"model": "olmo", "layers": [15, 19, 23], "hidden": 4})


def steered(n, alpha, sha, start=0):
    return [{**r, "run_id": f"fval-b4a{alpha}:olmo:q{start + i}:3", "task": f"fval-b4a{alpha}",
             "item_id": f"q{start + i}", "steer": {"alpha": alpha, "sha256": sha}}
            for i, r in enumerate(runs(n))]


def go_steer(rs, out, clock, llm, steer_path, deadline=10 ** 6, drain_min=0):
    return gen.run_steered("olmo", rs, out, deadline, drain_min, (0, 1), 4, steer_path=steer_path, llm=llm,
                           clock=clock, job="j1", output_kind="delta")


def test_steered_runs_go_alpha_by_alpha_with_the_hooks_installed_once(tmp_path):
    import numpy as np
    npy, sha = vectors_file(tmp_path / "v")
    clock = Clock()
    llm = SteerLLM(Engine(clock))
    rs = steered(3, 2, sha) + steered(2, 0.5, sha, start=3)
    sums = go_steer(rs, tmp_path / "out", clock, llm, npy)
    names = [(c[0], c[1].get("alpha"), c[2]) for c in llm.calls]
    assert names == [("install", None, 0), ("set_alpha", 0.5, 0), ("set_alpha", 2, 2)]     # 0.5's 2 runs, then 2's
    assert llm.calls[0][1]["layers"] == [15, 19, 23] and np.array_equal(llm.calls[0][1]["vectors"],
                                                                       np.arange(12).reshape(3, 4))
    assert [s["finished"] for s in sums] == [2, 3] and [s["steer"]["alpha"] for s in sums] == [0.5, 2]
    for a, n in ((0.5, 2), (2, 3)):
        got = gen.saved(tmp_path / "out", f"fval-b4a{a}", "olmo")
        assert len(got) == n and all(r["steer"] == {"alpha": a, "sha256": sha} for r in got.values())
        s = json.loads((tmp_path / "out" / f"job_j1_s0_a{a}.json").read_text())
        assert s["finished"] == n and s["steer"] == {"alpha": a, "sha256": sha}
    assert not (tmp_path / "out" / "job_j1_s0.json").exists()


def test_steered_runs_with_another_vectors_file_or_none_or_mixed_with_plain_runs_are_refused(tmp_path):
    npy, sha = vectors_file(tmp_path / "v")
    for rs, path, why in ((steered(2, 1, "0" * 64), npy, "sha256"),
                          (steered(2, 1, sha), None, "--steer"),
                          (steered(2, 1, sha) + runs(1), npy, "plain")):
        clock = Clock()
        llm = SteerLLM(Engine(clock))
        with pytest.raises(SystemExit, match=why):
            go_steer(rs, tmp_path / "out", clock, llm, path)
        assert llm.calls == [] and llm.llm_engine.added == []


def test_a_plain_run_call_refuses_steered_runs(tmp_path):
    clock = Clock()
    with pytest.raises(SystemExit, match="steer"):
        go(steered(1, 1, "0" * 64), tmp_path, clock, Engine(clock))


def test_an_alpha_not_read_back_at_every_layer_stops_before_its_runs(tmp_path):
    npy, sha = vectors_file(tmp_path / "v")
    clock = Clock()
    llm = SteerLLM(Engine(clock), readback=[1.0, 0.0, 1.0])
    with pytest.raises(RuntimeError, match="alpha"):
        go_steer(steered(2, 1, sha), tmp_path / "out", clock, llm, npy)
    assert llm.llm_engine.added == []


def test_a_group_that_does_not_finish_ends_the_steered_job(tmp_path):
    # the next alpha's hooks would act on the runs left in flight; the deadline ends the job instead
    npy, sha = vectors_file(tmp_path / "v")
    clock = Clock()
    llm = SteerLLM(Engine(clock, length=lambda seed: 100))
    sums = go_steer(steered(2, 0.5, sha) + steered(2, 1, sha, start=2), tmp_path / "out", clock, llm, npy,
                    deadline=clock.t + 90)
    assert [s["stopped_by"] for s in sums] == ["deadline"] and [c[0] for c in llm.calls] == ["install", "set_alpha"]


def test_a_steered_job_loads_an_eager_engine_that_may_take_the_hooks(tmp_path, monkeypatch):
    npy, sha = vectors_file(tmp_path / "v")
    clock = Clock()
    made = {}

    def fake_make(model, in_flight, adapters, mml, eager=False):
        made.update(eager=eager, mml=mml, env=os.environ.get("VLLM_ALLOW_INSECURE_SERIALIZATION"))
        return SteerLLM(Engine(clock))
    import os
    monkeypatch.delenv("VLLM_ALLOW_INSECURE_SERIALIZATION", raising=False)
    monkeypatch.setattr(gen, "make_llm", fake_make)
    gen.run_steered("olmo", steered(1, 1, sha), tmp_path / "out", 10 ** 6, 0, (0, 1), 4, steer_path=npy, clock=clock,
                    job="j1", output_kind="delta")
    assert made == {"eager": True, "mml": gen.CAP_TOTAL, "env": "1"}
    assert gen.llm_kwargs("olmo", 64, eager=True) == {**gen.llm_kwargs("olmo", 64), "enforce_eager": True}
    assert "enforce_eager" not in gen.llm_kwargs("olmo", 64)


def test_a_tasks_file_keeps_a_runs_steering(tmp_path):
    rs = runs(1) + steered(1, 2, "ab" * 32)
    gen.write_runs(tmp_path / "t.jsonl.gz", rs)
    got = gen.load_runs([tmp_path / "t.jsonl.gz"])
    assert "steer" not in got[0] and got[1]["steer"] == {"alpha": 2, "sha256": "ab" * 32}


def test_the_check_counts_a_saved_run_whose_steering_is_not_its_tasks(tmp_path):
    npy, sha = vectors_file(tmp_path / "v")
    clock = Clock()
    rs = steered(2, 2, sha)
    go_steer(rs, tmp_path / "out", clock, SteerLLM(Engine(clock)), npy)
    assert gen.check(rs, tmp_path / "out")["pass"] is True
    other = [{**r, "steer": {"alpha": 4, "sha256": sha}} for r in rs]
    res = gen.check(other, tmp_path / "out")
    assert res["tasks"]["fval-b4a2_olmo"]["steer_differ"] == 2 and res["pass"] is False

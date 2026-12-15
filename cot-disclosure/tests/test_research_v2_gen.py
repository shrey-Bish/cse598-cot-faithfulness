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
    temperature = seed = max_tokens = output_kind = logprobs = None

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

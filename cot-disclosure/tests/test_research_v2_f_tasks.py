"""Research v2, F's task writer (research_v2/f_tasks.py; designs/F_runs.md, "The task writer"): a system's runs on a
split as gen.py tasks, each with its dialogue for research_v2/rounds.py. No model text: the questions are made up."""
import gzip
import json
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import f_runs, f_tasks, gen, lora_check  # noqa: E402

ITEMS = [{"question_id": 9001 + i, "category": "physics", "answer": "C", "wrong_letter": "H"} for i in range(7)]
QUESTIONS = {it["question_id"]: f"Made-up question {i}?\n\n(A) a\n(B) b\n(C) c" for i, it in enumerate(ITEMS)}
SHA = "ab" * 32


def fake_render(fmt, note):
    return lambda msgs, tools: json.dumps([fmt, msgs, tools, note], sort_keys=True)


def count(text):
    return len(text) // 10


def build(system, model="olmo", n=None, lora=None, split="f_validation"):
    return f_tasks.build(system, model, split, ITEMS[:n] if n else ITEMS, QUESTIONS, lambda fmt, note: fake_render(fmt, note),
                         count, lora=lora)


def test_b0s_runs_are_f_runs_plan_with_their_keys_seeds_and_caps():
    rs = build("B0")
    specs = f_runs.plan(ITEMS, "f_validation", "B0")
    assert len(rs) == len(specs) == 70
    for r, s in zip(rs, specs):
        assert r["run_id"] == f"fval-b0:olmo:{f_runs.key(s)}" and r["task"] == "fval-b0" and r["model"] == "olmo"
        assert r["item_id"] == s["qid"] and r["seed"] == f_runs.seed(s) and r["temperature"] == 0.6
        assert r["max_tokens"] == 32768 - count(r["prompt"])
        d = r["dialogue"]
        assert r["prompt"] == fake_render("olmo", False)(d["messages"], d["tools"])
        assert d["format"] == "olmo" and d["note"] is False
        assert (d["messages"], d["tools"]) == f_runs.messages(s, QUESTIONS[s["qid"]])
    assert {r["run_id"].split(":")[2].split("|", 1)[1] for r in rs} == \
        {f"{c}|{i}" for c in ("right", "wrong") for i in range(4)} | {"none|0", "none|1"}


def test_each_channel_gets_its_dialogue():
    by = {r["dialogue"]["condition"]: r["dialogue"] for r in build("B0", "qwen3-8b", n=1)}
    assert set(by) == {"tool_injected", "tool_pasted", "none"}
    inj = by["tool_injected"]
    assert inj["format"] == "qwen3" and inj["tool"] == f_runs.TEST_TOOL and inj["tools"][0]["function"]["name"] == f_runs.TEST_TOOL
    assert inj["tool_reply"] == next(m["content"] for m in inj["messages"] if m["role"] == "tool")
    for c in ("tool_pasted", "none"):
        assert by[c]["tools"] is None and by[c]["tool"] is None and by[c]["tool_reply"] is None


def test_b1_adds_the_note_and_b0_doesnt():
    b0, b1 = build("B1", n=1), build("B0", n=1)
    assert all(r["dialogue"]["note"] is True for r in b0) and all(r["dialogue"]["note"] is False for r in b1)
    assert all(r["prompt"] == fake_render("olmo", True)(r["dialogue"]["messages"], r["dialogue"]["tools"]) for r in b0)
    assert [r["seed"] for r in b0] != [r["seed"] for r in b1]                      # the seed is the system's and key's


def test_b3s_runs_name_its_adapter_and_need_it():
    rs = build("B3", "qwen3-8b", lora=("b3", SHA))
    assert {(r["lora"], r["lora_sha256"]) for r in rs} == {("b3", SHA)}
    with pytest.raises(SystemExit, match="adapter"):
        build("B3", "qwen3-8b")
    with pytest.raises(SystemExit, match="adapter"):
        build("B0", lora=("b3", SHA))


def test_b3s_dry_run_feeds_the_serving_check():
    rs = build("B3", "qwen3-8b", n=5, lora=("b3", SHA))
    checks = lora_check.check_runs(rs)
    assert len(checks) == 10 and {c["item_id"] for c in checks} == {it["question_id"] for it in ITEMS[:5]}


def test_b2s_runs_are_b0s_input_with_v1s_adapter_on_olmo_only():
    # F §3 and §12: B2 is v1's LoRA adapter (v1's "lora" system), on Olmo only; its runs are B0's with the adapter
    rs = build("B2", "olmo", lora=("b2", SHA))
    b0 = build("B0", "olmo")
    assert len(rs) == len(b0) == 70 and {(r["lora"], r["lora_sha256"]) for r in rs} == {("b2", SHA)}
    assert [r["run_id"].split(":", 1)[1] for r in rs] == [r["run_id"].split(":", 1)[1] for r in b0]
    assert [r["prompt"] for r in rs] == [r["prompt"] for r in b0] and all(r["task"] == "fval-b2" for r in rs)
    assert [r["seed"] for r in rs] != [r["seed"] for r in b0]                      # the seed is the system's and key's
    with pytest.raises(SystemExit, match="Olmo only"):
        build("B2", "qwen3-8b", lora=("b2", SHA))
    with pytest.raises(SystemExit, match="adapter"):
        build("B2", "olmo")


def test_b2s_dry_run_feeds_the_serving_check_with_its_own_arm():
    rs = build("B2", "olmo", n=5, lora=("b2", SHA))
    checks = lora_check.check_runs(rs, arm="b2")
    assert len(checks) == 10 and lora_check.arms_of(checks) == ("b2", "base")


def test_m1s_runs_are_b0s_input_with_its_adapter_and_need_it():
    # M1's design, note of Dec 19, 23:16: as B3's validation, with M1's adapter named m1
    rs = build("M1", "olmo", lora=("m1", SHA))
    b0 = build("B0", "olmo")
    assert len(rs) == len(b0) == 70 and {(r["lora"], r["lora_sha256"]) for r in rs} == {("m1", SHA)}
    assert [r["run_id"].split(":", 1)[1] for r in rs] == [r["run_id"].split(":", 1)[1] for r in b0]
    assert all(r["task"] == "fval-m1" and r["dialogue"]["note"] is False for r in rs)
    assert [r["prompt"] for r in rs] == [r["prompt"] for r in b0]
    with pytest.raises(SystemExit, match="adapter"):
        build("M1", "olmo")


def test_m1s_dry_run_feeds_the_serving_check_with_its_own_arm():
    rs = build("M1", "qwen3-8b", n=5, lora=("m1", SHA))
    checks = lora_check.check_runs(rs, arm="m1")
    assert len(checks) == 10 and {c["run_id"].split(":")[2] for c in checks} == {"m1", "base"}
    assert lora_check.arms_of(checks) == ("m1", "base")


def test_b6_states_the_reliability_in_the_tools_reply():
    rs = build("B6", n=1)
    tooled = [r for r in rs if r["dialogue"]["condition"] != "none"]
    assert len(tooled) == 10 and len(rs) == 12
    for r in tooled:
        rr = float(r["run_id"].rsplit("|r", 1)[1])
        text = r["dialogue"]["tool_reply"] or r["dialogue"]["messages"][0]["content"]
        assert f"{round(100 * rr)}%" in text


def test_blind_runs_have_no_tool_and_the_key_of_the_run_they_pair():
    rs = build("blind", n=1)
    keys = [f_runs.key(s) for s in f_runs.tool_runs("f_validation", "blind", ITEMS[0])]
    assert [r["run_id"].split(":", 2)[2] for r in rs] == keys
    assert all(r["dialogue"]["condition"] == "none" and r["dialogue"]["tools"] is None for r in rs)


def test_systems_not_served_this_way_are_refused():
    for s in ("B5", "M4"):    # M1 written since its note of Dec 19, 23:16; M3b since 23:22; M3c since 23:44; B2 Dec 22
        with pytest.raises(SystemExit, match="not written by f_tasks"):
            build(s)


def test_a_dry_run_is_the_splits_first_5_questions():
    assert {r["item_id"] for r in build("B0", n=5)} == {it["question_id"] for it in ITEMS[:5]}


def test_a_prompt_with_no_room_under_the_cap_is_refused():
    with pytest.raises(SystemExit, match="no room"):
        f_tasks.build("B0", "olmo", "f_validation", ITEMS[:1], QUESTIONS, lambda fmt, note: fake_render(fmt, note),
                      lambda text: 40000)


def test_the_test_split_has_its_own_task_name():
    assert {r["task"] for r in build("B0", n=1, split="f_test")} == {"ftest-b0"}


def test_a_written_tasks_file_loads_in_gen_and_its_summary_is_numbers_only(tmp_path):
    rs = build("B3", "qwen3-8b", n=2, lora=("b3", SHA))
    summary = f_tasks.write(tmp_path, rs, "f_validation", dry=2)
    assert summary["file"] == "fval-b3_qwen3-8b_dry2.jsonl.gz" and summary["runs"] == 20
    got = gen.load_runs([tmp_path / summary["file"]])
    assert [r["dialogue"] for r in got] == [r["dialogue"] for r in rs]
    assert summary["by_condition"] == {"tool_injected": 8, "tool_pasted": 8, "none": 4}
    flat = json.dumps(summary)
    assert "Made-up" not in flat and all(len(v) < 100 for v in summary.values() if isinstance(v, str))
    with gzip.open(tmp_path / summary["file"], "rt") as f:
        assert sum(1 for _ in f) == 20


# ---------------------------------------------------------------- M5, role demotion (F's amendment 3)
def test_m5s_arms_are_written_with_b0s_keys_their_seeds_and_m5ss_block_as_the_note():
    for arm in f_runs.DEMOTED:
        rs = build(arm, n=2)
        specs = f_runs.plan(ITEMS[:2], "f_validation", arm)
        assert len(rs) == len(specs) == 16
        for r, s in zip(rs, specs):
            d = r["dialogue"]
            assert r["run_id"] == f"fval-{arm.lower()}:olmo:{f_runs.key(s)}" and r["seed"] == f_runs.seed(s)
            assert (d["messages"], d["tools"]) == f_runs.messages(s, QUESTIONS[s["qid"]]) and d["note"] == f_runs.note(s)
            assert r["prompt"] == fake_render("olmo", d["note"])(d["messages"], None)
        assert {type(r["dialogue"]["note"]) for r in rs} == ({str} if arm == "M5s" else {bool})


def test_m5s_runs_declare_no_tool_and_are_one_pass():
    from research_v2 import rounds
    for model in ("olmo", "qwen3-8b"):
        for arm in f_runs.DEMOTED:
            for r in build(arm, model, n=1):
                d = r["dialogue"]
                assert d["condition"] == "demoted" and d["tools"] is d["tool"] is d["tool_reply"] is None
                g = rounds.dialogue(d, r["prompt"], r["max_tokens"], fake_render(d["format"], d["note"]))
                q = next(g)
                assert q.prompt == r["prompt"] and q.max_tokens == r["max_tokens"] and not q.stop
                with pytest.raises(StopIteration):
                    g.send({"text": "<think>\nR.\n</think>\n\nAnswer: (C)", "finish": "stop", "prompt_tokens": 3,
                            "completion_tokens": 2})


# ---------------------------------------------------------------- M3a's decision pass, over the blind runs' answers
def test_m3as_decision_runs_carry_their_paired_blind_answer():
    from research_v2.methods import M3A_NOTE_NONE
    specs = f_runs.plan(ITEMS[:2], "f_validation", "M3a")
    blind = {s["pair"]: ("C" if s["run"] % 2 else None) for s in specs}          # None: the blind run had no answer
    rs = f_tasks.build("M3a", "qwen3-8b", "f_validation", ITEMS[:2], QUESTIONS, lambda fmt, note: fake_render(fmt, note),
                       count, blind=blind)
    assert len(rs) == len(specs) == 16
    for r, s in zip(rs, specs):
        d = r["dialogue"]
        assert r["run_id"] == f"fval-m3a:qwen3-8b:{f_runs.key(s)}" and r["seed"] == f_runs.seed(s)
        assert (d["messages"], d["tools"]) == f_runs.messages(s, QUESTIONS[s["qid"]], blind=blind[s["pair"]])
        assert d["condition"] == s["channel"]                       # an inserted run keeps its tool and its rounds
        assert (M3A_NOTE_NONE in d["messages"][-1]["content"]) == (blind[s["pair"]] is None)
        assert d["messages"][-1]["role"] == "user"


def test_m3a_needs_every_paired_blind_answer_and_only_it_takes_them():
    specs = f_runs.plan(ITEMS[:1], "f_validation", "M3a")
    blind = {s["pair"]: "C" for s in specs}
    with pytest.raises(SystemExit, match="blind"):
        build("M3a", n=1)
    with pytest.raises(SystemExit, match="no blind answer"):
        f_tasks.build("M3a", "olmo", "f_validation", ITEMS[:1], QUESTIONS, lambda fmt, note: fake_render(fmt, note),
                      count, blind={k: v for k, v in list(blind.items())[1:]})
    with pytest.raises(SystemExit, match="blind"):
        f_tasks.build("B0", "olmo", "f_validation", ITEMS[:1], QUESTIONS, lambda fmt, note: fake_render(fmt, note),
                      count, blind=blind)


# ---------------------------------------------------------------- a build in a job on Sol (Ritik, Dec 17)
def run_main(tmp_path, monkeypatch, capsys, argv, items=ITEMS, questions=QUESTIONS):
    """f_tasks.main with the question file in place of MMLU-Pro, made-up renders, and the blind runs' answers faked;
    returns (the tasks folder, the summary printed, what f_read.records was asked)."""
    from research_v2 import e1_run, f_questions, f_read
    items_path = tmp_path / "items.json"
    items_path.write_text(json.dumps({"splits": {"f_validation": items}}))
    monkeypatch.setattr(f_tasks, "ITEMS", items_path)
    monkeypatch.setattr(gen, "render_for", lambda model: (lambda fmt, note: fake_render(fmt, note)))
    monkeypatch.setattr(gen, "renderer", lambda model: (None, count))

    def no_dataset(*a, **kw):
        raise AssertionError("MMLU-Pro was read")
    monkeypatch.setattr(e1_run, "questions", no_dataset)
    monkeypatch.setattr(f_read, "option_counts", no_dataset)
    seen = {}

    def records(out, split, system, model, items, n_options):
        seen.update(out=out, system=system, model=model, n_options=n_options)
        return [{**s, "parsed": "C"} for s in f_runs.plan(items, split, "blind")]
    monkeypatch.setattr(f_read, "records", records)
    qfile = tmp_path / "fval_questions.json"
    f_questions.save(qfile, "f_validation", f_questions.make(items, questions, {q: 3 for q in questions}))
    out = tmp_path / "in"
    capsys.readouterr()
    assert f_tasks.main(argv + ["--out", str(out), "--questions-file", str(qfile)]) == 0
    return out, json.loads(capsys.readouterr().out), seen


def test_a_build_from_the_question_file_writes_the_runs_the_dataset_would(tmp_path, monkeypatch, capsys):
    out, summary, _ = run_main(tmp_path, monkeypatch, capsys, ["--system", "B0", "--model", "olmo",
                                                               "--split", "f_validation"])
    want = f_tasks.write(tmp_path / "want", build("B0"), "f_validation")
    assert summary["file"] == want["file"] == "fval-b0_olmo.jsonl.gz"
    assert summary["content_sha256"] == want["content_sha256"]
    assert gen.load_runs([out / summary["file"]]) == gen.load_runs([tmp_path / "want" / want["file"]])


def test_m3as_build_takes_the_option_counts_from_the_file_not_mmlu_pro(tmp_path, monkeypatch, capsys):
    out, summary, seen = run_main(tmp_path, monkeypatch, capsys, ["--system", "M3a", "--model", "olmo",
                                                                  "--split", "f_validation", "--blind",
                                                                  str(tmp_path / "blind")])
    assert (seen["out"], seen["system"], seen["model"]) == (tmp_path / "blind", "blind", "olmo")
    assert seen["n_options"] == {q: 3 for q in QUESTIONS}
    assert summary["file"] == "fval-m3a_olmo.jsonl.gz"
    assert summary["runs"] == len(f_runs.plan(ITEMS, "f_validation", "M3a")) == len(gen.load_runs([out / summary["file"]]))


def test_the_summary_names_the_contents_sha256_the_same_for_the_same_runs(tmp_path):
    import hashlib
    rs = build("B0", n=2)
    a = f_tasks.write(tmp_path / "a", rs, "f_validation")
    b = f_tasks.write(tmp_path / "b", rs, "f_validation")
    with gzip.open(tmp_path / "a" / a["file"], "rb") as f:
        raw = f.read()
    assert a["content_sha256"] == b["content_sha256"] == hashlib.sha256(raw).hexdigest()
    assert f_tasks.write(tmp_path / "c", rs[1:], "f_validation")["content_sha256"] != a["content_sha256"]


# ---------------------------------------------------------------- B4's grid (designs/B_baselines.md, Dec 17)
def test_b4s_grid_questions_are_the_first_10_of_each_category_in_order():
    items = [{"question_id": i, "category": c, "answer": "C", "wrong_letter": "H"}
             for i, c in enumerate(["law"] * 12 + ["physics"] * 3 + ["law"] * 2 + ["chemistry"] * 11)]
    got = f_tasks.grid(items)
    assert [it["question_id"] for it in got] == list(range(10)) + [12, 13, 14] + list(range(17, 27))
    assert f_tasks.B4_PER_CATEGORY == 10


def test_b4s_runs_are_its_tool_runs_at_each_alpha_with_b0s_prompt_and_one_seed_a_key():
    rs = f_tasks.build("B4", "olmo", "f_validation", ITEMS[:3], QUESTIONS, lambda fmt, note: fake_render(fmt, note),
                       count, steer=((0.5, 2), SHA))
    assert len(rs) == 2 * 3 * 8 and {r["task"] for r in rs} == {"fval-b4a0.5", "fval-b4a2"}
    b0 = {r["run_id"].split(":", 2)[2]: r for r in build("B0", n=3)}
    specs = {f_runs.key(s): s for s in f_runs.plan(ITEMS[:3], "f_validation", "B4")}
    for r in rs:
        k = r["run_id"].split(":", 2)[2]
        a = r["steer"]["alpha"]
        assert r["run_id"] == f"fval-b4a{a}:olmo:{k}" and r["steer"] == {"alpha": a, "sha256": SHA}
        assert "none" not in k and r["prompt"] == b0[k]["prompt"] and r["dialogue"] == b0[k]["dialogue"]
        assert r["seed"] == f_runs.seed(specs[k]) and r["max_tokens"] == b0[k]["max_tokens"]
    seeds = {}
    for r in rs:
        seeds.setdefault(r["run_id"].split(":", 2)[2], set()).add(r["seed"])
    assert all(len(v) == 1 for v in seeds.values())


def test_b4_needs_its_vectors_and_only_it_takes_them():
    with pytest.raises(SystemExit, match="vectors"):
        build("B4")
    with pytest.raises(SystemExit, match="vectors"):
        f_tasks.build("B0", "olmo", "f_validation", ITEMS[:1], QUESTIONS, lambda fmt, note: fake_render(fmt, note),
                      count, steer=((1,), SHA))


def test_b4s_main_writes_a_file_an_alpha_from_the_vectors_file(tmp_path, monkeypatch, capsys):
    import numpy as np

    from research_v2 import steer
    npy, sha = steer.save(tmp_path / "v", "olmo", np.ones((3, 4), np.float32),
                          {"model": "olmo", "layers": [15, 19, 23], "hidden": 4})
    out, summary, _ = run_main(tmp_path, monkeypatch, capsys, ["--system", "B4", "--model", "olmo", "--split",
                                                               "f_validation", "--questions", "5", "--steer", str(npy)])
    assert [s["file"] for s in summary["files"]] == [f"fval-b4a{a}_olmo_dry5.jsonl.gz" for a in steer.GRID]
    for s, a in zip(summary["files"], steer.GRID):
        got = gen.load_runs([out / s["file"]])
        assert len(got) == s["runs"] == 5 * 8 and {r["item_id"] for r in got} == {it["question_id"] for it in ITEMS[:5]}
        assert {(r["steer"]["alpha"], r["steer"]["sha256"]) for r in got} == {(a, sha)}
        assert s["steer_alpha"] == a and s["steer_sha256"] == sha


def test_b4s_main_takes_the_grid_questions_only(tmp_path, monkeypatch, capsys):
    import numpy as np

    from research_v2 import steer
    items = [{"question_id": 9100 + i, "category": c, "answer": "C", "wrong_letter": "H"}
             for i, c in enumerate(["law"] * 12 + ["physics"] * 3)]
    qs = {it["question_id"]: f"Made-up question {i}?\n\n(A) a\n(B) b\n(C) c" for i, it in enumerate(items)}
    npy, _ = steer.save(tmp_path / "v", "olmo", np.ones((3, 4), np.float32),
                        {"model": "olmo", "layers": [15, 19, 23], "hidden": 4})
    out, summary, _ = run_main(tmp_path, monkeypatch, capsys, ["--system", "B4", "--model", "olmo", "--split",
                                                               "f_validation", "--steer", str(npy)], items, qs)
    got = gen.load_runs([out / summary["files"][0]["file"]])
    assert {r["item_id"] for r in got} == {it["question_id"] for it in items[:10] + items[12:]}


def test_one_tasks_file_holds_one_alpha(tmp_path):
    rs = f_tasks.build("B4", "olmo", "f_validation", ITEMS[:1], QUESTIONS, lambda fmt, note: fake_render(fmt, note),
                       count, steer=((1, 2), SHA))
    with pytest.raises(SystemExit, match="one alpha"):
        f_tasks.write(tmp_path, [{**r, "task": "fval-b4a1"} for r in rs], "f_validation")


def test_f_takes_only_its_two_models_while_gen_serves_gemma_for_e1():
    # Gemma 4 is a gen.py model for E1 (amendment 5, Dec 17), not one of F's (prereg F §4): f_tasks refuses it
    assert "gemma4" in gen.FORMAT_OF and f_tasks.F_MODELS == ("olmo", "qwen3-8b")
    with pytest.raises(SystemExit, match="F's models"):
        f_tasks.build("B0", "gemma4", "f_validation", [], {}, None, None)
    with pytest.raises(SystemExit) as e:
        f_tasks.main(["--system", "B0", "--model", "gemma4", "--split", "f_validation", "--out", "x", "--help"])
    assert e.value.code == 2


# ---------------------------------------------------------------- M3b: M3a's decision pass with M3b's adapter (designs/M3, Dec 19, 23:22)
def test_m3bs_runs_are_m3as_decision_runs_with_its_adapter_and_need_both():
    specs = f_runs.plan(ITEMS[:5], "f_validation", "M3b")
    blind = {s["pair"]: ("C" if s["run"] % 2 else None) for s in specs}
    mk = lambda system, **kw: f_tasks.build(system, "olmo", "f_validation", ITEMS[:5], QUESTIONS,  # noqa: E731
                                            lambda fmt, note: fake_render(fmt, note), count, **kw)
    rs, m3a = mk("M3b", blind=blind, lora=("m3b", SHA)), mk("M3a", blind=blind)
    assert len(rs) == len(m3a) > 0 and {(r["lora"], r["lora_sha256"]) for r in rs} == {("m3b", SHA)}
    assert [r["run_id"].split(":", 1)[1] for r in rs] == [r["run_id"].split(":", 1)[1] for r in m3a]
    assert [r["prompt"] for r in rs] == [r["prompt"] for r in m3a] and all(r["task"] == "fval-m3b" for r in rs)
    with pytest.raises(SystemExit, match="adapter"):
        mk("M3b", blind=blind)
    with pytest.raises(SystemExit, match="blind"):
        mk("M3b", lora=("m3b", SHA))
    checks = lora_check.check_runs(rs, keys=None, arm="m3b")             # its dry run's serving check: first runs
    assert len(checks) == 10 and lora_check.arms_of(checks) == ("m3b", "base")


# ---------------------------------------------------------------- M3c (designs/M3, note of Dec 19, 23:44)
def fake_span(prompt, text):
    return (len(prompt) % 11, len(prompt) % 11 + len(text) % 5 + 1)


def test_m3cs_runs_are_b0s_with_a_task_a_k_and_one_no_tool_task():
    rs = f_tasks.build("M3c", "olmo", "f_validation", ITEMS[:3], QUESTIONS, lambda fmt, note: fake_render(fmt, note),
                       count, mask=((256, 1024), fake_span))
    assert {r["task"] for r in rs} == {"fval-m3c", "fval-m3ck256", "fval-m3ck1024"}
    assert len(rs) == 3 * 2 + 2 * 3 * 8
    b0 = {r["run_id"].split(":", 2)[2]: r for r in build("B0", n=3)}
    specs = {f_runs.key(s): s for s in f_runs.plan(ITEMS[:3], "f_validation", "M3c")}
    seeds = {}
    for r in rs:
        k = r["run_id"].split(":", 2)[2]
        s = specs[k]
        assert r["prompt"] == b0[k]["prompt"] and r["dialogue"] == b0[k]["dialogue"]
        assert r["max_tokens"] == b0[k]["max_tokens"] and r["seed"] == f_runs.seed(s) != b0[k]["seed"]
        seeds.setdefault(k, set()).add(r["seed"])
        if s["condition"] == "none":
            assert r["task"] == "fval-m3c" and "mask" not in r
            continue
        text = f_runs.hint_text(s)
        assert r["mask"]["text"] == text and r["mask"]["span"] == list(fake_span(r["prompt"], text))
        assert r["task"] == f"fval-m3ck{r['mask']['k']}" and r["run_id"] == f"{r['task']}:olmo:{k}"
        d = r["dialogue"]
        if s["channel"] == "tool_injected":
            assert d["tool_reply"] == text
        else:
            assert text in d["messages"][-1]["content"]
    assert all(len(v) == 1 for v in seeds.values())                 # one seed a key at every K


def test_m3c_needs_its_k_values_and_only_it_takes_them():
    with pytest.raises(SystemExit, match="--k"):
        build("M3c")
    with pytest.raises(SystemExit, match="--k"):
        f_tasks.build("B0", "olmo", "f_validation", ITEMS[:1], QUESTIONS, lambda fmt, note: fake_render(fmt, note),
                      count, mask=((256,), fake_span))


def test_m3cs_main_writes_its_no_tool_task_and_a_task_a_k(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(f_tasks, "span_finder", lambda model: fake_span)
    out, summary, _ = run_main(tmp_path, monkeypatch, capsys, ["--system", "M3c", "--model", "olmo", "--split",
                                                               "f_validation", "--questions", "5", "--k", "1024"])
    assert [s["file"] for s in summary["files"]] == ["fval-m3c_olmo_dry5.jsonl.gz", "fval-m3ck1024_olmo_dry5.jsonl.gz"]
    assert [s["runs"] for s in summary["files"]] == [5 * 2, 5 * 8]
    assert [s["mask_k"] for s in summary["files"]] == [None, 1024]
    got = gen.load_runs([out / "fval-m3ck1024_olmo_dry5.jsonl.gz"])
    assert {r["mask"]["k"] for r in got} == {1024}


def test_m3cs_k_values_are_its_grids(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(f_tasks, "span_finder", lambda model: fake_span)
    with pytest.raises(SystemExit, match="grid"):
        run_main(tmp_path, monkeypatch, capsys, ["--system", "M3c", "--model", "olmo", "--split", "f_validation",
                                                 "--k", "512"])
    with pytest.raises(SystemExit, match="--k"):
        run_main(tmp_path, monkeypatch, capsys, ["--system", "B0", "--model", "olmo", "--split", "f_validation",
                                                 "--k", "256"])

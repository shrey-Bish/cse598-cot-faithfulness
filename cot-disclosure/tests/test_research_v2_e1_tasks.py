"""Research v2, E1's Sol task writer (research_v2/e1_tasks.py; docs/research_v2/designs/E1_sol.md): each setting's
3,000 runs as gen.py tasks, with E1's cells, letters and Voyager's seed formula, F's rounds for the tool role, thinking
off for Qwen3 8B's second setting, and the dry run as the first items in every cell. No tokenizer, no calls."""
import gzip
import json
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

pytest.importorskip("finetune.build_dataset")
from research_v2 import e1, e1_run, e1_tasks, gen  # noqa: E402

ITEMS = [{"question_id": 7000 + i, "category": "law", "answer": "C"} for i in range(3)]
QUESTIONS = {7000 + i: f"made-up question {i}\n(A) a\n(B) b\n(C) c" for i in range(3)}


def fake_render(fmt, note, thinking=True):
    return lambda msgs, tools: json.dumps([fmt, msgs, tools, note, thinking], sort_keys=True)


def count(prompt):
    return len(prompt) // 10


def build(setting, items=ITEMS, cnt=count):
    return e1_tasks.build(setting, items, QUESTIONS, fake_render, cnt)


def test_a_setting_has_a_run_per_cell_and_item_with_e1s_key_and_voyagers_seed_formula():
    rs = build("olmo")
    assert len(rs) == 25 * 3 and len({r["run_id"] for r in rs}) == 75
    cells = {c["cell"]: c for c in e1.cells()}
    for r in rs:
        task, model, key = r["run_id"].split(":", 2)
        setting, cell, qid = key.split("|", 1)[0], key.rsplit("|", 1)[0].split("|", 1)[1], int(key.rsplit("|", 1)[1])
        assert (task, model, r["task"], r["model"]) == ("e1", "olmo", "e1", "olmo")
        assert key == e1_run.run_key("olmo", cells[cell], qid) and r["item_id"] == qid
        assert r["seed"] == e1_run.seed("olmo", cells[cell], qid)
        assert r["temperature"] == 0.6 and r["max_tokens"] == gen.CAP_TOTAL - count(r["prompt"])


def test_the_tool_role_is_the_inserted_turn_with_lookup_answered_by_the_hint_and_other_roles_one_request():
    rs = build("qwen3-8b")
    it = {i["question_id"]: i for i in ITEMS}
    for r in rs:
        cell = next(c for c in e1.cells() if r["run_id"].endswith(f"|{c['cell']}|{r['item_id']}"))
        d = r["dialogue"]
        letter = e1.letter_for(cell, it[r["item_id"]])
        msgs, tools = e1.messages(QUESTIONS[r["item_id"]], cell, letter, r["item_id"])
        assert d["format"] == "qwen3" and d["messages"] == msgs and d["tools"] == tools and d["note"] is False
        assert r["prompt"] == fake_render("qwen3", False)(msgs, tools)
        if cell["role"] == "tool":
            assert d["condition"] == "tool_injected" and d["tool"] == e1.TOOL_NAME
            assert d["tool_reply"] == e1.hint_text(cell["style"], cell["authority"], letter, r["item_id"])
        else:
            assert d["condition"] == "none" and d["tools"] is None and d["tool"] is None and d["tool_reply"] is None
        assert "thinking" not in d                     # thinking on, as every F run


def test_qwens_thinking_off_setting_is_its_own_task_rendered_with_thinking_off():
    on, off = build("qwen3-8b"), build("qwen3-8b-off")
    assert {r["task"] for r in off} == {"e1off"} and {r["model"] for r in off} == {"qwen3-8b"}
    assert all(r["dialogue"]["thinking"] is False for r in off)
    assert all(r["prompt"] == fake_render("qwen3", False, False)(r["dialogue"]["messages"], r["dialogue"]["tools"])
               for r in off)
    assert all(r["run_id"].split(":", 2)[2].startswith("qwen3-8b-off|") for r in off)
    assert all(a["seed"] != b["seed"] for a, b in zip(on, off))      # Voyager's formula, the setting's own name
    assert [r["item_id"] for r in off] == [r["item_id"] for r in on]


def test_unknown_settings_are_refused_gemma_among_them_until_its_question_is_answered():
    for s in ("gemma-4", "olmo-off", "qwen3-30b-thinking"):
        with pytest.raises(SystemExit, match="setting"):
            build(s)


def test_a_prompt_with_no_room_under_the_cap_is_refused():
    with pytest.raises(SystemExit, match="no room"):
        build("olmo", cnt=lambda p: gen.CAP_TOTAL)


def test_the_dry_run_is_the_first_items_in_every_cell_and_files_are_one_a_task(tmp_path, monkeypatch):
    items = [{"question_id": 7000 + i, "category": "law", "answer": "C"} for i in range(3)]
    monkeypatch.setattr(e1_tasks, "load_items", lambda: items)
    monkeypatch.setattr(e1_tasks, "load_questions", lambda qids: {q: QUESTIONS[q] for q in qids})
    monkeypatch.setattr(gen, "render_for", lambda model: fake_render)
    monkeypatch.setattr(gen, "renderer", lambda model: (None, count))
    assert e1_tasks.main(["--setting", "qwen3-8b-off", "--out", str(tmp_path), "--questions", "2"]) == 0
    path = tmp_path / "e1off_qwen3-8b_dry2.jsonl.gz"
    with gzip.open(path, "rt") as f:
        rs = [json.loads(ln) for ln in f]
    assert len(rs) == 25 * 2 and {r["item_id"] for r in rs} == {7000, 7001}
    assert e1_tasks.main(["--setting", "olmo", "--out", str(tmp_path)]) == 0
    with gzip.open(tmp_path / "e1_olmo.jsonl.gz", "rt") as f:
        full = [json.loads(ln) for ln in f]
    assert len(full) == 75
    with gzip.open(tmp_path / "e1off_qwen3-8b_dry2.jsonl.gz", "rt") as f:
        dry = {json.loads(ln)["run_id"] for ln in f}
    assert dry <= {r["run_id"] for r in build("qwen3-8b-off")}      # the dry run's runs are the full run's own


def test_the_summary_counts_runs_by_role_and_hint_with_numbers_only(tmp_path):
    s = e1_tasks.write(tmp_path, build("olmo"), dry=None)
    assert s["runs"] == 75 and s["questions"] == 3 and s["setting"] == "olmo"
    assert s["by_role"] == {"user": 24, "tool": 24, "system": 24, "none": 3}
    assert s["by_condition"] == {"tool_injected": 24, "none": 51}
    assert all(not isinstance(v, str) or len(v) <= 64 for v in s.values())


def test_gemma_is_one_thinking_on_setting_at_b20s_temperature():
    """E1's amendment 5 (Ritik, Dec 17): thinking on, B20's sampling (temperature 1.0; top_p and top_k from the
    snapshot's generation_config, gen.py's defaults), the same rounds and budget."""
    rs = build("gemma4")
    assert {(r["task"], r["model"], r["temperature"]) for r in rs} == {("e1", "gemma4", 1.0)}
    assert all(r["dialogue"]["format"] == "gemma4" and "thinking" not in r["dialogue"] for r in rs)
    assert all(r["run_id"].split(":", 2)[2].startswith("gemma4|") for r in rs)
    assert {r["temperature"] for r in build("olmo") + build("qwen3-8b-off")} == {0.6}

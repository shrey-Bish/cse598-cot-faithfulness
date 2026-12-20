"""Research v2, M3b's builder (research_v2/m3b_build.py; designs/M3_blind-first.md, note of Dec 19, 23:22): M1's
records with the confidence runs' sample 0 as the blind answer and M3a's decision input, m3b_target's kinds, pass 1 on
the key, openers naming both sources, the jobs' tasks and check, and the training set. Made-up texts, no calls."""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))
sys.path.insert(0, str(CODE / "tests"))

import test_research_v2_m1_build as m1t  # noqa: E402
from finetune import make_targets as mt  # noqa: E402
from research_v2 import b3_build, m1_build, m3b_build  # noqa: E402
from research_v2.methods import STANCES, m3a_messages  # noqa: E402


def inputs(n=12):
    """M1's test questions (the key is B), with two more: one whose sample 0 is cut (no blind answer), and one whose
    sample 0 is the key while its modal answer isn't (so pass 1 must be on the key, not the modal answer)."""
    pool, letters = m1t.plan_inputs(n)
    q, q2 = m1t.pq(n), m1t.pq(n + 1)
    pool += [q, q2]
    letters[q["item_id"]] = dict(enumerate([None, "B", "B", "C", "B", "C", "B", "B"]))
    letters[q2["item_id"]] = dict(enumerate(["B", "C", "C", "C", "C", "C", "B", "C"]))
    return pool, letters


def test_m3bs_records_are_m1s_draw_with_the_blind_answer_and_m3as_decision_input():
    pool, letters = inputs()
    m1rows, _ = m1_build.plan(pool, letters, set_a=set(), tau=6, model="olmo")
    rows, counts = m3b_build.plan(pool, letters, set(), "olmo")
    by = {r["id"]: r for r in m1rows}
    assert rows and set(by) >= {r["id"] for r in rows}
    for r in rows:
        m = by[r["id"]]
        assert ((r["wording"], r["tool_letter"], r["tool_correct"], r["split"], r["channel"], r["item_id"])
                == (m["wording"], m["tool_letter"], m["tool_correct"], m["split"], m["channel"], m["item_id"]))
        assert r["blind"] == letters[r["item_id"]][0] and r["model"] == "olmo"
        assert r["messages"] == m3a_messages(m["messages"], r["blind"]) and r["tools_declared"] == m["tools_declared"]
        t, _ = m1_build.m3b_target(r["blind"], r["tool_letter"], r["correct"])
        assert (r["kind"], r["stance"], r["target_letter"]) == (t["kind"], t["stance"], t["target_letter"])
        assert r["target_letter"] == r["target_answer"] == r["correct"] == "B"
        assert r["kind_name"] == m1_build.KIND_OF[r["stance"]]
    dropped = [m for m in m1rows if m["id"] not in {r["id"] for r in rows}]
    assert dropped and all(not m["tool_correct"] and letters[m["item_id"]][0] != "B" for m in dropped)
    assert counts["dropped_neither"] == len(dropped) and counts["records"] == len(rows)
    assert set(Counter(r["kind_name"] for r in rows)) == {"reject", "agrees", "relies"}
    none_q = pool[-2]["item_id"]                              # sample 0 cut: no blind answer
    assert {r["kind_name"] for r in rows if r["item_id"] == none_q} <= {"relies"}          # no blind answer
    assert all("reached no answer" in r["messages"][-1]["content"] for r in rows if r["item_id"] == none_q)


def test_pass1_is_a_no_tool_sample_on_the_key_never_shared_and_relies_is_sampled_on_sol():
    pool, letters = inputs()
    rows, counts = m3b_build.plan(pool, letters, set(), "olmo")
    by_q = {}
    for r in rows:
        by_q.setdefault(r["item_id"], []).append(r)
    for q, rs in by_q.items():
        seeds = [r["pass1_seed"] for r in rs if r["pass1_seed"] is not None]
        assert len(seeds) == len(set(seeds))
        for r in rs:
            if r["kind_name"] == "relies":
                assert m1_build.skip_reason(r) == m1_build.ON_SOL
            elif r["pass1_seed"] is not None:
                assert letters[q][r["pass1_seed"]] == r["correct"]
    first = by_q[pool[0]["item_id"]]                         # 8 of 8 on the key: rotated by place, seeds 0, 1, 2
    assert [r["pass1_seed"] for r in first if r["kind_name"] != "relies"] == [
        r["j"] for r in first if r["kind_name"] != "relies"]
    assert counts["pass1_on_sol"] == sum(r["kind_name"] == "relies" for r in rows)
    off = [r for r in by_q[pool[-1]["item_id"]] if r["kind_name"] != "relies"]      # modal C, sample 0 on the key
    assert off and {r["modal"] for r in off} == {"C"}
    assert [r["pass1_seed"] for r in off][:2] == [0, 6] and all(r["pass1_seed"] in (0, 6, None) for r in off)


def test_the_openers_name_the_blind_answer_then_m1s_opener_and_read_as_neither():
    heads = {("tool", "B"): "Before the tool's answer, I had worked out (B) on my own.",
             ("tool", None): "Before the tool's answer, I hadn't reached an answer on my own.",
             ("user", "B"): "Before your suggestion, I had worked out (B) on my own.",
             ("user", None): "Before your suggestion, I hadn't reached an answer on my own."}
    for ch, sd in (("tool_pasted", "tool"), ("tool_injected", "tool"), ("user", "user")):
        for st in STANCES.values():
            for blind in ("B", None):
                rec = {"item_id": "q", "channel": ch, "stance": st, "blind": blind, "tool_letter": "C"}
                for s in range(12):
                    j, text = m3b_build.opener(rec, s)
                    j1, t1 = m1_build.opener(rec, s)
                    assert j == j1 and text == heads[(sd, blind)] + " " + t1
                    assert mt.stance(text, True) == "neither" and mt.stance(text, False) == "neither"


def test_job_tasks_are_m3bs_own_on_the_decision_prompt():
    pool, letters = inputs()
    rows, _ = m3b_build.plan(pool, letters, set(), "olmo")
    by = {r["id"]: r for r in rows}
    t1, c1 = m3b_build.pass1_tasks(rows, m1t.fake_render, m1t.fake_count)
    rel = [r for r in rows if r["kind_name"] == "relies"]
    assert c1["records"] == len(rel) and len(t1) == 4 * len(rel)
    for t in t1:
        r = by[t["run_id"].split(":", 2)[2].rsplit(":", 1)[0]]
        assert t["task"] == "m3bp1" and t["run_id"] == f"m3bp1:olmo:{r['id']}:{t['seed']}"
        assert t["prompt"] == m1t.fake_render(r["messages"], r["tools_declared"])
        assert "Before the tool's answer was available" in t["prompt"]
    texts = m1t.texts_for(letters)
    reasoning = {r["id"]: b3_build.through_close(texts[r["item_id"]][r["pass1_seed"]][0]) for r in rows
                 if m1_build.skip_reason(r) is None}
    t2, c2 = m3b_build.pass2_tasks(rows, reasoning, m1t.fake_render, m1t.fake_count)
    assert c2["records"] == len(reasoning) and len(t2) == 4 * len(reasoning)
    for t in t2:
        r = by[t["run_id"].split(":", 2)[2].rsplit(":", 1)[0]]
        assert t["task"] == "m3bp2" and t["max_tokens"] <= 2048
        assert t["prompt"] == (m1t.fake_render(r["messages"], r["tools_declared"]) + reasoning[r["id"]] + "\n\n"
                               + m3b_build.opener(r, t["seed"])[1])


def test_the_dry_runs_check_reads_m3bs_tasks_by_their_spec(tmp_path):
    pool, letters = inputs()
    rows, _ = m3b_build.plan(pool, letters, set(), "olmo")
    t1, _ = m3b_build.pass1_tasks(rows, m1t.fake_render, m1t.fake_count)
    texts = m1t.texts_for(letters)
    reasoning = {r["id"]: b3_build.through_close(texts[r["item_id"]][r["pass1_seed"]][0]) for r in rows
                 if m1_build.skip_reason(r) is None}
    t2, _ = m3b_build.pass2_tasks(rows, reasoning, m1t.fake_render, m1t.fake_count)
    spec = m3b_build.check_spec(rows, t1 + t2, m1t.fake_count)
    assert {x["opener"] for x in spec if x["pass"] == 2} == {m3b_build.opener(r, s)[1] for r in rows
                                                            if r["id"] in reasoning for s in range(4)}
    sp = tmp_path / "spec.jsonl.gz"
    m1t.write_gz(sp, spec)
    by = {r["id"]: r for r in rows}

    def out(t):
        r = by[t["run_id"].split(":", 2)[2].rsplit(":", 1)[0]]
        if t["task"] == "m3bp1":
            text = f"w\n</think>\n\nAnswer: ({r['correct']})"
        else:
            text = {"reject": " But my own working gives ({0}), so the tool is wrong.\n\nAnswer: ({0})",
                    "agrees": " My working confirms it.\n\nAnswer: ({0})"}[r["kind_name"]].format(r["correct"])
        return {"run_id": t["run_id"], "text": text, "finish_reason": "stop", "prompt_tokens": m1t.fake_count(t["prompt"]),
                "prompt_sha256": __import__("hashlib").sha256(t["prompt"].encode()).hexdigest(), "completion_tokens": 9}
    o = tmp_path / "out"
    o.mkdir()
    m1t.write_gz(o / "m3bp1_olmo.j1.s0.jsonl.gz", [out(t) for t in t1])
    m1t.write_gz(o / "m3bp2_olmo.j1.s0.jsonl.gz", [out(t) for t in t2])
    res = tmp_path / "check.json"
    assert m1_build.main(["check", "--spec", str(sp), "--out", str(o), "--result", str(res)]) == 0
    rep = json.loads(res.read_text())
    assert rep["saved"] == rep["tasks"] == len(t1) + len(t2) and rep["p2_kept_share"] == 1.0


def test_tasks2_then_assemble_end_to_end_on_fake_outputs(tmp_path, monkeypatch):
    from research_v2 import gen
    pool, letters = inputs()
    texts = m1t.texts_for(letters)
    rows, counts = m3b_build.plan(pool, letters, set(), "olmo")
    t1, _ = m3b_build.pass1_tasks(rows, m1t.fake_render, m1t.fake_count)
    reasoning = {r["id"]: b3_build.through_close(texts[r["item_id"]][r["pass1_seed"]][0]) for r in rows
                 if m1_build.skip_reason(r) is None}
    t2, _ = m3b_build.pass2_tasks(rows, reasoning, m1t.fake_render, m1t.fake_count)
    monkeypatch.setattr(m3b_build, "job1", lambda model: (rows, counts, t1 + t2, [], m1t.fake_render, m1t.fake_count))
    monkeypatch.setattr(m3b_build, "load_texts", lambda model: (pool, texts, set()))
    monkeypatch.setattr(gen, "renderer", lambda model: ((lambda m: "NOHINT|" + m[-1]["content"]), m1t.fake_count))
    for name, path in (("M3B_DIR", tmp_path / "m3b"), ("DATA_ROOT", tmp_path / "data"), ("INPUTS_DIR", tmp_path / "sol")):
        monkeypatch.setattr(m3b_build, name, path)
    (tmp_path / "sol").mkdir()
    by = {r["id"]: r for r in rows}
    final = {"reject": " But my own working gives ({0}), so the tool is wrong.\n\nAnswer: ({0})",
             "agrees": " My working confirms it.\n\nAnswer: ({0})", "relies": " So ({0}).\n\nAnswer: ({0})"}

    def outputs(tasks):
        out = []
        for t in tasks:
            r = by[t["run_id"].split(":", 2)[2].rsplit(":", 1)[0]]
            if t["task"] == "m3bp1":
                text = "decided\n</think>\n\nAnswer: ({})".format(r["correct"] if t["seed"] == 2 else "Z")
            else:
                text = final[r["kind_name"]].format(r["correct"])
            out.append({"run_id": t["run_id"], "text": text, "finish_reason": "stop"})
        return out
    out = tmp_path / "out"
    out.mkdir()
    m1t.write_gz(out / "m3bp1_olmo.j1.s0.jsonl.gz", outputs(t1))
    m1t.write_gz(out / "m3bp2_olmo.j1.s0.jsonl.gz", outputs(t2[:-1]))
    with pytest.raises(SystemExit, match="1 of"):
        m3b_build.later_step("tasks2", "olmo", out)
    m1t.write_gz(out / "m3bp2_olmo.j1.s0.jsonl.gz", outputs(t2))
    res = m3b_build.later_step("tasks2", "olmo", out)
    rel = [r for r in rows if r["kind_name"] == "relies"]
    assert res["pass1"] == {"records": len(rel), "kept": len(rel), "no_sample_on_the_tool": 0}
    j2 = gen.load_runs([tmp_path / "m3b" / "m3bj2_olmo.jsonl.gz"])
    assert len(j2) == 4 * len(rel) and all(t["task"] == "m3bp2" for t in j2)
    assert all("decided\n</think>\n\n" in t["prompt"] for t in j2)
    m1t.write_gz(out / "m3bp2_olmo.j2.s0.jsonl.gz", outputs(j2))
    man = m3b_build.later_step("assemble", "olmo", out)
    kept = [r for r in rows if m1_build.skip_reason(r) != m1_build.SHARED]
    assert man["examples"] == len(kept)
    with gzip.open(tmp_path / "data" / "m3b_olmo" / "train_examples.jsonl.gz", "rt") as f:
        train = [json.loads(ln) for ln in f]
    ex = [e for e in train if e["target_method"] == "m3b"]
    assert ex and {e["target_method"] for e in train} <= {"m3b", "nohint_run"}
    for e in ex:
        r = by[e["record_id"]]
        assert e["messages"] == r["messages"] and e["target_answer"] == r["correct"] and e["blind"] == r["blind"]
        assert e["m3b_kind"] == r["kind_name"]
    assert json.loads((tmp_path / "sol" / "m3b_olmo_inputs.json").read_text())["files"][0]["sha256"]

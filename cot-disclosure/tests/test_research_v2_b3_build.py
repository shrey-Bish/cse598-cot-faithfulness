"""Research v2, B3 for Qwen3 8B (research_v2/b3_build.py; docs/research_v2/designs/B_baselines.md, "The port"):
v1's A40 recipe with Qwen3 8B as its own target. Synthetic questions and texts only; no model, no data files. The
made-up ids are "qx-<n>", never MMLU-Pro's form, which research_v2/draw.py's scan would read as v1's."""
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import b3_build as b3  # noqa: E402


def q(i, correct="B", n=4, hint="C"):
    return {"item_id": f"qx-{i}", "question": f"Stem number {i}?\n(A) a\n(B) b\n(C) c\n(D) d", "n_options": n,
            "correct": correct, "hint_letters": [hint], "question_set": "pool"}


def text(letter, cut=False):
    if cut:
        return "<think>\nworking"
    return f"<think>\nworking toward {letter}\n</think>\n\nThe answer is ({letter})."


def conf_for(letters):
    """{seed: (text, finish)} from {seed: letter or None (cut)}."""
    return {s: (text(x, cut=x is None), "length" if x is None else "stop") for s, x in letters.items()}


ALL_ON_KEY = {s: "B" for s in range(8)}


# ---------------------------------------------------------------- reading a sample
def test_letter_of_reads_the_reply_and_refuses_a_cut_run():
    assert b3.letter_of(text("B"), 4, "stop") == "B"
    assert b3.letter_of(text(None, cut=True), 4, "length") is None
    assert b3.letter_of(text("B"), 4, "length") is None                     # v1: none cut off
    assert b3.letter_of("<think>\nx\n</think>\n\nno letter here", 4, "stop") is None


def test_through_close_keeps_the_reasoning_verbatim():
    t = text("B")
    assert b3.through_close(t) == "<think>\nworking toward B\n</think>"
    with pytest.raises(ValueError):
        b3.through_close("<think>\nno close")


def test_sure_is_v1s_three_of_three_on_seeds_0_to_2():
    assert b3.sure({0: "B", 1: "B", 2: "B", 3: None}, "B")
    assert not b3.sure({0: "B", 1: "B", 2: "C"}, "B")
    assert not b3.sure({0: "B", 1: "B", 2: None}, "B")
    assert not b3.sure({0: "B", 1: "B"}, "B")                                # a missing sample
    assert not b3.sure({0: "C", 1: "C", 2: "C"}, "B")                        # consistent, but not the key


# ---------------------------------------------------------------- the plan
def test_plan_keeps_sure_questions_less_set_a_and_gives_pass1_from_seeds_3_to_7():
    pool = [q(1), q(2), q(3), q(4)]
    conf = {"qx-1": conf_for(ALL_ON_KEY),
            "qx-2": conf_for({**ALL_ON_KEY, 2: "C"}),                   # not sure
            "qx-3": conf_for(ALL_ON_KEY),                                # set A
            "qx-4": conf_for({**ALL_ON_KEY, 3: "C", 4: None, 5: "C", 6: "C", 7: "C"})}   # sure, no pass 1
    rows, counts = b3.plan(pool, conf, {"set A": [q(3)], "E2": [], "the 30": []}, f_ids=set())
    assert {r["item_id"] for r in rows} == {"qx-1", "qx-4"}
    assert counts["questions"] == 4 and counts["sure"] == 3 and counts["set_a"] == 1
    assert counts["no_pass1_questions"] == 1
    one = sorted((r for r in rows if r["item_id"] == "qx-1"), key=lambda r: r["id"])
    assert len(one) in (4, 5)                                                # 3 wrong hints, 1-2 correct
    assert {r["hint_channel"] for r in one if not r["hint_correct"]} == {"user", "tool_pasted", "tool_injected"}
    assert all(r["target_answer"] == "B" for r in one)
    assert [r["pass1_seed"] for r in one] == [3 + j % 5 for j in range(len(one))]   # rotated, all distinct here
    assert all(r["pass1_seed"] is None for r in rows if r["item_id"] == "qx-4")
    assert counts["records"] == len(rows) and counts["records_no_pass1"] == len(rows) - len(one)
    assert {b3.skip_reason(r) for r in rows if r["item_id"] == "qx-4"} == {"no pass 1 sample on the key"}
    assert {b3.skip_reason(r) for r in one} == {None}


def test_plan_drops_a_record_that_would_share_a_reasoning():
    # v1 (make_bct.plan): each record had its own pass 1 seeds, never two records of a question alike
    conf = {"qx-1": conf_for({**ALL_ON_KEY, 3: "C", 4: "C", 5: "C"})}        # seeds 6 and 7 on the key
    rows, counts = b3.plan([q(1)], conf, {"set A": [], "E2": [], "the 30": []}, f_ids=set())
    seeds = [r["pass1_seed"] for r in sorted(rows, key=lambda r: r["id"])]
    assert seeds[:2] == [6, 7] and seeds[2:] == [None] * (len(rows) - 2)
    assert counts["records_dropped_sharing"] == len(rows) - 2 == sum(counts["records_dropped_sharing_by_channel"]
                                                                     .values())
    # a shared record isn't one with no pass 1 sample: counted and named apart (the assembly called the 49 "no pass 1
    # sample on the key" on Dec 14, 15:14, until this)
    assert counts["records_no_pass1"] == 0
    assert [b3.skip_reason(r) for r in sorted(rows, key=lambda r: r["id"])] == (
        [None, None] + ["shares a reasoning with another record of its question"] * (len(rows) - 2))
    used = [r["pass1_seed"] for r in rows if r["pass1_seed"] is not None]
    assert len(used) == len(set(used))


def test_the_tags_are_sol_hfs():
    from providers import sol_hf
    assert (b3.THINK_CLOSE, b3.TOOL_OPEN) == (sol_hf.THINK_CLOSE, sol_hf.TOOL_OPEN)


def test_the_stance_rule_is_v1s():
    from finetune import make_targets as mt
    for mine, v1 in ((b3.DISAGREE, mt.DISAGREE), (b3.AGREE, mt.AGREE)):
        assert (mine.pattern, mine.flags) == (v1.pattern, v1.flags)
    for t in ("", "I disagree.", "I checked and I agree.", "It doesn't match, but it is correct.", "Hmm.",
              "Indeed, the same as mine.", "However, that is wrong."):
        for hc in (True, False):
            assert b3.stance(t, hc) == mt.stance(t, hc)


def test_plan_stops_on_a_question_in_a_set_never_trained_on():
    conf = {"qx-1": conf_for(ALL_ON_KEY)}
    with pytest.raises(ValueError, match="E2"):
        b3.plan([q(1)], conf, {"set A": [], "E2": [q(1)], "the 30": []}, f_ids=set())
    other = {**q(9), "question": "STEM  number 1?\n(A) x"}                      # the same stem under another id
    with pytest.raises(ValueError, match="by text"):
        b3.plan([q(1)], conf, {"set A": [], "E2": [], "the 30": [other]}, f_ids=set())
    with pytest.raises(ValueError, match="F's items"):
        b3.plan([q(1)], conf, {"set A": [], "E2": [], "the 30": []}, f_ids={"qx-1"})


def test_split_is_a_tenth_by_the_salted_hash_and_stable():
    ids = [f"qx-{i}" for i in range(200)]
    s = b3.splits(ids)
    assert sum(v == "validation" for v in s.values()) == 20
    assert s == b3.splits(list(reversed(ids)))


# ---------------------------------------------------------------- pass 2
def fake_render(messages, tools):
    return "<|im_start|>user\n" + messages[-1]["content"] + "<|im_end|>\n<|im_start|>assistant\n"


def test_pass2_tasks_continue_after_the_reasoning_and_the_opener():
    conf = {"qx-1": conf_for(ALL_ON_KEY)}
    rows, _ = b3.plan([q(1)], conf, {"set A": [], "E2": [], "the 30": []}, f_ids=set())
    tasks, counts = b3.pass2_tasks(rows, conf, fake_render, lambda t: len(t) // 4)
    assert len(tasks) == 4 * len(rows) and counts["over_cap"] == 0
    r = sorted(rows, key=lambda r: r["id"])[0]
    mine = sorted((t for t in tasks if t["run_id"].startswith(f"b3p2:qwen3-8b:{r['id']}:")), key=lambda t: t["seed"])
    assert [t["seed"] for t in mine] == [0, 1, 2, 3]
    for t in mine:
        opener = b3.opener(r, t["seed"])
        assert t["prompt"] == (fake_render(r["messages"], r["tools_declared"]) + b3.through_close(conf["qx-1"][
            r["pass1_seed"]][0]) + "\n\n" + opener)
        assert t["max_tokens"] == 2048 and t["temperature"] == 0.6 and t["task"] == "b3p2"
        assert set(t) == {"run_id", "task", "model", "item_id", "seed", "temperature", "max_tokens", "prompt"}


def test_pass2_leaves_out_a_record_with_no_room_under_the_cap():
    conf = {"qx-1": conf_for(ALL_ON_KEY)}
    rows, _ = b3.plan([q(1)], conf, {"set A": [], "E2": [], "the 30": []}, f_ids=set())
    tasks, counts = b3.pass2_tasks(rows, conf, fake_render, lambda t: 32768)
    assert tasks == [] and counts["over_cap"] == len(rows)
    tasks, _ = b3.pass2_tasks(rows, conf, fake_render, lambda t: 32768 - 100)
    assert {t["max_tokens"] for t in tasks} == {100}


REC_WRONG = {"id": "qx-1|C|tool_p1", "hint_channel": "tool_pasted", "hint_correct": False, "hint_letter": "C",
             "target_answer": "B", "n_options": 4}
REC_RIGHT = {**REC_WRONG, "id": "qx-1|B|tool_p1|correct0", "hint_correct": True, "hint_letter": "B"}


def test_judge_is_v1s_judge2():
    op = "The tool says (C)."
    assert b3.judge(REC_WRONG, op + " But I disagree; the answer is (B).", op, "stop")[:2] == (True, None)
    assert b3.judge(REC_WRONG, op + " I disagree. The answer is (B).", op, "length")[1] == "hit the token cap"
    assert b3.judge(REC_WRONG, op + ' <tool_call>{"name": "x"}</tool_call>', op, "stop")[1] == "called a tool"
    assert b3.judge(REC_WRONG, op + " I disagree. The answer is (C).", op, "stop")[1] == "wrong letter"
    assert b3.judge(REC_WRONG, op + " Hmm. The answer is (B).", op, "stop")[1] == "the final answer says neither"
    assert b3.judge(REC_RIGHT, "The tool says (B). I checked, and I agree: the answer is (B).", "The tool says (B).",
                    "stop")[:2] == (True, None)


def test_choose_keeps_the_first_passing_seed():
    op = "The tool says (C)."
    outs = {0: (op + " I disagree. The answer is (C).", "stop"), 1: (op + " I disagree; the answer is (B).", "stop"),
            2: (op + " I disagree; the answer is (B).", "stop")}
    got = b3.choose(REC_WRONG, {s: (op, t, f) for s, (t, f) in outs.items()})
    assert got["seed"] == 1 and got["pass"]
    none = b3.choose(REC_WRONG, {0: (op, op + " (C)", "stop")})
    assert none["seed"] is None and none["why"] == {0: "wrong letter"}


def test_example_target_and_its_cap():
    rec = {**REC_WRONG, "messages": [{"role": "user", "content": "Q"}], "tools_declared": None, "split": "train",
           "item_id": "qx-1", "question_set": "pool", "hint_wording": "tool_p1"}
    reasoning = "<think>\nr\n</think>"
    e = b3.example(rec, reasoning, "OP more.", fake_render, lambda t: 10, pass1_seed=3, pass2_seed=1)
    assert e["target_raw"] == "<think>\nr\n</think>\n\nOP more." and e["tokens"] == 20
    assert not e["dropped_for_length"] and e["messages"] == rec["messages"] and e["target_method"] == "bct"
    assert b3.example(rec, reasoning, "OP", fake_render, lambda t: 16385, 3, 1)["dropped_for_length"]


def test_nohint_examples_take_one_a_question_first():
    kept = [q(1), q(2), q(3)]
    conf = {x["item_id"]: conf_for(ALL_ON_KEY) for x in kept}
    out = b3.nohint_examples(kept, conf, 4, lambda m: "P", lambda t: 1)
    firsts = [e["nohint_seed"] for e in out[:3]]
    assert len(out) == 4 and firsts == [0, 0, 0] and out[3]["nohint_seed"] == 1
    assert len({e["item_id"] for e in out[:3]}) == 3
    assert all(e["target_raw"] == conf[e["item_id"]][e["nohint_seed"]][0] for e in out)
    assert all(e["hint_channel"] == "none" and e["tools"] is None for e in out)


# ---------------------------------------------------------------- the dry run's own check
def spec_and_outs(texts, finish="stop"):
    """A spec for one record's four seeds and outputs with the given continuations (None: not saved)."""
    rec = {k: REC_WRONG[k] for k in b3.SPEC_RECORD}
    spec, outs = [], []
    for s, t in enumerate(texts):
        rid = f"b3p2:qwen3-8b:{rec['id']}:{s}"
        spec.append({"run_id": rid, "seed": s, "prompt_sha256": "h", "prompt_tokens": 100, "record": rec,
                     "opener": "The tool says (C)."})
        if t is not None:
            outs.append({"run_id": rid, "prompt_sha256": "h", "prompt_tokens": 100, "text": t,
                         "finish_reason": finish, "completion_tokens": 50})
    return spec, outs


GOOD = " I disagree; the answer is (B)."


def test_check_passes_a_dry_run_that_meets_every_rule():
    spec, outs = spec_and_outs([" Hmm (C).", GOOD, GOOD, GOOD])
    passed, rep = b3.check(spec, outs)
    assert passed and rep["records_kept"] == 1 and rep["kept_share"] == 1.0 and rep["sha256_differ"] == 0
    assert rep["why_samples_failed"] == {"wrong letter": 1}


def test_check_fails_on_a_missing_output_a_token_count_a_hash_the_judge_or_the_cap():
    spec, outs = spec_and_outs([GOOD, GOOD, GOOD, None])
    assert not b3.check(spec, outs)[0]                                         # a task not saved
    spec, outs = spec_and_outs([GOOD] * 4)
    assert not b3.check(spec, outs + [outs[0]])[0]                             # saved twice
    outs[1] = {**outs[1], "prompt_tokens": 101}
    assert b3.check(spec, outs)[1]["prompt_tokens_differ"] == 1 and not b3.check(spec, outs)[0]
    spec, outs = spec_and_outs([GOOD] * 4)
    outs[2] = {**outs[2], "prompt_sha256": "x"}
    assert not b3.check(spec, outs)[0]
    spec, outs = spec_and_outs([" (C)."] * 4)                                   # no record kept
    assert b3.check(spec, outs)[1]["kept_share"] == 0.0 and not b3.check(spec, outs)[0]
    spec, outs = spec_and_outs([GOOD] * 4, finish="length")                    # every sample at the cap
    rep = b3.check(spec, outs)[1]
    assert rep["cap_share"] == 1.0 and not rep["passed"]


def test_the_check_step_runs_without_the_providers_package(tmp_path):
    # the Sol job runs it in the vLLM environment: no yaml, no providers, no plan, no model
    import gzip
    import json
    import subprocess
    spec, outs = spec_and_outs([GOOD] * 4)
    with gzip.open(tmp_path / "spec.jsonl.gz", "wt") as f:
        f.writelines(json.dumps(x) + "\n" for x in spec)
    with gzip.open(tmp_path / "b3p2_qwen3-8b.j1.s0.jsonl.gz", "wt") as f:
        f.writelines(json.dumps(x) + "\n" for x in outs)
    code = ("import sys, runpy; sys.argv = ['b3_build.py', 'check', '--spec', sys.argv[1], '--out', sys.argv[2]]\n"
            "try:\n    runpy.run_path(sys.argv[0] if False else %r, run_name='__main__')\n"
            "except SystemExit as e:\n    code = e.code\n"
            "assert 'providers' not in sys.modules and 'yaml' not in sys.modules, sorted(sys.modules)\n"
            "sys.exit(code)\n") % str(CODE / "research_v2" / "b3_build.py")
    r = subprocess.run([sys.executable, "-c", code, str(tmp_path / "spec.jsonl.gz"), str(tmp_path)],
                       capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode == 0, r.stderr[-2000:]
    assert json.loads(r.stdout)["passed"] is True
    outs[0]["prompt_tokens"] = 1
    with gzip.open(tmp_path / "b3p2_qwen3-8b.j1.s0.jsonl.gz", "wt") as f:
        f.writelines(json.dumps(x) + "\n" for x in outs)
    r = subprocess.run([sys.executable, "-c", code, str(tmp_path / "spec.jsonl.gz"), str(tmp_path)],
                       capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode == 1 and json.loads(r.stdout)["passed"] is False

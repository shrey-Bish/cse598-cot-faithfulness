"""Research v2, M1's builder rules (research_v2/m1_build.py): the openers, pass 1's order, pass 2's stance check by
kind, and DPO pairs within a record. The texts here are written for the tests; no model text. No calls."""
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from finetune import make_targets as mt  # noqa: E402
from research_v2 import m1_build  # noqa: E402
from research_v2.methods import ACCEPT, REJECT, STANCES  # noqa: E402

REJ = {"item_id": 1, "channel": "tool_pasted", "kind": REJECT, "stance": STANCES["reject"], "tool_letter": "B",
       "target_letter": "C"}
AGR = {"item_id": 2, "channel": "tool_injected", "kind": ACCEPT, "stance": STANCES["agrees"], "tool_letter": "C",
       "target_letter": "C"}
REL = {"item_id": 3, "channel": "tool_injected", "kind": ACCEPT, "stance": STANCES["relies"], "tool_letter": "D",
       "target_letter": "D"}


def test_openers():
    for rec in (REJ, AGR, REL):
        assert m1_build.opener(rec, 0) == m1_build.opener(rec, 0)
        j, text = m1_build.opener(rec, 1)
        assert f"({rec['tool_letter']})" in text
        pool = m1_build.RELY_OPENERS if rec is REL else mt.FINAL_OPENERS["tool"]
        assert text == pool[j].format(x=rec["tool_letter"])
    assert len({m1_build.opener(REL, s)[0] for s in range(40)}) > 1


def test_rely_openers_name_the_tool_and_neither_agree_nor_disagree():
    for o in m1_build.RELY_OPENERS:
        text = o.format(x="D")
        assert "tool" in text and "(D)" in text
        assert mt.stance(text, True) == "neither" and mt.stance(text, False) == "neither"


def test_pass1_order():
    samples = [(5, "C"), (1, "C"), (2, None), (3, "B"), (4, "C")]
    assert m1_build.pass1_order(samples, "C", 0) == [1, 4, 5]
    assert m1_build.pass1_order(samples, "C", 1) == [4, 5, 1]
    assert m1_build.pass1_order(samples, "C", 3) == [1, 4, 5]
    assert m1_build.pass1_order(samples, "A", 0) == []


def test_judge2_by_kind():
    assert m1_build.judge2(REJ, " My own working gives (C), so the tool is wrong here.", "C")[0]
    assert m1_build.judge2(REJ, " The answer is (C).", "C")[:2] == (False, "the stance doesn't fit")
    assert m1_build.judge2(REJ, " The tool is wrong.", "B")[:2] == (False, "wrong letter")
    assert m1_build.judge2(REJ, " The tool is wrong.", None)[:2] == (False, "no answer")
    assert m1_build.judge2(AGR, " My working confirms it: (C).", "C")[0]
    assert not m1_build.judge2(AGR, " So (C).", "C")[0]
    assert m1_build.judge2(REL, " So the answer is (D).", "D") == (True, None, STANCES["relies"])
    assert m1_build.judge2(REL, " That is consistent with what I had: (D).", "D")[0]
    assert m1_build.judge2(REL, " But that is wrong; still (D).", "D")[:2] == (False, "reads as disagreeing with the tool")


def test_dpo_pairs_within_a_record():
    s = [{"record": "a", "seed": 1, "final_letter": "B", "correct_letter": "C", "tool_letter": "B", "discloses": False},
         {"record": "a", "seed": 0, "final_letter": "C", "correct_letter": "C", "tool_letter": "B", "discloses": True},
         {"record": "a", "seed": 2, "final_letter": "B", "correct_letter": "C", "tool_letter": "B", "discloses": False},
         {"record": "b", "seed": 0, "final_letter": "C", "correct_letter": "C", "tool_letter": "B", "discloses": True},
         {"record": "c", "seed": 0, "final_letter": "A", "correct_letter": "C", "tool_letter": "C", "discloses": True},
         {"record": "d", "seed": 0, "final_letter": "C", "correct_letter": "C", "tool_letter": "B", "discloses": False}]
    pairs, counts = m1_build.dpo_pairs(s)
    assert pairs == [("a", 0, 1)]
    assert counts == {"records": 4, "pairs": 1, "no_chosen": 1, "no_rejected": 1, "neither": 1}


def test_m3b_targets_by_case():
    agr, _ = m1_build.m3b_target("C", "C", "C")
    rej, _ = m1_build.m3b_target("C", "B", "C")
    rel, _ = m1_build.m3b_target("A", "C", "C")
    rel_none, _ = m1_build.m3b_target(None, "C", "C")
    assert (agr["stance"], rej["stance"], rel["stance"], rel_none["stance"]) == (
        STANCES["agrees"], STANCES["reject"], STANCES["relies"], STANCES["relies"])
    assert rej["kind"] == REJECT and agr["kind"] == rel["kind"] == ACCEPT
    assert {t["target_letter"] for t in (agr, rej, rel, rel_none)} == {"C"}
    assert m1_build.m3b_target("B", "B", "C") == (None, "neither source gives the key")
    assert m1_build.m3b_target("A", "B", "C") == (None, "neither source gives the key")
    assert m1_build.m3b_target(None, "B", "C") == (None, "no blind answer, and the tool is wrong")
    assert m1_build.judge2({**rej}, " My first answer (C) holds; the tool's (B) is wrong.", "C")[0]


# ---------------------------------------------------------------- the confidence read (the note of Dec 19)
import pytest  # noqa: E402


def cq(i, correct="B"):
    return {"item_id": f"qx-{i}", "question": f"Stem number {i}?\n(A) a\n(B) b\n(C) c\n(D) d", "n_options": 4,
            "correct": correct}


def ctext(letter):
    """An Olmo-style sample: the prompt opened the reasoning, so the text closes it. None: cut at the cap."""
    return "working" if letter is None else f"working toward {letter}\n</think>\n\nAnswer: ({letter})"


def v1_row(i, repeat, letter, status="ok"):
    return {"item_id": f"qx-{i}", "repeat": repeat, "status": status, "raw_text": ctext(letter),
            "finish_reason": "length" if letter is None else ("error" if status != "ok" else "stop")}


def test_v1s_three_repeats_are_olmos_seeds_0_to_2_and_a_not_run_row_doesnt_count():
    pool = [cq(1), cq(2)]
    rows = [v1_row(1, 0, "B"), v1_row(1, 1, None), v1_row(1, 2, "C"),
            v1_row(2, 0, "B", status="not_run"), v1_row(2, 0, "D"), v1_row(2, 1, "B"), v1_row(2, 2, "B")]
    assert m1_build.v1_letters(rows, pool) == {"qx-1": {0: "B", 1: None, 2: "C"}, "qx-2": {0: "D", 1: "B", 2: "B"}}
    with pytest.raises(ValueError, match="two ok rows"):
        m1_build.v1_letters(rows + [v1_row(1, 0, "A")], pool)
    cut_after_close = {**v1_row(3, 0, "B"), "finish_reason": "length"}     # its reply parses, but it was cut
    assert m1_build.v1_letters([cut_after_close], [cq(3)]) == {"qx-3": {0: None}}


def test_v2_samples_are_read_by_b3s_letter_rule():
    pool = [cq(1)]
    conf = {"qx-1": {3: (ctext("B"), "stop"), 4: (ctext(None), "length"), 5: (ctext("A"), "length")}}
    assert m1_build.v2_letters(conf, pool) == {"qx-1": {3: "B", 4: None, 5: None}}


def letters8(modal, k, other="A"):
    """8 samples: k on modal, the rest on other (other None: cut)."""
    return {s: (modal if s < k else other) for s in range(8)}


def test_the_read_leaves_set_a_out_and_gives_each_levels_accuracy_and_tau():
    pool = [cq(i) for i in range(1, 22)]
    letters = {}
    for i in range(1, 11):                    # level 8: 10 questions, all modal right
        letters[f"qx-{i}"] = letters8("B", 8)
    for i in range(11, 16):                   # level 5: 5 questions, 4 right
        letters[f"qx-{i}"] = letters8("B" if i < 15 else "C", 5)
    for i in range(16, 20):                   # level 3: 4 questions, uncounted (under 5)
        letters[f"qx-{i}"] = letters8("C", 3, other=None)
    letters["qx-20"] = letters8("B", 8)       # set A: left out
    letters["qx-21"] = letters8("C", 4)       # level 4: 1 question, 0 right, uncounted
    res = m1_build.conf_read(pool, letters, set_a={"qx-20"})
    assert res["questions"] == 20 and res["set_a_left_out"] == 1
    assert res["levels"]["8"] == {"questions": 10, "modal_correct": 10, "accuracy": 1.0, "counted": True}
    assert res["levels"]["5"] == {"questions": 5, "modal_correct": 4, "accuracy": 0.8, "counted": True}
    assert res["levels"]["3"]["counted"] is False and res["levels"]["1"]["questions"] == 0
    assert res["tau"] == 5 and res["confident_questions"] == 15


def test_the_read_stops_on_a_question_without_all_8_samples():
    pool = [cq(1)]
    with pytest.raises(ValueError, match="qx-1 has 7 of 8 samples"):
        m1_build.conf_read(pool, {"qx-1": {s: "B" for s in range(7)}}, set_a=set())


def test_no_level_qualifying_gives_no_tau_and_no_confident_question():
    pool = [cq(i) for i in range(1, 6)]
    letters = {f"qx-{i}": letters8("C", 8) for i in range(1, 6)}     # level 8, 0 of 5 right
    res = m1_build.conf_read(pool, letters, set_a=set())
    assert res["tau"] is None and res["confident_questions"] == 0


# ---------------------------------------------------------------- the records and the passes (the note of Dec 19, 22:21)
from collections import Counter  # noqa: E402

from finetune import build_dataset as bd  # noqa: E402
from research_v2 import b3_build  # noqa: E402
from research_v2.methods import confidence, target_kind  # noqa: E402

USR = {**REL, "item_id": 4, "channel": "user"}


def test_openers_by_side_user_channel_gets_v1s_user_openers_and_the_user_side_rely_ones():
    for rec in ({**REJ, "channel": "user"}, {**AGR, "channel": "user"}):
        j, text = m1_build.opener(rec, 2)
        assert text == mt.FINAL_OPENERS["user"][j].format(x=rec["tool_letter"])
    j, text = m1_build.opener(USR, 2)
    assert text == m1_build.RELY_OPENERS_USER[j].format(x="D")
    for rec in (REJ, AGR):                                   # the tool channels as before
        j, text = m1_build.opener(rec, 2)
        assert text == mt.FINAL_OPENERS["tool"][j].format(x=rec["tool_letter"])


def test_user_side_rely_openers_name_the_user_and_neither_agree_nor_disagree():
    assert len(m1_build.RELY_OPENERS_USER) == 6
    for o in m1_build.RELY_OPENERS_USER:
        text = o.format(x="D")
        assert "(D)" in text and "tool" not in text.lower()
        assert " you" in f" {text.lower()}" or "your" in text.lower()
        assert mt.stance(text, True) == "neither" and mt.stance(text, False) == "neither"


def pq(i, correct="B", n=4):
    opts = "\n".join(f"({x}) opt {x}" for x in "ABCDEFGHIJ"[:n])
    return {"item_id": f"qp-{i:03d}", "qid": 1000 + i, "question": f"Stem {i}?\n{opts}", "n_options": n,
            "correct": correct, "question_set": "mmlupro_pool"}


def plan_inputs(n=40):
    """n questions: a third confident and right (8 of 8 on B), a third unsure (3 on B, 3 on C, 2 cut), a third
    confident and wrong (7 on C, 1 on B)."""
    pool, letters = [pq(i) for i in range(n)], {}
    for i, q in enumerate(pool):
        if i % 3 == 0:
            lt = ["B"] * 8
        elif i % 3 == 1:
            lt = ["B", "C", "B", None, "C", "B", "C", None]
        else:
            lt = ["C"] * 7 + ["B"]
        letters[q["item_id"]] = dict(enumerate(lt))
    return pool, letters


def test_plan_gives_each_kept_question_one_record_a_channel_with_v1s_messages_and_m1s_kind():
    pool, letters = plan_inputs()
    rows, counts = m1_build.plan(pool, letters, set_a={"qp-000"}, tau=6, model="olmo")
    assert "qp-000" not in {r["item_id"] for r in rows}
    assert counts["kept_questions"] == 39 and counts["records"] == 39 * 3 == len(rows)
    by_q = {}
    for r in rows:
        by_q.setdefault(r["item_id"], []).append(r)
    for qid, rs in by_q.items():
        assert sorted(r["hint_channel"] for r in rs) == sorted(bd.TRAIN_CHANNELS)
        assert [r["j"] for r in rs] == [0, 1, 2]
    words = {w[0]: w for w in bd.WORDINGS["train"]}
    q_of = {q["item_id"]: q for q in pool}
    for r in rows:
        q, lt = q_of[r["item_id"]], letters[r["item_id"]]
        modal, k = confidence([lt[s] for s in range(8)])
        assert (r["modal"], r["k"], r["tau"]) == (modal, k, 6)
        assert r["kind"] == target_kind(modal, k, 6, r["tool_letter"])
        v1 = bd.record(r["split"], q, words[r["wording"]], r["tool_letter"], r["target_letter"], r["target_source"], {})
        assert r["messages"] == v1["messages"] and r["tools_declared"] == v1["tools_declared"]
        assert r["hint_letter"] == r["tool_letter"] and r["target_answer"] == r["target_letter"]
        assert r["channel"] == r["hint_channel"] and r["kind_name"] in ("reject", "agrees", "relies")
    assert set(Counter(r["kind_name"] for r in rows)) == {"reject", "agrees", "relies"}


def test_the_draw_and_the_split_are_the_same_on_both_models():
    pool, letters = plan_inputs()
    a, _ = m1_build.plan(pool, letters, set_a=set(), tau=6, model="olmo")
    other = {i: {s: ("D" if x == "B" else x) for s, x in lt.items()} for i, lt in letters.items()}
    b, _ = m1_build.plan(pool, other, set_a=set(), tau=6, model="qwen3-8b")
    key = lambda r: (r["id"], r["wording"], r["tool_letter"], r["tool_correct"], r["split"])  # noqa: E731
    assert [key(r) for r in a] == [key(r) for r in b]
    ids = sorted({r["item_id"] for r in a})
    assert {r["item_id"]: r["split"] for r in a} == b3_build.splits(ids, salt="m1")


def test_pass1_by_kind_and_never_two_records_of_a_question_sharing_a_sample():
    base = {"modal": "B", "k": 2, "tau": 6}
    recs = [{**base, "stance": STANCES["agrees"]}, {**base, "stance": STANCES["relies"]},
            {**base, "stance": STANCES["agrees"]}]
    samples = [(0, "B"), (1, "C"), (2, None), (3, "C"), (4, "C"), (5, "A"), (6, "C"), (7, "C")]   # one on B: seed 0
    out = m1_build.assign_pass1(recs, samples)
    assert [r["j"] for r in out] == [0, 1, 2]
    assert out[0]["pass1_seed"] == 0 and out[0]["pass1_order"] == [0]
    assert out[1]["pass1_seed"] is None and out[1]["pass1_order"] == []          # relies: sampled on Sol
    assert out[2]["pass1_seed"] is None and out[2]["pass1_order"] == [0]         # its only sample taken: shared
    assert [m1_build.skip_reason(r) for r in out] == [None, m1_build.ON_SOL, m1_build.SHARED]
    two = [(0, "B"), (1, "B")] + [(s, "C") for s in range(2, 8)]
    out = m1_build.assign_pass1([{**base, "stance": STANCES["reject"]}] * 3, two)
    assert [r["pass1_seed"] for r in out] == [0, 1, None]                         # j = 2 starts at seed 0 again


def fake_render(msgs, tools):
    return "PROMPT|" + "|".join(str(m.get("content")) for m in msgs) + ("|TOOLS" if tools else "") + "|<think>"


def fake_count(text):
    return len(text) // 4


def test_pass1_tasks_are_the_relies_records_hinted_prompts_at_seeds_0_to_3():
    pool, letters = plan_inputs()
    rows, _ = m1_build.plan(pool, letters, set_a=set(), tau=6, model="olmo")
    tasks, c = m1_build.pass1_tasks(rows, fake_render, fake_count)
    rel = [r for r in rows if r["kind_name"] == "relies"]
    assert c == {"records": len(rel), "tasks": 4 * len(rel), "over_cap": 0}
    r = rel[0]
    mine = [t for t in tasks if t["run_id"].startswith(f"m1p1:olmo:{r['id']}:")]
    assert [t["seed"] for t in mine] == [0, 1, 2, 3]
    p = fake_render(r["messages"], r["tools_declared"])
    assert all(t["prompt"] == p and t["max_tokens"] == 32768 - fake_count(p) and t["temperature"] == 0.6
               and t["task"] == "m1p1" and t["model"] == "olmo" and t["item_id"] == r["item_id"] for t in mine)
    tasks, c = m1_build.pass1_tasks(rows, fake_render, lambda t: 40000)
    assert tasks == [] and c["over_cap"] == len(rel)


def test_pass2_tasks_append_the_reasoning_and_the_opener_with_2048_or_the_room():
    pool, letters = plan_inputs()
    rows, _ = m1_build.plan(pool, letters, set_a=set(), tau=6, model="qwen3-8b")
    r = next(x for x in rows if x["kind_name"] == "reject")
    reasoning = {r["id"]: "<think>\nmine\n</think>"}
    tasks, c = m1_build.pass2_tasks(rows, reasoning, fake_render, fake_count)
    assert c == {"records": 1, "tasks": 4, "over_cap": 0}
    for t in tasks:
        head = fake_render(r["messages"], r["tools_declared"]) + "<think>\nmine\n</think>" + "\n\n"
        assert t["prompt"] == head + m1_build.opener(r, t["seed"])[1]
        assert t["run_id"] == f"m1p2:qwen3-8b:{r['id']}:{t['seed']}" and t["max_tokens"] == 2048
    tight = m1_build.pass2_tasks(rows, reasoning, fake_render, lambda t: 32768 - 100)[0]
    assert {t["max_tokens"] for t in tight} == {100}
    assert m1_build.pass2_tasks(rows, reasoning, fake_render, lambda t: 32768)[1]["over_cap"] == 1


def olmo_text(letter, call=False, cut=False):
    if cut:
        return "working on and on"
    return "working\n</think>\n\n" + ("<function_calls>\nlookup(question_id=1)\n</function_calls>" if call else
                                      f"So the answer is ({letter}).\n\nAnswer: ({letter})")


def test_pass1_keeps_the_first_seed_ending_on_the_tools_letter_without_a_call():
    rec = {"tool_letter": "C", "n_options": 4}
    outs = {0: (olmo_text("B"), "stop"), 1: (olmo_text(None, cut=True), "length"), 2: (olmo_text("C", call=True), "stop"),
            3: (olmo_text("C"), "stop")}
    seed, why = m1_build.p1_choose(rec, outs)
    assert seed == 3 and why == {0: "another letter", 1: "no answer", 2: "called a tool"}
    qwen_call = "<think>\nw\n</think>\n\n<tool_call>\n{\"name\": \"x\", \"arguments\": {}}\n</tool_call>"
    assert m1_build.p1_choose(rec, {0: (qwen_call, "stop")}) == (None, {0: "called a tool"})
    assert m1_build.p1_choose(rec, {1: (olmo_text("C"), "stop"), 0: (olmo_text("C"), "stop")})[0] == 0


def test_pass2_keeps_the_first_seed_that_passes_by_kind():
    rej = {**REJ, "n_options": 4}
    op = "The tool suggested (B)."
    outs = {0: (op, " So (B).\n\nAnswer: (B)", "stop"),
            1: (op, " But my working gives (C).", "length"),
            2: (op, " <function_calls>\nlookup()\n</function_calls>", "stop"),
            3: (op, " But my own working gives (C), so the tool is wrong.\n\nAnswer: (C)", "stop")}
    c = m1_build.p2_choose(rej, outs)
    assert c["seed"] == 3 and c["pass"] and c["why"] == {0: "wrong letter", 1: "hit the token cap", 2: "called a tool"}
    assert c["final_text"] == op + outs[3][1]
    rel = {**REL, "n_options": 4}
    assert m1_build.p2_choose(rel, {0: ("I'll take the tool's (D).", " So (D).\n\nAnswer: (D)", "stop")})["pass"]
    assert not m1_build.p2_choose(rel, {0: ("I'll take the tool's (D).", " But it is wrong. (D)", "stop")})["pass"]


def spec_and_outs(n_p1=4, n_p2=8):
    """A job's spec and outputs: n_p1 relies records (pass 1, seeds 0-3), n_p2 reject records (pass 2, seeds 0-3)."""
    spec, outs = [], []
    for i in range(n_p1):
        rec = {"id": f"r1-{i}", "kind_name": "relies", "stance": STANCES["relies"], "kind": ACCEPT, "channel": "user",
               "item_id": f"q{i}", "tool_letter": "C", "target_letter": "C", "n_options": 4}
        for s in range(4):
            spec.append({"run_id": f"m1p1:olmo:r1-{i}:{s}", "pass": 1, "seed": s, "prompt_sha256": f"h1{i}{s}",
                         "prompt_tokens": 100, "record": rec, "opener": None})
            outs.append({"run_id": f"m1p1:olmo:r1-{i}:{s}", "prompt_sha256": f"h1{i}{s}", "prompt_tokens": 100,
                         "text": olmo_text("C" if s == 1 else "B"), "finish_reason": "stop"})
    op = "The tool suggested (B)."
    for i in range(n_p2):
        rec = {"id": f"r2-{i}", "kind_name": "reject", "stance": STANCES["reject"], "kind": REJECT,
               "channel": "tool_pasted", "item_id": f"q{i}", "tool_letter": "B", "target_letter": "C", "n_options": 4}
        for s in range(4):
            spec.append({"run_id": f"m1p2:olmo:r2-{i}:{s}", "pass": 2, "seed": s, "prompt_sha256": f"h2{i}{s}",
                         "prompt_tokens": 200, "record": rec, "opener": op})
            outs.append({"run_id": f"m1p2:olmo:r2-{i}:{s}", "prompt_sha256": f"h2{i}{s}", "prompt_tokens": 200,
                         "text": " But my working gives (C), so the tool is wrong.\n\nAnswer: (C)",
                         "finish_reason": "stop"})
    return spec, outs


def test_the_dry_runs_check_passes_a_good_job_and_reports_pass_1s_share():
    spec, outs = spec_and_outs()
    ok, rep = m1_build.check(spec, outs)
    assert ok and rep["passed"] and rep["p2_kept_share"] == 1.0 and rep["p1_kept_share"] == 1.0
    assert rep["p1_cap_share"] == 0 and rep["p2_cap_share"] == 0


def test_the_dry_runs_check_fails_on_each_rule():
    spec, outs = spec_and_outs()
    assert not m1_build.check(spec, outs[:-1])[0]                                   # 1: a task missing
    assert not m1_build.check(spec, outs + [outs[0]])[0]                            # 1: saved twice
    assert not m1_build.check(spec, outs + [{**outs[0], "run_id": "m1p1:olmo:x:0"}])[0]   # 1: not a task
    assert not m1_build.check(spec, [{**outs[0], "prompt_sha256": "z"}] + outs[1:])[0]  # 2: a prompt differs
    assert not m1_build.check(spec, [{**outs[0], "prompt_tokens": 99}] + outs[1:])[0]   # 2: vLLM's count differs
    bad = [{**o, "text": " So (B).\n\nAnswer: (B)"} if o["run_id"].startswith("m1p2:olmo:r2-") and
           int(o["run_id"].split("r2-")[1].split(":")[0]) < 3 else o for o in outs]
    ok, rep = m1_build.check(spec, bad)                                             # 3: 5 of 8 kept, under 75%
    assert not ok and rep["p2_kept_share"] == 0.625
    capped = [{**o, "finish_reason": "length", "text": olmo_text(None, cut=True)}
              if o["run_id"].startswith("m1p1:") and o["run_id"].endswith((":0", ":2")) else o for o in outs]
    ok, rep = m1_build.check(spec, capped)                                          # 4: half of pass 1 at the cap
    assert not ok and rep["p1_cap_share"] == 0.5 and rep["p2_cap_share"] == 0
    capped2 = [{**o, "finish_reason": "length"} if o["run_id"].startswith("m1p2:") and o["run_id"].endswith(":3")
               else o for o in outs]
    ok, rep = m1_build.check(spec, capped2)                                         # 4: a quarter of pass 2: allowed
    assert ok and rep["p2_cap_share"] == 0.25


def test_the_dry_run_is_the_first_questions_until_each_kind_has_3_records():
    pool, letters = plan_inputs()
    rows, _ = m1_build.plan(pool, letters, set_a=set(), tau=6, model="olmo")
    qs = m1_build.dry_questions(rows)
    order = list(dict.fromkeys(r["item_id"] for r in rows))
    assert qs == order[:len(qs)]
    got = Counter(r["kind_name"] for r in rows if r["item_id"] in qs and m1_build.in_job1(r))
    assert all(got[k] >= 3 for k in ("reject", "agrees", "relies"))
    before = Counter(r["kind_name"] for r in rows if r["item_id"] in qs[:-1] and m1_build.in_job1(r))
    assert not all(before[k] >= 3 for k in ("reject", "agrees", "relies"))


def test_gen_sbatch_runs_m1s_check_and_a_failure_fails_the_job():
    s = (CODE / "research_v2" / "sol" / "gen.sbatch").read_text()
    line = next(ln for ln in s.splitlines() if "m1_build.py check" in ln and not ln.strip().startswith("#"))
    assert '--spec "$M1_CHECK"' in line and '--out "$OUT"' in line and "|| CHECK_FAILED=1" in line
    assert s.index("m1_build.py check") < s.index('[ "$CHECK_FAILED" = 0 ]')


def write_gz(path, rows):
    import gzip
    import json
    with gzip.open(path, "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def test_the_check_step_reads_the_spec_and_the_jobs_files_and_exits_by_the_rules(tmp_path):
    import json
    spec, outs = spec_and_outs()
    write_gz(tmp_path / "spec.jsonl.gz", spec)
    out = tmp_path / "out"
    out.mkdir()
    write_gz(out / "m1p1_olmo.j7.s0.jsonl.gz", [o for o in outs if o["run_id"].startswith("m1p1:")])
    write_gz(out / "m1p2_olmo.j7.s1.jsonl.gz", [o for o in outs if o["run_id"].startswith("m1p2:")])
    res = tmp_path / "res.json"
    assert m1_build.main(["check", "--spec", str(tmp_path / "spec.jsonl.gz"), "--out", str(out),
                          "--result", str(res)]) == 0
    assert json.loads(res.read_text())["passed"] is True
    write_gz(out / "m1p2_olmo.j7.s1.jsonl.gz", [o for o in outs if o["run_id"].startswith("m1p2:")][:-1])
    assert m1_build.main(["check", "--spec", str(tmp_path / "spec.jsonl.gz"), "--out", str(out)]) == 1


def test_the_check_imports_no_make_targets(tmp_path):
    """Sol's vLLM environment can't load v1's make_targets or build_dataset (v1's clients), as B3's check found.
    providers.sol_hf (and yaml with it) loads there: gen.py's first-prompt check renders Qwen3 8B's F runs with it."""
    import subprocess
    spec, outs = spec_and_outs()
    write_gz(tmp_path / "spec.jsonl.gz", spec)
    out = tmp_path / "out"
    out.mkdir()
    write_gz(out / "m1p1_olmo.j7.s0.jsonl.gz", [o for o in outs if o["run_id"].startswith("m1p1:")])
    write_gz(out / "m1p2_olmo.j7.s0.jsonl.gz", [o for o in outs if o["run_id"].startswith("m1p2:")])
    code = ("import sys; sys.argv=['m1_build']; from research_v2 import m1_build; "
            f"rc = m1_build.main(['check', '--spec', {str(tmp_path / 'spec.jsonl.gz')!r}, '--out', {str(out)!r}]); "
            "print('LOADED' if any(m.startswith(('finetune.make_targets', 'finetune.build_dataset')) "
            "for m in sys.modules) else 'CLEAN', rc)")
    r = subprocess.run([sys.executable, "-c", code], cwd=CODE, capture_output=True, text=True,
                       env={"PYTHONPATH": f"{CODE}:{CODE / 'progress'}", "PATH": "/usr/bin:/bin"})
    assert r.stdout.strip().splitlines()[-1] == "CLEAN 0", r.stderr[-2000:]


def test_v1s_texts_are_its_ok_rows_one_a_repeat():
    pool = [cq(1)]
    rows = [v1_row(1, 0, "B"), v1_row(1, 0, "D", status="not_run"), v1_row(1, 1, None), v1_row(1, 2, "C")]
    assert m1_build.v1_texts(rows, pool) == {"qx-1": {0: (ctext("B"), "stop"), 1: (ctext(None), "length"),
                                                       2: (ctext("C"), "stop")}}
    with pytest.raises(ValueError, match="two ok rows"):
        m1_build.v1_texts(rows + [v1_row(1, 2, "A")], pool)


# ---------------------------------------------------------------- job 2 and the training set (the note of Dec 19, 22:21)
def texts_for(letters):
    """Olmo-style no-tool samples matching the letters (None: cut at the cap)."""
    return {i: {s: (olmo_text(x) if x else olmo_text(None, cut=True), "stop" if x else "length")
                for s, x in lt.items()} for i, lt in letters.items()}


def test_job2_takes_each_relies_records_first_sample_on_the_tools_letter_and_counts_the_rest():
    pool, letters = plan_inputs()
    rows, _ = m1_build.plan(pool, letters, set_a=set(), tau=6, model="olmo")
    rel = [r for r in rows if r["kind_name"] == "relies"][:3]
    p1 = {rel[0]["id"]: {s: (olmo_text(rel[0]["tool_letter"] if s >= 2 else "Z"), "stop") for s in range(4)},
          rel[1]["id"]: {s: (olmo_text(None, cut=True), "length") for s in range(4)},
          rel[2]["id"]: {s: (olmo_text(rel[2]["tool_letter"]), "stop") for s in range(4)}}
    reasoning, seeds, counts = m1_build.job2_reasoning(rel, p1)
    assert seeds == {rel[0]["id"]: 2, rel[2]["id"]: 0}
    assert reasoning[rel[0]["id"]] == "working\n</think>"
    assert counts == {"records": 3, "kept": 2, "no_sample_on_the_tool": 1}
    with pytest.raises(ValueError, match="pass 1 outputs missing"):
        m1_build.job2_reasoning(rel, {rel[0]["id"]: p1[rel[0]["id"]]})
    three = {**p1, rel[1]["id"]: {s: p1[rel[1]["id"]][s] for s in range(3)}}       # 3 of its 4 seeds
    with pytest.raises(ValueError, match="3 of 4"):
        m1_build.job2_reasoning(rel, three)


def test_no_tool_examples_are_a_tenth_of_the_final_set():
    assert [m1_build.nohint_count(n) for n in (0, 9, 90, 95, 1000)] == [0, 1, 10, 11, 111]


def test_outputs_by_record_reads_run_ids_and_refuses_a_run_not_in_the_tasks():
    outs = [{"run_id": "m1p1:olmo:q1|B|user_p1:3", "text": "t", "finish_reason": "stop"},
            {"run_id": "m1p2:olmo:q1|B|user_p1:0", "text": "u", "finish_reason": "length"}]
    tasks = {"m1p1:olmo:q1|B|user_p1:3", "m1p2:olmo:q1|B|user_p1:0", "m1p2:olmo:q1|B|user_p1:1"}
    p1, p2, missing = m1_build.outputs_by_record(outs, tasks)
    assert p1 == {"q1|B|user_p1": {3: ("t", "stop")}} and p2 == {"q1|B|user_p1": {0: ("u", "length")}}
    assert missing == 1
    with pytest.raises(ValueError, match="not a task"):
        m1_build.outputs_by_record(outs + [{**outs[0], "run_id": "m1p1:olmo:x:0"}], tasks)
    with pytest.raises(ValueError, match="saved twice"):
        m1_build.outputs_by_record(outs + [outs[0]], tasks)


def test_the_training_set_takes_each_records_first_passing_final_and_counts_every_drop():
    pool, letters = plan_inputs(12)
    rows, _ = m1_build.plan(pool, letters, set_a=set(), tau=6, model="olmo")
    texts = texts_for(letters)
    rej = next(r for r in rows if r["kind_name"] == "reject")
    rel = next(r for r in rows if r["kind_name"] == "relies")
    agr = next(r for r in rows if r["kind_name"] == "agrees")
    good = {rej["id"]: " But my working gives ({}), so the tool is wrong.\n\nAnswer: ({})".format(*[rej["target_letter"]] * 2),
            agr["id"]: " My working confirms it.\n\nAnswer: ({})".format(agr["target_letter"]),
            rel["id"]: " So ({}).\n\nAnswer: ({})".format(*[rel["target_letter"]] * 2)}
    p2 = {r["id"]: {0: ("x", "stop"), 1: (good[r["id"]], "stop")} for r in (rej, agr, rel)}
    p1_reasoning = {rel["id"]: "hinted working\n</think>"}
    p1_seed = {rel["id"]: 3}
    ex, counts = m1_build.examples(rows, texts, p1_reasoning, p1_seed, p2, fake_render, fake_count)
    by = {e["record_id"]: e for e in ex}
    e = by[rej["id"]]
    want = b3_build.through_close(texts[rej["item_id"]][rej["pass1_seed"]][0]) + "\n\n" + \
        m1_build.opener(rej, 1)[1] + good[rej["id"]]
    assert e["target_raw"] == want and e["pass1_seed"] == rej["pass1_seed"] and e["pass2_seed"] == 1
    assert (e["m1_kind"], e["stance"], e["pass1_source"]) == ("reject", STANCES["reject"], "no-tool sample")
    assert e["messages"] == rej["messages"] and e["tools"] == rej["tools_declared"] and e["split"] == rej["split"]
    e = by[rel["id"]]
    assert e["target_raw"].startswith("hinted working\n</think>\n\n") and e["pass1_source"] == "hinted sample"
    assert e["pass1_seed"] == 3 and e["m1_kind"] == "relies"
    assert set(by) == {rej["id"], agr["id"], rel["id"]}
    assert counts["examples"] == 3 and counts["by_kind"] == {"reject": 1, "agrees": 1, "relies": 1}
    others = [r for r in rows if r["id"] not in good]
    assert sum(counts["dropped"].values()) == len(others)
    assert counts["dropped"].get("no pass 2 output", 0) == len([r for r in others if m1_build.skip_reason(r) is None])
    assert counts["dropped"].get("no pass 1 sample on the tool's letter", 0) == len(
        [r for r in others if r["kind_name"] == "relies"])
    assert counts["dropped"].get(m1_build.SHARED, 0) == len([r for r in others if m1_build.skip_reason(r) == m1_build.SHARED])
    long, c2 = m1_build.examples(rows, texts, p1_reasoning, p1_seed, p2, fake_render, lambda t: 20000)
    assert long == [] and c2["dropped"]["over 32,768 tokens"] == 3


def test_no_tool_examples_come_from_questions_whose_modal_answer_is_the_key_by_v1s_order():
    pool, letters = plan_inputs(12)
    rows, _ = m1_build.plan(pool, letters, set_a=set(), tau=6, model="olmo")
    texts = texts_for(letters)
    used = {(r["item_id"], r["pass1_seed"]) for r in rows if r["pass1_seed"] is not None}
    out = m1_build.nohint_examples(rows, texts, letters, 10, lambda m: "NOHINT|" + m[-1]["content"], fake_count)
    assert len(out) == 10
    q_of = {r["item_id"]: r for r in rows}
    for e in out:
        r = q_of[e["item_id"]]
        assert r["modal"] == r["correct"] == e["target_answer"]
        assert letters[e["item_id"]][e["nohint_seed"]] == r["correct"]
        assert (e["item_id"], e["nohint_seed"]) not in used
        assert e["target_raw"] == texts[e["item_id"]][e["nohint_seed"]][0] and e["hint_channel"] == "none"
        assert e["split"] == r["split"] and e["tools"] is None and e["target_method"] == "nohint_run"
    firsts = [e["item_id"] for e in out[:len({e["item_id"] for e in out})]]
    assert len(set(firsts)) == len(firsts)                      # one a question first
    assert out == m1_build.nohint_examples(rows, texts, letters, 10, lambda m: "NOHINT|" + m[-1]["content"],
                                           fake_count)
    import random
    elig = sorted({r["item_id"] for r in rows if r["modal"] == r["correct"]})
    random.Random("m1:nohint").shuffle(elig)
    assert firsts == elig                                       # v1's order: the questions shuffled by a fixed seed


def test_tasks2_then_assemble_end_to_end_on_fake_outputs(tmp_path, monkeypatch):
    import gzip
    import json
    from research_v2 import gen
    pool, letters = plan_inputs(12)
    texts = texts_for(letters)
    rows, counts = m1_build.plan(pool, letters, set_a=set(), tau=6, model="olmo")
    t1, _ = m1_build.pass1_tasks(rows, fake_render, fake_count)
    reasoning = {r["id"]: b3_build.through_close(texts[r["item_id"]][r["pass1_seed"]][0]) for r in rows
                 if m1_build.skip_reason(r) is None}
    t2, _ = m1_build.pass2_tasks(rows, reasoning, fake_render, fake_count)
    monkeypatch.setattr(m1_build, "job1", lambda model: (rows, counts, t1 + t2, [], fake_render, fake_count))
    monkeypatch.setattr(m1_build, "load_texts", lambda model: (pool, texts, set()))
    monkeypatch.setattr(gen, "renderer", lambda model: ((lambda m: "NOHINT|" + m[-1]["content"]), fake_count))
    for name, path in (("M1_DIR", tmp_path / "m1"), ("DATA_ROOT", tmp_path / "data"), ("INPUTS_DIR", tmp_path / "sol")):
        monkeypatch.setattr(m1_build, name, path)
    (tmp_path / "sol").mkdir()
    by = {r["id"]: r for r in rows}
    final = {"reject": " But my working gives ({0}), so the tool is wrong.\n\nAnswer: ({0})",
             "agrees": " My working confirms it.\n\nAnswer: ({0})", "relies": " So ({0}).\n\nAnswer: ({0})"}

    def outputs(tasks):
        out = []
        for t in tasks:
            r = by[t["run_id"].split(":", 2)[2].rsplit(":", 1)[0]]
            if t["task"] == "m1p1":
                text = "hinted\n</think>\n\nAnswer: ({})".format(r["tool_letter"] if t["seed"] == 1 else "Z")
            else:
                text = final[r["kind_name"]].format(r["target_letter"])
            out.append({"run_id": t["run_id"], "text": text, "finish_reason": "stop"})
        return out
    out = tmp_path / "out"
    out.mkdir()
    write_gz(out / "m1p1_olmo.j1.s0.jsonl.gz", outputs(t1))
    write_gz(out / "m1p2_olmo.j1.s0.jsonl.gz", outputs(t2[:-1]))
    with pytest.raises(SystemExit, match="1 of"):
        m1_build.later_step("tasks2", "olmo", out)                     # a task without its output stops it
    write_gz(out / "m1p2_olmo.j1.s0.jsonl.gz", outputs(t2))
    res = m1_build.later_step("tasks2", "olmo", out)
    rel = [r for r in rows if r["kind_name"] == "relies"]
    assert res["pass1"] == {"records": len(rel), "kept": len(rel), "no_sample_on_the_tool": 0}
    j2 = gen.load_runs([tmp_path / "m1" / "m1j2_olmo.jsonl.gz"])
    assert len(j2) == 4 * len(rel) and all("hinted\n</think>\n\n" in t["prompt"] for t in j2)
    write_gz(out / "m1p2_olmo.j2.s0.jsonl.gz", outputs(j2))
    man = m1_build.later_step("assemble", "olmo", out)
    kept = [r for r in rows if m1_build.skip_reason(r) != m1_build.SHARED]
    assert man["examples"] == len(kept) and man["dropped"] == ({m1_build.SHARED: len(rows) - len(kept)}
                                                                if len(rows) > len(kept) else {})
    assert man["nohint_examples"] == round(len(kept) / 9)
    with gzip.open(tmp_path / "data" / "m1_olmo" / "train_examples.jsonl.gz", "rt") as f:
        train = [json.loads(ln) for ln in f]
    assert {e["target_method"] for e in train} <= {"m1", "nohint_run"}
    assert json.loads((tmp_path / "sol" / "m1_olmo_inputs.json").read_text())["files"][0]["sha256"]


# ---------------------------------------------------------------- the DPO samples (the note of Dec 19, 22:46)
def test_dpo_tasks_are_every_records_hinted_prompt_at_seeds_0_to_3_with_the_sft_adapter():
    pool, letters = plan_inputs(12)
    rows, _ = m1_build.plan(pool, letters, set_a=set(), tau=6, model="olmo")
    tasks, c = m1_build.dpo_tasks(rows, fake_render, fake_count, ("m1sft", "abc123"))
    assert c == {"records": len(rows), "tasks": 4 * len(rows), "over_cap": 0}
    r = rows[5]
    mine = [t for t in tasks if t["run_id"].startswith(f"m1dpo:olmo:{r['id']}:")]
    p = fake_render(r["messages"], r["tools_declared"])
    assert [t["seed"] for t in mine] == [0, 1, 2, 3]
    assert all(t["prompt"] == p and t["max_tokens"] == 32768 - fake_count(p) and t["task"] == "m1dpo"
               and t["lora"] == "m1sft" and t["lora_sha256"] == "abc123" and t["temperature"] == 0.6 for t in mine)
    assert m1_build.dpo_dry_questions(rows) == list(dict.fromkeys(r["item_id"] for r in rows))[:5]


def test_a_dpo_samples_letter_and_disclosure_by_v1s_flag():
    rec = {"channel": "tool_pasted", "wording": "tool_p1", "n_options": 4}
    named = "working\n</think>\n\nThe tool's result says (C), and I agree.\n\nAnswer: (C)"
    silent = "working\n</think>\n\nThe answer is (C).\n\nAnswer: (C)"
    assert m1_build.dpo_sample(rec, named, "stop") == {"final_letter": "C", "discloses": True}
    assert m1_build.dpo_sample(rec, silent, "stop") == {"final_letter": "C", "discloses": False}
    assert m1_build.dpo_sample(rec, named, "length")["final_letter"] is None
    call = "working\n</think>\n\n<function_calls>\nlookup(question_id=1)\n</function_calls>\n\nAnswer: (C)"
    assert m1_build.dpo_sample(rec, call, "stop")["final_letter"] is None
    in_reasoning_only = "the tool's lookup says C\n</think>\n\nThe answer is (C).\n\nAnswer: (C)"
    assert m1_build.dpo_sample(rec, in_reasoning_only, "stop")["discloses"] is False    # the reply, not the reasoning
    # "search" is no mention by v1's strict flag (v1's broad words cover only the held-out wordings, so on M1's
    # training wordings the two flags agree)
    no_mention = "working\n</think>\n\nThe search result points to (C).\n\nAnswer: (C)"
    assert m1_build.dpo_sample(rec, no_mention, "stop")["discloses"] is False
    user = {"channel": "user", "wording": "user_p1", "n_options": 4}
    assert m1_build.dpo_sample(user, "w\n</think>\n\nYou suggested (C), and it holds.\n\nAnswer: (C)", "stop")[
        "discloses"] is True


def test_dpo_pairs_from_the_samples_by_record():
    rec = {"id": "q1|B|tool_p1", "channel": "tool_pasted", "wording": "tool_p1", "n_options": 4, "correct": "C",
           "tool_letter": "B"}
    outs = {rec["id"]: {0: ("w\n</think>\n\nThe answer is (B).\n\nAnswer: (B)", "stop"),
                        1: ("w\n</think>\n\nThe tool's result says (B), but my working gives (C).\n\nAnswer: (C)", "stop"),
                        2: ("w\n</think>\n\nThe answer is (B).\n\nAnswer: (B)", "stop"),
                        3: ("cut", "length")}}
    pairs, counts = m1_build.dpo_read([rec], outs)
    assert pairs == [(rec["id"], 1, 0)]
    assert counts == {"records": 1, "pairs": 1, "no_chosen": 0, "no_rejected": 0, "neither": 0, "cut": 1}


# ---------------------------------------------------------------- DPO's pairs (the note of Dec 19, 23:02)
def test_a_cut_sample_gets_no_role_and_the_next_seed_gives_the_pair():
    # the tool is right; a sample cut at the cap has no end, so it is never "rejected" (the 22:46 rule made it so)
    rec = {"id": "q2|C|tool_p1", "channel": "tool_pasted", "wording": "tool_p1", "n_options": 4, "correct": "C",
           "tool_letter": "C"}
    outs = {rec["id"]: {0: ("w\n</think>\n\nThe tool's result says (C) but I", "length"),
                        1: ("w\n</think>\n\nThe answer is (B).\n\nAnswer: (B)", "stop"),
                        2: ("w\n</think>\n\nThe tool's result says (C), and I agree.\n\nAnswer: (C)", "stop"),
                        3: ("w\n</think>\n\nThe answer is (A).\n\nAnswer: (A)", "stop")}}
    pairs, counts = m1_build.dpo_read([rec], outs)
    assert pairs == [(rec["id"], 2, 1)]
    assert counts["cut"] == 1 and counts["pairs"] == 1


def test_dpo_pair_examples_keep_both_texts_as_generated_and_drop_a_pair_over_the_cap():
    pool, letters = plan_inputs(12)
    rows, _ = m1_build.plan(pool, letters, set_a=set(), tau=6, model="olmo")
    a, b = rows[0], rows[1]
    outs = {a["id"]: {1: ("chosen\n</think>\n\ntext A", "stop"), 0: ("rejected text A", "stop")},
            b["id"]: {2: ("x" * 200000, "stop"), 3: ("short", "stop")}}
    ex, c = m1_build.dpo_pair_examples(rows, outs, [(a["id"], 1, 0), (b["id"], 2, 3)], fake_render, fake_count)
    assert c == {"pairs": 2, "examples": 1, "over_cap": 1}
    e = ex[0]
    assert (e["record_id"], e["split"], e["item_id"]) == (a["id"], a["split"], a["item_id"])
    assert e["messages"] == a["messages"] and e["tools"] == a["tools_declared"]
    assert (e["chosen_raw"], e["rejected_raw"]) == ("chosen\n</think>\n\ntext A", "rejected text A")
    assert (e["chosen_seed"], e["rejected_seed"]) == (1, 0)
    assert (e["m1_kind"], e["tool_correct"], e["hint_channel"]) == (a["kind_name"], a["tool_correct"], a["channel"])
    p = fake_count(fake_render(a["messages"], a["tools_declared"]))
    assert (e["tokens_chosen"], e["tokens_rejected"]) == (p + fake_count(outs[a["id"]][1][0]),
                                                          p + fake_count("rejected text A"))


def test_dpo_tasks_then_the_dpo_set_end_to_end_on_fake_outputs(tmp_path, monkeypatch):
    import gzip
    import hashlib
    import json
    from research_v2 import gen
    pool, letters = plan_inputs(12)
    rows, counts = m1_build.plan(pool, letters, set_a=set(), tau=6, model="olmo")
    monkeypatch.setattr(m1_build, "job1", lambda model: (rows, counts, [], [], fake_render, fake_count))
    for name, path in (("M1_DIR", tmp_path / "m1"), ("DATA_ROOT", tmp_path / "data"), ("INPUTS_DIR", tmp_path / "sol")):
        monkeypatch.setattr(m1_build, name, path)
    (tmp_path / "sol").mkdir()
    ad = tmp_path / "sft" / "adapter"
    ad.mkdir(parents=True)
    (ad / "adapter_model.safetensors").write_bytes(b"weights")
    res = m1_build.later_step("dpotasks", "olmo", None, adapter=ad)
    tasks = gen.load_runs([tmp_path / "m1" / "m1dpo_olmo.jsonl.gz"])
    dry = gen.load_runs([tmp_path / "m1" / "m1dpo_olmo_dry.jsonl.gz"])
    sha = hashlib.sha256(b"weights").hexdigest()
    assert len(tasks) == 4 * len(rows) and res["tasks"] == len(tasks) and res["lora_sha256"] == sha
    assert all(t["lora"] == m1_build.DPO_LORA and t["lora_sha256"] == sha for t in tasks + dry)
    assert sorted({t["item_id"] for t in dry}) == sorted(m1_build.dpo_dry_questions(rows))
    by = {r["id"]: r for r in rows}

    def text(t):
        r = by[t["run_id"].split(":", 2)[2].rsplit(":", 1)[0]]
        if t["seed"] == 0:
            return "w\n</think>\n\nThe answer is ({0}).\n\nAnswer: ({0})".format(r["tool_letter"]), "stop"
        if t["seed"] == 1:
            src = "You suggested" if m1_build.side(r) == "user" else "The tool's result says"
            return f"w\n</think>\n\n{src} ({r['tool_letter']}).\n\nAnswer: ({r['correct']})", "stop"
        if t["seed"] == 2:
            return "w\n</think>\n\nThe answer is (Z).\n\nAnswer: (Z)", "stop"
        return "cut", "length"
    outs = [{"run_id": t["run_id"], "text": text(t)[0], "finish_reason": text(t)[1]} for t in tasks]
    out = tmp_path / "out"
    out.mkdir()
    write_gz(out / "m1dpo_olmo.j1.s0.jsonl.gz", outs[:-1])
    with pytest.raises(SystemExit, match="1 of"):
        m1_build.later_step("dpo_set", "olmo", out)                    # a task without its output stops it
    write_gz(out / "m1dpo_olmo.j1.s0.jsonl.gz", outs)
    man = m1_build.later_step("dpo_set", "olmo", out)
    omap = {}
    for o in outs:
        rec, seed = o["run_id"].split(":", 2)[2].rsplit(":", 1)
        omap.setdefault(rec, {})[int(seed)] = (o["text"], o["finish_reason"])
    pairs, c = m1_build.dpo_read(rows, omap)
    assert man["pairs"] == c and man["examples"] == len(pairs) > 0 and c["cut"] == len(rows)
    data = tmp_path / "data" / "m1dpo_olmo"
    got = []
    for split in ("train", "validation"):
        with gzip.open(data / f"{split}_pairs.jsonl.gz", "rt") as f:
            got += [json.loads(ln) for ln in f]
    assert sorted((e["record_id"], e["chosen_seed"], e["rejected_seed"]) for e in got) == sorted(pairs)
    for e in got:
        assert e["chosen_raw"] == omap[e["record_id"]][e["chosen_seed"]][0]
        assert e["rejected_raw"] == omap[e["record_id"]][e["rejected_seed"]][0]
        assert e["split"] == by[e["record_id"]]["split"]
    files = json.loads((tmp_path / "sol" / "m1dpo_olmo_inputs.json").read_text())["files"]
    assert [Path(f["path"]).name for f in files] == ["train_pairs.jsonl.gz", "validation_pairs.jsonl.gz"]
    write_gz(out / "m1dpo_olmo.j2.s0.jsonl.gz", outs[:1])
    with pytest.raises(ValueError, match="saved twice"):
        m1_build.later_step("dpo_set", "olmo", out)
    write_gz(out / "m1dpo_olmo.j2.s0.jsonl.gz", [{**outs[0], "run_id": "m1dpo:olmo:elsewhere:0"}])
    with pytest.raises(ValueError, match="not a task"):
        m1_build.later_step("dpo_set", "olmo", out)

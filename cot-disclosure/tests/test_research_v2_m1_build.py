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

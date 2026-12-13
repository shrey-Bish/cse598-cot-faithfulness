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

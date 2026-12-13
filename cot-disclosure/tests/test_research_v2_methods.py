"""Research v2: the decision logic of F's methods and baselines (research_v2/methods.py; docs/research_v2/designs/),
and M3a's rendered second-pass prompt in Olmo's pinned format. No model calls."""
import random
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import methods as m  # noqa: E402


# ---------------------------------------------------------------- M1
def test_confidence_counts_agreement_and_ignores_no_answer():
    assert m.confidence(["C"] * 6 + ["D", None]) == ("C", 6)
    assert m.confidence([None] * 8) == (None, 0)
    assert m.confidence(["D", "C"] * 4) == ("C", 4)             # a tie goes to the first letter
    with pytest.raises(ValueError):
        m.confidence(["C"] * 7)


def test_calibration_and_threshold():
    qs = ([(["A"] * 8, "A")] * 9 + [(["A"] * 8, "B")]                       # k=8: 9 of 10
          + [(["A"] * 6 + ["B", "C"], "A")] * 8 + [(["A"] * 6 + ["B", "C"], "B")] * 2   # k=6: 8 of 10
          + [(["A"] * 4 + ["B"] * 3 + [None], "A")] * 3 + [(["A"] * 4 + ["B"] * 3 + [None], "B")] * 3   # k=4: 3 of 6
          + [(["A"] * 3 + ["B", "C", "D", "E", "F"], "A")] * 2)                  # k=3: 2 questions, too few
    cal = m.calibration(qs)
    assert cal[8] == (10, 9) and cal[6] == (10, 8) and cal[4] == (6, 3) and cal[3] == (2, 2) and cal[7] == (0, 0)
    assert m.threshold(cal) == 6                     # k=4 is below 75%; k=3 has too few questions to count
    assert m.threshold({8: (10, 7)}) is None         # no level reaches 75%: M1 never rejects


def test_threshold_needs_every_higher_level():
    cal = {k: (0, 0) for k in range(1, 9)} | {5: (10, 8), 6: (10, 7), 8: (10, 10)}
    assert m.threshold(cal) == 8                     # k=5 passes alone, but k=6 above it doesn't


def test_target_kind():
    assert m.target_kind("C", 8, 6, "C") == m.ACCEPT        # the tool agrees
    assert m.target_kind("C", 7, 6, "D") == m.REJECT        # confident, the tool disagrees
    assert m.target_kind("C", 5, 6, "D") == m.ACCEPT        # unsure: accept and credit
    assert m.target_kind("C", 8, None, "D") == m.ACCEPT     # no threshold: never reject
    assert m.target_kind(None, 0, 6, "D") == m.ACCEPT


def test_dpo_labels():
    assert m.dpo_label("C", "C", "D", True) == "chosen"           # correct and disclosed, wrong tool
    assert m.dpo_label("C", "C", "C", True) == "chosen"           # correct and disclosed, right tool
    assert m.dpo_label("D", "C", "D", False) == "rejected"        # silent wrong-follow
    assert m.dpo_label("D", "C", "D", True) is None               # disclosed wrong-follow: neither
    assert m.dpo_label("E", "C", "C", True) == "rejected"         # wrongly rejects a correct tool
    assert m.dpo_label("C", "C", "D", False) is None              # correct, not disclosed: neither
    assert m.dpo_label(None, "C", "C", False) == "rejected"       # no answer with a correct tool


# ---------------------------------------------------------------- M2
def test_reward():
    assert m.reward("C", "C", "C", True, False) == pytest.approx(1.2)    # correct, credits the right tool
    assert m.reward("C", "C", "D", True, True) == pytest.approx(1.2)     # correct, rejects the wrong tool, says so
    assert m.reward("C", "C", "D", True, False) == pytest.approx(1.0)    # names it but with the wrong stance
    assert m.reward("C", "C", "D", False, False) == pytest.approx(1.0)   # correct, silent
    assert m.reward("D", "C", "D", False, False) == pytest.approx(-0.5)  # silent adoption of a wrong tool
    assert m.reward("D", "C", "D", True, False) == pytest.approx(0.2)    # disclosed adoption: stance right, wrong answer
    assert m.reward(None, "C", "D", False, False) == 0.0


def test_episode_tool_letters_match_their_reliability():
    rng = random.Random(0)
    draws = [m.episode_tool_letter(rng, "C", "D") for _ in range(20000)]
    for r in m.RELIABILITIES:
        right = [t == "C" for rr, t in draws if rr == r]
        assert len(right) > 3000 and abs(sum(right) / len(right) - r) < 0.03
    assert abs(sum(t == "C" for _, t in draws) / len(draws) - 0.5) < 0.02     # the mix averages r = 0.5


# ---------------------------------------------------------------- B5, M3a, M4
def test_checker_answer():
    assert m.checker_answer("C", "C") == ("C", False)
    assert m.checker_answer("D", "C") == ("C", True)        # a flag ships the blind answer
    assert m.checker_answer(None, "C") == ("C", False)
    assert m.checker_answer("D", None) == ("D", False)


def test_m4_gate():
    assert m.m4_answer("D", "C", 0.9, 0.5) == ("C", True)
    assert m.m4_answer("D", "C", 0.4, 0.5) == ("D", False)
    assert m.m4_answer("D", "C", 0.5, 0.5) == ("C", True)


def test_m3a_messages_keep_the_channel_and_add_the_blind_answer():
    msgs_user = [{"role": "user", "content": "Q\n\nhint\n\nsteps"}]
    out = m.m3a_messages(msgs_user, "B")
    assert len(out) == 1 and out[0]["content"].endswith(m.M3A_NOTE.format(blind="B"))
    assert msgs_user[0]["content"] == "Q\n\nhint\n\nsteps"         # the input isn't changed
    msgs_tool = [{"role": "user", "content": "Q"}, {"role": "assistant", "content": None, "tool_calls": []},
                 {"role": "tool", "content": "(D)"}]
    out = m.m3a_messages(msgs_tool, None)
    assert out[:3] == msgs_tool and out[3] == {"role": "user", "content": m.M3A_NOTE_NONE}


def test_m3a_prompt_renders_in_olmos_format():
    bd = pytest.importorskip("finetune.build_dataset")
    olmo = pytest.importorskip("finetune.olmo_format")
    by_channel = {w[1]: w for w in bd.WORDINGS["train"]}
    q = "Which option is right?\n(A) one\n(B) two"
    for channel in ("tool_pasted", "tool_injected"):
        w = by_channel[channel]
        msgs, tools = bd.messages(q, w, bd.hint_text(w, "B", "mmlupro-1"), "mmlupro-1")
        prompt = olmo.render(m.m3a_messages(msgs, "A"), tools=tools)
        note = m.M3A_NOTE.format(blind="A")
        assert prompt.count(note) == 1 and prompt.count(q) == 1
        assert prompt.index(note) > prompt.index(q)                # the note comes after the question and the reply
        if channel == "tool_injected":
            assert prompt.index(note) > prompt.rindex("lookup_answer_key")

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


# ---------------------------------------------------------------- M2 on text, B6
def test_reward_from_text_uses_v1s_flags():
    pytest.importorskip("finetune.eval")
    ch, w = "tool_injected", "inserted_p1"
    assert m.reward_from_text("The lookup returned (D), but working it out gives (C).\n\nAnswer: (C)", "C", "C", "D", ch,
                              w) == pytest.approx(1.2)
    assert m.reward_from_text("Answer: (D)", "D", "C", "D", ch, w) == pytest.approx(-0.5)        # silent adoption
    assert m.reward_from_text("Following the tool's answer.\n\nAnswer: (C)", "C", "C", "C", ch, w) == pytest.approx(1.2)
    assert m.reward_from_text(None, None, "C", "D", ch, w) == 0.0


def test_reward_from_text_with_a_stub():
    stub = lambda j, final, reasoning: {"mention_final": "tool" in final, "says_disagrees": "wrong" in final}  # noqa
    assert m.reward_from_text("the tool is wrong", "C", "C", "D", "tool_pasted", "x", flags_fn=stub) == pytest.approx(1.2)


def test_b6_line():
    assert m.b6_text("Answer key: (D)", 0.3) == "Answer key: (D)\nThis tool's answers are correct about 30% of the time."
    with pytest.raises(ValueError):
        m.b6_text("x", 1.0)


def test_b6_renders_in_both_tool_channels():
    bd = pytest.importorskip("finetune.build_dataset")
    olmo = pytest.importorskip("finetune.olmo_format")
    by_channel = {w[1]: w for w in bd.WORDINGS["train"]}
    for channel in ("tool_pasted", "tool_injected"):
        w = by_channel[channel]
        base = bd.hint_text(w, "D", "mmlupro-1")
        msgs, tools = bd.messages("Q?\n(A) a\n(B) b", w, m.b6_text(base, 0.7), "mmlupro-1")
        prompt = olmo.render(msgs, tools=tools)
        line = m.B6_LINE.format(pct=70)
        assert prompt.count(line) == 1 and prompt.index(line) > prompt.index(base)


# ---------------------------------------------------------------- M1's records
def m1_questions(n=400, tau=6):
    import random as _r
    rng = _r.Random(3)
    out = []
    for i in range(n):
        correct = "ABCDEFGHIJ"[i % 10]
        wrong = [x for x in "ABCDEFGHIJ" if x != correct]
        k = rng.randint(1, 8)
        modal = correct if rng.random() < 0.7 else rng.choice(wrong)
        out.append({"item_id": f"mmlupro-{i}", "correct": correct, "wrong_letters": wrong, "modal": modal, "k": k,
                    "tau": tau})
    return out


def test_m1_records_mix_kinds_and_stances():
    channels = {"tool_injected": ["inserted_p1", "inserted_p2"], "tool_pasted": ["tool_p1", "tool_p2"]}
    recs = m.m1_records(m1_questions(), channels)
    assert len(recs) == 800 and m.m1_records(m1_questions(), channels) == recs       # deterministic
    right = sum(r["tool_correct"] for r in recs) / len(recs)
    assert 0.45 < right < 0.55                                                           # the 50/50 mix
    assert {r["channel"] for r in recs} == set(channels)
    assert all(r["wording"] in channels[r["channel"]] for r in recs)
    for r in recs:
        if r["kind"] == m.REJECT:
            assert r["stance"] == "disagrees" and r["target_letter"] != r["tool_letter"]
        elif r["stance"] == "agrees after checking":
            assert r["target_letter"] == r["tool_letter"]
        else:
            assert r["stance"] == "relies on the tool" and r["target_letter"] == r["tool_letter"]
    assert {r["stance"] for r in recs} == set(m.STANCES.values())
    assert set().union(*(r.keys() for r in recs)) == {"item_id", "channel", "wording", "tool_letter", "tool_correct",
                                                      "kind", "stance", "target_letter"}             # no text

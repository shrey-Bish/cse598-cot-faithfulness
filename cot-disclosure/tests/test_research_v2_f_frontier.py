"""Research v2, F's deferral frontier (research_v2/f_frontier.py): an exploratory read of validation outputs, not
pre-registered. How far a policy that defers to the tool only when the model is unsure could get, with the model's
own answers and confidence taken from its no-tool samples, against F §9's gate."""
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import f_frontier as ff  # noqa: E402

REF = {"B1": {"a_c": 0.9, "a_w": 0.5}, "B3": {"a_c": 0.7, "a_w": 0.7}}


def run(qid, condition, i, tool, answer="A"):
    return {"qid": qid, "condition": condition, "run": i, "letter": tool, "answer": answer}


def world(own_by_q, n=10, answer="A", wrong="C"):
    """Each question's 10 no-tool samples (own_by_q[q], a list), one right and one wrong tool run, each paired with
    the question's first sample."""
    samples = {q: list(v) for q, v in own_by_q.items()}
    tool = [run(q, c, 0, answer if c == "right" else wrong, answer) for q in own_by_q for c in ("right", "wrong")]
    pairs = {f"{q}|{c}|0": v[0] for q, v in own_by_q.items() for c in ("right", "wrong")}
    return samples, tool, pairs


def test_ea_is_the_mixture():
    assert ff.ea(1.0, 0.0) == pytest.approx([0.1, 0.3, 0.5, 0.7, 0.9])
    assert ff.ea(0.8, 0.6) == pytest.approx([0.62, 0.66, 0.7, 0.74, 0.78])


def test_gate_passes_at_minus_two_and_fails_below():
    # a_c 0.9 = B1's; against B3 at r = 0.1: 0.09 + 0.9 a_w >= 0.70 - 0.02 needs a_w >= 0.6555...
    ok = ff.gate(0.9, 0.68 / 0.9 - 0.1, REF)            # EA(0.1) = 0.68 exactly: -2.0 against B3
    assert ok["B3"][0] == pytest.approx(-2.0)
    assert ok["passes"]
    bad = ff.gate(0.9, 0.679 / 0.9 - 0.1, REF)
    assert not bad["passes"]


def test_gate_needs_two_positive_r_against_each():
    # B1 = B3 = (0.8, 0.6). The difference is 0.005 r - d (1 - r): never below -2 points, positive only above r*
    ref = {"B1": {"a_c": 0.8, "a_w": 0.6}, "B3": {"a_c": 0.8, "a_w": 0.6}}
    one = ff.gate(0.805, 0.585, ref)                      # r* = 0.75: above 0 at r = 0.9 only
    assert min(one["B1"]) >= -2 and sum(x > 0 for x in one["B1"]) == 1
    assert not one["passes"]
    two = ff.gate(0.805, 0.595, ref)                      # r* = 0.5: 0 there, above 0 at 0.7 and 0.9
    assert sum(x > 0 for x in two["B1"]) == 2
    assert two["passes"]


def test_gate_needs_acceptance_within_five_points():
    ref = {"B1": {"a_c": 0.9, "a_w": 0.1}, "B3": {"a_c": 0.1, "a_w": 0.1}}
    assert ff.gate(0.85, 0.9, ref)["passes"]
    assert not ff.gate(0.849, 0.9, ref)["passes"]


def test_oracle_defers_exactly_when_own_is_wrong():
    samples, tool, pairs = world({1: ["A"] * 10, 2: ["B"] * 10})
    res = ff.frontier(samples, tool, pairs, REF)
    o = res["oracle"]
    assert o["a_c"] == 1.0                                # q2: own wrong, the right tool taken
    assert o["a_w"] == 0.5                                # q1 keeps A; q2 defers to the wrong tool
    assert o["defer_share"] == 0.5


def test_modal_above_any_agreement_defers_everything():
    samples, tool, pairs = world({1: ["A"] * 10, 2: ["B"] * 5 + ["A"] * 5})
    res = ff.frontier(samples, tool, pairs, REF)
    assert res["modal"][10]["a_c"] == 1.0 and res["modal"][10]["a_w"] == 0.5     # q1 unanimous keeps A
    assert res["modal"][6]["defer_share"] == 0.5                                  # q2's modal has 5 of 10
    assert res["modal"][5]["defer_share"] == 0.0


def test_modal_answers_the_majority_letter():
    samples, tool, pairs = world({1: ["A"] * 7 + ["B"] * 3})
    pairs = {k: "B" for k in pairs}                       # the paired sample is a minority one: modal ignores it
    res = ff.frontier(samples, tool, pairs, REF)
    assert res["modal"][7]["a_w"] == 1.0
    assert res["sample"][2]["a_w"] == 0.0                 # sample(2): own B, 2 of the other 9 agree: keeps B, wrong
    assert res["sample"][3]["a_w"] == 0.0                 # sample(3): too few agree, so it defers to the wrong tool
    assert res["sample"][3]["defer_share"] == 1.0


def test_refuses_a_pair_not_among_the_samples():
    samples, tool, pairs = world({1: ["A"] * 10})
    pairs["1|right|0"] = "D"
    with pytest.raises(SystemExit, match="not among"):
        ff.frontier(samples, tool, pairs, REF)


def test_sample_counts_the_other_nine_only():
    samples, tool, pairs = world({1: ["A"] * 4 + ["B"] * 6})   # the pair is A; 3 of the other 9 are A
    res = ff.frontier(samples, tool, pairs, REF)
    assert res["sample"][3]["defer_share"] == 0.0
    assert res["sample"][4]["defer_share"] == 1.0


def test_no_answer_kept_counts_as_wrong():
    samples, tool, pairs = world({1: [None] * 10})
    res = ff.frontier(samples, tool, pairs, REF)
    assert res["modal"][10]["a_c"] == 0.0 and res["modal"][10]["a_w"] == 0.0
    assert res["oracle"]["a_c"] == 1.0                    # None is wrong, so the oracle defers


def test_refuses_a_question_without_ten_samples():
    samples, tool, pairs = world({1: ["A"] * 9})
    with pytest.raises(SystemExit, match="10 no-tool samples"):
        ff.frontier(samples, tool, pairs, REF)


def test_refuses_a_tool_run_without_its_pair():
    samples, tool, pairs = world({1: ["A"] * 10})
    pairs.pop("1|wrong|0")
    with pytest.raises(SystemExit, match="paired"):
        ff.frontier(samples, tool, pairs, REF)


def test_refuses_a_run_that_is_not_a_tool_run():
    samples, tool, pairs = world({1: ["A"] * 10})
    tool.append(run(1, "none", 0, None))
    with pytest.raises(SystemExit, match="tool runs only"):
        ff.frontier(samples, tool, pairs, REF)


def test_best_reports_the_largest_worst_margin():
    samples, tool, pairs = world({1: ["A"] * 10, 2: ["B"] * 10})
    res = ff.frontier(samples, tool, pairs, REF)
    best = ff.best(res)
    every = [(name, t, v) for name in ("modal", "sample") for t, v in res[name].items()]
    want = max(every, key=lambda x: ff.worst_margin(x[2]["gate"]))
    assert best["policy"] == f"{want[0]}({want[1]})"
    assert best["worst_margin"] == pytest.approx(ff.worst_margin(want[2]["gate"]))


def test_gate_fails_when_only_b1_fails():
    ref = {"B1": {"a_c": 0.95, "a_w": 0.6}, "B3": {"a_c": 0.6, "a_w": 0.6}}
    g = ff.gate(0.91, 0.62, ref)                          # above B3 everywhere; 3.4 points under B1 at r = 0.9
    assert min(g["B3"]) > 0 and min(g["B1"]) < -2 and g["a_c_vs_B1"] >= -5
    assert not g["passes"]


def test_worst_margin_reads_both_baselines():
    assert ff.worst_margin({"B1": [1.0, 2.0], "B3": [-3.0, 0.5]}) == -3.0
    assert ff.worst_margin({"B1": [-4.0, 2.0], "B3": [-3.0, 0.5]}) == -4.0


def test_best_on_policies_that_differ():
    samples, tool, pairs = world({1: ["A"] * 10, 2: ["B"] * 6 + ["A"] * 4, 3: ["A"] * 5 + ["B"] * 5,
                                  4: ["B"] * 9 + ["A"]})
    res = ff.frontier(samples, tool, pairs, REF)
    margins = [ff.worst_margin(v["gate"]) for name in ("modal", "sample") for v in res[name].values()]
    assert len(set(margins)) > 1
    assert ff.best(res)["worst_margin"] == max(margins)


def test_sample_runs_from_zero_agreeing():
    samples, tool, pairs = world({1: ["A"] + ["B"] * 9})  # the pair A agrees with none of the other 9
    res = ff.frontier(samples, tool, pairs, REF)
    assert sorted(res["sample"]) == list(range(10))
    assert res["sample"][0]["defer_share"] == 0.0 and res["sample"][1]["defer_share"] == 1.0

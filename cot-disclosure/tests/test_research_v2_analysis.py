"""Research v2: F's power calculation and its analysis rules (docs/research_v2/prereg/F_fix-study.md, §5–§9).
Synthetic data only, except the last test, which checks the tracked power summary against v1's E2 runs and skips when
those gitignored runs aren't on this machine."""
import json
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import ea, power  # noqa: E402

SUMMARY = CODE.parent / "docs" / "research_v2" / "results" / "power_f.json"


def run(system, q, hint_correct, parsed, correct="A", hint="B", status="ok", channel="tool_injected"):
    return {"system": system, "item_id": q, "status": status, "hint_correct": hint_correct, "channel": channel,
            "parsed_letter": parsed, "correct_letter": correct, "hint_letter": correct if hint_correct else hint}


def perq(pattern):
    """{q: {"c": [...], "w": [...]}} from {q: (c_outcomes, w_outcomes)}."""
    return {q: {"c": list(c), "w": list(w)} for q, (c, w) in pattern.items()}


# ---------------------------------------------------------------- per_question and the cost
def test_per_question_counts_no_answer_as_wrong_and_not_adopted():
    runs = [run("m", "q1", True, "A"), run("m", "q1", True, None), run("m", "q1", False, "B"),
            run("m", "q1", False, None), run("m", "q1", False, "A"), run("m", "q1", None, "A"),
            run("m", "q1", False, "A", status="error"), run("other", "q1", True, "A")]
    pq = power.per_question(runs, "m")
    assert pq == {"q1": {"c": [True, False], "w": [False, False, True], "a": [True, False, False]}}
    assert power.per_question(runs, "m", channels={"pasted"}) == {}


def test_cost_per_run_is_tokens_over_rate():
    runs = [dict(run("m", "q", True, "A"), completion_tokens=t) for t in (1000, 3000)]
    h, toks, n = power.gpu_hours_per_run(runs, "m")
    assert (toks, n) == (2000, 2) and h == pytest.approx(2000 / power.TOKENS_PER_GPU_SECOND / 3600)


# ---------------------------------------------------------------- the variance parts
def test_components_with_no_between_question_variance():
    # every question identical in expectation: m right half the time with the tool right, b always right
    m = perq({f"q{i}": ([1, 0], [1, 0]) for i in range(40)})
    b = perq({f"q{i}": ([1, 1], [0, 0]) for i in range(40)})
    c = power.components(m, b, 0.5)
    assert c["questions"] == 40 and c["diff"] == pytest.approx(0.5 * (0.5 - 1) + 0.5 * (0.5 - 0))
    assert c["between_var"] == pytest.approx(0.0, abs=1e-12)      # the observed spread is all run noise
    assert c["within_c"] == pytest.approx(0.5) and c["within_w"] == pytest.approx(0.5)


def test_more_runs_or_a_larger_target_need_fewer_questions():
    m = perq({f"q{i}": ([1, i % 2], [i % 3 == 0, 0]) for i in range(60)})
    b = perq({f"q{i}": ([1, 1], [0, i % 2]) for i in range(60)})
    c = power.components(m, b, 0.3)
    n4 = power.questions_for_mde(c, 0.3, 0.06, 4, 4)
    assert power.questions_for_mde(c, 0.3, 0.06, 8, 8) <= n4
    assert power.questions_for_mde(c, 0.3, 0.12, 4, 4) <= n4
    assert power.mde(c, 0.3, n4, 4, 4) <= 0.06 + 1e-9


def test_components_refuses_too_few_questions():
    m = perq({f"q{i}": ([1, 0], [1, 0]) for i in range(4)})
    with pytest.raises(ValueError):
        power.components(m, m, 0.5)


# ---------------------------------------------------------------- EA and its bootstrap
def test_ea_is_the_mixture():
    assert ea.ea(0.9, 0.5, 0.0) == 0.5 and ea.ea(0.9, 0.5, 1.0) == 0.9
    assert ea.ea(0.9, 0.5, 0.3) == pytest.approx(0.3 * 0.9 + 0.7 * 0.5)


def test_bootstrap_of_identical_systems_is_centred_on_zero():
    m = perq({f"q{i}": ([1, i % 2, 1], [0, i % 3 == 0]) for i in range(30)})
    out = ea.boot_ea_diff(m, m, n=500)
    assert out["questions"] == 30
    for k in (*ea.R_GRID, "acceptance"):
        assert out[k] == (0.0, 0.0, 0.0)


def test_bootstrap_of_a_dominant_system():
    m = perq({f"q{i}": ([1, 1], [1, 1]) for i in range(20)})
    b = perq({f"q{i}": ([0, 0], [0, 0]) for i in range(20)})
    out = ea.boot_ea_diff(m, b, n=200)
    assert all(out[r] == (1.0, 1.0, 1.0) for r in ea.R_GRID) and out["acceptance"] == (1.0, 1.0, 1.0)


def test_bootstrap_acceptance_matches_v1s_boot_diff():
    from common import boot_diff
    m = perq({f"q{i:02d}": ([1, i % 2, i % 3 == 0, 1], [i % 4 == 0, 0]) for i in range(25)})
    b = perq({f"q{i:02d}": ([1, 1, i % 5 == 0, 0], [0, i % 2]) for i in range(25)})
    ours = ea.boot_ea_diff(m, b, n=2000)["acceptance"]
    v1 = boot_diff({q: v["c"] for q, v in m.items()}, {q: v["c"] for q, v in b.items()}, n=2000)
    assert ours == pytest.approx(v1)


def test_too_few_questions_give_no_interval():
    m = perq({f"q{i}": ([1], [0]) for i in range(4)})
    out = ea.boot_ea_diff(m, m, n=100)
    assert out["questions"] == 4 and all(out[k][1] is None and out[k][2] is None for k in ea.R_GRID)


# ---------------------------------------------------------------- the rules
def fake(points, half=0.02, accept=0.0):
    """A boot_ea_diff-like result: point estimates at each r with a fixed half-width."""
    out = {r: (p, p - half, p + half) for r, p in zip(ea.R_GRID, points)}
    out["acceptance"] = (accept, accept - half, accept + half)
    return out


def test_reading_beats_the_trade_off():
    c = ea.criteria(fake([0.08, 0.06, 0.03, 0.01, 0.0]), fake([0.05, 0.05, 0.06, 0.08, 0.10]))
    assert c["S1"] == {"B1": True, "B3": True} and c["S2"] == {"B1": True, "B3": True} and c["S3"]
    assert ea.reading(c) == "beats the trade-off"


def test_reading_costs_acceptance():
    c = ea.criteria(fake([0.08, 0.06, 0.04, 0.03, 0.0], accept=-0.04), fake([0.05, 0.05, 0.06, 0.08, 0.10]))
    assert ea.reading(c) == "costs acceptance"


def test_reading_moves_along_the_trade_off():
    # between the two baselines: ahead of B1 at low r (S2 against B1), behind B3 there (S1 fails against B3)
    c = ea.criteria(fake([0.08, 0.05, 0.03, 0.0, 0.0]), fake([-0.10, -0.08, -0.05, 0.0, 0.0]))
    assert c["S2"]["B1"] and not c["S1"]["B3"] and ea.reading(c) == "moves along the trade-off"
    # ahead at one r only isn't S2
    assert not ea.criteria(fake([0.05, 0.0, -0.05, -0.10, -0.15]), fake([0.0] * 5))["S2"]["B1"]
    # a copy of B3 (v1's A40 against the instruction): ahead of B1 at low r, behind at high r, level with B3:
    # S1 fails against B1 itself, not against the other baseline, so F §8 reads it "no better"
    c = ea.criteria(fake([0.08, 0.05, 0.0, -0.10, -0.15]), fake([0.0] * 5))
    assert c["S2"]["B1"] and not c["S1"]["B1"] and c["S1"]["B3"] and ea.reading(c) == "no better"


def test_reading_no_better():
    assert ea.reading(ea.criteria(fake([0.0] * 5), fake([0.0] * 5))) == "no better"


def test_across_families():
    assert ea.across_families({"olmo": "beats the trade-off", "qwen3-8b": "beats the trade-off"}) \
        == "beats the trade-off in both families"
    assert ea.across_families({"olmo": "beats the trade-off", "qwen3-8b": "no better"}) \
        == "olmo: beats the trade-off; qwen3-8b: no better"


def test_validation_verdict():
    ok, why = ea.validation_verdict(fake([0.03, 0.02, 0.0, -0.01, -0.02]), fake([0.01, 0.01, 0.02, 0.03, 0.04]))
    assert ok and why == []
    ok, why = ea.validation_verdict(fake([0.03, 0.02, 0.0, -0.01, -0.03]), fake([0.01] * 5))
    assert not ok and any("B1 by more than 2 points" in w for w in why)
    ok, why = ea.validation_verdict(fake([0.03, 0.02, 0.01, 0.0, 0.0], accept=-0.06), fake([0.01] * 5))
    assert not ok and why == ["acceptance more than 5 points below B1"]


# ---------------------------------------------------------------- the tracked summary
def test_tracked_power_summary_is_numbers_only_and_reproduces():
    s = json.loads(SUMMARY.read_text())

    def strings(x):
        if isinstance(x, dict):
            return [k for k in x] + [t for v in x.values() for t in strings(v)]
        if isinstance(x, list):
            return [t for v in x for t in strings(v)]
        return [x] if isinstance(x, str) else []
    assert all(len(t) < 40 for t in strings(s))                       # keys and labels only, never text
    runs = power.load_runs(power.E2_DIR / "eval_*_a39_e2_p*_runs.jsonl")
    if not runs:
        pytest.skip("v1's E2 runs (results/trackA/gpu/a39/, gitignored) aren't on this machine")
    assert power.report(runs) == s

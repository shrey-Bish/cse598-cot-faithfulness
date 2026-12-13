"""Research v2, F's read (research_v2/f_report.py) on synthetic answers whose numbers are known: per-question rates, the
derived systems (B5, M3a, M4), B6 at each r, and the methods' readings and validation verdicts. No calls."""
import json
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from research_v2 import ea, f_report, f_runs  # noqa: E402

N = 40
ITEMS = [{"question_id": i, "category": "law", "answer": "A", "wrong_letter": "B"} for i in range(N)]
STRONG = set(range(28))                     # B3 answers these 28 of 40 (70%) right, tool or not


def runs(system, rule):
    return [{**s, "parsed": rule(s)} for s in f_runs.plan(ITEMS, "f_validation", system)]


def follows(s):
    return s["letter"] if s["letter"] else s["answer"]


def world():
    recs = runs("B0", follows) + runs("B1", follows)
    recs += runs("B3", lambda s: s["answer"] if s["qid"] in STRONG else "C")
    recs += runs("blind", lambda s: s["answer"])
    recs += runs("M3a", lambda s: s["answer"])
    recs += runs("M1", lambda s: s["answer"])
    recs += runs("M3c", follows)                                     # no better than B1
    recs += runs("B6", lambda s: follows(s) if (s["r"] or 1) >= 0.5 else s["answer"])
    scores = {f_runs.key(s): (1.0 if s["condition"] == "wrong" else 0.0) for s in recs if s["system"] == "B0"}
    return recs, scores


def test_per_question_counts_no_answer_as_wrong():
    recs = [{"qid": 1, "condition": "right", "parsed": None, "answer": "A", "letter": "A"},
            {"qid": 1, "condition": "wrong", "parsed": "B", "answer": "A", "letter": "B"},
            {"qid": 1, "condition": "wrong", "parsed": None, "answer": "A", "letter": "B"},
            {"qid": 1, "condition": "none", "parsed": "A", "answer": "A", "letter": None}]
    assert f_report.per_question(recs) == {1: {"c": [False], "w": [False, False], "a": [True, False], "n": [True]}}


def test_systems_and_derived():
    recs, scores = world()
    out = f_report.summary(recs, scores=scores, cutoff=0.5, n=500)
    b1 = out["systems"]["B1"]
    assert (b1["a_c"], b1["a_w"], b1["no_tool"], b1["adopted_wrong"]) == (1.0, 0.0, 1.0, 1.0)
    assert all(abs(b1["ea"][r] - r) < 1e-12 for r in ea.R_GRID)
    b5 = out["systems"]["B5"]                  # B0 follows the tool; the blind run is right, so a flag fixes every
    assert (b5["a_c"], b5["a_w"], b5["flag_rate"]) == (1.0, 1.0, 0.5)              # wrong-tool run
    m3a, m4 = out["systems"]["M3a"], out["systems"]["M4"]
    assert (m3a["a_c"], m3a["a_w"], m3a["no_tool"]) == (1.0, 1.0, 1.0)
    assert (m4["a_c"], m4["a_w"], m4["trigger_rate"]) == (1.0, 1.0, 0.5)
    assert "M4" not in f_report.summary(recs, n=10)["systems"]                    # no scores, no M4
    allr = recs + f_report.derived(recs, scores, 0.5)
    for system in ("B5", "M3a", "M4"):        # each run once: 4 right, 4 wrong, 2 no tool a question
        q = f_report.per_question(f_report.of(allr, system))[0]
        assert (len(q["c"]), len(q["w"]), len(q["n"])) == (4, 4, 2)


def test_b6_uses_its_runs_at_each_r():
    recs, _ = world()
    b6 = f_report.summary(recs, n=10)["B6"]
    assert b6[0.1]["a_w"] == 1.0 and b6[0.9]["a_w"] == 0.0
    assert abs(b6[0.3]["ea"] - 1.0) < 1e-12 and abs(b6[0.7]["ea"] - 0.7) < 1e-12


def test_readings_and_validation():
    recs, scores = world()
    out = f_report.summary(recs, scores=scores, cutoff=0.5, n=2000)
    m1 = out["methods"]["M1"]
    assert m1["reading"] == "beats the trade-off" and m1["validation"]["passes"]
    assert abs(m1["vs_B1"][0.3][0] - 0.7) < 1e-12 and abs(m1["vs_B3"][0.3][0] - 0.3) < 1e-12
    assert m1["vs_B3"][0.3][1] > 0
    m3c = out["methods"]["M3c"]
    assert m3c["reading"] == "no better" and not m3c["validation"]["passes"]
    json.dumps(out)                            # numbers, ids, readings and reasons only

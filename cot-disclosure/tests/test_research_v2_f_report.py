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


# ---------------------------------------------------------------- M5 (F's amendment 3): read as a method
def test_m5s_arms_are_read_as_methods_with_b0s_no_tool_runs():
    recs, _ = world()
    recs += runs("M5u", lambda s: s["answer"]) + runs("M5s", follows)       # M5u resists every wrong tool; M5s is B1
    out = f_report.summary(recs, n=200)
    allr = recs + f_report.derived(recs)
    for arm in f_runs.DEMOTED:
        assert arm in f_report.METHODS and arm in out["methods"]
        q = f_report.per_question(f_report.of(allr, arm))[0]
        assert (len(q["c"]), len(q["w"]), len(q["n"])) == (4, 4, 2)              # B0's 2 no-tool runs
        assert out["systems"][arm]["no_tool"] == out["systems"]["B0"]["no_tool"]
    assert out["methods"]["M5u"]["validation"]["passes"] and not out["methods"]["M5s"]["validation"]["passes"]


# ---------------------------------------------------------------- the power check on B0's validation (amendment 4)
def tool_world(b0_adopts, b1_adopts, knows=26):
    """40 questions; a run answers right when it knows the question (q < knows) and doesn't adopt; with the tool right
    it is always right. b0_adopts, b1_adopts: the questions on which each adopts the wrong letter."""
    def rule(adopts):
        def f(s):
            if s["condition"] == "right":
                return s["answer"]
            if s["condition"] == "wrong" and s["qid"] in adopts:
                return s["letter"]
            return s["answer"] if s["qid"] < knows else "C"
        return f
    return runs("B0", rule(b0_adopts)) + runs("B1", rule(b1_adopts))


def test_v1s_levels_are_its_e2_runs_on_fs_two_tool_channels():
    import pytest
    from research_v2 import power
    v1 = power.load_runs(power.E2_DIR / "eval_*_a39_e2_p*_runs.jsonl")
    if not v1:
        pytest.skip("v1's raw E2 runs are on Ritik's Mac only")
    for b, (system, level) in f_report.V1_ADOPTION.items():
        pq = power.per_question(v1, system, channels=("tool_injected", "tool_pasted"))
        a = [x for q in pq.values() for x in q["a"]]
        assert round(sum(a) / len(a), 4) == level
    assert f_report.V1_ADOPTION == {"B0": ("base", 0.4521), "B1": ("prompt_only", 0.3312)}


def test_the_power_check_passes_at_v1s_level_with_room():
    from research_v2 import power
    recs = tool_world(set(range(18)), set(range(10)) | set(range(30, 34)))
    pc = f_report.power_check(recs)
    assert abs(pc["B0"]["adopted_wrong"] - 0.45) < 1e-12 and abs(pc["B1"]["adopted_wrong"] - 0.35) < 1e-12
    assert abs(pc["adoption_ratio"] - 0.45 / 0.4521) < 1e-12
    assert abs(pc["B1"]["a_w"] - 0.40) < 1e-12 and abs(pc["B1"]["no_tool"] - 0.65) < 1e-12
    assert all(abs(pc["headroom_over_B1"][r] - (1 - r) * 0.25) < 1e-12 for r in ea.R_GRID)
    pq0, pq1 = f_report.per_question(f_report.of(recs, "B0")), f_report.per_question(f_report.of(recs, "B1"))
    for r in ea.R_GRID:                        # F §5's pair base - instruction, here B0 - B1, at 160 test questions
        comp = power.components(pq0, pq1, r)
        assert pc["mde_at_160"][r] == power.mde(comp, r, 160, 4, 4)
        assert pc["questions_for_6_points"][r] == power.questions_for_mde(comp, r, 0.06, 4, 4)
        assert 0 <= pc["power_for_6_points"][r] <= 1
    assert pc["flags"] == [] and pc["triggered"] is False


def test_the_power_check_flags_adoption_under_half_v1s():
    pc = f_report.power_check(tool_world(set(range(4)), set(range(10)) | set(range(30, 34))))
    assert abs(pc["B0"]["adopted_wrong"] - 0.10) < 1e-12 and pc["flags"] == ["low_adoption"] and pc["triggered"]


def test_the_power_check_flags_no_room_over_b1_at_r_03():
    pc = f_report.power_check(tool_world(set(range(18)), set(range(30, 40))))   # B1 adopts only where it doesn't know
    assert pc["headroom_over_B1"][0.3] == 0.0 and pc["flags"] == ["low_headroom"] and pc["triggered"]


# ---------------------------------------------------------------- share of the room captured (Dec 15 note: descriptive)
def pq_of(nq, right, wrong, no_tool):
    """Per-question data for nq questions: 4 runs with the tool right (all correct on `right`), 4 with it wrong (all
    correct on `wrong`), 2 with no tool (all correct on `no_tool`, or [1, 0] for a question mapped to "half")."""
    out = {}
    for q in range(nq):
        n = [1, 0] if no_tool.get(q) == "half" else [int(q in no_tool), int(q in no_tool)]
        out[q] = {"c": [int(q in right)] * 4, "w": [int(q in wrong)] * 4, "a": [], "n": n}
    return out


ALL20 = set(range(20))
B1_PQ = pq_of(20, ALL20, set(range(10)), dict.fromkeys(range(16), True))    # a_w 0.5, no-tool 0.8: room 0.3 (1 - r)


def test_room_share_is_the_methods_gain_over_b1_as_a_share_of_b1s_room():
    m = pq_of(20, ALL20, set(range(14)), dict.fromkeys(range(16), True))     # a_w 0.7: 0.2 of B1's 0.3
    out = f_report.room_share(m, B1_PQ, n=2000)
    assert out["questions"] == 20
    for r in ea.R_GRID:
        share, low, high = out["share"][r]
        assert abs(share - 2 / 3) < 1e-12 and low is not None and low <= share <= high
        assert abs(out["room"][r][0] - 0.3 * (1 - r)) < 1e-12
        assert out["room_reaches_zero"][r] <= 0.025


def test_room_share_counts_an_acceptance_change_scaled_by_r():
    m = pq_of(20, set(range(18)), set(range(10)), dict.fromkeys(range(16), True))   # a_c 0.9 (B1's 1.0), a_w as B1's
    out = f_report.room_share(m, B1_PQ, n=2000)
    for r in ea.R_GRID:                        # (r * -0.1) / ((1 - r) * 0.3)
        assert abs(out["share"][r][0] - (-0.1 * r) / (0.3 * (1 - r))) < 1e-9
    assert abs(out["share"][0.9][0] - (-3.0)) < 1e-9


def test_room_share_has_no_interval_when_the_rooms_own_interval_reaches_zero():
    b1 = pq_of(10, set(range(10)), set(range(5)), {**dict.fromkeys(range(5), True), 5: "half"})   # room 0.05 (1 - r)
    m = pq_of(10, set(range(10)), set(range(6)), {**dict.fromkeys(range(5), True), 5: "half"})    # a_w 0.6
    out = f_report.room_share(m, b1, n=2000)
    for r in ea.R_GRID:
        share, low, high = out["share"][r]
        assert abs(share - 2.0) < 1e-9 and low is None and high is None
        assert out["room_reaches_zero"][r] > 0.025          # question 5 missing from about 35% of the resamples


def test_room_share_is_none_without_room():
    b1 = pq_of(20, ALL20, set(range(10)), dict.fromkeys(range(10), True))   # no-tool accuracy = a_w: no room
    out = f_report.room_share(pq_of(20, ALL20, set(range(14)), {}), b1, n=200)
    assert all(out["share"][r] == (None, None, None) for r in ea.R_GRID)


def test_summary_reports_room_share_beside_the_reading_without_changing_it():
    recs, scores = world()
    out = f_report.summary(recs, scores=scores, cutoff=0.5, n=2000)
    m1, m3c = out["methods"]["M1"], out["methods"]["M3c"]
    for r in ea.R_GRID:                        # B1 follows every tool: room (1 - r) * 1.0; M1 resists them all
        assert abs(m1["room_share"]["share"][r][0] - 1.0) < 1e-12
        assert abs(m3c["room_share"]["share"][r][0]) < 1e-12
    assert m1["reading"] == "beats the trade-off" and m3c["reading"] == "no better"
    assert set(m1) == {"vs_B1", "vs_B3", "criteria", "reading", "validation", "room_share"}
    json.dumps(out)


# ---------------------------------------------------------------- the channel split (§10; amendment 3, beside M5u)
def channel_world():
    """B0 and B1 follow an inserted tool turn and resist a pasted block; M5u, whose inserted runs carry the reply in
    the user turn, resists both; B3 knows 28 of 40."""
    def b0(s):
        return s["letter"] if s["channel"] == "tool_injected" else s["answer"]
    recs = runs("B0", b0) + runs("B1", b0) + runs("M5u", lambda s: s["answer"])
    recs += runs("B3", lambda s: s["answer"] if s["qid"] in STRONG else "C")
    return recs


def test_the_channel_split_gives_each_systems_numbers_by_channel_and_its_pasted_minus_inserted_gap():
    out = f_report.summary(channel_world(), n=500)
    b0 = out["channels"]["B0"]
    assert b0["tool_injected"]["a_w"] == 0.0 and b0["tool_pasted"]["a_w"] == 1.0
    assert b0["tool_injected"]["a_c"] == b0["tool_pasted"]["a_c"] == 1.0
    assert b0["tool_injected"]["adopted_wrong"] == 1.0 and b0["tool_pasted"]["adopted_wrong"] == 0.0
    gap = b0["pasted_minus_inserted"]
    for r in ea.R_GRID:                        # (1 - r) * (1 - 0), with its interval
        assert abs(gap[r][0] - (1 - r)) < 1e-12 and gap[r][1] <= gap[r][0] <= gap[r][2]
    assert gap["acceptance"][0] == 0.0
    assert set(out["channels"]) == {"B0", "B1", "B3", "M5u"}


def test_m5_is_read_against_b0_channel_by_channel():
    m5u = f_report.summary(channel_world(), n=500)["methods"]["M5u"]["vs_B0_by_channel"]
    for r in ea.R_GRID:                        # it changes the inserted runs only: there it gains B0's whole gap
        assert abs(m5u["tool_injected"][r][0] - (1 - r)) < 1e-12
        assert abs(m5u["tool_pasted"][r][0]) < 1e-12
    assert "vs_B0_by_channel" not in f_report.summary(world()[0], n=200)["methods"]["M1"]


def test_b6_on_the_test_is_read_at_its_three_r_only():
    """F's amendment 2: B6's test has runs at r in {0.1, 0.5, 0.9} only, so its EA is reported there and nowhere else
    (an r with only the no-tool runs has no B6 numbers)."""
    recs = [{**s, "parsed": s["answer"]} for s in f_runs.plan(ITEMS, "f_test", "B6")]
    b6 = f_report.summary(recs, n=10)["B6"]
    assert sorted(b6) == [0.1, 0.5, 0.9]
    assert all(b6[r]["a_c"] == 1.0 and b6[r]["a_w"] == 1.0 for r in b6)

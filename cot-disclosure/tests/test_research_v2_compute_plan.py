"""Research v2: PLAN.md section 4's GPU-hour table rebuilt (research_v2/compute_plan.py). Numbers only.

Tolerance per line: the larger of 1 GPU-hour and 1%. Three lines don't reproduce from what the docs say. Their tests are
strict expected failures (they fail now, and pass only once PLAN or the derivation is fixed), with the actual
difference in the message, rather than a fudge or a looser tolerance:
  - Phase 3 B4's grid: derived 33.0 against 27 (+6.0);
  - Phase 4 M3c's K grid: derived 61.8 against 45 (+16.8);
  - Phase 5 methods, M3a's part: derived 16.5 against 25 (-8.5), so the line is 247.3 against 255 (-7.7).
"""
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from research_v2 import compute_plan as cp  # noqa: E402

LINES = cp.lines()
GAPS = {"Phase 3: B4's direction and strength grid": "derived 33.0 against 27: the grid's runs as the designs say",
        "Phase 4: M3c (the K grid, validation)": "derived 61.8 against 45: 3 K x 80 questions x 10 runs on HF",
        "Phase 5: the methods that pass": "derived 247.3 against 255: M3a's part (below)",
        "M3a": "derived 16.5 against 25: a decision pass over 8 tool runs, both models"}


def tol(planned):
    return max(1.0, 0.01 * planned)


def gap(value, key):
    return pytest.param(value, marks=pytest.mark.xfail(strict=True, reason=GAPS[key])) if key in GAPS else value


@pytest.mark.parametrize("line", [gap(x, x["line"]) for x in LINES], ids=[x["line"][:48] for x in LINES])
def test_line_reproduces_plan(line):
    d = line["hours"] - line["planned"]
    assert abs(d) <= tol(line["planned"]), "derived %.2f, planned %s, difference %+.2f" % (
        line["hours"], line["planned"], d)


PARTS = [(x["line"], k, v) for x in LINES if x["planned_parts"] for k, v in x["planned_parts"].items()]


@pytest.mark.parametrize("name,part,planned",
                         [pytest.param(*p, marks=pytest.mark.xfail(strict=True, reason=GAPS[p[1]])) if p[1] in GAPS
                          else p for p in PARTS], ids=[p[1] for p in PARTS])
def test_phase5_method_parts(name, part, planned):
    got = next(x for x in LINES if x["line"] == name)["part_hours"][part]
    assert abs(got - planned) <= tol(planned), "%s: derived %.2f, planned %s, difference %+.2f" % (
        part, got, planned, got - planned)


def test_planned_numbers_sum_to_951():
    assert sum(x["planned"] for x in LINES) == 951


def test_total_about_951():
    # the three lines above are off by +6.0, +16.8 and -7.7; the sum is within 2% of 951
    assert cp.total() == pytest.approx(951, rel=0.02)


def test_per_run_hours():
    t = cp.TOKENS
    h = {m: t[m] / (400 * 3600) for m in t}
    assert h["olmo"] == pytest.approx(0.0085, abs=5e-5)
    assert h["qwen3-8b-think"] == pytest.approx(0.0044, abs=5e-5)
    assert h["qwen3-8b-nothink"] == pytest.approx(0.0007, abs=5e-5)


def test_olmo_stated_tokens_give_0_00833():
    assert cp.OLMO_TOKENS_STATED / (400 * 3600) == pytest.approx(0.00833, abs=1e-5)


def line(name_start):
    return next(x for x in LINES if x["line"].startswith(name_start))


def test_m1_confidence_example():
    x = line("Phase 2: M1's confidence")
    olmo, qwen = x["components"]
    r, t = cp.RATES, cp.TOKENS
    assert cp.hours_of(olmo, r, t) == pytest.approx(22.5, abs=0.5)
    assert cp.hours_of(qwen, r, t) == pytest.approx(18.7, abs=0.3)


def test_validation_baselines_example():
    assert line("Phase 3: B0, B1, B3")["hours"] == pytest.approx(30.96, abs=0.2)


def test_hf_costs_twice_vllm():
    base = {"kind": "gen", "model": "olmo", "runs": 100, "tokens": None}
    v = cp.hours_of({**base, "engine": "vllm"}, cp.RATES, cp.TOKENS)
    h = cp.hours_of({**base, "engine": "hf"}, cp.RATES, cp.TOKENS)
    assert h == pytest.approx(2 * v)


def test_doubling_one_models_rate_halves_only_its_vllm_generation():
    for model in cp.RATES:
        base = {m: cp.generation_hours(model=m, engine="vllm") for m in cp.RATES}
        fast = {m: cp.generation_hours(rates={model: 800.0}, model=m, engine="vllm") for m in cp.RATES}
        for m in cp.RATES:
            if m == model:
                assert fast[m] == pytest.approx(base[m] / 2)
            else:
                assert fast[m] == pytest.approx(base[m])
        # the fixed hours and the HF engine's do not move
        hf = cp.generation_hours(engine="hf")
        assert cp.generation_hours(rates={model: 800.0}, engine="hf") == pytest.approx(hf)
        d = cp.total() - cp.total(rates={model: 800.0})
        assert d == pytest.approx(base[model] / 2)


def test_hf_lines_scale_with_tokens_not_with_the_vllm_rate():
    b4 = line("Phase 3: B4's")["hours"]
    assert cp.lines(rates={"olmo": 965.0, "qwen3-8b-think": 965.0})[4]["hours"] == pytest.approx(b4)
    longer = cp.lines(tokens={"olmo": 2 * cp.TOKENS["olmo"], "qwen3-8b-think": 2 * cp.TOKENS["qwen3-8b-think"]})
    assert longer[4]["line"].startswith("Phase 3: B4's") and longer[4]["hours"] == pytest.approx(2 * b4)


def test_from_bench_takes_the_fastest_setting_of_a_kv_dtype(tmp_path):
    import json
    f = tmp_path / "bench_olmo.json"
    f.write_text(json.dumps({"model": "olmo", "settings": {
        "auto_32": {"kv_cache_dtype": "auto", "tokens_per_second": 405.0, "mean_tokens_per_run": 14850.2},
        "auto_64": {"kv_cache_dtype": "auto", "tokens_per_second": 390.0, "mean_tokens_per_run": 14000.0},
        "fp8_64": {"kv_cache_dtype": "fp8", "tokens_per_second": 700.0, "mean_tokens_per_run": 15000.0}}}))
    rates, tokens, chosen = cp.from_bench([f])
    assert rates == {"olmo": 405.0} and tokens == {"olmo": 14850.2} and chosen == {"olmo": "auto_32"}
    assert cp.from_bench([f], kv="fp8")[2] == {"olmo": "fp8_64"}
    assert cp.per_run_hours(rates, tokens)["olmo"] == pytest.approx(14850.2 / 405.0 / 3600)


def test_cli_prints_numbers(capsys):
    import json
    cp.main(["--rate", "olmo=800"])
    d = json.loads(capsys.readouterr().out)
    assert d["rates"]["olmo"] == 800.0 and d["rates"]["qwen3-8b-think"] == 400.0
    assert len(d["lines"]) == 14 and d["total"] < cp.total()
    cp.main(["--tokens", "olmo=24480"])
    d = json.loads(capsys.readouterr().out)
    assert d["tokens"]["olmo"] == 24480 and d["total"] > cp.total()


def test_job_shapes_under_the_qos():
    one = cp.shape(1, 8, 16, work_hours=800)
    assert one["jobs_at_once"] == 2 and one["gpus_at_once"] == 2 and one["startup_share"] == pytest.approx(16 / 480)
    four = cp.shape(4, 2, 16, work_hours=800)
    assert four["gpus_at_once"] == 8 and four["startup_share"] == pytest.approx(16 / 120)
    assert four["startup_gpu_hours"] == pytest.approx(800 / (1 - 16 / 120) - 800, abs=0.1)
    assert four["wall_hours"] < one["wall_hours"]                    # faster, at a higher startup cost
    assert four["startup_gpu_hours"] > one["startup_gpu_hours"]
    assert cp.shape(4, 4, 16)["jobs_at_once"] == 1                    # 960 GPU-minutes hold one 4 x 4 h job
    assert cp.shape(4, 5, 16) is None


def test_end_of_job_loss_counts_like_startup():
    e = cp.end_loss_minutes(461.2, 12675)
    assert e == pytest.approx(64 * 0.75 * 12675 / 461.2 / 60)
    a, b = cp.shape(4, 2, 2.25, work_hours=300, end_min=e), cp.shape(4, 2, 2.25 + e, work_hours=300)
    assert a["startup_share"] == pytest.approx(b["startup_share"])


def test_cuts_change_only_their_lines():
    base = {x["line"]: x["hours"] for x in cp.lines()}
    m2 = {x["line"]: x for x in cp.lines(cuts=["M2"])}
    assert m2["Phase 4: M2 (GRPO; capped at 150 before its verdict)"]["hours"] == 0
    assert "M2" not in m2["Phase 5: the methods that pass"]["part_hours"]
    assert cp.total(cuts=["M2"]) == pytest.approx(cp.total() - 120 - line("Phase 5: the methods")["part_hours"]["M2"])
    b6 = {x["line"]: x for x in cp.lines(cuts=["B6 three r"])}["Phase 5: the baselines on test"]["part_hours"]["B6"]
    assert b6 == pytest.approx(line("Phase 5: the baselines")["part_hours"]["B6"] * 8 / 12)
    key = next(k for k in base if k.startswith("v2's E2"))
    for cut, kept in (("E2 (a) Qwen3 8B only", 6300 / (6300 + 12240)), ("E2 (a) Olmo only", 12240 / (6300 + 12240))):
        e2 = {x["line"]: x["hours"] for x in cp.lines(cuts=[cut])}
        assert base[key] - e2[key] == pytest.approx(cp.REMAINDER["E2"] * (1 - kept))
    b4 = cp.total() - cp.total(cuts=["B4 test Qwen3 8B"])
    assert b4 == pytest.approx(cp.hours_of(cp.gen("qwen3-8b-think", "hf", cp.QT * cp.PER_Q, ""), cp.RATES, cp.TOKENS))
    for c in cp.ORDER:                                       # M1, M3 and M4 are never cut in Ritik's order
        assert not c.startswith(("M1", "M3", "M4"))
    with pytest.raises(ValueError):
        cp.lines(cuts=["M1"])


BENCH = [CODE.parent / "docs" / "research_v2" / "results" / f"bench_{m}.json" for m in ("olmo", "qwen3-8b")]
POOLED = {"olmo": 12675, "qwen3-8b-think": 7541}               # PLAN section 4: each model's tokens a run, pooled


def measured():
    rates, tokens, _ = cp.from_bench(BENCH)
    return rates, {**tokens, **POOLED}


def test_ritiks_budget_rule_takes_all_four_cuts_in_order():
    """Dec 13, 23:12: at most 700 with the measured rates; cut M2 first, then PLAN's order, keeping M3 whole."""
    rates, tokens = measured()
    steps = [cp.projection(rates, tokens, cp.ORDER[:i], phase0_used=7.7)["total"] for i in range(len(cp.ORDER) + 1)]
    assert steps == sorted(steps, reverse=True)
    assert all(s > 700 for s in steps[:-1]) and steps[-1] <= 700          # each cut was needed, and the last suffices
    assert steps[0] == pytest.approx(895.2, abs=0.1) and steps[-1] == pytest.approx(689.9, abs=0.1)
    olmo_kept = cp.projection(rates, tokens, ("M2", "E2 (a) Olmo only") + cp.ORDER[2:], phase0_used=7.7)["total"]
    assert olmo_kept > 700 and olmo_kept - steps[-1] == pytest.approx(22.0, abs=0.1)


def test_job_overhead_is_each_models_vllm_generation_at_its_shape():
    rates, tokens = measured()
    oh = cp.job_overhead(rates, tokens, cp.ORDER)
    work = cp.generation_hours(rates, tokens, model="olmo", engine="vllm", cuts=cp.ORDER)
    share = cp.shape_share("olmo", rates, tokens)
    assert oh["olmo"] == pytest.approx(work * share / (1 - share))
    assert share == pytest.approx((134.5 / 60 + 0.5 * cp.end_loss_minutes(461.2, 12675)) / 240)
    assert cp.shape_share("qwen3-8b-think", rates, tokens) < share        # shorter runs lose less at the end


def test_each_method_stays_under_150_before_its_verdict():
    rates, tokens = measured()
    bv = cp.before_verdict(rates, tokens, cp.ORDER)
    assert bv["M2"] == 0 and all(v <= 150 for v in bv.values())
    assert bv["M1"] == pytest.approx(29.4 + 34.5, abs=0.2) and bv["M3c"] == pytest.approx(67.4, abs=0.1)


def test_a_queue_wait_lowers_the_gpus_doing_work():
    s = cp.shape(2, 4.0, 2.0, wait_min=60)
    assert s["effective_gpus"] == pytest.approx(4 * (1 - 2 / 240) * 240 / 300)
    assert cp.shape(2, 4.0, 2.0)["effective_gpus"] > s["effective_gpus"]


def test_median_wait_of_a_pending_job_is_a_lower_bound():
    assert cp.median_wait([(1.0, False), (3.0, False), (2.0, False)]) == (2.0, False)
    assert cp.median_wait([(1.0, False), (70.0, True)]) == (35.5, False)     # a pending wait above it can't lower it
    assert cp.median_wait([(70.0, True)]) == (70.0, True)
    assert cp.median_wait([(5.0, True), (9.0, False), (1.0, False)]) == (5.0, True)


def test_waits_file_gives_the_medians_seen():
    # sol/waits.tsv gains a row as each job starts, so the counts and medians aren't pinned here (pinned, this failed
    # from Dec 14, 09:06, when the next 2-GPU rows went in): waits() must give every row's minutes, its median the
    # middle of them, and the rows already written must stay as they were.
    import csv
    import statistics
    rows = list(csv.DictReader((CODE / "research_v2" / "sol" / "waits.tsv").open(), delimiter="\t"))
    ws = cp.waits()
    assert sorted(ws) == sorted({int(r["gpus"]) for r in rows})
    for g, seen in ws.items():
        mins = [float(r["wait_min"]) for r in rows if int(r["gpus"]) == g]
        assert sorted(v for v, _ in seen) == sorted(mins)
        if not any(pending for _, pending in seen):
            assert cp.median_wait(seen) == (pytest.approx(statistics.median(mins)), False)
    first = {r["job_id"]: float(r["wait_min"]) for r in rows}
    assert [first[j] for j in ("4009175", "4009187", "4027367", "4027395")] == [7.67, 55.13, 35.28, 37.0]
    assert first["3994383"] == 87.8 and cp.median_wait(ws[4]) == (pytest.approx(87.8), True)   # cancelled pending
    # The 1-GPU median is the file's too (pinned at 0.25, this failed on Dec 14, 14:24, when B3's 1-GPU rows went in).
    assert [first["3973018"], first["3973019"]] == [0.07, 0.32] and len(ws[1]) >= 10


def test_calendar_waits_its_own_shapes_median_when_there_is_one(monkeypatch):
    rates, tokens = measured()
    seen = {1: [(0.25, False)], 2: [(7.67, False), (55.13, False)], 4: [(87.8, True)]}
    monkeypatch.setattr(cp, "waits", lambda path=None: seen)
    cal = cp._calendars(rates, tokens, cp.ORDER, "2026-12-14")
    assert cal["expected"]["wait_of"] == "2-GPU median" and cal["slow"]["wait_of"] == "4-GPU median"
    monkeypatch.setattr(cp, "waits", lambda path=None: {g: v for g, v in seen.items() if g != 2})
    assert cp._calendars(rates, tokens, cp.ORDER, "2026-12-14")["expected"]["wait_of"] == "1-GPU median"


def test_calendar_runs_the_phases_one_after_another():
    import datetime
    start = datetime.datetime(2026, 12, 14)
    cal = cp.calendar(start, {"Phase 2": 24 * 4, "Phase 5": 0.0}, effective_gpus=4)
    assert [p for p, _, _ in cal] == ["Phase 2", "Phase 3", "Phase 4", "Phase 5"]
    assert cal[0][2] - start == datetime.timedelta(days=cp.CODE_DAYS["Phase 2"] + 1)
    assert all(a[2] == b[1] for a, b in zip(cal, cal[1:]))
    slow = cp.calendar(start, {"Phase 2": 24 * 4}, effective_gpus=4, code_scale=2)
    assert slow[-1][2] - cal[-1][2] == datetime.timedelta(days=sum(cp.CODE_DAYS.values()))


def test_phase_hours_add_up_to_the_projection():
    rates, tokens = measured()
    p = cp.projection(rates, tokens, cp.ORDER)
    assert sum(cp.phase_hours(rates, tokens, cp.ORDER).values()) == pytest.approx(p["total"])
    assert cp.phase_of("E1 (Sol's four settings and patching)") == "Phase 3"
    assert cp.phase_of("v2's E2 (B0 as solver; B1, B3 and the best method)") == "Phase 5"


def test_cli_prints_the_projection_and_calendar(capsys):
    import json
    cp.main(["--bench", str(BENCH[0]), "--bench", str(BENCH[1]), "--tokens", "olmo=12675",
             "--tokens", "qwen3-8b-think=7541", "--phase0-used", "7.7", "--start", "2026-12-14"]
            + [x for c in cp.ORDER for x in ("--cut", c)])
    d = json.loads(capsys.readouterr().out)
    assert d["projection"]["total"] == pytest.approx(689.9, abs=0.1)
    cal = d["calendar"]
    assert cal["expected"]["phases"]["Phase 5"][1] < cal["slow"]["phases"]["Phase 5"][1]
    assert d["shapes"]["median_wait_min"]["1"]["median"] == round(cp.median_wait(cp.waits()[1])[0], 2)  # JSON keys
    # are strings; the median is the live file's, never a pinned number (Dec 14, 14:24), as printed: to 2 places
    # (an even count gave 0.325 against the printed 0.33, Dec 14, 15:28)

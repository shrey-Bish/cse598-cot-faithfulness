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

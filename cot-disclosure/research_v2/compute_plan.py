"""Research v2, PLAN.md section 4's GPU-hour table rebuilt line by line (docs/research_v2/PLAN.md section 4). No calls.

Each line is a list of components:
  generation: {"kind": "gen", "model", "engine" ("vllm" | "hf"), "runs", "tokens" (None: the model's default),
               "part" (optional tag), "basis"}
              hours = runs x tokens / (rate x 3600): rate[model] for vLLM, HF_RATES[model] for the HF engine
  fixed:      {"kind": "fixed", "hours", "part" (optional), "basis"}, training and other non-generation costs.
              A fixed component named "unexplained remainder" holds what the docs don't let us derive; it does not
              scale with a rate.

Planning defaults (PLAN section 4): 400 generated tokens/s per A100 for every model. Olmo's tokens per run: PLAN says
"about 12,000, so 0.0085 GPU-hours a run", but 12,000 gives 0.00833; every PLAN line was computed with 0.0085, so the
default is 12,240 (OLMO_TOKENS_STATED keeps 12,000). Qwen3 8B thinking 6,300 (0.0044), thinking off 1,000 (0.0007).
An HF-engine run is planned at twice a vLLM run's planning cost (HF_RATES, 200 tokens/s). The vLLM bench doesn't
measure the HF engine, so a measured vLLM rate leaves the HF lines where they are until their own dry run.

The bench (research_v2/bench.py; docs/research_v2/results/bench_<model>.json) measures, per setting, generated tokens/s
and the mean tokens a run at F's full 32,768-token budget. from_bench takes each model's fastest setting with a given
KV-cache dtype (auto by default: an fp8 cache changes the generation settings, so it needs an amendment, PLAN
section 4). Models the bench doesn't cover keep the planning default. Numbers only: no model text.

  python3 -m research_v2.compute_plan [--rate MODEL=TOKENS_PER_S ...] [--tokens MODEL=N ...] [--bench FILE ...]
"""
import argparse
import json
import sys

DEFAULT_RATE = 400.0
RATES = {"olmo": 400.0, "qwen3-8b-think": 400.0, "qwen3-8b-nothink": 400.0, "gemma4": 400.0}
OLMO_TOKENS_STATED = 12000
TOKENS = {"olmo": 12240, "qwen3-8b-think": 6300, "qwen3-8b-nothink": 1000, "gemma4": 4320}
BOTH = ("olmo", "qwen3-8b-think")        # F's two models
HF_RATES = {m: DEFAULT_RATE / 2 for m in RATES}
BENCH_MODELS = {"olmo": "olmo", "qwen3-8b": "qwen3-8b-think"}     # the bench's name: this plan's

QV, QT = 80, 160                          # F section 4: validation and test questions
PER_Q = 10                                # 4 tool right + 4 tool wrong + 2 no tool (F section 4)
TOOL_PER_Q = 8
B6_PER_Q = 12                             # 5 r x 2 tool runs + 2 no tool (F section 4)

# What the docs don't let us derive (hours at the planning defaults; planned minus the derived part, 1 decimal).
REMAINDER = {
    "M1 val": 26.7, "M3b val": 20.8, "E2": 68.7, "M1 test": 24.2, "M3b test": 28.6, "M4 test": 5.0,
}


def gen(model, engine, runs, basis, part=None):
    return {"kind": "gen", "model": model, "engine": engine, "runs": runs, "tokens": None, "part": part,
            "basis": basis}


def both(engine, runs, basis, part=None):
    return [gen(m, engine, runs, basis, part) for m in BOTH]


def fixed(hours, basis, name="fixed", part=None):
    return {"kind": "fixed", "name": name, "hours": hours, "part": part, "basis": basis}


def remainder(key, part=None):
    return fixed(REMAINDER[key], "not derivable from the docs", "unexplained remainder", part)


def hours_of(c, rates, tokens, hf_rates=None):
    if c["kind"] == "fixed":
        return float(c["hours"])
    m = c["model"]
    tok = c["tokens"] if c["tokens"] is not None else tokens[m]
    rate = (hf_rates or HF_RATES)[m] if c["engine"] == "hf" else rates[m]
    return c["runs"] * tok / (rate * 3600.0)


def from_bench(paths, kv="auto"):
    """({model: tokens/s}, {model: mean tokens a run}, {model: setting}) from bench JSONs: each model's fastest setting
    with KV-cache dtype kv."""
    import pathlib
    rates, tokens, chosen = {}, {}, {}
    for path in paths:
        b = json.loads(pathlib.Path(path).read_text())
        sets = {k: v for k, v in b["settings"].items() if v["kv_cache_dtype"] == kv}
        if not sets:
            continue
        k = max(sets, key=lambda x: sets[x]["tokens_per_second"])
        m = BENCH_MODELS[b["model"]]
        rates[m], tokens[m], chosen[m] = sets[k]["tokens_per_second"], sets[k]["mean_tokens_per_run"], k
    return rates, tokens, chosen


def _specs():
    """(line name, PLAN's number, components, optional {part: PLAN's sub-number})."""
    F_RUNS = "F_fix-study section 4; designs/F_runs.md"
    out = []
    out.append(("Phase 0: smoke jobs and the throughput bench", 4,
                [fixed(4, "PLAN section 4 states 4; no generation count in the docs", "smoke jobs and bench")], None))
    out.append(("Phase 2: M1's confidence runs", 41,
                [gen("olmo", "vllm", 530 * 5, "designs/M1 Data: 530 training questions, 5 new samples (3 from v1)"),
                 gen("qwen3-8b-think", "vllm", 530 * 8, "designs/M1 Data: 530 training questions, 8 new samples")],
                None))
    out.append(("Phase 2: B3 for Qwen3 8B (training)", 5,
                [fixed(5, "PLAN section 4 states 5; designs/B_baselines: LoRA, 2 epochs", "B3 Qwen3 8B LoRA training")],
                None))
    out.append(("Phase 3: B0, B1, B3 on validation", 31,
                both("vllm", 3 * QV * PER_Q, F_RUNS + ": 3 systems x 80 questions x 10 runs"), None))
    out.append(("Phase 3: B4's direction and strength grid", 27,
                both("hf", 40 * TOOL_PER_Q * 4,
                     "designs/B_baselines B4: grid {0.5, 1, 2, 4} on 40 validation questions' tool runs (8 a "
                     "question); HF engine; both models"), None))
    out.append(("Phase 3: M3a and M4 on validation", 24,
                both("vllm", QV * TOOL_PER_Q, "designs/M3a: decision pass over each of 8 tool runs", "M3a decision")
                + both("vllm", QV * TOOL_PER_Q, "designs/M3a: blind pass for each tool run", "M3a blind")
                + both("vllm", QV * TOOL_PER_Q,
                       "PLAN section 4 note: M4's own blind runs, an over-count (the pool is shared)", "M4 blind"),
                None))
    out.append(("E1 (Sol's four settings and patching)", 60,
                [gen("olmo", "vllm", 3000, "prereg/E1 section 6: 3,000 runs"),
                 gen("qwen3-8b-think", "vllm", 3000, "prereg/E1 section 6: 3,000 runs, thinking on"),
                 gen("qwen3-8b-nothink", "vllm", 3000, "prereg/E1 section 6: 3,000 runs, thinking off"),
                 gen("gemma4", "vllm", 3000,
                     "prereg/E1 section 6: 3,000 runs; 4,320 tokens a run is implied by its 9 hours (an assumption)"),
                 fixed(10, "prereg/E1 section 6 states about 10 for patching (HF engine)", "patching")], None))
    out.append(("Phase 4: M1 (DPO pairs, SFT and DPO, one seed a model, validation)", 37,
                both("vllm", QV * PER_Q, F_RUNS + ": validation, one seed, 10 runs a question")
                + [remainder("M1 val")], None))
    out.append(("Phase 4: M3b (training, validation)", 29,
                both("vllm", QV * TOOL_PER_Q, "designs/M3: decision pass on validation; blind runs are the pool's")
                + [remainder("M3b val")], None))
    out.append(("Phase 4: M3c (the K grid, validation)", 45,
                both("hf", QV * PER_Q * 3, "designs/M3 M3c: K in {256, 1024, 4096}, 80 validation questions, 10 runs "
                     "a question (designs/F_runs: M3c has 4/4/2); HF engine"), None))
    out.append(("Phase 4: M2 (GRPO; capped at 150 before its verdict)", 120,
                [fixed(120, "PLAN section 4 states 120; prereg/F section 9 caps it at 150; no run count in the docs",
                       "GRPO training and rollouts")], None))
    out.append(("Phase 5: the baselines on test", 158,
                both("vllm", 3 * QT * PER_Q, F_RUNS + ": B0, B1, B3 on 160 test questions, 10 runs", "B0/B1/B3")
                + [gen("olmo", "vllm", QT * PER_Q, "F_fix-study section 3: B2 is Olmo only", "B2")]
                + both("vllm", QT * TOOL_PER_Q, "designs/F_runs: the blind pool, 8 a question, paid here", "B5")
                + both("hf", QT * PER_Q, "designs/B_baselines: B4 is HF", "B4")
                + both("vllm", QT * B6_PER_Q, "F_fix-study section 4: B6, 12 runs a question", "B6"), None))
    out.append(("Phase 5: the methods that pass", 255,
                both("vllm", 3 * QT * PER_Q, "designs/M1: 3 seeds, 10 runs a question", "M1")
                + [remainder("M1 test", "M1")]
                + both("vllm", QT * PER_Q, "PLAN section 4: M2's seeds 2 and 3 excluded, so 1 seed", "M2")
                + both("vllm", QT * TOOL_PER_Q, "designs/M3 M3a: decision over 8 tool runs; blind is B5's pool", "M3a")
                + both("vllm", 3 * QT * TOOL_PER_Q, "designs/M3 M3b: 3 seeds, decision over 8 tool runs", "M3b")
                + [remainder("M3b test", "M3b")]
                + both("hf", QT * PER_Q, "designs/F_runs: M3c 4/4/2; HF engine; K fixed, no seeds", "M3c")
                + [remainder("M4 test", "M4")],
                {"M1": 86, "M2": 21, "M3a": 25, "M3b": 78, "M3c": 41, "M4": 5}))
    out.append(("v2's E2 (B0 as solver; B1, B3 and the best method)", 115,
                both("vllm", 360 * PER_Q, "prereg/E2 section 8: 360 items x 10 runs, B0 as solver")
                + [remainder("E2")], None))
    return out


def lines(rates=None, tokens=None):
    r = dict(RATES)
    r.update(rates or {})
    t = dict(TOKENS)
    t.update(tokens or {})
    result = []
    for name, planned, comps, planned_parts in _specs():
        parts = {}
        for c in comps:
            if c.get("part"):
                parts[c["part"]] = parts.get(c["part"], 0.0) + hours_of(c, r, t)
        result.append({"line": name, "planned": planned, "components": comps,
                       "hours": sum(hours_of(c, r, t) for c in comps),
                       "planned_parts": planned_parts, "part_hours": parts})
    return result


def per_run_hours(rates=None, tokens=None):
    """{model: vLLM GPU-hours a run}."""
    r, t = {**RATES, **(rates or {})}, {**TOKENS, **(tokens or {})}
    return {m: t[m] / (r[m] * 3600.0) for m in RATES}


def total(rates=None, tokens=None):
    return sum(x["hours"] for x in lines(rates, tokens))


def generation_hours(rates=None, tokens=None, model=None, engine=None):
    """Generation hours only (optionally one model, one engine), over all lines."""
    r = dict(RATES)
    r.update(rates or {})
    t = dict(TOKENS)
    t.update(tokens or {})
    return sum(hours_of(c, r, t) for x in lines(rates, tokens) for c in x["components"]
               if c["kind"] == "gen" and (model is None or c["model"] == model)
               and (engine is None or c["engine"] == engine))


MAX_JOBS, GPU_RUN_MIN = 2, 960            # the QoS class, per user (COMPUTE.md): running jobs, GPUs x minutes left


def end_loss_minutes(rate, tokens, in_flight=64, residual=0.75):
    """An engine's minutes of full-rate work lost when a job ends at its limit with in_flight runs half done: each
    in-flight run has generated about residual x the mean run's tokens (an assumption, until a job measures it)."""
    return in_flight * residual * tokens / rate / 60.0


def shape(gpus, hours, startup_min, work_hours=None, end_min=0.0):
    """One job shape under the QoS class: jobs at once, GPUs at once, the share of a job's GPU-hours lost to its start
    and its end (every GPU waits for the start; end_min of each engine's work is lost at the limit), and, given the
    GPU-hours of work, the GPU-hours lost and the wall hours at full occupancy (no queue wait)."""
    jobs = min(MAX_JOBS, int(GPU_RUN_MIN // (gpus * hours * 60)))
    if jobs < 1:
        return None
    lost = min(1.0, (startup_min + end_min) / (hours * 60))
    out = {"gpus": gpus, "hours": hours, "jobs_at_once": jobs, "gpus_at_once": jobs * gpus,
           "startup_share": lost}
    if work_hours is not None and lost < 1:
        billed = work_hours / (1 - lost)
        out.update({"startup_gpu_hours": round(billed - work_hours, 1),
                    "wall_hours": round(billed / (jobs * gpus), 1)})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", action="append", default=[], metavar="FILE")
    ap.add_argument("--kv", default="auto", choices=["auto", "fp8"])
    ap.add_argument("--rate", action="append", default=[], metavar="MODEL=TOKENS_PER_S")
    ap.add_argument("--tokens", action="append", default=[], metavar="MODEL=TOKENS_A_RUN")
    a = ap.parse_args(argv)
    rates, tokens, chosen = from_bench(a.bench, a.kv)
    for arg, into, cast in ((a.rate, rates, float), (a.tokens, tokens, int)):
        for s in arg:
            m, v = s.split("=")
            if m not in RATES:
                sys.exit("unknown model " + m)
            into[m] = cast(v)
    ls = lines(rates, tokens)
    print(json.dumps({
        "rates": {**RATES, **rates}, "tokens": {**TOKENS, **tokens}, "bench_settings": chosen,
        "hf_rates": HF_RATES,
        "per_run_gpu_hours": {m: round(h, 5) for m, h in per_run_hours(rates, tokens).items()},
        "lines": [{"line": x["line"], "planned": x["planned"], "hours": round(x["hours"], 2),
                   **({"parts": {k: round(v, 2) for k, v in x["part_hours"].items()}} if x["planned_parts"] else {})}
                  for x in ls],
        "total": round(sum(x["hours"] for x in ls), 2),
        "planned_total": 951}, indent=1))


if __name__ == "__main__":
    main()

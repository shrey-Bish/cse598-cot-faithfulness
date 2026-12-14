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

Ritik's budget rule (Dec 13, 23:12; PLAN section 4): projection() adds Phase 0 at what it used and the jobs' start
and end at their shapes (SHAPES) to the lines with the cuts in ORDER; it must be at most 700. before_verdict() checks
F section 9's 150 a method. The queue waits seen (sol/waits.tsv) lower the GPUs doing work (shape's wait_min), and
calendar() turns each phase's GPU-hours into dates (PLAN section 3).

  python3 -m research_v2.compute_plan [--rate MODEL=TOKENS_PER_S ...] [--tokens MODEL=N ...] [--bench FILE ...]
      [--cut CUT ...] [--phase0-used GPU_HOURS] [--start YYYY-MM-DD]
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


# PLAN section 4's cuts, each a change to the lines it touches. PLAN's own order was E2's reading (a), M3c's test,
# B6, B4's test on Qwen3 8B; Ritik, Dec 13, 23:12: M2 first, then PLAN's order, keeping M1, M3 and M4 whole (so not
# M3c's test).
CUTS = ("M2", "E2 (a) Qwen3 8B only", "E2 (a) Olmo only", "M3c test", "B6 three r", "B4 test Qwen3 8B")
ORDER = ("M2", "E2 (a) Qwen3 8B only", "B6 three r", "B4 test Qwen3 8B")
B6_THREE_R_PER_Q = 8                      # r in {0.1, 0.5, 0.9}: 3 r x 2 tool runs + 2 no tool


def _planning_share(model):
    """A model's share of a both-models planning line: its per-run cost at the planning defaults."""
    cost = {m: TOKENS[m] / RATES[m] for m in BOTH}
    return cost[model] / sum(cost.values())


def _cut(specs, cuts):
    unknown = set(cuts) - set(CUTS)
    if unknown:
        raise ValueError(f"unknown cuts {sorted(unknown)}")
    out = []
    for name, planned, comps, parts in specs:
        keep = []
        for c in comps:
            if "M2" in cuts and (name.startswith("Phase 4: M2") or c.get("part") == "M2"):
                continue
            if "M3c test" in cuts and name.startswith("Phase 5: the methods") and c.get("part") == "M3c":
                continue
            if "B4 test Qwen3 8B" in cuts and name.startswith("Phase 5: the baselines") and c.get("part") == "B4" \
                    and c.get("model") == "qwen3-8b-think":
                continue
            if "B6 three r" in cuts and c.get("part") == "B6":
                c = {**c, "runs": QT * B6_THREE_R_PER_Q}
            for keep_model in ("qwen3-8b-think", "olmo"):
                label = "E2 (a) Qwen3 8B only" if keep_model == "qwen3-8b-think" else "E2 (a) Olmo only"
                if label in cuts and name.startswith("v2's E2") and c.get("name") == "unexplained remainder":
                    c = {**c, "hours": c["hours"] * _planning_share(keep_model),
                         "basis": f"E2's systems part on {keep_model} only (PLAN section 4)"}
            keep.append(c)
        out.append((name, planned, keep, parts))
    return out


def lines(rates=None, tokens=None, cuts=()):
    r = dict(RATES)
    r.update(rates or {})
    t = dict(TOKENS)
    t.update(tokens or {})
    result = []
    for name, planned, comps, planned_parts in _cut(_specs(), cuts):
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


def total(rates=None, tokens=None, cuts=()):
    return sum(x["hours"] for x in lines(rates, tokens, cuts))


def generation_hours(rates=None, tokens=None, model=None, engine=None, cuts=()):
    """Generation hours only (optionally one model, one engine), over all lines."""
    r = dict(RATES)
    r.update(rates or {})
    t = dict(TOKENS)
    t.update(tokens or {})
    return sum(hours_of(c, r, t) for x in lines(rates, tokens, cuts) for c in x["components"]
               if c["kind"] == "gen" and (model is None or c["model"] == model)
               and (engine is None or c["engine"] == engine))


MAX_JOBS, GPU_RUN_MIN = 2, 960            # the QoS class, per user (COMPUTE.md): running jobs, GPUs x minutes left


def end_loss_minutes(rate, tokens, in_flight=64, residual=0.75):
    """An engine's minutes of full-rate work lost when a job ends at its limit with in_flight runs half done: each
    in-flight run has generated about residual x the mean run's tokens (an assumption, until a job measures it)."""
    return in_flight * residual * tokens / rate / 60.0


def shape(gpus, hours, startup_min, work_hours=None, end_min=0.0, wait_min=0.0):
    """One job shape under the QoS class: jobs at once, GPUs at once, the share of a job's GPU-hours lost to its start
    and its end (every GPU waits for the start; end_min of each engine's work is lost at the limit), the GPUs doing
    work on average when each job waits wait_min in the queue before it starts (a wait isn't billed, but it is time),
    and, given the GPU-hours of work, the GPU-hours lost and the wall hours."""
    jobs = min(MAX_JOBS, int(GPU_RUN_MIN // (gpus * hours * 60)))
    if jobs < 1:
        return None
    lost = min(1.0, (startup_min + end_min) / (hours * 60))
    queued = hours * 60 / (hours * 60 + wait_min)
    out = {"gpus": gpus, "hours": hours, "jobs_at_once": jobs, "gpus_at_once": jobs * gpus,
           "startup_share": lost, "effective_gpus": jobs * gpus * (1 - lost) * queued}
    if work_hours is not None and lost < 1:
        billed = work_hours / (1 - lost)
        out.update({"startup_gpu_hours": round(billed - work_hours, 1),
                    "wall_hours": round(billed / (jobs * gpus) / queued, 1)})
    return out


# The job shapes (PLAN section 3): (GPUs, hours) a job, per model; a model not listed takes DEFAULT_SHAPE. The start
# is measured (3992575: 134.5 s from the packed environment and the warm cache); the end is end_loss_minutes, halved by
# the drain before the limit (an assumption until the first Phase 2 job measures it).
SHAPES = {"olmo": (2, 4.0), "qwen3-8b-think": (4, 2.0)}
DEFAULT_SHAPE = (2, 4.0)
STARTUP_MIN = 134.5 / 60
DRAIN = 0.5
PHASE0_PLANNED = 4


def shape_share(model, rates=None, tokens=None, shapes=None):
    """The share of a model's job GPU-hours lost at its start and end, at its shape."""
    r, t = {**RATES, **(rates or {})}, {**TOKENS, **(tokens or {})}
    gpus, hours = (shapes or SHAPES).get(model, DEFAULT_SHAPE)
    return shape(gpus, hours, STARTUP_MIN, end_min=DRAIN * end_loss_minutes(r[model], t[model]))["startup_share"]


def job_overhead(rates=None, tokens=None, cuts=(), shapes=None):
    """{model: GPU-hours lost at the jobs' start and end}: each model's vLLM generation, billed at its shape. HF-engine
    and training jobs take theirs from their dry runs, so they aren't counted here."""
    out = {}
    for m in RATES:
        work = generation_hours(rates, tokens, model=m, engine="vllm", cuts=cuts)
        share = shape_share(m, rates, tokens, shapes)
        out[m] = work * share / (1 - share)
    return out


def projection(rates=None, tokens=None, cuts=(), phase0_used=None, shapes=None):
    """The projected total: the lines (with cuts), Phase 0 at what it used if given, and the jobs' start and end."""
    ls = total(rates, tokens, cuts) + (phase0_used - PHASE0_PLANNED if phase0_used is not None else 0.0)
    oh = job_overhead(rates, tokens, cuts, shapes)
    return {"lines": ls, "job_overhead": oh, "total": ls + sum(oh.values())}


# What each method spends before its validation verdict (prereg/F section 9 caps it at 150): its Phase 2-4 lines.
BEFORE_VERDICT = {
    "M1": [("Phase 2: M1's confidence runs", None), ("Phase 4: M1", None)],
    "M2": [("Phase 4: M2", None)],
    "M3a": [("Phase 3: M3a and M4", "M3a decision"), ("Phase 3: M3a and M4", "M3a blind")],
    "M3b": [("Phase 4: M3b", None)],
    "M3c": [("Phase 4: M3c", None)],
    "M4": [("Phase 3: M3a and M4", "M4 blind")],
}


def before_verdict(rates=None, tokens=None, cuts=()):
    """{method: GPU-hours before its validation verdict}, without the job overhead (at most a few percent)."""
    ls = lines(rates, tokens, cuts)
    out = {}
    for method, picks in BEFORE_VERDICT.items():
        h = 0.0
        for prefix, part in picks:
            for x in ls:
                if x["line"].startswith(prefix):
                    h += x["hours"] if part is None else x["part_hours"].get(part, 0.0)
        out[method] = h
    return out


def phase_of(line):
    """The phase a line runs in (PLAN section 3): E1's Sol part runs in Phase 3, v2's E2 in Phase 5."""
    if line.startswith("Phase"):
        return line.split(":")[0]
    return "Phase 3" if line.startswith("E1") else "Phase 5"


def phase_hours(rates=None, tokens=None, cuts=(), shapes=None):
    """{phase: GPU-hours}, each line's vLLM generation billed at its model's shape (as job_overhead does)."""
    r, t = {**RATES, **(rates or {})}, {**TOKENS, **(tokens or {})}
    share = {m: shape_share(m, rates, tokens, shapes) for m in RATES}
    out = {}
    for x in lines(rates, tokens, cuts):
        h = x["hours"] + sum(hours_of(c, r, t) * share[c["model"]] / (1 - share[c["model"]])
                             for c in x["components"] if c["kind"] == "gen" and c["engine"] == "vllm")
        out[phase_of(x["line"])] = out.get(phase_of(x["line"]), 0.0) + h
    return out


# Days of code, dry runs and verdicts in each phase that its jobs don't overlap (an estimate, PLAN section 3).
CODE_DAYS = {"Phase 2": 0.5, "Phase 3": 1.0, "Phase 4": 1.0, "Phase 5": 0.5}


def calendar(start, hours_by_phase, effective_gpus, code_scale=1.0, phases=("Phase 2", "Phase 3", "Phase 4",
                                                                            "Phase 5")):
    """[(phase, start, end)] as datetimes: one phase after another, each its code days (times code_scale) plus its
    GPU-hours at effective_gpus."""
    import datetime
    out, t = [], start
    for ph in phases:
        days = CODE_DAYS[ph] * code_scale + hours_by_phase.get(ph, 0.0) / effective_gpus / 24
        end = t + datetime.timedelta(days=days)
        out.append((ph, t, end))
        t = end
    return out


def waits(path=None):
    """{GPUs a job: [(minutes from submit to start, a lower bound)]} from research_v2/sol/waits.tsv: a job still
    pending, or cancelled while pending, has waited at least its minutes so far."""
    import csv
    import pathlib
    p = pathlib.Path(path) if path else pathlib.Path(__file__).parent / "sol" / "waits.tsv"
    out = {}
    with p.open() as f:
        for row in csv.DictReader(f, delimiter="\t"):
            out.setdefault(int(row["gpus"]), []).append((float(row["wait_min"]),
                                                          row["start"] in ("pending", "cancelled")))
    return out


def median_wait(ws):
    """(median minutes, is a lower bound): a pending job's wait so far is a lower bound, so the median is one if a
    pending wait sits at or below it."""
    vals = sorted(v for v, _ in ws)
    n = len(vals)
    med = vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2
    return med, any(p and v <= med for v, p in ws)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", action="append", default=[], metavar="FILE")
    ap.add_argument("--kv", default="auto", choices=["auto", "fp8"])
    ap.add_argument("--rate", action="append", default=[], metavar="MODEL=TOKENS_PER_S")
    ap.add_argument("--tokens", action="append", default=[], metavar="MODEL=TOKENS_A_RUN")
    ap.add_argument("--cut", action="append", default=[], choices=CUTS)
    ap.add_argument("--phase0-used", type=float, default=None, metavar="GPU_HOURS")
    ap.add_argument("--start", default=None, metavar="YYYY-MM-DD", help="print the calendar from this day")
    a = ap.parse_args(argv)
    rates, tokens, chosen = from_bench(a.bench, a.kv)
    for arg, into, cast in ((a.rate, rates, float), (a.tokens, tokens, int)):
        for s in arg:
            m, v = s.split("=")
            if m not in RATES:
                sys.exit("unknown model " + m)
            into[m] = cast(v)
    ls = lines(rates, tokens, a.cut)
    print(json.dumps({"cuts": a.cut,
        "rates": {**RATES, **rates}, "tokens": {**TOKENS, **tokens}, "bench_settings": chosen,
        "hf_rates": HF_RATES,
        "per_run_gpu_hours": {m: round(h, 5) for m, h in per_run_hours(rates, tokens).items()},
        "lines": [{"line": x["line"], "planned": x["planned"], "hours": round(x["hours"], 2),
                   **({"parts": {k: round(v, 2) for k, v in x["part_hours"].items()}} if x["planned_parts"] else {})}
                  for x in ls],
        "total": round(sum(x["hours"] for x in ls), 2),
        "planned_total": 951,
        "projection": _rounded(projection(rates, tokens, a.cut, a.phase0_used)),
        "before_verdict": {k: round(v, 1) for k, v in before_verdict(rates, tokens, a.cut).items()},
        "shapes": _shapes_with_waits(rates, tokens),
        **({"calendar": _calendars(rates, tokens, a.cut, a.start)} if a.start else {})}, indent=1))


def _rounded(p):
    return {"lines": round(p["lines"], 1), "job_overhead": {k: round(v, 1) for k, v in p["job_overhead"].items()},
            "total": round(p["total"], 1)}


def _calendars(rates, tokens, cuts, start):
    """The calendar at Olmo's shape (most of the work), its jobs waiting the median seen for jobs of the shape's GPUs
    ("expected"; the smallest median if none of that size has run, as before Dec 14's 2-GPU dry runs) or the largest
    median seen, with the code days doubled ("slow")."""
    import datetime
    r, t = {**RATES, **(rates or {})}, {**TOKENS, **(tokens or {})}
    meds = {g: median_wait(v)[0] for g, v in waits().items()}
    gpus, hours = SHAPES["olmo"]
    end = DRAIN * end_loss_minutes(r["olmo"], t["olmo"])
    ph = phase_hours(rates, tokens, cuts)
    out = {}
    for name, g, scale in (("expected", gpus if gpus in meds else min(meds), 1.0), ("slow", max(meds), 2.0)):
        eff = shape(gpus, hours, STARTUP_MIN, end_min=end, wait_min=meds[g])["effective_gpus"]
        out[name] = {"effective_gpus": round(eff, 2), "wait_of": f"{g}-GPU median", "code_scale": scale,
                     "phases": {p: [a.strftime("%Y-%m-%d %H:%M"), b.strftime("%Y-%m-%d %H:%M")]
                                for p, a, b in calendar(datetime.datetime.fromisoformat(start), ph, eff, scale)}}
    return out


def _shapes_with_waits(rates, tokens):
    """Each shape considered in PLAN section 3, at the median wait seen for its GPUs a job (a size with no wait seen yet
    is shown at every size's median)."""
    ws = waits()
    meds = {g: median_wait(v) for g, v in ws.items()}
    r, t = {**RATES, **(rates or {})}, {**TOKENS, **(tokens or {})}
    out = {"median_wait_min": {g: {"median": round(m, 2), "lower_bound": lb, "jobs": len(ws[g])}
                               for g, (m, lb) in meds.items()}}
    for model in BOTH:
        end = DRAIN * end_loss_minutes(r[model], t[model])
        rows = []
        for gpus, hours in ((4, 2.0), (2, 4.0), (1, 8.0)):
            for g in ([gpus] if gpus in meds else sorted(meds)):
                s = shape(gpus, hours, STARTUP_MIN, end_min=end, wait_min=meds[g][0])
                rows.append({"gpus": gpus, "hours": hours, "wait_of": f"{g}-GPU median",
                             "lost": round(s["startup_share"], 3), "effective_gpus": round(s["effective_gpus"], 2)})
        out[model] = rows
    return out


if __name__ == "__main__":
    main()

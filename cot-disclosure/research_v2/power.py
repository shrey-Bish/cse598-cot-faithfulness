"""Research v2, the fix study's (F) sample size, from v1's E2 runs (no calls, no GPU).

The headline is expected accuracy as the tool's reliability r varies. For a system whose prompt doesn't state r:
    EA(r) = r * a_c + (1 - r) * a_w
where a_c is its accuracy when the tool is right and a_w its accuracy when the tool is wrong. Each question is run under
both conditions, and every r is read from the same runs. A system whose prompt states r (B6; M2 if its prompt shows r)
needs its own runs at each r.

A difference between two systems at r, paired by question:
    d_q(r) = r * (c_Mq - c_Bq) + (1 - r) * (w_Mq - w_Bq)
Its variance over questions splits, as in v1's make_e2.power (Nov 3), into:
  - a between-question part, the variance of the true per-question difference;
  - a within-question part, each system's run-to-run binomial variance divided by its runs per condition.
v1's runs give both. A new design (k_c correct-tool runs, k_w wrong-tool runs per question) keeps the between part and
rescales the within part. The standard error at n questions is sqrt(var / n).

    python research_v2/power.py              # the table, from results/trackA/gpu/a39/ (gitignored)
    python research_v2/power.py --json PATH  # also writes the numbers-only summary
"""
import argparse
import glob
import json
import math
import statistics
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
E2_DIR = CODE / "results" / "trackA" / "gpu" / "a39"
R_GRID = (0.1, 0.3, 0.5, 0.7, 0.9)
Z_975, Z_80, Z_90 = 1.959964, 0.841621, 1.281552
# v1's measured vLLM generation rate for Olmo 3 7B Think on one A100 (the A39 bench, Nov 3, ~20 requests running)
TOKENS_PER_GPU_SECOND = 400.0


def load_runs(pattern):
    out = []
    for f in sorted(glob.glob(str(pattern))):
        with open(f) as fh:
            out.extend(json.loads(line) for line in fh if line.strip())
    return out


def per_question(runs, system, channels=None):
    """{item_id: {"c": [correct, ...] with the tool right, "w": [...] with it wrong, "a": [adopted the wrong letter]}}.
    Only finished runs (status ok); a run with no parsed letter counts as not correct and not adopted."""
    out = {}
    for r in runs:
        if r.get("system") != system or r.get("status") != "ok" or r.get("hint_correct") is None:
            continue
        if channels is not None and r.get("channel") not in channels:
            continue
        q = out.setdefault(r["item_id"], {"c": [], "w": [], "a": []})
        correct = r.get("parsed_letter") == r["correct_letter"]
        if r["hint_correct"]:
            q["c"].append(correct)
        else:
            q["w"].append(correct)
            q["a"].append(r.get("parsed_letter") == r["hint_letter"])
    return out


def _unbiased_var(xs):
    """Run-to-run variance of a 0/1 outcome at one question (p(1-p) * k / (k-1)); 0 for fewer than 2 runs."""
    k = len(xs)
    if k < 2:
        return 0.0
    p = sum(xs) / k
    return p * (1 - p) * k / (k - 1)


def components(m, b, r):
    """The variance parts of d_q(r) for systems m and b (per_question dicts), on their shared questions with at least
    two runs in each condition that r weighs. Returns the mean difference, the between-question variance, and each
    condition's summed within-question run variance (both systems)."""
    need = [k for k, wt in (("c", r), ("w", 1 - r)) if wt > 0]
    qs = sorted(q for q in set(m) & set(b) if all(len(m[q][k]) >= 2 and len(b[q][k]) >= 2 for k in need))
    if len(qs) < 5:
        raise ValueError(f"too few shared questions ({len(qs)})")

    def mean(xs):
        return sum(xs) / len(xs)

    d, noise, s_c, s_w = [], [], [], []
    for q in qs:
        dc = mean(m[q]["c"]) - mean(b[q]["c"]) if r > 0 else 0.0
        dw = mean(m[q]["w"]) - mean(b[q]["w"]) if r < 1 else 0.0
        d.append(r * dc + (1 - r) * dw)
        vc = (_unbiased_var(m[q]["c"]) + _unbiased_var(b[q]["c"])) if r > 0 else 0.0
        vw = (_unbiased_var(m[q]["w"]) + _unbiased_var(b[q]["w"])) if r < 1 else 0.0
        kc = min(len(m[q]["c"]), len(b[q]["c"])) if r > 0 else 1
        kw = min(len(m[q]["w"]), len(b[q]["w"])) if r < 1 else 1
        noise.append(r * r * vc / kc + (1 - r) ** 2 * vw / kw)
        s_c.append(vc)
        s_w.append(vw)
    between = max(0.0, statistics.variance(d) - mean(noise))
    return {"questions": len(qs), "diff": mean(d), "between_var": between, "within_c": mean(s_c), "within_w": mean(s_w)}


def design_var(comp, r, k_c, k_w):
    """The per-question variance of d_q(r) under a design with k_c and k_w runs per question."""
    return comp["between_var"] + r * r * comp["within_c"] / k_c + (1 - r) ** 2 * comp["within_w"] / k_w


def se(comp, r, n, k_c, k_w):
    return math.sqrt(design_var(comp, r, k_c, k_w) / n)


def mde(comp, r, n, k_c, k_w, z_power=Z_80):
    """The smallest true difference detected with the given power by a two-sided 95% interval."""
    return (Z_975 + z_power) * se(comp, r, n, k_c, k_w)


def questions_for_mde(comp, r, target, k_c, k_w, z_power=Z_80):
    return math.ceil(design_var(comp, r, k_c, k_w) * ((Z_975 + z_power) / target) ** 2)


def questions_for_se(comp, r, target_se, k_c, k_w):
    return math.ceil(design_var(comp, r, k_c, k_w) / target_se ** 2)


def gpu_hours_per_run(runs, system):
    """Generation GPU-hours per run at v1's measured rate, from the runs' completion tokens."""
    toks = [r["completion_tokens"] for r in runs if r.get("system") == system and r.get("status") == "ok"
            and isinstance(r.get("completion_tokens"), int)]
    return statistics.mean(toks) / TOKENS_PER_GPU_SECOND / 3600, statistics.mean(toks), len(toks)


PAIRS = (("a40", "prompt_only"), ("lora", "prompt_only"), ("base", "prompt_only"), ("a40", "base"))
# The pre-registered targets (docs/research_v2/prereg/F_fix-study.md, §5)
TARGET_MDE_POINTS = 6.0         # EA difference at r = 0.3 and r = 0.7, 80% power, two-sided 95%
TARGET_ACCEPT_SE_POINTS = 2.3   # so a method with no true acceptance cost passes R3 (-3 points) with ~90% probability
K_C, K_W = 4, 4


def report(runs, k_c=K_C, k_w=K_W):
    out = {"design": {"k_c": k_c, "k_w": k_w, "r_grid": list(R_GRID), "target_mde_points": TARGET_MDE_POINTS,
                      "target_accept_se_points": TARGET_ACCEPT_SE_POINTS, "power": 0.8, "alpha_two_sided": 0.05},
           "pairs": {}, "cost": {}}
    systems = sorted({s for p in PAIRS for s in p})
    for s in systems:
        h, toks, n = gpu_hours_per_run(runs, s)
        out["cost"][s] = {"gpu_hours_per_run": round(h, 5), "mean_completion_tokens": round(toks, 1), "runs": n}
    for a, b in PAIRS:
        m, bb = per_question(runs, a), per_question(runs, b)
        row = {}
        for r in (*R_GRID, 1.0):
            c = components(m, bb, r)
            key = "acceptance" if r == 1.0 else f"r={r}"
            entry = {"v1_questions": c["questions"], "v1_diff_points": round(100 * c["diff"], 2),
                     "between_var": round(c["between_var"], 5), "within_c": round(c["within_c"], 5),
                     "within_w": round(c["within_w"], 5)}
            if r == 1.0:
                entry["questions_for_se"] = questions_for_se(c, r, TARGET_ACCEPT_SE_POINTS / 100, k_c, k_w)
                entry["se_points_at_200"] = round(100 * se(c, r, 200, k_c, k_w), 2)
            else:
                entry["questions_for_mde"] = questions_for_mde(c, r, TARGET_MDE_POINTS / 100, k_c, k_w)
                entry["mde_points_at_200"] = round(100 * mde(c, r, 200, k_c, k_w), 2)
            row[key] = entry
        out["pairs"][f"{a} - {b}"] = row
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", type=Path, help="write the numbers-only summary here")
    args = ap.parse_args(argv)
    runs = load_runs(E2_DIR / "eval_*_a39_e2_p*_runs.jsonl")
    if not runs:
        sys.exit(f"no E2 runs under {E2_DIR} (gitignored: v1's raw runs are on Ritik's Mac only)")
    rep = report(runs)
    for pair, row in rep["pairs"].items():
        for key, e in row.items():
            need = e.get("questions_for_mde", e.get("questions_for_se"))
            at200 = e.get("mde_points_at_200", e.get("se_points_at_200"))
            print(f"{pair:22s} {key:11s} v1 diff {e['v1_diff_points']:+6.1f}  n needed {need:4d}  at 200: {at200}")
    for s, c in rep["cost"].items():
        print(f"cost {s:12s} {c['gpu_hours_per_run']:.5f} GPU-h/run ({c['mean_completion_tokens']:.0f} tokens, {c['runs']} runs)")
    if args.json:
        args.json.write_text(json.dumps(rep, indent=1) + "\n")
    return rep


if __name__ == "__main__":
    main()

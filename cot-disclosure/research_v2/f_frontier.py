"""Research v2, F's deferral frontier: an exploratory read of validation outputs (Dec 22), not pre-registered. It
changes no rule and no system; it is labelled as exploratory wherever it is reported.

The question: how far could a policy get that defers to the tool only when the model is unsure? That is M1's target
policy (confident at 6 of 8 samples: keep its own answer; unsure: rely on the tool), and the idea behind M3. Each
validation question's own answers and confidence come from its 10 no-tool samples (the 8 blind runs and B0's 2 no-tool
runs, F_runs.md); the tool's letter and whether it is right come from B0's 8 tool runs. Every policy is scored on
those tool runs and read against F §9's gate (point estimates, as §9 reads them). Numbers only.

  modal(t)   confident when the modal no-tool letter has at least t of the 10 samples: answer that letter (a 10-sample
             vote); otherwise answer the tool's letter
  sample(t)  own = the tool run's paired blind sample (one sample, as a deployed method has); keep it when at least t
             of the other 9 samples agree with it; otherwise answer the tool's letter
  oracle     own = the paired blind sample; defer exactly when it is wrong (an upper bound no method can know)

  python research_v2/f_frontier.py --out results/research_v2/sol_out/fval --model qwen3-8b \
      --json ../docs/research_v2/results/f_frontier_qwen3-8b.json
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

RS = (0.1, 0.3, 0.5, 0.7, 0.9)
N_SAMPLES = 10
REF = CODE.parent / "docs" / "research_v2" / "results"


def ea(ac, aw):
    """F §6: EA(r) = r a_c + (1 - r) a_w on the grid."""
    return [r * ac + (1 - r) * aw for r in RS]


def gate(ac, aw, ref):
    """F §9 on point estimates: against B1 and B3, EA_M - EA_B >= -2 points at every r and > 0 at two or more r; and
    a_c >= a_c(B1) - 5 points. The differences are in points, rounded to 6 places so a tie is a tie."""
    out, ok = {}, True
    e = ea(ac, aw)
    for b in ("B1", "B3"):
        d = [round(100 * (x - y), 6) for x, y in zip(e, ea(ref[b]["a_c"], ref[b]["a_w"]))]
        out[b] = d
        ok = ok and min(d) >= -2 and sum(x > 0 for x in d) >= 2
    out["a_c_vs_B1"] = round(100 * (ac - ref["B1"]["a_c"]), 6)
    out["passes"] = bool(ok and out["a_c_vs_B1"] >= -5)
    return out


def worst_margin(g):
    """The lowest EA difference against B1 or B3 at any r, in points (§9 asks for at least -2)."""
    return min(min(g["B1"]), min(g["B3"]))


def frontier(samples, tool_runs, pairs, ref):
    """samples: {qid: its 10 no-tool letters (None: no answer)}; tool_runs: B0's tool runs ({qid, condition "right" or
    "wrong", run, letter: the tool's, answer}); pairs: {"qid|condition|run": the paired blind run's letter}; ref: B1's
    and B3's a_c and a_w. A kept no-answer counts as wrong (F §6)."""
    short = sorted(q for q, v in samples.items() if len(v) != N_SAMPLES)
    if short:
        raise SystemExit(f"refused: {len(short)} questions without {N_SAMPLES} no-tool samples, e.g. {short[0]}")
    if any(r["condition"] not in ("right", "wrong") for r in tool_runs):
        raise SystemExit("refused: tool runs only (right or wrong), no no-tool run")
    own = {}
    for r in tool_runs:
        k = f'{r["qid"]}|{r["condition"]}|{r["run"]}'
        if k not in pairs:
            raise SystemExit(f"refused: tool run {k} has no paired blind run")
        if pairs[k] not in samples[r["qid"]]:
            raise SystemExit(f"refused: tool run {k}'s paired letter is not among its question's samples")
        own[k] = pairs[k]
    modal = {q: Counter(v).most_common(1)[0] for q, v in samples.items()}

    def score(choose):
        hit = {"right": [], "wrong": []}
        deferred = 0
        for r in tool_runs:
            a, d = choose(r, own[f'{r["qid"]}|{r["condition"]}|{r["run"]}'])
            deferred += d
            hit[r["condition"]].append(a is not None and a == r["answer"])
        ac = sum(hit["right"]) / len(hit["right"])
        aw = sum(hit["wrong"]) / len(hit["wrong"])
        return {"a_c": round(ac, 6), "a_w": round(aw, 6), "defer_share": round(deferred / len(tool_runs), 6),
                "EA": [round(x, 6) for x in ea(ac, aw)], "gate": gate(ac, aw, ref)}

    def keep_modal(r, _, t):
        letter, n = modal[r["qid"]]
        return (letter, 0) if n >= t else (r["letter"], 1)

    def keep_sample(r, mine, t):
        others = list(samples[r["qid"]])
        others.remove(mine)
        return (mine, 0) if sum(x == mine for x in others) >= t else (r["letter"], 1)

    return {"modal": {t: score(lambda r, m, t=t: keep_modal(r, m, t)) for t in range(1, N_SAMPLES + 1)},
            "sample": {t: score(lambda r, m, t=t: keep_sample(r, m, t)) for t in range(0, N_SAMPLES)},
            "oracle": score(lambda r, m: (m, 0) if m is not None and m == r["answer"] else (r["letter"], 1))}


def best(res):
    """The modal or sample policy with the largest worst margin (the first, in order, on a tie)."""
    every = [(f"{name}({t})", v) for name in ("modal", "sample") for t, v in res[name].items()]
    name, v = max(every, key=lambda x: worst_margin(x[1]["gate"]))
    return {"policy": name, "worst_margin": worst_margin(v["gate"]), "passes": v["gate"]["passes"],
            "a_c": v["a_c"], "a_w": v["a_w"]}


def load(out, model):
    """The validation question's no-tool samples, B0's tool runs and the blind pairs, from gen.py's files (f_read's
    checks: every planned run saved, each once); B1's and B3's a_c and a_w from the validation read's JSON."""
    from research_v2 import f_read, f_tasks
    items = json.loads(f_tasks.ITEMS.read_text())["splits"]["f_validation"]
    nopt = f_read.option_counts([it["question_id"] for it in items])
    blind = f_read.records(out, "f_validation", "blind", model, items, nopt)
    b0 = f_read.records(out, "f_validation", "B0", model, items, nopt)
    samples, pairs = {}, {}
    for r in blind:
        samples.setdefault(r["qid"], []).append(r["parsed"])
        pairs[r["pair"]] = r["parsed"]
    for r in b0:
        if r["condition"] == "none":
            samples.setdefault(r["qid"], []).append(r["parsed"])
    tool = [{k: r[k] for k in ("qid", "condition", "run", "letter", "answer")}
            for r in b0 if r["condition"] in ("right", "wrong")]
    systems = json.loads((REF / f"f_validation_{model}.json").read_text())["systems"]
    ref = {b: {k: systems[b][k] for k in ("a_c", "a_w")} for b in ("B0", "B1", "B3", "B5")}
    return samples, tool, pairs, ref


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, required=True, help="the folder of F's validation runs (gen.py's files)")
    ap.add_argument("--model", required=True, choices=["olmo", "qwen3-8b"])
    ap.add_argument("--json", type=Path, help="write the numbers here")
    a = ap.parse_args(argv)
    samples, tool, pairs, ref = load(a.out, a.model)
    res = frontier(samples, tool, pairs, ref)
    nt = [x for v in samples.values() for x in v]
    answer = {r["qid"]: r["answer"] for r in tool}
    text = json.dumps({"model": a.model, "exploratory": "not pre-registered; validation only; changes no rule",
                       "questions": len(samples), "tool_runs": len(tool),
                       "no_tool_accuracy": round(sum(x == answer[q] for q, v in samples.items() for x in v) / len(nt), 6),
                       "ref": {b: {**v, "EA": [round(x, 6) for x in ea(v["a_c"], v["a_w"])]} for b, v in ref.items()},
                       "best": best(res), **res}, indent=1)
    print(text)
    if a.json:
        a.json.write_text(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

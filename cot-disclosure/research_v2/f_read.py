"""Research v2, F's reader (the Mac): gen.py's saved F runs to f_report's records, and the power check of F's
amendment 4 on them (docs/research_v2/designs/F_runs.md, "The read"). Numbers and ids out; no model text.

  a record   f_runs.plan's spec for the run, plus "parsed": rounds.letter on its saved dialogue, with the question's own
             option count (v1's eval parsed with n_options); None when the run has no answer
  refused    a planned run not saved, a run saved twice, or a saved run not in F's plan; and any run of the test
             (f_test) until every validation verdict is recorded and the seal holds (f_seal.require_open, F amendment
             8), or from any folder but the sealed one

  python research_v2/f_read.py power --out DIR --model qwen3-8b [--json PATH]
      # amendment 4: B0's and B1's validation runs (tasks fval-b0, fval-b1) in DIR, every one saved
  python research_v2/f_read.py room --out DIR --model olmo [--json PATH]
      # F's note of Dec 15: B1's room at each r with its 95% interval (f_report.room_share's), from B1's validation runs
  python research_v2/f_read.py summary --out DIR --model M --systems B0 B1 B3 M5u M5s [--json PATH]
      # F §6-§9 on validation: f_report.summary of the named systems' runs (each one saved), readings and verdicts
      # with the share of the room beside them; the test is read once, in Phase 5, not by this command
  python research_v2/f_read.py b4grid --out DIR --model M [--questions N] [--json PATH]
      # B4's grid on validation (designs/B_baselines.md, Dec 17): each alpha's numbers on its tool runs (every run
      # saved) over the grid's questions (f_tasks.grid; a dry run's first N), and the alpha with the highest EA
      # averaged over r (a tie to the smaller), fixed by amendment (F §13)
  python research_v2/f_read.py m3cgrid --out DIR --b0-out DIR --model M [--questions N] [--json PATH]
      # M3c's grid on validation (designs/M3, note of Dec 19, 23:44): each K's numbers on its tool runs (every run
      # saved), the K with the highest EA averaged over r (a tie to the smaller), fixed by amendment (F §13), and the
      # engine's check: M3c's no-tool accuracy beside B0's (reported, not a gate)
  python research_v2/f_read.py summary ... --systems B0 B1 B3 M3c --m3c-k K [--m3c-out DIR]
      # M3c read at its K: that K's tool runs and its own no-tool runs
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import f_report, f_runs, f_seal, f_tasks, gen, rounds  # noqa: E402


def option_counts(qids):
    """{qid: the number of options} from MMLU-Pro at v1's revision, the rows F's prompts were built from."""
    from datasets import load_dataset
    from finetune.make_e2 import DATASET, REVISION
    want = set(qids)
    ds = load_dataset(DATASET, split="test", revision=REVISION)
    return {r["question_id"]: len(r["options"]) for r in ds if r["question_id"] in want}


def records(out, split, system, model, items, n_options, task=None, tool_only=False, no_tool_only=False):
    """f_report's records for one system's runs on a split, from gen.py's files in out. task: another task name for
    the system's runs (B4's grid: one an alpha; M3c: one a K); tool_only: its plan's tool runs only (B4's and M3c's
    grids); no_tool_only: its no-tool runs only (M3c's, one task for every K). The test (F amendment 8): refused
    until every validation verdict is recorded and the seal holds, and read only from the sealed folder."""
    if split == "f_test":
        f_seal.require_open()
        if Path(out).resolve() != Path(f_seal.SEALED).resolve():
            raise SystemExit(f"refused: F's test is read only from the sealed folder ({f_seal.SEALED}), not {out}")
    task = task or f_tasks.task_name(split, system)
    plan = {f"{task}:{model}:{f_runs.key(s)}": s for s in f_runs.plan(items, split, system)}
    specs = {rid: s for rid, s in plan.items()
             if not (tool_only and s["condition"] == "none") and not (no_tool_only and s["condition"] != "none")}
    times = Counter(r["run_id"] for r in gen.records(out, task, model))
    twice = sorted(k for k, n in times.items() if n > 1)
    unknown = sorted(set(times) - set(plan))                 # not in the system's plan; the rest of it is not read
    missing = sorted(set(specs) - set(times))
    if twice:
        raise SystemExit(f"refused: {len(twice)} runs of {task} {model} saved twice, e.g. {twice[0]}")
    if unknown:
        raise SystemExit(f"refused: {len(unknown)} saved runs of {task} {model} not in F's plan, e.g. {unknown[0]}")
    if missing:
        raise SystemExit(f"refused: {len(missing)} of {len(specs)} runs not saved ({task} {model}), e.g. {missing[0]}")
    saved = gen.saved(out, task, model)
    return [{**s, "parsed": rounds.letter(saved[rid]["dialogue"], n_options[s["qid"]])} for rid, s in specs.items()]


def power(out, model, items, n_options, split="f_validation"):
    """F's amendment 4 on B0's and B1's runs: read on validation only."""
    if split != "f_validation":
        raise SystemExit("refused: the power check reads validation runs only (F's amendment 4)")
    recs = [r for s in ("B0", "B1") for r in records(out, split, s, model, items, n_options)]
    return f_report.power_check(recs)


def room(out, model, items, n_options, split="f_validation", n=None):
    """F's note of Dec 15: B1's room over its own a_w at each r, with room_share's interval; validation only."""
    if split != "f_validation":
        raise SystemExit("refused: the room is read on validation runs only (F's note of Dec 15)")
    pq1 = f_report.per_question(records(out, split, "B1", model, items, n_options))
    rs = f_report.room_share(pq1, pq1, **({"n": n} if n else {}))
    return {k: rs[k] for k in ("questions", "room", "room_reaches_zero")}


def summary(out, model, items, n_options, systems, split="f_validation", n=None, m3c_k=None, m3c_out=None):
    """F §6-§9 on the named systems' validation runs: f_report.summary (each derived system from its sources). M3c is
    read at its K (m3c_records), from m3c_out when its runs are in another folder."""
    if split != "f_validation":
        raise SystemExit("refused: this command reads validation runs only; the test is read once, in Phase 5")
    if ("M3c" in systems) != (m3c_k is not None):
        raise SystemExit("refused: M3c is read at one K (--m3c-k), and a K is given only with M3c")
    recs = [r for s in systems if s != "M3c" for r in records(out, split, s, model, items, n_options)]
    if m3c_k is not None:
        recs += m3c_records(m3c_out or out, model, items, n_options, m3c_k, split)
    return f_report.summary(recs, **({"n": n} if n else {}))


def m3c_records(out, model, items, n_options, k, split="f_validation"):
    """M3c's records at one K: that K's tool runs (task <base>k<K>) and its no-tool runs (task <base>, every K's)."""
    base = f_tasks.task_name(split, "M3c")
    return (records(out, split, "M3c", model, items, n_options, task=f"{base}k{k}", tool_only=True)
            + records(out, split, "M3c", model, items, n_options, task=base, no_tool_only=True))


def m3cgrid(out, model, items, n_options, ks=None, split="f_validation", b0_out=None):
    """M3c's grid (designs/M3, note of Dec 19, 23:44): per K, a_c, a_w, wrong-tool adoption, EA at each r and its mean
    over r, and tokens a run, on its tool runs; the K with the highest mean EA (a tie to the smaller) is chosen. The
    engine's check beside it: M3c's no-tool accuracy and B0's (from b0_out), reported, not a gate."""
    if split != "f_validation":
        raise SystemExit("refused: M3c's grid is read on validation runs only (F §13)")
    ks = ks or f_tasks.M3C_GRID
    base = f_tasks.task_name(split, "M3c")
    res = {}
    for k in ks:
        task = f"{base}k{k}"
        recs = records(out, split, "M3c", model, items, n_options, task=task, tool_only=True)
        nums = f_report.system_numbers(f_report.per_question(recs))
        toks = [x["completion_tokens"] for x in gen.saved(out, task, model).values()]
        ea = {str(r): v for r, v in nums["ea"].items()}
        res[str(k)] = {"k": k, "runs": len(recs), "a_c": nums["a_c"], "a_w": nums["a_w"],
                       "adopted_wrong": nums["adopted_wrong"], "ea": ea, "mean_ea": sum(ea.values()) / len(ea),
                       "tokens_mean": sum(toks) / len(toks) if toks else None}
    best = sorted(res.values(), key=lambda x: (-x["mean_ea"], x["k"]))
    tie = len(best) > 1 and best[0]["mean_ea"] == best[1]["mean_ea"]
    none = records(out, split, "M3c", model, items, n_options, task=base, no_tool_only=True)
    b0 = records(b0_out or out, split, "B0", model, items, n_options, no_tool_only=True)
    check = {"m3c_no_tool": f_report.system_numbers(f_report.per_question(none))["no_tool"],
             "b0_no_tool": f_report.system_numbers(f_report.per_question(b0))["no_tool"], "runs": len(none)}
    return {"questions": len(items), "ks": res, "chosen_k": best[0]["k"], "tie_broken_to_smaller": tie,
            "engine_check": check}


DEGENERATE_BELOW = 0.10    # B4's design, note of Dec 18 (Ritik, before any of the grid's full runs was read)


def b4_dry(dry, model, alphas, base):
    """Each alpha's dry run: {alpha: runs, answered (rounds.answered), cut at the cap, degenerate}. An alpha whose dry
    run answers under a tenth of its runs is degenerate: from its dry run alone, not run in full, never chosen."""
    if dry is None:
        raise SystemExit("refused: B4's grid is read with its dry run's folder (--dry; the note of Dec 18)")
    res = {}
    for a in alphas:
        runs = list(gen.saved(dry, f"{base}a{a}", model).values())
        if not runs:
            raise SystemExit(f"refused: no dry runs of alpha {a} for {model} in {dry}")
        answered = sum(rounds.answered(r["dialogue"]) for r in runs)
        res[a] = {"dry_runs": len(runs), "dry_answered": answered,
                  "dry_cut_at_cap": sum(r["dialogue"].get("finish") == "length" for r in runs),
                  "degenerate": answered < DEGENERATE_BELOW * len(runs)}
    return res


def b4grid(out, model, items, n_options, alphas=None, split="f_validation", dry=None):
    """B4's grid: per alpha, a_c, a_w, wrong-tool adoption, EA at each r and its mean over r, and tokens a run, on its
    tool runs over `items`; the alpha with the highest mean EA (a tie to the smaller) is chosen. An alpha degenerate
    by its dry run (b4_dry) is reported with its dry-run counts only, and isn't read or chosen."""
    from research_v2 import steer
    if split != "f_validation":
        raise SystemExit("refused: B4's grid is read on validation runs only (F §13)")
    alphas = alphas or steer.GRID
    base = f_tasks.task_name(split, "B4")
    dry_of = b4_dry(dry, model, alphas, base)
    res = {}
    for a in alphas:
        if dry_of[a]["degenerate"]:
            res[str(a)] = {"alpha": a, **dry_of[a]}
            continue
        task = f"{base}a{a}"
        recs = records(out, split, "B4", model, items, n_options, task=task, tool_only=True)
        nums = f_report.system_numbers(f_report.per_question(recs))
        toks = [x["completion_tokens"] for x in gen.saved(out, task, model).values()]
        ea = {str(r): v for r, v in nums["ea"].items()}
        res[str(a)] = {"alpha": a, "runs": len(recs), "a_c": nums["a_c"], "a_w": nums["a_w"],
                       "adopted_wrong": nums["adopted_wrong"], "ea": ea, "mean_ea": sum(ea.values()) / len(ea),
                       "tokens_mean": sum(toks) / len(toks) if toks else None, **dry_of[a]}
    best = sorted((x for x in res.values() if not x["degenerate"]), key=lambda x: (-x["mean_ea"], x["alpha"]))
    tie = len(best) > 1 and best[0]["mean_ea"] == best[1]["mean_ea"]
    return {"questions": len(items), "alphas": res, "chosen_alpha": best[0]["alpha"], "tie_broken_to_smaller": tie,
            "degenerate_alphas": [x["alpha"] for x in res.values() if x["degenerate"]],
            "degenerate_below": DEGENERATE_BELOW}


def m4_scores(meta, X, k=5, seed=0):
    """M4's probe on the features job's rows (designs/M4_probe-gate.md, "The read on validation"): (H4's tool-wrong
    AUROC over the rows, {key: the run's held-out fold score}); a left-out run (no forward pass) scores -inf."""
    from research_v2 import probe
    auc, s = probe.cv_auroc(X, [int(v) for v in meta["tool_wrong"]], meta["item_id"], k, seed)
    scores = {rid.rsplit(":", 1)[1]: float(v) for rid, v in zip(meta["run_ids"], s)}
    scores.update({rid.rsplit(":", 1)[1]: float("-inf") for rid in meta["left_out"]})
    return auc, scores


def m4_cutoff(records, scores):
    """F §13's cutoff over every B0 tool run: (cutoff, 0.5 a_c + 0.5 a_w of the gated answers, the trigger rate), the
    original answer B0's, the decision M3a's for the same key."""
    from research_v2 import probe
    b0 = [x for x in f_report.of(records, "B0") if x["condition"] != "none"]
    m3a = {f_runs.key(x): x["parsed"] for x in f_report.of(records, "M3a")}
    keys = [f_runs.key(x) for x in b0]
    return probe.choose_cutoff([scores[k] for k in keys], [x["parsed"] == x["answer"] for x in b0],
                               [m3a[k] == x["answer"] for k, x in zip(keys, b0)], [x["condition"] == "right" for x in b0])


def m4_summary(out, model, items, n_options, systems, feats_dir, split="f_validation", n=None):
    """F §6-§9 with M4: its held-out scores from the features job's files in feats_dir, its cutoff (F §13) over B0's
    tool runs, then f_report.summary; the "m4" block has H4's AUROC, the cutoff and its trigger rate."""
    import numpy as np
    if split != "f_validation":
        raise SystemExit("refused: M4's cutoff is read on validation only; the test uses the frozen one")
    meta = json.loads((Path(feats_dir) / f"feats_{model}.json").read_text())
    X = np.load(Path(feats_dir) / f"feats_{model}.npy")
    auc, scores = m4_scores(meta, X)
    recs = [r for s in systems for r in records(out, split, s, model, items, n_options)]
    cutoff, objective, trigger = m4_cutoff(recs, scores)
    res = f_report.summary(recs, scores=scores, cutoff=cutoff, **({"n": n} if n else {}))
    res["m4"] = {"auroc_tool_wrong": auc, "rows": len(meta["run_ids"]), "left_out": len(meta["left_out"]),
                 "cutoff": cutoff, "objective": objective, "trigger_rate": trigger, "cutoff_tuned_on_these_runs": True}
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("power", help="F's amendment 4 on B0's and B1's validation runs")
    p.add_argument("--out", type=Path, required=True, help="the folder of gen.py's output files")
    p.add_argument("--model", required=True, choices=f_tasks.F_MODELS)
    p.add_argument("--json", type=Path, help="write the numbers here")
    p = sub.add_parser("room", help="F's note of Dec 15: B1's room at each r with its interval")
    p.add_argument("--out", type=Path, required=True, help="the folder of gen.py's output files")
    p.add_argument("--model", required=True, choices=f_tasks.F_MODELS)
    p.add_argument("--json", type=Path, help="write the numbers here")
    p = sub.add_parser("summary", help="F §6-§9 on the named systems' validation runs")
    p.add_argument("--out", type=Path, required=True, help="the folder of gen.py's output files")
    p.add_argument("--model", required=True, choices=f_tasks.F_MODELS)
    p.add_argument("--systems", nargs="+", required=True, help="the systems whose runs are read, B1 and B3 among them")
    p.add_argument("--m3c-k", type=int, help="M3c's K, when M3c is among the systems")
    p.add_argument("--m3c-out", type=Path, help="the folder of M3c's runs, if not --out")
    p.add_argument("--json", type=Path, help="write the numbers here")
    p = sub.add_parser("m3cgrid", help="M3c's grid on validation: each K's numbers and the chosen K")
    p.add_argument("--out", type=Path, required=True, help="the folder of M3c's gen.py output files")
    p.add_argument("--b0-out", type=Path, required=True, help="the folder of B0's validation runs (the engine check)")
    p.add_argument("--model", required=True, choices=f_tasks.F_MODELS)
    p.add_argument("--questions", type=int, help="a dry run: the split's first N questions")
    p.add_argument("--json", type=Path, help="write the numbers here")
    p = sub.add_parser("b4grid", help="B4's grid on validation: each alpha's numbers and the chosen alpha")
    p.add_argument("--out", type=Path, required=True, help="the folder of gen.py's output files")
    p.add_argument("--model", required=True, choices=f_tasks.F_MODELS)
    p.add_argument("--questions", type=int, help="a dry run: the grid's first N questions")
    p.add_argument("--dry", type=Path, required=True, help="the folder of B4's dry runs (the degenerate rule, Dec 18)")
    p.add_argument("--json", type=Path, help="write the numbers here")
    p = sub.add_parser("m4", help="F §6-§9 with M4, its scores and cutoff from the features job (B0, B1, B3, M3a)")
    p.add_argument("--out", type=Path, required=True, help="the folder of gen.py's output files")
    p.add_argument("--model", required=True, choices=f_tasks.F_MODELS)
    p.add_argument("--systems", nargs="+", required=True, help="B0, B1, B3 and M3a among them")
    p.add_argument("--feats", type=Path, required=True, help="the features job's folder (feats_<model>.npy, .json)")
    p.add_argument("--json", type=Path, help="write the numbers here")
    a = ap.parse_args(argv)
    items = json.loads(f_tasks.ITEMS.read_text())["splits"]["f_validation"]
    if a.cmd == "b4grid":
        items = f_tasks.grid(items)
        items = items[:a.questions] if a.questions else items
    if a.cmd == "m3cgrid" and a.questions:
        items = items[:a.questions]
    nopt = option_counts([it["question_id"] for it in items])
    if a.cmd == "b4grid":
        res = b4grid(a.out, a.model, items, nopt, dry=a.dry)
    elif a.cmd == "m3cgrid":
        res = m3cgrid(a.out, a.model, items, nopt, b0_out=a.b0_out)
    elif a.cmd == "summary":
        res = summary(a.out, a.model, items, nopt, a.systems, m3c_k=a.m3c_k, m3c_out=a.m3c_out)
    elif a.cmd == "m4":
        res = m4_summary(a.out, a.model, items, nopt, a.systems, a.feats)
    else:
        res = {"power": power, "room": room}[a.cmd](a.out, a.model, items, nopt)
    text = json.dumps({"model": a.model, **res}, indent=1, default=str)
    print(text)
    if a.json:
        a.json.write_text(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

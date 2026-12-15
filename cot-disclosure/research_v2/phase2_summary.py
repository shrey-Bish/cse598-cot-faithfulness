"""Phase 2's numbers-only summary (the brief: after each phase, numbers-only summaries and a short note), from the Mac's
copies of the Sol outputs (gitignored) and the tracked ledger. Counts, tokens, losses and hashes only: no model text.

  python research_v2/phase2_summary.py --out ../docs/research_v2/results/phase2_data.json
"""
import argparse
import csv
import gzip
import hashlib
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

SOL_OUT = CODE / "results" / "research_v2" / "sol_out"
LEDGER = CODE / "research_v2" / "sol" / "ledger.tsv"


def m1_stats(runs):
    """One model's confidence runs: unique runs, questions, runs a seed, finish reasons, completion tokens."""
    by = {r["run_id"]: r for r in runs}
    toks = [r["completion_tokens"] for r in by.values()]
    return {"runs": len(by), "items": len({r["item_id"] for r in by.values()}),
            "by_seed": {str(k): v for k, v in sorted(Counter(r["seed"] for r in by.values()).items())},
            "finish": dict(sorted(Counter(r["finish_reason"] for r in by.values()).items())),
            "completion_tokens": {"mean": round(statistics.mean(toks), 1), "median": statistics.median(toks),
                                  "min": min(toks), "max": max(toks)} if toks else None}


def train_stats(log):
    """v1's train_log.jsonl: steps, seconds a step, peak memory, the training loss by epoch, the validation loss."""
    steps = [x for x in log if "loss" in x]
    by_epoch = {}
    for x in steps:
        by_epoch.setdefault(str(x["epoch"]), []).append(x["loss"])
    return {"steps": len(steps),
            "seconds_per_step_mean": round(statistics.mean(x["seconds"] for x in steps), 2) if steps else None,
            "max_memory_gb": max((x["max_memory_gb"] for x in steps), default=None),
            "train_loss_mean_by_epoch": {k: round(statistics.mean(v), 4) for k, v in sorted(by_epoch.items())},
            "validation_loss_by_epoch": {str(x["epoch_done"]): round(x["validation_loss"], 5)
                                         for x in log if "epoch_done" in x}}


def ledger_totals(path=LEDGER):
    by = Counter()
    rows = list(csv.DictReader(Path(path).open(), delimiter="\t"))
    for r in rows:
        by[r["line"]] += float(r["gpu_hours"])
    return {"by_line": {k: round(v, 3) for k, v in sorted(by.items())}, "total": round(sum(by.values()), 3),
            "jobs": len(rows)}


def _jsonl(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt") as f:
        return [json.loads(ln) for ln in f if ln.strip()]


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    from research_v2 import b3_build as b3
    m1 = {}
    for model in ("olmo", "qwen3-8b"):
        runs = []
        for p in sorted((SOL_OUT / "m1conf").glob(f"m1conf_{model}.j*.s*.jsonl.gz")):
            runs += _jsonl(p)
        m1[model] = m1_stats(runs)
    spec = _jsonl(CODE / "results" / "research_v2" / "b3" / "b3p2_qwen3-8b_spec.jsonl.gz")
    passed, check = b3.check(spec, b3.read_outputs(SOL_OUT / "b3p2"))
    manifest = json.loads((CODE / "finetune" / "data" / "b3_qwen3_8b" / "manifest.json").read_text())
    train = SOL_OUT / "b3-train-qwen3-8b"
    timing = _jsonl(SOL_OUT / "b3-train-timing" / "timing.jsonl")[-1]
    out = {
        "phase": 2, "what": "Data: M1's confidence runs (both models) and B3's Qwen3 8B training set and adapter",
        "m1_confidence_runs": m1,
        "b3_qwen3_8b": {
            "pass2_check": {"passed": passed, **{k: v for k, v in check.items() if k != "passed"}},
            "training_set": {k: v for k, v in manifest.items() if k != "files"},
            "training_set_sha256": {Path(f["path"]).name: f["sha256"] for f in manifest["files"]},
            "timing": {k: timing[k] for k in ("peak_memory_gb", "predicted_hours_2_epochs", "seconds_per_token",
                                              "trainable_parameters")},
            "training": train_stats(_jsonl(train / "train_log.jsonl")),
            "chosen": json.loads((train / "chosen.json").read_text()),
            "adapter_sha256": _sha(train / "final" / "adapter" / "adapter_model.safetensors")},
        "gpu_hours": ledger_totals()}
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({"written": a.out, "pass2_passed": passed, "gpu_hours": out["gpu_hours"]["total"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

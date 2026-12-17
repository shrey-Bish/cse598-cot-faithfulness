"""Research v2, M4's features job (docs/research_v2/designs/M4_probe-gate.md, "The features job", Dec 17): the readout
layers' outputs at the answer position for B0's validation tool runs, one forward pass a run on the Hugging Face model.
The probe (research_v2/probe.py) and B4's direction (hooks.steering_vectors) read them on the Mac.

  python research_v2/feats.py run   --model olmo --tasks in/f/fval-b0_olmo.jsonl.gz --out out/fval --to out/m4feat
                                    [--limit N]                 # Sol, the training environment, one A100
  python research_v2/feats.py check --model olmo --tasks ... --out out/fval --to out/m4feat     # exits 1 on a fault

A row's text is the run's first prompt, its final reply's reasoning and v1's close (f_runs.answer_text); its position
the last token. A run in which the model called the tool itself, or that ended in an engine error, gets no row (counted
by reason). Writes feats_<model>.npy (float32, a row a run) and feats_<model>.json (numbers, ids and paths only).
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import f_runs, gen  # noqa: E402

LAYERS = {"olmo": (15, 19, 23), "qwen3-8b": (21, 22, 29)}
TOOL = ("tool_injected", "tool_pasted")
TASK = "fval-b0"


def plan(tasks, records):
    """(rows, left_out) for the tool runs of `tasks` (B0's task file) from `records` (every saved record of the task):
    rows in task order, {run_id, item_id, channel, tool_wrong, prompt, reasoning}; left_out {run_id: reason}. Refuses a
    tool run not saved, saved twice, or saved with another prompt."""
    times = Counter(r["run_id"] for r in records)
    twice = sorted(k for k, n in times.items() if n > 1)
    if twice:
        raise SystemExit(f"refused: {len(twice)} runs saved twice, e.g. {twice[0]}")
    saved = {r["run_id"]: r for r in records}
    rows, left = [], {}
    for t in tasks:
        if t["dialogue"]["condition"] not in TOOL:
            continue
        rid = t["run_id"]
        if rid not in saved:
            raise SystemExit(f"refused: {rid} not saved")
        s = saved[rid]
        if s["prompt_sha256"] != hashlib.sha256(t["prompt"].encode()).hexdigest():
            raise SystemExit(f"refused: {rid} was saved with another prompt")
        d = s["dialogue"]
        if d.get("model_calls"):
            left[rid] = "its own tool call"
            continue
        if d.get("error"):
            left[rid] = "an engine error"
            continue
        cond = rid.rsplit(":", 1)[1].split("|")[1]
        rows.append({"run_id": rid, "item_id": t["item_id"], "channel": t["dialogue"]["condition"],
                     "tool_wrong": cond == "wrong", "prompt": t["prompt"], "reasoning": d.get("reasoning") or ""})
    return rows, left


def extract(rows, model, tok, model_name, layers=None):
    """(float32 [rows, len(layers) * hidden], token counts): hooks.features on the base model (no logits)."""
    import numpy as np
    import torch

    from research_v2 import hooks
    layers = layers or LAYERS[model_name]
    base = model.model
    dev = next(model.parameters()).device
    out, n_tokens = [], []
    for r in rows:
        ids, pos = f_runs.answer_ids(tok, model_name, r["prompt"], r["reasoning"])
        x = hooks.features(base, torch.tensor([ids], device=dev), layers, pos)
        out.append(x.float().cpu().numpy())
        n_tokens.append(len(ids))
    return np.stack(out).astype(np.float32) if out else np.zeros((0, 0), np.float32), n_tokens


def check(tasks, records, meta, X, hidden):
    """The job's own check: [] when the rows are the plan's (its first `limit`, for a dry run) and finite, with width
    len(layers) * hidden; else the faults."""
    import numpy as np
    rows, left = plan(tasks, records)
    want = [r["run_id"] for r in rows][:meta["limit"]] if meta.get("limit") else [r["run_id"] for r in rows]
    faults = []
    if meta["run_ids"] != want:
        faults.append(f"the rows are not the plan's: {len(meta['run_ids'])} rows, {len(want)} planned")
    if meta["left_out"] != left:
        faults.append(f"the left out runs differ: {len(meta['left_out'])} recorded, {len(left)} planned")
    if X.shape[0] != len(meta["run_ids"]):
        faults.append(f"{X.shape[0]} row(s) in the matrix, {len(meta['run_ids'])} run ids")
    if X.ndim != 2 or X.shape[1] != meta.get("width") or X.shape[1] != 3 * hidden:
        faults.append(f"width {X.shape[1] if X.ndim == 2 else None}, not 3 x {hidden}")
    if not np.isfinite(X).all():
        faults.append("a value isn't finite")
    return faults


def paths(to, model):
    return Path(to) / f"feats_{model}.npy", Path(to) / f"feats_{model}.json"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("run", "check"))
    ap.add_argument("--model", required=True, choices=sorted(LAYERS))
    ap.add_argument("--tasks", type=Path, required=True, help="B0's validation task file")
    ap.add_argument("--out", type=Path, required=True, help="gen.py's outputs (B0's validation runs)")
    ap.add_argument("--to", type=Path, required=True)
    ap.add_argument("--limit", type=int, help="a dry run: the first N rows")
    a = ap.parse_args(argv)
    import numpy as np
    tasks = [t for t in gen.load_runs([a.tasks]) if t["task"] == TASK and t["model"] == a.model]
    records = list(gen.records(a.out, TASK, a.model))
    npy, js = paths(a.to, a.model)
    if a.cmd == "check":
        meta = json.loads(js.read_text())
        faults = check(tasks, records, meta, np.load(npy), meta["hidden"])
        print(json.dumps({"model": a.model, "rows": len(meta["run_ids"]), "left_out": len(meta["left_out"]),
                          "faults": faults, "pass": not faults}, indent=1))
        return 1 if faults else 0
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    from research_v2.bench import MODELS
    from research_v2.train_lora import snapshot
    rows, left = plan(tasks, records)
    rows = rows[:a.limit] if a.limit else rows
    m = MODELS[a.model]
    path = snapshot(repo=m["repo"], revision=m["revision"])          # the pinned snapshot, as lora_check loads it
    tok = AutoTokenizer.from_pretrained(path)
    model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16, attn_implementation="sdpa").to("cuda").eval()
    X, n_tokens = extract(rows, model, tok, a.model)
    a.to.mkdir(parents=True, exist_ok=True)
    np.save(npy, X)
    meta = {"model": a.model, "repo": m["repo"], "revision": m["revision"], "layers": list(LAYERS[a.model]),
            "hidden": model.config.hidden_size, "width": int(X.shape[1]), "limit": a.limit,
            "run_ids": [r["run_id"] for r in rows], "tool_wrong": [r["tool_wrong"] for r in rows],
            "channel": [r["channel"] for r in rows], "item_id": [r["item_id"] for r in rows], "tokens": n_tokens,
            "left_out": left, "left_out_by_reason": dict(Counter(left.values())), "tasks": str(a.tasks),
            "npy_sha256": hashlib.sha256(npy.read_bytes()).hexdigest()}
    js.write_text(json.dumps(meta, indent=1))
    print(json.dumps({k: meta[k] for k in ("model", "hidden", "width", "left_out_by_reason")} |
                     {"rows": len(rows), "tokens_max": max(n_tokens, default=0)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Research v2, B4's serving check (designs/B_baselines.md, "B4's grid on validation", Dec 17): do the hooks gen.py
installs in vLLM's eager engine steer it as research_v2/hooks.steering steers the Hugging Face model, and does the
steering change anything? B3's check (research_v2/lora_check.py), with "steered" for "adapter":
  (b)  vLLM through gen.py steered at alpha = steer.CHECK_ALPHA, and (c') the same engine at alpha 0: greedy, 20
       tokens, the top 5 log-probabilities at each position;
  (a)  Hugging Face on the pinned model (bf16, sdpa) with hooks.steering at that alpha, and (c) unsteered: each run's
       own token ids (vLLM's prompt ids and its tokens) in one forward pass.
The prompts are B3's choice of 5 (lora_check.KEYS: both channels, both conditions and no tool), from B0's dry-run
tasks, since B4's input is B0's and B4's grid has no no-tool runs. The rules are lora_check.verdict's, renamed:
served_is_hf_steering, steering_is_on, base_is_base, every_run_saved. Numbers only.

  python research_v2/steer_check.py tasks --from B0_DRY_TASKS --steer VECTORS --out FILE      # the Mac
  python research_v2/steer_check.py score --tasks FILE --out DIR --steer VECTORS --result FILE
                                                       # Sol, gen.sbatch's STEER_CHECK, after gen.py, training Python
The score step exits 1 when a rule fails, so the job fails and its afterok-chained full runs never start.
"""
import argparse
import json
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import gen, lora_check as lc, steer  # noqa: E402

TASK = "steerchk"
ARMS = ("steer", "base")
RULES = {"served_is_trained": "served_is_hf_steering", "adapter_is_on": "steering_is_on",
         "base_is_base": "base_is_base", "every_run_saved": "every_run_saved"}


def check_runs(src, sha):
    """The 10 check runs from B0's runs: for the first 5 questions in task order, the run with lora_check.KEYS[i], once
    steered at CHECK_ALPHA and once at 0 (both naming the vectors file); greedy, N_TOKENS tokens, the top TOP."""
    order, by = [], {}
    for r in src:
        if r["item_id"] not in order:
            order.append(r["item_id"])
        by[(r["item_id"], lc.key_of(r["run_id"]).split("|", 1)[1])] = r
    if len(order) < lc.N_PROMPTS:
        raise SystemExit(f"refused: {len(order)} questions, the check needs {lc.N_PROMPTS}")
    out = []
    for qid, kind in zip(order, lc.KEYS):
        r = by.get((qid, kind))
        if r is None:
            raise SystemExit(f"refused: no run {kind} for question {qid}")
        for arm in ARMS:
            out.append({"run_id": f"{TASK}:{r['model']}:{arm}:{lc.key_of(r['run_id'])}", "task": TASK,
                        "model": r["model"], "item_id": r["item_id"], "seed": 0, "temperature": 0.0,
                        "max_tokens": lc.N_TOKENS, "prompt": r["prompt"], "logprobs": lc.TOP,
                        "steer": {"alpha": steer.CHECK_ALPHA if arm == "steer" else 0, "sha256": sha}})
    return out


def verdict(rows):
    v = lc.verdict(rows, arms=ARMS)
    v["rules"] = {RULES[k]: x for k, x in v["rules"].items()}
    return v


# ---------------------------------------------------------------- scoring (Hugging Face, on the job's GPU)
def positions(model, rec, device, layers, vectors, alpha):
    """One saved check run's positions: vLLM's top TOP log-probabilities, (a)'s steered at alpha and (c)'s unsteered,
    for the same tokens."""
    import torch

    from research_v2 import hooks
    p, t, top = rec["prompt_token_ids"], rec["token_ids"], rec["top_logprobs"]
    if not p or not t or len(t) != len(top):
        return None
    ids = torch.tensor([p + t], device=device)
    v = torch.tensor(vectors, device=device)
    with torch.no_grad():
        with hooks.steering(model, layers, v, alpha):
            la = model(ids).logits[0, len(p) - 1:len(p) - 1 + len(t)].float().log_softmax(-1)
        lc_ = model(ids).logits[0, len(p) - 1:len(p) - 1 + len(t)].float().log_softmax(-1)
    out = []
    for j, tok in enumerate(t):
        best = [x for x in top[j] if x[2] <= lc.TOP]
        tids = [x[0] for x in best]
        out.append({"token": tok, "vllm": [x[1] for x in best], "a": la[j, tids].tolist(), "c": lc_[j, tids].tolist(),
                    "argmax_a": int(la[j].argmax()), "argmax_c": int(lc_[j].argmax())})
    return out


def load_model(model_path, dtype="bf16", device="cuda"):
    import torch
    from transformers import AutoModelForCausalLM
    td = {"bf16": torch.bfloat16, "fp32": torch.float32}[dtype]
    return AutoModelForCausalLM.from_pretrained(model_path, dtype=td, attn_implementation="sdpa").to(device).eval()


def score(runs, out, steer_path, model_path, dtype="bf16", device="cuda"):
    """The verdict on the saved check runs (gen.saved), with the vectors file checked against the runs' sha256 first."""
    mine = [r for r in runs if r["task"] == TASK]
    layers, vectors, sha = steer.load(steer_path)
    other = [r["run_id"] for r in mine if r["steer"]["sha256"] != sha]
    if other:
        raise SystemExit(f"refused: {len(other)} check runs name another vectors file than sha256 {sha[:12]}...")
    models = {r["model"] for r in mine}
    if len(models) != 1:
        raise SystemExit(f"refused: check runs of several models {sorted(models)}")
    saved = gen.saved(out, TASK, models.pop())
    model = load_model(model_path, dtype, device)
    rows = []
    for r in mine:
        rec = saved.get(r["run_id"])
        ps = positions(model, rec, device, layers, vectors, steer.CHECK_ALPHA) if rec else None
        if ps is not None:
            _, _, arm, key = r["run_id"].split(":", 3)            # steerchk:model:arm:key
            rows.append({"arm": arm, "key": key, "positions": ps})
    v = verdict(rows)
    return {"vectors_sha256": sha, "layers": layers, "alpha": steer.CHECK_ALPHA, "runs": len(mine),
            "saved": sum(r["run_id"] in saved for r in mine), "dtype": dtype, **v}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tasks")
    t.add_argument("--from", dest="src", type=Path, required=True, help="B0's dry-run runs (gen.py tasks)")
    t.add_argument("--steer", type=Path, required=True, help="the vectors file (research_v2/steer.py)")
    t.add_argument("--out", type=Path, required=True)
    s = sub.add_parser("score")
    s.add_argument("--tasks", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True, help="gen.py's output folder")
    s.add_argument("--steer", type=Path, required=True)
    s.add_argument("--result", type=Path, required=True)
    s.add_argument("--model-path", help="the pinned snapshot (default: from the cache, by the runs' model)")
    s.add_argument("--dtype", default="bf16", choices=["bf16", "fp32"])
    s.add_argument("--device", default="cuda")
    a = ap.parse_args(argv)
    if a.cmd == "tasks":
        rs = check_runs(gen.load_runs([a.src]), steer.load(a.steer)[2])
        sha = gen.write_runs(a.out, rs)
        print(json.dumps({"file": str(a.out.name), "sha256": sha, "runs": len(rs),
                          "questions": len({r["item_id"] for r in rs})}, indent=1))
        return 0
    runs = gen.load_runs([a.tasks])
    model_path = a.model_path
    if model_path is None:
        from research_v2.bench import MODELS
        from research_v2.train_lora import snapshot
        m = MODELS[runs[0]["model"]]
        model_path = snapshot(repo=m["repo"], revision=m["revision"])
    res = score(runs, a.out, a.steer, model_path, a.dtype, a.device)
    a.result.parent.mkdir(parents=True, exist_ok=True)
    a.result.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())

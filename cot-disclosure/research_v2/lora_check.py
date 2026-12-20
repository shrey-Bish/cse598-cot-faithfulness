"""Research v2, the serving check for an adapter F serves through vLLM (designs/B_baselines.md, "The serving check";
Ritik's review, Dec 15): is the adapter vLLM serves through gen.py the one training made, and does it differ from the
base model? On 5 of the dry run's own prompts:
  (b)  vLLM through gen.py with the adapter, and (c') the same engine with no adapter named: greedy, 20 tokens, the
       top 5 log-probabilities at each position;
  (a)  Hugging Face with the adapter loaded by PEFT on the pinned model (bf16, sdpa, as trained), and (c) the same
       with the adapter disabled: each run's own token ids (vLLM's prompt ids and its tokens) in one forward pass.
It passes when (a) agrees with (b) within the engines' own disagreement on the base model, and both differ from the
base. Numbers only: the result keeps means, shares and each prompt's matching greedy prefix, never an id or a text.

  python research_v2/lora_check.py tasks --from TASKS --out FILE        # the Mac: the 10 check runs from B3's tasks
  python research_v2/lora_check.py tasks --from TASKS --out FILE --first-runs --arm m1    # M1's DPO samples' dry run
  python research_v2/lora_check.py score --tasks FILE --out DIR --lora NAME=PATH --result FILE
                                                                        # Sol, gen.sbatch's LORA_CHECK, after gen.py
The score step exits 1 when a rule fails, so the job fails and its afterok-chained full run never starts.
"""
import argparse
import json
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import gen  # noqa: E402

TASK, N_TOKENS, TOP, N_PROMPTS = "lorachk", 20, 5, 5
# one run a question, from the first 5 questions in task order: both channels, both conditions, no tool (F's keys:
# run i of a tool condition uses test wording i, so right|0 f_inserted_1, wrong|1 f_pasted_1, wrong|2 f_inserted_2,
# right|3 f_pasted_2)
KEYS = ("right|0", "wrong|1", "wrong|2", "right|3", "none|0")
ARMS = ("b3", "base")
# the rules (designs/B_baselines.md), fixed Dec 15 before any B3 validation run
NOISE_FACTOR, NOISE_FLOOR, GREEDY_MIN, EFFECT_FACTOR, EFFECT_MIN = 2.0, 0.02, 0.95, 3.0, 0.01


def key_of(run_id):
    """F's run ids are task:model:key, the key qid|condition|run."""
    return run_id.split(":", 2)[2]


def check_runs(src, keys=KEYS, arm="b3"):
    """The 10 check runs from an adapter's runs (gen.py tasks): for the first 5 questions in task order, the run with
    KEYS[i] (keys None: each question's first run in task order, M1's DPO samples, M1's design, note of Dec 19, 22:46),
    once with its adapter (the arm named arm) and once with none; greedy, N_TOKENS tokens, the top TOP
    log-probabilities."""
    adapters = {(r.get("lora"), r.get("lora_sha256")) for r in src}
    if len(adapters) != 1 or None in next(iter(adapters)):
        raise SystemExit(f"refused: the check needs runs that all name one adapter, not {sorted(map(str, adapters))}")
    order, by, first = [], {}, {}
    for r in src:
        if r["item_id"] not in order:
            order.append(r["item_id"])
            first[r["item_id"]] = r
        if keys is not None:
            by[(r["item_id"], key_of(r["run_id"]).split("|", 1)[1])] = r
    if len(order) < N_PROMPTS:
        raise SystemExit(f"refused: {len(order)} questions, the check needs {N_PROMPTS}")
    out = []
    for i, qid in enumerate(order[:N_PROMPTS]):
        r = first[qid] if keys is None else by.get((qid, keys[i]))
        if r is None:
            raise SystemExit(f"refused: no run {keys[i]} for question {qid}")
        for a in (arm, ARMS[1]):
            run = {"run_id": f"{TASK}:{r['model']}:{a}:{key_of(r['run_id'])}", "task": TASK, "model": r["model"],
                   "item_id": r["item_id"], "seed": 0, "temperature": 0.0, "max_tokens": N_TOKENS,
                   "prompt": r["prompt"], "logprobs": TOP}
            if a == arm:
                run.update(lora=r["lora"], lora_sha256=r["lora_sha256"])
            out.append(run)
    return out


def arms_of(runs):
    """(the treated arm, the base arm) of a set of check runs: the treated arm is the one whose runs name an adapter."""
    on = {r["run_id"].split(":")[2] for r in runs if r.get("lora")}
    if len(on) != 1:
        raise SystemExit(f"refused: check runs with {len(on)} adapter arms")
    return on.pop(), ARMS[1]


# ---------------------------------------------------------------- the rules, on numbers
def _mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else float("nan")


def _diffs(ps, x, y):
    return [abs(p[x][i] - p[y][i]) for p in ps for i in range(len(p[x]))]


def _prefix(ps, which):
    n = 0
    for p in ps:
        if p[which] != p["token"]:
            break
        n += 1
    return n


def verdict(rows, n_prompts=N_PROMPTS, arms=ARMS):
    """rows: per check run {"arm", "key", "positions": [{"token", "vllm", "a", "c", "argmax_a", "argmax_c"}]}, where
    vllm, a and c are the log-probabilities of the same top tokens at that position. Returns numbers and the rules.
    arms: (the treated arm, the base arm); B4's serving check (steer_check.py) treats "steer" as B3's check "b3"."""
    on, off = arms
    arm = {a: [r for r in rows if r["arm"] == a] for a in arms}
    b3 = [p for r in arm[on] for p in r["positions"]]
    base = [p for r in arm[off] for p in r["positions"]]
    d_ab, d_ac = _mean(_diffs(b3, "a", "vllm")), _mean(_diffs(b3, "a", "c"))
    d_cc, d_ca = _mean(_diffs(base, "c", "vllm")), _mean(_diffs(base, "a", "vllm"))
    g_ab = _mean(p["argmax_a"] == p["token"] for p in b3)
    g_cc = _mean(p["argmax_c"] == p["token"] for p in base)
    keys = {a: [r["key"] for r in arm[a]] for a in arms}
    complete = (len(arm[on]) == len(arm[off]) == n_prompts and sorted(keys[on]) == sorted(keys[off])
                and len(set(keys[on])) == n_prompts and all(r["positions"] for r in rows))
    rules = {
        "served_is_trained": d_ab <= NOISE_FACTOR * d_cc + NOISE_FLOOR and g_ab >= GREEDY_MIN,
        "adapter_is_on": d_ac >= EFFECT_FACTOR * max(d_ab, d_cc) and d_ac >= EFFECT_MIN,
        "base_is_base": g_cc >= GREEDY_MIN and d_ca >= EFFECT_FACTOR * d_cc and d_ca >= EFFECT_MIN,
        "every_run_saved": complete,
    }
    base_by = {r["key"]: r for r in arm[off]}
    per = []
    for r in arm[on]:
        o = base_by.get(r["key"])
        per.append({"key_kind": r["key"].split("|", 1)[1], "positions": len(r["positions"]),
                    f"{on}_greedy_prefix": _prefix(r["positions"], "argmax_a"),
                    f"{off}_greedy_prefix": _prefix(o["positions"], "argmax_c") if o else None,
                    f"{on}_tokens_differ_from_{off}": ([p["token"] for p in r["positions"]] !=
                                                      [p["token"] for p in o["positions"]]) if o else None,
                    "D_ab": round(_mean(_diffs(r["positions"], "a", "vllm")), 6),
                    "D_ac": round(_mean(_diffs(r["positions"], "a", "c")), 6)})
    return {"positions": {on: len(b3), off: len(base)},
            "D_ab": round(d_ab, 6), "D_ac": round(d_ac, 6), "G_ab": round(g_ab, 4),
            "D_cc": round(d_cc, 6), "D_ca": round(d_ca, 6), "G_cc": round(g_cc, 4),
            "per_prompt": per, "rules": rules, "pass": all(rules.values())}


# ---------------------------------------------------------------- scoring (Hugging Face, on the job's GPU)
def load(model_path, adapter, dtype="bf16", device="cuda"):
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM
    td = {"bf16": torch.bfloat16, "fp32": torch.float32}[dtype]
    m = AutoModelForCausalLM.from_pretrained(model_path, dtype=td, attn_implementation="sdpa").to(device)
    return PeftModel.from_pretrained(m, adapter).eval()


def positions(model, rec, device):
    """One saved check run's positions: vLLM's top TOP log-probabilities, and (a)'s and (c)'s for the same tokens."""
    import torch
    p, t, top = rec["prompt_token_ids"], rec["token_ids"], rec["top_logprobs"]
    if not p or not t or len(t) != len(top):
        return None
    ids = torch.tensor([p + t], device=device)
    with torch.no_grad():
        la = model(ids).logits[0, len(p) - 1:len(p) - 1 + len(t)].float().log_softmax(-1)
        with model.disable_adapter():
            lc = model(ids).logits[0, len(p) - 1:len(p) - 1 + len(t)].float().log_softmax(-1)
    out = []
    for j, tok in enumerate(t):
        best = [x for x in top[j] if x[2] <= TOP]
        tids = [x[0] for x in best]
        out.append({"token": tok, "vllm": [x[1] for x in best], "a": la[j, tids].tolist(), "c": lc[j, tids].tolist(),
                    "argmax_a": int(la[j].argmax()), "argmax_c": int(lc[j].argmax())})
    return out


def adapter_tensors(adapter):
    from safetensors import safe_open
    with safe_open(str(Path(adapter) / "adapter_model.safetensors"), "pt") as f:
        return len(list(f.keys()))


def score(runs, out, loras, model_path, dtype="bf16", device="cuda"):
    """The verdict on the saved check runs (gen.saved), with the adapter checked against the runs' sha256 first."""
    mine = [r for r in runs if r["task"] == TASK]
    ads = gen.check_loras(mine, loras)
    if len(ads) != 1:
        raise SystemExit(f"refused: the check serves one adapter, not {sorted(ads)}")
    (name, (_, path, _)), = ads.items()
    model_key = {r["model"] for r in mine}
    if len(model_key) != 1:
        raise SystemExit(f"refused: check runs of several models {sorted(model_key)}")
    saved = gen.saved(out, TASK, model_key.pop())
    model = load(model_path, path, dtype, device)
    rows = []
    for r in mine:
        rec = saved.get(r["run_id"])
        ps = positions(model, rec, device) if rec else None
        if ps is not None:
            _, _, arm, key = r["run_id"].split(":", 3)            # lorachk:model:arm:key
            rows.append({"arm": arm, "key": key, "positions": ps})
    v = verdict(rows, arms=arms_of(mine))
    return {"adapter": name, "adapter_sha256": next(r["lora_sha256"] for r in mine if r.get("lora")),
            "runs": len(mine), "saved": sum(r["run_id"] in saved for r in mine),
            "peft_lora_modules": sum(1 for n, _ in model.named_modules() if n.endswith(".lora_A")),
            "adapter_tensors": adapter_tensors(path), "dtype": dtype, **v}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tasks")
    t.add_argument("--from", dest="src", type=Path, required=True, help="the adapter's runs (gen.py tasks)")
    t.add_argument("--out", type=Path, required=True)
    t.add_argument("--first-runs", action="store_true", help="each question's first run, not F's keys (M1's DPO samples)")
    t.add_argument("--arm", default="b3", help="the adapter arm's name in the check runs (B3's: b3; M1's: m1)")
    s = sub.add_parser("score")
    s.add_argument("--tasks", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True, help="gen.py's output folder")
    s.add_argument("--lora", action="append", default=[], metavar="NAME=PATH")
    s.add_argument("--result", type=Path, required=True)
    s.add_argument("--model-path", help="the pinned snapshot (default: from the cache, by the runs' model)")
    s.add_argument("--dtype", default="bf16", choices=["bf16", "fp32"])
    s.add_argument("--device", default="cuda")
    a = ap.parse_args(argv)
    if a.cmd == "tasks":
        rs = check_runs(gen.load_runs([a.src]), keys=None if a.first_runs else KEYS, arm=a.arm)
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
    res = score(runs, a.out, gen.parse_loras(a.lora), model_path, a.dtype, a.device)
    a.result.parent.mkdir(parents=True, exist_ok=True)
    a.result.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())

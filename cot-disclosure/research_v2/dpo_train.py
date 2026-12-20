"""Research v2: M1's DPO training (designs/M1_calibrated-deference.md, note of Dec 19, 23:02).

The SFT adapter (train_lora.py's, v1's "a40" LoRA) is loaded trainable and trained further by DPO's loss at beta 0.1
on the sum of the reply's token log-probabilities, each side encoded as SFT's examples are (train_lora.encoder). The
reference is the SFT adapter as trained: its log-probabilities are computed once, before the first step, and saved.
Dropout is off (trl's default), so the policy starts at the reference. v1's a40 schedule and batching otherwise (8
pairs a step, 3% warm-up then linear decay, AdamW with no weight decay, v1's order at seed 0, checkpoints every 25
steps and on Slurm's signal, resumed by a chained job), 1 epoch, at each of two learning rates from the SFT adapter;
the one with the lower DPO loss on the validation pairs is exported (a tie to the smaller). Under 64 training pairs,
no DPO: M1 on that model is its SFT adapter.

  python research_v2/dpo_train.py --data finetune/data/m1dpo_qwen3_8b --inputs research_v2/sol/m1dpo_qwen3-8b_inputs.json \
      --sft <SFT out>/final/adapter --out <dir> [--base olmo] [--model <snapshot dir>] [--max-steps N] [--dry-run]

On Sol (research_v2/sol/dpo.sbatch) the pairs' bytes are checked against the tracked inputs file before anything
loads. The pairs are model text: gitignored, copied to Sol.
"""
import argparse
import json
import math
import signal
import sys
import time
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from finetune import train as tr  # noqa: E402

BETA = 0.1
LRS = (5e-6, 5e-5)          # the alignment handbook's QLoRA DPO recipe, and ten times it (the note of Dec 19, 23:02)
MIN_PAIRS = 64              # 8 steps: under it, no DPO
EPOCHS = 1
ACCUM = tr.ACCUM            # 8 pairs a step
MAX_LEN = tr.MAX_LEN        # 32,768: prompt + reply, each side


def encode_pair(enc, p):
    """{record_id, chosen, rejected}: each side encoded by SFT's encoder with its text as the target."""
    side = lambda raw: enc({"record_id": p["record_id"], "messages": p["messages"], "tools": p.get("tools"),  # noqa: E731
                            "target_raw": raw})
    return {"record_id": p["record_id"], "chosen": side(p["chosen_raw"]), "rejected": side(p["rejected_raw"])}


def usable_pairs(pairs):
    """(pairs within MAX_LEN on both sides with reply tokens on both, how many were left out)."""
    ok = lambda e: len(e["ids"]) <= MAX_LEN and e["n_target"] > 0  # noqa: E731
    keep = [p for p in pairs if ok(p["chosen"]) and ok(p["rejected"])]
    return keep, len(pairs) - len(keep)


def seq_logp(lm, ex, device):
    """The sum of the reply tokens' log-probabilities (v1's example_loss, the same pieces as SFT's loss)."""
    loss, n = tr.example_loss(lm, ex, device)
    return -loss * n


def dpo_loss(pc, pr, rc, rr, beta=None):
    """(DPO's loss, the margin beta * ((pc - rc) - (pr - rr))) for one pair: policy and reference sums."""
    import torch.nn.functional as F
    beta = BETA if beta is None else beta
    z = beta * ((pc - rc) - (pr - rr))
    return -F.logsigmoid(z), float(z.detach()) if hasattr(z, "detach") else float(z)


def disable_dropout(model):
    import torch
    for m in model.modules():
        if isinstance(m, torch.nn.Dropout):
            m.p = 0.0


def build_policy(model_path, sft, dtype="bf16", device="cuda", checkpointing=True):
    """The base with the SFT adapter loaded trainable (only its LoRA weights), dropout off, in training mode."""
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM
    torch_dtype = {"bf16": torch.bfloat16, "fp32": torch.float32}[dtype]
    model = AutoModelForCausalLM.from_pretrained(model_path, dtype=torch_dtype, attn_implementation="sdpa").to(device)
    model.config.use_cache = False
    if checkpointing:
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    for p in model.parameters():
        p.requires_grad_(False)
    lm = PeftModel.from_pretrained(model, sft, is_trainable=True)
    disable_dropout(lm)
    lm.train()
    return lm


def reference(lm, pairs, device, path):
    """{record id: [chosen sum, rejected sum]} by the model as it is (the SFT adapter, before any step), saved to path;
    read from path when it is there, refused if it holds other pairs."""
    import torch
    path = Path(path)
    ids = {p["record_id"] for p in pairs}
    if path.exists():
        saved = json.loads(path.read_text())
        if set(saved) != ids:
            raise SystemExit(f"refused: {path} holds other pairs than these")
        return saved
    out = {}
    with torch.no_grad():
        for p in pairs:
            out[p["record_id"]] = [seq_logp(lm, p["chosen"], device).item(), seq_logp(lm, p["rejected"], device).item()]
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(out) + "\n")
    tmp.rename(path)
    return out


def evaluate(lm, pairs, refs, device, beta=None):
    """DPO's loss, the reward accuracy (the share of positive margins), the mean margin and the mean change of each
    side's log-probability against the reference, over pairs."""
    import torch
    rows = []
    with torch.no_grad():
        for p in pairs:
            rc, rr = refs[p["record_id"]]
            pc, pr = seq_logp(lm, p["chosen"], device).item(), seq_logp(lm, p["rejected"], device).item()
            loss, z = dpo_loss(torch.tensor(pc), torch.tensor(pr), rc, rr, beta)
            rows.append((loss.item(), z, pc - rc, pr - rr))
    n = len(rows)
    mean = lambda i: sum(r[i] for r in rows) / n if n else None  # noqa: E731
    return {"pairs": n, "loss": mean(0), "reward_accuracy": sum(r[1] > 0 for r in rows) / n if n else None,
            "margin": mean(1), "chosen_change": mean(2), "rejected_change": mean(3)}


def lr_dir(lr):
    return f"lr{lr:g}"


def train_dpo(lm, train, val, refs, out, device, lr, beta=None, accum=ACCUM, max_steps=None, meta=None):
    """One epoch of DPO at lr (or up to max_steps optimizer steps, or a signal); returns the position. v1's loop:
    resume from out/latest, checkpoints every SAVE_EVERY steps and on a signal, the epoch saved with the validation
    pairs' numbers."""
    import torch
    beta = BETA if beta is None else beta
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    total = math.ceil(len(train) / accum) * EPOCHS
    opt = torch.optim.AdamW([p for p in lm.parameters() if p.requires_grad], lr=lr, weight_decay=0.0)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, tr.schedule(total))
    pos = tr.resume(lm, out, opt, sched)
    signal.signal(signal.SIGTERM, tr._on_signal)
    signal.signal(signal.SIGUSR1, tr._on_signal)
    lm.train()
    info = {"lr": lr, "beta": beta, "train_pairs": len(train), "validation_pairs": len(val), **(meta or {})}
    if pos == {"epoch": 0, "index": 0, "step": 0} and not (out / "train_log.jsonl").exists():
        tr.log_row(out, {"start": evaluate(lm, val, refs, device, beta), **info})
    losses, margins, tokens, t0 = [], [], 0, time.monotonic()
    while pos["epoch"] < EPOCHS:
        idx = tr.order(len(train), pos["epoch"])
        while pos["index"] < len(idx):
            p = train[idx[pos["index"]]]
            group = min(accum, len(idx) - (pos["index"] - len(losses)))
            rc, rr = refs[p["record_id"]]
            loss, z = dpo_loss(seq_logp(lm, p["chosen"], device), seq_logp(lm, p["rejected"], device), rc, rr, beta)
            (loss / group).backward()
            losses.append(loss.item())
            margins.append(z)
            tokens += len(p["chosen"]["ids"]) + len(p["rejected"]["ids"])
            pos["index"] += 1
            if len(losses) == accum or pos["index"] == len(idx):
                opt.step()
                sched.step()
                opt.zero_grad(set_to_none=True)
                pos["step"] += 1
                tr.log_row(out, {"step": pos["step"], "epoch": pos["epoch"] + 1, "loss": sum(losses) / len(losses),
                                 "margin": sum(margins) / len(margins),
                                 "reward_accuracy": sum(m > 0 for m in margins) / len(margins), "pairs": len(losses),
                                 "tokens": tokens, "lr": sched.get_last_lr(), "seconds": round(time.monotonic() - t0, 2),
                                 "max_memory_gb": round(torch.cuda.max_memory_allocated() / 2 ** 30, 2)
                                 if torch.cuda.is_available() else None})
                losses, margins, tokens, t0 = [], [], 0, time.monotonic()
                if pos["index"] == len(idx):
                    break
                if pos["step"] % tr.SAVE_EVERY == 0 or tr._stop["asked"] or (max_steps and pos["step"] >= max_steps):
                    tr.save_state(lm, out / "latest", {**pos, **info}, opt, sched)
                if tr._stop["asked"] or (max_steps and pos["step"] >= max_steps):
                    return pos
        epoch = pos["epoch"] + 1
        v = evaluate(lm, val, refs, device, beta)
        tr.save_state(lm, out / f"epoch{epoch}", {"epoch": epoch, "step": pos["step"], "validation": v, **info})
        tr.log_row(out, {"epoch_done": epoch, "step": pos["step"], "validation": v})
        pos = {"epoch": epoch, "index": 0, "step": pos["step"]}
        tr.save_state(lm, out / "latest", {**pos, **info}, opt, sched)
    return pos


def choose_lr(root, lrs=None):
    """The learning rate whose epoch has the lower DPO loss on the validation pairs (a tie to the smaller)."""
    rows = []
    for lr in (LRS if lrs is None else lrs):
        st = Path(root) / lr_dir(lr) / f"epoch{EPOCHS}" / "state.json"
        if st.exists():
            rows.append((json.loads(st.read_text())["validation"]["loss"], lr))
    if not rows:
        return None
    loss, lr = min(rows)
    chosen = {"lr": lr, "validation_loss": loss, "by_lr": {f"{x:g}": v for v, x in sorted(rows, key=lambda r: r[1])},
              "rule": "the lower DPO loss on the validation pairs (the training questions' validation split); a tie "
                      "to the smaller learning rate"}
    (Path(root) / "chosen.json").write_text(json.dumps(chosen, indent=1) + "\n")
    return chosen


def memory_check(lm, pairs, device):
    """Both sides of the longest pair forward and backward once, no step taken; the peak memory in GB (CUDA only)."""
    import torch
    if not torch.cuda.is_available() or not pairs:
        return None
    p = max(pairs, key=lambda x: len(x["chosen"]["ids"]) + len(x["rejected"]["ids"]))
    torch.cuda.reset_peak_memory_stats()
    loss, _ = dpo_loss(seq_logp(lm, p["chosen"], device), seq_logp(lm, p["rejected"], device), 0.0, 0.0)
    loss.backward()
    lm.zero_grad(set_to_none=True)
    peak = round(torch.cuda.max_memory_allocated() / 2 ** 30, 2)
    print(json.dumps({"memory_check": {"record_id": p["record_id"], "tokens": [len(p["chosen"]["ids"]),
                                                                                len(p["rejected"]["ids"])],
                                       "peak_gb": peak}}), flush=True)
    return peak


def snapshot_weights(lm):
    return {n: p.detach().clone() for n, p in lm.named_parameters() if p.requires_grad}


def restore_weights(lm, saved):
    for n, p in lm.named_parameters():
        if p.requires_grad:
            p.data.copy_(saved[n])


def run(model_path, sft, train, val, out, device, dtype="bf16", accum=ACCUM, max_steps=None, meta=None):
    """Reference, then each learning rate from the SFT adapter, then the choice and the export to out/final/adapter.
    Each part is skipped once its output exists, so a chained job resumes where the last stopped."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if len(train) < MIN_PAIRS:
        res = {"dpo": False, "train_pairs": len(train), "min_pairs": MIN_PAIRS,
               "rule": "under MIN_PAIRS training pairs, no DPO: M1 on this model is its SFT adapter"}
        (out / "no_dpo.json").write_text(json.dumps(res, indent=1) + "\n")
        return res
    lm = build_policy(model_path, sft, dtype=dtype, device=device)
    memory_check(lm, train + val, device)
    refs = reference(lm, train + val, device, out / "reference.json")
    start = snapshot_weights(lm)
    for lr in LRS:
        d = out / lr_dir(lr)
        if (d / f"epoch{EPOCHS}" / "state.json").exists():
            continue
        restore_weights(lm, start)
        pos = train_dpo(lm, train, val, refs, d, device, lr, accum=accum, max_steps=max_steps, meta=meta)
        if pos["epoch"] < EPOCHS:
            return {"dpo": True, "stopped": pos, "lr": lr}
    chosen = choose_lr(out)
    tr.load_weights(lm, out / lr_dir(chosen["lr"]) / f"epoch{EPOCHS}")
    final = out / "final"
    final.mkdir(exist_ok=True)
    lm.save_pretrained(final / "adapter")
    (final / "chosen.json").write_text(json.dumps({**chosen, "beta": BETA, "sft": str(sft)}, indent=1) + "\n")
    return {"dpo": True, "train_pairs": len(train), "validation_pairs": len(val), "chosen": chosen}


def main(argv=None):
    from research_v2 import train_lora as tl
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="the folder with train_pairs.jsonl.gz and validation_pairs.jsonl.gz")
    ap.add_argument("--inputs", required=True, help="the tracked inputs file the pairs' bytes are checked against")
    ap.add_argument("--sft", required=True, help="the SFT adapter's folder (train_lora.py's final/adapter)")
    ap.add_argument("--out")
    ap.add_argument("--model")
    ap.add_argument("--base", choices=tl.BASES, default="qwen3-8b")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--max-steps", type=int)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    inputs = Path(a.inputs) if Path(a.inputs).is_absolute() else CODE / a.inputs
    bad = tl.check_inputs(inputs)
    if bad:
        sys.exit("the DPO set isn't the Mac's: " + "; ".join(bad))
    data = Path(a.data) if Path(a.data).is_absolute() else CODE / a.data
    raw_train = tr.load_examples(data / "train_pairs.jsonl.gz")
    raw_val = tr.load_examples(data / "validation_pairs.jsonl.gz")
    print(f"base {a.base}: {len(raw_train)} training and {len(raw_val)} validation pairs; beta {BETA}; learning rates "
          f"{', '.join(f'{x:g}' for x in LRS)}; {EPOCHS} epoch of {math.ceil(len(raw_train) / ACCUM)} steps", flush=True)
    if a.dry_run:
        return 0
    if not a.out:
        sys.exit("--out is required")
    model_path = a.model or tl.base_snapshot(a.base)
    from transformers import AutoTokenizer
    enc = tl.encoder(a.base, AutoTokenizer.from_pretrained(model_path))
    train, d1 = usable_pairs([encode_pair(enc, p) for p in raw_train])
    val, d2 = usable_pairs([encode_pair(enc, p) for p in raw_val])
    if d1 or d2:
        print(f"left out {d1} training and {d2} validation pairs (over {MAX_LEN} tokens or no reply tokens)", flush=True)
    meta = {"version": f"research_v2 M1 DPO on {tl.BASE_NAMES[a.base]}", "model": str(model_path), "sft": a.sft,
            "data": str(data), "inputs": str(inputs)}
    print(json.dumps(run(model_path, a.sft, train, val, a.out, a.device, max_steps=a.max_steps, meta=meta)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

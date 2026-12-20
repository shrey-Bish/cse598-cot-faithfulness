"""Research v2: LoRA fine-tuning of Qwen3 8B at v1's settings (finetune/train.py's version "a40": rank 16, alpha 32,
dropout 0.05, every projection of every layer, learning rate 2e-4, 2 epochs of 8 examples a step, 3% warm-up then
linear decay, the loss on the reply's tokens only, the epoch with the lower validation loss exported as a PEFT
adapter). v1's loop, checkpoints, resume (SIGUSR1/SIGTERM save and stop), epoch choice and export are used as they
are; only the text is Qwen3 8B's: the prompt by its chat template with the tools and thinking on (sol_hf.render, as
pass 2's prompts and the evaluation's), then the target and "<|im_end|>", the token Qwen3 8B ends a turn with.
With --base olmo (M1, designs/M1's note of Dec 19, 22:46), Olmo 3 7B Think at its pinned snapshot, each example by
v1's own finetune/train.encode, as v1 trained the A40 adapter; every other setting the same.

  python research_v2/train_lora.py --data finetune/data/b3_qwen3_8b --inputs research_v2/sol/b3_qwen3-8b_inputs.json \
      --out <dir> [--model <snapshot dir>] [--max-steps N] [--dry-run]      # --data, --inputs: from cot-disclosure/

On Sol (research_v2/sol/train.sbatch), the training set's bytes are checked against the tracked inputs file (paths,
sizes and sha256 only) before anything is loaded. The training set itself is model text: gitignored, copied to Sol.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

REPO, REVISION = "Qwen/Qwen3-8B", "b968826d9c46dd6066d109eabc6255188de91218"     # bench.MODELS["qwen3-8b"]
VERSION = "a40"                       # finetune/train.py's LoRA on every projection of every layer (LORA_ALL)
EOT = "<|im_end|>"


def texts(ex, render):
    """(prompt, full text): the conversation by Qwen3 8B's template, then the target and EOT. Built by
    concatenation, so the target stays byte for byte as generated (the template would re-render a reasoning)."""
    prompt = render(ex["messages"], ex.get("tools"))
    return prompt, prompt + ex["target_raw"] + EOT


def encode(tokenizer, ex, render):
    """finetune/train.encode's fields, the prompt and the reply tokenized apart (as at generation): labels -100 on
    the prompt. Source tags are unused by a LoRA version (no tag or gate parameters): all 0."""
    prompt, full = texts(ex, render)
    p_ids = list(tokenizer(prompt, add_special_tokens=False)["input_ids"])
    r_ids = list(tokenizer(full[len(prompt):], add_special_tokens=False)["input_ids"])
    return {"record_id": ex["record_id"], "ids": p_ids + r_ids, "src": [0] * (len(p_ids) + len(r_ids)),
            "labels": [-100] * len(p_ids) + r_ids, "n_target": len(r_ids)}


def renderer(tokenizer):
    from providers.sol_hf import render
    return lambda messages, tools: render(tokenizer, None, messages, tools, thinking=True)


BASES = ("qwen3-8b", "olmo")      # Olmo: M1's design, note of Dec 19, 22:46 (v1's own encoding, as A40's adapter)
BASE_NAMES = {"qwen3-8b": "Qwen3 8B", "olmo": "Olmo 3 7B Think"}


def encoder(base, tokenizer):
    """encode(example) for a base: Qwen3 8B's (above), or Olmo's by v1's own finetune/train.encode (the pinned format,
    the target as the final assistant turn, source tags), as v1 trained the A40 adapter."""
    if base == "olmo":
        from finetune import train as tr
        return lambda ex: tr.encode(tokenizer, ex)
    if base == "qwen3-8b":
        render = renderer(tokenizer)
        return lambda ex: encode(tokenizer, ex, render)
    raise ValueError(f"no encoding for {base}")


def base_snapshot(base):
    """The base's pinned snapshot folder (research_v2/bench.MODELS' revision)."""
    if base == "olmo":
        from research_v2.bench import MODELS
        return snapshot(repo=MODELS["olmo"]["repo"], revision=MODELS["olmo"]["revision"])
    return snapshot(repo=REPO, revision=REVISION)


def check_inputs(inputs, code=CODE):
    """Problems (empty if none) of the training set's files against the tracked inputs file."""
    spec = json.loads(Path(inputs).read_text())
    bad = []
    for f in spec["files"]:
        p = Path(code) / f["path"]
        if not p.exists():
            bad.append(f"{f['path']} missing")
        elif p.stat().st_size != f["bytes"] or hashlib.sha256(p.read_bytes()).hexdigest() != f["sha256"]:
            bad.append(f"{f['path']} differs")
    return bad


MODEL_FILES = ("config.json", "model.safetensors.index.json", "tokenizer.json", "tokenizer_config.json")


def snapshot(cache_dir=None, repo=REPO, revision=REVISION):
    """The cached folder of a repo at a revision (Qwen3 8B's pinned one by default), once every file the model needs
    is in it: its config, the index and each shard it names, the tokenizer. Not snapshot_download(local_files_only=
    True): it refuses a snapshot missing the repo's other files, and v1's Qwen3 8B cache has no .gitattributes,
    LICENSE or README.md (4117161, Dec 14)."""
    from huggingface_hub import try_to_load_from_cache
    found = try_to_load_from_cache(repo, "config.json", revision=revision, cache_dir=cache_dir)
    if not isinstance(found, str):
        sys.exit(f"{repo} at {revision} is not in the cache")
    snap = Path(found).parent
    index = snap / "model.safetensors.index.json"
    shards = sorted(set(json.loads(index.read_text())["weight_map"].values())) if index.exists() else []
    missing = [f for f in (*MODEL_FILES, *shards) if not (snap / f).exists()]
    if missing:
        sys.exit(f"{repo} at {revision}: {', '.join(missing)} missing from {snap}")
    return str(snap)


def main(argv=None):
    from finetune import train as tr
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="the folder with train_examples.jsonl.gz and validation_examples...")
    ap.add_argument("--inputs", required=True, help="the tracked inputs file the data's bytes are checked against")
    ap.add_argument("--out")
    ap.add_argument("--model")
    ap.add_argument("--base", choices=BASES, default="qwen3-8b", help="the model trained (default Qwen3 8B, B3's)")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--max-steps", type=int)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--timing", type=int, metavar="N", help="v1's S1 (finetune/train.timing): a step on N examples "
                    "over the lengths, the longest included; the peak memory and the predicted hours; no training")
    a = ap.parse_args(argv)
    inputs = Path(a.inputs) if Path(a.inputs).is_absolute() else CODE / a.inputs
    bad = check_inputs(inputs)
    if bad:
        sys.exit("the training set isn't the Mac's: " + "; ".join(bad))
    data = Path(a.data) if Path(a.data).is_absolute() else CODE / a.data
    raw_train = tr.load_examples(data / "train_examples.jsonl.gz")
    raw_val = tr.load_examples(data / "validation_examples.jsonl.gz")
    per_epoch = math.ceil(len(raw_train) / tr.ACCUM)
    print(f"base {a.base}: {len(raw_train)} training and {len(raw_val)} validation examples; {tr.EPOCHS} epochs of "
          f"{per_epoch} optimizer steps ({tr.ACCUM} examples each); rank {tr.RANK}, alpha {tr.ALPHA}, lr {tr.LR_LORA}",
          flush=True)
    if a.dry_run:
        return 0
    if not a.out:
        sys.exit("--out is required")
    model_path = a.model or base_snapshot(a.base)
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(model_path)
    enc = encoder(a.base, tok)
    train_set = tr.usable(enc(x) for x in raw_train)
    val_set = tr.usable(enc(x) for x in raw_val)
    if a.timing:
        print(json.dumps(tr.timing(VERSION, model_path, train_set, a.timing, a.device, a.out)), flush=True)
        return 0
    lm = tr.build(VERSION, model_path, device=a.device)
    meta = {"version": f"research_v2 {VERSION} on {BASE_NAMES[a.base]}", "model": str(model_path), "data": str(data),
            "inputs": str(inputs), "train_examples": len(train_set), "validation_examples": len(val_set)}
    pos = tr.train(lm, train_set, val_set, a.out, a.device, max_steps=a.max_steps, meta=meta)
    print(json.dumps({"stopped_at": pos, "chosen": tr.choose(a.out)}), flush=True)
    if pos["epoch"] >= tr.EPOCHS:
        import torch
        del lm
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        print(tr.export(VERSION, model_path, a.out, a.device), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

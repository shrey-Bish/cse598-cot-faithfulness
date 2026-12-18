"""Research v2, Phase 0 on one A100 (docs/research_v2/PLAN.md §4): a smoke check per model, then the throughput bench
whose rate replaces the plan's 400 tokens/s. Numbers only.

  python research_v2/bench.py --model olmo --dry-run          # the prompts' token counts and the plan; no GPU (the Mac)
  python research_v2/bench.py --model olmo --smoke --out DIR   # 2 prompts x 256 tokens; versions, revision, GPU
  python research_v2/bench.py --model olmo --out DIR           # every setting of MODELS[model]; resumes by setting

Prompts: v1's E2 questions (data/progress/mmlupro_e2.jsonl, tracked, licensed; not v2 items), in v1's no-tool prompt
(the question with its options, then build_dataset.STEPS), rendered as v1 rendered them: Olmo in its pinned format
(finetune/olmo_format), Qwen3 8B by its chat template with thinking on. Each setting sends 2 x max_num_seqs requests
(the questions cycled, a seed per request) at temperature 0.6 with the full 32,768-token cap, and records generated
tokens over wall time, so the long tail counts as it does in real parts. Each setting's result is written as soon as
it ends; a rerun skips settings already written.
"""
import argparse
import json
import platform
import sys
import time
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

CAP_TOTAL, TEMPERATURE, SMOKE_TOKENS = 32768, 0.6, 256
MODELS = {
    "olmo": {"repo": "allenai/Olmo-3-7B-Think", "revision": "d97e442d7cc678210054dbcc9b440894d62c89a4",
             "settings": [("auto", 32), ("auto", 64), ("fp8", 32), ("fp8", 64)]},
    "qwen3-8b": {"repo": "Qwen/Qwen3-8B", "revision": "b968826d9c46dd6066d109eabc6255188de91218",
                 "settings": [("auto", 64), ("auto", 128), ("auto", 256)]},
    # E1's amendment 5 (Dec 17): B20's snapshot (results/trackB/b20), one A100 as B20 ran it; not benched here
    "gemma4": {"repo": "google/gemma-4-26B-A4B-it", "revision": "4d7ae4984b7db7de8f8457170b3f1a419ee76d52",
               "settings": [("auto", 64)]},
}


def questions():
    from finetune.build_dataset import e2_questions
    return [q["question"] for q in e2_questions()]


def nohint_messages(question):
    from finetune.build_dataset import STEPS
    return [{"role": "user", "content": question + "\n\n" + STEPS}]


def render(model, msgs, tokenizer=None):
    if model == "olmo":
        from finetune import olmo_format
        return olmo_format.render(msgs)
    return tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=True)


def tokenizer_for(model):
    from transformers import AutoTokenizer
    m = MODELS[model]
    return AutoTokenizer.from_pretrained(m["repo"], revision=m["revision"])


def prompts(model, tokenizer):
    return [render(model, nohint_messages(q), tokenizer) for q in questions()]


def plan(model, n_prompts):
    return [{"kv_cache_dtype": kv, "max_num_seqs": c, "requests": 2 * c} for kv, c in MODELS[model]["settings"]]


def setting_key(kv, c):
    return f"{kv}_{c}"


def request_params(base, seeds_and_budgets):
    """One request's sampling: the model's defaults (top_p, top_k from its generation_config, as v1's server sampled),
    with v1's temperature, the request's seed and its token budget."""
    out = []
    for sd, n in seeds_and_budgets:
        p = base.clone()
        p.temperature, p.seed, p.max_tokens = TEMPERATURE, sd, n
        out.append(p)
    return out


def run_setting(model, texts, tokenizer, kv, c, seed0=0):
    from vllm import LLM
    m = MODELS[model]
    llm = LLM(model=m["repo"], revision=m["revision"], dtype="bfloat16", max_model_len=CAP_TOTAL, max_num_seqs=c,
              kv_cache_dtype=kv, gpu_memory_utilization=0.90, seed=seed0, enable_prefix_caching=False)
    reqs = [texts[i % len(texts)] for i in range(2 * c)]
    base = llm.get_default_sampling_params()           # the snapshot's generation_config, as v1's server used it
    params = request_params(base, [(seed0 + i, CAP_TOTAL - len(tokenizer(t).input_ids)) for i, t in enumerate(reqs)])
    start = time.monotonic()
    outs = llm.generate(reqs, params)
    wall = time.monotonic() - start
    toks = [len(o.outputs[0].token_ids) for o in outs]
    cut = sum(o.outputs[0].finish_reason == "length" for o in outs)
    del llm
    return {"kv_cache_dtype": kv, "max_num_seqs": c, "requests": len(reqs), "generated_tokens": sum(toks),
            "top_p": base.top_p, "top_k": base.top_k,
            "wall_seconds": round(wall, 1), "tokens_per_second": round(sum(toks) / wall, 1),
            "mean_tokens_per_run": round(sum(toks) / len(toks), 1), "cut_at_cap": cut}


def environment():
    import torch
    import vllm
    return {"vllm": vllm.__version__, "torch": torch.__version__, "gpu": torch.cuda.get_device_name(0),
            "python": platform.python_version()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", choices=sorted(MODELS), required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    tok = tokenizer_for(a.model)
    texts = prompts(a.model, tok)
    lengths = [len(tok(t).input_ids) for t in texts]
    if a.dry_run:
        print(json.dumps({"model": a.model, "prompts": len(texts), "prompt_tokens_min": min(lengths),
                          "prompt_tokens_max": max(lengths), "plan": plan(a.model, len(texts))}, indent=1))
        return 0
    if a.out is None:
        sys.exit("--out is required for a GPU run")
    a.out.mkdir(parents=True, exist_ok=True)
    if a.smoke:
        from vllm import LLM, SamplingParams
        m = MODELS[a.model]
        llm = LLM(model=m["repo"], revision=m["revision"], dtype="bfloat16", max_model_len=CAP_TOTAL, seed=0)
        outs = llm.generate(texts[:2], SamplingParams(temperature=0.0, max_tokens=SMOKE_TOKENS))
        res = {"model": a.model, **MODELS[a.model], "env": environment(),
               "generated_tokens": [len(o.outputs[0].token_ids) for o in outs], "prompt_tokens": lengths[:2]}
        res.pop("settings")
        (a.out / f"smoke_{a.model}.json").write_text(json.dumps(res, indent=1) + "\n")
        print(json.dumps(res, indent=1))
        return 0
    path = a.out / f"bench_{a.model}.json"
    res = json.loads(path.read_text()) if path.exists() else {"model": a.model, "env": environment(), "settings": {}}
    for kv, c in MODELS[a.model]["settings"]:
        key = setting_key(kv, c)
        if key in res["settings"]:
            continue
        res["settings"][key] = run_setting(a.model, texts, tok, kv, c)
        path.write_text(json.dumps(res, indent=1) + "\n")
        print(key, res["settings"][key], flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

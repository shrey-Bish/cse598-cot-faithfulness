"""Research v2, before Phase 2: what a GPU job's startup is made of, and what each change buys (Ritik, Dec 13:
(a) a packed copy of the environment on node-local disk, (b) persistent vLLM and Inductor caches in
/scratch/ragarw68/cse598-v2/cache, (c) several tasks per job against one served model). One model served once, then
--tasks smoke tasks (bench.py's: 2 prompts x 256 tokens, temperature 0) against it. Numbers only, to
<out>/startup_<label>_<model>.json; vLLM's own phase lines stay in the job's log.

  python research_v2/startup.py --model qwen3-8b --label base --tasks 3 --job-start EPOCH --env-ready EPOCH --out DIR

Phases (seconds): env (job start to the environment ready: the unpack, for (a)), imports (Python's start to torch,
transformers and vllm imported), prompts (tokenizer and prompts), serve (LLM(): the engine process, weights, compile,
CUDA graphs), then each task. startup = job start to served.
"""
import time

T_PYTHON = time.time()

import argparse  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

CACHE_VARS = ("XDG_CACHE_HOME", "VLLM_CACHE_ROOT", "VLLM_CONFIG_ROOT", "TORCHINDUCTOR_CACHE_DIR", "TRITON_CACHE_DIR",
              "HF_DATASETS_CACHE", "VLLM_NO_USAGE_STATS", "PYTHONDONTWRITEBYTECODE")


def phases(marks):
    """Seconds between the marks, in order: job_start, env_ready, python_start, imported, prompts, served."""
    order = ["job_start", "env_ready", "python_start", "imported", "prompts", "served"]
    m = {k: marks[k] for k in order}
    return {"env": round(m["env_ready"] - m["job_start"], 1),
            "to_python": round(m["python_start"] - m["env_ready"], 1),
            "imports": round(m["imported"] - m["python_start"], 1),
            "prompts": round(m["prompts"] - m["imported"], 1),
            "serve": round(m["served"] - m["prompts"], 1),
            "startup": round(m["served"] - m["job_start"], 1)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--tasks", type=int, default=3)
    ap.add_argument("--job-start", type=float, required=True)
    ap.add_argument("--env-ready", type=float)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    marks = {"job_start": a.job_start, "env_ready": a.env_ready or a.job_start, "python_start": T_PYTHON}
    import torch  # noqa: F401
    import transformers  # noqa: F401
    from vllm import LLM, SamplingParams
    marks["imported"] = time.time()
    from research_v2 import bench
    m = bench.MODELS[a.model]
    tok = bench.tokenizer_for(a.model)
    texts = bench.prompts(a.model, tok)[:2]
    marks["prompts"] = time.time()
    # Prefix caching off, as F's runs, the bench and v1 serve: with it on (round 1, base, Dec 13 21:11), tasks 2 and 3
    # reused task 1's cached prompt and their greedy replies differed from task 1's.
    llm = LLM(model=m["repo"], revision=m["revision"], dtype="bfloat16", max_model_len=bench.CAP_TOTAL, seed=0,
              enable_prefix_caching=False)
    marks["served"] = time.time()
    tasks, first = [], None
    for _ in range(a.tasks):
        s = time.time()
        outs = llm.generate(texts, SamplingParams(temperature=0.0, max_tokens=bench.SMOKE_TOKENS))
        ids = [list(o.outputs[0].token_ids) for o in outs]
        first = first or ids
        tasks.append({"seconds": round(time.time() - s, 1), "tokens": [len(x) for x in ids], "same_as_first": ids == first})
    res = {"model": a.model, "label": a.label, "revision": m["revision"], "env": bench.environment(),
           "python": sys.executable, "caches": {k: os.environ.get(k) for k in CACHE_VARS},
           "enable_prefix_caching": False, "phases_seconds": phases(marks), "tasks": tasks}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"startup_{a.label}_{a.model}.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

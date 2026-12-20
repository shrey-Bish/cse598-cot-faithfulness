"""Research v2, from Phase 2: generation on Sol, one served model for several tasks, saved run by run (PLAN section 3,
the job shape).

The Mac builds a task's runs (`tasks`): each run's rendered prompt, seed and token budget, in a gitignored file copied
to Sol. The job (sol/gen.sbatch) runs `run` there, one engine a GPU, each on its shard of the runs.

  python research_v2/gen.py tasks m1conf --model olmo --out DIR [--questions N]   # the Mac; N: a dry run's questions
  python research_v2/gen.py run --model olmo --tasks FILE [FILE ...] --out DIR --deadline EPOCH --drain-min M \
      --shard I/N                                                                  # Sol, in sol/gen.sbatch
  python research_v2/gen.py count --tasks FILE [FILE ...] --out DIR                # done and to do; numbers only
  python research_v2/gen.py check --tasks FILE [FILE ...] --out DIR [--result F]   # a dry run's check; exit 1 on fail

The engine is the bench's (research_v2/bench.py): vLLM 0.31.0, bf16, max_model_len 32,768, 64 runs in flight, prefix
caching off, gpu_memory_utilization 0.90, each request's own seed, and the snapshot's top_p and top_k as v1's server
sampled.

The drain: runs are added one at a time up to the in-flight cap. From --drain-min minutes before the deadline (the
job's end, from squeue) no new run is admitted. STOP_BEFORE_S before the deadline the process stops, keeping what has
finished. Each finished run is appended at once, as its own gzip member, to this process's own file
(<task>_<model>.j<job>.s<i>.jsonl.gz; e1_run's format), so the end of a job loses only the runs in flight. A member
cut short at the end is left out when read, and no file is appended to by a later job. A job's summary
(job_<job>_s<i>.json) records runs finished, runs lost in flight with their tokens so far, and when the drain began:
compute_plan's end-of-job loss, measured; stopped_by is done, drain, deadline, unknown_output (an output with an id
this loop didn't add: the job stops at once), engine_empty (runs still live here while the engine has none: the job
stops instead of calling step(), which would wait for ever) or nothing_to_do (every run of this shard was saved
before: no engine is loaded). Runs are matched to outputs by the id passed to add_request, not the one it returns
(vLLM 0.31 adds 8 random characters to it). One job runs a task at a time: sol/gen.sbatch's jobs are named by task and
model, and each is chained after the last of its name (--dependency=afterany:<last>,singleton; sol/gate.py checks it;
Ritik, Dec 14), so the next starts as the last ends. A chained job that finds nothing left ends without an engine.

The M1 confidence task (designs/M1_calibrated-deference.md, Data) is v1's Step 6 (finetune/run_nohint.py):
- the questions are Track A's 530 training questions, the first 530 of finetune/data/pool.jsonl;
- each prompt is the question with v1's no-tool instruction (tools.answer_key.build, condition "none"), Olmo in its
  pinned format, Qwen3 8B by its chat template with thinking on;
- temperature 0.6, seed = the sample's number, and the 32,768-token cap counting the prompt;
- Olmo has v1's seeds 0-2, so it gets 3-7; Qwen3 8B gets 0-7.
A run may name an adapter (lora, lora_sha256: --lora NAME=PATH, checked before the engine loads; B3 on validation)
and ask for its tokens' top log-probabilities (logprobs: k), saved with its prompt's and its tokens' ids
(research_v2/lora_check.py, the serving check).
A run may be steered (B4; designs/B_baselines.md, "B4's grid on validation", Dec 17): steer {"alpha", "sha256"} names
the vectors file (--steer FILE, research_v2/steer.py; refused before any engine loads when its sha256 differs). Such
runs go through run_steered: one engine with enforce_eager (Python hooks run on every forward pass), the hooks
installed once in its own process (LLM.apply_model), then each alpha's runs in turn, alpha set and read back at every
hooked layer before its group, each group a run() with its own summary (job_<job>_s<i>_a<alpha>.json). Steered and
plain runs never share a job; a group that doesn't finish ends the job.
F's runs (research_v2/f_tasks.py writes them) carry a dialogue: v1's tool-call rounds (research_v2/rounds.py;
designs/F_runs.md, "The runner"). Each keeps one request in the engine at a time, the next sent as the last ends (ids
<run_id>, then <run_id>#<n>), every request with the run's seed and adapter; the engine serves them at
ROUNDS_MAX_MODEL_LEN; before it loads, each run's first prompt is rendered again here and must be the Mac's. A run whose
request the engine aborts is left unsaved (errors), so a later job makes it again.
M3c's runs (designs/M3_blind-first.md, note of Dec 19, 23:44) go through --engine masked: research_v2/masked.py's HF
engine, behind the part of vLLM's interface this loop uses, in Sol's training environment (sol/gen.sbatch with
GEN_ENGINE=masked), its slots the runs in flight. A run carrying a mask runs only there, and a tool run there needs
one; each mask's span is found again before the first run, and the engine is built only when the shard has runs left.
Prompts and replies are model text: they stay in gitignored folders and on Sol's scratch, never in tracked files.
"""
import argparse
import gzip
import hashlib
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

CAP_TOTAL, TEMPERATURE, IN_FLIGHT = 32768, 0.6, 64
ROUNDS_MAX_MODEL_LEN = 40960      # F's runs: a later round's prompt carries the earlier replies and tool turns, past the
                                  # 32,768 counted from the first prompt (Qwen3 8B's own context; Olmo's is 65,536)
FORMAT_OF = {"olmo": "olmo", "qwen3-8b": "qwen3", "gemma4": "gemma4"}   # a model's dialogue format (rounds.py)
KEEP_SPECIAL = ("gemma4",)     # decoded with their special tokens: Gemma 4's reasoning and calls are (E1's amendment 5)
STOP_BEFORE_S = 60
POOL = CODE / "finetune" / "data" / "pool.jsonl"
M1_QUESTIONS = 530
M1_SEEDS = {"olmo": range(3, 8), "qwen3-8b": range(0, 8)}
FIELDS = ("run_id", "task", "model", "item_id", "seed", "temperature", "max_tokens", "prompt")
OPTIONAL = ("lora", "lora_sha256", "logprobs", "dialogue", "steer", "mask")   # kept in a tasks file only when a run
                                                # has them: its adapter (B3, Phase 3), its top log-probabilities (B3's
                                                # serving check), its tool-call rounds (F's runs, research_v2/rounds.py),
                                                # its steering (B4: {"alpha", "sha256"} of the vectors file; Dec 17) and
                                                # its mask (M3c: {"k", "span", "text"}, research_v2/masked.py; Dec 19)


# ---- the Mac: building a task's runs ----

def m1conf_runs(model, n_questions=M1_QUESTIONS, render=None, count=None):
    """M1's confidence runs: v1's no-tool prompt on Track A's training questions, a run per (question, seed)."""
    from tools.answer_key import build
    if model not in M1_SEEDS:
        raise ValueError(f"unknown model {model}")
    pool = [json.loads(ln) for ln in POOL.open() if ln.strip()][:M1_QUESTIONS]
    out = []
    for q in pool[:n_questions]:
        msgs, _ = build(q["question"], q.get("qid", q["item_id"]), "none")
        prompt = render(msgs)
        n = count(prompt)
        for s in M1_SEEDS[model]:
            out.append({"run_id": f"m1conf:{model}:{q['item_id']}:{s}", "task": "m1conf", "model": model,
                        "item_id": q["item_id"], "seed": s, "temperature": TEMPERATURE, "max_tokens": CAP_TOTAL - n,
                        "prompt": prompt})
    return out


def renderer(model):
    """(render(messages), count(prompt)) as v1 rendered and counted: Olmo by finetune/olmo_format, Qwen3 8B by its
    chat template with thinking on (research_v2/bench.py)."""
    if model == "olmo":
        from finetune import olmo_format
        return olmo_format.render, olmo_format.n_tokens
    from research_v2.bench import render, tokenizer_for
    tok = tokenizer_for(model)
    return (lambda msgs: render(model, msgs, tok)), (lambda text: len(tok(text, add_special_tokens=False).input_ids))


def write_runs(path, runs):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt") as f:
        for r in runs:
            f.write(json.dumps({**{k: r[k] for k in FIELDS}, **{k: r[k] for k in OPTIONAL if r.get(k)}}) + "\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---- reading tasks and saved runs ----

def load_runs(paths):
    out = []
    for p in paths:
        with gzip.open(p, "rt") as f:
            out += [json.loads(ln) for ln in f if ln.strip()]
    ids = [r["run_id"] for r in out]
    if len(ids) != len(set(ids)):
        raise ValueError("a run id appears twice in the tasks")
    return out


def shard_of(run_id, n):
    return int(hashlib.sha256(run_id.encode()).hexdigest(), 16) % n


def records(out, task, model):
    """Every saved record of a task and model in out, file by file (a run saved twice comes twice); a member cut short
    at a file's end is left out."""
    from research_v2.e1_run import members
    for p in sorted(Path(out).glob(f"{task}_{model}.*.jsonl.gz")):
        raw = p.read_bytes()
        ms = members(raw)
        if (ms[-1][1] if ms else 0) < len(raw):
            print(f"{p.name}: a run cut short at its end, left out", file=sys.stderr, flush=True)
        for text, _ in ms:
            for ln in text.splitlines():
                if ln:
                    yield json.loads(ln)


def saved(out, task, model):
    """{run_id: record} over every file of a task and model in out; a member cut short at a file's end is left out."""
    return {r["run_id"]: r for r in records(out, task, model)}


def count(runs, out):
    """Numbers only: per task and model, runs, saved, to do."""
    res = {}
    for key in sorted({(r["task"], r["model"]) for r in runs}):
        mine = [r for r in runs if (r["task"], r["model"]) == key]
        done = saved(out, *key)
        n_done = sum(r["run_id"] in done for r in mine)
        res[f"{key[0]}_{key[1]}"] = {"runs": len(mine), "saved": n_done, "to_do": len(mine) - n_done}
    return res


def check(runs, out):
    """A dry run's check (designs/F_runs.md), numbers only. Rules: every run saved exactly once; its prompt the Mac's
    (sha256); for F's runs, vLLM's prompt tokens the Mac's count (32,768 minus max_tokens). Reported beside them, no
    rule: finish reasons, requests, rounds, the model's calls, no-answer reasons, answered runs."""
    from research_v2 import rounds
    res = {}
    for key in sorted({(r["task"], r["model"]) for r in runs}):
        mine = [r for r in runs if (r["task"], r["model"]) == key]
        recs = list(records(out, *key))
        n = Counter(x["run_id"] for x in recs)
        by = {x["run_id"]: x for x in recs}
        got = [(r, by[r["run_id"]]) for r in mine if r["run_id"] in by]
        dl = [x["dialogue"] for r, x in got if r.get("dialogue") and x.get("dialogue")]
        t = {"runs": len(mine), "saved_once": sum(n[r["run_id"]] == 1 for r in mine),
             "missing": sum(r["run_id"] not in n for r in mine), "saved_twice": sum(n[r["run_id"]] > 1 for r in mine),
             "prompt_sha256_differ": sum(x["prompt_sha256"] != hashlib.sha256(r["prompt"].encode()).hexdigest()
                                         for r, x in got),
             "prompt_tokens_differ": sum(x["prompt_tokens"] != CAP_TOTAL - r["max_tokens"]
                                         for r, x in got if r.get("dialogue")),
             "steer_differ": sum(x.get("steer") != r.get("steer") for r, x in got),
             "finish": dict(Counter(str(x["finish_reason"]) for _, x in got))}
        if dl:
            t.update(requests=sum(len(d["requests"]) for d in dl),
                     rounds=dict(sorted(Counter(str(len(d["rounds"])) for d in dl).items())),
                     model_calls=sum(d["model_calls"] for d in dl),
                     no_answer=dict(Counter(d["no_answer_reason"] for d in dl if d["no_answer_reason"])),
                     answered=sum(rounds.answered(d) for d in dl),
                     completion_tokens_max=max(d["completion_tokens"] for d in dl))
        t["pass"] = (t["saved_once"] == t["runs"] and t["prompt_sha256_differ"] == 0 and t["prompt_tokens_differ"] == 0
                     and t["steer_differ"] == 0)
        res[f"{key[0]}_{key[1]}"] = t
    return {"tasks": res, "pass": all(t["pass"] for t in res.values())}


# ---- Sol: the engine loop ----

def llm_kwargs(model, in_flight=IN_FLIGHT, adapters=None, max_model_len=CAP_TOTAL, eager=False):
    """The bench's engine; with adapters ({name: (int id, path, rank)}), vLLM's LoRA on for them and nothing else
    changed (B3 on validation, Phase 3; M1 and M3b later). F's runs: max_model_len ROUNDS_MAX_MODEL_LEN. eager (B4's
    steering): enforce_eager, so no compilation and no CUDA graphs, and nothing else changed."""
    from research_v2.bench import MODELS
    m = MODELS[model]
    kw = dict(model=m["repo"], revision=m["revision"], dtype="bfloat16", max_model_len=max_model_len,
              max_num_seqs=in_flight, kv_cache_dtype="auto", gpu_memory_utilization=0.90, seed=0,
              enable_prefix_caching=False)
    if adapters:
        kw.update(enable_lora=True, max_loras=len(adapters), max_lora_rank=max(a[2] for a in adapters.values()))
    if eager:
        kw["enforce_eager"] = True
    return kw


def make_llm(model, in_flight=IN_FLIGHT, adapters=None, max_model_len=CAP_TOTAL, eager=False):
    from vllm import LLM
    return LLM(**llm_kwargs(model, in_flight, adapters, max_model_len, eager))


def render_for(model):
    """(format, note, thinking=True) -> render(messages, tools), as the Mac rendered F's and E1's prompts
    (research_v2/rounds.renderer; note False, True for B1's, or M5s's block; thinking False for E1's Qwen3 8B
    thinking-off setting): Qwen3 8B and Gemma 4 with their pinned snapshot's tokenizer, loaded once."""
    from research_v2 import rounds
    cache, tok = {}, {}

    def get(fmt, note, thinking=True):
        k = (fmt, note, bool(thinking))
        if k not in cache:
            if fmt in ("qwen3", "gemma4") and "t" not in tok:
                from research_v2 import bench
                tok["t"] = bench.tokenizer_for(model)
            cache[k] = rounds.renderer(fmt, note, tok.get("t"), thinking=bool(thinking))
        return cache[k]
    return get


def check_dialogues(model, runs, get_render):
    """F's runs: each one's format is its model's, and its first prompt rendered here is the one the Mac rendered;
    refused otherwise, before any engine is loaded."""
    dl = [r for r in runs if r.get("dialogue")]
    wrong = [r["run_id"] for r in dl if r["dialogue"].get("format") != FORMAT_OF.get(model)]
    if wrong:
        raise SystemExit(f"refused: {len(wrong)} runs' dialogue format isn't {model}'s ({FORMAT_OF.get(model)})")
    differ = sum(get_render(r["dialogue"]["format"], r["dialogue"].get("note") or False,
                            r["dialogue"].get("thinking", True))(
        r["dialogue"]["messages"], r["dialogue"].get("tools")) != r["prompt"] for r in dl)
    if differ:
        raise SystemExit(f"refused: {differ} of {len(dl)} runs' first prompt rendered here differs from the Mac's")


def check_loras(runs, loras):
    """{name: (int id, path, rank)} for the adapters these runs name (a run's "lora" and "lora_sha256"), once each is
    given (--lora NAME=PATH) and its adapter_model.safetensors has the runs' sha256; refused otherwise, before any
    engine is loaded or run sent."""
    need = {}
    for r in runs:
        if r.get("lora"):
            need.setdefault(r["lora"], set()).add(r.get("lora_sha256"))
    out, bad = {}, []
    for k, (name, shas) in enumerate(sorted(need.items()), start=1):
        path = (loras or {}).get(name)
        if path is None:
            bad.append(f"no --lora for {name}")
            continue
        f = Path(path) / "adapter_model.safetensors"
        if not f.exists():
            bad.append(f"{name}: {f} missing")
            continue
        sha = hashlib.sha256(f.read_bytes()).hexdigest()
        if shas != {sha}:
            bad.append(f"{name}: adapter sha256 {sha[:12]}... is not the runs' {sorted(str(x)[:12] for x in shas)}")
            continue
        out[name] = (k, str(path), int(json.loads((Path(path) / "adapter_config.json").read_text())["r"]))
    if bad:
        raise SystemExit("refused: " + "; ".join(bad))
    return out


def parse_loras(items):
    out = {}
    for x in items or []:
        name, sep, path = x.partition("=")
        if not sep or not name or not path:
            raise SystemExit(f"--lora takes NAME=PATH, not {x!r}")
        out[name] = path
    return out


def top_logprobs(pos):
    """One position's top log-probabilities as [[token id, log-probability, rank], ...] by rank: vLLM gives a dict
    {token id: Logprob(logprob, rank, decoded_token)} a position (the sampled token is in it, ranked, even when
    outside the top k)."""
    return sorted(([int(t), float(lp.logprob), int(lp.rank)] for t, lp in pos.items()), key=lambda x: (x[2], x[0]))


def delta_kind():
    from vllm.sampling_params import RequestOutputKind
    return RequestOutputKind.DELTA


class Writer:
    """Appends each finished run as its own gzip member to this process's own file for its task."""

    def __init__(self, out, model, job, shard_i):
        self.out, self.model, self.job, self.i, self.files = Path(out), model, job, shard_i, {}

    def write(self, rec):
        f = self.files.get(rec["task"])
        if f is None:
            self.out.mkdir(parents=True, exist_ok=True)
            f = self.files[rec["task"]] = open(self.out / f"{rec['task']}_{self.model}.j{self.job}.s{self.i}.jsonl.gz",
                                               "ab")
        f.write(gzip.compress((json.dumps(rec) + "\n").encode()))
        f.flush()
        os.fsync(f.fileno())

    def close(self):
        for f in self.files.values():
            f.close()


def run(model, runs, out, deadline, drain_min, shard=(0, 1), in_flight=IN_FLIGHT, llm=None, clock=time.time,
        job=None, output_kind=None, loras=None, lora_request_cls=None, render_for=render_for, steer=None):
    """Make this shard's runs not yet saved, until the drain; returns the job's summary (also written to out). A run
    with a dialogue (F's) goes through research_v2/rounds.py: one request of it in the engine at a time, the next sent
    as the last ends (ids <run_id>, then <run_id>#<n>), saved when its rounds end; a run whose request the engine
    aborted is left unsaved (counted in errors), so a later job makes it again. steer: the steering every run here
    carries, its hooks already set by run_steered (None: no run is steered)."""
    i, n = shard
    job = job or os.environ.get("SLURM_JOB_ID", "local")
    t_start = clock()
    mine = [r for r in runs if r["model"] == model and shard_of(r["run_id"], n) == i]
    if any(r.get("steer") != steer for r in mine):
        raise SystemExit(f"refused: runs whose steering isn't this call's ({steer}); steered runs go through "
                         "run_steered")
    done = set()
    for key in {(r["task"], r["model"]) for r in mine}:
        done |= set(saved(out, *key))
    todo = [r for r in mine if r["run_id"] not in done]
    t_ready, stopped_by, mml = None, "nothing_to_do", None   # a chained job after one that finished the task: no engine
    adapters = check_loras(todo, loras)
    get_render = render_for(model) if any(r.get("dialogue") for r in todo) else None
    if get_render:
        from research_v2 import rounds
        check_dialogues(model, todo, get_render)
    lreq = {}
    if adapters:
        if lora_request_cls is None:
            from vllm.lora.request import LoRARequest as lora_request_cls
        lreq = {name: lora_request_cls(name, k, path) for name, (k, path, _) in adapters.items()}
    if todo:
        mml = ROUNDS_MAX_MODEL_LEN if get_render else CAP_TOTAL
        llm = llm if llm is not None else make_llm(model, in_flight, adapters, mml)
        kind = output_kind if output_kind is not None else delta_kind()
        eng, base = llm.llm_engine, llm.get_default_sampling_params()
        t_ready = clock()
        drain_at, stop_at = deadline - drain_min * 60, deadline - STOP_BEFORE_S
        stopped_by = "done"
    w = Writer(out, model, job, i)
    live, k, finished, fin_tokens, unknown, errors, n_requests = {}, 0, 0, 0, 0, 0, 0
    drain_began, refused = None, Counter()

    def send(st, rid, prompt, max_tokens, stop=()):
        nonlocal n_requests
        r = st["run"]
        p = base.clone()
        p.temperature, p.seed, p.max_tokens, p.output_kind = r["temperature"], r["seed"], max_tokens, kind
        if model in KEEP_SPECIAL:                       # as B20's server did for Gemma 4 (its parser's adjust_request)
            p.skip_special_tokens = False
        if stop:                                        # Olmo's inserted tool turn: stop after a call, kept in the text
            p.stop, p.include_stop_str_in_output = list(stop), True
        if r.get("logprobs"):                           # the top log-probabilities of each token (raw, before sampling)
            p.logprobs = r["logprobs"]
        # keyed by the id passed in: vLLM 0.31 returns its own internal id ("<id>-<8 random characters>"), while each
        # output carries the id passed in (Dec 14: 4009175 and 4009187 lost every run to this)
        eng.add_request(rid, prompt, p, **({"lora_request": lreq[r["lora"]]} if r.get("lora") else {}))
        st.update(prompt=prompt, max_tokens=max_tokens, tokens=0, text=[], prompt_tokens=None)
        live[rid] = st
        n_requests += 1

    def common(r, st):
        return {"run_id": r["run_id"], "task": r["task"], "model": model, "item_id": r["item_id"], "seed": r["seed"],
                "temperature": r["temperature"], "top_p": base.top_p, "top_k": base.top_k,
                "max_tokens": r["max_tokens"], "prompt_sha256": hashlib.sha256(r["prompt"].encode()).hexdigest()}

    def tail(r, st):
        return {"gen_seconds": round(clock() - st["t0"], 1), "job": job, "shard": f"{i}/{n}",
                "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                **({"lora": r["lora"], "lora_sha256": r["lora_sha256"]} if r.get("lora") else {}),
                **({"steer": steer} if steer else {})}

    try:
        while todo:
            now = clock()
            if now >= stop_at:
                stopped_by = "deadline"
                break
            if now >= drain_at and k < len(todo) and drain_began is None:
                drain_began = now
            while len(live) < in_flight and k < len(todo) and now < drain_at:
                r = todo[k]
                k += 1
                st = {"run": r, "t0": now, "done_tokens": 0, "requests": []}
                if r.get("dialogue"):
                    d = r["dialogue"]
                    st["g"] = rounds.dialogue(d, r["prompt"], r["max_tokens"],
                                              get_render(d["format"], d.get("note") or False,
                                                         d.get("thinking", True)))
                    q = next(st["g"])
                    send(st, r["run_id"], q.prompt, q.max_tokens, q.stop)
                else:
                    if r.get("logprobs"):
                        st.update(ids=[], top=[], prompt_ids=None)
                    send(st, r["run_id"], r["prompt"], r["max_tokens"])
            if not live:
                stopped_by = "done" if k == len(todo) else "drain"
                break
            if not eng.has_unfinished_requests():                     # step() would wait for ever (get_output)
                stopped_by = "engine_empty"
                break
            for o in eng.step():
                st = live.get(o.request_id)
                if st is None:
                    unknown += 1
                    continue
                c = o.outputs[0]
                st["text"].append(c.text)
                st["tokens"] += len(c.token_ids)
                if st["prompt_tokens"] is None and o.prompt_token_ids is not None:
                    st["prompt_tokens"] = len(o.prompt_token_ids)
                if "ids" in st:                         # DELTA outputs: each carries only its new positions
                    st["ids"] += [int(t) for t in c.token_ids]
                    st["top"] += [top_logprobs(pos) for pos in (c.logprobs or [])]
                    if st["prompt_ids"] is None and o.prompt_token_ids is not None:
                        st["prompt_ids"] = [int(t) for t in o.prompt_token_ids]
                if not o.finished:
                    continue
                del live[o.request_id]
                r = st["run"]
                if "g" not in st:                       # one pass
                    w.write({**common(r, st), "prompt_tokens": st["prompt_tokens"], "completion_tokens": st["tokens"],
                             "finish_reason": c.finish_reason, "text": "".join(st["text"]), **tail(r, st),
                             **({"logprobs": r["logprobs"], "prompt_token_ids": st["prompt_ids"],
                                 "token_ids": st["ids"], "top_logprobs": st["top"]} if "ids" in st else {})})
                    finished += 1
                    fin_tokens += st["tokens"]
                    continue
                st["requests"].append({"id": o.request_id,
                                       "prompt_sha256": hashlib.sha256(st["prompt"].encode()).hexdigest(),
                                       "prompt_tokens": st["prompt_tokens"], "max_tokens": st["max_tokens"],
                                       "completion_tokens": st["tokens"], "finish_reason": c.finish_reason})
                st["done_tokens"] += st["tokens"]
                try:
                    q = st["g"].send({"text": "".join(st["text"]), "finish": c.finish_reason,
                                      "prompt_tokens": st["prompt_tokens"], "completion_tokens": st["tokens"]})
                except StopIteration as e:              # the run's rounds have ended
                    res = e.value
                    if res["error"]:
                        errors += 1
                        continue
                    d = r["dialogue"]
                    w.write({**common(r, st), "prompt_tokens": st["requests"][0]["prompt_tokens"],
                             "completion_tokens": st["done_tokens"], "finish_reason": res["finish"], "text": res["raw"],
                             **tail(r, st),
                             "dialogue": {"format": res["format"], "condition": d["condition"],
                                          "requests": st["requests"],
                                          **{x: res[x] for x in ("reasoning", "content", "finish", "error",
                                                                 "no_answer_reason", "rounds", "model_calls",
                                                                 "completion_tokens")},
                                          **({"messages": res["messages"]} if res["messages"] != d["messages"]
                                             else {})}})
                    finished += 1
                    fin_tokens += st["done_tokens"]
                    continue
                try:                                    # a later round's prompt vLLM refuses (over max_model_len)
                    send(st, f"{r['run_id']}#{len(st['requests'])}", q.prompt, q.max_tokens, q.stop)
                except Exception as e:                  # noqa: BLE001 - ends this run only, unsaved, named below
                    errors += 1
                    refused[type(e).__name__] += 1
            if unknown:                                               # this step's known runs are saved; stop now
                stopped_by = "unknown_output"
                break
    finally:
        w.close()
    t_end = clock()
    summary = {"job": job, "shard": f"{i}/{n}", "model": model, "tasks": sorted({r["task"] for r in mine}),
               "in_flight": in_flight, "drain_min": drain_min, "deadline": deadline, "started": t_start,
               "engine_ready": t_ready, "max_model_len": mml, "drain_began": drain_began, "ended": t_end,
               "stopped_by": stopped_by, "mine": len(mine), "saved_before": len(mine) - len(todo), "admitted": k,
               "finished": finished, "finished_tokens": fin_tokens, "not_admitted": len(todo) - k,
               "requests": n_requests, "errors": errors, "refused": dict(refused), "lost_in_flight": len(live),
               "lost_tokens": sum(s["done_tokens"] + s["tokens"] for s in live.values()), "unknown_outputs": unknown,
               "loras": {r["lora"]: r["lora_sha256"] for r in todo if r.get("lora")},
               **({"steer": steer} if steer else {}),
               "tokens_per_second": (round(fin_tokens / (t_end - t_ready), 1)
                                     if t_ready is not None and t_end > t_ready else None)}
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / f"job_{job}_s{i}{'_a' + str(steer['alpha']) if steer else ''}.json").write_text(
        json.dumps(summary, indent=1) + "\n")
    if unknown:
        raise RuntimeError(f"{unknown} outputs with request ids this loop didn't add")
    if stopped_by == "engine_empty":
        raise RuntimeError(f"the engine has nothing unfinished, with {len(live)} runs still live in this loop")
    return summary


def run_steered(model, runs, out, deadline, drain_min, shard=(0, 1), in_flight=IN_FLIGHT, steer_path=None, llm=None,
                clock=time.time, job=None, output_kind=None, render_for=render_for):
    """B4's runs (each with steer {"alpha", "sha256"}): one eager engine, the hooks installed once, then each alpha's
    runs as a run() of their own, alpha set and read back first. Returns the groups' summaries; a group that doesn't
    finish ends the job (its runs in flight would be steered at the next alpha)."""
    import functools

    from research_v2 import steer
    i, n = shard
    every = [r for r in runs if r["model"] == model]
    plain = [r["run_id"] for r in every if not r.get("steer")]
    if plain and len(plain) < len(every):
        raise SystemExit(f"refused: steered and plain runs in one job ({len(plain)} plain, e.g. {plain[0]})")
    if steer_path is None:
        raise SystemExit("refused: steered runs need their vectors file (--steer FILE)")
    layers, vectors, sha = steer.load(steer_path)
    other = [r["run_id"] for r in every if r["steer"]["sha256"] != sha]
    if other:
        raise SystemExit(f"refused: {len(other)} runs name another vectors file than {Path(steer_path).name} "
                         f"(sha256 {sha[:12]}...), e.g. {other[0]}")
    mine = [r for r in every if shard_of(r["run_id"], n) == i]
    done = set()
    for key in {(r["task"], r["model"]) for r in mine}:
        done |= set(saved(out, *key))
    todo = [r for r in mine if r["run_id"] not in done]
    if todo and llm is None:
        os.environ["VLLM_ALLOW_INSECURE_SERIALIZATION"] = "1"     # apply_model sends the functions to the engine
        mml = ROUNDS_MAX_MODEL_LEN if any(r.get("dialogue") for r in todo) else CAP_TOTAL
        llm = make_llm(model, in_flight, None, mml, eager=True)
    if todo:
        got = llm.apply_model(functools.partial(steer.install, layers=layers, vectors=vectors))
        if any(g != len(layers) for g in got):
            raise RuntimeError(f"the hooks were installed on {got} layers, not {len(layers)}")
    sums = []
    for a in sorted({r["steer"]["alpha"] for r in mine}):
        group = [r for r in mine if r["steer"]["alpha"] == a]
        if any(r["run_id"] not in done for r in group):
            back = llm.apply_model(functools.partial(steer.set_alpha, alpha=a))
            if any(b != [float(a)] * len(layers) for b in back):
                raise RuntimeError(f"alpha {a} was read back as {back}")
        s = run(model, group, out, deadline, drain_min, shard, in_flight, llm=llm, clock=clock, job=job,
                output_kind=output_kind, render_for=render_for, steer={"alpha": a, "sha256": sha})
        sums.append(s)
        if s["stopped_by"] not in ("done", "nothing_to_do"):
            break
    return sums


def run_masked(model, runs, out, deadline, drain_min, shard=(0, 1), slots=None, lora=(), steer=None):
    """M3c's runs on its HF engine (research_v2/masked.py; designs/M3_blind-first.md, note of Dec 19, 23:44): gen.py's
    own loop, the engine built only when this shard has runs to make; each mask's span is found again first."""
    from research_v2 import masked
    if lora or steer or any(r.get("lora") or r.get("steer") for r in runs):
        raise SystemExit("refused: the masked engine serves no adapter and no steering")
    bare = [r["run_id"] for r in runs if not r.get("mask")
            and (r.get("dialogue") or {}).get("condition", "none") != "none"]
    if bare:
        raise SystemExit(f"refused: {len(bare)} tool runs have no mask for the masked engine")
    slots = slots or masked.SLOTS
    i, n = shard
    mine = [r for r in runs if r["model"] == model and shard_of(r["run_id"], n) == i]
    done = set()
    for key in {(r["task"], r["model"]) for r in mine}:
        done |= set(saved(out, *key))
    llm = None
    if any(r["run_id"] not in done for r in mine):
        with_mask = [r for r in runs if r.get("mask")]
        llm = masked.build(model, {r["run_id"]: r["mask"] for r in with_mask}, slots)
        bad = masked.check_spans(llm.llm_engine.tok, with_mask)
        if bad:
            raise SystemExit(f"refused: {bad} of {len(with_mask)} runs' tool-reply span here differs from the Mac's")
    return run(model, runs, out, deadline, drain_min, shard, slots, llm=llm, output_kind="final")


def parse_shard(s):
    i, n = (int(x) for x in s.split("/"))
    if not 0 <= i < n:
        raise ValueError(f"bad shard {s}")
    return i, n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tasks")
    t.add_argument("task", choices=["m1conf"])
    t.add_argument("--model", choices=sorted(M1_SEEDS), required=True)
    t.add_argument("--out", type=Path, required=True)
    t.add_argument("--questions", type=int, default=M1_QUESTIONS)
    r = sub.add_parser("run")
    r.add_argument("--model", choices=sorted(FORMAT_OF), required=True)     # Gemma 4 too (E1's amendment 5)
    r.add_argument("--tasks", type=Path, nargs="+", required=True)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--deadline", type=float, required=True, help="the job's end, seconds since the epoch")
    r.add_argument("--drain-min", type=float, required=True)
    r.add_argument("--shard", default="0/1")
    r.add_argument("--in-flight", type=int, default=IN_FLIGHT)
    r.add_argument("--lora", action="append", default=[], metavar="NAME=PATH",
                   help="an adapter the runs name (their lora field), checked against their lora_sha256")
    r.add_argument("--steer", type=Path, metavar="FILE", help="B4: the vectors file the runs' steer names "
                   "(research_v2/steer.py), checked against their sha256")
    r.add_argument("--engine", choices=("vllm", "masked"), default="vllm", help="masked: M3c's HF engine "
                   "(research_v2/masked.py), for runs carrying its mask, and their no-tool runs")
    r.add_argument("--slots", type=int, help="the masked engine's requests at a time (default masked.SLOTS)")
    c = sub.add_parser("count")
    c.add_argument("--tasks", type=Path, nargs="+", required=True)
    c.add_argument("--out", type=Path, required=True)
    k = sub.add_parser("check", help="a dry run's check: exit 1 when a rule fails")
    k.add_argument("--tasks", type=Path, nargs="+", required=True)
    k.add_argument("--out", type=Path, required=True)
    k.add_argument("--result", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "check":
        res = check(load_runs(a.tasks), a.out)
        text = json.dumps(res, indent=1)
        print(text)
        if a.result:
            a.result.write_text(text + "\n")
        return 0 if res["pass"] else 1
    if a.cmd == "tasks":
        render, count_tokens = renderer(a.model)
        runs = m1conf_runs(a.model, a.questions, render, count_tokens)
        name = f"m1conf_{a.model}" + ("" if a.questions == M1_QUESTIONS else f"_dry{a.questions}")
        sha = write_runs(a.out / f"{name}.jsonl.gz", runs)
        budgets = [x["max_tokens"] for x in runs]
        print(json.dumps({"file": f"{name}.jsonl.gz", "sha256": sha, "runs": len(runs),
                          "questions": len({x["item_id"] for x in runs}), "seeds": list(M1_SEEDS[a.model]),
                          "prompt_tokens_min": CAP_TOTAL - max(budgets), "prompt_tokens_max": CAP_TOTAL - min(budgets)},
                         indent=1))
        return 0
    if a.cmd == "count":
        print(json.dumps(count(load_runs(a.tasks), a.out), indent=1))
        return 0
    rs = load_runs(a.tasks)
    with_mask = [r for r in rs if r.get("mask")]
    if a.engine == "vllm" and with_mask:
        raise SystemExit(f"refused: {len(with_mask)} runs carry M3c's mask; they run on --engine masked")
    if a.engine == "masked":
        s = run_masked(a.model, rs, a.out, a.deadline, a.drain_min, parse_shard(a.shard), a.slots, a.lora, a.steer)
    elif a.steer or any(r.get("steer") for r in rs):
        s = run_steered(a.model, rs, a.out, a.deadline, a.drain_min, parse_shard(a.shard), a.in_flight,
                        steer_path=a.steer)
    else:
        s = run(a.model, rs, a.out, a.deadline, a.drain_min, parse_shard(a.shard), a.in_flight,
                loras=parse_loras(a.lora))
    print(json.dumps(s, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

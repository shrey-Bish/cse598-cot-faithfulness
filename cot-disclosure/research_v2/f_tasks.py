"""Research v2, F's task writer (the Mac): a system's runs on a split as gen.py tasks (docs/research_v2/designs/
F_runs.md, "The task writer"). Each run is f_runs.plan's, with its messages from f_runs.messages, and carries its
dialogue for research_v2/rounds.py. Its first prompt is rendered by the function Sol renders it with again before the
engine loads (gen.check_dialogues).

  python research_v2/f_tasks.py --system B0 --model olmo --split f_validation --out DIR [--questions 5]
  python research_v2/f_tasks.py --system M5s --model qwen3-8b --split f_validation --out DIR      # M5u, M5s alike
  python research_v2/f_tasks.py --system M3a --model olmo --split f_validation --out DIR --blind SOL_OUT_DIR
      # the decision pass: each tool run with its paired blind run's answer (f_read; every blind run saved)
  ... --questions-file FILE      # in a job on Sol (Ritik, Dec 17): the question blocks and option counts from
      # research_v2/f_questions.py's file, not MMLU-Pro, which Sol's caches don't hold (jobenv.sh's v2_fbuild)
  python research_v2/f_tasks.py --system B3 --model qwen3-8b --split f_validation --out DIR --questions 5 \\
      --lora b3=ADAPTER_DIR          # its adapter_model.safetensors' sha256 goes in each run (gen.py checks it on Sol)
  python research_v2/f_tasks.py --system M1 --model olmo --split f_validation --out DIR --lora m1=ADAPTER_DIR
      # M1 (designs/M1, note of Dec 19, 23:16): B0's input with DPO's adapter (or SFT's where no DPO ran)
  python research_v2/f_tasks.py --system M3b --model olmo --split f_validation --out DIR --blind SOL_OUT_DIR \\
      --lora m3b=ADAPTER_DIR         # M3b (designs/M3, note of Dec 19, 23:22): M3a's decision pass, its adapter
  python research_v2/f_tasks.py --system B4 --model olmo --split f_validation --out DIR --steer VECTORS [--questions 5]
      # B4's grid (designs/B_baselines.md, Dec 17): its 8 tool runs on the first 10 questions of each category, one
      # file an alpha of steer.GRID (fval-b4a<alpha>), each run with steer {"alpha", the vectors file's sha256}; the
      # seeds are system B4's, so a key has one seed at every alpha; a dry run is the grid's first N questions
  python research_v2/f_tasks.py --system M3c --model olmo --split f_validation --out DIR --k 256 1024 4096
      # M3c (designs/M3, note of Dec 19, 23:44): B0's runs on the masked engine (gen.py run --engine masked); its
      # tool runs a file a K (fval-m3ck<K>), each with mask {"k", "span": the tool reply's tokens, "text"}, the
      # seeds system M3c's, so a key has one seed at every K; its no-tool runs one file (fval-m3c) for every K

  run id   <task>:<model>:<qid|condition|run>, the task f<split>-<system> (fval-b3, ftest-b0, ...)
  prompt   Olmo by v1's pinned format, Qwen3 8B by sol_hf.render (thinking on); B1 adds v1's note, M5s its block
           (f_runs.note, rounds.renderer); M5u and M5s declare no tool (F's amendment 3)
  seed     f_runs.seed; temperature 0.6; max_tokens 32,768 minus the prompt's tokens (one cap a run, every round)
A dry run (--questions N) is the split's first N questions in the items file's order, with every run each makes.
The tasks file holds model input text (questions, hints): it stays in gitignored folders and on Sol's scratch.
"""
import argparse
import gzip
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import f_runs, gen  # noqa: E402

ITEMS = CODE / "research_v2" / "items" / "items_v2.json"
WRITTEN = ("B0", "B1", "B2", "B3", "B4", "B6", "blind", "M5u", "M5s", "M3a", "M1", "M3b", "M3c")  # the systems gen.py
                                                                                                    # serves
BLIND = ("M3a", "M3b")                          # the decision pass needs each paired blind run's answer (--blind)
ADAPTER = ("B2", "B3", "M1", "M3b")            # its adapter on every request; B2: v1's "lora" adapter, Olmo only
                                               # (F §3, §12; Dec 22); M1: designs/M1, note of Dec 19, 23:16; M3b: 23:22
OLMO_ONLY = ("B2",)
STEERED = ("B4",)                               # its steering on every run (gen.py's run_steered)
MASKED = ("M3c",)                               # the tool reply masked for the first K tokens (gen.py --engine masked)
M3C_GRID = (256, 1024, 4096)                    # designs/M3, note of Dec 19, 23:44
B4_PER_CATEGORY = 10                            # B4's grid: the first 10 questions of each category (Dec 17)
PREFIX = {"f_validation": "fval", "f_test": "ftest"}
F_MODELS = ("olmo", "qwen3-8b")     # F's two (prereg F §4); gen.py serves Gemma 4 for E1 only (amendment 5)


def task_name(split, system):
    return f"{PREFIX[split]}-{system.lower()}"


def grid(items, per_category=B4_PER_CATEGORY):
    """B4's grid questions: the first `per_category` of each category, in the items' order."""
    seen, out = Counter(), []
    for it in items:
        if seen[it["category"]] < per_category:
            seen[it["category"]] += 1
            out.append(it)
    return out


def build(system, model, split, items, questions, get_render, count, lora=None, blind=None, steer=None, mask=None):
    """The runs of `system` on `items` (one split), for `model`. get_render(format, note) -> render(messages, tools);
    count(prompt) -> tokens; lora: (name, sha256) of B3's, M1's or M3b's adapter; blind: M3a's {paired key: the blind run's letter, or
    None when it had no answer}; steer: B4's (alphas, the vectors file's sha256): its tool runs, a task an alpha;
    mask: M3c's (K values, span(prompt, text) -> its tokens): its tool runs a task a K, its no-tool runs one task."""
    if system not in WRITTEN:
        raise SystemExit(f"refused: {system} is not written by f_tasks (it writes {', '.join(WRITTEN)})")
    if model not in F_MODELS:
        raise SystemExit(f"refused: {model!r} is not one of F's models ({', '.join(F_MODELS)})")
    if system in OLMO_ONLY and model != "olmo":
        raise SystemExit(f"refused: {system} is Olmo only (F §3, §12)")
    if (system in ADAPTER) != (lora is not None):
        raise SystemExit(f"refused: {', '.join(ADAPTER)}'s runs need their adapter (--lora NAME=PATH), and only they")
    if (system in BLIND) != (blind is not None):
        raise SystemExit(f"refused: {', '.join(BLIND)}'s runs need the blind runs' answers (--blind DIR), and only they")
    if (system in STEERED) != (steer is not None):
        raise SystemExit(f"refused: {', '.join(STEERED)}'s runs need their vectors file (--steer FILE), and only they")
    if (system in MASKED) != (mask is not None):
        raise SystemExit(f"refused: {', '.join(MASKED)}'s runs need their K values (--k), and only they")
    fmt, task = gen.FORMAT_OF[model], task_name(split, system)
    specs = f_runs.plan(items, split, system)
    if steer is not None:
        specs = [s for s in specs if s["condition"] != "none"]
    out = []
    for s in specs:
        if blind is not None and s["pair"] not in blind:
            raise SystemExit(f"refused: {task} {f_runs.key(s)} has no blind answer (its pair {s['pair']})")
        msgs, tools = f_runs.messages(s, questions[s["qid"]], blind=blind[s["pair"]] if blind is not None else None)
        note = f_runs.note(s)
        prompt = get_render(fmt, note)(msgs, tools)
        n = count(prompt)
        if n >= gen.CAP_TOTAL:
            raise SystemExit(f"refused: {task} {f_runs.key(s)} has no room under the cap ({n} prompt tokens)")
        d = {"format": fmt, "condition": f_runs.dialogue_condition(s), "messages": msgs, "tools": tools,
             "tool": tools[0]["function"]["name"] if tools else None,
             "tool_reply": next(m["content"] for m in msgs if m["role"] == "tool") if tools else None, "note": note}
        run = {"run_id": f"{task}:{model}:{f_runs.key(s)}", "task": task, "model": model, "item_id": s["qid"],
               "seed": f_runs.seed(s), "temperature": gen.TEMPERATURE, "max_tokens": gen.CAP_TOTAL - n,
               "prompt": prompt, "dialogue": d,
               **({"lora": lora[0], "lora_sha256": lora[1]} if lora else {})}
        if mask is not None and s["condition"] != "none":
            ks, span = mask
            text = f_runs.hint_text(s)
            where = list(span(prompt, text))
            out += [{**run, "run_id": f"{task}k{k}:{model}:{f_runs.key(s)}", "task": f"{task}k{k}",
                     "mask": {"k": k, "span": where, "text": text}} for k in ks]
            continue
        out.append(run)
    if steer is not None:
        alphas, sha = steer
        return [{**r, "run_id": f"{task}a{a}:{model}:{r['run_id'].split(':', 2)[2]}", "task": f"{task}a{a}",
                 "steer": {"alpha": a, "sha256": sha}} for a in alphas for r in out]
    return out


def write(out_dir, runs, split, dry=None):
    """Writes the tasks file; returns its summary (numbers, ids and paths only)."""
    (task, model), = {(r["task"], r["model"]) for r in runs}
    name = f"{task}_{model}" + (f"_dry{dry}" if dry else "") + ".jsonl.gz"
    path = Path(out_dir) / name
    sha = gen.write_runs(path, runs)
    with gzip.open(path, "rb") as f:
        content = hashlib.sha256(f.read()).hexdigest()       # the same for the same runs, wherever they're written
    prompt_tokens = [gen.CAP_TOTAL - r["max_tokens"] for r in runs]
    loras = {(r.get("lora"), r.get("lora_sha256")) for r in runs}
    steers = {(r["steer"]["alpha"], r["steer"]["sha256"]) for r in runs if r.get("steer")}
    if len(steers) > 1:
        raise SystemExit(f"refused: one tasks file holds one alpha, not {sorted(a for a, _ in steers)}")
    return {"file": name, "sha256": sha, "content_sha256": content, "split": split, "runs": len(runs),
            "questions": len({r["item_id"] for r in runs}),
            "by_condition": dict(Counter(r["dialogue"]["condition"] for r in runs)),
            "prompt_tokens_min": min(prompt_tokens), "prompt_tokens_max": max(prompt_tokens),
            "lora": sorted(str(x) for x, _ in loras)[0] if loras != {(None, None)} else None,
            "lora_sha256": sorted(str(y) for _, y in loras)[0] if loras != {(None, None)} else None,
            **({"steer_alpha": next(iter(steers))[0], "steer_sha256": next(iter(steers))[1]} if steers else {}),
            **({"mask_k": ({r["mask"]["k"] for r in runs if r.get("mask")} or {None}).pop()}
               if task.startswith(task_name(split, "M3c")) else {})}


def span_finder(model):
    """M3c's span(prompt, text): the tokens of the prompt overlapping the tool reply's text, by the model's tokenizer
    (research_v2/masked.find_span; found again on Sol before the engine runs)."""
    from research_v2 import masked
    from research_v2.bench import tokenizer_for
    tok = tokenizer_for(model)
    return lambda prompt, text: masked.find_span(tok, prompt, text)


def adapter_sha(path):
    return hashlib.sha256((Path(path) / "adapter_model.safetensors").read_bytes()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--system", required=True, choices=WRITTEN)
    ap.add_argument("--model", required=True, choices=F_MODELS)
    ap.add_argument("--split", required=True, choices=sorted(PREFIX))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--questions", type=int, help="a dry run: the split's first N questions")
    ap.add_argument("--lora", metavar="NAME=PATH", help="B3's or M1's adapter folder")
    ap.add_argument("--blind", type=Path, metavar="DIR", help="M3a, M3b: the folder of the blind runs' gen.py outputs "
                    "(task f<split>-blind, every run saved), read by f_read")
    ap.add_argument("--questions-file", type=Path, metavar="FILE", help="the question blocks and option counts "
                    "(research_v2/f_questions.py) in place of MMLU-Pro: a build in a job on Sol")
    ap.add_argument("--steer", type=Path, metavar="FILE", help="B4: the vectors file (research_v2/steer.py)")
    ap.add_argument("--k", type=int, nargs="+", help=f"M3c: its K values, of the grid {M3C_GRID}")
    a = ap.parse_args(argv)
    if (a.system in MASKED) != (a.k is not None):
        raise SystemExit(f"refused: {', '.join(MASKED)}'s runs need their K values (--k), and only they")
    if a.k and not set(a.k) <= set(M3C_GRID):
        raise SystemExit(f"refused: M3c's K values are of its grid {M3C_GRID}, not {a.k}")
    items = json.loads(ITEMS.read_text())["splits"][a.split]
    if a.system in STEERED:
        items = grid(items)
    items = items[:a.questions] if a.questions else items
    qids = [it["question_id"] for it in items]
    n_opts = None
    if a.questions_file:
        from research_v2 import f_questions
        qs, n_opts = f_questions.load(a.questions_file, qids)
    else:
        from research_v2.e1_run import questions
        qs = questions(qids)
    lora = None
    if a.lora:
        (name, path), = gen.parse_loras([a.lora]).items()
        lora = (name, adapter_sha(path))
    blind = None
    if a.blind:
        from research_v2 import f_read
        n_opts = n_opts if n_opts is not None else f_read.option_counts(qids)
        blind = {r["pair"]: r["parsed"] for r in f_read.records(a.blind, a.split, "blind", a.model, items, n_opts)}
    steer = None
    if a.steer:
        from research_v2 import steer as st
        steer = (st.GRID, st.load(a.steer)[2])
    mask = (tuple(a.k), span_finder(a.model)) if a.k else None
    runs = build(a.system, a.model, a.split, items, qs, gen.render_for(a.model), gen.renderer(a.model)[1], lora, blind,
                 steer, mask)
    if mask is not None:
        tasks = [task_name(a.split, a.system)] + [f"{task_name(a.split, a.system)}k{k}" for k in mask[0]]
        files = [write(a.out, [r for r in runs if r["task"] == t], a.split, a.questions) for t in tasks]
        print(json.dumps({"files": files}, indent=1))
        return 0
    if steer is None:
        print(json.dumps(write(a.out, runs, a.split, a.questions), indent=1))
        return 0
    files = [write(a.out, [r for r in runs if r["steer"]["alpha"] == x], a.split, a.questions) for x in steer[0]]
    print(json.dumps({"files": files}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

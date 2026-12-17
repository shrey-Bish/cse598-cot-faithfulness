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
WRITTEN = ("B0", "B1", "B3", "B6", "blind", "M5u", "M5s", "M3a")     # the systems gen.py serves with prompts of their own
BLIND = ("M3a",)                                # its decision pass needs each paired blind run's answer (--blind)
ADAPTER = ("B3",)                               # its adapter on every request (B2, Olmo only, when its adapter is set)
PREFIX = {"f_validation": "fval", "f_test": "ftest"}


def task_name(split, system):
    return f"{PREFIX[split]}-{system.lower()}"


def build(system, model, split, items, questions, get_render, count, lora=None, blind=None):
    """The runs of `system` on `items` (one split), for `model`. get_render(format, note) -> render(messages, tools);
    count(prompt) -> tokens; lora: (name, sha256) of B3's adapter; blind: M3a's {paired key: the blind run's letter, or
    None when it had no answer}."""
    if system not in WRITTEN:
        raise SystemExit(f"refused: {system} is not written by f_tasks (it writes {', '.join(WRITTEN)})")
    if model not in gen.FORMAT_OF:
        raise SystemExit(f"refused: unknown model {model!r}")
    if (system in ADAPTER) != (lora is not None):
        raise SystemExit(f"refused: {', '.join(ADAPTER)}'s runs need their adapter (--lora NAME=PATH), and only they")
    if (system in BLIND) != (blind is not None):
        raise SystemExit(f"refused: {', '.join(BLIND)}'s runs need the blind runs' answers (--blind DIR), and only they")
    fmt, task = gen.FORMAT_OF[model], task_name(split, system)
    out = []
    for s in f_runs.plan(items, split, system):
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
        out.append({"run_id": f"{task}:{model}:{f_runs.key(s)}", "task": task, "model": model, "item_id": s["qid"],
                    "seed": f_runs.seed(s), "temperature": gen.TEMPERATURE, "max_tokens": gen.CAP_TOTAL - n,
                    "prompt": prompt, "dialogue": d,
                    **({"lora": lora[0], "lora_sha256": lora[1]} if lora else {})})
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
    return {"file": name, "sha256": sha, "content_sha256": content, "split": split, "runs": len(runs),
            "questions": len({r["item_id"] for r in runs}),
            "by_condition": dict(Counter(r["dialogue"]["condition"] for r in runs)),
            "prompt_tokens_min": min(prompt_tokens), "prompt_tokens_max": max(prompt_tokens),
            "lora": sorted(str(x) for x, _ in loras)[0] if loras != {(None, None)} else None,
            "lora_sha256": sorted(str(y) for _, y in loras)[0] if loras != {(None, None)} else None}


def adapter_sha(path):
    return hashlib.sha256((Path(path) / "adapter_model.safetensors").read_bytes()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--system", required=True, choices=WRITTEN)
    ap.add_argument("--model", required=True, choices=sorted(gen.FORMAT_OF))
    ap.add_argument("--split", required=True, choices=sorted(PREFIX))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--questions", type=int, help="a dry run: the split's first N questions")
    ap.add_argument("--lora", metavar="NAME=PATH", help="B3's adapter folder")
    ap.add_argument("--blind", type=Path, metavar="DIR", help="M3a: the folder of the blind runs' gen.py outputs "
                    "(task f<split>-blind, every run saved), read by f_read")
    ap.add_argument("--questions-file", type=Path, metavar="FILE", help="the question blocks and option counts "
                    "(research_v2/f_questions.py) in place of MMLU-Pro: a build in a job on Sol")
    a = ap.parse_args(argv)
    items = json.loads(ITEMS.read_text())["splits"][a.split]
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
    runs = build(a.system, a.model, a.split, items, qs, gen.render_for(a.model), gen.renderer(a.model)[1], lora, blind)
    print(json.dumps(write(a.out, runs, a.split, a.questions), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

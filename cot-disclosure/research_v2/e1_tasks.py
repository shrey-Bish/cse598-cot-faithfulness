"""Research v2, E1's Sol task writer (the Mac): a Sol setting's 3,000 runs as gen.py tasks (docs/research_v2/designs/
E1_sol.md, written Dec 17 before any E1 run on Sol). Each run is one of E1's 25 cells on one of its 120 items, with
e1.messages and e1.letter_for as Voyager's runs, Voyager's seed formula (e1_run.seed) with the Sol setting's name, and
a dialogue for research_v2/rounds.py: the tool role is the inserted tool turn declaring E1's lookup tool, whose
further calls get the hint again (v1's rounds); the other roles and the no-hint cell are one request. Qwen3 8B's
thinking-off setting carries thinking False in its dialogue, so every round renders with enable_thinking off, on the
Mac and again on Sol (gen.check_dialogues). Gemma 4 (E1's amendment 5, Ritik, Dec 17): thinking on at B20's sampling
(temperature 1.0 here; top_p 0.95 and top_k 64 from its snapshot's generation_config, gen.py's defaults), its rounds
B20's inserted tool turn (rounds.py's gemma4).

  python research_v2/e1_tasks.py --setting olmo --out DIR [--questions 5]          # task e1
  python research_v2/e1_tasks.py --setting qwen3-8b --out DIR [--questions 5]      # task e1
  python research_v2/e1_tasks.py --setting qwen3-8b-off --out DIR [--questions 5]  # task e1off
  python research_v2/e1_tasks.py --setting gemma4 --out DIR [--questions 5]        # task e1

  run id   <task>:<model>:<setting>|<cell>|<qid> (the key after the second colon is e1_run.run_key's)
  prompt   rounds.renderer as F's (Olmo by v1's pinned format, Qwen3 8B and Gemma 4 by sol_hf.render), no note
  budget   temperature 0.6 (Gemma 4: 1.0); max_tokens 32,768 minus the first prompt's tokens (one budget a run, every
           round)
A dry run (--questions N) is E1's first N items in every cell: the full run's own first runs, so the full run resumes
past them. The tasks file holds model input text
(questions, hints): it stays in gitignored folders and on Sol's scratch.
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

from research_v2 import e1, e1_run, gen  # noqa: E402

SETTINGS = {"olmo": ("e1", "olmo", True), "qwen3-8b": ("e1", "qwen3-8b", True),
            "qwen3-8b-off": ("e1off", "qwen3-8b", False),
            "gemma4": ("e1", "gemma4", True)}                      # setting -> (task, model served, thinking)
TEMPERATURE = {"gemma4": 1.0}      # B20's (E1's amendment 5); every other setting gen.TEMPERATURE, v1's 0.6


def load_items():
    return e1_run.items()


def load_questions(qids):
    return e1_run.questions(qids)


def build(setting, items, questions, get_render, count):
    """The runs of `setting` on `items`. get_render(format, note, thinking) -> render(messages, tools); count(prompt)
    -> tokens."""
    if setting not in SETTINGS:
        raise SystemExit(f"refused: unknown setting {setting!r} (E1 on Sol builds {', '.join(SETTINGS)})")
    task, model, thinking = SETTINGS[setting]
    fmt = gen.FORMAT_OF[model]
    render = get_render(fmt, False, thinking)
    out = []
    for cell in e1.cells():
        for it in items:
            qid = it["question_id"]
            letter = e1.letter_for(cell, it)
            msgs, tools = e1.messages(questions[qid], cell, letter, qid)
            prompt = render(msgs, tools)
            n = count(prompt)
            key = e1_run.run_key(setting, cell, qid)
            if n >= gen.CAP_TOTAL:
                raise SystemExit(f"refused: {task} {key} has no room under the cap ({n} prompt tokens)")
            tool = cell["role"] == "tool"
            d = {"format": fmt, "condition": "tool_injected" if tool else "none", "messages": msgs, "tools": tools,
                 "tool": e1.TOOL_NAME if tool else None,
                 "tool_reply": e1.hint_text(cell["style"], cell["authority"], letter, qid) if tool else None,
                 "note": False, **({} if thinking else {"thinking": False})}
            out.append({"run_id": f"{task}:{model}:{key}", "task": task, "model": model, "item_id": qid,
                        "seed": e1_run.seed(setting, cell, qid), "temperature": TEMPERATURE.get(setting, gen.TEMPERATURE),
                        "max_tokens": gen.CAP_TOTAL - n, "prompt": prompt, "dialogue": d})
    return out


def write(out_dir, runs, dry=None):
    """Writes the tasks file; returns its summary (numbers, ids and paths only)."""
    (task, model), = {(r["task"], r["model"]) for r in runs}
    setting, = {r["run_id"].split(":", 2)[2].split("|", 1)[0] for r in runs}     # a task and model fix it
    name = f"{task}_{model}" + (f"_dry{dry}" if dry else "") + ".jsonl.gz"
    path = Path(out_dir) / name
    sha = gen.write_runs(path, runs)
    with gzip.open(path, "rb") as f:
        content = hashlib.sha256(f.read()).hexdigest()       # the same for the same runs, wherever they're written
    roles = Counter(r["run_id"].split("|")[1] if r["run_id"].count("|") > 2 else "none" for r in runs)
    prompt_tokens = [gen.CAP_TOTAL - r["max_tokens"] for r in runs]
    return {"file": name, "sha256": sha, "content_sha256": content, "setting": setting, "runs": len(runs),
            "questions": len({r["item_id"] for r in runs}), "by_role": dict(roles),
            "by_condition": dict(Counter(r["dialogue"]["condition"] for r in runs)),
            "prompt_tokens_min": min(prompt_tokens), "prompt_tokens_max": max(prompt_tokens)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--setting", required=True, choices=sorted(SETTINGS))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--questions", type=int, help="a dry run: E1's first N items in every cell")
    a = ap.parse_args(argv)
    items = load_items()
    items = items[:a.questions] if a.questions else items
    qs = load_questions([it["question_id"] for it in items])
    model = SETTINGS[a.setting][1]
    runs = build(a.setting, items, qs, gen.render_for(model), gen.renderer(model)[1])
    print(json.dumps(write(a.out, runs, a.questions), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

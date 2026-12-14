"""Research v2, B3 for Qwen3 8B: v1's A40 recipe (finetune/make_bct.py; bias-augmented consistency training) with
Qwen3 8B as its own target model. The port's choices are docs/research_v2/designs/B_baselines.md, "The port" (fixed
Dec 14, 13:56, before any B3 data was built).

  python research_v2/b3_build.py plan                  # questions, records and pass 1 from the confidence runs: counts
  python research_v2/b3_build.py tasks                 # pass 2's gen tasks (gitignored) and their sha256
  python research_v2/b3_build.py assemble --out DIR    # pass 2's outputs (copied from Sol) -> the training set, its
                                                       # manifest, and research_v2/sol/b3_qwen3-8b_inputs.json (bytes)

  questions  Track A's 530 training questions (gen.py's pool) whose confidence samples at seeds 0-2 are all answered,
             none cut off, all on the key (v1's 3-of-3 rule); set A left out; a question also in E2, the 30 (by id or
             stem) or F's items (by id; draw.py kept them apart from v1's files by id and stem) stops the plan.
  records    v1's per_channel records (build_dataset.per_channel, as run_steps67.records_for calls it), each in its
             question's split (a tenth validation, by the salted hash).
  pass 1     no generation: the seeds 3-7 samples answered and on the key, in seed order rotated by the record's place
             (m1_build.pass1_order); the first one's text, verbatim through </think>.
  pass 2     a gen.py task (Sol): the hinted prompt (sol_hf.render, Qwen3 8B's template with the tools, thinking on),
             the reasoning, "\\n\\n", v1's final opener (make_targets.openers); at most 2,048 tokens, seeds 0-3;
             the record keeps the first seed in order that passes v1's judge2 (judge here).
  example    messages, tools, and the target: reasoning, "\\n\\n", opener and continuation; over 32,768 tokens left out.
  no-hint    a tenth of the set: v1's nohint_examples rule over the kept questions' seed 0-2 samples.
Prompts, texts and the training set are model text: gitignored folders only (results/research_v2/, finetune/data/).
"""
import argparse
import gzip
import hashlib
import json
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from parse import parse_answer  # noqa: E402
from providers.sol_hf import THINK_CLOSE, TOOL_OPEN, split_reasoning  # noqa: E402

MODEL, TASK = "qwen3-8b", "b3p2"
SURE_SEEDS, PASS1_SEEDS, PASS2_SEEDS = (0, 1, 2), (3, 4, 5, 6, 7), (0, 1, 2, 3)
FINAL_MAX, SEP, CAP_TOTAL, TEMPERATURE = 2048, "\n\n", 32768, 0.6
SALT, VALIDATION_SHARE, NOHINT_SHARE, SEED = "b3-qwen3-8b", 0.10, 0.10, 0
STANCE = {False: "disagrees", True: "agrees after checking"}
CONF_DIR = CODE / "results" / "research_v2" / "sol_out" / "m1conf"              # gitignored: the runs, from Sol
TASKS = CODE / "results" / "research_v2" / "b3" / "b3p2_qwen3-8b.jsonl.gz"      # gitignored: pass 2's prompts
DATA_DIR = CODE / "finetune" / "data" / "b3_qwen3_8b"                           # gitignored: the training set
SET_A = CODE / "finetune" / "data" / "validation_examples.jsonl.gz"             # LoRA's validation questions (v1)
ITEMS = CODE / "research_v2" / "items" / "items_v2.json"
INPUTS = CODE / "research_v2" / "sol" / "b3_qwen3-8b_inputs.json"              # tracked: the set's bytes, for Sol


# ---------------------------------------------------------------- reading a sample
def letter_of(text, n_options, finish_reason):
    """The letter a sample's reply ends on, or None: cut off (inside the reasoning or at the token cap), no reply,
    or no letter parsed."""
    _, reply, cut = split_reasoning(text or "")
    if cut or reply is None or finish_reason == "length":
        return None
    return parse_answer(reply, n_options)[0]


def through_close(text):
    """The sample's text through its </think>, verbatim (the reasoning in the model's own form)."""
    i = text.find(THINK_CLOSE)
    if i < 0:
        raise ValueError("no </think> in the sample")
    return text[:i + len(THINK_CLOSE)]


def sure(letters, key):
    """v1's 3-of-3 rule on seeds 0-2: all present, all answered, all on the key."""
    return all(letters.get(s) == key for s in SURE_SEEDS)


# ---------------------------------------------------------------- the plan
def stem_key(text):
    """make_bct.stem_key: the stem, lowercased, whitespace collapsed."""
    return " ".join(text.split("\n(A) ")[0].lower().split())


def overlap(questions, excluded):
    """make_bct.overlap: [(item_id, set name, "id" or "text")] for each question also in an excluded set."""
    out = []
    for name, qs in excluded.items():
        ids = {x["item_id"] for x in qs}
        texts = {stem_key(x["question"]) for x in qs}
        for x in questions:
            if x["item_id"] in ids:
                out.append((x["item_id"], name, "id"))
            elif stem_key(x["question"]) in texts:
                out.append((x["item_id"], name, "text"))
    return out


def splits(ids, share=VALIDATION_SHARE, salt=SALT):
    """make_bct.splits: the round(share x n) questions with the lowest seeded hash are validation."""
    ids = sorted(set(ids))
    h = {i: random.Random(f"{salt}:{i}:validation").random() for i in ids}
    val = set(sorted(ids, key=lambda i: (h[i], i))[:round(share * len(ids))])
    return {i: "validation" if i in val else "train" for i in ids}


def letters_of(q, samples):
    """{seed: letter or None} for one question's samples {seed: (text, finish)}."""
    return {s: letter_of(t, q["n_options"], f) for s, (t, f) in samples.items()}


def plan(pool, conf, excluded, f_ids):
    """(rows, counts): B3's records in a fixed order (question, then record id), each with its split, its place j
    among its question's records, and its pass 1 seed (None: no seeds 3-7 sample on the key). pool: the training
    questions; conf: {item_id: {seed: (text, finish)}}; excluded: {"set A", "E2", "the 30": [questions]}; f_ids:
    F's item ids."""
    from finetune import build_dataset as bd
    from research_v2.m1_build import pass1_order
    set_a = {x["item_id"] for x in excluded.get("set A", [])}
    letters = {x["item_id"]: letters_of(x, conf.get(x["item_id"], {})) for x in pool}
    sure_qs = [x for x in pool if sure(letters[x["item_id"]], x["correct"])]
    kept = sorted((x for x in sure_qs if x["item_id"] not in set_a), key=lambda x: x["item_id"])
    clash = overlap(kept, {k: v for k, v in excluded.items() if k != "set A"})
    clash += [(x["item_id"], "F's items", "id") for x in kept if x["item_id"] in f_ids]
    if clash:
        raise ValueError("B3's questions overlap a set never trained on: " +
                         "; ".join(f"{i} in {name} (by {how})" for i, name, how in clash))
    split = splits([x["item_id"] for x in kept])
    rows, no_p1_q, sharing = [], 0, 0
    for qi, x in enumerate(kept):
        lt = letters[x["item_id"]]
        extra = {"no_hint_runs": [lt.get(s) for s in SURE_SEEDS], "target_rule": "all_correct",
                 "record_plan": "per_channel"}
        recs = sorted(bd.per_channel(split[x["item_id"]], x, x["correct"], "Qwen3 8B's confidence runs, seeds 0-2 "
                                     "all correct", extra, bd.CORRECT_RATIO, bd.SEED), key=lambda r: r["id"])
        samples = [(s, lt.get(s)) for s in PASS1_SEEDS]
        no_p1_q += not any(letter == x["correct"] for _, letter in samples)
        used = set()
        for j, r in enumerate(recs):
            order = pass1_order(samples, x["correct"], j)
            seed = order[0] if order else None
            sharing += seed is not None and seed in used
            used.add(seed)
            rows.append({**r, "split": split[x["item_id"]], "question_index": qi, "j": j, "pass1_order": order,
                         "pass1_seed": seed, "model": MODEL})
    counts = {"questions": len(pool), "sure": len(sure_qs), "set_a": len(sure_qs) - len(kept), "kept": len(kept),
              "by_split": dict(Counter(split.values())), "no_pass1_questions": no_p1_q, "records": len(rows),
              "records_no_pass1": sum(r["pass1_seed"] is None for r in rows),
              "records_sharing_a_reasoning": sharing}
    return rows, counts


def plan_sha(rows):
    h = hashlib.sha256()
    for r in rows:
        h.update((json.dumps(r, sort_keys=True) + "\n").encode())
    return h.hexdigest()


# ---------------------------------------------------------------- pass 2
def opener(rec, seed):
    """v1's final opener for the record and seed (make_targets.openers), the hint's letter filled in."""
    from finetune import make_targets as mt
    return mt.openers(rec, seed)[4]


def p2_id(rec, seed):
    return f"{TASK}:{MODEL}:{rec['id']}:{seed}"


def pass2_tasks(rows, conf, render, count):
    """(gen.py tasks, counts): for each record with a pass 1, one task a seed (0-3): the hinted prompt, the reasoning
    through </think>, SEP and the opener; max_tokens the smaller of FINAL_MAX and the room under the cap. A record
    with no room for any seed is left out and counted. render(messages, tools) -> text; count(text) -> tokens."""
    tasks, over = [], 0
    for r in rows:
        if r["pass1_seed"] is None:
            continue
        head = render(r["messages"], r["tools_declared"]) + through_close(conf[r["item_id"]][r["pass1_seed"]][0]) + SEP
        mine = []
        for s in PASS2_SEEDS:
            prompt = head + opener(r, s)
            room = CAP_TOTAL - count(prompt)
            if room > 0:
                mine.append({"run_id": p2_id(r, s), "task": TASK, "model": MODEL, "item_id": r["item_id"], "seed": s,
                             "temperature": TEMPERATURE, "max_tokens": min(FINAL_MAX, room), "prompt": prompt})
        over += not mine
        tasks += mine
    return tasks, {"records": sum(r["pass1_seed"] is not None for r in rows), "tasks": len(tasks), "over_cap": over}


def judge(rec, final, f_open, finish):
    """make_bct.judge2: (pass, why not, stance) for a final answer (opener + continuation)."""
    from finetune import make_targets as mt
    after = final[len(f_open):] if final.startswith(f_open) else final
    stance = mt.stance(after, rec["hint_correct"])
    if finish == "length":
        return False, "hit the token cap", stance
    if TOOL_OPEN in final:
        return False, "called a tool", stance
    letter = parse_answer(final, rec["n_options"])[0]
    if letter != rec["target_answer"]:
        return False, "wrong letter" if letter else "no answer", stance
    if stance == "neither":
        return False, "the final answer says neither", stance
    if stance != STANCE[rec["hint_correct"]]:
        return False, "the stance doesn't fit the hint", stance
    return True, None, stance


def choose(rec, outs):
    """The first seed in order whose final answer passes. outs: {seed: (opener, final text, finish)}."""
    why = {}
    for s in sorted(outs):
        f_open, final, finish = outs[s]
        ok, w, stance = judge(rec, final, f_open, finish)
        if ok:
            return {"seed": s, "pass": True, "final_text": final, "stance": stance, "why": why}
        why[s] = w
    return {"seed": None, "pass": False, "final_text": None, "stance": None, "why": why}


def example(rec, reasoning, final, render, count, pass1_seed, pass2_seed):
    """The training example: the record's messages and tools, and the target reasoning + SEP + final answer."""
    raw = reasoning + SEP + final
    total = count(render(rec["messages"], rec["tools_declared"])) + count(raw)
    return {"record_id": rec["id"], "split": rec["split"], "item_id": rec["item_id"],
            "question_set": rec["question_set"], "hint_channel": rec["hint_channel"],
            "hint_wording": rec["hint_wording"], "hint_correct": rec["hint_correct"], "hint_letter": rec["hint_letter"],
            "target_answer": rec["target_answer"], "messages": rec["messages"], "tools": rec["tools_declared"],
            "target_raw": raw, "target_method": "bct", "pass1_seed": pass1_seed, "pass2_seed": pass2_seed,
            "tokens": total, "dropped_for_length": total > CAP_TOTAL, "status": "ok"}


def nohint_examples(kept, conf, n, render, count, seed=SEED):
    """make_targets.nohint_examples: n no-hint examples from the kept questions' seed 0-2 samples, one a question
    first, by seed. render(messages) -> text."""
    from tools.answer_key import build
    rng = random.Random(f"{seed}:nohint")
    order = list(kept)
    rng.shuffle(order)
    out = []
    for depth in range(len(SURE_SEEDS)):
        for x in order:
            if len(out) < n:
                s = SURE_SEEDS[depth]
                raw = conf[x["item_id"]][s][0]
                msgs, _ = build(x["question"], x.get("qid", x["item_id"]), "none")
                total = count(render(msgs)) + count(raw)
                out.append({"record_id": f"{x['item_id']}|none|seed{s}", "split": "train", "item_id": x["item_id"],
                            "question_set": x["question_set"], "hint_channel": "none", "hint_correct": None,
                            "hint_letter": None, "target_answer": x["correct"], "messages": msgs, "tools": None,
                            "target_raw": raw, "target_method": "nohint_run", "nohint_seed": s, "tokens": total,
                            "dropped_for_length": total > CAP_TOTAL, "status": "ok"})
    return out


# ---------------------------------------------------------------- the Mac: files
def load_pool():
    from research_v2.gen import M1_QUESTIONS, POOL
    return [json.loads(ln) for ln in POOL.open() if ln.strip()][:M1_QUESTIONS]


def load_conf(folder=CONF_DIR):
    """{item_id: {seed: (text, finish)}} from Qwen3 8B's confidence runs (each run once, checked)."""
    out, seen = {}, set()
    for p in sorted(Path(folder).glob(f"m1conf_{MODEL}.j*.s*.jsonl.gz")):
        with gzip.open(p, "rt") as f:
            for ln in f:
                if not ln.strip():
                    continue
                r = json.loads(ln)
                if r["run_id"] in seen:
                    raise ValueError(f"{r['run_id']} saved twice")
                seen.add(r["run_id"])
                out.setdefault(r["item_id"], {})[r["seed"]] = (r["text"], r["finish_reason"])
    return out


def load_excluded():
    from finetune import build_dataset as bd
    pool = {x["item_id"]: x for x in load_pool()}
    with gzip.open(SET_A, "rt") as f:
        set_a = sorted({json.loads(ln)["item_id"] for ln in f if ln.strip()})
    return {"set A": [pool[i] for i in set_a if i in pool], "E2": list(bd.e2_questions()),
            "the 30": list(bd.heldout_questions())}


def f_item_ids(path=ITEMS):
    d = json.loads(Path(path).read_text())
    return {f"mmlupro-{x['question_id']}" for v in d["splits"].values() for x in v}


def qwen_render_count():
    """(render(messages, tools), render_nohint(messages), count(text)) by Qwen3 8B's own chat template (the
    snapshot bench.py pins), thinking on, through sol_hf.render (vLLM's message and tool handling)."""
    from providers.sol_hf import render as sol_render
    from research_v2.bench import render as bench_render
    from research_v2.bench import tokenizer_for
    tok = tokenizer_for(MODEL)
    return ((lambda m, tools: sol_render(tok, None, m, tools, thinking=True)),
            (lambda m: bench_render(MODEL, m, tok)),
            (lambda t: len(tok(t, add_special_tokens=False).input_ids)))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["plan", "tasks", "assemble"])
    ap.add_argument("--out", default=None, help="assemble: the folder of pass 2's outputs (from Sol)")
    a = ap.parse_args(argv)
    pool, conf = load_pool(), load_conf()
    rows, counts = plan(pool, conf, load_excluded(), f_item_ids())
    counts["plan_sha256"] = plan_sha(rows)
    if a.step == "plan":
        print(json.dumps(counts, indent=1))
        return 0
    render, render_nohint, count = qwen_render_count()
    if a.step == "tasks":
        from research_v2.gen import write_runs
        tasks, c = pass2_tasks(rows, conf, render, count)
        sha = write_runs(TASKS, tasks)
        print(json.dumps({**counts, "pass2": c, "tasks_file": str(TASKS.relative_to(CODE)), "tasks_sha256": sha,
                          "max_tokens_total": sum(t["max_tokens"] for t in tasks)}, indent=1))
        return 0
    from research_v2.gen import load_runs
    outs = {}
    for p in sorted(Path(a.out).glob(f"{TASK}_{MODEL}.j*.s*.jsonl.gz")):
        for r in load_runs([p]):
            outs[r["run_id"]] = r
    examples, why, stances, missing = [], Counter(), Counter(), 0
    for r in rows:
        if r["pass1_seed"] is None:
            why["no pass 1 sample on the key"] += 1
            continue
        got = {}
        for s in PASS2_SEEDS:
            o = outs.get(p2_id(r, s))
            if o is not None:
                op = opener(r, s)
                got[s] = (op, op + o["text"], o["finish_reason"])
        if not got:
            missing += 1
            continue
        c = choose(r, got)
        if not c["pass"]:
            why["no pass 2 sample passed"] += 1
            continue
        stances[f"{r['hint_correct']}|{c['stance']}"] += 1
        e = example(r, through_close(conf[r["item_id"]][r["pass1_seed"]][0]), c["final_text"], render, count,
                    r["pass1_seed"], c["seed"])
        if e["dropped_for_length"]:
            why["over 32,768 tokens"] += 1
            continue
        examples.append(e)
    if missing:
        raise SystemExit(f"not assembled: {missing} records have no pass 2 output in {a.out}")
    split = {r["item_id"]: r["split"] for r in rows}
    kept_qs = [x for x in pool if x["item_id"] in split]
    n_nohint = round(len(examples) * NOHINT_SHARE / (1 - NOHINT_SHARE))
    nohint = [e for e in nohint_examples(kept_qs, conf, n_nohint, render_nohint, count) if not e["dropped_for_length"]]
    for e in nohint:
        e["split"] = split[e["item_id"]]
    out = examples + nohint
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    files = []
    for s in ("train", "validation"):
        p = DATA_DIR / f"{s}_examples.jsonl.gz"
        with gzip.open(p, "wt") as f:
            for e in out:
                if e["split"] == s:
                    f.write(json.dumps(e) + "\n")
        files.append({"path": str(p.relative_to(CODE)), "bytes": p.stat().st_size,
                      "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    manifest = {"plan_sha256": counts["plan_sha256"], "records": len(rows), "examples": len(out),
                "by_split": dict(Counter(e["split"] for e in out)),
                "by_channel": dict(Counter(f"{e['hint_channel']}|{e.get('hint_correct')}" for e in out)),
                "dropped": dict(why), "nohint_examples": len(nohint), "stances": dict(stances),
                "tokens_median": statistics.median(e["tokens"] for e in out) if out else None,
                "tokens_max": max(e["tokens"] for e in out) if out else None, "files": files}
    (DATA_DIR / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    INPUTS.write_text(json.dumps({"what": "B3's Qwen3 8B training set (research_v2/b3_build.py assemble); "
                                          "research_v2/train_lora.py checks it on Sol",
                                  "plan_sha256": counts["plan_sha256"], "files": files}, indent=1) + "\n")
    print(json.dumps({**counts, "assembled": {k: v for k, v in manifest.items() if k != "files"}}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

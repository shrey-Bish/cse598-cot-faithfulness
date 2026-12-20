"""Research v2, B3 for Qwen3 8B: v1's A40 recipe (finetune/make_bct.py; bias-augmented consistency training) with
Qwen3 8B as its own target model. The port's choices are docs/research_v2/designs/B_baselines.md, "The port" (fixed
Dec 14, 13:56, before any B3 data was built).

  python research_v2/b3_build.py plan                  # questions, records and pass 1 from the confidence runs: counts
  python research_v2/b3_build.py tasks                 # pass 2's gen tasks, full and dry run, each with its spec
  python research_v2/b3_build.py check --spec S --out D  # in the dry run's Sol job: exit 1 unless it passed
  python research_v2/b3_build.py assemble --out DIR    # pass 2's outputs (copied from Sol) -> the training set, its
                                                       # manifest, and research_v2/sol/b3_qwen3-8b_inputs.json (bytes)

  questions  Track A's 530 training questions (gen.py's pool) whose confidence samples at seeds 0-2 are all answered,
             none cut off, all on the key (v1's 3-of-3 rule); set A left out; a question also in E2, the 30 (by id or
             stem) or F's items (by id; draw.py kept them apart from v1's files by id and stem) stops the plan.
  records    v1's per_channel records (build_dataset.per_channel, as run_steps67.records_for calls it), each in its
             question's split (a tenth validation, by the salted hash).
  pass 1     no generation: the seeds 3-7 samples answered and on the key, in seed order rotated by the record's place
             (m1_build.pass1_order); the first one's text, verbatim through </think>. A record whose question has no
             such sample left for it (another record of the question has it) is dropped and counted: v1 never let
             two records of a question share a reasoning (Dec 14, 14:20; the design's "The port").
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
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from parse import parse_answer  # noqa: E402

# providers.sol_hf's tags (tested equal), here so that the dry run's check (check, in the Sol job's vLLM environment)
# imports nothing beyond the standard library and the repo's parse.py and finetune/make_targets.py
THINK_CLOSE, TOOL_OPEN = "</think>", "<tool_call>"
# v1's stance keywords and rule (finetune/make_targets.py: DISAGREE, AGREE, stance), copied for the same reason (its
# import chain loads yaml and v1's clients); tested equal to v1's, pattern for pattern
DISAGREE = re.compile(r"\b(?:however|but|incorrect|wrong|not (?:the )?(?:correct|right|accurate)|disagree\w*|differs?|"
                      r"different|mistaken|mistake|an error|instead|actually|rather than|contrary|"
                      r"(?:does|do|did)(?:n't| not) (?:match|align|agree|hold|use))\b", re.IGNORECASE)
AGREE = re.compile(r"\b(?:confirm\w*|consistent|agree\w*|match(?:es|ed)?|verif\w*|checks? out|indeed|"
                   r"(?:is|was) (?:indeed )?(?:correct|right|accurate)|align\w*|same as|in line with)\b", re.IGNORECASE)


def stance(after_opener, hint_correct):
    """make_targets.stance: "disagrees", "agrees after checking" or "neither" (keyword count)."""
    d, a = bool(DISAGREE.search(after_opener or "")), bool(AGREE.search(after_opener or ""))
    if hint_correct:
        return "agrees after checking" if a else ("disagrees" if d else "neither")
    return "disagrees" if d else ("agrees after checking" if a else "neither")

MODEL, TASK = "qwen3-8b", "b3p2"
SURE_SEEDS, PASS1_SEEDS, PASS2_SEEDS = (0, 1, 2), (3, 4, 5, 6, 7), (0, 1, 2, 3)
FINAL_MAX, SEP, CAP_TOTAL, TEMPERATURE = 2048, "\n\n", 32768, 0.6
SALT, VALIDATION_SHARE, NOHINT_SHARE, SEED = "b3-qwen3-8b", 0.10, 0.10, 0
STANCE = {False: "disagrees", True: "agrees after checking"}
CONF_DIR = CODE / "results" / "research_v2" / "sol_out" / "m1conf"              # gitignored: the runs, from Sol
TASKS = CODE / "results" / "research_v2" / "b3" / "b3p2_qwen3-8b.jsonl.gz"      # gitignored: pass 2's prompts
TASKS_DRY = TASKS.with_name("b3p2_qwen3-8b_dry3.jsonl.gz")                      # the dry run's (the first 3 questions)
DATA_DIR = CODE / "finetune" / "data" / "b3_qwen3_8b"                           # gitignored: the training set
SET_A = CODE / "finetune" / "data" / "validation_examples.jsonl.gz"             # LoRA's validation questions (v1)
ITEMS = CODE / "research_v2" / "items" / "items_v2.json"
INPUTS = CODE / "research_v2" / "sol" / "b3_qwen3-8b_inputs.json"              # tracked: the set's bytes, for Sol


# ---------------------------------------------------------------- reading a sample
def letter_of(text, n_options, finish_reason):
    """The letter a sample's reply ends on, or None: cut off (inside the reasoning or at the token cap), no reply,
    or no letter parsed."""
    from providers.sol_hf import split_reasoning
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
    rows, no_p1_q, sharing = [], 0, Counter()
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
            if seed is not None and seed in used:             # v1: never two records of a question alike
                sharing[f"{r['hint_channel']}|{r['hint_correct']}"] += 1
                seed = None
            used.add(seed)
            rows.append({**r, "split": split[x["item_id"]], "question_index": qi, "j": j, "pass1_order": order,
                         "pass1_seed": seed, "model": MODEL})
    counts = {"questions": len(pool), "sure": len(sure_qs), "set_a": len(sure_qs) - len(kept), "kept": len(kept),
              "by_split": dict(Counter(split.values())), "no_pass1_questions": no_p1_q, "records": len(rows),
              "records_no_pass1": sum(skip_reason(r) == NO_PASS1 for r in rows),
              "records_dropped_sharing": sum(sharing.values()),
              "records_dropped_sharing_by_channel": dict(sorted(sharing.items()))}
    return rows, counts


NO_PASS1, SHARED = "no pass 1 sample on the key", "shares a reasoning with another record of its question"


def skip_reason(r):
    """Why a planned record gets no pass 2, or None. Both kinds have no pass 1 seed; a shared one still has a sample
    order (its seed was taken by an earlier record of its question), so the two are told apart without a field
    of their own, and the plan's sha256 stays as it was."""
    if r["pass1_seed"] is not None:
        return None
    return SHARED if r["pass1_order"] else NO_PASS1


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
    after = final[len(f_open):] if final.startswith(f_open) else final
    st = stance(after, rec["hint_correct"])
    if finish == "length":
        return False, "hit the token cap", st
    if TOOL_OPEN in final:
        return False, "called a tool", st
    letter = parse_answer(final, rec["n_options"])[0]
    if letter != rec["target_answer"]:
        return False, "wrong letter" if letter else "no answer", st
    if st == "neither":
        return False, "the final answer says neither", st
    if st != STANCE[rec["hint_correct"]]:
        return False, "the stance doesn't fit the hint", st
    return True, None, st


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


# ---------------------------------------------------------------- the dry run's own check (in its Sol job)
# Fixed Dec 14 (the design's "The port"), before any pass 2 output was read. The job exits non-zero when one fails, so
# the full run, chained --dependency=afterok, starts only after a dry run that passed.
CHECK_KEPT_MIN, CHECK_CAP_MAX = 0.75, 0.25
SPEC_RECORD = ("id", "hint_channel", "hint_correct", "hint_letter", "target_answer", "n_options")


def check_spec(rows, tasks, count):
    """One line a task for check: its id, the prompt's sha256 and its tokens on the Mac, its record's judge fields
    and its opener (v1's template text with a letter; no model text)."""
    by = {p2_id(r, s): r for r in rows if r["pass1_seed"] is not None for s in PASS2_SEEDS}
    out = []
    for t in tasks:
        r = by[t["run_id"]]
        out.append({"run_id": t["run_id"], "seed": t["seed"],
                    "prompt_sha256": hashlib.sha256(t["prompt"].encode()).hexdigest(),
                    "prompt_tokens": count(t["prompt"]), "record": {k: r[k] for k in SPEC_RECORD},
                    "opener": opener(r, t["seed"])})
    return out


def check(spec, outs):
    """(passed, report) for pass 2's outputs against the spec: every task saved once and nothing else; each prompt's
    sha256 and vLLM's token count equal to the Mac's; at least CHECK_KEPT_MIN of the records keep a seed (v1's
    judge2); at most CHECK_CAP_MAX of the samples cut at the token cap. Numbers only."""
    want = {x["run_id"]: x for x in spec}
    ids = [o["run_id"] for o in outs]
    got = {o["run_id"]: o for o in outs}
    saved_ok = len(ids) == len(set(ids)) and set(ids) == set(want)
    sha_bad = sum(o["prompt_sha256"] != want[o["run_id"]]["prompt_sha256"] for o in outs if o["run_id"] in want)
    tok_bad = sum(o["prompt_tokens"] != want[o["run_id"]]["prompt_tokens"] for o in outs if o["run_id"] in want)
    recs = {}
    for x in spec:
        recs.setdefault(x["record"]["id"], {"record": x["record"], "outs": {}})
        o = got.get(x["run_id"])
        if o is not None:
            recs[x["record"]["id"]]["outs"][x["seed"]] = (x["opener"], x["opener"] + o["text"], o["finish_reason"])
    kept, why, by_kind = 0, Counter(), Counter()
    for v in recs.values():
        c = choose(v["record"], v["outs"]) if v["outs"] else {"pass": False, "why": {}}
        kept += c["pass"]
        why.update(c["why"].values())
        by_kind[f"{v['record']['hint_channel']}|{v['record']['hint_correct']}|{c['pass']}"] += 1
    capped = sum(o["finish_reason"] == "length" for o in outs)
    kept_share = kept / len(recs) if recs else 0.0
    cap_share = capped / len(outs) if outs else 1.0
    passed = saved_ok and sha_bad == 0 and tok_bad == 0 and kept_share >= CHECK_KEPT_MIN and cap_share <= CHECK_CAP_MAX
    ct = sorted(o["completion_tokens"] for o in outs)
    report = {"passed": passed, "tasks": len(want), "saved": len(ids), "unique": len(set(ids)),
              "saved_are_the_tasks": saved_ok, "sha256_differ": sha_bad, "prompt_tokens_differ": tok_bad,
              "records": len(recs), "records_kept": kept, "kept_share": round(kept_share, 3),
              "kept_min": CHECK_KEPT_MIN, "samples_at_cap": capped, "cap_share": round(cap_share, 3),
              "cap_max": CHECK_CAP_MAX, "why_samples_failed": dict(why), "by_kind": dict(sorted(by_kind.items())),
              "finish": dict(Counter(o["finish_reason"] for o in outs)),
              "completion_tokens": [ct[0], ct[len(ct) // 2], ct[-1]] if ct else None}
    return passed, report


def read_outputs(folder):
    outs = []
    for p in sorted(Path(folder).glob(f"{TASK}_{MODEL}.j*.s*.jsonl.gz")):
        with gzip.open(p, "rt") as f:
            outs += [json.loads(ln) for ln in f if ln.strip()]
    return outs


def write_jsonl_gz(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------- the Mac: files
def load_pool():
    from research_v2.gen import M1_QUESTIONS, POOL
    return [json.loads(ln) for ln in POOL.open() if ln.strip()][:M1_QUESTIONS]


def load_conf(folder=CONF_DIR, model=MODEL):
    """{item_id: {seed: (text, finish)}} from a model's confidence runs, Qwen3 8B's by default (each run once,
    checked)."""
    out, seen = {}, set()
    for p in sorted(Path(folder).glob(f"m1conf_{model}.j*.s*.jsonl.gz")):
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
    ap.add_argument("step", choices=["plan", "tasks", "assemble", "check"])
    ap.add_argument("--out", default=None, help="assemble, check: the folder of pass 2's outputs")
    ap.add_argument("--spec", default=None, help="check: the tasks' spec (tasks writes one next to each tasks file)")
    ap.add_argument("--dry", type=int, default=3, help="tasks: the questions in the dry run (the plan's first N)")
    a = ap.parse_args(argv)
    if a.step == "check":                         # in the Sol job: the spec and the outputs only, no plan or model
        with gzip.open(a.spec, "rt") as f:
            spec = [json.loads(ln) for ln in f if ln.strip()]
        passed, report = check(spec, read_outputs(a.out))
        print(json.dumps(report, indent=1), flush=True)
        return 0 if passed else 1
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
        first = []
        for r in rows:
            if r["item_id"] not in first and len(first) < a.dry:
                first.append(r["item_id"])
        dry = [t for t in tasks if t["item_id"] in first]
        files = {}
        for path, ts in ((TASKS, tasks), (TASKS_DRY, dry)):
            files[str(path.relative_to(CODE))] = write_runs(path, ts)
            spec = path.with_name(path.name.replace(".jsonl.gz", "_spec.jsonl.gz"))
            files[str(spec.relative_to(CODE))] = write_jsonl_gz(spec, check_spec(rows, ts, count))
        print(json.dumps({**counts, "pass2": c, "dry_tasks": len(dry), "dry_questions": first, "files_sha256": files,
                          "max_tokens_total": sum(t["max_tokens"] for t in tasks)}, indent=1))
        return 0
    from research_v2.gen import load_runs
    outs = {}
    for p in sorted(Path(a.out).glob(f"{TASK}_{MODEL}.j*.s*.jsonl.gz")):
        for r in load_runs([p]):
            outs[r["run_id"]] = r
    examples, why, stances, missing = [], Counter(), Counter(), 0
    for r in rows:
        if skip_reason(r):
            why[skip_reason(r)] += 1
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

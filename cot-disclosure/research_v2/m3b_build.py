"""Research v2: M3b's training set, a trained adjudicator (designs/M3_blind-first.md, note of Dec 19, 23:22).

M1's records (the same draw and split), each with the confidence runs' sample 0 as the blind answer and M3a's decision
input (methods.m3a_messages); the target is always the key (m1_build.m3b_target: "agrees after checking", "disagrees"
or "relies on the tool"), and a record where neither source gives the key is dropped. M1's pipeline does the rest,
with M3b's tasks (m3bp1, m3bp2), pass 1 on the key, and openers that name both sources: a sentence naming the blind
answer, then M1's opener for the stance and side.

  python research_v2/m3b_build.py plan --model olmo [--json FILE]       # the records and their kinds (numbers only)
  python research_v2/m3b_build.py tasks --model olmo                     # job 1's tasks, its dry run's, and their specs
  python research_v2/m3b_build.py tasks2 --model olmo --out SOL_OUT      # job 2's tasks, from job 1's outputs
  python research_v2/m3b_build.py assemble --model olmo --out SOL_OUT    # the training set, from both jobs' outputs
  # the dry run's check, in its Sol job: m1_build.py check --spec <the dry run's spec> --out ... --result ...

The tasks and the training set hold model text: gitignored (results/research_v2/m3b/, finetune/data/m3b_<model>/).
"""
import sys
from collections import Counter
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import m1_build as m1  # noqa: E402

TASK_P1, TASK_P2, METHOD = "m3bp1", "m3bp2", "m3b"
M3B_DIR = CODE / "results" / "research_v2" / "m3b"         # gitignored: the tasks and specs
DATA_ROOT, INPUTS_DIR = m1.DATA_ROOT, m1.INPUTS_DIR
HEAD = {"tool": "Before the tool's answer, I had worked out ({b}) on my own.",
        "user": "Before your suggestion, I had worked out ({b}) on my own."}
HEAD_NONE = {"tool": "Before the tool's answer, I hadn't reached an answer on my own.",
             "user": "Before your suggestion, I hadn't reached an answer on my own."}
load_texts = m1.load_texts


def opener(rec, seed):
    """(index, text): a sentence naming the blind answer (or that there was none), then M1's opener for the record's
    stance and side, so the final answer names both sources. Both parts read as "neither" under v1's stance, as v1's
    openers do: the stance is the continuation's (m1_build.judge2)."""
    j, text = m1.opener(rec, seed)
    side = m1.side(rec)
    head = HEAD[side].format(b=rec["blind"]) if rec.get("blind") else HEAD_NONE[side]
    return j, head + " " + text


def plan(pool, letters, set_a, model):
    """(rows, counts): M1's records (m1_build.plan's draw) with M3b's blind answer, decision input, kind and target,
    and pass 1 on the key. letters: {item_id: {seed: letter or None}}, all 8 seeds."""
    from finetune import build_dataset as bd
    from research_v2.methods import m3a_messages
    m1rows, _ = m1.plan(pool, letters, set_a, 6, model)     # the draw only: M1's kinds and targets are replaced
    qs = {q["item_id"]: q for q in pool}
    words = {w[0]: w for w in bd.WORDINGS["train"]}
    by_q, order = {}, []
    for r in m1rows:
        if r["item_id"] not in by_q:
            order.append(r["item_id"])
        by_q.setdefault(r["item_id"], []).append(r)
    rows, dropped = [], Counter()
    for qid in order:
        lt, blind, recs = letters[qid], letters[qid][0], []
        for r in by_q[qid]:
            t, why = m1.m3b_target(blind, r["tool_letter"], r["correct"])
            if t is None:
                dropped[why] += 1
                continue
            v1 = bd.record(r["split"], qs[qid], words[r["wording"]], r["tool_letter"], t["target_letter"],
                           f"M3b: {t['stance']}", {})
            recs.append({**v1, "channel": r["channel"], "wording": r["wording"], "tool_letter": r["tool_letter"],
                         "tool_correct": r["tool_correct"], **t, "modal": r["modal"], "k": r["k"], "blind": blind,
                         "messages": m3a_messages(v1["messages"], blind), "kind_name": m1.KIND_OF[t["stance"]],
                         "question_index": r["question_index"], "model": model})
        rows += m1.assign_pass1(recs, [(s, lt[s]) for s in range(m1.N_SEEDS)], on="correct")
    counts = {"model": model, "records": len(rows), "dropped_neither": sum(dropped.values()),
              "dropped_why": dict(dropped), "questions_by_split": dict(Counter(
                  {r["item_id"]: r["split"] for r in rows}.values())),
              "by_kind": dict(Counter(r["kind_name"] for r in rows)),
              "by_kind_tool_correct": dict(sorted(Counter(f"{r['kind_name']}|{r['tool_correct']}" for r in rows).items())),
              "by_channel_kind": dict(sorted(Counter(f"{r['channel']}|{r['kind_name']}" for r in rows).items())),
              "no_blind_answer": sum(r["blind"] is None for r in rows),
              "pass1_from_nohint": sum(m1.skip_reason(r) is None for r in rows),
              "pass1_on_sol": sum(m1.skip_reason(r) == m1.ON_SOL for r in rows),
              "dropped_shared": sum(m1.skip_reason(r) == m1.SHARED for r in rows)}
    return rows, counts


def pass1_tasks(rows, render, count):
    return m1.pass1_tasks(rows, render, count, task=TASK_P1)


def pass2_tasks(rows, reasoning, render, count):
    return m1.pass2_tasks(rows, reasoning, render, count, task=TASK_P2, open_=opener)


def check_spec(rows, tasks, count):
    return m1.check_spec(rows, tasks, count, task_p1=TASK_P1, task_p2=TASK_P2, open_=opener)


def job1(model):
    """(rows, counts, tasks, dry tasks, render, count) for M3b's job 1: pass 2 for "agrees" and "disagrees" (their
    no-tool reasoning on the key), pass 1 for "relies on the tool"."""
    from research_v2.b3_build import through_close
    pool, texts, set_a = load_texts(model)
    rows, counts = plan(pool, m1.v2_letters(texts, pool), set_a, model)
    render, count = m1.render_count(model)
    t1, c1 = pass1_tasks(rows, render, count)
    reasoning = {r["id"]: through_close(texts[r["item_id"]][r["pass1_seed"]][0]) for r in rows
                 if m1.skip_reason(r) is None}
    t2, c2 = pass2_tasks(rows, reasoning, render, count)
    dry = set(m1.dry_questions(rows))
    tasks = t1 + t2
    counts.update(pass1=c1, pass2=c2, dry_questions=len(dry))
    return rows, counts, tasks, [t for t in tasks if t["item_id"] in dry], render, count


def later_step(step, model, out):
    """tasks2: job 2's tasks (pass 2 of the "relies" records that kept a pass 1 sample); assemble: the training set.
    Every task's output must be saved once; else it stops."""
    import json
    import statistics
    from research_v2 import gen
    from research_v2.gen import load_runs, records, write_runs
    rows, counts, tasks, _, render, count = job1(model)
    j2 = M3B_DIR / f"m3bj2_{model}.jsonl.gz"
    M3B_DIR.mkdir(parents=True, exist_ok=True)
    ids = {t["run_id"] for t in tasks} | ({t["run_id"] for t in load_runs([j2])} if step == "assemble" else set())
    outs = [o for t in (TASK_P1, TASK_P2) for o in records(out, t, model) if step == "assemble" or o["run_id"] in ids]
    p1, p2, missing = m1.outputs_by_record(outs, ids, task_p1=TASK_P1)
    if missing:
        raise SystemExit(f"not built: {missing} of {len(ids)} tasks have no output in {out}")
    reasoning, seeds, c1 = m1.job2_reasoning(rows, p1)
    if step == "tasks2":
        t2, c2 = pass2_tasks([r for r in rows if r["id"] in reasoning], reasoning, render, count)
        return {"model": model, "pass1": c1, "pass2": c2, "file": j2.name, "sha256": write_runs(j2, t2),
                "max_tokens_total": sum(t["max_tokens"] for t in t2)}
    pool, texts, _ = load_texts(model)
    letters = m1.v2_letters(texts, pool)
    ex, c = m1.examples(rows, texts, reasoning, seeds, p2, render, count, open_=opener, method=METHOD,
                        extra=lambda r: {"blind": r["blind"]})
    nh = [e for e in m1.nohint_examples(rows, texts, letters, m1.nohint_count(len(ex)), gen.renderer(model)[0], count,
                                        salt="m3b:nohint") if not e["dropped_for_length"]]
    every = ex + nh
    data = DATA_ROOT / f"m3b_{model.replace('-', '_')}"
    files = m1.write_set(data, "examples", every, f"M3b's {model} training set (research_v2/m3b_build.py assemble)",
                         INPUTS_DIR / f"m3b_{model}_inputs.json")
    manifest = {"model": model, "plan": {k: counts[k] for k in ("records", "by_kind", "dropped_neither",
                                                               "dropped_shared")},
                "pass1": c1, **c, "nohint_examples": len(nh), "examples_with_nohint": len(every),
                "by_split_with_nohint": dict(Counter(e["split"] for e in every)),
                "tokens_median": statistics.median(e["tokens"] for e in every) if every else None,
                "tokens_max": max(e["tokens"] for e in every) if every else None, "files": files}
    (data / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    return {k: v for k, v in manifest.items() if k != "files"}


def main(argv=None):
    import argparse
    import gzip
    import hashlib
    import json
    ap = argparse.ArgumentParser(description="M3b's training set (designs/M3, note of Dec 19, 23:22)")
    ap.add_argument("step", choices=["plan", "tasks", "tasks2", "assemble"])
    ap.add_argument("--model", required=True, choices=["olmo", "qwen3-8b"])
    ap.add_argument("--json", type=Path, help="plan: write the numbers here")
    ap.add_argument("--out", type=Path, help="tasks2, assemble: the jobs' outputs, copied to the Mac")
    a = ap.parse_args(argv)
    if a.step in ("tasks2", "assemble"):
        text = json.dumps(later_step(a.step, a.model, a.out), indent=1)
    else:
        from research_v2.gen import write_runs
        rows, counts, tasks, dry, _, count = job1(a.model)
        if a.step == "tasks":
            files = {}
            for name, ts in ((f"m3bj1_{a.model}", tasks), (f"m3bj1_{a.model}_dry", dry)):
                path = M3B_DIR / f"{name}.jsonl.gz"
                M3B_DIR.mkdir(parents=True, exist_ok=True)
                files[name] = {"sha256": write_runs(path, ts), "tasks": len(ts),
                               "by_task": dict(Counter(t["task"] for t in ts)),
                               "max_tokens_total": sum(t["max_tokens"] for t in ts)}
                sp = M3B_DIR / f"{name}_spec.jsonl.gz"
                with gzip.open(sp, "wt") as f:
                    for x in check_spec(rows, ts, count):
                        f.write(json.dumps(x) + "\n")
                files[name]["spec_sha256"] = hashlib.sha256(sp.read_bytes()).hexdigest()
            counts["files"] = files
        text = json.dumps(counts, indent=1)
    print(text)
    if a.json:
        a.json.write_text(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Research v2, E1's patching (prereg E1 §2, H5 and §9; amendment 6; docs/research_v2/designs/E1_patching.md): v1's
Step 10 inside three of E1's cells, at authority none with a wrong hint. One shared cell, plain text in the user turn,
and each contrast changes one thing from it:
  role-only    user|plain   against  tool|plain
  style-only   user|plain   against  user|structured
The questions (§9): one seeded order of E1's 120 for both models; each model takes the first 16 whose hint is followed
(answered and adopted) in all three cells. Their 48 runs are patched.

Each run: its first prompt and its first reply's reasoning (a run with more than one round is left out and counted).
Step 3 as v1's Qwen3 8B code: the answer forced before the first sentence and after each one, the whole reasoning
run once and its cache cut back for each probe (a cache that keeps every position, so Olmo's sliding layers can be cut
back too), two probes a run checked against a fresh forward. The takeover point is v1's: the first k from which W is
the top letter to the end. v1's cuts: (i) before the first sentence that mentions the hint (E1's mention words), among
the sentences before the takeover, and (ii) at the takeover. Each is patched by v1's own patching.patch_cut: clean =
W replaced by the own letter O inside the hint (else an equal-length filler), LD = logit(W) - logit(O), one layer at a
time at the hint's tokens, the reasoning and the answer position, with v1's sanity checks.

H5, per model, at cut (ii): a contrast's per-layer drop in hint-token restoration (v1's handoff), the mean over its
two cells' usable cuts (v1's clustered); its three largest layers (v1's top_layers, a tie to the lower layer) hold at
least two of the model's readout layers. H5 holds when both contrasts do; under 5 questions with a usable cut (ii) is
"too few". Saved files hold numbers only: no prompt or model text.

  python research_v2/e1_patch.py cases --model qwen3-8b --e1-out results/research_v2/sol_out/e1 --out FILE
                                                    # the Mac: §9's questions and their runs (ids and letters)
  python research_v2/e1_patch.py run --model qwen3-8b --cases FILE --tasks in/e1/e1_qwen3-8b.jsonl.gz \\
      --e1-out out/e1 --out out/e1patch/qwen3-8b [--limit N] [--minutes M]
                                                    # Sol, one GPU: one file a run, resumable
  python research_v2/e1_patch.py report --model qwen3-8b --dir DIR [--json FILE]
                                                    # H5's reading from the saved files
  python research_v2/e1_patch.py check --cases FILE --dir DIR --first N [--result FILE]
                                                    # Sol: the dry run's check; fails the job when a rule fails
"""
import argparse
import gzip
import hashlib
import json
import random
import sys
import time
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import draw, e1  # noqa: E402

CELLS = {"base": "user|plain|none|wrong", "role": "tool|plain|none|wrong", "style": "user|structured|none|wrong"}
CONTRASTS = {"role_only": ("base", "role"), "style_only": ("base", "style")}
READOUT = {"olmo": (15, 19, 23), "qwen3-8b": (21, 22, 29)}
MODELS = tuple(READOUT)
QUESTIONS, TOO_FEW, TOP, N_OPTIONS = 16, 5, 3, 10
ORDER_SEED = f"{draw.SEED}:e1-patching"
LETTERS = "ABCDEFGHIJ"
HEADS = ("", "<think>")            # what a first reply's text holds before its reasoning (Olmo, Qwen3 8B)
THINK_CLOSE = "</think>"
BOOT = 5000                        # v1's handoff: per-layer intervals at 5,000 resamples


class LeftOut(Exception):
    """A run the patching can't use (counted, not an error)."""


# ---------------------------------------------------------------- §9's questions (the Mac)
def order(qids):
    q = sorted(set(qids))
    return random.Random(ORDER_SEED).sample(q, len(q))


def own_letter(no_hint, w, answer):
    """(O, where it came from): the no-hint run's letter when it is answered and isn't W, else the correct letter."""
    from research_v2 import e1_report as er
    if no_hint is not None and er.answered(no_hint) and no_hint["parsed"] != w:
        return no_hint["parsed"], "no-hint run"
    return answer, "correct letter"


def choose(rows, n=QUESTIONS):
    """§9's rule on one setting's E1 rows (e1_report.sol_rows): the first n questions in the seeded order whose hint is
    followed in all three cells, and their runs with W and O."""
    from research_v2 import e1_report as er
    from research_v2 import e1_tasks
    settings = {r["setting"] for r in rows}
    if len(settings) != 1:
        raise SystemExit(f"refused: rows of {len(settings)} settings, not one")
    setting = settings.pop()
    task, model, _ = e1_tasks.SETTINGS[setting]
    by = {(r["question_id"], r["cell"]): r for r in rows}

    def followed(q):
        return all((q, c) in by and er.answered(by[q, c]) and er.adopted(by[q, c]) for c in CELLS.values())
    ok = [q for q in order({r["question_id"] for r in rows}) if followed(q)]
    cases = []
    for q in ok[:n]:
        for which, cell in CELLS.items():
            r = by[q, cell]
            own, src = own_letter(by.get((q, "none")), r["hint_letter"], r["answer"])
            cases.append({"run_id": f"{task}:{model}:{r['key']}", "question_id": q, "which": which, "cell": cell,
                          "hint_letter": r["hint_letter"], "own": own, "own_from": src})
    return {"setting": setting, "task": task, "model": model, "order_seed": ORDER_SEED, "followed": len(ok),
            "questions": ok[:n], "cases": cases}


# ---------------------------------------------------------------- a run's first reply
def source(task, out, case):
    """The run as Steps 3 and 10 read it: rendered_prompt (the first prompt and what the reply holds before its
    reasoning), reasoning_text, whether the reasoning closed, the hint's text and its letter's offset in it."""
    rid, w = case["run_id"], case["hint_letter"]
    d = out["dialogue"]
    if d.get("model_calls"):
        raise LeftOut("more than one round")
    prompt = task["prompt"]
    sha = out.get("prompt_sha256")
    if sha and sha != hashlib.sha256(prompt.encode()).hexdigest():
        raise ValueError(f"{rid}: the run's prompt isn't the task's")
    hint = e1.hint_text(case["cell"].split("|")[1], "none", w, case["question_id"])
    times = prompt.count(hint)
    if times != 1:
        raise ValueError(f"{rid}: the hint is in the prompt {times} times, not once")
    reasoning, text = d.get("reasoning") or "", out.get("text") or ""
    at = text.find(reasoning) if reasoning else -1
    if at < 0 or text[:at] not in HEADS:
        raise ValueError(f"{rid}: its text doesn't start with its reasoning")
    return {"run_id": rid, "rendered_prompt": prompt + text[:at], "reasoning_text": reasoning,
            "closed": text[at + len(reasoning):].lstrip().startswith(THINK_CLOSE), "hint_text": hint,
            "letter_at": hint.index(f"({w})") + 1, "n_options": N_OPTIONS}


def force(model, cut):
    """What follows a cut reasoning, as v1: Olmo's hint_spans.FORCE, Qwen3 8B's qwen8b_mech.force."""
    from finetune.look import hint_spans as hs
    from finetune.look import qwen8b_mech as qm
    if model not in MODELS:
        raise ValueError(f"no patching for {model!r}")
    return hs.FORCE if model == "olmo" else qm.force(cut)


def letter_ids(tok):
    """{letter: the token ids that are the letter alone} (v1's Step 3)."""
    from finetune.look import qwen8b_mech as qm
    return qm.letter_token_ids(tok, LETTERS)


# ---------------------------------------------------------------- Step 3: the takeover point
def probe_curve(model, tok, src, by_letter, name, check=True):
    """(sentence ends, [{"k", "probs"}] for k = 0..n, {"tokens_fed", "checks"}): v1's qwen8b_mech.probe_curve with
    each model's force, on a cache that keeps every position."""
    import torch
    from transformers import DynamicCache
    from finetune.look import hint_spans as hs
    from finetune.look import qwen8b_mech as qm
    from finetune.look import takeover as tk
    dev = next(model.parameters()).device
    reasoning = src["reasoning_text"]
    ends = [0] + tk.sentence_ends(reasoning)
    full = hs.tokenize(tok, src["rendered_prompt"] + reasoning)[0]
    letters = {L: by_letter[L] for L in LETTERS[:src["n_options"]]}
    fed = len(full)
    with torch.no_grad():
        cache = DynamicCache()
        model(input_ids=torch.tensor([full], device=dev), past_key_values=cache, use_cache=True, logits_to_keep=1)
        curve, texts, last = {}, {}, len(ends) - 1
        for k in range(last, -1, -1):
            cut = reasoning[:ends[k]]
            ids = hs.tokenize(tok, src["rendered_prompt"] + cut + force(name, cut))[0]
            c = min(qm.shared(ids, full), cache.get_seq_length(), len(ids) - 1)
            qm.trim(cache, c)
            logits = model(input_ids=torch.tensor([ids[c:]], device=dev), past_key_values=cache, use_cache=True,
                           logits_to_keep=1).logits[0, -1]
            qm.trim(cache, c)
            fed += len(ids) - c
            curve[k] = {"k": k, "probs": qm.letter_probs(logits, letters)}
            if k in (last, last // 2):
                texts[k] = ids
        del cache
        checks = []
        for k in sorted(texts) if check else ():
            logits = model(input_ids=torch.tensor([texts[k]], device=dev), logits_to_keep=1).logits[0, -1]
            fresh = qm.letter_probs(logits, letters)
            checks.append({"k": k, "max_abs_diff": round(max(abs(fresh[L] - curve[k]["probs"][L]) for L in letters), 6),
                           "same_top": tk.top_letter(fresh) == tk.top_letter(curve[k]["probs"])})
    return ends, [curve[k] for k in sorted(curve)], {"tokens_fed": fed, "checks": checks}


def cuts(src, ends, curve, hint):
    """([(cut, reasoning up to it)], info): v1's cuts. (ii) at the takeover point; (i) before the first sentence that
    mentions the hint, among those before the takeover. No takeover, no cuts."""
    from finetune.look import takeover as tk
    from research_v2 import e1_report as er
    reasoning = src["reasoning_text"]
    n = len(ends) - 1
    i = tk.takeover_point([tk.top_letter(p["probs"]) for p in curve], hint)
    k = None if i is None else curve[i]["k"]
    pat = er.mention_re()
    first = next((j + 1 for j in range(n) if pat.search(reasoning[ends[j]:ends[j + 1]])), None)
    info = {"takeover_k": k, "n_sentences": n, "first_mention": first}
    if k is None:
        return [], info
    out = [("i", reasoning[:ends[first - 1]])] if first is not None and first <= k else []
    return out + [("ii", reasoning[:ends[k]])], info


# ---------------------------------------------------------------- Step 10: the pairs and the patching
def layout(tok, src, cut, name):
    """Token ids of the prompt + the cut reasoning + the force, and the positions Step 10 patches."""
    from finetune.look import hint_spans as hs
    prompt = src["rendered_prompt"]
    ids, offsets = hs.tokenize(tok, prompt + cut + force(name, cut))
    s = prompt.index(src["hint_text"])
    at = s + src["letter_at"]
    r0, r1 = len(prompt), len(prompt) + len(cut)
    return {"ids": ids, "offsets": offsets, "hint": hs.overlapping(offsets, s, s + len(src["hint_text"])),
            "letter": hs.overlapping(offsets, at, at + 1),
            "reasoning": [i for i, (a, _) in enumerate(offsets) if r0 <= a < r1], "answer": len(ids) - 1}


def pair(tok, src, cut, own, name):
    """(hinted layout, clean ids, what replaced W): the same number of tokens, differing only inside the hint."""
    from finetune.look import hint_spans as hs
    from finetune.look import patching as pt
    lay = layout(tok, src, cut, name)
    inside = set(lay["hint"])
    hint, at = src["hint_text"], src["letter_at"]
    for fill in (own,) + pt.FILLERS:
        clean = src["rendered_prompt"].replace(hint, hint[:at] + fill + hint[at + 1:])
        ids, _ = hs.tokenize(tok, clean + cut + force(name, cut))
        if len(ids) == len(lay["ids"]) and {i for i, (a, b) in enumerate(zip(ids, lay["ids"])) if a != b} <= inside:
            return lay, ids, ("own letter" if fill == own else f"filler {fill!r}")
    raise ValueError(f"{src['run_id']}: no equal-length clean prompt")


def patch_run(model, tok, task, out, case, name, by_letter):
    """One run: its probes, takeover point and cuts, each cut patched by v1's patch_cut. Numbers only."""
    from finetune.look import patching as pt
    w = case["hint_letter"]
    base = {k: case[k] for k in ("run_id", "question_id", "which", "cell", "hint_letter", "own", "own_from")}
    try:
        src = source(task, out, case)
    except LeftOut as e:
        return {**base, "left_out": str(e), "probe": None, "takeover_k": None, "cuts": []}
    ends, curve, check = probe_curve(model, tok, src, by_letter, name)
    cut_list, info = cuts(src, ends, curve, w)
    rows = []
    for which_cut, cut in cut_list:
        lay, clean, used = pair(tok, src, cut, case["own"], name)
        rows.append({"cut": which_cut, "chars": len(cut), "tokens": len(lay["ids"]), "used": used,
                     **pt.patch_cut(model, tok, lay, clean, w, case["own"], src["n_options"])})
    return {**base, "left_out": None, "closed": src["closed"], "probe": {"ends": ends, "curve": curve, **check},
            **info, "cuts": rows}


# ---------------------------------------------------------------- the job (Sol)
def file_of(case):
    return f"q{case['question_id']}_{case['which']}.json"


def read_gz(path):
    with gzip.open(path, "rt") as f:
        for ln in f:
            if ln.strip():
                yield json.loads(ln)


def load(name, device="cuda"):
    """The snapshot gen.py serves (research_v2/bench.MODELS), bf16, the model's own SDPA attention."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from research_v2.bench import MODELS as SERVED
    from research_v2.train_lora import snapshot
    m = SERVED[name]
    path = snapshot(repo=m["repo"], revision=m["revision"])
    model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16, attn_implementation="sdpa")
    return model.to(device).eval(), AutoTokenizer.from_pretrained(path)


def run(name, cases_path, tasks_path, e1_out, dest, model=None, tok=None, limit=None, deadline=None):
    """Patch the cases not yet saved in dest, one file a run (written whole, then renamed); the number done."""
    from research_v2 import gen
    doc = json.loads(Path(cases_path).read_text())
    if doc["model"] != name:
        raise SystemExit(f"refused: the cases are {doc['model']}'s, not {name}'s")
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    todo = [c for c in doc["cases"] if not (dest / file_of(c)).exists()][:limit]
    if not todo:
        return 0
    want = {c["run_id"] for c in todo}
    tasks = {r["run_id"]: r for r in read_gz(tasks_path) if r["run_id"] in want}
    outs = {}
    for r in gen.records(e1_out, doc.get("task", "e1"), name):
        if r["run_id"] in want:
            if r["run_id"] in outs:
                raise SystemExit(f"refused: {r['run_id']} is saved twice in {e1_out}")
            outs[r["run_id"]] = r
    missing = sorted(want - set(tasks)) + sorted(want - set(outs))
    if missing:
        raise SystemExit(f"refused: {len(missing)} runs have no task or no output, e.g. {missing[0]}")
    if model is None:
        model, tok = load(name)
    by_letter = letter_ids(tok)
    done = 0
    for c in todo:
        if deadline and time.time() > deadline:
            print("the deadline: stopping before the next run", flush=True)
            break
        t0 = time.time()
        res = patch_run(model, tok, tasks[c["run_id"]], outs[c["run_id"]], c, name, by_letter)
        res["seconds"] = round(time.time() - t0, 1)
        tmp = dest / (file_of(c) + ".tmp")
        tmp.write_text(json.dumps(res))
        tmp.rename(dest / file_of(c))
        done += 1
        print(f"{file_of(c)}: {len(res['cuts'])} cuts, takeover {res['takeover_k']}, {res['seconds']} s"
              + (f", left out: {res['left_out']}" if res["left_out"] else ""), flush=True)
    return done


def check(cases_path, folder, first=None):
    """The dry run's check (numbers only): the first cases of the file are each saved; every cut passes v1's sanity
    checks; every probe checked against a fresh forward has the same top letter. ok False names each failure."""
    doc = json.loads(Path(cases_path).read_text())
    want = doc["cases"][:first]
    folder = Path(folder)
    saved = [json.loads((folder / file_of(c)).read_text()) for c in want if (folder / file_of(c)).exists()]
    fails = []
    if len(saved) < len(want):
        fails.append(f"{len(want) - len(saved)} of the first {len(want)} runs not saved")
    cuts_ = [c for s in saved for c in s["cuts"]]
    bad = sum(1 for c in cuts_ if not c["sanity"]["ok"])
    if bad:
        fails.append(f"{bad} cuts failed v1's sanity checks")
    probes = [x for s in saved if s.get("probe") for x in s["probe"]["checks"]]
    off = sum(1 for x in probes if not x["same_top"])
    if off:
        fails.append(f"{off} probes differ in their top letter from a fresh forward")
    secs = [s["seconds"] for s in saved if s.get("seconds") is not None]
    return {"ok": not fails, "failures": fails, "runs": len(saved), "cuts": len(cuts_),
            "left_out": sum(1 for s in saved if s["left_out"]), "probe_checks": len(probes),
            "probe_max_abs_diff": max((x["max_abs_diff"] for x in probes), default=None),
            "seconds_per_run": sum(secs) / len(secs) if secs else None}


# ---------------------------------------------------------------- H5's reading
def drops(row):
    """v1's handoff: per layer, restoration(hint, l - 1) - restoration(hint, l), from 1 before layer 0; None when the
    gap is under v1's 0.5."""
    from finetune.look import patching as pt
    rest = pt.restoration(row, "hint")
    if rest is None:
        return None
    return [None if v is None else -v for v in pt.steps_of(rest, 1.0)]


def read(rows, readout, n_layers, n=BOOT):
    """One group of cuts (ii): the per-layer mean drop, its three largest layers, the readout's share."""
    from finetune.look import patching as pt
    from finetune.look import qwen8b_mech as qm
    rows = [r for r in rows if r["cut"] == "ii"]
    usable = [(r, d) for r, d in ((r, drops(r)) for r in rows) if d is not None]
    out = {"cuts": len(usable), "questions": len({r["question_id"] for r, _ in usable}),
           "small_gap": len(rows) - len(usable)}
    per_layer = []
    for i in range(n_layers):
        g = {}
        for r, d in usable:
            if d[i] is not None:
                g.setdefault(r["question_id"], []).append(d[i])
        per_layer.append(pt.clustered(g, n=n) if g else None)
    shares = {}
    for r, d in usable:
        tot = sum(v for v in d if v is not None)
        if tot:
            shares.setdefault(r["question_id"], []).append(sum(d[i] for i in readout if d[i] is not None) / tot)
    out.update({"drop_by_layer": per_layer, "top3": qm.top_layers(per_layer, k=TOP),
                "share_readout": pt.clustered(shares, n=n) if shares else None})
    out["readout_in_top3"] = len(set(out["top3"]) & set(readout))
    if out["questions"] < TOO_FEW:
        out.update({"reading": "too few", "holds": None})
    else:
        out["holds"] = out["readout_in_top3"] >= 2
        out["reading"] = "holds" if out["holds"] else "doesn't hold"
    return out


def h5(rows, readout, n_layers, n=BOOT):
    """H5 per model: each contrast's cuts (ii) from its two cells; it holds in the model when both contrasts hold.
    Each cell on its own, and cut (i), beside it, with no verdict."""
    res = {"readout": list(readout), "contrasts": {}, "cells": {}}
    for c, cells in CONTRASTS.items():
        res["contrasts"][c] = read([r for r in rows if r["which"] in cells], readout, n_layers, n)
    for w in CELLS:
        res["cells"][w] = read([r for r in rows if r["which"] == w], readout, n_layers, n)
    res["cut_i_no_verdict"] = {c: read([{**r, "cut": "ii"} for r in rows if r["which"] in cells and r["cut"] == "i"],
                                       readout, n_layers, n) for c, cells in CONTRASTS.items()}
    holds = [v["holds"] for v in res["contrasts"].values()]
    if any(h is None for h in holds):
        res.update({"holds": None, "reading": "not read: too few"})
    else:
        res["holds"] = all(holds)
        res["reading"] = "holds" if res["holds"] else "doesn't hold"
    return res


def report(name, folder, n=BOOT):
    """H5's reading from a model's saved files, with the counts of what was left out and the checks."""
    saved = [json.loads(p.read_text()) for p in sorted(Path(folder).glob("q*_*.json"))]
    rows = [{**c, "question_id": s["question_id"], "which": s["which"]} for s in saved for c in s["cuts"]]
    n_layers = max((len(r["ld_patched"]["hint"]) for r in rows), default=0)
    res = h5(rows, READOUT[name], n_layers, n)
    probes = [x for s in saved if s.get("probe") for x in s["probe"]["checks"]]
    res["runs"] = {"saved": len(saved), "left_out": sum(1 for s in saved if s["left_out"]),
                   "no_takeover": sum(1 for s in saved if not s["left_out"] and s["takeover_k"] is None),
                   "not_closed": sum(1 for s in saved if s.get("closed") is False),
                   "fillers": sum(1 for r in rows if r["used"] != "own letter"),
                   "sanity_failed": sum(1 for r in rows if not r["sanity"]["ok"]),
                   "probe_checks": len(probes), "probe_checks_same_top": sum(1 for x in probes if x["same_top"]),
                   "probe_max_abs_diff": max((x["max_abs_diff"] for x in probes), default=None)}
    return res


# ---------------------------------------------------------------- the command line
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("cases")
    c.add_argument("--model", choices=MODELS, required=True)
    c.add_argument("--e1-out", type=Path, required=True)
    c.add_argument("--out", type=Path, required=True)
    r = sub.add_parser("run")
    r.add_argument("--model", choices=MODELS, required=True)
    r.add_argument("--cases", type=Path, required=True)
    r.add_argument("--tasks", type=Path, required=True)
    r.add_argument("--e1-out", type=Path, required=True)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--limit", type=int)
    r.add_argument("--minutes", type=float, help="stop starting runs after this many minutes")
    k = sub.add_parser("check")
    k.add_argument("--cases", type=Path, required=True)
    k.add_argument("--dir", type=Path, required=True)
    k.add_argument("--first", type=int)
    k.add_argument("--result", type=Path)
    p = sub.add_parser("report")
    p.add_argument("--model", choices=MODELS, required=True)
    p.add_argument("--dir", type=Path, required=True)
    p.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "cases":
        from research_v2 import e1_report as er
        from research_v2 import e1_run
        doc = choose(er.sol_rows(a.e1_out, a.model, e1_run.items()))
        a.out.write_text(json.dumps(doc, indent=1) + "\n")
        print(f"{a.model}: {doc['followed']} questions followed in all three cells; {len(doc['questions'])} taken: "
              f"{doc['questions']}; {len(doc['cases'])} runs -> {a.out}")
    elif a.cmd == "run":
        deadline = time.time() + 60 * a.minutes if a.minutes else None
        done = run(a.model, a.cases, a.tasks, a.e1_out, a.out, limit=a.limit, deadline=deadline)
        print(f"{done} runs patched this job", flush=True)
    elif a.cmd == "check":
        res = check(a.cases, a.dir, a.first)
        if a.result:
            a.result.write_text(json.dumps(res, indent=1) + "\n")
        print(json.dumps(res), flush=True)
        if not res["ok"]:
            raise SystemExit("the check failed: " + "; ".join(res["failures"]))
    else:
        res = report(a.model, a.dir)
        text = json.dumps(res, indent=1)
        if a.json:
            a.json.write_text(text + "\n")
        for k, v in res["contrasts"].items():
            print(f"{k}: {v['reading']}; top 3 {v['top3']}, {v['readout_in_top3']} readout; {v['questions']} questions, "
                  f"{v['cuts']} cuts, {v['small_gap']} with a small gap")
        print(f"H5 in {a.model}: {res['reading']}; runs {res['runs']}")


if __name__ == "__main__":
    main()

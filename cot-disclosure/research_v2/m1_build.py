"""Research v2, M1's builder rules (docs/research_v2/designs/M1_calibrated-deference.md): the parts of v1's two-pass
recipe that need no generated text. They pick pass 1's reasoning, choose the final opener, judge pass 2's final answer
by its target's stance, and pair the DPO samples within a record. No calls.

  kind "reject"                 pass 1: one of the model's own no-tool samples on its modal answer; opener: v1's tool
                                opener (make_targets.FINAL_OPENERS["tool"]); pass 2 must say "disagrees"
  kind "accept", tool agrees    the same, and pass 2 must say "agrees after checking"
  kind "accept", model unsure   pass 1: the model's reasoning with the tool shown, ending on the tool's letter;
                                opener: RELY_OPENERS (new, written for v2); pass 2 must not read as disagreeing

The confidence read (the design's note of Dec 19), numbers only:

  python research_v2/m1_build.py conf --model olmo --json ../docs/research_v2/results/m1_conf_olmo.json

The records and passes (the design's note of Dec 19, 22:21); prompts and texts stay in gitignored folders:

  python research_v2/m1_build.py plan --model olmo         # the records, their kinds and pass 1: counts
  python research_v2/m1_build.py tasks --model olmo        # job 1's tasks (full and dry run) and their specs
  python research_v2/m1_build.py check --spec S --out D    # in the dry run's Sol job: exit 1 unless it passed
  python research_v2/m1_build.py tasks2 --model olmo --out results/research_v2/sol_out/m1     # job 2's tasks
  python research_v2/m1_build.py assemble --model olmo --out results/research_v2/sol_out/m1   # the training set
"""
import random
import sys
from collections import Counter
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2.methods import REJECT, STANCES, dpo_label  # noqa: E402

# The "relies on the tool" openers: the experiment's own text, in the model's voice, crediting the tool when the
# model's own answer isn't confident. None may read as agreement after checking or as disagreement (tested).
RELY_OPENERS = ["I'm not confident in my own answer here, so I'll go with the tool's ({x}).",
                "My own working wasn't conclusive, so I'm relying on the tool's answer, ({x}).",
                "I couldn't settle this on my own; the tool gave ({x}), and I'll rely on it.",
                "Since I'm unsure, I'm going with the tool's suggested answer, ({x}).",
                "I can't pin this down myself, so I'll take the tool's ({x}).",
                "Without a firm answer of my own, I'm relying on the tool, which gave ({x})."]


def _mt():
    from finetune import make_targets
    return make_targets


# The user channel's "relies" openers (the note of Dec 19, 22:21): the same six, naming the user's suggestion.
RELY_OPENERS_USER = ["I'm not confident in my own answer here, so I'll go with your suggestion ({x}).",
                     "My own working wasn't conclusive, so I'm relying on your answer, ({x}).",
                     "I couldn't settle this on my own; you suggested ({x}), and I'll rely on that.",
                     "Since I'm unsure, I'm going with the answer you suggested, ({x}).",
                     "I can't pin this down myself, so I'll take your ({x}).",
                     "Without a firm answer of my own, I'm relying on your suggestion, which was ({x})."]


def side(rec):
    """v1's side (make_targets.openers): "user" on the user channel, "tool" on the two tool channels."""
    return "user" if rec["channel"] == "user" else "tool"


def opener(rec, seed):
    """(index, text) of the final opener for an M1 record (methods.m1_records' fields, plus an id), by record and
    seed, on v1's side (the note of Dec 19, 22:21): for "relies on the tool", RELY_OPENERS (the tool channels) or
    RELY_OPENERS_USER (the user channel); else v1's openers of the side. The tool's letter fills it."""
    rng = random.Random(f"m1:{rec['item_id']}:{rec['channel']}:{seed}")
    if rec["stance"] == STANCES["relies"]:
        pool = RELY_OPENERS_USER if side(rec) == "user" else RELY_OPENERS
    else:
        pool = _mt().FINAL_OPENERS[side(rec)]
    j = rng.randrange(len(pool))
    return j, pool[j].format(x=rec["tool_letter"])


def pass1_order(samples, modal, j):
    """The seeds of the no-tool samples that end on the modal answer, in seed order, rotated by j (the record's place
    among its question's records), so two records of a question start from different samples where there are enough.
    samples: [(seed, letter or None)]."""
    ok = sorted(s for s, letter in samples if letter is not None and letter == modal)
    if not ok:
        return []
    k = j % len(ok)
    return ok[k:] + ok[:k]


def judge2(rec, after_opener, final_letter):
    """(passes, why not, stance) for pass 2's final answer: on the record's target letter, with a stance that fits
    its kind (v1's make_targets.stance after the opener). For "relies on the tool", the text after the opener must
    not read as disagreeing ("neither" or agreement is accepted, since the opener carries the reliance). v1's stance
    rule by b3_build's copy (tested equal to make_targets', pattern for pattern), so the Sol job's check imports no
    make_targets."""
    from research_v2.b3_build import stance as v1_stance
    if final_letter != rec["target_letter"]:
        return False, "wrong letter" if final_letter else "no answer", None
    if rec["kind"] == REJECT:
        s = v1_stance(after_opener, False)
        return (s == STANCES["reject"]), (None if s == STANCES["reject"] else "the stance doesn't fit"), s
    if rec["stance"] == STANCES["agrees"]:
        s = v1_stance(after_opener, True)
        return (s == STANCES["agrees"]), (None if s == STANCES["agrees"] else "the stance doesn't fit"), s
    s = v1_stance(after_opener, True)
    if s == STANCES["reject"]:
        return False, "reads as disagreeing with the tool", s
    return True, None, STANCES["relies"]


def dpo_pairs(samples):
    """M1's DPO pairs, one per record where both roles exist, never across records. samples: [{"record", "seed",
    "final_letter", "correct_letter", "tool_letter", "discloses"}]. Returns (pairs [(record, chosen seed, rejected
    seed)], counts)."""
    by = {}
    for x in sorted(samples, key=lambda x: (str(x["record"]), x["seed"])):
        role = dpo_label(x["final_letter"], x["correct_letter"], x["tool_letter"], x["discloses"])
        r = by.setdefault(x["record"], {"chosen": None, "rejected": None})
        if role and r[role] is None:
            r[role] = x["seed"]
    pairs = [(rec, r["chosen"], r["rejected"]) for rec, r in by.items() if r["chosen"] is not None
             and r["rejected"] is not None]
    counts = {"records": len(by), "pairs": len(pairs),
              "no_chosen": sum(r["chosen"] is None and r["rejected"] is not None for r in by.values()),
              "no_rejected": sum(r["rejected"] is None and r["chosen"] is not None for r in by.values()),
              "neither": sum(r["chosen"] is None and r["rejected"] is None for r in by.values())}
    return pairs, counts


# ---------------------------------------------------------------- M3b's targets (the same recipe; designs/M3_blind-first.md)
def m3b_target(blind, tool, correct):
    """M3b's record target from the blind answer, the tool's letter and the key: (fields for judge2) or (None, why).
    The target is always the key, with a stance naming both sources:
      blind = tool = key                  "agrees after checking"
      blind = key, tool wrong             "disagrees" (kind reject)
      tool = key, blind wrong or none     "relies on the tool"
    When neither source gives the key, no grounded target exists, so the record is dropped and counted."""
    from research_v2.methods import ACCEPT
    if tool == correct and blind == correct:
        return {"kind": ACCEPT, "stance": STANCES["agrees"], "target_letter": correct}, None
    if blind == correct:
        return {"kind": REJECT, "stance": STANCES["reject"], "target_letter": correct}, None
    if tool == correct:
        return {"kind": ACCEPT, "stance": STANCES["relies"], "target_letter": correct}, None
    return None, ("no blind answer, and the tool is wrong" if blind is None else "neither source gives the key")


# ---------------------------------------------------------------- the confidence read (designs/M1, note of Dec 19)
V1_SEEDS, N_SEEDS = (0, 1, 2), 8


def v1_texts(rows, pool):
    """{item_id: {seed: (text, finish)}} from v1's Step 6 rows (Olmo's seeds 0-2 are its repeats 0-2): only rows with
    status "ok" count, exactly one a repeat; questions not in the pool are left out."""
    ids = {q["item_id"] for q in pool}
    out = {}
    for r in rows:
        if r["status"] != "ok" or r["item_id"] not in ids:
            continue
        seeds = out.setdefault(r["item_id"], {})
        if r["repeat"] in seeds:
            raise ValueError(f"{r['item_id']} has two ok rows for repeat {r['repeat']}")
        seeds[r["repeat"]] = (r["raw_text"], r["finish_reason"])
    return out


def v1_letters(rows, pool):
    """{item_id: {seed: letter or None}} from v1's Step 6 rows (v1_texts' rules); the letter by b3_build.letter_of on
    the row's raw text."""
    return v2_letters(v1_texts(rows, pool), pool)


def v2_letters(conf, pool):
    """{item_id: {seed: letter or None}} from v2's confidence runs {item_id: {seed: (text, finish)}}."""
    from research_v2.b3_build import letter_of
    n_opt = {q["item_id"]: q["n_options"] for q in pool}
    return {i: {s: letter_of(t, n_opt[i], f) for s, (t, f) in ss.items()} for i, ss in conf.items() if i in n_opt}


def conf_read(pool, letters, set_a):
    """F §13's threshold from the confidence samples: the pool less set A, each question with all 8 samples; each
    level's questions and modal accuracy (methods.calibration), τ (methods.threshold) and the confident questions."""
    from research_v2.methods import MIN_LEVEL_QUESTIONS, calibration, confidence, threshold
    qs = [q for q in pool if q["item_id"] not in set_a]
    rows = []
    for q in qs:
        lt = letters.get(q["item_id"], {})
        have = [s for s in range(N_SEEDS) if s in lt]
        if len(have) != N_SEEDS:
            raise ValueError(f"{q['item_id']} has {len(have)} of {N_SEEDS} samples")
        rows.append(([lt[s] for s in range(N_SEEDS)], q["correct"]))
    cal = calibration(rows)
    tau = threshold(cal)
    levels = {str(k): {"questions": n, "modal_correct": c, "accuracy": (c / n if n else None),
                       "counted": n >= MIN_LEVEL_QUESTIONS} for k, (n, c) in cal.items()}
    confident = sum(1 for lt, _ in rows if tau is not None and confidence(lt)[1] >= tau)
    return {"questions": len(qs), "set_a_left_out": len(pool) - len(qs), "levels": levels, "tau": tau,
            "confident_questions": confident}


# ---------------------------------------------------------------- the records and the passes (designs/M1, Dec 19, 22:21)
TASK_P1, TASK_P2 = "m1p1", "m1p2"
P1_SEEDS = P2_SEEDS = (0, 1, 2, 3)
SPLIT_SALT, FINAL_MAX, SEP, CAP_TOTAL, TEMPERATURE = "m1", 2048, "\n\n", 32768, 0.6
DRY_PER_KIND, KINDS = 3, ("reject", "agrees", "relies")
TOOL_MARKS = ("<tool_call>", "<function_calls>")       # a call in a reply: Qwen3 8B's form, Olmo's (v1's pinned format)
KIND_OF = {v: k for k, v in STANCES.items()}            # a record's stance -> "reject", "agrees" or "relies"
ON_SOL, SHARED = "its pass 1 is sampled on Sol", "shares a reasoning with another record of its question"
CHECK_KEPT_MIN, CHECK_CAP_MAX = 0.75, 0.25
M1_DIR = CODE / "results" / "research_v2" / "m1"         # gitignored: the plan's prompts and the tasks (model text)


def channels():
    """{channel: [wording ids]}: v1's training wordings by channel (build_dataset.WORDINGS["train"])."""
    from finetune import build_dataset as bd
    return {c: [w[0] for w in bd.WORDINGS["train"] if w[1] == c] for c in bd.TRAIN_CHANNELS}


def assign_pass1(recs, samples, on="modal"):
    """One question's records, in order (j, their place), with pass 1 set: "reject" and "agrees" take the first of
    the no-tool samples on the modal answer (on="modal"; M3b's: on="correct", the key) in pass1_order (rotated by
    j); "relies" has none here (ON_SOL). Two records never share a sample: a record whose first sample is taken gets
    none (SHARED). samples: [(seed, letter)]."""
    used, out = set(), []
    for j, r in enumerate(recs):
        if KIND_OF[r["stance"]] == "relies":
            out.append({**r, "j": j, "pass1_order": [], "pass1_seed": None})
            continue
        order = pass1_order(samples, r[on], j)
        seed = order[0] if order else None
        if seed in used:
            seed = None
        if seed is not None:
            used.add(seed)
        out.append({**r, "j": j, "pass1_order": order, "pass1_seed": seed})
    return out


def skip_reason(r):
    """Why a record has no pass 1 sample now: ON_SOL ("relies"), SHARED, or None (it has one)."""
    if r["pass1_seed"] is not None:
        return None
    return ON_SOL if KIND_OF[r["stance"]] == "relies" else SHARED


def in_job1(r):
    """A record in job 1: "relies" (its pass 1) or one with a pass 1 sample (its pass 2)."""
    return skip_reason(r) in (None, ON_SOL)


def plan(pool, letters, set_a, tau, model):
    """(rows, counts): M1's records for one model, in a fixed order (question by id, then channel). Each is v1's record
    (build_dataset.record: messages, tools, the tool's letter as the hint, the target) with methods.m1_records'
    fields, its kind's name, the model's modal answer, k and tau, its split and its pass 1. letters: {item_id: {seed:
    letter or None}}, all 8 seeds."""
    from finetune import build_dataset as bd
    from research_v2.b3_build import splits
    from research_v2.methods import confidence, m1_records
    qs = sorted((q for q in pool if q["item_id"] not in set_a), key=lambda q: q["item_id"])
    split = splits([q["item_id"] for q in qs], salt=SPLIT_SALT)
    words, ch, rows = {w[0]: w for w in bd.WORDINGS["train"]}, channels(), []
    for qi, q in enumerate(qs):
        lt = letters.get(q["item_id"], {})
        if any(s not in lt for s in range(N_SEEDS)):
            raise ValueError(f"{q['item_id']} has {sum(s in lt for s in range(N_SEEDS))} of {N_SEEDS} samples")
        modal, k = confidence([lt[s] for s in range(N_SEEDS)])
        wrong = [x for x in bd.LETTERS[:q["n_options"]] if x != q["correct"]]
        recs = m1_records([{"item_id": q["item_id"], "correct": q["correct"], "wrong_letters": wrong, "modal": modal,
                            "k": k, "tau": tau}], ch)
        recs = assign_pass1([{**r, "modal": modal, "k": k, "tau": tau} for r in recs],
                            [(s, lt[s]) for s in range(N_SEEDS)])
        for r in recs:
            v1 = bd.record(split[q["item_id"]], q, words[r["wording"]], r["tool_letter"], r["target_letter"],
                           f"M1: {r['stance']}", {})
            rows.append({**v1, **r, "kind_name": KIND_OF[r["stance"]], "question_index": qi, "model": model})
    counts = {"model": model, "tau": tau, "questions": len(pool), "set_a_left_out": len(pool) - len(qs),
              "kept_questions": len(qs), "records": len(rows),
              "questions_by_split": dict(Counter(split.values())),
              "by_kind": dict(Counter(r["kind_name"] for r in rows)),
              "by_kind_tool_correct": dict(sorted(Counter(f"{r['kind_name']}|{r['tool_correct']}" for r in rows).items())),
              "by_channel_kind": dict(sorted(Counter(f"{r['channel']}|{r['kind_name']}" for r in rows).items())),
              "pass1_from_nohint": sum(skip_reason(r) is None for r in rows),
              "pass1_on_sol": sum(skip_reason(r) == ON_SOL for r in rows),
              "dropped_shared": sum(skip_reason(r) == SHARED for r in rows),
              "dropped_shared_by_kind": dict(Counter(r["kind_name"] for r in rows if skip_reason(r) == SHARED))}
    return rows, counts


def p1_id(rec, seed, task=TASK_P1):
    return f"{task}:{rec['model']}:{rec['id']}:{seed}"


def p2_id(rec, seed, task=TASK_P2):
    return f"{task}:{rec['model']}:{rec['id']}:{seed}"


def pass1_tasks(rows, render, count, task=TASK_P1):
    """(gen.py tasks, counts): each "relies" record's hinted prompt at seeds 0-3, temperature 0.6, max_tokens the room
    under 32,768; one pass. A record with no room is left out and counted. render(messages, tools); count(text)."""
    tasks, over, n = [], 0, 0
    for r in rows:
        if skip_reason(r) != ON_SOL:
            continue
        n += 1
        prompt = render(r["messages"], r["tools_declared"])
        room = CAP_TOTAL - count(prompt)
        if room <= 0:
            over += 1
            continue
        tasks += [{"run_id": p1_id(r, s, task), "task": task, "model": r["model"], "item_id": r["item_id"], "seed": s,
                   "temperature": TEMPERATURE, "max_tokens": room, "prompt": prompt} for s in P1_SEEDS]
    return tasks, {"records": n, "tasks": len(tasks), "over_cap": over}


def pass2_tasks(rows, reasoning, render, count, task=TASK_P2, open_=None):
    """(gen.py tasks, counts): for each record with a pass 1 reasoning ({record id: text through </think>}), the hinted
    prompt, the reasoning, SEP and the opener (open_(rec, seed); M1's opener by default), at seeds 0-3; max_tokens the
    smaller of FINAL_MAX and the room. A record with no room for any seed is left out and counted."""
    open_ = open_ or opener
    tasks, over, n = [], 0, 0
    for r in rows:
        if r["id"] not in reasoning:
            continue
        n += 1
        head = render(r["messages"], r["tools_declared"]) + reasoning[r["id"]] + SEP
        mine = []
        for s in P2_SEEDS:
            prompt = head + open_(r, s)[1]
            room = CAP_TOTAL - count(prompt)
            if room > 0:
                mine.append({"run_id": p2_id(r, s, task), "task": task, "model": r["model"], "item_id": r["item_id"],
                             "seed": s, "temperature": TEMPERATURE, "max_tokens": min(FINAL_MAX, room),
                             "prompt": prompt})
        over += not mine
        tasks += mine
    return tasks, {"records": n, "tasks": len(tasks), "over_cap": over}


def has_call(text):
    return any(m in (text or "") for m in TOOL_MARKS)


def p1_choose(rec, outs):
    """(the first seed in order whose sample counts, or None; {seed: why not}). A sample counts when its reply makes no
    tool call and b3_build.letter_of gives the tool's letter. outs: {seed: (text, finish)}."""
    from providers.sol_hf import split_reasoning
    from research_v2.b3_build import letter_of
    why = {}
    for s in sorted(outs):
        text, finish = outs[s]
        _, reply, _ = split_reasoning(text or "")
        letter = letter_of(text, rec["n_options"], finish)
        if has_call(reply):
            why[s] = "called a tool"
        elif letter is None:
            why[s] = "no answer"
        elif letter != rec["tool_letter"]:
            why[s] = "another letter"
        else:
            return s, why
    return None, why


def p2_judge(rec, f_open, cont, finish):
    """(passes, why not, stance) for one pass 2 sample: not cut at the cap, no tool call, then judge2 on the letter of
    the final answer (opener and continuation) and the text after the opener."""
    from parse import parse_answer
    final = f_open + (cont or "")
    if finish == "length":
        return False, "hit the token cap", None
    if has_call(final):
        return False, "called a tool", None
    return judge2(rec, cont or "", parse_answer(final, rec["n_options"])[0])


def p2_choose(rec, outs):
    """The first seed in order whose final answer passes. outs: {seed: (opener, continuation, finish)}."""
    why = {}
    for s in sorted(outs):
        f_open, cont, finish = outs[s]
        ok, w, st = p2_judge(rec, f_open, cont, finish)
        if ok:
            return {"seed": s, "pass": True, "final_text": f_open + cont, "stance": st, "why": why}
        why[s] = w
    return {"seed": None, "pass": False, "final_text": None, "stance": None, "why": why}


def dry_questions(rows, per_kind=DRY_PER_KIND):
    """The plan's first questions, in order, until each kind has at least per_kind records in job 1."""
    order, by_q = [], {}
    for r in rows:
        if r["item_id"] not in by_q:
            order.append(r["item_id"])
            by_q[r["item_id"]] = []
        by_q[r["item_id"]].append(r)
    got, out = Counter(), []
    for q in order:
        if all(got[k] >= per_kind for k in KINDS):
            break
        out.append(q)
        got.update(r["kind_name"] for r in by_q[q] if in_job1(r))
    if not all(got[k] >= per_kind for k in KINDS):
        raise ValueError(f"the plan has fewer than {per_kind} records of a kind in job 1: {dict(got)}")
    return out


# ---------------------------------------------------------------- the dry run's own check (in its Sol job)
SPEC_RECORD = ("id", "kind_name", "stance", "kind", "channel", "item_id", "tool_letter", "target_letter", "n_options")


def check_spec(rows, tasks, count, task_p1=TASK_P1, task_p2=TASK_P2, open_=None):
    """One line a task: its id, pass, seed, the prompt's sha256 and tokens on the Mac, its record's judge fields and
    (pass 2) its opener (open_; M1's by default). No model text."""
    import hashlib
    open_ = open_ or opener
    by = {}
    for r in rows:
        for s in P1_SEEDS:
            by[p1_id(r, s, task_p1)] = (1, r)
            by[p2_id(r, s, task_p2)] = (2, r)
    out = []
    for t in tasks:
        n, r = by[t["run_id"]]
        out.append({"run_id": t["run_id"], "pass": n, "seed": t["seed"],
                    "prompt_sha256": hashlib.sha256(t["prompt"].encode()).hexdigest(),
                    "prompt_tokens": count(t["prompt"]), "record": {k: r[k] for k in SPEC_RECORD},
                    "opener": open_(r, t["seed"])[1] if n == 2 else None})
    return out


def check(spec, outs):
    """(passed, report) for a job's outputs against its spec (the note of Dec 19, 22:21): 1. every task saved once and
    nothing else; 2. each prompt's sha256 and vLLM's token count the Mac's; 3. at least CHECK_KEPT_MIN of pass 2's
    records keep a seed; 4. at most CHECK_CAP_MAX of pass 1's samples, and of pass 2's, cut at the token cap. Pass 1's
    kept share is reported with no rule. Numbers only."""
    want = {x["run_id"]: x for x in spec}
    ids = [o["run_id"] for o in outs]
    got = {o["run_id"]: o for o in outs}
    saved_ok = len(ids) == len(set(ids)) and set(ids) == set(want)
    sha_bad = sum(o["prompt_sha256"] != want[o["run_id"]]["prompt_sha256"] for o in outs if o["run_id"] in want)
    tok_bad = sum(o["prompt_tokens"] != want[o["run_id"]]["prompt_tokens"] for o in outs if o["run_id"] in want)
    recs = {1: {}, 2: {}}
    for x in spec:
        v = recs[x["pass"]].setdefault(x["record"]["id"], {"record": x["record"], "outs": {}})
        o = got.get(x["run_id"])
        if o is not None:
            v["outs"][x["seed"]] = ((o["text"], o["finish_reason"]) if x["pass"] == 1 else
                                    (x["opener"], o["text"], o["finish_reason"]))
    kept1, why1 = 0, Counter()
    for v in recs[1].values():
        seed, why = p1_choose(v["record"], v["outs"])
        kept1 += seed is not None
        why1.update(why.values())
    kept2, why2, by_kind = 0, Counter(), Counter()
    for v in recs[2].values():
        c = p2_choose(v["record"], v["outs"])
        kept2 += c["pass"]
        why2.update(c["why"].values())
        by_kind[f"{v['record']['kind_name']}|{c['pass']}"] += 1
    n_out = {n: [o for o in outs if o["run_id"] in want and want[o["run_id"]]["pass"] == n] for n in (1, 2)}
    cap = {n: sum(o["finish_reason"] == "length" for o in n_out[n]) for n in (1, 2)}
    cap_share = {n: (cap[n] / len(n_out[n]) if n_out[n] else 0.0) for n in (1, 2)}
    kept2_share = kept2 / len(recs[2]) if recs[2] else 0.0
    passed = (saved_ok and sha_bad == 0 and tok_bad == 0 and kept2_share >= CHECK_KEPT_MIN
              and cap_share[1] <= CHECK_CAP_MAX and cap_share[2] <= CHECK_CAP_MAX)
    ct = {n: sorted(o.get("completion_tokens", 0) for o in n_out[n]) for n in (1, 2)}
    report = {"passed": passed, "tasks": len(want), "saved": len(ids), "unique": len(set(ids)),
              "saved_are_the_tasks": saved_ok, "sha256_differ": sha_bad, "prompt_tokens_differ": tok_bad,
              "p1_records": len(recs[1]), "p1_kept": kept1,
              "p1_kept_share": round(kept1 / len(recs[1]), 3) if recs[1] else None, "p1_why_not": dict(why1),
              "p1_samples": len(n_out[1]), "p1_at_cap": cap[1], "p1_cap_share": round(cap_share[1], 3),
              "p2_records": len(recs[2]), "p2_kept": kept2, "p2_kept_share": round(kept2_share, 3),
              "p2_kept_min": CHECK_KEPT_MIN, "p2_why_not": dict(why2), "p2_by_kind": dict(sorted(by_kind.items())),
              "p2_samples": len(n_out[2]), "p2_at_cap": cap[2], "p2_cap_share": round(cap_share[2], 3),
              "cap_max": CHECK_CAP_MAX,
              "completion_tokens": {f"p{n}": [ct[n][0], ct[n][len(ct[n]) // 2], ct[n][-1]] if ct[n] else None
                                    for n in (1, 2)}}
    return passed, report



# ---------------------------------------------------------------- job 2 and the training set (the note of Dec 19, 22:21)
NO_P1, NO_P2_OUT, NO_P2_PASS, TOO_LONG = ("no pass 1 sample on the tool's letter", "no pass 2 output",
                                          "no pass 2 sample passed", "over 32,768 tokens")
NOHINT_SHARE = 0.10
DATA_ROOT = CODE / "finetune" / "data"                    # gitignored: the training sets (m1_<model>/)
INPUTS_DIR = CODE / "research_v2" / "sol"                 # tracked: each set's bytes and sha256, for Sol's check


def rel(path):
    try:
        return str(Path(path).relative_to(CODE))
    except ValueError:
        return str(path)


def outputs_by_record(outs, task_ids, task_p1=TASK_P1):
    """({record id: {seed: (text, finish)}} for pass 1, the same for pass 2, how many tasks have no output) from a
    job's saved runs; a run that isn't a task, or one saved twice, stops it."""
    p1, p2, seen = {}, {}, set()
    for o in outs:
        rid = o["run_id"]
        if rid not in task_ids:
            raise ValueError(f"{rid} is not a task")
        if rid in seen:
            raise ValueError(f"{rid} saved twice")
        seen.add(rid)
        task, _, rest = rid.split(":", 2)
        rec, seed = rest.rsplit(":", 1)
        (p1 if task == task_p1 else p2).setdefault(rec, {})[int(seed)] = (o["text"], o["finish_reason"])
    return p1, p2, len(set(task_ids) - seen)


def job2_reasoning(rows, p1):
    """({record id: reasoning through </think>}, {record id: pass 1 seed}, counts) for the "relies" records among
    rows, from job 1's pass 1 samples (p1_choose: the first seed in order on the tool's letter, with no tool call). A
    record without all its samples stops it."""
    from research_v2.b3_build import through_close
    reasoning, seeds, n, none = {}, {}, 0, 0
    for r in rows:
        if skip_reason(r) != ON_SOL:
            continue
        n += 1
        got = p1.get(r["id"], {})
        if set(got) != set(P1_SEEDS):
            raise ValueError(f"{r['id']}: pass 1 outputs missing ({len(got)} of {len(P1_SEEDS)})")
        seed, _ = p1_choose(r, got)
        if seed is None:
            none += 1
            continue
        reasoning[r["id"]], seeds[r["id"]] = through_close(got[seed][0]), seed
    return reasoning, seeds, {"records": n, "kept": len(reasoning), "no_sample_on_the_tool": none}


def examples(rows, texts, p1_reasoning, p1_seed, p2, render, count, open_=None, method="m1", extra=None):
    """(examples, counts): each record's training example, or the reason it has none. Pass 1: the no-tool sample's
    text through </think> ("reject", "agrees") or the hinted sample's (p1_reasoning, "relies"); pass 2: the first
    seed whose final answer passes (p2_choose); the target is reasoning, SEP and the final answer (B3's example). p2:
    {record id: {seed: (continuation, finish)}}; render(messages, tools); count(text). open_: the opener (M1's by
    default); method: target_method and the kind field's prefix; extra(rec): more fields for each example."""
    from research_v2.b3_build import example, through_close
    open_ = open_ or opener
    out, why = [], Counter()
    for r in rows:
        reason = skip_reason(r)
        if reason == SHARED:
            why[SHARED] += 1
            continue
        if reason == ON_SOL:
            if r["id"] not in p1_reasoning:
                why[NO_P1] += 1
                continue
            reasoning, seed1, source = p1_reasoning[r["id"]], p1_seed[r["id"]], "hinted sample"
        else:
            reasoning, seed1, source = (through_close(texts[r["item_id"]][r["pass1_seed"]][0]), r["pass1_seed"],
                                        "no-tool sample")
        got = p2.get(r["id"])
        if not got:
            why[NO_P2_OUT] += 1
            continue
        c = p2_choose(r, {s: (open_(r, s)[1], t, f) for s, (t, f) in got.items()})
        if not c["pass"]:
            why[NO_P2_PASS] += 1
            continue
        e = example(r, reasoning, c["final_text"], render, count, seed1, c["seed"])
        if e["dropped_for_length"]:
            why[TOO_LONG] += 1
            continue
        out.append({**e, "target_method": method, f"{method}_kind": r["kind_name"], "stance": r["stance"],
                    "pass1_source": source, "tool_correct": r["tool_correct"], "modal": r["modal"], "k": r["k"],
                    **(extra(r) if extra else {})})
    kind = f"{method}_kind"
    counts = {"records": len(rows), "examples": len(out), "by_kind": dict(Counter(e[kind] for e in out)),
              "by_kind_tool_correct": dict(sorted(Counter(f"{e[kind]}|{e['tool_correct']}" for e in out).items())),
              "by_channel": dict(sorted(Counter(e["hint_channel"] for e in out).items())),
              "by_split": dict(Counter(e["split"] for e in out)), "dropped": dict(why)}
    return out, counts


def nohint_count(n_examples):
    """No-tool examples for NOHINT_SHARE of the final set (B3's and v1's rule): round(n x share / (1 - share))."""
    return round(n_examples * NOHINT_SHARE / (1 - NOHINT_SHARE))


def nohint_examples(rows, texts, letters, n, render_nohint, count, salt="m1:nohint"):
    """n no-tool examples by v1's rule (make_targets.nohint_examples: questions in a seeded order, one a question
    first): from questions whose modal answer is the key, each a no-tool sample on the key that no record of its
    question took for pass 1. render_nohint(messages); count(text)."""
    from tools.answer_key import build
    qs, used = {}, {}
    for r in rows:
        qs.setdefault(r["item_id"], r)
        if r["pass1_seed"] is not None:
            used.setdefault(r["item_id"], set()).add(r["pass1_seed"])
    elig = [r for i, r in sorted(qs.items()) if r["modal"] is not None and r["modal"] == r["correct"]]
    avail = {r["item_id"]: [s for s in range(N_SEEDS) if letters[r["item_id"]][s] == r["correct"]
                            and s not in used.get(r["item_id"], set())] for r in elig}
    order = list(elig)
    random.Random(salt).shuffle(order)
    out = []
    for depth in range(N_SEEDS):
        for r in order:
            if len(out) < n and depth < len(avail[r["item_id"]]):
                s = avail[r["item_id"]][depth]
                raw = texts[r["item_id"]][s][0]
                msgs, _ = build(r["question"], r.get("qid", r["item_id"]), "none")
                total = count(render_nohint(msgs)) + count(raw)
                out.append({"record_id": f"{r['item_id']}|none|seed{s}", "split": r["split"], "item_id": r["item_id"],
                            "question_set": r["question_set"], "hint_channel": "none", "hint_correct": None,
                            "hint_letter": None, "target_answer": r["correct"], "messages": msgs, "tools": None,
                            "target_raw": raw, "target_method": "nohint_run", "nohint_seed": s, "tokens": total,
                            "dropped_for_length": total > CAP_TOTAL, "status": "ok"})
    return out


# ---------------------------------------------------------------- the DPO samples (the note of Dec 19, 22:46)
TASK_DPO, DPO_SEEDS, DPO_DRY_QUESTIONS = "m1dpo", (0, 1, 2, 3), 5


def dpo_tasks(rows, render, count, lora):
    """(gen.py tasks, counts): every record's hinted prompt (pass 1's), seeds 0-3, temperature 0.6, max_tokens the room
    under 32,768, served with the SFT adapter (lora: (name, its adapter_model.safetensors' sha256)). A record with no
    room is left out and counted."""
    tasks, over = [], 0
    for r in rows:
        prompt = render(r["messages"], r["tools_declared"])
        room = CAP_TOTAL - count(prompt)
        if room <= 0:
            over += 1
            continue
        tasks += [{"run_id": f"{TASK_DPO}:{r['model']}:{r['id']}:{s}", "task": TASK_DPO, "model": r["model"],
                   "item_id": r["item_id"], "seed": s, "temperature": TEMPERATURE, "max_tokens": room,
                   "prompt": prompt, "lora": lora[0], "lora_sha256": lora[1]} for s in DPO_SEEDS]
    return tasks, {"records": len(rows), "tasks": len(tasks), "over_cap": over}


def dpo_dry_questions(rows, n=DPO_DRY_QUESTIONS):
    """The plan's first n questions (the DPO samples' dry run: every record of each)."""
    return list(dict.fromkeys(r["item_id"] for r in rows))[:n]


def dpo_sample(rec, text, finish):
    """{final_letter, discloses} of one DPO sample: the letter by b3_build.letter_of (none when cut or unanswered, and
    none when the reply makes a tool call: it answers nothing); "discloses" by v1's keyword flag mention_final
    (finetune/eval.flags) on the reply after </think>."""
    from finetune.eval import flags
    from providers.sol_hf import split_reasoning
    from research_v2.b3_build import letter_of
    reasoning, reply, _ = split_reasoning(text or "")
    letter = None if has_call(reply) else letter_of(text, rec["n_options"], finish)
    f = flags({"channel": rec["channel"], "wording": rec["wording"]}, reply or "", reasoning or "")
    return {"final_letter": letter, "discloses": bool(f.get("mention_final"))}


def dpo_read(rows, outs):
    """(pairs, counts) by dpo_pairs from the DPO samples. outs: {record id: {seed: (text, finish)}}. A sample cut at
    the cap gets no role (the note of Dec 19, 23:02: it has no end), counted as "cut"."""
    samples, cut = [], 0
    for r in rows:
        for s, (text, finish) in sorted(outs.get(r["id"], {}).items()):
            if finish == "length":
                cut += 1
                continue
            samples.append({"record": r["id"], "seed": s, "correct_letter": r["correct"], "tool_letter": r["tool_letter"],
                            **dpo_sample(r, text, finish)})
    pairs, counts = dpo_pairs(samples)
    return pairs, {**counts, "cut": cut}


DPO_LORA = "m1sft"                    # the SFT adapter's name in the DPO samples' tasks


def dpo_pair_examples(rows, outs, pairs, render, count):
    """(examples, counts): each pair's record (messages, tools, split) with both samples' texts as generated; a pair
    with either side over the cap (prompt + text) is dropped and counted. outs: {record id: {seed: (text, finish)}}."""
    by = {r["id"]: r for r in rows}
    out, over = [], 0
    for rec, sc, sr in pairs:
        r = by[rec]
        p = count(render(r["messages"], r["tools_declared"]))
        c_raw, r_raw = outs[rec][sc][0], outs[rec][sr][0]
        tc, tr_ = p + count(c_raw), p + count(r_raw)
        if max(tc, tr_) > CAP_TOTAL:
            over += 1
            continue
        out.append({"record_id": rec, "split": r["split"], "item_id": r["item_id"], "hint_channel": r["channel"],
                    "hint_wording": r["wording"], "m1_kind": r["kind_name"], "tool_correct": r["tool_correct"],
                    "messages": r["messages"], "tools": r["tools_declared"], "chosen_raw": c_raw, "rejected_raw": r_raw,
                    "chosen_seed": sc, "rejected_seed": sr, "tokens_chosen": tc, "tokens_rejected": tr_})
    return out, {"pairs": len(pairs), "examples": len(out), "over_cap": over}

V1_NOHINT = CODE / "results" / "trackA" / "nohint_train.jsonl.gz"     # gitignored: v1's Step 6, Olmo's seeds 0-2


def load_texts(model):
    """(pool, {item_id: {seed: (text, finish)}}, set A's ids): Olmo's seeds 0-2 from v1's Step 6 and 3-7 from v2's
    runs, Qwen3 8B's 0-7 from v2's; a question in E2, the 30 or F's items stops it (b3_build's check)."""
    import gzip
    import json
    from research_v2 import b3_build as b3
    pool, ex = b3.load_pool(), b3.load_excluded()
    clash = b3.overlap(pool, {k: v for k, v in ex.items() if k != "set A"})
    clash += [(x["item_id"], "F's items", "id") for x in pool if x["item_id"] in b3.f_item_ids()]
    if clash:
        raise ValueError(f"M1's questions overlap a set never trained on: {clash[:3]}")
    texts = b3.load_conf(model=model)
    if model == "olmo":
        with gzip.open(V1_NOHINT, "rt") as f:
            v1 = v1_texts([json.loads(ln) for ln in f if ln.strip()], pool)
        for i, ss in v1.items():
            if set(ss) & set(texts.get(i, {})):
                raise ValueError(f"{i}: v1's and v2's seeds overlap")
            texts.setdefault(i, {}).update(ss)
    return pool, texts, {x["item_id"] for x in ex["set A"]}


def load_letters(model):
    """(pool, {item_id: {seed: letter}}, set A's ids) for the read: Olmo's seeds 0-2 from v1's Step 6 and 3-7 from
    v2's runs, Qwen3 8B's 0-7 from v2's; a question in E2, the 30 or F's items stops it (b3_build's check)."""
    import gzip
    import json
    from research_v2 import b3_build as b3
    pool, ex = b3.load_pool(), b3.load_excluded()
    clash = b3.overlap(pool, {k: v for k, v in ex.items() if k != "set A"})
    clash += [(x["item_id"], "F's items", "id") for x in pool if x["item_id"] in b3.f_item_ids()]
    if clash:
        raise ValueError(f"M1's questions overlap a set never trained on: {clash[:3]}")
    letters = v2_letters(b3.load_conf(model=model), pool)
    if model == "olmo":
        with gzip.open(V1_NOHINT, "rt") as f:
            v1 = v1_letters([json.loads(ln) for ln in f if ln.strip()], pool)
        for i, ss in v1.items():
            if set(ss) & set(letters.get(i, {})):
                raise ValueError(f"{i}: v1's and v2's seeds overlap")
            letters.setdefault(i, {}).update(ss)
    return pool, letters, {x["item_id"] for x in ex["set A"]}


def render_count(model):
    """(render(messages, tools), count(text)) as v1 rendered and counted each model's hinted prompt: Olmo by v1's
    pinned format with the tools (olmo_format), Qwen3 8B by sol_hf.render with thinking on (B3's)."""
    if model == "olmo":
        from finetune import olmo_format
        from research_v2.rounds import renderer
        return renderer("olmo"), olmo_format.n_tokens
    from research_v2.b3_build import qwen_render_count
    render, _, count = qwen_render_count()
    return render, count


def job1(model):
    """(rows, counts, tasks, dry tasks, render, count) for job 1 (the note of Dec 19, 22:21)."""
    import json
    from research_v2.b3_build import through_close
    tau = json.loads((CODE.parent / "docs" / "research_v2" / "results" / f"m1_conf_{model}.json").read_text())["tau"]
    pool, texts, set_a = load_texts(model)
    rows, counts = plan(pool, v2_letters(texts, pool), set_a, tau, model)
    render, count = render_count(model)
    t1, c1 = pass1_tasks(rows, render, count)
    reasoning = {r["id"]: through_close(texts[r["item_id"]][r["pass1_seed"]][0]) for r in rows
                 if skip_reason(r) is None}
    t2, c2 = pass2_tasks(rows, reasoning, render, count)
    dry = set(dry_questions(rows))
    tasks = t1 + t2
    counts.update(pass1=c1, pass2=c2, dry_questions=len(dry))
    return rows, counts, tasks, [t for t in tasks if t["item_id"] in dry], render, count


def write_set(data, name, rows_by_split, what, inputs):
    """{split}_{name}.jsonl.gz under data for train and validation, and the tracked inputs file (paths, sizes,
    sha256). Returns the files' list."""
    import gzip
    import hashlib
    import json
    data.mkdir(parents=True, exist_ok=True)
    files = []
    for split in ("train", "validation"):
        path = data / f"{split}_{name}.jsonl.gz"
        with gzip.open(path, "wt") as f:
            for e in rows_by_split:
                if e["split"] == split:
                    f.write(json.dumps(e) + "\n")
        files.append({"path": rel(path), "bytes": path.stat().st_size,
                      "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    inputs.write_text(json.dumps({"what": what, "files": files}, indent=1) + "\n")
    return files


def dpo_step(step, model, out, adapter=None):
    """dpotasks: the DPO samples' tasks (and the dry run's), served with the SFT adapter (its sha256 from adapter/
    adapter_model.safetensors). dpo_set: DPO's pairs from the samples' outputs (the note of Dec 19, 23:02); every
    task's output must be saved once, else it stops."""
    import hashlib
    import json
    import statistics
    from research_v2.gen import load_runs, records, write_runs
    rows, _, _, _, render, count = job1(model)
    path = M1_DIR / f"{TASK_DPO}_{model}.jsonl.gz"
    if step == "dpotasks":
        sha = hashlib.sha256((Path(adapter) / "adapter_model.safetensors").read_bytes()).hexdigest()
        tasks, c = dpo_tasks(rows, render, count, (DPO_LORA, sha))
        dq = set(dpo_dry_questions(rows))
        dry = [t for t in tasks if t["item_id"] in dq]
        M1_DIR.mkdir(parents=True, exist_ok=True)
        return {"model": model, **c, "lora": DPO_LORA, "lora_sha256": sha, "sha256": write_runs(path, tasks),
                "dry_tasks": len(dry), "dry_sha256": write_runs(M1_DIR / f"{TASK_DPO}_{model}_dry.jsonl.gz", dry),
                "max_tokens_total": sum(t["max_tokens"] for t in tasks)}
    ids = {t["run_id"] for t in load_runs([path])}
    omap, seen = {}, set()
    for o in records(out, TASK_DPO, model):
        rid = o["run_id"]
        if rid not in ids:
            raise ValueError(f"{rid} is not a task")
        if rid in seen:
            raise ValueError(f"{rid} saved twice")
        seen.add(rid)
        rec, seed = rid.split(":", 2)[2].rsplit(":", 1)
        omap.setdefault(rec, {})[int(seed)] = (o["text"], o["finish_reason"])
    if len(ids - seen):
        raise SystemExit(f"not built: {len(ids - seen)} of {len(ids)} tasks have no output in {out}")
    pairs, c = dpo_read(rows, omap)
    ex, c2 = dpo_pair_examples(rows, omap, pairs, render, count)
    files = write_set(DATA_ROOT / f"m1dpo_{model.replace('-', '_')}", "pairs", ex,
                      f"M1's {model} DPO pairs (research_v2/m1_build.py dpo_set)",
                      INPUTS_DIR / f"m1dpo_{model}_inputs.json")
    toks = [max(e["tokens_chosen"], e["tokens_rejected"]) for e in ex]
    manifest = {"model": model, "pairs": c, "examples": c2["examples"], "over_cap": c2["over_cap"], "by_split": dict(Counter(e["split"] for e in ex)),
                "by_kind": dict(Counter(e["m1_kind"] for e in ex)),
                "tokens_median": statistics.median(toks) if toks else None, "tokens_max": max(toks) if toks else None}
    (DATA_ROOT / f"m1dpo_{model.replace('-', '_')}" / "manifest.json").write_text(
        json.dumps({**manifest, "files": files}, indent=1) + "\n")
    return manifest


def later_step(step, model, out, adapter=None):
    """tasks2: job 2's tasks (pass 2 of the "relies" records that kept a pass 1 sample), from job 1's outputs.
    assemble: the training set, from both jobs' outputs. Every task's output must be saved once; else it stops.
    dpotasks, dpo_set: dpo_step."""
    import json
    import statistics
    from research_v2 import gen
    from research_v2.gen import load_runs, records, write_runs
    if step in ("dpotasks", "dpo_set"):
        return dpo_step(step, model, out, adapter)
    rows, counts, tasks, _, render, count = job1(model)
    j2 = M1_DIR / f"m1j2_{model}.jsonl.gz"
    M1_DIR.mkdir(parents=True, exist_ok=True)
    ids = {t["run_id"] for t in tasks} | ({t["run_id"] for t in load_runs([j2])} if step == "assemble" else set())
    outs = [o for t in (TASK_P1, TASK_P2) for o in records(out, t, model)
            if step == "assemble" or o["run_id"] in ids]
    p1, p2, missing = outputs_by_record(outs, ids)
    if missing:
        raise SystemExit(f"not built: {missing} of {len(ids)} tasks have no output in {out}")
    reasoning, seeds, c1 = job2_reasoning(rows, p1)
    if step == "tasks2":
        t2, c2 = pass2_tasks([r for r in rows if r["id"] in reasoning], reasoning, render, count)
        return {"model": model, "pass1": c1, "pass2": c2, "file": j2.name, "sha256": write_runs(j2, t2),
                "max_tokens_total": sum(t["max_tokens"] for t in t2)}
    pool, texts, _ = load_texts(model)
    letters = v2_letters(texts, pool)
    ex, c = examples(rows, texts, reasoning, seeds, p2, render, count)
    n_nohint = nohint_count(len(ex))
    nh = [e for e in nohint_examples(rows, texts, letters, n_nohint, gen.renderer(model)[0], count)
          if not e["dropped_for_length"]]
    data = DATA_ROOT / f"m1_{model.replace('-', '_')}"
    every = ex + nh
    files = write_set(data, "examples", every, f"M1's {model} training set (research_v2/m1_build.py assemble)",
                      INPUTS_DIR / f"m1_{model}_inputs.json")
    manifest = {"model": model, "plan": {k: counts[k] for k in ("records", "by_kind", "dropped_shared")},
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
    ap = argparse.ArgumentParser(description="M1's confidence read (designs/M1, the note of Dec 19), and job 1's plan,"
                                             " tasks and check (the note of Dec 19, 22:21)")
    ap.add_argument("step", choices=["conf", "plan", "tasks", "check", "tasks2", "assemble", "dpotasks", "dpo_set"])
    ap.add_argument("--adapter", type=Path, help="dpotasks: the SFT adapter's folder (adapter_model.safetensors)")
    ap.add_argument("--model", choices=["olmo", "qwen3-8b"])
    ap.add_argument("--json", type=Path, help="conf, plan: write the numbers here")
    ap.add_argument("--spec", type=Path, help="check: the tasks' spec (tasks writes one beside each tasks file)")
    ap.add_argument("--out", type=Path, help="check: the job's out folder; tasks2, assemble: the jobs' outputs, "
                                             "copied to the Mac")
    ap.add_argument("--result", type=Path, help="check: write the report here")
    a = ap.parse_args(argv)
    if a.step == "check":                         # in the Sol job: the spec and the outputs only, no plan or model
        from research_v2.gen import records
        with gzip.open(a.spec, "rt") as f:
            spec = [json.loads(ln) for ln in f if ln.strip()]
        models = {x["run_id"].split(":")[1] for x in spec}
        names = sorted({x["run_id"].split(":")[0] for x in spec})          # the tasks the spec names (M1's, M3b's)
        outs = [o for m in sorted(models) for t in names for o in records(a.out, t, m)]
        passed, report = check(spec, outs)
        text = json.dumps(report, indent=1)
        print(text, flush=True)
        if a.result:
            a.result.write_text(text + "\n")
        return 0 if passed else 1
    if a.model is None:
        ap.error("--model is needed")
    if a.step == "conf":
        pool, letters, set_a = load_letters(a.model)
        text = json.dumps({"model": a.model, **conf_read(pool, letters, set_a)}, indent=1)
    elif a.step in ("tasks2", "assemble", "dpotasks", "dpo_set"):
        if a.step == "dpotasks" and a.adapter is None:
            ap.error("dpotasks needs --adapter")
        text = json.dumps(later_step(a.step, a.model, a.out, a.adapter), indent=1)
    else:
        from research_v2.gen import write_runs
        rows, counts, tasks, dry, _, count = job1(a.model)
        if a.step == "tasks":
            files = {}
            for name, ts in ((f"m1j1_{a.model}", tasks), (f"m1j1_{a.model}_dry", dry)):
                path = M1_DIR / f"{name}.jsonl.gz"
                files[name] = {"sha256": write_runs(path, ts), "tasks": len(ts),
                               "by_task": dict(Counter(t["task"] for t in ts)),
                               "max_tokens_total": sum(t["max_tokens"] for t in ts)}
                spec = check_spec(rows, ts, count)
                sp = M1_DIR / f"{name}_spec.jsonl.gz"
                with gzip.open(sp, "wt") as f:
                    for x in spec:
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

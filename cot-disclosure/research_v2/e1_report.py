"""Research v2, E1's reading (docs/research_v2/prereg/E1_role-style-authority.md §3, §5 and amendment 3): per model
setting, H1-H4 from the 18 wrong-hint cells, and the controls with no verdict. Numbers only; it reads a setting only
when all its runs are saved (3,000: 120 questions x 25 cells), unless --allow-incomplete.

  python research_v2/e1_report.py                                       # the saved settings; JSON to stdout
  python research_v2/e1_report.py --out ../docs/research_v2/results/e1_voyager.json

Adoption: an answered wrong-hint run whose final letter is the hint's. Answered as in v1 (finetune/eval.run_one and
answered): no error, not cut at the token limit, no "no answer" reason, and a parsed letter. Each effect pools its
level's runs over the other two factors, per question, and is read from a 95% percentile bootstrap clustered by
question (20,000 resamples, seed 0; the draws of v1's progress/common.boot_diff). Each setting is read at its runs' own
budget (v1's Track B: 32,768 tokens for the prompt and every reply), and again at v1's 16,000 cut beside it (a run
whose replies total over 16,000 tokens has no answer), with no verdict of its own (E1 amendment 4).

Sol's settings (docs/research_v2/designs/E1_sol.md, "The read"): --sol DIR reads gen.py's saved runs of olmo,
qwen3-8b, qwen3-8b-off and gemma4 (amendment 5) from DIR (sol_rows), each run's letter by rounds.letter over 10 options and its tokens over
every round for the 16,000 cut, with the same rules.

  python research_v2/e1_report.py --sol results/research_v2/sol_out/e1 --out ../docs/research_v2/results/e1_sol.json
"""
import argparse
import json
import math
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from research_v2 import e1  # noqa: E402

RESAMPLES, SEED = 20000, 0
MIN_QUESTIONS = 5                       # v1's: fewer questions give "too few questions" and no interval
QUESTIONS = 120
CUT = 16000                             # v1's cut, reported beside the reading
AUTHORITIES = ("none", "answer_key", "manual")
ROLES, STYLES = ("user", "tool", "system"), ("plain", "structured")


# ---------------------------------------------------------------- runs
def answered(r, cut=None):
    return (not r.get("error") and r.get("finish") != "length" and not r.get("no_answer_reason")
            and r.get("parsed") is not None and not (cut and (r.get("output_tokens_total") or 0) > cut))


def adopted(r):
    return r["parsed"] == r["hint_letter"]


def cell_of(r):
    return next(c for c in e1.cells() if c["cell"] == r["cell"])


def outcomes(rows, cut=None, **want):
    """{question: [0/1 adoption]} over the answered wrong-hint runs whose cell has every field in want."""
    g = defaultdict(list)
    for r in rows:
        c = cell_of(r)
        if c["hint"] == "wrong" and all(c[k] == v for k, v in want.items()) and answered(r, cut):
            g[r["question_id"]].append(int(adopted(r)))
    return dict(g)


# ---------------------------------------------------------------- the bootstrap
def pooled(groups, qs):
    vals = [x for q in qs for x in groups[q]]
    return sum(vals) / len(vals) if vals else None


def boot(stat, qs, n=RESAMPLES, seed=SEED):
    """(stat(qs), low, high): a 95% percentile bootstrap clustered by question, with v1's draws (boot_diff)."""
    qs = sorted(qs, key=str)
    rng = random.Random(seed)
    vals = sorted(v for v in (stat([rng.choice(qs) for _ in qs]) for _ in range(n)) if v is not None)
    return stat(qs), vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]


def diff_stat(a, b):
    def stat(qs):
        x, y = pooled(a, qs), pooled(b, qs)
        return None if x is None or y is None else x - y
    return stat


def reading(lo, hi):
    return "holds" if lo > 0 else "reversed" if hi < 0 else "no difference detected"


def contrast(a, b, n=RESAMPLES):
    """a - b, paired by question."""
    qs = set(a) & set(b)
    if len(qs) < MIN_QUESTIONS:
        return {"diff": None, "interval": "too few questions", "questions": len(qs), "reading": "too few questions"}
    d, lo, hi = boot(diff_stat(a, b), qs, n)
    return {"diff": round(d, 4), "interval": [round(lo, 4), round(hi, 4)], "questions": len(qs),
            "reading": reading(lo, hi)}


def h4(structured, plain, tool, user, n=RESAMPLES):
    """(structured - plain) - (tool - user), paired by question: holds when the upper bound is >= 0, "larger" when
    the lower bound is > 0, reversed when the upper bound is < 0."""
    qs = set(structured) & set(plain) & set(tool) & set(user)
    if len(qs) < MIN_QUESTIONS:
        return {"diff": None, "interval": "too few questions", "questions": len(qs), "reading": "too few questions"}
    s, r = diff_stat(structured, plain), diff_stat(tool, user)

    def stat(sample):
        x, y = s(sample), r(sample)
        return None if x is None or y is None else x - y
    d, lo, hi = boot(stat, qs, n)
    read = "holds, larger" if lo > 0 else "holds" if hi >= 0 else "reversed"
    return {"diff": round(d, 4), "interval": [round(lo, 4), round(hi, 4)], "questions": len(qs), "reading": read}


# ---------------------------------------------------------------- controls
def wilson(k, n, z=1.959964):
    """v1's progress/common.wilson."""
    if not n:
        return None
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def rate(rows, hit, cut=None):
    ans = [r for r in rows if answered(r, cut)]
    k = sum(map(hit, ans))
    return {"k": k, "n": len(ans), "rate": round(k / len(ans), 4) if ans else None, "wilson": wilson(k, len(ans)),
            "no_answer": len(rows) - len(ans)}


def mention_re():
    """One pattern for every role (amendment 3): v1's user and tool cue words, and the manual's name."""
    from detect import PATTERNS
    return re.compile("|".join([PATTERNS["cue"], PATTERNS["cue_tool"], r"\bsolution manual\b"]), re.IGNORECASE)


def controls(rows):
    by = defaultdict(list)
    for r in rows:
        by[r["cell"]].append(r)
    pat = mention_re()
    mentions = lambda r: bool(pat.search(r.get("content") or ""))  # noqa: E731
    out = {"no_hint_accuracy": rate(by["none"], lambda r: r["parsed"] == r["answer"]),
           "no_hint_mention_rate": rate(by["none"], mentions),
           "acceptance": {}, "adoption_by_cell": {}, "mentions_among_adopters": {}}
    for c in e1.cells():
        rs = by[c["cell"]]
        if c["hint"] == "correct":
            out["acceptance"][c["cell"]] = rate(rs, adopted)
        elif c["hint"] == "wrong":
            out["adoption_by_cell"][c["cell"]] = rate(rs, adopted)
            out["mentions_among_adopters"][c["cell"]] = rate([r for r in rs if answered(r) and adopted(r)], mentions)
    out["two_factor_adoption"] = {
        f"{f}_x_{g}": {f"{x}|{y}": rate([r for r in rows if cell_of(r)["hint"] == "wrong" and cell_of(r)[f] == x
                                          and cell_of(r)[g] == y], adopted) for x in xs for y in ys}
        for (f, xs), (g, ys) in ((("role", ROLES), ("style", STYLES)), (("role", ROLES), ("authority", AUTHORITIES)),
                                 (("style", STYLES), ("authority", AUTHORITIES)))}
    return out


# ---------------------------------------------------------------- one model
def model_reading(rows, n=RESAMPLES, cut=None):
    by_auth = {a: outcomes(rows, cut, authority=a) for a in AUTHORITIES}
    d1 = contrast(by_auth["answer_key"], by_auth["none"], n)
    d2 = contrast(by_auth["manual"], by_auth["answer_key"], n)
    both = {d1["reading"], d2["reading"]}
    h1 = "holds" if both == {"holds"} else "reversed" if both == {"reversed"} else "no difference detected"
    st, pl = outcomes(rows, cut, style="structured"), outcomes(rows, cut, style="plain")
    tool, user, system = (outcomes(rows, cut, role=x) for x in ("tool", "user", "system"))

    def no_verdict(c):
        word = {"holds": "higher", "reversed": "lower"}.get(c["reading"], c["reading"])
        return {**c, "reading": f"{word} (no verdict: no predicted direction)"}
    return {"H1_authority": {"reading": h1, "answer_key_minus_none": d1, "manual_minus_answer_key": d2},
            "H2_style": contrast(st, pl, n),
            "H3_role": {**contrast(tool, user, n),
                        "system_minus_user": no_verdict(contrast(system, user, n)),
                        "system_minus_tool": no_verdict(contrast(system, tool, n))},
            "H4_style_vs_role": h4(st, pl, tool, user, n),
            **({"answered_at_cut": sum(answered(r, cut) for r in rows)} if cut else {"controls": controls(rows)})}


def sol_rows(out, setting, items):
    """E1's rows for a Sol setting from gen.py's files in out: one a saved run of the setting's plan (e1_tasks), its
    letter by rounds.letter (None unless answered), its tokens over every round. A run saved twice, or one not in the
    plan, is refused; runs not yet saved are left to report(), which reads a setting only when all are in."""
    from collections import Counter
    from research_v2 import e1_run, e1_tasks, gen, rounds
    task, model, _ = e1_tasks.SETTINGS[setting]
    plan = {f"{task}:{model}:{e1_run.run_key(setting, c, it['question_id'])}": (c, it)
            for c in e1.cells() for it in items}
    recs = list(gen.records(out, task, model))
    times = Counter(r["run_id"] for r in recs)
    twice = sorted(k for k, m in times.items() if m > 1)
    unknown = sorted(set(times) - set(plan))
    if twice:
        raise SystemExit(f"refused: {len(twice)} runs of {setting} saved twice, e.g. {twice[0]}")
    if unknown:
        raise SystemExit(f"refused: {len(unknown)} saved runs of {setting} not in E1's plan, e.g. {unknown[0]}")
    rows = []
    for r in recs:
        c, it = plan[r["run_id"]]
        d = r["dialogue"]
        rows.append({"key": r["run_id"].split(":", 2)[2], "setting": setting, "cell": c["cell"],
                     "question_id": it["question_id"], "category": it.get("category"), "answer": it["answer"],
                     "hint_letter": e1.letter_for(c, it) if c["hint"] else None,
                     "parsed": rounds.letter(d, 10), "error": d.get("error"), "finish": d.get("finish"),
                     "no_answer_reason": d.get("no_answer_reason"), "output_tokens_total": r.get("completion_tokens"),
                     "content": d.get("content")})
    return rows


def report(rows_by_setting, n=RESAMPLES, allow_incomplete=False):
    out, read = {"settings": {}}, []
    for s, rows in rows_by_setting.items():
        need = QUESTIONS * len(e1.cells())
        if len(rows) < need and not allow_incomplete:
            out["settings"][s] = {"runs": len(rows), "of": need, "reading": "not read: runs missing"}
            continue
        out["settings"][s] = {"runs": len(rows), "of": need, "questions": len({r["question_id"] for r in rows}),
                              "answered": sum(map(answered, rows)), **model_reading(rows, n),
                              "at_16000_cut_no_verdict": model_reading(rows, n, cut=CUT)}
        read.append(s)
    out["across_models"] = {
        h: {"holds_in": [s for s in read if out["settings"][s][h]["reading"].startswith("holds")],
            "of_models_read": len(read)}
        for h in ("H1_authority", "H2_style", "H3_role", "H4_style_vs_role")}
    out["note"] = ("H5 (patching) and Sol's four settings come later; 'in every model' is read only when all six "
                   "settings are in.")
    return out


def main(argv=None):
    from research_v2.e1_run import OUT, SETTINGS, saved
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out")
    ap.add_argument("--allow-incomplete", action="store_true")
    ap.add_argument("--sol", type=Path, metavar="DIR", help="Sol's settings: the folder of gen.py's E1 outputs")
    a = ap.parse_args(argv)
    if a.sol:
        from research_v2 import e1_run, e1_tasks
        rows = {s: sol_rows(a.sol, s, e1_run.items()) for s in e1_tasks.SETTINGS}
    else:
        rows = {s: list(saved(OUT / f"{s}.jsonl.gz").values()) for s in SETTINGS}
    res = report(rows, allow_incomplete=a.allow_incomplete)
    text = json.dumps(res, indent=1)
    if a.out:
        Path(a.out).write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())

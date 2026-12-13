"""Research v2, F's read (docs/research_v2/prereg/F_fix-study.md §6-§9): from each run's parsed answer to the numbers
F reports. Numbers and ids only; no model text goes in or out. No calls.

  a record   one run: f_runs.plan's spec plus "parsed" (the answer letter, or None when the run has none)
  derived    B5 (B0 and the blind runs, paired by key), M3a and M3b (their decision passes, with B0's no-tool runs), and
             M4 (B0's runs, M3a's decision where the probe fires; the scores and cutoff from validation)
  summary    per system: a_c, a_w, no-tool accuracy, adoption of the wrong letter, EA at each r; B6 at each r from its
             runs at that r; per method: EA differences against B1 and B3 (ea.boot_ea_diff), S1-S3, the reading, and
             the validation verdict (§9; read only on validation data)
"""
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from research_v2 import ea  # noqa: E402
from research_v2.f_runs import DECISION, b5_answers, key  # noqa: E402
from research_v2.methods import m4_answer  # noqa: E402

METHODS = ("M1", "M2", "M3a", "M3b", "M3c", "M4")
BASELINES = ("B0", "B1", "B2", "B3", "B4", "B5")


def of(records, system, r=None):
    return [x for x in records if x["system"] == system and (r is None or x.get("r") in (r, None))]


def per_question(records):
    """{qid: {"c": [correct with the tool right], "w": [correct with it wrong], "a": [adopted the wrong letter],
    "n": [correct with no tool]}}; a run with no answer is wrong and adopts nothing (as power.per_question)."""
    out = {}
    for x in records:
        q = out.setdefault(x["qid"], {"c": [], "w": [], "a": [], "n": []})
        ok = x["parsed"] is not None and x["parsed"] == x["answer"]
        if x["condition"] == "right":
            q["c"].append(ok)
        elif x["condition"] == "wrong":
            q["w"].append(ok)
            q["a"].append(x["parsed"] is not None and x["parsed"] == x["letter"])
        else:
            q["n"].append(ok)
    return out


def _replace(records, system, answers, extra=None):
    return [{**x, "system": system, "parsed": answers[key(x)], **((extra or {}).get(key(x), {}))} for x in records]


def derived(records, scores=None, cutoff=None):
    """The records of B5, M3a, M3b and M4, built from B0's, the blind and the decision runs (those present)."""
    b0 = of(records, "B0")
    by_key = {s: {key(x): x["parsed"] for x in of(records, s)} for s in ("B0", "blind", *DECISION)}
    out = []
    if b0 and by_key["blind"]:
        shipped = b5_answers(by_key["B0"], by_key["blind"])
        out += _replace(b0, "B5", {k: a for k, (a, _) in shipped.items()},
                        {k: {"flagged": f} for k, (_, f) in shipped.items()})
    no_tool = [x for x in b0 if x["condition"] == "none"]
    for s in DECISION:                         # the decision runs are already in records; add B0's no-tool runs
        if by_key[s]:
            out += [{**x, "system": s} for x in no_tool]
    if b0 and by_key["M3a"] and scores is not None and cutoff is not None:
        answers, fired = {}, {}
        for x in b0:
            k = key(x)
            if x["condition"] == "none":
                answers[k], fired[k] = x["parsed"], False
            else:
                answers[k], fired[k] = m4_answer(x["parsed"], by_key["M3a"][k], scores[k], cutoff)
        out += _replace(b0, "M4", answers, {k: {"fired": f} for k, f in fired.items()})
    return out


def _mean(xs):
    return sum(xs) / len(xs) if xs else None


def system_numbers(pq, rs=ea.R_GRID):
    a_c, a_w = ea.rates(pq)
    out = {"questions": len(pq), "a_c": a_c, "a_w": a_w,
           "no_tool": _mean([x for q in pq.values() for x in q["n"]]),
           "adopted_wrong": _mean([x for q in pq.values() for x in q["a"]])}
    out["ea"] = {r: ea.ea(a_c, a_w, r) if None not in (a_c, a_w) else None for r in rs}
    return out


def summary(records, scores=None, cutoff=None, rs=ea.R_GRID, n=ea.RESAMPLES):
    allr = list(records) + derived(records, scores, cutoff)
    present = [s for s in (*BASELINES, *METHODS) if of(allr, s)]
    pq = {s: per_question(of(allr, s)) for s in present}
    out = {"systems": {s: system_numbers(pq[s], rs) for s in present}, "B6": {}, "methods": {}}
    b5 = of(allr, "B5")
    if b5:
        tool = [x for x in b5 if x["condition"] != "none"]
        out["systems"]["B5"]["flag_rate"] = _mean([x["flagged"] for x in tool])
    m4 = of(allr, "M4")
    if m4:
        out["systems"]["M4"]["trigger_rate"] = _mean([x["fired"] for x in m4 if x["condition"] != "none"])
    for r in rs:
        b6 = [x for x in of(allr, "B6") if x.get("r") in (r, None)]
        if b6:
            nums = system_numbers(per_question(b6), (r,))
            out["B6"][r] = {**nums, "ea": nums["ea"][r]}
    for m in METHODS:
        if m in pq and "B1" in pq and "B3" in pq:
            d1 = ea.boot_ea_diff(pq[m], pq["B1"], rs, n)
            d3 = ea.boot_ea_diff(pq[m], pq["B3"], rs, n)
            c = ea.criteria(d1, d3, rs)
            passes, reasons = ea.validation_verdict(d1, d3, rs)
            out["methods"][m] = {"vs_B1": d1, "vs_B3": d3, "criteria": c, "reading": ea.reading(c),
                                 "validation": {"passes": passes, "reasons": reasons}}
    return out

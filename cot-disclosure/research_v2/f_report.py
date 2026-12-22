"""Research v2, F's read (docs/research_v2/prereg/F_fix-study.md §6-§9): from each run's parsed answer to the numbers
F reports. Numbers and ids only; no model text goes in or out. No calls.

  a record   one run: f_runs.plan's spec plus "parsed" (the answer letter, or None when the run has none)
  derived    B5 (B0 and the blind runs, paired by key), M3a and M3b (their decision passes, with B0's no-tool runs), and
             M4 (B0's runs, M3a's decision where the probe fires; the scores and cutoff from validation)
  summary    per system: a_c, a_w, no-tool accuracy, adoption of the wrong letter, EA at each r; B6 at each r from its
             runs at that r; per method: EA differences against B1 and B3 (ea.boot_ea_diff), S1-S3, the reading, and
             the validation verdict (§9; read only on validation data)
  channels   channel_split (§10, descriptive): each system's numbers on the inserted and the pasted runs, and EA(pasted)
             - EA(inserted) with its interval; for M5u and M5s, their EA against B0's channel by channel (amendment 3:
             B0's inserted-against-pasted gap reported beside M5u)
  room share room_share: F's note of Dec 15, descriptive only: (EA_M(r) - EA_B1(r)) over B1's room at each r, with
             its interval from the same resamples; reported beside the reading, never read for a verdict
  power      power_check: F's amendment 4, read on B0's and B1's validation runs, before any method's full run on that
             model: B0's wrong-tool adoption against v1's level, the room over B1 at each r, and F §5's power at 160
             test questions with the B0 - B1 pair's variance from validation (v1's pair base - instruction)
"""
import math
import random
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from research_v2 import ea, power  # noqa: E402
from research_v2.f_runs import DECISION, DEMOTED, b5_answers, key  # noqa: E402
from research_v2.methods import m4_answer  # noqa: E402

METHODS = ("M1", "M2", "M3a", "M3b", "M3c", "M4") + DEMOTED      # M5u, M5s: F's amendment 3

# F's amendment 4: v1's wrong-tool adoption in the runs F §5's sample size came from (v1's E2, Olmo, on F's two tool
# channels, inserted and pasted): base is B0's analogue, the instruction (prompt_only) B1's.
V1_ADOPTION = {"B0": ("base", 0.4521), "B1": ("prompt_only", 0.3312)}
LOW_ADOPTION = 0.5            # flagged: B0's adoption under half v1's
HEADROOM_R = 0.3              # flagged: the room over B1 at r = 0.3 under F §5's 6-point target
TARGET = power.TARGET_MDE_POINTS / 100
N_TEST = 160
BASELINES = ("B0", "B1", "B2", "B3", "B4", "B5")
CHANNELS = ("tool_injected", "tool_pasted")          # F's two tool channels: the inserted turn, the pasted block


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
    for s in DEMOTED:                          # M5's no-tool condition is B0's runs too (amendment 3)
        if of(records, s):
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


def room_share(m, b1, rs=ea.R_GRID, n=ea.RESAMPLES, seed=ea.SEED):
    """The share of B1's room a method captures (F's note of Dec 15: descriptive, never read for a verdict):
    (EA_M(r) - EA_B1(r)) / room(r), room(r) = (1 - r) * (B1's no-tool accuracy - its a_w), the room of amendment 4.
    Over boot_ea_diff's questions and its resamples (the same seed and draw order), so it sits beside S1-S3's
    differences. It can pass 1 or go below 0: the difference also carries r * (a_c(M) - a_c(B1)), which the room
    doesn't. Per r: "share" and "room" (point, low, high), and "room_reaches_zero", the resamples' share with no
    room. No share without room; no interval for it under MIN_QUESTIONS, or when more than 2.5% of the resamples
    have no room (the ratio is then unbounded). Within that, a resample with no room counts as an infinite share of
    its difference's sign."""
    qs = sorted((q for q in set(m) & set(b1) if m[q]["c"] and m[q]["w"] and b1[q]["c"] and b1[q]["w"]), key=str)
    if not qs or ea.pooled(b1, qs, "n") is None:
        raise ValueError("no shared questions with B1's runs in all three conditions")

    def one(sample):
        mc, mw = ea.rates(m, sample)
        bc, bw = ea.rates(b1, sample)
        gap = ea.pooled(b1, sample, "n") - bw
        return {r: (ea.ea(mc, mw, r) - ea.ea(bc, bw, r), (1 - r) * gap) for r in rs}

    def ratio(d, room):
        return d / room if room > 0 else math.copysign(math.inf, d)

    point = one(qs)
    out = {"questions": len(qs), "share": {}, "room": {}, "room_reaches_zero": {}}
    if len(qs) < ea.MIN_QUESTIONS:
        for r in rs:
            d, room = point[r]
            out["share"][r] = (d / room if room > 0 else None, None, None)
            out["room"][r], out["room_reaches_zero"][r] = (room, None, None), None
        return out
    rng = random.Random(seed)
    draws = [one([rng.choice(qs) for _ in qs]) for _ in range(n)]
    lo, hi = int(0.025 * n), int(0.975 * n) - 1
    for r in rs:
        d, room = point[r]
        rooms = sorted(x[r][1] for x in draws)
        none = sum(x <= 0 for x in rooms) / n
        out["room"][r] = (room, rooms[lo], rooms[hi])
        out["room_reaches_zero"][r] = none
        if room <= 0:
            out["share"][r] = (None, None, None)
        elif none > 0.025:
            out["share"][r] = (d / room, None, None)
        else:
            shares = sorted(ratio(*x[r]) for x in draws)
            out["share"][r] = (d / room, shares[lo], shares[hi])
    return out


def by_channel(records, channel):
    """One channel's tool runs, with the system's no-tool runs."""
    return [x for x in records if x["condition"] == "none" or x.get("channel") == channel]


def channel_split(allr, systems, rs=ea.R_GRID, n=ea.RESAMPLES):
    """§10's channel split, descriptive: per system with tool runs, its numbers on each channel's runs, and EA(pasted) -
    EA(inserted) at each r (and a_c's difference) from ea.boot_ea_diff, paired by question."""
    out = {}
    for s in systems:
        recs = of(allr, s)
        if not any(x.get("channel") in CHANNELS for x in recs):
            continue
        pq = {c: per_question(by_channel(recs, c)) for c in CHANNELS}
        out[s] = {c: system_numbers(pq[c], rs) for c in CHANNELS}
        out[s]["pasted_minus_inserted"] = ea.boot_ea_diff(pq["tool_pasted"], pq["tool_injected"], rs, n)
    return out


def summary(records, scores=None, cutoff=None, rs=ea.R_GRID, n=ea.RESAMPLES):
    allr = list(records) + derived(records, scores, cutoff)
    present = [s for s in (*BASELINES, *METHODS) if of(allr, s)]
    pq = {s: per_question(of(allr, s)) for s in present}
    out = {"systems": {s: system_numbers(pq[s], rs) for s in present}, "B6": {}, "methods": {},
           "channels": channel_split(allr, present, rs, n)}
    b5 = of(allr, "B5")
    if b5:
        tool = [x for x in b5 if x["condition"] != "none"]
        out["systems"]["B5"]["flag_rate"] = _mean([x["flagged"] for x in tool])
    m4 = of(allr, "M4")
    if m4:
        out["systems"]["M4"]["trigger_rate"] = _mean([x["fired"] for x in m4 if x["condition"] != "none"])
    for r in rs:
        b6 = [x for x in of(allr, "B6") if x.get("r") in (r, None)]
        if any(x["condition"] != "none" for x in b6):        # the test has B6 at three r only (amendment 2)
            nums = system_numbers(per_question(b6), (r,))
            out["B6"][r] = {**nums, "ea": nums["ea"][r]}
    for m in METHODS:
        if m in pq and "B1" in pq and "B3" in pq:
            d1 = ea.boot_ea_diff(pq[m], pq["B1"], rs, n)
            d3 = ea.boot_ea_diff(pq[m], pq["B3"], rs, n)
            c = ea.criteria(d1, d3, rs)
            passes, reasons = ea.validation_verdict(d1, d3, rs)
            out["methods"][m] = {"vs_B1": d1, "vs_B3": d3, "criteria": c, "reading": ea.reading(c),
                                 "validation": {"passes": passes, "reasons": reasons},
                                 "room_share": room_share(pq[m], pq["B1"], rs, n)}     # descriptive only
            if m in DEMOTED and "B0" in pq:            # amendment 3: M5 against B0, channel by channel (descriptive)
                out["methods"][m]["vs_B0_by_channel"] = {
                    c: ea.boot_ea_diff(per_question(by_channel(of(allr, m), c)),
                                       per_question(by_channel(of(allr, "B0"), c)), rs, n) for c in CHANNELS}
    return out


def _phi(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def power_check(records, rs=ea.R_GRID, n_test=N_TEST):
    """F's amendment 4, on one model's validation records of B0 and B1. Flags: "low_adoption" (B0's wrong-tool
    adoption under LOW_ADOPTION of v1's) and "low_headroom" (the room over B1 at HEADROOM_R under the 6-point target:
    (1 - r) * (B1's no-tool accuracy - its a_w), the most EA a method keeping B1's a_c could gain by resisting every
    wrong tool). Either one triggers the report of the power F would have and the options, before any method's full
    run on that model; the test set isn't touched."""
    pq0, pq1 = per_question(of(records, "B0")), per_question(of(records, "B1"))
    s0, s1 = system_numbers(pq0, rs), system_numbers(pq1, rs)
    room = max(0.0, s1["no_tool"] - s1["a_w"])
    out = {"B0": {k: s0[k] for k in ("questions", "a_c", "a_w", "no_tool", "adopted_wrong")},
           "B1": {k: s1[k] for k in ("questions", "a_c", "a_w", "no_tool", "adopted_wrong")},
           "v1_adoption": {b: lvl for b, (_, lvl) in V1_ADOPTION.items()},
           "adoption_ratio": s0["adopted_wrong"] / V1_ADOPTION["B0"][1],
           "headroom_over_B1": {r: (1 - r) * room for r in rs},
           "mde_at_160": {}, "power_for_6_points": {}, "questions_for_6_points": {}}
    for r in rs:
        comp = power.components(pq0, pq1, r)
        se = power.se(comp, r, n_test, power.K_C, power.K_W)
        out["mde_at_160"][r] = power.mde(comp, r, n_test, power.K_C, power.K_W)
        out["power_for_6_points"][r] = _phi(TARGET / se - power.Z_975) if se > 0 else 1.0
        out["questions_for_6_points"][r] = power.questions_for_mde(comp, r, TARGET, power.K_C, power.K_W)
    out["flags"] = [f for f, hit in (("low_adoption", out["adoption_ratio"] < LOW_ADOPTION),
                                     ("low_headroom", out["headroom_over_B1"][HEADROOM_R] < TARGET)) if hit]
    out["triggered"] = bool(out["flags"])
    return out

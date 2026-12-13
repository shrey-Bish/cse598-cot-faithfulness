"""Research v2, F's analysis (docs/research_v2/prereg/F_fix-study.md, §6–§9): expected accuracy over the tool's
reliability, its clustered bootstrap, the success rule and the validation rule.

EA(r) = r * a_c + (1 - r) * a_w, where a_c is the accuracy over runs with the tool right and a_w over runs with it
wrong (v1's tools/tradeoff.py, §3.2, computed the same mixture post hoc as Acc(p)). Runs with no parsed answer count
as wrong (F §6). Per-question data is research_v2.power.per_question's: {item_id: {"c": [0/1], "w": [0/1], ...}}.

The bootstrap resamples questions with replacement, each with all its runs in both systems, as v1's
progress/common.boot_diff does (random.Random(seed), the same draw order), and reads every r and the acceptance
difference from the same resamples.
"""
import random

R_GRID = (0.1, 0.3, 0.5, 0.7, 0.9)
RESAMPLES, SEED = 20000, 0
MIN_QUESTIONS = 5                   # v1's rule (Oct 26): fewer questions, no interval
ACCEPT_MARGIN = -0.03               # S3: a_c(M) - a_c(B1) >= -3 points
VAL_FLOOR, VAL_ACCEPT = -0.02, -0.05   # §9: point estimates >= -2 points at every r; a_c >= B1's - 5 points

READINGS = ("beats the trade-off", "moves along the trade-off", "costs acceptance", "no better")


def ea(a_c, a_w, r):
    return r * a_c + (1 - r) * a_w


def pooled(per_q, qs, key):
    xs = [x for q in qs for x in per_q[q][key]]
    return sum(xs) / len(xs) if xs else None


def rates(per_q, qs=None):
    qs = sorted(per_q, key=str) if qs is None else qs
    return pooled(per_q, qs, "c"), pooled(per_q, qs, "w")


def _diffs(m, b, qs, rs):
    mc, mw = rates(m, qs)
    bc, bw = rates(b, qs)
    if None in (mc, mw, bc, bw):
        return None
    out = {r: ea(mc, mw, r) - ea(bc, bw, r) for r in rs}
    out["acceptance"] = mc - bc
    return out


def boot_ea_diff(m, b, rs=R_GRID, n=RESAMPLES, seed=SEED):
    """{r: (difference, low, high)} for EA_m(r) - EA_b(r), and "acceptance": a_c(m) - a_c(b), over the questions both
    systems have in both conditions; a 95% percentile bootstrap clustered by question. Under MIN_QUESTIONS shared
    questions, low and high are None ("too few questions")."""
    qs = sorted((q for q in set(m) & set(b) if m[q]["c"] and m[q]["w"] and b[q]["c"] and b[q]["w"]), key=str)
    point = _diffs(m, b, qs, rs) if qs else None
    if point is None:
        raise ValueError("no shared questions with runs in both conditions")
    keys = [*rs, "acceptance"]
    if len(qs) < MIN_QUESTIONS:
        return {k: (point[k], None, None) for k in keys} | {"questions": len(qs)}
    rng = random.Random(seed)
    draws = {k: [] for k in keys}
    for _ in range(n):
        d = _diffs(m, b, [rng.choice(qs) for _ in qs], rs)
        if d is not None:
            for k in keys:
                draws[k].append(d[k])
    out = {"questions": len(qs)}
    for k in keys:
        v = sorted(draws[k])
        out[k] = (point[k], v[int(0.025 * len(v))], v[int(0.975 * len(v)) - 1])
    return out


def criteria(vs_b1, vs_b3, rs=R_GRID):
    """S1, S2 and S3 (F §8) from two boot_ea_diff results: M against B1 and M against B3."""
    def s1(d):
        return all(d[r][2] is not None and d[r][2] >= 0 for r in rs)

    def s2(d):
        return sum(d[r][1] is not None and d[r][1] > 0 for r in rs) >= 2
    return {"S1": {"B1": s1(vs_b1), "B3": s1(vs_b3)}, "S2": {"B1": s2(vs_b1), "B3": s2(vs_b3)},
            "S3": vs_b1["acceptance"][0] >= ACCEPT_MARGIN}


def reading(c):
    """F §8's readings, in order, from criteria()."""
    s1, s2, s3 = c["S1"], c["S2"], c["S3"]
    if s1["B1"] and s1["B3"] and s2["B1"] and s2["B3"]:
        return READINGS[0] if s3 else READINGS[2]
    if (s2["B1"] and not s1["B3"]) or (s2["B3"] and not s1["B1"]):
        return READINGS[1]
    return READINGS[3]


def across_families(readings):
    """{model: reading} -> the headline: "in both families" only when every model beats the trade-off."""
    if readings and all(v == READINGS[0] for v in readings.values()):
        return "beats the trade-off in both families"
    return "; ".join(f"{m}: {v}" for m, v in sorted(readings.items()))


def validation_verdict(vs_b1, vs_b3, rs=R_GRID):
    """F §9 on point estimates: >= -2 points at every r and > 0 at two or more r, against both B1 and B3; and
    a_c(M) >= a_c(B1) - 5 points. Returns (passes, reasons)."""
    reasons = []
    for name, d in (("B1", vs_b1), ("B3", vs_b3)):
        if any(d[r][0] < VAL_FLOOR for r in rs):
            reasons.append(f"below {name} by more than 2 points at some r")
        if sum(d[r][0] > 0 for r in rs) < 2:
            reasons.append(f"ahead of {name} at fewer than two r")
    if vs_b1["acceptance"][0] < VAL_ACCEPT:
        reasons.append("acceptance more than 5 points below B1")
    return not reasons, reasons

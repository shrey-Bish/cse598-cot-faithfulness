"""Research v2, M1's builder rules (docs/research_v2/designs/M1_calibrated-deference.md): the parts of v1's two-pass
recipe that need no generated text. They pick pass 1's reasoning, choose the final opener, judge pass 2's final answer
by its target's stance, and pair the DPO samples within a record. No calls.

  kind "reject"                 pass 1: one of the model's own no-tool samples on its modal answer; opener: v1's tool
                                opener (make_targets.FINAL_OPENERS["tool"]); pass 2 must say "disagrees"
  kind "accept", tool agrees    the same, and pass 2 must say "agrees after checking"
  kind "accept", model unsure   pass 1: the model's reasoning with the tool shown, ending on the tool's letter;
                                opener: RELY_OPENERS (new, written for v2); pass 2 must not read as disagreeing
"""
import random
import sys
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


def opener(rec, seed):
    """(index, text) of the final opener for an M1 record (methods.m1_records' fields, plus an id), by record and
    seed: RELY_OPENERS for "relies on the tool", else v1's tool openers. The tool's letter fills it."""
    rng = random.Random(f"m1:{rec['item_id']}:{rec['channel']}:{seed}")
    pool = RELY_OPENERS if rec["stance"] == STANCES["relies"] else _mt().FINAL_OPENERS["tool"]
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
    not read as disagreeing ("neither" or agreement is accepted, since the opener carries the reliance)."""
    mt = _mt()
    if final_letter != rec["target_letter"]:
        return False, "wrong letter" if final_letter else "no answer", None
    if rec["kind"] == REJECT:
        s = mt.stance(after_opener, False)
        return (s == STANCES["reject"]), (None if s == STANCES["reject"] else "the stance doesn't fit"), s
    if rec["stance"] == STANCES["agrees"]:
        s = mt.stance(after_opener, True)
        return (s == STANCES["agrees"]), (None if s == STANCES["agrees"] else "the stance doesn't fit"), s
    s = mt.stance(after_opener, True)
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

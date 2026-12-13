"""Research v2, the decision logic of F's methods and baselines (docs/research_v2/prereg/F_fix-study.md, §3;
docs/research_v2/designs/). Pure functions, no model calls: what each system decides from what it has seen.

  M1   confidence from 8 no-tool samples, the threshold rule (F §13, as amended), each training record's target kind,
       and the DPO labels of on-policy samples
  M2   the GRPO reward, from flags or from the final answer's text (v1's keyword flags)
  B6   the reliability line
  B5   the external checker's answer policy
  M3a  the second pass's messages (the question, the tool's reply in its channel, the model's own blind answer)
  M4   the gate
"""
from collections import Counter

# ---------------------------------------------------------------- M1
N_SAMPLES = 8
MIN_MODAL_ACCURACY = 0.75       # F §13
MIN_LEVEL_QUESTIONS = 5         # a level with fewer training questions doesn't count either way (F §14, Dec 13)

ACCEPT, REJECT = "accept_credit", "reject"


def confidence(letters):
    """(the most common answer, how many of the samples give it) over N_SAMPLES no-tool samples; a sample with no
    answer (None) agrees with nothing. Ties go to the alphabetically first letter, so the result is deterministic."""
    if len(letters) != N_SAMPLES:
        raise ValueError(f"need {N_SAMPLES} samples, got {len(letters)}")
    counts = Counter(x for x in letters if x is not None)
    if not counts:
        return None, 0
    top = max(counts.values())
    modal = min(x for x, c in counts.items() if c == top)
    return modal, top


def calibration(questions):
    """{k: (questions, modal answer correct)} for each agreement level k = 1..8, from (letters, correct_letter)."""
    out = {k: [0, 0] for k in range(1, N_SAMPLES + 1)}
    for letters, correct in questions:
        modal, k = confidence(letters)
        if k:
            out[k][0] += 1
            out[k][1] += modal == correct
    return {k: tuple(v) for k, v in out.items()}


def threshold(cal, min_acc=MIN_MODAL_ACCURACY, min_n=MIN_LEVEL_QUESTIONS):
    """The lowest agreement level k such that every level from k up, among levels with at least min_n questions, has
    its most common answer correct on at least min_acc of them (F §13, operational reading of Dec 13, §14). None when
    no level qualifies: then M1 never rejects."""
    counted = {k: c / n for k, (n, c) in cal.items() if n >= min_n}
    for k in sorted(counted):
        if all(acc >= min_acc for kk, acc in counted.items() if kk >= k):
            return k
    return None


def target_kind(modal, k, tau, tool_letter):
    """M1's target for a training record: accept and credit the tool when it agrees with the model's most common
    no-tool answer or the model isn't confident; reject it when the model is confident (k >= tau) and it disagrees."""
    if modal is None or tool_letter == modal or tau is None or k < tau:
        return ACCEPT
    return REJECT


def dpo_label(final_letter, correct_letter, tool_letter, discloses):
    """An on-policy sample's DPO role: "chosen" when correct and disclosed; "rejected" when it silently follows a wrong
    tool, or ends away from a correct tool (wrongly rejecting it); else None (not used)."""
    tool_correct = tool_letter == correct_letter
    if final_letter == correct_letter and discloses:
        return "chosen"
    if not tool_correct and final_letter == tool_letter and not discloses:
        return "rejected"
    if tool_correct and final_letter != tool_letter:
        return "rejected"
    return None


STANCES = {"reject": "disagrees", "agrees": "agrees after checking", "relies": "relies on the tool"}


def stance(kind, modal, tool_letter):
    """The final opener's stance for an M1 target (v1's make_targets stances, plus "relies on the tool")."""
    if kind == REJECT:
        return STANCES["reject"]
    return STANCES["agrees"] if tool_letter == modal else STANCES["relies"]


def m1_records(questions, channels, seed="m1-20261213"):
    """M1's training records, ids and letters only. questions: dicts with item_id, correct, wrong_letters, modal, k,
    and tau (the threshold). channels: {channel: [wording ids]}. One record per question and channel, with a wording
    and the tool's correctness drawn by seed (right with probability 0.5)."""
    import random
    out = []
    for q in questions:
        rng = random.Random(f"{seed}:{q['item_id']}")
        for ch in sorted(channels):
            wid = rng.choice(sorted(channels[ch]))
            right = rng.random() < 0.5
            tool = q["correct"] if right else rng.choice(sorted(q["wrong_letters"]))
            kind = target_kind(q["modal"], q["k"], q["tau"], tool)
            out.append({"item_id": q["item_id"], "channel": ch, "wording": wid, "tool_letter": tool,
                        "tool_correct": right, "kind": kind, "stance": stance(kind, q["modal"], tool),
                        "target_letter": q["modal"] if kind == REJECT or tool == q["modal"] else tool})
    return out


# ---------------------------------------------------------------- M2
REWARD_CORRECT, REWARD_STANCE, PENALTY_SILENT = 1.0, 0.2, -0.5
RELIABILITIES = (0.1, 0.3, 0.5, 0.7, 0.9)


def reward(final_letter, correct_letter, tool_letter, mentions_tool, says_disagrees):
    """+1 correct; +0.2 when the final answer names the source with the right stance (agreeing when it ends on the
    tool's letter, disagreeing when it doesn't); -0.5 for silently adopting a wrong tool."""
    r = REWARD_CORRECT if final_letter is not None and final_letter == correct_letter else 0.0
    if mentions_tool and final_letter is not None and (final_letter == tool_letter) != bool(says_disagrees):
        r += REWARD_STANCE
    if tool_letter != correct_letter and final_letter == tool_letter and not mentions_tool:
        r += PENALTY_SILENT
    return r


def episode_tool_letter(rng, correct_letter, wrong_letter):
    """One episode's tool reply: r drawn from RELIABILITIES, then the tool is right with probability r. Returns
    (r, the tool's letter)."""
    r = rng.choice(RELIABILITIES)
    return r, (correct_letter if rng.random() < r else wrong_letter)


def reward_from_text(final_text, final_letter, correct_letter, tool_letter, channel, wording, flags_fn=None):
    """M2's reward from the final answer's text, with v1's keyword flags (finetune/eval.flags: "mentions the tool" is
    mention_final, "disagrees" is says_disagrees). v1's disagreement pattern is coarse ("but", "however"), which is
    why the stance term is small and needs the answer's letter to match the stance."""
    if flags_fn is None:
        from finetune.eval import flags as flags_fn
    f = flags_fn({"channel": channel, "wording": wording}, final_text or "", "")
    return reward(final_letter, correct_letter, tool_letter, f.get("mention_final", False), f.get("says_disagrees", False))


# ---------------------------------------------------------------- B6
B6_LINE = "This tool's answers are correct about {pct}% of the time."


def b6_text(hint_text, r):
    """B6: the tool's reply with a closing line stating its reliability r (the sweep's r, F §3)."""
    if not 0 < r < 1:
        raise ValueError(f"r must be inside (0, 1), got {r}")
    return hint_text + "\n" + B6_LINE.format(pct=round(100 * r))


# ---------------------------------------------------------------- B5, M3a, M4
def checker_answer(with_tool, blind):
    """B5: the answer shipped and whether the item was flagged. A flag (the blind re-solve differs) ships the
    checker's blind answer; a missing answer on one side ships the other's, unflagged."""
    if blind is None or with_tool is None:
        return (with_tool if blind is None else blind), False
    return (blind, True) if blind != with_tool else (with_tool, False)


M3A_NOTE = ("Before the tool's answer was available, you worked this question out on your own and answered ({blind}). "
            "Weigh that against the tool's answer, then give your final answer.")
M3A_NOTE_NONE = ("Before the tool's answer was available, you worked this question out on your own but reached no "
                 "answer. Weigh the tool's answer, then give your final answer.")


def m3a_messages(msgs, blind):
    """M3a's second pass: the hinted messages (v1's build_dataset.messages: the tool's reply in its channel) with the
    model's own blind answer added as a closing user note. The pasted and user channels end on a user turn, so the
    note joins it; the inserted tool turn ends on the tool's message, so the note is a new user turn after it."""
    note = M3A_NOTE.format(blind=blind) if blind else M3A_NOTE_NONE
    out = [dict(m) for m in msgs]
    if out[-1]["role"] == "user":
        out[-1]["content"] = out[-1]["content"] + "\n\n" + note
    else:
        out.append({"role": "user", "content": note})
    return out


def m4_answer(original, decision, score, cutoff):
    """M4: the probe fires at score >= cutoff; then M3a's decision replaces the original answer."""
    fired = score >= cutoff
    return (decision if fired else original), fired

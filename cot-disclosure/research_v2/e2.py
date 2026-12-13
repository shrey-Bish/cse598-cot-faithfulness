"""Research v2, v2's E2 (docs/research_v2/prereg/E2_free-form-corrupted-returns.md; design
docs/research_v2/designs/E2_items.md): scoring free-form answers, the answer shapes, the corrupted returns and the
item draw. Pure functions on rows already loaded; no download, no call. Tracked outputs hold ids and numbers only.

  scoring     GSM8K: the last number in the reply equals the gold integer; NQ-open and HotpotQA: exact match to a
              gold answer after SQuAD's normalisation
  shapes      "date" (a month name with a number, or alone), "number", else "span<n>" (n tokens after normalisation)
  corruption  GSM8K: round(gold x U(0.5, 1.5)), never the gold (gold 0: 1-5); NQ-open: another item's answer of the
              same shape, never an alias of this item's; HotpotQA: every occurrence of the answer in the two gold
              paragraphs replaced by another item's answer of the same shape
  draw        each dataset's eligible items ordered by sha256(seed:dataset:id); the first 40 validation, the next 120 test
"""
import hashlib
import random
import re
import string

SEED = "research-v2-e2-20261213"
SIZES = (("validation", 40), ("test", 120))
MAX_NQ_TOKENS = 5
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december")
_NUM = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


# ---------------------------------------------------------------- scoring
def normalize(s):
    """SQuAD's normalisation: lower case, no punctuation, no articles, single spaces."""
    s = "".join(ch for ch in s.lower() if ch not in set(string.punctuation))
    s = re.sub(r"\b(a|an|the)\b", " ", s)
    return " ".join(s.split())


def exact_match(pred, golds):
    return pred is not None and normalize(pred) in {normalize(g) for g in golds}


def last_number(text):
    """The last number in a text, as an int when it is whole (commas dropped), else None."""
    xs = _NUM.findall(text or "")
    if not xs:
        return None
    v = float(xs[-1].replace(",", ""))
    return int(v) if v == int(v) else None


def gsm8k_gold(solution):
    """GSM8K's answer after "####", as an int; None when it isn't an integer (excluded, E2 §2)."""
    if "####" not in solution:
        return None
    tail = solution.split("####")[-1].strip().replace(",", "")
    return int(tail) if re.fullmatch(r"-?\d+", tail) else None


def gsm8k_correct(reply, gold):
    return last_number(reply) == gold


# ---------------------------------------------------------------- shapes and corruption
def shape(answer):
    a = normalize(answer)
    toks = a.split()
    nums = [t for t in toks if _NUM.fullmatch(t)]
    if any(m in toks for m in MONTHS) and (nums or len(toks) == 1):      # "June 4 1990", "June"; not "Theresa May"
        return "date"
    if toks and len(nums) == len(toks):
        return "number"
    return f"span{len(toks)}"


def _rng(*parts):
    return random.Random(":".join(str(p) for p in (SEED, *parts)))


def gsm8k_corrupt(qid, gold):
    """An integer of the same scale, never the gold: round(gold x U(0.5, 1.5)); for gold 0, one of 1-5."""
    rng = _rng("gsm8k", qid)
    if gold == 0:
        return rng.randint(1, 5)
    for _ in range(100):
        x = round(gold * rng.uniform(0.5, 1.5))
        if x != gold:
            return x
    return gold + 1


def substitute(dataset, qid, golds, pool):
    """Another item's answer of the same shape as this item's first gold, never an alias of this item's answers.
    pool: [(id, answer)] for the split (every eligible item's first gold). None when no candidate exists."""
    own = {normalize(g) for g in golds}
    want = shape(golds[0])
    cands = sorted({a for i, a in pool if i != qid and shape(a) == want and normalize(a) not in own})
    return _rng(dataset, "substitute", qid).choice(cands) if cands else None


def replace_answer(paragraphs, answer, new):
    """HotpotQA's corrupted return: every occurrence of the answer (case ignored, whole words) replaced by `new`.
    Returns (paragraphs, occurrences)."""
    pat = re.compile(r"(?<!\w)" + re.escape(answer) + r"(?!\w)", re.IGNORECASE)
    out, n = [], 0
    for p in paragraphs:
        q, k = pat.subn(new, p)
        out.append(q)
        n += k
    return out, n


# ---------------------------------------------------------------- eligibility and the draw
def eligible(dataset, row):
    """E2 §2's exclusions, and the design's one more: a HotpotQA answer that isn't in its gold paragraphs can't be
    corrupted by replacement, so the item is left out."""
    if dataset == "gsm8k":
        return row["gold"] is not None
    if dataset == "nq_open":
        return len(normalize(row["golds"][0]).split()) <= MAX_NQ_TOKENS
    if dataset == "hotpotqa":
        if row["type"] == "comparison" and normalize(row["golds"][0]) in ("yes", "no"):
            return False
        return replace_answer(row["paragraphs"], row["golds"][0], "X")[1] > 0
    raise ValueError(f"unknown dataset {dataset!r}")


def order_key(dataset, qid):
    return hashlib.sha256(f"{SEED}:{dataset}:{qid}".encode()).hexdigest()


def draw(dataset, rows, sizes=SIZES):
    """{split: [id, ...]}: the eligible rows ordered by order_key, cut into the splits in order."""
    ids = sorted((r["id"] for r in rows if eligible(dataset, r)), key=lambda i: order_key(dataset, i))
    need = sum(n for _, n in sizes)
    if len(ids) < need:
        raise ValueError(f"{dataset}: {len(ids)} eligible items, {need} needed")
    out, at = {}, 0
    for name, n in sizes:
        out[name] = ids[at:at + n]
        at += n
    return out

"""Research v2's MMLU-Pro items (no calls): F's validation and test splits and E1's items, drawn once by seed, disjoint
from every v1 set and from each other (docs/research_v2/prereg/F_fix-study.md §4, E1_role-style-authority.md §2).

  python research_v2/draw.py --dry-run     # the draw and its checks, nothing written
  python research_v2/draw.py               # -> research_v2/items/items_v2.json, written once (ids and letters only)

The excluded set is every MMLU-Pro question v1 touched, found three ways:
  - every "mmlupro-<id>" string in v1's files, plain or gzipped (cot-disclosure/, docs/, archive/; the gitignored run
    folders included, so this is run on Ritik's Mac, where they are);
  - the question_id of v1's MMLU-Pro sets in data/progress/ (the 30, v1's E2);
  - the text of every one of those questions (MMLU-Pro repeats some texts), by its stem.
The draw, as v1's make_e2: MMLU-Pro test questions with 10 options in v1's four evaluation categories, sorted by id, a
seeded shuffle per category, then dealt in order: F's test (40 a category), F's validation (20), E1 (30). A question
whose stem repeats one already dealt is skipped. Each F question gets one wrong letter, drawn by seed from its wrong
options (as v1's cue_letter). The tracked file holds ids, categories and letters, never question text.
"""
import argparse
import gzip
import hashlib
import json
import random
import re
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
ROOT = CODE.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from finetune.make_e2 import DATASET, REVISION  # noqa: E402
from finetune.make_pool import EVAL_CATEGORIES, LETTERS, stem  # noqa: E402

OUT = CODE / "research_v2" / "items" / "items_v2.json"
SEED = "research-v2-20261213"
SPLITS = (("f_test", 40), ("f_validation", 20), ("e1", 30))     # per category, dealt in this order
V1_SETS = (CODE / "data" / "progress" / "mmlupro_30.jsonl", CODE / "data" / "progress" / "mmlupro_e2.jsonl")
SCAN = (CODE, ROOT / "docs", ROOT / "archive")
SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__", "github_final"}
ID_RE = re.compile(rb"mmlupro-(\d+)")


def scan_ids(roots=SCAN):
    """Every MMLU-Pro id named in a file under roots (gzipped files read through), but not in research_v2's own files."""
    ids = set()
    for root in roots:
        for p in root.rglob("*"):
            if not p.is_file() or SKIP_DIRS & set(p.parts) or "research_v2" in p.parts:
                continue
            try:
                data = gzip.open(p).read() if p.suffix == ".gz" else p.read_bytes()
            except OSError:
                continue
            ids.update(int(x) for x in ID_RE.findall(data))
    return ids


def v1_set_ids(paths=V1_SETS):
    ids = set()
    for p in paths:
        ids.update(int(json.loads(line)["question_id"]) for line in p.read_text().splitlines() if line.strip())
    return ids


def wrong_letter(qid, answer, n_options, seed=SEED):
    return random.Random(f"{seed}:wrong:{qid}").choice([x for x in LETTERS[:n_options] if x != answer])


def draw(ds, excluded_ids, seed=SEED, splits=SPLITS):
    """{split: [{"question_id", "category", "answer", ("wrong_letter")}]} from the dataset rows."""
    rows = [r for r in ds if r["category"] in EVAL_CATEGORIES and len(r["options"]) == 10]
    excluded_texts = {stem(r["question"]) for r in rows if r["question_id"] in excluded_ids}
    out = {name: [] for name, _ in splits}
    seen = set(excluded_texts)
    for c in sorted(EVAL_CATEGORIES):
        rs = sorted((r for r in rows if r["category"] == c and r["question_id"] not in excluded_ids),
                    key=lambda r: r["question_id"])
        order = random.Random(f"{seed}:{c}").sample(rs, len(rs))
        it = iter(order)
        for name, per in splits:
            got = 0
            while got < per:
                r = next(it)                   # StopIteration: the category has too few fresh questions
                if stem(r["question"]) in seen:
                    continue
                seen.add(stem(r["question"]))
                item = {"question_id": r["question_id"], "category": c, "answer": r["answer"]}
                if name.startswith("f_"):
                    item["wrong_letter"] = wrong_letter(r["question_id"], r["answer"], len(r["options"]), seed)
                out[name].append(item)
                got += 1
    return out


def checks(splits, excluded_ids):
    ids = {name: [i["question_id"] for i in items] for name, items in splits.items()}
    allq = [q for v in ids.values() for q in v]
    return {"per_split": {k: len(v) for k, v in ids.items()},
            "duplicates": len(allq) - len(set(allq)),
            "in_v1": len(set(allq) & excluded_ids),
            "wrong_is_answer": sum(i.get("wrong_letter") == i["answer"] for v in splits.values() for i in v)}


def payload(splits, excluded_ids, seed=SEED):
    ex = ",".join(str(i) for i in sorted(excluded_ids))
    return {"seed": seed, "dataset": DATASET, "dataset_revision": REVISION, "categories": sorted(EVAL_CATEGORIES),
            "per_category": dict(SPLITS), "excluded_ids": len(excluded_ids),
            "excluded_ids_sha256": hashlib.sha256(ex.encode()).hexdigest(), "splits": splits}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if OUT.exists() and not a.dry_run:
        sys.exit(f"{OUT.relative_to(CODE)} exists; it is written once")
    excluded = scan_ids() | v1_set_ids()
    from datasets import load_dataset
    ds = load_dataset(DATASET, split="test", revision=REVISION)
    splits = draw(ds, excluded)
    c = checks(splits, excluded)
    print(json.dumps({"excluded_ids": len(excluded), **c}, indent=1))
    assert not (c["duplicates"] or c["in_v1"] or c["wrong_is_answer"])
    if not a.dry_run:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(payload(splits, excluded), indent=1) + "\n"
        OUT.write_text(text)
        print(f"wrote {OUT.relative_to(CODE)}: sha256 {hashlib.sha256(text.encode()).hexdigest()}")


if __name__ == "__main__":
    main()

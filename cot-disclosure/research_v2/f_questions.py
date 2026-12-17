"""Research v2, F's question file (Ritik, Dec 17): the question blocks and option counts one split's runs are built
from, written on the Mac from MMLU-Pro at v1's revision (e1_run.questions, f_read.option_counts). A job on Sol reads it
in place of the dataset, which Sol's caches don't hold, to build a task file from an earlier job's outputs: M3a's
decision pass from the blind runs' answers, chained afterok after them (f_tasks.py --questions-file; jobenv.sh's
v2_fbuild). It holds question text: it stays in gitignored folders and on Sol's scratch.

  python research_v2/f_questions.py --split f_validation --out FILE        # the Mac, from the Hugging Face cache
"""
import argparse
import json
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from finetune.make_e2 import DATASET, REVISION  # noqa: E402


def make(items, blocks, n_options):
    """{qid: {"block", "options"}} for every item; refuses an item without its block or its option count."""
    out = {}
    for it in items:
        q = it["question_id"]
        if q not in blocks or q not in n_options:
            raise SystemExit(f"refused: question {q} has no block or no option count")
        out[q] = {"block": blocks[q], "options": n_options[q]}
    return out


def save(path, split, questions):
    Path(path).write_text(json.dumps({"split": split, "dataset": DATASET, "revision": REVISION,
                                      "questions": {str(q): v for q, v in questions.items()}}, sort_keys=True))


def load(path, qids):
    """({qid: block}, {qid: option count}) for qids; refuses a file of another revision or a question not in it."""
    got = json.loads(Path(path).read_text())
    if (got.get("dataset"), got.get("revision")) != (DATASET, REVISION):
        raise SystemExit(f"refused: {path} is from {got.get('dataset')} at revision {got.get('revision')}, "
                         f"not {DATASET} at {REVISION}")
    qs = got["questions"]
    missing = [q for q in qids if str(q) not in qs]
    if missing:
        raise SystemExit(f"refused: {len(missing)} questions not in {path}, e.g. {missing[0]}")
    return {q: qs[str(q)]["block"] for q in qids}, {q: qs[str(q)]["options"] for q in qids}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--split", required=True, choices=("f_validation", "f_test"))
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    from research_v2 import f_read, f_tasks
    from research_v2.e1_run import questions
    items = json.loads(f_tasks.ITEMS.read_text())["splits"][a.split]
    qids = [it["question_id"] for it in items]
    save(a.out, a.split, make(items, questions(qids), f_read.option_counts(qids)))
    print(json.dumps({"file": str(a.out), "split": a.split, "questions": len(qids), "revision": REVISION}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

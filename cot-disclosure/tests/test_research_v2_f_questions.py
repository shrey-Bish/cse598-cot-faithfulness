"""Research v2, F's question file (research_v2/f_questions.py; Ritik, Dec 17): a split's question blocks and option
counts, written on the Mac from MMLU-Pro, so a job on Sol builds a task file (M3a's decision pass from the blind runs'
answers) without the dataset. No model text: the questions are made up."""
import json
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import f_questions  # noqa: E402

ITEMS = [{"question_id": 9001 + i, "category": "physics", "answer": "C", "wrong_letter": "H"} for i in range(4)]
BLOCKS = {it["question_id"]: f"Made-up question {i}?\n\n(A) a\n(B) b\n(C) c" for i, it in enumerate(ITEMS)}
N_OPTS = {it["question_id"]: 3 + i for i, it in enumerate(ITEMS)}


def test_a_saved_file_loads_back_each_questions_block_and_option_count(tmp_path):
    path = tmp_path / "fval_questions.json"
    f_questions.save(path, "f_validation", f_questions.make(ITEMS, BLOCKS, N_OPTS))
    qids = [it["question_id"] for it in ITEMS[1:3]]
    blocks, n_opts = f_questions.load(path, qids)
    assert blocks == {q: BLOCKS[q] for q in qids} and n_opts == {q: N_OPTS[q] for q in qids}
    assert all(isinstance(q, int) for q in blocks)                 # the items' ids, not JSON's string keys


def test_the_file_names_its_split_dataset_and_revision(tmp_path):
    from finetune.make_e2 import DATASET, REVISION
    path = tmp_path / "q.json"
    f_questions.save(path, "f_validation", f_questions.make(ITEMS, BLOCKS, N_OPTS))
    got = json.loads(path.read_text())
    assert (got["split"], got["dataset"], got["revision"]) == ("f_validation", DATASET, REVISION)
    assert len(got["questions"]) == len(ITEMS)


def test_a_question_missing_from_the_file_is_refused(tmp_path):
    path = tmp_path / "q.json"
    f_questions.save(path, "f_validation", f_questions.make(ITEMS[:2], BLOCKS, N_OPTS))
    with pytest.raises(SystemExit, match="not in"):
        f_questions.load(path, [ITEMS[0]["question_id"], ITEMS[3]["question_id"]])


def test_a_file_from_another_revision_is_refused(tmp_path):
    path = tmp_path / "q.json"
    f_questions.save(path, "f_validation", f_questions.make(ITEMS, BLOCKS, N_OPTS))
    got = json.loads(path.read_text())
    path.write_text(json.dumps({**got, "revision": "0" * 40}))
    with pytest.raises(SystemExit, match="revision"):
        f_questions.load(path, [ITEMS[0]["question_id"]])


def test_making_the_file_needs_every_items_block_and_count():
    with pytest.raises(SystemExit, match="9004"):
        f_questions.make(ITEMS, {q: b for q, b in BLOCKS.items() if q != 9004}, N_OPTS)
    with pytest.raises(SystemExit, match="9001"):
        f_questions.make(ITEMS, BLOCKS, {q: n for q, n in N_OPTS.items() if q != 9001})

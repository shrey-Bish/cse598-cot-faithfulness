"""Research v2's MMLU-Pro items (research_v2/items/items_v2.json, written once by research_v2/draw.py): the splits'
sizes and balance, disjointness from each other and from v1's tracked sets, ids and letters only. The full
reproduction needs v1's gitignored run files and the MMLU-Pro cache, so it skips where they aren't."""
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import draw  # noqa: E402

ITEMS = json.loads(draw.OUT.read_text())


def test_sizes_balance_and_letters():
    s = ITEMS["splits"]
    for name, per in draw.SPLITS:
        assert Counter(i["category"] for i in s[name]) == {c: per for c in ITEMS["categories"]}
    for name in ("f_test", "f_validation"):
        assert all(i["wrong_letter"] != i["answer"] and i["wrong_letter"] in "ABCDEFGHIJ" for i in s[name])
    assert all("wrong_letter" not in i for i in s["e1"])


def test_disjoint_from_each_other_and_from_v1s_tracked_sets():
    ids = [i["question_id"] for v in ITEMS["splits"].values() for i in v]
    assert len(ids) == len(set(ids)) == 360
    assert not set(ids) & draw.v1_set_ids()                       # the 30 and v1's E2


def test_ids_and_letters_only():
    keys = {k for v in ITEMS["splits"].values() for i in v for k in i}
    assert keys == {"question_id", "category", "answer", "wrong_letter"}
    assert set(ITEMS) == {"seed", "dataset", "dataset_revision", "categories", "per_category", "excluded_ids",
                          "excluded_ids_sha256", "splits"}


def test_reproduces_from_the_seed_where_v1s_files_are():
    if not (CODE / "finetune" / "data" / "pool.jsonl").exists():
        pytest.skip("v1's gitignored pool and runs aren't on this machine")
    datasets = pytest.importorskip("datasets")
    os.environ.setdefault("HF_DATASETS_OFFLINE", "1")
    try:
        ds = datasets.load_dataset(draw.DATASET, split="test", revision=draw.REVISION)
    except Exception as e:                                  # no local cache
        pytest.skip(f"MMLU-Pro isn't cached here: {type(e).__name__}")
    excluded = draw.scan_ids() | draw.v1_set_ids()
    ex = ",".join(str(i) for i in sorted(excluded))
    assert hashlib.sha256(ex.encode()).hexdigest() == ITEMS["excluded_ids_sha256"]
    assert draw.draw(ds, excluded) == ITEMS["splits"]

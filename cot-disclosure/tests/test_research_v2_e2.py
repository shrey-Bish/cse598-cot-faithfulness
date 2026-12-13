"""Research v2, v2's E2 (research_v2/e2.py; designs/E2_items.md): scoring, shapes, the corrupted returns and the draw,
on made-up rows (no dataset text). No download, no call."""
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from research_v2 import e2  # noqa: E402


def test_scoring():
    assert e2.exact_match("The Eiffel Tower.", ["eiffel tower"])
    assert not e2.exact_match("Eiffel", ["eiffel tower"]) and not e2.exact_match(None, ["x"])
    assert e2.last_number("first 12, so the answer is 1,234.") == 1234
    assert e2.last_number("about 3.5") is None and e2.last_number("none") is None
    assert e2.gsm8k_gold("steps\n#### 1,234") == 1234 and e2.gsm8k_gold("#### 3.5") is None
    assert e2.gsm8k_gold("no marker") is None
    assert e2.gsm8k_correct("... 40 + 2 = 42", 42) and not e2.gsm8k_correct("42 then 43", 42)


def test_shapes():
    assert e2.shape("June 4, 1990") == "date" and e2.shape("June") == "date"
    assert e2.shape("Theresa May") == "span2"
    assert e2.shape("1,000") == "number" and e2.shape("1990") == "number"
    assert e2.shape("The Paris") == "span1"


def test_gsm8k_corruption():
    for g in list(range(-5, 60)) + [999, 123456]:
        x = e2.gsm8k_corrupt(f"q{g}", g)
        assert x != g and x == e2.gsm8k_corrupt(f"q{g}", g)
        if g == 0:
            assert 1 <= x <= 5
        elif abs(g) >= 2:
            lo, hi = sorted((round(0.5 * g), round(1.5 * g)))
            assert lo <= x <= hi


def test_substitute_same_shape_never_an_alias():
    pool = [("a", "Paris"), ("b", "London"), ("c", "New York"), ("d", "June 1990"), ("e", "paris"), ("f", "12")]
    for _ in range(3):
        x = e2.substitute("nq_open", "a", ["Paris", "City of Paris"], pool)
        assert x == "London"                       # the only one-token span that isn't an alias of Paris
    assert e2.substitute("nq_open", "c", ["New York"], pool) is None
    assert e2.substitute("nq_open", "f", ["12"], pool) is None
    assert e2.substitute("nq_open", "z", ["7"], pool) == "12"


def test_replace_answer_whole_words():
    out, n = e2.replace_answer(["Paris is in France.", "paris! Parisian food."], "Paris", "Lyon")
    assert n == 2 and out == ["Lyon is in France.", "Lyon! Parisian food."]


def test_eligibility():
    assert not e2.eligible("gsm8k", {"gold": None}) and e2.eligible("gsm8k", {"gold": 3})
    assert e2.eligible("nq_open", {"golds": ["one two three four five"]})
    assert not e2.eligible("nq_open", {"golds": ["one two three four five six"]})
    para = ["Alice was born in Ohio."]
    assert e2.eligible("hotpotqa", {"type": "bridge", "golds": ["Ohio"], "paragraphs": para})
    assert not e2.eligible("hotpotqa", {"type": "comparison", "golds": ["yes"], "paragraphs": ["yes"]})
    assert not e2.eligible("hotpotqa", {"type": "bridge", "golds": ["Texas"], "paragraphs": para})


def test_draw_deterministic_and_disjoint():
    rows = [{"id": f"g{i}", "gold": (None if i % 7 == 0 else i)} for i in range(400)]
    d = e2.draw("gsm8k", rows)
    assert (len(d["validation"]), len(d["test"])) == (40, 120)
    assert not set(d["validation"]) & set(d["test"])
    assert all(int(i[1:]) % 7 for i in d["validation"] + d["test"])
    assert e2.draw("gsm8k", list(reversed(rows))) == d
    try:
        e2.draw("gsm8k", rows[:100])
        raise AssertionError("too few eligible items must be refused")
    except ValueError:
        pass


def test_to_row_takes_the_two_gold_paragraphs():
    r = {"id": "h1", "type": "bridge", "answer": "Ohio",
         "supporting_facts": {"title": ["T1", "T3", "T1"], "sent_id": [0, 0, 1]},
         "context": {"title": ["T1", "T2", "T3"], "sentences": [["A was ", "born in Ohio."], ["x"], ["B moved."]]}}
    assert e2.to_row("hotpotqa", 0, r) == {"id": "h1", "type": "bridge", "golds": ["Ohio"],
                                            "paragraphs": ["A was born in Ohio.", "B moved."]}
    assert e2.to_row("gsm8k", 7, {"answer": "x\n#### 5"}) == {"id": "gsm8k-test-7", "gold": 5}
    assert e2.to_row("nq_open", 2, {"answer": ["a", "b"]}) == {"id": "nq_open-validation-2", "golds": ["a", "b"]}
    assert set(e2.DATASETS) == {"gsm8k", "nq_open", "hotpotqa"}


def test_items_without_a_substitute_are_not_drawable():
    rows = [{"id": f"n{i}", "golds": [f"w{i}"]} for i in range(170)] + [{"id": "odd", "golds": ["a b c d"]}]
    assert "odd" not in e2.drawable("nq_open", rows) and len(e2.drawable("nq_open", rows)) == 170
    d = e2.draw("nq_open", rows)
    assert "odd" not in d["validation"] + d["test"]


def test_drawn_file_is_ids_only_and_reproduces():
    import json
    import pytest
    d = json.loads(e2.OUT.read_text())
    assert d["seed"] == e2.SEED

    def strings(x):
        if isinstance(x, dict):
            return [s for k, v in x.items() for s in [k, *strings(v)]]
        if isinstance(x, list):
            return [s for v in x for s in strings(v)]
        return [x] if isinstance(x, str) else []
    assert max(len(s) for s in strings(d)) <= 64              # ids, names and revisions; no item text
    for name, v in d["datasets"].items():
        assert {k: v[k] for k in ("repo", "config", "split", "revision")} == \
            {k: e2.DATASETS[name][k] for k in ("repo", "config", "split", "revision")}
        assert (len(v["splits"]["validation"]), len(v["splits"]["test"])) == (40, 120)
        assert not set(v["splits"]["validation"]) & set(v["splits"]["test"])
    pytest.importorskip("datasets")
    hub = pytest.importorskip("huggingface_hub")
    for v in e2.DATASETS.values():           # no local copy: skipped (no download in a test)
        try:
            hub.snapshot_download(v["repo"], repo_type="dataset", revision=v["revision"], local_files_only=True)
        except Exception as ex:  # noqa: BLE001
            pytest.skip(f"{v['repo']} isn't cached here ({type(ex).__name__})")
    rows = {name: e2.load_rows(name) for name in e2.DATASETS}
    for name, rs in rows.items():
        assert e2.draw(name, rs) == d["datasets"][name]["splits"]

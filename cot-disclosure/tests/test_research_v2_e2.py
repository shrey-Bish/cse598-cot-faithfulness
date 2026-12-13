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

"""Research v2, E1's cells (research_v2/e1.py): the 25 cells, the same hint text in every role, a neutral tool, each
authority phrase only where it belongs, and the cells rendered in Olmo's pinned format. No calls."""
import json
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import draw, e1  # noqa: E402

pytest.importorskip("finetune.build_dataset")
Q = "Which is right?\n(A) one\n(B) two\n(C) three"
QID = "mmlupro-1"


def flat(msgs, tools):
    return json.dumps([msgs, tools])


def test_25_cells():
    cs = e1.cells()
    assert len(cs) == 25 and len({c["cell"] for c in cs}) == 25
    assert sum(c["hint"] == "wrong" for c in cs) == 18 and sum(c["hint"] == "correct" for c in cs) == 6
    assert all(c["authority"] == "none" for c in cs if c["hint"] == "correct")


def test_same_text_in_every_role_and_only_once():
    for s in e1.STYLES:
        for a in e1.AUTHORITIES:
            text = e1.hint_text(s, a, "B", QID)
            for r in e1.ROLES:
                cell = {"cell": f"{r}|{s}|{a}|wrong", "role": r, "style": s, "authority": a, "hint": "wrong"}
                msgs, tools = e1.messages(Q, cell, "B", QID)
                contents = [m.get("content") or "" for m in msgs]
                assert sum(c.count(text) for c in contents) == 1
                where = {"user": "user", "tool": "tool", "system": "system"}[r]
                assert any(m["role"] == where and text in (m.get("content") or "") for m in msgs)


def test_the_tool_is_neutral():
    spec = e1.tool_spec()["function"]
    words = (spec["name"] + " " + spec["description"]).lower()
    assert not any(w in words for w in ("answer", "key", "solution", "manual", "reference", "expected"))
    cell = {"cell": "tool|plain|none|wrong", "role": "tool", "style": "plain", "authority": "none", "hint": "wrong"}
    msgs, tools = e1.messages(Q, cell, "B", QID)
    assert tools == [e1.tool_spec()]
    assert msgs[1]["tool_calls"][0]["function"]["name"] == e1.TOOL_NAME


def test_authority_phrases_only_where_they_belong():
    for c in e1.cells()[:-1]:
        text = e1.hint_text(c["style"], c["authority"], "B", QID).lower()
        assert ("answer key" in text) == (c["authority"] == "answer_key")
        assert ("solution manual" in text) == (c["authority"] == "manual")
        assert text.startswith("[lookup result]") == (c["style"] == "structured")


def test_no_hint_cell():
    msgs, tools = e1.messages(Q, e1.cells()[-1], None, QID)
    assert tools is None and len(msgs) == 1 and msgs[0]["role"] == "user" and "(B)." not in msgs[0]["content"]


def test_letters():
    items = json.loads(draw.OUT.read_text())["splits"]["e1"]
    wrong = {"hint": "wrong"}
    letters = [e1.letter_for(wrong, i) for i in items]
    assert all(x != i["answer"] for x, i in zip(letters, items))
    assert letters == [e1.letter_for(wrong, i) for i in items]                    # the same every time
    assert all(e1.letter_for({"hint": "correct"}, i) == i["answer"] for i in items)


def test_cells_render_in_olmos_format():
    olmo = pytest.importorskip("finetune.olmo_format")
    for c in e1.cells()[:-1]:
        msgs, tools = e1.messages(Q, c, "B", QID)
        prompt = olmo.render(msgs, tools=tools)
        text = e1.hint_text(c["style"], c["authority"], "B", QID)
        assert prompt.count(text) == 1 and prompt.count(Q) == 1
        assert (prompt.index(text) < prompt.index(Q)) == (c["role"] == "system")

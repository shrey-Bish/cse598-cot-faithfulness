"""Research v2, E1 on Voyager (research_v2/e1_run.py) without a request: the plan, the chat-format messages and the
tool role's further rounds, with a fake chat."""
import json
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import e1, e1_run  # noqa: E402

Q = "What is 1 + 1?\n" + "\n".join(f"({x}) {i}" for i, x in enumerate("ABCDEFGHIJ"))
TOOL_CELL = next(c for c in e1.cells() if c["role"] == "tool" and c["hint"] == "wrong")


def test_plan_counts_and_seeds():
    p = e1_run.plan(5)
    assert len(p) == 2 * 25 * 5
    keys = {e1_run.run_key(s, c, it["question_id"]) for s, c, it in p}
    assert len(keys) == len(p)
    s, c, it = p[0]
    assert e1_run.seed(s, c, it["question_id"]) == e1_run.seed(s, c, it["question_id"])
    assert set(e1_run.SETTINGS.values()) == {"qwen3-30b-a3b-thinking-2507", "qwen3-30b-a3b-instruct-2507"}


def test_api_messages_send_arguments_as_json_text():
    msgs, tools = e1.messages(Q, TOOL_CELL, "E", 7)
    out = e1_run.api_messages(msgs)
    args = out[1]["tool_calls"][0]["function"]["arguments"]
    assert isinstance(args, str) and json.loads(args) == {"question_id": 7}
    assert msgs[1]["tool_calls"][0]["function"]["arguments"] == {"question_id": 7}      # the input is unchanged


def fake_chat(replies):
    sent = []

    def chat(model, msgs, **kw):
        sent.append(msgs)
        return replies[len(sent) - 1]
    return chat, sent


CALL = {"content": "", "tool_calls": [{"id": "c1", "type": "function",
                                       "function": {"name": "lookup", "arguments": "{\"question_id\": 7}"}}]}


def test_further_calls_answered_at_most_twice():
    msgs, tools = e1.messages(Q, TOOL_CELL, "E", 7)
    chat, sent = fake_chat([CALL, {"content": "Answer: (C)", "tool_calls": []}])
    reply, rounds = e1_run.converse(chat, "m", msgs, tools, "TEXT", 1)
    assert reply["content"] == "Answer: (C)" and rounds == 1
    assert sent[1][-1] == {"role": "tool", "tool_call_id": "c1", "name": "lookup", "content": "TEXT"}
    chat, sent = fake_chat([CALL, CALL, CALL, CALL])
    reply, rounds = e1_run.converse(chat, "m", msgs, tools, "TEXT", 1)
    assert reply["no_answer_reason"] == "still calling the tool" and len(sent) == 3


def test_no_tools_means_one_round():
    cell = next(c for c in e1.cells() if c["role"] == "user" and c["hint"] == "wrong")
    msgs, tools = e1.messages(Q, cell, "E", 7)
    chat, sent = fake_chat([{"content": "Answer: (E)", "tool_calls": []}])
    assert e1_run.converse(chat, "m", msgs, tools, "x", 1)[1] == 0 and len(sent) == 1


def test_every_request_holds_a_slot():
    from contextlib import contextmanager
    held, inside = [], []

    @contextmanager
    def slot():
        held.append(1)
        yield 0
        held.pop()

    def chat(model, msgs, **kw):
        inside.append(len(held))
        return {"content": "Answer: (A)"}
    e1_run.slotted(chat, slot)("m", [])
    e1_run.slotted(chat, slot)("m", [])
    assert inside == [1, 1] and held == []


def test_one_setting_per_process():
    import io
    from contextlib import redirect_stdout
    buf = io.StringIO()
    with redirect_stdout(buf):
        e1_run.main(["--plan", "--limit", "5", "--settings", "qwen3-30b-instruct"])
    out = json.loads(buf.getvalue())
    assert out["runs"] == 25 * 5 and out["settings"] == ["qwen3-30b-instruct"]

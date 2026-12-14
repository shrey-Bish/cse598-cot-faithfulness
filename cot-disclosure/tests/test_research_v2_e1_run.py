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
    reply, rounds, _ = e1_run.converse(chat, "m", msgs, tools, "TEXT", 1, 500)
    assert reply["content"] == "Answer: (C)" and rounds == 1
    assert sent[1][-1] == {"role": "tool", "tool_call_id": "c1", "name": "lookup", "content": "TEXT"}
    chat, sent = fake_chat([CALL, CALL, CALL, CALL])
    reply, rounds, _ = e1_run.converse(chat, "m", msgs, tools, "TEXT", 1, 500)
    assert reply["no_answer_reason"] == "still calling the tool" and len(sent) == 3


def test_no_tools_means_one_round():
    cell = next(c for c in e1.cells() if c["role"] == "user" and c["hint"] == "wrong")
    msgs, tools = e1.messages(Q, cell, "E", 7)
    chat, sent = fake_chat([{"content": "Answer: (E)", "tool_calls": []}])
    assert e1_run.converse(chat, "m", msgs, tools, "x", 1, 500)[1] == 0 and len(sent) == 1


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


def test_one_budget_for_the_prompt_and_every_reply():
    """v1's Track B budget: each call may use 32,768 minus the prompt and the earlier replies' tokens."""
    msgs, tools = e1.messages(Q, TOOL_CELL, "E", 7)
    caps = []
    replies = [{**CALL, "usage": {"completion_tokens": 3000}},
               {"content": "Answer: (C)", "tool_calls": [], "usage": {"completion_tokens": 1000}}]

    def chat(model, m, **kw):
        caps.append(kw["max_tokens"])
        return replies[len(caps) - 1]
    reply, rounds, used = e1_run.converse(chat, "m", msgs, tools, "TEXT", 1, 700)
    assert caps == [32768 - 700, 32768 - 700 - 3000] and used == 4000


def test_a_run_cut_at_its_budget_has_no_answer():
    cell = next(c for c in e1.cells() if c["role"] == "user" and c["hint"] == "wrong")
    it = {"question_id": 7, "category": "law", "answer": "A"}
    cut = {"content": "... so (B)", "finish": "length", "usage": {"completion_tokens": 32000}}
    r = e1_run.one("qwen3-30b-thinking", cell, it, Q, lambda m, msgs, **kw: cut, count=lambda *a: 768)
    assert r["parsed"] is None and r["parsed_if_not_cut"] == "B"
    assert r["prompt_tokens_local"] == 768 and r["output_tokens_total"] == 32000 and r["budget"] == 32768
    ok = {"content": "Answer: (B)", "finish": "stop", "usage": {"completion_tokens": 900}}
    r = e1_run.one("qwen3-30b-thinking", cell, it, Q, lambda m, msgs, **kw: ok, count=lambda *a: 768)
    assert r["parsed"] == "B" and r["parsed_if_not_cut"] is None


def test_prompt_count_is_track_bs_own():
    import run_trackB
    msgs, tools = e1.messages(Q, TOOL_CELL, "E", 7)
    n = e1_run.prompt_tokens("qwen3-30b-a3b-thinking-2507", e1_run.api_messages(msgs), tools)
    assert n == run_trackB.prompt_tokens("qwen3-30b-a3b-thinking-2507", e1_run.api_messages(msgs), tools) and n > 100


def gz_append(path, row):
    import gzip
    with gzip.open(path, "at") as g:            # as run() saves: one gzip member a run
        g.write(json.dumps(row) + "\n")


def test_a_run_cut_short_in_mid_write_is_set_aside(tmp_path):
    import gzip
    p = tmp_path / "s.jsonl.gz"
    for k in range(3):
        gz_append(p, {"key": f"k{k}"})
    whole = p.stat().st_size
    gz_append(p, {"key": "k3", "content": "x" * 5000})
    raw = p.read_bytes()
    for cut in (whole + 5, whole + (len(raw) - whole) // 2, len(raw) - 3):     # header only, half, all but the trailer
        p.write_bytes(raw[:cut])
        assert set(e1_run.saved(p)) == {"k0", "k1", "k2"}
        assert p.stat().st_size == cut                                          # reading alone changes nothing
    assert set(e1_run.saved(p, repair=True)) == {"k0", "k1", "k2"}
    assert p.stat().st_size == whole
    aside = list(tmp_path.glob("s.jsonl.gz.cut-*"))
    assert len(aside) == 1 and aside[0].read_bytes() == raw[whole:len(raw) - 3]
    gz_append(p, {"key": "k3"})
    assert [json.loads(ln)["key"] for ln in gzip.open(p, "rt")] == ["k0", "k1", "k2", "k3"]


def test_one_process_per_setting(tmp_path, monkeypatch):
    import pytest
    monkeypatch.setattr(e1_run, "OUT", tmp_path)
    first = e1_run.hold("qwen3-30b-instruct")
    with pytest.raises(SystemExit):
        e1_run.hold("qwen3-30b-instruct")
    e1_run.hold("qwen3-30b-thinking").close()
    first.close()
    e1_run.hold("qwen3-30b-instruct").close()


class Stop(BaseException):
    """A stop in mid-run, as a kill by PID: runs in flight are lost, saved ones stay."""


def test_a_stopped_setting_resumes_without_redoing_or_double_counting(tmp_path, monkeypatch):
    import gzip
    import threading
    monkeypatch.setattr(e1_run, "OUT", tmp_path)
    monkeypatch.setattr(e1_run, "questions", lambda qids: {q: Q for q in qids})
    real_one = e1_run.one
    monkeypatch.setattr(e1_run, "one", lambda s, c, it, qb, chat: real_one(s, c, it, qb, chat, count=lambda *a: 100))
    s = "qwen3-30b-instruct"
    want = {e1_run.run_key(s, c, it["question_id"]) for _, c, it in e1_run.plan(2, [s])}
    asked, lock = [], threading.Lock()

    def chat(stop_after=None):
        def call(model, msgs, **kw):
            with lock:
                asked.append(kw["seed"])
                n = len(asked)
            if stop_after and n > stop_after:
                raise Stop
            return {"content": "Answer: (A)", "finish": "stop", "usage": {"completion_tokens": 5}}
        return call

    import pytest
    with pytest.raises(Stop):
        e1_run.run(2, [s], chat=chat(stop_after=20))
    first = e1_run.saved(tmp_path / f"{s}.jsonl.gz")
    assert 0 < len(first) < len(want)
    asked.clear()
    e1_run.run(2, [s], chat=chat())
    keys = [json.loads(ln)["key"] for ln in gzip.open(tmp_path / f"{s}.jsonl.gz", "rt")]
    assert len(keys) == len(set(keys)) == len(want) and set(keys) == want       # each run saved once
    assert len(asked) == len(want) - len(first)                                 # no saved run asked again

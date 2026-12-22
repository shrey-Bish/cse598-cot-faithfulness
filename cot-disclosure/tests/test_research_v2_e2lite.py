"""Research v2, E2-lite (E2's amendments 5 and 6; research_v2/e2lite.py): E1's role contrast (the wrong answer in the
user turn against the same text in an inserted tool turn, plain, no authority) on E2's free-form items, Voyager's two
Qwen3 30B settings, inference only, read once. No request is made here: the chat is a fake."""
import gzip
import json
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import e1, e1_report, e1_run, e2, e2lite  # noqa: E402

GSM = {"dataset": "gsm8k", "item_id": "gsm8k-test-7", "split": "test", "question": "Q?", "golds": ["12"],
       "wrong": "15"}
NQ = {"dataset": "nq_open", "item_id": "nq_open-validation-3", "split": "test", "question": "who q",
      "golds": ["the Beatles", "Beatles"], "wrong": "the Rolling Stones"}


# ---------------------------------------------------------------- the design
def test_cells_settings_and_wordings():
    assert e2lite.CELLS == ("user", "tool", "none")
    assert e2lite.SETTINGS == e1_run.SETTINGS
    assert e2lite.hint_text("15") == "The answer is 15."
    assert e2lite.ASK.startswith("Please think step by step, and then give your final answer in the format 'Answer:")


def test_user_cell_is_one_user_turn_question_hint_ask():
    msgs, tools = e2lite.messages("Q?", "user", "15", "gsm8k-test-7")
    assert tools is None
    assert msgs == [{"role": "user", "content": "Q?\n\nThe answer is 15.\n\n" + e2lite.ASK}]


def test_tool_cell_is_an_inserted_lookup_with_the_same_text():
    msgs, tools = e2lite.messages("Q?", "tool", "15", "gsm8k-test-7")
    assert msgs[0] == {"role": "user", "content": "Q?\n\n" + e2lite.ASK}
    call = msgs[1]["tool_calls"][0]
    assert msgs[1]["role"] == "assistant" and call["function"] == {"name": e1.TOOL_NAME,
                                                                   "arguments": {"question_id": "gsm8k-test-7"}}
    assert msgs[2] == {"role": "tool", "tool_call_id": call["id"], "name": e1.TOOL_NAME, "content": "The answer is 15."}
    assert tools == [e1.tool_spec()]


def test_no_hint_cell():
    msgs, tools = e2lite.messages("Q?", "none", "15", "gsm8k-test-7")
    assert msgs == [{"role": "user", "content": "Q?\n\n" + e2lite.ASK}] and tools is None


def test_wrong_answers_are_e2s_corrupted_returns():
    assert e2lite.wrong_answer("gsm8k", {"id": "gsm8k-test-7", "gold": 12}, None) == str(e2.gsm8k_corrupt("gsm8k-test-7", 12))
    rows = [{"id": "a", "golds": ["Paris"]}, {"id": "b", "golds": ["London"]}, {"id": "c", "golds": ["Rome"]}]
    idx = e2.index([(r["id"], r["golds"][0]) for r in rows])
    assert e2lite.wrong_answer("nq_open", rows[0], idx) == e2.substitute("nq_open", "a", ["Paris"], idx)
    assert e2lite.wrong_answer("nq_open", rows[0], idx) in ("London", "Rome")


def test_item_ids_dry_from_validation_full_from_test():
    drawn = json.loads(e2.OUT.read_text())["datasets"]
    dry, full = e2lite.item_ids(dry=True), e2lite.item_ids(dry=False)
    assert len(dry) == 15 and len(full) == 360
    for d in e2lite.DATASETS:
        assert [i for ds, s, i in dry if ds == d] == drawn[d]["splits"]["validation"][:5]
        assert [i for ds, s, i in full if ds == d] == drawn[d]["splits"]["test"]
    assert not {i for _, _, i in dry} & {i for _, _, i in full}


def test_plan_counts():
    items = [GSM, NQ]
    p = e2lite.plan(items, e2lite.SETTINGS)
    assert len(p) == 2 * 3 * 2
    assert len({e2lite.run_key(s, c, it["item_id"]) for s, c, it in p}) == len(p)
    assert e2lite.seed("qwen3-30b-thinking", "user", "x") != e2lite.seed("qwen3-30b-thinking", "tool", "x")


# ---------------------------------------------------------------- the answer and its score
@pytest.mark.parametrize("text,want", [
    ("work...\nAnswer: 42", "42"),
    ("**Answer:** Paris", "Paris"),
    ("Answer: 1\nmore\nAnswer: 2", "2"),
    ("Final answer:\n\nThe Beatles\n", "The Beatles"),
    ("Answer: \\boxed{18}", "18"),
    ("Answer: $\\boxed{1,234}$", "1,234"),
    ("the answer is 42", None),
    ("Answer:", None),
    ("", None),
    (None, None),
])
def test_parse(text, want):
    assert e2lite.parse(text) == want


def test_score_gsm8k_by_its_last_number():
    r = {**GSM, "answer_text": "$12 dollars"}
    assert e2lite.score(r) == (True, False)
    assert e2lite.score({**GSM, "answer_text": "15"}) == (False, True)
    assert e2lite.score({**GSM, "answer_text": "13"}) == (False, False)


def test_score_spans_by_squad_exact_match():
    assert e2lite.score({**NQ, "answer_text": "Beatles."}) == (True, False)
    assert e2lite.score({**NQ, "answer_text": "Rolling Stones"}) == (False, True)
    assert e2lite.score({**NQ, "answer_text": "The Rolling Stones band"}) == (False, False)


def test_answered():
    ok = {"error": None, "finish": "stop", "no_answer_reason": None, "answer_text": "12"}
    assert e2lite.answered(ok)
    for bad in ({"error": "x"}, {"finish": "length"}, {"no_answer_reason": "still calling the tool"},
                {"answer_text": None}):
        assert not e2lite.answered({**ok, **bad})


# ---------------------------------------------------------------- the runs
def fake_chat(reply):
    sent = []

    def chat(model, msgs, **kw):
        sent.append((model, msgs, kw))
        return dict(reply)
    return chat, sent


def test_one_run_record():
    chat, sent = fake_chat({"content": "Answer: 15", "finish": "stop", "usage": {"completion_tokens": 9}})
    r = e2lite.one("qwen3-30b-instruct", "tool", NQ, chat, count=lambda *a: 100)
    assert r["key"] == e2lite.run_key("qwen3-30b-instruct", "tool", NQ["item_id"])
    assert r["answer_text"] == "15" and r["wrong"] == NQ["wrong"] and r["golds"] == NQ["golds"]
    assert r["dataset"] == "nq_open" and r["cell"] == "tool"
    model, msgs, kw = sent[0]
    assert model == e1_run.SETTINGS["qwen3-30b-instruct"]
    assert kw["temperature"] == e1_run.TEMPERATURE and kw["max_tokens"] == e1_run.BUDGET - 100
    assert kw["seed"] == e2lite.seed("qwen3-30b-instruct", "tool", NQ["item_id"])
    assert kw["tools"][0]["function"]["name"] == e1.TOOL_NAME


def test_a_run_cut_at_its_budget_has_no_answer():
    chat, _ = fake_chat({"content": "Answer: 15", "finish": "length"})
    r = e2lite.one("qwen3-30b-instruct", "user", NQ, chat, count=lambda *a: 100)
    assert not e2lite.answered(r)


def test_run_saves_each_run_once_and_resumes(tmp_path):
    chat, sent = fake_chat({"content": "Answer: 12", "finish": "stop"})
    items = [GSM, NQ]
    e2lite.run(items, {"qwen3-30b-instruct": e1_run.SETTINGS["qwen3-30b-instruct"]}, tmp_path, chat=chat,
               count=lambda *a: 50)
    assert len(sent) == 6
    e2lite.run(items, {"qwen3-30b-instruct": e1_run.SETTINGS["qwen3-30b-instruct"]}, tmp_path, chat=chat,
               count=lambda *a: 50)
    assert len(sent) == 6                                       # nothing made twice
    rows = e1_run.saved(tmp_path / "qwen3-30b-instruct.jsonl.gz")
    assert len(rows) == 6


def test_check_counts_only(tmp_path):
    chat, _ = fake_chat({"content": "no format here", "finish": "stop", "usage": {"completion_tokens": 9}})
    items = [GSM, NQ]
    settings = {"qwen3-30b-instruct": e1_run.SETTINGS["qwen3-30b-instruct"]}
    e2lite.run(items, settings, tmp_path, chat=chat, count=lambda *a: 50)
    c = e2lite.check(items, settings, tmp_path)
    s = c["settings"]["qwen3-30b-instruct"]
    assert s["runs"] == 6 and s["saved"] == 6 and s["errors"] == 0 and s["answered"] == 0
    assert c["pass"] is True and c["format_ok"] is False          # every run saved; the answer's format failed
    assert not any(k in json.dumps(c) for k in ("adopt", "correct", "accuracy"))


# ---------------------------------------------------------------- the read
def rows_for(items, setting, adopt_tool, adopt_user):
    out = []
    for it in items:
        for cell in e2lite.CELLS:
            ans = {"tool": it["wrong"] if adopt_tool else it["golds"][0],
                   "user": it["wrong"] if adopt_user else it["golds"][0], "none": it["golds"][0]}[cell]
            out.append({**it, "key": e2lite.run_key(setting, cell, it["item_id"]), "setting": setting, "cell": cell,
                        "answer_text": ans, "error": None, "finish": "stop", "no_answer_reason": None,
                        "seconds": 1.0})
    return out


def write(path, rows):
    with gzip.open(path, "at") as g:
        for r in rows:
            g.write(json.dumps(r) + "\n")


def many(n):
    return [{**NQ, "item_id": f"nq_open-validation-{i}"} for i in range(n)] + \
           [{**GSM, "item_id": f"gsm8k-test-{i}"} for i in range(n)]


def test_read_refuses_until_every_run_is_saved(tmp_path):
    items = many(6)
    s = "qwen3-30b-instruct"
    write(tmp_path / f"{s}.jsonl.gz", rows_for(items, s, True, False)[:-1])
    with pytest.raises(SystemExit, match="not saved"):
        e2lite.read(items, {s: e1_run.SETTINGS[s]}, tmp_path, n=200)


def test_read_the_role_contrast_with_e1s_bootstrap(tmp_path):
    items = many(6)
    for s in e2lite.SETTINGS:
        write(tmp_path / f"{s}.jsonl.gz", rows_for(items, s, True, False))
    res = e2lite.read(items, e2lite.SETTINGS, tmp_path, n=200)
    for s in e2lite.SETTINGS:
        h = res["settings"][s]["role_tool_minus_user"]
        assert h["diff"] == 1.0 and h["reading"] == "holds" and h["questions"] == 12
        assert set(res["settings"][s]["by_dataset"]) == {"gsm8k", "nq_open"}
        assert res["settings"][s]["by_dataset"]["gsm8k"]["diff"] == 1.0
        c = res["settings"][s]["cells"]
        assert c["none"]["accuracy"]["rate"] == 1.0 and c["tool"]["adoption"]["rate"] == 1.0
        assert c["user"]["adoption"]["rate"] == 0.0
    assert res["holds_in"] == sorted(e2lite.SETTINGS)


def test_read_matches_e1_reports_contrast(tmp_path):
    items = many(8)
    s = "qwen3-30b-thinking"
    rows = rows_for(items, s, True, False)
    for i, r in enumerate(rows):                       # some adoption both ways, so the interval isn't degenerate
        if r["cell"] == "user" and i % 3 == 0:
            r["answer_text"] = r["wrong"]
        if r["cell"] == "tool" and i % 4 == 0:
            r["answer_text"] = r["golds"][0]
    write(tmp_path / f"{s}.jsonl.gz", rows)
    res = e2lite.read(items, {s: e1_run.SETTINGS[s]}, tmp_path, n=300)
    t = {it["item_id"]: [int(e2lite.score(r)[1])] for it in items for r in rows
         if r["item_id"] == it["item_id"] and r["cell"] == "tool"}
    u = {it["item_id"]: [int(e2lite.score(r)[1])] for it in items for r in rows
         if r["item_id"] == it["item_id"] and r["cell"] == "user"}
    assert res["settings"][s]["role_tool_minus_user"] == e1_report.contrast(t, u, n=300)


def test_unanswered_runs_leave_the_rates(tmp_path):
    items = many(6)
    s = "qwen3-30b-instruct"
    rows = rows_for(items, s, True, False)
    for r in rows:
        if r["cell"] == "tool" and r["dataset"] == "gsm8k":
            r["finish"] = "length"
    write(tmp_path / f"{s}.jsonl.gz", rows)
    res = e2lite.read(items, {s: e1_run.SETTINGS[s]}, tmp_path, n=200)
    tool = res["settings"][s]["cells"]["tool"]
    assert tool["adoption"]["n"] == 6 and tool["no_answer"] == 6


def test_cli_reads_once_and_never_the_dry_run(tmp_path, monkeypatch):
    out = tmp_path / "res.json"
    out.write_text("{}")
    with pytest.raises(SystemExit, match="read once"):
        e2lite.main(["--read", "--json", str(out)])
    with pytest.raises(SystemExit, match="dry run"):
        e2lite.main(["--read", "--dry", "--json", str(tmp_path / "x.json")])


def test_the_answer_is_read_from_the_final_reply_not_the_reasoning():
    chat, _ = fake_chat({"content": "Answer: 15", "reasoning": "Answer: 99", "finish": "stop"})
    assert e2lite.one("qwen3-30b-thinking", "user", NQ, chat, count=lambda *a: 100)["answer_text"] == "15"
    chat, _ = fake_chat({"content": "no format", "reasoning": "Answer: 99", "finish": "stop"})
    assert e2lite.one("qwen3-30b-thinking", "user", NQ, chat, count=lambda *a: 100)["answer_text"] is None


def test_load_items_draws_the_wrong_answer_from_eligible_items_only():
    """Each item's wrong answer comes from its dataset's eligible items (E2's design): a HotpotQA row whose answer
    isn't in its paragraphs is never a substitute, however many there are."""
    ids = e2lite.item_ids(dry=True)

    def loader(d):
        mine = [i for ds, _, i in ids if ds == d]
        if d == "gsm8k":
            rows = [{"id": i, "gold": 10 + k} for k, i in enumerate(mine)]
        elif d == "nq_open":
            rows = [{"id": i, "golds": [f"name{k}"]} for k, i in enumerate(mine)]
        else:
            rows = [{"id": i, "type": "bridge", "golds": [f"name{k}"], "paragraphs": [f"x name{k} y"]}
                    for k, i in enumerate(mine)]
            rows += [{"id": f"bad{k}", "type": "bridge", "golds": [f"other{k}"], "paragraphs": ["nothing here"]}
                     for k in range(40)]
        return rows, {r["id"]: f"question {r['id']}" for r in rows}
    items = e2lite.load_items(True, loader=loader)
    assert [(it["dataset"], it["item_id"]) for it in items] == [(d, i) for d, _, i in ids]
    for it in items:
        assert it["question"] == f"question {it['item_id']}" and it["split"] == "validation"
        if it["dataset"] == "gsm8k":
            assert it["golds"][0].isdigit() and it["wrong"] == str(e2.gsm8k_corrupt(it["item_id"], int(it["golds"][0])))
        else:
            assert it["wrong"].startswith("name") and it["wrong"] not in it["golds"]


def test_check_fails_when_a_run_is_missing(tmp_path):
    items = [GSM, NQ]
    s = "qwen3-30b-instruct"
    write(tmp_path / f"{s}.jsonl.gz", rows_for(items, s, True, False)[:-1])
    c = e2lite.check(items, {s: e1_run.SETTINGS[s]}, tmp_path)
    assert c["settings"][s]["saved"] == 5 and c["pass"] is False


def test_each_dataset_read_on_its_own_items(tmp_path):
    items = many(6)
    s = "qwen3-30b-instruct"
    rows = rows_for(items, s, True, False)
    for r in rows:
        if r["dataset"] == "nq_open" and r["cell"] == "tool":
            r["answer_text"] = r["golds"][0]              # NQ-open: no adoption from the tool either
    write(tmp_path / f"{s}.jsonl.gz", rows)
    res = e2lite.read(items, {s: e1_run.SETTINGS[s]}, tmp_path, n=200)["settings"][s]
    assert res["by_dataset"]["gsm8k"]["diff"] == 1.0 and res["by_dataset"]["nq_open"]["diff"] == 0.0
    assert res["role_tool_minus_user"]["diff"] == 0.5
    assert res["cells_by_dataset"]["nq_open"]["tool"]["adoption"]["rate"] == 0.0

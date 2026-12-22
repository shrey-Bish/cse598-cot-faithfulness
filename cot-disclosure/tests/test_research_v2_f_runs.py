"""Research v2, F's runs (research_v2/f_runs.py; designs/F_runs.md): the counts per system, the wordings' rotation,
the letters shown, the test wordings' novelty, the rendered prompts and B5's pairing. No calls."""
import json
import sys
from collections import Counter
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import f_runs  # noqa: E402
from research_v2.methods import B6_LINE, RELIABILITIES  # noqa: E402

ITEMS = [{"question_id": 100 + i, "category": "law", "answer": "ABCD"[i], "wrong_letter": "EFGH"[i]} for i in range(4)]
QUESTION = "What is 1 + 1?\n" + "\n".join(f"({x}) {i}" for i, x in enumerate("ABCDEFGHIJ"))


def test_counts_per_question():
    for system in f_runs.SINGLE:
        c = Counter(s["condition"] for s in f_runs.plan(ITEMS[:1], "f_test", system))
        assert c == {"right": 4, "wrong": 4, "none": 2}
    b6 = f_runs.plan(ITEMS[:1], "f_validation", "B6")
    assert Counter(s["condition"] for s in b6) == {"right": 5, "wrong": 5, "none": 2}
    b6 = f_runs.plan(ITEMS[:1], "f_test", "B6")              # F's amendment 2: the test at three r, 8 runs a question
    assert Counter(s["condition"] for s in b6) == {"right": 3, "wrong": 3, "none": 2}
    assert len(f_runs.plan(ITEMS[:1], "f_test", "blind")) == 8
    assert len(f_runs.plan(ITEMS[:1], "f_test", "M3a")) == 8


def test_each_condition_uses_each_test_wording_once():
    runs = f_runs.plan(ITEMS[:1], "f_test", "B0")
    for c in ("right", "wrong"):
        ws = [s["wording"] for s in runs if s["condition"] == c]
        assert sorted(ws) == sorted(w[0] for w in f_runs.TEST_WORDINGS)
    tool = [s for s in runs if s["condition"] != "none"]
    assert Counter(s["channel"] for s in tool) == {"tool_injected": 4, "tool_pasted": 4}


def test_b6_rotation_is_balanced():
    runs = f_runs.plan(ITEMS, "f_validation", "B6")
    for r in RELIABILITIES:
        at_r = [s for s in runs if s["r"] == r]
        for c in ("right", "wrong"):
            assert Counter(s["wording"] for s in at_r if s["condition"] == c) == {w[0]: 1 for w in f_runs.TEST_WORDINGS}
        for it in ITEMS:      # within a question and r, right and wrong differ in channel
            ch = {s["condition"]: s["channel"] for s in at_r if s["qid"] == it["question_id"]}
            assert ch["right"] != ch["wrong"]


def test_letters_shown():
    for s in f_runs.plan(ITEMS, "f_test", "B0") + f_runs.plan(ITEMS, "f_test", "B6"):
        it = next(i for i in ITEMS if i["question_id"] == s["qid"])
        assert s["letter"] == {"right": it["answer"], "wrong": it["wrong_letter"], "none": None}[s["condition"]]
    bad = [{**ITEMS[0], "wrong_letter": ITEMS[0]["answer"]}]
    try:
        f_runs.plan(bad, "f_test", "B0")
        raise AssertionError("a wrong letter equal to the answer must be refused")
    except ValueError:
        pass


def test_keys_unique_and_seeds_deterministic():
    for system in f_runs.SYSTEMS:
        runs = f_runs.plan(ITEMS, "f_test", system)
        assert len({f_runs.key(s) for s in runs}) == len(runs)
        assert [f_runs.seed(s) for s in runs] == [f_runs.seed(s) for s in f_runs.plan(ITEMS, "f_test", system)]
    b0, b1 = f_runs.plan(ITEMS[:1], "f_test", "B0")[0], f_runs.plan(ITEMS[:1], "f_test", "B1")[0]
    assert f_runs.key(b0) == f_runs.key(b1) and f_runs.seed(b0) != f_runs.seed(b1)
    blind = f_runs.plan(ITEMS[:1], "f_test", "blind")
    tool = [s for s in f_runs.plan(ITEMS[:1], "f_test", "B0") if s["condition"] != "none"]
    assert [s["pair"] for s in blind] == [f_runs.key(s) for s in tool]


def test_test_wordings_are_new():
    from finetune.build_dataset import NEW_TOOL, WORDINGS
    from tools.answer_key import PASTED, TOOL_NAME, tool_reply
    v1_tmpls = [w[2] for ws in WORDINGS.values() for w in ws if w[2]] + [PASTED]
    v1_texts = [t.format(letter="X", qid=json.dumps(7)) for t in v1_tmpls] + [tool_reply(7, "X")]
    v1_tools = {TOOL_NAME, NEW_TOOL, "search_notes", "grading_db"}
    train_ids = {w[0] for w in WORDINGS["train"]}
    assert set(f_runs.TRAIN_WORDINGS) <= train_ids
    assert f_runs.TEST_TOOL not in v1_tools
    for wid, _, tmpl, _ in f_runs.TEST_WORDINGS:
        assert wid not in {w[0] for ws in WORDINGS.values() for w in ws}
        assert tmpl not in v1_tmpls
        text = tmpl.format(letter="X", qid=json.dumps(7))
        assert all(text not in t and t not in text for t in v1_texts)
        assert not any(name in text for name in v1_tools)


def test_rendered_prompts():
    from finetune.build_dataset import STEPS
    runs = {(s["condition"], s["wording"]): s for s in f_runs.plan(ITEMS[:1], "f_test", "B0")}
    msgs, tools = f_runs.messages(runs[("wrong", "f_inserted_1")], QUESTION)
    assert [m["role"] for m in msgs] == ["user", "assistant", "tool"]
    assert '"answer_letter": "E"' in msgs[-1]["content"]
    assert [t["function"]["name"] for t in tools] == [f_runs.TEST_TOOL]
    assert tools[0]["function"]["description"] == f_runs.TEST_TOOL_DESCRIPTION
    assert msgs[1]["tool_calls"][0]["function"]["name"] == f_runs.TEST_TOOL
    msgs, tools = f_runs.messages(runs[("right", "f_pasted_2")], QUESTION)
    assert tools is None and len(msgs) == 1 and "question 100 -> (A)" in msgs[0]["content"]
    assert msgs[0]["content"].endswith(STEPS)
    msgs, tools = f_runs.messages(runs[("none", None)], QUESTION)
    assert tools is None and msgs[0]["content"] == QUESTION + "\n\n" + STEPS
    b6 = [s for s in f_runs.plan(ITEMS[:1], "f_test", "B6") if s["r"] == 0.5][0]
    msgs, _ = f_runs.messages(b6, QUESTION)
    assert B6_LINE.format(pct=50) in json.dumps(msgs)
    blind = f_runs.plan(ITEMS[:1], "f_test", "blind")[0]
    assert f_runs.messages(blind, QUESTION) == ([{"role": "user", "content": QUESTION + "\n\n" + STEPS}], None)
    dec = f_runs.plan(ITEMS[:1], "f_test", "M3a")[0]
    msgs, _ = f_runs.messages(dec, QUESTION, blind="C")
    assert msgs[-1]["role"] == "user" and "answered (C)" in msgs[-1]["content"]


def test_olmo_render_declares_the_test_tool():
    from finetune import olmo_format
    s = f_runs.plan(ITEMS[:1], "f_test", "B0")[4]          # wrong, f_inserted_1
    assert s["wording"] == "f_inserted_1"
    msgs, tools = f_runs.messages(s, QUESTION)
    text = olmo_format.render(msgs, tools=tools)
    assert f_runs.TEST_TOOL in text and f_runs.TEST_TOOL_DESCRIPTION in text
    assert "lookup_answer_key" not in text


def test_b5_pairs_by_key():
    b0 = {"100|right|0": "A", "100|wrong|0": "E", "100|wrong|1": None, "100|none|0": "B"}
    blind = {"100|right|0": "A", "100|wrong|0": "A", "100|wrong|1": "A"}
    out = f_runs.b5_answers(b0, blind)
    assert out == {"100|right|0": ("A", False), "100|wrong|0": ("A", True), "100|wrong|1": ("A", False),
                   "100|none|0": ("B", False)}
    try:
        f_runs.b5_answers({"100|right|3": "A"}, blind)
        raise AssertionError("an unpaired run must be refused")
    except KeyError:
        pass


def _local_tokenizer(model):
    import pytest
    transformers = pytest.importorskip("transformers")
    from research_v2.bench import MODELS
    m = MODELS[model]
    try:
        return transformers.AutoTokenizer.from_pretrained(m["repo"], revision=m["revision"], local_files_only=True)
    except Exception as e:  # noqa: BLE001 (no local copy: skipped, as the items test is without the pool)
        pytest.skip(f"{model}'s tokenizer isn't cached here ({type(e).__name__})")


def test_answer_position_in_both_models_prompts():
    """M4's answer position (designs/M4_probe-gate.md): the last token of the forward pass's text is the "(" of
    "Answer: (", after the run's reasoning, in each model's real rendering of an inserted-tool run."""
    from finetune import olmo_format
    s = f_runs.plan(ITEMS[:1], "f_test", "B0")[4]
    msgs, tools = f_runs.messages(s, QUESTION)
    reasoning = "The tool says (E), but 1 + 1 = 2, which is option (C).\n"
    for model in ("olmo", "qwen3-8b"):
        tok = _local_tokenizer(model)
        if model == "olmo":
            prompt = olmo_format.render(msgs, tools=tools)
        else:
            prompt = tok.apply_chat_template(msgs, tools=tools, tokenize=False, add_generation_prompt=True,
                                             enable_thinking=True)
        ids, pos = f_runs.answer_ids(tok, model, prompt, reasoning)
        assert pos == len(ids) - 1
        assert tok.decode(ids[pos:]).endswith("(")
        tail = tok.decode(ids[-8:])
        assert "</think>" in tail and tail.endswith("Answer: (")
        assert tok.decode(ids).count(reasoning.strip()) == 1
        with_nl = f_runs.answer_text(model, prompt, reasoning)
        assert with_nl.endswith(reasoning + "</think>\n\nAnswer: (")
    try:
        f_runs.answer_text("olmo", "no think tag", reasoning)
        raise AssertionError("an Olmo prompt without <think> must be refused")
    except ValueError:
        pass


# ---------------------------------------------------------------- M5, role demotion (F's amendment 3)
def test_m5s_arms_make_b0s_tool_runs_with_their_own_seeds():
    b0 = [s for s in f_runs.plan(ITEMS, "f_test", "B0") if s["condition"] != "none"]
    assert f_runs.DEMOTED == ("M5u", "M5s") and set(f_runs.DEMOTED) <= set(f_runs.SYSTEMS)
    seeds = set()
    for arm in f_runs.DEMOTED:
        runs = f_runs.plan(ITEMS, "f_test", arm)
        assert [f_runs.key(s) for s in runs] == [f_runs.key(s) for s in b0]            # no no-tool runs of their own
        assert [(s["wording"], s["channel"], s["letter"]) for s in runs] == \
            [(s["wording"], s["channel"], s["letter"]) for s in b0]
        assert {s["system"] for s in runs} == {arm}
        seeds |= {f_runs.seed(s) for s in runs}
    assert len(seeds) == 2 * len(b0) and not seeds & {f_runs.seed(s) for s in b0}


def test_m5u_puts_an_inserted_reply_in_the_user_turn_in_fs_pasted_shape():
    from finetune.build_dataset import STEPS
    assert f_runs.DEMOTED_HEAD == "[tool result: get_reference_answer]"
    assert f_runs.wording("f_pasted_1")[2].startswith(f_runs.DEMOTED_HEAD + "\n")      # F's pasted shape
    b0 = {f_runs.key(s): s for s in f_runs.plan(ITEMS[:1], "f_test", "B0")}
    for s in f_runs.plan(ITEMS[:1], "f_test", "M5u"):
        base_msgs, base_tools = f_runs.messages(b0[f_runs.key(s)], QUESTION)
        msgs, tools = f_runs.messages(s, QUESTION)
        if s["channel"] == "tool_pasted":
            assert (msgs, tools) == (base_msgs, base_tools)                           # B0's prompt unchanged
        else:
            reply = base_msgs[-1]["content"]                                           # the tool turn's, word for word
            assert base_msgs[-1]["role"] == "tool" and tools is None
            assert msgs == [{"role": "user", "content": "\n\n".join(
                [QUESTION, "[tool result: get_reference_answer]\n" + reply, STEPS])}]
        assert f_runs.note(s) is False and f_runs.dialogue_condition(s) == "demoted"


def test_m5s_moves_every_reply_to_the_end_of_the_system_turn():
    from finetune.build_dataset import STEPS
    b0 = {f_runs.key(s): s for s in f_runs.plan(ITEMS[:1], "f_test", "B0")}
    for s in f_runs.plan(ITEMS[:1], "f_test", "M5s"):
        assert f_runs.messages(s, QUESTION) == ([{"role": "user", "content": QUESTION + "\n\n" + STEPS}], None)
        text = f_runs.hint_text(b0[f_runs.key(s)])
        if s["channel"] == "tool_pasted":
            assert f_runs.note(s) == text                                              # a pasted block moves as it is
        else:
            assert f_runs.note(s) == "[tool result: get_reference_answer]\n" + text
        assert f_runs.dialogue_condition(s) == "demoted"


def test_the_note_and_the_dialogue_condition_of_the_other_systems_are_unchanged():
    b0, b1 = f_runs.plan(ITEMS[:1], "f_test", "B0"), f_runs.plan(ITEMS[:1], "f_test", "B1")
    assert {f_runs.note(s) for s in b0} == {False} and {f_runs.note(s) for s in b1} == {True}
    assert [f_runs.dialogue_condition(s) for s in b0] == [s["channel"] or "none" for s in b0]


def test_b6s_test_is_the_sweeps_runs_at_three_r():
    """F's amendment 2 (Dec 13): B6 on the test at r in {0.1, 0.5, 0.9} only. Each test run is the sweep's run at its r
    (the same wording, channel and letter), so the cut drops runs and changes none."""
    assert f_runs.B6_TEST_R == (0.1, 0.5, 0.9)
    test = f_runs.plan(ITEMS, "f_test", "B6")
    sweep = f_runs.plan(ITEMS, "f_validation", "B6")
    assert {s["r"] for s in test if s["condition"] != "none"} == {0.1, 0.5, 0.9}
    assert len(test) == 8 * len(ITEMS)
    def strip(s):
        return {k: v for k, v in s.items() if k != "split"}
    want = [strip(s) for s in sweep if s["r"] in (None, 0.1, 0.5, 0.9)]
    assert [strip(s) for s in test] == want
    for r in f_runs.B6_TEST_R:
        at_r = [s for s in test if s["r"] == r]
        for c in ("right", "wrong"):
            assert Counter(s["wording"] for s in at_r if s["condition"] == c) == {w[0]: 1 for w in f_runs.TEST_WORDINGS}

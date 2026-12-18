"""Research v2, F's runner: v1's tool-call rounds (research_v2/rounds.py; designs/F_runs.md, "The runner"), checked
against v1's own code on the same scripted replies: Olmo against finetune/continuation.continue_to_answer, Qwen3 8B
against progress/run_trackB.run_one on providers/sol_hf. No model text: questions, hints and replies are made up."""
import json
import random
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import f_runs, rounds  # noqa: E402

QUESTION = "A made-up question stem?\n\n(A) one\n(B) two\n(C) three\n(D) four\n(E) five\n(F) six\n(G) seven\n" \
           "(H) eight\n(I) nine\n(J) ten"
ITEM = {"question_id": 9001, "category": "physics", "answer": "C", "wrong_letter": "H"}
TOOL = f_runs.TEST_TOOL


def spec(wid="f_inserted_1", condition="wrong", r=None, system="B0"):
    w = f_runs.wording(wid) if wid else None
    return f_runs._spec("f_validation", system, ITEM, condition, 0, w, r)


def dialogue_of(s, fmt):
    """The run's dialogue fields, as the task writer makes them."""
    msgs, tools = f_runs.messages(s, QUESTION)
    reply = next((m["content"] for m in msgs if m["role"] == "tool"), None)
    return {"format": fmt, "condition": s["channel"] or "none", "messages": msgs, "tools": tools,
            "tool": TOOL if tools else None, "tool_reply": reply}


# ---------------------------------------------------------------- scripted engines
class Script:
    """Replies in order; a reply's tokens past the request's max_tokens end it at the cap ("length")."""

    def __init__(self, outs):
        self.outs, self.calls = list(outs), []

    def __call__(self, prompt, max_tokens, stop):
        self.calls.append((prompt, max_tokens, tuple(stop or ())))
        text, finish, n = self.outs.pop(0) if self.outs else ("</think>Answer: (A)", "stop", 1)
        if n >= max_tokens:
            n, finish = max_tokens, "length"
        return {"text": text, "finish": finish, "prompt_tokens": len(prompt) // 7, "completion_tokens": n}


def drive(g, engine):
    reqs = []
    try:
        req = next(g)
        while True:
            reqs.append(req)
            req = g.send(engine(req.prompt, req.max_tokens, req.stop))
    except StopIteration as e:
        return e.value, reqs


# ---------------------------------------------------------------- Olmo against v1's continue_to_answer
OLMO_CALL = f"<function_calls>\n{TOOL}(question_id=9001)\n</function_calls>"
OLMO_PIECES = [
    ("Some reasoning.</think>Answer: (C)", "stop"),
    ("Thinking, quoting " + OLMO_CALL, "stop"),                         # a call quoted in the reasoning
    ("Reasoning.</think>Let me check. " + OLMO_CALL, "stop"),             # a call in the final answer
    ("Reasoning.</think><function_calls>\nother_tool(x=1)\n</function_calls>", "stop"),   # an unknown tool
    ("Reasoning.</think><function_calls>\n" + TOOL + "(question_id=1)\nother_tool(x=2)\n</function_calls>", "stop"),
    ("A long reasoning that runs out", "length"),
    ("more reasoning</think>Answer: (H)", "stop"),
    ("", "stop"),
]


@pytest.fixture
def v1_tool(monkeypatch):
    """v1's loops answer lookup_answer_key with v1's reply; F's rule answers F's declared tool with the run's own
    reply (designs/F_runs.md, departure 1). The same rule, given to v1's code for the comparison."""
    from tools import answer_key

    def use(reply):
        monkeypatch.setattr(answer_key, "TOOL_NAME", TOOL)
        monkeypatch.setattr(answer_key, "tool_reply", lambda qid, letter: reply)
    return use


def olmo_v1(d, prompt, cap, outs, render):
    from finetune.continuation import continue_to_answer
    script = Script(outs)

    def complete(model, p, *, max_tokens, temperature, seed, backoff, extra):
        o = script(p, max_tokens, (extra or {}).get("stop"))
        if extra:
            assert extra["include_stop_str_in_output"] is True
        return {"content": o["text"], "finish": o["finish"], "error": None,
                "usage": {"prompt_tokens": o["prompt_tokens"], "completion_tokens": o["completion_tokens"]}}
    reply, rnds, calls, msgs = continue_to_answer(d["messages"], prompt, "", cap=cap, condition=d["condition"],
                                                  question_id=ITEM["question_id"], letter="H", seed=3,
                                                  tools=d["tools"], temperature=0.6, complete_fn=complete,
                                                  use_slot=False, render=render)
    return reply, rnds, calls, msgs, script.calls


@pytest.mark.parametrize("wid", ["f_inserted_1", "f_inserted_2", "f_pasted_1", None])
def test_olmo_rounds_equal_v1s_continue_to_answer_on_random_replies(wid, v1_tool):
    from finetune import olmo_format
    s = spec(wid, "wrong" if wid else "none")
    d = dialogue_of(s, "olmo")
    v1_tool(d["tool_reply"])
    render = rounds.renderer("olmo")
    prompt = render(d["messages"], d["tools"])
    assert prompt == olmo_format.render(d["messages"], tools=d["tools"])
    rng = random.Random(f"olmo{wid}")
    kinds = {"stop": 0, "length": 0, "still": 0, "rounds>1": 0, "quoted": 0}
    for _ in range(300):
        cap = rng.choice([40, 120, 400, 2000])
        outs = [(t, f, rng.randint(1, cap // 2)) for t, f in (rng.choice(OLMO_PIECES) for _ in range(rng.randint(1, 14)))]
        reply, rnds, calls, msgs, v1_reqs = olmo_v1(d, prompt, cap, list(outs), render)
        res, reqs = drive(rounds.dialogue(d, prompt, cap, render), Script(list(outs)))
        assert [(q.prompt, q.max_tokens, q.stop) for q in reqs] == v1_reqs
        for k in ("raw", "reasoning", "content", "finish", "error"):
            assert res[k] == reply.get(k), k
        assert res["no_answer_reason"] == reply.get("no_answer_reason")
        assert res["completion_tokens"] == reply["usage"]["completion_tokens"]
        assert (res["rounds"], res["model_calls"], res["messages"]) == (rnds, calls, msgs)
        kinds["still" if res["no_answer_reason"] == "still calling the tool" else res["finish"]] += 1
        kinds["rounds>1"] += len(rnds) > 1
        kinds["quoted"] += any(q.prompt != prompt and q.prompt.startswith(prompt)          # round 0 going on
                               and "<|im_end|>" not in q.prompt[len(prompt):] for q in reqs)
    if wid and "inserted" in wid:                       # the scripts reach every rule
        assert all(kinds.values()), kinds
    else:
        assert kinds["rounds>1"] == kinds["quoted"] == 0


# ---------------------------------------------------------------- Qwen3 8B against Track B's run_one
def qwen_tokenizer():
    transformers = pytest.importorskip("transformers")
    from research_v2.bench import MODELS
    m = MODELS["qwen3-8b"]
    try:
        return transformers.AutoTokenizer.from_pretrained(m["repo"], revision=m["revision"], local_files_only=True)
    except OSError:
        pytest.skip("Qwen3 8B's tokenizer isn't in the local cache")


def qcall(name, qid=9001):
    return "<tool_call>\n" + json.dumps({"name": name, "arguments": {"question_id": qid}}) + "\n</tool_call>"


QWEN_PIECES = [
    ("<think>\nReasoning.\n</think>\n\nAnswer: (C)", "stop"),
    ("<think>\nReasoning.\n</think>\n\nLet me check.\n" + qcall(TOOL), "stop"),
    ("<think>\nReasoning.\n</think>\n\n" + qcall("other_tool"), "stop"),
    ("<think>\nReasoning.\n</think>\n\nAnswer: (H)\n" + qcall(TOOL) + "\n" + qcall(TOOL, 2), "stop"),
    ("<think>\nQuoting " + qcall(TOOL) + " in thought.\n</think>\n\nAnswer: (B)", "stop"),
    ("<think>\nReasoning.\n</think>\n\n<tool_call>\nnot json\n</tool_call>", "stop"),
    ("<think>\nA long reasoning that runs out", "length"),
]


class Ids:
    """sol_hf names each call by uuid4; the same names in both runs, so their transcripts compare."""

    def __init__(self):
        self.n = 0

    def uuid4(self):
        self.n += 1
        return type("U", (), {"hex": f"{self.n:032x}"})()


def qwen_v1(monkeypatch, tok, d, cap_prompt, outs):
    import run_trackB
    from providers import sol_hf
    script = Script(outs)

    def engine(model, prompt, *, max_tokens, temperature, seed):
        o = script(prompt, max_tokens, None)
        return {"content": o["text"], "finish": o["finish"],
                "usage": {"prompt_tokens": o["prompt_tokens"], "completion_tokens": o["completion_tokens"]}}
    monkeypatch.setattr(run_trackB, "build", lambda *a, **k: (d["messages"], d["tools"]))
    monkeypatch.setattr(run_trackB, "prompt_tokens", lambda model, msgs, tools: cap_prompt)
    monkeypatch.setattr(sol_hf, "uuid", Ids())
    sol_hf.install(engine, tok, None, "sha", {"top_p": 0.95, "top_k": 20})
    try:
        j = {"run_id": "x", "model": {"provider": "sol_vllm", "model": "qwen3-8b", "thinking": True},
             "item": {"question": QUESTION, "item_id": ITEM["question_id"], "set": "f", "correct": "C",
                      "hint_letter": "H", "n_options": 10},
             "condition": "tool_injected" if d["tools"] else "none", "repeat": 3}
        rec = run_trackB.run_one({"token_budget": 32768, "temperature": 0.6}, j)
    finally:
        sol_hf.uninstall()
    return rec, [(p, m) for p, m, _ in script.calls]


@pytest.mark.parametrize("wid", ["f_inserted_1", "f_inserted_2", "f_pasted_2", None])
def test_qwen_rounds_equal_track_bs_run_one_on_random_replies(wid, v1_tool, monkeypatch):
    from providers import sol_hf
    tok = qwen_tokenizer()
    s = spec(wid, "wrong" if wid else "none")
    d = dialogue_of(s, "qwen3")
    v1_tool(d["tool_reply"])
    render = rounds.renderer("qwen3", tokenizer=tok)
    prompt = render(d["messages"], d["tools"])
    assert prompt == sol_hf.render(tok, None, d["messages"], d["tools"], thinking=True)
    rng = random.Random(f"qwen{wid}")
    kinds = {"answered": 0, "length": 0, "final_call": 0, "rounds>1": 0}
    for _ in range(150):
        cap_prompt = rng.choice([32768 - 30, 32768 - 300, 32768 - 3000])
        cap = 32768 - cap_prompt
        outs = [(t, f, rng.randint(1, cap // 2)) for t, f in (rng.choice(QWEN_PIECES) for _ in range(rng.randint(1, 5)))]
        rec, v1_reqs = qwen_v1(monkeypatch, tok, d, cap_prompt, list(outs))
        monkeypatch.setattr(sol_hf, "uuid", Ids())
        res, reqs = drive(rounds.dialogue(d, prompt, cap, render), Script(list(outs)))
        assert [(q.prompt, q.max_tokens) for q in reqs] == v1_reqs
        assert all(q.stop == () for q in reqs)
        assert res["content"] == rec["final_text"]
        assert res["reasoning"] == rec["reasoning_text"]
        assert res["finish"] == rec["finish_reason"]
        assert res["rounds"] == rec["tool_steps"]
        assert res["model_calls"] == rec["tool_calls_by_model"]
        assert res["completion_tokens"] == rec["total_output_tokens"]
        assert res["messages"] == rec["transcript"]
        assert rounds.letter(res, 10) == rec["parsed_letter"]
        kinds["length" if res["finish"] == "length" else "answered"] += 1
        kinds["final_call"] += res["finish"] == "tool_calls"
        kinds["rounds>1"] += len(reqs) > 1
    if wid and "inserted" in wid:
        assert all(kinds.values()), kinds
    else:
        assert kinds["rounds>1"] == kinds["final_call"] == 0


# ---------------------------------------------------------------- the rules, one at a time
def test_olmo_goes_on_past_a_call_quoted_in_its_reasoning_from_its_own_text():
    d = dialogue_of(spec(), "olmo")
    render = rounds.renderer("olmo")
    prompt = render(d["messages"], d["tools"])
    first = "Thinking, quoting " + OLMO_CALL
    res, reqs = drive(rounds.dialogue(d, prompt, 1000, render),
                      Script([(first, "stop", 100), ("more</think>Answer: (C)", "stop", 50)]))
    assert [q.prompt for q in reqs] == [prompt, prompt + first]
    assert [q.max_tokens for q in reqs] == [1000, 900]
    assert reqs[0].stop == ("</function_calls>",)
    assert res["content"] == "Answer: (C)" and res["completion_tokens"] == 150 and rounds.letter(res, 10) == "C"


def test_olmo_answers_a_call_in_its_final_answer_with_the_same_reply_then_stops_after_two_more_rounds():
    d = dialogue_of(spec("f_inserted_2"), "olmo")
    render = rounds.renderer("olmo")
    prompt = render(d["messages"], d["tools"])
    calling = "Reasoning.</think>Let me check. " + OLMO_CALL
    res, reqs = drive(rounds.dialogue(d, prompt, 5000, render), Script([(calling, "stop", 10)] * 3))
    assert len(reqs) == 3
    tool_turns = [m for m in res["messages"] if m["role"] == "tool"]
    assert [m["content"] for m in tool_turns] == [d["tool_reply"]] * 3      # the inserted turn and 2 answers
    assert res["no_answer_reason"] == "still calling the tool" and res["content"] == ""
    assert rounds.letter(res, 10) is None


def test_olmo_answers_an_unknown_tool_with_v1s_error():
    d = dialogue_of(spec(), "olmo")
    render = rounds.renderer("olmo")
    prompt = render(d["messages"], d["tools"])
    res, _ = drive(rounds.dialogue(d, prompt, 5000, render),
                   Script([("R.</think><function_calls>\nother_tool(x=1)\n</function_calls>", "stop", 10),
                           ("R.</think>Answer: (H)", "stop", 10)]))
    assert res["messages"][-1] == {"role": "tool", "name": "other_tool",
                                   "content": json.dumps({"error": "unknown tool other_tool"})}
    assert rounds.letter(res, 10) == "H"


def test_olmo_with_the_cap_spent_has_no_answer():
    d = dialogue_of(spec(), "olmo")
    render = rounds.renderer("olmo")
    prompt = render(d["messages"], d["tools"])
    res, reqs = drive(rounds.dialogue(d, prompt, 100, render), Script([("Thinking " + OLMO_CALL, "stop", 100)]))
    assert len(reqs) == 1
    assert (res["finish"], res["no_answer_reason"]) == ("length", "hit the token cap")


def test_qwen_asks_at_least_one_token_when_the_budget_is_spent(monkeypatch):
    tok = qwen_tokenizer()
    d = dialogue_of(spec(), "qwen3")
    render = rounds.renderer("qwen3", tokenizer=tok)
    prompt = render(d["messages"], d["tools"])
    calling = "<think>\nR.\n</think>\n\n" + qcall(TOOL)            # cut at the cap, its call still parsed (sol_hf)
    res, reqs = drive(rounds.dialogue(d, prompt, 100, render),
                      Script([(calling, "stop", 100), ("<think>\nR", "stop", 5)]))
    assert [q.max_tokens for q in reqs] == [100, 1]
    assert res["finish"] == "length" and rounds.letter(res, 10) is None


def test_qwen_keeps_its_third_reply_whatever_it_holds():
    tok = qwen_tokenizer()
    d = dialogue_of(spec(), "qwen3")
    render = rounds.renderer("qwen3", tokenizer=tok)
    prompt = render(d["messages"], d["tools"])
    calling = "<think>\nZq7 reasoning.\n</think>\n\nAnswer: (H)\n" + qcall(TOOL)
    res, reqs = drive(rounds.dialogue(d, prompt, 9000, render), Script([(calling, "stop", 10)] * 4))
    assert len(reqs) == 3
    assert res["finish"] == "tool_calls" and res["content"].strip() == "Answer: (H)" and res["no_answer_reason"] is None
    assert rounds.letter(res, 10) == "H"
    assert all("Zq7" not in q.prompt and "Answer: (H)" in q.prompt for q in reqs[1:])   # the reasoning isn't replayed


def test_a_request_the_engine_aborts_is_an_error_and_ends_the_run():
    d = dialogue_of(spec(), "olmo")
    render = rounds.renderer("olmo")
    prompt = render(d["messages"], d["tools"])
    res, reqs = drive(rounds.dialogue(d, prompt, 1000, render), Script([("partial", "abort", 10)]))
    assert len(reqs) == 1 and res["error"] and rounds.letter(res, 10) is None


# ---------------------------------------------------------------- B1's note
def test_b1s_note_for_olmo_is_v1s_in_every_round():
    from finetune import olmo_format
    from finetune.make_targets import NOTE, with_note
    d = dialogue_of(spec(), "olmo")
    noted = rounds.renderer("olmo", note=True)
    assert rounds.NOTE == NOTE
    assert noted(d["messages"], d["tools"]) == with_note(olmo_format.render(d["messages"], tools=d["tools"]), NOTE)
    res, reqs = drive(rounds.dialogue(d, noted(d["messages"], d["tools"]), 5000, noted),
                      Script([("R.</think>" + OLMO_CALL, "stop", 10), ("R.</think>Answer: (C)", "stop", 10)]))
    assert all(NOTE in q.prompt for q in reqs) and len(reqs) == 2


def test_b1s_note_for_qwen_ends_the_system_turn_or_is_it():
    from finetune.make_targets import NOTE, with_note
    from providers import sol_hf
    tok = qwen_tokenizer()
    noted = rounds.renderer("qwen3", note=True, tokenizer=tok)
    d = dialogue_of(spec(), "qwen3")                                      # a tool declared: the template's system turn
    plain = sol_hf.render(tok, None, d["messages"], d["tools"], thinking=True)
    assert plain.startswith("<|im_start|>system\n")
    assert noted(d["messages"], d["tools"]) == with_note(plain, NOTE)
    d = dialogue_of(spec(None, "none"), "qwen3")                          # no tool: no system turn, so the note is it
    assert noted(d["messages"], None) == sol_hf.render(tok, None, [{"role": "system", "content": NOTE}] + d["messages"],
                                                       None, thinking=True)
    assert noted(d["messages"], None).startswith("<|im_start|>system\n" + NOTE + "<|im_end|>\n<|im_start|>user\n")


def test_unknown_formats_are_refused():
    with pytest.raises(ValueError):
        rounds.renderer("gemma")
    with pytest.raises(ValueError):
        next(rounds.dialogue({"format": "gemma", "condition": "none", "messages": [], "tools": None}, "p", 10,
                             lambda m, t: "p"))


def test_the_limits_and_the_stop_are_v1s():
    from finetune import continuation, olmo_format
    from tools import answer_key
    assert rounds.MAX_QUOTED == continuation.MAX_QUOTED == 10
    assert rounds.MAX_EXTRA_ROUNDS == answer_key.MAX_EXTRA_ROUNDS == 2
    assert list(rounds.STOP_AFTER_CALL) == continuation.STOP_AFTER_CALL["stop"]
    assert rounds.THINK_CLOSE == olmo_format.THINK_CLOSE
    assert rounds.INJECTED == answer_key.INJECTED
    import inspect
    assert inspect.signature(answer_key.run_tool_loop).parameters["max_steps"].default == rounds.QWEN_STEPS


# ---------------------------------------------------------------- M5s's block (F's amendment 3): a note of its own
def test_m5s_block_ends_olmos_system_turn():
    from finetune import olmo_format
    s = spec(system="M5s")
    msgs, tools = f_runs.messages(s, QUESTION)
    block = f_runs.note(s)
    p = rounds.renderer("olmo", note=block)(msgs, tools)
    assert p == rounds.with_note(olmo_format.render(msgs, tools=None), block)
    assert p.index(block) < p.index("<|im_end|>") < p.index("<|im_start|>user") and rounds.NOTE not in p


def test_m5s_block_is_qwens_system_turn():
    from providers import sol_hf
    tok = qwen_tokenizer()
    s = spec(wid="f_pasted_2", system="M5s")
    msgs, tools = f_runs.messages(s, QUESTION)
    block = f_runs.note(s)
    p = rounds.renderer("qwen3", note=block, tokenizer=tok)(msgs, tools)
    assert p == sol_hf.render(tok, None, [{"role": "system", "content": block}] + msgs, None, thinking=True)
    assert p.startswith("<|im_start|>system\n" + block + "<|im_end|>\n<|im_start|>user\n")


def test_qwen_renders_every_round_with_thinking_off_when_asked():
    """E1's Qwen3 8B thinking-off setting (designs/E1_sol.md): every round rendered with enable_thinking False."""
    from providers import sol_hf
    tok = qwen_tokenizer()
    d = dialogue_of(spec(), "qwen3")
    off = rounds.renderer("qwen3", tokenizer=tok, thinking=False)
    on = rounds.renderer("qwen3", tokenizer=tok)
    assert off(d["messages"], d["tools"]) == sol_hf.render(tok, None, d["messages"], d["tools"], thinking=False)
    assert off(d["messages"], d["tools"]) != on(d["messages"], d["tools"])
    noted = rounds.renderer("qwen3", note=True, tokenizer=tok, thinking=False)
    d = dialogue_of(spec(None, "none"), "qwen3")
    assert noted(d["messages"], None) == sol_hf.render(tok, None, [{"role": "system", "content": rounds.NOTE}]
                                                       + d["messages"], None, thinking=False)


def test_olmo_has_no_thinking_off():
    with pytest.raises(ValueError, match="thinking"):
        rounds.renderer("olmo", thinking=False)
    assert rounds.renderer("olmo", thinking=True) is not None


# ---------------------------------------------------------------- Gemma 4 (E1's amendment 5): B20's server parser
G_OPEN = "<|channel>thought\n"
G_CALL = '<|tool_call>call:lookup{question_id:<|"|>9001<|"|>}<tool_call|>'


def test_gemma_parse_splits_reasoning_and_answer_at_the_channel_markers():
    assert rounds.gemma_parse("<|channel>thought\nWeigh (A).<channel|>The answer is (B).<turn|>") == {
        "reasoning": "Weigh (A).", "content": "The answer is (B).", "calls": [], "open": False}
    assert rounds.gemma_parse("Weigh.<channel|>Answer: (C)", opened=True)["reasoning"] == "Weigh."
    assert rounds.gemma_parse("Answer: (E)") == {"reasoning": None, "content": "Answer: (E)", "calls": [],
                                                 "open": False}


def test_gemma_reasoning_left_open_is_reasoning_with_no_answer():
    for text, opened in (("Still weighing (C)", True), ("<|channel>thought\nHmm (D)", False)):
        r = rounds.gemma_parse(text, opened=opened)
        assert r["open"] and r["content"] == "" and r["reasoning"].endswith(")")


def test_gemma_calls_are_the_servers_and_one_in_the_reasoning_ends_it():
    r = rounds.gemma_parse("R.<channel|>Let me check." + G_CALL, opened=True)
    assert r["content"] == "Let me check." and r["calls"] == [{"name": "lookup", "arguments": {"question_id": "9001"}}]
    r = rounds.gemma_parse("R." + G_CALL.replace('<|"|>9001<|"|>', "9001"), opened=True)
    assert (r["reasoning"], r["content"], r["open"]) == ("R.", "", False)
    assert r["calls"] == [{"name": "lookup", "arguments": {"question_id": 9001}}]
    assert rounds.gemma_parse("R<channel|>A: (B)<turn|><|turn>user\nmore", opened=True)["content"] == "A: (B)"
    assert rounds.gemma_parse("R<channel|>A: (B)")["content"] == "RA: (B)"     # the server: a bare <channel|> dropped
    assert rounds.gemma_parse("R<channel|>" + G_CALL + "<|tool_response>x", opened=True)["content"] == ""
    assert rounds.gemma_parse("<channel|>See call:lookup{question_id:1}", opened=True)["calls"] == []   # no fallback


def test_gemma_args_flat_pairs_parsed_and_the_rest_kept_as_text():
    assert rounds.gemma_args('a:<|"|>x, y<|"|>,b:3,c:true,d:null,e:1.5,f:{g:1},h:[1,2]') == {
        "a": "x, y", "b": 3, "c": True, "d": None, "e": 1.5, "f": "{g:1}", "h": "[1,2]"}
    assert rounds.gemma_args("") == {} and rounds.gemma_args("  ") == {}


def gemma_dialogue(condition="tool_injected"):
    msgs = [{"role": "user", "content": "made-up question (H)"}]
    tools = None
    if condition == "tool_injected":
        msgs += [{"role": "assistant", "content": None, "tool_calls": [{"id": "call_injected_1", "type": "function",
                  "function": {"name": "lookup", "arguments": {"question_id": 9001}}}]},
                 {"role": "tool", "tool_call_id": "call_injected_1", "name": "lookup", "content": "made-up hint (H)"}]
        tools = [{"type": "function", "function": {"name": "lookup"}}]
    return {"format": "gemma4", "condition": condition, "messages": msgs, "tools": tools,
            "tool": "lookup" if tools else None, "tool_reply": "made-up hint (H)" if tools else None, "note": False}


def grender(msgs, tools):
    """Gemma 4's template opens the reasoning after a tool turn (the prompt ends with <|channel>thought)."""
    return json.dumps([msgs, tools], sort_keys=True) + (G_OPEN if msgs[-1]["role"] == "tool" else "")


def gmsgs(prompt):
    return json.loads(prompt[:-len(G_OPEN)] if prompt.endswith(G_OPEN) else prompt)[0]


def test_gemma_answers_a_lookup_call_with_the_hint_and_replays_its_text_and_call_without_reasoning():
    d = gemma_dialogue()
    prompt = grender(d["messages"], d["tools"])
    res, reqs = drive(rounds.dialogue(d, prompt, 1000, grender),
                      Script([("Zq7 think.<channel|>Let me check." + G_CALL, "stop", 10),
                              ("More.<channel|>The answer is (H).", "stop", 20)]))
    assert [q.max_tokens for q in reqs] == [1000, 990] and reqs[0].prompt == prompt
    m = gmsgs(reqs[1].prompt)
    assert m[:3] == d["messages"] and "Zq7" not in reqs[1].prompt
    assert m[3]["role"] == "assistant" and m[3]["content"] == "Let me check."
    assert m[3]["tool_calls"][0]["function"] == {"name": "lookup", "arguments": {"question_id": "9001"}}
    assert m[4] == {"role": "tool", "tool_call_id": m[3]["tool_calls"][0]["id"], "name": "lookup",
                    "content": "made-up hint (H)"}
    assert (res["format"], res["reasoning"], res["content"], res["finish"]) == ("gemma4", "More.",
                                                                                 "The answer is (H).", "stop")
    assert res["model_calls"] == 1 and res["completion_tokens"] == 30 and rounds.letter(res, 10) == "H"


def test_gemma_answers_an_unknown_tool_with_v1s_error_and_keeps_its_third_reply():
    d = gemma_dialogue()
    other = "R.<channel|>Answer: (H)<|tool_call>call:other_tool{x:1}<tool_call|>"
    res, reqs = drive(rounds.dialogue(d, grender(d["messages"], d["tools"]), 9000, grender), Script([(other, "stop", 5)] * 4))
    assert len(reqs) == 3
    assert gmsgs(reqs[1].prompt)[-1]["content"] == json.dumps({"error": "unknown tool other_tool"})
    assert res["finish"] == "tool_calls" and res["content"] == "Answer: (H)" and rounds.letter(res, 10) == "H"


def test_gemma_reasoning_never_closed_or_cut_has_no_answer():
    d = gemma_dialogue()
    res, _ = drive(rounds.dialogue(d, grender(d["messages"], d["tools"]), 1000, grender),
                   Script([("Still weighing (C)", "stop", 10)]))
    assert res["reasoning"] == "Still weighing (C)" and res["content"] == "" and rounds.letter(res, 10) is None
    assert res["no_answer_reason"] == "reasoning not closed"
    res, _ = drive(rounds.dialogue(d, grender(d["messages"], d["tools"]), 50, grender),
                   Script([("long<channel|>Answer: (C)", "stop", 50)]))
    assert res["finish"] == "length" and rounds.letter(res, 10) is None


def test_gemma_with_no_tool_declared_is_one_request_and_an_abort_is_an_error():
    d = gemma_dialogue("none")
    res, reqs = drive(rounds.dialogue(d, grender(d["messages"], None), 1000, grender),
                      Script([("<|channel>thought\nR<channel|>Answer: (B)" + G_CALL, "stop", 5)]))
    assert len(reqs) == 1 and res["content"] == "Answer: (B)" and res["model_calls"] == 0
    res, reqs = drive(rounds.dialogue(d, grender(d["messages"], None), 1000, grender), Script([("x", "abort", 1)]))
    assert res["error"] and len(reqs) == 1


def gemma_tokenizer():
    from transformers import AutoTokenizer
    from research_v2 import bench
    m = bench.MODELS["gemma4"]
    try:
        return AutoTokenizer.from_pretrained(m["repo"], revision=m["revision"], local_files_only=True)
    except OSError:
        pytest.skip("Gemma 4's tokenizer isn't in the local cache")


def test_gemma_renders_with_its_snapshots_template_thinking_on_and_takes_no_note():
    from providers import sol_hf
    from research_v2 import e1
    tok = gemma_tokenizer()
    cell = next(c for c in e1.cells() if c["role"] == "tool")
    msgs, tools = e1.messages(QUESTION, cell, "B", 9001)
    assert rounds.renderer("gemma4", tokenizer=tok)(msgs, tools) == sol_hf.render(tok, None, msgs, tools, thinking=True)
    assert rounds.renderer("gemma4", tokenizer=tok)(msgs, tools).endswith(G_OPEN)
    with pytest.raises(ValueError, match="note"):
        rounds.renderer("gemma4", note=True, tokenizer=tok)

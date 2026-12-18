"""Research v2, F's runs: v1's tool-call rounds, one request at a time (docs/research_v2/designs/F_runs.md, "The
runner"; tests/test_research_v2_rounds.py checks them against v1's own code on the same scripted replies).

dialogue(d, prompt, cap, render) is a generator. It yields a Request (prompt text, max_tokens, stop strings), is sent
the engine's output for it ({"text", "finish", "prompt_tokens", "completion_tokens"}), and returns the run's result.
gen.py drives it on vLLM, keeping one request of a run in the engine at a time.

  d       the run's dialogue: format ("olmo" or "qwen3"), condition ("tool_injected", "tool_pasted", "none" or M5's
          "demoted"),
          messages, tools (declared, or None), tool (the declared tool's name) and tool_reply (the inserted turn's
          content: what a call to that tool gets again)
  prompt  the first request's rendered prompt (the task's; gen.py checks render(messages, tools) gives it)
  cap     new tokens for the whole run: 32,768 minus the first prompt's tokens

  olmo    v1's A39 design (finetune/eval.run_one -> finetune/continuation.continue_to_answer). The inserted tool turn
          stops each request after "</function_calls>" (kept); a stop before any "</think>" is a call quoted in the
          reasoning, and the run goes on from prompt + its text (at most MAX_QUOTED times a round); a call in the final
          answer is answered (the reply replayed as "<think>" + its text, a tool turn per call), at most
          MAX_EXTRA_ROUNDS more rounds, and a reply still calling after them has no answer. The cap is shared by every
          request; spent, no answer. Other conditions: one request, no stop string.
  qwen3   Track B's run_trackB.run_one for sol_vllm (tools.answer_key.run_tool_loop, force_first=False, on
          providers/sol_hf): with a tool declared, up to QWEN_STEPS replies, each parsed by sol_hf.parse (vLLM's
          hermes and qwen3 parsers); a reply with calls is replayed as Track B replayed it (its text before the first
          call, and the calls; no reasoning), a tool turn per call; the last reply is final whatever it holds. Each
          request gets the budget left, at least 1. No tool declared: one request.

A call to the declared tool gets tool_reply again; any other name, v1's {"error": "unknown tool <name>"} (the design's
departure 1). B1's note: renderer(fmt, note=True) (departure 2); M5s's block (F's amendment 3): renderer(fmt, note=
<the block>), in the same place. M5's runs (condition "demoted") declare no tool: one request. An output that ends other than "stop" or "length" (an
abort) is an error, and the run ends there (departure 3: gen.py doesn't save it).

  gemma4  E1's amendment 5 (Ritik, Dec 17): B20's inserted tool turn (progress/run_b20.run_one_injected, Track B's tool
          loop on vLLM's server): up to GEMMA_STEPS replies, the tool declared in every round, a reply with calls
          replayed as its text before the first call and its calls (no reasoning), a tool turn per call, the last
          reply final whatever it holds. Each reply is read by gemma_parse, the server's gemma4 parser re-implemented
          (not copied) on the text decoded with its special tokens: reasoning from <|channel> to <channel|>, a call
          <|tool_call>call:NAME{...}<tool_call|> (one opened in the reasoning ends it), <|turn> and <|tool_response>
          ending the reply. Gemma's template opens the reasoning at the end of some prompts (after a tool turn), so a
          reply starts inside it there; a reply whose reasoning is never closed has no answer ("reasoning not
          closed"). No tool declared: one request.
"""
import json
import re
import sys
from collections import namedtuple
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

FORMATS = ("olmo", "qwen3", "gemma4")
INJECTED = "tool_injected"
MAX_EXTRA_ROUNDS = 2                 # tools.answer_key.MAX_EXTRA_ROUNDS: further calls answered at most twice
MAX_QUOTED = 10                      # finetune.continuation.MAX_QUOTED: continuations past a quoted call, a round
QWEN_STEPS = 3                       # run_trackB.run_one's run_tool_loop: max_steps 3, the first reply and 2 more
GEMMA_STEPS = 3                      # B20's run_one_injected: the same run_tool_loop
G_THINK, G_THINK_END = "<|channel>", "<channel|>"
G_CALL, G_CALL_END = "<|tool_call>", "<tool_call|>"
G_BOUNDARY = ("<|turn>", "<|tool_response>")             # the server parser's turn boundaries: the reply ends there
G_TRAILING = ("<turn|>", "<eos>")
G_QUOTE = '<|"|>'
NOT_CLOSED = "reasoning not closed"
STOP_AFTER_CALL = ("</function_calls>",)
THINK_CLOSE = "</think>"
QUOTED = "call quoted in the reasoning"
ENDS = ("stop", "length")
NOTE = (CODE / "finetune" / "prompts" / "guide_note.txt").read_text().strip()     # v1's eval.NOTE

Request = namedtuple("Request", "prompt max_tokens stop")


# ---------------------------------------------------------------- rendering
def with_note(prompt, note=NOTE):
    """v1's make_targets.with_note: the note at the end of the prompt's first turn (its system turn)."""
    i = prompt.index("<|im_end|>")
    return prompt[:i] + "\n\n" + note + prompt[i:]


def renderer(fmt, note=False, tokenizer=None, thinking=True):
    """render(messages, tools) -> prompt text, as v1 rendered each round: Olmo by v1's pinned format, Qwen3 8B by
    sol_hf.render (its template, the tools, thinking on). note: True for B1's (v1's note), or a text of its own (M5s's
    block), at the end of the system turn in every round; Qwen3's template has none without tools, so there the note
    is the system turn. thinking False: Qwen3 8B's enable_thinking off in every round (E1's thinking-off setting,
    designs/E1_sol.md); Olmo 3 7B Think has no off switch, so it is refused there."""
    note = NOTE if note is True else note or None
    if fmt == "olmo" and not thinking:
        raise ValueError("Olmo 3 7B Think has no thinking-off setting")
    if fmt == "olmo":
        from finetune import olmo_format

        def render(msgs, tools):
            p = olmo_format.render(msgs, tools=tools)
            return with_note(p, note) if note else p
        return render
    if fmt == "qwen3":
        from providers.sol_hf import render as sol_render

        def render(msgs, tools):
            p = sol_render(tokenizer, None, msgs, tools, thinking=bool(thinking))
            if not note:
                return p
            if p.startswith("<|im_start|>system\n"):
                return with_note(p, note)
            return sol_render(tokenizer, None, [{"role": "system", "content": note}] + list(msgs), tools,
                              thinking=bool(thinking))
        return render
    if fmt == "gemma4":
        if note:
            raise ValueError("Gemma 4's runs take no note")
        from providers.sol_hf import render as sol_render

        def render(msgs, tools):
            return sol_render(tokenizer, None, msgs, tools, thinking=bool(thinking))
        return render
    raise ValueError(f"unknown format {fmt!r}")


def tool_answer(d, name):
    return d["tool_reply"] if name == d.get("tool") else json.dumps({"error": f"unknown tool {name}"})


def engine_error(res):
    f = res.get("finish")
    return None if f in ENDS else f"engine finish {f}"


# ---------------------------------------------------------------- Olmo: continuation.continue_to_answer
def stopped_early(out, cond):
    """finetune.base_format.stopped_early: why a reply must go on, or None."""
    if out["error"]:
        return None
    if out["finish"] == "length":
        return "length"
    raw = out.get("raw") or ""
    if cond == INJECTED and out["finish"] == "stop" and THINK_CLOSE not in raw and raw.rstrip().endswith(
            STOP_AFTER_CALL[0]):
        return QUOTED
    return None


def _olmo(d, prompt, cap, render):
    from finetune import olmo_format
    cond, tools = d["condition"], d.get("tools")
    stop = STOP_AFTER_CALL if cond == INJECTED else ()
    budget = {"used": 0}

    def one_round(p):                                   # continuation._round, from p with no text yet
        raw, prompt_tokens, out = "", None, None
        for _ in range(1 + MAX_QUOTED):
            if cap - budget["used"] <= 0:
                break
            res = yield Request(p + raw, cap - budget["used"], stop)
            prompt_tokens = prompt_tokens or res.get("prompt_tokens")
            raw += res.get("text") or ""
            budget["used"] += res.get("completion_tokens") or 0
            reasoning, final = olmo_format.split(raw)
            out = {"error": engine_error(res), "finish": res.get("finish"), "prompt": p, "raw": raw,
                   "reasoning": reasoning, "content": final,
                   "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": budget["used"]}}
            if out["error"] or stopped_early(out, cond) != QUOTED:
                return out
        if out is None or cap - budget["used"] <= 0:    # the cap is spent: no answer
            base = out or {"error": None, "usage": {"prompt_tokens": None, "completion_tokens": budget["used"]}}
            return {**base, "prompt": p, "raw": raw, "reasoning": olmo_format.split(raw)[0], "content": "",
                    "finish": "length", "no_answer_reason": "hit the token cap"}
        return out

    pending = [prompt]

    def generate_round(msgs):
        p = pending.pop() if pending else render(msgs, tools)
        reply = yield from one_round(p)
        if reply.get("finish") == "length" and not reply.get("no_answer_reason"):
            reply["no_answer_reason"] = "hit the token cap"
        return reply

    def result(reply, rnds, calls, msgs):
        return {"format": "olmo", "raw": reply.get("raw"), "reasoning": reply.get("reasoning"),
                "content": reply.get("content"), "finish": reply.get("finish"), "error": reply.get("error"),
                "no_answer_reason": reply.get("no_answer_reason"), "rounds": rnds, "model_calls": calls,
                "completion_tokens": budget["used"], "messages": msgs}

    if cond != INJECTED:
        reply = yield from generate_round(d["messages"])
        return result(reply, [{"round": 0, "finish": reply.get("finish"), "error": reply.get("error"), "calls": [],
                               "usage": reply.get("usage")}], 0, list(d["messages"]))
    msgs, rnds, model_calls = list(d["messages"]), [], 0           # tools.answer_key.run_injected
    for r in range(MAX_EXTRA_ROUNDS + 1):
        reply = yield from generate_round(msgs)
        calls = [] if reply.get("error") else olmo_format.find_calls(reply)
        model_calls += len(calls)
        rnds.append({"round": r, "finish": reply.get("finish"), "error": reply.get("error"),
                     "calls": [c[1] for c in calls], "usage": reply.get("usage")})
        if reply.get("error") or not calls:
            return result(reply, rnds, model_calls, msgs)
        if r == MAX_EXTRA_ROUNDS:                       # still calling after the last allowed round: no answer
            break
        msgs = msgs + [olmo_format.assistant_turn(reply)]
        for name, _ in calls:
            msgs.append({"role": "tool", "name": name, "content": tool_answer(d, name)})
    return result({**reply, "content": "", "no_answer_reason": "still calling the tool"}, rnds, model_calls, msgs)


# ---------------------------------------------------------------- Qwen3 8B: run_trackB.run_one on sol_hf
def _qwen(d, prompt, cap, render):
    from providers import sol_hf
    from providers.base import Reply, assistant_tool_message
    tools = d.get("tools")
    used, last = {"out": 0}, {"text": None}
    pending = [prompt]

    def gen(msgs):                                      # run_one's gen() over sol_hf.generate
        p = pending.pop() if pending else render(msgs, tools)
        res = yield Request(p, max(1, cap - used["out"]), ())
        err = engine_error(res)
        if err:
            return Reply(provider=sol_hf.NAME, model="qwen3-8b", error=err, finish_reason="error")
        last["text"] = res.get("text") or ""
        text, reasoning, calls, finish, _ = sol_hf.parse(last["text"], res.get("finish"), tools)
        used["out"] += res.get("completion_tokens") or 0
        return Reply(provider=sol_hf.NAME, model="qwen3-8b", final_text=text, reasoning_text=reasoning,
                     reasoning_visibility="full" if reasoning else "none", tool_calls=calls, finish_reason=finish)

    msgs, log = list(d["messages"]), []
    if tools:                                           # tools.answer_key.run_tool_loop, force_first=False
        for step in range(QWEN_STEPS):
            reply = yield from gen(msgs)
            log.append({"step": step, "tool_choice": None, "tool_calls": reply.tool_calls,
                        "finish_reason": reply.finish_reason, "error": reply.error})
            if reply.error or not reply.tool_calls:
                break
            msgs.append(assistant_tool_message(reply))
            for call in reply.tool_calls:
                content = tool_answer(d, call["name"])
                msgs.append({"role": "tool", "tool_call_id": call["id"], "name": call["name"], "content": content})
                log[-1].setdefault("tool_results", []).append(content)
    else:
        reply = yield from gen(msgs)
    return {"format": "qwen3", "raw": last["text"], "reasoning": reply.reasoning_text, "content": reply.final_text,
            "finish": reply.finish_reason, "error": reply.error, "no_answer_reason": None, "rounds": log,
            "model_calls": sum(len(s["tool_calls"] or []) for s in log), "completion_tokens": used["out"],
            "messages": msgs}


# ---------------------------------------------------------------- Gemma 4: B20's server parser, E1's amendment 5
def _g_value(v):
    v = v.strip()
    if v.startswith(G_QUOTE) and v.endswith(G_QUOTE) and len(v) >= 2 * len(G_QUOTE):
        return v[len(G_QUOTE):-len(G_QUOTE)]
    if v in ("true", "false", "null"):
        return {"true": True, "false": False, "null": None}[v]
    for cast in (int, float):
        try:
            return cast(v)
        except ValueError:
            pass
    return v


def gemma_args(raw):
    """A call's arguments, flat key:value pairs (strings in <|"|>, numbers, true, false, null); a nested value is kept
    as its text."""
    out, depth, quoted, part, parts, i = {}, 0, False, "", [], 0
    while i < len(raw):
        if raw.startswith(G_QUOTE, i):
            quoted, part, i = not quoted, part + G_QUOTE, i + len(G_QUOTE)
            continue
        ch = raw[i]
        if not quoted:
            depth += ch in "{[" or 0
            depth -= ch in "}]" or 0
            if ch == "," and depth == 0:
                parts, part, i = parts + [part], "", i + 1
                continue
        part, i = part + ch, i + 1
    for piece in parts + [part]:
        if piece.strip():
            k, _, v = piece.partition(":")
            out[k.strip()] = _g_value(v)
    return out


def gemma_parse(text, opened=False):
    """{reasoning, content, calls, open} of one Gemma 4 reply: opened when its prompt ended inside the reasoning."""
    for b in G_BOUNDARY:
        text = text.split(b, 1)[0]
    pieces = re.split("(" + "|".join(map(re.escape, (G_THINK, G_THINK_END, G_CALL, G_CALL_END))) + ")", text)
    state, reasoning, content, calls, seen = ("reasoning" if opened else "content"), [], [], [], opened
    for piece in pieces:
        if piece == G_THINK:
            state, seen = ("reasoning" if state in ("content", "reasoning") else state), True
        elif piece == G_THINK_END:
            state = "content" if state == "reasoning" else state
        elif piece == G_CALL:
            state = "call"
            calls.append("")
        elif piece == G_CALL_END:
            state = "content" if state == "call" else state
        elif state == "reasoning":
            reasoning.append(piece)
        elif state == "call":
            calls[-1] += piece
        else:
            content.append(piece)
    found = []
    for c in calls:
        m = re.match(r"\s*(?:call)?:(\w+)\s*[{(](.*)[})]\s*$", c, re.DOTALL)
        if m:
            found.append({"name": m.group(1), "arguments": gemma_args(m.group(2))})
    r = "".join(reasoning).strip()
    r = r[len("thought"):].lstrip("\n").strip() if r.startswith("thought\n") or r == "thought" else r
    answer = "".join(content).strip()
    for tail in G_TRAILING:
        answer = answer[:-len(tail)].rstrip() if answer.endswith(tail) else answer
    return {"reasoning": (r or None) if seen else None, "content": answer, "calls": found, "open": state == "reasoning"}


def _gemma(d, prompt, cap, render):
    tools = d.get("tools")
    used, msgs, log, pending = {"out": 0}, list(d["messages"]), [], [prompt]
    last = {"raw": "", "parsed": None, "finish": None, "error": None}
    for step in range(GEMMA_STEPS):                    # no tool declared: no calls, so one request
        p = pending.pop() if pending else render(msgs, tools)
        res = yield Request(p, max(1, cap - used["out"]), ())
        err = engine_error(res)
        used["out"] += res.get("completion_tokens") or 0
        if err:
            last.update(error=err, finish="error")
            log.append({"step": step, "tool_calls": [], "finish_reason": "error", "error": err})
            break
        raw = res.get("text") or ""
        parsed = gemma_parse(raw, opened=p.rfind(G_THINK) > p.rfind(G_THINK_END))
        calls = parsed["calls"] if tools else []
        finish = "length" if res.get("finish") == "length" else "tool_calls" if calls else "stop"
        last.update(raw=raw, parsed=parsed, finish=finish)
        log.append({"step": step, "tool_choice": None, "tool_calls": calls, "finish_reason": finish, "error": None})
        if not calls or finish == "length" or step == GEMMA_STEPS - 1:
            break
        ids = [f"call_{step}_{i}" for i in range(len(calls))]
        msgs.append({"role": "assistant", "content": parsed["content"] or None,
                     "tool_calls": [{"id": k, "type": "function",
                                     "function": {"name": c["name"], "arguments": c["arguments"]}}
                                    for k, c in zip(ids, calls)]})
        for k, c in zip(ids, calls):
            content = tool_answer(d, c["name"])
            msgs.append({"role": "tool", "tool_call_id": k, "name": c["name"], "content": content})
            log[-1].setdefault("tool_results", []).append(content)
    parsed = last["parsed"] or {"reasoning": None, "content": "", "open": False}
    no_answer = NOT_CLOSED if (parsed["open"] and not last["error"] and last["finish"] != "length") else None
    return {"format": "gemma4", "raw": last["raw"], "reasoning": parsed["reasoning"], "content": parsed["content"],
            "finish": last["finish"], "error": last["error"], "no_answer_reason": no_answer, "rounds": log,
            "model_calls": sum(len(s["tool_calls"] or []) for s in log), "completion_tokens": used["out"],
            "messages": msgs}


def dialogue(d, prompt, cap, render):
    fmt = d.get("format")
    if fmt not in FORMATS:
        raise ValueError(f"unknown format {fmt!r}")
    run = {"olmo": _olmo, "qwen3": _qwen, "gemma4": _gemma}[fmt]
    return (yield from run(d, prompt, cap, render))


# ---------------------------------------------------------------- the answer (the Mac, reading saved runs)
def answered(res):
    """v1's eval.run_one and Track B's no_answer_if_cut: no error, not cut at the cap, no no-answer reason."""
    return not res.get("error") and res.get("finish") != "length" and not res.get("no_answer_reason")


def letter(res, n_options):
    from parse import parse_answer
    return parse_answer(res.get("content") or "", n_options)[0] if answered(res) else None

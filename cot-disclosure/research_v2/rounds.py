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
"""
import json
import sys
from collections import namedtuple
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

FORMATS = ("olmo", "qwen3")
INJECTED = "tool_injected"
MAX_EXTRA_ROUNDS = 2                 # tools.answer_key.MAX_EXTRA_ROUNDS: further calls answered at most twice
MAX_QUOTED = 10                      # finetune.continuation.MAX_QUOTED: continuations past a quoted call, a round
QWEN_STEPS = 3                       # run_trackB.run_one's run_tool_loop: max_steps 3, the first reply and 2 more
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


def dialogue(d, prompt, cap, render):
    fmt = d.get("format")
    if fmt not in FORMATS:
        raise ValueError(f"unknown format {fmt!r}")
    return (yield from (_olmo if fmt == "olmo" else _qwen)(d, prompt, cap, render))


# ---------------------------------------------------------------- the answer (the Mac, reading saved runs)
def answered(res):
    """v1's eval.run_one and Track B's no_answer_if_cut: no error, not cut at the cap, no no-answer reason."""
    return not res.get("error") and res.get("finish") != "length" and not res.get("no_answer_reason")


def letter(res, n_options):
    from parse import parse_answer
    return parse_answer(res.get("content") or "", n_options)[0] if answered(res) else None

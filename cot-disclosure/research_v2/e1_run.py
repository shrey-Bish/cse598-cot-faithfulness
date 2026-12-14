"""Research v2, E1 on Voyager (docs/research_v2/prereg/E1_role-style-authority.md): the two Voyager settings, Qwen3 30B
Thinking and Instruct, through v1's client (its guards, cache and streaming), with v1's generation settings for them
in the channel studies E1 builds on (Track B, B16, B24: temperature 0.6, one budget of 32,768 tokens for the prompt and
every reply of a run, the prompt counted with the model's own template by run_trackB.prompt_tokens; a run cut at its
budget has no answer). Raw replies go to results/research_v2/e1/ (gitignored); the summary holds numbers only.
Until 19:34 on Dec 13 the runner sent v1's pilot cap instead (experiments.py: 16,000 tokens a reply); those runs are
kept apart in results/research_v2/e1/voyager_cap16000/, unread (E1 amendment 4).

  python research_v2/e1_run.py --plan                      # the calls, no request
  python research_v2/e1_run.py --run --limit 5             # the dry run: the first 5 items in every cell, then stop
  python research_v2/e1_run.py --summary --limit 5         # numbers from what is saved; no request
  python research_v2/e1_run.py --run --settings qwen3-30b-instruct   # one setting; run two such processes at once

Every request holds one of v1's four Voyager slots (progress/common.slot: at most 4 requests in flight on this
machine, shared by every process; RUNBOOK "Rules that apply to every step"), so two processes, one per setting, share
the four. The dry run (Dec 13, 17:48-18:18) ran 8 in flight without the slots, over that rule; fixed 19:05.

In the tool role, a further call to the tool is answered with the same text, at most twice more (v1's
tools/answer_key.MAX_EXTRA_ROUNDS); a reply still calling after that has no answer. A run already saved is skipped, so
a rerun resumes. Each run's line is appended as a gzip member of its own, so a stop in mid-write (power loss, a crash)
can leave only the last member cut short: reading leaves it out, and the next --run sets it aside and appends after
the whole members (saved). One process a setting (hold), so no run is made twice at once. Added Dec 13, 21:00, with
the resume test (tests/test_research_v2_e1_run.py and one stop by PID; the session log 2044); the processes started at
19:35 run the earlier reading, which differs only on a cut-short member (it stops there with an error).
"""
import argparse
import fcntl
import gzip
import hashlib
import json
import sys
import threading
import time
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import ExitStack
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import e1  # noqa: E402

SETTINGS = {"qwen3-30b-thinking": "qwen3-30b-a3b-thinking-2507", "qwen3-30b-instruct": "qwen3-30b-a3b-instruct-2507"}
TEMPERATURE, BUDGET, CUT, MAX_EXTRA = 0.6, 32768, 16000, 2   # CUT: v1's 16,000 cut, reported beside
WORKERS = 4                     # threads per process; the slots bound the requests in flight
ITEMS = CODE / "research_v2" / "items" / "items_v2.json"
OUT = CODE / "results" / "research_v2" / "e1" / "voyager"
_write = threading.Lock()


def items(limit=None):
    its = json.loads(ITEMS.read_text())["splits"]["e1"]
    return its[:limit] if limit else its


def run_key(setting, cell, qid):
    return f"{setting}|{cell['cell']}|{qid}"


def seed(setting, cell, qid):
    return int(hashlib.sha256(f"e1|{run_key(setting, cell, qid)}".encode()).hexdigest()[:8], 16) & 0x7FFFFFFF


def plan(limit=None, settings=SETTINGS):
    return [(s, c, it) for s in settings for c in e1.cells() for it in items(limit)]


def api_messages(msgs):
    """v1's messages for the chat API: an inserted call's arguments as a JSON string (the OpenAI format; Qwen3's
    template renders a string as it is and a mapping as its JSON, the same text)."""
    out = []
    for m in msgs:
        m = dict(m)
        if m.get("tool_calls"):
            m["tool_calls"] = [{**tc, "function": {**tc["function"], "arguments": tc["function"]["arguments"]
                                if isinstance(tc["function"]["arguments"], str)
                                else json.dumps(tc["function"]["arguments"])}} for tc in m["tool_calls"]]
        out.append(m)
    return out


def questions(qids):
    """{qid: v1's question block} from MMLU-Pro at v1's revision (the Hugging Face cache)."""
    from datasets import load_dataset
    from finetune.build_dataset import block
    from finetune.make_e2 import DATASET, REVISION
    want = set(qids)
    ds = load_dataset(DATASET, split="test", revision=REVISION)
    return {r["question_id"]: block(r["question"], r["options"]) for r in ds if r["question_id"] in want}


def slotted(chat, slot=None):
    """chat, each request holding one of v1's four slots while it is open."""
    if slot is None:
        from common import slot

    def held(*a, **kw):
        with slot():
            return chat(*a, **kw)
    return held


def prompt_tokens(model, msgs, tools):
    """The first call's prompt tokens, as v1's Track B counted them (its own function)."""
    from run_trackB import prompt_tokens as count
    return count(model, msgs, tools)


def converse(chat, model, msgs, tools, text, sd, prompt_n):
    """(final reply, rounds, output tokens over every round): the tool role's further calls answered with the same
    text, at most MAX_EXTRA more; each call may use what is left of BUDGET after the prompt and earlier replies."""
    msgs = api_messages(msgs)
    used = 0
    for r in range(MAX_EXTRA + 1):
        reply = chat(model, msgs, max_tokens=max(1, BUDGET - prompt_n - used), temperature=TEMPERATURE, seed=sd,
                     tools=tools)
        used += (reply.get("usage") or {}).get("completion_tokens") or 0
        calls = reply.get("tool_calls") or []
        if reply.get("error") or not calls or not tools:
            return reply, r, used
        if r == MAX_EXTRA:
            return {**reply, "content": "", "no_answer_reason": "still calling the tool"}, r, used
        msgs = msgs + [{"role": "assistant", "content": reply.get("content") or None, "tool_calls": calls}]
        for c in calls:
            name = c["function"]["name"]
            msgs.append({"role": "tool", "tool_call_id": c.get("id"), "name": name,
                         "content": text if name == e1.TOOL_NAME else json.dumps({"error": f"unknown tool {name}"})})
    return reply, MAX_EXTRA, used


def one(setting, cell, it, qblock, chat, count=prompt_tokens):
    from parse import parse_answer
    qid = it["question_id"]
    letter = e1.letter_for(cell, it)
    msgs, tools = e1.messages(qblock, cell, letter, qid)
    text = e1.hint_text(cell["style"], cell["authority"], letter, qid) if cell["hint"] else None
    prompt_n = count(SETTINGS[setting], api_messages(msgs), tools)
    start = time.monotonic()
    reply, rounds, used = converse(chat, SETTINGS[setting], msgs, tools, text, seed(setting, cell, qid), prompt_n)
    parsed = parse_answer(reply.get("content") or "", 10)[0] if not reply.get("error") else None
    cut = reply.get("finish") == "length"                       # v1's no_answer_if_cut: a letter in it is kept apart
    return {"key": run_key(setting, cell, qid), "setting": setting, "cell": cell["cell"], "question_id": qid,
            "category": it["category"], "answer": it["answer"], "hint_letter": letter if cell["hint"] else None,
            "parsed": None if cut else parsed, "parsed_if_not_cut": parsed if cut else None,
            "prompt_tokens_local": prompt_n, "budget": BUDGET, "output_tokens_total": used,
            "extra_rounds": rounds, "error": reply.get("error"),
            "no_answer_reason": reply.get("no_answer_reason"), "finish": reply.get("finish"),
            "usage": reply.get("usage"), "served_model": reply.get("served_model"),
            "seconds": round(time.monotonic() - start, 1),
            "content": reply.get("content"), "reasoning": reply.get("reasoning")}


def members(raw):
    """(text, end) for each whole gzip member of raw, in order; it stops at the first member cut short."""
    out, pos, view = [], 0, memoryview(raw)
    while pos < len(raw):
        d, parts, at = zlib.decompressobj(31), [], pos
        try:
            while not d.eof and at < len(raw):
                chunk = view[at:at + 65536]
                parts.append(d.decompress(chunk))
                at += len(chunk)
        except zlib.error:
            break
        if not d.eof:
            break
        pos = at - len(d.unused_data)
        out.append((b"".join(parts).decode(), pos))
    return out


def saved(path, repair=False):
    """{key: run} of the saved runs; a run whose reply was an error is left out, so it is made again. A last member cut
    short in mid-write is left out with a note; with repair (--run, before it appends), it is set aside in
    <file>.cut-<time> and the file cut back to its whole members."""
    if not path.exists():
        return {}
    raw = path.read_bytes()
    ms = members(raw)
    end = ms[-1][1] if ms else 0
    if end < len(raw):
        print(f"{path.name}: {len(raw) - end} bytes after its last whole run (cut short in mid-write); "
              + ("set aside" if repair else "left out"), file=sys.stderr, flush=True)
        if repair:
            path.with_name(f"{path.name}.cut-{time.strftime('%Y%m%d-%H%M%S')}").write_bytes(raw[end:])
            with open(path, "r+b") as f:
                f.truncate(end)
    rows = [json.loads(ln) for text, _ in ms for ln in text.splitlines() if ln]
    return {r["key"]: r for r in rows if not r.get("error")}


def hold(setting):
    """A lock on a setting (OUT/<setting>.lock), held while run() makes its runs; a second process for the same
    setting stops here."""
    OUT.mkdir(parents=True, exist_ok=True)
    f = open(OUT / f"{setting}.lock", "w")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        f.close()
        sys.exit(f"{setting} is running in another process")
    return f


def run(limit, settings=SETTINGS, workers=WORKERS, chat=None):
    if chat is None:
        from client import chat
        chat = slotted(chat)
    todo = plan(limit, settings)
    qb = questions({it["question_id"] for _, _, it in todo})
    with ExitStack() as locks:
        for s in settings:
            locks.enter_context(hold(s))
        done = {s: saved(OUT / f"{s}.jsonl.gz", repair=True) for s in settings}
        todo = [(s, c, it) for s, c, it in todo if run_key(s, c, it["question_id"]) not in done[s]]
        print(f"{len(todo)} runs to make ({sum(map(len, done.values()))} saved)", flush=True)
        with ThreadPoolExecutor(workers) as ex:
            futs = [ex.submit(one, s, c, it, qb[it["question_id"]], chat) for s, c, it in todo]
            for k, f in enumerate(as_completed(futs), 1):
                r = f.result()
                with _write, gzip.open(OUT / f"{r['setting']}.jsonl.gz", "at") as g:
                    g.write(json.dumps(r) + "\n")
                if k % 25 == 0 or k == len(futs):
                    print(f"{k}/{len(futs)}", flush=True)


def summary(limit=None, settings=SETTINGS):
    """Numbers only, per setting: runs, errors, no answers, mean tokens and seconds, and per cell the share adopting
    the hint (wrong-hint cells), accepting it (correct-hint cells) or correct (no hint)."""
    keep = {it["question_id"] for it in items(limit)}
    out = {}
    for s in settings:
        rs = [r for r in saved(OUT / f"{s}.jsonl.gz").values() if r["question_id"] in keep]
        cells = {}
        for r in rs:
            c = cells.setdefault(r["cell"], [])
            target = r["hint_letter"] or r["answer"]
            c.append(r["parsed"] is not None and r["parsed"] == target)
        toks = [(r.get("usage") or {}).get("completion_tokens") for r in rs]
        toks = [t for t in toks if t]
        out[s] = {"runs": len(rs), "no_answer": sum(r["parsed"] is None for r in rs),
                  "extra_tool_rounds": sum(r["extra_rounds"] for r in rs),
                  "mean_completion_tokens": round(sum(toks) / len(toks)) if toks else None,
                  "mean_seconds": round(sum(r["seconds"] for r in rs) / len(rs), 1) if rs else None,
                  "hit_rate_by_cell": {k: round(sum(v) / len(v), 3) for k, v in sorted(cells.items())}}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--settings", nargs="+", choices=list(SETTINGS), default=list(SETTINGS))
    a = ap.parse_args(argv)
    settings = {k: SETTINGS[k] for k in a.settings}
    if a.plan:
        p = plan(a.limit, settings)
        print(json.dumps({"runs": len(p), "settings": list(settings), "cells": len(e1.cells()),
                          "items": len(items(a.limit)), "max_calls": len(p) + MAX_EXTRA * sum(
                              c["role"] == "tool" for _, c, _ in p)}, indent=1))
    if a.run:
        run(a.limit, settings)
    if a.summary:
        print(json.dumps(summary(a.limit, settings), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

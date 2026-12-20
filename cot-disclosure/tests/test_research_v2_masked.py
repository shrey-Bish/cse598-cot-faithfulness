"""Research v2, M3c's engine (research_v2/masked.py; designs/M3_blind-first.md, note of Dec 19, 23:44): an HF engine
behind vLLM's interface, on tiny randomly initialised Qwen3 and Olmo 3 models built from a config (no download), with
a stub tokenizer (one character a token unless a test names longer ones). Olmo's has a sliding window of 6, so its
ring wraps. Skipped without torch and transformers (the CPU-only CI)."""
import gzip
import json
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from research_v2 import gen, hooks, masked  # noqa: E402

VOCAB, WINDOW = 64, 6
ALPHABET = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+="     # one character a token


class Stub:
    """A tokenizer: token i is ALPHABET[i] unless `table` names another string for it (longest match first)."""

    def __init__(self, table=None, special=()):
        self.text = {i: ALPHABET[i] for i in range(VOCAB)}
        self.text.update(table or {})
        self.special = set(special)
        self.by_len = sorted(self.text.items(), key=lambda kv: -len(kv[1]))

    def __call__(self, text, add_special_tokens=False, return_offsets_mapping=False):
        ids, offs, i = [], [], 0
        while i < len(text):
            tid, s = next((t, s) for t, s in self.by_len if s and text.startswith(s, i))
            ids.append(tid)
            offs.append((i, i + len(s)))
            i += len(s)
        return {"input_ids": ids, **({"offset_mapping": offs} if return_offsets_mapping else {})}

    def decode(self, ids, skip_special_tokens=True):
        return "".join(self.text[int(i)] for i in ids if not (skip_special_tokens and int(i) in self.special))


def tiny(family):
    torch.manual_seed(0)
    kw = dict(vocab_size=VOCAB, hidden_size=32, intermediate_size=64, num_hidden_layers=4, num_attention_heads=4,
              num_key_value_heads=2, max_position_embeddings=256)
    if family == "qwen3":
        model = transformers.Qwen3ForCausalLM(transformers.Qwen3Config(head_dim=8, **kw))
    else:
        model = transformers.Olmo3ForCausalLM(transformers.Olmo3Config(sliding_window=WINDOW, **kw))
    return model.eval()


@pytest.fixture(params=["qwen3", "olmo3"])
def model(request):
    return tiny(request.param)


def ids_of(seed, n):
    g = torch.Generator().manual_seed(seed)
    return torch.randint(0, VOCAB, (n,), generator=g).tolist()


def text_of(ids, tok=None):
    return (tok or Stub()).decode(ids)


def greedy(n, stop=()):
    return masked.Params(temperature=0.0, top_p=1.0, top_k=0, seed=0, max_tokens=n, stop=list(stop),
                         include_stop_str_in_output=bool(stop))


def engine(model, tok=None, masks=None, slots=2, max_len=128, chunk=5, eos=()):
    """The engine on a copy of the model: it sets the copy's attention to its own (grouped_sdpa), so the references
    below keep HF's."""
    import copy
    return masked.Engine(copy.deepcopy(model), tok or Stub(), eos_ids=eos, slots=slots, max_len=max_len, chunk=chunk,
                         masks=masks or {})


def drain(eng):
    out = {}
    for _ in range(10000):
        if not eng.has_unfinished_requests():
            return out
        for o in eng.step():
            assert o.finished and o.request_id not in out
            out[o.request_id] = o
    raise AssertionError("the engine never finished")


def hf_greedy(model, ids, n):
    with torch.no_grad():
        out = model.generate(torch.tensor([ids]), attention_mask=torch.ones(1, len(ids), dtype=torch.long),
                             max_new_tokens=n, min_new_tokens=n, do_sample=False, eos_token_id=None, pad_token_id=0)
    return out[0, len(ids):].tolist()


def reference(model, ids, span, k, n):
    """hooks.masked_generate (Dec 13): the first k generated tokens without the span."""
    with torch.no_grad():
        return hooks.masked_generate(model, torch.tensor([ids]), span, k, n)[0].tolist()


def mask_for(ids, span, k):
    return {"k": k, "span": list(span), "text": text_of(ids[span[0]:span[1]])}


# ---------------------------------------------------------------- no span: HF's own generation
@pytest.mark.parametrize("chunk", [5, 8, 64])
def test_unmasked_batch_matches_hf_greedy(model, chunk):
    """5 requests of different lengths in 2 slots, so 3 join part way; prompts past the chunk and the window, and
    replies past the window; chunks shorter and longer than Olmo's window, and the whole prompt in one."""
    reqs = {f"r{i}": (ids_of(10 + i, 9 + 3 * i), 4 + 3 * i) for i in range(5)}
    eng = engine(model, chunk=chunk)
    for rid, (ids, n) in reqs.items():
        eng.add_request(rid, text_of(ids), greedy(n))
    out = drain(eng)
    assert set(out) == set(reqs)
    for rid, (ids, n) in reqs.items():
        assert out[rid].prompt_token_ids == ids
        assert list(out[rid].outputs[0].token_ids) == hf_greedy(model, ids, n), rid
        assert out[rid].outputs[0].finish_reason == "length"


def test_k0_is_no_mask(model):
    ids = ids_of(3, 14)
    eng = engine(model, masks={"r": mask_for(ids, (5, 9), 0)})
    eng.add_request("r", text_of(ids), greedy(8))
    assert list(drain(eng)["r"].outputs[0].token_ids) == hf_greedy(model, ids, 8)


# ---------------------------------------------------------------- the mask: hooks.masked_generate's tokens
@pytest.mark.parametrize("chunk", [5, 8])
@pytest.mark.parametrize("k", [1, 3, 7, 50])
def test_masked_matches_the_reference(model, k, chunk):
    """Three masked requests and an unmasked one in 2 slots; spans of different places and lengths."""
    reqs = {"a": (ids_of(21, 14), (5, 9), 10), "b": (ids_of(22, 17), (2, 12), 9), "c": (ids_of(23, 11), (0, 3), 12)}
    eng = engine(model, chunk=chunk,
                 masks={rid: mask_for(ids, span, k) for rid, (ids, span, _) in reqs.items()})
    plain = ids_of(24, 12)
    eng.add_request("plain", text_of(plain), greedy(6))
    for rid, (ids, _, n) in reqs.items():
        eng.add_request(rid, text_of(ids), greedy(n))
    out = drain(eng)
    for rid, (ids, span, n) in reqs.items():
        assert list(out[rid].outputs[0].token_ids) == reference(model, ids, span, k, n), rid
    assert list(out["plain"].outputs[0].token_ids) == hf_greedy(model, ids_of(24, 12), 6)


def test_the_mask_changes_the_output_and_hides_the_span(model):
    """With the mask on for every token, changing the span's tokens changes nothing; unmasked, it does."""
    ids = ids_of(31, 14)
    other = ids[:5] + [(t + 7) % VOCAB for t in ids[5:9]] + ids[9:]
    outs = {}
    for name, x in (("ids", ids), ("other", other)):
        for k in (0, 50):
            eng = engine(model, masks={"r": mask_for(x, (5, 9), k)})
            eng.add_request("r", text_of(x), greedy(10))
            outs[name, k] = list(drain(eng)["r"].outputs[0].token_ids)
    assert outs["ids", 50] == outs["other", 50]
    assert outs["ids", 0] != outs["other", 0]


def first_new(tokens, start=2):
    """The first place from `start` whose token isn't earlier in the reply."""
    return next(j for j in range(start, len(tokens)) if tokens[j] not in tokens[:j])


def test_the_mask_lifts_at_the_end_of_the_reasoning(model):
    """K = 50, but the token that completes "</think>" lifts it: the next token sees the span."""
    ids, span, n = ids_of(41, 14), (5, 9), 12
    blind = reference(model, ids, span, 50, n)
    j = first_new(blind)
    tok = Stub({blind[j]: "</think>"})
    eng = engine(model, tok, masks={"r": {"k": 50, "span": list(span), "text": tok.decode(ids[5:9])}})
    eng.add_request("r", tok.decode(ids), greedy(n))
    got = list(drain(eng)["r"].outputs[0].token_ids)
    assert got == reference(model, ids, span, j + 1, n)
    assert got[: j + 1] == blind[: j + 1]


def test_the_close_is_found_across_tokens(model):
    """Olmo's "</think>" is 3 tokens: the mask lifts after the last of them."""
    ids, span, n = ids_of(45, 14), (5, 9), 12
    blind = reference(model, ids, span, 50, n)
    j = next(j for j in range(3, n) if blind[j] not in blind[:j] and blind[j - 1] not in blind[: j - 1]
             and blind[j - 1] != blind[j])
    a, b = blind[j - 1], blind[j]
    tok = Stub({a: "</th", b: "ink>"})
    eng = engine(model, tok, masks={"r": {"k": 50, "span": list(span), "text": tok.decode(ids[5:9])}})
    eng.add_request("r", tok.decode(ids), greedy(n))
    assert list(drain(eng)["r"].outputs[0].token_ids) == reference(model, ids, span, j + 1, n)


# ---------------------------------------------------------------- later requests
@pytest.mark.parametrize("k", [9, 2])
def test_a_continuation_resumes_the_state(model, k):
    """Olmo's call quoted in the reasoning: the first request stops at a stop string, the next is the first prompt
    and its text; together they give the uninterrupted masked run, whether the mask is still on when it stops (K = 9)
    or has lifted (K = 2: its first tokens stay blind; 23:53's line)."""
    ids, span, n = ids_of(51, 14), (5, 9), 14
    whole = reference(model, ids, span, k, n)
    j = first_new(whole)
    assert (j + 1 < k) == (k == 9)                                    # on when it stops, or lifted
    tok = Stub({whole[j]: "STOP>"})
    prompt = tok.decode(ids)
    eng = engine(model, tok, masks={"run": {"k": k, "span": list(span), "text": tok.decode(ids[5:9])}})
    eng.add_request("run", prompt, greedy(n, stop=("STOP>",)))
    first = drain(eng)["run"].outputs[0]
    assert first.finish_reason == "stop" and list(first.token_ids) == whole[: j + 1]
    eng.add_request("run#1", prompt + first.text, greedy(n - j - 1))
    assert list(drain(eng)["run#1"].outputs[0].token_ids) == whole[j + 1:]


def test_a_request_after_the_lift_is_unmasked(model):
    ids, span = ids_of(61, 14), (5, 9)
    eng = engine(model, masks={"run": mask_for(ids, span, 2)})
    eng.add_request("run", text_of(ids), greedy(5))
    first = drain(eng)["run"].outputs[0]
    later = ids + list(first.token_ids) + ids_of(62, 4)
    eng.add_request("run#1", text_of(later), greedy(6))
    assert list(drain(eng)["run#1"].outputs[0].token_ids) == hf_greedy(model, later, 6)


@pytest.mark.parametrize("n, lifted", [(3, True), (2, False)])
def test_the_mask_lifts_with_the_kth_token(model, n, lifted):
    """K = 3: after 3 tokens the next would see the span, so a new round is served; after 2 it is refused."""
    ids = ids_of(65, 14)
    eng = engine(model, masks={"run": mask_for(ids, (5, 9), 3)})
    eng.add_request("run", text_of(ids), greedy(n))
    drain(eng)
    later = text_of(ids_of(66, 16))
    if lifted:
        eng.add_request("run#1", later, greedy(4))
        assert list(drain(eng)["run#1"].outputs[0].token_ids) == hf_greedy(model, ids_of(66, 16), 4)
    else:
        with pytest.raises(ValueError, match="while the mask is on"):
            eng.add_request("run#1", later, greedy(4))


def test_a_later_prompt_while_masked_must_continue_the_run(model):
    ids, span = ids_of(71, 14), (5, 9)
    eng = engine(model, masks={"run": mask_for(ids, span, 50)})
    eng.add_request("run", text_of(ids), greedy(3))
    first = drain(eng)["run"].outputs[0]
    with pytest.raises(ValueError, match="while the mask is on"):
        eng.add_request("run#1", text_of(ids_of(72, 20)), greedy(3))
    with pytest.raises(ValueError, match="while the mask is on"):
        eng.add_request("run#1", text_of(ids) + first.text[:-1] + "Q" + text_of(ids_of(73, 3)), greedy(3))


def test_the_span_must_be_where_the_task_says(model):
    ids = ids_of(81, 14)
    eng = engine(model, masks={"r": {"k": 5, "span": [4, 9], "text": text_of(ids[5:9])}})
    with pytest.raises(ValueError, match="span"):
        eng.add_request("r", text_of(ids), greedy(3))


def test_find_span():
    tok = Stub({60: "xyz"})
    assert masked.find_span(tok, "abxyzcd", "ab") == (0, 2)
    assert masked.find_span(tok, "abxyzcd", "y") == (2, 3)            # a token overlapping it counts
    assert masked.find_span(tok, "abxyzcd", "zc") == (2, 4)
    with pytest.raises(ValueError, match="once"):
        masked.find_span(tok, "abcab", "ab")
    with pytest.raises(ValueError, match="once"):
        masked.find_span(tok, "abc", "q")


# ---------------------------------------------------------------- stops and sampling, as vLLM's
def test_stops(model):
    ids = ids_of(91, 12)
    plain = hf_greedy(model, ids, 12)
    j = first_new(plain)
    tok = Stub({plain[j]: "END"}, special=[plain[j]])
    eng = engine(model, tok, eos=(plain[j],))
    eng.add_request("eos", tok.decode(ids), greedy(12))
    o = drain(eng)["eos"].outputs[0]
    assert (o.finish_reason, list(o.token_ids)) == ("stop", plain[: j + 1])
    assert o.text == Stub().decode(plain[:j])                         # the EOS token isn't in the text

    tok = Stub({plain[j]: "<|"})
    eng = engine(model, tok)
    eng.add_request("s", tok.decode(ids), greedy(12, stop=("<",)))
    o = drain(eng)["s"].outputs[0]
    assert (o.finish_reason, list(o.token_ids)) == ("stop", plain[: j + 1])
    assert o.text == tok.decode(plain[:j]) + "<"                      # kept, and cut after it

    eng = engine(model, max_len=len(ids) + 4)
    eng.add_request("m", text_of(ids), greedy(12))
    o = drain(eng)["m"].outputs[0]
    assert (o.finish_reason, len(o.token_ids)) == ("length", 4)       # the context's end
    with pytest.raises(ValueError, match="max_len"):
        eng.add_request("big", text_of(ids_of(92, 40)), greedy(3))


def test_top_k_and_top_p_filter_as_vllm():
    lg = torch.log(torch.tensor([0.5, 0.3, 0.15, 0.05]))
    kept = lambda x: torch.isfinite(x).nonzero().flatten().tolist()  # noqa: E731
    assert kept(masked.filter_logits(lg, 0, 0.75)) == [0, 1]
    assert kept(masked.filter_logits(lg, 0, 1.0)) == [0, 1, 2, 3]
    assert kept(masked.filter_logits(lg, 0, 0.01)) == [0]              # at least one
    assert kept(masked.filter_logits(lg, 0, 0.84)) == [0, 1, 2]
    assert kept(masked.filter_logits(lg, 3, 0.84)) == [0, 1]          # top_k first, then top_p over what's left
    assert kept(masked.filter_logits(torch.tensor([1.0, 2.0, 2.0, 3.0]), 2, 1.0)) == [1, 2, 3]   # ties kept


def test_sampling_is_seeded(model):
    ids = ids_of(101, 12)

    def sample(seed):
        eng = engine(model)
        eng.add_request("r", text_of(ids), masked.Params(temperature=1.0, top_p=1.0, top_k=0, seed=seed,
                                                          max_tokens=10))
        return list(drain(eng)["r"].outputs[0].token_ids)
    assert sample(5) == sample(5)
    assert sample(5) != sample(6)


def test_the_cache_is_allocated_once_for_the_longest_request(model):
    eng = engine(model, slots=3, max_len=100)
    for i, (k, v) in enumerate(eng.cache.layers):
        full = model.config.layer_types[i] == "full_attention"
        assert k.shape == v.shape == (3, 2, 100 if full else WINDOW, 8)


# ---------------------------------------------------------------- gen.py's run loop drives it
def test_gen_run_saves_its_runs(model, tmp_path):
    prompt = text_of(ids_of(111, 12))
    d = {"format": "qwen3", "condition": "none", "messages": [{"role": "user", "content": "q"}], "tools": None,
         "tool": None, "tool_reply": None, "note": False}
    runs = [{"run_id": f"t:qwen3-8b:{i}", "task": "t", "model": "qwen3-8b", "item_id": i, "seed": i,
             "temperature": 0.0, "max_tokens": 6, "prompt": prompt, **({"dialogue": d} if i else {})}
            for i in range(3)]
    llm = masked.MaskedLLM(engine(model), masked.Params(temperature=0.6, top_p=0.95, top_k=20))
    s = gen.run("qwen3-8b", runs, tmp_path, deadline=1e12, drain_min=0, llm=llm, job="j", output_kind="final",
                in_flight=2, render_for=lambda m: (lambda fmt, note, thinking=True: (lambda msgs, tools: prompt)))
    assert (s["finished"], s["errors"], s["requests"]) == (3, 0, 3)
    with gzip.open(tmp_path / "t_qwen3-8b.jj.s0.jsonl.gz", "rt") as f:
        recs = {r["run_id"]: r for r in map(json.loads, f)}
    want = hf_greedy(model, ids_of(111, 12), 6)
    for r in recs.values():
        assert (r["completion_tokens"], r["prompt_tokens"], r["top_k"]) == (6, 12, 20)
        assert r["text"] == text_of(want)
    assert recs["t:qwen3-8b:1"]["dialogue"]["completion_tokens"] == 6


# ---------------------------------------------------------------- gen.py's --engine masked
def masked_runs(model_name="qwen3-8b"):
    ids = ids_of(121, 14)
    prompt = text_of(ids)
    base = {"task": "t", "model": model_name, "item_id": 1, "seed": 0, "temperature": 0.0, "max_tokens": 6,
            "prompt": prompt}
    return ids, [{**base, "run_id": f"t:{model_name}:m", "mask": mask_for(ids, (5, 9), 50)},
                 {**base, "run_id": f"t:{model_name}:p"}]


def test_check_spans_counts_the_runs_whose_span_differs():
    ids, runs = masked_runs()
    assert masked.check_spans(Stub(), runs) == 0
    runs[0]["mask"]["span"] = [4, 9]
    assert masked.check_spans(Stub(), runs) == 1


def test_gen_main_serves_masked_runs_on_the_masked_engine(model, tmp_path, monkeypatch):
    ids, runs = masked_runs()
    tasks = tmp_path / "t.jsonl.gz"
    gen.write_runs(tasks, runs)
    built = {}

    def build(name, masks, slots=masked.SLOTS, **kw):
        built.update(name=name, masks=masks, slots=slots)
        return masked.MaskedLLM(engine(model, masks=masks, slots=slots), masked.Params(top_p=0.95, top_k=20))
    monkeypatch.setattr(masked, "build", build)
    monkeypatch.setenv("SLURM_JOB_ID", "j")
    assert gen.main(["run", "--engine", "masked", "--slots", "3", "--model", "qwen3-8b", "--tasks", str(tasks),
                     "--out", str(tmp_path / "out"), "--deadline", "1e12", "--drain-min", "0"]) == 0
    assert built == {"name": "qwen3-8b", "masks": {"t:qwen3-8b:m": runs[0]["mask"]}, "slots": 3}
    with gzip.open(tmp_path / "out" / "t_qwen3-8b.jj.s0.jsonl.gz", "rt") as f:
        recs = {r["run_id"]: r for r in map(json.loads, f)}
    assert recs["t:qwen3-8b:m"]["text"] == text_of(reference(model, ids, (5, 9), 50, 6))
    assert recs["t:qwen3-8b:p"]["text"] == text_of(hf_greedy(model, ids, 6))
    built.clear()                                       # a second job finds both saved: no engine is built
    assert gen.main(["run", "--engine", "masked", "--model", "qwen3-8b", "--tasks", str(tasks),
                     "--out", str(tmp_path / "out"), "--deadline", "1e12", "--drain-min", "0"]) == 0
    assert built == {}


def test_gen_keeps_masked_runs_and_the_masked_engine_apart(tmp_path):
    ids, runs = masked_runs()
    tasks = tmp_path / "t.jsonl.gz"
    gen.write_runs(tasks, runs)
    argv = ["--model", "qwen3-8b", "--tasks", str(tasks), "--out", str(tmp_path / "o"), "--deadline", "1e12",
            "--drain-min", "0"]
    with pytest.raises(SystemExit, match="masked"):
        gen.main(["run", *argv])                                      # vLLM can't mask
    d = {"format": "qwen3", "condition": "tool_pasted", "messages": [], "tools": None, "tool": None,
         "tool_reply": None, "note": False}
    gen.write_runs(tasks, [{**runs[1], "dialogue": d}])
    with pytest.raises(SystemExit, match="no mask"):
        gen.main(["run", "--engine", "masked", *argv])               # a tool run with nothing to mask


def test_gen_refuses_a_span_that_differs_before_running(model, tmp_path, monkeypatch):
    ids, runs = masked_runs()
    runs[0]["mask"]["span"] = [4, 9]
    tasks = tmp_path / "t.jsonl.gz"
    gen.write_runs(tasks, runs)
    monkeypatch.setattr(masked, "build", lambda name, masks, slots=masked.SLOTS, **kw: masked.MaskedLLM(
        engine(model, masks=masks, slots=slots), masked.Params()))
    with pytest.raises(SystemExit, match="span"):
        gen.main(["run", "--engine", "masked", "--model", "qwen3-8b", "--tasks", str(tasks), "--out",
                  str(tmp_path / "o"), "--deadline", "1e12", "--drain-min", "0"])
    assert not (tmp_path / "o").exists()                              # nothing ran


@pytest.mark.parametrize("q", [1, 3])
def test_grouped_sdpa_is_hfs_sdpa_without_repeating_the_keys(q):
    """Qwen3 8B's 32 query heads over 8 key heads: each key head's 4 query heads read it as 4q query rows, one mask."""
    from transformers.integrations.sdpa_attention import sdpa_attention_forward
    g = torch.Generator().manual_seed(0)
    b, hq, hk, n, d = 2, 8, 2, 11, 4
    query, key, value = (torch.randn(b, h, x, d, generator=g) for h, x in ((hq, q), (hk, n), (hk, n)))
    mask = torch.rand(b, 1, q, n, generator=g) > 0.3
    mask[..., 0] = True
    module = torch.nn.Module()
    module.num_key_value_groups, module.is_causal, module.training = hq // hk, True, False
    want, _ = sdpa_attention_forward(module, query, key, value, mask, scaling=0.5)
    got, _ = masked.grouped_sdpa(module, query, key, value, mask, scaling=0.5)
    assert got.shape == want.shape == (b, q, hq, d)
    assert torch.allclose(got, want, atol=1e-6)


def test_the_engine_attends_with_grouped_sdpa(model):
    eng = engine(model)
    assert eng.model.config._attn_implementation == masked.ATTENTION
    assert model.config._attn_implementation == "sdpa"               # the caller's model is the copy's source

"""Research v2, M3c's engine (designs/M3_blind-first.md, note of Dec 19, 23:44 and its line of 23:53): HF generation
with the tool reply's tokens hidden from new tokens for the first K reasoning tokens, behind the part of vLLM's
interface research_v2/gen.py's run loop uses (add_request, step, has_unfinished_requests, the default sampling
parameters). So F's runs, their rounds (research_v2/rounds.py), saving, drain and job summaries are gen.py's own:

  python research_v2/gen.py run --engine masked --model olmo --tasks FILE --out DIR --deadline EPOCH --drain-min M

The mask. A run's tasks entry names it: mask {"k": K, "span": [a, b], "text": the tool reply as the run shows it}; the
span is the tokens whose characters overlap that text in the first prompt (find_span), found again here and refused
when it differs. A position at or after the span's end attends to the span only from position h on, where
h = (the first prompt's tokens) + K - 1, or the position of the token that completes "</think>" if that comes first.
So the first prompt's tokens after the span never see it, the first K reasoning tokens are generated without it, and
the answer sees it when the reasoning ends sooner (F §3: "the first K reasoning tokens"). hooks.masked_generate
(Dec 13) is the reference while the reasoning is open. K = 0: no mask.

A run's later requests (ids <run_id>#<n>): a continuation (the first prompt and the run's text so far: Olmo's call
quoted in the reasoning) is read by the same rule, position by position, so what was computed blind stays blind;
any other later prompt is served with no mask once the mask has lifted, and refused (ValueError: gen.py ends the run
as an error) while it is on.

The engine. `slots` requests at a time, each in its own row of a cache allocated once for max_len tokens (Olmo's
sliding-window layers keep their last `sliding_window` positions, a ring). A new request is prefilled alone, in chunks
of `chunk` tokens, and joins the next decode step; each step advances every live request one token. Masks are passed
per layer type (bool, True attends), so the model attends as HF's own masks would, plus the span rule; attention is
HF's SDPA without its copy of the keys for each query head (grouped_sdpa, set on the model the engine is given).
Sampling as
vLLM's: the temperature, then top_k, then top_p over what is left, in float32, from a generator seeded with the
request's seed (greedy below 1e-5). A request ends at an EOS id ("stop", the token kept in token_ids, not in the
text), a stop string ("stop", the text cut after it when include_stop_str_in_output, else before), max_tokens or
max_len ("length"). Text is decoded with skip_special_tokens as the request asks. Each request's output is returned
once, when it ends.
"""
import copy
import math
from collections import deque
from types import SimpleNamespace

THINK_CLOSE = "</think>"
ATTENTION = "m3c_sdpa"             # grouped_sdpa, registered with HF's AttentionInterface
SLOTS, CHUNK = 8, 4096
LOOK_BACK = 32                     # tokens decoded to find a stop string or the close as each token arrives
NEVER = 1 << 40                    # h when the span is never hidden


class Params:
    """vLLM's SamplingParams, the fields gen.py sets."""

    def __init__(self, temperature=1.0, top_p=1.0, top_k=0, seed=None, max_tokens=16, stop=None,
                 include_stop_str_in_output=False, output_kind=None, skip_special_tokens=True, logprobs=None):
        self.temperature, self.top_p, self.top_k, self.seed = temperature, top_p, top_k, seed
        self.max_tokens, self.stop, self.include_stop_str_in_output = max_tokens, list(stop or []), \
            include_stop_str_in_output
        self.output_kind, self.skip_special_tokens, self.logprobs = output_kind, skip_special_tokens, logprobs

    def clone(self):
        p = copy.copy(self)
        p.stop = list(self.stop)
        return p


def filter_logits(logits, top_k, top_p):
    """vLLM's apply_top_k_top_p on one row: keep the top_k largest (ties at the k-th kept), then the fewest largest
    whose probability, renormalised over what is left, reaches top_p (at least one); the rest become -inf."""
    import torch
    logits = logits.clone()
    if top_k and 0 < top_k < logits.shape[-1]:
        kth = torch.topk(logits, top_k).values[..., -1:]
        logits = logits.masked_fill(logits < kth, -math.inf)
    if top_p is not None and top_p < 1.0:
        srt, idx = torch.sort(logits, descending=False)
        cum = torch.cumsum(torch.softmax(srt, dim=-1), dim=-1)
        drop = cum <= 1 - top_p
        drop[..., -1] = False
        logits = logits.scatter(-1, idx, srt.masked_fill(drop, -math.inf))
    return logits


def sample(logits, params, generator):
    import torch
    if params.temperature < 1e-5:
        return int(torch.argmax(logits))
    lg = filter_logits(logits.float() / params.temperature, params.top_k, params.top_p)
    return int(torch.multinomial(torch.softmax(lg, dim=-1), 1, generator=generator))


def encode(tok, text):
    enc = tok(text, add_special_tokens=False, return_offsets_mapping=True)
    return list(enc["input_ids"]), [tuple(o) for o in enc["offset_mapping"]]


def span_of(offsets, prompt, text):
    n = prompt.count(text) if text else 0
    if n != 1:
        raise ValueError(f"the tool reply's text is in the prompt {n} times, not once")
    a = prompt.index(text)
    b = a + len(text)
    hit = [i for i, (s, e) in enumerate(offsets) if s < b and e > a]
    return hit[0], hit[-1] + 1


def find_span(tok, prompt, text):
    """The tokens of `prompt` whose characters overlap `text` (which must be in it exactly once): (first, end)."""
    return span_of(encode(tok, prompt)[1], prompt, text)


def check_spans(tok, runs):
    """How many of these runs' masks name a span other than the one found here (or have no single one)."""
    bad = 0
    for r in runs:
        m = r.get("mask")
        if not m:
            continue
        try:
            bad += list(find_span(tok, r["prompt"], m["text"])) != list(m["span"])
        except ValueError:
            bad += 1
    return bad


class SlotCache:
    """The model's past_key_values: one row a slot. Full-attention layers keep every position up to max_len;
    sliding-window layers keep the last `window` (a ring: position p in place p % window; ring_pos says which
    position each place holds, -1 for none). set_prefill / set_decode say what the next forward pass writes."""

    def __init__(self, config, slots, max_len, device, dtype):
        import torch
        n = config.num_hidden_layers
        self.types = list(getattr(config, "layer_types", None) or ["full_attention"] * n)
        heads = config.num_key_value_heads
        dim = getattr(config, "head_dim", None) or config.hidden_size // config.num_attention_heads
        self.window = config.sliding_window if "sliding_attention" in self.types else None
        self.layers = []
        for t in self.types:                     # zeros: a stale or unused place is masked, never NaN
            length = max_len if t == "full_attention" else self.window
            self.layers.append((torch.zeros(slots, heads, length, dim, device=device, dtype=dtype),
                                torch.zeros(slots, heads, length, dim, device=device, dtype=dtype)))
        self.ring_pos = (torch.full((slots, self.window), -1, dtype=torch.long, device=device)
                         if self.window else None)
        self.mode = None

    def set_prefill(self, slot, p0, p1):
        self.mode = ("prefill", slot, p0, p1)

    def set_decode(self, pos, length):
        self.mode = ("decode", pos, length)

    def update(self, key_states, value_states, layer_idx, *args, **kwargs):
        import torch
        k, v = self.layers[layer_idx]
        sliding = self.types[layer_idx] == "sliding_attention"
        if self.mode[0] == "prefill":
            _, slot, p0, p1 = self.mode
            if not sliding:
                k[slot, :, p0:p1] = key_states[0]
                v[slot, :, p0:p1] = value_states[0]
                return k[slot:slot + 1, :, :p1], v[slot:slot + 1, :, :p1]
            kk = torch.cat([k[slot:slot + 1], key_states], dim=2)          # the ring as it was, then the chunk
            vv = torch.cat([v[slot:slot + 1], value_states], dim=2)
            m = min(p1 - p0, self.window)
            places = torch.arange(p1 - m, p1, device=k.device) % self.window
            k[slot][:, places] = key_states[0, :, p1 - p0 - m:]
            v[slot][:, places] = value_states[0, :, p1 - p0 - m:]
            return kk, vv
        _, pos, length = self.mode
        rows = torch.arange(k.shape[0], device=k.device)
        place = pos if not sliding else pos % self.window
        k[rows, :, place] = key_states[:, :, 0]
        v[rows, :, place] = value_states[:, :, 0]
        return (k[:, :, :length], v[:, :, :length]) if not sliding else (k, v)


def grouped_sdpa(module, query, key, value, attention_mask, dropout=0.0, scaling=None, **kwargs):
    """HF's SDPA attention (integrations/sdpa_attention.py) without repeating the keys: HF repeats each key head for
    its query heads whenever a mask is passed on CUDA, a copy of the cache every layer and step (Qwen3 8B: 4 query
    heads a key head). Here a key head's query heads are read as rows of one query (query head h uses key head
    h // groups, as HF's repeat_kv), all under the same mask, so torch's kernel reads the cache once."""
    import torch
    b, hq, q, d = query.shape
    hk = key.shape[1]
    groups = hq // hk
    m = attention_mask
    if m is not None and groups > 1:
        m = m[:, :, None].expand(m.shape[0], m.shape[1], groups, q, m.shape[-1]).reshape(
            m.shape[0], m.shape[1], groups * q, m.shape[-1])
    out = torch.nn.functional.scaled_dot_product_attention(query.reshape(b, hk, groups * q, d), key, value,
                                                           attn_mask=m, dropout_p=0.0, scale=scaling)
    return out.reshape(b, hq, q, d).transpose(1, 2).contiguous(), None


def use_grouped(model):
    from transformers import AttentionInterface
    AttentionInterface.register(ATTENTION, grouped_sdpa)
    model.set_attn_implementation(ATTENTION)


def hide(kv, q, a, b, h):
    """True where query position q may not see key position kv: kv in the span [a, b) and b <= q < h."""
    return (kv >= a) & (kv < b) & (q >= b) & (q < h)


class Engine:
    def __init__(self, model, tokenizer, eos_ids=(), slots=SLOTS, max_len=40960, chunk=CHUNK, masks=None):
        import torch
        self.torch = torch
        use_grouped(model)
        self.model, self.tok, self.eos = model, tokenizer, set(int(x) for x in eos_ids)
        p = next(model.parameters())
        self.device, self.max_len, self.chunk = p.device, max_len, chunk
        self.cache = SlotCache(model.config, slots, max_len, p.device, p.dtype)
        self.slots, self.waiting, self.masks, self.runs = [None] * slots, deque(), masks or {}, {}

    # ---------------------------------------------------------------- requests
    def add_request(self, rid, prompt, params, lora_request=None):
        if lora_request is not None:
            raise ValueError("M3c's engine serves no adapter")
        ids, offsets = encode(self.tok, prompt)
        if len(ids) >= self.max_len:
            raise ValueError(f"the prompt's {len(ids)} tokens reach max_len {self.max_len}")
        run_id, later = rid.split("#")[0], "#" in rid
        spec, span, h = self.masks.get(run_id), None, NEVER
        if spec and spec["k"] > 0:
            if not later:
                got = span_of(offsets, prompt, spec["text"])
                if list(got) != list(spec["span"]):
                    raise ValueError(f"the tool reply's span {list(got)} here isn't the task's {spec['span']}")
                st = {"prompt": prompt, "ids": ids, "span": got, "h": len(ids) + spec["k"] - 1, "text": "",
                      "lifted": False}
                self.runs[run_id] = st
            else:
                st = self.runs.get(run_id)
                if st is None:
                    raise ValueError(f"{rid}: a later request of a run whose first wasn't served here")
                b = st["span"][1]
                if prompt != st["prompt"] + st["text"] or ids[:b] != st["ids"][:b]:
                    if not st["lifted"]:
                        raise ValueError(f"{rid}: a later prompt while the mask is on isn't the first prompt and "
                                         "the run's text")
                    st = None                    # a new round after the lift: no mask
            if st is not None:
                span, h = st["span"], st["h"]
        g = None
        if params.temperature >= 1e-5:
            g = self.torch.Generator(device=self.device)
            g.manual_seed(int(params.seed or 0))
        self.waiting.append(SimpleNamespace(rid=rid, run=run_id, ids=ids, params=params, gen=[], span=span, h=h,
                                            g=g, finish=None, cut=None))

    def has_unfinished_requests(self):
        return bool(self.waiting) or any(s is not None for s in self.slots)

    # ---------------------------------------------------------------- one step
    def step(self):
        done = []
        for s in range(len(self.slots)):
            while self.slots[s] is None and self.waiting:
                r = self.waiting.popleft()
                logits = self._prefill(s, r)
                if self._append(r, sample(logits, r.params, r.g)):
                    done.append(self._output(r))
                else:
                    self.slots[s] = r
        live = [s for s, r in enumerate(self.slots) if r is not None]
        if live:
            logits = self._decode()
            for s in live:
                r = self.slots[s]
                if self._append(r, sample(logits[s], r.params, r.g)):
                    done.append(self._output(r))
                    self.slots[s] = None
        return done

    def _span(self, r):
        a, b = r.span if r.span else (0, 0)
        return a, b, r.h

    def _prefill(self, slot, r):
        torch, c = self.torch, self.cache
        ids = torch.tensor([r.ids], device=self.device)
        a, b, h = self._span(r)
        if c.ring_pos is not None:
            c.ring_pos[slot] = -1
        out = None
        for p0 in range(0, len(r.ids), self.chunk):
            p1 = min(len(r.ids), p0 + self.chunk)
            q = torch.arange(p0, p1, device=self.device)[:, None]
            kv = torch.arange(p1, device=self.device)[None, :]
            full = (kv <= q) & ~hide(kv, q, a, b, h)
            masks = {"full_attention": full[None, None]}
            if c.window:
                kvp = torch.cat([c.ring_pos[slot], torch.arange(p0, p1, device=self.device)])[None, :]
                slide = (kvp >= 0) & (kvp <= q) & (kvp > q - c.window) & ~hide(kvp, q, a, b, h)
                masks["sliding_attention"] = slide[None, None]
            c.set_prefill(slot, p0, p1)
            with torch.no_grad():
                out = self.model(input_ids=ids[:, p0:p1], position_ids=torch.arange(p0, p1, device=self.device)[None],
                                 attention_mask=masks, past_key_values=c, use_cache=True, logits_to_keep=1)
            if c.window:
                m = min(p1 - p0, c.window)
                pos = torch.arange(p1 - m, p1, device=self.device)
                c.ring_pos[slot, pos % c.window] = pos
        return out.logits[0, -1].float()

    def _decode(self):
        torch, c = self.torch, self.cache
        n = len(self.slots)
        tok, pos, span = [0] * n, [0] * n, [(0, 0, 0)] * n
        for s, r in enumerate(self.slots):
            if r is not None:
                tok[s], pos[s], span[s] = r.gen[-1], len(r.ids) + len(r.gen) - 1, self._span(r)
        dev = self.device
        tok_t = torch.tensor(tok, device=dev)[:, None]
        pos_t = torch.tensor(pos, device=dev)
        a, b, h = (torch.tensor(x, device=dev)[:, None] for x in zip(*span))
        q = pos_t[:, None]
        length = max(pos) + 1
        kv = torch.arange(length, device=dev)[None, :]
        full = (kv <= q) & ~hide(kv, q, a, b, h)
        masks = {"full_attention": full[:, None, None]}
        if c.window:
            c.ring_pos[torch.arange(n, device=dev), pos_t % c.window] = pos_t
            kvp = c.ring_pos
            slide = (kvp >= 0) & (kvp <= q) & (kvp > q - c.window) & ~hide(kvp, q, a, b, h)
            masks["sliding_attention"] = slide[:, None, None]
        c.set_decode(pos_t, length)
        with torch.no_grad():
            out = self.model(input_ids=tok_t, position_ids=pos_t[:, None], attention_mask=masks, past_key_values=c,
                             use_cache=True, logits_to_keep=1)
        return out.logits[:, -1].float()

    # ---------------------------------------------------------------- a token arrives
    def _append(self, r, t):
        """Adds token t; True when the request has ended."""
        r.gen.append(t)
        p = len(r.ids) + len(r.gen) - 1                     # its position
        window = None
        if r.span and p < r.h:
            window = self.tok.decode(r.gen[-LOOK_BACK:], skip_special_tokens=r.params.skip_special_tokens)
            if THINK_CLOSE in window:
                r.h = p                                     # the reasoning has closed: the next token sees the span
        if t in self.eos:
            r.finish = "stop"
        elif r.params.stop:
            window = window if window is not None else self.tok.decode(
                r.gen[-LOOK_BACK:], skip_special_tokens=r.params.skip_special_tokens)
            if any(x in window for x in r.params.stop):
                r.finish = "stop"
                r.cut = True
        if r.finish is None and (len(r.gen) >= r.params.max_tokens or p + 1 >= self.max_len):
            r.finish = "length"
        return r.finish is not None

    def _output(self, r):
        text = self.tok.decode(r.gen, skip_special_tokens=r.params.skip_special_tokens)
        if r.cut:
            at = min((text.find(x), x) for x in r.params.stop if x in text)
            text = text[:at[0] + (len(at[1]) if r.params.include_stop_str_in_output else 0)]
        st = self.runs.get(r.run) if r.span else None
        if st is not None:
            st["text"] += text
            st["h"] = min(st["h"], r.h)
            st["lifted"] = st["lifted"] or len(r.ids) + len(r.gen) > r.h
        return SimpleNamespace(request_id=r.rid, prompt_token_ids=list(r.ids), finished=True,
                               outputs=[SimpleNamespace(text=text, token_ids=list(r.gen), finish_reason=r.finish,
                                                        logprobs=None)])


class MaskedLLM:
    """What gen.run reads from vLLM's LLM: llm_engine and get_default_sampling_params()."""

    def __init__(self, engine, defaults):
        self.llm_engine, self._defaults = engine, defaults

    def get_default_sampling_params(self):
        return self._defaults.clone()


def build(model_name, masks, slots=SLOTS, max_len=40960, chunk=CHUNK, device="cuda", dtype="bf16"):
    """The engine on Sol: the snapshot gen.py serves (research_v2/bench.MODELS), bf16, SDPA; the sampling defaults
    and EOS ids from its generation_config, as vLLM reads them."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig
    from research_v2.bench import MODELS
    from research_v2.train_lora import snapshot
    m = MODELS[model_name]
    path = snapshot(repo=m["repo"], revision=m["revision"])
    td = {"bf16": torch.bfloat16, "fp32": torch.float32}[dtype]
    model = AutoModelForCausalLM.from_pretrained(path, dtype=td, attn_implementation="sdpa").to(device).eval()
    tok = AutoTokenizer.from_pretrained(path)
    gc = GenerationConfig.from_pretrained(path)
    eos = gc.eos_token_id if isinstance(gc.eos_token_id, list) else [gc.eos_token_id]
    if tok.eos_token_id is not None and tok.eos_token_id not in eos:
        eos = [*eos, tok.eos_token_id]
    defaults = Params(temperature=gc.temperature if gc.temperature is not None else 1.0,
                      top_p=gc.top_p if gc.top_p is not None else 1.0, top_k=gc.top_k or 0)
    return MaskedLLM(Engine(model, tok, eos, slots, max_len, chunk, masks), defaults)

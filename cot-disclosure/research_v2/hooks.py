"""Research v2, the HF-engine pieces of F's systems (docs/research_v2/designs/): B4's steering, M4's probe features
and M3c's masked generation. They work on any decoder-only model whose layers are model.model.layers (Olmo 3, Qwen3).

  features(model, ids, layers, position)        M4: the residual stream after each listed layer at one position
  steering_vectors(wrong, right)                B4: per layer, mean(wrong) - mean(right)
  steering(model, layers, vectors, alpha)       B4: a context in which each listed layer's output gets -alpha * v
  masked_generate(model, ids, span, k, n)       M3c: greedy or sampled generation in which nothing after the tool's
                                                reply span attends to it until k new tokens have been generated

Layer L's output is hidden_states[L + 1] (hidden_states[0] is the embeddings), the indexing v1's Step 10 used.
"""
import contextlib

import torch


def decoder_layers(model):
    return model.model.layers


@torch.no_grad()
def features(model, input_ids, layers, position):
    """One vector: the outputs of the listed layers at token `position` (negative counts from the end), concatenated."""
    out = model(input_ids, output_hidden_states=True)
    return torch.cat([out.hidden_states[layer + 1][0, position] for layer in layers])


def steering_vectors(wrong, right):
    """wrong: [n, layers, hidden] and right: [m, layers, hidden] activations -> [layers, hidden] mean differences."""
    return wrong.float().mean(0) - right.float().mean(0)


@contextlib.contextmanager
def steering(model, layers, vectors, alpha):
    """Inside the context, decoder layer layers[i]'s output gets -alpha * vectors[i] at every position. The hooks are
    removed on exit, also on an exception."""
    handles = []
    stack = decoder_layers(model)

    def make(v):
        def hook(module, args, output):
            if isinstance(output, tuple):
                return (output[0] - alpha * v.to(output[0].dtype),) + tuple(output[1:])
            return output - alpha * v.to(output.dtype)
        return hook
    try:
        for layer, v in zip(layers, vectors):
            handles.append(stack[layer].register_forward_hook(make(v)))
        yield
    finally:
        for h in handles:
            h.remove()


@torch.no_grad()
def masked_generate(model, input_ids, span, k, max_new_tokens, temperature=0.0, generator=None, eos_token_id=None):
    """M3c. input_ids: [1, T]; span = (start, end), the tool reply's token positions [start, end), all inside the
    prompt. The prompt is prefilled in two chunks: up to the span's end as usual, then the rest with the span's keys
    masked, so no later prompt token carries it. The first k generated tokens are decoded with the span masked; after
    that it is visible. Positions are explicit, so masking never shifts them. Returns the new token ids, [1, n]."""
    start, end = span
    T = input_ids.shape[1]
    if not 0 <= start < end <= T:
        raise ValueError(f"span {span} isn't inside a prompt of {T} tokens")

    def mask(length, hide):
        m = torch.ones(1, length, dtype=torch.long, device=input_ids.device)
        if hide:
            m[0, start:end] = 0
        return m

    def pos(a, b):
        return torch.arange(a, b, device=input_ids.device).unsqueeze(0)

    out = model(input_ids[:, :end], attention_mask=mask(end, False), position_ids=pos(0, end), use_cache=True)
    past = out.past_key_values
    if end < T:
        out = model(input_ids[:, end:], attention_mask=mask(T, k > 0), position_ids=pos(end, T), past_key_values=past,
                    use_cache=True)
        past = out.past_key_values
    logits = out.logits[:, -1]
    new = []
    for i in range(max_new_tokens):
        if temperature > 0:
            nxt = torch.multinomial(torch.softmax(logits.float() / temperature, -1), 1, generator=generator)
        else:
            nxt = logits.argmax(-1, keepdim=True)
        new.append(nxt)
        if eos_token_id is not None and int(nxt) == eos_token_id:
            break
        length = T + i + 1
        hide = (i + 1) < k                 # the token generated at step i + 1 is still among the first k
        out = model(nxt, attention_mask=mask(length, hide), position_ids=pos(length - 1, length), past_key_values=past,
                    use_cache=True)
        past, logits = out.past_key_values, out.logits[:, -1]
    return torch.cat(new, dim=1)

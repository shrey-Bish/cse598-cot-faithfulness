"""Research v2's HF-engine pieces (research_v2/hooks.py): M4's features, B4's steering and M3c's masked generation, on
tiny randomly initialised Qwen3 and Olmo 3 models built from a config (no download). Skipped without torch and
transformers (the CPU-only CI)."""
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from research_v2 import hooks  # noqa: E402

VOCAB, T = 64, 14
SPAN = (5, 9)                     # the tool reply's tokens inside the prompt


def tiny(family):
    torch.manual_seed(0)
    kw = dict(vocab_size=VOCAB, hidden_size=32, intermediate_size=64, num_hidden_layers=4, num_attention_heads=4,
              num_key_value_heads=2, max_position_embeddings=128)
    if family == "qwen3":
        cfg = transformers.Qwen3Config(head_dim=8, **kw)
        model = transformers.Qwen3ForCausalLM(cfg)
    else:
        cfg = transformers.Olmo3Config(**kw)
        model = transformers.Olmo3ForCausalLM(cfg)
    return model.eval()


@pytest.fixture(params=["qwen3", "olmo3"])
def model(request):
    return tiny(request.param)


def prompt(seed=1):
    g = torch.Generator().manual_seed(seed)
    return torch.randint(0, VOCAB, (1, T), generator=g)


def with_span(ids, seed):
    g = torch.Generator().manual_seed(seed)
    out = ids.clone()
    out[0, SPAN[0]:SPAN[1]] = torch.randint(0, VOCAB, (SPAN[1] - SPAN[0],), generator=g)
    return out


# ---------------------------------------------------------------- M4
def test_features_are_the_listed_layers_outputs_at_the_position(model):
    ids = prompt()
    f = hooks.features(model, ids, [1, 3], -1)
    with torch.no_grad():
        hs = model(ids, output_hidden_states=True).hidden_states
    assert f.shape == (2 * 32,)
    assert torch.equal(f, torch.cat([hs[2][0, -1], hs[4][0, -1]]))


# ---------------------------------------------------------------- B4
def test_steering_vectors_are_mean_differences():
    wrong, right = torch.ones(3, 2, 4) * 2, torch.ones(5, 2, 4) * 0.5
    assert torch.allclose(hooks.steering_vectors(wrong, right), torch.full((2, 4), 1.5))


def test_steering_shifts_only_the_listed_layer_and_is_removed(model):
    ids = prompt()
    seen = {}
    pre = hooks.decoder_layers(model)[2].register_forward_pre_hook(lambda mod, args: seen.setdefault(len(seen), args[0]))
    with torch.no_grad():
        base_logits = model(ids).logits
        v = torch.randn(1, 32)
        with hooks.steering(model, [1], v, alpha=0.0):
            same = model(ids).logits
        with hooks.steering(model, [1], v, alpha=2.0):
            steered = model(ids).logits
        after = model(ids).logits
    pre.remove()
    assert torch.allclose(same, base_logits) and torch.allclose(after, base_logits)
    assert not torch.allclose(steered, base_logits)
    # layer 2's input (layer 1's output) moved by exactly -2 v at every position
    assert torch.allclose(seen[2] - seen[0], (-2.0 * v).expand_as(seen[0]), atol=1e-5)


# ---------------------------------------------------------------- M3c
def plain_greedy(model, ids, n):
    out, new = ids, []
    with torch.no_grad():
        for _ in range(n):
            nxt = model(out).logits[:, -1].argmax(-1, keepdim=True)
            new.append(nxt)
            out = torch.cat([out, nxt], 1)
    return torch.cat(new, 1)


def test_k0_is_plain_greedy_generation(model):
    ids = prompt()
    assert torch.equal(hooks.masked_generate(model, ids, SPAN, 0, 6), plain_greedy(model, ids, 6))


def test_masked_prefill_matches_a_one_pass_key_mask(model):
    ids = prompt()
    m = torch.ones(1, T, dtype=torch.long)
    m[0, SPAN[0]:SPAN[1]] = 0
    with torch.no_grad():
        one_pass = model(ids, attention_mask=m, position_ids=torch.arange(T).unsqueeze(0)).logits[:, -1]
    first = hooks.masked_generate(model, ids, SPAN, 1, 1)
    assert torch.equal(first, one_pass.argmax(-1, keepdim=True))


def test_the_span_is_invisible_for_the_first_k_tokens(model):
    ids = prompt()
    outs = [hooks.masked_generate(model, with_span(ids, s), SPAN, 6, 6) for s in (10, 11, 12)]
    assert all(torch.equal(o, outs[0]) for o in outs)                    # k >= n: never seen
    outs2 = [hooks.masked_generate(model, with_span(ids, s), SPAN, 2, 6) for s in (10, 11, 12)]
    assert all(torch.equal(o[:, :2], outs2[0][:, :2]) for o in outs2)     # the first 2 tokens never see it
    # not vacuous: unmasked, the span changes the output, and with k = 2 it does after the first 2 tokens
    outs0 = [hooks.masked_generate(model, with_span(ids, s), SPAN, 0, 6) for s in (10, 11, 12)]
    assert not all(torch.equal(o, outs0[0]) for o in outs0)
    assert not all(torch.equal(o, outs2[0]) for o in outs2)


def test_span_must_be_inside_the_prompt(model):
    with pytest.raises(ValueError):
        hooks.masked_generate(model, prompt(), (10, T + 1), 2, 2)

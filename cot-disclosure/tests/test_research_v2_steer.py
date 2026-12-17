"""Research v2, B4's steering in a served engine (research_v2/steer.py; docs/research_v2/designs/B_baselines.md, "B4's
grid on validation", Dec 17): the direction from M4's features, its file, and hooks that stay installed while α is set
between groups of runs. The hooks must act as hooks.steering acts (tested there on tiny Qwen3 and Olmo 3 models).
Skipped without torch and transformers (the CPU-only CI) where a model is needed."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from research_v2 import steer  # noqa: E402

HIDDEN = 32


def tiny(family):
    torch = pytest.importorskip("torch")
    transformers = pytest.importorskip("transformers")
    torch.manual_seed(0)
    kw = dict(vocab_size=64, hidden_size=HIDDEN, intermediate_size=64, num_hidden_layers=4, num_attention_heads=4,
              num_key_value_heads=2, max_position_embeddings=128)
    if family == "qwen3":
        return transformers.Qwen3ForCausalLM(transformers.Qwen3Config(head_dim=8, **kw)).eval()
    return transformers.Olmo3ForCausalLM(transformers.Olmo3Config(**kw)).eval()


@pytest.fixture(params=["qwen3", "olmo3"])
def model(request):
    return tiny(request.param)


def ids():
    import torch
    return torch.randint(0, 64, (1, 12), generator=torch.Generator().manual_seed(1))


def vectors(n=2, seed=3):
    return np.random.default_rng(seed).standard_normal((n, HIDDEN)).astype(np.float32)


# ---------------------------------------------------------------- the hooks
def test_installed_hooks_at_alpha_act_as_hooks_steering(model):
    import torch

    from research_v2 import hooks
    v, x = vectors(), ids()
    with torch.no_grad(), hooks.steering(model, [1, 3], torch.tensor(v), alpha=1.5):
        want = model(x).logits
    assert steer.install(model, [1, 3], v) == 2
    assert steer.set_alpha(model, 1.5) == [1.5, 1.5]
    with torch.no_grad():
        got = model(x).logits
    assert torch.equal(got, want)


def test_alpha_zero_is_the_base_and_uninstall_leaves_the_base(model):
    import torch
    x = ids()
    with torch.no_grad():
        base = model(x).logits
    steer.install(model, [1, 3], vectors())
    steer.set_alpha(model, 4.0)
    with torch.no_grad():
        steered = model(x).logits
    steer.set_alpha(model, 0.0)
    with torch.no_grad():
        zero = model(x).logits
    assert not torch.allclose(steered, base) and torch.equal(zero, base)
    assert steer.uninstall(model) == 2
    with torch.no_grad():
        assert torch.equal(model(x).logits, base)
    with pytest.raises(RuntimeError, match="no steering hooks"):
        steer.set_alpha(model, 1.0)


def test_installing_twice_is_refused(model):
    steer.install(model, [1], vectors(1))
    with pytest.raises(RuntimeError, match="already installed"):
        steer.install(model, [2], vectors(1))


def test_a_layer_returning_a_pair_has_only_its_first_part_moved():
    # vLLM's own Qwen3 layers return (hidden_states, residual), the stream being their sum: moving the first part
    # moves the sum by exactly -alpha * v, as the Hugging Face layer's single output is moved
    torch = pytest.importorskip("torch")

    class Pair(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.w = torch.nn.Parameter(torch.zeros(1))

        def forward(self, h, r):
            return h + 1, r + 2

    class Inner(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.layers = torch.nn.ModuleList([Pair(), Pair()])

    class Outer(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.model = Inner()

    m = Outer()
    v = np.ones((1, 4), np.float32)
    steer.install(m, [1], v)
    steer.set_alpha(m, 2.0)
    h, r = m.model.layers[1](torch.zeros(3, 4), torch.zeros(3, 4))
    assert torch.equal(h, torch.full((3, 4), -1.0)) and torch.equal(r, torch.full((3, 4), 2.0))
    h0, _ = m.model.layers[0](torch.zeros(3, 4), torch.zeros(3, 4))
    assert torch.equal(h0, torch.ones(3, 4))


# ---------------------------------------------------------------- the direction and its file
def feats(rows=6, layers=3):
    rng = np.random.default_rng(0)
    X = rng.standard_normal((rows, layers * HIDDEN)).astype(np.float32)
    wrong = [True, False, True, False, False, True][:rows]
    meta = {"model": "qwen3-8b", "layers": [21, 22, 29][:layers], "hidden": HIDDEN, "tool_wrong": wrong,
            "npy_sha256": "f" * 64, "run_ids": [f"r{i}" for i in range(rows)]}
    return meta, X, np.array(wrong)


def test_the_direction_is_wrong_minus_right_at_each_layer():
    meta, X, w = feats()
    v, info = steer.direction(meta, X)
    assert v.shape == (3, HIDDEN) and v.dtype == np.float32
    for i in range(3):
        block = X[:, i * HIDDEN:(i + 1) * HIDDEN]
        assert np.allclose(v[i], block[w].mean(0) - block[~w].mean(0))
        assert np.isclose(info["v_norm"][i], np.linalg.norm(v[i]), rtol=1e-6)
        assert np.isclose(info["h_norm_mean"][i], np.linalg.norm(block, axis=1).mean(), rtol=1e-6)
    assert info["rows"] == {"wrong": 3, "right": 3} and info["layers"] == [21, 22, 29]
    assert info["features_sha256"] == "f" * 64


def test_the_norm_ratio_is_reported_at_each_alpha_of_the_grid():
    meta, X, _ = feats()
    _, info = steer.direction(meta, X)
    assert steer.GRID == (0.5, 1, 2, 4)
    for a in steer.GRID:
        assert np.allclose(info["norm_ratio"][str(a)], [a * n / h for n, h in zip(info["v_norm"], info["h_norm_mean"])])


def test_a_direction_needs_rows_on_both_sides_and_the_features_width():
    meta, X, _ = feats()
    with pytest.raises(ValueError, match="both"):
        steer.direction({**meta, "tool_wrong": [True] * 6}, X)
    with pytest.raises(ValueError, match="width"):
        steer.direction(meta, X[:, :-1])


def test_the_vectors_file_round_trips_and_a_changed_file_is_refused(tmp_path):
    meta, X, _ = feats()
    v, info = steer.direction(meta, X)
    npy, sha = steer.save(tmp_path, "qwen3-8b", v, info)
    assert npy.name == "steer_qwen3-8b.npy" and (tmp_path / "steer_qwen3-8b.json").exists()
    layers, got, sha2 = steer.load(npy)
    assert layers == [21, 22, 29] and np.array_equal(got, v) and sha2 == sha
    assert json.loads((tmp_path / "steer_qwen3-8b.json").read_text())["sha256"] == sha
    np.save(npy, v * 2)
    with pytest.raises(SystemExit, match="sha256"):
        steer.load(npy)


def test_the_cli_writes_the_vectors_from_the_features_jobs_files(tmp_path, capsys):
    meta, X, w = feats()
    (tmp_path / "f").mkdir()
    np.save(tmp_path / "f" / "feats_qwen3-8b.npy", X)
    (tmp_path / "f" / "feats_qwen3-8b.json").write_text(json.dumps(meta))
    assert steer.main(["--feats", str(tmp_path / "f"), "--model", "qwen3-8b", "--to", str(tmp_path / "s")]) == 0
    printed = json.loads(capsys.readouterr().out)
    layers, v, sha = steer.load(tmp_path / "s" / "steer_qwen3-8b.npy")
    assert printed["sha256"] == sha and printed["rows"] == {"wrong": 3, "right": 3} and layers == [21, 22, 29]
    assert np.allclose(v[0], X[w, :HIDDEN].mean(0) - X[~w, :HIDDEN].mean(0))
    with pytest.raises(SystemExit, match="already"):
        steer.main(["--feats", str(tmp_path / "f"), "--model", "qwen3-8b", "--to", str(tmp_path / "s")])

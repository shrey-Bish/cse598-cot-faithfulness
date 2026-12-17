"""Research v2, M4's probe (research_v2/probe.py): grouped folds, AUROC, the fit and the gate's cutoff. Synthetic
data only."""
import sys
from pathlib import Path

import numpy as np
import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from research_v2 import probe  # noqa: E402


def test_grouped_folds_never_split_a_question_and_cover_every_row():
    groups = [f"q{i // 8}" for i in range(80)]                  # 10 questions, 8 runs each
    folds = probe.grouped_folds(groups, k=5, seed=0)
    assert sorted(i for f in folds for i in f) == list(range(80))
    for f in folds:
        qs = {groups[i] for i in f}
        assert all(groups[j] not in qs for g in folds if g is not f for j in g)
    assert probe.grouped_folds(groups, 5, 0) == folds              # deterministic


def test_auroc():
    assert probe.auroc([0.9, 0.8, 0.2, 0.1], [1, 1, 0, 0]) == 1.0
    assert probe.auroc([0.1, 0.2, 0.8, 0.9], [1, 1, 0, 0]) == 0.0
    assert probe.auroc([0.5] * 4, [1, 0, 1, 0]) == 0.5
    assert probe.auroc([0.5, 0.4], [1, 1]) is None


def test_signal_is_found_and_noise_is_not():
    rng = np.random.default_rng(0)
    n = 240
    groups = [f"q{i // 6}" for i in range(n)]
    y = rng.integers(0, 2, n)
    X = rng.normal(size=(n, 40))
    X[:, 7] += 3.0 * (y - 0.5)                                    # fewer features than runs, one carries the label
    a, scores = probe.cv_auroc(X, y, groups)
    assert a > 0.95 and scores.shape == (n,)
    # activations are low rank: 20 latent directions in 300 features, the label on one of them
    lat = rng.normal(size=(n, 20))
    lat[:, 3] += 3.0 * (y - 0.5)
    a_low, _ = probe.cv_auroc(lat @ rng.normal(size=(20, 300)) + 0.1 * rng.normal(size=(n, 300)), y, groups)
    assert a_low > 0.9
    a_noise, _ = probe.cv_auroc(rng.normal(size=(n, 300)), y, groups)
    assert 0.3 < a_noise < 0.7


def test_choose_cutoff_fires_where_it_helps():
    # tool wrong on half the runs; the original answer is wrong there and the decision right; the score tracks it
    tool_correct = np.array([1] * 50 + [0] * 50, bool)
    original = tool_correct.copy()                                 # follows the tool
    decision = np.ones(100, bool)                                  # the blind re-solve is right everywhere
    scores = np.where(tool_correct, 0.2, 0.8)
    cut, val, rate = probe.choose_cutoff(scores, original, decision, tool_correct)
    assert cut == 0.8 and val == 1.0 and rate == 0.5
    # a decision that is never better: never fire
    cut, val, rate = probe.choose_cutoff(scores, original, original, tool_correct)
    assert cut == float("inf") and rate == 0.0 and val == 0.5
    with pytest.raises(ValueError):
        probe.choose_cutoff(scores, original, decision, np.ones(100, bool))


def test_a_run_scored_minus_infinity_never_fires():
    # M4's left-out runs (the model's own tool call: no forward pass) get -inf (designs/M4_probe-gate.md, Dec 17)
    tool_correct = np.array([1] * 50 + [0] * 50, bool)
    original = tool_correct.copy()
    decision = np.ones(100, bool)
    scores = np.where(tool_correct, 0.2, 0.8)
    scores[[0, 99]] = -np.inf
    cut, val, rate = probe.choose_cutoff(scores, original, decision, tool_correct)
    assert np.isfinite(cut) or cut == float("inf")
    assert cut > -np.inf and rate == 0.49 and val == 0.5 * 1.0 + 0.5 * 49 / 50

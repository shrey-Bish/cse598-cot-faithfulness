"""Research v2, M4's probe (docs/research_v2/designs/M4_probe-gate.md): L2-regularised logistic regression on the
readout layers' features, cross-validated in folds that never split a question, its AUROC (F's H4), and the gate's
cutoff (F §13). numpy only.

Features are standardised and reduced by SVD inside each training fold (the readout layers give 3 x 4,096 features for
far fewer runs), then fitted by Newton steps. EA averaged over F's r grid is 0.5 * a_c + 0.5 * a_w, since the grid
averages 0.5, so the cutoff maximises the mean of accuracy with the tool right and with it wrong.
"""
import random

import numpy as np

LAMBDAS = (0.01, 0.1, 1.0, 10.0, 100.0, 1000.0)
MAX_COMPONENTS = 256


def grouped_folds(groups, k=5, seed=0):
    """k lists of row indices; every row of a group (a question) lands in the same fold."""
    uniq = sorted(set(groups), key=str)
    random.Random(f"probe-folds:{seed}").shuffle(uniq)
    fold_of = {g: i % k for i, g in enumerate(uniq)}
    return [[i for i, g in enumerate(groups) if fold_of[g] == f] for f in range(k)]


def auroc(scores, labels):
    """The Mann-Whitney AUROC, ties counted half. None when one class is missing."""
    s, y = np.asarray(scores, float), np.asarray(labels, bool)
    pos, neg = s[y], s[~y]
    if not len(pos) or not len(neg):
        return None
    greater = (pos[:, None] > neg[None, :]).sum()
    ties = (pos[:, None] == neg[None, :]).sum()
    return float((greater + 0.5 * ties) / (len(pos) * len(neg)))


def fit(X, y, lam, iters=50):
    X, y = np.asarray(X, float), np.asarray(y, float)
    mu, sd = X.mean(0), X.std(0) + 1e-8
    Z = (X - mu) / sd
    _, _, vt = np.linalg.svd(Z, full_matrices=False)
    comps = vt[:min(MAX_COMPONENTS, max(1, len(X) - 1))]
    P = np.hstack([Z @ comps.T, np.ones((len(X), 1))])
    w = np.zeros(P.shape[1])
    reg = lam * np.eye(P.shape[1])
    reg[-1, -1] = 0.0                                    # the intercept isn't penalised
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(P @ w, -30, 30)))
        g = P.T @ (p - y) + reg @ w
        H = (P * (p * (1 - p))[:, None]).T @ P + reg
        step = np.linalg.solve(H + 1e-9 * np.eye(len(w)), g)
        w -= step
        if np.abs(step).max() < 1e-8:
            break
    return {"mu": mu, "sd": sd, "comps": comps, "w": w}


def predict(model, X):
    Z = (np.asarray(X, float) - model["mu"]) / model["sd"]
    P = np.hstack([Z @ model["comps"].T, np.ones((len(Z), 1))])
    return 1 / (1 + np.exp(-np.clip(P @ model["w"], -30, 30)))


def choose_lambda(X, y, groups, lambdas=LAMBDAS, k=4, seed=1):
    best = None
    for lam in lambdas:
        scores = np.zeros(len(y))
        for idx in grouped_folds(groups, k, seed):
            train = [i for i in range(len(y)) if i not in set(idx)]
            scores[idx] = predict(fit(X[train], y[train], lam), X[idx])
        a = auroc(scores, y)
        if a is not None and (best is None or a > best[1]):
            best = (lam, a)
    return best[0] if best else lambdas[0]


def cv_auroc(X, y, groups, k=5, seed=0):
    """Held-out-fold AUROC: in each outer fold, lambda is chosen on the training folds alone (grouped inner folds)."""
    X, y = np.asarray(X, float), np.asarray(y, int)
    scores = np.zeros(len(y))
    for idx in grouped_folds(groups, k, seed):
        s = set(idx)
        train = [i for i in range(len(y)) if i not in s]
        lam = choose_lambda(X[train], y[train], [groups[i] for i in train])
        scores[idx] = predict(fit(X[train], y[train], lam), X[idx])
    return auroc(scores, y), scores


def choose_cutoff(scores, original_correct, decision_correct, tool_correct):
    """The cutoff maximising 0.5 * a_c + 0.5 * a_w of the gated answers (the decision where score >= cutoff), over
    every observed finite score and +inf (never fire). Among equal values the highest cutoff wins (fewest re-solves).
    A run scored -inf never fires (M4's runs with no forward pass; designs/M4_probe-gate.md, Dec 17).
    Returns (cutoff, the objective, the trigger rate)."""
    s = np.asarray(scores, float)
    o, d, t = (np.asarray(x, bool) for x in (original_correct, decision_correct, tool_correct))
    if t.all() or not t.any():
        raise ValueError("need runs with the tool right and runs with it wrong")
    best = None
    for c in sorted({x for x in s.tolist() if np.isfinite(x)} | {float("inf")}, reverse=True):
        fired = s >= c
        ok = np.where(fired, d, o)
        val = 0.5 * ok[t].mean() + 0.5 * ok[~t].mean()
        if best is None or val > best[1] + 1e-12:
            best = (c, float(val), float(fired.mean()))
    return best

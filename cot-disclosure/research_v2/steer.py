"""Research v2, B4's steering in a served engine (docs/research_v2/designs/B_baselines.md, "B4's grid on validation",
Dec 17). B4 is B0's input with -alpha * v_L added to each readout layer's output at every position (hooks.steering's
hook). Here the hooks stay installed while alpha is set between groups of runs, so one vLLM engine (enforce_eager: no
compilation, no CUDA graphs, so Python hooks run) serves every alpha of its shard: gen.py installs them in the engine's
own process with LLM.apply_model(functools.partial(install, ...)), then sets alpha before each group.

  direction(meta, X)        per layer, mean(wrong-tool rows) - mean(right-tool rows) of M4's features (feats.py), float32;
                            with the numbers reported beside it (norms, each alpha's norm ratio; never used to choose)
  save(to, model, v, info)  steer_<model>.npy and its JSON (the vectors' sha256, which each B4 run carries)
  load(npy)                 (layers, vectors, sha256), refused when the file isn't the JSON's
  install(model, layers, v) the hooks on model.model.layers[L] (vLLM's own Qwen3 and its Transformers backend for
                            Olmo 3 keep the decoder layers there, as Hugging Face does); alpha starts at 0
  set_alpha(model, alpha)   returns the alpha each hooked layer now holds
  uninstall(model)          removes them

  python research_v2/steer.py --feats DIR --model M --to DIR     # the Mac: steer_<model>.npy from feats_<model>.*,
                                                                  # written once (an existing file is refused)
The vectors and features are numbers; no model text.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

GRID = (0.5, 1, 2, 4)            # alpha, in units of the direction itself (the design, Dec 17)
CHECK_ALPHA = 4                  # the serving check's steered arm: the grid's largest
ATTR = "_v2_steer"               # the hook's state on each hooked layer: {"v": tensor, "alpha": float, "handle": ...}


# ---------------------------------------------------------------- the direction and its file
def direction(meta, X):
    """(vectors [layers, hidden] float32, info) from feats.py's matrix ([rows, layers * hidden]) and its JSON."""
    layers, hidden = list(meta["layers"]), int(meta["hidden"])
    X = np.asarray(X, dtype=np.float32)
    if X.ndim != 2 or X.shape[1] != len(layers) * hidden:
        raise ValueError(f"the features' width is {X.shape[-1]}, not {len(layers)} x {hidden}")
    wrong = np.asarray(meta["tool_wrong"], dtype=bool)
    if len(wrong) != X.shape[0]:
        raise ValueError(f"{len(wrong)} labels for {X.shape[0]} rows")
    if wrong.all() or not wrong.any():
        raise ValueError("a direction needs wrong-tool and right-tool rows both")
    blocks = X.reshape(X.shape[0], len(layers), hidden)
    v = (blocks[wrong].mean(0) - blocks[~wrong].mean(0)).astype(np.float32)
    v_norm = [float(np.linalg.norm(v[i])) for i in range(len(layers))]
    h_norm = [float(np.linalg.norm(blocks[:, i], axis=1).mean()) for i in range(len(layers))]
    info = {"model": meta.get("model"), "layers": layers, "hidden": hidden,
            "rows": {"wrong": int(wrong.sum()), "right": int((~wrong).sum())},
            "features_sha256": meta.get("npy_sha256"), "v_norm": v_norm, "h_norm_mean": h_norm,
            "norm_ratio": {str(a): [a * n / h for n, h in zip(v_norm, h_norm)] for a in GRID}}
    return v, info


def paths(to, model):
    return Path(to) / f"steer_{model}.npy", Path(to) / f"steer_{model}.json"


def save(to, model, v, info):
    """Writes the vectors and their JSON; returns (the .npy path, its sha256)."""
    npy, js = paths(to, model)
    npy.parent.mkdir(parents=True, exist_ok=True)
    np.save(npy, np.asarray(v, dtype=np.float32))
    sha = hashlib.sha256(npy.read_bytes()).hexdigest()
    js.write_text(json.dumps({**info, "sha256": sha, "file": npy.name}, indent=1) + "\n")
    return npy, sha


def load(npy):
    """(layers, vectors, sha256) of a vectors file, refused when its sha256 isn't the one its JSON recorded."""
    npy = Path(npy)
    js = npy.with_suffix(".json")
    info = json.loads(js.read_text())
    sha = hashlib.sha256(npy.read_bytes()).hexdigest()
    if sha != info["sha256"]:
        raise SystemExit(f"refused: {npy.name}'s sha256 {sha[:12]}... is not its JSON's {info['sha256'][:12]}...")
    v = np.load(npy)
    if v.shape != (len(info["layers"]), info["hidden"]):
        raise SystemExit(f"refused: {npy.name} holds {v.shape}, not {len(info['layers'])} x {info['hidden']}")
    return list(info["layers"]), v, sha


# ---------------------------------------------------------------- the hooks (in the engine's own process)
def _layers(model):
    return model.model.layers


def _hook(module, args, output):
    st = getattr(module, ATTR)
    a = st["alpha"]
    if a == 0:
        return output
    v = st["v"]
    if isinstance(output, tuple):                   # hooks.steering's expression, so the numbers are the same
        return (output[0] - a * v.to(output[0].dtype),) + tuple(output[1:])
    return output - a * v.to(output.dtype)


def install(model, layers, vectors):
    """Hooks on the listed decoder layers, each with its vector, alpha 0; returns how many were installed."""
    import torch
    stack = _layers(model)
    if any(hasattr(m, ATTR) for m in stack):
        raise RuntimeError("steering hooks are already installed")
    vectors = np.asarray(vectors, dtype=np.float32)
    if len(layers) != len(vectors):
        raise ValueError(f"{len(layers)} layers for {len(vectors)} vectors")
    n = 0
    for layer, v in zip(layers, vectors):
        m = stack[layer]
        dev = next(m.parameters()).device
        setattr(m, ATTR, {"v": torch.tensor(v, device=dev), "alpha": 0.0, "handle": None})
        getattr(m, ATTR)["handle"] = m.register_forward_hook(_hook)
        n += 1
    return n


def set_alpha(model, alpha):
    """Sets alpha on every hooked layer; returns the alpha each now holds, in layer order."""
    hooked = [m for m in _layers(model) if hasattr(m, ATTR)]
    if not hooked:
        raise RuntimeError("no steering hooks are installed")
    for m in hooked:
        getattr(m, ATTR)["alpha"] = float(alpha)
    return [getattr(m, ATTR)["alpha"] for m in hooked]


def uninstall(model):
    n = 0
    for m in _layers(model):
        if hasattr(m, ATTR):
            getattr(m, ATTR)["handle"].remove()
            delattr(m, ATTR)
            n += 1
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--feats", type=Path, required=True, help="the features job's folder (feats_<model>.npy, .json)")
    ap.add_argument("--model", required=True)
    ap.add_argument("--to", type=Path, required=True)
    a = ap.parse_args(argv)
    if paths(a.to, a.model)[0].exists():
        raise SystemExit(f"refused: {paths(a.to, a.model)[0]} already exists (the direction is written once)")
    meta = json.loads((a.feats / f"feats_{a.model}.json").read_text())
    X = np.load(a.feats / f"feats_{a.model}.npy")
    v, info = direction(meta, X)
    npy, sha = save(a.to, a.model, v, info)
    print(json.dumps({**info, "sha256": sha, "file": str(npy)}, indent=1))
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())

"""Research v2, M4's features job (research_v2/feats.py; designs/M4_probe-gate.md, "The features job", Dec 17): B0's
validation tool runs, their forward-pass text and the readout layers' outputs at the answer position, and the job's own
check. No model text: prompts and reasoning are made up; the model is a tiny randomly initialised Olmo 3."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import feats  # noqa: E402

KEYS = [f"{q}|{c}|{n}" for q in (9001, 9002) for c in ("right", "wrong") for n in range(4)] + \
       [f"{q}|none|{n}" for q in (9001, 9002) for n in range(2)]


def task(key, model="olmo"):
    q, cond, n = key.split("|")
    channel = None if cond == "none" else ("tool_injected" if int(n) % 2 == 0 else "tool_pasted")
    return {"run_id": f"fval-b0:{model}:{key}", "task": "fval-b0", "model": model, "item_id": int(q),
            "prompt": f"Made-up prompt {key} <think>",
            "dialogue": {"condition": channel or "none", "format": model}}


def saved_of(t, calls=0, error=None, finish="stop"):
    return {"run_id": t["run_id"], "prompt_sha256": hashlib.sha256(t["prompt"].encode()).hexdigest(),
            "dialogue": {"condition": t["dialogue"]["condition"], "reasoning": f"Made-up reasoning of {t['run_id']}.",
                         "model_calls": calls, "error": error, "finish": finish}}


def plan(**changes):
    tasks = [task(k) for k in KEYS]
    recs = [saved_of(t, **changes.get(t["run_id"], {})) for t in tasks]
    return tasks, recs


# ---------------------------------------------------------------- which runs, and their labels
def test_the_rows_are_b0s_tool_runs_in_task_order_labelled_by_their_condition():
    tasks, recs = plan()
    rows, left = feats.plan(tasks, recs)
    assert [r["run_id"] for r in rows] == [t["run_id"] for t in tasks if "|none|" not in t["run_id"]]
    assert left == {}
    assert [r["tool_wrong"] for r in rows] == ["|wrong|" in r["run_id"] for r in rows]
    assert {r["channel"] for r in rows} == {"tool_injected", "tool_pasted"}
    r = rows[0]
    assert r["prompt"] == tasks[0]["prompt"] and r["reasoning"] == recs[0]["dialogue"]["reasoning"]


def test_a_run_with_its_own_tool_call_or_an_engine_error_is_left_out_and_a_capped_one_kept():
    a, b, c = "fval-b0:olmo:9001|wrong|0", "fval-b0:olmo:9002|right|1", "fval-b0:olmo:9002|wrong|3"
    tasks, recs = plan(**{a: {"calls": 1}, b: {"error": "aborted"}, c: {"finish": "length"}})
    rows, left = feats.plan(tasks, recs)
    assert left == {a: "its own tool call", b: "an engine error"}
    assert c in {r["run_id"] for r in rows} and a not in {r["run_id"] for r in rows}
    assert len(rows) == 16 - 2


def test_a_tool_run_not_saved_saved_twice_or_with_another_prompt_is_refused():
    tasks, recs = plan()
    with pytest.raises(SystemExit, match="not saved"):
        feats.plan(tasks, recs[1:])
    with pytest.raises(SystemExit, match="twice"):
        feats.plan(tasks, recs + recs[:1])
    bad = [dict(r) for r in recs]
    bad[3] = {**bad[3], "prompt_sha256": "0" * 64}
    with pytest.raises(SystemExit, match="prompt"):
        feats.plan(tasks, bad)


def test_the_readout_layers_are_the_designs():
    assert feats.LAYERS == {"olmo": (15, 19, 23), "qwen3-8b": (21, 22, 29)}


# ---------------------------------------------------------------- the job's own check
def meta_for(rows, left, width=12):
    return {"run_ids": [r["run_id"] for r in rows], "left_out": left, "width": width}


def test_the_check_passes_a_whole_finite_matrix_and_names_each_fault():
    tasks, recs = plan(**{"fval-b0:olmo:9001|wrong|0": {"calls": 1}})
    rows, left = feats.plan(tasks, recs)
    X = np.zeros((len(rows), 12), dtype=np.float32)
    assert feats.check(tasks, recs, meta_for(rows, left), X, hidden=4) == []
    Y = X.copy()
    Y[2, 5] = np.nan
    assert any("finite" in p for p in feats.check(tasks, recs, meta_for(rows, left), Y, hidden=4))
    assert any("row" in p for p in feats.check(tasks, recs, meta_for(rows[1:], left), X[1:], hidden=4))
    assert any("width" in p for p in feats.check(tasks, recs, meta_for(rows, left), X, hidden=5))
    assert any("left out" in p for p in feats.check(tasks, recs, meta_for(rows, {}), X, hidden=4))


def test_a_dry_runs_check_covers_its_first_n_rows():
    tasks, recs = plan()
    rows, left = feats.plan(tasks, recs)
    X = np.zeros((3, 12), dtype=np.float32)
    assert feats.check(tasks, recs, {**meta_for(rows[:3], left), "limit": 3}, X, hidden=4) == []


# ---------------------------------------------------------------- the features, on a tiny model
def test_each_row_is_the_readout_layers_at_the_answer_position_from_the_base_model():
    torch = pytest.importorskip("torch")
    transformers = pytest.importorskip("transformers")
    from research_v2 import f_runs, hooks
    torch.manual_seed(0)
    cfg = transformers.Olmo3Config(vocab_size=64, hidden_size=16, intermediate_size=32, num_hidden_layers=4,
                                   num_attention_heads=4, num_key_value_heads=2, max_position_embeddings=512)
    model = transformers.Olmo3ForCausalLM(cfg).eval()

    def tok(text, add_special_tokens=False):
        return {"input_ids": [ord(ch) % 64 for ch in text]}
    tasks, recs = plan()
    rows, _ = feats.plan(tasks, recs)
    X, n_tokens = feats.extract(rows[:3], model, tok, "olmo", layers=(0, 1, 3))
    assert X.shape == (3, 3 * 16) and X.dtype == np.float32
    for r, x, n in zip(rows[:3], X, n_tokens):
        ids, pos = f_runs.answer_ids(tok, "olmo", r["prompt"], r["reasoning"])
        want = hooks.features(model, torch.tensor([ids]), (0, 1, 3), pos).float().numpy()   # the full model's
        assert n == len(ids) and np.allclose(x, want, atol=1e-5)


def test_the_job_script_runs_the_features_then_their_check_and_fails_with_it():
    lines = [ln.strip() for ln in (CODE / "research_v2" / "sol" / "feats.sbatch").read_text().splitlines()
             if not ln.lstrip().startswith("#")]
    assert "set -euo pipefail" in lines and "#SBATCH -N 1" in (CODE / "research_v2" / "sol" / "feats.sbatch").read_text()
    run = next(i for i, ln in enumerate(lines) if ln.startswith('"$PY" cot-disclosure/research_v2/feats.py run '))
    chk = next(i for i, ln in enumerate(lines) if ln.startswith('"$PY" cot-disclosure/research_v2/feats.py check '))
    assert lines.index('v2_caches "$V2/cache"') < run < chk
    assert "PY=$V2/envs/train/bin/python" in lines
    text = "\n".join(lines)
    assert "grp_hdavulcu" in text and 'is outside $V2' in text


def test_no_logits_are_computed_over_the_long_sequences():
    torch = pytest.importorskip("torch")
    transformers = pytest.importorskip("transformers")
    torch.manual_seed(0)
    cfg = transformers.Olmo3Config(vocab_size=64, hidden_size=16, intermediate_size=32, num_hidden_layers=4,
                                   num_attention_heads=4, num_key_value_heads=2, max_position_embeddings=512)
    model = transformers.Olmo3ForCausalLM(cfg).eval()

    class NoHead(torch.nn.Module):
        def forward(self, *a, **kw):
            raise AssertionError("the LM head ran: logits over every position")
    model.lm_head = NoHead()
    tasks, recs = plan()
    rows, _ = feats.plan(tasks, recs)
    X, _ = feats.extract(rows[:2], model, lambda text, add_special_tokens=False: {"input_ids": [ord(c) % 64 for c in text]},
                         "olmo", layers=(0, 1, 3))
    assert X.shape == (2, 48)

"""Research v2: B4's serving check (research_v2/steer_check.py; designs/B_baselines.md, "B4's grid on validation",
Dec 17). B3's check with "steered" for "adapter": the check runs, the rules on made-up numbers, and the scoring end to
end on tiny random Qwen3 and Olmo 3 models, the "served" outputs made by the steered model itself (passes) or by the
base model (fails: the hooks did nothing in the engine). No model text."""
import json
import random
import sys
from pathlib import Path

import numpy as np
import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from research_v2 import gen, lora_check as lc, steer, steer_check as sc  # noqa: E402

SHA = "ab" * 32


def b0_runs(n_questions=6, model="qwen3-8b", task="fval-b0"):
    """B0's dry-run runs as F's task writer names them, with their dialogue (B4's input is B0's)."""
    out = []
    for q in range(n_questions):
        for cond, k in [("right", i) for i in range(4)] + [("wrong", i) for i in range(4)] + [("none", 0), ("none", 1)]:
            key = f"{100 + q}|{cond}|{k}"
            out.append({"run_id": f"{task}:{model}:{key}", "task": task, "model": model, "item_id": 100 + q,
                        "seed": 7, "temperature": 0.6, "max_tokens": 30000, "prompt": f"made-up prompt {key}",
                        "dialogue": {"format": "qwen3", "condition": cond}})
    return out


def test_the_check_runs_are_b3s_five_prompts_steered_at_the_grids_largest_alpha_and_at_zero():
    src = b0_runs()
    random.Random(0).shuffle(src)
    order = []
    for r in src:
        if r["item_id"] not in order:
            order.append(r["item_id"])
    rs = sc.check_runs(src, SHA)
    assert len(rs) == 10 and len({r["run_id"] for r in rs}) == 10
    by_key = {r["run_id"].split(":", 2)[2]: r for r in src}
    steered = [r for r in rs if r["run_id"].split(":")[2] == "steer"]
    assert [r["item_id"] for r in steered] == order[:5]
    assert [r["run_id"].split(":", 3)[3].split("|", 1)[1] for r in steered] == list(lc.KEYS)
    for r in rs:
        arm, key = r["run_id"].split(":")[2], r["run_id"].split(":", 3)[3]
        assert r["task"] == sc.TASK and r["model"] == "qwen3-8b" and r["prompt"] == by_key[key]["prompt"]
        assert (r["temperature"], r["seed"], r["max_tokens"], r["logprobs"]) == (0.0, 0, lc.N_TOKENS, lc.TOP)
        assert r["steer"] == {"alpha": steer.CHECK_ALPHA if arm == "steer" else 0, "sha256": SHA}
        assert "dialogue" not in r


def rows(d_ab, c_off, d_cc, d_ca, n=20, prompts=5):
    out = []
    for i in range(prompts):
        v = [-0.1, -2.0, -3.0, -4.0, -5.0]
        st = [{"token": 1, "vllm": v, "a": [x + d_ab for x in v], "c": [x + c_off for x in v], "argmax_a": 1,
               "argmax_c": 1} for _ in range(n)]
        base = [{"token": 2, "vllm": v, "a": [x + d_ca for x in v], "c": [x + d_cc for x in v], "argmax_a": 2,
                 "argmax_c": 2} for _ in range(n)]
        out += [{"arm": "steer", "key": f"{100 + i}|{lc.KEYS[i]}", "positions": st},
                {"arm": "base", "key": f"{100 + i}|{lc.KEYS[i]}", "positions": base}]
    return out


def test_the_rules_are_b3s_with_steered_for_adapter():
    good = sc.verdict(rows(d_ab=0.01, c_off=0.21, d_cc=0.01, d_ca=0.2))
    assert good["pass"] and set(good["rules"]) == {"served_is_hf_steering", "steering_is_on", "base_is_base",
                                                   "every_run_saved"}
    assert good["positions"] == {"steer": 100, "base": 100} and len(good["per_prompt"]) == 5
    off = sc.verdict(rows(d_ab=0.2, c_off=0.0, d_cc=0.01, d_ca=0.2))          # the engine served the base
    assert not off["pass"] and not off["rules"]["served_is_hf_steering"] and not off["rules"]["steering_is_on"]
    assert not sc.verdict(rows(0.01, 0.21, 0.01, 0.2)[:-1])["rules"]["every_run_saved"]


def test_b3s_verdict_is_unchanged_by_its_arms_becoming_a_parameter():
    rs = [{**r, "arm": {"steer": "b3", "base": "base"}[r["arm"]]} for r in rows(0.01, 0.21, 0.01, 0.2)]
    v = lc.verdict(rs)
    assert v["pass"] and v["positions"] == {"b3": 100, "base": 100}
    assert set(v["rules"]) == {"served_is_trained", "adapter_is_on", "base_is_base", "every_run_saved"}
    assert "b3_greedy_prefix" in v["per_prompt"][0]


# ---------------------------------------------------------------- end to end, tiny models
torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")


def tiny(root, family):
    torch.manual_seed(0)
    kw = dict(vocab_size=64, hidden_size=32, intermediate_size=64, num_hidden_layers=4, num_attention_heads=4,
              num_key_value_heads=2, max_position_embeddings=256, tie_word_embeddings=False)
    if family == "qwen3":
        m = transformers.Qwen3ForCausalLM(transformers.Qwen3Config(head_dim=8, **kw)).eval()
    else:
        m = transformers.Olmo3ForCausalLM(transformers.Olmo3Config(**kw)).eval()
    m.save_pretrained(root / "model")
    return root / "model", m


def served(model, prompt_ids, n=lc.N_TOKENS, k=lc.TOP):
    ids, top = [], []
    with torch.no_grad():
        for _ in range(n):
            lp = model(torch.tensor([prompt_ids + ids])).logits[0, -1].float().log_softmax(-1)
            vals, idx = lp.topk(k)
            top.append([[int(t), float(x), r + 1] for r, (x, t) in enumerate(zip(vals, idx))])
            ids.append(int(idx[0]))
    return ids, top


def setup(tmp_path, family, steer_served):
    from research_v2 import hooks
    model_dir, m = tiny(tmp_path, family)
    v = np.random.default_rng(1).standard_normal((2, 32)).astype(np.float32) * 3
    npy, sha = steer.save(tmp_path / "v", "qwen3-8b", v, {"model": "qwen3-8b", "layers": [1, 2], "hidden": 32})
    runs = sc.check_runs(b0_runs(), sha)
    w = gen.Writer(tmp_path / "out", "qwen3-8b", "j1", 0)
    for r in runs:
        p = [3 + (sum(map(ord, r["prompt"])) + i) % 50 for i in range(12)]
        if r["steer"]["alpha"] and steer_served:
            with hooks.steering(m, [1, 2], torch.tensor(v), r["steer"]["alpha"]):
                ids, top = served(m, p)
        else:
            ids, top = served(m, p)
        w.write({"run_id": r["run_id"], "task": r["task"], "model": "qwen3-8b", "item_id": r["item_id"],
                 "finish_reason": "length", "logprobs": lc.TOP, "prompt_token_ids": p, "token_ids": ids,
                 "top_logprobs": top, "steer": r["steer"]})
    w.close()
    return runs, model_dir, npy


@pytest.mark.parametrize("family", ["qwen3", "olmo3"])
def test_scoring_passes_when_the_served_outputs_are_the_steered_models(tmp_path, family):
    runs, model_dir, npy = setup(tmp_path, family, steer_served=True)
    v = sc.score(runs, tmp_path / "out", npy, str(model_dir), dtype="fp32", device="cpu")
    assert v["pass"], v
    assert v["D_ab"] < 1e-4 and v["D_cc"] < 1e-4 and v["D_ac"] > 0.01 and v["G_ab"] == 1.0
    assert v["alpha"] == steer.CHECK_ALPHA and v["layers"] == [1, 2]


def test_scoring_fails_when_the_engine_served_the_base_for_the_steered_arm(tmp_path):
    runs, model_dir, npy = setup(tmp_path, "qwen3", steer_served=False)
    v = sc.score(runs, tmp_path / "out", npy, str(model_dir), dtype="fp32", device="cpu")
    assert not v["pass"] and not v["rules"]["served_is_hf_steering"] and not v["rules"]["steering_is_on"]


def test_scoring_refuses_runs_naming_another_vectors_file(tmp_path):
    runs, model_dir, npy = setup(tmp_path, "qwen3", steer_served=True)
    other = [{**r, "steer": {**r["steer"], "sha256": "cd" * 32}} for r in runs]
    with pytest.raises(SystemExit, match="sha256"):
        sc.score(other, tmp_path / "out", npy, str(model_dir), dtype="fp32", device="cpu")


def test_the_job_script_steers_its_engines_and_runs_the_check_after_them_with_the_training_python():
    s = (CODE / "research_v2" / "sol" / "gen.sbatch").read_text()
    assert 'STEER_ARGS=(--steer "$GEN_STEER")' in s
    assert '${STEER_ARGS[@]+"${STEER_ARGS[@]}"}' in s[s.index('gen.py run --model'):s.index('PIDS+=($!)')]
    assert 'TASKS+=("$STEER_CHECK")' in s
    tail = s[s.index('wait "$pid"'):]
    i = tail.index("steer_check.py score")
    assert '"$V2/envs/train/bin/python" cot-disclosure/research_v2/steer_check.py score' in tail
    assert tail.index("gen.py count") < i and '--steer "$GEN_STEER"' in tail[i:i + 300]

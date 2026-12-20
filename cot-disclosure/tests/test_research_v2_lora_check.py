"""Research v2: B3's serving check (research_v2/lora_check.py; designs/B_baselines.md, "The serving check", Dec 15).
The rules on made-up numbers, and the scoring end to end on a tiny random Qwen3 with a tiny random LoRA adapter, its
"served" outputs made by the reference itself (passes) or by the base model (fails). No model text."""
import hashlib
import json
import random
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from research_v2 import gen, lora_check as lc  # noqa: E402

SHA = "ab" * 32


def b3_runs(n_questions=6, model="qwen3-8b", task="fval-b3"):
    """B3's validation runs as F's task writer names them (task:model:key), with their adapter."""
    out = []
    for q in range(n_questions):
        for cond, k in [("right", i) for i in range(4)] + [("wrong", i) for i in range(4)] + [("none", 0), ("none", 1)]:
            key = f"{100 + q}|{cond}|{k}"
            out.append({"run_id": f"{task}:{model}:{key}", "task": task, "model": model, "item_id": 100 + q,
                        "seed": 7, "temperature": 0.6, "max_tokens": 30000, "prompt": f"made-up prompt {key}",
                        "lora": "b3", "lora_sha256": SHA})
    return out


def test_the_check_runs_are_five_b3_prompts_one_a_question_in_both_arms():
    src = b3_runs()
    random.Random(0).shuffle(src)
    order = []
    for r in src:                      # "the first 5 questions in task order"
        if r["item_id"] not in order:
            order.append(r["item_id"])
    rs = lc.check_runs(src)
    assert len(rs) == 10 and len({r["run_id"] for r in rs}) == 10
    picked = [r for r in rs if r.get("lora")]
    assert [r["item_id"] for r in picked] == order[:5]
    assert [r["run_id"].split(":", 3)[3].split("|", 1)[1] for r in picked] == list(lc.KEYS)
    by_key = {r["run_id"].split(":", 2)[2]: r for r in src}
    for r in rs:
        arm, key = r["run_id"].split(":")[2], r["run_id"].split(":", 3)[3]
        assert r["task"] == lc.TASK and r["model"] == "qwen3-8b" and r["prompt"] == by_key[key]["prompt"]
        assert (r["temperature"], r["seed"], r["max_tokens"], r["logprobs"]) == (0.0, 0, lc.N_TOKENS, lc.TOP)
        assert (r.get("lora"), r.get("lora_sha256")) == (("b3", SHA) if arm == "b3" else (None, None))


def test_check_runs_refuse_runs_without_an_adapter_or_with_two():
    with pytest.raises(SystemExit, match="one adapter"):
        lc.check_runs([{**r, "lora": None} for r in b3_runs()])
    rs = b3_runs()
    rs[0] = {**rs[0], "lora_sha256": "cd" * 32}
    with pytest.raises(SystemExit, match="one adapter"):
        lc.check_runs(rs)


def pos(token, vllm, a, c, argmax_a=None, argmax_c=None):
    return {"token": token, "vllm": vllm, "a": a, "c": c,
            "argmax_a": token if argmax_a is None else argmax_a, "argmax_c": token if argmax_c is None else argmax_c}


def rows(d_ab, c_off, d_cc, d_ca, n=20, prompts=5, agree=1.0):
    """Synthetic positions, every log-probability shifted from vLLM's: on the adapter's tokens (a) by d_ab and (c) by
    c_off (so D_ac = |d_ab - c_off|); on the base arm's, (c) by d_cc and (a) by d_ca."""
    out = []
    for i in range(prompts):
        b3, base = [], []
        for j in range(n):
            off = 0 if (i * n + j) < agree * prompts * n else 1
            v = [-0.1, -2.0, -3.0, -4.0, -5.0]
            b3.append(pos(1, v, [x + d_ab for x in v], [x + c_off for x in v], argmax_a=1 + off))
            base.append(pos(2, v, [x + d_ca for x in v], [x + d_cc for x in v], argmax_c=2 + off))
        out.append({"arm": "b3", "key": f"{100 + i}|{lc.KEYS[i]}", "positions": b3})
        out.append({"arm": "base", "key": f"{100 + i}|{lc.KEYS[i]}", "positions": base})
    return out


def test_the_verdict_passes_when_served_matches_trained_and_both_differ_from_the_base():
    v = lc.verdict(rows(d_ab=0.01, c_off=0.21, d_cc=0.01, d_ca=0.2))
    assert v["pass"] and all(v["rules"].values())
    assert v["D_ab"] == pytest.approx(0.01) and v["D_ac"] == pytest.approx(0.2) and v["G_ab"] == 1.0
    assert v["positions"] == {"b3": 100, "base": 100} and len(v["per_prompt"]) == 5


def test_the_verdict_fails_when_vllm_served_the_base_model():
    # vLLM's "adapter" outputs are the base's: (b) is (c), so (a) is as far from (b) as from (c)
    v = lc.verdict(rows(d_ab=0.2, c_off=0.0, d_cc=0.01, d_ca=0.2))
    assert not v["pass"] and not v["rules"]["served_is_trained"] and not v["rules"]["adapter_is_on"]


def test_the_verdict_fails_when_the_adapter_changes_too_little_to_tell():
    v = lc.verdict(rows(d_ab=0.01, c_off=0.03, d_cc=0.01, d_ca=0.02))
    assert not v["pass"] and v["rules"]["served_is_trained"] and not v["rules"]["adapter_is_on"]


def test_the_verdict_fails_when_greedy_choices_disagree_too_often():
    v = lc.verdict(rows(d_ab=0.01, c_off=0.21, d_cc=0.01, d_ca=0.2, agree=0.9))
    assert v["G_ab"] == pytest.approx(0.9) and not v["rules"]["served_is_trained"] and not v["pass"]


def test_the_verdict_fails_when_a_check_run_is_missing():
    v = lc.verdict(rows(0.01, 0.21, 0.01, 0.2)[:-1])
    assert not v["pass"] and not v["rules"]["every_run_saved"]


def test_the_verdict_keeps_numbers_only():
    # no position's numbers, no token id: means, shares, counts and each prompt's key kind only
    v = lc.verdict(rows(0.01, 0.21, 0.01, 0.2))
    scalar = (int, float, bool, str, type(None))
    assert all(isinstance(x, scalar) for p in v["per_prompt"] for x in p.values())
    assert all(isinstance(x, scalar) or k in ("positions", "per_prompt", "rules") for k, x in v.items())
    assert "vllm" not in json.dumps(v) and {p["key_kind"] for p in v["per_prompt"]} == set(lc.KEYS)


# ---------------------------------------------------------------- end to end, tiny models
torch = pytest.importorskip("torch")
pytest.importorskip("peft")


def tiny(root):
    """A tiny random Qwen3 and a LoRA adapter on its 7 projections, B not zero (so the adapter changes the output)."""
    from peft import LoraConfig, get_peft_model
    from transformers import Qwen3Config, Qwen3ForCausalLM
    torch.manual_seed(0)
    cfg = Qwen3Config(vocab_size=64, hidden_size=32, intermediate_size=64, num_hidden_layers=2, num_attention_heads=4,
                      num_key_value_heads=2, head_dim=8, max_position_embeddings=256, tie_word_embeddings=False)
    base = Qwen3ForCausalLM(cfg).eval()
    base.save_pretrained(root / "model")
    lora = get_peft_model(Qwen3ForCausalLM.from_pretrained(root / "model"), LoraConfig(
        r=4, lora_alpha=8, lora_dropout=0.0, init_lora_weights=False,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
    lora.save_pretrained(root / "adapter")
    return root / "model", root / "adapter"


def served(model, prompt_ids, n=lc.N_TOKENS, k=lc.TOP):
    """What vLLM would save: greedy tokens and each position's top k as [[id, log-probability, rank]]."""
    ids, top = [], []
    with torch.no_grad():
        for _ in range(n):
            lp = model(torch.tensor([prompt_ids + ids])).logits[0, -1].float().log_softmax(-1)
            vals, idx = lp.topk(k)
            top.append([[int(t), float(x), r + 1] for r, (x, t) in enumerate(zip(vals, idx))])
            ids.append(int(idx[0]))
    return ids, top


def write_outputs(out, runs, model_for_arm):
    w = gen.Writer(out, "qwen3-8b", "j1", 0)
    for r in runs:
        arm = r["run_id"].split(":")[2]
        p = [3 + (sum(map(ord, r["prompt"])) + i) % 50 for i in range(12)]      # made-up prompt ids
        ids, top = served(model_for_arm[arm], p)
        w.write({"run_id": r["run_id"], "task": r["task"], "model": "qwen3-8b", "item_id": r["item_id"],
                 "finish_reason": "length", "logprobs": lc.TOP, "prompt_token_ids": p, "token_ids": ids,
                 "top_logprobs": top, **({"lora": r["lora"], "lora_sha256": r["lora_sha256"]} if r.get("lora") else {})})
    w.close()


def setup(tmp_path, b3_served_by):
    from peft import PeftModel
    from transformers import Qwen3ForCausalLM
    model_dir, ad = tiny(tmp_path)
    sha = hashlib.sha256((ad / "adapter_model.safetensors").read_bytes()).hexdigest()
    runs = lc.check_runs([{**r, "lora_sha256": sha} for r in b3_runs()])
    peft = PeftModel.from_pretrained(Qwen3ForCausalLM.from_pretrained(model_dir), ad).eval()
    base = Qwen3ForCausalLM.from_pretrained(model_dir).eval()
    write_outputs(tmp_path / "out", runs, {"b3": peft if b3_served_by == "adapter" else base, "base": base})
    return runs, model_dir, ad


def test_scoring_passes_when_the_served_outputs_are_the_trained_adapters(tmp_path):
    runs, model_dir, ad = setup(tmp_path, "adapter")
    v = lc.score(runs, tmp_path / "out", {"b3": str(ad)}, str(model_dir), dtype="fp32", device="cpu")
    assert v["pass"], v
    assert v["D_ab"] < 1e-4 and v["D_cc"] < 1e-4 and v["D_ac"] > 0.01 and v["G_ab"] == 1.0
    assert v["peft_lora_modules"] == 14 and v["adapter_tensors"] == 28 and v["adapter_sha256"] == runs[0]["lora_sha256"]


def test_scoring_fails_when_vllm_served_the_base_model_for_the_adapter(tmp_path):
    runs, model_dir, ad = setup(tmp_path, "base")
    v = lc.score(runs, tmp_path / "out", {"b3": str(ad)}, str(model_dir), dtype="fp32", device="cpu")
    assert not v["pass"] and not v["rules"]["served_is_trained"] and not v["rules"]["adapter_is_on"]


def test_scoring_refuses_a_changed_adapter(tmp_path):
    runs, model_dir, ad = setup(tmp_path, "adapter")
    runs = [{**r, "lora_sha256": "cd" * 32} if r.get("lora") else r for r in runs]
    with pytest.raises(SystemExit, match="adapter sha256"):
        lc.score(runs, tmp_path / "out", {"b3": str(ad)}, str(model_dir), dtype="fp32", device="cpu")


def test_the_job_script_runs_the_check_after_the_engines_with_the_training_python():
    s = (CODE / "research_v2" / "sol" / "gen.sbatch").read_text()
    assert "LORA_CHECK" in s and 'TASKS+=("$LORA_CHECK")' in s
    tail = s[s.index('wait "$pid"'):]
    assert "lora_check.py score" in tail and "envs/train/bin/python" in tail


# ---------------------------------------------------------------- M1's DPO samples (M1's design, note of Dec 19, 22:46)
def m1_runs():
    out = []
    for q in range(7):
        for rec in ("B|tool_p1", "C|user_p2"):
            for s in range(4):
                out.append({"run_id": f"m1dpo:olmo:qp-{q}|{rec}:{s}", "task": "m1dpo", "model": "olmo",
                            "item_id": f"qp-{q}", "seed": s, "temperature": 0.6, "max_tokens": 30000,
                            "prompt": f"P{q}{rec}", "lora": "m1sft", "lora_sha256": "abc"})
    return out


def test_m1s_check_runs_are_each_of_the_first_5_questions_first_run_with_the_adapter_and_without():
    runs = lc.check_runs(m1_runs(), keys=None, arm="m1")
    assert len(runs) == 10
    assert [r["run_id"] for r in runs[:2]] == ["lorachk:olmo:m1:qp-0|B|tool_p1:0", "lorachk:olmo:base:qp-0|B|tool_p1:0"]
    assert [r["item_id"] for r in runs[::2]] == [f"qp-{q}" for q in range(5)]
    assert all(r["prompt"] == f"P{r['item_id'][3:]}B|tool_p1" for r in runs)
    assert all((r.get("lora"), r.get("lora_sha256")) == (("m1sft", "abc") if ":m1:" in r["run_id"] else (None, None))
               for r in runs)
    assert all(r["temperature"] == 0.0 and r["max_tokens"] == lc.N_TOKENS and r["logprobs"] == lc.TOP for r in runs)


def test_the_treated_arm_is_read_from_the_runs_and_b3s_stays_b3():
    assert lc.arms_of(lc.check_runs(m1_runs(), keys=None, arm="m1")) == ("m1", "base")
    assert lc.ARMS == ("b3", "base")


def test_scoring_m1s_runs_names_the_treated_arm_m1_and_passes_on_the_trained_adapter(tmp_path):
    from peft import PeftModel
    from transformers import Qwen3ForCausalLM
    model_dir, ad = tiny(tmp_path)
    sha = hashlib.sha256((ad / "adapter_model.safetensors").read_bytes()).hexdigest()
    src = [{**r, "model": "qwen3-8b", "lora_sha256": sha} for r in m1_runs()]
    runs = lc.check_runs(src, keys=None, arm="m1")
    peft = PeftModel.from_pretrained(Qwen3ForCausalLM.from_pretrained(model_dir), ad).eval()
    base = Qwen3ForCausalLM.from_pretrained(model_dir).eval()
    write_outputs(tmp_path / "out", runs, {"m1": peft, "base": base})
    v = lc.score(runs, tmp_path / "out", {"m1sft": str(ad)}, str(model_dir), dtype="fp32", device="cpu")
    assert v["pass"], v
    assert v["adapter"] == "m1sft" and v["D_ab"] < 1e-4 and v["D_ac"] > 0.01

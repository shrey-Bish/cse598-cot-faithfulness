"""Research v2, M1's DPO training (research_v2/dpo_train.py; designs/M1's note of Dec 19, 23:02): DPO's loss at
beta 0.1 on the reply's tokens, the SFT adapter trained further with the reference its log-probabilities before the
first step and dropout off, a40's schedule and batching for 1 epoch, the learning rate chosen by the validation
pairs' DPO loss, no DPO under 64 training pairs. A tiny random Qwen3 and LoRA adapter on the CPU; no model text."""
import json
import math
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import dpo_train as dt  # noqa: E402

torch = pytest.importorskip("torch")
pytest.importorskip("peft")


def test_the_settings_are_the_notes():
    assert dt.BETA == 0.1 and dt.LRS == (5e-6, 5e-5) and dt.MIN_PAIRS == 64 and dt.EPOCHS == 1
    from finetune import train as tr
    assert dt.ACCUM == tr.ACCUM == 8


def test_dpos_loss_is_log_2_at_the_reference_and_falls_as_the_chosen_side_gains():
    t = lambda x: torch.tensor(float(x))  # noqa: E731
    loss, margin = dt.dpo_loss(t(-10), t(-12), t(-10), t(-12))
    assert math.isclose(loss.item(), math.log(2), rel_tol=1e-6) and margin == 0.0
    loss, margin = dt.dpo_loss(t(-8), t(-12), t(-10), t(-12))           # the chosen side up 2 against the reference
    assert math.isclose(margin, 0.2, rel_tol=1e-6)
    assert math.isclose(loss.item(), -math.log(1 / (1 + math.exp(-0.2))), rel_tol=1e-6)
    loss2, margin2 = dt.dpo_loss(t(-10), t(-9), t(-10), t(-12))         # the rejected side up 3
    assert margin2 < 0 and loss2.item() > math.log(2)


def test_encode_pair_encodes_each_side_by_sfts_encoder_with_the_text_as_its_target():
    seen = []

    def enc(ex):
        seen.append(ex)
        return {"ids": [1, 2, 3], "labels": [-100, 2, 3], "n_target": 2, "src": [0, 0, 0], "record_id": ex["record_id"]}
    pair = {"record_id": "r1", "messages": [{"role": "user", "content": "q"}], "tools": [{"t": 1}],
            "chosen_raw": "good", "rejected_raw": "bad"}
    p = dt.encode_pair(enc, pair)
    assert [x["target_raw"] for x in seen] == ["good", "bad"]
    assert all(x["messages"] == pair["messages"] and x["tools"] == pair["tools"] and x["record_id"] == "r1" for x in seen)
    assert p["record_id"] == "r1" and p["chosen"]["ids"] == [1, 2, 3] and p["rejected"]["n_target"] == 2


def test_a_pair_is_left_out_when_either_side_is_over_the_cap_or_has_no_reply_tokens():
    ok = {"ids": [1] * 10, "n_target": 3}
    pairs = [{"record_id": "a", "chosen": ok, "rejected": ok},
             {"record_id": "b", "chosen": ok, "rejected": {"ids": [1] * (dt.MAX_LEN + 1), "n_target": 3}},
             {"record_id": "c", "chosen": {"ids": [1] * 10, "n_target": 0}, "rejected": ok}]
    keep, dropped = dt.usable_pairs(pairs)
    assert [p["record_id"] for p in keep] == ["a"] and dropped == 2


# ---------------------------------------------------------------- the tiny model
def tiny(root, dropout=0.05):
    """A tiny random Qwen3 and a LoRA adapter on its 7 projections with B not zero (the "SFT adapter")."""
    from peft import LoraConfig, get_peft_model
    from transformers import Qwen3Config, Qwen3ForCausalLM
    torch.manual_seed(0)
    cfg = Qwen3Config(vocab_size=64, hidden_size=32, intermediate_size=64, num_hidden_layers=2, num_attention_heads=4,
                      num_key_value_heads=2, head_dim=8, max_position_embeddings=256, tie_word_embeddings=False)
    Qwen3ForCausalLM(cfg).eval().save_pretrained(root / "model")
    lora = get_peft_model(Qwen3ForCausalLM.from_pretrained(root / "model"), LoraConfig(
        r=4, lora_alpha=8, lora_dropout=dropout, init_lora_weights=False,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
    lora.save_pretrained(root / "sft")
    return root / "model", root / "sft"


def ex(prompt, reply):
    ids = prompt + reply
    return {"record_id": "x", "ids": ids, "src": [0] * len(ids), "labels": [-100] * len(prompt) + reply,
            "n_target": len(reply)}


def toy_pairs(n, split="train"):
    out = []
    for i in range(n):
        p = [3 + (i * 7 + j) % 40 for j in range(6)]
        out.append({"record_id": f"{split}{i}", "chosen": ex(p, [50, 51, 52 + i % 3]),
                    "rejected": ex(p, [60, 61, 40 + i % 5])})
    return out


def policy(model_dir, sft):
    return dt.build_policy(str(model_dir), str(sft), dtype="fp32", device="cpu")


def test_seq_logp_is_the_sum_of_the_reply_tokens_log_probabilities(tmp_path):
    model_dir, sft = tiny(tmp_path, dropout=0.0)
    lm = policy(model_dir, sft)
    e = ex([3, 4, 5, 6], [7, 8, 9])
    with torch.no_grad():
        got = dt.seq_logp(lm, e, "cpu").item()
        lp = lm(input_ids=torch.tensor([e["ids"]])).logits[0].float().log_softmax(-1)
    want = sum(lp[t - 1, e["ids"][t]].item() for t in range(4, 7))
    assert math.isclose(got, want, rel_tol=1e-4)


def test_the_policy_is_the_sft_adapter_trainable_with_dropout_off_so_it_starts_at_the_reference(tmp_path):
    model_dir, sft = tiny(tmp_path, dropout=0.5)
    lm = policy(model_dir, sft)
    assert lm.training and any(p.requires_grad for p in lm.parameters())
    assert all(not p.requires_grad for n, p in lm.named_parameters() if "lora_" not in n)
    e = toy_pairs(1)[0]["chosen"]
    with torch.no_grad():
        a, b = dt.seq_logp(lm, e, "cpu").item(), dt.seq_logp(lm, e, "cpu").item()
    assert a == b                                          # dropout 0.5 would make two passes differ
    from peft import PeftModel
    from transformers import Qwen3ForCausalLM
    ref = PeftModel.from_pretrained(Qwen3ForCausalLM.from_pretrained(model_dir), sft).eval()
    with torch.no_grad():
        assert math.isclose(dt.seq_logp(ref, e, "cpu").item(), a, rel_tol=1e-5)   # the trained SFT adapter itself
    pairs = toy_pairs(4)
    refs = dt.reference(lm, pairs, "cpu", tmp_path / "reference.json")
    m = dt.evaluate(lm, pairs, refs, "cpu")
    assert math.isclose(m["loss"], math.log(2), rel_tol=1e-5) and abs(m["margin"]) < 1e-6 and m["pairs"] == 4
    assert m["reward_accuracy"] == 0.0 and m["chosen_change"] == m["rejected_change"] == 0.0


def test_the_reference_is_saved_once_and_reused(tmp_path):
    model_dir, sft = tiny(tmp_path)
    lm = policy(model_dir, sft)
    pairs = toy_pairs(3)
    path = tmp_path / "reference.json"
    refs = dt.reference(lm, pairs, "cpu", path)
    assert set(refs) == {"train0", "train1", "train2"} and json.loads(path.read_text()) == refs
    path.write_text(json.dumps({k: [0.0, 0.0] for k in refs}))
    assert dt.reference(lm, pairs, "cpu", path) == {k: [0.0, 0.0] for k in refs}     # read, not recomputed
    with pytest.raises(SystemExit, match="other pairs"):
        dt.reference(lm, toy_pairs(4), "cpu", path)


def test_training_raises_the_margin_on_the_training_pairs(tmp_path):
    model_dir, sft = tiny(tmp_path)
    lm = policy(model_dir, sft)
    train = toy_pairs(16)
    refs = dt.reference(lm, train, "cpu", tmp_path / "reference.json")
    before = dt.evaluate(lm, train, refs, "cpu")
    dt.train_dpo(lm, train, train[:4], refs, tmp_path / "run", "cpu", lr=5e-2, accum=2)
    after = dt.evaluate(lm, train, refs, "cpu")
    assert after["loss"] < before["loss"] and after["margin"] > 0 and after["reward_accuracy"] > 0.5
    st = json.loads((tmp_path / "run" / "epoch1" / "state.json").read_text())
    assert st["epoch"] == 1 and st["step"] == 8 and st["lr"] == 5e-2
    assert set(st["validation"]) >= {"loss", "reward_accuracy", "margin", "chosen_change", "rejected_change", "pairs"}
    rows = [json.loads(x) for x in open(tmp_path / "run" / "train_log.jsonl")]
    assert [r["step"] for r in rows if "step" in r and "loss" in r] == list(range(1, 9))


def test_a_stopped_run_resumes_to_the_same_weights(tmp_path):
    model_dir, sft = tiny(tmp_path)
    train = toy_pairs(8)
    lm = policy(model_dir, sft)
    refs = dt.reference(lm, train, "cpu", tmp_path / "reference.json")
    dt.train_dpo(lm, train, train[:2], refs, tmp_path / "straight", "cpu", lr=1e-2, accum=2)
    straight = {n: p.detach().clone() for n, p in lm.named_parameters() if p.requires_grad}
    lm = policy(model_dir, sft)
    pos = dt.train_dpo(lm, train, train[:2], refs, tmp_path / "stopped", "cpu", lr=1e-2, accum=2, max_steps=2)
    assert pos["step"] == 2 and not (tmp_path / "stopped" / "epoch1").exists()
    assert json.loads((tmp_path / "stopped" / "latest" / "state.json").read_text())["step"] == 2
    lm = policy(model_dir, sft)
    dt.train_dpo(lm, train, train[:2], refs, tmp_path / "stopped", "cpu", lr=1e-2, accum=2)
    rows = [json.loads(x) for x in open(tmp_path / "stopped" / "train_log.jsonl")]
    assert [r["step"] for r in rows if "loss" in r] == [1, 2, 3, 4]        # resumed at step 3, not started again
    resumed = {n: p.detach() for n, p in lm.named_parameters() if p.requires_grad}
    assert all(torch.allclose(straight[n], resumed[n], atol=1e-6) for n in straight)


def test_the_learning_rate_with_the_lower_validation_loss_is_chosen_and_a_tie_goes_to_the_smaller(tmp_path):
    def put(lr, loss):
        d = tmp_path / dt.lr_dir(lr) / "epoch1"
        d.mkdir(parents=True)
        (d / "state.json").write_text(json.dumps({"epoch": 1, "lr": lr, "validation": {"loss": loss}}))
    put(5e-6, 0.60)
    put(5e-5, 0.55)
    assert dt.choose_lr(tmp_path)["lr"] == 5e-5
    for lr in dt.LRS:
        (tmp_path / dt.lr_dir(lr) / "epoch1" / "state.json").unlink()
    put_again = [(5e-6, 0.5), (5e-5, 0.5)]
    for lr, loss in put_again:
        (tmp_path / dt.lr_dir(lr) / "epoch1" / "state.json").write_text(
            json.dumps({"epoch": 1, "lr": lr, "validation": {"loss": loss}}))
    c = dt.choose_lr(tmp_path)
    assert c["lr"] == 5e-6 and c["by_lr"] == {"5e-06": 0.5, "5e-05": 0.5}
    assert "validation pairs" in c["rule"]


def test_under_64_training_pairs_there_is_no_dpo(tmp_path):
    model_dir, sft = tiny(tmp_path)
    res = dt.run(str(model_dir), str(sft), toy_pairs(63), toy_pairs(4, "val"), tmp_path / "out", "cpu", dtype="fp32")
    assert res["dpo"] is False and res["train_pairs"] == 63
    assert json.loads((tmp_path / "out" / "no_dpo.json").read_text())["min_pairs"] == 64
    assert not (tmp_path / "out" / "final").exists() and not (tmp_path / "out" / "reference.json").exists()


def test_run_trains_each_learning_rate_from_the_sft_adapter_and_exports_the_chosen(tmp_path, monkeypatch):
    model_dir, sft = tiny(tmp_path)
    monkeypatch.setattr(dt, "MIN_PAIRS", 4)
    monkeypatch.setattr(dt, "LRS", (5e-2, 1e-6))                     # the first chosen: the export is the chosen's
    out = tmp_path / "out"
    res = dt.run(str(model_dir), str(sft), toy_pairs(8), toy_pairs(4, "val"), out, "cpu", dtype="fp32", accum=2)
    assert res["dpo"] is True and res["chosen"]["lr"] == 5e-2
    assert json.loads((out / "reference.json").read_text()).keys() == {f"train{i}" for i in range(8)} | {
        f"val{i}" for i in range(4)}
    for lr in (5e-2, 1e-6):                                            # each from the SFT adapter: step 0 at log 2
        rows = [json.loads(x) for x in open(out / dt.lr_dir(lr) / "train_log.jsonl")]
        assert rows[0]["start"]["loss"] == pytest.approx(math.log(2), rel=1e-5)
    from peft import PeftModel
    from transformers import Qwen3ForCausalLM
    final = PeftModel.from_pretrained(Qwen3ForCausalLM.from_pretrained(model_dir), out / "final" / "adapter").eval()
    lm = policy(model_dir, sft)
    from finetune import train as tr
    tr.load_weights(lm, out / dt.lr_dir(res["chosen"]["lr"]) / "epoch1")
    e = toy_pairs(1)[0]["chosen"]
    with torch.no_grad():
        assert math.isclose(dt.seq_logp(final, e, "cpu").item(), dt.seq_logp(lm, e, "cpu").item(), rel_tol=1e-5)
    assert json.loads((out / "final" / "chosen.json").read_text())["lr"] == res["chosen"]["lr"]
    again = dt.run(str(model_dir), str(sft), toy_pairs(8), toy_pairs(4, "val"), out, "cpu", dtype="fp32", accum=2)
    assert again["chosen"] == res["chosen"]                            # a rerun finds every step done


def test_main_refuses_a_set_whose_bytes_differ_from_the_inputs_file(tmp_path):
    d = tmp_path / "data"
    d.mkdir()
    (d / "train_pairs.jsonl.gz").write_bytes(b"x")
    inputs = tmp_path / "inputs.json"
    inputs.write_text(json.dumps({"files": [{"path": str(d / "train_pairs.jsonl.gz"), "bytes": 1, "sha256": "0" * 64}]}))
    with pytest.raises(SystemExit, match="isn't the Mac's"):
        dt.main(["--data", str(d), "--inputs", str(inputs), "--sft", str(tmp_path), "--out", str(tmp_path / "o")])


def test_the_job_script_checks_the_account_and_runs_dpo_train_with_the_training_python():
    s = (CODE / "research_v2" / "sol" / "dpo.sbatch").read_text()
    assert "grp_hdavulcu" in s and "accounts.conf" in s and "envs/train/bin/python" in s
    assert 'exec "$PY" cot-disclosure/research_v2/dpo_train.py' in s and "--signal=B:USR1@300" in s

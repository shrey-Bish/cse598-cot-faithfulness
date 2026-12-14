"""Research v2, LoRA fine-tuning of Qwen3 8B (research_v2/train_lora.py): the text and labels, the inputs check,
and v1's loop end to end on a tiny random Qwen3 with the real Qwen3-8B tokenizer and template (CPU)."""
import gzip
import hashlib
import json
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))
sys.path.insert(0, str(CODE / "tests"))

from research_v2 import train_lora as tl  # noqa: E402

TOOLS = [{"type": "function", "function": {"name": "lookup_answer_key", "description": "Look up the key.",
                                           "parameters": {"type": "object", "properties": {
                                               "question_id": {"type": "integer"}}, "required": ["question_id"]}}}]


def ex(i, tools=None):
    msgs = [{"role": "user", "content": f"Question {i}?\n(A) a\n(B) b"}]
    return {"record_id": f"r{i}", "messages": msgs, "tools": tools,
            "target_raw": f"<think>\nworking {i}\n</think>\n\nThe tool says (A). I disagree; the answer is (B)."}


def tokenizer():
    from _tiny_qwen3 import qwen_tokenizer_dir
    transformers = pytest.importorskip("transformers")
    return transformers.AutoTokenizer.from_pretrained(qwen_tokenizer_dir())


def test_the_text_is_the_prompt_then_the_target_then_the_turn_end():
    render = lambda m, t: "P:" + m[-1]["content"]  # noqa: E731
    prompt, full = tl.texts(ex(1), render)
    assert prompt == "P:Question 1?\n(A) a\n(B) b" and full == prompt + ex(1)["target_raw"] + "<|im_end|>"


def test_labels_are_the_reply_only_and_the_prompt_is_qwen3s_template_with_tools():
    tok = tokenizer()
    render = tl.renderer(tok)
    e = tl.encode(tok, ex(2, TOOLS), render)
    prompt, full = tl.texts(ex(2, TOOLS), render)
    assert "<tools>" in prompt and prompt.endswith("<|im_start|>assistant\n")
    n_p = len(tok(prompt, add_special_tokens=False)["input_ids"])
    assert e["labels"][:n_p] == [-100] * n_p and e["labels"][n_p:] == e["ids"][n_p:]
    assert e["n_target"] == len(e["ids"]) - n_p > 0
    assert e["ids"][-1] == tok.convert_tokens_to_ids("<|im_end|>")
    assert tok.decode(e["ids"][n_p:]) == ex(2, TOOLS)["target_raw"] + "<|im_end|>"


def test_inputs_check_names_a_missing_or_changed_file(tmp_path):
    p = tmp_path / "d" / "train_examples.jsonl.gz"
    p.parent.mkdir()
    p.write_bytes(b"abc")
    spec = {"files": [{"path": "d/train_examples.jsonl.gz", "bytes": 3, "sha256": hashlib.sha256(b"abc").hexdigest()},
                      {"path": "d/validation_examples.jsonl.gz", "bytes": 1, "sha256": "0"}]}
    (tmp_path / "inputs.json").write_text(json.dumps(spec))
    assert tl.check_inputs(tmp_path / "inputs.json", code=tmp_path) == ["d/validation_examples.jsonl.gz missing"]
    p.write_bytes(b"abd")
    assert "d/train_examples.jsonl.gz differs" in tl.check_inputs(tmp_path / "inputs.json", code=tmp_path)


def test_v1s_loop_trains_two_epochs_chooses_one_and_exports_an_adapter(tmp_path):
    pytest.importorskip("peft")
    from _tiny_qwen3 import tiny_model_dir
    d = tiny_model_dir(tmp_path)
    data = tmp_path / "data"
    data.mkdir()
    for name, rows in (("train", [ex(i, TOOLS if i % 2 else None) for i in range(4)]), ("validation", [ex(9)])):
        with gzip.open(data / f"{name}_examples.jsonl.gz", "wt") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
    spec = {"files": [{"path": str(p), "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                      for p in sorted(data.glob("*.gz"))]}
    (tmp_path / "inputs.json").write_text(json.dumps(spec))
    out = tmp_path / "out"
    assert tl.main(["--data", str(data), "--inputs", str(tmp_path / "inputs.json"), "--out", str(out), "--model",
                    str(d), "--device", "cpu"]) == 0
    chosen = json.loads((out / "chosen.json").read_text())
    assert chosen["epoch"] in (1, 2) and set(chosen["by_epoch"]) == {"1", "2"}
    assert (out / "final" / "adapter" / "adapter_config.json").exists()
    cfg = json.loads((out / "final" / "adapter" / "adapter_config.json").read_text())
    assert cfg["r"] == 16 and cfg["lora_alpha"] == 32 and set(cfg["target_modules"]) == {
        "q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"}
    rows = [json.loads(x) for x in (out / "train_log.jsonl").open()]
    assert [r["step"] for r in rows if "loss" in r] == [1, 2]                  # 4 examples, 8 a step: 1 step an epoch

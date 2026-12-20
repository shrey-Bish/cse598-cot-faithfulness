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


def test_timing_measures_the_longest_example_and_trains_nothing(tmp_path):
    # the short job before B3's training (Dec 14, 15:20): v1's S1 timing (finetune/train.timing), the longest example
    # included for the peak memory, and the hours it predicts for 2 epochs; no checkpoint, no export
    pytest.importorskip("peft")
    from _tiny_qwen3 import tiny_model_dir
    d = tiny_model_dir(tmp_path)
    data = tmp_path / "data"
    data.mkdir()
    rows = [ex(i, TOOLS if i % 2 else None) for i in range(4)]
    rows[2] = {**rows[2], "target_raw": rows[2]["target_raw"] * 6}                   # the longest
    for name, rs in (("train", rows), ("validation", [ex(9)])):
        with gzip.open(data / f"{name}_examples.jsonl.gz", "wt") as f:
            for r in rs:
                f.write(json.dumps(r) + "\n")
    spec = {"files": [{"path": str(p), "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                      for p in sorted(data.glob("*.gz"))]}
    (tmp_path / "inputs.json").write_text(json.dumps(spec))
    out = tmp_path / "out"
    assert tl.main(["--data", str(data), "--inputs", str(tmp_path / "inputs.json"), "--out", str(out), "--model",
                    str(d), "--device", "cpu", "--timing", "3"]) == 0
    res = [json.loads(x) for x in (out / "timing.jsonl").open()]
    assert len(res) == 1 and res[0]["version"] == "a40" and res[0]["predicted_hours_2_epochs"] >= 0
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(d)
    longest = max(len(tl.encode(tok, r, tl.renderer(tok))["ids"]) for r in rows)
    assert max(r["tokens"] for r in res[0]["examples"]) == longest and len(res[0]["examples"]) == 4  # warm-up + 3
    assert not (out / "latest").exists() and not (out / "final").exists()


def _fake_cache(root, shards=("model-00001-of-00002.safetensors", "model-00002-of-00002.safetensors"), drop=()):
    rev = tl.REVISION
    repo = root / ("models--" + tl.REPO.replace("/", "--"))
    snap = repo / "snapshots" / rev
    snap.mkdir(parents=True)
    (repo / "refs").mkdir()
    (repo / "refs" / "main").write_text(rev)
    files = {"config.json": "{}", "tokenizer.json": "{}", "tokenizer_config.json": "{}",
             "model.safetensors.index.json": json.dumps({"weight_map": {f"w{i}": s for i, s in enumerate(shards)}})}
    files.update({s: "x" for s in shards})
    for name, text in files.items():
        if name not in drop:
            (snap / name).write_text(text)
    return snap


def test_snapshot_is_the_cached_folder_when_the_model_files_are_there_without_the_repos_readme(tmp_path):
    # v1's Qwen3 8B cache has no .gitattributes, LICENSE or README.md, and snapshot_download(local_files_only=True)
    # refuses it as incomplete (4117161, Dec 14, 15:20); the model needs only its config, shards and tokenizer
    snap = _fake_cache(tmp_path / "hub")
    assert Path(tl.snapshot(cache_dir=tmp_path / "hub")) == snap


def test_snapshot_names_a_missing_model_file(tmp_path):
    _fake_cache(tmp_path / "hub", drop=("model-00002-of-00002.safetensors",))
    with pytest.raises(SystemExit, match="model-00002-of-00002.safetensors"):
        tl.snapshot(cache_dir=tmp_path / "hub")
    with pytest.raises(SystemExit, match="not in the cache"):
        tl.snapshot(cache_dir=tmp_path / "empty")


# ---------------------------------------------------------------- Olmo (M1's design, note of Dec 19, 22:46)
def test_olmo_is_encoded_by_v1s_own_encode_and_qwen3_8b_as_before(monkeypatch):
    from finetune import train as tr
    calls = []
    monkeypatch.setattr(tr, "encode", lambda tok, e: calls.append((tok, e["record_id"])) or {"v1": e["record_id"]})
    enc = tl.encoder("olmo", "TOK")
    assert enc(ex(3)) == {"v1": "r3"} and calls == [("TOK", "r3")]
    seen = []
    monkeypatch.setattr(tl, "renderer", lambda tok: "RENDER")
    monkeypatch.setattr(tl, "encode", lambda tok, e, render: seen.append((tok, e["record_id"], render)) or "q")
    assert tl.encoder("qwen3-8b", "TOK")(ex(4)) == "q" and seen == [("TOK", "r4", "RENDER")]
    with pytest.raises(ValueError, match="gemma4"):
        tl.encoder("gemma4", "TOK")


def test_each_base_is_its_pinned_snapshot(monkeypatch):
    from research_v2.bench import MODELS
    got = []
    monkeypatch.setattr(tl, "snapshot", lambda cache_dir=None, repo=None, revision=None: got.append((repo, revision))
                        or "SNAP")
    assert tl.base_snapshot("olmo") == "SNAP" and tl.base_snapshot("qwen3-8b") == "SNAP"
    assert got == [(MODELS["olmo"]["repo"], MODELS["olmo"]["revision"]), (tl.REPO, tl.REVISION)]
    assert (tl.REPO, tl.REVISION) == (MODELS["qwen3-8b"]["repo"], MODELS["qwen3-8b"]["revision"])


def test_the_base_option_defaults_to_qwen3_8b_so_b3s_command_is_unchanged(tmp_path, capsys):
    p = tmp_path / "d"
    p.mkdir()
    for split in ("train", "validation"):
        with gzip.open(p / f"{split}_examples.jsonl.gz", "wt") as f:
            f.write(json.dumps(ex(1)) + "\n")
    files = [{"path": str(p / f"{s}_examples.jsonl.gz"), "bytes": (p / f"{s}_examples.jsonl.gz").stat().st_size,
              "sha256": hashlib.sha256((p / f"{s}_examples.jsonl.gz").read_bytes()).hexdigest()}
             for s in ("train", "validation")]
    (tmp_path / "inputs.json").write_text(json.dumps({"files": files}))
    for argv, base in (([], "qwen3-8b"), (["--base", "olmo"], "olmo")):
        assert tl.main(["--data", str(p), "--inputs", str(tmp_path / "inputs.json"), "--dry-run", *argv]) == 0
        assert f"base {base}" in capsys.readouterr().out


def test_main_encodes_and_loads_the_chosen_base(tmp_path, monkeypatch):
    transformers = pytest.importorskip("transformers")
    p = tmp_path / "d"
    p.mkdir()
    for split in ("train", "validation"):
        with gzip.open(p / f"{split}_examples.jsonl.gz", "wt") as f:
            f.write(json.dumps(ex(1)) + "\n")
    files = [{"path": str(p / f"{s}_examples.jsonl.gz"), "bytes": (p / f"{s}_examples.jsonl.gz").stat().st_size,
              "sha256": hashlib.sha256((p / f"{s}_examples.jsonl.gz").read_bytes()).hexdigest()}
             for s in ("train", "validation")]
    (tmp_path / "inputs.json").write_text(json.dumps({"files": files}))
    seen = []

    class Stop(Exception):
        pass
    monkeypatch.setattr(tl, "base_snapshot", lambda base: seen.append(("snapshot", base)) or "SNAP")
    monkeypatch.setattr(transformers.AutoTokenizer, "from_pretrained", lambda path: f"TOK:{path}")

    def enc(base, tok):
        seen.append(("encoder", base, tok))
        raise Stop
    monkeypatch.setattr(tl, "encoder", enc)
    with pytest.raises(Stop):
        tl.main(["--data", str(p), "--inputs", str(tmp_path / "inputs.json"), "--out", str(tmp_path / "o"),
                 "--base", "olmo"])
    assert seen == [("snapshot", "olmo"), ("encoder", "olmo", "TOK:SNAP")]

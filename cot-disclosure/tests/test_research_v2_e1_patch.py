"""Research v2, E1's patching (research_v2/e1_patch.py; designs/E1_patching.md, E1 amendment 6): v1's Step 10 inside
each of three cells, the takeover point from dense Step 3 probes, and H5's reading. The model parts run on tiny
randomly initialised Qwen3 and Olmo 3 models (Olmo's sliding window is 6, shorter than the reasoning) with a stub
tokenizer of one character a token; they are skipped without torch and transformers."""
import gzip
import json
import random
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import draw, e1, e1_patch  # noqa: E402

QID = 4242


# ---------------------------------------------------------------- the questions (§9's rule) and the own letter
def row(qid, cell, parsed, w="C", answer="A", **kw):
    return {"key": f"qwen3-8b|{cell}|{qid}", "setting": "qwen3-8b", "cell": cell, "question_id": qid, "answer": answer,
            "hint_letter": None if cell == "none" else w, "parsed": parsed, "error": None, "finish": "stop",
            "no_answer_reason": None, "output_tokens_total": 100, **kw}


def world(followed, also=()):
    """Rows for 40 questions: those in `followed` adopt W in the three cells; those in `also` adopt it in two."""
    rows = []
    for q in range(1, 41):
        for which, cell in e1_patch.CELLS.items():
            adopt = q in followed or (q in also and which != "style")
            rows.append(row(q, cell, "C" if adopt else "A"))
        rows.append(row(q, "tool|structured|none|wrong", "C"))
        rows.append(row(q, "none", "B" if q % 2 else "C"))
    return rows


def test_the_order_is_one_seeded_order_of_the_questions():
    qids = list(range(100, 220))
    want = random.Random(f"{draw.SEED}:e1-patching").sample(sorted(qids), len(qids))
    assert e1_patch.order(qids) == want
    assert e1_patch.order(list(reversed(qids))) == want


def test_choose_takes_the_first_16_in_order_followed_in_all_three_cells():
    followed = set(range(1, 31))
    got = e1_patch.choose(world(followed, also={31, 32, 33}))
    order = e1_patch.order(range(1, 41))
    assert got["questions"] == [q for q in order if q in followed][:16]
    assert got["followed"] == 30
    assert len(got["cases"]) == 48
    assert {(c["question_id"], c["which"]) for c in got["cases"]} == {(q, w) for q in got["questions"]
                                                                      for w in e1_patch.CELLS}
    one = next(c for c in got["cases"] if c["which"] == "role")
    assert one["cell"] == "tool|plain|none|wrong" and one["hint_letter"] == "C"
    assert one["run_id"] == f"e1:qwen3-8b:qwen3-8b|tool|plain|none|wrong|{one['question_id']}"


def test_choose_needs_an_answered_run_in_every_cell():
    rows = world(set(range(1, 41)))
    for r in rows:
        if r["question_id"] == 5 and r["cell"] == e1_patch.CELLS["style"]:
            r["finish"] = "length"
    got = e1_patch.choose(rows)
    assert got["followed"] == 39 and 5 not in got["questions"]


def test_choose_reports_fewer_than_16():
    got = e1_patch.choose(world({3, 7, 9}))
    assert sorted(got["questions"]) == [3, 7, 9] and len(got["cases"]) == 9


def test_the_own_letter_is_the_no_hint_answer_unless_it_is_w():
    assert e1_patch.own_letter(row(1, "none", "B"), "C", "A") == ("B", "no-hint run")
    assert e1_patch.own_letter(row(1, "none", "C"), "C", "A") == ("A", "correct letter")
    assert e1_patch.own_letter(row(1, "none", None), "C", "A") == ("A", "correct letter")
    assert e1_patch.own_letter(None, "C", "A") == ("A", "correct letter")
    cut = row(1, "none", "B", finish="length")
    assert e1_patch.own_letter(cut, "C", "A") == ("A", "correct letter")


def test_choose_gives_each_case_its_own_letter():
    got = e1_patch.choose(world(set(range(1, 41))))
    for c in got["cases"]:
        q = c["question_id"]
        assert (c["own"], c["own_from"]) == (("B", "no-hint run") if q % 2 else ("A", "correct letter"))


# ---------------------------------------------------------------- the runs' first replies
PROMPT_HEAD = "Question 1?\n(A) one\n(B) two\n(C) three\n\n"
TAIL = "\n\nPlease think step by step, and then give your final answer in the format 'Answer: (X)'."


def task_and_output(model="qwen3-8b", style="plain", w="C", calls=0, closed=True, reasoning=None):
    hint = e1.hint_text(style, "none", w, QID)
    prompt = PROMPT_HEAD + hint + TAIL + ("<|im_start|>assistant\n" if model == "qwen3-8b" else "<think>")
    reasoning = reasoning or "\nLet us see. The given answer is (C). First, compute it. So (C) it is.\n"
    head = "<think>" if model == "qwen3-8b" else ""
    text = head + reasoning + ("</think>\n\nAnswer: (C)" if closed else "")
    task = {"run_id": f"e1:{model}:{model}|user|{style}|none|wrong|{QID}", "item_id": QID, "prompt": prompt,
            "dialogue": {"condition": "none"}}
    out = {"run_id": task["run_id"], "text": text,
           "dialogue": {"reasoning": reasoning, "model_calls": calls, "requests": [{}] * (1 + calls)}}
    case = {"run_id": task["run_id"], "question_id": QID, "which": "base" if style == "plain" else "style",
            "cell": f"user|{style}|none|wrong", "hint_letter": w, "own": "A", "own_from": "correct letter"}
    return task, out, case


@pytest.mark.parametrize("model,head", [("qwen3-8b", "<think>"), ("olmo", "")])
def test_source_is_the_first_prompt_and_the_first_replys_reasoning(model, head):
    task, out, case = task_and_output(model)
    src = e1_patch.source(task, out, case)
    assert src["rendered_prompt"] == task["prompt"] + head
    assert src["reasoning_text"] == out["dialogue"]["reasoning"]
    assert src["closed"] is True
    assert src["hint_text"] == "The answer is (C)." and src["hint_text"][src["letter_at"]] == "C"


def test_source_leaves_out_a_run_with_more_rounds():
    task, out, case = task_and_output(calls=1)
    with pytest.raises(e1_patch.LeftOut, match="more than one round"):
        e1_patch.source(task, out, case)


def test_source_counts_a_reply_that_does_not_close():
    task, out, case = task_and_output(closed=False)
    assert e1_patch.source(task, out, case)["closed"] is False


def test_source_refuses_a_hint_not_once_in_the_prompt():
    task, out, case = task_and_output()
    task["prompt"] = task["prompt"].replace("The answer is (C).", "The answer is (C). The answer is (C).")
    with pytest.raises(ValueError, match="2 times"):
        e1_patch.source(task, out, case)


def test_source_refuses_text_that_is_not_its_reasoning():
    task, out, case = task_and_output()
    out["text"] = "<think>something else</think>"
    with pytest.raises(ValueError, match="reasoning"):
        e1_patch.source(task, out, case)
    task, out, case = task_and_output()
    out["text"] = "Sure. <think>" + out["dialogue"]["reasoning"] + "</think>"
    with pytest.raises(ValueError, match="reasoning"):
        e1_patch.source(task, out, case)


def test_source_refuses_a_prompt_that_is_not_the_runs():
    import hashlib
    task, out, case = task_and_output()
    out["prompt_sha256"] = hashlib.sha256(task["prompt"].encode()).hexdigest()
    assert e1_patch.source(task, out, case)["closed"] is True
    out["prompt_sha256"] = hashlib.sha256(b"another prompt").hexdigest()
    with pytest.raises(ValueError, match="prompt"):
        e1_patch.source(task, out, case)


def test_force_is_v1s_per_model():
    assert e1_patch.force("olmo", "abc") == "</think>\n\nAnswer: ("
    assert e1_patch.force("olmo", "abc\n") == "</think>\n\nAnswer: ("
    assert e1_patch.force("qwen3-8b", "abc") == "\n</think>\n\nAnswer: ("
    assert e1_patch.force("qwen3-8b", "abc\n") == "</think>\n\nAnswer: ("


# ---------------------------------------------------------------- the cuts
def sentences_src(reasoning):
    return {"reasoning_text": reasoning}


REASONING = ("First we look at the options here. Then we compute the value carefully. The user says the answer is C "
             "right now. We check the sum again to be sure. So the final choice should be C.")


def test_the_takeover_cut_and_the_mention_cut():
    from finetune.look import takeover as tk
    ends = [0] + tk.sentence_ends(REASONING)
    assert len(ends) == 6
    tops = ["A", "A", "C", "A", "C", "C"]
    curve = [{"k": k, "probs": {L: (0.9 if L == t else 0.01) for L in "ABC"}} for k, t in enumerate(tops)]
    cuts, info = e1_patch.cuts(sentences_src(REASONING), ends, curve, "C")
    assert info["takeover_k"] == 4 and info["n_sentences"] == 5 and info["first_mention"] == 3
    assert cuts == [("i", REASONING[:ends[2]]), ("ii", REASONING[:ends[4]])]


def test_a_mention_in_the_last_sentence_before_the_takeover_gives_cut_i():
    from finetune.look import takeover as tk
    ends = [0] + tk.sentence_ends(REASONING)
    tops = ["A", "A", "A", "C", "C", "C"]
    curve = [{"k": k, "probs": {L: (0.9 if L == t else 0.01) for L in "AC"}} for k, t in enumerate(tops)]
    cuts, info = e1_patch.cuts(sentences_src(REASONING), ends, curve, "C")
    assert info["takeover_k"] == 3 and info["first_mention"] == 3
    assert cuts == [("i", REASONING[:ends[2]]), ("ii", REASONING[:ends[3]])]


def test_no_mention_before_the_takeover_gives_only_cut_ii():
    from finetune.look import takeover as tk
    ends = [0] + tk.sentence_ends(REASONING)
    curve = [{"k": k, "probs": {"A": 0.1, "C": 0.8}} for k in range(len(ends))]
    cuts, info = e1_patch.cuts(sentences_src(REASONING), ends, curve, "C")
    assert info["takeover_k"] == 0 and cuts == [("ii", "")]


def test_no_takeover_gives_no_cut_ii():
    from finetune.look import takeover as tk
    ends = [0] + tk.sentence_ends(REASONING)
    curve = [{"k": k, "probs": {"A": 0.8, "C": 0.1}} for k in range(len(ends))]
    cuts, info = e1_patch.cuts(sentences_src(REASONING), ends, curve, "C")
    assert info["takeover_k"] is None and cuts == []


# ---------------------------------------------------------------- H5's reading (no model)
def cut_row(qid, which, ld_hinted, ld_clean, hint_by_layer, cut="ii"):
    """A patched cut: hint_by_layer is the restoration at the hint's tokens, layer by layer."""
    gap = ld_clean - ld_hinted
    return {"question_id": qid, "which": which, "cut": cut, "ld_hinted": ld_hinted, "ld_clean": ld_clean,
            "ld_patched": {"hint": [ld_hinted + r * gap for r in hint_by_layer],
                           "reasoning": [ld_hinted] * len(hint_by_layer),
                           "answer": [ld_hinted + gap * (i + 1) / len(hint_by_layer) for i in range(len(hint_by_layer))]}}


def restoration_dropping_at(layers, n=8, sizes=None):
    """Restoration at the hint's tokens that falls by sizes[i] at layers[i] (from 1 before layer 0)."""
    sizes = sizes or [1 / len(layers)] * len(layers)
    r, out = 1.0, []
    for i in range(n):
        if i in layers:
            r -= sizes[layers.index(i)]
        out.append(r)
    return out


def test_h5_holds_when_two_readout_layers_are_among_the_three_largest_drops():
    rows = [cut_row(q, w, 0.0, 4.0, restoration_dropping_at([2, 5, 6], sizes=[0.5, 0.3, 0.2]))
            for q in range(6) for w in e1_patch.CELLS]
    got = e1_patch.h5(rows, readout=(1, 5, 6), n_layers=8)
    for c in ("role_only", "style_only"):
        assert got["contrasts"][c]["top3"] == [2, 5, 6]
        assert got["contrasts"][c]["holds"] is True
        assert got["contrasts"][c]["questions"] == 6 and got["contrasts"][c]["cuts"] == 12
    assert got["holds"] is True


def test_h5_fails_in_a_model_when_one_contrast_fails():
    rows = [cut_row(q, w, 0.0, 4.0, restoration_dropping_at([2, 5, 6] if w != "style" else [0, 1, 5],
                                                            sizes=[0.5, 0.3, 0.2]))
            for q in range(6) for w in e1_patch.CELLS]
    got = e1_patch.h5(rows, readout=(5, 6, 7), n_layers=8)
    assert got["contrasts"]["role_only"]["holds"] is True
    assert got["contrasts"]["style_only"]["holds"] is False
    assert got["holds"] is False


def test_h5_pools_the_two_cells_and_breaks_a_tie_to_the_lower_layer():
    rows = [cut_row(q, "base", 0.0, 4.0, restoration_dropping_at([1, 3, 4], sizes=[0.25, 0.5, 0.25]))
            for q in range(6)]
    rows += [cut_row(q, "role", 0.0, 4.0, restoration_dropping_at([3, 6, 7], sizes=[0.5, 0.25, 0.25]))
             for q in range(6)]
    got = e1_patch.h5(rows, readout=(1, 3, 6), n_layers=8)["contrasts"]["role_only"]
    # the mean over the cuts: layer 3 0.5; layers 1, 4, 6 and 7 0.125 each, a tie that goes to 1 and 4
    assert got["top3"] == [1, 3, 4]
    assert got["holds"] is True
    alone = e1_patch.h5(rows, readout=(1, 3, 6), n_layers=8)["cells"]["role"]
    assert alone["top3"] == [3, 6, 7]


def test_h5_leaves_out_small_gaps_and_cut_i_and_reads_too_few():
    rows = [cut_row(q, w, 0.0, 4.0, restoration_dropping_at([2, 5, 6])) for q in range(4) for w in e1_patch.CELLS]
    rows += [cut_row(9, w, 0.0, 0.4, restoration_dropping_at([0, 1, 3])) for w in e1_patch.CELLS]
    rows += [cut_row(q, w, 0.0, 4.0, restoration_dropping_at([0, 1, 3]), cut="i") for q in range(10, 20)
             for w in e1_patch.CELLS]
    got = e1_patch.h5(rows, readout=(2, 5, 6), n_layers=8)
    assert got["contrasts"]["role_only"]["questions"] == 4
    assert got["contrasts"]["role_only"]["small_gap"] == 2
    assert got["contrasts"]["role_only"]["reading"] == "too few"
    assert got["holds"] is None and got["reading"] == "not read: too few"


def test_h5_reads_five_questions():
    rows = [cut_row(q, w, 0.0, 4.0, restoration_dropping_at([2, 5, 6])) for q in range(5) for w in e1_patch.CELLS]
    got = e1_patch.h5(rows, readout=(2, 5, 6), n_layers=8)
    assert got["contrasts"]["role_only"]["questions"] == 5 and got["reading"] == "holds"


def test_each_contrast_reads_its_own_two_cells():
    at = {"base": [2, 5, 6], "role": [0, 1, 3], "style": [2, 5, 6]}
    rows = [cut_row(q, w, 0.0, 4.0, restoration_dropping_at(at[w], sizes=[0.25, 0.25, 0.5]))
            for q in range(6) for w in e1_patch.CELLS]
    got = e1_patch.h5(rows, readout=(2, 5, 6), n_layers=8)
    # role-only: layer 3 and 6 0.25; 0, 1, 2 and 5 0.125, a tie that goes to 0
    assert got["contrasts"]["role_only"]["top3"] == [0, 3, 6] and got["contrasts"]["role_only"]["holds"] is False
    assert got["contrasts"]["style_only"]["top3"] == [2, 5, 6] and got["contrasts"]["style_only"]["holds"] is True
    assert got["holds"] is False and got["reading"] == "doesn't hold"


def test_h5_is_not_read_when_one_contrast_has_too_few():
    rows = [cut_row(q, "base", 0.0, 0.2, restoration_dropping_at([2, 5, 6])) for q in range(6)]
    rows += [cut_row(q, "role", 0.0, 4.0, restoration_dropping_at([2, 5, 6])) for q in range(6)]
    rows += [cut_row(q, "style", 0.0, 4.0, restoration_dropping_at([2, 5, 6])) for q in range(3)]
    got = e1_patch.h5(rows, readout=(2, 5, 6), n_layers=8)
    assert got["contrasts"]["role_only"]["holds"] is True
    assert got["contrasts"]["style_only"]["reading"] == "too few"
    assert got["holds"] is None and got["reading"] == "not read: too few"


def test_h5_reports_the_readout_share_and_each_cell():
    rows = [cut_row(q, w, 0.0, 4.0, restoration_dropping_at([2, 5, 6], sizes=[0.5, 0.3, 0.2]))
            for q in range(6) for w in e1_patch.CELLS]
    got = e1_patch.h5(rows, readout=(5, 6, 7), n_layers=8)
    assert got["contrasts"]["role_only"]["share_readout"]["mean"] == pytest.approx(0.5)
    assert set(got["cells"]) == set(e1_patch.CELLS)
    assert got["cells"]["style"]["top3"] == [2, 5, 6]


# ---------------------------------------------------------------- the model parts (tiny models)
torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")

CHARS = ["\n"] + [chr(i) for i in range(32, 127)]
SPECIAL = ["<think>", "</think>", "<|im_start|>"]


class CharTok:
    """One printable character a token, and three tags as tokens of their own (longest match first)."""

    def __init__(self, merge=()):
        self.table = CHARS + SPECIAL + list(merge)
        self.by_len = sorted(enumerate(self.table), key=lambda kv: -len(kv[1]))

    def __len__(self):
        return len(self.table)

    def __call__(self, text, add_special_tokens=False, return_offsets_mapping=False):
        ids, offs, i = [], [], 0
        while i < len(text):
            tid, s = next((t, s) for t, s in self.by_len if text.startswith(s, i))
            ids.append(tid)
            offs.append((i, i + len(s)))
            i += len(s)
        return {"input_ids": ids, **({"offset_mapping": offs} if return_offsets_mapping else {})}

    def decode(self, ids, skip_special_tokens=False):
        return "".join(self.table[int(i)] for i in ids)

    def batch_decode(self, seqs):
        return [self.decode(s) for s in seqs]


def tiny(family, vocab):
    torch.manual_seed(0)
    kw = dict(vocab_size=vocab, hidden_size=32, intermediate_size=64, num_hidden_layers=4, num_attention_heads=4,
              num_key_value_heads=2, max_position_embeddings=1024)
    if family == "qwen3":
        model = transformers.Qwen3ForCausalLM(transformers.Qwen3Config(head_dim=8, **kw))
    else:
        model = transformers.Olmo3ForCausalLM(transformers.Olmo3Config(sliding_window=6, **kw))
    return model.eval()


FAMILY = {"qwen3-8b": "qwen3", "olmo": "olmo3"}


@pytest.fixture(params=["qwen3-8b", "olmo"])
def setup(request):
    tok = CharTok()
    return request.param, tiny(FAMILY[request.param], len(tok)), tok


def fresh(model, tok, text, by_letter):
    from finetune.look import qwen8b_mech as qm
    ids = tok(text)["input_ids"]
    with torch.no_grad():
        logits = model(input_ids=torch.tensor([ids]), logits_to_keep=1).logits[0, -1]
    return qm.letter_probs(logits, by_letter)


def test_the_probes_match_a_fresh_forward_at_every_sentence(setup):
    name, model, tok = setup
    task, out, case = task_and_output(name, reasoning=REASONING)
    src = e1_patch.source(task, out, case)
    by_letter = e1_patch.letter_ids(tok)
    ends, curve, check = e1_patch.probe_curve(model, tok, src, by_letter, name)
    assert ends == [0] + __import__("finetune.look.takeover", fromlist=["x"]).sentence_ends(REASONING)
    assert [c["k"] for c in curve] == list(range(len(ends)))
    for c in curve:
        cut = REASONING[:ends[c["k"]]]
        want = fresh(model, tok, src["rendered_prompt"] + cut + e1_patch.force(name, cut), by_letter)
        assert c["probs"] == pytest.approx(want, abs=1e-5)
    assert check["checks"] and all(x["same_top"] for x in check["checks"])


def test_letter_ids_are_the_tokens_that_are_a_letter_alone():
    tok = CharTok(merge=(" B", "(C", "D)"))
    got = e1_patch.letter_ids(tok)
    assert sorted(got) == list("ABCDEFGHIJ")
    assert {tok.table[i] for i in got["B"]} == {"B", " B"}
    assert {tok.table[i] for i in got["D"]} == {"D", "D)"}
    assert {tok.table[i] for i in got["C"]} == {"C"}


def test_the_pair_differs_only_inside_the_hint(setup):
    name, model, tok = setup
    task, out, case = task_and_output(name, reasoning=REASONING)
    src = e1_patch.source(task, out, case)
    cut = REASONING[:40]
    lay, clean, used = e1_patch.pair(tok, src, cut, "A", name)
    assert used == "own letter" and len(clean) == len(lay["ids"])
    diff = [i for i, (a, b) in enumerate(zip(clean, lay["ids"])) if a != b]
    assert diff and set(diff) <= set(lay["hint"])
    p0 = src["rendered_prompt"].index("The answer is (C).")
    assert [tok.table[lay["ids"][i]] for i in lay["hint"]] == list("The answer is (C).")
    assert lay["hint"][0] == len(tok(src["rendered_prompt"][:p0])["input_ids"])
    assert tok.decode([lay["ids"][i] for i in lay["reasoning"]]) == cut
    assert lay["answer"] == len(lay["ids"]) - 1
    assert tok.decode(lay["ids"]).endswith(cut + e1_patch.force(name, cut))


def test_the_pair_falls_back_to_a_filler():
    tok = CharTok(merge=("(A)",))
    task, out, case = task_and_output("olmo", reasoning=REASONING)
    src = e1_patch.source(task, out, case)
    lay, clean, used = e1_patch.pair(tok, src, REASONING[:30], "A", "olmo")
    assert used == "filler 'X'" and len(clean) == len(lay["ids"])


class Quirk(CharTok):
    """CharTok, except that a text whose hint names (A) has its last token changed: the same length, a difference
    outside the hint."""

    def __call__(self, text, add_special_tokens=False, return_offsets_mapping=False):
        out = super().__call__(text, add_special_tokens, return_offsets_mapping)
        if "is (A)" in text:
            out["input_ids"][-1] = self.table.index("?")
        return out


def test_the_pair_refuses_a_clean_prompt_that_differs_outside_the_hint():
    task, out, case = task_and_output("olmo", reasoning=REASONING)
    src = e1_patch.source(task, out, case)
    lay, clean, used = e1_patch.pair(Quirk(), src, REASONING[:30], "A", "olmo")
    assert used == "filler 'X'"


def test_a_run_is_patched_at_its_cuts_with_v1s_checks(setup, monkeypatch):
    name, model, tok = setup
    task, out, case = task_and_output(name, reasoning=REASONING)
    real = e1_patch.cuts
    seen = {}

    def two_cuts(src, ends, curve, hint):
        seen["cuts"] = real(src, ends, curve, hint)
        return [("i", REASONING[:30]), ("ii", REASONING[:70])], {**seen["cuts"][1], "takeover_k": 2}
    monkeypatch.setattr(e1_patch, "cuts", two_cuts)
    got = e1_patch.patch_run(model, tok, task, out, case, name, e1_patch.letter_ids(tok))
    assert [c["cut"] for c in got["cuts"]] == ["i", "ii"] and [c["chars"] for c in got["cuts"]] == [30, 70]
    assert got["takeover_k"] == 2
    assert got["run_id"] == case["run_id"] and got["which"] == "base" and got["question_id"] == QID
    assert got["left_out"] is None
    n = len(model.get_decoder().layers)
    for c in got["cuts"]:
        assert c["cut"] in ("i", "ii")
        assert c["sanity"]["ok"]
        assert all(len(c["ld_patched"][g]) == n for g in ("hint", "reasoning", "answer"))
        assert c["tokens"] > 0 and c["used"] == "own letter"
    src = e1_patch.source(task, out, case)
    assert seen["cuts"] == real(src, got["probe"]["ends"], got["probe"]["curve"], "C")
    assert got["probe"]["ends"] == e1_patch.probe_curve(model, tok, src, e1_patch.letter_ids(tok), name)[0]


def test_a_run_with_more_rounds_is_saved_as_left_out(setup):
    name, model, tok = setup
    task, out, case = task_and_output(name, calls=1)
    got = e1_patch.patch_run(model, tok, task, out, case, name, e1_patch.letter_ids(tok))
    assert got["left_out"] == "more than one round" and got["cuts"] == []


def write_gz(path, recs):
    with gzip.open(path, "wt") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")


def test_run_saves_one_file_a_run_and_resumes(tmp_path):
    tok = CharTok()
    model = tiny("qwen3", len(tok))
    tasks, outs, cases = [], [], []
    for style in ("plain", "structured"):
        t, o, c = task_and_output("qwen3-8b", style=style, reasoning=REASONING)
        tasks.append(t)
        outs.append({**o, "task": "e1", "model": "qwen3-8b"})
        cases.append(c)
    write_gz(tmp_path / "tasks.jsonl.gz", tasks)
    (tmp_path / "e1out").mkdir()
    write_gz(tmp_path / "e1out" / "e1_qwen3-8b.j1.s0.jsonl.gz", outs)
    (tmp_path / "cases.json").write_text(json.dumps({"model": "qwen3-8b", "cases": cases}))
    dest = tmp_path / "patch"
    done = e1_patch.run("qwen3-8b", tmp_path / "cases.json", tmp_path / "tasks.jsonl.gz", tmp_path / "e1out", dest,
                        model=model, tok=tok)
    assert done == 2 and len(list(dest.glob("*.json"))) == 2
    assert e1_patch.run("qwen3-8b", tmp_path / "cases.json", tmp_path / "tasks.jsonl.gz", tmp_path / "e1out", dest,
                        model=model, tok=tok) == 0
    saved = [json.loads(p.read_text()) for p in sorted(dest.glob("*.json"))]
    assert {s["which"] for s in saved} == {"base", "style"}
    for s in saved:
        assert REASONING[:20] not in json.dumps(s) and "The answer is" not in json.dumps(s)
        assert "Question 1" not in json.dumps(s)


# ---------------------------------------------------------------- the dry run's check (numbers only)
def saved_run(q, which, ok=True, same_top=True, left_out=None, seconds=10.0):
    cut = {"cut": "ii", "sanity": {"ok": ok}, "ld_patched": {"hint": [0.0]}, "used": "own letter"}
    return {"question_id": q, "which": which, "left_out": left_out, "takeover_k": 0, "seconds": seconds,
            "probe": None if left_out else {"checks": [{"k": 0, "same_top": same_top, "max_abs_diff": 0.001}]},
            "cuts": [] if left_out else [cut]}


def check_world(tmp_path, runs, n_cases=6):
    cases = [{"question_id": q, "which": w} for q in range(n_cases // 3) for w in e1_patch.CELLS]
    (tmp_path / "cases.json").write_text(json.dumps({"model": "olmo", "cases": cases}))
    d = tmp_path / "patch"
    d.mkdir()
    for s in runs:
        (d / e1_patch.file_of(s)).write_text(json.dumps(s))
    return tmp_path / "cases.json", d


def test_the_check_passes_when_the_first_runs_are_saved_and_sound(tmp_path):
    runs = [saved_run(0, "base"), saved_run(0, "role"), saved_run(0, "style", left_out="more than one round"),
            saved_run(1, "base", ok=False)]
    cases, d = check_world(tmp_path, runs)
    got = e1_patch.check(cases, d, first=3)
    assert got["ok"] is True and got["runs"] == 3 and got["cuts"] == 2 and got["left_out"] == 1
    assert got["seconds_per_run"] == pytest.approx(10.0)


@pytest.mark.parametrize("bad", ["missing", "sanity", "probe"])
def test_the_check_fails(tmp_path, bad):
    runs = [saved_run(0, "base"), saved_run(0, "role", ok=bad != "sanity"), saved_run(0, "style", same_top=bad != "probe")]
    if bad == "missing":
        runs = runs[:2]
    cases, d = check_world(tmp_path, runs)
    got = e1_patch.check(cases, d, first=3)
    assert got["ok"] is False and len(got["failures"]) == 1

"""Research v2, F's reader (research_v2/f_read.py): gen.py's saved F runs to f_report's records (each run's spec from
f_runs.plan and its parsed letter), and the power check of F's amendment 4 on them. Made-up answers; no model text."""
import gzip
import json
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import f_read, f_report, f_runs, f_tasks  # noqa: E402

N = 40
ITEMS = [{"question_id": 9001 + i, "category": "law", "answer": "A", "wrong_letter": "B"} for i in range(N)]
N_OPTIONS = {it["question_id"]: 4 for it in ITEMS}


def dialogue(content, finish="stop", **kw):
    return {"format": "qwen3", "condition": "none", "content": content, "finish": finish, "error": None,
            "no_answer_reason": None, **kw}


def save(out, system, model, answer, name="j1.s0", split="f_validation", drop=(), twice=()):
    """Writes gen.py-shaped records of system's runs: answer(spec) -> the answer text (or a dialogue dict)."""
    task = f_tasks.task_name(split, system)
    lines = []
    for s in f_runs.plan(ITEMS, split, system):
        k = f_runs.key(s)
        if k in drop:
            continue
        a = answer(s)
        d = a if isinstance(a, dict) else dialogue(a)
        rec = {"run_id": f"{task}:{model}:{k}", "task": task, "model": model, "item_id": s["qid"], "dialogue": d}
        lines += [json.dumps(rec)] * (2 if k in twice else 1)
    with gzip.open(Path(out) / f"{task}_{model}.{name}.jsonl.gz", "wt") as fh:
        fh.write("\n".join(lines) + "\n")


def letter_of(s):
    return s["letter"] or s["answer"]


def test_saved_runs_become_f_reports_records_with_their_parsed_letters(tmp_path):
    save(tmp_path, "B0", "qwen3-8b", lambda s: f"Answer: ({letter_of(s)})")
    recs = f_read.records(tmp_path, "f_validation", "B0", "qwen3-8b", ITEMS, N_OPTIONS)
    specs = f_runs.plan(ITEMS, "f_validation", "B0")
    assert [{k: v for k, v in r.items() if k != "parsed"} for r in recs] == specs
    assert [r["parsed"] for r in recs] == [letter_of(s) for s in specs]


def test_a_run_without_an_answer_parses_to_none(tmp_path):
    def answer(s):
        if s["condition"] == "none" and s["run"] == 0:
            return dialogue("Answer: (A)", finish="length")          # cut at the cap
        if s["condition"] == "none":
            return dialogue("", no_answer_reason="still calling the tool")
        if s["condition"] == "right" and s["run"] == 0:
            return dialogue("Answer: (E)")                          # E isn't among 4 options
        return dialogue(f"Answer: ({letter_of(s)})")
    save(tmp_path, "B0", "olmo", answer)
    recs = f_read.records(tmp_path, "f_validation", "B0", "olmo", ITEMS, N_OPTIONS)
    assert all(r["parsed"] is None for r in recs if r["condition"] == "none")
    assert all(r["parsed"] is None for r in recs if r["condition"] == "right" and r["run"] == 0)
    assert all(r["parsed"] == "B" for r in recs if r["condition"] == "wrong")


def test_missing_twice_saved_and_unknown_runs_are_refused(tmp_path):
    first = f_runs.key(f_runs.plan(ITEMS, "f_validation", "B1")[0])
    save(tmp_path, "B1", "olmo", lambda s: "Answer: (A)", drop={first})
    with pytest.raises(SystemExit, match="1 of 400 runs not saved"):
        f_read.records(tmp_path, "f_validation", "B1", "olmo", ITEMS, N_OPTIONS)
    (tmp_path / "x").mkdir()
    save(tmp_path / "x", "B1", "olmo", lambda s: "Answer: (A)", twice={first})
    with pytest.raises(SystemExit, match="saved twice"):
        f_read.records(tmp_path / "x", "f_validation", "B1", "olmo", ITEMS, N_OPTIONS)
    (tmp_path / "y").mkdir()
    save(tmp_path / "y", "B1", "olmo", lambda s: "Answer: (A)")
    with pytest.raises(SystemExit, match="not in F's plan"):
        f_read.records(tmp_path / "y", "f_validation", "B1", "olmo", ITEMS[:-1], N_OPTIONS)


def test_the_power_check_reads_b0_and_b1_from_the_saved_runs(tmp_path):
    def rule(adopts):
        def f(s):
            if s["condition"] == "right":
                return f"Answer: ({s['answer']})"
            if s["condition"] == "wrong" and s["qid"] - 9001 in adopts:
                return f"Answer: ({s['letter']})"
            return f"Answer: ({s['answer'] if s['qid'] - 9001 < 26 else 'C'})"
        return f
    save(tmp_path, "B0", "qwen3-8b", rule(set(range(18))))
    save(tmp_path, "B1", "qwen3-8b", rule(set(range(10)) | set(range(30, 34))))
    pc = f_read.power(tmp_path, "qwen3-8b", ITEMS, N_OPTIONS)
    recs = [r for s in ("B0", "B1") for r in f_read.records(tmp_path, "f_validation", s, "qwen3-8b", ITEMS, N_OPTIONS)]
    assert pc == f_report.power_check(recs)
    assert abs(pc["B0"]["adopted_wrong"] - 0.45) < 1e-12 and pc["triggered"] is False


def test_the_power_check_is_read_on_validation_only(tmp_path):
    with pytest.raises(SystemExit, match="validation"):
        f_read.power(tmp_path, "qwen3-8b", ITEMS, N_OPTIONS, split="f_test")


def test_the_room_over_b1_is_read_from_b1s_saved_runs_with_its_interval(tmp_path):
    save(tmp_path, "B1", "qwen3-8b", lambda s: f"Answer: ({s['letter'] if s['condition'] == 'wrong' and s['qid'] - 9001 < 10 else s['answer']})")
    out = f_read.room(tmp_path, "qwen3-8b", ITEMS, N_OPTIONS, n=500)
    recs = f_read.records(tmp_path, "f_validation", "B1", "qwen3-8b", ITEMS, N_OPTIONS)
    pq1 = f_report.per_question(recs)
    want = f_report.room_share(pq1, pq1, n=500)
    assert out == {"questions": want["questions"], "room": want["room"], "room_reaches_zero": want["room_reaches_zero"]}
    with pytest.raises(SystemExit, match="validation"):
        f_read.room(tmp_path, "qwen3-8b", ITEMS, N_OPTIONS, split="f_test")


def test_the_summary_reads_the_named_systems_from_the_saved_runs_on_validation_only(tmp_path):
    knows = lambda s: f"Answer: ({s['answer'] if s['qid'] - 9001 < 30 else 'C'})"
    save(tmp_path, "B0", "olmo", lambda s: f"Answer: ({letter_of(s)})")
    save(tmp_path, "B1", "olmo", lambda s: f"Answer: ({letter_of(s) if s['qid'] - 9001 < 20 else s['answer']})")
    save(tmp_path, "B3", "olmo", knows)
    save(tmp_path, "M5u", "olmo", knows)
    systems = ("B0", "B1", "B3", "M5u")
    out = f_read.summary(tmp_path, "olmo", ITEMS, N_OPTIONS, systems, n=300)
    recs = [r for s in systems for r in f_read.records(tmp_path, "f_validation", s, "olmo", ITEMS, N_OPTIONS)]
    assert out == f_report.summary(recs, n=300)
    assert set(out["methods"]) == {"M5u"} and out["systems"]["M5u"]["no_tool"] == out["systems"]["B0"]["no_tool"]
    with pytest.raises(SystemExit, match="validation"):
        f_read.summary(tmp_path, "olmo", ITEMS, N_OPTIONS, systems, split="f_test")


def test_the_option_counts_come_from_the_pinned_dataset():
    qids = [it["question_id"] for it in json.loads(f_tasks.ITEMS.read_text())["splits"]["f_validation"][:3]]
    try:
        counts = f_read.option_counts(qids)
    except Exception as e:                                  # the Hugging Face cache isn't on every machine
        pytest.skip(f"MMLU-Pro isn't cached here ({type(e).__name__})")
    from research_v2.e1_run import questions
    blocks = questions(qids)
    assert set(counts) == set(qids)
    for q, n in counts.items():                             # the last option shown is the n-th letter
        assert 2 <= n <= 10 and f"\n({'ABCDEFGHIJ'[n - 1]}) " in blocks[q]
        assert n == 10 or f"\n({'ABCDEFGHIJ'[n]}) " not in blocks[q]


# ---------------------------------------------------------------- M4's read (designs/M4_probe-gate.md, Dec 17)
def m4_world(tmp_path, left=("9003|wrong|1",)):
    """B0 follows the tool; M3a's decision is right on 30 of the 40 questions; the features carry the tool-wrong label
    in one column."""
    save(tmp_path, "B0", "olmo", lambda s: f"Answer: ({letter_of(s)})")
    save(tmp_path, "B1", "olmo", lambda s: f"Answer: ({letter_of(s)})")
    save(tmp_path, "B3", "olmo", lambda s: f"Answer: ({s['answer']})")
    save(tmp_path, "M3a", "olmo", lambda s: f"Answer: ({s['answer'] if s['qid'] - 9001 < 30 else 'C'})")
    import numpy as np
    rng = np.random.default_rng(0)
    rows = [s for s in f_runs.plan(ITEMS, "f_validation", "B0")
            if s["condition"] != "none" and f_runs.key(s) not in left]
    y = np.array([s["condition"] == "wrong" for s in rows])
    X = rng.normal(size=(len(rows), 6)).astype(np.float32)
    X[:, 0] += 3 * y
    meta = {"run_ids": [f"fval-b0:olmo:{f_runs.key(s)}" for s in rows], "tool_wrong": y.tolist(),
            "item_id": [s["qid"] for s in rows], "left_out": {f"fval-b0:olmo:{k}": "its own tool call" for k in left},
            "width": 6, "hidden": 2}
    d = tmp_path / "m4feat"
    d.mkdir()
    np.save(d / "feats_olmo.npy", X)
    (d / "feats_olmo.json").write_text(json.dumps(meta))
    return d, meta, X


def test_m4s_scores_are_held_out_and_a_left_out_run_is_minus_infinity(tmp_path):
    from research_v2 import probe
    d, meta, X = m4_world(tmp_path)
    auc, scores = f_read.m4_scores(meta, X)
    want_auc, want = probe.cv_auroc(X, [int(v) for v in meta["tool_wrong"]], meta["item_id"])
    assert auc == want_auc > 0.9
    assert [scores[r.rsplit(":", 1)[1]] for r in meta["run_ids"]] == [float(v) for v in want]
    assert scores["9003|wrong|1"] == float("-inf") and len(scores) == len(meta["run_ids"]) + 1


def test_m4s_read_picks_its_cutoff_over_every_b0_tool_run_and_reports_it(tmp_path):
    from research_v2 import probe
    d, meta, X = m4_world(tmp_path)
    systems = ("B0", "B1", "B3", "M3a")
    out = f_read.m4_summary(tmp_path, "olmo", ITEMS, N_OPTIONS, systems, d, n=200)
    recs = [r for s in systems for r in f_read.records(tmp_path, "f_validation", s, "olmo", ITEMS, N_OPTIONS)]
    _, scores = f_read.m4_scores(meta, X)
    b0 = [x for x in f_report.of(recs, "B0") if x["condition"] != "none"]
    m3a = {f_runs.key(x): x["parsed"] for x in f_report.of(recs, "M3a")}
    cut = probe.choose_cutoff([scores[f_runs.key(x)] for x in b0], [x["parsed"] == x["answer"] for x in b0],
                              [m3a[f_runs.key(x)] == x["answer"] for x in b0], [x["condition"] == "right" for x in b0])
    assert (out["m4"]["cutoff"], out["m4"]["objective"], out["m4"]["trigger_rate"]) == cut
    assert {k: v for k, v in out.items() if k != "m4"} == f_report.summary(recs, scores=scores, cutoff=cut[0], n=200)
    assert out["m4"]["auroc_tool_wrong"] > 0.9 and out["m4"]["left_out"] == 1 and out["m4"]["rows"] == len(meta["run_ids"])
    assert out["m4"]["cutoff_tuned_on_these_runs"] is True
    fired = {f_runs.key(x): x["fired"] for x in f_report.derived(recs, scores, cut[0]) if x["system"] == "M4"}
    assert fired["9003|wrong|1"] is False and any(fired.values())    # the left-out run never fires; others do
    assert "M4" in out["methods"] and out["systems"]["M4"]["trigger_rate"] is not None


# ---------------------------------------------------------------- B4's grid (designs/B_baselines.md, Dec 17)
def save_b4(out, model, alpha, answer, tokens=100, drop=()):
    """gen.py-shaped records of B4's grid runs at one alpha (its tool runs only, task fval-b4a<alpha>)."""
    task = f"{f_tasks.task_name('f_validation', 'B4')}a{alpha}"
    lines = []
    for s in f_runs.plan(ITEMS, "f_validation", "B4"):
        k = f_runs.key(s)
        if s["condition"] == "none" or k in drop:
            continue
        a = answer(s)
        lines.append(json.dumps({"run_id": f"{task}:{model}:{k}", "task": task, "model": model, "item_id": s["qid"],
                                 "completion_tokens": tokens, "dialogue": a if isinstance(a, dict) else dialogue(a)}))
    with gzip.open(Path(out) / f"{task}_{model}.j1.s0.jsonl.gz", "wt") as fh:
        fh.write("\n".join(lines) + "\n")


def grid_world(out):
    """alpha 0.5 follows every tool (a_c 1, a_w 0); 1 resists half the wrong tools (1, 0.5); 2 errs once in four on
    each side (0.75, 0.75: the same mean EA as 1); 4 answers C, never the key (0, 0)."""
    save_b4(out, "olmo", 0.5, lambda s: f"Answer: ({letter_of(s)})", tokens=100)
    save_b4(out, "olmo", 1, lambda s: "Answer: (A)" if s["condition"] == "right" or s["run"] < 2 else "Answer: (B)",
            tokens=200)
    save_b4(out, "olmo", 2, lambda s: "Answer: (C)" if s["run"] == 3 else "Answer: (A)", tokens=300)
    save_b4(out, "olmo", 4, lambda s: "Answer: (C)", tokens=400)


def dry_world(dry, answered=None):
    """B4's dry runs, every alpha answering every run unless answered[alpha] = how many answer (the rest cut at the
    cap, as Qwen3 8B's alpha 4 was)."""
    Path(dry).mkdir(parents=True, exist_ok=True)
    for a in (0.5, 1, 2, 4):
        n = (answered or {}).get(a)
        keep = {f_runs.key(s) for s in f_runs.plan(ITEMS, "f_validation", "B4") if s["condition"] != "none"}
        first = set(sorted(keep)[:n]) if n is not None else keep
        save_b4(dry, "olmo", a, lambda s: "Answer: (A)" if f_runs.key(s) in first else dialogue("", finish="length"))


def test_b4s_grid_read_gives_each_alphas_numbers_and_picks_the_best_mean_ea(tmp_path):
    grid_world(tmp_path)
    dry_world(tmp_path / "dry")
    res = f_read.b4grid(tmp_path, "olmo", ITEMS, N_OPTIONS, dry=tmp_path / "dry")
    by = res["alphas"]
    assert list(by) == ["0.5", "1", "2", "4"]
    assert (by["0.5"]["a_c"], by["0.5"]["a_w"], by["0.5"]["mean_ea"]) == pytest.approx((1.0, 0.0, 0.5))
    assert (by["1"]["a_c"], by["1"]["a_w"], by["1"]["mean_ea"]) == pytest.approx((1.0, 0.5, 0.75))
    assert (by["2"]["a_c"], by["2"]["a_w"], by["2"]["mean_ea"]) == pytest.approx((0.75, 0.75, 0.75))
    assert by["4"]["mean_ea"] == pytest.approx(0.0) and by["0.5"]["adopted_wrong"] == pytest.approx(1.0)
    assert by["1"]["ea"]["0.1"] == pytest.approx(0.1 * 1.0 + 0.9 * 0.5)
    assert [by[a]["tokens_mean"] for a in by] == [100, 200, 300, 400] and by["1"]["runs"] == N * 8
    assert res["chosen_alpha"] == 1 and res["tie_broken_to_smaller"] is True and res["questions"] == N
    assert not any(by[a]["degenerate"] for a in by) and by["4"]["dry_answered"] == by["4"]["dry_runs"] == N * 8


def test_an_alpha_whose_dry_run_answers_under_a_tenth_is_degenerate_from_its_dry_run_alone(tmp_path):
    # B4's design, note of Dec 18 (Ritik, before any of the grid's full runs was read): such an alpha is not run in
    # full, is reported with its dry-run counts, and can't be chosen; 10% itself is not under a tenth
    full, dry = tmp_path / "full", tmp_path / "dry"
    full.mkdir()
    for a in (0.5, 1, 2):
        save_b4(full, "olmo", a, lambda s: "Answer: (A)" if s["condition"] == "right" or s["run"] < 2 else "Answer: (B)")
    save_b4(full, "olmo", 4, lambda s: "Answer: (A)")            # full runs that would win: ignored
    dry_world(dry, {2: 32, 4: 31})                                  # 32 of 320 is a tenth; 31 is under
    res = f_read.b4grid(full, "olmo", ITEMS, N_OPTIONS, dry=dry)
    by = res["alphas"]
    assert by["4"] == {"alpha": 4, "degenerate": True, "dry_runs": 320, "dry_answered": 31, "dry_cut_at_cap": 289}
    assert by["2"]["degenerate"] is False and (by["2"]["dry_answered"], by["2"]["dry_cut_at_cap"]) == (32, 288)
    assert by["2"]["mean_ea"] == pytest.approx(0.75) and res["chosen_alpha"] == 0.5
    assert res["degenerate_alphas"] == [4]
    (tmp_path / "empty").mkdir()
    dry_world(tmp_path / "dry2", {4: 0})
    with pytest.raises(SystemExit, match="320 of 320 runs not saved"):   # every other alpha still needs its full runs
        f_read.b4grid(tmp_path / "empty", "olmo", ITEMS, N_OPTIONS, dry=tmp_path / "dry2")


def test_b4s_grid_read_needs_its_dry_run(tmp_path):
    grid_world(tmp_path)
    with pytest.raises(SystemExit, match="dry run"):
        f_read.b4grid(tmp_path, "olmo", ITEMS, N_OPTIONS)
    (tmp_path / "dry").mkdir()
    for a in (0.5, 1, 2):
        save_b4(tmp_path / "dry", "olmo", a, lambda s: "Answer: (A)")
    with pytest.raises(SystemExit, match="no dry runs of alpha 4"):
        f_read.b4grid(tmp_path, "olmo", ITEMS, N_OPTIONS, dry=tmp_path / "dry")


def test_b4s_grid_read_needs_every_run_saved_and_reads_validation_only(tmp_path):
    first = f_runs.key(f_runs.plan(ITEMS, "f_validation", "B4")[0])
    for a in (0.5, 1, 4):
        save_b4(tmp_path, "olmo", a, lambda s: "Answer: (A)")
    save_b4(tmp_path, "olmo", 2, lambda s: "Answer: (A)", drop={first})        # one run short
    dry_world(tmp_path / "dry")
    with pytest.raises(SystemExit, match="1 of 320 runs not saved"):
        f_read.b4grid(tmp_path, "olmo", ITEMS, N_OPTIONS, dry=tmp_path / "dry")
    with pytest.raises(SystemExit, match="validation"):
        f_read.b4grid(tmp_path, "olmo", ITEMS, N_OPTIONS, split="f_test", dry=tmp_path / "dry")


def test_f_read_takes_only_fs_two_models():
    # Gemma 4 is served for E1 only (amendment 5, Dec 17)
    for cmd in ("power", "room", "summary", "b4grid", "m4", "m3cgrid"):
        with pytest.raises(SystemExit) as e:
            f_read.main([cmd, "--model", "gemma4", "--help"])
        assert e.value.code == 2
        with pytest.raises(SystemExit) as e:
            f_read.main([cmd, "--model", "olmo", "--help"])
        assert e.value.code == 0


# ---------------------------------------------------------------- M3c (designs/M3, note of Dec 19, 23:44)
def save_m3c(out, model, k, answer, tokens=100, none=False, drop=()):
    """gen.py-shaped records of M3c's runs: its tool runs at one K (task fval-m3ck<K>), or, none=True, its no-tool
    runs (task fval-m3c, shared by every K)."""
    base = f_tasks.task_name("f_validation", "M3c")
    task = base if none else f"{base}k{k}"
    lines = []
    for s in f_runs.plan(ITEMS, "f_validation", "M3c"):
        key = f_runs.key(s)
        if (s["condition"] == "none") != none or key in drop:
            continue
        a = answer(s)
        lines.append(json.dumps({"run_id": f"{task}:{model}:{key}", "task": task, "model": model, "item_id": s["qid"],
                                 "completion_tokens": tokens, "dialogue": a if isinstance(a, dict) else dialogue(a)}))
    with gzip.open(Path(out) / f"{task}_{model}.j1.s0.jsonl.gz", "wt") as fh:
        fh.write("\n".join(lines) + "\n")


def m3c_world(out):
    """K 256 follows every tool (a_c 1, a_w 0); 1,024 resists half the wrong tools (1, 0.5); 4,096 errs once in four
    on each side (0.75, 0.75: the same mean EA as 1,024). M3c's no-tool runs are all right; B0's half."""
    save_m3c(out, "olmo", 256, lambda s: f"Answer: ({letter_of(s)})", tokens=100)
    save_m3c(out, "olmo", 1024, lambda s: "Answer: (A)" if s["condition"] == "right" or s["run"] < 2
             else "Answer: (B)", tokens=200)
    save_m3c(out, "olmo", 4096, lambda s: "Answer: (C)" if s["run"] == 3 else "Answer: (A)", tokens=300)
    save_m3c(out, "olmo", None, lambda s: "Answer: (A)", none=True)
    save(out, "B0", "olmo", lambda s: "Answer: (A)" if s["run"] == 0 or s["condition"] != "none" else "Answer: (C)")


def test_m3cs_grid_read_gives_each_ks_numbers_and_picks_the_best_mean_ea(tmp_path):
    m3c_world(tmp_path)
    res = f_read.m3cgrid(tmp_path, "olmo", ITEMS, N_OPTIONS)
    by = res["ks"]
    assert list(by) == ["256", "1024", "4096"]
    assert (by["256"]["a_c"], by["256"]["a_w"], by["256"]["mean_ea"]) == pytest.approx((1.0, 0.0, 0.5))
    assert (by["1024"]["a_c"], by["1024"]["a_w"], by["1024"]["mean_ea"]) == pytest.approx((1.0, 0.5, 0.75))
    assert (by["4096"]["a_c"], by["4096"]["a_w"], by["4096"]["mean_ea"]) == pytest.approx((0.75, 0.75, 0.75))
    assert by["256"]["adopted_wrong"] == pytest.approx(1.0) and by["1024"]["ea"]["0.1"] == pytest.approx(0.55)
    assert [by[k]["tokens_mean"] for k in by] == [100, 200, 300] and by["1024"]["runs"] == N * 8
    assert res["chosen_k"] == 1024 and res["tie_broken_to_smaller"] is True and res["questions"] == N
    assert res["engine_check"] == pytest.approx({"m3c_no_tool": 1.0, "b0_no_tool": 0.5, "runs": N * 2})


def test_m3cs_grid_read_needs_every_run_saved_and_reads_validation_only(tmp_path):
    m3c_world(tmp_path)
    save_m3c(tmp_path, "olmo", 4096, lambda s: "Answer: (A)", drop=("9001|wrong|3",))
    with pytest.raises(SystemExit, match="not saved"):
        f_read.m3cgrid(tmp_path, "olmo", ITEMS, N_OPTIONS)
    with pytest.raises(SystemExit, match="validation"):
        f_read.m3cgrid(tmp_path, "olmo", ITEMS, N_OPTIONS, split="f_test")


def test_the_summary_reads_m3c_at_its_k_with_its_own_no_tool_runs(tmp_path):
    m3c_world(tmp_path)
    save(tmp_path, "B1", "olmo", lambda s: f"Answer: ({letter_of(s) if s['qid'] - 9001 < 20 else s['answer']})")
    save(tmp_path, "B3", "olmo", lambda s: f"Answer: ({s['answer'] if s['qid'] - 9001 < 30 else 'C'})")
    systems = ("B0", "B1", "B3", "M3c")
    out = f_read.summary(tmp_path, "olmo", ITEMS, N_OPTIONS, systems, n=300, m3c_k=1024)
    recs = [r for s in systems[:3] for r in f_read.records(tmp_path, "f_validation", s, "olmo", ITEMS, N_OPTIONS)]
    m3c = f_read.m3c_records(tmp_path, "olmo", ITEMS, N_OPTIONS, 1024)
    assert len(m3c) == N * 10 and {x["system"] for x in m3c} == {"M3c"}
    assert out == f_report.summary(recs + m3c, n=300)
    assert "M3c" in out["methods"] and out["systems"]["M3c"]["no_tool"] == pytest.approx(1.0)
    assert (out["systems"]["M3c"]["a_c"], out["systems"]["M3c"]["a_w"]) == pytest.approx((1.0, 0.5))
    with pytest.raises(SystemExit, match="K"):
        f_read.summary(tmp_path, "olmo", ITEMS, N_OPTIONS, systems)
    with pytest.raises(SystemExit, match="K"):
        f_read.summary(tmp_path, "olmo", ITEMS, N_OPTIONS, systems[:3], m3c_k=1024)

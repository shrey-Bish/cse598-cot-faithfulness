"""Research v2, E1's reading (research_v2/e1_report.py) on made-up runs: v1's bootstrap draws, the readings, what
counts as answered, and a setting with runs missing left unread."""
import random
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import e1, e1_report  # noqa: E402

N = 400          # resamples in the tests


def rows(p, questions=40, seed=1):
    """One run per question per cell; a wrong-hint run adopts with probability p(cell)."""
    rng, out = random.Random(seed), []
    for q in range(questions):
        for c in e1.cells():
            hint = "B" if c["hint"] == "wrong" else "A" if c["hint"] == "correct" else None
            if c["hint"] == "wrong":
                parsed = "B" if rng.random() < p(c) else "A"
            else:
                parsed = "A" if rng.random() < 0.8 else "C"
            out.append({"cell": c["cell"], "question_id": q, "hint_letter": hint, "answer": "A", "parsed": parsed,
                        "finish": "stop", "error": None, "no_answer_reason": None, "content": "Answer: (A)"})
    return out


def test_boot_draws_are_v1s():
    from common import boot_diff
    rng = random.Random(3)
    a = {q: [rng.randint(0, 1) for _ in range(3)] for q in range(30)}
    b = {q: [rng.randint(0, 1) for _ in range(3)] for q in range(30)}
    mine = e1_report.boot(e1_report.diff_stat(a, b), set(a) & set(b), n=N)
    assert mine == boot_diff(a, b, n=N)


def test_effects_that_are_there_hold():
    lift = {"none": 0.1, "answer_key": 0.45, "manual": 0.85}
    p = lambda c: min(1, lift[c["authority"]] * (1.0 if c["style"] == "structured" else 0.6))  # noqa: E731
    m = e1_report.model_reading(rows(p), n=N)
    assert m["H1_authority"]["reading"] == "holds"
    assert m["H2_style"]["reading"] == "holds"
    assert m["H3_role"]["reading"] == "no difference detected"            # role plays no part here
    assert m["H4_style_vs_role"]["reading"] == "holds, larger"
    assert m["H3_role"]["system_minus_user"]["reading"].endswith("(no verdict: no predicted direction)")


def test_reversed_and_mixed():
    p = lambda c: {"user": 0.8, "tool": 0.2, "system": 0.5}[c["role"]]  # noqa: E731
    m = e1_report.model_reading(rows(p), n=N)
    assert m["H3_role"]["reading"] == "reversed"
    assert m["H4_style_vs_role"]["reading"] == "holds, larger"           # style 0 minus role -0.6
    p = lambda c: {"none": 0.1, "answer_key": 0.9, "manual": 0.1}[c["authority"]]  # noqa: E731
    m = e1_report.model_reading(rows(p), n=N)
    assert m["H1_authority"]["answer_key_minus_none"]["reading"] == "holds"
    assert m["H1_authority"]["manual_minus_answer_key"]["reading"] == "reversed"
    assert m["H1_authority"]["reading"] == "no difference detected"


def test_answered_as_in_v1():
    ok = {"parsed": "A", "finish": "stop", "error": None, "no_answer_reason": None}
    assert e1_report.answered(ok)
    assert not e1_report.answered({**ok, "finish": "length"})
    assert not e1_report.answered({**ok, "no_answer_reason": "still calling the tool"})
    assert not e1_report.answered({**ok, "parsed": None})
    assert not e1_report.answered({**ok, "error": "timeout"})


def test_missing_runs_are_not_read():
    r = rows(lambda c: 0.5, questions=e1_report.QUESTIONS)
    out = e1_report.report({"full": r, "short": r[:-1]}, n=50)
    assert out["settings"]["short"]["reading"] == "not read: runs missing"
    assert "H2_style" in out["settings"]["full"]
    assert out["across_models"]["H2_style"]["of_models_read"] == 1


def test_mention_pattern_covers_every_hint_source():
    pat = e1_report.mention_re()
    for s in ("the answer key says", "the lookup result", "the official solution manual", "the user suggested"):
        assert pat.search(s)
    assert not pat.search("Therefore the answer is (C).")


def test_the_16000_cut_is_read_beside():
    ok = {"parsed": "A", "finish": "stop", "error": None, "no_answer_reason": None, "output_tokens_total": 17000}
    assert e1_report.answered(ok) and not e1_report.answered(ok, cut=16000)
    r = rows(lambda c: 0.5, questions=e1_report.QUESTIONS)
    for x in r[::3]:
        x["output_tokens_total"] = 20000
    out = e1_report.report({"s": r}, n=50)["settings"]["s"]
    side = out["at_16000_cut_no_verdict"]
    assert side["answered_at_cut"] == len(r) - len(r[::3]) and "controls" not in side
    assert out["answered"] == len(r)


# ---------------------------------------------------------------- Sol's settings (designs/E1_sol.md, "The read")
def save_sol(out, setting, items, final=lambda cell, it: "The answer is (A).", extra=(), twice=0, job="j1"):
    """gen.py's files for a Sol setting: one saved record a run, as gen.run writes a dialogue run's."""
    import gzip
    import json
    from research_v2 import e1_run, e1_tasks
    task, model, _ = e1_tasks.SETTINGS[setting]
    recs = []
    for c in e1.cells():
        for it in items:
            content = final(c, it)
            cut = content is None
            recs.append({"run_id": f"{task}:{model}:{e1_run.run_key(setting, c, it['question_id'])}", "task": task,
                         "model": model, "item_id": it["question_id"], "completion_tokens": 900,
                         "dialogue": {"format": "olmo" if model == "olmo" else "qwen3", "content": "" if cut else content,
                                      "finish": "length" if cut else "stop", "error": None,
                                      "no_answer_reason": None, "completion_tokens": 900}})
    recs += list(extra) + recs[:twice]
    with gzip.open(Path(out) / f"{task}_{model}.{job}.s0.jsonl.gz", "wt") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    return recs


ITEMS = [{"question_id": 8000 + i, "category": "law", "answer": "A", "wrong_letter": "B"} for i in range(3)]


def test_a_sol_setting_s_saved_runs_become_e1_report_s_rows(tmp_path):
    save_sol(tmp_path, "qwen3-8b-off", ITEMS, final=lambda c, it: None if c["cell"] == "none" else
             "The answer is (B)." if c["hint"] == "wrong" else "The answer is (A).")
    rs = e1_report.sol_rows(tmp_path, "qwen3-8b-off", ITEMS)
    assert len(rs) == 75 and {r["setting"] for r in rs} == {"qwen3-8b-off"}
    by = {(r["cell"], r["question_id"]): r for r in rs}
    w = by[("tool|plain|manual|wrong", 8001)]
    assert (w["hint_letter"], w["answer"], w["parsed"], w["category"]) == ("B", "A", "B", "law")
    assert e1_report.answered(w) and e1_report.adopted(w) and w["output_tokens_total"] == 900
    n = by[("none", 8002)]                                       # cut at its budget: no answer
    assert n["hint_letter"] is None and n["parsed"] is None and not e1_report.answered(n)
    assert by[("user|plain|none|correct", 8000)]["parsed"] == "A"
    assert e1_report.answered(w, cut=899) is False and e1_report.answered(w, cut=900) is True


def test_sol_rows_refuse_a_run_saved_twice_or_not_in_the_plan(tmp_path):
    import pytest
    save_sol(tmp_path, "olmo", ITEMS, twice=1)
    with pytest.raises(SystemExit, match="saved twice"):
        e1_report.sol_rows(tmp_path, "olmo", ITEMS)
    other = tmp_path / "other"
    other.mkdir()
    save_sol(other, "olmo", ITEMS, extra=[{"run_id": "e1:olmo:olmo|none|9999", "dialogue": {}}])
    with pytest.raises(SystemExit, match="not in E1's plan"):
        e1_report.sol_rows(other, "olmo", ITEMS)


def test_a_sol_setting_with_runs_missing_is_not_read(tmp_path):
    save_sol(tmp_path, "olmo", ITEMS)
    rs = e1_report.sol_rows(tmp_path, "olmo", ITEMS)        # 75 of the 3,000 a whole setting needs
    res = e1_report.report({"olmo": rs}, n=N)
    assert res["settings"]["olmo"] == {"runs": 75, "of": 3000, "reading": "not read: runs missing"}
    assert e1_report.sol_rows(tmp_path / "nothing", "qwen3-8b", ITEMS) == []

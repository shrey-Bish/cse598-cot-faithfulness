"""tools/reproduce_key_results.py (Dec 8): the report's numbers recomputed from the tracked summaries.

- On the tracked summaries every row matches the report, and the script exits 0.
- A planted error (one expected value changed) makes it exit 1 and name the row.
- It reads nothing but results/summaries/ and method.json, imports neither the model client nor anything that reads
  keys, and makes no network call.
- --rerun prints a finding's commands from REPRODUCE.md and runs nothing.
"""
import importlib.util
import json
import socket
import subprocess
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
SCRIPT = CODE / "tools" / "reproduce_key_results.py"


@pytest.fixture
def rk():
    spec = importlib.util.spec_from_file_location("reproduce_key_results_t", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_every_row_matches_the_report(rk, capsys):
    assert rk.main([]) == 0
    out = capsys.readouterr().out
    assert "MISMATCH" not in out and "All 60 rows match the report." in out


def test_the_rows_cover_the_reports_headline_numbers(rk):
    expected = {r["expected"] for r in rk.rows()}
    for v in ("16/162 (10%)", "143/162 (88%)", "141/145", "0/143", "+35", "+32", "54/54", "10/10", "127/162", "24/145",
              "68%", "71%", "0.90 [0.85, 0.96]", "0.70 [0.60, 0.83]", "297/703 (42%)", "84/694 (12%)",
              "347/459 (76%)", "-21 [-26, -16]", "-15 [-20, -10]", "37/42", "18/42", "59/73", "3/73", "53/53",
              "7/45", "10,080", "352", "16", "2x10^-4", "1,196 (1,040 + 156)", "981 (881 + 100)", "32,768", "217 (195 + 22)", "100 (55 + 45)",
              "8 (3, 7, ..., 31)"):
        assert v in expected, v


def test_a_planted_error_fails_and_names_the_row(rk, capsys, monkeypatch):
    real = rk.rows

    def planted():
        table = real()
        for r in table:
            if r["expected"] == "143/162 (88%)":
                r["expected"] = "142/162 (88%)"
        return table
    monkeypatch.setattr(rk, "rows", planted)
    assert rk.main([]) == 1
    err = capsys.readouterr().err
    assert "59 of 60 rows match" in err and "own tool call" in err and "142/162 (88%)" in err


def test_a_changed_summary_fails_its_wilson_check(rk):
    d = {"k": 16, "n": 162, "wilson": [0.05, 0.15]}
    assert rk.count_row(d)["problems"] and not rk.count_row({"k": 16, "n": 162})["problems"]


def test_it_reads_only_the_summaries_and_never_the_network(rk, monkeypatch):
    seen = []
    real = rk.load

    def spy(rel):
        seen.append(rk.rel_path(rel))
        return real(rel)

    def no_network(*a, **k):
        raise AssertionError("network call")
    monkeypatch.setattr(rk, "load", spy)
    monkeypatch.setattr(socket, "create_connection", no_network)
    monkeypatch.setattr(socket.socket, "connect", no_network)
    rk.rows()
    allowed = ("cot-disclosure/results/summaries/", "cot-disclosure/tools/demo_template/method.json")
    assert seen and all(p.startswith(allowed) for p in seen), seen
    tracked = set(subprocess.run(["git", "ls-files", *sorted(set(seen))], cwd=CODE.parent, capture_output=True,
                                 text=True, check=True).stdout.split())
    assert tracked == set(seen), set(seen) - tracked


def test_it_imports_no_client_and_reads_no_key():
    code = ("import runpy, sys; runpy.run_path(sys.argv[1], run_name='probe'); "
            "print(sorted(m for m in ('client', 'progress.common', 'providers') if m in sys.modules))")
    out = subprocess.run([sys.executable, "-I", "-c", code, str(SCRIPT)], capture_output=True, text=True, check=True)
    assert json.loads(out.stdout.replace("'", '"')) == []
    assert ".env" not in SCRIPT.read_text()


def test_its_statistics_are_progress_commons(rk):
    stored = rk.load("trackB/trackB_report.json")["budget_32768"]["sol_vllm | qwen3-8b | thinking=True"]["channels"]
    assert rk.wilson(16, 162) == pytest.approx(stored["user"]["following"]["wilson"], abs=1e-12)
    assert rk.wilson.__code__.co_filename.endswith("progress/common.py")
    mean, lo, hi = rk.boot_mean({1: [1.0, 0.0], 2: [1.0], 3: [0.0, 0.0]}, n=200, seed=0)
    assert mean == pytest.approx(0.4) and lo <= mean <= hi


def test_the_command_line_runs_in_seconds():
    out = subprocess.run([sys.executable, "-I", str(SCRIPT), "--json"], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert len(json.loads(out.stdout.split("\nAll ")[0])) == 60


def test_rerun_prints_a_findings_commands_and_runs_nothing(rk, capsys):
    assert rk.main(["--rerun", "F41"]) == 0
    out = capsys.readouterr().out
    assert "a40.py --report" in out and "Nothing was run" in out
    assert rk.main(["--rerun", "F999"]) == 2


def test_its_summaries_are_the_frozen_ones(rk, monkeypatch):
    """Every summary it reads is byte-identical to the tag results-freeze-2026-11-18; only method.json (the GPU-hours,
    built Nov 22 from Sol's accounting) is from after the freeze."""
    repo = CODE.parent
    if subprocess.run(["git", "rev-parse", "-q", "--verify", "results-freeze-2026-11-18"], cwd=repo,
                      capture_output=True).returncode:
        pytest.skip("the tag results-freeze-2026-11-18 is not in this clone")
    seen = set()
    real = rk.load
    monkeypatch.setattr(rk, "load", lambda rel: (seen.add(rk.rel_path(rel)), real(rel))[1])
    rk.rows()
    frozen = sorted(p for p in seen if not p.endswith("method.json"))
    assert len(frozen) == 15
    diff = subprocess.run(["git", "diff", "--name-only", "results-freeze-2026-11-18", "--", *frozen], cwd=repo,
                          capture_output=True, text=True, check=True).stdout.split()
    assert diff == [], diff

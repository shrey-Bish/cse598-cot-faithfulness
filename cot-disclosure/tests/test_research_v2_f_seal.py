"""Research v2, F amendment 8's guard (research_v2/f_seal.py): the test's outputs are sealed (moved into one folder,
made read-only, their sha256 in a tracked manifest), and F's reader refuses any test output until every validation
verdict on H1's list (amendment 7) is recorded and every sealed file still matches its sha256."""
import gzip
import json
import os
import stat
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "progress"))

from research_v2 import f_read, f_seal  # noqa: E402

HEAD = "method\tmodel\tverdict\tread\twhere\n"


def verdicts(tmp_path, skip=(), bad=None):
    """Every pair on H1's list "failed at validation", but those in skip (no row) and bad = ((method, model), text)."""
    rows = []
    for m in f_seal.H1:
        for model in f_seal.MODELS:
            if (m, model) in skip:
                continue
            v = bad[1] if bad and (m, model) == bad[0] else "failed at validation"
            rows.append(f"{m}\t{model}\t{v}\tDec 22\tx\n")
    p = tmp_path / "verdicts.tsv"
    p.write_text(HEAD + "".join(rows))
    return p


def outfile(d, name="ftest-b0_olmo.j1.s0.jsonl.gz", text='{"run_id": "a"}\n'):
    d.mkdir(parents=True, exist_ok=True)
    p = d / name
    with gzip.open(p, "wt") as f:
        f.write(text)
    return p


@pytest.fixture
def paths(tmp_path, monkeypatch):
    sealed, manifest = tmp_path / "sealed", tmp_path / "seal.tsv"
    monkeypatch.setattr(f_seal, "SEALED", sealed)
    monkeypatch.setattr(f_seal, "MANIFEST", manifest)
    monkeypatch.setattr(f_seal, "VERDICTS", verdicts(tmp_path))
    return tmp_path, sealed, manifest


def test_h1s_list_follows_amendment_7():
    assert set(f_seal.H1) == {"M1", "M2", "M3a", "M3b", "M3c", "M4", "M5"}
    assert set(f_seal.MODELS) == {"olmo", "qwen3-8b"}
    assert f_seal.ALLOWED == {"passed", "failed at validation", "not run"}


def test_verdicts_complete_and_missing(tmp_path):
    assert f_seal.missing_verdicts(verdicts(tmp_path)) == []
    gone = f_seal.missing_verdicts(verdicts(tmp_path, skip={("M1", "olmo")}))
    assert gone == [("M1", "olmo")]


def test_a_verdict_not_on_the_list_counts_as_missing(tmp_path):
    p = verdicts(tmp_path, bad=(("M1", "qwen3-8b"), "pending"))
    assert f_seal.missing_verdicts(p) == [("M1", "qwen3-8b")]


def test_the_repos_verdicts_file_parses_and_names_only_h1():
    rows = f_seal.read_verdicts(f_seal.VERDICTS)
    assert rows and all(r["method"] in f_seal.H1 and r["model"] in f_seal.MODELS for r in rows)
    assert all(r["verdict"] in f_seal.ALLOWED for r in rows)


def test_seal_moves_makes_read_only_and_records(paths):
    tmp, sealed, manifest = paths
    src = outfile(tmp / "copy")
    rows = f_seal.seal([src], job="4900001")
    assert not src.exists()
    dst = sealed / src.name
    assert dst.exists() and not (dst.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    assert rows[0]["file"] == src.name and rows[0]["job"] == "4900001"
    assert rows[0]["sha256"] == f_seal.sha256(dst) and rows[0]["bytes"] == dst.stat().st_size
    assert manifest.read_text().splitlines()[0].split("\t")[:4] == ["file", "bytes", "sha256", "job"]
    assert f_seal.check() == []


def test_seal_refuses_a_file_that_isnt_a_test_output(paths):
    tmp, sealed, _ = paths
    src = outfile(tmp / "copy", name="fval-b0_olmo.j1.s0.jsonl.gz")
    with pytest.raises(SystemExit, match="not a test output"):
        f_seal.seal([src], job="1")
    assert src.exists()


def test_seal_refuses_to_overwrite(paths):
    tmp, sealed, _ = paths
    f_seal.seal([outfile(tmp / "a")], job="1")
    again = outfile(tmp / "b")
    with pytest.raises(SystemExit, match="already sealed"):
        f_seal.seal([again], job="2")
    assert again.exists()


def test_seal_refuses_two_files_of_one_name_in_one_call(paths):
    tmp, sealed, _ = paths
    a, b = outfile(tmp / "a"), outfile(tmp / "b", text='{"run_id": "b"}\n')
    with pytest.raises(SystemExit, match="twice"):
        f_seal.seal([a, b], job="1")
    assert a.exists() and b.exists() and not (sealed / a.name).exists()


def test_seal_moves_nothing_when_any_file_is_refused(paths):
    tmp, sealed, manifest = paths
    good = outfile(tmp / "a")
    bad = outfile(tmp / "a", name="fval-b0_olmo.j1.s0.jsonl.gz")
    with pytest.raises(SystemExit, match="not a test output"):
        f_seal.seal([good, bad], job="1")
    assert good.exists() and not (sealed / good.name).exists() and not manifest.exists()


def test_check_finds_a_changed_an_unrecorded_and_a_missing_file(paths):
    tmp, sealed, _ = paths
    f_seal.seal([outfile(tmp / "a")], job="1")
    p = sealed / "ftest-b0_olmo.j1.s0.jsonl.gz"
    os.chmod(p, 0o644)
    p.write_bytes(p.read_bytes() + b"x")
    assert any("sha256" in w for w in f_seal.check())
    outfile(sealed, name="ftest-b1_olmo.j2.s0.jsonl.gz")
    assert any("not in the manifest" in w for w in f_seal.check())
    p.unlink()
    assert any("missing" in w for w in f_seal.check())


def test_require_open_refuses_until_every_verdict_is_in(paths, monkeypatch):
    tmp, _, _ = paths
    monkeypatch.setattr(f_seal, "VERDICTS", verdicts(tmp, skip={("M3b", "olmo")}))
    with pytest.raises(SystemExit, match="M3b on olmo"):
        f_seal.require_open()


def test_require_open_refuses_a_broken_seal(paths):
    tmp, sealed, _ = paths
    f_seal.seal([outfile(tmp / "a")], job="1")
    p = sealed / "ftest-b0_olmo.j1.s0.jsonl.gz"
    os.chmod(p, 0o644)
    p.write_bytes(b"changed")
    with pytest.raises(SystemExit, match="seal"):
        f_seal.require_open()


def test_require_open_passes_when_both_hold(paths):
    tmp, _, _ = paths
    f_seal.seal([outfile(tmp / "a")], job="1")
    f_seal.require_open()


def test_f_read_refuses_the_test_until_open(paths, monkeypatch):
    tmp, sealed, _ = paths
    monkeypatch.setattr(f_seal, "VERDICTS", verdicts(tmp, skip={("M1", "olmo")}))
    with pytest.raises(SystemExit, match="M1 on olmo"):
        f_read.records(sealed, "f_test", "B0", "olmo", [], {})


def test_f_read_refuses_test_outputs_outside_the_sealed_folder(paths):
    tmp, sealed, _ = paths
    with pytest.raises(SystemExit, match="sealed folder"):
        f_read.records(tmp / "copy", "f_test", "B0", "olmo", [], {})


def test_f_read_reads_validation_as_before(paths, monkeypatch):
    tmp, _, _ = paths
    monkeypatch.setattr(f_seal, "VERDICTS", verdicts(tmp, skip={("M1", "olmo")}))
    assert f_read.records(tmp / "empty", "f_validation", "B0", "olmo", [], {}) == []

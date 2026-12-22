"""Research v2, F amendment 8's guard (Dec 22): the baselines' test runs may be generated before every validation
verdict is in, but nothing from the test is read until Phase 5. Physical, not a promise:

  sealed     each test job's outputs (gen.py's files of an "ftest-" task), once copied to the Mac, are moved into one
             folder (results/research_v2/sealed/f_test/, gitignored), made read-only, and their bytes and sha256
             appended to a tracked manifest (research_v2/sol/f_test_seal.tsv)
  verdicts   a tracked file (research_v2/f_verdicts.tsv) records every validation verdict on H1's list (amendment 7):
             method, model, verdict ("passed", "failed at validation" or "not run"), when read and where
  the read   F's reader (f_read.records) refuses the test split unless every method on H1's list has a verdict on
             each model, every sealed file still matches the manifest, and the runs are read from the sealed folder

  python research_v2/f_seal.py seal --job 4900001 results/research_v2/staging/ftest-b0_olmo.j4900001.s0.jsonl.gz ...
  python research_v2/f_seal.py check      # the sealed folder against the manifest, and the verdicts still missing
"""
import argparse
import csv
import hashlib
import os
import stat
import sys
from datetime import datetime, timezone
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
SEALED = CODE / "results" / "research_v2" / "sealed" / "f_test"
MANIFEST = CODE / "research_v2" / "sol" / "f_test_seal.tsv"
VERDICTS = CODE / "research_v2" / "f_verdicts.tsv"

H1 = ("M1", "M2", "M3a", "M3b", "M3c", "M4", "M5")     # F §2, with M2 (amendment 2) and M3c (amendment 7) "not run"
MODELS = ("olmo", "qwen3-8b")
ALLOWED = {"passed", "failed at validation", "not run"}
PREFIX = "ftest-"
FIELDS = ["file", "bytes", "sha256", "job", "sealed_utc"]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_verdicts(path=None):
    with open(path or VERDICTS) as f:
        return list(csv.DictReader(f, delimiter="\t"))


def missing_verdicts(path=None):
    """The (method, model) pairs on H1's list with no recorded verdict (a verdict not in ALLOWED counts as none)."""
    have = {(r["method"], r["model"]) for r in read_verdicts(path) if r["verdict"] in ALLOWED}
    return [(m, model) for m in H1 for model in MODELS if (m, model) not in have]


def read_manifest():
    if not MANIFEST.exists():
        return []
    with open(MANIFEST) as f:
        return list(csv.DictReader(f, delimiter="\t"))


def seal(files, job):
    """Moves each test output into the sealed folder, read-only, and appends its row to the manifest. Refused, before
    anything moves: a file that isn't a test output, one already sealed, or two of one name in the call."""
    files = [Path(p) for p in files]
    twice = sorted({p.name for p in files if sum(q.name == p.name for q in files) > 1})
    if twice:
        raise SystemExit(f"refused: {twice[0]} named twice in one call")
    for p in files:
        if not p.name.startswith(PREFIX):
            raise SystemExit(f"refused: {p.name} is not a test output (an {PREFIX!r} task's file)")
        if (SEALED / p.name).exists():
            raise SystemExit(f"refused: {p.name} is already sealed")
    SEALED.mkdir(parents=True, exist_ok=True)
    new = not MANIFEST.exists()
    rows = []
    with open(MANIFEST, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
        if new:
            w.writeheader()
        for p in files:
            dst = SEALED / p.name
            p.replace(dst)
            os.chmod(dst, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
            row = {"file": dst.name, "bytes": dst.stat().st_size, "sha256": sha256(dst), "job": str(job),
                   "sealed_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
            w.writerow(row)
            rows.append(row)
    return rows


def check():
    """What breaks the seal: a recorded file missing or changed, or a file in the folder that isn't recorded."""
    problems = []
    rows = {r["file"]: r for r in read_manifest()}
    for name, r in rows.items():
        p = SEALED / name
        if not p.exists():
            problems.append(f"{name}: recorded but missing")
        elif sha256(p) != r["sha256"]:
            problems.append(f"{name}: its sha256 differs from the manifest's")
    if SEALED.exists():
        for p in sorted(SEALED.iterdir()):
            if p.name not in rows:
                problems.append(f"{p.name}: in the sealed folder but not in the manifest")
    return problems


def require_open():
    """Exits unless the test may be read: every verdict on H1's list recorded, and the seal unbroken."""
    gone = missing_verdicts()
    if gone:
        raise SystemExit("refused: the test is read only after every validation verdict (F amendment 8); none yet for "
                         + ", ".join(f"{m} on {model}" for m, model in gone))
    broken = check()
    if broken:
        raise SystemExit("refused: the test's seal is broken (F amendment 8): " + "; ".join(broken))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("seal", help="move a test job's copied outputs into the sealed folder and record them")
    p.add_argument("--job", required=True)
    p.add_argument("files", nargs="+", type=Path)
    sub.add_parser("check", help="the seal and the verdicts still missing")
    a = ap.parse_args(argv)
    if a.cmd == "seal":
        for r in seal(a.files, a.job):
            print(f"sealed {r['file']} ({r['bytes']} bytes, sha256 {r['sha256'][:12]}...)")
        return 0
    broken, gone = check(), missing_verdicts()
    print(f"sealed files: {len(read_manifest())}; seal problems: {len(broken)}")
    for b in broken:
        print("  " + b)
    print("verdicts still missing: " + (", ".join(f"{m} on {model}" for m, model in gone) or "none"))
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())

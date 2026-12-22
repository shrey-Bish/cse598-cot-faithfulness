"""Research v2's submission gate (docs/research_v2/COMPUTE.md), stdlib only (Python 3.6 on Sol), run before every
sbatch, on the Mac or on Sol. It reads the user's live jobs from squeue's own listing and refuses, naming every reason:
  - an account not in research_v2/sol/accounts.conf, and grp_hdavulcu always (the lab account);
  - a ninth job submitted (running or pending): Ritik, Dec 22, question 28 (4 from Dec 14, 2 from Dec 13), so short
    chunks can be chained. The QoS class runs at most 2 of a user's jobs (max_jobs) and holds the rest pending, so
    up to 6 wait in the queue and start as others end;
  - a job name that doesn't start with "v2-" (research v2 submits and cancels only its own jobs);
  - more than the account's max_submit; a time limit over its max wall time; GPUs over its max; a job whose own
    GPU-minutes are over the account's running cap (it could never start). Running and queued jobs together may pass
    that cap: the QoS keeps a job pending until it fits, which is what a queued job is for;
  - a request that would take the phase past 800 GPU-hours, or a method's line past its 150 before its validation
    verdict, counting the ledger's ended jobs, plus every live job (running or queued) at its full time limit, plus
    this one. A live job's line is its sbatch comment ("line=M1"); a live job without one counts against every line;
  - only research v2's own jobs count, for every rule above and below: named "v2-..." and under the QoS of
    accounts.conf's accounts (class). Another project's jobs are named in the output, not counted. Ritik, Dec 15:
    not those under another QoS (two on the lab account, QoS public, had held 2 of the 4 places); Dec 16: not
    those under the class QoS either (22 on class_cse598fall2026 had held every place). Slurm's own limits still
    decide what runs;
  - a job named as a live one that isn't chained after the newest live job of that name: each model's jobs on a task
    run one after another, --dependency=afterany:<newest>,singleton (Ritik, Dec 14), so the next starts as the last
    ends, between sessions too. With --ok the chain is afterok instead: the next job starts only if the last one
    exited 0 (B3's full run after its dry run's own check, Ritik, Dec 14, 14:15); a failed one leaves it pending.

  ssh <sol> 'squeue -u $USER -t R,PD -O "jobid:12 ,name:40 ,state:10 ,tres-per-job:40 ,timelimit:14 ,timeleft:14 ,qos:12 ,comment:40"' \
      | python research_v2/sol/gate.py --account A --name v2-gen-m1conf-olmo --line M1 --gpus 2 --hours 4 \
          --squeue - [--after JOBID [--ok]]
  then sbatch with the flags it prints (--comment=line=<line> and the dependency). squeue's header is required, so an
  ssh that read nothing is refused rather than read as no live jobs. Not `-o "%b"`: for a job submitted with -G it
  prints N/A (Dec 13, 21:11).
"""
import argparse
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ACCOUNTS, LEDGER = HERE / "accounts.conf", HERE / "ledger.tsv"
NEVER = {"grp_hdavulcu", "grp_davalcu"}
TOTAL_CAP, METHOD_CAP = 800.0, 150.0
MAX_SUBMITTED = 8      # Ritik, Dec 22 (question 28; 4 from Dec 14): running + pending. The QoS's max_jobs (2)
                       # keeps the rest pending.
PREFIX = "v2-"
METHOD_LINES = {"M1", "M2", "M3", "M4", "M5"}  # capped before their validation verdicts (M5: F's amendment 3)
COLUMNS = ("account", "partition", "qos", "gpu_run_min", "max_jobs", "max_submit", "max_wall_h", "max_gpus")
SQUEUE_HEADER = ("JOBID", "NAME", "STATE", "TRES_PER_JOB", "TIME_LIMIT", "TIME_LEFT", "QOS", "COMMENT")


def load_accounts(path=ACCOUNTS):
    out = {}
    for line in Path(path).read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != len(COLUMNS):
            raise ValueError(f"accounts.conf row needs {len(COLUMNS)} columns: {line!r}")
        row = dict(zip(COLUMNS, parts))
        for k in COLUMNS[3:]:
            row[k] = float(row[k])
        out[row["account"]] = row
    return out


def load_ledger(path=LEDGER):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def used(ledger, line=None):
    return sum(float(r["gpu_hours"] or 0) for r in ledger if line is None or r["line"] == line)


def hours_of(s):
    """Slurm's time: [D-]HH:MM:SS, MM:SS or MM; anything else (UNLIMITED, INVALID, NOT_SET) can't be counted."""
    days, _, rest = s.rpartition("-")
    parts = rest.split(":")
    if not all(p.isdigit() for p in parts + ([days] if days else [])) or len(parts) > 3:
        raise ValueError(f"a time squeue gave that can't be counted: {s!r}")
    if days:
        parts += ["0"] * (3 - len(parts))                  # D-HH[:MM[:SS]]
    else:
        parts = ["0"] * (3 - len(parts)) + parts if len(parts) > 1 else ["0", parts[0], "0"]
    h, m, sec = (int(p) for p in parts)
    return (int(days or 0) * 24 * 3600 + h * 3600 + m * 60 + sec) / 3600


def gpus_of(tres):
    return sum(int(n) for n in re.findall(r"gpu(?::[^:,=]+)?[:=](\d+)", tres))


def parse_squeue(text):
    """The live jobs from squeue's listing (the -O columns in the docstring, header included)."""
    rows = [ln.split() for ln in text.splitlines() if ln.strip()]
    if not rows or tuple(rows[0]) != SQUEUE_HEADER:
        raise ValueError(f"squeue's header {' '.join(SQUEUE_HEADER)!r} wasn't read: nothing is assumed about the "
                         "live jobs")
    jobs = []
    for f in rows[1:]:
        if len(f) not in (7, 8):
            raise ValueError(f"a squeue row that can't be read: {' '.join(f)!r}")
        comment = f[7] if len(f) == 8 else ""
        jobs.append({"id": int(f[0]), "name": f[1], "state": f[2], "gpus": gpus_of(f[3]), "hours": hours_of(f[4]),
                     "qos": f[6], "line": comment[5:] if comment.startswith("line=") and len(comment) > 5 else None})
    return jobs


def split_counted(jobs, accounts):
    """(research v2's own jobs: named "v2-..." and under the QoS of accounts.conf's accounts, the others): only the
    first count. Ritik, Dec 15: only the class QoS's jobs; Dec 16: only v2's own (another project's 22 jobs under
    the class QoS had filled every place)."""
    ours = {a["qos"] for a in accounts.values()}
    counted = [j for j in jobs if j["qos"] in ours and j["name"].startswith("v2-")]
    return counted, [j for j in jobs if j not in counted]


def names(jobs):
    """"molt-transplant x16, molt-probe x6, molt-data": each name once, in first-seen order, with its count."""
    seen = {}
    for j in jobs:
        seen[j["name"]] = seen.get(j["name"], 0) + 1
    return ", ".join(n if k == 1 else f"{n} x{k}" for n, k in seen.items())


def refusals(account, line, gpus, hours, live, accounts, ledger, verdict_done=False, name=None, after=None):
    why = []
    if account in NEVER:
        why.append(f"{account} is never used")
    elif account not in accounts:
        why.append(f"{account} isn't in accounts.conf (no permission noted in COMPUTE.md)")
    acc = accounts.get(account)
    if name is not None and not name.startswith(PREFIX):
        why.append(f"the job name {name!r} doesn't start with {PREFIX!r}")
    n = len(live)
    if n + 1 > MAX_SUBMITTED:
        why.append(f"a job past the {MAX_SUBMITTED} places ({n} live, running or pending)")
    if acc:
        if n + 1 > acc["max_submit"]:
            why.append(f"over {account}'s max_submit ({acc['max_submit']:g})")
        if hours > acc["max_wall_h"]:
            why.append(f"{hours:g} h is over {account}'s max wall time ({acc['max_wall_h']:g} h)")
        if gpus > acc["max_gpus"]:
            why.append(f"{gpus} GPUs is over {account}'s max ({acc['max_gpus']:g})")
        if gpus * hours * 60 > acc["gpu_run_min"]:
            why.append(f"{gpus * hours * 60:g} GPU-minutes alone is over {account}'s running cap "
                       f"({acc['gpu_run_min']:g}): it could never start")
    request = gpus * hours
    live_h = sum(j["gpus"] * j["hours"] for j in live)
    total = used(ledger) + live_h + request
    if total > TOTAL_CAP:
        why.append(f"the phase would reach {total:.1f} GPU-hours, over {TOTAL_CAP:g}")
    if line in METHOD_LINES and not verdict_done:
        mine = used(ledger, line) + sum(j["gpus"] * j["hours"] for j in live if j["line"] in (line, None)) + request
        if mine > METHOD_CAP:
            why.append(f"{line} would reach {mine:.1f} GPU-hours before its validation verdict, over {METHOD_CAP:g}")
    same = [j["id"] for j in live if name is not None and j["name"] == name]
    if same and after != max(same):
        why.append(f"{name} is live ({', '.join(map(str, sorted(same)))}): chain this one after the newest, "
                   f"--after {max(same)} and --dependency=afterany:{max(same)},singleton")
    return why


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--account", required=True)
    ap.add_argument("--name", required=True, help='the job name, "v2-..."')
    ap.add_argument("--line", required=True, help="the budget line: M1-M4, or another line's name from COMPUTE.md")
    ap.add_argument("--gpus", type=int, required=True)
    ap.add_argument("--hours", type=float, required=True, help="the job's time limit")
    ap.add_argument("--squeue", required=True, help="squeue's listing (the docstring's columns), or - for stdin")
    ap.add_argument("--after", type=int, help="the live job this one is chained after (afterany)")
    ap.add_argument("--ok", action="store_true", help="chain afterok: start only if --after's job exits 0")
    ap.add_argument("--verdict-done", action="store_true", help="the line's validation verdict is recorded")
    a = ap.parse_args(argv)
    text = sys.stdin.read() if a.squeue == "-" else Path(a.squeue).read_text()
    if a.ok and not a.after:
        print("refused: --ok chains after a job: give --after", file=sys.stderr)
        return 1
    try:
        listed = parse_squeue(text)
    except ValueError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 1
    accounts = load_accounts()
    live, other = split_counted(listed, accounts)
    why = refusals(a.account, a.line, a.gpus, a.hours, live, accounts, load_ledger(), a.verdict_done, a.name,
                   a.after)
    if why:
        print("refused: " + "; ".join(why), file=sys.stderr)
        return 1
    dep = f"{'afterok' if a.ok else 'afterany'}:{a.after},singleton" if a.after else "singleton"
    running = sum(j["state"] == "RUNNING" for j in live)
    print(f"ok: nothing submitted by this check. Live: {len(live)} ({running} running), "
          f"{sum(j['gpus'] * j['hours'] for j in live):g} GPU-hours requested. "
          + (f"not counted: {len(other)} not research v2's ({names(other)}). " if other else "")
          + f"sbatch with --comment=line={a.line} --dependency={dep}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

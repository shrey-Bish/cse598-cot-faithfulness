"""Research v2's submission gate (docs/research_v2/COMPUTE.md), stdlib only, run before every sbatch, on the Mac or
on Sol. It refuses, naming every reason:
  - an account not in research_v2/sol/accounts.conf, and grp_hdavulcu always (the lab account);
  - a third job (running or pending): Ritik's cap, Dec 13, the QoS class's 2 running jobs per user;
  - a job name that doesn't start with "v2-" (research v2 submits and cancels only its own jobs);
  - more than the account's max_jobs, or the running GPU-minutes (live jobs' GPUs x time left, plus this one's) over
    the account's cap;
  - a time limit over the account's max wall time, or GPUs over its max;
  - a request that would take the phase past 800 GPU-hours, or a method's line past its 150 before its validation
    verdict, counting the ledger's finished jobs plus every live job's requested GPU-hours plus this one's.

  python research_v2/sol/gate.py --account A --name v2-m1-sft --line M1 --gpus 1 --hours 6 --live-jobs 1 \
      --live-gpu-hours 3.5 --live-gpu-run-min 180
  (the live numbers come from `squeue -u $USER -h -t R,PD -O "tres-per-job:60 ,timelimit:20 ,timeleft:20"` over the
  shared connection; every job of the user's in the QoS counts, on any account. Not `-o "%b"`: for a job submitted
  with -G it prints N/A, so the 21:11 check on Dec 13 counted Olmo's live bench as 0 GPUs; rerun with the true
  numbers, it passed)
"""
import argparse
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ACCOUNTS, LEDGER = HERE / "accounts.conf", HERE / "ledger.tsv"
NEVER = {"grp_hdavulcu", "grp_davalcu"}
TOTAL_CAP, METHOD_CAP, MAX_LIVE_JOBS = 800.0, 150.0, 2     # 2: Ritik, Dec 13 (the QoS class's running jobs)
PREFIX = "v2-"
METHOD_LINES = {"M1", "M2", "M3", "M4"}        # capped before their validation verdicts
COLUMNS = ("account", "partition", "qos", "gpu_run_min", "max_jobs", "max_submit", "max_wall_h", "max_gpus")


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


def refusals(account, line, gpus, hours, live_jobs, live_gpu_hours, accounts, ledger, verdict_done=False,
             live_gpu_run_min=0.0, name=None):
    why = []
    if account in NEVER:
        why.append(f"{account} is never used")
    elif account not in accounts:
        why.append(f"{account} isn't in accounts.conf (no permission noted in COMPUTE.md)")
    acc = accounts.get(account)
    if name is not None and not name.startswith(PREFIX):
        why.append(f"the job name {name!r} doesn't start with {PREFIX!r}")
    if live_jobs + 1 > MAX_LIVE_JOBS:
        why.append(f"a third job ({live_jobs} live; at most {MAX_LIVE_JOBS})")
    if acc:
        if live_jobs + 1 > acc["max_jobs"]:
            why.append(f"over {account}'s max_jobs ({acc['max_jobs']:g})")
        if hours > acc["max_wall_h"]:
            why.append(f"{hours:g} h is over {account}'s max wall time ({acc['max_wall_h']:g} h)")
        if gpus > acc["max_gpus"]:
            why.append(f"{gpus} GPUs is over {account}'s max ({acc['max_gpus']:g})")
        run_min = live_gpu_run_min + gpus * hours * 60
        if run_min > acc["gpu_run_min"]:
            why.append(f"{run_min:g} running GPU-minutes is over {account}'s running cap ({acc['gpu_run_min']:g})")
    request = gpus * hours
    total = used(ledger) + live_gpu_hours + request
    if total > TOTAL_CAP:
        why.append(f"the phase would reach {total:.1f} GPU-hours, over {TOTAL_CAP:g}")
    if line in METHOD_LINES and not verdict_done:
        mine = used(ledger, line) + request
        if mine > METHOD_CAP:
            why.append(f"{line} would reach {mine:.1f} GPU-hours before its validation verdict, over {METHOD_CAP:g}")
    return why


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--account", required=True)
    ap.add_argument("--name", required=True, help='the job name, "v2-..."')
    ap.add_argument("--line", required=True, help="the budget line: M1-M4, or another line's name from COMPUTE.md")
    ap.add_argument("--gpus", type=int, required=True)
    ap.add_argument("--hours", type=float, required=True, help="the job's time limit")
    ap.add_argument("--live-jobs", type=int, required=True)
    ap.add_argument("--live-gpu-hours", type=float, required=True)
    ap.add_argument("--live-gpu-run-min", type=float, default=0.0, help="live jobs' GPUs x time left, in minutes")
    ap.add_argument("--verdict-done", action="store_true", help="the line's validation verdict is recorded")
    a = ap.parse_args(argv)
    why = refusals(a.account, a.line, a.gpus, a.hours, a.live_jobs, a.live_gpu_hours, load_accounts(), load_ledger(),
                   a.verdict_done, a.live_gpu_run_min, a.name)
    if why:
        print("refused: " + "; ".join(why), file=sys.stderr)
        return 1
    print("ok: nothing submitted by this check")
    return 0


if __name__ == "__main__":
    sys.exit(main())

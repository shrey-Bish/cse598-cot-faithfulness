# Research v2: compute

**Last updated:** 2026-12-13 02:10 MST, by Ritik.

**Used so far:** 0 of 800 GPU-hours. No job has been submitted.

## Budget

| Line | Cap (A100 GPU-hours) | Used |
|---|---|---|
| The whole phase | 800 | 0 |
| M1, before its validation verdict | 150 | 0 |
| M2, before its validation verdict | 150 | 0 |
| M3 (b, c), before its validation verdict | 150 | 0 |
| M4, before its validation verdict | 150 | 0 |

- At most 4 GPU jobs at once in total, or fewer where an account's QoS says so.
- **GPU-hours per job** come from `sacct -j <id> -X -P -o JobID,Account,ElapsedRaw,AllocTRES`: elapsed seconds × GPUs ÷
  3,600.
- **Before submitting:** a job that would push a line past its cap is not submitted. Ritik is asked instead.
- **The gate:** `cot-disclosure/research_v2/sol/gate.py` runs before every sbatch and checks:
  - the account against `research_v2/sol/accounts.conf`; `grp_hdavulcu` is refused always;
  - at most 4 live GPU jobs;
  - the account's wall time, GPU and running-minute limits;
  - the 800 and 150 caps, counting `research_v2/sol/ledger.tsv`'s finished jobs plus every live job's request.
- **The job scripts name no account.** Each checks its own account against `accounts.conf` before running.

## Accounts

**Not yet listed:** Sol was unreachable on Dec 13 at 02:04. The table fills from `sacctmgr show assoc user=$USER
format=account,partition,qos` and `sacctmgr -P show qos <qos>`.

| Account | Partition | QoS | Limits | Permission (noted by Ritik: who, when, scope, until) | May submit |
|---|---|---|---|---|---|
| `class_cse59888883fall2026` | public | class | v1's record, listed Oct 27 (`finetune/gpu/sol/accounts.conf`): 960 running GPU-minutes per user (each running job's time left × GPUs); 10 submitted; 24 h max wall; 4 GPUs a job | the CSE 598 course allocation, used by v1. Research use after the semester: **not yet noted** | not until noted |
| `grp_hdavulcu` | — | — | — | the lab account. **Never submitted to.** The brief's "grp_davalcu" is read as this one | **never** |
| other course accounts | — | — | — | **not yet noted** | not until noted |

## Jobs

One row per job, retries included (at most 2 per job).

| Date | Job id | Account | Experiment / step | GPUs | Elapsed | GPU-hours | State | Retry of |
|---|---|---|---|---|---|---|---|---|

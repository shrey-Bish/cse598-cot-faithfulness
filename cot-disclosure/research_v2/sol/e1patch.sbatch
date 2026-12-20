#!/bin/bash
#SBATCH -N 1
#SBATCH -c 8
#SBATCH --mem=74G
#SBATCH -o /scratch/%u/cse598-v2/slurm/%x-%j.out
# Research v2, E1's patching (cot-disclosure/research_v2/e1_patch.py; docs/research_v2/designs/E1_patching.md, E1
# amendment 6): v1's Step 3 probes and Step 10 patching on one A100, with the training environment's HF. Submitted only
# after research_v2/sol/gate.py passes, on E1's line:
#   sbatch -A <account> -p public -q class -G a100:1 -c 8 --mem=74G -t 1:00:00 -J v2-e1patch-<model> \
#       --comment=line=E1 --dependency=singleton [--export=ALL,PATCH_LIMIT=3,PATCH_CHECK=1] \
#       cot-disclosure/research_v2/sol/e1patch.sbatch <model> <drain_min> <cases> <tasks> <e1_out> <out>
# PATCH_LIMIT=N patches only the first N runs not yet saved (the dry run: 3, the first question's three cells).
# PATCH_CHECK=1 checks the first PATCH_LIMIT runs (e1_patch.py check: each saved, v1's sanity checks, the probes
# against a fresh forward) and fails the job when a rule fails, so the full run, chained --dependency=afterok:<this
# job>, starts only after a dry run that passed. The job stops starting runs <drain_min> minutes before its end (one
# file a run, so the next job resumes). Paths are in $V2 (a relative path is from $V2); every write stays in <out>.
set -euo pipefail
V2=/scratch/$USER/cse598-v2
cd "$V2"
ACC=${SLURM_JOB_ACCOUNT:-}
case "$ACC" in grp_hdavulcu|grp_davalcu|"") echo "refused: account '$ACC'" >&2; exit 1 ;; esac
grep -v '^#' cot-disclosure/research_v2/sol/accounts.conf | awk '{print $1}' | grep -qx "$ACC" \
    || { echo "refused: $ACC isn't in research_v2/sol/accounts.conf" >&2; exit 1; }
[ $# -eq 6 ] || { echo "usage: e1patch.sbatch <model> <drain_min> <cases> <tasks> <e1_out> <out>" >&2; exit 1; }
MODEL=$1 DRAIN=$2
shift 2
P=()
for x in "$@"; do
    case "$x" in /*) ;; *) x=$V2/$x ;; esac
    case "$x" in "$V2"/*) ;; *) echo "refused: $x is outside $V2" >&2; exit 1 ;; esac
    P+=("$x")
done
CASES=${P[0]} TASKS=${P[1]} E1OUT=${P[2]} OUT=${P[3]}
[ -f "$CASES" ] || { echo "no cases file $CASES" >&2; exit 1; }
[ -f "$TASKS" ] || { echo "no tasks file $TASKS" >&2; exit 1; }
[ -d "$E1OUT" ] || { echo "no E1 outputs in $E1OUT" >&2; exit 1; }
export HF_HOME=/scratch/$USER/hf HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false PYTHONUNBUFFERED=1
. cot-disclosure/research_v2/sol/jobenv.sh
v2_caches "$V2/cache"
PY=$V2/envs/train/bin/python
[ -x "$PY" ] || { echo "no training Python at $PY" >&2; exit 1; }
END=""
for try in 1 2 3; do
    END=$(squeue -h -j "$SLURM_JOB_ID" -o %e 2>/dev/null || true)
    case "$END" in 20*) break ;; esac
    sleep 10
done
DEADLINE=$(date -d "$END" +%s) || { echo "no end time from squeue: '$END'" >&2; exit 1; }
MINUTES=$(( (DEADLINE - $(date +%s)) / 60 - DRAIN ))
[ "$MINUTES" -gt 0 ] || { echo "no time left before the drain ($MINUTES min)" >&2; exit 1; }
echo "job $SLURM_JOB_ID on $(hostname): ends $END; $MINUTES min of runs; GPU ${CUDA_VISIBLE_DEVICES:-none}; commit $(cat "$V2/V2_COMMIT" 2>/dev/null)"
mkdir -p "$OUT"
"$PY" cot-disclosure/research_v2/e1_patch.py run --model "$MODEL" --cases "$CASES" --tasks "$TASKS" --e1-out "$E1OUT" \
    --out "$OUT" --minutes "$MINUTES" ${PATCH_LIMIT:+--limit "$PATCH_LIMIT"}
if [ -n "${PATCH_CHECK:-}" ]; then
    "$PY" cot-disclosure/research_v2/e1_patch.py check --cases "$CASES" --dir "$OUT" ${PATCH_LIMIT:+--first "$PATCH_LIMIT"} \
        --result "$OUT/patch_check_$SLURM_JOB_ID.json" || { echo "the dry run's check failed" >&2; exit 1; }
fi
echo "done at $(date +%T)"

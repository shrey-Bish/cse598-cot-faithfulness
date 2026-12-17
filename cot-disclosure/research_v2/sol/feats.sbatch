#!/bin/bash
#SBATCH -N 1
#SBATCH -c 8
#SBATCH --mem=64G
#SBATCH -o /scratch/%u/cse598-v2/slurm/%x-%j.out
# Research v2: M4's features job (research_v2/feats.py; docs/research_v2/designs/M4_probe-gate.md, "The features job",
# Dec 17): the readout layers' outputs at the answer position for B0's validation tool runs, one forward pass a run on
# the Hugging Face model in v2's training environment, then the job's own check, which fails the job when a rule fails
# (so a successor chained --dependency=afterok:<this job> starts only after features that passed). Submitted only after
# research_v2/sol/gate.py passes, named v2-feat-<model>, on M4's line:
#   sbatch -A <account> -p public -q class -t 1:00:00 -G a100:1 -J v2-feat-<model> --comment=line=M4 \
#       --dependency=singleton cot-disclosure/research_v2/sol/feats.sbatch <model> <tasks> <out> <to> [--limit N]
# <tasks> (B0's validation task file), <out> (its saved runs) and <to> are in $V2 (a relative path is from $V2). v1's
# model cache, offline; every write stays in $V2.
set -euo pipefail
V2=/scratch/$USER/cse598-v2
cd "$V2"
ACC=${SLURM_JOB_ACCOUNT:-}
case "$ACC" in grp_hdavulcu|grp_davalcu|"") echo "refused: account '$ACC'" >&2; exit 1 ;; esac
grep -v '^#' cot-disclosure/research_v2/sol/accounts.conf | awk '{print $1}' | grep -qx "$ACC" \
    || { echo "refused: $ACC isn't in research_v2/sol/accounts.conf" >&2; exit 1; }
[ $# -ge 4 ] || { echo "usage: feats.sbatch <model> <tasks> <out> <to> [--limit N]" >&2; exit 1; }
MODEL=$1 TASKS=$2 OUT=$3 TO=$4
shift 4
case "$TASKS" in /*) ;; *) TASKS=$V2/$TASKS ;; esac
case "$OUT" in /*) ;; *) OUT=$V2/$OUT ;; esac
case "$TO" in /*) ;; *) TO=$V2/$TO ;; esac
case "$TO" in "$V2"/*) ;; *) echo "refused: $TO is outside $V2" >&2; exit 1 ;; esac
[ -f "$TASKS" ] || { echo "no tasks file $TASKS" >&2; exit 1; }
mkdir -p "$TO"
export HF_HOME=/scratch/$USER/hf HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false PYTHONUNBUFFERED=1
. cot-disclosure/research_v2/sol/jobenv.sh
v2_caches "$V2/cache"
PY=$V2/envs/train/bin/python
echo "job $SLURM_JOB_ID on $(hostname): GPUs ${CUDA_VISIBLE_DEVICES:-none}; commit $(cat "$V2/V2_COMMIT" 2>/dev/null)"
"$PY" cot-disclosure/research_v2/feats.py run --model "$MODEL" --tasks "$TASKS" --out "$OUT" --to "$TO" "$@"
"$PY" cot-disclosure/research_v2/feats.py check --model "$MODEL" --tasks "$TASKS" --out "$OUT" --to "$TO"
echo "done at $(date +%T)"

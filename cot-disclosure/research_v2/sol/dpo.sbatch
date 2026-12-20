#!/bin/bash
#SBATCH -N 1
#SBATCH -c 8
#SBATCH --mem=64G
#SBATCH -o /scratch/%u/cse598-v2/slurm/%x-%j.out
#SBATCH --signal=B:USR1@300
# Research v2: M1's DPO training on one A100 (research_v2/dpo_train.py; designs/M1, note of Dec 19, 23:02): the SFT
# adapter trained further at beta 0.1, two learning rates, the one with the lower validation DPO loss exported.
# Submitted only after research_v2/sol/gate.py passes, named v2-dpo-<model>, line M1:
#   sbatch -A <account> -p public -q class -t 4:00:00 -G a100:1 -J v2-dpo-qwen3-8b --comment=line=M1 \
#       --dependency=singleton cot-disclosure/research_v2/sol/dpo.sbatch <data> <inputs> <sft adapter> <out> [options]
# A next job chained after it (--dependency=afterany:<last>,singleton) resumes: the reference, each learning rate's
# finished epoch and the export are each skipped once saved, and a learning rate stopped by Slurm's USR1 (five minutes
# before the limit) continues from <out>/<lr>/latest. <data>, <inputs> are relative to cot-disclosure/ (the tracked
# inputs file holds the pairs' sizes and sha256; the pairs, model text, are copied to Sol from the Mac); <sft adapter>
# and <out> are in $V2. v2's train environment and v1's model cache, offline. Every write stays in $V2.
set -euo pipefail
V2=/scratch/$USER/cse598-v2
cd "$V2"
ACC=${SLURM_JOB_ACCOUNT:-}
case "$ACC" in grp_hdavulcu|grp_davalcu|"") echo "refused: account '$ACC'" >&2; exit 1 ;; esac
grep -v '^#' cot-disclosure/research_v2/sol/accounts.conf | awk '{print $1}' | grep -qx "$ACC" \
    || { echo "refused: $ACC isn't in research_v2/sol/accounts.conf" >&2; exit 1; }
[ $# -ge 4 ] || { echo "usage: dpo.sbatch <data> <inputs> <sft adapter> <out> [dpo_train.py options]" >&2; exit 1; }
DATA=$1 INPUTS=$2 SFT=$3 OUT=$4
shift 4
case "$SFT" in /*) ;; *) SFT=$V2/$SFT ;; esac
case "$SFT" in "$V2"/*) ;; *) echo "refused: $SFT is outside $V2" >&2; exit 1 ;; esac
case "$OUT" in /*) ;; *) OUT=$V2/$OUT ;; esac
case "$OUT" in "$V2"/*) ;; *) echo "refused: $OUT is outside $V2" >&2; exit 1 ;; esac
mkdir -p "$OUT"
export HF_HOME=/scratch/$USER/hf HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false PYTHONUNBUFFERED=1
. cot-disclosure/research_v2/sol/jobenv.sh
v2_caches "$V2/cache"
PY=$V2/envs/train/bin/python
echo "job $SLURM_JOB_ID on $(hostname): GPUs ${CUDA_VISIBLE_DEVICES:-none}; commit $(cat "$V2/V2_COMMIT" 2>/dev/null)"
# exec: the batch step's USR1 reaches Python itself, which saves a checkpoint and stops
exec "$PY" cot-disclosure/research_v2/dpo_train.py --data "$DATA" --inputs "$INPUTS" --sft "$SFT" --out "$OUT" "$@"

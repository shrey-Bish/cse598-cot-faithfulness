#!/bin/bash
#SBATCH -N 1
#SBATCH -c 8
#SBATCH --mem=64G
#SBATCH -o /scratch/%u/cse598-v2/slurm/%x-%j.out
#SBATCH --signal=B:USR1@300
# Research v2: LoRA fine-tuning of Qwen3 8B on one A100 (research_v2/train_lora.py; v1's finetune/train.py loop at its
# "a40" settings). Submitted only after research_v2/sol/gate.py passes, named v2-train-<what>, with its budget line:
#   sbatch -A <account> -p public -q class -t 4:00:00 -G a100:1 -J v2-train-b3-qwen3-8b --comment=line=B3 \
#       --dependency=singleton cot-disclosure/research_v2/sol/train.sbatch <data> <inputs> <out> [--max-steps N | --timing N]
# A next job chained after it (--dependency=afterany:<last>,singleton) resumes from <out>/latest: Slurm's USR1, five
# minutes before the limit, makes the loop save and stop (finetune/train.py), and a finished run exports out/final/.
# <data>, <inputs> are relative to cot-disclosure/ (the tracked inputs file holds the data's sizes and sha256; the
# data, model text, is copied to Sol from the Mac); <out> is in $V2. v2's train environment (a venv over v1's olmo
# environment, read only; trl added Dec 13) and v1's model cache, offline. Every write stays in $V2.
set -euo pipefail
V2=/scratch/$USER/cse598-v2
cd "$V2"
ACC=${SLURM_JOB_ACCOUNT:-}
case "$ACC" in grp_hdavulcu|grp_davalcu|"") echo "refused: account '$ACC'" >&2; exit 1 ;; esac
grep -v '^#' cot-disclosure/research_v2/sol/accounts.conf | awk '{print $1}' | grep -qx "$ACC" \
    || { echo "refused: $ACC isn't in research_v2/sol/accounts.conf" >&2; exit 1; }
[ $# -ge 3 ] || { echo "usage: train.sbatch <data> <inputs> <out> [train_lora.py options]" >&2; exit 1; }
DATA=$1 INPUTS=$2 OUT=$3
shift 3
case "$OUT" in /*) ;; *) OUT=$V2/$OUT ;; esac
case "$OUT" in "$V2"/*) ;; *) echo "refused: $OUT is outside $V2" >&2; exit 1 ;; esac
mkdir -p "$OUT"
export HF_HOME=/scratch/$USER/hf HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false PYTHONUNBUFFERED=1
. cot-disclosure/research_v2/sol/jobenv.sh
v2_caches "$V2/cache"
PY=$V2/envs/train/bin/python
echo "job $SLURM_JOB_ID on $(hostname): GPUs ${CUDA_VISIBLE_DEVICES:-none}; commit $(cat "$V2/V2_COMMIT" 2>/dev/null)"
# exec: the batch step's USR1 reaches Python itself, which saves a checkpoint and stops
exec "$PY" cot-disclosure/research_v2/train_lora.py --data "$DATA" --inputs "$INPUTS" --out "$OUT" "$@"

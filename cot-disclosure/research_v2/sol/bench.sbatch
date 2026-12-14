#!/bin/bash
#SBATCH -G a100:1
#SBATCH -c 8
#SBATCH --mem=64G
#SBATCH -t 0-04:00:00
#SBATCH -J v2-bench
#SBATCH -o /scratch/%u/cse598-v2/slurm/%x-%j.out
# Research v2, Phase 0: one model's smoke check or throughput bench on one A100 (cot-disclosure/research_v2/bench.py).
# No account, partition or QoS in this file. They go on the sbatch line, only after research_v2/sol/gate.py passes:
#   sbatch -A <account> -p <partition> -q <qos> -t <limit> cot-disclosure/research_v2/sol/bench.sbatch <olmo|qwen3-8b> [--smoke]
# Planned limits: --smoke 0:45 (Dec 13: imports, loading and compiling took about 22 minutes); the bench, olmo
# 4:00 (4 settings), qwen3-8b 2:30 (3 settings). Each setting is saved as
# it ends, so a resubmission resumes where it stopped (at most 2 retries, then logged; docs/research_v2/STATE.md).
set -euo pipefail
V2=/scratch/$USER/cse598-v2
cd "$V2"
ACC=${SLURM_JOB_ACCOUNT:-}
case "$ACC" in grp_hdavulcu|grp_davalcu|"") echo "refused: account '$ACC'" >&2; exit 1 ;; esac
grep -v '^#' cot-disclosure/research_v2/sol/accounts.conf | awk '{print $1}' | grep -qx "$ACC" \
    || { echo "refused: $ACC isn't in research_v2/sol/accounts.conf" >&2; exit 1; }
export HF_HOME=/scratch/$USER/hf HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false PYTHONUNBUFFERED=1
# vLLM's own sampler: FlashInfer's top-k/top-p sampler is built with nvcc in the engine's warm-up, and Sol's vLLM
# environment has none (v1, Oct 29; the Dec 13 smoke jobs 3973018-19 failed on it).
export VLLM_USE_FLASHINFER_SAMPLER=0
# Every cache in $V2/cache (jobenv.sh; from Dec 13, 21:00: the benches 3975561-62, submitted before it, wrote
# vLLM's compile cache to ~/.cache/vllm and its usage reports to ~/.config/vllm).
. cot-disclosure/research_v2/sol/jobenv.sh
v2_caches "$V2/cache"
PY=/scratch/$USER/envs/olmo-vllm/bin/python          # v1's vLLM environment (vllm 0.31.0), used as it is
[ -x "$PY" ] || { echo "no vLLM Python at $PY" >&2; exit 1; }
exec "$PY" cot-disclosure/research_v2/bench.py --model "$1" "${@:2}" --out "$V2/out/phase0"

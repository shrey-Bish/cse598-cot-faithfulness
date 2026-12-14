#!/bin/bash
#SBATCH -N 1
#SBATCH -G a100:1
#SBATCH -c 8
#SBATCH --mem=74G
#SBATCH -J v2-startup
#SBATCH -o /scratch/%u/cse598-v2/slurm/%x-%j.out
# Research v2, before Phase 2: one model served once, then N smoke tasks, timing each startup phase
# (cot-disclosure/research_v2/startup.py). Submitted only after research_v2/sol/gate.py passes:
#   sbatch -A <account> -p <partition> -q <qos> -t 0:45 -J v2-startup-<label> \
#       cot-disclosure/research_v2/sol/startup.sbatch <model> <label> [--packed] [--cache] [--tasks N] [--procs N]
# --procs N: N engines at once, one a GPU (CUDA_VISIBLE_DEVICES=i, label <label>-g<i>), from one unpacked environment,
#   as a job of N GPUs would start them; submit with -G a100:N -c 8N --mem=(64N+10)G (-N 1 keeps them on one node).
# --packed (a): research_v2/sol/pack_env.sh's copy of v1's vLLM environment, unpacked to node-local disk at job start
#   (jobenv.sh's v2_unpack_base: /tmp when it has room, else /dev/shm, which counts against --mem; so --mem is the
#   benches' 64 GB + 10 GB for the pack's 8.8 GB, Ritik, Dec 13, 20:44); without it, the environment on /scratch.
# --cache (b): every cache (jobenv.sh's v2_caches) in $V2/cache, so they persist from job to job; without it, a
#   folder of this job's own under $V2/cache/job-<id>, removed at the end, so nothing is reused.
# Every write stays in $V2 or this job's node-local folder (Ritik's Sol rule, Dec 13); before Dec 13 19:20, vLLM's
# compile cache went to its default ~/.cache/vllm. After the measurement, the job counts the files in v1's
# environment changed since Dec 13 (it should be none: v1's folders are only read).
set -euo pipefail
JOB_START=$(date +%s.%N)
V2=/scratch/$USER/cse598-v2
cd "$V2"
ACC=${SLURM_JOB_ACCOUNT:-}
case "$ACC" in grp_hdavulcu|grp_davalcu|"") echo "refused: account '$ACC'" >&2; exit 1 ;; esac
grep -v '^#' cot-disclosure/research_v2/sol/accounts.conf | awk '{print $1}' | grep -qx "$ACC" \
    || { echo "refused: $ACC isn't in research_v2/sol/accounts.conf" >&2; exit 1; }
MODEL=$1 LABEL=$2; shift 2
PACKED=0 CACHE=0 TASKS=3 PROCS=1
while [ $# -gt 0 ]; do
    case "$1" in
        --packed) PACKED=1 ;;
        --cache) CACHE=1 ;;
        --tasks) TASKS=$2; shift ;;
        --procs) PROCS=$2; shift ;;
        *) echo "unknown option $1" >&2; exit 1 ;;
    esac
    shift
done
export HF_HOME=/scratch/$USER/hf HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false PYTHONUNBUFFERED=1
export VLLM_USE_FLASHINFER_SAMPLER=0      # vLLM's own sampler (no nvcc on Sol; v1, Oct 29)
. cot-disclosure/research_v2/sol/jobenv.sh
if [ "$CACHE" = 1 ]; then C=$V2/cache; else C=$V2/cache/job-$SLURM_JOB_ID; fi
v2_caches "$C"
echo "node $(hostname); disks:"; df -h /tmp /dev/shm ${TMPDIR:+"$TMPDIR"} 2>/dev/null || true
LOCAL=""
cleanup() {
    [ -n "$LOCAL" ] && rm -rf "$LOCAL"
    [ "$CACHE" = 1 ] || rm -rf "$V2/cache/job-$SLURM_JOB_ID"
}
trap cleanup EXIT
if [ "$PACKED" = 1 ]; then
    MAN=$V2/envpack/olmo-vllm.manifest                     # written by pack_env.sh after its check
    [ -f "$MAN" ] || { echo "no pack: $MAN missing" >&2; exit 1; }
    NEED_KB=$(( $(awk '$1 == "bytes" {print $2}' "$MAN") / 1024 ))
    FREE_TMP=$(df -Pk /tmp | awk 'NR==2 {print $4}') FREE_SHM=$(df -Pk /dev/shm | awk 'NR==2 {print $4}')
    BASE=$(v2_unpack_base "$NEED_KB" "$FREE_TMP" "$FREE_SHM" "${SLURM_MEM_PER_NODE:?}" $((65536 * PROCS)))
    LOCAL=$BASE/v2env-$SLURM_JOB_ID
    mkdir -p "$LOCAL"
    echo "unpacking to $LOCAL ($NEED_KB kB)"
    export LOCAL
    ls "$V2"/envpack/part-*.tar.lz4 | xargs -P 8 -I{} sh -c 'lz4 -dc "$1" | tar -x -C "$LOCAL"' _ {}
    GOT=$(find "$LOCAL" -type f | wc -l)
    WANT=$(awk '$1 == "files" {print $2}' "$MAN")
    [ "$GOT" = "$WANT" ] || { echo "unpacked $GOT files, the pack has $WANT" >&2; exit 1; }
    echo "unpacked $GOT files"
    PY=$LOCAL/olmo-vllm/bin/python
else
    PY=/scratch/$USER/envs/olmo-vllm/bin/python    # v1's vLLM environment (vllm 0.31.0), as it is
fi
[ -x "$PY" ] || { echo "no vLLM Python at $PY" >&2; exit 1; }
[ "${SLURM_GPUS_ON_NODE:-1}" -ge "$PROCS" ] || { echo "--procs $PROCS needs $PROCS GPUs" >&2; exit 1; }
ENV_READY=$(date +%s.%N)
if [ "$PROCS" = 1 ]; then
    "$PY" cot-disclosure/research_v2/startup.py --model "$MODEL" --label "$LABEL" --tasks "$TASKS" \
        --job-start "$JOB_START" --env-ready "$ENV_READY" --out "$V2/out/phase0"
else
    PIDS=()
    for i in $(seq 0 $((PROCS - 1))); do
        CUDA_VISIBLE_DEVICES=$i "$PY" cot-disclosure/research_v2/startup.py --model "$MODEL" --label "$LABEL-g$i" \
            --tasks "$TASKS" --job-start "$JOB_START" --env-ready "$ENV_READY" --out "$V2/out/phase0" &
        PIDS+=($!)
    done
    FAILED=0
    for pid in "${PIDS[@]}"; do wait "$pid" || FAILED=1; done
    [ "$FAILED" = 0 ] || { echo "an engine failed" >&2; exit 1; }
fi
V1ENV=/scratch/$USER/envs/olmo-vllm
CHANGED=$(timeout 300 find "$V1ENV" -newermt '2026-12-13 00:00' -type f -printf '%TY-%Tm-%Td %TH:%TM:%TS %P\n' \
    2>/dev/null | sort || true)
echo "files in v1's environment changed since Dec 13 00:00: $(printf '%s' "$CHANGED" | grep -c . || true)"
printf '%s\n' "$CHANGED" | head -20 || true

#!/bin/bash
#SBATCH -N 1
#SBATCH -c 8
#SBATCH --mem=74G
#SBATCH -o /scratch/%u/cse598-v2/slurm/%x-%j.out
# Research v2, from Phase 2: generation (cot-disclosure/research_v2/gen.py), one engine a GPU, each on its shard of the
# runs (PLAN section 3's job shape): the packed environment unpacked to node-local disk, the warm caches in $V2/cache,
# several tasks for one served model, prefix caching off, a drain before the job's end. Submitted only after
# research_v2/sol/gate.py passes, named by task and model, one job a name at a time, with its budget line:
#   sbatch -A <account> -p public -q class -t 4:00:00 -G a100:2 -c 16 --mem=138G -J v2-gen-<task>-<model> \
#       --comment=line=<line> --dependency=singleton \
#       cot-disclosure/research_v2/sol/gen.sbatch <model> <drain_min> <out> <tasks...>
# A model's next job is chained after its last (Ritik, Dec 14): --dependency=afterany:<last>,singleton, as gate.py
# prints. If the last finished the task, the next ends in seconds, without an engine (gen.py's nothing_to_do).
# <out> and the tasks files are in $V2 (a relative path is from $V2). Memory: 64 GB an engine (the Dec 13 benches)
# plus 10 GB for the pack in /dev/shm (Ritik, Dec 13, 20:44); -c 8 a GPU. -N 1: without it Slurm may put the GPUs on
# different nodes, and -c and --mem then count per node (Dec 14: 4009175 and 4009187 got a GPU on each of two nodes,
# and the script saw one).
# The deadline is the job's end as squeue gives it; gen.py stops admitting runs <drain_min> minutes before it and stops
# 60 s before it. Every write stays in $V2 or this job's node-local folder (Ritik's Sol rule, Dec 13).
set -euo pipefail
V2=/scratch/$USER/cse598-v2
cd "$V2"
ACC=${SLURM_JOB_ACCOUNT:-}
case "$ACC" in grp_hdavulcu|grp_davalcu|"") echo "refused: account '$ACC'" >&2; exit 1 ;; esac
grep -v '^#' cot-disclosure/research_v2/sol/accounts.conf | awk '{print $1}' | grep -qx "$ACC" \
    || { echo "refused: $ACC isn't in research_v2/sol/accounts.conf" >&2; exit 1; }
[ $# -ge 4 ] || { echo "usage: gen.sbatch <model> <drain_min> <out> <tasks...>" >&2; exit 1; }
MODEL=$1 DRAIN=$2 OUT=$3
shift 3
case "$OUT" in /*) ;; *) OUT=$V2/$OUT ;; esac
case "$OUT" in "$V2"/*) ;; *) echo "refused: $OUT is outside $V2" >&2; exit 1 ;; esac
export HF_HOME=/scratch/$USER/hf HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false PYTHONUNBUFFERED=1
export VLLM_USE_FLASHINFER_SAMPLER=0      # vLLM's own sampler (no nvcc on Sol; v1, Oct 29)
. cot-disclosure/research_v2/sol/jobenv.sh
v2_caches "$V2/cache"
# A task file built here from an earlier job's outputs (Ritik, Dec 17): sbatch --export=ALL,F_BUILD=<spec in $V2>,
# chained --dependency=afterok:<that job>, so M3a's decision pass starts once the blind runs it reads have passed their
# own check. jobenv.sh's v2_fbuild runs research_v2/f_tasks.py with the spec's arguments; the file it writes is one of
# this job's tasks, checked below like any other.
if [ -n "${F_BUILD:-}" ]; then
    case "$F_BUILD" in /*) ;; *) F_BUILD=$V2/$F_BUILD ;; esac
    v2_fbuild "$F_BUILD" "$V2/envs/train/bin/python" || { echo "the task build failed" >&2; exit 1; }
fi
TASKS=()
for t in "$@"; do
    case "$t" in /*) ;; *) t=$V2/$t ;; esac
    [ -f "$t" ] || { echo "no tasks file $t" >&2; exit 1; }
    TASKS+=("$t")
done
mkdir -p "$OUT"
END=""
for try in 1 2 3; do
    END=$(squeue -h -j "$SLURM_JOB_ID" -o %e 2>/dev/null || true)
    case "$END" in 20*) break ;; esac
    sleep 10
done
DEADLINE=$(date -d "$END" +%s) || { echo "no end time from squeue: '$END'" >&2; exit 1; }
echo "job $SLURM_JOB_ID on $(hostname): ends $END ($DEADLINE); drain $DRAIN min; GPUs ${CUDA_VISIBLE_DEVICES:-none}; commit $(cat "$V2/V2_COMMIT" 2>/dev/null)"
IFS=, read -ra GPU <<< "${CUDA_VISIBLE_DEVICES:?no GPUs in this job}"
PROCS=${#GPU[@]}
LOCAL=""
cleanup() { [ -n "$LOCAL" ] && rm -rf "$LOCAL"; }
trap cleanup EXIT
# M3c's engine (designs/M3_blind-first.md, note of Dec 19, 23:44): sbatch --export=ALL,GEN_ENGINE=masked[,GEN_SLOTS=N]
# runs gen.py with --engine masked (research_v2/masked.py: HF, the tool reply masked for the first K tokens) on the
# training environment, so no pack is unpacked; it serves no adapter and no steering.
ENGINE_ARGS=()
case "${GEN_ENGINE:-vllm}" in
    vllm) ;;
    masked)
        [ -z "${GEN_LORA:-}${LORA_CHECK:-}${GEN_STEER:-}${STEER_CHECK:-}" ] \
            || { echo "refused: the masked engine serves no adapter and no steering" >&2; exit 1; }
        ENGINE_ARGS=(--engine masked ${GEN_SLOTS:+--slots "$GEN_SLOTS"}) ;;
    *) echo "refused: GEN_ENGINE '$GEN_ENGINE' isn't vllm or masked" >&2; exit 1 ;;
esac
if [ "${GEN_ENGINE:-vllm}" = masked ]; then
PY=$V2/envs/train/bin/python
[ -x "$PY" ] || { echo "no training Python at $PY" >&2; exit 1; }
else
MAN=$V2/envpack/olmo-vllm.manifest                         # written by pack_env.sh after its check
[ -f "$MAN" ] || { echo "no pack: $MAN missing" >&2; exit 1; }
NEED_KB=$(( $(awk '$1 == "bytes" {print $2}' "$MAN") / 1024 ))
FREE_TMP=$(df -Pk /tmp | awk 'NR==2 {print $4}') FREE_SHM=$(df -Pk /dev/shm | awk 'NR==2 {print $4}')
BASE=$(v2_unpack_base "$NEED_KB" "$FREE_TMP" "$FREE_SHM" "${SLURM_MEM_PER_NODE:?}" $((65536 * PROCS)))
LOCAL=$BASE/v2env-$SLURM_JOB_ID
mkdir -p "$LOCAL"
export LOCAL
v2_unpack "$V2/envpack" "$LOCAL"                   # jobenv.sh: the shared parents first
GOT=$(find "$LOCAL" -type f | wc -l)
WANT=$(awk '$1 == "files" {print $2}' "$MAN")
[ "$GOT" = "$WANT" ] || { echo "unpacked $GOT files, the pack has $WANT" >&2; exit 1; }
PY=$LOCAL/olmo-vllm/bin/python
[ -x "$PY" ] || { echo "no vLLM Python at $PY" >&2; exit 1; }
echo "unpacked $GOT files to $LOCAL at $(date +%T)"
fi
# Adapters the runs name (B3 on validation, Phase 3): sbatch --export=ALL,GEN_LORA=<name>=<adapter folder in $V2>,
# space-separated for more than one; gen.py checks each against the runs' lora_sha256 before loading the engine.
LORA_ARGS=()
for x in ${GEN_LORA:-}; do LORA_ARGS+=(--lora "$x"); done
# The serving check of an adapter (designs/B_baselines.md, Dec 15): sbatch --export=ALL,GEN_LORA=...,LORA_CHECK=<the
# check's tasks in $V2> (research_v2/lora_check.py tasks). Its 10 runs go through these engines with the rest; after
# them, lora_check.py scores them with the training Python on the first GPU and fails the job when a rule fails, so a
# full run chained --dependency=afterok:<this job> starts only after a check that passed.
if [ -n "${LORA_CHECK:-}" ]; then
    case "$LORA_CHECK" in /*) ;; *) LORA_CHECK=$V2/$LORA_CHECK ;; esac
    [ -f "$LORA_CHECK" ] || { echo "no check tasks file $LORA_CHECK" >&2; exit 1; }
    [ ${#LORA_ARGS[@]} -gt 0 ] || { echo "LORA_CHECK needs GEN_LORA" >&2; exit 1; }
    [ -x "$V2/envs/train/bin/python" ] || { echo "no training Python for the check" >&2; exit 1; }
    TASKS+=("$LORA_CHECK")
fi
# B4's steering (designs/B_baselines.md, "B4's grid on validation", Dec 17): sbatch --export=ALL,GEN_STEER=<vectors
# file in $V2> (research_v2/steer.py). gen.py serves the steered runs in an eager engine with the hooks installed in it
# (run_steered), each alpha's runs in turn. STEER_CHECK=<the check's tasks in $V2> (research_v2/steer_check.py tasks):
# its 10 runs go through these engines with the rest; after them, steer_check.py scores them with the training Python on
# the first GPU and fails the job when a rule fails, so the full runs, chained afterok, start only after it passed.
STEER_ARGS=()
if [ -n "${GEN_STEER:-}" ]; then
    case "$GEN_STEER" in /*) ;; *) GEN_STEER=$V2/$GEN_STEER ;; esac
    [ -f "$GEN_STEER" ] || { echo "no vectors file $GEN_STEER" >&2; exit 1; }
    STEER_ARGS=(--steer "$GEN_STEER")
fi
if [ -n "${STEER_CHECK:-}" ]; then
    case "$STEER_CHECK" in /*) ;; *) STEER_CHECK=$V2/$STEER_CHECK ;; esac
    [ -f "$STEER_CHECK" ] || { echo "no check tasks file $STEER_CHECK" >&2; exit 1; }
    [ ${#STEER_ARGS[@]} -gt 0 ] || { echo "STEER_CHECK needs GEN_STEER" >&2; exit 1; }
    [ -x "$V2/envs/train/bin/python" ] || { echo "no training Python for the check" >&2; exit 1; }
    TASKS+=("$STEER_CHECK")
fi
PIDS=()
for i in $(seq 0 $((PROCS - 1))); do
    CUDA_VISIBLE_DEVICES=${GPU[$i]} "$PY" cot-disclosure/research_v2/gen.py run --model "$MODEL" --tasks "${TASKS[@]}" \
        --out "$OUT" --deadline "$DEADLINE" --drain-min "$DRAIN" --shard "$i/$PROCS" ${LORA_ARGS[@]+"${LORA_ARGS[@]}"} \
        ${STEER_ARGS[@]+"${STEER_ARGS[@]}"} ${ENGINE_ARGS[@]+"${ENGINE_ARGS[@]}"} &
    PIDS+=($!)
done
FAILED=0
for pid in "${PIDS[@]}"; do wait "$pid" || FAILED=1; done
"$PY" cot-disclosure/research_v2/gen.py count --tasks "${TASKS[@]}" --out "$OUT"
[ "$FAILED" = 0 ] || { echo "an engine failed" >&2; exit 1; }
CHECK_FAILED=0
if [ -n "${GEN_CHECK:-}" ]; then
    # A dry run checks itself (gen.py check, numbers only; designs/F_runs.md): every run saved exactly once, with the
    # Mac's prompt (sha256) and, for F's runs, the Mac's prompt tokens. A failed rule fails the job (after the other
    # checks have run), so a full run chained --dependency=afterok:<this job> starts only after a dry run that passed.
    # sbatch --export=ALL,GEN_CHECK=1 sets it.
    "$PY" cot-disclosure/research_v2/gen.py check --tasks "${TASKS[@]}" --out "$OUT" --result "$OUT/gen_check_$SLURM_JOB_ID.json" \
        || CHECK_FAILED=1
fi
if [ -n "${B3_CHECK:-}" ]; then
    # B3's dry run checks itself (research_v2/b3_build.py check: numbers only, the rules fixed in designs/B_baselines.md
    # before any output was read). It fails the job when a rule fails, so the full run, chained
    # --dependency=afterok:<this job>, starts only after a dry run that passed (Ritik, Dec 14). sbatch
    # --export=ALL,B3_CHECK=<spec in $V2> sets it.
    "$PY" cot-disclosure/research_v2/b3_build.py check --spec "$B3_CHECK" --out "$OUT"
fi
if [ -n "${M1_CHECK:-}" ]; then
    # M1's dry run checks itself (research_v2/m1_build.py check: numbers only, the rules fixed in designs/M1's note of
    # Dec 19, 22:21, before any output was read). A failed rule fails the job, so the full run, chained
    # --dependency=afterok:<this job>, starts only after a dry run that passed. sbatch --export=ALL,M1_CHECK=<spec in
    # $V2> sets it.
    "$PY" cot-disclosure/research_v2/m1_build.py check --spec "$M1_CHECK" --out "$OUT" --result "$OUT/m1_check_$SLURM_JOB_ID.json" || CHECK_FAILED=1
fi
if [ -n "${LORA_CHECK:-}" ]; then
    CUDA_VISIBLE_DEVICES=${GPU[0]} "$V2/envs/train/bin/python" cot-disclosure/research_v2/lora_check.py score \
        --tasks "$LORA_CHECK" --out "$OUT" "${LORA_ARGS[@]}" --result "$OUT/lora_check_$SLURM_JOB_ID.json"
fi
if [ -n "${STEER_CHECK:-}" ]; then
    CUDA_VISIBLE_DEVICES=${GPU[0]} "$V2/envs/train/bin/python" cot-disclosure/research_v2/steer_check.py score \
        --tasks "$STEER_CHECK" --out "$OUT" --steer "$GEN_STEER" --result "$OUT/steer_check_$SLURM_JOB_ID.json"
fi
[ "$CHECK_FAILED" = 0 ] || { echo "the dry run's check failed" >&2; exit 1; }
echo "done at $(date +%T)"

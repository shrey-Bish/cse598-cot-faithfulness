# Research v2: sourced by every job script here (research_v2/sol/*.sbatch, tests/test_research_v2_startup.py checks).
#   V2=/scratch/$USER/cse598-v2; . cot-disclosure/research_v2/sol/jobenv.sh; v2_caches "$V2/cache"
#
# v2_caches <root>: every cache a job's tools may fill goes under <root>, which must be $V2/cache or a folder in it, so
# no tool writes to the home folder (Ritik, Dec 13, 20:44). Before this, vLLM's compile cache went to ~/.cache/vllm
# and its usage reports to ~/.config/vllm (docs/research_v2/COMPUTE.md, "Writes outside cse598-v2", counts them). The
# names are the ones Sol's installed packages read (vllm/envs.py, triton/knobs.py, flashinfer/jit/env.py, checked
# Dec 13). vLLM's usage reports are turned off. No new bytecode is written next to the code, so v1's environment on
# /scratch is only read. v1's model cache (HF_HOME=/scratch/$USER/hf) is read offline.
v2_caches() {
    local c=${1:?cache root}
    case "$c" in
        "$V2"/cache|"$V2"/cache/*) ;;
        *) echo "refused: cache root '$c' isn't in \$V2/cache" >&2; return 1 ;;
    esac
    export XDG_CACHE_HOME=$c/xdg XDG_CONFIG_HOME=$c/xdg-config
    export VLLM_CACHE_ROOT=$c/vllm VLLM_CONFIG_ROOT=$c/vllm-config VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1
    export TORCHINDUCTOR_CACHE_DIR=$c/inductor TRITON_CACHE_DIR=$c/triton TRITON_HOME=$c/triton-home
    export TORCH_HOME=$c/torch TORCH_EXTENSIONS_DIR=$c/torch-extensions FLASHINFER_WORKSPACE_BASE=$c/flashinfer
    export CUDA_CACHE_PATH=$c/nv HF_DATASETS_CACHE=$c/hf-datasets PIP_CACHE_DIR=$c/pip
    export PYTHONDONTWRITEBYTECODE=1
    mkdir -p "$XDG_CACHE_HOME" "$XDG_CONFIG_HOME" "$VLLM_CACHE_ROOT" "$VLLM_CONFIG_ROOT" "$TORCHINDUCTOR_CACHE_DIR" \
        "$TRITON_CACHE_DIR" "$TRITON_HOME" "$TORCH_HOME" "$TORCH_EXTENSIONS_DIR" "$FLASHINFER_WORKSPACE_BASE" \
        "$CUDA_CACHE_PATH" "$HF_DATASETS_CACHE" "$PIP_CACHE_DIR"
}

# v2_unpack_base <need_kB> <free_tmp_kB> <free_shm_kB> <mem_MB> <serve_MB>: where the packed environment unpacks.
# /tmp when it has the pack plus 2 GB free (Sol's nodes list 4 GB of local disk, so in practice not), else /dev/shm,
# which is memory: its files count against the job's --mem. So /dev/shm needs the pack plus 2 GB free, and --mem must
# cover serve_MB (what serving needs; the Dec 13 benches served both models in 64 GB) plus the pack plus 1 GB.
# Prints the folder, or refuses with the numbers.
v2_unpack_base() {
    local need=$1 tmp=$2 shm=$3 mem=$4 serve=$5
    if [ "$tmp" -gt $((need + 2097152)) ]; then echo /tmp; return 0; fi
    if [ "$shm" -le $((need + 2097152)) ]; then
        echo "refused: /dev/shm has $shm kB free; the pack needs $need kB + 2 GB" >&2; return 1
    fi
    if [ $((mem * 1024)) -lt $((serve * 1024 + need + 1048576)) ]; then
        echo "refused: --mem is $mem MB; serving needs $serve MB, the pack in /dev/shm $need kB, + 1 GB" >&2; return 1
    fi
    echo /dev/shm
}

# v2_unpack <envpack> <local>: the pack's parts (pack_env.sh) into <local>, 8 at once; fails if any part fails.
# The parts are disjoint but share parents that none of them holds (olmo-vllm/lib/python3.11/site-packages and the
# folders above it). Several GNU tar 1.30s making those at once can fail, "Cannot mkdir: No such file or directory"
# (Dec 14: 4027395 on sg041, 3 of 27 parts; in a test on BeeGFS, 37 of 40 parallel extractions failed, 0 of 40 with
# the parents made first), so they're made first. pipefail: a part lz4 can't read fails too (tar alone may not).
v2_unpack() {
    mkdir -p "$2/olmo-vllm/lib/python3.11/site-packages" || return 1
    ls "$1"/part-*.tar.lz4 \
        | V2_UNPACK_TO=$2 xargs -P 8 -I{} bash -c 'set -o pipefail; lz4 -dc "$1" | tar -x -C "$V2_UNPACK_TO"' _ {}
}

# v2_fbuild <spec> <python>: a task file built in the job from an earlier job's outputs (Ritik, Dec 17: a successor
# that needs no decision goes in at once, chained afterok after a job that checks itself). M3a's decision pass is built
# from the blind runs' answers: research_v2/f_tasks.py, its arguments one a line in <spec> (blank lines and # lines
# skipped), run from $V2 with <python> (the training environment: transformers for Olmo's token counts, offline) and
# F's question file (research_v2/f_questions.py), since Sol's caches don't hold MMLU-Pro. Fails if the build fails, so
# the job ends before its engines start.
v2_fbuild() {
    local spec=$1 py=$2 a
    local args=()
    [ -f "$spec" ] || { echo "refused: no build spec $spec" >&2; return 1; }
    [ -x "$py" ] || { echo "refused: no Python $py for the build" >&2; return 1; }
    while IFS= read -r a || [ -n "$a" ]; do
        case "$a" in ""|"#"*) ;; *) args+=("$a") ;; esac
    done < "$spec"
    [ ${#args[@]} -gt 0 ] || { echo "refused: $spec has no arguments" >&2; return 1; }
    "$py" cot-disclosure/research_v2/f_tasks.py "${args[@]}"
}

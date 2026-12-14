#!/bin/bash
# Research v2, startup change (a) (Ritik, Dec 13): a packed copy of v1's vLLM environment, for
# research_v2/sol/startup.sbatch --packed to unpack to node-local disk at job start.
# It reads /scratch/$USER/envs/olmo-vllm (read-only; tar keeps every file's time, so Python's compiled files stay
# valid) and writes only $V2/envpack/: part-*.tar.lz4 and olmo-vllm.manifest (files, symlinks, bytes).
# BeeGFS reads small files slowly one at a time (one tar managed 0.4 MB/s on Dec 13), so the environment is split into
# disjoint parts (each top-level folder, lib, the standard library, and site-packages' entries spread over 16 parts),
# packed up to $P at once. Run once, gently, on the login node:
#   nice -n 19 bash cot-disclosure/research_v2/sol/pack_env.sh
set -euo pipefail
shopt -s dotglob nullglob
V2=/scratch/$USER/cse598-v2
SRC=/scratch/$USER/envs
ENV=olmo-vllm
OUT=$V2/envpack
P=${P:-16}
START=$(date +%s)
mkdir -p "$OUT/lists"
rm -f "$OUT"/part-*.tar.lz4 "$OUT"/part-*.part "$OUT"/lists/* "$OUT/$ENV.manifest"
cd "$SRC"
SP=$ENV/lib/python3.11/site-packages
for d in "$ENV"/*; do [ "$d" = "$ENV/lib" ] || echo "$d" > "$OUT/lists/top-$(basename "$d")"; done
for d in "$ENV"/lib/*; do [ "$d" = "$ENV/lib/python3.11" ] || echo "$d"; done > "$OUT/lists/lib"
for d in "$ENV"/lib/python3.11/*; do [ "$d" = "$SP" ] || echo "$d"; done > "$OUT/lists/stdlib"
i=0
for d in "$SP"/*; do echo "$d" >> "$OUT/lists/sp-$(printf %02d $((i % 16)))"; i=$((i + 1)); done
pack() {
    local name; name=$(basename "$1")
    tar -C "$SRC" --warning=no-file-changed -cf - -T "$1" | lz4 -1 -q > "$OUT/part-$name.part"
    local rc=${PIPESTATUS[0]}
    [ "$rc" -le 1 ] || { echo "tar failed ($rc) on $name" >&2; exit "$rc"; }      # 1: a file changed as read
    mv "$OUT/part-$name.part" "$OUT/part-$name.tar.lz4"
}
export -f pack
export SRC OUT
ls "$OUT"/lists/* | xargs -P "$P" -I{} bash -c 'pack "$1"' _ {}
# the check: every part listed; regular files, symlinks and bytes summed
for f in "$OUT"/part-*.tar.lz4; do lz4 -dc "$f" | tar -tvf -; done \
    | awk '/^-/ {n++; b += $3} /^l/ {l++} END {printf "files %d\nsymlinks %d\nbytes %d\n", n, l, b}' > "$OUT/$ENV.manifest"
echo "packed in $(( $(date +%s) - START )) s: $(ls "$OUT"/part-*.tar.lz4 | wc -l) parts, $(du -ch "$OUT"/part-*.tar.lz4 | tail -1 | cut -f1)"
cat "$OUT/$ENV.manifest"

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${DISPLAY:?Set DISPLAY to a Linux X11 session}"
: "${REALKL_VULKAN_ICD:?Set the path to the Vulkan device ICD JSON}"
output=${1:-build/renderer-benchmark}
mkdir -p "$output"
for pair in 'mobile vulkan' 'gl_compatibility opengl3'; do
    read -r method driver <<< "$pair"
    for scene in klcc splat occlusion; do
        stem="$(realpath "$output")/$method-$scene"
        VK_DRIVER_FILES="$REALKL_VULKAN_ICD" LP_NUM_THREADS=4 LIBGL_ALWAYS_SOFTWARE=true \
            "${REALKL_TIME:-/usr/bin/time}" -v -o "$stem.time.txt" timeout 120s godot --path engine --audio-driver Dummy \
            --disable-vsync --resolution 960x540 --rendering-method "$method" --rendering-driver "$driver" \
            --script "$PWD/tools/benchmark_renderers.gd" -- "$scene" "$stem" > "$stem.log" 2>&1
    done
done

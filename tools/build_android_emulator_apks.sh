#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
repo="$PWD"
output="$repo/build/android-emulator-apks"
mkdir -p "$output"
renderer="${1:-mobile}"
case "$renderer" in
    mobile|gl_compatibility) ;;
    *) echo "Unsupported emulator renderer: $renderer" >&2; exit 2 ;;
esac
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
baseline_commit=10170f7ba784630217aa0a5655cabf043156a2dc
if ! git cat-file -e "$baseline_commit^{commit}" 2>/dev/null; then
    git fetch --depth=1 origin "$baseline_commit"
fi

for name in candidate baseline; do
    source=HEAD
    if [[ "$name" == baseline ]]; then source="$baseline_commit"; fi
    project="$work/$name"
    mkdir -p "$project/build"
    git archive "$source" | tar -x -C "$project"
    cp tools/{build_android.sh,check_apk_elf.py} "$project/tools/"
    sed -i -e 's|^architectures/arm64-v8a=true$|architectures/arm64-v8a=false|' \
        -e 's|^architectures/x86_64=false$|architectures/x86_64=true|' "$project/engine/export_presets.cfg"
    if [[ "$name" == candidate ]]; then
        sed -i "s|^renderer/rendering_method.mobile=.*|renderer/rendering_method.mobile=\"$renderer\"|" "$project/engine/project.godot"
    else
        install -m 600 "$work/candidate/build/"{realkl-candidate.jks,keystore.pass} "$project/build/"
    fi
    REALKL_ANDROID_ABI=x86_64 bash "$project/tools/build_android.sh"
    cp "$project/build/logs/apk-elf.txt" "$output/$name-elf.txt"
    grep 'Signer #1 certificate SHA-256 digest:' "$project/build/logs/apksigner.txt" > "$output/$name-certificate.txt"
    if [[ "$name" == candidate ]]; then
        grep -A 1 'org.godotengine.rendering.method' "$project/build/logs/android-manifest.txt" > "$output/candidate-renderer.txt"
        grep -Fq "android:value=\"$renderer\"" "$output/candidate-renderer.txt"
        cp "$project/releases"/RealKL-v*-x86_64.apk "$output/"
    else
        cp "$project/releases"/RealKL-v*-x86_64.apk "$output/RealKL-upgrade-baseline-x86_64.apk"
    fi
done
cmp "$output/candidate-certificate.txt" "$output/baseline-certificate.txt"
git rev-parse HEAD > "$output/source-commit.txt"
(cd "$output" && sha256sum ./*.apk > SHA256SUMS.txt)

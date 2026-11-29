#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sdk=${ANDROID_SDK_ROOT:-"$PWD/build/android-sdk"}
tools="$sdk/build-tools/36.0.0"
abi="${REALKL_ANDROID_ABI:-arm64-v8a}"
case "$abi" in
    arm64-v8a) apk_arch=arm64 ;;
    x86_64) apk_arch=x86_64 ;;
    *) echo "Unsupported Android APK ABI: $abi" >&2; exit 2 ;;
esac
mkdir -p build/logs releases
app_version=$(sed -nE 's/^version\/name="([0-9]+\.[0-9]+\.[0-9]+[-a-z0-9]*)"$/\1/p' engine/export_presets.cfg)
test -n "$app_version"
apk="$PWD/releases/RealKL-v$app_version-$apk_arch.apk"
if [[ ! -e build/realkl-candidate.jks ]]; then
    umask 077
    openssl rand -hex 24 > build/keystore.pass
    keytool -genkeypair -storetype PKCS12 -keystore build/realkl-candidate.jks \
        -storepass:file build/keystore.pass -alias realkl-candidate -keyalg RSA \
        -keysize 3072 -validity 3650 -dname "CN=RealKL development candidate" >/dev/null
fi
godot --headless --path engine --editor --import > build/logs/godot-import.txt 2>&1
godot --headless --path engine --export-release "Android arm64" "$PWD/build/unsigned.apk" \
    > build/logs/godot-android-export.txt 2>&1
if rg -n "SCRIPT ERROR|^ERROR:" build/logs/godot-android-export.txt; then exit 1; fi
python3 tools/fix_godot_apk_resources.py build/unsigned.apk
"$tools/zipalign" -P 16 -f 4 build/unsigned.apk build/aligned.apk
"$tools/apksigner" sign --ks build/realkl-candidate.jks --ks-key-alias realkl-candidate \
    --v4-signing-enabled false --ks-pass file:build/keystore.pass --out "$apk" build/aligned.apk
"$tools/apksigner" verify --verbose --print-certs "$apk" > build/logs/apksigner.txt
"$tools/zipalign" -c -P 16 -v 4 "$apk" > build/logs/zipalign.txt
"$tools/aapt2" dump badging "$apk" > build/logs/badging.txt
"$sdk/cmdline-tools/latest/bin/apkanalyzer" manifest print "$apk" > build/logs/android-manifest.txt
unzip -t "$apk" > build/logs/unzip-apk.txt
python3 tools/check_apk_elf.py "$apk" "$abi" > build/logs/apk-elf.txt
(cd releases && sha256sum "$(basename "$apk")" > SHA256SUMS.txt)
wc -c "$apk"

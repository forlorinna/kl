#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
apk=${1:-releases/RealKL-v0.1.0-candidate-arm64.apk}
serial=${2:-emulator-5554}
sdk=${ANDROID_SDK_ROOT:-"$PWD/build/android-sdk"}
adb=("$sdk/platform-tools/adb" -P "${REALKL_ADB_PORT:-5037}" -s "$serial")
package=com.realkl.citylife
mkdir -p build/runtime-captures
"${adb[@]}" shell 'getprop sys.boot_completed; getprop ro.build.version.sdk; getprop ro.product.cpu.abilist; getconf PAGE_SIZE'
"${adb[@]}" install --no-streaming -r "$apk"
"${adb[@]}" shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER "$package"
activity=$("${adb[@]}" shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER "$package" | tail -1 | tr -d '\r')
"${adb[@]}" shell cmd connectivity airplane-mode enable
"${adb[@]}" shell am start -W -n "$activity"
pid=$("${adb[@]}" shell pidof "$package" | tr -d '\r')
test -n "$pid"
"${adb[@]}" exec-out screencap -p > build/runtime-captures/android-title.png
"${adb[@]}" logcat -d --pid "$pid" -t 300 > build/logs/android-app-logcat.txt
"${adb[@]}" shell dumpsys package "$package" | sed -n '/versionCode=/p; /primaryCpuAbi=/p'

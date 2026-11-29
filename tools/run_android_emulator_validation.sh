#!/usr/bin/env bash
set -euo pipefail

evidence="$(realpath "$1")"
image="system-images;${REALKL_ANDROID_IMAGE:?};${REALKL_ANDROID_VARIANT:-google_apis};x86_64"
abi="${REALKL_ANDROID_ABI:-arm64-v8a}"
case "$abi" in
    arm64-v8a) apk_arch=arm64 ;;
    x86_64) apk_arch=x86_64 ;;
    *) echo "Unsupported Android APK ABI: $abi" >&2; exit 2 ;;
esac
sdk="$RUNNER_TEMP/android-emulator-sdk"
archive="$RUNNER_TEMP/android-tools.zip"
mkdir -p "$sdk/cmdline-tools"
curl -fsSL https://dl.google.com/android/repository/commandlinetools-linux-13114758_latest.zip -o "$archive"
printf '%s  %s\n' 7ec965280a073311c339e571cd5de778b9975026cfcbe79f2b1cdcb1e15317ee "$archive" | sha256sum -c -
unzip -q "$archive" -d "$RUNNER_TEMP/android-emulator-cli"
mv "$RUNNER_TEMP/android-emulator-cli/cmdline-tools" "$sdk/cmdline-tools/latest"
export ANDROID_HOME="$sdk" ANDROID_SDK_ROOT="$sdk"
export ANDROID_AVD_HOME="$RUNNER_TEMP/android-avd"
mkdir -p "$ANDROID_AVD_HOME"
cli="$sdk/cmdline-tools/latest/bin"
"$cli/sdkmanager" --sdk_root="$sdk" --licenses < <(yes 2>/dev/null) > "$evidence/licenses.txt"
"$cli/sdkmanager" --sdk_root="$sdk" platform-tools emulator "$image" > "$evidence/packages.txt" 2>&1
grep '^Pkg.Revision' "$sdk/emulator/source.properties" | tee "$evidence/emulator-version.txt"
"$sdk/emulator/emulator" -accel-check | tee "$evidence/acceleration.txt"
"$cli/avdmanager" create avd --name RealKLTest --package "$image" --device pixel_7 < <(printf 'no\n')
display_args=(-no-window)
if [[ "${REALKL_ANDROID_DISPLAY:-headless}" == x11 ]]; then
    : "${DISPLAY:?X11 presentation requires a display}"
    display_args=()
fi
"$sdk/emulator/emulator" -avd RealKLTest -accel on "${display_args[@]}" -no-audio -no-metrics -no-boot-anim -no-snapshot -gpu "${REALKL_ANDROID_GPU:-swiftshader}" -cores 2 -memory 3072 > "$evidence/emulator.txt" 2>&1 &
emulator_pid=$!
adb=("$sdk/platform-tools/adb" -s emulator-5554)
finish() {
    timeout 15s "${adb[@]}" logcat -d -t 800 > "$evidence/logcat.txt" 2>&1 || true
    kill "$emulator_pid" 2>/dev/null || true
}
trap finish EXIT
timeout 90s "${adb[@]}" wait-for-device
for attempt in $(seq 1 65); do
    boot="$(timeout 8s "${adb[@]}" shell getprop sys.boot_completed | tr -d '\r' || true)"
    if [[ "$boot" == 1 ]]; then break; fi
    sleep 5
done
if [[ "$boot" != 1 ]]; then
    echo "Android API $REALKL_ANDROID_API never completed boot" >&2
    tail -40 "$evidence/emulator.txt" >&2
    exit 1
fi
test "$("${adb[@]}" shell getprop ro.build.version.sdk | tr -d '\r')" = "$REALKL_ANDROID_API"
"${adb[@]}" shell 'getprop ro.build.version.release; getprop ro.product.cpu.abilist; getconf PAGE_SIZE; wm size' | tee "$evidence/guest.txt"
if ! sed -n '2p' "$evidence/guest.txt" | tr ',' '\n' | grep -Fxq "$abi"; then
    echo "The Android API $REALKL_ANDROID_API guest does not support APK ABI $abi" >&2
    exit 1
fi
shopt -s nullglob
candidates=("$evidence"/release/RealKL-v*-"$apk_arch".apk)
test "${#candidates[@]}" -eq 1
apk="${candidates[0]}"
package=com.realkl.citylife
baseline="$evidence/release/RealKL-upgrade-baseline-$apk_arch.apk"
install_args=(--streaming)
if [[ -f "$baseline" ]]; then
    "${adb[@]}" install --streaming "$baseline" | tee "$evidence/upgrade-baseline-install.txt"
    grep -q '^Success' "$evidence/upgrade-baseline-install.txt"
    "${adb[@]}" shell dumpsys package "$package" > "$evidence/upgrade-before.txt"
    grep -Eq 'versionCode=1( |$)' "$evidence/upgrade-before.txt"
    install_args+=(-r)
fi
for attempt in 1 2 3; do
    "${adb[@]}" shell cmd package list packages android > "$evidence/package-readiness.txt" 2>&1 || true
    if timeout 100s "${adb[@]}" install "${install_args[@]}" "$apk" 2>&1 | tee -a "$evidence/install.txt"; then
        break
    fi
    if ! tail -8 "$evidence/install.txt" | grep -Ei 'Broken pipe|device.*booting|offline|closed'; then
        break
    fi
    sleep 12
done
grep -q '^Success' "$evidence/install.txt"
if [[ -f "$baseline" ]]; then
    "${adb[@]}" shell dumpsys package "$package" > "$evidence/upgrade-after.txt"
    expected_name="$(basename "$apk" "-$apk_arch.apk")"
    expected_name="${expected_name#RealKL-v}"
    grep -Fq "versionName=$expected_name" "$evidence/upgrade-after.txt"
    upgraded_code="$(sed -nE 's/^[[:space:]]*versionCode=([0-9]+).*/\1/p' "$evidence/upgrade-after.txt" | head -1)"
    test "$upgraded_code" -gt 1
fi
activity="$package/com.godot.game.GodotAppLauncher"
"${adb[@]}" shell cmd connectivity airplane-mode enable
"${adb[@]}" shell svc wifi disable
"${adb[@]}" shell svc data disable
assert_offline() {
    local report="$1"
    for attempt in $(seq 1 12); do
        "${adb[@]}" shell 'settings get global airplane_mode_on; settings get global wifi_on; dumpsys connectivity | grep "Active default network:"' \
            | tr -d '\r' > "$report"
        if [[ "$(sed -n '1p' "$report")" == 1 && "$(sed -n '2p' "$report")" == 0 ]] \
            && grep -Eq '^ *Active default network: none$' "$report"; then
            cat "$report"
            return 0
        fi
        sleep 2
    done
    cat "$report" >&2
    echo 'Android still has a default network or failed to enter airplane mode.' >&2
    return 1
}
# The Android 17 ATD image can retain the mobile_data preference even without
# an active data network. Verify actual connectivity state instead.
assert_offline "$evidence/network-before-launch.txt"
# The emulator is disposable. Acknowledge the operating system's first-use
# tutorial before testing coordinates and capturing the game window.
"${adb[@]}" shell settings put secure immersive_mode_confirmations confirmed
"${adb[@]}" shell am start -W -n "$activity" | tee "$evidence/start.txt"
grep -q '^Status: ok' "$evidence/start.txt"
for attempt in $(seq 1 15); do
    pid="$("${adb[@]}" shell pidof "$package" | tr -d '\r' || true)"
    if [[ -n "$pid" ]]; then
        "${adb[@]}" logcat -d --pid "$pid" > "$evidence/app.txt"
        if grep -Eq 'Using Device|OpenGL API' "$evidence/app.txt"; then break; fi
    fi
    sleep 3
done
grep -Eq 'Using Device|OpenGL API' "$evidence/app.txt"
"${adb[@]}" shell dumpsys window windows > "$evidence/windows.txt"
if grep -Eq 'Window #[0-9]+ Window\{[^}]* ImmersiveModeConfirmation\}' "$evidence/windows.txt"; then
    "${adb[@]}" exec-out screencap -p > "$evidence/system-fullscreen-tutorial.png"
    read -r tutorial_x tutorial_y < <(python3 - "$evidence/system-fullscreen-tutorial.png" <<'PY'
import struct, sys
with open(sys.argv[1], "rb") as screenshot:
    width, height = struct.unpack(">II", screenshot.read(24)[16:24])
# Pixel 7 landscape's standard system dialog, measured from the observed
# confirmation screenshot. This branch is only used with that window present.
print(round(width * .709), round(height * .462))
PY
)
    "${adb[@]}" shell input tap "$tutorial_x" "$tutorial_y"
    "${adb[@]}" shell dumpsys window windows > "$evidence/windows-after-confirmation.txt"
fi
sleep 12
"${adb[@]}" exec-out screencap -p > "$evidence/title.png"
"${adb[@]}" shell dumpsys activity activities > "$evidence/activities.txt"
grep -E 'topResumedActivity|mResumedActivity' "$evidence/activities.txt" | grep -q "$package"
python3 - "$evidence/title.png" <<'PY'
import struct, sys
with open(sys.argv[1], 'rb') as screenshot:
    header = screenshot.read(24)
assert header[:8] == b'\x89PNG\r\n\x1a\n'
width, height = struct.unpack('>II', header[16:24])
assert width > height and height >= 540, (width, height)
print(f'Foreground landscape capture: {width} × {height}')
PY
if [[ "$(basename "$apk")" == RealKL-v0.2.* ]]; then
    read -r width height < <(python3 - "$evidence/title.png" <<'PY'
import struct, sys
with open(sys.argv[1], "rb") as screenshot:
    print(*struct.unpack(">II",screenshot.read(24)[16:24]))
PY
)
    for attempt in 1 2 3; do
        "${adb[@]}" shell input tap "$((300 * height / 1080))" "$((831 * height / 1080))"
        sleep 9
        "${adb[@]}" logcat -d --pid "$pid" > "$evidence/corridor-launch.txt"
        if grep -q 'REALKL_CORRIDOR_READY' "$evidence/corridor-launch.txt"; then break; fi
    done
    grep -q 'REALKL_CORRIDOR_READY' "$evidence/corridor-launch.txt"
    "${adb[@]}" exec-out screencap -p > "$evidence/corridor.png"
    pedal_x="$((width - 105 * height / 1080))"
    pedal_y="$((968 * height / 1080))"
    "${adb[@]}" shell input swipe "$pedal_x" "$pedal_y" "$pedal_x" "$pedal_y" 4300
    "${adb[@]}" logcat -d --pid "$pid" > "$evidence/corridor-driving.txt"
fi
if grep -Ei 'Program linking failed|active uniforms exceed|Could not initialize Vulkan|present to Vulkan queue|Fatal signal' \
    "$evidence/app.txt" "$evidence"/corridor-*.txt; then
    echo 'The observed application had a graphics failure.'
    exit 1
fi
if [[ -f "$evidence/corridor-driving.txt" ]]; then
    grep -q 'REALKL_CORRIDOR_MOVED' "$evidence/corridor-driving.txt"
    if cmp -s "$evidence/title.png" "$evidence/corridor.png"; then
        echo 'The menu and driving captures were identical.'
        exit 1
    fi
fi
assert_offline "$evidence/network-after-driving.txt"
"${adb[@]}" install --streaming -r "$apk" | tee "$evidence/same-version-reinstall.txt"
grep -q '^Success' "$evidence/same-version-reinstall.txt"

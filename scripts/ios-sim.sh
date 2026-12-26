#!/usr/bin/env bash
# On a Mac: builds the app, installs it in the iOS simulator and starts it. The log stays in the terminal; Ctrl-C ends it.
# Used instead of launchIPhoneSimulator alone, whose last step cannot find the Simulator app of newer Xcodes and says nothing.
#
#   scripts/ios-sim.sh                             build, install, start
#   scripts/ios-sim.sh --benchmark=all,portrait    the same, and hand this to the game (docs/ios-port/Benchmark.md)
#   scripts/ios-sim.sh --create                    make a simulator of the owner's phone, an iPhone 16 Pro, if there is none. Once for each Mac
#   scripts/ios-sim.sh --results                   copy the results of the benchmark to build/benchmark/simulator
#
# DEVICE="..."     which simulator, by name; default "iPhone 16 Pro". It is started if it is not running. Also what RoboVM builds for
# UDID=<id>        exactly this one, e.g. if two have the same name, or `booted`. `xcrun simctl list devices available` lists them
# SDK=26.5         the version of iOS to build for, if RoboVM does not find it by itself, and for --create
# SKIP_BUILD=1     start what was built last
# UI_TEST=1        the build for ios-uitests
#
# Used on a Mac with an iPhone 17 Pro. UNTESTED there: --create, whether its Xcode (27.2) has an iPhone 16 Pro at all, and finding one by its name.
set -euo pipefail
cd "$(dirname "$0")/.."
DEVICE="${DEVICE:-iPhone 16 Pro}"
# "    iPhone 16 Pro (<id>) (Shutdown)", and not the Max
find_simulator() {
    local name; name="$(printf %s "$DEVICE" | sed 's/[().]/\\&/g')"
    xcrun simctl list devices available | sed -nE "s/^ *$name \\(([0-9A-Fa-f-]{36})\\).*/\\1/p" | tail -1
}

if [ "${1:-}" = --create ]; then
    FOUND="$(find_simulator)"
    [ -z "$FOUND" ] || { echo "There is one already: $DEVICE $FOUND"; exit; }
    RUNTIME="$(xcrun simctl list runtimes | grep -E "^iOS ${SDK:-[0-9]}" | grep -oE 'com\.apple\.CoreSimulator\.SimRuntime\.iOS-[0-9-]+' | tail -1 || true)"
    [ -n "$RUNTIME" ] || { echo "No iOS ${SDK:-} for simulators here. See: xcrun simctl list runtimes" >&2; exit 1; }
    xcrun simctl create "$DEVICE" "com.apple.CoreSimulator.SimDeviceType.${DEVICE// /-}" "$RUNTIME" \
        || { echo "This Xcode may not know it. See: xcrun simctl list devicetypes" >&2; exit 1; }
    exit
fi

UDID="${UDID:-$(find_simulator)}"
[ -n "$UDID" ] || { echo "There is no simulator called $DEVICE. Make one with: scripts/ios-sim.sh --create" >&2; exit 1; }
BUNDLE="$(sed -n 's/^app\.id=//p' ios/robovm.properties)"

if [ "${1:-}" = --results ]; then
    mkdir -p build/benchmark/simulator
    cp -v "$(xcrun simctl get_app_container "$UDID" "$BUNDLE" data)"/Documents/Benchmarks/*.json build/benchmark/simulator/
    exit
fi

if [ "$UDID" != booted ]; then
    xcrun simctl boot "$UDID" 2>/dev/null || true  # fails if it is running already
    xcrun simctl bootstatus "$UDID"
fi

if [ "${SKIP_BUILD:-0}" != 1 ]; then
    ./gradlew --no-configuration-cache :ios:launchIPhoneSimulator \
        -Probovm.arch=arm64 -PiosSkipSigning=true \
        -Probovm.device.name="$DEVICE" ${SDK:+-Probovm.sdk.version="$SDK"} \
        $([ "${UI_TEST:-0}" = 1 ] && echo -PiosUiTestBuild=true)
fi
APP="$(ls -dt ios/build/default/robovm.tmp/*.app 2>/dev/null | head -1 || true)"
[ -n "$APP" ] || { echo "No app in ios/build/default/robovm.tmp. Did the build work?" >&2; exit 1; }

echo "Installing $APP"
xcrun simctl install "$UDID" "$APP"
exec xcrun simctl launch --console-pty --terminate-running-process "$UDID" "$BUNDLE" "$@"

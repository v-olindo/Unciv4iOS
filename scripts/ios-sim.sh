#!/usr/bin/env bash
# On a Mac: builds the app, installs it in the iOS simulator and starts it. The log stays in the terminal; Ctrl-C ends it.
# Used instead of launchIPhoneSimulator alone, whose last step cannot find the Simulator app of newer Xcodes and says nothing.
#
#   scripts/ios-sim.sh                             build, install, start
#   scripts/ios-sim.sh --benchmark=all,portrait    the same, and hand this to the game (docs/ios-port/Benchmark.md)
#   scripts/ios-sim.sh --results                   copy the results of the benchmark to build/benchmark/simulator
#
# UDID=<id>        which simulator; default: the one that is booted. `xcrun simctl list devices available` lists them
# SKIP_BUILD=1     start what was built last
# UI_TEST=1        the build for ios-uitests
# DEVICE=, SDK=    what to build for, e.g. DEVICE="iPhone 17 Pro" SDK=26.5, if RoboVM does not find a simulator by itself
#
# UNTESTED on a Mac as a script; the simctl commands in it were used there on 24 December 2026.
set -euo pipefail
cd "$(dirname "$0")/.."
UDID="${UDID:-booted}"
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
        -Probovm.skipLaunch=true -Probovm.arch=arm64 -PiosSkipSigning=true \
        ${DEVICE:+-Probovm.device.name="$DEVICE"} ${SDK:+-Probovm.sdk.version="$SDK"} \
        $([ "${UI_TEST:-0}" = 1 ] && echo -PiosUiTestBuild=true)
fi
APP="$(ls -dt ios/build/default/robovm.tmp/*.app 2>/dev/null | head -1)"
[ -n "$APP" ] || { echo "No app in ios/build/default/robovm.tmp. Did the build work?" >&2; exit 1; }

echo "Installing $APP"
xcrun simctl install "$UDID" "$APP"
exec xcrun simctl launch --console-pty --terminate-running-process "$UDID" "$BUNDLE" "$@"

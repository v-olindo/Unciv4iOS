#!/usr/bin/env bash
# On a Mac: builds the app for the owner's iPhone, signs it, installs it over the one that is there (saves stay) and starts it. Ctrl-C ends it.
# The phone has to be unlocked, in Developer Mode, and connected by cable or in the same network.
#
#   scripts/ios-device.sh --ipa                    only build and sign, and check the signature. Touches no phone
#   scripts/ios-device.sh                          build, install, start
#   scripts/ios-device.sh --benchmark=all          the same, and hand this to the game (docs/ios-port/Benchmark.md)
#   scripts/ios-device.sh --results                copy the results of the benchmark to build/benchmark/device
#
# TEAM=<id>        Apple's team id, which must not get into the repository. Not needed if ~/.gradle/gradle.properties has a teamID
# SKIP_BUILD=1     start what is installed
# DEVICE="..."     which phone, by the name of its model; default "iPhone 16 Pro". DEVICE_ID=<identifier> takes exactly one:
#                  `xcrun devicectl list devices` lists them
# DEVICECTL_CHILD_<NAME>=<value> gives the app a variable, e.g. DEVICECTL_CHILD_GC_FREE_SPACE_DIVISOR=8
#
# UNTESTED, except for what --ipa does: that built and verified an app for the owner's phone on 25 December 2026.
set -euo pipefail
cd "$(dirname "$0")/.."
DEVICE="${DEVICE:-iPhone 16 Pro}"
BUNDLE="$(sed -n 's/^app\.id=//p' ios/robovm.properties)"
BUILD=(./gradlew --no-configuration-cache -Probovm.arch=arm64 -Probovm.archs=arm64 -PiosSkipSigning=false ${TEAM:+-PteamID="$TEAM"})

# Sets APP to what was built and signed just now. Never what lies in robovm.tmp: that may be for the simulator
build() {
    local before ipa; before="$(mktemp)"
    "${BUILD[@]}" :ios:createIPA
    ipa="$(find ios/build -name '*.ipa' -newer "$before" | head -1)"
    rm -f "$before"
    # Nothing new if nothing has changed since the last time
    [ -n "$ipa" ] || ipa="$(find ios/build -name '*.ipa' -print0 | xargs -0 ls -t 2>/dev/null | head -1 || true)"
    [ -n "$ipa" ] || { echo "No IPA in ios/build. Did the build work?" >&2; exit 1; }
    UNPACKED="$(mktemp -d)"
    unzip -q "$ipa" -d "$UNPACKED"
    APP="$(ls -d "$UNPACKED"/Payload/*.app)"
    codesign --verify --deep --strict "$APP"
    echo "Built, and the signature is good: $ipa"
}

if [ "${1:-}" = --ipa ]; then
    build
    rm -rf "$UNPACKED"
    exit
fi

find_phone() {
    local list; list="$(mktemp)"
    xcrun devicectl list devices --quiet --json-output "$list" >/dev/null
    python3 - "$list" "$DEVICE" <<'P'
import json, sys
for device in json.load(open(sys.argv[1]))["result"]["devices"]:
    if device.get("hardwareProperties", {}).get("marketingName") == sys.argv[2]:
        print(device["identifier"])
        break
P
    rm -f "$list"
}
DEVICE_ID="${DEVICE_ID:-$(find_phone)}"
[ -n "$DEVICE_ID" ] || { echo "No $DEVICE is paired with this Mac. See: xcrun devicectl list devices" >&2; exit 1; }

if [ "${1:-}" = --results ]; then
    mkdir -p build/benchmark/device
    xcrun devicectl device copy from --device "$DEVICE_ID" --domain-type appDataContainer --domain-identifier "$BUNDLE" \
        --source Documents/Benchmarks --destination build/benchmark/device
    find build/benchmark/device -name '*.json'
    exit
fi

if [ "${SKIP_BUILD:-0}" != 1 ]; then
    # Not launchIOSDevice, which does all of it in one: this way a failure tells which step it was, and SKIP_BUILD starts the app in the same way
    build
    echo "Installing"
    xcrun devicectl device install app --device "$DEVICE_ID" "$APP"
    rm -rf "$UNPACKED"
fi
# In this form RoboVM does it too
if [ $# = 0 ]; then exec xcrun devicectl device process launch --device "$DEVICE_ID" --console --terminate-existing "$BUNDLE"
else exec xcrun devicectl device process launch --device "$DEVICE_ID" --console --terminate-existing "$BUNDLE" -- "$@"; fi

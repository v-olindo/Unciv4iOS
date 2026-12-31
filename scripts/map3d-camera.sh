#!/usr/bin/env bash
# Photographs and times places of the 3D map in the real game, always from the same spot, in an iPhone-16-Pro-shaped window.
#
#   scripts/map3d-camera.sh <showcase.txt or saved game> <orders.txt>
#
# The first file describes the map (see ShowcaseMaker.kt), the second what to look at (see MapCamera.kt, both in tests/).
# Overwrites the autosave of the desktop build. Needs Xvfb and ImageMagick. CAMERA_SCALE: pixels per point, default 2.
# CAMERA_WIDTH and CAMERA_HEIGHT: another window than 874x402 points.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SPEC="$(realpath "$1")"; ORDERS="$(realpath "$2")"
SCALE="${CAMERA_SCALE:-2}"; W=$((${CAMERA_WIDTH:-874} * SCALE)); H=$((${CAMERA_HEIGHT:-402} * SCALE)); D="${CAMERA_DISPLAY:-:98}"
WORK="$(mktemp -d)"; trap 'kill "${XVFB:-}" 2>/dev/null || true; rm -rf "$WORK"' EXIT
cat > "$WORK/cp.gradle" <<'G'
allprojects { afterEvaluate {
    if (path == ":tests" || path == ":desktop") tasks.register("cameraClasspath") {
        def set = project.path == ":tests" ? sourceSets.test : sourceSets.main
        def paths = set.runtimeClasspath
        def out = new File(System.getenv("CAMERA_CP") + project.path.replace(":", "-"))
        dependsOn(paths)
        doLast { out.text = paths.asPath }
    }
} }
G
cd "$ROOT"
# A saved game instead of a description, for instance from LateGameMaker
MAKE=(:tests:test --tests '*ShowcaseMaker*' --rerun)
# (compressed or not)
if ! grep -qa "^size " "$SPEC"; then MAKE=(); mkdir -p android/assets/SaveFiles; cp "$SPEC" android/assets/SaveFiles/Autosave; fi
SHOWCASE_SPEC="$SPEC" SHOWCASE_OUT="$ROOT/android/assets/SaveFiles/Autosave" CAMERA_CP="$WORK/cp" \
    ./gradlew -q --no-configuration-cache -I "$WORK/cp.gradle" :desktop:cameraClasspath :tests:cameraClasspath "${MAKE[@]}" >"$WORK/log" 2>&1 || { grep -v "^Picked up" "$WORK/log"; exit 1; }
python3 - "$ROOT/android/assets/GameSettings.json" $W $H <<'P'
import json, os, sys
path = sys.argv[1]
s = json.load(open(path)) if os.path.exists(path) else {}
s.update(windowState={"width": int(sys.argv[2]), "height": int(sys.argv[3])}, screenSize="Small", language="English", map3d=True, map3dAmbientFps=0, showTutorials=False, rewardMoments="Off")
json.dump(s, open(path, "w"))
P
Xvfb "$D" -screen 0 "${W}x${H}x24" >/dev/null 2>&1 & XVFB=$!
sleep 1
cd android/assets
# As in ui-sim.sh: the notch is at the top of an upright phone
if [ "$W" -gt "$H" ]; then INSETS="$((62 * SCALE)),0,$((62 * SCALE)),$((21 * SCALE))"; else INSETS="0,$((62 * SCALE)),0,$((34 * SCALE))"; fi
DISPLAY="$D" timeout "${CAMERA_TIMEOUT:-300}" java -cp "$(cat "$WORK/cp-tests"):$(cat "$WORK/cp-desktop")" -Dunciv.safeInsets="$INSETS" -Dunciv.simulateMobile=true \
    com.unciv.ui.screens.worldscreen.map3d.MapCamera "$ORDERS" 2>&1 | grep -E "^TIME|^TAPS|Exception|Error|at com.unciv" || true

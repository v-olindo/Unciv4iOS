#!/usr/bin/env bash
# Run the desktop build in a headless, iPhone-shaped window and drive it with xdotool.
# Meant for Linux cloud/CI sessions (needs Xvfb, xdotool, ImageMagick). Final checks still belong on the iOS simulator.
#
#   scripts/ui-sim.sh start [landscape|portrait]   launch (default landscape, iPhone 16: 852x393 pt)
#   scripts/ui-sim.sh start [ipad|ipad-portrait]   iPad: 1024x768 pt or 768x1024 pt
#   scripts/ui-sim.sh shot <file.png>              screenshot the window
#   scripts/ui-sim.sh click <x> <y>                tap at screenshot pixel coordinates (origin top-left)
#   scripts/ui-sim.sh drag <x1> <y1> <x2> <y2>     press, move, release (pan the map, scroll lists)
#   scripts/ui-sim.sh scroll <x> <y> <up|down> [n] mouse-wheel n notches at a point
#   scripts/ui-sim.sh type <text>                  type text into the focused field
#   scripts/ui-sim.sh key <keysym>                 press a key, e.g. Escape, Return, BackSpace
#   scripts/ui-sim.sh stop                         stop the app and the virtual display
#
# UI_SIM_SCALE (default 2) renders at that many pixels per iOS point, like a Retina screen. Unciv lays out
# against a fixed virtual height, so the layout is the same at any scale; only sharpness changes.
# Safe-area insets are emulated (see DesktopDisplay), so layout around the notch and home bar can be checked.
# Touch-specific behaviour (multi-touch, pinch, long-press timing) is not emulated.
# UI_SIM_MOBILE (default 1) makes the app behave like on iOS/Android where the code asks GUI.isTouchPlatform:
# no keyboard-shortcut badges, "tap" instead of "click" in tutorial tasks. Use UI_SIM_MOBILE=0 for desktop behaviour.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STATE="${UI_SIM_STATE:-${TMPDIR:-/tmp}/unciv-ui-sim}"
DISPLAY_NUM="${UI_SIM_DISPLAY:-:99}"
export DISPLAY="$DISPLAY_NUM"
mkdir -p "$STATE"

window_id() { xdotool search --sync --name '^Unciv$' | head -1; }

start() {
    local orientation="${1:-landscape}" width height insets
    local scale="${UI_SIM_SCALE:-2}" l t r b mobile=true tablet=false
    [ "${UI_SIM_MOBILE:-1}" = 0 ] && mobile=false
    case "$orientation" in
        landscape) width=852; height=393; l=59; t=0;  r=59; b=21 ;;
        portrait)  width=393; height=852; l=0;  t=59; r=0;  b=34 ;;
        ipad)          width=1024; height=768;  l=0; t=24; r=0; b=20 ;;
        ipad-portrait) width=768;  height=1024; l=0; t=24; r=0; b=20 ;;
        *) echo "size must be landscape, portrait, ipad or ipad-portrait" >&2; exit 2 ;;
    esac
    case "$orientation" in ipad*) tablet=true ;; esac
    width=$((width * scale)); height=$((height * scale))
    insets="$((l * scale)),$((t * scale)),$((r * scale)),$((b * scale))"
    stop >/dev/null 2>&1 || true

    # Window size comes from the (git-ignored) desktop settings file; ScreenSize.Small is the iOS default.
    python3 - "$ROOT/android/assets/GameSettings.json" "$width" "$height" <<'EOF'
import json, os, sys
path, w, h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
s = json.load(open(path)) if os.path.exists(path) else {}
s.update(windowState={"width": w, "height": h}, screenSize="Small")
s.setdefault("language", "English")
json.dump(s, open(path, "w"))
EOF

    Xvfb "$DISPLAY_NUM" -screen 0 "${width}x${height}x24" >"$STATE/xvfb.log" 2>&1 &
    echo $! >"$STATE/xvfb.pid"
    sleep 1
    (cd "$ROOT" && exec ./gradlew --console=plain :desktop:run -PsafeInsets="$insets" -PsimulateMobile="$mobile" -PsimulateTablet="$tablet") >"$STATE/app.log" 2>&1 &
    echo $! >"$STATE/app.pid"

    echo "Waiting for the Unciv window (log: $STATE/app.log)..."
    local wid
    wid="$(timeout 300 bash -c "until xdotool search --name '^Unciv$' 2>/dev/null | head -1 | grep .; do sleep 2; done")" \
        || { echo "Window did not appear; see $STATE/app.log" >&2; exit 1; }
    xdotool windowmove "$wid" 0 0
    sleep 8  # let the first screen finish loading
    echo "Ready: ${width}x${height} px ($orientation at ${scale}x), safe insets $insets"
}

shot() { import -window "$(window_id)" "${1:?file.png}"; echo "$1"; }

click() { xdotool mousemove --window "$(window_id)" "$1" "$2" click 1; sleep "${UI_SIM_SETTLE:-1}"; }

drag() {
    local wid; wid="$(window_id)"
    xdotool mousemove --window "$wid" "$1" "$2" mousedown 1
    for i in 1 2 3 4 5 6 7 8 9 10; do
        xdotool mousemove --window "$wid" $(( $1 + ($3 - $1) * i / 10 )) $(( $2 + ($4 - $2) * i / 10 )); sleep 0.03
    done
    xdotool mouseup 1; sleep "${UI_SIM_SETTLE:-1}"
}

scroll() {
    local button=4; [ "$3" = down ] && button=5
    xdotool mousemove --window "$(window_id)" "$1" "$2" click --repeat "${4:-1}" --delay 50 "$button"
    sleep "${UI_SIM_SETTLE:-1}"
}

stop() {
    for name in app xvfb; do
        if [ -f "$STATE/$name.pid" ]; then kill "$(cat "$STATE/$name.pid")" 2>/dev/null || true; rm -f "$STATE/$name.pid"; fi
    done
    pkill -f 'com.unciv.app.desktop.DesktopLauncher' 2>/dev/null || true
    echo "Stopped"
}

cmd="${1:-}"; shift || true
case "$cmd" in
    start) start "$@" ;;
    shot) shot "$@" ;;
    click) click "$@" ;;
    drag) drag "$@" ;;
    scroll) scroll "$@" ;;
    type) xdotool type --delay 30 "$*"; sleep "${UI_SIM_SETTLE:-1}" ;;
    key) xdotool key "$@"; sleep "${UI_SIM_SETTLE:-1}" ;;
    stop) stop ;;
    *) sed -n '2,21p' "$0"; exit 2 ;;
esac

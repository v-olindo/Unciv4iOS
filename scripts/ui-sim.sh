#!/usr/bin/env bash
# Run the desktop build in a headless, iPhone-shaped window and drive it with xdotool.
# Meant for Linux cloud/CI sessions (needs Xvfb, xdotool, ImageMagick). Final checks still belong on the iOS simulator.
#
#   scripts/ui-sim.sh start [landscape|portrait]   launch (default landscape): the owner's iPhone 16 Pro, 874x402 pt or
#                                                  402x874 pt, safe insets 62 at the sides or top, home bar 21 or 34
#   scripts/ui-sim.sh start [16|16-portrait]       iPhone 16: 852x393 pt or 393x852 pt, insets 59
#   scripts/ui-sim.sh start [ipad|ipad-portrait]   iPad: 1024x768 pt or 768x1024 pt
#   scripts/ui-sim.sh shot <file.png>              screenshot the window
#   scripts/ui-sim.sh click <x> <y>                tap at screenshot pixel coordinates (origin top-left)
#   scripts/ui-sim.sh drag <x1> <y1> <x2> <y2>     press, move, release (pan the map, scroll lists)
#   scripts/ui-sim.sh scroll <x> <y> <up|down> [n] mouse-wheel n notches at a point
#   scripts/ui-sim.sh type <text>                  type text into the focused field
#   scripts/ui-sim.sh key <keysym>                 press a key, e.g. Escape, Return, BackSpace
#   scripts/ui-sim.sh record <file.gif> <seconds> [x y w h] [width]
#                                                  animated GIF of a part of the window, at true speed (12.5 frames a second),
#                                                  scaled to a width (default 480). Blocks; to record a move or an attack,
#                                                  start it with & and click while it runs. Needs ffmpeg.
#   scripts/ui-sim.sh stop                         stop the app and the virtual display
#
# Sims run side by side: each checkout (or each UI_SIM_ID) gets its own state directory and the first free X display
# from :99 up, which later commands read from that directory. UI_SIM_DISPLAY=:100 asks for one in particular; `start`
# refuses a display that someone else's X server holds. `stop` ends only this sim. They still share android/assets, so
# GameSettings.json and saves are common: start them one after the other, as each start writes its window size there.
#
# UI_SIM_SCALE (default 2) renders at that many pixels per iOS point, like a Retina screen. Unciv lays out
# against a fixed virtual height, so the layout is the same at any scale; only sharpness changes.
# Safe-area insets are emulated (see DesktopDisplay), so layout around the notch and home bar can be checked.
# Touch-specific behaviour (multi-touch, pinch, long-press timing) is not emulated.
# UI_SIM_LOW_POWER=1 behaves like iOS in Low Power Mode: nothing on screen moves by itself.
# UI_SIM_MOBILE (default 1) makes the app behave like on iOS/Android where the code asks GUI.isTouchPlatform:
# no keyboard-shortcut badges, "tap" instead of "click" in tutorial tasks. Use UI_SIM_MOBILE=0 for desktop behaviour.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ -n "${UI_SIM_STATE:-}" ]; then STATE="$UI_SIM_STATE"
elif [ -n "${UI_SIM_DISPLAY:-}" ]; then STATE="${TMPDIR:-/tmp}/unciv-ui-sim${UI_SIM_DISPLAY#:}"
else STATE="${TMPDIR:-/tmp}/unciv-ui-sim-$(printf '%s' "${UI_SIM_ID:-$ROOT}" | cksum | cut -d' ' -f1)"
fi
mkdir -p "$STATE"

use_display() {
    DISPLAY_NUM="$1"
    export DISPLAY="$DISPLAY_NUM"
    # Marks the app's command line, so that stop finds this sim's app and no other
    SIM_ID="$(printf '%s %s' "$STATE" "$DISPLAY_NUM" | cksum | cut -d' ' -f1)"
}
use_display "${UI_SIM_DISPLAY:-$(cat "$STATE/display" 2>/dev/null || echo :99)}"

# A live X server holds the display. A lock left by a dead one does not count.
in_use() {
    local lock="/tmp/.X${1#:}-lock" pid
    [ -f "$lock" ] || return 1
    pid="$(tr -dc '0-9' <"$lock")"
    [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null
}

# Starts our X server on $1. Fails if another one has it, also one that took it just now
claim_display() {
    in_use "$1" && return 1
    Xvfb "$1" -screen 0 "${2}x${3}x24" >"$STATE/xvfb.log" 2>&1 &
    local pid=$!
    sleep 1
    kill -0 "$pid" 2>/dev/null || return 1
    echo "$pid" >"$STATE/xvfb.pid"
    echo "$1" >"$STATE/display"
    use_display "$1"
}

window_id() { xdotool search --sync --name '^Unciv$' | head -1; }

start() {
    local orientation="${1:-landscape}" width height insets
    local scale="${UI_SIM_SCALE:-2}" l t r b mobile=true tablet=false
    [ "${UI_SIM_MOBILE:-1}" = 0 ] && mobile=false
    case "$orientation" in
        landscape|pro)          width=874; height=402; l=62; t=0;  r=62; b=21 ;;
        portrait|pro-portrait)  width=402; height=874; l=0;  t=62; r=0;  b=34 ;;
        16)            width=852; height=393; l=59; t=0;  r=59; b=21 ;;
        16-portrait)   width=393; height=852; l=0;  t=59; r=0;  b=34 ;;
        ipad)          width=1024; height=768;  l=0; t=24; r=0; b=20 ;;
        ipad-portrait) width=768;  height=1024; l=0; t=24; r=0; b=20 ;;
        *) echo "size must be landscape, portrait, 16, 16-portrait, ipad or ipad-portrait" >&2; exit 2 ;;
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

    if [ -n "${UI_SIM_DISPLAY:-}" ]; then
        claim_display "$UI_SIM_DISPLAY" "$width" "$height" \
            || { echo "Display $UI_SIM_DISPLAY is in use by another X server; pick another or leave UI_SIM_DISPLAY unset" >&2; exit 1; }
    else
        local n=99
        until claim_display ":$n" "$width" "$height"; do
            n=$((n + 1))
            [ "$n" -lt 130 ] || { echo "No free display between :99 and :129; see $STATE/xvfb.log" >&2; exit 1; }
        done
    fi
    (cd "$ROOT" && exec ./gradlew --console=plain :desktop:run -PsimId="$SIM_ID" -PsafeInsets="$insets" -PsimulateMobile="$mobile" -PsimulateTablet="$tablet" -PlowPowerMode="$([ "${UI_SIM_LOW_POWER:-0}" = 1 ] && echo true || echo false)" -PrecordOrder="$STATE/record") >"$STATE/app.log" 2>&1 &
    echo $! >"$STATE/app.pid"

    echo "Waiting for the Unciv window (log: $STATE/app.log)..."
    rm -f "$STATE/record"
    local wid
    wid="$(timeout 300 bash -c "until xdotool search --name '^Unciv$' 2>/dev/null | head -1 | grep .; do sleep 2; done")" \
        || { echo "Window did not appear; see $STATE/app.log" >&2; exit 1; }
    xdotool windowmove "$wid" 0 0
    sleep 8  # let the first screen finish loading
    echo "Display $DISPLAY_NUM, state $STATE"
    echo "Ready: ${width}x${height} px ($orientation at ${scale}x), safe insets $insets"
}

shot() { import -window "$(window_id)" "${1:?file.png}"; echo "$1"; }

record() {
    local out="${1:?file.gif}" seconds="${2:-8}" size
    size="$(xdotool getwindowgeometry --shell "$(window_id)")"
    local x="${3:-0}" y="${4:-0}" w="${5:-$(sed -n 's/^WIDTH=//p' <<<"$size")}" h="${6:-$(sed -n 's/^HEIGHT=//p' <<<"$size")}" width="${7:-480}"
    # The game draws 25 steps a second, every other one is kept
    echo "$(python3 -c "print(int($seconds * 25))") 2 $x $y $w $h $STATE/record.raw" >"$STATE/record.new"
    mv "$STATE/record.new" "$STATE/record"
    xdotool mousemove_relative 1 0  # wakes up a game that draws on demand
    timeout 900 bash -c "while [ -e '$STATE/record' ]; do sleep 0.3; done" || { echo "Recording did not finish; see $STATE/app.log" >&2; exit 1; }
    ffmpeg -v error -y -f rawvideo -pix_fmt rgba -s "${w}x$h" -r 12.5 -i "$STATE/record.raw" -vf \
        "vflip,format=rgb24,scale=$width:-2:flags=lanczos,split[a][b];[a]palettegen=stats_mode=full:max_colors=${UI_SIM_COLORS:-160}[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" "$out"
    rm -f "$STATE/record.raw"
    echo "$out ($(du -k "$out" | cut -f1) KB)"
}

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
    # The app is a child of the Gradle daemon, not of the client in app.pid. End it first, while it has a display
    local app="-Dunciv\.simId=$SIM_ID( |\$)"
    pkill -f -- "$app" 2>/dev/null || true
    for _ in 1 2 3 4 5 6; do pgrep -f -- "$app" >/dev/null || break; sleep 0.5; done
    pkill -9 -f -- "$app" 2>/dev/null || true  # it can hang while shutting down
    for name in app xvfb; do
        if [ -f "$STATE/$name.pid" ]; then kill "$(cat "$STATE/$name.pid")" 2>/dev/null || true; rm -f "$STATE/$name.pid"; fi
    done
    rm -f "$STATE/display"  # someone else may take that display next
    echo "Stopped"
}

cmd="${1:-}"; shift || true
# Never drive whatever happens to be on :99
case "$cmd" in shot|click|drag|scroll|type|key|record)
    [ -n "${UI_SIM_DISPLAY:-}" ] || [ -f "$STATE/display" ] || { echo "No sim is running here: start one first" >&2; exit 1; } ;;
esac
case "$cmd" in
    start) start "$@" ;;
    shot) shot "$@" ;;
    record) record "$@" ;;
    click) click "$@" ;;
    drag) drag "$@" ;;
    scroll) scroll "$@" ;;
    type) xdotool type --delay 30 "$*"; sleep "${UI_SIM_SETTLE:-1}" ;;
    key) xdotool key "$@"; sleep "${UI_SIM_SETTLE:-1}" ;;
    stop) stop ;;
    *) sed -n '2,26p' "$0"; exit 2 ;;
esac

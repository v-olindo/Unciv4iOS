#!/usr/bin/env bash
# Runs the game's benchmark without a screen, in a window shaped like the owner's iPhone 16 Pro, and prints what it measured.
# Exit code: 0 all within budget (warnings included), 1 over budget or a scene failed, 2 it did not run. See docs/ios-port/Benchmark.md.
#
#   scripts/benchmark.sh [landscape|portrait] [options]
#
# Options are those of the game, separated by commas, e.g. `all`, `economy,full`, `scenes=early+late-near`, `frames=20`.
# Default: 10 frames per camera path and a step of 50 ms, as software rendering takes up to a second for a frame; the paths stay the same.
#
# BENCHMARK_OUT     where the result, a picture of the results screen and the log go (default build/benchmark/<orientation>)
# BENCHMARK_SHADERS a folder for the source of every shader the game compiles, for scripts/check-shaders.py
# BENCHMARK_SCALE   pixels per point, default 3 as on the phone. The 3D map draws more the more pixels a thing has: at 1 its cities come out
#                   with a quarter of the triangles. 1 is much quicker, to see whether something works at all; its verdicts say nothing.
#
# BENCHMARK_JAVA    more options for Java, e.g. -XX:-UseCompressedOops: references of 8 bytes, as on an iPhone
#
# Settings and saves of the desktop build are not touched. Runs can go side by side, but then take longer. Needs Xvfb and ImageMagick.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ORIENTATION=landscape
case "${1:-}" in landscape|portrait) ORIENTATION="$1"; shift ;; esac
OPTIONS="${1:-}"
case "$OPTIONS" in *frames=*) ;; *) OPTIONS="$OPTIONS,frames=10" ;; esac
case "$OPTIONS" in *step=*) ;; *) OPTIONS="$OPTIONS,step=50" ;; esac
SCALE="${BENCHMARK_SCALE:-3}"
OUT="$(realpath -m "${BENCHMARK_OUT:-$ROOT/build/benchmark/$ORIENTATION}")"

# The notch is at the side of a phone that lies, and at the top of one that stands
case "$ORIENTATION" in
    landscape) W=874; H=402; L=62; T=0;  R=62; B=21 ;;
    portrait)  W=402; H=874; L=0;  T=62; R=0;  B=34 ;;
esac
W=$((W * SCALE)); H=$((H * SCALE)); INSETS="$((L * SCALE)),$((T * SCALE)),$((R * SCALE)),$((B * SCALE))"

DATA="$(mktemp -d)"
mkdir -p "$OUT"; rm -f "$OUT"/benchmark-*.json
cleanup() {
    [ -z "${APP:-}" ] || kill "$APP" 2>/dev/null || true
    [ -z "${XVFB:-}" ] || kill "$XVFB" 2>/dev/null || true
    rm -rf "$DATA"
}
trap cleanup EXIT

cd "$ROOT"
cat > "$DATA/classpath.gradle" <<'G'
allprojects { afterEvaluate {
    if (path == ":desktop") tasks.register("benchmarkClasspath") {
        def paths = sourceSets.main.runtimeClasspath
        def out = new File(System.getenv("BENCHMARK_CP"))
        dependsOn(paths)
        doLast { out.text = paths.asPath }
    }
} }
G
BENCHMARK_CP="$DATA/classpath" ./gradlew -q --console=plain --no-configuration-cache -I "$DATA/classpath.gradle" :desktop:benchmarkClasspath >"$OUT/build.log" 2>&1 \
    || { cat "$OUT/build.log"; echo "The build failed" >&2; exit 2; }
# A copy of what was built, so that building something else meanwhile does no harm
CLASSPATH=""; N=0
while read -r ENTRY; do
    case "$ENTRY" in "$ROOT"/*)
        [ -e "$ENTRY" ] || continue
        N=$((N + 1)); mkdir "$DATA/built$N"; cp -r "$ENTRY" "$DATA/built$N/"; ENTRY="$DATA/built$N/$(basename "$ENTRY")" ;;
    esac
    CLASSPATH="$CLASSPATH:$ENTRY"
done < <(tr ':' '\n' <"$DATA/classpath"; echo)
# ScreenSize.Small is the default on iOS
echo "{\"windowState\":{\"width\":$W,\"height\":$H},\"screenSize\":\"Small\",\"language\":\"English\"}" >"$DATA/GameSettings.json"

COMMIT="$(git rev-parse HEAD)$(git diff --quiet HEAD -- . ':!docs' && echo "" || echo "-changed")"
rm -f "$DATA/display"
Xvfb -displayfd 3 -screen 0 "${W}x${H}x24" 3>"$DATA/display" >/dev/null 2>&1 & XVFB=$!
for _ in $(seq 50); do [ -s "$DATA/display" ] && break; sleep 0.1; done
[ -s "$DATA/display" ] || { echo "Xvfb did not start" >&2; exit 2; }
DISPLAY=":$(cat "$DATA/display")"; export DISPLAY

SHADERS=(); [ -z "${BENCHMARK_SHADERS:-}" ] || SHADERS=("-Dunciv.dumpShaders=$(realpath -m "$BENCHMARK_SHADERS")")
# A fixed amount of memory, or Java would take what the machine has and the figures would depend on it
(cd android/assets && exec java -Xmx2g ${BENCHMARK_JAVA:-} -cp "${CLASSPATH#:}" -Dunciv.safeInsets="$INSETS" -Dunciv.simulateMobile=true "${SHADERS[@]}" \
    -Dunciv.commit="$COMMIT" -Dunciv.buildDate="$(date -u +%Y-%m-%dT%H:%MZ)" -Dunciv.benchmarkFolder="$OUT" \
    com.unciv.app.desktop.DesktopLauncher --data-dir="$DATA" "--benchmark=$OPTIONS,exit,shot=1") >"$OUT/app.log" 2>&1 & APP=$!

SHOT=""
DEADLINE=$((SECONDS + ${BENCHMARK_TIMEOUT:-5400}))
while kill -0 "$APP" 2>/dev/null; do
    if [ -z "$SHOT" ] && grep -q "\[Benchmark\] finished" "$OUT/app.log"; then
        grep -q "finished: FAIL, it did not start" "$OUT/app.log" && break
        sleep 5; import -window root "$OUT/results.png" 2>/dev/null || true; SHOT=done
    fi
    [ "$SECONDS" -lt "$DEADLINE" ] || { echo "Still running after ${BENCHMARK_TIMEOUT:-5400} s, giving up" >&2; break; }
    sleep 0.5
done

RESULT="$(ls -t "$OUT"/benchmark-*.json 2>/dev/null | head -1)"
[ -n "$RESULT" ] || { tail -30 "$OUT/app.log"; echo "No result, see $OUT/app.log" >&2; exit 2; }
CODE=0; python3 "$ROOT/scripts/benchmark-table.py" "$RESULT" || CODE=$?
if grep -q "Uncaught throwable\|^Exception in thread" "$OUT/app.log"; then
    echo "THE GAME REPORTED AN ERROR, see $OUT/app.log:"; grep -m3 "Uncaught throwable\|^Exception in thread" "$OUT/app.log" | cut -c1-300; CODE=1
fi
exit $CODE

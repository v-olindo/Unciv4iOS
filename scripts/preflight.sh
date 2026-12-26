#!/usr/bin/env bash
# All that can be checked without an Apple device, before anybody is told that a build is ready to be installed.
#
#   scripts/preflight.sh [--quick] [compare-with.json]
#
#   1. unit tests; LocalModTransferServerTest may fail where the network of the machine does not allow what it does
#   2. the static check that RoboVM knows all classes and methods that are used (:ios:verifyRoboVmApiCompatibility)
#   3. the benchmark in landscape and portrait, in Economy, Balanced and Full, against its budgets
#   4. the same games and screens four times in a row: nothing may be left behind each time
#   5. every shader the game compiled meanwhile, with compilers for GLSL ES (scripts/check-shaders.py)
# Takes some 40 minutes on 4 cores, most of it the benchmark: run it in the background, with a time limit above half an hour.
# --quick: the benchmark in Balanced only, and replays of turns cut short. compare-with.json: a landscape result from before, regressions fail the check.
#
# Exit code 0 only if all of it passed. Logs and results: build/preflight. What it cannot tell is in docs/ios-port/Benchmark.md.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT"
OUT="$ROOT/build/preflight"; rm -rf "$OUT"; mkdir -p "$OUT"
QUALITIES=all; COMPARE=""
for ARGUMENT in "$@"; do case "$ARGUMENT" in --quick) QUALITIES=balanced,replay=60 ;; *) COMPARE="$(realpath "$ARGUMENT")" || exit 2 ;; esac; done
FAILED=0
SUMMARY=()
result() { SUMMARY+=("$1  $2"); echo "== $1  $2"; [ "$1" = PASS ] || FAILED=1; }

[ -z "$(git status --porcelain -- . ':!docs' | grep -v '^??')" ] || echo "Note: there are changes that are not committed"

echo "== Unit tests and the check for iOS ($(date +%H:%M))"
./gradlew --console=plain --continue :tests:test >"$OUT/tests.log" 2>&1; CODE=$?
python3 - "$ROOT/tests/build/test-results/test" "$CODE" >"$OUT/tests.txt" <<'P'
import glob, sys, xml.etree.ElementTree as tree
KNOWN = "LocalModTransferServerTest"
total, skipped, failed = 0, 0, []
for path in glob.glob(sys.argv[1] + "/*.xml"):
    for case in tree.parse(path).getroot().iter("testcase"):
        total += 1
        skipped += case.find("skipped") is not None
        if case.find("failure") is not None or case.find("error") is not None:
            failed.append(case.get("classname").split(".")[-1] + "." + case.get("name"))
known = [it for it in failed if it.startswith(KNOWN)]
others = [it for it in failed if it not in known]
print(f"{total} tests, {skipped} skipped, {len(others)} failed" + (f", and {len(known)} in {KNOWN}, which depends on the machine" if known else ""))
for it in others: print("  failed:", it)
# Gradle failing without a failed test: it did not compile, or the tests ended early
sys.exit(1 if others or total == 0 or sys.argv[2] != "0" and not known else 0)
P
[ $? = 0 ] && result PASS "$(head -1 "$OUT/tests.txt")" || { cat "$OUT/tests.txt"; result FAIL "Unit tests: $(head -1 "$OUT/tests.txt"), see $OUT/tests.log"; }
if ./gradlew --no-configuration-cache --console=plain :ios:verifyRoboVmApiCompatibility :ios:verifyIosConfiguration >"$OUT/ios.log" 2>&1; then result PASS "RoboVM knows all that is used"
else tail -30 "$OUT/ios.log"; result FAIL "RoboVM check, see $OUT/ios.log"; fi
# Running the game or the tests from sources writes these anew
git checkout -q -- docs/Modders

echo "== Benchmark ($(date +%H:%M))"
RESULTS=()
# Side by side, which takes two thirds of the time. The counts do not depend on it, and the times mean little here anyway.
# The second waits a little, or both would build the game at once
run_benchmark() { BENCHMARK_OUT="$OUT/$1" BENCHMARK_SHADERS="$OUT/shaders" scripts/benchmark.sh "$1" "$QUALITIES" >"$OUT/$1.txt" 2>&1; }
run_benchmark landscape & FIRST=$!
sleep 20
run_benchmark portrait & SECOND=$!
wait $FIRST; CODES=($?); wait $SECOND; CODES+=($?)
for ORIENTATION in landscape portrait; do
    grep -v "^Picked up" "$OUT/$ORIENTATION.txt"
    WARNINGS="$(grep -cE ' WARN$' "$OUT/$ORIENTATION.txt")"
    if [ "${CODES[0]}" = 0 ]; then result PASS "Benchmark, $ORIENTATION: all within the limits, $WARNINGS scenes with warnings"
    else result FAIL "Benchmark, $ORIENTATION, see $OUT/$ORIENTATION.txt"; fi
    CODES=("${CODES[@]:1}")
    RESULTS+=("$(ls "$OUT/$ORIENTATION"/benchmark-*.json 2>/dev/null | head -1)")
done
git checkout -q -- docs/Modders
# Opens games and screens and goes back to the menu four times. Counts what is never freed, which does not depend on the size of the window
BENCHMARK_OUT="$OUT/leaks" BENCHMARK_SCALE=1 scripts/benchmark.sh landscape balanced,rounds=4,scenes=early+screens >"$OUT/leaks.txt" 2>&1; CODE=$?
if [ "$CODE" = 0 ]; then result PASS "Memory: nothing grows with every round"
else python3 - "$OUT"/leaks/benchmark-*.json <<'P'
import json, sys
for scene in json.load(open(sys.argv[1]))["scenes"]:
    if "error" in scene: print(scene["id"], scene["error"])
P
    result FAIL "Memory grows, or a round failed, see $OUT/leaks.txt"; fi
git checkout -q -- docs/Modders
if [ -n "$COMPARE" ]; then
    if python3 scripts/benchmark-compare.py "$COMPARE" "${RESULTS[0]}"; then result PASS "No regression against $COMPARE"; else result FAIL "Regressions against $COMPARE"; fi
fi

echo "== Shaders ($(date +%H:%M))"
python3 scripts/check-shaders.py "$OUT/shaders" | tee "$OUT/shaders.txt"; CODE=${PIPESTATUS[0]}
if [ "$CODE" = 0 ]; then result PASS "Shaders: $(tail -1 "$OUT/shaders.txt")"; else result FAIL "Shaders, see $OUT/shaders.txt"; fi

echo; echo "Preflight of $(git rev-parse --short HEAD), $(date -u +%Y-%m-%dT%H:%MZ)"
printf '%s\n' "${SUMMARY[@]}"
[ $FAILED = 0 ] && echo "READY as far as this can tell. Not checked here: the native build, MetalANGLE, speed, memory and heat of a phone." || echo "NOT READY"
exit $FAILED

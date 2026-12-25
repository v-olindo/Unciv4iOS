#!/usr/bin/env python3
"""Compares two results of the game's benchmark, e.g. before and after a change. See docs/ios-port/Benchmark.md.

    scripts/benchmark-compare.py <before.json> <after.json> [--threshold 5] [--time-threshold 20] [--all]

Counts and memory: worse by more than --threshold percent (default 5) is a regression.
Times: only looked at if both runs are from the same model, and only a regression beyond --time-threshold percent (default 20) and 2 ms.
In software rendering, as in scripts/benchmark.sh, they differ by half between two runs of the same code: only shown with --all, and never a regression.
--all: also prints what has hardly changed. Exit code: 0 no regression, 1 regressions, 2 the results cannot be compared.
"""
import argparse
import json
import sys

# Differences below these are noise or not worth a word, whatever the percentage
# (meshMB: up to 7 between two runs of the same code, as the map keeps more or less of what is out of view; the budget catches the rest)
LEAST = {"drawCalls": 2, "triangles": 5000, "shaderSwitches": 2, "textureBindings": 2, "meshMB": 8, "textureMB": 0.5, "heapMB": 10, "glErrors": 0}


def percent(before, after):
    return float("inf") if before == 0 else (after - before) * 100 / before


def key_of(scene):
    return (scene["id"], scene["quality"]) + (("round", str(scene["round"])) if "round" in scene else ())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--threshold", type=float, default=5)
    parser.add_argument("--time-threshold", type=float, default=20)
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    before, after = json.load(open(args.before)), json.load(open(args.after))
    for name, it in (("before", before), ("after", after)):
        print(f"{name}: {it['commit'][:12]}, {it['orientation']}, {it['device'].get('model', it['device']['platform'])}, {it['device']['pixels']}, {it['date']}")

    warnings = []
    for key in ("orientation", "framesPerPath", "stepMillis"):
        if before[key] != after[key]:
            warnings.append(f"{key} differs: {before[key]} and {after[key]}")
    for key in ("points", "pixels", "screenSize", "phoneSized", "extendedToFullscreen", "safeInsets"):
        if before["device"].get(key) != after["device"].get(key):
            warnings.append(f"{key} differs: {before['device'].get(key)} and {after['device'].get(key)}")
    for warning in warnings:
        print(f"WARNING: {warning}, so the counts may differ for that reason alone")

    is_software = any("llvmpipe" in it["device"]["renderer"] or "SwiftShader" in it["device"]["renderer"] for it in (before, after))
    is_same_machine = before["device"].get("model") == after["device"].get("model") and before["device"]["renderer"] == after["device"]["renderer"]

    old = {key_of(it): it for it in before["scenes"]}
    new = {key_of(it): it for it in after["scenes"]}
    common = [key for key in new if key in old]
    if not common:
        print("They have no scene in common")
        return 2
    regressions, lines = 0, []

    def compare(scene, name, a, b, threshold, least, counts):
        nonlocal regressions
        if abs(b - a) <= least or abs(percent(a, b)) <= threshold:
            verdict = ""
        else:
            verdict = "better" if b < a else ("WORSE" if counts else "slower")
            regressions += b > a and counts
        if verdict or args.all and a != b:
            change = "new" if a == 0 else f"{percent(a, b):+.1f}%"
            lines.append((scene, name, f"{a:,}", f"{b:,}", change, verdict))

    for key in common:
        scene = " ".join(key)
        a, b = old[key], new[key]
        if "error" in b and "error" not in a:
            regressions += 1
            print(f"FAILS NOW: {scene}: {b['error']}")
        for metric, value in b["metrics"].items():
            if metric in a["metrics"]:
                compare(scene, metric, a["metrics"][metric], value, args.threshold, LEAST.get(metric, 0), True)
        if is_same_machine and (args.all or not is_software):
            for path, frames in b["frames"].items():
                if path in a["frames"]:
                    for part in ("p50", "p95"):
                        compare(scene, f"{path} {part} ms", a["frames"][path][part], frames[part], args.time_threshold, 2, not is_software)
            for name, millis in b["millis"].items():
                if name in a["millis"]:
                    compare(scene, f"{name} ms", a["millis"][name], millis, args.time_threshold, 50, not is_software)

    if lines:
        rows = [("scene", "what", "before", "after", "change", "")] + lines
        widths = [max(len(row[i]) for row in rows) for i in range(6)]
        for row in rows:
            print("  ".join(cell.ljust(w) if i < 2 or i == 5 else cell.rjust(w) for i, (cell, w) in enumerate(zip(row, widths))).rstrip())
    for key in old:
        if key not in new:
            print(f"Only in the first: {' '.join(key)}")
    if not is_same_machine:
        print("Times were not compared: different machines")
    elif is_software:
        print("Times were not compared: software rendering" + ("; those above only show how much they vary" if args.all else " (--all shows them)"))
    print(f"{regressions} regressions in {len(common)} scenes" if regressions else f"No regression in {len(common)} scenes")
    return 1 if regressions else 0


if __name__ == "__main__":
    sys.exit(main())

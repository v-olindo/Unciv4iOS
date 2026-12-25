#!/usr/bin/env python3
"""Prints a result of the game's benchmark. Exit code 1 if something is over budget or failed. See docs/ios-port/Benchmark.md.

    scripts/benchmark-table.py <benchmark-....json> [--facts]
    scripts/benchmark-table.py --budgets <results.json...>    prints the rows of BenchmarkBudgets.kt, from the highest values of all given results
"""
import json
import sys

COLUMNS = (("drawCalls", "calls"), ("triangles", "triangles"), ("shaderSwitches", "shaders"), ("textureBindings", "textures"),
           ("meshMB", "mesh MB"), ("textureMB", "tex MB"), ("heapMB", "heap MB"), ("glErrors", "GL err"))


def table(rows):
    widths = [max(len(str(row[i])) for row in rows) for i in range(len(rows[0]))]
    for row in rows:
        print("  ".join(str(cell).ljust(w) if i == 0 else str(cell).rjust(w) for i, (cell, w) in enumerate(zip(row, widths))).rstrip())


def budgets(paths):
    """Landscape and portrait together, as the budgets are for either"""
    highest, order = {}, []
    for path in paths:
        for scene in json.load(open(path))["scenes"]:
            if scene["id"] not in order:
                order.append(scene["id"])
            for metric, value in scene["metrics"].items():
                key = (scene["id"], metric, scene["quality"])
                highest[key] = max(highest.get(key, 0), value)
    for scene in order:
        cells = []
        for metric in ("drawCalls", "triangles", "shaderSwitches", "textureBindings"):
            values = [highest.get((scene, metric, quality)) for quality in ("Economy", "Balanced", "Full")]
            if None in values:
                break
            cells.append("of(%s)" % ", ".join(str(round(it / 1000) if metric == "triangles" else round(it)) for it in values))
        if cells:
            print(f'        "{scene}" to Measured({", ".join(cells)}),')
    for metric in ("meshMB", "textureMB", "heapMB"):
        print(f"        // {metric}: " + ", ".join(f"{quality} {max((v for (_, m, q), v in highest.items() if m == metric and q == quality), default=0)}" for quality in ("Economy", "Balanced", "Full")))


def main():
    if sys.argv[1] == "--budgets":
        return budgets(sys.argv[2:])
    result = json.load(open(sys.argv[1]))
    device = result["device"]
    print(f"{result['verdict']}  {sys.argv[1]}")
    print(f"{result['commit']}, {result['orientation']} {device['points']} points, {device['pixels']} pixels, {device['renderer']}, {result['seconds']} s")
    if "failure" in result:
        print(f"FAILED: {result['failure']}" + (f" (during {result['running']})" if "running" in result else ""))

    print("\nDoes not depend on the speed of the device: the highest value of each scene (! over the warning level, !! over the limit)")
    rows = [["scene", "quality", *(title for _, title in COLUMNS), "verdict"]]
    marks = {"PASS": "", "WARN": "!", "FAIL": "!!"}
    for scene in result["scenes"]:
        judged = {it["metric"]: marks[it["verdict"]] for it in scene["budgets"]}
        rows.append([scene["id"] + (f" ({scene['round']})" if "round" in scene else ""), scene["quality"], *(f"{scene['metrics'][key]:,}{judged.get(key, '')}" if key in scene["metrics"] else "" for key, _ in COLUMNS), scene["verdict"]])
    table(rows)

    print("\nMilliseconds per frame, only comparable on the same machine")
    rows = [["scene", "quality", "path", "frames", "mean", "p50", "p95", "p99", "max", ">33", ">50", "shown >50"]]
    for scene in result["scenes"]:
        for name, it in scene["frames"].items():
            rows.append([scene["id"], scene["quality"], name, *(it[key] for key in ("count", "mean", "p50", "p95", "p99", "max", "over33", "over50", "intervalsOver50"))])
    table(rows)

    print("\nMilliseconds, only comparable on the same machine")
    for scene in result["scenes"]:
        if scene["millis"]:
            print(f"{scene['id']} {scene['quality']}: " + ", ".join(f"{name} {value:,.0f}" for name, value in scene["millis"].items()))
    for scene in result["scenes"]:
        for text in [scene["error"]] if "error" in scene else []:
            print(f"FAILED {scene['id']} {scene['quality']}: {text}")
        for text in scene.get("warnings", []):
            print(f"WARNING {scene['id']} {scene['quality']}: {text}")
        if "--facts" in sys.argv:
            for name, value in scene["facts"].items():
                print(f"{scene['id']} {scene['quality']} {name}: {value}")
    return 0 if result["verdict"] != "FAIL" else 1


if __name__ == "__main__":
    sys.exit(main())

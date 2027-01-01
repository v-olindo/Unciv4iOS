#!/usr/bin/env python3
"""Counts what fragment shaders compute for each pixel, to compare one with another.

    scripts/shader-cost.py <folder>        the folder that BENCHMARK_SHADERS filled, see check-shaders.py

Compiles each to SPIR-V, lets spirv-opt clean it up, and counts instructions: arithmetic on vectors counts once for each part, as Apple's GPUs work that way.
All branches are counted, also those a pixel does not take. These are not the steps of Device-pass-1-performance.md, which came from a compiler for Apple's GPU:
compare only figures of this script with each other. Needs glslang-tools and spirv-tools.
"""
import glob
import os
import re
import subprocess
import sys
import tempfile

ARITHMETIC = re.compile(r"^Op(F|I|S|U|Dot|ExtInst|VectorTimes|MatrixTimes|VectorTimesMatrix|Select|Convert|Logical|DPd)")


def modern(source):
    """GLSL ES 1.00 as 3.10, which is the oldest that becomes SPIR-V"""
    source = source.replace("defined(GL_OES_standard_derivatives)", "1")
    s = re.sub(r"^\s*#extension.*$", "", source, flags=re.M)
    s = re.sub(r"^\s*varying", "in", s, flags=re.M).replace("texture2D(", "texture(").replace("gl_FragColor", "o_color")
    return "#version 310 es\nprecision highp float;\nlayout(location = 0) out vec4 o_color;\n" + s


def cost(source):
    with tempfile.TemporaryDirectory() as d:
        f, a, b = (os.path.join(d, n) for n in ("x.frag", "a.spv", "b.spv"))
        open(f, "w").write(modern(source))
        r = subprocess.run(["glslangValidator", "-G", "--auto-map-locations", "--auto-map-bindings", "-o", a, f], capture_output=True, text=True)
        if r.returncode: return None, r.stdout.strip().splitlines()[1:3]
        subprocess.run(["spirv-opt", "-O", a, "-o", b], check=True)
        text = subprocess.run(["spirv-dis", "--raw-id", "--no-header", b], capture_output=True, text=True, check=True).stdout
    sizes, steps, reads = {}, 0, 0
    for line in text.splitlines():
        w = line.split()
        if "OpTypeVector" in w: sizes[w[0]] = int(w[w.index("OpTypeVector") + 2])
        if len(w) > 3 and w[1] == "=":
            op = w[2]
            if op.startswith("OpImageSample"): reads += 1
            elif ARITHMETIC.match(op): steps += sizes.get(w[3], 1) if op not in ("OpDot",) else 3
    return steps, reads


if __name__ == "__main__":
    rows = {}
    for path in sorted(glob.glob(os.path.join(sys.argv[1], "**", "*"), recursive=True)):
        if not os.path.isfile(path): continue
        source = open(path, encoding="utf-8", errors="replace").read()
        if "gl_FragColor" not in source: continue
        kind = ("materials " if "u_relief;" in source else "old " if "u_atlas" in source else "") + ("pavement" if "#define GROUND" in source else "building" if "u_atlas" in source else "ground" if "u_grounds" in source or "HAS_LAND" in source or "HAS_WATER" in source else "")
        # A shader may have a part for materials that is not switched on
        if "u_flags" in source and "u_flag;" not in source and "v_surface" in source: kind = ("materials " if "#define MATERIAL\n" in source else "old ") + ("crowd" if "#define CROWD\n" in source else "unit")
        if not kind: continue
        kind += "".join(" " + k.lower() for k in ("PLAIN", "FADING", "ECONOMY", "SHADOW_MAP", "HAS_LAND", "HAS_WATER") if "#define %s\n" % k in source)
        rows[kind] = cost(source)
    for k, (steps, reads) in sorted(rows.items()): print("%-52s %s" % (k, "%5d steps %3d textures" % (steps, reads) if steps else reads))

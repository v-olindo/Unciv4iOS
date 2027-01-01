#!/usr/bin/env python3
"""Compiles and links every shader the game uses as GLSL ES 1.00, which is what the iOS build's GLES 2 context accepts.

    scripts/check-shaders.py <folder>

The folder is written by the desktop build: BENCHMARK_SHADERS=<folder> scripts/benchmark.sh landscape all,scenes=shaders+early
Two compilers, as each finds things the other lets pass:
  glslangValidator (Debian/Ubuntu: glslang-tools), the reference compiler of Khronos. Required.
  ANGLE in Chromium, if node and playwright are there. MetalANGLE, used on iOS, is a fork of ANGLE: the same parser and linker, another version.
Neither runs the step from ANGLE to Metal, so a mistake in that can only be found on an Apple device or simulator.
Exit code: 0 all good, 1 a shader was refused, 2 nothing was checked.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

ANGLE = r"""
const fs = require('fs');
let playwright;
try { playwright = require('playwright'); } catch (e) { console.log(JSON.stringify({missing: 'node has no playwright'})); process.exit(0); }
(async () => {
    const pairs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
    let browser;
    try { browser = await playwright.chromium.launch({args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']}); }
    catch (e) { console.log(JSON.stringify({missing: 'Chromium does not start: ' + String(e).split('\n')[0]})); process.exit(0); }
    const page = await browser.newPage();
    const result = await page.evaluate(pairs => {
        const gl = document.createElement('canvas').getContext('webgl');
        if (!gl) return {missing: 'Chromium has no WebGL here'};
        // Or the parts that need it would be left out here, and go unchecked
        if (!gl.getExtension('OES_standard_derivatives')) return {missing: 'no derivatives'};
        const errors = [];
        for (const pair of pairs) {
            const program = gl.createProgram();
            for (const [type, source] of [[gl.VERTEX_SHADER, pair.vertex], [gl.FRAGMENT_SHADER, pair.fragment]]) {
                const shader = gl.createShader(type);
                gl.shaderSource(shader, source);
                gl.compileShader(shader);
                if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) errors.push([pair.name, gl.getShaderInfoLog(shader)]);
                gl.attachShader(program, shader);
            }
            gl.linkProgram(program);
            if (!gl.getProgramParameter(program, gl.LINK_STATUS)) errors.push([pair.name, 'link: ' + gl.getProgramInfoLog(program)]);
        }
        const info = gl.getExtension('WEBGL_debug_renderer_info');
        return {errors, renderer: info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER)};
    }, pairs);
    await browser.close();
    console.log(JSON.stringify(result));
})();
"""


def title(source):
    """The first lines that tell shaders apart: they have no names"""
    names = [line.split()[-1] for line in source.splitlines() if line.startswith("uniform") or line.startswith("varying")]
    return ", ".join(names[-4:]).replace(";", "")


def main():
    folder = sys.argv[1]
    pairs = []
    for path in sorted(glob.glob(os.path.join(folder, "*.vert"))):
        name = os.path.basename(path)[:-5]
        pairs.append({"name": name, "vertex": open(path).read(), "fragment": open(path[:-5] + ".frag").read()})
    if not pairs:
        print(f"No shaders in {folder}")
        return 2
    if not shutil.which("glslangValidator"):
        print("glslangValidator is missing: apt-get install glslang-tools")
        return 2

    refused = 0
    with tempfile.TemporaryDirectory() as work:
        for pair in pairs:
            files = []
            for part, ending in (("vertex", "vert"), ("fragment", "frag")):
                file = os.path.join(work, f"{pair['name']}.{ending}")
                source = pair[part]
                # Without a version line GLSL ES means 1.00, but the compiler would take it for desktop GLSL
                open(file, "w").write(source if source.lstrip().startswith("#version") else "#version 100\n#line 1\n" + source)
                files.append(file)
            run = subprocess.run(["glslangValidator", "-l", *files], capture_output=True, text=True)
            if run.returncode:
                refused += 1
                errors = "\n  ".join(line for line in run.stdout.splitlines() if "ERROR" in line)
                print(f"glslang refuses {pair['name']} ({title(pair['fragment'])}):\n  {errors}")
        print(f"glslang: {len(pairs) - refused} of {len(pairs)} programs compile and link as GLSL ES 1.00")

        script, data = os.path.join(work, "angle.js"), os.path.join(work, "pairs.json")
        open(script, "w").write(ANGLE)
        json.dump(pairs, open(data, "w"))
        result = {"missing": "node is not installed"}
        if shutil.which("node"):
            run = subprocess.run(["node", script, data], capture_output=True, text=True)
            try:
                result = json.loads(run.stdout)
            except ValueError:
                result = {"missing": (run.stderr or run.stdout).strip()[-300:]}
        if "missing" in result:
            print(f"ANGLE: not checked, {result['missing']}")
        else:
            for name, error in result["errors"]:
                print(f"ANGLE refuses {name} ({title(next(p for p in pairs if p['name'] == name)['fragment'])}):\n  {(error or '').strip()}")
            bad = len({name for name, _ in result["errors"]})
            refused += bad
            print(f"ANGLE: {len(pairs) - bad} of {len(pairs)} programs compile and link ({result['renderer']})")
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main())

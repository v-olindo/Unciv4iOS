"""Bakes patches: builds each as geometry in Blender and projects it onto a plane with Cycles, straight along its depth.

    venv/bin/python tools/materials3d/bake.py [id ...] [--force]      (venv: pip install bpy numpy scipy pillow astc-encoder-py)

For each patch build/materials3d/<key>.npz, at OVERSAMPLE times the atlas's size:
  own (colour relative to the material's, times mask), other (colours that are not the material's, times 1 - mask), mask, normal, height (metres),
  rough_own and rough_other likewise, ao (occlusion by what is within HOLLOW)
Nothing is baked twice: the key covers the parameters and the sources of the patterns.
"""
import glob
import hashlib
import json
import os
import sys
import time
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import format as fmt  # noqa: E402
import patterns  # noqa: E402
from patch import Patch  # noqa: E402

CACHE = os.path.join(HERE, "..", "..", "build", "materials3d")
METRES_PER_TEXEL = 3.0 / 32
OVERSAMPLE = 4
SAMPLES = 16
VERSION = b"1"      # to be raised when this file bakes differently


def patch_id(m):
    """Materials with the same one share a patch"""
    p = m["pattern"]
    b = patterns.BUILDERS[p["generator"]]
    return json.dumps([p["generator"], sorted(p["params"].items()), p["enlarge"], b.rows, b.columns], sort_keys=True)


def share_id(m):
    """Those with the same one share a place in the atlas. Glossy ones keep to themselves: how rough the relief within a texel makes a surface cannot be scaled along with
    the material, and a glaze that was made from a matt tile would have a highlight so narrow that it falls between the pixels"""
    return patch_id(m) + (" glossy" if m["roughness"] < 0.45 else "")


def key_of(m):
    source = b"".join(open(f, "rb").read() for f in sorted(glob.glob(os.path.join(HERE, "patterns", "*.py"))) + [os.path.join(HERE, "patch.py")]) + VERSION
    return m["pattern"]["generator"] + "-" + hashlib.sha1((patch_id(m) + str(second_of(m))).encode() + source).hexdigest()[:12]


def second_of(m): return m.get("secondColor", {"linear": [0.25, 0.20, 0.15]})["linear"]


def legible(params, scale):
    """Joints of a few millimetres would be lost between two texels, and with them the sight of masonry: drawn no narrower than this share of one.
    The stones shrink by as much; their number and bond stay."""
    out = dict(params)
    if "joint" in out: out["joint"] = max(out["joint"], 0.55 * scale)
    if "jointDepth" in out: out["jointDepth"] = max(out["jointDepth"], 0.55 * scale)
    if "railHead" in out: out["railHead"] = max(out["railHead"], 1.5 * scale)      # a line of light, or nothing of it is left
    if "chamfer" in out: out["chamfer"] = max(out["chamfer"], 0.25 * scale)
    return out


def build(m):
    """@return the filled Patch, and metres per texel"""
    p = m["pattern"]
    b = patterns.BUILDERS[p["generator"]]
    scale = b.span / b.rows if b.span else METRES_PER_TEXEL / p["enlarge"]
    patch = Patch(b.columns * scale, b.rows * scale, zlib.crc32(p["generator"].encode()), second_of(m), b.tiles_up)
    b.make(patch, legible(p["params"], scale))
    return patch, scale


def to_blender(patch, name="patch"):
    import bpy
    v, f, c, m, r = patch.arrays()
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(v)); mesh.vertices.foreach_set("co", v.astype(np.float32).ravel())
    mesh.loops.add(len(f) * 4); mesh.loops.foreach_set("vertex_index", f.astype(np.int32).ravel())
    mesh.polygons.add(len(f)); mesh.polygons.foreach_set("loop_start", np.arange(len(f), dtype=np.int32) * 4)
    for key, values in (("own", np.column_stack([c * m[:, None], m])), ("other", np.column_stack([c * (1 - m[:, None]), m])), ("wear", np.column_stack([r * m, r * (1 - m), m, m]))):
        mesh.attributes.new(key, "FLOAT_COLOR", "POINT").data.foreach_set("color", values.astype(np.float32).ravel())
    mesh.validate()
    mesh.update()
    item = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(item)
    return item


def reset(width, height, samples):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.seed = 1
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = width, height, 100
    scene.view_settings.view_transform = "Raw"
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "32"
    scene.render.dither_intensity = 0
    return scene


def render(scene, path):
    """@return rows from the bottom up"""
    import bpy
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(path)
    image.colorspace_settings.name = "Non-Color"
    w, h = image.size
    out = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(out)
    bpy.data.images.remove(image)
    os.remove(path)
    return out.reshape(h, w, 4)


def bake(m, path, oversample=OVERSAMPLE):
    import bpy
    patch, scale = build(m)
    b = patterns.BUILDERS[m["pattern"]["generator"]]
    w, h = b.columns * oversample, b.rows * oversample
    scene = reset(w, h, SAMPLES)
    item = to_blender(patch)
    camera = bpy.data.cameras.new("c")
    camera.type = "ORTHO"
    camera.ortho_scale = max(patch.w, patch.h)
    camera.clip_end = 100
    eye = bpy.data.objects.new("c", camera)
    eye.location = (patch.w / 2, patch.h / 2, 20)
    scene.collection.objects.link(eye)
    scene.camera = eye

    material = bpy.data.materials.new("m")
    material.use_nodes = True
    item.data.materials.append(material)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    out, glow = nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeEmission")
    links.new(glow.outputs[0], out.inputs[0])
    own, other, wear, place = (nodes.new(k) for k in ("ShaderNodeAttribute",) * 3 + ("ShaderNodeNewGeometry",))
    own.attribute_name, other.attribute_name, wear.attribute_name = "own", "other", "wear"
    hollow = nodes.new("ShaderNodeAmbientOcclusion")
    hollow.samples = 8
    hollow.inputs["Distance"].default_value = 3.5 * scale
    split = nodes.new("ShaderNodeSeparateXYZ"); links.new(place.outputs["Position"], split.inputs[0])
    join = nodes.new("ShaderNodeCombineXYZ")
    links.new(split.outputs[2], join.inputs[0]); links.new(hollow.outputs["AO"], join.inputs[1])
    def take(socket):
        for l in list(glow.inputs[0].links): links.remove(l)
        links.new(socket, glow.inputs[0])
        return render(scene, path + ".exr")[..., :3]
    # Each part is weighted by the mask before the edges are smoothed, not afterwards, or there would be bright seams
    part = {"own": take(own.outputs["Color"]), "other": take(other.outputs["Color"]), "normal": take(place.outputs["Normal"])}
    wears, rest = take(wear.outputs["Color"]), take(join.outputs[0])
    np.savez_compressed(path, **{k: v.astype(np.float16) for k, v in part.items()}, mask=wears[..., 2].astype(np.float16), rough_own=wears[..., 0].astype(np.float16), rough_other=wears[..., 1].astype(np.float16),
                        ao=rest[..., 1].astype(np.float16), height=rest[..., 0].astype(np.float32), scale=scale, faces=len(patch.arrays()[1]))


def path_of(m): return os.path.join(CACHE, key_of(m) + ".npz")


def load(m):
    path = path_of(m)
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        bake(m, path)
    return dict(np.load(path))


def one(name):
    start = time.time()
    m = fmt.load()[name]
    fresh = not os.path.exists(path_of(m))
    maps = load(m)
    return "%-26s %-20s %7d faces, %4.1f x %.1f m, %s" % (name, m["pattern"]["generator"], maps["faces"], maps["own"].shape[1] / OVERSAMPLE * maps["scale"], maps["own"].shape[0] / OVERSAMPLE * maps["scale"],
                                                          "%.0f s" % (time.time() - start) if fresh else "there already")


def main():
    import subprocess
    every = fmt.load()
    wanted = [a for a in sys.argv[1:] if not a.startswith("-")] or sorted(every)
    if "--force" in sys.argv:
        for name in wanted:
            if os.path.exists(path_of(every[name])): os.remove(path_of(every[name]))
    if "--one" in sys.argv: return print(one(wanted[0]), flush=True)
    # Blender holds one scene for each process. Two at once, as each render takes all processors anyway
    todo, seen, running = [], set(), []
    for name in wanted:
        k = key_of(every[name])
        if k not in seen: todo.append(name)
        seen.add(k)
    failed = 0
    while todo or running:
        while todo and len(running) < 2: running.append(subprocess.Popen([sys.executable, __file__, "--one", todo.pop(0)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True))
        job = running.pop(0)
        out, err = job.communicate()
        print("\n".join(l for l in out.splitlines() if " faces, " in l) or "FAILED " + " ".join(job.args[-1:]) + "\n" + err[-700:], flush=True)
        failed += job.returncode != 0
    sys.exit(1 if failed else 0)


if __name__ == "__main__": main()

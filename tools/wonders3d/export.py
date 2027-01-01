"""From a modelled wonder to the game: fine and simple version, textures baked by Cycles, smaller versions, one file each. numpy only measures and packs here.

Every wonder is one mesh for all its stages: 1 to 4 while it is being built, a quarter of the work each, and 5 when it is done. An object takes part from stage o["from"]
(usually 1) to o["to"] (usually 5). o["rise"] = [z1, z2, z3, z4]: how high it stands at each stage; o["sink"]: the same for what is carved from the top down.
What lies on the ground says how it ends there: o["ground"]: it runs out over the lowest so many metres; o["fade"] = [from, to]: between these distances from the middle.

`Name.bin`: see `write`. `Name.tex`: two textures in ASTC 6 x 6 with all smaller copies: colour (square root) with occlusion, and normal, roughness, sun.
"""
import math
import os
import struct
import time
import zlib

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

SUN = Vector((-0.735, 0.224, 0.640))    # of the game: x, y up, z south there; here y is north
SIDE = 1024
MAGIC = 0x574E4431    # "WND1"
UNIT = 20000


# --- Two versions of one model

def _fine(o): return not o.get("tool") and not o.get("plain only") and o.type == "MESH"
def _plain(o): return not o.get("tool") and not o.get("fine only") and o.type == "MESH"


OWN = ("texels", "bends", "from", "to", "solid")
DONE = 5


def _smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def _staged(m, rise, sink):
    """Cuts a mesh at the heights it has at each stage, and says from when on each face is there"""
    if not rise and not sink: return
    b = bmesh.new()
    b.from_mesh(m)
    for z in sorted(set(rise + sink)):
        bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), dist=1e-4)
    b.to_mesh(m)
    b.free()
    middle = np.empty(len(m.polygons) * 3, np.float32)
    m.polygons.foreach_get("center", middle)
    z = middle[2::3]
    first = np.empty(len(m.polygons), np.float32)
    m.attributes["from"].data.foreach_get("value", first)
    first[:] = DONE
    for stage in (4, 3, 2, 1): first[(z <= rise[stage - 1]) if rise else (z >= sink[stage - 1])] = stage
    m.attributes["from"].data.foreach_set("value", first.astype(np.float32))


def _faces(m, name):
    out = np.empty(len(m.polygons), np.float32)
    m.attributes[name].data.foreach_get("value", out)
    return out


def _version(objects, kind):
    """All of it as one mesh. kind: "fine" or "plain" """
    other = "plain" if kind == "fine" else "fine"
    hidden, old = [], []
    for o in objects:
        for m in o.modifiers:
            if m.name.startswith(other) and m.show_viewport:
                m.show_viewport = m.show_render = False
                hidden.append(m)
        if kind == "plain":
            for k in [k for k in o.keys() if k.startswith("plain:")]:
                _, name, attribute = k.split(":")
                m = o.modifiers[name]
                old.append((m, attribute, getattr(m, attribute)))
                setattr(m, attribute, o[k])
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    b = bmesh.new()
    mats = []
    for o in objects:
        m = bpy.data.meshes.new_from_object(o.evaluated_get(deps))
        m.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0: m.flip_normals()
        slots = []
        for k in (list(m.materials) or [None]):
            if k not in mats: mats.append(k)
            slots.append(mats.index(k))
        index = np.zeros(len(m.polygons), int)
        m.polygons.foreach_get("material_index", index)
        m.polygons.foreach_set("material_index", np.array(slots)[np.clip(index, 0, len(slots) - 1)])
        for k in [k for k in m.attributes.keys() if k in OWN]: m.attributes.remove(m.attributes[k])
        # How many texels it gets, as a factor, and whether it is a body whose pieces may bend
        for k, usual in (("texels", 1.0), ("bends", 0.0), ("from", 1.0), ("to", 5.0)):
            m.attributes.new(k, "FLOAT", "FACE").data.foreach_set("value", [float(o.get(k, usual))] * len(m.polygons))
        _staged(m, list(o.get("rise") or []), list(o.get("sink") or []))
        place = np.empty(len(m.vertices) * 3, np.float32)
        m.vertices.foreach_get("co", place)
        place = place.reshape(-1, 3)
        solid = np.ones(len(place), np.float32)
        if "ground" in o: solid = np.minimum(solid, _smooth(place[:, 2] / o["ground"]))
        if "fade" in o: solid = np.minimum(solid, 1 - _smooth((np.hypot(place[:, 0], place[:, 1]) - o["fade"][0]) / (o["fade"][1] - o["fade"][0])))
        m.attributes.new("solid", "FLOAT", "POINT").data.foreach_set("value", solid)
        b.from_mesh(m)
        bpy.data.meshes.remove(m)
    for m in hidden: m.show_viewport = m.show_render = True
    for m, attribute, value in old: setattr(m, attribute, value)
    whole = bpy.data.meshes.new(kind)
    b.to_mesh(whole)
    b.free()
    for k in mats: whole.materials.append(k)
    o = bpy.data.objects.new(kind, whole)
    bpy.context.scene.collection.objects.link(o)
    return o


def _only(*shown):
    for o in bpy.context.scene.objects: o.hide_render = o not in shown and o.type == "MESH"


def _select(active, *others):
    bpy.ops.object.select_all(action="DESELECT")
    for o in (*others, active): o.select_set(True)
    bpy.context.view_layer.objects.active = active


def _trim(o, floor):
    """What is under the ground or inside of something is never seen: takes away faces from which no ray gets out at any stage"""
    from mathutils.bvhtree import BVHTree
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.triangulate(b, faces=b.faces[:], ngon_method="EAR_CLIP")
    b.to_mesh(o.data)
    b.free()
    large = (max(o.dimensions) * 0.02) ** 2
    grid = [(i / 7, k / 7) for i in range(8) for k in range(8 - i)]
    first, last = _faces(o.data, "from"), _faces(o.data, "to")
    places = [v.co.copy() for v in o.data.vertices]
    faces = [tuple(p.vertices) for p in o.data.polygons]
    stages = sorted(set(first.astype(int)) | set((last + 1).astype(int)) & set(range(1, DONE + 1)) | {DONE})
    rays = []
    for i in range(64):
        z = 1 - 1.25 * (i + 0.5) / 64
        a = i * 2.39996
        r = math.sqrt(max(0, 1 - z * z))
        rays.append(Vector((r * math.cos(a), r * math.sin(a), z)))
    seen = np.zeros(len(faces), bool)
    for stage in stages:
        there = (first <= stage) & (last >= stage)
        tree = BVHTree.FromPolygons(places, [f for f, t in zip(faces, there) if t])
        for i in np.nonzero(there & ~seen)[0]:
            p = o.data.polygons[int(i)]
            corners = [places[k] for k in faces[i]]
            if max(c.z for c in corners) < floor or p.normal.z < -0.97 and p.center.z < floor + 0.3: continue
            size, n = math.sqrt(max(p.area, 1e-12)), p.normal
            # A little way in from its corners and edges too: it may be seen past the edge of something
            for q in [p.center] + [c.lerp(p.center, k) for c in corners for k in (0.04, 0.5)] + [(c + d) / 2 * 0.94 + p.center * 0.06 for c, d in zip(corners, corners[1:] + corners[:1])] + ([] if p.area < large else
                    [(corners[0] + (corners[1] - corners[0]) * u + (corners[2] - corners[0]) * v).lerp(p.center, 0.03) for u, v in grid]):
                if any(r.dot(n) > 0.05 and tree.ray_cast(q + n * max(1e-4, size * 0.004), r)[0] is None for r in rays):
                    seen[i] = True
                    break
    b = bmesh.new()
    b.from_mesh(o.data)
    b.faces.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[b.faces[int(i)] for i in np.nonzero(~seen)[0]], context="FACES")
    b.to_mesh(o.data)
    b.free()
    return int((~seen).sum())


# --- Unwrapping

def _unwrap(o, side):
    _select(o)
    while len(o.data.uv_layers) > 0: o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name="baked")
    bends = np.empty(len(o.data.polygons), np.float32)
    o.data.attributes["bends"].data.foreach_get("value", bends)
    for want, angle in ((0, 58), (1, 84)):
        chosen = (bends > 0.5) == bool(want)
        if not chosen.any(): continue
        for what in ("vertices", "edges"): getattr(o.data, what).foreach_set("select", [False] * len(getattr(o.data, what)))
        o.data.polygons.foreach_set("select", chosen)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_mode(type="FACE")
        bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0, area_weight=0.5, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    count = np.empty(len(o.data.polygons), np.int32)
    o.data.polygons.foreach_get("loop_total", count)
    more = np.empty(len(o.data.polygons), np.float32)
    o.data.attributes["texels"].data.foreach_get("value", more)
    uv = np.empty(len(o.data.loops) * 2, np.float32)
    o.data.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2) * np.repeat(more, count)[:, None]
    o.data.uv_layers.active.data.foreach_set("uv", uv.reshape(-1))
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="AXIS_ALIGNED", margin_method="FRACTION", margin=2.0 / side, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")


# --- Baking

def _image(name, side, data=True):
    i = bpy.data.images.new(name, side, side, alpha=True, float_buffer=True)
    i.colorspace_settings.name = "Non-Color"
    return i


def _emitting(mats, socket):
    """Makes all materials glow with one of their inputs, so that it can be baked as it is. Returns how to undo it"""
    undo = []
    for m in mats:
        t = m.node_tree
        shader, out = t.nodes["Principled BSDF"], next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
        glow = t.nodes.new("ShaderNodeEmission")
        if socket == "edge":
            t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs["Pointiness"], glow.inputs[0])
        elif shader.inputs[socket].is_linked: t.links.new(shader.inputs[socket].links[0].from_socket, glow.inputs[0])
        else:
            v = shader.inputs[socket].default_value
            glow.inputs[0].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
        t.links.new(glow.outputs[0], out.inputs[0])
        undo.append((t, glow, shader, out))
    def back():
        for t, glow, shader, out in undo:
            t.nodes.remove(glow)
            t.links.new(shader.outputs[0], out.inputs[0])
    return back


def _mask(plain, side):
    """From when to when the pieces are there, as 10 * from + to, by their place in the picture"""
    scene = bpy.context.scene
    m = bpy.data.materials.new("mask")
    m.use_nodes = True
    t = m.node_tree
    glow = t.nodes.new("ShaderNodeEmission")
    a, c = (t.nodes.new("ShaderNodeAttribute") for _ in range(2))
    a.attribute_name, c.attribute_name = "from", "to"
    sum_ = t.nodes.new("ShaderNodeMath")
    sum_.operation = "MULTIPLY_ADD"
    sum_.inputs[1].default_value = 10
    t.links.new(a.outputs["Fac"], sum_.inputs[0])
    t.links.new(c.outputs["Fac"], sum_.inputs[2])
    t.links.new(sum_.outputs[0], glow.inputs[0])
    t.links.new(glow.outputs[0], next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
    node = t.nodes.new("ShaderNodeTexImage")
    t.nodes.active = node
    node.image = _image("mask", side)
    plain.data.materials.clear()
    plain.data.materials.append(m)
    scene.render.engine = "CYCLES"
    _only(plain)
    _select(plain)
    scene.render.bake.use_selected_to_active = False
    scene.render.bake.margin = 6
    scene.cycles.samples = 1
    bpy.ops.object.bake(type="EMIT", use_clear=True)
    out = np.empty(side * side * 4, np.float32)
    node.image.pixels.foreach_get(out)
    return out.reshape(side, side, 4)[..., 0].round().astype(int)


def bake(fine, plain, side, reach):
    """Maps as arrays, rows from the bottom up"""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    scene.render.bake.use_selected_to_active = True
    scene.render.bake.cage_extrusion = reach
    scene.render.bake.max_ray_distance = reach * 2.2
    scene.render.bake.margin = 6
    scene.render.bake.margin_type = "EXTEND"
    target = bpy.data.materials.new("target")
    target.use_nodes = True
    node = target.node_tree.nodes.new("ShaderNodeTexImage")
    target.node_tree.nodes.active = node
    plain.data.materials.clear()
    plain.data.materials.append(target)
    plain.data.polygons.foreach_set("material_index", [0] * len(plain.data.polygons))
    _only(fine, plain)
    _select(plain, fine)
    scene.render.bake.use_selected_to_active = True
    mats = [m for m in fine.data.materials if m]
    out = {}
    began = [time.time()]

    def run(name, kind, samples, **settings):
        node.image = _image(name, side)
        scene.cycles.samples = samples
        bpy.ops.object.bake(type=kind, use_clear=True, **settings)
        a = np.empty(side * side * 4, np.float32)
        node.image.pixels.foreach_get(a)
        out[name] = a.reshape(side, side, 4)
        print(f"    {name} {time.time() - began[0]:.0f} s", flush=True)
        began[0] = time.time()

    for name, socket, samples in (("color", "Base Color", 16), ("rough", "Roughness", 4), ("metal", "Metallic", 4), ("edge", "edge", 4)):
        back = _emitting(mats, socket)
        run(name, "EMIT", samples)
        back()
    run("normal", "NORMAL", 8, normal_space="OBJECT")
    # The simple version must not shade the fine one
    plain.visible_shadow = plain.visible_diffuse = False
    world = bpy.data.worlds.new("sky")
    scene.world = world
    world.light_settings.distance = 1e3
    ground = bpy.data.objects.new("ground", bpy.data.meshes.new("ground"))
    big = 50 * max(fine.dimensions)
    ground.data.from_pydata([(-big, -big, 0), (big, -big, 0), (big, big, 0), (-big, big, 0)], [], [(0, 1, 2, 3)])
    scene.collection.objects.link(ground)
    ground.hide_render = True
    run("sky", "AO", 40 if not fine.get("passing") else 20)
    ground.hide_render = False
    # Sun: what arrives on a white surface, by what would without anything in the way
    white = bpy.data.materials.new("white")
    white.use_nodes = True
    white.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1, 1, 1, 1)
    white.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
    white.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    lamp = bpy.data.lights.new("sun", "SUN")
    lamp.energy, lamp.angle = math.pi, 0.035
    sun = bpy.data.objects.new("sun", lamp)
    sun.rotation_euler = (-SUN).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(sun)
    kept = list(fine.data.materials)
    for i in range(len(kept)): fine.data.materials[i] = white
    scene.render.bake.use_pass_direct, scene.render.bake.use_pass_indirect, scene.render.bake.use_pass_color = True, False, False
    run("sun", "DIFFUSE", 24, pass_filter={"DIRECT"})
    for i, m in enumerate(kept): fine.data.materials[i] = m
    bpy.data.objects.remove(sun)
    bpy.data.objects.remove(ground)
    return out


def finished(maps):
    """Two pictures of four bytes each, rows from the top down"""
    # Where no light of the sky gets nobody can look either: there the simple version lies under the surface of the fine one, as at the foot of a step
    there = (maps["color"][..., 3] > 0.5) & (maps["sky"][..., 0] > 0.02)
    # Between the pieces: whatever is nearest, or smaller copies would show dark seams
    from scipy.ndimage import distance_transform_edt
    _, (row, column) = distance_transform_edt(~there, return_indices=True)
    maps = {k: v[row, column] for k, v in maps.items()}
    n = maps["normal"][..., :3] * 2 - 1
    length = np.linalg.norm(n, axis=-1, keepdims=True)
    n = np.where(length > 0.2, n / np.maximum(length, 1e-6), (0, 0, 1))
    facing = n @ np.array(SUN)
    lit = maps["sun"][..., 0]
    sun = np.where(facing > 0.06, np.clip(lit / np.maximum(facing, 0.06), 0, 1), 1)
    # Towards the edge of shade both vanish; there it does not matter
    sun = sun * np.clip((facing - 0.06) / 0.1, 0, 1) + np.clip(1 - (facing - 0.06) / 0.1, 0, 1)
    sky = np.clip(maps["sky"][..., 0], 0, 1)
    color = np.sqrt(np.clip(maps["color"][..., :3], 0, 1))
    a = np.dstack([color, sky])
    # To the game's axes: x, up, south. The sign of south comes from the vertices.
    b = np.dstack([n[..., 0] * 0.5 + 0.5, n[..., 2] * 0.5 + 0.5, np.clip(maps["rough"][..., 0], 0.05, 1), sun])
    return [np.flipud(np.round(np.clip(k, 0, 1) * 255).astype(np.uint8)) for k in (a, b)], np.flipud(maps["metal"][..., 0]), np.flipud(there)


def _smaller(p, kind):
    q = p.astype(np.float32) / 255
    if kind == 0: q[..., :3] **= 2
    q = (q[0::2, 0::2] + q[1::2, 0::2] + q[0::2, 1::2] + q[1::2, 1::2]) / 4
    if kind == 0: q[..., :3] **= 0.5
    return np.round(q * 255).astype(np.uint8)


def compress(pictures):
    """ASTC 6 x 6, all levels: [[bytes of level 0, 1, ...] per picture]"""
    import astc_encoder as astc
    config = astc.ASTCConfig(astc.ASTCProfile.LDR, 6, 6, 1, 60)
    context = astc.ASTCContext(config)
    swizzle = astc.ASTCSwizzle.from_str("RGBA")
    out = []
    for kind, p in enumerate(pictures):
        levels = []
        while True:
            h, w = p.shape[:2]
            levels.append(context.compress(astc.ASTCImage(astc.ASTCType.U8, w, h, 1, p.tobytes()), swizzle))
            if w == 1: break
            p = _smaller(p, kind)
        out.append(levels)
    return out


# --- Levels of detail

def simplified(o, triangles):
    c = o.copy()
    c.data = o.data.copy()
    bpy.context.scene.collection.objects.link(c)
    m = c.modifiers.new("fewer", "DECIMATE")
    # What is there only while it is built comes on top
    last = _faces(o.data, "to")
    m.ratio = min(1.0, triangles / max(1, sum(len(p.vertices) - 2 for p, t in zip(o.data.polygons, last) if t >= DONE)))
    m.use_collapse_triangulate = True
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(c.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(c)
    return mesh


def arrays(mesh, scale):
    """Corners with a place in the texture and a direction of their own, in the axes of the game"""
    mesh.calc_loop_triangles()
    n = len(mesh.loops)
    place = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", place)
    of = np.empty(n, np.int32)
    mesh.loops.foreach_get("vertex_index", of)
    normal = np.empty(n * 3, np.float32)
    mesh.corner_normals.foreach_get("vector", normal)
    uv = np.empty(n * 2, np.float32)
    mesh.uv_layers.active.data.foreach_get("uv", uv)
    tri = np.empty(len(mesh.loop_triangles) * 3, np.int32)
    mesh.loop_triangles.foreach_get("loops", tri)
    face = np.empty(len(mesh.loop_triangles), np.int32)
    mesh.loop_triangles.foreach_get("polygon_index", face)
    first, last = (np.round(_faces(mesh, k)).astype(int)[face] for k in ("from", "to"))
    solid = np.empty(len(mesh.vertices), np.float32)
    mesh.attributes["solid"].data.foreach_get("value", solid)
    place, normal, uv = place.reshape(-1, 3)[of] * scale, normal.reshape(-1, 3), uv.reshape(-1, 2)
    g = np.hstack([np.round(place[:, [0, 2, 1]] * (1, 1, -1) * UNIT), np.round(np.stack([uv[:, 0], 1 - uv[:, 1]], 1) * 65535), np.round(normal[:, [0, 2, 1]] * (1, 1, -1) * 127), np.round(solid[of] * 255)[:, None]]).astype(np.int64)
    key, back = np.unique(g, axis=0, return_inverse=True)
    tri = back.reshape(-1)[tri].reshape(-1, 3)
    good = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])
    tri, first, last = tri[good], first[good], last[good]
    # What stays comes first, in the order in which it is built: so what is there at any stage is in few pieces
    by = np.lexsort((tri.min(1), first, -last))
    tri, first, last = tri[by], first[by], last[by]
    parts = []
    for i in range(len(tri)):
        if parts and parts[-1][:2] == (first[i], last[i]): parts[-1] = (*parts[-1][:3], parts[-1][3] + 1)
        else: parts.append((first[i], last[i], i, 1))
    order = np.full(len(key), -1)
    flat = tri.reshape(-1)
    used, at = np.unique(flat, return_index=True)
    used = used[np.argsort(at)]
    order[used] = np.arange(len(used))
    key = key[used]
    return {"place": key[:, :3], "uv": key[:, 3:5], "normal": key[:, 5:8], "solid": key[:, 8], "tri": order[tri], "parts": parts}


def sampled(picture, uv):
    side = len(picture)
    x = np.clip((uv[:, 0] / 65535 * side).astype(int), 0, side - 1)
    y = np.clip((uv[:, 1] / 65535 * side).astype(int), 0, side - 1)
    return picture[y, x]


def pack_level(a, metal):
    assert len(a["place"]) < 65536, "too many corners"
    assert np.abs(a["place"]).max() < 32767, "too large"
    d = lambda v: np.diff(v, prepend=0).astype(">i2").tobytes()
    out = [struct.pack(">HH", len(a["place"]), len(a["tri"]))]
    out += [d(a["place"][:, k]) for k in range(3)] + [d(a["uv"][:, k].astype(np.uint16).astype(np.int32)) for k in range(2)]
    out += [a["normal"][:, k].astype(np.int8).tobytes() for k in range(3)]
    out.append(np.round(np.clip(metal, 0, 1) * 255).astype(np.uint8).tobytes())
    out.append(a["solid"].astype(np.uint8).tobytes())
    out.append(d(a["tri"].reshape(-1)))
    out.append(struct.pack(">B", len(a["parts"])) + b"".join(struct.pack(">BBHH", *(int(x) for x in p)) for p in a["parts"]))
    return zlib.compress(b"".join(out), 9)


# --- All of it

def colors(picture, metal, a):
    """For versions without textures: what the texture has there, averaged over each corner's surroundings"""
    side = len(picture)
    small = picture.astype(np.float32).reshape(side // 8, 8, side // 8, 8, 4).mean((1, 3)) if side >= 256 else picture.astype(np.float32)
    return sampled(small, a["uv"])


def levels_of(plain, counts, scale):
    return [arrays(plain.data if c is None else simplified(plain, c), scale) for c in counts]


def make(name, objects, scale, folder, sources, blend, side=SIDE, reach=None, close=18000, usual=4500, log=print):
    """`scale`: units of the game per metre. `reach`: how far the fine surface may lie from the simple one, metres. Returns what it cost."""
    start = time.time()
    objects = [o for o in objects if o.type == "MESH"]
    fine = _version([o for o in objects if _fine(o) and o.get("to", DONE) >= DONE], "fine")
    # What is there only for a while, by stage: one stage may not stand in the light of another
    passing = {}
    for o in objects:
        if _fine(o) and o.get("to", DONE) < DONE: passing.setdefault((int(o.get("from", 1)), int(o["to"])), []).append(o)
    for k in passing:
        passing[k] = _version(passing[k], "fine")
        passing[k].name = f"passing {k}"
        passing[k]["passing"] = True
    plain = _version([o for o in objects if _plain(o)], "plain")
    size = max(fine.dimensions)
    reach = reach or size * 0.006
    count = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
    log(f"{name}: fine {count(fine):,} triangles, {sum(count(p) for p in passing.values()):,} more while it is built, plain {count(plain):,}")
    gone = _trim(plain, -0.02 / scale)
    done = sum(len(p.vertices) - 2 for p, t in zip(plain.data.polygons, _faces(plain.data, "to")) if t >= DONE)
    if done > close * 1.03: plain.data = simplified(plain, close)
    log(f"  {gone:,} hidden faces left out, {count(plain):,} triangles; {time.time() - start:.0f} s")
    _unwrap(plain, side)
    if passing:
        mask = _mask(plain, side)
        maps = bake(fine, plain, side, reach)
        for (first, last), p in passing.items():
            other = bake(p, plain, side, reach)
            here = (mask == 10 * first + last)[..., None]
            maps = {k: np.where(here, other[k], maps[k]) for k in maps}
    else: maps = bake(fine, plain, side, reach)
    log(f"  baked; {time.time() - start:.0f} s")
    pictures, metal, there = finished(maps)
    shapes = levels_of(plain, [None, usual, 2400, 900], scale)
    os.makedirs(folder, exist_ok=True)
    places = shapes[0]["place"] / UNIT
    low, high = places.min(0), places.max(0)
    with open(os.path.join(folder, name + ".bin"), "wb") as f:
        f.write(struct.pack(">I6fB", MAGIC, low[0], high[0], low[2], high[2], high[1], 0.0, 2))
        for a in shapes[:2]:
            packed = pack_level(a, sampled(metal, a["uv"]))
            f.write(struct.pack(">I", len(packed)) + packed)
    blocks = compress(pictures)
    with open(os.path.join(folder, name + ".tex"), "wb") as f:
        body = b"".join(b"".join(levels) for levels in blocks)
        f.write(struct.pack(">IHB", MAGIC, side, len(blocks)) + body)
    # For Buildings.bin: what is shown from afar, while it is being built, and where there are no such textures
    os.makedirs(sources, exist_ok=True)
    def simple(what, a, stage):
        chosen = np.concatenate([a["tri"][at:at + n] for first, last, at, n in a["parts"] if first <= stage <= last] or [np.zeros((0, 3), int)])
        used, tri = np.unique(chosen, return_inverse=True)
        uv = a["uv"][used]
        c = colors(pictures[0], metal, {"uv": uv})
        return {f"{what}_place": a["place"][used].astype(np.int16), f"{what}_normal": a["normal"][used].astype(np.int8), f"{what}_color": np.round(c).astype(np.uint8),
                f"{what}_sun": sampled(pictures[1], uv)[:, 3], f"{what}_tri": tri.reshape(-1, 3).astype(np.uint16)}
    for stage in range(1, DONE + 1):
        out = {**simple("near", shapes[2] if stage == DONE else shapes[3], stage), **simple("far", shapes[3], stage)}
        np.savez_compressed(os.path.join(sources, name + ("" if stage == DONE else f"#{stage}") + ".npz"), **out)
    from PIL import Image
    evidence = os.path.join(blend, name)
    os.makedirs(evidence, exist_ok=True)
    edge = np.flipud(np.clip((maps["edge"][..., 0] - 0.5) * 4 + 0.5, 0, 1) * 255).astype(np.uint8)
    for what, p in (("color", pictures[0][..., :3]), ("sky", pictures[0][..., 3]), ("normal", np.dstack([pictures[1][..., :2], np.full((side, side), 200, np.uint8)])), ("rough", pictures[1][..., 2]), ("sun", pictures[1][..., 3]), ("edge", edge)):
        Image.fromarray(p).save(os.path.join(evidence, what + ".png"))
    cost = {"triangles": [sum(n for _, last, _, n in a["parts"] if last >= DONE) for a in shapes], "while built": [sum(n for _, last, _, n in a["parts"] if last < DONE) for a in shapes], "corners": [len(a["place"]) for a in shapes], "fine": count(fine), "texture": len(body), "bin": os.path.getsize(os.path.join(folder, name + ".bin")),
            "filled": round(float(there.mean()), 3), "seconds": round(time.time() - start)}
    log(f"  {cost}")
    return fine, passing, plain, cost

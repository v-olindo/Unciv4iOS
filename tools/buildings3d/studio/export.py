"""The way from Blender to the game: one exporter for all buildings. Bakes with Cycles, unwraps, and hands arrays to build.py. Numbers only; nothing is modelled here."""
import math
import os
import bpy
import numpy as np
from mathutils import Matrix, Vector
import craft
import slots

HERE = os.path.dirname(os.path.abspath(__file__))
FOOT = -3.6                 # metres that walls reach into the ground
REACH = 9.0                 # how far away something still takes light away


def unwrap(thing):
    """Coordinates in strips: u goes around with the picture, v from 0 to 1 over its height. Written to the layer "strip".
    flat: along the level and up the slope of each face; round: around z; along: along the axis of a pole. "fit" squeezes v into one strip."""
    mesh = thing.data
    kind, fit = thing.get("unwrap", "flat"), thing.get("fit", 0)
    layer = mesh.uv_layers.get("strip") or mesh.uv_layers.new(name="strip")
    if thing.get("uv"): return
    strips = slots.strips()
    co = np.array([v.co for v in mesh.vertices])
    middle = (co.min(0) + co.max(0)) / 2
    radius = max(1e-3, np.hypot(co[:, 0] - middle[0], co[:, 1] - middle[1]).max())
    axis = Vector(thing.get("axis", (0, 0, 1)))
    side = axis.orthogonal().normalized()
    other = axis.cross(side)
    start = (co @ np.array(axis)).min()
    shift = (abs(hash((round(middle[0], 2), round(middle[1], 2)))) % 61) / 61
    for f in mesh.polygons:
        m = mesh.materials[f.material_index]
        height = m.get("rows") or strips[m["strip"]][1]
        k = slots.PIXELS / m["scale"]
        n = f.normal
        points = [mesh.vertices[i].co for i in f.vertices]
        if kind == "round" and math.hypot(n.x, n.y) > 0.05:
            turns = [math.atan2(p.y - middle[1], p.x - middle[0]) for p in points]
            good = [t for t, p in zip(turns, points) if math.hypot(p.x - middle[0], p.y - middle[1]) > 1e-3]
            turns = [t if math.hypot(p.x - middle[0], p.y - middle[1]) > 1e-3 else sum(good) / len(good) for t, p in zip(turns, points)]
            if max(turns) - min(turns) > math.pi: turns = [t + 2 * math.pi if t < 0 else t for t in turns]
            pairs = [(t * radius * 0.8, -math.hypot(p.x - middle[0], p.y - middle[1]) * abs(n.z) + (p.z - middle[2]) * math.hypot(n.x, n.y)) for t, p in zip(turns, points)]
        elif kind == "along" and abs(n.dot(axis)) < 0.7:
            turns = [math.atan2((p - Vector(middle)).dot(other), (p - Vector(middle)).dot(side)) for p in points]
            if max(turns) - min(turns) > math.pi: turns = [t + 2 * math.pi if t < 0 else t for t in turns]
            pairs = [(p.dot(axis) - start, t * 0.16) for t, p in zip(turns, points)]
        else:
            up = Vector((0, 0, 1)) - n * n.z
            up = up.normalized() if up.length > 0.05 else Vector((0, 1, 0))
            level = up.cross(n)
            pairs = [(p.dot(level), p.dot(up)) for p in points]
            if thing.get("turned") and abs(n.z) < 0.5: pairs = [(b, a) for a, b in pairs]        # boards that lie
        for loop, (u, v) in zip(f.loop_indices, pairs): layer.data[loop].uv = (u * k / slots.WIDTH + shift, v * k / height)
    if fit:
        v = np.array([d.uv[1] for d in layer.data]); low, high = v.min(), v.max()
        for d in layer.data: d.uv[1] = 0.03 + (d.uv[1] - low) / max(1e-6, high - low) * 0.94


def joined(things, name):
    """One object of all, with unwrapped corners"""
    for t in things:
        unwrap(t)
        if not t.data.color_attributes.get("paint"): craft.paint(t, lambda p, n: 1.0)
    with bpy.context.temp_override(active_object=things[0], selected_editable_objects=things, selected_objects=things, object=things[0]): bpy.ops.object.join()
    things[0].name = name
    return things[0]


def triangles(thing):
    """Corners of all triangles: place, normal, uv, colour, material"""
    mesh = thing.data
    mesh.calc_loop_triangles()
    normals = np.array([n.vector for n in mesh.corner_normals])
    co = np.array([v.co for v in mesh.vertices])
    uv = np.array([d.uv for d in mesh.uv_layers["strip"].data])
    tint = np.array([d.color[:3] for d in mesh.color_attributes["paint"].data])
    loops = np.array([t.loops for t in mesh.loop_triangles])
    verts = np.array([t.vertices for t in mesh.loop_triangles])
    return co[verts], normals[loops], uv[loops], tint[verts], np.array([t.material_index for t in mesh.loop_triangles])


def cut(rows):
    """Strips repeat sideways only: what is higher than one is cut at its edge, and every other piece is mirrored"""
    place, normal, uv, tint, material = rows
    out = []
    for i in range(len(place)):
        corner = np.concatenate([place[i], normal[i], tint[i], uv[i]], 1)       # 3 corners of 11 numbers
        v = corner[:, 10]
        low = math.floor(v.min() + 1e-4)
        if v.max() - low <= 1 + 1e-3: pieces = [(low, corner)]
        else:
            pieces = []
            for k in range(low, math.ceil(v.max() - 1e-4)):
                poly = corner
                for edge, sign in ((k, 1), (k + 1, -1)):
                    new = []
                    for a, b in zip(poly, np.roll(poly, -1, 0)):
                        da, db = (a[10] - edge) * sign, (b[10] - edge) * sign
                        if da >= 0: new.append(a)
                        if da * db < 0: new.append(a + (b - a) * (da / (da - db)))
                    poly = np.array(new)
                    if len(poly) < 3: break
                if len(poly) >= 3: pieces.append((k, poly))
        for k, poly in pieces:
            poly = poly.copy()
            t = poly[:, 10] - k
            poly[:, 10] = np.clip(t if k % 2 == 0 else 1 - t, 0.0, 1.0)
            for j in range(1, len(poly) - 1): out.append((poly[[0, j, j + 1]], material[i]))
    return np.array([p for p, _ in out]), np.array([m for _, m in out])


def light(corners, source, rays=128):
    """How much of the sky each corner sees: a small probe beside it, turned as its surface is, baked by Cycles from [source], the high-poly if there is one"""
    scene = bpy.context.scene
    place, normal = corners[:, :, :3], corners[:, :, 3:6]
    middle = place.mean(1, keepdims=True)
    at = place + (middle - place) * 0.16 + normal * 0.03
    flat = np.cross(place[:, 1] - place[:, 0], place[:, 2] - place[:, 0]); flat /= np.maximum(np.linalg.norm(flat, axis=1), 1e-12)[:, None]
    verts, faces = [], []
    for i in range(len(at)):
        for k in range(3):
            n = normal[i, k] + flat[i]; n /= max(1e-6, np.linalg.norm(n))
            a = np.cross(n, (0, 0, 1) if abs(n[2]) < 0.9 else (1, 0, 0)); a /= np.linalg.norm(a); b = np.cross(n, a)
            base = len(verts)
            verts += [tuple(at[i, k] + 0.02 * (math.cos(t) * a + math.sin(t) * b)) for t in (0, 2.0944, 4.1888)]
            faces.append((base, base + 1, base + 2))
    mesh = bpy.data.meshes.new("probe"); mesh.from_pydata(verts, [], faces)
    probe = bpy.data.objects.new("probe", mesh); scene.collection.objects.link(probe)
    layer = mesh.color_attributes.new("sky", 'FLOAT_COLOR', 'CORNER'); mesh.color_attributes.active_color = layer
    ground = bpy.data.objects.get("ground")
    if not ground:
        data = bpy.data.meshes.new("ground"); data.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
        ground = bpy.data.objects.new("ground", data); scene.collection.objects.link(ground)
    if not scene.world: scene.world = bpy.data.worlds.new("sky")
    scene.world.light_settings.distance = REACH
    scene.render.engine, scene.cycles.device, scene.cycles.samples = 'CYCLES', 'CPU', rays
    probe.data.materials.append(bpy.data.materials.get("probe") or bpy.data.materials.new("probe"))
    for o in scene.objects: o.select_set(False)
    probe.select_set(True); bpy.context.view_layer.objects.active = probe
    bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
    got = np.zeros(len(layer.data) * 4, np.float32); layer.data.foreach_get("color", got)
    got = got.reshape(-1, 3, 4)[:, :, 0].mean(1).reshape(-1, 3)
    for o in (probe, ground): bpy.data.objects.remove(o)
    return got


def arrays(thing, source=None):
    """As mesh.Model.arrays gives them: y up, the front towards +z, in radii of a tile"""
    corners, material = cut(triangles(thing))
    hidden = [o for o in bpy.context.scene.objects if o is not thing]
    for o in hidden: o.hide_render = True
    ao = light(corners, thing)
    if source:
        thing.hide_render, source.hide_render = True, False
        fine = light(corners, source)
        # Where the sculpted surface lies over that of the game's model the probe is inside of it and sees nothing
        ao = np.where(fine < 0.7 * ao, ao, fine)
        thing.hide_render = False
    for o in hidden: o.hide_render = False
    ao = 0.10 + 0.90 * np.clip(ao, 0, 1) ** 0.85
    paints = [(m["strip"], tuple(m["color"]), m["kind"]) for m in thing.data.materials]
    n = len(corners) * 3
    flat = corners.reshape(n, 11)
    which = np.repeat(material, 3)
    look = np.round(np.concatenate([flat[:, :3] * 400, flat[:, 3:6] * 24, flat[:, 6:9] * 40, flat[:, 9:11] * 400, which[:, None]], 1)).astype(np.int64)
    _, first, back = np.unique(look, axis=0, return_index=True, return_inverse=True)
    back = back.reshape(-1)
    shade = np.bincount(back, ao.reshape(-1)) / np.bincount(back)
    f = flat[first]; w = which[first]
    to = lambda p: np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1)
    tri = back.reshape(-1, 3)
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    # What a material says itself: one of tools/materials3d instead of what its strip stands for, and how smooth it is without one
    own = [(m.get("role"), m.get("matter", 0), np.array(m.get("tint", (1, 1, 1)))) for m in thing.data.materials]
    return {"role": [own[i][0] for i in w], "matter": np.array([own[i][1] for i in w], np.int32), "light": np.array([own[i][2] for i in w]) * f[:, 6:9], "pos": to(f[:, :3]) * slots.METRE, "nor": to(f[:, 3:6]), "uv": f[:, 9:11], "col": np.array([paints[i][1] for i in w]) * f[:, 6:9], "strip": np.array([paints[i][0] for i in w]),
            "slot": np.array([paints[i][2] for i in w]), "tri": tri.astype(np.int64), "ao": shade}


def build(name, make, pictures=None):
    """All levels of one model. [make]() returns its parts at the level craft.L stands at; True as second result asks for a bake from the high-poly."""
    out = {}
    for level in (craft.NEAR, craft.FAR):
        craft.reset()
        source = None
        if level == craft.NEAR and getattr(make, "sculpted", False):
            craft.L.at = craft.HIGH
            parts = make()
            fuzz = [t for t in parts if t.get("fuzz")]
            # Beam ends and the like are too small to darken a wall: the corner beside one would carry its shade over metres
            slight = [t for t in parts if t.get("slight")]
            source = joined([t for t in parts if t not in fuzz and t not in slight], "high")
            fuzz += slight
            for t in fuzz: unwrap(t); craft.paint(t, lambda p, n: 1.0)
        craft.L.at = level
        thing = joined(make(), name)
        out[level] = arrays(thing, source)
        if pictures: pictures(name, level, thing, source, fuzz if source else [])
    return out


def save(family, models):
    """{name: {level: arrays}} as one file, which build.py reads without Blender"""
    data = {}
    for name, levels in models.items():
        for level, a in levels.items():
            key = f"{name}|{'near' if level == craft.NEAR else 'far'}|"
            strips = sorted(set(a["strip"]))
            data[key + "strips"] = np.array(strips)
            data[key + "strip"] = np.array([strips.index(s) for s in a["strip"]], np.uint8)
            data[key + "slot"] = a["slot"].astype(np.uint8)
            data[key + "tri"] = a["tri"].astype(np.uint16)
            # As fine as the game's own file keeps them, which packs far better
            for k, steps, t in (("pos", 20000, np.int16), ("nor", 127, np.int8), ("uv", 4096, np.int32), ("col", 127.5, np.uint8), ("ao", 255, np.uint8)):
                data[key + k] = np.round(np.clip(a[k], 0, 2) * steps if k == "col" else a[k] * steps).astype(t)
    os.makedirs(os.path.join(HERE, "meshes"), exist_ok=True)
    np.savez_compressed(os.path.join(HERE, "meshes", family + ".npz"), **data)

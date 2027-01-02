"""What buildings need beside the exporter of all sessions, tools/blender3d/export.py, which does the rest: shade and wear from a high-poly, coordinates in strips of the atlas,
metres to radii of a tile, and a file that build.py reads without Blender. Nothing is modelled here."""
import math
import os
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
import craft
import slots
import timber
from craft import move

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender3d"))
import importlib.util      # noqa: E402
_spec = importlib.util.spec_from_file_location("shared_export", os.path.join(sys.path[0], "export.py"))
shared = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(shared)        # its name is that of this file
import highpoly            # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FOOT = -3.6                 # metres that walls reach into the ground
REACH = 9.0                 # how far away something still takes light away


# How many times the height of its strip a part may be and still get the picture only once. Courses of stone and rows of tiles would be seen to be too tall.
PLAIN_COATS = {"plaster", "marble", "metal", "cloth", "flat", "pool", "sheet", "foliage"}
STRETCH = {"tiles": 1.5, "shingles": 1.5, "ashlar": 1.35, "rubble": 1.5, "thatch": 2.6, "paving": 1.5, "brick_upper": 1.0, "flutes": 99}


def grained(thing):
    """@return the way the grain runs, if this is a trunk, a post, a beam or a single board: then it is not a wall of boards, and gets the picture without joints between them.
    Until this was told apart every log had the edges of boards across it, and a wall of logs looked like one of bricks"""
    if thing.get("turned") or thing.get("uv"): return None
    if thing.get("unwrap") in ("along", "grain"): return Vector(thing["axis"])
    co = np.array([v.co for v in thing.data.vertices])
    if len(co) < 4: return None
    size = np.ptp(co, axis=0)
    if thing.get("unwrap") == "round": return Vector((0, 0, 1)) if size[2] > 2.2 * max(size[0], size[1]) else None
    # However it lies or leans: its longest way
    _, _, ways = np.linalg.svd(co - co.mean(0), full_matrices=False)
    spans = np.ptp((co - co.mean(0)) @ ways.T, axis=0)
    order = np.argsort(-spans)
    return Vector(ways[order[0]]) if spans[order[0]] > 1.7 * spans[order[1]] and spans[order[1]] < 0.75 else None


def single_wood(thing):
    """Faces of boards on such a part go to a twin of their material with that picture. @return the way of the grain"""
    mesh = thing.data
    if not any(m and m.get("strip") == "planks" for m in mesh.materials): return None
    way = grained(thing)
    if way is None: return None
    for i, m in enumerate(list(mesh.materials)):
        if m and m["strip"] == "planks": mesh.materials[i] = slots.slot(m.name + " grain", "timber", m["color"], m["kind"], scale=1 / timber.DENSER)
    return way


def unwrap(thing):
    """Coordinates in strips: u goes around with the picture, v from 0 to 1 over its height. Written to the layer "strip".
    flat: along the level and up the slope of each face; round: around z; along: along the axis of a pole. "fit" squeezes v into one strip."""
    mesh = thing.data
    kind, fit = thing.get("unwrap", "flat"), thing.get("fit", 0)
    layer = mesh.uv_layers.get("strip") or mesh.uv_layers.new(name="strip")
    if thing.get("uv"): return
    strips = slots.strips()
    grain = single_wood(thing)
    co = np.array([v.co for v in mesh.vertices])
    middle = (co.min(0) + co.max(0)) / 2
    radius = max(1e-3, np.hypot(co[:, 0] - middle[0], co[:, 1] - middle[1]).max())
    axis = Vector(thing.get("axis", (0, 0, 1)))
    side = axis.orthogonal().normalized()
    other = axis.cross(side)
    start = (co @ np.array(axis)).min()
    shift = (abs(hash((round(middle[0], 2), round(middle[1], 2), round(middle[2], 2)) if grain else (round(middle[0], 2), round(middle[1], 2)))) % 61) / 61
    girth = min(0.178, max(0.03, np.linalg.norm((co - middle) - np.outer((co - middle) @ np.array(axis), np.array(axis)), axis=1).mean()))          # the picture goes around the thickest trunk once
    for f in mesh.polygons:
        m = mesh.materials[f.material_index]
        height = strips[m["strip"]][1]
        k = slots.PIXELS / m["scale"]
        n = f.normal
        points = [mesh.vertices[i].co for i in f.vertices]
        if m["strip"] == "timber" and kind in ("flat", "grain"):
            across = grain.cross(n)
            # The sawn ends have no grain that runs on: a little of it, as a dot of wood
            pairs = [(p.dot(grain), p.dot(across.normalized())) for p in points] if across.length > 0.5 else [(p.dot(side_of(grain)) * 0.3, p.dot(grain.cross(side_of(grain)))) for p in points]
            low = min(v for _, v in pairs); pairs = [(u, v - low) for u, v in pairs]         # every side begins at the foot of the picture, so that none is cut at its edge
        elif kind == "round" and m["strip"] == "timber" and math.hypot(n.x, n.y) > 0.05:
            turns = [math.atan2(p.y - middle[1], p.x - middle[0]) for p in points]
            if max(turns) - min(turns) > math.pi: turns = [t + 2 * math.pi if t < 0 else t for t in turns]
            pairs = [(p.z, t * girth) for t, p in zip(turns, points)]
        elif kind == "round" and math.hypot(n.x, n.y) > 0.05:
            turns = [math.atan2(p.y - middle[1], p.x - middle[0]) for p in points]
            good = [t for t, p in zip(turns, points) if math.hypot(p.x - middle[0], p.y - middle[1]) > 1e-3]
            turns = [t if math.hypot(p.x - middle[0], p.y - middle[1]) > 1e-3 else sum(good) / len(good) for t, p in zip(turns, points)]
            if max(turns) - min(turns) > math.pi: turns = [t + 2 * math.pi if t < 0 else t for t in turns]
            pairs = [(t * radius * 0.8, -math.hypot(p.x - middle[0], p.y - middle[1]) * abs(n.z) + (p.z - middle[2]) * math.hypot(n.x, n.y)) for t, p in zip(turns, points)]
        elif kind == "along" and abs(n.dot(axis)) < 0.7:
            round_ = [((p - Vector(middle)).dot(side), (p - Vector(middle)).dot(other)) for p in points]
            turns = [math.atan2(b, a) for a, b in round_]
            good = [t for t, q in zip(turns, round_) if math.hypot(*q) > 0.03 * girth]
            if good and len(good) < len(turns):                  # a pointed end belongs to each of its faces
                if max(good) - min(good) > math.pi: good = [t + 2 * math.pi if t < 0 else t for t in good]
                turns = [t if math.hypot(*q) > 0.03 * girth else sum(good) / len(good) for t, q in zip(turns, round_)]
            if max(turns) - min(turns) > math.pi: turns = [t + 2 * math.pi if t < 0 else t for t in turns]
            pairs = [(p.dot(axis) - start, t * (girth if m["strip"] == "timber" else 0.16)) for t, p in zip(turns, points)]
        elif kind == "along":               # its sawn ends: near the rest in the picture, or the whole has to be cut where the picture ends
            pairs = [((p - Vector(middle)).dot(side), (p - Vector(middle)).dot(other)) for p in points]
        else:
            up = Vector((0, 0, 1)) - n * n.z
            up = up.normalized() if up.length > 0.05 else Vector((0, 1, 0))
            level = up.cross(n)
            pairs = [(p.dot(level), p.dot(up)) for p in points]
            if thing.get("turned") and abs(n.z) < 0.5: pairs = [(b, a) for a, b in pairs]        # boards that lie
        for loop, (u, v) in zip(f.loop_indices, pairs): layer.data[loop].uv = (u * k / slots.WIDTH + shift, v * k / height)
    # Tops and sides each for themselves: how far north a lid lies has nothing to do with how high a wall is
    lids = np.zeros(len(layer.data), bool)
    if kind != "along":
        for f in mesh.polygons: lids[list(f.loop_indices)] = abs(f.normal.z) > 0.7
    v = np.array([d.uv[1] for d in layer.data])
    for group in (lids, ~lids):
        if not group.any(): continue
        low, high = v[group].min(), v[group].max()
        # A picture that is a little too low for a part is stretched over it: every cut at its edge costs as many triangles again
        if fit or ("fit" not in thing and 0.96 < high - low < min(STRETCH.get(m["strip"], 2.6 if m["strip"] in PLAIN_COATS else 1.7) for m in mesh.materials if m)): v[group] = 0.03 + (v[group] - low) / max(1e-6, high - low) * 0.94
        elif high - low <= 0.96: v[group] += 0.02 - low                  # fits, but may lie across an edge
    for d, value in zip(layer.data, v): d.uv[1] = value


def side_of(axis): return axis.orthogonal().normalized()


def joined(things, name):
    """One object of all, with unwrapped corners"""
    for i, t in enumerate(things):
        # Two faces at one place, where caps of walls meet or mats lie on each other, take all light from each other: a few millimetres apart they do not
        move(t, (0, 0, i % 5 * 0.004))
        unwrap(t)
        if not t.data.color_attributes.get("paint"): craft.paint(t, lambda p, n: 1.0)
    with bpy.context.temp_override(active_object=things[0], selected_editable_objects=things, selected_objects=things, object=things[0]): bpy.ops.object.join()
    things[0].name = name
    return things[0]


def corners_of(thing):
    """The shared exporter's work, tools/blender3d/export.py: modifiers, triangles, normals, and by Cycles colour, roughness and metal. Here as corners of triangles, in Blender's axes"""
    slots.show("game")
    baked = shared.bake([thing], samples=8)
    slots.show("look")
    t = baked["tri"]
    back = lambda a: np.stack([a[..., 0], -a[..., 2], a[..., 1]], -1)
    numbers = np.column_stack([baked["color"] * 2, baked["rough"], baked["metal"]])
    return [back(baked["pos"])[t], back(baked["nor"])[t], baked["uv"][t], numbers[t], baked["material"][t[:, 0]]], [str(n) for n in baked["names"]]


def cut(rows):
    """Strips repeat sideways only: what is higher than one is cut at its edge, and every other piece is mirrored"""
    place, normal, uv, tint, material = rows      # tint: colour, roughness, metal
    out = []
    for i in range(len(place)):
        corner = np.concatenate([place[i], normal[i], tint[i], uv[i]], 1)       # 3 corners of 13 numbers
        v = corner[:, 12]
        low = math.floor(v.min() + 1e-4)
        if v.max() - low <= 1 + 1e-3: pieces = [(low, corner)]
        else:
            pieces = []
            for k in range(low, math.ceil(v.max() - 1e-4)):
                poly = corner
                for edge, sign in ((k, 1), (k + 1, -1)):
                    new = []
                    for a, b in zip(poly, np.roll(poly, -1, 0)):
                        da, db = (a[12] - edge) * sign, (b[12] - edge) * sign
                        if da >= 0: new.append(a)
                        if da * db < 0: new.append(a + (b - a) * (da / (da - db)))
                    poly = np.array(new)
                    if len(poly) < 3: break
                if len(poly) >= 3: pieces.append((k, poly))
        for k, poly in pieces:
            poly = poly.copy()
            t = poly[:, 12] - k
            poly[:, 12] = np.clip(t if k % 2 == 0 else 1 - t, 0.0, 1.0)
            for j in range(1, len(poly) - 1): out.append((poly[[0, j, j + 1]], material[i]))
    return np.array([p for p, _ in out]), np.array([m for _, m in out])


def split_where_light_changes(thing, source, passes=2, least=0.9, differs=0.13, share=0.20):
    """Loops where a modeller would put them for baked light: an edge is cut in two where its middle is lit otherwise than its ends say. At most [share] more triangles"""
    for _ in range(passes):
        b = bmesh.new(); b.from_mesh(thing.data); b.normal_update()
        bmesh.ops.triangulate(b, faces=b.faces[:])
        b.faces.ensure_lookup_table(); b.edges.ensure_lookup_table()
        loops = [l for f in b.faces if f.normal.z > -0.2 and f.calc_center_median().z > 0 for l in f.loops if l.edge.calc_length() > least]
        if not loops: b.free(); return
        start, middle, end = [], [], []
        for l in loops:
            p, q, c = l.vert.co, l.link_loop_next.vert.co, l.face.calc_center_median()
            inward = (c - (p + q) / 2).normalized() * 0.12
            for out, t in ((start, 0.08), (middle, 0.5), (end, 0.92)): out.append(p.lerp(q, t) + inward + l.face.normal * 0.03)
        n = np.array([l.face.normal for l in loops])
        seen = highpoly.light(np.array([start, middle, end]).transpose(1, 0, 2), np.repeat(n[:, None], 3, 1), thing, source, REACH)[0]
        off = np.abs(seen[:, 1] - (seen[:, 0] + seen[:, 2]) / 2)
        wanted = {}
        for l, k in zip(loops, off):
            if k > differs: wanted[l.edge.index] = max(k, wanted.get(l.edge.index, 0))
        most = int(len(b.faces) * share / passes / 2)
        chosen = [b.edges[i] for i in sorted(wanted, key=wanted.get, reverse=True)[:most]]
        if chosen: bmesh.ops.subdivide_edges(b, edges=chosen, cuts=1)
        b.to_mesh(thing.data); b.free()
        if not chosen: return


LAST = {}                   # of the model baked last, for pictures


def arrays(thing, source=None):
    """As mesh.Model.arrays gives them: y up, the front towards +z, in radii of a tile"""
    split_where_light_changes(thing, source, share=0.06 if thing.name.startswith("works/") else 0.20)
    rows, names = corners_of(thing)
    corners, material = cut(rows)
    shade, wear = highpoly.light(*highpoly.spots(corners, 5 if source else 3), thing, source, REACH)
    shade, wear = highpoly.evened(corners, shade.mean(1), wear.mean(1))
    ao = 0.10 + 0.90 * np.clip(shade, 0, 1) ** 0.85
    corners[:, :, 6:9] *= (1 + np.clip((wear - 0.5) * 1.6, -0.14, 0.16))[:, :, None]     # worn and bleached where it sticks out, dirt where it is hollow
    LAST.update(place=corners[:, :, :3].copy(), colour=corners[:, :, 6:9].copy(), shade=ao, wear=wear)
    of = [bpy.data.materials[n] for n in names]
    n = len(corners) * 3
    flat, which = corners.reshape(n, 13), np.repeat(material, 3)
    look = np.round(np.concatenate([flat[:, :3] * 400, flat[:, 3:6] * 24, flat[:, 6:9] * 40, flat[:, 11:13] * 400, which[:, None]], 1)).astype(np.int64)
    _, first, back = np.unique(look, axis=0, return_index=True, return_inverse=True)
    back = back.reshape(-1)
    shade = np.bincount(back, ao.reshape(-1)) / np.bincount(back)
    f = flat[first]; w = which[first]
    to = lambda p: np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1)
    own = np.array([tuple(of[i]["color"]) for i in w])           # of the material: what is left of a corner's colour is paint, dirt and wear, which materials of tools/materials3d need apart
    tri = back.reshape(-1, 3)
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    return {"pos": to(f[:, :3]) * slots.METRE, "nor": to(f[:, 3:6]), "uv": f[:, 11:13], "col": f[:, 6:9], "light": f[:, 6:9] / np.maximum(own, 0.02), "strip": np.array([of[i]["strip"] for i in w]), "slot": np.array([of[i]["kind"] for i in w]), "tri": tri.astype(np.int64), "ao": shade,
            "matter": shared.matter({"rough": f[:, 9], "metal": f[:, 10] > 0.5})}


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


def save(family, models, others=False):
    """{name: {level: arrays}} as one file, which build.py reads without Blender. [others]: what the file has beside these stays"""
    data = {}
    path = os.path.join(HERE, "meshes", family + ".npz")
    if others and os.path.exists(path):
        with np.load(path) as d: data = {k: d[k] for k in d.files if k.split("|")[0] not in models}
    for name, levels in models.items():
        for level, a in levels.items():
            key = f"{name}|{'near' if level == craft.NEAR else 'far'}|"
            strips = sorted(set(a["strip"]))
            data[key + "strips"] = np.array(strips)
            data[key + "strip"] = np.array([strips.index(s) for s in a["strip"]], np.uint8)
            data[key + "slot"] = a["slot"].astype(np.uint8)
            data[key + "matter"] = a["matter"].astype(np.uint8)         # roughness and metal, for tools/buildings3d/materials.py
            data[key + "tri"] = a["tri"].astype(np.uint16)
            # As fine as the game's own file keeps them, which packs far better
            for k, steps, t in (("pos", 20000, np.int16), ("nor", 127, np.int8), ("uv", 4096, np.int32), ("col", 127.5, np.uint8), ("light", 127.5, np.uint8), ("ao", 255, np.uint8)):
                data[key + k] = np.round(np.clip(a[k], 0, 2) * steps if k in ("col", "light") else a[k] * steps).astype(t)
    os.makedirs(os.path.join(HERE, "meshes"), exist_ok=True)
    np.savez_compressed(os.path.join(HERE, "meshes", family + ".npz"), **data)

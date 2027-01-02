"""Parts that stations are put together from: walls with real openings, iron canopies, platforms, roofs with their gutters, signs and luggage. In metres of the game, z up, the
street along -y and the track along +y, with the operations of tools/buildings3d/studio. Every part knows three levels (craft.L): HIGH to bake from, NEAR, FAR."""
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "..", "buildings3d", "studio"))
import slots                                                                                                             # noqa: E402
from craft import L, add, box, carve, face, from_bmesh, grid, lathe, modify, move, paint, place, pole, settle, slight, speckle    # noqa: E402

DECK = 0.88                 # how high a platform is
EDGE = 5.91                 # from the middle of the station to the platform's edge
GREY = lambda k: (k, k, k)


# --- what things are made of: (strip and colour of the old textures, material of tools/materials3d or None, roughness, metal) ---

# How large the pattern of a material is against what buildings have: nothing is looked at from as near as a station, and bricks of a foot would be seen
FINE = {"brick": 0.5, "blue brick": 0.5, "slate": 0.7, "flags": 0.6, "slab": 0.6, "setts": 0.6, "jerusalem": 0.5, "basalt": 0.75, "red stone": 0.75, "grey tile": 0.7, "barrel": 0.75, "travertine": 0.7, "granite": 0.7, "turquoise": 0.6, "old brick": 0.5, "pale flags": 0.7, "sand flags": 0.6, "plates": 0.8}
# Painted over, or of another bed of the same rock: what the material of that name is multiplied with
TINT = {"stucco": (1.02, 0.80, 0.52), "old brick": (1.10, 0.86, 0.74), "grey tile": (0.50, 0.52, 0.56)}

LOOKS = {
    # single dressed stones: without joints, which each of them has around it
    "dressed": ("plaster", (0.95, 0.91, 0.82), None, 0.85, 0), "pale dressed": ("plaster", (0.98, 0.88, 0.70), None, 0.85, 0), "grey dressed": ("plaster", (0.74, 0.73, 0.71), None, 0.85, 0), "dark dressed": ("plaster", (0.36, 0.34, 0.33), None, 0.85, 0), "red dressed": ("plaster", (0.74, 0.42, 0.30), None, 0.85, 0),
    # walls
    "brick": ("brick", (0.92, 0.62, 0.50), "mo-brick-industrial", 0.9, 0), "blue brick": ("brick", (0.52, 0.52, 0.58), "ea-brick-grey", 0.8, 0),
    "portland": ("ashlar", (1.0, 0.96, 0.88), "eu-portland", 0.85, 0), "limestone": ("ashlar", (0.98, 0.90, 0.76), "eu-limestone-pale", 0.9, 0), "travertine": ("ashlar", (1.0, 0.92, 0.80), "ro-travertine", 0.85, 0),
    "stucco": ("plaster", (0.98, 0.80, 0.54), "mo-stucco", 0.9, 0), "jerusalem": ("ashlar", (1.0, 0.90, 0.72), "ne-jerusalem", 0.9, 0), "basalt": ("ashlar", (0.52, 0.49, 0.47), "sa-basalt-grey-trap", 0.85, 0), "old brick": ("brick", (0.92, 0.55, 0.42), "it-brick", 0.9, 0),
    "white plaster": ("plaster", (1.06, 1.04, 0.98), "ea-plaster-white", 0.9, 0), "granite": ("ashlar", (0.80, 0.79, 0.77), "ea-granite", 0.8, 0), "concrete": ("concrete", (0.94, 0.94, 0.92), None, 0.8, 0),
    # roofs
    "slate": ("slates", (0.60, 0.64, 0.72), "eu-slate", 0.6, 0), "barrel": ("tiles", (1.0, 0.70, 0.52), "mo-tile-barrel", 0.85, 0), "grey tile": ("tiles", (0.30, 0.32, 0.36), "ea-tile-grey", 0.7, 0), "lead": ("sheet", (0.66, 0.70, 0.74), "common-lead-zinc", 0.5, 0),
    "ridge clay": ("plaster", (0.74, 0.40, 0.28), None, 0.85, 0), "ridge grey": ("plaster", (0.42, 0.45, 0.50), None, 0.7, 0), "ridge black": ("plaster", (0.20, 0.21, 0.24), None, 0.45, 0), "flat": ("flat", (0.90, 0.86, 0.78), "ne-roof-mud-worn", 0.9, 0), "turquoise": ("glazed", (0.34, 0.68, 0.70), "ne-tile-turquoise", 0.3, 0),
    # ground
    "flags": ("paving", (0.92, 0.89, 0.82), "sa-paving-stone-slab", 0.9, 0), "pale flags": ("paving", (0.98, 0.94, 0.86), "ro-travertine-paving", 0.85, 0), "sand flags": ("paving", (0.98, 0.88, 0.70), "ne-flagstone", 0.9, 0), "plates": ("paving", (0.94, 0.94, 0.93), "mo-marble-paving", 0.8, 0), "setts": ("cobbles", (0.80, 0.78, 0.76), "common-setts-granite", 0.85, 0), "slab": ("paving", (0.84, 0.84, 0.82), "ea-paving-slab", 0.85, 0), "ash": ("dirt", (0.60, 0.53, 0.50), None, 0.95, 0), "asphalt": ("asphalt", (0.52, 0.52, 0.53), None, 0.95, 0),
    # timber and iron
    "oak": ("planks", (0.66, 0.44, 0.28), "it-door-oak", 0.7, 0), "bare timber": ("planks", (0.36, 0.24, 0.17), None, 0.8, 0), "bench": ("planks", (0.74, 0.50, 0.30), None, 0.7, 0),
    "green paint": ("plaster", (0.16, 0.34, 0.26), None, 0.45, 0), "cream paint": ("plaster", (1.04, 0.98, 0.84), None, 0.5, 0), "rose paint": ("plaster", (0.78, 0.36, 0.34), None, 0.8, 0), "white paint": ("plaster", (1.10, 1.08, 1.02), None, 0.5, 0), "maroon": ("plaster", (0.42, 0.11, 0.10), None, 0.45, 0),
    "shutter": ("plaster", (0.24, 0.42, 0.32), None, 0.6, 0), "vermilion": ("plaster", (0.76, 0.24, 0.14), None, 0.6, 0), "iron": ("plaster", (0.20, 0.20, 0.21), None, 0.5, 0), "black": ("plaster", (0.07, 0.07, 0.08), None, 0.6, 0),
    "rust": ("plaster", (0.36, 0.22, 0.15), None, 0.9, 0), "steel": ("metal", (0.72, 0.75, 0.78), None, 0.35, 1), "white steel": ("plaster", (1.08, 1.09, 1.10), None, 0.35, 0), "yellow": ("plaster", (0.98, 0.76, 0.16), None, 0.6, 0), "red": ("plaster", (0.74, 0.14, 0.10), None, 0.5, 0), "blue": ("plaster", (0.10, 0.26, 0.58), None, 0.4, 0),
    # glass: dark, and smooth enough to show the sky. Warm where a lamp burns behind it
    "glass": ("metal", (0.15, 0.20, 0.25), None, 0.12, 0), "pale glass": ("metal", (0.50, 0.62, 0.66), None, 0.14, 0), "lit": ("plaster", (1.20, 0.92, 0.52), None, 0.5, 0), "dark": ("planks", (0.10, 0.08, 0.07), None, 0.9, 0),
    "gilt": ("metal", (0.92, 0.72, 0.30), None, 0.35, 1), "leather": ("plaster", (0.46, 0.27, 0.16), None, 0.7, 0), "tin": ("metal", (0.66, 0.68, 0.68), None, 0.45, 1), "flowers": ("plaster", (0.80, 0.22, 0.24), None, 0.9, 0), "leaves": ("foliage", (0.50, 0.66, 0.36), None, 0.9, 0),
}


def _atlas():
    """The game's own patches as pictures, if somebody has unpacked them (STATION_ATLAS: folder with atlasA.png and atlasB.png of tools/materials3d/atlas.py)"""
    folder = os.environ.get("STATION_ATLAS")
    return folder if folder and os.path.exists(os.path.join(folder, "atlasA.png")) else None


def _patch(which, top, rows, name):
    known = bpy.data.images.get(name)
    if known: return known
    from PIL import Image
    import numpy as np
    pixels = np.asarray(Image.open(os.path.join(_atlas(), f"atlas{which}.png")).convert("RGBA").crop((0, top, 512, top + rows)), np.float32)[::-1] / 255
    image = bpy.data.images.new(name, 512, rows)
    if which == "B": image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(pixels[..., [0, 1, 2, 3]].ravel())
    image.pack()
    return image


def look(name):
    """A material by its name above. In pictures it shows the patch the game will draw it with"""
    known = bpy.data.materials.get(name)
    if known: return known
    strip, color, real, rough, metal = LOOKS[name]
    import materials
    m = slots.slot(name, strip, color, rough=rough, metal=metal, scale=FINE.get(name, 1.0))
    if not real:
        m["role"] = "painted"
        return m
    (top, rows), tint, _ = materials.table()[1][real]
    m["role"], m["rows"] = real, rows
    tint = tint * TINT.get(name, 1.0)
    if name in TINT: m["tint"] = TINT[name]
    if _atlas():
        nodes, links = m.node_tree.nodes, m.node_tree.links
        shader = nodes["Principled BSDF"]
        picture = next(n for n in nodes if n.type == 'TEX_IMAGE')
        picture.image = _patch("A", top, rows, real + " A")
        nodes["picture"].inputs[7].default_value = (*[c ** 2.0 * 1.3 for c in tint], 1)
        relief, bump, split = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeNormalMap"), nodes.new("ShaderNodeSeparateColor")
        relief.image, relief.extension = _patch("B", top, rows, real + " B"), 'MIRROR'
        bump.uv_map = "strip"
        place_ = next(n for n in nodes if n.type == 'MAPPING')
        links.new(place_.outputs[0], relief.inputs[0]); links.new(relief.outputs[0], split.inputs[0]); links.new(split.outputs[2], shader.inputs["Roughness"])
        join = nodes.new("ShaderNodeCombineColor"); join.inputs[2].default_value = 1
        links.new(split.outputs[0], join.inputs[0]); links.new(split.outputs[1], join.inputs[1]); links.new(join.outputs[0], bump.inputs["Color"]); links.new(bump.outputs[0], shader.inputs["Normal"])
    return m


# --- wear: painted on the corners by hand, as it gathers on real ones ---

def worn(h, seed=1, splash=0.9, soot=0.0, strength=0.30):
    """Rain splashes dirt up the foot of a wall, runs down from its sills, and smoke blackens what is high up"""
    def shade(p, n):
        k = 1 + 0.10 * speckle(p, 1.6, seed) - strength * max(0.0, 1 - max(0.0, p.z) / splash) ** 1.5
        k -= soot * max(0.0, (p.z / h - 0.72) / 0.28)
        return (k * 1.01, k, k * 0.985)
    return shade


def weather(seed=1, k=1.0, streak=0.14):
    """Roofs: paler and darker patches, streaks down the slope"""
    return lambda p, n: k * (1 + streak * speckle((p.x * 2.2, p.y * 0.5, p.z * 0.5), 1.4, seed))


def seen(things):
    """Without the faces that nobody can ever see: those that look down, and those that all of the sky is hidden from, such as what stands in a wall or lies under a beam.
    The camera is always above, at least as high as [LOWEST] of these directions"""
    from mathutils.bvhtree import BVHTree
    points, faces = [], []
    for o in things:
        first = len(points)
        points += [v.co.copy() for v in o.data.vertices]
        faces += [[first + i for i in f.vertices] for f in o.data.polygons]
    tree = BVHTree.FromPolygons(points, faces, epsilon=0.0)
    ways = [Vector((math.cos(t) * math.cos(e), math.sin(t) * math.cos(e), math.sin(e))) for e, n in ((LOWEST, 16), (0.6, 12), (0.95, 8), (1.3, 4)) for t in [2 * math.pi * (i + e) / n for i in range(n)]]
    kept = []
    for o in things:
        b = bmesh.new(); b.from_mesh(o.data); b.normal_update()
        gone = []
        for f in b.faces:
            if f.normal.z < -0.75: gone.append(f); continue
            middle = f.calc_center_median()
            spots = [middle] + [middle.lerp(v.co, 0.8) for v in f.verts] + [middle.lerp((v.co + w.co) / 2, 0.9) for v, w in zip(f.verts, [*f.verts[1:], f.verts[0]])]
            front = [w for w in ways if w.dot(f.normal) > 0.02]
            if not any(tree.ray_cast(p + f.normal * 0.004, w, 40)[0] is None for p in spots for w in front): gone.append(f)
        bmesh.ops.delete(b, geom=gone, context='FACES')
        b.to_mesh(o.data); b.free()
        o["single"] = 1
        if len(o.data.polygons): kept.append(o)
    return kept


LOWEST = 0.30


def toned(thing, k): return paint(thing, lambda p, n: k)


# --- walls ---

def outline(w, h, head, steps):
    """Corners of an opening from its left foot around to the right one: square, round, pointed or flat-arched head. h is up to where the head begins"""
    a = w / 2
    points = [(-a, 0), (-a, h)]
    if head == "round": points += [(-a * math.cos(math.pi * i / steps), h + a * math.sin(math.pi * i / steps)) for i in range(1, steps)]
    if head == "flat": points += [(-a * math.cos(math.pi * i / steps), h + 0.30 * a * math.sin(math.pi * i / steps)) for i in range(1, steps)]
    if head == "pointed":
        r, q = 1.25 * w, max(2, steps // 2)
        end = math.acos((r - a) / r)
        left = [(-a + r - r * math.cos(end * i / q), h + r * math.sin(end * i / q)) for i in range(1, q + 1)]
        points += left + [(-x, z) for x, z in reversed(left[:-1])]
    if head == "horseshoe":
        r = a * 1.12
        start = math.asin(0.42)
        points += [(r * -math.cos(-start + (math.pi + 2 * start) * i / steps), h + r * 0.42 + r * math.sin(-start + (math.pi + 2 * start) * i / steps)) for i in range(steps + 1)]
    return points + [(a, h), (a, 0)]


def sheet(points, y, material, name="pane"):
    """Face in a wall that looks to -y"""
    return face([(x, y, z) for x, z in points], material, name)


def block(points, y0, y1, material, name="prism"):
    """What fills an outline from y0 back to y1"""
    b = bmesh.new()
    front, back = [b.verts.new((x, y0, z)) for x, z in points], [b.verts.new((x, y1, z)) for x, z in points]
    b.faces.new(front); b.faces.new(back[::-1])
    for i in range(len(points)): b.faces.new((front[i], back[i], back[(i + 1) % len(points)], front[(i + 1) % len(points)]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    return from_bmesh(b, name, material)


def ring(points, grow, y0, y1, materials, stones=True, seed=1):
    """Stones around the head of an opening, each a little lighter or darker, or all in turn of two materials. Nothing of them where it is open below"""
    def outer(i):
        x, z = points[i]
        before, after = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
        dx, dz = after[0] - before[0], after[1] - before[1]
        k = math.hypot(dx, dz) or 1
        return x - dz / k * grow, z + dx / k * grow
    out = []
    rnd = random.Random(seed)
    for n, i in enumerate(range(len(points) - 1)):
        p, q, pp, qq = points[i], points[i + 1], outer(i), outer(i + 1)
        b = bmesh.new()
        f = [b.verts.new((c[0], y0, c[1])) for c in (p, q, qq, pp)]
        g = [b.verts.new((c[0], y1, c[1])) for c in (p, q, qq, pp)]
        b.faces.new(f)
        for a, c in ((0, 1), (2, 3)) if stones and not L.high else ((0, 1), (1, 2), (2, 3), (3, 0)): b.faces.new((f[a], g[a], g[c], f[c]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if b.faces[0].normal.y > 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        out.append(toned(from_bmesh(b, "voussoir", materials[n % len(materials)]), rnd.uniform(0.90, 1.08)))
    return out


def flat_ring(points, grow, *names):
    """Stones around a round light: their faces, and the edge that is seen from above"""
    if L.high: return ring(points, grow, -0.05, 0.05, [look(n) for n in names])
    out = []
    for m, name in enumerate(names):
        b = bmesh.new()
        for i in range(m, len(points) - 1, len(names)):
            k = 1 + grow / math.hypot(*points[i])
            (x0, z0), (x1, z1) = points[i], points[i + 1]
            b.faces.new([b.verts.new((x, -0.05, z)) for x, z in ((x0, z0), (x0 * k, z0 * k), (x1 * k, z1 * k), (x1, z1))])
            if z0 + z1 > 0: b.faces.new([b.verts.new(p) for p in ((x0 * k, -0.05, z0 * k), (x0 * k, 0.05, z0 * k), (x1 * k, 0.05, z1 * k), (x1 * k, -0.05, z1 * k))])
        out.append(from_bmesh(b, "round stones", look(name)))
    return out


def window(w, h, head="square", frame="white paint", sill="dressed", trim=None, trims=None, panes=(2, 2), glass="glass", shutters=None, hood=None, seed=1, keystone=False):
    """Parts in front of the plane y = 0 and behind it, standing on z = 0. The hole for it is made by [walled]"""
    steps = L(18, 8, 4)
    shape = outline(w, h, head, steps)
    top = max(z for _, z in shape)
    if not L.fine: return [sheet(shape, -0.03, look(glass))]
    out = [sheet([(x * 1.0, z) for x, z in shape], 0.20, look(frame), "frame")]
    # Panes in front of the white: what is left between them are the bars
    nx, nz = panes
    bar, rim = 0.055, 0.085
    for i in range(nx):
        for k in range(nz):
            x0, x1 = -w / 2 + rim + (w - 2 * rim + bar) / nx * i, -w / 2 + rim + (w - 2 * rim + bar) / nx * (i + 1) - bar
            z0, z1 = rim + (h - rim) / nz * k, rim + (h - rim) / nz * (k + 1) - bar
            out.append(toned(sheet([(x0, z0), (x0, z1), (x1, z1), (x1, z0)], 0.185, look(glass), "pane"), 0.85 + 0.3 * random.Random(seed * 31 + i * 7 + k).random()))
    if head in ("round", "pointed", "flat", "horseshoe"):
        k = 1 - 2 * rim / w
        upper = [(x * k, h + (z - h) * k) for x, z in shape[1:-1]]
        if top - h > 0.15: out.append(sheet(upper, 0.185, look(glass), "fanlight"))
        if L.fine and top - h > 0.25: out.append(box((bar, 0.02, (top - h) * k), (0, 0.18, h), look(frame)))
    if sill: out.append(box((w + 0.34, 0.26, 0.13), (0, -0.02, -0.13), look(sill), 0.02))
    if trim:
        grow = 0.24
        if head == "square": out.append(box((w + 0.5, 0.16, 0.26), (0, 0.0, h), look(trim), 0.02))
        else: out += ring(shape[1:-1], grow, -0.06, 0.08, [look(t) for t in (trims or [trim])], seed=seed)
        if keystone: out.append(box((0.24, 0.24, 0.42), (0, -0.02, top - 0.03), look(trim), 0.02, taper=1.25))
    if hood: out.append(box((w + 0.56, 0.34, 0.10), (0, -0.10, top + 0.27), look(hood), 0.02))
    if shutters:
        for s in (-1, 1):
            leaf = box((w * 0.50, 0.06, h * 0.98), (s * (w * 0.76 + 0.02), -0.05, 0.01), look(shutters))
            out.append(leaf)
            n = L(14, 4, 0)
            for i in range(n): out.append(toned(box((w * 0.36, 0.035, h * 0.90 / n * 0.42), (s * (w * 0.76 + 0.02), -0.085, 0.06 + h * 0.90 / n * i), look(shutters)), 0.72))
    return out


def door(w, h, head="square", leaf="green paint", trim=None, trims=None, frame="white paint", fanlight=True, step="flags", seed=1, half=True):
    """Two leaves with panels, glass in their upper halves, a light over them"""
    shape = outline(w, h, head, L(18, 8, 4))
    top = max(z for _, z in shape)
    if not L.fine: return [sheet(shape, -0.03, look(leaf))]
    out = [sheet(shape, 0.24, look(frame), "frame")]
    low = h if head != "square" else h - 0.42 if fanlight else h - 0.07
    for s in (-1, 1):
        x = s * (w / 4 - 0.015)
        out.append(box((w / 2 - 0.10, 0.05, low - 0.05), (x, 0.205, 0.02), look(leaf)))
        if half: out.append(sheet([(x - w / 4 + 0.13, low * 0.48), (x - w / 4 + 0.13, low * 0.92), (x + w / 4 - 0.13, low * 0.92), (x + w / 4 - 0.13, low * 0.48)], 0.172, look("glass")))
        out.append(toned(box((w / 2 - 0.30, 0.03, low * 0.30), (x, 0.172, low * 0.10), look(leaf)), 1.22))
        if L.high: out.append(lathe([(0, -0.03), (0.035, 0), (0, 0.03)], look("gilt"), 10, "knob", (s * 0.07, 0.15, low * 0.45)))
    if head == "square":
        if fanlight: out.append(sheet([(-w / 2 + 0.09, h - 0.36), (-w / 2 + 0.09, h - 0.08), (w / 2 - 0.09, h - 0.08), (w / 2 - 0.09, h - 0.36)], 0.22, look("glass")))
    else:
        k = 1 - 0.18 / w
        out.append(sheet([(x * k, h + 0.05 + (z - h) * k) for x, z in shape[1:-1]], 0.22, look("glass"), "fanlight"))
        n = L(5, 3, 0)
        r = top - h
        for i in range(1, n + 1): a = math.pi * i / (n + 1); out.append(pole((0, 0.21, h + 0.04), (math.cos(a) * w * 0.45, 0.21, h + math.sin(a) * r * 0.95), 0.022, look(frame), sides=3, cap=False))
    if trim:
        if head == "square": out.append(box((w + 0.5, 0.18, 0.28), (0, 0, h), look(trim), 0.02))
        else: out += ring(shape[1:-1], 0.26, -0.07, 0.08, [look(t) for t in (trims or [trim])], seed=seed)
    if step: out.append(box((w + 0.5, 0.55, 0.14), (0, -0.20, -0.12), look(step), 0.02))
    return out


def walled(w, d, z0, h, at, material, openings, reveal=None, paints=None, name="wall"):
    """A block of masonry with openings cut into it. [openings]: (side, x along it seen from outside, z from the ground, width, height to where the head begins, head, parts).
    side: 0 the street, 1 the right end, 2 the track, 3 the left end. [parts]: what [window] or [door] gave"""
    body = box((w, d, h), (0, 0, z0), look(material), name=name)
    out = []
    if L.fine:
        cutters = []
        for side, x, z, ow, oh, head, _ in openings:
            deep = (d if side % 2 == 0 else w) / 2
            cutter = block(outline(ow, oh, head, L(18, 8, 4)), -deep - 0.4, -deep + 0.26, look(reveal or material), "opening")
            cutters.append(move(move(cutter, (x, 0, z)), turn=90 * side))
        # Corners all over the face, so that dirt can be painted on it
        b = bmesh.new(); b.from_mesh(body.data)
        for level in L((0.5, 1.1, 2.2, 3.3), (0.8,), ()): bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, level), plane_no=(0, 0, 1))
        b.to_mesh(body.data); b.free()
        if cutters: carve(body, *cutters)
    paint(body, paints or worn(z0 + h, 3))
    out.append(move(body, at))
    for side, x, z, ow, oh, head, parts in openings:
        deep = (d if side % 2 == 0 else w) / 2
        out += place(place(parts, (x, -deep, z)), at, 90 * side)
    return out


def quoins(w, d, z0, h, at, material, size=(0.46, 0.26, 0.30), gap=0.30, seed=1, other=None):
    """Corner stones, long and short in turn. [other]: what every second one is made of, then all of them are as long"""
    if not L.fine: return []
    rnd = random.Random(seed)
    out = []
    n = int(h / gap)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for i in range(n):
                a, b = (size[0], size[0]) if other else (size[0], size[1]) if i % 2 else (size[1], size[0])
                stone = box((a, b, gap - 0.03), (0, 0, 0), look(other if other and i % 2 else material), 0.0 if not L.high else 0.02)
                if not L.high:
                    m = bmesh.new(); m.from_mesh(stone.data); m.normal_update()
                    bmesh.ops.delete(m, geom=[f for f in m.faces if f.normal.x * sx < -0.5 or f.normal.y * sy < -0.5 or f.normal.z < -0.5], context='FACES')
                    m.to_mesh(stone.data); m.free()
                out.append(toned(move(stone, (at[0] + sx * (w / 2 - a / 2 + 0.05), at[1] + sy * (d / 2 - b / 2 + 0.05), z0 + i * gap)), rnd.uniform(0.90, 1.08)))
    return out


def band(w, d, z, at, material, h=0.16, out=0.08): return [box((w + 2 * out, d + 2 * out, h), (at[0], at[1], z), look(material), 0.03)]


def dentils(w, y, z, count, material, side=1, size=(0.12, 0.14, 0.14), x=0.0):
    """Small blocks under a cornice"""
    if not L.fine: return []
    return slight([box(size, (x + ((i + 0.5) / count - 0.5) * w, y, z), look(material)) for i in range(count)])


# --- roofs ---

def slab(corners, material, thick=0.10, seed=1, rows=None, k=1.0, courses=0):
    """Covering of one slope, given by its corners eave left, eave right, top right, top left. HIGH lays it in courses"""
    a, b, c, d = [Vector(p) for p in corners]
    n = L(courses or 1, 1, 1)
    out = []
    up = (b - a).cross(d - a).normalized()
    m = L(6, 3, 1)
    for i in range(n):
        t0, t1 = i / n, min(1.0, (i + (1.25 if n > 1 else 1)) / n)
        lift0, lift1 = (0.05 * up, 0 * up) if n > 1 else (0 * up, 0 * up)
        g = L(2, 3, 1)
        rows_ = []
        for r in range(g + 1):
            t = t0 + (t1 - t0) * r / g
            left, right = a.lerp(d, t) + lift0.lerp(lift1, r / g), b.lerp(c, t) + lift0.lerp(lift1, r / g)
            rows_.append([left.lerp(right, q / m) for q in range(m + 1)])
        s = grid(rows_, look(material), "slope", smooth=False)
        if s.data.polygons[0].normal.dot(up) < 0: s.data.flip_normals()
        if L.fine: modify(s, "SOLIDIFY", thickness=thick, offset=-1, use_rim=True, use_rim_only=True); settle(s)
        out.append(paint(s, weather(seed, k)))
    return out


def pitched(w, d, eave, rise, at=(0, 0, 0), turn=0, material="slate", ridge="ridge grey", wall=None, over=0.30, ends=0.22, boards="white paint", gutter="iron", seed=1, courses=12, fretted=False, finials=None):
    """Two slopes with the ridge along x, the walls of its gables, ridge tiles, boards along the verges, gutters under the eaves"""
    slope = rise / (d / 2)
    low, top, reach, half = eave - over * slope + 0.06, eave + rise + 0.06, w / 2 + ends, d / 2 + over
    out = []
    out += slab([(-reach, -half, low), (reach, -half, low), (reach, 0, top), (-reach, 0, top)], material, seed=seed, courses=courses)
    out += slab([(reach, half, low), (-reach, half, low), (-reach, 0, top), (reach, 0, top)], material, seed=seed + 1, courses=courses)
    if wall:
        for s in (1, -1): out.append(paint(face([(s * w / 2, -s * d / 2, eave - 0.02), (s * w / 2, s * d / 2, eave - 0.02), (s * w / 2, 0, eave + rise * 0.98)], look(wall)), worn(eave + rise, 2)))
    if L.fine:
        n = L(int(2 * reach / 0.45), max(2, int(2 * reach / 1.1)), 1)
        for i in range(n): out.append(toned(pole((-reach + 2 * reach * (i + 0.02) / n, 0, top + 0.03), (-reach + 2 * reach * (i + 0.98) / n, 0, top + 0.03), 0.11, look(ridge), sides=L(10, 5, 3)), 0.9 + 0.2 * ((i * 7919) % 10) / 10))
        if boards:
            for s in (1, -1):
                for q in (1, -1):
                    x = s * (reach - 0.03)
                    b = grid([[Vector((x, q * half, low - 0.30)), Vector((x, 0, top - 0.32))], [Vector((x, q * half, low - 0.02)), Vector((x, 0, top - 0.02))]], look(boards), "bargeboard", smooth=False)
                    modify(b, "SOLIDIFY", thickness=0.07, offset=0); settle(b); out.append(b)
                    if fretted:
                        m = L(9, 6, 0)
                        for i in range(m):   # as rounds of a saw; seen from both sides
                            t = (i + 0.5) / m
                            p = Vector((x, q * half, low - 0.34)).lerp(Vector((x, 0, top - 0.36)), t)
                            
                            if L.high: out.append(move(from_disc(0.11, 0.05, look(boards), 12), p))
                            else: out.append(face([p + Vector((s * 0.02, a, b)) for a, b in ((-0.12, 0.03), (-0.07, -0.10), (0.07, -0.10), (0.12, 0.03))][::s], look(boards), "fret"))
        if gutter:
            for s in (1, -1): out.append(pole((-reach, s * (half + 0.05), low - 0.06), (reach, s * (half + 0.05), low - 0.06), 0.075, look(gutter), sides=L(8, 4, 3)))
        if finials:
            for s in (1, -1): out.append(lathe([(0.05, top - 0.5), (0.05, top + 0.35), (0.11, top + 0.42), (0.03, top + 0.52), (0.02, top + 0.85), (0, top + 0.9)], look(finials), L(10, 5, 3), "finial", (s * (reach - 0.03), 0, 0)))
    return place(out, at, turn)


def from_disc(r, thick, material, sides):
    """A round plate that looks along x"""
    return move(lathe([(0, -thick / 2), (r, -thick / 2), (r, thick / 2), (0, thick / 2)], material, sides, "disc", smooth=False), tilt=(0, 90))


def hipped(w, d, eave, rise, at=(0, 0, 0), turn=0, material="barrel", ridge="ridge clay", over=0.45, curl=0.0, seed=1, soffit="white paint", gutter=None, courses=9, short=None, belly=0.0, thick=0.12):
    """Four slopes. [curl]: how far its corners rise; [belly]: how far its slopes hang through, as in the east; [short]: how much shorter its ridge is than the eaves on each end"""
    a, b = w / 2 + over, d / 2 + over
    slope = rise / (d / 2)
    low, top = eave - over * slope * (0.6 if belly else 1) + 0.06, eave + rise + 0.06
    short = b * 0.95 if short is None else short
    r = max(0.0, a - short)
    out = []
    n, m = L(10, 4, 1), L(12, 6, 1)
    def point(x0, y0, x1, t, q):
        """q along the eave from -1 to 1, t up the slope"""
        x, y = x0 + (x1 - x0) * t, y0 * (1 - t)
        z = low + (top - low) * (t - belly * math.sin(math.pi * t)) + curl * (1 - t) ** 2 * abs(q) ** 3
        return Vector((x, y, z))
    for side in range(4):
        rows = []
        for i in range(n + 1):
            t, row = i / n, []
            for k in range(m + 1):
                q = -1 + 2 * k / m
                if side % 2 == 0:
                    s = -1 if side == 0 else 1
                    row.append(point(-s * q * a, s * b, -s * q * r, t, q))
                else:
                    s = 1 if side == 1 else -1
                    p = point(0, 0, 0, t, q)
                    row.append(Vector((s * (a + (r - a) * t), s * q * b * (1 - t), p.z)))
            rows.append(row)
        g = grid(rows, look(material), "slope", smooth=bool(belly or curl))
        if g.data.polygons[0].normal.z < 0: g.data.flip_normals()
        if L.fine: modify(g, "SOLIDIFY", thickness=thick, offset=-1, use_rim=True, use_rim_only=True); settle(g); g.data.set_sharp_from_angle(angle=math.radians(40))
        out.append(paint(g, weather(seed + side)))
    if L.fine:
        out.append(pole((-r - 0.1, 0, top + 0.05), (r + 0.1, 0, top + 0.05), 0.12 if not belly else 0.17, look(ridge), sides=L(10, 5, 3)))
        for sx in (-1, 1):
            for sy in (-1, 1):
                line = [point(sx * a, sy * b, sx * r, i / n, 1) + Vector((0, 0, 0.05)) for i in range(n + 1)]
                out += [pole(p, q, 0.10, look(ridge), sides=L(8, 4, 3), cap=False) for p, q in zip(line, line[1:])]
        if soffit: out.append(box((2 * a - 0.12, 2 * b - 0.12, 0.10), (0, 0, low - 0.16), look(soffit)))
        if gutter:
            for s in (1, -1): out.append(pole((-a, s * (b + 0.05), low - 0.07), (a, s * (b + 0.05), low - 0.07), 0.07, look(gutter), sides=L(8, 4, 3)))
            for s in (1, -1): out.append(pole((s * (a + 0.05), -b, low - 0.07), (s * (a + 0.05), b, low - 0.07), 0.07, look(gutter), sides=L(8, 4, 3)))
    return place(out, at, turn)


def downpipe(x, y, z0, z1, material="iron"): return slight([pole((x, y, z0), (x, y, z1), 0.05, look(material), sides=L(8, 4, 3), cap=False)]) if L.fine else []


def chimney(x, y, z0, z1, material="brick", cap="dressed", pots=2, size=(0.70, 0.50)):
    out = [paint(box((*size, z1 - z0), (x, y, z0), look(material)), lambda p, n: 1.0 - 0.45 * max(0.0, (p.z - z0) / (z1 - z0) - 0.35))]
    if not L.fine: return out
    for k, grow in ((0.0, 0.14), (0.15, 0.24)): out.append(toned(box((size[0] + grow, size[1] + grow, 0.13), (x, y, z1 - 0.06 + k), look(cap if k else material), 0.02), 0.75))
    for i in range(pots): out.append(lathe([(0.10, 0), (0.12, 0.08), (0.085, 0.12), (0.075, 0.40), (0.10, 0.45), (0.07, 0.45), (0.06, 0.3), (0, 0.3)] if L.high else [(0.115, 0), (0.08, 0.14), (0.10, 0.45), (0, 0.40)], look("ridge clay"), L(14, 6, 4), "pot", (x + (i - (pots - 1) / 2) * 0.30, y, z1 + 0.20)))
    return out


# --- iron ---

def ribbon(points, wide, thick, material, name="ribbon"):
    """A flat bar bent along points of (x, z), standing in the plane y = 0; [wide] is how much of it one sees"""
    b = bmesh.new()
    rows = []
    for i, (x, z) in enumerate(points):
        p, q = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
        dx, dz = q[0] - p[0], q[1] - p[1]
        k = math.hypot(dx, dz) or 1
        nx, nz = -dz / k * wide / 2, dx / k * wide / 2
        rows.append([b.verts.new((x + sx * nx, y, z + sx * nz)) for sx, y in ((-1, -thick / 2), (1, -thick / 2), (1, thick / 2), (-1, thick / 2))])
    for r, s in zip(rows, rows[1:]):
        for k in range(4): b.faces.new((r[k], r[(k + 1) % 4], s[(k + 1) % 4], s[k]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    return from_bmesh(b, name, material)


def flat(thing):
    """Of a bar only the two broad sides, which is all one sees of a thin one"""
    if L.high: return thing
    b = bmesh.new(); b.from_mesh(thing.data); b.normal_update()
    bmesh.ops.delete(b, geom=[f for f in b.faces if abs(f.normal.y) < 0.7], context='FACES')
    b.to_mesh(thing.data); b.free()
    return thing


def spandrel(reach, drop, material, side=1, turn=0.0):
    """Cast iron bracket: a quarter circle in its corner, rings in between that get smaller towards its point"""
    n = L(12, 5, 2)
    arc = [(side * reach * (1 - math.cos(math.pi / 2 * i / n)), -drop * (1 - math.sin(math.pi / 2 * i / n))) for i in range(n + 1)]
    out = [ribbon(arc, 0.07, 0.06, material, "bracket")]
    if L.fine:
        for t, r in ((0.17, 0.15), (0.34, 0.09)) if L.high else ((0.17, 0.15),):
            m = L(16, 7, 4)
            cx, cz = side * reach * t, -drop * t
            out.append(flat(ribbon([(cx + math.cos(2 * math.pi * i / m) * r, cz + math.sin(2 * math.pi * i / m) * r) for i in range(m + 1)], 0.045, 0.05, material, "scroll")))
    return place(out, turn=turn)


def iron_column(x, y, z, h, material="green paint", base="cream paint", r=0.085, brackets=(0, 180), reach=0.95, drop=0.95):
    """A base with rings, a fluted shaft, a collar, a capital, and brackets each way"""
    if not L.fine: return [pole((x, y, z), (x, y, z + h), r, look(material), sides=3, cap=False)]
    shape = [(r * 2.1, 0), (r * 2.1, 0.10), (r * 1.55, 0.16), (r * 1.55, 0.55), (r * 1.8, 0.60), (r * 1.1, 0.68), (r * 0.9, h - 0.95), (r * 1.5, h - 0.90), (r * 0.95, h - 0.82), (r * 0.95, h - 0.22), (r * 1.9, h - 0.05), (r * 1.9, h)]
    if not L.high: shape = [(r * 2.1, 0), (r * 1.55, 0.14), (r * 1.55, 0.55), (r, 0.66), (r * 0.9, h - 0.95), (r * 1.5, h - 0.88), (r * 0.95, h - 0.78), (r * 1.9, h)]
    out = [lathe([(a, b) for a, b in shape], look(material), L(20, 6, 3), "column")]
    for t in brackets: out += place(spandrel(reach, drop, look(material)), (0, 0, h), t)
    return place(out, (x, y, z))


def valance(length, y, z, material="cream paint", tone=None, drop=0.52, pitch=0.30, cut="point"):
    """Boards side by side with sawn ends along the edge of a canopy"""
    if not L.fine: return [box((length, 0.05, drop * 0.8), (0, y, z - drop * 0.8), look(material))]
    n = int(length / (pitch if not L.high else pitch * 0.66))
    w = length / n
    out = []
    b = bmesh.new()
    for i in range(n):
        x0, x1 = -length / 2 + w * i + 0.012, -length / 2 + w * (i + 1) - 0.012
        m = (x0 + x1) / 2
        shape = [(x0, z), (x0, z - drop * 0.72), (m, z - drop), (x1, z - drop * 0.72), (x1, z)]
        b.faces.new([b.verts.new((x, y + 0.025, q)) for x, q in reversed(shape)][::-1])
        b.faces.new([b.verts.new((x, y - 0.025, q)) for x, q in reversed(shape)])
    t = from_bmesh(b, "valance", look(material))
    for f in t.data.polygons:
        want = 1 if f.center.y > y else -1
        if f.normal.y * want < 0: f.flip()
    out.append(paint(t, lambda p, q: 1.0 - 0.28 * max(0, (z - p.z) / drop)))
    out.append(box((length, 0.10, 0.10), (0, y, z - 0.03), look(tone or material)))
    return out


# --- platforms and what stands on them ---

def platform(length=18.2, wall="blue brick", coping="dressed", floor="slab", line="white paint", tactile=None, back=1.6, seed=4):
    """A wall towards the track, edge stones that overhang it, slabs behind them, a line along the edge, ramps at both ends. Worn where people stand"""
    rnd = random.Random(seed)
    out = [paint(box((length, EDGE - back - 0.12, DECK + 1.2 - 0.1), (0, (EDGE + back) / 2 - 0.06, -1.2), look(wall)), lambda p, n: 0.62 + 0.25 * max(0, p.z / DECK))]
    def tread(p, n): return 1.02 + 0.08 * speckle(p, 1.1, seed) - 0.15 * math.exp(-((p.y - EDGE + 1.5) / 0.8) ** 2) * (1 if abs(p.x) < length * 0.4 else 0.4)
    m = L(36, 9, 1)
    out.append(paint(grid([[Vector((length * (i / m - 0.5), y, DECK)) for i in range(m + 1)] for y in ((back, back + 1.4, EDGE - 1.5, EDGE - 0.60) if L.fine else (back, EDGE - 0.6))], look(floor), "slabs", smooth=False), tread))
    n = L(18, 14, 1)
    for i in range(n):
        x = length * ((i + 0.5) / n - 0.5)
        out.append(toned(box((length / n - (0.035 if L.fine else 0), 0.62, 0.16), (x, EDGE - 0.31, DECK - 0.13 + (rnd.uniform(-0.008, 0.008) if L.fine else 0)), look(coping), 0.03 if L.high else 0), rnd.uniform(0.88, 1.08)))
    if L.fine:
        if line:
            for i in range(n): x = length * ((i + 0.5) / n - 0.5); out.append(toned(box((length / n - 0.02, 0.13, 0.022), (x, EDGE - 0.16, DECK + 0.02), look(line)), rnd.uniform(0.72, 1.0)))
        if tactile: out.append(box((length, 0.34, 0.02), (0, EDGE - 0.82, DECK + 0.005), look(tactile)))
    for s in (-1, 1):
        ramp = box((1.75, EDGE - back - 0.1, DECK + 0.02), (s * (length / 2 + 0.87), (EDGE + back) / 2, 0), look(floor))
        for v in ramp.data.vertices:
            if (v.co.x - s * length / 2) * s > 1 and v.co.z > 0.5: v.co.z = 0.04
        out.append(toned(ramp, 0.94))
        if line and L.fine: out.append(toned(pole((s * length / 2, EDGE - 0.18, DECK + 0.02), (s * (length / 2 + 1.7), EDGE - 0.18, 0.08), 0.05, look(line), sides=4), 0.8))
    return out


def bench(x, y, z=DECK, turn=0.0, slats="bench", iron="iron", w=1.5):
    if not L.fine: return []
    out = [box((w, 0.10, 0.045), (0, -0.19 + i * 0.13, 0.44), look(slats)) for i in range(3)] + [box((w, 0.04, 0.10), (0, 0.24 + i * 0.03, 0.58 + i * 0.16), look(slats)) for i in range(2)]
    for s in (-1, 1): out += place([ribbon([(-0.24, 0.0), (-0.20, 0.42), (0.20, 0.42), (0.26, 0.0)], 0.06, 0.05, look(iron)), ribbon([(0.20, 0.42), (0.33, 0.88)], 0.06, 0.05, look(iron))], (s * w * 0.42, 0, 0), 90)
    return slight(place(out, (x, y, z), turn))


def lamp(x, y, z=DECK, h=3.0, iron="green paint", turn=0.0):
    """Gas lamp: a post with a ladder bar, a lantern with a glowing mantle"""
    out = [lathe([(0.13, 0), (0.13, 0.12), (0.07, 0.2), (0.05, 0.9), (0.04, h - 0.1), (0.09, h)], look(iron), L(14, 5, 3), "post")] if L.fine else [pole((0, 0, 0), (0, 0, h), 0.05, look(iron), sides=3, cap=False)]
    out += [lathe([(0.10, h), (0.19, h + 0.40)], look("lit"), 4 if L.fine else 3, "lantern", smooth=False), lathe([(0.24, h + 0.40), (0.08, h + 0.58), (0.04, h + 0.72), (0, h + 0.72)], look(iron), 4 if L.fine else 3, "hood", smooth=False)]
    if L.fine: out.append(pole((-0.26, 0, h - 0.22), (0.26, 0, h - 0.22), 0.02, look(iron), sides=3))
    return slight(place(out, (x, y, z), turn))


def name_board(x, y, z=DECK, w=2.3, back="maroon", letters="cream paint", posts="cream paint", turn=0.0, high=1.35):
    """The name of the station, in letters nobody can read from so high up"""
    out = [box((w, 0.07, 0.55), (0, 0, high), look(back))]
    if L.fine:
        out += [box((w + 0.12, 0.09, 0.07), (0, 0, high + k), look(posts)) for k in (-0.05, 0.53)] + [box((0.10, 0.12, high + 0.75), (s * (w / 2 + 0.03), 0, 0), look(posts)) for s in (-1, 1)]
        rnd, q = random.Random(7), -w * 0.40
        while q < w * 0.38:
            e = rnd.choice((0.08, 0.11, 0.13))
            for s in (-1, 1): out.append(box((e, 0.02, 0.23), (q + e / 2, s * 0.042, high + 0.16), look(letters)))
            q += e + (0.05 if rnd.random() < 0.8 else 0.14)
    else: out += [pole((s * w / 2, 0, 0), (s * w / 2, 0, high), 0.05, look(posts), sides=3, cap=False) for s in (-1, 1)]
    return slight(place(out, (x, y, z), turn))


def clock(at, r=0.42, turn=0.0, rim="black", face_="white paint"):
    """On a wall that looks to -y before it is turned"""
    steps = L(32, 12, 7)
    def dial(radius, y, material): return sheet([(math.sin(2 * math.pi * i / steps) * radius, math.cos(2 * math.pi * i / steps) * radius) for i in range(steps)], y, look(material), "dial")
    out = [dial(r * 0.84, -0.10, face_)]
    if L.fine:
        out += [move(lathe([(r * 0.82, 0), (r, 0.03), (r, 0.12), (r * 0.82, 0.14)], look(rim), steps, "rim"), tilt=(90, 0))]
        out += [move(box((0.05, 0.02, r * 0.66), (0, 0, 0), look("black")), (0, -0.115, 0), tilt=(0, 50)), move(box((0.06, 0.02, r * 0.46), (0, 0, 0), look("black")), (0, -0.115, 0), tilt=(0, -62))]
        for i in range(12) if L.high else range(0, 12, 3): a = math.pi * i / 6; out.append(move(box((0.035, 0.01, r * 0.12), (0, -0.108, r * 0.66), look("black")), tilt=(0, math.degrees(a))))
    return place(out, at, turn)


def posters(x, y, z, turn=0.0, colors=("red", "blue", "yellow"), frame="green paint"):
    """Painted bills in frames"""
    if not L.fine: return []
    out = []
    for i, c in enumerate(colors):
        q = (i - (len(colors) - 1) / 2) * 0.72
        out += [box((0.62, 0.05, 0.92), (q, -0.03, 0), look(frame)), sheet([(q - 0.25, 0.06), (q - 0.25, 0.86), (q + 0.25, 0.86), (q + 0.25, 0.06)], -0.06, look("cream paint")), sheet([(q - 0.20, 0.30), (q - 0.20, 0.80), (q + 0.20, 0.80), (q + 0.20, 0.30)], -0.066, look(c))]
    return slight(place(out, (x, y, z), turn))


def trolley(x, y, z=DECK, turn=0.0, body="maroon"):
    """A porter's barrow with trunks"""
    if not L.fine: return [box((1.5, 0.8, 0.9), (x, y, z), look("leather"))]
    out = [box((1.55, 0.80, 0.07), (0, 0, 0.44), look(body))] + [box((0.05, 0.80, 0.55), (-0.76, 0, 0.44), look(body)), pole((0.78, 0, 0.45), (1.25, 0, 0.62), 0.025, look("iron"), sides=3)]
    for sx in (-0.5, 0.5):
        for sy in (-0.36, 0.36): out.append(move(from_disc(0.20, 0.05, look("iron"), L(14, 7, 4)), (sx, sy, 0.20), turn=90))
    for (px, py, pz), size, c in (((-0.35, 0, 0.51), (0.72, 0.52, 0.42), "leather"), ((0.35, 0.05, 0.51), (0.60, 0.48, 0.34), "oak"), ((-0.22, 0, 0.93), (0.54, 0.38, 0.26), "maroon"), ((0.38, 0, 0.85), (0.42, 0.34, 0.24), "leather")):
        out.append(box(size, (px, py, pz), look(c), 0.02, turn=px * 20))
        out.append(box((0.05, size[1] + 0.02, size[2] + 0.02), (px, py, pz), look("gilt"), turn=px * 20))
    return slight(place(out, (x, y, z), turn))


def churn(x, y, z=DECK): return slight([lathe([(0.17, 0), (0.17, 0.45), (0.09, 0.60), (0.12, 0.68), (0, 0.70)], look("tin"), L(14, 7, 4), "churn", (x, y, z))]) if L.fine else []


def tub(x, y, z=DECK, plants="flowers"):
    """Half a barrel with something in flower: the pride of every station master"""
    if not L.fine: return []
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=L(3, 1, 1), radius=0.34)
    bush = from_bmesh(b, "bush", look("leaves"), True)
    rnd = random.Random(int(x * 10))
    out = [lathe([(0.24, 0), (0.30, 0.36), (0.26, 0.36), (0.26, 0.30)], look("oak"), L(16, 7, 4), "tub"), move(paint(bush, lambda p, n: 0.7 + 0.5 * max(0, n.z)), (0, 0, 0.48), size=(1, 1, 0.7))]
    for i in range(7): a = i * 2.4; out.append(box((0.09, 0.09, 0.07), (math.cos(a) * 0.20 * (1 + i % 2 * 0.3), math.sin(a) * 0.20, 0.66 - 0.05 * (i % 3)), look(plants), turn=i * 30))
    return slight(place(out, (x, y, z)))


def railing(points, z, h=1.05, material="white paint", pitch=0.34, posts=1.9):
    """Fence of pales with two rails"""
    if not L.fine: return []
    out = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        long = math.hypot(x1 - x0, y1 - y0)
        turn = math.degrees(math.atan2(y1 - y0, x1 - x0))
        n = int(long / pitch)
        part = [box((long, 0.05, 0.09), (long / 2, 0, k * h), look(material)) for k in (0.25, 0.75)]
        b = bmesh.new()
        for i in range(n):
            c = long * (i + 0.5) / n
            for s in (-1, 1):
                v = [b.verts.new((c + s * a * 0.055, s * 0.045, q)) for a, q in ((-1, 0.05), (1, 0.05), (1, h * 0.90), (0, h), (-1, h * 0.90))]
                f = b.faces.new(v); f.normal_update()
                if f.normal.y * s < 0: f.normal_flip()
        part.append(from_bmesh(b, "pales", look(material)))
        out += place(part, (x0, y0, z), turn)
    return slight(out)

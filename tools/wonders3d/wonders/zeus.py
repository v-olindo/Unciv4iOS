"""Statue of Zeus at Olympia by Phidias, about 435 BC: 12 m of gold and ivory on a throne of ebony, lost since late antiquity. After Pausanias (V 11) and coins of Elis: seated, his cloak over one
shoulder, a sceptre in the left hand, a Victory on the right.
The body is asphaltango's model (CC BY), mirrored: it goes back to Greenough's George Washington of 1840, who had sat him down as Phidias's Zeus. The Victory is that of Samothrace, scanned by
cosmowenman (CC BY). In truth he sat inside the temple; here the walls and the roof over him are left away, and the Doric columns stand around him as a court."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import kit
import matter
import scans
from matter import linear

NAME = "Statue of Zeus"
SCALE = 0.0170
VIEWS = ((0, 20), (40, 24), (180, 24), (0, 44))
REACH = 0.25
CLOSE = 21000

FLOOR = 0.75            # of the court, above the land
SEAT = (0.0, 2.2)       # where he sits
PLINTH = 1.35           # height of his base
BIG = 1.16              # the model is ten high, up to his raised finger
W, FRONT, BACK = 9.4, -8.6, 7.9     # half the width of the court, its front and its back, at the middle of the columns


def zeus(ivory, gold, hair, ebony):
    o = scans.load("zeus", turn=180)
    scans.fit(o, 10.0)
    with kit.edit(o) as b:
        for v in b.verts: v.co.x = -v.co.x
        bmesh.ops.reverse_faces(b, faces=b.faces)
        # Without the slab with its modern inscription
        bmesh.ops.delete(b, geom=[f for f in b.faces if f.calc_center_median().z < 0.53 or f.calc_center_median().y < -4.46], context="FACES")
    head = [m.name for m in o.data.materials].index("zeus-2")

    def kind(p, was):
        """0 skin, 1 cloth, 2 hair, 3 throne"""
        x, y, z = p
        if was == head: return 0 if abs(x + 0.34) < 0.40 and 8.06 < z < 8.74 and y < 2.12 else 2
        if z < 1.5:
            if z > 0.55 and y < -2.45 and -2.0 < x < -0.95 and z < 1.36: return 0          # the foot that is put forward
            if z > 0.86 and -0.1 < x < 1.0 and -2.3 < y < -0.5: return 0                    # the other one, on its stool
            if z < 0.90: return 3
        if z < 3.4 and (abs(x + 0.2) > 1.85 and y > -0.7 or y > 0.5): return 3
        if y > 3.0 and z < 5.4 or abs(x + 0.2) > 1.75 and y > 2.55 and z < 5.3: return 3    # back, and the figures on it
        if x > 2.45 and z > 6.80 or z > 7.72 and x > 1.9: return 0                          # the raised arm
        if x < -1.15 and (z > 4.55 and y < 1.1 or z > 5.0) and y < 2.9: return 0            # the other one
        if z > 5.02 + 0.10 * math.sin(x * 2) and x < 1.22 + max(0, z - 7.0) * 0.9 and y < 2.75: return 0    # chest
        return 1
    kinds = [kind(p.center, p.material_index) for p in o.data.polygons]
    o.data.materials.clear()
    for m in (ivory, gold, hair, ebony): o.data.materials.append(m)
    o.data.polygons.foreach_set("material_index", kinds)
    o.data.transform(Matrix.Translation((SEAT[0] - 0.1, SEAT[1], FLOOR + PLINTH)) @ Matrix.Scale(BIG, 4) @ Matrix.Translation((0, 0, -0.53)))
    o["texels"] = 1.9
    return scans.plain_share(o, 9000)


def at(x, y, z): return Vector((SEAT[0] - 0.1 + x * BIG, SEAT[1] + y * BIG, FLOOR + PLINTH + (z - 0.53) * BIG))


def attributes(gold, ivory):
    """Sceptre with its eagle, and Victory on his hand with a ribbon and a wreath"""
    out = []
    low, high = at(3.16, 1.62, 0.53), at(3.16, 1.86, 11.0)
    out.append(kit.pipe("sceptre", [tuple(low.lerp(high, k / 6)) for k in range(7)], 0.11, gold, 12, 6))
    for k in (0.3, 0.62, 0.9): out.append(kit.lathe("knob", [(0, -0.16), (0.2, -0.05), (0.2, 0.05), (0, 0.16)], tuple(low.lerp(high, k)), gold, 16, 6))
    wings = []
    for s in (-1, 1): wings.append([(s * 0.10, 0, 0.15), (s * 0.42, 0.05, 0.62), (s * 0.95, 0.12, 0.80), (s * 0.88, 0.12, 0.38), (s * 0.45, 0.06, 0.02)])
    for w in wings:
        q = kit.mesh("eagle", [high + Vector(p) for p in w], [(0, 1, 2, 3, 4)], gold)
        kit.thick(q, 0.09, 0.0)
        out.append(q)
    for r, p, s in ((0.24, (0, 0, 0.12), (0.8, 0.9, 1.6)), (0.13, (0, -0.16, 0.60), (0.8, 1.3, 1))):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=r, location=high + Vector(p))
        e = bpy.context.object
        e.name, e.scale = "eagle", s
        kit.paint(e, gold)
        out.append(e)
    n = scans.load("nike", faces=40000)
    low, high = scans.bounds(n)
    scans.keep(n, lambda c: c.z > low.z + (high.z - low.z) * 0.075)
    scans.fit(n, 2.35)
    n.data.materials.clear()
    n.data.materials.append(gold)
    hand = at(-2.45, -1.75, 4.72)
    n.data.transform(Matrix.Translation(hand + Vector((0.1, 0, 0.1))) @ Matrix.Rotation(math.radians(28), 4, "Z"))
    low, high = scans.bounds(n)
    scans.plain_share(n, 900)
    out += [n, kit.lathe("globe", [(0, 0), (0.42, 0.02), (0.42, 0.16), (0, 0.18)], tuple(hand - Vector((-0.1, 0, 0.05))), gold, 24, 10)]
    # That of Samothrace has lost her head
    neck = hand + Vector((-0.16, -0.28, 2.16))
    for r, d in ((0.17, (0, 0, 0.16)), (0.10, (0.06, 0.17, 0.24))):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=r, location=neck + Vector(d))
        e = bpy.context.object
        e.name = "her head"
        kit.paint(e, ivory if r > 0.12 else gold)
        out.append(e)
    return out


def doric(name, place, height, r, mat):
    """Twenty flutes, a little swelling, echinus and abacus"""
    flutes, rows = 20, 12
    n = flutes * 4
    def ring(radius, deep): return [(radius * (1 - deep * abs(math.sin(math.pi * i / 4)) ** 0.8) * math.cos(math.tau * i / n), radius * (1 - deep * abs(math.sin(math.pi * i / 4)) ** 0.8) * math.sin(math.tau * i / n)) for i in range(n)]
    verts, faces = [], []
    shaft = height - r * 1.05
    levels = [(shaft * k / rows, r * (1 - 0.22 * (k / rows) ** 1.5), 0.10) for k in range(rows + 1)] + [(shaft + 0.02, r * 0.82, 0), (shaft + r * 0.45, r * 1.22, 0), (shaft + r * 0.58, r * 1.22, 0)]
    for z, radius, deep in levels: verts += [(x, y, z) for x, y in ring(radius, deep)]
    for k in range(len(levels) - 1): faces += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
    fine = kit.mesh(name, verts, faces, mat, smooth=True)
    kit.shade(fine, 35)
    fine["fine only"] = True
    plain = kit.lathe(name, [(r * 0.97, 0), (r * 0.90, shaft * 0.5), (r * 0.76, shaft), (r * 1.22, shaft + r * 0.45), (r * 1.22, shaft + r * 0.58)], (0, 0, 0), mat, 10, 10)
    plain["plain only"] = True
    top = kit.box("abacus", (2.6 * r, 2.6 * r, r * 0.47), (0, 0, shaft + r * 0.58), mat, 0.03)
    for o in (fine, plain, top): o.location = Vector(place) + Vector((0, 0, o.location.z))
    return [fine, plain, top]


def court(stone, stucco, roof, blue, red, black, gold, white):
    out = []
    # Three steps, and paving
    for k, z in ((2, -0.5), (1, 0.25), (0, 0.5)):
        h = (0.75, 0.25, 0.25)[2 - k]
        w, d = 2 * (W + 1.0 + 0.45 * k), BACK - FRONT + 2.0 + 0.9 * k
        s = kit.box("step", (w, d, h), (0, (FRONT + BACK) / 2, z), stone, 0.05)
        kit.worn(s, 0.07, 1.1, 4, "VORONOI", "fine joints")
        out.append(s)
    # Before him black stone from Eleusis with a rim of marble, which held the oil that kept the ivory from splitting
    out.append(kit.box("black floor", (7.6, 5.4, 0.06), (0, SEAT[1] - 7.3, FLOOR + 0.0), black))
    for x, y, w, d in ((0, SEAT[1] - 10.1, 8.2, 0.3), (-3.95, SEAT[1] - 7.3, 0.3, 5.6), (3.95, SEAT[1] - 7.3, 0.3, 5.6)): out.append(kit.box("rim", (w, d, 0.24), (x, y, FLOOR), white, 0.04))
    # His base: blue black stone with gilded figures
    out += [kit.box("base", (8.0, 11.0, 0.3), (0, SEAT[1], FLOOR), stone, 0.05), kit.box("base", (7.5, 10.5, PLINTH - 0.55), (0, SEAT[1], FLOOR + 0.3), black, 0.04), kit.box("base", (7.9, 10.9, 0.25), (0, SEAT[1], FLOOR + PLINTH - 0.25), stone, 0.05)]
    for s, n in (("front", 9), ("left", 11), ("right", 11)):
        for i in range(n):
            u = (i - (n - 1) / 2) * 0.76
            p = (u, SEAT[1] - 5.28, FLOOR + 0.36) if s == "front" else ((-1 if s == "left" else 1) * 3.78, SEAT[1] + u * 1.15, FLOOR + 0.36)
            f = kit.lathe("relief", [(0.13, 0), (0.17, 0.25), (0.11, 0.42), (0.03, 0.47), (0.09, 0.56), (0.0, 0.66)], p, gold, 10, 5)
            f.scale = (1, 0.6, 1) if s == "front" else (0.6, 1, 1)
            out.append(f)
    for o in out: o["from"] = 1
    # Columns on three sides
    high, r = 5.6, 0.50
    places = [(x, BACK) for x in [-W + 2 * W * i / 7 for i in range(8)]] + [(s * W, FRONT + (BACK - FRONT) * i / 6) for s in (-1, 1) for i in range(6)]
    for i, (x, y) in enumerate(places):
        for o in doric("column", (x, y, FLOOR), high, r, stucco):
            o["from"] = 1 if y > 5 and abs(x) < 7 else 2
            out.append(o)
    z = FLOOR + high
    runs = [((0, BACK), 2 * W + 1.0, 0.0)] + [((s * W, (FRONT + BACK) / 2), BACK - FRONT + 1.0, math.pi / 2) for s in (-1, 1)]
    for (x, y), length, turn in runs:
        parts = [kit.box("architrave", (length, 0.92, 0.62), (0, 0, 0), stucco, 0.03), kit.box("frieze", (length, 0.84, 0.66), (0, 0, 0.66), red), kit.box("cornice", (length + 0.5, 1.5, 0.24), (0, 0, 1.32), stucco, 0.04)]
        n = int(length / 1.34)
        for i in range(n + 1):
            for s in (-1, 1): parts.append(kit.box("triglyph", (0.54, 0.08, 0.66), ((i - n / 2) * (length - 0.55) / n, s * 0.45, 0.66), blue, 0.02))
        kit.moved(parts, Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, "Z"))
        for o in parts: o["from"] = 3
        out += parts
    for s in (-1, 1): out.append(kit.stage([kit.box("corner", (2.0, 2.0, 0.62), (s * (W - 0.1), BACK - 0.1, z + 1.5), stucco)], 4)[0])
    # A lean-to roof over the walk, down towards the outside, on a wall with a painted foot
    z += 1.56
    for (x, y), length, turn in runs:
        side = 0 if turn == 0 else (1 if x > 0 else -1)
        n = int(length / 0.5)
        m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(0 if side == 0 else -math.pi / 2 * side, 4, "Z")
        rows = [kit.prism("tiles", [(-0.85, 0.62), (1.0, 0.0), (1.0, 0.14), (-0.85, 0.80)], length + 0.7, mat=roof)]
        rows[0].matrix_world = Matrix(((0, 0, 1, -(length + 0.7) / 2), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        for i in range(n + 1):
            c = kit.pipe("cover tile", [((i - n / 2) * (length + 0.3) / n, -0.85, 0.82), ((i - n / 2) * (length + 0.3) / n, 1.02, 0.17)], 0.10, roof, 8, 4)
            c["fine only"] = True
            rows.append(c)
        kit.moved(rows, m)
        for o in rows: o["from"] = 4
        out += rows
    return out


def land(grass, gravel):
    n, m = 84, 84
    size = 15.6
    verts, faces = [], []
    for j in range(m + 1):
        for i in range(n + 1):
            x, y = (2 * i / n - 1) * size, (2 * j / m - 1) * size - 0.4
            away = max(abs(x) - W - 1.9, abs(y + 0.35) - 10.0, 0)
            z = 0.22 - 0.075 * away + 0.10 * noise.noise(Vector((x * 0.35, y * 0.35, 2)))
            verts.append((x, y, z))
            if i < n and j < m: faces.append((j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i))
    def worn(n_, c, r):
        x, y, _ = n_.split(n_.place())
        way = n_.times(n_.ramp(n_.plus(n_.math("ABSOLUTE", x), n_.times(n_.noise(0.7, 4), 3.0)), 5.2, 3.2), n_.ramp(y, -6, -9))
        edge = n_.math("MAXIMUM", n_.math("SUBTRACT", n_.math("ABSOLUTE", x), W + 1.9), n_.math("SUBTRACT", n_.math("ABSOLUTE", n_.plus(y, 0.35)), 10.0))
        near = n_.ramp(n_.plus(edge, n_.times(n_.noise(0.9, 4), 1.6)), 1.7, 0.9)
        soil = n_.mix(n_.ramp(n_.noise(1.2, 5), 0.4, 0.6), linear("#BBA883"), linear("#9F8A63"))
        return n_.mix(n_.times(n_.math("MAXIMUM", way, near), 0.85), c, soil), r
    turf = matter.material("sacred grove", linear("#74823F"), 0.95, tones=[linear("#8C924B"), linear("#5C6E33")], dirt=linear("#3C4722"), hollow=0.6, reach=0.8, grain=(0.9, 0.2), more=worn)
    o = kit.mesh("grove", verts, faces, turf, smooth=True)
    d = o.modifiers.new("plain grove", "DECIMATE")
    d.ratio = 0.06
    kit.worn(o, 0.12, 0.35, 2, name="fine turf", simple=False)
    o["fade"], o["bends"], o["texels"] = [12.4, 15.2], 1, 0.6
    return [o]


def olives():
    """Wild olives, from which the wreaths of the victors were cut"""
    rng = random.Random(77)
    leaf = matter.material("olive", linear("#76835A"), 0.85, tones=[linear("#8C9870"), linear("#5C6B42")], dirt=linear("#2A331E"), hollow=0.9, reach=0.8, grain=(0.8, 0.25))
    bark = matter.timber("bark", "#7C6A55")
    lumps, out = [], []
    for x, y in ((-12.0, -3.5), (-11.9, 5.0), (12.1, 1.5), (11.9, 8.2), (-7.6, 11.0), (1.5, 11.4), (8.4, 10.9), (-10.6, -10.4), (11.0, -9.6)):
        h = rng.uniform(1.5, 2.1)
        out.append(kit.pipe("trunk", [(x, y, -0.1), (x + rng.uniform(-0.3, 0.3), y + rng.uniform(-0.3, 0.3), h * 0.6), (x, y, h)], 0.22, bark, 8, 4))
        for k in range(7):
            a = rng.uniform(0, math.tau)
            lumps.append((Vector((x + 0.75 * math.cos(a) * rng.random(), y + 0.75 * math.sin(a) * rng.random(), h + rng.uniform(0.2, 1.1))), rng.uniform(0.6, 0.95), 0.8))
    return out + [kit.crowns("olives", lumps, leaf, 0.13, 0.04, 9)]


def works(wood, board, ivory, clay, stone):
    """Phidias built a core of timber and clothed it with ivory and sheets of gold made in his workshop beside the temple"""
    out = []
    x0, x1, y0, y1 = SEAT[0] - 3.1, SEAT[0] + 3.0, SEAT[1] - 2.2, SEAT[1] + 3.6
    base = FLOOR + PLINTH
    def core(top):
        parts = []
        for x in (-1.5, 0.0, 1.5):
            for y in (1.2, 2.7): parts.append(kit.bar("core", (x, SEAT[1] + y, base), (x * 0.7, SEAT[1] + y, base + top), 0.28, wood))
        for k in range(1, int(top / 1.5) + 1):
            for y in (1.2, 2.7): parts.append(kit.bar("core", (-1.6, SEAT[1] + y, base + 1.5 * k), (1.6, SEAT[1] + y, base + 1.5 * k), 0.2, wood))
            for x in (-1.5, 1.5): parts.append(kit.bar("core", (x * 0.9, SEAT[1] + 1.1, base + 1.5 * k), (x * 0.9, SEAT[1] + 2.8, base + 1.5 * k), 0.2, wood))
        return parts
    out += kit.stage(core(6.0), 1, 2) + kit.stage(core(9.6), 3, 3)
    out += kit.stage(kit.scaffold("scaffold", x0 - 0.6, x1 + 0.6, y0 - 1.6, y1 + 0.4, base, 4.6, wood, 2.5, 2.3, board, sides="new", thick=0.15), 2, 2)
    out += kit.stage(kit.scaffold("scaffold", x0 - 0.6, x1 + 0.6, y0 - 1.6, y1 + 0.4, base, 8.6, wood, 2.5, 2.2, board, sides="new", thick=0.15), 3, 3)
    out += kit.stage(kit.scaffold("scaffold", x0 - 0.6, x1 + 0.9, y0 + 2.0, y1 + 0.4, base, 10.4, wood, 2.5, 2.1, board, sides="ne", thick=0.15), 4, 4)
    # Drums of columns waiting, tusks and moulds
    for stage, places in ((1, ((-9.6, -4.0), (-9.3, -1.0), (9.2, -5.0), (9.5, -2.2), (9.3, 1.0), (-9.4, 2.5))), (2, ((-8.9, 1.0), (9.0, 0.6)))):
        drums = []
        for i, (x, y) in enumerate(places):
            d = kit.lathe("drum", [(0, 0), (0.5, 0), (0.48, 0.9), (0, 0.9)], (x * 0.93, y, FLOOR), stone, 24, 10)
            drums += [d] + kit.copies(d, [(x * 0.93, y, FLOOR + 0.9)] if i % 2 else [(x * 0.93, y + 1.15, FLOOR)])
        out += kit.stage(drums, stage, stage)
    for stage in (1, 2, 3):
        parts = []
        for k in range(4): parts.append(kit.pipe("tusk", [(-5.9 + 0.35 * k, -6.8, FLOOR + 0.1), (-5.75 + 0.35 * k, -6.1, FLOOR + 0.34), (-5.9 + 0.35 * k, -5.3, FLOOR + 0.1)], 0.13, ivory, 10, 5, [1.0, 0.8, 0.25]))
        parts += [kit.box("bench", (2.4, 0.9, 0.75), (5.9, -5.6, FLOOR), board, 0.03)]
        for k in range(3): parts.append(kit.lathe("mould", [(0, 0.45), (0.18, 0.40), (0.25, 0.0)], (5.2 + 0.7 * k, -5.6, FLOOR + 0.75), clay, 14, 6))
        out += kit.stage(parts, stage, stage)
    out += kit.stage(kit.crane("derrick", (4.9, 5.9, FLOOR), 9.0, 5.0, wood, turn=-2.5), 1, 3)
    return out


def build():
    ivory = matter.material("ivory", linear("#EAD9BC"), 0.42, tones=[linear("#E0CAA6"), linear("#F0E4CE")], dirt=linear("#8E6E49"), hollow=0.75, reach=0.35, grain=(1.5, 0.05))
    gold = matter.gilded("sheets of gold")
    hair = matter.material("gilded hair", (0.92, 0.62, 0.22), 0.34, 1.0, dirt=(0.30, 0.17, 0.05), hollow=0.9, reach=0.25, worn=(1.0, 0.80, 0.36), edge=0.6, grain=(2, 0.06))
    ebony = matter.material("ebony and gold", (0.62, 0.40, 0.14), 0.38, 1.0, dirt=(0.045, 0.030, 0.022), hollow=1.0, reach=0.8, worn=(1.0, 0.76, 0.32), edge=0.9, grain=(1.5, 0.1))
    stone = matter.material("limestone", linear("#B5A78B"), 0.88, tones=[linear("#A39475"), linear("#C4B89E")], dirt=linear("#71613F"), hollow=0.7, reach=0.5, worn=linear("#EADFC8"), edge=0.3, grain=(1.2, 0.1))
    stucco = matter.material("stucco of marble dust", linear("#D2C8B2"), 0.7, tones=[linear("#C3B699")], dirt=linear("#8C7C5E"), hollow=0.65, reach=0.4, streaks=(linear("#B5A688"), 0.3), grain=(1.2, 0.05))
    roof = matter.material("tiles of fired clay", linear("#B5795A"), 0.8, tones=[linear("#A2664A"), linear("#C58B69")], dirt=linear("#6E5C40"), hollow=0.8, reach=0.25, grain=(1.5, 0.12))
    blue = matter.material("blue", linear("#2F4F7C"), 0.7, dirt=linear("#16263D"), hollow=0.5, reach=0.2, grain=(2, 0.1))
    red = matter.material("red", linear("#9A3E2C"), 0.7, tones=[linear("#8A3526")], dirt=linear("#4A1C13"), hollow=0.5, reach=0.3, grain=(2, 0.1))
    black = matter.material("stone of Eleusis", linear("#33363D"), 0.25, tones=[linear("#41454D")], dirt=linear("#16181B"), hollow=0.4, reach=0.4, grain=(1.5, 0.12))
    white = matter.marble()
    wood, board = matter.timber(), matter.timber("boards", "#C29A66")
    god = zeus(ivory, gold, hair, ebony)
    base = FLOOR + PLINTH
    god["rise"] = [0.0, base + 3.1, base + 6.7, 999.0]
    signs = attributes(gold, ivory)
    for o in signs: o["from"] = 5
    return [god] + signs + court(stone, stucco, roof, blue, red, black, gold, white) + land(None, None) + olives() + works(wood, board, ivory, matter.material("fired clay", linear("#B9805C"), 0.9), stone)

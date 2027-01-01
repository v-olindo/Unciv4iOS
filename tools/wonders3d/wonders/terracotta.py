"""The Terracotta Army of the First Emperor, 210 BC: a part of pit 1 as it was laid out, open. Three ranks of light infantry in front, behind them columns between walls of rammed earth, and teams of four before chariots.
Warrior by pixol3d, kneeling archer by 3D-hannover (a cast from Xi'an), horse by tauricity (all CC BY). Pit, walls, paving, chariots and the Emperor's mound behind are modelled."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import kit
import matter
import scans
from matter import linear

NAME = "Terracotta Army"
SCALE = 0.0215
VIEWS = ((0, 40), (40, 34), (180, 30), (0, 62))
REACH = 0.12
CLOSE, USUAL = 22000, 6500

LANES = 4           # columns of soldiers
ABREAST, SPACE = 3, 0.92
WALL = 0.95
LANE = ABREAST * SPACE + 0.25
HALF = (LANES * LANE + (LANES - 1) * WALL) / 2
FRONT, BACK = -6.6, 5.4
FLOOR, RIM = 0.25, 1.9


def lane(i): return -HALF + LANE / 2 + i * (LANE + WALL)


def figure(name, height, faces, turn, clay, plain):
    o = scans.load(name, turn=turn, faces=faces, weld=1e-4)
    scans.largest(o, 0.02)
    scans.fit(o, height)
    o.data.materials.clear()
    o.data.materials.append(clay)
    o["plain faces"] = plain
    simple = None
    if name == "archer":
        # Its surface is in thousands of scraps, which Blender cannot make simpler: the simple version is made from a skin around it
        simple = o.copy()
        simple.data = o.data.copy()
        kit.link(simple)
        kit.thick(simple, 0.035)
        simple = kit.fused("archer", [simple], 0.010, clay, smooth=4, few=1.0)
        simple.modifiers.clear()
        scans.largest(simple, 0.05)
        scans.plain_share(simple, 3000)
        simple = kit.applied(simple)
        simple["plain only"], simple["plain faces"], o["fine only"] = True, plain, True
        bpy.context.scene.collection.objects.unlink(simple)
    bpy.context.scene.collection.objects.unlink(o)
    return [o] + ([simple] if simple else [])


def army(clay):
    """Everyone stands a little differently, and when they came out of the kiln is when they appear"""
    rng = random.Random(210)
    warrior, archer, horse = figure("warrior", 1.92, 5600, 0, clay, 146), figure("archer", 1.30, 5600, 0, clay, 128), figure("horse", 1.80, 6500, 90, clay, 220)
    out = []
    def put(kind, x, y, stage, turn=0.0, size=1.0):
        at = (x + rng.uniform(-0.05, 0.05), y + rng.uniform(-0.05, 0.05), FLOOR - 0.03)
        look = (0, 0, math.radians(turn + rng.uniform(-5, 5)))
        s = size * rng.uniform(0.96, 1.05)
        wide = s * rng.uniform(0.97, 1.03)
        for one in kind:
            o = one.copy()
            o.location, o.rotation_euler, o.scale = at, look, (wide, s, s)
            kit.link(o)
            scans.plain_share(o, one["plain faces"])
            o["from"], o["bends"] = stage, 1
            out.append(o)
    # The vanguard, right across the pit; the men at the sides look outwards
    n = int((2 * HALF - 0.4) / SPACE) + 1
    for row in range(2):
        for i in range(n):
            x = (i - (n - 1) / 2) * (2 * HALF - 0.9) / (n - 1)
            put(archer if row == 0 else warrior, x, FRONT + 0.85 + row * 1.15, 4 if i < n / 2 else 5)
    # Columns; the two inner ones have horses in front
    for i in range(LANES):
        first = FRONT + 3.55
        rows = int((BACK - 0.5 - first) / 1.14) + 1
        skip = 0
        if i in (1, 2):
            for k in range(4): put(horse, lane(i) + (k - 1.5) * 0.74, first + 0.55, 3 if i == 1 else 5)
            out.extend(chariot(lane(i), first + 2.75, 3 if i == 1 else 5))
            skip = 4
        for r in range(skip, rows):
            for k in range(ABREAST): put(warrior, lane(i) + (k - (ABREAST - 1) / 2) * SPACE, first + r * 1.14, (2, 3, 4, 5)[i] if r < rows - 1 or i < 2 else 5)
    return out


def chariot(x, y, stage):
    wood = bpy.data.materials.get("lacquered wood") or matter.material("lacquered wood", linear("#6A4128"), 0.7, tones=[linear("#57331F"), linear("#7B5236")], dirt=linear("#25160D"), hollow=0.6, reach=0.3, grain=(3, 0.2))
    out = [kit.box("car", (1.35, 1.0, 0.10), (x, y, FLOOR + 0.58), wood, 0.02), kit.bar("pole", (x, y - 0.3, FLOOR + 0.62), (x, y - 2.6, FLOOR + 1.05), 0.09, wood), kit.bar("yoke", (x - 1.35, y - 2.3, FLOOR + 1.20), (x + 1.35, y - 2.3, FLOOR + 1.20), 0.08, wood), kit.bar("axle", (x - 0.98, y, FLOOR + 0.55), (x + 0.98, y, FLOOR + 0.55), 0.09, wood)]
    for s in (-1, 1):
        out.append(kit.box("side", (0.06, 1.0, 0.42), (x + s * 0.65, y, FLOOR + 0.66), wood, 0.015))
        w = kit.pipe("wheel", [(x + s * 0.86, y + 0.55 * math.cos(a), FLOOR + 0.55 + 0.55 * math.sin(a)) for a in (math.tau * k / 20 for k in range(20))], 0.05, wood, 8, 4, closed=True)
        out.append(w)
        for k in range(8):
            a = math.tau * k / 8
            out.append(kit.bar("spoke", (x + s * 0.86, y, FLOOR + 0.55), (x + s * 0.86, y + 0.55 * math.cos(a), FLOOR + 0.55 + 0.55 * math.sin(a)), 0.045, wood))
    out.append(kit.box("front", (1.35, 0.06, 0.62), (x, y - 0.48, FLOOR + 0.66), wood, 0.015))
    return kit.stage(out, stage, 5)


def pit_edge(x, y):
    """How far outside the pit, in metres; negative within"""
    return max(abs(x) - HALF - 0.25, FRONT - 0.2 - y, y - BACK - 0.3)


MOUND = (0.0, 11.3)


def shore(x, y): return ((abs(x) / 12.6) ** 2.7 + (abs(y - 3.0) / 14.6) ** 2.7) ** (1 / 2.7)     # 1 where its ground ends


def ground(x, y):
    d = pit_edge(x, y)
    rough = 0.10 * noise.noise(Vector((x * 0.6, y * 0.6, 1))) + 0.05 * noise.noise(Vector((x * 1.7, y * 1.7, 4)))
    # In front the bank is low, and one looks over it
    rim = RIM * (0.34 + 0.66 * min(1, max(0, (y - FRONT) / 7.0)))
    if d > 0: h = FLOOR + rim * min(1, d / 0.28) ** 0.6 if d < 0.28 else FLOOR + rim - max(0, d - 1.3) * 0.30 * (0.55 + 0.45 * min(1, d / 4)) + rough * 2.0
    else: h = FLOOR - 0.15
    # The mound of the tomb: a pyramid with a flat top, its edges worn round
    mx, my = abs(x - MOUND[0]) / 1.35, abs(y - MOUND[1])
    away = (mx ** 3.2 + my ** 3.2) ** (1 / 3.2)
    if d > 0.5: h = max(h, min(5.2 + rough, 5.2 + 2.6 - 1.02 * away + 0.5 * noise.noise(Vector((x * 0.35, y * 0.35, 9)))) * min(1, (d - 0.5) / 1.4) + h * (1 - min(1, (d - 0.5) / 1.4)))
    return h


def land(loess):
    def cover(n, c, r):
        """Turf on the land and the mound; bare earth in the pit, on its edge and where people go"""
        x, y, z = n.split(n.place())
        out = n.math("MAXIMUM", n.math("SUBTRACT", n.math("ABSOLUTE", x), HALF + 0.25), n.math("MAXIMUM", n.math("SUBTRACT", FRONT - 0.2, y), n.math("SUBTRACT", y, BACK + 0.3)))
        out = n.plus(out, n.times(n.math("SUBTRACT", n.noise(0.9, 5), 0.5), 2.2))
        green = n.mix(n.ramp(n.noise(0.5, 5), 0.38, 0.62), linear("#6F8040"), linear("#8C8F4E"))
        green = n.mix(n.ramp(n.noise(1.4, 5), 0.5, 0.7), green, linear("#566C32"))
        green = n.mix(n.times(n.hollow(0.8), 0.7), green, linear("#3A4722"))
        return n.mix(n.ramp(out, 0.75, 1.5), c, green), r
    soil = matter.material("loess", linear("#B8966A"), 0.96, tones=[linear("#A6845A"), linear("#C8A87C")], dirt=linear("#6A4F33"), hollow=0.7, reach=0.5, grain=(1.6, 0.15), more=cover)
    x0, x1, y0, y1, nx, ny = -13.0, 13.0, -12.0, 18.4, 165, 190
    verts, faces = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
            edge = shore(x, y) + 0.07 * noise.noise(Vector((x * 0.25, y * 0.25, 3)))
            z = ground(x, y)
            if pit_edge(x, y) > 0.3: z -= (z + 0.6) * min(1, max(0, (edge - 0.72) / 0.28)) ** 1.4
            verts.append((x, y, z))
            if i < nx and j < ny: faces.append((j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i))
    o = kit.mesh("land", verts, faces, soil, smooth=True)
    with kit.edit(o) as b: bmesh.ops.delete(b, geom=[f for f in b.faces if all(v.co.z < -0.45 for v in f.verts)], context="FACES")
    d = o.modifiers.new("plain land", "DECIMATE")
    d.ratio = 0.045
    kit.worn(o, 0.10, 0.28, 1, name="fine turf", simple=False)
    o["ground"], o["bends"], o["texels"] = 0.42, 1, 0.55
    return o


def build():
    def pigment(n, c, r):
        """Each from another batch: greyer, redder, browner; a trace of the paint that fell off when they were dug up"""
        batch = n.noise(0.85, 1)
        c = n.mix(n.ramp(batch, 0.35, 0.5), linear("#988A79"), c)
        c = n.mix(n.ramp(batch, 0.54, 0.66), c, linear("#AE8666"))
        c = n.mix(n.times(n.hollow(0.07), 0.75), c, linear("#4A382A"))
        return n.mix(n.times(n.ramp(n.noise(2.6, 4), 0.62, 0.72), 0.40), c, linear("#8F4A38")), r
    clay = matter.material("terracotta", linear("#A8917A"), 0.9, tones=[linear("#9C8068")], dirt=linear("#4A382A"), hollow=0.5, reach=0.35, worn=linear("#D2B798"), edge=0.45, grain=(2.2, 0.12), more=pigment)
    rammed = matter.material("rammed earth", linear("#BC9A6C"), 0.95, tones=[linear("#A88659"), linear("#CAAB80")], dirt=linear("#6B5034"), hollow=0.7, reach=0.5, worn=linear("#D4B88E"), edge=0.3, blocks=(30.0, 0.16, 0.02, linear("#94734A"), 0.03), grain=(1.5, 0.16))
    brick = matter.material("grey paving", linear("#9C9182"), 0.92, tones=[linear("#8B8071"), linear("#AFA292")], dirt=linear("#5A4D3D"), hollow=0.8, reach=0.4, grain=(1.6, 0.16))
    wood, board = matter.timber(), matter.timber("boards", "#B98F5A")
    out = army(clay) + [land(rammed)]
    # Walls between the columns: they carried the beams of the roof
    for i in range(LANES - 1):
        x = (lane(i) + lane(i + 1)) / 2
        w = kit.box("wall", (WALL, BACK + 0.4 - (FRONT + 2.9), RIM - 0.25), (x, (BACK + 0.4 + FRONT + 2.9) / 2, FLOOR - 0.1), rammed, 0.10, taper=(0.86, 0.985))
        kit.worn(w, 0.14, 0.45, 5)
        w["from"] = 2
        out.append(w)
    # Floor of grey bricks
    floor = kit.box("paving", (2 * HALF + 0.5, BACK - FRONT + 0.5, 0.2), (0, (BACK + FRONT) / 2, FLOOR - 0.17), brick)
    kit.worn(floor, 0.05, 0.5, 5, "VORONOI", "fine joints")
    floor["from"] = 2
    out.append(floor)
    for s in (-1, 1):
        for y in [FRONT + 3.2 + 1.5 * k for k in range(6)]: out.append(kit.stage([kit.bar("post", (s * (HALF + 0.12), y, FLOOR - 0.1), (s * (HALF + 0.12), y, FLOOR + RIM * 0.9), 0.17, wood)], 2)[0])
    shrubs = []
    rng = random.Random(8)
    while len(shrubs) < 46:
        a = rng.uniform(0, math.tau)
        x, y = rng.uniform(-10.6, 10.6), rng.uniform(4.5, 16.0) if rng.random() < 0.8 else rng.uniform(-7, 4)
        if pit_edge(x, y) < 1.7 or shore(x, y) > 0.70: continue
        shrubs.append((x, y, ground(x, y) - 0.1, rng.uniform(0.35, 0.72)))
    out.append(kit.shrubs("cypresses", shrubs, matter.foliage(), 0.085, 0.05, 6))
    out += works(wood, board, rammed, clay)
    return out


def works(wood, board, earth, clay):
    out = []
    def spoil(x, y, r, seed):
        verts, faces = [], []
        n, rows = 20, 6
        for k in range(rows + 1):
            for i in range(n):
                a = math.tau * i / n
                w = r * (1 - k / rows) * (1 + 0.22 * noise.noise(Vector((math.cos(a) * 1.5, math.sin(a) * 1.5, seed))))
                verts.append((x + w * math.cos(a), y + w * math.sin(a) * 0.8, max(0.1, ground(x, y)) - 0.15 + 0.62 * r * (k / rows) ** 0.85))
                if k: faces.append(((k - 1) * n + i, (k - 1) * n + (i + 1) % n, k * n + (i + 1) % n, k * n + i))
        o = kit.mesh("spoil", verts, faces, earth, smooth=True)
        d = o.modifiers.new("plain spoil", "DECIMATE")
        d.ratio = 0.3
        kit.worn(o, 0.25, 0.4, 2, name="fine clods", simple=False)
        return o
    def ladder(x, y, z):
        p = [kit.bar("ladder", (x + s * 0.28, y - 1.0, FLOOR), (x + s * 0.28, y, z), 0.09, wood) for s in (-1, 1)]
        return p + [kit.bar("rung", (x - 0.28, y - 1.0 + k / 7, FLOOR + (z - FLOOR) * k / 7), (x + 0.28, y - 1.0 + k / 7, FLOOR + (z - FLOOR) * k / 7), 0.06, wood) for k in range(1, 7)]
    def kiln(x, y):
        """Where they are fired: a dome of clay with its door"""
        z = ground(x, y)
        k = kit.lathe("kiln", [(0.0, 1.75), (0.35, 1.72), (0.85, 1.4), (1.12, 0.8), (1.2, 0.0), (1.2, -0.5)], (x, y, z), earth, 32, 12)
        kit.worn(k, 0.12, 0.4, 2, name="fine clay", simple=False)
        return [k, kit.box("mouth", (0.6, 0.5, 0.75), (x, y - 1.0, z), matter.material("soot", (0.03, 0.022, 0.018), 0.95)), kit.lathe("vent", [(0.0, 0.3), (0.26, 0.3), (0.3, -0.1)], (x, y, z + 1.72), earth, 16, 8)]
    def shed(x, y, n):
        """Figures drying under a roof of mats"""
        z = ground(x, y)
        p = [kit.bar("post", (x + a, y + b, z - 0.2), (x + a, y + b, z + h), 0.12, wood) for a in (-1.5, 1.5) for b, h in ((-0.8, 2.3), (0.8, 1.9))]
        roof = kit.box("mats", (3.5, 2.2, 0.08), (x, y, z + 2.05), board)
        roof.rotation_euler = (-0.24, 0, 0)
        return p + [roof]
    out += kit.stage([spoil(-9.2, -3.5, 1.5, 1), spoil(-9.4, 0.2, 1.8, 2), spoil(9.1, -1.5, 1.9, 3), spoil(3.0, -2.0, 1.1, 4), spoil(-2.5, 1.5, 1.4, 5)] + ladder(2.0, BACK + 0.2, FLOOR + RIM + 0.3) + ladder(-5.0, BACK + 0.2, FLOOR + RIM + 0.3) + kit.crane("hoist", (HALF + 1.4, 2.5, ground(HALF + 1.4, 2.5)), 4.2, 3.4, wood, turn=math.pi), 1, 1)
    out += kit.stage([spoil(9.1, -1.5, 1.6, 6)] + ladder(4.0, BACK + 0.2, FLOOR + RIM + 0.3) + kit.crane("hoist", (HALF + 1.4, 2.5, ground(HALF + 1.4, 2.5)), 4.2, 3.4, wood, turn=math.pi), 2, 2)
    out += kit.stage(kiln(-9.0, -3.2) + shed(-9.3, 0.8, 3), 2, 4)
    out += kit.stage(ladder(5.5, BACK + 0.2, FLOOR + RIM + 0.3) + kit.crane("hoist", (HALF + 1.4, -0.5, ground(HALF + 1.4, -0.5)), 4.2, 3.4, wood, turn=math.pi), 3, 4)
    return out

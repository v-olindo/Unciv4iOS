"""The Treasury of Petra, al-Khazneh, 1st century: 25 m wide and 39 m high, cut into a cliff of sandstone. Front and cliff face are shacharweis's photogrammetry of it (CC BY);
the rock behind and beside it, which no camera saw, the floor of the gorge and the fallen blocks are modelled."""
import math
import random

import bmesh
import bpy
from mathutils import Vector, noise

import kit
import matter
import scans
from matter import linear

NAME = "Petra"
SCALE = 0.0079
VIEWS = ((0, 10), (35, 20), (180, 14), (-50, 36))
REACH = 0.5


def rose(n, c):
    """The pictures were taken in flat light; in the sun of the morning the stone is rose and ochre"""
    strata = n.noise(0.10, 6, (0.35, 0.35, 2.6), twist=0.8)
    tone = n.mix(n.ramp(strata, 0.38, 0.62), linear("#D2906C"), linear("#B9694C"))
    tone = n.mix(n.ramp(n.noise(0.07, 3, (0.5, 0.5, 2.0)), 0.52, 0.70), tone, linear("#DDB08A"))
    light = n.new("ShaderNodeRGBToBW", [c])
    mixed = n.mix(1.0, tone, n.new("ShaderNodeCombineColor", [n.times(light, 1.75)] * 3), "MULTIPLY")
    color = n.mix(0.72, c, mixed)
    return n.mix(n.times(n.hollow(1.6), 0.55), color, linear("#5B3022"))


def front():
    o = scans.load("petra", turn=-90, faces=170000)
    scans.fit(o, 61.0, (0, 0, -2.6))
    # Without the floor, spikes and the inner room behind the door
    scans.keep(o, lambda c: c.z > -0.2 and -24.5 < c.x < 22.2 and c.y < 10.6)
    with kit.edit(o) as b:
        long = [f for f in b.faces if max(e.calc_length() for e in f.edges) > 2.2 or f.calc_center_median().x > 21.3 and f.calc_center_median().z < 24 and f.calc_center_median().y > -9]
        bmesh.ops.delete(b, geom=long, context="FACES")
    scans.largest(o, 0.01)
    scans.surface(o, 0.88, 0.0, rose)
    # The facade by itself, as it was cut from the top down, out of a cliff that was there before
    def inside(c): return -12.9 < c.x < 13.4 and c.z < 41.5 and c.y > -2.0
    cliff = o.copy()
    cliff.data = o.data.copy()
    bpy.context.scene.collection.objects.link(cliff)
    scans.keep(cliff, lambda c: not inside(c))
    scans.keep(o, inside)
    o.name = "facade"
    o["texels"], cliff["texels"] = 1.45, 0.95
    o["sink"] = CUT
    return [scans.plain_share(o, 8500), scans.plain_share(cliff, 3000)]


# How far down it has been carved at each stage
CUT = [27.5, 19.5, 9.0, -9.0]


def works(stone, wood, board):
    """Rock that is still to be cut away, a ledge on it for the masons, and what they need"""
    out = []
    for stage, z in ((1, CUT[0]), (2, CUT[1]), (3, CUT[2])):
        raw = kit.box("uncut", (26.6, 11.5, z + 3.0), (0.2, 4.4, -3.0), stone, 0.5, taper=(0.995, 1.0))
        kit.worn(raw, 1.1, 2.6, 4, "VORONOI", "fine joints")
        parts = [raw]
        for s in (-1, 1): parts.append(kit.bar("rail", (s * 12.6, -1.2, z), (s * 12.6, -1.2, z + 1.1), 0.16, wood))
        parts.append(kit.bar("rail", (-12.6, -1.2, z + 1.05), (12.6, -1.2, z + 1.05), 0.14, wood))
        parts += kit.scaffold("scaffold", -9.0, 9.4, -2.6, 0.4, z - 0.2, 8.0, wood, 3.1, 2.7, board, sides="s")
        # A ladder down the face, and a hoist beside it
        for x in (-6.2, -5.0): parts.append(kit.bar("ladder", (x, -3.9, 0.3), (x, -1.7, z + 1.2), 0.17, wood))
        for k in range(1, int(z / 1.1)):
            y = -3.9 + 2.2 * k * 1.1 / z
            parts.append(kit.bar("rung", (-6.2, y, 0.3 + k * 1.1), (-5.0, y, 0.3 + k * 1.1), 0.11, wood))
        parts += kit.crane("hoist", (7.5, 1.0, z), 5.5, 6.5, wood, turn=-math.pi / 2)
        out += kit.stage(parts, stage, stage)
    out += kit.stage(kit.scaffold("scaffold", -10.5, 10.5, -3.4, -0.9, 0.8, 11.0, wood, 3.0, 2.7, board, sides="s"), 4, 4)
    # What has been cut off lies before it
    for stage, n in ((1, 7), (2, 12), (3, 16), (4, 9)): out += kit.stage(kit.heap("spoil", (-4.0 + stage, -10.5, 0.5), 1.3, stone, n, stage), stage, stage)
    return out


# Outline of the scan as seen from the front: x, z, and how far forward its edge lies
EDGE = [(-24.2, -4, -1.4), (-24.3, 10, -1.3), (-24.2, 24, -1.3), (-23.7, 38, -0.6), (-23.2, 48, -0.6), (-21.5, 55.2, 2.0), (-17.5, 57.9, 3.6), (-12, 57.6, 3.6), (-6, 55.3, 3.0), (0, 51.3, 2.6), (7, 49.6, 1.4),
        (12.5, 49.6, 0.6), (16.5, 46.5, -0.6), (18.6, 40.5, -0.8), (20.0, 34.0, -2.5), (21.6, 28.5, -9.0), (21.9, 16, -12.5), (21.9, 4, -12.5), (21.9, -4, -12.5)]


def rock(stone):
    fine = []
    for a, b in zip(EDGE, EDGE[1:]):
        for k in range(4): fine.append([a[i] + (b[i] - a[i]) * k / 4 for i in range(3)])
    fine.append(list(EDGE[-1]))
    rows = 18
    verts, faces = [], []
    for r in range(rows):
        t = r / (rows - 1)
        for i, (x, z, y) in enumerate(fine):
            back = 16.0 + 9.0 * (1 - max(z, 0) / 58) ** 1.4 + 2.5 * noise.noise(Vector((x * 0.1, z * 0.1, 3)))
            shrink = 1 - 0.30 * t ** 2.2
            bulge = (1.6 * math.sin(math.pi * min(1, t * 1.4)) + 1.3 * noise.noise(Vector((x * 0.13, z * 0.16, t * 3))) * min(1, t * 5))
            out = Vector((x, 0, z - 22)).normalized() * bulge
            px = x * shrink + out.x
            pz = (z + 4) * (1 - 0.48 * t ** 1.9) - 4 + out.z if z > 0 else z
            # Sand and rubble lie against its foot, and it grows out of them
            low = max(0.0, 1 - (z + 4) / 24) ** 1.7 * min(1, t * 5)
            px *= 1 + 0.20 * low
            # Clear of the back of the scan, which is ragged
            if x > 17: px += 1.1 * min(1, t * 9)
            verts.append((px * 0.985, y + 0.5 + (back * (1 + 0.16 * low) - y) * t, pz - (0.35 if z > 0 else 0)))
        if r:
            n = len(fine)
            for i in range(n - 1): faces.append(((r - 1) * n + i, (r - 1) * n + i + 1, r * n + i + 1, r * n + i))
    n = len(fine)
    faces.append(tuple((rows - 1) * n + i for i in range(n)))
    o = kit.mesh("cliff", verts, faces, stone, smooth=True)
    with kit.edit(o) as b:
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if sum(f.normal.y * f.calc_area() for f in b.faces) < 0:
            for f in b.faces: f.normal_flip()
    o["ground"] = 1.2
    d = o.modifiers.new("plain rock", "DECIMATE")
    d.ratio = 0.75
    kit.worn(o, 1.3, 4.5, 2, "VORONOI", "fine joints", simple=False)
    kit.worn(o, 0.6, 1.1, 1, "CLOUDS", "fine grain")
    return o


def floor(sand, stone):
    rng = random.Random(5)
    out = []
    n, m = 60, 36
    verts, faces = [], []
    for j in range(m + 1):
        for i in range(n + 1):
            x, y = -24 + 47.0 * i / n, -25.0 + 31.0 * j / m
            # Its near edge runs out in a curve
            edge = min(1, max(0, (y + 25.0 - 5.0 * (x / 24) ** 2 - 1.2 * noise.noise(Vector((x * 0.3, 1, 2)))) / 3.5))
            verts.append((x, y, -3.0 + (3.55 + 0.30 * noise.noise(Vector((x * 0.18, y * 0.18, 0))) + 0.35 * max(0, (abs(x) - 13) / 11)) * edge ** 0.5))
            if i < n and j < m: faces.append((j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i))
    o = kit.mesh("floor", verts, faces, sand, smooth=True)
    o["ground"] = 0.45
    d = o.modifiers.new("plain sand", "DECIMATE")
    d.ratio = 0.16
    kit.worn(o, 0.25, 0.6, 2, name="fine ripples", simple=False)
    out.append(o)
    # Terrace before the door, half buried
    for w, z, y in ((24.5, 0.0, -2.2), (17.0, 0.45, -1.2), (16.2, 0.9, -0.4)):
        s = kit.box("step", (w, 3.0, 0.5), (0, y + 1.5, z + 0.4), stone, 0.10)
        kit.worn(s, 0.12, 0.8, 3)
        out.append(s)
    # Fallen blocks along the walls
    for i in range(26):
        side = -1 if i % 2 else 1
        x = side * rng.uniform(15.5, 21.5)
        y = rng.uniform(-22, -3 if side < 0 else -15)
        r = rng.uniform(0.5, 1.9) * (1.25 if abs(x) > 18 else 0.8)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, r * 0.25))
        b = bpy.context.object
        b.name = "block"
        b.scale = (r * rng.uniform(0.8, 1.5), r * rng.uniform(0.8, 1.3), r * rng.uniform(0.6, 1.0))
        b.rotation_euler = (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 3))
        kit.paint(b, stone)
        kit.bevel(b, 0.16, 2)
        kit.worn(b, 0.35, 0.9, 3)
        out.append(b)
    # Behind the columns it is dark
    dark = matter.material("dark", (0.045, 0.028, 0.02), 0.95)
    out += [kit.box("dark room", (16, 0.4, 17), (0.3, 10.4, -1.0), dark), kit.box("dark floor", (16, 9, 1.2), (0.3, 6.3, -0.1), dark)]
    return out


def build():
    stone = matter.material("sandstone", linear("#BE7B62"), 0.9, tones=[linear("#B0705A")], dirt=linear("#4F2A1E"), hollow=0.7, reach=2.0, worn=linear("#DDA684"), edge=0.35, streaks=(linear("#5A4038"), 0.5), grain=(0.5, 0.15),
                            more=lambda n, c, r: (n.mix(0.55, c, n.mix(n.ramp(n.noise(0.10, 6, (0.35, 0.35, 2.6), twist=0.8), 0.38, 0.62), linear("#CB8E76"), linear("#A0604E"))), r))
    sand = matter.material("sand", linear("#C89A74"), 0.95, tones=[linear("#B9865F"), linear("#D6AE88")], dirt=linear("#7C5238"), hollow=0.6, reach=1.5, grain=(0.8, 0.12))
    ground = floor(sand, stone)
    for o in ground:
        if o.name.startswith(("step", "dark")): o["from"] = 4
    return front() + [rock(stone)] + ground + works(stone, matter.timber(), matter.timber("boards", "#C29A66"))

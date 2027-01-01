"""Colossus of Rhodes: Helios in bronze by Chares of Lindos, about 280 BC, 70 cubits (some 33 m) high on a base of white marble, by the harbour. Nothing of it is left and no picture of
the whole is known. What is used: the height, the marble base (Philo of Byzantium), the head with curls and rays on Rhodian coins, for which an antique head of Helios serves (by kolen after photographs, CC BY), and the stance of Helios in Hellenistic bronzes: weight
on one leg, one hand raised in greeting, a cloak over the other arm that reaches the base and carries weight. Standing astride the harbour is a tale of the Middle Ages."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

import body
import drape
import kit
import matter
import scans
from kit import TAU, box, lathe, prism
from matter import linear

NAME = "Colossus"
SCALE = 0.0098
VIEWS = ((0, 10), (40, 16), (180, 12), (-60, 34))
CLOSE = 22000
K = 33.0 / 1.80


def helios(bronze, gold):
    """In the size of a man of 1.80 m"""
    rng = random.Random(7)
    pose = {"root": [("z", 0)], "upperleg01.R": [("y", 2), ("z", -10)], "upperleg01.L": [("y", 7), ("x", -20), ("z", 16)], "lowerleg01.L": [("x", 38)], "foot.L": [("x", 4)],
            "spine04": [("y", 4)], "spine02": [("y", -7)], "clavicle.R": [("y", 16)], "upperarm01.R": [("y", 78), ("x", -22)], "lowerarm01.R": [("y", 34), ("x", -42)], "wrist.R": [("x", -14)],
            "upperarm01.L": [("y", 24), ("x", 8)], "lowerarm01.L": [("x", -48), ("z", 12)], "neck01": [("z", 10)], "head": [("z", 10), ("y", 3)], **body.fist("L", 40, 14), **body.fist("R", 10, 4)}
    man = {**body.built("male", muscle=1.0, weight=0.62), "nose/nose-hump-decr": 0.4, "chin/chin-width-incr": 0.3}
    whole, at = body.person("helios", man, pose, 1.80)
    drape.solid(whole, 0.006, 25)

    def wave(a, n, seed): return 0.5 + 0.5 * math.sin(a * n + seed + 1.2 * math.sin(a * 2 + seed * 1.7))
    hip = at["upperleg01.L"][0].z
    # A cloak knotted round the hips, open over the bent leg
    def folds(a, z, v):
        side = math.atan2(a + 0.3, 0.25 + 2.2 * v)
        return 0.004 + 0.045 * min(1, 0.1 + 1.2 * v) * wave(side * 2.2, 9, 0.7) ** 1.5 + 0.014 * wave(a, 31, 2) * v + 0.006 * math.exp(-(v / 0.10) ** 2)
    trunk = whole.copy()
    trunk.data = whole.data.copy()
    bpy.context.scene.collection.objects.link(trunk)
    body.without(trunk, at, "lowerarm01.L")
    cloak = drape.wrap("cloak", [trunk], lambda a: hip + 0.10 + 0.045 * math.cos(a), lambda a: hip - 0.40 - 0.10 * math.cos(a - 0.4) + 0.05 * math.sin(2 * a), folds, n=260, rows=90, away=0.004)
    drape.fall(cloak, {i: 1.0 for i in range(260 * 9)}, frames=14, stiff=15, bending=1.6, gravity=0.5)
    # The rest of it hangs over the left arm down to the base, and is the third leg the statue needs
    w = at["lowerarm01.L"][0].lerp(at["wrist.L"][0], 0.45)
    rows = []
    for r in range(110):
        v = r / 109
        row = []
        for c in range(90):
            u = c / 89 * TAU
            wide, deep = 0.090 + 0.045 * v, 0.055 + 0.050 * v
            f = 0.030 * (0.5 + v) * math.sin(u * 7 + 1.5 * math.sin(v * 3 + 1)) + 0.010 * math.sin(u * 15 + 2)
            row.append((w.x + 0.02 + (wide + f) * math.cos(u) + 0.02 * math.sin(v * 5), w.y + 0.03 + (deep + f) * math.sin(u) + 0.10 * v, (w.z + 0.055) * (1 - v) + 0.0 * v - 0.03 * math.sin(u) * (1 - v)))
        rows.append(row)
    fall = drape._mesh("fall", rows, True)
    for cloth, t in ((cloak, 0.012), (fall, 0.020)):
        cloth.modifiers.clear()
        kit.thick(cloth, t, 1.0)
    # The head is an antique one of Helios, with the curls and the upward look of Rhodian coins
    h = at["head"][0]
    lean = Matrix.Translation(h) @ Matrix.Rotation(math.radians(20), 4, "Z")
    back = lean.inverted()
    head = scans.load("helios")
    scans.keep(head, lambda c: c.z > 0.52)
    head.data.transform(lean @ Matrix.Translation((0, 0.017, 0.102)) @ Matrix.Scale(0.24, 4) @ Matrix.Translation((-0.02, -0.28, -1.18)))
    with kit.edit(whole) as b:
        bmesh.ops.delete(b, geom=[v for v in b.verts if (back @ v.co).xy.length < 0.2 and ((back @ v.co).z > -0.01 or (back @ v.co).z > -0.085 and (back @ v.co).y < -0.035)], context="VERTS")
    for o in (whole, head):     # closed again, or there is nothing to melt together
        with kit.edit(o) as b:
            bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
            filled = bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)["faces"]
            bmesh.ops.triangulate(b, faces=filled)
            bmesh.ops.recalc_face_normals(b, faces=b.faces)
    # MakeHuman's body has large faces, which would show in polished bronze
    round_ = whole.modifiers.new("round", "SUBSURF")
    round_.levels = round_.render_levels = 2
    statue = kit.fused("Helios", [whole, cloak, fall, head], 0.0036, bronze, smooth=1, few=0.0145)
    bpy.data.objects.remove(trunk)
    statue["texels"], statue["bends"] = 1.6, 1
    # Crown of rays
    crown = []
    ring = lathe("circlet", [(0.096, -0.006), (0.104, -0.006), (0.104, 0.006), (0.096, 0.006)], mat=gold, steps=48, few=14)
    hold = lean @ Matrix.Translation((0, 0.010, 0.155)) @ Matrix.Rotation(math.radians(14), 4, "X") @ Matrix.Diagonal((1.16, 1.30, 1.1, 1))
    ring.matrix_world = hold
    crown.append(ring)
    for i in range(13):
        a = math.radians(-90 + (i - 6) * 23)
        ray = lathe("ray", [(0.0085, 0), (0.0065, 0.055), (0.0005, 0.135)], mat=gold, steps=10, few=4)
        ray.matrix_world = hold @ Matrix.Translation((0.100 * math.cos(a), 0.100 * math.sin(a), 0)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.radians(62), 4, "Y")
        crown.append(ray)
    return [statue] + crown


def base(marble, stone, old, water):
    out = []
    # Three steps and a drum of white marble
    for r, z, h in ((12.0, 1.2, 0.9), (11.0, 2.1, 0.9), (10.0, 3.0, 0.9)): out.append(lathe("step", [(0.001, 0), (r, 0), (r, h), (0.001, h)], (0, 0, z), marble, 72, 72, smooth=False))
    out.append(lathe("drum", [(0.001, 0), (9.0, 0), (9.0, 0.45), (8.75, 0.7), (8.45, 0.8), (8.3, 1.1), (8.2, 6.6), (8.3, 6.8), (8.75, 7.1), (9.1, 7.2), (9.1, 7.75), (8.9, 7.9), (0.001, 7.9)], (0, 0, 3.9), marble, 96, 48, sharp=30))
    # Garlands between rosettes, and the letters of a dedication, as relief
    for i in range(12):
        a = TAU * i / 12
        d = lathe("rosette", [(0.001, 0.26), (0.22, 0.22), (0.30, 0.10), (0.62, 0.16), (0.72, 0.0)], mat=marble, steps=20, few=6)
        d.matrix_world = Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((0, -8.22, 9.3)) @ Matrix.Rotation(math.pi / 2, 4, "X")
        out.append(d)
        line = []
        for k in range(13):
            t = k / 12
            b = a + TAU / 12 * t
            z = 9.2 - 1.9 * math.sin(math.pi * t)
            line.append((8.28 * math.sin(b), -8.28 * math.cos(b), z))
        out.append(kit.pipe("garland", line, 0.26, marble, 10, 4, [0.55 + 0.6 * math.sin(math.pi * k / 12) for k in range(13)]))
    # The mole it stands on: ashlar, washed and mended, with the way in at the front
    n = 40
    shape = [(15.8 * math.cos(TAU * i / n) * (1 + 0.012 * math.sin(i * 2.3)), 15.8 * math.sin(TAU * i / n) * (1 + 0.012 * math.cos(i * 1.7))) for i in range(n)]
    mole = prism("mole", shape, 5.2, (0, 0, -4.0), stone, 0.3)
    out.append(mole)
    out.append(prism("paving", [(x * 0.965, y * 0.965) for x, y in shape], 0.12, (0, 0, 1.15), old))
    for i in range(6): out.append(box("stair", (7.0, 0.62, 0.45 * (6 - i)), (0, -12.0 - 0.6 * i - 2.9, -1.35), stone, 0.05))
    # What lies about in a harbour: bollards, amphorae, a brazier to each side of the stairs
    rng = random.Random(4)
    for i in range(14):
        a = TAU * (i + 0.5) / 14
        out.append(lathe("bollard", [(0.001, 1.0), (0.34, 0.95), (0.40, 0.75), (0.26, 0.55), (0.30, 0.0)], (14.3 * math.cos(a), 14.3 * math.sin(a), 1.25), stone, 14, 5))
    for s in (-1, 1):
        out.append(lathe("brazier", [(0.001, 2.5), (0.72, 2.5), (0.95, 2.75), (0.90, 2.45), (0.35, 2.1), (0.26, 1.6), (0.30, 0.5), (0.62, 0.15), (0.70, 0.0)], (s * 4.6, -13.6, 1.25), water, 20, 7))
    clay = matter.material("clay", linear("#B5704A"), 0.85, dirt=linear("#5E3623"), hollow=0.5, reach=0.3, grain=(4, 0.15))
    for i in range(16):
        s = -1 if i < 9 else 1
        o = lathe("amphora", [(0.001, 0), (0.10, 0.05), (0.28, 0.55), (0.34, 0.95), (0.24, 1.25), (0.12, 1.35), (0.11, 1.62), (0.17, 1.68)], (s * (10.6 + rng.uniform(0, 2.0)), -8.6 + rng.uniform(-1.4, 1.4) - 0.0 * i, 1.25), clay, 14, 5)
        o.scale = (1.2, 1.2, 1.2)
        out.append(o)
    return out


FOOT = 11.75


def works(wood, board, soil, marble):
    """As Philo of Byzantium tells it: the statue was cast upwards from the ankles, limb upon limb, while a bank of earth was heaped around it, held here by timber, with a ramp to the top"""
    out = kit.stage(kit.crane("derrick", (-5.0, 5.0, 11.6), 12, 7, wood, turn=-0.7), 1, 1)
    out += kit.stage(kit.heap("marble", (7.0, -11.2, 1.25), 1.2, marble, 7, 4), 1, 1)
    for stage, high, top in ((2, 8.0, 7.4), (3, 17.0, 6.8), (4, 25.0, 6.2)):
        foot = 9.0
        bank = lathe("bank", [(foot + 0.2, 0), (foot - 0.2, high * 0.35), (top + 0.9, high * 0.8), (top + 0.4, high), (0.001, high + 0.1)], (0, 0, FOOT - 0.1), soil, 64, 20)
        kit.worn(bank, 0.9, 1.6, 2, name="fine earth", simple=False)
        parts = [bank]
        # Posts and planks that hold it
        for i in range(14):
            a = TAU * i / 14
            parts.append(kit.bar("post", (math.cos(a) * 9.35, math.sin(a) * 9.35, FOOT - 0.8), (math.cos(a) * (top + 0.95), math.sin(a) * (top + 0.95), FOOT + high + 0.9), 0.34, wood))
        for k in range(1, max(2, round(high / 4)) + 1):
            z = high * k / max(2, round(high / 4))
            r = 9.45 + (top + 1.05 - 9.45) * z / high
            parts.append(kit.pipe("hoop", [(r * math.cos(TAU * i / 28), r * math.sin(TAU * i / 28), FOOT + z - 0.3) for i in range(28)], 0.17, wood, 8, 4, closed=True, smooth=False))
        # The ramp winds up around it
        turns = high / 15.0
        n = max(8, round(26 * turns))
        for i in range(n):
            t = (i + 0.5) / n
            a = -math.pi / 2 + TAU * turns * t
            r = 9.45 + (top + 1.0 - 9.45) * t + 0.9
            b = box("ramp", (TAU * turns * r / n * 1.12, 1.9, 0.22), (r * math.cos(a), r * math.sin(a), FOOT - 0.4 + high * t), board, turn=a + math.pi / 2)
            b.rotation_euler = (0, -math.atan2(high / n, TAU * turns * r / n), a + math.pi / 2)
            parts.append(b)
        # Furnaces and the next limb on the crane
        parts += kit.crane("derrick", (top * 0.55, 1.5, FOOT + high), 9, 6, wood, turn=2.5)
        out += kit.stage(parts, stage, stage)
    return out


def build():
    bronze, gold = matter.bronze(), matter.gilded()
    marble = matter.marble(blocks=(2.6, 1.35, 0.06, (0.50, 0.45, 0.37), 0.05), streaks=((0.42, 0.36, 0.28), 0.30))
    stone = matter.material("harbour stone", linear("#C2AE8C"), 0.9, tones=[linear("#AD9A7B")], dirt=linear("#5F523F"), hollow=0.7, reach=1.0, blocks=(2.4, 0.85, 0.10, linear("#77684F"), 0.13), streaks=(linear("#6D6A50"), 0.5), grain=(1, 0.15))
    old = matter.material("paving", linear("#B9AA8E"), 0.9, tones=[linear("#A6977C")], dirt=linear("#6B5D48"), hollow=0.6, reach=1.2, grain=(1.2, 0.16))
    dark = matter.material("old bronze", (0.24, 0.16, 0.09), 0.5, 1.0, dirt=(0.05, 0.04, 0.03), hollow=0.6, reach=0.4)
    figure = helios(bronze, gold)
    bpy.context.view_layer.update()
    lift = Matrix.Translation((0, 0.4, FOOT)) @ Matrix.Scale(K, 4)
    for o in figure:
        o.matrix_world = lift @ o.matrix_world
        o["rise"] = [0.0, FOOT + 9.5, FOOT + 18.5, FOOT + 26.5]
    foot = base(marble, stone, old, dark)
    for o in foot:
        if o.name.startswith(("brazier", "amphora", "garland", "rosette")): o["from"] = 4
    # Flagstones run out from the quay into the town's own ground
    around = kit.apron("flags", 21.5, old, 0.35, 0.10, inner=13)
    around["fade"] = [16.3, 21.0]
    return figure + foot + [around] + works(matter.timber(), matter.timber("boards", "#C29A66"), matter.earth(), marble)

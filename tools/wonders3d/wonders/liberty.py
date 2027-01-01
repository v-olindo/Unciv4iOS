"""Statue of Liberty: Bartholdi, Eiffel and Hunt, 1886. Measures from the drawings of the Historic American Engineering Record (HAER NY-138) and the park's figures:
heel to head 33.9 m, to the torch 46 m, pedestal 27 m on a foundation within Fort Wood, a star of eleven points some 100 m wide, here drawn half as wide."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

import kit
import matter
import scans
from kit import TAU, box, lathe, prism

NAME = "Statue of Liberty"
SCALE = 0.0070
VIEWS = ((0, 10), (35, 16), (180, 12), (-65, 34))


def figure(gold):
    """gravityjack's model of the statue itself, CC BY: see scans.json"""
    statue = scans.fit(scans.load("liberty", turn=-90), 46.05, (0, 0, 0))
    scans.surface(statue, 0.62, 0.0, lambda n, c: n.mix(n.times(n.hollow(1.5), 0.45), c, matter.linear("#37584D")))
    # The flame is leaf gold, on everything that is yellow in the original
    for m in statue.data.materials:
        t = m.node_tree
        n = matter.Nodes(t)
        shader = t.nodes["Principled BSDF"]
        color = shader.inputs["Base Color"].links[0].from_socket
        split = t.nodes[n.new("ShaderNodeSeparateColor", [color]).node.name].outputs
        yellow = n.ramp(n.math("SUBTRACT", split[0], split[1]), 0.03, 0.10)
        t.links.new(n.mix(yellow, color, matter.REFERENCE["Gold"]), shader.inputs["Base Color"])
        t.links.new(yellow, shader.inputs["Metallic"])
        t.links.new(n.ramp(yellow, 0, 1, 0.62, 0.26), shader.inputs["Roughness"])
    statue["texels"], statue["bends"] = 1.7, 1
    return scans.plain_share(statue, 9500)


def pedestal(stone, rough, dark, copper):
    """Heights from the top of the terrace, as drawn in HAER NY-138 sheet 18"""
    out = []
    def ring(name, low, high, z, h, mat=stone, edge=0.12):    # a square course, wider or narrower at its top
        o = box(name, (low, low, h), (0, 0, z), mat, edge, taper=high / low)
        out.append(o)
        return o
    ring("socle", 18.9, 17.9, 0, 3.1, rough)
    ring("string", 18.3, 18.3, 3.1, 0.45)
    ring("shields", 17.3, 17.2, 3.55, 1.95)
    ring("band", 17.9, 17.9, 5.5, 0.9)
    ring("batter", 17.4, 15.6, 6.4, 2.6)
    for z, r in ((4.5, 0.74),):     # ten discs on each side, meant for the arms of the states
        for side in range(4):
            for i in range(10):
                disc = lathe("shield", [(0.0001, 0.20), (0.45, 0.20), (0.50, 0.12), (0.64, 0.12), (r, 0.0)], mat=stone, steps=28, few=7)
                x = (i - 4.5) * 1.66
                disc.matrix_world = Matrix.Rotation(side * math.pi / 2, 4, "Z") @ Matrix.Translation((x, -8.64, z)) @ Matrix.Rotation(math.pi / 2, 4, "X")
                out.append(disc)
    for side in range(4):
        m = Matrix.Rotation(side * math.pi / 2, 4, "Z")
        def put(o, x, y, z):
            o.matrix_world = m @ Matrix.Translation((x, y, z))
            out.append(o)
        for i in range(8): put(box("boss", (1.25, 0.7, 1.1), mat=stone, edge=0.16), (i - 3.5) * 2.24, -8.55, 6.1)
        # Door with a gable and two columns
        put(box("porch", (4.6, 1.3, 2.7), mat=stone, edge=0.08), 0, -9.35, 0)
        put(prism("gable", [(-2.6, 0), (2.6, 0), (0, 1.1)], 1.5, mat=stone, axis="y", edge=0.06), 0, -10.1, 2.7)
        put(box("door", (1.3, 0.2, 2.0), mat=dark), 0, -9.98, 0)
        for s in (-1, 1):
            put(lathe("column", [(0.34, 0), (0.34, 0.2), (0.27, 0.25), (0.24, 2.3), (0.36, 2.5), (0.36, 2.7)], mat=stone, steps=20, few=6), s * 1.55, -10.2, 0)
        # Loggia: piers of rough blocks at the corners, four pillars between
        put(box("plaque", (8.0, 0.25, 2.0), mat=stone, edge=0.08), 0, -7.02, 9.9)
        for i in range(4):
            put(box("pillar", (0.95, 0.95, 4.6), mat=stone, edge=0.07), (i - 1.5) * 2.95, -6.45, 13.9)
            put(box("capital", (1.35, 1.25, 0.55), mat=stone, edge=0.10), (i - 1.5) * 2.95, -6.45, 18.0)
            put(box("foot", (1.25, 1.2, 1.1), mat=stone, edge=0.06), (i - 1.5) * 2.95, -6.45, 12.9)
        put(box("parapet wall", (9.4, 0.5, 0.95), mat=stone, edge=0.05), 0, -6.35, 12.9)
        for i in range(6): put(box("post", (0.72, 0.72, 2.0), mat=stone, edge=0.18, segments=3), (i - 2.5) * 3.08, -7.85, 20.1)
        put(box("balustrade", (15.6, 0.35, 1.45), mat=stone, edge=0.06), 0, -7.85, 20.2)
        put(box("upper door", (1.5, 0.6, 2.2), mat=dark), 0, -6.35, 21.9)
        put(prism("upper gable", [(-1.5, 0), (1.5, 0), (0, 0.8)], 0.9, mat=stone, axis="y"), 0, -6.9, 24.1)
        for s in (-1, 1): put(box("jamb", (0.5, 0.7, 2.2), mat=stone), s * 1.0, -6.55, 21.9)
        # Rough blocks of the corner piers, laid in bond; only the fine version has them one by one
        rng = random.Random(side)
        z = 9.3
        row = 0
        while z < 18.0:
            h = 0.72
            widths = (1.7, 1.0) if row % 2 else (1.0, 1.7)
            for s in (-1, 1):
                x = 7.05
                for w in widths:
                    o = box("block", (w - 0.06, 0.55, h - 0.06), mat=rough, edge=0.14)
                    kit.worn(o, 0.20, 0.5, 2)
                    o["fine only"] = True
                    put(o, s * (x - w / 2), -7.06 - rng.uniform(0, 0.10), z)
                    x -= w
            z += h
            row += 1
    for s in (-1, 1):
        for t in (-1, 1): out.append(box("pier", (2.75, 2.75, 9.4), (s * 5.95, t * 5.95, 9.0), rough, 0.1, taper=0.97))
    ring("foot of the shaft", 15.5, 15.0, 9.0, 0.5)
    ring("shaft", 13.9, 13.9, 9.0, 3.9)
    ring("sill", 15.0, 15.0, 12.5, 0.4)
    ring("core", 10.4, 10.4, 12.9, 5.8, dark, 0)
    ring("architrave", 14.5, 14.5, 18.4, 0.6)
    ring("cornice", 14.9, 16.4, 19.0, 0.8)
    ring("balcony", 16.7, 16.7, 19.8, 0.5)
    ring("attic", 13.6, 12.9, 20.2, 4.2)
    ring("crown", 13.2, 13.6, 24.4, 0.5)
    ring("cap", 13.4, 12.3, 24.9, 0.9)
    # Copper plinth with bevelled corners
    def eight(w, c): return [(w, -w + c), (w, w - c), (w - c, w), (-w + c, w), (-w, w - c), (-w, -w + c), (-w + c, -w), (w - c, -w)]
    out.append(prism("plinth", eight(5.95, 1.2), 1.7, (0, 0, 25.7), copper, 0.10))
    return out


def fort(stone, grass_, path, rough):
    """Star of eleven points, filled up, with the two terraces of the foundation"""
    out = []
    # Blunt bastions, one of them in front of the statue, and the gap of the gate behind: after the plan on Commons
    star = [(10.3, -46.9), (16.9, -33.6), (33.8, -33.3), (32.9, -17.2), (44.9, -11.5), (34.5, -0.1), (46.3, 10.6), (34.1, 18.2), (34.4, 37.8), (18.2, 34.6), (0.3, 52.6), (-18.6, 34.2),
            (-34.0, 36.0), (-34.2, 16.7), (-47.2, 10.4), (-36.3, -0.1), (-46.8, -11.7), (-33.9, -17.6), (-33.9, -33.8), (-17.4, -33.6), (-11.6, -46.9), (-3.2, -38.5), (2.2, -38.0)]
    points = [(-x * 0.50, -y * 0.50) for x, y in star][::1]
    wall = prism("fort", points, 9.5, (0, 0, -4.0), stone, 0.25)
    out.append(wall)
    def inner(k): return [(x * k, y * k) for x, y in points]
    out.append(kit.frame("coping", inner(1.012), inner(0.950), 0.62, (0, 0, 5.3), rough, 0.12))
    with kit.edit(wall) as b: bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.z > 0.9], context="FACES")
    circle = [(15.2 * math.cos(TAU * i / 44), 15.2 * math.sin(TAU * i / 44)) for i in range(44)]
    square = [(s * 10.4, t * 10.4) for s, t in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    out.append(kit.sheet("lawn", inner(0.955), circle, 5.84, path))
    out.append(kit.sheet("walk", circle, square, 5.88, grass_))
    out.append(box("lower terrace", (22.6, 22.6, 2.6), (0, 0, 5.5), stone, 0.15, taper=0.985))
    out.append(box("lower coping", (22.9, 22.9, 0.35), (0, 0, 8.0), rough, 0.08))
    out.append(box("upper terrace", (20.6, 20.6, 1.7), (0, 0, 8.1), stone, 0.12, taper=0.985))
    out.append(box("upper coping", (20.9, 20.9, 0.3), (0, 0, 9.75), rough, 0.08))
    # Stairs at the back, and the way in at the front
    for i in range(7):
        out.append(box("step", (5.2, 0.75, 0.37 * (7 - i)), (0, -11.4 - 0.6 * i, 5.9), rough, 0.03))
    for i in range(5): out.append(box("upper step", (4.4, 0.55, 0.34 * (5 - i)), (0, -10.4 - 0.25 * i, 8.15), rough, 0.03))
    out.append(box("ramp", (4.6, 8.0, 0.3), (0, -19.0, 5.8), path, 0.05))
    bridge = prism("stair", [(0, -4), (13, -4), (13, -3.6), (0, 5.9)], 4.6, mat=rough, axis="y")
    bridge.matrix_world = Matrix.Rotation(-math.pi / 2, 4, "Z") @ Matrix.Translation((18.6, -2.3, 0))
    out.append(bridge)
    return out


FOOT = 35.95      # of the statue


def works(iron, wood, board, stone):
    """Pedestal under derricks, Eiffel's iron pylon, and the copper going up around it from a scaffold, as in 1884 to 1886"""
    out = []
    # Floors on which the masons stand
    out += kit.stage([box("floor", (17.2, 17.2, 0.3), (0, 0, 13.0), stone), box("floor", (14.6, 14.6, 0.3), (0, 0, 22.9), stone)][:1], 1, 1)
    out += kit.stage([box("floor", (13.6, 13.6, 0.3), (0, 0, 27.2), stone)], 2, 2)
    out += kit.stage(kit.crane("derrick", (5.5, -5.0, 13.2), 13, 8, wood, turn=2.4), 1, 1)
    out += kit.stage(kit.crane("derrick", (4.8, 4.6, 27.4), 12, 8, wood, turn=-2.5), 2, 2)
    out += kit.stage(kit.scaffold("scaffold", -10.6, 10.6, -10.6, 10.6, 9.9, 17, wood, 4.2, 3.4, board), 2, 2)
    out += kit.stage(kit.heap("granite", (8.5, -17.0, 5.9), 1.5, stone, 9, 1) + kit.heap("granite", (-11, -14.5, 5.9), 1.4, stone, 7, 2), 1, 3)
    # The pylon: four legs drawn together, braced in every panel
    legs = [(s * 2.7, t * 2.7) for s, t in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    def leg(i, h): return Vector((legs[i % 4][0] * (1 - 0.42 * h / 29), legs[i % 4][1] * (1 - 0.42 * h / 29), FOOT + h))
    pylon = [kit.bar("leg", leg(i, 0), leg(i, 29), 0.42, iron) for i in range(4)]
    for k in range(8):
        a, b = 29 * k / 8, 29 * (k + 1) / 8
        for i in range(4):
            pylon += [kit.bar("tie", leg(i, b), leg(i + 1, b), 0.2, iron), kit.bar("brace", leg(i, a), leg(i + 1, b), 0.17, iron), kit.bar("brace", leg(i + 1, a), leg(i, b), 0.17, iron)]
    # The frame of the raised arm, and bars that reach out to the skin
    arm = [Vector((-1.6, 0, FOOT + 27.5)), Vector((-4.0, -0.9, FOOT + 34)), Vector((-4.6, -1.6, FOOT + 40.5))]
    for a, b in zip(arm, arm[1:]):
        for dx, dy in ((0.5, 0.5), (-0.5, 0.5), (0.5, -0.5), (-0.5, -0.5)): pylon.append(kit.bar("arm", a + Vector((dx, dy, 0)), b + Vector((dx * 0.7, dy * 0.7, 0)), 0.16, iron))
    for k in range(1, 9):
        z = FOOT + 3.4 * k
        for i in range(8):
            a = TAU * (i + 0.5) / 8
            pylon.append(kit.bar("rib", (1.8 * math.cos(a), 1.8 * math.sin(a), z), ((4.3 - 0.13 * k) * math.cos(a), (3.4 - 0.1 * k) * math.sin(a), z + 0.3), 0.10, iron))
    out += kit.stage(pylon, 3, 4)
    out += kit.stage(kit.scaffold("scaffold", -7.0, 7.0, -6.4, 6.4, FOOT + 0.6, 32, wood, 3.6, 4.0, board, sides="ne"), 4, 4)
    out += kit.stage(kit.scaffold("scaffold", -7.0, 7.0, -6.4, 6.4, FOOT + 0.6, 13, wood, 3.6, 4.0, board, sides="nesw"), 3, 3)
    out += kit.stage(kit.crane("derrick", (6.4, 5.6, FOOT + 0.3), 18, 9, wood, turn=2.6), 3, 3)
    return out


def build():
    gold = matter.gilded()
    copper = matter.copper_green()
    pink = matter.granite("pink granite", "#C3A893", blocks=(1.9, 0.72, 0.10, matter.linear("#6F5F52"), 0.09))
    rough = matter.granite("rusticated granite", "#B59C87", grain=(1.6, 0.2))
    grey = matter.granite("fort wall", "#B3A797", blocks=(2.2, 0.62, 0.12, matter.linear("#6A6056"), 0.12), top=(matter.linear("#8C8A72"), 0.4))
    dark = matter.material("shade", (0.05, 0.045, 0.04), 0.9)
    path = matter.material("path", matter.linear("#CFC4B1"), 0.9, tones=[matter.linear("#BDB19C")], grain=(0.6, 0.1), dirt=matter.linear("#7D7362"), hollow=0.5, reach=1.0)
    iron = matter.material("iron", matter.linear("#6B4A3A"), 0.7, tones=[matter.linear("#7E4A30")], dirt=matter.linear("#2E211B"), hollow=0.5, reach=0.5)
    wood, board = matter.timber(), matter.timber("boards", "#C29A66")
    lawn, leaves = matter.grass(), matter.foliage()
    statue = figure(gold)
    statue.location = (0, 0, FOOT)
    statue["rise"] = [0.0, 0.0, FOOT + 10.5, FOOT + 27.5]
    base = pedestal(pink, rough, dark, copper)
    bpy.context.view_layer.update()
    for o in base:
        o.matrix_world = Matrix.Translation((0, 0, 9.95)) @ o.matrix_world
        o["rise"] = [13.1, 27.3, 99.0, 99.0]
    # The star stands in a meadow with a few bushes, and a path leads to its gate
    meadow = kit.apron("meadow", 33, lawn, 0.5, 0.12, inner=14)
    way = box("way", (4.2, 14, 0.24), (0, -26.5, 0.0), path, 0.05)
    meadow["fade"] = way["fade"] = [25.5, 32.0]
    rng = random.Random(8)
    bushes = []
    for i in range(15):
        a = TAU * (i + rng.uniform(-0.3, 0.3)) / 15
        if abs(math.cos(a)) < 0.25 and math.sin(a) < 0: continue
        bushes.append((math.cos(a) * 25.6, math.sin(a) * 25.6, 0.0, rng.uniform(0.9, 1.7)))
    return [statue] + base + fort(grey, lawn, path, rough) + [meadow, way, kit.shrubs("bushes", bushes, leaves)] + works(iron, wood, board, pink)

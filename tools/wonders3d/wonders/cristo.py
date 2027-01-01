"""Cristo Redentor: Landowski, da Silva Costa and Caquot, 1931. 30 m on a pedestal of 8 m, arms 28 m. The statue is archeomatique's photogrammetry of the real one (CC BY-NC).
Around it the summit of Corcovado, after an aerial scan: a knoll of gneiss with forest on its shoulders, a platform with a prow towards the bay, and the stairs to it."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import kit
import matter
import scans
from kit import box, lathe, prism
from matter import linear

NAME = "Cristo Redentor"
SCALE = 0.0086
VIEWS = ((0, 10), (40, 18), (180, 14), (-60, 36))
REACH = 0.7
TOP = 13.0    # of the knoll, where the platform lies


def figure():
    o = scans.load("cristo", turn=0, faces=140000)
    low, high = scans.bounds(o)
    whole = high.z - low.z
    # Its foot stands a fifth above the lower end of the scan, which has a torn pedestal: ours is modelled
    foot = low.z + whole * 0.232
    scans.keep(o, lambda c: c.z > foot)
    scans.largest(o)
    scans.fit(o, 30.0, (0, 0, TOP + 9.3))
    # Less of the camera's noise, above all on the back, which was photographed from below
    back = o.vertex_groups.new(name="back")
    for v in o.data.vertices: back.add([v.index], min(1.0, max(0.16, 0.5 + v.co.y * 0.9)), "REPLACE")
    m = o.modifiers.new("calm", "SMOOTH")
    m.factor, m.iterations, m.vertex_group = 0.5, 14, "back"
    o["texels"], o["bends"] = 1.5, 1
    # Soapstone, without the light of that day
    scans.surface(o, 0.72, 0.0, lambda n, c: n.mix(n.times(n.hollow(1.2), 0.35), n.mix(0.45, n.mix(1.0, c, (1.16, 1.12, 1.06), "MULTIPLY"), linear("#D8D2C4")), linear("#6E675B")))
    return scans.plain_share(o, 7000)


def knoll(rock, leaves):
    """Steep and bare in front and to the left, wooded behind"""
    def edge(a):    # how wide, by angle; the long axis points to the front
        return 20.5 + 2.2 * math.cos(2 * a) * -1 + 1.3 * math.sin(3 * a + 0.5)
    rows, n = 26, 96
    verts, faces = [], []
    for r in range(rows):
        t = r / (rows - 1)
        for i in range(n):
            a = kit.TAU * i / n
            bare = 0.5 + 0.5 * math.cos(a + math.pi / 2 + 0.5)     # 1 towards the front left
            steep = 0.30 + 0.25 * bare
            z = TOP - 0.2 - (TOP + 4.5) * t ** (1.6 - 0.5 * bare)
            # Rubble and soil lie at its foot
            out = edge(a) * (0.47 + 0.47 * t ** steep + 0.24 * max(0, t - 0.62) ** 1.3 / 0.38 ** 1.3)
            p = Vector((math.cos(a) * out, math.sin(a) * out * 1.08, z))
            # Ribs and gullies run down the wall
            out *= 1 + 0.07 * (noise.noise(Vector((a * 3.2, 1.7, t * 0.8))) + 0.5 * noise.noise(Vector((a * 9, 5, t * 1.5)))) * min(1, t * 3)
            verts.append((math.cos(a) * out, math.sin(a) * out * 1.08, z))
        if r:
            for i in range(n):
                j = (i + 1) % n
                faces.append(((r - 1) * n + i, r * n + i, r * n + j, (r - 1) * n + j))
    faces.append(tuple(range(n)))
    hill = kit.mesh("knoll", verts, faces, rock, smooth=True)
    with kit.edit(hill) as b: bmesh.ops.recalc_face_normals(b, faces=b.faces)
    d = hill.modifiers.new("plain hill", "DECIMATE")
    d.ratio = 0.42
    kit.worn(hill, 1.5, 3.2, 2, "VORONOI", "fine joints", simple=False)
    kit.worn(hill, 0.5, 0.9, 1, "CLOUDS", "fine grain")
    # Crowns of trees: lumps of lumps, melted together
    rng = random.Random(3)
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons([Vector(v) for v in verts], [f for f in faces])
    crowns = []
    while len(crowns) < 250:
        a, d_ = rng.uniform(0, kit.TAU), rng.uniform(8.5, 25.0)
        x, y = math.cos(a) * d_, math.sin(a) * d_ * 1.08
        bare = 0.5 + 0.5 * math.cos(a + math.pi / 2 + 0.5)
        if y < -4 and abs(x) < 6.5: continue          # the prow
        if y > 4 and abs(x - 3) < 2.6: continue       # the stairs
        hit = tree.ray_cast(Vector((x, y, 40)), Vector((0, 0, -1)))
        if hit[0] is None or hit[0].z < 0.3: continue
        # Bare walls, but thickets at their foot
        if rng.random() < bare * 1.25 - 0.05 and d_ > 11 and hit[0].z > 3.0: continue
        r = rng.uniform(1.1, 2.1)
        crowns.append((hit[0], r))
    wood = kit.crowns("forest", [(p + Vector((0, 0, r * 0.45)), r, rng.uniform(0.75, 1.0)) for p, r in crowns], leaves, 0.22, 0.03)
    hill["ground"], wood["ground"] = 2.6, 1.2
    return [hill, wood]


def platform(stone, granite, white, paving):
    out = []
    def outline(k=0.0):
        """Round behind the statue, with a long prow to the front"""
        w, prow = 7.6 + k, 4.3 + k
        back = [(w * math.cos(a), 1.0 + w * math.sin(a)) for a in (math.pi * i / 14 for i in range(15))]
        return back + [(-w, -5.0), (-prow, -8.5), (-prow, -18.5 - k), (prow, -18.5 - k), (prow, -8.5), (w, -5.0)]
    out.append(prism("platform", outline(), 4.6, (0, 0, TOP - 4.2), stone, 0.15))
    out.append(prism("paving", outline(-0.35), 0.2, (0, 0, TOP + 0.4), paving, 0.03))
    # Balustrade: posts with a rail, along the edge
    line = outline(-0.2)
    for (x0, y0), (x1, y1) in zip(line, line[1:] + line[:1]):
        l = math.hypot(x1 - x0, y1 - y0)
        turn = math.atan2(y1 - y0, x1 - x0)
        out.append(box("parapet", (l + 0.25, 0.28, 0.95), ((x0 + x1) / 2, (y0 + y1) / 2, TOP + 0.55), white, 0.05, turn))
        out.append(box("rail", (l + 0.35, 0.42, 0.16), ((x0 + x1) / 2, (y0 + y1) / 2, TOP + 1.5), white, 0.04, turn))
    # Pedestal of black granite with bevelled corners, a chapel in it
    def eight(w, c): return [(w, -w + c), (w, w - c), (w - c, w), (-w + c, w), (-w, w - c), (-w, -w + c), (-w + c, -w), (w - c, -w)]
    for w, c, z, h in ((6.1, 1.6, 0.5, 0.5), (5.6, 1.5, 1.0, 0.45), (4.75, 1.3, 1.45, 1.1), (4.35, 1.2, 2.55, 5.2), (4.65, 1.25, 7.75, 0.7), (4.0, 1.1, 8.45, 0.9)):
        out.append(prism("pedestal", eight(w, c), h, (0, 0, TOP + z), granite, 0.09))
    out.append(box("door", (1.7, 0.3, 2.9), (0, 4.45, TOP + 1.5), white, 0.05))
    for i in range(5): out.append(box("step", (5.0, 0.5, 0.2 * (5 - i)), (0, -6.3 - 0.45 * i, TOP + 0.5), stone, 0.03))
    # Stairs up the back in two flights, with landings
    for flight, (x, y, z, turn) in enumerate(((3.0, 9.0, TOP + 0.2, 0.0), (3.0, 15.0, TOP - 4.4, 0.0))):
        for i in range(12):
            out.append(box("stair", (3.0, 0.48, 1.6), (x, y + 0.45 * i, z - 1.4 - 0.36 * i), stone, 0.03))
        for s in (-1, 1):
            wall = prism("string", [(0, 0.6), (5.6, -3.9), (5.6, -2.7), (0, 1.5)], 0.3, mat=white, axis="y")
            wall.matrix_world = Matrix.Translation((x + s * 1.6 + 0.15, y - 0.2, z - 0.5)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
            out.append(wall)
        out.append(box("landing", (3.6, 1.6, 1.8), (x, y + 5.9, z - 6.0), stone, 0.08))
    return out


FOOT = TOP + 9.3


def works(concrete, wood, board, stone):
    """A frame of reinforced concrete like a tower with two arms, in a scaffold; the robe is cast around it from the foot up. The railway brought everything to the top."""
    out = []
    out += kit.stage([box("floor", (8.2, 8.2, 0.3), (0, 0, TOP + 3.0), stone)], 1, 1)
    out += kit.stage(kit.crane("derrick", (-4.6, 3.2, TOP + 0.6), 11, 7, wood, turn=-0.7), 1, 2)
    out += kit.stage(kit.heap("blocks", (0.5, -14.5, TOP + 0.6), 1.1, stone, 8, 3), 1, 3)
    legs = [(s * 2.1, t * 1.7) for s, t in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    def frame(height):
        f = []
        for x, y in legs: f.append(kit.bar("post", (x, y, FOOT - 0.5), (x * 0.8, y * 0.8, FOOT + height), 0.55, concrete))
        n = round(height / 3.1)
        for k in range(1, n + 1):
            z = FOOT + height * k / n
            w = 1 - 0.2 * k / n
            for i in range(4):
                a, b = legs[i], legs[(i + 1) % 4]
                f.append(kit.bar("beam", (a[0] * w, a[1] * w, z), (b[0] * w, b[1] * w, z), 0.38, concrete))
            a, b = legs[k % 4], legs[(k + 1) % 4]
            f.append(kit.bar("brace", (a[0] * w, a[1] * w, z - height / n), (b[0] * w, b[1] * w, z), 0.26, concrete))
        return f
    out += kit.stage(frame(15.0), 2, 2)
    arms = []
    for s in (-1, 1):
        for dz in (0, -1.7): arms.append(kit.bar("arm", (s * 1.2, 0, FOOT + 23.6 + dz), (s * 11.5, -0.6, FOOT + 22.9 + dz * 0.4), 0.42, concrete))
        for k in range(1, 6): arms.append(kit.bar("web", (s * (1.2 + 1.8 * k), 0, FOOT + 23.4), (s * (1.2 + 1.8 * (k - 0.5)), 0, FOOT + 22.3 + 0.14 * k), 0.24, concrete))
    out += kit.stage(frame(26.0) + arms, 3, 4)
    out += kit.stage(kit.scaffold("scaffold", -4.4, 4.4, -4.1, 4.1, FOOT - 0.6, 12.5, wood, 2.9, 3.1, board), 2, 2)
    out += kit.stage(kit.scaffold("scaffold", -4.6, 4.6, -4.3, 4.3, FOOT - 0.6, 24, wood, 3.1, 3.4, board), 3, 3)
    out += kit.stage(kit.scaffold("scaffold", -4.6, 4.6, -4.3, 4.3, FOOT - 0.6, 28, wood, 3.1, 4.0, board, sides="new"), 4, 4)
    return out


def build():
    rock = matter.material("gneiss", linear("#9A8578"), 0.85, tones=[linear("#7E6C64"), linear("#B39C8B")], dirt=linear("#3A302B"), hollow=0.8, reach=1.6, streaks=(linear("#4A3F3B"), 0.75), grain=(0.5, 0.18),
                           top=(linear("#6C7440"), 0.7), worn=linear("#C2AE9E"), edge=0.3)
    stone = matter.granite("grey stone", "#B7ADA0", grain=(1.5, 0.12), blocks=(1.4, 0.55, 0.07, linear("#6E665C"), 0.08))
    black = matter.material("black granite", linear("#3B3835"), 0.42, tones=[linear("#4A4541")], dirt=linear("#1E1C1A"), hollow=0.5, reach=0.6, blocks=(1.5, 0.9, 0.05, linear("#24211F"), 0.12), grain=(3, 0.15))
    white = matter.material("limewash", linear("#D9D2C4"), 0.8, dirt=linear("#857C6D"), hollow=0.5, reach=0.5, grain=(1.5, 0.06))
    statue = figure()
    statue["rise"] = [0.0, 0.0, FOOT + 9.0, FOOT + 20.5]
    terrace = platform(stone, black, white, matter.material("paving", linear("#B8A093"), 0.85, tones=[linear("#A89083")], dirt=linear("#6B5A50"), hollow=0.6, reach=1.0, blocks=(1.2, 1.2, 0.05, linear("#8A766A"), 0.06), grain=(1.5, 0.1)))
    for o in terrace:
        if o.name.startswith(("pedestal", "door")): o["rise"] = [TOP + 3.1, 99.0, 99.0, 99.0]
        elif o.name.startswith(("parapet", "rail")): o["from"] = 3
    return [statue] + knoll(rock, matter.foliage("forest")) + terrace + works(matter.raw_concrete(), matter.timber(), matter.timber("boards", "#C29A66"), stone)

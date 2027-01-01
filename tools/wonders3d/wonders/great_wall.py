"""The Great Wall, as the Ming built it in the 14th to 16th century: a stretch of 110 m over a ridge, between three watchtowers.
The towers are a real one in Hebei, from Scandinavian's drone survey (DroneScan China, CC BY), 11 m wide, with battlements and a guardhouse put back where bushes grow today.
Wall, steps, battlements, ridge and woods are modelled. The wall is 7 m high and 5.5 m wide, as at Badaling."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import kit
import matter
import scans
from matter import linear

NAME = "Great Wall"
SCALE = 0.0046
VIEWS = ((0, 30), (40, 30), (180, 24), (-50, 40))
REACH = 1.2

# Where it runs: x, y, and height of the ground below it
WAY = [(-50, -13, 2.0), (-41, -14, 4.5), (-31, -9, 9.0), (-21, 1, 13.0), (-11, 8, 17.5), (0, 9, 20.0), (11, 5, 17.0), (20, -3, 12.0), (30, -6, 9.0), (40, -1, 6.0), (49, 8, 2.5)]
TOWERS = (0.0, 0.5, 1.0)
HALF, HIGH = 2.6, 7.0


def spline(t):
    """Catmull-Rom through WAY, t from 0 to 1"""
    n = len(WAY) - 1
    i = min(n - 1, int(t * n))
    f = t * n - i
    p = [Vector(WAY[max(0, min(n, i + k))]) for k in (-1, 0, 1, 2)]
    return 0.5 * (2 * p[1] + (p[2] - p[0]) * f + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * f * f + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * f ** 3)


def course(step):
    """Places along it, evenly: (place, direction, length so far)"""
    fine = [spline(i / 3000) for i in range(3001)]
    out, run, due = [], 0.0, 0.0
    for a, b in zip(fine, fine[1:]):
        if run >= due:
            d = (b - a).xy.normalized()
            out.append((a.copy(), Vector((d.x, d.y, 0)), run))
            due += step
        run += (b - a).xy.length
    return out, run


def sweep(name, mat, outline, step, first=0.0, last=1.0, steps=False):
    """An outline (aside, height) drawn along the way"""
    places, length = course(step)
    places = [p for p in places if first * length <= p[2] <= last * length]
    verts, faces = [], []
    m = len(outline)
    rows = []
    for k, (p, d, run) in enumerate(places):
        side = Vector((-d.y, d.x, 0))
        z = p.z
        rows.append([p + side * a + Vector((0, 0, h)) for a, h in outline])
        if steps and k + 1 < len(places):     # treads: level, then up
            rows.append([q.xyz + (places[k + 1][0] - p).xy.to_3d() for q in rows[-1]])
    for r, row in enumerate(rows):
        verts += row
        if r: faces += [((r - 1) * m + i, r * m + i, r * m + (i + 1) % m, (r - 1) * m + (i + 1) % m) for i in range(m)]
    faces += [tuple(range(m)), tuple((len(rows) - 1) * m + i for i in range(m))[::-1]]
    o = kit.mesh(name, verts, faces, mat)
    with kit.edit(o) as b:
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
    return o


FOOT, TOP, WIDE = 3.9, 13.1, 11.1


def tower_scan():
    """The walls of the tower, square to the axes, 11.2 m wide. Without the bushes at their foot and the ruins on top; they stand on a modelled plinth"""
    o = scans.load("wall", turn=-57.238)
    at = Matrix.Rotation(math.radians(-57.238), 4, "Z") @ Vector((10.17, -1012.97, 0)) + Vector((1.24, -0.045, 0))
    o.data.transform(Matrix.Translation((0, 0, FOOT)) @ Matrix.Scale(1.69, 4) @ Matrix.Translation((-at.x, -at.y, 364.55)))
    def shell(c):
        lean = 0.045 * (c.z - FOOT) * 0.55
        return FOOT + 0.15 < c.z < TOP - 0.1 and 4.6 < max(abs(c.x), abs(c.y)) < 5.86 - lean and min(abs(c.x), abs(c.y)) < 5.86 - lean
    scans.keep(o, shell)
    scans.largest(o, 0.02)
    o.data.transform(Matrix.Rotation(math.pi / 2, 4, "Z"))      # its door towards +x, along the wall
    return o


def merlons(places, mat, aside, size, name):
    w, d, h = size
    first = None
    out = []
    for p, dirn in places:
        side = Vector((-dirn.y, dirn.x, 0))
        q = p + side * aside
        if first is None:
            first = kit.box(name, size, q, mat, 0.07, math.atan2(dirn.y, dirn.x))
            out.append(first)
        else: out += kit.copies(first, [(*q, math.atan2(dirn.y, dirn.x))])
    return out


def build():
    def survey(n, c):
        """Its bricks, less pink than the camera saw them"""
        light = n.new("ShaderNodeRGBToBW", [c])
        tone = n.mix(1.0, n.mix(n.ramp(n.noise(0.5, 4), 0.35, 0.65), linear("#CDB898"), linear("#B7A383")), n.new("ShaderNodeCombineColor", [n.times(light, 2.9)] * 3), "MULTIPLY")
        return n.mix(0.80, c, tone)
    brick = matter.material("grey brick", linear("#B3A48B"), 0.9, tones=[linear("#9E917B"), linear("#C4B69B")], dirt=linear("#5A5040"), hollow=0.65, reach=1.0, worn=linear("#D2C6AE"), edge=0.35,
                            blocks=(0.95, 0.32, 0.05, linear("#CBBFA6"), 0.14), streaks=(linear("#6E6552"), 0.4), grain=(0.9, 0.12))
    stones = matter.material("granite blocks", linear("#AA9F8C"), 0.88, tones=[linear("#978C7B"), linear("#BBB09C")], dirt=linear("#564D3F"), hollow=0.7, reach=1.2, worn=linear("#CDC3B0"), edge=0.3,
                             blocks=(1.5, 0.62, 0.07, linear("#857A67"), 0.16), streaks=(linear("#6A6150"), 0.5), grain=(0.7, 0.14))
    paving = matter.material("paving", linear("#B9AC93"), 0.9, tones=[linear("#A59982"), linear("#C8BBA2")], dirt=linear("#5F5544"), hollow=0.75, reach=0.9, grain=(1.3, 0.14))
    tiles = matter.material("roof tiles", linear("#5E6063"), 0.75, tones=[linear("#6D6F70"), linear("#4F5153")], dirt=linear("#2E2F30"), hollow=0.6, reach=0.4, grain=(1.5, 0.15))
    red = matter.material("red lacquer", linear("#8C3B2A"), 0.6, tones=[linear("#7A3325")], dirt=linear("#3C1912"), hollow=0.6, reach=0.5, grain=(1.5, 0.1))
    loess = matter.material("rammed earth", linear("#B59468"), 0.95, tones=[linear("#A1825A"), linear("#C4A579")], dirt=linear("#6B5236"), hollow=0.6, reach=1.0, blocks=(40.0, 0.35, 0.05, linear("#8F7149"), 0.03), grain=(0.9, 0.18))
    wood, board = matter.timber(), matter.timber("boards", "#C29A66")

    shade = matter.material("dark", (0.03, 0.025, 0.02), 0.95)
    out = []
    _, length = course(1.0)
    # Body of the wall: granite below, brick above; earth within, which one sees while it is being built
    for half, (a, b) in enumerate(((0.0, 0.5), (0.5, 1.0))):
        low = sweep("foot", stones, [(-HALF - 0.55, -5), (HALF + 0.55, -5), (HALF + 0.28, 2.6), (-HALF - 0.28, 2.6)], 1.1, a, b)
        high = sweep("wall", brick, [(-HALF - 0.28, 2.5), (HALF + 0.28, 2.5), (HALF, HIGH), (-HALF, HIGH)], 1.1, a, b)
        band = sweep("band", brick, [(-HALF - 0.16, HIGH - 0.35), (HALF + 0.16, HIGH - 0.35), (HALF + 0.16, HIGH - 0.1), (-HALF - 0.16, HIGH - 0.1)], 1.1, a, b)
        for o in (low, high): kit.worn(o, 0.16, 1.1, 2)
        for o in (low, high, band):
            d = o.modifiers.new("plain run", "DECIMATE")
            d.decimate_type, d.angle_limit = "DISSOLVE", math.radians(3.5)
        flat = sweep("walk", paving, [(-HALF, HIGH - 0.5), (HALF, HIGH - 0.5), (HALF, HIGH + 0.02), (-HALF, HIGH + 0.02)], 2.2, a, b)
        flat["plain only"] = True
        treads = sweep("walk", paving, [(-HALF, HIGH - 0.5), (HALF, HIGH - 0.5), (HALF, HIGH + 0.06), (-HALF, HIGH + 0.06)], 0.62, a, b, steps=True)
        kit.bevel(treads, 0.05, 1)
        treads["fine only"] = True
        sills = [sweep("parapet", brick, [(s * (HALF - 0.45), HIGH - 0.1), (s * HALF, HIGH - 0.1), (s * HALF, HIGH + 0.95), (s * (HALF - 0.45), HIGH + 0.95)], 1.1, a, b) for s in (-1, 1)]
        for o in sills:
            d = o.modifiers.new("plain run", "DECIMATE")
            d.decimate_type, d.angle_limit = "DISSOLVE", math.radians(5)
        places, _ = course(2.35)
        # Battlements towards the enemy (behind, +y), a lower parapet with fewer teeth inside
        teeth = [(p + Vector((0, 0, HIGH + 0.85)), d) for p, d, run in places if a * length + (5.6 if a == 0 else 4) < run < b * length - 4]
        teeth = merlons(teeth, brick, HALF - 0.23, (1.55, 0.46, 1.15), "merlon") + merlons(teeth, brick, -HALF + 0.23, (1.55, 0.46, 1.0), "merlon")
        first = 2 if half == 0 else 4
        low["from"] = 1 if half == 0 else 2
        for o in (high, band, flat, treads): o["from"] = first
        for o in sills + teeth: o["from"] = first + 1
        out += [low, high, band, flat, treads] + sills + teeth
        core = sweep("earth core", loess, [(-HALF + 0.3, -4), (HALF - 0.3, -4), (HALF - 0.8, 4.6), (-HALF + 0.8, 4.6)], 1.1, a, b)
        kit.worn(core, 0.3, 0.9, 2)
        out += kit.stage([core], 1 if half == 0 else 2, first - 1)

    # Towers
    base = tower_scan()
    scans.surface(base, 0.9, 0.0, survey)
    whole = []
    for k, t in enumerate(TOWERS):
        places, length = course(0.5)
        p, d, _ = min(places, key=lambda q: abs(q[2] - t * length))
        turn = math.atan2(d.y, d.x)
        body = base.copy()
        body.data = base.data.copy()
        body.name = "tower"
        kit.link(body)
        foot = p.z - 0.2
        m = Matrix.Translation((p.x, p.y, foot)) @ Matrix.Rotation(turn + (math.pi if k == 2 else 0), 4, "Z")
        body.data.transform(m)
        scans.plain_share(body, 620)
        body["texels"] = 1.25
        start, done = (1, 2, 4)[k], (2, 3, 5)[k]
        top = TOP
        parts = [body]
        # Cornice, floor, battlements with loopholes
        w = WIDE
        plinth = kit.box("plinth", (w + 0.75, w + 0.75, 6.0 + FOOT + 0.35), (0, 0, -6.0), stones, 0.1, taper=(w + 0.35) / (w + 0.75))
        kit.worn(plinth, 0.16, 1.1, 3)
        kit.moved([plinth], m)
        plinth["from"] = start
        dark = kit.box("dark inside", (w - 1.3, w - 1.3, TOP - FOOT - 0.8), (0, 0, FOOT + 0.3), shade)
        kit.moved([dark], m)
        dark["from"] = done
        out += [plinth, dark]
        deck = [kit.box("cornice", (w + 0.5, w + 0.5, 0.3), (0, 0, top - 0.25), brick, 0.06), kit.box("floor", (w, w, 0.25), (0, 0, top), paving)]
        for s in range(4):
            r = Matrix.Rotation(s * math.pi / 2, 4, "Z")
            sill = kit.box("parapet", (w + 0.2, 0.5, 0.95), (0, -w / 2 + 0.15, top), brick, 0.05)
            kit.moved([sill], r)
            deck.append(sill)
            n = 5
            for i in range(n):
                x = (i - (n - 1) / 2) * (w - 1.1) / (n - 1)
                b = kit.box("merlon", (1.35, 0.5, 1.05), (0, 0, 0), brick, 0.07)
                b.matrix_world = r @ Matrix.Translation((x, -w / 2 + 0.15, top + 0.9))
                deck.append(b)
        if k == 1: deck += guardhouse(top + 0.2, brick, tiles, red)
        kit.moved(deck, m)
        for o in deck: o["from"] = done
        body["from"] = start
        if k: body["rise"] = [0.0, foot + 5.0, 999.0, 999.0] if k == 1 else [0.0, 0.0, 0.0, foot + 7.0]
        else: body["rise"] = [foot + 7.0, 999.0, 999.0, 999.0]
        # Scaffold and crane while it grows
        works = kit.scaffold("scaffold", -6.9, 6.9, -6.9, 6.9, 0.0, 9.0, wood, 3.4, 3.0, board, sides="nesw", thick=0.2) + kit.crane("derrick", (2.5, 1.0, (7.0, 5.0, 7.0)[k] - 0.5), 8, 6.5, wood, turn=-2.2)
        kit.moved(works, m)
        out += deck + [body] + kit.stage(works, start, start)
    bpy.data.objects.remove(base)
    out += land() + supplies(brick, stones, loess, wood, board)
    return out



def guardhouse(z, brick, tiles, red):
    """One room under a hipped roof with lifted corners"""
    out = [kit.box("house", (5.6, 4.0, 2.7), (0, 0, z), brick, 0.05)]
    for x in (-1.5, 0, 1.5): out.append(kit.box("door", (1.1, 0.2, 2.0), (x, -2.0, z + 0.1), red, 0.03))
    for x in (-2.9, -0.97, 0.97, 2.9):
        for y in (-2.75,): out.append(kit.lathe("column", [(0, 0), (0.16, 0), (0.15, 2.6), (0, 2.6)], (x, y, z), red, 16, 6))
    n, rows = 12, 7
    verts, faces = [], []
    ring = []
    for r in range(rows + 1):
        t = r / rows
        wx, wy = 4.3 - 2.5 * t, 3.35 * (1 - t)
        h = 2.5 + 2.1 * t ** 1.55
        loop = []
        for s in range(4):
            for i in range(n):
                f = 2 * i / n - 1
                x, y = ((f * wx, -wy), (wx, f * wy), (-f * wx, wy), (-wx, -f * wy))[s]
                lift = 0.55 * abs(f) ** 5 * (1 - t) ** 2
                loop.append((x * (1 + 0.04 * abs(f) ** 5 * (1 - t)), y * (1 + 0.04 * abs(f) ** 5 * (1 - t)), z + h + lift))
        ring.append(loop)
    for loop in ring: verts += loop
    m = 4 * n
    for r in range(rows): faces += [(r * m + i, r * m + (i + 1) % m, (r + 1) * m + (i + 1) % m, (r + 1) * m + i) for i in range(m)]
    o = kit.mesh("roof", verts, faces, tiles, smooth=True)
    kit.thick(o, 0.22)
    kit.shade(o, 50)
    d = o.modifiers.new("plain roof", "DECIMATE")
    d.ratio = 0.35
    out.append(o)
    out.append(kit.box("ridge", (3.9, 0.35, 0.5), (0, 0, z + 4.5), tiles, 0.08))
    for s in (-1, 1): out.append(kit.box("ridge end", (0.3, 0.4, 0.95), (s * 1.95, 0, z + 4.5), tiles, 0.1))
    return out


def ground_at(x, y, places):
    near = min(places, key=lambda q: (q[0].x - x) ** 2 + (q[0].y - y) ** 2)
    away = math.hypot(near[0].x - x, near[0].y - y)
    rough = noise.fractal(Vector((x * 0.05, y * 0.05, 7)), 1.0, 2.0, 4)
    spur = abs(noise.noise(Vector((x * 0.075, y * 0.03, 2))))
    top = near[0].z
    h = top + 0.4 - 0.10 * away - (0.34 + 0.16 * spur) * max(0, away - 4) - 0.006 * max(0, away - 4) ** 2 + min(1, away / 10) * (2.6 * rough + 1.6 * spur) * min(1, top / 8)
    return h


def land():
    grass = matter.material("hillside", linear("#6E7C3E"), 0.95, tones=[linear("#84894A"), linear("#586B32"), linear("#9A8F5C")], dirt=linear("#323D1F"), hollow=0.75, reach=1.6, grain=(0.28, 0.2),
                            more=lambda n, c, r: (n.mix(n.ramp(n.math("ABSOLUTE", n.up()), 0.80, 0.55), c, n.mix(n.ramp(n.noise(0.3, 5), 0.4, 0.6), linear("#A08C72"), linear("#7D6C58"))), r))
    places, length = course(0.6)
    x0, x1, y0, y1, nx, ny = -72, 72, -52, 50, 150, 106
    verts, faces = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
            verts.append((x, y, max(-3.0, ground_at(x, y, places))))
            if i < nx and j < ny: faces.append((j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i))
    o = kit.mesh("ridge", verts, faces, grass, smooth=True)
    with kit.edit(o) as b: bmesh.ops.delete(b, geom=[f for f in b.faces if all(v.co.z <= -2.9 for v in f.verts)], context="FACES")
    d = o.modifiers.new("plain ridge", "DECIMATE")
    d.ratio = 0.11
    kit.worn(o, 0.9, 1.9, 2, name="fine ground", simple=False)
    o["ground"], o["bends"], o["texels"] = 2.2, 1, 0.8
    # Woods and rocks on the flanks, thinner towards the foot
    rng = random.Random(12)
    trees, rocks = [], []
    while len(trees) < 150:
        x, y = rng.uniform(-58, 58), rng.uniform(-36, 36)
        near = min(places, key=lambda q: (q[0].x - x) ** 2 + (q[0].y - y) ** 2)
        away = math.hypot(near[0].x - x, near[0].y - y)
        z = ground_at(x, y, places)
        tower = min(math.hypot(x - q[0].x, y - q[0].y) for q in (places[0], places[len(places) // 2], places[-1]))
        if away < 5.6 or tower < 10 or z < 0.5 or noise.noise(Vector((x * 0.07, y * 0.07, 3))) < -0.12 + 0.3 * rng.random(): continue
        # In front they stay low, so that one sees the wall
        trees.append((x, y, z - 0.5, rng.uniform(0.9, 1.6) if y < near[0].y else rng.uniform(1.2, 2.3)))
    wood = kit.shrubs("woods", trees, matter.foliage("woods"), 0.30, 0.035, 5)
    stone = matter.material("outcrop", linear("#B09C82"), 0.9, tones=[linear("#96836C"), linear("#C4B196")], dirt=linear("#5B4C3B"), hollow=0.7, reach=0.9, streaks=(linear("#6E5F4D"), 0.5), grain=(0.6, 0.18))
    while len(rocks) < 34:
        x, y = rng.uniform(-52, 52), rng.uniform(-30, 26)
        near = min(places, key=lambda q: (q[0].x - x) ** 2 + (q[0].y - y) ** 2)
        away = math.hypot(near[0].x - x, near[0].y - y)
        z = ground_at(x, y, places)
        if not 4.6 < away < 17 or z < 0.6: continue
        s = rng.uniform(0.7, 2.1)
        b = kit.box("rock", (s * rng.uniform(1.0, 1.9), s * rng.uniform(0.8, 1.4), s * rng.uniform(0.9, 1.5)), (x, y, z - 0.5 * s), stone, 0.2, rng.uniform(0, 3), taper=rng.uniform(0.45, 0.8))
        kit.worn(b, 0.55, 1.2, 3)
        rocks.append(b)
    return [o, wood] + rocks


def supplies(brick, stones, loess, wood, board):
    """Kilns stood by the wall; bricks went up in baskets, blocks on sledges"""
    places, length = course(0.6)
    out = []
    def beside(t, aside):
        p, d, _ = min(places, key=lambda q: abs(q[2] - t * length))
        q = p + Vector((-d.y, d.x, 0)) * aside
        return q.x, q.y, ground_at(q.x, q.y, places)
    for stage, spots in ((1, (0.16, 0.34)), (2, (0.34, 0.62)), (3, (0.62, 0.80)), (4, (0.84,))):
        parts = []
        for k, t in enumerate(spots):
            parts += kit.heap("bricks", beside(t, -7.5), 1.25, brick if k else stones, 10, stage * 3 + k)
            x, y, z = beside(t + 0.05, -6.2)
            parts += kit.crane("derrick", (x, y, z), 11, 6, wood, turn=1.4)
        out += kit.stage(parts, stage, stage)
    return out

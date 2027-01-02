"""What stands in towns of every age between the houses: parks, gardens, ponds, fountains, graveyards, columns, arches, and the landmarks of each people. Sizes are those of the places the game keeps for them. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
import random
from craft import L, box, carve, face, from_bmesh, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, slim, speckle, within
from timber import *
from masonry import *
from storeys import *
from storeys import paved
import masonry
import aksum
import han
import marae
import sanchi
import teotihuacan
import ganondagan
import urbs
import yards

MODELS = {}
masonry.EXTRA.update({"lawngrass": ("garden", (0.70, 0.86, 0.50), PLAIN), "gravel": ("plaster", (0.98, 0.88, 0.70), PLAIN), "flowerred": ("foliage", (1.30, 0.40, 0.32), PLAIN), "floweryellow": ("foliage", (1.40, 1.05, 0.36), PLAIN), "flowerwhite": ("foliage", (1.45, 1.40, 1.30), PLAIN), "darkleaf": ("foliage", (0.42, 0.62, 0.34), PLAIN), "pinkgranite": ("marble", (1.00, 0.74, 0.62), PLAIN), "vermilion": ("planks", (0.90, 0.30, 0.16), PLAIN)})


def model(*names):
    def register(make):
        for name in names: MODELS[name] = slim(make)
        return make
    return register


def lawn(w, d, seed=1, h=0.14, power=4.0, material=None):
    """Grass with a rounded outline and a kerb"""
    def ring(k, z, n=L(56, 24, 12)):
        out = []
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            r = 1 / (abs(math.cos(a)) ** power + abs(math.sin(a)) ** power) ** (1 / power)
            out.append(Vector((math.cos(a) * r * w / 2 * k, math.sin(a) * r * d / 2 * k, z)))
        return out
    kerb = grid([ring(1.0, -0.4), ring(1.0, h), ring(1 - 0.24 / w * 2, h)], S.travertine, "kerb", closed=True, smooth=False)
    top = from_points(ring(1 - 0.24 / w * 2, h - 0.03), material or S.lawngrass)
    return [kerb, paint(top, lambda p, n: 1 + 0.16 * speckle(p, 1.2, seed))]


def from_points(points, material):
    """Flat, with a point in its middle, so that paint has somewhere to lie"""
    b = bmesh.new()
    v = [b.verts.new(p) for p in points]; c = b.verts.new(sum(points, Vector()) / len(points))
    for p, q in zip(v, v[1:] + v[:1]): b.faces.new((c, p, q))
    return from_bmesh(b, "top", material)


def way(points, w, z=0.145, material=None):
    """Path of gravel along points"""
    rows = []
    for i, p in enumerate(points):
        a, b = Vector(points[max(0, i - 1)]), Vector(points[min(len(points) - 1, i + 1)])
        t = (b - a).normalized(); s = Vector((-t.y, t.x)) * w / 2
        rows.append([Vector((p[0] + s.x, p[1] + s.y, z)), Vector((p[0] - s.x, p[1] - s.y, z))])
    g = grid(rows, material or S.gravel, "path", smooth=False)
    if g.data.polygons and g.data.polygons[0].normal.z < 0: g.data.flip_normals()
    return [paint(g, lambda p, n: 1 + 0.08 * speckle(p, 0.8, 5))]


def around(r, r2, z, w, n=None, material=None, x=0.0, y=0.0, a0=0, a1=360):
    n = n or L(40, 18, 10)
    pts = [(x + math.cos(math.radians(a0 + (a1 - a0) * i / n)) * r, y + math.sin(math.radians(a0 + (a1 - a0) * i / n)) * r2) for i in range(n + 1)]
    return way(pts, w, z, material)


def bed(x, y, w, d, color, seed=1, z=0.12):
    """Flowers in a low hedge"""
    b = lumps(box((w, d, 0.30), (x, y, z), color, 0.08), 0.06, 0.25, seed)
    return [paint(b, lambda p, n: 0.72 + 0.30 * max(0, n.z) + 0.24 * speckle(p, 0.25, seed))]


def bench(x, y, turn=0.0, z=0.13): return slight(place([box((1.3, 0.38, 0.08), (0, 0, 0.36), S.marble), box((0.16, 0.34, 0.36), (-0.45, 0, 0), S.marble), box((0.16, 0.34, 0.36), (0.45, 0, 0), S.marble)], (x, y, z), turn)) if L.fine else []


def round_basin(x, y, r, h=0.45, z=0.0, tiers=2, statue_=None, stone=None):
    """Basins one over the other, water falling between them"""
    stone = stone or S.marble
    n = L(44, 18, 9)
    o = [lathe([(r * 1.06, z - 0.2), (r * 1.06, z + 0.10), (r, z + 0.12), (r * 0.98, z + h - 0.08), (r * 1.05, z + h), (r * 0.90, z + h), (r * 0.88, z + 0.12)] if L.fine else [(r, z), (r, z + h), (r * 0.9, z + h)], stone, n, "basin", (x, y, 0)), lathe([(r * 0.90, z + h - 0.12), (0, z + h - 0.12)], S.water, n, "water", (x, y, 0))]
    low, rr = z + h - 0.12, r
    for k in range(tiers):
        rr *= 0.46; top = low + r * (0.62 - 0.12 * k)
        o += [lathe([(rr * 0.30, low), (rr * 0.16, low + 0.12), (rr * 0.20, top - 0.25), (rr * 0.85, top - 0.08), (rr, top), (rr * 0.90, top + 0.02), (0, top - 0.05)] if L.fine else [(rr * 0.25, low), (rr, top), (0, top)], stone, L(32, 12, 6), "bowl", (x, y, 0))]
        if L.fine: o += slight([lathe([(rr * 0.99, top - 0.01), (rr * 1.12, low + 0.02)], S.water, L(32, 12, 6), "fall", (x, y, 0))]) if k == 0 else []
        low = top
    return o + (statue_(x, y, low - 0.05) if statue_ else figure(x, y, low - 0.05, r * 0.45, stone))


@model("touch/park")
def park():
    """Lawns under old trees, a pond with a footbridge, paths that wind, beds of flowers"""
    o = lawn(15.0, 11.0, 1) + around(5.3, 3.6, 0.15, 0.85) + way([(0.3, -5.45), (0.1, -4.6), (0, -3.55)], 1.1) + way([(-7.3, 0.6), (-6.2, 0.3), (-5.25, 0.2)], 0.9)
    b = lathe([(2.55, 0.10), (2.45, 0.24), (2.2, 0.20)], S.rubble, L(40, 18, 10), "shore", (0.5, 0.2, 0), oval=0.66); lumps(b, 0.10, 0.5, 2)
    o += [b, lathe([(2.35, 0.17), (0, 0.17)], S.water, L(40, 18, 10), "water", (0.5, 0.2, 0), oval=0.66)]
    n = L(9, 6, 3)
    o += [box((0.95, 3.9 / n + 0.03, 0.10), (-0.1, 0.2 + (i + 0.5) / n * 3.9 - 1.95, 0.25 + 0.55 * math.sin(math.pi * (i + 0.5) / n)), M.pale) for i in range(n)] + ([pole((-0.1 + s * 0.45, 0.2 - 1.95 + 3.9 * i / 6, 0.95 + 0.55 * math.sin(math.pi * i / 6)), (-0.1 + s * 0.45, 0.2 - 1.95 + 3.9 * (i + 1) / 6, 0.95 + 0.55 * math.sin(math.pi * (i + 1) / 6)), 0.045, M.oak, sides=L(6, 3, 3)) for s in (1, -1) for i in range(6)] + [pole((-0.1 + s * 0.45, 0.2 - 1.95 + 3.9 * i / 4, 0.2), (-0.1 + s * 0.45, 0.2 - 1.95 + 3.9 * i / 4, 0.95 + 0.55 * math.sin(math.pi * i / 4)), 0.04, M.oak, sides=L(6, 3, 3)) for s in (1, -1) for i in range(5)] if L.fine else [])
    for i, (x, y, h) in enumerate(((-6.1, 3.5, 5.0), (-4.2, -1.3, 3.9), (-6.2, -3.3, 4.4), (-2.6, 4.3, 4.6), (2.3, 4.2, 5.2), (6.1, 2.9, 4.8), (6.4, -1.1, 4.1), (4.9, -3.9, 4.7), (-2.6, -4.4, 3.6))):
        t = small_tree(x, y, h, 0.1, 10 + i, (S.leaf, S.darkleaf)[i % 3 == 1])
        o += t if L.fine else t[:2] + t[-1:]
    o += bed(2.1, -4.6, 1.7, 0.6, S.flowerred, 21) + bed(2.0, -2.9, 1.1, 0.5, S.floweryellow, 22) + bed(-1.6, -2.95, 1.1, 0.5, S.flowerwhite, 23) + bench(3.4, 2.9, 200) + bench(-3.2, 2.2, 120) + bench(4.6, -1.8, -70)
    return o + person(-0.6, -4.3, 20, S.blue, z=0.14) + person(4.0, 0.2, 200, S.red, z=0.14)


@model("touch/garden")
def garden():
    """Beds within low hedges around a basin, clipped trees, a pergola"""
    o = lawn(9.1, 6.5, 2, power=8.0, material=S.gravel)
    for a in (1, -1):
        for b in (1, -1):
            # One block from afar, of which the bed leaves an edge
            if not L.fine: o.append(box((3.05, 1.33, 0.26), (a * 2.71, b * 1.235, 0.10), S.hedge))
            else: o += hedge(a * 2.75, b * 1.75, 2.6, 0.30, 0.42, 3, 0.10) + hedge(a * 2.75, b * 0.72, 2.6, 0.30, 0.42, 4, 0.10) + hedge(a * 1.32, b * 1.23, 0.30, 1.3, 0.42, 5, 0.10) + hedge(a * 4.1, b * 1.23, 0.30, 1.3, 0.42, 6, 0.10)
            o += bed(a * 2.7, b * 1.23, 2.2, 0.62, (S.flowerred, S.floweryellow, S.flowerwhite, S.flowerred)[(a + 1) + (b + 1) // 2 if a > 0 else (b + 1) // 2], 7)
            o += cypress(a * 4.1, b * 2.75, 2.9, 8 + a + b, 0.1)
    return o + round_basin(0, 0, 0.95, 0.42, 0.10, 1) + bench(0, 2.3, 0) + bench(0, -2.35, 180) + place(statue(0, 0, 0, 1.5, S.marble, 0.7, S.travertine), (-2.0, 2.7, 0.1)) + place(statue(0, 0, 0, 1.5, S.marble, 0.7, S.travertine), (2.0, 2.7, 0.1)) + person(1.0, -2.0, 20, M.linen, z=0.12)


@model("touch/pond")
def pond():
    """Water with reeds and lilies, willows, a landing of planks"""
    bank_ = lathe([(5.3, -0.2), (4.9, 0.16), (4.3, 0.18), (3.9, 0.02)], M.turf, L(56, 24, 12), "bank", (0, 0, 0), oval=0.98); lumps(bank_, 0.14, 1.2, 31, direction='Z')
    o = [paint(bank_, lambda p, n: 1 + 0.2 * speckle(p, 0.9, 31)), lathe([(4.12, 0.06), (0, 0.06)], S.water, L(56, 24, 12), "water", oval=0.98)]
    for i, (x, y, h) in enumerate(((-3.9, 3.0, 4.6), (4.1, 2.3, 4.0), (-4.3, -2.0, 3.7))): o += small_tree(x, y, h, 0.1, 32 + i, (S.darkleaf, S.leaf)[i % 2])
    if L.fine:
        rnd = random.Random(35)
        for i in range(L(60, 22, 0)):
            a = math.radians(rnd.choice((rnd.uniform(20, 80), rnd.uniform(150, 205), rnd.uniform(285, 325)))); r = rnd.uniform(3.5, 4.0)
            x, y = math.cos(a) * r, math.sin(a) * r * 0.98
            o += slight([pole((x, y, 0), (x + rnd.uniform(-0.15, 0.15), y + rnd.uniform(-0.1, 0.1), rnd.uniform(0.7, 1.25)), 0.035, S.darkleaf, 0.01, sides=3, cap=False)])
        o += slight([lathe([(r, 0.085), (0, 0.095)], S.leaf, L(14, 7, 4), "pad", (x, y, 0)) for x, y, r in ((-1.4, 1.6, 0.34), (-0.9, 1.1, 0.26), (-2.0, 1.0, 0.30), (1.9, -1.3, 0.32), (2.4, -0.8, 0.26), (1.5, 1.9, 0.28))] + [lathe([(0.08, 0.09), (0.17, 0.24), (0, 0.18)], S.flowerwhite, L(10, 6, 4), "lily", (x, y, 0)) for x, y in ((-1.4, 1.6), (2.4, -0.8), (1.5, 1.9))])
        o += [pole((s * 0.5 + 0.4, -4.2 + k * 1.0, -0.4), (s * 0.5 + 0.4, -4.2 + k * 1.0, 0.55), 0.08, M.bark, sides=L(8, 4, 3)) for s in (1, -1) for k in range(3)]
    return o + [box((1.1, 0.32, 0.08), (0.4, -4.6 + 0.36 * i, 0.34), M.silver) for i in range(L(8, 8, 2))] + person(0.5, -2.4, 170, M.linen, z=0.42)


@model("touch/fountain")
def fountain():
    """Square with a basin of three bowls, seats and clipped trees in tubs"""
    o = [paint(box((8.5, 7.4, 1.1), (0, 0, -1.0), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 1.2, 41))] + [lathe([(2.75, 0.08), (2.7, 0.26), (0, 0.27)], S.travertine, L(44, 18, 9), "step", smooth=False)] + round_basin(0, 0, 2.05, 0.62, 0.24, 2)
    for a in (1, -1):
        for b in (1, -1): o += [box((0.8, 0.8, 0.55), (a * 3.4, b * 2.85, 0.08), S.travertine, 0.05, taper=1.1)] + cypress(a * 3.4, b * 2.85, 2.3, 42 + a + b, 0.55)
    return o + bench(-3.4, 0, 90, 0.08) + bench(3.4, 0, -90, 0.08) + person(1.5, -3.0, 30, S.red, z=0.1) + person(-2.2, -2.6, 320, M.linen, z=0.1)


@model("touch/graveyard")
def graveyard():
    """Stones in the grass under a yew, a low wall, a small house for the dead"""
    o = lawn(8.7, 6.5, 51, power=9.0)
    rnd = random.Random(52)
    for i in range(L(20, 15, 8)):
        x, y = -3.5 + (i % 5) * 1.35 + rnd.uniform(-0.15, 0.15), -2.4 + (i // 5) * 1.35 + rnd.uniform(-0.1, 0.1)
        if x > 1.2 and y > -0.4: continue
        if i % 4 == 2: o += [box((0.14, 0.12, 1.0), (x, y, 0.05), S.stela, 0.02), box((0.52, 0.11, 0.14), (x, y, 0.62), S.stela, 0.02)]
        else: o.append(box((0.52, 0.14, rnd.uniform(0.6, 0.85)), (x, y, 0.05), (S.stela, M.rock)[i % 2], 0.05, turn=rnd.uniform(-10, 10), tilt=(rnd.uniform(-5, 5), rnd.uniform(-4, 4)), taper=0.88))
    o += place(shell(2.1, 1.9, 2.0, S.travertine, [hole(0, 0.05, 0.75, 1.35, "door")], trim=S.marble, top=False, seed=53) + gabled(2.1, 1.9, 2.0, 0.85, S.travertine, 0.12, 0.12, S.greytile, None, 54, 0.12, S.greyridge, step=0), (2.7, 1.3, 0.1)) + small_tree(-3.2, 2.5, 4.3, 0.1, 55, S.darkleaf)
    for (x0, y0), (x1, y1) in (((-4.2, -3.05), (-0.9, -3.05)), ((0.9, -3.05), (4.2, -3.05)), ((4.2, -3.05), (4.2, 3.0)), ((-4.2, 3.0), (-4.2, -3.05))): long = math.hypot(x1 - x0, y1 - y0); o += place([lumps(box((long + 0.25, 0.28, 0.72), (0, 0, 0), S.rubble, 0.04), 0.03, 0.4, 56)], ((x0 + x1) / 2, (y0 + y1) / 2, 0), math.degrees(math.atan2(y1 - y0, x1 - x0)))
    return o + person(0.2, -2.3, 20, M.dark, z=0.12)


@model("touch/shrine")
def shrine():
    """Round house of columns for a guardian, offerings at its steps"""
    o = [lathe([(2.2, -0.4), (2.2, 0.16), (1.95, 0.18), (1.95, 0.38), (1.7, 0.40), (1.7, 0.60), (0, 0.62)], S.travertine, L(44, 16, 8), "steps", smooth=False)]
    o += posts([(math.cos(math.radians(22.5 + 45 * i)) * 1.32, math.sin(math.radians(22.5 + 45 * i)) * 1.32) for i in range(8 if L.fine else 5)], 1.75, 0.13, S.shaft, 0.6, "corinthian", L(24, 7, 4))
    o += [lathe([(1.50, 2.35), (1.52, 2.62), (1.62, 2.66), (1.62, 2.74)], S.marble, L(44, 16, 8), "ring", smooth=False), lathe([(1.68, 2.72), (1.30, 3.05), (0.60, 3.42), (0, 3.56)], S.tile, L(44, 16, 8), "roof"), lathe([(0.16, 3.5), (0.22, 3.66), (0, 3.95)], S.gold, L(14, 7, 4), "top")]
    return o + statue(0, 0.1, 0.6, 1.15, S.gold, 0.5) + [lathe([(0.20, 0.0), (0.14, 0.6), (0.26, 0.7), (0, 0.66)], S.marble, L(16, 8, 4), "altar", (0, -2.0, 0)), lathe([(0.12, 0.66), (0.08, 0.78), (0, 1.0)], M.fire, L(10, 6, 4), "fire", (0, -2.0, 0))]


@model("touch/palms")
def palms():
    """Grove around a pool"""
    ground = lathe([(6.6, -0.2), (6.3, 0.06), (0, 0.10)], S.gravel, L(48, 20, 10), "ground", oval=0.95)
    o = [paint(ground, lambda p, n: (1 + 0.14 * speckle(p, 1.3, 61)) * (0.80 if math.hypot(p.x, p.y) < 3.2 else 1))] + [lumps(lathe([(2.2, 0.06), (2.1, 0.26), (1.85, 0.22)], S.rubble, L(36, 15, 8), "rim", oval=0.8), 0.06, 0.4, 62), lathe([(1.98, 0.16), (0, 0.16)], S.water, L(36, 15, 8), "water", oval=0.8)]
    rnd = random.Random(63)
    for i in range(L(10, 10, 8)):
        a = 2 * math.pi * i / 10 + rnd.uniform(-0.2, 0.2); r = rnd.uniform(3.0, 5.2)
        o += palm(math.cos(a) * r, math.sin(a) * r * 0.95, rnd.uniform(4.6, 6.8), 64 + i, 0.05)
    if L.fine: o += slight([lumps(lathe([(0.5, 0.05), (0.42, 0.35), (0, 0.6)], S.darkleaf, L(14, 7, 4), "bush", (math.cos(a) * 2.7, math.sin(a) * 2.3, 0)), 0.1, 0.3, 75 + i) for i, a in enumerate((0.4, 1.9, 2.8, 4.4))])
    return o + jar(1.9, -2.1, 0.6) + person(1.2, -2.5, 20, M.linen)


@model("touch/stage")
def stage():
    """Theatre: a half circle of seats rising from the round floor of the dancers, the stage house in front of it"""
    o = []
    rows = L(7, 5, 3)
    n = L(40, 18, 9)
    for k in range(rows):
        r, rr, z = 3.1 + 2.9 * k / rows, 3.1 + 2.9 * (k + 1) / rows, 2.1 * (k + 1) / rows
        ring = lambda q, zz: [Vector((math.cos(math.radians(-8 + 196 * i / n)) * q, math.sin(math.radians(-8 + 196 * i / n)) * q, zz)) for i in range(n + 1)]
        g = grid([ring(r, z - 2.1 / rows - 0.05), ring(r, z), ring(rr + 0.02, z)] + ([ring(rr + 0.02, -0.4)] if k == rows - 1 else []), S.travertine, "seats", smooth=False)
        o.append(paint(g, lambda p, q: 1 + 0.10 * speckle(p, 1.0, 81)))
    for s in (1, -1):
        a = math.radians(-8 if s > 0 else 188)
        prof = [Vector((math.cos(a) * 3.1, math.sin(a) * 3.1, -0.3))] + [Vector((math.cos(a) * q, math.sin(a) * q, z)) for k in range(rows) for q, z in ((3.1 + 2.9 * k / rows, 2.1 * (k + 1) / rows), (3.1 + 2.9 * (k + 1) / rows, 2.1 * (k + 1) / rows))] + [Vector((math.cos(a) * 6.0, math.sin(a) * 6.0, -0.3))]
        o.append(face(prof if s < 0 else prof[::-1], S.travertine))
    o += [lathe([(3.1, 0.03), (0, 0.06)], S.slab, L(44, 18, 9), "floor")]
    if L.fine: o += slight([box((0.5, 2.9, 0.10), (math.cos(math.radians(q)) * 4.55, math.sin(math.radians(q)) * 4.55, 1.02), S.marble, turn=q - 90, tilt=(math.degrees(math.atan2(2.1, 2.9)), 0)) for q in (45, 90, 135)])
    o += [box((6.8, 1.5, 1.0), (0, -2.5, -0.2), S.travertine, 0.03), box((6.8, 0.5, 2.6), (0, -3.35, 0), S.rose)] + posts(line((-3.0, -2.75), (3.0, -2.75), 8 if L.fine else 4), 1.7, 0.11, S.shaft, 0.8, "corinthian", L(20, 6, 4)) + [box((6.9, 0.75, 0.26), (0, -2.95, 2.5), S.marble, 0.03)]
    return place(o, (-1.2, -2.0, 0)) + person(-1.2, -4.3, 180, S.red, z=0.8) + person(-0.4, -1.2, 200, M.linen)


@model("touch/watchtower")
def watchtower():
    """Round tower of field stones, a gallery of wood under a cone of tiles"""
    n = L(40, 14, 8)
    body = lathe([(1.45, -0.8), (1.42, 0), (1.15, 6.6), (1.15, 6.8)], S.rubble, n, "tower", smooth=True); paint(body, dirty(6.6, 91, 0.8, 0.25))
    o = [body, lathe([(1.15, 6.5), (1.62, 6.9), (1.62, 7.05), (0, 7.05)], M.oak, n, "floor", smooth=False)] + [lathe([(1.58, 7.0), (1.58, 7.75), (1.50, 7.75), (1.50, 7.1)], M.oak, n, "rail", smooth=False)]
    o += [pole((math.cos(a) * 1.5, math.sin(a) * 1.5, 7.0), (math.cos(a) * 1.5, math.sin(a) * 1.5, 8.5), 0.08, M.oak, sides=L(8, 4, 3)) for a in [2 * math.pi * i / 6 + 0.3 for i in range(6)]]
    roof = lathe([(2.0, 8.35), (1.98, 8.50), (1.0, 9.35), (0.10, 10.2), (0, 10.25)], S.tile, n, "roof"); o.append(paint(roof, lambda p, m: 1 + 0.16 * speckle(p, 0.7, 92)))
    o += [box((0.72, 0.3, 1.35), (0, -1.30, 0), M.dark)] + ([box((0.95, 0.34, 0.16), (0, -1.33, 1.35), S.travertine)] + slight([box((0.20, 0.22, 0.55), (math.sin(a) * 1.28, -math.cos(a) * 1.28, z), M.dark, turn=math.degrees(a)) for a, z in ((0, 3.2), (0.9, 4.6), (-0.9, 2.5), (0, 5.4))]) if L.fine else [])
    return o + banner(0.55, 0, 10.9, 0.9, 0.5, M.cloth) + [pole((0, 0, 10.1), (0, 0, 11.0), 0.04, M.oak, sides=3)]


@model("touch/column")
def column():
    """Column of victory: a band of carving winds up its shaft, a ruler in bronze at its top"""
    o = [paint(box((7.0, 7.0, 1.1), (0, 0, -1.0), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 1.2, 101)), box((2.7, 2.7, 0.35), (0, 0, 0.1), S.marble, 0.04), box((2.2, 2.2, 1.35), (0, 0, 0.45), S.marble, 0.05), box((2.45, 2.45, 0.2), (0, 0, 1.75), S.marble, 0.05)]
    n = L(40, 14, 7)
    o += [lathe([(1.02, 1.95), (1.02, 2.15), (0.84, 2.3), (0.74, 8.3), (0.98, 8.5), (1.05, 8.75), (0.5, 8.75), (0.48, 9.15), (0, 9.15)], S.marble, n, "shaft"), box((1.95, 1.95, 0.22), (0, 0, 8.72), S.marble, 0.04)]
    turns = 6
    m = L(120, 54, 18)
    rows = [[Vector((math.cos(2 * math.pi * turns * i / m) * (0.872 - 0.10 * i / m), math.sin(2 * math.pi * turns * i / m) * (0.872 - 0.10 * i / m), 2.45 + 5.7 * i / m + q)) for q in (0.0, 0.14)] for i in range(m + 1)]
    if L.fine:
        g = grid(rows, S.travertine, "band"); modify(g, "SOLIDIFY", thickness=0.05, offset=0) if L.high else None; settle(g) if L.high else None; o += slight([g])
    o += statue(0, 0, 9.1, 1.55, M.bronze, 0.25, S.marble)
    for a in (1, -1):
        for b in (1, -1): o += [box((0.34, 0.34, 0.75), (a * 2.9, b * 2.9, 0.1), S.marble, 0.03), lathe([(0.20, 0.85), (0.26, 1.05), (0, 1.25)], M.bronze, L(14, 7, 4), "urn", (a * 2.9, b * 2.9, 0))]
    return o + person(1.9, -2.6, 20, M.linen, z=0.1) + person(-1.7, -2.8, 330, S.red, z=0.1)


def triumph(w=8.6, d=3.0, h=5.6):
    """Arch with three ways through, columns before its piers, an attic with letters, a chariot"""
    body = box((w, d, h), (0, 0, 0), S.marble)
    if L.fine:
        for x, ww, zz in ((0, 2.5, 2.35), (-3.0, 1.25, 1.55), (3.0, 1.25, 1.55)):
            bow = move(lathe([(0, -d), (ww / 2, -d), (ww / 2, d), (0, d)], S.travertine, L(28, 12, 6), "bow"), (x, 0, zz), tilt=(90, 0))
            carve(body, box((ww, d * 2, zz + 0.3), (x, 0, -0.3), S.travertine), bow)
    o = [paint(body, lambda p, n: 1 + 0.08 * speckle(p, 1.0, 111))]
    if not L.fine: o += [box((ww, d + 0.06, zz), (x, 0, 0), M.dark) for x, ww, zz in ((0, 2.3, 3.2), (-3.0, 1.2, 2.0), (3.0, 1.2, 2.0))]
    o += [box((w + 0.34, d + 0.34, 0.26), (0, 0, h * 0.70), S.marble, 0.04), box((w + 0.26, d + 0.26, 0.20), (0, 0, h), S.marble, 0.04), box((w + 0.10, d + 0.10, 0.34), (0, 0, 0), S.travertine, 0.04)]
    for s in ((-1, 1) if L.fine else ()):
        for x in (-3.95, -2.0, 2.0, 3.95): o += [box((0.52, 0.52, 0.75), (x, s * (d / 2 + 0.25), 0), S.travertine, 0.03)] + posts([(x, s * (d / 2 + 0.25))], h * 0.70 - 0.75, 0.17, S.rose if s < 0 else S.shaft, 0.75, "corinthian", L(24, 7, 4)) + figure(x, s * (d / 2 + 0.22), h * 0.70 + 0.26, 0.95, S.marble)
        if s < 0: o += slight([box((0.10, 0.05, 0.16 if i % 3 else 0.20), ((i - 9.5) * 0.17, s * (d / 2 + 0.02), h * 0.83), M.bronze) for i in range(20)])
    if L.fine: o += [box((1.1, 0.8, 0.35), (0, 0, h + 0.2), M.bronze, 0.05)] + figure(0, 0.2, h + 0.5, 1.0, M.bronze) + [q for x in (-0.75, -0.25, 0.25, 0.75) for q in [lathe([(0.0, 0), (0.17, 0.2), (0.16, 0.75), (0, 0.95)], M.bronze, L(12, 6, 4), "horse", (x, -0.95, h + 0.25)), pole((x, -1.05, h + 0.95), (x, -1.4, h + 1.35), 0.10, M.bronze, sides=L(8, 4, 3))]]
    return o


@model("touch/arch")
def arch(): return [paint(box((10.8, 7.0, 1.06), (0, 0, -1.0), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 1.3, 112))] + triumph() + person(1.4, -2.8, 20, M.linen) + person(-2.2, -3.0, 330, S.red)


@model("touch/colonnade")
def colonnade():
    """Street of columns along its length, statues on brackets, paving worn by wheels"""
    o = [paint(box((4.7, 18.3, 1.05), (0, 0, -1.0), S.slab), lambda p, n: (1 + 0.10 * speckle(p, 1.3, 121)) * (0.90 if abs(abs(p.x) - 0.7) < 0.3 else 1))]
    n = 10 if L.fine else 5
    for s in (1, -1):
        o += [box((0.75, 18.2, 0.28), (s * 1.95, 0, 0.0), S.travertine, 0.03), box((0.52, 18.0, 0.30), (s * 1.95, 0, 3.2), S.marble, 0.03), box((0.68, 18.1, 0.14), (s * 1.95, 0, 3.5), S.marble)]
        o += posts([(s * 1.95, -8.6 + 17.2 * i / (n - 1)) for i in range(n)], 2.92, 0.21, S.shaft, 0.28, "corinthian", L(28, 8, 4))
        if L.fine: o += [q for i in (2, 5, 8) for q in figure(s * 1.62, -8.6 + 17.2 * i / (n - 1), 1.75, 0.55, M.bronze)]
    return o + person(0.3, -5.2, 20, M.linen) + person(-0.6, 1.2, 200, S.red) + person(0.5, 4.3, 160, S.blue)


def obelisk_(x, y, h, z=0.0, granite=None):
    granite = granite or S.pinkgranite
    w = h * 0.105
    o = [box((w * 1.9, w * 1.9, 0.35), (x, y, z), S.travertine, 0.04), box((w * 1.45, w * 1.45, 0.55), (x, y, z + 0.35), granite, 0.03), box((w, w, h * 0.90 - 0.9), (x, y, z + 0.9), granite, 0.02, taper=0.66), box((w * 0.66, w * 0.66, h * 0.085), (x, y, z + h * 0.90), S.gold, taper=0.02)]
    if L.fine: o += slight([box((w * 0.34 * (1 - 0.34 * q), 0.03, h * 0.035), (x + w * 0.10 * (k % 2 * 2 - 1), y - w / 2 * (1 - 0.34 * q) - 0.005, z + 0.9 + (h * 0.90 - 0.9) * q), M.dark if k % 3 else S.gold, turn=0) for k in range(L(16, 9, 0)) for q in [(k + 0.7) / L(17, 10, 1)]])
    return o


@model("touch/obelisk")
def obelisk(): return [paint(box((3.0, 3.0, 1.12), (0, 0, -1.0), S.slab), lambda p, n: 1 + 0.1 * speckle(p, 1.0, 131))] + obelisk_(0, 0, 11.4)


def sphinx(x, y, turn=0.0, z=0.0):
    return place([box((0.62, 1.5, 0.28), (0, 0, 0), S.sandstone, 0.03), move(lathe([(0.0, -0.62), (0.25, -0.5), (0.26, 0.2), (0, 0.6)], S.sandstone, L(14, 7, 4), "body"), (0, 0.05, 0.50), tilt=(90, 0))] + ([lathe([(0.20, 0.55), (0.22, 0.80), (0.14, 1.06), (0, 1.12)], S.sandstone, L(12, 6, 4), "head", (0, -0.42, 0)), pole((0.15, -0.4, 0.36), (0.15, -0.85, 0.36), 0.07, S.sandstone, sides=L(8, 4, 3)), pole((-0.15, -0.4, 0.36), (-0.15, -0.85, 0.36), 0.07, S.sandstone, sides=L(8, 4, 3))] if L.fine else []), (x, y, z), turn)


@model("touch/obelisks")
def obelisks():
    """Gate of a temple with two obelisks and an avenue of sphinxes"""
    o = [paint(box((10.8, 15.2, 1.05), (0, 0, -1.0), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 1.4, 141))]
    for s in (1, -1):
        o += [paint(box((3.9, 1.9, 5.6), (s * 3.15, 6.2, 0), S.sandstone, 0.03, taper=0.84), lambda p, n: 1 + 0.08 * speckle(p, 1.2, 142)), box((3.55, 1.95, 0.30), (s * 3.15, 6.2, 5.55), S.white, 0.05)]
        if L.fine: o += slight([box((0.55, 0.06, 1.7), (s * 3.15 + q * 0.85, 5.19 + 0.02, 1.6), (S.red, S.blue, S.ochre)[q + 1]) for q in (-1, 0, 1)] + [box((3.3, 0.06, 0.16), (s * 3.15, 5.36, 4.1), S.blue)]) + [pole((s * 1.6 + s * q * 2.9, 5.05, 0), (s * 1.6 + s * q * 2.9, 5.15, 7.4), 0.10, M.painted, 0.06, sides=L(8, 4, 3)) for q in (0, 1)] + [q_ for q in (0, 1) for q_ in banner(s * 1.6 + s * q * 2.9 + 0.38, 5.1, 7.3, 0.7, 1.7, (M.cloth, M.cloth2)[q])]
        o += obelisk_(s * 2.3, 2.9, 6.4)
        k = L(6, 5, 3)
        for i in range(k): o += sphinx(s * 2.3, -6.6 + 8.0 * i / (k - 1), -s * 90)
    o += [box((2.5, 1.6, 0.9), (0, 6.2, 3.3), S.sandstone, 0.03), box((2.6, 1.7, 0.2), (0, 6.2, 4.2), S.white), box((2.4, 0.3, 3.3), (0, 6.6, 0), M.dark)] + [box((2.0, 15.0, 0.03), (0, 0, 0.045), S.sandstone)]
    return o + person(0.3, -4.6, 20, M.linen) + person(-0.5, 0.8, 200, M.linen)


@model("touch/stelae")
def stelae():
    """Field of great stones set up for kings, one of them fallen"""
    g = lathe([(5.0, -0.2), (4.8, 0.10), (0, 0.14)], M.turf, L(48, 20, 10), "ground", oval=0.64)
    o = [paint(g, lambda p, n: 1 + 0.18 * speckle(p, 1.0, 151))]
    for i, (x, y, h, f) in enumerate(((0.3, 0.9, 12.6, 9), (-2.4, 0.4, 8.6, 6), (2.9, 0.2, 7.4, 5), (-3.9, -0.9, 3.8, 0), (1.6, -1.4, 3.2, 0), (4.0, -0.9, 2.6, 0))):
        if f: o += [lumps(box((h * 0.22, h * 0.17, 0.35), (x, y, 0), S.basalt, 0.05), 0.02, 0.5, i)] + aksum.stela(x, y, h, f, 152 + i, 0.3)
        else: o.append(lumps(box((h * 0.17, h * 0.11, h), (x, y, -0.1), S.stela, 0.08, taper=0.70), 0.04, 0.5, 160 + i))
    fallen = place(aksum.stela(0, 0, 5.2, 4, 165), (0, 0, 0))
    for t in fallen: move(t, (-3.4, -2.1, 0.32), 0, tilt=(0, 88))
    return o + fallen + person(0.2, -1.9, 20, M.linen)


@model("touch/stupa")
def stupa():
    """Dome over a relic, its railing and one gate, parasols"""
    return place(sanchi.stupa(), (0, 0.4, 0), 0, 0.86)


@model("touch/spired-stupa")
def spired_stupa():
    """Slender bell in white and gold with a spire of rings, small ones at the corners"""
    def bell(r, h, gold=True):
        n = L(44, 16, 8)
        return [lathe([(r, 0), (r, h * 0.05), (r * 0.90, h * 0.055), (r * 0.90, h * 0.10), (r * 0.78, h * 0.105), (r * 0.74, h * 0.20), (r * 0.60, h * 0.34), (r * 0.36, h * 0.42), (r * 0.30, h * 0.46)] if L.fine else [(r, 0), (r * 0.9, h * 0.1), (r * 0.72, h * 0.22), (r * 0.3, h * 0.46)], S.whitelime, n, "bell"), lathe([(r * 0.34, h * 0.455), (r * 0.34, h * 0.50), (r * 0.26, h * 0.505)] + [(r * 0.26 * (1 - 0.78 * k / L(12, 6, 2)) + (0.02 if k % 2 else 0), h * (0.52 + 0.36 * k / L(12, 6, 2))) for k in range(L(12, 6, 2) + 1)] + [(r * 0.09, h * 0.91), (0, h)], S.gold, L(28, 11, 6), "spire")]
    o = [box((11.2, 9.1, 1.5), (0, 0, -1.0), S.whitelime, 0.04), box((9.4, 7.6, 0.45), (0, 0.2, 0.5), S.whitelime, 0.04)] + sanchi.railing([(-5.4, -4.35), (-1.0, -4.35)], 0.5, 0.6, S.whitelime, 1.0) + sanchi.railing([(1.0, -4.35), (5.4, -4.35)], 0.5, 0.6, S.whitelime, 1.0)
    o += flight(1.8, 0.5, 3, -4.5, 0.25, S.whitelime) + place(bell(3.2, 9.9), (0, 0.5, 0.95))
    for a in (1, -1):
        for b in (1, -1): o += place(bell(0.85, 3.3), (a * 3.85, b * 2.9 + 0.3, 0.95))
    return o + [box((1.0, 0.5, 1.3), (0, -2.75, 0.95), S.gold, 0.03)] + figure(0, -3.0, 1.1, 0.95, S.gold) + person(0.9, -3.7, 20, S.ochre, z=0.5) + person(-1.2, -3.8, 330, S.ochre, z=0.5)


@model("touch/gate-tower")
def gate_tower():
    """Tower over a temple's gate, storey over storey crowded with figures, the tank and hall behind it"""
    o = [paint(box((10.0, 13.6, 1.1), (0, 0, -1.0), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 1.3, 171))]
    w, d, z = 5.6, 3.4, 2.6
    t = shell(w, d, 2.6, S.sandstone, [hole(0, 0.05, 1.3, 2.1, "door")], [hole(0, 0.05, 1.3, 2.1, "door")], trim=S.sandstone, seed=172)
    tiers = 6
    colors = (S.blue, S.ochre, S.red, S.green, S.white, S.red)
    for k in range(tiers if L.fine else 3):
        q = k / (tiers if L.fine else 3)
        ww, dd, hh = w * (1 - 0.56 * q), d * (1 - 0.52 * q), (1.05 if L.fine else 2.1) * (1 - 0.16 * q)
        t += [box((ww, dd, hh), (0, 0, z), (S.rose, S.cream)[k % 2], 0.02, taper=0.93), box((ww + 0.24, dd + 0.24, 0.16), (0, 0, z + hh - 0.10), S.sandstone, 0.03)]
        if L.fine:
            n = max(3, 7 - k)
            for s in (-1, 1): t += [f for i in range(n) if s < 0 or L.high or i % 2 == 0 for f in figure((i - (n - 1) / 2) * ww / n, s * (dd / 2 + 0.02), z + 0.04, hh * 0.80, colors[(i + k) % 6])]
            t += [box((0.44, 0.06, hh * 0.62), (0, -dd / 2 - 0.10, z + 0.05), M.dark)]
        z += hh
    t += place(sanchi.vault(1.9, 1.35, z - 0.05, 1.35, 0.10, 0.28, S.gold, S.red, S.red, 173, 0.12), (0, 0, 0))
    o += place(t, (0, -4.4, 0.1)) + pool(-2.6, 0.6, 2.9, 3.6, 0.08, S.sandstone)
    h = [box((3.6, 5.4, 0.5), (0, 0, 0), S.sandstone, 0.03)] + posts([(a * 1.5, -2.3 + 1.53 * i) for a in (1, -1) for i in range(4 if L.fine else 2)], 1.9, 0.16, S.sandstone, 0.5, sides=L(12, 6, 4)) + [box((2.2, 2.6, 1.9), (0, 1.0, 0.5), S.sandstone), box((3.9, 5.7, 0.26), (0, 0, 2.4), S.sandstone, 0.03)] + [box((2.2 - 0.5 * i, 2.2 - 0.5 * i, 0.55), (0, 1.1, 2.66 + 0.55 * i), (S.rose, S.cream, S.red)[i], 0.03) for i in range(3)] + figure(0, 1.1, 4.3, 0.7, S.gold)
    return o + place(h, (1.9, 2.6, 0.1)) + person(0.4, -6.4, 20, S.ochre) + person(-1.3, -1.9, 330, S.red)


@model("touch/drum-tower")
def drum_tower():
    """Gate of brick with a hall of lacquer under two roofs, the great drum in it"""
    o = [paint(box((6.6, 4.6, 3.3), (0, 0, 0), S.greybrick, taper=0.94), lambda p, n: 1 + 0.10 * speckle(p, 1.2, 181)), box((1.5, 4.8, 2.1), (0, 0, 0), M.dark)] + ([move(lathe([(0, -2.38), (0.75, -2.38), (0.75, 2.38), (0, 2.38)], M.dark, L(24, 10, 6), "way"), (0, 0, 1.6), tilt=(90, 0))] if L.fine else [])
    o += [box((6.3, 4.4, 0.16), (0, 0, 3.28), S.slab)] + battlements(6.1, 3.42, S.greybrick, 8, (0.42, 0.22, 0.42), -2.05) + battlements(6.1, 3.42, S.greybrick, 8, (0.42, 0.22, 0.42), 2.05)
    o += framed(4.6, 2.7, 1.9, 5, (2,), S.lime, 182, 3.42, False) + brackets(4.6, 2.7, 5.3, 11) + swept(4.6, 2.7, 5.3, 0.9, 0.85, 3.9, 0.28, seed=183) + framed(3.7, 1.9, 1.0, 5, (), S.lime, 184, 5.9, False, sill=0.2) + swept(3.7, 1.9, 6.85, 1.35, 0.85, 2.2, 0.36, seed=185)
    return o + banner(-1.9, -2.42, 3.1, 0.8, 1.6) + banner(1.9, -2.42, 3.1, 0.8, 1.6)


@model("touch/pagoda")
def pagoda():
    """Seven storeys, each a little smaller, bells at the corners of its roofs"""
    o = [lathe([(2.95, -0.4), (2.95, 0.5), (2.7, 0.52), (0, 0.55)], S.slab, 8, "base", smooth=False)]
    z, r = 0.55, 1.95
    for k in range(7 if L.fine else 4):
        h = (1.42 if L.fine else 2.6) * (1 - 0.055 * k)
        o += [lathe([(r, z), (r, z + h)], S.lime if k else S.white, 8, "wall", smooth=False), lathe([(r * 0.99, z + h - 0.18), (r * 1.14, z + h - 0.06), (r * 1.46, z + h + 0.02), (r * 1.47, z + h + 0.08), (r * 1.14, z + h + 0.30), (r * 0.90, z + h + 0.44)], S.greytile, 8, "roof", smooth=False)]
        if L.fine:
            a = r * math.cos(math.pi / 8)
            for t in range(8):
                b = math.radians(45 * t + 22.5 + 0)
                o += slight([box((0.46, 0.07, h * 0.55), (math.sin(b) * (a + 0.01), -math.cos(b) * (a + 0.01), z + 0.14), (M.dark, S.lattice)[t % 2], turn=math.degrees(b)), pole((math.cos(b + math.pi / 8) * r, math.sin(b + math.pi / 8) * r, z), (math.cos(b + math.pi / 8) * r, math.sin(b + math.pi / 8) * r, z + h), 0.07, S.lacquer, sides=L(8, 4, 3), cap=False)])
                o.append(pole((math.cos(b + math.pi / 8) * r * 1.0, math.sin(b + math.pi / 8) * r * 1.0, z + h + 0.36), (math.cos(b + math.pi / 8) * r * 1.56, math.sin(b + math.pi / 8) * r * 1.56, z + h + 0.20), 0.05, S.greyridge, sides=L(8, 3, 3)))
        z += h + 0.10; r *= 0.905
    return o + [lathe([(r * 1.35, z + 0.15), (r * 0.6, z + 0.75), (r * 0.14, z + 1.1), (r * 0.30, z + 1.25), (r * 0.10, z + 1.5), (r * 0.20, z + 1.75), (0, z + 2.5)], S.gold, L(24, 9, 5), "spire")] + flight(1.3, 0.5, 2, -2.75, 0.28, S.slab) + person(1.6, -2.6, 20, S.ochre, z=0.5)


@model("touch/marae")
def marae_ground():
    """Terrace of stones with the tower of the oracle, figures, a stand for offerings"""
    o = [lumps(paint(box((7.7, 6.9, 1.7), (0, 0, -1.0), S.lava, 0.08, taper=0.97), dirty(0.7, 191, 0.4, 0.2)), 0.04, 0.5, 191), box((7.0, 6.2, 0.06), (0, 0, 0.68), S.coral)] + flight(1.6, 0.7, 3, -3.3, 0.3, S.lava)
    t = marae.oracle_tower(-1.7, 1.3, 0, 6.4)
    for i, x in enumerate((-2.4, -0.8, 0.8, 2.4)): t += marae.tiki(x, -1.2, 1.9 + 0.3 * (i % 2), 0, 0, S.redcarving, i)
    t += place([lumps(box((2.5, 0.9, 0.6), (0, 0, 0), S.lava, 0.08), 0.04, 0.4, 192)] + [q for i in range(3) for q in marae.moai((i - 1) * 0.85, 0, 1.9 + 0.2 * (i == 1), 0.6, i == 1, 0, 193 + i)], (1.8, 2.2, 0))
    return o + place(t, (0, 0, 0.73)) + person(0.5, -2.5, 20, S.tapa, z=0.73)


@model("touch/mound")
def mound():
    """Mound of earth with the house of the chief on it, a palisade at its foot, steps of logs"""
    o = [paint(box((12.0, 10.6, 3.6), (0, 0.6, -0.8), M.turf, 0.12, taper=0.62), lambda p, n: 1 + 0.18 * speckle(p, 1.2, 201)), paint(box((7.1, 6.2, 0.07), (0, 0.6, 2.78), M.earth), lambda p, n: 1 + 0.15 * speckle(p, 1.2, 202))]
    o += flight(1.8, 2.8, 9, -2.45, 0.38, M.bark) + place(ganondagan.longhouse(5.4, 3.1, 3.3, 203, clan=S.wampum), (0, 1.0, 2.82))
    n = L(54, 32, 12)
    rnd = random.Random(204)
    for i in range(n):
        a = math.radians(-62 + 304 * i / (n - 1)); x, y = math.cos(a) * 6.55, math.sin(a) * 6.2
        h = rnd.uniform(1.5, 1.9); s = pole((x, y, -0.3), (x, y, h), 0.15, M.oak, 0.09, sides=L(8, 4, 3)); tone = rnd.uniform(0.76, 1.14); o.append(paint(s, lambda p, q, t=tone: t))
    return o + person(0.5, -6.0, 20, S.blue) + person(-1.9, -1.2, 330, M.linen, z=2.8)


@model("touch/step-pyramid")
def step_pyramid():
    """Nine steps of stone, a stair up each side that is seen, the house of the god with a comb on its roof"""
    o = []
    w, h, n = 13.0, 5.4, L(9, 9, 4)
    for i in range(n):
        q = i / n
        ww = w * (1 - 0.66 * q)
        o += [box((ww, ww, h / n + (1.0 if i == 0 else 0.02)), (0, 0, h * q - (1.0 if i == 0 else 0)), S.stuccowhite if i % 2 else S.travertine, 0.05, taper=0.965)]
    top = w * 0.34 + 0.2
    for a in (0, 90, 270): o += place(teotihuacan.stairs(2.1, -top / 2 - 0.35, h, 4.3, L(18, 10, 4)), (0, 0, 0), a) if a == 0 or L.fine else []
    t = [box((3.4, 2.8, 0.25), (0, 0, 0), S.stuccowhite), box((2.9, 2.2, 1.35), (0, 0.1, 0.25), S.stuccowhite, 0.03)] + [box((0.5, 0.12, 0.95), (x, -1.03, 0.25), M.dark) for x in (-0.85, 0, 0.85)] + [box((3.1, 2.4, 0.18), (0, 0.1, 1.55), S.teored, 0.02), box((2.6, 1.9, 0.5), (0, 0.15, 1.7), S.stuccowhite, 0.03, taper=0.86)] + place(teotihuacan.merlons(2.2, 2.15, S.teored, 4, 0, (0.5, 0.2, 0.6)), (0, 0.15, 0))
    o += place(t, (0, 0, h))
    for s in (1, -1): o += teotihuacan.serpent(s * 1.25, -6.75, 0.45, 0.42)
    return o + person(0.5, -6.9, 20, S.jade) + person(-0.7, -7.0, 330, M.linen)


@model("touch/ziggurat")
def ziggurat():
    """Temple mountain of brick: three steps with niches, a triple stair, the blue shrine"""
    o = []
    for i, (w, d, h, z) in enumerate(((13.6, 11.2, 2.9, 0), (10.0, 7.9, 2.0, 2.9), (6.6, 5.2, 1.3, 4.9))):
        m = (S.mud, S.brown, S.mud)[i]
        o += [paint(box((w, d, h + (1 if i == 0 else 0)), (0.6, 2.3, z - (1 if i == 0 else 0)), m, 0.03, taper=0.955), dirty(h, 211 + i, 0.6, 0.2)), box((w * 0.958, d * 0.958, 0.14), (0.6, 2.3, z + h - 0.12), S.cream)]
        if L.fine:
            k = round(w / 1.15)
            o += slight([box((0.42, 0.20, h * 0.94), (0.6 + ((j + 0.5) / k - 0.5) * w * 0.96, 2.3 - d / 2 + 0.02, z), m, tilt=(-math.degrees(math.atan2(d * 0.0225, h)), 0)) for j in range(k) if abs(((j + 0.5) / k - 0.5) * w) > (1.2 if i < 2 else 0.8)])
            k2 = round(d / 1.3)
            o += slight([box((0.20, 0.42, h * 0.94), (0.6 + s * (w / 2 - 0.06), 2.3 + ((j + 0.5) / k2 - 0.5) * d * 0.96, z), m) for j in range(k2) for s in (1, -1)])
    o += place(flight(1.9, 4.9, L(16, 11, 4), 2.3 - 7.9 / 2, 0.42, S.cream), (0.6, 0, 0))
    for s in (1, -1): o += place(stair(0, 0, 1.3, 2.9, 4.4, L(12, 8, 3), 0, S.cream), (0.6 - s * 5.9, 2.3 - 5.6 - 0.62, 0), 0 if s > 0 else 180)
    o += place(shell(3.3, 2.6, 1.55, S.turquoise, [hole(0, 0.05, 0.9, 1.2, "door")], trim=S.gold, foot=False, seed=215) + [box((3.5, 2.8, 0.16), (0, 0, 1.55), S.gold)] + battlements(3.3, 1.7, S.turquoise, 6, (0.34, 0.24, 0.36), -1.2), (0.6, 2.3, 6.2))
    return o + person(0.9, -6.3, 20, M.linen) + person(-0.6, -6.0, 330, S.red) + palm(-5.9, -3.4, 4.8, 216) + palm(6.6, -3.6, 4.3, 217)


@model("touch/bazaar")
def bazaar():
    """Street of shops under vaults, awnings, rugs over the walls"""
    o = [paint(box((11.8, 8.8, 1.05), (0, 1.0, -1.0), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 1.3, 221))]
    for y, turn in ((3.6, 0), (-0.9, 180)):
        k = shell(10.6, 2.1, 2.1, S.adobe, shop_holes(10.6, 6, 1.6), trim=M.oak, seed=222, top=True) + shops(10.6, -1.06, 6, 1.75)
        for i in range(6 if L.fine else 3):
            n = 6 if L.fine else 3
            k.append(lathe([(0.80, 2.1), (0.74, 2.34), (0.45, 2.60), (0, 2.72)], S.adobe, L(28, 11, 6), "dome", (((i + 0.5) / n - 0.5) * 10.6, 0.1, 0)))
        o += place(k, (0, y, 0.05), turn) if turn == 0 else place(k, (0, y, 0.05), 180)
    for x in (-3.6, 0.1, 3.7): o += slight([box((2.2, 2.3, 0.05), (x, 1.35, 2.15), (M.cloth, M.linen, M.cloth2)[int(x > -1) + int(x > 2)], tilt=(0, 3))])
    return o + [box((1.5, 0.9, 0.06), (-4.4, -3.0, 0.04), M.cloth), box((1.4, 0.8, 0.06), (-2.4, -3.0, 0.04), S.blue)] + jar(0.4, -2.9, 0.7) + jar(1.0, -2.7, 0.55) + person(-3.3, -2.9, 90, M.linen) + person(2.1, 1.3, 20, S.red) + person(-1.0, 1.2, 200, S.blue)


@model("touch/palace-court")
def palace_court():
    """Walled palace on an axis: gate, court, hall on a white terrace"""
    w, d = 13.2, 16.4
    o = [paint(box((w, d, 1.06), (0, -0.5, -1.0), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 1.5, 231))]
    def side_wall(x0, y0, x1, y1):
        long = math.hypot(x1 - x0, y1 - y0); turn = math.degrees(math.atan2(y1 - y0, x1 - x0))
        k = [paint(box((long, 0.42, 1.7), (0, 0, 0), S.red), dirty(1.7, 232, 0.5, 0.2)), box((long, 0.5, 0.3), (0, 0, 0), S.white)] + slope((-long / 2, -0.45, 1.68), (long / 2, -0.45, 1.68), (long / 2, 0, 2.02), (-long / 2, 0, 2.02), S.greytile, 233, 0.06, 0) + slope((long / 2, 0.45, 1.68), (-long / 2, 0.45, 1.68), (-long / 2, 0, 2.02), (long / 2, 0, 2.02), S.greytile, 234, 0.06, 0)
        return place(k, ((x0 + x1) / 2, (y0 + y1) / 2, 0), turn)
    x, y0, y1 = w / 2 - 0.35, -8.3, 7.3
    o += side_wall(-x, y0, -2.2, y0) + side_wall(2.2, y0, x, y0) + side_wall(x, y0, x, y1) + side_wall(-x, y1, -x, y0) + side_wall(x, y1, -x, y1)
    o += place([box((4.4, 2.3, 0.35), (0, 0, 0), S.white, 0.03)] + framed(3.6, 1.7, 1.9, 3, (1,), S.red, 235, 0.35, False) + swept(3.6, 1.7, 2.25, 1.15, 0.75, 2.4, 0.3, seed=236), (0, y0, 0))
    hall = [box((9.4, 5.4, 0.5), (0, 0, 0), S.white, 0.03), box((8.4, 4.6, 0.45), (0, 0, 0.5), S.white, 0.03)] + framed(6.8, 3.2, 2.0, 7, (2, 3, 4), S.red, 237, 0.95, False) + brackets(6.8, 3.2, 2.95, 15) + swept(6.8, 3.2, 2.95, 0.85, 1.0, 5.9, 0.3, seed=238) + framed(5.5, 2.1, 0.75, 7, (), S.red, 239, 3.55, False, sill=0.2) + swept(5.5, 2.1, 4.25, 1.7, 0.95, 3.6, 0.42, seed=240)
    hall += flight(2.0, 0.95, 4, -2.75, 0.28, S.white) + sanchi.railing([(-4.5, -2.55), (-1.1, -2.55)], 0.5, 0.5, S.white, 0.9) + sanchi.railing([(1.1, -2.55), (4.5, -2.55)], 0.5, 0.5, S.white, 0.9)
    o += place(hall, (0, 3.9, 0.06))
    for s in (1, -1): o += place(framed(4.6, 1.7, 1.5, 4, (1,), S.lime, 241 + s, 0.06, False) + swept(4.6, 1.7, 1.56, 0.95, 0.6, None, 0.24, seed=243), (s * 4.9, -3.2, 0), -s * 90)
    return o + [lathe([(0.30, 0.06), (0.22, 0.4), (0.42, 0.8), (0.40, 1.05), (0, 1.0)], M.bronze, L(18, 8, 4), "censer", (0, -2.4, 0))] + person(0.9, -3.6, 20, S.blue) + person(-1.0, -5.2, 330, S.red) + cypress(-2.3, -5.9, 2.6, 244) + cypress(2.3, -5.9, 2.6, 245)


@model("touch/circus")
def circus():
    """Track of sand around a spine with obelisk and turning posts, seats on both sides, gates for twelve chariots"""
    o = []
    rx, ry, n = 9.6, 4.0, L(72, 32, 16)
    def oval(k, z):
        a, out = rx - ry, []
        for i in range(n):
            t = 2 * math.pi * i / n; c, s = math.cos(t), math.sin(t)
            out.append(Vector(((a + ry - k) * (abs(c) ** 0.55) * math.copysign(1, c), (ry - k) * (abs(s) ** 0.75) * math.copysign(1, s), z)))
        return out
    steps = L(5, 4, 2)
    rows = [oval(0, -0.4), oval(0, 2.3)]
    for k in range(steps): rows += [oval(0.25 + 1.15 * k / steps, 2.2 - 1.9 * k / steps), oval(0.25 + 1.15 * (k + 1) / steps, 2.2 - 1.9 * k / steps)]
    rows += [oval(1.4, 0.05)]
    o += [paint(grid(rows, S.travertine, "seats", closed=True, smooth=False), lambda p, q: 1 + 0.10 * speckle(p, 1.2, 251)), paint(from_points(oval(1.4, 0.06), S.gravel), lambda p, q: 0.96 + 0.12 * speckle(p, 1.2, 252))]
    if L.fine:
        ring = oval(-0.01, 0)
        o += slight([box((0.55, 0.06, 1.25), (p.x, p.y, 0.15), M.dark, turn=math.degrees(math.atan2(q.y - r.y, q.x - r.x))) for r, p, q in zip(ring, ring[1:], ring[2:]) if (q - r).length > 0.4])
    o += [box((8.6, 0.75, 0.55), (0.2, 0, 0.05), S.marble, 0.05)] + place(obelisk_(0, 0, 3.6), (0.2, 0, 0.5)) + [q for s in (1, -1) for i in (-0.2, 0.2) for q in [lathe([(0.17, 0.5), (0.06, 1.5), (0, 1.7)], S.gold, L(12, 6, 4), "post", (0.2 + s * 3.95, i, 0))]] + [q for x in (-2.2, 2.4) for q in statue(x, 0, 0.55, 0.9, M.bronze, 0.3)]
    for i, (x, y, t) in enumerate(((-2.4, -1.55, 90), (1.3, -1.75, 90), (3.1, 1.6, -90))): o += place([box((0.42, 0.50, 0.40), (0, 0.5, 0.15), (M.cloth, S.green, S.blue)[i], 0.05)] + ([q for dx in (-0.16, 0.16) for q in [box((0.16, 0.62, 0.26), (dx, -0.35, 0.32), M.bark, 0.04)]] + person(0, 0.5, 0, (S.red, S.green, S.blue)[i], 0.9, 0.4) if L.fine else []), (x, y, 0.05), t)
    return o


@model("touch/church-round")
def church_round():
    """Round church of the highlands: a ring of posts, painted walls, three circles of thatch in one, a cross with ostrich eggs"""
    o = [lathe([(4.35, -0.4), (4.3, 0.30), (0, 0.34)], S.basalt, L(48, 20, 10), "step", smooth=False)]
    wall_ = lathe([(2.95, 0.3), (2.95, 2.6)], S.cream, L(48, 20, 10), "wall"); o.append(paint(wall_, dirty(2.6, 261, 0.5, 0.2)))
    if L.fine:
        for i in range(12):
            a = math.radians(30 * i)
            o += slight([box((0.72, 0.08, 1.15), (math.sin(a) * 2.95, -math.cos(a) * 2.95, 1.1), (S.red, S.ochre, S.blue, S.green)[i % 4] if i % 3 else M.dark, turn=30 * i)] + [box((0.84, 0.10, 0.10), (math.sin(a) * 2.95, -math.cos(a) * 2.95, 2.28), S.darkbeam, turn=30 * i)])
    o += [pole((math.cos(a) * 3.85, math.sin(a) * 3.85, 0.3), (math.cos(a) * 3.85, math.sin(a) * 3.85, 2.3), 0.10, S.darkbeam, sides=L(10, 5, 3), cap=False) for a in [2 * math.pi * (i + 0.5) / L(16, 14, 7) for i in range(L(16, 14, 7))]]
    o += thatch(9.3, 9.3, 2.15, 5.4, courses=3, thick=0.36, seed=262, sooty=False, belly=0.02)
    if L.fine: o += [pole((0, 0, 5.2), (0, 0, 6.5), 0.06, S.gold, sides=L(8, 4, 3)), box((0.62, 0.06, 0.12), (0, 0, 6.05), S.gold), box((0.12, 0.06, 0.75), (0, 0, 5.85), S.gold)] + [q for dx in (-0.34, 0, 0.34) for q in [lathe([(0, 0), (0.09, 0.10), (0, 0.22)], S.white, L(10, 6, 4), "egg", (dx, 0, 6.15 if dx else 6.62))]]
    return o + person(0.5, -4.5, 20, M.linen) + person(-1.0, -4.3, 330, M.linen) + aksum.euphorbia(3.7, 3.3, 3.0, 263)


@model("touch/clay-mosque")
def clay_mosque():
    """Great mosque of clay: three towers in the front, ribs that end in cones, sticks of palm standing out for the yearly plastering, ostrich eggs"""
    w, d = 12.6, 8.6
    wall_, o = S.brown, []
    o += [paint(box((w + 0.9, d + 1.1, 1.3), (0.3, 0, -1.0), wall_, 0.05), dirty(0.3, 271, 0.3, 0.2)), paint(box((w, d, 3.4), (0.3, 0.2, 0.2), wall_, 0.10, taper=0.975), dirty(3.4, 272, 0.6, 0.2)), box((w * 0.94, d * 0.92, 0.08), (0.3, 0.2, 3.56), S.floor)]
    y = -d / 2 + 0.2
    n = 15
    for i in range(n if L.fine else 7):
        m = n if L.fine else 7
        x = 0.3 + ((i + 0.5) / m - 0.5) * (w - 0.3)
        o += [paint(box((0.42, 0.42, 3.9), (x, y - 0.05, 0.2), wall_, 0.08, taper=0.8), dirty(4, 273, 0.6, 0.2)), lathe([(0.20, 4.0), (0.14, 4.35), (0, 4.75)], wall_, L(14, 6, 4), "cone", (x, y - 0.05, 0))]
    for s in ((1, -1) if L.fine else ()):
        for i in range(9): yy = 0.2 + ((i + 0.5) / 9 - 0.5) * (d - 0.4); o += [box((0.40, 0.40, 3.8), (0.3 + s * (w / 2 - 0.05), yy, 0.2), wall_, 0.08, taper=0.8), lathe([(0.19, 3.9), (0, 4.5)], wall_, L(12, 5, 3), "cone", (0.3 + s * (w / 2 - 0.05), yy, 0))]
    for x, h in ((-3.5, 5.4), (0.3, 6.1), (4.1, 5.4)):
        o += [paint(box((1.9, 1.5, h), (x, y - 0.15, 0.2), wall_, 0.10, taper=0.72), dirty(h, 274, 0.6, 0.2)), lathe([(0.52, h + 0.15), (0.36, h + 0.7), (0.10, h + 1.15), (0, h + 1.2)], wall_, L(20, 9, 5), "cone", (x, y - 0.15, 0)), lathe([(0.0, h + 1.15), (0.13, h + 1.32), (0, h + 1.55)], S.white, L(12, 6, 4), "egg", (x, y - 0.15, 0))]
        if L.fine: o += slight([pole((x + dx, y - 0.70 + 0.05 * k, 1.6 + 1.05 * k), (x + dx, y - 1.32 + 0.09 * k, 1.58 + 1.05 * k), 0.05, M.oak, sides=L(8, 3, 3)) for k in range(int((h - 1.4) / 1.05)) for dx in (-0.5 + 0.04 * k, 0, 0.5 - 0.04 * k)]) + [box((0.62, 0.3, 1.6), (x, y - 0.80, 0.3), M.dark)]
    if L.fine: o += slight([pole((0.3 + ((i + 0.5) / 15 - 0.5) * (w - 0.3) + 0.42, y + 0.1, z), (0.3 + ((i + 0.5) / 15 - 0.5) * (w - 0.3) + 0.42, y - 0.5, z - 0.02), 0.045, M.oak, sides=L(8, 3, 3)) for i in range(14) for z in (2.1, 3.2)]) + [lathe([(0.16, 3.6), (0.16, 3.72), (0, 3.74)], M.clay, L(12, 6, 4), "lid", (-4.5 + 2.4 * i, 0.6 + 1.4 * (k - 0.5), 0)) for i in range(5) for k in range(2)]
    return o + person(1.6, -5.6, 20, M.linen) + person(-1.6, -5.4, 330, S.blue) + place(flight(3.0, 0.3, 2, -d / 2 - 0.5, 0.3, wall_), (0.3, 0, 0))


@model("touch/torii")
def torii():
    """Red gates in a row up to a shrine under bark, stone lanterns, cedars"""
    g = lathe([(6.2, -0.2), (5.9, 0.08), (0, 0.12)], M.turf, L(52, 22, 11), "ground", oval=1.12)
    o = [paint(g, lambda p, n: 1 + 0.18 * speckle(p, 1.2, 281))] + way([(0, -6.6), (0, -3.0), (0, 1.3)], 1.7, 0.13, S.gravel)
    for i in range(4 if L.fine else 3):
        y, k = -6.0 + 1.9 * i, 1 - 0.07 * i
        o += [pole((s * 1.35 * k, y, -0.3), (s * 1.22 * k, y, 2.9 * k), 0.15 * k, S.vermilion, sides=L(14, 6, 4)) for s in (1, -1)] + [box((3.5 * k, 0.16, 0.20), (0, y, 2.15 * k), S.vermilion), box((4.1 * k, 0.26, 0.20), (0, y, 2.85 * k), S.vermilion, 0.02), box((4.35 * k, 0.34, 0.13), (0, y, 3.05 * k), M.dark, 0.02)]
    t = [box((4.6, 3.8, 0.5), (0, 0, 0), S.slab, 0.04)] + [pole((a * 1.45, b * 1.05, 0.5), (a * 1.45, b * 1.05, 2.5), 0.11, S.vermilion, sides=L(10, 5, 3)) for a in (1, -1) for b in (1, -1)] + [box((3.5, 2.7, 0.18), (0, 0, 1.0), M.oak), box((2.5, 1.7, 1.35), (0, 0.15, 1.15), S.lime), box((0.9, 0.08, 1.1), (0, -0.74, 1.2), M.oak)] + swept(3.2, 2.2, 2.5, 1.5, 0.75, 3.2, 0.25, S.barkroof, S.greyridge, 282, wall=S.lime) + sanchi.railing([(-1.7, -1.3), (-0.6, -1.3)], 1.15, 0.5, S.vermilion, 0.5) + sanchi.railing([(0.6, -1.3), (1.7, -1.3)], 1.15, 0.5, S.vermilion, 0.5) + flight(1.1, 1.1, 4, -1.6, 0.26, M.oak)
    o += place(t, (0, 3.6, 0.08))
    for s in (1, -1):
        for y in (-3.6, 0.2): o += [lathe([(0.24, 0.05), (0.13, 0.15), (0.11, 0.75), (0.28, 0.82), (0.24, 1.15), (0.40, 1.20), (0.10, 1.45), (0, 1.55)], S.stela, L(16, 8, 5), "lantern", (s * 1.9, y, 0))]
        o += cypress(s * 4.0, 2.2, 5.4, 283 + s) + cypress(s * 4.4, -1.6, 4.7, 285 + s) + small_tree(s * 3.6, 5.2, 3.9, 0.05, 287 + s, S.darkleaf)
    return o + person(0.3, -4.9, 10, M.linen)


masonry.EXTRA.update({"barkroof": ("shingles", (0.58, 0.46, 0.38), PLAIN)})


# --- monuments: what a city sets up for itself ---

def stepped_base(w, h=0.5, stone=None): return [box((w, w * 0.9, h / 2 + 0.5), (0, 0, -0.5), stone or S.travertine, 0.04), box((w * 0.8, w * 0.72, h / 2), (0, 0, h / 2), stone or S.travertine, 0.04)]


@model("Mediterranean/monument")
def m_mediterranean():
    """Triumphal arch with one way through"""
    body = box((5.0, 2.0, 5.0), (0, 0, 0), S.marble)
    if L.fine: carve(body, box((2.0, 5, 2.6), (0, 0, -0.3), S.travertine), move(lathe([(0, -3), (1.0, -3), (1.0, 3), (0, 3)], S.travertine, L(28, 12, 6), "bow"), (0, 0, 2.3), tilt=(90, 0)))
    o = [body] + ([] if L.fine else [box((1.9, 2.06, 3.0), (0, 0, 0), M.dark)]) + [box((5.3, 2.3, 0.2), (0, 0, 3.6), S.marble, 0.03), box((5.25, 2.25, 0.18), (0, 0, 5.0), S.marble, 0.03), box((5.2, 2.2, 0.3), (0, 0, 0), S.travertine, 0.03)]
    if L.fine: o += posts([(x, s * 1.12) for x in (-2.15, -1.3, 1.3, 2.15) for s in (1, -1)], 3.3, 0.14, S.shaft, 0.3, "corinthian", L(20, 7, 4)) + figure(0, 0, 5.15, 1.1, M.bronze) + [box((2.6, 0.06, 0.55), (0, -1.02, 4.1), S.travertine)]
    return o


@model("EastAsia/monument")
def m_eastasia():
    """Gate of honour of three bays"""
    o = [box((6.4, 1.2, 0.5), (0, 0, -0.3), S.white, 0.03)]
    for x in (-2.7, -1.25, 1.25, 2.7): o += [pole((x, 0, 0.1), (x, 0, 3.5 if abs(x) < 2 else 2.7), 0.17, S.lacquer, sides=L(14, 7, 4)), box((0.5, 0.9, 0.6), (x, 0, 0.1), S.white, 0.05)]
    o += [box((2.7, 0.22, 0.28), (0, 0, 2.5), S.blue), box((2.7, 0.22, 0.30), (0, 0, 3.15), S.lacquer), box((1.6, 0.12, 0.38), (0, 0, 2.77), S.gold)] + [box((1.6, 0.20, 0.24), (s * 1.98, 0, 2.2), S.green) for s in (1, -1)]
    o += swept(2.9, 0.7, 3.5, 0.55, 0.42, 2.4, 0.25, seed=301)
    for s in (1, -1): o += place(swept(1.6, 0.6, 2.6, 0.45, 0.36, 1.2, 0.22, seed=302), (s * 2.0, 0, 0))
    return o


@model("Egypt/monument")
def m_egypt(): return obelisk_(0, 0, 7.7)


@model("NearEast/monument")
def m_neareast():
    """Winged bull with the head of a king before a slab of blue"""
    o = stepped_base(3.1, 0.6, S.brown) + [box((2.2, 0.5, 3.4), (0, 0.55, 0.6), S.turquoise, 0.04), box((2.35, 0.62, 0.22), (0, 0.55, 4.0), S.gold, 0.03)]
    b = [lathe([(0.0, -0.9), (0.40, -0.7), (0.42, 0.2), (0.36, 0.7), (0, 0.85)], S.sandstone, L(18, 8, 4), "body")]; move(b[0], (0, 0, 1.55), 90, tilt=(90, 0))
    o += place(b + ([pole((x, y, 0.55), (x, y, 1.4), 0.13, S.sandstone, sides=L(10, 5, 3)) for x in (-0.6, 0.6) for y in (-0.2, 0.2)] + [lathe([(0.26, 1.7), (0.28, 2.2), (0.24, 2.55), (0.27, 2.6), (0.24, 2.95), (0, 3.0)], S.sandstone, L(16, 8, 4), "head", (0.75, 0, 0)), face([(0.4, -0.35, 1.7), (-0.9, -0.38, 2.9), (-0.2, -0.38, 2.7), (0.6, -0.35, 2.2)], S.sandstone), face([(0.4, 0.35, 1.7), (0.6, 0.35, 2.2), (-0.2, 0.38, 2.7), (-0.9, 0.38, 2.9)], S.sandstone)] if L.fine else []), (0, -0.25, 0))
    return o


@model("SouthAsia/monument")
def m_southasia(): return stepped_base(3.0, 0.5, S.polished) + place(sanchi.lion_pillar(0, 0, 4.6), (0, 0, 0.5))


@model("SubSaharan/monument")
def m_africa(): return stepped_base(3.0, 0.5, S.basalt) + aksum.stela(0, 0, 5.6, 4, 311, 0.5)


@model("Andes/monument")
def m_andes():
    """Gate cut from one stone, a god with staffs over the way"""
    import moche
    body = box((3.1, 0.8, 3.3), (0, 0, 0.45), S.greystone, 0.05)
    if L.fine: carve(body, box((1.0, 3, 1.9), (0, 0, 0.3), S.greystone, taper=0.86))
    o = stepped_base(3.2, 0.45, S.greystone) + [body] + ([] if L.fine else [box((0.95, 0.86, 1.7), (0, 0, 0.45), M.dark)])
    if L.fine: o += slight([box((0.30, 0.10, 0.34), (x, -0.42, z), S.greystone) for x in (-1.25, -0.85, 0.85, 1.25) for z in (2.35, 2.78, 3.2)] + [box((0.62, 0.16, 0.95), (0, -0.44, 2.5), S.adobeyellow, 0.03), move(lathe([(0.34, 0), (0.28, 0.10), (0, 0.12)], S.gold, L(18, 9, 5), "sun"), (0, -0.50, 3.2), tilt=(90, 0))]) + [box((3.2, 0.9, 0.14), (0, 0, 3.7), S.greystone, 0.03)]
    return o


@model("Mesoamerica/monument")
def m_mesoamerica():
    """Slab with the portrait of a king, glyphs at its sides, a round altar"""
    o = stepped_base(3.1, 0.5, S.stuccowhite) + [box((1.5, 0.55, 3.9), (0, 0.3, 0.5), S.travertine, 0.06, taper=0.94)]
    if L.fine: o += slight([box((0.62, 0.14, 1.5), (0, -0.02, 1.0), S.teored, 0.04), lathe([(0.20, 2.5), (0.22, 2.8), (0, 3.0)], M.clay, L(14, 7, 4), "head", (0, -0.02, 0)), box((1.05, 0.14, 0.75), (0, 0.0, 2.95), S.jade, 0.05), box((0.9, 0.12, 0.20), (0, -0.06, 1.85), S.maize)] + [box((0.16, 0.10, 0.20), (s * 0.62, 0.0, 0.9 + 0.32 * k), (S.teored, S.jade)[k % 2]) for s in (1, -1) for k in range(9)]) + [lathe([(0.52, 0.5), (0.52, 0.85), (0, 0.87)], S.travertine, L(22, 10, 5), "altar", (0, -0.85, 0))]
    return o


@model("NorthAmerica/monument")
def m_northamerica():
    """Carved post with the signs of the clans, a fire before it"""
    o = [lathe([(1.5, -0.2), (1.4, 0.15), (0, 0.2)], M.turf, L(30, 13, 7), "ground")]
    o += [lathe([(0.34, 0), (0.33, 0.9), (0.44, 1.05), (0.44, 1.7), (0.33, 1.85), (0.43, 2.0), (0.43, 2.7), (0.32, 2.85), (0.42, 3.0), (0.40, 3.9), (0.20, 4.2), (0, 4.25)], M.pale, L(24, 10, 5), "post", (0, 0.2, 0))]
    if L.fine: o += slight([box((0.55, 0.14, 0.14), (0, -0.20, z), m) for z, m in ((1.25, S.red), (2.25, M.dark), (3.2, S.wampum))] + [box((0.10, 0.12, 0.14), (s * 0.16, -0.20, z + 0.22), M.linen) for z in (1.25, 2.25, 3.2) for s in (1, -1)]) + [box((1.9, 0.10, 0.42), (0, 0.2, 3.25), M.cloth, 0.03, taper=0.8)] + hearth(0, -0.95, 0.35)
    return o


@model("Oceania/monument")
def m_oceania(): return [lumps(box((3.1, 2.6, 1.3), (0, 0, -0.7), S.lava, 0.08), 0.04, 0.4, 321)] + marae.moai(0, 0.1, 3.7, 0.55, True, 0, 322) + marae.tiki(-1.1, -0.7, 1.3, 0.6) + marae.tiki(1.1, -0.7, 1.3, 0.6)


@model("Steppe/monument")
def m_steppe():
    """Rider's stone with a stag in gold, horsetails at its sides"""
    from ordu import horsetails
    from gelon import stag
    return [lathe([(1.6, -0.2), (1.5, 0.2), (0, 0.3)], M.rock, L(28, 12, 6), "ground")] + [lumps(box((0.85, 0.42, 3.9), (0, 0.2, 0.1), M.rock, 0.07, taper=0.82), 0.03, 0.5, 331)] + (slight([pole((-0.28, -0.06, 0.9 + 0.55 * k), (0.28, -0.06, 1.15 + 0.55 * k), 0.045, M.linen, sides=L(6, 3, 3)) for k in range(4)]) if L.fine else []) + stag(0, 0.2, 3.9, 0.9) + horsetails(-1.15, 0, 3.6) + horsetails(1.15, 0, 3.6)


def rider(x, y, z, k=1.0, material=None):
    """King on horseback"""
    from ordu import horse
    import craft
    material = material or M.bronze
    o = []
    if L.fine:
        for t in horse(0, 0, 0, material, 0.0):
            t.data.materials.clear(); t.data.materials.append(material); o.append(t)
    else: o.append(box((0.5, 1.5, 0.7), (0, 0, 0.7), material))
    o += [lathe([(0.22, 1.2), (0.24, 1.6), (0.20, 1.95), (0.09, 2.05), (0.14, 2.2), (0.11, 2.38), (0, 2.45)], material, L(16, 7, 4), "king", (0, 0, 0), oval=0.8)] + ([pole((0.2, 0, 1.9), (0.5, -0.55, 2.3), 0.07, material, sides=L(8, 4, 3))] if L.fine else [])
    return place(o, (x, y, z), 0, k)


@model("NorthEurope/monument")
def m_northeurope(): return stepped_base(2.9, 0.5) + [box((1.15, 1.9, 1.7), (0, 0, 0.5), S.travertine, 0.06, taper=0.94), box((1.35, 2.1, 0.16), (0, 0, 2.15), S.travertine, 0.03)] + rider(0, 0, 2.3, 1.1)


@model("EastEurope/monument")
def m_easteurope(): return stepped_base(2.9, 0.4, M.rock) + [lumps(box((1.5, 2.2, 1.9), (0, 0.1, 0.3), M.rock, 0.16, taper=0.72), 0.10, 0.6, 341)] + rider(0, 0, 2.1, 1.1)


@model("America/monument")
def m_america():
    """Goddess with a torch on a tall base of granite"""
    return stepped_base(2.9, 0.5, S.stela) + [box((1.3, 1.3, 2.1), (0, 0, 0.5), S.stela, 0.05, taper=0.92), box((1.5, 1.5, 0.18), (0, 0, 2.55), S.stela, 0.03)] + statue(0, 0, 2.7, 2.3, M.bronze, 0.1, S.stela)


if __name__ == "__main__":
    import family
    family.main("plazas", MODELS)

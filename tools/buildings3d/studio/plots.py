"""What grows before the walls, as rows that the game lays side by side over tilled earth, each at the height of the ground under it: ploughed ridges, grain, cabbages, beans on poles; and trees with fruit. Run as celtic.py."""
import random
from craft import L, box, grid, lathe, lumps, move, paint, place, pole, settle, slight, slim, speckle
from timber import *
from masonry import *
from slots import ROOF
import masonry

MODELS = {}
masonry.EXTRA.update({"tilled": ("plaster", (0.42, 0.335, 0.235), PLAIN), "ears": ("thatch", (1.16, 0.92, 0.52), PLAIN), "greenears": ("thatch", (0.66, 0.92, 0.36), PLAIN), "cabbage": ("foliage", (0.74, 1.02, 0.66), PLAIN), "beanleaf": ("foliage", (0.50, 0.80, 0.34), PLAIN), "fruit": ("plaster", (1.0, 1.0, 1.0), ROOF), "orchardleaf": ("foliage", (0.56, 0.80, 0.36), PLAIN)})
LONG = 16.2         # 0.30 of a tile's radius


def model(*names):
    def register(make):
        for name in names: MODELS[name] = slim(make)
        return make
    return register


def ridge(w=1.5, h=0.32, seed=1, dark=1.0):
    """Earth thrown up by the plough, broken into clods, its ends running out"""
    n, m = L(60, 12, 3), L(8, 4, 2)
    rows = []
    for i in range(n + 1):
        x = (i / n - 0.5) * LONG
        end = min(1.0, (1 - abs(i / n - 0.5) * 2) * 9 + 0.05)
        rows.append([Vector((x, (k / m - 0.5) * w * (1 + 0.14 * noise.noise((x * 0.7, k, seed))), -0.10 + (h + 0.08) * end * math.sin(math.pi * k / m) * (1 + 0.30 * noise.noise((x * 0.9 + 7, k * 0.8, seed))))) for k in range(m + 1)])
    g = grid(rows, S.tilled, "ridge")
    if sum(f.normal.z for f in g.data.polygons) < 0: g.data.flip_normals()
    return [paint(g, lambda p, q: dark * (0.72 + 0.42 * max(0, min(1, p.z / h)) + 0.16 * speckle(p, 0.5, seed)))]


@model("works/row-soil")
def soil():
    """Turned earth: a sheet of clods with two shallow furrows in it, every corner at a height of its own"""
    n, m, rnd = L(120, 34, 4), L(20, 6, 1), random.Random(3)
    rows = []
    for i in range(n + 1):
        x, row = (i / n - 0.5) * LONG, []
        rim = 1 if 0 < i < n else 0
        for k in range(m + 1):
            y = (k / m - 0.5) * 2.0
            furrow = 0.5 - 0.5 * math.cos(2 * math.pi * 2 * k / m)
            z = (0.04 + 0.15 * furrow + 0.13 * rnd.random() * (1 if L.fine else 0.4)) * rim - (0.04 if not rim else 0)
            row.append(Vector((x + rnd.uniform(-0.12, 0.12) * rim, y + rnd.uniform(-0.07, 0.07), z)))
        rows.append(row)
    g = grid(rows, S.tilled, "clods", smooth=False)
    if sum(f.normal.z for f in g.data.polygons) < 0: g.data.flip_normals()
    return [paint(g, lambda p, q: 0.62 + 1.3 * max(0, p.z) + rnd.uniform(-0.10, 0.10))]


def standing(material, h, seed):
    """Corn in drills: each a thin wall of stalks whose top is nothing but heads, no two at one height, bent by the wind"""
    o, rnd = [], random.Random(seed)
    drills = L(5, 3, 1)
    w = 1.9 / drills
    for d in range(drills):
        y = ((d + 0.5) / drills - 0.5) * 1.9
        n = L(190, 58, 2)
        rows = [[], [], []]
        for i in range(n + 1):
            x = (i / n - 0.5) * LONG + (rnd.uniform(-0.05, 0.05) if 0 < i < n else 0)
            wave = 0.5 + 0.5 * noise.noise((x * 0.45, y * 0.6, seed))
            tall = h * (0.80 + 0.28 * wave) * ((1.16 if i % 2 else 0.74) if L.fine else 1.0) * rnd.uniform(0.92, 1.08)
            bend = 0.20 * wave + rnd.uniform(-0.06, 0.06)
            rows[0].append(Vector((x, y - w * 0.50, -0.05))); rows[1].append(Vector((x + bend, y + 0.05 * (-1) ** i * rnd.uniform(0.2, 1.4), tall))); rows[2].append(Vector((x, y + w * 0.50, -0.05)))
        g = grid(rows, material, "drill")
        if g.data.polygons[0].normal.y > 0: g.data.flip_normals()
        o.append(paint(g, lambda p, q: (0.72 if p.z < 0.05 else 1.16 + 0.22 * noise.noise((p.x * 0.45, p.y, seed)) + 0.12 * noise.noise((p.x * 7, p.y * 5, seed)))))
    return o


@model("works/row-grain")
def grain(): return standing(S.ears, 0.95, 11)


@model("works/row-green")
def green(): return standing(S.greenears, 0.70, 12)


@model("works/row-cabbage")
def cabbages():
    """Heads of leaves on their ridge"""
    if not L.fine: return standing(S.cabbage, 0.5, 21)
    o, rnd = ridge(1.35, 0.20, 21, 0.9), random.Random(21)
    n = L(18, 14, 7)
    for i in range(n):
        x, r, a = ((i + 0.5) / n - 0.5) * LONG + rnd.uniform(-0.12, 0.12), rnd.uniform(0.38, 0.52), rnd.uniform(0, 6)
        steps = L(18, 7, 4)
        prof = [(1.0, 0.10), (1.08, 0.34), (0.62, 0.50), (0.0, 0.62)] if L.fine else [(1.0, 0.1), (0, 0.55)]
        h = grid([[Vector((math.cos(2 * math.pi * k / steps + a) * r * q * (1 + 0.16 * (-1) ** k), math.sin(2 * math.pi * k / steps + a) * r * q * (1 + 0.16 * (-1) ** k), z * r * 1.9 + 0.06 * (-1) ** k * (q > 0.5))) for k in range(steps)] for q, z in prof[:-1] + [(0.02, prof[-1][1])]], S.cabbage, "head", closed=True)
        t = rnd.uniform(0.84, 1.14)
        o.append(paint(move(h, (x, rnd.uniform(-0.06, 0.06), 0.12)), lambda p, q, t=t, x=x: t * (0.62 + 0.36 * max(0, q.z) + 0.25 * max(0, 1 - math.hypot(p.x - x, p.y) / 0.45))))
    return o


@model("works/row-beans")
def beans():
    """Poles tied together at their tops, climbed by beans"""
    if not L.fine: return standing(S.beanleaf, 1.2, 31)
    o, rnd = ridge(1.45, 0.20, 31, 0.9), random.Random(31)
    n = L(9, 8, 5)
    for i in range(n):
        x, h = ((i + 0.5) / n - 0.5) * LONG, rnd.uniform(1.5, 1.85)
        if L.fine: o += slight([pole((x + math.cos(a) * 0.38, math.sin(a) * 0.38, 0), (x + math.cos(a + 3.1) * 0.10, math.sin(a + 3.1) * 0.10, h + 0.22), 0.04, M.silver, sides=3, cap=False) for a in (0.4, 2.5, 4.6)])
        c = lathe([(0.34, 0.15), (0.44, 0.5), (0.34, h * 0.62), (0.12, h), (0, h * 1.02)] if L.fine else [(0.42, 0.1), (0.3, h * 0.6), (0, h)], S.beanleaf, L(18, 6, 4), "vine", (x, 0, 0)); lumps(c, 0.10, 0.35, i)
        t = rnd.uniform(0.84, 1.14)
        o.append(paint(c, lambda p, q, t=t: t * (0.60 + 0.25 * max(0, q.z) + 0.22 * p.z / 1.8 + 0.25 * speckle(p, 0.3, i))))
    return o


@model("works/orchard")
def orchard():
    """Three fruit trees in a row, pruned to open crowns. The fruit has the colour the game gives it"""
    o = []
    for i in range(3):
        x, rnd = (i - 1) * 8.9, random.Random(41 + i)
        h = 4.0 * rnd.uniform(0.92, 1.06)
        t = place(small_tree(0, 0, h, seed=41 + i, material=S.orchardleaf), (0, 0, 0), 120 * i, 1.0)
        for q in t[:-3] if L.fine else t[:-1]:                    # pruned: lower and wider than in the wild
            for v in q.data.vertices: v.co.x *= 1.22; v.co.y *= 1.22
        t = list(t)
        # A single crown from afar
        if not L.fine: t = [move(move(t[0], (0, 0, -h * 0.74), size=1.3), (0, 0, h * 0.70)), t[-1]]
        if L.fine:
            crowns = [q for q in t if q.name.startswith("crown")]
            for k in range(L(26, 11, 0)):
                q = crowns[rnd.randrange(len(crowns))]
                v = q.data.vertices[rnd.randrange(len(q.data.vertices))]
                if v.normal.z < -0.3 and not L.high: continue
                f = lathe([(0, -0.13), (0.13, 0), (0, 0.13)], S.fruit, L(10, 5, 3), "fruit", tuple(v.co * 1.0)); t += slight([f])
        o += place(t, (x, 0, 0))
    return o


if __name__ == "__main__":
    import family
    family.main("plots", MODELS)

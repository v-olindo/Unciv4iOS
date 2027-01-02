"""At the water: ships that carry goods, by their age, the landing stage, lights, stores with their hoists. Ships lie along y, their waterline at 0. Run as celtic.py."""
import random
import bpy
from craft import L, box, carve, face, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle
from timber import *
from masonry import *
from storeys import *
from williamsburg import barrel
import masonry

MODELS = {}
masonry.EXTRA.update({"hullwood": ("planks", (0.56, 0.38, 0.26), PLAIN), "pitch": ("planks", (0.20, 0.16, 0.14), PLAIN), "deck": ("planks", (0.96, 0.80, 0.60), PLAIN), "sailcloth": ("cloth", (1.02, 0.96, 0.82), PLAIN), "ironred": ("sheet", (0.56, 0.20, 0.15), PLAIN), "ironblack": ("sheet", (0.18, 0.19, 0.21), PLAIN), "ironwhite": ("sheet", (1.05, 1.04, 1.0), PLAIN), "funnel": ("sheet", (0.92, 0.62, 0.20), PLAIN), "ropework": ("cloth", (0.62, 0.50, 0.34), PLAIN), "slateroof": ("slates", (0.60, 0.64, 0.70), PLAIN)})


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = make
        return make
    return register


def hull(long, wide, high, low=0.8, rake=0.10, sheer=0.5, full=0.5, strakes=None, stern=0.0, turn_up=0.0):
    """Ribs along y from stern (+) to bow (-), planks between them. [full]: how round its ends are, [sheer]: how much they rise, [stern]: how wide the transom is.
    [strakes]: (height 0..1, material) of bands from keel to rail. @return the parts and the outline of the deck"""
    n, m = L(36, 13, 5), L(14, 6, 2)
    strakes = strakes or [(0.38, S.pitch), (1.0, S.hullwood)]
    def rib(i, k):
        t = i / n * 2 - 1                          # -1 bow, 1 stern
        end = (1 - abs(t) ** (2.0 + 2.5 * full)) ** 0.62 if abs(t) < 1 else 0
        if t > 0: end = max(end, stern)
        a = k / m                                  # 0 keel, 1 rail
        rise = sheer * abs(t) ** 2.4 * (1.0 if t < 0 else 0.85) + turn_up * max(0, abs(t) - 0.8) * 5
        z = -low * (1 - 0.55 * abs(t) ** 3) + (high + rise + low * (1 - 0.55 * abs(t) ** 3)) * a
        belly = math.sin(math.pi / 2 * min(1, a * 1.5)) ** 0.7 * (1 - 0.06 * max(0, a - 0.66) * 3)
        return Vector((wide / 2 * end * belly, t * long / 2 * (1 - rake * (1 - a)), z))
    out = []
    for s in (1, -1):
        begin = 0
        for top, material in strakes:
            stop = max(begin + 1, round(top * m))
            g = grid([[Vector((s * rib(i, k).x, rib(i, k).y, rib(i, k).z)) for i in range(n + 1)] for k in range(begin, stop + 1)], material, "hull")
            if sum(f.normal.x * s * f.area for f in g.data.polygons) < 0: g.data.flip_normals()
            out.append(paint(g, lambda p, q: 1 + 0.12 * speckle(p, 0.9, 5))); begin = stop
    rail = [rib(i, m) for i in range(n + 1)]
    level = high * 0.72
    edge = [Vector((p.x * 0.97, p.y * 0.985, p.z - (high - level))) for p in rail]
    deck = grid([[Vector((s * p.x, p.y, p.z)) for p in edge] for s in (-1, 0, 1)], S.deck, "deck", smooth=False)
    if sum(f.normal.z for f in deck.data.polygons) < 0: deck.data.flip_normals()
    out.append(paint(deck, lambda p, q: 1 + 0.08 * speckle(p, 0.9, 6)))
    if L.fine:
        for s in (1, -1):
            g = grid([[Vector((s * p.x * 0.975, p.y * 0.988, p.z)) for p in row] for row in (edge, rail)], S.hullwood, "bulwark")
            if sum(f.normal.x * s for f in g.data.polygons) > 0: g.data.flip_normals()
            out.append(g)
            line_ = [Vector((s * p.x, p.y, p.z + 0.02)) for p in rail]
            out += slight([pole(p, q, 0.07, M.oak, sides=L(8, 3, 3), cap=False) for p, q in zip(line_, line_[1:])])
        out += slight([pole(rib(0, k), rib(0, k + 1), 0.09, M.oak, sides=L(8, 4, 3), cap=False) for k in range(m)] + [pole(rib(n, k), rib(n, k + 1), 0.09, M.oak, sides=L(8, 4, 3), cap=False) for k in range(m)])
    return out, rail


def square_sail(y, z, w, h, belly=0.5, material=None, furled=False, mark=True):
    """Bellied by a wind from behind, seams and a sign in the nation's colour; or rolled up on its yard"""
    material = material or S.sailcloth
    o = [pole((-w * 0.54, y, z + h), (w * 0.54, y, z + h), 0.075, M.oak, sides=L(10, 4, 3))]
    if furled:
        rows = L(14, 8, 3)
        for i in range(rows): x = ((i + 0.5) / rows - 0.5) * w; o.append(pole((x - w / rows / 2, y - 0.06, z + h - 0.13), (x + w / rows / 2, y - 0.06, z + h - 0.13), 0.15 + 0.03 * (i % 2), material, sides=L(10, 5, 3), cap=False))
        return o
    n, m = L(12, 4, 2), L(10, 4, 2)
    sheet = grid([[Vector((w * (k / n - 0.5) * (0.92 + 0.08 * math.cos(r / m * 3)), y - belly * math.sin(math.pi * (0.12 + 0.80 * r / m)) * (1 - (k / n * 2 - 1) ** 2 * 0.55), z + h * (1 - r / m))) for k in range(n + 1)] for r in range(m + 1)], material, "sail")
    sheet = paint(sheet, lambda p, q: (0.94 + 0.10 * speckle(p, 1.1, 7)) * (0.90 if abs((p.x / w * 6) % 1) < 0.06 else 1))
    if L.high: modify(sheet, "SOLIDIFY", thickness=0.02, offset=0); settle(sheet); o.append(sheet)
    else:
        back = bpy.data.objects.new("sail", sheet.data.copy()); bpy.context.collection.objects.link(back); back.data.flip_normals()
        o += [sheet, back]
    if mark and L.fine: o += slight([move(lathe([(h * 0.20, 0), (0, 0.03)], M.cloth, L(24, 10, 6), "sign"), (0, y - belly * 1.03 - 0.02, z + h * 0.52), tilt=(90, 0))])
    return o


def shrouds(x, y, z0, z1, spread=0.9, each=3):
    if not L.fine: return []
    return slight([pole((s * x, y + (i - (each - 1) / 2) * spread / each, z0), (0, y, z1), 0.022, S.ropework, sides=3, cap=False) for s in (1, -1) for i in range(each)] )


@model("common/merchantman")
def corbita():
    """Round ship of the grain trade: a deep hull, a swan's neck at its stern, a square sail and a small one leaning forward, jars on its deck"""
    o, rail = hull(9.6, 3.5, 1.35, 0.7, 0.14, 0.95, 0.35, [(0.42, S.pitch), (0.72, S.hullwood), (0.86, M.painted), (1.0, S.hullwood)])
    o += [pole((0, -0.3, 0), (0, -0.25, 7.2), 0.15, M.oak, 0.09, sides=L(12, 6, 3)), pole((0, -3.9, 1.4), (0, -5.3, 3.4), 0.10, M.oak, 0.07, sides=L(10, 5, 3))] + square_sail(-0.35, 2.7, 4.6, 3.7, 0.75) + place(square_sail(0, 0, 1.5, 1.15, 0.25, None, False, False), (0, -5.0, 2.2))
    o += [box((1.7, 1.5, 0.95), (0, 3.0, 1.2), S.hullwood, 0.03), box((1.9, 1.7, 0.10), (0, 3.0, 2.15), M.oak)] + [box((1.5, 1.9, 0.14), (0, 0.9, 1.05), M.oak)]
    if L.fine:
        neck = [(4.7, 2.2), (5.05, 2.9), (4.95, 3.45), (4.55, 3.55), (4.30, 3.25)]
        o += [pole((0, a[0], a[1]), (0, b[0], b[1]), 0.11 - 0.012 * i, S.ochre, sides=L(10, 5, 3)) for i, (a, b) in enumerate(zip(neck, neck[1:]))]
        o += shrouds(1.6, 0.2, 1.3, 6.8) + slight([pole((0, -5.2, 3.3), (0, -0.25, 7.0), 0.022, S.ropework, sides=3, cap=False), pole((0, 4.4, 2.1), (0, -0.25, 7.0), 0.022, S.ropework, sides=3, cap=False)])
        o += [q for i in range(7) for q in jar(-0.9 + 0.6 * (i % 4), -1.6 - 0.55 * (i // 4), 0.55, 1.0)] + [box((0.10, 0.5, 1.9), (s * 1.12, 3.7, -0.35), M.oak, tilt=(-14, 0)) for s in (1, -1)]
    return o + person(0.5, 1.9, 200, M.linen, z=1.0) + person(-0.6, -3.1, 20, S.red, z=1.15)


@model("common/merchantman@2")
def cog():
    """Cog of the northern and eastern trade: straight stems, one mast, castles fore and aft"""
    o, rail = hull(9.0, 3.5, 1.75, 0.7, 0.20, 0.45, 0.55, [(0.36, S.pitch), (1.0, S.hullwood)], stern=0.25)
    for y, d, wide in ((3.3, 1.9, 2.5), (-3.05, 1.3, 2.1)):
        half = wide / 2
        o += [box((wide, d, 0.14), (0, y, 2.35), M.oak)] + [box((wide + 0.05, 0.09, 0.62), (0, y + s * d / 2, 2.45), (M.painted if s * y > 0 else S.hullwood)) for s in (1, -1)] + [box((0.09, d, 0.62), (s * half, y, 2.45), S.hullwood) for s in (1, -1)] + ([pole((s * half * 0.72, y + q * d * 0.36, 1.2), (s * half * 0.84, y + q * d * 0.42, 2.4), 0.08, M.oak, sides=L(8, 4, 3)) for s in (1, -1) for q in (1, -1)] if L.fine else [])
    o += [pole((0, 0, 0), (0, 0, 7.6), 0.17, M.oak, 0.10, sides=L(12, 6, 3))] + square_sail(-0.1, 2.9, 4.5, 3.9, 0.7) + shrouds(1.65, 0.3, 1.7, 7.2)
    o += [lathe([(0.34, 7.0), (0.42, 7.5), (0.36, 7.5), (0, 7.05)], M.oak, L(16, 7, 4), "top")] + banner(0.45, 0, 8.3, 0.9, 0.45, M.cloth) + [pole((0, 0, 7.5), (0, 0, 8.35), 0.04, M.oak, sides=3)]
    return o + barrel(-0.8, -1.5, 0.7, 1.35) + barrel(-0.1, -1.7, 0.7, 1.35) + barrel(0.7, -1.4, 0.7, 1.35) + [box((1.4, 1.4, 0.3), (0, 1.3, 1.35), M.linen, 0.05)] + person(0.3, 3.4, 200, S.blue, z=2.5)


def rigged(y, masts_at, deck, tall, w, sails, furled=False):
    o = []
    for k, (my, mh) in enumerate(masts_at):
        o += [pole((0, my, deck - 0.5), (0, my, mh), 0.14, M.oak, 0.06, sides=L(10, 5, 3))]
        z = deck + 1.4
        for i in range(sails):
            h = (mh - deck - 1.6) / sails * (1.10 - 0.10 * i)
            ww = w * (1 - 0.17 * i) * (0.86 if k == len(masts_at) - 1 and len(masts_at) > 2 else 1)
            o += square_sail(my - 0.14, z, ww, h * 0.92, 0.32, None, furled, i == 1 and k == 1); z += h
        o += shrouds(1.15, my + 0.2, deck + 0.3, mh - 0.6, 0.7)
    return o


@model("common/merchantman@3")
def fluyt():
    """Three masts, a round stern painted in the nation's colour, gun ports that are only painted on"""
    o, rail = hull(11.6, 3.2, 1.7, 0.8, 0.10, 0.75, 0.55, [(0.34, S.pitch), (0.66, S.hullwood), (0.80, S.ochre), (1.0, S.hullwood)], stern=0.42)
    o += rigged(0, ((-3.4, 7.0), (-0.2, 8.0), (3.3, 6.2)), 1.3, 8, 3.6, 2) + [pole((0, -5.2, 2.0), (0, -7.0, 3.0), 0.10, M.oak, 0.06, sides=L(10, 5, 3))]
    o += [box((1.9, 2.0, 0.85), (0, 4.0, 1.6), S.hullwood, 0.03), box((2.0, 2.1, 0.09), (0, 4.0, 2.45), S.deck), box((1.5, 0.12, 1.2), (0, 5.55, 1.5), M.painted, 0.03)]
    if L.fine: o += slight([box((0.30, 0.05, 0.30), (x, 5.63, 2.0), S.gold) for x in (-0.45, 0, 0.45)] + [pole((0, -6.9, 2.95), (0, -3.4, 6.6), 0.02, S.ropework, sides=3, cap=False), pole((0, -3.4, 6.7), (0, -0.2, 7.7), 0.02, S.ropework, sides=3, cap=False), pole((0, -0.2, 7.7), (0, 3.3, 6.0), 0.02, S.ropework, sides=3, cap=False)])
    return o + banner(0.5, 5.5, 4.2, 1.0, 0.65) + [pole((0, 5.5, 2.3), (0, 5.5, 4.3), 0.04, M.oak, sides=3)] + [box((1.2, 1.3, 0.22), (0, 1.5, 1.25), M.oak)]


def iron_hull(long, wide, high, sheer, full): return hull(long, wide, high, 0.9, 0.05, sheer, full, [(0.40, S.ironred), (0.88, S.ironblack), (1.0, S.ironwhite)], stern=0.5)


@model("common/merchantman@4")
def steamer():
    """Early steamer that still carries sails: a tall funnel, paddle boxes, two masts"""
    o, rail = iron_hull(12.4, 3.0, 1.5, 0.45, 0.6)
    o += [lathe([(0.34, 1.0), (0.32, 4.3), (0.38, 4.35), (0.38, 4.5), (0.28, 4.5), (0, 4.3)], S.ironblack, L(24, 9, 5), "funnel", (0, 0.2, 0)), lathe([(0.345, 3.4), (0.342, 3.85)], M.cloth, L(24, 9, 5), "band", (0, 0.2, 0))]
    for s in (1, -1):
        w = lathe([(1.25, -0.42), (1.25, 0.42), (0.35, 0.46), (0, 0.46)], S.ironwhite, L(36, 14, 7), "paddle"); o.append(move(w, (s * 1.72, 0.3, 1.05), tilt=(0, s * 90)))
        if L.fine: o += slight([pole((s * 2.20, 0.3, 1.05), (s * 2.20, 0.3 + math.cos(a) * 1.15, 1.05 + math.sin(a) * 1.15), 0.05, S.gold, sides=L(6, 3, 3)) for a in [math.pi * k / 6 for k in range(7)]])
    for y, h in ((-3.3, 6.8), (3.3, 6.6)): o += [pole((0, y, 0.8), (0, y, h), 0.12, M.oak, 0.06, sides=L(10, 5, 3))] + square_sail(y - 0.12, 3.5, 3.0, 2.4, 0.3, None, True) + shrouds(1.2, y + 0.2, 1.3, h - 0.4)
    o += [box((1.7, 2.3, 0.85), (0, 2.5, 1.05), S.ironwhite, 0.03), box((1.85, 2.5, 0.08), (0, 2.5, 1.9), S.deck), box((2.6, 0.7, 0.10), (0, 0.9, 2.1), S.deck)] + [box((1.3, 1.2, 0.3), (0, -1.9, 1.05), M.oak)] + ([box((0.06, 0.26, 0.26), (s * 0.87, 1.8 + 0.5 * i, 1.4), M.dark) for s in (1, -1) for i in range(4)] if L.fine else [])
    return o + [pole((0, 5.6, 1.5), (0, 5.9, 3.0), 0.04, M.oak, sides=3)] + banner(0.42, 5.9, 3.0, 0.8, 0.5)


@model("common/merchantman@6")
def freighter():
    """Tramp of the motor age: bridge aft, two holds with derricks"""
    o, rail = iron_hull(14.6, 3.1, 1.55, 0.55, 0.75)
    o += [box((2.5, 2.9, 1.0), (0, 4.5, 1.15), S.ironwhite, 0.03), box((2.3, 2.1, 0.85), (0, 4.7, 2.15), S.ironwhite, 0.03), box((2.6, 1.5, 0.75), (0, 4.35, 3.0), S.ironwhite, 0.03), box((2.45, 0.05, 0.34), (0, 3.59, 3.28), M.dark), box((2.7, 1.7, 0.08), (0, 4.35, 3.75), S.ironwhite)]
    o += [lathe([(0.48, 2.9), (0.44, 4.5), (0.40, 4.5), (0, 4.4)], S.funnel, L(24, 9, 5), "funnel", (0, 5.5, 0), oval=1.3), lathe([(0.485, 3.7), (0.475, 4.05)], M.cloth, L(24, 9, 5), "band", (0, 5.5, 0), oval=1.3)]
    for y in (-3.5, 0.5): o += [box((1.8, 2.3, 0.42), (0, y, 1.1), S.green, 0.03)] + ([box((1.86, 0.06, 0.46), (0, y + 0.55 * k, 1.1), S.ironblack) for k in (-1, 0, 1)] if L.fine else [])
    o += [pole((0, -1.45, 1.0), (0, -1.45, 4.6), 0.11, S.funnel, 0.08, sides=L(10, 5, 3)), box((1.1, 0.10, 0.10), (0, -1.45, 4.1), S.funnel)] + [pole((s * 0.3, -1.45, 1.6), (s * 0.5, -1.45 + q * 2.3, 3.9), 0.05, S.funnel, sides=L(8, 4, 3)) for s in (1, -1) for q in ((1,) if s > 0 else (-1,))]
    if L.fine: o += slight([box((0.05, 0.24, 0.24), (s * 1.27, 3.5 + 0.55 * i, 1.6), M.dark) for s in (1, -1) for i in range(4)] + [pole((s * p.x * 0.96, p.y, p.z), (s * p.x * 0.96, p.y, p.z + 0.42), 0.025, S.ironwhite, sides=3, cap=False) for p in rail[1:-1:1] for s in (1, -1)]) + [lathe([(0.30, 1.25), (0.30, 1.5), (0, 1.5)], S.ironblack, L(16, 7, 4), "winch", (x, -6.1, 0)) for x in (-0.4, 0.4)]
    return o + [pole((0, 6.9, 1.9), (0, 7.1, 3.1), 0.035, S.ironwhite, sides=3)] + banner(0.38, 7.1, 3.1, 0.72, 0.45)


@model("common/jetty")
def jetty():
    """Landing stage of planks on piles, a ladder, nets, baskets of fish"""
    o, n = [], L(40, 26, 5)
    rnd = random.Random(31)
    for i in range(n):
        b = box((2.1 + rnd.uniform(-0.06, 0.10), 13.0 / n + 0.02, 0.11), (rnd.uniform(-0.04, 0.04), -(i + 0.5) / n * 13.0, 0.62 + 0.03 * (i * 7 % 3)), M.silver); t = rnd.uniform(0.72, 1.10); o.append(paint(b, lambda p, q, t=t: t))
    k = L(6, 6, 3)
    for i in range(k):
        y = -0.7 - 11.8 * i / (k - 1)
        for s in (1, -1): h = 1.25 + rnd.uniform(-0.1, 0.35); o.append(pole((s * 1.02, y, -4.2), (s * 0.98, y, h), 0.14, M.bark, sides=L(12, 6, 3)))
        if L.fine: o.append(pole((-1.1, y, 0.50), (1.1, y, 0.50), 0.10, M.bark, sides=L(8, 4, 3)))
    if L.fine:
        o += slight([lathe([(0.17, 0.85), (0.19, 0.95), (0.17, 1.05)], S.ropework, L(14, 7, 4), "rope", (0.98, -0.7 - 11.8 * i / (k - 1), 0)) for i in (1, 3, 5)]) + [pole((s * 0.22 + 0.2, -13.05, -0.9), (s * 0.22 + 0.2, -12.95, 1.15), 0.045, M.bark, sides=3) for s in (1, -1)] + [pole((-0.02, -13.0, -0.6 + 0.4 * j), (0.42, -13.0, -0.6 + 0.4 * j), 0.035, M.bark, sides=3) for j in range(4)]
        net = lumps(lathe([(0.52, 0.72), (0.36, 0.95), (0, 1.02)], S.ropework, L(18, 8, 5), "net", (-0.5, -5.2, 0)), 0.08, 0.25, 3); o.append(net)
    return o + basket(0.5, -8.3, 0.28, 0.74, S.water) + basket(0.1, -8.7, 0.25, 0.74, S.white) + barrel(-0.6, -10.6, 0.7, 0.74) + person(0.4, -11.5, 200, S.blue, z=0.74)


@model("common/lighthouse")
def pharos():
    """Light of the ancients and the middle ages: a square foot, eight sides, a round lantern with an open fire, a ramp"""
    o = [paint(lumps(lathe([(2.9, -3.8), (2.8, 0.1), (2.4, 0.45), (0, 0.5)], S.rubble, L(36, 14, 8), "rock"), 0.16, 0.9, 41), lambda p, n: 1 + 0.14 * speckle(p, 0.8, 41))]
    def stage(w, h, z, sides, material, k):
        q = lathe([(w, z), (w * 0.90, z + h)], material, sides, "stage", smooth=sides > 12); return paint(q, lambda p, n: (1 + 0.10 * speckle(p, 0.9, 42 + k)) * (0.9 + 0.1 * min(1, (p.z - z) / 1.5)))
    o += place([stage(1.75, 4.0, 0.4, 4, S.travertine, 0), lathe([(1.66, 4.3), (1.86, 4.42), (1.86, 4.72), (1.64, 4.72), (1.64, 4.48), (0, 4.48)], S.marble, 4, "cornice", smooth=False)], (0, 0, 0), 45)
    o += [stage(1.02, 2.5, 4.45, 8, S.white, 1), lathe([(0.96, 6.9), (1.10, 7.0), (1.10, 7.2), (0.94, 7.2), (0, 7.05)], S.marble, 8, "cornice", smooth=False)]
    o += [pole((math.cos(a) * 0.58, math.sin(a) * 0.58, 7.05), (math.cos(a) * 0.58, math.sin(a) * 0.58, 8.35), 0.075, S.marble, sides=L(10, 5, 3)) for a in [2 * math.pi * i / 6 for i in range(6)]] + [lathe([(0.34, 7.1), (0.44, 7.45), (0, 7.4)], M.bronze, L(18, 8, 4), "bowl"), lathe([(0.34, 7.4), (0.28, 7.75), (0, 8.3)], M.fire, L(16, 7, 4), "fire"), lathe([(0.78, 8.32), (0.76, 8.46), (0.30, 8.95), (0, 9.05)], S.tile, L(28, 12, 6), "roof")] + figure(0, 0, 9.0, 0.85, S.gold)
    o += [box((0.72, 0.30, 1.35), (0, -1.28, 0.45), M.dark)] + ([box((0.95, 0.34, 0.14), (0, -1.30, 1.8), S.marble)] + slight([box((0.26, 0.16, 0.46), (x, -1.20 + 0.03 * z, z), M.dark) for x in (-0.6, 0.6) for z in (2.3, 3.3)]) if L.fine else []) + flight(1.1, 0.45, 2, -1.45, 0.3, S.travertine)
    return o


@model("common/lighthouse@4")
def light():
    """Tower painted in bands, a gallery of iron, the great lens, the keeper's cottage"""
    o = [paint(lumps(lathe([(2.9, -3.8), (2.8, 0.1), (2.4, 0.45), (0, 0.5)], S.rubble, L(36, 14, 8), "rock"), 0.16, 0.9, 51), lambda p, n: 1 + 0.14 * speckle(p, 0.8, 51))]
    n = L(44, 16, 9)
    r = lambda z: 1.32 - 0.48 * ((z - 0.4) / 6.9) ** 0.8 if z > 0.4 else 1.32
    for i in range(5):
        z0, z1 = 0.4 + 1.38 * i, 0.4 + 1.38 * (i + 1)
        o.append(paint(lathe([(r(z0), z0), (r((z0 + z1) / 2), (z0 + z1) / 2), (r(z1), z1)], M.painted if i % 2 else S.white, n, "tower", (-0.5, 0, 0)), lambda p, q: 1 + 0.05 * speckle(p, 0.8, 52)))
    o += [lathe([(0.84, 7.2), (1.24, 7.42), (1.24, 7.55), (0, 7.55)], S.ironblack, n, "gallery", (-0.5, 0, 0), smooth=False), lathe([(0.52, 7.55), (0.52, 8.55)], slot("glass", "sheet", (0.55, 0.72, 0.78), PLAIN, 0.1), L(20, 9, 6), "glass", (-0.5, 0, 0)), lathe([(0.26, 7.6), (0.34, 8.0), (0.26, 8.4), (0, 8.4)], M.fire, L(16, 7, 4), "lamp", (-0.5, 0, 0)), lathe([(0.66, 8.52), (0.60, 8.72), (0.30, 9.15), (0.08, 9.3), (0, 9.7)], S.ironred, L(24, 11, 6), "dome", (-0.5, 0, 0))]
    if L.fine:
        o += slight([pole((-0.5 + math.cos(a) * 1.18, math.sin(a) * 1.18, 7.55), (-0.5 + math.cos(a) * 1.18, math.sin(a) * 1.18, 8.0), 0.03, S.ironblack, sides=3, cap=False) for a in [2 * math.pi * i / 10 for i in range(10)]] + [lathe([(1.19, 7.97), (1.19, 8.02)], S.ironblack, n, "rail", (-0.5, 0, 0))] + [box((0.24, 0.14, 0.40), (-0.5, -r(z) + 0.02, z), M.dark) for z in (2.4, 3.9, 5.4)]) + [box((0.62, 0.3, 1.25), (-0.5, -1.25, 0.45), M.dark)]
    return o + place(shell(1.9, 1.5, 1.35, S.white, [hole(-0.45, 0.03, 0.5, 1.0, "door"), hole(0.45, 0.45, 0.4, 0.45)], (), [hole(0, 0.45, 0.4, 0.45)], (), trim=M.painted, foot=False, seed=53, top=False) + gabled(1.9, 1.5, 1.35, 0.72, S.white, 0.12, 0.12, S.slateroof, None, 54, 0.10, S.slateroof, step=0) + [box((0.34, 0.34, 0.7), (0.6, 0, 1.8), S.red)], (1.75, 0.3, 0.42))


def hoist(x, y, z): return [box((0.16, 1.1, 0.16), (x, y - 0.5, z), M.oak)] + ([pole((x, y - 0.95, z), (x, y - 0.95, z - 1.7), 0.025, S.ropework, sides=3, cap=False), box((0.5, 0.4, 0.4), (x, y - 0.95, z - 2.1), M.linen, 0.06)] if L.fine else [])


@model("common/warehouse")
def warehouse():
    """Store of two floors with wide doors over each other, a hoist under the gable, jars and bales before it"""
    w, d, h = 7.8, 4.3, 4.0
    f = [hole(x, 0.05, 1.5, 1.85, "door") for x in (-2.3, 2.3)] + [hole(0, 2.35, 1.2, 1.35, "door")] + [hole(x, 2.6, 0.5, 0.6) for x in (-3.0, -1.6, 1.6, 3.0)]
    o = shell(w, d, h, S.lime, f, windows(w, 5, 2.6, (0.5, 0.55)), windows(d, 2, 2.6, (0.5, 0.55)), windows(d, 2, 2.6, (0.5, 0.55)), band=(0.5, S.travertine), trim=M.oak, seed=61, top=False) + gabled(w, d, h, 1.7, S.lime, 0.40, 0.3, S.tile, M.oak, 62)
    o += hoist(0, -d / 2, 4.35) + [q for i in range(5) for q in jar(-0.9 + 0.5 * i, -2.75 - 0.2 * (i % 2), 0.7)] + [box((0.9, 0.6, 0.5), (3.3, -2.7, 0), M.linen, 0.08), box((0.8, 0.55, 0.45), (3.25, -2.7, 0.5), M.wool, 0.08)] + barrel(-3.4, -2.7, 0.75) + barrel(-2.8, -2.8, 0.75)
    return o + person(1.9, -2.9, 30, S.red)


@model("common/warehouse@3")
def brick_warehouse():
    """Row of brick stores with stepped gables to the water, a hoist in each"""
    o = []
    for i in range(3):
        x, h = (i - 1) * 2.75, (5.0, 5.6, 4.8)[i]
        m = (S.colonialbrick, S.white, S.colonialbrick)[i]
        f = [hole(0, 0.05, 1.15, 1.7, "door"), hole(0, 2.1, 0.85, 1.1, "door"), hole(0, 3.5, 0.8, 1.0, "door")] + [hole(s * 0.9, z, 0.45, 0.75) for s in (1, -1) for z in (2.3, 3.7)]
        t = shell(2.7, 4.6, h, m, f, windows(2.7, 2, 2.3, (0.45, 0.7)), (), (), trim=S.travertine, seed=63 + i, top=False, band=(0.35, S.travertine)) + place(gabled(4.6, 2.7, h, 1.9, m, 0.02, 0.0, S.slateroof, None, 64, 0.12, S.slateroof, step=0), (0, 0, 0), 90)
        for k in range(4): t.append(box((2.75 - 0.66 * k, 0.28, 0.50), (0, -2.32, h - 0.05 + 0.50 * k), m, 0.02)); t.append(box((2.80 - 0.66 * k, 0.34, 0.08), (0, -2.32, h + 0.42 + 0.50 * k), S.travertine))
        o += place(t + hoist(0, -2.35, h + 0.9), (x, 0, 0))
    return o + barrel(-3.3, -3.0, 0.75) + barrel(-2.7, -3.1, 0.75) + [box((1.2, 0.8, 0.7), (0.9, -3.0, 0), M.oak, 0.03)] + person(2.1, -3.0, 20, S.blue)


if __name__ == "__main__":
    import family
    family.main("harbour", MODELS)

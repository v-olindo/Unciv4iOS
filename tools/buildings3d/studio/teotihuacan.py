"""Mesoamerica of Teotihuacan: platforms of slope and framed panel, white stucco with a red foot, compounds of many families around patios with pillared porches, battlements like steps on flat roofs, painted walls. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
import random
from craft import L, box, carve, face, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle, within
from timber import *
from masonry import *
from storeys import *
from aksum import yard_of
from sanchi import merlons
import masonry

MODELS = {}
masonry.EXTRA.update({"stuccowhite": ("plaster", (1.10, 1.05, 0.96), PLAIN), "teored": ("plaster", (0.68, 0.20, 0.15), PLAIN), "jade": ("plaster", (0.26, 0.58, 0.48), PLAIN), "maize": ("plaster", (0.96, 0.74, 0.28), PLAIN), "stuccowall": ("plaster", (1.08, 1.00, 0.88), WALL), "volcanic": ("rubble", (0.60, 0.54, 0.52), PLAIN)})


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = out_on_the_land(name, make)
        return make
    return register


def tier(w, d, h, z=0.0, slope_=0.42, framed=True, foot=True, signs=0):
    """Slope of red stucco, on it an upright panel in a white frame that stands out over it"""
    a = h * 0.42 if framed else h
    k = 1 - 2 * a * slope_ / max(w, d)
    o = [box((w, d, a + (1.0 if foot else 0)), (0, 0, z - (1.0 if foot else 0)), S.teored, taper=k if not foot else 1 - (1 - k) * 0.9)]
    if framed:
        pw, pd, t = w - 2 * a * slope_ + 0.26, d - 2 * a * slope_ + 0.26, 0.15
        q = h - a
        o.append(box((pw, pd, q), (0, 0, z + a), S.stuccowhite, 0.02))
        if L.fine:
            # The field lies deeper than its frame: painted on, as the frame is what casts the shadow
            for turn, ww, dd in ((0, pw, pd), (90, pd, pw), (180, pw, pd), (270, pd, pw)):
                e = 0.012 if turn % 180 else 0.0         # where two frames meet at a corner their faces must not share a plane
                part = [box((ww - 0.5, 0.05, q - 0.34), (0, -dd / 2 + 0.005, z + a + 0.17), S.teored), box((ww + 0.10 - 2 * e, 0.10, 0.13 + e), (0, -dd / 2 - 0.02 + e, z + h - 0.125), S.stuccowhite), box((ww + 0.10 - 2 * e, 0.10, 0.13 + e), (0, -dd / 2 - 0.02 + e, z + a - 0.01 - e), S.stuccowhite)] + [box((0.16, 0.09, q - 0.02), (s * (ww / 2 - 0.075 + e), -dd / 2 - 0.02 + e, z + a + 0.01), S.stuccowhite) for s in (1, -1)]
                if signs and (turn == 0 or L.high): part += [move(lathe([(q * 0.17, 0), (q * 0.13, 0.09), (0, 0.10)], (S.jade, S.maize)[i % 2], L(16, 7, 5), "sign"), (((i + 0.5) / signs - 0.5) * (ww - 0.7), -dd / 2 - 0.02, z + a + q / 2), tilt=(90, 0)) for i in range(signs) if abs(((i + 0.5) / signs - 0.5) * (ww - 0.7)) > 1.1 or ww < 5]
                o += slight(place(part, (0, 0, 0), turn))
    return o


def stairs(w, y, h, run, steps=6, z=0.0, rails=True):
    """Steep stair between two sloping walls. [y]: the edge it climbs to"""
    o = flight(w, h, steps, y, run / steps, S.stuccowhite, z)
    if rails:
        for s in (1, -1):
            for_ = [(s * (w / 2 + 0.18) - 0.17, y - run - 0.12, z - 0.3), (s * (w / 2 + 0.18) + 0.17, y - run - 0.12, z - 0.3), (s * (w / 2 + 0.18) + 0.17, y + 0.05, z - 0.3), (s * (w / 2 + 0.18) - 0.17, y + 0.05, z - 0.3)]
            top = [(for_[0][0], for_[0][1], z + 0.20), (for_[1][0], for_[1][1], z + 0.20), (for_[2][0], for_[2][1], z + h + 0.12), (for_[3][0], for_[3][1], z + h + 0.12)]
            o += [face([for_[0], for_[1], top[1], top[0]], S.teored), face([for_[1], for_[2], top[2], top[1]], S.teored), face([for_[3], for_[0], top[0], top[3]], S.teored), face([top[0], top[1], top[2], top[3]], S.stuccowhite)]
    return o


def serpent(x, y, z, r=0.32, turn=0.0):
    """Head of the feathered serpent: a jaw, a collar of feathers"""
    if not L.fine: return []
    return place(slight([box((r * 1.1, r * 1.9, r * 0.9), (0, -r * 0.8, -r * 0.45), S.jade, r * 0.18, taper=0.8), box((r * 1.0, r * 0.7, r * 0.3), (0, -r * 1.7, -r * 0.75), S.stuccowhite), move(lathe([(r * 1.25, 0), (r * 1.0, r * 0.22), (r * 0.4, r * 0.25)], S.maize, L(20, 8, 5), "collar", smooth=False), (0, 0.06, 0), tilt=(90, 0))]), (x, y, z), turn)


def almenas(w, d, z, count, material=None, sides=True, size=(0.62, 0.20, 0.62)):
    o = merlons(w, z, material or S.stuccowhite, count, -d / 2 + 0.10, size)
    if sides and not Plain.on:
        k = max(1, round(count * d / w))
        for a in (90, 270): o += place(merlons(d, z, material or S.stuccowhite, k, -w / 2 + 0.10, size), (0, 0, 0), a)
    return o


def hall(w, d, h=2.1, z=0.0, seed=1, pillars=2, deep=1.15, crown=True, doors=(0.0,), foot=True, mural=True, wall=None, life=False):
    """Room behind a porch of square pillars: white over a red foot, thick lintel, flat roof"""
    wall = wall or S.stuccowall
    y = -d / 2 + deep
    o = place(shell(w, d - deep, h, wall, [hole(x, 0.03, 0.95, h * 0.74, "door") for x in doors], (), (), (), band=(0.7, S.teored), z=z, foot=foot, seed=seed, top=False), (0, deep / 2, 0))
    o += [box((0.25, deep - 0.02, h + (0.6 if foot else 0)), (s * (w / 2 - 0.13), -d / 2 + deep / 2, z - (0.6 if foot else 0)), wall) for s in (1, -1)]
    o += [box((w + 0.05, deep + 0.05, 0.14 + (0.6 if foot else 0)), (0, -d / 2 + deep / 2 - 0.02, z - (0.6 if foot else 0)), S.teored)]
    for i in range(pillars):
        x = ((i + 1) / (pillars + 1) - 0.5) * (w - 0.3)
        o += [box((0.34, 0.34, h), (x, -d / 2 + 0.22, z), wall, 0.02)] + ([box((0.37, 0.37, 0.62), (x, -d / 2 + 0.22, z), S.teored)] if L.fine else [])
    o += [box((w + 0.14, d + 0.14, 0.34), (0, 0, z + h), S.stuccowhite, 0.02)] + ([box((w + 0.17, d + 0.17, 0.11), (0, 0, z + h + 0.11), S.teored)] if L.fine else [])
    o += parapet(w, d, z + h + 0.34, 0.22, 0.20, S.stuccowhite, S.floor)
    if crown: o += almenas(w, d, z + h + 0.54, max(3, round(w / 0.95)))
    if mural and L.fine and not Plain.on:                 # priests in profile, scattering seeds
        for s in (1, -1):
            x = s * (w * 0.31)
            o += slight([box((0.34, 0.04, 0.72), (x, y - 0.015, z + 0.78), S.jade), box((0.17, 0.05, 0.24), (x, y - 0.02, z + 1.46), M.clay), box((0.46, 0.05, 0.20), (x, y - 0.02, z + 1.66), S.maize), box((0.16, 0.05, 0.13), (x - s * 0.28, y - 0.02, z + 1.15), S.maize)])
    if life: o += on_roof(w - 0.4, d - 0.4, z + h + 0.40, seed, False)
    return o


def maya_hut(w=4.3, d=2.9, seed=1, low=False):
    """Hut with round ends: poles bound side by side, a steep roof of palm"""
    h = 1.65
    o = []
    if L.fine:
        n = L(54, 18, 8)
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            x, y = math.copysign(abs(math.cos(a)) ** 0.62, math.cos(a)) * w / 2, math.copysign(abs(math.sin(a)) ** 0.62, math.sin(a)) * d / 2
            ring.append((x, y))
        body = grid([[Vector((x * 0.99, y * 0.99, zz)) for x, y in ring] for zz in (-1.0, 0.0, 0.55, h)], M.wattle, "hut", closed=True); o.append(paint(body, dirty(h, seed, 0.5, 0.25)))
        o.append(grid([[Vector((x * k, y * k, zz)) for x, y in ring] for k, zz in ((1.05, -1.0), (1.05, 0.34), (0.98, 0.36))], S.volcanic, "foot", closed=True, smooth=False))
    else: o.append(box((w * 0.94, d * 0.94, h + 1.0), (0, 0, -1.0), M.wattle))
    return o + doorway(-d / 2 - 0.02, 0.85, 1.4) + thatch(w * 1.32, d * 1.45, h - 0.12, h + 2.25, ridge=w * 0.42, power=2.8, courses=2 if not Plain.on else 1, seed=seed, sooty=False, belly=0.0)


@model("Mesoamerica/cottage@=1", "works/Mesoamerica/cottage@=1")
def cottage(): return maya_hut(4.2, 2.8, 3) + jar(1.9, -1.9, 0.65) + jar(2.35, -1.6, 0.5) + basket(-1.9, -1.9, 0.33)


@model("Mesoamerica/house@=1", "works/Mesoamerica/house@=1")
def house(): return hall(4.6, 3.4, 2.0, 0, 7, 2, 1.05, life=True) + jar(-2.7, -2.0, 0.65) + basket(2.6, -2.0, 0.32)


def maguey(x, y, r=0.5, z=0.0):
    """Agave"""
    if not L.fine: return []
    n = L(14, 7, 0)
    return slight([pole((x, y, z), (x + math.cos(2.4 * i) * r * (0.55 + 0.45 * (i % 3) / 2), y + math.sin(2.4 * i) * r * (0.55 + 0.45 * (i % 3) / 2), z + r * (1.5 - 0.35 * (i % 3))), r * 0.13, S.jade, 0.01, sides=L(6, 3, 3), cap=False) for i in range(n)])


@model("Mesoamerica/villa@=1", "works/Mesoamerica/villa@=1")
def villa():
    """Hall on a platform of slope and panel, a hut of thatch for cooking beside it"""
    o = tier(5.0, 4.0, 1.0) + stairs(1.5, -1.95, 1.0, 0.9, 4) + place(hall(4.0, 3.0, 1.95, 1.0, 11, 2, 1.0, foot=False), (0, 0.2, 0))
    with Plain(): o = place(o, (-0.9, 0.4, 0)) + place(maya_hut(2.6, 2.0, 12), (3.1, 0.1, 0), 20)
    return o + maguey(2.2, -2.1, 0.5) + maguey(3.3, -2.0, 0.42)


@model("Mesoamerica/row@=1")
def row():
    """Workshops of knappers of obsidian and of potters along a street"""
    o = place(hall(3.1, 3.2, 2.0, 0, 21, 1, 1.05, mural=False, life=True), (-3.0, 0.2, 0)) + place(hall(2.9, 3.2, 2.7, 0, 22, 2, 1.05), (0.05, 0.2, 0)) + place(hall(3.1, 3.2, 2.0, 0, 23, 1, 1.05, mural=False, life=True), (3.1, 0.2, 0))
    if L.fine: o += slight([lumps(box((0.16, 0.12, 0.10), (-3.6 + 0.24 * i, -2.1 - 0.12 * (i % 3), 0), M.dark, 0.02), 0.03, 0.1, i) for i in range(6)])
    return o + jar(2.6, -2.1, 0.55) + jar(3.1, -2.3, 0.65) + jar(3.6, -2.05, 0.5) + basket(0.9, -2.1, 0.3) + person(-2.6, -2.6, 20, S.maize) + person(1.6, -2.6, 320, M.linen) + person(-0.9, -2.3, 200, S.teored)


@model("Mesoamerica/courtyard@=1")
def courtyard():
    """Compound of several families behind one wall: four halls on platforms around a sunken patio with an altar"""
    w, d = 9.6, 8.0
    o = [paint(box((w, d, 1.35), (0, 0, -1.0), S.floor), lambda p, n: 1 + 0.08 * speckle(p, 1.3, 31))]
    o += place(hall(4.6, 2.7, 2.1, 0.35, 32, 2, 1.0, foot=False), (0, 2.55, 0))
    with Plain():
        for s in (1, -1): o += place(hall(3.4, 2.4, 1.9, 0.35, 33 + s, 2, 0.95, foot=False), (s * 3.55, -0.1, 0), -s * 90)
        for s in (1, -1): o += place(shell(3.2, 1.3, 2.0, S.stuccowall, (), (), (), (), band=(0.7, S.teored), seed=36 + s, top=False) + parapet(3.2, 1.3, 2.0, 0.25, 0.2, S.stuccowhite) + almenas(3.2, 1.3, 2.22, 3), (s * 2.95, -3.25, 0))
    o += [box((2.8, 0.34, 0.34), (0, -3.25, 2.0), S.stuccowhite)] + place(tier(1.3, 1.3, 0.62, 0.35, foot=False), (0, -0.3, 0)) + hearth(0, -0.3, 0.01) + [lathe([(0.20, 0.97), (0.14, 1.08), (0, 1.35)], M.fire, L(12, 6, 4), "fire", (0, -0.3, 0))]
    return o + person(-1.2, -1.5, 30, M.linen, z=0.35) + person(1.2, -1.3, 300, S.maize, z=0.35) + person(0.3, -4.5, 10, S.teored) + jar(1.6, 0.7, 0.5, 0.35)


@model("Mesoamerica/tenement@=1")
def tenement():
    """House of two floors, the upper one set back behind a terrace"""
    o = hall(7.0, 4.2, 2.1, 0, 41, 4, 1.15, crown=False, doors=(-1.9, 0.0, 1.9)) + place(hall(4.6, 2.5, 1.9, 2.48, 42, 2, 0.85, foot=False, mural=False), (0, 0.7, 0)) + almenas(7.0, 4.2, 2.64, 7, sides=False)
    return o + awning(-2.5, 0.2, 2.5, 1.5, 1.6, 1.35, M.cloth) + banner(0, -2.2, 2.35, 0.9, 1.1) + jar(3.4, -2.6, 0.7) + jar(-3.3, -2.6, 0.55) + person(1.6, -2.9, 20, S.maize) + person(-1.2, -2.9, 330, M.linen)


W = 10.81


@model("Mesoamerica/wall@=1")
def wall():
    """Slope and panel as long as the town, steps on its crown"""
    h, t = 3.7, 2.4
    prof = [(-t / 2 - 0.85, -3.0), (-t / 2 - 0.85, 0.0), (-t / 2 - 0.30, 1.55)]
    o = []
    for (a, b), m in zip(zip(prof, prof[1:]), (S.volcanic, S.volcanic)):
        n = L(10, 2, 1); o.append(paint(grid([[Vector((-W / 2 + W * k / n, *p)) for k in range(n + 1)] for p in (a, b)], m, "slope", smooth=False), dirty(2, 51, 0.6, 0.2)))
    o += [box((W, t + 0.8, h - 1.55), (0, 0.0, 1.55), S.stuccowhite), box((W, t, 4.55), (0, 0.2, -3.0), S.stuccowhite), box((W, 0.06, h - 2.15), (0, -t / 2 - 0.405, 1.86), S.teored)]
    if L.fine:
        o += [box((0.30, 0.10, h - 1.56), (x, -t / 2 - 0.42, 1.55), S.stuccowhite) for x in (-W / 2 + 0.15, 0, W / 2 - 0.15)] + slight([move(lathe([(0.30, 0), (0.24, 0.08), (0, 0.09)], (S.jade, S.maize)[i % 2], L(18, 8, 5), "sign"), (((i + 0.5) / 6 - 0.5) * W, -t / 2 - 0.43, 2.63), tilt=(90, 0)) for i in range(6)])
    o += [box((W, 0.34, 0.30), (0, -t / 2 - 0.20, h), S.stuccowhite), box((W, 0.38, 0.12), (0, -t / 2 - 0.22, h + 0.02), S.teored)] + merlons(W, h + 0.28, S.stuccowhite, 8, -t / 2 - 0.20, (0.95, 0.26, 0.85))
    return within(o, W / 2)


@model("Mesoamerica/tower@=1")
def tower(): return tier(4.2, 4.2, 2.2, signs=3) + tier(3.3, 3.3, 1.9, 2.2, foot=False) + hall(2.5, 2.4, 1.6, 4.1, 55, 1, 0.7, foot=False, mural=False)


@model("Mesoamerica/gate@=1")
def gate():
    """Two platforms with guardrooms, a lintel with the storm god's goggles between them"""
    o = []
    for s in (1, -1): o += place(tier(3.5, 3.3, 2.1, signs=2) + tier(2.8, 2.7, 1.7, 2.1, foot=False) + hall(2.3, 2.1, 1.5, 3.8, 57 + s, 1, 0.65, foot=False, mural=False), (s * 3.45, 0, 0)) + banner(s * 3.45, -1.72, 3.9, 1.0, 1.9) + serpent(s * 2.2, -1.75, 1.3, 0.40)
    o += [box((4.2, 1.5, 0.62), (0, 0, 3.35), S.stuccowhite, 0.03), box((4.0, 1.54, 0.22), (0, 0, 3.55), S.teored)] + merlons(3.8, 3.96, S.stuccowhite, 4, -0.55, (0.72, 0.24, 0.66))
    if L.fine: o += slight([move(lathe([(0.34, 0), (0.34, 0.10), (0.18, 0.12), (0.18, 0.02)], S.jade, L(20, 9, 5), "goggle"), (x, -0.76, 3.68), tilt=(90, 0)) for x in (-0.45, 0.45)]) + [box((3.3, 0.12, 0.5), (0, -0.2, 2.9), M.bark)]
    return o


def pyramid(w, d, tiers, h, seed=1, top=None, crown=True, signs=0, step=None):
    """[tiers] of slope and panel, a stair up the front, a temple on them"""
    step = step or 0.62
    o, n = [], tiers
    each = h / n
    for i in range(n):
        ww, dd = w - 2 * step * i * 1.45, d - 2 * step * i * 1.15
        o += place(tier(ww, dd, each, each * i, foot=i == 0, signs=signs if i % 2 == 0 else 0), (0, 0.35 * i * step, 0))
    run = h * 0.66
    yy = -d / 2 + 2 * step * 0.35 * (n - 1) + 0.9
    o += stairs(w * 0.25, yy, h, yy + d / 2 + 0.95, L(16, 9, 3))
    return o


@model("Mesoamerica/temple@=1")
def temple():
    """Temple of the Feathered Serpent: five tiers of slope and panel with serpents' heads, braziers, a shrine with a tall roof"""
    o = pyramid(9.4, 9.0, 5, 5.0, 61, signs=7)
    o = place(o, (0, 0.6, 0))
    for i in range(3 if L.fine else 0):
        for s in (1, -1): o += serpent(s * (1.55), -3.95 + i * 1.02 + 0.55, 0.55 + i * 1.0, 0.30)
    t = hall(3.3, 2.4, 1.75, 5.0, 62, 2, 0.85, foot=False, mural=False, crown=False) + [box((2.9, 1.0, 0.95), (0, 0.45, 7.3), S.teored, taper=0.92), box((3.0, 0.9, 0.2), (0, 0.45, 8.2), S.stuccowhite)] + place(merlons(2.9, 8.38, S.maize, 5, 0, (0.5, 0.2, 0.55)), (0, 0.45, 0))
    o += place(t, (0, 1.9, 0))
    for s in (1, -1): o += [lathe([(0.32, 0), (0.22, 0.32), (0.42, 0.68), (0.36, 0.72), (0, 0.66)], S.volcanic, L(20, 8, 5), "brazier", (s * 2.3, -5.0, 0)), lathe([(0.22, 0.66), (0.16, 0.85), (0, 1.25)], M.fire, L(12, 6, 4), "fire", (s * 2.3, -5.0, 0))]
    return o + person(0.5, -5.5, 20, S.jade) + person(-0.8, -5.3, 320, M.linen)


@model("Mesoamerica/palace@=1")
def palace():
    """Avenue of the Dead on one stage: a pyramid of four tiers, before it the palace of the quetzal butterfly with its porches around a patio, platforms along both sides"""
    w, d, lift = 22.4, 18.4, 1.7
    o = tier(w + 0.9, d + 0.9, lift, signs=14) + [paint(box((w - 0.9, d - 0.9, 0.08), (0, 0, lift - 0.03), S.slab), lambda p, n: 1 + 0.08 * speckle(p, 2.0, 71))] + stairs(4.8, -d / 2 + 0.2, lift, 2.0, 6)
    t = place(pyramid(9.6, 7.4, 4, 4.8, 72, signs=5) + place(hall(4.6, 2.6, 2.1, 4.8, 73, 3, 0.9, foot=False, mural=False), (0, 1.7, 0)) + place(merlons(4.4, 7.7, S.maize, 6, 0, (0.55, 0.2, 0.55)), (0, 1.9, 0)), (0, 4.6, 0))
    for s in (1, -1):
        t += place(tier(5.4, 3.6, 0.9, 0, foot=False) + hall(4.9, 3.0, 2.3, 0.9, 74 + s, 4, 1.1, foot=False, doors=(-1.2, 1.2)) + stairs(1.5, -1.75, 0.9, 0.7, 3, rails=False), (s * 8.6, 2.5, 0), -s * 90)
        with Plain(): t += place(tier(4.2, 2.8, 0.7, 0, foot=False) + hall(3.8, 2.4, 2.0, 0.7, 77 + s, 3, 0.9, foot=False, doors=(0.0,)), (s * 8.9, -4.1, 0), -s * 90)
    t += place(tier(2.3, 2.3, 0.9, 0, foot=False), (0, -2.5, 0)) + [lathe([(0.30, 0.9), (0.22, 1.1), (0, 1.7)], M.fire, L(14, 6, 4), "fire", (0, -2.5, 0))]
    for s in (1, -1): t += serpent(s * 1.75, 0.5, 0.55, 0.42) + place(standard(0, 0, 8.0, 1.25, 2.9), (s * 3.4, -7.3, 0)) + maguey(s * 5.2, -6.3, 0.6)
    for x, y, a, m in ((-1.6, -4.6, 20, S.jade), (1.5, -4.9, 300, S.maize), (3.3, -1.2, 140, M.linen), (-0.2, -6.9, 10, S.teored)): t += person(x, y, a, m)
    return o + place(t, (0, 0, lift + 0.04))


@model("Mesoamerica/market@=1")
def market():
    """Market on a plaza: cloths on poles, maize, peppers, feathers, obsidian"""
    o = [paint(box((9.6, 7.6, 1.12), (0, 0, -1.0), S.floor), lambda p, n: 1 + 0.10 * speckle(p, 1.3, 91))] + place(hall(6.6, 2.2, 2.0, 0.1, 92, 5, 1.2, foot=False, doors=(-2.0, 0.0, 2.0)), (0, 2.5, 0))
    for i, (x, y) in enumerate(((-3.5, -0.2), (-1.2, -0.5), (1.2, -0.3), (3.6, -0.5), (-2.4, -2.5), (0.0, -2.7), (2.5, -2.5))):
        o += awning(x, y, 0.1, 1.8, 1.25, 1.65, (M.cloth, S.palmmat, M.linen, S.maize, M.cloth2, S.teored, S.palmmat)[i])
        if L.fine: o += [box((1.5, 0.95, 0.05), (x, y, 0.12), S.palmmat)] + [q for j in range(2) for q in basket(x - 0.35 + 0.7 * j, y, 0.22, 0.14, (S.maize, S.teored, S.jade)[(i + j) % 3])]
    return o + person(-0.2, -1.5, 30, M.linen, z=0.1) + person(2.6, -1.4, 200, S.teored, z=0.1) + person(-3.3, -1.5, 100, S.jade, z=0.1)


@model("works/Mesoamerica/post@=1")
def post():
    with Plain(): return market()


@model("Mesoamerica/library@=1")
def library():
    """House of the scribes: a painted hall on a platform, slabs with the count of days before it"""
    o = tier(6.6, 4.6, 1.0, signs=6) + stairs(2.0, -2.2, 1.0, 0.95, 4) + place(hall(5.6, 3.3, 2.1, 1.0, 101, 3, 1.15, foot=False, doors=(-1.3, 1.3)), (0, 0.3, 0))
    for s in (1, -1):
        o.append(box((0.85, 0.24, 2.0), (s * 2.5, -3.5, -0.3), S.stuccowhite, 0.05))
        if L.fine: o += slight([box((0.24, 0.03, 0.16), (s * 2.5 + (k % 2 - 0.5) * 0.34, -3.63, 0.25 + 0.23 * (k // 2)), (S.teored, M.dark, S.jade)[k % 3]) for k in range(10)])
    return o + maguey(-4.0, -1.4, 0.55) + maguey(4.0, -1.0, 0.5) + person(0.6, -3.9, 20, M.linen) + person(-0.6, -4.1, 330, S.jade)


@model("Mesoamerica/granary@=1")
def granary():
    """Bins for maize, shaped like jars, of clay and straw, and one of poles on feet"""
    o = yard_of(4.2, 0.72, 111)
    for i, (x, y) in enumerate(((-2.2, 0.8), (0.1, 1.2), (-1.0, -0.9))):
        r, h = 0.95, 2.1 + 0.15 * i
        b = lathe([(r * 0.7, -0.1), (r * 1.0, h * 0.35), (r * 0.95, h * 0.65), (r * 0.55, h * 0.9), (r * 0.5, h)] if L.fine else [(r * 0.8, 0), (r, h * 0.5), (r * 0.5, h)], S.stuccowhite, L(32, 12, 6), "bin"); paint(b, dirty(h, 112 + i, 0.6, 0.25))
        o += place([b] + thatch(1.9, 1.9, h - 0.1, h + 0.85, courses=1, thick=0.2, belly=0.02, seed=113 + i, sooty=False) + ([box((0.4, 0.08, 0.42), (0, -r * 0.99, h * 0.45), M.dark), lathe([(r * 1.0, h * 0.18), (r * 1.02, h * 0.28)], S.teored, L(32, 12, 6), "band")] if L.fine else []), (x, y, 0), 15 * i)
    o += place([box((1.9, 1.5, 1.5), (0, 0, 0.5), M.wattle)] + [pole((a * 0.85, b * 0.65, -0.3), (a * 0.85, b * 0.65, 0.55), 0.09, M.bark, sides=L(8, 4, 3)) for a in (1, -1) for b in (1, -1)] + gable_thatch(1.9, 2.2, 1.9, 3.1, 115, 0.24, 1), (2.5, 0.1, 0), -12)
    return o + basket(0.9, -1.9, 0.34, 0, S.maize) + basket(1.5, -2.1, 0.28, 0, S.maize) + person(0.2, -2.2, 40, M.linen)


@model("works/Mesoamerica/barn@=1")
def farm():
    o = yard_of(4.6, 0.86, 120) + place(maya_hut(4.2, 2.8, 121), (-1.0, 1.4, 0), 5) + place(maya_hut(2.6, 2.0, 122), (2.9, 0.6, 0), 60)
    b = lathe([(0.55, -0.1), (0.9, 0.8), (0.55, 1.8)], S.stuccowhite, L(28, 9, 5), "bin", (0.9, -1.6, 0))
    return o + [b] + place(thatch(1.7, 1.7, 1.7, 2.5, courses=1, thick=0.2, seed=124, sooty=False), (0.9, -1.6, 0)) + maguey(-3.3, -1.4, 0.5) + maguey(-2.4, -2.2, 0.45) + person(-0.5, -1.9, 200, M.linen)


@model("works/Mesoamerica/byre@=1")
def turkeys():
    """No cattle here: turkeys and dogs in a fold of stakes beside the hut"""
    o = yard_of(4.3, 0.80, 130) + place(maya_hut(4.4, 2.6, 131), (-0.3, 1.4, 0)) + hurdle([(-2.9, -0.6), (-3.1, -2.0), (-1.2, -2.9), (1.2, -2.9), (2.9, -1.7)], 0.7, 132)
    if L.fine:
        for i, (x, y) in enumerate(((-1.6, -1.3), (-0.7, -2.0), (0.5, -1.4), (1.5, -1.9))): o += slight([lathe([(0.0, 0.18), (0.22, 0.34), (0.20, 0.52), (0, 0.60)], M.bark, L(12, 6, 4), "bird", (x, y, 0.05), oval=1.5), pole((x, y - 0.25, 0.48), (x, y - 0.38, 0.78), 0.05, S.teored, sides=L(6, 3, 3)), box((0.34, 0.06, 0.34), (x, y + 0.32, 0.38), M.dark, tilt=(-20, 0))])
    return o + person(2.3, -0.6, 200, M.linen)


@model("works/Mesoamerica/fort@=1")
def fort():
    """Square platform of slope and panel, steps on its rim, a tower of two tiers, houses in the yard"""
    o, r, h = yard_of(7.5, 0.97, 140), 5.9, 2.3
    for k in range(4):
        for x, l in (((-3.65, 4.6), (3.65, 4.6)) if k == 0 else ((0, 11.9),)):
            seg = [box((l, 1.9, 1.1 + 1.0), (x, 0.0, -1.0), S.volcanic, taper=0.985), box((l, 1.5, h - 1.1), (x, 0.0, 1.1), S.stuccowhite), box((l - 0.5, 0.06, h - 1.55), (x, -0.76, 1.32), S.teored)] + place(merlons(l, h, S.stuccowhite, 3 if k == 0 else 6, -0.62, (0.9, 0.24, 0.72)), (x, 0, 0))
            o += place(place(seg, (0, -r, 0)), (0, 0, 0), 90 * k)
    for s in (1, -1): o += place([box((1.5, 1.9, 3.6), (0, 0, -0.5), S.stuccowhite, taper=0.94), box((1.56, 1.96, 0.3), (0, 0, 2.5), S.teored)] + merlons(1.5, 3.1, S.stuccowhite, 2, -0.7, (0.6, 0.22, 0.55)), (s * 1.95, -r, 0))
    o += [box((2.6, 1.0, 0.35), (0, -r, 2.55), S.stuccowhite)] + banner(0, -r - 0.52, 2.8, 0.9, 1.2)
    o += place(tier(4.2, 3.2, 1.1) + stairs(1.3, -1.55, 1.1, 0.8, 3) + place(hall(3.5, 2.3, 1.9, 1.1, 153, 2, 0.8, foot=False), (0, 0.1, 0)), (0, 2.9, 0)) + place(maya_hut(2.9, 2.1, 154), (-3.5, -0.6, 0), 70) + place(maya_hut(2.9, 2.1, 155), (3.5, -0.8, 0), -70)
    return o + hearth(0, -1.2, 0.6) + place(standard(0, 0, 6.6, 1.0, 2.2), (1.5, -2.4, 0)) + person(-0.9, -4.0, 20, S.teored) + person(0.9, -4.0, 340, S.jade)


if __name__ == "__main__":
    import family
    family.main("teotihuacan", MODELS)

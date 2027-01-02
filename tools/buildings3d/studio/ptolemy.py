"""Egypt of the Ptolemies and the Romans: white tower houses as at Karanis, temples behind pylons, walls of brick in waves. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
import random
from craft import L, box, carve, face, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle, within
from timber import *
from masonry import *
from storeys import *
from nile import pylon, sphinx

MODELS = {}


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = out_on_the_land(name, make)
        return make
    return register


def white(w, d, floors=1, **more): return flat_block(w, d, floors, 2.0, trim=M.pale, string=S.chalk, batter=0.020, **more)


def house_stair(x, y, h, turn=0.0, w=0.75): return stair(x, y, w, h, h * 0.95, 7, turn, S.claywall)


@model("Egypt/cottage@=1", "works/Egypt/cottage@=1")
def cottage(): return white(4.0, 3.0, seed=3, bays=2) + jar(2.5, -1.5, 0.75) + jar(2.9, -1.1, 0.55) + oven(-2.7, -0.9, 0.45)


@model("Egypt/house@=1", "works/Egypt/house@=1")
def house():
    """Tower house of two floors and a lower room with the stairs up to its roof"""
    return place(white(3.5, 3.5, 2, seed=5, bays=2, doors=(1,)), (-1.1, 0, 0)) + place(white(2.3, 2.9, 1, seed=6, bays=1, doors=(), head=False, sides=0), (1.9, 0.2, 0)) + place(stair(0, 0, 0.7, 2.0, 1.9, 7, 90, S.claywall), (2.5, -3.1, 0)) + jar(1.5, -1.7, 0.7)


@model("Egypt/villa@=1", "works/Egypt/villa@=1")
def villa():
    """House in a garden behind a wall, a porch of painted columns"""
    o = place(white(5.4, 2.7, 1, seed=8, bays=3, doors=(1,)), (0, 1.5, 0)) + place(white(2.4, 2.2, 1, seed=9, bays=1, doors=(), life=False, sides=0), (-1.2, 1.7, 2.1))
    for x in (-1.5, -0.5, 0.5, 1.5): o += column(x, -0.75, 0, 1.75, 0.13, S.ochre, "lotus", S.blue if L.fine else None)
    o += [box((3.6, 1.1, 0.18), (0, -0.40, 1.75), S.chalk, 0.03), box((3.64, 1.14, 0.08), (0, -0.40, 1.70), S.red)]
    for a, b in (((-3.6, -2.7), (-0.8, -2.7)), ((0.8, -2.7), (3.6, -2.7)), ((3.6, -2.7), (3.6, 1.6)), ((-3.6, 1.6), (-3.6, -2.7))): o += garden_wall(a, b)
    return o + pool(-2.1, -1.4, 1.1, 0.7, lip=0.16) + palm(2.6, -1.4, 4.0, 11) + palm(-3.0, -0.3, 3.4, 12) + person(0.3, -1.9, 10, M.linen)


def garden_wall(a, b, h=1.15, material=None):
    long = math.hypot(b[0] - a[0], b[1] - a[1]); turn = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    w = box((long + 0.2, 0.26, h + 1), (0, 0, -1.0), material or S.claywall, 0.05); paint(w, dirty(h, 7))
    return place([w, box((long + 0.25, 0.34, 0.10), (0, 0, h - 0.04), S.chalk, 0.03)], ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), turn)


@model("Egypt/row@=1")
def row():
    o = []
    for i, (x, w, f, d) in enumerate(((-2.8, 2.5, 2, 3.2), (-0.1, 2.9, 3, 3.5), (2.8, 2.7, 2, 3.1))):
        o += place(white(w, d, f, seed=14 + i, bays=2, doors=(i % 2,), sides=0, head=i == 1), (x, 0, 0))
    return o + awning(-2.9, -2.4, 0, 1.9, 1.2, 1.6, M.cloth) + awning(2.9, -2.3, 0, 1.9, 1.2, 1.6, S.palmmat) + basket(-3.1, -2.2, 0.28) + basket(-2.5, -2.3, 0.28, 0, S.red) + jar(2.6, -2.2, 0.6) + person(0.4, -2.8, 20, M.linen)


@model("Egypt/courtyard@=1")
def courtyard():
    yard = box((8.6, 7.8, 1.0), (0, 0, -0.95), S.floor); o = [paint(yard, lambda p, n: 1 + 0.12 * speckle(p, 1.3, 21))]
    o += place(white(8.2, 2.3, 1, seed=22, bays=5, doors=(1, 3)), (0, 2.6, 0)) + place(white(3.0, 2.1, 1, seed=23, bays=2, doors=(0,), sides=0, life=False), (2.2, 2.7, 2.15))
    for s in (1, -1): o += place(white(4.4, 1.9, 1, seed=24 + s, bays=3, doors=(1,), sides=0, head=False), (s * 3.2, -0.7, 0), -90 * s)
    o += garden_wall((-4.1, -3.5), (-0.9, -3.5), 1.5) + garden_wall((0.9, -3.5), (4.1, -3.5), 1.5) + place(pylon(1.0, 0.7, 2.1, S.chalk, 0.10, False), (-0.95, -3.5, 0)) + place(pylon(1.0, 0.7, 2.1, S.chalk, 0.10, False), (0.95, -3.5, 0))
    for x in (-2.0, -0.7, 0.7, 2.0): o += column(x, 1.0, 0, 1.75, 0.12, S.ochre, "lotus", S.red if L.fine else None)
    return o + [box((4.8, 0.85, 0.16), (0, 1.15, 1.75), S.chalk, 0.03)] + pool(0, -0.8, 1.7, 1.0, lip=0.18) + palm(-1.5, -2.1, 3.8, 26) + person(1.2, -2.0, 330, M.linen)


@model("Egypt/tenement@=1")
def tenement():
    """White tower of four floors, its corners a little higher, washing and shade on the roof"""
    o = white(5.0, 4.3, 4, seed=31, bays=3, doors=(1,), sides=2)
    for s in (1, -1):
        for q in (1, -1): o.append(box((0.5, 0.5, 0.85), (s * 2.12, q * 1.80, 8.0), S.claywall, 0.06, taper=0.8))
    return o + place(white(2.0, 2.6, 1, seed=33, bays=1, doors=(0,), sides=0, head=False, life=False), (3.3, 0.4, 0)) + awning(-0.9, -2.8, 0, 2.2, 1.2, 1.6, M.cloth) + jar(0.9, -2.5, 0.75) + basket(-1.0, -2.7, 0.3)


W = 10.81


@model("Egypt/wall@=1")
def wall():
    """Brick laid in courses that hang through, whitewashed along the foot, round battlements and painted shields"""
    from nile import rampart
    h = 4.8
    o = rampart(W, h, 2.4, 41, 0.16, S.sandbrick)
    o += [box((W, 0.18, 0.16), (0, -1.16, h - 0.35), S.red), box((W, 0.2, 0.24), (0, -1.18, h - 0.19), S.chalk)]
    if not L.fine: return o + [box((W, 0.5, 0.6), (0, -0.95, h), S.chalk)]
    for i in range(7): x = ((i + 0.5) / 7 - 0.5) * W; o.append(lathe([(0.50, h - 0.05), (0.48, h + 0.45), (0.32, h + 0.74), (0, h + 0.84)], S.chalk, L(16, 7, 5), "merlon", (x, -0.95, 0), oval=0.6))
    return within(o, W / 2)


import masonry      # noqa: E402
masonry.EXTRA["sandbrick"] = ("plaster", (0.94, 0.76, 0.54), PLAIN)


@model("Egypt/tower@=1")
def tower():
    o = pylon(4.2, 4.2, 5.9, S.sandbrick, 0.12)
    for t in range(4):
        side = [lathe([(0.34, 6.35), (0.32, 6.72), (0.20, 6.95), (0, 7.02)], S.chalk, L(16, 7, 4), "merlon", (x, -1.72, 0), oval=0.7) for x in (-1.2, 0.0, 1.2)] if L.fine else [box((3.6, 0.4, 0.5), (0, -1.7, 6.4), S.chalk)]
        if L.fine: side += [box((0.42, 0.2, 0.7), (0, -1.94, 4.0), M.dark), box((0.7, 0.24, 0.14), (0, -1.93, 4.7), S.chalk)]
        o += place(side, (0, 0, 0), 90 * t)
    return o


@model("Egypt/gate@=1")
def gate():
    """Pylon of the town: figures painted on both towers, masts, the winged sun over the door"""
    o = []
    for s in (1, -1):
        t = pylon(3.9, 3.2, 6.6, S.sand, 0.13)
        if L.fine:
            for x, c, c2 in ((-0.75, S.red, S.blue), (0.55, S.green, S.ochre)): t += painted_figure(x, 1.5, 3.2, 6.6, 0.13, c, c2)
        t += [pole((s * 1.55, -1.85, -0.5), (s * 1.55, -1.70, 8.8), 0.11, M.oak, 0.07, sides=L(10, 5, 3))] + banner(s * 1.55 - s * 0.48, -1.74, 8.6, 0.85, 1.9)
        o += place(t, (s * 3.3, 0, 0))
    o += [box((3.3, 2.5, 0.95), (0, 0, 3.75), S.sand, 0.03), box((3.4, 2.65, 0.14), (0, 0, 3.72), S.red), box((3.5, 2.8, 0.36), (0, 0, 4.7), S.sand, taper=1.06)]
    if L.fine:
        o += [move(lathe([(0.42, 0), (0.37, 0.09), (0, 0.14)], S.gold, L(28, 12, 6), "sun"), (0, -1.27, 4.24), tilt=(90, 0))] + [box((1.1, 0.05, 0.20), (s * 0.86, -1.30, 4.16), S.blue) for s in (1, -1)] + [box((1.15, 0.12, 3.3), (s * 1.34, 1.5, 0.02), M.oak, 0.02, turn=s * 82) for s in (1, -1)]
    return o


def painted_figure(x, z, d, h, lean, robe, other, size=1.0):
    """Man or god in profile on a leaning wall"""
    front = lambda q: -d / 2 * (1 - lean * (q + 3) / (h + 3)) - 0.01
    tilt = (-math.degrees(math.atan(d / 2 * lean / (h + 3))), 0)
    k = size
    return slight([box((0.42 * k, 0.06, 1.25 * k), (x, front(z), z), robe, tilt=tilt), box((0.26 * k, 0.06, 0.36 * k), (x, front(z + 1.28 * k), z + 1.28 * k), M.skin, tilt=tilt), box((0.34 * k, 0.07, 0.34 * k), (x - 0.02, front(z + 1.62 * k), z + 1.60 * k), other, tilt=tilt), box((0.62 * k, 0.08, 0.10 * k), (x + 0.22 * k, front(z + 0.95 * k), z + 0.95 * k), M.skin, tilt=(tilt[0], -12)), box((0.06, 0.08, 1.7 * k), (x + 0.52 * k, front(z), z), S.gold, tilt=tilt)])


def obelisk(x, y, h=5.2, z=0.0):
    return [box((1.0, 1.0, 0.5), (x, y, z), S.granite, 0.05), box((0.62, 0.62, h), (x, y, z + 0.5), S.granite, 0.02, taper=0.66), box((0.42, 0.42, 0.55), (x, y, z + 0.5 + h), S.gold, taper=0.02)]


@model("Egypt/palace@=1")
def ptolemaic():
    """Pylon with masts, a court of columns behind it, the hall with its screens, a house on its roof, a pool, sphinxes and two obelisks"""
    w, d, lift = 22.6, 19.0, 1.2
    o = [paint(box((w, d, lift + 2.0), (0, 0, -2.0), S.chalk, taper=0.985), dirty(lift, 61, 0.5, 0.2)), paint(box((w - 0.9, d - 0.9, 0.05), (0, 0, lift), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 2.0, 7)), box((w - 0.15, d - 0.15, 0.14), (0, 0, lift - 0.15), S.red)] + flight(4.6, lift, 5, -d / 2 - 0.05, 0.36, S.chalk)
    t = []
    for s in (1, -1):
        p = pylon(7.0, 2.9, 6.7, S.sand, 0.12)
        if L.fine:
            for i, (c, c2) in enumerate(((S.red, S.blue), (S.blue, S.ochre), (S.green, S.red))): p += painted_figure(-2.1 + i * 1.75, 2.3, 2.9, 6.7, 0.12, c, c2, 1.25)
        for x in (-2.2, 1.9): p += [pole((x, -1.62, -0.2), (x, -1.50, 9.1), 0.13, M.oak, 0.08, sides=L(10, 5, 3))] + banner(x + 0.55, -1.54, 8.9, 1.0, 2.1, M.cloth if x < 0 else M.cloth2)
        t += place(p, (s * 5.2, -4.6, 0)) + obelisk(s * 2.5, -7.3, 4.6)
        # court
        t += posts(line((s * 6.4, -2.2), (s * 6.4, 2.6), 5 if L.fine else 3), 2.75, 0.24, S.ochre, sides=L(20, 7, 4)) + [box((3.1, 6.2, 0.30), (s * 7.5, 0.2, 2.75), S.sand, 0.03), box((3.16, 6.26, 0.12), (s * 7.5, 0.2, 2.70), S.blue), box((0.45, 11.6, 3.5), (s * 9.1, 2.6, 0), S.sand, 0.04)]
        t += palm(s * 3.7, -1.3, 4.6, 70 + s) + sphinx(s * 1.9, -8.6, 0, 0)
    t += [box((3.5, 2.2, 1.0), (0, -4.6, 4.1), S.sand, 0.04), box((3.7, 2.4, 0.16), (0, -4.6, 4.04), S.red), box((3.7, 2.4, 0.38), (0, -4.6, 5.1), S.sand, taper=1.06)]
    if L.fine: t += [move(lathe([(0.58, 0), (0.50, 0.12), (0, 0.18)], S.gold, L(28, 12, 6), "sun"), (0, -5.72, 4.6), tilt=(90, 0))] + [box((1.3, 0.06, 0.24), (s * 1.05, -5.74, 4.5), S.blue) for s in (1, -1)]
    hall_w = 15.0
    t += [paint(box((hall_w, 4.9, 4.5), (0, 6.4, 0), S.sand, taper=0.985), dirty(4.5, 65, 0.7, 0.18)), box((hall_w + 0.04, 4.95, 0.16), (0, 6.4, 4.28), S.red), box((hall_w, 4.9, 0.46), (0, 6.4, 4.44), S.sand, taper=1.03), box((hall_w - 0.6, 4.3, 0.05), (0, 6.4, 4.92), S.floor)]
    for i in range(8 if L.fine else 4): x = ((i + 0.5) / (8 if L.fine else 4) - 0.5) * 13.6; t += column(x, 3.1, 0, 3.7, 0.29, (S.ochre, S.red)[i % 2] if L.fine else S.ochre, "lotus", S.blue)
    t += [box((14.2, 1.6, 0.36), (0, 3.35, 3.7), S.sand, 0.04), box((14.3, 1.66, 0.14), (0, 3.35, 3.64), S.blue), box((1.6, 0.14, 2.7), (0, 3.92, 0), M.dark)]
    if L.fine: t += [box((1.35, 0.16, 1.5), (((i + 0.5) / 7 - 0.5) * 11.9, 3.1, 0), S.sand, 0.03) for i in range(7) if i != 3] + [box((0.24, 0.26, 3.0), (s * 0.92, 3.86, 0), S.ochre, 0.04) for s in (1, -1)]
    t += place(white(6.4, 3.2, 1, seed=67, bays=3, doors=(1,), life=False), (0, 6.6, 4.9)) + banner(-1.9, 4.95, 6.75, 0.9, 1.5) + banner(1.9, 4.95, 6.75, 0.9, 1.5)
    for s in (1, -1): t += awning(s * 5.4, 6.4, 4.94, 3.0, 3.2, 1.8, M.cloth, 0.3)
    t += pool(0, -0.4, 3.0, 2.0, lip=0.24)
    for x, y, a, m in ((-1.2, -6.9, 20, M.linen), (1.1, -8.2, 200, M.linen), (4.9, -7.0, 120, M.wool), (0.6, -2.6, 10, M.linen)): t += person(x, y, a, m)
    return o + place(t, (0, 0, lift))


@model("Egypt/temple@=1")
def chapel():
    """Small pylon, a court with columns at both sides, the house of the god with its screens; a barque on its stand"""
    o = [paint(box((8.4, 10.0, 1.4), (0, 0, -1.0), S.sand, 0.04), dirty(0.4, 71, 0.3, 0.2))] + flight(1.9, 0.4, 2, -5.0, 0.3, S.sand)
    t = []
    for s in (1, -1):
        p = pylon(3.2, 1.6, 4.3, S.sand, 0.12)
        if L.fine: p += painted_figure(-0.75, 0.95, 1.6, 4.3, 0.12, S.red, S.blue) + painted_figure(0.55, 0.95, 1.6, 4.3, 0.12, S.blue, S.ochre)
        t += place(p + [pole((-s * 1.15, -0.95, -0.2), (-s * 1.15, -0.85, 5.9), 0.09, M.oak, 0.06, sides=L(8, 4, 3))] + banner(-s * 1.15 + s * 0.36, -0.88, 5.75, 0.66, 1.3), (s * 2.5, -3.6, 0))
        t += posts(line((s * 2.9, -2.1), (s * 2.9, 0.5), 3 if L.fine else 2), 2.1, 0.19, S.ochre, sides=L(20, 7, 4)) + [box((1.4, 3.7, 0.24), (s * 3.35, -0.8, 2.1), S.sand, 0.03), box((1.44, 3.74, 0.10), (s * 3.35, -0.8, 2.06), S.red), box((0.3, 7.2, 2.5), (s * 3.9, 0.9, 0), S.sand, 0.03)]
    t += [box((1.9, 1.2, 0.62), (0, -3.6, 2.5), S.sand, 0.03), box((2.0, 1.3, 0.26), (0, -3.6, 3.12), S.sand, taper=1.06)]
    t += [paint(box((7.0, 3.6, 3.1), (0, 2.9, 0), S.sand, taper=0.98), dirty(3, 73, 0.5, 0.2)), box((7.02, 3.62, 0.12), (0, 2.9, 2.94), S.blue), box((7.0, 3.6, 0.34), (0, 2.9, 3.06), S.sand, taper=1.05), box((1.1, 0.12, 1.9), (0, 1.12, 0), M.dark)]
    for x in (-2.4, -0.95, 0.95, 2.4): t += column(x, 0.95, 0, 2.7, 0.20, S.red, "lotus", S.ochre if L.fine else None)
    t += [box((6.4, 0.8, 0.28), (0, 0.95, 2.7), S.sand, 0.03)] + ([box((1.1, 0.12, 1.1), (s * 1.68, 0.95, 0), S.sand, 0.02) for s in (1, -1)] if L.fine else [])
    boat = lathe([(0.0, -1.1), (0.22, -0.85), (0.32, 0), (0.22, 0.85), (0, 1.1)], S.gold, L(20, 7, 4), "barque"); move(boat, (0, -1.5, 0.75), turn=0, tilt=(90, 0), size=(1, 1, 1))
    t += [box((0.9, 1.5, 0.5), (0, -1.5, 0), S.granite, 0.05), boat]
    return o + place(t, (0, 0, 0.4)) + obelisk(-1.9, -6.0, 2.9) + obelisk(1.9, -6.0, 2.9) + person(0.4, -5.9, 20, M.linen)


@model("Egypt/market@=1")
def market():
    o = [paint(box((9.8, 7.8, 1.0), (0, 0, -0.95), S.floor), lambda p, n: 1 + 0.14 * speckle(p, 1.3, 81))]
    o += place(white(8.8, 2.2, 1, seed=82, front=shop_holes(8.4, 5, 1.5), sides=0), (0, 2.6, 0)) + [box((8.6, 1.4, 0.10), (0, 0.95, 1.72), S.palmmat)] + posts(line((-4.1, 0.3), (4.1, 0.3), L(6, 6, 3)), 1.72, 0.09, M.oak, sides=L(10, 5, 3))
    for i, (x, y) in enumerate(((-3.4, -0.9), (-0.9, -1.2), (1.7, -0.8), (-2.3, -2.9), (0.6, -3.0), (3.3, -2.7))):
        o += awning(x, y, 0.05, 1.8, 1.3, 1.65, (M.cloth, S.palmmat, M.cloth2, M.linen, S.red, S.blue)[i])
        if L.fine: o += [q for j in range(3) for q in basket(x - 0.45 + 0.45 * j, y, 0.20, 0.08, (M.grain, S.red, S.green, S.ochre)[(i + j) % 4])] + ([jar(x + 0.5, y + 0.4, 0.5)[0]] if i % 2 else [])
    return o + palm(4.1, -0.4, 4.2, 83) + person(-1.7, -2.0, 30, M.linen) + person(2.3, -2.0, 200, M.linen) + person(-3.5, -2.2, 100, M.wool)


@model("works/Egypt/post@=1")
def post():
    """The same out in the country, where houses and gardens of its own stand around it: with less carving"""
    with Plain(): return market()


@model("Egypt/library@=1")
def library():
    """House of life: a court with cells for scrolls, a hall with a clerestory"""
    o = [paint(box((7.6, 6.2, 1.5), (0, 0, -1.0), S.sand, 0.04), dirty(0.5, 91, 0.3, 0.2))] + flight(1.9, 0.5, 2, -3.1, 0.3, S.chalk)
    t = place(white(6.8, 2.9, 2, seed=92, bays=4, doors=(1, 2), size=(0.42, 0.6)), (0, 1.3, 0))
    for x in (-2.7, -0.9, 0.9, 2.7): t += column(x, -1.35, 0, 2.5, 0.17, (S.ochre, S.red)[int(abs(x)) % 2], "lotus", S.blue if L.fine else None)
    t += [box((6.7, 1.75, 0.24), (0, -0.85, 2.5), S.sand, 0.03), box((6.74, 1.79, 0.10), (0, -0.85, 2.46), S.blue)] + banner(0, -1.75, 2.5, 0.8, 1.0) + slight([box((0.5, 0.06, 1.2), (x, -0.18, 0.55), c) for x, c in ((-1.8, S.red), (1.8, S.blue))] if L.fine else [])
    for s in (1, -1): t += statue(s * 2.9, -2.45, 0, 1.3, S.granite, 0.5, S.sand)
    return o + place(t, (0, 0, 0.5)) + person(-0.8, -3.9, 20, M.linen)


@model("Egypt/granary@=1")
def granary():
    """Domed silos of mud in two rows inside a wall, stairs to pour the grain in from above"""
    o = []
    for i in range(3):
        for j in range(2):
            x, y, r = (i - 1) * 2.05, 1.25 - j * 2.1, 0.92
            s = lathe([(r * 1.04, -0.5), (r, 0.5), (r * 0.94, 1.35), (r * 0.74, 2.0), (r * 0.36, 2.45), (0, 2.58)], S.claywall, L(36, 12, 7), "silo", (x, y, 0)); o.append(paint(s, dirty(2.5, 101 + i * 2 + j)))
            if L.fine: o += [box((0.42, 0.14, 0.5), (x, y - r * 0.98, 0.35), M.oak), lathe([(0.20, 2.42), (0.20, 2.62), (0, 2.63)], S.red, L(16, 7, 4), "lid", (x, y, 0))]
    for a, b in (((-3.5, -2.6), (-0.7, -2.6)), ((0.7, -2.6), (3.5, -2.6)), ((3.5, -2.6), (3.5, 2.6)), ((3.5, 2.6), (-3.5, 2.6)), ((-3.5, 2.6), (-3.5, -2.6))): o += garden_wall(a, b, 1.3)
    return o + stair(-3.1, 0.2, 0.7, 1.9, 1.7, 6, 90, S.claywall) + [lathe([(0.75, 0), (0.45, 0.35), (0, 0.55)], M.grain, L(24, 9, 5), "heap", (1.9, -2.0 + 0.1, 0))] + person(0.9, -2.0, 60, M.linen) + person(-0.9, -3.3, 200, M.linen) + basket(0.2, -3.3, 0.28)


@model("works/Egypt/barn@=1")
def farm():
    o = [paint(box((8.4, 6.8, 1.0), (0, 0, -0.94), S.floor), lambda p, n: 1 + 0.16 * speckle(p, 1.3, 15))]
    o += place(white(5.4, 2.4, 1, seed=111, bays=3, doors=(1,)), (-0.9, 1.9, 0)) + place(white(2.2, 2.2, 2, seed=112, bays=1, doors=(), sides=0), (2.9, 2.0, 0))
    for s in (0, 1): o.append(paint(lathe([(0.85, -0.5), (0.80, 0.6), (0.62, 1.4), (0.3, 1.85), (0, 1.95)], S.claywall, L(32, 11, 6), "silo", (-3.2 + s * 1.7, -0.9, 0)), dirty(2, 113 + s)))
    o += awning(0.9, -0.5, 0, 2.2, 1.5, 1.7, S.palmmat) + [lathe([(1.25, 0.03), (1.2, 0.14), (0, 0.24)], M.grain, L(36, 14, 8), "floor", (2.5, -1.7, 0))] + palm(-0.4, -2.6, 4.3, 115) + palm(3.9, 0.3, 3.9, 116)
    return o + person(1.3, -2.4, 40, M.linen) + jar(0.5, -0.4, 0.6) + jar(1.0, -0.2, 0.6) + basket(-1.0, 0.3, 0.3)


@model("works/Egypt/byre@=1")
def stable():
    import yards
    o = [paint(box((7.4, 5.0, 1.0), (0, 0, -0.94), S.floor), lambda p, n: 1 + 0.16 * speckle(p, 1.3, 16))]
    o += place(white(6.8, 2.1, 1, seed=121, front=[hole(((i + 0.5) / 4 - 0.5) * 6.8, 0.02, 1.2, 1.4, "shop") for i in range(4)], sides=0, head=False), (0, 1.4, 0)) + [box((6.9, 1.3, 0.10), (0, -0.1, 1.62), S.palmmat)] + posts(line((-3.2, -0.65), (3.2, -0.65), L(5, 5, 3)), 1.62, 0.09, M.oak, sides=L(10, 5, 3))
    return o + yards.beast("ox", -0.3, -1.6, 75) + yards.beast("ox", 1.9, -1.5, 105) + stack(-2.9, -1.7, 0.65, 1.3, 6) + [box((1.8, 0.45, 0.4), (0.8, -2.3, 0.05), S.brown, 0.05), box((1.55, 0.26, 0.03), (0.8, -2.3, 0.42), S.water)] + person(3.2, -1.9, 200, M.linen)


@model("works/Egypt/fort@=1")
def fort():
    """Fort of the desert roads: square, round towers at its corners, rooms along the walls around a cistern"""
    with Plain():
        o, q, h = [paint(box((14.4, 14.4, 1.0), (0, 0, -0.94), S.floor), lambda p, n: 1 + 0.16 * speckle(p, 1.6, 17))], 7.0, 3.4
        for t in range(4):
            side = []
            for a, b in (((-q, -1.5), (1.5, q)) if t == 0 else ((-q, q),)):
                long, x = b - a, (a + b) / 2
                side += [paint(box((long, 1.3, h + 1), (x, -q, -1.0), S.sandbrick, taper=0.95), dirty(h, 131 + t)), box((long, 0.30, 0.55), (x, -q - 0.40, h), S.sandbrick)]
                if L.fine: side += [lathe([(0.30, h + 0.5), (0.28, h + 0.78), (0, h + 0.98)], S.chalk, L(14, 6, 4), "merlon", (x + ((i + 0.5) / int(long / 2.2) - 0.5) * long, -q - 0.40, 0), oval=0.6) for i in range(int(long / 2.2))]
            o += place(side, (0, 0, 0), 90 * t)
        def drum(x, y, r, hh):
            n = L(40, 9, 6)
            d = [paint(lathe([(r * 1.12, -0.5), (r * 1.08, 0.2), (r, hh), (0, hh)], S.sandbrick, n, "drum", (x, y, 0)), dirty(hh, 135)), lathe([(r * 1.05, hh - 0.25), (r * 1.10, hh), (r * 1.10, hh + 0.55), (r * 0.85, hh + 0.55), (r * 0.85, hh + 0.05), (0, hh + 0.05)], S.chalk, n, "crown", (x, y, 0), smooth=False)]
            return d + (awning(x, y, hh, r * 1.1, r * 1.1, 1.5, S.palmmat) if L.fine else [])
        for a in (1, -1):
            o += drum(a * 6.9, 6.9, 1.6, 4.6) + drum(a * 6.9, -6.9, 1.6, 4.6) + drum(a * 2.3, -7.1, 1.05, 4.9)
        o += [box((3.0, 1.3, 1.0), (0, -q, 2.9), S.sandbrick, 0.03), box((3.0, 1.34, 0.14), (0, -q, 2.86), S.red)] + banner(0, -q - 0.72, 3.8, 1.0, 1.3)
        o += place(white(9.6, 2.0, 1, seed=137, bays=5, doors=(1, 3), sides=0, head=False, beams=False, life=False), (0, 5.1, 0))
        for s in (1, -1): o += place(white(6.6, 1.9, 1, seed=138 + s, bays=4, doors=(0, 2), sides=0, head=False, beams=False, life=False), (s * 5.2, -0.3, 0), -90 * s)
        o += [lathe([(1.0, 0), (1.0, 0.55), (0.78, 0.56), (0.78, 0.3), (0, 0.3)], S.sand, L(36, 13, 7), "cistern", (1.3, 0.6, 0.05), smooth=False), lathe([(0.77, 0.42), (0, 0.42)], S.water, L(36, 13, 6), "water", (1.3, 0.6, 0))] + palm(-2.0, 1.9, 4.6, 139) + awning(-1.4, -1.6, 0, 2.4, 1.7, 1.7, M.linen)
        return o + place(standard(0, 0, 6.8, 1.0, 2.2), (2.6, -2.4, 0)) + person(-0.9, -4.9, 20, S.red) + person(0.9, -4.9, 340, S.red) + person(0.2, 0.2, 200, M.linen) + [box((0.8, 0.6, 0.5), (-2.6, -3.4, 0), M.oak, 0.04)]


if __name__ == "__main__":
    import family
    family.main("ptolemy", MODELS)

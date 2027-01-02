"""Northern Europe of the oppida: framed houses with white panels under thatch, walls of stone and beams, shrines with a walk around them. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
import random
from craft import L, box, carve, face, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle, within
from timber import *
from masonry import *
from storeys import *
from celtic import round_house

MODELS = {}


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = out_on_the_land(name, make)
        return make
    return register


def timbers(w, d, h, bays, floors=1, storey=2.0, seed=1, sides=True, braces=True, wood=None):
    """Posts, rails and braces that stand a little before the panels"""
    wood = wood or M.oak
    if not L.fine: return [box((w + 0.06, 0.05, 0.14), (0, -d / 2 - 0.02, f * storey - 0.07), wood) for f in range(1, floors)] + [box((0.16, 0.05, h), (s * w / 2, -d / 2 - 0.02, 0), wood) for s in (1, -1)]
    out = []
    for s in ((1, -1) if sides else (-1,)):
        out += [box((0.17, 0.12, h + 0.5), (((i / bays) - 0.5) * (w - 0.1), s * d / 2, -0.5), wood, L(0.02, 0, 0)) for i in range(bays + 1)]
        out += [box((w + 0.10, 0.13, 0.17), (0, s * d / 2, f * storey - 0.17), wood, L(0.02, 0, 0)) for f in range(1, floors + 1)]
        if braces and s < 0:
            for i, q in ((0, 1), (bays - 1, -1)):
                x = ((i + 0.5) / bays - 0.5) * w; out.append(pole((x - q * w / bays * 0.42, s * (d / 2 + 0.04), h - 0.9), (x + q * w / bays * 0.10, s * (d / 2 + 0.04), h - 0.12), 0.07, wood, sides=4, cap=False))
    for s in (1, -1): out += [box((0.12, 0.15, h + 0.5), (s * w / 2, q * d * 0.5, -0.5), wood) for q in (-0.33, 0, 0.33)[: 3 if not Plain.on else 1]] + [box((0.12, d, 0.16), (s * w / 2, 0, h - 0.17), wood)]
    return out


def long_house(w, d, floors=1, bays=3, doors=(1,), seed=1, rise=None, hips=0.35, storey=2.0, foot=True, windows_=True, back=True, moss=0.35):
    """Frame of posts, panels of white daub on a footing of stones, a deep roof of thatch"""
    h = floors * storey
    holes = [hole(((i + 0.5) / bays - 0.5) * w, 0.03, 0.85, 1.5, "door") if i in doors else hole(((i + 0.5) / bays - 0.5) * w, 0.85, 0.48, 0.5) for i in range(bays)]
    for f in range(1, floors): holes += windows(w, bays, f * storey + 0.7, (0.5, 0.55))
    o = shell(w, d, h, M.daub, holes, windows(w, bays, 0.9, (0.4, 0.4), (0,)) if back and not Plain.on else (), (), (), trim=None if Plain.on else M.oak, seed=seed, shutters=M.painted if not Plain.on else None) + timbers(w, d, h, bays, floors, storey, seed)
    if L.fine and foot: o.append(lumps(box((w + 0.26, d + 0.26, 1.28), (0, 0, -1.0), M.stone, 0.06), 0.04, 0.5, seed))
    rise = rise or d * 0.62
    o += gable_thatch(w, d * 1.30, h - d * 0.15 * 0.9, h + rise, seed, 0.40, L(2, 1 if Plain.on else 2, 1), moss, hips=hips * 2)
    if L.fine:
        for s in (1, -1): o.append(face([(s * w / 2, -s * d / 2, h - 0.03), (s * w / 2, s * d / 2, h - 0.03), (s * (w / 2 + 0.12 - 2 * hips), 0, h + rise * 0.93)], M.daub))
    return o


@model("NorthEurope/cottage@=1", "works/NorthEurope/cottage@=1")
def cottage(): return round_house(2.05, seed=3) + woodpile(2.6, -1.4, -35, 1.3, 2) + basket(-1.9, -2.1, 0.3)


@model("NorthEurope/house@=1", "works/NorthEurope/house@=1")
def house(): return long_house(4.9, 3.3, 1, 3, (1,), 5) + woodpile(2.9, -0.9, 90, 1.5, 3) + jar(-1.9, -2.3, 0.7) + jar(-2.4, -2.0, 0.5)


@model("NorthEurope/villa@=1", "works/NorthEurope/villa@=1")
def villa():
    """House of two floors, a store on posts beside it, a fence"""
    return place(long_house(4.6, 3.3, 2, 3, (1,), 7, storey=1.85), (-1.0, 0.3, 0)) + place(store(0, 0, 0, 8, 1.8, 1.7, 0.7), (2.7, 0.3, 0)) + hurdle([(-3.6, -2.3), (-1.9, -2.4)], 0.85, 9) + hurdle([(0.1, -2.5), (1.9, -2.4), (3.6, -2.2)], 0.85, 10) + rack(1.4, -1.5, 8, 1.4, 1.3)


@model("NorthEurope/row@=1")
def row():
    """Workshops side by side with their gables to the street: smith, potter, carpenter"""
    o = []
    for i, (x, w) in enumerate(((-2.9, 2.6), (0.0, 2.7), (2.95, 2.6))):
        t = long_house(3.3, w, 1, 2, (), 12 + i, back=False, foot=False)
        o += place(t, (x, 0.2, 0), 90)
        o += [box((w * 0.60, 0.08, 1.55), (x, -1.50, 0), M.dark)] + ([box((0.16, 0.2, 1.75), (x + s * w * 0.32, -1.56, 0), M.oak, 0.02) for s in (1, -1)] + [box((w * 0.78, 0.22, 0.16), (x, -1.56, 1.6), M.painted if i == 1 else M.oak, 0.02)] if L.fine else [])
    o += hearth(-2.9, -2.4, 0.42) + [box((0.5, 0.32, 0.5), (-2.1, -2.3, 0), M.bark, 0.04)] + jar(-0.4, -2.2, 0.6) + jar(0.1, -2.4, 0.5) + jar(0.55, -2.15, 0.65) + woodpile(2.9, -2.3, 0, 1.3, 2, 0.8)
    return o + person(-1.9, -2.9, 300, M.wool) + person(0.9, -2.8, 20, S.blue)


@model("NorthEurope/courtyard@=1")
def courtyard():
    """Farm of a great family: long house, byre and round kitchen about a yard, a fence of wattle"""
    yard = lathe([(4.9, -0.3), (4.7, 0.05), (0, 0.10)], M.earth, L(40, 16, 9), "yard", oval=0.84); paint(yard, lambda p, n: 1 + 0.16 * speckle(p, 1.3, 20))
    o = [yard] + place(long_house(6.4, 2.9, 1, 4, (1,), 21), (-0.2, 2.1, 0), 3) + place(long_house(3.6, 2.3, 1, 2, (0,), 22), (-3.2, -1.1, 0), 82) + place(round_house(1.35, 1.35, 23, porch=False), (3.0, -0.8, 0))
    return o + hurdle([(-2.6, -3.5), (-1.0, -3.8)], 0.95, 24) + hurdle([(0.7, -3.8), (2.7, -3.3), (4.2, -2.1)], 0.95, 25) + hearth(0.2, -0.9, 0.5) + rack(1.0, -2.3, 12) + stack(4.0, 1.5, 0.7, 1.5, 26) + person(-0.7, -1.5, 40, M.wool)


@model("NorthEurope/tenement@=1")
def tenement(): return long_house(8.6, 4.1, 1, 5, (1, 3), 31, rise=3.0, storey=2.15, hips=0.9) + woodpile(2.0, -2.7, 0, 1.7, 3) + jar(-3.4, -2.7, 0.8) + basket(-2.9, -3.0, 0.32) + person(0.2, -3.0, 20, M.wool)


W = 10.81


def gallic(a, b, h, seed=1, corner=False, batter=0.03, rows=7, size=0.75):
    """Murus gallicus: stones laid dry, between them the ends of a grid of beams"""
    o = stones(a, b, 0, h, rows, size, S.rubble, seed, batter, 0.05, 0.11, 0.22, corner)
    long = math.hypot(b[0] - a[0], b[1] - a[1]); turn = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    n = max(2, int(long / 1.35))
    ends = [box((0.27, 0.5, 0.27), (((i + 0.5) / n - 0.5) * long, -batter * (h - z) - 0.02, z), S.beamend, L(0.03, 0, 0)) for z in (0.95, 2.15, 3.3) if z < h - 0.3 for i in range(n)] if L.fine else []
    return o + slight(place(ends, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), turn))


import masonry      # noqa: E402
masonry.EXTRA["beamend"] = ("planks", (0.92, 0.70, 0.46), PLAIN)


@model("NorthEurope/wall@=1")
def wall():
    h, t = 4.0, 2.3
    o = gallic((-W / 2, -t / 2), (W / 2, -t / 2), h, 41) + bank(W, 3.6, h * 0.92, 1.0, 42)
    o += [box((W, 1.5, 0.12), (0, -0.30, h - 0.08), M.silver), box((W, 0.16, 0.95), (0, -t / 2 + 0.14, h), M.oak)]
    if L.fine: o += [box((0.18, 0.28, 1.15), (((i + 0.5) / 6 - 0.5) * W, -t / 2 + 0.12, h), M.bark, 0.02) for i in range(6)] + [box((W, 0.24, 0.10), (0, -t / 2 + 0.14, h + 0.93), M.bark)]
    return within(o, W / 2)


def watch(w, h, seed):
    """Square tower of the same work, a room of timber on it under thatch"""
    q, o = w / 2, []
    c = [(-q, -q), (q, -q), (q, q), (-q, q)]
    for i in range(4): o += gallic(c[i], c[(i + 1) % 4], h, seed + i, True)
    o += [box((w + 0.5, w + 0.5, 0.16), (0, 0, h - 0.04), M.oak)]
    for t in range(4): o += place([box((w + 0.44, 0.10, 0.85), (0, -q - 0.18, h + 0.1), M.oak)], (0, 0, 0), 90 * t)
    o += [pole((a * q * 0.94, b * q * 0.94, h), (a * q * 0.94, b * q * 0.94, h + 1.75), 0.12, M.bark, sides=L(10, 5, 3), cap=False) for a in (1, -1) for b in (1, -1)]
    return o + thatch(w * 1.55, w * 1.55, h + 1.55, h + 3.9, power=4.5, courses=2, thick=0.34, seed=seed, sooty=False)


@model("NorthEurope/tower@=1")
def tower(): return watch(3.3, 4.6, 51)


@model("NorthEurope/gate@=1")
def gate():
    """Two towers and a room over the passage, heads of bronze boars on the posts"""
    o = []
    for s in (1, -1): o += place(watch(3.0, 4.5, 55 + s * 2), (s * 3.45, 0, 0)) + banner(s * 3.45, -1.80, 3.9, 1.05, 2.1)
    o += [box((4.0, 2.4, 0.28), (0, 0, 3.5), M.oak, 0.04), box((3.9, 0.12, 1.0), (0, -1.16, 3.75), M.oak), box((3.9, 0.12, 1.0), (0, 1.16, 3.75), M.oak)]
    for s in (1, -1): o += [box((0.30, 2.3, 3.5), (s * 1.75, 0, 0), M.bark, 0.05)] + ([box((1.45, 0.14, 2.9), (s * 1.50, 1.9, 0.02), M.oak, 0.02, turn=s * 84)] if L.fine else [])
    if L.fine:
        o += [box((0.12, 0.16, 1.1), ((i - 2) * 0.8, -1.20, 3.7), M.bark) for i in range(5)] + [o_ for i in range(4) for o_ in round_shield((i - 1.5) * 0.85, -1.27, 4.25, 0.33, i)]
    return o


def round_shield(x, y, z, r, k=0):
    a, b = ((M.cloth, M.cloth2), (S.red, S.ochre), (M.cloth2, M.cloth), (S.blue, S.cream))[k % 4]
    return slight([move(lathe([(r, 0), (r * 0.9, r * 0.14), (r * 0.4, r * 0.22), (0, r * 0.24)], a, L(24, 9, 6), "shield"), (x, y, z), tilt=(90, 0)), move(lathe([(r * 0.34, r * 0.2), (r * 0.24, r * 0.42), (0, r * 0.5)], b, L(16, 7, 4), "boss"), (x, y, z), tilt=(90, 0))]) if L.fine else []


def carved_post(x, y, z=0.0, h=3.2, seed=1):
    """Trunk with a head cut into it, painted rings"""
    r = h * 0.075
    o = [lathe([(r, -0.3), (r, h * 0.52), (r * 1.3, h * 0.56), (r * 1.3, h * 0.60), (r * 0.9, h * 0.64), (r * 1.25, h * 0.74), (r * 1.15, h * 0.90), (r * 0.7, h * 0.98), (0, h)], M.pale, L(20, 8, 4), "idol", (x, y, z))]
    if L.fine: o += slight([lathe([(r * 1.08, h * 0.20), (r * 1.08, h * 0.28)], M.painted, L(20, 8, 4), "ring", (x, y, z)), lathe([(r * 1.08, h * 0.40), (r * 1.08, h * 0.46)], S.ochre, L(20, 8, 4), "ring", (x, y, z)), box((r * 0.5, r * 0.5, h * 0.09), (x, y - r * 1.2, z + h * 0.76), M.bark)])
    return o


@model("NorthEurope/palace@=1")
def oppidum():
    """Great hall of two floors on a stage walled like the town: gallery on painted posts, crossed beams over its gables, long houses and round ones beside it"""
    w, d, lift = 22.4, 18.4, 1.7
    o, c = [], [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    for i in range(4): o += gallic(c[i], c[(i + 1) % 4], lift, 61 + i, True, rows=3, size=1.25)
    o += [paint(box((w - 0.1, d - 0.1, 0.3), (0, 0, lift - 0.28), M.earth), lambda p, n: 1 + 0.14 * speckle(p, 2.0, 7))] + flight(4.4, lift, 6, -d / 2 - 0.05, 0.40, M.oak)
    t, hw, hd = [], 11.6, 5.2
    hall = shell(hw, hd, 4.3, M.daub, [hole(x, 0.03, 1.25, 2.1, "door") for x in (-1.1, 1.1)] + [hole(x, 0.9, 0.6, 0.7) for x in (-4.6, -2.9, 2.9, 4.6)] + windows(hw, 7, 2.95, (0.6, 0.65)), windows(hw, 5, 2.9, (0.5, 0.6)), windows(hd, 2, 2.9, (0.5, 0.6)), windows(hd, 2, 2.9, (0.5, 0.6)), trim=M.oak, foot=False, seed=65) + timbers(hw, hd, 4.3, 7, 2, 2.15, 66)
    hall += gable_thatch(hw, hd * 1.34, 3.45, 8.3, 67, 0.5, L(3, 3, 1), 0.3, hips=0.8)
    for s in (1, -1):
        hall.append(face([(s * hw / 2, -s * hd / 2, 4.25), (s * hw / 2, s * hd / 2, 4.25), (s * (hw / 2 - 0.25), 0, 7.6)], M.daub))
        for q in (1, -1): hall.append(pole((s * (hw / 2 + 0.25), q * 3.3, 3.5), (s * (hw / 2 + 0.05), -q * 0.75, 9.1), 0.16, M.painted, 0.10, sides=L(10, 5, 3)))
    hall += posts(line((-5.5, -3.75), (5.5, -3.75), 8 if L.fine else 4), 2.15, 0.15, M.oak, sides=L(14, 6, 3)) + [box((11.6, 1.35, 0.16), (0, -3.25, 2.12), M.oak)] + [box((11.6, 0.10, 0.75), (0, -3.86, 2.25), M.oak)]
    for i in range(7): hall += round_shield(-4.5 + i * 1.5, -3.94, 2.65, 0.46, i)
    t += place(hall, (0, 4.6, 0)) + banner(-2.6, 0.62, 2.1, 0.9, 1.6) + banner(2.6, 0.62, 2.1, 0.9, 1.6, M.cloth2)
    for s in (1, -1):
        with Plain(): t += place(long_house(6.2, 2.8, 1, 4, (1,), 68 + s), (s * 8.8, -1.8, 0), -90 * s)
        t += place(round_house(1.5, 1.35, 70 + s, porch=False), (s * 4.5, -6.4, 0), s * 15) + carved_post(s * 2.1, -2.4, 0, 3.1, 72 + s) + place(standard(0, 0, 8.0, 1.25, 2.8), (s * 2.7, -7.9, 0))
    t += hearth(0, -2.8, 0.75)
    for x, y, a, m in ((-1.4, -4.2, 60, M.wool), (1.2, -4.6, 250, S.blue), (5.6, -3.0, 140, M.linen), (-0.4, -7.0, 20, S.red)): t += person(x, y, a, m)
    return o + place(t, (0, 0, lift))


@model("NorthEurope/temple@=1")
def fanum():
    """Square tower of a shrine with a walk around it on short columns, as in Gaul and Britain"""
    o = [box((8.6, 8.6, 1.4), (0, 0, -1.0), S.rubble, 0.05), paint(box((8.3, 8.3, 0.05), (0, 0, 0.4), S.slab), lambda p, n: 1 + 0.1 * speckle(p, 2, 7))] + flight(1.9, 0.4, 2, -4.3, 0.3, S.chalk)
    t = shell(3.8, 3.8, 4.9, S.lime, [hole(0, 0.03, 1.15, 2.0, "door")] + windows(3.8, 2, 3.75, (0.5, 0.55)), windows(3.8, 2, 3.75, (0.5, 0.55)), windows(3.8, 2, 3.75, (0.5, 0.55)), windows(3.8, 2, 3.75, (0.5, 0.55)), band=(1.0, S.red), trim=S.ochre, foot=False, seed=81) + hipped(3.8, 3.8, 4.9, 2.0, 0.5, seed=82) + figure(0, 0, 6.95, 0.8, S.gold)
    for q in range(4):
        side = slope((-4.05, -4.05, 2.05), (4.05, -4.05, 2.05), (1.95, -1.95, 3.25), (-1.95, -1.95, 3.25), seed=83 + q) + ridge([(4.05, -4.05, 2.10), (1.95, -1.95, 3.30)], 0.10)
        side += posts(line((-3.6, -3.6), (3.6, -3.6), 5 if L.fine else 2)[:-1], 1.45, 0.15, S.red, 0.45, "doric", L(20, 7, 4)) + [box((7.5, 0.26, 0.2), (0, -3.6, 1.9), M.oak)] + [box(((7.5 - 1.8) / 2 if q == 0 else 7.5, 0.24, 0.45), ((s * 2.35) if q == 0 else 0, -3.6, 0), S.lime, 0.02) for s in ((1, -1) if q == 0 else (1,))]
        t += place(side, (0, 0, 0), 90 * q)
    return o + place(t, (0, 0, 0.44)) + carved_post(-2.2, -5.6, 0, 2.4, 87) + carved_post(2.2, -5.6, 0, 2.4, 88) + person(0.6, -5.7, 20, M.linen)


@model("NorthEurope/market@=1")
def market():
    yard = lathe([(5.3, -0.3), (5.1, 0.05), (0, 0.10)], M.earth, L(44, 17, 10), "yard", oval=0.80); paint(yard, lambda p, n: 1 + 0.16 * speckle(p, 1.3, 91))
    o = [yard] + place(long_house(7.4, 2.6, 1, 5, (0, 2, 4), 92), (0, 2.5, 0))
    for i, (x, y) in enumerate(((-3.3, -0.6), (-0.8, -0.9), (1.8, -0.6), (-2.0, -2.7), (0.7, -2.8), (3.3, -2.3))):
        o += awning(x, y, 0.08, 1.8, 1.3, 1.65, (M.cloth, M.linen, S.red, M.wool, M.cloth2, M.linen)[i])
        if L.fine: o += [box((1.3, 0.5, 0.5), (x, y, 0.08), M.oak)] + [q for j in range(2) for q in basket(x - 0.3 + 0.6 * j, y, 0.20, 0.58, (M.grain, S.red, M.linen)[(i + j) % 3])]
    return o + woodpile(4.1, 0.2, 90, 1.3, 2) + person(-1.7, -1.7, 30, M.wool) + person(2.2, -1.9, 200, S.blue) + person(-3.9, -1.9, 100, M.linen)


@model("works/NorthEurope/post@=1")
def post():
    """The same out in the country, where houses and gardens of its own stand around it: with less carving"""
    with Plain(): return market()


@model("NorthEurope/library@=1")
def library():
    """House of the learned: a hall among oaks with carved posts and standing stones before it"""
    o = long_house(6.2, 3.7, 1, 3, (1,), 101, rise=2.9, storey=2.3, hips=0.7)
    for s in (1, -1): o += carved_post(s * 1.15, -2.75, 0, 2.7, 102 + s) + [lumps(box((0.55, 0.36, 1.5 + 0.2 * s), (s * 2.7, -3.1, -0.1), M.rock, 0.10, taper=0.7), 0.06, 0.4, 104 + s)]
    o += [box((2.5, 0.16, 0.2), (0, -2.75, 2.25), M.painted, 0.02)]
    return o + small_tree(-4.0, -0.8, 3.9, seed=105) + small_tree(4.1, 0.6, 3.5, seed=106) + person(0.4, -3.5, 20, M.linen) + person(-0.9, -3.7, 200, S.blue)


@model("NorthEurope/granary@=1")
def granary():
    o = []
    for i, (x, y, a) in enumerate(((-2.4, 0.9, 6), (0.5, 1.3, -4), (-1.0, -1.7, 3), (2.5, -1.2, -8))): o += place(store(0, 0, 0, 111 + i, 2.1, 1.9, 0.85), (x, y, 0), a)
    return o + basket(0.7, -2.7, 0.32) + basket(1.2, -3.0, 0.28) + jar(-2.9, -1.9, 0.7) + person(0.3, -3.1, 60, M.wool)


@model("works/NorthEurope/barn@=1")
def farm():
    yard = lathe([(4.6, -0.3), (4.4, 0.05), (0, 0.10)], M.earth, L(40, 16, 9), "yard", oval=0.84); paint(yard, lambda p, n: 1 + 0.16 * speckle(p, 1.3, 120))
    o = [yard] + place(long_house(5.8, 2.9, 1, 4, (1,), 121), (-0.5, 1.7, 0), 3) + place(store(0, 0, 0, 122, 2.0, 1.8, 0.8), (2.9, -0.5, 0), -12) + stack(-3.1, -1.2, 0.85, 1.9, 123) + stack(-1.6, -1.9, 0.7, 1.5, 124)
    return o + hurdle([(0.2, -3.1), (1.9, -3.0), (3.5, -2.2)], 0.9, 125) + woodpile(0.9, -0.4, 5, 1.2, 2) + person(0.5, -1.7, 200, M.wool)


@model("works/NorthEurope/byre@=1")
def stable():
    import yards
    yard = lathe([(4.2, -0.3), (4.0, 0.05), (0, 0.10)], M.earth, L(40, 16, 9), "yard", oval=0.74); paint(yard, lambda p, n: 1 + 0.16 * speckle(p, 1.3, 130))
    return [yard] + place(long_house(6.4, 2.6, 1, 4, (0, 1, 2, 3), 131), (0, 1.2, 0)) + yards.beast("ox", -0.3, -1.4, 75) + yards.beast("ox", 1.9, -1.3, 105) + stack(-2.9, -1.3, 0.65, 1.4, 6) + hurdle([(-2.5, -2.6), (-0.9, -2.9), (0.9, -2.9)], 0.9, 132) + person(3.0, -1.2, 200, M.wool)


@model("works/NorthEurope/fort@=1")
def fort():
    """Ring of stone and beams on a bank, a gate under a watch room, houses of the warriors around a fire"""
    with Plain():
        n, r = L(18, 9, 9), 6.9
        yard = lathe([(r + 0.5, -0.3), (r, 0.05), (0, 0.10)], M.earth, L(44, 18, 10), "yard"); paint(yard, lambda p, n_: 1 + 0.16 * speckle(p, 1.6, 140))
        o, h = [yard], 2.6
        corners = [(math.cos(math.radians(290 + 320 * i / 8)) * r, math.sin(math.radians(290 + 320 * i / 8)) * r) for i in range(9)]
        for i, (a, b) in enumerate(zip(corners, corners[1:])):
            long = math.hypot(b[0] - a[0], b[1] - a[1]); turn = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])); mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0)
            seg = [lumps(box((long + 0.35, 1.2, h + 1.0), (0, 0, -1.0), S.rubble, 0.05, taper=0.94), 0.05, 0.6, 141 + i), box((long + 0.3, 0.12, 0.85), (0, -0.48, h), M.oak)] + bank(long + 0.4, 2.0, h * 0.75, 1.1, 150 + i)
            if L.fine: seg += slight([box((0.27, 0.3, 0.27), (((k + 0.5) / L(3, 2, 1) - 0.5) * long, -0.56, z), S.beamend) for z in (0.8, 1.8) for k in range(L(3, 2, 0))])
            o += place(seg, mid, turn)
        o += place([pole((a * 1.75, b * 0.9, -0.5), (a * 1.75, b * 0.9, 4.9), 0.17, M.bark, sides=L(12, 5, 3)) for a in (1, -1) for b in (1, -1)] + [box((4.2, 2.3, 0.2), (0, 0, 3.0), M.oak)] + [box((4.1, 0.10, 0.9), (0, s * 1.08, 3.2), M.oak) for s in (1, -1)] + place(gable_thatch(4.3, 3.0, 4.7, 6.6, 160, 0.34, 1), (0, 0, 0)), (0, -6.7, 0)) + banner(0, -7.86, 4.0, 1.0, 1.2)
        o += place(long_house(6.0, 2.8, 1, 3, (1,), 161), (0.2, 3.6, 0), 4) + place(round_house(1.5, 1.35, 162, porch=False), (-3.9, 0.5, 0), 40) + place(round_house(1.5, 1.35, 163, porch=False), (3.9, 0.1, 0), -40)
        o += hearth(0, -1.3, 0.7) + place(standard(0, 0, 6.8, 1.0, 2.2), (1.9, -2.3, 0)) + carved_post(-1.9, -2.3, 0, 2.5, 164)
        return o + person(-0.9, -4.7, 20, S.red) + person(0.9, -4.7, 340, M.wool) + person(-0.9, -0.5, 200, M.linen)


if __name__ == "__main__":
    import family
    family.main("oppidum", MODELS)

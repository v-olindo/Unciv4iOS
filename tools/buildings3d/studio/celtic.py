"""Northern Europe in the first era: round houses and stores of Danebury and Butser, halls after Lejre, palisade on a bank. Sources: docs/ios-port/Buildings.md.
python celtic.py [-p folder]: builds all in Blender, bakes, writes meshes/celtic.npz and celtic.blend; -p also draws pictures of each."""
import math
from craft import L, box, face, lathe, lumps, move, paint, place, pole, speckle, within
from timber import *

MODELS = {}


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = make
        return make
    return register


def round_house(r=2.25, h=1.55, seed=1, porch=True, steep=1.02):
    """Walls no higher than a man, thatch nearly to the ground and swept up over the door"""
    eave, top = h - 0.45, h + r * 1.42 * steep
    out = round_wall(r, h, seed) + thatch(r * 2.86, r * 2.86, eave, top, courses=3, seed=seed, lift=[(270, 24, 0.95)], thick=0.46)
    if L.fine:
        tie = lathe([(0.30, top - 0.42), (0.36, top - 0.20), (0.24, top + 0.10), (0.10, top + 0.34), (0, top + 0.38)], M.straw, L(24, 7, 4), "knot"); out.append(tie)
    out += doorway(-r * 1.0, 1.0, 1.45)
    if porch and L.fine:
        for s in (1, -1): out.append(pole((s * 0.82, -r * 1.42, -0.4), (s * 0.78, -r * 1.40, 1.72), 0.11, M.oak, sides=L(12, 6, 3), bend=0.05))
        out.append(pole((-1.15, -r * 1.41, 1.74), (1.15, -r * 1.41, 1.78), 0.10, M.oak, sides=L(12, 6, 3)))
    return out


def long_house(w=5.6, d=3.3, h=2.0, seed=1, doors=(0.0,), rise=2.35):
    """Posts with daub between them, ridge sagging a little"""
    body = box((w, d, h - GROUND), (0, 0, GROUND), M.daub)
    paint(body, dirty(h, seed))
    out = [body] + gable_thatch(w, d * 1.40, h - 0.28, h + rise, seed=seed)
    for s in (1, -1):               # gable walls
        g = face([(s * w / 2, -d / 2 * s, h - 0.05), (s * w / 2, d / 2 * s, h - 0.05), (s * w / 2, 0, h + rise * 0.90)], M.wattle); out.append(g)
    if L.fine:
        n = max(3, int(w / 1.1))
        for i in range(n + 1):
            x = (i / n - 0.5) * w
            for y in (-d / 2, d / 2): out.append(box((0.20, 0.16, h + 0.1), (x, y * 1.015, -0.1), M.oak, 0.02))
        for y in (-d / 2, d / 2): out.append(box((w + 0.5, 0.18, 0.18), (0, y * 1.02, h - 0.12), M.oak))
        for s in (1, -1): out += [pole((s * (w / 2 + 0.05), -d * 0.62, h - 0.5), (s * (w / 2 + 0.16), 0.30, h + rise + 0.75), 0.09, M.painted, 0.06, sides=L(10, 4, 3)), pole((s * (w / 2 + 0.05), d * 0.62, h - 0.5), (s * (w / 2 + 0.16), -0.30, h + rise + 0.75), 0.09, M.painted, 0.06, sides=L(10, 4, 3))]
    for x in doors: out += doorway(-d / 2 * 1.02, 1.05, 1.42, x=x)
    return [o for o in out if o]


@model("NorthEurope/cottage@0")
def cottage(): return round_house(2.15, seed=3) + woodpile(2.7, -1.5, -35, 1.5, 3)


@model("NorthEurope/house@0")
def house(): return place(round_house(2.35, seed=5), (-1.0, 0, 0)) + store(2.75, 0.4, -14, 6) + jar(1.55, -2.1, 0.8) + jar(2.1, -2.45, 0.62)


@model("NorthEurope/villa@0")
def villa(): return long_house(5.8, 3.2, seed=7, doors=(-0.9,)) + rack(2.0, -2.9, 10) + basket(-2.4, -2.3, 0.4) + jar(0.5, -2.2, 0.75)


@model("NorthEurope/row@0")
def row(): return place(round_house(1.95, seed=9), (-2.9, 0.1, 0), 8) + place(round_house(2.1, seed=10), (1.5, 0.3, 0), -6) + woodpile(-0.75, -1.9, 4, 1.2, 2) + stack(3.75, -1.9, 0.75, 1.7, 11)


@model("NorthEurope/courtyard@0")
def courtyard():
    """A family's round houses, store and stack in a yard inside a woven fence"""
    yard = lathe([(4.35, -0.10), (4.1, 0.05), (0, 0.07)], M.earth, L(60, 18, 9), "yard", oval=0.80)
    paint(yard, lambda p, n: 1 + 0.16 * speckle(p, 1.2, 4))
    ring = [(math.cos(math.radians(a)) * 4.15, math.sin(math.radians(a)) * 3.35) for a in (292, 325, 2, 40, 78, 115, 152, 190, 222, 250)]
    return [yard] + place(round_house(2.0, seed=12), (-1.55, 1.05, 0), 12) + place(round_house(1.45, 1.35, seed=13, porch=False), (2.05, 1.15, 0), -24) + store(2.1, -1.3, -30, 14, 1.7, 1.5, 0.6) + hurdle(ring) + hearth(0.35, -1.2) + jar(-2.5, -1.5, 0.7) + person(-0.9, -1.6, 20) + person(1.0, -0.6, 200, M.linen)


@model("NorthEurope/tenement@0")
def tenement(): return round_house(2.95, 1.75, seed=15, steep=0.96) + basket(1.9, -3.2, 0.42) + jar(-2.0, -3.1, 0.85) + woodpile(3.0, -2.0, -50, 1.4, 3)


@model("NorthEurope/wall@0")
def wall():
    """Trunks on a bank, a walk behind them on posts"""
    w = 10.81
    out = bank(w, 5.2, 1.0, -0.1, 21) + place(stake_row(w, 3.5, 0.21, 22), (0, 0, 0.55))
    out.append(box((w, 1.0, 0.14), (0, 0.85, 2.45), M.silver))
    if L.fine:
        for z in (1.5, 3.05): out.append(pole((-w / 2, 0.24, z), (w / 2, 0.24, z), 0.09, M.oak, sides=L(10, 4, 3), cap=False))
        for i in range(4): out.append(pole(((i + 0.5) / 4 * w - w / 2, 1.25, 0), ((i + 0.5) / 4 * w - w / 2, 1.25, 2.5), 0.12, M.bark, sides=L(10, 5, 3)))
    return within(out, w / 2)


def watch(h=5.4, w=2.3, seed=1, mound=True, rail=True):
    """Four posts, braces, a floor with a breastwork of wattle, a cap of thatch"""
    out = []
    if mound: m = lathe([(2.9, -0.6), (2.35, 0.35), (1.7, 0.62), (0, 0.66)], M.turf, L(40, 12, 7), "mound"); lumps(m, 0.16, 1.1, seed); out.append(paint(m, lambda p, n: 1 + 0.2 * speckle(p, 1.0, seed)))
    for a in (1, -1):
        for b in (1, -1): out.append(pole((a * w * 0.56, b * w * 0.56, -0.5), (a * w * 0.43, b * w * 0.43, h + 1.55), 0.16, M.bark, 0.12, sides=L(12, 6, 3), bend=0.08))
    if L.fine:
        for t in range(4):
            a = [pole((-w * 0.54, -w * 0.55, 0.8), (w * 0.46, -w * 0.48, h - 0.3), 0.075, M.silver, sides=L(8, 4, 3)), pole((w * 0.54, -w * 0.55, 0.8), (-w * 0.46, -w * 0.48, h - 0.3), 0.075, M.silver, sides=L(8, 4, 3))]
            out += place(a, (0, 0, 0), 90 * t)
    out += [box((w * 1.16, w * 1.16, 0.16), (0, 0, h - 0.05), M.oak)]
    for t in range(4): out += place([box((w * 1.14, 0.12, 0.95), (0, -w * 0.55, h + 0.1), M.wattle)], (0, 0, 0), 90 * t)
    out += thatch(w * 1.75, w * 1.75, h + 1.45, h + 3.15, power=3.0, courses=2, thick=0.34, seed=seed, sooty=False)
    if L.fine: out.append(lathe([(0.16, h + 3.0), (0.22, h + 3.2), (0, h + 3.6)], M.straw, L(16, 6, 4), "knot"))
    return out


@model("NorthEurope/tower@0")
def tower(): return watch(5.0, 2.3, 24)


@model("NorthEurope/gate@0")
def gate():
    """Two towers of trunks with a bridge between them, leaves standing open"""
    out = []
    for s in (1, -1):
        t = []
        for q in range(4):
            side = stake_row(2.9, 4.3, 0.20, 30 + q + (s > 0) * 4, -1.40)
            t += place(side, (0, 0, 0), 90 * q)
        t += [box((3.1, 3.1, 0.16), (0, 0, 3.9), M.oak)] + thatch(4.3, 4.3, 5.55, 7.5, power=3.0, courses=2, thick=0.36, seed=33 + s, sooty=False)
        for a in (1, -1):
            for b in (1, -1): t.append(pole((a * 1.25, b * 1.25, 3.9), (a * 1.25, b * 1.25, 5.9), 0.13, M.bark, sides=L(10, 5, 3)))
        t += banner(0, -1.72, 3.95, 1.15, 2.3)
        out += place(t, (s * 3.25, 0, 0))
    out += [box((3.9, 2.0, 0.18), (0, 0, 3.55), M.oak), box((3.9, 0.14, 1.0), (0, -1.0, 3.7), M.wattle), box((3.9, 0.30, 0.34), (0, -1.05, 3.28), M.bark, 0.05)]
    if L.fine:
        for s in (1, -1): out.append(box((1.25, 0.12, 3.0), (s * 1.62, 1.35, 0.05), M.oak, 0.02, turn=s * 78))
        out += [move(lathe([(0.42, 0.0), (0.36, 0.10), (0.12, 0.13), (0, 0.24)], M.cloth2 if i % 2 else M.cloth, L(24, 9, 5), "shield"), (i * 1.0 - 1.0, -1.16, 4.15), tilt=(90, 0)) for i in range(3)]
    return out


@model("NorthEurope/podium@0")
def mound():
    """What the hall stands on: earth faced with turf, steps of split logs"""
    o = []
    m = lathe([(12.9, -2.2), (12.3, 0.10), (11.6, 0.95), (11.1, 1.18), (0, 1.24)], M.turf, L(90, 28, 12), "mound", oval=0.80); lumps(m, 0.22, 2.2, 41)
    top = lathe([(10.8, 1.20), (10.5, 1.29), (0, 1.32)], M.earth, L(80, 26, 10), "floor", oval=0.79)
    o += [paint(m, lambda p, n: 1 + 0.16 * speckle(p, 1.4, 41)), paint(top, lambda p, n: 1 + 0.16 * speckle(p, 1.6, 42))]
    for i in range(L(6, 5, 2)): o.append(box((3.4, 0.56, 1.0), (0, -10.9 + i * 0.44 * L(1, 1, 2.2), -0.78 + i * 0.25 * L(1, 1, 2.2)), M.oak, 0.03))
    for s in (1, -1):
        for i in range(L(7, 4, 0)): o.append(pole((s * 1.9, -10.9 + i * 0.62, 0), (s * 1.9, -10.9 + i * 0.62, 0.75 + i * 0.30), 0.11, M.bark, sides=L(10, 5, 3)))
    return o


@model("NorthEurope/palace@0")
def hall():
    """The chief's hall: gables crossed high, shields along its front, a porch of painted posts, carved posts and standards before it, two round houses beside it"""
    p = long_house(14.6, 6.2, 3.0, 43, (), 4.9)
    p += doorway(-6.2 / 2 * 1.02, 1.7, 2.3)
    porch = gable_thatch(2.2, 3.6, 2.5, 4.6, 44, thick=0.38, courses=1, sag=0.0, over=0.25); place(porch, (0, -3.9, 0), 90)
    p += porch + [pole((s * 1.3, -4.9, -0.3), (s * 1.3, -4.9, 2.9), 0.18, M.painted, sides=L(12, 6, 3)) for s in (1, -1)]
    if L.fine:
        for i in range(12):
            x = (i - 5.5) * 1.18
            if abs(x) < 1.8: continue
            p.append(move(lathe([(0.52, 0.0), (0.45, 0.11), (0.16, 0.15), (0, 0.28)], M.cloth2 if i % 2 else M.cloth, L(24, 10, 5), "shield"), (x, -3.30, 1.75), tilt=(90, 0)))
        for s in (1, -1): p.append(pole((s * 7.2, -3.5, 0), (s * 6.2, -3.0, 2.8), 0.14, M.oak, sides=L(10, 5, 3)))
    o = place(p, (0, 2.9, 0))
    o += place(round_house(2.3, seed=45), (-7.2, -3.0, 0), 30) + place(round_house(2.1, seed=46), (7.3, -2.9, 0), -30)
    for s in (1, -1):
        c = [lathe([(0.30, -0.3), (0.28, 1.7), (0.40, 2.15), (0.29, 2.5), (0.43, 3.1), (0.35, 3.6), (0.18, 4.0), (0, 4.2)], M.pale, L(24, 8, 5), "carved"), lathe([(0.33, 1.1), (0.34, 1.5), (0.30, 1.52)], M.painted, L(24, 8, 5), "ring")]
        o += place(c, (s * 3.0, -5.0, 0)) + standard(s * 4.5, -6.4, 8.6, 1.5, 3.4)
    o += place(hearth(0, 0, 0.8), (0, -3.9, 0))
    for x, y, t, w in ((-2.2, -6.2, 30, M.wool), (1.6, -5.4, 190, M.linen), (4.9, -4.7, 100, M.wool)): o += person(x, y, t, w)
    return o


if __name__ == "__main__":
    import family
    family.main("celtic", MODELS)

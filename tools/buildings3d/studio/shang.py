"""China in the first era: halls on beds of beaten earth, Erlitou and Zhengzhou. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
from craft import L, box, face, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle
from timber import *
from masonry import *

MODELS = {}


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = make
        return make
    return register


def bed(w, d, h, seed=1, steps=True, lift=0.0):
    """Beaten earth in layers, each a little proud of the next, steps of earth in front"""
    out, rows = [], L(5, 2, 1)
    for i in range(rows):
        k = 0.10 * (rows - 1 - i) + 0.05 * (i % 2)
        low = lift - 3 if i == 0 and lift == 0 else lift + h * i / rows
        b = box((w + k, d + k, lift + h * (i + 1) / rows - low), (0, 0, low), S.loess, 0.05)
        out.append(paint(b, lambda p, n, t=(0.92 if i % 2 else 1.02): t * (1 + 0.12 * speckle(p, 1.6, seed))))
    if steps and L.fine: out += flight(1.5, h, max(2, round(h / 0.24)), -d / 2, 0.30, S.loess, lift)
    return out


def hall(w, d, h=2.1, rise=2.5, lift=0.5, bays=5, seed=1, doors=None, double=False, posts=True):
    """Red posts, white walls between them set back behind a walk, thatch hipped and deep; great ones have a second, lower eave"""
    out = bed(w + 1.1, d + 1.2, lift, seed)
    z = lift
    room = box((w * 0.90, d * 0.74, h + (1.5 if double else 0)), (0, d * 0.05, z), S.white); paint(room, dirty(h, seed, 0.5, 0.2)); out.append(room)
    if posts:
        n = bays if L.fine else max(2, bays // 2)
        for i in range(n + 1):
            x = (i / n - 0.5) * w
            for y in (-d / 2, d / 2) if L.fine else (-d / 2,): out.append(pole((x, y, z - 0.05), (x, y, z + h - (0 if L.fine else 0.35)), 0.14, S.lacquer, sides=L(12, 6, 3)))
            if L.fine: out.append(lathe([(0.26, 0), (0.24, 0.10), (0, 0.11)], M.rock, L(14, 6, 4), "base", (x, -d / 2, z)))
        if L.fine: out.append(box((w + 0.3, 0.22, 0.24), (0, -d / 2, z + h - 0.12), S.lacquer, 0.03))
    for i in doors if doors is not None else (0,): out += doorway(-d * 0.32, 1.1, 1.6, x=i, z=z, frame=S.lacquer)
    if L.fine:
        for i in range(bays):
            x = ((i + 0.5) / bays - 0.5) * w * 0.9
            if all(abs(x - q) > 0.9 for q in (doors if doors is not None else (0,))): out.append(box((0.75, 0.10, 0.60), (x, -d * 0.325, z + 0.85), M.wattle))
    if double:
        out += place(thatch(w * 1.26, d * 1.52, h - 0.15, h + 1.25, ridge=w * 0.95, power=7, courses=1, thick=0.36, seed=seed, belly=0.02, sooty=False), (0, 0, z))
        top = place(thatch(w * 1.02, d * 1.10, h + 1.30, h + 1.3 + rise, ridge=w * 0.58, power=6, courses=2, thick=0.38, seed=seed + 3, belly=0.0, sooty=False), (0, 0, z)); out += top
        peak, run = z + h + 1.3 + rise, w * 0.58
    else:
        out += place(thatch(w * 1.22, d * 1.52, h - 0.20, h + rise, ridge=w * 0.66, power=6, courses=2, thick=0.38, seed=seed, belly=0.0, sooty=False), (0, 0, z))
        peak, run = z + h + rise, w * 0.66
    if L.fine:                      # ridge bound with straw and weighted with poles
        out.append(pole((-run / 2 - 0.15, 0, peak + 0.10), (run / 2 + 0.15, 0, peak + 0.10), 0.20, M.straw, sides=L(12, 6, 3)))
        for i in range(max(3, int(run / 1.1))):
            x = ((i + 0.5) / max(3, int(run / 1.1)) - 0.5) * run
            out += slight([pole((x - 0.1, s * 0.55, peak - 0.45), (x + 0.1, -s * 0.22, peak + 0.55), 0.06, M.silver, sides=L(8, 3, 3), cap=False) for s in (1, -1)])
    return out


@model("EastAsia/cottage@0")
def cottage():
    """Floor sunk in the ground, thatch down to it"""
    out = [lathe([(2.35, -0.6), (2.30, 0.22), (2.0, 0.34), (1.9, 0.10)], S.loess, L(60, 16, 8), "rim", oval=0.86)]
    out += thatch(5.0, 4.3, 0.55, 3.0, power=2.6, courses=3, seed=3, lift=[(270, 26, 0.75)], thick=0.36) + doorway(-1.95, 0.95, 1.25, leaf=False)
    return out + jar(-2.4, -1.9, 0.7) + jar(-1.9, -2.3, 0.5) + basket(2.2, -2.0, 0.36)


@model("EastAsia/house@0")
def house(): return hall(5.4, 2.8, 2.0, 2.1, 0.45, 4, 7, (-0.7,)) + jar(2.4, -2.6, 0.8) + jar(2.9, -2.2, 0.55)


@model("EastAsia/villa@0")
def villa(): return hall(6.8, 3.2, 2.2, 2.5, 0.75, 5, 9) + banner(-2.0, -1.72, 2.72, 0.8, 1.5) + banner(2.0, -1.72, 2.72, 0.8, 1.5) + jar(-3.2, -2.9, 0.8) + jar(3.2, -2.9, 0.8)


@model("EastAsia/row@0")
def row(): return hall(8.3, 2.5, 1.9, 1.8, 0.35, 7, 11, (-2.9, 0.0, 2.9)) + basket(-1.4, -2.3, 0.4) + woodpile(1.6, -2.3, 3, 1.3, 2)


@model("EastAsia/courtyard@0")
def courtyard():
    """Halls on three sides, a gate in a wall of beaten earth with a cap of thatch, a tree in the court"""
    yard = box((8.9, 7.8, 1.0), (0, 0, -0.95), S.loess); paint(yard, lambda p, n: 1 + 0.12 * speckle(p, 1.4, 15))
    out = [yard] + place(hall(6.4, 2.5, 2.0, 2.0, 0.40, 5, 16), (0, 2.25, 0))
    for s in (1, -1): out += place(hall(3.9, 1.9, 1.7, 1.5, 0.25, 3, 17 + s), (s * 3.15, -1.15, 0), -90 * s)
    for s in (1, -1): out.append(box((2.9, 0.42, 1.35), (s * 2.35, -3.65, 0), S.loess, 0.08)); out += place(gable_thatch(2.9, 0.95, 1.30, 1.75, 20 + s, thick=0.18, courses=1, sag=0, over=0.05), (s * 2.35, -3.65, 0))
    for s in (1, -1): out.append(pole((s * 0.80, -3.65, -0.1), (s * 0.80, -3.65, 2.1), 0.14, S.lacquer, sides=L(12, 6, 3)))
    return out + place(gable_thatch(2.1, 1.7, 1.95, 2.85, 23, thick=0.26, courses=1, sag=0, over=0.2), (0, -3.65, 0)) + small_tree(1.0, -0.7, 2.7, seed=5) + jar(-1.1, -1.4, 0.7) + person(-0.3, -2.0, 15)


@model("EastAsia/tenement@0")
def tenement(): return hall(5.6, 3.4, 2.1, 2.1, 0.60, 4, 25, double=True) + jar(2.6, -3.1, 0.85) + jar(-2.6, -3.0, 0.7)


W = 10.81


def beaten(w, h, t, seed, batter=0.24, rows=None):
    """Wall of beaten earth: every layer a board's height, the boards' marks left in it, holes where the ties were"""
    n, m = L(40, 6, 2), rows or L(16, 7, 1)
    def at(k, r, side, half):
        q = r / m
        turn = 2 * math.pi * k / n
        edge = 0.07 if half else 0.0
        return Vector(((k / n - 0.5) * w, side * (t / 2 + batter * h * (1 - q) - edge + 0.06 * noise.noise((math.cos(turn) * 1.4, math.sin(turn) * 1.4, r + seed))), h * q if r else -1.5))
    out = []
    for side in (-1, 1):
        rings = []
        for r in range(m + 1):
            rings.append([at(k, r, side, False) for k in range(n + 1)])
            if L.fine and 0 < r < m and side < 0: rings.append([at(k, r, side, True) for k in range(n + 1)])
        face_ = grid(rings if side < 0 else [q[::-1] for q in rings], S.loess, "face", smooth=False); out.append(face_)
    out.append(grid([[Vector(((k / n - 0.5) * w, -t / 2, h)) for k in range(n + 1)], [Vector(((k / n - 0.5) * w, t / 2, h)) for k in range(n + 1)]], S.floor, "walk"))
    for o in out: paint(o, lambda p, q: (1 + 0.11 * math.sin(p.z / h * m * math.pi) + 0.10 * speckle((p.x % w, p.y, p.z), 1.5, seed)) * (0.80 + 0.20 * min(1, max(0, p.z) / 1.0)))
    return out


@model("EastAsia/wall@0")
def wall():
    h, t = 4.3, 2.2
    out = beaten(W, h, t, 31) + [box((W, 0.45, 0.75), (0, -t / 2 + 0.24, h), S.loess)]
    if L.fine: out += slight([pole(((i + 0.5) / 8 * W - W / 2, -1.0 - 0.24 * (h - z), z), ((i + 0.5) / 8 * W - W / 2, -1.45 - 0.24 * (h - z), z), 0.09, M.oak, sides=L(8, 4, 3)) for i in range(8) for z in (1.5, 3.0)])
    return out + battlements(W, h + 0.75, S.loess, 7, (0.85, 0.42, 0.42), -t / 2 + 0.24)


def watchroom(w, z, seed):
    """Open room on red posts under a hipped roof"""
    out = [pole((a * w * 0.42, b * w * 0.42, z), (a * w * 0.42, b * w * 0.42, z + 1.75), 0.13, S.lacquer, sides=L(10, 5, 3)) for a in (1, -1) for b in (1, -1)]
    for t in range(4): out += place([box((w * 0.90, 0.12, 0.75), (0, -w * 0.43, z), M.wattle)], (0, 0, 0), 90 * t)
    return out + thatch(w * 1.52, w * 1.52, z + 1.55, z + 3.35, ridge=w * 0.30, power=6, courses=2, thick=0.32, seed=seed, belly=0.0, sooty=False)


@model("EastAsia/tower@0")
def tower():
    body = box((5.1, 5.1, 8.2), (0, 0, -3), S.loess, 0.12, taper=0.70); paint(body, lambda p, n: (1 + 0.10 * math.sin(p.z * 4.2) + 0.1 * speckle(p, 1.4, 35)) * (0.80 + 0.20 * min(1, max(0, p.z))))
    return [body] + watchroom(3.5, 5.2, 36)


@model("EastAsia/gate@0")
def gate():
    """Two towers of beaten earth, a hall on posts bridging the passage"""
    out = []
    for s in (1, -1):
        body = box((4.9, 5.0, 7.6), (0, 0, -3), S.loess, 0.12, taper=0.74); paint(body, lambda p, n: (1 + 0.10 * math.sin(p.z * 4.2) + 0.1 * speckle(p, 1.4, 37 + s)) * (0.80 + 0.20 * min(1, max(0, p.z))))
        out += place([body] + banner(0, -2.18, 4.3, 1.2, 2.4), (s * 3.35, 0, 0))
    out += [box((3.0, 2.9, 0.3), (0, 0, 3.55), M.oak, 0.03)]
    for s in (1, -1): out += [pole((s * 1.08, y, -0.3), (s * 1.08, y, 3.6), 0.17, S.lacquer, sides=L(12, 6, 3)) for y in (-1.3, 1.3)]
    w = 8.4
    out += [pole(((i / 5 - 0.5) * w, y, 4.55), ((i / 5 - 0.5) * w, y, 6.3), 0.13, S.lacquer, sides=L(10, 5, 3)) for i in range(6) for y in (-1.25, 1.25)]
    out += [box((w, 2.1, 1.5), (0, 0.1, 4.6), S.white), box((w + 0.5, 3.0, 0.16), (0, 0, 4.5), M.oak)] + thatch(w * 1.20, 4.4, 6.1, 8.2, ridge=w * 0.72, power=7, courses=2, thick=0.36, seed=39, belly=0.0, sooty=False)
    if L.fine: out += [box((1.05, 0.12, 3.0), (s * 1.02, 1.9, 0.02), M.oak, 0.02, turn=s * 82) for s in (1, -1)]
    return out


@model("EastAsia/podium@0")
def podium():
    """Two beds of beaten earth, one on the other, three flights of steps"""
    out = []
    for i, (w, d, h, y) in enumerate(((24.2, 20.4, 1.0, 0.0), (21.4, 15.0, 0.9, 1.9))):
        b = bed(w, d, h, 51 + i, False, 0.0 if i == 0 else 1.0); out += place(b, (0, y, 0))
    floor = box((21.2, 14.8, 0.04), (0, 1.9, 1.90), S.floor); out.append(paint(floor, lambda p, n: 1 + 0.10 * speckle(p, 2.0, 5)))
    for x in (-5.5, 0, 5.5): out += place(flight(2.1, 0.9, 4, -5.6, 0.36, S.chalk, 1.0), (x, 0, 0)) if x else place(flight(4.0, 0.9, 4, -5.6, 0.36, S.chalk, 1.0), (0, 0, 0))
    return out + flight(5.0, 1.0, 4, -10.2, 0.40, S.chalk)


@model("EastAsia/palace@0")
def palace():
    """The king's hall with two eaves at the north of its court, galleries along three sides, bronze cauldrons and standards before it"""
    o = hall(13.0, 5.8, 3.1, 3.0, 0.9, 8, 61, (-3.2, 0.0, 3.2), double=True); place(o, (0, 3.9, 0))
    for s in (1, -1):
        g = [box((9.0, 0.30, 2.0), (0, 0.95, 0), S.white)] + [pole(((i / 5 - 0.5) * 8.6, -0.75, 0), ((i / 5 - 0.5) * 8.6, -0.75, 1.9), 0.12, S.lacquer, sides=L(10, 5, 3)) for i in range(6)]
        g += gable_thatch(9.0, 3.2, 1.75, 3.1, 63 + s, thick=0.30, courses=1, sag=0.05, over=0.25)
        o += place(g, (s * 9.1, 0.0, 0), -90 * s)
    for i, x in enumerate((-4.5, -1.5, 1.5, 4.5)): o += banner(x, 0.85, 3.9, 1.1, 2.0, M.cloth if i in (0, 3) else M.cloth2)
    for s in (1, -1):
        for k in range(2):                                   # cauldrons on three legs
            c = [lathe([(0.30, 0.40), (0.62, 0.62), (0.66, 1.05), (0.74, 1.14), (0.58, 1.12), (0, 0.9)], M.bronze, L(28, 11, 6), "ding")] + [pole((math.cos(a) * 0.45, math.sin(a) * 0.45, 0), (math.cos(a) * 0.40, math.sin(a) * 0.40, 0.65), 0.10, M.bronze, sides=L(10, 4, 3)) for a in (0.5, 2.6, 4.7)]
            o += place(c, (s * (2.6 + k * 1.9), -2.3 - 0.3 * k, 0))
        o += standard(s * 3.4, -3.4, 8.4, 1.3, 3.2) + place([pole((0, 0, -0.2), (0, 0, 5.2), 0.20, S.lacquer, sides=L(12, 6, 3)), lathe([(0.24, 5.1), (0.50, 5.4), (0.34, 5.8), (0.52, 6.2), (0, 6.6)], M.bronze, L(20, 8, 5), "beast")], (s * 1.55, -2.9, 0))
    for x, y, t, m in ((-0.8, -3.0, 20, M.linen), (1.0, -1.2, 200, M.wool), (-5.6, -2.4, 300, M.linen), (5.4, -1.6, 80, M.wool)): o += person(x, y, t, m)
    return o


if __name__ == "__main__":
    import family
    family.main("shang", MODELS)

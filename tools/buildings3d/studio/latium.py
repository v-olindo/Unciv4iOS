"""Rome of the kings: huts of the Latial culture beside the first houses with tiles, as at Acquarossa; walls of tuff. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
from craft import L, box, carve, face, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle
from timber import *
from masonry import *

MODELS = {}


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = make
        return make
    return register


def hut(w=4.4, d=3.5, h=1.55, seed=1):
    """Oval, posts and daub, thatch held down by pairs of poles over the ridge, a porch on two posts"""
    out = round_wall(w / 2, h, seed, oval=d / w) + thatch(w * 1.34, d * 1.42, h - 0.35, h + 2.35, ridge=w * 0.42, power=2.3, seed=seed, lift=[(270, 22, 0.8)], thick=0.42)
    if L.fine:
        for i in range(5):
            x = (i / 4 - 0.5) * w * 0.40
            for s in (1, -1): out += slight([pole((x, s * d * 0.30, h + 1.25), (x, -s * 0.22, h + 2.85), 0.06, M.silver, sides=L(8, 4, 3))])
        for s in (1, -1): out.append(pole((s * 0.85, -d * 0.74, -0.3), (s * 0.82, -d * 0.72, 1.75), 0.10, M.oak, sides=L(10, 5, 3)))
        out.append(pole((-1.1, -d * 0.72, 1.76), (1.1, -d * 0.72, 1.80), 0.09, M.oak, sides=L(10, 5, 3)))
    return out + doorway(-d / 2, 1.0, 1.45)


def tiled_house(w, d, h=2.35, rise=1.15, doors=(0.0,), windows=(), porch=True, seed=1, wall=None):
    """Footing of tuff, mud brick washed with lime, a red band, tiles with painted boards, a porch on red posts"""
    wall = wall or S.lime
    body = box((w, d, h), (0, 0, 0), wall)
    out = openings(body, [(x, -d / 2, 0.05, 1.0, 1.6) for x in doors] + [(x, -d / 2, 1.15, 0.5, 0.5) for x in windows], S.lacquer)
    paint(out[0], dirty(h, seed))
    out += [box((w + 0.28, d + 0.28, 3.45), (0, 0, -3.0), S.tuff, 0.05)] + gables(w, d, h, rise, wall)
    if L.fine: out.append(box((w + 0.05, d + 0.05, 0.42), (0, 0, 0.45), S.red))
    out += tiled(w, d, h, rise, 0.42, 0.34, trim=S.red, seed=seed)
    if L.fine:
        for s in (1, -1): out.append(lathe([(0.16, h + rise + 0.1), (0.24, h + rise + 0.35), (0.10, h + rise + 0.6), (0, h + rise + 0.72)], S.ridge, L(14, 6, 4), "figure", (s * (w / 2 + 0.3), 0, 0)))
    if porch:
        y, n = -d / 2 - 1.55, max(3, int(w / 1.5))
        for i in range(n): x = (i / (n - 1) - 0.5) * (w - 0.4); out.append(pole((x, y, -0.2), (x, y, h * 0.76), 0.12, S.lacquer, sides=L(12, 6, 3)))
        out.append(box((w + 0.1, 0.18, 0.18), (0, y, h * 0.74), S.lacquer, 0.02))
        lean = grid([[Vector(((k / 2 - 0.5) * (w + 0.5), y - 0.38, h * 0.74)) for k in range(3)], [Vector(((k / 2 - 0.5) * (w + 0.5), -d / 2, h * 0.99)) for k in range(3)]], S.tile, "lean-to", smooth=False)
        if L.fine: modify(lean, "SOLIDIFY", thickness=0.14, offset=-1); settle(lean)
        out.append(paint(lean, lambda p, q: 1 + 0.14 * speckle(p, 1.1, seed)))
    return out


@model("Mediterranean/cottage@0")
def cottage(): return hut(4.1, 3.3, 1.5, 3) + jar(-2.5, -1.9, 0.75) + woodpile(2.8, -1.4, -40, 1.3, 2)


@model("Mediterranean/house@0")
def house(): return tiled_house(5.4, 3.1, doors=(-1.0,), windows=(0.9, 1.9), seed=7) + jar(1.6, -2.6, 0.85) + jar(2.2, -2.5, 0.6) + basket(-2.4, -2.7, 0.36)


@model("Mediterranean/villa@0")
def villa(): return tiled_house(7.2, 3.3, 2.6, 1.3, (-1.8, 1.8), (-0.4, 0.4), seed=9) + place(tiled_house(3.0, 2.4, 2.1, 0.95, (0.0,), porch=False, seed=10), (-4.2, -1.9, 0), 90) + small_tree(3.9, -2.7, 2.6, seed=3) + jar(-1.6, -2.9, 0.9)


@model("Mediterranean/row@0")
def row(): return tiled_house(9.0, 2.7, 2.2, 1.0, (-3.3, -0.9, 1.5, 3.6), (-2.1, 0.3, 2.6), seed=12) + awning(-3.2, -3.1, 0, 1.6, 1.2, 1.6, M.cloth) + basket(-3.2, -3.0, 0.38) + jar(3.0, -2.6, 0.8)


@model("Mediterranean/courtyard@0")
def courtyard():
    """Rooms on three sides of a court with a well, closed by a wall with a roofed gate"""
    yard = box((8.8, 7.4, 1.0), (0, 0, -0.95), M.earth); paint(yard, lambda p, n: 1 + 0.14 * speckle(p, 1.3, 15))
    out = [yard] + place(tiled_house(8.6, 2.6, 2.4, 1.1, (-2.3, 0.0, 2.3), (), seed=16, porch=True), (0, 2.3, 0))
    for s in (1, -1): out += place(tiled_house(4.2, 2.1, 2.0, 0.85, (0.2 * s,), (), False, 17 + s), (s * 3.25, -1.25, 0), -90 * s)
    for s in (1, -1): out += [box((1.4, 0.35, 1.5), (s * 1.45, -3.45, 0), S.lime, 0.04)]
    out += [box((0.24, 0.30, 2.0), (s * 0.72, -3.45, 0), S.lacquer, 0.03) for s in (1, -1)] + place(tiled(1.9, 0.5, 2.0, 0.28, 0.30, 0.1, seed=19), (0, -3.45, 0))
    out += [lathe([(0.60, 0), (0.58, 0.55), (0.44, 0.56), (0.44, 0.2), (0, 0.2)], S.tuff, L(24, 9, 6), "well", (0, -0.9, 0.05), smooth=False), lathe([(0.43, 0.36), (0, 0.36)], S.water, L(24, 9, 5), "water", (0, -0.9, 0))]
    return out + person(0.9, -1.6, 40) + jar(-1.0, -1.9, 0.7)


@model("Mediterranean/tenement@0")
def tenement():
    """House of a great family, two floors, a gallery above the porch"""
    out = tiled_house(5.8, 3.5, 4.0, 1.35, (-1.3, 1.3), (), porch=False, seed=21)
    if L.fine: out += [o for x in (-1.9, -0.6, 0.7, 2.0) for o in (box((0.55, 0.05, 0.75), (x, -1.78, 2.65), M.dark), box((0.8, 0.14, 0.12), (x, -1.80, 3.4), S.lacquer))]
    for i in range(5): x = (i / 4 - 0.5) * 5.4; out.append(pole((x, -3.0, -0.2), (x, -3.0, 2.1), 0.13, S.lacquer, sides=L(12, 6, 3)))
    out += [box((5.8, 1.45, 0.16), (0, -2.45, 2.05), M.oak)]
    if L.fine: out += [pole((-2.9, -3.1, 2.9), (2.9, -3.1, 2.9), 0.06, S.lacquer, sides=4)] + [pole((i * 0.58 - 2.9, -3.1, 2.2), (i * 0.58 - 2.9, -3.1, 2.9), 0.04, S.lacquer, sides=3, cap=False) for i in range(11)]
    return out + banner(0, -3.14, 2.86, 0.9, 0.9) + jar(2.4, -3.5, 0.8)


W = 10.81


@model("Mediterranean/wall@0")
def wall():
    """Two faces of dressed tuff, earth between, a breastwork"""
    h, t = 3.9, 2.1
    out = stones((-W / 2, -t / 2), (W / 2, -t / 2), 0, h, 5, 1.55, S.tuff, 31, 0.03, skew=0.05) + [grid([[Vector((W / 2, t / 2, -1.5)), Vector((-W / 2, t / 2, -1.5))], [Vector((W / 2, t / 2 - 0.1, h)), Vector((-W / 2, t / 2 - 0.1, h))]], S.tuff, "back", smooth=False)]
    out += [box((W, t, 0.10), (0, -0.02, h - 0.1), M.earth), box((W, 0.55, 0.85), (0, -t / 2 + 0.22, h), S.tuff, 0.0)]
    return out + battlements(W, h + 0.85, S.tuff, 6, (1.05, 0.50, 0.50), -t / 2 + 0.22)


@model("Mediterranean/tower@0")
def tower():
    out = block_tower(3.9, 5.6, 7, 1.5, S.tuff, 33, 0.03, M.earth, 0.05)
    out += crown(3.9, 5.6, S.tuff, 3)
    if L.fine:
        for t in range(4): out += place([box((0.34, 0.16, 0.85), (0, -2.06, 3.4), M.dark)], (0, 0, 0), 90 * t)
    return out


@model("Mediterranean/gate@0")
def gate():
    """Towers with a passage under an arch of wedge stones, 3.2 m wide for the street through it"""
    out = []
    for s in (1, -1):
        t = block_tower(3.2, 5.5, 6, 1.3, S.tuff, 40 + s * 4, 0.03, M.earth, 0.05) + crown(3.2, 5.5, S.tuff, 3, (0.74, 0.42, 0.75))
        out += place(t + banner(0, -1.84, 4.8, 1.2, 2.5), (s * 3.45, 0, 0))
    block = box((3.9, 2.5, 4.6), (0, 0, 0), S.tuff)
    cut = box((3.2, 4.0, 1.85), (0, 0, -0.1), M.dark)
    bow = move(lathe([(0, -2.0), (1.6, -2.0), (1.6, 2.0), (0, 2.0)], M.dark, L(32, 12, 6), "bow"), (0, 0, 1.75), tilt=(90, 0))
    out.append(paint(carve(block, cut, bow), lambda p, n: 1 + 0.10 * speckle(p, 1.0, 5)))
    if L.fine:
        n = 11
        for i in range(n): a = math.pi * (i + 0.5) / n; out.append(move(box((0.46, 0.25, 0.50), (0, 0, 1.58), S.tuff, 0.04), (0, -1.27, 1.75), tilt=(0, 90 - math.degrees(a))))
        for s in (1, -1): out.append(box((1.5, 0.12, 2.9), (s * 1.62, 1.95, 0.02), M.oak, 0.02, turn=s * 84))
    return out + battlements(3.6, 4.6, S.tuff, 3, (0.78, 0.42, 0.62), -1.0)


@model("Mediterranean/temple@0")
def temple():
    """Etruscan temple on its stage: three cells behind a porch two columns deep, wide eaves, painted boards, gods of terracotta along the ridge"""
    o, lift = [], 1.1
    w, d = 7.2, 9.6
    c = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    for i in range(4): o += stones(c[i], c[(i + 1) % 4], 0, lift - 0.2, 2, 1.5, S.tuff, 91 + i, 0.02, skew=0.03, corner=True)
    o += [box((w + 0.3, d + 0.3, 0.22), (0, 0, lift - 0.21), S.tuff, 0.06)] + flight(3.2, lift, 5, -d / 2 - 0.1, 0.36, S.chalk)
    t, h, rise = [], 3.3, 1.7
    body = box((w - 0.9, d * 0.52, h), (0, 2.1, 0), S.cream); t += openings(body, [(x, 2.1 - d * 0.26, 0.05, 1.05, 2.3) for x in (-2.05, 0.0, 2.05)], S.lacquer); paint(body, dirty(h, 93, 0.5, 0.18))
    for x in (-2.95, -1.0, 1.0, 2.95):
        for y in (-4.2, -2.3): t += column(x, y, 0, h, 0.27, S.lacquer, "fluted", S.ochre if L.fine else None)
    t += [box((w - 0.7, 0.42, 0.40), (0, -4.2, h - 0.05), S.cream, 0.04), box((w - 0.7, 0.08, 0.26), (0, -4.45, h + 0.05), S.red)]
    t += place(tiled(d + 0.3, w - 0.5, h + 0.28, rise, 0.85, 0.40, trim=S.red, seed=94), (0, 0.15, 0), 90)
    t += [face([(-w / 2 + 0.2, -4.35, h + 0.3), (w / 2 - 0.2, -4.35, h + 0.3), (0, -4.35, h + rise + 0.2)], S.cream), face([(w / 2 - 0.2, 4.7, h), (-w / 2 + 0.2, 4.7, h), (0, 4.7, h + rise + 0.2)], S.cream)]
    for i in range(4 if L.fine else 2): t.append(lathe([(0.24, 0), (0.32, 0.45), (0.17, 0.95), (0.24, 1.15), (0, 1.5)], (S.ridge, S.ochre)[i % 2], L(18, 7, 4), "god", (0, -4.5 + i * (2.9 if L.fine else 8.7), h + rise + 0.42)))
    t += banner(-1.0, -4.55, h - 0.15, 0.8, 1.6) + banner(1.0, -4.55, h - 0.15, 0.8, 1.6, M.cloth2)
    return o + place(t, (0, 0, lift)) + [box((1.2, 0.8, 0.85), (-2.7, -6.3, 0), S.tuff, 0.05), lathe([(0.22, 0.85), (0.16, 1.0), (0, 1.35)], M.fire, L(14, 6, 4), "fire", (-2.7, -6.3, 0))] + person(-1.8, -6.6, 80, M.linen)


@model("Mediterranean/podium@0")
def podium():
    """Stage of dressed tuff with a moulding, as under the first temples"""
    w, d, h = 23.4, 19.2, 1.9
    c = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    out = []
    for i in range(4): out += stones(c[i], c[(i + 1) % 4], 0, h - 0.25, 2, 2.0, S.tuff, 51 + i, 0.02, skew=0.03, corner=True)
    top = box((w + 0.35, d + 0.35, 0.28), (0, 0, h - 0.27), S.tuff, 0.08); out.append(top)
    floor = box((w - 0.5, d - 0.5, 0.04), (0, 0, h), S.slab); out.append(paint(floor, lambda p, n: 1 + 0.10 * speckle(p, 2.0, 5)))
    return out + flight(5.6, h, 7, -d / 2 - 0.12, 0.42, S.chalk) + [box((0.6, 3.2, h + 0.5), (s * 3.15, -d / 2 - 1.5, 0), S.tuff, 0.07) for s in (1, -1)]


@model("Mediterranean/palace@0")
def palace():
    """The king's hall: a deep porch of swelling red columns under a painted gable with figures of terracotta, wings with porticoes, an altar and standards before it"""
    o = []
    w, d, h, rise = 9.0, 7.4, 4.5, 2.5
    body = box((w, d, h), (0, 2.6, 0), S.lime); o += openings(body, [(0, -1.1, 0.05, 1.6, 3.0), (-2.9, -1.1, 0.05, 1.1, 2.5), (2.9, -1.1, 0.05, 1.1, 2.5)], S.lacquer); paint(o[0], dirty(h, 61))
    o += [box((w + 0.06, d + 0.06, 0.9), (0, 2.6, 0.02), S.red)]
    for x in (-3.9, -1.35, 1.35, 3.9):
        for y in (-4.6,) + ((-2.8,) if abs(x) > 2 else ()): o += column(x, y, 0, h - 0.25, 0.36, S.lacquer, "fluted", S.ochre if L.fine else None)
    o += [box((w + 0.6, 0.55, 0.60), (0, -4.6, h - 0.28), S.cream, 0.05), box((w + 0.8, 0.10, 0.24), (0, -4.92, h - 0.10), S.red)]
    deep = d + 4.0
    roof = place(tiled(deep + 0.4, w, h + 0.25, rise, 0.75, 0.55, trim=S.red, seed=62), (0, 0.55, 0), 90); o += roof
    front = face([(-w / 2, -4.75, h + 0.25), (w / 2, -4.75, h + 0.25), (0, -4.75, h + rise + 0.15)], S.cream); o.append(front)
    o.append(face([(w / 2, 6.35, h + 0.0), (-w / 2, 6.35, h + 0.0), (0, 6.35, h + rise + 0.15)], S.lime))
    if L.fine:
        for s in (1, -1): o += [pole((s * (w / 2 + 0.55), -5.15, h - 0.10), (0, -5.15, h + rise + 0.36), 0.15, S.red, sides=L(10, 5, 3)), lathe([(0.24, 0), (0.34, 0.4), (0.16, 0.8), (0.22, 1.0), (0, 1.3)], S.ridge, L(18, 7, 4), "figure", (s * (w / 2 + 0.45), -5.05, h + 0.1))]
        o += [lathe([(0.30, 0), (0.44, 0.5), (0.20, 1.1), (0.28, 1.35), (0, 1.75)], S.ridge, L(18, 7, 4), "figure", (0, -5.0, h + rise + 0.3)), move(lathe([(0.62, 0), (0.50, 0.14), (0, 0.24)], M.cloth, L(28, 12, 6), "shield"), (0, -4.8, h + 1.05), tilt=(90, 0))]
        for i in range(7): o.append(lathe([(0.13, 0), (0.18, 0.24), (0, 0.42)], S.ridge, L(12, 5, 3), "antefix", (-4.85, -4.0 + i * 1.6, h - 0.28))); o.append(lathe([(0.13, 0), (0.18, 0.24), (0, 0.42)], S.ridge, L(12, 5, 3), "antefix", (4.85, -4.0 + i * 1.6, h - 0.28)))
    for x in (-2.62, 0.0, 2.62): o += banner(x, -4.92, h - 0.34, 1.0, 1.9, M.cloth if x else M.cloth2)
    for s in (1, -1): o += place(tiled_house(8.0, 2.9, 2.7, 1.2, (-2.2, 0.0, 2.2), (), True, 63 + s), (s * 8.9, 1.6, 0), -90 * s)
    o += [box((1.9, 1.2, 0.9), (0, -7.4, 0), S.tuff, 0.06), box((2.2, 1.5, 0.18), (0, -7.4, 0.9), S.chalk, 0.05), lathe([(0.34, 1.08), (0.26, 1.25), (0, 1.7)], M.fire, L(14, 6, 4), "fire", (0, -7.4, 0))]
    for s in (1, -1): o += standard(s * 4.6, -7.7, 8.2, 1.3, 3.0) + small_tree(s * 6.3, -6.6, 2.7, seed=70 + s)
    for x, y, t, m in ((-1.7, -6.9, 60, M.linen), (1.6, -8.0, 250, M.wool), (2.5, -6.3, 140, M.linen)): o += person(x, y, t, m)
    return o


if __name__ == "__main__":
    import family
    family.main("latium", MODELS)

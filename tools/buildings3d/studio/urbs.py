"""Rome of the Republic and the first emperors: atrium houses, blocks of flats with shops, walls of dressed stone, temples on a high stage. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
import random
from craft import L, box, carve, face, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle, within
from timber import *
from masonry import *
from storeys import *

MODELS = {}


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = out_on_the_land(name, make)
        return make
    return register


def block(w, d, floors=1, storey=2.0, front=None, seed=1, roof="gable", rise=None, wall=None, band=0.75, bays=None, doors=(0,), back=True, shutters=True, over=0.42, sides=1, base=True):
    """Plastered house: red along its foot, windows with shutters, a string course below each floor, tiles"""
    wall = wall or S.lime
    bays = bays or max(1, round(w / 1.9))
    h = floors * storey
    at = lambda f: windows(w, bays, f * storey + storey * 0.38, (0.46, 0.62))
    holes = front if front is not None else [hole(((i + 0.5) / bays - 0.5) * w, 0.03, 0.85, 1.5, "door") if i in doors else q for i, q in enumerate(at(0))]
    for f in range(1, floors): holes = holes + at(f)
    side = [q for f in range(floors) for q in windows(d, sides, f * storey + storey * 0.42, (0.36, 0.5))] if sides else []
    out = shell(w, d, h, wall, holes, [q for f in range(floors) for q in windows(w, bays, f * storey + storey * 0.42, (0.40, 0.55), (0,))] if back else (), side, side, band=(band, S.pompeii) if band else None, trim=S.travertine, seed=seed, shutters=M.painted if shutters else None)
    if L.fine:
        if base: out.append(box((w + 0.16, d + 0.16, 1.16), (0, 0, -1.0), S.travertine, 0.04))
        for f in range(1, floors): out.append(box((w + 0.10, d + 0.10, 0.10), (0, 0, f * storey - 0.05), S.travertine))
    rise = rise or min(w, d) * 0.24
    if roof == "gable": out += gabled(w, d, h, rise, wall, over, 0.30, trim=S.ridge, seed=seed) if w >= d else place(gabled(d, w, h, rise, wall, over, 0.30, trim=S.ridge, seed=seed), (0, 0, 0), 90)
    elif roof == "hip": out += hipped(w, d, h, rise, over, seed=seed, board=S.ridge)
    return out


@model("Mediterranean/cottage@=1", "works/Mediterranean/cottage@=1")
def cottage(): return block(4.2, 3.0, 1, 2.15, seed=3, bays=2) + jar(2.6, -1.7, 0.8) + jar(3.0, -1.2, 0.6) + basket(-1.9, -2.0, 0.3) + small_tree(-2.9, -1.5, 2.1, seed=2)


@model("Mediterranean/house@=1", "works/Mediterranean/house@=1")
def house():
    out = place(block(4.0, 3.5, 2, 1.95, seed=5, bays=2, doors=(1,)), (-1.0, 0, 0)) + place(block(2.5, 2.9, 1, 2.0, seed=6, bays=1, doors=(), sides=0), (2.2, 0.15, 0))
    return out + place(balcony(0.0, -1.75, 2.05, 2.0, 0.85, cloth=M.cloth), (-1.6, 0, 0)) + jar(3.0, -1.8, 0.8) + woodpile(2.0, -1.85, 0, 1.0, 2, 0.5)


@model("Mediterranean/villa@=1", "works/Mediterranean/villa@=1")
def villa():
    """Long house with a portico before it, a tower room at its end"""
    out = place(block(6.6, 2.7, 1, 2.2, seed=8, bays=4, doors=(1, 2)), (0.3, 1.2, 0)) + place(block(2.3, 2.3, 2, 2.15, seed=9, bays=1, doors=(), roof="hip"), (-2.6, 1.6, 0))
    out += place(porch(4.6, -0.15, 1.35, 1.75, 5, S.marble, S.tile, S.travertine, 0.12, style="doric", seed=10), (1.3, 0, 0))
    for x, s in ((-3.5, 1), (-1.9, 2), (4.0, 3)): out += cypress(x, -1.3, 3.2 + 0.3 * s, s)
    return out + hedge(1.3, -2.5, 3.6, 0.45, 0.45, 4) + jar(-2.7, -0.3, 0.8) + person(0.3, -1.9, 30, M.linen)


@model("Mediterranean/row@=1")
def row():
    """Three houses wall to wall, shops in the ground floor"""
    out = []
    for i, (x, w, f, d) in enumerate(((-3.0, 2.6, 2, 3.4), (0.0, 3.2, 3, 3.7), (2.95, 2.6, 2, 3.3))):
        out += place(block(w, d, f, 1.9, shop_holes(w, 2, 1.55, (1,) if i == 2 else ()) + ([hole(0.65, 0.03, 0.8, 1.45, "door")] if i == 2 else []), seed=12 + i, wall=(S.lime, S.rose, S.lime)[i], sides=0), (x, 0, 0))
        out += place(shops(w, -d / 2, 2, 1.75, (1,) if i == 2 else ()), (x, 0, 0))
    return out + balcony(0.0, -1.85, 3.85, 2.3, 0.8, cloth=M.cloth) + person(-1.5, -3.1, 200, M.wool)


@model("Mediterranean/courtyard@=1")
def domus():
    """House around an atrium whose roofs bring the rain to a pool; behind it a garden in a colonnade; shops on the street"""
    w, d, h, o = 9.0, 8.4, 2.5, []
    o += shell(w, d, h, S.lime, shop_holes(8.4, 5, 1.7, (2,)) + [hole(0, 0.05, 1.05, 2.0, "door")], windows(w, 4, 1.5, (0.4, 0.4)), windows(d, 4, 1.5, (0.36, 0.4)), windows(d, 4, 1.5, (0.36, 0.4)), band=(0.8, S.pompeii), trim=S.travertine, seed=21, top=False)
    o += shops(8.4, -d / 2, 5, 1.85, (2,)) + [box((1.9, 0.26, 0.30), (0, -d / 2 - 0.06, 2.1), S.travertine, 0.04)] + banner(0, -d / 2 - 0.22, 2.9, 0.7, 0.7)
    front, rear = -2.15, 2.05                     # middles of atrium and garden
    o += place(inward(w + 0.5, 4.6, 1.8, 1.3, h + 0.85, h - 0.05, seed=22), (0, front, 0)) + place(inward(w + 0.5, 4.3, 5.8, 2.3, h + 0.65, h - 0.25, seed=26), (0, rear, 0))
    o += [box((w + 0.1, 0.28, 0.80), (0, y, h - 0.08), S.lime) for y in (-d / 2 + 0.1, (front + rear) / 2, d / 2 - 0.1)] + [box((0.28, d - 0.50, 0.76), (s * (w / 2 - 0.1), 0, h - 0.08), S.lime) for s in (1, -1)]
    o += [pole((-w / 2 - 0.1, y, h + 0.74), (w / 2 + 0.1, y, h + 0.74), 0.20, S.ridge, sides=L(12, 5, 3)) for y in (-d / 2 + 0.1, (front + rear) / 2, d / 2 - 0.1)] + [pole((s * (w / 2 - 0.1), -d / 2, h + 0.70), (s * (w / 2 - 0.1), d / 2, h + 0.70), 0.20, S.ridge, sides=L(12, 5, 3)) for s in (1, -1)]
    o += place(paved(2.6, 2.2, 1.0, 0.1, S.slab, foot=False) + pool(0, 0, 1.0, 0.6, 1.1, lip=0.14), (0, front, 0))
    green = box((6.4, 2.9, 0.1), (0, rear, 0.5), M.turf); o.append(green)
    o += pool(0, rear, 2.4, 0.55, 0.6, lip=0.14)
    if L.fine:
        o += posts(line((-2.8, rear - 1.15), (2.8, rear - 1.15), 6) + line((-2.8, rear + 1.15), (2.8, rear + 1.15), 6) + [(-2.8, rear), (2.8, rear)], h - 0.85, 0.10, S.marble, 0.6, "doric", L(20, 6, 4))
        for s in (1, -1): o += hedge(s * 1.9, rear, 0.9, 0.5, 0.45, 5 + s, 0.55) + statue(s * 1.9, rear + 0.05, 0.6, 1.0, M.bronze, 0.4)
    for s in (1, -1): o += cypress(s * 2.45, rear + 0.2, 2.9, 30 + s, 0.5)
    return o


@model("Mediterranean/tenement@=1")
def insula():
    """Shops below, flats on three floors above, balconies on the first, a stair door between"""
    w, d = 6.2, 4.0
    o = block(w, d, 4, 1.95, shop_holes(w, 4, 1.6, (1,)) + [hole((1.5 / 4 - 0.5) * w, 0.03, 0.75, 1.5, "door")], seed=31, bays=4, wall=S.rose, sides=2, over=0.5)
    o += shops(w, -d / 2, 4, 1.8, (1,)) + balcony(-1.6, -d / 2, 2.05, 2.3, 0.8, cloth=M.cloth) + balcony(1.6, -d / 2, 2.05, 2.3, 0.8, cloth=M.linen) + balcony(0.0, -d / 2, 5.95, 2.0, 0.7)
    if L.fine: o += [pole((-2.6, -2.35, 4.9), (2.6, -2.35, 4.9), 0.02, M.silver, sides=3, cap=False)] + slight([box((0.5, 0.03, 0.55), (x, -2.35, 4.34), m) for x, m in ((-2.0, M.linen), (-1.3, M.wool), (0.9, M.linen), (1.9, S.blue))])
    return o + person(2.8, -3.6, 120, M.linen)


W = 10.81


@model("Mediterranean/wall@=1")
def wall():
    """Great blocks laid flat and on end, a walk of slabs behind the breastwork"""
    h, t = 4.4, 2.0
    o = stones((-W / 2, -t / 2), (W / 2, -t / 2), 0, h, 6, 1.30, S.travertine, 41, 0.02, 0.03, 0.07, 0.01) + [grid([[Vector((W / 2, t / 2, -1.5)), Vector((-W / 2, t / 2, -1.5))], [Vector((W / 2, t / 2 - 0.1, h)), Vector((-W / 2, t / 2 - 0.1, h))]], S.travertine, "back", smooth=False)]
    o += [box((W, t, 0.10), (0, -0.02, h - 0.06), S.slab), box((W, t * 0.5, 0.16), (0, -t / 4 - 0.06, h - 0.02), S.travertine), box((W, 0.42, 0.62), (0, -t / 2 + 0.16, h + 0.1), S.travertine)]
    return within(o + battlements(W, h + 0.72, S.travertine, 6, (1.05, 0.42, 0.55), -t / 2 + 0.16), W / 2)


def turret(w, h, seed):
    """Square tower with a room under a low roof of tiles: openings for engines on all sides"""
    o = block_tower(w, h, 7, 1.25, S.travertine, seed, 0.015, S.slab, 0.01)
    o.append(box((w + 0.34, w + 0.34, 0.22), (0, 0, h - 0.06), S.travertine, 0.05))
    q = w - 0.2
    o += place(shell(q, q, 1.75, S.travertine, *[[hole(x, 0.35, 0.62, 1.0, "slit") for x in (-q * 0.24, q * 0.24)]] * 4, z=0, foot=False, seed=seed), (0, 0, h + 0.14))
    return o + hipped(q, q, h + 1.88, 0.95, 0.38, seed=seed, board=S.ridge) + (figure(0, 0, h + 2.85, 0.6, M.bronze) if L.fine else [])


@model("Mediterranean/tower@=1")
def tower(): return turret(3.7, 5.3, 51)


@model("Mediterranean/gate@=1")
def gate():
    """Arch of wedge stones between two towers, an inscription and windows over it"""
    o = []
    for s in (1, -1): o += place(turret(3.1, 5.2, 55 + s) + banner(0, -1.72, 4.7, 1.1, 2.3), (s * 3.42, 0, 0))
    block_ = box((3.9, 2.4, 5.5), (0, 0, 0), S.travertine)
    cut = box((3.2, 4.0, 1.95), (0, 0, -0.1), M.dark)
    bow = move(lathe([(0, -2.0), (1.6, -2.0), (1.6, 2.0), (0, 2.0)], M.dark, L(32, 12, 6), "bow"), (0, 0, 1.85), tilt=(90, 0))
    o.append(paint(carve(block_, cut, bow), lambda p, n: 1 + 0.10 * speckle(p, 1.0, 5)))
    if L.fine:
        n = 11
        for i in range(n): a = math.pi * (i + 0.5) / n; o.append(move(box((0.46, 0.24, 0.52), (0, 0, 1.58), S.marble, 0.03), (0, -1.22, 1.85), tilt=(0, 90 - math.degrees(a))))
        o += [box((3.6, 0.16, 0.62), (0, -1.24, 4.05), S.marble, 0.04), box((2.9, 0.06, 0.34), (0, -1.33, 4.19), M.bronze), box((4.0, 2.6, 0.18), (0, 0, 4.85), S.marble, 0.04)]
        for s in (1, -1): o.append(box((1.5, 0.12, 2.9), (s * 1.62, 1.95, 0.02), M.oak, 0.02, turn=s * 84))
    return o + battlements(3.6, 5.5, S.travertine, 3, (0.78, 0.42, 0.55), -0.95) + statue(0, -0.9, 5.45, 1.3, M.bronze, 0.3)


def temple_front(w, depth, h, count, r, rise, lift, sides=2, cella=0.56, seed=1, roof=None, gold=None):
    """Hall behind a porch of marble columns, half columns along its walls, a pediment with figures"""
    gold = gold or S.gold
    o = []
    q = w - 1.0
    body = shell(q, depth * cella, h, S.marble, [hole(0, 0.02, 1.5, h * 0.72, "door")], foot=False, trim=S.marble, seed=seed); o += place(body, (0, depth * (0.5 - cella / 2) - 0.3, 0))
    xs = [x for x, _ in line((-w / 2 + r * 1.7, 0), (w / 2 - r * 1.7, 0), count)]
    spots = [(x, -depth / 2 + r * 1.8) for x in xs] + ([(x, -depth / 2 + r * 1.8 + 1.7) for x in (xs[0], xs[-1])] if sides > 1 else [])
    o += posts(spots, h, r, S.shaft, 0, "corinthian", L(32, 8, 4))
    along = 3 if L.fine else 0
    for s in (1, -1): o += posts([(s * (q / 2 + 0.03), depth * (0.5 - cella) - 0.3 + 0.15 + (depth * cella - 0.3) * i / max(1, along - 1)) for i in range(along)], h, r * 0.8, S.shaft, 0, "corinthian", L(24, 6, 4))
    o += [box((w + 0.1, depth, 0.34), (0, 0, h), S.marble, 0.04), box((w + 0.34, depth + 0.2, 0.16), (0, 0, h + 0.34), S.marble, 0.04)]
    if L.fine: o += slight([box((0.15, 0.12, 0.12), (x, -depth / 2 - 0.08, h + 0.22), S.marble) for x in [(-0.5 + (i + 0.5) / 14) * w for i in range(14)]])
    o += place(gabled(depth, w - 0.2, h + 0.44, rise, S.marble, 0.24, 0.20, roof, seed=seed), (0, 0, 0), 90) + pediment(w - 0.1, -depth / 2 - 0.14, h + 0.50, rise - 0.05, S.pompeii, S.marble, seed=seed)
    if L.fine:
        for x, k in ((0, 1.0), (-w * 0.16, 0.72), (w * 0.16, 0.72), (-w * 0.28, 0.42), (w * 0.28, 0.42)): o += figure(x, -depth / 2 - 0.22, h + 0.52, rise * 0.66 * k, gold)
    o += figure(0, -depth / 2, h + rise + 0.6, 1.1, gold) + [p for s in (1, -1) for p in figure(s * (w / 2 + 0.05), -depth / 2, h + 0.55, 0.75, gold)]
    return place(o, (0, 0, lift))


@model("Mediterranean/temple@=1")
def temple():
    """On a high stage with stairs in front only: six columns of marble, a garlanded altar before them"""
    w, d, lift = 7.0, 9.4, 1.45
    o = [paint(box((w + 0.9, d + 0.5, lift + 1.0), (0, 0.9, -1.0), S.travertine, 0.05), lambda p, n: 1 + 0.10 * speckle(p, 1.3, 61)), box((w + 1.15, d + 0.75, 0.24), (0, 0.9, lift - 0.20), S.marble, 0.06), box((w + 1.15, d + 0.75, 0.24), (0, 0.9, 0), S.marble, 0.08)]
    o += flight(4.4, lift, 7, 0.9 - d / 2 - 0.25, 0.30, S.marble) + [box((0.85, 2.3, lift + 0.05), (s * 2.7, 0.9 - d / 2 - 1.3, 0), S.marble, 0.06) for s in (1, -1)]
    o += place(temple_front(w, d, 4.2, 6, 0.27, 1.55, lift + 0.03, seed=62), (0, 0.9, 0))
    for s in (1, -1): o += statue(s * 2.7, 0.9 - d / 2 - 1.9, lift, 1.35, S.gold, 0.3)
    return o + [box((1.5, 0.95, 1.0), (0, -7.0, 0), S.marble, 0.07), lathe([(0.26, 1.0), (0.20, 1.15), (0, 1.55)], M.fire, L(14, 6, 4), "fire", (0, -7.0, 0))] + person(-1.5, -7.1, 90, M.linen) + person(1.5, -6.6, 250, M.wool)


@model("Mediterranean/palace@=1")
def palatine():
    """A front like a temple's between two wings of two floors with arcades, round a garden with a long pool, as on the Palatine"""
    w, d, lift = 22.6, 18.0, 1.6
    o = []
    c = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    for i in range(4): o += stones(c[i], c[(i + 1) % 4], 0, lift - 0.25, 2, 2.2, S.travertine, 71 + i, 0.01, 0.03, 0.06, 0.01, corner=True)
    o += [box((w + 0.35, d + 0.35, 0.26), (0, 0, lift - 0.25), S.marble, 0.07), paint(box((w - 0.4, d - 0.4, 0.05), (0, 0, lift), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 2.0, 7))]
    o += flight(6.0, lift, 6, -d / 2 - 0.12, 0.38, S.marble) + [box((0.8, 2.5, lift + 0.25), (s * 3.45, -d / 2 - 1.15, 0), S.travertine, 0.06) for s in (1, -1)]
    t = place(temple_front(9.0, 8.2, 4.9, 6, 0.33, 2.0, 0.0, seed=75), (0, 4.5, 0))
    for x in (-2.55, 0.0, 2.55): t += banner(x, 0.15, 4.75, 0.95, 2.1, M.cloth if x else M.cloth2)
    for s in (1, -1):
        wing, long, deep = [], 11.4, 3.2
        wing += shell(long, deep, 4.3, S.lime, windows(long, 5, 2.85, (0.50, 0.85)), (), windows(deep, 1, 2.85), windows(deep, 1, 2.85), band=(0.8, S.pompeii), trim=S.marble, foot=False, seed=78 + s) + hipped(long, deep, 4.3, 1.05, 0.42, seed=79, board=S.ridge)
        wing += place(arcade(long, 2.35, 0.42, 5, S.stucco, 0.42, seed=80), (0, -deep / 2 - 1.25, 0)) + [box((long, 1.5, 0.14), (0, -deep / 2 - 0.72, 2.35), S.slab)]
        if L.fine: wing += posts(line((-long / 2 + 0.1, -deep / 2 - 1.3), (long / 2 - 0.1, -deep / 2 - 1.3), 8), 0.62, 0.05, S.marble, 2.45, sides=4) + [box((long, 0.14, 0.10), (0, -deep / 2 - 1.3, 3.05), S.marble)]
        t += place(wing, (s * 9.25, 1.1, 0), -90 * s)
        t += place(shell(3.5, 3.5, 6.4, S.lime, windows(3.5, 2, 4.7, (0.5, 0.85)), (), windows(3.5, 2, 4.7, (0.5, 0.85)), windows(3.5, 2, 4.7, (0.5, 0.85)), trim=S.marble, foot=False, seed=84) + hipped(3.5, 3.5, 6.4, 1.2, 0.45, seed=85, board=S.ridge) + figure(0, 0, 7.7, 0.7, S.gold), (s * 9.1, 7.0, 0))
    t += pool(0, -4.2, 2.2, 4.4, 0, lip=0.24)
    for s in (1, -1):
        t += hedge(s * 2.6, -4.3, 0.55, 4.6, 0.5, 86 + s) + statue(s * 3.9, -7.9, 0, 1.6, S.gold, 0.9) + place(standard(0, 0, 8.4, 1.3, 3.0), (s * 5.6, -7.7, 0))
        for i in range(3 if L.fine else 1): t += cypress(s * 4.1, -5.9 + i * 1.75, 3.3 + 0.25 * i, 87 + i * s)
    for x, y, a, m in ((-1.9, -7.4, 60, M.linen), (1.7, -7.9, 250, M.wool), (4.9, -6.2, 140, M.linen), (-5.0, -4.0, 30, M.linen)): t += person(x, y, a, m)
    return o + place(t, (0, 0, lift))


@model("Mediterranean/market@=1")
def macellum():
    """Court of shops with a round hall for the fishmongers in its middle"""
    w, d = 9.6, 7.6
    o = paved(w, d, 0, 0.12, S.slab, 91)
    o += place(block(w, 2.3, 1, 2.3, shop_holes(9.2, 6, 1.75), seed=92, sides=0, roof="gable", rise=0.75), (0, 2.5, 0.0)) + place(porch(9.2, 1.35, 1.1, 1.8, 7, S.marble, S.tile, S.travertine, 0.11, 0.1, "doric", 93), (0, 0, 0))
    o += [box((1.5, 0.95, 0.9), (s * 3.9, -2.4, 0.1), S.travertine, 0.05) for s in (1, -1)]
    dome = [lathe([(1.75, -0.2), (1.75, 0.30), (1.6, 0.30), (1.6, 0.42), (0, 0.42)], S.marble, L(48, 14, 8), "step", (0, -1.4, 0), smooth=False)]
    dome += posts([(math.cos(i * math.pi / 4 + 0.39) * 1.3, -1.4 + math.sin(i * math.pi / 4 + 0.39) * 1.3) for i in range(8)], 1.75, 0.11, S.marble, 0.42, "doric", L(20, 6, 4))
    dome += [lathe([(1.45, 2.15), (1.52, 2.18), (1.52, 2.38), (1.72, 2.36), (0, 3.25)], S.tile, L(48, 14, 8), "dome", (0, -1.4, 0), smooth=False)] + figure(0, -1.4, 3.2, 0.5, M.bronze)
    o += dome + (pool(0, -1.4, 0.8, 0.8, 0.42, lip=0.3) if L.fine else [])
    for i, (x, y) in enumerate(((-3.5, -0.6), (-3.3, -2.6), (3.4, -0.5), (3.2, -2.7))):
        o += awning(x, y, 0.1, 1.9, 1.35, 1.65, (M.cloth, M.linen, M.cloth2, S.red)[i])
        if L.fine: o += [box((1.4, 0.55, 0.6), (x, y, 0.1), M.oak)] + [q for j in range(3) for q in basket(x - 0.45 + 0.45 * j, y, 0.20, 0.7, (M.grain, S.red, S.green)[(i + j) % 3])]
    return o + person(-1.9, -3.3, 30, M.linen, z=0.1) + person(2.0, -3.4, 200, M.wool, z=0.1) + person(1.9, 0.3, 120, M.linen, z=0.1)


@model("works/Mediterranean/post@=1")
def post():
    """The same out in the country, where houses and gardens of its own stand around it: with less carving"""
    with Plain(): return macellum()


@model("Mediterranean/library@=1")
def library():
    """Hall with a front in two orders, statues of the virtues between its columns"""
    w, d, lift = 6.8, 4.6, 0.7
    o = paved(w + 1.0, d + 1.6, 0, lift, S.travertine, 101) + flight(3.2, lift, 3, -d / 2 - 0.85, 0.30, S.marble)
    t = shell(w, d, 4.9, S.stucco, [hole(0, 0.03, 1.1, 2.0, "door")] + [hole(x, 0.03, 0.75, 1.6, "door") for x in (-2.1, 2.1)] + windows(w, 3, 2.9, (0.75, 1.1)), windows(w, 3, 3.0, (0.6, 0.9)), windows(d, 2, 3.0, (0.5, 0.9)), windows(d, 2, 3.0, (0.5, 0.9)), trim=S.marble, foot=False, seed=102) + gabled(w, d, 4.9, 1.15, S.stucco, 0.35, 0.25, trim=S.marble, seed=103)
    for z, h, r in ((0.0, 2.25, 0.15), (2.55, 2.0, 0.12)):
        t += posts([(x, -d / 2 - 0.42) for x in (-3.1, -1.15, 1.15, 3.1)], h, r, S.marble, z, "corinthian", L(24, 7, 4)) + [box((w + 0.1, 0.75, 0.28), (0, -d / 2 - 0.30, z + h), S.marble, 0.03)]
    t += pediment(2.7, -d / 2 - 0.62, 4.85, 0.75, S.pompeii, S.marble)
    if L.fine:
        for x in (-1.05 * 1.5, 1.05 * 1.5): t += statue(x * 0.98, -d / 2 - 0.35, 0, 1.15, M.bronze, 0.35)
        t += banner(-2.55, -d / 2 - 0.58, 4.55, 0.5, 1.3) + banner(2.55, -d / 2 - 0.58, 4.55, 0.5, 1.3)
    return o + place(t, (0, 0.2, lift)) + person(-1.6, -3.9, 40, M.linen) + cypress(-4.0, -2.4, 3.4, 5) + cypress(4.0, -2.4, 3.4, 6)


@model("Mediterranean/granary@=1")
def horrea():
    """Two long stores side by side: buttresses, floors off the ground, slits for air, a loading dock"""
    o = []
    for s in (1, -1):
        w, d, h = 2.9, 6.4, 2.6
        h_ = shell(w, d, h, S.stucco, [hole(0, 0.5, 1.0, 1.55, "door")], (), [hole(x, 0.15, 0.55, 0.25, "slit") for x in (-2.0, 0.0, 2.0)] + [hole(x, 1.75, 0.35, 0.4, "slit") for x in (-2.0, 0.0, 2.0)], [hole(x, 0.15, 0.55, 0.25, "slit") for x in (-2.0, 0.0, 2.0)] + [hole(x, 1.75, 0.35, 0.4, "slit") for x in (-2.0, 0.0, 2.0)], band=(0.5, S.travertine), trim=S.travertine, seed=111 + s)
        h_ += place(gabled(d, w, h, 0.95, S.stucco, 0.40, 0.45, seed=112 + s), (0, 0, 0), 90)
        if L.fine: h_ += [box((0.34, 0.42, h - 0.35 + 1), (q * (w / 2 + 0.14), y, -1.0), S.travertine, 0.05) for q in (1, -1) for y in (-3.0, -1.0, 1.0, 3.0)]
        o += place(h_ + [box((2.0, 1.0, 1.5), (0, -d / 2 - 0.5, -1.0), S.travertine, 0.04)] + flight(1.1, 0.44, 2, -d / 2 - 1.02, 0.28, S.travertine), (s * 2.05, 0.6, 0))
    for i in range(4): o += jar(-0.35 + 0.34 * (i % 3), -3.9 - 0.35 * (i // 3), 0.62)
    o += basket(3.6, -3.7, 0.32) + basket(4.0, -3.3, 0.28) + person(0.9, -4.2, 300, M.wool)
    return o


@model("works/Mediterranean/barn@=1")
def villa_rustica():
    """Farm of an estate: dwelling, press house and store around a yard with the jars sunk into the ground"""
    o = [paint(box((8.6, 7.0, 1.0), (0, 0, -0.94), M.earth), lambda p, n: 1 + 0.16 * speckle(p, 1.3, 15))]
    o += place(block(6.4, 2.6, 1, 2.2, seed=121, bays=4, doors=(1,)), (-0.6, 2.2, 0.0)) + place(block(2.2, 2.4, 2, 2.0, seed=122, bays=1, doors=(), roof="hip"), (3.0, 2.3, 0))
    o += place(block(4.0, 2.2, 1, 1.9, shop_holes(3.6, 2, 1.45), seed=123, sides=0), (-3.1, -0.9, 0), 90)
    if L.fine:
        for i in range(3):
            for j in range(3): o.append(lathe([(0.30, 0.0), (0.30, 0.20), (0.20, 0.24), (0.15, 0.10), (0, 0.10)], M.clay, L(20, 8, 4), "dolium", (0.3 + i * 0.85, -2.4 + j * 0.8, 0.05)))
        o += [lathe([(0.75, 0), (0.75, 0.35), (0.55, 0.36), (0.55, 0.2), (0, 0.2)], S.travertine, L(28, 10, 6), "mill", (-0.9, -1.8, 0.05), smooth=False), lathe([(0.30, 0.2), (0.34, 0.75), (0, 0.8)], S.travertine, L(20, 8, 5), "stone", (-0.9, -1.8, 0.05)), pole((-0.9, -1.8, 0.65), (0.3, -2.9, 0.8), 0.05, M.oak, sides=4)]
    return o + cypress(4.0, -2.6, 3.6, 7) + cypress(-4.0, 2.9, 3.9, 8) + person(1.2, 0.6, 200, M.wool) + jar(-0.2, 0.55, 0.7)


@model("works/Mediterranean/byre@=1")
def stable():
    import yards
    o = [paint(box((7.6, 5.2, 1.0), (0, 0, -0.94), M.earth), lambda p, n: 1 + 0.16 * speckle(p, 1.3, 16))]
    o += place(block(7.0, 2.3, 1, 2.0, shop_holes(6.6, 4, 1.5), seed=131, sides=0), (0, 1.5, 0)) + place(porch(6.6, 0.35, 1.0, 1.55, 5, S.travertine, S.tile, M.oak, 0.14, seed=132), (0, 0, 0))
    o += stack(-2.8, -1.7, 0.7, 1.4, 5) + yards.beast("ox", 0.2, -1.7, 70) + yards.beast("ox", 2.2, -1.3, 110) + [box((1.8, 0.5, 0.4), (1.2, -2.3, 0.05), S.travertine, 0.05), box((1.55, 0.3, 0.03), (1.2, -2.3, 0.42), S.water)]
    return o + yards.rails([(-3.7, -2.5), (-1.8, -2.5), (0.0, -2.5)]) + person(-1.0, -0.9, 200, M.wool)


@model("works/Mediterranean/fort@=1")
def castra():
    """Camp of a cohort: ditch and wall of turf with a palisade, four gates' worth of discipline in one, tents in lines, headquarters"""
    with Plain(): return castra_()


def castra_():
    o, q, h = [], 7.6, 2.0
    o.append(paint(box((2 * q, 2 * q, 1.0), (0, 0, -0.94), M.earth), lambda p, n: 1 + 0.16 * speckle(p, 1.6, 17)))
    for t in range(4):
        side = []
        if t == 0:
            for s in (1, -1): side += place(bank(q - 1.5, 2.2, h * 0.75, 0, 141 + s) + place(stake_row(q - 1.5, 1.3, 0.44, 143 + s), (0, 0, h * 0.68)), (s * (q + 1.5) / 2, -q, 0))
        else: side += place(bank(2 * q, 2.2, h * 0.75, 0, 145 + t) + place(stake_row(2 * q, 1.3, 0.44, 147 + t), (0, 0, h * 0.68)), (0, -q, 0))
        o += place(side, (0, 0, 0), 90 * t)
    def post_tower(x, y, hh=4.6, w=1.9):
        b = [pole((a * w * 0.5, c * w * 0.5, -0.5), (a * w * 0.44, c * w * 0.44, hh + 1.5), 0.13, M.oak, sides=L(10, 5, 3)) for a in (1, -1) for c in (1, -1)] + [box((w * 1.1, w * 1.1, 0.14), (0, 0, hh - 0.1), M.oak)]
        for t in range(4): b += place([box((w * 1.08, 0.10, 0.85), (0, -w * 0.52, hh), M.oak)] + ([pole((-w * 0.5, -w * 0.5, 0.9), (w * 0.46, -w * 0.47, hh - 0.3), 0.07, M.silver, sides=4)] if L.high else []), (0, 0, 0), 90 * t)
        return place(b + hipped(w, w, hh + 1.45, 0.75, 0.35, seed=150), (x, y, 0))
    for x in (1, -1):
        for y in (1, -1): o += post_tower(x * q * 0.985, y * q * 0.985)
        o += post_tower(x * 2.35, -q, 3.9, 1.5)
    o += [box((3.4, 1.3, 0.14), (0, -q, 3.0), M.oak), box((3.4, 0.10, 0.8), (0, -q - 0.6, 3.1), M.oak)] + banner(0, -q - 0.68, 3.85, 1.0, 1.2)
    o += place(block(5.4, 2.8, 1, 2.3, seed=151, bays=3, doors=(1,)), (0, 4.0, 0)) + place(porch(5.0, 2.6, 1.0, 1.8, 5, S.travertine, S.tile, S.travertine, 0.13, seed=152), (0, 0, 0))
    def tent(x, y, m, turn=0):
        k = L(8, 2, 1)
        sheet = [grid([[Vector(((i / k - 0.5) * 2.4, s * 1.0, 0.0)) for i in range(k + 1)], [Vector(((i / k - 0.5) * 2.4, s * 0.92, 0.45)) for i in range(k + 1)], [Vector(((i / k - 0.5) * 2.4, 0, 1.55 - 0.08 * math.sin(math.pi * i / k))) for i in range(k + 1)]], m, "tent") for s in (1, -1)]
        ends = [face([(s * 1.18, -1.0, 0), (s * 1.18, 1.0, 0), (s * 1.18, 0, 1.5)], m) for s in (1, -1)]
        dark = [face([(1.22, -0.30, 0), (1.22, 0.30, 0), (1.22, 0, 1.1)], M.dark)]
        for t in sheet + ends: t.data.materials[0].use_backface_culling = False
        for t in sheet:
            if L.fine: modify(t, "SOLIDIFY", thickness=0.05, offset=0); settle(t)
        return place(sheet + ends + dark + ([pole((1.2, 0, 0), (1.2, 0, 1.85), 0.045, M.oak, sides=4)] if L.fine else []), (x, y, 0), turn)
    for s in (1, -1):
        for i in range(3): o += tent(s * 4.9, -4.3 + i * 2.5, (M.linen, M.bone)[i % 2], 180 if s > 0 else 0)
    o += place(standard(0, 0, 6.8, 1.0, 2.2), (-1.5, 0.2, 0)) + statue(1.5, 0.3, 0, 1.0, S.gold, 0.6) + hearth(0, -2.6, 0.5)
    return o + person(-0.9, -4.9, 20, S.red) + person(0.9, -4.9, 340, S.red) + person(-1.6, -2.0, 200, M.linen) + [box((0.14, 1.1, 1.0), (x, -3.4, 0), M.painted, 0.03) for x in (2.6, 2.85)]


if __name__ == "__main__":
    import family
    family.main("urbs", MODELS)

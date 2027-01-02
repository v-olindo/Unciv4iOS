"""The Steppe: felt tents with their bands and ropes, carts that carry them, herds; and the walled town of the Xiongnu at Ivolga with a hall of earth under Chinese tiles, stones set up for the dead. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
import random
from craft import L, box, carve, face, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle, within
from timber import *
from masonry import *
from storeys import *
from aksum import yard_of
from gelon import cauldron, palings, stag, top_of_pole, wagon
import masonry
import yards

MODELS = {}
masonry.EXTRA.update({"whitefelt": ("cloth", (1.02, 0.98, 0.88), PLAIN), "greyfelt": ("cloth", (0.78, 0.72, 0.62), PLAIN), "rammed": ("plaster", (0.96, 0.80, 0.58), PLAIN)})


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = out_on_the_land(name, make)
        return make
    return register


def tent(r=1.9, seed=1, felt=None, band=None, door=None, h=1.45, top=None, smoke=True, ropes=True):
    """Felt over a lattice: upright sides, a roof that swells a little, folds hanging from ropes, a ring at its top with a flap drawn aside, a painted door"""
    felt, band, door = felt or S.whitefelt, band or M.cloth, door or M.painted
    top = top or h + r * 0.62
    n = L(72, 20, 9)
    def fold(a, k): return 1 + L(0.014, 0.010, 0) * math.sin(a * (9 if L.fine else 1) + seed) * k + L(0.010, 0.006, 0) * math.sin(a * 23 + seed * 2) * k
    shape = [(1.00, -0.3, 0), (1.01, 0.0, 1), (1.00, h * 0.55, 0.6), (0.985, h, 0.5), (1.03, h + 0.02, 0.9), (0.80, h + (top - h) * 0.30, 0.6), (0.50, h + (top - h) * 0.66, 0.3), (0.17, top, 0)] if L.fine else [(1.0, -0.2, 0), (1.0, h, 0), (0.17, top, 0)]
    ring = lambda k, z, f: [Vector((math.cos(2 * math.pi * i / n) * r * k * fold(2 * math.pi * i / n, f), math.sin(2 * math.pi * i / n) * r * k * fold(2 * math.pi * i / n, f), z)) for i in range(n)]
    skin = grid([ring(*q) for q in shape], felt, "felt", closed=True)
    skin["unwrap"] = "round"
    o = [paint(skin, lambda p, m: (1 + 0.10 * speckle(p, 0.9, seed)) * (0.80 if 0 <= p.z < 0.12 else 0.94 + 0.08 * min(1, p.z / top)))]
    o += [lathe([(r * 0.17, top - 0.05), (r * 0.18, top + 0.10), (r * 0.12, top + 0.08), (r * 0.10, top - 0.06), (0, top - 0.06)], M.oak, L(28, 10, 6), "ring"), lathe([(r * 0.11, top + 0.0), (0, top + 0.0)], M.dark, L(20, 8, 6), "hole")] if L.fine else []
    if L.fine:
        o += slight([lathe([(r * 1.022, h * 0.42), (r * 1.022, h * 0.42 + 0.14)], band, L(72, 20, 9), "band"), lathe([(r * 1.05, h - 0.02), (r * 1.06, h + 0.10)], band, L(72, 20, 9), "hem")])
        if smoke: o += slight([grid([[Vector((r * 0.05 * s + 0.1, -r * 0.16, top + 0.05)), Vector((r * 0.42, r * (0.05 + 0.22 * s), h + (top - h) * 0.70 + 0.06))] for s in (-1, 1)], felt, "flap")])
        if ropes and not Plain.on:
            k = L(10, 6, 0)
            for i in range(k):
                a = 2 * math.pi * (i + 0.5) / k + 0.2
                p = [(math.cos(a) * r * q, math.sin(a) * r * q, z) for q, z in ((0.20, top - 0.02), (0.51, h + (top - h) * 0.66 + 0.03), (1.055, h + 0.05))]
                o += slight([pole(u, v, 0.022, M.bark, sides=3, cap=False) for u, v in zip(p, p[1:])])
    y = -r * 1.0
    o += [box((0.95, 0.24, 1.32), (0, y + 0.08, 0), M.oak)]
    if L.fine: o += [box((0.66, 0.06, 1.12), (0, y - 0.06, 0.08), door), box((0.20, 0.03, 0.20), (0, y - 0.10, 0.62), S.gold), box((1.05, 0.34, 0.10), (0, y + 0.06, 1.30), door)]
    return o


def horse(x, y, turn=0.0, coat=None, z=0.05, saddle=False):
    """Steppe pony: deep body, short legs, upright mane"""
    if not L.fine: return []
    coat = coat or M.bark
    b = lathe([(0.0, -0.72), (0.24, -0.60), (0.29, -0.25), (0.27, 0.15), (0.31, 0.48), (0.0, 0.70)], coat, L(18, 7, 4), "body")
    move(b, (0, 0, 0.98), tilt=(90, 0))
    o = [b]
    for a in (1, -1):
        for q in (0.46, -0.48): o += [pole((a * 0.15, q, 0.92), (a * 0.15, q + 0.05, 0.45), 0.085, coat, 0.05, sides=L(8, 4, 3), cap=False), pole((a * 0.15, q + 0.05, 0.45), (a * 0.15, q + 0.02, 0), 0.05, coat, 0.045, sides=L(8, 4, 3), cap=False)]
    o += [pole((0, -0.56, 1.08), (0, -0.92, 1.56), 0.18, coat, 0.11, sides=L(10, 5, 3)), pole((0, -0.84, 1.58), (0, -1.26, 1.30), 0.115, coat, 0.07, sides=L(10, 5, 3)), box((0.05, 0.12, 0.52), (0, -0.66, 1.18), M.dark, tilt=(36, 0)), pole((0, 0.68, 1.05), (0, 0.86, 0.42), 0.07, M.dark, 0.03, sides=L(8, 4, 3))]
    if saddle: o.append(box((0.62, 0.50, 0.14), (0, -0.06, 1.18), M.cloth, 0.05))
    return place(slight(o), (x, y, z), turn)


def sheep(x, y, turn=0.0, z=0.05):
    if not L.fine: return []
    return place(slight([move(lathe([(0.0, -0.34), (0.22, -0.24), (0.25, 0.05), (0.0, 0.34)], M.linen, L(14, 6, 4), "fleece"), (0, 0, 0.44), tilt=(90, 0)), box((0.13, 0.24, 0.17), (0, -0.42, 0.44), M.dark), box((0.30, 0.05, 0.28), (0, -0.16, 0), M.dark), box((0.30, 0.05, 0.28), (0, 0.18, 0), M.dark)]), (x, y, z), turn)


def horsetails(x, y, h=4.6, z=0.0, count=1):
    """Standard of horsehair under a point of bronze"""
    o = [pole((x, y, z - 0.4), (x, y, z + h), 0.075, M.oak, 0.055, sides=L(10, 5, 3))]
    if L.fine:
        o += [lathe([(0.0, h * 0.60), (0.20, h * 0.66), (0.24, h * 0.80), (0.10, h * 0.90), (0.18, h * 0.91), (0.16, h * 0.93), (0, h * 0.94)], M.dark, L(18, 7, 4), "hair", (x, y, z)), lathe([(0.09, h), (0.13, h + 0.12), (0, h + 0.5)], S.gold, L(14, 5, 3), "point", (x, y, z)), lathe([(0.17, h * 0.915), (0.17, h * 0.945)], M.cloth, L(18, 7, 4), "collar", (x, y, z))]
    return o


def cart(x, y, turn=0.0, seed=1): return wagon(x, y, turn, seed)


@model("Steppe/cottage")
def cottage(): return tent(1.75, 3, S.greyfelt) + jar(1.9, -1.5, 0.55) + basket(-1.8, -1.6, 0.3) + woodpile(2.1, 0.1, 80, 1.1, 2)


@model("Steppe/house")
def house(): return tent(2.05, 7) + horse(2.9, -1.0, 20, saddle=True) + [pole((2.5, -2.0, -0.2), (2.5, -2.0, 1.3), 0.06, M.bark, sides=L(8, 4, 3))] + jar(-2.1, -1.7, 0.6)


@model("Steppe/villa")
def villa(): return place(tent(2.25, 11, S.whitefelt, M.cloth), (-0.9, 0.3, 0)) + place(cart(0, 0, 0, 12), (2.7, 0.2, 0), 82) + rack(1.2, -2.0, 8, 1.6, 1.3, M.wool) + cauldron(-2.7, -2.1, 0.8)


@model("Steppe/row")
def row():
    """Tents of one clan side by side, a line with felts drying, sheep"""
    return place(tent(1.45, 21, S.greyfelt), (-3.1, 0.4, 0), 12) + place(tent(1.65, 22, S.whitefelt, M.cloth2), (0.2, 0.5, 0)) + place(tent(1.45, 23, S.greyfelt, S.red), (3.4, 0.3, 0), -14) + rack(-1.5, -1.7, 4, 1.6, 1.3, S.red) + sheep(1.4, -1.9, 70) + sheep(2.1, -2.3, 110) + sheep(2.7, -1.8, 40) + person(-0.3, -2.1, 20, S.blue) + hearth(-2.9, -2.0, 0.4)


@model("Steppe/courtyard")
def courtyard():
    """Camp in a ring of carts, as herdsmen set it up against wind and thieves: the great tent, two small ones, horses at a line"""
    o = yard_of(5.0, 0.86, 31) + place(tent(2.05, 32, S.whitefelt), (-0.2, 1.9, 0)) + place(tent(1.25, 33, S.greyfelt, S.red), (-3.0, 0.0, 0), 50) + place(tent(1.25, 34, S.greyfelt, S.ochre), (3.1, 0.2, 0), -50)
    o += cart(-2.6, -2.5, 148, 35) + cart(2.5, -2.6, 32, 36) + cauldron(0.2, -1.3, 0.95)
    return o + horse(0.9, -3.1, 80, M.wool) + person(-0.9, -1.7, 40, S.red) + person(1.2, -1.2, 250, S.blue)


@model("Steppe/tenement")
def tenement():
    """Tent of a noble, large, on a low stage, with an awning before its door and standards"""
    o = [lathe([(3.1, -0.3), (3.0, 0.28), (0, 0.32)], S.rammed, L(44, 18, 10), "stage")] + place(tent(2.65, 41, S.whitefelt, M.cloth, h=1.7), (0, 0.2, 0.28))
    o += awning(0, -3.0, 0, 2.2, 1.5, 2.0, M.cloth) + horsetails(-1.7, -3.3, 3.7) + horsetails(1.7, -3.3, 3.7)
    return o + horse(3.5, -1.8, 30, M.bark, saddle=True) + person(0.6, -3.9, 20, S.blue) + person(-3.1, -2.1, 300, S.red)


W = 10.81


def timbered_earth(w, h, seed, t=2.4, lean=0.35):
    """Beaten earth in layers between posts"""
    prof = [(-t / 2 - lean, -3.0), (-t / 2 - lean, 0.0), (-t / 2, h), (t / 2, h), (t / 2 + lean, 0.0), (t / 2 + lean, -3.0)]
    n, o = L(14, 4, 1), []
    for i, (a, b) in enumerate(zip(prof, prof[1:])):
        m = L(8, 3, 1) if i in (1, 3) else 1
        rows = [[Vector((-w / 2 + w * k / n, a[0] + (b[0] - a[0]) * j / m, a[1] + (b[1] - a[1]) * j / m)) for k in range(n + 1)] for j in range(m + 1)]
        g = grid(rows, S.floor if i == 2 else S.rammed, "earth", smooth=False)
        o.append(paint(g, lambda p, q: (0.94 + 0.10 * (int((p.z + 20) / 0.42) % 2)) * (1 + 0.14 * speckle(p, 1.2, seed))))
    return o + [face([(s * w / 2, *p) for p in prof], S.rammed) for s in (1, -1)]


@model("Steppe/wall@0", "Steppe/wall@=1")
def wall():
    """Ivolga: banks of earth, a fence of stakes on top"""
    h = 3.0
    o = timbered_earth(W, h, 51) + bank(W, 2.2, 0.9, -1.75, 52)
    o += place(stake_row(W, 1.45, 0.13, 53, 0, 1.06, M.oak), (0, -0.95, h - 0.25))
    if L.fine: o += [pole((((i + 0.5) / 5 - 0.5) * W, -1.45, 0.2), (((i + 0.5) / 5 - 0.5) * W, -1.16, h - 0.05), 0.11, M.bark, sides=L(10, 5, 3)) for i in range(5)] + [pole((-W / 2, -0.80, h + 0.75), (W / 2, -0.80, h + 0.75), 0.07, M.bark, sides=L(8, 4, 3), cap=False)]
    return within(o, W / 2)


def watch(w, h, seed):
    """Tower of beaten earth, on it a platform under a tent's roof of felt"""
    o = [paint(box((w + 0.5, w + 0.5, h + 3.0), (0, 0, -3.0), S.rammed, 0.05, taper=(w) / (w + 0.5)), lambda p, n: (0.94 + 0.10 * (int((p.z + 20) / 0.42) % 2)) * (1 + 0.12 * speckle(p, 1.2, seed)))]
    o += [box((w + 0.5, w + 0.5, 0.16), (0, 0, h), M.oak)]
    for t in range(4): o += place([box((w + 0.45, 0.10, 0.8), (0, -w / 2 - 0.18, h + 0.14), M.oak)], (0, 0, 0), 90 * t)
    o += [pole((a * w * 0.44, b * w * 0.44, h), (a * w * 0.44, b * w * 0.44, h + 1.8), 0.10, M.bark, sides=L(10, 5, 3)) for a in (1, -1) for b in (1, -1)]
    roof = lathe([(w * 0.86, h + 1.55), (w * 0.84, h + 1.72), (w * 0.45, h + 2.35), (w * 0.10, h + 3.2), (0, h + 3.25)], S.whitefelt, L(40, 14, 8), "roof")
    return o + [paint(roof, lambda p, n: 1 + 0.10 * speckle(p, 0.8, seed))] + ([lathe([(w * 0.875, h + 1.50), (w * 0.875, h + 1.74)], M.cloth, L(40, 14, 8), "hem")] if L.fine else []) + place(horsetails(0, 0, 1.9), (0, 0, h + 2.9))


@model("Steppe/tower@0", "Steppe/tower@=1")
def tower(): return watch(2.9, 3.9, 55)


@model("Steppe/gate@0", "Steppe/gate@=1")
def gate():
    o = []
    for s in (1, -1): o += place(watch(2.7, 3.9, 57 + s), (s * 3.35, 0, 0)) + banner(s * 3.35, -1.62, 3.7, 1.05, 2.1)
    o += [pole((-2.1, y, 3.45), (2.1, y, 3.5), 0.18, M.painted, sides=L(12, 6, 3)) for y in (-0.9, 0.9)] + [box((3.8, 2.0, 0.14), (0, 0, 3.6), M.oak), box((3.7, 0.10, 0.75), (0, -0.95, 3.7), M.oak)] + stag(0, -1.1, 3.75, 1.3)
    if L.fine: o += [box((1.3, 0.12, 2.9), (s * 1.40, 1.5, 0.02), M.oak, 0.02, turn=s * 82) for s in (1, -1)]
    return o


def tiled_hall(w, d, h, bays, doors, seed, rise=2.0):
    """House near Abakan: thick walls of beaten earth, a roof of grey Chinese tiles, bronze masks for door handles"""
    o = framed(w, d, h, bays, doors, S.lime, seed, post=S.lacquer) + brackets(w, d, h, bays * 2 + 1) + swept(w, d, h, rise, 0.95, max(0.4, w - d * 0.9), 0.42, seed=seed)
    return o


def stage():
    w, d, lift = 22.4, 18.4, 1.5
    return [paint(box((w, d, lift + 3.0), (0, 0, -3.0), S.rammed, 0.06), lambda p, n: (0.94 + 0.10 * (int((p.z + 20) / 0.42) % 2)) * (1 + 0.12 * speckle(p, 1.6, 61))), paint(box((w - 0.4, d - 0.4, 0.06), (0, 0, lift), S.floor), lambda p, n: 1 + 0.12 * speckle(p, 2.0, 62))] + flight(5.0, lift, 5, -d / 2 - 0.05, 0.45, M.oak)


@model("Steppe/podium@0")
def podium(): return stage()


@model("Steppe/palace@0")
def first_palace(): return court(False)


@model("Steppe/palace@=1")
def palace(): return stage() + place(court(True), (0, 0, 1.55))


def court(tiles):
    """Court of the chanyu: on a stage of beaten earth the great tent of white felt with gold, the hall with Chinese tiles beside it, tents of the wives and the guard, stags on poles, cauldrons, horses"""
    t = [lathe([(5.0, 0), (4.9, 0.42), (0, 0.46)], M.cloth, L(56, 22, 12), "carpet", (-1.6, 3.9, 0))]
    t += place(tent(4.3, 63, S.whitefelt, S.gold, h=2.6, top=5.6), (-1.6, 3.9, 0.42)) + [lathe([(0.24, 6.0), (0.36, 6.25), (0.12, 6.6), (0.20, 6.9), (0, 7.5)], S.gold, L(20, 8, 4), "crown", (-1.6, 3.9, 0))]
    if L.fine: t += slight([move(lathe([(0.42, 0), (0.34, 0.06), (0, 0.07)], S.gold, L(18, 8, 5), "disc"), (-1.6 + math.sin(a) * 4.40, 3.9 - math.cos(a) * 4.40, 1.95), math.degrees(a), tilt=(90, 0)) for a in (-1.15, -0.75, -0.38, 0.38, 0.75, 1.15)])
    t += place(awning(0, 0, 0, 3.4, 2.4, 2.9, M.cloth), (-1.6, -2.0, 0))
    if tiles: t += place([box((6.0, 4.4, 0.5), (0, 0, 0), S.slab, 0.04)] + place(tiled_hall(5.2, 3.4, 2.5, 4, (1, 2), 65), (0, 0.2, 0.5)) + flight(1.9, 0.5, 2, -2.2, 0.3, S.slab), (7.3, 4.6, 0), -12)
    else: t += place(tent(2.3, 65, S.whitefelt, S.blue, h=1.6), (7.0, 4.4, 0), -20) + cart(9.6, 2.0, 80, 79)
    with Plain():
        for i, (x, y, r, a) in enumerate(((-9.2, 2.6, 1.55, 70), (-9.0, -2.0, 1.6, 80), (-7.6, -6.0, 1.45, 60), (9.0, -1.4, 1.6, -80), (7.6, -5.6, 1.45, -60))): t += place(tent(r, 66 + i, (S.whitefelt, S.greyfelt)[i % 2], (M.cloth, S.red, S.ochre, M.cloth2, M.cloth)[i]), (x, y, 0), a)
    t += top_of_pole(-3.9, -3.3, 4.6, 71) + top_of_pole(0.8, -3.3, 4.6, 72, 180) + cauldron(-4.6, -4.9, 1.35) + cauldron(2.9, -4.6, 1.1) + horse(4.6, -7.0, 70, M.bark, saddle=True) + horse(5.0, -5.5, 100, M.wool, saddle=True)
    for s in (1, -1): t += place(standard(0, 0, 7.8, 1.25, 2.8), (s * 3.3, -7.6, 0)) + horsetails(s * 4.5, -8.3, 4.4)
    for x, y, a, m in ((-1.9, -4.4, 20, S.blue), (0.9, -5.6, 300, S.red), (-3.1, -1.6, 140, M.wool), (-0.2, -7.0, 10, S.blue)): t += person(x, y, a, m)
    return t


@model("Steppe/temple@=1")
def graves():
    """Place of offering: a cairn with a pole and streamers in a square of slabs, deer stones, a skull of a horse"""
    o = [paint(lumps(lathe([(5.2, -0.3), (5.0, 0.08), (0, 0.35)], M.turf, L(48, 18, 10), "mound", oval=0.9), 0.05, 1.0, 81, keep_foot=True), lambda p, n: 1 + 0.2 * speckle(p, 1.3, 81))]
    rnd = random.Random(82)
    cairn = []
    for ring_, (r, z, n) in enumerate(((1.75, 0.2, L(18, 11, 5)), (1.35, 0.62, L(14, 8, 4)), (0.85, 1.05, L(9, 5, 3)), (0.35, 1.45, L(5, 3, 1)))):
        for i in range(n):
            a = 2 * math.pi * i / n + ring_ * 0.4
            cairn.append(lumps(box((rnd.uniform(0.6, 0.95), rnd.uniform(0.5, 0.75), rnd.uniform(0.45, 0.6)), (math.cos(a) * r, math.sin(a) * r, z - 0.1), M.rock, 0.10, turn=math.degrees(a) + rnd.uniform(-20, 20)), 0.06, 0.4, i + ring_ * 20))
    o += cairn + ([lathe([(1.5, 0.1), (1.1, 0.9), (0.4, 1.6), (0, 1.8)], M.rock, L(20, 9, 5), "core")]) + [pole((0, 0, 1.3), (0, 0, 5.0), 0.09, M.oak, 0.06, sides=L(10, 5, 3))]
    if L.fine:
        for i in range(8):
            a = 2 * math.pi * i / 8 + 0.2
            p, q = Vector((0, 0, 4.8)), Vector((math.cos(a) * 3.0, math.sin(a) * 2.7, 0.5))
            o.append(slight([pole(p, q, 0.018, M.linen, sides=3, cap=False)])[0])
            for k in (0.28, 0.45, 0.62, 0.79): c = p.lerp(q, k); o += slight([face([c + Vector((-0.12, 0, 0)), c + Vector((0.12, 0, 0)), c + Vector((0.14, 0.03, -0.34)), c + Vector((-0.10, 0.03, -0.30))], (S.blue, M.linen, M.cloth, S.ochre)[(i + int(k * 10)) % 4])])
    for i, (x, y, h) in enumerate(((-3.3, -2.5, 2.9), (3.2, -2.6, 2.5), (-3.9, 1.3, 2.2), (3.9, 1.2, 2.6))):
        o.append(lumps(box((0.55, 0.30, h + 0.5), (x, y, -0.3), M.rock, 0.06, turn=rnd.uniform(-15, 15), taper=0.86, tilt=(rnd.uniform(-3, 3), 0)), 0.03, 0.4, 84 + i))
        if L.fine: o += slight([pole((x - 0.18, y - 0.18, h * (0.35 + 0.16 * k)), (x + 0.18, y - 0.18, h * (0.43 + 0.16 * k)), 0.03, M.linen, sides=L(6, 3, 3)) for k in range(3)])
    return o + hearth(0.3, -3.5, 0.45) + person(-0.8, -3.9, 20, S.blue) + person(1.4, -4.1, 320, M.wool) + horse(4.3, -3.9, 40, M.bark)


@model("Steppe/market@=1")
def market():
    """Market at the gate where silk is given for horses"""
    o = yard_of(5.4, 0.82, 91) + place(tent(1.75, 92, S.whitefelt, M.cloth2), (-2.9, 2.4, 0), 15) + cart(0.9, 2.6, 5, 93) + cart(4.0, 1.5, 70, 94)
    for i, (x, y) in enumerate(((-3.6, -0.9), (-1.2, -0.8), (1.2, -0.7), (-2.3, -2.9), (0.2, -3.0))):
        o += awning(x, y, 0.08, 1.8, 1.25, 1.65, (M.cloth, S.whitefelt, S.red, S.blue, S.ochre)[i])
        if L.fine: o += [box((1.5, 0.95, 0.05), (x, y, 0.10), S.red if i % 2 else S.blue)] + [box((0.8, 0.22, 0.20), (x - 0.15, y + 0.2, 0.14), (M.cloth, S.ochre, S.green)[i % 3], 0.05)] + [q for q in basket(x + 0.45, y - 0.15, 0.20, 0.12)]
    return o + horse(3.1, -1.3, 80, M.bark) + horse(3.5, -2.5, 100, M.wool) + horse(2.5, -3.6, 70, M.linen) + person(2.0, -1.9, 260, S.blue) + person(-0.4, -1.9, 40, M.wool) + person(-3.5, -2.2, 120, S.red)


@model("works/Steppe/post@=1")
def post():
    with Plain(): return market()


@model("works/Steppe/fort@=1")
def fort():
    """Square of banks and stakes, a gate with two towers, rows of tents in it, as at Ivolga"""
    o, r, h = yard_of(7.5, 0.97, 140), 6.0, 1.9
    for k in range(4):
        for x, l in (((-3.75, 4.5), (3.75, 4.5)) if k == 0 else ((0, 12.0),)):
            seg = [paint(box((l, 1.9, h + 1.0), (x, 0, -1.0), S.rammed, 0.05, taper=0.93), lambda p, n: (0.94 + 0.10 * (int((p.z + 20) / 0.42) % 2)) * (1 + 0.12 * speckle(p, 1.2, 141)))] + place(stake_row(l * 0.95, 1.25, 0.15, 142 + k, 0, 1.35, M.oak), (x, -0.45, h - 0.2))
            o += place(place(seg, (0, -r, 0)), (0, 0, 0), 90 * k)
    for s in (1, -1):
        o += place([paint(box((1.8, 1.9, 3.9), (0, 0, -0.5), S.rammed, 0.05, taper=0.9), lambda p, n: 1 + 0.12 * speckle(p, 1.2, 150)), lathe([(1.35, 4.5), (1.30, 4.62), (0.55, 5.2), (0, 5.9)], S.whitefelt, L(32, 11, 7), "roof")] + [pole((a * 0.72, b * 0.72, 3.3), (a * 0.72, b * 0.72, 4.6), 0.07, M.bark, sides=L(8, 4, 3)) for a in (1, -1) for b in (1, -1)], (s * 2.05, -r, 0))
    o += [pole((-1.6, -r - 0.3, 3.0), (1.6, -r - 0.3, 3.05), 0.14, M.painted, sides=L(10, 5, 3))] + banner(0, -r - 0.42, 2.95, 1.0, 1.2)
    for i, (x, y) in enumerate(((-3.6, 2.9), (0.0, 3.3), (3.6, 2.9), (-3.9, -0.5), (3.9, -0.6))): o += place(tent(1.45 if i != 1 else 1.8, 153 + i, (S.greyfelt, S.whitefelt)[i % 2], (S.red, M.cloth, S.ochre, M.cloth2, S.blue)[i]), (x, y, 0), (20, 0, -20, 60, -60)[i])
    return o + cauldron(0, -0.9, 1.1) + horsetails(1.4, -2.6, 4.4) + horse(-1.9, -3.5, 75, saddle=True) + person(-0.8, -4.4, 20, S.red) + person(0.9, -4.3, 340, S.blue)


if __name__ == "__main__":
    import family
    family.main("ordu", MODELS)

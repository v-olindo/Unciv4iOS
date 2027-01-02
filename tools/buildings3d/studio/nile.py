"""Egypt in the first era: village of the workmen at Amarna, soul houses, white walls of an early palace. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
from craft import L, box, face, grid, lathe, lumps, move, paint, place, pole, speckle
from timber import *
from masonry import *

MODELS = {}


def model(*names, sculpted=True):
    def register(make):
        make.sculpted = sculpted
        for name in names: MODELS[name] = make
        return make
    return register


def house_of_mud(w=4.4, d=3.4, h=2.1, seed=1, door=0.0, windows=(), upper=None, material=None, mats=True, floor_things=True):
    """One room or two; on the roof people sleep, dry fruit and cook. [upper]: (x, y, w, d, h) of a room on top"""
    body = mud(w, d, h, material, seed=seed)
    y = -d / 2
    holes = ([(door, y, 0.0, 0.95, 1.45)] if door is not None else []) + [(x, y, h * 0.62, 0.42, 0.40) for x in windows]
    out = openings(body, holes) + beam_ends(w * 0.88, y, h - 0.55, max(3, int(w / 0.85)))
    if upper:
        ux, uy, uw, ud, uh = upper
        room = mud(uw, ud, uh, material, seed=seed + 5, foot=False, at=(0, 0, 0))
        parts = openings(room, [(0.0, -ud / 2, 0.02, 0.80, 1.25)]) + beam_ends(uw * 0.8, -ud / 2, uh - 0.5, max(2, int(uw / 0.9)))
        out += place(parts, (ux, uy, h - 0.36))
    if L.fine and floor_things:
        z = h - 0.34
        rnd = random.Random(seed)
        if mats:
            for i in range(2): out.append(box((1.0, 0.62, 0.05), (rnd.uniform(-0.25, 0.25) * w, rnd.uniform(-0.28, 0.05) * d, z + i * 0.04), (S.palmmat, S.red, M.grain)[(seed + i) % 3], turn=rnd.uniform(-20, 20)))
        out += jar(w * 0.36, -d * 0.30, 0.55, z)
    return out


@model("Egypt/cottage@0")
def cottage(): return house_of_mud(4.1, 3.2, 2.05, 3, -0.7, (0.9,)) + oven(2.9, -1.0, 0.5) + jar(-2.4, -1.5, 0.75)


@model("Egypt/house@0")
def house():
    """Stair to the roof along its side, a room up there and an awning"""
    return house_of_mud(4.6, 3.8, 2.2, 7, -1.1, (0.7,), upper=(1.0, 0.75, 2.2, 1.9, 1.7)) + stair(-4.9, 0.9, 1.0, 2.0, 2.7, 6) + awning(-1.1, -0.35, 1.86, 1.9, 1.7, 1.45, S.palmmat) + jar(1.9, -2.3, 0.85) + jar(2.45, -2.1, 0.6)


@model("Egypt/villa@0")
def villa():
    """House of an official: whitewashed, a porch on lotus columns, trees in front of it"""
    out = house_of_mud(7.0, 3.6, 2.35, 11, None, (-2.7, 2.7), upper=(-2.0, 0.55, 2.4, 2.1, 1.75), material=S.lime)
    out += [box((1.2, 0.12, 1.65), (0, -1.86, 0), M.dark)]
    for x in (-1.9, -0.65, 0.65, 1.9): out += column(x, -3.05, 0, 2.05, 0.15, S.ochre, "lotus", S.red)
    out += [box((4.7, 1.6, 0.20), (0, -2.50, 2.05), S.lime, 0.03), box((4.9, 0.16, 0.16), (0, -3.30, 2.16), S.red)] + beam_ends(4.4, -3.2, 2.0, 6, 0.07, 0.28)
    return out + palm(-3.3, -3.0, 4.6, 4) + palm(3.4, -2.7, 4.0, 5)


@model("Egypt/row@0")
def row():
    out = []
    for i, (x, w, h) in enumerate(((-3.05, 2.9, 1.95), (0.0, 3.0, 2.25), (3.05, 2.9, 2.0))): out += place(house_of_mud(w, 3.6, h, 15 + i, (-0.6, 0.6, -0.5)[i], ((0.7,), (-0.7,), (0.8,))[i], upper=(0.3, 0.7, 1.9, 1.7, 1.55) if i == 1 else None), (x, 0.06 * (i % 2), 0))
    return out + awning(-3.0, 0.3, 1.62, 1.7, 1.5, 1.35, M.cloth) + jar(1.5, -2.3, 0.8)


@model("Egypt/courtyard@0")
def courtyard():
    """Estate behind a wall: rooms at the back, stores shaped like beehives, a pool with palms"""
    yard = box((8.6, 7.0, 1.0), (0, 0, -0.94), S.floor); paint(yard, lambda p, n: 1 + 0.14 * speckle(p, 1.4, 21))
    out = [yard] + place(house_of_mud(8.2, 2.7, 2.15, 22, -1.6, (0.6, 2.4), upper=(2.4, 0.3, 2.3, 1.7, 1.6)), (0, 2.05, 0))
    for s in (1, -1): out.append(mud(0.50, 4.3, 1.5, parapet=0, soft=0.16, seed=23 + s, at=(s * 3.95, -1.2, 0), rough=0.08))
    for s in (1, -1): out.append(mud(3.3, 0.50, 1.5, parapet=0, soft=0.16, seed=26 + s, at=(s * 2.45, -3.2, 0), rough=0.08))
    for i, (x, y) in enumerate(((2.9, -2.1), (2.6, -0.9))): g = lathe([(0.62, 0), (0.62, 0.55), (0.44, 1.15), (0.14, 1.5), (0, 1.54)], S.lime, L(26, 11, 6), "store", (x, y, 0)); out.append(lumps(g, 0.05, 0.5, i))
    out += [box((2.0, 1.2, 0.18), (-1.0, -1.2, 0), S.chalk, 0.05), box((1.65, 0.88, 0.05), (-1.0, -1.2, 0.16), S.water)]
    return out + palm(-2.8, -1.7, 4.4, 8) + palm(0.5, -2.2, 3.8, 9) + person(1.3, -0.7, 30, M.linen)


@model("Egypt/tenement@0")
def tenement():
    out = house_of_mud(4.9, 3.7, 3.5, 31, -1.2, (0.3, 1.5), upper=(0.7, 0.6, 2.9, 2.1, 1.8))
    if L.fine: out += [o for x in (-1.5, 0.0, 1.5) for o in (box((0.42, 0.05, 0.42), (x, -1.86, 1.05), M.dark), box((0.7, 0.16, 0.10), (x, -1.88, 1.47), M.oak))]
    return out + awning(-1.3, -0.6, 3.16, 1.9, 1.6, 1.5, M.cloth) + jar(2.1, -2.4, 0.9) + jar(2.7, -2.0, 0.6) + basket(-2.3, -2.3, 0.4)


def rampart(w, h, t, seed, batter=0.20, material=None):
    """Courses of mud brick that rise and sink in waves, the crest worn round, a walk behind a low breast"""
    n, m = L(48, 10, 2), L(14, 4, 1)
    material = material or S.brown
    def at(k, r, side):
        x, q = (k / n - 0.5) * w, r / m
        turn = 2 * math.pi * k / n
        wave = 0.10 * math.sin(turn * 2) * q + 0.07 * noise.noise((math.cos(turn) * 1.6, math.sin(turn) * 1.6, r * 0.8 + seed))
        step = 0.05 * (r % 2) if L.fine and 0 < r < m else 0
        return Vector((x, side * (t / 2 + batter * h * (1 - q) + wave + step), h * q if r else GROUND * 0 - 1.5))
    out = [grid([[at(k, r, -1) for k in range(n + 1)] for r in range(m + 1)], material, "face"), grid([[at(k, r, 1) for k in range(n + 1)][::-1] for r in range(m + 1)], material, "back")]
    out.append(grid([[Vector((( k / n - 0.5) * w, -t / 2 - 0.02, h)) for k in range(n + 1)], [Vector(((k / n - 0.5) * w, t / 2 + 0.02, h)) for k in range(n + 1)]], S.floor, "walk"))
    for o in out: paint(o, lambda p, q: (1 + 0.13 * noise.noise((0.0, 0.0, p.z * 2.6 + seed)) + 0.10 * speckle((p.x % w, p.y, p.z), 1.4, seed)) * (0.78 + 0.22 * min(1, max(0, p.z) / 1.1)))
    return out


@model("Egypt/wall@0")
def wall():
    w, h = 10.81, 4.6
    out = rampart(w, h, 2.3, 41)
    if not L.fine: return out + [box((w, 0.5, 0.6), (0, -0.95, h), S.brown)]
    for i in range(7): x = ((i + 0.5) / 7 - 0.5) * w; out.append(lathe([(0.52, h - 0.1), (0.50, h + 0.42), (0.34, h + 0.72), (0, h + 0.82)], S.brown, L(16, 7, 5), "merlon", (x, -0.92, 0), oval=0.62))
    return out + beam_ends(w * 0.96, -1.5, 2.9, 7, 0.09, 0.45)


def pylon(w, d, h, material, lean=0.13, bands=True, roll=True):
    """Tower with leaning faces, a rolled edge and a cornice that swings out"""
    b = box((w, d, h + 3), (0, 0, -3), material, taper=1 - lean)
    paint(b, dirty(h, 3, 0.8, 0.22))
    out = [b]
    k = 1 - lean
    out.append(box((w * k + 0.10, d * k + 0.10, 0.16), (0, 0, h - 0.14), S.red))
    flare = box((w * k + 0.1, d * k + 0.1, 0.52), (0, 0, h), material, taper=1 + 0.42 / (w * k)); out.append(flare)
    if L.fine and bands:
        for i, m in enumerate((S.red, S.blue, S.ochre)): out.append(box((w * (1 - lean * (0.10 + 0.05 * i)) + 0.05, d * (1 - lean * (0.10 + 0.05 * i)) + 0.05, 0.14), (0, 0, 0.45 + i * 0.17), m))
    return out


@model("Egypt/tower@0")
def tower():
    out = [mud(3.8, 3.8, 6.0, S.brown, soft=0.5, batter=0.16, parapet=0.9, rim=0.55, seed=45, rough=0.10)]
    if L.fine:
        for t in range(4):
            out += place([lathe([(0.42, 5.9), (0.40, 6.25), (0.26, 6.55), (0, 6.64)], S.brown, L(16, 7, 5), "merlon", (x, -1.38, 0), oval=0.7) for x in (-1.0, 0.0, 1.0)] + beam_ends(2.4, -1.62, 4.6, 3, 0.09, 0.4), (0, 0, 0), 90 * t)
        out += openings(out[0], [(0, -1.68, 3.3, 0.45, 0.55)])[1:]
    return out


@model("Egypt/gate@0")
def gate():
    """Two towers with leaning faces, masts with pennants, a lintel between them"""
    out = []
    for s in (1, -1):
        t = pylon(4.0, 3.9, 6.3, S.chalk)
        t += [pole((s * 1.35, -2.12, -0.5), (s * 1.35, -1.95, 8.3), 0.11, M.oak, 0.07, sides=L(10, 5, 3))] + banner(s * 1.35 - 0.45, -2.0, 8.1, 0.85, 1.9)
        out += place(t, (s * 3.25, 0, 0))
    out += [box((3.4, 3.0, 0.9), (0, 0, 3.7), S.chalk, 0.03), box((3.5, 3.15, 0.14), (0, 0, 3.66), S.red), box((3.6, 3.3, 0.34), (0, 0, 4.6), S.chalk, taper=1.05)]
    if L.fine:
        out.append(move(lathe([(0.50, 0), (0.44, 0.10), (0, 0.16)], S.gold, L(28, 12, 6), "sun"), (0, -1.52, 4.15), tilt=(90, 0)))
        for s in (1, -1): out += [box((1.15, 0.12, 3.3), (s * 1.28, 1.6, 0.02), M.oak, 0.02, turn=s * 80), box((1.1, 0.05, 0.20), (s * 0.95, -1.56, 4.08), S.blue)]
    return out


@model("Egypt/podium@0")
def podium():
    """Stage of brick with leaning faces, whitewashed, a broad stair"""
    body = box((24.0, 20.0, 4.6), (0, 0.2, -2.9), S.chalk, taper=0.975); paint(body, dirty(1.7, 51, 0.5, 0.22))
    top = box((23.0, 19.1, 0.05), (0, 0.2, 1.68), S.slab); paint(top, lambda p, n: 1 + 0.10 * speckle(p, 2.0, 5))
    out = [body, top, box((23.6, 19.7, 0.16), (0, 0.2, 1.52), S.red)] + flight(5.2, 1.7, 7, -9.75, 0.40)
    if L.fine:
        for s in (1, -1): out += [box((0.55, 3.0, 2.9), (s * 2.9, -11.1, -1.0), S.chalk, 0.06), box((0.75, 0.75, 1.4), (s * 2.9, -12.3, -0.2), S.chalk, 0.05)]
    return out


def sphinx(x, y, turn=0.0, z=0.0):
    """Lying lion with a man's head"""
    if not L.fine: return place([box((0.8, 2.0, 0.9), (0, 0, 0), S.sandstone)], (x, y, z), turn)
    body = [box((1.0, 2.9, 0.35), (0, 0, 0), S.sandstone, 0.05), lathe([(0.0, -1.05), (0.34, -0.9), (0.42, -0.2), (0.38, 0.5), (0.46, 0.8), (0, 1.0)], S.sandstone, L(22, 8, 5), "body")]
    move(body[1], (0, 0.1, 0.72), tilt=(90, 0), size=(1, 1.0, 1))
    for s in (1, -1): body.append(box((0.22, 1.1, 0.24), (s * 0.28, -1.05, 0.35), S.sandstone, 0.07))
    body += [box((0.72, 0.42, 0.62), (0, -0.72, 0.98), S.blue, 0.12, taper=0.72), box((0.34, 0.32, 0.46), (0, -0.90, 1.02), S.sandstone, 0.09)]
    return place(body, (x, y, z), turn)


@model("Egypt/palace@0")
def palace():
    """Great house: pylon with four masts before a court of lotus columns, the hall behind it with a window of appearance, a garden with a pool"""
    o = []
    for s in (1, -1):
        t = pylon(7.2, 2.9, 6.6, S.chalk, 0.12)
        if L.fine:
            for i, c in enumerate((S.red, S.blue, S.ochre, S.green)):                 # people in procession, painted
                x = -2.3 + i * 1.5
                front = lambda z: -1.45 * (1 - 0.12 * (z + 3) / 9.6) - 0.01
                lean = (-1.05, 0)
                t += [box((0.50, 0.07, 1.7), (x, front(2.5), 2.5), c, tilt=lean), box((0.30, 0.07, 0.42), (x + 0.02, front(4.2), 4.22), M.skin, tilt=lean), box((0.85, 0.09, 0.13), (x + 0.12, front(3.75), 3.75), S.gold, tilt=(-1.05, 14))]
        for x in (-2.1, 1.5): t += [pole((x, -1.66, -0.3), (x, -1.52, 9.0), 0.13, M.oak, 0.08, sides=L(10, 5, 3))] + banner(x + 0.55, -1.56, 8.8, 1.0, 2.1, M.cloth if x < 0 else M.cloth2)
        o += place(t, (s * 5.3, -4.4, 0))
    o += [box((3.6, 2.3, 1.0), (0, -4.4, 4.1), S.chalk, 0.04), box((3.8, 2.5, 0.16), (0, -4.4, 4.04), S.red), box((3.8, 2.5, 0.36), (0, -4.4, 5.1), S.chalk, taper=1.06)]
    if L.fine: o.append(move(lathe([(0.62, 0), (0.54, 0.12), (0, 0.18)], S.gold, L(28, 12, 6), "sun"), (0, -5.56, 4.6), tilt=(90, 0)))
    for s in (1, -1):                                       # court
        for i in range(5): o += column(s * 6.6, -2.2 + i * 1.35, 0, 2.9, 0.24, S.ochre, "lotus", S.blue)
        o += [box((2.5, 7.2, 0.26), (s * 7.5, 0.5, 2.9), S.chalk, 0.03), box((0.5, 8.6, 3.3), (s * 8.9, 0.3, 0), S.chalk, 0.05), box((2.7, 7.4, 0.14), (s * 7.5, 0.5, 2.86), S.red)]
    hall = box((15.0, 5.0, 4.4), (0, 6.2, 0), S.lime, taper=0.985); paint(hall, dirty(4.4, 61, 0.7, 0.18)); o.append(hall)
    o += [box((15.1, 5.1, 0.18), (0, 6.2, 4.20), S.red), box((15.0, 5.0, 0.45), (0, 6.2, 4.4), S.lime, taper=1.03)]
    for i in range(8): x = (i - 3.5) * 1.75; o += column(x, 2.95, 0, 3.5, 0.27, (S.ochre, S.red)[i % 2] if L.fine else S.ochre, "lotus", S.blue)
    o += [box((14.0, 1.5, 0.34), (0, 3.15, 3.5), S.lime, 0.04), box((14.2, 1.6, 0.14), (0, 3.15, 3.46), S.blue)]
    up = box((7.2, 3.4, 2.6), (0, 6.5, 4.8), S.lime, taper=0.97); o += openings(up, [(0, 4.82, 5.1, 1.5, 1.35)], S.gold) if L.fine else [up]
    o += [box((7.2, 3.4, 0.4), (0, 6.5, 7.4), S.lime, taper=1.05), box((7.15, 3.35, 0.16), (0, 6.5, 7.25), S.red)]
    for s in (1, -1): o += awning(s * 5.5, 6.2, 4.84, 3.2, 3.4, 1.9, M.cloth, 0.3) + banner(s * 2.3, 4.72, 7.0, 0.9, 1.9, M.cloth)
    o += [box((1.5, 0.12, 2.6), (0, 3.68, 0), M.dark)] + ([box((0.22, 0.25, 2.9), (s * 0.85, 3.60, 0), S.ochre, 0.04) for s in (1, -1)] + [box((2.1, 0.3, 0.3), (0, 3.58, 2.75), S.ochre, 0.04)] if L.fine else [])
    o += [box((3.0, 2.0, 0.26), (0, -0.3, 0), S.chalk, 0.06), box((2.55, 1.55, 0.06), (0, -0.3, 0.23), S.water)]
    for s in (1, -1): o += palm(s * 3.2, -0.9, 5.4, 70 + s) + palm(s * 2.9, 1.1, 4.7, 73 + s) + sphinx(s * 2.35, -7.6, 0)
    for x, y, t in ((-1.3, -6.8, 20), (1.2, -7.4, 200), (4.6, -6.6, 120), (0.3, -2.3, 10)): o += person(x, y, t, M.linen)
    return o


if __name__ == "__main__":
    import family
    family.main("nile", MODELS)

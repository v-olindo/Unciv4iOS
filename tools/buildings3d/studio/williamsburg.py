"""The young towns of America, which have no antiquity of their own: frame houses under clapboard with brick chimneys, a brick state house with a cupola, a meeting house, a palisade with blockhouses. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
import random
from craft import L, box, carve, face, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle, within
from timber import *
from masonry import *
from storeys import *
from aksum import yard_of
from gord import log_box, boards, pyramid_boards
from ordu import horse, sheep
import masonry

MODELS = {}
masonry.EXTRA.update({"whitepaint": ("planks", (1.34, 1.30, 1.20), PLAIN), "redbarn": ("planks", (0.72, 0.28, 0.20), PLAIN), "ochrepaint": ("planks", (1.10, 0.82, 0.46), PLAIN), "bluepaint": ("planks", (0.62, 0.76, 0.84), PLAIN), "colonialbrick": ("brick", (0.94, 0.52, 0.40), PLAIN), "shinglegrey": ("shingles", (0.66, 0.60, 0.54), PLAIN), "shinglebrown": ("shingles", (0.78, 0.56, 0.42), PLAIN), "shutter": ("planks", (0.24, 0.40, 0.34), PLAIN), "copper": ("sheet", (0.50, 0.72, 0.62), PLAIN)})


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = out_on_the_land(name, make)
        return make
    return register


def laid(parts):
    """Boards of a wall lie instead of standing"""
    parts[0]["turned"] = 1
    return parts


def chimney(x, y, z0, z1, w=0.75, d=0.62):
    return [box((w, d, z1 - z0), (x, y, z0), S.colonialbrick, 0.02)] + ([box((w + 0.16, d + 0.16, 0.16), (x, y, z1 - 0.28), S.colonialbrick), box((w * 0.5, d * 0.5, 0.06), (x, y, z1), M.dark)] if L.fine else [])


def frame_house(w, d, floors=1, bays=3, doors=(1,), seed=1, paint_=None, roof=None, rise=None, flue="middle", storey=2.05, shut=True, lean=False, wall=None, dormers=0):
    """Clapboard over posts on a footing of brick, sash windows with shutters, a steep roof of cedar shingles"""
    wall = wall or paint_ or S.whitepaint
    white = S.whitepaint if wall is not S.whitepaint else S.bluepaint
    h = floors * storey
    holes = [hole(((i + 0.5) / bays - 0.5) * w, 0.03, 0.85, 1.55, "door") if i in doors else hole(((i + 0.5) / bays - 0.5) * w, 0.72, 0.58, 0.86) for i in range(bays)]
    for f in range(1, floors): holes += windows(w, bays, f * storey + 0.60, (0.56, 0.80))
    sides = [q for f in range(floors) for q in windows(d, 1 if d < 3.4 else 2, f * storey + 0.72, (0.52, 0.78))]
    o = shell(w, d, h, wall, holes, windows(w, bays, 0.72, (0.5, 0.75), (0,)) if not Plain.on else (), sides if not Plain.on else (), sides if not Plain.on else (), trim=white, seed=seed, shutters=S.shutter if shut and not Plain.on else None, top=False, band=(0.22, S.colonialbrick))
    if wall not in (S.colonialbrick, S.redbarn): laid(o)
    if L.fine and not Plain.on:
        for x, zz, ww, hh, kind in holes:          # glazing bars
            if kind == "window": o += slight([box((0.05, 0.04, hh), (x, -d / 2 + 0.07, zz), white), box((ww, 0.04, 0.05), (x, -d / 2 + 0.07, zz + hh / 2), white)])
        o += [box((0.13, 0.13, h), (a * w / 2, b * d / 2, 0), white) for a in (1, -1) for b in (1, -1)]
    rise = rise or d * 0.62
    roof = roof or S.shinglegrey
    o += gabled(w, d, h, rise, wall, 0.22, 0.18, roof, white, seed, 0.12, roof, step=0)
    if lean: o += [box((w - 0.05, 1.15, h * 0.58 + 1.0), (0, d / 2 + 0.55, -1.0), wall)] + place(slope((-w / 2 - 0.15, -d / 2 - 1.3, h * 0.56), (w / 2 + 0.15, -d / 2 - 1.3, h * 0.56), (w / 2 + 0.15, -d / 2, h * 0.96), (-w / 2 - 0.15, -d / 2, h * 0.96), roof, seed, 0.10, 0), (0, 0, 0), 180)
    top = h + rise
    if flue == "middle": o += chimney(0.25, 0.1, h * 0.8, top + 0.85, 0.95, 0.75)
    elif flue == "ends":
        for s in (1, -1): o += chimney(s * (w / 2 - 0.38), 0.05, h * 0.8, top + 0.75)
    elif flue == "outside": o += [box((1.15, 0.62, h * 0.85 + 1), (w / 2 + 0.28, 0, -1.0), S.colonialbrick, 0.03)] + chimney(w / 2 + 0.28, 0, h * 0.8, top + 0.75)
    for i in range(dormers if L.fine else 0):
        x = ((i + 0.5) / dormers - 0.5) * w * 0.86
        o += place(shell(0.85, 1.0, 0.85, wall, [hole(0, 0.14, 0.5, 0.6)], foot=False, trim=white, top=False) + place(slope((-0.62, -0.56, 0.0), (0.62, -0.56, 0.0), (0.62, -0.02, 0.5), (-0.62, -0.02, 0.5), roof, 4, 0.06, 0) + slope((0.62, 0.52, 0.0), (-0.62, 0.52, 0.0), (-0.62, -0.02, 0.5), (0.62, -0.02, 0.5), roof, 5, 0.06, 0), (0, 0, 0.83), 90), (x, -d / 2 + 0.62, h + 0.12 + 0.28))
    return o


def picket(points, h=0.95, seed=1, material=None):
    """Fence of pales"""
    material, o = material or S.whitepaint, []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        long, turn = math.hypot(x1 - x0, y1 - y0), math.degrees(math.atan2(y1 - y0, x1 - x0))
        n = max(2, round(long / L(0.20, 0.52 if Plain.on else 0.36, 9)))
        part = [box((0.11, 0.05, h), (((i + 0.5) / n - 0.5) * long, 0, 0), material) for i in range(n)] + [box((long, 0.06, 0.08), (0, 0.04, h * q), material) for q in (0.28, 0.72)] if L.fine else [box((long, 0.05, h * 0.8), (0, 0, 0), material)]
        o += slight(place(part, ((x0 + x1) / 2, (y0 + y1) / 2, 0), turn))
    return o


def barrel(x, y, h=0.8, z=0.0): return [lathe([(h * 0.30, 0), (h * 0.38, h * 0.5), (h * 0.30, h), (0, h * 0.97)], M.oak, L(20, 8, 5), "barrel", (x, y, z))] + (slight([lathe([(h * 0.372, h * q), (h * 0.372, h * q + 0.06)], M.dark, L(20, 8, 5), "hoop", (x, y, z)) for q in (0.28, 0.64)]) if L.fine and not Plain.on else [])


def bell_tower(x, y, z, w=1.5, h=1.6, roof=None, spire=2.6):
    """Open lantern with a bell, a spire and a weathercock"""
    roof = roof or S.copper
    o = [box((w + 0.5, w + 0.5, 0.9), (0, 0, 0), S.whitepaint, 0.03), box((w + 0.66, w + 0.66, 0.12), (0, 0, 0.9), S.whitepaint)]
    o += [box((0.20, 0.20, h), (a * (w / 2 - 0.1), b * (w / 2 - 0.1), 1.0), S.whitepaint) for a in (1, -1) for b in (1, -1)] if L.fine else [box((w * 0.8, w * 0.8, h), (0, 0, 1.0), M.dark)]
    o += [box((w + 0.3, w + 0.3, 0.16), (0, 0, 1.0 + h), S.whitepaint), lathe([(w * 0.62, 1.16 + h), (w * 0.44, 1.5 + h), (w * 0.14, 1.16 + h + spire * 0.6), (0, 1.16 + h + spire)], roof, 8, "spire", smooth=False)]
    if L.fine: o += [lathe([(0.34, 1.35), (0.27, 1.6), (0.18, 1.95), (0, 2.05)], M.bronze, L(18, 8, 4), "bell"), pole((0, 0, 1.1 + h + spire), (0, 0, 1.75 + h + spire), 0.03, M.dark, sides=3), box((0.55, 0.05, 0.28), (0, 0, 1.45 + h + spire), S.gold)]
    return place(o, (x, y, z))


@model("America/cottage@=1", "works/America/cottage@=1")
def cottage(): return frame_house(3.9, 2.9, 1, 3, (1,), 3, S.whitepaint, S.shinglegrey, 2.0, "outside", 1.85) + barrel(-1.5, -1.8, 0.75) + woodpile(-2.6, 0.2, 90, 1.4, 3)


@model("America/house@=1", "works/America/house@=1")
def house():
    """Salt box: two floors in front, the roof running down to one at the back"""
    return place(frame_house(4.5, 3.0, 2, 3, (1,), 7, S.ochrepaint, S.shinglebrown, 1.7, "middle", 1.85, lean=True), (0, -0.4, 0)) + picket([(-2.3, -2.9), (-0.55, -2.9)]) + picket([(0.55, -2.9), (2.3, -2.9)]) + barrel(2.6, -1.6, 0.8)


@model("America/villa@=1", "works/America/villa@=1")
def villa():
    """Brick house of a planter with chimneys at both ends, dormers, a small porch, box trees"""
    o = frame_house(5.4, 3.3, 2, 5, (2,), 11, None, S.shinglegrey, 1.9, "ends", 1.9, wall=S.colonialbrick, dormers=3)
    o += posts([(s * 0.72, -2.55) for s in (1, -1)], 1.9, 0.09, S.whitepaint, 0.2, "doric", L(18, 6, 4)) + [box((1.9, 1.1, 0.25), (0, -2.15, -0.05), S.slab), box((1.9, 1.1, 0.16), (0, -2.15, 2.1), S.whitepaint)] + (pediment(1.7, -2.72, 2.26, 0.45, S.whitepaint, S.whitepaint) if L.fine else [])
    return o + hedge(-1.9, -2.3, 1.3, 0.45, 0.5, 12) + hedge(1.9, -2.3, 1.3, 0.45, 0.5, 13)


@model("America/row@=1")
def row():
    """Main street: cooper, shop with a bow window, tavern with its sign"""
    o = place(frame_house(2.9, 3.4, 1, 2, (1,), 21, S.redbarn, S.shinglegrey, 2.0, None, 2.0, shut=False), (-3.0, 0.2, 0)) + place(frame_house(3.0, 3.4, 2, 2, (1,), 22, S.bluepaint, S.shinglebrown, 1.8, "middle", 1.85), (0.05, 0.2, 0)) + place(frame_house(2.9, 3.4, 2, 3, (1,), 23, S.whitepaint, S.shinglegrey, 1.8, "ends", 1.7), (3.1, 0.2, 0))
    o += [box((1.05, 0.42, 1.05), (-0.70, -1.65, 0.55), S.whitepaint, 0.03), box((0.9, 0.06, 0.75), (-0.70, -1.87, 0.72), M.dark), box((1.2, 0.6, 0.12), (-0.70, -1.65, 1.6), S.shinglebrown)]
    if L.fine: o += [pole((2.0, -1.5, 2.9), (2.0, -2.5, 2.9), 0.045, M.dark, sides=3), box((0.07, 0.72, 0.62), (2.0, -2.15, 2.18), M.painted, 0.02)]
    return o + barrel(-3.7, -2.0, 0.75) + barrel(-3.1, -2.2, 0.75) + barrel(-3.4, -1.95, 0.7, 0) + [box((1.4, 0.4, 0.42), (3.5, -2.0, 0), M.oak)] + person(-1.4, -2.3, 20, M.linen) + person(1.3, -2.5, 320, S.blue)


@model("America/courtyard@=1")
def courtyard():
    """Farm in the town: house, red barn, a well with a sweep, an orchard row behind pales"""
    o = yard_of(5.0, 0.86, 31) + place(frame_house(4.5, 2.9, 2, 3, (1,), 32, S.whitepaint, S.shinglegrey, 1.6, "middle", 1.8), (-1.3, 1.9, 0)) + place(frame_house(3.6, 2.5, 1, 2, (0,), 33, S.redbarn, S.shinglebrown, 1.9, None, 2.1, shut=False), (3.1, 0.6, 0), -80)
    o += picket([(-3.9, -2.5), (-2.5, -3.5), (-0.9, -3.95)]) + picket([(0.9, -3.95), (2.5, -3.5), (3.9, -2.5)]) + small_tree(-3.2, -1.3, 2.6, seed=34) + small_tree(-1.9, -2.5, 2.4, seed=35)
    return o + [lathe([(0.55, 0), (0.55, 0.62), (0.42, 0.62), (0.42, 0.1)], S.rubble, L(24, 10, 6), "well", (0.9, -1.1, 0)), pole((1.9, -0.5, 0), (1.9, -0.5, 1.9), 0.07, M.bark, sides=L(8, 4, 3)), pole((2.8, 0.0, 0.9), (0.9, -1.1, 2.7), 0.05, M.bark, sides=L(8, 4, 3))] + sheep(-0.5, -2.0, 70) + sheep(0.4, -2.6, 110) + person(1.6, -2.0, 30, S.blue)


@model("America/tenement@=1")
def tenement():
    """Three brick houses under one roof, stoops before their doors"""
    o = frame_house(8.4, 3.7, 2, 6, (0, 2, 4), 41, None, S.shinglegrey, 2.0, "ends", 2.1, wall=S.colonialbrick, dormers=3) + chimney(0, 0.1, 4.0, 6.9)
    for i in (0, 2, 4): o += place(flight(1.1, 0.32, 2, 0, 0.3, S.slab), (((i + 0.5) / 6 - 0.5) * 8.4, -1.95, 0))
    return o + [box((8.5, 0.10, 0.16), (0, -1.88, 2.1), S.whitepaint)] + barrel(3.5, -2.3, 0.75) + person(-1.4, -2.8, 20, M.linen) + person(1.2, -2.9, 330, S.red)


W = 10.81


@model("America/wall@=1")
def wall():
    """Trunks set close, a walk behind them on trestles, a ditch's bank before"""
    o = bank(W, 2.2, 0.9, -1.0, 51) + place(stake_row(W, 4.3, 0.19, 52, 0, 1.0, M.oak), (0, -0.55, 0)) + [box((W, 1.3, 0.14), (0, 0.35, 2.9), M.silver), box((W, 0.9, 3.9), (0, 0.9, -1.0), M.earth, taper=1.0)]
    if L.fine: o += [pole((((i + 0.5) / 4 - 0.5) * W, 0.9, -0.3), (((i + 0.5) / 4 - 0.5) * W, 0.9, 3.8), 0.09, M.bark, sides=L(8, 4, 3)) for i in range(4)] + [pole((-W / 2, 0.9, 3.75), (W / 2, 0.9, 3.75), 0.06, M.bark, sides=L(8, 4, 3), cap=False), pole((-W / 2, -0.76, 3.3), (W / 2, -0.76, 3.3), 0.08, M.bark, sides=L(8, 4, 3), cap=False)]
    return within(o, W / 2)


def blockhouse(w, h, seed):
    """Two floors of squared logs, the upper one standing out on all sides with loopholes"""
    up = 1.9
    o = log_box(w, w, h, 0.19, seed, 0.12) + [box((w + 1.0, w + 1.0, 0.18), (0, 0, h), M.oak)] + log_box(w + 0.8, w + 0.8, up, 0.19, seed + 1, 0.10, z=h + 0.15)
    for t in range(4): o += place([box((0.46, 0.08, 0.20), (x, -w / 2 - 0.62, h + 1.1), M.dark) for x in ((-w * 0.28, w * 0.28) if L.fine else ())], (0, 0, 0), 90 * t)
    return o + [box((0.9, 0.10, 1.5), (0, -w / 2 - 0.20, 0), M.dark)] + place(hipped(w + 0.8, w + 0.8, h + up + 0.1, 1.5, 0.35, S.shinglegrey, seed, 0.12, S.shinglegrey, step=0), (0, 0, 0))


@model("America/tower@=1")
def tower(): return blockhouse(2.9, 3.0, 55)


@model("America/gate@=1")
def gate():
    o = []
    for s in (1, -1): o += place(blockhouse(2.5, 2.9, 57 + s * 2), (s * 3.45, 0, 0)) + banner(s * 3.45, -1.80, 4.3, 1.0, 1.9)
    o += [box((4.2, 0.34, 0.36), (0, -0.5, 3.45), M.oak, 0.03), box((4.2, 1.7, 0.14), (0, 0.2, 3.4), M.silver), box((3.4, 0.10, 0.9), (0, -0.6, 3.85), S.whitepaint)] + [box((0.36, 0.4, 3.6), (s * 1.78, -0.5, -0.2), M.oak, 0.03) for s in (1, -1)]
    if L.fine: o += [box((1.3, 0.12, 2.9), (s * 1.45, 1.2, 0.02), M.oak, 0.02, turn=s * 82) for s in (1, -1)] + [box((1.9, 0.05, 0.30), (0, -0.67, 4.15), M.painted)]
    return o


def state_house():
    """Two floors of brick, white cornices, a hipped roof with a balustrade and a cupola"""
    w, d, h = 9.6, 4.8, 4.9
    front = [hole(0, 0.05, 1.4, 2.1, "door")] + [hole(x, 0.85, 0.72, 1.15) for x in (-3.9, -2.75, -1.6, 1.6, 2.75, 3.9)] + [hole(x, 3.05, 0.70, 1.05) for x in (-3.9, -2.75, -1.6, 0, 1.6, 2.75, 3.9)]
    side = [hole(x, z, 0.70, 1.1) for z in (0.85, 3.05) for x in (-1.3, 1.3)]
    o = shell(w, d, h, S.colonialbrick, front, side, side, side, trim=S.whitepaint, seed=71, top=False, band=(0.45, S.slab), shutters=None)
    o += [box((w + 0.14, d + 0.14, 0.16), (0, 0, 2.5), S.whitepaint), box((w + 0.55, d + 0.55, 0.22), (0, 0, h - 0.05), S.whitepaint, 0.03)]
    if L.fine:
        o += [box((0.30, 0.16, h), (x, -d / 2 - 0.05, 0), S.whitepaint) for x in (-4.72, -0.98, 0.98, 4.72)] + [q for x, zz, ww, hh, k in front if k == "window" for q in slight([box((0.05, 0.04, hh), (x, -d / 2 + 0.07, zz), S.whitepaint), box((ww, 0.04, 0.05), (x, -d / 2 + 0.07, zz + hh / 2), S.whitepaint)])]
    o += place(pediment(2.5, -d / 2 - 0.10, h + 0.12, 0.85, S.whitepaint, S.whitepaint), (0, 0, 0)) + hipped(w, d, h + 0.05, 1.9, 0.28, S.shinglegrey, 72, 0.12, S.shinglegrey, step=0)
    for s in (1, -1): o += chimney(s * 3.6, 0.3, h + 0.4, h + 3.1, 0.95, 0.75)
    o += bell_tower(0, 0, h + 1.35, 1.7, 1.8, S.copper, 2.7)
    o += posts([(s * 1.15, -d / 2 - 1.3) for s in (1, -1)] + ([(s * 0.55, -d / 2 - 1.3) for s in (1, -1)] if L.fine else []), 2.3, 0.14, S.whitepaint, 0.3, "doric", L(24, 7, 4)) + [box((3.0, 1.6, 0.34), (0, -d / 2 - 0.75, -0.04), S.slab, 0.03), box((3.0, 1.6, 0.22), (0, -d / 2 - 0.75, 2.6), S.whitepaint)] + banner(0, -d / 2 - 1.58, 4.55, 1.2, 1.7)
    return o


@model("America/palace@=1")
def palace():
    """Capitol of a colony on a brick terrace with a lawn: the state house, offices at its sides, elms, a pump, pales around it, a pole with the flag"""
    w, d, lift = 22.4, 18.4, 1.2
    o = [paint(box((w, d, lift + 3.0), (0, 0, -3.0), S.colonialbrick), dirty(lift, 61, 0.5, 0.2)), box((w + 0.2, d + 0.2, 0.16), (0, 0, lift - 0.12), S.slab, 0.03), paint(box((w - 0.7, d - 0.7, 0.07), (0, 0, lift), M.turf), lambda p, n: 1 + 0.16 * speckle(p, 1.6, 62)), box((3.0, 11.0, 0.06), (0, -3.5, lift + 0.05), S.slab), box((15.5, 2.2, 0.06), (0, 1.0, lift + 0.045), S.slab)] + flight(4.4, lift, 5, -d / 2 - 0.1, 0.38, S.slab)
    t = place(state_house(), (0, 5.0, 0))
    for s in (1, -1):
        t += place(frame_house(5.4, 3.0, 2, 4, (1,), 73 + s, S.whitepaint if s > 0 else S.ochrepaint, S.shinglebrown, 1.7, "ends", 1.85), (s * 8.8, 1.0, 0), -s * 90)
        with Plain(): t += place(frame_house(3.6, 2.5, 1, 3, (1,), 76 + s, None, S.shinglegrey, 1.6, "middle", 1.9, wall=S.colonialbrick), (s * 8.6, -4.9, 0), -s * 90)
        t += small_tree(s * 4.0, -2.7, 4.6, seed=77 + s) + small_tree(s * 4.6, -6.4, 4.0, seed=79 + s) + picket([(s * 10.8, -8.7), (s * 2.7, -8.7)], 0.9) + picket([(s * 10.9, 8.5), (s * 10.9, -8.7)], 0.9) * (1 if L.at != 0 else 0)
        t += place(standard(0, 0, 7.4, 1.25, 2.8), (s * 2.9, -7.7, 0))
    t += [pole((0, -4.2, -0.2), (0, -4.2, 9.6), 0.10, S.whitepaint, 0.06, sides=L(10, 5, 3)), lathe([(0.10, 9.55), (0.13, 9.68), (0, 9.8)], S.gold, L(10, 5, 3), "ball", (0, -4.2, 0))] + place(banner(0.95, 0, 9.3, 1.7, 1.1), (0, -4.2, 0))
    t += horse(1.9, -5.4, 80, M.bark, saddle=True)
    for x, y, a, m in ((-0.8, -2.0, 20, S.blue), (1.1, -1.1, 300, M.linen), (-1.0, -6.2, 200, S.red), (5.9, -0.3, 120, M.wool)): t += person(x, y, a, m)
    return o + place(t, (0, 0, lift + 0.10))


@model("America/temple@=1")
def temple():
    """Meeting house: white boards, tall windows, a tower with a spire over its door, a yard of headstones"""
    w, d, h = 4.9, 7.0, 3.9
    tall = [hole(x, 1.0, 0.72, 2.1) for x in (-2.3, -0.75, 0.75, 2.3)]
    o = place(laid(shell(w, d, h, S.whitepaint, [hole(s * 1.6, 1.0, 0.6, 1.9) for s in (1, -1)], (), tall, tall, trim=S.whitepaint, seed=81, top=False, band=(0.3, S.slab))) + place(gabled(d, w, h, 2.5, S.whitepaint, 0.25, 0.18, S.shinglegrey, S.whitepaint, 82, 0.12, S.shinglegrey, step=0), (0, 0, 0), 90), (0, 1.2, 0))
    t = laid(shell(2.0, 2.0, 5.6, S.whitepaint, [hole(0, 0.05, 1.0, 1.9, "door"), hole(0, 3.0, 0.55, 1.1)], (), [hole(0, 3.0, 0.5, 1.0)], [hole(0, 3.0, 0.5, 1.0)], trim=S.whitepaint, seed=83, band=(0.3, S.slab))) + bell_tower(0, 0, 5.55, 1.4, 1.5, S.shinglegrey, 4.2)
    o += place(t, (0, -2.9, 0)) + flight(1.5, 0.3, 2, -3.95, 0.3, S.slab)
    rnd = random.Random(84)
    for i in range(L(12, 8, 3)):
        x, y = (1 if i % 2 else -1) * rnd.uniform(3.2, 4.5), -4.3 + 0.95 * (i // 2) + rnd.uniform(-0.15, 0.15)
        o += [box((0.46, 0.12, 0.66 + rnd.uniform(-0.1, 0.15)), (x, y, -0.02), S.stela if "stela" in masonry.EXTRA else M.rock, 0.05, turn=rnd.uniform(-8, 8), taper=0.9)]
    return o + picket([(-4.8, -5.2), (-1.0, -5.2)], 0.85) + picket([(1.0, -5.2), (4.8, -5.2)], 0.85) + small_tree(-4.3, 2.9, 4.2, seed=85) + person(0.4, -5.3, 20, M.dark) + person(-0.5, -5.6, 330, M.linen)


@model("America/market@=1")
def market():
    """Market hall of brick arches with a room over it, stalls and barrels around"""
    o = [paint(box((9.8, 7.8, 1.08), (0, 0, -1.0), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 1.3, 91))]
    k = arcade(6.4, 2.3, 2.6, 4, S.colonialbrick, 0.45, trim=S.whitepaint, seed=92, back=False) + [box((5.6, 1.8, 2.1), (0, 0, 0), M.dark)] * (0 if L.fine else 1)
    k += place(shell(6.2, 2.5, 1.7, S.whitepaint, windows(6.2, 5, 0.5, (0.5, 0.78)), windows(6.2, 4, 0.5, (0.5, 0.78)), windows(2.5, 1, 0.5, (0.5, 0.78)), windows(2.5, 1, 0.5, (0.5, 0.78)), trim=S.whitepaint, foot=False, seed=93, top=False, shutters=S.shutter), (0, 0, 2.3)) + gabled(6.2, 2.5, 4.0, 1.5, S.whitepaint, 0.22, 0.2, S.shinglegrey, S.whitepaint, 94, 0.12, S.shinglegrey, step=0) + bell_tower(0, 0, 4.9, 0.9, 0.9, S.copper, 1.3)
    o += place(k, (0, 1.9, 0.08))
    for i, (x, y) in enumerate(((-3.5, -1.2), (-1.2, -1.4), (1.2, -1.4), (3.5, -1.2), (-2.3, -3.1), (2.2, -3.1))):
        o += awning(x, y, 0.08, 1.8, 1.25, 1.7, (M.cloth, M.linen, S.red, M.cloth2, S.blue, M.linen)[i])
        if L.fine: o += [box((1.4, 0.55, 0.5), (x, y, 0.08), M.oak)] + [q for j in range(2) for q in basket(x - 0.33 + 0.66 * j, y, 0.20, 0.58, (S.red, S.green, M.grain)[(i + j) % 3])]
    return o + barrel(-0.5, -3.3, 0.75, 0.08) + barrel(0.2, -3.5, 0.75, 0.08) + person(-0.2, -2.3, 30, S.blue) + person(2.5, -2.2, 200, M.linen) + person(-3.4, -2.3, 100, S.red)


@model("works/America/post@=1")
def post():
    with Plain(): return market()


@model("America/library@=1")
def library():
    """College: three floors of brick in the Dutch manner, a cupola, a yard with elms"""
    w, d, h = 7.2, 3.6, 4.4
    rows = [hole(0, 0.05, 1.05, 1.9, "door")] + [hole(x, 0.8, 0.58, 0.95) for x in (-2.9, -1.95, -1.05, 1.05, 1.95, 2.9)] + [hole(x, 2.75, 0.56, 0.95) for x in (-2.9, -1.95, -1.0, 0, 1.0, 1.95, 2.9)]
    o = shell(w, d, h, S.colonialbrick, rows, windows(w, 5, 2.75, (0.5, 0.9)), windows(d, 2, 2.75, (0.5, 0.9)), windows(d, 2, 2.75, (0.5, 0.9)), trim=S.whitepaint, seed=101, top=False, band=(0.35, S.slab))
    o += [box((w + 0.12, d + 0.12, 0.13), (0, 0, 2.28), S.whitepaint), box((w + 0.4, d + 0.4, 0.18), (0, 0, h - 0.04), S.whitepaint)] + hipped(w, d, h + 0.05, 1.8, 0.2, S.shinglebrown, 102, 0.12, S.shinglebrown, step=0) + bell_tower(0, 0, h + 1.25, 1.1, 1.2, S.copper, 1.7)
    for s in (1, -1): o += chimney(s * 2.7, 0.2, h + 0.2, h + 2.5) + small_tree(s * 4.1, -2.0, 3.8, seed=103 + s)
    return o + flight(1.6, 0.34, 2, -1.85, 0.3, S.slab) + person(0.6, -3.0, 20, M.dark) + person(-0.5, -3.2, 330, S.blue) + person(1.7, -2.8, 300, M.dark)


@model("America/granary@=1")
def granary():
    """Corn cribs on stones and a red barn with its gable to the street"""
    o = yard_of(4.3, 0.76, 111) + place(frame_house(3.7, 3.3, 1, 1, (), 112, S.redbarn, S.shinglegrey, 2.1, None, 2.5, shut=False), (-1.4, 0.8, 0), 90) + [box((1.5, 0.08, 1.9), (-1.4, -1.10, 0), M.dark)] + [box((0.72, 0.10, 1.9), (-1.4 + s * 1.15, -1.14, 0), S.whitepaint) for s in (1, -1)]
    for i in range(2):
        k = [box((1.25, 2.3, 1.6), (0, 0, 0.45), M.grain if i else S.ochre, taper=1.18), box((1.3, 0.05, 1.6), (0, -1.16, 0.45), M.silver, taper=1.18)] + ([box((1.40, 0.10, 0.07), (0, -1.20, 0.6 + 0.3 * j), M.oak) for j in range(5)] + [pole((a * 0.5, b * 0.9, -0.3), (a * 0.5, b * 0.9, 0.5), 0.12, M.rock, sides=L(8, 4, 3)) for a in (1, -1) for b in (1, -1)] if L.fine else []) + place(gabled(2.4, 1.5, 2.0, 0.8, M.oak, 0.15, 0.15, S.shinglegrey, None, 113, 0.10, S.shinglegrey, step=0), (0, 0, 0), 90)
        o += place(k, (1.5 + 1.9 * i, 0.4 - 0.3 * i, 0), -6)
    return o + barrel(0.4, -2.0, 0.75) + barrel(0.9, -2.3, 0.75) + person(1.6, -2.2, 40, S.blue)


@model("works/America/barn@=1")
def farm():
    return yard_of(4.6, 0.86, 120) + place(frame_house(3.9, 2.8, 1, 3, (1,), 121, S.whitepaint, S.shinglegrey, 1.8, "outside", 1.85), (-1.5, 1.5, 0), 5) + place(frame_house(3.2, 2.6, 1, 2, (0,), 122, S.redbarn, S.shinglebrown, 1.9, None, 2.2, shut=False), (2.7, 0.3, 0), -72) + stack(-3.1, -1.4, 0.75, 1.8, 123) + picket([(-0.4, -3.2), (1.6, -3.1), (3.2, -2.3)], 0.85) + sheep(0.2, -1.9, 70) + sheep(1.0, -2.2, 110) + person(-0.9, -1.8, 200, S.blue)


@model("works/America/byre@=1")
def stable():
    return yard_of(4.3, 0.80, 130) + place(frame_house(5.4, 2.6, 1, 4, (0, 1, 2, 3), 131, S.redbarn, S.shinglegrey, 1.8, None, 2.0, shut=False), (0, 1.3, 0)) + horse(-0.9, -1.3, 70, M.bark) + horse(1.1, -1.5, 105, M.wool) + stack(-3.0, -0.9, 0.65, 1.5, 6) + picket([(-2.7, -2.3), (-1.0, -2.9), (1.0, -3.0), (2.8, -2.2)], 0.95, 132, M.silver) + person(2.9, -1.0, 200, S.blue)


@model("works/America/fort@=1")
def fort():
    """Square of trunks with two blockhouses at opposite corners, barracks, a flag"""
    o, r = yard_of(7.5, 0.97, 140), 5.9
    for k in range(4):
        for x, l in (((-3.65, 4.5), (3.65, 4.5)) if k == 0 else ((0, 11.8),)): o += place(place(stake_row(l, 2.9, 0.24, 141 + k, 0, 1.02, M.oak) if L.fine else [box((l, 0.3, 2.9), (0, 0, 0), M.oak)], (x, -r, 0)), (0, 0, 0), 90 * k) + place([box((l, 0.9, 0.12), (x, -r + 0.75, 1.7), M.silver)], (0, 0, 0), 90 * k)
    for a, b in ((-1, -1), (1, 1)):
        w = 2.4
        o += place([box((w, w, 3.3), (0, 0, -1.0), S.logs), box((w + 0.9, w + 0.9, 1.6), (0, 0, 2.3), S.logs), box((w + 1.0, w + 1.0, 0.14), (0, 0, 2.2), M.oak)] + ([box((0.5, 0.06, 0.18), (x, -w / 2 - 0.47, 3.1), M.dark) for x in (-0.8, 0.8)] if L.fine else []) + hipped(w + 0.9, w + 0.9, 3.85, 1.3, 0.3, S.shinglegrey, 145, 0.12, S.shinglegrey, step=0), (a * r, b * r, 0))
    o += [box((0.34, 0.4, 3.7), (s * 1.5, -r, -0.2), M.oak, 0.03) for s in (1, -1)] + [box((3.6, 0.4, 0.34), (0, -r, 3.2), M.oak, 0.03)] + banner(0, -r - 0.24, 3.2, 0.9, 1.2)
    o += place(frame_house(5.2, 2.5, 1, 4, (1, 2), 151, S.whitepaint, S.shinglegrey, 1.5, "ends", 1.9), (0.3, 3.5, 0)) + place(frame_house(3.6, 2.3, 1, 3, (1,), 152, S.redbarn, S.shinglebrown, 1.5, "middle", 1.8), (-3.9, -0.3, 0), 90)
    o += [pole((0.6, -1.3, -0.2), (0.6, -1.3, 7.2), 0.09, S.whitepaint, 0.05, sides=L(10, 5, 3))] + place(banner(0.75, 0, 7.0, 1.3, 0.9), (0.6, -1.3, 0))
    return o + [move(lathe([(0.20, 0), (0.17, 0.9), (0.14, 1.5), (0.17, 1.55), (0.08, 1.5)], M.dark, L(16, 7, 4), "gun"), (3.2, -2.6, 0.62), tilt=(84, 0))] + barrel(3.9, -1.7, 0.7) + person(-0.8, -4.3, 20, S.blue) + person(0.9, -4.3, 340, S.blue)


if __name__ == "__main__":
    import family
    family.main("williamsburg", MODELS)

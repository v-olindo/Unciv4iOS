"""Aksum: walls of stone and timber in turns, set back and forth, with the round ends of their beams standing out like heads, on stepped feet; tower pavilions, stelae cut as houses of many floors, round houses under thatch. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
import random
from craft import L, box, carve, face, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle, within
from timber import *
from craft import PLAINER
from masonry import *
from storeys import *
import masonry
import yards

MODELS = {}
masonry.EXTRA.update({"fieldstone": ("rubble", (0.94, 0.80, 0.64), PLAIN), "darkbeam": ("planks", (0.42, 0.28, 0.20), PLAIN), "basalt": ("ashlar", (0.74, 0.70, 0.66), PLAIN), "stela": ("marble", (0.80, 0.78, 0.76), PLAIN), "aksumwall": ("plaster", (1.08, 0.92, 0.72), WALL), "redclay": ("plaster", (0.80, 0.46, 0.32), PLAIN)})


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = out_on_the_land(name, make)
        return make
    return register


def heads(w, y, z, count, r=0.10, out=0.22):
    """Ends of the beams that tie the wall, left standing out: "monkey heads" """
    if not L.fine: return []
    return slight([pole((((i + 0.5) / count - 0.5) * w, y + 0.1, z), (((i + 0.5) / count - 0.5) * w, y - out, z), r, S.darkbeam, sides=L(12, 4 if Plain.on else 5, 3)) for i in range(count)])


def stepped(w, d, steps=3, rise=0.28, back=0.22, material=None, z=0.0):
    """Foot of a great house: courses of stone, each set back"""
    material = material or S.basalt
    return [paint(box((w + 2 * back * (steps - i), d + 2 * back * (steps - i), rise + (1.0 if i == 0 and z == 0 else 0)), (0, 0, z + rise * i - (1.0 if i == 0 and z == 0 else 0)), material, 0.03), lambda p, n: 1 + 0.10 * speckle(p, 1.1, 3)) for i in range(steps if L.fine else 1)] + ([] if L.fine else [box((w + 0.3, d + 0.3, rise * steps), (0, 0, z), material)])


def layered(w, d, h, z=0.0, seed=1, doors=(0.0,), lights=(), storey=1.15, corner=0.62, out=0.20, back=True, foot=True, upper=None, roof=True, lip=0.40, life=True, door=(0.95, 1.5)):
    """House of stone and timber in turns: corners and middles stand forward, beams run round it, their cross-pieces show as rows of heads; a flat roof behind a low wall"""
    wall = S.fieldstone
    holes = [hole(x, 0.03, *door, "door") for x in doors] + [hole(x, zz, 0.42, 0.55) for x, zz in lights]
    o = shell(w, d, h, upper or wall, holes, windows(w, 2, h * 0.6, (0.4, 0.5)) if back and not Plain.on else (), (), (), trim=S.darkbeam, z=z, foot=foot, seed=seed, top=not roof)
    # What stands forward: the four corners
    if L.fine or not Plain.on:
        for a in (1, -1):
            for b in (1, -1): o.append(paint(box((corner + out, corner + out, h + (1.0 if foot else 0)), (a * (w / 2 - corner / 2 + out / 2), b * (d / 2 - corner / 2 + out / 2), z - (1.0 if foot else 0)), wall, 0.03), dirty(h, seed + a, 0.5, 0.2)))
    levels = [q for q in (storey * (k + 1) for k in range(int(h / storey + 0.3))) if q < h - 0.15]
    for q in levels:
        o += [box((w + 0.06, d + 0.06, 0.15), (0, 0, z + q - 0.07), S.darkbeam)] + ([box((corner + out + 0.06, corner + out + 0.06, 0.15), (a * (w / 2 - corner / 2 + out / 2), b * (d / 2 - corner / 2 + out / 2), z + q - 0.07), S.darkbeam) for a in (1, -1) for b in (1, -1)] if L.fine else [])
        if not Plain.on or q == levels[0]:
            free = w - 2 * corner
            count = max(2, round(free / 0.62))
            o += heads(free, -d / 2, z + q + 0.16, count)
            if not Plain.on: o += place(heads(d - 2 * corner, -w / 2, z + q + 0.16, max(2, round((d - 2 * corner) / 0.75))), (0, 0, 0), 90) + place(heads(d - 2 * corner, -w / 2, z + q + 0.16, max(2, round((d - 2 * corner) / 0.75))), (0, 0, 0), -90)
    if roof:
        o += parapet(w + 2 * out - 0.05, d + 2 * out - 0.05, z + h, lip, 0.24, upper or wall) + ([box((w + 2 * out + 0.06, d + 2 * out + 0.06, 0.14), (0, 0, z + h - 0.18), S.darkbeam)] if L.fine else [])
        if life: o += on_roof(w - 0.3, d - 0.3, z + h + 0.05, seed, False, wall)
    return o


def turret(w, z, h=1.35, seed=1, material=None):
    """Room on a corner tower: windows all round, horns of stone on its corners"""
    material = material or S.aksumwall
    o = shell(w, w, h, material, windows(w, 2, 0.45, (0.42, 0.55)), windows(w, 2, 0.45, (0.42, 0.55)), windows(w, 2, 0.45, (0.42, 0.55)), windows(w, 2, 0.45, (0.42, 0.55)), trim=S.darkbeam, z=z, foot=False, seed=seed) + [box((w + 0.26, w + 0.26, 0.16), (0, 0, z + h), S.darkbeam), box((w + 0.10, w + 0.10, 0.07), (0, 0, z + h + 0.13), S.floor)]
    if L.fine: o += [box((0.34, 0.34, 0.55), (a * (w / 2 - 0.08), b * (w / 2 - 0.08), z + h + 0.14), S.white, 0.04, taper=0.45) for a in (1, -1) for b in (1, -1)]
    return o


def tukul(r=1.7, h=1.55, seed=1, top=None, stone=True):
    """Round house: a wall of stone in mud, a cone of thatch, an egg of clay on its tip"""
    o = round_wall(r, h, seed) if not stone else [paint(lumps(lathe([(r * 1.03, GROUND), (r * 1.03, 0), (r, 0.5), (r * 0.98, h)], S.fieldstone, L(56, 14, 7), "wall", smooth=True), 0.04, 0.35, seed), dirty(h, seed, 0.5, 0.25))]
    top = top or h + r * 1.15
    o += doorway(-r * 0.99, 0.85, min(1.4, h - 0.18), frame=S.darkbeam) + thatch(r * 2.75, r * 2.75, h - 0.15, top, courses=2 if not Plain.on else 1, seed=seed, sooty=False, belly=0.02, thick=0.34)
    if L.fine: o.append(lathe([(0.13, top - 0.1), (0.08, top + 0.1), (0.17, top + 0.28), (0.05, top + 0.50), (0, top + 0.62)], M.clay, L(14, 6, 4), "egg"))
    return o


def stela(x, y, h=9.0, floors=6, seed=1, z=0.0, turn=0.0):
    """One stone cut like a house of many floors: a door that never opens, beams with their heads, windows, a round top"""
    w, d = h * 0.125, h * 0.075
    if not L.fine: return place([box((w, d, h * 0.94), (0, 0, 0), S.stela, taper=0.78), box((w * 0.5, d * 0.7, h * 0.05), (0, 0, h * 0.94), S.stela)], (x, y, z), turn)
    k = lambda q: 1 - 0.22 * q / h            # how wide it still is there
    o = [box((w, d, h * 0.94 + 0.5), (0, 0, -0.5), S.stela, 0.03, taper=0.78), move(lathe([(0, -d * 0.36), (w * 0.36, -d * 0.36), (w * 0.36, d * 0.36), (0, d * 0.36)], S.stela, L(28, 12, 6), "crown", smooth=False), (0, 0, h * 0.945), tilt=(90, 0))]
    o += [box((w * 0.34, 0.06, h * 0.085), (0, -d / 2 + 0.01, 0.06), M.dark), box((w * 0.50, 0.10, 0.07), (0, -d / 2 + 0.01, 0.06 + h * 0.085), S.stela)]
    for i in range(1, floors + 1):
        q = h * (0.13 + 0.80 * (i - 1) / floors)
        ww, yy = w * k(q), -d / 2 * k(q)
        o.append(box((ww * 1.05, d * k(q) * 1.06, 0.10), (0, 0, q), S.stela))
        o += slight([pole((xx * ww * 0.36, yy + 0.06, q + 0.17), (xx * ww * 0.36, yy - 0.05, q + 0.17), 0.055 * h / 9, S.stela, sides=L(10, 5, 3)) for xx in (-1, -0.33, 0.33, 1)])
        o += slight([box((ww * 0.17, 0.05, h * 0.045), (xx * ww * 0.22, yy + 0.008, q + 0.30), M.dark) for xx in (-1, 1)])
    return place(o, (x, y, z), turn)


def yard_of(rx, oval, seed):
    yard = lathe([(rx, -0.3), (rx - 0.2, 0.05), (0, 0.10)], M.earth, L(40, 17, 10), "yard", oval=oval)
    return [paint(yard, lambda p, n: 1 + 0.16 * speckle(p, 1.3, seed))]


def dry_wall(points, h=1.0, seed=1):
    o = []
    for i, (a, b) in enumerate(zip(points, points[1:])):
        long = math.hypot(b[0] - a[0], b[1] - a[1])
        o += place([lumps(box((long + 0.2, 0.42, h + 0.8), (0, 0, -0.8), S.fieldstone, 0.08, taper=0.96), 0.05, 0.5, seed + i)], ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
    return o


def euphorbia(x, y, h=3.4, seed=1, z=0.0):
    """Candelabra tree of the highlands: a bare trunk, arms that all turn upwards"""
    rnd, o = random.Random(seed), [pole((x, y, z - 0.2), (x, y, z + h * 0.45), h * 0.045, M.bark, sides=L(10, 5, 3), cap=False)]
    for i in range(L(13, 5 if Plain.on else 8, 3)):
        a = i * 2.4 + seed; r = h * (0.10 + 0.045 * (i % 4)); t = h * rnd.uniform(0.30, 0.44)
        p, q, e = (x, y, z + t), (x + math.cos(a) * r, y + math.sin(a) * r, z + t + h * 0.10), (x + math.cos(a) * r * 1.15, y + math.sin(a) * r * 1.15, z + h * rnd.uniform(0.82, 1.0))
        o += [pole(p, q, h * 0.026, S.cypress, sides=L(8, 3, 3), cap=False), pole(q, e, h * 0.036, S.leaf, h * 0.022, sides=L(8, 4, 3), cap=False)]
    return o


@model("SubSaharan/cottage@=1", "works/SubSaharan/cottage@=1")
def cottage(): return tukul(1.75, 1.5, 3) + jar(1.8, -1.6, 0.7) + jar(2.2, -1.2, 0.5) + basket(-1.8, -1.7, 0.33)


@model("SubSaharan/house@=1", "works/SubSaharan/house@=1")
def house(): return layered(4.1, 3.2, 2.3, 0, 7, (0.0,), ((-1.0, 1.35), (1.0, 1.35))) + jar(2.7, -1.6, 0.7) + basket(-2.6, -1.8, 0.33)


@model("SubSaharan/villa@=1", "works/SubSaharan/villa@=1")
def villa():
    """House of two floors on two steps, limed above, a round kitchen beside it"""
    o = stepped(3.9, 3.2, 2) + layered(3.9, 3.2, 2.3, 0.56, 11, (0.0,), ((-0.95, 1.35), (0.95, 1.35)), foot=False, roof=False, back=False)
    o += layered(3.5, 2.8, 1.55, 2.86, 12, (), ((-0.9, 0.5), (0, 0.5), (0.9, 0.5)), foot=False, upper=S.aksumwall, corner=0.5) + flight(1.3, 0.56, 2, -2.05, 0.30, S.basalt)
    return place(o, (-0.9, 0.3, 0)) + place(tukul(1.15, 1.25, 13), (2.9, -0.2, 0), 25) + dry_wall([(1.7, -2.1), (3.8, -2.0)], 0.75, 14)


@model("SubSaharan/row@=1")
def row():
    """Three houses wall to wall, each with its own height, their workshops open to the street"""
    o = []
    for i, (x, w, h) in enumerate(((-2.95, 2.5, 2.3), (0.05, 2.6, 3.3), (3.0, 2.5, 2.3))):
        o += place(layered(w, 3.0, h, 0, 21 + i, (0.0,), ((-0.8, 2.3), (0.8, 2.3)) if i == 1 else (), corner=0.45, out=0.14, door=(1.15, 1.6), back=False, upper=S.aksumwall if i == 1 else None), (x, 0.3, 0))
    o += awning(-2.95, -1.95, 0, 1.9, 1.2, 1.75, M.cloth) + awning(3.0, -1.95, 0, 1.9, 1.2, 1.75, S.ochre)
    return o + jar(-3.3, -1.9, 0.6) + basket(-2.6, -1.9, 0.28) + basket(3.3, -2.0, 0.3) + jar(2.7, -1.9, 0.5) + jar(0.9, -1.9, 0.75) + person(-0.4, -2.2, 20, M.linen) + person(1.7, -2.5, 300, S.red)


@model("SubSaharan/courtyard@=1")
def courtyard():
    """Villa in the manner of Dungur: a block on steps in the middle of its court, low wings around it, a stair of two flights"""
    w, d = 9.4, 7.8
    o = [paint(box((w, d, 1.10), (0, 0, -1.0), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 1.2, 31))]
    o += place(stepped(3.4, 3.0, 3, z=0.1) + layered(3.4, 3.0, 3.3, 0.94, 32, (0.0,), ((-0.85, 2.4), (0, 2.4), (0.85, 2.4)), foot=False, back=False) + [q for s in (1, -1) for q in place(flight(0.9, 0.9, 4, 0, 0.26, S.basalt, 0.05), (s * 1.0, -1.75, 0), 0)], (0, 0.9, 0))
    with Plain():
        for s in (1, -1): o += place(layered(4.6, 1.6, 1.7, 0.1, 33 + s, (-1.2, 1.2), (), foot=False, corner=0.4, out=0.12), (s * 3.75, 0.9, 0), -s * 90)
        for s in (1, -1): o += place(layered(2.7, 1.3, 1.6, 0.1, 36 + s, (), ((0, 0.8),), foot=False, corner=0.4, out=0.12), (s * 3.1, -3.1, 0))
    return o + awning(0, -3.1, 0.1, 1.6, 1.0, 1.9, M.cloth) + jar(1.5, -1.9, 0.7, 0.1) + person(-0.5, -2.2, 20, M.linen, z=0.1) + person(1.0, -4.3, 330, S.red)


@model("SubSaharan/tenement@=1")
def tenement():
    """House of three floors, the uppermost limed, each a little smaller"""
    o = stepped(5.4, 3.7, 2) + layered(5.4, 3.7, 2.35, 0.56, 41, (-1.3, 1.3), ((0, 1.3), (-2.1, 1.35), (2.1, 1.35)), foot=False, roof=False, back=False) + layered(5.1, 3.4, 2.0, 2.91, 42, (), ((-1.6, 0.75), (-0.55, 0.75), (0.55, 0.75), (1.6, 0.75)), foot=False, roof=False, back=False, corner=0.55)
    o += layered(4.7, 3.0, 1.6, 4.91, 43, (), ((-1.5, 0.5), (-0.5, 0.5), (0.5, 0.5), (1.5, 0.5)), foot=False, upper=S.aksumwall, corner=0.5)
    return o + flight(1.2, 0.56, 2, -2.3, 0.3, S.basalt) + banner(0, -1.85, 4.6, 0.9, 1.5) + jar(-3.3, -2.4, 0.75) + person(1.9, -3.1, 20, S.red) + person(-0.6, -3.1, 340, M.linen)


W = 10.81


@model("SubSaharan/wall@=1")
def wall():
    """Stone and beams in turns, every second length set back, battlements of flat stones"""
    h, t = 3.9, 2.2
    o = stones((-W / 2, -t / 2 - 0.30), (W / 2, -t / 2 - 0.30), 0, 0.55, 1, 0.9, S.basalt, 51, 0.02, 0.04, 0.10)
    o += [paint(box((W, t, h + 1.0), (0, 0, -1.0), S.fieldstone), dirty(h, 52, 0.7, 0.25))]
    for i in (0, 2): o.append(paint(box((W / 4, t + 0.5, h + 1.0), ((i + 0.5) / 4 * W - W / 2, 0, -1.0), S.fieldstone, 0.03), dirty(h, 53 + i, 0.7, 0.25)))
    for q in (1.15, 2.30, 3.45):
        o.append(box((W, t + 0.06, 0.16), (0, 0, q), S.darkbeam))
        if L.fine:
            o += [box((W / 4 + 0.05, t + 0.56, 0.16), ((i + 0.5) / 4 * W - W / 2, 0, q), S.darkbeam) for i in (0, 2)]
            for i in range(4): o += place(heads(W / 4 * 0.86, -t / 2 - (0.25 if i % 2 == 0 else 0), q + 0.28, 3, 0.12, 0.24), ((i + 0.5) / 4 * W - W / 2, 0, 0))
    o += [box((W, t - 0.1, 0.10), (0, 0.05, h), S.floor), box((W, 0.34, 0.45), (0, -t / 2 + 0.16, h), S.fieldstone)] + battlements(W, h + 0.42, S.white, 9, (0.66, 0.36, 0.62), -t / 2 + 0.16)
    return within(o, W / 2)


def strong_tower(w, h, seed, room=True):
    o = layered(w, w, h, 0, seed, (), ((-0.5, 2.6), (0.5, 2.6)), corner=0.7, out=0.18, lip=0.25, life=False, back=False)
    return o + (turret(w - 0.25, h + 0.05, 1.35, seed + 1) if room else [])


@model("SubSaharan/tower@=1")
def tower(): return strong_tower(3.2, 4.7, 55)


@model("SubSaharan/gate@=1")
def gate():
    """Two towers with limed rooms and horns, a room of wood over the passage"""
    o = []
    for s in (1, -1): o += place(strong_tower(2.85, 4.7, 57 + s), (s * 3.42, 0, 0)) + banner(s * 3.42, -1.72, 4.3, 1.05, 2.2)
    o += [box((4.0, 2.3, 0.25), (0, 0, 3.5), S.darkbeam)] + place(shell(3.6, 2.0, 1.5, S.aksumwall, windows(3.6, 4, 0.5, (0.42, 0.6)), windows(3.6, 3, 0.5, (0.42, 0.6)), (), (), trim=S.darkbeam, foot=False, seed=59), (0, 0, 3.74)) + [box((3.9, 2.2, 0.16), (0, 0, 5.2), S.darkbeam), box((3.8, 2.1, 0.07), (0, 0, 5.33), S.floor)] + heads(3.3, -1.0, 3.62, 5, 0.12, 0.35)
    if L.fine: o += [box((1.35, 0.14, 2.9), (s * 1.48, 1.7, 0.02), M.oak, 0.02, turn=s * 83) for s in (1, -1)]
    return o


def throne(x, y, z=0.0, turn=0.0): return place([box((1.7, 1.5, 0.3), (0, 0, 0), S.basalt, 0.03), box((1.0, 0.9, 0.55), (0, 0.1, 0.3), S.stela, 0.03), box((1.0, 0.18, 1.5), (0, 0.5, 0.3), S.stela, 0.03)] + ([pole((a * 0.72, b * 0.62, 0.3), (a * 0.72, b * 0.62, 2.3), 0.06, S.darkbeam, sides=L(8, 4, 3)) for a in (1, -1) for b in (1, -1)] + [box((1.7, 1.5, 0.08), (0, 0, 2.3), M.cloth)] if L.fine else []), (x, y, z), turn)


@model("SubSaharan/palace@=1")
def palace():
    """Ta'akha Maryam as it is drawn from its foundations and from the stelae: a tall block with four corner towers on a stepped foot, wings around a paved court with a wide stair, thrones of stone, stelae of kings before it"""
    w, d, lift = 22.4, 18.4, 1.7
    o = stepped(w - 1.3, d - 1.3, 3, 0.57, 0.32) if L.fine else [box((w, d, lift + 1.0), (0, 0, -1.0), S.basalt)]
    o += [paint(box((w - 1.4, d - 1.4, 0.10), (0, 0, lift - 0.02), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 2.0, 61))] + flight(5.6, lift, 6, -d / 2 - 0.1, 0.36, S.basalt)
    b = stepped(8.0, 6.2, 2, 0.30, 0.26, z=0.06) + layered(8.0, 6.2, 4.6, 0.64, 62, (0.0,), ((-2.4, 1.4), (-1.3, 1.4), (1.3, 1.4), (2.4, 1.4), (-2.4, 3.1), (-1.2, 3.1), (0, 3.1), (1.2, 3.1), (2.4, 3.1)), foot=False, roof=False, door=(1.5, 2.2), corner=0.9)
    b += layered(7.0, 5.2, 2.2, 5.24, 63, (), ((-2.1, 0.8), (-0.7, 0.8), (0.7, 0.8), (2.1, 0.8)), foot=False, upper=S.aksumwall, corner=0.6) + [box((9.0, 7.0, 0.20), (0, 0, 5.16), S.darkbeam)]
    for s in (1, -1):
        for q in (1, -1):
            Plain.on = PLAINER.on = True            # four towers are a lot: their cross-beams only from the front
            b += place(layered(2.3, 2.3, 7.6, 0.64, 64 + s + q, (), ((0, 2.3), (0, 4.4), (0, 6.3)) if q < 0 else (), foot=False, corner=0.5, out=0.13, lip=0.2, life=False, back=False, storey=1.9 if q > 0 else 1.15) + turret(2.15, 8.3, 1.3, 66 + s), (s * 3.9, q * 2.7, 0))
            Plain.on = PLAINER.on = False
    b += flight(2.4, 0.64, 2, -3.65, 0.34, S.basalt) + banner(0, -3.24, 5.1, 1.5, 2.3)
    t = place(b, (0, 4.0, 0))
    with Plain():
        for s in (1, -1): t += place(layered(8.4, 2.4, 2.4, 0.05, 71 + s, (-2.4, 0, 2.4), ((-1.2, 1.3), (1.2, 1.3)), foot=False, corner=0.55), (s * 9.0, 2.1, 0), -s * 90)
    for i, (x, h) in enumerate(((-6.6, 7.4), (-4.6, 9.4), (4.6, 8.3))): t += stela(x, -4.6, h, (4, 6, 5)[i], 75 + i)
    t += throne(7.0, -4.4) + throne(8.8, -4.0, 0, -20)
    for s in (1, -1): t += place(standard(0, 0, 8.0, 1.25, 2.9), (s * 3.3, -7.3, 0))
    t += euphorbia(-9.0, -6.2, 3.2, 78)
    for x, y, a, m in ((-1.0, -3.4, 20, M.linen), (1.4, -4.6, 300, M.linen), (2.6, -2.2, 140, S.red), (-0.2, -7.0, 10, S.ochre)): t += person(x, y, a, m)
    return o + place(t, (0, 0, lift + 0.05))


@model("SubSaharan/temple@=1")
def temple():
    """Temple of Yeha: dressed stone without mortar behind six square pillars, and the field of stelae before it"""
    o = stepped(6.2, 7.4, 3, 0.32, 0.26) if L.fine else [box((7.2, 8.4, 0.96), (0, 0, 0), S.basalt)]
    o = place(o, (0, 1.2, 0))
    t = [paint(box((6.0, 5.4, 5.0), (0, 0.9, 0), S.sandstone, 0.04), lambda p, n: 1 + 0.08 * speckle(p, 1.4, 81)), box((6.2, 7.4, 0.30), (0, -0.05, 5.0), S.sandstone, 0.04)] + parapet(6.2, 7.4, 5.3, 0.36, 0.34, S.sandstone) + [box((1.4, 0.14, 2.6), (0, -1.84, 0), M.dark)]
    t += [box((0.52, 0.52, 5.0), ((i - (5 if L.fine else 3) / 2) * (1.08 if L.fine else 1.8), -3.4, 0), S.sandstone, 0.03) for i in range(6 if L.fine else 4)]
    if L.fine:
        t += [box((0.20, 0.10, 0.34), ((i - 5.5) * 0.5, -3.72, 5.06), S.white) for i in range(12)] + [box((0.42, 0.06, 0.42), (x, -1.83, 3.6), M.dark) for x in (-1.8, 1.8)]
        t += [box((0.30, 0.30, 0.5), (s * 2.95, q, 5.42), S.sandstone, 0.03, taper=0.5) for s in (1, -1) for q in (-3.5, 3.4)] + slight([box((1.7, 0.12, 0.16), (0, -1.88, 2.6), S.white)])
    o += place(t, (0, 1.2, 0.96)) + flight(2.4, 0.96, 4, -3.3, 0.30, S.basalt)
    o += stela(-3.6, -4.6, 6.4, 4, 82) + stela(3.5, -4.9, 5.0, 3, 83) + [lumps(box((0.42, 0.28, 2.1), (-1.9, -5.4, -0.3), S.stela, 0.08, taper=0.7), 0.04, 0.4, 84), lumps(box((0.36, 0.26, 1.6), (4.6, -3.9, -0.3), S.stela, 0.08, taper=0.7), 0.04, 0.4, 85)]
    return o + hearth(0.4, -5.3, 0.45) + person(-0.5, -5.6, 20, M.linen) + person(1.4, -5.9, 320, S.red)


@model("SubSaharan/market@=1")
def market():
    """Market of a kingdom that traded ivory for silk: mats and cloths, tusks, incense, sacks, a store of stone"""
    o = yard_of(5.4, 0.82, 91) + place(layered(6.2, 2.1, 2.1, 0, 92, (-1.7, 0, 1.7), (), door=(1.25, 1.6)), (0, 2.6, 0))
    for i, (x, y) in enumerate(((-3.4, -0.4), (-1.0, -0.7), (1.5, -0.5), (3.7, -0.9), (-2.1, -2.7), (0.6, -2.9))):
        o += awning(x, y, 0.08, 1.8, 1.3, 1.65, (M.cloth, S.palmmat, S.ochre, M.linen, S.red, M.cloth2)[i])
        if L.fine: o += [box((1.4, 0.9, 0.06), (x, y, 0.09), S.palmmat)] + [q for j in range(2) for q in basket(x - 0.35 + 0.7 * j, y, 0.22, 0.12, (M.grain, S.red, S.ochre)[(i + j) % 3])]
    if L.fine: o += [pole((2.7 + 0.16 * i, -2.4, 0.16), (3.1 + 0.16 * i, -3.1, 0.34), 0.075, M.bone, 0.02, sides=L(8, 5, 3), bend=0.1) for i in range(4)]
    return o + euphorbia(-4.4, 1.6, 3.0, 93) + person(-0.2, -1.7, 30, M.linen) + person(2.6, -1.6, 200, S.red) + person(-3.1, -1.7, 100, S.blue)


@model("works/SubSaharan/post@=1")
def post():
    with Plain(): return market()


@model("SubSaharan/library@=1")
def library():
    """House of the scribes of Ge'ez: a hall of stone and beams with a porch, inscribed slabs in three scripts before it"""
    o = stepped(5.6, 3.6, 2) + layered(5.6, 3.6, 2.7, 0.56, 101, (0.0,), ((-1.9, 1.4), (-1.0, 1.4), (1.0, 1.4), (1.9, 1.4)), foot=False, door=(1.15, 1.8), upper=None) + place(turret(1.9, 3.35, 1.2, 102), (0, 0.4, 0))
    o += posts([(s * 1.05, -2.55) for s in (1, -1)], 2.0, 0.16, S.sandstone, 0.5, sides=4) + [box((2.7, 1.3, 0.18), (0, -2.2, 2.5), S.darkbeam)] + flight(2.0, 0.56, 2, -2.35, 0.3, S.basalt)
    for s, h in ((1, 2.3), (-1, 2.0)):
        o.append(box((0.85, 0.26, h + 0.3), (s * 2.9, -3.0, -0.3), S.stela, 0.05, taper=0.9))
        if L.fine: o += slight([box((0.58, 0.03, 0.045), (s * 2.9, -3.125, 0.45 + 0.17 * k), M.dark) for k in range(8)])
    return o + euphorbia(-3.9, 0.4, 3.2, 103) + person(0.5, -3.5, 20, M.linen) + person(-0.7, -3.7, 330, M.linen) + person(1.7, -3.5, 300, S.ochre)


@model("SubSaharan/granary@=1")
def granary():
    """Bins of clay on stones, wide in the middle, each under a hat of thatch"""
    o = yard_of(4.2, 0.72, 111)
    for i, (x, y) in enumerate(((-2.3, 0.7), (0.0, 1.1), (2.3, 0.6), (-1.2, -1.0), (1.2, -1.0))):
        r, h = 0.82 + 0.06 * (i % 2), 2.0 + 0.2 * (i % 3)
        b = lathe([(r * 0.62, 0.28), (r * 1.05, h * 0.45), (r * 1.0, h * 0.7), (r * 0.72, h), (0, h)] if L.fine else [(r * 0.7, 0.2), (r, h * 0.5), (r * 0.7, h)], (S.redclay, S.brown)[i % 2], L(32, 12, 6), "bin"); paint(b, dirty(h, 112 + i, 0.6, 0.25))
        q = [b] + ([lumps(box((0.36, 0.36, 0.5), (math.cos(k * 2.1) * r * 0.5, math.sin(k * 2.1) * r * 0.5, -0.15), M.rock, 0.06), 0.03, 0.3, k) for k in range(3)] if L.fine else []) + thatch(r * 2.5, r * 2.5, h - 0.15, h + 1.1, courses=1, thick=0.22, belly=0.05, seed=113 + i, sooty=False)
        if L.fine: q += [box((0.40, 0.08, 0.42), (0, -r * 1.0, h * 0.55), M.dark)]
        o += place(q, (x, y, 0), 12 * (i - 2))
    return o + basket(-0.2, -2.3, 0.34) + basket(0.4, -2.5, 0.28) + person(2.4, -1.5, 40, M.linen)


@model("works/SubSaharan/barn@=1")
def farm():
    o = yard_of(4.6, 0.86, 120) + place(house(), (-1.1, 1.5, 0), 5) + place(tukul(1.25, 1.25, 122), (2.6, 0.9, 0), 20) + stack(-3.3, -1.4, 0.75, 1.8, 123)
    b = lathe([(0.5, 0.2), (0.85, 0.95), (0.6, 1.8), (0, 1.8)], S.redclay, L(28, 9, 5), "bin", (1.0, -1.6, 0))
    return o + [b] + place(thatch(2.1, 2.1, 1.7, 2.6, courses=1, thick=0.2, seed=124, sooty=False), (1.0, -1.6, 0)) + dry_wall([(-2.6, -2.9), (-0.6, -3.3)], 0.7, 125) + person(-0.4, -1.9, 200, M.linen)


@model("works/SubSaharan/byre@=1")
def stable():
    o = yard_of(4.3, 0.80, 130) + place(layered(5.2, 2.2, 1.8, 0, 131, (-1.5, 0, 1.5), (), door=(1.1, 1.4)), (0, 1.5, 0)) + yards.beast("ox", -0.4, -1.2, 75) + yards.beast("ox", 1.8, -1.1, 105) + stack(-3.0, -1.0, 0.65, 1.4, 6)
    return o + dry_wall([(-2.7, -2.5), (-1.0, -2.9), (0.9, -3.0)], 0.7, 132) + person(3.0, -1.2, 200, M.linen)


@model("works/SubSaharan/fort@=1")
def fort():
    """Square of stone and beams with four towers, houses around a stela"""
    o, r, h = yard_of(7.4, 0.96, 140), 5.9, 2.6
    for k in range(4):
        gap = k == 0
        for x, l in (((-3.35, 4.6), (3.35, 4.6)) if gap else ((0, 11.2),)):
            n = 2 if gap else 4
            seg = [paint(box((l, 1.1, h + 1.0), (x, 0, -1.0), S.fieldstone), dirty(h, 141 + k, 0.7, 0.25)), box((l, 1.18, 0.15), (x, 0, 1.1), S.darkbeam), box((l, 1.18, 0.15), (x, 0, 2.2), S.darkbeam), box((l, 0.24, 0.35), (x, -0.42, h), S.fieldstone)] + place(battlements(l, h + 0.33, S.white, n + 1, (0.62, 0.26, 0.5), -0.42), (x, 0, 0)) + place(heads(l * 0.9, -0.55, 1.38, n, 0.11, 0.22), (x, 0, 0))
            o += place(place(seg, (0, -r, 0)), (0, 0, 0), 90 * k)
    for a in (1, -1):
        for b in (1, -1): o += place([paint(box((2.1, 2.1, 4.6), (0, 0, -1.0), S.fieldstone), dirty(3.6, 150, 0.8, 0.25)), box((2.2, 2.2, 0.16), (0, 0, 1.6), S.darkbeam), box((2.2, 2.2, 0.16), (0, 0, 2.9), S.darkbeam)] + turret(1.9, 3.6, 1.1, 151), (a * r, b * r * 0.99, 0))
    o += place([box((2.4, 1.3, 0.2), (0, 0, 2.3), S.darkbeam), box((2.3, 0.14, 0.9), (0, -0.55, 2.5), S.aksumwall), box((2.3, 0.14, 0.9), (0, 0.55, 2.5), S.aksumwall)], (0, -r, 0)) + banner(0, -r - 0.66, 3.4, 0.9, 1.2)
    o += place(layered(5.4, 2.3, 2.1, 0, 153, (-1.3, 1.3), (), corner=0.5), (0, 3.2, 0)) + place(tukul(1.35, 1.3, 154), (-3.4, 0.2, 0), 60) + place(tukul(1.35, 1.3, 155), (3.4, -0.1, 0), -60)
    return o + stela(0, -0.6, 4.6, 3, 156) + person(-0.9, -4.2, 20, S.red) + person(0.9, -4.0, 340, M.linen)


if __name__ == "__main__":
    import family
    family.main("aksum", MODELS)

"""Eastern Europe of Herodotus' wooden city Gelonus (4.108): walls high and all of wood, houses of logs with white rooms above, shrines "in the Greek way" but of wood; gold stags, cauldrons and felt wagons of the Scythians. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
import random
from craft import L, box, carve, face, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle, within
from timber import *
from masonry import *
from storeys import *
import masonry
from gord import boards, log_box, pyramid_boards
import yards

MODELS = {}
masonry.EXTRA.update({"bluewood": ("planks", (0.34, 0.50, 0.68), PLAIN), "redwood": ("planks", (0.78, 0.30, 0.20), PLAIN), "whitewood": ("planks", (1.30, 1.22, 1.08), PLAIN), "felt": ("cloth", (0.92, 0.88, 0.78), PLAIN)})


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = out_on_the_land(name, make)
        return make
    return register


def frame_window(x, y, z, w=0.55, h=0.55, shut=None):
    """Window in a wall of logs: dark, in a painted frame that stands before the trunks"""
    if not L.fine: return []
    trim = S.bluewood
    out = [box((w, 0.06, h), (x, y, z), M.dark), box((w + 0.34, 0.14, 0.14), (x, y - 0.05, z + h), trim), box((w + 0.26, 0.14, 0.11), (x, y - 0.05, z - 0.11), trim)] + [box((0.12, 0.12, h), (x + s * (w / 2 + 0.06), y - 0.04, z), trim) for s in (1, -1)]
    if not Plain.on: out.append(box((w * 0.9, 0.05, 0.30), (x, y - 0.07, z + h + 0.12), S.whitewood, taper=0.25))
    if shut: out += [box((w * 0.48, 0.05, h), (x + s * w * 0.90, y - 0.05, z), shut) for s in (1, -1)]
    return slight(out)


def gable(w, d, eave, rise, seed=1, material=None):
    """Boards under the ends of a roof, a round sign of the sun on them"""
    material = material or M.pale
    out = [face([(s * w / 2, -s * d / 2, eave), (s * w / 2, s * d / 2, eave), (s * w / 2, 0, eave + rise * 0.97)], material) for s in (1, -1)]
    if L.fine and not Plain.on: out += slight([move(lathe([(d * 0.085, 0), (d * 0.075, 0.07), (0, 0.08)], S.gold if seed % 2 else S.redwood, L(20, 9, 6), "sun"), (s * w / 2, 0, eave + rise * 0.42), tilt=(0, s * 90)) for s in (1, -1)])
    return out


def house_of_logs(w, d, seed, upper=False, roof="boards", doors=(0.0,), lights=(), low=1.9, high=1.75, rise=None, over=None, jut=0.28, back=True):
    """Ground floor of notched trunks, perhaps a room above it that stands out over them, limed white between blue posts"""
    o = log_box(w, d, low, 0.19 if Plain.on else 0.17, seed)
    for x in doors: o += doorway(-d / 2 - 0.12, 0.95, 1.5, x=x, frame=S.bluewood)
    for x in lights: o += frame_window(x, -d / 2 - 0.19, 0.82)
    ww, dd, top = w, d, low
    if upper:
        ww, dd, top = w + 2 * jut, d + 2 * jut, low + high
        bays = max(2, round(w / 1.6))
        side = windows(dd, 1 if dd < 3.6 else 2, 0.65, (0.5, 0.6))
        o += [box((ww + 0.10, dd + 0.10, 0.20), (0, 0, low - 0.02), M.oak)] + shell(ww, dd, high, S.lime, windows(ww, bays, 0.62, (0.52, 0.64)), windows(ww, bays, 0.65, (0.5, 0.6), (0,)) if back and not Plain.on else (), () if Plain.on else side, () if Plain.on else side, trim=S.bluewood, z=low, foot=False, seed=seed, shutters=None if Plain.on else S.bluewood, top=False)
        if L.fine:
            o += [box((0.18, 0.18, high), (a * ww / 2, b * dd / 2, low), S.bluewood) for a in (1, -1) for b in (1, -1)] + [box((ww + 0.16, 0.16, 0.18), (0, s * dd / 2, top - 0.18), S.bluewood) for s in (1, -1)]
            o += slight([pole((((i + 0.5) / 5 - 0.5) * ww, -d / 2 + 0.2, low - 0.12), (((i + 0.5) / 5 - 0.5) * ww, -dd / 2 - 0.14, low - 0.12), 0.09, M.bark, sides=L(8, 4, 3)) for i in range(5)])
    rise, over = rise or dd * (0.50 if upper else 0.60), over if over is not None else 0.20 if upper else 0.45
    o += gable(ww, dd + (0 if upper else 0.15), top, rise, seed)
    return o + (boards(ww, dd, top, rise, over, 0.45, seed + 1) if roof == "boards" else gable_thatch(ww, dd * 1.40, top - 0.25, top + rise, seed + 1, 0.40, L(2, 1 if Plain.on else 2, 1)))


def stag(x, y, z, h=1.0, turn=0.0, material=None):
    """The lying stag of Scythian goldwork with antlers swept along its back, on a roof or a pole"""
    material = material or S.gold
    if not L.fine: return [box((h * 0.9, h * 0.2, h * 0.7), (x, y, z), material, turn=turn)]
    k = lambda a, b, r, r1=None: pole((a[0] * h, 0, a[1] * h), (b[0] * h, 0, b[1] * h), r * h, material, None if r1 is None else r1 * h, sides=L(10, 5, 3))
    o = [k((-0.42, 0.30), (0.20, 0.36), 0.15, 0.13), k((0.16, 0.36), (0.40, 0.74), 0.10, 0.06), k((0.36, 0.74), (0.66, 0.66), 0.065, 0.03), k((-0.36, 0.20), (-0.02, 0.05), 0.06, 0.04), k((0.16, 0.24), (0.40, 0.06), 0.05, 0.035), k((0.34, 0.80), (-0.46, 0.84), 0.035, 0.02)]
    o += [k((0.20 - 0.17 * i, 0.81), (0.10 - 0.17 * i, 1.04), 0.03, 0.01) for i in range(L(4, 3, 0))]
    return slight(place(o, (x, y, z), turn))


def top_of_pole(x, y, h=4.2, seed=1, turn=0.0):
    """Pole with a gold stag or bird on it, a tassel in the nation's colour and bells, as they stood at burials and wagons"""
    return [pole((x, y, -0.4), (x, y, h), 0.085, M.oak, 0.065, sides=L(10, 5, 3))] + stag(x, y, h - 0.05, 0.85, turn) + ([lathe([(0.07, h * 0.66), (0.20, h * 0.69), (0.13, h * 0.86), (0.05, h * 0.90)], M.cloth, L(14, 6, 4), "tassel", (x, y, 0))] if L.fine else [])


def cauldron(x, y, h=1.0, fire=True, z=0.0):
    """Scythian cauldron of bronze on its one foot, handles on the rim"""
    if not L.fine: return [lathe([(h * 0.35, 0), (h * 0.45, h * 0.6), (0, h * 0.9)], M.bronze, 6, "cauldron", (x, y, z))]
    r = h * 0.44
    o = [lathe([(r * 0.62, 0), (r * 0.26, h * 0.20), (r * 0.30, h * 0.34), (r * 0.82, h * 0.48), (r, h * 0.70), (r * 0.92, h * 0.92), (r * 0.82, h * 0.91), (r * 0.80, h * 0.78), (0, h * 0.76)], M.bronze, L(36, 12, 6), "cauldron", (x, y, z))]
    o += slight([pole((x + s * r * 0.9 + q * 0.10 * h, y, z + h * 0.90), (x + s * r * 0.9, y, z + h * 1.08), 0.03 * h, M.bronze, sides=L(8, 4, 3)) for s in (1, -1) for q in (1, -1)])
    return o + (hearth(x, y, h * 0.55) if fire else [])


def stone_man(x, y, h=1.9, seed=1, turn=0.0):
    """Scythian stela: a warrior cut flat into a slab, a horn in his hand"""
    o = [lumps(box((0.62, 0.34, h * 0.72), (0, 0, -0.2), M.rock, 0.08, taper=0.92), 0.03, 0.4, seed), lathe([(0.15, h * 0.48), (0.22, h * 0.62), (0.20, h * 0.78), (0, h * 0.86)], M.rock, L(16, 7, 4), "head", oval=0.8)]
    if L.fine: o += slight([pole((-0.24, -0.17, h * 0.34), (0.14, -0.20, h * 0.27), 0.05, M.rock, sides=L(8, 4, 3)), pole((0.25, -0.17, h * 0.20), (-0.10, -0.20, h * 0.16), 0.05, M.rock, sides=L(8, 4, 3))])
    return place(o, (x, y, 0), turn)


def wagon(x, y, turn=0.0, seed=1):
    """House on wheels under felt, as Hippocrates saw them: four wheels, a barrel of felt with a pattern in it, a shaft"""
    o = [box((2.9, 1.4, 0.20), (0, 0, 0.55), M.oak)]
    n = L(14, 6, 3)
    arch = [[Vector((xx, math.cos(math.pi * k / n) * 0.78, 0.75 + 1.30 * math.sin(math.pi * k / n) ** 0.8)) for k in range(n + 1)] for xx in L((-1.5, -0.9, -0.3, 0.3, 0.9, 1.5), (-1.5, 0, 1.5), (-1.5, 1.5))]
    sheet = grid(arch, S.felt, "felt"); o.append(paint(sheet, lambda p, q: 1 + 0.10 * speckle(p, 0.8, seed)))
    for s in (1, -1): o.append(face([(s * 1.45, math.cos(math.pi * k / n) * 0.74 * s, 0.75 + 1.26 * math.sin(math.pi * k / n) ** 0.8) for k in range(n + 1)], M.cloth if s > 0 else S.felt))
    if L.fine:
        o += [grid([[p + Vector((0, 0, 0)) * 0 + Vector((a, 0, 0)) + (p - Vector((p.x, 0, 0.75))).normalized() * 0.03 for p in arch[0]] for a in (b, b + 0.22)], M.cloth, "band") for b in (0.25, 2.45)]
        for a in (1, -1):
            for b in (1, -1): o += place([move(t, (0, 0, 0), 90) for t in yards.wheel(0.52)], (b * 0.95, a * 0.86, 0.52))
        o.append(pole((1.4, 0, 0.60), (3.0, 0, 0.32), 0.06, M.bark, sides=L(8, 4, 3)))
    return place(o, (x, y, 0.03), turn)


@model("EastEurope/cottage@=1", "works/EastEurope/cottage@=1")
def cottage(): return house_of_logs(3.9, 3.0, 3, False, "thatch", (-0.4,), (1.0,), 1.7) + woodpile(2.8, -0.5, 90, 1.5, 3) + jar(-1.6, -2.1, 0.65)


@model("EastEurope/house@=1", "works/EastEurope/house@=1")
def house(): return house_of_logs(4.5, 3.1, 7, True, "boards", (0.0,), (-1.45, 1.45), 1.8, 1.55) + woodpile(3.1, -0.6, 90, 1.6, 3) + basket(1.3, -2.3, 0.34)


@model("EastEurope/villa@=1", "works/EastEurope/villa@=1")
def villa():
    """Two floors and a gallery on turned posts along the front, a stair, a store beside it"""
    w, d = 5.0, 3.2
    o = place(house_of_logs(w, d, 11, True, "boards", (-1.3, 0.9), (), 1.9, 1.7, 2.3, 0.95, 0.10), (-0.9, 0.3, 0))
    g = [box((w + 0.5, 1.15, 0.13), (0, -d / 2 - 0.66, 1.86), M.oak)] + posts(line((-w / 2, -d / 2 - 1.12), (w / 2, -d / 2 - 1.12), 5 if L.fine and not Plain.on else 3 if L.fine else 2), 2.80, 0.11, S.redwood, -0.1, "doric" if not Plain.on else None, L(20, 6, 4) if not Plain.on else L(12, 5, 3)) + [box((w + 0.5, 0.09, 0.62), (0, -d / 2 - 1.17, 2.0), S.whitewood), box((w + 0.55, 0.13, 0.10), (0, -d / 2 - 1.18, 2.62), S.redwood)]
    return o + place(g, (-0.9, 0.3, 0)) + place(store(0, 0, 0, 12, 1.8, 1.6, 0.7), (3.1, 0.4, 0)) + hurdle([(1.9, -2.5), (3.9, -2.2)], 0.9, 13) + banner(0.7, -2.55, 2.55, 0.8, 1.0)


@model("EastEurope/row@=1")
def row():
    """Workshops with their gables to the street: bronze caster, potter, a house with a room above"""
    o = place(house_of_logs(3.3, 2.7, 15, False, "boards", (), (), 1.8, rise=1.9), (-2.9, 0.1, 0), 90) + place(house_of_logs(3.0, 2.5, 17, True, "boards", (), (), 1.8, 1.5, rise=1.8, jut=0.14), (0.05, 0.0, 0), 90) + place(house_of_logs(3.2, 2.7, 19, False, "thatch", (), (), 1.8), (3.0, 0.2, 0), 90)
    for x, y, wide in ((-2.9, -1.72, 1.5), (0.05, -1.68, 1.1), (3.0, -1.60, 1.4)): o += doorway(y, wide, 1.5, x=x, frame=S.bluewood)
    return o + cauldron(-2.3, -2.6, 0.95) + [box((0.5, 0.34, 0.5), (-3.5, -2.5, 0), M.bark, 0.04)] + jar(2.2, -2.3, 0.7) + jar(2.75, -2.55, 0.55) + jar(3.6, -2.4, 0.75) + banner(0.05, -2.0, 3.1, 0.9, 1.1) + person(-1.3, -2.7, 300, M.wool) + person(1.3, -2.6, 30, S.blue)


def yard_of(rx, oval, seed, rim=0.3):
    yard = lathe([(rx, -0.3), (rx - 0.2, 0.05), (0, 0.10)], M.earth, L(40, 17, 10), "yard", oval=oval)
    return [paint(yard, lambda p, n: 1 + 0.16 * speckle(p, 1.3, seed))]


def palings(points, h=1.2, seed=1):
    """Fence of split stakes"""
    o = []
    for i, (a, b) in enumerate(zip(points, points[1:])):
        long = math.hypot(b[0] - a[0], b[1] - a[1])
        o += place(stake_row(long, h, 0.10, seed + i, 0, 1.25), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
    return o


@model("EastEurope/courtyard@=1")
def courtyard():
    """Farm of a great family: house with a white upper floor, byre and store about a yard behind palings, a gate with a roof of its own, a wagon of felt"""
    o = yard_of(5.0, 0.86, 21) + place(house_of_logs(5.0, 2.9, 22, True, "boards", (-0.8,), (1.2,), 1.8, 1.5), (-1.0, 2.0, 0)) + place(house_of_logs(3.0, 2.2, 24, False, "thatch", (0.0,), (), 1.5), (3.3, 0.9, 0), -84)
    o += wagon(-2.6, -1.2, 64, 25) + palings([(-3.9, -2.6), (-1.1, -3.9)], 1.25, 26) + palings([(1.2, -3.9), (3.9, -2.6)], 1.25, 28)
    if L.fine: o += [pole((s * 1.1, -3.95, -0.3), (s * 1.1, -3.95, 2.5), 0.15, S.redwood, sides=L(10, 5, 3)) for s in (1, -1)] + place(boards(2.4, 0.9, 2.5, 0.55, 0.2, 0.2, 29), (0, -3.95, 0))
    return o + cauldron(1.0, -1.4, 0.9) + person(0.2, -2.0, 30, S.red) + person(1.9, -2.1, 250, M.linen)


@model("EastEurope/tenement@=1")
def tenement():
    """Long house for several families: logs below, limed walls of daub above, thatch to keep ten metres of it dry"""
    w, d = 8.4, 3.9
    o = log_box(w, d, 1.5, 0.19, 31) + shell(w + 0.1, d + 0.1, 1.1, S.lime, windows(w, 5, 0.25, (0.55, 0.5)), (), (), (), trim=S.bluewood, z=1.5, foot=False, seed=32, top=False, shutters=S.bluewood)
    for x in (-2.5, 2.5): o += doorway(-d / 2 - 0.12, 1.0, 1.55, x=x, frame=S.bluewood)
    o += gable(w + 0.1, d + 0.1, 2.6, 2.6, 2) + gable_thatch(w, d * 1.40, 2.3, 5.2, 33, 0.42)
    if L.fine: o += [pole((s * (w / 2 + 0.36), q * (d / 2 + 0.6), 2.0), (s * (w / 2 + 0.30), -q * 0.5, 5.7), 0.10, S.redwood, 0.07, sides=L(8, 4, 3)) for s in (1, -1) for q in (1, -1)]
    return o + woodpile(0.1, -2.5, 0, 2.0, 3) + jar(-3.7, -2.6, 0.8) + basket(3.6, -2.6, 0.34) + person(1.3, -3.0, 20, M.wool)


W = 10.81


def log_front(w, h, r, seed, y):
    """Trunks lying one on the other, for a wall between joints"""
    o, n, rnd = [], max(2, round(h / (2 * r))), random.Random(seed)
    for k in range(n):
        log = pole((-w / 2, y, (k + 0.5) * h / n), (w / 2, y, (k + 0.5) * h / n), h / n * 0.57, S.logs, sides=L(12, 5, 3), cap=False); tone = rnd.uniform(0.82, 1.12); o.append(paint(log, lambda p, q, t=tone: t))
    return o


@model("EastEurope/wall@=1")
def wall():
    """High and all of wood: boxes of trunks filled with earth, a storey of boards standing out over them with slits for bows, roofed"""
    h, t, up = 3.0, 2.6, 1.75
    o = []
    if L.fine:
        o += log_front(W, h, 0.18, 41, -t / 2) + [pole((((i + 0.5) / 4 - 0.5) * W, -t / 2 - 0.42, z), (((i + 0.5) / 4 - 0.5) * W, t / 2, z), 0.17, M.bark, sides=L(12, 5, 3)) for z in (0.7, 1.7, 2.75) for i in range(4)]
        o.append(box((W, t - 0.1, h + 1.5), (0, 0.05, -1.5), S.logs)); o[-1]["turned"] = 1
    else: o.append(box((W, t, h + 1.5), (0, 0, -1.5), S.logs)); o[-1]["turned"] = 1
    o += bank(W, 2.4, 0.8, -t / 2 - 0.5, 42) + [box((W, t + 0.7, 0.16), (0, -0.2, h), M.oak), box((W, 0.16, up), (0, -t / 2 - 0.42, h + 0.1), M.pale), box((W, 0.20, 0.20), (0, -t / 2 - 0.44, h + 0.55), S.redwood)]
    if L.fine:
        o += slight([box((0.16, 0.06, 0.55), (((i + 0.5) / 8 - 0.5) * W, -t / 2 - 0.52, h + 0.95), M.dark) for i in range(8)]) + [pole((((i + 0.5) / 4 - 0.5) * W, t / 2 - 0.3, h), (((i + 0.5) / 4 - 0.5) * W, t / 2 - 0.3, h + up + 0.1), 0.10, M.bark, sides=L(8, 4, 3)) for i in range(4)]
    return within(o + place(boards(W, 2.8, h + up + 0.05, 0.95, 0.30, 0.0, 44, painted=False), (0, -0.2, 0)), W / 2)


def log_tower(w, h, seed, up=2.0, roof=4.0, cloths=()):
    """Tower of trunks, a storey of boards standing out over it, a steep tent of shingles"""
    o = log_box(w, w, h, 0.20, seed, 0.26) + [box((w + 0.95, w + 0.95, 0.18), (0, 0, h), M.oak)]
    q = w + 0.8
    for t in range(4):
        side = [box((q, 0.12, up), (0, -q / 2, h + 0.15), M.pale), box((q + 0.06, 0.18, 0.20), (0, -q / 2 - 0.02, h + 0.6), S.redwood)]
        if L.fine: side += slight([box((0.34, 0.06, 0.62), (x * q * 0.26, -q / 2 - 0.07, h + 1.05), M.dark) for x in (-1, 1)]) + [box((0.20, 0.20, up + 0.1), (-q / 2, -q / 2, h + 0.1), S.bluewood)] + [pole((x * w * 0.36, -w / 2, h - 0.75), (x * w * 0.36, -q / 2, h + 0.02), 0.09, M.bark, sides=L(8, 4, 3)) for x in (-1, 1)]
        o += place(side, (0, 0, 0), 90 * t)
    return o + pyramid_boards(q + 1.0, h + up + 0.12, h + up + roof, seed)


@model("EastEurope/tower@=1")
def tower(): return log_tower(3.0, 4.2, 51)


@model("EastEurope/gate@=1")
def gate():
    """Two towers with a covered bridge between them, gold stags over the passage"""
    o = []
    for s in (1, -1): o += place(log_tower(2.75, 4.0, 53 + s, 1.9, 3.6), (s * 3.45, 0, 0)) + banner(s * 3.45, -1.66, 3.9, 1.05, 2.2)
    o += [box((3.9, 2.3, 0.22), (0, 0, 3.55), M.oak), box((3.5, 0.14, 1.5), (0, -1.16, 3.75), M.pale), box((3.5, 0.14, 1.5), (0, 1.16, 3.75), M.pale), box((3.5, 0.20, 0.20), (0, -1.18, 4.15), S.redwood)] + place(boards(3.0, 2.5, 5.2, 1.3, 0.3, 0.0, 56), (0, 0, 0)) + stag(0, 0, 6.62, 1.3)
    if L.fine: o += slight([box((0.22, 0.06, 0.55), (x, -1.25, 4.5), M.dark) for x in (-1.1, 0, 1.1)]) + [box((1.3, 0.14, 3.0), (s * 1.45, 1.7, 0.02), M.oak, 0.02, turn=s * 82) for s in (1, -1)] + [pole((-1.9, -1.2, 3.42), (1.9, -1.2, 3.42), 0.20, S.redwood, sides=L(12, 6, 3))]
    return o


def log_stage(w, d, h, seed):
    o = []
    if L.fine:
        rnd = random.Random(seed)
        n = max(2, round(h / 0.42))
        for k in range(n):
            for s in (1, -1):
                z = (k + 0.5) * h / n
                for log in (pole((-w / 2 - 0.35, s * d / 2, z), (w / 2 + 0.35, s * d / 2, z), h / n * 0.57, S.logs, sides=L(12, 6, 3)), pole((s * w / 2, -d / 2 - 0.35, z + h / n / 2), (s * w / 2, d / 2 + 0.35, z + h / n / 2), h / n * 0.57, S.logs, sides=L(12, 6, 3))): tone = rnd.uniform(0.82, 1.12); o.append(paint(log, lambda p, q, t=tone: t))
        o.append(box((w - 0.2, d - 0.2, h + 1.5), (0, 0, -1.6), M.dark))
        n = int(w / 0.7)
        for i in range(n): b = box((w / n + 0.02, d - 0.1, 0.16), (((i + 0.5) / n - 0.5) * w, 0, h - 0.06 + 0.035 * (i * 7 % 3)), M.pale); tone = rnd.uniform(0.74, 1.02); o.append(paint(b, lambda p, q, t=tone: t))
    else: o += [box((w, d, h + 3), (0, 0, -3), S.logs), box((w - 0.1, d - 0.1, 0.08), (0, 0, h), M.pale)]
    return o


def wooden_temple(w, depth, h, count, along, r, rise, seed):
    """The Greek way in wood: trunks turned to columns, red below and white above, a limed hall behind them, a blue field in the pediment with a gold stag"""
    o = place(shell(w * 0.60, depth * 0.66, h, S.lime, [hole(0, 0.02, 1.3, h * 0.70, "door")], (), (), (), band=(0.9, S.red), trim=S.redwood, foot=False, seed=seed, top=False), (0, depth * 0.04, 0))
    x, y = w / 2 - r * 1.5, depth / 2 - r * 1.5
    spots = line((-x, -y), (x, -y), count if L.fine else 4) + ([p for s in (1, -1) for p in line((s * x, -y), (s * x, y), along)[1:-1]] + line((-x, y), (x, y), count) if L.fine else [(-x, y), (x, y)])
    o += posts(spots, h, r, S.whitewood, 0, "doric", L(28, 7, 4))
    if L.fine: o += slight([lathe([(r * 1.10, 0), (r * 1.06, h * 0.34), (r * 0.99, h * 0.36)], S.redwood, L(28, 7, 4), "foot", (px, py, 0)) for px, py in spots])
    o += [box((w + 0.05, depth + 0.05, 0.30), (0, 0, h), S.redwood), box((w + 0.16, depth + 0.16, 0.34), (0, 0, h + 0.30), S.whitewood), box((w + 0.40, depth + 0.40, 0.14), (0, 0, h + 0.64), S.redwood)]
    if L.fine:
        n = count * 2 + 1
        o += slight([box((0.24, 0.10, 0.30), (((i / (n - 1)) - 0.5) * (w - 0.1), -depth / 2 - 0.10, h + 0.32), S.bluewood) for i in range(n)] + [box((0.10, 0.24, 0.30), (s * (w / 2 + 0.10), ((i / 8) - 0.5) * (depth - 0.1), h + 0.32), S.bluewood) for i in range(9) for s in (1, -1)])
    o += place(boards(depth, w, h + 0.72, rise, 0.36, 0.24, seed + 1), (0, 0, 0), 90)
    for s in (1, -1): o.append(face([(-s * w / 2, s * (depth / 2 + 0.02), h + 0.78), (s * w / 2, s * (depth / 2 + 0.02), h + 0.78), (0, s * (depth / 2 + 0.02), h + 0.72 + rise * 0.97)][::-1], S.blue))
    return o + stag(0.05, -depth / 2 - 0.06, h + 0.84, rise * 0.72) + [q for s in (1, -1) for q in figure(s * (w / 2 + 0.25), -depth / 2 - 0.2, h + 0.6, 0.7, S.gold)]


@model("EastEurope/temple@=1")
def temple():
    """Shrine of Gelonus: three steps of squared trunks, columns all round, an altar, statues of wood"""
    o, w, d = [], 7.0, 8.2
    for i in range(3): o.append(paint(box((w + 2.2 - 0.66 * i, d + 2.2 - 0.66 * i, 0.30 + (1 if i == 0 else 0)), (0, 0.9, 0.28 * i - (1 if i == 0 else 0)), M.silver, 0.04), lambda p, n: 1 + 0.10 * speckle(p, 0.9, 61)))
    o += place(wooden_temple(w, d, 3.3, 5, 5, 0.24, 1.9, 62), (0, 0.9, 0.86))
    for s in (1, -1): o += statue(s * 2.5, -5.0, 0, 1.6, M.pale, 0.55, S.logs)
    return o + [box((1.5, 0.95, 0.95), (0, -5.6, 0), S.logs, 0.05), box((1.7, 1.1, 0.14), (0, -5.6, 0.92), S.redwood, 0.03), lathe([(0.26, 1.06), (0.20, 1.2), (0, 1.6)], M.fire, L(14, 6, 4), "fire", (0, -5.6, 0))] + person(-1.3, -5.9, 60, M.linen) + person(1.2, -6.1, 300, S.red)


@model("EastEurope/palace@=1")
def palace():
    """Seat of a Gelonian prince: on a stage of trunks a hall of two floors behind a painted porch with a pediment, a tower under a tent of shingles, kitchens, wagons of felt, gold stags on poles, warriors of stone"""
    w, d, lift = 22.4, 18.4, 1.7
    o = log_stage(w, d, lift, 61) + flight(4.6, lift, 6, -d / 2 - 0.2, 0.42, M.oak)
    hw, hd, low, high = 11.0, 5.2, 2.5, 2.2
    b = log_box(hw, hd, low, 0.21, 71, 0.36) + [box((hw + 0.8, hd + 0.8, 0.22), (0, 0, low - 0.02), M.oak)] + shell(hw + 0.7, hd + 0.7, high, S.lime, windows(hw, 8, 0.75, (0.65, 0.85)), windows(hw, 6, 0.75, (0.6, 0.8)), windows(hd, 2, 0.75, (0.6, 0.8)), windows(hd, 2, 0.75, (0.6, 0.8)), trim=S.bluewood, z=low, foot=False, seed=72, top=False, shutters=S.bluewood)
    if L.fine: b += [box((0.22, 0.20, high), (x, s * (hd / 2 + 0.36), low), S.bluewood) for x in (-5.85, -2.9, 2.9, 5.85) for s in (1, -1)] + [box((hw + 0.9, 0.18, 0.24), (0, s * (hd / 2 + 0.36), low + high - 0.24), S.redwood) for s in (1, -1)]
    b += gable(hw + 0.7, hd + 0.7, low + high, 3.6, 1) + boards(hw + 0.7, hd + 0.7, low + high, 3.7, 0.6, 0.6, 73)
    for x in (-3.9, 3.9): b += doorway(-hd / 2 - 0.15, 1.1, 1.7, x=x, frame=S.bluewood)
    b += stag(-6.2, 0, low + high + 3.75, 1.5) + stag(6.2, 0, low + high + 3.75, 1.5, 180)
    # Porch: four columns of two floors, the pediment towards the yard
    pw, out, ph = 5.4, 2.7, 4.5
    p = [box((pw + 0.5, out + 0.3, 0.34), (0, 0, 0), M.silver, 0.04)] + posts(line((-pw / 2 + 0.3, -out / 2 + 0.3), (pw / 2 - 0.3, -out / 2 + 0.3), 4), ph - 0.3, 0.27, S.whitewood, 0.3, "doric", L(28, 8, 4)) + [box((pw + 0.1, out + 0.2, 0.34), (0, 0.1, ph), S.redwood), box((pw + 0.3, out + 0.3, 0.30), (0, 0.1, ph + 0.34), S.whitewood)]
    if L.fine: p += slight([lathe([(0.30, 0.3), (0.29, 1.6), (0.27, 1.66)], S.redwood, L(28, 8, 4), "foot", (x, -out / 2 + 0.3, 0)) for x, _ in line((-pw / 2 + 0.3, 0), (pw / 2 - 0.3, 0), 4)])
    p += place(boards(out + 2.4, pw, ph + 0.64, 1.9, 0.35, 0.25, 75), (0, 1.3, 0), 90) + [face([(-pw / 2, -out / 2 - 0.02, ph + 0.68), (pw / 2, -out / 2 - 0.02, ph + 0.68), (0, -out / 2 - 0.02, ph + 2.48)], S.blue)] + stag(0.05, -out / 2 - 0.10, ph + 0.76, 1.35) + [box((1.5, 0.10, 2.5), (0, out / 2 + 0.02, 0.3), M.dark)]
    b += place(p, (0, -hd / 2 - out / 2 - 0.05, 0))
    t = place(b, (-2.6, 4.5, 0))
    k = log_tower(4.0, 7.0, 77, 2.3, 6.6) + banner(0, -2.15, 6.6, 1.5, 3.4) + doorway(-2.15, 1.1, 1.7, frame=S.bluewood)
    for q in (-1.0, 1.0): k += frame_window(q, -2.22, 2.9)
    t += place(k, (7.6, 4.3, 0))
    with Plain(): t += place(house_of_logs(4.6, 2.7, 81, True, "boards", (-0.9,), (), 1.8, 1.5), (-9.0, -2.4, 0), 90) + place(house_of_logs(4.2, 2.6, 83, False, "thatch", (0.0,), (), 1.8), (9.2, -2.8, 0), -90)
    t += wagon(5.6, -4.3, 60, 85) + wagon(-5.9, -5.0, 118, 86) + cauldron(0.6, -3.6, 1.5) + top_of_pole(-2.5, -6.8, 4.6, 1) + top_of_pole(2.5, -6.8, 4.6, 2, 180) + stone_man(-4.3, -7.6, 2.1, 87) + stone_man(4.3, -7.6, 2.1, 88)
    for s in (1, -1): t += place(standard(0, 0, 8.2, 1.25, 2.9), (s * 6.4, -7.9, 0))
    for x, y, a, m in ((-1.2, -4.6, 60, M.wool), (1.9, -4.7, 250, S.blue), (3.4, -2.3, 140, M.linen), (-0.4, -7.2, 20, S.red)): t += person(x, y, a, m)
    return o + place(t, (0, 0, lift))


@model("EastEurope/market@=1")
def market():
    """Fair at the edge of the steppe: a hall of trunks open to the front, stalls, wine jars of the Greeks, hides, a wagon"""
    o = yard_of(5.4, 0.82, 91)
    w, d = 7.0, 2.4
    hall = [box((w + 0.3, d + 0.3, 1.25), (0, 0, -1.0), M.silver, 0.04)]
    hall += posts(line((-w / 2 + 0.2, -d / 2 + 0.15), (w / 2 - 0.2, -d / 2 + 0.15), 6 if L.fine else 3), 2.05, 0.14, S.whitewood, 0.25, "doric", L(20, 6, 4)) + [box((w, 0.14, 2.05), (0, d / 2 - 0.2, 0.25), M.dark), box((w + 0.1, 0.24, 0.24), (0, -d / 2 + 0.15, 2.3), S.redwood)] + [box((0.16, d, 2.05), (s * w / 2, 0, 0.25), S.logs) for s in (1, -1)]
    hall += gable(w, d, 2.5, 1.5, 1) + boards(w, d, 2.5, 1.55, 0.45, 0.4, 93)
    if L.fine: hall += [j for i in range(7) for j in jar(-2.7 + i * 0.9, 0.15, 0.85, 0.25, (M.clay, S.cream)[i % 2])]
    o += place(hall, (0, 2.6, 0))
    for i, (x, y) in enumerate(((-3.3, -0.5), (-0.9, -0.8), (1.5, -0.6), (-1.9, -2.7), (0.7, -2.9))):
        o += awning(x, y, 0.08, 1.8, 1.3, 1.65, (S.felt, M.cloth, S.blue, M.cloth2, S.red)[i])
        if L.fine: o += [box((1.3, 0.5, 0.5), (x, y, 0.08), M.oak)] + [q for j in range(2) for q in basket(x - 0.3 + 0.6 * j, y, 0.20, 0.58, (M.grain, S.red, M.linen)[(i + j) % 3])]
    return o + wagon(3.9, -1.5, 75, 94) + rack(-3.9, -2.2, 60, 1.5, 1.3, M.wool) + person(-1.9, -1.6, 30, M.wool) + person(2.4, -2.2, 200, S.blue) + person(0.3, -1.7, 100, S.red)


@model("works/EastEurope/post@=1")
def post():
    with Plain(): return market()


@model("EastEurope/library@=1")
def library():
    """Colonnade of the Greeks who settled in the wooden city: a hall of logs behind painted posts, a teacher under it, a bronze Dionysus in the court"""
    w, d = 7.0, 3.0
    o = [box((w + 0.9, d + 2.5, 1.3), (0, -0.3, -1.0), M.silver, 0.05)]
    h = log_box(w, d, 2.3, 0.18, 101, 0.28, z=0.3) + doorway(-d / 2 - 0.12, 1.15, 1.75, z=0.3, frame=S.bluewood) + gable(w, d + 0.1, 2.6, 1.9, 1) + boards(w, d, 2.6, 1.9, 0.45, 0.45, 102)
    for x in (-2.2, 2.2): h += frame_window(x, -d / 2 - 0.19, 1.2, 0.7, 0.7)
    h += posts(line((-w / 2 + 0.1, -d / 2 - 1.45), (w / 2 - 0.1, -d / 2 - 1.45), 6 if L.fine else 3), 1.95, 0.14, S.whitewood, 0.3, "doric", L(20, 7, 4)) + [box((w + 0.2, 0.24, 0.26), (0, -d / 2 - 1.45, 2.25), S.redwood)]
    roof = slope((-w / 2 - 0.3, -d / 2 - 1.85, 2.40), (w / 2 + 0.3, -d / 2 - 1.85, 2.40), (w / 2 + 0.3, -d / 2 - 0.02, 3.02), (-w / 2 - 0.3, -d / 2 - 0.02, 3.02), S.splitwood, 103, step=0)
    o += place(h + roof, (0, 0.5, 0)) + statue(2.9, -3.4, 0, 1.6, M.bronze, 0.6, M.rock) + small_tree(-4.3, -2.5, 3.1, seed=104)
    return o + person(-0.9, -3.1, 20, M.linen) + person(0.2, -3.3, 300, S.blue) + person(-1.5, -3.9, 30, S.red)


@model("EastEurope/granary@=1")
def granary():
    """Stores of trunks on posts, out of reach of mice, pits sealed with clay beside them"""
    o = []
    for i, (x, y, a) in enumerate(((-2.3, 0.9, 5), (1.3, 1.1, -4), (-0.5, -2.0, 3))):
        s = log_box(2.3, 1.9, 1.45, 0.16, 111 + i, 0.22, z=0.75) + gable(2.3, 2.0, 2.2, 1.25, i) + boards(2.3, 1.9, 2.2, 1.3, 0.42, 0.34, 114 + i)
        s += [pole((p * 0.95, q * 0.75, -0.5), (p * 0.95, q * 0.75, 0.78), 0.15, M.bark, sides=L(10, 5, 3)) for p in (1, -1) for q in (1, -1)] + ([box((0.62, 0.08, 0.95), (0, -1.14, 0.95), M.dark), box((0.9, 0.12, 0.13), (0, -1.18, 1.9), S.bluewood), pole((0.15, -2.0, 0), (0.1, -1.15, 0.95), 0.07, M.pale, sides=L(8, 4, 3))] if L.fine else [])
        o += place(s, (x, y, 0), a)
    return o + [lathe([(0.55, -0.1), (0.45, 0.12), (0, 0.22)], M.clay, L(18, 8, 5), "lid", (p, q, 0)) for p, q in ((2.3, -1.6), (3.2, -0.9))] + basket(1.5, -2.6, 0.32) + basket(1.0, -2.95, 0.28) + person(2.2, -2.7, 60, M.wool)


@model("works/EastEurope/barn@=1")
def farm():
    return yard_of(4.6, 0.86, 120) + place(house_of_logs(5.0, 2.8, 121, False, "thatch", (-0.8,), (1.1,), 1.8), (-0.6, 1.7, 0), 3) + place(store(0, 0, 0, 122, 2.0, 1.8, 0.8), (3.0, -0.4, 0), -12) + stack(-3.1, -1.1, 0.85, 1.9, 123) + stack(-1.7, -1.9, 0.7, 1.5, 124) + palings([(0.3, -3.1), (2.0, -3.0), (3.5, -2.2)], 1.0, 125) + person(0.5, -1.6, 200, M.wool)


@model("works/EastEurope/byre@=1")
def stable():
    return yard_of(4.3, 0.78, 130) + place(house_of_logs(5.6, 2.5, 131, False, "thatch", (-1.7, 0.0, 1.7), (), 1.7), (0, 1.2, 0)) + yards.beast("ox", -0.3, -1.4, 75) + yards.beast("ox", 1.9, -1.3, 105) + stack(-3.0, -1.3, 0.65, 1.4, 6) + palings([(-2.5, -2.6), (-0.9, -2.9), (0.9, -2.9)], 1.0, 132) + person(3.0, -1.2, 200, M.wool)


@model("works/EastEurope/fort@=1")
def fort():
    """Ring of trunks and earth with a breastwork of boards, a gate tower, houses of riders and a wagon around the cauldron"""
    r, h = 6.9, 2.3
    o = yard_of(r + 0.5, 1.0, 140)
    corners = [(math.cos(math.radians(290 + 320 * i / 8)) * r, math.sin(math.radians(290 + 320 * i / 8)) * r) for i in range(9)]
    for i, (a, b) in enumerate(zip(corners, corners[1:])):
        long = math.hypot(b[0] - a[0], b[1] - a[1]); turn = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        seg = [box((long + 0.3, 1.2, h + 1.0), (0, 0.1, -1.0), S.logs), box((long + 0.3, 0.14, 1.15), (0, -0.62, h), M.pale)]; seg[0]["turned"] = 1
        if L.fine: seg += [pole((-long / 2 - 0.25, -0.52, (k + 0.5) * h / 4), (long / 2 + 0.25, -0.52, (k + 0.5) * h / 4), h / 8 * 1.12, S.logs, sides=L(12, 4, 3), cap=False) for k in range(4)] + [box((long + 0.3, 0.18, 0.16), (0, -0.64, h + 0.45), S.redwood)]
        o += place(seg + bank(long + 0.4, 2.0, h * 0.72, 1.1, 150 + i), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), turn)
    t = [pole((a * 1.75, b * 0.9, -0.5), (a * 1.75, b * 0.9, 3.1), 0.20, M.bark, sides=L(12, 5, 3)) for a in (1, -1) for b in (1, -1)] + [box((4.3, 2.4, 0.2), (0, 0, 3.0), M.oak)] + [box((4.2, 0.12, 1.5), (0, s * 1.14, 3.2), M.pale) for s in (1, -1)] + [box((0.12, 2.3, 1.5), (s * 2.06, 0, 3.2), M.pale) for s in (1, -1)] + [box((4.26, 0.18, 0.18), (0, -1.15, 3.65), S.redwood)] + boards(4.2, 2.4, 4.7, 1.5, 0.3, 0.25, 160) + gable(4.2, 2.3, 4.7, 1.45, 2)
    o += place(t, (0, -6.7, 0)) + banner(0, -7.94, 4.3, 1.0, 1.3)
    o += place(house_of_logs(5.2, 2.7, 161, False, "thatch", (-0.9,), (), 1.8), (0.2, 3.7, 0), 4) + place(house_of_logs(3.2, 2.4, 163, False, "boards", (0.0,), (), 1.7), (-4.1, 0.4, 0), 78) + wagon(3.9, -0.3, 80, 164)
    return o + cauldron(0, -1.2, 1.2) + top_of_pole(1.9, -2.5, 4.0, 165) + person(-0.9, -4.7, 20, S.red) + person(0.9, -4.7, 340, M.wool) + person(-1.1, -0.4, 200, M.linen)


if __name__ == "__main__":
    import family
    family.main("gelon", MODELS)

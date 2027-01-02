"""Oceania: houses open on posts under great oval roofs of pandanus, on platforms of stone; meeting grounds with upright slabs and carved figures, canoes of two hulls, towers of poles under white cloth. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
import random
from craft import L, box, carve, face, from_bmesh, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle, within
from timber import *
from masonry import *
from storeys import *
import masonry

MODELS = {}
masonry.EXTRA.update({"lava": ("rubble", (0.50, 0.48, 0.47), PLAIN), "coral": ("plaster", (1.06, 1.02, 0.92), PLAIN), "pandanus": ("thatch", (1.02, 0.92, 0.70), PLAIN), "redcarving": ("planks", (0.70, 0.26, 0.18), PLAIN), "tapa": ("cloth", (1.05, 0.98, 0.84), PLAIN), "tuffgrey": ("rock", (0.80, 0.74, 0.66), PLAIN)})


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = out_on_the_land(name, make)
        return make
    return register


def paepae(w, d, h=0.5, seed=1, oval=True, z=0.0, top=None):
    """Platform of lava stones, its top of small coral"""
    top = top or S.coral
    if oval:
        r = w / 2
        o = [lumps(lathe([(r * 1.03, -0.7), (r * 1.02, 0), (r, h), (r * 0.94, h + 0.03)], S.lava, L(52, 18, 10), "paepae", (0, 0, z), oval=d / w, smooth=False), 0.05, 0.4, seed), lathe([(r * 0.95, h + 0.02), (0, h + 0.05)], top, L(44, 18, 10), "gravel", (0, 0, z), oval=d / w)]
    else: o = [lumps(box((w, d, h + 0.8), (0, 0, z - 0.8), S.lava, 0.08, taper=0.97), 0.05, 0.4, seed), box((w * 0.93, d * 0.93, 0.05), (0, 0, z + h), top)]
    return o


def fale(w, d, h=1.85, rise=2.3, z=0.0, seed=1, ends=True, blinds=True, count=None, ridge=None, combs=True):
    """Posts around an oval, no walls, a roof as high again as they are, its ends round; mats that can be let down between the posts"""
    o = []
    n = count or L(18, 12 if not Plain.on else 9, 5)
    ring = []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        ring.append((math.copysign(abs(math.cos(a)) ** 0.75, math.cos(a)) * w / 2 * 0.94, math.copysign(abs(math.sin(a)) ** 0.75, math.sin(a)) * d / 2 * 0.94))
    o += [pole((x, y, z - 0.3), (x, y, z + h), 0.095, M.oak, sides=L(10, 5, 3), cap=False) for x, y in ring]
    if L.fine:
        o += slight([pole((*a, z + h - 0.03), (*b, z + h - 0.03), 0.07, M.oak, sides=L(8, 4, 3), cap=False) for a, b in zip(ring, ring[1:] + ring[:1])])
        if blinds:
            for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
                if (a[1] + b[1]) / 2 > d * 0.10 and i % 2 == 0 or (i * 7 + seed) % 5 == 0:
                    low = z + (0.1 if (i + seed) % 3 else h * 0.55)
                    o.append(face([(*a, low), (*b, low), (*b, z + h - 0.05), (*a, z + h - 0.05)], S.palmmat))
        o.append(lathe([(w / 2 * 0.90, z + 0.03), (0, z + 0.05)], S.palmmat, L(36, 14, 8), "mats", oval=d / w))
    else: o.append(box((w * 0.7, d * 0.6, h), (0, 0, z), M.dark))
    ridge = ridge if ridge is not None else w * 0.42
    o += place(thatch(w * 1.20, d * 1.28, h - 0.12, h + rise, ridge=ridge, power=2.3, courses=2 if not Plain.on else 1, thick=0.30, seed=seed, sooty=False, belly=0.30, material=S.pandanus, moss=0.15), (0, 0, z))
    if L.fine and combs: o += slight([box((ridge + 0.5, 0.30, 0.16), (0, 0, z + h + rise - 0.02), M.oak, 0.04)] + [box((0.16, 0.95, 0.12), (((i + 0.5) / 4 - 0.5) * ridge, 0, z + h + rise + 0.10), M.pale) for i in range(4)])
    return o


def hale(w, d, seed=1, h=1.2, rise=2.1, z=0.0, door=0.0):
    """Hawaiian house: thatch on walls and roof alike"""
    o = [paint(box((w, d, h + 0.3), (0, 0, z - 0.3), M.straw, taper=0.96), dirty(h, seed, 0.4, 0.3)), box((0.9, 0.12, h - 0.12), (door, -d / 2 - 0.02, z), M.dark)] + ([box((0.12, 0.16, h - 0.1), (door + s * 0.5, -d / 2 - 0.05, z), M.oak) for s in (1, -1)] if L.fine else [])
    o += [face([(s * w / 2 * 0.98, -s * d / 2 * 0.98, z + h - 0.02), (s * w / 2 * 0.98, s * d / 2 * 0.98, z + h - 0.02), (s * w / 2 * 0.98, 0, z + h + rise * 0.96)], M.straw) for s in (1, -1)]
    return o + place(gable_thatch(w, d * 1.22, h - 0.1, h + rise, seed, 0.28, 1 if Plain.on else 2, 0.15, over=0.16, material=S.pandanus), (0, 0, z))


def tiki(x, y, h=2.0, z=0.0, turn=0.0, material=None, seed=1):
    """Carved figure: great head, hands on its belly, bent knees"""
    m = material or S.redcarving
    r = h * 0.15
    o = [lathe([(r * 0.9, -0.3), (r * 0.95, h * 0.10), (r * 0.75, h * 0.24), (r * 1.15, h * 0.34), (r * 1.10, h * 0.50), (r * 0.70, h * 0.57), (r * 1.20, h * 0.66), (r * 1.25, h * 0.84), (r * 0.85, h * 0.96), (0, h)], m, L(20, 8, 4), "tiki")]
    if L.fine: o += slight([move(lathe([(r * 0.34, 0), (r * 0.16, 0.04), (0, 0.03)], M.linen, L(12, 6, 4), "eye"), (s * r * 0.48, -r * 1.14, h * 0.77), tilt=(90, 0)) for s in (1, -1)] + [box((r * 1.3, r * 0.3, h * 0.045), (0, -r * 1.22, h * 0.655), M.dark)] + [pole((s * r * 1.12, 0, h * 0.50), (s * r * 0.45, -r * 1.05, h * 0.38), r * 0.22, m, sides=L(8, 4, 3)) for s in (1, -1)])
    return place(o, (x, y, z), turn)


def coco(x, y, h=6.0, seed=1, z=0.0): return palm(x, y, h, seed, z)


def double_canoe(x, y, turn=0.0, long=7.0, sail=True):
    """Two hulls, a deck and a hut between them, a claw of matting for a sail"""
    n, m, o = L(18, 8, 4), L(8, 4, 2), []
    for s in (1, -1):
        hull = grid([[Vector(((i / n - 0.5) * long, s * 0.95 + math.cos(math.pi * k / m) * 0.34 * math.sin(math.pi * min(0.97, max(0.03, i / n))) ** 0.4, 0.66 + 0.55 * abs(i / n - 0.5) ** 2.2 * 4 - 0.58 * math.sin(math.pi * k / m) * math.sin(math.pi * min(0.96, max(0.04, i / n))) ** 0.5)) for k in range(m + 1)] for i in range(n + 1)], M.oak, "hull")
        o.append(hull)
    o += [box((long * 0.5, 1.7, 0.10), (0, 0, 0.72), M.pale)] + ([pole((q * long * 0.3, -1.25, 0.70), (q * long * 0.3, 1.25, 0.70), 0.07, M.bark, sides=L(8, 4, 3)) for q in (-1, 0, 1)] if L.fine else [])
    o += gable_thatch(1.3, 1.5, 0.85, 1.75, 5, 0.16, 1, over=0.1, material=S.pandanus)
    if sail:
        o.append(pole((long * 0.16, 0, 0.7), (long * 0.16, 0, 4.4), 0.07, M.oak, sides=L(8, 4, 3)))
        rows = [[Vector((long * 0.16 + q * (0.15 + 1.9 * t ** 0.8) + 0.25 * t, 0.16 * math.sin(math.pi * t), 0.95 + 4.2 * t + (0.55 * t * abs(q) ** 2))) for q in (-1, -0.5, 0, 0.5, 1)] for t in L((0, 0.25, 0.5, 0.75, 1), (0, 0.5, 1), (0, 1))]
        sheet = grid(rows, S.palmmat, "sail")
        if L.fine: modify(sheet, "SOLIDIFY", thickness=0.03, offset=0); settle(sheet)
        o.append(sheet)
    return place(o, (x, y, 0), turn)


def small_canoe(x, y, turn=0.0, long=3.6):
    n, m = L(14, 7, 4), L(8, 4, 2)
    o = [grid([[Vector(((i / n - 0.5) * long, math.cos(math.pi * k / m) * 0.26 * math.sin(math.pi * min(0.97, max(0.03, i / n))) ** 0.4, 0.52 + 0.9 * abs(i / n - 0.5) ** 2.4 - 0.42 * math.sin(math.pi * k / m) * math.sin(math.pi * min(0.96, max(0.04, i / n))) ** 0.5)) for k in range(m + 1)] for i in range(n + 1)], M.oak, "canoe")]
    if L.fine: o += [pole((-long * 0.34, 0.95, 0.12), (long * 0.34, 0.95, 0.12), 0.07, M.pale, sides=L(8, 4, 3))] + [pole((q * long * 0.2, 0, 0.55), (q * long * 0.2, 0.95, 0.16), 0.035, M.bark, sides=3) for q in (1, -1)]
    return place(o, (x, y, 0), turn)


def pig(x, y, turn=0.0):
    import yards
    return yards.beast("pig", x, y, turn) if L.fine else []


@model("Oceania/cottage")
def cottage(): return hale(3.6, 2.7, 3, 1.05, 1.9) + [lumps(box((4.1, 3.2, 0.75), (0, 0, -0.68), S.lava, 0.08), 0.04, 0.4, 4)] + basket(-2.0, -1.9, 0.32, 0, S.green) + jar(2.1, -1.6, 0.45, 0, M.bark)


@model("Oceania/house")
def house(): return paepae(5.5, 4.3, 0.42, 7) + fale(4.5, 3.3, 1.7, 2.1, 0.44, 8) + basket(2.6, -1.9, 0.32, 0, S.green) + small_canoe(-2.6, -2.1, 24, 3.0)


@model("Oceania/villa")
def villa(): return place(paepae(5.4, 4.6, 0.55, 11, False) + fale(4.5, 3.4, 1.75, 2.3, 0.58, 12), (-0.8, 0.4, 0)) + place(hale(2.1, 1.8, 13, 0.8, 1.35), (3.0, 0.5, 0), 18) + coco(3.2, -1.7, 5.2, 14) + rack(1.9, -2.3, 8, 1.5, 1.3, S.tapa)


@model("Oceania/row")
def row():
    """Canoe house with its front open, two houses beside it, nets drying"""
    o = place(hale(2.9, 2.6, 21, 1.05, 1.75), (-3.2, 0.5, 0), 6) + place(hale(2.8, 2.5, 22, 1.05, 1.7), (3.2, 0.4, 0), -8)
    o += [pole((a * 1.05, b * 1.9, -0.3), (a * 1.05, b * 1.9, 1.5), 0.10, M.oak, sides=L(10, 5, 3)) for a in (1, -1) for b in ((1, 0, -1) if L.fine else (1, -1))] + place(gable_thatch(4.4, 3.0, 1.35, 3.4, 23, 0.26, 2, 0.1, over=0.3, material=S.pandanus), (0, 0.1, 0), 90) + place(small_canoe(0, 0, 90, 4.2), (0, -0.8, 0))
    return o + rack(-1.7, -2.1, 4, 1.7, 1.5, S.palmmat) + person(1.5, -2.2, 300, S.tapa) + person(-2.9, -2.2, 30, S.red) + basket(2.4, -1.9, 0.3, 0, S.green)


@model("Oceania/courtyard")
def courtyard():
    """House of a chief with his cook house and guest house around a lawn of coral, breadfruit and palms"""
    o = paepae(9.6, 8.0, 0.16, 31) + place(paepae(5.4, 4.0, 0.4, 32) + fale(4.6, 3.2, 1.75, 2.25, 0.42, 33), (-0.3, 1.9, 0.14)) + place(hale(2.6, 2.1, 34, 0.95, 1.55), (-3.3, -0.7, 0.16), 62) + place(fale(2.7, 2.2, 1.45, 1.5, 0, 35, ridge=0.5, combs=False), (3.1, -0.7, 0.16))
    return o + coco(3.9, 1.9, 5.8, 36) + coco(-4.0, 1.6, 5.0, 37) + tiki(-1.1, -3.1, 1.7, 0.1) + tiki(1.1, -3.1, 1.7, 0.1) + hearth(0.6, -1.3, 0.5) + pig(-1.3, -1.6, 70) + person(0.4, -2.4, 30, S.tapa) + person(2.0, -2.3, 300, S.red)


@model("Oceania/tenement")
def tenement():
    """Long house of the whole family"""
    return paepae(8.8, 5.0, 0.5, 41, False) + fale(7.6, 3.9, 1.9, 2.7, 0.52, 42, count=L(24, 16, 6)) + [box((1.7, 0.5, 0.26), (0, -2.75, 0), S.lava, 0.05)] + person(-1.1, -3.1, 20, S.tapa) + person(1.4, -3.2, 330, S.red) + basket(3.4, -3.0, 0.34, 0, S.green) + coco(-4.9, -1.3, 5.4, 43)


W = 10.81


@model("Oceania/wall@0", "Oceania/wall@=1")
def wall():
    """Fighting terrace of a pa: a bank faced with lava, tall posts with carved heads between thinner stakes, rails lashed across"""
    o = [paint(box((W, 1.9, 2.5), (0, 0.15, -1.0), S.lava, taper=1.0), dirty(1.5, 51, 0.5, 0.2)), box((W, 1.7, 0.10), (0, 0.3, 1.5), M.earth)] + bank(W, 1.8, 0.7, -0.95, 52)
    if L.fine:
        rnd = random.Random(53)
        n = L(46, 26, 0)
        for i in range(n):
            x = ((i + 0.5) / n - 0.5) * W
            if i % 5 == 2:
                o += [pole((x, -0.55, 0.6), (x, -0.55, 4.3), 0.17, S.redcarving, sides=L(12, 5, 3)), lathe([(0.15, 4.25), (0.28, 4.42), (0.29, 4.72), (0.16, 4.92), (0, 5.0)], S.redcarving, L(16, 7, 4), "head", (x, -0.55, 0))] + slight([box((0.30, 0.05, 0.07), (x, -0.83, 4.55), M.linen)])
            else: s = pole((x, -0.5, 0.8), (x + rnd.uniform(-0.05, 0.05), -0.5, 3.6 + rnd.uniform(-0.25, 0.3)), 0.13, M.oak, 0.08, sides=L(10, 4, 3)); tone = rnd.uniform(0.76, 1.14); o.append(paint(s, lambda p, q, t=tone: t))
        o += [pole((-W / 2, -0.66, z), (W / 2, -0.66, z), 0.065, M.bark, sides=L(8, 4, 3), cap=False) for z in (2.0, 3.1)]
    else: o.append(box((W, 0.16, 2.6), (0, -0.5, 1.2), M.oak))
    return within(o, W / 2)


def stand(w, h, seed):
    """Fighting stage on four trunks, its platform behind mats, carved heads on the posts"""
    o = [pole((a * w * 0.52, b * w * 0.52, -0.5), (a * w * 0.44, b * w * 0.44, h + 1.0), 0.19, M.oak, 0.15, sides=L(12, 5, 3)) for a in (1, -1) for b in (1, -1)]
    o += [lumps(box((w + 0.6, w + 0.6, 1.9), (0, 0, -0.7), S.lava, 0.08, taper=0.9), 0.05, 0.4, seed), box((w + 0.5, w + 0.5, 0.15), (0, 0, h), M.pale)]
    for t in range(4):
        o += place([box((w + 0.45, 0.07, 0.95), (0, -w / 2 - 0.2, h + 0.12), S.palmmat)] + ([pole((-w / 2 - 0.2, -w / 2 - 0.25, h + 1.05), (w / 2 + 0.2, -w / 2 - 0.25, h + 1.05), 0.06, S.redcarving, sides=L(8, 4, 3)), pole((-w * 0.5, -w * 0.5, 1.2), (w * 0.44, -w * 0.45, h - 0.2), 0.07, M.bark, sides=L(8, 4, 3)), lathe([(0.15, h + 1.0), (0.27, h + 1.16), (0.27, h + 1.45), (0.15, h + 1.62), (0, h + 1.7)], S.redcarving, L(16, 7, 4), "head", (-w * 0.44, -w * 0.44, 0))] if L.fine else []), (0, 0, 0), 90 * t)
    return o + place(thatch(w * 1.15, w * 1.15, h + 1.9, h + 3.3, courses=1, thick=0.2, seed=seed, sooty=False, belly=0.1, material=S.pandanus), (0, 0, 0)) + [pole((a * w * 0.30, b * w * 0.30, h), (a * w * 0.30, b * w * 0.30, h + 2.2), 0.08, M.bark, sides=L(8, 4, 3)) for a in (1, -1) for b in (1, -1)]


@model("Oceania/tower@0", "Oceania/tower@=1")
def tower(): return stand(2.5, 3.9, 55)


@model("Oceania/gate@0", "Oceania/gate@=1")
def gate():
    """Way in under a carved lintel with a great face, two stages beside it"""
    o = []
    for s in (1, -1): o += place(stand(2.4, 3.7, 57 + s), (s * 3.45, 0, 0)) + banner(s * 3.45, -1.58, 3.6, 0.95, 1.8) + tiki(s * 2.0, -1.2, 2.6, 0, 0, S.redcarving)
    o += [box((0.36, 0.5, 4.0), (s * 1.72, -0.3, -0.3), S.redcarving, 0.05) for s in (1, -1)] + [box((4.3, 0.55, 0.55), (0, -0.3, 3.55), S.redcarving, 0.05)]
    face_ = [lathe([(0.0, 4.0), (0.62, 4.15), (0.74, 4.7), (0.5, 5.25), (0, 5.45)], S.redcarving, L(24, 9, 5), "face", (0, -0.3, 0), oval=0.55)]
    if L.fine: face_ += slight([move(lathe([(0.20, 0), (0.10, 0.06), (0, 0.05)], M.linen, L(14, 7, 4), "eye"), (s * 0.28, -0.68, 4.85), tilt=(90, 0)) for s in (1, -1)] + [box((0.62, 0.10, 0.16), (0, -0.70, 4.38), M.linen)] + [box((0.24, 0.08, 0.24), ((i - 2.5) * 0.66, -0.58, 3.68), M.linen, turn=0) for i in range(6)])
    return o + face_


def moai(x, y, h=3.2, z=0.0, hat=False, turn=0.0, seed=1):
    o = [lumps(box((h * 0.30, h * 0.20, h * 0.58), (0, 0, 0), S.tuffgrey, 0.08, taper=0.86), 0.03, 0.5, seed), lumps(box((h * 0.235, h * 0.22, h * 0.42), (0, -0.02, h * 0.56), S.tuffgrey, 0.07, taper=0.90), 0.02, 0.4, seed)]
    if L.fine: o += [box((h * 0.05, h * 0.07, h * 0.15), (0, -h * 0.13, h * 0.68), S.tuffgrey, 0.02, taper=0.6), box((h * 0.22, h * 0.05, h * 0.05), (0, -h * 0.115, h * 0.83), S.tuffgrey, 0.02)] + slight([box((h * 0.06, 0.03, h * 0.035), (s * h * 0.058, -h * 0.115, h * 0.79), M.linen) for s in (1, -1)])
    if hat: o.append(lathe([(h * 0.13, h * 0.98), (h * 0.135, h * 1.10), (h * 0.07, h * 1.12), (h * 0.07, h * 1.17), (0, h * 1.17)], S.red, L(20, 9, 5), "hat"))
    return place(o, (x, y, z), turn)


def oracle_tower(x, y, z=0.0, h=6.2):
    """Frame of poles under white bark cloth, where the god spoke"""
    w = 1.3
    o = [pole((a * w, b * w, z - 0.2), (a * w * 0.42, b * w * 0.42, z + h), 0.09, M.oak, 0.06, sides=L(8, 4, 3)) for a in (1, -1) for b in (1, -1)]
    k = lambda t: w * (1 - 0.58 * t)
    levels_ = L((0.18, 0.40, 0.62, 0.84), (0.25, 0.55, 0.84), (0.8,))
    for t in levels_:
        q = k(t)
        for a in range(4): o += place([pole((-q, -q, z + h * t), (q, -q, z + h * t), 0.05, M.bark, sides=L(8, 3, 3))], (0, 0, 0), 90 * a) if L.fine else []
    q0, q1 = k(0.42) * 1.06, k(0.97) * 1.06
    for a in range(4): o += place([face([(-q0, -q0, z + h * 0.42), (q0, -q0, z + h * 0.42), (q1, -q1, z + h * 0.97), (-q1, -q1, z + h * 0.97)], S.tapa)], (0, 0, 0), 90 * a)
    if L.fine: o += slight([face([(s * q1, -q1, z + h * 0.97), (s * q1 + s * 0.5, -q1 - 0.1, z + h * 0.80), (s * q1 + s * 0.45, -q1 - 0.1, z + h * 0.55), (s * q1, -q1, z + h * 0.74)], S.tapa) for s in (1, -1)])
    return place(o, (x, y, 0))


@model("Oceania/palace@0", "Oceania/palace@=1")
def palace():
    """Seat of a high chief: terraces of lava, his great house with its high roof, a row of stone ancestors looking over the court, guest houses, the sacred tower, a voyaging canoe under palms"""
    w, d, lift = 22.4, 18.4, 1.6
    o = [lumps(paint(box((w, d, lift + 1.0), (0, 0, -1.0), S.lava, 0.10, taper=0.975), dirty(lift, 61, 0.6, 0.2)), 0.03, 0.6, 61), paint(box((w * 0.955, d * 0.955, 0.08), (0, 0, lift - 0.02), S.coral), lambda p, n: 0.94 + 0.10 * speckle(p, 1.6, 62))] + flight(4.6, lift, 5, -d / 2 + 0.05, 0.45, S.lava)
    t = paepae(12.0, 6.6, 0.75, 63, False) + fale(10.2, 5.0, 2.5, 4.3, 0.78, 64, count=L(28, 20, 8), ridge=5.2)
    t = place(t, (-1.8, 4.7, 0)) + [box((2.4, 0.7, 0.38), (-1.8, 1.15, 0), S.lava, 0.05)]
    t += place([lumps(box((7.6, 1.6, 0.7), (0, 0, 0), S.lava, 0.08), 0.04, 0.4, 65)] + [q for i in range(5) for q in moai((i - 2) * 1.45, 0, 2.5 + 0.25 * ((i * 2) % 3), 0.7, i % 2 == 0, 0, 66 + i)], (-7.3, -2.9, 0), 62)
    with Plain(): t += place(paepae(5.2, 4.0, 0.35, 71) + fale(4.4, 3.2, 1.7, 2.1, 0.38, 72), (8.3, 2.0, 0), -70) + place(hale(3.3, 2.4, 73, 1.0, 1.75), (8.6, 6.6, 0), -60)
    t += oracle_tower(6.0, -2.2, 0, 6.4) + double_canoe(7.4, -6.2, 8, 6.4)
    for s in (1, -1): t += tiki(s * 2.7, -7.2, 2.9) + place(standard(0, 0, 7.8, 1.25, 2.8), (s * 4.3, -7.6, 0))
    t += coco(-9.9, 5.6, 6.6, 75) + coco(4.9, 7.3, 7.0, 76) + coco(10.0, -1.2, 6.0, 77) + hearth(0.4, -2.7, 0.7)
    for x, y, a, m in ((-1.2, -3.6, 30, S.tapa), (1.9, -3.7, 300, S.red), (-0.2, -6.2, 10, S.ochre), (3.1, -0.6, 200, S.tapa)): t += person(x, y, a, m)
    return o + place(t, (0, 0, lift + 0.05))


@model("Oceania/temple@=1")
def temple():
    """Heiau: a terrace of stones with a wall about it, the tower of the oracle, figures in a half ring before the altar, offerings on a stand"""
    o = [lumps(paint(box((9.6, 7.8, 1.7), (0, 0.4, -0.7), S.lava, 0.08, taper=0.97), dirty(1.0, 81, 0.5, 0.2)), 0.04, 0.5, 81), box((8.9, 7.1, 0.06), (0, 0.4, 0.98), S.coral)] + flight(1.8, 1.0, 4, -3.35, 0.32, S.lava)
    for x, y, a, l in ((-4.2, 0.6, 90, 6.2), (4.2, 0.6, 90, 6.2), (0, 3.7, 0, 8.6)): o += place([lumps(box((l, 0.6, 0.85), (0, 0, 0), S.lava, 0.08, taper=0.94), 0.05, 0.4, 82)], (x, y, 1.0), a)
    t = oracle_tower(-2.3, 1.7, 0, 5.4) + place(hale(2.6, 2.0, 83, 0.95, 1.6), (2.3, 2.1, 0), -8)
    for i in range(5): a = math.radians(205 + 32.5 * i); t += tiki(math.cos(a) * 2.0 * -1, 0.9 + math.sin(a) * 1.5, 1.7 + 0.5 * (i == 2), 0, 0, S.redcarving, i)
    t += [pole((a * 0.6 + 0.4, b * 0.35 - 2.0, 0), (a * 0.6 + 0.4, b * 0.35 - 2.0, 1.15), 0.06, M.oak, sides=L(8, 4, 3)) for a in (1, -1) for b in (1, -1)] + [box((1.5, 0.95, 0.07), (0.4, -2.0, 1.15), M.pale)] + basket(0.1, -2.0, 0.24, 1.2, S.ochre) + basket(0.7, -2.0, 0.22, 1.2, S.green)
    return o + place(t, (0, 0, 1.03)) + person(-1.3, -4.6, 20, S.tapa) + person(1.3, -4.8, 330, S.red) + coco(5.4, -2.2, 5.6, 85)


@model("Oceania/market@=1")
def market():
    """Landing where canoes of many islands trade: mats with taro, shells, fish, feathers under shades of palm"""
    o = paepae(10.4, 8.2, 0.10, 91) + place(fale(5.2, 2.9, 1.7, 2.0, 0.1, 92), (-1.9, 2.3, 0)) + double_canoe(3.1, 2.0, 74, 5.2)
    for i, (x, y) in enumerate(((-3.6, -0.8), (-1.3, -1.0), (1.1, -1.3), (-2.4, -2.9), (0.2, -3.1))):
        o += awning(x, y, 0.1, 1.8, 1.25, 1.6, (S.palmmat, M.cloth, S.palmmat, S.tapa, S.palmmat)[i])
        if L.fine: o += [box((1.5, 0.95, 0.05), (x, y, 0.12), S.tapa)] + [q for j in range(2) for q in basket(x - 0.35 + 0.7 * j, y, 0.22, 0.14, (S.green, S.ochre, M.linen)[(i + j) % 3])]
    return o + coco(-4.6, 0.9, 5.6, 93) + rack(3.4, -2.4, -8, 1.6, 1.4, S.palmmat) + person(-0.1, -2.1, 30, S.tapa) + person(2.2, -2.2, 200, S.red) + person(-3.4, -2.1, 100, S.ochre)


@model("works/Oceania/post@=1")
def post():
    with Plain(): return market()


if __name__ == "__main__":
    import family
    family.main("marae", MODELS)

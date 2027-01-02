"""The Andes of the Moche: terraces of adobe with painted reliefs in red, yellow, black and white, long ramps, halls open under gabled roofs with war clubs on the ridge, houses of cane and clay. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
import random
from craft import L, box, carve, face, from_bmesh, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle, within
from timber import *
from masonry import *
from storeys import *
from aksum import yard_of
import bmesh
import masonry

MODELS = {}
masonry.EXTRA.update({"adobeyellow": ("plaster", (1.02, 0.76, 0.42), PLAIN), "mochered": ("plaster", (0.78, 0.30, 0.18), PLAIN), "mochewall": ("plaster", (1.04, 0.84, 0.58), WALL), "mochewhite": ("plaster", (1.08, 1.00, 0.86), PLAIN), "soot": ("plaster", (0.20, 0.16, 0.15), PLAIN), "adobebrick": ("mudbrick", (1.00, 0.80, 0.56), PLAIN), "greystone": ("ashlar", (0.82, 0.78, 0.72), PLAIN), "ichu": ("thatch", (1.0, 0.86, 0.62), PLAIN)})


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = out_on_the_land(name, make)
        return make
    return register


def frieze(w, y, z, h, kind=0, seed=0, turn=0.0):
    """Relief of adobe, painted: steps and waves, warriors hand in hand, the face of the god with fangs"""
    if not L.fine: return []
    o = []
    if kind == 0:           # wave and step
        n = max(2, round(w / (h * 1.9)))
        for i in range(n):
            x, c = ((i + 0.5) / n - 0.5) * w, (S.adobeyellow, S.mochewhite)[i % 2]
            u = h * 0.20
            o += [box((u * 3.4, 0.07, u), (x, y - 0.02, z + h * 0.10), c), box((u * 2.1, 0.07, u), (x + u * 0.65, y - 0.02, z + h * 0.10 + u), c), box((u * 0.95, 0.07, u * 1.2), (x + u * 1.2, y - 0.02, z + h * 0.10 + 2 * u), c)]
    elif kind == 1:         # warriors
        n = max(2, round(w / (h * 0.85)))
        for i in range(n):
            x, c = ((i + 0.5) / n - 0.5) * w, (S.adobeyellow, S.mochewhite, S.blue)[i % 3]
            o += [box((h * 0.30, 0.06, h * 0.42), (x, y - 0.02, z + h * 0.20), c, taper=0.8), box((h * 0.20, 0.07, h * 0.18), (x, y - 0.025, z + h * 0.62), M.clay), box((h * 0.34, 0.07, h * 0.10), (x, y - 0.03, z + h * 0.79), S.soot, taper=0.6)] + ([box((h * 0.86, 0.05, h * 0.07), (x + h * 0.4, y - 0.02, z + h * 0.47), M.clay)] if i < n - 1 and not Plain.on else [])
    else:                   # the god's face in a lozenge
        n = max(1, round(w / (h * 1.25)))
        for i in range(n):
            x = ((i + 0.5) / n - 0.5) * w
            o += [move(box((h * 0.60, 0.05, h * 0.60), (0, 0, -h * 0.30), (S.soot, S.blue)[i % 2]), (x, y - 0.01, z + h * 0.5), tilt=(0, 45)), move(lathe([(h * 0.24, 0), (h * 0.19, 0.08), (0, 0.10)], S.adobeyellow, L(18, 8, 5), "god"), (x, y - 0.03, z + h * 0.5), tilt=(90, 0)), box((h * 0.22, 0.05, h * 0.07), (x, y - 0.13, z + h * 0.38), S.mochewhite)] + [box((h * 0.07, 0.05, h * 0.07), (x + s * h * 0.09, y - 0.12, z + h * 0.53), S.soot) for s in (1, -1)]
    return slight(place(o, (0, 0, 0), turn))


def terrace(w, d, h, z=0.0, color=None, kind=None, foot=True, seed=1, rim=None, brick=False):
    """Step of a great platform: adobe that leans in a little, a frieze between two bands, a pale rim"""
    k = 1 - 2 * 0.07 * h / max(w, d)
    o = [paint(box((w, d, h + (1.0 if foot else 0)), (0, 0, z - (1.0 if foot else 0)), S.adobebrick if brick else color or S.mochered, taper=k), dirty(h, seed, 0.5, 0.18)), box((w * k + 0.10, d * k + 0.10, 0.13), (0, 0, z + h - 0.11), rim or S.adobeyellow)]
    if kind is not None and L.fine:
        o += frieze(w * k - 0.5, -d / 2 + 0.07 * h * 0.5 - 0.02, z + h * 0.10, h * 0.76, kind, seed)
        if not Plain.on: o += place(frieze(d * k - 0.5, -w / 2 + 0.07 * h * 0.5 - 0.02, z + h * 0.10, h * 0.76, 0, seed), (0, 0, 0), 90) + place(frieze(d * k - 0.5, -w / 2 + 0.07 * h * 0.5 - 0.02, z + h * 0.10, h * 0.76, 0, seed), (0, 0, 0), -90)
    return o


def ramp(w, y, h, run, z=0.0, material=None):
    """Way up without steps, between low walls. [y]: the edge it climbs to"""
    a = [(-w / 2, y - run), (w / 2, y - run), (w / 2, y + 0.05), (-w / 2, y + 0.05)]
    low = z - 0.4
    o = [face([(*a[0], z + 0.02), (*a[1], z + 0.02), (*a[2], z + h), (*a[3], z + h)], material or S.floor)]
    for s in (1, -1):
        x0, x1 = s * w / 2, s * (w / 2 + 0.28)
        lip = 0.28
        p = [(x1, y - run - 0.1, low), (x1, y + 0.05, low), (x1, y + 0.05, z + h + lip), (x1, y - run - 0.1, z + lip)]
        q = [(x0, *v[1:]) for v in p]
        o += [face(p if s > 0 else p[::-1], S.mochered), face(q[::-1] if s > 0 else q, S.mochered), face([p[0], p[3], q[3], q[0]] if s < 0 else [q[0], q[3], p[3], p[0]], S.mochered), face([p[3], p[2], q[2], q[3]] if s > 0 else [q[3], q[2], p[2], p[3]], S.adobeyellow)]
    return o


def clubs(w, z, count, d=0.0):
    """War clubs of clay along a ridge"""
    if not L.fine: return []
    return slight([lathe([(0.06, 0), (0.05, 0.16), (0.14, 0.20), (0.13, 0.42), (0.04, 0.60), (0, 0.66)], S.mochewhite, L(12, 5, 3), "club", (((i + 0.5) / count - 0.5) * w, d, z)) for i in range(count)])


def open_hall(w, d, h=2.0, rise=1.35, z=0.0, seed=1, count=4, back=True, kind=1, crest=True, thatched=True, floor=True):
    """Gabled roof on posts before a painted wall at its back, as on the vessels that show a lord in his house"""
    o = [pole((x, -d / 2 + 0.16, z - 0.2), (x, -d / 2 + 0.16, z + h), 0.12, S.mochered, sides=L(12, 6, 3), cap=False) for x, _ in line((-w / 2 + 0.16, 0), (w / 2 - 0.16, 0), count if L.fine else 2)]
    o += [box((w, 0.24, h + 0.4), (0, d / 2 - 0.14, z - 0.4), S.mochewhite)] + [box((0.20, d * 0.62, h + 0.4), (s * (w / 2 - 0.12), d * 0.17, z - 0.4), S.mochewall) for s in (1, -1)] + [box((w + 0.1, 0.18, 0.18), (0, -d / 2 + 0.16, z + h), S.mochered)]
    if back: o += frieze(w - 0.7, d / 2 - 0.27, z + 0.6, h * 0.55, kind, seed)
    o += [face([(s * w / 2, -s * d / 2, z + h + 0.05), (s * w / 2, s * d / 2, z + h + 0.05), (s * w / 2, 0, z + h + rise * 0.95)], S.mochered) for s in (1, -1)]
    o += gable_thatch(w, d * 1.30, z + h - 0.02, z + h + rise, seed, 0.28, 1 if Plain.on else 2, 0.1, over=0.30, material=S.ichu)
    if crest: o += clubs(w * 0.9, z + h + rise + 0.05, max(3, round(w / 0.9)))
    return o


def adobe_house(w, d, h=2.0, seed=1, doors=(0.0,), lights=(), rise=1.25, z=0.0, foot=True, band=True, wall=None):
    """Walls of adobe under clay, red to the height of a hip, trapezoid doors, a gable of ichu"""
    o = shell(w, d, h, wall or S.mochewall, [hole(x, 0.03, 0.85, 1.45, "door") for x in doors] + [hole(x, 1.05, 0.38, 0.42) for x in lights], (), (), (), band=(0.72, S.mochered) if band else None, trim=M.oak, z=z, foot=foot, seed=seed, top=False, batter=0.02)
    o += [face([(s * w / 2, -s * d / 2, z + h - 0.05), (s * w / 2, s * d / 2, z + h - 0.05), (s * w / 2, 0, z + h + rise * 0.95)], wall or S.mochewall) for s in (1, -1)]
    return o + gable_thatch(w, d * 1.34, z + h - 0.16, z + h + rise, seed, 0.30, 1 if Plain.on else 2, 0.1, over=0.28, material=S.ichu)


def llama(x, y, turn=0.0, coat=None, z=0.05):
    """Body, neck and legs of one skin"""
    if not L.fine: return []
    coat = coat or M.linen
    o = [lathe([(0.0, -0.52), (0.20, -0.42), (0.25, -0.05), (0.22, 0.34), (0.0, 0.50)], coat, L(16, 7, 4), "body")]
    o[0] = move(o[0], (0, 0, 0.86), tilt=(90, 0))
    o += [pole((a * 0.13, b * 0.32, 0.80), (a * 0.13, b * 0.34, 0), 0.065, coat, 0.045, sides=L(8, 4, 3), cap=False) for a in (1, -1) for b in (1, -1)]
    o += [pole((0, -0.36, 0.95), (0, -0.56, 1.56), 0.11, coat, 0.075, sides=L(10, 5, 3)), pole((0, -0.48, 1.54), (0, -0.82, 1.50), 0.085, coat, 0.05, sides=L(10, 5, 3))] + [pole((a * 0.05, -0.52, 1.60), (a * 0.07, -0.50, 1.80), 0.03, coat, 0.01, sides=3) for a in (1, -1)]
    return place(slight(o), (x, y, z), turn)


@model("Andes/cottage@=1", "works/Andes/cottage@=1")
def cottage(): return adobe_house(3.6, 2.7, 1.75, 3, (-0.5,), (0.9,), 1.2) + jar(2.3, -1.5, 0.75) + jar(-2.2, -1.6, 0.55) + basket(1.6, -1.9, 0.3)


@model("Andes/house@=1", "works/Andes/house@=1")
def house():
    """A closed room and a shade in front of it"""
    o = adobe_house(4.3, 2.7, 1.95, 7, (-0.9,), (0.9,), 1.25)
    return place(o, (0, 0.5, 0)) + awning(1.1, -1.6, 0, 1.9, 1.3, 1.7, S.palmmat) + jar(0.7, -1.5, 0.6) + jar(1.3, -1.7, 0.75) + [box((1.3, 0.5, 0.42), (-1.3, -1.25, 0), S.adobebrick, 0.03)]


@model("Andes/villa@=1", "works/Andes/villa@=1")
def villa():
    """Lord's house: an open hall on a painted step, rooms behind"""
    o = terrace(5.2, 4.1, 0.9, kind=0, seed=11) + ramp(1.2, -1.95, 0.9, 1.3) + place(open_hall(3.6, 2.0, 1.85, 1.1, 0.9, 12, 3), (-0.4, -0.5, 0)) + place(adobe_house(2.0, 1.8, 1.6, 13, (), (0.0,), 0.8, 0.9, False), (1.2, 1.0, 0))
    return o


@model("Andes/row@=1")
def row():
    """Workshops of potters, metalsmiths and weavers"""
    o = place(adobe_house(2.9, 3.0, 1.9, 21, (0.0,), (), 1.15), (-3.0, 0.2, 0), 0) + place(open_hall(2.8, 2.8, 2.1, 1.25, 0, 22, 3, kind=2), (0.05, 0.1, 0)) + place(adobe_house(2.9, 3.0, 1.9, 23, (0.0,), (), 1.15), (3.05, 0.2, 0))
    if L.fine: o += [q for i in range(5) for q in jar(-3.9 + 0.45 * i, -1.9 - 0.2 * (i % 2), 0.42 + 0.1 * (i % 3), 0, (M.clay, S.mochewhite, S.mochered)[i % 3])]
    return o + oven(0.1, -0.4, 0.5) + rack(3.1, -2.0, 0, 1.7, 1.3, M.cloth) + person(-1.3, -2.3, 20, S.adobeyellow) + person(1.5, -2.5, 320, M.linen)


@model("Andes/courtyard@=1")
def courtyard():
    """Compound behind high walls of adobe: rooms and open halls around a yard with a bench, llamas in it"""
    w, d = 9.4, 7.8
    o = [paint(box((w, d, 1.06), (0, 0, -1.0), S.floor), lambda p, n: 1 + 0.10 * speckle(p, 1.3, 31))]
    o += place(open_hall(4.6, 2.3, 2.0, 1.25, 0.06, 32, 4), (-0.6, 2.3, 0)) + place(adobe_house(3.0, 2.1, 1.8, 33, (0.0,), (), 1.05), (-3.3, -0.9, 0), 90) + place(adobe_house(3.3, 2.1, 1.8, 34, (-0.6,), (0.7,), 1.05), (3.3, 0.5, 0), -90)
    for (x0, y0), (x1, y1) in (((-4.55, -3.7), (-0.9, -3.7)), ((0.9, -3.7), (4.55, -3.7)), ((4.55, -3.7), (4.55, -1.7))):
        long = math.hypot(x1 - x0, y1 - y0)
        o += place([paint(box((long + 0.3, 0.34, 2.5), (0, 0, -1.0), S.mochewall, taper=0.985), dirty(1.5, 35, 0.5, 0.3)), box((long + 0.34, 0.42, 0.14), (0, 0, 1.5), S.mochered)] + frieze(long - 0.4, -0.17, 0.5, 0.8, 0, 36), ((x0 + x1) / 2, (y0 + y1) / 2, 0), math.degrees(math.atan2(y1 - y0, x1 - x0)))
    return o + llama(1.2, -1.9, 60) + llama(-0.4, -2.2, 110, M.wool) + jar(-1.9, -0.2, 0.6, 0.06) + person(0.2, -0.5, 20, S.adobeyellow) + person(0.1, -4.3, 340, M.linen)


@model("Andes/tenement@=1")
def tenement():
    """Long house of rooms, a painted front, a shade of cane along it"""
    w, d = 7.6, 3.4
    o = adobe_house(w, d, 2.25, 41, (-2.5, 0.0, 2.5), (), 1.55)
    for x in (-1.25, 1.25): o += place(frieze(1.3, -d / 2 + 0.02, 0.85, 0.95, 2, 43), (x, 0, 0))
    o += clubs(w * 0.9, 3.84, 8) + [box((w, 0.9, 0.5), (0, -d / 2 - 0.4, -0.28), S.adobebrick, 0.03)]
    return o + jar(-3.9, -2.5, 0.8) + jar(3.6, -2.5, 0.6) + basket(1.2, -2.6, 0.32) + person(0.7, -3.0, 20, S.mochered) + person(-1.4, -3.0, 330, M.linen)


W = 10.81


@model("Andes/wall@=1")
def wall():
    """High wall of adobe narrowing upwards, a walk on it behind a breastwork, a frieze at the height of the eyes"""
    h, t = 4.1, 2.5
    prof = [(-t / 2 - 0.45, -3.0), (-t / 2 - 0.45, 0.0), (-t / 2 - 0.28, 1.15), (-t / 2 - 0.20, 2.75), (-t / 2, h), (-t / 2, h + 0.62), (-t / 2 + 0.34, h + 0.62), (-t / 2 + 0.36, h), (t / 2, h), (t / 2 + 0.35, 0), (t / 2 + 0.35, -3.0)]
    o = []
    for (a, b), m in zip(zip(prof, prof[1:]), (S.adobebrick, S.adobebrick, S.mochered, S.mochewhite, S.mochewhite, S.adobeyellow, S.mochewhite, S.floor, S.adobebrick, S.adobebrick)):
        n = L(12, 3, 1); o.append(paint(grid([[Vector((-W / 2 + W * k / n, *p)) for k in range(n + 1)] for p in (a, b)], m, "wall", smooth=False), dirty(h, 51, 0.9, 0.26)))
    o += [face([(s * W / 2, *p) for p in prof], S.adobebrick) for s in (1, -1)]
    o += frieze(W - 0.5, -t / 2 - 0.25, 1.28, 1.35, 1, 52) + [box((W, 0.10, 0.12), (0, -t / 2 - 0.27, 1.12), S.adobeyellow), box((W, 0.10, 0.12), (0, -t / 2 - 0.19, 2.72), S.adobeyellow)]
    return within(o, W / 2)


def watch(w, h, seed, kind=2):
    o = terrace(w, w, h * 0.46, 0, None, kind, seed=seed, brick=False) + terrace(w * 0.86, w * 0.86, h * 0.54, h * 0.46, S.mochewhite, 0, False, seed + 1)
    q = w * 0.80
    for t in range(4): o += place([box((q, 0.22, 0.6), (0, -q / 2 + 0.1, h), S.mochered)], (0, 0, 0), 90 * t)
    return o + open_hall(w * 0.60, w * 0.56, 1.45, 0.85, h + 0.02, seed + 2, 2, back=False)


@model("Andes/tower@=1")
def tower(): return watch(3.9, 4.5, 55)


@model("Andes/gate@=1")
def gate():
    """Two towers of adobe, a beam with a row of painted faces over the way"""
    o = []
    for s in (1, -1): o += place(watch(3.3, 4.3, 57 + s), (s * 3.45, 0, 0)) + banner(s * 3.45, -1.60, 4.15, 0.95, 1.7)
    o += [box((4.2, 1.7, 0.95), (0, 0, 3.35), S.mochered, 0.03), box((4.1, 1.8, 0.14), (0, 0, 4.28), S.adobeyellow), box((4.1, 1.8, 0.12), (0, 0, 3.33), S.adobeyellow)] + frieze(3.4, -0.87, 3.42, 0.82, 2, 59) + clubs(3.6, 4.4, 5, -0.5)
    return o + [box((0.5, 1.6, 3.4), (s * 1.95, 0, -0.1), S.mochewhite, 0.03) for s in (1, -1)]


@model("Andes/palace@=1")
def palace():
    """Huaca de la Luna made small: terraces with the friezes of its front, a long ramp, the corner altar under its roof, courts and halls of the lords in front of it"""
    w, d, lift = 22.4, 18.4, 1.7
    o = terrace(w + 0.3, d + 0.3, lift, 0, None, 1, seed=61) + [paint(box((w - 0.3, d - 0.3, 0.06), (0, 0, lift - 0.0), S.floor), lambda p, n: 1 + 0.10 * speckle(p, 2.0, 62))] + ramp(4.2, -d / 2 + 0.05, lift, 2.6)
    t = []
    for i, (color, kind) in enumerate(((S.mochered, 1), (S.mochewhite, 0), (S.mochered, 2), (S.adobeyellow, 1))):
        k = 1 - 0.13 * i
        t += place(terrace(15.0 * k, 7.4 * k, 1.35, 1.35 * i, color, kind, False, 63 + i, S.mochewhite if color is S.adobeyellow else None), (-2.6 + 0.4 * i, 4.9 + 0.35 * i, 0))
    t += place(ramp(1.5, 0, 2.7, 4.6), (5.3, 2.4, 0))
    t += place(open_hall(4.6, 2.6, 2.1, 1.35, 5.4, 68, 4), (-2.4, 6.2, 0)) + place(terrace(2.4, 2.0, 0.9, 5.4, S.mochered, 2, False, 69), (1.9, 6.0, 0))
    t += place(terrace(6.0, 3.4, 0.8, 0, None, 0, False, 70) + open_hall(5.0, 2.4, 2.1, 1.35, 0.8, 71, 5) + ramp(1.4, -1.65, 0.8, 1.4), (-7.0, -3.3, 0), 62)
    with Plain():
        t += place(adobe_house(4.4, 2.4, 2.0, 72, (-1.0, 1.0), (), 1.2), (8.9, -0.6, 0), -90) + place(adobe_house(3.4, 2.2, 1.9, 73, (0.0,), (), 1.1), (8.6, 5.4, 0), -90)
        t += place(open_hall(3.8, 2.2, 1.9, 1.15, 0, 74, 3), (7.0, -5.3, 0), -40)
    t += place(terrace(2.0, 2.0, 0.7, 0, None, None, False, 75), (1.2, -3.1, 0)) + [lathe([(0.34, 0.7), (0.24, 0.9), (0, 1.5)], M.fire, L(14, 6, 4), "fire", (1.2, -3.1, 0))]
    for s in (1, -1): t += place(standard(0, 0, 8.0, 1.25, 2.9), (s * 3.2, -7.4, 0))
    t += llama(3.9, -5.8, 70) + llama(4.9, -3.4, 100, M.wool)
    for x, y, a, m in ((-0.8, -4.9, 20, S.adobeyellow), (2.4, -5.0, 300, M.linen), (-2.4, -2.0, 140, S.mochered), (0.3, -7.0, 10, S.adobeyellow)): t += person(x, y, a, m)
    return o + place(t, (0, 0, lift + 0.06))


@model("Andes/temple@=1")
def temple():
    """Stepped platform with a ramp to one side and a roof over the altar, its front painted row by row"""
    o = terrace(9.2, 7.6, 1.5, 0, S.mochered, 1, seed=81) + terrace(7.6, 6.0, 1.5, 1.5, S.mochewhite, 2, False, 82) + terrace(6.0, 4.4, 1.3, 3.0, S.mochered, 0, False, 83)
    o = place(o, (0, 1.0, 0)) + place(ramp(1.5, 0, 1.5, 2.8), (-2.6, -2.72, 0)) + place(ramp(1.3, 0, 1.5, 2.0, 1.5), (2.2, -1.95, 0))
    o += place(open_hall(3.8, 2.3, 1.95, 1.25, 4.3, 84, 3, kind=2), (-0.4, 1.3, 0)) + [box((1.0, 0.8, 0.7), (2.1, 0.6, 4.3), S.adobeyellow, 0.03), lathe([(0.26, 5.0), (0.18, 5.15), (0, 5.6)], M.fire, L(12, 6, 4), "fire", (2.1, 0.6, 0))]
    return o + person(0.7, -4.2, 20, S.adobeyellow) + person(-0.6, -4.5, 330, M.linen) + person(1.9, -4.0, 300, S.mochered) + jar(3.7, -3.5, 0.8) + jar(4.2, -3.2, 0.6)


@model("Andes/market@=1")
def market():
    """Exchange of coast and mountains: fish, cotton, coca, pots, llamas that carried it"""
    o = yard_of(5.4, 0.82, 91) + place(open_hall(6.8, 2.2, 2.0, 1.25, 0.05, 92, 6, kind=0), (0, 2.6, 0))
    for i, (x, y) in enumerate(((-3.4, -0.3), (-1.0, -0.6), (1.4, -0.4), (-2.2, -2.6), (0.5, -2.8))):
        o += awning(x, y, 0.08, 1.8, 1.25, 1.6, (M.cloth, S.palmmat, S.adobeyellow, M.linen, M.cloth2)[i])
        if L.fine: o += [box((1.5, 0.95, 0.05), (x, y, 0.10), S.palmmat)] + [q for j in range(2) for q in basket(x - 0.35 + 0.7 * j, y, 0.22, 0.12, (S.mochered, M.grain, S.green)[(i + j) % 3])]
    return o + llama(3.3, -0.8, 80) + llama(3.9, -2.0, 100, M.wool) + llama(2.8, -2.3, 60, M.linen) + person(-0.2, -1.6, 30, M.linen) + person(2.2, -1.4, 200, S.mochered) + person(-3.2, -1.5, 100, S.adobeyellow)


@model("works/Andes/post@=1")
def post():
    with Plain(): return market()


@model("Andes/library@=1")
def library():
    """House of those who keep the knotted cords: an open hall with a painted back, cords hanging from a beam, beans with signs laid out on a cloth"""
    o = terrace(6.8, 4.9, 0.9, 0, S.mochewhite, 0, seed=101) + ramp(1.6, -2.35, 0.9, 1.4) + place(open_hall(5.6, 3.0, 2.2, 1.5, 0.9, 102, 5, kind=2), (0, 0.5, 0))
    if L.fine: o += slight([pole((-2.2, -0.45, 2.55), (2.2, -0.45, 2.55), 0.04, M.oak, sides=L(8, 3, 3), cap=False)] + [pole((-2.0 + 0.27 * i, -0.45, 2.55), (-2.0 + 0.27 * i + 0.03, -0.45, 1.75 - 0.12 * (i % 3)), 0.03, (S.mochered, S.adobeyellow, M.linen, S.blue)[i % 4], sides=L(6, 3, 3), cap=False) for i in range(16) if abs(-2.0 + 0.27 * i) > 0.5])
    return o + [box((1.5, 1.0, 0.05), (2.9, -3.2, 0.01), M.cloth)] + person(2.0, -3.4, 90, M.linen) + person(3.6, -3.9, 20, S.adobeyellow) + person(-0.8, -4.3, 20, S.mochered) + jar(-3.9, -2.3, 0.7)


@model("Andes/granary@=1")
def granary():
    """Rows of round and square stores on a terrace above the damp"""
    o = terrace(7.6, 4.9, 0.55, 0, S.adobebrick, None, seed=111, brick=True)
    for i in range(3):
        b = [paint(lathe([(0.92, 0), (0.86, 1.6), (0, 1.6)], S.mochewall, L(32, 12, 6), "store"), dirty(1.6, 112 + i, 0.5, 0.3))] + thatch(2.7, 2.7, 1.5, 2.75, courses=1, thick=0.22, belly=0.03, seed=113 + i, sooty=False, material=S.ichu) + ([box((0.5, 0.08, 0.62), (0, -0.90, 0.45), M.dark), lathe([(0.935, 0.2), (0.92, 0.38)], S.mochered, L(32, 12, 6), "band")] if L.fine else [])
        o += place(b, (-2.4 + 2.35 * i, 0.9, 0.55))
    with Plain():
        for i in range(2): o += place(adobe_house(2.1, 1.5, 1.35, 117 + i, (0.0,), (), 0.8), (-1.6 + 3.1 * i, -1.3, 0.55))
    return o + jar(3.2, -2.9, 0.7) + basket(0.0, -2.9, 0.32) + person(1.2, -3.0, 40, M.linen) + llama(-3.3, -3.0, 70)


@model("works/Andes/barn@=1")
def farm():
    return yard_of(4.6, 0.86, 120) + place(adobe_house(4.2, 2.6, 1.9, 121, (-0.8,), (0.9,), 1.2), (-1.0, 1.5, 0), 5) + place([lathe([(0.85, -0.1), (0.8, 1.4), (0, 1.4)], S.mochewall, L(28, 10, 5), "store")] + thatch(2.4, 2.4, 1.3, 2.4, courses=1, thick=0.2, seed=122, sooty=False, material=S.ichu), (2.8, 0.3, 0)) + stack(-3.2, -1.4, 0.7, 1.5, 123) + llama(1.4, -1.9, 70) + person(-0.2, -1.9, 200, M.linen)


@model("works/Andes/byre@=1")
def corral():
    """Fold of field stones for llamas, a shade at its back"""
    from aksum import dry_wall
    o = yard_of(4.4, 0.86, 130) + place(open_hall(4.6, 1.9, 1.7, 0.95, 0.05, 131, 4, back=False, crest=False), (0, 1.9, 0))
    return o + dry_wall([(-2.5, 1.9), (-3.5, 0.0), (-2.9, -2.1), (-0.9, -3.1)], 0.85, 132) + dry_wall([(1.0, -3.1), (2.9, -2.2), (3.5, 0.0), (2.5, 1.9)], 0.85, 136) + llama(-1.1, -0.4, 60) + llama(0.5, -1.0, 110, M.wool) + llama(1.8, -0.1, 80) + llama(-0.4, 0.8, 20, M.wool) + person(0.1, -2.4, 200, S.mochered)


@model("works/Andes/fort@=1")
def fort():
    """Two rings of stone and adobe on a rise, a gate through each, houses of the watch"""
    r = 7.0
    o = yard_of(r + 0.5, 1.0, 140)
    for ring, h, seed in ((r, 2.3, 141), (4.3, 2.0, 160)):
        n = 9 if ring > 5 else 7
        corners = [(math.cos(math.radians((288 if ring > 5 else 300) + (324 if ring > 5 else 300) * i / n)) * ring, math.sin(math.radians((288 if ring > 5 else 300) + (324 if ring > 5 else 300) * i / n)) * ring) for i in range(n + 1)]
        for i, (a, b) in enumerate(zip(corners, corners[1:])):
            long, turn = math.hypot(b[0] - a[0], b[1] - a[1]), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            base = 0 if ring > 5 else 0.0
            seg = [paint(box((long + 0.45, 1.05, h + 1.0), (0, 0, -1.0), S.greystone if ring > 5 else S.mochewhite, taper=0.95), dirty(h, seed + i, 0.7, 0.25)), box((long + 0.35, 0.26, 0.5), (0, -0.34, h), S.mochered)] + (frieze(long * 0.8, -0.47, 0.75, 0.95, 0, i) if ring < 5 and L.fine and i % 2 == 0 else [])
            o += place(seg, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), turn)
    o += place([box((0.7, 1.3, 3.2), (s * 1.85, 0, -0.2), S.mochered, taper=0.95) for s in (1, -1)] + [box((4.3, 1.1, 0.4), (0, 0, 2.9), S.mochered)] + clubs(3.6, 3.3, 5), (0, -r * 0.97, 0)) + banner(0, -r * 0.97 - 0.56, 3.1, 0.9, 1.3)
    o += place(terrace(3.6, 2.8, 0.9, 0, None, None, False, 170) + open_hall(3.0, 2.0, 1.8, 1.1, 0.9, 171, 3, kind=0), (0, 1.3, 0)) + place(adobe_house(2.6, 1.7, 1.6, 172, (0.0,), (), 0.9), (-5.4, 1.2, 0), 78) + place(adobe_house(2.6, 1.7, 1.6, 173, (0.0,), (), 0.9), (5.4, 1.0, 0), -78)
    return o + hearth(0, -1.6, 0.5) + place(standard(0, 0, 6.6, 1.0, 2.2), (1.5, -2.2, 0)) + person(-0.9, -4.8, 20, S.mochered) + person(0.9, -4.8, 340, S.adobeyellow)


if __name__ == "__main__":
    import family
    family.main("moche", MODELS)

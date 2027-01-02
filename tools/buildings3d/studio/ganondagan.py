"""The Haudenosaunee and their neighbours: longhouses of bent poles under sheets of elm bark, palisades of two and three rows with walks for archers, drying racks, mounds with a council house. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
import random
from craft import L, box, carve, face, from_bmesh, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle, within
from timber import *
from masonry import *
from storeys import *
from aksum import yard_of
import masonry

MODELS = {}
masonry.EXTRA.update({"elmbark": ("planks", (0.66, 0.53, 0.42), PLAIN), "wampum": ("plaster", (0.36, 0.22, 0.44), PLAIN), "squash": ("plaster", (0.94, 0.56, 0.20), PLAIN)})


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = out_on_the_land(name, make)
        return make
    return register


def arch(w, h, n):
    """Upright at the foot, then round: poles set in the ground and bent together"""
    wall = h * 0.42
    points = [(-w / 2, 0.0), (-w / 2, wall)] + [(-w / 2 * math.cos(math.pi * k / n), wall + (h - wall) * math.sin(math.pi * k / n) ** 0.85) for k in range(1, n)] + [(w / 2, wall), (w / 2, 0.0)]
    return points


def longhouse(long, w=3.0, h=2.9, seed=1, door=True, poles=True, clan=None, smoke=True):
    """Sheets of bark as large as a man lapped like scales over the frame, held by poles on their outside; a door at each end with the sign of the clan over it. Ridge along x, door towards +x and -x; [door]: also one at the front"""
    rnd = random.Random(seed)
    points = arch(w, h, L(8, 6, 4))
    o = [grid([[Vector((x, y * 0.965, z * 0.985 - (0.6 if z == 0 else 0))) for x in (-long / 2 + 0.05, long / 2 - 0.05)] for y, z in points], M.dark if L.fine else S.elmbark, "inner", smooth=True)]
    if L.fine:
        sheets = max(2, round(long / L(1.25, 1.75 if Plain.on else 1.45, 1)))
        each = long / sheets
        for i, (p, q) in enumerate(zip(points, points[1:])):
            up = 1 if i < len(points) / 2 - 0.5 else -1
            low, high = (p, q) if up > 0 else (q, p)
            low, high = Vector((0, *low)), Vector((0, *high))
            out = Vector((0, -(high.z - low.z), high.y - low.y)) * (1 if up > 0 else -1)
            out = Vector((0, out.y, out.z)).normalized() if out.length else Vector((0, 0, 1))
            if out.z < 0 or (abs(out.z) < 1e-3 and out.y * low.y < 0): out = -out
            for k in range(-1, sheets):
                shift = each * 0.5 * (i % 2)
                x0, x1 = -long / 2 + k * each + shift - 0.05, -long / 2 + (k + 1) * each + shift + 0.05
                x0, x1 = max(-long / 2, x0), min(long / 2, x1)
                if x1 - x0 < 0.2: continue
                far = high + (high - low) * 0.10
                near = low - (high - low) * (0.10 if low.z > 0 else 0)
                m = L(3, 1, 1)
                rows = [[near.lerp(far, r / m) + Vector((x0 + (x1 - x0) * c / m, 0, 0)) + out * ((0.085 - 0.06 * r / m) + rnd.uniform(0, 0.03)) for c in range(m + 1)] for r in range(m + 1)]
                s = grid(rows, S.elmbark, "sheet", smooth=False)
                b = s.data.polygons[0].normal
                if b.dot(out) < 0: s.data.flip_normals()
                modify(s, "SOLIDIFY", thickness=0.05, offset=-1, use_rim=True, use_rim_only=True); settle(s)
                s["axis"], s["unwrap"] = (0.0, *(high - low).normalized()[1:]), "grain"
                tone = rnd.uniform(0.74, 1.14); warm = rnd.uniform(0.96, 1.05)
                o.append(paint(s, lambda p_, n, t=tone, w_=warm: (t * w_, t, t / w_)))
        if poles:
            count = max(3, round(long / (2.6 if Plain.on else 1.9)) + 1)
            for k in range(count):                     # poles outside that press the bark down
                x = (k / (count - 1) - 0.5) * (long - 0.3)
                arc = [(y * 1.055, z * 1.035 + 0.02) for y, z in points]
                o += slight([pole((x, *a), (x, *b), 0.045, M.silver, sides=L(8, 3, 3), cap=False) for a, b in zip(arc, arc[1:])])
            for y, z in (points[2], points[-3]): o += slight([pole((-long / 2, y * 1.08, z * 1.045), (long / 2, y * 1.08, z * 1.045), 0.04, M.silver, sides=L(8, 3, 3), cap=False)])
        if smoke:
            k = max(1, round(long / 3.6))
            for i in range(k): o += slight([box((0.75, 0.62, 0.05), (((i + 0.5) / k - 0.5) * long, 0, h + 0.035), M.dark), box((0.85, 0.72, 0.05), (((i + 0.5) / k - 0.5) * long + 0.25, 0.28, h + 0.13), S.elmbark, tilt=(24, 0))])
    for s in (1, -1):
        end = [Vector((s * (long / 2 - 0.04), y * 0.99, z * 0.99 - (0.6 if z == 0 else 0))) for y, z in points]
        o.append(face(end if s > 0 else end[::-1], S.elmbark))
        o += place([box((0.95, 0.08, 1.55), (0, -0.02, 0), M.dark)] + ([box((0.12, 0.14, 1.65), (q * 0.53, -0.05, 0), M.oak) for q in (1, -1)] + [box((1.25, 0.16, 0.12), (0, -0.05, 1.58), M.oak)] + ([move(lathe([(0.30, 0), (0.26, 0.05), (0, 0.06)], clan or M.cloth, L(18, 9, 5), "clan"), (0, -0.06, 2.06), tilt=(90, 0))] if h > 2.5 else []) if L.fine else []), (s * long / 2, 0, 0), s * 90)
    if door:
        o += [box((0.95, 0.20, 1.35), (0, -w / 2 - 0.02, 0), M.dark)] + ([box((0.12, 0.20, 1.45), (q * 0.53, -w / 2 - 0.08, 0), M.oak) for q in (1, -1)] + [box((1.3, 0.46, 0.08), (0, -w / 2 - 0.20, 1.42), S.elmbark, tilt=(14, 0))] if L.fine else [])
    return o


def corn(x, y, w=1.8, turn=0.0, seed=1):
    """Ears braided by their husks, hung on a frame"""
    if not L.fine: return []
    o = [pole((s * w / 2, 0, -0.2), (s * w / 2, 0, 1.75), 0.06, M.bark, sides=L(8, 4, 3)) for s in (1, -1)] + [pole((-w / 2 - 0.15, 0, z), (w / 2 + 0.15, 0, z), 0.045, M.bark, sides=L(8, 3, 3)) for z in (1.65, 1.05)]
    n = L(14, 6, 0)
    o += slight([lathe([(0.0, 0), (0.10, 0.10), (0.12, 0.36), (0.05, 0.50), (0, 0.55)], (M.grain, S.squash, S.red, M.grain)[i % 4], L(10, 5, 3), "braid", (((i % (n // 2)) + 0.5) / (n // 2) * w - w / 2, 0, 1.10 if i < n // 2 else 0.48)) for i in range(n)])
    return place(o, (x, y, 0), turn)


def garden(x, y, w, d, seed=1):
    """Hills with maize, beans and squash together"""
    o, rnd = [paint(box((w, d, 0.16), (x, y, -0.09), M.earth), lambda p, n: 0.86 + 0.16 * speckle(p, 0.7, seed))], random.Random(seed)
    nx, ny = max(2, round(w / L(0.55, 0.85, 1.5))), max(2, round(d / L(0.55, 0.85, 1.5)))
    for i in range(nx):
        for k in range(ny):
            px, py = x + ((i + 0.5) / nx - 0.5) * w, y + ((k + 0.5) / ny - 0.5) * d
            o += slight([lathe([(0.20, 0), (0.24, 0.45), (0.12, 1.1), (0, 1.5 + rnd.uniform(-0.2, 0.2))], S.leaf, L(9, 5, 3), "maize", (px, py, 0))] + ([lathe([(0.10, 0.05), (0.14, 0.13), (0, 0.22)], S.squash, L(10, 5, 3), "squash", (px + 0.25, py - 0.2, 0))] if L.fine and (i + k) % 3 == 0 and not Plain.on else []))
    return o


@model("NorthAmerica/cottage")
def cottage(): return longhouse(4.2, 2.9, 2.5, 3) + woodpile(2.9, -1.1, 90, 1.3, 2) + basket(-1.8, -2.1, 0.33) + jar(-2.3, -1.9, 0.5)


@model("NorthAmerica/house")
def house(): return longhouse(5.8, 3.0, 2.8, 7) + corn(1.9, -2.3, 1.7, 4) + basket(-1.7, -2.2, 0.35, 0, M.grain) + basket(-2.3, -2.0, 0.28, 0, S.squash)


@model("NorthAmerica/villa")
def villa(): return place(longhouse(5.4, 2.9, 2.8, 11, clan=S.wampum), (-0.6, 0.7, 0), 6) + garden(2.4, -1.9, 2.5, 1.7, 12) + rack(-2.2, -1.9, -6, 1.6, 1.4, M.wool) + woodpile(-3.9, -0.9, 90, 1.2, 2)


@model("NorthAmerica/row")
def row():
    """Two houses end to end, work between them: hides, a canoe, maize being pounded"""
    o = place(longhouse(4.4, 2.8, 2.6, 21, door=False), (-2.5, 0.6, 0), 90) + place(longhouse(4.4, 2.8, 2.7, 22, door=False, clan=S.wampum), (2.5, 0.6, 0), 90)
    o += canoe(0.0, 0.2, 84) + corn(0.0, -2.3, 1.6, 0)
    return o + [lathe([(0.24, 0), (0.20, 0.3), (0.26, 0.72), (0.18, 0.68), (0, 0.55)], M.oak, L(18, 8, 4), "mortar", (-0.7, -1.5, 0)), pole((-0.7, -1.5, 0.5), (-0.62, -1.48, 1.7), 0.05, M.pale, sides=L(8, 4, 3))] + person(-1.05, -1.7, 60, M.wool) + person(1.2, -1.8, 300, S.blue)


def canoe(x, y, turn=0.0, long=3.6):
    """Birch bark over ribs, upside down on two logs"""
    n, m = L(16, 8, 4), L(8, 4, 2)
    hull = grid([[Vector(((i / n - 0.5) * long, math.cos(math.pi * k / m) * 0.42 * math.sin(math.pi * i / n) ** 0.55, 0.18 + 0.48 * math.sin(math.pi * k / m) * (0.35 + 0.65 * math.sin(math.pi * i / n) ** 0.5))) for k in range(m + 1)] for i in range(n + 1)], M.linen, "canoe")
    paint(hull, lambda p, q: (1.0 + 0.16 * speckle(p, 0.5, 9), 0.90, 0.74))
    return place([hull] + ([pole((s * long * 0.25, -0.55, 0.10), (s * long * 0.25, 0.55, 0.10), 0.09, M.bark, sides=L(8, 4, 3)) for s in (1, -1)] if L.fine else []), (x, y, 0), turn)


@model("NorthAmerica/courtyard")
def courtyard():
    """Three houses of a clan around a yard with fires, gardens and racks"""
    o = yard_of(5.1, 0.86, 31) + place(longhouse(6.4, 2.8, 2.7, 32), (-0.3, 2.3, 0), 3) + place(longhouse(3.9, 2.6, 2.4, 33, door=False, clan=S.wampum), (-3.1, -1.1, 0), 78)
    return o + garden(2.9, -0.9, 2.3, 2.6, 34) + corn(0.5, -2.6, 1.7, 5) + hearth(0.1, -0.6, 0.55) + person(-0.7, -1.5, 40, M.wool) + person(0.9, -1.2, 250, S.red) + basket(1.2, -2.0, 0.32)


@model("NorthAmerica/tenement")
def tenement():
    """House for twelve families, a fire for every two"""
    return longhouse(9.6, 3.5, 3.3, 41, clan=M.cloth2) + corn(-3.1, -2.6, 1.8, 0) + woodpile(2.1, -2.5, 0, 1.6, 3) + basket(3.6, -2.5, 0.35) + person(0.9, -2.9, 20, M.wool) + person(-1.2, -2.9, 330, S.blue)


W = 10.81


@model("NorthAmerica/wall@0")
def first_wall():
    """One row of stakes, a bank at its foot"""
    o = stake_row(W, 3.9, 0.17, 51, 0, 1.05, M.oak) + bank(W, 2.0, 0.8, -0.35, 52)
    return within(o + [pole((-W / 2, -0.19, z), (W / 2, -0.19, z), 0.07, M.bark, sides=L(8, 4, 3), cap=False) for z in (1.5, 3.0)], W / 2)


@model("NorthAmerica/wall@=1")
def wall():
    """Two rows leaning together where they cross, a walk in the fork behind sheets of bark"""
    o = bank(W, 2.6, 0.9, -0.5, 53)
    if L.fine:
        rnd = random.Random(54)
        n = L(44, 24, 1)
        for i in range(n):
            x = ((i + 0.5) / n - 0.5) * W
            k = rnd.uniform(-0.15, 0.2)
            stake = pole((x, -1.05, -0.5), (x + rnd.uniform(-0.1, 0.1), 0.38, 4.5 + k), 0.16, M.oak, 0.10, sides=L(10, 4, 3)); tone = rnd.uniform(0.78, 1.14); o.append(paint(stake, lambda p, q, t=tone: t))
            if i % 2 == 0: stake = pole((x, 1.15, -0.5), (x, -0.20, 4.0 + k), 0.14, M.bark, 0.09, sides=L(10, 4, 3)); o.append(stake)
    else: o += [face([(-W / 2, -1.05, -0.5), (W / 2, -1.05, -0.5), (W / 2, 0.38, 4.5), (-W / 2, 0.38, 4.5)], M.oak), face([(W / 2, 1.15, -0.5), (-W / 2, 1.15, -0.5), (-W / 2, 0.0, 3.7), (W / 2, 0.0, 3.7)], M.bark)]
    o += [box((W, 0.9, 0.12), (0, 0.55, 2.95), M.silver), box((W, 0.10, 2.7), (0, 0.16, 0.2), S.elmbark)]
    if L.fine:
        m = 8
        for i in range(m): b = box((W / m + 0.08, 0.06, 1.05), (((i + 0.5) / m - 0.5) * W, 0.02 - 0.03 * (i % 2), 3.15), S.elmbark, tilt=(-17, 0)); tone = rnd.uniform(0.8, 1.15); o.append(paint(b, lambda p, q, t=tone: t))
        o += [pole((-W / 2, 0.12, 3.45), (W / 2, 0.12, 3.45), 0.07, M.bark, sides=L(8, 4, 3), cap=False)]
    return within(o, W / 2)


def platform(w, h, seed, roofed=True):
    """Stand for archers on six posts behind a skirt of stakes"""
    o = [pole((a * w * 0.5, b * w * 0.5, -0.5), (a * w * 0.5, b * w * 0.5, h + (1.9 if roofed else 0.9)), 0.15, M.oak, sides=L(10, 5, 3)) for a in (1, -1) for b in (1, -1)]
    for t in range(4): o += place(place(stake_row(w, h * 0.97, 0.16, seed + t, 0, 1.1, M.oak), (0, -w / 2 - 0.04, 0)), (0, 0, 0), 90 * t) if t in (0, 1, 3) else []
    o += [box((w + 0.5, w + 0.5, 0.16), (0, 0, h), M.silver)]
    for t in range(4): o += place([box((w + 0.45, 0.08, 0.95), (0, -w / 2 - 0.20, h + 0.14), S.elmbark)] + ([pole((-w / 2 - 0.2, -w / 2 - 0.26, h + 0.85), (w / 2 + 0.2, -w / 2 - 0.26, h + 0.85), 0.05, M.silver, sides=L(8, 3, 3))] if L.fine else []), (0, 0, 0), 90 * t)
    if roofed:
        for s in (1, -1):
            b = box((w + 0.9, 0.09, w * 0.78), (0, 0, 0), S.elmbark); move(b, (0, s * (w * 0.62), h + 1.75), tilt=(s * 62, 0)); o.append(b)
        o += [pole((-w / 2 - 0.5, 0, h + 2.18), (w / 2 + 0.5, 0, h + 2.18), 0.08, M.oak, sides=L(8, 4, 3))]
    return o


@model("NorthAmerica/tower@0", "NorthAmerica/tower@=1")
def tower(): return platform(2.7, 4.1, 55)


@model("NorthAmerica/gate@0", "NorthAmerica/gate@=1")
def gate():
    """The ends of the palisade overlap between two stands"""
    o = []
    for s in (1, -1): o += place(platform(2.6, 3.9, 61 + s * 3), (s * 3.35, 0, 0)) + banner(s * 3.35, -1.62, 3.85, 1.0, 1.9)
    o += [pole((-2.1, y, 3.55), (2.1, y, 3.6), 0.15, M.oak, sides=L(10, 5, 3)) for y in (-0.7, 0.7)] + [box((3.9, 1.6, 0.10), (0, 0, 3.72), M.silver), box((3.8, 0.08, 0.8), (0, -0.75, 3.8), S.elmbark)]
    if L.fine:
        o += slight([move(lathe([(0.36, 0), (0.31, 0.06), (0, 0.07)], m, L(18, 9, 5), "clan"), (x, -0.80, 4.2), tilt=(90, 0)) for x, m in ((-1.1, S.wampum), (0, M.cloth), (1.1, S.squash))]) + [box((1.2, 0.10, 2.7), (s * 1.45, 1.4, 0.02), S.elmbark, turn=s * 80) for s in (1, -1)]
    return o


def great_house(x=0.0, y=0.0): return place(longhouse(13.2, 4.8, 4.9, 71, clan=M.cloth), (x, y, 0))


def council(stage=True):
    """Council of the five nations: the great longhouse, before it the tree of peace, its fire and the seats in a ring, smaller houses, maize, poles with belts of wampum"""
    t = great_house(-0.4, 4.6) + place(longhouse(6.4, 3.0, 2.9, 72, door=False, clan=S.wampum), (-8.3, -2.0, 0), 82) + place(longhouse(6.0, 3.0, 2.8, 73, door=False, clan=S.squash), (8.5, -1.6, 0), 98)
    # White pine: whorls of boughs that droop a little
    px, py = 0.0, -2.0
    t += [pole((px, py, -0.3), (px, py, 8.6), 0.30, M.bark, 0.07, sides=L(14, 6, 4), cap=False)]
    for k in range(L(9, 6, 3)):
        q = k / (L(9, 6, 3) - 1); z, r = 2.6 + 5.6 * q, 2.25 * (1 - q) ** 0.8 + 0.28
        b = lathe([(r, -0.34 - 0.2 * (1 - q)), (r * 0.62, 0.05), (r * 0.16, 0.62), (0, 0.80)], S.leaf, L(28, 11, 6), "bough", (0, 0, 0)); lumps(b, r * 0.16, r * 0.42, 74 + k); move(b, (px, py, z))
        t.append(paint(b, lambda p, n: 0.60 + 0.34 * max(0, n.z) + 0.2 * speckle(p, 0.5, 74)))
    if L.fine:
        t += [q for i in range(10) for q in [pole((math.cos(a) * 3.3 + px - 0.42 * math.sin(a), math.sin(a) * 2.5 + py + 0.42 * math.cos(a), 0.22), (math.cos(a) * 3.3 + px + 0.42 * math.sin(a), math.sin(a) * 2.5 + py - 0.42 * math.cos(a), 0.22), 0.20, M.bark, sides=L(10, 5, 3)) for a in [2 * math.pi * (i + 0.5) / 10]]]
    t += hearth(px + 1.3, py - 1.1, 0.7)
    for s in (1, -1):
        t += place(standard(0, 0, 7.8, 1.25, 2.8), (s * 3.9, -7.2, 0)) + corn(s * 4.9, -4.9, 2.0, s * 12)
        t += [pole((s * 2.1, -5.6, -0.2), (s * 2.1, -5.6, 2.3), 0.07, M.oak, sides=L(8, 4, 3))] + ([box((1.1, 0.05, 0.42), (s * 2.1, -5.66, 1.72), S.wampum)] + slight([box((0.14, 0.03, 0.14), (s * 2.1 + q * 0.36, -5.69, 1.86), M.linen) for q in (-1, 0, 1)]) if L.fine else [])
    for x, y, a, m in ((-1.9, -3.6, 30, S.blue), (2.4, -3.3, 300, M.wool), (0.3, -4.9, 10, S.red), (-3.2, -1.0, 120, M.linen)): t += person(x, y, a, m)
    return t


def mound(w, d, h, seed):
    """Platform of carried earth, grass on its sides, a trodden top, logs as a stair"""
    o = [paint(box((w, d, h + 1.0), (0, 0, -1.0), M.turf, 0.10, taper=0.93), lambda p, n: 1 + 0.18 * speckle(p, 1.2, seed)), paint(box((w * 0.92, d * 0.92, 0.07), (0, 0, h - 0.02), M.earth), lambda p, n: 1 + 0.16 * speckle(p, 1.7, seed + 1))]
    return o + flight(4.4, h, 6, -d / 2 + 0.25, 0.42, M.bark)


@model("NorthAmerica/podium@0")
def podium(): return mound(23.6, 19.4, 1.7, 81)


@model("NorthAmerica/palace@0")
def first_palace(): return council()


@model("NorthAmerica/palace@=1")
def palace(): return mound(23.0, 19.0, 1.7, 83) + place(council(), (0, 0, 1.75))


@model("NorthAmerica/temple@=1")
def temple():
    """Mound of two steps with the house of the sacred fire, carved posts around the place before it"""
    o = [paint(box((9.6, 8.0, 2.2), (0, 0.8, -1.0), M.turf, 0.08, taper=0.90), lambda p, n: 1 + 0.18 * speckle(p, 1.1, 91)), paint(box((6.4, 5.0, 1.3), (0, 1.3, 1.15), M.turf, 0.08, taper=0.86), lambda p, n: 1 + 0.18 * speckle(p, 1.1, 92))]
    o += place(flight(1.7, 2.45, 8, -1.05, 0.36, M.bark), (0, 0, 0)) + place(longhouse(4.4, 2.9, 2.9, 93, clan=S.squash), (0, 1.4, 2.43))
    for i, (x, y) in enumerate(((-3.6, -4.1), (-2.2, -4.6), (2.2, -4.6), (3.6, -4.1))):
        h = 2.3 + 0.3 * (i % 2)
        o += [lathe([(0.17, -0.3), (0.16, h * 0.66), (0.23, h * 0.72), (0.24, h * 0.88), (0.15, h * 0.97), (0, h)], M.oak, L(18, 7, 4), "post", (x, y, 0))] + (slight([box((0.24, 0.05, 0.10), (x, y - 0.23, h * 0.80), (S.red, M.linen)[i % 2]), lathe([(0.175, h * 0.3), (0.175, h * 0.4)], (S.red, S.wampum)[i % 2], L(18, 7, 4), "ring", (x, y, 0))]) if L.fine else [])
    return o + hearth(0, -4.6, 0.6) + person(-0.9, -5.2, 20, M.linen) + person(1.1, -5.3, 330, S.blue)


@model("NorthAmerica/market@=1")
def market():
    """Trade of the lakes: furs, copper, shells, canoes drawn up"""
    o = yard_of(5.4, 0.82, 101) + place(longhouse(5.6, 2.7, 2.6, 102), (-0.6, 2.5, 0)) + canoe(4.0, 1.5, 60) + canoe(4.3, -0.4, 78, 3.2)
    for i, (x, y) in enumerate(((-3.5, -0.5), (-1.2, -0.7), (1.2, -0.6), (-2.3, -2.7), (0.2, -2.9))):
        o += awning(x, y, 0.08, 1.8, 1.25, 1.6, (M.cloth, M.wool, M.linen, S.palmmat, M.cloth2)[i])
        if L.fine: o += [box((1.5, 0.95, 0.05), (x, y, 0.10), M.wool if i % 2 else S.palmmat)] + [q for j in range(2) for q in basket(x - 0.35 + 0.7 * j, y, 0.22, 0.12, (S.squash, M.grain, S.red)[(i + j) % 3])]
    return o + rack(2.6, -2.6, -10, 1.6, 1.4, M.bark) + person(-0.2, -1.8, 30, M.wool) + person(2.0, -1.6, 200, S.blue) + person(-3.5, -1.9, 100, S.red)


@model("works/NorthAmerica/post@=1")
def post():
    with Plain(): return market()


if __name__ == "__main__":
    import family
    family.main("ganondagan", MODELS)

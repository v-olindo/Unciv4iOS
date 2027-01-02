"""Eastern Europe in the first era: Biskupin and old Novgorod: notched logs, roofs of split boards, a rampart of timber boxes. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
from craft import L, box, face, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle, within
from timber import *
from masonry import *

MODELS = {}
BLUE = (0.40, 0.55, 0.72)


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = make
        return make
    return register


def log_box(w, d, h, r=0.17, seed=1, ends=0.32, material=None, z=0.0):
    """Trunks laid crosswise, notched at the corners, their ends standing out; each with its own colour and girth"""
    material = material or S.logs
    if not L.fine:
        b = box((w, d, h + (3 if z == 0 else 0)), (0, 0, z - (3 if z == 0 else 0)), material); b["turned"] = 1
        return [b]
    rnd, out, n = random.Random(seed), [], max(2, round(h / (2 * r)))
    step = h / n
    for k in range(n):
        for side in range(4):
            along = side % 2 == 0
            if not along and k == n - 1: continue            # would come through the roof
            level = z + (k + (0.5 if along else 1.0)) * step
            half, off = ((w, d) if along else (d, w)); half = half / 2 + ends + rnd.uniform(-0.05, 0.08); off = off / 2 * (1 if side < 2 else -1)
            a, b = ((-half, off, level), (half, off, level)) if along else ((off, -half, level), (off, half, level))
            log = pole(a, b, step * 0.56 * rnd.uniform(0.95, 1.06), material, sides=L(12, 5, 3), bend=0.02 if L.high else 0)
            tone = rnd.uniform(0.82, 1.14)
            log.data.materials.append(M.pale)
            for f in log.data.polygons:
                if abs(f.normal.x if along else f.normal.y) > 0.9: f.material_index = 1
            out.append(paint(log, lambda p, q, t=tone: t))
    foot = box((w + 0.3, d + 0.3, 3.18), (0, 0, -3.0), M.rock, 0.05)
    return out + ([foot, box((w - 0.25, d - 0.25, h), (0, 0, z), M.dark)] if z == 0 else [box((w - 0.25, d - 0.25, h), (0, 0, z), M.dark)])


def boards(w, d, eave, rise, over=0.45, ends=0.45, seed=1, material=None, painted=True, z=0.0):
    """Two layers of split boards, each of its own width and length, a hollowed trunk along the ridge, carved boards crossed over the gables"""
    material = material or S.splitwood
    half, reach, rnd = d / 2 + over, w / 2 + ends, random.Random(seed)
    slope = rise / (d / 2); eave += z + 0.05
    top, out = eave + rise, []
    for s in (1, -1):
        if not L.fine:
            out.append(face([(-reach * s, -s * -half * -1, eave - over * slope), (reach * s, s * -half, eave - over * slope), (reach * s, 0, top), (-reach * s, 0, top)], material)); continue
        x = -reach
        while x < reach - 0.05:
            wide = min(rnd.uniform(0.42, 0.66) * L(0.7, 1.15, 1), reach - x)
            far = rnd.uniform(-0.10, 0.12)
            lift = 0.07 * rnd.random()           # they lap over each other: gaps between them flickered from afar
            low = Vector((0, -s * (half + far), eave - (over + far) * slope + lift)); high = Vector((0, 0, top + lift))
            b = box((wide + 0.03, 0.09, (high - low).length), (0, 0, 0), material)
            lean = math.degrees(math.atan2(high.y - low.y, high.z - low.z))
            move(b, (x + wide / 2, low.y, low.z), tilt=(-lean, 0))
            tone = rnd.uniform(0.78, 1.12)
            out.append(paint(b, lambda p, n, t=tone: t))
            x += wide
    if L.fine:
        out.append(pole((-reach - 0.35, 0, top + 0.12), (reach + 0.35, 0, top + 0.12), 0.18, M.oak, sides=L(12, 6, 3)))
        for q in (1, -1):
            for s in (1, -1): out.append(pole((q * (reach + 0.02), -s * (half + 0.05), eave - over * slope), (q * (reach + 0.02), s * 0.42, top + 0.42 * slope + 0.05), 0.10, M.painted if painted else M.oak, sides=L(8, 4, 3)))
        for k, y in enumerate((0.42, 0.78)):
            for s in (1, -1): out.append(pole((-reach, -s * half * y, eave + (half * (1 - y) - over) * slope + 0.14), (reach, -s * half * y, eave + (half * (1 - y) - over) * slope + 0.14), 0.07, M.bark, sides=L(8, 4, 3)))
    return out


def log_house(w=4.4, d=3.4, h=1.9, rise=1.9, seed=1, door=0.0, roof="boards", window=None):
    out = log_box(w, d, h, seed=seed)
    for s in (1, -1): out.append(face([(s * w / 2, -s * (d / 2 + 0.1), h), (s * w / 2, s * (d / 2 + 0.1), h), (s * w / 2, 0, h + rise * 0.97)], M.oak))
    out += boards(w, d, h, rise, seed=seed + 1) if roof == "boards" else gable_thatch(w, d * 1.42, h - 0.25, h + rise, seed=seed + 1)
    if door is not None: out += doorway(-d / 2 - 0.10, 0.95, 1.45, x=door)
    if window is not None and L.fine: out += [box((0.55, 0.06, 0.45), (window, -d / 2 - 0.20, 0.95), M.dark), box((0.85, 0.12, 0.13), (window, -d / 2 - 0.24, 1.40), M.painted), box((0.85, 0.12, 0.13), (window, -d / 2 - 0.24, 0.84), M.painted)]
    return out


@model("EastEurope/cottage@0")
def cottage(): return log_house(4.1, 3.0, 1.75, 1.8, 3, -0.5, window=1.1) + woodpile(2.9, -0.4, 90, 1.7, 3)


@model("EastEurope/house@0")
def house():
    """House and byre under one roof, hay in the gable, a ramp"""
    return log_house(5.6, 3.3, 1.95, 2.0, 7, -1.2, window=1.3) + stack(3.7, -1.3, 0.75, 1.8, 8) + woodpile(-0.1, -2.4, 0, 1.2, 2) + basket(2.2, -2.4, 0.36)


@model("EastEurope/villa@0")
def villa():
    """Two floors, a gallery in front with turned posts, an outer stair"""
    w, d = 5.2, 3.4
    out = log_box(w, d, 3.5, seed=11) + [face([(s * w / 2, -s * (d / 2 + 0.1), 3.5), (s * w / 2, s * (d / 2 + 0.1), 3.5), (s * w / 2, 0, 5.4)], M.oak) for s in (1, -1)]
    out += boards(w, d + 1.0, 3.5, 2.1, 0.4, 0.5, 12) + doorway(-d / 2 - 0.1, 1.0, 1.5, x=-1.2) + doorway(-d / 2 - 0.1, 0.9, 1.3, x=0.8, z=1.95)
    out.append(box((w + 0.4, 1.25, 0.14), (0, -d / 2 - 0.65, 1.85), M.oak))
    if L.fine:
        for i in range(5): x = (i / 4 - 0.5) * (w + 0.2); out.append(pole((x, -d / 2 - 1.2, -0.2), (x, -d / 2 - 1.2, 3.55), 0.11, M.painted if i % 2 else M.oak, sides=L(10, 5, 3)))
        out.append(box((w + 0.4, 0.10, 0.55), (0, -d / 2 - 1.22, 2.0), M.pale))
    out += stair(-5.0, -2.35, 0.95, 1.85, 2.2, 6, 0, M.oak)
    return out + banner(1.0, -3.0, 2.5, 0.9, 0.9)


@model("EastEurope/row@0")
def row(): return place(log_house(3.6, 3.1, 1.7, 1.7, 15, 0.0), (-2.5, 0, 0), 90) + place(log_house(3.9, 2.9, 1.8, 1.8, 17, -0.4, "thatch", 1.1), (1.9, 0.2, 0), 0) + woodpile(-0.35, -1.9, 0, 1.0, 3) + jar(3.9, -1.9, 0.7)


@model("EastEurope/courtyard@0")
def courtyard():
    """House, byre and store around a yard paved with split logs, behind a fence of stakes"""
    yard = box((8.8, 7.4, 1.0), (0, 0, -0.95), M.earth); paint(yard, lambda p, n: 1 + 0.14 * speckle(p, 1.3, 21))
    out = [yard] + place(log_house(5.4, 2.9, 1.9, 1.9, 22, -0.9, window=1.2), (-0.9, 2.0, 0)) + place(log_house(3.0, 2.3, 1.5, 1.4, 24, 0.0, "thatch"), (3.1, 0.3, 0), -90) + store(-2.9, -1.3, 20, 25, 1.9, 1.7, 0.7)
    if L.fine:
        for i in range(9): out.append(box((0.34, 2.3, 0.14), (i * 0.37 - 0.9, -2.3, 0.02), M.silver, 0.02))
        for s in (1, -1): out += place(stake_row(2.9, 1.35, 0.10, 27 + s, 0, 1.25), (s * 2.85, -3.5, 0))
        for s in (1, -1): out.append(pole((s * 1.25, -3.5, -0.3), (s * 1.25, -3.5, 2.2), 0.14, M.oak, sides=L(10, 5, 3)))
        out.append(pole((-1.6, -3.5, 2.2), (1.6, -3.5, 2.28), 0.12, M.painted, sides=L(10, 5, 3)))
    return out + person(0.3, -1.1, 30) + woodpile(1.9, -2.0, 80, 1.2, 3)


@model("EastEurope/tenement@0")
def tenement(): return log_house(6.3, 3.9, 2.3, 2.6, 31, 0.0, window=2.1) + banner(-1.9, -2.3, 2.1, 0.8, 1.2) + woodpile(3.9, -0.6, 90, 2.0, 3) + jar(1.1, -2.6, 0.8)


W = 10.81


@model("EastEurope/wall@0")
def wall():
    """Boxes of logs filled with earth, a gallery behind a breastwork of boards, roofed"""
    h, t = 3.3, 2.7
    out = []
    if L.fine:
        n = 10
        rnd = random.Random(41)
        for k in range(n):
            log = pole((-W / 2, -t / 2, (k + 0.5) * h / n), (W / 2, -t / 2, (k + 0.5) * h / n), h / n * 0.57, S.logs, sides=L(12, 5, 3), cap=False); tone = rnd.uniform(0.82, 1.12); out.append(paint(log, lambda p, q, t_=tone: t_))
            if k % 2 == 0:
                for i in range(4): x = ((i + 0.5) / 4 - 0.5) * W; out.append(pole((x, -t / 2 - 0.45, (k + 1) * h / n), (x, t / 2 + 0.3, (k + 1) * h / n), h / n * 0.52, M.bark, sides=L(12, 5, 3)))
        out.append(box((W, t - 0.1, h + 1.5), (0, 0.05, -1.5), S.logs)); out[-1]["turned"] = 1
    else: out.append(box((W, t, h + 1.5), (0, 0, -1.5), S.logs)); out[-1]["turned"] = 1
    out += bank(W, 2.6, 0.9, -t / 2 - 0.5, 42)
    out += [box((W, t, 0.12), (0, 0, h), M.silver), box((W, 0.16, 1.05), (0, -t / 2 + 0.10, h + 0.1), M.oak)]
    if L.fine:
        for i in range(5): x = ((i + 0.5) / 5 - 0.5) * W; out += [pole((x, -t / 2 + 0.25, h), (x, -t / 2 + 0.25, h + 2.0), 0.10, M.bark, sides=L(8, 4, 3)), pole((x, t / 2 - 0.5, h), (x, t / 2 - 0.5, h + 1.9), 0.10, M.bark, sides=L(8, 4, 3))]
    roof = boards(W, 2.2, h + 1.85, 0.75, 0.25, 0.0, 44, painted=False); return within(out + place(roof, (0, -0.2, 0)), W / 2)


def log_tower(w, h, seed, room=True):
    out = log_box(w, w, h, 0.2, seed, 0.28)
    out += [box((w + 0.9, w + 0.9, 0.16), (0, 0, h), M.oak)]
    for t in range(4): out += place([box((w + 0.85, 0.14, 1.0), (0, -w / 2 - 0.36, h + 0.1), M.oak)] + [pole(((i - 0.5) * (w + 0.6), -w / 2 - 0.3, h), ((i - 0.5) * (w + 0.6), -w / 2 - 0.3, h + 2.0), 0.11, M.bark, sides=L(8, 4, 3)) for i in range(1)], (0, 0, 0), 90 * t)
    return out + pyramid_boards(w + 2.0, h + 1.9, h + 4.9, seed)


def pyramid_boards(w, low, high, seed=1, courses=3):
    """Steep hipped roof of boards laid in steps"""
    out = []
    for c in range(courses if L.fine else 1):
        t0, t1 = (c / courses, (c + 1) / courses) if L.fine else (0, 1)
        a, b = w / 2 * (1 - t0) + (0.10 if L.fine else 0), w / 2 * (1 - t1) + 0.02
        z0, z1 = low + (high - low) * t0 - (0.10 if c == 0 else 0.14), low + (high - low) * t1
        ring = lambda q, z: [Vector((x * q, y * q, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        sheet = grid([ring(a - 0.12, z0 - 0.06), ring(a, z0), ring(b, z1)] if L.fine else [ring(a, z0), ring(b, z1)], S.shakes, "boards", closed=True, smooth=False)
        out.append(paint(sheet, lambda p, n, c=c: (1 + 0.16 * speckle(p, 0.7, seed)) * (1.0 - 0.04 * c)))
    if L.fine: out.append(lathe([(0.14, high - 0.1), (0.22, high + 0.15), (0.08, high + 0.45), (0.12, high + 0.6), (0, high + 0.95)], M.painted, L(16, 6, 4), "finial"))
    return out


@model("EastEurope/tower@0")
def tower(): return log_tower(3.1, 4.6, 51)


@model("EastEurope/gate@0")
def gate():
    out = []
    for s in (1, -1): out += place(log_tower(2.9, 4.4, 53 + s) + banner(0, -2.0, 4.3, 1.1, 2.0), (s * 3.3, 0, 0))
    out += [box((3.6, 2.3, 0.18), (0, 0, 3.5), M.oak), box((3.6, 0.16, 0.95), (0, -1.1, 3.6), M.oak)] + place(boards(3.3, 2.3, 5.0, 0.95, 0.25, 0.0, 56, painted=False), (0, 0, 0))
    for s in (1, -1): out += [pole((s * 1.2, y, 3.6), (s * 1.2, y, 5.1), 0.10, M.bark, sides=L(8, 4, 3)) for y in (-1.0, 1.0)]
    if L.fine: out += [pole((-1.8, -1.15, 3.3), (1.8, -1.15, 3.3), 0.20, M.painted, sides=L(12, 6, 3))] + [box((1.15, 0.12, 2.9), (s * 1.28, 1.5, 0.02), M.oak, 0.02, turn=s * 80) for s in (1, -1)]
    return out


@model("EastEurope/podium@0")
def podium():
    """Stage of logs, floored with split trunks"""
    w, d, h = 23.6, 19.4, 1.7
    out = []
    if L.fine:
        rnd = random.Random(61)
        for k in range(4):
            for s in (1, -1):
                z = (k + 0.5) * h / 4
                for log in (pole((-w / 2 - 0.35, s * d / 2, z), (w / 2 + 0.35, s * d / 2, z), 0.24, S.logs, sides=L(12, 6, 3)), pole((s * w / 2, -d / 2 - 0.35, z + 0.2), (s * w / 2, d / 2 + 0.35, z + 0.2), 0.24, S.logs, sides=L(12, 6, 3))):
                    tone = rnd.uniform(0.82, 1.12); out.append(paint(log, lambda p, q, t=tone: t))
        out.append(box((w - 0.2, d - 0.2, h + 1.5), (0, 0, -1.6), M.dark))
        n = 34
        for i in range(n): b = box((w / n + 0.02, d - 0.1, 0.16), (((i + 0.5) / n - 0.5) * w, 0, h - 0.06 + 0.035 * (i * 7 % 3)), M.pale); tone = rnd.uniform(0.74, 1.02); out.append(paint(b, lambda p, q, t=tone: t))
    else: out += [box((w, d, h + 3), (0, 0, -3), S.logs), box((w - 0.1, d - 0.1, 0.08), (0, 0, h), M.pale)]
    return out + flight(4.6, h, 6, -d / 2 - 0.2, 0.42, M.oak)


@model("EastEurope/palace@0")
def palace():
    """Prince's hall: two floors of logs, a gallery and an outer stair under its own roof, a tall tower, store houses, carved posts"""
    o = []
    w, d = 10.4, 5.2
    b = log_box(w, d, 4.6, 0.22, 71, 0.4) + [face([(s * w / 2, -s * (d / 2 + 0.1), 4.6), (s * w / 2, s * (d / 2 + 0.1), 4.6), (s * w / 2, 0, 8.0)], M.oak) for s in (1, -1)]
    b += boards(w, d + 1.6, 4.6, 3.3, 0.5, 0.6, 72) + [box((w + 0.4, 1.7, 0.18), (0, -d / 2 - 0.9, 2.4), M.oak)]
    for i in range(7): x = (i / 6 - 0.5) * (w + 0.1); b.append(pole((x, -d / 2 - 1.6, -0.1), (x, -d / 2 - 1.6, 4.5), 0.15, M.painted if i % 2 else M.oak, sides=L(12, 6, 3)))
    if L.fine:
        b += [box((w + 0.4, 0.12, 0.7), (0, -d / 2 - 1.62, 2.58), M.pale)] + [o_ for x in (-3.9, -1.3, 1.3, 3.9) for o_ in (box((0.7, 0.06, 0.8), (x, -d / 2 - 0.26, 3.1), M.dark), box((1.05, 0.14, 0.16), (x, -d / 2 - 0.3, 3.9), M.painted))]
    b += doorway(-d / 2 - 0.15, 1.5, 2.0) + banner(-3.5, -d / 2 - 1.75, 3.3, 1.1, 1.9) + banner(3.5, -d / 2 - 1.75, 3.3, 1.1, 1.9)
    o += place(b, (-1.9, 3.1, 0))
    t = log_box(4.4, 4.4, 7.0, 0.23, 75, 0.35) + [box((5.3, 5.3, 0.18), (0, 0, 7.0), M.oak)]
    for q in range(4): t += place([box((5.25, 0.14, 1.0), (0, -2.58, 7.1), M.pale), pole((-2.5, -2.5, 7.0), (-2.5, -2.5, 9.2), 0.14, M.oak, sides=L(10, 5, 3)), pole((0, -2.5, 7.0), (0, -2.5, 9.2), 0.11, M.painted, sides=L(10, 5, 3))], (0, 0, 0), 90 * q)
    t += pyramid_boards(6.8, 9.1, 14.4, 76, 4) + doorway(-2.35, 1.1, 1.7) + banner(0, -2.5, 6.6, 1.5, 3.2)
    if L.fine: t += [box((0.5, 0.06, 0.7), (x, -2.42, 4.0), M.dark) for x in (-1.2, 1.2)]
    o += place(t, (6.9, 2.9, 0))
    o += place(log_house(4.2, 2.9, 1.9, 1.9, 78, 0.0), (-8.4, -2.9, 0), 90) + place(store(0, 0, 0, 79, 2.6, 2.2, 0.9), (7.9, -3.4, 0), -20)
    for i, x in enumerate((-4.2, -3.1, -2.0)):                                    # gods of the clan
        h = (3.0, 3.9, 3.1)[i]
        c = lathe([(0.26, -0.3), (0.24, h * 0.5), (0.33, h * 0.56), (0.23, h * 0.64), (0.31, h * 0.74), (0.27, h * 0.9), (0.40, h * 0.92), (0.28, h), (0, h * 1.04)], M.pale, L(20, 8, 5), "god", (x, -5.3, 0)); o.append(c)
        if L.fine: o.append(lathe([(0.27, h * 0.40), (0.28, h * 0.46), (0.25, h * 0.47)], M.painted, L(20, 8, 5), "belt", (x, -5.3, 0)))
    o += hearth(2.2, -4.0, 0.75)
    for s in (1, -1): o += standard(s * 4.6 + 0.4, -7.2, 8.4, 1.3, 3.1)
    for x, y, t_, m in ((0.3, -6.2, 20, M.wool), (1.6, -5.2, 220, M.linen), (3.4, -3.5, 120, M.wool)): o += person(x, y, t_, m)
    return o


if __name__ == "__main__":
    import family
    family.main("gord", MODELS)

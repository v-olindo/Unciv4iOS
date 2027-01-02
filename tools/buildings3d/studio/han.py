"""China of the Han: posts of lacquer and white walls under grey tiles that hang through, towers of several floors, courts on an axis, terraces of beaten earth. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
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


def hall(w, d, h=2.1, bays=3, doors=(1,), rise=None, lift=0.35, seed=1, run="gable", over=0.65, wall=None, steps=True, z=0.0, post=None, wide=None):
    """House on a low stage of stone: [run] "gable", or the length of a ridge with four slopes"""
    rise = rise or d * 0.42
    out = []
    if lift: out.append(box((w + 0.9, d + 1.0, lift + 1.0), (0, -0.05, -1.0), S.greybrick, 0.04))
    if lift and steps and L.fine: out += [box((wide or 1.3, 0.34, lift * 0.55 + 0.5), (0, -d / 2 - 0.72, -0.5), S.chalk, 0.03)]
    t = framed(w, d, h, bays, doors, foot=False, seed=seed, wall=wall, post=post) + brackets(w, d, h - 0.05, bays + 1, post)
    t += swept(w, d, h + 0.10, rise, over, (w + 2 * over) if run == "gable" else run, seed=seed, wall=wall or S.lime, up=0.22 if run == "gable" else 0.34)
    return place(out + place(t, (0, 0, lift)), (0, 0, z))


def skirt(w, d, z, out_=0.85, rise=0.45, seed=1, up=0.24):
    """Eaves around a tower between two floors"""
    made = []
    for t, (a, b) in enumerate(((w, d), (d, w), (w, d), (d, w))):
        n = L(10, 4, 2)
        at = lambda u, k: Vector((u * (a / 2 + out_ * (1 - k)), -b / 2 - out_ * (1 - k), z + rise * k ** 1.3 + up * abs(u) ** 5 * (1 - k)))
        s = grid([[at(-1 + 2 * i / n, k) for i in range(n + 1)] for k in ((0, 0.5, 1) if L.fine else (0, 1))], S.greytile, "skirt")
        if L.fine: modify(s, "SOLIDIFY", thickness=0.12, offset=-1, use_rim=True, use_rim_only=True); settle(s)
        part = [paint(s, lambda p, q: 1 + 0.14 * speckle(p, 1.2, seed + t))]
        if L.fine: part.append(pole(at(1, 0) + Vector((0, 0, 0.06)), at(1, 1) + Vector((0, 0, 0.06)), 0.08, S.greyridge, sides=L(8, 4, 3), cap=False))
        if L.high: part += [pole(at(u, 0) + Vector((0, 0, 0.03)), at(u, 1) + Vector((0, 0, 0.03)), 0.08, S.greytile, sides=8, cap=False) for u in [(-1 + (2 * i + 1) / (2 * int(a / 0.36))  * 1.0) if False else -1 + (2 * i + 1) / int((a + out_) / 0.36) for i in range(int((a + out_) / 0.36))]]
        made += place(part, (0, 0, 0), 90 * t)
    return made


def gallery(w, d, z, out_=0.6, rail=0.62):
    """Walk around an upper floor behind a railing"""
    q, r = w + 2 * out_, d + 2 * out_
    made = [box((q, r, 0.14), (0, 0, z - 0.14), S.lacquer)]
    if not L.fine: return made
    for t, (a, b) in enumerate(((q, r), (r, q), (q, r), (r, q))):
        n = L(9, 4, 2)
        made += place([pole((-a / 2, -b / 2 + 0.05, z + rail), (a / 2, -b / 2 + 0.05, z + rail), 0.04, S.lacquer, sides=L(8, 4, 3)), box((a, 0.04, rail * 0.42), (0, -b / 2 + 0.05, z + 0.02), S.lattice)] + [pole((-a / 2 + a * i / n, -b / 2 + 0.05, z), (-a / 2 + a * i / n, -b / 2 + 0.05, z + rail + 0.12), 0.045, S.lacquer, sides=L(8, 3, 3)) for i in range(n)], (0, 0, 0), 90 * t)
    return slight(made)


def yard_wall(a, b, h=1.55, seed=1):
    """White wall with a cap of tiles"""
    long = math.hypot(b[0] - a[0], b[1] - a[1]); turn = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    made = [paint(box((long, 0.26, h + 1), (0, 0, -1.0), S.lime), dirty(h, seed))] + swept(long, 0.30, h - 0.02, 0.26, 0.20, long + 0.4, 0.0, seed=seed, thick=0.08, step=0.30)[:2 if not L.fine else 3]
    return place(made, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), turn)


@model("EastAsia/cottage@=1", "works/EastAsia/cottage@=1")
def cottage(): return hall(4.0, 2.7, 1.95, 3, (1,), lift=0.22, seed=3) + jar(2.7, -1.6, 0.7) + basket(-1.7, -2.0, 0.28) + woodpile(-2.9, -0.6, 90, 1.2, 2, 0.5)


@model("EastAsia/house@=1", "works/EastAsia/house@=1")
def house():
    """Two floors, the upper one behind a railing, a kitchen beside"""
    out = place(hall(3.9, 3.0, 2.0, 3, (1,), 0.5, 0.25, 5, "gable", 0.25), (-0.9, 0, 0))[: None]
    t = framed(3.9, 3.0, 1.95, 3, (1,), foot=False, seed=5) + skirt(3.9, 3.0, 1.90, 0.62, 0.34, 6) + place(framed(3.5, 2.6, 1.55, 3, (), foot=False, seed=7, sill=0.32, window=(0.9, 0.7)), (0, 0, 2.15)) + swept(3.5, 2.6, 3.72, 1.15, 0.62, 5.0, 0.22, seed=8, wall=S.lime)
    out = [box((4.7, 3.9, 1.25), (0, 0, -1.0), S.greybrick, 0.04)] + place(t, (0, 0, 0.25))
    return place(out, (-0.9, 0, 0)) + place(hall(2.1, 2.2, 1.7, 1, (0,), 0.8, 0.2, 9, over=0.4, steps=False), (2.5, 0.2, 0)) + jar(3.0, -1.7, 0.75) + jar(2.4, -1.8, 0.55)


@model("EastAsia/villa@=1", "works/EastAsia/villa@=1")
def villa():
    """Hall with a veranda and four slopes, a tower room behind, a pine bent over the yard"""
    out = hall(5.6, 2.8, 2.25, 5, (1, 2, 3), 1.5, 0.5, 11, 2.6, 0.95, wide=2.6)
    out += [pole((x, -2.25, 0.3), (x, -2.25, 2.55), 0.10, S.lacquer, sides=L(12, 5, 3), cap=False) for x in (-2.8, -1.4, 1.4, 2.8)]
    t = framed(2.3, 2.2, 1.6, 2, (), foot=False, seed=12, sill=0.3) + swept(2.3, 2.2, 1.65, 0.95, 0.60, 0.3, 0.30, seed=13)
    out += place([paint(box((2.5, 2.4, 4.6), (0, 0, -1.0), S.lime), dirty(3.4, 14))] + place(gallery(2.3, 2.2, 0, 0.45) + t, (0, 0, 3.6)), (1.9, 2.6, 0))
    return out + pine(-3.4, -1.3, 3.0, 3) + person(0.6, -3.0, 200, M.linen)


def pine(x, y, h=3.0, seed=1, z=0.0):
    """Bent trunk, clouds of needles one above the other"""
    rnd = random.Random(seed)
    lean = rnd.uniform(0.25, 0.5) * rnd.choice((1, -1))
    out = [pole((x, y, z - 0.3), (x + lean * h * 0.5, y, z + h * 0.55), h * 0.045, M.bark, h * 0.035, sides=L(10, 5, 3), bend=h * 0.06), pole((x + lean * h * 0.5, y, z + h * 0.53), (x + lean * h * 0.2, y, z + h * 0.95), h * 0.035, M.bark, h * 0.02, sides=L(10, 4, 3))]
    for px, pz, r in ((lean * 1.0, 0.55, 0.30), (-lean * 0.3, 0.72, 0.26), (lean * 0.5, 0.95, 0.24)) + (((lean * 0.1, 0.86, 0.18),) if L.fine else ()):
        b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=L(3, 2, 1), radius=1.0)
        for v in b.verts: v.co = Vector((v.co.x * r * h, v.co.y * r * h * 0.9, v.co.z * r * h * 0.34))
        c = from_bmesh(b, "needles", S.cypress, True); lumps(c, h * 0.05, h * 0.16, seed); paint(c, lambda p, n: 0.72 + 0.5 * max(0, n.z) + 0.2 * speckle(p, 0.4, seed))
        out.append(move(c, (x + px * h * 0.55, y + rnd.uniform(-0.1, 0.1) * h, z + pz * h)))
    return out


import bmesh      # noqa: E402


@model("EastAsia/row@=1")
def row():
    """Street of shops with living rooms over them"""
    out = []
    for i, (x, w, two) in enumerate(((-2.9, 2.7, False), (0.0, 3.0, True), (2.95, 2.8, False))):
        front = [hole(q * w * 0.24, 0.05, w * 0.40, 1.45, "shop") for q in (-1, 1)]
        t = shell(w, 2.8, 1.95, S.lime, front, (), (), (), trim=S.lacquer, seed=20 + i) + [pole((q * w / 2, -1.42, 0), (q * w / 2, -1.42, 1.95), 0.10, S.lacquer, sides=L(12, 5, 3), cap=False) for q in (-1, 0, 1)]
        if two: t += skirt(w, 2.8, 1.85, 0.6, 0.32, 23) + place(framed(w - 0.2, 2.5, 1.45, 3, (), foot=False, seed=24, sill=0.3), (0, 0, 2.05)) + swept(w - 0.2, 2.5, 3.55, 1.0, 0.55, 4.2, 0.2, seed=25, wall=S.lime)
        else: t += swept(w, 2.8, 2.0, 1.1, 0.60, w + 0.5, 0.18, seed=26 + i, wall=S.lime)
        out += place(t, (x, 0, 0))
        if L.fine:
            out += [box((w * 0.34, 0.5, 0.62), (x - w * 0.24, -1.75, 0), M.oak, 0.03)] + basket(x + w * 0.24, -1.85, 0.30, 0, (M.grain, S.red, S.green)[i]) + basket(x - w * 0.30, -1.75, 0.2, 0.62, (S.red, M.grain, S.ochre)[i]) + banner(x + w * 0.02, -1.62, 1.85, 0.42, 1.1, (M.cloth, M.cloth2, S.red)[i])
            out += slight([lathe([(0.0, 0), (0.15, 0.08), (0.17, 0.2), (0.13, 0.34), (0, 0.38)], S.red, L(16, 6, 4), "lantern", (x + q * w * 0.40, -1.72, 1.42)) for q in (1, -1)])
    return out + person(-1.3, -2.4, 30, S.blue) + person(3.3, -2.5, 200, M.linen)


@model("EastAsia/courtyard@=1")
def courtyard():
    """Halls on four sides of a court on one axis: gate, wings, the main hall raised at the back"""
    yard = box((8.8, 8.2, 1.0), (0, 0, -0.95), S.floor); paint(yard, lambda p, n: 1 + 0.14 * speckle(p, 1.3, 31))
    out = [yard] + place(hall(5.6, 2.4, 2.2, 5, (1, 2, 3), 1.35, 0.45, 32, 3.4, 0.75, wide=2.4), (0, 2.5, 0))
    for s in (1, -1): out += place(hall(4.0, 1.9, 1.85, 3, (1,), 0.85, 0.2, 33 + s, over=0.5, steps=False), (s * 3.1, -0.9, 0), -90 * s)
    for s in (1, -1): out += yard_wall((s * 1.0, -3.75), (s * 4.2, -3.75), 1.5, 36 + s) + yard_wall((s * 4.25, 3.6), (s * 4.25, 1.3), 1.5, 38 + s)
    out += place(framed(1.9, 1.0, 1.85, 1, (0,), seed=40, backs=False, sides=False) + swept(1.9, 1.0, 1.9, 0.6, 0.45, 2.8, 0.2, seed=41, wall=S.lime), (0, -3.75, 0))
    return out + small_tree(-1.0, -1.4, 2.5, seed=42) + jar(1.1, -2.3, 0.65) + person(0.5, -1.0, 20, M.linen)


@model("EastAsia/tenement@=1")
def watchtower():
    """Tower of a great house as the models from tombs show it: four floors, each under eaves of its own, galleries between"""
    out, z = [box((5.0, 4.8, 1.45), (0, 0, -1.0), S.greybrick, 0.05), box((1.6, 0.5, 0.7), (0, -2.55, -0.5), S.chalk, 0.03)], 0.45
    for i, (w, h) in enumerate(((3.7, 2.15), (3.2, 1.75), (2.7, 1.6), (2.2, 1.45))):
        if i: out += gallery(w, w, z, 0.42)
        out += place(framed(w, w, h, 3 if i < 2 else 2, (1,) if i == 0 else (), foot=False, seed=50 + i, sill=0.36, window=(0.8, 0.62)), (0, 0, z)) + place(brackets(w, w, h - 0.15, 3), (0, 0, z))
        z += h
        if i < 3: out += skirt(w, w, z - 0.10, 0.80, 0.42, 54 + i); z += 0.34
    return out + place(swept(2.2, 2.2, 0, 1.05, 0.75, 0.3, 0.36, seed=58), (0, 0, z)) + banner(0, -1.55, z - 0.1, 0.7, 1.2) + jar(2.3, -2.9, 0.7)


W = 10.81


def crenels(w, z, y, material=None, count=8):
    material = material or S.greybrick
    if not L.fine: return [box((w, 0.34, 0.72), (0, y, z), material)]
    return [box((w, 0.34, 0.42), (0, y, z), material)] + [box((w / count * 0.66, 0.34, 0.42), (((i + 0.5) / count - 0.5) * w, y, z + 0.42), material, 0.03) for i in range(count)]


@model("EastAsia/wall@=1")
def wall():
    """Beaten earth faced with grey brick, leaning in, a paved walk behind battlements"""
    h, t = 4.5, 2.5
    out = stones((-W / 2, -t / 2), (W / 2, -t / 2), 0, h, 9, 1.05, S.greybrick, 61, 0.09, 0.03, 0.045, 0.0) + [grid([[Vector((W / 2, t / 2 + 0.3, -1.5)), Vector((-W / 2, t / 2 + 0.3, -1.5))], [Vector((W / 2, t / 2 - 0.1, h)), Vector((-W / 2, t / 2 - 0.1, h))]], S.loess, "back", smooth=False)]
    return within(out + [box((W, t, 0.10), (0, -0.02, h - 0.06), S.slab), box((W, 0.16, 0.22), (0, -t / 2 - 0.02, h - 0.14), S.chalk)] + crenels(W, h, -t / 2 + 0.14), W / 2)


def battered(w, h, rows, seed, batter=0.06, size=1.05): return block_tower(w, h, rows, size, S.greybrick, seed, batter, S.slab, 0.0) + [box((w + 0.16, w + 0.16, 0.18), (0, 0, h - 0.10), S.chalk)]


@model("EastAsia/tower@=1")
def tower():
    out = battered(3.9, 5.0, 9, 65)
    for t in range(4): out += place(crenels(3.9, 5.05, -1.80, count=4), (0, 0, 0), 90 * t)
    return out + place(framed(2.5, 2.5, 1.7, 2, (), foot=False, seed=66, sill=0.34, backs=True) + swept(2.5, 2.5, 1.75, 1.05, 0.80, 0.3, 0.38, seed=67), (0, 0, 5.05))


@model("EastAsia/gate@=1")
def gate():
    """Mass of brick with a vaulted passage, on it a hall of two floors"""
    d, h = 3.6, 5.0
    block = box((10.0, d, h + 1.0), (0, 0, -1.0), S.greybrick, taper=0.965)
    cut = box((3.2, 5.0, 2.0), (0, 0, -0.1), M.dark)
    bow = move(lathe([(0, -2.5), (1.6, -2.5), (1.6, 2.5), (0, 2.5)], M.dark, L(32, 12, 6), "bow"), (0, 0, 1.9), tilt=(90, 0))
    out = [paint(carve(block, cut, bow), lambda p, n: (1 + 0.10 * speckle(p, 1.0, 5)) * (0.8 + 0.2 * min(1, max(0, p.z))))]
    out += crenels(9.7, h, -d / 2 + 0.24, count=10) + [box((9.9, 0.2, 0.2), (0, -d / 2 + 0.02, h - 0.14), S.chalk)]
    if L.fine:
        n = 11
        for i in range(n): a = math.pi * (i + 0.5) / n; out.append(move(box((0.46, 0.20, 0.34), (0, 0, 1.58), S.chalk, 0.03), (0, -d / 2 + 0.02, 1.9), tilt=(0, 90 - math.degrees(a))))
        for s in (1, -1): out.append(box((1.5, 0.12, 3.0), (s * 1.62, 2.2, 0.02), S.lacquer, 0.02, turn=s * 84))
    t = framed(6.6, 2.5, 1.75, 5, (2,), foot=False, seed=71, sill=0.3) + skirt(6.6, 2.5, 1.65, 0.75, 0.38, 72) + place(framed(5.6, 2.0, 1.35, 5, (), foot=False, seed=73, sill=0.28, window=(0.8, 0.62)), (0, 0, 1.95)) + swept(5.6, 2.0, 3.35, 1.25, 0.90, 4.2, 0.40, seed=74)
    out += place(t, (0, 0.2, h + 0.02))
    for s in (1, -1): out += banner(s * 3.5, -d / 2 - 0.08, 4.2, 1.1, 2.4)
    return out


def que(x, y, z=0.0, h=4.4):
    """Gate tower that stands by itself: a pier, a small room, a roof, and a lower one at its side"""
    out = []
    for px, k in ((0, 1.0), (1.25, 0.72)):
        out += place([paint(box((1.3 * k + 0.15, 1.1, h * k), (0, 0, 0), S.loess, taper=0.86), dirty(h, 81)), box((1.5 * k, 1.25, 0.16), (0, 0, h * k), S.lacquer), box((1.25 * k, 1.0, 0.62), (0, 0, h * k + 0.16), S.lime)] + swept(1.25 * k, 1.0, h * k + 0.80, 0.55, 0.50, 0.5, 0.24, seed=82), (px, 0, 0))
    return place(out if x > 0 else place(out, (0, 0, 0), 180), (x, y, z))


@model("EastAsia/palace@=1")
def weiyang():
    """Three terraces of beaten earth on one axis, a hall of two floors on the highest, gate towers standing free, long wings"""
    o, z = [], 0.0
    for i, (w, d, h, y) in enumerate(((23.0, 18.8, 1.0, 0.0), (17.4, 9.6, 1.0, 3.9), (14.6, 7.6, 0.9, 4.3))):
        b = paint(box((w, d, h + 1.0), (0, y, z - 1.0), S.loess if i else S.greybrick, 0.05, taper=0.985), dirty(h, 85 + i, 0.4, 0.2)); o.append(b)
        o += [box((w + 0.05, d + 0.05, 0.16), (0, y, z + h - 0.13), S.chalk, 0.04), paint(box((w - 0.6, d - 0.6, 0.05), (0, y, z + h), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 2.0, 7))]
        if L.fine and i:
            n = 14 if i == 1 else 12            # railing along the edge
            for s in (1, -1):
                a, e = s * 1.9, s * (w / 2 - 0.15); yy = y - d / 2 + 0.15
                o += [box((abs(e - a), 0.08, 0.10), ((a + e) / 2, yy, z + h + 0.52), S.chalk)] + [box((0.13, 0.13, 0.62), (a + (e - a) * k / (n // 3), yy, z + h), S.chalk) for k in range(n // 3 + 1)]
        z += h
    o += flight(5.0, 1.0, 4, -9.4, 0.36, S.chalk) + place(flight(3.4, 1.9, 8, 0.5, 0.34, S.chalk), (0, 0, 1.0))
    t = framed(11.6, 5.0, 2.7, 7, (2, 3, 4), foot=False, seed=90, window=(1.1, 1.0)) + posts(line((-6.6, -3.6), (6.6, -3.6), 8 if L.fine else 4), 2.55, 0.17, S.lacquer, sides=L(16, 7, 3)) + [box((13.6, 0.24, 0.30), (0, -3.6, 2.5), S.lacquer)]
    t += skirt(11.6, 5.0, 2.45, 1.75, 0.75, 91, 0.35) + place(framed(9.6, 3.8, 1.9, 7, (), foot=False, seed=92, sill=0.28, window=(1.0, 0.85)) + gallery(9.6, 3.8, 0.0, 0.5) + brackets(9.6, 3.8, 1.75, 8, out=0.6), (0, 0, 3.15)) + swept(9.6, 3.8, 5.15, 2.3, 1.35, 7.4, 0.55, seed=93)
    for x in (-4.7, -1.6, 1.6, 4.7): t += banner(x, -3.78, 2.45, 0.85, 1.7, M.cloth if abs(x) > 2 else M.cloth2)
    o += place(t, (0, 4.6, z))
    for s in (1, -1):
        with Plain(): o += place(hall(7.2, 2.3, 2.1, 5, (1, 3), 1.15, 0.3, 95 + s, 5.2, 0.7), (s * 9.4, -3.0, 1.0), -90 * s) + que(s * 3.9, -7.6, 1.0, 3.9) + place(standard(0, 0, 7.6, 1.2, 2.8), (s * 2.5, -8.5, 1.0)) + pine(s * 6.0, -1.9, 3.0, 97 + s, 1.0)
        o += [lathe([(0.42, 0.0), (0.30, 0.25), (0.46, 0.55), (0.52, 0.85), (0.42, 0.88)], M.bronze, L(24, 9, 5), "vessel", (s * 1.9, -3.6, 1.0))]
    for x, y, a, m in ((-1.2, -5.6, 60, S.red), (1.1, -6.2, 250, S.blue), (-3.4, -4.4, 140, M.linen), (3.6, -5.0, 30, M.linen)): o += person(x, y, a, m, z=1.0)
    return o


@model("EastAsia/temple@=1")
def bright_hall():
    """Round upper room over a square hall on a terrace, for the rites of heaven"""
    o = [paint(box((9.4, 9.4, 1.9), (0, 0, -1.0), S.loess, 0.05, taper=0.985), dirty(0.9, 101, 0.4, 0.2)), box((9.5, 9.5, 0.16), (0, 0, 0.78), S.chalk, 0.04), paint(box((9.0, 9.0, 0.05), (0, 0, 0.90), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 2.0, 7))]
    for t in range(4): o += place(flight(2.2, 0.9, 3, -4.7, 0.30, S.chalk), (0, 0, 0), 90 * t)
    t = framed(5.2, 5.2, 2.15, 3, (1,), foot=False, seed=102) + swept(5.2, 5.2, 2.15, 1.5, 1.05, 0.3, 0.34, seed=103)
    for q in range(4): t += place(posts(line((-2.95, -3.35), (2.95, -3.35), 4 if L.fine else 2), 2.05, 0.13, S.lacquer, sides=L(14, 6, 3)), (0, 0, 0), 90 * q)
    n = L(40, 14, 8)
    t += [lathe([(1.85, 2.5), (1.85, 4.6)], S.lime, n, "drum"), lathe([(1.93, 3.0), (1.93, 3.14)], S.lacquer, n, "ring"), lathe([(1.93, 4.25), (1.93, 4.42)], S.lacquer, n, "ring")]
    if L.fine: t += slight([box((0.55, 0.06, 0.85), (0, -1.86, 3.2), S.lattice)][0:0] + [p for k in range(8) for p in place([box((0.62, 0.07, 0.85), (0, -1.80, 3.25), M.dark), box((0.10, 0.12, 2.0), (0.62, -1.78, 2.55), S.lacquer)], (0, 0, 0), 45 * k)])
    roof_ = lathe([(1.6, 4.55), (2.85, 4.38), (2.85, 4.52), (1.75, 5.15), (0.9, 5.75), (0.25, 6.3), (0, 6.35)], S.greytile, n, "round roof"); o_ = [roof_]
    if L.high: o_ += [pole((math.cos(a) * r0, math.sin(a) * r0, z0 + 0.03), (math.cos(a) * r1, math.sin(a) * r1, z1 + 0.03), 0.07, S.greytile, sides=8, cap=False) for k in range(44) for a in [2 * math.pi * k / 44] for (r0, z0), (r1, z1) in (((2.85, 4.52), (1.75, 5.15)), ((1.75, 5.15), (0.9, 5.75)))]
    t += o_ + [lathe([(0.20, 6.2), (0.34, 6.45), (0.14, 6.75), (0.20, 6.9), (0, 7.2)], S.gold, L(20, 8, 5), "jewel")]
    for s in (1, -1): t += banner(s * 1.5, -4.0, 2.2, 0.7, 1.5)
    return o + place(t, (0, 0, 0.92)) + [lathe([(0.5, 0.0), (0.36, 0.2), (0.55, 0.6), (0.62, 0.95), (0.5, 0.98)], M.bronze, L(24, 9, 5), "vessel", (0, -5.9, 0))] + person(-1.3, -5.9, 90, M.linen) + person(1.4, -5.6, 250, S.red)


@model("EastAsia/market@=1")
def market():
    """Square with a drum tower in its middle from which the hours of trade are called"""
    o = [paint(box((9.8, 7.8, 1.0), (0, 0, -0.95), S.floor), lambda p, n: 1 + 0.14 * speckle(p, 1.3, 111))]
    o += place(hall(8.8, 2.0, 2.0, 7, (0, 2, 4, 6), 1.0, 0.2, 112, over=0.6, steps=False), (0, 2.6, 0))
    t = [paint(box((2.5, 2.5, 2.2), (0, 0, 0), S.greybrick, taper=0.92), dirty(2.2, 113))] + place(gallery(1.9, 1.9, 0, 0.35) + posts([(a * 0.85, b * 0.85) for a in (1, -1) for b in (1, -1)], 1.5, 0.10, S.lacquer, sides=L(12, 5, 3)) + [move(lathe([(0.0, -0.45), (0.42, -0.42), (0.50, 0), (0.42, 0.42), (0, 0.45)], S.red, L(24, 10, 6), "drum"), (0, 0, 0.75), tilt=(90, 0))] + swept(1.8, 1.8, 1.5, 0.9, 0.65, 0.3, 0.32, seed=114), (0, 0, 2.25))
    o += place(t, (0, -0.7, 0))
    for i, (x, y) in enumerate(((-3.6, 0.2), (-3.2, -2.4), (3.5, 0.1), (3.3, -2.5), (0.2, -3.1))):
        o += awning(x, y, 0.05, 1.9, 1.3, 1.65, (M.cloth, M.linen, S.red, M.cloth2, S.blue)[i])
        if L.fine: o += [box((1.4, 0.55, 0.55), (x, y, 0.05), M.oak)] + [q for j in range(3) for q in basket(x - 0.45 + 0.45 * j, y, 0.20, 0.6, (M.grain, S.red, S.green)[(i + j) % 3])]
    return o + person(-1.9, -1.6, 30, S.blue) + person(1.8, -1.9, 200, M.linen) + person(-2.0, 0.9, 100, M.wool)


@model("works/EastAsia/post@=1")
def post():
    """The same out in the country, where houses and gardens of its own stand around it: with less carving"""
    with Plain(): return market()


@model("EastAsia/library@=1")
def library():
    """Stone chamber against fire below, a reading room with open galleries above"""
    o = [box((6.6, 5.2, 1.6), (0, 0, -1.0), S.greybrick, 0.05)] + flight(2.0, 0.6, 2, -2.6, 0.32, S.chalk)
    t = shell(5.4, 3.8, 2.1, S.greybrick, [hole(0, 0.03, 1.0, 1.65, "door"), hole(-1.8, 1.0, 0.45, 0.5), hole(1.8, 1.0, 0.45, 0.5)], trim=S.chalk, foot=False, seed=121, batter=0.02)
    t += gallery(4.9, 3.3, 2.25, 0.55) + place(framed(4.7, 3.1, 1.75, 4, (), foot=False, seed=122, sill=0.22, window=(0.95, 0.95)), (0, 0, 2.25)) + place(brackets(4.7, 3.1, 1.6, 5), (0, 0, 2.25)) + swept(4.7, 3.1, 4.1, 1.5, 1.0, 2.6, 0.44, seed=123)
    return o + place(t, (0, 0.1, 0.6)) + pine(-3.9, -1.6, 2.8, 124) + person(1.5, -3.3, 200, S.blue) + banner(0, -2.34, 2.72, 0.9, 0.55)


@model("EastAsia/granary@=1")
def granary():
    """Round stores of earth under caps of thatch and tiles, one on posts"""
    o = []
    for x, y, r, h, k in ((-2.0, 0.6, 1.35, 2.5, 1), (0.95, 1.1, 1.2, 2.2, 2), (-0.45, -1.35, 1.0, 1.9, 3)):
        n = L(40, 12, 7)
        body = lathe([(r * 1.12, -0.5), (r * 1.12, 0.28), (r, 0.30), (r * 1.03, h * 0.6), (r * 0.97, h)], S.lime, n, "silo", (x, y, 0)); o.append(paint(body, dirty(h, 130 + k)))
        cap = lathe([(r * 1.35, h - 0.14), (r * 1.35, h), (r * 0.72, h + 0.48), (r * 0.2, h + 0.98), (0, h + 1.02)], S.greytile, n, "cap", (x, y, 0), smooth=False); o.append(cap)
        if L.high: o += [pole((x + math.cos(a) * r * 1.35, y + math.sin(a) * r * 1.35, h + 0.03), (x + math.cos(a) * r * 0.72, y + math.sin(a) * r * 0.72, h + 0.51), 0.06, S.greytile, sides=8, cap=False) for i in range(24) for a in [2 * math.pi * i / 24]]
        o.append(figure(x, y, h + 0.95, 0.5, S.greyridge)[0])
        if L.fine: o += [box((0.62, 0.16, 0.7), (x, y - r * 1.0, h * 0.42), M.oak)] + [box((0.72, 0.20, 0.10), (x, y - r * 1.0, h * 0.42 + 0.7), S.lacquer)]
    t = framed(2.4, 2.4, 1.6, 2, (0,), foot=False, seed=135, sides=False) + swept(2.4, 2.4, 1.65, 0.95, 0.65, 0.3, 0.3, seed=136)
    o += place([pole((a * 0.95, b * 0.95, -0.5), (a * 0.95, b * 0.95, 1.0), 0.14, M.oak, sides=L(10, 5, 3)) for a in (1, -1) for b in (1, -1)] + [box((2.7, 2.7, 0.16), (0, 0, 0.95), M.oak)] + place(t, (0, 0, 1.1)), (3.1, -1.1, 0))
    return o + basket(0.9, -2.6, 0.3) + basket(1.4, -2.9, 0.25) + person(-1.9, -2.2, 60, M.wool)


@model("works/EastAsia/barn@=1")
def farm():
    o = [paint(box((8.4, 6.6, 1.0), (0, 0, -0.94), S.floor), lambda p, n: 1 + 0.16 * speckle(p, 1.3, 15))]
    o += place(hall(5.6, 2.3, 1.95, 4, (1,), 1.05, 0.2, 141, over=0.6, steps=False), (-0.8, 2.0, 0)) + place(hall(3.4, 2.0, 1.7, 2, (0,), 0.85, 0.15, 142, over=0.5, steps=False), (-3.0, -1.1, 0), 90)
    o += [lathe([(1.0, 0.05), (1.05, 0.4), (1.0, 1.6)], S.palmmat, L(36, 12, 7), "crib", (2.9, 1.7, 0))] + [lathe([(1.35, 1.5), (0.7, 2.05), (0, 2.5)], S.straw if False else M.straw, L(36, 12, 7), "cap", (2.9, 1.7, 0))]
    o += stack(3.1, -1.2, 0.75, 1.5, 5) + [lathe([(0.8, 0), (0.8, 0.3), (0.3, 0.32), (0.3, 0.7), (0, 0.72)], S.chalk, L(28, 11, 6), "mill", (0.9, -1.3, 0.05), smooth=False)]
    return o + yard_wall((-3.9, -3.0), (-0.8, -3.0), 1.1, 144) + yard_wall((0.9, -3.0), (4.0, -3.0), 1.1, 145) + person(0.1, 0.2, 200, M.wool) + basket(1.9, -2.0, 0.3)


@model("works/EastAsia/byre@=1")
def stable():
    import yards
    o = [paint(box((7.4, 5.0, 1.0), (0, 0, -0.94), S.floor), lambda p, n: 1 + 0.16 * speckle(p, 1.3, 16))]
    body = shell(6.8, 2.2, 1.9, S.lime, [hole(((i + 0.5) / 4 - 0.5) * 6.8, 0.02, 1.25, 1.45, "shop") for i in range(4)], seed=151) + [pole(((i / 4 - 0.5) * 6.8, -1.12, 0), ((i / 4 - 0.5) * 6.8, -1.12, 1.9), 0.11, M.oak, sides=L(10, 5, 3), cap=False) for i in range(5)]
    o += place(body + swept(6.8, 2.2, 1.95, 0.95, 0.65, 8.1, 0.18, seed=152, wall=S.lime), (0, 1.35, 0))
    return o + yards.beast("ox", -0.4, -1.3, 75) + yards.beast("ox", 1.9, -1.2, 105) + stack(-2.9, -1.5, 0.65, 1.3, 6) + [box((1.8, 0.45, 0.4), (0.8, -2.05, 0.05), S.greybrick, 0.05), box((1.55, 0.26, 0.03), (0.8, -2.05, 0.42), S.water)] + yards.rails([(-3.6, -2.4), (-1.8, -2.4), (-0.2, -2.4)]) + person(3.2, -1.6, 200, M.wool)


@model("works/EastAsia/fort@=1")
def beacon():
    """Square of beaten earth on the frontier with a beacon tower, quarters along the walls"""
    with Plain(): return beacon_()


def beacon_():
    o, q, h = [paint(box((14.6, 14.6, 1.0), (0, 0, -0.94), S.floor), lambda p, n: 1 + 0.16 * speckle(p, 1.6, 17))], 7.1, 2.9
    for t in range(4):
        side = []
        for a, b in (((-q, -1.5), (1.5, q)) if t == 0 else ((-q, q),)):
            long, x = b - a, (a + b) / 2
            side += [paint(box((long, 1.5, h + 1), (x, -q, -1.0), S.loess, taper=0.93), dirty(h, 161 + t)), box((long * 0.95, 0.9, 0.06), (x, -q + 0.1, h), S.floor)] + place(crenels(long * 0.96, h, -q - 0.52, S.loess, max(2, int(long / 2.6))), (x, 0, 0))
        o += place(side, (0, 0, 0), 90 * t)
    def post_(x, y, hh, w=2.3):
        return place([paint(box((w, w, hh + 1), (0, 0, -1.0), S.loess, taper=0.86), dirty(hh, 166)), box((w * 0.95, w * 0.95, 0.14), (0, 0, hh), M.oak)] + framed(w * 0.66, w * 0.66, 1.1, 1, (), foot=False, seed=167, z=hh + 0.12, sill=0.25, backs=False) + swept(w * 0.66, w * 0.66, hh + 1.25, 0.62, 0.5, 0.2, 0.26, seed=168), (x, y, 0))
    for x in (1, -1):
        o += post_(x * 6.9, 6.9, 3.9) + post_(x * 6.9, -6.9, 3.9)
        o += place([paint(box((1.3, 1.9, 4.0 + 1), (0, 0, -1.0), S.loess, taper=0.9), dirty(4, 169))], (x * 2.1, -q, 0))
    o += place(framed(4.4, 1.5, 1.25, 3, (), foot=False, seed=170, sill=0.25) + swept(4.4, 1.5, 1.3, 0.85, 0.6, 3.6, 0.3, seed=171), (0, -q, 3.95)) + [box((4.9, 1.8, 0.16), (0, -q, 3.85), M.oak)]
    o += place([paint(box((3.2, 3.2, 6.4), (0, 0, -1.0), S.loess, taper=0.78), dirty(5.4, 172)), box((2.8, 2.8, 0.16), (0, 0, 5.4), M.oak)] + ([p for t in range(4) for p in place([box((2.7, 0.10, 0.6), (0, -1.32, 5.5), M.oak)], (0, 0, 0), 90 * t)] + [lathe([(0.45, 5.55), (0.55, 5.95), (0.42, 5.98), (0, 5.8)], M.bronze, L(20, 8, 5), "basket"), lathe([(0.34, 5.9), (0.26, 6.3), (0, 7.0)], M.fire, L(14, 6, 4), "fire")] if L.fine else [lathe([(0.45, 5.5), (0, 6.8)], M.fire, 4, "fire")]), (-3.3, 2.9, 0))
    o += place(hall(5.6, 2.3, 1.95, 5, (1, 3), 1.05, 0.2, 173, over=0.6, steps=False), (1.9, 4.6, 0))
    for s in (1, -1): o += place(hall(5.0, 1.9, 1.75, 3, (1,), 0.85, 0.15, 174 + s, over=0.5, steps=False), (s * 5.1, -1.9, 0), -90 * s)
    return o + place(standard(0, 0, 6.8, 1.0, 2.2), (1.6, 0.4, 0)) + person(-0.9, -4.9, 20, S.red) + person(0.9, -4.9, 340, S.red) + person(-1.4, -1.6, 200, M.linen)


if __name__ == "__main__":
    import family
    family.main("han", MODELS)

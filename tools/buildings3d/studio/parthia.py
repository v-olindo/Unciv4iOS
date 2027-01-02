"""Persia and Mesopotamia from the Achaemenids to the Parthians: courts with a vaulted hall open to them, walls with glazed bands and battlements in steps, a hall of columns on a terrace. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
import random
from craft import L, box, carve, face, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle, within
from timber import *
from masonry import *
from storeys import *
from ptolemy import garden_wall

MODELS = {}


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = out_on_the_land(name, make)
        return make
    return register


import masonry      # noqa: E402
masonry.EXTRA.update({"bakedbrick": ("plaster", (1.00, 0.74, 0.50), PLAIN), "palestone": ("ashlar", (0.98, 0.90, 0.78), PLAIN), "column": ("marble", (0.96, 0.90, 0.80), PLAIN), "lapis": ("plaster", (0.17, 0.33, 0.60), PLAIN)})


def mudhouse(w, d, floors=1, **more): return flat_block(w, d, floors, 2.0, trim=M.oak, string=S.turquoise, batter=0.010, wall=S.adobe, size=(0.34, 0.60), **more)


def vault(w, long, z, rise, material=None, seed=1, ends=None):
    """Barrel of bricks over a room whose sides are [w] apart, along y"""
    n, m = L(24, 8, 4), L(12, 3, 1)
    r = [[Vector((math.cos(math.pi * i / n) * -(w / 2 + 0.06), (k / m - 0.5) * long, z + math.sin(math.pi * i / n) * rise)) for i in range(n + 1)] for k in range(m + 1)]
    shell_ = grid(r, material or S.vaultbrick, "vault")
    b = bmesh.new(); b.from_mesh(shell_.data); b.normal_update()
    if sum(f.normal.z for f in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
    b.to_mesh(shell_.data); b.free()
    paint(shell_, lambda p, q: (1 + 0.14 * speckle(p, 1.0, seed)) * (0.92 + (0.10 if L.high and int((p.y + 50) * 4) % 2 else 0.05)))
    return [shell_] + [face([Vector((math.cos(math.pi * i / n) * (w / 2) * s, s * -(long / 2 - 0.02), z + math.sin(math.pi * i / n) * rise * 0.97)) for i in range(n + 1)][::-1], ends or S.adobe) for s in (1, -1)]


import bmesh      # noqa: E402


def stepped(w, z, y=0.0, material=None, count=5, size=1.0):
    """Battlements that rise in steps"""
    material = material or S.turquoise
    if not L.fine: return [box((w, 0.28, 0.55 * size), (0, y, z), material)]
    out = []
    for i in range(count):
        x = ((i + 0.5) / count - 0.5) * w; b = w / count * 0.84
        out += [box((b, 0.28, 0.26 * size), (x, y, z), material), box((b * 0.62, 0.28, 0.26 * size), (x, y, z + 0.25 * size), material), box((b * 0.26, 0.28, 0.24 * size), (x, y, z + 0.50 * size), material)]
    return out


def iwan(w, d, h, span, spring, wall=None, seed=1):
    """Hall under a vault, open to the front, in a tall front of its own with a glazed arch"""
    wall = wall or S.bakedbrick
    body = box((w, d, h + 1.0), (0, 0, -1.0), wall)
    deep = d * 1.5
    cut = box((span, deep, spring + 0.1), (0, -d * 0.25 - deep / 2 + d * 0.5, -0.1), S.ochre)
    bow = move(lathe([(0, -deep / 2), (span / 2, -deep / 2), (span / 2, deep / 2), (0, deep / 2)], S.ochre, L(32, 12, 6), "bow"), (0, -d * 0.25 - deep / 2 + d * 0.5, spring), tilt=(90, 0))
    o = [paint(carve(body, cut, bow), lambda p, n: (1 + 0.10 * speckle(p, 1.0, seed)) * (0.72 if p.y > -d * 0.3 and abs(p.x) < span * 0.55 and p.z < spring + span * 0.55 and n.z < 0.9 else 1.0))]
    if L.fine:
        n = 9
        o += [move(box((span / 2 * 0.50, 0.12, 0.28), (0, 0, span / 2 - 0.02), S.turquoise, 0), (0, -d / 2 - 0.02, spring), tilt=(0, 90 - 180 * (i + 0.5) / n)) for i in range(n)] + [box((0.28, 0.12, spring), (s * (span / 2 + 0.13), -d / 2 - 0.02, 0), S.turquoise) for s in (1, -1)]
        o += [box((w + 0.08, d + 0.08, 0.20), (0, 0, h - 0.34), S.lapis), box((w + 0.10, d + 0.10, 0.10), (0, 0, h - 0.14), S.ochre)]
    return o + stepped(w, h, -d / 2 + 0.14, S.bakedbrick, 5, 0.8)


@model("NearEast/cottage@=1", "works/NearEast/cottage@=1")
def cottage(): return mudhouse(3.9, 3.0, seed=3, bays=2) + jar(2.5, -1.6, 0.75) + jar(2.9, -1.2, 0.55) + oven(-2.6, -0.9, 0.45)


@model("NearEast/house@=1", "works/NearEast/house@=1")
def house():
    return place(mudhouse(3.5, 3.4, 2, seed=5, bays=2, doors=(1,)), (-1.1, 0, 0)) + place(mudhouse(2.3, 2.9, 1, seed=6, bays=1, doors=(), head=False, sides=0), (1.85, 0.2, 0)) + palm(2.6, -1.9, 3.8, 7) + jar(1.3, -1.7, 0.7) + awning(1.9, -2.0, 0, 1.6, 1.0, 1.6, M.cloth)


@model("NearEast/villa@=1", "works/NearEast/villa@=1")
def villa():
    """Main room under a barrel of brick, its front open to a yard, flat rooms at its side"""
    hall = box((3.3, 4.3, 2.9), (0, 0, -1.0), S.adobe); paint(hall, dirty(1.9, 9))
    o = place([hall] + vault(3.1, 4.3, 1.9, 1.35, seed=10) + [box((1.0, 0.1, 1.65), (0, -2.17, 0), M.dark)] + ([box((0.16, 0.16, 1.8), (s * 0.6, -2.2, 0), S.turquoise) for s in (1, -1)] + [box((1.45, 0.18, 0.18), (0, -2.2, 1.68), S.turquoise), box((3.42, 0.14, 0.16), (0, -2.14, 1.86), S.lapis)] if L.fine else []), (-1.6, 0.1, 0))
    return o + place(mudhouse(3.3, 3.2, 1, seed=11, bays=2, doors=(0,)), (1.75, 0.55, 0)) + palm(2.9, -2.2, 4.2, 12) + awning(0.9, -1.9, 0, 1.9, 1.3, 1.6, M.cloth) + basket(0.7, -1.8, 0.28) + person(-0.4, -3.0, 20, M.linen)


@model("NearEast/row@=1")
def row():
    """Bazaar: shops under a row of small domes, rooms over some of them"""
    o = []
    w, n = 8.6, 5
    o += shell(w, 3.1, 2.15, S.adobe, shop_holes(w, n, 1.6), (), (), (), band=None, trim=M.oak, seed=14)
    if L.fine: o += [box((w + 0.1, 3.2, 0.14), (0, 0, 1.92), S.turquoise)]
    for i in range(n):
        x = ((i + 0.5) / n - 0.5) * w
        if i in (1, 4): o += place(mudhouse(1.65, 2.5, 1, seed=15 + i, bays=1, doors=(), sides=0, beams=False, life=False), (x, 0.15, 2.15))
        else:
            dome = lathe([(0.80, 2.13), (0.78, 2.4), (0.62, 2.78), (0.34, 3.05), (0, 3.15)], S.vaultbrick, L(32, 11, 6), "dome", (x, 0.1, 0)); o.append(paint(dome, lambda p, q: 1 + 0.1 * speckle(p, 0.8, 3)))
    return o + shops(w, -1.55, n, 1.85, cloths=(M.cloth, S.palmmat, M.cloth2, S.red, M.linen)) + person(-0.9, -3.0, 20, M.linen) + person(2.6, -2.9, 200, S.blue)


@model("NearEast/courtyard@=1")
def courtyard():
    """Court with a pool; at its back the hall open under its great arch"""
    yard = box((8.8, 8.2, 1.0), (0, 0, -0.95), S.slab); o = [paint(yard, lambda p, n: 1 + 0.12 * speckle(p, 1.3, 21))]
    o += place(iwan(3.5, 2.6, 4.1, 2.0, 1.75, seed=22), (0, 2.6, 0))
    for s in (1, -1): o += place(mudhouse(2.5, 2.4, 1, seed=23 + s, bays=1, doors=(0,), sides=0, head=False), (s * 3.05, 2.6, 0)) + place(mudhouse(4.5, 1.9, 1, seed=25 + s, bays=3, doors=(1,), sides=0, head=False), (s * 3.35, -0.95, 0), -90 * s)
    o += garden_wall((-4.2, -3.7), (-0.8, -3.7), 1.5, S.adobe) + garden_wall((0.8, -3.7), (4.2, -3.7), 1.5, S.adobe) + [box((0.4, 0.5, 2.1), (s * 0.85, -3.7, 0), S.bakedbrick, 0.03) for s in (1, -1)] + [box((2.1, 0.5, 0.3), (0, -3.7, 2.0), S.turquoise, 0.03)]
    return o + pool(0, -0.5, 2.0, 1.1, 0.05, lip=0.18) + palm(-1.5, -2.5, 3.9, 27, 0.05) + person(1.2, -2.2, 330, M.linen)


@model("NearEast/tenement@=1")
def tenement():
    """High house of three floors, a wind tower on its roof"""
    o = mudhouse(5.0, 4.0, 3, seed=31, bays=3, doors=(1,), sides=2, head=False)
    t = shell(1.3, 1.3, 2.3, S.adobe, *[[hole(x, 1.25, 0.24, 0.8, "slit") for x in (-0.3, 0.3)]] * 4, foot=False, seed=32) + [box((1.5, 1.5, 0.16), (0, 0, 2.3), S.turquoise)]
    return o + place(t, (1.55, 1.05, 6.05)) + place(mudhouse(2.1, 2.7, 1, seed=33, bays=1, doors=(0,), sides=0, head=False), (3.35, 0.4, 0)) + awning(-0.9, -2.6, 0, 2.2, 1.2, 1.6, M.cloth) + jar(0.9, -2.3, 0.75) + basket(-1.0, -2.5, 0.3)


W = 10.81


def brickwall(w, h, t, seed=1, z0=0.0, tiles=True, piers=3):
    """Wall of baked brick with flat piers, above it a band of glazed bricks with rosettes"""
    b = box((w, t, h + 1.5), (0, 0, -1.5), S.bakedbrick); paint(b, dirty(h, seed, 0.7, 0.24))
    o = [b]
    if L.fine:
        o += [box((w / piers * 0.34, 0.24, h - 0.9 + 1.0), (((i + 0.5) / piers - 0.5) * w, -t / 2 - 0.08, -1.0), S.bakedbrick) for i in range(piers)]
        if tiles: o += [box((w, 0.10, 0.62), (0, -t / 2 - 0.03, h - 0.85), S.lapis), box((w, 0.12, 0.09), (0, -t / 2 - 0.04, h - 0.95), S.ochre), box((w, 0.12, 0.09), (0, -t / 2 - 0.04, h - 0.24), S.ochre)] + slight([box((0.28, 0.06, 0.28), (((i + 0.5) / (piers * 4) - 0.5) * w, -t / 2 - 0.09, h - 0.70), S.cream, turn=0, tilt=(0, 45)) for i in range(piers * 4)])
    elif tiles: o += [face([(-w / 2, -t / 2 - 0.03, h - 0.95), (w / 2, -t / 2 - 0.03, h - 0.95), (w / 2, -t / 2 - 0.03, h - 0.2), (-w / 2, -t / 2 - 0.03, h - 0.2)], S.lapis)]
    return o


@model("NearEast/wall@=1")
def wall():
    h, t = 4.9, 2.2
    return within(brickwall(W, h, t, 41) + [box((W, t, 0.06), (0, 0, h), S.slab)] + stepped(W, h + 0.05, -t / 2 + 0.16, S.turquoise, 7), W / 2)


def turret(w, h, seed):
    o = [paint(box((w, w, h + 1.5), (0, 0, -1.5), S.bakedbrick), dirty(h, seed, 0.7, 0.24)), box((w - 0.1, w - 0.1, 0.06), (0, 0, h), S.slab)]
    for t in range(4):
        side = stepped(w, h + 0.05, -w / 2 + 0.16, S.turquoise, 3) if t % 2 == 0 else stepped(w - 0.6, h + 0.05, -w / 2 + 0.16, S.turquoise, 2)
        if L.fine: side += [box((w + 0.06, 0.10, 0.66), (0, -w / 2 - 0.02, h - 0.95), S.lapis), box((w + 0.10, 0.10, 0.10), (0, -w / 2 - 0.04, h - 1.05), S.ochre), box((w + 0.10, 0.10, 0.10), (0, -w / 2 - 0.04, h - 0.30), S.ochre)] + [box((0.26, 0.10, 1.0), (x, -w / 2 - 0.01, h * 0.48), M.dark) for x in (-w * 0.22, w * 0.22)] + [box((w * 0.16, 0.16, h - 1.1), (s * w * 0.42, -w / 2 - 0.03, 0), S.bakedbrick) for s in (1, -1)]
        else: side += [face([(-w / 2, -w / 2 - 0.03, h - 0.95), (w / 2, -w / 2 - 0.03, h - 0.95), (w / 2, -w / 2 - 0.03, h - 0.3), (-w / 2, -w / 2 - 0.03, h - 0.3)], S.lapis)]
        o += place(side, (0, 0, 0), 90 * t)
    return o


@model("NearEast/tower@=1")
def tower(): return turret(3.6, 6.4, 45)


def striding(x, y, z, k=1.0, flip=1, material=None):
    """Lion or bull in glazed brick, walking along a wall"""
    material = material or S.ochre
    parts = [box((1.05, 0.08, 0.34), (0, 0, 0.34), material), box((0.32, 0.09, 0.34), (0.60, 0, 0.55), material), box((0.07, 0.07, 0.42), (-0.60, 0, 0.45), material, tilt=(0, -28))] + [box((0.11, 0.08, 0.40), (q, 0, 0), material, tilt=(0, r)) for q, r in ((-0.44, 8), (-0.22, -8), (0.24, 8), (0.46, -8))]
    return slight(place(parts, (0, 0, 0), 0, (k * flip, k, k)) if False else [move(p, (x, y, z), size=(k, 1.0, k)) for p in parts]) if L.fine else []


@model("NearEast/gate@=1")
def gate():
    """Gate in glazed blue between two towers, beasts walking on it in yellow and white"""
    o = []
    for s in (1, -1): o += place(turret(3.3, 6.3, 50 + s) + ([box((2.2, 0.08, 3.2), (0, -1.68, 1.0), S.lapis)] + striding(0, -1.74, 1.35, 1.35) + striding(0, -1.74, 2.75, 1.35, material=S.cream) if L.fine else [face([(-1.1, -1.69, 1.0), (1.1, -1.69, 1.0), (1.1, -1.69, 4.2), (-1.1, -1.69, 4.2)], S.lapis)]) + banner(0, -1.82, 5.1, 0.9, 0.9), (s * 3.42, 0, 0))
    block = box((3.8, 2.4, 5.4), (0, 0, 0), S.bakedbrick)
    cut = box((3.2, 4.0, 2.05), (0, 0, -0.1), S.lapis)
    bow = move(lathe([(0, -2.0), (1.6, -2.0), (1.6, 2.0), (0, 2.0)], S.lapis, L(32, 12, 6), "bow"), (0, 0, 1.95), tilt=(90, 0))
    o.append(paint(carve(block, cut, bow), lambda p, n: 1 + 0.10 * speckle(p, 1.0, 5)))
    if L.fine:
        n = 11
        o += [move(box((0.48, 0.14, 0.36), (0, 0, 1.58), S.ochre), (0, -1.20, 1.95), tilt=(0, 90 - 180 * (i + 0.5) / n)) for i in range(n)] + [box((3.5, 0.12, 0.66), (0, -1.20, 4.35), S.lapis)] + slight([box((0.28, 0.06, 0.28), (x, -1.27, 4.52), S.cream, tilt=(0, 45)) for x in (-1.2, -0.6, 0, 0.6, 1.2)]) + [box((1.5, 0.12, 3.2), (s * 1.62, 1.9, 0.02), M.oak, 0.02, turn=s * 84) for s in (1, -1)]
    return o + stepped(3.4, 5.4, -1.05, S.turquoise, 3)


@model("NearEast/palace@=1")
def apadana():
    """Square hall on a high terrace with a double stair, porches of slender columns on three sides, towers at the corners, a garden on its roof"""
    w, d, lift = 22.8, 18.6, 2.3
    o, c = [], [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    for i in range(4): o += stones(c[i], c[(i + 1) % 4], 0, lift - 0.25, 2, 2.4, S.palestone, 61 + i, 0.01, 0.03, 0.05, 0.01, corner=True)
    o += [box((w + 0.3, d + 0.3, 0.26), (0, 0, lift - 0.25), S.palestone, 0.05), paint(box((w - 0.5, d - 0.5, 0.05), (0, 0, lift), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 2.0, 7))]
    steps = L(12, 9, 3)
    for s in (1, -1): o += [box((3.6 / steps + 0.02, 1.5, lift * (i + 1) / steps + 1.0), (s * (5.6 - 3.6 * (i + 0.5) / steps), -d / 2 - 0.85, -1.0), S.palestone) for i in range(steps)]
    o += [box((4.05, 1.5, lift + 1.0), (0, -d / 2 - 0.85, -1.0), S.palestone, 0.04)]
    if L.fine: o += slight([p for i in range(9) for p in (box((0.22, 0.06, 0.85), (-1.7 + i * 0.425, -d / 2 - 1.62, 0.55), (S.ochre, S.cream, S.red)[i % 3]), box((0.16, 0.06, 0.18), (-1.7 + i * 0.425, -d / 2 - 1.62, 1.42), M.skin))])
    t, hw, h = [], 9.2, 5.4
    hall = paint(box((hw, hw, h), (0, 0, 0), S.bakedbrick), dirty(h, 65, 0.6, 0.2)); t.append(hall)
    t += [box((hw + 0.1, hw + 0.1, 0.55), (0, 0, h - 1.0), S.lapis), box((hw + 0.14, hw + 0.14, 0.12), (0, 0, h - 1.12), S.ochre), box((hw + 0.14, hw + 0.14, 0.12), (0, 0, h - 0.45), S.ochre)] + parapet(hw, hw, h, 0.5, 0.3, S.bakedbrick)
    for q in (0, 90, -90):
        side = []
        for k, y in enumerate((-hw / 2 - 2.5, -hw / 2 - 1.1)): side += [x for px, py in line((-3.9, y), (3.9, y), 6 if L.fine else 3) for x in tall_column(px, py, h - 0.55)] if L.fine or k == 0 else []
        side += [box((hw + 0.2, 2.9, 0.34), (0, -hw / 2 - 1.5, h - 0.55), S.cedar, 0.04), box((hw + 0.4, 3.05, 0.16), (0, -hw / 2 - 1.5, h - 0.22), S.ochre)] + [box((1.5, 0.12, 3.1), (0, -hw / 2 - 0.04, 0), M.dark)] + ([box((0.3, 0.2, 3.4), (s * 0.92, -hw / 2 - 0.08, 0), S.lapis) for s in (1, -1)] + [box((2.2, 0.22, 0.3), (0, -hw / 2 - 0.08, 3.2), S.lapis)] if L.fine else [])
        if q == 0 or L.fine: side += [b for x in (-2.35, 0.0, 2.35) for b in banner(x, -hw / 2 - 3.0, h - 0.6, 0.9, 2.0, M.cloth if x else M.cloth2)] if q == 0 else []
        t += place(side, (0, 0, 0), q)
    for a in (1, -1):
        for b in (1, -1): t += place(corner(2.6, h + 0.9, 66), (a * (hw / 2 + 1.35), b * (hw / 2 + 1.35), 0))
    t += awning(2.0, 1.6, h + 0.05, 3.0, 2.6, 1.7, M.cloth, 0.3) + pool(-1.4, -0.6, 1.8, 1.0, h + 0.03, lip=0.16)
    for x, y, k in ((-3.3, 2.9, 1), (-3.3, 0.3, 2), (-0.4, 3.1, 3), (3.3, -2.9, 4)): t += small_tree(x, y, 1.9, h + 0.05, 67 + k)
    o += place(t, (0, 2.5, lift))
    u = []
    for s in (1, -1):
        u += place(mudhouse(5.4, 2.1, 1, seed=71 + s, bays=3, doors=(1,), sides=0, life=False, head=False), (s * 9.5, -4.6, 0), -90 * s) + place(standard(0, 0, 8.2, 1.3, 3.0), (s * 4.3, -7.9, 0)) + bull(s * 2.6, -7.2, 0)
        for i in range(2): u += cypress(s * (6.0 + 0.0 * i), -5.0 - i * 1.9, 2.9, 73 + i)
    for x, y, a, m in ((-1.2, -6.4, 60, M.linen), (1.1, -6.9, 250, S.blue), (3.6, -6.0, 140, S.red), (-0.2, -8.2, 20, M.linen)): u += person(x, y, a, m)
    return o + place(u, (0, 0, lift))


masonry.EXTRA["cedar"] = ("planks", (0.66, 0.42, 0.28), PLAIN)


def corner(w, h, seed):
    o = [paint(box((w, w, h), (0, 0, 0), S.bakedbrick), dirty(h, seed, 0.6, 0.2)), box((w + 0.08, w + 0.08, 0.5), (0, 0, h - 0.95), S.lapis), box((w - 0.1, w - 0.1, 0.05), (0, 0, h), S.slab)]
    for t in range(4): o += place(stepped(w if t % 2 == 0 else w - 0.6, h, -w / 2 + 0.15, S.turquoise, 3 if t % 2 == 0 else 2, 0.9) + ([box((0.24, 0.10, 0.9), (0, -w / 2 - 0.01, h * 0.5), M.dark)] if L.fine else []), (0, 0, 0), 90 * t)
    return o


def tall_column(x, y, h):
    """Slender, on a bell, two bulls back to back under the beam"""
    if not L.fine: return [pole((x, y, 0), (x, y, h), 0.17, S.column, sides=4, cap=False)]
    o = [lathe([(0.34, 0), (0.30, 0.25), (0.19, 0.40), (0.16, h - 1.0), (0.24, h - 0.85), (0.20, h - 0.45)], S.column, L(28, 7, 4), "column", (x, y, 0))]
    return o + [box((0.78, 0.26, 0.34), (x, y, h - 0.40), S.column, L(0.06, 0, 0))]


def bull(x, y, z=0.0, turn=0.0):
    """Guardian with a man's head and wings"""
    if not L.fine: return [box((0.9, 1.5, 1.9), (x, y, z), S.palestone)]
    parts = [box((0.95, 1.9, 0.3), (0, 0, 0), S.palestone, 0.04), box((0.62, 1.45, 0.75), (0, 0.10, 0.95), S.palestone, 0.16), box((0.46, 0.46, 0.62), (0, -0.66, 1.60), S.palestone, 0.10), box((0.40, 0.40, 0.34), (0, -0.66, 2.20), S.ochre, 0.05, taper=0.9)]
    parts += [box((0.20, 0.22, 0.72), (a * 0.19, b * 0.52 + 0.08, 0.28), S.palestone, 0.03) for a in (1, -1) for b in (1, -1)] + [box((0.07, 1.15, 0.50), (a * 0.36, 0.30, 1.42), S.ochre, 0.03, tilt=(18, 0)) for a in (1, -1)]
    return place(parts, (x, y, z), turn)


@model("NearEast/temple@=1")
def fire_house():
    """Fire under four arches and a dome, a walled court before it"""
    o = [box((9.0, 9.2, 1.7), (0, 0, -1.0), S.palestone, 0.05), paint(box((8.6, 8.8, 0.05), (0, 0, 0.70), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 2.0, 7))] + flight(2.4, 0.7, 3, -4.6, 0.32, S.palestone)
    w, h = 4.9, 3.5
    body = box((w, w, h), (0, 0, 0), S.bakedbrick)
    for q in (0, 90):
        cut = box((2.3, 7.0, 1.55), (0, 0, -0.1), S.ochre); bow = move(lathe([(0, -3.5), (1.15, -3.5), (1.15, 3.5), (0, 3.5)], S.ochre, L(32, 12, 6), "bow"), (0, 0, 1.45), tilt=(90, 0))
        for p in (cut, bow): move(p, (0, 0, 0), q)
        carve(body, cut, bow)
    t = [paint(body, lambda p, n: (1 + 0.10 * speckle(p, 1.0, 81)) * (0.8 if max(abs(p.x), abs(p.y)) < w / 2 - 0.1 and p.z < 3 else 1))]
    t += [box((w + 0.1, w + 0.1, 0.42), (0, 0, h - 0.62), S.turquoise), box((w + 0.14, w + 0.14, 0.10), (0, 0, h - 0.20), S.ochre)] + [p for q in range(4) for p in place(stepped(w if q % 2 == 0 else w - 0.6, h, -w / 2 + 0.15, S.bakedbrick, 4 if q % 2 == 0 else 3, 0.7), (0, 0, 0), 90 * q)]
    dome = lathe([(2.05, h - 0.05), (2.05, h + 0.35), (2.12, h + 0.38), (1.98, h + 1.0), (1.55, h + 1.7), (0.85, h + 2.2), (0, h + 2.4)], S.vaultbrick, L(48, 16, 9), "dome"); t.append(paint(dome, lambda p, n: 1 + 0.10 * speckle(p, 1.0, 82)))
    t += [lathe([(0.10, h + 2.3), (0.20, h + 2.55), (0.06, h + 2.85), (0, h + 3.1)], S.gold, L(18, 7, 4), "point")] + [lathe([(0.62, 0), (0.50, 0.3), (0.40, 0.75), (0.62, 0.95), (0.55, 1.0), (0, 0.95)], S.palestone, L(24, 9, 5), "altar"), lathe([(0.45, 0.95), (0.32, 1.35), (0, 2.1)], M.fire, L(16, 7, 4), "fire")]
    o += place(t, (0, 1.0, 0.74))
    for s in (1, -1): o += place(garden_wall((s * 4.1, -4.0), (s * 4.1, 4.2), 1.1, S.adobe), (0, 0, 0.7)) + place(garden_wall((s * 1.4, -4.1), (s * 4.0, -4.1), 1.1, S.adobe), (0, 0, 0.7)) + cypress(s * 3.2, -2.7, 2.7, 84 + s, 0.72)
    return o + person(-0.9, -2.9, 30, M.linen, z=0.74) + person(1.0, -3.2, 330, S.red, z=0.74)


@model("NearEast/market@=1")
def caravan():
    """Yard for caravans: an arch, arcades, bales and camels' loads under cloth"""
    o = [paint(box((9.8, 7.8, 1.0), (0, 0, -0.95), S.floor), lambda p, n: 1 + 0.14 * speckle(p, 1.3, 91))]
    o += place(arcade(8.6, 2.5, 1.9, 5, S.adobe, 0.55, seed=92) + [box((8.7, 2.0, 0.14), (0, 0, 2.34), S.turquoise)] + parapet(8.6, 1.9, 2.5, 0.36, 0.22, S.adobe), (0, 2.7, 0)) + place(iwan(2.6, 2.2, 3.7, 1.5, 1.5, seed=93), (0, 2.5, 0))
    for i, (x, y) in enumerate(((-3.4, -0.4), (-1.2, -1.1), (1.3, -0.8), (3.5, -0.3), (-2.4, -2.9), (0.4, -3.0), (3.0, -2.7))):
        o += awning(x, y, 0.05, 1.8, 1.3, 1.65, (M.cloth, S.palmmat, M.cloth2, S.red, S.blue, M.linen, M.cloth)[i])
        if L.fine: o += [q for j in range(3) for q in basket(x - 0.45 + 0.45 * j, y, 0.20, 0.08, (M.grain, S.red, S.green, S.ochre)[(i + j) % 4])]
    if L.fine: o += [box((0.6, 0.42, 0.36), (-4.2, -2.1, 0.05), M.wool, 0.08), box((0.6, 0.42, 0.34), (-4.15, -2.1, 0.40), S.blue, 0.08), box((0.6, 0.42, 0.36), (-4.3, -2.7, 0.05), M.linen, 0.08)]
    return o + palm(4.3, 1.1, 4.2, 94) + person(-2.2, -1.9, 30, M.linen) + person(2.1, -2.0, 200, S.blue)


@model("works/NearEast/post@=1")
def post():
    """The same out in the country, where houses and gardens of its own stand around it: with less carving"""
    with Plain(): return caravan()


@model("NearEast/library@=1")
def library():
    """House of tablets: a front with niches, a hall lit from above"""
    o = [box((7.4, 5.8, 1.5), (0, 0, -1.0), S.palestone, 0.05)] + flight(1.9, 0.5, 2, -2.9, 0.3, S.palestone)
    t = place(shell(6.4, 3.8, 3.0, S.bakedbrick, [hole(0, 0.03, 1.1, 2.0, "door")] + [hole(x, 0.5, 0.6, 1.6, "niche") for x in (-2.3, -1.25, 1.25, 2.3)], (), windows(3.8, 2, 1.6, (0.35, 0.6)), windows(3.8, 2, 1.6, (0.35, 0.6)), trim=S.lapis, foot=False, seed=101) + [box((6.5, 3.9, 0.42), (0, 0, 2.5), S.lapis), box((6.54, 3.94, 0.10), (0, 0, 2.42), S.ochre)] + parapet(6.4, 3.8, 3.0, 0.1, 0.25, S.bakedbrick), (0, 0.5, 0))
    t += place(shell(3.6, 2.0, 1.3, S.adobe, windows(3.6, 4, 0.4, (0.35, 0.6)), windows(3.6, 4, 0.4, (0.35, 0.6)), (), (), foot=False, seed=102) + vault(2.0, 3.6, 1.3, 0.8, seed=103)[:0] + parapet(3.6, 2.0, 1.3, 0.3, 0.2, S.adobe), (0, 0.6, 3.0)) + place(stepped(6.2, 3.1, -1.24, S.turquoise, 7, 0.7), (0, 0, 0))
    for s in (1, -1): t += bull(s * 1.9, -2.2, 0) + cypress(s * 3.3, -2.3, 2.6, 104 + s)
    return o + place(t, (0, 0, 0.5)) + person(0.7, -3.9, 20, M.linen)


@model("NearEast/granary@=1")
def granary():
    """Domed stores side by side on a base of stone"""
    o = [box((7.6, 5.4, 1.35), (0, 0, -1.0), S.palestone, 0.05)]
    for i in range(3):
        for j in range(2):
            x, y = (i - 1) * 2.35, 1.25 - j * 2.4
            b = [paint(box((2.1, 2.1, 1.35), (x, y, 0.35), S.adobe), dirty(1.7, 110 + i)), paint(lathe([(0.98, 1.68), (0.94, 2.1), (0.72, 2.6), (0.38, 2.92), (0, 3.02)], S.vaultbrick, L(36, 12, 7), "dome", (x, y, 0)), lambda p, n: 1 + 0.1 * speckle(p, 0.9, 5))]
            if L.fine: b += [box((0.55, 0.12, 0.95), (x, y - 1.05, 0.4), M.oak), box((2.14, 2.14, 0.12), (x, y, 1.50), S.turquoise)]
            o += b
    return o + jar(-3.2, -3.1, 0.7) + jar(-2.7, -3.3, 0.6) + basket(1.5, -3.2, 0.3) + basket(2.0, -3.4, 0.26) + person(0.3, -3.3, 60, M.linen)


@model("works/NearEast/barn@=1")
def farm():
    o = [paint(box((8.4, 6.8, 1.0), (0, 0, -0.94), S.floor), lambda p, n: 1 + 0.16 * speckle(p, 1.3, 15))]
    o += place(mudhouse(5.2, 2.4, 1, seed=121, bays=3, doors=(1,)), (-1.0, 1.9, 0)) + place([paint(box((2.5, 3.2, 1.8 + 1), (0, 0, -1.0), S.adobe), dirty(1.8, 122))] + vault(2.3, 3.2, 1.8, 1.0, seed=123) + [box((0.95, 0.1, 1.5), (0, -1.62, 0), M.dark)], (2.8, 1.4, 0))
    o += awning(-2.9, -0.9, 0, 2.0, 1.5, 1.7, S.palmmat) + [lathe([(1.25, 0.03), (1.2, 0.14), (0, 0.24)], M.grain, L(36, 14, 8), "floor", (1.9, -1.9, 0))] + palm(-0.5, -2.6, 4.2, 124) + palm(-3.9, 0.6, 3.8, 125)
    return o + person(0.4, -1.6, 40, M.linen) + jar(-3.2, -0.8, 0.6) + jar(-2.7, -0.6, 0.6) + basket(-0.9, 0.3, 0.3)


@model("works/NearEast/byre@=1")
def stable():
    import yards
    o = [paint(box((7.4, 5.0, 1.0), (0, 0, -0.94), S.floor), lambda p, n: 1 + 0.16 * speckle(p, 1.3, 16))]
    o += place(mudhouse(6.8, 2.1, 1, seed=131, front=[hole(((i + 0.5) / 4 - 0.5) * 6.8, 0.02, 1.2, 1.4, "shop") for i in range(4)], sides=0, head=False), (0, 1.4, 0)) + [box((6.9, 1.3, 0.10), (0, -0.1, 1.62), S.palmmat)] + posts(line((-3.2, -0.65), (3.2, -0.65), L(5, 5, 3)), 1.62, 0.09, M.oak, sides=L(10, 5, 3))
    return o + yards.beast("ox", -0.3, -1.6, 75) + yards.beast("goat", 1.5, -1.5, 105) + yards.beast("goat", 2.4, -1.9, 150) + stack(-2.9, -1.7, 0.65, 1.3, 6) + [box((1.8, 0.45, 0.4), (0.8, -2.3, 0.05), S.palestone, 0.05), box((1.55, 0.26, 0.03), (0.8, -2.3, 0.42), S.water)] + person(3.2, -1.9, 200, M.linen)


@model("works/NearEast/fort@=1")
def fort():
    """Fort of the frontier: round towers along walls of brick, an iwan for the commander"""
    with Plain():
        o, q, h = [paint(box((14.4, 14.4, 1.0), (0, 0, -0.94), S.floor), lambda p, n: 1 + 0.16 * speckle(p, 1.6, 17))], 7.0, 3.3
        for t in range(4):
            side = []
            for a, b in (((-q, -1.5), (1.5, q)) if t == 0 else ((-q, q),)):
                long, x = b - a, (a + b) / 2
                side += [paint(box((long, 1.2, h + 1), (x, -q, -1.0), S.bakedbrick), dirty(h, 141 + t))] + place(stepped(long, h, -q - 0.44, S.bakedbrick, max(2, int(long / 2.0)), 0.9), (x, 0, 0)) + ([box((long, 0.08, 0.3), (x, -q - 0.62, h - 0.5), S.turquoise)] if L.fine else [])
            o += place(side, (0, 0, 0), 90 * t)
        def drum(x, y, r, hh):
            n = L(40, 9, 6)
            return [paint(lathe([(r * 1.06, -0.5), (r, 0.3), (r, hh), (0, hh)], S.bakedbrick, n, "drum", (x, y, 0)), dirty(hh, 145)), lathe([(r * 1.03, hh - 0.75), (r * 1.03, hh - 0.35)], S.turquoise, n, "ring", (x, y, 0)), lathe([(r, hh), (r * 1.08, hh + 0.1), (r * 1.08, hh + 0.6), (r * 0.86, hh + 0.6), (r * 0.86, hh + 0.05)], S.bakedbrick, n, "crown", (x, y, 0), smooth=False)]
        for a in (1, -1): o += drum(a * 6.9, 6.9, 1.5, 4.5) + drum(a * 6.9, -6.9, 1.5, 4.5) + drum(a * 2.35, -7.0, 1.05, 4.8) + drum(a * 7.1, 0, 1.0, 3.9)
        o += [box((3.0, 1.2, 1.1), (0, -q, 2.9), S.bakedbrick, 0.03), box((3.0, 1.26, 0.4), (0, -q, 3.2), S.turquoise)] + banner(0, -q - 0.68, 3.2, 1.0, 1.2)
        o += place(iwan(3.4, 2.4, 4.2, 2.0, 1.7, seed=147), (0, 5.0, 0))
        for s in (1, -1): o += place(mudhouse(3.2, 2.0, 1, seed=148 + s, bays=2, doors=(0,), sides=0, head=False, beams=False, life=False), (s * 3.5, 5.1, 0)) + place(mudhouse(5.6, 1.9, 1, seed=150 + s, bays=3, doors=(1,), sides=0, head=False, beams=False, life=False), (s * 5.2, -0.9, 0), -90 * s)
        o += pool(0.9, 0.9, 1.7, 1.2, 0.05, lip=0.2) + palm(-1.9, 1.5, 4.4, 152) + awning(-1.6, -1.8, 0, 2.4, 1.7, 1.7, M.linen)
        return o + place(standard(0, 0, 6.8, 1.0, 2.2), (2.6, -2.4, 0)) + person(-0.9, -4.9, 20, S.red) + person(0.9, -4.9, 340, S.blue) + person(0.2, -0.3, 200, M.linen)


if __name__ == "__main__":
    import family
    family.main("parthia", MODELS)

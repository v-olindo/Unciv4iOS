"""What is done between the houses of a town of the first era, and what stands on its squares. Shared by all peoples. Run as celtic.py."""
from craft import L, add, box, face, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle
import bpy
import bmesh
from timber import *
from masonry import *

MODELS = {}


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = make
        return make
    return register


def trodden(w, d, seed=1, tone=1.0, h=0.06):
    """Patch of bare earth with an uneven rim, a little higher in the middle"""
    n = L(64, 17, 9)
    b = bmesh.new()
    edge = lambda a, k: Vector((math.cos(a) * w / 2 * k * (1 + 0.13 * noise.noise((math.cos(a) * 1.7 + seed, math.sin(a) * 1.7, 0))), math.sin(a) * d / 2 * k * (1 + 0.13 * noise.noise((math.cos(a) * 1.7 + seed, math.sin(a) * 1.7, 0))), 0))
    rings = [[b.verts.new(edge(2 * math.pi * k / n, q) + Vector((0, 0, z))) for k in range(n)] for q, z in ((1.0, -0.06), (0.86, h * 0.7), (0.45, h))]
    for p, q in zip(rings, rings[1:]):
        for k in range(n): b.faces.new((p[k], p[(k + 1) % n], q[(k + 1) % n], q[k]))
    b.faces.new(rings[-1])
    thing = from_bmesh(b, "earth", M.earth, True)
    return [paint(thing, lambda p, q: tone * (1 + 0.20 * speckle(p, 0.9, seed)))]


def beast(kind, x, y, turn=0.0, z=0.05):
    """Spine and legs as a skeleton, flesh by Blender's Skin modifier"""
    coat = {"goat": M.linen, "pig": M.skin, "ox": M.wool}[kind]
    s = {"goat": 1.0, "pig": 0.82, "ox": 1.5}[kind]
    fat = {"goat": 0.20, "pig": 0.27, "ox": 0.24}[kind]
    leg = {"goat": 0.52, "pig": 0.26, "ox": 0.50}[kind]
    top = leg + fat * 0.7
    points = [(0, 0.48, top, fat * 0.8), (0, 0.10, top + 0.02, fat), (0, -0.34, top, fat * 0.9), (0, -0.58, top + (0.20 if kind == "goat" else 0.05), fat * 0.52), (0, -0.74, top + (0.34 if kind == "goat" else 0.04), fat * 0.55), (0, -0.96, top + (0.24 if kind == "goat" else -0.10), fat * 0.34)]
    chains = [points]
    for yy in (0.42, -0.34):
        for side in (1, -1): chains.append([(side * fat * 0.50, yy, top + 0.02, fat * 0.52), (side * fat * 0.62, yy + 0.02, leg * 0.52, 0.075), (side * fat * 0.62, yy - 0.02, 0.0, 0.05)])
    chains.append([(0, 0.42, top + fat * 0.35, 0.085), (0, 0.66, top + (0.16 if kind == "goat" else -0.02), 0.06), (0, 0.76, top + (0.22 if kind == "goat" else -0.24), 0.045)])
    flesh = []
    for chain in chains:
        mesh = bpy.data.meshes.new(kind); mesh.from_pydata([p[:3] for p in chain], [(i, i + 1) for i in range(len(chain) - 1)], [])
        limb = bpy.data.objects.new(kind, mesh); bpy.context.collection.objects.link(limb)
        limb.modifiers.new("skin", 'SKIN').use_smooth_shade = True
        for i, v in enumerate(mesh.skin_vertices[0].data): v.radius = (chain[i][3], chain[i][3]); v.use_root = i == 0
        modify(limb, "SUBSURF", levels=2, render_levels=2); settle(limb); flesh.append(limb)
    thing = flesh[0]
    for o in bpy.context.scene.objects: o.select_set(False)
    for o in flesh: o.select_set(True)
    bpy.context.view_layer.objects.active = thing; bpy.ops.object.join()
    # Limbs grown into the body as in sculpting: remeshed as one skin, then smoothed
    modify(thing, "REMESH", mode='VOXEL', voxel_size=0.035); settle(thing)
    modify(thing, "SMOOTH", factor=0.5, iterations=6); settle(thing)
    if not L.high: modify(thing, "DECIMATE", ratio=min(1, L(1, 230, 44) / max(1, len(thing.data.polygons) * 2))); settle(thing)
    thing.data.materials.clear(); thing.data.materials.append(coat)
    thing.data.polygons.foreach_set("use_smooth", [True] * len(thing.data.polygons))
    tone = 0.82 + 0.3 * ((x * 7.3 + y * 3.1) % 1)
    paint(thing, lambda p, n: tone * (0.75 + 0.3 * min(1, p.z / 0.6)))
    out = [thing]
    if L.fine and kind != "pig":
        for side in (1, -1): out.append(pole((side * 0.07, -0.74, points[4][2] + 0.08), (side * (0.16 if kind == "goat" else 0.36), -0.62 if kind == "goat" else -0.84, points[4][2] + (0.34 if kind == "goat" else 0.22)), 0.035, M.bone, 0.01, sides=L(8, 4, 3)))
    return place(out, (x, y, z), turn, s)


def rails(points, h=1.15):
    """Two rails on posts"""
    out = []
    for i, (a, b) in enumerate(zip(points, points[1:])):
        out.append(pole((*a, -0.3), (*a, h), 0.075, M.silver, sides=L(8, 4, 3)))
        for z in (0.5, 0.95) if L.fine else (0.75,): out.append(pole((a[0], a[1], z), (b[0], b[1], z + 0.03), 0.055 if L.fine else 0.12, M.silver, sides=L(8, 4, 3), bend=0.05))
    return out + [pole((*points[-1], -0.3), (*points[-1], h), 0.075, M.silver, sides=L(8, 4, 3))]


def ring(rx, ry, a0, a1, count): return [(math.cos(math.radians(a0 + (a1 - a0) * i / count)) * rx * (1 + 0.05 * (-1) ** i), math.sin(math.radians(a0 + (a1 - a0) * i / count)) * ry) for i in range(count + 1)]


def heap(x, y, r, h, material, seed=1):
    """Loose stuff poured out"""
    t = lathe([(r * 1.05, -0.03), (r * 0.80, h * 0.34), (r * 0.42, h * 0.80), (0, h)], material, L(36, 10, 6), "heap", (x, y, 0.04))
    lumps(t, 0.10 * r, 0.35, seed)
    return [paint(t, lambda p, n: 1 + 0.18 * speckle(p, 0.25, seed))]


def trunk(a, b, r, tone=1.0, sides=None):
    t = pole(a, b, r, M.bark, sides=sides or L(14, 6, 4))
    t.data.materials.append(M.pale)
    way = (Vector(b) - Vector(a)).normalized()
    for f in t.data.polygons:
        if abs(f.normal.dot(way)) > 0.9: f.material_index = 1
    return paint(t, lambda p, n: tone)


@model("touch/yard-pits@0")
def pits():
    """Pits for grain with a narrow neck, sealed with clay, one of them open"""
    out = trodden(6.0, 5.2, 21)
    for i, (x, y) in enumerate(((-1.6, 1.0), (0.2, 1.4), (1.8, 0.6), (-0.8, -0.7))):
        out.append(lumps(lathe([(0.74, 0.0), (0.64, 0.26), (0.46, 0.34), (0.40, 0.33), (0.38, 0.1 if i == 3 else 0.33)], M.daub, L(28, 11, 6), "neck", (x, y, 0.03)), 0.04, 0.3, i))
        out.append(lathe([(0.42, 0.14 if i == 3 else 0.36), (0, 0.14 if i == 3 else 0.42)], M.dark if i == 3 else M.clay, L(28, 11, 6), "lid", (x, y, 0.03)))
    return out + heap(1.1, -1.1, 0.70, 0.52, M.grain, 4) + basket(0.1, -1.6, 0.36, 0.05) + person(-1.7, -1.4, 40, M.linen, z=0.05) + jar(2.0, -1.0, 0.7, 0.04)


@model("touch/yard-kiln@0")
def kiln():
    """Dome of clay over its fire, pots drying in rows, a potter at the wheel"""
    out = trodden(6.4, 5.4, 24)
    d = lathe([(1.22, -0.2), (1.24, 0.55), (1.02, 1.25), (0.58, 1.72), (0.33, 1.80), (0.30, 2.28), (0.22, 2.28), (0.20, 1.9)], M.clay, L(44, 13, 7), "kiln", (-1.3, 0.9, 0)); lumps(d, 0.08, 0.7, 2)
    out += [paint(d, lambda p, n: (1.06 + 0.16 * speckle(p, 0.7, 3)) * (0.55 if p.z > 1.9 else 1)), box((0.75, 0.30, 0.66), (-1.3, -0.28, 0.02), M.dark, 0.06), box((0.45, 0.14, 0.22), (-1.3, -0.40, 0.05), M.fire)]
    for i in range(L(10, 9, 3)):
        h = (0.72, 0.55, 0.62)[i % 3]; out += jar(0.5 + (i % 5) * 0.56, 1.1 - (i // 5) * 0.75, h, 0.05, M.clay if i % 3 else M.wool)
    out += [lathe([(0.10, 0), (0.10, 0.42), (0.40, 0.44), (0.40, 0.50), (0, 0.50)], M.oak, L(28, 10, 6), "wheel", (0.9, -1.25, 0.04))] + jar(0.9, -1.25, 0.42, 0.54)
    return out + person(1.45, -1.35, -80, M.wool, 1.45, 0.04) + woodpile(-2.5, -0.9, 20, 1.1, 2)


@model("touch/yard-loom@0")
def loom():
    """Dyed cloth on lines, in the nation's colours, vats of dye"""
    out = trodden(7.0, 5.2, 27)
    for r, y in enumerate((1.3, 0.0)):
        for x in (-2.7, 0.0, 2.7): out.append(pole((x, y, -0.2), (x, y, 1.95), 0.07, M.silver, sides=L(8, 4, 3)))
        if L.fine: out.append(pole((-2.7, y, 1.86), (2.7, y, 1.86), 0.03, M.bone, sides=3))
        for i in range(4): out += banner(-1.95 + i * 1.3, y - 0.03, 1.84, 1.02, 1.15 + 0.2 * ((i + r) % 2), (M.cloth, M.cloth2, M.linen)[(i + r) % 3])
    for i, dye in enumerate((S.blue, S.red, S.ochre)):
        x = 0.4 + i * 0.95
        out += [lathe([(0.34, 0), (0.42, 0.46), (0.36, 0.48)], M.clay, L(24, 10, 6), "vat", (x, -1.45, 0.04)), lathe([(0.37, 0.43), (0, 0.43)], dye, L(24, 10, 6), "dye", (x, -1.45, 0.04))]
    return out + person(-0.5, -1.5, 90, M.linen, z=0.05) + person(-1.9, -1.0, 170, M.wool, z=0.05) + basket(-2.7, -1.3, 0.34, 0.04)


@model("touch/yard-smith@0")
def smith():
    """A roof on posts over the furnace with its skin bellows, an anvil of stone, ingots, a quenching tub"""
    out = trodden(6.2, 5.2, 31, 0.80)
    for a in (1, -1):
        for b in (1, -1): out.append(pole((-0.5 + a * 1.55, 0.7 + b * 1.05, -0.3), (-0.5 + a * 1.55, 0.7 + b * 1.05, 2.0), 0.11, M.oak, sides=L(10, 5, 3), bend=0.05))
    out += place(gable_thatch(3.4, 3.2, 1.85, 3.05, 32, thick=0.30, courses=2, over=0.2), (-0.5, 0.7, 0))
    f = lathe([(0.66, 0), (0.60, 0.70), (0.40, 1.10), (0.34, 1.08)], M.clay, L(28, 10, 6), "furnace", (-0.9, 0.8, 0)); out += [lumps(f, 0.06, 0.4, 5), lathe([(0.35, 1.04), (0, 1.10)], M.fire, L(20, 8, 5), "coals", (-0.9, 0.8, 0))]
    if L.fine: out += [move(lathe([(0.0, -0.5), (0.30, -0.25), (0.34, 0.1), (0.10, 0.5)], M.wool, L(20, 8, 4), "bellows"), (0.2, 0.9, 0.45), tilt=(0, -75))]
    out += [box((0.55, 0.42, 0.55), (0.7, -0.9, 0.02), M.rock, 0.08), lathe([(0.34, 0), (0.38, 0.5), (0.32, 0.5)], M.oak, L(20, 9, 6), "tub", (-1.9, -0.9, 0.03), smooth=False), lathe([(0.33, 0.44), (0, 0.44)], S.water, L(20, 9, 6), "water", (-1.9, -0.9, 0.03))]
    if L.fine: out += [box((0.50, 0.22, 0.13), (1.9, -0.6 + 0.30 * (i % 3), 0.04 + 0.14 * (i // 3)), M.bronze, 0.03) for i in range(5)]
    return out + person(0.35, -1.45, 160, M.wool, z=0.04) + woodpile(2.1, 1.1, 80, 1.1, 3)


@model("touch/yard-pigs@0")
def pigs():
    """Sty with a lean-to and a trough, inside hurdles"""
    out = trodden(6.0, 5.4, 35, 0.82) + hurdle(ring(2.75, 2.35, 292, 608, 10), 0.85, 4)
    roof = grid([[Vector((x, 1.95, 1.35)) for x in (0.3, 2.3)], [Vector((x, 0.45, 0.85)) for x in (0.3, 2.3)]], M.straw, "lean-to", smooth=False)
    if L.fine: modify(roof, "SOLIDIFY", thickness=0.20, offset=0); settle(roof)
    out += [roof] + [pole((x, 0.55, -0.1), (x, 0.55, 0.85), 0.07, M.bark, sides=L(8, 4, 3)) for x in (0.4, 2.2)]
    for x, y, t in ((-1.3, 0.8, 40), (-0.5, -0.6, 250), (0.9, -0.9, 130), (-1.7, -0.5, 330)): out += beast("pig", x, y, t)
    return out + [box((1.5, 0.42, 0.34), (0.2, 0.75, 0.03), M.bark, 0.06), box((1.3, 0.24, 0.03), (0.2, 0.75, 0.36), M.grain)] + person(1.0, -2.55, 200, M.linen)


@model("touch/yard-goats@0")
def goats():
    """Goats behind rails, hay in a rack"""
    out = trodden(6.0, 5.4, 36) + rails(ring(2.75, 2.35, 292, 608, 9))
    for x, y, t in ((-1.2, 0.9, 60), (0.0, -0.5, 220), (1.5, -0.3, 120), (-1.6, -0.7, 340)): out += beast("goat", x, y, t)
    if L.fine: out += [pole((0.6 + i * 0.35, 1.05, 0.05), (0.75 + i * 0.35, 1.45, 1.05), 0.045, M.silver, sides=L(8, 4, 3)) for i in range(5)]
    return out + heap(1.4, 1.45, 0.72, 0.85, M.straw, 7) + person(1.3, -2.6, 190, M.wool)


@model("touch/yard-hay@0")
def hay(): return trodden(5.8, 5.0, 38) + stack(-1.3, 0.7, 1.0, 2.3, 39) + store(1.4, 0.8, -8, 40, 1.9, 1.7, 0.75) + heap(-0.2, -1.3, 0.55, 0.45, M.straw, 41) + person(-1.3, -1.1, 30, M.linen, z=0.04) + basket(0.8, -1.3, 0.36, 0.04)


@model("touch/yard-racks@0")
def racks():
    """Fish over smoke, hides in frames"""
    out = trodden(6.2, 5.0, 43)
    for y in (0.3, 1.5): out += [pole((-2.4, y, -0.2), (-2.3, y + 0.05, 1.75), 0.07, M.bark, sides=L(8, 4, 3)), pole((0.5, y, -0.2), (0.4, y - 0.05, 1.75), 0.07, M.bark, sides=L(8, 4, 3))]
    for k, y in enumerate((0.35, 0.9, 1.45)):
        out.append(pole((-2.6, y, 1.66), (0.7, y, 1.70), 0.05, M.bark, sides=L(8, 4, 3)))
        for i in range(L(9, 7, 2)): out.append(box((0.16, 0.05, 0.46), (-2.2 + i * (0.38 if L.fine else 1.6), y, 1.16), (S.red, M.silver, M.skin)[(i + k) % 3], 0.02 if L.high else 0, taper=0.6))
    out += hearth(-0.95, 0.9, 0.42)
    for x, y, t, m in ((1.9, 0.9, -18, M.wool), (1.8, -0.7, -8, M.linen)):
        frame = [pole((-0.75, 0, 0), (-0.60, 0.25, 1.7), 0.06, M.silver, sides=L(8, 4, 3)), pole((0.75, 0, 0), (0.60, 0.25, 1.7), 0.06, M.silver, sides=L(8, 4, 3))]
        hide = grid([[Vector((x_ * (0.58 - 0.16 * abs(v - 1)), 0.05 + v * 0.10, 0.25 + v * 0.62)) for x_ in (-1, -0.35, 0.35, 1)] for v in (0, 1, 2)], m, "hide")
        modify(hide, "SOLIDIFY", thickness=0.05, offset=0); out += place(frame + [settle(hide)], (x, y, 0.03), t)
    return out + basket(-0.3, -1.1, 0.36, 0.04) + person(-1.4, -0.8, 20, M.wool, z=0.04)


@model("touch/yard-wood@0")
def carpenters():
    """A beam on trestles being dressed, trunks, boards, chips"""
    out = trodden(6.6, 5.0, 45, 1.06)
    for x in (-1.5, 0.9):
        for s in (1, -1): out.append(pole((x, 0.0 + s * 0.42, 0.02), (x, 0.0 - s * 0.10, 0.82), 0.07, M.oak, sides=L(8, 4, 3)))
    out.append(box((4.0, 0.44, 0.42), (-0.3, 0.0, 0.74), M.pale, 0.03))
    for i in range(5): out.append(trunk((-2.5, 1.35 + 0.46 * (i % 3) + 0.23 * (i // 3), 0.25 + 0.38 * (i // 3)), (1.7, 1.35 + 0.46 * (i % 3) + 0.23 * (i // 3), 0.25 + 0.38 * (i // 3)), 0.24, 0.88 + 0.07 * i))
    for i in range(L(4, 4, 2)): out.append(box((2.1, 0.44, 0.10), (1.8, -1.3, 0.04 + 0.115 * i), M.pale, 0.02, turn=4 * i - 6))
    if L.fine: out += [box((0.20, 0.12, 0.03), (-1.6 + i * 0.41 % 2.4, -0.6 - (i * 0.37) % 0.7, 0.05), M.pale, turn=i * 53) for i in range(9)]
    return out + person(-1.0, -0.65, 180, M.wool, z=0.05) + person(0.7, 0.7, 10, M.linen, z=0.05)


@model("touch/yard-oven@0")
def bakers():
    return trodden(5.8, 4.8, 48) + oven(-1.4, 0.8, 0.80) + oven(0.4, 1.1, 0.68) + awning(1.7, -0.3, 0.03, 1.8, 1.5, 1.6) + [box((1.2, 0.55, 0.50), (1.7, -0.3, 0.03), M.oak, 0.03)] + ([lathe([(0.17, 0), (0.15, 0.10), (0, 0.15)], M.grain, L(16, 7, 4), "loaf", (1.35 + i * 0.35, -0.35, 0.53)) for i in range(3)] if L.fine else []) + jar(-0.3, -1.1, 0.8, 0.04) + woodpile(-2.3, -0.7, 70, 1.0, 2) + person(-0.9, -0.5, 190, M.linen, z=0.04) + person(0.7, -1.3, 60, M.wool, z=0.04)


def wheel(r):
    """Three planks with battens, as the oldest wheels are"""
    w = move(lathe([(r, -0.07), (r, 0.07), (0, 0.09)], M.oak, L(32, 11, 6), "wheel", smooth=False), (0, 0, 0), tilt=(0, 90))
    return [w] + ([box((0.10, r * 1.5, 0.16), (0.10, 0, s * r * 0.45 - 0.08), M.silver) for s in (1, -1)] + [move(lathe([(0.13, -0.18), (0.13, 0.18), (0, 0.18)], M.bark, L(16, 7, 4), "hub"), (0, 0, 0), tilt=(0, 90))] if L.fine else [])


@model("touch/yard-carts@0")
def carters():
    """Cart with wheels of planks, its oxen unyoked, sacks"""
    out = trodden(6.4, 5.0, 51)
    cart = [box((1.35, 2.3, 0.14), (0, 0, 0.72), M.oak, 0.02), pole((0, -1.1, 0.72), (0, -3.0, 0.45), 0.08, M.oak, sides=L(10, 5, 3)), pole((-0.95, 0.1, 0.50), (0.95, 0.1, 0.50), 0.09, M.bark, sides=L(10, 5, 3))]
    for s in (1, -1): cart += [box((0.10, 2.3, 0.55), (s * 0.66, 0, 0.82), M.wattle)] + place(wheel(0.55), (s * 0.92, 0.1, 0.52), 0 if s > 0 else 180)
    cart += [box((1.3, 0.10, 0.55), (0, 1.12, 0.82), M.wattle)] + place(heap(0, 0.1, 0.62, 0.50, M.straw, 52), (0, 0, 0.80))
    out += place(cart, (-1.1, 0.7, 0), 24) + beast("ox", 1.7, 0.9, 110) + beast("ox", 1.8, -0.5, 80)
    for i in range(4):
        sack = lathe([(0.30, 0), (0.34, 0.24), (0.20, 0.46), (0.10, 0.54), (0.14, 0.62), (0, 0.60)], M.linen, L(20, 8, 5), "sack", (-1.9 + i * 0.62, -1.45, 0.04)); out.append(lumps(sack, 0.05, 0.3, i))
    return out + person(0.5, -1.4, 140, M.wool, z=0.04)


@model("touch/well@0", "touch/fountain@0")
def well():
    """Ring of stones, a sweep with a weight of stone, a trough"""
    out = trodden(5.8, 5.6, 53)
    n = L(11, 9, 0)
    if L.fine:
        for r in range(2):
            for i in range(n): a = 2 * math.pi * (i + 0.5 * r) / n; out.append(move(box((0.46, 0.34, 0.34), (0, 0, 0), M.rock, 0.07), (0.9 + math.cos(a) * 0.72, math.sin(a) * 0.72, 0.02 + r * 0.33), math.degrees(a) + 90))
    else: out.append(lathe([(0.9, 0), (0.85, 0.7), (0.5, 0.7)], M.rock, 7, "rim", (0.9, 0, 0)))
    out += [lathe([(0.58, 0.30), (0, 0.30)], S.water, L(24, 9, 6), "water", (0.9, 0, 0)), pole((-1.0, 0.5, -0.4), (-1.0, 0.5, 2.4), 0.12, M.oak, sides=L(12, 6, 3)), pole((-2.6, 0.95, 1.5), (0.9, 0.0, 3.1), 0.075, M.bark, sides=L(10, 5, 3), bend=0.06)]
    out += [box((0.42, 0.42, 0.46), (-2.55, 0.93, 1.05), M.rock, 0.10), pole((0.9, 0.0, 3.08), (0.9, 0.0, 0.85), 0.022, M.bone, sides=3, cap=False), lathe([(0.15, 0.55), (0.20, 0.86), (0.15, 0.86)], M.oak, L(16, 7, 4), "bucket", (0.9, 0, 0)), box((1.6, 0.5, 0.40), (0.4, -1.5, 0.02), M.bark, 0.06), box((1.35, 0.30, 0.03), (0.4, -1.5, 0.40), S.water)]
    return out + jar(2.3, -0.9, 0.75, 0.04) + jar(2.6, -0.3, 0.6, 0.04) + person(1.5, -1.05, 200, M.wool, z=0.04) + person(-0.8, -1.5, 100, M.linen, z=0.04)


@model("touch/stalls@0", "touch/bazaar@0")
def stalls():
    """Cloths on poles for shade, goods on mats under them"""
    out = trodden(8.8, 6.0, 56)
    for i, (x, y, t, m) in enumerate(((-2.7, 0.8, 14, M.linen), (0.0, 1.3, 0, M.cloth), (2.7, 0.8, -14, M.cloth2))):
        s = awning(0, 0, 0.03, 2.1, 1.6, 1.55, m, 0.22) + [box((1.8, 1.0, 0.05), (0, -0.2, 0.05), S.palmmat)]
        for k in range(3): s += basket(-0.55 + k * 0.55, -0.25, 0.25, 0.09, (M.grain, S.red, S.leaf)[(i + k) % 3])
        out += place(s + person(0.3, 0.42, 0, (M.wool, M.linen, M.wool)[i], 1.35, 0.05), (x, y, 0), t)
    for x, y, t, m in ((-1.5, -1.2, 190, M.wool), (0.7, -1.0, 170, M.linen), (2.5, -1.3, 210, M.wool)): out += person(x, y, t, m, z=0.05)
    return out + jar(-0.6, -1.7, 0.75, 0.04) + jar(-0.05, -1.9, 0.9, 0.04) + jar(0.45, -1.75, 0.6, 0.04)


@model("touch/garden@0", "touch/park@0")
def garden():
    """Beds of beans and cabbages inside hurdles"""
    out = trodden(8.0, 5.8, 61, 0.84) + hurdle([(-3.8, -2.4), (-3.9, 2.3), (3.8, 2.4), (3.9, -2.3), (1.1, -2.5)], 0.75, 6)
    rnd = random.Random(62)
    for r in range(5):
        x = -2.9 + r * 1.45
        bed = box((0.85, 3.9, 0.20), (x, 0.1, 0.02), M.earth, 0.06); out.append(paint(bed, lambda p, n: 0.72 + 0.1 * speckle(p, 0.5, r)))
        for k in range(L(8, 7, 3)):
            y, tone = -1.65 + k * (0.57 if L.fine else 1.6), rnd.uniform(0.75, 1.2)
            plant = lathe([(0.16, 0.18), (0.32, 0.36), (0.20, 0.56), (0, 0.60)] if r % 2 else [(0.24, 0.18), (0.20, 0.70), (0, 1.15)], S.leaf, L(14, 6, 4), "plant", (x + rnd.uniform(-0.06, 0.06), y, 0.03))
            if L.high: lumps(plant, 0.10, 0.12, k)
            out.append(paint(plant, lambda p, n, t=tone, v=r % 2: (t * (0.9 if v else 0.75), t, t * (0.9 if v else 0.6))))
    return out + person(0.75, -1.1, 10, M.linen, z=0.05) + basket(0.75, -2.0, 0.34, 0.04)


def menhir(x, y, h, w, seed=1, turn=0.0, lean=4):
    """Standing stone, dressed by the weather"""
    s = box((w, w * 0.62, h + 0.6), (0, 0, -0.6), M.rock, w * 0.16, taper=0.66)
    if L.high: modify(s, "SUBSURF", levels=3, render_levels=3); settle(s)
    if L.fine: lumps(s, w * 0.28, w * 0.9, seed)
    paint(s, lambda p, n: (1 + 0.22 * speckle(p, 0.6, seed)) * (0.82 + 0.2 * min(1, max(0, p.z) / 0.6)))
    return [move(s, (x, y, 0), turn, tilt=(lean * (-1) ** seed, lean * 0.6))]


@model("touch/stage@0", "common/monument@0")
def stones_in_ring():
    """Ring of standing stones, two of them under a lintel, a fire in the middle"""
    out = trodden(6.6, 6.0, 65)
    for i in range(9):
        a = math.radians(300 + i * 30)
        if i in (3, 4): continue
        out += menhir(math.cos(a) * 2.4, math.sin(a) * 2.1, 1.9 + 0.35 * (i % 3), 0.72, 66 + i, math.degrees(a) + 90)
    for s in (1, -1): out += menhir(s * 0.72, 2.15, 2.6, 0.78, 76 + s, 0, 0)
    out.append(lumps(box((2.5, 0.72, 0.52), (0, 2.15, 2.55), M.rock, 0.12), 0.10, 0.5, 78))
    return out + hearth(0, 0, 0.55) + person(-0.9, -0.8, 30, M.linen, z=0.05) + person(1.0, -0.6, 250, M.wool, z=0.05) + banner(0, 1.72, 2.5, 0.85, 1.1)


@model("touch/shrine@0", "touch/graveyard@0")
def barrow():
    """Chamber of great stones under turf"""
    hill = lathe([(3.7, -0.5), (3.4, 0.45), (2.5, 1.35), (1.3, 1.85), (0, 1.98)], M.turf, L(64, 18, 9), "hill", (0, 0.8, 0), oval=0.86); lumps(hill, 0.28, 1.5, 81)
    out = [paint(hill, lambda p, n: 1 + 0.20 * speckle(p, 1.0, 81))]
    for s in (1, -1): out += menhir(s * 0.85, -2.05, 1.9, 0.62, 82 + s, 0, 2) + menhir(s * 1.8, -1.85, 1.4, 0.58, 85 + s, s * 20, 4)
    cap = lumps(box((3.0, 1.9, 0.55), (0, -1.75, 1.85), M.rock, 0.16), 0.16, 0.9, 88); out += [paint(cap, lambda p, n: 1 + 0.2 * speckle(p, 0.8, 88)), box((1.3, 0.2, 1.9), (0, -1.55, 0), M.dark)]
    return out + menhir(-3.3, -1.7, 1.6, 0.5, 89, 20) + menhir(3.4, -1.9, 1.9, 0.52, 90, -15) + jar(0.35, -2.9, 0.6) + person(-1.2, -3.1, 20, M.linen)


@model("touch/watchtower@0")
def lookout():
    import celtic
    return celtic.watch(6.6, 2.3, 91)


if __name__ == "__main__":
    import family
    family.main("yards", MODELS)

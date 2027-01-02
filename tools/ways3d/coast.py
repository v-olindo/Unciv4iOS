"""Where towns and fishermen meet the water. Pieces lie along x; the water is towards -y (the game's +z), the town towards +y. z = 0 is the top of the quay, WATER below it the sea."""
import math
import random

import bmesh
import bpy

from bridges import BOARD, CONCRETE, COPING, DEEP, IRON, LOG, ROCK, STEEL, STONE, WET, column, rocks, solid, state
from pieces import box, cut, disc, modifier, paint, rod, _keep

WATER = 0.060
FOOT = -0.20
LONG = 0.10
PIECES = {}


def piece(name):
    def keep(make):
        PIECES[name] = make
        return make
    return keep


def far(): return state["far"]
def soft(width): return 0 if far() else width
def RUBBER(): return paint("plaster", (0.10, 0.10, 0.11), 0.8)
def ROPE(): return paint("cloth", (0.66, 0.56, 0.40), 0.9)


def face(material, wet, batter=0.020, back=0.050):
    """The wall itself: it leans back a little, and is dark and overgrown where the tide reaches"""
    solid("wall", [(back, FOOT), (back, -0.004), (0.0, -0.004), (-batter * 0.25, -0.046), (-batter, FOOT)], LONG / 2, material, axis="X")
    solid("tide", [(0.0, -0.078), (-batter * 0.25 - 0.0022, -0.044), (-batter * 0.42 - 0.0026, -0.078)], LONG / 2, wet, axis="X")


def bollard(x, y, material, high=0.014):
    bpy.ops.mesh.primitive_cylinder_add(vertices=6 if far() else 10, radius=0.0042, depth=high, location=(x, y, high / 2))
    _keep("bollard", material)
    disc("its head", (x, y, high), 0.0060, 0.0040, material, "Z", 6 if far() else 10, soft(0.0012))


def tipped(n, seed, near, wide, low, high, size=0.024, long=LONG):
    """Large stones thrown down before a wall, each another size, reaching from above the water to below it"""
    chance = random.Random(seed)
    places = []
    for i in range(n if not far() else max(3, n // 3)):
        t = chance.random()
        places.append(((i + chance.random()) / (n if not far() else max(3, n // 3)) * long - long / 2, -near - wide * t, high + (low - high) * t, size * (0.75 + 0.6 * chance.random()) * (1.5 if far() else 1)))
    rocks(places, seed)


# --- cut stone, from the Classical age on ---

@piece("quay@1")
def stone_quay():
    """Ashlar with a coping of large stones, a mooring ring and a bollard"""
    face(STONE(0.94), WET(0.72))
    for n in range(1 if far() else 3): box("coping", (LONG / (1 if far() else 3) - (0 if far() else 0.0008), 0.026, 0.0085), ((n + 0.5) * LONG / (1 if far() else 3) - LONG / 2, 0.0085, -0.0002), COPING(), soft(0.0016))
    bollard(0, 0.0130, STONE(0.78))
    if far(): return
    bpy.ops.mesh.primitive_torus_add(major_radius=0.0058, minor_radius=0.0011, major_segments=10, minor_segments=4, location=(0.030, -0.0045, -0.024), rotation=(math.pi / 2, 0, 0))
    _keep("ring", IRON(0.7))


@piece("quay-steps@1")
def quay_steps():
    """Steps that go down along the wall to the boats"""
    face(STONE(0.94), WET(0.72))
    box("coping", (LONG, 0.026, 0.0085), (0, 0.0085, -0.0002), COPING(), soft(0.0016))
    steps = 4 if far() else 9
    for n in range(steps):
        top = -0.004 - 0.066 * n / steps
        box("step", (LONG * 0.92 / steps, 0.030, top - FOOT), (-LONG * 0.44 + (n + 0.5) * LONG * 0.92 / steps, -0.0165, (top + FOOT) / 2), STONE(0.98 - 0.03 * n) if n < steps * 0.6 else WET(0.80), soft(0.0008))


def sea_wall(wall, wet, top, seed):
    face(wall, wet, batter=0.034)
    box("parapet", (LONG, 0.013, 0.021), (0, 0.0070, 0.0085), wall, 0)
    box("coping", (LONG, 0.018, 0.0052), (0, 0.0070, 0.0210), top, soft(0.0014))
    tipped(22, seed, 0.012, 0.062, -0.070, -0.026, 0.027)


@piece("seawall@1")
def stone_sea_wall(): sea_wall(STONE(0.92), WET(0.72), COPING(), 31)


@piece("seawall-b@1")
def stone_sea_wall_too():
    """Another heap of stones, or the same would be seen again and again"""
    sea_wall(STONE(0.95), WET(0.70), COPING(), 47)


@piece("bank@1")
def embankment():
    """Along a river: a low wall with a parapet of its own stones and a weep hole"""
    face(STONE(0.96), WET(0.78), batter=0.012)
    box("parapet", (LONG, 0.011, 0.015), (0, 0.0060, 0.0055), STONE(1.0), 0)
    box("coping", (LONG, 0.0155, 0.0046), (0, 0.0060, 0.0148), COPING(), soft(0.0012))
    if not far(): disc("weep hole", (0.02, -0.003, -0.030), 0.0042, 0.003, paint("plaster", (0.06, 0.06, 0.06)), "Y", 8)


def returning(wall, top, seed):
    """Where a quay ends it turns back into the land and gets lower. It begins at x = 0 and goes on along +x."""
    steps = 3
    for n in range(steps):
        a, b = n * 0.034, (n + 1) * 0.034
        z = -0.004 - 0.016 * n
        made = solid("return", [(a, FOOT), (a, z), (b, z - 0.004), (b, FOOT)], 0.015, wall, at=0.010 + 0.012 * n * n / 2)
        box("coping", (0.034, 0.034, 0.006), ((a + b) / 2, 0.010 + 0.012 * n * n / 2, z + 0.001), top, soft(0.0012))
    chance = random.Random(seed)
    rocks([(0.015 + 0.095 * chance.random(), -0.012 - 0.030 * chance.random(), -0.050 - 0.015 * chance.random(), 0.018 + 0.016 * chance.random()) for _ in range(4 if far() else 11)], seed)


@piece("quay-end@1")
def stone_return(): returning(STONE(0.92), COPING(), 12)


# --- timber: the first age ---

@piece("quay")
def timber_quay():
    """A row of piles with planks behind them that hold back gravel, tied with a beam"""
    for n in range(2 if far() else 4): 
        x = (n + 0.5) * LONG / (2 if far() else 4) - LONG / 2
        rod("pile", (x, -0.006, FOOT), (x, -0.003, 0.012 + 0.004 * (n % 2)), 0.0060, LOG(0.86 + 0.07 * (n % 3)), 5 if far() else 8)
    for n in range(1 if far() else 5): box("plank", (LONG, 0.005, 0.014 if not far() else 0.075), (0, 0.0045, -0.010 - 0.0152 * n if not far() else -0.040), LOG(0.80 + 0.06 * (n % 2)), soft(0.0010))
    rod("beam", (-LONG / 2, -0.0125, -0.006), (LONG / 2, -0.0125, -0.006), 0.0050, LOG(1.06), 6)
    solid("fill", [(0.050, FOOT), (0.050, -0.004), (0.006, -0.004), (0.006, FOOT)], LONG / 2, paint("dirt", (0.66, 0.56, 0.44)), axis="X")


@piece("quay-end")
def timber_return():
    for n in range(4): rod("pile", (0.012 + n * 0.026, 0.004 + 0.010 * n, FOOT), (0.012 + n * 0.026, 0.004 + 0.010 * n, 0.008 - 0.014 * n), 0.0060, LOG(0.84 + 0.06 * (n % 3)), 5 if far() else 8)
    tipped(7, 5, 0.006, 0.030, -0.070, -0.040)


# --- concrete ---

@piece("quay@5")
def concrete_quay():
    """A straight face with fenders of rubber, a steel edge painted yellow, a bollard of cast steel"""
    solid("wall", [(0.050, FOOT), (0.050, -0.004), (-0.002, -0.004), (-0.002, FOOT)], LONG / 2, CONCRETE(0.90), axis="X")
    box("tide", (LONG, 0.0022, 0.034), (0, -0.0028, -0.062), CONCRETE(0.46))
    box("edge", (LONG, 0.024, 0.0078), (0, 0.0090, -0.0004), CONCRETE(1.05), soft(0.0016))
    box("line", (LONG, 0.0050, 0.0010), (0, 0.0010, 0.0040), paint("plaster", (0.95, 0.74, 0.16), 0.6))
    for x in (-0.026, 0.026):
        box("fender", (0.0085, 0.0100, 0.046), (x, -0.0075, -0.034), RUBBER(), soft(0.0028))
    bollard(0, 0.0150, paint("metal", (0.20, 0.21, 0.23), 0.5), 0.011)


def tetrapods(places, seed):
    """Four legs of concrete each, that hook into one another"""
    chance = random.Random(seed)
    for x, y, z, size in places:
        turn = chance.random() * 6.28
        legs = [(0, 0, 1)] + [(0.94 * math.cos(turn + k * 2.094), 0.94 * math.sin(turn + k * 2.094), -0.33) for k in range(3)]
        lean = (chance.random() - 0.5, chance.random() - 0.5)
        for a, b, c in legs:
            d = (a + c * lean[0], b + c * lean[1], c)
            rod("leg", (x, y, z), (x + d[0] * size, y + d[1] * size, z + d[2] * size), size * 0.40, CONCRETE(0.80 + 0.14 * chance.random()), 5 if far() else 7, size * 0.25)


@piece("seawall@5")
def concrete_sea_wall():
    solid("wall", [(0.050, FOOT), (0.050, -0.004), (0.014, 0.018), (0.000, 0.018), (-0.004, 0.006), (0.000, -0.016), (-0.020, FOOT)], LONG / 2, CONCRETE(0.94), axis="X")
    chance = random.Random(3)
    n = 3 if far() else 7
    tetrapods([((i + 0.5 + 0.5 * (chance.random() - 0.5)) * LONG / n - LONG / 2, -0.026 - 0.020 * (i % 3), -0.048 - 0.006 * (i % 3), 0.0150) for i in range(n)], 3)


@piece("bank@5")
def concrete_bank():
    solid("wall", [(0.050, FOOT), (0.050, -0.004), (0.0, -0.004), (-0.012, FOOT)], LONG / 2, CONCRETE(0.96), axis="X")
    box("kerb", (LONG, 0.016, 0.0070), (0, 0.0060, 0.0005), CONCRETE(1.05), soft(0.0012))
    for n in range(2 if far() else 4): box("post", (0.0030, 0.0030, 0.0200), ((n + 0.5) * LONG / (2 if far() else 4) - LONG / 2, 0.0060, 0.0130), STEEL(0.9))
    for z in (0.0130, 0.0230): box("rail", (LONG, 0.0028, 0.0026), (0, 0.0060, z), STEEL(1.05))


@piece("quay-end@5")
def concrete_return(): returning(CONCRETE(0.92), CONCRETE(1.05), 19)


# --- moles: out into the sea along +x, the open sea towards +y ---

def mound(seed, both=True):
    """Stone tipped into the sea, steeper towards the harbour"""
    solid("core", [(-0.085, FOOT), (-0.046, -0.012), (0.050, -0.012), (0.115, FOOT)], LONG / 2, ROCK(0.80), axis="X")
    chance = random.Random(seed)
    places = []
    n = 5 if far() else 15
    for i in range(n):
        t = chance.random()
        places.append(((i + chance.random()) * LONG / n - LONG / 2, 0.050 + 0.052 * t, -0.018 - 0.056 * t, (0.030 + 0.016 * chance.random()) * (1.3 if far() else 1)))
    for i in range(n // 2):
        t = chance.random()
        places.append(((i + chance.random()) * LONG / (n // 2) - LONG / 2, -0.048 - 0.026 * t, -0.026 - 0.046 * t, 0.024 + 0.012 * chance.random()))
    return places


@piece("mole")
def first_mole(): rocks(mound(8) + [(x, y, -0.014, 0.034) for x in (-0.035, 0, 0.035) for y in (-0.024, 0.006, 0.034)], 8)


@piece("mole@1")
def stone_mole():
    """A paved way on the mound, with a wall against the waves on its outer side"""
    rocks(mound(6), 6)
    solid("causeway", [(-0.044, -0.060), (-0.038, -0.002), (0.040, -0.002), (0.046, -0.060)], LONG / 2, STONE(0.90), axis="X")
    box("paving", (LONG, 0.066, 0.0036), (0, -0.004, 0.0002), paint("paving", (0.80, 0.77, 0.70)))
    box("parapet", (LONG, 0.013, 0.027), (0, 0.0335, 0.0110), STONE(0.96), 0)
    box("coping", (LONG, 0.0175, 0.0052), (0, 0.0335, 0.0265), COPING(), soft(0.0014))
    box("edge", (LONG, 0.0100, 0.0060), (0, -0.0350, 0.0012), COPING(), soft(0.0012))


@piece("mole-head@1")
def stone_head():
    """Round, broad enough for a light"""
    places = []
    chance = random.Random(4)
    n = 9 if far() else 26
    for i in range(n):
        a = i * 2.399
        r = 0.088 + 0.034 * chance.random()
        places.append((math.cos(a) * r, math.sin(a) * r, -0.030 - 0.9 * (r - 0.088), 0.030 + 0.016 * chance.random()))
    rocks(places, 4)
    sides = 12 if far() else 20
    ring = [(0.078 * math.cos(2 * math.pi * k / sides), 0.078 * math.sin(2 * math.pi * k / sides)) for k in range(sides)]
    column("drum", ring, FOOT, -0.002, STONE(0.92), top=0.94)
    column("coping", ring, -0.002, 0.0060, COPING(), soft(0.0014))
    column("paving", [(x * 0.86, y * 0.86) for x, y in ring], 0.0055, 0.0068, paint("paving", (0.80, 0.77, 0.70)))


@piece("mole@5")
def concrete_mole():
    chance = random.Random(9)
    solid("caisson", [(-0.040, FOOT), (-0.040, -0.002), (0.044, -0.002), (0.048, FOOT)], LONG / 2, CONCRETE(0.90), axis="X")
    solid("wave wall", [(0.024, -0.002), (0.024, 0.022), (0.030, 0.030), (0.046, 0.030), (0.042, 0.016), (0.046, -0.002)], LONG / 2, CONCRETE(1.0), axis="X")
    box("edge", (LONG, 0.0090, 0.0060), (0, -0.0355, 0.0008), CONCRETE(1.06), soft(0.0012))
    n = 4 if far() else 9
    tetrapods([((i + 0.5 * chance.random()) * LONG / n - LONG / 2, 0.066 + 0.022 * (i % 3), -0.034 - 0.014 * (i % 3), 0.0185) for i in range(n)], 9)


@piece("mole-head@5")
def concrete_head():
    sides = 12 if far() else 20
    ring = [(0.074 * math.cos(2 * math.pi * k / sides), 0.074 * math.sin(2 * math.pi * k / sides)) for k in range(sides)]
    column("drum", ring, FOOT, -0.002, CONCRETE(0.92))
    column("top", ring, -0.002, 0.0060, CONCRETE(1.05), soft(0.0014))
    chance = random.Random(2)
    n = 7 if far() else 16
    tetrapods([(0.094 * math.cos(i * 2 * math.pi / n), 0.094 * math.sin(i * 2 * math.pi / n), -0.040 - 0.012 * (i % 2), 0.0185) for i in range(n)], 2)


# --- what stands on a quay ---

def barrel(x, y, z=0.0, size=0.0062):
    mesh_sides = 6 if far() else 9
    for a, b in ((0, 1), (1, 2), (2, 3)):
        r = (0.82, 1.0, 1.0, 0.82)
        rod("barrel", (x, y, z + a * size * 0.75), (x, y, z + b * size * 0.75), size * r[a], LOG(1.0), mesh_sides, size * r[b])


@piece("goods@1")
def goods():
    """Crates, barrels, sacks and a coil of rope, as they were set down"""
    crate = lambda k: paint("planks", (0.78 * k, 0.62 * k, 0.43 * k))
    for x, y, z, s, turn, k in ((-0.026, 0.004, 0, 0.0150, 0.2, 1.0), (-0.009, 0.007, 0, 0.0135, -0.3, 0.86), (-0.019, 0.006, 0.0148, 0.0125, 0.5, 1.08), (-0.027, -0.014, 0, 0.0120, 0.9, 0.94)):
        box("crate", (s, s, s * 0.92), (x, y, z + s * 0.46), crate(k), soft(0.0007), (0, 0, turn))
    for x, y in ((0.010, 0.006), (0.022, 0.010), (0.017, -0.004)): barrel(x, y)
    for n, (x, y, z) in enumerate(((0.034, -0.010, 0), (0.043, -0.006, 0), (0.038, -0.008, 0.0055))):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=6 if far() else 9, ring_count=4 if far() else 6, radius=0.0070, location=(x, y, z + 0.0032))
        sack = _keep("sack", ROPE())
        sack.scale = (1.0, 0.72, 0.52)
        sack.rotation_euler = (0, 0, n * 1.1)
    if not far():
        for k in range(3):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.0060 - 0.0008 * k, minor_radius=0.0013, major_segments=12, minor_segments=5, location=(0.001, -0.016, 0.0014 + 0.0023 * k))
            _keep("rope", ROPE())


@piece("goods@5")
def goods_modern():
    for n, (x, y, z, c, turn) in enumerate(((-0.018, 0, 0, (0.66, 0.22, 0.16), 0), (-0.018, 0.0165, 0, (0.16, 0.34, 0.52), 0), (-0.016, 0.006, 0.0150, (0.84, 0.62, 0.20), 0.06), (0.036, 0.004, 0, (0.28, 0.46, 0.36), 1.45))):
        box("container", (0.040, 0.0150, 0.0146), (x, y, z + 0.0073), paint("corrugated", c, 0.6), soft(0.0005), (0, 0, turn))


@piece("quaycrane@2")
def tread_crane():
    """A house that turns on a post, with a wheel on each side in which men walk, and a long jib over the water"""
    box("sill", (0.046, 0.046, 0.0070), (0, 0, 0.0030), STONE(0.9), soft(0.001))
    rod("post", (0, 0, 0), (0, 0, 0.050), 0.0070, LOG(0.9), 8)
    box("house", (0.034, 0.046, 0.036), (0, 0.008, 0.062), paint("planks", (0.60, 0.47, 0.35)), soft(0.001))
    solid("roof", [(-0.024, 0.078), (0, 0.104), (0.024, 0.078)], 0.029, paint("shingles", (0.62, 0.50, 0.42)), at=0.008)
    for s in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=10 if far() else 18, radius=0.022, depth=0.0100, location=(s * 0.0230, 0.014, 0.046), rotation=(0, math.pi / 2, 0))
        wheel = _keep("wheel", LOG(1.05))
        if not far(): cut(wheel, disc("hollow", (s * 0.0230, 0.014, 0.046), 0.0178, 0.0220, LOG(0.7), "X", 18))
        for k in range(0 if far() else 3): box("spoke", (0.0030, 0.0030, 0.042), (s * 0.0230, 0.014, 0.046), LOG(0.95), 0, (k * math.pi / 3, 0, 0))
    for s in (-1, 1): rod("jib", (s * 0.010, -0.010, 0.060), (0, -0.074, 0.112), 0.0032, LOG(1.05), 5)
    rod("stay", (0, 0.006, 0.100), (0, -0.072, 0.112), 0.0010, ROPE(), 3)
    rod("rope", (0, -0.073, 0.111), (0, -0.073, 0.030), 0.0009, ROPE(), 3)
    box("load", (0.014, 0.012, 0.012), (0, -0.073, 0.024), paint("planks", (0.78, 0.62, 0.43)), soft(0.0007))


@piece("quaycrane@5")
def portal_crane():
    """On four legs over a track, with a cab and a lattice jib that luffs"""
    yellow = lambda k=1.0: paint("metal", (0.90 * k, 0.64 * k, 0.16 * k), 0.5, 1)
    for x in (-0.022, 0.022):
        for y in (-0.016, 0.022): rod("leg", (x, y, 0), (x * 0.62, y * 0.62 + 0.001, 0.046), 0.0030, yellow(0.92), 5)
        box("bogie", (0.0090, 0.046, 0.0050), (x, 0.003, 0.0025), IRON(0.8))
    box("table", (0.036, 0.032, 0.0060), (0, 0.003, 0.048), yellow())
    box("house", (0.026, 0.040, 0.024), (0, 0.010, 0.064), yellow(1.05), soft(0.0015))
    box("cab", (0.0120, 0.0110, 0.0130), (0.0120, -0.014, 0.064), paint("plaster", (0.30, 0.42, 0.48), 0.2), soft(0.001))
    a, b = (0.058, -0.010), (0.150, -0.084)
    def at(t, x, dz): return (x * (1 - 0.7 * t), a[1] + (b[1] - a[1]) * t, a[0] + (b[0] - a[0]) * t + dz * (1 - 0.6 * t))
    for x in (-0.0070, 0.0070):
        for dz in (0, 0.0110): rod("chord", at(0, x, dz), at(1, x, dz), 0.0015, yellow(), 4)
        for n in range(0 if far() else 8): rod("lace", at(n / 8, x, 0.0110 * (n % 2)), at((n + 1) / 8, x, 0.0110 * ((n + 1) % 2)), 0.0010, yellow(0.9), 3)
    rod("mast", (0, 0.012, 0.074), (0, 0.016, 0.112), 0.0026, yellow(0.9), 5)
    rod("stay", (0, 0.016, 0.112), (0, -0.082, 0.156), 0.0009, IRON(), 3)
    rod("rope", (0, -0.083, 0.151), (0, -0.083, 0.020), 0.0009, IRON(), 3)


# --- for those who live of fishing: the land is at y > 0 ---

def landing_stage(posts, boards, rail):
    long = 0.20
    for n in range(3 if far() else 5):
        y = -0.010 - n * long / (2.4 if far() else 4.6)
        for s in (-1, 1): rod("post", (s * 0.019, y, FOOT), (s * 0.018, y, 0.012), 0.0038, posts(0.9), 5 if far() else 7)
    count = 1 if far() else 17
    for n in range(count): box("board", (0.046, (long + 0.05) / count - (0 if far() else 0.0010), 0.0046), (0.0008 * (n % 3 - 1) if not far() else 0, 0.040 - (n + 0.5) * (long + 0.05) / count, -0.0022), boards(0.9 + 0.05 * (n % 4)), 0)
    if rail:
        for y in (-0.040, -0.110, -0.180): box("post", (0.0030, 0.0030, 0.022), (0.0215, y, 0.010), STEEL(0.9))
        box("rail", (0.0030, 0.150, 0.0030), (0.0215, -0.110, 0.021), STEEL())


def net_rack(x, y):
    for s in (-1, 1): rod("pole", (x + s * 0.030, y, -0.02), (x + s * 0.030, y, 0.040), 0.0024, LOG(1.05), 5)
    rod("bar", (x - 0.034, y, 0.038), (x + 0.034, y, 0.038), 0.0018, LOG(1.15), 4)
    mesh = bpy.data.meshes.new("net")
    n = 6
    b = bmesh.new()
    rows = [[b.verts.new((x - 0.028 + 0.056 * i / n, y + 0.004 * math.sin(i * 1.7 + k), 0.038 - 0.026 * k / 2 - 0.004 * math.sin(math.pi * i / n * 2) ** 2)) for i in range(n + 1)] for k in range(3)]
    for k in range(2):
        for i in range(n):
            b.faces.new((rows[k][i], rows[k][i + 1], rows[k + 1][i + 1], rows[k + 1][i]))
    # Seen from both sides
    copy = bmesh.ops.duplicate(b, geom=b.faces[:])
    bmesh.ops.reverse_faces(b, faces=[f for f in copy["geom"] if isinstance(f, bmesh.types.BMFace)])
    b.to_mesh(mesh); b.free()
    net = bpy.data.objects.new("net", mesh)
    bpy.context.collection.objects.link(net)
    mesh.materials.append(paint("cloth", (0.44, 0.40, 0.32)))


def hull(x, y, z, turn, color, size=1.0):
    """A boat drawn up on the beach: two rows of planks from stem to stern"""
    mesh = bpy.data.meshes.new("boat")
    b = bmesh.new()
    n = 6 if far() else 10
    rows = []
    for i in range(n + 1):
        t = i / n * 2 - 1
        half = 0.0125 * (1 - abs(t) ** 2.4)
        rise = 0.0060 * abs(t) ** 2
        rows.append([b.verts.new((t * 0.038 * size, s * w * half * size, (h + rise) * size)) for s, w, h in ((-1, 1, 0.0120), (-1, 0.72, 0.0040), (0, 0, 0.0), (1, 0.72, 0.0040), (1, 1, 0.0120))] + [b.verts.new((t * 0.036 * size, s * 0.86 * half * size, (0.0105 + rise) * size)) for s in (1, 0, -1)])
    for i in range(n):
        for k in range(8):
            m = (k + 1) % 8
            try: b.faces.new((rows[i][k], rows[i][m], rows[i + 1][m], rows[i + 1][k]))
            except ValueError: pass
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.0001)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(mesh); b.free()
    boat = bpy.data.objects.new("boat", mesh)
    bpy.context.collection.objects.link(boat)
    mesh.materials.append(paint("planks", color))
    boat.location = (x, y, z); boat.rotation_euler = (0.22, 0.04, turn)


@piece("landing")
def landing():
    """A stage on posts, a shed on the beach, nets hung up to dry, boats drawn up beside it"""
    landing_stage(LOG, BOARD, False)
    box("shed", (0.052, 0.040, 0.030), (-0.062, 0.062, 0.010), paint("planks", (0.62, 0.50, 0.38)), soft(0.001))
    solid("roof", [(-0.027, 0.024), (0, 0.048), (0.027, 0.024)], 0.032, paint("thatch", (0.84, 0.70, 0.46)), axis="X", at=-0.062).location = (0, 0.062, 0)
    net_rack(0.064, 0.060)
    hull(0.058, 0.010, -0.024, 1.2, (0.56, 0.40, 0.28))
    hull(-0.052, 0.004, -0.026, 1.8, (0.48, 0.36, 0.27), 0.9)


@piece("landing@5")
def landing_modern():
    landing_stage(lambda k=1: CONCRETE(0.8 * k), lambda k=1: paint("planks^", (0.72 * k, 0.66 * k, 0.56 * k)), True)
    box("shed", (0.060, 0.044, 0.034), (-0.066, 0.064, 0.012), paint("corrugated", (0.62, 0.70, 0.74)), soft(0.001))
    solid("roof", [(-0.027, 0.028), (0, 0.040), (0.027, 0.028)], 0.034, paint("sheet", (0.60, 0.30, 0.24)), axis="X", at=-0.066).location = (0, 0.064, 0)
    net_rack(0.064, 0.060)
    hull(0.058, 0.010, -0.024, 1.2, (0.86, 0.88, 0.88))
    for n, (x, y) in enumerate(((0.030, 0.050), (0.040, 0.046), (0.034, 0.040))): box("box", (0.0090, 0.0070, 0.0050), (x, y, 0.001 + 0.003), paint("plaster", ((0.20, 0.42, 0.62), (0.80, 0.36, 0.20), (0.90, 0.90, 0.86))[n]), 0, (0, 0, n * 0.4))

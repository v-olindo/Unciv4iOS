"""Moles and sea walls as they were built in different ages and countries. The same axes as in coast.py: along x; for walls the sea is towards -y, for moles the open sea is towards +y and the harbour towards -y."""
import math
import random

import bmesh
import bpy

from bridges import COPING, IRON, CONCRETE, ROCK, STEEL, STONE, column, rocks, solid, state
from coast import FOOT, LONG, RUBBER, WATER, far, soft, tetrapods, tipped
from pieces import _keep, box, cut, disc, modifier, paint, rod

PIECES = {}


def piece(name):
    def keep(make):
        PIECES[name] = make
        return make
    return keep


def TRAVERTINE(k=1.0): return paint("ashlar", (0.97 * k, 0.91 * k, 0.79 * k), 0.8)
def POZZOLANA(k=1.0): return paint("concrete", (0.80 * k, 0.66 * k, 0.53 * k), 0.95)      # Roman concrete of volcanic ash: warm, coarse
def GRANITE(k=1.0): return paint("ashlar", (0.76 * k, 0.77 * k, 0.78 * k), 0.8)
def FITTED(k=1.0): return paint("rock", (0.74 * k, 0.72 * k, 0.66 * k), 0.9)
def PILE(k=1.0): return paint("planks", (0.90 * k, 0.82 * k, 0.70 * k), 0.95)       # oak that sun and salt have turned grey
def WETPILE(k=1.0): return paint("planks", (0.44 * k, 0.37 * k, 0.28 * k), 0.5)
def WEED(k=1.0): return paint("planks", (0.27 * k, 0.32 * k, 0.15 * k), 0.7)
def BOARDS(k=1.0): return paint("planks", (1.00 * k, 0.91 * k, 0.77 * k), 0.9)
def SHEET(k=1.0): return paint("metal", (0.46 * k, 0.33 * k, 0.26 * k), 0.8)


def block(size, at, material, inward, bevel, turn=(0, 0, 0)):
    """A stone in a wall, without the side that nobody sees: [inward] is where that looks, along x or y"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=at, rotation=turn)
    made = _keep("block", material)
    form = bmesh.new()
    form.from_mesh(made.data)
    form.normal_update()
    bmesh.ops.delete(form, geom=[f for f in form.faces if f.normal.x * inward[0] + f.normal.y * inward[1] > 0.9 or f.normal.z < -0.9], context="FACES")
    form.to_mesh(made.data)
    form.free()
    made.scale = size
    if bevel and not far(): modifier(made, "BEVEL", width=bevel, segments=1)
    return made


def circle(radius, sides): return [(radius * math.cos(2 * math.pi * k / sides), radius * math.sin(2 * math.pi * k / sides)) for k in range(sides)]


def band(y, out, at=-WATER, high=0.016, long=LONG, k=1.0):
    """What the tide leaves on a flat wall: a dark wet strip with weed below it. [out]: which way the wall looks"""
    box("wet", (long, 0.0016, high), (0, y + out * 0.0006, at + high * 0.75), paint("plaster", (0.36 * k, 0.33 * k, 0.26 * k), 0.4))
    box("weed", (long, 0.0026, high * 0.8), (0, y + out * 0.0010, at + high * 0.05), paint("plaster", (0.17 * k, 0.21 * k, 0.10 * k), 0.6))


# --- Rome and the cities of the Mediterranean: concrete that sets under water, faced with large cut blocks; the sea passes through arches, so that no sand gathers ---

def courses(y, out, high, low, material, seed, rows=3, thick=0.005):
    """Large blocks with sunk joints, each row moved by half a block"""
    if far(): return box("facing", (LONG, thick, high - low), (0, y, (high + low) / 2), material(1.0))
    chance = random.Random(seed)
    tall = (high - low) / rows
    for row in range(rows):
        edges = [-LONG / 2] + [x for x in ([-0.0166, 0.0166] if row % 2 else [-0.0333, 0.0, 0.0333])] + [LONG / 2]
        for a, b in zip(edges, edges[1:]):
            block((b - a - 0.0010, thick, tall - 0.0010), ((a + b) / 2, y + out * 0.0012 * chance.random(), low + (row + 0.5) * tall), material(0.90 + 0.16 * chance.random()), (0, -out), 0.0012)


@piece("Mediterranean/mole@1")
def roman_mole():
    """Arches as wide and high as the deck allows: from above one looks under them onto the water, and it has to be water that one sees"""
    body = solid("concrete", [(-0.040, FOOT), (-0.038, -0.006), (0.044, -0.006), (0.047, FOOT)], LONG / 2, POZZOLANA(1.06), axis="X")
    wide, spring = 0.0375, -0.0490
    sides = 10 if far() else 20
    arch = [(-wide, FOOT - 0.05)] + [(-wide * math.cos(math.pi * n / sides), spring + wide * math.sin(math.pi * n / sides)) for n in range(sides + 1)] + [(wide, FOOT - 0.05)]
    cut(body, solid("opening", arch, 0.2, POZZOLANA(0.92)))
    for y, out in ((-0.0395, -1), (0.0455, 1)):
        if not far():
            # A ring of wedge stones round each opening
            for n in range(11):
                a, b = math.pi * (n + 0.06) / 11, math.pi * (n + 0.94) / 11
                def at(t, r): return (-r * math.cos(t), spring + r * math.sin(t))
                solid("voussoir", [at(a, wide), at(b, wide), at(b, 0.0445), at(a, 0.0445)], 0.0035, TRAVERTINE(0.94 + 0.08 * (n % 2)), at=y)
        for x in (-0.0440, 0.0440):
            box("pier", (0.0120, 0.0060, 0.062), (x, y, -0.050), TRAVERTINE(0.96), soft(0.0010))
            box("wet pier", (0.0126, 0.0066, 0.012), (x, y, -0.053), TRAVERTINE(0.50))
            box("weed", (0.0130, 0.0072, 0.080), (x, y, -0.099), paint("plaster", (0.20, 0.25, 0.12), 0.6))
    box("paving", (LONG, 0.076, 0.0050), (0, 0.002, -0.0030), paint("paving", (0.86, 0.82, 0.72)))
    for y in (-0.0375, 0.0425): box("cornice", (LONG, 0.0140, 0.0070), (0, y, -0.0015), TRAVERTINE(1.05), soft(0.0016))
    box("parapet", (LONG, 0.0120, 0.0190), (0, 0.0410, 0.0110), TRAVERTINE(1.0), soft(0.0010))
    box("parapet coping", (LONG, 0.0160, 0.0045), (0, 0.0410, 0.0220), TRAVERTINE(1.08), soft(0.0014))


@piece("Mediterranean/mole-head@1")
def roman_head():
    """An island of concrete in cut stone, in two steps"""
    sides = 12 if far() else 24
    column("drum", circle(0.096, sides), FOOT, -0.026, TRAVERTINE(0.88), top=0.97)
    column("ledge", circle(0.098, sides), -0.026, -0.0190, TRAVERTINE(1.02), soft(0.0016))
    column("upper", circle(0.080, sides), -0.0190, -0.001, TRAVERTINE(0.96))
    column("cornice", circle(0.085, sides), -0.001, 0.0065, TRAVERTINE(1.06), soft(0.0016))
    column("paving", circle(0.070, sides), 0.0060, 0.0072, paint("paving", (0.86, 0.82, 0.72)))
    if far(): return
    for n in range(8):
        a = 2 * math.pi * (n + 0.5) / 8
        disc("bollard", (0.0885 * math.cos(a), 0.0885 * math.sin(a), -0.0135), 0.0046, 0.0120, TRAVERTINE(0.9), "Z", 8)


@piece("Mediterranean/seawall@1")
def roman_sea_wall():
    """Cut blocks in courses, and cubes of concrete sunk before it"""
    solid("core", [(0.050, FOOT), (0.050, -0.004), (0.004, -0.004), (-0.004, FOOT)], LONG / 2, POZZOLANA(0.9), axis="X")
    courses(0.0005, -1, -0.004, -0.088, TRAVERTINE, 5)
    band(-0.0035, -1)
    box("cornice", (LONG, 0.0200, 0.0070), (0, 0.0060, -0.0010), TRAVERTINE(1.06), soft(0.0015))
    box("parapet", (LONG, 0.0120, 0.0170), (0, 0.0080, 0.0100), TRAVERTINE(1.0), soft(0.0010))
    chance = random.Random(8)
    for n in range(2 if far() else 4):
        x = (n + 0.5) * LONG / (2 if far() else 4) - LONG / 2
        size = 0.0200 + 0.006 * chance.random()
        box("cube", (size, size, size), (x, -0.022 - 0.014 * (n % 2), -0.061 - 0.006 * chance.random()), POZZOLANA(0.86 + 0.2 * chance.random()), soft(0.0018), (0.3 * (chance.random() - 0.5), 0.3 * (chance.random() - 0.5), chance.random() * 1.5))


# --- the Middle Ages: two rows of piles, held together by beams, with rubble thrown in between ---

def piles(line, high, seed, radius=0.0062):
    """Trunks of uneven height, green where the tide reaches"""
    chance = random.Random(seed)
    for n, (x, y) in enumerate(line):
        top = high + 0.010 * chance.random()
        r = radius * (0.85 + 0.3 * chance.random())
        k = 0.85 + 0.3 * chance.random()
        sides = 5 if far() else 6
        wet, weed = -WATER + 0.018 + 0.004 * chance.random(), -WATER + 0.005
        disc("pile", (x, y, (top + wet) / 2), r, top - wet, PILE(k), "Z", sides)
        disc("wet pile", (x, y, (wet + weed) / 2), r * 1.01, wet - weed, WETPILE(k), "Z", sides)
        disc("green pile", (x, y, (weed + FOOT) / 2), r * 1.06, weed - FOOT, WEED(k), "Z", sides)


@piece("mole@2")
def timber_mole():
    count = 4 if far() else 8
    row = [(n + 0.5) * LONG / count - LONG / 2 for n in range(count)]
    piles([(x, -0.046) for x in row] + [(x, 0.050) for x in row], -0.004, 21)
    for y in (-0.0535, 0.0575):
        for z in (-0.018, -0.046): box("waler", (LONG, 0.0055, 0.0075), (0, y, z), PILE(1.05) if z > -0.03 else WETPILE(1.1), soft(0.0010))
    box("fill", (LONG, 0.088, 0.16), (0, 0.002, -0.098), ROCK(0.85))
    chance = random.Random(22)
    n = 8 if far() else 18
    rocks([((i + chance.random()) / n * LONG - LONG / 2, 0.016 + 0.026 * chance.random(), -0.016 + 0.006 * chance.random(), 0.0130 + 0.008 * chance.random()) for i in range(n)], 23, 0.95)
    # A gangway of planks over the stones on the harbour side, and ties from row to row
    planks = 4 if far() else 11
    for i in range(planks):
        box("plank", (LONG / planks - 0.0009, 0.046 + 0.004 * chance.random(), 0.0032), ((i + 0.5) * LONG / planks - LONG / 2, -0.020, -0.0010 + 0.0008 * chance.random()), BOARDS(0.85 + 0.3 * chance.random()))
    for x in (-0.030, 0.030): box("tie", (0.0065, 0.112, 0.0060), (x, 0.002, -0.0085), PILE(1.1))
    rocks([((i + chance.random()) / (n // 3) * LONG - LONG / 2, 0.068 + 0.010 * chance.random(), -0.070, 0.022 + 0.008 * chance.random()) for i in range(n // 3)], 24, 0.85)


@piece("mole-head@2")
def timber_head():
    """A crib of piles round a footing of rubble masonry"""
    count = 12 if far() else 26
    piles([(0.094 * math.cos(2 * math.pi * n / count), 0.094 * math.sin(2 * math.pi * n / count)) for n in range(count)], 0.000, 25, 0.0068)
    column("fill", circle(0.088, 12 if far() else 18), FOOT, -0.016, ROCK(0.85))
    chance = random.Random(26)
    n = 8 if far() else 24
    rocks([(0.079 * math.cos(i * 2.399), 0.079 * math.sin(i * 2.399), -0.013, 0.015 + 0.008 * chance.random()) for i in range(n)], 26, 0.95)
    column("footing", circle(0.066, 12 if far() else 18), -0.030, 0.0060, paint("rubble", (0.80, 0.76, 0.68), 0.9), soft(0.0012), top=0.96)
    if far(): return
    for z in (-0.018, -0.044):
        ring = circle(0.1015, 13)
        for a, b in zip(ring, ring[1:] + ring[:1]): rod("waler", (*a, z), (*b, z), 0.0036, PILE(1.1), 5)


@piece("seawall@2")
def timber_sea_wall():
    """Planks behind piles, and stones thrown down before them"""
    box("bank", (LONG, 0.046, 0.19), (0, 0.027, -0.099), paint("dirt", (0.72, 0.62, 0.48)))
    count = 3 if far() else 6
    piles([((n + 0.5) * LONG / count - LONG / 2, -0.004) for n in range(count)], 0.004, 31)
    for n in range(1 if far() else 5):
        high = 0.076 if far() else 0.0150
        box("board", (LONG, 0.0045, high), (0, 0.0042, -0.042 if far() else -0.012 - n * 0.0156), BOARDS((0.95, 0.8, 0.66, 0.5, 0.42)[0 if far() else n]))
    box("capping", (LONG, 0.0130, 0.0060), (0, 0.0020, 0.0015), BOARDS(1.0), soft(0.0012))
    tipped(13, 33, 0.014, 0.034, -0.068, -0.052, 0.021)


# --- East Asia: boulders split and fitted without mortar, in a wall that curves back as it rises ---

def fitted(y, out, high, low, seed, curve=0.020):
    chance = random.Random(seed)
    solid("core", [(y - out * 0.03, FOOT), (y - out * 0.03, high), (y - out * curve, high), (y - out * curve * 0.35, (high + low) / 2), (y, low), (y, FOOT)][::1 if out < 0 else -1], LONG / 2, FITTED(0.50), axis="X")
    rows = 2 if far() else 3
    places = []
    for row in range(rows):
        t = (row + 0.5) / rows
        count = 3 if far() else (4 if row % 2 else 3)
        for n in range(count):
            places.append(((n + 0.5 + (0.25 if row % 2 else 0) + 0.2 * (chance.random() - 0.5)) * LONG / count - LONG / 2, y - out * curve * (1 - (1 - t) ** 0.5) + out * 0.000, low + (high - low) * t, (high - low) / rows * 1.35))
    for x, yy, z, size in places:
        turn = (0, 0.25 * (chance.random() - 0.5), 0.16 * (chance.random() - 0.5))
        block((LONG / (3 if far() else 3.4) * (0.90 + 0.2 * chance.random()), 0.013, size * 0.78), (x, yy, z), FITTED(0.84 + 0.30 * chance.random()), (0, -out), 0.0035, turn)


@piece("EastAsia/mole@1")
def asian_mole():
    fitted(-0.050, -1, -0.006, -0.090, 41, 0.012)
    fitted(0.060, 1, -0.006, -0.090, 42, 0.018)
    box("paving", (LONG, 0.086, 0.0060), (0, 0.000, -0.0030), paint("paving", (0.82, 0.81, 0.77)))
    for y in (-0.0400, 0.0420): box("kerb", (LONG, 0.0120, 0.0075), (0, y, 0.0005), COPING(), soft(0.0015))
    for x in (() if far() else (-0.025, 0.025)): box("post", (0.0070, 0.0070, 0.0190), (x, 0.0420, 0.0120), STONE(0.98), 0.0012)


@piece("EastAsia/mole-head@1")
def asian_head():
    sides = 8
    column("core", circle(0.100, sides), FOOT, -0.008, FITTED(0.55), top=0.84)
    chance = random.Random(43)
    rows = 2 if far() else 3
    for row in range(rows):
        count = 12 if far() else 16
        z = -0.084 + 0.078 * (row + 0.5) / rows
        for n in range(count):
            a = 2 * math.pi * (n + 0.5 * (row % 2)) / count
            r = (0.100 - 0.016 * (row + 0.5) / rows) * math.cos(math.pi / sides) / math.cos((a % (2 * math.pi / sides)) - math.pi / sides)
            block((0.014, 2 * math.pi * 0.1 / count * 0.98, 0.078 / rows * 1.02), (r * math.cos(a), r * math.sin(a), z), FITTED(0.84 + 0.30 * chance.random()), (-1, 0), 0.0032, (0, 0, a + 0.1 * (chance.random() - 0.5)))
    column("kerb", circle(0.088, sides), -0.008, 0.0050, COPING(), soft(0.0016))
    column("paving", circle(0.074, sides), 0.0045, 0.0062, paint("paving", (0.82, 0.81, 0.77)))


@piece("EastAsia/seawall@1")
def asian_sea_wall():
    box("bank", (LONG, 0.030, 0.19), (0, 0.035, -0.099), FITTED(0.5))
    fitted(-0.014, -1, -0.006, -0.092, 44, 0.020)
    box("kerb", (LONG, 0.0200, 0.0085), (0, 0.0100, -0.0010), COPING(), soft(0.0016))


# --- the age of coal: squared granite in regular courses, a steep smooth face, iron ---

@piece("mole@4")
def granite_mole():
    solid("heart", [(-0.044, FOOT), (-0.040, -0.006), (0.044, -0.006), (0.054, FOOT)], LONG / 2, GRANITE(0.7), axis="X")
    courses(-0.0425, -1, -0.006, -0.090, GRANITE, 51, 4)
    courses(0.0500, 1, -0.006, -0.090, GRANITE, 52, 4)
    band(-0.0455, -1); band(0.0530, 1)
    box("paving", (LONG, 0.084, 0.0050), (0, 0.002, -0.0030), paint("paving", (0.70, 0.71, 0.72)))
    box("coping", (LONG, 0.0140, 0.0085), (0, -0.0385, -0.0010), GRANITE(1.12), soft(0.0016))
    solid("parapet", [(0.0340, -0.002), (0.0340, 0.0260), (0.0520, 0.0260), (0.0505, -0.002)], LONG / 2, GRANITE(1.0), axis="X")
    box("parapet coping", (LONG, 0.0220, 0.0055), (0, 0.0430, 0.0280), GRANITE(1.14), soft(0.0016))
    if far(): return
    for s in (-0.0040, 0.0040): rod("ladder", (0.028 + s, -0.0490, -0.070), (0.028 + s, -0.0480, 0.004), 0.0008, IRON(0.8), 4)
    for n in range(7): rod("rung", (0.0240, -0.0486, -0.064 + n * 0.0100), (0.0320, -0.0486, -0.064 + n * 0.0100), 0.0007, IRON(0.8), 4)
    disc("bollard", (-0.020, -0.0320, 0.0070), 0.0042, 0.0120, IRON(0.55), "Z", 8)
    disc("bollard head", (-0.020, -0.0320, 0.0130), 0.0056, 0.0026, IRON(0.55), "Z", 8)


@piece("mole-head@4")
def granite_head():
    sides = 12 if far() else 24
    column("drum", circle(0.092, sides), FOOT, -0.004, GRANITE(0.92), top=0.92)
    if not far():
        for row in range(4): column("joint", circle(0.0905 - 0.0008 * row, sides), -0.078 + 0.018 * row, -0.0768 + 0.018 * row, GRANITE(0.45))
        column("weed", circle(0.0918, sides), -0.072, -0.056, paint("plaster", (0.20, 0.23, 0.12), 0.6))
    column("coping", circle(0.090, sides), -0.004, 0.0050, GRANITE(1.12), soft(0.0018))
    column("paving", circle(0.074, sides), 0.0045, 0.0062, paint("paving", (0.70, 0.71, 0.72)))
    if far(): return
    posts = circle(0.083, 16)
    for a, b in zip(posts, posts[1:] + posts[:1]):
        rod("post", (*a, 0.004), (*a, 0.0190), 0.0011, IRON(0.7), 4)
        rod("chain", (*a, 0.0170), (*b, 0.0170), 0.0006, IRON(0.7), 3)


@piece("seawall@4")
def granite_sea_wall():
    solid("heart", [(0.050, FOOT), (0.050, -0.004), (0.006, -0.004), (-0.014, FOOT)], LONG / 2, GRANITE(0.7), axis="X")
    courses(-0.0010, -1, -0.004, -0.092, GRANITE, 54, 4, 0.009)
    band(-0.0065, -1)
    box("coping", (LONG, 0.0220, 0.0080), (0, 0.0060, 0.0000), GRANITE(1.12), soft(0.0016))
    count = 2 if far() else 4
    for n in range(count): rod("post", ((n + 0.5) * LONG / count - LONG / 2, 0.0080, 0.003), ((n + 0.5) * LONG / count - LONG / 2, 0.0080, 0.0240), 0.0013, IRON(0.7), 4)
    for z in (0.0140, 0.0230): rod("rail", (-LONG / 2, 0.0080, z), (LONG / 2, 0.0080, z), 0.0009, IRON(0.7), 4)
    tipped(5, 55, 0.022, 0.020, -0.078, -0.064, 0.022)


# --- today: caissons cast ashore and sunk in a row, sheet piles on the side of the ships, tetrapods towards the sea ---

@piece("mole@5")
def caisson_mole():
    caisson = solid("caisson", [(-0.040, FOOT), (-0.040, -0.002), (0.048, -0.002), (0.048, FOOT)], LONG / 2 - 0.0008, CONCRETE(0.90), axis="X")
    if not far():
        # Chambers that swallow the waves
        for x in (-0.034, -0.0113, 0.0113, 0.034): cut(caisson, box("slot", (0.0120, 0.030, 0.0260), (x, 0.048, -0.040), CONCRETE(0.30)))
    band(0.0480, 1, high=0.010)
    solid("wave wall", [(0.026, -0.002), (0.026, 0.022), (0.032, 0.032), (0.050, 0.032), (0.045, 0.017), (0.048, -0.002)], LONG / 2, CONCRETE(1.02), axis="X")
    # Corrugated steel, rusty above the water and green below
    folds = 3 if far() else 6
    for n in range(folds):
        x = (n + 0.5) * LONG / folds - LONG / 2
        out = -0.0455 if n % 2 else -0.0415
        box("sheet pile", (LONG / folds * 1.02, 0.0040, 0.052), (x, out, -0.030), SHEET(0.9 + 0.15 * (n % 2)))
        box("wet sheet pile", (LONG / folds * 1.02, 0.0042, 0.050), (x, out, -0.081), paint("metal", (0.20, 0.22, 0.13), 0.7))
    box("capping beam", (LONG, 0.0150, 0.0110), (0, -0.0400, -0.0020), CONCRETE(1.06), soft(0.0014))
    box("line", (LONG, 0.0036, 0.0010), (0, -0.0440, 0.0040), paint("plaster", (0.95, 0.74, 0.16), 0.6))
    if not far():
        for x in (-0.025, 0.025): disc("tyre", (x, -0.0500, -0.030), 0.0095, 0.0060, RUBBER(), "Y", 10)
    chance = random.Random(9)
    n = 4 if far() else 9
    tetrapods([((i + 0.5 * chance.random()) * LONG / n - LONG / 2, 0.070 + 0.022 * (i % 3), -0.036 - 0.014 * (i % 3), 0.0185) for i in range(n)], 9)


@piece("seawall@5")
def stepped_sea_wall():
    """Steps of concrete that break the waves and that people sit on, a curved wall behind them, tetrapods in the water"""
    solid("wall", [(0.050, FOOT), (0.050, -0.004), (0.020, 0.018), (0.008, 0.018), (0.003, 0.006), (0.008, -0.008), (0.008, FOOT)], LONG / 2, CONCRETE(0.98), axis="X")
    for n in range(4): box("step", (LONG - 0.0010, 0.0120, 0.19 - 0.0125 * n), (0, 0.002 - 0.0115 * n, -0.014 - 0.0125 * n - (0.19 - 0.0125 * n) / 2), CONCRETE((0.96, 0.90, 0.80, 0.42)[n]), soft(0.0010))
    chance = random.Random(3)
    n = 2 if far() else 5
    tetrapods([((i + 0.5 + 0.5 * (chance.random() - 0.5)) * LONG / n - LONG / 2, -0.056 - 0.014 * (i % 2), -0.060 - 0.006 * (i % 3), 0.0160) for i in range(n)], 3)

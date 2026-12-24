"""Worked land through the ages: farms, pastures and mines as each era and culture had them. See docs/ios-port/3D-improvements.md for what is shown when,
and why. Sizes are those of the houses in the cities: a storey is 0.05. Works.kt puts everything on the map at 1.4 times that.

Names are `works/what@era` for everybody and `works/Culture/what@era`; WorkModels.kt says which one is taken.
Animals are drawn nearly twice as large as they were, or nobody would see them.
"""
import math
import numpy as np
import works
from cultures import BRICK, FIELD, GREY, GREYTILE, MUD, SHINGLE, SLATE, THATCH, WHITE, hut
from houses import DARK, TIMBER, Style, block, roof
from mesh import Paint, FOOT, WALL, ROOF, NATION1
from modern import ASPHALT, CONCRETE, FLAT, RUST, SHEET, chimney
from roman import TERRACOTTA
from wonders import STEEL, opening
from works import HAY, OLD_WOOD, WOOD, crag, fire, heap, log, wheel, work

EARTH = Paint("dirt", (0.80, 0.68, 0.54))
SPOIL = Paint("dirt", (0.72, 0.66, 0.60))
CLIFF = Paint("rock", (0.62, 0.53, 0.44))
ORE = Paint("rock", (1, 1, 1), ROOF)             # Works.kt gives it the colour of what is mined
WATTLE = Paint("wattle", (0.86, 0.72, 0.54))
RED = Paint("planks", (0.82, 0.32, 0.25))
IRON = STEEL.shade(0.5)


# --- helpers ---

def sweep(m, profile, a0, a1, parts, paints, squash=1.0, x=0.0, z=0.0):
    """Outline of (radius, height) carried around an arc, counterclockwise from above; seen from outside where it goes from large to small radius"""
    if m.far: parts = max(3, parts // 2)
    def at(a, r, h): return (x + math.cos(a) * r, h, z - math.sin(a) * r * squash)
    for i in range(parts):
        a, b = a0 + (a1 - a0) * i / parts, a0 + (a1 - a0) * (i + 1) / parts
        for (r0, h0), (r1, h1), paint in zip(profile, profile[1:], paints):
            m.sheet(at(a, r0, h0), at(b, r0, h0), at(b, r1, h1), at(a, r1, h1), paint)


def pit(m, x, z, r, h=0.018, earth=SPOIL, plain=False):
    """Mouth of a shaft in a ring of what came out of it"""
    if m.far or plain:
        m.lathe([(r * 1.9, -0.03), (r * 1.2, h)], 8, earth, x, 0, z)
        return m.lathe([(r * 1.2, h), (0, h)], 8, DARK.shade(0.5), x, 0, z)
    m.lathe([(r * 1.9, -0.03), (r * 1.5, h * 0.7), (r * 1.15, h), (r, h * 0.5)], 11, earth, x, 0, z)
    m.lathe([(r * 1.02, h * 0.52), (0, h * 0.52)], 9, DARK.shade(0.5), x, 0, z)


def frame(m, x, z, w, h, r=0.0026, paint=WOOD, turn=0.0):
    """Two trestles with a beam"""
    with m.at(x, z, 0, turn):
        for s in (-1, 1):
            for t in (-1, 1): m.bar((s * w / 2, -0.02, t * w * 0.34), (s * w / 2, h, 0), r, paint, sides=3 if m.far else 4)
        m.bar((-w / 2 - 0.006, h, 0), (w / 2 + 0.006, h, 0), r * 1.6, paint, sides=4)


def windlass(m, x, z, turn=0.0):
    frame(m, x, z, 0.034, 0.034, turn=turn)
    with m.at(x, z, 0, turn):
        m.bar((0, 0.034, 0), (0, 0.004, 0), 0.0009, DARK, sides=3)
        if m.fine:
            for s in (-1, 1): m.bar((s * 0.024, 0.034, 0), (s * 0.024, 0.046, 0.004), 0.0014, WOOD, sides=3)


def basket(m, x, z, y=0.0, full=ORE):
    if m.far: return
    m.lathe([(0.006, y), (0.0085, y + 0.010), (0, y + 0.013)], 6, WATTLE, x, 0, z)
    if m.fine: m.lathe([(0.0075, y + 0.010), (0, y + 0.015)], 6, full, x, 0, z)


def rails(m, x0, z0, x1, z1):
    length, turn = math.hypot(x1 - x0, z1 - z0), math.atan2(-(z1 - z0), x1 - x0)
    with m.at((x0 + x1) / 2, (z0 + z1) / 2, 0, turn):
        for s in (-1, 1): m.box(length, 0.004, 0.0026, IRON, 0, 0.001, s * 0.008)
        if m.fine:
            for i in range(int(length / 0.018)): m.box(0.006, 0.002, 0.026, WOOD.shade(0.6), (i + 0.5) * 0.018 - length / 2)


def tub(m, x, z, turn=0.0, paint=OLD_WOOD, load=ORE):
    with m.at(x, z, 0.004, turn):
        m.box(0.028, 0.014, 0.018, paint, 0, 0.004, 0)
        m.lathe([(0.011, 0.016), (0.006, 0.023), (0, 0.025)], 6, load)


def shed(m, w, d, h, wall, top, rise=0.024, x=0.0, z=0.0, turn=0.0, door=0.011, over=0.007):
    """The plainest building there is: walls, a pitched roof along the longer side, a dark door in front"""
    with m.at(x, z, 0, turn):
        m.box(w, h, d, wall, foot=FOOT)
        m.gable(w, d, h, rise, top, wall, over)
        if door: opening(m, 0, -0.01, min(h * 0.86, 0.034), d / 2 + 0.0008, door, DARK, False)


def portal(m, x, z, w=0.024, h=0.034, prop=WOOD):
    """Mouth of an adit, held up by props"""
    opening(m, x, -0.01, h, z + 0.0008, w / 2, Paint("planks", (0.05, 0.045, 0.04)), False)
    for s in (-1, 1): m.box(0.0055, h + 0.002, 0.007, prop, x + s * (w / 2 + 0.002), 0, z + 0.002, foot=FOOT)
    m.box(w + 0.016, 0.006, 0.009, prop.shade(1.1), x, h, z + 0.002, bottom=True)


def bank(m, seed, high=1.0, paint=CLIFF):
    """Where people have cut into the slope behind: a ragged face in an arc, broken rock at its foot, turf hanging over the edge"""
    rng = np.random.default_rng(seed)
    n = 12 if m.fine else 6
    k = 1 if m.fine else 2
    wobble = rng.uniform(-0.016, 0.016, 13)
    tall = high * (0.074 * np.sin(np.linspace(0.12, math.pi - 0.12, 13)) ** 0.6 + rng.uniform(-0.008, 0.010, 13))
    def at(i, out, h):
        a = math.pi * (0.06 + 0.88 * i / 12)
        r = 0.158 + wobble[i] + out
        return (math.cos(a) * r * 1.22, h, 0.010 - math.sin(a) * r)
    for i in range(n):
        i, j = i * k, (i + 1) * k
        m.sheet(at(j, -0.012, -0.03), at(i, -0.012, -0.03), at(i, 0.004, tall[i]), at(j, 0.004, tall[j]), paint.shade(rng.uniform(0.90, 1.12)))
        m.sheet(at(j, 0.004, tall[j]), at(i, 0.004, tall[i]), at(i, 0.105, -0.05), at(j, 0.105, -0.05), Paint("garden", (0.74, 0.72, 0.60)))
    for i in range(5 if m.fine else 2):
        a = rng.uniform(0.15, 0.85) * math.pi
        r = rng.uniform(0.011, 0.020)
        crag(m, math.cos(a) * 0.168, 0.012 - math.sin(a) * 0.132, r, r * 1.1, paint.shade(1.12), seed + i, 6)


def loft(m, stations, sides, paint):
    """Body through ellipses across the x axis, given as (x, y, half height, half width, brightness); closed at both ends"""
    rows = []
    for x, y, h, w, bright in stations:
        row = []
        for s in range(sides + 1):
            t = 2 * math.pi * (s + 0.5) / sides
            n = np.array((0.0, math.cos(t) / max(h, 1e-6), math.sin(t) / max(w, 1e-6)))
            row.append(m.vertex((x, y + math.cos(t) * h, math.sin(t) * w), n / np.linalg.norm(n), x * 1.2, 0.74 + 0.18 * math.cos(t), paint.shade(bright * (0.90 + 0.12 * math.cos(t)))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for s in range(sides): m.tri += [(a[s], b[s + 1], b[s]), (a[s], a[s + 1], b[s + 1])]
    for (x, y, h, w, bright), way in ((stations[0], -1), (stations[-1], 1)):
        ring = [(x, y + math.cos(2 * math.pi * (s + 0.5) / sides) * h, way * math.sin(2 * math.pi * (s + 0.5) / sides) * w) for s in range(sides)]
        m.face(ring, [(p[2] * 0.3, 0.74 + 0.1 * math.cos(s)) for s, p in enumerate(ring)], paint.shade(bright * 0.92), (way, 0, 0))


# legs, half height and half width of the trunk, poll (forward of the middle, above the back), length of the head, dark head
BUILD = {
    "cow": (0.40, 0.20, 0.165, (0.66, 0.10), 0.24, 1.0), "buffalo": (0.34, 0.22, 0.19, (0.66, 0.04), 0.24, 1.0), "sheep": (0.30, 0.23, 0.21, (0.60, 0.10), 0.20, 0.35),
    "goat": (0.40, 0.17, 0.12, (0.60, 0.22), 0.20, 0.9), "horse": (0.56, 0.165, 0.135, (0.68, 0.34), 0.27, 0.9), "llama": (0.50, 0.17, 0.14, (0.56, 0.52), 0.19, 0.95),
    "pig": (0.17, 0.20, 0.17, (0.52, -0.02), 0.22, 1.0), "camel": (0.62, 0.18, 0.14, (0.78, 0.32), 0.22, 0.95),
}


def beast(m, size, coat, kind, x=0.0, z=0.0, turn=0.0, pose="stand"):
    """Four-legged, looking along x. [size]: length of the body"""
    legs, h, w, (px, py), head, dark = BUILD[kind]
    if pose == "lie": legs = -0.03
    c = legs + h
    top = c + h
    if pose == "graze": px, py = 0.76, -top + 0.17
    with m.at(x, z, 0, turn, size):
        sides = 6 if m.fine else 4
        trunk = [(-0.50, c + 0.05, h * 0.45, w * 0.45, 0.95), (-0.42, c + 0.03, h * 0.92, w * 0.86, 1.0), (-0.12, c, h * 1.0, w * 1.02, 1.0), (0.18, c, h * 1.0, w * 0.98, 1.0), (0.38, c + 0.03, h * 0.90, w * 0.74, 0.98)]
        neck = [(0.50 if pose != "graze" else 0.52, c + h * 0.45 if pose != "graze" else c, h * 0.62, w * 0.46, 0.96),
                (px, top + py, head * 0.42, head * 0.32, 0.9 * dark), (px + head * (0.45 if pose != "graze" else 0.20), top + py - head * (0.18 if pose != "graze" else 0.42), head * 0.32, head * 0.27, 0.85 * dark),
                (px + head * (0.95 if pose != "graze" else 0.42), top + py - head * (0.42 if pose != "graze" else 0.80), head * 0.18, head * 0.19, 0.70 * dark)]
        if m.far:
            # A few pixels: one wedge that reaches down to where the legs would end
            low = top * 0.42
            return loft(m, [(-0.46, top - low, low, w * 0.8, 0.82), (0.36, top - low, low, w * 0.8, 0.88), (px + head * 0.6, max(0.08, top + py - head * 0.2), head * 0.4, head * 0.3, 0.8 * dark)], 3, coat)
        loft(m, trunk + neck, sides, coat)
        if pose != "lie":
            shank = coat.shade(0.66 if kind != "sheep" else 0.40)
            for a in (-0.36, 0.31):
                for s in (-1, 1) if m.fine else (0,): m.bar((a, legs + h * 0.6, s * w * 0.62), (a + 0.02, -0.02, s * w * 0.62), 0.062 if m.fine else 0.09, shank, 0.030, 3)
        if m.fine:
            y = top + py
            if kind in ("cow", "buffalo", "goat"):
                back, out, up = {"cow": (0.02, 0.19, 0.17), "buffalo": (-0.20, 0.21, 0.06), "goat": (-0.12, 0.06, 0.22)}[kind]
                for s in (-1, 1): m.bar((px + 0.02, y + head * 0.36, s * 0.05), (px + back, y + head * 0.36 + up, s * out), 0.024, Paint("plaster", (0.82, 0.76, 0.64)), 0.008, 3)
            elif kind != "pig":
                for s in (-1, 1): m.bar((px, y + head * 0.34, s * 0.045), (px - 0.02, y + head * 0.75, s * 0.06), 0.022, coat.shade(0.7 * dark), 0.006, 3)
            if kind == "horse": m.bar((0.44, top + 0.02, 0), (px - 0.03, y + head * 0.36, 0), 0.034, Paint("felt", (0.20, 0.15, 0.12)), sides=3)
            tail = Paint("felt", (0.20, 0.15, 0.12)) if kind == "horse" else coat.shade(0.8)
            if kind in ("cow", "buffalo", "horse"): m.bar((-0.49, c + h * 0.5, 0), (-0.56, max(0.02, c - 0.24), 0), 0.026, tail, 0.018, 3)
            if kind == "camel": m.lathe([(0.17, top - 0.06), (0.11, top + 0.14), (0, top + 0.22)], 6, coat)


COAT = Paint("felt", (1, 1, 1), WALL)            # Works.kt: colour of the breed
OX = Paint("felt", (0.70, 0.48, 0.32))
BAY = Paint("felt", (0.50, 0.32, 0.21))


def man(m, x, z, cloth=(0.70, 0.52, 0.38), h=0.034):
    if m.far: return      # less than a pixel
    m.lathe([(h * 0.17, -0.004), (h * 0.13, h * 0.45), (h * 0.18, h * 0.72), (h * 0.05, h * 0.84)], 5, Paint("cloth", cloth), x, 0, z)
    m.lathe([(h * 0.06, h * 0.80), (h * 0.11, h * 0.90), (0, h * 1.02)], 5, Paint("plaster", (0.66, 0.46, 0.34)), x, 0, z)


# --- along the edges of fields: 0.2 long ---

@work("hedge")
def hedge(m):
    """One lumpy ridge instead of single bushes: an eighth of the triangles"""
    rng = np.random.default_rng(3)
    n = 5 if m.fine else 1
    green = Paint("foliage", (0.50, 0.62, 0.42))
    rows = []
    for i in range(n + 1):
        end = i in (0, n)
        w, h = (0.013, 0.031) if end else (rng.uniform(0.012, 0.018), rng.uniform(0.028, 0.044))
        ring = [(w * 1.1, -0.015), (w * 1.15, h * 0.40), (w * 0.62, h * 0.86), (-w * 0.62, h * 0.86), (-w * 1.15, h * 0.40), (-w * 1.1, -0.015)] if m.fine else [(w * 1.2, -0.015), (0, h * 1.1), (-w * 1.2, -0.015)]
        x = -0.1 + 0.2 * i / n
        rows.append([m.vertex((x, y, z + (0 if end else rng.uniform(-0.004, 0.004))), (0, 0.55 if y > 0.02 else 0.1, math.copysign(0.8, z) if z else 0), i / n * 0.25, 0.1 + 0.8 * k / (len(ring) - 1), green.shade(0.60 if y < 0 else 0.86 if y < h * 0.5 else 1.12)) for k, (z, y) in enumerate(ring)])
    for a, b in zip(rows, rows[1:]):
        for k in range(len(a) - 1): m.tri += [(a[k], b[k], b[k + 1]), (a[k], b[k + 1], a[k + 1])]


@work("fence")
def fence(m):
    """Posts and two rails"""
    for y in (0.012, 0.026): m.box(0.2, 0.0042, 0.003, WOOD.shade(1.05), 0, y, 0)
    if m.fine:
        for x in (-0.066, 0.0, 0.066): m.box(0.006, 0.036, 0.006, WOOD.shade(0.8), x, 0, 0, foot=-0.02)


@work("hurdle")
def hurdle(m):
    """Woven rods between stakes"""
    m.box(0.2, 0.026, 0.0036, WATTLE, foot=-0.02)
    if m.fine:
        for x in (-0.080, -0.027, 0.027, 0.080): m.box(0.0042, 0.034, 0.0062, TIMBER, x, 0, 0, foot=-0.02)


@work("drystone")
def drystone(m):
    """Low, weathered and overgrown: pale walls would lie over the fields like a net"""
    stone = Paint(FIELD.strip, (0.50, 0.46, 0.35))
    if m.fine: return m.box(0.2, 0.017, 0.009, stone, foot=-0.04)
    for s in (1, -1): m.sheet((-0.1 * s, -0.03, 0.005 * s), (0.1 * s, -0.03, 0.005 * s), (0.1 * s, 0.017, 0), (-0.1 * s, 0.017, 0), stone)


@work("wire")
def wire(m):
    """Posts, and strands so thin that only their shine is seen"""
    for x in (-0.066, 0.0, 0.066) if m.fine else (-0.05, 0.05): m.box(0.0036, 0.034, 0.0036, OLD_WOOD, x, 0, 0, foot=-0.02)
    if m.fine:
        for y in (0.014, 0.022, 0.030): m.box(0.2, 0.0009, 0.0009, IRON.shade(1.3), 0, y, 0)


@work("worm")
def worm(m):
    """Split rails stacked in a zigzag, without posts"""
    for i in range(2):
        s = 1 if i else -1
        a, b = (-0.1 + 0.1 * i, 0.011 * s * -1), (0.1 * i, 0.011 * s)
        for k in range(3 if m.fine else 1):
            y = 0.006 + 0.010 * k if m.fine else 0.016
            m.bar((a[0] - 0.008, y, a[1]), (b[0] + 0.008, y + 0.003, b[1]), 0.0036 if m.fine else 0.007, OLD_WOOD.shade(0.62 + 0.08 * k), sides=4)


@work("thorn")
def thorn(m):
    """Cut acacia piled up"""
    rng = np.random.default_rng(5)
    dry = Paint("foliage", (0.72, 0.56, 0.40))
    n = 4 if m.fine else 1
    for i in range(n):
        x = (i + 0.5) / n * 0.2 - 0.1
        m.lathe([(0.030 if m.fine else 0.10, -0.012), (0.024 if m.fine else 0.09, 0.016), (0, 0.030)], 5 if m.fine else 6, dry.shade(rng.uniform(0.85, 1.1)), x, 0, 0, turn=rng.uniform(0, 6)) if m.fine else m.box(0.2, 0.024, 0.024, dry, foot=-0.02)
        if m.fine:
            for _ in range(3):
                a = rng.uniform(-1, 1)
                m.bar((x, 0.008, 0), (x + a * 0.03, rng.uniform(0.028, 0.042), rng.uniform(-0.024, 0.024)), 0.0014, OLD_WOOD, sides=3)


# --- what stands in fields ---

@work("plough")
def plough(m):
    """Two oxen under a yoke, an ard, a man behind it"""
    for s in (-1, 1): beast(m, 0.050, OX.shade(1 + 0.12 * s), "cow", 0.045, s * 0.013)
    m.bar((0.066, 0.036, -0.018), (0.066, 0.036, 0.018), 0.0022, WOOD, sides=4)
    m.bar((0.066, 0.034, 0), (-0.030, 0.004, 0), 0.0018, WOOD, sides=3)
    m.bar((-0.018, -0.004, 0), (-0.046, 0.022, 0), 0.0020, WOOD, sides=3)
    man(m, -0.056, 0.0)


@work("Oceania/plough", "Mesoamerica/plough", "Andes/plough", "NorthAmerica/plough", "SubSaharan/plough")
def diggers(m):
    """No draught animals: people with digging sticks or hoes in a row"""
    for i, x in enumerate((-0.040, 0.0, 0.038)):
        z = 0.008 * (i % 2)
        man(m, x, z, ((0.80, 0.66, 0.46), (0.66, 0.40, 0.30), (0.86, 0.80, 0.70))[i])
        m.bar((x + 0.010, -0.004, z + 0.004), (x + 0.003, 0.030, z + 0.004), 0.0012, TIMBER, sides=3)


@work("plough@4")
def horse_plough(m):
    for s in (-1, 1): beast(m, 0.054, BAY.shade(1 + 0.15 * s), "horse", 0.045, s * 0.013)
    m.bar((0.020, 0.018, 0), (-0.040, 0.004, 0), 0.0022, IRON, sides=3)
    m.bar((-0.022, 0.004, 0), (-0.052, 0.024, 0), 0.0016, WOOD, sides=3)
    man(m, -0.060, 0, (0.46, 0.48, 0.54))


def tyre(m, x, z, r, w):
    with m.at(x, z, r):
        for s in (1, -1):
            with m.at(0, s * w / 2, 0, 0 if s > 0 else math.pi): m.face([(math.sin(-k * math.pi / 5) * r, math.cos(k * math.pi / 5) * r, 0) for k in range(10)], [(0.01, 0.5)] * 10, Paint("concrete", (0.20, 0.20, 0.21)))
        for k in range(10 if m.fine else 0):
            a, b = k * math.pi / 5, (k + 1) * math.pi / 5
            m.face([(math.sin(a) * r, math.cos(a) * r, w / 2), (math.sin(b) * r, math.cos(b) * r, w / 2), (math.sin(b) * r, math.cos(b) * r, -w / 2), (math.sin(a) * r, math.cos(a) * r, -w / 2)], [(0, 0), (.01, 0), (.01, .3), (0, .3)], Paint("concrete", (0.26, 0.26, 0.27)))


@work("plough@5")
def tractor(m):
    body = Paint("metal", (0.70, 0.22, 0.16))
    m.box(0.034, 0.016, 0.013, body, 0.014, 0.010, 0)
    m.box(0.018, 0.012, 0.020, body.shade(0.9), -0.010, 0.008, 0)
    m.box(0.008, 0.010, 0.012, DARK, -0.014, 0.020, 0)
    m.bar((0.018, 0.026, 0.003), (0.018, 0.044, 0.003), 0.0012, IRON, sides=3)
    for s in (-1, 1):
        tyre(m, -0.010, s * 0.014, 0.014, 0.006)
        tyre(m, 0.026, s * 0.009, 0.007, 0.004)
    m.box(0.012, 0.004, 0.044, IRON, -0.046, 0.004, 0)
    m.bar((-0.020, 0.010, 0), (-0.044, 0.008, 0), 0.0014, IRON, sides=3)
    if m.fine: man(m, -0.014, 0.0, (0.40, 0.46, 0.60))


@work("plough@6")
def combine(m):
    green = Paint("metal", (0.28, 0.56, 0.24))
    m.box(0.050, 0.026, 0.030, green, 0, 0.012, 0)
    m.box(0.016, 0.018, 0.024, Paint("curtain", (0.5, 0.6, 0.7)), 0.020, 0.030, 0, top=green)
    m.box(0.026, 0.008, 0.026, green.shade(0.85), -0.010, 0.038, 0)
    m.bar((-0.016, 0.042, 0.010), (-0.020, 0.052, 0.046), 0.0028, green, sides=4)
    m.box(0.012, 0.012, 0.074, Paint("metal", (0.85, 0.70, 0.20)), 0.044, 0.003, 0)
    for s in (-1, 1):
        tyre(m, 0.016, s * 0.017, 0.014, 0.008)
        tyre(m, -0.020, s * 0.015, 0.008, 0.006)


@work("stooks")
def stooks(m):
    """Sheaves set up to dry, in a row"""
    for i in range(5 if m.fine else 3):
        x = (i - 2) * 0.034 if m.fine else (i - 1) * 0.055
        z = 0.006 * (-1) ** i
        m.lathe([(0.0135, -0.004), (0.0060, 0.020), (0.0100, 0.030), (0, 0.029)], 6, HAY.shade(0.95 + 0.08 * (i % 2)), x, 0, z)


@work("stooks@6")
def round_bales(m):
    for i, (x, z) in enumerate(((-0.066, 0.004), (-0.020, -0.012), (0.030, 0.010), (0.074, -0.006))):
        with m.at(x, z, 0.013, 0.5 + i): loft(m, [(-0.012, 0, 0.0145, 0.0145, 0.92), (0.012, 0, 0.0145, 0.0145, 1.0)], 10 if m.fine else 6, HAY)


@work("lateral")
def lateral(m):
    """Irrigator on wheels, 0.5 long, spraying as it creeps along"""
    pipe = Paint("steel", (0.86, 0.90, 0.94))
    m.bar((-0.25, 0.040, 0), (0.25, 0.040, 0), 0.0022, pipe, sides=4)
    for i in range(5):
        x = -0.24 + 0.12 * i
        for s in (-1, 1):
            m.bar((x, 0.040, 0), (x, 0.004, s * 0.014), 0.0014, pipe, sides=3)
            if m.fine: tyre(m, x, s * 0.014, 0.006, 0.003)
        if i < 4 and m.fine: m.bar((x, 0.038, 0), (x + 0.06, 0.030, 0), 0.0009, pipe, sides=3); m.bar((x + 0.06, 0.030, 0), (x + 0.12, 0.038, 0), 0.0009, pipe, sides=3)


# --- farmyards ---

@work("threshing")
def threshing(m):
    """Round paved floor, oxen treading out the grain around a post"""
    m.lathe([(0.070, FOOT), (0.070, 0.006), (0, 0.006)], 18, Paint("cobbles", (0.98, 0.90, 0.74)))
    m.lathe([(0.052, 0.006), (0.048, 0.010), (0.022, 0.009), (0.0, 0.007)], 14, HAY.shade(1.05))
    if m.fine: m.bar((0, 0, 0), (0, 0.032, 0), 0.0018, TIMBER, sides=4)
    beast(m, 0.044, OX, "cow", 0.022, 0.026, 0.5)
    beast(m, 0.044, OX.shade(1.2), "cow", 0.030, 0.012, 0.5)
    man(m, -0.024, 0.016, (0.86, 0.80, 0.66))
    heap(m, -0.056, -0.044, 0.018, 0.020, Paint("thatch", (1.10, 0.84, 0.44)))


@work("barn")
def first_barn(m):
    """A round house of the first farmers' kind with its store on four posts, out of reach of damp and mice"""
    hut(m, 0.046, 0.026, WATTLE, THATCH.shade(0.94), 0.058, -0.045, 0.0)
    for a in (-1, 1):
        for b in (-1, 1): m.bar((0.052 + a * 0.015, -0.03, b * 0.013), (0.052 + a * 0.015, 0.018, b * 0.013), 0.0028, TIMBER, sides=4)
    m.box(0.042, 0.022, 0.036, WATTLE, 0.052, 0.018, 0, bottom=True)
    m.gable(0.042, 0.036, 0.040, 0.026, THATCH, WATTLE, 0.007, 0.052, 0)


@work("barn@1")
def plank_barn(m):
    shed(m, 0.130, 0.072, 0.034, Paint("planks", (0.74, 0.60, 0.46)), THATCH, 0.050, door=0.014, over=0.012)


@work("barn@2")
def tithe_barn(m):
    """Long, high roof on low walls, waggon porch in the middle"""
    m.box(0.200, 0.036, 0.086, Paint("rubble", (0.92, 0.86, 0.76)), foot=FOOT)
    m.gable(0.200, 0.086, 0.036, 0.066, THATCH.shade(0.92), Paint("planks", (0.62, 0.48, 0.36)), 0.010)
    with m.at(0, 0.030, 0, math.pi / 2):
        m.box(0.062, 0.050, 0.046, Paint("planks", (0.66, 0.52, 0.40)), foot=FOOT)
        m.gable(0.062, 0.046, 0.050, 0.028, THATCH.shade(0.92), Paint("planks", (0.66, 0.52, 0.40)), 0.006)
    opening(m, 0, -0.01, 0.044, 0.0618, 0.016, DARK, False)
    if m.fine:
        for x in (-0.075, -0.045, 0.045, 0.075): m.box(0.007, 0.030, 0.010, FIELD, x, 0, 0.047, foot=FOOT)


@work("barn@3")
def brick_barn(m):
    """Of the enclosed farms: brick, tall doors, slits to air the crop, a round stack yard beside it"""
    red = Paint("brick", (0.86, 0.56, 0.45))
    m.box(0.150, 0.056, 0.074, red, foot=FOOT)
    m.gable(0.150, 0.074, 0.056, 0.042, Paint("tiles", (0.78, 0.46, 0.36)), red, 0.006)
    opening(m, 0, -0.01, 0.050, 0.0378, 0.015, Paint("planks", (0.40, 0.30, 0.22)), False)
    if m.fine:
        for x in (-0.055, -0.032, 0.032, 0.055): opening(m, x, 0.022, 0.034, 0.0376, 0.0015, DARK, False)
    m.lean(0.060, 0.034, 0.024, 0.038, Paint("tiles", (0.78, 0.46, 0.36)), red, -0.105, 0.020, -math.pi / 2)


@work("barn@4")
def steam_barn(m):
    """High farming: the brick barn with an engine house, stack and slate roofs"""
    red = Paint("brick", (0.84, 0.52, 0.42))
    m.box(0.150, 0.060, 0.074, red, foot=FOOT)
    m.gable(0.150, 0.074, 0.060, 0.040, SLATE, red, 0.005)
    opening(m, -0.030, -0.01, 0.050, 0.0378, 0.015, Paint("planks", (0.24, 0.32, 0.26)), False)
    shed(m, 0.050, 0.056, 0.036, red, SLATE, 0.022, 0.104, 0.010, math.pi / 2, over=0.004)
    chimney(m, 0.104, -0.040, 0.120, 0.0065)


@work("America/barn@3")
def gambrel_barn(m): works.red_barn(m)


@work("barn@5")
def dutch_barn(m):
    """Bent iron roof over stacked hay, open on all sides, and a tower silo"""
    w, d, h = 0.140, 0.076, 0.060
    for x in (-0.066, 0.0, 0.066):
        for s in (-1, 1): m.box(0.004, h, 0.004, IRON, x, 0, s * 0.035, foot=FOOT)
    m.box(0.118, 0.046, 0.062, HAY.shade(0.95), -0.008, 0, 0)
    m.vault(w, d, h, 0.026, Paint("corrugated", (0.80, 0.42, 0.34)), Paint("corrugated", (0.70, 0.38, 0.32)), over=0.005, parts=8)
    m.lathe([(0.020, FOOT), (0.020, 0.112)], 12, CONCRETE.shade(0.95), 0.104, 0, -0.012)
    m.dome(0.0205, 0.014, 0.112, Paint("sheet", (0.86, 0.90, 0.94)), 12, 0.104, -0.012, 3)


def clear_span(m, wall, roof, bins, w=0.170, d=0.090, h=0.046, rise=0.030):
    """Clear span of sheet steel with a pitched roof, skylights and tall doors, bins for the grain beside it. The colours are what tells it from a lorry."""
    skin = Paint("corrugated", wall)
    top = Paint("corrugated", roof)
    m.box(w, h, d, skin, foot=FOOT)
    m.gable(w, d, h, rise, top, skin, 0.006)
    for x in (-0.045, 0.035): m.sheet((x - 0.022, 0, d / 2 + 0.0008), (x + 0.022, 0, d / 2 + 0.0008), (x + 0.022, 0.036, d / 2 + 0.0008), (x - 0.022, 0.036, d / 2 + 0.0008), Paint("planks", (0.34, 0.30, 0.26)), fit=True)
    m.lean(0.070, 0.040, 0.022, 0.034, top, skin, -0.030, -d / 2 - 0.020, math.pi)
    for z in bins:
        m.lathe([(0.021, FOOT), (0.021, 0.060)], 12, Paint("corrugated", (0.74, 0.76, 0.74)), 0.114, 0, z)
        m.lathe([(0.022, 0.060), (0.004, 0.078), (0, 0.078)], 12, Paint("sheet", (0.62, 0.65, 0.66)), 0.114, 0, z)
    if m.fine and len(bins) > 1: m.bar((0.114, 0.084, bins[0]), (0.114, 0.084, bins[-1]), 0.0026, IRON, sides=4)


@work("barn@6")
def steel_barn(m): clear_span(m, (0.44, 0.52, 0.42), (0.52, 0.40, 0.33), (-0.020, 0.026))


@work("NorthEurope/barn@6", "EastEurope/barn@6")
def timbered_barn(m): clear_span(m, (0.60, 0.46, 0.34), (0.40, 0.44, 0.45), (0.010,))


@work("America/barn@6", "NorthAmerica/barn@6")
def pole_barn(m): clear_span(m, (0.72, 0.27, 0.21), (0.50, 0.52, 0.52), (-0.034, 0.012, 0.058))


@work("EastAsia/barn@6", "SouthAsia/barn@6", "Oceania/barn@6")
def blue_roof(m): clear_span(m, (0.76, 0.72, 0.62), (0.26, 0.42, 0.60), (0.004,), 0.140, 0.080)


@work("Mediterranean/barn@6", "NearEast/barn@6", "Egypt/barn@6", "SubSaharan/barn@6", "Andes/barn@6", "Mesoamerica/barn@6")
def dry_land_barn(m): clear_span(m, (0.80, 0.68, 0.50), (0.68, 0.40, 0.29), (0.010,), 0.150, 0.080)


# --- stores of other parts of the world ---

@work("Mediterranean/barn")
def masseria(m):
    """Rubble under tiles, a lower wing, a stair to the loft, a lean-to for the carts"""
    stone = Paint("rubble", (0.98, 0.88, 0.72))
    shed(m, 0.120, 0.070, 0.050, stone, TERRACOTTA, 0.018, door=0.013, over=0.006)
    shed(m, 0.056, 0.060, 0.032, stone.shade(0.95), TERRACOTTA, 0.015, 0.088, 0.006, over=0.005)
    if m.fine:
        for i in range(5): m.box(0.007, 0.006 * (i + 1), 0.014, stone, -0.052 + i * 0.007, 0, 0.042, foot=-0.03)
    m.lathe([(0.009, 0), (0.012, 0.012), (0.006, 0.024), (0.007, 0.027), (0, 0.026)], 7, Paint("plaster", (0.80, 0.48, 0.32)), 0.052, 0, 0.050)


@work("NearEast/barn", "Egypt/barn")
def mud_silos(m):
    """Flat-roofed mud brick store and a row of domed silos, filled from the top"""
    m.box(0.110, 0.044, 0.064, MUD, -0.036, 0, -0.010, foot=FOOT)
    with m.at(-0.036, -0.010): m.terrace(0.110, 0.064, 0.044, Paint("flat", (1.0, 0.90, 0.72)), MUD, 0.009)
    opening(m, -0.036, -0.01, 0.032, 0.0228, 0.010, DARK, False)
    for i, (x, z, k) in enumerate(((0.050, -0.026, 1.0), (0.088, -0.014, 0.9), (0.062, 0.022, 0.85), (0.100, 0.024, 0.75))):
        m.lathe([(0.020 * k, FOOT), (0.0205 * k, 0.026 * k), (0.015 * k, 0.050 * k), (0.004 * k, 0.062 * k), (0, 0.062 * k)], 10, Paint("plaster", (0.96, 0.80, 0.58)).shade(1 + 0.05 * (i % 2)), x, 0, z)


@work("EastAsia/barn")
def rice_store(m):
    """Plank store on posts under a thatched hip, bundles of straw around a pole"""
    for x in (-0.034, 0.034):
        for z in (-0.020, 0.020): m.box(0.007, 0.018, 0.007, TIMBER, x - 0.02, 0, z, foot=FOOT)
    m.box(0.090, 0.034, 0.056, Paint("planks", (0.62, 0.46, 0.34)), -0.02, 0.018, 0, bottom=True)
    m.hip(0.090, 0.056, 0.052, 0.040, THATCH.shade(0.85), 0.014, -0.02)
    for i, (x, z) in enumerate(((0.062, 0.010), (0.090, -0.014))):
        m.lathe([(0.012, -0.01), (0.017, 0.020), (0.013, 0.036), (0.003, 0.052), (0, 0.052)], 8, HAY.shade(0.92), x, 0, z)


@work("SouthAsia/barn")
def cattle_shed(m):
    """Thatch on poles over a manger with buffaloes, dung cakes drying in a stack"""
    for x in (-0.052, 0.0, 0.052):
        for z in (-0.024, 0.024): m.bar((x, -0.03, z), (x, 0.034, z), 0.0028, TIMBER, sides=4)
    m.hip(0.120, 0.060, 0.034, 0.038, THATCH, 0.012)
    m.box(0.100, 0.010, 0.010, Paint("mudbrick", (0.92, 0.72, 0.52)), 0, 0, -0.012, foot=-0.02)
    for x in (-0.030, 0.022): beast(m, 0.046, Paint("felt", (0.30, 0.27, 0.26)), "buffalo", x, 0.014, math.pi / 2 - 0.2)
    m.lathe([(0.017, -0.01), (0.015, 0.016), (0, 0.040)], 8, Paint("dirt", (0.60, 0.48, 0.36)), 0.086, 0, 0.010)


@work("SubSaharan/barn")
def stilt_granaries(m):
    """Clay jars as high as a man under straw hats, on clay feet"""
    for i, (x, z, k) in enumerate(((-0.055, 0.0, 1.0), (-0.004, -0.018, 1.12), (0.048, 0.004, 0.95), (0.010, 0.034, 0.80))):
        m.lathe([(0.012 * k, -0.03), (0.012 * k, 0.010)], 8, Paint("plaster", (0.74, 0.52, 0.36)), x, 0, z)
        m.lathe([(0.013 * k, 0.009), (0.022 * k, 0.026 * k), (0.018 * k, 0.046 * k)], 9, Paint("plaster", (0.86, 0.62, 0.42)), x, 0, z)
        m.lathe([(0.029 * k, 0.042 * k), (0.016 * k, 0.060 * k), (0, 0.076 * k)], 9, THATCH.shade(0.96), x, 0, z, fit=True)


@work("Andes/barn")
def qullqa(m):
    """Stone stores, round and square, in a row along the slope"""
    for i in range(4):
        x = -0.066 + 0.044 * i
        if i % 2:
            shed(m, 0.036, 0.030, 0.030, Paint("rubble", (0.94, 0.86, 0.76)), THATCH.shade(0.92), 0.024, x, 0.004, door=0.0045, over=0.006)
            continue
        m.lathe([(0.0185, FOOT), (0.0175, 0.034)], 10, Paint("rubble", (0.94, 0.86, 0.76)), x, 0, 0.004 * (i % 2))
        m.lathe([(0.0225, 0.030), (0.012, 0.050), (0, 0.062)], 10, THATCH.shade(0.92), x, 0, 0.004 * (i % 2), fit=True)
        opening(m, x, 0.010, 0.024, 0.0190 + 0.004 * (i % 2), 0.0045, DARK, False)


@work("Mesoamerica/barn")
def cuexcomate(m):
    """Vase of clay and grass for the maize, a crib of canes beside it"""
    for x, z, k in ((-0.040, 0.006, 1.0), (0.004, -0.012, 0.86)):
        m.lathe([(0.012 * k, FOOT), (0.013 * k, 0.010), (0.024 * k, 0.034 * k), (0.019 * k, 0.052 * k)], 10, Paint("plaster", (0.92, 0.76, 0.56)), x, 0, z)
        m.lathe([(0.027 * k, 0.050 * k), (0.012 * k, 0.066 * k), (0, 0.078 * k)], 10, THATCH, x, 0, z, fit=True)
    with m.at(0.060, 0.004):
        m.box(0.046, 0.030, 0.026, Paint("wattle", (1.10, 0.92, 0.52)), 0, 0.008, 0, foot=0)
        m.gable(0.046, 0.026, 0.038, 0.020, THATCH, WATTLE, 0.007)


@work("NorthAmerica/barn")
def corn_crib(m):
    """Bark store, and maize hung to dry on a frame"""
    m.vault(0.090, 0.052, 0.018, 0.034, Paint("shingles", (0.66, 0.54, 0.42)), Paint("planks", (0.56, 0.44, 0.34)), -0.03)
    m.box(0.090, 0.018, 0.052, Paint("shingles", (0.62, 0.50, 0.40)), -0.03, 0, 0, foot=FOOT)
    opening(m, -0.03, -0.01, 0.028, 0.0268, 0.009, DARK, False)
    for x in (0.042, 0.096): m.bar((x, -0.02, 0.01), (x, 0.044, 0.01), 0.0022, TIMBER, sides=4)
    for y in (0.026, 0.042):
        m.bar((0.038, y, 0.01), (0.100, y, 0.01), 0.0016, TIMBER, sides=3)
        if m.fine:
            for i in range(9): m.lathe([(0.001, y - 0.014), (0.0030, y - 0.008), (0.0012, y)], 4, Paint("plaster", ((1.0, 0.78, 0.30), (0.62, 0.22, 0.16), (0.96, 0.90, 0.74))[i % 3]), 0.046 + i * 0.006, 0, 0.0115)


@work("Oceania/barn")
def pataka(m):
    """Raised store with a carved front, a rack for the nets"""
    for x in (-0.026, 0.026):
        for z in (-0.016, 0.016): m.bar((x, -0.03, z), (x, 0.022, z), 0.0036, TIMBER, sides=4)
    with m.at(0, 0, 0, math.pi / 2):
        m.box(0.064, 0.020, 0.050, Paint("planks", (0.58, 0.32, 0.22)), 0, 0.022, 0, bottom=True)
        m.gable(0.064, 0.050, 0.042, 0.030, THATCH, Paint("planks", (0.62, 0.30, 0.20)), 0.010)
    m.crown(0.070, 0, -0.01, 0.018, 0.022)


@work("EastEurope/barn")
def log_barn(m):
    s = Style("logs", "logs", "shingles", 1.0, 0.012, plain="planks", wall_slot=0, roof_slot=0)
    s.roof = SHINGLE
    s.ground = s.ground.shade(0.92)
    h = block(m, s, 0.130, 0.076, 1)
    roof(m, s, 0.130, 0.076, h)
    m.lathe([(0.020, -0.01), (0.026, 0.026), (0.016, 0.052), (0, 0.070)], 9, HAY.shade(0.9), 0.100, 0, 0.010)
    if m.fine: m.bar((0.100, 0.05, 0.010), (0.100, 0.084, 0.010), 0.0016, TIMBER, sides=3)


@work("Steppe/barn")
def cart_and_hay(m):
    """Nomads store on wheels"""
    with m.at(-0.030, 0, 0, 0.2):
        m.box(0.074, 0.006, 0.034, WOOD, 0, 0.018, 0, bottom=True)
        m.vault(0.060, 0.032, 0.024, 0.024, Paint("felt", (0.92, 0.88, 0.80)), Paint("felt", (0.80, 0.74, 0.66)))
        for s in (-1, 1): wheel(m, -0.004, 0.017, s * 0.021, 0.017, paint=WOOD.shade(0.8))
        for s in (-1, 1): m.bar((0.036, 0.020, s * 0.010), (0.078, 0.006, s * 0.008), 0.0018, WOOD, sides=3)
    m.lathe([(0.022, -0.01), (0.026, 0.016), (0.014, 0.034), (0, 0.040)], 8, HAY.shade(0.85), 0.062, 0, 0.004)


# --- water for the fields ---

@work("shaduf")
def shaduf(m):
    """Sweep with a clay weight at one end and a bucket at the other"""
    for s in (-1, 1): m.lathe([(0.0055, -0.03), (0.0045, 0.036)], 6, Paint("plaster", (0.92, 0.74, 0.54)), 0, 0, s * 0.012)
    m.bar((0, 0.036, -0.016), (0, 0.036, 0.016), 0.0018, TIMBER, sides=3)
    m.bar((-0.030, 0.022, 0), (0.054, 0.058, 0), 0.0022, WOOD, 0.0014, 4)
    m.lathe([(0.004, 0.012), (0.010, 0.020), (0.004, 0.029), (0, 0.029)], 6, Paint("plaster", (0.72, 0.54, 0.38)), -0.032, 0, 0)
    m.bar((0.054, 0.058, 0), (0.054, 0.012, 0), 0.0008, DARK, sides=3)
    m.lathe([(0.004, 0.002), (0.006, 0.012), (0, 0.012)], 6, Paint("felt", (0.60, 0.42, 0.28)), 0.054, 0, 0)
    man(m, 0.040, 0.006, (0.94, 0.90, 0.82))


@work("shaduf@1")
def sakia(m):
    """An ox walks around, a wheel of pots brings the water up"""
    m.lathe([(0.048, FOOT), (0.048, 0.010), (0, 0.010)], 14, Paint("dirt", (0.98, 0.84, 0.64)))
    m.bar((0, 0.008, 0), (0, 0.040, 0), 0.0032, TIMBER, sides=5)
    wheel(m, 0.052, 0.022, 0, 0.022, paint=WOOD.shade(0.8))
    m.bar((0, 0.016, 0), (0.052, 0.022, 0), 0.0024, WOOD, sides=4)
    m.bar((0, 0.036, 0), (-0.030, 0.034, 0.024), 0.0022, WOOD, sides=4)
    with m.at(0, 0, 0.010): beast(m, 0.046, OX.shade(0.8), "buffalo", -0.030, 0.026, 0.9)


@work("shaduf@5")
def pump(m):
    m.box(0.030, 0.026, 0.026, CONCRETE, foot=FOOT, top=FLAT)
    m.bar((0.015, 0.014, 0), (0.052, 0.010, 0), 0.0044, Paint("metal", (0.24, 0.42, 0.66)), sides=6)
    m.box(0.032, 0.008, 0.024, CONCRETE, 0.066, 0, 0, foot=-0.03, top=Paint("pool", (1, 1, 1)))


# --- pastures ---

def ring_of(m, r, parts, piece, gate=0.9, turn=0.0, squash=0.85):
    """[piece] goes from (0, 0) to its length along x"""
    span = 2 * math.pi - gate
    for i in range(parts):
        a, b = turn + gate / 2 + span * i / parts, turn + gate / 2 + span * (i + 1) / parts
        # The gate faces the viewer
        p, q = (math.sin(a) * r, math.cos(a) * r * squash), (math.sin(b) * r, math.cos(b) * r * squash)
        with m.at((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0, math.atan2(-(q[1] - p[1]), q[0] - p[0])): piece(math.hypot(q[0] - p[0], q[1] - p[1]))


@work("fold")
def wattle_fold(m):
    m.lathe([(0.082, 0.003), (0, 0.004)], 14, EARTH)
    ring_of(m, 0.082, 10 if m.fine else 6, lambda n: (m.box(n, 0.026, 0.0036, WATTLE, foot=-0.03), m.fine and m.box(0.0042, 0.034, 0.006, TIMBER, n / 2, 0, 0, foot=-0.03)))


@work("fold@1", "Mediterranean/fold", "Andes/fold")
def stone_fold(m):
    m.lathe([(0.086, 0.003), (0, 0.004)], 14, EARTH)
    ring_of(m, 0.086, 10 if m.fine else 6, lambda n: m.box(n * 1.04, 0.022, 0.011, FIELD.shade(0.95), foot=-0.05))


@work("fold@3")
def rail_pen(m):
    m.cover(m.ring(0.150, 0.110), 0.004, EARTH.shade(0.9))
    for x, z, n, t in ((0, -0.055, 0.150, 0), (-0.075, 0, 0.110, math.pi / 2), (0.075, 0, 0.110, math.pi / 2), (-0.045, 0.055, 0.060, 0), (0.045, 0.055, 0.060, 0), (0, 0, 0.110, math.pi / 2)):
        with m.at(x, z, 0, t):
            if m.far: m.box(n, 0.026, 0.003, WOOD.shade(0.8)); continue
            for y in (0.010, 0.020, 0.030): m.box(n, 0.0038, 0.0028, WOOD, 0, y, 0)
            for i in range(4 if m.fine else 2): m.box(0.0058, 0.038, 0.0058, WOOD.shade(0.8), (i / (3 if m.fine else 1) - 0.5) * n, 0, 0, foot=-0.03)


@work("fold@5")
def steel_pen(m):
    m.cover(m.ring(0.160, 0.110), 0.004, CONCRETE.shade(0.82))
    pipe = Paint("steel", (0.74, 0.80, 0.84))
    for x, z, n, t in ((0, -0.055, 0.160, 0), (-0.080, 0, 0.110, math.pi / 2), (0.080, 0, 0.110, math.pi / 2), (-0.050, 0.055, 0.060, 0), (0.050, 0.055, 0.060, 0)):
        with m.at(x, z, 0, t):
            if m.far: m.box(n, 0.004, 0.003, pipe, 0, 0.024, 0); continue
            for y in (0.010, 0.018, 0.026, 0.034): m.box(n, 0.0018, 0.0018, pipe, 0, y, 0)
            for i in range(4 if m.fine else 2): m.box(0.0034, 0.037, 0.0034, pipe, (i / (3 if m.fine else 1) - 0.5) * n, 0, 0, foot=-0.03)
    # Ring feeder
    m.lathe([(0.016, 0.0), (0.016, 0.014)], 9, pipe, 0.02, 0, 0)
    m.lathe([(0.013, 0.004), (0.011, 0.018), (0, 0.021)], 8, HAY, 0.02, 0, 0)


@work("SubSaharan/fold")
def kraal(m):
    """Thorn all around, for the night"""
    m.lathe([(0.094, 0.003), (0, 0.004)], 14, EARTH.shade(0.92))
    dry = Paint("foliage", (0.70, 0.54, 0.40))
    rng = np.random.default_rng(9)
    n = 15 if m.fine else 9
    for i in range(n):
        a = 0.35 + (2 * math.pi - 0.7) * (i + 0.5) / n
        x, z = math.sin(a) * 0.092, math.cos(a) * 0.080
        m.lathe([(0.024 if m.fine else 0.034, -0.02), (0.020 if m.fine else 0.028, 0.014), (0, rng.uniform(0.024, 0.032))], 5, dry.shade(rng.uniform(0.82, 1.1)), x, 0, z, turn=i)
        if m.fine: m.bar((x, 0.01, z), (x + rng.uniform(-0.02, 0.02), 0.038, z + rng.uniform(-0.02, 0.02)), 0.0014, OLD_WOOD, sides=3)


@work("Steppe/fold")
def tether(m):
    """Line between posts with horses tied to it, saddles on a rail"""
    for x in (-0.075, 0.0, 0.075): m.bar((x, -0.03, 0), (x, 0.040, 0), 0.0028, TIMBER, sides=4)
    m.bar((-0.075, 0.037, 0), (0.075, 0.037, 0), 0.0011, DARK, sides=3)
    for i, x in enumerate((-0.050, -0.022, 0.026, 0.054)): beast(m, 0.050, BAY.shade((1.0, 1.5, 0.7, 1.25)[i]), "horse", x, 0.034, math.pi / 2)


@work("byre")
def herder(m):
    """Herder's shelter: skins or turf over bent poles, a fire"""
    m.lathe([(0.044, -0.02), (0.040, 0.022), (0.022, 0.046), (0, 0.054)], 10, THATCH.shade(0.72), -0.020, 0, 0)
    m.sheet((-0.030, 0, 0.043), (-0.010, 0, 0.043), (-0.012, 0.028, 0.038), (-0.028, 0.028, 0.038), DARK, fit=True)
    fire(m, 0.044, 0.018, 0.9)


@work("byre@1")
def turf_byre(m):
    """Walls of turf and stone, people at one end and cattle at the other"""
    m.box(0.130, 0.028, 0.058, Paint("rubble", (0.78, 0.74, 0.62)), foot=FOOT)
    m.hip(0.130, 0.058, 0.028, 0.046, THATCH.shade(0.86), 0.010)
    for x in (-0.034, 0.036): opening(m, x, -0.01, 0.026, 0.0298, 0.009, DARK, False)


@work("byre@3")
def field_barn(m):
    """Stone, hay above and cattle below"""
    stone = Paint("rubble", (0.90, 0.86, 0.78))
    shed(m, 0.110, 0.066, 0.056, stone, Paint("slates", (0.62, 0.62, 0.62)), 0.032, door=0.012, over=0.004)
    if m.fine: opening(m, 0.0, 0.040, 0.052, 0.0338, 0.006, DARK, False)
    m.lean(0.070, 0.032, 0.022, 0.034, Paint("slates", (0.62, 0.62, 0.62)), stone, 0.0, -0.048, math.pi)


@work("byre@4")
def cow_house(m):
    """Long and low, brick, with ventilators along the ridge"""
    red = Paint("brick", (0.86, 0.56, 0.46))
    shed(m, 0.170, 0.060, 0.036, red, SLATE, 0.028, door=0.010, over=0.004)
    if m.fine:
        for x in (-0.055, 0.0, 0.055): m.box(0.012, 0.012, 0.010, Paint("planks", (0.92, 0.92, 0.88)), x, 0.060, 0, top=SLATE)
        for x in (-0.066, -0.040, 0.040, 0.066): opening(m, x, 0.012, 0.026, 0.0306, 0.005, Paint("planks", (0.92, 0.92, 0.88)), False)


@work("byre@5")
def ranch_barn(m):
    """Milking parlour with a dairy and a tower silo"""
    works.red_barn(m)


@work("byre@6")
def free_stalls(m):
    """Open sides, light panels in a low roof, slurry tank, bags of silage"""
    skin = Paint("sheet", (0.84, 0.88, 0.90))
    for x in (-0.095, -0.032, 0.032, 0.095):
        for s in (-1, 1): m.box(0.004, 0.034, 0.004, STEEL, x, 0, s * 0.047, foot=FOOT)
    m.box(0.196, 0.012, 0.100, CONCRETE.shade(0.9), foot=FOOT, top=EARTH)
    m.gable(0.200, 0.104, 0.034, 0.020, skin, SHEET, 0.006)
    m.box(0.034, 0.0015, 0.010, Paint("curtain", (1.2, 1.25, 1.3)), 0, 0.0555, 0)
    for i in range(4 if m.fine else 0): beast(m, 0.040, Paint("felt", (0.95, 0.93, 0.90) if i % 2 else (0.20, 0.19, 0.19)), "cow", -0.066 + i * 0.042, 0.040, 0.1)
    m.lathe([(0.030, FOOT), (0.030, 0.026), (0.027, 0.026), (0.027, 0.018), (0, 0.018)], 14, Paint("steel", (0.36, 0.52, 0.46)), 0.150, 0, -0.030, smooth=False)
    m.bar((0.116, 0.008, 0.044), (0.180, 0.008, 0.044), 0.0125, Paint("sheet", (1.05, 1.05, 1.05)), 0.0125, 7)
    for z in (-0.030, 0.006):
        m.lathe([(0.015, FOOT), (0.015, 0.086)], 11, Paint("metal", (0.20, 0.34, 0.60)), -0.128, 0, z)
        m.dome(0.0152, 0.010, 0.086, Paint("metal", (0.88, 0.90, 0.92)), 11, -0.128, z, 3)


@work("America/byre@2")
def log_stable(m):
    shed(m, 0.110, 0.070, 0.036, Paint("logs", (0.90, 0.78, 0.62)), SHINGLE, 0.036, door=0.012)


@work("EastAsia/byre")
def stable(m):
    s = Style("wattle", "wattle", "thatch", 0.95, 0.014, plain="wattle", wall_slot=0, roof_slot=0)
    s.roof = THATCH.shade(0.84)
    h = block(m, s, 0.120, 0.058, 1)
    roof(m, s, 0.120, 0.058, h * 0.92)
    for x in (-0.030, 0.012, 0.044) if m.fine else (0,): opening(m, x, -0.01, 0.032, 0.0298, 0.010, DARK, False)


@work("EastAsia/byre@2")
def tiled_stable(m):
    shed(m, 0.130, 0.060, 0.040, Paint("plaster", (0.98, 0.95, 0.88)), GREYTILE, 0.026, door=0, over=0.012)
    for x in (-0.042, 0.0, 0.042): opening(m, x, -0.01, 0.034, 0.0308, 0.013, DARK, False)
    if m.fine:
        for x in (-0.063, -0.021, 0.021, 0.063): m.box(0.005, 0.040, 0.004, TIMBER, x, 0, 0.032, foot=-0.03)


@work("SouthAsia/byre")
def buffalo_shed(m): cattle_shed(m)


@work("NearEast/byre", "Egypt/byre")
def mud_byre(m):
    m.box(0.100, 0.038, 0.054, MUD, 0, 0, -0.020, foot=FOOT)
    with m.at(0, -0.020): m.terrace(0.100, 0.054, 0.038, Paint("flat", (1.0, 0.90, 0.72)), MUD, 0.008)
    # Shade of palm leaves in front
    for x in (-0.044, 0.0, 0.044): m.bar((x, -0.02, 0.040), (x, 0.030, 0.040), 0.0024, TIMBER, sides=4)
    m.box(0.106, 0.004, 0.050, Paint("thatch", (0.86, 0.80, 0.48)), 0, 0.030, 0.026, bottom=True)


@work("Mediterranean/byre")
def stone_hut(m):
    """Shepherd's dry stone hut, corbelled to a point, and a low sheep house"""
    m.lathe([(0.034, FOOT), (0.032, 0.020), (0.020, 0.048), (0.004, 0.064), (0, 0.064)], 11, Paint("rubble", (0.98, 0.92, 0.80)), -0.050, 0, 0.0)
    opening(m, -0.050, -0.01, 0.026, 0.0330, 0.008, DARK)
    shed(m, 0.090, 0.050, 0.028, Paint("rubble", (0.98, 0.88, 0.72)), TERRACOTTA, 0.014, 0.036, -0.006, over=0.005)


@work("SubSaharan/byre")
def beehive_huts(m):
    straw = THATCH.shade(0.9)
    for x, z, k in ((-0.044, 0.0, 1.0), (0.022, -0.022, 0.9), (0.058, 0.022, 0.75)): m.lathe([(0.034 * k, -0.03), (0.033 * k, 0.018 * k), (0.022 * k, 0.040 * k), (0.004 * k, 0.050 * k), (0, 0.050 * k)], 11, straw, x, 0, z), opening(m, x, -0.01, 0.020 * k, z + 0.0338 * k, 0.007 * k, DARK)


@work("Andes/byre")
def puna_hut(m):
    shed(m, 0.070, 0.048, 0.030, Paint("rubble", (0.88, 0.80, 0.70)), THATCH.shade(0.88), 0.036, door=0.008, over=0.009)


@work("trough")
def trough(m):
    """Hollowed log"""
    m.box(0.050, 0.011, 0.016, OLD_WOOD, foot=-0.02, top=Paint("pool", (0.9, 0.95, 0.95)))


@work("trough@2")
def stone_trough(m): m.box(0.050, 0.013, 0.018, FIELD, foot=-0.02, top=Paint("pool", (0.9, 0.95, 0.95)))


@work("trough@4")
def wind_pump(m):
    """Many-bladed wheel on a steel tower, a round tank"""
    for a in (-1, 1):
        for b in (-1, 1): m.bar((a * 0.017, -0.02, b * 0.017), (a * 0.003, 0.118, b * 0.003), 0.0015, STEEL.shade(0.8), sides=3)
    if m.fine:
        for y in (0.035, 0.070):
            w = 0.017 * (1 - y / 0.14)
            for s in (-1, 1): m.box(w * 2, 0.0018, 0.0018, STEEL.shade(0.8), 0, y, s * w); m.box(0.0018, 0.0018, w * 2, STEEL.shade(0.8), s * w, y, 0)
    m.face([(-0.004, 0.114, -0.030), (-0.004, 0.130, -0.034), (-0.004, 0.122, 0)], [(0, 0), (.02, 1), (.01, 0)], RED)
    m.face([(-0.004, 0.122, 0), (-0.004, 0.130, -0.034), (-0.004, 0.114, -0.030)], [(0, 0), (.02, 1), (.01, 0)], RED)
    m.lathe([(0.021, -0.02), (0.021, 0.013), (0.019, 0.013), (0.019, 0.009), (0, 0.009)], 12, Paint("steel", (0.72, 0.76, 0.78)), 0.044, 0, 0.012, smooth=False)


@work("part-vanes")
def part_vanes(m):
    """Wheel of the wind pump, turned by Movers.kt around its middle"""
    blade = Paint("metal", (0.82, 0.86, 0.90))
    n = 12 if m.fine else 6
    for i in range(n):
        a = i * 2 * math.pi / n
        c, s, w = math.cos(a), math.sin(a), 0.6 * 2 * math.pi / n / 2
        q = [(c * 0.007, s * 0.007, 0.0), (math.cos(a - w) * 0.027, math.sin(a - w) * 0.027, 0.002), (math.cos(a + w) * 0.027, math.sin(a + w) * 0.027, -0.002)]
        m.face(q, [(0, 0), (.01, 1), (.02, 1)], blade)
        m.face(q[::-1], [(0, 0), (.01, 1), (.02, 1)], blade.shade(0.6))


@work("haystack")
def haystack(m):
    m.lathe([(0.024, -0.01), (0.029, 0.018), (0.022, 0.036), (0.006, 0.054), (0, 0.055)], 9, HAY.shade(0.94))
    if m.fine: m.bar((0, 0.045, 0), (0, 0.066, 0), 0.0015, TIMBER, sides=3)


@work("haystack@6")
def wrapped_bales(m):
    """Silage bales in white and green film, stacked"""
    for i, (x, y, z) in enumerate(((-0.030, 0, 0), (0.0, 0, 0), (0.030, 0, 0), (-0.015, 0.024, 0), (0.015, 0.024, 0))[2 if m.far else 0:]):
        m.lathe([(0.0135, y - (0.01 if y == 0 else 0)), (0.0145, y + 0.004), (0.0145, y + 0.020), (0.012, y + 0.024), (0, y + 0.024)], 9, Paint("metal", (0.92, 0.94, 0.94) if i % 2 else (0.56, 0.74, 0.62)), x, 0, z)


for _kind, _size in (("cow", 0.070), ("sheep", 0.048), ("horse", 0.074), ("buffalo", 0.070), ("goat", 0.046), ("llama", 0.060), ("pig", 0.046), ("camel", 0.080)):
    for _pose in ("stand", "graze", "lie"):
        if _pose == "lie" and _kind in ("horse", "pig"): continue
        works.MODELS[f"works/{_kind}-{_pose}"] = (lambda m, k=_kind, s=_size, p=_pose: beast(m, s, COAT, k, pose=p))


# --- mines ---

PALE = Paint("spoil", (1.20, 1.10, 0.95))


@work("shaft")
def open_pit_mouth(m):
    """One of many: the mouth in a wide pale ring of broken rock, a notched trunk to climb by"""
    pit(m, 0, 0, 0.030, 0.026, PALE, True)
    m.bar((-0.008, 0.0, 0), (0.016, 0.066, -0.006), 0.0036, WOOD, sides=3)


@work("shaft@2")
def bell_pit(m):
    """A windlass under a cone of straw in the middle of its spoil"""
    pit(m, 0, 0, 0.028, 0.022, PALE, True)
    if m.fine:
        m.bar((-0.026, 0.034, 0), (0.026, 0.034, 0), 0.0050, WOOD, sides=3)
        for i in range(4): m.bar((math.sin(i * 1.571 + 0.785) * 0.040, 0.0, math.cos(i * 1.571 + 0.785) * 0.040), (math.sin(i * 1.571 + 0.785) * 0.030, 0.052, math.cos(i * 1.571 + 0.785) * 0.030), 0.0022, TIMBER, sides=3)
    m.lathe([(0.046, 0.044), (0.020, 0.074), (0, 0.094)], 9 if m.fine else 7, THATCH.shade(1.02), fit=True)


@work("mine")
def first_mine(m):
    """Ancient: pits in a ring of their own spoil, a short adit where fire cracks the rock, ore carried in baskets"""
    bank(m, 3, 0.80)
    m.box(0.060, 0.044, 0.050, CLIFF.shade(0.9), 0.0, 0, -0.080, foot=FOOT)
    portal(m, 0.0, -0.055, 0.020, 0.026, TIMBER)
    fire(m, 0.030, -0.030, 1.0)
    heap(m, -0.030, 0.050, 0.030, 0.022, ORE)
    for x, z in ((-0.066, 0.052), (0.004, 0.064), (0.016, 0.052), (-0.074, 0.006)): basket(m, x, z)
    man(m, -0.010, -0.020)
    # Shelter
    with m.at(0.150, -0.020, 0, -0.5):
        m.slope((-0.028, -0.004, 0.020), (0.028, -0.004, 0.020), (0.028, 0.036, -0.012), (-0.028, 0.036, -0.012), THATCH.shade(0.8), 0.004)
        for s in (-1, 1): m.bar((s * 0.026, -0.02, -0.012), (s * 0.026, 0.036, -0.012), 0.0022, TIMBER, sides=3)


@work("mine@1")
def classical_mine(m):
    """Laurion: walled adit, a shaft with a ladder, porters with baskets, a floor for washing the ore with its basins, a furnace"""
    bank(m, 11, 0.95)
    stone = Paint("ashlar", (0.90, 0.80, 0.64))
    m.box(0.066, 0.052, 0.044, stone, -0.010, 0, -0.078, foot=FOOT)
    portal(m, -0.010, -0.056, 0.022, 0.032)
    rail = Paint("dirt", (0.90, 0.78, 0.62))
    pit(m, -0.120, -0.006, 0.018)
    m.bar((-0.124, 0.0, -0.006), (-0.106, 0.048, -0.012), 0.0032, WOOD, sides=4)
    for x, z in ((-0.096, 0.006), (-0.070, 0.022)):
        man(m, x, z, (0.80, 0.68, 0.50), 0.021)
        basket(m, x, z, 0.030)
    # Washing floor
    with m.at(0.090, 0.040, 0, -0.15):
        m.box(0.112, 0.008, 0.076, Paint("paving", (0.92, 0.84, 0.70)), foot=FOOT)
        m.box(0.094, 0.003, 0.009, Paint("pool", (1, 1, 1)), 0, 0.007, 0.026)
        m.box(0.094, 0.018, 0.016, stone, 0, 0.004, -0.030, top=Paint("pool", (1, 1, 1)))
        for s in (-1, 1): m.lathe([(0.009, 0.009), (0, 0.009)], 8, Paint("pool", (1, 1, 1)), s * 0.043, 0, 0.000)
        if m.fine: heap(m, 0.0, 0.0, 0.014, 0.018, ORE)
    # Furnace
    with m.at(-0.064, 0.074):
        m.lathe([(0.020, FOOT), (0.016, 0.030), (0.010, 0.050), (0.006, 0.050), (0, 0.044)], 9, Paint("mudbrick", (0.86, 0.62, 0.46)))
        opening(m, 0, 0, 0.012, 0.0188, 0.0055, Paint("metal", (1.25, 0.60, 0.16)))
    heap(m, -0.018, 0.058, 0.024, 0.018, ORE)
    heap(m, -0.150, 0.060, 0.038, 0.030, SPOIL)
    shed(m, 0.062, 0.044, 0.030, Paint("rubble", (0.94, 0.84, 0.68)), TERRACOTTA, 0.014, 0.160, -0.040, -0.3)


@work("mine@2")
def medieval_mine(m):
    """Bell pits close to each other, each with a windlass, some under a little roof; the ore is smelted beside them"""
    bank(m, 21, 0.72)
    # Smelting in the open: two clay furnaces with bellows, charcoal
    for x, z in ((0.066, -0.006), (0.096, 0.006)):
        m.lathe([(0.017, FOOT), (0.015, 0.022), (0.009, 0.038), (0, 0.034)], 9, Paint("mudbrick", (0.80, 0.56, 0.42)), x, 0, z)
        opening(m, x, 0, 0.011, z + 0.0162, 0.0050, Paint("metal", (1.25, 0.60, 0.16)))
    heap(m, 0.080, 0.036, 0.020, 0.014, Paint("rock", (0.24, 0.23, 0.23)))
    m.box(0.044, 0.030, 0.034, CLIFF.shade(0.9), -0.030, 0, -0.106, foot=FOOT)
    portal(m, -0.030, -0.0890, 0.020, 0.025)
    heap(m, -0.030, 0.034, 0.026, 0.020, ORE)
    heap(m, 0.120, 0.086, 0.040, 0.032, SPOIL)
    shed(m, 0.066, 0.046, 0.030, Paint("timbered_ground", (1.0, 0.94, 0.84)), THATCH.shade(0.9), 0.032, 0.160, 0.024, -0.4)
    basket(m, -0.060, 0.030); basket(m, 0.004, 0.030)


@work("mine@3")
def agricola(m):
    """After the woodcuts of De re metallica: horse whim under a round roof that winds from the shaft, water led over a wheel that drives stamps, trucks on boards"""
    planks = Paint("planks", (0.94, 0.78, 0.58))
    m.box(0.060, 0.050, 0.044, CLIFF, 0.120, 0, -0.078, foot=FOOT)
    portal(m, 0.120, -0.056, 0.022, 0.032)
    for s in (-1, 1): m.box(0.004, 0.003, 0.120, WOOD.shade(0.8), 0.120 + s * 0.007, 0.001, 0.004)
    tub(m, 0.120, 0.022, math.pi / 2)
    # Whim: a drum on a post, the horse goes around under a round roof
    x, z = 0.070, -0.014
    m.lathe([(0.056, 0.003), (0, 0.004)], 14, EARTH.shade(0.86), x, 0, z)
    m.bar((x, -0.02, z), (x, 0.070, z), 0.0042, WOOD, sides=5)
    m.lathe([(0.014, 0.046), (0.014, 0.062), (0, 0.062)], 10, WOOD.shade(1.1), x, 0, z)
    for i in range(6): m.bar((x + math.sin(i * math.pi / 3) * 0.052, -0.02, z + math.cos(i * math.pi / 3) * 0.052), (x + math.sin(i * math.pi / 3) * 0.052, 0.040, z + math.cos(i * math.pi / 3) * 0.052), 0.0022, TIMBER, sides=3)
    m.lathe([(0.064, 0.036), (0.032, 0.066), (0, 0.098)], 12, THATCH.shade(1.05), x, 0, z, fit=True)
    m.bar((x, 0.020, z), (x + 0.040, 0.020, z + 0.026), 0.0022, WOOD, sides=3)
    beast(m, 0.032, BAY, "horse", x + 0.034, z + 0.038, 0.7)
    # Its shaft, and the ropes to it
    frame(m, -0.030, -0.030, 0.040, 0.060, 0.0032)
    pit(m, -0.030, -0.030, 0.018)
    for y in (0.050, 0.058): m.bar((x - 0.010, y, z), (-0.030, 0.060, -0.030), 0.0009, DARK, sides=3)
    # Launder on trestles, stamp mill; the wheel is a part of its own that turns
    m.box(0.012, 0.006, 0.150, planks, -0.128, 0.074, -0.050, top=Paint("pool", (1, 1, 1)), bottom=True)
    for zz in (-0.090, -0.040, 0.008): m.bar((-0.138, -0.03, zz), (-0.130, 0.074, zz), 0.0024, WOOD, sides=4); m.bar((-0.118, -0.03, zz), (-0.126, 0.074, zz), 0.0024, WOOD, sides=4)
    shed(m, 0.050, 0.050, 0.040, planks.shade(0.92), SHINGLE, 0.026, -0.086, 0.042, 0, 0.012)
    m.bar((-0.128, 0.036, 0.028), (-0.090, 0.036, 0.028), 0.0036, WOOD, sides=5)
    heap(m, 0.030, 0.064, 0.030, 0.024, ORE)
    heap(m, 0.088, 0.092, 0.044, 0.038, PALE)
    heap(m, 0.160, 0.066, 0.034, 0.024, PALE.shade(0.9))


@work("mine@4")
def engine_house(m):
    """Cornish: beam engine in a tall stone house with its round stack, wooden headframe, trams on rails, the first great spoil tips"""
    stone = Paint("rubble", (1.14, 1.06, 0.92))
    x, z = -0.070, -0.010
    m.box(0.048, 0.118, 0.066, stone, x, 0, z, foot=FOOT)
    with m.at(x, z, 0, math.pi / 2): m.gable(0.066, 0.048, 0.118, 0.024, SLATE, stone, 0.004)
    if m.fine:
        for y in (0.022, 0.056, 0.088): opening(m, x - 0.008, y, y + 0.020, z + 0.0336, 0.0055, DARK)
    # Beam and pump rod
    m.bar((x - 0.006, 0.108, z), (x + 0.070, 0.114, z), 0.0052, IRON, 0.0034, 4)
    m.bar((x + 0.066, 0.113, z), (x + 0.066, 0.0, z), 0.0020, WOOD, sides=4)
    m.lathe([(0.0155, FOOT), (0.0125, 0.110), (0.0120, 0.150), (0.0135, 0.152), (0.0135, 0.158), (0.008, 0.158)], 11, stone.shade(0.95), x - 0.036, 0, z - 0.034)
    # Headframe over the shaft
    hx, hz = x + 0.076, z
    for a in (-1, 1):
        for b in (-1, 1): m.bar((hx + a * 0.024, -0.02, hz + b * 0.020), (hx + a * 0.009, 0.098, hz + b * 0.009), 0.0034, WOOD, 0.0028, 4)
    m.bar((hx + 0.066, -0.02, hz), (hx + 0.010, 0.092, hz), 0.0032, WOOD, sides=4)
    m.box(0.036, 0.014, 0.034, WOOD.shade(0.85), hx, 0, hz, foot=FOOT, top=DARK)
    # Winding house, rails, tips
    shed(m, 0.052, 0.042, 0.034, stone, SLATE, 0.018, 0.118, -0.030, -0.2, over=0.004)
    chimney(m, 0.150, -0.050, 0.100, 0.0060)
    rails(m, hx, hz + 0.036, 0.150, 0.092)
    for t in (0.25, 0.5, 0.75): tub(m, hx + (0.150 - hx) * t, hz + 0.036 + (0.092 - hz - 0.036) * t, -math.atan2(0.092 - hz - 0.036, 0.150 - hx), IRON.shade(1.1))
    m.lathe([(0.078, -0.03), (0.046, 0.024), (0.008, 0.062), (0, 0.064)], 11, PALE, -0.110, 0, 0.088)
    heap(m, 0.170, 0.050, 0.034, 0.026, ORE)
    heap(m, 0.004, 0.090, 0.028, 0.020, ORE)


@work("mine@5")
def deep_mine(m):
    """Lattice headframe of steel, brick winding house, washery on legs over railway waggons, a tip as high as the frame"""
    m.lathe([(0.088, -0.04), (0.050, 0.042), (0.012, 0.086), (0, 0.089)], 11, SPOIL.shade(0.72), -0.135, 0, -0.090)
    x, z = 0.010, -0.040
    red = Paint("steel", (1.10, 0.34, 0.24))
    for a in (-1, 1):
        for b in (-1, 1): m.bar((x + a * 0.022, -0.03, z + b * 0.020), (x + a * 0.014, 0.178, z + b * 0.012), 0.0052, red, 0.0044, 4)
        m.bar((x + 0.092, -0.03, z + a * 0.022), (x + 0.014, 0.172, z + a * 0.012), 0.0056, red, 0.0044, 4)
    if m.fine:
        for k in range(4):
            y0, y1 = 0.020 + k * 0.038, 0.058 + k * 0.038
            for b in (-1, 1):
                m.bar((x - 0.021, y0, z + b * 0.019), (x + 0.019, y1, z + b * 0.017), 0.0014, red, sides=3)
                m.bar((x + 0.021, y0, z + b * 0.019), (x - 0.019, y1, z + b * 0.017), 0.0014, red, sides=3)
    m.box(0.038, 0.004, 0.032, red, x, 0.176, z, bottom=True)
    m.box(0.050, 0.030, 0.048, BRICK, x, 0, z, foot=FOOT, top=FLAT)
    # Winding house
    with m.at(0.124, -0.040):
        m.walls(m.ring(0.066, 0.056), 0, 0.050, Paint("brick_ground", (0.90, 0.56, 0.46)), below=0.05)
        m.gable(0.066, 0.056, 0.050, 0.016, SLATE, BRICK, 0.003)
    for s in (-1, 1): m.bar((x + 0.010, 0.196, z + s * 0.007), (0.100, 0.052, z + s * 0.007), 0.0008, DARK, sides=3)
    chimney(m, 0.172, -0.066, 0.150, 0.0075)
    # Washery over the sidings
    with m.at(-0.078, 0.060):
        for a in (-1, 1):
            for b in (-1, 1): m.box(0.006, 0.030, 0.006, CONCRETE, a * 0.028, 0, b * 0.018, foot=FOOT)
        m.box(0.070, 0.052, 0.046, Paint("ribbon", (0.86, 0.80, 0.74)), 0, 0.028, 0, top=FLAT, bottom=True)
        m.box(0.030, 0.020, 0.030, SHEET, -0.014, 0.080, 0, top=FLAT)
    m.bar((x - 0.012, 0.034, z + 0.020), (-0.060, 0.090, 0.046), 0.0070, RUST, sides=4)
    m.bar((-0.090, 0.076, 0.040), (-0.132, 0.104, -0.078), 0.0036, RUST, sides=4)
    rails(m, -0.190, 0.060, 0.170, 0.074)
    for i in range(4 if m.fine else 3): tub(m, -0.078 + 0.040 * i, 0.0645 + 0.0015 * i, -0.04, RUST)
    heap(m, 0.110, 0.034, 0.036, 0.028, ORE)
    heap(m, 0.056, 0.110, 0.030, 0.022, ORE)


def truck(m, x, z, turn, y=0.0):
    with m.at(x, z, y, turn):
        body = Paint("metal", (0.95, 0.70, 0.16))
        m.box(0.040, 0.006, 0.018, IRON, 0, 0.008, 0, bottom=True)
        m.sheet((-0.024, 0.016, 0.012), (0.012, 0.014, 0.012), (0.014, 0.028, 0.013), (-0.026, 0.026, 0.013), body)
        m.sheet((0.012, 0.014, -0.012), (-0.024, 0.016, -0.012), (-0.026, 0.026, -0.013), (0.014, 0.028, -0.013), body)
        m.sheet((0.012, 0.014, 0.012), (0.012, 0.014, -0.012), (0.014, 0.028, -0.013), (0.014, 0.028, 0.013), body.shade(0.8))
        m.sheet((-0.024, 0.016, -0.012), (-0.024, 0.016, 0.012), (-0.026, 0.026, 0.013), (-0.026, 0.026, -0.013), body.shade(0.7))
        m.lathe([(0.015, 0.025), (0.008, 0.033), (0, 0.034)], 7, ORE, -0.005)
        m.box(0.009, 0.012, 0.012, body.shade(0.95), 0.021, 0.013, 0, top=DARK)
        for s in (-1, 1):
            tyre(m, -0.012, s * 0.011, 0.0085, 0.006)
            tyre(m, 0.015, s * 0.010, 0.0085, 0.005)


@work("mine@6")
def open_pit(m):
    """Benches around a hole, haul trucks, a shovel, crusher and conveyor"""
    # Greyer than ploughland, or it glares from far away
    bench = Paint("dirt", (0.78, 0.74, 0.68))
    faces = [CLIFF.shade(0.90), bench.shade(1.02), CLIFF, bench.shade(1.06), CLIFF.shade(1.08), bench, SPOIL, SPOIL.shade(0.9)]
    # From the floor of the pit up to its rim and down the outside
    steps = [(0.075, 0.002), (0.082, 0.026), (0.108, 0.027), (0.115, 0.052), (0.142, 0.053), (0.150, 0.080), (0.170, 0.080), (0.196, 0.0), (0.206, -0.150)]
    parts = 16
    if m.far: parts = 8
    def at(a, r, h, k):
        wobble = 1 + 0.05 * math.sin(a * 3 + 1) + 0.03 * math.sin(a * 7)
        low = min(1.0, max(0.0, (math.sin((a - 0.0) / (1.16 * math.pi) * math.pi)) * 2.2))     # runs out towards the ends
        return (math.cos(a - 0.25) * r * 1.12 * wobble, h * low if h > 0 else h, 0.030 - math.sin(a - 0.25) * r * 0.86 * wobble)
    for i in range(parts):
        a, b = 1.16 * math.pi * i / parts, 1.16 * math.pi * (i + 1) / parts
        for k in range(8):
            (r0, h0), (r1, h1) = steps[k], steps[k + 1]
            q = [at(b, r0, h0, k), at(a, r0, h0, k), at(a, r1, h1, k), at(b, r1, h1, k)]
            if k == 0 or np.linalg.norm(np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0]))) > 1e-7: m.sheet(*q, faces[k])
    # Closed at both ends and in front, down into the ground
    for a in (0.0, 1.16 * math.pi):
        near, far = at(a, 0.060, 0, 0), at(a, 0.206, 0, 0)
        if near[0] > far[0]: near, far = far, near
        low = lambda q: (q[0], -0.150, q[2] + 0.030)
        m.sheet(low(near), low(far), far, near, SPOIL)
    m.lathe([(0.096, -0.150), (0.088, 0.003), (0, 0.004)], 14, bench.shade(0.80), 0.0, 0, 0.030)
    truck(m, 0.030, 0.044, 0.3, 0.004)
    truck(m, -0.050, 0.092, 2.6, 0.0)
    # Shovel
    with m.at(-0.026, 0.008, 0.004, 2.2):
        for s in (-1, 1): m.box(0.026, 0.006, 0.005, IRON, 0, 0, s * 0.008)
        m.box(0.022, 0.014, 0.017, Paint("metal", (0.95, 0.66, 0.14)), 0, 0.007, 0)
        m.bar((0.010, 0.016, 0), (0.030, 0.036, 0), 0.0022, Paint("metal", (0.95, 0.66, 0.14)), sides=4)
        m.bar((0.030, 0.036, 0), (0.042, 0.014, 0), 0.0018, Paint("metal", (0.95, 0.66, 0.14)), sides=4)
        m.box(0.009, 0.008, 0.010, IRON, 0.043, 0.007, 0)
    # Crusher, conveyor, stockpile
    m.box(0.040, 0.050, 0.034, SHEET, 0.176, 0, 0.074, foot=FOOT, top=FLAT)
    m.box(0.020, 0.020, 0.020, CONCRETE, 0.176, 0.050, 0.074, top=FLAT)
    m.bar((0.156, 0.040, 0.086), (0.070, 0.066, 0.128), 0.0042, RUST, sides=4)
    m.bar((0.084, 0.060, 0.121), (0.084, -0.02, 0.121), 0.0020, STEEL, sides=4)
    heap(m, 0.064, 0.130, 0.046, 0.044, ORE)
    m.lathe([(0.014, FOOT), (0.014, 0.052), (0, 0.060)], 10, Paint("corrugated", (0.94, 0.97, 1.0)), 0.214, 0, 0.040)


@work("EastAsia/brine")
def brine_well(m):
    """Sichuan: derrick of lashed poles over a borehole a hand wide, oxen at the drum, bamboo pipes to a long shed where the brine is boiled"""
    bamboo = Paint("planks", (0.70, 0.56, 0.42))
    m.bar((-0.044, 0.030, 0.0), (0.066, 0.018, -0.034), 0.0030, Paint("planks", (0.86, 0.82, 0.46)), sides=5)
    for a in range(4):
        dx, dz = math.cos(a * math.pi / 2 + 0.78), math.sin(a * math.pi / 2 + 0.78)
        m.bar((-0.050 + dx * 0.050, -0.02, dz * 0.044), (-0.050 + dx * 0.006, 0.230, dz * 0.006), 0.0036, bamboo, 0.0024, 4)
    for k in range(4 if m.fine else 2):
        y = 0.050 + k * (0.045 if m.fine else 0.09)
        w = 0.036 * (1 - y / 0.26)
        for s in (-1, 1): m.box(w * 2, 0.003, 0.003, bamboo.shade(0.9), -0.050, y, s * w * 0.9); m.box(0.003, 0.003, w * 1.8, bamboo.shade(0.9), -0.050 + s * w, y, 0)
    wheel(m, -0.050, 0.230, 0, 0.012, paint=WOOD)
    m.bar((-0.050, 0.220, 0), (-0.050, 0.0, 0), 0.0010, DARK, sides=3)
    m.lathe([(0.020, 0.010), (0.020, 0.034), (0, 0.034)], 10, bamboo.shade(0.85), 0.030, 0, 0.050)
    beast(m, 0.046, OX.shade(0.8), "cow", 0.062, 0.056, 1.2)
    beast(m, 0.046, OX.shade(0.8), "cow", -0.002, 0.044, -1.9)
    m.bar((0.030, 0.026, 0.050), (-0.050, 0.006, 0), 0.0009, DARK, sides=3)
    shed(m, 0.120, 0.060, 0.034, Paint("planks", (0.58, 0.44, 0.34)), GREYTILE, 0.026, 0.110, -0.040, -0.15, over=0.012)
    for x, z in ((0.140, 0.040), (0.170, 0.020), (0.118, 0.058)): heap(m, x, z, 0.017, 0.020, ORE)

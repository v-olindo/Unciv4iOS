"""Fronts of houses and halls of East Asia, one storey high, 16 bays of 3 m. Measures and colours: docs/ios-port/materials/asia-americas.md.

As in fronts.py only the wall is the material and takes the colour of the house; timber, paper, stone and cloth keep their own.
"""
import numpy as np

from . import pattern
from .fronts import BAY, DARK, Wall
from .timber import board

# Linear. Stained and bare lattices, oiled paper in the shade of the eaves, stone, indigo cloth, red oxide on shutters
STAINED, BARE, PAPER, STONE = np.array((0.062, 0.045, 0.034)), np.array((0.20, 0.145, 0.100)), np.array((0.50, 0.45, 0.35)), np.array((0.30, 0.285, 0.255))
INDIGO, BENGARA = np.array((0.030, 0.050, 0.110)), np.array((0.20, 0.055, 0.033))
# Sacks, baskets, jars, greens
GOODS = np.array(((0.40, 0.31, 0.19), (0.30, 0.19, 0.09), (0.15, 0.085, 0.05), (0.17, 0.19, 0.08)))
# Painted beams of halls: blue, green, the gold of their lines
AZURITE, MALACHITE, GILT = np.array((0.050, 0.095, 0.220)), np.array((0.040, 0.115, 0.098)), np.array((0.60, 0.45, 0.19))


def timber(p, x0, x1, y0, y1, top, tone, thick=0.25, rough=0.75, upright=None):
    board(p, x0, x1, y0, y1, top, thick, None, y1 - y0 > x1 - x0 if upright is None else upright, 0.7, 0.0, rough, tone * p.tone(0.08, 0.02))


def lattice(p, x0, x1, y0, y1, across, up, tone, back=PAPER, depth=-0.03, bar=0.035):
    """A frame with bars before paper or darkness. Bars are thicker than real ones (1 to 2 cm), or none would be left of them"""
    p.block(x0, x1, y0, y1, depth - 0.03, 0.05, chamfer=0.002, tone=back * p.tone(0.05, 0.02), mask=0.0, rough=0.9, step=0.3, edge_tone=0)
    for a in np.linspace(x0, x1, across + 1): p.block(a - bar / 2, a + bar / 2, y0, y1, depth + 0.02, 0.06, chamfer=0.004, tone=tone, mask=0.0, rough=0.75, step=0.5)
    for b in np.linspace(y0, y1, up + 1): p.block(x0, x1, b - bar / 2, b + bar / 2, depth + 0.015, 0.06, chamfer=0.004, tone=tone, mask=0.0, rough=0.75, step=0.5)


def house(p, ground):
    """Posts a bay apart, rails between them, and in each bay a wall of plaster, lattices, sliding doors or an open shop"""
    w = Wall(p, 0.35)
    kinds = "slpdslwspdlwslpd" if ground else "lplwlplblwlplblw"
    for i, kind in enumerate(kinds):
        a, b = i * BAY + 0.17, (i + 1) * BAY - 0.17
        m = (a + b) / 2
        wood = STAINED if i % 5 else BARE
        if kind == "s":     # a shop, open to the street under a short curtain
            w.hole(a, b, 0.0, 2.25)
            timber(p, a, b, 0.0, 0.62, -0.05, BARE, 0.35)
            for k in range(5): p.block(a + 0.15 + k * 0.48, a + 0.50 + k * 0.48, 0.62, 0.62 + p.rng.uniform(0.15, 0.4), -0.12, 0.2, chamfer=0.05, bulge=0.03, tone=GOODS[p.rng.integers(0, 4)] * p.tone(0.12), mask=0.0, rough=0.8)
            for k in range(5):
                xs = np.linspace(a + k * (b - a) / 5 + 0.02, a + (k + 1) * (b - a) / 5 - 0.02, 5)
                p.curved(xs, 0.02 * np.sin(xs * 11), 1.55, 2.25, 0.14, 0.06, 0.01, INDIGO if i % 2 else BENGARA * 0.9, 0.0, 0.95, rows=3)
        elif kind == "d":   # sliding doors, boards below and lattice above
            w.hole(a, b, 0.0, 2.2)
            for k in range(2):
                x0, x1 = a + k * (b - a) / 2 + 0.03, a + (k + 1) * (b - a) / 2 - 0.03
                timber(p, x0, x1, 0.05, 0.75, -0.06 - 0.04 * k, wood * 1.15, 0.05)
                lattice(p, x0, x1, 0.78, 2.15, 5, 4, wood, depth=-0.05 - 0.04 * k)
        elif kind == "l":   # a window lattice, over a wall breast-high
            y0, y1 = (0.95, 2.15) if ground else (0.70, 2.05)
            w.hole(a + 0.12, b - 0.12, y0, y1)
            lattice(p, a + 0.12, b - 0.12, y0, y1, 9, 2, wood)
            timber(p, a, b, y0 - 0.13, y0, 0.05, wood)
        elif kind == "b":   # a gallery with a rail
            w.hole(a, b, 0.0, 2.2)
            lattice(p, a, b, 0.75, 2.1, 6, 4, wood, depth=-0.25)
            for y in (0.25, 0.72): timber(p, a, b, y, y + 0.10, 0.12, BARE * 1.1, 0.08)
            for x in np.linspace(a + 0.15, b - 0.15, 8): p.strand((x, 0.1, 0.10), (x, 0.75, 0.10), 0.03, 0.03, BARE, 0.0, 0.8, 6)
        elif kind == "p" and ground:    # boards against rain and carts
            timber(p, a, m, 0.18, 1.05, 0.03, wood * 1.2, 0.05, upright=True)
            timber(p, m, b, 0.18, 1.05, 0.03, wood * 1.1, 0.05, upright=True)
        elif kind == "w":
            w.hole(m - 0.45, m + 0.45, 1.15, 1.85)
            lattice(p, m - 0.45, m + 0.45, 1.15, 1.85, 5, 1, wood, DARK)
    for i in range(16): timber(p, i * BAY - 0.15, i * BAY + 0.15, 0, 3.0, 0.10, STAINED if i % 3 else STAINED * 1.5)
    timber(p, -0.5, p.w + 0.5, 2.28, 2.50, 0.07, STAINED * 1.15)
    timber(p, -0.5, p.w + 0.5, 2.78, 3.0, 0.14, STAINED)
    if ground:
        for k in range(32): p.block(k * 1.5 + 0.01, k * 1.5 + 1.49, 0, 0.17, 0.16, 0.4, chamfer=0.02, tone=STONE * p.tone(0.10, 0.02), mask=0.0, rough=0.85, rough_face=0.006)
    else: timber(p, -0.5, p.w + 0.5, 0.0, 0.17, 0.12, STAINED)
    w.build()


@pattern("front_asian_upper", rows=32, columns=512, tiles_up=False)
def asian_upper(p, q): house(p, False)


@pattern("front_asian_ground", rows=32, columns=512, tiles_up=False)
def asian_ground(p, q): house(p, True)


@pattern("front_asian_hall", rows=32, columns=512, tiles_up=False)
def asian_hall(p, q):
    """Palace or temple hall: round lacquered columns, doors with lattices between them, painted beams and brackets above. The lacquer is the material"""
    p.bed(-0.16, step=0.06, bumps=0.0, color=DARK)
    red = np.ones(3)
    for i in range(16):
        x, a, b = i * BAY, i * BAY + 0.20, (i + 1) * BAY - 0.20
        t = np.linspace(np.pi, 0, 13)
        p.curved(x + np.cos(t) * 0.24, np.sin(t) * 0.24, 0.22, 2.12, 0, 0, 0.0, red * p.tone(0.05), rows=6, grain=0.03, under=1)
        p.block(x - 0.33, x + 0.33, 0.0, 0.22, 0.22, 0.4, chamfer=0.07, tone=STONE * 1.7, mask=0.0, rough=0.7)
        doors = i % 4 != 3
        for k in range(4):
            x0, x1 = a + k * (b - a) / 4 + 0.025, a + (k + 1) * (b - a) / 4 - 0.025
            p.block(x0, x1, 0.18 if doors else 0.16, 0.86, -0.02, 0.1, chamfer=0.01, tone=red * p.tone(0.05) * (0.95 if doors else 0.8), step=0.3)
            p.block(x0 + 0.10, x1 - 0.10, 0.32, 0.72, 0.0, 0.05, chamfer=0.012, tone=GILT if doors else red * 0.9, mask=0.0 if doors else 1.0, rough=0.45, step=0.3)
            p.block(x0, x1, 0.86, 2.06, -0.04, 0.1, chamfer=0.006, tone=red * 0.9, step=0.4)
            p.block(x0 + 0.06, x1 - 0.06, 0.94, 1.98, -0.025, 0.05, chamfer=0.003, tone=PAPER * 0.55, mask=0.0, rough=0.9, step=0.4)
            for u in np.linspace(x0 + 0.06, x1 - 0.06, 4)[1:-1]: p.block(u - 0.022, u + 0.022, 0.94, 1.98, 0.0, 0.05, chamfer=0.003, tone=red, step=0.5)
            for v in np.linspace(0.94, 1.98, 6)[1:-1]: p.block(x0 + 0.06, x1 - 0.06, v - 0.022, v + 0.022, -0.003, 0.05, chamfer=0.003, tone=red, step=0.5)
        # The architrave in three fields, each kept apart by a gilt line; bay by bay blue and green change places
        cool = (AZURITE, MALACHITE) if i % 2 else (MALACHITE, AZURITE)
        p.block(x - 0.02, x + BAY + 0.02, 2.12, 2.50, 0.12, 0.3, chamfer=0.015, tone=cool[0], mask=0.0, rough=0.65)
        p.block(x + 0.75, x + BAY - 0.75, 2.17, 2.45, 0.135, 0.1, chamfer=0.01, tone=cool[1], mask=0.0, rough=0.65)
        for u in (0.28, 0.72, BAY - 0.76, BAY - 0.32): p.block(x + u, x + u + 0.05, 2.14, 2.48, 0.145, 0.1, chamfer=0.005, tone=GILT, mask=0.0, rough=0.4)
        p.block(x + 1.05, x + BAY - 1.05, 2.285, 2.335, 0.145, 0.1, chamfer=0.005, tone=GILT, mask=0.0, rough=0.4)
        # Brackets, one on each column and two between: a block, an arm, and three small blocks that carry the eaves
        for k in range(3):
            c, paint = x + k, (AZURITE, MALACHITE)[(i + k) % 2]
            p.block(c - 0.14, c + 0.14, 2.52, 2.66, 0.20, 0.3, chamfer=0.02, tone=paint, mask=0.0, rough=0.65)
            p.block(c - 0.36, c + 0.36, 2.66, 2.78, 0.26, 0.3, chamfer=0.02, tone=(MALACHITE, AZURITE)[(i + k) % 2], mask=0.0, rough=0.65)
            for u in (-0.30, 0, 0.30): p.block(c + u - 0.09, c + u + 0.09, 2.78, 2.90, 0.30, 0.3, chamfer=0.015, tone=paint * 1.2, mask=0.0, rough=0.65)
        p.block(x - 0.02, x + BAY + 0.02, 2.90, 3.0, 0.32, 0.4, chamfer=0.01, tone=MALACHITE * 0.9, mask=0.0, rough=0.65)
    p.block(-1, p.w + 1, 0.0, 0.16, 0.10, 0.4, chamfer=0.01, tone=STONE * 1.6, mask=0.0, rough=0.7, step=0.5)


# --- India: lime or earth on brick, cusped arches, balconies of carved wood or stone on brackets ---

CARVED, LIME, NICHE = np.array((0.085, 0.050, 0.030)), np.array((0.62, 0.56, 0.46)), np.array((0.10, 0.075, 0.055))


def cusped(p, c, half, y1, tone, n=7):
    """The edge of an arch in lobes: round pads around its head, with the spandrels of the same stone behind them"""
    for k in range(n):
        a = np.pi * (k + 0.5) / n
        x, y, r = c + np.cos(a) * half, y1 - half + np.sin(a) * half * 1.05, half * 0.27
        p.stone([(x + np.cos(t) * r, y + np.sin(t) * r) for t in np.linspace(0, 2 * np.pi, 12, endpoint=False)], 0.05, 0.3, chamfer=0.015, tone=tone * p.tone(0.04), mask=0.0, rough=0.8, step=0.1)


@pattern("front_india_upper", rows=32, columns=512, tiles_up=False)
def india_upper(p, q):
    w = Wall(p, 0.35)
    for i in range(16):
        c, kind = (i + 0.5) * BAY, "wjwnwjanwjwanjwn"[i]
        if kind == "j":     # a jharokha: brackets, a parapet of panels, slender posts, a small sloping roof
            w.hole(c - 0.75, c + 0.75, 0.6, 2.2)
            for s in (-0.7, 0, 0.7): p.block(c + s - 0.09, c + s + 0.09, 0.15, 0.55, 0.30, 0.4, chamfer=0.05, tone=CARVED * 1.4, mask=0.0, rough=0.8)
            p.block(c - 0.95, c + 0.95, 0.52, 0.64, 0.58, 0.7, chamfer=0.02, tone=CARVED * 1.3, mask=0.0, rough=0.8)
            for k in range(5): p.block(c - 0.88 + k * 0.354, c - 0.56 + k * 0.354, 0.66, 1.08, 0.50, 0.2, chamfer=0.02, tone=CARVED * p.tone(0.15) * 1.3, mask=0.0, rough=0.8)
            for s in (-0.86, -0.29, 0.29, 0.86): p.strand((c + s, 1.05, 0.48), (c + s, 1.98, 0.48), 0.055, 0.045, CARVED * 1.3, 0.0, 0.75, 8)
            xs = np.linspace(c - 1.15, c + 1.15, 9)
            p.curved(xs, 0.06 * (1 - ((xs - c) / 1.15) ** 2), 1.95, 2.42, 0.80, 0.10, 0.06, CARVED * 1.6, 0.0, 0.8, rows=4)
        elif kind == "w":   # a window with shutters, under a ledge that keeps off sun and rain
            w.hole(c - 0.42, c + 0.42, 0.75, 1.95)
            w.frame(c - 0.42, c + 0.42, 0.75, 1.95, 0.11, CARVED, 0.05)
            for s in (-1, 1): timber(p, *sorted((c + s * 0.42, c + s * 0.10)), 0.78, 1.92, -0.05, CARVED * 1.5 if i % 4 else np.array((0.055, 0.12, 0.13)), 0.04)
            p.block(c - 0.75, c + 0.75, 2.16, 2.26, 0.40, 0.5, chamfer=0.02, tone=(0.95, 0.95, 0.95), step=0.2)
        elif kind == "a":   # an arch in a shallow frame
            w.hole(c - 0.55, c + 0.55, 0.45, 2.1, arched=True)
            cusped(p, c, 0.55, 2.1, LIME)
            lattice(p, c - 0.55, c + 0.55, 0.45, 1.05, 7, 4, LIME * 0.8, DARK, depth=-0.06)
        else:               # blind niches
            for s in (-0.55, 0.55):
                p.block(c + s - 0.24, c + s + 0.24, 1.15, 1.95, -0.05 + 0.055, 0.1, chamfer=0.03, tone=(0.80, 0.78, 0.74), step=0.2)
                p.block(c + s - 0.13, c + s + 0.13, 1.25, 1.75, 0.012, 0.1, chamfer=0.01, tone=NICHE, mask=0.0, rough=0.95)
    for y, h, z in ((0.0, 0.14, 0.14), (2.62, 0.10, 0.10), (2.84, 0.16, 0.22)): p.block(-1, p.w + 1, y, y + h, z, 0.3, chamfer=0.025, tone=(0.97, 0.97, 0.97), step=0.5, rough_face=0.004)
    for x in np.arange(0.25, p.w, 0.5): p.block(x - 0.07, x + 0.07, 2.72, 2.84, 0.17, 0.2, chamfer=0.02, tone=(0.9, 0.9, 0.9))
    w.build()


@pattern("front_india_ground", rows=32, columns=512, tiles_up=False)
def india_ground(p, q):
    w = Wall(p, 0.50)
    for i in range(16):
        c, kind = (i + 0.5) * BAY, "advawdavdawvadwv"[i]
        if kind == "a":     # an arcade bay, shop within
            w.hole(c - 1.0, c + 1.0, 0.22, 2.35, arched=True)
            cusped(p, c, 1.0, 2.35, LIME, 9)
            for s in (-1, 1): p.strand((c + s * 1.02, 0.25, 0.02), (c + s * 1.02, 1.38, 0.02), 0.12, 0.10, LIME * 0.95, 0.0, 0.8, 10)
            for k in range(4): p.block(c - 0.85 + k * 0.45, c - 0.50 + k * 0.45, 0.25, 0.25 + p.rng.uniform(0.25, 0.55), -0.25, 0.2, chamfer=0.07, bulge=0.05, tone=GOODS[p.rng.integers(0, 4)] * p.tone(0.12), mask=0.0, rough=0.85)
        elif kind == "d":   # a carved door, two leaves with bosses, in a frame within a frame
            w.hole(c - 0.55, c + 0.55, 0.22, 2.05)
            w.frame(c - 0.55, c + 0.55, 0.22, 2.05, 0.13, CARVED, 0.05)
            w.frame(c - 0.74, c + 0.74, 0.22, 2.30, 0.09, CARVED * 1.5, 0.02)
            for s in (-1, 1):
                timber(p, *sorted((c + s * 0.02, c + s * 0.55)), 0.24, 2.05, -0.10, CARVED * 1.4, 0.05, upright=True)
                for y in np.arange(0.4, 2.0, 0.3): p.block(c + s * 0.28 - 0.05, c + s * 0.28 + 0.05, y, y + 0.1, -0.05, 0.05, chamfer=0.03, tone=(0.22, 0.15, 0.06), mask=0.0, rough=0.5)
        elif kind == "v":   # a veranda on posts with brackets, the wall behind it in shade
            w.hole(c - 1.3, c + 1.3, 0.22, 2.25)
            for s in (-1.25, 0, 1.25):
                timber(p, c + s - 0.08, c + s + 0.08, 0.22, 2.25, 0.02, CARVED * 1.3, 0.3)
                p.block(c + s - 0.32, c + s + 0.32, 2.08, 2.25, 0.04, 0.3, chamfer=0.05, tone=CARVED * 1.2, mask=0.0, rough=0.8)
            timber(p, c - 1.35, c + 1.35, 2.25, 2.42, 0.06, CARVED * 1.3)
        else:
            w.hole(c - 0.35, c + 0.35, 1.05, 1.85)
            lattice(p, c - 0.35, c + 0.35, 1.05, 1.85, 4, 4, CARVED * 1.4, DARK, depth=-0.06)
    for k in range(32): p.block(k * 1.5 + 0.01, k * 1.5 + 1.49, 0, 0.22, 0.30, 0.5, chamfer=0.025, tone=(0.30, 0.20, 0.125) * p.tone(0.10, 0.02), mask=0.0, rough=0.9, rough_face=0.008)
    p.block(-1, p.w + 1, 2.80, 3.0, 0.12, 0.3, chamfer=0.03, tone=(0.97, 0.97, 0.97), step=0.5, rough_face=0.004)
    w.build()


# --- Andes ---

@pattern("front_inca", rows=32, columns=512, tiles_up=False)
def inca(p, q):
    """Fieldstone in clay, better stones at the openings. Doors, windows and niches are narrower above than below, under lintels of one stone"""
    openings = []
    def trapezoid(c, half, y0, y1): return [(c - half, y0), (c + half, y0), (c + half * 0.80, y1), (c - half * 0.80, y1)]
    for i in range(16):
        c = (i + 0.5) * BAY
        kind = "dnwnndwn"[i % 8]
        if kind == "d": openings.append((c, 0.46, 0.0, 1.95, -0.45))
        elif kind == "w": openings += [(c - 0.5, 0.28, 1.05, 1.80, -0.40), (c + 0.5, 0.28, 1.05, 1.80, -0.40)]
        else: openings += [(c - 0.75, 0.24, 1.15, 1.80, -0.12), (c, 0.24, 1.15, 1.80, -0.12), (c + 0.75, 0.24, 1.15, 1.80, -0.12)]
    p.bed(-0.05, bumps=0.01)
    def free(q_):
        x, y = q_.mean(0)
        for c, half, y0, y1, _ in openings:
            dx = abs((x - c + p.w / 2) % p.w - p.w / 2)
            if dx < half + 0.20 and y0 - 0.12 < y < y1 + 0.24: return False
        return True
    for cell in p.cells(0.34, 0.8, 0.035, squash=0.72):
        if free(cell): p.stone(cell, p.rng.normal(0, 0.012), 0.12, chamfer=0.035, bulge=0.035, rough_face=0.010, cell=0.10, tilt=p.rng.normal(0, 0.04, 2), tone=p.tone(0.16, 0.04), step=0.05, chips=0.3)
    for c, half, y0, y1, depth in openings:
        deep = depth < -0.2
        p.stone(trapezoid(c, half, y0, y1), depth if deep else -0.045, 0.02, chamfer=0.002, tone=DARK if deep else np.array((0.55, 0.55, 0.55)), mask=0.0 if deep else 1.0, rough=0.95, step=0.1)
        n = max(2, round((y1 - y0) / 0.32))
        for s in (-1, 1):
            for k in range(n):
                a, b = y0 + (y1 - y0) * k / n + 0.012, y0 + (y1 - y0) * (k + 1) / n - 0.012
                ia, ib = (half * (1 - 0.20 * (v - y0) / (y1 - y0)) for v in (a, b))
                out = half + 0.20 + 0.06 * ((k + (s > 0)) % 2)
                quad = [(c + ia, a), (c + out, a), (c + out, b), (c + ib, b)] if s > 0 else [(c - out, a), (c - ia, a), (c - ib, b), (c - out, b)]
                p.stone(quad, 0.02, 0.25, chamfer=0.025, bulge=0.02, tone=p.tone(0.07, 0.02) * 1.06, step=0.08, rough_face=0.005)
        p.block(c - half - 0.18, c + half + 0.18, y1 + 0.01, y1 + 0.24, 0.03, 0.25, chamfer=0.025, bulge=0.02, tone=p.tone(0.06, 0.02) * 1.08, step=0.08, rough_face=0.005)
        if y0 > 0: p.block(c - half - 0.10, c + half + 0.10, y0 - 0.14, y0 - 0.01, 0.03, 0.2, chamfer=0.02, tone=p.tone(0.06, 0.02) * 1.05, step=0.08)

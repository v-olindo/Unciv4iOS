"""Mediterranean after Rome, the Near East, Egypt and the Sahel. Sizes: docs/ios-port/materials/classical/*.md; what is estimated is marked there."""
import numpy as np

from . import pattern
from .fronts import BAY, DARK, OAK, PALE_OAK, SILL, Wall
from .timber import board

GREEN = np.array((0.045, 0.105, 0.070))         # shutters of Italy, darker than measured: #24493C fresh
TURNED = np.array((0.150, 0.092, 0.058))        # mashrabiya under dust
STONE = np.array((0.50, 0.42, 0.31))
RED_WASH = np.array((0.27, 0.115, 0.070))       # ablaq, worn
CONCRETE = np.array((0.33, 0.31, 0.28))
COBALT, TURQUOISE, GLAZE_WHITE, GLAZE_GOLD = np.array((0.025, 0.055, 0.30)), np.array((0.035, 0.28, 0.36)), np.array((0.62, 0.60, 0.50)), np.array((0.50, 0.28, 0.05))


class Front(Wall):
    """With pointed arches, and courses of blocks where it is of stone"""
    def __init__(self, p, thick=0.30):
        super().__init__(p, thick)
        self.pointed, self.recess = [], []

    def point(self, x0, x1, y0, y1, depth=None): (self.pointed if depth is None else self.recess).append((x0, x1, y0, y1, depth))

    def within(self, x, y, x0, x1, y0, y1):
        """Four-centred arch, near enough: two arcs that meet at the top"""
        c, r = (x0 + x1) / 2, (x1 - x0) / 2
        dx = np.abs((x - c + self.p.w / 2) % self.p.w - self.p.w / 2)
        rise = 1.25 * r
        top = y1 - rise + rise * (1 - np.clip(dx / r, 0, 1) ** 1.7) ** 0.75
        return (dx < r) & (y > y0) & (y < top)

    def inside(self, x, y):
        out = super().inside(x, y)
        for x0, x1, y0, y1, _ in self.pointed: out |= self.within(x, y, x0, x1, y0, y1)
        return out

    def finish(self, relief=None, color=None, other=None, rough=0.9, bumps=0.014):
        """relief(x, y): added height. color(x, y): factor on the material. other(x, y): (where, linear colour, roughness) that is not the material"""
        p = self.p
        def height(x, y):
            z = bumps * p.noise(x, y, 0.9, 3, 4)
            for x0, x1, y0, y1, d in self.recess: z = z - d * self.within(x, y, x0, x1, y0, y1)
            if relief is not None: z = z + relief(x, y)
            return np.where(self.inside(x, y), -self.thick, z)      # nothing of the wall goes on behind an opening
        where = (lambda x, y: np.zeros(len(x), bool)) if other is None else lambda x, y: other(x, y)[0]
        def paint(x, y):
            c = np.repeat((1 + 0.07 * p.noise(x, y, 1.6, 9, 4))[:, None], 3, 1)
            if color is not None: c = c * color(x, y)[:, None]
            if other is not None:
                at, tone, _ = other(x, y)
                c = np.where(at[:, None], tone, c)
            return np.where(self.inside(x, y)[:, None], DARK, c)
        mask = lambda x, y: np.where(self.inside(x, y) | where(x, y), 0.0, 1.0)
        def roughness(x, y): return np.where(mask(x, y) > 0, 1.0, np.where(self.inside(x, y), 0.95, rough if other is None else other(x, y)[2]))
        p.bed(0, step=0.04, bumps=0, height=height, color=paint, mask=mask, rough=roughness)


def joints(p, course, length, width=0.05):
    """Share of a joint at a place, for walls of blocks that are one surface"""
    rows = max(1, round(p.h / course))
    def at(x, y):
        h, n = p.h / rows, round(p.w / length)
        r = np.floor(y / h)
        d = np.abs(y / h - np.round(y / h)) * h
        u = x / (p.w / n) + 0.5 * (r % 2)
        e = np.abs(u - np.round(u)) * p.w / n
        return np.clip(1 - np.minimum(d, e) / width, 0, 1), r
    return at


def voussoirs(p, c, half, spring, wide=0.26, n=11, tone=SILL, proud=0.05):
    for k in range(n):
        a0, a1 = np.pi * k / n + 0.02, np.pi * (k + 1) / n - 0.02
        r0, r1 = half + 0.01, half + wide
        p.stone([(c + np.cos(a) * r, spring + np.sin(a) * r) for a, r in ((a0, r0), (a0, r1), (a1, r1), (a1, r0))], proud, 0.3, chamfer=0.012, tone=tone * p.tone(0.08), mask=0.0, rough=0.82, step=0.1)


def jambs(p, c, half, y0, y1, wide=0.24, tone=SILL, proud=0.05, each=0.38):
    n = max(1, round((y1 - y0) / each))
    for s in (-1, 1):
        for k in range(n):
            a = y0 + (y1 - y0) * k / n
            w = wide * (1.25 if k % 2 else 1.0)
            p.block(*sorted((c + s * (half + 0.01), c + s * (half + w))), a + 0.006, a + (y1 - y0) / n - 0.006, proud, 0.3, chamfer=0.012, tone=tone * p.tone(0.08), mask=0.0, rough=0.82, step=0.1)


def bars(p, c, half, y0, y1, z=-0.05, tone=(0.035, 0.032, 0.030)):
    for x in np.linspace(c - half, c + half, 5)[1:-1]: p.strand((x, y0, z), (x, y1, z), 0.022, 0.022, tone, 0.0, 0.6)
    for y in np.linspace(y0, y1, 4)[1:-1]: p.strand((c - half, y, z), (c + half, y + 1e-4, z), 0.02, 0.02, tone, 0.0, 0.6)


# --- Italy and Iberia, 2 to 3: lime-washed storeys over stone-framed arches ---

@pattern("front_italian_upper", rows=32, columns=512, tiles_up=False)
def italian_upper(p, q):
    w = Front(p)
    for i in range(16):
        c, kind = (i + 0.5) * BAY, [0, 1, 0, 2, 0, 1, 3, 0][i % 8]
        if kind == 3: continue
        half, y0, y1 = 0.44, 0.72, 2.16
        if kind == 2:       # two lights under one arch
            w.hole(c - 0.62, c - 0.05, y0, y1, True)
            w.hole(c + 0.05, c + 0.62, y0, y1, True)
            p.strand((c, y0, 0.02), (c, 1.9, 0.02), 0.06, 0.05, SILL * 1.1, 0.0, 0.7, 8)
            jambs(p, c, 0.62, y0, 1.85, 0.18)
            for s in (-1, 1): voussoirs(p, c + s * 0.335, 0.285, 1.875, 0.16, 7)
            p.block(c - 0.95, c + 0.95, y0 - 0.17, y0, 0.14, 0.3, chamfer=0.02, tone=SILL, mask=0.0, rough=0.8, step=0.3)
            continue
        w.hole(c - half, c + half, y0, y1)
        w.frame(c - half, c + half, y0, y1, 0.16, SILL, 0.05, sill=True)
        p.block(c - half - 0.26, c + half + 0.26, y1 + 0.24, y1 + 0.34, 0.16, 0.3, chamfer=0.02, tone=SILL * 1.05, mask=0.0, rough=0.8, step=0.3)
        tone = (GREEN, OAK * 1.1)[i % 3 == 2]
        if kind == 0:
            for s in (-1, 1): w.leaf(*sorted((c + s * (half + 0.17), c + s * (half + 0.60))), y0, y1, 0.07, tone)
        else:
            w.leaf(c - half, c, y0, y1, -0.05, tone)
            w.leaf(c, c + half, y0, y1, -0.05, tone)
    w.finish()
    p.block(-1, p.w + 1, 0.0, 0.20, 0.10, 0.2, chamfer=0.03, tone=SILL, mask=0.0, rough=0.85, step=0.5, rough_face=0.004)


@pattern("front_italian_ground", rows=32, columns=512, tiles_up=False)
def italian_ground(p, q):
    w = Front(p, 0.45)
    for i in range(16):
        c, kind = (i + 0.5) * BAY, [0, 1, 2, 0, 1, 3, 0, 1][i % 8]
        if kind == 0:       # a shop or stable under a round arch
            w.hole(c - 0.95, c + 0.95, 0, 2.50, True)
            jambs(p, c, 0.95, 0, 1.55)
            voussoirs(p, c, 0.95, 1.55, 0.30, 13)
            if i % 2:
                for s in (-1, 1): w.leaf(*sorted((c, c + s * 0.95)), 0.02, 1.55, -0.20, OAK, 4)
            else: p.block(c - 0.95, c + 0.15, 0, 0.85, -0.10, 0.5, chamfer=0.02, tone=SILL * 0.9, mask=0.0, rough=0.85, step=0.2)
        elif kind == 1:
            w.hole(c - 0.34, c + 0.34, 1.05, 1.95)
            w.frame(c - 0.34, c + 0.34, 1.05, 1.95, 0.14, SILL, 0.05, sill=True)
            bars(p, c, 0.34, 1.05, 1.95)
        elif kind == 2:     # the door of the house, studded
            w.hole(c - 0.60, c + 0.60, 0, 2.45, True)
            jambs(p, c, 0.60, 0, 1.85, 0.30)
            voussoirs(p, c, 0.60, 1.85, 0.34, 11)
            for s in (-1, 1): w.leaf(*sorted((c, c + s * 0.60)), 0.02, 1.9, -0.14, OAK * 0.9, 3)
            p.block(c - 0.9, c + 0.9, 0, 0.16, 0.30, 0.3, chamfer=0.02, tone=SILL * 0.9, mask=0.0, rough=0.8, step=0.3)
    at = joints(p, 0.38, 0.85)
    low = lambda y: y < 0.76
    w.finish(relief=lambda x, y: np.where(low(y), 0.05 - 0.05 * at(x, y)[0], 0), other=lambda x, y: (low(y), SILL * (0.95 - 0.35 * at(x, y)[0])[:, None], 0.85))


# --- Iran and Iraq, 2 to 3: blind walls of earth render, pointed niches ---

@pattern("front_persian_upper", rows=32, columns=512, tiles_up=False)
def persian_upper(p, q):
    w = Front(p, 0.28)
    for i in range(16):
        c, kind = (i + 0.5) * BAY, [0, 1, 2, 0, 1, 0, 2, 1][i % 8]
        if kind == 0:       # shallow niche with a small window in it
            w.point(c - 0.62, c + 0.62, 0.45, 2.45, 0.10)
            w.point(c - 0.30, c + 0.30, 0.85, 1.90)
            bars(p, c, 0.30, 0.85, 1.75, -0.16, OAK * 0.8)
        elif kind == 1:     # three openings with lattices of wood
            for s in (-0.72, 0, 0.72):
                w.point(c + s - 0.27, c + s + 0.27, 0.70, 2.15)
                for k in range(3): board(p, c + s - 0.27, c + s + 0.27, 0.72 + k * 0.42, 0.78 + k * 0.42, -0.10, 0.03, None, False, 0.4, 0.0, 0.8, PALE_OAK * 0.9)
                for k in range(3): board(p, c + s - 0.20 + k * 0.17, c + s - 0.15 + k * 0.17, 0.70, 1.75, -0.09, 0.03, None, True, 0.4, 0.0, 0.8, PALE_OAK)
        else:
            for k in range(2): w.hole(c - 0.35 + k * 0.45, c - 0.10 + k * 0.45, 1.75, 2.05)
    straw = lambda x, y: 1 + 0.07 * p.noise(x, y, 0.16, 13, 2, cell_y=0.06)
    w.finish(color=straw, bumps=0.022)
    # Parapet and spouts: a row of bricks on edge
    for k in range(round(p.w / 0.15)): p.block(k * 0.15 + 0.012, k * 0.15 + 0.138, 2.72, 2.95, 0.05, 0.2, chamfer=0.01, tone=p.tone(0.10, 0.03) * 1.08, step=0.1)
    for x in np.arange(2.9, p.w, 6.0): p.strand((x, 2.55, 0.5), (x, 2.56, -0.1), 0.07, 0.07, PALE_OAK, 0.0, 0.85, 8)


@pattern("front_persian_ground", rows=32, columns=512, tiles_up=False)
def persian_ground(p, q):
    w = Front(p, 0.45)
    for i in range(16):
        c, kind = (i + 0.5) * BAY, [0, 1, 2, 1, 3, 1, 0, 2][i % 8]
        if kind in (0, 3):  # porch of brick around a double door, with benches
            w.point(c - 0.80, c + 0.80, 0, 2.60, 0.22)
            w.hole(c - 0.48, c + 0.48, 0, 1.90)
            for s in (-1, 1):
                w.leaf(*sorted((c, c + s * 0.48)), 0.02, 1.90, -0.30, (OAK, TURQUOISE * 0.45 + 0.03)[kind == 3], 2)
                for k in range(16): p.block(*sorted((c + s * 0.83, c + s * 1.10)), k * 0.155 + 0.008, k * 0.155 + 0.147, 0.06, 0.3, chamfer=0.01, tone=np.array((1.22, 1.16, 1.05)) * p.tone(0.10, 0.03), step=0.15)
                p.block(*sorted((c + s * 0.50, c + s * 0.82)), 0, 0.42, -0.02, 0.3, chamfer=0.02, tone=(1.1, 1.06, 1.0), step=0.2)
            p.block(c - 1.10, c + 1.10, 2.62, 2.78, 0.06, 0.3, chamfer=0.01, tone=(1.18, 1.12, 1.0), step=0.2)
        elif kind == 2:     # stall in the bazaar
            w.point(c - 0.95, c + 0.95, 0, 2.55)
            p.block(c - 0.95, c + 0.95, 0, 0.55, 0.05, 0.5, chamfer=0.03, tone=(1.05, 1.05, 1.05), step=0.2)
            for k in range(6): p.block(c - 0.85 + k * 0.29, c - 0.62 + k * 0.29, 0.55, 0.72 + p.rng.uniform(0, 0.2), -0.05, 0.2, chamfer=0.05, bulge=0.04, tone=p.rng.uniform((0.16, 0.06, 0.03), (0.45, 0.28, 0.12)), mask=0.0, rough=0.8)
        elif i % 4 == 1: w.hole(c - 0.18, c + 0.18, 2.0, 2.35)
    w.finish(color=lambda x, y: (1 + 0.07 * p.noise(x, y, 0.16, 13, 2, cell_y=0.06)) * (1 - 0.14 * np.clip(0.7 - y, 0, 1)), bumps=0.022)


# --- Cairo, 2 to 3: blocks below, plaster and bays of turned wood above ---

@pattern("front_cairo_upper", rows=32, columns=512, tiles_up=False)
def cairo_upper(p, q):
    w = Front(p, 0.28)
    for i in range(16):
        c, kind = (i + 0.5) * BAY, [0, 1, 2, 0, 1, 1, 0, 2][i % 8]
        if kind == 0:       # mashrabiya: a box of lattice on brackets
            half = 0.92
            for s in np.linspace(-half + 0.1, half - 0.1, 4): p.block(c + s - 0.07, c + s + 0.07, 0.28, 0.58, 0.42, 0.5, chamfer=0.03, tone=TURNED * 0.9, mask=0.0, rough=0.8, step=0.1)
            p.block(c - half, c + half, 0.56, 2.42, 0.50, 0.6, chamfer=0.01, tone=TURNED * 0.42, mask=0.0, rough=0.9, step=0.3)
            for y, h in ((0.56, 0.16), (1.16, 0.08), (1.80, 0.08), (2.32, 0.16)): board(p, c - half - 0.04, c + half + 0.04, y, y + h, 0.58, 0.1, None, False, 0.5, 0.0, 0.8, TURNED * 1.25)
            for x in np.linspace(c - half, c + half, 4): board(p, x - 0.05, x + 0.05, 0.56, 2.42, 0.57, 0.1, None, True, 0.5, 0.0, 0.8, TURNED * 1.2)
            # Beads are 33 mm apart, a third of a texel: drawn as a net ten times as wide
            for k in np.linspace(c - half, c + half, 19): p.strand((k, 0.72, 0.53), (k, 2.32, 0.53), 0.016, 0.016, TURNED, 0.0, 0.8, 4)
            for y in np.linspace(0.78, 2.26, 15): p.strand((c - half, y, 0.53), (c + half, y + 1e-4, 0.53), 0.016, 0.016, TURNED, 0.0, 0.8, 4)
            p.block(c - half - 0.12, c + half + 0.12, 2.46, 2.56, 0.66, 0.6, chamfer=0.02, tone=TURNED * 1.1, mask=0.0, rough=0.8, step=0.3)
        elif kind == 1:
            w.hole(c - 0.36, c + 0.36, 0.85, 1.95)
            w.frame(c - 0.36, c + 0.36, 0.85, 1.95, 0.08, TURNED, 0.03)
            for k in np.linspace(c - 0.36, c + 0.36, 8): p.strand((k, 0.85, -0.04), (k, 1.95, -0.04), 0.014, 0.014, TURNED, 0.0, 0.8, 4)
            for k in np.linspace(0.85, 1.95, 11): p.strand((c - 0.36, k, -0.04), (c + 0.36, k + 1e-4, -0.04), 0.014, 0.014, TURNED, 0.0, 0.8, 4)
    w.finish()


@pattern("front_cairo_ground", rows=32, columns=512, tiles_up=False)
def cairo_ground(p, q):
    w = Front(p, 0.45)
    at = joints(p, 0.39, 0.60)
    portals = []
    for i in range(16):
        c, kind = (i + 0.5) * BAY, [0, 1, 2, 1, 2, 0, 1, 2][i % 8]
        if kind == 0:
            portals.append(c)
            w.point(c - 0.78, c + 0.78, 0, 2.72, 0.24)
            w.hole(c - 0.50, c + 0.50, 0, 1.90)
            for s in (-1, 1): w.leaf(*sorted((c, c + s * 0.50)), 0.02, 1.90, -0.32, OAK, 2)
        elif kind == 1:
            w.hole(c - 0.32, c + 0.32, 1.15, 1.95)
            bars(p, c, 0.32, 1.15, 1.95)
        else:
            w.point(c - 0.92, c + 0.92, 0, 2.50)
            p.block(c - 0.92, c + 0.92, 0, 0.60, 0.04, 0.5, chamfer=0.02, tone=(1.05, 1.05, 1.05), step=0.2)
    def striped(x, y):
        j, r = at(x, y)
        near = np.zeros(len(x), bool)
        for c in portals: near |= np.abs((x - c + p.w / 2) % p.w - p.w / 2) < 1.35
        return near & (r % 2 == 1), RED_WASH * (1 - 0.3 * j + 0.15 * p.noise(x, y, 0.5, 30, 3))[:, None], 0.88
    w.finish(relief=lambda x, y: -0.030 * at(x, y)[0], color=lambda x, y: 1 - 0.28 * at(x, y)[0], other=striped)


# --- mosques and madrasas: an arcade ---

@pattern("front_iwan", rows=32, columns=512, tiles_up=False)
def iwan(p, q):
    """Pointed arches in frames, one to a bay. glazed: the spandrels are tile; striped: courses of red stone"""
    w = Front(p, 0.60)
    for i in range(16): w.point((i + 0.5) * BAY - 1.02, (i + 0.5) * BAY + 1.02, 0, 2.45)
    at = joints(p, 0.39, 0.60)
    def other(x, y):
        u = (x % BAY) - BAY / 2
        around = np.zeros(len(x), bool)
        arch = w.within(u + BAY / 2, y, BAY / 2 - 1.14, BAY / 2 + 1.14, -1, 2.58)
        if q["glazed"]:
            panel = (np.abs(u) < 1.30) & (y > 1.25) & (y < 2.66) & ~arch
            line = (np.abs(u) < 1.38) & (y < 2.76) & ~((np.abs(u) < 1.28) & (y < 2.66))
            band = y > 2.80
            vine = np.sin(x * 21 + 2.2 * np.sin(y * 17)) * np.sin(y * 19) > 0.62
            tone = np.where(vine[:, None], np.where((np.floor(x * 3.4) % 2 == 0)[:, None], GLAZE_WHITE, TURQUOISE), COBALT)
            tone = np.where(line[:, None], TURQUOISE, tone)
            return panel | line | band, tone, 0.25
        j, r = at(x, y)
        return r % 2 == 1, RED_WASH * (1 - 0.3 * j + 0.15 * p.noise(x, y, 0.5, 30, 3))[:, None], 0.88
    def relief(x, y):
        u = (x % BAY) - BAY / 2
        frame = 0.05 * ((np.abs(u) > 1.30) | (y > 2.68))
        return frame if q["glazed"] else frame - 0.03 * at(x, y)[0]
    w.finish(relief=relief, other=other, color=None if q["glazed"] else lambda x, y: 1 - 0.28 * at(x, y)[0])
    for i in range(16): p.strand((i * BAY, 0, 0.02), (i * BAY, 2.6, 0.02), 0.10, 0.10, (1.08, 1.08, 1.08), 1.0, 1.0, 10)


# --- the Sahel: piers of earth, beams that stay in the wall as a scaffold ---

def sahel(p, ground):
    w = Front(p, 0.40)
    pier = lambda x: np.clip(1 - (np.abs(x / BAY - np.round(x / BAY)) * BAY / 0.30) ** 2, 0, 1) ** 0.5
    for i in range(16):
        c, kind = (i + 0.5) * BAY, [0, 1, 2, 1][i % 4]
        if ground and kind == 0:
            w.hole(c - 0.45, c + 0.45, 0, 1.85)
            w.frame(c - 0.45, c + 0.45, 0, 1.85, 0.12, OAK, 0.09)
            w.leaf(c - 0.45, c + 0.45, 0.02, 1.85, -0.18, OAK * 1.2, 3)
        elif not ground and kind == 0:      # Moorish window of Djenne and Timbuktu: a pair of small arches in a board
            board(p, c - 0.42, c + 0.42, 0.80, 1.72, 0.05, 0.1, None, True, 0.6, 0.0, 0.8, OAK * 1.3)
            for s in (-0.2, 0.2): p.block(c + s - 0.13, c + s + 0.13, 0.92, 1.52, 0.056, 0.05, chamfer=0.01, tone=DARK, mask=0.0, rough=0.95, step=0.1)
        elif kind == 1: w.hole(c - 0.16, c + 0.16, 1.45, 1.85)
    # Strokes of the hand, a palm wide, in arcs
    def strokes(x, y): return 0.012 * np.sin((y + 0.10 * np.cos(x * 2 * np.pi / 0.75) + 0.05 * p.noise(x, y, 0.8, 41, 2)) * 2 * np.pi / 0.21)
    w.finish(relief=lambda x, y: 0.22 * pier(x) + strokes(x, y), color=lambda x, y: 1 - 0.10 * np.clip(0.5 - y, 0, 1) + 0.06 * p.noise(x, y, 0.25, 42, 3), bumps=0.03)
    if not ground:
        for y in (1.05, 2.25):
            for x in np.arange(0.75, p.w, 0.75):
                if y < 2 and abs(x / BAY - np.round(x / BAY)) * BAY > 0.4: continue
                p.strand((x, y, 0.62), (x + 0.02, y + 0.03, -0.1), 0.055, 0.060, OAK * 1.25 * p.tone(0.15), 0.0, 0.85, 8)
                p.strand((x, y, 0.62), (x, y + 0.0005, 0.622), 0.055, 0.001, OAK * 0.55, 0.0, 0.85, 8)


@pattern("front_sahel_upper", rows=32, columns=512, tiles_up=False)
def sahel_upper(p, q): sahel(p, False)


@pattern("front_sahel_ground", rows=32, columns=512, tiles_up=False)
def sahel_ground(p, q): sahel(p, True)


# --- Cairo and much of the world today: a frame of raw concrete filled with red brick ---

def framed(p, q, ground):
    """The brick is the material. Courses are drawn larger, as in front_brick"""
    w = Front(p, 0.22)
    for i in range(16):
        c, kind = (i + 0.5) * BAY, [0, 1, 0, 2, 1, 0, 3, 0][i % 8]
        if ground and i % 2 == 0:
            w.hole(c - 1.05, c + 1.05, 0, 2.30)
            if i % 4 == 0:      # roller shutter
                for k in range(14): p.block(c - 1.05, c + 1.05, k * 0.165, k * 0.165 + 0.155, -0.06, 0.05, chamfer=0.02, tone=np.array(((0.10, 0.19, 0.22), (0.25, 0.25, 0.24), (0.20, 0.07, 0.04)))[i // 4 % 3], mask=0.0, rough=0.6, step=0.4)
            p.block(c - 1.15, c + 1.15, 2.30, 2.55, 0.10, 0.2, chamfer=0.01, tone=np.array(((0.06, 0.13, 0.22), (0.45, 0.40, 0.30), (0.30, 0.055, 0.035), (0.05, 0.16, 0.10)))[i // 2 % 4], mask=0.0, rough=0.7, step=0.3)
        elif kind in (0, 1) or ground:
            w.hole(c - 0.50, c + 0.50, 0.95, 2.05)
            for s in (-1, 1): board(p, *sorted((c + s * 0.03, c + s * 0.48)), 0.97, 2.03, -0.06, 0.04, None, True, 0.3, 0.0, 0.6, (np.array((0.10, 0.18, 0.13)), np.array((0.24, 0.17, 0.11)))[i % 2])
        elif kind == 2:         # balcony with its washing and a unit for cool air
            w.hole(c - 0.60, c + 0.60, 0.12, 2.15)
            p.block(c - 1.10, c + 1.10, 0.02, 0.14, 0.60, 0.6, chamfer=0.01, tone=CONCRETE, mask=0.0, rough=0.9, step=0.4)
            p.block(c - 1.10, c + 1.10, 0.14, 0.95, 0.58, 0.05, chamfer=0.01, tone=CONCRETE * 1.15, mask=0.0, rough=0.9, step=0.4)
            p.block(c + 0.70, c + 1.25, 1.70, 2.10, 0.25, 0.3, chamfer=0.02, tone=(0.52, 0.51, 0.47), mask=0.0, rough=0.5, step=0.3)
    h, long = 3.0 / max(4, round(3.0 / (0.075 * q["larger"]))), 0.225 * q["larger"]
    def course(x, y):
        r = np.floor(y / h)
        n = round(p.w / long)
        u = x / (p.w / n) + 0.5 * (r % 2)
        d = np.minimum(np.abs(y / h - np.round(y / h)) * h, np.abs(u - np.round(u)) * p.w / n)
        k = (np.floor(u) * 7 + r * 13).astype(int) % 97
        return np.clip(1 - d / 0.035, 0, 1), np.sin(k * 12.9) * 0.5
    def other(x, y):
        post = np.abs(x / 6.0 - np.round(x / 6.0)) * 6.0 < 0.20
        slab = y > 2.68
        mortar = course(x, y)[0] > 0.45
        tone = np.where((post | slab)[:, None], CONCRETE, np.array((0.36, 0.31, 0.25))) * (1 + 0.14 * p.noise(x, y, 0.5, 50, 4))[:, None]
        return post | slab | mortar, tone, 0.92
    def relief(x, y):
        post = (np.abs(x / 6.0 - np.round(x / 6.0)) * 6.0 < 0.20) | (y > 2.68)
        return np.where(post, 0.05, -0.02 * course(x, y)[0] + 0.006 * course(x, y)[1])
    w.finish(relief=relief, color=lambda x, y: 1 + 0.24 * course(x, y)[1], other=other)


@pattern("front_framed_upper", rows=32, columns=512, tiles_up=False)
def framed_upper(p, q): framed(p, q, False)


@pattern("front_framed_ground", rows=32, columns=512, tiles_up=False)
def framed_ground(p, q): framed(p, q, True)


# --- masonry ---

@pattern("banded")
def banded(p, q):
    """Courses of stone, then a band of brick that goes right through the wall. Theodosian walls: seven and five"""
    p.bed(-0.02, bumps=0.004, step=0.03)
    stones, bricks = q["stones"], q["bricks"]
    period = stones * q["course"] + bricks * q["brick"]
    times = max(1, round(p.h / period))
    k = p.h / (times * period)
    clay, y, g = np.array(q_color(q["clay"])), 0.0, q["joint"]
    for t in range(times):
        for r in range(stones + bricks):
            stone = r < stones
            high = (q["course"] if stone else q["brick"]) * k
            n = max(2, round(p.w / (q["length"] if stone else q["brickLength"])))
            cuts = (np.arange(n + 1) + 0.5 * (r % 2)) * p.w / n
            if stone: cuts[1:-1] += p.rng.uniform(-0.18, 0.18, n - 1) * p.w / n
            for i in range(n):
                p.block(cuts[i] + g / 2, cuts[i + 1] - g / 2, y + g / 2, y + high - g / 2, p.rng.normal(0, 0.008 if stone else 0.004), 0.06, chamfer=0.012 if stone else 0.005, rough_face=0.010 if stone else 0.003, chips=0.5, bulge=0.012 if stone else 0.0,
                        tone=p.tone(0.11, 0.025) if stone else clay * p.tone(0.16, 0.05), mask=1.0 if stone else 0.0, rough=1.0 if stone else 0.9, step=0.06)
            y += high


def q_color(name): return {"rose": (0.36, 0.145, 0.085), "buff": (0.42, 0.29, 0.18)}[name]


@pattern("striped_ashlar")
def striped_ashlar(p, q):
    """Every other course of another stone, or washed with ochre: its colour is the second one"""
    p.bed(-q["jointDepth"], bumps=0.003, color=(0.40, 0.33, 0.25))
    rows = 2 * max(1, round(p.h / q["course"] / 2))
    n = max(2, round(p.w / q["length"]))
    for r in range(rows):
        for i in range(n):
            x0, x1, other = (i + 0.5 * (r % 2)) * p.w / n, (i + 1 + 0.5 * (r % 2)) * p.w / n, r % 2
            p.block(x0 + q["joint"] / 2, x1 - q["joint"] / 2, p.h * r / rows + q["joint"] / 2, p.h * (r + 1) / rows - q["joint"] / 2, p.rng.normal(0, 0.003), 0.05, chamfer=0.008, rough_face=0.005, cell=0.09, chips=0.25,
                    tone=p.second * p.tone(0.13, 0.03) if other else p.tone(0.08, 0.015), mask=0.0 if other else 1.0, rough=0.88 if other else 1.0)


@pattern("reticulate", columns=128)
def reticulate(p, q):
    """Small pyramids of tuff, their square bases set on edge"""
    p.bed(-q["jointDepth"], bumps=0.002, step=0.02)
    nx = max(2, round(p.w / (q["size"] * 1.414)))
    ny = 2 * max(1, round(p.h / (q["size"] * 1.414)))
    a, b, g = p.w / nx / 2, p.h / ny, q["joint"] * 0.7
    for r in range(ny):
        for i in range(nx):
            x, y = (2 * i + 1 + r % 2) * a, (r + 0.5) * b
            p.stone([(x - a + g, y), (x, y - b + g), (x + a - g, y), (x, y + b - g)], p.rng.normal(0, 0.003), 0.05, chamfer=0.005, rough_face=0.004, cell=0.04, chips=0.5, tilt=p.rng.normal(0, 0.03, 2), tone=p.tone(0.12, 0.04), step=0.03)


@pattern("hand_render", rows=48, columns=256)
def hand_render(p, q):
    """Mud put on with the palm: overlapping arcs, cracks, and runs of rain"""
    s = q["stroke"]
    def height(x, y):
        # Strokes as long as an arm swings, each crossing the last at another angle: where two meet, a ridge stays
        sweep = lambda seed, bend: np.abs(np.sin(np.pi * (y / s + bend * p.noise(x, y, 7 * s, seed, 2)) * round(p.h / s) * s / p.h))
        here = np.clip(p.noise(x, y, 4 * s, 15, 2) * 3 + 0.5, 0, 1)
        crack = np.abs(p.noise(x, y, 2.5 * s, 8, 3))
        return 0.05 * s * (sweep(5, 1.5) * here + sweep(6, -2.0) * (1 - here)) + 0.45 * s * p.noise(x, y, 8 * s, 7, 3) - 0.10 * s * np.exp(-(crack / 0.02) ** 2) * q["cracks"] * 2
    p.bed(0, step=s / 7, bumps=0, height=height, mask=1.0, rough=1.0,
          color=lambda x, y: np.repeat((1 + 0.10 * p.noise(x, y, 5 * s, 9, 4) - 0.10 * np.clip(p.noise(x, y, 2 * s, 12, 2, cell_y=16 * s), 0, 1))[:, None], 3, 1))


@pattern("bannai", columns=256)
def bannai(p, q):
    """Glazed bricks on end in plain brickwork, three units high and one wide: each stands one unit higher than its neighbour, and they join into lines that climb"""
    p.bed(-q["jointDepth"], bumps=0.001, step=0.02)
    nx, ny = 12 * max(1, round(p.w / q["module"] / 12)), 12 * max(1, round(p.h / q["module"] / 12))
    a, b, g = p.w / nx, p.h / ny, q["joint"] / 2
    X, Y = np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij")
    line = ((X + Y) % 12 < 2) | ((Y - X) % 12 < 2)
    heart = (np.abs((X + Y) % 12 - 6.5) < 1) & (np.abs((Y - X) % 12 - 6.5) < 1)
    def lay(x0, x1, y0, y1, tone, mask, rough): p.block(x0 * a + g, x1 * a - g, y0 * b + g, y1 * b - g, p.rng.normal(0, 0.002), 0.03, chamfer=0.004, rough_face=0.0015 * mask, tone=tone * p.tone(0.08, 0.02), mask=mask, rough=rough, step=0.05, chips=0.2)
    for x in range(nx):
        for y in range(ny):
            if line[x, y] and not line[x, y - 1]:
                n = 1
                while n < 6 and line[x, (y + n) % ny]: n += 1
                lay(x, x + 1, y, y + n, COBALT * 1.3, 0.0, 0.25)
            elif heart[x, y]: lay(x, x + 1, y, y + 1, TURQUOISE, 0.0, 0.25)
    plain = ~line & ~heart
    for y in range(ny):
        x = 0
        while x < nx:
            if not plain[x, y]: x += 1; continue
            e = x + 1
            while e < nx and e - x < 3 and plain[e, y]: e += 1
            lay(x, e, y, y + 1, np.ones(3), 1.0, 1.0)
            x = e


@pattern("ishtar", columns=256)
def ishtar(p, q):
    """Babylon's gate: glazed bricks, bulls and dragons moulded across them in relief, rows of rosettes between"""
    w, h = p.w / round(p.w / q["length"]), p.h / round(p.h / q["height"])
    rows = 2            # of animals, one above the other: 2 m long, just under 1 m high
    step, lane = p.w / round(p.w / 3.0), 0.80 * p.h / rows
    side = lambda y: np.clip(np.floor((y - 0.20 * p.h) / lane), 0, rows - 1)
    def beast(x, y):        # a bull walking: body, legs, neck, head, horn, tail, as soft shapes
        k = side(y)
        u = (((x + 0.5 * step * k) % step) - step / 2) / 1.10
        v = (y - 0.20 * p.h - (k + 0.5) * lane) / 0.62
        def blob(cx, cy, rx, ry): return 1 - ((u - cx) / rx) ** 2 - ((v - cy) / ry) ** 2
        legs = np.max([np.where(np.abs(u - c - lean * (v + 0.9)) < 0.055 + 0.035 * np.clip(v + 0.5, 0, 1), 1.0 * (v > -0.92) * (v < 0.1), 0) for c, lean in ((-0.72, 0.16), (-0.50, -0.05), (0.26, 0.10), (0.56, -0.16))], 0)
        tail = np.where((np.abs(u + 0.74 + 0.10 * (v - 0.2)) < 0.03) & (v > -0.55) & (v < 0.32), 1.0, 0)
        horn = np.where((np.abs(u - 0.86 - 0.10 * (v - 0.7)) < 0.03) & (v > 0.66) & (v < 1.02), 1.0, 0)
        return np.where((y > 0.20 * p.h) & (y < 0.20 * p.h + rows * lane), np.max([blob(-0.10, 0.18, 0.66, 0.32), blob(0.42, 0.30, 0.30, 0.40), blob(0.66, 0.50, 0.20, 0.26), blob(0.86, 0.56, 0.22, 0.13), legs, tail, horn], 0), 0)
    def rosette(x, y):
        r0 = 0.055 * p.h
        n = round(p.w / (4.2 * r0))
        dx, dy = ((x / p.w * n) % 1 - 0.5) * p.w / n, y - 0.09 * p.h
        r, a = np.hypot(dx, dy) / r0, np.arctan2(dy, dx)
        return (r < 0.82 + 0.18 * np.cos(8 * a)), r < 0.30
    def border(y): return (np.abs(y - 0.005 * p.h) < 0.02 * p.h) | (np.abs(y - 0.175 * p.h) < 0.012 * p.h)
    def joint(x, y):
        r = np.floor(y / h)
        u = x / w + 0.5 * (r % 2)
        return np.clip(1 - np.minimum(np.abs(u - np.round(u)) * w, np.abs(y / h - np.round(y / h)) * h) / (0.7 * q["joint"]), 0, 1), np.sin((np.floor(u) * 7 + r * 31) * 12.9)
    def height(x, y): return 0.03 * np.clip(beast(x, y) * 3, 0, 1) + 0.02 * rosette(x, y)[0] - 0.012 * joint(x, y)[0]
    def color(x, y):
        c = (1 + 0.16 * joint(x, y)[1] + 0.12 * p.noise(x, y, 0.4, 4, 3))[:, None] * np.ones(3)
        pale = np.where((side(y) == 0)[:, None], GLAZE_GOLD, GLAZE_WHITE)
        c = np.where((beast(x, y) > 0)[:, None], pale, c)
        petal, heart = rosette(x, y)
        c = np.where(petal[:, None], GLAZE_WHITE, c)
        c = np.where((heart | border(y))[:, None], GLAZE_GOLD, c)
        return c * (1 - 0.45 * joint(x, y)[0])[:, None]
    own = lambda x, y: np.where((beast(x, y) > 0) | rosette(x, y)[0] | border(y), 0.0, 1.0)
    p.bed(0, step=0.02, bumps=0.001, height=height, color=color, mask=own, rough=lambda x, y: np.where(own(x, y) > 0, 1.0, 0.35))


@pattern("egyptian_relief")
def egyptian_relief(p, q):
    """Sandstone dressed smooth after building, figures sunk into it, colour left in the hollows: a row of people, signs in columns, lines between"""
    at = joints(p, q["course"], q["length"], 0.03)
    figures = max(4, round(p.w / (0.42 * p.h)))
    step = p.w / figures
    def body(x, y):
        k = np.floor(x / step)
        u = ((x % step) / step - 0.5) * np.where(k % 2 == 0, 1, -1) * step / p.h * 2.1
        v = (y / p.h - 0.10) / 0.56
        def box(cx, cy, rx, ry): return (np.abs(u - cx) < rx) & (np.abs(v - cy) < ry)
        def blob(cx, cy, rx, ry): return ((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2 < 1
        skin = box(-0.09, 0.17, 0.035, 0.17) | box(0.10, 0.17, 0.035, 0.17) | box(0, 0.62, 0.115 * (0.75 + 0.6 * (v - 0.45)), 0.16) | blob(0.02, 0.86, 0.065, 0.075) | (np.abs(v - 0.66 + 0.45 * (u - 0.10)) < 0.028) & (u > 0.05) & (u < 0.34)
        kilt = (np.abs(u) < 0.10 + 0.22 * np.clip(0.50 - v, 0, 0.3)) & (v > 0.30) & (v < 0.49)
        crown = blob(-0.02, 0.97, 0.06, 0.10) & (v > 0.90)
        staff = (np.abs(u - 0.33) < 0.014) & (v > 0) & (v < 0.95)
        return skin, kilt, crown | staff, k
    def signs(x, y):
        v = y / p.h
        row = (v > 0.72) & (v < 0.95)
        cell = p.h * 0.075
        n = round(p.w / cell)
        i, j = np.floor(x / p.w * n).astype(int), np.floor((v - 0.72) / 0.23 * 3).astype(int)
        u, t = (x / p.w * n) % 1 - 0.5, ((v - 0.72) / 0.23 * 3) % 1 - 0.5
        kind = (i * 7 + j * 11 + i * j * 3) % 5
        shape = np.select([kind == 0, kind == 1, kind == 2, kind == 3], [np.hypot(u, t) < 0.30, (np.abs(t) < 0.13) & (np.abs(u) < 0.38), (np.abs(u) < 0.11) & (np.abs(t) < 0.40), np.abs(u) + np.abs(t) < 0.36], (np.abs(t + 0.25 * np.abs(u)) < 0.14) & (np.abs(u) < 0.4))
        return row & shape & (i % 4 != 3), row & (i % 4 == 3) & (np.abs(u) < 0.10)
    def lines(y): return (np.abs(y / p.h - 0.06) < 0.014) | (np.abs(y / p.h - 0.70) < 0.010) | (np.abs(y / p.h - 0.975) < 0.012)
    def all_of(x, y):
        a, b, c, k = body(x, y)
        s, r = signs(x, y)
        return a, b, c, s, r | lines(y), k
    def height(x, y):
        a, b, c, s, r, _ = all_of(x, y)
        return -q["sunk"] * (a | b | c | s | r) - 0.012 * at(x, y)[0] + 0.004 * p.noise(x, y, 0.5, 3, 3)
    def worn(x, y): return p.noise(x, y, 1.1, 77, 4) > q["worn"] * 2 - 1
    def color(x, y):
        a, b, c, s, r, k = all_of(x, y)
        stone = (1 + 0.07 * p.noise(x, y, 0.9, 5, 4) - 0.16 * at(x, y)[0])[:, None] * np.ones(3)
        paint = np.select([a, b, c | r], [np.where(k % 2 == 0, 0, 1), np.full(len(x), 2), np.full(len(x), 3)], np.where(np.floor(x * 5) % 2 == 0, 3, 4)).astype(int)
        pots = np.array(((0.24, 0.075, 0.040), (0.42, 0.25, 0.085), (0.60, 0.55, 0.44), (0.045, 0.145, 0.25), (0.075, 0.22, 0.14)))
        return np.where(((a | b | c | s | r) & worn(x, y))[:, None], pots[paint], stone * np.where((a | b | c | s | r)[:, None], 0.80, 1.0))
    def mask(x, y):
        a, b, c, s, r, _ = all_of(x, y)
        return np.where((a | b | c | s | r) & worn(x, y), 0.0, 1.0)
    p.bed(0, step=0.022, bumps=0, height=height, color=color, mask=mask, rough=lambda x, y: np.where(mask(x, y) > 0, 1.0, 0.85))

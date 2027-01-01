"""Fronts of houses, one storey high, 16 bays of 3 m: a plastered wall with real openings in it, and what hangs in and before them.

Only the plaster is the material and takes the colour of the house; wood, stone sills and the dark inside keep their own.
"""
import numpy as np

from . import pattern
from .timber import board

OAK, PALE_OAK, SILL, DARK = np.array((0.155, 0.105, 0.066)), np.array((0.27, 0.20, 0.13)), np.array((0.46, 0.41, 0.32)), np.array((0.030, 0.024, 0.019))
PAINTS = np.array(((0.16, 0.085, 0.045), (0.075, 0.115, 0.095), (0.21, 0.060, 0.035)))
BAY = 3.0


class Wall:
    def __init__(self, p, thick=0.30):
        self.p, self.thick, self.holes = p, thick, []

    def hole(self, x0, x1, y0, y1, arched=False): self.holes.append((x0, x1, y0, y1, arched))

    def inside(self, x, y):
        out = np.zeros(len(x), bool)
        for x0, x1, y0, y1, arched in self.holes:
            dx = (x - (x0 + x1) / 2 + self.p.w / 2) % self.p.w - self.p.w / 2
            r = (x1 - x0) / 2
            m = (np.abs(dx) < r) & (y > y0) & (y < y1)
            if arched: m &= (y < y1 - r) | (np.hypot(dx, y - (y1 - r)) < r)
            out |= m
        return out

    def build(self, dado=None):
        p = self.p
        def height(x, y): return 0.014 * p.noise(x, y, 0.9, 3, 4) - self.thick * self.inside(x, y) + (0.02 * (y < dado[0]) if dado else 0)
        def color(x, y):
            c = np.repeat((1 + 0.06 * p.noise(x, y, 1.6, 9, 4))[:, None], 3, 1)
            if dado: c = np.where((y < dado[0])[:, None], np.array(dado[1]) * c, c)
            return np.where(self.inside(x, y)[:, None], DARK, c)
        def mask(x, y): return np.where(self.inside(x, y) | ((y < dado[0]) if dado else False), 0.0, 1.0)
        p.bed(0, step=0.05, bumps=0, height=height, color=color, mask=mask, rough=lambda x, y: np.where(mask(x, y) > 0, 1.0, 0.9))

    def frame(self, x0, x1, y0, y1, w=0.14, tone=OAK, proud=0.03, sill=False, lintel=True):
        p = self.p
        for a, b in ((x0 - w, x0), (x1, x1 + w)): p.block(a, b, y0, y1, proud, 0.25, chamfer=0.01, tone=tone * p.tone(0.08), mask=0.0, rough=0.8, step=0.3, rough_face=0.003)
        if lintel: p.block(x0 - 2.2 * w, x1 + 2.2 * w, y1, y1 + 1.5 * w, proud + 0.02, 0.25, chamfer=0.012, tone=tone * p.tone(0.08), mask=0.0, rough=0.8, step=0.3, rough_face=0.004)
        if sill: p.block(x0 - 0.18, x1 + 0.18, y0 - 0.16, y0, 0.12, 0.3, chamfer=0.015, tone=SILL, mask=0.0, rough=0.8, step=0.3)

    def leaf(self, x0, x1, y0, y1, top, tone, boards=3):
        w = (x1 - x0) / boards
        for k in range(boards): board(self.p, x0 + k * w + 0.006, x0 + (k + 1) * w - 0.006, y0, y1, top, 0.04, None, True, 0.7, 0.0, 0.75, tone * self.p.tone(0.10, 0.02))
        for y in (y0 + 0.15 * (y1 - y0), y0 + 0.82 * (y1 - y0)): board(self.p, x0, x1, y - 0.05, y + 0.05, top + 0.03, 0.03, None, False, 0.5, 0.0, 0.75, tone * 0.85)


@pattern("front_roman_upper", rows=32, columns=512, tiles_up=False)
def roman_upper(p, q):
    w = Wall(p)
    for i in range(16):
        c, kind = (i + 0.5) * BAY, [0, 1, 4, 2, 5, 0, 3, 1, 2, 0, 5, 1, 4, 3, 2, 0][i]
        if kind == 5: continue
        half, y0 = p.rng.uniform(0.34, 0.44), 0.95
        y1 = y0 + p.rng.uniform(1.05, 1.25)
        w.hole(c - half, c + half, y0, y1, arched=kind == 4)
        if kind != 4: w.frame(c - half, c + half, y0, y1, sill=True)
        else: p.block(c - half - 0.18, c + half + 0.18, y0 - 0.16, y0, 0.12, 0.3, chamfer=0.015, tone=SILL, mask=0.0, rough=0.8, step=0.3)
        if kind in (1, 2):
            tone = PAINTS[p.rng.integers(0, 3)]
            for s in (-1, 1): w.leaf(min(c + s * (half + 0.16), c + s * (half + 0.56)), max(c + s * (half + 0.16), c + s * (half + 0.56)), y0, y1, 0.07, tone)
        if kind == 0 and i % 3 == 0: w.leaf(c - half, c, y0, y1, -0.05, PAINTS[i % 3])
        if kind == 3:   # a balcony of beams and turned posts
            for x in np.linspace(c - 0.9, c + 0.9, 4): p.block(x - 0.06, x + 0.06, 0.62, 0.76, 0.55, 0.6, chamfer=0.01, tone=OAK * 0.9, mask=0.0, rough=0.8)
            board(p, c - 1.1, c + 1.1, 0.76, 0.88, 0.60, 0.5, None, False, 0.8, 0.0, 0.8, OAK)
            for x in np.linspace(c - 1.05, c + 1.05, 9): p.strand((x, 0.86, 0.55), (x, 1.5, 0.55), 0.035, 0.035, OAK * p.tone(0.1), 0.0, 0.8, 6)
            board(p, c - 1.12, c + 1.12, 1.48, 1.58, 0.60, 0.1, None, False, 0.8, 0.0, 0.8, OAK)
    w.build()
    p.block(-1, p.w + 1, 0.0, 0.17, 0.09, 0.2, chamfer=0.02, tone=(0.80, 0.80, 0.80), step=0.5, rough_face=0.004)


@pattern("front_roman_ground", rows=32, columns=512, tiles_up=False)
def roman_ground(p, q):
    w = Wall(p, 0.45)
    for i in range(16):
        c, kind = (i + 0.5) * BAY, [0, 1, 0, 2, 3, 0, 1, 2][i % 8]
        if kind == 0:   # a shop: wide opening, counter, goods, an awning of cloth
            w.hole(c - 0.95, c + 0.95, 0, 2.05)
            w.frame(c - 0.95, c + 0.95, 0, 2.05, 0.16)
            p.block(c - 0.95, c + 0.25, 0, 0.85, -0.10, 0.5, chamfer=0.02, tone=(0.9, 0.9, 0.9), step=0.2)
            for k in range(4): p.block(c - 0.85 + k * 0.28, c - 0.63 + k * 0.28, 0.85, 1.0 + p.rng.uniform(0, 0.15), -0.15, 0.2, chamfer=0.05, bulge=0.03, tone=p.rng.uniform((0.14, 0.06, 0.03), (0.42, 0.26, 0.10)), mask=0.0, rough=0.8)
            stripe = np.array(((0.34, 0.060, 0.035), (0.075, 0.13, 0.17), (0.50, 0.28, 0.07)))[i % 3]
            for k in range(8):
                x0 = c - 1.12 + k * 0.28
                xs = np.linspace(x0, x0 + 0.28, 4)
                p.curved(xs, 0.012 * np.sin((xs - c) * 9), 1.72 + 0.03 * (k % 2), 2.35, 0.75, 0.05, 0.02, stripe if k % 2 else np.array((0.55, 0.50, 0.40)), 0.0, 0.9, rows=4)
        elif kind == 1:
            w.hole(c - 0.72, c + 0.72, 0, 2.30, arched=True)
            n = 11
            for k in range(n):    # voussoirs
                a0, a1 = np.pi * k / n + 0.02, np.pi * (k + 1) / n - 0.02
                r0, r1 = 0.73, 0.98
                p.stone([(c + np.cos(a) * r, 1.58 + np.sin(a) * r) for a, r in ((a0, r0), (a0, r1), (a1, r1), (a1, r0))], 0.05, 0.3, chamfer=0.012, tone=SILL * p.tone(0.08), mask=0.0, rough=0.82, step=0.1)
            for s in (-1, 1):
                for y in np.arange(0, 1.5, 0.39): p.block(*sorted((c + s * 0.73, c + s * 0.98)), y + 0.006, y + 0.384, 0.05, 0.3, chamfer=0.012, tone=SILL * p.tone(0.08), mask=0.0, rough=0.82, step=0.1)
        elif kind == 2:
            w.hole(c - 0.44, c + 0.44, 0, 1.95)
            w.frame(c - 0.44, c + 0.44, 0, 1.95, 0.17, SILL, 0.06)
            w.leaf(c - 0.44, c, 0.02, 1.95, -0.12, PAINTS[i % 3], 2)
            w.leaf(c, c + 0.44, 0.02, 1.95, -0.12, PAINTS[i % 3], 2)
            p.block(c - 0.7, c + 0.7, 0, 0.14, 0.28, 0.3, chamfer=0.02, tone=SILL * 0.9, mask=0.0, rough=0.8, step=0.3)
        else:
            w.hole(c - 0.3, c + 0.3, 1.25, 1.95)
            w.frame(c - 0.3, c + 0.3, 1.25, 1.95, 0.1, sill=True)
            for x in (c - 0.12, c + 0.12): p.strand((x, 1.25, -0.08), (x, 1.95, -0.08), 0.02, 0.02, (0.06, 0.03, 0.02), 0.0, 0.7)
    w.build(dado=(0.86, (0.20, 0.066, 0.043)))


def mud(p, ground):
    w = Wall(p, 0.40)
    for i in range(16):
        c = (i + 0.5) * BAY + p.rng.uniform(-0.25, 0.25)
        if ground and i % 2 == 0:
            w.hole(c - 0.45, c + 0.45, 0, 1.85)
            w.frame(c - 0.45, c + 0.45, 0, 1.85, 0.10, OAK, 0.03)
            if i % 4: w.leaf(c - 0.45, c + 0.45, 0.02, 1.85, -0.15, PALE_OAK * 0.8, 4)
        elif ground or i % 4 != 3:
            half = p.rng.uniform(0.24, 0.34)
            w.hole(c - half, c + half, 1.1, 1.1 + p.rng.uniform(0.65, 0.9))
            p.block(c - half - 0.25, c + half + 0.25, 1.98, 2.10, 0.03, 0.2, chamfer=0.012, tone=OAK, mask=0.0, rough=0.8)
            if i % 3 == 0:
                for x in np.linspace(c - half, c + half, 5)[1:-1]: p.strand((x, 1.05, -0.05), (x, 2.0, -0.05), 0.025, 0.025, PALE_OAK, 0.0, 0.8)
    w.build()
    if not ground:
        for x in np.arange(0.4, p.w, 0.75):
            p.strand((x, 2.52, 0.35), (x, 2.521, -0.1), 0.07, 0.07, PALE_OAK * p.tone(0.15), 0.0, 0.85, 8)
            p.strand((x, 2.52, 0.35), (x, 2.5205, 0.352), 0.07, 0.001, PALE_OAK * 1.3, 0.0, 0.85, 8)


@pattern("front_mud_upper", rows=32, columns=512, tiles_up=False)
def mud_upper(p, q): mud(p, False)


@pattern("front_mud_ground", rows=32, columns=512, tiles_up=False)
def mud_ground(p, q): mud(p, True)

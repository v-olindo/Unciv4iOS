"""Surfaces without units. There is nothing to lay, so these are noise, as relief on a fine grid"""
import numpy as np

from . import pattern
from .timber import board


def grey(f): return np.repeat(np.asarray(f)[:, None], 3, 1)


@pattern("plaster", rows=32, columns=256)
def plaster(p, q):
    s = q["scale"]
    def height(x, y):
        crack = np.abs(p.noise(x, y, 1.1, 8, 3))
        return 0.007 * q["trowel"] * p.noise(x, y, 0.35 * s / 0.6, 3, 4) + 0.02 * p.noise(x, y, 2.2, 4, 2) - 0.012 * np.exp(-(crack / 0.012) ** 2) * (q["cracks"] > 0) * np.clip(p.noise(x, y, 2.5, 6, 1) + 2 * q["cracks"], 0, 1) + 0.006 * (p.noise(x, y, 1.0, 5, 3) > 1.1 - q["patches"])
    def color(x, y): return grey(1 + 0.05 * p.noise(x, y, 1.2, 9, 4) + 0.10 * q["patches"] * np.where(p.noise(x, y, 1.0, 5, 3) > 1.1 - q["patches"], 1, 0))
    p.bed(0, step=0.04, bumps=0, height=height, mask=1.0, rough=1.0, color=color)


@pattern("packed_earth")
def packed_earth(p, q):
    from .ground import pebbles
    z = lambda x, y: 0.03 * p.noise(x, y, q["scale"], 3, 4)
    p.bed(0, step=0.04, bumps=0, height=z, mask=1.0, rough=1.0, color=lambda x, y: grey(1 + 0.18 * p.noise(x, y, q["scale"] * 1.4, 5, 5)))
    pebbles(p, int(p.w * p.h * 14 * q["stones"]), 0.06, lambda n: p.rng.uniform(0, p.h, n), 1.0, z=z, tone=(1.3, 1.3, 1.3))


@pattern("asphalt", rows=32, columns=256)
def asphalt(p, q):
    def height(x, y):
        crack = np.abs(p.noise(x, y, 1.4, 8, 3))
        return 0.006 * p.noise(x, y, 0.08, 3, 2) - 0.02 * np.exp(-(crack / 0.014) ** 2) * (p.noise(x, y, 2.0, 6, 1) > 1 - 3 * q["cracks"])
    p.bed(0, step=0.035, bumps=0, height=height, mask=1.0, rough=1.0, color=lambda x, y: grey(1 + 0.14 * p.noise(x, y, 0.09, 3, 2) + 0.10 * p.noise(x, y, 2.0, 7, 3) - 0.3 * (p.noise(x, y, 2.5, 9, 1) > 1.25 - q["patches"])))


@pattern("concrete", rows=32, columns=256)
def concrete(p, q):
    n = max(1, round(p.w / q["panel"]))
    w = p.w / n
    def height(x, y):
        d = np.minimum(x % w, w - x % w)
        e = np.minimum(y % p.h, p.h - y % p.h)
        z = 0.003 * p.noise(x, y, 0.4, 3, 4) - 0.012 * np.exp(-(d / 0.02) ** 2) - 0.012 * np.exp(-(e / 0.02) ** 2)
        if q["board"] > 0: z = z + 0.004 * (np.floor(y / q["board"]) % 2)
        if q["tieHoles"]: z = z - 0.02 * (np.hypot((x % w) % 1.2 - 0.6, (y % 1.5) - 0.75) < 0.03)
        return z
    p.bed(0, step=0.03, bumps=0, height=height, mask=1.0, rough=1.0, color=lambda x, y: grey(1 + 0.06 * p.noise(x, y, 0.8, 5, 4) - 0.25 * q["stains"] * np.clip(p.noise(x, y, 0.35, 7, 2, cell_y=2.5), 0, 1)))


@pattern("marble_polished", rows=32, columns=256)
def marble(p, q):
    """Blocks jointed so finely that the veins show more than the joints"""
    def vein(x, y): return np.exp(-(np.abs(p.noise(x, y + 0.4 * x, 1.6 * q["scale"], 3, 4)) / 0.07) ** 2)
    p.bed(-0.003, bumps=0, color=(0.72, 0.70, 0.66), mask=1.0, rough=1.2)
    for row, i, x0, x1, y0, y1 in p.courses(0.75, 1.5, 0.05, gap=0.004):
        nx, ny = int((x1 - x0) / 0.06), int((y1 - y0) / 0.06)
        X, Y = (a.ravel() for a in np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)))
        k = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel()
        rim = (X < x0 + 1e-6) | (X > x1 - 1e-6) | (Y < y0 + 1e-6) | (Y > y1 - 1e-6)
        sx, sy = p.rng.uniform(0, 9, 2)
        p.add(np.column_stack([X, Y, np.where(rim, -0.004, 0.001 * p.noise(X, Y, 0.5, 5, 2) + p.rng.normal(0, 0.0015))]), np.stack([k, k + 1, k + nx + 1, k + nx], 1),
              grey(1 - 0.35 * q["veins"] * vein(X + sx, Y + sy) + 0.03 * p.noise(X, Y, 0.6, 6, 3)) * p.tone(0.025, 0.008))


@pattern("metal_plain", rows=16, columns=128)
def metal_plain(p, q):
    p.bed(0, step=0.05, bumps=0, height=lambda x, y: 0.02 * q["dents"] * p.noise(x, y, 0.4, 3, 3), mask=1.0, rough=lambda x, y: 1 + 0.25 * p.noise(x, y, 0.3, 4, 3), color=lambda x, y: grey(1 + 0.06 * p.noise(x, y, 0.5, 5, 4)))


@pattern("glass", rows=16, columns=128)
def glass(p, q):
    p.bed(0, step=0.05, bumps=0, height=lambda x, y: 0.004 * q["waviness"] * p.noise(x, y, 0.3, 3, 2), mask=1.0, rough=1.0, color=(1, 1, 1))
    for i in range(max(1, round(p.w / q["pane"]))):
        x = i * p.w / max(1, round(p.w / q["pane"]))
        board(p, x - 0.03, x + 0.03, 0, p.h, 0.03, 0.05, None, True, 0.2, 0.0, 0.6, p.second)


@pattern("textile", rows=16, columns=128)
def textile(p, q):
    p.bed(0, step=0.04, bumps=0, height=lambda x, y: 0.06 * q["fold"] * np.sin(x * 2 * np.pi * round(p.w / 1.2) / p.w + 0.8 * p.noise(x, y, 2, 3, 1)), mask=1.0, rough=1.0, color=lambda x, y: grey(1 + 0.05 * p.noise(x, y, 0.2, 5, 2)))

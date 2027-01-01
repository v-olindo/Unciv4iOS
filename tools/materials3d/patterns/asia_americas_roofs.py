"""Roofs of East Asia, the tropics and the Andes that roofs.py has not"""
import numpy as np

from . import pattern
from .roofs import rows_of


@pattern("thatch_coat", columns=256)
def thatch_coat(p, q):
    """Thatch as one thick coat, not as rows of separate bundles: stems laid close down the slope, their butts beaten or cut to one plane.
    `step` is how far the lower edge of each course stands out: next to nothing on clipped miscanthus, a hand's breadth on palm and mountain grass"""
    rows, e = rows_of(p, q["course"])
    ragged = q["raggedness"]
    def along(x, y): return y / e + 0.5 * ragged * p.noise(x, y, 1.1, 3, 2) + 0.42 * ragged * p.noise(x, y, 0.13, 4, 2, cell_y=1.0)
    def height(x, y):
        f = along(x, y) % 1.0
        fringe = np.clip(f / 0.22, 0, 1)                # the lower edge curls under, the rest thins out up the slope
        return q["step"] * fringe * (1 - 0.8 * f) + 0.010 * p.noise(x, y, 0.07, 5, 2, cell_y=0.7) + 0.03 * p.noise(x, y, 1.3, 6, 3)
    def color(x, y):
        f = along(x, y) % 1.0
        strand = 1 + 0.12 * p.noise(x, y, 0.05, 7, 2, cell_y=0.8) + 0.13 * p.noise(x, y, 0.8, 8, 4, cell_y=1.4)
        shade = 1 - 0.28 * np.exp(-(f / 0.16) ** 2) * min(1.0, q["step"] / 0.04)
        warm = 0.05 * p.noise(x, y, 0.5, 9, 3)
        return (strand * shade)[:, None] * np.column_stack([1 + warm, 1.0, 1 - warm])
    p.bed(0, step=0.022, bumps=0, height=height, mask=1.0, rough=1.0, color=color)
    # Stems that have come loose
    n = int(p.w * p.h * 45 * (0.3 + ragged))
    x, y, long, lean = p.rng.uniform(0, p.w, n), p.rng.uniform(0, p.h, n), p.rng.uniform(0.25, 0.6, n), p.rng.normal(0, 0.05, n)
    z = q["step"] * 0.6 + 0.02
    p.strand(np.column_stack([x, y, np.full(n, z + 0.012)]), np.column_stack([x + lean, y + long, np.full(n, z - 0.012)]), q["stem"], q["stem"] * 0.7, np.exp(p.rng.normal(0.05, 0.25, n))[:, None] * np.ones(3), sides=4)

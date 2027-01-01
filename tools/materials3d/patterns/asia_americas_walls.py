"""Inca masonry and woven walls"""
import numpy as np

from . import pattern


@pattern("inca_masonry")
def inca_masonry(p, q):
    """Blocks ground to fit, no mortar: joints too fine for a knife at the bottom of a valley, as each face swells like a cushion. Courses get lower
    towards the top of a wall, which a repeating patch cannot show; here they differ from row to row instead. `fitted` cuts some blocks around their neighbours"""
    p.bed(-0.09, bumps=0)
    rows = max(2, round(p.h / q["course"]))
    edges = np.concatenate([[0], np.cumsum(p.rng.uniform(0.82, 1.18, rows))])
    edges *= p.h / edges[-1]
    for r in range(rows):
        count = max(3, round(p.w / q["length"]))
        cuts = (np.arange(count) + 0.5 * (r % 2) + p.rng.uniform(-0.25, 0.25, count)) * p.w / count
        y0, y1 = edges[r], edges[r + 1]
        lean = p.rng.uniform(-0.07, 0.07, count) * q["fitted"]
        for i in range(count):
            a, b = cuts[i], cuts[i + 1] if i + 1 < count else cuts[0] + p.w
            la, lb = lean[i], lean[(i + 1) % count]
            g = q["joint"] / 2
            p.stone([(a - la + g, y0 + g), (b - lb - g, y0 + g), (b + lb - g, y1 - g), (a + la + g, y1 - g)], 0, 0.12, chamfer=0.045, bulge=q["bulge"], rough_face=0.007, cell=0.07, tone=p.tone(0.09, 0.02), step=0.04, grain=0.10)


@pattern("woven_mat", rows=32, columns=128)
def woven_mat(p, q):
    """Split bamboo or plaited leaf: flat strips, over two and under two, each row one strip further on. Battens hold the mats to the posts"""
    s = q["strip"]
    nx, ny = max(4, 4 * round(p.w / s / 4)), max(4, 4 * round(p.h / s / 4))
    a, b = p.w / nx, p.h / ny
    p.bed(-0.03, bumps=0, color=(0.045, 0.030, 0.018))
    for i in range(nx):
        for j in range(ny):
            up = (i + j) % 4 < 2
            tone = np.exp(0.14 * np.sin(i * 7.3 if up else j * 5.1)) * p.tone(0.07, 0.03)
            if up and (i + j) % 4 == 0:        # one piece over two crossings
                p.block(i * a + 0.05 * a, (i + 1) * a - 0.05 * a, j * b, (j + 2) * b, 0.0, 0.01, chamfer=0.004, bulge=0.012, tone=tone, step=0.05, grain=0.06)
            elif not up and (i + j) % 4 == 2:
                p.block(i * a, (i + 2) * a, j * b + 0.05 * b, (j + 1) * b - 0.05 * b, 0.0, 0.01, chamfer=0.004, bulge=0.012, tone=tone * 0.84, step=0.05, grain=0.06)
    n = max(1, round(p.w / q["batten"]))
    for k in range(n): p.strand((k * p.w / n, -0.05, 0.03), (k * p.w / n, p.h + 0.05, 0.03), 0.045, 0.045, p.second, 0.0, 0.8, 8)
    p.strand((0, p.h / 2, 0.03), (p.w, p.h / 2, 0.03), 0.03, 0.03, p.second * 1.15, 0.0, 0.8, 8)

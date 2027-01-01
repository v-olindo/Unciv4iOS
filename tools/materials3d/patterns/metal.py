"""Sheets and plates"""
import numpy as np

from . import pattern


@pattern("sheet_seamed", rows=32, columns=256)
def sheet_seamed(p, q):
    """Bays of lead, copper or zinc, folded into standing seams or dressed over rolls"""
    n = max(1, round(p.w / q["bay"]))
    w = p.w / n
    rows = max(1, round(p.h / q["length"]))
    for i in range(n):
        for r in range(rows):
            tone = p.tone(0.07, 0.01)
            y0, y1 = (r + 0.5 * (i % 2)) * p.h / rows, (r + 1 + 0.5 * (i % 2)) * p.h / rows
            p.surface(i * w, (i + 1) * w, y0, y1, 14, 16, lambda x, y: q["dents"] * 0.02 * p.noise(x, y, 0.5, 3, 3) + 0.01 * (1 - (y - y0) / (y1 - y0)) - 0.012 * (y < y0 + 1e-4),
                      lambda x, y: (1 + 0.06 * p.noise(x, y, 0.4, 8, 3, cell_y=1.5))[:, None] * tone)
        if q["roll"]: p.strand((i * w, -0.1, 0.005), (i * w, p.h + 0.1, 0.005), q["seam"], q["seam"], p.tone(0.05), sides=10)
        else: p.block(i * w - 0.008, i * w + 0.008, -0.1, p.h + 0.1, q["seam"] + 0.01, 0.06, chamfer=0.004, tone=p.tone(0.05), step=0.2)


@pattern("corrugated", rows=32, columns=128)
def corrugated(p, q):
    n = max(1, round(p.w / q["sheet"]))
    w = p.w / n
    waves = max(2, round(w / q["pitch"]))
    for i in range(n):
        tone = p.tone(0.08, 0.01)
        # It laps over the next one, and over the one below
        def rust(x, y): return p.noise(x, y, 0.7, 5, 4, cell_y=1.2) + 2.2 * q["rust"] - 1.0 > 0.2
        p.surface(i * w, (i + 1.02) * w, 0, p.h, waves * 8 + 1, 50, lambda x, y: q["depth"] / 2 * np.cos(2 * np.pi * (x - i * w) / w * waves) + 0.003 * p.noise(x, y, 0.6, 3, 2) + 0.004 * ((x - i * w) / w) + 0.006 * (1 - y / p.h),
                  lambda x, y: np.where(rust(x, y)[:, None], np.array((0.16, 0.055, 0.022)) * (1 + 0.3 * p.noise(x, y, 0.1, 6, 2))[:, None], tone),
                  lambda x, y: 1 - rust(x, y), lambda x, y: np.where(rust(x, y), 0.92, 1.0))


@pattern("riveted_plate", rows=32, columns=256)
def riveted_plate(p, q):
    for row, i, x0, x1, y0, y1 in p.courses(q["height"], q["width"]):
        top = 0.008 * ((row + i) % 2)
        p.block(x0, x1, y0, y1, top, 0.02, chamfer=0.002, tone=p.tone(0.05, 0.01), rough_face=0.002, cell=0.4, step=0.1)
        for x in np.arange(x0 + q["spacing"] / 2, x1, q["spacing"]):
            for y in (y0 + q["lap"] / 2, y1 - q["lap"] / 2): p.dome(x, y, top, q["rivet"] / 2)


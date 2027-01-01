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
            xs = np.linspace(0, w, 14)
            ys = np.linspace(y0, y1, 16)
            X, Y = (a.ravel() for a in np.meshgrid(xs, ys))
            z = q["dents"] * 0.02 * p.noise(X + i * w, Y, 0.5, 3, 3) + 0.01 * (1 - (Y - y0) / (y1 - y0))
            z = np.where(Y <= y0 + 1e-9, z - 0.012, z)
            k = (np.arange(15)[:, None] * 14 + np.arange(13)[None]).ravel()
            p.add(np.column_stack([X + i * w, Y, z]), np.stack([k, k + 1, k + 15, k + 14], 1), (1 + 0.06 * p.noise(X + i * w, Y, 0.4, 8, 3, cell_y=1.5))[:, None] * tone)
        if q["roll"]: p.strand((i * w, -0.1, 0.005), (i * w, p.h + 0.1, 0.005), q["seam"], q["seam"], p.tone(0.05), sides=10)
        else: p.block(i * w - 0.008, i * w + 0.008, -0.1, p.h + 0.1, q["seam"] + 0.01, 0.06, chamfer=0.004, tone=p.tone(0.05), step=0.2)


@pattern("corrugated", rows=32, columns=128)
def corrugated(p, q):
    n = max(1, round(p.w / q["sheet"]))
    w = p.w / n
    waves = max(2, round(w / q["pitch"]))
    for i in range(n):
        tone = p.tone(0.08, 0.01)
        xs = np.linspace(0, w * 1.02, waves * 8 + 1)
        ys = np.linspace(0, p.h, 50)
        X, Y = (a.ravel() for a in np.meshgrid(xs, ys))
        z = q["depth"] / 2 * np.cos(2 * np.pi * X / w * waves) + 0.003 * p.noise(X + i * w, Y, 0.6, 3, 2) + 0.004 * (X / w) + 0.006 * (1 - Y / p.h)
        rust = np.clip((p.noise(X + i * w, Y, 0.7, 5, 4, cell_y=1.2) + 2.2 * q["rust"] - 1.0) * 2.5, 0, 1)
        k = (np.arange(49)[:, None] * len(xs) + np.arange(len(xs) - 1)[None]).ravel()
        c = np.where(rust[:, None] > 0.5, np.array((0.16, 0.055, 0.022)) * (1 + 0.3 * p.noise(X + i * w, Y, 0.1, 6, 2))[:, None], tone)
        p.add(np.column_stack([X + i * w, Y, z]), np.stack([k, k + 1, k + len(xs) + 1, k + len(xs)], 1), c, 1 - (rust > 0.5), np.where(rust > 0.5, 0.92, 1.0))


@pattern("riveted_plate", rows=32, columns=256)
def riveted_plate(p, q):
    for row, i, x0, x1, y0, y1 in p.courses(q["height"], q["width"]):
        top = 0.008 * ((row + i) % 2)
        p.block(x0, x1, y0, y1, top, 0.02, chamfer=0.002, tone=p.tone(0.05, 0.01), rough_face=0.002, cell=0.4, step=0.1)
        for x in np.arange(x0 + q["spacing"] / 2, x1, q["spacing"]):
            for y in (y0 + q["lap"] / 2, y1 - q["lap"] / 2): dome(p, x, y, top, q["rivet"] / 2)


def dome(p, x, y, z, r, tone=(1, 1, 1), mask=1.0, rough=1.0):
    a = 2 * np.pi * np.arange(8) / 8
    v = [np.column_stack([x + np.cos(a) * r * k, y + np.sin(a) * r * k, np.full(8, z + r * h)]) for k, h in ((1, -0.1), (0.8, 0.45), (0.35, 0.7))]
    k = np.arange(8)
    f = [np.stack([j * 8 + k, j * 8 + (k + 1) % 8, (j + 1) * 8 + (k + 1) % 8, (j + 1) * 8 + k], 1) for j in range(2)] + [np.array([[16, 17, 18, 19], [16, 19, 20, 23], [20, 21, 22, 23]])]
    p.add(np.concatenate(v), np.concatenate(f), tone, mask, rough)

"""Wood"""
import numpy as np

from . import pattern


def board(p, x0, x1, y0, y1, top, thick, tone, upright=True, grain=0.5, mask=1.0, rough=1.0, color=None):
    """A board with the relief of its grain: a fine grid"""
    w, h = x1 - x0, y1 - y0
    nx, ny = max(4, int(w / (0.02 if upright else 0.08)) + 1), max(4, int(h / (0.08 if upright else 0.02)) + 1)
    X, Y = (a.ravel() for a in np.meshgrid(np.linspace(0, w, nx), np.linspace(0, h, ny)))
    seed = int(p.rng.integers(1 << 16))
    shift = p.rng.uniform(0, 3, 2)
    across, along = (X, Y) if upright else (Y, X)
    # Rings cut lengthways: lines that wander around a knot
    line = p.noise(X + shift[0] + x0, Y + shift[1] + y0, 0.05 if upright else 1.1, seed % 5 + 60, 3, cell_y=1.1 if upright else 0.05)
    edge = np.minimum(across, (w if upright else h) - across)
    z = top + grain * 0.004 * line - 0.006 * np.exp(-(edge / 0.01) ** 2)
    rim = (X < 1e-9) | (Y < 1e-9) | (X > w - 1e-9) | (Y > h - 1e-9)
    z = np.where(rim, top - thick, z)
    X = np.where(X < 1e-9, 0, X)
    i = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel()
    c = (1 + 0.22 * grain * line)[:, None] * np.asarray(tone if color is None else color, float)
    p.add(np.column_stack([X + x0, Y + y0, z]), np.stack([i, i + 1, i + nx + 1, i + nx], 1), c, mask, rough)


@pattern("planks", rows=32, columns=128)
def planks(p, q):
    p.bed(-0.03, bumps=0, color=(0.02, 0.015, 0.01))
    upright = q["direction"] == "vertical"
    length = p.w if upright else p.h
    n = max(1, round(length / q["width"]))
    w = length / n
    for i in range(n):
        g = q["gap"] / 2
        tone = p.tone(0.16, 0.04)
        top = p.rng.normal(0, 0.003)
        if upright: board(p, i * w + g, (i + 1) * w - g, -0.02, p.h + 0.02, top, q["thickness"], tone, True, q["grain"])
        else:
            joint = p.rng.uniform(0, p.w)
            board(p, joint + 0.004, joint + p.w - 0.004, i * w + g, (i + 1) * w - g, top + q["overlap"], q["thickness"], tone, False, q["grain"])
        if q["nails"] and upright:
            for y in np.arange(0.35, p.h, 1.4): p.block((i + 0.5) * w - 0.008, (i + 0.5) * w + 0.008, y - 0.008, y + 0.008, top + 0.004, 0.01, chamfer=0.003, tone=(0.06, 0.045, 0.035), mask=0.0, rough=0.7)


@pattern("logs", rows=32, columns=256)
def logs(p, q):
    n = max(1, round(p.h / q["diameter"]))
    d = p.h / n
    p.bed(-d * 0.22, bumps=0.01, rough=0.95)
    a = np.linspace(np.pi * 0.95, np.pi * 0.05, 11)
    for r in range(n):
        tone = p.tone(0.12, 0.04)
        xs = np.linspace(0, p.w, 200)
        v, c = [], []
        for t in a:
            radius = d * 0.5 - q["chinking"] / 2
            y = (r + 0.5) * d + np.cos(t) * radius
            z = np.sin(t) * radius * (1 - 0.35 * q["adzed"] * (np.sin(t) > 0.8)) + 0.006 * p.noise(xs, np.full(200, y), 0.9, r + 20, 3, cell_y=0.05) - d * 0.35
            v.append(np.column_stack([xs, np.full(200, y), z]))
            check = np.clip(np.abs(p.noise(xs, np.full(200, y), 1.4, r + 50, 1, cell_y=0.04)) * 8, 0, 1)
            c.append((0.75 + 0.25 * check) * (1 + 0.15 * p.noise(xs, np.full(200, y), 0.8, r + 30, 3, cell_y=0.04)))
        i = (np.arange(len(a) - 1)[:, None] * 200 + np.arange(199)[None]).ravel()
        p.add(np.concatenate(v), np.stack([i, i + 200, i + 201, i + 1], 1), np.concatenate(c)[:, None] * tone)


@pattern("wattle", rows=32, columns=128)
def wattle(p, q):
    """Withies woven in front of and behind upright stakes"""
    p.bed(-0.08, bumps=0.0, color=(0.03, 0.022, 0.015))
    n, r = max(2, 2 * round(p.w / q["stake"] / 2)), q["withy"] / 2
    s = p.w / n
    for i in range(n): p.strand((i * s, -0.05, -0.01), (i * s, p.h + 0.05, -0.01), q["stakeDiameter"] / 2, q["stakeDiameter"] / 2, p.tone(0.1) * 0.8, sides=8)
    rows = max(2, round(p.h / (q["withy"] * 1.15)))
    xs = np.linspace(0, p.w, n * 8 + 1)
    for k in range(rows):
        y = (k + 0.5) * p.h / rows
        z = np.cos(np.pi * (xs / s + k)) * (q["stakeDiameter"] / 2 + r)
        points = np.column_stack([xs, y + 0.15 * r * np.sin(xs * 5 + k), z])
        p.strand(points[:-1], points[1:], r, r, p.tone(0.16, 0.05), sides=6)
    if q["daub"] > 0:
        level = np.interp(q["daub"], [0, 1], [0.9, -1.4])
        p.bed(0.03, step=0.03, bumps=0, height=lambda x, y: np.clip((p.noise(x, y, 1.0, 9, 3) - level) * 0.3, -0.12, 0.02) + 0.006 * p.noise(x, y, 0.25, 11, 3), color=None, mask=0.0)


@pattern("timber_frame", rows=32, columns=256, tiles_up=False)
def timber_frame(p, q):
    """Posts, rails and braces that stand a little proud of the panels. The wood is the second colour, the panels are the material"""
    p.bed(0, step=0.04, bumps=0.006, cell=0.5, mask=1.0, rough=1.0, color=lambda x, y: np.repeat((1 + 0.07 * p.noise(x, y, 0.8, 5, 4))[:, None], 3, 1))
    n = max(1, round(p.w / q["post"]))
    s, w = p.w / n, q["width"]
    wood = lambda: p.second * p.tone(0.12, 0.03)
    for i in range(n): board(p, i * s - w / 2, i * s + w / 2, 0, p.h, q["proud"] + 0.004, 0.08, None, True, 0.8, 0.0, 0.8, wood())
    for y in (w / 2, p.h * 0.5, p.h - w / 2): board(p, 0, p.w, y - w / 2, y + w / 2, q["proud"], 0.08, None, False, 0.8, 0.0, 0.8, wood())
    for i in range(0, n, 3):
        a, b = np.array([i * s + w / 2, w]), np.array([(i + 1) * s - w / 2, p.h * 0.5 - w / 2])
        along = (b - a) / np.linalg.norm(b - a)
        side = np.array([-along[1], along[0]]) * w * 0.42
        p.stone([a - side, b - side, b + side, a + side], q["proud"] * 0.8, 0.06, chamfer=0.006, tone=wood(), mask=0.0, rough=0.8, rough_face=0.003)

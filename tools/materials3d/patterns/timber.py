"""Wood"""
import numpy as np

from . import pattern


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
        if upright: p.board(i * w + g, (i + 1) * w - g, -0.02, p.h + 0.02, top, q["thickness"], tone, True, q["grain"])
        else:
            joint = p.rng.uniform(0, p.w)
            p.board(joint + 0.004, joint + p.w - 0.004, i * w + g, (i + 1) * w - g, top + q["overlap"], q["thickness"], tone, False, q["grain"])
        if q["nails"] and upright:
            for y in np.arange(0.35, p.h, 1.4): p.block((i + 0.5) * w - 0.008, (i + 0.5) * w + 0.008, y - 0.008, y + 0.008, top + 0.004, 0.01, chamfer=0.003, tone=(0.06, 0.045, 0.035), mask=0.0, rough=0.7)


@pattern("logs", rows=32, columns=256)
def logs(p, q):
    n = max(1, round(p.h / q["diameter"]))
    d = p.h / n
    p.bed(-d * 0.22, bumps=0.01, rough=0.95)
    for r in range(n): p.log(-0.5, p.w + 0.5, (r + 0.5) * d, -d * 0.35, d * 0.5 - q["chinking"] / 2, p.tone(0.12, 0.04), q["adzed"])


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
    for i in range(n): p.board(i * s - w / 2, i * s + w / 2, 0, p.h, q["proud"] + 0.004, 0.08, None, True, 0.8, 0.0, 0.8, wood())
    for y in (w / 2, p.h * 0.5, p.h - w / 2): p.board(0, p.w, y - w / 2, y + w / 2, q["proud"], 0.08, None, False, 0.8, 0.0, 0.8, wood())
    for i in range(0, n, 3):
        a, b = np.array([i * s + w / 2, w]), np.array([(i + 1) * s - w / 2, p.h * 0.5 - w / 2])
        along = (b - a) / np.linalg.norm(b - a)
        side = np.array([-along[1], along[0]]) * w * 0.42
        p.stone([a - side, b - side, b + side, a + side], q["proud"] * 0.8, 0.06, chamfer=0.006, tone=wood(), mask=0.0, rough=0.8, rough_face=0.003)

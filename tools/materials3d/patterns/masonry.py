"""Stone and brick"""
import numpy as np

from . import pattern


@pattern("ashlar")
def ashlar(p, q):
    p.bed(-q["jointDepth"], bumps=0.003)
    loose = min(1.0, q["jointDepth"] / 0.03)      # fine joints: blocks in one plane
    for row, i, x0, x1, y0, y1 in p.courses(q["course"], q["length"], q["lengthJitter"], q["courseJitter"], gap=q["joint"]):
        margin = q["margin"]
        def face(x, y):     # a drafted margin: the middle stands proud
            d = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y))
            return np.clip((d - margin) / 0.02, 0, 1) * 0.03
        # Strokes of the chisel run slantwise
        p.block(x0, x1, y0, y1, p.rng.normal(0, 0.006) * loose, q["jointDepth"] + 0.05, chamfer=q["chamfer"], rough_face=0.014 * q["tooling"] * max(0.4, loose), cell=0.09, chips=0.5 * q["tooling"],
                tilt=p.rng.normal(0, 0.008, 2) * loose, tone=p.tone(0.09, 0.012), groove=face if margin > 0 else None, grain=0.10)


@pattern("rubble")
def rubble(p, q):
    """Field stones, more or less in courses"""
    p.bed(-q["jointDepth"], bumps=0.008)
    for cell in p.cells(q["size"], 0.9 * q["sizeJitter"], q["joint"], squash=1 - 0.45 * q["courses"]):
        p.stone(cell, p.rng.normal(0, 0.012), q["jointDepth"] + 0.06, chamfer=0.02 + 0.05 * q["roundness"] * q["size"] / 0.28, bulge=0.06 * q["roundness"] * q["size"] / 0.28,
                rough_face=0.012, cell=0.10, tilt=p.rng.normal(0, 0.06, 2), tone=p.tone(0.20, 0.05), step=0.03, chips=0.3)


@pattern("polygonal")
def polygonal(p, q):
    """Fitted without mortar: the faces swell, the joints are hair lines in deep valleys"""
    p.bed(-0.10, bumps=0.0)
    for cell in p.cells(q["size"], 1.2 * q["sizeJitter"], q["joint"], squash=0.72, relax=1):
        p.stone(cell, 0, 0.12, chamfer=0.05, bulge=q["bulge"], rough_face=0.006, tone=p.tone(0.09, 0.02), step=0.05, grain=0.08)


@pattern("brick", columns=128)
def brick(p, q):
    """Headers and stretchers as the bond has them"""
    p.bed(-q["jointDepth"], bumps=0.001, step=0.015)
    long, head, j = q["length"] + q["joint"], (q["length"] - q["joint"]) / 2 + q["joint"], q["joint"]
    rows = max(2, 2 * round(p.h / (q["height"] + j) / 2))
    bond = q["bond"]
    for row in range(rows):
        kinds = {"flemish": [long, head], "english": [long] if row % 2 == 0 else [head], "running": [long], "header": [head], "stack": [long]}[bond]
        times = max(1, round(p.w / sum(kinds)))
        fit = p.w / (times * sum(kinds))
        shift = {"flemish": (long + head) / 2 * (row % 2), "english": head / 2 * (row % 2), "running": long / 2 * (row % 2), "header": head / 2 * (row % 2), "stack": 0}[bond]
        x = shift * fit
        y0, y1 = p.h * row / rows + j / 2, p.h * (row + 1) / rows - j / 2
        for i in range(times * len(kinds)):
            w = kinds[i % len(kinds)] * fit
            burnt = 0.72 if len(kinds) > 1 and i % 2 and p.rng.random() < 0.3 else 1.0       # ends that were nearest to the fire
            p.block(x + j / 2, x + w - j / 2, y0, y1, p.rng.normal(0, 0.0015 * (1 + q["warp"])), 0.02, chamfer=0.003, rough_face=0.0015, cell=0.03, chips=q["chipping"],
                    tilt=p.rng.normal(0, 0.02 * q["warp"], 2), tone=p.tone(0.13, 0.045) * burnt, step=0.03, grain=0.08)
            x += w


@pattern("mudbrick", rows=32)
def mudbrick(p, q):
    """Bricks dried in the sun, under a coat of mud that has come off in places"""
    p.bed(-q["jointDepth"], bumps=0.004)
    for row, i, x0, x1, y0, y1 in p.courses(q["height"] + q["joint"], q["length"] + q["joint"], 0.05, gap=q["joint"]):
        p.block(x0, x1, y0, y1, p.rng.normal(0, 0.004), 0.05, chamfer=0.02, rough_face=0.008, cell=0.08, chips=0.8, tilt=p.rng.normal(0, 0.03, 2), tone=p.tone(0.10, 0.03) * 0.92, step=0.05)
    if q["coat"] > 0:
        level = np.interp(q["coat"], [0, 1], [0.9, -1.2])
        def height(x, y): return np.clip((p.noise(x, y, 1.3, 9, 3) - level) * 0.25, -0.05, 0.022) + 0.006 * p.noise(x, y, 0.35, 11, 3)
        straw = lambda x, y: 1 + 0.10 * p.noise(x, y, 0.5, 12, 4) + q["straw"] * 0.10 * p.noise(x, y, 0.10, 13, 1, cell_y=0.03)
        p.bed(0.002, step=0.03, bumps=0.0, height=height, mask=1.0, rough=1.0, color=lambda x, y: np.repeat((1.05 * straw(x, y))[:, None], 3, 1))


@pattern("rammed_earth")
def rammed_earth(p, q):
    lifts = max(1, round(p.h / q["lift"]))
    forms = max(1, round(p.h / q["formHeight"]))
    lift, form = p.h / lifts, p.h / forms
    tones = p.rng.normal(0, 0.09, lifts)
    def height(x, y):
        d = np.abs((y / lift) % 1 - 0.5) * 2
        e = np.minimum((y / form) % 1, 1 - (y / form) % 1) * form
        row = np.floor(y / form).astype(int)
        length = p.w / max(1, round(p.w / q["formLength"]))
        g = (x / length + 0.5 * (row % 2)) % 1
        g = np.minimum(g, 1 - g) * length
        holes = 0
        if q["putlogs"]: holes = np.where(np.hypot((x + 0.6) % 1.2 - 0.6, e) < 0.055, -0.08, 0)
        return -0.012 * d ** 6 - 0.018 * np.exp(-(e / 0.02) ** 2) - 0.012 * np.exp(-(g / 0.015) ** 2) + 0.008 * p.noise(x, y, 0.2, 3, 4) + holes
    def color(x, y):
        k = np.floor((y / lift) % lifts).astype(int)
        return np.repeat((1 + tones[k] + 0.12 * p.noise(x, y, 0.15, 5, 4))[:, None], 3, 1)
    p.bed(0, step=0.025, bumps=0, height=height, mask=1.0, rough=1.0, color=color)


@pattern("glazed_tile_wall", rows=32, columns=128)
def glazed_tile_wall(p, q):
    p.bed(-0.003, bumps=0.0005, step=0.02)
    motif = q["motif"]
    for row, i, x0, x1, y0, y1 in p.courses(q["height"], q["width"], shift=0, gap=q["joint"]):
        tone = p.tone(0.07, 0.02)
        mask, color = 1.0, tone
        if motif == "checker" and (row + i) % 2: mask, color = 0.0, (0.66, 0.62, 0.52)
        if motif == "star" and (row % 4 == 0 or i % 4 == 0): mask, color = 0.0, (0.66, 0.62, 0.52)
        p.block(x0, x1, y0, y1, p.rng.normal(0, 0.0008), 0.01, chamfer=0.003, bulge=q["relief"], tilt=p.rng.normal(0, 0.012, 2), tone=color, mask=mask, rough=1.0 if mask else 0.15, step=0.04, grain=0.04)

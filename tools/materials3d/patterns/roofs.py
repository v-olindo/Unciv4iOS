"""What lies on roofs, each piece on the one below it, from the eaves at y = 0 upwards"""
import numpy as np

from . import pattern


def rows_of(p, exposure):
    n = max(1, round(p.h / exposure))
    return n, p.h / n


def columns_of(p, width):
    n = max(1, round(p.w / width))
    return n, p.w / n


def half_round(width, rise, n=9):
    a = np.linspace(np.pi, 0, n)
    return np.cos(a) * width / 2, np.sin(a) * rise


@pattern("tile_imbrex_tegula")
def imbrex_tegula(p, q):
    """Flat tegulae with raised flanges side by side, the joint covered by half-round imbrices"""
    rows, e = rows_of(p, q["exposure"])
    cols, w = columns_of(p, q["width"])
    lap, t, fl = 0.07, 0.025, q["flange"]
    p.bed(-0.05, bumps=0)
    b = w / 2 - 0.006
    for r in range(rows):
        for c in range(cols):
            x = (c + 0.5) * w + p.rng.normal(0, 0.006) * q["slip"]
            y = r * e + p.rng.normal(0, 0.03) * q["slip"]
            tone = p.tone(0.24, 0.06)
            p.curved(np.array([x - b, x - b + .002, x - b + .025, x - b + .032, x + b - .032, x + b - .025, x + b - .002, x + b]), np.array([0, fl, fl, 0, 0, fl, fl, 0]), y, y + e + lap, t + 0.006, 0, t,
                     tone * 0.96, turn=p.rng.normal(0, 0.012) * q["slip"], seed=r * 31 + c)
            x = c * w + p.rng.normal(0, 0.010) * q["slip"]
            y = r * e + 0.02 + p.rng.normal(0, 0.035) * q["slip"]
            xs, zs = half_round(q["imbrex"], q["imbrex"] * 0.52)
            p.curved(x + xs, zs, y, y + e + lap, fl + 0.012, fl - 0.02, 0.02, p.tone(0.24, 0.06) * 1.05, turn=p.rng.normal(0, 0.02) * q["slip"], seed=r * 37 + c + 7)


@pattern("tile_mission", columns=128)
def mission(p, q):
    """Half-round tiles alternately hollow side up and down"""
    rows, e = rows_of(p, q["exposure"])
    cols, w = columns_of(p, q["width"])
    p.bed(-0.06, bumps=0)
    for r in range(rows):
        for c in range(cols):
            jog = lambda s: p.rng.normal(0, s) * q["slip"]
            xs, zs = half_round(w * 0.78, q["rise"] * 0.8)
            p.curved((c + 0.5) * w + xs + jog(0.006), -zs, r * e + jog(0.03), r * e + e + 0.06, 0.012, 0, 0.014, p.tone(0.16, 0.05) * 0.82, seed=r * 31 + c)
            xs, zs = half_round(w * 0.70, q["rise"])
            p.curved(c * w + xs + jog(0.008), zs, r * e + jog(0.04), r * e + e + 0.06, 0.018, 0.0, 0.016, p.tone(0.19, 0.06) * 1.04, turn=jog(0.03), seed=r * 37 + c + 5)


@pattern("tile_pantile", columns=128)
def pantile(p, q):
    rows, e = rows_of(p, q["exposure"])
    cols, w = columns_of(p, q["width"])
    t = np.linspace(0, 1, 13)
    p.bed(-0.06, bumps=0)
    for r in range(rows):
        for c in range(cols):
            zs = q["rise"] * np.where(t < 0.62, -0.5 * np.sin(np.pi * t / 0.62), np.sin(np.pi * (t - 0.62) / 0.38))
            p.curved((c + t * 1.06) * w, zs, r * e + p.rng.normal(0, 0.012) * q["slip"], r * e + e + 0.07, 0.020, 0, 0.014, p.tone(0.12, 0.04), turn=p.rng.normal(0, 0.01) * q["slip"], seed=r * 31 + c)


@pattern("tile_tube_pan")
def tube_pan(p, q):
    """East Asian: wide pans, their joints under straight rows of tubes"""
    rows, e = rows_of(p, q["exposure"])
    cols, w = columns_of(p, q["width"])
    p.bed(-0.05, bumps=0)
    t = np.linspace(-1, 1, 7)
    for r in range(rows):
        for c in range(cols):
            for half in range(2):       # pans lie twice as close as tubes
                p.curved((c + 0.5) * w + t * w * 0.48, 0.02 * (t ** 2), (r + half / 2) * e, (r + half / 2) * e + e * 0.5 + 0.05, 0.014, 0, 0.012, p.tone(0.08, 0.02) * 0.90, seed=r * 31 + c + half, rows=3)
            xs, zs = half_round(q["tube"], q["rise"])
            p.curved(c * w + xs, zs, r * e + p.rng.normal(0, 0.01) * q["slip"], r * e + e + 0.02, 0.024, 0.014, 0.010, p.tone(0.08, 0.02) * 1.05, seed=r * 37 + c)


def flat_pieces(p, q, lift, curl=0.0, butt="square", spread=0.14, hue=0.03, jitter=0.0):
    rows, e = rows_of(p, q["exposure"])
    cols, w = columns_of(p, q["width"])
    t = q["thickness"]
    p.bed(-0.05, bumps=0)
    for r in range(rows):
        cuts = (np.arange(cols) + 0.5 * (r % 2)) * w + p.rng.uniform(-0.5, 0.5, cols) * w * jitter
        for c in range(cols):
            x0, x1 = cuts[c] + 0.002, (cuts[c + 1] if c + 1 < cols else cuts[0] + p.w) - 0.002
            n = 7
            u = np.linspace(-1, 1, n)
            xs = (x0 + x1) / 2 + u * (x1 - x0) / 2
            bend = curl * p.rng.normal(0.3, 0.6) * (u ** 2) * 0.012
            y = r * e + p.rng.normal(0, 0.015) * q.get("slip", 0.4)
            p.curved(xs, bend, y, y + 2.1 * e, lift * t, 0, t, p.tone(spread, hue), turn=p.rng.normal(0, 0.012) * q.get("slip", 0.3), rows=4, seed=r * 31 + c, grain=0.12)


@pattern("shingles", columns=128)
def shingles(p, q): flat_pieces(p, q, 2.4, q["curl"], q["butt"], 0.20, 0.05, q["widthJitter"])


@pattern("slates", columns=128)
def slates(p, q): flat_pieces(p, q, 2.6, 0, q["butt"], 0.12, 0.03, q["widthJitter"])


@pattern("tile_plain", columns=128)
def plain(p, q): flat_pieces(p, q, 2.4, 0.35, q["butt"], 0.14, 0.05, 0.0)


@pattern("stone_slabs")
def slabs(p, q): flat_pieces(p, q, 2.2, 0, "ragged", 0.14, 0.03, q["widthJitter"])


@pattern("thatch", columns=128)
def thatch(p, q):
    """Bundles in courses, each over the heads of the one below: stalks in their thousands, butts cut at the lower edge"""
    rows, e = rows_of(p, q["course"])
    cols, w = columns_of(p, q["bundle"])
    p.bed(-0.10, bumps=0, color=(0.05, 0.035, 0.02))
    each = 26
    for r in range(rows):
        for c in range(cols):
            x = (c + 0.5 * (r % 2)) * w + p.rng.normal(0, 0.1) * w
            tone = p.tone(0.13, 0.04)
            drop = p.rng.normal(0, 0.05) * q["raggedness"]
            u = p.rng.uniform(-0.62, 0.62, each)
            depth = np.sqrt(np.clip(1 - (u / 0.66) ** 2, 0, 1)) * q["thickness"]
            lift = depth * p.rng.uniform(0.55, 1.0, each)
            y0 = r * e + drop + p.rng.normal(0, 0.03, each) * q["raggedness"] * 2
            a = np.column_stack([x + u * w, y0, lift + 0.055])
            b = np.column_stack([x + u * w * 0.8 + p.rng.normal(0, 0.03, each), y0 + e * 1.7, lift * 0.4 - 0.03])
            stalk = np.exp(p.rng.normal(0, 0.22, each))[:, None] * tone
            p.strand(a, b, q["stalk"] * 1.5, q["stalk"], stalk, sides=4)


@pattern("tile_roof_flat_earth", rows=48)
def flat_earth(p, q):
    """Beaten earth, rolled after each rain"""
    s = q["scale"]
    def height(x, y):
        crack = np.abs(p.noise(x, y, 0.5 * s, 8, 2))
        return 0.02 * p.noise(x, y, s, 3, 4) - 0.02 * q["cracks"] * np.exp(-(crack / 0.03) ** 2)
    p.bed(0, step=0.03, bumps=0, height=height, mask=1.0, rough=1.0, color=lambda x, y: np.repeat((1 + 0.14 * p.noise(x, y, s * 1.5, 5, 5))[:, None], 3, 1))

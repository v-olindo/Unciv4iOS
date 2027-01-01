"""Streets, roads and rails"""
import numpy as np

from . import pattern
from .timber import board

GRASS = np.array((0.085, 0.115, 0.030))


@pattern("cobbles", columns=128)
def cobbles(p, q):
    p.bed(-q["bedding"], bumps=0.005, step=0.02)
    for cell in p.cells(q["size"], 0.8 * q["sizeJitter"], q["joint"]):
        p.stone(cell, p.rng.normal(0, 0.005), q["bedding"] + 0.03, chamfer=0.012 + 0.02 * q["roundness"], bulge=0.022 * q["roundness"], rough_face=0.003, cell=0.05, tilt=p.rng.normal(0, 0.05, 2),
                tone=p.tone(0.20, 0.04), step=0.025)


@pattern("setts", columns=128)
def setts(p, q):
    p.bed(-0.02, bumps=0.003, step=0.02)
    for row, i, x0, x1, y0, y1 in p.courses(q["width"] + q["joint"], q["length"] + q["joint"], 0.12, 0.05, gap=q["joint"]):
        p.block(x0, x1, y0, y1, p.rng.normal(0, 0.004), 0.05, chamfer=0.006 + 0.012 * q["wear"], bulge=q["crown"], rough_face=0.003, tilt=p.rng.normal(0, 0.04, 2), tone=p.tone(0.15, 0.03), step=0.03, chips=0.3)


@pattern("flagstones")
def flagstones(p, q):
    """Slabs worn hollow where feet and wheels go"""
    p.bed(-0.03, bumps=0.006)
    worn = lambda x, y: -0.012 * q["wear"] * (1 + p.noise(x, y, 1.6, 21, 2))
    more = dict(chamfer=0.010 + 0.03 * q["wear"], rough_face=0.006, cell=0.16, chips=0.4, groove=worn, grain=0.10)
    if q["polygonal"]:
        for cell in p.cells(q["size"], 1.3 * q["sizeJitter"] + 0.3, q["joint"], relax=1):
            p.stone(cell, p.rng.normal(0, 0.006), 0.08, bulge=0.018 * q["wear"], tilt=p.rng.normal(0, 0.022, 2), tone=p.tone(0.16, 0.035), **more)
    else:
        for row, i, x0, x1, y0, y1 in p.courses(q["size"] * 0.8, q["size"] * 1.1, q["sizeJitter"] * 0.8, q["sizeJitter"] * 0.3, gap=q["joint"]):
            p.block(x0, x1, y0, y1, p.rng.normal(0, 0.005), 0.08, tilt=p.rng.normal(0, 0.012, 2), tone=p.tone(0.11, 0.03), **more)


@pattern("brick_paving", columns=128)
def brick_paving(p, q):
    p.bed(-0.012, bumps=0.002, step=0.02)
    j = q["joint"]
    more = lambda: dict(chamfer=0.004 + 0.006 * q["wear"], rough_face=0.002, tilt=p.rng.normal(0, 0.03, 2), tone=p.tone(0.14, 0.05), step=0.03, chips=0.4)
    if q["laying"] != "herringbone":
        for row, i, x0, x1, y0, y1 in p.courses(q["width"] + j, q["length"] + j, gap=j): p.block(x0, x1, y0, y1, p.rng.normal(0, 0.002), 0.03, **more())
        return
    # On a grid of half bricks, stepping by one each row: length 2, width 1
    nx, ny = max(1, round(p.w / (2 * (q["length"] + j)))) * 4, max(1, round(p.h / (2 * (q["length"] + j)))) * 4
    a, b = p.w / nx, p.h / ny
    for y in range(ny):
        for x in range(nx):
            k = (x + y) % 4
            if k == 0: p.block(x * a + j / 2, (x + 2) * a - j / 2, y * b + j / 2, (y + 1) * b - j / 2, p.rng.normal(0, 0.002), 0.03, **more())
            elif k == 2: p.block(x * a + j / 2, (x + 1) * a - j / 2, y * b + j / 2, (y + 2) * b - j / 2, p.rng.normal(0, 0.002), 0.03, **more())


@pattern("gravel", columns=128)
def gravel(p, q):
    p.bed(-0.015, bumps=0.006, step=0.03)
    pebbles(p, int(p.w * p.h / (q["size"] * 1.6) ** 2 * q["packing"]), q["size"], lambda n: p.rng.uniform(0, p.h, n), q["sizeJitter"])


def pebbles(p, count, size, place, jitter=0.5, tone=None, z=None, mask=1.0, rough=1.0, spread=0.25):
    """Broken stones, each a lump with six sides"""
    count = min(count, 9000)
    k = 6
    angle = 2 * np.pi * (np.arange(k) / k)[None] + p.rng.uniform(0, 6, (count, 1)) + p.rng.normal(0, 0.18, (count, k))
    r = size / 2 * np.exp(p.rng.normal(0, 0.35 * jitter, (count, 1))) * p.rng.uniform(0.75, 1.15, (count, k))
    x, y = p.rng.uniform(0, p.w, count), place(count)
    ground = np.zeros(count) if z is None else z(x, y)
    lean = p.rng.normal(0, 0.35, (count, 2))
    v = []
    for scale, height in ((1.0, -0.25), (0.92, 0.18), (0.50, 0.42)):
        dx, dy = np.cos(angle) * r * scale, np.sin(angle) * r * scale
        v.append(np.stack([x[:, None] + dx, y[:, None] + dy, ground[:, None] + size * height + dx * lean[:, :1] + dy * lean[:, 1:]], 2))
    v = np.concatenate(v, 1).reshape(-1, 3)
    i = np.arange(k)
    one = np.concatenate([np.stack([j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i], 1) for j in range(2)] + [np.array([[2 * k, 2 * k + 1, 2 * k + 2, 2 * k + 3], [2 * k, 2 * k + 3, 2 * k + 4, 2 * k + 5]])])
    f = (one[None] + (np.arange(count) * 3 * k)[:, None, None]).reshape(-1, 4)
    tones = np.exp(p.rng.normal(0, spread, count))[:, None] * (np.ones(3) if tone is None else tone(x, y) if callable(tone) else np.asarray(tone))
    p.add(v, f, np.repeat(tones, 3 * k, 0), mask, rough)


@pattern("dirt_road", columns=256, span=4.3, tiles_up=False)
def dirt_road(p, q):
    """Two ruts lengthways, the crown between them, stones pressed in, grass from the verges"""
    mid, half = p.h / 2, q["ruts"] / 2
    wander = lambda x: 0.16 * p.noise(x, np.zeros_like(x), 5.0, 31, 3)
    # Broad and shallow, as each cart goes a little beside the last, and not everywhere equally worn
    def rut(x, y): return sum(np.exp(-((y - mid - s * half - wander(x + 3 * s)) / (0.30 + 0.07 * p.noise(x, y, 2.5, 33, 1))) ** 2) for s in (-1, 1)) * np.clip(0.75 + 0.45 * p.noise(x, y, 1.8, 34, 2), 0.25, 1)
    def shape(x, y): return -q["rutDepth"] * 1.4 * rut(x, y) + 0.030 * p.noise(x, y, 0.5, 3, 4) + 0.012 * p.noise(x, y, 0.16, 4, 2)
    def verge(x, y): return np.clip((np.abs(y - mid) / mid + 0.22 * p.noise(x, y, 0.7, 7, 4) - 1.02 + 0.30 * q["verge"]) * 5, 0, 1)
    def middle(x, y): return np.clip((p.noise(x, y, 0.9, 9, 4) - 0.35) * 3, 0, 0.7) * np.exp(-((y - mid) / 0.25) ** 2) * q["verge"]
    def color(x, y):
        g = np.clip(verge(x, y) + middle(x, y), 0, 1)[:, None]
        soil = (1.08 - 0.26 * np.clip(rut(x, y), 0, 1) + 0.16 * p.noise(x, y, 0.35, 12, 4))[:, None]
        # Where it is overgrown the colour is grass, elsewhere the material
        return np.where(g > 0.5, GRASS * (1 + 0.4 * p.noise(x, y, 0.08, 13, 2))[:, None], soil)
    p.bed(0, step=0.03, bumps=0, height=shape, color=color, mask=lambda x, y: 1.0 * (verge(x, y) + middle(x, y) <= 0.5), rough=lambda x, y: np.where(verge(x, y) + middle(x, y) > 0.5, 0.95, 1.0 - 0.12 * np.clip(rut(x, y), 0, 1)))
    pebbles(p, int(p.w * 60 * q["stones"]), 0.055, lambda n: p.rng.uniform(0.3, p.h - 0.3, n), 1.0, z=shape, spread=0.22, tone=(1.25, 1.25, 1.25))


@pattern("rail_track", columns=128, span=3.9, tiles_up=False)
def rail_track(p, q):
    """Ballast, sleepers, and two rails bright only where the wheels run. The bright steel is the material, the ballast its second colour"""
    mid = p.h / 2
    bank = lambda x, y: -0.16 * np.clip(np.abs(y - mid) / mid * 2.6 - 1.5, 0, 1) ** 1.3
    # Dust of brakes and rust darkens the stones between the rails to half, and a little way beside them
    dust = np.array((0.135, 0.112, 0.092)) / 0.28
    def fouled(x, y):
        share = q["dust"] * np.clip(1.5 - np.abs(y - mid) / (q["gauge"] * 0.62) + 0.25 * p.noise(x, y, 1.2, 41, 2), 0, 1)
        return (p.second * (1 + (dust - 1) * share[:, None]))
    p.bed(-0.02, step=0.04, bumps=0.01, cell=0.10, height=bank, rough=0.95, color=lambda x, y: fouled(x, y) * 0.7)
    n = max(1, round(p.w / q["sleeperSpacing"]))
    s = p.w / n
    pebbles(p, int(p.w * p.h / 0.06 ** 2 * 0.9), 0.062, lambda k: p.rng.uniform(0, p.h, k), 0.8, tone=fouled, z=lambda x, y: bank(x, y) + 0.01, mask=0.0, rough=0.9, spread=0.30)
    wood = np.array((0.062, 0.052, 0.044)) if q["sleeper"] == "timber" else np.array((0.36, 0.35, 0.33))
    for i in range(n):
        x = (i + 0.5) * s + p.rng.normal(0, 0.01)
        board(p, x - q["sleeperWidth"] / 2, x + q["sleeperWidth"] / 2, mid - q["sleeperLength"] / 2 + p.rng.normal(0, 0.02), mid + q["sleeperLength"] / 2, 0.07, 0.15, None, True, 1.0, 0.0, 0.85, wood * p.tone(0.22 if q["sleeper"] == "timber" else 0.09, 0.04 if q["sleeper"] == "timber" else 0.01))
    rust = np.array((0.105, 0.042, 0.020))
    for side in (-1, 1):
        y = mid + side * (q["gauge"] / 2 + q["railHead"] / 2)
        for w, z, d in ((0.16, 0.10, 0.03), (0.045, 0.20, 0.10)): p.block(-0.5, p.w + 0.5, y - w / 2, y + w / 2, z, d, chamfer=0.004, tone=rust, mask=0.0, rough=0.85, step=0.4, grain=0.25)
        h = q["railHead"]
        p.block(-0.5, p.w + 0.5, y - h / 2, y + h / 2, 0.232, 0.03, chamfer=0.006, tone=rust, mask=0.0, rough=0.7, step=0.4, grain=0.2)
        p.block(-0.5, p.w + 0.5, y - h * 0.40, y + h * 0.40, 0.236, 0.004, chamfer=0.001, tone=(1, 1, 1), mask=1.0, step=0.4, grain=0.05)
        for i in range(n): p.block((i + 0.5) * s - 0.06, (i + 0.5) * s + 0.06, y - 0.12, y + 0.12, 0.085, 0.02, chamfer=0.006, tone=rust * 0.8, mask=0.0, rough=0.8)


@pattern("asphalt_road", rows=32, columns=256, span=4.3, tiles_up=False)
def asphalt_road(p, q):
    """Two lanes lengthways: wheels have rubbed the tracks smooth, trenches are closed with fresh asphalt, cracks with bitumen; painted lines; gravel, then grass beside it.
    The lanes are drawn narrower than they are, like the road itself, the lines wider"""
    mid, half = p.h / 2, q["width"] / 2
    fresh, worn = np.array((0.050, 0.050, 0.055)) / 0.13, 1.18
    trenches = [(p.rng.uniform(0, p.w), p.rng.uniform(0.5, 2.5), s) for s in (-1, 1) for _ in range(max(0, round(q["patches"] * p.w / 6)))]
    def off(x, c): return np.abs((x - c + p.w / 2) % p.w - p.w / 2)
    def verge(x, y): return np.abs(y - mid) - half + 0.06 * p.noise(x, y, 0.5, 7, 4)
    # Across the road every few metres, where the cold has pulled it apart, and along the joint of the lanes here and there
    breaks = [(p.rng.uniform(0, p.w), p.rng.uniform(-1, 1), p.rng.uniform(0.3, 1)) for _ in range(round(q["cracks"] * p.w / 3))]
    def sealed(x, y):
        out = (np.abs(y - mid - 0.10 - 0.05 * p.noise(x, y, 1.5, 8, 2)) < 0.02) & (p.noise(x, y, 5.0, 14, 1) > 0.5)
        for at, side, long in breaks: out |= (off(x, at + 0.10 * p.noise(x, y, 0.6, 15, 3)) < 0.030) & ((y - mid) * np.sign(side) > half * (1 - 2 * long))
        return out
    def height(x, y): return 0.004 * p.noise(x, y, 0.10, 3, 2) + 0.03 * (1 - ((y - mid) / half) ** 2) - 0.05 * np.clip(verge(x, y) * 6, 0, 1) + 0.01 * p.noise(x, y, 0.12, 5, 2) * (verge(x, y) > 0)
    def color(x, y):
        tracks = sum(np.exp(-((np.abs(y - mid) - half * k) / 0.14) ** 2) for k in (0.28, 0.74))
        c = (1 + (worn - 1) * tracks + 0.10 * p.noise(x, y, 1.6, 9, 3) + 0.10 * p.noise(x, y, 0.14, 10, 2))[:, None] * np.ones(3)
        for at, long, side in trenches: c = np.where(((off(x, at) < long / 2) & (np.abs(y - mid - side * half * 0.5) < half * 0.28))[:, None], fresh, c)
        c = np.where(sealed(x, y)[:, None], fresh * 0.8, c)
        edge, grass = verge(x, y), verge(x, y) > 0.17
        stones = np.array((0.30, 0.27, 0.23)) * (1 + 0.35 * p.noise(x, y, 0.10, 12, 2))[:, None]
        return np.where(grass[:, None], GRASS * (1 + 0.4 * p.noise(x, y, 0.10, 13, 2))[:, None], np.where((edge > 0)[:, None], stones, c))
    p.bed(0, step=0.03, bumps=0, height=height, color=color, mask=lambda x, y: 1.0 * (verge(x, y) <= 0), rough=lambda x, y: np.where(verge(x, y) > 0, 0.95, 1.0))
    if not q["lines"]: return
    white, line = np.array((0.60, 0.60, 0.57)), q["lineWidth"]
    for s in (-1, 1): p.block(-1, p.w + 1, mid + s * (half - 0.16) - line / 2, mid + s * (half - 0.16) + line / 2, 0.035, 0.05, chamfer=0.002, tone=white, mask=0.0, rough=0.6, step=0.3, grain=0.15)
    n = max(1, round(p.w / 4))
    for i in range(n): p.block((i + 0.1) * p.w / n, (i + 0.55) * p.w / n, mid - line / 2, mid + line / 2, 0.055, 0.05, chamfer=0.002, tone=white, mask=0.0, rough=0.6, step=0.3, grain=0.15)

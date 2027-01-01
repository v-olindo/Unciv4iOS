"""Fronts of houses of northern and eastern Europe, the steppe and America, one storey high, 16 bays of 3 m.

The walls are laid around real openings: panels between crooked oak posts, logs, bricks in courses, rendering with mouldings. What the house's
colour belongs to (panels, bricks, render, logs) is the material; oak, stone, white paint and glass keep their own.
Where the sizes and colours come from: docs/ios-port/materials/europe-modern.md
"""
import numpy as np

from . import pattern
from .fronts import BAY, DARK

OAK = np.array((0.200, 0.180, 0.150))            # silver-grey, as left to the weather; not black, which is a fashion of the 19th century
LEAF = np.array((0.155, 0.115, 0.080))
STONE = np.array((0.42, 0.385, 0.31))
RUBBLE = np.array((0.19, 0.175, 0.145))
PAINT = np.array((0.68, 0.67, 0.62))             # lead white, a few years old
GLASS = np.array((0.035, 0.042, 0.045))
DOORS = np.array(((0.035, 0.065, 0.045), (0.105, 0.034, 0.025), (0.030, 0.045, 0.075), (0.10, 0.065, 0.040)))


class Front:
    """A storey with openings: whatever makes up the wall is laid in the stretches beside them"""
    def __init__(self, p, thick=0.16):
        self.p, self.thick, self.holes = p, thick, []

    def hole(self, x0, x1, y0, y1): self.holes.append((x0, x1, y0, y1))

    def stretches(self, y0, y1, margin=0.0):
        """Where the wall is whole between these heights, as (x0, x1); the last may run over the edge"""
        w = self.p.w
        cuts = sorted((a - margin, b + margin) for a, b, c, d in self.holes if c < y1 - 0.02 and d > y0 + 0.02)
        if not cuts: return [(0.0, w)]
        return [(b, cuts[i + 1][0] if i + 1 < len(cuts) else cuts[0][0] + w) for i, (_, b) in enumerate(cuts) if (cuts[i + 1][0] if i + 1 < len(cuts) else cuts[0][0] + w) - b > 0.03]

    def inside(self, x, y):
        out = np.zeros(len(x), bool)
        for x0, x1, y0, y1 in self.holes: out |= (np.abs((x - (x0 + x1) / 2 + self.p.w / 2) % self.p.w - self.p.w / 2) < (x1 - x0) / 2) & (y > y0) & (y < y1)
        return out

    def back(self, z=0.0, bumps=0.014, mask=1.0, tone=None, extra=None):
        """The wall itself as one surface, with the holes going in"""
        p = self.p
        def color(x, y):
            c = np.repeat((1 + 0.07 * p.noise(x, y, 1.6, 9, 4))[:, None], 3, 1) * (1.0 if tone is None else np.asarray(tone))
            return np.where(self.inside(x, y)[:, None], DARK, c)
        def height(x, y): return bumps * p.noise(x, y, 0.9, 3, 4) + (extra(x, y) if extra is not None else 0) - self.thick * self.inside(x, y)
        p.bed(z, step=0.05, bumps=0, height=height, color=color, mask=lambda x, y: np.where(self.inside(x, y), 0.0, mask), rough=lambda x, y: np.where(self.inside(x, y) | (mask < 1), 0.95, 1.0))

    def beam(self, a, b, w, top, tone, crooked=0.02, depth=0.1, rough=0.85):
        """Hewn, so nowhere quite straight"""
        p, a, b = self.p, np.array(a, float), np.array(b, float)
        along = (b - a) / np.linalg.norm(b - a)
        side = np.array((-along[1], along[0]))
        middle = (a + b) / 2 + side * p.rng.normal(0, crooked)
        k = [w / 2 * (1 + p.rng.uniform(-0.12, 0.12)) for _ in range(6)]
        points = [a - side * k[0], middle - side * k[1], b - side * k[2], b + side * k[3], middle + side * k[4], a + side * k[5]]
        p.stone(points, top, depth, chamfer=0.012, rough_face=0.004, tone=np.asarray(tone) * p.tone(0.16, 0.03), mask=0.0, rough=rough, step=0.25, grain=0.14)

    def strip(self, x0, x1, y0, y1, top, tone, depth=0.12, rough=0.8, **more): self.p.block(x0, x1, y0, y1, top, depth, chamfer=0.012, tone=np.asarray(tone) * self.p.tone(0.04), mask=0.0, rough=rough, step=0.3, **more)

    def panes(self, x0, x1, y0, y1, across, up, bar=0.035, tone=PAINT, z=-0.07, frame=0.07):
        """Glass in its frame"""
        self.p.block(x0, x1, y0, y1, z - 0.03, 0.04, chamfer=0.004, tone=GLASS * self.p.tone(0.25), mask=0.0, rough=0.12, step=0.4, grain=0.05)
        for a, b, c, d in ((x0, x0 + frame, y0, y1), (x1 - frame, x1, y0, y1), (x0 + frame, x1 - frame, y0, y0 + frame), (x0 + frame, x1 - frame, y1 - frame, y1)): self.strip(a, b, c, d, z + 0.02, tone, 0.06)
        for k in range(1, across):
            x = x0 + (x1 - x0) * k / across
            self.strip(x - bar / 2, x + bar / 2, y0 + frame, y1 - frame, z, tone, 0.04)
        for k in range(1, up):
            y = y0 + (y1 - y0) * k / up
            self.strip(x0 + frame, x1 - frame, y - bar / 2, y + bar / 2, z + 0.006, tone, 0.04)

    def door(self, x0, x1, y1, tone, z=-0.10, boards=4, y0=0.03):
        w = (x1 - x0) / boards
        for k in range(boards): self.strip(x0 + k * w + 0.008, x0 + (k + 1) * w - 0.008, y0, y1, z, tone, 0.05)
        for y in (0.35, y1 - 0.35): self.strip(x0 + 0.03, x1 - 0.1, y - 0.03, y + 0.03, z + 0.02, (0.05, 0.045, 0.04), 0.03)

    def rubble(self, y1, size=0.34, top=0.06):
        """Foot of field stones, in rough rows"""
        p, rows = self.p, max(1, round(y1 / size / 0.8))
        for r in range(rows):
            a, b = y1 * r / rows, y1 * (r + 1) / rows
            for x0, x1 in self.stretches(a, b):
                n = max(1, round((x1 - x0) / size))
                cuts = np.linspace(x0, x1, n + 1)
                cuts[1:-1] += p.rng.uniform(-0.25, 0.25, n - 1) * (x1 - x0) / n
                for c, d in zip(cuts[:-1], cuts[1:]): p.block(c + 0.015, d - 0.015, a + 0.01, b - 0.015, top, 0.2, chamfer=0.035, bulge=0.03, chips=0.3, tone=RUBBLE * p.tone(0.2, 0.04), mask=0.0, rough=0.92, step=0.12)


# --- half-timber: oak frame, panels of wattle and daub under limewash ---

def timbered(p, ground):
    f = Front(p, 0.14)
    w = 0.20
    spans = []
    for i in range(16):
        c, kind = (i + 0.5) * BAY, ([0, 1, 2, 0, 3, 1, 0, 2] if ground else [0, 1, 0, 2, 0, 3, 1, 0])[i % 8]
        if ground:
            if kind == 0: span = (c - 0.52, c + 0.52, 0.0, 2.05, "door")
            elif kind == 1: span = (c - 0.95, c + 0.95, 0.85, 2.05, "shop")
            elif kind == 2: span = (c - 0.55, c + 0.55, 1.05, 2.05, "window")
            else: span = None
        else: span = None if kind == 3 else (c - (0.85 if kind == 1 else 0.48), c + (0.85 if kind == 1 else 0.48), 1.10, 2.20, "window")
        spans.append(span)
        if span: f.hole(*span[:4])
    f.back(0.0, 0.016)
    foot = 0.55 if ground else 0.0
    if ground: f.rubble(foot)
    # Sill beam, rail under the windows, top plate; posts between, then braces
    for x0, x1 in f.stretches(foot, foot + 0.2): f.beam((x0, foot + 0.10), (x1, foot + 0.10), 0.22, 0.055, OAK, 0.004)
    f.beam((0, 2.86), (p.w, 2.86), 0.26, 0.06, OAK, 0.0)
    rail = 0.95 if not ground else 1.0
    for i in range(16):
        x, span = i * BAY, spans[i]
        f.beam((x + p.rng.normal(0, 0.03), foot), (x + p.rng.normal(0, 0.03), 2.8), w * 1.15, 0.05, OAK)
        if span:
            a, b, y0, y1, what = span
            for at in (a - w / 2, b + w / 2): f.beam((at, foot if what != "door" else 0), (at + p.rng.normal(0, 0.02), 2.8), w * 0.95, 0.045, OAK, 0.012)
            f.beam((a - w, y1 + 0.08), (b + w, y1 + 0.08), 0.17, 0.05, OAK, 0.006)
            if what != "door": f.beam((a - w, y0 - 0.08), (b + w, y0 - 0.08), 0.17, 0.065, OAK, 0.006)
            if what == "window":
                n = max(2, round((b - a) / 0.5))
                f.panes(a, b, y0, y1, n, 1, 0.07, OAK * 0.85, -0.05, 0.05)
                for k in range(n):      # lead between small panes
                    for s in (0.36, 0.68):
                        f.strip(a + (b - a) * k / n, a + (b - a) * (k + 1) / n, y0 + (y1 - y0) * s - 0.012, y0 + (y1 - y0) * s + 0.012, -0.055, (0.16, 0.16, 0.16), 0.03)
                if i % 4 == 1:
                    for s in (-1, 1):
                        e = (b if s > 0 else a) + s * 0.05
                        for k in range(2): f.strip(min(e + s * 0.22 * k, e + s * 0.22 * (k + 1)) + 0.01, max(e + s * 0.22 * k, e + s * 0.22 * (k + 1)) - 0.01, y0, y1, 0.10, DOORS[i // 4 % 4], 0.04)
            elif what == "door": f.door(a, b, y1, LEAF)
            else:       # a shop: the lower shutter let down as a counter, goods on it
                p.block(a, b, 0.80, 0.90, 0.55, 0.6, chamfer=0.01, tone=LEAF * 1.4, mask=0.0, rough=0.85, step=0.3)
                for k in range(6): p.block(a + 0.1 + k * 0.29, a + 0.30 + k * 0.29, 0.90, 1.06 + p.rng.uniform(0, 0.14), 0.35, 0.3, chamfer=0.05, bulge=0.03, tone=np.array((0.30, 0.20, 0.11)) * p.tone(0.3, 0.12), mask=0.0, rough=0.85)
                for post in np.linspace(a, b, 5)[1:-1]: f.beam((post, 1.45), (post, y1), 0.07, -0.06, OAK, 0.0)
        free = [(x + w * 0.6, x + BAY - w * 0.6)] if not span else [(x + w * 0.6, span[0] - w), (span[1] + w, x + BAY - w * 0.6)]
        for k, (a, b) in enumerate(free):
            if b - a < 0.25: continue
            high = rail if not span or span[4] != "door" else 1.35
            f.beam((a, high), (b, high), 0.16, 0.042, OAK, 0.008)
            if span is None:     # a whole panel: two long braces meeting below, or a cross
                m = (a + b) / 2
                f.beam((m, foot), (m, 2.8), w, 0.046, OAK, 0.015)
                f.beam((a, 2.6), (m - 0.1, foot + 0.3), 0.17, 0.038, OAK, 0.05)
                f.beam((b, 2.6), (m + 0.1, foot + 0.3), 0.17, 0.038, OAK, 0.05)
            elif (i + k) % 2 == 0: f.beam((a, high + 0.15), (b, 2.65), 0.15, 0.038, OAK, 0.03) if k else f.beam((a, 2.65), (b, high + 0.15), 0.15, 0.038, OAK, 0.03)
    if not ground:      # ends of the floor's joists, on which the storey juts out
        for x in np.arange(0.3, p.w, 0.6): p.block(x - 0.10, x + 0.10, 0.0, 0.20, 0.14, 0.2, chamfer=0.015, tone=OAK * p.tone(0.14, 0.03) * 0.9, mask=0.0, rough=0.85, step=0.2)


@pattern("front_timbered_upper", rows=32, columns=512, tiles_up=False)
def timbered_upper(p, q): timbered(p, False)


@pattern("front_timbered_ground", rows=32, columns=512, tiles_up=False)
def timbered_ground(p, q): timbered(p, True)


# --- logs: a round trunk in every course, windows with a painted surround ---

@pattern("front_logs", rows=32, columns=512, tiles_up=False)
def front_logs(p, q):
    f = Front(p, 0.16)
    openings = []
    for i in range(16):
        c, kind = (i + 0.5) * BAY, [0, 1, 0, 2, 0, 1, 3, 0][i % 8]
        if kind == 3: continue
        openings.append((c - 0.42, c + 0.42, 0.95, 2.05, i) if kind != 2 else (c - 0.46, c + 0.46, 0.12, 2.10, i))
        f.hole(*openings[-1][:4])
    p.bed(-0.14 if q["chinking"] < 0.05 else 0.0, step=0.08, bumps=0.012, rough=0.95)
    n = max(1, round(p.h / q["diameter"]))
    d = p.h / n
    a = np.linspace(np.pi * 0.95, np.pi * 0.05, 9)
    for r in range(n):
        for x0, x1 in f.stretches(r * d, (r + 1) * d, 0.05):
            # Trunks are some 6 m long and meet at a cross wall
            cuts = [x0] + [x for x in np.arange(0, 2 * p.w, 2 * BAY) if x0 + 0.5 < x < x1 - 0.5] + [x1]
            for u, v in zip(cuts[:-1], cuts[1:]):
                xs, tone = np.linspace(u, v, max(3, int((v - u) / 0.2))), p.tone(0.16, 0.05)
                m, pts, c = len(xs), [], []
                for t in a:
                    y = (r + 0.5) * d + np.cos(t) * (d / 2 - q["chinking"] / 2)
                    pts.append(np.column_stack([xs, np.full(m, y), np.sin(t) * d / 2 - d * 0.35 + 0.008 * p.noise(xs, np.full(m, y), 0.9, r + 20, 2, cell_y=0.06)]))
                    c.append(1 + 0.20 * p.noise(xs, np.full(m, y), 0.9, r + 30, 3, cell_y=0.05))
                k = (np.arange(len(a) - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
                p.add(np.concatenate(pts), np.stack([k, k + m, k + m + 1, k + 1], 1), np.concatenate(c)[:, None] * tone)
    for i in range(0, 16, 2):       # the ends of the cross wall's logs
        for r in range(n): p.stone([(i * BAY + np.cos(t) * d * 0.42, (r + 0.5) * d + np.sin(t) * d * 0.42) for t in np.linspace(0, 2 * np.pi, 9)[:-1]], 0.16, 0.25, chamfer=0.02, tone=p.tone(0.14, 0.04) * 1.15, step=0.1)
    for x0, x1, y0, y1, i in openings:
        if y0 > 0.5:
            if not q["painted"]: p.block(x0, x1, y0, y1, 0.0, 0.05, chamfer=0.004, tone=DARK, mask=0.0, rough=0.95, step=0.4)
            f.panes(x0, x1, y0, y1, 2, 2, 0.05, PAINT if q["painted"] else LEAF * 1.6, -0.06 if q["painted"] else 0.05, 0.07)
            trim = (PAINT, PAINT * (0.33, 0.45, 0.60), LEAF * 1.3)[i % 3] if q["painted"] else LEAF * 1.2
            for c0, c1 in ((x0 - 0.16, x0), (x1, x1 + 0.16)): f.strip(c0, c1, y0 - 0.05, y1 + 0.05, 0.13, trim)
            f.strip(x0 - 0.22, x1 + 0.22, y0 - 0.20, y0 - 0.04, 0.15, trim)
            if q["painted"]: p.stone([(x0 - 0.26, y1 + 0.02), (x1 + 0.26, y1 + 0.02), (x1 + 0.18, y1 + 0.24), ((x0 + x1) / 2, y1 + 0.42), (x0 - 0.18, y1 + 0.24)], 0.16, 0.14, chamfer=0.02, tone=np.asarray(trim), mask=0.0, rough=0.8, step=0.15)
            else: f.strip(x0 - 0.2, x1 + 0.2, y1, y1 + 0.16, 0.14, trim)
        else:
            f.door(x0, x1, y1, LEAF * 1.2, -0.05 if q["painted"] else 0.05, 4, y0)
            for c0, c1 in ((x0 - 0.15, x0), (x1, x1 + 0.15)): f.strip(c0, c1, y0, y1 + 0.05, 0.13, LEAF)
            f.strip(x0 - 0.2, x1 + 0.2, y1, y1 + 0.17, 0.14, LEAF)
            f.strip(x0 - 0.15, x1 + 0.15, 0, y0, 0.40, RUBBLE * 1.3, 0.4)


# --- brick, sash windows, lintels and sills of stone ---

def bricked(p, q, ground):
    f = Front(p, 0.16)
    height, length = (q["height"] + q["joint"]) * q["larger"], (q["length"] + q["joint"]) * q["larger"]
    rows = max(1, round(p.h / height))
    h = p.h / rows
    things = []
    for i in range(16):
        c, kind = (i + 0.5) * BAY, ([0, 1, 1, 2, 0, 1, 2, 1][i % 8] if ground else 1)
        if kind == 0: things.append((c - 0.52, c + 0.52, 0, 2.5, "door", i))
        elif kind == 1:
            things.append((c - 0.5, c + 0.5, round(0.85 / h) * h, 2.45, "sash", i))
        else: things.append((c - 1.05, c + 1.05, round(0.55 / h) * h, 2.45, "shop", i))
        f.hole(*things[-1][:4])
    f.back(-0.014, 0.003, 0.0, p.second)
    g = max(q["joint"] * q["larger"] * 0.55, 0.030)
    for r in range(rows):
        for x0, x1 in f.stretches(r * h, (r + 1) * h):
            # Headers and stretchers take turns in each course, and headers stand over the middle of stretchers
            x, k = x0, r
            first = -(length * 0.375 if r % 2 else 0)
            while x < x1 - 0.01:
                unit = length if k % 2 else length / 2
                e = min(x + unit + first, x1)
                first = 0
                if x1 - e < 0.12: e = x1
                if e - x > 0.05: p.block(x + g / 2, e - g / 2, r * h + g / 2, (r + 1) * h - g / 2, p.rng.normal(0, 0.002), 0.04, chamfer=0.008, tone=p.tone(0.13, 0.035), step=0.25, rough_face=0.003)
                x, k = e, k + 1
    for x0, x1, y0, y1, what, i in things:
        # Lintel: one stone, wider than the opening, a keystone in the middle now and then
        f.strip(x0 - 0.20, x1 + 0.20, y1, y1 + 0.27, 0.035, STONE, rough=0.85)
        if i % 4 == 1 and not ground: p.stone([((x0 + x1) / 2 + a, y1 + b) for a, b in ((-0.09, -0.02), (0.09, -0.02), (0.13, 0.32), (-0.13, 0.32))], 0.07, 0.1, chamfer=0.012, tone=STONE * 1.05, mask=0.0, rough=0.85, step=0.15)
        if what != "door": f.strip(x0 - 0.12, x1 + 0.12, y0 - 0.13, y0, 0.10, STONE, rough=0.85)
        if what == "sash":
            f.panes(x0, x1, y0, y1, 2, 4, 0.032, PAINT, -0.07, 0.075)
            f.strip(x0, x1, (y0 + y1) / 2 - 0.045, (y0 + y1) / 2 + 0.045, -0.03, PAINT)
        elif what == "shop":
            paint = DOORS[i % 4]
            f.panes(x0, x1, y0, y1 - 0.35, 4, 1, 0.05, paint, -0.05, 0.08)
            f.strip(x0 - 0.15, x1 + 0.15, y1 - 0.38, y1 + 0.02, 0.10, paint)
            for a in (x0 - 0.15, x1 + 0.02): f.strip(a, a + 0.13, 0, y1, 0.07, paint)
        else:
            f.door(x0, x1, 2.05, DOORS[i // 2 % 4], -0.10, 2)
            f.panes(x0, x1, 2.10, y1, 3, 1, 0.03, PAINT, -0.07, 0.05)
            for a in (x0 - 0.14, x1): f.strip(a, a + 0.14, 0.16, y1, 0.05, PAINT if i % 8 else STONE)
            f.strip(x0 - 0.25, x1 + 0.25, 0, 0.16, 0.45, STONE, 0.5, 0.85)
    if ground: f_plinth(f, 0.30, STONE * 0.8)
    else: f.strip(-0.5, p.w + 0.5, 0.0, 0.16, 0.05, STONE, rough=0.85)


def f_plinth(f, y1, tone):
    for x0, x1 in f.stretches(0, y1): f.strip(x0, x1, 0, y1, 0.05, tone, rough=0.88)


@pattern("front_brick_upper", rows=32, columns=512, tiles_up=False)
def brick_upper(p, q): bricked(p, q, False)


@pattern("front_brick_ground", rows=32, columns=512, tiles_up=False)
def brick_ground(p, q): bricked(p, q, True)


# --- render with white mouldings ---

def rendered(p, ground):
    f = Front(p, 0.16)
    things = []
    for i in range(16):
        c, kind = (i + 0.5) * BAY, ([0, 1, 1, 2, 1, 0, 1, 1][i % 8] if ground else [1, 1, 3, 1][i % 4])
        half, y0, y1 = {0: (0.62, 0, 2.45), 1: (0.50, 0.80, 2.35), 2: (1.0, 0.45, 2.35), 3: (0.50, 0.30, 2.35)}[kind]
        things.append((c - half, c + half, y0, y1, kind, i))
        f.hole(c - half, c + half, y0, y1)
    # The ground floor is cut into false blocks
    grooves = None if not ground else lambda x, y: -0.03 * ((np.abs((y + 0.24) % 0.48 - 0.24) < 0.04) & (y > 0.5))
    f.back(0.0, 0.008, extra=grooves)
    for x0, x1, y0, y1, kind, i in things:
        if not ground or kind == 2:
            for a, b in ((x0 - 0.16, x0), (x1, x1 + 0.16)): f.strip(a, b, y0, y1, 0.06, PAINT)
            f.strip(x0 - 0.22, x1 + 0.22, y1, y1 + 0.17, 0.10, PAINT)
        if not ground:
            if i % 2: p.stone([(x0 - 0.26, y1 + 0.18), (x1 + 0.26, y1 + 0.18), ((x0 + x1) / 2, y1 + 0.46)], 0.14, 0.16, chamfer=0.02, tone=PAINT, mask=0.0, rough=0.8, step=0.15)
            else: f.strip(x0 - 0.28, x1 + 0.28, y1 + 0.24, y1 + 0.33, 0.16, PAINT)
        if kind in (1, 2, 3):
            f.strip(x0 - 0.16, x1 + 0.16, y0 - 0.13, y0, 0.11, PAINT)
            f.panes(x0, x1, y0, y1, 2 if kind != 2 else 3, 3, 0.05, PAINT * 0.9, -0.08, 0.075)
        else:
            f.door(x0, x1, 2.0, DOORS[i % 4], -0.12, 2)
            f.panes(x0, x1, 2.02, y1, 2, 1, 0.04, PAINT, -0.08, 0.05)
            f.strip(x0 - 0.25, x1 + 0.25, 0, 0.14, 0.40, STONE, 0.4, 0.88)
        if kind == 3:       # a little balcony with an iron rail
            f.strip(x0 - 0.35, x1 + 0.35, 0.14, 0.28, 0.55, STONE, 0.6, 0.85)
            for x in np.linspace(x0 - 0.3, x1 + 0.3, 9): p.strand((x, 0.28, 0.5), (x, 1.15, 0.5), 0.022, 0.022, (0.03, 0.03, 0.03), 0.0, 0.6, 5)
            f.strip(x0 - 0.35, x1 + 0.35, 1.13, 1.20, 0.54, (0.03, 0.03, 0.03), 0.06, 0.6)
    if ground:
        f_plinth(f, 0.48, STONE * 0.72)
        f.strip(-0.5, p.w + 0.5, 2.80, 3.0, 0.12, PAINT)
    else:
        f.strip(-0.5, p.w + 0.5, 0.0, 0.13, 0.07, PAINT)
        for i in range(0, 16, 4): f.strip(i * BAY - 0.24, i * BAY + 0.24, 0.13, p.h, 0.07, PAINT)      # pilasters


@pattern("front_render_upper", rows=32, columns=512, tiles_up=False)
def render_upper(p, q): rendered(p, False)


@pattern("front_render_ground", rows=32, columns=512, tiles_up=False)
def render_ground(p, q): rendered(p, True)


# --- field stone as masons lay it: rough courses, long stones and small ones to fill up ---

@pattern("coursed_rubble", columns=256)
def coursed_rubble(p, q):
    p.bed(-q["jointDepth"], bumps=0.01, step=0.03)
    rows = max(2, round(p.h / q["height"]))
    edges = np.linspace(0, p.h, rows + 1)
    edges[1:-1] += p.rng.uniform(-0.28, 0.28, rows - 1) * p.h / rows
    g = q["joint"] / 2
    def lay(x0, x1, y0, y1):
        w, h = x1 - x0, y1 - y0
        k = p.rng.uniform(0, 0.20, 8) * min(w, h)
        outline = [(x0 + g + k[0], y0 + g + k[1] * 0.4), (x1 - g - k[2], y0 + g + k[3] * 0.4), (x1 - g - k[4] * 0.4, (y0 + y1) / 2), (x1 - g - k[5], y1 - g - k[6] * 0.4), (x0 + g + k[7], y1 - g - k[0] * 0.4), (x0 + g + k[1] * 0.3, (y0 + y1) / 2)]
        p.stone(outline, p.rng.normal(0, 0.012), q["jointDepth"] + 0.08, chamfer=0.03, bulge=0.025, rough_face=0.012, cell=0.12, tilt=p.rng.normal(0, 0.05, 2), tone=p.tone(0.20, 0.05), step=0.04, chips=0.4)
    for r in range(rows):
        x = start = p.rng.uniform(0, 1)
        y0, y1 = edges[r], edges[r + 1]
        while x < start + p.w - 0.01:
            e = x + q["length"] * np.exp(p.rng.normal(0, 0.42))
            if start + p.w - e < 0.5 * q["length"]: e = start + p.w
            if p.rng.random() < 0.18 and y1 - y0 > 0.16:       # two thin ones instead of a high one
                m = y0 + (y1 - y0) * p.rng.uniform(0.4, 0.6)
                lay(x, e, y0, m); lay(x, e, m, y1)
            else: lay(x, e, y0, y1)
            x = e


# --- covers of bark and felt ---

@pattern("bark_sheets", rows=48, columns=256)
def bark_sheets(p, q):
    """Elm bark in sheets as large as a tree gives, lapped like tiles and pressed down by poles that are tied to the frame inside"""
    p.bed(-0.08, bumps=0, color=(0.03, 0.025, 0.02))
    rows, cols = max(1, round(p.h / q["height"])), max(1, round(p.w / q["width"]))
    h, w = p.h / rows, p.w / cols
    for r in range(rows):
        for c in range(cols):
            x = (c + 0.5 * (r % 2)) * w + p.rng.normal(0, 0.05)
            y, wide = r * h + p.rng.normal(0, 0.05), w + q["overlap"]
            seed, tone = int(p.rng.integers(1 << 16)), p.tone(0.15, 0.03) * 1.15
            n, m = 56, 26
            X, Y = (a.ravel() for a in np.meshgrid(np.linspace(0, wide, n), np.linspace(0, h + q["overlap"], m)))
            # Furrows run along the trunk, which lies level here; the edges curl and are torn
            furrow = p.noise(X + x, Y + y, 0.9, seed % 7 + 70, 3, cell_y=0.09)
            edge = np.minimum(np.minimum(X, wide - X), np.minimum(Y, h + q["overlap"] - Y))
            torn = 0.05 * p.noise(X + x, Y + y, 0.25, seed % 5 + 80, 3)
            z = 0.030 * (1 - Y / h) + 0.014 * furrow + 0.030 * np.exp(-edge / 0.07) + 0.02 * p.noise(X + x, Y + y, 1.1, 90, 2) + 0.012 * (c % 2)
            z = np.where(edge < 1e-9, z - 0.05, z)
            k = (np.arange(m - 1)[:, None] * n + np.arange(n - 1)[None]).ravel()
            light = (1 + 0.30 * furrow) * (1 + 0.14 * p.noise(X + x, Y + y, 0.7, seed % 11 + 50, 3))
            p.add(np.column_stack([X + x + torn * (X < 0.1), Y + y + torn * (Y < 0.1), z]), np.stack([k, k + 1, k + n + 1, k + n], 1), light[:, None] * tone)
    pole = np.array((0.27, 0.215, 0.165))
    for k in range(rows):
        y = (k + 0.42) * h
        p.strand((-1, y + p.rng.normal(0, 0.05), 0.085), (p.w + 1, y, 0.085), q["pole"] / 2, q["pole"] / 2, pole * p.tone(0.12, 0.03), 0.0, 0.85, 8)
    for c in range(cols):
        x = (c + 0.25 + p.rng.uniform(-0.18, 0.18)) * w
        p.strand((x, -0.2, 0.125), (x + p.rng.normal(0, 0.12), p.h + 0.2, 0.125), q["pole"] / 2, q["pole"] / 2, pole * p.tone(0.16, 0.03), 0.0, 0.85, 8)


@pattern("felt_cover", rows=32, columns=256, tiles_up=False)
def felt_cover(p, q):
    """Felt over a lattice, which shows through as a soft quilt; its edges lap, and ropes of horsehair and wool hold it"""
    c = q["lattice"]
    def height(x, y):
        a, b = (x + y) / c, (x - y) / c
        quilt = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b)))
        return 0.05 * p.noise(x, y, 1.3, 3, 3, cell_y=3.0) - 0.014 * np.clip(quilt * 4, 0, 1) + 0.02 * ((x % (p.w / 4)) < 0.9)
    p.bed(0, step=0.04, bumps=0, height=height, mask=1.0, rough=1.0, color=lambda x, y: (1 + 0.10 * p.noise(x, y, 0.8, 5, 4) - 0.18 * np.clip(0.5 - y, 0, 0.5) * 2 * (1 + p.noise(x, y, 0.5, 6, 2)))[:, None] * np.ones(3))
    rope = np.array((0.060, 0.045, 0.032)) if q["dark"] else np.array((0.30, 0.25, 0.19))
    for k in range(q["belts"]):
        y = p.h * (k + 0.6) / q["belts"]
        for d in (-0.035, 0.035): p.strand((-1, y + d, 0.07), (p.w + 1, y + d, 0.07), q["rope"], q["rope"], rope * p.tone(0.1), 0.0, 0.95, 8)
    for x in np.arange(p.w / 8, p.w, p.w / 4): p.strand((x, 0, 0.08), (x + 0.1, p.h, 0.08), q["rope"], q["rope"], rope * 1.2, 0.0, 0.95, 8)

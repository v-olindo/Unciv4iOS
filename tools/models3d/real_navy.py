"""
Warships of the realistic style since 1940. Length and beam follow Wikipedia's dimensions (REFERENCES.md), with the beam a fifth and all heights half as much again,
or nothing would be left of them on a tile. The front is +z, starboard is -x. The sea is at WATER.
"""
from math import atan2, cos, pi, radians, sin
import numpy as np
import geometry
import guns
from figure import NATION1, NATION2, PLAIN, WHOLE, Figure
from geometry import Metal, add, ball, box, flat, moved, multiply, outward, plate, ring_points, rotation, scale, skin, smooth, translation, tube
from guns import GUNMETAL
from kit import WHITE
from rigs import ship
from sculpt import Mesh, chain, cut, ell, melt, mesh, waves, _dense

WATER = 0.055
PAINT = 5  # smooth: the stains of tanks would be as large as a gun turret here
THINNEST = 0.0015  # lines below this are left out
SIZE = 1.40  # ships fill their tile
RED, BLACK, DARK, GLASS = (0.34, 0.11, 0.09), (0.10, 0.10, 0.11), (0.05, 0.055, 0.06), Metal((0.13, 0.20, 0.25))
TEAK, STEEL_DECK = (0.62, 0.49, 0.33), (0.30, 0.33, 0.36)


def from_afar(name, *a):
    """The same ship with little on it: thinned out, the detailed one is torn to pieces"""
    level = geometry.LEVEL
    geometry.set_level(0)
    geometry.FAR = True
    try: return globals()[name](*a)[0].finish()
    finally:
        geometry.FAR = False
        geometry.set_level(level)


def real(name, *a):
    figure, slots = globals()[name](*a)
    figure.far = lambda: from_afar(name, *a)
    return figure, slots


class Afloat(Figure):
    """Sits in the sea of the game, which is not far above zero"""
    DEEP = translation((0, -0.040, 0))

    def put(self, bone, solid, *a, **k): super().put(bone, moved(solid, self.DEEP), *a, **k)

    def flag(self, bone, hoist, fly, down, staff=None): super().flag(bone, (hoist[0], hoist[1] - 0.040, hoist[2]), fly, down, staff)

    def sculpt(self, mesh, *a, **k): super().sculpt(Mesh(mesh.points + np.array((0, -0.040, 0)), mesh.normals, mesh.triangles), *a, **k)


def painted(color, seed=0.0, rust=1.0, camouflage=None):
    """Sea-worn paint: faded in patches, streaks running down the sides, rust near the water"""
    def f(p, n):
        out = np.repeat(np.array([color], float), len(p), 0)
        if camouflage:
            other, size = camouflage
            m = (waves(np.stack((p[:, 0] * 0.2, p[:, 1] * 1.4, p[:, 2] * 1.6), 1) / size * 0.36, seed + 1) > 0.08)[:, None]
            out = np.where(m, np.array(other), out)
        side = 1 - np.abs(n[:, 1])
        out *= (1 + 0.06 * waves(p * 1.2, seed) + 0.05 * waves(p * 4, seed + 3) + 0.06 * np.clip(n[:, 1], 0, 1))[:, None]
        run = np.clip(waves(np.stack((p[:, 0] * 0.5, p[:, 1] * 0.5, p[:, 2] * 9), 1), seed + 7) - 0.15, 0, 1) * side
        share = (rust * 0.42 * run * np.clip(1.15 - (p[:, 1] - WATER) / 0.22, 0, 1))[:, None]
        return out * (1 - share) + np.array((0.36, 0.25, 0.18)) * share
    return f


def _two_sided(triangles, thick=0.0010):
    """Thin sheets: both faces a little apart, or they would be in each other's shadow"""
    out = []
    for t in triangles:
        face = flat(*t)
        n = face[0][1]
        shift = lambda p, k: tuple(p[i] + n[i] * thick * k for i in range(3))
        out += [flat(*(shift(p, 0.5) for p in t)), flat(*(shift(p, -0.5) for p in t[::-1]))]
    return out


class Ship:
    """
    [st]: from stern to bow (z, half beam at the water, half beam at the deck, keel, deck), [rake]: how far the stem and the stern lean out above the water
    """
    def __init__(self, st, color, deck, size=1.0, rake=(0.16, 0.05), guns_at=((0.30, 0.50),), flash_at=0.3, seed=0.0, hull=None, rust=1.0, camouflage=None):
        self.f = f = Afloat(ship(rowlock=(0.3, 0.2), crew_at=(0, 0.4, 0.9), crew_size=0.17, sail_at=(0, 0.6, 0), guns=list(guns_at)), size * SIZE)
        f.broadside, f.painted = True, PAINT
        self.color, self.far, self.rows, self.rake = color, geometry.FAR, list(_dense(st)), rake
        if self.far: self.rows = self.rows[::3] + ([self.rows[-1]] if (len(self.rows) - 1) % 3 else [])
        self.zs = [r[0] for r in self.rows]
        self.coat = painted(color, seed, rust, camouflage)
        self._hull(hull or self.coat, deck)

    # --- Hull

    def _row(self, z): return [float(np.interp(z, self.zs, [r[i] for r in self.rows])) for i in range(1, 5)]

    def deck(self, z): return self._row(z)[3]

    def _lean(self, z, y, top):
        a, b = self.zs[0], self.zs[-1]
        t = (y - WATER) / max(0.02, top - WATER)
        front, back = np.clip((z - b + 0.55) / 0.55, 0, 1) ** 2, np.clip((a + 0.30 - z) / 0.30, 0, 1) ** 2
        return z + (self.rake[0] * front - self.rake[1] * back) * max(t, -0.6)

    def at(self, s, z, t, out=0.0):
        """On the ship's side, from the water (0) to the deck (1), below zero towards the keel"""
        low, high, keel, top = self._row(z)
        if t >= 0: x, y = low + (high - low) * t ** 1.4, WATER + (top - WATER) * t
        else:
            a = (1 + t) * pi / 2
            x, y = low * sin(a) ** 0.6, keel + (WATER - keel) * (1 - cos(a))
        return s * (x + out), y, float(self._lean(z, y, top))

    def _hull(self, paint, deck):
        steps = [r[0] for r in self.rows]
        for s in (-1, 1):
            for ts, color in (((-1, -0.75, -0.45, -0.10), lambda p, n: np.repeat([RED], len(p), 0)), ((-0.10, 0.03), lambda p, n: np.repeat([BLACK], len(p), 0)), ((0.03, 0.4, 0.7, 1.0) if self.far else (0.03, 0.2, 0.4, 0.55, 0.7, 0.85, 1.0), paint)):
                rows = np.array([[self.at(s, z, t) for z in steps] for t in ts])
                self._grid(rows, color, s)
        # Bow and stern plates, deck
        for z in (self.zs[0], self.zs[-1]):
            rows = [[self.at(-1, z, t), self.at(1, z, t)] for t in (-1, -0.5, 0, 0.5, 1)]
            self.f.put('hull', outward(skin(rows, None, False), (0, 0.1, 0)), self.color)
        teak = deck[0] - deck[2] > 0.12
        n = 1 if self.far or not teak else 11
        for i in range(n):
            rows = [[(self.at(1, z, 1)[0] * 0.995 * k, self.deck(z) - 0.003, self.at(1, z, 1)[2]) for z in steps] for k in (i / n * 2 - 1, (i + 1) / n * 2 - 1)]
            self.f.put('hull', outward(skin(rows, None, False), (0, -9, 0)), scale(deck, (0.90, 1.0, 0.95)[i % 3]) if teak else deck)
        if self.far: return
        for s in (-1, 1):
            a, b = self.zs[0], self.zs[-1]
            # Rubbing strake along the edge of the deck, railing, seams, portholes, anchors with their stains
            line = [a + (b - a) * i / 40 for i in range(41)]
            self.rail([self.at(s, z, 1, -0.004) for z in line[::2]], 0.020, scale(self.color, 0.84))
            for z in line[6:-6:2]:
                if self.deck(z) - WATER > 0.07: self.put(tube(self.at(s, z, 0.66, -0.004), self.at(s, z, 0.66, 0.0015), 0.0052, 0.0052, 6), DARK)
            for t in (0.36, 0.82): self.line([self.at(s, z, t, 0.0004) for z in line[2:-2:2]], 0.0018, scale(self.color, 0.86))
            for z in line[4:-3:4]: self.line([self.at(s, z, t, 0.0004) for t in (0.15, 0.95)], 0.0018, scale(self.color, 0.86))
            x, y, z = self.at(s, b - 0.17, 0.66, 0.004)
            self.put(tube((x, y + 0.026, z), (x, y - 0.012, z), 0.0042, 0.0042, 5), DARK); self.put(box((x, y - 0.014, z), 0.007, 0.009, 0.036), DARK)
            # Bollards, chain
            for z in (b - 0.12, b - 0.42, a + 0.14, a + 0.45):
                for d in (0, 0.020): self.put(tube((s * self._row(z)[1] * 0.80, self.deck(z), z + d), (s * self._row(z)[1] * 0.80, self.deck(z) + 0.014, z + d), 0.0052, 0.0060, 6), scale(self.color, 0.6))
            self.line([(s * 0.016, self.deck(b - 0.24) + 0.003, b - 0.26), (s * 0.018, self.deck(b - 0.10) + 0.003, b - 0.08)], 0.0035, DARK)
            self.put(tube((s * 0.016, self.deck(b - 0.26), b - 0.26), (s * 0.016, self.deck(b - 0.26) + 0.018, b - 0.26), 0.012, 0.009, 9), scale(self.color, 0.8))

    def _grid(self, rows, color, s):
        n, m = rows.shape[:2]
        normals = np.cross(np.gradient(rows, axis=1), np.gradient(rows, axis=0))
        normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
        if (normals[..., 0] * s).mean() < 0: normals = -normals
        triangles = []
        for i in range(n - 1):
            for j in range(m - 1):
                a, b, c, d = i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j
                triangles += [(a, b, c), (a, c, d)]
        p, q = rows.reshape(-1, 3), normals.reshape(-1, 3)
        t = np.array(triangles)
        if (np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]) * q[t[:, 0]]).sum() < 0: t = t[:, ::-1]
        self.f.sculpt(Mesh(p, q, t), color, bones='hull', material=PAINT)

    # --- What stands on it

    def put(self, solid, color=None, team=PLAIN, bone='hull'): self.f.put(bone, solid, color or self.color, team)

    def fine(self, solid, color=None, team=PLAIN, bone='hull'):
        if not self.far: self.put(solid, color, team, bone)

    def line(self, points, r=0.0016, color=None):
        if self.far or r < THINNEST: return
        for a, b in zip(points, points[1:]): self.put(tube(a, b, r, r, 3, caps=False), color)

    def rail(self, points, h, color=None):
        """Railing covered with canvas. Wires would be thinner than a pixel and come out as a row of dots."""
        if self.far: return
        for a, b in zip(points, points[1:]): self.put(_two_sided([(a, b, add(b, (0, h, 0))), (a, add(b, (0, h, 0)), add(a, (0, h, 0)))], 0.0022), color)

    def shape(self, low, high, y0, y1, color=None, roof=None, team=PLAIN):
        """Between two outlines (x, z), convex, with a narrow bevel round the roof"""
        c, middle = color or self.color, (sum(p[0] for p in low) / len(low), (y0 + y1) / 2, sum(p[1] for p in low) / len(low))
        def ring(points, y, k=1.0):
            mx, mz = (sum(p[i] for p in points) / len(points) for i in (0, 1))
            return [(mx + (x - mx) * k, y, mz + (z - mz) * k) for x, z in points]
        rows = [ring(low, y0), ring(high, y1)] if self.far else [ring(low, y0), ring(high, y1 - 0.004), ring(high, y1, 0.96)]
        self.put(outward(skin(rows, caps=False), middle), c)
        top, at = rows[-1], (sum(p[0] for p in high) / len(high), y1, sum(p[1] for p in high) / len(high))
        self.put([tuple((p, (0, 1, 0)) for p in (at, a, b)) for a, b in zip(top, top[1:] + top[:1])], roof or scale(c, 0.93), team)

    def level(self, z0, z1, y0, y1, w0, w1=None, front=0.35, windows=False, doors=True, lean=0.0, color=None, x=0.0, lip=True, roof=None):
        """A deck of the superstructure, [front]: how much of its length narrows forward"""
        w1 = w1 if w1 is not None else w0 * 0.55
        cut_ = z1 - (z1 - z0) * front
        plan = lambda d: [(x - w0 + d, z0 + d), (x + w0 - d, z0 + d), (x + w0 - d, cut_), (x + w1 - d * 0.5, z1 - d), (x - w1 + d * 0.5, z1 - d), (x - w0 + d, cut_)]
        self.shape(plan(0), plan(lean), y0, y1, color, roof)
        if self.far:
            if windows: self.put(box((x, y1 - 0.016, z1 + 0.0005), w1 * 1.8, 0.012, 0.004), GLASS)
            return
        c = color or self.color
        if lip:
            edge = [(px, y1, pz) for px, pz in plan(lean - 0.003)]
            self.rail(edge + edge[:1], 0.014, scale(c, 0.93))
        for s in (-1, 1):
            n = int((cut_ - z0) / 0.036)
            for i in range(n):
                z = z0 + (i + 0.5) * (cut_ - z0) / n
                if doors and i % 5 == 2: self.put(box((x + s * (w0 - lean * 0.4 + 0.0008), y0 + 0.017, z), 0.003, 0.030, 0.014), scale(c, 0.72))
                elif windows: self.put(box((x + s * (w0 - lean * 0.8 + 0.0008), y1 - 0.016, z), 0.003, 0.012, 0.020), GLASS)
                else: self.put(tube((x + s * (w0 - lean * 0.5 - 0.002), (y0 + y1) / 2 + 0.004, z), (x + s * (w0 - lean * 0.5 + 0.0016), (y0 + y1) / 2 + 0.004, z), 0.0045, 0.0045, 6), DARK)
        if windows:
            n = max(3, int(w1 * 2 / 0.020))
            for i in range(n): self.put(box((x - w1 + (i + 0.5) * w1 * 2 / n, y1 - 0.016, z1 - lean * 0.8 + 0.0006), w1 * 2 / n * 0.72, 0.012, 0.003), GLASS)

    def turret(self, z, y, facing=1, barrels=3, long=0.215, w=0.068, l=0.200, h=0.052, r=0.0085, gap=0.034, foot=0.05, flash=True, angle=5, mark=False, back=0.55, ears=True, twins=False):
        """Gun house: sloping front plate, sides that narrow aft, rangefinder ears; [mark]: the roof in the nation's colour, as seen from the air"""
        q = lambda dz: z + facing * dz
        self.put(tube((0, y - foot, z), (0, y + 0.003, z), w * 0.95, w * 0.95, 10 if self.far else 24), scale(self.color, 0.9))
        front, rear = l * (1 - back), -l * back
        low = [(-w * 0.72, q(front)), (w * 0.72, q(front)), (w, q(front * 0.35)), (w * 0.98, q(rear * 0.35)), (w * 0.66, q(rear)), (-w * 0.66, q(rear)), (-w * 0.98, q(rear * 0.35)), (-w, q(front * 0.35))]
        high = [(-w * 0.70, q(front * 0.62)), (w * 0.70, q(front * 0.62)), (w * 0.93, q(front * 0.25)), (w * 0.91, q(rear * 0.35)), (w * 0.62, q(rear * 0.98)), (-w * 0.62, q(rear * 0.98)), (-w * 0.91, q(rear * 0.35)), (-w * 0.93, q(front * 0.25))]
        self.shape(low, high, y + 0.003, y + h, roof=WHITE if mark else None, team=NATION1 if mark else PLAIN)
        for s in (-1, 1):
            if ears: self.put(tube((s * w * 0.6, y + h * 0.66, q(rear * 0.62)), (s * w * 1.12, y + h * 0.66, q(rear * 0.62)), 0.009, 0.011, 8), scale(self.color, 0.88))
            self.fine(box((s * w * 0.42, y + h + 0.002, q(-0.01)), 0.022, 0.005, 0.026), scale(self.color, 0.8)); self.fine(ball((s * w * 0.45, y + h, q(front * 0.36)), 0.007, 0.008, 0.007, 7, 4), scale(self.color, 0.8))
        up = sin(radians(angle))
        for i in range(barrels):
            x = (i - (barrels - 1) / 2) * gap + (0.007 * (1 if i > 1 else -1) if twins else 0)
            at = lambda t: (x, y + h * 0.48 + long * up * t, q(front * 0.70 + long * t))
            self.fine(ball(at(0.05), r * 1.9, r * 1.8, r * 2.2, 9, 6), (0.52, 0.51, 0.46))
            for a, b, r0, r1 in ((0, 1, 1.0, 0.7),) if self.far else ((0, 0.40, 1.25, 1.10), (0.40, 0.985, 0.92, 0.66), (0.975, 1.0, 0.78, 0.78)): self.put(tube(at(a), at(b), r * r0, r * r1, 5 if self.far else 9), scale(self.color, 0.78))
            self.fine(tube(at(0.9995), at(1.004), r * 0.5, r * 0.5, 7), DARK)
        if flash: guns.muzzle_flash(self.f, (0, y + h * 0.5 + long * up, q(front * 0.7 + long)), 0.52, toward=(0, 0.12, facing))

    def mount(self, x, z, y, turn=0, barrels=2, size=1.0, long=0.062):
        """Closed mount of medium guns"""
        m = multiply(translation((x, y, z)), rotation(0, turn, 0))
        k = size
        body = skin([[(sx * 0.021 * k, 0, dz * k) for sx, dz in ((-1, -0.026), (1, -0.026), (1, 0.026), (-1, 0.026))], [(sx * 0.019 * k, 0.026 * k, dz * k) for sx, dz in ((-1, -0.024), (1, -0.024), (1, 0.020), (-1, 0.020))], [(sx * 0.015 * k, 0.034 * k, dz * k) for sx, dz in ((-1, -0.020), (1, -0.020), (1, 0.010), (-1, 0.010))]])
        self.put(moved(outward(body, (0, 0.012 * k, 0)), m)); self.fine(moved(tube((0, -0.012 * k, 0), (0, 0.001, 0), 0.022 * k, 0.022 * k, 12), m), scale(self.color, 0.85))
        for i in range(barrels):
            bx = (i - (barrels - 1) / 2) * 0.015 * k
            self.put(moved(tube((bx, 0.018 * k, 0.018 * k), (bx, 0.018 * k + long * 0.22, 0.018 * k + long), 0.0036 * k, 0.0026 * k, 3 if self.far else 6), m), scale(self.color, 0.7))
        self.fine(moved(ball((0.009 * k, 0.034 * k, 0), 0.005 * k, 0.006 * k, 0.005 * k, 6, 3), m), scale(self.color, 0.75))

    def flak(self, x, z, y, turn=90, barrels=4, r=0.028, foot=0.0):
        """Tub with quick-firing guns under the open sky"""
        n = 7 if self.far else 14
        if foot: self.put(tube((x, y - foot, z), (x, y, z), r * 0.45, r * 0.6, 6 if self.far else 10))
        self.put(tube((x, y - 0.003, z), (x, y, z), r, r, n), scale(self.color, 0.8))
        self.put(outward(skin([[(x + r * cos(2 * pi * i / n), y + h, z + r * sin(2 * pi * i / n)) for i in range(n)] for h in (-0.003, 0.018)], caps=False), (x, y, z)))
        if self.far: return
        self.put([tuple((p, tuple(-k for k in q)) for p, q in t[::-1]) for t in outward(skin([[(x + r * 0.94 * cos(2 * pi * i / n), y + h, z + r * 0.94 * sin(2 * pi * i / n)) for i in range(n)] for h in (0, 0.018)], caps=False), (x, y, z))], scale(self.color, 0.85))
        m = multiply(translation((x, y, z)), rotation(0, turn, 0))
        self.put(moved(box((0, 0.010, 0), 0.022, 0.018, 0.018), m), scale(self.color, 0.7))
        for i in range(barrels):
            bx, by = (i % 2 - 0.5) * 0.016 if barrels > 1 else 0, 0.018 + 0.006 * (i // 2)
            self.put(moved(tube((bx, by, 0.0), (bx, by + 0.026, 0.046), 0.0022, 0.0016, 5), m), GUNMETAL)

    def director(self, z, y, w=0.075, x=0.0, dish=True, facing=1):
        """Gun director: rangefinder arms, radar on top"""
        self.put(tube((x, y, z), (x, y + 0.030, z), 0.016, 0.020, 7 if self.far else 14)); self.put(box((x, y + 0.043, z), 0.040, 0.028, 0.040)); self.put(tube((x - w / 2, y + 0.043, z + facing * 0.008), (x + w / 2, y + 0.043, z + facing * 0.008), 0.0075, 0.0075, 5 if self.far else 9), scale(self.color, 0.88))
        if not dish or self.far: return
        self.put(moved(plate(ring_points(0.024, 0.019, 12), 0.003), multiply(translation((x, y + 0.072, z + facing * 0.006)), rotation(-12, 0, 0))), scale(self.color, 0.7)); self.put(tube((x, y + 0.056, z), (x, y + 0.074, z), 0.004, 0.003, 5))

    def funnel(self, z, y, h, w=0.045, l=0.075, rake=-0.03, x=0.0, cap=True):
        n, c = 10 if self.far else 22, self.color
        def ring(t, k): return [(x + w * k * cos(2 * pi * i / n), y + h * t, z + rake * t + l * k * sin(2 * pi * i / n)) for i in range(n)]
        def wall(rows, color): self.put(smooth(outward(skin(rows, caps=False), (x, y + h / 2, z + rake / 2))), color)
        wall([ring(0, 1.08), ring(0.10, 1.0), ring(0.84 if cap else 1, 0.97)], c)
        if cap: wall([ring(0.84, 0.985), ring(1.0, 0.97)], BLACK)
        top = ring(1.0, 0.97)
        self.put([tuple((p, (0, 1, 0)) for p in ((x, y + h, z + rake), a, b)) for a, b in zip(top, top[1:] + top[:1])], (0.02, 0.02, 0.02))
        if self.far: return
        self.line([(x, y + h + 0.006, z + rake + l * k) for k in (-0.9, 0.9)], 0.0025, BLACK)
        for k in (-0.6, -0.2, 0.2, 0.6): self.line([(x - w * 0.8, y + h + 0.001, z + rake + l * k), (x, y + h + 0.007, z + rake + l * k), (x + w * 0.8, y + h + 0.001, z + rake + l * k)], 0.0020, BLACK)
        for t in (0.34, 0.60): wall([ring(t, 0.99), ring(t + 0.01, 1.03), ring(t + 0.03, 1.03), ring(t + 0.04, 0.99)], scale(c, 0.88))
        for s in (-1, 1):
            for k in (-0.45, 0.0, 0.45): self.put(tube((x + s * w * 0.99, y, z + l * k), (x + s * w * 0.94, y + h * 1.04, z + rake + l * k), 0.0042, 0.0042, 6), scale(c, 0.9))

    def mast(self, z, y, top, yards=((0.75, 0.14),), radar=None, r=0.006, legs=0.035, x=0.0, back=0.0, flags=False):
        """Tripod with yards, stays and halyards; [radar]: size of the aerial at the top"""
        head = (x, top, z + back)
        self.put(tube((x, y, z), head, r, r * 0.5, 4 if self.far else 7), scale(self.color, 0.95))
        if legs and not self.far:
            for s in (-1, 1): self.put(tube((x + s * legs, y, z - legs * 1.2), (x, y + (top - y) * 0.62, z + back * 0.62), r * 0.7, r * 0.5, 6), scale(self.color, 0.95))
        for t, w in yards:
            p = (x, y + (top - y) * t, z + back * t)
            self.put(tube(add(p, (-w / 2, 0, 0)), add(p, (w / 2, 0, 0)), 0.0028, 0.0028, 3 if self.far else 5), scale(self.color, 0.9))
            for k in (-0.42, -0.22, 0.22, 0.42): self.line([add(p, (w * k, 0, 0)), (x + w * k * 0.9, y + 0.01, z - 0.045)], 0.0008, scale(self.color, 0.6))
            if flags:
                for i in range(3 if not self.far else 1):
                    a = add(p, (w * 0.40, -0.012 - 0.026 * i, -0.003 - 0.010 * i)); b = add(a, (0.003, -0.022, -0.008))
                    self.put(self._cloth(a, b, (0.004, 0, -0.034)), WHITE, (NATION1, NATION2)[i % 2])
        if radar:
            m = multiply(translation(head), rotation(0, 24, 0))
            if self.far: self.put(moved(box((0, 0.018, 0), radar, 0.028, 0.004), m), scale(self.color, 0.6))
            else:
                for i in range(3): self.put(moved(tube((-radar / 2, 0.004 + 0.016 * i, 0), (radar / 2, 0.004 + 0.016 * i, 0), 0.0022, 0.0022, 3, caps=False), m), scale(self.color, 0.7))
                for i in range(5): self.put(moved(tube((radar * (i / 4 - 0.5), 0.003, 0), (radar * (i / 4 - 0.5), 0.037, 0), 0.0022, 0.0022, 3, caps=False), m), scale(self.color, 0.7))

    @staticmethod
    def _cloth(a, b, away):
        c, d = add(b, away), add(a, away)
        return _two_sided([(a, b, c), (a, c, d)])

    def ensign(self, z, y=None, high=0.17, w=0.15, h=0.085, clear=0.085):
        """The nation's flag at the stern, waving"""
        y = self.deck(z) if y is None else y
        # [clear]: from the deck to the cloth. On the tower of a submarine it would lie before the hull otherwise.
        # Large enough for its emblem to be told from afar
        w, h = w * 2.8, h * 3.1
        high = max(high, h + clear)
        self.put(tube((0, y, z), (0, y + high, z - 0.020), 0.0036, 0.0028, 5), scale(self.color, 0.8))
        self.f.flag('hull', (0, y + high - 0.004, z - 0.020), (0, -0.016, -w), (0, -h, 0.004))

    def boat(self, x, z, y, long=0.085, color=None, canvas=(0.52, 0.52, 0.48)):
        c = color or scale(self.color, 0.92)
        rows = [[(x + s * long * 0.16 * w, y + h, z + long * d) for s, h in ((-1, 0.020), (-0.7, 0.006), (0, 0.0), (0.7, 0.006), (1, 0.020))] for d, w in ((-0.5, 0.55), (-0.25, 0.95), (0.1, 1.0), (0.36, 0.6), (0.5, 0.05))]
        self.put(outward(skin(rows, None, False), (x, y + 0.03, z)), c); self.put(outward(skin([[(x + s * long * 0.155 * w, y + (0.020 if s else 0.027), z + long * d) for s in (-1, 0, 1)] for d, w in ((-0.5, 0.55), (-0.25, 0.95), (0.1, 1.0), (0.36, 0.6), (0.5, 0.05))], None, False), (x, y - 0.05, z)), canvas)
        for d in (-0.3, 0.3): self.line([(x - long * 0.15, y - 0.012, z + long * d), (x, y - 0.001, z + long * d), (x + long * 0.15, y - 0.012, z + long * d)], 0.0022)

    def raft(self, x, z, y, turn=0.0):
        """Life raft leaning on a wall"""
        self.fine(moved(box((0, 0, 0), 0.008, 0.026, 0.044), multiply(translation((x, y, z)), rotation(0, 0, turn))), (0.40, 0.38, 0.32)); self.fine(moved(box((0, 0, 0), 0.0095, 0.012, 0.030), multiply(translation((x, y, z)), rotation(0, 0, turn))), scale(self.color, 0.6))

    def hands(self, places, cloth=((0.12, 0.15, 0.24), (0.86, 0.86, 0.84))):
        """Men on deck, no taller than they were"""
        if self.far: return
        for i, (x, z, *y) in enumerate(places):
            y, c = y[0] if y else self.deck(z), cloth[i % len(cloth)]
            self.put(tube((x, y, z), (x, y + 0.013, z), 0.0036, 0.0044, 5), cloth[0]); self.put(tube((x, y + 0.012, z), (x, y + 0.024, z), 0.0052, 0.0042, 6), c); self.put(ball((x, y + 0.0285, z), 0.0036, 0.0042, 0.0038, 6, 4), (0.70, 0.52, 0.40)); self.put(ball((x, y + 0.0315, z), 0.0042, 0.0022, 0.0042, 6, 3), (0.90, 0.90, 0.88))

    def aircraft(self, x, z, y, turn=0, folded=False, color=(0.16, 0.22, 0.32), size=1.0, floats=False):
        m = multiply(translation((x, y, z)), multiply(rotation(0, turn, 0), rotation(0 if floats else -9, 0, 0)))
        m = multiply(m, ((size, 0, 0, 0), (0, size, 0, 0), (0, 0, size, 0)) if len(m) == 3 else ((size, 0, 0, 0), (0, size, 0, 0), (0, 0, size, 0), (0, 0, 0, 1)))
        def p(solid, c=color, team=PLAIN): self.put(moved(solid, m), c, team)
        n = 5 if self.far else 9
        body = ((0.060, 0.009, 0.009), (0.057, 0.0125, 0.0125), (0.036, 0.0135, 0.0140), (0.0, 0.0115, 0.0135), (-0.05, 0.0055, 0.0075), (-0.080, 0.0015, 0.003))
        if self.far: body = body[1::2] + body[-1:]
        p(smooth(outward(skin([[(rx * cos(2 * pi * i / n), 0.024 + ry * sin(2 * pi * i / n), dz) for i in range(n)] for dz, rx, ry in body]), (0, 0.024, 0))))
        if not self.far:
            p(tube((0, 0.024, 0.0595), (0, 0.024, 0.0610), 0.0085, 0.0085, 10), DARK); p(ball((0, 0.037, 0.004), 0.0062, 0.0075, 0.020, 8, 5), GLASS)
            for a in (20, 140, 260): p(moved(box((0, 0.012, 0), 0.0030, 0.022, 0.0012), multiply(translation((0, 0.024, 0.064)), rotation(0, 0, a))), GUNMETAL)
        for s in (-1, 1):
            tip, up = (0.030, 0.0) if folded else (0.088, 0.008)
            wing = lambda a, b, ya, yb, k0, k1, c=color, team=PLAIN: p(_two_sided([((s * a, ya, 0.026 * k0), (s * b, yb, 0.026 * k1), (s * b, yb, -0.014 * k1)), ((s * a, ya, 0.026 * k0), (s * b, yb, -0.014 * k1), (s * a, ya, -0.014 * k0))], 0.0015), c, team)
            wing(0.006, tip * 0.60, 0.018, 0.018 + up * 0.6, 1.15, 1.0); wing(tip * 0.60, tip * 0.82, 0.018 + up * 0.6, 0.018 + up * 0.82, 1.0, 0.85, WHITE, NATION1); wing(tip * 0.82, tip, 0.018 + up * 0.82, 0.018 + up, 0.85, 0.55)
            if folded: wing(0.030, 0.012, 0.018, 0.068, 0.95, 0.6)
            q = [(s * 0.004, 0.028, -0.062), (s * 0.034, 0.028, -0.068), (s * 0.032, 0.028, -0.080), (s * 0.004, 0.028, -0.080)]
            p(_two_sided([(q[0], q[1], q[2]), (q[0], q[2], q[3])]))
            if not floats: self.fine(moved(tube((s * 0.018 - 0.002, 0.006, 0.018), (s * 0.018 + 0.002, 0.006, 0.018), 0.006, 0.006, 8), m), DARK); self.fine(moved(tube((s * 0.018, 0.006, 0.018), (s * 0.017, 0.020, 0.014), 0.0016, 0.0016, 4), m), GUNMETAL)
        if floats: p(smooth(outward(skin([[(r * cos(2 * pi * i / 7), -0.004 + r * sin(2 * pi * i / 7), dz) for i in range(7)] for dz, r in ((0.062, 0.002), (0.040, 0.007), (-0.01, 0.007), (-0.06, 0.002))]), (0, -0.004, 0)))); p(box((0, 0.008, 0.02), 0.003, 0.014, 0.03))
        q = [(0, 0.028, -0.058), (0, 0.056, -0.076), (0, 0.056, -0.086), (0, 0.026, -0.082)]
        p(_two_sided([(q[0], q[1], q[2]), (q[0], q[2], q[3])]))

    def finish(self): return self.f, WHOLE


# --- Battleships

BATTLE = {
    # Half beams at the water and the deck: Iowa's narrow, bottle-shaped bow, Bismarck's broad middle, Yamato's bulb and rising deck, King George V's flat foredeck
    'iowa': [(-1.36, 0.055, 0.085, 0.04, 0.200), (-1.15, 0.125, 0.140, -0.04, 0.195), (-0.60, 0.200, 0.200, -0.10, 0.195), (0.10, 0.205, 0.205, -0.10, 0.200), (0.50, 0.150, 0.170, -0.10, 0.215), (0.80, 0.075, 0.110, -0.08, 0.240), (1.10, 0.034, 0.066, -0.06, 0.275), (1.26, 0.006, 0.022, -0.02, 0.300)],
    'bismarck': [(-1.27, 0.045, 0.070, 0.04, 0.200), (-1.05, 0.135, 0.150, -0.04, 0.195), (-0.55, 0.220, 0.220, -0.10, 0.195), (0.20, 0.222, 0.222, -0.10, 0.200), (0.60, 0.165, 0.180, -0.10, 0.212), (0.90, 0.085, 0.115, -0.08, 0.232), (1.12, 0.030, 0.056, -0.05, 0.258), (1.22, 0.006, 0.018, -0.02, 0.275)],
    'yamato': [(-1.34, 0.045, 0.080, 0.04, 0.180), (-1.10, 0.145, 0.160, -0.04, 0.178), (-0.72, 0.215, 0.215, -0.10, 0.182), (-0.10, 0.238, 0.238, -0.10, 0.205), (0.40, 0.200, 0.205, -0.10, 0.200), (0.80, 0.105, 0.130, -0.08, 0.225), (1.10, 0.042, 0.075, -0.05, 0.290), (1.24, 0.008, 0.024, -0.02, 0.325)],
    'george': [(-1.18, 0.080, 0.095, 0.04, 0.200), (-1.00, 0.140, 0.150, -0.04, 0.198), (-0.50, 0.200, 0.200, -0.10, 0.198), (0.20, 0.204, 0.204, -0.10, 0.200), (0.60, 0.160, 0.168, -0.10, 0.205), (0.90, 0.090, 0.105, -0.08, 0.212), (1.10, 0.034, 0.048, -0.05, 0.222), (1.20, 0.006, 0.014, -0.02, 0.230)],
}


def iowa():
    s = Ship(BATTLE['iowa'], (0.47, 0.52, 0.57), TEAK, 1.10, (0.13, 0.04), seed=1.0, guns_at=((0.30, 0.55),))
    s.turret(0.70, 0.265, mark=True); s.turret(0.40, 0.330, foot=0.12, flash=False); s.turret(-0.84, 0.235, -1, mark=True)
    # Superstructure in steps up to the conning tower, two broad funnels
    s.level(-0.60, 0.26, 0.195, 0.262, 0.120, 0.055, 0.16); s.level(-0.46, 0.20, 0.262, 0.312, 0.090, 0.050, 0.18); s.level(-0.02, 0.18, 0.312, 0.365, 0.066, 0.040); s.level(0.03, 0.165, 0.365, 0.420, 0.054, 0.034, windows=True)
    s.level(0.045, 0.125, 0.420, 0.520, 0.030, 0.022, 0.4, lip=False, doors=False); s.level(0.030, 0.140, 0.520, 0.550, 0.045, 0.034, windows=True)
    s.director(0.085, 0.550, 0.100); s.funnel(-0.075, 0.312, 0.190, 0.042, 0.066); s.funnel(-0.350, 0.312, 0.175, 0.042, 0.066)
    s.mast(-0.010, 0.500, 0.760, ((0.55, 0.16), (0.80, 0.09)), 0.075, flags=True); s.mast(-0.43, 0.312, 0.640, ((0.70, 0.12),), 0.055); s.level(-0.56, -0.46, 0.262, 0.330, 0.045, 0.040, lip=False); s.director(-0.51, 0.330, 0.085, facing=-1)
    for x in (-1, 1):
        for z, y in ((0.13, 0.262), (-0.02, 0.232), (-0.17, 0.262), (-0.32, 0.232), (-0.47, 0.262)): s.mount(x * (0.102 if y > 0.25 else 0.148), z, y, x * 90)
        for z, y, d in ((0.205, 0.312, 0.052), (0.05, 0.340, 0.088), (-0.23, 0.345, 0.076), (-0.60, 0.262, 0.080)): s.flak(x * d, z, y, x * 80, foot=0.045)
        for z in (-1.22, 0.92): s.flak(x * 0.050, z, s.deck(z) + 0.012, 180 if z < 0 else 0)
        s.director(-0.23, 0.312, 0.05, x * 0.062)
        for z in (-0.12, -0.40): s.boat(x * 0.112, z, 0.275, 0.075)
        for z in (0.02, -0.27, -0.52): s.raft(x * 0.123, z + 0.05, 0.225)
    # Catapults with a floatplane
    for x in (-1, 1): s.put(box((x * 0.075, 0.212, -1.17), 0.016, 0.014, 0.20), scale(s.color, 0.8))
    s.aircraft(0.075, -1.15, 0.236, 180, floats=True, color=(0.42, 0.47, 0.52)); s.line([(0, 0.20, -1.29), (0, 0.30, -1.29), (0.0, 0.33, -1.20)], 0.0045); s.ensign(-1.36, high=0.19)
    s.hands([(0.02, 1.02), (-0.03, 0.98), (0.10, 0.52), (-0.09, 0.50), (0.05, -0.68), (0.12, -0.70), (-0.10, -0.72), (-0.05, -1.05), (0.02, -1.08), (0.03, 0.17, 0.420), (-0.03, 0.17, 0.420)])
    return s.finish()


def bismarck():
    s = Ship(BATTLE['bismarck'], (0.55, 0.58, 0.60), TEAK, 1.12, (0.15, 0.05), seed=2.0, guns_at=((0.30, 0.55),))
    for z, y, d, k in ((0.66, 0.245, 1, True), (0.42, 0.305, 1, False), (-0.55, 0.305, -1, False), (-0.80, 0.235, -1, True)): s.turret(z, y, d, 2, 0.205, 0.062, 0.175, 0.050, 0.0092, 0.046, foot=0.11, flash=k, mark=k)
    s.level(-0.42, 0.28, 0.195, 0.255, 0.135, 0.070, 0.16); s.level(-0.34, 0.24, 0.255, 0.305, 0.100, 0.055, 0.2); s.level(0.06, 0.225, 0.305, 0.360, 0.066, 0.040); s.level(0.09, 0.215, 0.360, 0.410, 0.056, 0.036, windows=True)
    # Tower mast with the great rangefinder, one tall funnel with its raked cap, hangar, aft tower
    s.level(0.10, 0.175, 0.410, 0.520, 0.030, 0.024, 0.4, lip=False); s.put(tube((0, 0.520, 0.135), (0, 0.560, 0.135), 0.032, 0.030, 8 if s.far else 16)); s.put(tube((-0.070, 0.545, 0.140), (0.070, 0.545, 0.140), 0.0085, 0.0085, 5 if s.far else 9), scale(s.color, 0.9)); s.fine(box((0, 0.580, 0.160), 0.052, 0.026, 0.004), scale(s.color, 0.6))
    s.funnel(-0.020, 0.305, 0.195, 0.050, 0.070, -0.012); s.level(-0.21, -0.12, 0.305, 0.350, 0.085, 0.085, 0.1); s.level(-0.40, -0.29, 0.305, 0.390, 0.046, 0.036); s.director(-0.345, 0.390, 0.110, facing=-1, dish=False)
    s.mast(0.080, 0.500, 0.730, ((0.62, 0.12),), flags=True); s.mast(-0.235, 0.350, 0.700, ((0.55, 0.15), (0.80, 0.08)))
    for x in (-1, 1):
        for z, d in ((0.17, 0.150), (-0.05, 0.172), (-0.27, 0.150)): s.mount(x * d, z, 0.222, x * (62 if z > 0.1 else 90 if z > -0.2 else 118), size=1.35, long=0.080)
        for z in (0.06, -0.14, -0.24): s.mount(x * 0.112, z, 0.265, x * 90, size=0.85, long=0.052)
        s.put(ball((x * 0.088, 0.345, 0.16), 0.022, 0.026, 0.022, 6 if s.far else 12, 4 if s.far else 7)); s.put(tube((x * 0.088, 0.30, 0.16), (x * 0.088, 0.33, 0.16), 0.014, 0.016, 8))
        for z, y in ((0.285, 0.262), (-0.45, 0.262)): s.flak(x * 0.070, z, y, x * 60, 2, 0.022, 0.05)
        for z in (-0.14, -0.05): s.boat(x * 0.088, z, 0.318, 0.080, (0.60, 0.50, 0.36))
        for z in (0.0, -0.33): s.raft(x * 0.137, z, 0.225)
        s.line([(x * 0.095, 0.305, -0.10), (x * 0.095, 0.400, -0.10), (x * 0.135, 0.420, -0.03)], 0.0040)
        # Dazzle stripes across the sides, as she wore in the Baltic
        for z0 in (-0.62, 0.50):
            for i in range(3):
                quad = [s.at(x, z0 + 0.085 * i + a + 0.055 * t, 0.12 + 0.86 * t, 0.0022) for t, a in ((0, 0), (0, 0.044), (1, 0.044), (1, 0))]
                mid = [tuple((quad[a][k] + quad[b][k]) / 2 for k in range(3)) for a, b in ((0, 3), (1, 2))]
                mid = [s.at(x, z0 + 0.085 * i + a + 0.0275, 0.55, 0.0022) for a in (0, 0.044)]
                s.put(outward([flat(quad[0], quad[1], mid[1]), flat(quad[0], mid[1], mid[0]), flat(mid[0], mid[1], quad[2]), flat(mid[0], quad[2], quad[3])], (0, quad[0][1], quad[0][2])), (0.13, 0.13, 0.14) if i % 2 == 0 else (0.86, 0.87, 0.86))
    s.ensign(-1.26, high=0.18); s.hands([(0.02, 0.96), (-0.04, 0.92), (0.10, 0.54), (-0.11, 0.28), (0.13, -0.44), (-0.12, -0.46), (0.04, -1.02), (-0.03, -1.05)])
    return s.finish()


def yamato():
    s = Ship(BATTLE['yamato'], (0.40, 0.43, 0.46), TEAK, 1.12, (0.16, 0.04), seed=3.0, guns_at=((0.30, 0.55),))
    s.turret(0.60, 0.250, 1, 3, 0.215, 0.078, 0.200, 0.058, 0.0105, 0.042, mark=True); s.turret(0.32, 0.320, 1, 3, 0.215, 0.078, 0.200, 0.058, 0.0105, 0.042, foot=0.13, flash=False); s.turret(-0.72, 0.240, -1, 3, 0.215, 0.078, 0.200, 0.058, 0.0105, 0.042, mark=True)
    s.turret(0.165, 0.365, 1, 3, 0.090, 0.036, 0.085, 0.030, 0.0050, 0.020, foot=0.10, flash=False); s.turret(-0.525, 0.300, -1, 3, 0.090, 0.036, 0.085, 0.030, 0.0050, 0.020, foot=0.10, flash=False)
    # The island is short: everything between the turrets
    s.level(-0.50, 0.17, 0.200, 0.270, 0.140, 0.070, 0.16); s.level(-0.36, 0.12, 0.270, 0.320, 0.095, 0.050, 0.2)
    for i, (y0, y1, w, z) in enumerate(((0.320, 0.375, 0.050, 0.060), (0.375, 0.425, 0.044, 0.056), (0.425, 0.475, 0.040, 0.052), (0.475, 0.520, 0.037, 0.050), (0.520, 0.565, 0.034, 0.050))): s.level(z - 0.055, z + 0.040, y0, y1, w, w * 0.6, 0.5, windows=i in (1, 4), doors=False, lean=0.003)
    s.put(tube((0, 0.565, 0.045), (0, 0.590, 0.045), 0.024, 0.022, 8 if s.far else 14)); s.put(tube((-0.085, 0.592, 0.050), (0.085, 0.592, 0.050), 0.0095, 0.0095, 5 if s.far else 9), scale(s.color, 0.9))
    for x in (-1, 1): s.fine(moved(box((0, 0, 0), 0.036, 0.040, 0.004), multiply(translation((x * 0.045, 0.622, 0.052)), rotation(0, x * 10, 0))), scale(s.color, 0.6))
    s.funnel(-0.135, 0.320, 0.200, 0.046, 0.070, -0.060); s.mast(-0.255, 0.320, 0.690, ((0.50, 0.15), (0.80, 0.09)), None, 0.0065, 0.045, back=-0.070, flags=True); s.level(-0.385, -0.30, 0.320, 0.400, 0.040, 0.030, lip=False); s.director(-0.345, 0.400, 0.110, facing=-1, dish=False)
    for x in (-1, 1):
        for z, y in ((0.06, 0.318), (-0.05, 0.318), (-0.16, 0.318), (0.005, 0.272), (-0.105, 0.272), (-0.215, 0.272)): s.mount(x * (0.112 if y > 0.3 else 0.158), z, y, x * 90, size=0.88, long=0.055)
        for z, y, d in ((-0.28, 0.330, 0.105), (-0.36, 0.330, 0.100), (0.12, 0.330, 0.085), (-0.44, 0.285, 0.110), (-0.92, 0.196, 0.120), (0.46, 0.236, 0.120)): s.flak(x * d, z, y, x * 85, 3, 0.021, 0.03)
        for z in (-0.33, -0.05): s.raft(x * 0.142, z, 0.235)
        s.put(box((x * 0.115, 0.190, -1.13), 0.016, 0.014, 0.19), scale(s.color, 0.8))
    s.aircraft(-0.115, -1.10, 0.216, 180, floats=True, color=(0.24, 0.30, 0.22)); s.line([(0, 0.18, -1.30), (0, 0.28, -1.30), (0, 0.33, -1.20)], 0.0050)
    # Chrysanthemum on the bow is a crest of the nation here
    s.put(ball((0, 0.292, 1.388), 0.012, 0.014, 0.006, 10, 5), (0.80, 0.62, 0.22)); s.ensign(-1.34, high=0.18)
    s.hands([(0.03, 0.98), (-0.03, 0.94), (0.14, 0.38), (-0.13, 0.42), (0.13, -0.56), (-0.12, -0.60), (0.03, -1.0), (-0.02, -1.04)])
    return s.finish()


def george():
    s = Ship(BATTLE['george'], (0.52, 0.56, 0.60), TEAK, 1.14, (0.05, 0.02), seed=4.0, guns_at=((0.30, 0.55),), camouflage=((0.31, 0.38, 0.46), 1.2))
    s.turret(0.66, 0.250, 1, 4, 0.190, 0.080, 0.180, 0.050, 0.0080, 0.032, foot=0.07, mark=True); s.turret(0.415, 0.312, 1, 2, 0.190, 0.054, 0.155, 0.048, 0.0080, 0.036, foot=0.12, flash=False); s.turret(-0.76, 0.245, -1, 4, 0.190, 0.080, 0.180, 0.050, 0.0080, 0.032, mark=True)
    s.level(-0.56, 0.30, 0.198, 0.262, 0.130, 0.070, 0.14)
    # Square bridge like a block of flats; aircraft deck amidships between it and the after works
    s.level(0.05, 0.27, 0.262, 0.330, 0.086, 0.060, 0.25); s.level(0.06, 0.25, 0.330, 0.390, 0.078, 0.056, 0.22); s.level(0.075, 0.235, 0.390, 0.440, 0.070, 0.052, 0.2, windows=True); s.level(0.09, 0.19, 0.440, 0.480, 0.046, 0.036)
    s.director(0.165, 0.480, 0.095); s.funnel(-0.010, 0.262, 0.215, 0.044, 0.062, 0.0); s.funnel(-0.290, 0.262, 0.200, 0.044, 0.062, 0.0); s.mast(0.070, 0.470, 0.740, ((0.45, 0.15), (0.75, 0.09)), 0.05, flags=True); s.mast(-0.375, 0.262, 0.680, ((0.60, 0.14),), 0.05)
    s.level(-0.52, -0.36, 0.262, 0.330, 0.066, 0.050); s.director(-0.45, 0.330, 0.095, facing=-1)
    for x in (-1, 1):
        for z, y in ((0.20, 0.232), (0.09, 0.272), (-0.33, 0.272), (-0.45, 0.232)): s.mount(x * (0.155 if y < 0.25 else 0.115), z, y, x * 90, size=1.1)
        s.director(0.11, 0.440, 0.05, x * 0.056); s.put(box((x * 0.070, 0.300, -0.105), 0.05, 0.075, 0.060))
        for z, y, d in ((-0.215, 0.330, 0.082), (-0.375, 0.340, 0.066), (0.29, 0.275, 0.060)): s.flak(x * d, z, y, x * 85, 4, 0.025, 0.06)
        s.flak(x * 0.0, 0.415, 0.372, 0, 4, 0.024) if x > 0 else None
        for z in (-0.24, -0.16): s.boat(x * 0.105, z, 0.275, 0.075, (0.70, 0.70, 0.66))
        for z in (0.0, 0.26, -0.50): s.raft(x * 0.132, z, 0.230)
    s.aircraft(0.0, -0.15, 0.290, 90, floats=True, color=(0.30, 0.34, 0.30)); s.ensign(-1.17, high=0.19)
    s.hands([(0.03, 0.96), (-0.03, 0.92), (0.12, 0.40), (-0.12, 0.42), (0.12, -0.60), (-0.12, -0.62), (0.05, -0.98), (-0.06, -1.0), (0.03, 0.24, 0.440)])
    return s.finish()


# --- Destroyers

def fletcher():
    """Flush deck, five single guns, two funnels, two banks of five torpedo tubes, depth charges over the stern"""
    st = [(-1.28, 0.070, 0.082, 0.04, 0.165), (-1.05, 0.108, 0.116, -0.03, 0.162), (-0.50, 0.140, 0.142, -0.08, 0.165), (0.10, 0.142, 0.144, -0.08, 0.180), (0.55, 0.102, 0.116, -0.08, 0.215), (0.90, 0.050, 0.074, -0.06, 0.255), (1.16, 0.005, 0.016, -0.02, 0.290)]
    s = Ship(st, (0.45, 0.51, 0.58), (0.24, 0.29, 0.35), 1.06, (0.12, 0.02), seed=5.0)
    for z, y, d, k in ((0.74, None, 0, True), (0.55, 0.292, 0, False), (-0.36, 0.262, 180, False), (-0.78, 0.262, 180, False), (-0.98, None, 180, False)):
        y = y or s.deck(z)
        s.mount(0, z, y + 0.004, d, 1, 1.85, 0.115)
        if k: guns.muzzle_flash(s.f, (0, y + 0.075, z + 0.16), 0.40, toward=(0, 0.2, 1))
    s.level(0.20, 0.63, 0.185, 0.290, 0.078, 0.045, 0.22); s.level(0.25, 0.46, 0.290, 0.345, 0.058, 0.040); s.level(0.27, 0.42, 0.345, 0.400, 0.050, 0.038, 0.3, windows=True); s.director(0.33, 0.400, 0.075)
    s.funnel(0.090, 0.185, 0.215, 0.032, 0.058, -0.020); s.funnel(-0.175, 0.180, 0.200, 0.032, 0.058, -0.020)
    s.level(-0.05, 0.02, 0.180, 0.235, 0.060, 0.050); s.level(-0.44, -0.24, 0.175, 0.258, 0.062, 0.050); s.level(-0.86, -0.50, 0.165, 0.258, 0.058, 0.040, 0.2)
    s.mast(0.215, 0.290, 0.720, ((0.62, 0.17), (0.82, 0.09)), 0.085, 0.0065, 0.030, back=-0.030, flags=True)
    # Torpedo tubes trained to the sides
    for z, y, a in ((-0.045, 0.245, 16), (-0.310, 0.268, -14)):
        m = multiply(translation((0, y, z)), rotation(0, a, 0))
        for i in range(5):
            x = (i - 2) * 0.0155
            s.put(moved(tube((x, 0.004, -0.095), (x, 0.004, 0.105), 0.0070, 0.0070, 5 if s.far else 9), m), scale(s.color, 0.85)); s.fine(moved(tube((x, 0.004, 0.1052), (x, 0.004, 0.1065), 0.0055, 0.0055, 8), m), DARK)
        s.fine(moved(box((0.0, 0.018, 0.0), 0.040, 0.022, 0.034), m), scale(s.color, 0.8))
    for x in (-1, 1):
        for z, y, d in ((0.40, 0.262, 0.100), (-0.12, 0.262, 0.082), (-0.52, 0.275, 0.070)): s.flak(x * d, z, y, x * 85, 2, 0.026, 0.085)
        for i in range(4): s.put(tube((x * 0.044 - 0.012, 0.182, -1.12 - 0.030 * i), (x * 0.044 + 0.012, 0.182, -1.12 - 0.030 * i), 0.0115, 0.0115, 5 if s.far else 10), (0.22, 0.25, 0.28))
        s.line([(x * 0.032, 0.172, -1.09), (x * 0.032, 0.176, -1.27)], 0.003); s.line([(x * 0.056, 0.172, -1.09), (x * 0.056, 0.176, -1.27)], 0.003)
        for z in (-0.60, -0.70): s.put(tube((x * 0.094, 0.168, z), (x * 0.110, 0.194, z), 0.010, 0.011, 8), (0.24, 0.27, 0.30))
        s.boat(x * 0.112, 0.12, 0.215, 0.105); s.line([(x * 0.100, 0.18, 0.16), (x * 0.104, 0.25, 0.16), (x * 0.122, 0.255, 0.16)], 0.003); s.line([(x * 0.100, 0.18, 0.08), (x * 0.104, 0.25, 0.08), (x * 0.122, 0.255, 0.08)], 0.003)
        for z in (0.28, 0.34, -0.60): s.raft(x * 0.082, z, 0.235)
        # Name of the nation where the hull number was
        p = [s.at(x, z, t, 0.002) for z, t in ((0.76, 0.34), (0.86, 0.34), (0.86, 0.72), (0.76, 0.72))]
        s.put(outward([flat(p[0], p[1], p[2]), flat(p[0], p[2], p[3])], (0, p[0][1], p[0][2])), WHITE, NATION1)
    s.ensign(-1.27, high=0.17, w=0.13, h=0.075); s.hands([(0.02, 0.98), (0.07, 0.68), (-0.07, 0.10), (0.09, -0.24), (-0.09, -0.46), (0.07, -0.90), (-0.05, -1.05), (0.03, 0.41, 0.400), (-0.02, 0.42, 0.400)])
    return s.finish()


def _tubes(s, z, y, n, turn, size=1.0):
    """Bank of torpedo tubes"""
    m = multiply(translation((0, y, z)), rotation(0, turn, 0))
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.0175 * size
        s.put(moved(tube((x, 0.004, -0.095 * size), (x, 0.004, 0.105 * size), 0.0078 * size, 0.0078 * size, 5 if s.far else 9), m), scale(s.color, 0.85)); s.fine(moved(tube((x, 0.004, 0.1052 * size), (x, 0.004, 0.1065 * size), 0.006 * size, 0.006 * size, 8), m), DARK)
    s.fine(moved(box((0.0, 0.020, 0.0), 0.030 + 0.006 * n, 0.024, 0.036), m), scale(s.color, 0.8)); s.put(tube((0, y - 0.045, z), (0, y, z), 0.026, 0.026, 6 if s.far else 12), scale(s.color, 0.85))


def _escort(color, deck, size, half, step, low, high, bow, seed, guns_, houses, funnels, tubes, mast, camouflage=None, rake=(0.14, 0.02), boats=(), flak=(), bridge=None):
    """
    Destroyer whose deck drops behind the bridge, at [step]. [half]: half its length, [low], [high], [bow]: heights of the decks.
    [guns_]: (z, height or None for the deck, facing, barrels, size), [houses]: (z0, z1, height, half width), [funnels]: (z, height, half width, half length, rake), [tubes]: (z, y, how many, turn)
    """
    st = [(-half, 0.066, 0.078, 0.04, low), (-half * 0.82, 0.104, 0.112, -0.03, low - 0.003), (-0.40, 0.132, 0.134, -0.08, low), (step - 0.10, 0.134, 0.136, -0.08, low + 0.004), (step - 0.03, 0.132, 0.135, -0.08, low + 0.004), (step + 0.005, 0.130, 0.136, -0.08, high),
          (step + 0.06, 0.126, 0.134, -0.08, high), (half * 0.52, 0.090, 0.112, -0.08, high + 0.016), (half * 0.80, 0.042, 0.070, -0.06, bow - 0.018), (half, 0.005, 0.016, -0.02, bow)]
    s = Ship(st, color, deck, size, rake, seed=seed, camouflage=camouflage)
    for i, (z, y, d, n, k) in enumerate(guns_):
        y = y or s.deck(z)
        s.mount(0, z, y + 0.004, d, n, k, 0.115)
        if i == 0: guns.muzzle_flash(s.f, (0, y + 0.075, z + 0.16), 0.40, toward=(0, 0.2, 1))
    for z0, z1, h, w in houses:
        y = s.deck((z0 + z1) / 2) - 0.008
        s.level(z0, z1, y, y + h, w, w * 0.62, 0.2)
    z0, z1, w = bridge
    y = high - 0.006
    s.level(z0, z1, y, y + 0.070, w, w * 0.62, 0.25); s.level(z0 + 0.03, z1 - 0.02, y + 0.070, y + 0.125, w * 0.80, w * 0.55, 0.3); s.level(z0 + 0.05, z1 - 0.03, y + 0.125, y + 0.175, w * 0.68, w * 0.50, 0.35, windows=True)
    s.director(z0 + 0.09, y + 0.175, 0.080)
    for z, h, w, l, lean in funnels:
        s.funnel(z, s.deck(z) - 0.004, h, w, l, lean)
    for z, y, n, turn in tubes: _tubes(s, z, y, n, turn, 1.1)
    z, foot, top, legs = mast
    s.mast(z, foot, top, ((0.60, 0.17), (0.82, 0.09)), None if legs else 0.07, 0.0065, 0.036 if legs else 0.020, back=-0.02, flags=True)
    for x in (-1, 1):
        for z, d in boats: s.boat(x * d, z, s.deck(z) + 0.034, 0.100); s.line([(x * (d - 0.02), s.deck(z), z + 0.035), (x * (d - 0.012), s.deck(z) + 0.075, z + 0.035), (x * (d + 0.012), s.deck(z) + 0.078, z + 0.035)], 0.003); s.line([(x * (d - 0.02), s.deck(z), z - 0.035), (x * (d - 0.012), s.deck(z) + 0.075, z - 0.035), (x * (d + 0.012), s.deck(z) + 0.078, z - 0.035)], 0.003)
        for z, y, d, n in flak: s.flak(x * d, z, y, x * 85, n, 0.022, 0.07)
        for i in range(3): s.put(tube((x * 0.044 - 0.012, low + 0.016, -half + 0.12 - 0.030 * i), (x * 0.044 + 0.012, low + 0.016, -half + 0.12 - 0.030 * i), 0.0115, 0.0115, 5 if s.far else 10), (0.22, 0.25, 0.28))
        for z in (-0.52, -0.64): s.fine(tube((x * 0.092, low, z), (x * 0.108, low + 0.026, z), 0.010, 0.011, 8), (0.24, 0.27, 0.30))
        p = [s.at(x, z, t, 0.002) for z, t in ((half * 0.64, 0.36), (half * 0.64 + 0.085, 0.36), (half * 0.64 + 0.085, 0.70), (half * 0.64, 0.70))]
        s.put(outward([flat(p[0], p[1], p[2]), flat(p[0], p[2], p[3])], (0, p[0][1], p[0][2])), WHITE, NATION1)
    s.ensign(-half + 0.01, high=0.17, w=0.13, h=0.075); s.hands([(0.02, half * 0.80), (0.07, -0.46), (-0.07, 0.02), (0.08, -0.20), (-0.07, -half * 0.8), (0.05, -half * 0.86), (0.02, z1 - 0.05, high + 0.169), (-0.02, z1 - 0.045, high + 0.169)])
    return s


def zerstorer():
    """Type 1936A: a twin turret on the forecastle, three single guns aft, two raked funnels with tall caps, eight torpedo tubes"""
    s = _escort((0.52, 0.56, 0.58), (0.30, 0.32, 0.33), 1.08, 1.26, 0.22, 0.168, 0.232, 0.282, 11.0, [(-0.60, 0.250, 180, 1, 1.85), (-0.78, None, 180, 1, 1.85), (-0.98, None, 180, 1, 1.85)], [(-0.70, -0.44, 0.080, 0.060)],
                [(0.135, 0.225, 0.036, 0.060, -0.030), (-0.185, 0.205, 0.034, 0.056, -0.030)], [(-0.035, 0.215, 4, 18), (-0.350, 0.215, 4, -16)], (0.215, 0.300, 0.740, False), camouflage=((0.36, 0.40, 0.44), 1.1), boats=((0.06, 0.112),), flak=((-0.26, 0.245, 0.076, 2),), bridge=(0.25, 0.47, 0.082))
    s.turret(0.66, s.deck(0.66) + 0.012, 1, 2, 0.125, 0.046, 0.125, 0.044, 0.0066, 0.030, foot=0.02, ears=False)
    return s.finish()


def akizuki():
    """Akizuki: eight long guns in four closed turrets, one trunked funnel, one bank of torpedo tubes"""
    s = _escort((0.36, 0.40, 0.43), (0.46, 0.30, 0.22), 1.10, 1.32, 0.30, 0.170, 0.235, 0.300, 12.0, [], [(-0.88, -0.52, 0.085, 0.060)], [(0.075, 0.205, 0.040, 0.092, -0.055)], [(-0.205, 0.215, 4, 14)], (0.235, 0.300, 0.720, True), rake=(0.20, 0.03),
                boats=((0.08, 0.112), (-0.09, 0.112)), flak=((-0.02, 0.255, 0.086, 3), (-0.36, 0.245, 0.076, 3)), bridge=(0.27, 0.47, 0.078))
    for z, y, d, flash in ((0.80, s.deck(0.80) + 0.010, 1, True), (0.60, s.deck(0.60) + 0.066, 1, False), (-0.66, 0.262, -1, False), (-0.98, s.deck(-0.98) + 0.012, -1, True)): s.turret(z, y, d, 2, 0.115, 0.042, 0.105, 0.044, 0.0052, 0.028, foot=0.07, flash=flash, angle=12, ears=False)
    s.mast(-0.44, 0.170, 0.520, ((0.75, 0.11),), None, 0.005, 0.024)
    return s.finish()


def tribal():
    """Tribal class: four twin mounts behind open shields, a tall clipper bow, two funnels of different width, tripod mast"""
    return _escort((0.55, 0.59, 0.62), (0.26, 0.29, 0.31), 1.08, 1.24, 0.12, 0.168, 0.235, 0.290, 13.0, [(0.78, None, 0, 2, 1.95), (0.58, 0.312, 0, 2, 1.95), (-0.60, 0.258, 180, 2, 1.95), (-0.88, None, 180, 2, 1.95)], [(0.46, 0.66, 0.072, 0.056), (-0.72, -0.46, 0.088, 0.060)],
                   [(0.060, 0.215, 0.034, 0.062, -0.022), (-0.140, 0.180, 0.030, 0.042, -0.020)], [(-0.270, 0.215, 4, 12)], (0.190, 0.300, 0.720, True), camouflage=((0.33, 0.42, 0.50), 1.3), boats=((0.0, 0.112), (-0.06, 0.112)), flak=((-0.40, 0.245, 0.074, 4),), bridge=(0.24, 0.44, 0.078), rake=(0.17, 0.02)).finish()


def gnevny():
    """Gnevny class: four single guns behind shields, two thick funnels, six torpedo tubes, a short clear stern"""
    return _escort((0.40, 0.46, 0.48), (0.34, 0.24, 0.20), 1.04, 1.18, 0.14, 0.166, 0.232, 0.280, 14.0, [(0.72, None, 0, 1, 2.0), (0.53, 0.302, 0, 1, 2.0), (-0.58, 0.252, 180, 1, 2.0), (-0.80, None, 180, 1, 2.0)], [(0.42, 0.60, 0.066, 0.054), (-0.70, -0.44, 0.084, 0.058)],
                   [(0.085, 0.200, 0.040, 0.062, -0.020), (-0.170, 0.180, 0.038, 0.056, -0.020)], [(-0.045, 0.215, 3, 14), (-0.330, 0.215, 3, -14)], (0.165, 0.300, 0.680, True), boats=((0.0, 0.110),), flak=((-0.42, 0.240, 0.072, 1),), bridge=(0.21, 0.40, 0.074)).finish()


def fantasque():
    """Le Fantasque: the fastest of all, five single guns, two funnels far apart, nine torpedo tubes"""
    return _escort((0.60, 0.63, 0.65), (0.33, 0.34, 0.34), 1.10, 1.31, 0.28, 0.168, 0.234, 0.284, 15.0, [(0.84, None, 0, 1, 2.0), (0.64, 0.306, 0, 1, 2.0), (-0.38, 0.262, 180, 1, 2.0), (-0.66, 0.262, 180, 1, 2.0), (-0.92, None, 180, 1, 2.0)], [(0.53, 0.71, 0.066, 0.054), (-0.76, -0.32, 0.094, 0.058)],
                   [(0.205, 0.210, 0.036, 0.066, -0.026), (-0.215, 0.200, 0.036, 0.066, -0.026)], [(0.060, 0.215, 3, 16), (-0.085, 0.215, 3, -16)], (0.300, 0.300, 0.700, True), boats=((0.13, 0.112), (-0.14, 0.112)), flak=((-0.26, 0.240, 0.074, 2),), bridge=(0.33, 0.52, 0.076)).finish()


def burke():
    """Guided-missile ship: steep faces with radar panels in the corners of the deckhouse, a raked mast, missile cells fore and aft, flight deck"""
    st = [(-1.30, 0.148, 0.160, 0.02, 0.180), (-1.00, 0.172, 0.180, -0.06, 0.180), (-0.40, 0.190, 0.198, -0.10, 0.182), (0.20, 0.180, 0.200, -0.10, 0.232), (0.60, 0.118, 0.166, -0.10, 0.252), (0.95, 0.055, 0.112, -0.08, 0.285), (1.14, 0.006, 0.030, -0.03, 0.312)]
    grey = (0.56, 0.60, 0.63)
    s = Ship(st, grey, (0.27, 0.30, 0.32), 1.08, (0.24, 0.02), seed=6.0, guns_at=((0.30, 0.62),), rust=0.5)
    # Gun house of flat facets, launch cells
    y = s.deck(0.86)
    s.put(tube((0, y, 0.86), (0, y + 0.010, 0.86), 0.042, 0.042, 8 if s.far else 18)); s.shape([(-0.034, 0.80), (0.034, 0.80), (0.036, 0.90), (0.016, 0.935), (-0.016, 0.935), (-0.036, 0.90)], [(-0.018, 0.82), (0.018, 0.82), (0.018, 0.875), (0.008, 0.895), (-0.008, 0.895), (-0.018, 0.875)], y + 0.010, y + 0.062); s.put(tube((0, y + 0.034, 0.90), (0, y + 0.052, 1.06), 0.0056, 0.0044, 8), scale(grey, 0.75))
    def cells(z, y, nx, nz):
        s.put(box((0, y + 0.004, z), nx * 0.024 + 0.010, 0.012, nz * 0.026 + 0.010), scale(grey, 0.62))
        for i in range(nx):
            for j in range(nz): s.fine(box(((i - (nx - 1) / 2) * 0.024, y + 0.011, z + (j - (nz - 1) / 2) * 0.026), 0.018, 0.004, 0.020), scale(grey, 1.05))
    cells(0.655, s.deck(0.655), 6, 4); cells(-0.66, 0.300, 8, 4)
    # Forward deckhouse with cut corners
    low = [(-0.165, 0.08), (0.165, 0.08), (0.180, 0.18), (0.180, 0.36), (0.085, 0.50), (-0.085, 0.50), (-0.180, 0.36), (-0.180, 0.18)]
    s.shape(low, [(x * 0.80, 0.29 + (z - 0.29) * 0.86) for x, z in low], 0.232, 0.390); mid = [(x * 0.80, 0.29 + (z - 0.29) * 0.86) for x, z in low]
    s.shape([(x * 0.98, 0.29 + (z - 0.29) * 0.96) for x, z in mid], [(x * 0.90, 0.29 + (z - 0.29) * 0.90) for x, z in mid], 0.390, 0.440)
    s.level(0.20, 0.38, 0.440, 0.480, 0.070, 0.050, 0.3, lean=0.006)
    for x in (-1, 1):
        # Bridge windows and wings
        n = 1 if s.far else 7
        for i in range(n): s.put(box((x * ((i + 0.5) * 0.062 / n), 0.420, 0.4578), 0.062 / n * 0.8, 0.018, 0.003), GLASS)
        n = 1 if s.far else 6
        for i in range(n):
            a, b = np.array((x * 0.064, 0.420, 0.455)), np.array((x * 0.133, 0.420, 0.350)); c = a + (b - a) * (i + 0.5) / n
            s.put(moved(box((0, 0, 0), 0.125 / n * 0.8, 0.018, 0.003), multiply(translation(tuple(c)), rotation(0, x * 56, 0))), GLASS)
        # Eight-sided radar panels
        for z, turn, px in ((0.4245, 56, 0.1205), (0.150, 98, 0.1580)):
            m = multiply(translation((x * px, 0.312, z)), multiply(rotation(0, x * turn, 0), rotation(-13, 0, 0)))
            s.put(moved(plate(ring_points(0.044, 0.044, 8), 0.012), m), (0.70, 0.73, 0.74)); s.fine(moved(plate(ring_points(0.036, 0.036, 8), 0.0145), m), (0.62, 0.65, 0.67))
        s.boat(x * 0.150, -0.14, 0.212, 0.120, (0.26, 0.28, 0.30), (0.42, 0.42, 0.40)); s.put(tube((x * 0.148, 0.310, -0.40), (x * 0.148, 0.310, -0.28), 0.0115, 0.0115, 8), (0.72, 0.74, 0.74))
        for i in range(3): s.put(tube((x * 0.176, 0.205 + 0.0, -0.46 - 0.036 * i), (x * 0.158, 0.205, -0.46 - 0.036 * i), 0.012, 0.012, 8), (0.88, 0.89, 0.88))
        p = [s.at(x, z, t, 0.002) for z, t in ((0.86, 0.38), (0.98, 0.38), (0.98, 0.72), (0.86, 0.72))]
        s.put(outward([flat(p[0], p[1], p[2]), flat(p[0], p[2], p[3])], (0, p[0][1], p[0][2])), WHITE, NATION1)
    s.level(-0.42, 0.10, 0.190, 0.262, 0.118, 0.110, 0.05, lean=0.008)
    # Raked mast, uptakes in two groups with black tops
    s.mast(0.24, 0.480, 0.800, ((0.42, 0.20), (0.62, 0.15), (0.80, 0.09)), None, 0.0085, 0.045, back=-0.085, flags=True); s.put(ball((0, 0.560, 0.225), 0.018, 0.020, 0.018, 6 if s.far else 12, 4 if s.far else 7), (0.80, 0.82, 0.82)); s.put(tube((0, 0.800, 0.155), (0, 0.835, 0.150), 0.012, 0.010, 8), (0.74, 0.76, 0.76))
    for z0, z1, y0 in ((-0.10, 0.06, 0.200), (-0.40, -0.24, 0.200)):
        s.shape([(-0.092, z0), (0.092, z0), (0.092, z1), (-0.092, z1)], [(-0.060, z0 + 0.018), (0.060, z0 + 0.018), (0.060, z1 - 0.022), (-0.060, z1 - 0.022)], y0, 0.445 if z0 > -0.2 else 0.425)
        y = 0.445 if z0 > -0.2 else 0.425
        for x in (-0.030, 0.030):
            for z in (z0 + 0.050, z1 - 0.055): s.put(tube((x, y - 0.002, z), (x, y + 0.030, z - 0.010), 0.018, 0.017, 6 if s.far else 12), BLACK); s.fine(tube((x, y + 0.030, z - 0.010), (x, y + 0.0308, z - 0.0103), 0.013, 0.013, 10), (0.02, 0.02, 0.02))
    s.level(-0.82, -0.40, 0.182, 0.296, 0.140, 0.130, 0.08, lean=0.012); s.level(-0.55, -0.43, 0.296, 0.350, 0.080, 0.070, 0.2, lean=0.008)
    # Hangar doors, illuminators, close-in guns under white domes, harpoon canisters
    for x in (-1, 1): s.put(box((x * 0.066, 0.236, -0.818), 0.096, 0.086, 0.006), scale(grey, 0.72))
    for z, y in ((0.300, 0.482), (-0.455, 0.352), (-0.525, 0.352)): m = multiply(translation((0, y + 0.036, z)), rotation(-22, 0 if z > 0 else 180, 0)); s.put(tube((0, y, z), (0, y + 0.030, z), 0.012, 0.010, 8)); s.put(moved(plate(ring_points(0.026, 0.026, 7 if s.far else 14), 0.008), m), (0.70, 0.73, 0.74)); s.fine(moved(tube((0, 0, 0.004), (0, 0, 0.022), 0.003, 0.002, 5), m), GUNMETAL)
    for z, y, d in ((0.515, s.deck(0.515) + 0.028, 1), (-0.775, 0.296, -1)): s.put(box((0, y + 0.010, z), 0.034, 0.024, 0.034)); s.put(tube((0, y + 0.020, z), (0, y + 0.058, z), 0.0155, 0.0155, 8 if s.far else 14), (0.90, 0.91, 0.90)); s.put(ball((0, y + 0.058, z), 0.0155, 0.016, 0.0155, 8 if s.far else 14, 5), (0.90, 0.91, 0.90)); s.put(tube((0, y + 0.020, z + d * 0.010), (0, y + 0.026, z + d * 0.055), 0.0055, 0.0040, 7), GUNMETAL)
    # Flight deck
    for r, c, team in ((0.108, WHITE, PLAIN), (0.101, (0.22, 0.24, 0.26), PLAIN), (0.034, WHITE, NATION1), (0.020, WHITE, NATION2)): s.put(tube((0, 0.1785, -1.06), (0, 0.1800 + 0.0008 * (0.11 - r) * 20, -1.06), r, r, 12 if s.far else 28), c, team)
    for x in (-1, 1): s.line([(x * 0.135, 0.181, -0.86), (x * 0.130, 0.181, -1.26)], 0.0022, (0.86, 0.86, 0.84))
    s.ensign(-1.30, high=0.15, w=0.13, h=0.075); s.hands([(0.05, 0.98), (-0.05, 0.76), (0.13, -0.88), (-0.12, -0.90), (0.11, -1.22), (0.16, 0.0), (-0.16, -0.30)], ((0.16, 0.20, 0.30),))
    # A missile leaving its cell
    s.f.put('flash', tube((0.03, 0.56, 0.66), (0.03, 0.80, 0.665), 0.012, 0.012, 8), (0.93, 0.93, 0.92)); s.f.put('flash', tube((0.03, 0.80, 0.665), (0.03, 0.85, 0.666), 0.012, 0.0, 8), WHITE, NATION1); s.f.put('flash', tube((0.03, 0.56, 0.66), (0.03, 0.34, 0.655), 0.022, 0.0, 7), guns.FIRE)
    for x, y, z, r in ((0.05, 0.31, 0.66, 0.070), (-0.02, 0.29, 0.70, 0.085), (0.0, 0.28, 0.60, 0.075)): s.f.put('flash', ball((x, y, z), r, r * 0.7, r, 8, 5), guns.SMOKE)
    return s.finish()


# --- Carrier

def essex(kind=''):
    """Fleet carrier. Essex; Shokaku for Japan: pale deck that ends short of the bow, funnels bent down over the side, small bridge; Illustrious for England: closed sides, grey armoured deck with round ends, one large island. Wooden flight deck over an open hangar, island with its funnel to starboard, guns in galleries along the edges, the air group ranged aft"""
    st = [(-1.30, 0.085, 0.120, 0.03, 0.230), (-1.05, 0.128, 0.145, -0.05, 0.230), (-0.50, 0.158, 0.160, -0.10, 0.230), (0.20, 0.158, 0.162, -0.10, 0.230), (0.70, 0.098, 0.128, -0.10, 0.236), (1.02, 0.042, 0.086, -0.07, 0.250), (1.24, 0.006, 0.040, -0.03, 0.262)]
    japan, england = kind == 'japan', kind == 'england'
    blue = (0.42, 0.46, 0.48) if japan else (0.52, 0.56, 0.59) if england else (0.40, 0.46, 0.53)
    s = Ship(st, blue, (0.25, 0.30, 0.36), 1.12, (0.12, 0.05), seed=7.0, guns_at=((0.30, 0.45),))
    y0, y1 = 0.312, 0.328
    # Hangar: walls with great openings, in which the shutters and struts are seen
    s.put(box((0, 0.270, -0.10), 0.27, 0.080, 1.96), scale(blue, 0.42))
    for x in (-1, 1):
        for i in range(12):
            z = -1.02 + 0.165 * i
            shut = i % 3 == 1 or england or japan and i % 3
            s.put(box((x * 0.140, 0.270, z), 0.016, 0.082, 0.150 if shut else 0.030)); s.fine(box((x * 0.1485, 0.270, z), 0.004, 0.070, 0.004), scale(blue, 0.7))
    tip = 1.12 if japan else 1.30
    if japan:
        # The deck stands on pillars before the hangar
        for x in (-1, 1): s.put(tube((x * 0.10, 0.236, 1.06), (x * 0.14, 0.314, 1.06), 0.007, 0.007, 7))
    else: s.put(outward(skin([[(x * 0.08, 0.236, 1.12), (x * 0.115, 0.312, 1.18)] for x in (-1, 1)], None, False), (0, 0.27, 0)))
    edge = [(-0.205, -1.32), (0.205, -1.32), (0.225, -1.20), (0.225, 0.95 if not japan else 0.80), (0.185 if not japan else 0.160, tip), (-0.185 if not japan else -0.160, tip), (-0.225, 0.95 if not japan else 0.80), (-0.225, -1.20)]
    if england: edge = [(-0.120, -1.34), (0.120, -1.34), (0.200, -1.24), (0.225, -1.10), (0.225, 0.95), (0.170, 1.24), (0.090, 1.33), (-0.090, 1.33), (-0.170, 1.24), (-0.225, 0.95), (-0.225, -1.10), (-0.200, -1.24)]
    s.put(outward(skin([[(x * 0.97, y0, z) for x, z in edge], [(x, y1 - 0.004, z) for x, z in edge], [(x * 0.995, y1, z * 0.999) for x, z in edge]], caps=False), (0, 0.32, 0)))
    s.put([tuple((p, (0, -1, 0)) for p in ((0, y0, 0), b, a)) for a, b in zip([(x * 0.97, y0, z) for x, z in edge], [(x * 0.97, y0, z) for x, z in edge[1:] + edge[:1]])], scale(blue, 0.5))
    # Planks run across, stained blue and worn pale where the wheels run
    wood, n = (0.62, 0.52, 0.36) if japan else (0.38, 0.41, 0.42) if england else (0.27, 0.32, 0.37), 1 if s.far else 44
    side = sorted((z, x) for x, z in edge if x > 0)
    half = lambda z: float(np.interp(z, [p[0] for p in side], [p[1] for p in side])) * 0.995
    back, length = side[0][0] + 0.001, side[-1][0] - side[0][0] - 0.002
    ends = sorted({back, back + length, *(z for z, _ in side if back < z < back + length)}) if s.far else [back + length * i / n for i in range(n + 1)]
    n = len(ends) - 1
    for i in range(n):
        a, b = ends[i], ends[i + 1]
        k = (0.94, 1.04, 0.98, 1.07, 1.0)[i * 7 % 5] if not england else 1.0 + 0.02 * (i % 2)
        cuts = (-1, 1) if s.far else (-1, -0.34, 0.34, 1)
        for c0, c1 in zip(cuts, cuts[1:]):
            tone = scale(wood, k * (1.16 if c0 == -0.34 else 1.0))
            p = [(c0 * half(a), y1, a), (c0 * half(b), y1, b), (c1 * half(b), y1, b), (c1 * half(a), y1, a)]
            s.put(outward([flat(p[0], p[1], p[2]), flat(p[0], p[2], p[3])], (0, -9, 0)), tone)
    mark = lambda x, z, w, l, c=(0.84, 0.85, 0.83), team=PLAIN, h=0.0012: s.put(box((x, y1 + h / 2, z), w, h, l), c, team)
    for i in range(5 if s.far else 13): mark(0, -1.18 + (2.36 / (5 if s.far else 13)) * (i + 0.5), 0.012, 1.2 / (5 if s.far else 13))
    for x in (-0.155, 0.155) if not england else (): mark(x, (back + tip) / 2 - 0.02, 0.0085, length * 0.88)
    if japan:
        # The sun on the bow, broad stripes astern
        s.put(tube((0, y1, 0.95), (0, y1 + 0.0022, 0.95), 0.118, 0.118, 14 if s.far else 30), WHITE); s.put(tube((0, y1, 0.95), (0, y1 + 0.0030, 0.95), 0.102, 0.102, 14 if s.far else 30), WHITE, NATION1)
        for i in range(7): mark((i - 3) * 0.056, -1.21, 0.026, 0.16, WHITE if i % 2 else (0.86, 0.86, 0.84), NATION1 if i % 2 else PLAIN, 0.0020)
    else:
        for z in (1.21, -1.24): mark(0, z, 0.34 if not england else 0.26, 0.085, WHITE, NATION1, 0.0020)
    for z in (0.58, -0.36):
        for d in (-0.070, 0.070): mark(0, z + d, 0.145, 0.0035, (0.12, 0.13, 0.14)); mark(d, z, 0.0035, 0.145, (0.12, 0.13, 0.14))
    for i in range(0 if s.far else 9): mark(0, -1.12 + 0.060 * i, 0.38, 0.0022, (0.10, 0.10, 0.11), h=0.0026)
    # Elevator over the port edge
    if not japan and not england: s.put(box((0.265, y1 - 0.007, 0.06), 0.080, 0.012, 0.150), wood); s.fine(box((0.265, y1 - 0.040, 0.06), 0.004, 0.060, 0.150), scale(blue, 0.7))
    # Galleries
    for x in (-1, 1):
        for z, l in ((0.50, 0.42), (-0.50, 0.70), (-1.05, 0.24)):
            s.put(box((x * 0.240, 0.302, z), 0.034, 0.005, l), scale(blue, 0.8)); s.line([(x * 0.256, 0.326, z - l / 2), (x * 0.256, 0.326, z + l / 2)], 0.0013)
            for i in range(4 if not s.far else 1): s.put(tube((x * 0.205, 0.255, z + (i / 3 - 0.5) * l * 0.9), (x * 0.250, 0.300, z + (i / 3 - 0.5) * l * 0.9), 0.003, 0.003, 4))
            for i in range(int(l / 0.075)) if not s.far else (): z_ = z - l / 2 + 0.04 + 0.075 * i; s.put(box((x * 0.240, 0.312, z_), 0.010, 0.016, 0.012), scale(blue, 0.7)); s.put(tube((x * 0.242, 0.318, z_), (x * 0.268, 0.334, z_), 0.0016, 0.0012, 5), GUNMETAL)
        for z in (0.76, 0.24, -0.92): s.flak(x * 0.262, z, 0.298, x * 90, 4, 0.028)
    for z in (0.90, 0.80): s.mount(0.262, z, 0.290, 60, 1)
    for x in (-0.035, 0.035): s.flak(x, 1.22, 0.272, 0, 4, 0.024)
    s.flak(0.0, -1.29, 0.246, 180, 4, 0.028)
    # Island
    x = -0.185
    if japan:
        s.level(0.30, 0.46, y1, 0.392, 0.032, 0.022, 0.25, x=x - 0.010, windows=True); s.level(0.32, 0.44, 0.392, 0.442, 0.028, 0.020, 0.3, x=x - 0.010, windows=True); s.director(0.375, 0.442, 0.055, x - 0.010, dish=False)
        s.mast(0.300, 0.392, 0.640, ((0.55, 0.12), (0.80, 0.08)), None, 0.0060, 0.020, x=x - 0.010, flags=True); s.put(box((x + 0.0235, 0.368, 0.375), 0.003, 0.034, 0.050), WHITE, NATION1)
        # Two funnels that blow downwards over the side
        for z in (-0.02, 0.13):
            path = [(-0.200, 0.270, z), (-0.262, 0.285, z), (-0.312, 0.262, z - 0.02), (-0.330, 0.205, z - 0.04)]
            for a, b in zip(path, path[1:]): s.put(smooth(tube(a, b, 0.036, 0.036, 8 if s.far else 16)), blue)
            s.put(tube(path[-1], (-0.331, 0.200, z - 0.041), 0.030, 0.030, 8 if s.far else 14), (0.03, 0.03, 0.03)); s.fine(tube((-0.326, 0.232, z - 0.03), (-0.330, 0.208, z - 0.039), 0.0375, 0.0375, 16, caps=False), BLACK)
        for z in (0.62, -0.60, -0.78): s.mount(-0.262, z, 0.285, -70, 2, 1.0)
    elif england:
        s.level(-0.20, 0.33, y1, 0.392, 0.036, 0.022, 0.15, x=x); s.level(-0.05, 0.31, 0.392, 0.440, 0.034, 0.022, 0.2, x=x, windows=True); s.level(0.15, 0.29, 0.440, 0.488, 0.034, 0.024, 0.35, x=x, windows=True)
        s.funnel(-0.030, 0.436, 0.135, 0.028, 0.070, 0.0, x=x); s.director(0.240, 0.488, 0.062, x); s.mast(0.110, 0.440, 0.780, ((0.45, 0.14), (0.70, 0.09)), 0.060, 0.0065, 0.026, x=x, flags=True); s.put(box((x + 0.0355, 0.368, 0.16), 0.003, 0.036, 0.060), WHITE, NATION1)
        for z in (0.52, 0.62, -0.62, -0.72): s.mount(-0.246, z, 0.300, -80 if z > 0 else -100, 2, 1.1); s.mount(0.246, z, 0.300, 80 if z > 0 else 100, 2, 1.1)
        for z in (0.40, -0.27): s.flak(x, z, y1 + 0.030, 0 if z > 0 else 180, 8 if not s.far else 2, 0.028, 0.03)
    else:
        for z, d in ((0.40, 0), (0.31, 0), (-0.17, 180), (-0.26, 180)): s.mount(x, z, y1 + (0.0 if z in (0.40, -0.26) else 0.036), d, 2, 1.0); s.put(tube((x, y1, z), (x, y1 + (0.002 if z in (0.40, -0.26) else 0.036), z), 0.022, 0.022, 8 if s.far else 12))
        s.level(-0.10, 0.25, y1, 0.396, 0.036, 0.022, 0.2, x=x); s.level(-0.06, 0.23, 0.396, 0.446, 0.034, 0.022, 0.25, x=x, windows=True); s.level(0.08, 0.215, 0.446, 0.494, 0.034, 0.024, 0.35, x=x, windows=True)
        s.funnel(-0.005, 0.440, 0.125, 0.026, 0.056, -0.010, x=x); s.director(0.170, 0.494, 0.060, x); s.director(-0.085, 0.396, 0.060, x, facing=-1)
        for z, y in ((0.262, 0.420), (0.225, 0.462)): s.flak(x, z, y, 0, 4, 0.024, 0.03)
        s.mast(0.075, 0.490, 0.790, ((0.45, 0.13), (0.72, 0.09)), 0.080, 0.0065, 0.022, x=x, flags=True); s.put(box((x + 0.0355, 0.372, 0.09), 0.003, 0.036, 0.060), WHITE, NATION1)
    # Air group: wings folded aft, two ready to go
    spots = [(-0.105, -1.10), (0.0, -1.13), (0.105, -1.10), (-0.105, -0.93), (0.0, -0.96), (0.105, -0.93), (-0.105, -0.76), (0.0, -0.79), (0.105, -0.76), (0.055, -0.60)]
    paint = (0.24, 0.34, 0.24) if japan else (0.32, 0.36, 0.38) if england else (0.16, 0.22, 0.32)
    for i, (px, pz) in enumerate(spots if not s.far else spots[::2]): s.aircraft(px, pz, y1, (-6, 0, 6)[i % 3], True, size=1.05, color=paint)
    for px, pz in ((0.045, -0.38), (-0.060, -0.22), (0.02, 0.62)): s.aircraft(px, pz, y1, 0, size=1.10, color=paint)
    s.hands([(0.12, -0.45, y1), (-0.09, -0.40, y1), (0.12, -0.18, y1), (0.10, 0.60, y1), (-0.09, 0.66, y1), (0.14, 0.40, y1), (0.12, 0.95, y1), (-0.06, -0.62, y1)], ((0.16, 0.22, 0.34), (0.80, 0.66, 0.16), (0.24, 0.40, 0.22), (0.56, 0.16, 0.14)))
    s.ensign(-1.30, 0.23, high=0.15, w=0.12, h=0.07); guns.muzzle_flash(s.f, (0.30, 0.34, 0.80), 0.32, toward=(1, 0.35, 0))
    return s.finish()


# --- Submarines

def _boat(size, guns_at):
    s = Ship.__new__(Ship)
    s.f, s.far = Afloat(ship(rowlock=(0.2, 0.1), crew_at=(0, 0.3, 0.06), crew_size=0.17, sail_at=(0, 0.3, 0), guns=list(guns_at)), size * SIZE), geometry.FAR
    s.f.broadside, s.f.painted = True, PAINT
    return s


def _volume(s, field, low, high, triangles, paint, step=0.010): s.f.sculpt(mesh(field, low, high, triangles // 4 if s.far else triangles, step), paint, bones='hull', material=PAINT)


def _raked(z, rows):
    """The stem leans forward"""
    end = rows[-1][0]
    return z - 0.16 * max(0.0, (z - end + 0.45) / 0.45) ** 2


def type_vii():
    """Pressure hull with saddle tanks, slatted deck with rows of flood holes, 8.8 cm gun, tower with its open bridge and gun platform, wires from bow to stern"""
    grey, dark = (0.42, 0.46, 0.48), (0.20, 0.22, 0.24)
    s = _boat(1.10, ((0.30, 0.45),))
    s.color, s.coat = grey, painted(grey, 8.0, 1.0)
    def paint(p, n):
        out, low = s.coat(p, n), np.clip((WATER + 0.030 - p[:, 1]) / 0.012, 0, 1)[:, None]
        return out * (1 - low) + np.array(dark) * low
    body = melt(0.03, chain([(0, 0.030, -1.12, 0.020, 0.040), (0, 0.020, -0.85, 0.060, 0.070), (0, 0.010, -0.40, 0.092, 0.095), (0, 0.010, 0.35, 0.092, 0.095), (0, 0.025, 0.80, 0.062, 0.080), (0, 0.050, 0.98, 0.020, 0.070)]), *(ell((k * 0.082, 0.010, -0.02), 0.048, 0.062, 0.60) for k in (-1, 1)))
    _volume(s, body, (-0.16, -0.11, -1.20), (0.16, 0.16, 1.20), 3400, paint, 0.0085)
    # Casing with the net cutter at the stem
    deck = [(-1.12, 0.010, 0.118), (-0.80, 0.040, 0.128), (-0.35, 0.052, 0.134), (0.35, 0.054, 0.140), (0.80, 0.040, 0.152), (1.12, 0.014, 0.170), (1.20, 0.004, 0.176)]
    rows = deck if s.far else _dense(deck)
    s.put(outward(skin([[(-w, 0.05, _raked(z, rows)), (-w, y, z), (w, y, z), (w, 0.05, _raked(z, rows))] for z, w, y in rows], close=False, caps=False), (0, 0.05, 0)), scale(grey, 0.92))
    s.put(outward(skin([[(-w * 0.86, y + 0.0015, z) for z, w, y in rows], [(w * 0.86, y + 0.0015, z) for z, w, y in rows]], None, False), (0, -9, 0)), (0.24, 0.22, 0.20))
    zs = [r[0] for r in rows]; at = lambda z, i: float(np.interp(z, zs, [r[i] for r in rows]))
    if not s.far:
        for i in range(56): z = -1.02 + 2.04 * i / 55; s.put(box((0, at(z, 2) + 0.0022, z), at(z, 1) * 1.66, 0.0016, 0.012), (0.33, 0.30, 0.26))
        for k in (-1, 1):
            for i in range(44):
                z = -0.98 + 2.0 * i / 43; s.put(box((k * (at(z, 1) + 0.0004), at(z, 2) - 0.018, z), 0.003, 0.007, 0.020), DARK)
        for i in range(5): s.put(box((0, 0.184 + 0.006 * i, 1.185 - 0.016 * i), 0.004, 0.008, 0.010), dark)
    # Tower
    tower = [(-0.035, -0.10), (0.035, -0.10), (0.048, -0.02), (0.048, 0.10), (0.030, 0.165), (0, 0.180), (-0.030, 0.165), (-0.048, 0.10), (-0.048, -0.02)]
    s.shape(tower, [(x * 0.92, z * 0.98) for x, z in tower], 0.13, 0.250, roof=(0.24, 0.22, 0.20))
    rim = [(x * 1.02, z * 1.0 + 0.002) for x, z in tower if z > -0.05]
    rim = sorted(rim, key=lambda p: atan2(p[0], p[1] - 0.03))
    for a, b in zip(rim, rim[1:]):
        q = [(a[0], 0.248, a[1]), (b[0], 0.248, b[1]), (b[0] * 1.06, 0.288, b[1] * 1.02), (a[0] * 1.06, 0.288, a[1] * 1.02)]
        s.put(_two_sided([(q[0], q[1], q[2]), (q[0], q[2], q[3])]))
    s.put(tube((0, 0.236, -0.155), (0, 0.241, -0.155), 0.052, 0.052, 8 if s.far else 18), (0.24, 0.22, 0.20)); s.put(tube((0, 0.14, -0.155), (0, 0.236, -0.155), 0.012, 0.012, 7))
    ring = [(0.052 * sin(a), 0, -0.155 - 0.052 * cos(a)) for a in np.linspace(-2.2, 2.2, 13)]
    s.rail([(x, 0.241, z) for x, _, z in ring], 0.022, scale(grey, 0.8))
    s.fine(tube((0, 0.241, -0.155), (0, 0.268, -0.155), 0.008, 0.004, 8), GUNMETAL); s.fine(tube((0, 0.270, -0.140), (0, 0.292, -0.215), 0.0030, 0.0020, 6), GUNMETAL); s.fine(box((0, 0.272, -0.135), 0.010, 0.014, 0.024), GUNMETAL)
    for z, h, r in ((0.045, 0.385, 0.0052), (0.0, 0.350, 0.0060)): s.put(tube((0, 0.24, z), (0, h, z), r, r * 0.8, 5 if s.far else 8), (0.30, 0.31, 0.32)); s.fine(ball((0, h, z), r * 1.1, r * 1.2, r * 1.1, 7, 4), GLASS)
    s.fine(tube((0.028, 0.25, 0.07), (0.028, 0.305, 0.07), 0.0030, 0.0030, 5)); s.fine(moved(plate(ring_points(0.016, 0.016, 12), 0.003), multiply(translation((0.028, 0.315, 0.07)), rotation(0, 40, 0))), scale(grey, 0.8))
    for k in (-1, 1): s.put(box((k * 0.0480, 0.205, 0.040), 0.004, 0.046, 0.066), WHITE, NATION1); s.put(box((k * 0.0490, 0.205, 0.040), 0.004, 0.022, 0.030), WHITE, NATION2); s.put(box((k * 0.075, 0.020, -1.02), 0.13, 0.008, 0.070), dark); s.put(box((k * 0.085, 0.015, 0.98), 0.12, 0.008, 0.060), dark)
    s.put(box((0, 0.02, -1.13), 0.008, 0.13, 0.075), dark)
    # Deck gun
    g = 0.40; y = at(g, 2)
    s.put(tube((0, y, g), (0, y + 0.042, g), 0.020, 0.012, 7 if s.far else 12), GUNMETAL); s.put(box((0, y + 0.052, g), 0.024, 0.020, 0.050), GUNMETAL); s.put(tube((0, y + 0.056, g + 0.02), (0, y + 0.070, g + 0.190), 0.0075, 0.0052, 5 if s.far else 9), GUNMETAL); s.fine(tube((0, y + 0.0698, g + 0.186), (0, y + 0.0704, g + 0.194), 0.0070, 0.0070, 8), GUNMETAL); s.fine(tube((-0.016, y + 0.05, g - 0.012), (-0.020, y + 0.05, g - 0.012), 0.012, 0.012, 9), scale(GUNMETAL, 1.3)); guns.muzzle_flash(s.f, (0, y + 0.072, g + 0.20), 0.34)
    for a, b in (((0, 0.292, 0.150), (0, 0.185, 1.15)), ((0.030, 0.285, -0.02), (0.0, 0.130, -1.08)), ((-0.030, 0.285, -0.02), (0.0, 0.130, -1.08))): s.line([a, b], 0.0022, (0.20, 0.20, 0.21))
    s.ensign(-0.205, 0.238, high=0.12, w=0.095, h=0.055, clear=0.30)
    s.hands([(0.022, 0.115, 0.250), (-0.024, 0.090, 0.250), (0.0, 0.140, 0.250), (0.016, -0.180, 0.241), (0.024, 0.36, at(0.36, 2)), (-0.026, 0.38, at(0.38, 2)), (0.0, 0.33, at(0.33, 2))], ((0.20, 0.22, 0.22), (0.30, 0.33, 0.32)))
    return s.finish()


def _patrol(grey, half, beam, deck_y, tower, tower_h, gun, seed, dark=(0.18, 0.20, 0.22), saddle=0.8, extra=None, flat_=1.0, rear=True):
    """Submarine of the 1940s. [half]: half its length, [tower]: (back, front) of the bridge, [gun]: z of the deck gun or None"""
    s = _boat(1.10, ((0.30, 0.45),))
    s.color, s.coat = grey, painted(grey, seed, 0.9)
    def paint(p, n):
        out, low = s.coat(p, n), np.clip((WATER + 0.026 - p[:, 1]) / 0.012, 0, 1)[:, None]
        return out * (1 - low) + np.array(dark) * low
    body = melt(0.03, chain([(0, 0.030, -half, 0.018, 0.036), (0, 0.020, -half * 0.76, 0.055, 0.066), (0, 0.010, -half * 0.36, beam, 0.095), (0, 0.010, half * 0.30, beam, 0.095), (0, 0.025, half * 0.70, beam * 0.70, 0.082), (0, 0.050, half * 0.86, 0.018, 0.066)]),
                *(ell((k * beam * 0.86, 0.010, -0.02), beam * 0.5 * saddle, 0.060 * saddle, half * 0.52) for k in (-1, 1)))
    _volume(s, body, (-0.17, -0.11, -half - 0.08), (0.17, 0.16, half + 0.08), 2600, paint, 0.0090)
    deck = [(-half, 0.012, deck_y - 0.024), (-half * 0.70, 0.044 * flat_, deck_y - 0.010), (-0.30, 0.056 * flat_, deck_y), (0.35, 0.058 * flat_, deck_y + 0.004), (half * 0.72, 0.042 * flat_, deck_y + 0.016), (half, 0.014, deck_y + 0.034), (half + 0.07, 0.004, deck_y + 0.040)]
    rows = deck if s.far else _dense(deck)
    s.put(outward(skin([[(-w, 0.05, _raked(z, rows)), (-w, y, z), (w, y, z), (w, 0.05, _raked(z, rows))] for z, w, y in rows], close=False, caps=False), (0, 0.05, 0)), scale(grey, 0.93)); s.put(outward(skin([[(-w * 0.88, y + 0.0015, z) for z, w, y in rows], [(w * 0.88, y + 0.0015, z) for z, w, y in rows]], None, False), (0, -9, 0)), scale(dark, 1.15))
    zs = [r[0] for r in rows]; at = lambda z, i: float(np.interp(z, zs, [r[i] for r in rows]))
    if not s.far:
        for i in range(44): z = -half * 0.88 + half * 1.76 * i / 43; s.put(box((0, at(z, 2) + 0.0022, z), at(z, 1) * 1.66, 0.0016, 0.013), scale(dark, 1.5))
        for k in (-1, 1):
            for i in range(34): z = -half * 0.84 + half * 1.66 * i / 33; s.put(box((k * (at(z, 1) + 0.0004), at(z, 2) - 0.017, z), 0.003, 0.007, 0.022), DARK)
    y0, a, b = deck_y - 0.01, *tower
    plan = [(-0.030, a), (0.030, a), (0.046, a + 0.05), (0.046, b - 0.07), (0.026, b - 0.010), (-0.026, b - 0.010), (-0.046, b - 0.07), (-0.046, a + 0.05)]
    s.shape(plan, [(x * 0.92, (a + b) / 2 + (z - (a + b) / 2) * 0.97) for x, z in plan], y0, y0 + tower_h, roof=scale(dark, 1.3))
    top = y0 + tower_h
    rim = [(x * 0.95, top, z) for x, z in (plan[2:] if rear else plan[3:7])]
    s.rail(rim, 0.026, scale(grey, 0.95))
    for z, h, r_ in ((b - 0.13, 0.155, 0.0055), (b - 0.17, 0.125, 0.0065)): s.put(tube((0, top, z), (0, top + h, z), r_, r_ * 0.8, 5 if s.far else 8), (0.30, 0.31, 0.32)); s.fine(ball((0, top + h, z), r_ * 1.1, r_ * 1.2, r_ * 1.1, 7, 4), GLASS)
    for k in (-1, 1):
        s.put(box((k * 0.0465, y0 + tower_h * 0.62, (a + b) / 2), 0.004, 0.042, 0.062), WHITE, NATION1); s.put(box((k * 0.0475, y0 + tower_h * 0.62, (a + b) / 2), 0.004, 0.020, 0.028), WHITE, NATION2)
        s.put(box((k * 0.075, 0.020, -half * 0.92), 0.13, 0.008, 0.070), dark); s.put(box((k * 0.085, 0.015, half * 0.86), 0.12, 0.008, 0.060), dark)
    s.put(box((0, 0.02, -half - 0.01), 0.008, 0.13, 0.075), dark)
    if gun is not None:
        d = 1 if gun > b else -1
        y = at(gun, 2)
        s.put(tube((0, y, gun), (0, y + 0.042, gun), 0.020, 0.012, 7 if s.far else 12), GUNMETAL); s.put(box((0, y + 0.052, gun), 0.026, 0.020, 0.052), GUNMETAL); s.put(tube((0, y + 0.056, gun + d * 0.02), (0, y + 0.070, gun + d * 0.205), 0.0080, 0.0055, 5 if s.far else 9), GUNMETAL); guns.muzzle_flash(s.f, (0, y + 0.072, gun + d * 0.21), 0.34, toward=(0, 0.1, d))
    for p, q in (((0, top + 0.03, b), (0, at(half, 2) + 0.012, half)), ((0, top + 0.03, a + 0.02), (0.0, at(-half, 2) + 0.012, -half + 0.03))): s.line([p, q], 0.0022, (0.20, 0.20, 0.21))
    s.ensign(a + 0.005, top, high=0.11, w=0.095, h=0.055, clear=0.30)
    s.hands([(0.020, b - 0.05, top), (-0.020, b - 0.07, top), (0.0, b - 0.035, top)] + ([(0.024, gun - 0.05, at(gun, 2)), (-0.026, gun - 0.03, at(gun, 2))] if gun is not None else []), ((0.20, 0.22, 0.22), (0.30, 0.33, 0.32)))
    if extra: extra(s, at, top)
    return s.finish()


def gato():
    """Gato class: a long flat deck from end to end, periscope shears over an open bridge with guns before and behind"""
    def shears(s, at, top):
        for z in (0.035, 0.085): s.put(tube((0, top, z), (0, top + 0.075, z), 0.013, 0.010, 7 if s.far else 12), s.color); s.put(tube((0, top + 0.07, z), (0, top + 0.150, z), 0.0050, 0.0040, 6), (0.30, 0.31, 0.32))
        s.fine(box((0, top + 0.055, 0.06), 0.018, 0.010, 0.070)); s.flak(0, -0.105, top - 0.028, 180, 1, 0.034, 0.05); s.flak(0, 0.205, top - 0.028, 0, 1, 0.030, 0.05)
        m = multiply(translation((0, top + 0.115, -0.01)), rotation(0, 30, 0)); s.fine(moved(plate(ring_points(0.026, 0.013, 12), 0.003), m), scale(s.color, 0.8))
    return _patrol((0.34, 0.38, 0.42), 1.24, 0.088, 0.150, (-0.07, 0.17), 0.092, -0.34, 21.0, flat_=1.12, extra=shears)


def b1():
    """Type B1: the largest of them, a round hangar runs forward from the tower to a catapult with a floatplane, gun behind the tower"""
    def hangar(s, at, top):
        y = at(0.3, 2)
        s.put(smooth(tube((0, y + 0.030, 0.12), (0, y + 0.030, 0.36), 0.040, 0.038, 9 if s.far else 18)), s.color); s.put(ball((0, y + 0.030, 0.36), 0.038, 0.038, 0.020, 9 if s.far else 16, 5), scale(s.color, 0.92))
        for x in (-0.014, 0.014): s.put(box((x, at(0.66, 2) + 0.006, 0.66), 0.005, 0.010, 0.46), scale(s.color, 0.75))
        s.aircraft(0, 0.62, at(0.62, 2) + 0.030, 0, floats=True, color=(0.26, 0.34, 0.25), size=0.95)
        s.line([(0.040, y, 0.50), (0.048, y + 0.085, 0.58), (0.0, y + 0.105, 0.66)], 0.0040)
    return _patrol((0.27, 0.30, 0.32), 1.30, 0.092, 0.146, (-0.13, 0.15), 0.110, -0.36, 22.0, flat_=1.05, extra=hangar)


def t_class():
    """T class: bulging bow with tubes outside the hull, gun in a raised breastwork before the bridge"""
    def bow(s, at, top):
        s.put(smooth(outward(skin([[(w * cos(2 * pi * i / 12), y + h * sin(2 * pi * i / 12), z) for i in range(12)] for z, y, w, h in ((0.70, 0.120, 0.040, 0.030), (0.90, 0.135, 0.056, 0.048), (1.06, 0.142, 0.046, 0.044), (1.12, 0.142, 0.018, 0.020))]), (0, 0.135, 0.93))), s.color)
        for x in (-0.022, 0.022): s.fine(tube((x, 0.140, 1.080), (x, 0.140, 1.098), 0.012, 0.012, 9), DARK)
        y = at(0.26, 2)
        s.put(tube((0, y, 0.255), (0, y + 0.050, 0.255), 0.052, 0.048, 9 if s.far else 18), s.color); s.put(tube((0, y + 0.050, 0.255), (0, y + 0.082, 0.255), 0.014, 0.010, 8), GUNMETAL); s.put(box((0, y + 0.092, 0.255), 0.040, 0.030, 0.044), scale(s.color, 0.85)); s.put(tube((0, y + 0.094, 0.27), (0, y + 0.106, 0.43), 0.0078, 0.0055, 8), GUNMETAL)
        guns.muzzle_flash(s.f, (0, y + 0.108, 0.44), 0.34)
    return _patrol((0.30, 0.37, 0.40), 1.10, 0.096, 0.136, (-0.10, 0.16), 0.125, None, 23.0, extra=bow)


def stalinets():
    """Soviet S class: high rounded tower with a small gun on its step, 100 mm gun close before it, net cutter"""
    def step(s, at, top):
        s.flak(0, -0.135, top - 0.040, 180, 1, 0.036, 0.09); y = at(1.0, 2)
        for i in range(4): s.fine(box((0, y + 0.022 + 0.007 * i, 1.12 - 0.020 * i), 0.004, 0.009, 0.012), (0.2, 0.2, 0.2))
    return _patrol((0.33, 0.40, 0.40), 1.14, 0.090, 0.136, (-0.08, 0.16), 0.128, 0.32, 24.0, dark=(0.24, 0.14, 0.12), extra=step)


def ohio():
    """Missile submarine: a long black drum with a round nose, the sail far forward with its planes, two rows of twelve hatches on the raised back"""
    black = (0.115, 0.125, 0.140)
    s = _boat(1.12, ((0.30, 0.60),))
    s.color, s.coat = black, painted(black, 9.0, 0.25)
    def paint(p, n):
        out, low = s.coat(p, n), np.clip((WATER + 0.004 - p[:, 1]) / 0.012, 0, 1)[:, None]
        return out * (1 - low) + np.array((0.24, 0.09, 0.08)) * low
    body = chain([(0, 0.010, -1.30, 0.008, 0.008), (0, 0.010, -1.05, 0.055, 0.055), (0, 0.010, -0.65, 0.118, 0.118), (0, 0.010, 0.40, 0.128, 0.128), (0, 0.010, 0.95, 0.122, 0.122), (0, 0.008, 1.16, 0.085, 0.085)])
    back = cut(ell((0, 0.070, -0.18), 0.098, 0.088, 0.80), -1, 0.150)
    _volume(s, melt(0.05, body, back), (-0.16, -0.14, -1.33), (0.16, 0.18, 1.27), 1500, paint)
    # Sail
    sail = [(0.0, 0.300), (0.020, 0.330), (0.034, 0.400), (0.036, 0.470), (0.026, 0.540), (0.0, 0.580), (-0.026, 0.540), (-0.036, 0.470), (-0.034, 0.400), (-0.020, 0.330)]
    s.shape(sail, [(x * 0.92, 0.44 + (z - 0.44) * 0.96) for x, z in sail], 0.120, 0.315)
    for k in (-1, 1):
        s.put(box((k * 0.090, 0.250, 0.455), 0.120, 0.009, 0.075)); s.put(box((k * 0.0362, 0.205, 0.460), 0.004, 0.046, 0.060), WHITE, NATION1); s.put(box((k * 0.0370, 0.205, 0.460), 0.004, 0.022, 0.028), WHITE, NATION2)
        for i in range(12):
            z = 0.215 - 0.076 * i
            s.put(tube((k * 0.034, 0.146, z), (k * 0.034, 0.1570, z), 0.0275, 0.0260, 7 if s.far else 16), scale(black, 1.9)); s.fine(tube((k * 0.034, 0.1570, z), (k * 0.034, 0.1588, z), 0.0200, 0.0195, 14), scale(black, 1.25)); s.fine(box((k * 0.062, 0.150, z), 0.012, 0.006, 0.012), scale(black, 1.7))
        s.put(box((k * 0.110, 0.010, -1.09), 0.170, 0.010, 0.080)); s.put(box((k * 0.195, 0.020, -1.09), 0.008, 0.080, 0.085)); s.line([(k * 0.074, 0.1475, 0.26), (k * 0.074, 0.1475, -0.68)], 0.0020, (0.55, 0.56, 0.54))
    s.put(outward(skin([[(x, 0.0, z) for x, z in ((0.007, -1.03), (0.007, -1.17), (-0.007, -1.17), (-0.007, -1.03))], [(x, 0.215, z) for x, z in ((0.004, -1.08), (0.004, -1.165), (-0.004, -1.165), (-0.004, -1.08))]]), (0, 0.1, -1.1))); s.put(outward(skin([[(x, 0.180, z) for x, z in ((0.0070, -1.070), (0.0070, -1.168), (-0.0070, -1.168), (-0.0070, -1.070))], [(x, 0.217, z) for x, z in ((0.0052, -1.078), (0.0052, -1.166), (-0.0052, -1.166), (-0.0052, -1.078))]]), (0, 0.2, -1.11)), WHITE, NATION1)
    for z, h, r in ((0.500, 0.400, 0.0062), (0.470, 0.430, 0.0048), (0.430, 0.380, 0.0070), (0.400, 0.360, 0.0045)): s.put(tube((0, 0.31, z), (0, h, z), r, r * 0.85, 5 if s.far else 8), (0.36, 0.38, 0.40))
    # Seven curved blades just showing in the wash
    for i in range(7): s.fine(moved(box((0, 0.034, 0), 0.016, 0.060, 0.004), multiply(translation((0, 0.010, -1.31)), multiply(rotation(0, 0, 360 * i / 7), rotation(0, 34, 0)))), Metal((0.52, 0.40, 0.18)))
    s.hands([(0.012, 0.535, 0.315), (-0.012, 0.525, 0.315)], ((0.16, 0.20, 0.30),)); s.ensign(0.370, 0.315, high=0.10, w=0.075, h=0.045, clear=0.26)
    x, z = 0.034, -0.013
    s.f.put('flash', tube((x, 0.50, z), (x, 0.80, z), 0.022, 0.022, 10), (0.90, 0.90, 0.88)); s.f.put('flash', tube((x, 0.70, z), (x, 0.72, z), 0.0225, 0.0225, 10), WHITE, NATION1); s.f.put('flash', ball((x, 0.80, z), 0.022, 0.050, 0.022, 10, 6), (0.90, 0.90, 0.88)); s.f.put('flash', tube((x, 0.50, z), (x, 0.17, z), 0.036, 0.0, 8), guns.FIRE)
    for dx, y, r in ((0.05, 0.21, 0.075), (-0.05, 0.19, 0.085), (0.0, 0.17, 0.095)): s.f.put('flash', ball((x + dx, y, z), r, r * 0.7, r, 8, 5), guns.SMOKE)
    return s.finish()

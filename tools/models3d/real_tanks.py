"""
Tanks of the realistic style. Hulls and turrets are volumes (sculpt.py) between planes with rounded edges: sharp for rolled plate, soft for castings.
Proportions follow the dimensions in Wikipedia's articles (see REFERENCES.md): about 0.36 of the real size for the Second World War, 0.32 for the larger ones since.
The front is +z, the right-hand side of the crew is -x.
"""
import geometry
from math import atan2, cos, pi, sin, tan, radians
import numpy as np
import guns
from figure import NATION1, NATION2, PLAIN
from geometry import Metal, ball, box, moved, multiply, plate, ring_points, rotation, scale, smooth, translation, tube
from guns import GUNMETAL, IRON
from kit import WHITE, WOOD
from sculpt import Mesh, cut, ell, melt, mesh, waves
from vehicles import OLIVE, RUBBER, RUSSIAN, SAND, Tank

STEEL, GLASS, DARK = Metal((0.26, 0.25, 0.24)), Metal((0.16, 0.24, 0.30)), (0.07, 0.07, 0.07)
CANVAS, LEATHER = (0.47, 0.43, 0.31), (0.30, 0.22, 0.14)
DUST = np.array((0.56, 0.49, 0.37))


def from_afar(name):
    """The tank with the same shape and paint and little on it, for the mesh that is seen from afar. Thinning out the detailed one tears it to pieces."""
    level = geometry.LEVEL
    geometry.set_level(0)
    geometry.FAR = True
    try: return globals()[name]()[0].finish()
    finally:
        geometry.FAR = False
        geometry.set_level(level)


# --- Volumes between planes

def slab(planes, r=0.012):
    """What lies behind all planes, given as (nx, ny, nz, distance), with edges rounded by [r]"""
    a = np.array(planes, float)
    n, d = a[:, :3], a[:, 3]
    def f(p):
        q = p @ n.T - d
        over = np.maximum(q + r, 0)
        return np.where(over.any(axis=1), np.linalg.norm(over, axis=1) - r, q.max(axis=1))
    return f


def _outward(points):
    """Unit normals and distances of the edges of a convex outline"""
    middle, out = np.mean(points, axis=0), []
    for a, b in zip(points, points[1:] + points[:1]):
        n = np.array((b[1] - a[1], a[0] - b[0]), float)
        n /= np.linalg.norm(n)
        if n @ (np.array(a) - middle) < 0: n = -n
        out.append((n, float(n @ np.array(a))))
    return out


def prism(profile, half, lean=0.0, y0=0.0, r=0.012, x=0.0):
    """A side view, convex, points (z, y), across the width. The sides are [half] apart at height [y0] and [lean] degrees off the vertical."""
    planes = [(0, n[1], n[0], d) for n, d in _outward(profile)]
    c, s = cos(radians(lean)), sin(radians(lean))
    return slab(planes + [(k * c, s, 0, c * half + s * y0 + k * c * x) for k in (-1, 1)], r)


def tower(plan, low, high, lean=0.0, r=0.012, roof=0.0, beak=0.0):
    """
    A plan view, convex, points (x, z), between two heights. [lean]: degrees that the walls lean inwards, one number or one for each edge.
    [roof]: how much lower the roof is per metre towards the front. [beak]: the walls that face forwards are pointed like an arrow, this many degrees.
    """
    planes = [(0, -1, 0, -low), (0, cos(atan2(roof, 1)), sin(atan2(roof, 1)), cos(atan2(roof, 1)) * high)]
    for i, (n, d) in enumerate(_outward(plan)):
        if beak and n[1] > 0.25:
            middle = low + (high - low) * 0.42
            c, s = cos(radians(beak)), sin(radians(beak))
            planes += [(n[0] * c, k * s, n[1] * c, d * c + k * s * middle) for k in (-1, 1)]
            continue
        a = radians(lean[i] if isinstance(lean, (list, tuple)) else lean)
        planes.append((n[0] * cos(a), sin(a), n[1] * cos(a), d * cos(a) + sin(a) * low))
    return slab(planes, r)


def rod(a, b, r):
    a, b = np.array(a, float), np.array(b, float)
    def f(p):
        t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
        return np.linalg.norm(p - a - t[:, None] * (b - a), axis=1) - r
    return f


def _mirrored(plan): return plan + [(-x, z) for x, z in reversed(plan)]


# --- Paint

def coat(color, camouflage=(), seed=0.0, wear=1.0):
    """Faded, streaked by rain and dusty paint. [camouflage]: colours, each with the share it covers, from -1 (all) to 1 (none), and the size of its patches"""
    def f(p, n):
        out = np.repeat(np.array([color], float), len(p), 0)
        for i, (other, level, size) in enumerate(camouflage):
            m = np.clip((waves(p / size * 0.36, seed + 5.3 * i + 1) - level) / 0.05, 0, 1)[:, None]
            out = out * (1 - m) + np.array(other) * m
        up, side = np.clip(n[:, 1], 0, 1), 1 - np.abs(n[:, 1])
        fade = 1 + wear * (0.09 * waves(p * 0.5, seed) + 0.05 * waves(p * 2.2, seed + 3) + 0.10 * up)
        run = np.stack((p[:, 0] * 2.6, p[:, 1] * 0.25, p[:, 2] * 2.6), 1)
        fade *= 1 - wear * 0.13 * side * np.clip(waves(run, seed + 7), 0, 1)
        out *= fade[:, None]
        dust = (wear * (0.10 * up * np.clip(waves(p * 0.8, seed + 9) + 0.5, 0, 1) + 0.16 * np.exp(-np.clip(p[:, 1], 0, None) / 0.16)))[:, None]
        return out * (1 - dust) + DUST * dust
    return f


def _finer(made, longest):
    """Halves the longest edges, so that patches of paint have an outline on flat plates too"""
    points, normals, triangles = made.points.tolist(), made.normals.tolist(), [tuple(t) for t in made.triangles]
    def length(a, b): return sum((points[a][k] - points[b][k]) ** 2 for k in range(3))
    for _ in range(12):
        middle = {}
        for t in triangles:
            size, a, b = max((length(t[i], t[(i + 1) % 3]), t[i], t[(i + 1) % 3]) for i in range(3))
            if size > longest ** 2: middle[min(a, b), max(a, b)] = None
        if not middle: break
        for a, b in middle:
            middle[a, b] = len(points)
            points.append([(points[a][k] + points[b][k]) / 2 for k in range(3)])
            n = np.array(normals[a]) + np.array(normals[b])
            normals.append((n / max(np.linalg.norm(n), 1e-9)).tolist())
        def split(t):
            edges = [(length(t[i], t[(i + 1) % 3]), i) for i in range(3) if (min(t[i], t[(i + 1) % 3]), max(t[i], t[(i + 1) % 3])) in middle]
            if not edges: return [t]
            i = max(edges)[1]
            a, b, c = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
            m = middle[min(a, b), max(a, b)]
            return split((a, m, c)) + split((m, b, c))
        triangles = [piece for t in triangles for piece in split(t)]
    return Mesh(np.array(points), np.array(normals), np.array(triangles))


# --- Running gear

def _taut(circles):
    """The track around wheels (z, y, radius): the outline of all, from the back along the ground"""
    points = sorted({(round(z + r * cos(2 * pi * i / 28), 4), round(y + r * sin(2 * pi * i / 28), 4)) for z, y, r in circles for i in range(28)})
    def half(row):
        chain = []
        for p in row:
            while len(chain) > 1 and (chain[-1][0] - chain[-2][0]) * (p[1] - chain[-2][1]) - (chain[-1][1] - chain[-2][1]) * (p[0] - chain[-2][0]) <= 0: chain.pop()
            chain.append(p)
        return chain[:-1]
    return half(points) + half(points[::-1])


class RealTank(Tank):
    """[wheel]: kind of road wheel. [front_wheel], [back_wheel]: sprocket and idler as (z, y, radius); [driven]: which has teeth."""
    def __init__(self, axles, r, half, track, front_wheel, back_wheel, color, muzzle, turret, wheel='dish', driven='front', rollers=(), camouflage=(), size=0.86, pitch=0.078, **rig):
        self.kind, self.ends, self.driven, self.rollers, self.pitch = wheel, (front_wheel, back_wheel), driven, rollers, pitch
        self.coat = coat(color, camouflage, seed=len(axles) + color[0] * 9)
        self.plain, self.patched = coat(color, seed=2.0), bool(camouflage)
        top = max(front_wheel[1] + front_wheel[2], back_wheel[1] + back_wheel[2])
        super().__init__(axles, r, half, track, front_wheel[0] + front_wheel[2], back_wheel[0] - back_wheel[2], top, color, size, muzzle, turret, **rig)
        self.deck = None
        if geometry.FAR:
            # Small things are left out
            put = self.f.put
            def larger(bone, solid, *a, **k):
                points = np.array([p for triangle in solid for p, _ in triangle])
                if bone in ('flash', 'smoke') or len(points) and np.sort(np.ptp(points, axis=0))[1] > 0.052: put(bone, solid, *a, **k)
            self.f.put = larger

    def fittings(self): pass  # each has its own

    def armour(self, field, low, high, triangles, step=0.012, bone='hull', paint=None):
        far = geometry.FAR
        made = mesh(field, low, high, max(60, triangles // 6) if far else triangles, step)
        if self.patched and not paint: made = _finer(made, 0.36 if far else 0.19)
        self.f.sculpt(made, paint or self.coat, bones=bone, material=2)

    def tur(self, solid, color=None, team=PLAIN): self.f.put('turret', solid, color or self.color, team)

    def _tracks(self):
        r, w, gap = self.r, self.track / 2, 0.022
        front, back = self.ends
        path = _taut([(z, r + gap, r + gap * 0.6) for z in self.axles] + [(z, y, q + gap * 0.5) for z, y, q in self.ends])
        for s in (-1, 1):
            x = s * self.half
            if geometry.FAR: self._belt(path, x, w)
            along = 0.0
            for (z0, y0), (z1, y1) in zip(path, path[1:] + path[:1]):
                length = ((z1 - z0) ** 2 + (y1 - y0) ** 2) ** 0.5
                if length < 1e-6 or geometry.FAR: continue
                turn = atan2(-(y1 - y0), z1 - z0) * 180 / pi
                d = (self.pitch - along) % self.pitch
                while d < length:
                    at = multiply(translation((x, y0 + (y1 - y0) * d / length, z0 + (z1 - z0) * d / length)), rotation(turn, 0, 0))
                    self.put(moved(box((0, 0.004, 0), w * 2.0, 0.011, self.pitch * 0.90), at), STEEL)
                    self.put(moved(box((0, -0.007, 0), w * 1.86, 0.0115, self.pitch * 0.34), at), scale(STEEL, 1.3))
                    d += self.pitch
                along = (along + length) % self.pitch
            for i, z in enumerate(self.axles): self._wheel(f'axle{i}', s, x - s * w * 0.5 * (self.interleaved and i % 2), z, r + gap, r, w * (0.62 if self.interleaved else 0.92))
            for (z, y, q), toothed in ((front, self.driven == 'front'), (back, self.driven == 'back')): self._end(s, x, z, y, q, w, toothed)
            for z, y, q in self.rollers: self.put(tube((x - s * w * 0.5, y, z), (x + s * w * 0.7, y, z), q, q, 12), scale(self.color, 0.7))
        return self

    def _belt(self, path, x, w):
        """The whole track in one strip, with every other link lighter"""
        ring = np.array(path + path[:1])
        along = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))))
        count = int(along[-1] / 0.115) // 2 * 2
        at = np.linspace(0, along[-1], count + 1)
        z, y = np.interp(at, along, ring[:, 0]), np.interp(at, along, ring[:, 1])
        middle_z, middle_y = (z.max() + z.min()) / 2, (y.max() + y.min()) / 2
        inner_z, inner_y = z - np.sign(z - middle_z) * np.minimum(0.03, abs(z - middle_z)), y - np.sign(y - middle_y) * 0.03
        light, dark = [], []
        for i in range(count):
            j = i + 1
            a, b, c, d = (x - w, y[i], z[i]), (x + w, y[i], z[i]), (x + w, y[j], z[j]), (x - w, y[j], z[j])
            out = (0, z[i] - z[j], y[j] - y[i])
            n = tuple(np.array(out) / max(np.linalg.norm(out), 1e-9))
            (light if i % 2 else dark).extend([((a, n), (b, n), (c, n)), ((a, n), (c, n), (d, n))])
            for e in (-1, 1):
                p = [(x + e * w, y[i], z[i]), (x + e * w, y[j], z[j]), (x + e * w, inner_y[j], inner_z[j]), (x + e * w, inner_y[i], inner_z[i])]
                m = (e, 0, 0)
                dark.extend([((p[0], m), (p[1], m), (p[2], m)), ((p[0], m), (p[2], m), (p[3], m))])
        self.put(light, (0.36, 0.34, 0.31)); self.put(dark, (0.15, 0.145, 0.14))

    def _wheel(self, bone, s, x, z, y, r, w):
        if geometry.FAR:
            self.f.put(bone, tube((x - s * w * 0.9, y, z), (x + s * w * 0.98, y, z), r, r, 8, caps=False), RUBBER)
            self.f.put(bone, tube((x + s * w * 0.98, y, z), (x + s * w * 0.99, y, z), r, r * 0.72, 8, caps=False), RUBBER)
            self.f.put(bone, tube((x + s * w * 0.99, y, z), (x + s * w * 1.10, y, z), r * 0.72, r * 0.20, 8), self.color)
            return
        put, c, dark = (lambda solid, color: self.f.put(bone, solid, color)), self.color, scale(self.color, 0.45)
        across = lambda a, b, r0, r1, n=9, **k: tube((x + s * w * a, y, z), (x + s * w * b, y, z), r * r0, r * r1, n, **k)
        spots = lambda count, at, size, out, color, shift=0.0: [put(ball((x + s * w * out, y + r * at * sin(2 * pi * (k + shift) / count), z + r * at * cos(2 * pi * (k + shift) / count)), r * size * 0.45, r * size, r * size, 4, 3), color) for k in range(count)]
        rim = {'dish': 0.80, 'christie': 0.84, 'bogie': 0.74, 'modern': 0.76, 'small': 0.70}[self.kind]
        put(smooth(across(-0.92, 0.88, 1, 1, caps=False) + across(0.88, 1.0, 1, 0.94, caps=False)) + across(1.0, 1.0001, 0.94, rim, caps=False), RUBBER)
        put(across(-0.92, -0.921, 0.99, 0.2), RUBBER)
        # The face lies back from the rim, a cone out to the hub
        put(across(1.0, 1.03, rim, rim * 0.93, caps=False), scale(c, 1.08))
        put(across(1.03, 0.62, rim * 0.93, rim * 0.78, caps=False), scale(c, 0.86))
        if self.kind == 'bogie':
            put(across(0.62, 0.63, rim * 0.78, 0.2), dark)
            for k in range(6):
                a = 2 * pi * k / 6
                put(tube((x + s * w * 0.95, y + r * 0.20 * sin(a), z + r * 0.20 * cos(a)), (x + s * w * 0.80, y + r * rim * 0.86 * sin(a), z + r * rim * 0.86 * cos(a)), r * 0.13, r * 0.09, 4, caps=False), c)
        else: put(across(0.62, 0.86, rim * 0.78, 0.30, caps=False), scale(c, 0.95))
        put(across(0.80, 1.18, 0.27, 0.22, 6), c)
        put(across(1.18, 1.26, 0.14, 0.11, 5), dark)
        if self.kind == 'dish': spots(10, rim * 0.965, 0.055, 1.02, scale(c, 0.65)); spots(6, 0.40, 0.06, 0.82, dark)
        if self.kind == 'christie': spots(6, 0.54, 0.13, 0.74, DARK); spots(6, 0.36, 0.05, 0.86, dark, 0.5)
        if self.kind == 'modern': spots(10, 0.40, 0.055, 0.82, dark)

    def _end(self, s, x, z, y, q, w, toothed):
        if geometry.FAR: return self.put(tube((x + s * w * 0.3, y, z), (x + s * w * 0.9, y, z), q * 0.82, q * 0.70, 8), scale(self.color, 0.85))
        c = scale(self.color, 0.85)
        for a, b, r0, r1 in ((0.55, 0.80, 0.80, 0.80), (0.80, 0.86, 0.62, 0.40)): self.put(tube((x + s * w * a, y, z), (x + s * w * b, y, z), q * r0, q * r1, 9), c)
        self.put(tube((x - s * w * 0.8, y, z), (x - s * w * 0.55, y, z), q * 0.80, q * 0.80, 9), c)
        self.put(tube((x - s * w * 0.8, y, z), (x + s * w * 0.8, y, z), q * 0.42, q * 0.42, 5), scale(c, 0.6))
        self.put(tube((x + s * w * 0.84, y, z), (x + s * w * 1.05, y, z), q * 0.24, q * 0.18, 5), c)
        for k in range(8): self.put(ball((x + s * w * 0.82, y + q * 0.56 * sin(pi * k / 4), z + q * 0.56 * cos(pi * k / 4)), q * 0.05, q * 0.10, q * 0.10, 4, 3), scale(c, 0.35 if toothed else 0.6))
        if toothed:
            for k in range(14):
                a = pi * k / 7
                for side in (-0.68, 0.68): self.put(moved(box((0, q * 0.88, 0), w * 0.16, q * 0.20, q * 0.16), multiply(translation((x + side * w, y, z)), rotation(a * 180 / pi, 0, 0))), STEEL)

    # --- Things on the outside

    def barrel(self, start, r, brake=None, extractor=None, sleeve=False, taper=0.80):
        """[brake]: two baffles, how much wider than the barrel. [extractor]: share of the length where the bulge of a modern gun sits."""
        x, y, z = self.muzzle
        put, long = (lambda a, b, r0, r1, c, n=16: self.f.put('barrel', tube((x, y, a), (x, y, b), r0, r1, n), c)), z - start
        paint = scale(self.color, 0.94)
        put(start, start + long * 0.30, r * 1.22, r * 1.10, paint)
        put(start + long * 0.30, z - 0.01, r, r * taper, paint)
        if sleeve:
            for q in (0.32, 0.50, 0.66, 0.82): put(start + long * q, start + long * q + 0.014, r * 1.10, r * 1.10, scale(self.color, 0.72))
        if extractor:
            a = start + long * extractor
            put(a, a + 0.03, r * 1.0, r * 1.46, paint); put(a + 0.03, a + 0.17, r * 1.46, r * 1.46, scale(self.color, 0.88)); put(a + 0.17, a + 0.20, r * 1.46, r * 1.0, paint)
        if brake:
            for a, b in ((0.150, 0.125), (0.092, 0.066), (0.026, 0.0)): put(z - a, z - b, r * brake * 0.94, r * brake, scale(self.color, 0.80))
            self.f.put('barrel', box((x, y, z - 0.075), r * 1.0, r * brake * 1.75, 0.13), scale(self.color, 0.72))
        else: put(z - 0.026, z, r * taper * 1.12, r * taper * 1.12, scale(self.color, 0.82))
        if not geometry.FAR: put(z - 0.001, z + 0.003, r * 0.58, r * 0.58, (0.02, 0.02, 0.02), 12)
        guns.muzzle_flash(self.f, self.muzzle, 1.0)

    def hatch(self, x, y, z, r=0.075, bone='hull', scope=True):
        self.f.put(bone, tube((x, y - 0.01, z), (x, y + 0.012, z), r, r * 0.95, 16), scale(self.color, 0.90))
        self.f.put(bone, tube((x, y + 0.010, z), (x, y + 0.022, z), r * 0.84, r * 0.74, 16), scale(self.color, 1.05))
        self.f.put(bone, box((x, y + 0.026, z - r * 0.4), r * 0.6, 0.008, 0.010), scale(self.color, 0.6))
        if scope: self.f.put(bone, box((x, y + 0.018, z + r * 1.05), r * 0.5, 0.030, 0.026), scale(self.color, 0.7)); self.f.put(bone, box((x, y + 0.020, z + r * 1.05 + 0.014), r * 0.4, 0.018, 0.004), GLASS)

    def heavy_gun(self, x, y, z, length=0.36, shield=False, tilt=6):
        """Machine gun on a pintle: receiver, grips, ammunition box, slotted barrel"""
        at = lambda solid: moved(solid, multiply(translation((x, y + 0.085, z)), rotation(-tilt, 0, 0)))
        self.tur(tube((x, y - 0.01, z), (x, y + 0.08, z), 0.013, 0.010, 8), GUNMETAL)
        for solid, c in ((box((0, 0, -0.02), 0.030, 0.042, 0.15), GUNMETAL), (box((0.036, -0.004, 0.0), 0.040, 0.045, 0.060), (0.30, 0.33, 0.20)), (tube((0, 0.004, 0.05), (0, 0.004, length * 0.62), 0.014, 0.013, 10), GUNMETAL),
                         (tube((0, 0.004, length * 0.62), (0, 0.004, length), 0.008, 0.007, 8), GUNMETAL), (tube((-0.02, 0.0, -0.105), (0.02, 0.0, -0.105), 0.006, 0.006, 6), GUNMETAL)): self.tur(at(solid), c)
        if shield: self.tur(at(plate([(-0.09, -0.05), (0.09, -0.05), (0.10, 0.06), (-0.10, 0.06)], 0.008)), self.color)

    def lamp(self, x, y, z, r=0.030, bone='hull', guard=False):
        self.f.put(bone, tube((x, y, z - 0.045), (x, y, z), r * 0.7, r, 12), scale(self.color, 0.9))
        self.f.put(bone, tube((x, y, z - 0.001), (x, y, z + 0.004), r * 0.86, r * 0.80, 12), Metal((0.86, 0.86, 0.80)))
        if guard:
            for d in (-1, 1): self.wire([(x + d * r * 1.5, y - r * 1.4, z + 0.01), (x + d * r * 1.5, y + r * 1.1, z + 0.03), (x + d * r * 1.5, y + r * 1.5, z - 0.05)], 0.0045)

    def wire(self, points, r=0.006, color=None, bone='hull'):
        if geometry.FAR: points = points[::3] + points[-1:] if len(points) > 9 else points
        for a, b in zip(points, points[1:]): self.f.put(bone, tube(a, b, r, r, 6, caps=False), color or scale(self.color, 0.75))

    def aerial(self, x, y, z, tall=0.62):
        self.tur(tube((x, y - 0.02, z), (x, y + 0.045, z), 0.014, 0.010, 8), scale(self.color, 0.5))
        self.tur(tube((x, y + 0.04, z), (x * 1.1, y + tall, z - 0.09), 0.0042, 0.0018, 4), GUNMETAL)

    def roll(self, a, b, r=0.055, color=WHITE, team=NATION1, bone='turret'):
        """Rolled tarpaulin with two straps"""
        self.f.put(bone, tube(a, b, r, r, 14), color, team)
        for t in (0.22, 0.78):
            p, q = [a[i] + (b[i] - a[i]) * (t - 0.02) for i in range(3)], [a[i] + (b[i] - a[i]) * (t + 0.02) for i in range(3)]
            self.f.put(bone, tube(tuple(p), tuple(q), r * 1.06, r * 1.06, 14, caps=False), LEATHER)

    def packs(self, places, bone='turret'):
        """Rucksacks and boxes: (x, y, z, width, height, depth)"""
        for i, (x, y, z, w, h, d) in enumerate(places): self.f.put(bone, box((x, y, z), w, h, d), scale((CANVAS, (0.36, 0.38, 0.26), (0.42, 0.33, 0.22))[i % 3], 1.0))

    def tools(self, x, y, z, long=0.42):
        """Shovel, axe and a crowbar lashed to the side"""
        for d, r, c in ((0.0, 0.0085, WOOD), (0.030, 0.0085, WOOD), (0.056, 0.0055, IRON)): self.put(tube((x + d, y, z), (x + d, y, z + long), r, r, 6), c)
        flat = lambda outline, dx, dz: self.put(moved(plate(outline, 0.008), multiply(translation((x + dx, y, z + dz)), rotation(90, 0, 0))), IRON)
        flat([(-0.034, 0), (0.034, 0), (0.038, 0.09), (0, 0.115), (-0.038, 0.09)], 0.0, long); flat([(-0.012, 0), (0.050, -0.012), (0.050, 0.052), (-0.012, 0.040)], 0.030, -0.03)

    def cable(self, x, y, z0, z1):
        """Tow rope with an eye at each end"""
        points = [(x + 0.012 * sin(5 * t), y, z0 + (z1 - z0) * t) for t in np.linspace(0, 1, 9)]
        self.wire(points, 0.0085, STEEL)
        for z in (z0, z1): self.put(tube((x - 0.018, y, z), (x + 0.018, y, z), 0.020, 0.020, 8), STEEL)

    def grille(self, x, y, z, w, d, bars=7):
        if geometry.FAR: return self.put(box((x, y + 0.004, z), w, 0.016, d), scale(self.color, 0.55))
        self.put(box((x, y, z), w, 0.010, d), DARK)
        for i in range(bars): self.put(box((x, y + 0.008, z - d / 2 + d * (i + 0.5) / bars), w, 0.010, d / bars * 0.45), scale(self.color, 0.85))

    def bolts(self, points, r=0.008, bone='hull', color=None):
        for p in points: self.f.put(bone, ball(p, r, r, r, 4, 3), color or scale(self.color, 0.72))

    def launchers(self, x, y, z, count=4, step=0.045, out=36):
        """Smoke grenade launchers on both sides of the turret"""
        for s in (-1, 1):
            for i in range(count):
                row = i % 2
                p = (s * x, y + 0.034 * row, z - step * (i // 2))
                self.tur(tube(p, (p[0] + s * 0.055 * sin(radians(out)), p[1] + 0.024, p[2] + 0.055 * cos(radians(out))), 0.015, 0.016, 8), scale(self.color, 0.6))

    def emblem(self, x, y, z, r=0.07, star=False, cross=False, lean=0.0, turn=0.0, bone='turret'):
        """The nation's mark on both sides"""
        for s in (-1, 1):
            at = lambda solid, out: self.f.put(bone, moved(solid, multiply(multiply(translation((s * (x + out), y, z)), rotation(0, 90 * s + turn * s, 0)), rotation(-lean, 0, 0))), WHITE, team)
            if cross:
                for w, h, team, out in ((r * 2, r * 0.70, NATION1, 0), (r * 0.70, r * 2, NATION1, 0), (r * 1.7, r * 0.34, NATION2, 0.004), (r * 0.34, r * 1.7, NATION2, 0.004)): at(box((0, 0, 0), w, h, 0.006), out)
                continue
            team = NATION1
            at(plate(ring_points(r, r, 16), 0.006), 0)
            team = PLAIN if star else NATION2
            points = [(r * 0.92 * cos(pi / 2 + pi * i / 5) * (1 if i % 2 == 0 else 0.40), r * 0.92 * sin(pi / 2 + pi * i / 5) * (1 if i % 2 == 0 else 0.40)) for i in range(10)] if star else ring_points(r * 0.55, r * 0.55, 12)
            at(plate(points, 0.006), 0.004)

    def skirts(self, x, low, high, z0, z1, panels=6, nation=2, color=None, thick=0.016):
        """Side plates hung over the track. One carries the nation's colour."""
        if geometry.FAR:
            for s in (-1, 1): self.put(box((s * x, (low + high) / 2, (z0 + z1) / 2), thick, high - low, z1 - z0), color or self.color)
        long = (z1 - z0) / panels
        for s in (-1, 1):
            for i in range(panels):
                z = z0 + long * (i + 0.5)
                if not geometry.FAR: self.put(box((s * x, (low + high) / 2, z), thick, high - low, long - 0.008), scale(color or self.color, 0.97 + 0.05 * (i % 2)))
                if i == nation: self.put(box((s * (x + thick / 2 + 0.002), (low + high) / 2 + 0.01, z), 0.004, (high - low) * 0.50, long * 0.70), WHITE, NATION1)
                self.bolts([(s * (x + thick / 2), high - 0.025, z + d * long * 0.32) for d in (-1, 1)], 0.0065)


# --- Second World War

def sherman():
    """M4A1: hull cast in one rounded piece, tall; three bogies of two wheels a side, each with its own roller; short 75 mm in a wide mantlet"""
    t = RealTank([-0.62, -0.42, -0.10, 0.10, 0.42, 0.62], 0.092, 0.385, 0.165, (0.90, 0.270, 0.125), (-0.92, 0.235, 0.115), OLIVE, (0, 0.845, 1.02), (0, 0.72, 0.04), 'bogie',
                 rollers=[(z, 0.352, 0.030) for z in (-0.52, 0.0, 0.52)], camouflage=(((0.25, 0.26, 0.17), 0.42, 0.9),))
    t.armour(prism([(-0.99, 0.32), (-0.90, 0.15), (0.80, 0.15), (0.90, 0.30), (0.80, 0.46), (-0.99, 0.46)], 0.290), (-0.32, 0.12, -1.02), (0.32, 0.48, 0.95), 260, 0.016)
    # The nose: cover of the gears, bolted together from three pieces
    t.armour(prism([(0.55, 0.14), (0.88, 0.13), (1.02, 0.20), (1.035, 0.32), (0.90, 0.46), (0.55, 0.46)], 0.292, r=0.085), (-0.31, 0.10, 0.52), (0.31, 0.48, 1.06), 420)
    for x in (-0.10, 0.10):
        t.put(tube((x - 0.011, 0.285, 0.875), (x + 0.011, 0.285, 0.875), 0.166, 0.166, 20), t.color)
        t.bolts([(x, 0.285 + 0.166 * sin(a), 0.875 + 0.166 * cos(a)) for a in np.linspace(-0.9, 0.9, 6)], 0.009)
    # Upper hull
    shell = melt(0.07, prism([(-1.02, 0.42), (0.93, 0.42), (0.58, 0.735), (-0.72, 0.735), (-1.02, 0.64)], 0.468, 4, 0.42, 0.095), *(ell((s * 0.19, 0.690, 0.555), 0.11, 0.070, 0.13) for s in (-1, 1)))
    t.armour(shell, (-0.50, 0.38, -1.06), (0.50, 0.80, 0.98), 1500)
    for s in (-1, 1): t.hatch(s * 0.19, 0.750, 0.52, 0.070)
    t.put(ball((-0.24, 0.590, 0.735), 0.060, 0.060, 0.055, 12, 7), t.color); t.put(tube((-0.24, 0.595, 0.77), (-0.24, 0.605, 0.93), 0.013, 0.010, 8), GUNMETAL)
    for s in (-1, 1): t.lamp(s * 0.36, 0.560, 0.80, 0.030, guard=True)
    # Spare links on the glacis
    slope = multiply(translation((0.08, 0.565, 0.785)), rotation(-42 + 90, 0, 0))
    for i in range(4): t.put(moved(box((-0.02 + 0.062 * i, 0, 0.004), 0.052, 0.13, 0.020), slope), STEEL)
    # Bogies: a bracket on the hull between two arms with a volute spring
    for z in (-0.52, 0.0, 0.52):
        for s in (-1, 1):
            t.put(box((s * 0.372, 0.265, z), 0.095, 0.150, 0.095), scale(t.color, 0.90))
            for d in (-1, 1): t.put(tube((s * 0.40, 0.200, z), (s * 0.40, 0.114, z + d * 0.10), 0.030, 0.022, 8), scale(t.color, 0.82))
            t.put(tube((s * 0.385, 0.335, z + 0.05), (s * 0.385, 0.352, z), 0.018, 0.014, 6), t.color)
    # Turret, cast, with a bustle for the radio
    top = cut(melt(0.10, ell((0, 0.800, 0.04), 0.315, 0.215, 0.345), ell((0, 0.850, -0.27), 0.230, 0.110, 0.210)), 0.728, 0.972)
    t.armour(top, (-0.34, 0.70, -0.52), (0.34, 1.0, 0.42), 900, bone='turret')
    t.tur(tube((0, 0.71, 0.04), (0, 0.735, 0.04), 0.285, 0.285, 24), scale(t.color, 0.6))
    t.armour(melt(0.03, ell((0, 0.845, 0.355), 0.200, 0.098, 0.075), rod((0, 0.845, 0.36), (0, 0.845, 0.50), 0.050)), (-0.22, 0.73, 0.26), (0.22, 0.96, 0.58), 260, bone='barrel')
    t.barrel(0.48, 0.034)
    t.f.put('barrel', tube((-0.12, 0.845, 0.40), (-0.12, 0.845, 0.52), 0.011, 0.009, 7), GUNMETAL)
    t.hatch(-0.12, 0.972, -0.06, 0.100, 'turret'); t.hatch(0.14, 0.968, -0.02, 0.066, 'turret')
    t.heavy_gun(-0.12, 0.985, -0.17, 0.42); t.aerial(0.17, 0.955, -0.34)
    t.emblem(0.472, 0.575, 0.00, 0.105, star=True, lean=4, bone='hull')
    t.roll((-0.30, 0.785, -0.80), (0.30, 0.785, -0.80), 0.058, bone='hull'); t.packs([(-0.25, 0.775, -0.66, 0.20, 0.09, 0.12), (0.02, 0.770, -0.66, 0.16, 0.08, 0.13), (0.27, 0.785, -0.66, 0.18, 0.11, 0.12)], 'hull')
    t.tools(0.30, 0.752, -0.36, 0.44); t.cable(-0.40, 0.725, -0.55, 0.40)
    return t.finish()


def panther():
    """Panther G: one long sloping front, sloped sides, eight overlapping wheels, long 75 mm with a double muzzle brake in a mantlet like a drum"""
    green, brown = (0.33, 0.38, 0.22), (0.40, 0.25, 0.15)
    t = RealTank([-0.80 + 0.2286 * i for i in range(8)], 0.155, 0.478, 0.215, (1.03, 0.335, 0.135), (-1.05, 0.270, 0.120), SAND, (0, 0.825, 1.84), (0, 0.71, -0.02), 'dish', interleaved=True, recoil=0.16,
                 camouflage=((green, 0.15, 0.85), (brown, 0.38, 0.75)))
    t.armour(prism([(-1.06, 0.45), (-1.00, 0.16), (0.96, 0.16), (1.16, 0.40), (1.12, 0.46)], 0.355), (-0.38, 0.13, -1.12), (0.38, 0.48, 1.20), 260, 0.016)
    t.armour(prism([(-1.13, 0.405), (1.19, 0.405), (0.77, 0.705), (-1.24, 0.705)], 0.570, 29, 0.405, 0.010), (-0.60, 0.38, -1.27), (0.60, 0.73, 1.22), 2000, 0.013)
    # Aprons over the upper wheels, some bent or gone
    for s in (-1, 1):
        for i in range(6):
            if s > 0 and i == 4: continue
            t.put(moved(box((0, -0.075, 0), 0.010, 0.150, 0.315), multiply(translation((s * 0.592, 0.425, -0.86 + 0.325 * i)), rotation(0, 0, s * (3 + 4 * (i % 3 == 1))))), scale((SAND, green, SAND)[i % 3], 0.95))
        t.put(box((s * 0.480, 0.480, 1.08), 0.215, 0.012, 0.26), t.color)
    front = lambda x, up: multiply(translation((x, 0.405 + 0.300 * up, 1.19 - 0.42 * up)), rotation(-54.5, 0, 0))
    t.put(moved(ball((0, 0, 0.0), 0.075, 0.075, 0.055, 14, 7), front(-0.20, 0.52)), SAND); t.put(tube((-0.20, 0.575, 0.99), (-0.20, 0.590, 1.12), 0.013, 0.010, 8), GUNMETAL)
    t.lamp(0.42, 0.520, 1.10, 0.034)
    for s in (-1, 1): t.hatch(s * 0.20, 0.708, 0.62, 0.075)
    # Turret, narrow in front
    plan = _mirrored([(0.225, 0.40), (0.345, 0.08), (0.345, -0.36), (0.270, -0.52)])
    t.armour(tower(plan, 0.725, 0.985, [25, 22, 20, 25, 20, 22, 25, 12], 0.010, 0.05), (-0.40, 0.70, -0.56), (0.40, 1.02, 0.45), 1000, bone='turret')
    t.tur(tube((0, 0.70, -0.02), (0, 0.73, -0.02), 0.300, 0.300, 24), scale(t.color, 0.6))
    drum = rod((-0.5, 0.835, 0.375), (0.5, 0.835, 0.375), 0.100)
    t.armour(lambda p: np.maximum(drum(p), np.abs(p[:, 0]) - 0.215), (-0.24, 0.72, 0.25), (0.24, 0.95, 0.50), 300, bone='barrel')
    t.barrel(0.46, 0.032, brake=1.85, taper=0.84)
    t.f.put('barrel', tube((-0.13, 0.85, 0.46), (-0.13, 0.85, 0.54), 0.012, 0.010, 8), GUNMETAL)
    # Cupola with periscopes under hoods
    t.tur(tube((0.13, 0.96, -0.22), (0.13, 1.055, -0.22), 0.098, 0.090, 20), scale(SAND, 0.95)); t.hatch(0.13, 1.055, -0.22, 0.070, 'turret', scope=False)
    for k in range(7):
        a = 2 * pi * k / 7
        t.tur(moved(box((0, 0, 0.100), 0.050, 0.034, 0.030), multiply(translation((0.13, 1.020, -0.22)), rotation(0, a * 180 / pi, 0))), scale(SAND, 0.8)); t.tur(moved(box((0, 0, 0.117), 0.036, 0.018, 0.004), multiply(translation((0.13, 1.018, -0.22)), rotation(0, a * 180 / pi, 0))), GLASS)
    t.emblem(0.318, 0.860, -0.14, 0.072, cross=True, lean=20); t.aerial(-0.18, 0.975, -0.40)
    # Exhausts, bins and jack at the back, grilles on the deck
    for s in (-1, 1):
        t.put(tube((s * 0.085, 0.45, -1.20), (s * 0.085, 0.70, -1.28), 0.032, 0.030, 10), (0.34, 0.22, 0.16)); t.put(box((s * 0.265, 0.565, -1.235), 0.20, 0.20, 0.10), scale(SAND, 0.92))
        t.grille(s * 0.24, 0.708, -0.72, 0.20, 0.20); t.put(tube((s * 0.24, 0.70, -1.02), (s * 0.24, 0.716, -1.02), 0.090, 0.090, 18), scale(SAND, 0.6))
    t.roll((-0.32, 0.758, -0.90), (0.32, 0.758, -0.90), 0.050, bone='hull')
    t.tools(0.440, 0.66, -0.30, 0.46); t.cable(-0.452, 0.63, -0.75, 0.45)
    for i in range(3): t.put(moved(box((0, 0, 0), 0.020, 0.13, 0.060), multiply(translation((-0.475, 0.590, 0.30 + 0.07 * i)), rotation(0, 0, 29))), STEEL)
    return t.finish()


def t34():
    """T-34-85: every plate sloped, five large wheels with the track lying on them, cast turret far forward, fuel drums along the sides"""
    t = RealTank([-0.72, -0.36, 0.0, 0.36, 0.72], 0.158, 0.445, 0.180, (0.99, 0.290, 0.120), (-1.00, 0.265, 0.125), RUSSIAN, (0, 0.805, 1.76), (0, 0.67, 0.16), 'christie', driven='back',
                 camouflage=(((0.22, 0.29, 0.18), 0.40, 1.1),))
    t.armour(prism([(-1.02, 0.40), (-0.90, 0.16), (0.92, 0.16), (1.12, 0.39), (1.08, 0.44)], 0.345), (-0.37, 0.13, -1.06), (0.37, 0.46, 1.15), 260, 0.016)
    t.armour(prism([(-1.12, 0.385), (1.13, 0.385), (0.64, 0.665), (-0.84, 0.665)], 0.535, 40, 0.385, 0.012), (-0.57, 0.36, -1.15), (0.57, 0.69, 1.16), 1500, 0.013)
    for s in (-1, 1):
        t.put(box((s * 0.448, 0.392, 0.0), 0.190, 0.012, 2.06), t.color)
        t.put(moved(box((0, 0, 0.06), 0.190, 0.012, 0.14), multiply(translation((s * 0.448, 0.392, 1.02)), rotation(34, 0, 0))), t.color)
        for z in (-0.40, 0.14, 0.50): t.wire([(s * 0.44, 0.52, z), (s * 0.465, 0.53, z), (s * 0.465, 0.53, z + 0.18), (s * 0.44, 0.52, z + 0.18)], 0.0065)
    front = lambda x, up: multiply(translation((x, 0.385 + 0.280 * up, 1.13 - 0.49 * up)), rotation(-60, 0, 0))
    t.put(moved(box((0, 0, 0.008), 0.190, 0.200, 0.030), front(0.14, 0.62)), scale(t.color, 1.05))
    for d in (-0.045, 0.045): t.put(moved(box((d, 0.070, 0.028), 0.050, 0.030, 0.022), front(0.14, 0.62)), scale(t.color, 0.7))
    t.put(moved(ball((0, 0, 0.0), 0.078, 0.078, 0.065, 14, 7), front(-0.165, 0.58)), t.color); t.put(tube((-0.165, 0.570, 0.90), (-0.165, 0.582, 1.04), 0.014, 0.011, 8), GUNMETAL)
    t.lamp(0.36, 0.545, 0.86, 0.032)
    for s in (-1, 1): t.put(tube((s * 0.17, 0.35, 1.13), (s * 0.17, 0.35, 1.17), 0.030, 0.030, 8), STEEL)
    for z in (-0.22, -0.60):
        t.put(tube((-0.492, 0.500, z - 0.165), (-0.492, 0.500, z + 0.165), 0.078, 0.078, 18), scale(t.color, 0.92))
        for d in (-0.09, 0.09): t.put(tube((-0.492, 0.500, z + d - 0.008), (-0.492, 0.500, z + d + 0.008), 0.081, 0.081, 18, caps=False), scale(t.color, 0.6))
    t.put(tube((0.492, 0.500, -0.565), (0.492, 0.500, -0.235), 0.078, 0.078, 18), scale(t.color, 0.92))
    # Turret with the seam of its casting
    plan = _mirrored([(0.17, 0.60), (0.325, 0.36), (0.345, 0.02), (0.250, -0.30), (0.17, -0.34)])
    body = melt(0.05, tower(plan, 0.690, 0.945, [16, 18, 16, 14, 12, 14, 16, 18, 16, 20], 0.045, 0.04), ell((0, 0.80, 0.50), 0.20, 0.10, 0.14))
    t.armour(body, (-0.40, 0.66, -0.40), (0.40, 0.98, 0.68), 1100, bone='turret')
    t.tur(tube((0, 0.655, 0.14), (0, 0.70, 0.14), 0.300, 0.300, 24), scale(t.color, 0.6))
    t.armour(melt(0.04, ell((0, 0.805, 0.60), 0.150, 0.100, 0.095), rod((0, 0.805, 0.62), (0, 0.805, 0.76), 0.056)), (-0.18, 0.69, 0.48), (0.18, 0.92, 0.84), 260, bone='barrel')
    t.barrel(0.74, 0.034, taper=0.86)
    t.tur(tube((0.13, 0.92, 0.04), (0.13, 0.990, 0.04), 0.092, 0.088, 18), scale(t.color, 0.95)); t.hatch(0.13, 0.990, 0.04, 0.070, 'turret'); t.hatch(-0.14, 0.940, 0.06, 0.066, 'turret')
    for x in (-0.07, 0.07): t.tur(ball((x, 0.945, -0.17), 0.050, 0.034, 0.050, 12, 6), t.color)
    for s in (-1, 1): t.wire([(s * 0.300, 0.87, 0.30), (s * 0.325, 0.88, 0.30), (s * 0.335, 0.88, -0.02), (s * 0.310, 0.87, -0.02)], 0.0065, bone='turret')
    t.emblem(0.318, 0.800, 0.10, 0.068, star=False, lean=15); t.aerial(0.20, 0.935, -0.14)
    t.roll((-0.27, 0.715, -0.50), (0.27, 0.715, -0.50), 0.050, bone='hull'); t.packs([(0.18, 0.705, -0.38, 0.16, 0.07, 0.11)], 'hull')
    t.grille(0, 0.672, -0.68, 0.46, 0.16, 6)
    for s in (-1, 1): t.put(tube((s * 0.17, 0.53, -1.00), (s * 0.17, 0.52, -1.10), 0.042, 0.038, 12), (0.30, 0.20, 0.15))
    t.cable(0.30, 0.660, -0.30, 0.45)
    return t.finish()


def churchill():
    """Churchill VII: tracks right round two long panniers that reach out ahead of the driver, eleven little bogies a side, boxes for the air, square turret"""
    color = (0.29, 0.33, 0.21)
    t = RealTank([-0.86 + 0.172 * i for i in range(11)], 0.058, 0.462, 0.180, (1.075, 0.365, 0.180), (-1.075, 0.345, 0.165), color, (0, 0.785, 1.12), (0, 0.66, 0.10), 'small', driven='back',
                 camouflage=(((0.17, 0.18, 0.14), 0.36, 1.2),), pitch=0.090)
    t.armour(prism([(-1.12, 0.52), (-1.02, 0.15), (0.94, 0.15), (1.06, 0.30), (0.80, 0.46), (0.74, 0.56), (-1.10, 0.56)], 0.366), (-0.39, 0.12, -1.16), (0.39, 0.58, 1.10), 420, 0.016)
    # Panniers: plates between the runs of the track, with an escape door
    for s in (-1, 1):
        t.armour(prism([(-1.05, 0.20), (-0.95, 0.140), (0.95, 0.140), (1.08, 0.22), (1.10, 0.44), (0.96, 0.505), (-1.02, 0.485)], 0.040, x=s * 0.498, r=0.008), (s * 0.498 - 0.06, 0.10, -1.14), (s * 0.498 + 0.06, 0.54, 1.16), 260)
        t.put(box((s * 0.541, 0.335, 0.30), 0.016, 0.200, 0.200), scale(color, 1.08)); t.put(tube((s * 0.545, 0.335, 0.30), (s * 0.556, 0.335, 0.30), 0.045, 0.040, 14), scale(color, 0.8))
        t.bolts([(s * 0.538, y, z) for y in (0.175, 0.465) for z in np.linspace(-0.88, 0.88, 9)], 0.009)
        # Air intakes, shared by the engine
        t.put(box((s * 0.520, 0.520, -0.42), 0.110, 0.180, 0.300), color)
        for k in range(5): t.put(box((s * 0.577, 0.455 + 0.032 * k, -0.42), 0.006, 0.013, 0.250), DARK)
        t.put(box((s * 0.462, 0.568, 0.12), 0.180, 0.012, 1.30), color)
    # The upper hull ends in an upright front plate
    t.armour(prism([(-0.62, 0.52), (0.755, 0.42), (0.755, 0.645), (-0.55, 0.645)], 0.370), (-0.40, 0.39, -0.66), (0.40, 0.67, 0.79), 420, 0.013)
    t.put(tube((0.17, 0.555, 0.75), (0.17, 0.555, 0.785), 0.078, 0.072, 18), scale(color, 1.06)); t.put(box((0.17, 0.555, 0.790), 0.080, 0.018, 0.008), DARK)
    t.put(ball((-0.17, 0.550, 0.765), 0.062, 0.062, 0.045, 14, 7), color); t.put(tube((-0.17, 0.550, 0.79), (-0.17, 0.552, 0.91), 0.013, 0.013, 8), GUNMETAL)
    t.bolts([(x, y, 0.757) for y in (0.450, 0.625) for x in np.linspace(-0.33, 0.33, 9)], 0.009)
    for s in (-1, 1): t.lamp(s * 0.30, 0.47, 0.80, 0.028)
    for s in (-1, 1): t.hatch(s * 0.18, 0.648, 0.60, 0.068)
    plan = _mirrored([(0.285, 0.44), (0.350, 0.30), (0.350, -0.12), (0.255, -0.30)])
    t.armour(tower(plan, 0.665, 0.895, [2, 3, 3, 6, 3, 3, 2, 3], 0.026, 0.02), (-0.38, 0.64, -0.34), (0.38, 0.93, 0.48), 900, bone='turret')
    t.tur(tube((0, 0.64, 0.10), (0, 0.67, 0.10), 0.310, 0.310, 24), scale(color, 0.6))
    # Gun in a slot of the front plate
    t.tur(box((0, 0.785, 0.440), 0.250, 0.165, 0.016), DARK); t.f.put('barrel', box((0, 0.785, 0.445), 0.200, 0.140, 0.040), scale(color, 1.05))
    t.f.put('barrel', tube((0, 0.785, 0.45), (0, 0.785, 0.56), 0.058, 0.046, 16), color)
    t.barrel(0.54, 0.033, brake=1.65)
    t.f.put('barrel', tube((-0.075, 0.80, 0.45), (-0.075, 0.80, 0.54), 0.012, 0.012, 8), GUNMETAL)
    t.tur(tube((-0.14, 0.88, -0.04), (-0.14, 0.945, -0.04), 0.095, 0.088, 18), scale(color, 0.96)); t.hatch(-0.14, 0.945, -0.04, 0.070, 'turret'); t.hatch(0.15, 0.893, 0.00, 0.070, 'turret')
    t.emblem(0.352, 0.775, 0.12, 0.078); t.aerial(0.20, 0.89, -0.20); t.aerial(-0.20, 0.89, -0.22, 0.45)
    t.tur(box((0, 0.785, -0.355), 0.42, 0.150, 0.120), scale(color, 0.95)); t.roll((-0.23, 0.893, -0.350), (0.23, 0.893, -0.350), 0.042)
    for s in (-1, 1): t.grille(s * 0.17, 0.566, -0.80, 0.26, 0.24, 8)
    t.packs([(-0.20, 0.61, -0.99, 0.24, 0.10, 0.13), (0.15, 0.60, -1.00, 0.18, 0.08, 0.12)], 'hull'); t.cable(0.44, 0.580, -0.30, 0.62)
    return t.finish()


def char_b1():
    """Char B1 bis: high track run round flat sides with a door, sixteen small wheels, 75 mm howitzer low in the hull, small cast turret with a 47 mm"""
    green, brown, ochre = (0.33, 0.39, 0.25), (0.37, 0.25, 0.16), (0.63, 0.53, 0.32)
    t = RealTank([-0.77 + 0.22 * i for i in range(8)], 0.055, 0.415, 0.165, (1.00, 0.430, 0.200), (-1.00, 0.400, 0.185), green, (0.0, 0.955, 0.74), (0, 0.83, 0.16), 'small', driven='back',
                 camouflage=((brown, 0.10, 1.25), (ochre, 0.46, 1.0)), pitch=0.092)
    t.armour(prism([(-1.08, 0.52), (-0.98, 0.15), (0.92, 0.15), (1.10, 0.36), (0.98, 0.56), (0.62, 0.810), (-0.26, 0.810), (-1.08, 0.64)], 0.334), (-0.36, 0.12, -1.12), (0.36, 0.84, 1.14), 1100, 0.014)
    for s in (-1, 1):
        t.armour(prism([(-1.08, 0.26), (-0.98, 0.150), (0.94, 0.150), (1.09, 0.28), (1.10, 0.46), (0.98, 0.560), (-1.02, 0.535)], 0.034, x=s * 0.460, r=0.008), (s * 0.460 - 0.06, 0.11, -1.12), (s * 0.460 + 0.06, 0.60, 1.14), 420)
        t.bolts([(s * 0.494, y, z) for y in (0.185, 0.500) for z in np.linspace(-0.90, 0.90, 10)], 0.008)
        t.put(box((s * 0.415, 0.640, 0.0), 0.165, 0.012, 1.40), green)
        for z in (-0.62, 0.62): t.put(box((s * 0.496, 0.34, z), 0.006, 0.30, 0.012), DARK)
    t.put(box((-0.496, 0.350, 0.22), 0.014, 0.290, 0.230), scale(brown, 1.1)); t.put(box((-0.505, 0.35, 0.13), 0.010, 0.014, 0.050), IRON)
    t.grille(0.40, 0.655, -0.35, 0.14, 0.36, 9)
    # Howitzer to the right of the driver, who sits in a box of his own
    t.put(ball((-0.135, 0.490, 0.960), 0.105, 0.115, 0.115, 16, 9), green); t.put(tube((-0.135, 0.492, 1.02), (-0.135, 0.505, 1.24), 0.054, 0.048, 16), scale(green, 0.92))
    t.put(tube((-0.135, 0.505, 1.22), (-0.135, 0.507, 1.27), 0.057, 0.057, 16), scale(green, 0.85)); t.put(tube((-0.135, 0.507, 1.269), (-0.135, 0.507, 1.273), 0.036, 0.036, 12), (0.02, 0.02, 0.02))
    t.armour(prism([(0.40, 0.60), (0.86, 0.60), (0.80, 0.800), (0.52, 0.845), (0.40, 0.845)], 0.120, x=0.165, r=0.030), (0.02, 0.57, 0.36), (0.31, 0.88, 0.90), 300)
    t.put(box((0.165, 0.735, 0.828), 0.110, 0.050, 0.020), scale(green, 0.8)); t.put(box((0.165, 0.735, 0.841), 0.080, 0.010, 0.006), DARK)
    for s in (-1, 1): t.lamp(s * 0.26, 0.575, 1.01, 0.034)
    t.put(tube((0.25, 0.33, 1.08), (0.25, 0.33, 1.13), 0.028, 0.028, 8), STEEL); t.put(tube((-0.25, 0.30, 1.05), (-0.25, 0.30, 1.11), 0.028, 0.028, 8), STEEL)
    dome = melt(0.05, tower([(0.245 * cos(a), 0.16 + 0.265 * sin(a)) for a in np.linspace(0, 2 * pi, 10, endpoint=False)], 0.835, 1.060, 13, 0.055), ell((0, 0.94, 0.38), 0.13, 0.085, 0.07))
    t.armour(dome, (-0.28, 0.80, -0.14), (0.28, 1.09, 0.48), 800, bone='turret')
    t.tur(tube((0, 0.80, 0.16), (0, 0.84, 0.16), 0.225, 0.225, 24), scale(green, 0.6))
    t.armour(melt(0.03, ell((0, 0.955, 0.42), 0.085, 0.066, 0.055), rod((0, 0.955, 0.42), (0, 0.955, 0.50), 0.036)), (-0.11, 0.87, 0.34), (0.11, 1.04, 0.56), 160, bone='barrel')
    t.barrel(0.49, 0.024)
    t.f.put('barrel', tube((-0.075, 0.95, 0.42), (-0.075, 0.95, 0.52), 0.011, 0.011, 8), GUNMETAL)
    t.armour(cut(ell((0, 1.055, 0.13), 0.112, 0.090, 0.112), 1.03), (-0.13, 1.01, 0.0), (0.13, 1.17, 0.26), 160, bone='turret', paint=t.plain)
    for a in (-0.9, 0, 0.9): t.tur(moved(box((0, 0, 0.108), 0.045, 0.014, 0.012), multiply(translation((0, 1.080, 0.13)), rotation(0, a * 57, 0))), DARK)
    t.emblem(0.238, 0.930, 0.08, 0.066, lean=13, turn=-4); t.aerial(0.13, 1.03, -0.02)
    t.roll((-0.28, 0.775, -0.62), (0.28, 0.775, -0.62), 0.050, bone='hull'); t.packs([(-0.18, 0.765, -0.78, 0.22, 0.09, 0.14), (0.14, 0.755, -0.78, 0.20, 0.08, 0.14)], 'hull')
    for s in (-1, 1): t.put(tube((s * 0.22, 0.700, -1.02), (s * 0.22, 0.755, -0.62), 0.032, 0.032, 10), (0.32, 0.21, 0.15))
    t.cable(-0.40, 0.655, -0.55, 0.50)
    return t.finish()


def chi_ha():
    """Type 97 Chi-Ha: small and riveted, railing aerial round the turret, stubby 57 mm, six wheels of which four hang in pairs, brown and green with a yellow band"""
    earth, green, brown = (0.60, 0.51, 0.31), (0.32, 0.37, 0.20), (0.40, 0.26, 0.15)
    t = RealTank([-0.64, -0.375, -0.125, 0.125, 0.375, 0.64], 0.112, 0.405, 0.135, (0.90, 0.330, 0.120), (-0.92, 0.275, 0.115), earth, (-0.05, 0.800, 0.72), (-0.05, 0.69, 0.10), 'dish',
                 rollers=[(z, 0.385, 0.028) for z in (-0.42, 0.0, 0.42)], camouflage=((green, 0.05, 1.0), (brown, 0.34, 0.9)), size=0.92)
    t.armour(prism([(-1.00, 0.46), (-0.90, 0.15), (0.84, 0.15), (1.02, 0.32), (0.96, 0.42), (0.62, 0.52), (-0.98, 0.58)], 0.330), (-0.35, 0.12, -1.04), (0.35, 0.60, 1.05), 520, 0.015)
    # Casemate, with a rounded front plate for the driver and the bow gun
    t.armour(prism([(-0.60, 0.46), (0.62, 0.46), (0.53, 0.690), (-0.52, 0.690)], 0.440, 22, 0.46, 0.014), (-0.47, 0.43, -0.63), (0.47, 0.72, 0.65), 1000, 0.012)
    t.armour(prism([(-1.00, 0.46), (-0.50, 0.46), (-0.50, 0.665), (-0.97, 0.590)], 0.335, 8, 0.46, 0.012), (-0.36, 0.43, -1.03), (0.36, 0.70, -0.46), 300)
    for s in (-1, 1):
        t.put(box((s * 0.405, 0.452, 0.0), 0.140, 0.010, 1.86), earth)
        t.put(tube((s * 0.400, 0.520, -0.92), (s * 0.400, 0.520, -0.62), 0.052, 0.052, 14), (0.36, 0.24, 0.16))
        for k in range(5): t.put(tube((s * 0.400, 0.520, -0.89 + 0.055 * k), (s * 0.400, 0.520, -0.875 + 0.055 * k), 0.056, 0.056, 14, caps=False), (0.24, 0.17, 0.12))
        # Arms and the slanting springs between the paired wheels
        for z in (-0.25, 0.25): t.put(tube((s * 0.440, 0.140, z - 0.12), (s * 0.440, 0.215, z), 0.020, 0.024, 8), scale(earth, 0.8)); t.put(tube((s * 0.440, 0.140, z + 0.12), (s * 0.440, 0.215, z), 0.020, 0.024, 8), scale(earth, 0.8))
        t.put(tube((s * 0.440, 0.225, -0.20), (s * 0.440, 0.225, 0.20), 0.026, 0.026, 10), scale(earth, 0.9))
        t.bolts([(s * (0.443 - 0.095 * u), 0.475 + 0.205 * u, z) for u in (0.0, 1.0) for z in np.linspace(-0.50, 0.50, 9)], 0.0085)
    t.bolts([(x, 0.478, 0.622) for x in np.linspace(-0.38, 0.38, 9)] + [(x, 0.672, 0.545) for x in np.linspace(-0.28, 0.28, 7)] + [(x, 0.375, 0.990) for x in np.linspace(-0.28, 0.28, 8)], 0.0085)
    t.put(ball((0.17, 0.585, 0.575), 0.060, 0.060, 0.055, 12, 7), earth); t.put(tube((0.17, 0.585, 0.61), (0.17, 0.588, 0.74), 0.013, 0.010, 8), GUNMETAL)
    t.put(box((-0.15, 0.600, 0.575), 0.170, 0.090, 0.020), scale(earth, 1.05)); t.put(box((-0.15, 0.605, 0.588), 0.090, 0.012, 0.006), DARK)
    t.lamp(0.0, 0.50, 0.90, 0.036)
    # Turret on the right
    x0 = -0.05
    round_ = [(x0 + 0.262 * cos(a), 0.10 + 0.285 * sin(a)) for a in np.linspace(0, 2 * pi, 14, endpoint=False)]
    t.armour(tower(round_, 0.700, 0.900, 7, 0.014), (x0 - 0.29, 0.68, -0.21), (x0 + 0.29, 0.92, 0.41), 800, bone='turret')
    t.bolts([(x0 + 0.262 * cos(a), 0.722, 0.10 + 0.285 * sin(a)) for a in np.linspace(0, 2 * pi, 18, endpoint=False)], 0.008, 'turret')
    t.armour(melt(0.025, ell((x0, 0.800, 0.385), 0.095, 0.070, 0.055), rod((x0, 0.80, 0.39), (x0, 0.80, 0.47), 0.040)), (x0 - 0.12, 0.71, 0.30), (x0 + 0.12, 0.89, 0.53), 160, bone='barrel')
    t.barrel(0.45, 0.030)
    t.tur(tube((x0 + 0.10, 0.88, 0.02), (x0 + 0.10, 0.950, 0.02), 0.088, 0.080, 18), scale(earth, 0.95)); t.hatch(x0 + 0.10, 0.950, 0.02, 0.062, 'turret'); t.hatch(x0 - 0.12, 0.900, 0.08, 0.060, 'turret')
    t.tur(ball((x0 - 0.10, 0.800, -0.165), 0.045, 0.045, 0.040, 10, 6), earth); t.tur(tube((x0 - 0.10, 0.80, -0.19), (x0 - 0.11, 0.80, -0.31), 0.011, 0.009, 7), GUNMETAL)
    ring = [(x0 + 0.315 * cos(a), 0.990, 0.10 + 0.330 * sin(a)) for a in np.linspace(0, 2 * pi, 25)]
    t.wire(ring, 0.014 if geometry.FAR else 0.0105, scale(green, 0.8), 'turret')
    for k in range(0, 24, 4): t.wire([ring[k], (x0 + 0.235 * cos(2 * pi * k / 24), 0.880, 0.10 + 0.255 * sin(2 * pi * k / 24))], 0.0075, scale(green, 0.8), 'turret')
    t.emblem(0.247, 0.800, 0.02, 0.062, lean=7)
    t.roll((-0.27, 0.690, -0.72), (0.27, 0.690, -0.72), 0.048, bone='hull'); t.packs([(0.15, 0.665, -0.86, 0.18, 0.08, 0.12)], 'hull')
    t.tools(0.375, 0.472, 0.22, 0.38)
    return t.finish()


# --- After 1945: low and wide, long smooth guns, skirts over the tracks

def _modern(color, z=1.86, wheels=7, y=0.590, turret=(0, 0.48, 0.0), reach=0.82, r=0.108, camouflage=(), **more):
    return RealTank([-reach + 2 * reach * i / (wheels - 1) for i in range(wheels)], r, 0.480, 0.195, (reach + 0.215, 0.245, 0.095), (-reach - 0.215, 0.250, 0.105), color, (0, y, z), turret, 'modern', driven='back',
                    camouflage=camouflage, size=0.88, recoil=0.15, pitch=0.070, **more)


def _hull(t, front, back, deck, nose=0.30, start=0.52, tail=0.15, half=0.585, triangles=900):
    """The glacis is nearly flat: from the nose at the very front up to the deck at [start]"""
    t.armour(prism([(back + 0.06, deck - 0.08), (back + tail, 0.150), (front - 0.34, 0.150), (front - 0.01, nose), (front - 0.10, nose + 0.05), (back + 0.06, nose + 0.05)], 0.375), (-0.40, 0.12, back - 0.02), (0.40, deck, front + 0.03), 320, 0.016)
    t.armour(prism([(back, deck), (back + 0.03, nose + 0.055), (front - 0.02, nose + 0.010), (front, nose + 0.040), (start, deck)], half, r=0.010), (-half - 0.03, nose - 0.02, back - 0.03), (half + 0.03, deck + 0.02, front + 0.03), triangles, 0.013)
    for s in (-1, 1): t.put(box((s * 0.480, nose + 0.005, front - 0.10), 0.200, 0.012, 0.17), scale(RUBBER, 1.3))


def _modern_lamps(t, x, y, z):
    for s in (-1, 1):
        for d in (0, 0.062): t.lamp(s * (x + d), y, z, 0.024)
        t.wire([(s * (x - 0.04), y - 0.03, z + 0.01), (s * (x - 0.04), y + 0.045, z + 0.01), (s * (x + 0.10), y + 0.045, z + 0.01), (s * (x + 0.10), y - 0.03, z + 0.01)], 0.005)


def abrams():
    """M1A2: wide flat turret with angled cheeks and a rack round its long back, hull hardly higher than the tracks, seven wheels"""
    t = _modern(SAND, 1.86, 7)
    _hull(t, 1.26, -1.26, 0.455, 0.300, 0.56)
    t.skirts(0.592, 0.175, 0.440, -1.12, 1.12, 7, nation=2)
    _modern_lamps(t, 0.33, 0.415, 1.08); t.hatch(0, 0.458, 0.66, 0.085)
    plan = _mirrored([(0.165, 0.56), (0.500, 0.30), (0.530, 0.10), (0.530, -0.56), (0.470, -0.62)])
    t.armour(tower(plan, 0.480, 0.715, [22, 18, 12, 10, 10, 10, 12, 18, 22, 30], 0.010, 0.035), (-0.56, 0.45, -0.66), (0.56, 0.74, 0.60), 1100, bone='turret')
    t.tur(tube((0, 0.44, 0), (0, 0.49, 0), 0.34, 0.34, 26), scale(SAND, 0.6))
    t.armour(prism([(0.40, 0.505), (0.64, 0.525), (0.62, 0.665), (0.40, 0.690)], 0.165, r=0.020), (-0.19, 0.48, 0.37), (0.19, 0.71, 0.67), 200, bone='barrel')
    t.barrel(0.62, 0.036, extractor=0.42, sleeve=True)
    t.f.put('barrel', tube((-0.10, 0.60, 0.62), (-0.10, 0.60, 0.68), 0.014, 0.012, 8), GUNMETAL)
    # On the roof: gunner's sight, commander's gun and viewer, loader's gun, panels that blow out
    t.tur(box((-0.235, 0.735, 0.255), 0.130, 0.075, 0.150), SAND); t.tur(box((-0.235, 0.738, 0.332), 0.095, 0.045, 0.006), GLASS)
    t.tur(tube((0.215, 0.70, 0.235), (0.215, 0.775, 0.235), 0.050, 0.050, 16), SAND); t.tur(box((0.215, 0.785, 0.240), 0.075, 0.060, 0.080), scale(SAND, 0.92)); t.tur(box((0.215, 0.785, 0.282), 0.050, 0.035, 0.005), GLASS)
    t.hatch(-0.19, 0.722, -0.02, 0.098, 'turret'); t.heavy_gun(-0.19, 0.735, 0.10, 0.42); t.hatch(0.20, 0.720, -0.04, 0.085, 'turret'); t.heavy_gun(0.20, 0.725, 0.07, 0.32)
    for s in (-1, 1): t.tur(box((s * 0.20, 0.725, -0.42), 0.34, 0.010, 0.26), scale(SAND, 0.90))
    t.launchers(0.492, 0.600, 0.235, 6)
    # Rack with the crew's things
    for y in (0.53, 0.60, 0.67): t.wire([(-0.50, y, -0.36), (-0.545, y, -0.40), (-0.50, y, -0.80), (0.50, y, -0.80), (0.545, y, -0.40), (0.50, y, -0.36)], 0.0065, SAND, 'turret')
    for x in np.linspace(-0.45, 0.45, 7): t.wire([(x, 0.52, -0.80), (x, 0.68, -0.80)], 0.0055, SAND, 'turret')
    t.packs([(-0.36, 0.60, -0.715, 0.20, 0.13, 0.13), (-0.13, 0.585, -0.715, 0.20, 0.10, 0.13), (0.38, 0.60, -0.715, 0.18, 0.14, 0.13)]); t.roll((0.00, 0.605, -0.715), (0.27, 0.605, -0.715), 0.055)
    t.aerial(-0.40, 0.71, -0.50); t.aerial(0.40, 0.71, -0.50)
    t.put(box((0, 0.375, -1.262), 0.80, 0.110, 0.014), DARK)
    for i in range(7): t.put(box((-0.36 + 0.12 * i, 0.375, -1.270), 0.018, 0.110, 0.012), scale(SAND, 0.8))
    for s in (-1, 1): t.grille(s * 0.22, 0.458, -1.00, 0.34, 0.26, 7)
    return t.finish()


def leopard():
    """Leopard 2A6: add-on armour like an arrowhead, the longest gun of all, three colours of NATO camouflage"""
    green, brown, black = (0.28, 0.35, 0.22), (0.37, 0.25, 0.16), (0.10, 0.10, 0.10)
    t = _modern(green, 2.12, 7, 0.600, camouflage=((brown, 0.12, 1.3), (black, 0.42, 1.1)))
    _hull(t, 1.23, -1.23, 0.460, 0.290, 0.50, triangles=1600)
    t.skirts(0.592, 0.170, 0.445, -1.10, 0.14, 4, nation=1); t.skirts(0.600, 0.160, 0.445, 0.15, 1.10, 3, nation=9, color=brown, thick=0.034)
    _modern_lamps(t, 0.30, 0.400, 1.06); t.hatch(-0.22, 0.463, 0.58, 0.080)
    body = tower(_mirrored([(0.300, 0.36), (0.455, 0.14), (0.455, -0.60), (0.420, -0.74)]), 0.485, 0.735, [4, 4, 6, 6, 6, 4, 4, 10], 0.010, 0.02)
    t.armour(body, (-0.48, 0.46, -0.78), (0.48, 0.76, 0.40), 1300, bone='turret')
    for s in (-1, 1):
        # The arrow: a wedge on each side of the gun
        wedge = tower([(s * 0.120, 0.70), (s * 0.120, 0.22), (s * 0.485, 0.02), (s * 0.485, 0.16)], 0.490, 0.745, 0, 0.008, 0.0, beak=38)
        t.armour(wedge, (min(s * 0.10, s * 0.51), 0.46, -0.02), (max(s * 0.10, s * 0.51), 0.77, 0.74), 420, bone='turret')
    t.tur(tube((0, 0.44, 0), (0, 0.49, 0), 0.34, 0.34, 26), scale(green, 0.6))
    t.armour(prism([(0.34, 0.520), (0.58, 0.540), (0.57, 0.665), (0.34, 0.690)], 0.110, r=0.015), (-0.13, 0.50, 0.31), (0.13, 0.71, 0.61), 160, bone='barrel')
    t.barrel(0.56, 0.035, extractor=0.40, sleeve=True)
    t.hatch(-0.17, 0.740, -0.06, 0.092, 'turret'); t.hatch(0.17, 0.738, -0.10, 0.085, 'turret'); t.heavy_gun(0.17, 0.745, 0.02, 0.34)
    t.tur(tube((-0.13, 0.73, -0.24), (-0.13, 0.830, -0.24), 0.052, 0.048, 16), green); t.tur(box((-0.13, 0.848, -0.235), 0.085, 0.070, 0.085), scale(green, 1.1)); t.tur(box((-0.13, 0.850, -0.190), 0.055, 0.040, 0.005), GLASS)
    t.tur(box((-0.22, 0.758, 0.16), 0.120, 0.050, 0.130), scale(green, 1.05)); t.tur(box((-0.22, 0.760, 0.227), 0.085, 0.028, 0.005), GLASS)
    t.launchers(0.465, 0.590, -0.22, 8, 0.050, 70)
    t.emblem(0.462, 0.610, -0.60, 0.060, cross=True, lean=4)
    t.tur(box((0, 0.610, -0.810), 0.78, 0.170, 0.110), scale(green, 0.92)); t.roll((-0.33, 0.720, -0.810), (0.33, 0.720, -0.810), 0.040); t.aerial(-0.36, 0.73, -0.64); t.aerial(0.36, 0.73, -0.64)
    for s in (-1, 1): t.put(tube((s * 0.26, 0.450, -1.00), (s * 0.26, 0.470, -1.00), 0.150, 0.150, 22), scale(green, 0.55)); t.put(tube((s * 0.26, 0.468, -1.00), (s * 0.26, 0.476, -1.00), 0.060, 0.050, 14), green)
    t.cable(0.44, 0.468, -0.60, 0.30)
    return t.finish()


def t90():
    """T-90A: the lowest, a flat dome wrapped in wedges of reactive armour, a red eye on each side of the gun, fuel drums and a log at the back"""
    black = (0.13, 0.14, 0.12)
    t = _modern((0.31, 0.37, 0.22), 1.84, 6, 0.535, turret=(0, 0.42, 0.02), reach=0.74, r=0.122, camouflage=((black, 0.36, 1.3), ((0.55, 0.48, 0.30), 0.44, 1.2)))
    color = t.color
    _hull(t, 1.12, -1.10, 0.415, 0.290, 0.48, triangles=1500)
    t.skirts(0.592, 0.200, 0.400, -0.98, 1.00, 5, nation=1, color=black, thick=0.010)
    for s in (-1, 1):
        for i in range(3): t.put(box((s * 0.612, 0.320, 0.20 + 0.27 * i), 0.034, 0.170, 0.245), scale(color, 1.05)); t.bolts([(s * 0.630, 0.375, 0.20 + 0.27 * i + d) for d in (-0.09, 0.09)], 0.008)
        t.put(box((s * 0.480, 0.432, -0.25), 0.190, 0.050, 1.30), color)
    # Bricks on the glacis
    glacis = multiply(translation((0, 0.392, 0.79)), rotation(9, 0, 0))
    for row in range(2):
        for x in range(-2, 3): t.put(moved(box((x * 0.150, 0.006, -0.10 + 0.19 * row), 0.140, 0.030, 0.175), glacis), scale(color, 1.08 - 0.05 * ((x + row) % 2)))
    for s in (-1, 1): t.lamp(s * 0.40, 0.405, 0.98, 0.028, guard=True)
    dome = cut(ell((0, 0.440, 0.0), 0.375, 0.225, 0.385), 0.425, 0.632)
    t.armour(dome, (-0.40, 0.40, -0.41), (0.40, 0.66, 0.41), 800, bone='turret')
    for s in (-1, 1):
        for a, r, w in ((24, 0.395, 0.190), (50, 0.400, 0.200), (76, 0.395, 0.180)):
            # Clam shells: one plate slants up, one down
            at = multiply(translation((s * r * sin(radians(a)), 0.535, r * cos(radians(a)) + 0.01)), rotation(0, s * a, 0))
            t.tur(moved(moved(box((0, 0.040, 0.0), w, 0.105, 0.034), rotation(-50, 0, 0)), at), scale(color, 1.06)); t.tur(moved(moved(box((0, -0.038, 0.0), w, 0.085, 0.030), rotation(48, 0, 0)), at), scale(color, 0.94))
        for i, (x, z) in enumerate(((0.10, 0.20), (0.22, 0.16), (0.27, 0.04))): t.tur(moved(box((s * x, 0.625 - 0.025 * i, z), 0.105, 0.022, 0.105), rotation(0, 0, 0)), scale(color, 1.05))
        # The eyes
        t.tur(box((s * 0.185, 0.575, 0.420), 0.110, 0.095, 0.080), black); t.tur(tube((s * 0.185, 0.575, 0.455), (s * 0.185, 0.575, 0.466), 0.041, 0.041, 18), (0.78, 0.10, 0.06)); t.tur(tube((s * 0.185, 0.575, 0.465), (s * 0.185, 0.575, 0.469), 0.020, 0.018, 12), (0.95, 0.35, 0.20))
    t.f.put('barrel', box((0, 0.535, 0.385), 0.130, 0.120, 0.130), scale(color, 0.9))
    t.barrel(0.42, 0.036, extractor=0.46, sleeve=True)
    t.hatch(-0.14, 0.632, -0.06, 0.092, 'turret'); t.heavy_gun(-0.14, 0.650, -0.02, 0.44, tilt=10); t.hatch(0.15, 0.630, -0.04, 0.080, 'turret')
    t.tur(box((0.13, 0.655, 0.13), 0.110, 0.070, 0.110), scale(color, 1.1)); t.tur(box((0.13, 0.660, 0.187), 0.075, 0.040, 0.005), GLASS)
    t.launchers(0.350, 0.520, -0.06, 6, 0.050, 62)
    # Bins and the snorkel round the back
    t.tur(tube((-0.33, 0.540, -0.395), (0.33, 0.540, -0.395), 0.045, 0.045, 14), scale(color, 0.85)); t.roll((-0.20, 0.625, -0.360), (0.20, 0.625, -0.360), 0.040)
    for s in (-1, 1): t.tur(box((s * 0.335, 0.525, -0.215), 0.120, 0.120, 0.180), color)
    t.aerial(0.20, 0.60, -0.26)
    for s in (-1, 1):
        t.put(tube((s * 0.03, 0.415, -1.170), (s * 0.43, 0.415, -1.170), 0.082, 0.082, 18), scale(color, 0.90))
        for x in (0.10, 0.36): t.put(tube((s * x, 0.415, -1.170), (s * (x + 0.014), 0.415, -1.170), 0.085, 0.085, 18, caps=False), black)
    t.put(tube((-0.44, 0.265, -1.120), (0.44, 0.265, -1.120), 0.046, 0.050, 12), (0.36, 0.26, 0.17))
    t.grille(0, 0.420, -0.88, 0.62, 0.26, 8)
    return t.finish()


def type99():
    """Type 99A: arrowhead armour like the Leopard's but shorter and lower, racks down the sides of the turret, six wheels, blocks of colour"""
    green, brown = (0.40, 0.45, 0.29), (0.40, 0.31, 0.19)
    t = _modern(green, 1.94, 6, 0.575, turret=(0, 0.45, 0.02), reach=0.78, r=0.118)
    _hull(t, 1.20, -1.20, 0.435, 0.290, 0.50, triangles=600)
    t.skirts(0.592, 0.175, 0.425, -1.06, 1.08, 6, nation=2)
    plan = _mirrored([(0.300, 0.28), (0.400, 0.10), (0.380, -0.36), (0.290, -0.52)])
    t.armour(tower(plan, 0.455, 0.690, [10, 12, 14, 18, 14, 12, 10, 14], 0.010, 0.03), (-0.43, 0.43, -0.56), (0.43, 0.72, 0.32), 700, bone='turret')
    for s in (-1, 1):
        wedge = tower([(s * 0.100, 0.63), (s * 0.100, 0.16), (s * 0.440, -0.02), (s * 0.440, 0.13)], 0.460, 0.700, 0, 0.008, 0.0, beak=34)
        t.armour(wedge, (min(s * 0.08, s * 0.47), 0.43, -0.06), (max(s * 0.08, s * 0.47), 0.73, 0.67), 800, 0.009, bone='turret')
        # Racks and boxes slanting back
        t.tur(moved(box((0, 0, 0), 0.090, 0.150, 0.40), multiply(translation((s * 0.415, 0.570, -0.24)), rotation(0, s * -9, 0))), green)
        for y in (0.52, 0.62): t.wire([(s * 0.470, y, -0.06), (s * 0.435, y, -0.44)], 0.006, scale(green, 0.7), 'turret')
        # Blocks of camouflage
        for bone, x, spots in (('hull', 0.601, ((0.36, -0.80, 0.16, 0.10), (0.28, -0.72, 0.10, 0.08), (0.34, 0.10, 0.14, 0.12), (0.26, 0.20, 0.12, 0.07), (0.36, 0.76, 0.18, 0.09), (0.28, 0.84, 0.10, 0.08), (0.24, -0.30, 0.12, 0.07))), ('turret', 0.464, ((0.60, -0.16, 0.12, 0.05), (0.55, -0.22, 0.09, 0.05)))):
            for y, z, w, h in spots: t.f.put(bone, box((s * x, y, z), 0.005, h, w), brown)
        for x, z, w, d in ((0.30, 0.76, 0.16, 0.12), (0.22, 0.86, 0.10, 0.08), (0.42, -0.50, 0.20, 0.16), (0.36, -0.66, 0.12, 0.10)): t.put(moved(box((0, 0, 0), w, 0.005, d), multiply(translation((s * x, 0.438 if z < 0.5 else 0.437 - (z - 0.5) * 0.15, z)), rotation(0 if z < 0.5 else 8.6, 0, 0))), brown)
        for x, z, w, d in ((0.24, 0.02, 0.10, 0.10), (0.18, -0.36, 0.14, 0.10)): t.tur(box((s * x, 0.694, z), w, 0.004, d), brown)
    t.tur(tube((0, 0.42, 0.02), (0, 0.46, 0.02), 0.33, 0.33, 26), scale(green, 0.6))
    t.f.put('barrel', box((0, 0.575, 0.38), 0.150, 0.130, 0.24), scale(green, 0.92))
    t.barrel(0.48, 0.036, extractor=0.46, sleeve=True)
    _modern_lamps(t, 0.36, 0.385, 1.02); t.hatch(0, 0.438, 0.60, 0.082)
    t.hatch(0.16, 0.694, -0.10, 0.092, 'turret'); t.heavy_gun(0.16, 0.708, -0.02, 0.42, tilt=9); t.hatch(-0.16, 0.692, -0.10, 0.080, 'turret')
    t.tur(box((-0.17, 0.725, 0.10), 0.120, 0.075, 0.120), scale(green, 1.08)); t.tur(box((-0.17, 0.728, 0.162), 0.085, 0.042, 0.005), GLASS)
    t.tur(tube((0.05, 0.69, -0.26), (0.05, 0.760, -0.26), 0.045, 0.045, 14), green); t.tur(box((0.05, 0.775, -0.255), 0.075, 0.060, 0.075), scale(green, 0.9)); t.tur(box((0.05, 0.777, -0.216), 0.050, 0.034, 0.004), GLASS)
    t.launchers(0.462, 0.480, -0.02, 10, 0.046, 74)
    t.roll((-0.25, 0.620, -0.565), (0.25, 0.620, -0.565), 0.045); t.tur(box((0, 0.535, -0.565), 0.54, 0.110, 0.100), scale(green, 0.92)); t.aerial(-0.26, 0.68, -0.44); t.aerial(0.26, 0.68, -0.44)
    t.grille(0, 0.440, -0.95, 0.70, 0.30, 9)
    for s in (-1, 1): t.put(tube((s * 0.08, 0.36, -1.265), (s * 0.40, 0.36, -1.265), 0.075, 0.075, 18), scale(green, 0.88))
    return t.finish()


def challenger():
    """Challenger 2: long and heavy, turret front falling away steeply to a gun in the open, five smoke launchers on each cheek, bins along the sides"""
    color, black = (0.68, 0.59, 0.41), (0.16, 0.15, 0.13)
    t = _modern(color, 1.92, 6, 0.585, turret=(0, 0.46, 0.04), reach=0.84, r=0.122)
    _hull(t, 1.28, -1.28, 0.450, 0.310, 0.64)
    t.skirts(0.592, 0.155, 0.430, -1.16, 1.16, 6, nation=2)
    _modern_lamps(t, 0.36, 0.405, 1.12); t.hatch(0, 0.453, 0.72, 0.090)
    plan = _mirrored([(0.110, 0.70), (0.400, 0.26), (0.470, 0.10), (0.470, -0.54), (0.390, -0.72)])
    t.armour(tower(plan, 0.475, 0.715, [48, 34, 14, 14, 16, 14, 14, 34, 48, 54], 0.012, 0.03), (-0.50, 0.45, -0.76), (0.50, 0.74, 0.74), 1100, bone='turret')
    t.tur(tube((0, 0.43, 0.04), (0, 0.48, 0.04), 0.34, 0.34, 26), scale(color, 0.6))
    # The gun has no shield; the thermal camera rides above it
    t.f.put('barrel', tube((0, 0.585, 0.36), (0, 0.585, 0.60), 0.074, 0.056, 18), scale(color, 0.92)); t.f.put('barrel', box((0, 0.690, 0.42), 0.190, 0.085, 0.200), color); t.f.put('barrel', box((-0.03, 0.692, 0.523), 0.090, 0.050, 0.005), GLASS)
    t.barrel(0.58, 0.034, extractor=0.40, sleeve=True)
    t.hatch(-0.18, 0.722, -0.06, 0.098, 'turret'); t.hatch(0.18, 0.720, -0.08, 0.085, 'turret'); t.heavy_gun(0.18, 0.728, 0.04, 0.34)
    t.tur(tube((-0.18, 0.71, 0.11), (-0.18, 0.785, 0.11), 0.046, 0.044, 16), color); t.tur(box((-0.18, 0.800, 0.115), 0.075, 0.055, 0.075), scale(color, 0.92)); t.tur(box((-0.18, 0.802, 0.154), 0.050, 0.032, 0.004), GLASS)
    for s in (-1, 1):
        for i in range(5):
            u = 0.45 + 0.11 * i
            x, z = 0.110 + 0.290 * u - 0.095, 0.70 - 0.44 * u - 0.063
            t.tur(tube((s * x, 0.575, z), (s * (x + 0.045), 0.620, z + 0.055), 0.0165, 0.0175, 9), black)
        t.tur(box((s * 0.462, 0.580, -0.28), 0.060, 0.140, 0.34), scale(color, 0.96)); t.tur(box((s * 0.494, 0.585, -0.28), 0.005, 0.090, 0.20), black)
    t.tur(box((0, 0.600, -0.770), 0.66, 0.150, 0.110), scale(color, 0.94)); t.roll((-0.30, 0.700, -0.765), (0.30, 0.700, -0.765), 0.044); t.packs([(0.0, 0.735, -0.62, 0.22, 0.07, 0.12)])
    t.aerial(-0.34, 0.70, -0.60); t.aerial(0.34, 0.70, -0.60)
    for s in (-1, 1): t.grille(s * 0.24, 0.454, -0.98, 0.38, 0.32, 8); t.put(tube((s * 0.10, 0.385, -1.345), (s * 0.44, 0.385, -1.345), 0.074, 0.074, 18), scale(color, 0.90))
    t.cable(-0.48, 0.460, -0.50, 0.50)
    return t.finish()


def leclerc():
    """AMX Leclerc: compact hull, square cheeks of modules beside the gun, big sight on the right, long store of ammunition behind"""
    green, brown, black = (0.30, 0.37, 0.23), (0.38, 0.27, 0.17), (0.11, 0.11, 0.10)
    t = _modern(green, 1.98, 6, 0.585, turret=(0, 0.46, 0.06), reach=0.76, r=0.120, camouflage=((brown, 0.12, 1.3), (black, 0.44, 1.2)))
    _hull(t, 1.14, -1.14, 0.450, 0.300, 0.46, triangles=1500)
    t.skirts(0.592, 0.170, 0.435, -1.00, 0.10, 3, nation=1); t.skirts(0.604, 0.160, 0.435, 0.11, 1.02, 3, nation=9, thick=0.040)
    _modern_lamps(t, 0.32, 0.395, 0.99); t.hatch(0.20, 0.453, 0.54, 0.080)
    plan = _mirrored([(0.105, 0.55), (0.330, 0.55), (0.465, 0.28), (0.470, -0.66), (0.440, -0.74)])
    t.armour(tower(plan, 0.475, 0.705, [2, 6, 3, 3, 4, 3, 3, 6, 2, 8], 0.009, 0.02), (-0.50, 0.45, -0.78), (0.50, 0.73, 0.59), 1700, bone='turret')
    t.tur(box((0, 0.590, 0.552), 0.230, 0.200, 0.010), DARK); t.tur(tube((0, 0.43, 0.04), (0, 0.48, 0.04), 0.33, 0.33, 26), scale(green, 0.6))
    # Joints between the modules
    for s in (-1, 1):
        for z in (0.22, -0.08, -0.38): t.tur(box((s * 0.470, 0.590, z), 0.008, 0.200, 0.008), DARK)
    t.f.put('barrel', box((0, 0.585, 0.56), 0.170, 0.140, 0.060), scale(green, 1.05))
    t.barrel(0.58, 0.035, sleeve=True)
    t.tur(box((-0.265, 0.738, 0.33), 0.170, 0.100, 0.200), green); t.tur(box((-0.265, 0.742, 0.432), 0.120, 0.060, 0.006), GLASS)
    t.tur(tube((0.19, 0.70, 0.17), (0.19, 0.790, 0.17), 0.055, 0.050, 16), green); t.tur(box((0.19, 0.808, 0.175), 0.090, 0.070, 0.085), scale(green, 1.1)); t.tur(box((0.19, 0.810, 0.220), 0.060, 0.040, 0.005), GLASS)
    t.hatch(0.19, 0.710, -0.04, 0.095, 'turret'); t.hatch(-0.19, 0.708, -0.02, 0.085, 'turret'); t.heavy_gun(-0.02, 0.710, -0.10, 0.38)
    for s in (-1, 1): t.tur(box((s * 0.22, 0.712, -0.46), 0.34, 0.010, 0.24), scale(green, 1.12))
    for s in (-1, 1):
        for i in range(4): t.tur(tube((s * 0.43, 0.52 + 0.040 * i, -0.755), (s * 0.475, 0.54 + 0.040 * i, -0.800), 0.018, 0.018, 9), black)
    t.tur(box((0, 0.590, -0.800), 0.76, 0.150, 0.100), scale(green, 0.94)); t.roll((-0.32, 0.695, -0.795), (0.32, 0.695, -0.795), 0.042); t.aerial(-0.38, 0.70, -0.64); t.aerial(0.38, 0.70, -0.64)
    t.grille(0, 0.454, -0.90, 0.70, 0.28, 8)
    for s in (-1, 1): t.put(tube((s * 0.10, 0.375, -1.200), (s * 0.42, 0.375, -1.200), 0.072, 0.072, 18), scale(green, 0.88))
    return t.finish()


# --- Carriers and launchers

def _light(color, z, turret, wheels=6, y=0.70, reach=0.70, r=0.100, half=0.440, track=0.150, moments=((0.20, 0.26), (0.32, 0.38), (0.44, 0.50), (0.56, 0.62)), recoil=0.04, size=0.92, camouflage=(), front=(0.92, 0.265, 0.105), back=(-0.92, 0.240, 0.095), **more):
    return RealTank([-reach + 2 * reach * i / (wheels - 1) for i in range(wheels)], r, half, track, front, back, color, (turret[0], y, z), turret, 'modern', driven='front', camouflage=camouflage, size=size, recoil=recoil, moments=moments, pitch=0.066, **more)


def carrier_west():
    """M2 Bradley: tall straight sides with bolted armour, long nose with a trim vane, turret to the right with two missiles in a box on its left, ramp at the back"""
    t = _light(SAND, 0.98, (-0.09, 0.74, -0.02), y=0.835)
    t.armour(prism([(-1.00, 0.44), (-0.92, 0.160), (0.80, 0.160), (1.02, 0.36), (0.98, 0.46)], 0.355), (-0.38, 0.13, -1.05), (0.38, 0.50, 1.06), 300, 0.016)
    t.armour(prism([(-1.03, 0.36), (1.03, 0.36), (1.06, 0.42), (0.58, 0.735), (-1.00, 0.735)], 0.520, r=0.012), (-0.55, 0.33, -1.07), (0.55, 0.77, 1.10), 800, 0.013)
    # Plates bolted on, a skirt over the track
    for s in (-1, 1):
        for i in range(5):
            z = -0.80 + 0.33 * i
            t.put(box((s * 0.535, 0.565, z), 0.030, 0.270 if i < 4 else 0.170, 0.318), scale(SAND, 0.98 + 0.04 * (i % 2))); t.bolts([(s * 0.551, 0.565 + a * (0.11 if i < 4 else 0.06), z + b * 0.13) for a in (-1, 1) for b in (-1, 0, 1)], 0.0085)
        t.put(box((s * 0.552, 0.580, -0.47), 0.004, 0.150, 0.200), WHITE, NATION1); t.put(box((s * 0.555, 0.580, -0.47), 0.004, 0.070, 0.100), WHITE, NATION2)
        t.skirts(0.528, 0.275, 0.405, -0.92, 0.90, 4, nation=9) if s > 0 else None
        t.launchers(0.330, 0.800, 0.26, 4, out=20) if s > 0 else None
    front = lambda x, up: multiply(translation((x, 0.42 + 0.315 * up, 1.06 - 0.48 * up)), rotation(-56.7, 0, 0))
    t.put(moved(box((0, 0, 0.012), 0.80, 0.24, 0.020), front(0, 0.36)), scale(SAND, 1.05)); t.put(moved(box((0, 0, 0.026), 0.60, 0.016, 0.012), front(0, 0.36)), scale(SAND, 0.75))
    for s in (-1, 1): t.lamp(s * 0.44, 0.500, 0.985, 0.028, guard=True)
    t.hatch(0.28, 0.742, 0.46, 0.085); t.grille(-0.26, 0.742, 0.40, 0.34, 0.26, 7)
    x = -0.09
    plan = [(x + a, b) for a, b in ((-0.13, 0.33), (0.13, 0.33), (0.29, 0.14), (0.29, -0.22), (0.20, -0.32), (-0.20, -0.32), (-0.29, -0.22), (-0.29, 0.14))]
    t.armour(tower(plan, 0.745, 0.925, 14, 0.010, 0.05), (x - 0.32, 0.72, -0.36), (x + 0.32, 0.96, 0.37), 600, bone='turret')
    t.armour(prism([(0.26, 0.775), (0.42, 0.795), (0.40, 0.885), (0.26, 0.900)], 0.085, x=x, r=0.012), (x - 0.10, 0.75, 0.24), (x + 0.10, 0.92, 0.44), 120, bone='barrel')
    t.barrel(0.40, 0.021, taper=0.78)
    for z in (0.93, 0.96): t.f.put('barrel', tube((x, 0.835, z), (x, 0.835, z + 0.012), 0.024, 0.024, 12), GUNMETAL)
    # Missile box, its lids forward
    t.tur(box((x + 0.365, 0.850, -0.03), 0.110, 0.175, 0.44), scale(SAND, 0.95))
    for up in (-0.040, 0.040): t.tur(box((x + 0.365, 0.850 + up, 0.193), 0.085, 0.066, 0.008), scale(SAND, 0.75))
    t.hatch(x - 0.12, 0.925, -0.06, 0.080, 'turret'); t.hatch(x + 0.12, 0.925, -0.08, 0.080, 'turret'); t.tur(box((x - 0.12, 0.955, 0.13), 0.115, 0.070, 0.110), SAND); t.tur(box((x - 0.12, 0.957, 0.187), 0.080, 0.042, 0.005), GLASS)
    t.roll((-0.36, 0.790, -0.88), (0.36, 0.790, -0.88), 0.052, bone='hull'); t.packs([(-0.30, 0.785, -0.72, 0.22, 0.10, 0.14), (0.02, 0.775, -0.72, 0.18, 0.08, 0.14), (0.32, 0.79, -0.72, 0.20, 0.11, 0.13)], 'hull')
    t.put(box((0, 0.545, -1.018), 0.78, 0.330, 0.030), scale(SAND, 0.94)); t.put(box((-0.18, 0.55, -1.036), 0.22, 0.25, 0.012), scale(SAND, 1.04))
    t.aerial(x - 0.20, 0.92, -0.24); t.aerial(x + 0.20, 0.92, -0.24)
    return t.finish()


def carrier_east():
    """BMP-2: very low, bow like a boat with ribs across it, flat turret with a long thin gun and a missile tube on top, firing ports down the sides, doors that are fuel tanks"""
    green, brown = (0.30, 0.36, 0.21), (0.35, 0.27, 0.17)
    t = _light(green, 1.02, (0, 0.555, 0.00), y=0.625, camouflage=((brown, 0.18, 1.2), ((0.13, 0.14, 0.12), 0.46, 1.1)), reach=0.68, half=0.415, front=(0.90, 0.270, 0.100))
    t.armour(prism([(-0.98, 0.42), (-0.90, 0.155), (0.70, 0.155), (1.08, 0.390), (1.00, 0.44)], 0.335), (-0.36, 0.13, -1.03), (0.36, 0.47, 1.12), 300, 0.016)
    t.armour(prism([(-1.03, 0.345), (0.95, 0.345), (1.13, 0.400), (0.42, 0.555), (-0.98, 0.555)], 0.500, 12, 0.345, 0.010), (-0.54, 0.32, -1.07), (0.54, 0.59, 1.17), 1200, 0.013)
    # Ribbed cover of the engine, wave board folded on the bow
    bow = lambda x, up: multiply(translation((x, 0.400 + 0.155 * up, 1.13 - 0.71 * up)), rotation(-77.7, 0, 0))
    for i in range(6): t.put(moved(box((0, 0, 0.007), 0.62, 0.016, 0.014), bow(-0.02, 0.44 + 0.075 * i)), scale(green, 0.82))
    t.put(moved(box((0, 0, 0.012), 0.84, 0.17, 0.014), bow(0, 0.18)), scale(green, 1.06))
    for s in (-1, 1):
        t.lamp(s * 0.36, 0.480, 0.86, 0.026, guard=True)
        for z in (-0.70, -0.44, -0.18): t.put(tube((s * 0.462, 0.470, z), (s * 0.488, 0.476, z + 0.01), 0.026, 0.022, 10), scale(green, 0.6))
        t.put(box((s * 0.420, 0.352, -0.02), 0.165, 0.010, 1.86), green)
        for z in (-0.35, 0.05, 0.40): t.put(tube((s * 0.36, 0.330, z), (s * 0.47, 0.330, z), 0.028, 0.028, 10), scale(green, 0.6))
        t.put(box((s * 0.488, 0.435, 0.12), 0.014, 0.120, 0.160), WHITE, NATION1); t.put(box((s * 0.494, 0.432, 0.12), 0.010, 0.055, 0.080), WHITE, NATION2)
        for z in (-0.62, -0.30): t.hatch(s * 0.20, 0.558, z, 0.090, scope=False)
        t.put(box((s * 0.21, 0.430, -1.050), 0.34, 0.200, 0.110), green)
    t.hatch(0.20, 0.545, 0.50, 0.075)
    round_ = [(0.315 * cos(a), 0.330 * sin(a)) for a in np.linspace(0, 2 * pi, 16, endpoint=False)]
    t.armour(tower(round_, 0.555, 0.690, 34, 0.018), (-0.34, 0.53, -0.36), (0.34, 0.72, 0.36), 700, bone='turret')
    t.f.put('barrel', box((0, 0.625, 0.255), 0.085, 0.080, 0.090), scale(green, 0.9)); t.barrel(0.28, 0.0175, taper=0.80); t.f.put('barrel', tube((0, 0.625, 0.985), (0, 0.625, 1.02), 0.022, 0.024, 10), GUNMETAL)
    t.hatch(-0.11, 0.692, -0.03, 0.080, 'turret'); t.hatch(0.12, 0.692, -0.02, 0.080, 'turret')
    t.tur(tube((0.0, 0.69, -0.06), (0.0, 0.745, -0.06), 0.014, 0.012, 8), IRON); t.tur(tube((0.0, 0.770, -0.28), (0.0, 0.785, 0.22), 0.028, 0.028, 14), (0.33, 0.37, 0.25)); t.tur(tube((0.0, 0.785, 0.219), (0.0, 0.785, 0.223), 0.022, 0.022, 12), DARK)
    t.launchers(0.270, 0.590, 0.06, 3, 0.055, 50); t.roll((-0.16, 0.655, -0.300), (0.16, 0.655, -0.300), 0.036); t.aerial(0.20, 0.660, -0.18)
    return t.finish()


def rocket_box():
    """M270: armoured cab with three windows, twelve rockets in a box that turns and tips up behind it"""
    color = (0.35, 0.39, 0.25)
    t = _light(color, 0.56, (0, 0.60, -0.38), y=1.40, moments=((0.16, 0.24), (0.32, 0.40), (0.48, 0.56), (0.64, 0.72)), recoil=0.02, half=0.415, track=0.160, reach=0.72, camouflage=(((0.24, 0.20, 0.14), 0.26, 1.3), ((0.12, 0.13, 0.11), 0.46, 1.2)))
    t.armour(prism([(-1.05, 0.52), (-0.98, 0.160), (0.86, 0.160), (1.04, 0.36), (1.04, 0.52)], 0.335), (-0.36, 0.13, -1.09), (0.36, 0.56, 1.08), 300, 0.016)
    t.armour(prism([(-1.06, 0.400), (0.42, 0.400), (0.42, 0.560), (-1.06, 0.560)], 0.500), (-0.53, 0.37, -1.10), (0.53, 0.59, 0.46), 500, 0.014)
    t.armour(prism([(0.40, 0.390), (1.07, 0.390), (1.10, 0.500), (1.06, 0.660), (0.92, 0.905), (0.40, 0.905)], 0.490, 3, 0.40, 0.014), (-0.52, 0.36, 0.36), (0.52, 0.94, 1.14), 800, 0.013)
    glass = lambda x: multiply(translation((x, 0.788, 0.998)), rotation(-29.7, 0, 0))
    for x in (-0.300, 0.0, 0.300):
        t.put(moved(box((0, 0, 0.0), 0.262, 0.165, 0.012), glass(x)), GLASS)
        # Shutters swung up over the windows
        t.put(moved(box((0, 0.105, 0.052), 0.268, 0.012, 0.105), glass(x)), scale(color, 1.05)); t.put(moved(box((0, -0.090, 0.006), 0.268, 0.016, 0.020), glass(x)), scale(color, 0.8))
    for s in (-1, 1):
        t.put(box((s * 0.480, 0.775, 0.68), 0.012, 0.150, 0.250), GLASS); t.put(box((s * 0.494, 0.570, 0.68), 0.006, 0.220, 0.300), scale(color, 0.92)); t.put(box((s * 0.500, 0.560, 0.76), 0.012, 0.018, 0.060), IRON)
        t.lamp(s * 0.36, 0.480, 1.112, 0.028); t.put(box((s * 0.503, 0.480, -0.25), 0.010, 0.110, 0.260), WHITE, NATION1); t.wire([(s * 0.49, 0.88, 0.95), (s * 0.56, 0.90, 1.00)], 0.008); t.put(box((s * 0.575, 0.880, 1.00), 0.060, 0.090, 0.014), DARK)
        t.put(box((s * 0.415, 0.392, -0.05), 0.170, 0.010, 1.94), color)
    t.grille(0, 0.908, 0.56, 0.60, 0.18, 6)
    # The launcher
    t.tur(tube((0, 0.56, -0.38), (0, 0.64, -0.38), 0.300, 0.280, 26), scale(color, 0.7))
    lay = lambda solid: moved(solid, multiply(translation((0, 0.94, -0.44)), rotation(-26, 0, 0)))
    for s in (-1, 1): t.tur(moved(plate([(-0.20, 0), (0.20, 0), (0.10, 0.26), (-0.06, 0.26)], 0.030), multiply(translation((s * 0.37, 0.62, -0.42)), rotation(0, 90, 0))), color)
    where = np.array(multiply(translation((0, 0.94, -0.44)), rotation(-26, 0, 0)))
    turned, at = where[:3, :3], where[:3, 3]
    crate = slab([(1, 0, 0, 0.440), (-1, 0, 0, 0.440), (0, 1, 0, 0.190), (0, -1, 0, 0.190), (0, 0, 1, 0.720), (0, 0, -1, 0.500)], 0.012)
    t.armour(lambda p: crate((p - at) @ turned), (-0.47, 0.50, -1.05), (0.47, 1.50, 0.40), 900, 0.016, 'turret')
    for z in (-0.30, 0.10, 0.50): t.tur(lay(box((0, 0, z), 0.900, 0.400, 0.030)), scale(color, 0.86))
    for s in (-1, 1): t.tur(lay(box((s * 0.215, 0.0, 0.722), 0.400, 0.340, 0.012)), scale(color, 0.70))
    for i in range(6):
        for row in (-0.085, 0.085):
            x = -0.352 + 0.1405 * i + (0.0 if i < 3 else 0.002)
            t.tur(lay(tube((x, row, 0.720), (x, row, 0.734), 0.058, 0.058, 16)), scale(color, 1.1)); t.tur(lay(tube((x, row, 0.733), (x, row, 0.737), 0.050, 0.050, 14)), DARK)
            if (i + (row > 0)) % 4: t.tur(lay(tube((x, row, 0.715), (x, row, 0.770), 0.032, 0.004, 10)), (0.42, 0.44, 0.36))
    t.tur(lay(box((0, 0.200, 0.30), 0.70, 0.008, 0.20)), WHITE, NATION1)
    guns.muzzle_flash(t.f, (0, 1.26, 0.22), 1.2, toward=(0, 0.44, 0.90))
    for x in (-0.2, 0.2):
        a, b = (x, 1.62, 1.05), (x, 1.74, 1.30)
        t.f.put('flash', tube(a, b, 0.034, 0.030, 8), (0.62, 0.64, 0.56)); t.f.put('flash', tube(b, (x, 1.775, 1.37), 0.030, 0.004, 8), (0.42, 0.44, 0.36)); t.f.put('flash', tube(a, (x, 1.44, 0.68), 0.045, 0.0, 6), guns.FIRE)
    t.aerial(-0.30, 0.70, -0.70)
    return t.finish()


def missile_carrier():
    """2K12 Kub: three slim missiles with four broad wings each, side by side on a turntable over a flat hull"""
    green = (0.33, 0.38, 0.23)
    t = _light(green, 0.86, (0, 0.56, -0.12), y=1.60, moments=((0.24, 0.60),), recoil=0.0, camouflage=(((0.24, 0.20, 0.14), 0.30, 1.3),), reach=0.72, half=0.425)
    t.armour(prism([(-1.04, 0.46), (-0.96, 0.155), (0.78, 0.155), (1.05, 0.360), (1.00, 0.46)], 0.345), (-0.37, 0.13, -1.08), (0.37, 0.50, 1.09), 300, 0.016)
    t.armour(prism([(-1.06, 0.380), (1.02, 0.380), (1.08, 0.430), (0.74, 0.555), (-1.02, 0.555)], 0.505, 6, 0.38, 0.010), (-0.54, 0.35, -1.10), (0.54, 0.59, 1.12), 1000, 0.013)
    for s in (-1, 1):
        t.lamp(s * 0.36, 0.500, 0.96, 0.026, guard=True); t.put(box((s * 0.502, 0.460, 0.10), 0.010, 0.095, 0.220), WHITE, NATION1); t.put(box((s * 0.508, 0.460, 0.10), 0.010, 0.045, 0.110), WHITE, NATION2)
        t.hatch(s * 0.26, 0.558, 0.56, 0.085); t.put(box((s * 0.36, 0.585, -0.66), 0.22, 0.060, 0.46), scale(green, 0.95))
    t.grille(0, 0.560, -0.88, 0.42, 0.22, 6)
    for y0, y1, r0, r1, c in ((0.555, 0.600, 0.330, 0.330, 0.7), (0.600, 0.690, 0.300, 0.255, 1.0), (0.690, 0.730, 0.190, 0.180, 0.85)): t.tur(tube((0, y0, -0.12), (0, y1, -0.12), r0, r1, 26), scale(green, c))
    lay = lambda solid: moved(solid, multiply(translation((0, 0.86, -0.12)), rotation(-30, 0, 0)))
    for s in (-1, 1): t.tur(moved(plate([(-0.14, 0), (0.14, 0), (0.07, 0.19), (-0.07, 0.19)], 0.030), multiply(translation((s * 0.16, 0.70, -0.12)), rotation(0, 90, 0))), green)
    t.tur(lay(box((0, -0.060, -0.05), 0.62, 0.050, 0.09)), IRON); t.tur(lay(box((0, -0.060, 0.32), 0.62, 0.040, 0.06)), IRON)
    white, tip = (0.80, 0.80, 0.76), (0.42, 0.45, 0.36)
    def missile(at, bone):
        put = lambda solid, c, team=PLAIN: t.f.put(bone, at(solid), c, team)
        put(tube((0, 0, -0.62), (0, 0, 0.44), 0.042, 0.042, 16), white); put(tube((0, 0, 0.44), (0, 0, 0.62), 0.042, 0.026, 16), white); put(tube((0, 0, 0.62), (0, 0, 0.76), 0.026, 0.002, 14), tip)
        put(tube((0, 0, -0.50), (0, 0, -0.44), 0.0435, 0.0435, 16, caps=False), WHITE, NATION1); put(tube((0, 0, -0.625), (0, 0, -0.62), 0.034, 0.034, 12), DARK)
        for k in range(4):
            for z, span, chord in ((0.02, 0.105, 0.17), (-0.545, 0.095, 0.11)):
                put(moved(moved(plate([(0.040, -chord / 2), (0.040 + span, -chord / 2), (0.040 + span, 0.01), (0.040, chord / 2)], 0.006), rotation(90, 0, 0)), multiply(translation((0, 0, z)), rotation(0, 0, 45 + 90 * k))), white)
        for k in (0, 1, 2, 3): put(moved(tube((0.052, 0, -0.30), (0.052, 0, 0.36), 0.011, 0.011, 7), rotation(0, 0, 90 * k)), scale(white, 0.9))
    for x in (-0.245, 0.0, 0.245):
        t.tur(lay(box((x, -0.052, -0.02), 0.040, 0.034, 1.02)), GUNMETAL)
        missile(lambda solid, x=x: lay(moved(solid, translation((x, 0.050, 0)))), 'turret')
    guns.muzzle_flash(t.f, (0, 0.74, -0.60), 1.2, toward=(0, -0.3, -0.9))
    fly = multiply(translation((0.0, 2.05, 1.40)), rotation(-34, 0, 0))
    missile(lambda solid: moved(solid, fly), 'flash'); t.f.put('flash', moved(tube((0, 0, -0.62), (0, 0, -1.15), 0.055, 0.0, 8), fly), guns.FIRE)
    return t.finish()

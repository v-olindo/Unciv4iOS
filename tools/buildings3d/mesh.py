"""Solids that buildings are made of, with texture coordinates into the strips of textures.py.

Units are those of the map: a hexagon's corner radius is 1, a storey about 0.05. y is up, +z is the front. Models stand on y = 0 and reach a
little below it, so that they also fit on slopes.
"""
import contextlib
import math
import numpy as np

STOREY = 0.050
FOOT = -0.07                  # how deep walls reach into the ground
TEXELS = 32 / STOREY          # strip pixels per unit
BAYS = 16
WIDTH = 512

PLAIN, WALL, ROOF, NATION1, NATION2, ROYAL = range(6)      # what a vertex colour is multiplied with when the model is placed

STOREYS = {"roman_upper", "roman_ground", "mud_upper", "mud_ground", "timbered_upper", "timbered_ground", "logs", "asian_upper", "asian_ground",
           "brick_upper", "brick_ground", "stucco_upper", "stucco_ground", "ribbon", "curtain", "arcade", "gothic"}


class Paint:
    """A strip of the atlas in a colour"""
    def __init__(self, strip, color=(1, 1, 1), slot=PLAIN, scale=1.0, light=(1.0, 1.0, 1.0)):
        """light: what [shade] and [tinted] made of it, as materials of their own colour need to know that apart"""
        self.strip, self.color, self.slot, self.scale, self.light = strip, tuple(color), slot, scale, light

    def shade(self, f): return Paint(self.strip, tuple(c * f for c in self.color), self.slot, self.scale, tuple(c * f for c in self.light))
    def tinted(self, r, g, b): return Paint(self.strip, (self.color[0] * r, self.color[1] * g, self.color[2] * b), self.slot, self.scale, (self.light[0] * r, self.light[1] * g, self.light[2] * b))
    def on(self, strip): return Paint(strip, self.color, self.slot, self.scale, self.light)
    def sized(self, scale): return Paint(self.strip, self.color, self.slot, scale, self.light)


class Model:
    def __init__(self, heights, far=False, seed=1):
        """@param heights: strip heights in pixels, by name. @param far: leave out what `fine` blocks add"""
        self.heights, self.far = heights, far
        self.rng = np.random.default_rng(seed)
        self.pos, self.nor, self.uv, self.col, self.slot, self.strip, self.tri, self.light = [], [], [], [], [], [], [], []
        self.stack = [(1.0, 0.0, 0.0, 0.0, 0.0, 1.0)]     # cos, sin, x, y, z, scale
        self.places = {}

    @property
    def fine(self): return not self.far

    @contextlib.contextmanager
    def at(self, x=0.0, z=0.0, y=0.0, turn=0.0, scale=1.0):
        """Everything inside is moved there, turned (radians, counterclockwise from above) and scaled"""
        c0, s0, x0, y0, z0, k0 = self.stack[-1]
        c, s = math.cos(turn), math.sin(turn)
        self.stack.append((c0 * c - s0 * s, s0 * c + c0 * s, x0 + k0 * (x * c0 + z * s0), y0 + k0 * y, z0 + k0 * (-x * s0 + z * c0), k0 * scale))
        yield self
        self.stack.pop()

    def vertex(self, p, n, u, v, paint):
        c, s, x, y, z, k = self.stack[-1]
        self.pos.append((x + k * (p[0] * c + p[2] * s), y + k * p[1], z + k * (-p[0] * s + p[2] * c)))
        self.nor.append((n[0] * c + n[2] * s, n[1], -n[0] * s + n[2] * c))
        self.uv.append((u, v))
        self.col.append(paint.color)
        self.slot.append(paint.slot)
        self.light.append(paint.light)
        self.strip.append(paint.strip)
        return len(self.pos) - 1

    # --- flat pieces ---

    def face(self, points, uvs, paint, normal=None):
        """Flat polygon, counterclockwise seen from outside"""
        p = np.array(points, float)
        if normal is None:
            n = np.zeros(3)
            for i in range(len(p)): n += np.cross(p[i] - p[0], p[(i + 1) % len(p)] - p[0])
            length = np.linalg.norm(n)
            if length < 1e-9: return
            normal = n / length
        first = [self.vertex(q, normal, u, v, paint) for q, (u, v) in zip(p, uvs)]
        for i in range(1, len(first) - 1): self.tri.append((first[0], first[i], first[i + 1]))

    def sheet(self, a, b, c, d, paint, u0=None, length=None, fit=False):
        """Quad from a (bottom left), b (bottom right), c (top right), d (top left), textured at the usual size. Cut into rows if taller
        than the strip, unless it should [fit]."""
        a, b, c, d = (np.array(q, float) for q in (a, b, c, d))
        width = max(np.linalg.norm(b - a), np.linalg.norm(c - d))
        height = (np.linalg.norm(d - a) + np.linalg.norm(c - b)) / 2
        if width < 1e-6 or height < 1e-6: return
        texels = TEXELS / paint.scale
        strip = self.heights[paint.strip]
        rows = 1 if fit else max(1, int(math.ceil(height * texels / strip - 0.35)))
        if u0 is None: u0 = self.rng.integers(0, 64) / 64
        across = (b - a) / max(np.linalg.norm(b - a), 1e-9) if np.linalg.norm(b - a) > 1e-9 else (c - d) / np.linalg.norm(c - d)
        def u_at(q): return u0 + float(np.dot(q - a, across)) * texels / WIDTH
        for row in range(rows):
            t0, t1 = row / rows, (row + 1) / rows
            p = [a + (d - a) * t0, b + (c - b) * t0, b + (c - b) * t1, a + (d - a) * t1]
            top = 1.0 if fit else min(1.0, height / rows * texels / strip)
            self.face(p, [(u_at(p[0]), 0), (u_at(p[1]), 0), (u_at(p[2]), top), (u_at(p[3]), top)], paint)

    def storey(self, x0, z0, x1, z1, y0, y1, paint, bay=1.0, start=None, below=0.0):
        """Wall of one storey from (x0, z0) to (x1, z1), outside on the right hand going there, with a whole number of windows"""
        length = math.hypot(x1 - x0, z1 - z0)
        bays = max(1, int(round(length / ((y1 - y0) * bay))))
        if start is None: start = int(self.rng.integers(0, BAYS))
        u0, u1 = start / BAYS, (start + bays) / BAYS
        if below > 0 and self.fine:
            # What goes into the ground on a slope is a piece of its own. As part of the storey it would draw the doors down with it.
            self.face([(x0, y0 - below, z0), (x1, y0 - below, z1), (x1, y0, z1), (x0, y0, z0)], [(u0, 0), (u1, 0), (u1, 0.02), (u0, 0.02)], paint)
            below = 0.0
        self.face([(x0, y0 - below, z0), (x1, y0 - below, z1), (x1, y1, z1), (x0, y1, z0)], [(u0, 0), (u1, 0), (u1, 1), (u0, 1)], paint)

    # --- blocks ---

    def ring(self, w, d, x=0.0, z=0.0):
        return [(x - w / 2, z + d / 2), (x + w / 2, z + d / 2), (x + w / 2, z - d / 2), (x - w / 2, z - d / 2)]

    def walls(self, outline, y0, y1, paint, bay=1.0, below=0.0, plain=None, skip=()):
        """Walls along an outline, counterclockwise from above beginning at the front left. [plain] replaces the paint of the listed sides"""
        for i in range(len(outline)):
            if i in skip: continue
            (x0, z0), (x1, z1) = outline[i], outline[(i + 1) % len(outline)]
            p = plain.get(i, paint) if plain else paint
            if p.strip in STOREYS: self.storey(x0, z0, x1, z1, y0, y1, p, bay, below=below)
            else: self.sheet((x0, y0 - below, z0), (x1, y0 - below, z1), (x1, y1, z1), (x0, y1, z0), p)

    def cover(self, outline, y, paint):
        """Level surface over an outline"""
        x0, x1, z0, z1 = min(q[0] for q in outline), max(q[0] for q in outline), min(q[1] for q in outline), max(q[1] for q in outline)
        rows = int(round((z1 - z0) * TEXELS / paint.scale / self.heights[paint.strip]))
        if rows > 1 and self.fine and len(outline) == 4 and all(min(abs(q[0] - x0), abs(q[0] - x1)) + min(abs(q[1] - z0), abs(q[1] - z1)) < 1e-6 for q in outline):
            u0, u1 = 0.13, 0.13 + (x1 - x0) * TEXELS / paint.scale / WIDTH
            for row in range(rows):     # every other row upside down, so that they join without a seam
                a, b = z1 - (z1 - z0) * row / rows, z1 - (z1 - z0) * (row + 1) / rows
                low, high = (0, 1) if row % 2 == 0 else (1, 0)
                self.face([(x0, y, a), (x1, y, a), (x1, y, b), (x0, y, b)], [(u0, low), (u1, low), (u1, high), (u0, high)], paint, (0, 1, 0))
            return
        texels = TEXELS / paint.scale
        xs, zs = [q[0] for q in outline], [q[1] for q in outline]
        depth = max(zs) - min(zs)
        strip = self.heights[paint.strip]
        k = min(texels, strip / max(depth, 1e-6)) if self.far or depth * texels < strip * 1.6 else 0
        if k == 0: return self.rows_of(outline, y, paint, texels, strip)
        u0 = self.rng.integers(0, 64) / 64
        self.face([(x, y, z) for x, z in outline], [(u0 + (x - min(xs)) * k / WIDTH, (max(zs) - z) * k / strip) for x, z in outline], paint, (0, 1, 0))

    def star_cover(self, outline, y, paint):
        """Level surface over an outline with points and bays, around its middle, where [cover] would fold over itself"""
        texels = TEXELS / paint.scale
        strip = self.heights[paint.strip]
        def uv(q): return (0.13 + q[0] * texels / WIDTH, min(0.98, max(0.02, 0.5 - q[1] * texels / strip)))
        for i in range(len(outline)):
            a, b = outline[i], outline[(i + 1) % len(outline)]
            self.face([(0, y, 0), (a[0], y, a[1]), (b[0], y, b[1])], [uv((0, 0)), uv(a), uv(b)], paint, (0, 1, 0))

    def rows_of(self, outline, y, paint, texels, strip):
        """Convex outline cut into bands as deep as the strip, every other one upside down"""
        z0, z1 = min(q[1] for q in outline), max(q[1] for q in outline)
        count = int(math.ceil((z1 - z0) * texels / strip))
        for band in range(count):
            low, high = z1 - band * strip / texels, z1 - (band + 1) * strip / texels
            part = list(outline)
            for limit, sign in ((low, 1), (high, -1)):
                cut = []
                for i, a in enumerate(part):
                    b = part[(i + 1) % len(part)]
                    da, db = sign * (limit - a[1]), sign * (limit - b[1])
                    if da >= 0: cut.append(a)
                    if (da > 0) != (db > 0) and abs(da - db) > 1e-9: cut.append((a[0] + (b[0] - a[0]) * da / (da - db), limit))
                part = cut
            if len(part) < 3: continue
            at = lambda z: (low - z) * texels / strip if band % 2 == 0 else 1 - (low - z) * texels / strip
            self.face([(q[0], y, q[1]) for q in part], [(2 + q[0] * texels / WIDTH, at(q[1])) for q in part], paint, (0, 1, 0))

    def box(self, w, h, d, paint, x=0.0, y=0.0, z=0.0, top=None, turn=0.0, foot=None, bottom=False):
        with self.at(x, z, y, turn):
            o = self.ring(w, d)
            low = 0.0 if foot is None else foot
            self.walls(o, low, h, paint)
            self.cover(o, h, top or paint)
            if bottom: self.face([(q[0], low, q[1]) for q in reversed(o)], [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], paint.shade(0.6), (0, -1, 0))

    def steps(self, w, d, count, rise, tread, paint, x=0.0, z=0.0, y=0.0, sides=True):
        """Stepped base; returns the height of its top"""
        for i in range(count):
            self.box(w - 2 * tread * i, rise, d - 2 * tread * i, paint, x, y + i * rise, z, foot=FOOT if i == 0 and y == 0 else 0)
        return y + count * rise

    def stairs(self, w, x, y0, y1, z0, z1, paint, count=None):
        """Flight climbing from the front (z0) to the back (z1)"""
        count = count or max(2, int((y1 - y0) / 0.008))
        if self.far: count = 1
        if count == 1: return self.sheet((x - w / 2, y0, z0), (x + w / 2, y0, z0), (x + w / 2, y1, z1), (x - w / 2, y1, z1), paint)
        for i in range(count):
            h = y0 + (y1 - y0) * (i + 1) / count
            low = y0 + (y1 - y0) * i / count
            z = z0 + (z1 - z0) * i / count
            back = z0 + (z1 - z0) * (i + 1) / count
            self.sheet((x - w / 2, low, z), (x + w / 2, low, z), (x + w / 2, h, z), (x - w / 2, h, z), paint.shade(0.86))
            self.sheet((x - w / 2, h, z), (x + w / 2, h, z), (x + w / 2, h, back), (x - w / 2, h, back), paint.shade(1.06))

    # --- roofs ---

    def slope(self, a, b, c, d, paint, thick, fascia=None):
        """Roof plane given by its corners at the eaves (a, b) and the ridge (c, d), with a visible edge along the eaves"""
        u0 = self.rng.integers(0, 64) / 64
        a, b, c, d = (np.array(q, float) for q in (a, b, c, d))
        texels = TEXELS / paint.scale
        across = (b - a) / np.linalg.norm(b - a)
        rise = np.linalg.norm(np.cross(b - a, d - a)) / np.linalg.norm(b - a)
        v1 = min(1.0, rise * texels / self.heights[paint.strip])
        if v1 > 0.8: v1 = 1.0
        us = [u0 + float(np.dot(q - a, across)) * texels / WIDTH for q in (a, b, c, d)]
        self.face([a, b, c, d], [(us[0], 0), (us[1], 0), (us[2], v1), (us[3], v1)], paint)
        if thick > 0 and self.fine:
            down = np.array((0, -thick, 0))
            edge = fascia or paint.shade(0.55)
            self.face([a + down, b + down, b, a], [(us[0], 0), (us[1], 0), (us[1], 0.08), (us[0], 0.08)], edge)

    def gable(self, w, d, y, rise, paint, wall, over=0.010, x=0.0, z=0.0, turn=0.0, thick=0.004, ridge=True, end=None):
        """Pitched roof over a block w by d, ridge along x"""
        with self.at(x, z, y, turn):
            hw, hd = w / 2 + (over * 0.7 if end is None else end), d / 2 + over
            drop = rise / (d / 2) * over
            for s in (1, -1):
                self.slope((-hw * s, -drop, hd * s), (hw * s, -drop, hd * s), (hw * s, rise, 0), (-hw * s, rise, 0), paint, thick)
            # Gable walls, set back under the verge
            for s in (1, -1):
                self.face([(s * w / 2, -0.001, s * d / 2), (s * w / 2, -0.001, -s * d / 2), (s * w / 2, rise - 0.001, 0)],
                          [(0, 0), (d * TEXELS / WIDTH, 0), (d * TEXELS / WIDTH / 2, min(1, rise * TEXELS / self.heights[wall.strip]))], wall)
                if self.fine and thick > 0:
                    for t in (1, -1):    # verge
                        a, b = np.array((s * hw, -drop, t * s * hd)), np.array((s * hw, rise, 0.0))
                        q = [a - (0, thick, 0), b - (0, thick, 0), b, a]
                        if t < 0: q = [q[1], q[0], q[3], q[2]]
                        self.face(q, [(0, 0), (0.2, 0), (0.2, 0.1), (0, 0.1)], paint.shade(0.6))
            if ridge and self.fine: self.ridge((-hw, rise, 0), (hw, rise, 0), paint, 0.0045 if thick < 0.008 else 0.009)

    def ridge(self, a, b, paint, size=0.0045):
        """Row of ridge tiles"""
        a, b = np.array(a, float), np.array(b, float)
        along = b - a
        side = np.cross(along, (0, 1, 0))
        side = side / np.linalg.norm(side) * size
        up = np.array((0, size * 0.9, 0))
        u = np.linalg.norm(along) * TEXELS / WIDTH
        top = paint.shade(1.10)
        for s in (1, -1):
            q = [a + s * side - up * 0.4, b + s * side - up * 0.4, b + up, a + up]
            if s < 0: q = [q[1], q[0], q[3], q[2]]
            self.face(q, [(0, 0.05), (u, 0.05), (u, 0.16), (0, 0.16)], top)

    def hip(self, w, d, y, rise, paint, over=0.012, x=0.0, z=0.0, turn=0.0, thick=0.004, top=0.0, ridge=True):
        """Hipped roof; ridge along the longer side. [top] cuts it off at that share of its height"""
        if d > w: return self.hip(d, w, y, rise, paint, over, x, z, turn + math.pi / 2, thick, top, ridge)
        with self.at(x, z, y, turn):
            hw, hd = w / 2 + over, d / 2 + over
            drop = rise / (d / 2) * over
            r = hw - hd                    # half the ridge
            low = [(-hw, -drop, hd), (hw, -drop, hd), (hw, -drop, -hd), (-hw, -drop, -hd)]
            a, b = (-r, rise, 0), (r, rise, 0)
            self.slope(low[0], low[1], b, a, paint, thick)
            self.slope(low[2], low[3], a, b, paint, thick)
            self.slope(low[1], low[2], b, b, paint, thick)
            self.slope(low[3], low[0], a, a, paint, thick)
            if ridge and self.fine:
                if r > 0.004: self.ridge(a, b, paint)
                for corner, end in ((low[0], a), (low[1], b), (low[2], b), (low[3], a)): self.ridge(corner, end, paint, 0.0035)

    def lean(self, w, d, y0, y1, paint, wall, x=0.0, z=0.0, turn=0.0, over=0.008):
        """Shed roof falling towards +z, from y1 at the back to y0, with its side walls down to the ground"""
        with self.at(x, z, 0, turn):
            k = (y1 - y0) / d
            hw = w / 2 + over * 0.6
            self.slope((-hw, y0 - k * over, d / 2 + over), (hw, y0 - k * over, d / 2 + over), (hw, y1, -d / 2), (-hw, y1, -d / 2), paint, 0.0035)
            self.walls([(-w / 2, d / 2), (w / 2, d / 2)], 0, y0, wall, below=-FOOT, skip=(1,))
            for s in (1, -1):
                q = [(s * w / 2, FOOT, s * d / 2), (s * w / 2, FOOT, -s * d / 2), (s * w / 2, y1 if s > 0 else y0, -s * d / 2), (s * w / 2, y0 if s > 0 else y1, s * d / 2)]
                u = d * TEXELS / WIDTH
                self.face(q, [(0, 0), (u, 0), (u, 1), (0, 0.8)], wall.on("plaster") if wall.strip in STOREYS else wall)

    def terrace(self, w, d, y, paint, wall, parapet=0.012, x=0.0, z=0.0, width=0.006):
        """Flat roof behind a parapet"""
        with self.at(x, z, y):
            if self.far: return self.cover(self.ring(w, d), parapet, paint)
            o, i = self.ring(w, d), self.ring(w - 2 * width, d - 2 * width)
            self.walls(o, 0, parapet, wall)
            self.walls([i[1], i[0], i[3], i[2]], 0, parapet, wall.shade(0.9))
            for k in range(4):
                a, b, c, e = o[k], o[(k + 1) % 4], i[(k + 1) % 4], i[k]
                self.face([(q[0], parapet, q[1]) for q in (a, b, c, e)], [(0, 0.4), (0.1, 0.4), (0.1, 0.6), (0, 0.6)], wall.shade(1.08), (0, 1, 0))
            self.cover(i, 0.001, paint)

    # --- round things ---

    def lathe(self, profile, sides, paint, x=0.0, y=0.0, z=0.0, turn=0.0, repeat=None, fit=False, smooth=True, arc=1.0, closed=True, start=0.0):
        """Round body from (radius, height) pairs, bottom to top. [repeat]: whole texture repeats or bays around. Each piece of the outline
        gets the strip's height unless [fit] spreads it once over the whole outline."""
        profile = [(float(r), float(h)) for r, h in profile]
        if self.far: sides = max(5, int(round(sides * 0.6)))
        n = len(profile)
        lengths = [0.0]
        for i in range(1, n): lengths.append(lengths[-1] + math.hypot(profile[i][0] - profile[i - 1][0], profile[i][1] - profile[i - 1][1]))
        radius = max(r for r, _ in profile)
        texels = TEXELS / paint.scale
        around = 2 * math.pi * radius * arc * texels / WIDTH if repeat is None else repeat / BAYS if paint.strip in STOREYS else repeat
        strip = self.heights[paint.strip]
        def normal(i, piece):
            parts = [piece] if not smooth else [k for k in (i - 1, i) if 0 <= k < n - 1]
            nr = nh = 0.0
            for k in parts:
                dr, dh = profile[k + 1][0] - profile[k][0], profile[k + 1][1] - profile[k][1]
                le = math.hypot(dr, dh) or 1
                nr += dh / le
                nh -= dr / le
            le = math.hypot(nr, nh) or 1
            return nr / le, nh / le
        with self.at(x, z, y, turn):
            for k in range(n - 1):
                (r0, h0), (r1, h1) = profile[k], profile[k + 1]
                if r0 < 1e-6 and r1 < 1e-6: continue
                if r1 < 1e-6 and h1 - h0 < 1e-6 and r0 > 0.05:      # level ground, not to be drawn together towards the middle
                    self.cover([(math.sin(2 * math.pi * s / sides) * r0, math.cos(2 * math.pi * s / sides) * r0) for s in range(sides)], h0, paint)
                    continue
                rows = []
                for i in (k, k + 1):
                    nr, nh = normal(i, k)
                    v = lengths[i] / lengths[-1] if fit else 0.0 if i == k else min(1.0, (lengths[k + 1] - lengths[k]) * texels / strip) if paint.strip not in STOREYS else 1.0
                    row = []
                    for s in range(sides + 1):
                        a = 2 * math.pi * (start + arc * s / sides)
                        row.append(self.vertex((math.sin(a) * profile[i][0], profile[i][1], math.cos(a) * profile[i][0]), (math.sin(a) * nr, nh, math.cos(a) * nr),
                                               around * s / sides, v, paint))
                    rows.append(row)
                for s in range(sides):
                    if r0 > 1e-6: self.tri.append((rows[0][s], rows[0][s + 1], rows[1][s + 1]))
                    if r1 > 1e-6: self.tri.append((rows[0][s], rows[1][s + 1], rows[1][s]))

    def disc(self, r, y, paint, sides=12, x=0.0, z=0.0):
        if self.far: sides = max(5, int(round(sides * 0.6)))
        self.cover([(x + math.sin(2 * math.pi * i / sides) * r, z + math.cos(2 * math.pi * i / sides) * r) for i in range(sides)], y, paint)

    def column(self, x, z, y, h, r, paint, sides=8, capital=True, base=True):
        """Tapering shaft on a plinth, under a slab"""
        if self.far: sides = 4
        cap = r * 0.9 if capital and self.fine else 0
        foot = r * 0.6 if base and self.fine else 0
        self.lathe([(r, y + foot), (r * 0.84, y + h - cap)], sides, paint, x, 0, z, repeat=max(1, int(sides / 4)) * 0.25)
        if cap: self.box(r * 2.5, cap, r * 2.5, paint.on("marble"), x, y + h - cap, z)
        if foot: self.box(r * 2.5, foot, r * 2.5, paint.on("marble"), x, y, z)

    def colonnade(self, x0, z0, x1, z1, count, y, h, r, paint, sides=8, ends=True, capital=True):
        if self.far and count > 4: count = max(3, count // 2 + 1)
        for i in range(count):
            if not ends and i in (0, count - 1): continue
            t = i / (count - 1)
            self.column(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, y, h, r, paint, sides, capital)

    def dome(self, r, h, y, paint, sides=14, x=0.0, z=0.0, rings=5, tip=0.0):
        if self.far: rings = 3
        profile = [(r * math.cos(math.pi / 2 * i / rings), y + h * math.sin(math.pi / 2 * i / rings)) for i in range(rings + 1)]
        self.lathe(profile, sides, paint, x, 0, z, fit=True, repeat=0.5)
        if tip: self.lathe([(r * 0.06, y + h - 0.002), (0, y + h + tip)], 5, Paint("metal", (0.95, 0.74, 0.30)), x, 0, z)

    def vault(self, w, d, y, rise, paint, wall, x=0.0, z=0.0, turn=0.0, over=0.004, parts=8):
        """Barrel roof, ridge along x"""
        if self.far: parts = 4
        with self.at(x, z, y, turn):
            hw = w / 2 + over
            points = [(math.cos(math.pi * i / parts) * (d / 2 + over), math.sin(math.pi * i / parts) * rise) for i in range(parts + 1)]
            u = 2 * hw * TEXELS / WIDTH
            for i in range(parts):
                (z0, y0), (z1, y1) = points[i], points[i + 1]
                rows = []
                for (pz, py), t in (((z0, y0), i), ((z1, y1), i + 1)):
                    a = math.pi * t / parts
                    n = (0, math.sin(a), math.cos(a))
                    v = 1 - abs(1 - 2 * t / parts)
                    rows.append((self.vertex((-hw, py, pz), n, 0, v, paint), self.vertex((hw, py, pz), n, u, v, paint)))
                (a0, b0), (a1, b1) = rows
                self.tri += [(a0, b0, b1), (a0, b1, a1)]
            for s in (1, -1):
                ring = [(s * w / 2, py, pz * s) for pz, py in points]
                self.face(ring, [(pz * TEXELS / WIDTH, min(1, py * TEXELS / self.heights[wall.strip])) for pz, py in points], wall)

    def arch(self, w, h, d, open_w, open_h, paint, x=0.0, y=0.0, z=0.0, turn=0.0, parts=6, top=None, round_=True, foot=0.0):
        """Block with a passage through it from front to back"""
        if self.far: parts = 2
        with self.at(x, z, y, turn):
            r = open_w / 2
            spring = open_h - r if round_ else open_h
            curve = [(-r, foot)] + ([(-math.cos(math.pi * i / parts) * r, spring + math.sin(math.pi * i / parts) * r) for i in range(parts + 1)] if round_ else [(-r, open_h), (r, open_h)]) + [(r, foot)]
            texels = TEXELS / paint.scale
            strip = self.heights[paint.strip]
            def uv(px, py): return (px * texels / WIDTH, min(1, max(0, py - foot) * min(texels, strip / (h - foot)) / strip))
            for s in (1, -1):
                f = lambda px, py: (px * s, py, d / 2 * s)
                quads = [[(-w / 2, foot), (-r, foot), (-r, spring), (-w / 2, spring)], [(r, foot), (w / 2, foot), (w / 2, spring), (r, spring)]]
                for q in quads: self.face([f(*p) for p in q], [uv(*p) for p in q], paint)
                upper = [p for p in curve if p[1] >= spring - 1e-6]
                for i in range(len(upper) - 1):
                    q = [upper[i], upper[i + 1], (upper[i + 1][0] if i + 1 < len(upper) - 1 else w / 2, h), (upper[i][0] if i else -w / 2, h)]
                    self.face([f(*p) for p in q], [uv(*p) for p in q], paint)
                for q in ([(-w / 2, spring), (-r, spring), (-w / 2, h)], [(r, spring), (w / 2, spring), (w / 2, h)]):
                    self.face([f(*p) for p in q], [uv(*p) for p in q], paint)
            for i in range(len(curve) - 1):   # inside of the passage
                (ax, ay), (bx, by) = curve[i], curve[i + 1]
                self.face([(ax, ay, d / 2), (ax, ay, -d / 2), (bx, by, -d / 2), (bx, by, d / 2)], [(0, 0.2), (0.05, 0.2), (0.05, 0.6), (0, 0.6)], paint.shade(0.62))
            for s in (1, -1):
                self.sheet((s * w / 2, foot, s * d / 2), (s * w / 2, foot, -s * d / 2), (s * w / 2, h, -s * d / 2), (s * w / 2, h, s * d / 2), paint)
            self.cover(self.ring(w, d), h, top or paint)

    def bar(self, a, b, r, paint, r1=None, sides=4):
        """Beam, pole or rope between two points"""
        a, b = np.array(a, float), np.array(b, float)
        r1 = r if r1 is None else r1
        along = (b - a) / np.linalg.norm(b - a)
        side = np.cross(along, (0, 1, 0) if abs(along[1]) < 0.9 else (1, 0, 0))
        side /= np.linalg.norm(side)
        up = np.cross(side, along)
        u = np.linalg.norm(b - a) * TEXELS / WIDTH
        ids = []
        for i in range(sides + 1):
            t = 2 * math.pi * i / sides
            n = side * math.cos(t) + up * math.sin(t)
            ids.append((self.vertex(a + n * r, n, 0, i / sides * 0.5, paint), self.vertex(b + n * r1, n, u, i / sides * 0.5, paint)))
        for i in range(sides):
            (a0, b0), (a1, b1) = ids[i], ids[i + 1]
            self.tri += [(a0, b1, a1), (a0, b0, b1)]
        if self.fine and r1 > 0.0015:
            tip = [self.vertex(self.pos_local(b, side, up, r1, 2 * math.pi * i / sides), along, 0.02, 0.2, paint) for i in range(sides)]
            for i in range(1, sides - 1): self.tri.append((tip[0], tip[i + 1], tip[i]))

    @staticmethod
    def pos_local(b, side, up, r, t): return b + (side * math.cos(t) + up * math.sin(t)) * r

    def flag(self, x, y, z, h, size, first=NATION1, second=NATION2):
        """Nation's banner on a pole, streaming to the right"""
        self.bar((x, y - 0.005, z), (x, y + h, z), 0.0022, Paint("planks", (0.50, 0.38, 0.26)), 0.0016, 3)
        parts = 1 if self.far else 4
        for s in (1, -1):
            for i in range(parts):
                t0, t1 = i / parts, (i + 1) / parts
                def p(t, low): return (x + size * t, y + h - size * (0.10 * t) - (size * 0.55 if low else 0) * (1 - 0.25 * t), z + math.sin(t * 4.5) * size * 0.10)
                q = [p(t0, 1), p(t1, 1), p(t1, 0), p(t0, 0)]
                if s < 0: q = [q[1], q[0], q[3], q[2]]
                self.face(q, [(t0 * .1, 0), (t1 * .1, 0), (t1 * .1, 1), (t0 * .1, 1)], Paint("cloth", (1, 1, 1), second if i == 0 and parts > 1 else first))

    def crown(self, x, y, z, r, h, paint=None, sides=7, upright=False):
        """Tree crown or bush. Uneven, dark below"""
        paint = paint or Paint("foliage", (0.55, 0.62, 0.50))
        profile = [(0.05, 0), (0.85, 0.22), (1.0, 0.45), (0.72, 0.80), (0, 1)] if not upright else [(0.4, 0), (1.0, 0.18), (0.80, 0.55), (0.40, 0.86), (0, 1)]
        if self.far: sides, profile = 5, [profile[0], profile[2], profile[4]]
        start = len(self.pos)
        self.lathe([(a * r, b * h) for a, b in profile], sides, paint, x, y, z, turn=float(self.rng.uniform(0, 6)))
        for i in range(start, len(self.pos)):
            rel = (self.pos[i][1] - self.pos[start][1]) / (h * self.stack[-1][5])
            self.col[i] = tuple(c * (0.55 + 0.6 * rel) for c in self.col[i])

    def tree(self, x, z, h, y=0.0, kind="round"):
        trunk = Paint("planks", (0.42, 0.32, 0.24))
        if kind == "cypress":
            self.crown(x, y + h * 0.08, z, h * 0.13, h * 0.92, Paint("foliage", (0.30, 0.40, 0.34)), 6, upright=True)
        elif kind == "pine":      # umbrella pine
            self.bar((x, y - 0.01, z), (x + h * 0.05, y + h * 0.7, z), h * 0.035, trunk, h * 0.02, 3)
            self.crown(x + h * 0.05, y + h * 0.62, z, h * 0.42, h * 0.34, Paint("foliage", (0.38, 0.48, 0.34)), 8)
        elif kind == "palm":
            self.bar((x, y - 0.01, z), (x + h * 0.08, y + h * 0.86, z), h * 0.04, Paint("planks", (0.60, 0.48, 0.34)), h * 0.025, 4)
            leaf = Paint("foliage", (0.52, 0.62, 0.36))
            for i in range(5 if self.far else 8):
                a = i * 2 * math.pi / (5 if self.far else 8) + h * 40
                dx, dz = math.cos(a), math.sin(a)
                c = np.array((x + h * 0.08, y + h * 0.86, z))
                mid, tip = c + (dx * h * 0.26, h * 0.10, dz * h * 0.26), c + (dx * h * 0.46, -h * 0.10, dz * h * 0.46)
                side = np.array((-dz, 0, dx)) * h * 0.075
                for q in ([c, mid - side, tip, mid + side],): self.face(q if (np.cross(q[1] - q[0], q[2] - q[0])[1] > 0) else q[::-1], [(0, 0), (.02, .5), (.05, 1), (.03, .5)], leaf, (dx * 0.3, 0.95, dz * 0.3))
        else:
            self.bar((x, y - 0.01, z), (x, y + h * 0.45, z), h * 0.045, trunk, h * 0.03, 3)
            self.crown(x, y + h * 0.22, z, h * 0.36, h * 0.78, sides=7)

    # --- result ---

    def arrays(self):
        """Position, normal, u, v from the strip's foot, colour, slot, strip name, triangles"""
        return dict(pos=np.array(self.pos, np.float64), nor=np.array(self.nor, np.float64), uv=np.array(self.uv, np.float64), col=np.array(self.col, np.float64),
                    slot=np.array(self.slot, np.int32), strip=list(self.strip), light=np.array(self.light, np.float64), tri=np.array(self.tri, np.int64))


def occlusion(m, rays=96, reach=0.22, ground=True, seed=3, only=None):
    """How much of the sky each vertex sees, 0 to 1, by casting rays against the model and the ground"""
    import trimesh
    pos, nor, tri = m["pos"], m["nor"], m["tri"]
    v, f = pos, tri
    if ground:
        g = np.array([(-3, 0, 3), (3, 0, 3), (3, 0, -3), (-3, 0, -3)], float) + (0, -0.0005, 0)
        f = np.concatenate([tri, np.array([(0, 1, 2), (0, 2, 3)]) + len(v)])
        v = np.concatenate([pos, g])
    mesh = trimesh.Trimesh(v, f, process=False)
    # Look from a little inside the triangles around the vertex, or neighbours sharing the edge would hide everything
    centre = np.zeros_like(pos)
    count = np.zeros(len(pos))
    mid = pos[tri].mean(1)
    for k in range(3):
        np.add.at(centre, tri[:, k], mid)
        np.add.at(count, tri[:, k], 1)
    centre /= np.maximum(count, 1)[:, None]
    n = nor / np.maximum(np.linalg.norm(nor, axis=1), 1e-9)[:, None]

    def look(which, inside, rng):
        start = pos[which] + (centre[which] - pos[which]) * inside
        start[:, 1] = np.maximum(start[:, 1], 0.002)
        normal = n[which]
        seen = np.zeros(len(start))
        for _ in range(rays):
            d = rng.normal(size=start.shape)
            d /= np.linalg.norm(d, axis=1)[:, None]
            d = d + normal * 1.02
            d /= np.linalg.norm(d, axis=1)[:, None]
            hit = mesh.ray.intersects_first(start + normal * 0.0012, d)
            blocked = hit >= 0
            if blocked.any():
                # Only what is near counts
                t = hit[blocked]
                a = v[f[t][:, 0]]
                nn = np.cross(v[f[t][:, 1]] - a, v[f[t][:, 2]] - a)
                denominator = (nn * d[blocked]).sum(1)
                distance = np.abs(((a - start[blocked]) * nn).sum(1) / np.where(np.abs(denominator) < 1e-12, 1e-12, denominator))
                seen[blocked] += np.clip(distance / reach, 0, 1) ** 0.8
            seen[~blocked] += 1
        return seen / rays

    rng = np.random.default_rng(seed)
    if only is not None: return look(only, 0.0, rng)
    seen = look(np.arange(len(pos)), 0.10, rng)
    # A post or a plinth may cover the very corner of a face, which would make all of it black: look again from further in
    covered = np.nonzero(seen < 0.20)[0]
    if len(covered): seen[covered] = np.maximum(seen[covered], 0.75 * look(covered, 0.40, rng))
    return seen


def follow_shade(a, rays=96, passes=2, least=0.016, differs=0.075):
    """Cuts large triangles where the light on them changes, as under eaves and along the ground: light is only known at corners"""
    for _ in range(passes):
        pos, tri, ao = a["pos"], a["tri"], a["ao"]
        edges = {}
        for t in tri:
            sides = sorted(((np.linalg.norm(pos[t[i]] - pos[t[(i + 1) % 3]]), tuple(sorted((int(t[i]), int(t[(i + 1) % 3]))))) for i in range(3)), reverse=True)
            if sides[0][0] > least: edges[sides[0][1]] = 0
        if not edges: break
        keys = list(edges)
        i, j = np.array([k[0] for k in keys]), np.array([k[1] for k in keys])
        mid = {k: (a[k][i] + a[k][j]) / 2 for k in ("pos", "nor", "uv", "col", "light")}
        mid["nor"] /= np.maximum(np.linalg.norm(mid["nor"], axis=1), 1e-9)[:, None]
        n = len(pos)
        # Seen from the middle of each edge, as part of the same solid
        light = occlusion(dict(pos=np.concatenate([pos, mid["pos"]]), nor=np.concatenate([a["nor"], mid["nor"]]), tri=tri), rays, only=np.arange(n, n + len(keys)))
        wanted = [k for k in range(len(keys)) if abs(light[k] - (ao[i[k]] + ao[j[k]]) / 2) > differs and pos[[i[k], j[k]], 1].max() > 0]
        if not wanted: break
        number = {keys[k]: n + q for q, k in enumerate(wanted)}
        for k in ("pos", "nor", "uv", "col", "light"): a[k] = np.concatenate([a[k], mid[k][wanted]])
        a["ao"] = np.concatenate([ao, light[wanted]])
        a["slot"] = np.concatenate([a["slot"], a["slot"][i[wanted]]])
        a["strip"] = a["strip"] + [a["strip"][i[k]] for k in wanted]
        out = []
        def cut(t, depth=0):
            if depth < 3:
                for q in range(3):
                    x, y, z = t[q], t[(q + 1) % 3], t[(q + 2) % 3]
                    m = number.get((min(x, y), max(x, y)))
                    if m is not None:
                        cut((x, m, z), depth + 1)
                        cut((m, y, z), depth + 1)
                        return
            out.append(t)
        for t in tri: cut(tuple(int(q) for q in t))
        a["tri"] = np.array(out, np.int64)
    return a

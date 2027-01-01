"""Builds a patch of a wall, roof or street as geometry, in metres: x along it, y up it, z out of it. It repeats in x, and in y unless it has a foot.

Every vertex says what it is made of:
  color  relative to the material's base colour where mask is 1; a colour of its own (linear) where mask is 0
  mask   1: the material itself. 0: something else, such as mortar, earth or glass
  rough  factor on the material's roughness where mask is 1, roughness itself where it is 0
No Blender in here: bake.py hands the result over.
"""
import math
import numpy as np


class Patch:
    def __init__(self, width, height, seed, second=(0.3, 0.27, 0.22), tiles_up=True):
        self.w, self.h, self.second, self.tiles_up = width, height, np.array(second, float), tiles_up
        self.rng = np.random.default_rng(seed)
        self.v, self.f, self.c, self.m, self.r = [], [], [], [], []
        self.count = 0
        self.lattices = {}

    def noise(self, x, y, cell, seed=0, octaves=3, cell_y=None):
        """Smooth, about -1 to 1, repeating with the patch"""
        x, y = np.asarray(x, float), np.asarray(y, float)
        total, weight, whole = 0.0, 1.0, 0.0
        cell_y = cell_y or cell
        for o in range(octaves):
            nx, ny = max(1, round(self.w / cell)), max(1, round(self.h / cell_y))
            key = (nx, ny, seed, o)
            if key not in self.lattices: self.lattices[key] = np.random.default_rng([seed + 17, o, nx, ny]).uniform(-1, 1, (ny, nx))
            g = self.lattices[key]
            fx, fy = x / self.w * nx, y / self.h * ny
            ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int)
            tx, ty = fx - ix, fy - iy
            tx, ty = tx * tx * tx * (tx * (tx * 6 - 15) + 10), ty * ty * ty * (ty * (ty * 6 - 15) + 10)
            a = g[iy % ny, ix % nx] * (1 - tx) + g[iy % ny, (ix + 1) % nx] * tx
            b = g[(iy + 1) % ny, ix % nx] * (1 - tx) + g[(iy + 1) % ny, (ix + 1) % nx] * tx
            total = total + weight * (a * (1 - ty) + b * ty)
            whole += weight
            weight *= 0.55
            cell, cell_y = cell / 2, cell_y / 2
        return total / whole * 1.5

    def add(self, v, f, color, mask=1.0, rough=1.0):
        """Also enters copies where it reaches over an edge, which is what makes the patch repeat"""
        v, f = np.asarray(v, float), np.asarray(f, int)
        n = len(v)
        color = np.broadcast_to(np.asarray(color, float), (n, 3))
        mask, rough = np.broadcast_to(np.asarray(mask, float), (n,)), np.broadcast_to(np.asarray(rough, float), (n,))
        margin = 0.35 * min(self.w, self.h, 1.5)        # what lies just beyond the edge darkens it too
        x0, x1, y0, y1 = v[:, 0].min(), v[:, 0].max(), v[:, 1].min(), v[:, 1].max()
        for i in (-1, 0, 1):
            # What runs all along is there already; twice in one place it would shade itself
            if i and x1 - x0 >= self.w: continue
            if x1 + i * self.w < -margin or x0 + i * self.w > self.w + margin: continue
            for j in ((-1, 0, 1) if self.tiles_up else (0,)):
                if y1 + j * self.h < -margin or y0 + j * self.h > self.h + margin: continue
                self.v.append(v + (i * self.w, j * self.h, 0)); self.f.append(f + self.count)
                self.c.append(color); self.m.append(mask); self.r.append(rough)
                self.count += n

    def arrays(self):
        return tuple(np.concatenate(a) for a in (self.v, self.f, self.c, self.m, self.r))

    def tone(self, spread, hue=0.0):
        """Of one brick or tile: a factor for each channel"""
        f, w = math.exp(self.rng.normal(0, spread)), self.rng.normal(0, hue)
        return np.array([f * (1 + w), f, f * (1 - w)])

    # --- pieces ---

    def bed(self, z, step=0.04, bumps=0.004, cell=0.15, color=None, mask=0.0, rough=0.95, tone=0.15, height=None):
        """What everything lies in, or a whole surface: a fine grid. height(x, y) is added to z"""
        m = 0.35 * min(self.w, self.h, 1.5)
        nx, ny = int(math.ceil((self.w + 2 * m) / step)) + 1, int(math.ceil((self.h + (2 * m if self.tiles_up else 0)) / step)) + 1
        x = np.linspace(-m, self.w + m, nx)
        y = np.linspace(-m, self.h + m, ny) if self.tiles_up else np.linspace(0, self.h, ny)
        X, Y = (a.ravel() for a in np.meshgrid(x, y))
        Z = z + bumps * self.noise(X, Y, cell, 1)
        if height is not None: Z = Z + height(X, Y)
        i = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel()
        c = color(X, Y) if callable(color) else np.asarray(self.second if color is None else color, float) * (1 + tone * self.noise(X, Y, cell * 1.5, 2))[:, None]
        mask = mask(X, Y) if callable(mask) else np.full(len(X), mask)
        rough = rough(X, Y) if callable(rough) else np.full(len(X), rough)
        self.v.append(np.stack([X, Y, Z], 1)); self.f.append(np.stack([i, i + 1, i + nx + 1, i + nx], 1) + self.count)
        self.c.append(c); self.m.append(mask); self.r.append(rough)
        self.count += len(X)

    def stone(self, outline, top, depth, chamfer=0.01, bulge=0.0, rough_face=0.0, cell=0.08, chips=0.0, tilt=(0, 0), tone=(1, 1, 1), step=0.05, grain=0.08, rough=1.0, mask=1.0, edge_tone=0.12, seed=None, groove=None):
        """A dressed or natural stone, a brick, a slab: convex outline, worn arrises, a face that bulges and is uneven"""
        p = np.asarray(outline, float)
        if len(p) < 3: return
        q = np.roll(p, -1, 0)
        points = []
        for a, b in zip(p, q):
            n = max(1, int(round(np.linalg.norm(b - a) / step)))
            points.append(a + (b - a) * (np.arange(n) / n)[:, None])
        p = np.concatenate(points)
        centre = p.mean(0)
        reach = np.linalg.norm(p - centre, axis=1)
        size = float(reach.mean())
        if size < 1e-4: return
        seed = int(self.rng.integers(1 << 20)) if seed is None else seed
        inward = (centre - p) / np.maximum(reach, 1e-9)[:, None]
        if chips > 0: p = p + inward * (np.maximum(0, self.noise(p[:, 0], p[:, 1], 0.06 + size * 0.2, seed, 2) - 0.25) * chips * size * 0.35)[:, None]
        # Never narrower than the stone
        inset = min(chamfer, 0.3 * size)
        rings = max(3, int(round(size / step)))
        ts = [0.0, 0.0, 0.35 * inset / size, inset / size] + [inset / size + (1 - inset / size) * k / rings for k in range(1, rings)] + [0.999]
        zs = [-depth, -chamfer, -chamfer * 0.35, 0.0] + [0.0] * rings
        n = len(p)
        v, c, m = [], [], []
        for k, (t, z) in enumerate(zip(ts, zs)):
            xy = p + (centre - p) * t
            zz = np.full(n, top + z)
            if k > 0:
                zz = zz + bulge * (1 - (1 - t) ** 2.5) + (xy - centre) @ np.array(tilt)
                zz = zz + rough_face * self.noise(xy[:, 0], xy[:, 1], cell, seed, 3) * min(1.0, 0.3 + t * 4)
                if groove is not None: zz = zz + groove(xy[:, 0], xy[:, 1])
            v.append(np.column_stack([xy, zz]))
            c.append((1 + grain * self.noise(xy[:, 0], xy[:, 1], cell * 1.3, seed + 5, 3)) * (1 + (edge_tone if 0 < k < 4 else 0)))
        v, c = np.concatenate(v), np.concatenate(c)
        ring = np.arange(n)
        f = []
        for k in range(len(ts) - 1): f.append(np.stack([k * n + ring, k * n + (ring + 1) % n, (k + 1) * n + (ring + 1) % n, (k + 1) * n + ring], 1))
        self.add(v, np.concatenate(f), c[:, None] * np.asarray(tone, float), mask, rough)

    def block(self, x0, x1, y0, y1, top, depth, **more): self.stone([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], top, depth, **more)

    def curved(self, xs, zs, y0, y1, z0, z1, thick, tone=(1, 1, 1), mask=1.0, rough=1.0, rows=5, turn=0.0, grain=0.10, seed=0, under=0.55):
        """A tile or sheet with the section (xs, zs), from its lower end y0 to y1, resting at z0 and z1, with the thickness showing at the lower end"""
        xs, zs = np.asarray(xs, float), np.asarray(zs, float)
        n = len(xs)
        ts = np.linspace(0, 1, rows)
        mid = (xs[0] + xs[-1]) / 2
        v, c = [], []
        for k, t in enumerate([0.0] + list(ts)):
            y = y0 + (y1 - y0) * t
            z = zs + z0 + (z1 - z0) * t - (thick if k == 0 else 0)
            x = xs + turn * (y - y0)
            v.append(np.column_stack([x, np.full(n, y), z]))
            c.append((1 + grain * self.noise(x, np.full(n, y), 0.07, seed + 40, 3)) * (under if k == 0 else 1.0))
        i = (np.arange(rows)[:, None] * n + np.arange(n - 1)[None]).ravel()
        # The sides, where it has an edge
        v, c = np.concatenate(v), np.concatenate(c)
        f = np.stack([i, i + 1, i + n + 1, i + n], 1)
        self.add(v, f, c[:, None] * np.asarray(tone, float), mask, rough)

    def strand(self, a, b, r0, r1, tone=(1, 1, 1), mask=1.0, rough=1.0, sides=5, flat=1.0):
        """A stalk, stick or round beam from a to b, or along many at once: a and b may be lists of points"""
        a, b = np.atleast_2d(np.asarray(a, float)), np.atleast_2d(np.asarray(b, float))
        n = len(a)
        along = b - a
        along /= np.linalg.norm(along, axis=1)[:, None]
        side = np.cross(along, (0, 0, 1.0))
        side /= np.maximum(np.linalg.norm(side, axis=1), 1e-9)[:, None]
        up = np.cross(side, along)
        angle = 2 * np.pi * np.arange(sides) / sides
        around = side[:, None] * np.cos(angle)[None, :, None] + up[:, None] * np.sin(angle)[None, :, None] * flat
        r0, r1 = np.broadcast_to(r0, (n,)), np.broadcast_to(r1, (n,))
        v = np.concatenate([a[:, None] + around * r0[:, None, None], b[:, None] + around * r1[:, None, None]], 1).reshape(-1, 3)
        k = np.arange(sides)
        one = np.stack([k, (k + 1) % sides, (k + 1) % sides + sides, k + sides], 1)
        f = (one[None] + (np.arange(n) * 2 * sides)[:, None, None]).reshape(-1, 4)
        tone = np.broadcast_to(np.asarray(tone, float), (n, 3))
        self.add(v, f, np.repeat(tone, 2 * sides, 0), mask, rough)

    # --- layouts ---

    def courses(self, height, length, jitter=0.0, uneven=0.0, shift=0.5, gap=0.0):
        """Rows of units with a whole number each way: yields row, number, x0, x1, y0, y1, gaps taken off"""
        rows = max(1, round(self.h / height))
        edges = np.linspace(0, self.h, rows + 1)
        if uneven: edges[1:-1] += self.rng.uniform(-uneven, uneven, rows - 1) * self.h / rows
        count = max(1, round(self.w / length))
        unit = self.w / count
        for row in range(rows):
            cuts = (np.arange(count) + (row * shift) % 1.0) * unit + self.rng.uniform(-jitter, jitter, count) * unit
            for i in range(count):
                x0, x1 = cuts[i], cuts[i + 1] if i + 1 < count else cuts[0] + self.w
                yield row, i, x0 + gap / 2, x1 - gap / 2, edges[row] + gap / 2, edges[row + 1] - gap / 2

    def cells(self, size, jitter=0.5, gap=0.0, squash=1.0, relax=2):
        """Stones of any shape that fill the patch: cells around scattered points, as polygons"""
        from scipy.spatial import Voronoi
        nx, ny = max(2, round(self.w / size)), max(2, round(self.h / size / squash))
        X, Y = np.meshgrid(np.arange(nx), np.arange(ny))
        p = np.stack([(X + 0.5 * (Y % 2) + 0.25 + self.rng.uniform(-jitter, jitter, X.shape) * 0.5) * self.w / nx, (Y + 0.5 + self.rng.uniform(-jitter, jitter, X.shape) * 0.5) * self.h / ny], 2).reshape(-1, 2)
        box = np.array([self.w, self.h])
        for _ in range(relax + 1):
            p = p % box
            every = np.concatenate([p + np.array((i, j)) * box for j in (0, -1, 1) for i in (0, -1, 1)])
            diagram = Voronoi(every)
            out = []
            for k in range(len(p)):
                q = diagram.vertices[diagram.regions[diagram.point_region[k]]]
                angle = np.arctan2(*(q - q.mean(0)).T[::-1])
                out.append(q[np.argsort(angle)])
            if _ < relax: p = p * 0.6 + np.array([q.mean(0) for q in out]) * 0.4
        return [inset(q, gap / 2) for q in out]


def inset(p, d):
    """A convex outline, smaller by d on every side"""
    out = p
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        along = b - a
        length = np.linalg.norm(along)
        if length < 1e-9: continue
        normal = np.array([-along[1], along[0]]) / length       # inwards, as it runs counterclockwise
        out = clip(out, a + normal * d, normal)
        if len(out) < 3: return out
    return out


def clip(p, at, normal):
    out = []
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        da, db = float((a - at) @ normal), float((b - at) @ normal)
        if da >= 0: out.append(a)
        if (da > 0) != (db > 0) and abs(da - db) > 1e-12: out.append(a + (b - a) * da / (da - db))
    return np.array(out).reshape(-1, 2)

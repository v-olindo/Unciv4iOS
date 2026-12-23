"""
Organic shapes for the realistic style: volumes that melt into each other (signed distance fields), turned into a mesh and thinned out by Blender.
Needs numpy and bpy, which come together: see README.md. Points are arrays of shape (n, 3), in the same metres and rest pose as kit.py.
"""
import numpy as np
import geometry

UP = np.array((0.0, 1.0, 0.0))


# --- Volumes: functions from points to the distance from the surface, negative inside

def ell(center, rx, ry, rz, tilt=0.0):
    """Ellipsoid. [tilt]: degrees around the x axis, forwards."""
    c, r = np.array(center, float), np.array((rx, ry, rz), float)
    a = np.radians(tilt)
    def f(p):
        q = p - c
        if tilt: q = np.stack((q[:, 0], q[:, 1] * np.cos(a) + q[:, 2] * np.sin(a), -q[:, 1] * np.sin(a) + q[:, 2] * np.cos(a)), 1)
        k = np.linalg.norm(q / r, axis=1)
        return k * (k - 1) / np.maximum(np.linalg.norm(q / (r * r), axis=1), 1e-6)
    return f


def _dense(rows):
    """A smooth curve through the rows"""
    rows = np.array(rows, float)
    if len(rows) < 3: return rows
    ends = np.vstack((2 * rows[0] - rows[1], rows, 2 * rows[-1] - rows[-2]))
    out = []
    for i in range(1, len(ends) - 2):
        a, b, c, d = ends[i - 1:i + 3]
        for t in (0, 0.25, 0.5, 0.75): out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [rows[-1]])


def chain(points):
    """Limb along a curve. Points: (x, y, z, half width along x, half thickness across the curve); leave out the last for a round one."""
    rows = _dense([p if len(p) == 5 else (*p, p[3]) for p in points])
    def f(p):
        best = np.full(len(p), 1e9)
        for a, b in zip(rows, rows[1:]):
            along = b[:3] - a[:3]
            t = np.clip(((p - a[:3]) @ along) / max(along @ along, 1e-12), 0, 1)
            q = p - a[:3] - t[:, None] * along
            wide, thick = a[3] + (b[3] - a[3]) * t, a[4] + (b[4] - a[4]) * t
            k = np.sqrt((q[:, 0] / wide) ** 2 + (q[:, 1] ** 2 + q[:, 2] ** 2) / thick ** 2)
            best = np.minimum(best, (k - 1) * np.minimum(wide, thick))
        return best
    return f


def stack(sections, power=2.0):
    """Upright body. Sections from the bottom up: (y, z of the middle, half width, half depth)."""
    rows = _dense(sections)
    def f(p):
        z, wide, deep = (np.interp(p[:, 1], rows[:, 0], rows[:, i]) for i in (1, 2, 3))
        k = (np.abs(p[:, 0] / wide) ** power + np.abs((p[:, 2] - z) / deep) ** power) ** (1 / power)
        return np.maximum((k - 1) * np.minimum(wide, deep), np.maximum(p[:, 1] - rows[-1, 0], rows[0, 0] - p[:, 1]))
    return f


def melt(k, *parts):
    """Union with a soft seam about [k] wide"""
    def f(p):
        d = parts[0](p)
        for part in parts[1:]:
            e = part(p)
            h = np.maximum(k - np.abs(d - e), 0) / k
            d = np.minimum(d, e) - h * h * k / 4
        return d
    return f


def carve(k, body, *tools):
    def f(p):
        d = body(p)
        for tool in tools:
            e = -tool(p)
            h = np.maximum(k - np.abs(d - e), 0) / k
            d = np.maximum(d, e) + h * h * k / 4
        return d
    return f


def grow(body, by):
    """[by]: a thickness, or a function of the points"""
    return lambda p: body(p) - (by(p) if callable(by) else by)


def cut(body, low=None, high=None):
    """Keeps what lies between two heights; either may be a function of the points"""
    def f(p):
        d = body(p)
        if low is not None: d = np.maximum(d, (low(p) if callable(low) else low) - p[:, 1])
        if high is not None: d = np.maximum(d, p[:, 1] - (high(p) if callable(high) else high))
        return d
    return f


def both(*sides):
    """The same part on the right (-1) and on the left (1)"""
    return [part(s) for part in sides for s in (-1, 1)]


# --- Meshes

class Mesh:
    def __init__(self, points, normals, triangles):
        self.points, self.normals, self.triangles = points, normals, triangles


def _nets(field, low, high, step):
    """Surface nets: one vertex in each cell that the surface passes through"""
    low, high = np.array(low, float), np.array(high, float)
    size = np.ceil((high - low) / step).astype(int) + 1
    axes = [low[i] + step * np.arange(size[i]) for i in range(3)]
    grid = np.stack(np.meshgrid(*axes, indexing='ij'), -1).reshape(-1, 3)
    value = np.concatenate([field(part) for part in np.array_split(grid, max(1, len(grid) // 200000))]).reshape(size)
    inside = value < 0
    corners = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    def part(array, c): return array[tuple(slice(c[i], size[i] - 1 + c[i]) for i in range(3))]
    count = sum(part(inside, c).astype(int) for c in corners)
    active = (count > 0) & (count < 8)
    total, crossings = np.zeros((*(size - 1), 3)), np.zeros(size - 1)
    for a in corners:
        for axis in range(3):
            if a[axis]: continue
            b = tuple(1 if i == axis else a[i] for i in range(3))
            va, vb = part(value, a), part(value, b)
            crosses = (va < 0) != (vb < 0)
            t = np.where(crosses, va / np.where(crosses, va - vb, 1), 0)
            for i in range(3): total[..., i] += np.where(crosses, a[i] + (t if i == axis else 0), 0)
            crossings += crosses
    cells = np.argwhere(active)
    number = np.full(size - 1, -1)
    number[active] = np.arange(len(cells))
    points = low + step * (cells + total[active] / crossings[active][:, None])
    faces = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        here = [slice(1, size[i] - 1) for i in range(3)]
        here[axis] = slice(0, size[axis] - 1)
        there = list(here)
        there[axis] = slice(1, size[axis])
        a, b = inside[tuple(here)], inside[tuple(there)]
        for change, turned in ((a & ~b, False), (~a & b, True)):
            at = np.argwhere(change)
            at[:, u] += 1
            at[:, v] += 1
            quad = []
            for du, dv in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                c = at.copy()
                c[:, u] += du
                c[:, v] += dv
                quad.append(number[c[:, 0], c[:, 1], c[:, 2]])
            if turned: quad.reverse()
            faces.append(np.stack(quad, 1))
    return points, np.concatenate(faces)


def slope(field, points, step=0.0015):
    out = np.stack([field(points + step * axis) - field(points - step * axis) for axis in np.eye(3)], 1)
    return out / np.maximum(np.linalg.norm(out, axis=1), 1e-9)[:, None]


KEEP = 1.0  # share of the triangles asked for; less for people that are tiny on the finished model
_done = {}


def done(name):
    """A mesh made before under that name, if any"""
    return _done.get((name, KEEP, geometry.WEAR))


def mesh(field, low, high, triangles, step=0.008, name=None):
    """[triangles]: how many to keep. [name]: remember the result under it."""
    kept = (name, KEEP, geometry.WEAR)
    if name and kept in _done: return _done[kept]
    import bpy
    points, quads = _nets(field, low, high, step)
    data = bpy.data.meshes.new('part')
    data.from_pydata(points.tolist(), [], quads.tolist())
    thing = bpy.data.objects.new('part', data)
    bpy.context.scene.collection.objects.link(thing)
    thin = thing.modifiers.new('thin', 'DECIMATE')
    thin.ratio = min(1.0, max(triangles * KEEP, min(triangles, 90 if triangles < 400 else 300)) / (2 * len(quads)))
    thin.use_collapse_triangulate = True
    finished = thing.evaluated_get(bpy.context.evaluated_depsgraph_get())
    result = finished.to_mesh()
    result.calc_loop_triangles()
    points = np.array([v.co[:] for v in result.vertices])
    corners = np.array([t.vertices[:] for t in result.loop_triangles])
    finished.to_mesh_clear()
    bpy.data.objects.remove(thing)
    bpy.data.meshes.remove(data)
    # Thinning cuts corners: back onto the surface, whose slope gives normals finer than the mesh
    for _ in range(2):
        normals = slope(field, points)
        points = points - normals * np.clip(field(points), -0.004, 0.004)[:, None]
    out = Mesh(points, slope(field, points, 0.004), corners)
    if name: _done[kept] = out
    return out


def waves(p, seed=0.0):
    """Soft irregular pattern between -1 and 1, about one bump per 10 cm at scale 1"""
    x, y, z = p.T
    a = np.sin(23 * x + 9 * y + seed) + np.sin(27 * z - 13 * y + 2.1 * seed + 1.0)
    return (a + np.sin(31 * y + 17 * x - 11 * z + a + 1.7 * seed)) / 3

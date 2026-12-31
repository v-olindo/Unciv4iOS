"""Solids carved from functions: noise, distance volumes, erosion, meshes with baked light, levels of detail. See README.md."""
import ctypes
import numpy as np
from scipy import ndimage

SUN = np.array([-0.735, 0.640, -0.224]); SUN /= np.linalg.norm(SUN)   # as in Map3DShaders.kt: it never moves
REACH = 1.14            # half the width of what is modelled; the corner of a hexagon is at 1
FLOOR = -0.05


# --- numbers ---------------------------------------------------------------------------------------------------------------------------------------

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t): return a + (b - a) * t


def paint(a, b, t):
    """Mixes colours by an array of amounts"""
    return a + (np.asarray(b, np.float32) - a) * np.asarray(t, np.float32)[..., None]


def colour(like, rgb): return np.broadcast_to(np.asarray(rgb, np.float32), like.shape + (3,)).copy()


def _hash(ix, iy, iz, seed):
    h = (ix.astype(np.uint32) * np.uint32(374761393)) ^ (iy.astype(np.uint32) * np.uint32(668265263)) ^ (iz.astype(np.uint32) * np.uint32(2246822519)) ^ np.uint32(seed * 1274126177 & 0xFFFFFFFF)
    h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177)
    h = (h ^ (h >> np.uint32(15))) * np.uint32(2654435761)
    return (h ^ (h >> np.uint32(16)))


def noise(x, y, z=0.0, seed=0):
    """Gradient noise, about -1 to 1"""
    x, y, z = np.broadcast_arrays(np.float32(x), np.float32(y), np.float32(z))
    fx, fy, fz = np.floor(x), np.floor(y), np.floor(z)
    ix, iy, iz = fx.astype(np.int32), fy.astype(np.int32), fz.astype(np.int32)
    x, y, z = x - fx, y - fy, z - fz
    u, v, w = (t * t * t * (t * (t * 6 - 15) + 10) for t in (x, y, z))
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = _hash(ix + dx, iy + dy, iz + dz, seed)
                gx = (h & 1023).astype(np.float32) / 511.5 - 1
                gy = ((h >> 10) & 1023).astype(np.float32) / 511.5 - 1
                gz = ((h >> 20) & 1023).astype(np.float32) / 511.5 - 1
                out = out + (u if dx else 1 - u) * (v if dy else 1 - v) * (w if dz else 1 - w) * (gx * (x - dx) + gy * (y - dy) + gz * (z - dz))
    return out * 1.5


def fractal(x, y, z=0.0, seed=0, octaves=4, gain=0.5):
    total, strength, out = 0, 1.0, 0
    for i in range(octaves):
        out = out + strength * noise(np.float32(x) * 2 ** i, np.float32(y) * 2 ** i, np.float32(z) * 2 ** i, seed + i * 17)
        total += strength
        strength *= gain
    return out / total


def ridged(x, y, z=0.0, seed=0, octaves=3, gain=0.5):
    """0 in the hollows, 1 along sharp crests"""
    total, strength, out = 0, 1.0, 0
    for i in range(octaves):
        out = out + strength * (1 - np.abs(noise(np.float32(x) * 2 ** i, np.float32(y) * 2 ** i, np.float32(z) * 2 ** i, seed + i * 17)))
        total += strength
        strength *= gain
    return out / total


def cells(x, y, z=0.0, seed=0):
    """Distance to the nearest and the second nearest of scattered points, and a number that is the same all over each cell"""
    x, y, z = np.broadcast_arrays(np.float32(x), np.float32(y), np.float32(z))
    fx, fy, fz = np.floor(x), np.floor(y), np.floor(z)
    near = np.full(x.shape, 9, np.float32); second = near.copy(); name = np.zeros(x.shape, np.float32)
    flat = not np.any(z)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in ((0,) if flat else (-1, 0, 1)):
                cx, cy, cz = fx + dx, fy + dy, fz + dz
                h = _hash(cx.astype(np.int32), cy.astype(np.int32), cz.astype(np.int32), seed)
                px = cx + (h & 1023) / 1023.0 - x
                py = cy + ((h >> 10) & 1023) / 1023.0 - y
                pz = 0 if flat else cz + ((h >> 20) & 1023) / 1023.0 - z
                d = np.sqrt(px * px + py * py + pz * pz).astype(np.float32)
                closer = d < near
                second = np.where(closer, near, np.minimum(second, d))
                name = np.where(closer, (h % 1000) / 999.0, name).astype(np.float32)
                near = np.where(closer, d, near)
    return near, second, name


def grid(size=640):
    """x and z of a square of places; rows go south"""
    line = np.linspace(-REACH, REACH, size, dtype=np.float32)
    return np.meshgrid(line, line)


def look_up(field, x, z):
    """A value at any place of a field given on [grid]"""
    n = field.shape[0]
    at = lambda v: (np.asarray(v, np.float32) + REACH) / (2 * REACH) * (n - 1)
    return ndimage.map_coordinates(field, [at(z).ravel(), at(x).ravel()], order=1, mode="nearest").reshape(np.shape(x))


# --- water at work -----------------------------------------------------------------------------------------------------------------------------------

def erode(height, drops=60000, seed=1, cell=None, strength=0.25, capacity=5.0, deposit=0.25, evaporate=0.02, steps=70, inertia=0.12, hardness=None, batch=3000):
    """Drops of water run down, dig where they are fast and leave what they carry where they are slow. Many at a time, which is close enough to one by one.
    @return the new height, and how much water has passed each place"""
    rng = np.random.default_rng(seed)
    n = height.shape[0]
    cell = cell or 2 * REACH / (n - 1)
    h = (height / cell).astype(np.float64)
    wet = np.zeros_like(h)
    for _ in range(max(1, drops // batch)):
        x = rng.uniform(1, n - 3, batch); z = rng.uniform(1, n - 3, batch)
        dx = np.zeros(batch); dz = np.zeros(batch); speed = np.ones(batch); water = np.ones(batch); load = np.zeros(batch)
        alive = np.ones(batch, bool)
        dig = np.zeros_like(h)
        for _ in range(steps):
            ix = x.astype(int); iz = z.astype(int); u = x - ix; v = z - iz
            a, b, c, d = h[iz, ix], h[iz, ix + 1], h[iz + 1, ix], h[iz + 1, ix + 1]
            gx = (b - a) * (1 - v) + (d - c) * v; gz = (c - a) * (1 - u) + (d - b) * u
            here = a * (1 - u) * (1 - v) + b * u * (1 - v) + c * (1 - u) * v + d * u * v
            dx = dx * inertia - gx * (1 - inertia); dz = dz * inertia - gz * (1 - inertia)
            length = np.hypot(dx, dz) + 1e-9; dx /= length; dz /= length
            nx = np.clip(x + dx, 1, n - 3); nz = np.clip(z + dz, 1, n - 3)
            jx = nx.astype(int); jz = nz.astype(int); p = nx - jx; q = nz - jz
            there = h[jz, jx] * (1 - p) * (1 - q) + h[jz, jx + 1] * p * (1 - q) + h[jz + 1, jx] * (1 - p) * q + h[jz + 1, jx + 1] * p * q
            fall = here - there
            can = np.maximum(fall, 0.01) * speed * water * capacity
            soft = 1.0 if hardness is None else 1 - hardness[iz, ix]
            change = np.where(fall < 0, np.minimum(-fall, load), np.where(load > can, (load - can) * deposit, -np.minimum((can - load) * strength * soft, np.maximum(fall, 0)))) * alive
            load -= change
            for (oz, ox, w) in ((0, 0, (1 - u) * (1 - v)), (0, 1, u * (1 - v)), (1, 0, (1 - u) * v), (1, 1, u * v)): np.add.at(dig, (iz + oz, ix + ox), change * w)
            np.add.at(wet, (iz, ix), water * alive)
            speed = np.sqrt(np.maximum(speed * speed + fall * 0.6, 0.01)); water *= 1 - evaporate
            alive &= (fall > -0.5) & (nx > 1.5) & (nz > 1.5) & (nx < n - 3.5) & (nz < n - 3.5)
            x, z = nx, nz
        h += ndimage.gaussian_filter(dig, 0.7)
    return (h * cell).astype(np.float32), wet.astype(np.float32)


def settle(height, angle, rounds=40, cell=None, where=1.0):
    """Loose stones slide until no slope is steeper than [angle] (rise over run)"""
    n = height.shape[0]
    cell = cell or 2 * REACH / (n - 1)
    h = height.astype(np.float32).copy()
    for _ in range(rounds):
        move = np.zeros_like(h)
        for axis in (0, 1):
            for way in (1, -1):
                over = np.maximum(h - np.roll(h, way, axis) - angle * cell, 0) * 0.2 * where
                move -= over
                move += np.roll(over, -way, axis)
        h += move
    return h


# --- from a function to triangles ----------------------------------------------------------------------------------------------------------------------

class Solid:
    """What a landmark is made of. Everything is given by functions of the place.
    height: height of the ground on a [grid], without overhangs
    carve(x, y, z): how much to take off (or, if negative, to add) along the surface, in world units. Only asked for close to it.
    surface(p, n): for the places p and the ways they face n, both (count, 3): colour (count, 3), what it is (0 rock, 0.5 sand, 1 plants), gloss (above 0.5: glows)
    cover(x, z): 0 where the land around shows, 1 where the model does"""

    def __init__(self, height, carve, surface, cover, voxel=0.0075, plants=(), radius=0.95, look=(0.0, 0.0), wall=(1.0, 1.0)):
        self.height, self.carve, self.surface, self.cover, self.voxel, self.plants, self.radius, self.look, self.wall = height, carve, surface, cover, voxel, plants, radius, look, wall


def volume(solid):
    """The surface as many small triangles of even size, however steep it is: marching cubes over the distance to it"""
    from skimage import measure
    step = solid.voxel
    line = np.arange(-REACH, REACH + step, step, dtype=np.float32)
    x, z = np.meshgrid(line, line, indexing="ij")
    h = look_up(solid.height, x, z)
    slope = np.hypot(*np.gradient(ndimage.gaussian_filter(h, 0.8), step))
    lean = np.sqrt(1 + ndimage.maximum_filter(slope, 3) ** 2)
    ys = np.arange(FLOOR, h.max() + 0.06, step, dtype=np.float32)
    d = ((ys[None, :, None] - h[:, None, :]) / lean[:, None, :]).astype(np.float32)
    close = np.abs(d) < 0.07
    i, j, k = np.nonzero(close)
    d[close] += solid.carve(line[i], ys[j], line[k])
    verts, faces, _, _ = measure.marching_cubes(d, 0.0)
    verts = verts * step + np.array([-REACH, FLOOR, -REACH])
    # Loose crumbs left by carving
    import trimesh
    mesh = trimesh.Trimesh(verts, faces, process=False)
    parts = trimesh.graph.connected_component_labels(mesh.face_adjacency, len(faces))
    faces = faces[parts == np.bincount(parts).argmax()]
    used = np.unique(faces)
    place = np.zeros(len(verts), int); place[used] = np.arange(len(used))
    return verts[used].astype(np.float32), place[faces]


def normals(verts, faces):
    n = np.zeros(verts.shape, np.float64)
    a, b, c = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    f = np.cross(b - a, c - a)
    for k in range(3): np.add.at(n, faces[:, k], f)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    return n.astype(np.float32)


def tighten(verts, faces, rounds=2):
    """Takes out the steps of the grid without shrinking what is there"""
    from scipy import sparse
    n = len(verts)
    i = np.concatenate([faces[:, 0], faces[:, 1], faces[:, 2]]); j = np.concatenate([faces[:, 1], faces[:, 2], faces[:, 0]])
    link = sparse.coo_matrix((np.ones(len(i)), (i, j)), (n, n)).tocsr(); link = ((link + link.T) > 0).astype(np.float64)
    mean = sparse.diags(1 / np.maximum(np.asarray(link.sum(1)).ravel(), 1)) @ link
    v = verts.astype(np.float64)
    for _ in range(rounds):
        v = v + 0.5 * (mean @ v - v)
        v = v - 0.53 * (mean @ v - v)
    return v.astype(np.float32)


def simplify(verts, faces, nor, col, target, colour_weight=0.35, normal_weight=0.22):
    """Fewer triangles, where shape and colour can spare them. @return which places are left, and the triangles between them"""
    import meshoptimizer as mo
    from meshoptimizer._loader import lib
    call = lib.meshopt_simplifyWithAttributes
    # The package leaves these out, and sizes of 64 bit get lost
    pointer, size = ctypes.c_void_p, ctypes.c_size_t
    call.argtypes = [pointer, pointer, size, pointer, size, size, pointer, size, pointer, size, pointer, size, ctypes.c_float, ctypes.c_uint, pointer]
    call.restype = size
    places = np.ascontiguousarray(verts, np.float32)
    attributes = np.ascontiguousarray(np.concatenate([nor, col], 1), np.float32)
    weights = np.array([normal_weight] * 3 + [colour_weight] * 3, np.float32)
    source = np.ascontiguousarray(faces, np.uint32).ravel()
    out = np.zeros(len(source), np.uint32)
    count = call(out.ctypes.data, source.ctypes.data, len(source), places.ctypes.data, len(places), 12, attributes.ctypes.data, 24, weights.ctypes.data, 6, None, target * 3, 1.0, 0, None)
    out = out[:count].copy()
    order = np.zeros_like(out)
    lib.meshopt_optimizeVertexCache.argtypes = [pointer, pointer, size, size]
    lib.meshopt_optimizeVertexCache(order.ctypes.data, out.ctypes.data, count, len(places))
    # In the order in which they are first asked for
    _, where = np.unique(order, return_index=True)
    seen = order[np.sort(where)]
    first = np.full(len(places), -1)
    first[seen] = np.arange(len(seen))
    return seen, first[order].reshape(-1, 3)


def bake(verts, faces, at, nor, rays=128, reach=0.55, seed=3):
    """How much of the sky, and of the sun, a place sees past the rest of the landmark"""
    import trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    caster = RayMeshIntersector(trimesh.Trimesh(verts, faces, process=False))
    rng = np.random.default_rng(seed)
    n = len(at)
    start = at + nor * 0.006
    open_ = np.zeros(n)
    for r in range(rays):
        z = 1 - 2 * (r + 0.5) / rays; turn = r * 2.39996 + rng.uniform(0, 6.28, n)
        out = np.stack([np.cos(turn) * np.sqrt(1 - z * z), np.full(n, z), np.sin(turn) * np.sqrt(1 - z * z)], 1) + nor
        out /= np.maximum(np.linalg.norm(out, axis=1), 1e-6)[:, None]
        # The land below stands in the way too
        below = out[:, 1] < -0.02
        far = _distance(caster, start, out)
        open_ += np.where(below, 0.35, np.minimum(far / reach, 1) ** 0.6)
    ao = open_ / rays
    sun = np.zeros(n)
    for r in range(12):
        way = SUN + rng.normal(0, 0.030, (n, 3)); way /= np.linalg.norm(way, axis=1)[:, None]
        sun += _distance(caster, start, way) > 5
    return ao.astype(np.float32), (sun / 12).astype(np.float32)


def _distance(caster, start, way):
    """To the first thing hit, 9 if there is none"""
    out = np.full(len(start), 9.0)
    scene = caster._scene if hasattr(caster, "_scene") else None
    try:
        hit = scene.run(start.astype(np.float32), way.astype(np.float32), query="DISTANCE")
        out = np.where(hit > 1e6, 9.0, hit / caster._scale)
    except Exception:
        place, ray, _ = caster.intersects_location(start, way, multiple_hits=False)
        out[ray] = np.linalg.norm(place - start[ray], axis=1)
    return out

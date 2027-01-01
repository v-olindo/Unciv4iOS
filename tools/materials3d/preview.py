"""Contact sheets of materials under the game's light, at three times of day.

    venv/bin/python tools/materials3d/preview.py out.jpg [id ...]        sphere, flat wall, and a small house with that material on walls or roof
    venv/bin/python tools/materials3d/preview.py --patch out.jpg [id ...]     the modelled patch beside what is left of it in the atlas

The game itself only has the light of 'day'; morning and evening show how a material takes other light. The shading is shade.py, that of the game's shader.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw

import bake
import format as fmt
import maps
import patterns
import shade
from look import slope_of

TILE = 230
EYE = shade.norm((0, 0.70, 0.714))
SKY = np.array((0.62, 0.70, 0.78))


class Surface:
    """A material's atlas-sized maps, to be read anywhere"""
    def __init__(self, m):
        b = patterns.BUILDERS[m["pattern"]["generator"]]
        big = maps.compose(m, bake.load(m), b.tiles_up, bake.OVERSAMPLE)
        self.c = maps.shrink(big, b.rows, b.columns)
        self.metal, self.rows, self.columns = m["metallic"], b.rows, b.columns

    def read(self, u, v):
        """u, v in texels, v from the foot up; smoothly"""
        out = {}
        u, v = u - 0.5, v - 0.5
        x, y = np.floor(u).astype(int), np.floor(v).astype(int)
        fx, fy = (u - x)[..., None], (v - y)[..., None]
        for k, a in self.c.items():
            a = a if a.ndim == 3 else a[..., None]
            g = lambda i, j: a[(y + j) % self.rows, (x + i) % self.columns]
            r = (g(0, 0) * (1 - fx) + g(1, 0) * fx) * (1 - fy) + (g(0, 1) * (1 - fx) + g(1, 1) * fx) * fy
            out[k] = r if self.c[k].ndim == 3 else r[..., 0]
        return out


def lit(s, n, along, up, u, v, ao, time, sunlit=1.0):
    c = s.read(u, v)
    b = c["normal"]
    nn = along * b[..., :1] + up * b[..., 1:2] + n * b[..., 2:3]
    nn /= np.linalg.norm(nn, axis=-1)[..., None]
    return shade.light(c["color"], nn, c["rough"], c["mask"] * s.metal, np.broadcast_to(ao, u.shape), c["ao"], np.broadcast_to(EYE, nn.shape), time, sunlit)


def sphere(s, time):
    y, x = np.mgrid[1:-1:TILE * 1j, -1:1:TILE * 1j] * 1.08
    r2 = x * x + y * y
    z = np.sqrt(np.clip(1 - r2, 0, 1))
    right, top = np.array((1, 0, 0.)), np.cross(EYE, (1, 0, 0.))
    n = x[..., None] * right + y[..., None] * top + z[..., None] * EYE
    n /= np.linalg.norm(n, axis=-1)[..., None]
    lon, lat = np.arctan2(n[..., 0], n[..., 2]), np.arcsin(np.clip(n[..., 1], -1, 1))
    along = np.stack([np.cos(lon), 0 * lon, -np.sin(lon)], -1)
    up = np.cross(n, along)
    c = lit(s, n, along, up, lon * 46, lat * 46, 0.6 + 0.4 * (n[..., 1] * 0.5 + 0.5), time)
    return shade.toned(np.where((r2 < 1)[..., None], c, SKY ** 2))


def flat(s, slope, time):
    a = np.radians(slope)
    n, up = np.array((0, np.sin(a), np.cos(a))), np.array((0, np.cos(a), -np.sin(a)))
    v, u = np.mgrid[TILE / 3.2:0:TILE * 1j, 0:TILE / 3.2:TILE * 1j]
    shape = u.shape + (3,)
    return shade.toned(lit(s, np.broadcast_to(n, shape), np.broadcast_to((1, 0, 0.), shape), np.broadcast_to(up, shape), u, v, 1.0, time))


def house(wall, roof, ground, time):
    """Ray traced: a gabled house 7 m wide on its street"""
    px = 2
    size = TILE * px
    b, a = np.mgrid[1:-1:size * 1j, -1:1:size * 1j]
    right, top = np.array((1, 0, 0.)), np.cross(EYE, (1, 0, 0.))
    turn = np.radians(28)
    c, d = np.cos(turn), np.sin(turn)
    R = np.array(((c, 0, d), (0, 1, 0), (-d, 0, c)))          # house to world
    start = (a[..., None] * right + b[..., None] * top) * 6.6 + np.array((0, 2.6, 0)) + EYE * 40
    O, D = start @ R, -EYE @ R
    sun = shade.TIMES[time]["sun"] @ R
    W, Z, H, G, E = 3.6, 2.6, 3.1, 1.5, 0.45       # half width, half depth, eaves, rise, overhang
    k = G / Z
    def hit(O, D):
        best, kind = np.full(O.shape[:-1], 1e9), np.zeros(O.shape[:-1], int)
        D = np.broadcast_to(D, O.shape)
        def enter(t, ok, i):
            nonlocal best, kind
            m = ok & (t > 1e-3) & (t < best)
            best, kind = np.where(m, t, best), np.where(m, i, kind)
        with np.errstate(divide="ignore", invalid="ignore"):
            t = -O[..., 1] / D[..., 1]; enter(t, D[..., 1] < 0, 1)
            for s, i in ((1, 2), (-1, 3)):
                t = (s * Z - O[..., 2]) / D[..., 2]; p = O + t[..., None] * D
                enter(t, (np.abs(p[..., 0]) < W) & (p[..., 1] > 0) & (p[..., 1] < H), i)
                t = (s * W - O[..., 0]) / D[..., 0]; p = O + t[..., None] * D
                enter(t, (np.abs(p[..., 2]) < Z) & (p[..., 1] > 0) & (p[..., 1] < H + G - k * np.abs(p[..., 2])), i + 2)
                # Roof: y = H + G + 0.12 - k |z|
                t = (H + G + 0.12 - O[..., 1] - s * k * O[..., 2]) / (D[..., 1] + s * k * D[..., 2]); p = O + t[..., None] * D
                enter(t, (s * p[..., 2] >= 0) & (s * p[..., 2] < Z + E) & (np.abs(p[..., 0]) < W + 0.3), i + 4)
        return best, kind
    t, kind = hit(O, D)
    P = O + t[..., None] * D
    out = np.broadcast_to(SKY ** 2, P.shape).copy()
    M = 32 / 3.0
    L = np.hypot(1, k)
    faces = {1: (ground, (0, 1, 0), (1, 0, 0), (0, 0, -1)), 2: (wall, (0, 0, 1), (1, 0, 0), (0, 1, 0)), 3: (wall, (0, 0, -1), (-1, 0, 0), (0, 1, 0)), 4: (wall, (1, 0, 0), (0, 0, -1), (0, 1, 0)), 5: (wall, (-1, 0, 0), (0, 0, 1), (0, 1, 0)),
             6: (roof, (0, 1 / L, k / L), (1, 0, 0), (0, k / L, -1 / L)), 7: (roof, (0, 1 / L, -k / L), (-1, 0, 0), (0, k / L, 1 / L))}
    for i, (s, n, along, up) in faces.items():
        m = kind == i
        if not m.any(): continue
        p, n, along, up = P[m], np.array(n, float), np.array(along, float), np.array(up, float)
        seen, _ = hit(p + n * 0.02, sun)
        u, v = p @ along * M + 400, p @ up * M + (0 if i in (2, 3, 4, 5) else 400)
        ao = np.clip(0.55 + 0.45 * p[:, 1] / H, 0, 1) if i in (2, 3, 4, 5) else np.clip(0.5 + 0.35 * np.maximum(np.abs(p[:, 0]) - W, np.abs(p[:, 2]) - Z), 0.5, 1) if i == 1 else np.ones(len(p))
        shape = p.shape
        out[m] = lit(s, np.broadcast_to(n @ R.T, shape), np.broadcast_to(along @ R.T, shape), np.broadcast_to(up @ R.T, shape), u, v, ao, time, (seen > 1e8).astype(float))
    return shade.toned(out.reshape(TILE, px, TILE, px, 3).mean((1, 3)))


def sheet(names, path):
    every = fmt.load()
    wall, roof, ground = (Surface(every[n]) for n in ("med-limewash", "med-terracotta-tegula", "med-basalt-polygonal"))
    rows = []
    for name in names:
        m = every[name]
        s = Surface(m)
        slope = slope_of(m["pattern"]["generator"])
        parts = []
        for time in shade.TIMES:
            parts += [sphere(s, time), flat(s, slope, time), house(s if slope == 0 else wall, s if slope == 60 else roof, s if slope == 90 else ground, time)]
        rows.append((name, np.concatenate(parts, 1)))
    image = Image.new("RGB", (TILE * 9, (TILE + 16) * len(rows) + 16), (26, 28, 32))
    draw = ImageDraw.Draw(image)
    for i, time in enumerate(shade.TIMES): draw.text((TILE * 3 * i + 6, 2), time + (" (the game's light)" if time == "day" else ""), fill=(255, 235, 190))
    for i, (name, row) in enumerate(rows):
        draw.text((6, 18 + i * (TILE + 16)), "%s    %s, rough %.2f%s" % (name, every[name]["baseColor"]["srgb"], every[name]["roughness"], ", metal" if every[name]["metallic"] else ""), fill=(230, 230, 230))
        image.paste(Image.fromarray((row * 255).astype(np.uint8)), (0, 32 + i * (TILE + 16)))
    image.save(path, quality=88)


def patches(names, path):
    """Left the geometry itself, rendered by Cycles with a sun of the same direction; right the atlas's maps on a flat wall"""
    import bpy
    every = fmt.load()
    rows = []
    for name in names:
        m = every[name]
        b = patterns.BUILDERS[m["pattern"]["generator"]]
        scene = bake.reset(960, 960, 48)
        patch, scale = bake.build(m)
        wide = min(patch.w, patch.h * 3.2)
        W, H = 960, int(960 * patch.h / wide)
        scene.render.resolution_y = H
        tilt = np.radians(slope_of(m["pattern"]["generator"]))
        mat = bpy.data.materials.new("m"); mat.use_nodes = True; scene.view_layers[0].material_override = mat
        N, L = mat.node_tree.nodes, mat.node_tree.links
        bsdf = N["Principled BSDF"]
        own, other, wear = (N.new("ShaderNodeAttribute") for _ in range(3))
        own.attribute_name, other.attribute_name, wear.attribute_name = "own", "other", "wear"
        mul, add = N.new("ShaderNodeVectorMath"), N.new("ShaderNodeVectorMath")
        mul.operation, add.operation = "MULTIPLY", "ADD"
        mul.inputs[1].default_value = m["baseColor"]["linear"]
        L.new(own.outputs["Color"], mul.inputs[0]); L.new(mul.outputs[0], add.inputs[0]); L.new(other.outputs["Color"], add.inputs[1]); L.new(add.outputs[0], bsdf.inputs["Base Color"])
        L.new(own.outputs["Alpha"], bsdf.inputs["Metallic"]) if m["metallic"] else None
        bsdf.inputs["Roughness"].default_value = m["roughness"]
        camera = bpy.data.cameras.new("c"); camera.type = "ORTHO"; camera.ortho_scale = wide
        eye = bpy.data.objects.new("c", camera); eye.location = (wide / 2, patch.h / 2, 20); scene.collection.objects.link(eye); scene.camera = eye
        # Sun and sky as they fall on a surface of that slope: world to patch
        up, out = np.array((0, np.cos(tilt), -np.sin(tilt))), np.array((0, np.sin(tilt), np.cos(tilt)))
        t = shade.TIMES["day"]
        d = np.array((t["sun"][0], t["sun"] @ up, t["sun"] @ out))
        if d[2] > 0:
            import mathutils
            lamp = bpy.data.lights.new("s", "SUN"); lamp.energy = np.pi * 2.9; lamp.color = np.array(t["light"]) / 3.02; lamp.angle = 0.01
            sun = bpy.data.objects.new("s", lamp); sun.rotation_euler = mathutils.Vector(d).to_track_quat("Z", "Y").to_euler(); scene.collection.objects.link(sun)
        world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
        # As much light from around as the shader gives a surface that faces there
        sky, ground = np.array(t["sky"]), np.array(t["ground"])
        around = ground + (sky - ground) * (out[1] * 0.5 + 0.5) + np.array((0.24, 0.22, 0.20)) * max(0.0, out @ np.array((0.20, 0.30, 0.93))) + np.array(m["baseColor"]["linear"]) * (0.52, 0.45, 0.33) * (out[2] * (1 - out[1]))
        world.node_tree.nodes["Background"].inputs[0].default_value = (*around, 1)
        world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
        import tempfile, os
        picture = bake.render(scene, os.path.join(tempfile.gettempdir(), "patch-%d.exr" % os.getpid()))[::-1, :, :3]
        s = Surface(m)
        v, u = np.mgrid[b.rows:0:H * 1j, 0:wide / scale:W * 1j]
        shape = u.shape + (3,)
        flat_ = lit(s, np.broadcast_to(out, shape), np.broadcast_to((1, 0, 0.), shape), np.broadcast_to(up, shape), u, v, 1.0, "day")
        rows.append((name, patch.arrays()[1].shape[0], np.concatenate([shade.toned(picture), np.ones((H, 8, 3)) * 0.1, shade.toned(flat_)], 1)))
    image = Image.new("RGB", (1928, sum(r[2].shape[0] + 20 for r in rows)), (26, 28, 32))
    draw, y = ImageDraw.Draw(image), 0
    for name, faces, row in rows:
        draw.text((6, y + 4), "%s: %d modelled faces | baked into the atlas, %d rows" % (name, faces, patterns.BUILDERS[every[name]["pattern"]["generator"]].rows), fill=(230, 230, 230))
        image.paste(Image.fromarray((row * 255).astype(np.uint8)), (0, y + 20))
        y += row.shape[0] + 20
    image.save(path, quality=88)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    (patches if "--patch" in sys.argv else sheet)(args[1:] or sorted(fmt.load()), args[0])

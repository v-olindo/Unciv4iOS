"""Pictures of the models without starting the game, by casting rays: python preview.py atlas.png out.png name,name,... [size] [turn]"""
import math
import sys
import numpy as np

SUN = np.array((-0.68, 0.72, 0.30))
SUN = SUN / np.linalg.norm(SUN)


def render(m, atlas, places, width=900, height=600, turn=0.0, tilt=0.72, zoom=None, look=None, tints=None, ground=(0.36, 0.44, 0.20)):
    """@param m: arrays with occlusion under "ao". The camera is the game's: from the front, above"""
    import trimesh
    pos, tri = m["pos"], m["tri"]
    size = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 2]), np.ptp(pos[:, 1])) if zoom is None else zoom
    n0 = len(pos)
    g = np.array([(-9, 0, 9), (9, 0, 9), (9, 0, -9), (-9, 0, -9)], float)
    v = np.concatenate([pos, g])
    f = np.concatenate([tri, [(n0, n0 + 1, n0 + 2), (n0, n0 + 2, n0 + 3)]])
    mesh = trimesh.Trimesh(v, f, process=False)
    centre = np.array(look if look is not None else ((pos[:, 0].min() + pos[:, 0].max()) / 2, max(pos[:, 1].max(), 0) * 0.42, (pos[:, 2].min() + pos[:, 2].max()) / 2))
    forward = np.array((math.sin(turn) * math.cos(tilt), -math.sin(tilt), -math.cos(turn) * math.cos(tilt)))
    right = np.array((math.cos(turn), 0, math.sin(turn)))
    up = np.cross(right, forward)
    scale = size * 1.25 / min(width, height * 1.3)
    ys, xs = np.mgrid[0:height, 0:width]
    origin = centre - forward * 8 + right * ((xs.ravel() - width / 2 + 0.5) * scale)[:, None] - up * ((ys.ravel() - height / 2 + 0.5) * scale)[:, None]
    direction = np.repeat(forward[None], len(origin), 0)
    # Faces turned away are not drawn, as in the game
    faces = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    front = np.nonzero(faces @ forward < 0)[0]
    hit = front[trimesh.Trimesh(v, f[front], process=False).ray.intersects_first(origin, direction)]
    a, b, c = v[f[hit][:, 0]], v[f[hit][:, 1]], v[f[hit][:, 2]]
    nn = np.cross(b - a, c - a)
    t = ((a - origin) * nn).sum(1) / (direction * nn).sum(1)
    p = origin + direction * t[:, None]
    area = (nn ** 2).sum(1)
    w0 = (np.cross(b - p, c - p) * nn).sum(1) / area
    w1 = (np.cross(c - p, a - p) * nn).sum(1) / area
    w2 = 1 - w0 - w1
    def mix(values):
        return values[f[hit][:, 0]] * w0[:, None] + values[f[hit][:, 1]] * w1[:, None] + values[f[hit][:, 2]] * w2[:, None]
    H = atlas.shape[0]
    tops = np.array([places[s][0] for s in m["strip"]], float)
    hs = np.array([places[s][1] for s in m["strip"]], float)
    colour = m["col"] * (tints[m["slot"]] if tints is not None else 1)
    pack = np.zeros((len(v), 12))
    pack[:n0, 0:2] = m["uv"]
    pack[:n0, 2], pack[:n0, 3] = tops, hs
    pack[:n0, 4:7] = colour
    pack[:n0, 7] = m["ao"]
    pack[:n0, 8:11] = m["nor"]
    pack[n0:, 4:7], pack[n0:, 7], pack[n0:, 9] = ground, 1, 1
    at = mix(pack)
    v_px = at[:, 2] + at[:, 3] - 0.5 - np.clip(at[:, 1], 0.02, 0.98) * (at[:, 3] - 1)
    u_px = at[:, 0] % 1 * atlas.shape[1]
    x0, y0 = np.floor(u_px - 0.5).astype(int), np.floor(v_px).astype(int)
    fx, fy = (u_px - 0.5 - x0)[:, None], (v_px - y0)[:, None]
    W = atlas.shape[1]
    def tex(x, y): return atlas[np.clip(y, 0, H - 1), x % W]
    texel = (tex(x0, y0) * (1 - fx) + tex(x0 + 1, y0) * fx) * (1 - fy) + (tex(x0, y0 + 1) * (1 - fx) + tex(x0 + 1, y0 + 1) * fx) * fy
    is_ground = hit >= len(tri)
    texel[is_ground] = (1, 1, 1, 0)
    n = at[:, 8:11] / np.maximum(np.linalg.norm(at[:, 8:11], axis=1), 1e-9)[:, None]
    # By the corners' order, as in the game: at rounded edges the smoothed normals of faces in sight point away as well
    back = (nn * n).sum(1) < -0.05 * np.sqrt(area)
    sunlit = np.clip(n @ SUN, 0, 1)
    face = nn / np.sqrt(area)[:, None]
    face *= np.sign(-(face * direction).sum(1))[:, None]
    shadow = mesh.ray.intersects_any(p + face * 0.0008, np.repeat(SUN[None], len(p), 0))
    sunlit[shadow] = 0
    ao = at[:, 7:8]
    fill = np.clip(n @ np.array((0.20, 0.30, 0.93)), 0, 1)[:, None]
    sky = (np.array((0.32, 0.31, 0.33)) * (0.5 - n[:, 1:2] * 0.5) + np.array((0.36, 0.42, 0.52)) * (0.5 + n[:, 1:2] * 0.5))
    light = np.array((0.99, 0.90, 0.75)) * 1.12 * sunlit[:, None] * (0.7 + 0.3 * ao) + (sky + np.array((0.26, 0.24, 0.22)) * fill) * ao
    out = texel[:, :3] * at[:, 4:7] * light
    half = SUN - direction
    half /= np.linalg.norm(half, axis=1)[:, None]
    out += (texel[:, 3] * 0.6 * np.clip((n * half).sum(1), 0, 1) ** 24 * (sunlit > 0))[:, None]
    out[back & ~is_ground] = (1, 0, 1)              # inside out: a mistake
    out = np.clip(out, 0, 1)
    out = out * 0.75 + 0.25 * (out * out * (3 - 2 * out))
    return out.reshape(height, width, 3)


def tint_table(wall=(0.95, 0.88, 0.74), roof=(0.82, 0.42, 0.27), first=(0.36, 0.10, 0.45), second=(0.95, 0.80, 0.15)):
    return np.array([(1, 1, 1), wall, roof, first, second, first], float)     # the last one: roofs of palaces


if __name__ == "__main__":
    from PIL import Image
    import build
    import build_works     # noqa: F401: those of the land as well, "works/..."
    atlas_file, out, names = sys.argv[1:4]
    size = int(sys.argv[4]) if len(sys.argv) > 4 else 480
    turn = float(sys.argv[5]) if len(sys.argv) > 5 else 0.35
    far = len(sys.argv) > 6 and sys.argv[6] == "far"
    atlas = np.asarray(Image.open(atlas_file)).astype(np.float32) / 255
    import textures
    places, top = {}, 0
    heights = build.strip_heights()
    for name, _ in textures.STRIPS:
        places[name] = (top, heights[name])
        top += heights[name]
    pictures = []
    build.PREVIEW_RAYS = 40
    chosen = [n for n in build.MODELS if any(n == q or (q.endswith("*") and n.startswith(q[:-1])) for q in names.split(";" if ";" in names else ","))]
    for name in chosen:
        model = build.make(name, far, 40)
        picture = render(model, atlas, places, size, int(size * 0.8), turn, tints=tint_table(*build.TINTS_FOR_PREVIEW(name)))
        pictures.append(picture)
        print(name, len(model["tri"]), "triangles", len(model["pos"]), "vertices")
    columns = max(1, min(len(pictures), 1600 // size))
    while len(pictures) % columns: pictures.append(np.zeros_like(pictures[0]))
    rows = [np.concatenate(pictures[i:i + columns], 1) for i in range(0, len(pictures), columns)]
    Image.fromarray((np.concatenate(rows, 0) * 255).astype(np.uint8)).save(out)

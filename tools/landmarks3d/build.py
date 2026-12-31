"""Makes the landmarks: python tools/landmarks3d/build.py [name ...] [--preview out.png] [-v]. See README.md."""
import os
import struct
import sys
import time
import zlib
import numpy as np
from scipy.spatial import cKDTree

import sculpt
from sculpt import FLOOR, REACH

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "android", "assets", "Models3D", "Landmarks")
# Triangles from close by, at the usual distance, and from high above
LEVELS = (26000, 5200, 900)
MAP = 48                # places along each side of the coarse map of heights that the game keeps, for shadows and for fingers
UNIT = 20000


def levels(solid, targets=LEVELS):
    """@return for each level: places, normals, colours with occlusion, matter (sun, cover, gloss, kind), triangles"""
    verts, faces = sculpt.volume(solid)
    verts = sculpt.tighten(verts, faces)
    nor = sculpt.normals(verts, faces)
    if nor[:, 1].mean() < 0: faces, nor = faces[:, ::-1], -nor
    col, kind, gloss = solid.surface(verts, nor)
    cover = solid.cover(verts[:, 0], verts[:, 2]).astype(np.float32)
    # Nothing of what cannot be seen
    keep = (cover[faces].max(1) > 0.004) & (verts[faces][:, :, 1].min(1) > FLOOR + 0.012)
    faces = faces[keep]
    tree = cKDTree(verts)
    result = []
    for level, target in enumerate(targets):
        chosen, tris = sculpt.simplify(verts, faces, nor, col, target, colour_weight=(0.35, 1.0, 1.0)[level])
        at = verts[chosen]
        n, c, k, g = nor[chosen], col[chosen], kind[chosen], gloss[chosen]
        if level > 0:
            # Each stands for all that is left out around it
            _, near = tree.query(at, 5 if level == 1 else 40)
            n = nor[near].mean(1); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-6)[:, None]
            c = col[near].mean(1); k = kind[near].mean(1)
        ao, sun = sculpt.bake(verts, faces, at, n, rays=160 if level == 0 else 64)
        result.append((at, n, np.concatenate([np.clip(c, 0, 1), ao[:, None]], 1), np.stack([sun, cover[chosen], g, k], 1), tris))
    return result


def pack_level(level):
    """Component by component, which packs better, and as differences where neighbours are alike"""
    at, n, c, m, tris = level
    assert len(at) < 65536
    out = [struct.pack(">HH", len(at), len(tris))]
    position = np.round(at * UNIT)
    assert np.abs(position).max() < 32767
    for k in range(3): out.append(np.diff(position[:, k], prepend=0).astype(np.int64).astype(">i2").tobytes())
    for k in range(3): out.append(np.round(n[:, k] * 127).astype("i1").tobytes())
    for part in (c, m):
        for k in range(4): out.append(np.round(np.clip(part[:, k], 0, 1) * 255).astype("u1").tobytes())
    out.append(np.diff(tris.reshape(-1), prepend=0).astype(np.int64).astype(">i2").tobytes())
    return zlib.compress(b"".join(out), 9)


def write(name, solid, made):
    line = np.linspace(-REACH, REACH, MAP)
    x, z = np.meshgrid(line, line)
    heights = np.maximum(sculpt.look_up(solid.height, x, z), 0) * (solid.cover(x, z) > 0.5)
    top = float(max(solid.height.max(), 0.01))
    body = [b"LND1", struct.pack(">6f", solid.radius, top, *solid.look, *solid.wall), struct.pack(">fB", REACH, MAP), np.round(heights / top * 255).astype("u1").tobytes()]
    body.append(struct.pack(">H", len(solid.plants)))
    for (kind, px, py, pz, size) in solid.plants: body.append(struct.pack(">B3hB", kind, *(int(round(v * UNIT)) for v in (px, py, pz)), min(255, int(round(size * 500)))))
    for level in made:
        blob = pack_level(level)
        body += [struct.pack(">I", len(blob)), blob]
    os.makedirs(ASSETS, exist_ok=True)
    data = b"".join(body)
    with open(os.path.join(ASSETS, name.replace("'", "") + ".bin"), "wb") as f: f.write(data)
    return len(data)


def main():
    import places
    names = [a for a in sys.argv[1:] if not a.startswith("-")] or list(places.MODELS)
    for name in names:
        start = time.time()
        solid = places.MODELS[name]()
        made = levels(solid)
        size = write(name, solid, made)
        on_gpu = [len(l[0]) * 24 + l[4].size * 2 for l in made]
        print(f"{name:20} triangles {' / '.join(str(len(l[4])) for l in made)}, GPU KB {' / '.join(str(b // 1024) for b in on_gpu)}, plants {len(solid.plants)}, file {size // 1024} KB, {time.time() - start:.0f} s", flush=True)


if __name__ == "__main__": main()

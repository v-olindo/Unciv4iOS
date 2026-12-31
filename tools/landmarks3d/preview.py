"""Pictures of landmarks without the game, by ray casting, in much the same light: python preview.py out.png name [name ...] [--turn degrees]"""
import sys
import numpy as np
from PIL import Image

import build
import places
import sculpt


def shoot(level, turn=0.0, pitch=34.0, size=(960, 640), wide=2.25, middle=0.15):
    import trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    at, n, c, m, tris = level
    caster = RayMeshIntersector(trimesh.Trimesh(at, tris, process=False))
    w, h = size
    p, t = np.radians(pitch), np.radians(turn)
    ahead = np.array([-np.cos(p) * np.sin(t), -np.sin(p), -np.cos(p) * np.cos(t)]); right = np.array([np.cos(t), 0, -np.sin(t)]); up = np.cross(right, ahead)
    u, v = np.meshgrid((np.arange(w) + 0.5) / w - 0.5, 0.5 - (np.arange(h) + 0.5) / h)
    far = wide / (2 * np.tan(np.radians(16)) * w / h)
    eye = np.array([0, middle, 0]) - ahead * far
    way = ahead[None] + 2 * np.tan(np.radians(16)) * (u.reshape(-1, 1) * w / h * right + v.reshape(-1, 1) * up)
    way /= np.linalg.norm(way, axis=1)[:, None]
    face, ray, place = caster.intersects_id(np.repeat(eye[None], len(way), 0), way, multiple_hits=False, return_locations=True)
    corners = at[tris[face]]
    a, b, cc = corners[:, 0], corners[:, 1], corners[:, 2]
    area = np.linalg.norm(np.cross(b - a, cc - a), axis=1) + 1e-12
    share = np.stack([np.linalg.norm(np.cross(b - place, cc - place), axis=1), np.linalg.norm(np.cross(cc - place, a - place), axis=1), np.linalg.norm(np.cross(a - place, b - place), axis=1)], 1) / area[:, None]
    get = lambda x: (x[tris[face]] * share[:, :, None]).sum(1)
    N, C, M = get(n), get(c), get(m)
    N /= np.linalg.norm(N, axis=1)[:, None]
    sun = np.maximum(N @ sculpt.SUN, 0) * M[:, 0]
    sky = np.array([0.30, 0.27, 0.24]) + (N[:, 1:2] * 0.5 + 0.5) * (np.array([0.50, 0.66, 0.94]) - np.array([0.30, 0.27, 0.24]))
    fill = np.maximum(N @ np.array([0.2, 0.3, 0.93]), 0)[:, None] * np.array([0.24, 0.22, 0.20])
    light = sun[:, None] * np.array([3.02, 2.48, 1.74]) + (sky + fill) * C[:, 3:4]
    y = C[:, :3] ** 2 * light * 0.56
    y = np.sqrt(np.clip(y * (2.51 * y + 0.03) / (y * (2.43 * y + 0.59) + 0.14), 0, 1))
    picture = np.full((h * w, 3), (0.80, 0.70, 0.52)); picture[ray] = picture[ray] * (1 - M[:, 1:2]) + y * M[:, 1:2]
    return Image.fromarray((picture.reshape(h, w, 3) * 255).clip(0, 255).astype("u1"))


if __name__ == "__main__":
    args = sys.argv[1:]
    turn = float(args[args.index("--turn") + 1]) if "--turn" in args else -30
    rows = []
    for name in [a for a in args[1:] if a in places.MODELS]:
        made = build.levels(places.MODELS[name]())
        rows.append([shoot(made[0], turn), shoot(made[0], 0, 44), shoot(made[1], 0, 44, (480, 320)), shoot(made[2], 0, 44, (480, 320))])
    out = Image.new("RGB", (960 * 2 + 480, 640 * len(rows)))
    for i, r in enumerate(rows):
        for pic, at in zip(r, ((0, 0), (960, 0), (1920, 0), (1920, 320))): out.paste(pic, (at[0], at[1] + 640 * i))
    out.save(args[0])

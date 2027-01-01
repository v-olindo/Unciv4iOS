#!/usr/bin/env python3
"""
Draws clips of a model without the game, to look at poses frame by frame: film.py out.png|out.gif Name [clip,clip...] [frames] [yaw] [size]
A .png has one row for each clip and figure, a .gif plays them side by side. Nations' colours are blue and cream. Meshes are kept in the folder FILM_CACHE, if set,
so that only the first picture of a model takes long; they are made anew when its name ends in +.
"""
import os
import pickle
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['MODELS_STYLE'] = 'realistic'
import real
real.install()
import numpy as np
import geometry
import outfits
import rigs
from posing import turned
from units import UNITS

TEAM = {0.5: (0.20, 0.30, 0.66), 0.0: (0.92, 0.80, 0.42)}
SUN = np.array((-0.45, 0.75, 0.50)) / np.linalg.norm((-0.45, 0.75, 0.50))


def meshes(name):
    """For each outfit: points, normals, colours, two bones and a weight, triangles"""
    folder, fresh = os.environ.get('FILM_CACHE'), name.endswith('+')
    name = name.rstrip('+')
    path = folder and os.path.join(folder, name + '.pickle')
    if path and not fresh and os.path.exists(path): return pickle.load(open(path, 'rb'))
    geometry.set_wear(name)
    geometry.set_level(2)
    out = []
    for k in range(3 if len(UNITS[name]()[1]) > 1 else 1):
        outfits.CURRENT = k
        try: f = UNITS[name]()[0].finish()
        finally: outfits.CURRENT = 0
        rows = np.array([v[:14] for v in f.vertices], float)
        colors = rows[:, 6:9] * np.array([TEAM.get(v[9], (1, 1, 1)) for v in f.vertices])
        out.append((rows[:, :3] / f.metre, rows[:, 3:6], colors, rows[:, 10:12].astype(int), rows[:, 12], np.array(f.indices).reshape(-1, 3), list(f.bones)))
    if path: pickle.dump(out, open(path, 'wb'))
    return out


def at(rig, clip, seconds):
    """Bones of the exported skeleton at a moment, slerped as in the game"""
    from geometry import from_quaternion
    tracks, out, rig = rigs.keyframes(rig.stylised(), clip), {}, rig.stylised()
    def sample(keys):
        for a, b in zip(keys, keys[1:]):
            if seconds <= b[0]: break
        k = 0 if b[0] == a[0] else min(1, max(0, (seconds - a[0]) / (b[0] - a[0])))
        p, q = np.array(a[1]), np.array(b[1])
        if p @ q < 0: q = -q
        r = p * (1 - k) + q * k
        return np.array(from_quaternion(r / np.linalg.norm(r)))[:3, :3], None if a[2] is None else np.array(a[2]) * (1 - k) + np.array(b[2]) * k
    def world(bone):
        if bone in out: return out[bone]
        turn, shift = sample(tracks[bone]) if len(tracks[bone]) > 1 else (np.array(from_quaternion(tracks[bone][0][1]))[:3, :3], tracks[bone][0][2])
        shift = np.array(rig.local(bone), float) if shift is None else np.array(shift, float)
        parent = rig.bones[bone][0]
        m = np.eye(4)
        m[:3, :3], m[:3, 3] = turn, shift
        out[bone] = world(parent) @ m if parent else m
        return out[bone]
    for bone in rig.bones: world(bone)
    for bone in out: out[bone] = out[bone] @ np.block([[np.eye(3), -np.array(rig.bones[bone][1], float)[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]])
    return out


def drawn(mesh, bones, yaw=-32, pitch=34, size=300, high=2.5, lowest=-0.35):
    points, normals, colors, which, weight, triangles, names = mesh
    m = np.stack([bones[n] for n in names])
    def posed(v, w): return np.einsum('nij,nj->ni', m[which[:, 0]][:, :3, :], np.column_stack((v, np.full(len(v), w)))) * weight[:, None] + np.einsum('nij,nj->ni', m[which[:, 1]][:, :3, :], np.column_stack((v, np.full(len(v), w)))) * (1 - weight[:, None])
    eye = turned(pitch, 0, 0) @ turned(0, yaw, 0)
    p, n = posed(points, 1) @ eye.T, posed(normals, 0)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    light = 0.42 + 0.20 * n[:, 1] + 0.75 * np.clip(n @ SUN, 0, 1)
    shade = np.clip(colors * light[:, None], 0, 1) ** 0.85
    k = size / high
    x, y, z = p[:, 0] * k + size * 0.5, size - (p[:, 1] - lowest) * k, p[:, 2]
    image, depth = np.full((size, size, 3), 0.62) * (0.86, 1.0, 0.78), np.full((size, size), -9.0)
    for a, b, c in triangles:
        x0, x1, y0, y1 = int(max(0, min(x[a], x[b], x[c]))), int(min(size - 1, max(x[a], x[b], x[c]) + 1)), int(max(0, min(y[a], y[b], y[c]))), int(min(size - 1, max(y[a], y[b], y[c]) + 1))
        if x1 < x0 or y1 < y0: continue
        area = (x[b] - x[a]) * (y[c] - y[a]) - (x[c] - x[a]) * (y[b] - y[a])
        if abs(area) < 1e-6: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        u = ((x[b] - gx) * (y[c] - gy) - (x[c] - gx) * (y[b] - gy)) / area
        v = ((x[c] - gx) * (y[a] - gy) - (x[a] - gx) * (y[c] - gy)) / area
        w = 1 - u - v
        inside = (u >= 0) & (v >= 0) & (w >= 0)
        if not inside.any(): continue
        d = u * z[a] + v * z[b] + w * z[c]
        patch = depth[y0:y1 + 1, x0:x1 + 1]
        nearer = inside & (d > patch)
        patch[nearer] = d[nearer]
        image[y0:y1 + 1, x0:x1 + 1][nearer] = (u[..., None] * shade[a] + v[..., None] * shade[b] + w[..., None] * shade[c])[nearer]
    return (image * 255).astype(np.uint8)


def _job(job):
    k, clip, t, yaw, size, name = job
    return drawn(MESHES[k], at(RIG, clip, t), yaw, size=size, high=HIGH)


if __name__ == '__main__':
    from multiprocessing import Pool
    from PIL import Image
    path, name = sys.argv[1:3]
    clips = (sys.argv[3] if len(sys.argv) > 3 else 'idle,idle2,idle3').split(',')
    frames, yaw, size = (int(sys.argv[i]) if len(sys.argv) > i else v for i, v in ((4, 8), (5, -32), (6, 300)))
    MESHES, RIG = meshes(name), UNITS[name.rstrip('+')]()[0].rig
    HIGH = float(os.environ.get('FILM_HIGH', 2.5))
    jobs = []
    for i, clip in enumerate(clips):
        k = int(clip[-1]) - 1 if clip[-1] in '23' else int(clip.split(':')[1]) if ':' in clip else 0
        clip = clip.split(':')[0]
        end = RIG.clips[clip][-1][0]
        jobs += [(min(k, len(MESHES) - 1), clip, end * f / (frames - (0 if path.endswith('.gif') else 1) or 1), yaw, size, name) for f in range(frames)]
    with Pool() as pool: pictures = pool.map(_job, jobs, 1)
    rows = [pictures[i * frames:(i + 1) * frames] for i in range(len(clips))]
    if path.endswith('.gif'):
        both = [Image.fromarray(np.concatenate([row[f] for row in rows], 1)) for f in range(frames)]
        both[0].save(path, save_all=True, append_images=both[1:], duration=int(os.environ.get('FILM_MS', 80)), loop=0)
    else: Image.fromarray(np.concatenate([np.concatenate(row, 1) for row in rows], 0)).save(path)

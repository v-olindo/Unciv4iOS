"""Paints a picture again with brush strokes: large ones first, smaller ones only where they are still needed, thick paint catching the light"""
import numpy as np
from numba import njit
from scipy.ndimage import gaussian_filter

LONGEST = (9, 9, 8, 7, 6)          # Steps of a stroke, for each brush
NEED = (.0, .055, .060, .050, .045)  # How wrong the canvas must be before another stroke is worth it


def _flow(grey, sigma):
    """Direction along the edges, from the structure tensor"""
    gy, gx = np.gradient(gaussian_filter(grey, sigma * .5))
    xx, yy, xy = (gaussian_filter(q, sigma * 1.6) for q in (gx * gx, gy * gy, gx * gy))
    a = .5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2
    return np.cos(a), np.sin(a)


@njit(cache=True)
def _strokes(canvas, height, reference, fx, fy, bristle, spots, ids, r, longest, layer, seed):
    size = canvas.shape[0]
    path = np.zeros((longest + 2, 2))
    for k in range(len(spots)):
        py, px = spots[k]
        n = ids[k]
        np.random.seed((seed * 7919 + n * 31 + 17) % 4294967291)   # Each stroke has its own chance, so that changing one part of a picture leaves the strokes of the rest alone
        colour = reference[int(py), int(px)].copy()
        path[0, 0], path[0, 1] = py, px
        count, dx0, dy0 = 1, 0., 0.
        for i in range(longest):   # Follow the form until the colour changes
            dx, dy = fx[int(py), int(px)], fy[int(py), int(px)]
            if i == 0 and np.random.random() < .5 or i > 0 and dx * dx0 + dy * dy0 < 0:
                dx, dy = -dx, -dy
            dx, dy = .6 * dx + .4 * dx0, .6 * dy + .4 * dy0
            m = np.sqrt(dx * dx + dy * dy) + 1e-6
            dx0, dy0 = dx / m, dy / m
            py, px = py + dy0 * r, px + dx0 * r
            if not (0 <= py < size and 0 <= px < size) or np.abs(reference[int(py), int(px)] - colour).sum() > .13:
                break
            path[count, 0], path[count, 1] = py, px
            count += 1
        if count < 2:
            a, b = int(path[0, 0]), int(path[0, 1])
            path[1, 0], path[1, 1] = path[0, 0] + fy[a, b] * r * .6, path[0, 1] + fx[a, b] * r * .6
            count = 2
        tone = 1 + np.random.normal(0, .022)
        tint = 1 + np.random.normal(0, .010), 1 + np.random.normal(0, .010), 1 + np.random.normal(0, .010)
        y0, y1 = max(int(path[:count, 0].min() - r - 1), 0), min(int(path[:count, 0].max() + r + 2), size)
        x0, x1 = max(int(path[:count, 1].min() - r - 1), 0), min(int(path[:count, 1].max() + r + 2), size)
        for y in range(y0, y1):
            for x in range(x0, x1):
                best, along, across = 1e9, 0., 0.
                for i in range(count - 1):
                    ay, ax = path[i, 0], path[i, 1]
                    vy, vx = path[i + 1, 0] - ay, path[i + 1, 1] - ax
                    t = ((y - ay) * vy + (x - ax) * vx) / (vy * vy + vx * vx + 1e-6)
                    t = min(1., max(0., t))
                    qy, qx = y - ay - t * vy, x - ax - t * vx
                    d = qy * qy + qx * qx
                    if d < best:
                        best, along = d, i + t
                        across = np.sqrt(d) * (1. if qy * vx - qx * vy > 0 else -1.)
                u = np.sqrt(best) / r
                edge = min(1., max(0., (1.02 - u) * r * .8))
                if edge <= 0:
                    continue
                hair = bristle[int((across / r + 1.1) * 60 + n * 37) % 256, int(along * 18 + n * 91) % 512]
                dry = max(0., (along / (count - 1) - .55) / .45)   # The brush runs out
                alpha = edge * min(1., max(0., 1.25 - dry * 1.5 * hair - .25 * u * hair)) * .94
                for c in range(3):
                    shade = colour[c] * (tone + (hair - .5) * .07) * tint[c]
                    canvas[y, x, c] += (shade - canvas[y, x, c]) * alpha
                height[y, x] += (hair * (.6 + .6 * min(1., u)) * (1. - .16 * layer) - height[y, x]) * alpha


def repaint(picture, detail, radii=(26, 13, 7, 3.6, 2.0), seed=1, thickness=.9, region=None):
    """`detail` 0..1 says where the small brushes are used: 1 in a face. Sizes are for 1000 pixels.

    `region`: only this part has to be right. It comes out stroke for stroke as when the whole picture is painted, in a fraction of the time
    """
    size = picture.shape[0]
    k = size / 1000
    rng = np.random.default_rng(seed)
    canvas = np.ones_like(picture) * np.array([.42, .33, .22])   # Toned ground
    height = np.zeros((size, size))
    bristle = gaussian_filter(rng.normal(size=(256, 512)), (.7, 9), mode="wrap")
    bristle = (bristle - bristle.min()) / np.ptp(bristle)
    wanted = [None] * len(radii)
    if region is not None:   # A stroke matters if it can reach the region, or decide a later stroke that can
        from scipy.ndimage import distance_transform_edt
        far = distance_transform_edt(~region)
        reach = 0.
        for layer in range(len(radii) - 1, -1, -1):
            reach += radii[layer] * k * (LONGEST[layer] + 2.5)
            wanted[layer] = far < reach
    for layer, r0 in enumerate(radii):
        r = r0 * k
        reference = np.ascontiguousarray(np.stack([gaussian_filter(picture[..., i], r * .35) for i in range(3)], -1))
        fx, fy = _flow(reference.mean(-1), max(2., r))
        step = max(1.6, r * .85)
        y, x = np.mgrid[step / 2:size:step, step / 2:size:step]
        spots = np.stack([y.ravel(), x.ravel()], 1) + rng.uniform(-.45, .45, (y.size, 2)) * step
        spots = np.clip(spots, 0, size - 1)
        iy, ix = spots.astype(int).T
        need = gaussian_filter(np.abs(reference - canvas).sum(-1), r * .4)[iy, ix] > NEED[layer]
        if layer >= 2:
            need &= rng.random(len(spots)) < (.35 + .65 * detail[iy, ix] if layer == 2 else detail[iy, ix] ** .7)
        if wanted[layer] is not None:
            need &= wanted[layer][iy, ix]
        order = rng.permutation(len(spots))
        order = order[need[order]]
        _strokes(canvas, height, reference, fx, fy, bristle, spots[order], order, r, LONGEST[layer], layer, seed + layer)
    # Raking light over the ridges of paint
    gy, gx = np.gradient(gaussian_filter(height, .6 * k))
    light = np.clip(-(gx * .7 + gy * .7) * thickness, -.22, .22)
    return np.clip(canvas * (1 + light[..., None] * .55), 0, 1)

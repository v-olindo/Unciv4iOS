"""Paints a picture again with brush strokes: large ones first, smaller ones only where they are still needed, thick paint catching the light"""
import numpy as np
from scipy.ndimage import gaussian_filter


def _flow(grey, sigma):
    """Direction along the edges, from the structure tensor"""
    gy, gx = np.gradient(gaussian_filter(grey, sigma * .5))
    xx, yy, xy = (gaussian_filter(q, sigma * 1.6) for q in (gx * gx, gy * gy, gx * gy))
    a = .5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2
    return np.cos(a), np.sin(a)


def repaint(picture, detail, radii=(26, 13, 7, 3.6, 2.0), seed=1, thickness=.9):
    """`detail` 0..1 says where the small brushes are used: 1 in a face. Sizes are for 1000 pixels"""
    size = picture.shape[0]
    k = size / 1000
    rng = np.random.default_rng(seed)
    canvas = np.ones_like(picture) * np.array([.42, .33, .22])   # Toned ground
    height = np.zeros((size, size))
    bristle = gaussian_filter(rng.normal(size=(256, 512)), (.7, 9), mode="wrap")
    bristle = (bristle - bristle.min()) / np.ptp(bristle)
    for layer, r0 in enumerate(radii):
        r = r0 * k
        reference = np.stack([gaussian_filter(picture[..., i], r * .35) for i in range(3)], -1)
        fx, fy = _flow(reference.mean(-1), max(2., r))
        step = max(1.6, r * .85)
        y, x = np.mgrid[step / 2:size:step, step / 2:size:step]
        spots = np.stack([y.ravel(), x.ravel()], 1) + rng.uniform(-.45, .45, (y.size, 2)) * step
        spots = np.clip(spots, 0, size - 1)
        iy, ix = spots.astype(int).T
        error = gaussian_filter(np.abs(reference - canvas).sum(-1), r * .4)
        need = error[iy, ix] > (.0, .055, .060, .050, .045)[layer]
        if layer >= 2:
            need &= rng.random(len(spots)) < (.35 + .65 * detail[iy, ix] if layer == 2 else detail[iy, ix] ** .7)
        order = rng.permutation(np.where(need)[0])
        longest = (9, 9, 8, 7, 6)[layer]
        for n in order:
            py, px = spots[n]
            colour = reference[int(py), int(px)]
            path = [(py, px)]
            dx0, dy0 = 0., 0.
            for i in range(longest):
                a, b = int(py), int(px)
                dx, dy = fx[a, b], fy[a, b]
                if dx * dx0 + dy * dy0 < 0:
                    dx, dy = -dx, -dy
                if i == 0 and rng.random() < .5:
                    dx, dy = -dx, -dy
                dx, dy = .6 * dx + .4 * dx0, .6 * dy + .4 * dy0
                m = np.hypot(dx, dy) + 1e-6
                dx0, dy0 = dx / m, dy / m
                py, px = py + dy0 * r, px + dx0 * r
                if not (0 <= py < size and 0 <= px < size) or np.abs(reference[int(py), int(px)] - colour).sum() > .13:
                    break
                path.append((py, px))
            if len(path) < 2:
                path.append((path[0][0] + fy[iy[n], ix[n]] * r * .6, path[0][1] + fx[iy[n], ix[n]] * r * .6))
            path = np.array(path)
            y0, x0 = np.maximum(np.floor(path.min(0) - r - 1), 0).astype(int)
            y1, x1 = np.minimum(np.ceil(path.max(0) + r + 2), size).astype(int)
            gy, gx = np.mgrid[y0:y1, x0:x1]
            best = np.full(gy.shape, 1e9)
            along, across = np.zeros(gy.shape), np.zeros(gy.shape)
            for i in range(len(path) - 1):
                (ay, ax), (by, bx) = path[i], path[i + 1]
                vy, vx = by - ay, bx - ax
                length = vy * vy + vx * vx + 1e-6
                t = np.clip(((gy - ay) * vy + (gx - ax) * vx) / length, 0, 1)
                qy, qx = gy - ay - t * vy, gx - ax - t * vx
                d = qy * qy + qx * qx
                better = d < best
                best = np.where(better, d, best)
                along = np.where(better, i + t, along)
                across = np.where(better, np.sign(qy * vx - qx * vy) * np.sqrt(d), across)
            total = len(path) - 1
            u = np.sqrt(best) / r
            hair = bristle[((across / r + 1.1) * 60 + n * 37).astype(int) % 256, (along * 18 + n * 91).astype(int) % 512]
            dry = np.clip((along / total - .55) / .45, 0, 1)     # The brush runs out
            alpha = np.clip((1.02 - u) * r * .8, 0, 1) * np.clip(1.25 - dry * 1.5 * hair - .25 * u * hair, 0, 1) * .94
            shade = colour * (1 + rng.normal(0, .022) + (hair[..., None] - .5) * .07) * (1 + rng.normal(0, .010, 3))
            part = canvas[y0:y1, x0:x1]
            part += (shade - part) * alpha[..., None]
            h = height[y0:y1, x0:x1]
            h += (hair * (.6 + .6 * np.clip(u, 0, 1)) * (1. - .16 * layer) - h) * alpha
    # Raking light over the ridges of paint
    gy, gx = np.gradient(gaussian_filter(height, .6 * k))
    light = np.clip(-(gx * .7 + gy * .7) * thickness, -.22, .22)
    return np.clip(canvas * (1 + light[..., None] * .55), 0, 1)

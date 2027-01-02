"""
Lengths off a photograph: fits a camera to points whose place on the ship is known and then reads others that lie in a plane with known x, most often that of the masts (x = 0).
  python3 measure.py points.json
points.json: {"size": [width, height], "known": {"name": [[px, py], [x, y, z]], ...}, "read": {"name": [[px, py], x], ...}}
Pixels from the upper left; metres as in shipyard.py: +x to port, bow at -y, z up from the sea. Six known points that are not all in one plane are enough, more are better; what does not fit shows in the residuals.
"""
import json
import sys
import numpy as np


def camera(p, size):
    """p: place of the eye, yaw and pitch and roll, focal length in widths of the picture"""
    yaw, pitch, roll = p[3:6]
    ahead = np.array([np.sin(yaw) * np.cos(pitch), np.cos(yaw) * np.cos(pitch), np.sin(pitch)])
    right = np.array([np.cos(yaw), -np.sin(yaw), 0.0])
    up = np.cross(right, ahead)
    c, s = np.cos(roll), np.sin(roll)
    return p[:3], ahead, c * right + s * up, c * up - s * right, p[6] * size[0]


def shown(p, size, at):
    eye, ahead, right, up, f = camera(p, size)
    d = np.asarray(at, float) - eye
    z = np.maximum(d @ ahead, 1e-3)
    return np.stack([size[0] / 2 + f * (d @ right) / z, size[1] / 2 - f * (d @ up) / z], -1)


def fit(size, pixels, places):
    """Levenberg and Marquardt from many sides: (camera, root mean square of what is left in pixels)"""
    pixels, places = np.asarray(pixels, float), np.asarray(places, float)
    middle, span = places.mean(0), np.ptp(places, 0).max()
    def left(p): return ((shown(p, size, places) - pixels) / size[0]).ravel()
    best = None
    for side in np.arange(0, 360, 30):
        for far in (1.2, 3.0):
            for high in (0.05, 0.4):
                a = np.radians(side)
                eye = middle + span * far * np.array([np.sin(a), -np.cos(a), high])
                d = middle - eye
                p = np.array([*eye, np.arctan2(d[0], d[1]), np.arctan2(d[2], np.hypot(d[0], d[1])), 0.0, far * 0.9])
                r, lam = left(p), 1e-2
                for _ in range(120):
                    step = np.maximum(np.abs(p), 0.1) * 1e-6
                    J = np.array([(left(p + np.eye(7)[k] * step[k]) - r) / step[k] for k in range(7)]).T
                    A = J.T @ J
                    try: q = p + np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-12), -J.T @ r)
                    except np.linalg.LinAlgError: break
                    s = left(q)
                    if np.isfinite(s).all() and s @ s < r @ r:
                        done = r @ r - s @ s < 1e-12
                        p, r, lam = q, s, max(lam / 4, 1e-9)
                        if done: break
                    else:
                        lam *= 5
                        if lam > 1e8: break
                if p[6] > 0.2 and (best is None or r @ r < best[1]): best = p, r @ r
    return best[0], float(np.sqrt(best[1] / len(pixels)) * size[0])


def read(p, size, pixel, x):
    """Where the ray through a pixel meets the plane with that x"""
    eye, ahead, right, up, f = camera(p, size)
    d = ahead * f + right * (pixel[0] - size[0] / 2) + up * (size[1] / 2 - pixel[1])
    return eye + d * (x - eye[0]) / d[0]


if __name__ == '__main__':
    with open(sys.argv[1]) as file: told = json.load(file)
    names = list(told['known'])
    pixels, places = zip(*told['known'].values())
    p, off = fit(told['size'], pixels, places)
    print(f'camera at {p[:3].round(2)}, focal length {p[6]:.2f} widths; {off:.1f} pixels off')
    for n, a, b in zip(names, shown(p, told['size'], np.array(places, float)), pixels): print(f'  {n}: {np.hypot(*(a - b)):.1f} pixels')
    for n, (pixel, x) in told['read'].items(): print(f'{n}: x {x}, y {read(p, told["size"], pixel, x)[1]:.2f}, z {read(p, told["size"], pixel, x)[2]:.2f}')

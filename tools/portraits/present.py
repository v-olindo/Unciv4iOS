#!/usr/bin/env python3
"""From renders to the images of the game: brush work, relief in two colours, backdrops.

    python present.py RENDERS_DIR      # writes android/assets/ExtraImages/LeaderIcons and LeaderFaces
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.signal import fftconvolve


def load(path):
    """Premultiplied colour and alpha, 0..1"""
    a = np.asarray(Image.open(path).convert("RGBA"), float) / 255
    return a[..., :3] * a[..., 3:], a[..., 3]


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def brush(colour, alpha, radius, sharp=8.):
    """Generalised Kuwahara filter: every pixel takes the colour of the calmest of eight sectors around it, like a stroke that respects edges"""
    n = int(radius * 1.6)
    y, x = np.mgrid[-n:n + 1, -n:n + 1].astype(float)
    window = np.exp(-(x * x + y * y) / (2 * (radius * .55) ** 2))
    angle = np.arctan2(y, x)
    channels = [colour[..., i] for i in range(3)] + [alpha]
    top = bottom = 0
    for k in range(8):
        d = np.abs(np.angle(np.exp(1j * (angle - k * np.pi / 4))))
        w = window * np.clip(1.25 - d / (np.pi / 4), 0, 1)
        w[n, n] = window[n, n] * .3
        w /= w.sum()
        mean = [fftconvolve(np.pad(c, n, mode="edge"), w, "valid") for c in channels]
        square = [fftconvolve(np.pad(c * c, n, mode="edge"), w, "valid") for c in channels]
        spread = np.sqrt(np.clip(sum(s - m * m for s, m in zip(square, mean)), 0, None))
        g = 1 / (1 + (spread * 255 / 6) ** (sharp / 2))
        top = top + np.stack(mean, -1) * g[..., None]
        bottom = bottom + g
    out = top / bottom[..., None]
    return out[..., :3], np.clip(out[..., 3], 0, 1)


def noise(size, scale, seed, stretch=(1, 1)):
    rng = np.random.default_rng(seed)
    a = gaussian_filter(rng.normal(size=(size, size)), (scale * stretch[0], scale * stretch[1]), mode="wrap")
    return a / a.std()


def painted(colour, alpha, fine=.45, seed=1):
    """Oil paint: broad strokes on cloth and ground, finer in the face, bristle marks in the light"""
    size = len(alpha)
    r = size / 1000
    broad, a1 = brush(colour, alpha, 5.2 * r)
    close, a2 = brush(colour, alpha, 3.2 * r)
    y, x = np.mgrid[0:size, 0:size] / size
    face = np.exp(-(((x - .52) / .26) ** 2 + ((y - .40) / .26) ** 2) ** 2)[..., None]
    c = broad * (1 - face) + (close * (1 - fine) + colour * fine) * face
    a = a1 * (1 - face[..., 0]) + a2 * face[..., 0]
    # Bristles follow the form: noise smeared along the lines of equal light
    light = gaussian_filter(c.mean(-1), 5 * r)
    gy, gx = np.gradient(light)
    m = np.hypot(gx, gy) + 1e-5
    dx, dy = -gy / m, gx / m
    dx, dy = gaussian_filter(dx, 6 * r), gaussian_filter(dy, 6 * r)
    m = np.hypot(dx, dy) + 1e-5
    dx, dy = dx / m, dy / m
    grain = np.random.default_rng(seed).normal(size=(size, size))
    grain = gaussian_filter(grain, .8 * r)
    yy, xx = np.mgrid[0:size, 0:size].astype(float)
    total = np.zeros_like(grain)
    for way in (1, -1):
        px, py = xx.copy(), yy.copy()
        for _ in range(9):
            i, j = np.clip(py.round().astype(int), 0, size - 1), np.clip(px.round().astype(int), 0, size - 1)
            total += grain[i, j]
            px += way * dx[i, j] * 1.8 * r
            py += way * dy[i, j] * 1.8 * r
    total /= total.std()
    # Only where there is a form to follow: on even cloth the lines would curl like a fingerprint
    form = smooth(.0006, .0030, gaussian_filter(np.hypot(gx, gy), 10 * r) * r)
    c = c * (1 + .028 * total * form * (1 - .55 * face[..., 0]))[..., None]
    c = np.clip(c, 0, None)
    # A painter's palette: a little more colour, warm lights, umber shadows
    grey = c.mean(-1, keepdims=True)
    c = grey + (c - grey) * 1.10
    lum = np.clip(grey / np.maximum(a[..., None], .05), 0, 1)
    c = c * (1 + (np.array([.05, .012, -.05]) * lum + np.array([.05, 0., -.03]) * (1 - lum)))
    return np.clip(c, 0, 1), a


def cut_edge(size, seed, start=.865, end=.985):
    """The bust ends like a wash that was not carried to the edge of the paper"""
    y, x = np.mgrid[0:size, 0:size] / size
    n = noise(size, size * .05, seed, (.5, 1.6)) * .014 + noise(size, size * .008, seed + 1, (.5, 2.)) * .008
    d = y + .30 * np.maximum(np.abs(x - .5) - .24, 0) ** 1.5 + n
    return (1 - smooth(start, end, d)) * smooth(0, .03, np.minimum(x, 1 - x) + n * .5)


def save(path, colour, alpha, size=None):
    a = np.clip(alpha, 0, 1)
    rgb = np.clip(colour / np.maximum(a, 1e-4)[..., None], 0, 1)
    im = Image.fromarray((np.dstack([rgb, a]) * 255).round().astype(np.uint8), "RGBA")
    if size:
        im = Image.fromarray((np.dstack([np.clip(colour, 0, 1), a]) * 255).round().astype(np.uint8), "RGBA").resize((size, size), Image.LANCZOS)
        b = np.asarray(im, float) / 255
        rgb = np.clip(b[..., :3] / np.maximum(b[..., 3:], 1e-3), 0, 1)
        im = Image.fromarray((np.dstack([rgb, b[..., 3]]) * 255).round().astype(np.uint8), "RGBA")
    im.save(path, optimize=True)
    return im


def bust(path, seed=1):
    c, a = painted(*load(path), seed=seed)
    e = cut_edge(len(a), seed)
    return c * e[..., None], a * e


def struck(path):
    """The medal in grey: the game multiplies it with a nation's colour"""
    c, a = load(path)
    g = c.mean(-1)
    inside = np.maximum(a, 1e-3)
    v = g / inside
    lo, hi = np.quantile(v[a > .9], (.02, .985))
    v = np.clip((v - lo) / (hi - lo), 0, 1) ** .85
    v = .10 + .90 * v
    size = len(a)
    y, x = np.mgrid[0:size, 0:size] / size
    cut = 1 - smooth(.90, .915, y + .10 * (2 * (x - .5)) ** 2)
    a = a * cut
    # As large as fits into the coin: the smallest circle around the figure
    ys, xs = np.nonzero(a > .3)
    cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    for _ in range(60):
        d = np.hypot(ys - cy, xs - cx)
        k = d.argmax()
        cy, cx = cy + (ys[k] - cy) * .04, cx + (xs[k] - cx) * .04
    r = np.hypot(ys - cy, xs - cx).max() * 1.01
    g = np.linspace(-r, r, size)
    where = np.meshgrid(cy + g, cx + g, indexing="ij")
    grey, a = (map_coordinates(q, where, order=1) for q in (v * a, a))
    return np.dstack([grey] * 3), a


# ---------------------------------------------------------------- scenes behind the sitters

def hexa(c):
    return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]) / 255


class Backdrop:
    """Layers from far to near, each a mask with a colour, painted over with the same brush as the sitter"""

    def __init__(self, size, top, bottom, seed=0, glow=None):
        self.size, self.seed = size, seed
        self.y, self.x = np.mgrid[0:size, 0:size] / size
        t = smooth(0, 1, self.y + noise(size, size * .06, seed, (.4, 2.)) * .05)[..., None]
        self.c = hexa(top) * (1 - t) + hexa(bottom) * t
        if glow:
            colour, gx, gy, r = glow
            g = np.exp(-(((self.x - gx) / r) ** 2 + ((self.y - gy) / r) ** 2))[..., None]
            self.c = self.c * (1 - g) + hexa(colour) * g

    def lay(self, mask, colour, amount=1., shade=0.):
        """`shade` darkens towards the bottom"""
        self.seed += 1
        col = hexa(colour) * (1 + .10 * noise(self.size, self.size * .02, self.seed, (.6, 1.6)) - shade * self.y)[..., None]
        m = np.clip(gaussian_filter(np.asarray(mask, float), self.size / 700) * amount, 0, 1)[..., None]
        self.c = self.c * (1 - m) + np.clip(col, 0, 1) * m

    def ridge(self, height, rough, colour, amount=1., seed=0, mist=None):
        """Hills or mountains up to `height` from the top"""
        rng = np.random.default_rng(seed)
        line = sum(rough / k ** 1.1 * np.sin(2 * np.pi * (k * self.x[0] * 1.3 + rng.random())) for k in range(1, 14))
        self.lay(self.y > height - line, colour, amount)
        if mist:
            self.lay(np.exp(-((self.y - height - .10) / .07) ** 2), mist, .5)

    def shape(self, draw, colour, amount=1., shade=0.):
        """draw(ImageDraw, size)"""
        im = Image.new("L", (self.size, self.size), 0)
        draw(ImageDraw.Draw(im), self.size)
        self.lay(np.asarray(im) / 255, colour, amount, shade)

    def drape(self, side, width, colour, seed=0):
        """A curtain gathered at one side: folds as light and shadow"""
        x = self.x if side < 0 else 1 - self.x
        edge = width * (1 - .45 * np.exp(-((self.y - .72) / .16) ** 2)) + .02 * np.sin(self.y * 9 + seed)
        u = x / np.maximum(edge, .01)
        fold = .5 + .5 * np.sin(u * 21 + 1.4 * np.sin(self.y * 3 + seed) + 2. * self.y)
        m = gaussian_filter((x < edge).astype(float), self.size / 500)[..., None]
        col = hexa(colour) * (.35 + 1.0 * fold ** 1.4)[..., None]
        self.c = self.c * (1 - m) + np.clip(col, 0, 1) * m

    def paint(self):
        c, _ = brush(np.clip(self.c, 0, 1), np.ones((self.size,) * 2), 11 * self.size / 1000)
        weave = noise(self.size, self.size * .0012, 77) * .012 + noise(self.size, self.size * .03, 78, (.5, 2)) * .02
        return np.clip(c * (1 + weave)[..., None], 0, 1)


def grade(c, a):
    """The palette of an old master: luminous warm lights, umber shadows that still have colour"""
    grey = c.mean(-1, keepdims=True)
    c = grey + (c - grey) * 1.02
    lum = np.clip(grey / np.maximum(a[..., None], .05), 0, 1)
    return np.clip(c * (1 + np.array([.03, .0, -.05]) * lum + np.array([.05, .0, -.02]) * (1 - lum)), 0, 1)


def scene(path, backdrop, seed=1, strokes=True, region=None):
    """`path` may be (premultiplied colour, alpha) instead of a file. `region`: see brushwork.repaint"""
    from brushwork import repaint
    c, a = load(path) if isinstance(path, str) else path
    c = grade(c, a)
    ground = backdrop(len(a))
    # The sitter throws a little shade on the air behind, and the corners fall away
    halo = gaussian_filter(a, len(a) * .035)[..., None]
    ground = ground * (1 - .28 * halo)
    y, x = np.mgrid[0:len(a), 0:len(a)] / len(a) - .5
    out = c + ground * (1 - a[..., None])
    out = np.clip(out * (1 - .55 * smooth(.42, .80, np.hypot(x, y)))[..., None], 0, 1)
    if not strokes:
        return out
    inside = gaussian_filter(a, len(a) * .004)
    face = np.exp(-((x / .19) ** 2 + ((y + .09) / .21) ** 2) ** 2)
    detail = np.clip(.05 + .42 * inside + .75 * face * inside, 0, 1)
    paint = repaint(out, detail, seed=seed, region=region)
    # Eyes and mouth stay as drawn; elsewhere the strokes rule
    # Crisp where form turns sharply, loose elsewhere
    k = len(a) / 1000
    fine = np.stack([gaussian_filter(out[..., i], 1.1 * k) for i in range(3)], -1)
    turn = sum(np.hypot(*np.gradient(fine[..., i])) for i in range(3)) * k
    crisp = gaussian_filter(smooth(.05, .16, turn) * gaussian_filter(a, 3 * k), 1.6 * k)
    keep = np.clip(.08 * inside + .30 * face * inside + .85 * crisp, 0, .92)[..., None]
    return np.clip(paint * (1 - keep) + out * keep, 0, 1)


def round_crop(rgb, view, size=192):
    """The face for lists and cards, as a disc"""
    n = len(rgb)
    h = view["height"]
    middle, extent = view.get("face", (.12, 2.95))
    side = extent / h * n
    top = (.5 - (middle - view["centre"][1]) / h) * n - side / 2
    left = (.5 + .10 * view.get("turn", -28.) / -28. / h) * n - side / 2   # The face is off the middle by as much as the head is turned
    pad = n // 4
    rgb = np.pad(rgb, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
    top, left = top + pad, left + pad
    im = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).crop((left, top, left + side, top + side)).resize((size, size), Image.LANCZOS)
    y, x = np.mgrid[0:size * 4, 0:size * 4] / (size * 2) - 1
    mask = Image.fromarray(((np.hypot(x, y) < .995) * 255).astype(np.uint8)).resize((size, size), Image.LANCZOS)
    im.putalpha(mask)
    return im


def finish(job):
    renders, assets, name, view = job
    from scenes import SCENES
    out = scene(os.path.join(renders, name + ".png"), SCENES[name])
    big = Image.fromarray((out * 255).astype(np.uint8)).resize((640, 640), Image.LANCZOS)
    big.save(os.path.join(assets, "LeaderIcons", name + ".jpg"), quality=90, optimize=True)
    round_crop(out, view).save(os.path.join(assets, "LeaderFaces", name + ".png"), optimize=True)


def city(job):
    """City-states are a place, without a person"""
    assets, name = job
    from brushwork import repaint
    from scenes import SCENES
    ground = SCENES[name](900)
    y, x = np.mgrid[0:900, 0:900] / 900 - .5
    ground = ground * (1 - .45 * smooth(.45, .80, np.hypot(x, y)))[..., None]
    ground = .5 * repaint(np.clip(ground, 0, 1), np.full((900, 900), .55)) + .5 * ground   # Small things must stay readable
    Image.fromarray((np.clip(ground, 0, 1) * 255).astype(np.uint8)).resize((640, 640), Image.LANCZOS).save(os.path.join(assets, "LeaderIcons", name + ".jpg"), quality=90, optimize=True)


def main():
    from concurrent.futures import ProcessPoolExecutor
    from build import sitters
    renders = sys.argv[1]
    assets = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "android", "assets", "ExtraImages")
    for folder in ("LeaderIcons", "LeaderFaces"):
        os.makedirs(os.path.join(assets, folder), exist_ok=True)
    jobs = [(renders, assets, name, view) for name, (_, view) in sitters().items() if os.path.exists(os.path.join(renders, name + ".png"))]
    from scenes import SCENES
    cities = [name for name in SCENES if name.startswith("City-")]
    with ProcessPoolExecutor() as pool:
        list(pool.map(finish, jobs))
        list(pool.map(city, [(assets, name) for name in cities]))
    print(len(jobs), "portraits")


if __name__ == "__main__":
    main()

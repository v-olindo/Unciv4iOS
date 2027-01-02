"""Straw for roofs whose layers are modelled themselves (tools/buildings3d/studio): nothing but stalks, without the edges of courses drawn in"""
import numpy as np

from . import pattern


@pattern("thatch_straw", rows=96, columns=512)
def straw(p, q):
    """Stalks by the ten thousand, lying down the slope over and under each other, in bundles that swell a little; the uppermost have come loose and lie across.
    Each is a round stalk in the model, so that light, shade and relief between them are real. Laid 2.5 times as closely as the rest of the atlas: see `enlarge`"""
    p.bed(-0.10, bumps=0, color=(0.045, 0.030, 0.016))
    area = p.w * p.h
    def layer(count, low, high, r0, r1, long, lean, spread, hue, warm=0.0):
        x, y = p.rng.uniform(0, p.w, count), p.rng.uniform(0, p.h, count)
        # Bundles: as wide as a hand, a few lengths of a stalk long, each of its own colour and height
        w = q["bundle"]
        c = np.floor(x / w + 0.35 * np.sin(y * 2.1 * np.pi / p.h * 2))
        r = np.floor(y / 1.8 + 0.37 * c)
        key = (np.abs(np.sin(c * 12.9898 + r * 78.233) * 43758.5453)) % 1.0
        across = (x / w) % 1.0 - 0.5
        swell = np.sqrt(np.clip(1 - (across / 0.62) ** 2, 0, 1)) * q["thickness"] * (0.6 + 0.8 * key)
        z = swell + p.rng.uniform(low, high, count)
        far, side = p.rng.uniform(*long, count), p.rng.normal(0, lean, count)
        tone = np.exp(p.rng.normal(0, spread, count) + 0.42 * (key - 0.5))[:, None] * np.column_stack([1 + (h := p.rng.normal(warm, hue, count)), np.ones(count), 1 - 1.4 * h])
        r_ = p.rng.uniform(r0, r1, count)
        # Its butt end is uppermost, as each bundle covers the heads of the one below
        p.strand(np.column_stack([x, y, z + 0.016]), np.column_stack([x + side * far, y + far, z - 0.020]), r_, r_ * 0.7, np.clip(tone, 0.15, 2.4), sides=4)
    # Reed is as long as a man: short pieces would come out as grain, not as fibres
    layer(int(area * 90), -0.050, 0.000, 0.014, 0.022, (1.1, 2.0), 0.022, 0.20, 0.04)
    layer(int(area * 75), 0.000, 0.022, 0.012, 0.019, (0.9, 1.9), 0.030, 0.30, 0.05)
    layer(int(area * 9 * (0.4 + q["raggedness"])), 0.024, 0.038, 0.010, 0.014, (0.4, 1.1), 0.12, 0.26, 0.05, 0.04)

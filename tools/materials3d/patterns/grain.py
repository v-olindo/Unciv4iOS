"""Wood of which one trunk, post, beam or board is modelled itself (tools/buildings3d/studio): only its grain, without the joints between boards that `planks` has"""
import math

import numpy as np

from . import pattern


@pattern("wood_grain", rows=32, columns=512)
def grain(p, q):
    """Fibres along the patch in streaks of two widths, checks where the trunk has split while it dried, a knot here and there with the fibres swinging around it. Laid 2.5 times as closely
    as the rest of the atlas, like straw: a trunk is as wide as ten texels"""
    knots = [(p.rng.uniform(0, p.w), p.rng.uniform(0, p.h), p.rng.uniform(0.035, 0.055)) for _ in range(int(p.w * p.h * q["knots"]))]
    wide = lambda x, y: p.noise(x, y, 3.2, 3, 2, 0.22)
    fine = lambda x, y: p.noise(x, y, 1.3, 5, 2, 0.075)
    split = lambda x, y: np.clip(p.noise(x, y, 1.9, 9, 2, 0.075) - 0.44, 0.0, 0.20)
    depth = q["relief"]
    light = lambda x, y: np.clip(1.0 + 0.16 * wide(x, y) + 0.26 * fine(x, y) - 2.0 * split(x, y), 0.45, 1.6)
    p.surface(0, p.w, 0, p.h, math.ceil(p.w / 0.05) + 1, math.ceil(p.h / 0.011) + 1, lambda x, y: depth * (0.35 * wide(x, y) + 0.55 * fine(x, y) - 2.2 * split(x, y)), lambda x, y: light(x, y)[:, None] * np.ones(3))
    for x, y, r in knots:
        for k, tone in ((1.0, 0.62), (0.55, 0.34)):
            turns = np.linspace(0, 2 * np.pi, 11)[:-1]
            p.stone([(x + math.cos(t) * r * k * 1.7, y + math.sin(t) * r * k) for t in turns], depth * (0.5 + 0.3 * (1 - k)), 0.03, chamfer=0.006, tone=(tone, tone * 0.92, tone * 0.84), rough=0.9)

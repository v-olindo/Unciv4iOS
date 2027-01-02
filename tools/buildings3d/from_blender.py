"""The simple versions of what tools/wonders3d models in Blender: they stand among the other buildings for the view from afar, while a wonder is being built, and where a device
cannot show its pictures. Their colours are those of the pictures, averaged around each corner; the atlas adds nothing to them."""
import functools
import os

import numpy as np

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "from_blender")
STRIP = "plaster"


@functools.lru_cache
def _texel():
    """What the atlas has in the middle of that strip"""
    from PIL import Image
    import build
    import textures
    top = 0
    for name, _ in textures.STRIPS:
        high = build.strip_heights()[name]
        if name == STRIP: break
        top += high
    picture = np.asarray(Image.open(os.path.join(build.ASSETS, "Buildings.png")).convert("RGB"), np.float32) / 255
    return picture[int(top + high * 0.5), 256]


def arrays(name):
    """The same from near and from afar: there are few of them on a map, and with fewer triangles they fall apart"""
    with np.load(os.path.join(FOLDER, name + ".npz")) as f: place, normal, color, sun, tri = (f["near_" + k].astype(np.float32) for k in ("place", "normal", "color", "sun", "tri"))
    n = len(place)
    c = color[:, :3] / 255
    # The shader takes purity away from painted colours, and these are measured ones
    grey = (c * (0.32, 0.58, 0.10)).sum(1, keepdims=True)
    c = np.clip(grey + (c - grey * (1.0, 1.0, 1.0)) / 0.80, 0.02, 1.2) * (0.80 + 0.20 * sun[:, None] / 255)
    return {"pos": place / 20000, "nor": normal / 127, "uv": np.full((n, 2), 0.5), "col": np.clip(c / _texel(), 0, 1.25), "slot": np.zeros(n, int), "strip": np.array([STRIP] * n),
            "tri": tri.astype(int), "ao": color[:, 3] / 255, "light": np.ones((n, 3))}


def names(): return sorted(f[:-4] for f in os.listdir(FOLDER) if f.endswith(".npz")) if os.path.isdir(FOLDER) else []

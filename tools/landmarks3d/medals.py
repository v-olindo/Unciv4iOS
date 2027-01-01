"""Round pictures for the card that tells of a discovery: python medals.py <folder>. The folder has <name without blanks>-moment.png, taken with moment.orders of showcase.py."""
import os
import sys
import numpy as np
from PIL import Image

import places
from build import ASSETS

SIZE = 256


def medal(picture):
    """The left part of the picture, where the wonder is, in a rim of brass"""
    w, h = picture.size
    side = int(h * 0.90)
    left = int(w * 0.285 - side / 2)
    top = int((h - side) * 0.55)
    inner = np.asarray(picture.convert("RGB").crop((left, top, left + side, top + side)).resize((SIZE, SIZE), Image.LANCZOS), np.float32) / 255
    y, x = np.mgrid[0:SIZE, 0:SIZE] + 0.5
    r = np.hypot(x - SIZE / 2, y - SIZE / 2) / (SIZE / 2)
    edge = lambda at: np.clip((at - r) * SIZE / 2 + 0.5, 0, 1)[..., None]
    light = (0.5 + 0.5 * ((SIZE / 2 - x) + (SIZE / 2 - y)) / (r * SIZE / 1.42 + 1))[..., None]
    brass = np.array([0.42, 0.28, 0.12]) + light * np.array([0.48, 0.42, 0.28])
    out = np.ones((SIZE, SIZE, 3)) * np.array([0.25, 0.16, 0.07])
    out = out * (1 - edge(0.975)) + brass * edge(0.975)
    out = out * (1 - edge(0.905)) + np.array([0.25, 0.16, 0.07]) * edge(0.905)
    out = out * (1 - edge(0.885)) + inner * edge(0.885)
    return Image.fromarray((np.concatenate([out, edge(0.995)], 2) * 255).clip(0, 255).astype("u1"))


if __name__ == "__main__":
    for name in places.MODELS:
        path = os.path.join(sys.argv[1], name.replace(" ", "").replace("'", "") + "-moment.png")
        if os.path.exists(path): medal(Image.open(path)).quantize(200, method=Image.Quantize.FASTOCTREE).save(os.path.join(ASSETS, name.replace("'", "") + ".png"), optimize=True)
        else: print("none for", name)

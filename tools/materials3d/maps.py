"""From a baked patch to what the game's two textures hold: weathering by the shape of the patch, packing, smaller copies.

A: base colour as square roots, a: mask. B: normal x and y, roughness, occlusion. See docs/ios-port/PBR-materials.md.
"""
import numpy as np
from scipy import ndimage

RELIEF = 1.5     # bumps are drawn this much steeper than they are, as all of it is seen from high above
HOLLOW = 1.15
K = 0.60        # A holds this share of full brightness where a material is at its base colour, so that there is room for brighter stones

DEFAULT = {"dirt": (0.15, 0.11, 0.07), "moss": (0.10, 0.13, 0.04), "lichen": (0.34, 0.33, 0.22), "soot": (0.035, 0.03, 0.027), "patina": (0.20, 0.36, 0.28), "rust": (0.15, 0.05, 0.02),
           "limewashWear": (0.42, 0.33, 0.23), "bleaching": (0.45, 0.42, 0.36), "salt": (0.6, 0.58, 0.54), "wetness": None}
ROUGH = {"dirt": 0.97, "moss": 0.98, "lichen": 0.95, "soot": 0.95, "patina": 0.75, "rust": 0.92, "limewashWear": 0.95, "bleaching": 0.9, "salt": 0.9, "wetness": 0.35}
ON_CORNERS = ("foot", "top", "north")       # done by the building's corners, see corner_rules


def tint_of(color): return np.sqrt(np.asarray(color, float) / K)


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(shape, across, along, seed, tiles_up):
    """Repeats sideways, and upwards if wanted"""
    rng = np.random.default_rng(seed)
    out = np.zeros(shape)
    for o in range(4):
        n = ndimage.gaussian_filter(rng.normal(size=shape), (along / 2 ** o, across / 2 ** o), mode=("wrap" if tiles_up else "reflect", "wrap"))
        out += n / n.std() * 0.55 ** o
    return out / out.std()


def compose(m, baked, tiles_up, oversample):
    """@return color (linear, whatever the mask), mask, normal, rough, ao: all at the size of the bake, row 0 at the foot"""
    normal, ao = baked["normal"].astype(float), np.clip(baked["ao"].astype(float), 0, 1)
    # Between stalks or broken stones nothing sees all of the sky: that makes the whole material darker, which its colour has in it already
    ao = np.clip(ao / max(0.5, np.percentile(ao, 85)), 0, 1)
    base, mask = np.array(m["baseColor"]["linear"]), np.clip(baked["mask"].astype(float), 0, 1)
    color = baked["own"].astype(float) * base + baked["other"].astype(float)
    rough = baked["rough_own"].astype(float) * m["roughness"] + baked["rough_other"].astype(float)
    normal = normal / np.maximum(np.linalg.norm(normal, axis=2), 1e-6)[..., None]
    z = baked["height"].astype(float)
    wide = ndimage.gaussian_filter(z, 5 * oversample, mode=("wrap" if tiles_up else "reflect", "wrap"))
    relief = max(float(np.percentile(np.abs(z - wide), 90)), 1e-5)
    proud = np.clip((z - wide) / relief, -1.5, 1.5)
    px = oversample
    for i, w in enumerate(m.get("weathering", [])):
        where, kind, amount = w["where"], w["kind"], w["amount"]
        if where in ON_CORNERS: continue
        blots = noise(z.shape, 9 * px, 7 * px, 100 + i, tiles_up)
        if where == "cavity": share = np.clip((1 - ao) * 1.8 + np.clip(-proud, 0, 1) * 0.5, 0, 1)
        elif where == "edge": share = np.clip(proud, 0, 1) * (ao > 0.9)
        elif where == "up": share = np.clip(normal[..., 1] * 2.5 + 0.35 * blots, 0, 1)
        elif where == "down": share = np.clip(-normal[..., 1] * 2.5 + 0.35 * blots, 0, 1)
        elif where == "streaks": share = np.clip(noise(z.shape, 2.2 * px, 26 * px, 200 + i, tiles_up) * 0.5 - 0.1, 0, 1)
        elif where == "patches": share = smooth(blots, 0.3, 1.5)
        else: share = np.full(z.shape, 1.0)
        share = share * amount * (mask if kind in ("limewashWear", "patina", "bleaching") else 1)
        if kind == "wetness":
            color = color * (1 - 0.5 * share[..., None])
        else:
            other = np.array(w["color"]["linear"] if "color" in w else DEFAULT[kind])
            # It keeps some of the grain of what it lies on
            grain = np.clip(color.mean(2) / max(float(color.mean()), 1e-6), 0.5, 1.6) ** 0.4
            color = color * (1 - share[..., None]) + other * (grain * share)[..., None]
            mask = mask * (1 - share)
        rough = rough * (1 - share) + ROUGH[kind] * share
    out = dict(color=np.clip(color, 0, 1), mask=mask, normal=normal, rough=np.clip(rough, 0.04, 1), ao=ao)
    if not m["metallic"]: out["color"] = np.clip(color * own_shade(out, m), 0, 1)
    return out


def own_shade(c, m):
    """A colour measured from a photograph has the shade of joints, grain and hollows in it already, and the relief makes that shade once more. So: how much brighter
    the patch has to be for it to look, on average and under the game's light, as its base colour would on a smooth board"""
    import shade
    from legibility import FACES
    from look import slope_of
    slope = slope_of(m["pattern"]["generator"])
    n0 = shade.norm(FACES["roof" if slope == 60 else "street" if slope == 90 else "wall"])
    k = 4
    h, w = c["mask"].shape[0] // k, min(512, c["mask"].shape[1]) // k
    part = shrink({q: v[:h * k, :w * k] for q, v in c.items()}, h, w, 0.0)
    nn = part["normal"][..., :1] * np.array((1, 0, 0)) + part["normal"][..., 1:2] * np.array((0, n0[2], -n0[1])) + part["normal"][..., 2:3] * n0
    eye = np.broadcast_to(shade.norm((0, 0.72, 0.69)), nn.shape)
    def light(color, normal, hollow): return shade.light(color, normal, part["rough"], 0, np.ones((h, w)), hollow, eye, "day").mean()
    smooth = light(part["color"], np.broadcast_to(n0, nn.shape), np.full((h, w), 0.95))
    return float(np.clip(smooth / light(part["color"], nn, part["ao"]), 1.0, 1.7))


def pack(c, tint, rough_scale=1.0):
    """Both textures, 0 to 1, from linear colours already averaged to a size. tint: what the shader will multiply by where the mask is 1"""
    at = c["mask"][..., None] * tint + 1 - c["mask"][..., None]
    a = np.concatenate([np.clip(np.sqrt(np.maximum(c["color"], 0)) / at, 0, 1), c["mask"][..., None]], 2)
    b = np.stack([c["normal"][..., 0] * 0.5 + 0.5, c["normal"][..., 1] * 0.5 + 0.5, np.clip(c["rough"] / rough_scale, 0, 1), c["ao"]], 2)
    return a, b


def crisp(x, amount):
    """What averaging takes away from edges, given back"""
    return x + amount * (x - ndimage.uniform_filter(x, (3, 3) + (1,) * (x.ndim - 2), mode=("nearest", "wrap") + ("nearest",) * (x.ndim - 2)))


def shrink(c, rows, columns, edges=0.5):
    """Average over blocks. Hollows too small to be seen darken the colour instead; bumps too small to be seen make it rougher (after Toksvig)"""
    h, w = c["mask"].shape
    def mean(x): return x.reshape(rows, h // rows, columns, w // columns, *x.shape[2:]).mean((1, 3))
    normal = mean(c["normal"])
    # Steeper only after averaging, so that it gets no rougher for that
    steep = normal * (RELIEF, RELIEF, 1)
    steep /= np.maximum(np.linalg.norm(steep, axis=2), 1e-6)[..., None]
    length = np.clip(np.linalg.norm(normal, axis=2), 1e-3, 1)
    spread = np.clip((1 - length) / length, 0, 0.35)
    rough = mean(c["rough"] ** 4) ** 0.25
    small = rows < 9
    return dict(color=np.clip(crisp(mean(c["color"]), 0 if small else edges), 0, 1), mask=mean(c["mask"]), normal=steep, rough=np.clip((rough ** 4 + spread) ** 0.25, 0.04, 1), ao=np.clip(crisp(mean(c["ao"]) ** HOLLOW, 0 if small else edges), 0, 1))

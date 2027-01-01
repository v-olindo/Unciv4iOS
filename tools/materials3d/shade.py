"""The shader of PBR buildings once more, in numpy: for previews, and for colours that have to match what the game draws.

The same formulas as MATERIAL_LIGHT in core/.../map3d/MaterialShader.kt. Light is that of Map3DShaders.LIGHT; the game knows one time of day,
'day' here. 'morning' and 'evening' exist in previews only.
"""
import numpy as np


EXPOSURE = 1.3     # of what has a measured colour: then a wall of limestone in the sun is as bright as on photographs, some 210 of 255


def norm(v): return np.asarray(v, float) / np.linalg.norm(v)


TIMES = {  # direction to the sun, its light, sky above, light from the ground, haze at the horizon
    "morning": dict(sun=norm((0.80, 0.34, 0.50)), light=(2.30, 1.65, 1.02), sky=(0.46, 0.56, 0.78), ground=(0.24, 0.22, 0.20), haze=(0.95, 0.74, 0.54)),
    "day": dict(sun=norm((-0.735, 0.640, -0.224)), light=(3.02, 2.48, 1.74), sky=(0.50, 0.66, 0.94), ground=(0.30, 0.27, 0.24), haze=(0.78, 0.82, 0.86)),
    "evening": dict(sun=norm((-0.86, 0.26, 0.44)), light=(2.20, 1.25, 0.60), sky=(0.38, 0.42, 0.66), ground=(0.24, 0.19, 0.17), haze=(1.05, 0.62, 0.36)),
}


def toned(light):
    x = light * 0.56
    c = np.sqrt(np.clip(x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14), 0, 1))
    return np.clip(c + (c - (c @ np.array((0.30, 0.59, 0.11)))[..., None]) * 0.07, 0, 1)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def light(color, n, rough, metal, ao, small, v, time="day", sunlit=1.0, bounce=True):
    """color: linear. n, v: unit vectors, last axis. ao: of the building, small: of the patch. @return light, before the tone curve"""
    t = TIMES[time]
    sun_dir, sun, sky, ground, haze = (np.asarray(t[k], float) for k in ("sun", "light", "sky", "ground", "haze"))
    d = lambda a, b: (a * b).sum(-1)
    metal = np.asarray(metal, float)[..., None] if np.ndim(metal) else metal
    f0 = 0.04 * (1 - metal) + color * metal
    diffuse = color * (1 - metal)
    nl = np.clip(d(n, sun_dir), 0, 1)
    nv = np.clip(np.abs(d(n, v)), 0.05, 1)
    half = sun_dir + v
    half = half / np.linalg.norm(half, axis=-1)[..., None]
    nh, lh = np.clip(d(n, half), 0, 1), np.clip(d(sun_dir, half), 0.1, 1)
    a2 = rough ** 4
    q = nh * nh * (a2 - 1) + 1.0
    shine = np.minimum(a2 / (4 * np.maximum(0.1, lh * lh) * (rough + 0.5) * q * q), 40.0) * (3 - 2 * smoothstep(0.45, 0.75, rough))
    hidden = ao * small
    e = sun * (nl * np.clip(nl + 2 * small * small - 1, 0, 1) * sunlit * (0.7 + 0.3 * ao))[..., None]
    up = n[..., 1:2] * 0.5 + 0.5
    fill = np.clip(d(n, np.array((0.20, 0.30, 0.93))), 0, 1)[..., None]
    around = (ground + (sky - ground) * up + np.array((0.24, 0.22, 0.20)) * fill) * hidden[..., None]
    if bounce:
        flat = np.clip(n[..., 2], 0, 1) * (1 - np.abs(n[..., 1]))
        around = around + np.array((0.62, 0.54, 0.41)) * (flat * ao)[..., None]
    r = 2 * d(n, v)[..., None] * n - v
    y = r[..., 1]
    blur = 0.15 + 0.85 * rough
    mirrored = ground + (sky - ground) * smoothstep(-blur, blur, y)[..., None] + haze * (((1 - np.abs(y)) ** 4) * (1 - rough) * 0.5)[..., None]
    # Karis 2014, "Physically Based Shading on Mobile"
    k = [rough * c + b for c, b in ((-1, 1), (-0.0275, 0.0425), (-0.572, 1.04), (0.022, -0.04))]
    a004 = np.minimum(k[0] * k[0], 2.0 ** (-9.28 * nv)) * k[0] + k[1]
    ab = (-1.04 * a004 + k[2])[..., None], (1.04 * a004 + k[3])[..., None]
    env = f0 * ab[0] + ab[1]
    return EXPOSURE * (diffuse * (1 - env) * (e + around) + f0 * shine[..., None] * e + mirrored * env * hidden[..., None])

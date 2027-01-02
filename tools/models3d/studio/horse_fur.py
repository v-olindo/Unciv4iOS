"""
What keeps a horse from looking like wax: a coat of single hairs. Which way hair lies on every part of a horse, how long it is and what colour, where skin shows, veins, dust and sweat, painted onto the body as
attributes; then hundreds of thousands of hairs for pictures and bakes, and long hair for mane, forelock, tail, feather, whiskers and lashes, grown strand by strand around guides and drawn together into locks.
Strands are Blender's hair curves, a tenth to a quarter of a millimetre thick, in the Principled Hair material. Places are those of the sculpt (horse_rig.py), before it gets the build of its people.
numpy sets many hairs at once where Blender's nodes would set them one by one; every rule for where and how they lie is here to read.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector, noise
from horse_coat import COATS, EYE, _ramp, _wobble

# How hair lies, (place, way it points), for the left side. Between these it turns evenly. Read from photographs of clipped and shining horses and from descriptions of hair streams:
# down the face from the whorl between the eyes, back and down neck and trunk, down all legs; whorls on forehead, breast and flank
LIES = (
    ((0.00, -1.50, 1.640), (0.0, -0.78, -0.62)), ((0.03, -1.58, 1.480), (0.1, -0.70, -0.70)), ((0.06, -1.54, 1.50), (0.2, -0.55, -0.80)), ((0.08, -1.46, 1.58), (0.1, -0.35, -0.90)),
    ((0.05, -1.37, 1.800), (0.25, 0.75, 0.55)), ((0.00, -1.30, 1.840), (0.0, 0.95, 0.20)), ((0.10, -1.34, 1.70), (0.0, 0.55, -0.80)), ((0.10, -1.25, 1.66), (0.0, 0.60, -0.78)),
    ((0.07, -1.24, 1.56), (0.0, 0.50, -0.85)), ((0.02, -1.36, 1.47), (-0.2, 0.90, -0.20)), ((0.07, -1.25, 1.90), (0.1, 0.05, 1.0)),
    ((0.05, -1.10, 1.760), (0.5, 0.45, -0.75)), ((0.05, -0.90, 1.640), (0.5, 0.45, -0.75)), ((0.05, -0.72, 1.52), (0.5, 0.60, -0.60)), ((0.09, -1.08, 1.60), (0.1, 0.55, -0.82)),
    ((0.11, -0.95, 1.45), (0.1, 0.55, -0.82)), ((0.05, -1.08, 1.42), (-0.1, 0.30, -0.95)), ((0.03, -1.00, 1.28), (-0.1, 0.15, -0.98)),
    ((0.20, -0.80, 1.22), (0.0, 0.45, -0.88)), ((0.22, -0.75, 1.02), (0.0, 0.40, -0.90)), ((0.17, -0.90, 0.92), (0.1, 0.20, -0.97)), ((0.05, -0.93, 0.90), (0.0, 0.50, -0.85)),
    ((0.16, -0.70, 0.75), (0.0, 0.10, -1.0)), ((0.12, -0.66, 0.50), (0.0, 0.05, -1.0)), ((0.10, -0.67, 0.30), (0.0, 0.10, -1.0)), ((0.10, -0.70, 0.12), (0.0, -0.20, -1.0)),
    ((0.05, -0.50, 1.50), (0.2, 0.95, -0.15)), ((0.05, -0.20, 1.42), (0.2, 0.97, -0.10)), ((0.06, 0.10, 1.47), (0.2, 0.95, -0.15)), ((0.24, -0.50, 1.25), (0.0, 0.80, -0.60)),
    ((0.28, -0.30, 1.15), (0.0, 0.86, -0.50)), ((0.27, -0.10, 1.10), (0.0, 0.80, -0.60)), ((0.18, -0.35, 0.84), (-0.30, 0.90, -0.30)), ((0.00, -0.30, 0.79), (0.0, 1.0, 0.0)), ((0.05, 0.02, 0.86), (-0.10, 0.95, 0.30)),
    ((0.12, 0.25, 1.46), (0.2, 0.90, -0.40)), ((0.08, 0.40, 1.40), (0.1, 0.85, -0.50)), ((0.22, 0.30, 1.22), (0.0, 0.55, -0.83)), ((0.15, 0.50, 1.18), (0.0, 0.25, -0.97)), ((0.05, 0.50, 1.05), (-0.2, 0.0, -1.0)),
    ((0.24, 0.20, 0.98), (0.0, 0.45, -0.89)), ((0.18, 0.38, 0.85), (0.0, 0.25, -0.97)), ((0.14, 0.33, 0.68), (0.0, 0.30, -0.95)), ((0.11, 0.42, 0.45), (0.0, 0.05, -1.0)), ((0.10, 0.42, 0.25), (0.0, 0.08, -1.0)),
    ((0.10, 0.38, 0.12), (0.0, -0.25, -1.0)), ((0.02, 0.58, 1.28), (0.0, 0.25, -0.97)),
)
# Whorls: where hair turns out from a middle; how far that is seen; how much it winds
WHORLS = (((0.0, -1.428, 1.735), 0.075, 0.5), ((0.075, -0.985, 1.060), 0.042, 0.8), ((0.215, 0.085, 1.075), 0.055, 0.9))
# Veins that stand out under a fine skin, as lines over the surface: along the cheek and the facial crest, the spur vein low on the barrel, inside of forearm and gaskin, along the cannons, over the shoulder
VEINS = (
    ((0.098, -1.395, 1.655), (0.100, -1.415, 1.620), (0.085, -1.445, 1.575), (0.078, -1.425, 1.530), (0.070, -1.380, 1.495)), ((0.088, -1.435, 1.590), (0.072, -1.490, 1.560), (0.060, -1.540, 1.520)),
    ((0.200, -0.560, 0.900), (0.235, -0.450, 0.895), (0.235, -0.330, 0.880), (0.215, -0.200, 0.880), (0.190, -0.080, 0.910)), ((0.235, -0.400, 0.890), (0.240, -0.320, 0.930), (0.245, -0.220, 0.950)),
    ((0.090, -0.700, 0.860), (0.080, -0.720, 0.760), (0.085, -0.715, 0.640), (0.085, -0.690, 0.540)), ((0.190, -0.800, 0.960), (0.185, -0.760, 0.860), (0.165, -0.735, 0.740)),
    ((0.090, 0.200, 0.860), (0.080, 0.280, 0.740), (0.075, 0.340, 0.620), (0.070, 0.390, 0.520)), ((0.205, 0.230, 0.840), (0.170, 0.310, 0.720), (0.145, 0.360, 0.620)),
    ((0.128, -0.660, 0.420), (0.122, -0.655, 0.300), (0.122, -0.650, 0.210)), ((0.128, 0.430, 0.430), (0.122, 0.440, 0.300), (0.125, 0.440, 0.190)),
)


def _points(mesh, what='co'):
    a = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get(what, a)
    return a.reshape(-1, 3)


def _edges(mesh):
    e = np.empty(len(mesh.edges) * 2, np.int32)
    mesh.edges.foreach_get('vertices', e)
    return e.reshape(-1, 2)


def _even(values, edges, rounds):
    """Each point takes on something of its neighbours"""
    count = np.bincount(edges.ravel(), minlength=len(values)).astype(np.float32)[:, None]
    for _ in range(rounds):
        total = np.zeros_like(values)
        for k in range(values.shape[1]):
            total[:, k] = np.bincount(edges[:, 0], values[edges[:, 1], k], len(values)) + np.bincount(edges[:, 1], values[edges[:, 0], k], len(values))
        values = 0.5 * values + 0.5 * total / np.maximum(count, 1)
    return values


def _unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def flow(mesh):
    """Which way hair points at every place of the body, along its surface"""
    p, n = _points(mesh), _points(mesh, 'normal')
    side = np.where(p[:, :1] >= 0, 1.0, -1.0).astype(np.float32)
    q = p * np.concatenate((side, np.ones((len(p), 2), np.float32)), 1)
    total = np.zeros_like(p)
    for at, way in LIES:
        d2 = ((q - np.array(at, np.float32)) ** 2).sum(1)
        total += (1 / (d2 + 0.0015) ** 2)[:, None] * np.array(way, np.float32)
    out = _unit(total)
    for at, far, wind in WHORLS:
        r = q - np.array(at, np.float32)
        d = np.linalg.norm(r, axis=1)
        away = _unit(r - n * side * 0)
        around = np.cross(n * np.concatenate((side, np.ones((len(p), 2), np.float32)), 1), away)
        k = _ramp(far, far * 0.15, d)[:, None].astype(np.float32)
        out = out * (1 - k) + _unit(away + wind * around) * k
    out *= np.concatenate((side, np.ones((len(p), 2), np.float32)), 1)
    out = _unit(out - n * (out * n).sum(1, keepdims=True))
    out = _even(out, _edges(mesh), 14)
    return _unit(out - n * (out * n).sum(1, keepdims=True))


def _clouds(p, size, seed, octaves=3):
    """Soft noise, -1 to 1"""
    k = 1.0 / size
    return np.array([noise.fractal(Vector((x * k + seed * 7.1, y * k - seed * 3.3, z * k + seed)), 0.9, 2.1, octaves) for x, y, z in p.tolist()], np.float32)


def _near_lines(p, lines):
    """How far each place is from the nearest line"""
    best = np.full(len(p), 9.0, np.float32)
    q = np.abs(p) * (1, -1, 1) if False else np.concatenate((np.abs(p[:, :1]), p[:, 1:]), 1)
    for line in lines:
        # finer than it is written, and never quite straight
        pts = np.array(line, np.float32)
        t = np.linspace(0, len(pts) - 1, 24)
        i = np.minimum(t.astype(int), len(pts) - 2)
        fine = pts[i] + (pts[i + 1] - pts[i]) * (t - i)[:, None]
        fine += 0.006 * np.stack((np.zeros(24), np.sin(t * 5.1 + len(line)), np.sin(t * 3.7 + 1)), 1)
        for a, b in zip(fine, fine[1:]):
            s = np.clip(((q - a) @ (b - a)) / max(1e-9, ((b - a) ** 2).sum()), 0, 1)
            best = np.minimum(best, np.linalg.norm(q - a - s[:, None] * (b - a), axis=1))
    return best


def paint(body, coat_name, white=(0, 0, 0, 0), blaze=0.0, seed=1, rough=0.35, winter=0.0):
    """
    Attributes of the bare body at rest, after horse_coat.paint has set the masks of points and markings: `hue` (colour of hair), `bare` (how much skin shows), `skin` (its colour), `far` (length of
    hair, metres), `lies` (way it points). Veins are raised. [rough]: 0 a groomed parade horse, 1 one that lives outside; [winter]: 0 summer coat, 1 the long hair of the steppe
    """
    coat, mesh = COATS[coat_name], body.data
    p, n = _points(mesh).copy(), _points(mesh, 'normal')
    x, y, z = p.T
    def read(name):
        a = np.empty(len(p) * 4, np.float32)
        mesh.color_attributes[name].data.foreach_get('color', a)
        return a.reshape(-1, 4).T
    points, horn, socks, marks = read('masks')
    top, belly, spots, _ = read('shades')
    large, medium = _clouds(p, 0.45, seed, 2), _clouds(p, 0.085, seed + 3, 3)
    fine = _clouds(p, 0.018, seed + 9, 2)
    c = lambda name: np.array(coat[name], np.float32)[None, :]
    k = lambda a: np.clip(a, 0, 1)[:, None].astype(np.float32)
    def mix(a, b, t): return a * (1 - t) + b * t
    hue = np.repeat(c('body'), len(p), 0)
    hue = mix(hue, c('top'), k(top * 0.85 + 0.20 * large))
    hue = mix(hue, c('belly'), k(belly * 0.85 + 0.25 * medium * belly))
    if coat.get('dapples'):
        # a net of darker hair around pale spots, as veins under the skin lay it out
        bent = p + 0.016 * np.stack([_clouds(p, 0.06, seed + 51 + i, 2) for i in range(3)], 1)  # no two alike, and none with an edge: they run into each other
        cells = np.array([noise.voronoi(Vector((a * 15 + seed, b * 15, d * 15)))[0][:2] for a, b, d in bent.tolist()], np.float32)
        net = _ramp(0.62, 0.0, cells[:, 1] - cells[:, 0]) ** 1.25 * np.clip(0.80 + 0.75 * _clouds(p, 0.11, seed + 55, 2), 0.15, 1.15)
        hue = mix(hue, np.array(coat['dapples'], np.float32)[None, :], k(net * spots * (0.62 + 0.45 * large)))
    elif coat_name in ('bay', 'chestnut', 'dark bay', 'palomino'):  # a well-fed horse shows faint ones too
        cells = np.array([noise.voronoi(Vector((a * 17 + seed, b * 17, d * 17)))[0][:2] for a, b, d in p.tolist()], np.float32)
        net = _ramp(0.34, 0.06, cells[:, 1] - cells[:, 0])
        hue *= 1 - 0.20 * k(net * spots * (0.5 + large))
    if coat_name in ('bay', 'chestnut', 'dark bay', 'palomino', 'dun'):
        # No such coat is of one colour: smoky over shoulder, flank and the lower barrel, golden on buttock, ribs and the sides of the neck, one running into the other
        drift = _clouds(p, 0.28, seed + 13, 3)
        about = lambda at, far: np.exp(-(((p[:, 1:] - np.array(at)) / np.array(far)) ** 2).sum(1))
        smoke = 0.85 * about((-0.70, 1.12), (0.24, 0.22)) + 0.95 * about((0.13, 0.98), (0.15, 0.17)) + 0.55 * about((-0.25, 0.92), (0.45, 0.11)) + 0.45 * about((-0.30, 1.42), (0.35, 0.10))
        gold = 0.95 * about((0.46, 1.08), (0.15, 0.22)) + 0.60 * about((-0.22, 1.18), (0.26, 0.13)) + 0.55 * about((-0.98, 1.50), (0.16, 0.16))
        hue = mix(hue, hue * np.array((0.40, 0.37, 0.44), np.float32), k(smoke * (0.62 + 0.55 * drift)))
        hue = mix(hue, hue * np.array((1.28, 1.30, 1.28), np.float32), k(gold * (0.70 + 0.5 * drift)))
    # Sun bleaches the back and the ends of the hair, and no two patches are alike
    hue *= (1 + 0.10 * large + 0.13 * medium + 0.07 * fine)[:, None]
    hue = mix(hue, hue * np.array((1.25, 1.12, 0.95), np.float32), k(0.5 * rough * (0.5 + large)))
    dark = np.array(coat['points'] or [v * 0.60 for v in coat['body']], np.float32)[None, :]
    # Black of legs climbs up along the tendons and into the hair above in tongues
    climb = points + 0.16 * medium * (points > 0.02) * (points < 0.98)
    hue = mix(hue, dark * (1 + 0.25 * medium)[:, None], k(climb) * (1.0 if coat['points'] else 0.45))
    hue = mix(hue, np.array(coat['hair'], np.float32)[None, :], k(_ramp(0.455, 0.500, y + 0.012 * medium) * (np.abs(x) < 0.07) * (z > 1.05) * _ramp(0.060, 0.045, np.abs(x))))  # the dock is as the tail
    hue = mix(hue, np.array((0.030, 0.020, 0.015), np.float32)[None, :], k(marks))
    hue = mix(hue, np.array((0.68, 0.645, 0.585), np.float32)[None, :] * (1 - 0.10 * k(medium)), k(socks))
    if coat_name in ('white', 'grey', 'old grey'):
        # A pale horse is never clean: yellow where it lay, on quarters, belly and elbows, smoke-grey over knees, hocks and the hollows of the quarters, and small rusty flecks on neck and shoulder
        near = lambda at, far: np.exp(-(((p[:, 1:] - np.array(at)) / np.array(far)) ** 2).sum(1))
        lay = 0.9 * near((0.40, 1.02), (0.20, 0.20)) + 0.75 * near((-0.25, 0.90), (0.40, 0.11)) + 0.5 * near((-0.62, 1.00), (0.14, 0.14)) + 0.35
        stain = _ramp(0.25, 0.95, lay + 0.75 * _clouds(p, 0.19, seed + 41, 4))
        hue = mix(hue, hue * np.array((0.95, 0.77, 0.50), np.float32), k((0.25 + 0.55 * rough) * stain))
        worn = coat.get('worn', 0.0)
        smoke = 0.9 * near((-0.70, 0.52), (0.10, 0.10)) + 0.9 * near((0.41, 0.53), (0.11, 0.12)) + 0.5 * near((0.30, 1.22), (0.16, 0.13)) + 0.4 * near((-0.66, 1.25), (0.16, 0.16))
        hue = mix(hue, np.array((0.185, 0.172, 0.165), np.float32)[None, :], k(smoke * (0.55 + 0.45 * medium + 0.25 * fine)))
        if worn:  # hocks, gaskins and knees still dark in a marbled way, cannons pale again, marbling over the quarters
            marble = _ramp(-0.25, 0.45, _clouds(p, 0.055, seed + 51, 4) + 0.6 * _clouds(p, 0.16, seed + 53, 2))
            dark_ = 1.15 * near((-0.70, 0.56), (0.09, 0.13)) + 1.2 * near((0.40, 0.58), (0.12, 0.17)) + 0.60 * near((0.34, 0.92), (0.16, 0.20)) + 0.35 * near((0.28, 1.20), (0.22, 0.18)) + 0.30 * near((-0.68, 1.15), (0.20, 0.25)) + 0.85 * near((-1.56, 1.42), (0.13, 0.12)) + 0.75 * near((-0.72, 0.28), (0.07, 0.13)) + 0.65 * near((0.43, 0.30), (0.08, 0.13))
            hue = mix(hue, np.array((0.125, 0.112, 0.103), np.float32)[None, :], k(worn * dark_ * (0.25 + 0.75 * marble)))
            hue = mix(hue, np.array((0.480, 0.360, 0.190), np.float32)[None, :], k(worn * 0.55 * _ramp(0.20, 0.60, _clouds(p, 0.085, seed + 57, 3)) * (0.35 + near((0.10, 1.10), (0.55, 0.28)))))
        flecks = _ramp(0.62, 0.72, _clouds(p, 0.009, seed + 47, 1)) * (0.35 + 0.65 * near((-0.85, 1.35), (0.35, 0.35)))
        hue = mix(hue, np.array((0.235, 0.120, 0.070), np.float32)[None, :], k(0.55 * flecks))
    # Grey and roan hairs, scars from straps and bites: single ones and small scratches of white
    scratch = _ramp(0.90, 0.97, np.abs(np.sin(p[:, 1] * 31 + 5 * large)) * (0.5 + 0.5 * fine) + 0.35 * (_clouds(p, 0.03, seed + 20, 1) > 0.55))
    hue = mix(hue, hue * 1.6 + 0.03, k(0.35 * rough * scratch * (z > 0.9)))

    # Skin: bare around nostrils and lips, thin around the eyes, in the ears and groin; dark under dark hair, pink under white
    nose = np.linalg.norm(p - (0, -1.602, 1.400), axis=1)
    eye = np.linalg.norm(np.concatenate((np.abs(p[:, :1]), p[:, 1:]), 1) - np.array(EYE), axis=1)
    in_ear = (z > 1.845) & (y > -1.34) & (y < -1.18) & (n[:, 1] < -0.25) & (n[:, 0] * x > -0.02)
    groin = _ramp(0.16, 0.06, np.linalg.norm(p - (0, 0.17, 0.92), axis=1)) + _ramp(0.07, 0.03, np.abs(x)) * (y > 0.44) * (z < 1.34) * (z > 0.95) * (n[:, 1] > 0)
    bare = np.maximum.reduce([0.92 * _ramp(0.125, 0.060, nose + 0.012 * medium), 0.80 * _ramp(0.0345, 0.0290, eye + 0.002 * medium), 0.35 * in_ear, 0.75 * np.clip(groin, 0, 1), horn])
    chestnut = np.zeros(len(p), np.float32)  # the horny patches inside of forearm and hock
    for at, size in (((0.066, -0.690, 0.590), 0.022), ((0.062, 0.410, 0.455), 0.015)):
        d = np.linalg.norm((np.concatenate((np.abs(p[:, :1]), p[:, 1:]), 1) - np.array(at)) * (1, 1.5, 0.75), axis=1)
        chestnut = np.maximum(chestnut, _ramp(size, size * 0.6, d + 0.004 * medium))
    bare = np.maximum(bare, chestnut)
    under = np.array((0.055, 0.045, 0.043), np.float32)[None, :] * (1 + 0.35 * medium)[:, None]
    under = mix(under, np.array((0.43, 0.235, 0.195), np.float32)[None, :] * (1 + 0.15 * medium)[:, None], k(socks * (horn < 0.5)))
    under = mix(under, np.array((0.16, 0.085, 0.072), np.float32)[None, :], k(_ramp(0.050, 0.030, np.linalg.norm(np.abs(p) * (1, -1, 1) - (0.045, 1.592, 1.437), axis=1)) * 0.5))  # flesh in the nostrils
    under = mix(under, np.array((0.105, 0.085, 0.065), np.float32)[None, :] * (1 + 0.4 * fine)[:, None], k(chestnut))
    under = mix(under, np.array((0.010, 0.007, 0.006), np.float32)[None, :], k(_ramp(0.045, 0.033, eye)))  # lids
    # Horn: rings of growth, paler downwards, cracked and dusty at the edge
    rings = np.sin(z * 620 + 2.5 * medium + y * 60) * _ramp(-0.3, 0.6, large + medium)
    # and streaks that run down the wall: smoke and amber under white feet, hardly to be seen in dark ones
    hx, hy = x - np.sign(x) * 0.102, y - np.where(y < -0.1, -0.710, 0.372)
    way = np.arctan2(hx, -hy)
    line = np.stack((np.cos(way) * 0.055 + 0.2 * (y > -0.1), np.sin(way) * 0.055 + 0.2 * (x > 0), 0.03 * z), 1).astype(np.float32)
    streaks, threads = _clouds(line, 0.016, seed + 61, 3), _clouds(line, 0.0035, seed + 63, 2)
    horns = np.array((0.060, 0.048, 0.038), np.float32)[None, :] * (1 + 0.10 * rings + 0.30 * medium + 0.45 * streaks + 0.30 * threads + 1.6 * _ramp(0.035, 0.0, z))[:, None]
    pale = mix(np.array((0.270, 0.170, 0.078), np.float32)[None, :], np.array((0.060, 0.036, 0.027), np.float32)[None, :], k(0.92 * _ramp(-0.06, 0.14, streaks + 0.35 * threads))) * (1 + 0.06 * rings + 0.14 * medium + 0.22 * threads)[:, None]
    pale = mix(pale, np.array((0.420, 0.330, 0.215), np.float32)[None, :], k(0.6 * _ramp(0.020, 0.002, np.abs(z - 0.066 + 0.40 * hy))))  # the periople, a pale rim under the hair
    under = mix(under, mix(horns, pale, k(_even(socks[:, None], _edges(mesh), 40)[:, 0] * 3)), k(horn))

    # Dust of the road on legs and belly, dried mud above the hooves, grass on the knees
    low = _ramp(0.62, 0.02, z) * (0.55 + 0.55 * medium + 0.25 * fine) + 0.35 * _ramp(-0.5, -0.95, n[:, 2]) * _ramp(1.0, 0.8, z) * (0.5 + medium)
    dust = np.clip(rough * low * 1.5, 0, 0.72)
    splash = _ramp(0.42, 0.60, _clouds(p, 0.030, seed + 31, 2) + 0.35 * _ramp(0.35, 0.05, z)) * _ramp(0.55, 0.15, z)
    dust = np.maximum(dust, np.clip(rough * 1.3 * splash, 0, 0.85))
    earth = np.array((0.215, 0.160, 0.105), np.float32)[None, :]
    hue, under = mix(hue, earth * (1 + 0.15 * medium)[:, None], k(dust)), mix(under, earth, k(dust * 0.9))

    # Length. Legs and face are short, chin, belly and the back of the fetlocks long; in winter all of it
    far = np.full(len(p), 0.0070, np.float32)
    far = far * (1 - 0.35 * _ramp(0.85, 0.45, z)) * (1 - 0.50 * _ramp(-1.28, -1.42, y))
    far += 0.005 * belly
    back = np.where(y < -0.1, _ramp(-0.640, -0.620, y), _ramp(0.455, 0.475, y)) * _ramp(0.085, 0.115, z) * _ramp(0.215, 0.175, z)
    far += 0.030 * back + 0.015 * _ramp(0.03, 0.0, np.abs(z - 0.080 + 0.40 * (y - np.where(y < -0.1, -0.710, 0.372)))) * (z < 0.2)   # feather, and the fringe over the coronet
    far += 0.020 * in_ear + 0.014 * _ramp(0.10, 0.05, np.linalg.norm(p - (0, -1.49, 1.385), axis=1))
    far *= (1 + 0.20 * medium) * (1 + 1.6 * winter * _ramp(0.3, 0.7, z) * _ramp(-1.55, -1.35, y))
    far = np.where(horn > 0.5, 0, np.clip(far, 0.0015, 0.07))

    # Veins are raised, and the skin is loose where a limb bends
    d = _near_lines(p, VEINS)
    lift = 0.0024 * np.exp(-(d / 0.0052) ** 2) * (1 - 0.5 * winter)
    fold = np.sin((z + 0.35 * np.abs(x)) * 210 + 3 * large) * (_ramp(0.10, 0.03, np.linalg.norm(np.concatenate((np.abs(p[:, :1]), p[:, 1:]), 1) - (0.135, -0.620, 0.900), axis=1)) + _ramp(0.10, 0.03, np.linalg.norm(np.concatenate((np.abs(p[:, :1]), p[:, 1:]), 1) - (0.17, 0.06, 1.0), axis=1)))
    lift += 0.0013 * fold + 0.0007 * _ramp(0.07, 0.040, eye) * _ramp(0.027, 0.033, eye) * np.sin(eye * 800 + 2 * medium) * (z > EYE.z)
    lies = flow(mesh)
    p += n * lift[:, None]
    mesh.vertices.foreach_set('co', p.ravel())
    mesh.update()
    def write(name, kind, field, values):
        a = mesh.attributes.get(name)
        if a: mesh.attributes.remove(a)
        mesh.attributes.new(name, kind, 'POINT').data.foreach_set(field, values.astype(np.float32).ravel())
    write('hue', 'FLOAT_VECTOR', 'vector', np.clip(hue, 0.002, 0.9))
    write('skin', 'FLOAT_VECTOR', 'vector', np.clip(under, 0.002, 0.9))
    write('lies', 'FLOAT_VECTOR', 'vector', lies)
    write('far', 'FLOAT', 'value', far)
    write('bare', 'FLOAT', 'value', bare)


# --- Strands

def hair_look(name, rough=0.28, radial=0.35, coat=0.0, change=0.12, ior=1.55):
    """Principled Hair in the colour each strand brings; light runs along it"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    for node in [q for q in tree.nodes if q.type == 'BSDF_PRINCIPLED']: tree.nodes.remove(node)
    shader = tree.nodes.new('ShaderNodeBsdfHairPrincipled')
    shader.parametrization = 'COLOR'
    for key, value in (('Roughness', rough), ('Radial Roughness', radial), ('Coat', coat), ('Random Roughness', 0.35), ('Random Color', change), ('IOR', ior)):
        if key in shader.inputs: shader.inputs[key].default_value = value
    a = tree.nodes.new('ShaderNodeAttribute')
    a.attribute_name = 'tint'
    tree.links.new(a.outputs['Color'], shader.inputs['Color'])
    out = next(q for q in tree.nodes if q.type == 'OUTPUT_MATERIAL')
    tree.links.new(shader.outputs[0], out.inputs['Surface'])
    return m


def strands(name, points, radius, tint, look):
    """Hair curves of (hairs, points of each, 3); [radius]: (hairs, points), [tint]: colour of each hair or of each of its points"""
    count, steps, _ = points.shape
    data = bpy.data.hair_curves.new(name)
    data.add_curves([steps] * count)
    data.points.foreach_set('position', points.astype(np.float32).ravel())
    data.points.foreach_set('radius', np.broadcast_to(radius, (count, steps)).astype(np.float32).ravel())
    per_point = tint.ndim == 3
    data.attributes.new('tint', 'FLOAT_COLOR', 'POINT' if per_point else 'CURVE').data.foreach_set('color', np.concatenate((tint, np.ones((*tint.shape[:-1], 1))), -1).astype(np.float32).ravel())
    data.materials.append(look)
    o = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(o)
    return o


def _triangles(mesh):
    mesh.calc_loop_triangles()
    t = np.empty(len(mesh.loop_triangles) * 3, np.int32)
    mesh.loop_triangles.foreach_get('vertices', t)
    return t.reshape(-1, 3)


def _read(mesh, name, width):
    a = np.empty(len(mesh.vertices) * width, np.float32)
    mesh.attributes[name].data.foreach_get('vector' if width == 3 else 'value', a)
    return a.reshape(-1, width) if width > 1 else a


def _ruffled(p, often, seed, waves=14):
    """Soft chance for a million places at once, about -1 to 1: waves of many ways and lengths, so that no pattern comes back. [often]: to the metre"""
    rnd = np.random.default_rng(seed)
    out = np.zeros(len(p), np.float32)
    for _ in range(waves):
        way = rnd.normal(0, 1, 3)
        way *= 2 * math.pi * often * rnd.uniform(0.45, 1.6) / np.linalg.norm(way)
        out += np.sin(p @ way.astype(np.float32) + rnd.uniform(0, 2 * math.pi) + 0.35 * out)
    return out / math.sqrt(waves) * 0.9


CURL = 1.0  # how crisp a coat is: 1 the sleek one of a horse, 4 the wool of a camel


def _grown(body, count, seed=1, avoid=None, near=None):
    """
    The short hair, from the body as it is now, posed or not. [avoid]: BVH of what lies on the coat: no hair beneath, and flattened hair beside it. [near]: (place, metres) only around there, all [count] of them
    (points (hairs, steps, 3), ways out of the skin, colours)
    """
    rnd = np.random.default_rng(seed)
    shown = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    p, n, tri = _points(shown), _points(shown, 'normal'), _triangles(shown)
    lies, hue, far, bare = (_read(shown, a, w) for a, w in (('lies', 3), ('hue', 3), ('far', 1), ('bare', 1)))
    rest = _read(shown, 'at rest', 3)
    a, b, c = (p[tri[:, k]] for k in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    # The way hair lies was painted at rest: it turns with the skin
    def frame(q):
        e, f = q[tri[:, 1]] - q[tri[:, 0]], q[tri[:, 2]] - q[tri[:, 0]]
        u = _unit(e)
        w = _unit(np.cross(e, f))
        return np.stack((u, np.cross(w, u), w), 2)
    now, then = frame(p), frame(rest)
    weight = area * (1 - bare[tri].mean(1)) ** 1.5 * (far[tri].mean(1) > 0.0012)
    if near: weight = weight * (np.linalg.norm((a + b + c) / 3 - np.array(near[0]), axis=1) < near[1])
    pick = rnd.choice(len(tri), count, p=weight / weight.sum())
    u, v = rnd.random(count), rnd.random(count)
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    w = np.stack((1 - u - v, u, v), 1).astype(np.float32)[:, :, None]
    corner = tri[pick]
    def at(values): return (values[corner] * (w if values.ndim > 1 else w[:, :, 0])).sum(1)
    root, up = at(p), _unit(at(n))
    way = np.einsum('nij,nj->ni', now[pick], np.einsum('nji,nj->ni', then[pick], at(lies)))
    way = _unit(way - up * (way * up).sum(1, keepdims=True))
    long, tint = at(far), at(hue)
    # Hair is not combed by a machine: it lies in small locks that lean a little this way and that, and single hairs stray from theirs
    place = at(rest)
    side = np.cross(up, way)
    lock = 0.022 * _ruffled(place, 62, seed) + 0.045 * _ruffled(place, 17, seed + 5)
    stray = rnd.normal(0, 0.060, count) + lock  # close and sleek, or each tip would catch the light for itself and the coat look frosted
    way = _unit(way + side * (stray * CURL)[:, None])
    lift = np.clip(0.105 * CURL ** 0.8 + (rnd.normal(0, 0.022, count) + 0.008 * _ruffled(place, 45, seed + 9)) * CURL, 0.04, 0.7)
    long = long * rnd.uniform(0.65, 1.20, count)
    if avoid:
        keep = np.ones(count, bool)
        close = np.array([avoid.find_nearest(Vector(q), 0.030)[0] is not None for q in p.tolist()])
        for i in np.nonzero(close[corner].any(1))[0].tolist():
            q, n_ = Vector(root[i]), Vector(up[i])
            hit, _, _, d = avoid.find_nearest(q, 0.020)
            if hit is None: continue
            above = (hit - q).dot(n_)
            if d < 0.014 and (d < 0.0015 or abs(above) > 0.75 * d): keep[i] = False
            else:
                lift[i] *= d / 0.020
                long[i] *= 0.6 + 0.4 * d / 0.020
        root, up, way, long, tint, lift = (q[keep] for q in (root, up, way, long, tint, lift))
        count = len(root)
    steps = 4
    t = np.linspace(0, 1, steps)[None, :, None]
    points = root[:, None] + up[:, None] * (0.00045 * np.minimum(1, 4 * t) - 0.00015) + (way[:, None] * t + up[:, None] * (lift[:, None, None] * (t - 0.50 * t ** 2))) * long[:, None, None]  # all of it above the skin, or only tips would look out and glitter
    return points.astype(np.float32), up, _unit(np.cross(up, way)), tint


DEEPER = (1.0, 1.22, 1.10)


def coat(body, count=900000, seed=1, avoid=None, near=None, name='fur'):
    """As hair curves, for pictures. See _grown"""
    points, _, _, tint = _grown(body, count, seed, avoid, near)
    rnd = np.random.default_rng(seed + 1)
    count = len(points)
    radius = np.array((0.00016, 0.00015, 0.00011, 0.00003)) * rnd.uniform(0.8, 1.25, count)[:, None]
    tint = tint * rnd.normal(1.0, 0.045, count)[:, None]
    # Light that goes through many hairs comes out paler than each of them: measured against a photograph of a bay, each has to be deeper in colour than the coat is to look
    red = tint.max(1, keepdims=True)
    tint = red * (tint / np.maximum(red, 1e-4)) ** np.array(DEEPER, np.float32)
    grey = rnd.random(count) < 0.0004
    tint[grey] = tint[grey] * 0.5 + 0.10
    return strands(name, points, radius, np.clip(tint, 0.002, 0.9), hair_look('short hair', 0.42, 0.52, 0.06, 0.03, 1.42))


def bands(points, side, wide, tint, look, name, turn=0.35, seed=1):
    """Strands or locks as flat bands, turned a little each, to be baked for the phone. [side], [wide]: of each or of each of its points; they face away from the skin if it is
    (way × out of the skin)"""
    rnd = np.random.default_rng(seed)
    n, steps, _ = points.shape
    along = _unit(np.gradient(points, axis=1))
    side = np.broadcast_to(side if side.ndim == 3 else side[:, None], points.shape)
    side = _unit(side - along * (side * along).sum(2, keepdims=True))
    face = np.cross(side, along)
    a = rnd.normal(0, turn, (n, 1, 1))
    side = side * np.cos(a) + face * np.sin(a)
    w = np.broadcast_to(wide, (n, steps))[:, :, None] * 0.5
    both = np.stack((points - side * w, points + side * w), 2).reshape(-1, 3)
    i = (np.arange(n)[:, None] * steps + np.arange(steps - 1)[None]).ravel() * 2
    faces = np.stack((i, i + 1, i + 3, i + 2), 1).astype(np.int32)
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(both))
    mesh.vertices.foreach_set('co', both.astype(np.float32).ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set('vertex_index', faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set('loop_start', np.arange(len(faces), dtype=np.int32) * 4)
    mesh.update(calc_edges=True)
    colour = np.broadcast_to(tint if tint.ndim == 3 else tint[:, None], points.shape)
    mesh.attributes.new('tint', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate((np.repeat(colour.reshape(-1, 3), 2, 0), np.ones((len(both), 1))), 1).clip(0.002, 1).astype(np.float32).ravel())
    mesh.materials.append(look)
    mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    return o


def band_look():
    """Colours of the bands, and nothing else: only colour, shape and hollows are baked"""
    m = bpy.data.materials.get('hair to bake')
    if m: return m
    import materials as M
    m, tree, shader = M._new('hair to bake', 0.6)
    a = tree.nodes.new('ShaderNodeAttribute')
    a.attribute_name = 'tint'
    tree.links.new(a.outputs['Color'], shader.inputs['Base Color'])
    # A coat shines where it lies close over muscle, and is dull where it is rough or dusty
    place = M._place(tree)
    M._rough(tree, shader, 0.66, (M._grey(tree, M._noise(tree, place, 5, 4), 0.48, 0.64), 0.50), (M._grey(tree, M._noise(tree, place, 26, 5, 0.7), 0.52, 0.68), 0.80))
    return m


def locks(body, count=150000, seed=1, avoid=None, wide=0.0042, long=1.7):
    """The coat as the phone can show it: a hair is far smaller than a dot of its picture, a lock of them is not"""
    points, up, side, tint = _grown(body, count, seed, avoid)
    rnd = np.random.default_rng(seed + 2)
    grown = (points - points[:, :1]) * long
    grown = grown - up[:, None] * (grown * up[:, None]).sum(2, keepdims=True) * 0.55  # flatter than they grow, or there would be shade between all of them, which looks like dirt from where the phone sees it
    points = points[:, :1] + up[:, None] * 0.0006 + grown
    tint = tint * (1 + 0.06 * rnd.normal(0, 1, len(points)))[:, None]
    return bands(points, -side, wide * np.array((0.8, 1.0, 0.8, 0.15))[None] * rnd.uniform(0.7, 1.3, (len(points), 1)), tint, band_look(), 'coat to bake', turn=0.16)


def worn(body, tree, near=0.030, rough=0.4):
    """Sweat and wear around the tack, [tree]: the coat is dark, wet and flat under its edges, rubbed short and paler where it chafes"""
    mesh = body.data
    p = _points(mesh)
    far, hue = _read(mesh, 'far', 1).copy(), _read(mesh, 'hue', 3).copy()
    d = np.full(len(p), 9.0, np.float32)
    for i, q in enumerate(p.tolist()):
        hit = tree.find_nearest(Vector(q), near * 2.2)
        if hit[0] is not None: d[i] = hit[3]
    uneven = _clouds(_read(mesh, 'at rest', 3), 0.05, 11, 3)
    wet = _ramp(near * 1.5, near * 0.35, d + 0.014 * uneven)[:, None]
    hue = hue * (1 - wet * (0.48 + 0.25 * rough)) + np.array((0.30, 0.27, 0.23)) * 0.10 * _ramp(0.55, 0.95, uneven)[:, None] * wet  # salt, where it dried
    mesh.attributes['hue'].data.foreach_set('vector', np.clip(hue, 0.002, 0.9).astype(np.float32).ravel())
    mesh.attributes['far'].data.foreach_set('value', (far * (1 - 0.35 * wet[:, 0])).astype(np.float32))


def under_look():
    """Skin and horn beneath the hair: what is bare shows its skin, moist at lips and nostrils; the rest is as dark as the gaps between hairs are"""
    m = bpy.data.materials.get('under the coat')
    if m: return m
    import materials as M
    m, tree, shader = M._new('under the coat', 0.5)
    def read(name, fac=False):
        a = tree.nodes.new('ShaderNodeAttribute')
        a.attribute_name = name
        return a.outputs['Fac' if fac else 'Color']
    between = M._mixed(tree, read('hue'), (0.62, 0.58, 0.56))
    between.node.name = 'between hairs'
    n = tree.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    for a, b in ((read('bare', True), n.inputs[0]), (between, n.inputs[6]), (read('skin'), n.inputs[7])): tree.links.new(a, b)
    tree.links.new(n.outputs[2], shader.inputs['Base Color'])
    place = tree.nodes.new('ShaderNodeAttribute')
    place.attribute_name = 'at rest'
    pores = M._node(tree, 'ShaderNodeTexVoronoi', Scale=420.0, feature='SMOOTH_F1')
    tree.links.new(place.outputs['Vector'], pores.inputs['Vector'])
    M._bump(tree, shader, pores.outputs[0], 0.0010, 0.5)
    M._bump(tree, shader, M._noise(tree, place.outputs['Vector'], 90, 4), 0.0012, 0.5)
    rough = tree.nodes.new('ShaderNodeMix')
    rough.data_type = 'RGBA'
    tree.links.new(read('bare', True), rough.inputs[0])
    rough.inputs[6].default_value = (0.95, 0.95, 0.95, 1)
    rough.name = 'gloss between hairs'
    tree.links.new(M._ramp(tree, M._noise(tree, place.outputs['Vector'], 24, 5), (0.35, (0.34,) * 3), (0.65, (0.62,) * 3)), rough.inputs[7])
    tree.links.new(rough.outputs[2], shader.inputs['Roughness'])
    tree.links.new(M._ramp(tree, read('bare', True), (0.1, (0.05,) * 3), (0.8, (0.5,) * 3)), shader.inputs['Specular IOR Level'])
    shader.inputs['Subsurface Weight'].default_value, shader.inputs['Subsurface Scale'].default_value = 0.10, 0.004
    return m

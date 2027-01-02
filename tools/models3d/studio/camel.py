"""
The dromedary: from "Arabian Camel (Medium)" by KhalifaHawill (CC BY 4.0, see fetch_animals.py), made slimmer after photographs, with eyes, the pads it kneels on, cloven toes, short curly wool that is long on hump, crown,
throat and shoulders, and a tasselled tail. It paces: both legs of one side move together.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
import beast
import craft
import horse_fur as fur
import horse_gaits
import horse_hair
import materials as M
from beast import about, put, ramp

# Read off the sculpt from the side and from ahead, in metres, with the top of the head at 2.25 m; those of legs for the left side
SPINE = {
    'body': (None, (0, 0.42, 1.48), (0, -0.20, 1.46)),
    'croup': ('body', (0, 0.48, 1.52), (0, 1.10, 1.50)),
    'neck': ('body', (0, -0.34, 1.46), (0, -0.70, 1.52)),
    'neck2': ('neck', (0, -0.70, 1.52), (0, -0.925, 2.02)),
    'poll': ('neck2', (0, -0.925, 2.02), (0, -1.36, 2.05)),
    'ears': ('poll', (0, -0.905, 2.17), (0, -0.905, 2.28)),
    'tail': ('croup', (0, 1.325, 1.48), (0, 1.365, 1.28)),
    'tail2': ('tail', (0, 1.365, 1.28), (0, 1.385, 1.06)),
}
LEGS = {
    'foreBlade': ('body', (0.09, -0.06, 1.70), (0.175, -0.29, 1.36)),
    'foreLeg': ('foreBlade', (0.175, -0.29, 1.36), (0.175, -0.125, 1.055)),
    'foreArm': ('foreLeg', (0.175, -0.125, 1.055), (0.180, -0.050, 0.665)),
    'foreShin': ('foreArm', (0.180, -0.050, 0.665), (0.185, -0.055, 0.205)),
    'foreFoot': ('foreShin', (0.185, -0.055, 0.205), (0.195, -0.085, 0.105)),
    'foreHoof': ('foreFoot', (0.195, -0.085, 0.105), (0.205, -0.190, 0.030)),
    'hindLeg': ('croup', (0.125, 1.140, 1.420), (0.190, 1.075, 1.030)),
    'hindGaskin': ('hindLeg', (0.190, 1.075, 1.030), (0.175, 1.235, 0.640)),
    'hindShin': ('hindGaskin', (0.175, 1.235, 0.640), (0.185, 1.140, 0.190)),
    'hindFoot': ('hindShin', (0.185, 1.140, 0.190), (0.190, 1.095, 0.095)),
    'hindHoof': ('hindFoot', (0.190, 1.095, 0.095), (0.200, 0.985, 0.028)),
}
EYE = (0.1310, -1.070, 2.129)
NOSTRIL = (0.030, -1.378, 2.070), (0.064, -1.350, 2.106)
# What a sculptor would cut and raise after photographs: (line of (y, z), how wide, how high). Blade and its spine, triceps, ribs, folds of flank and belly, hip, the long muscles of the thigh, tendons, windpipe and vertebrae
STROKES = (
    (((-0.05, 1.66), (-0.015, 1.40), (-0.03, 1.16)), 0.030, -0.015), (((-0.12, 1.74), (-0.20, 1.56), (-0.29, 1.38)), 0.022, 0.009), (((-0.19, 1.42), (-0.12, 1.26), (-0.10, 1.12)), 0.060, 0.013), (((-0.36, 1.42), (-0.25, 1.27), (-0.19, 1.14)), 0.020, -0.008),
    *((((0.06 + 0.105 * i, 1.70 - 0.01 * i), (0.13 + 0.110 * i, 1.45), (0.11 + 0.105 * i, 1.19 + 0.012 * i * i)), 0.022, 0.0032 - 0.0003 * i) for i in range(7)),
    (((1.00, 1.46), (0.92, 1.30), (0.74, 1.17), (0.52, 1.095)), 0.026, 0.013), (((0.97, 1.52), (0.88, 1.37), (0.70, 1.24), (0.50, 1.15)), 0.026, -0.011), (((0.02, 1.16), (0.16, 1.11), (0.34, 1.085)), 0.014, 0.007), (((0.03, 1.20), (0.17, 1.145), (0.33, 1.125)), 0.013, -0.006),
    (((0.98, 1.70), (1.05, 1.66)), 0.034, 0.016), (((1.27, 1.53), (1.31, 1.47)), 0.028, 0.012), (((1.235, 1.55), (1.245, 1.30), (1.215, 1.02)), 0.024, -0.009), (((1.12, 1.52), (1.135, 1.30), (1.115, 1.08)), 0.024, -0.007), (((1.07, 1.42), (1.065, 1.24), (1.085, 1.06)), 0.040, 0.010),
    (((1.18, 1.46), (1.19, 1.25), (1.17, 1.05)), 0.034, 0.008), (((1.19, 0.94), (1.215, 0.82), (1.245, 0.73)), 0.013, -0.010), (((1.12, 0.92), (1.14, 0.78)), 0.022, 0.006), (((1.19, 0.56), (1.165, 0.40), (1.14, 0.24)), 0.010, -0.006), (((1.215, 0.57), (1.195, 0.40), (1.165, 0.24)), 0.011, 0.005),
    (((-0.13, 0.98), (-0.10, 0.86), (-0.07, 0.75)), 0.014, -0.008), (((-0.175, 0.96), (-0.14, 0.82)), 0.024, 0.007), (((-0.050, 0.56), (-0.050, 0.38), (-0.052, 0.21)), 0.009, -0.006), (((-0.028, 0.56), (-0.026, 0.38), (-0.030, 0.21)), 0.010, 0.005), (((-0.10, 0.715), (-0.03, 0.71)), 0.012, -0.005), (((-0.10, 0.605), (-0.02, 0.60)), 0.012, -0.005),
    (((-0.99, 1.92), (-0.86, 1.62), (-0.70, 1.45), (-0.50, 1.38)), 0.022, -0.012), (((-1.01, 1.86), (-0.90, 1.58), (-0.72, 1.40), (-0.52, 1.335)), 0.024, 0.008), (((-0.93, 2.00), (-0.80, 1.72), (-0.64, 1.56), (-0.44, 1.52)), 0.045, 0.011),
    *((((y - 0.02, z + 0.03), (y + 0.02, z - 0.03)), 0.026, 0.008) for y, z in ((-0.885, 1.90), (-0.83, 1.775), (-0.765, 1.665), (-0.675, 1.585), (-0.56, 1.540))), (((-0.56, 1.63), (-0.53, 1.50), (-0.55, 1.36)), 0.012, -0.007), (((-0.50, 1.64), (-0.47, 1.50), (-0.49, 1.34)), 0.012, -0.006),
    # Head: the bone above the eye, lids, cheek bone, jaw muscle, temple, edge of the nose, corner of the mouth
    (((-1.125, 2.150), (-1.085, 2.176), (-1.035, 2.168)), 0.012, 0.013), (((-1.110, 2.106), (-1.072, 2.094), (-1.035, 2.108)), 0.007, 0.006), (((-1.20, 2.085), (-1.10, 2.070), (-0.99, 2.085)), 0.015, 0.009), (((-1.05, 2.045), (-0.97, 2.060)), 0.030, 0.009), (((-1.00, 2.190), (-0.96, 2.160)), 0.018, -0.009),
    (((-1.30, 2.140), (-1.20, 2.145), (-1.12, 2.175)), 0.012, 0.006), (((-1.27, 2.090), (-1.17, 2.115)), 0.022, -0.007), (((-1.392, 2.046), (-1.33, 2.032), (-1.255, 2.042)), 0.0085, -0.017), (((-1.36, 2.062), (-1.30, 2.055)), 0.018, 0.007), (((-1.36, 2.014), (-1.31, 2.008)), 0.014, 0.005),
)
# Where hair is known to lie which way
LIES = (
    ((0.00, -1.30, 2.14), (0, -0.9, -0.45)), ((0.06, -1.24, 2.05), (0, 0.4, -0.9)), ((0.10, -1.10, 2.03), (0, 0.6, -0.8)), ((0.03, -1.05, 2.21), (0.2, 0.9, 0.3)), ((0.08, -0.92, 2.20), (0.2, 0.1, 0.9)),
    ((0.05, -0.84, 2.00), (0.3, 0.35, -0.88)), ((0.10, -0.90, 1.80), (0, 0.35, -0.93)), ((0.10, -0.80, 1.60), (0, 0.55, -0.83)), ((0.06, -0.58, 1.64), (0.3, 0.85, -0.4)), ((0.10, -0.60, 1.45), (0, 0.85, -0.5)),
    ((0.00, -0.98, 1.85), (0, 0.1, -1)), ((0.00, -0.80, 1.45), (0, 0.5, -0.86)), ((0.00, -0.50, 1.31), (0, 0.9, -0.4)), ((0.05, -0.15, 1.78), (0.4, 0.8, -0.3)), ((0.26, -0.28, 1.45), (0, 0.35, -0.93)), ((0.28, -0.20, 1.15), (0, 0.2, -0.98)),
    ((0.20, -0.18, 0.85), (0, 0.05, -1)), ((0.18, -0.06, 0.45), (0, 0.05, -1)), ((0.19, -0.10, 0.12), (0, -0.3, -0.95)), ((0.00, -0.42, 1.15), (0, 0.3, -0.95)),
    ((0.36, 0.25, 1.35), (0, 0.75, -0.66)), ((0.36, 0.65, 1.35), (0, 0.8, -0.6)), ((0.28, 0.40, 1.70), (0.1, 0.5, -0.86)), ((0.14, 0.50, 1.96), (0.5, 0.25, -0.83)), ((0.03, 0.50, 2.09), (0.9, 0.3, -0.2)), ((0.05, 0.20, 1.93), (0.4, -0.3, -0.85)), ((0.05, 0.85, 1.88), (0.4, 0.7, -0.6)),
    ((0.15, 0.40, 1.02), (-0.2, 0.95, 0.0)), ((0.12, 1.15, 1.62), (0.2, 0.7, -0.68)), ((0.22, 1.18, 1.30), (0, 0.3, -0.95)), ((0.18, 1.14, 0.85), (0, 0.2, -0.98)), ((0.17, 1.20, 0.45), (0, -0.1, -1)), ((0.19, 1.05, 0.10), (0, -0.4, -0.9)), ((0.02, 1.37, 1.25), (0, 0.1, -1)),
)
# back: saddle and hump; crest: top of the hump, crown and mane; pale: underside of the neck, inside and lower part of legs
COATS = {
    'sand': dict(body=(0.350, 0.205, 0.100), back=(0.265, 0.135, 0.060), crest=(0.150, 0.070, 0.032), pale=(0.500, 0.365, 0.225), hair=(0.120, 0.062, 0.032)),
    'cream': dict(body=(0.540, 0.420, 0.280), back=(0.470, 0.345, 0.215), crest=(0.330, 0.215, 0.120), pale=(0.620, 0.520, 0.390), hair=(0.300, 0.200, 0.115)),
    'brown': dict(body=(0.145, 0.072, 0.036), back=(0.095, 0.046, 0.025), crest=(0.045, 0.024, 0.015), pale=(0.240, 0.140, 0.078), hair=(0.040, 0.022, 0.014)),
}
GAITS = {
    'walk': dict(seconds=1.25, stride=1.72, beats=dict(hindL=0.0, foreL=0.17, hindR=0.50, foreR=0.67), down=dict(fore=0.62, hind=0.62), limbs='walk', sink=0.015, vigour=0.8),
    'trot': dict(seconds=0.86, stride=2.45, beats=dict(hindL=0.0, foreL=0.045, hindR=0.50, foreR=0.545), down=dict(fore=0.43, hind=0.43), limbs='trot', sink=0.030, vigour=0.62),
    'canter': dict(seconds=0.72, stride=3.10, beats=dict(hindL=0.0, foreL=0.04, hindR=0.50, foreR=0.54), down=dict(fore=0.36, hind=0.36), limbs='trot', sink=0.045, vigour=0.80),
    'gallop': dict(seconds=0.58, stride=4.60, beats=dict(hindR=0.0, hindL=0.12, foreR=0.33, foreL=0.50), down=dict(fore=0.24, hind=0.25), limbs='gallop', sink=0.060, vigour=0.80),
}


def install():
    """Gaits of this animal instead of those of the horse; before actions are made"""
    horse_gaits.GAITS.update(GAITS)
    horse_gaits.PACES = True
    horse_gaits.CENTRE.update(fore=0.02, hind=0.06)


class Camel(beast.Beast):
    SPINE, LEGS = SPINE, LEGS
    SIZE = 1.055 / 0.903            # elbows are this much higher than those of the horse whose strides the gaits give
    BOUND = dict(legs=(0.82, 1.14), throat=(-0.62, -0.40))
    SHAPED = ('hump',)

    def sculpt(self):
        thing = beast.mirrored(beast.raw('camel', 2.25))
        p = fur._points(thing.data).copy()
        x, y, z = p.T
        # The barrel of a riding camel is deep and narrow, its belly tucked up; the sculpt is a stout one
        trunk = ramp(-0.30, 0.05, y) * ramp(1.16, 0.98, y) * ramp(0.90, 1.08, z)
        p[:, 0] *= 1 - 0.20 * trunk
        p[:, 2] += 0.075 * ramp(0.35, 0.95, y) * ramp(1.16, 1.02, y) * ramp(1.42, 1.06, z) * (z > 0.95)
        # Lean riding camels carry a low hump, and a saddle presses it down: what is left of it
        base = 1.785 - 0.085 * (y + 0.05)
        p[:, 2] -= (1 - self.look.get('hump', 1.0)) * np.maximum(0, z - base) * ramp(-0.05, 0.10, y) * ramp(1.08, 0.95, y)
        # Legs thinner below elbow and stifle, knees and hocks left as they are
        for middle, low, high in ((-0.055, 0.14, 0.60), (-0.10, 0.72, 0.98), (1.175, 0.16, 0.52), (1.15, 0.72, 0.95)):
            leg = ramp(low, low + 0.09, z) * ramp(high, high - 0.09, z) * (np.abs(y - middle) < 0.22)
            p[:, 1] += (middle - y) * 0.16 * leg
            p[:, 0] += (np.sign(x) * 0.183 - x) * 0.16 * leg
        # Two toes: a cleft from the front of each foot, and the pad spreads over the ground
        for middle in (-0.14, 1.03):
            toe = ramp(0.14, 0.06, z) * ramp(middle + 0.02, middle - 0.08, y) * (np.abs(y - middle) < 0.16)
            cleft = toe * np.exp(-((np.abs(x) - 0.205) / 0.010) ** 2)
            p[:, 2] = np.where(z > 0.03, z - np.minimum(0.022 * cleft, 0.7 * (z - 0.022)), z)
            p[:, 1] += 0.030 * cleft * ramp(middle - 0.05, middle - 0.11, y)
        # Pads of horn it kneels on: breast, elbows, knees and stifles
        put(thing.data, p)
        n = fur._points(thing.data, 'normal').copy()
        for at, far, high in (((0.0, -0.02, 1.03), (0.075, 0.09, 0.05), 0.030), ((0.21, -0.055, 1.02), 0.032, 0.006), ((0.18, -0.115, 0.665), (0.045, 0.045, 0.060), 0.008), ((0.20, 1.03, 1.00), 0.034, 0.006)):
            p += n * (high * about(p, at, far))[:, None]
        put(thing.data, p)
        n = fur._points(thing.data, 'normal').copy()
        p += sum(beast.stroke(p, n, *s, depth=0.5 if max(z for _, z in s[0]) < 0.99 else 0.25) for s in STROKES)
        # Broad soles that spread under the weight
        for middle in (-0.12, 1.055):
            sole = ramp(0.120, 0.045, z) * (np.abs(y - middle) < 0.18)
            p[:, 0] += (np.abs(x) - 0.198) * np.sign(x) * 0.22 * sole
            p[:, 1] += (y - middle) * 0.10 * sole
        # Matted wool stands in clumps, not in an even pile
        wool = ramp(1.72, 1.95, z) * ramp(-0.05, 0.15, y) + 0.8 * about(p, (0.20, -0.20, 1.52), (0.16, 0.20, 0.24)) + 0.7 * about(p, (0.0, -0.95, 1.85), (0.2, 0.15, 0.25)) + 0.25 * (z > 1.05)
        p += n * (np.clip(wool, 0, 1) * (0.0055 * fur._clouds(p, 0.055, 5, 2) + 0.0030 * fur._clouds(p, 0.024, 8, 2)))[:, None]
        # The upper lip is split
        p[:, 1] += 0.012 * np.exp(-(x / 0.006) ** 2) * ramp(-1.355, -1.385, y) * ramp(2.030, 2.045, z) * ramp(2.085, 2.065, z)
        # Nostrils are slits it can close
        p += n * (0.013 * beast.near(p, *NOSTRIL, 0.023) - 0.052 * beast.near(p, *NOSTRIL, 0.0088))[:, None]
        put(thing.data, p)
        return beast.even(thing, 0.0056, 1)

    def paint(self, mesh):
        c = {k: np.array(v, np.float32)[None] for k, v in COATS[self.look.get('coat', 'sand')].items()}
        p, n, seed = fur._points(mesh), fur._points(mesh, 'normal'), self.look.get('seed', 1)
        x, y, z = p.T
        large, medium, fine = fur._clouds(p, 0.40, seed, 3), fur._clouds(p, 0.07, seed + 3, 3), fur._clouds(p, 0.018, seed + 9, 2)
        k = lambda a: np.clip(a, 0, 1)[:, None].astype(np.float32)
        def mix(a, b, t): return a * (1 - t) + b * t
        hue = np.repeat(c['body'], len(p), 0)
        back = ramp(1.30, 1.75, z + 0.10 * large) * ramp(-0.45, -0.10, y) + 0.75 * about(p, (0.24, -0.20, 1.45), (0.2, 0.17, 0.26)) + 0.45 * about(p, (0.2, 1.12, 1.45), (0.2, 0.22, 0.25))
        hue = mix(hue, c['back'], k(back * (0.85 + 0.35 * medium)))
        crest = ramp(1.98, 2.10, z + 0.02 * medium) * (y > 0.1) + 0.8 * ramp(0.05, 0.015, np.abs(x)) * (n[:, 2] > 0.3) * ramp(-0.95, -0.80, y) * ramp(-0.20, -0.45, y) + 0.7 * about(p, (0, -0.98, 2.22), (0.06, 0.09, 0.05))
        hue = mix(hue, c['crest'], k(crest * (0.8 + 0.4 * medium)))
        pale = ramp(0.2, -0.75, n[:, 2]) * ramp(-0.25, -0.50, y) * (y > -1.0) + ramp(1.02, 0.80, z) * (0.75 + 0.25 * medium) * (np.abs(y - 0.5) > 0.35) + 0.7 * ramp(0.1, -0.7, n[:, 2]) * (z > 0.9) * (y > -0.2) + 0.55 * about(p, (0.05, -1.28, 2.03), (0.1, 0.12, 0.06))
        hue = mix(hue, c['pale'], k(pale * (0.85 + 0.25 * large)))
        hue *= (1 + 0.09 * large + 0.12 * medium + 0.10 * fine)[:, None]
        # Dust of the desert lies on legs and back, and it rolls in it
        dust = ramp(0.55, 0.0, z) * (0.5 + 0.5 * medium) * 0.5 + 0.18 * ramp(0.35, 0.75, fur._clouds(p, 0.16, seed + 21, 3))
        hue = mix(hue, np.array((0.43, 0.31, 0.19), np.float32)[None], k(dust))
        eye = np.linalg.norm(np.concatenate((np.abs(p[:, :1]), p[:, 1:]), 1) - np.array(EYE), axis=1)
        hue = mix(hue, hue * 0.35, k(0.8 * ramp(0.060, 0.030, eye)))
        # Bare: pads, lips and nostrils, lids, the soles
        pads = np.maximum.reduce([about(p, at, far) for at, far in (((0.0, -0.02, 1.00), (0.085, 0.10, 0.07)), ((0.215, -0.045, 1.02), 0.040), ((0.18, -0.120, 0.665), (0.050, 0.035, 0.065)), ((0.20, 1.02, 1.00), 0.040), ((0.18, 1.285, 0.640), (0.04, 0.03, 0.05)))])
        nose = about(p, (0.030, -1.375, 2.045), (0.045, 0.030, 0.045))
        slit = np.clip(2.2 * beast.near(p, *NOSTRIL, 0.0085), 0, 1)
        sole = ramp(0.034, 0.018, z + 0.004 * medium)
        toes = ramp(0.060, 0.040, z) * np.maximum(ramp(-0.205, -0.235, y) * (y < 0), ramp(0.985, 0.955, y) * (y > 0.5))  # two nails on each
        bare = np.maximum.reduce([0.95 * ramp(0.35, 0.6, pads + 0.10 * medium), 0.65 * nose, slit, 0.75 * ramp(0.033, 0.026, eye), sole, toes])
        under = np.repeat(np.array((0.115, 0.078, 0.055), np.float32)[None], len(p), 0) * (1 + 0.35 * medium + 0.2 * fine)[:, None]
        under = mix(under, np.array((0.060, 0.042, 0.033), np.float32)[None], k(np.maximum(ramp(0.3, 0.7, pads), toes)))
        under = mix(under, np.array((0.160, 0.085, 0.068), np.float32)[None], k(0.7 * nose))
        under = mix(under, np.array((0.016, 0.011, 0.009), np.float32)[None], k(np.maximum(slit, ramp(0.036, 0.030, eye))))
        # How long: short on face and legs, long and matted on hump, crown, throat and shoulders
        far = np.full(len(p), 0.013, np.float32) * (1 - 0.45 * ramp(1.05, 0.75, z)) * (1 - 0.35 * ramp(-0.98, -1.15, y))
        far += 0.040 * ramp(1.90, 2.08, z) * (y > 0.1) + 0.014 * about(p, (0.22, -0.22, 1.50), (0.2, 0.15, 0.22)) + 0.030 * about(p, (0, -0.96, 2.20), (0.07, 0.07, 0.06))
        far += 0.045 * ramp(0.06, 0.02, np.abs(x)) * (n[:, 2] < 0) * ramp(-0.42, -0.60, y) * ramp(-1.00, -0.90, y) * (0.7 + 0.5 * medium) + 0.026 * ramp(0.045, 0.01, np.abs(x)) * (n[:, 2] > 0.3) * ramp(-0.92, -0.82, y) * ramp(-0.10, -0.40, y)
        far *= 1 + 0.35 * medium
        sides = about(p, (0.0, 0.45, 1.5), (9, 0.7, 0.42)) * 0.35
        far *= 1 + sides
        beast.write(mesh, hue=np.clip(hue, 0.002, 0.9), skin=np.clip(under, 0.002, 0.9), bare=np.clip(bare, 0, 1), far=np.clip(far, 0.002, 0.08), lies=beast.flow(mesh, LIES))

    def more(self):
        """Eyes: large, dark, under long lashes"""
        out = []
        for s in (1, -1):
            b = bmesh.new()
            bmesh.ops.create_uvsphere(b, u_segments=36, v_segments=24, radius=0.0285)
            ball = craft.from_bmesh(b, 'eye of a camel')
            for name, color, rough in (('iris of a camel', (0.040, 0.018, 0.008), 0.05), ('pupil of a horse', (0.003, 0.003, 0.005), 0.03)):
                m, tree, shader = M._new(name, rough)
                if tree: shader.inputs['Base Color'].default_value, shader.inputs['Specular IOR Level'].default_value = (*color, 1), 0.55
                ball.data.materials.append(m)
            for f in ball.data.polygons: f.material_index = int(f.center.z > 0 and (f.center.x / 0.0105) ** 2 + (f.center.y / 0.0055) ** 2 < 1)
            ball.data.transform(Vector((s, -0.30, 0.06)).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4())
            out.append(craft.move(ball, at=(s * (EYE[0] - 0.012), EYE[1], EYE[2])))
            out.append(beast.lids((s * (EYE[0] - 0.012), EYE[1], EYE[2]), 0.0285, s, M.plain('lid of a camel', (0.175, 0.100, 0.056), 0.95, bumps=420, deep=0.0012))[0])
        return {'eyes': out}

    def grown(self):
        hair, out, seed = self.hair['hair'], horse_hair.Groom(), self.look.get('seed', 1)
        tip = self.at('tail2', True)
        root = self.at('tail2')
        path = [root + Vector((0, 0.012, 0.02)), root.lerp(tip, 0.5) + Vector((0, 0.014, 0)), tip + Vector((0, 0.010, 0)), tip + Vector((0.004, 0.004, -0.10)), tip + Vector((0.006, 0.0, -0.19))]
        out['tail'] = horse_hair.brush(path, [0.014, 0.019, 0.026, 0.030, 0.012], hair, 9000, seed + 4, strand=0.0035, kind='tail', fray=0.5)
        # Longer wool: throat and front of the neck, crown, hump, ridge of the neck, shoulders
        wool = COATS[self.look.get('coat', 'sand')]
        back = lambda p, n, rnd: Vector(n) * 0.45 + Vector((0, 0.9, -0.5)) + Vector(rnd.normal(0, 0.45, 3))
        def lot(name, where, way, long, count, guides, colour, k, **how):
            out[name] = beast.groomed(self.body, name, where, way, long, count, guides, tuple(colour), seed + k, **how)
        lot('throat', lambda p, n: ramp(0.055, 0.02, np.abs(p[:, 0])) * ramp(0.1, -0.3, n[:, 2]) * ramp(-0.60, -0.72, p[:, 1]) * (p[:, 1] > -1.06) * (p[:, 2] < 2.03), lambda p, n, rnd: Vector(n) * 0.5 + Vector((0, 0.25, -1)) + Vector(rnd.normal(0, 0.25, 3)),
            lambda p: 0.035 + 0.060 * float(ramp(1.55, 1.90, p[2])), 16000, 260, 1.05 * np.array(wool['body']), 21, weight=0.12, wave=0.004)
        lot('crown', lambda p, n: ramp(0.055, 0.02, np.abs(p[:, 0])) * (n[:, 2] > 0.2) * (p[:, 1] > -1.04) * (p[:, 1] < -0.86) * (p[:, 2] > 2.05), lambda p, n, rnd: Vector(n) * 0.9 + Vector((0, 0.35, 0)) + Vector(rnd.normal(0, 0.5, 3)), lambda p: 0.045, 6000, 90, wool['crest'], 22, weight=0.15, wave=0.006)
        lot('hump', lambda p, n: ramp(1.93, 2.06, p[:, 2]) * (p[:, 1] > 0.15), back, lambda p: 0.035 + 0.035 * float(ramp(1.98, 2.10, p[2])), 22000, 420, 1.3 * np.array(wool['crest']), 23, weight=0.10, wave=0.007)
        lot('ridge', lambda p, n: ramp(0.035, 0.01, np.abs(p[:, 0])) * (n[:, 2] > 0.2) * ramp(-0.93, -0.85, p[:, 1]) * ramp(-0.10, -0.30, p[:, 1]), back, lambda p: 0.040, 9000, 160, wool['crest'], 24, weight=0.12, wave=0.005)
        lot('shoulder', lambda p, n: about(p, (0.22, -0.22, 1.50), (0.10, 0.13, 0.20)) * (np.abs(n[:, 0]) > 0.3), lambda p, n, rnd: Vector(n) * 0.4 + Vector((0, 0.5, -0.9)) + Vector(rnd.normal(0, 0.4, 3)), lambda p: 0.034, 16000, 420, 0.85 * np.array(wool['back']), 25, weight=0.06, wave=0.007)
        rims = [beast.lids((s * (EYE[0] - 0.012), EYE[1], EYE[2]), 0.0285, s, None) for s in (1, -1)]  # long and thick against the sand
        out['lashes'] = beast.lashes(rims, (0.022, 0.014, 0.010), 0.026, 170, seed=seed)
        for thing, *_ in rims: bpy.data.objects.remove(thing)
        return out


if __name__ == '__main__':
    import daylight
    S, out = sys.argv[1], sys.argv[2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fur.CURL = 3.5
    c = Camel(coat=sys.argv[3] if len(sys.argv) > 3 else 'sand')
    c.grow(int(sys.argv[4]) if len(sys.argv) > 4 else 900000)
    camera = daylight.stage(28)
    for i, view in enumerate(((0, -1.08, 2.05, 62, 4, 0.75), (0, -1.15, 2.05, 25, 2, 0.75))): daylight.shoot(camera, f'{out}-{i}.jpg', *view, (900, 760))

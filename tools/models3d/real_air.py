"""Helicopters of the realistic style, sculpted. 0.125 of the real size. The front is +z; heights are measured from the middle of the fuselage."""
from math import cos, pi, radians, sin
import numpy as np
import guns
from figure import NATION1, NATION2, PLAIN
from geometry import Metal, ball, box, flat, moved, multiply, outward, plate, ring_points, rotation, scale, skin, smooth, translation, tube
from guns import GUNMETAL, IRON
from kit import WHITE
from planes import Plane
from real_tanks import coat, prism, slab, tower, _finer
from sculpt import Mesh, chain, cut, ell, melt, mesh, waves

GLASS, DARK, BLADE = Metal((0.13, 0.20, 0.25)), (0.05, 0.05, 0.05), (0.14, 0.14, 0.15)


class Craft(Plane):
    def shell(self, field, low, high, triangles, step=0.010, paint=None, bone='plane', material=2, fine=None):
        m = mesh(field, low, high, triangles, step)
        if fine: m = _finer(m, fine)
        lift = np.array([row[3] for row in self.at[:3]])
        base = paint or self.coat
        self.f.sculpt(Mesh(m.points + lift, m.normals, m.triangles), lambda p, n: base(p - lift + np.array((0, 0.6, 0)), n), bones=bone, material=material)

    def wires(self, points, r=0.004, color=None):
        for a, b in zip(points, points[1:]): self.put(tube(a, b, r, r, 5, caps=False), color or scale(self.color, 0.5))

    def disc(self, x, y, z, r, inner=0.55):
        for s in (-1, 1):
            at = lambda out: multiply(translation((s * (x + out), y, z)), rotation(0, 90 * s, 0))
            self.put(moved(plate(ring_points(r, r, 16), 0.004), at(0)), WHITE, NATION1); self.put(moved(plate(ring_points(r * inner, r * inner, 12), 0.004), at(0.003)), WHITE, NATION2)

    def wheel(self, x, y, z, r, w=0.034):
        self.put(smooth(tube((x - w / 2, y, z), (x + w / 2, y, z), r, r, 16)), (0.10, 0.10, 0.10)); self.put(tube((x - w * 0.62, y, z), (x + w * 0.62, y, z), r * 0.5, r * 0.5, 12), scale(self.color, 0.8))

    def rotor(self, x, y, z, blades, long, wide, droop=2.5):
        """Main rotor: mast, swash plate, arms and blades with swept tips"""
        turn = lambda k: multiply(translation((x, y, z)), rotation(0, 360 * k / blades + 18, 0))
        self.put(tube((x, y - 0.16, z), (x, y - 0.02, z), 0.034, 0.024, 12), scale(IRON, 1.0)); self.put(tube((x, y - 0.075, z), (x, y - 0.060, z), 0.062, 0.062, 16), GUNMETAL)
        self.put(tube((x, y - 0.018, z), (x, y + 0.020, z), 0.055, 0.046, 14), GUNMETAL, bone='rotor'); self.put(ball((x, y + 0.022, z), 0.034, 0.018, 0.034, 10, 4), IRON, bone='rotor')
        for k in range(blades):
            at = multiply(turn(k), rotation(droop, 0, 0))
            self.put(moved(box((0, 0, 0.085), 0.034, 0.022, 0.120), at), GUNMETAL, bone='rotor'); self.put(moved(tube((0.030, -0.006, 0.04), (0.030, -0.006, 0.13), 0.007, 0.007, 6), at), IRON, bone='rotor')
            self.put(moved(moved(plate([(-wide * 0.35, 0.14), (wide * 0.65, 0.16), (wide * 0.65, long), (-wide * 0.10, long + 0.030), (-wide * 0.35, long - 0.035)], 0.0085), rotation(90, 0, 0)), at), BLADE, bone='rotor')
            self.put(moved(moved(plate([(-wide * 0.36, long - 0.09), (wide * 0.66, long - 0.09), (wide * 0.66, long - 0.05), (-wide * 0.36, long - 0.05)], 0.0095), rotation(90, 0, 0)), at), (0.80, 0.62, 0.16), bone='rotor')

    def tail_rotor(self, x, y, z, blades, r, wide):
        self.put(tube((x - 0.05, y, z), (x + 0.012, y, z), 0.016, 0.016, 8), IRON); self.put(tube((x - 0.012, y, z), (x + 0.016, y, z), 0.022, 0.020, 10), GUNMETAL, bone='tail')
        for a in blades: self.put(moved(box((0, r / 2 + 0.01, 0), 0.007, r, wide), multiply(translation((x, y, z)), rotation(a, 0, 0))), BLADE, bone='tail')

    def rockets(self, x, y, z, r=0.040, long=0.30, holes=((0, 0), (1, 0), (1, 60), (1, 120), (1, 180), (1, 240), (1, 300)), color=None):
        """Pod with its tubes open in front"""
        c = color or scale(self.color, 0.9)
        self.put(tube((x, y, z - long * 0.5), (x, y, z + long * 0.42), r, r, 16), c); self.put(tube((x, y, z - long * 0.62), (x, y, z - long * 0.5), r * 0.55, r, 16), scale(c, 0.85)); self.put(tube((x, y, z + long * 0.42), (x, y, z + long * 0.46), r, r * 0.90, 16), scale(c, 0.8))
        for d, a in holes: self.put(tube((x + d * r * 0.60 * cos(radians(a)), y + d * r * 0.60 * sin(radians(a)), z + long * 0.455), (x + d * r * 0.60 * cos(radians(a)), y + d * r * 0.60 * sin(radians(a)), z + long * 0.466), r * 0.21, r * 0.21, 8), DARK)
        self.put(tube((x, y, z + long * 0.46), (x, y, z + long * 0.46 + 0.26), r * 1.2, 0.0, 6), guns.FIRE, bone='flash')


def apache():
    """AH-64: one behind the other under flat panes, sensor drum on the nose, gun hanging below, engines in pods on the shoulders, racks of missiles and rocket pods on stub wings, tail wheel"""
    color = (0.27, 0.30, 0.21)
    p = Craft(color, (), 0.98, None, muzzle=(0, -0.21, 0.46), rotor=(0, 0.37, 0.02), tail=(0.075, 0.245, -1.03), dive=12)
    p.coat = coat(color, seed=2.0, wear=0.8)
    body = melt(0.045, chain([(0, -0.030, 0.70, 0.050, 0.060), (0, -0.020, 0.50, 0.072, 0.095), (0, 0.005, 0.20, 0.085, 0.120), (0, 0.020, -0.12, 0.085, 0.120), (0, 0.045, -0.36, 0.055, 0.080), (0, 0.075, -0.70, 0.036, 0.050), (0, 0.095, -1.02, 0.026, 0.036)]),
                *(ell((s * 0.098, -0.035, 0.24), 0.045, 0.065, 0.34) for s in (-1, 1)), ell((0, 0.150, -0.04), 0.075, 0.075, 0.24))
    p.shell(body, (-0.16, -0.20, -1.09), (0.16, 0.26, 0.80), 1300)
    # Flat panes, stepped up for the pilot behind
    for z0, z1, y0, y1 in ((0.330, 0.575, 0.050, 0.165), (0.105, 0.330, 0.085, 0.235)):
        glass = prism([(z0 - 0.02, y0 - 0.04), (z1 + 0.05, y0 - 0.04), (z1 - 0.03, y1), (z0 - 0.02, y1 + 0.012)], 0.066, 7, y0, 0.006)
        p.shell(glass, (-0.09, y0 - 0.06, z0 - 0.05), (0.09, y1 + 0.03, z1 + 0.08), 160, 0.007, lambda q, n: np.repeat([GLASS], len(q), 0), material=3)
        for s in (-1, 1):
            p.wires([(s * 0.066, y0 - 0.01, z1 + 0.032), (s * 0.055, y1 + 0.001, z1 - 0.030), (s * 0.054, y1 + 0.013, z0 - 0.015)], 0.0052, color); p.wires([(s * 0.067, y0 - 0.01, (z0 + z1) / 2 - 0.01), (s * 0.055, y1 + 0.007, (z0 + z1) / 2 - 0.03)], 0.0048, color); p.wires([(s * 0.067, y0, z0), (s * 0.067, y0, z1 + 0.03)], 0.005, color)
        for z in (z1 - 0.030, (z0 + z1) / 2 - 0.03): p.wires([(-0.055, y1 + (0.001 if z > z0 + 0.15 else 0.007), z), (0.055, y1 + (0.001 if z > z0 + 0.15 else 0.007), z)], 0.0048, color)
        p.wires([(-0.066, y0 - 0.01, z1 + 0.032), (0.066, y0 - 0.01, z1 + 0.032)], 0.005, color)
    # Nose sensors
    p.put(tube((-0.052, -0.050, 0.775), (0.052, -0.050, 0.775), 0.048, 0.048, 18), scale(color, 0.85)); p.put(box((-0.022, -0.050, 0.818), 0.034, 0.050, 0.014), GLASS); p.put(box((0.026, -0.050, 0.818), 0.034, 0.038, 0.014), GLASS); p.put(tube((-0.024, 0.026, 0.735), (0.024, 0.026, 0.735), 0.026, 0.026, 14), scale(color, 0.8)); p.put(box((0, 0.026, 0.760), 0.030, 0.026, 0.010), GLASS)
    for s in (-1, 1):
        # Engines, with the exhaust boxes that hide their heat
        pod = melt(0.02, chain([(s * 0.135, 0.150, 0.13, 0.050, 0.058), (s * 0.138, 0.155, -0.04, 0.058, 0.066), (s * 0.128, 0.155, -0.20, 0.050, 0.060)]))
        p.shell(lambda q, pod=pod: np.maximum(pod(q), q[:, 2] - 0.135), (min(s * 0.06, s * 0.21), 0.07, -0.28), (max(s * 0.06, s * 0.21), 0.24, 0.16), 220)
        p.put(tube((s * 0.135, 0.150, 0.130), (s * 0.135, 0.150, 0.1375), 0.042, 0.042, 16), DARK); p.put(tube((s * 0.135, 0.150, 0.125), (s * 0.135, 0.150, 0.165), 0.020, 0.004, 10), GUNMETAL)
        p.put(moved(box((0, 0, 0), 0.060, 0.080, 0.16), multiply(translation((s * 0.150, 0.170, -0.275)), rotation(0, s * -10, 0))), scale(color, 0.72)); p.put(moved(box((0, 0, -0.082), 0.046, 0.062, 0.006), multiply(translation((s * 0.150, 0.170, -0.275)), rotation(0, s * -10, 0))), DARK)
        # Stub wings: missiles inside, rockets outside
        p.shell(slab([(1, 0, 0, max(s * 0.08, s * 0.445)), (-1, 0, 0, -min(s * 0.08, s * 0.445)), (0, 0.97, 0.24, 0.017), (0, 0.98, -0.12, 0.015), (0, -1, 0, 0.010), (0, 0, 1, 0.085), (0, 0, -1, 0.090)], 0.006), (min(s * 0.07, s * 0.46), -0.03, -0.11), (max(s * 0.07, s * 0.46), 0.05, 0.11), 120, 0.008)
        p.put(box((s * 0.248, -0.030, 0.0), 0.024, 0.045, 0.16), color); p.put(box((s * 0.385, -0.026, 0.0), 0.024, 0.040, 0.16), color)
        for dx in (-0.036, 0.036):
            for dy in (-0.070, -0.128):
                a = (s * 0.248 + dx, dy)
                p.put(tube((*a, -0.115), (*a, 0.105), 0.0185, 0.0185, 12), (0.20, 0.22, 0.17)); p.put(ball((*a, 0.105), 0.0185, 0.0185, 0.026, 10, 6), Metal((0.30, 0.30, 0.28)))
                for q in (-0.095, 0.020):
                    for turn in (45, 135): p.put(moved(box((0, 0, 0), 0.062, 0.0035, 0.036), multiply(translation((*a, q)), rotation(0, 0, turn))), (0.24, 0.26, 0.20))
        p.rockets(s * 0.385, -0.090, 0.01, 0.044, 0.34)
        p.put(box((s * 0.452, 0.004, 0.0), 0.016, 0.026, 0.13), scale(color, 0.8))
        # Wheels on bent legs
        p.wires([(s * 0.085, -0.10, 0.300), (s * 0.150, -0.185, 0.330), (s * 0.170, -0.260, 0.285)], 0.013, scale(color, 0.7)); p.wheel(s * 0.180, -0.268, 0.285, 0.058)
        p.put(box((s * 0.1355, -0.040, 0.215), 0.005, 0.060, 0.300), scale(color, 0.92))
    p.disc(0.0645, 0.062, -0.44, 0.044)
    # Gun under the chin
    p.put(box((0, -0.150, 0.300), 0.060, 0.060, 0.12), GUNMETAL); p.put(tube((0, -0.180, 0.26), (0, -0.196, 0.40), 0.020, 0.018, 10), GUNMETAL); p.put(tube((0, -0.196, 0.40), (0, -0.206, 0.56), 0.0095, 0.0085, 8), GUNMETAL); p.put(tube((0, -0.205, 0.545), (0, -0.206, 0.565), 0.014, 0.014, 8), GUNMETAL)
    # Tail: fin leaning back, tail plane below it, wheel
    p.fin(0, 0.09, (-0.84, -1.03), (-1.00, -1.13), 0.245); p.fin(0, 0.255, (-0.945, -1.075), (-0.985, -1.10), 0.060, color=WHITE, team=NATION1, thick=0.034); p.wing(0.060, (-0.96, -1.09), (-0.97, -1.075), 0.25, 0.018)
    p.wires([(0, 0.06, -0.93), (0, -0.030, -0.97)], 0.011, scale(color, 0.7)); p.wheel(0, -0.045, -0.985, 0.036, 0.024)
    p.tail_rotor(0.075, 0.245, -1.03, (25, 205, 80, 260), 0.150, 0.026)
    p.rotor(0, 0.37, 0.02, 4, 0.92, 0.062)
    p.put(box((0, 0.225, 0.02), 0.095, 0.050, 0.20), color)
    for z in (-0.30, -0.55, -0.80): p.put(box((0, 0.090 + (z + 0.8) * -0.10 + 0.045, z), 0.004, 0.040, 0.030), scale(color, 0.6))
    return p.finish()


def hind():
    """Mi-24: two round bubbles one above the other, broad cabin with doors and windows, humped intakes, wings that droop with four pods and missile tubes at the tips, five blades"""
    green, sand = (0.36, 0.41, 0.24), (0.60, 0.53, 0.34)
    p = Craft(green, (), 0.98, (0.55, 0.66, 0.72), muzzle=(0, -0.17, 0.80), rotor=(0, 0.375, 0.00), tail=(-0.070, 0.265, -1.06), dive=12)
    paint = coat(green, ((sand, 0.02, 1.1),), 4.0, 0.8)
    sky = np.array((0.52, 0.63, 0.70))
    def two_tone(q, n):
        out, under = paint(q, n), np.clip((-n[:, 1] - 0.25) / 0.2, 0, 1)[:, None]
        return out * (1 - under) + sky * under
    p.coat = two_tone
    body = melt(0.05, chain([(0, -0.055, 0.78, 0.060, 0.070), (0, -0.030, 0.56, 0.095, 0.110), (0, 0.000, 0.26, 0.122, 0.150), (0, 0.010, -0.10, 0.125, 0.155), (0, 0.055, -0.36, 0.075, 0.095), (0, 0.095, -0.72, 0.042, 0.058), (0, 0.120, -1.04, 0.030, 0.042)]),
                ell((0, 0.180, 0.02), 0.100, 0.085, 0.30))
    p.shell(body, (-0.19, -0.22, -1.12), (0.19, 0.30, 0.90), 1500, fine=0.10)
    # Bubbles with their hoops
    for z, y, r in ((0.620, 0.040, 0.082), (0.400, 0.125, 0.088)):
        p.shell(cut(ell((0, y, z), r, r * 1.02, r * 1.35), y - 0.03), (-0.12, y - 0.06, z - 0.14), (0.12, y + 0.12, z + 0.14), 220, 0.007, lambda q, n: np.repeat([GLASS], len(q), 0), material=3)
        for q in (-0.045, 0.050):
            k = (1 - (q / (r * 1.35)) ** 2) ** 0.5
            p.wires([(r * 1.012 * k * cos(a), y + r * 1.032 * k * sin(a), z + q) for a in np.linspace(-0.25, pi + 0.25, 11)], 0.0050, green)
    p.put(tube((0, 0.255, 0.17), (0, 0.255, 0.20), 0.030, 0.026, 12), green)
    for s in (-1, 1):
        # Domed dust filters over the intakes, exhausts to the side
        p.put(tube((s * 0.060, 0.215, 0.15), (s * 0.060, 0.215, 0.265), 0.056, 0.056, 18), scale(green, 0.92)); p.put(ball((s * 0.060, 0.215, 0.275), 0.050, 0.050, 0.040, 14, 8), Metal((0.45, 0.45, 0.42))); p.put(tube((s * 0.095, 0.205, -0.12), (s * 0.165, 0.215, -0.15), 0.040, 0.044, 14), (0.20, 0.17, 0.15)); p.put(tube((s * 0.1640, 0.2148, -0.1496), (s * 0.1665, 0.2152, -0.1507), 0.036, 0.036, 14), DARK)
        # Cabin door in two halves with round windows
        for z in (0.215, 0.105, -0.005): p.put(ball((s * 0.1190, 0.050, z), 0.010, 0.030, 0.034, 12, 6), GLASS)
        p.wires([(s * 0.128, -0.10, 0.275), (s * 0.128, 0.098, 0.275), (s * 0.130, 0.098, -0.065), (s * 0.130, -0.10, -0.065)], 0.0035, scale(green, 0.55)); p.wires([(s * 0.1345, 0.000, 0.275), (s * 0.1365, 0.000, -0.065)], 0.0035, scale(green, 0.55))
        # Drooping wing
        slope = 12
        at = lambda solid: moved(solid, multiply(translation((s * 0.11, 0.035, -0.10)), rotation(0, 0, -s * slope)))
        p.put(at(moved(plate([(0, -0.10), (s * 0.40, -0.075), (s * 0.40, 0.055), (0, 0.105)] if s > 0 else [(0, 0.105), (s * 0.40, 0.055), (s * 0.40, -0.075), (0, -0.10)], 0.020), rotation(90, 0, 0))), green)
        for x, y in ((0.255, -0.075), (0.385, -0.105)):
            p.put(box((s * x, y + 0.055, -0.10), 0.018, 0.045, 0.13), green); p.rockets(s * x, y - 0.012, -0.09, 0.046, 0.34, color=(0.44, 0.47, 0.36))
        p.put(box((s * 0.505, -0.085, -0.10), 0.016, 0.120, 0.12), green)
        for dy in (-0.118, -0.155): p.put(tube((s * 0.505, dy, -0.24), (s * 0.505, dy, 0.10), 0.0165, 0.0165, 10), (0.36, 0.40, 0.28)); p.put(tube((s * 0.505, dy, 0.0995), (s * 0.505, dy, 0.1035), 0.013, 0.013, 8), DARK)
        p.wires([(s * 0.10, -0.12, -0.13), (s * 0.155, -0.235, -0.15)], 0.012, scale(green, 0.7)); p.wheel(s * 0.165, -0.250, -0.15, 0.055)
        p.wheel(s * 0.022, -0.228, 0.50, 0.040, 0.022)
    p.wires([(0, -0.10, 0.52), (0, -0.225, 0.50)], 0.012, scale(green, 0.7))
    p.disc(0.0655, 0.085, -0.52, 0.044)
    # Gun turret under the nose, sight on its left
    p.put(ball((0, -0.120, 0.755), 0.046, 0.046, 0.046, 14, 8), scale(green, 0.7))
    for k in range(4): p.put(tube((0.010 * cos(pi / 4 + pi * k / 2), -0.145 + 0.010 * sin(pi / 4 + pi * k / 2), 0.78), (0.010 * cos(pi / 4 + pi * k / 2), -0.168 + 0.010 * sin(pi / 4 + pi * k / 2), 0.93), 0.0055, 0.0055, 6), GUNMETAL)
    p.put(box((0.055, -0.115, 0.62), 0.050, 0.055, 0.12), scale(green, 0.85)); p.put(box((0.055, -0.115, 0.682), 0.036, 0.036, 0.006), GLASS); p.wires([(-0.034, -0.045, 0.76), (-0.040, -0.040, 0.98)], 0.0045)
    p.fin(0, 0.12, (-0.86, -1.06), (-1.04, -1.17), 0.265); p.fin(0, 0.30, (-0.985, -1.115), (-1.025, -1.145), 0.060, color=WHITE, team=NATION1, thick=0.034); p.wing(0.120, (-0.86, -0.97), (-0.90, -0.98), 0.27, 0.020)
    p.tail_rotor(-0.070, 0.265, -1.06, (10, 130, 250), 0.170, 0.036)
    p.rotor(0, 0.375, 0.00, 5, 0.94, 0.066, 3.0)
    return p.finish()


# --- What all aeroplanes of planes.py are covered with

PAINT = 5  # see real_navy.py


def finish_of(plane, color, under=None, camouflage=True):
    """Paint for a part of an aeroplane: patches with soft edges, pale below, faded, darker behind the exhausts; bare metal in plates that differ a little"""
    seed = sum(plane.color) * 7
    lower = np.array(under if under is not None else color, float)
    metal = getattr(color, 'material', 0) == 3
    def f(p, n):
        out = np.repeat(np.array([color], float), len(p), 0)
        for i, (other, bands) in enumerate(plane.camo if camouflage else ()):
            level = 0.38 - 0.9 * sum(b - a for a, b in bands)
            m = np.clip((waves(np.stack((p[:, 0] * 1.1, p[:, 1] * 0.3, p[:, 2] * 1.1), 1) * 1.25, seed + 9 * i) - level) / 0.07, 0, 1)[:, None]
            out = out * (1 - m) + np.array(other) * m
        below = np.clip((-n[:, 1] - 0.12) / 0.22, 0, 1)[:, None]
        out = out * (1 - below) + lower * below
        out *= (1 + 0.07 * waves(p * 1.6, seed) + 0.05 * waves(p * 6, seed + 3) + 0.05 * np.clip(n[:, 1], 0, 1))[:, None]
        if metal: out *= (0.94 + 0.12 * np.modf(np.abs(np.sin(np.floor(p[:, 2] / 0.085) * 12.9 + np.floor(p[:, 0] / 0.10) * 78.2 + np.floor(p[:, 1] / 0.07) * 37.7)) * 43.7)[0])[:, None]
        if plane.stains:
            y, z = plane.stains
            soot = (0.55 * np.exp(-((p[:, 1] - y) / 0.024) ** 2) * np.clip((z - p[:, 2]) / 0.05, 0, 1) * np.clip(1 - (z - p[:, 2]) / 0.55, 0, 1) * (np.abs(p[:, 0]) < 0.12))[:, None]
            out = out * (1 - soot) + np.array((0.09, 0.08, 0.07)) * soot
        return out
    return f


def grid(plane, rows, color, team=PLAIN, bone='plane', around=False, middle=None):
    """A smooth surface through rows of points"""
    rows = np.array(rows, float)
    if around: rows = np.concatenate((rows, rows[:, :1]), 1)
    n, m = rows.shape[:2]
    across = np.gradient(rows, axis=1)
    if around: across[:, 0] = across[:, -1] = (rows[:, 1] - rows[:, -2]) / 2
    normals = np.cross(across, np.gradient(rows, axis=0))
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
    centre = rows.mean(axis=1, keepdims=True) if middle is None else np.array(middle)
    if ((rows - centre) * normals).sum() < 0: normals = -normals
    triangles = []
    for i in range(n - 1):
        for j in range(m - 1):
            a, b, c, d = i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j
            triangles += [(a, b, c), (a, c, d)]
    p, q, t = rows.reshape(-1, 3), normals.reshape(-1, 3), np.array(triangles)
    if (np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]) * q[t[:, 0]]).sum() < 0: t = t[:, ::-1]
    lift = np.array([row[3] for row in plane.at[:3]])
    paint = color if callable(color) else (lambda p, n: np.repeat([color], len(p), 0))
    plane.f.sculpt(Mesh(p + lift, q, t), lambda p, n: paint(p - lift, n), team, bones=bone, material=getattr(color, 'material', 0) or PAINT)


def fuselage(plane, sections, color):
    """Through all sections in one sweep"""
    from sculpt import _dense
    rows = sorted((z, y, w, h) for y, z, w, h in sections)
    rows = [(z, y, max(w, 0.003), max(h, 0.003)) for z, y, w, h in (list(r) for r in _dense(rows))]
    plane.sections = [(y, z, w, h) for z, y, w, h in rows]
    paint = finish_of(plane, color, plane.under)
    if getattr(color, 'material', 0): paint.material = color.material
    grid(plane, [[(w * cos(2 * pi * i / 20), y + h * sin(2 * pi * i / 20), z) for i in range(20)] for z, y, w, h in rows], paint, around=True)
    for z, y, w, h in (rows[0], rows[-1]):
        d = 1 if z > 0 else -1
        edge = [(w * cos(2 * pi * i / 20), y + h * sin(2 * pi * i / 20), z) for i in range(20)]
        if w > 0.01: plane.put([tuple((p, (0, 0, d)) for p in ((0, y, z), a, b)[::d]) for a, b in zip(edge, edge[1:] + edge[:1])], color)


def wing_piece(plane, s, inner, outer, color, team, section, at):
    """Upper and lower side of a piece of wing or tail plane"""
    n = max(2, int((outer[0] - inner[0]) / 0.07))
    ends = [tuple(a + (b - a) * j / n for a, b in zip(inner, outer)) for j in range(n + 1)]
    for sign, c in ((1, color), (-1, plane.under)):
        rows = [[at(e, k, sign) for e in ends] for k in range(len(section))]
        paint = finish_of(plane, c, c, camouflage=sign > 0 and color is plane.color)
        if getattr(c, 'material', 0): paint.material = c.material
        x, y, z = (np.array(rows).reshape(-1, 3).mean(axis=0)[k] for k in range(3))
        grid(plane, rows, paint if team == PLAIN else color, team, middle=(x, y - sign * 0.05, z))


# --- Marks that lie on the skin

def beside(plane, s, y, z, out=0.0022):
    """On the side of the fuselage"""
    rows = sorted((q, a, w, h) for a, q, w, h in plane.sections)
    a, w, h = (float(np.interp(z, [r[0] for r in rows], [r[i] for r in rows])) for i in (1, 2, 3))
    k = max(-0.98, min(0.98, (y - a) / h))
    return s * (w * (1 - k * k) ** 0.5 + out), y, z


def above(plane, s, x, z, out=0.0022):
    """On top of the wing"""
    for inner, outer, section in plane.panels:
        if inner[0] <= x <= outer[0]:
            q = (x - inner[0]) / max(outer[0] - inner[0], 1e-6)
            _, y, lead, trail, h = (a + (b - a) * q for a, b in zip(inner, outer))
            c = (lead - z) / (lead - trail)
            return s * x, y + h * float(np.interp(c, [k for k, _ in section], [t for _, t in section])) * root(x) + out, z
    return s * x, plane.panels[-1][1][1] + out, z


def root(x): return 1 + 1.5 * np.exp(-(x / 0.115) ** 2)


def disc(plane, place, u, v, r, r0=0.0, team=NATION1, out=0.0022, color=WHITE, count=22):
    """A ring or a disc on the skin. [place]: beside or above."""
    steps = 3
    def at(t, a):
        k = r0 + (r - r0) * t
        return place(u + k * cos(a), v + k * sin(a), out)
    rows = [[at(i / steps, 2 * pi * j / count) for j in range(count + 1)] for i in range(steps + 1)]
    solid = skin(rows, None, False)
    middle = np.array(rows[-1]).mean(axis=0)
    inside = middle * (0, 1, 1) if abs(np.array(rows[-1])[:, 0] - middle[0]).max() < r * 0.6 else middle - (0, 9, 0)
    plane.put(smooth(outward([t for t in solid if len({p for p, _ in t}) == 3], tuple(inside))), color, team)


def roundel(plane, wing, side, r):
    for s in (-1, 1):
        if wing:
            place = lambda x, z, o: above(plane, s, x, z, o)
            disc(plane, place, wing[0], wing[2], r, r * 0.52, NATION1); disc(plane, place, wing[0], wing[2], r * 0.53, 0.0, NATION2)
        if side:
            place, size = (lambda y, z, o: beside(plane, s, y, z, o)), min(r, 0.062)
            disc(plane, place, side[1], side[2], size, size * 0.52, NATION1); disc(plane, place, side[1], side[2], size * 0.53, 0.0, NATION2)


def stripe(plane, x0, x1, team, front=0.03, back=0.97):
    """Across the wing along its chord"""
    for s in (-1, 1):
        rows = []
        for x in (x0, x1):
            edge = next(((a, b) for a, b, _ in plane.panels if a[0] <= x <= b[0]), plane.panels[-1][:2])
            q = (x - edge[0][0]) / (edge[1][0] - edge[0][0])
            lead, trail = (edge[0][i] + (edge[1][i] - edge[0][i]) * q for i in (2, 3))
            rows.append([above(plane, s, x, lead + (trail - lead) * (front + (back - front) * t / 8)) for t in range(9)])
        plane.put(smooth(outward(skin(rows, None, False), (0, -9, 0))), WHITE, team)


def canopy(plane, y, z, w, h, long, frames, pilot=True):
    """Steep windscreen, bubble that runs out behind, thin frames, the pilot's head as a shade in it"""
    def ring(t, count=13, k=1.0):
        """[t]: from the foot of the windscreen (1) to the tail (-1)"""
        q = t * long * (0.92 if t > 0 else 1.22)
        up = max(0.0, 1 - abs(t) ** (1.9 if t > 0 else 1.5)) ** 0.62
        return [(w * k * (0.30 + 0.70 * up) * cos(a) * (up > 0 or 0.4), y - 0.02 + (h + 0.02) * k * up * sin(a), z + q) for a in (pi * i / (count - 1) for i in range(count))]
    ts = (-1.0, -0.85, -0.6, -0.3, 0.0, 0.25, 0.45, 0.65, 0.82, 0.94, 1.0)
    glass = GLASS
    grid(plane, [ring(t) for t in ts], glass, middle=(0, y - 0.03, z))
    bar = scale(plane.color, 0.80)
    for t in ((-0.45, -0.05, 0.38, 0.72) if frames else (0.42,)):
        hoop = ring(t, 13, 1.012)
        for a, b in zip(hoop, hoop[1:]): plane.put(tube(a, b, 0.0036, 0.0036, 4, caps=False), bar)
    if frames:
        for i in (4, 8):
            line = [ring(t, 13, 1.010)[i] for t in (0.38, 0.55, 0.72, 0.94)]
            for a, b in zip(line, line[1:]): plane.put(tube(a, b, 0.0030, 0.0030, 4, caps=False), bar)


def spinner(plane, x, y, z, r, color, team, bone):
    rows = [[(x + r * k * cos(2 * pi * i / 14), y + r * k * sin(2 * pi * i / 14), z + d * r) for i in range(14)] for d, k in ((-0.45, 0.98), (0.1, 1.0), (0.7, 0.90), (1.3, 0.66), (1.75, 0.36), (2.0, 0.04))]
    plane.put(smooth(outward(skin(rows), (x, y, z + r * 0.4))), color, team, bone=bone)


# --- Aircraft that no other is like

def spirit():
    """B-2: one wing of 52 m whose edges run in only four directions, a hump for the crew, saw-toothed intakes and exhausts sunk into the back"""
    dark = (0.235, 0.255, 0.290)
    p = Plane(dark, (), 1.05, scale(dark, 0.85), muzzle=(0, -0.3, 0.1), dive=2)
    slope, tip = 0.65, 1.16
    lead = lambda x: 0.52 - slope * x
    trail = lambda x: float(np.interp(x, (0, 0.20, 0.47, 0.80, 1.10, tip), (-0.43, -0.30, -0.475, -0.26, -0.455, -0.37)))
    spans = sorted({round(float(k), 3) for k in np.concatenate((np.linspace(0, 0.47, 13), np.linspace(0.47, 0.80, 7), np.linspace(0.80, tip, 8), (0.20, 1.10)))})
    chords = (0, 0.02, 0.06, 0.13, 0.22, 0.32, 0.44, 0.58, 0.72, 0.86, 1.0)
    def top(x, z):
        c = (lead(x) - z) / max(lead(x) - trail(x), 1e-6)
        wing = (0.052 - 0.034 * min(1, x / 0.55)) * 2.6 * max(c, 0) ** 0.5 * max(0, 1 - c)
        hump = 0.088 * np.exp(-(x / 0.105) ** 2) * np.exp(-((z - 0.17) / 0.21) ** 2)
        engines = 0.044 * np.exp(-((x - 0.225) / 0.075) ** 4) * np.exp(-((z - 0.02) / 0.19) ** 4)
        return wing + (hump + engines) * min(1, c * 9) * min(1, (1 - c) * 6)
    paint = finish_of(p, dark, scale(dark, 0.85), camouflage=False)
    for s in (-1, 1):
        for sign in (1, -1):
            rows = [[(s * x, sign * (top(x, z) if sign > 0 else 0.55 * (0.052 - 0.034 * min(1, x / 0.55)) * 2.6 * c ** 0.5 * (1 - c)), z) for c in chords for z in (lead(x) + (trail(x) - lead(x)) * c,)] for x in spans]
            grid(p, rows, paint, middle=(s * 0.4, -sign * 9, 0))
        ends = [[(s * tip, sign * (top(tip, z) if sign > 0 else 0.55 * 0.018 * 2.6 * c ** 0.5 * (1 - c)), z) for c in chords for z in (lead(tip) + (trail(tip) - lead(tip)) * c,)] for sign in (1, -1)]
        p.put(outward(skin(ends, None, False), (0, 0, ends[0][5][2])), dark)
    def panel(points, color, team=PLAIN, out=0.0025):
        p.put(outward([flat(*(((q[0]), top(abs(q[0]), q[1]) + out, q[1]) for q in t)) for t in points], (0, -9, 0)), color, team)
    for s in (-1, 1):
        # Windscreen in four panes, intakes with a toothed lip, exhaust troughs, panel lines along the edges
        for a, b in ((0.006, 0.040), (0.046, 0.078)): panel([((s * a, 0.300), (s * b, 0.285), (s * b * 0.92, 0.225)), ((s * a, 0.300), (s * b * 0.92, 0.225), (s * a, 0.232))], GLASS)
        for i in range(3):
            x = 0.155 + 0.050 * i
            panel([((s * x, 0.165), (s * (x + 0.050), 0.165), (s * (x + 0.025), 0.205))], (0.05, 0.05, 0.06)); panel([((s * x, 0.165), (s * (x + 0.050), 0.165), (s * (x + 0.050), 0.140)), ((s * x, 0.165), (s * (x + 0.050), 0.140), (s * x, 0.140))], (0.05, 0.05, 0.06))
        panel([((s * 0.165, -0.150), (s * 0.290, -0.150), (s * 0.290, -0.300)), ((s * 0.165, -0.150), (s * 0.290, -0.300), (s * 0.165, -0.265))], (0.10, 0.10, 0.11))
        for a, b in (((0.02, -0.33), (0.20, -0.215)), ((0.20, -0.215), (0.47, -0.395)), ((0.47, -0.395), (0.80, -0.185)), ((0.80, -0.185), (1.08, -0.370)), ((0.10, 0.36), (1.10, -0.29))):
            pts = [(s * (a[0] + (b[0] - a[0]) * t), a[1] + (b[1] - a[1]) * t) for t in np.linspace(0, 1, 7)]
            for q, w in zip(pts, pts[1:]): p.put(tube((q[0], top(abs(q[0]), q[1]) + 0.0008, q[1]), (w[0], top(abs(w[0]), w[1]) + 0.0008, w[1]), 0.0022, 0.0022, 3, caps=False), scale(dark, 0.72))
        panel([((s * 0.96, -0.200), (s * 1.06, -0.265), (s * 1.06, -0.385)), ((s * 0.96, -0.200), (s * 1.06, -0.385), (s * 0.96, -0.320))], WHITE, NATION1)
        for r, team, out in ((0.062, NATION1, 0.0030), (0.034, NATION2, 0.0042)):
            ring = [(s * 0.58 + r * cos(2 * pi * i / 22), -0.06 + r * sin(2 * pi * i / 22)) for i in range(22)]
            panel([((s * 0.58, -0.06), a, b) for a, b in zip(ring, ring[1:] + ring[:1])], WHITE, team, out)
    p.bombs([(-0.10, -0.14, 0.20), (0.10, -0.14, 0.10), (0.0, -0.20, 0.28), (0.0, -0.26, 0.02)])
    return p.finish()


def _missile():
    from figure import Figure
    from rigs import MISSILE
    f = Figure(MISSILE, 1.0)
    f.broadside, f.painted = True, PAINT
    return f


def cruise_missile():
    """Tomahawk: a plain tube with two straight wings out of slots in its middle, an intake below, a small jet at the end"""
    from figure import WHOLE
    f = _missile()
    grey = (0.80, 0.81, 0.80)
    put = lambda solid, color=grey, team=PLAIN: f.put('plane', moved(solid, translation((0, 0.75, 0))), color, team)
    def turned(rows, n=20): return smooth(outward(skin([[(r * cos(2 * pi * i / n), r * sin(2 * pi * i / n), z) for i in range(n)] for z, r in rows]), (0, 0, 0)))
    put(turned([(-0.72, 0.050), (-0.66, 0.066), (-0.54, 0.080), (-0.40, 0.084), (0.56, 0.084)])); put(turned([(0.56, 0.0842), (0.66, 0.078), (0.74, 0.063), (0.80, 0.040), (0.835, 0.004)]), (0.55, 0.57, 0.56))
    for z in (-0.36, -0.08, 0.26, 0.55): put(tube((0, 0, z), (0, 0, z + 0.005), 0.0850, 0.0850, 20, caps=False), scale(grey, 0.6))
    for z, w, team in ((0.10, 0.085, NATION1), (0.20, 0.030, NATION2)): put(tube((0, 0, z), (0, 0, z + w), 0.0855, 0.0855, 20, caps=False), WHITE, team)
    for s in (-1, 1):
        wing = [(s * 0.07, 0.075), (s * 0.44, 0.055), (s * 0.44, -0.030), (s * 0.07, -0.045)]
        rows = [[(x, 0.0, zl), (x, 0.010 * k, zl * 0.6 + zt * 0.4), (x, 0.0, zt), (x, -0.010 * k, zl * 0.6 + zt * 0.4)] for x, zl, zt, k in ((s * 0.07, 0.075, -0.045, 1.0), (s * 0.44, 0.055, -0.030, 0.6))]
        put(outward(skin(rows), (s * 0.25, 0, 0.02)), scale(grey, 0.92)); put(box((s * 0.083, 0, 0.015), 0.012, 0.014, 0.17), scale(grey, 0.5))
    for k in range(4):
        rows = [[(d * 0.006, 0.060, -0.52), (d * 0.006, 0.060, -0.64), (d * 0.003, 0.205, -0.655), (d * 0.003, 0.205, -0.605)] for d in (-1, 1)]
        put(moved(outward(skin(rows), (0, 0.13, -0.6)), rotation(0, 0, 90 * k)), WHITE if k % 2 else scale(grey, 0.92), NATION1 if k % 2 else PLAIN)
    # Scoop below, tail pipe
    put(outward(skin([[(-0.040, -0.070, -0.16), (0.040, -0.070, -0.16), (0.034, -0.128, -0.17), (-0.034, -0.128, -0.17)], [(-0.040, -0.070, -0.38), (0.040, -0.070, -0.38), (0.022, -0.088, -0.36), (-0.022, -0.088, -0.36)]]), (0, -0.09, -0.27)), scale(grey, 0.88)); put(box((0, -0.099, -0.158), 0.058, 0.044, 0.004), DARK)
    put(tube((0, 0, -0.70), (0, 0, -0.745), 0.042, 0.036, 16), GUNMETAL); put(tube((0, 0, -0.745), (0, 0, -0.90), 0.030, 0.0, 9), guns.FIRE)
    return f, WHOLE


def ballistic_missile():
    """Minuteman: three stages, each narrower than the one below it, a dark green-black nose cone; upright on its stand"""
    from figure import WHOLE
    f = _missile()
    white = (0.86, 0.87, 0.86)
    at = multiply(translation((0, 0.75, 0)), rotation(-90, 0, 0))
    put = lambda solid, color=white, team=PLAIN: f.put('plane', moved(solid, at), color, team)
    def turned(rows, n=24): return smooth(outward(skin([[(r * cos(2 * pi * i / n), r * sin(2 * pi * i / n), z) for i in range(n)] for z, r in rows], caps=False), (0, 0, (rows[0][0] + rows[-1][0]) / 2)))
    put(turned([(-0.62, 0.150), (0.02, 0.150)])); put(turned([(0.02, 0.150), (0.10, 0.118)]), (0.42, 0.45, 0.42)); put(turned([(0.10, 0.118), (0.48, 0.118)])); put(turned([(0.48, 0.118), (0.54, 0.102)]), (0.42, 0.45, 0.42)); put(turned([(0.54, 0.102), (0.80, 0.102)]))
    put(turned([(0.80, 0.102), (0.84, 0.110), (0.90, 0.108), (1.02, 0.078), (1.12, 0.042), (1.18, 0.012), (1.19, 0.001)]), (0.17, 0.20, 0.18))
    for z, r in ((-0.60, 0.1512), (-0.30, 0.1512), (0.0, 0.1512), (0.12, 0.1192), (0.46, 0.1192), (0.56, 0.1032), (0.78, 0.1032)): put(tube((0, 0, z), (0, 0, z + 0.007), r, r, 24, caps=False), scale(white, 0.55))
    for z, w, r, team in ((-0.20, 0.11, 0.1514, NATION1), (0.24, 0.09, 0.1194, NATION1), (0.36, 0.035, 0.1194, NATION2)): put(tube((0, 0, z), (0, 0, z + w), r, r, 24, caps=False), WHITE, team)
    # Cable duct up the side, four nozzles in their skirt
    put(box((0, 0.153, -0.22), 0.024, 0.014, 0.72), scale(white, 0.82)); put(box((0, 0.120, 0.30), 0.020, 0.012, 0.32), scale(white, 0.82)); put(tube((0, 0, -0.62), (0, 0, -0.625), 0.148, 0.148, 24), (0.20, 0.20, 0.20))
    for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)): put(tube((x * 0.066, y * 0.066, -0.61), (x * 0.070, y * 0.070, -0.70), 0.030, 0.050, 14, caps=False), GUNMETAL); put(tube((x * 0.069, y * 0.069, -0.695), (x * 0.070, y * 0.070, -0.699), 0.044, 0.044, 12), DARK)
    # The stand it is fired from
    for k in range(4): put(moved(box((0.155, 0, -0.665), 0.035, 0.040, 0.12), rotation(0, 0, 90 * k + 45)), (0.36, 0.37, 0.33)); put(moved(tube((0.165, 0, -0.62), (0.250, 0, -0.738), 0.014, 0.018, 8), rotation(0, 0, 90 * k + 45)), (0.36, 0.37, 0.33))
    put(tube((0, 0, -0.735), (0, 0, -0.750), 0.285, 0.300, 8), (0.42, 0.42, 0.39))
    return f, WHOLE

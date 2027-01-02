"""
How men in armour stand, march, strike, fend off, rest and fall with a sword for two hands. References: docs/ios-port/units/refs/Longswordsman.md (Fiore 1410, Talhoffer 1467).
The origin is the cross; the blade's edges look up and down.
"""
import math
from drills import Drill, Free, On, Pose, all_actions, falling, going, sitting, struck

TIP = 0.93 * 1.08      # of the blade, from the cross
FRONT, BACK = -0.062, -0.185  # right hand behind the cross, left hand at the pommel


GRIP = {"back": BACK, "tip": TIP, "plant": (-0.145, -0.205)}  # of the sword in use, see actions()


def hands(right=(-0.55, -0.45, -0.35), left=(0.50, -0.55, -0.20)): return dict(right=On(FRONT, pole=right, slide=0.02), left=On(GRIP["back"], pole=left, slide=0.02))


def planted(breath=0.0, look=(2, 0, 0), sway=0.0, low=0.0):
    """The point on the ground between his feet, both hands on the pommel"""
    return Pose(hips=(0, sway * 4, sway), trunk=(5 - 2.2 * breath + 2 * low, sway * 8, 0), look=(look[0] - 2, look[1], look[2]), sink=0.030, aside=sway * 0.025, ahead=0.0, R=(0.150, -0.010, 26, 0, 0), L=(0.155, 0.030, 24, 0, 0),
                at=(0.0, min(GRIP["tip"] + 0.010, 1.13), 0.345), way=(0.0, -1, 0.055), top=(0, 0, 1), right=On(GRIP["plant"][0], flip=True, pole=(-0.62, -0.28, -0.20)), left=On(GRIP["plant"][1], flip=True, pole=(0.62, -0.26, -0.20)))


def shouldered(breath=0.0, look=(0, 8, 0), sway=0.0, arm=None, nod=0.0):
    """The blade on the right shoulder, the hand low before the hip, the other arm free"""
    way = (-0.02, 0.70 + 0.02 * nod, -0.71)
    hand = (-0.245, 1.090 + 0.007 * breath, 0.310)
    return Pose(hips=(-2, 8, 4), trunk=(1 - 2 * breath, 2 + sway * 10, -5), look=(look[0], look[1], look[2] + 2), sink=0.032, aside=-0.045 + sway * 0.05, ahead=0.0, R=(0.090, -0.030, 16, 0, 0), L=(0.170, 0.105, 32, 0, 0),
                at=tuple(h - w * FRONT for h, w in zip(hand, way)), way=way, top=(0.05, 0.72, 0.70), right=On(FRONT, pole=(-0.45, -0.72, -0.25)), left=arm or Free((0.225, 1.010 + 0.006 * breath, 0.080), (-0.75, 0.15, 0.62), pole=(0.60, -0.02, -0.42)))


def plough(breath=0.0, look=(0, 0, 0), sway=0.0, up=0.0):
    """Pflug: the hilt at the right hip, the point at the other's face, the left foot ahead"""
    return Pose(hips=(3, -30 + sway * 4, 0), trunk=(8 - 2 * breath, -12 + sway * 8, 0), look=(look[0] - 5, look[1] + 40, look[2]), sink=0.090, aside=sway * 0.03, ahead=0.0, R=(0.140, -0.220, 50, 0, 0), L=(0.115, 0.215, 8, 0, 0),
                at=(-0.165 + 0.03 * sway, 1.065 + 0.008 * breath + 0.10 * up, 0.400), way=(0.10, 0.50 + 0.25 * up, 0.86), top=(-0.05, 0.86, -0.50), **hands())


def roof(more=0.0, turn=0.0):
    """Vom Tag: the hilt beside the right shoulder, the blade up and back"""
    return Pose(hips=(-1, -36 + turn, 0), trunk=(0 - 4 * more, -22 + turn - 6 * more, -5), look=(2, 54 - turn, 3), sink=0.075, aside=-0.015, ahead=-0.030 - 0.03 * more, R=(0.140, -0.220, 52, 0, 0), L=(0.110, 0.220, 6, 0, 0),
                at=(-0.215, 1.455 + 0.05 * more, 0.060 - 0.05 * more), way=(-0.10, 0.86 - 0.25 * more, -0.46 - 0.30 * more), top=(0.05, 0.45, 0.89), **hands(right=(-0.60, -0.25, -0.35), left=(0.35, -0.65, 0.10)))


def idles():
    a, s, g = planted, shouldered, plough
    chin = Free((0.050, 1.520, 0.220), (-0.55, 0.75, 0.10), pole=(0.55, -0.70, 0.05))
    return dict(
        idle=(9.4, [(0.0, a()), (1.3, a(breath=1)), (2.6, a(look=(1, 28, 2), sway=0.4)), (3.8, a(breath=0.8, look=(0, 34, 2), sway=0.5)), (5.0, a(look=(14, 4, 0), low=0.6)), (6.1, a(breath=0.7, look=(15, 2, 0), low=0.8)), (7.3, a(look=(1, -28, -2), sway=-0.5)), (8.4, a(breath=1, look=(2, -12, 0))), (9.4, a())]),
        idle2=(9.8, [(0.0, s()), (1.2, s(breath=1)), (2.4, s(look=(0, 30, 2), sway=0.5)), (3.6, s(breath=0.8, look=(-1, 34, 2), sway=0.6)), (4.5, s(nod=1, look=(3, 10, 0))), (4.9, s(nod=-0.5, look=(4, 8, 0))), (6.0, s(look=(5, 2, 0), arm=chin)), (6.8, s(look=(6, 2, 0), arm=chin, breath=0.6)), (7.9, s(look=(1, -26, -2), sway=-0.5)), (8.9, s(breath=1, look=(1, -10, 0))), (9.8, s())]),
        idle3=(8.8, [(0.0, g()), (1.0, g(breath=1)), (1.9, g(look=(0, 14, 0), sway=0.5)), (3.0, g(breath=0.8, look=(0, 20, 0), sway=0.7)), (3.8, g(up=0.5, sway=0.2)), (4.5, g(up=0.1)), (5.5, g(breath=0.9, look=(0, -18, 0), sway=-0.6)), (6.6, g(look=(2, -22, 0), sway=-0.7)), (7.6, g(breath=0.8, up=0.3)), (8.8, g())]))


def march(k):
    def moved(t, p):
        a = 2 * math.pi * t
        c, b = math.cos(a), math.cos(2 * a - 0.8)
        x, y, z = p.at
        u, v, w = p.way
        p = p.but(at=(x, y + 0.010 * b, z), way=(u, v + 0.03 * b, w))
        if k == 2: return p
        return p.but(left=Free((0.325 - 0.03 * max(0, c), 0.900 + 0.060 * abs(c), 0.085 + 0.210 * c), (-0.05, 0.15 + 0.35 * c, 1), pole=(0.40, 0.05, -0.55)))
    if k == 2:  # both hands on it, across the body
        carry = plough().but(hips=(1, -4, 0), trunk=(5, -6, 0), look=(-2, 8, 0), at=(-0.120, 1.030, 0.290), way=(0.40, 0.83, 0.20), top=(-0.3, 0.2, 0.9))
    else: carry = shouldered(look=((0, 4, 0), (1, -4, 0))[k])
    return going(carry, 0.92, moved=moved, sink=0.045, lean=6.0, sway=5.0, step=0.54)


def stroke():
    """
    Zornhau: from the right shoulder, the step of the rear foot and the hips first, then the hands out and down, the blade last; the edge arrives at 0.42 s at the height of a shoulder and is through to the left knee.
    """
    def out(p):  # hands go forward first
        return Pose(hips=(5, -8, 0), trunk=(6, -6, 0), look=(2, 16, 0), sink=0.105, aside=0.0, ahead=0.060, R=(0.130, -0.060, 24, 0.075, 18), L=(0.115, 0.215, 8, 0, 0), at=(-0.095, 1.480, 0.330), way=(-0.06, 0.96, -0.10 + 0.25 * p), top=(0, 0.1, 1), **hands(right=(-0.55, -0.35, -0.25)))
    hit = Pose(hips=(9, 16, 0), trunk=(17, 12, 4), look=(-8, -18, 0), sink=0.140, aside=0.020, ahead=0.170, R=(0.110, 0.335, 10, 0, 0), L=(0.125, -0.100, 34, 0.030, 20), at=(0.020, 1.240, 0.560), way=(0.03, 0.14, 0.99), top=(0.12, 0.98, 0), **hands())
    through = Pose(hips=(14, 26, 0), trunk=(26, 20, 6), look=(-16, -32, 0), sink=0.165, aside=0.030, ahead=0.175, R=(0.110, 0.335, 10, 0, 0), L=(0.125, -0.110, 36, 0.045, 28), at=(0.140, 0.900, 0.490), way=(0.35, -0.62, 0.70), top=(0.45, 0.60, 0.5), **hands())
    back = Pose(hips=(5, 2, 0), trunk=(12, 2, 0), look=(-4, 6, 0), sink=0.110, aside=0.0, ahead=0.060, R=(0.130, 0.060, 30, 0.035, 8), L=(0.115, 0.110, 14, 0, 0), at=(0.000, 1.040, 0.440), way=(0.16, 0.34, 0.90), top=(0, 0.95, -0.3), **hands())
    return 0.9, [(0.0, plough()), (0.15, roof()), (0.23, roof(more=1.0)), (0.33, out(0.0)), (0.42, hit), (0.50, through), (0.58, through.plus(at=(0.01, -0.02, 0))), (0.67, back.but(at=(0.090, 0.980, 0.500), way=(0.02, 0.22, 0.97))), (0.78, back), (0.9, plough())]


def knelt():
    """Dug in: on his right knee, the sword planted before him, both hands on its hilt; he looks out past it and raises it a little when something stirs"""
    def low(breath=0.0, turn=0.0, up=0.0):
        high = min(GRIP["tip"] + 0.010, 1.06)
        return Pose(hips=(4, -10, 0), trunk=(8 - 2 * breath, -4 + turn * 0.4, 0), look=(-4, 12 + turn, 0), sink=0.435 - 0.006 * breath, aside=0.0, ahead=-0.04, R=(0.125, -0.395, 24, 0.080, 54), L=(0.140, 0.225, 12, 0, 0),
                    at=(-0.020, high + 0.05 * up, 0.400 - 0.02 * up), way=(0.0, -1, 0.05 + 0.10 * up), top=(0, 0, 1), right=On(FRONT, flip=True, pole=(-0.62, -0.28, -0.10)), left=On(GRIP["plant"][0], flip=True, pole=(0.62, -0.26, -0.10)))
    return 6.0, [(0.0, low()), (1.2, low(breath=1)), (2.2, low(turn=-22)), (3.4, low(turn=-26, breath=0.8, up=0.5)), (4.4, low(turn=18)), (5.2, low(turn=16, breath=0.8)), (6.0, low())]


def actions(poser, drop, back=BACK, tip=TIP, plant=(-0.145, -0.205)):
    """[back]: where the left hand is, [tip]: of the blade, [plant]: both hands when the point is on the ground"""
    GRIP.update(back=back, tip=tip, plant=plant)
    d = Drill(poser, drop)
    d.fists = False
    k = lambda **a: sitting(at=(-0.020, GRIP["tip"] * 0.58, 0.190), way=(0.0, -0.58, 0.815), top=(0, 0.815, 0.58), right=On(FRONT, flip=True, pole=(-0.55, -0.25, -0.2)), left=On(GRIP["plant"][0], flip=True, pole=(0.55, -0.25, -0.2)), **a)
    rest = 7.0, [(0.0, k()), (1.5, k(breath=1)), (3.0, k(nod=0.7)), (4.2, k(nod=1, breath=0.6)), (5.0, k(nod=0.1)), (6.0, k(breath=1)), (7.0, k())]
    return all_actions(d, {**idles(), 'walk': march(0), 'walk2': march(1), 'walk3': march(2), 'attack': stroke(), 'hit': struck(plough()), 'die': falling(plough()), 'guard': knelt(), 'rest': rest})

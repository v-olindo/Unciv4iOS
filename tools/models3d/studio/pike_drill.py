"""
How pikemen stand, march, charge, brace against horse, sit and fall. References: docs/ios-port/units/refs/Pikeman.md.
The pike's origin is [BUTT] metres from its foot; hands are measured from there.
"""
import math
from drills import Drill, Free, On, Pose, all_actions, going

BUTT = 1.25
HOLD = {'high': True}  # level with the shoulder, as in Europe, or at the hip


def through(a, b, hand, from_butt):
    """(at, way) of a pike that runs from [a] towards [b], with what is [from_butt] metres from its foot at [hand] = share of the way between them"""
    way = [q - p for p, q in zip(a, b)]
    n = math.sqrt(sum(x * x for x in way))
    way = tuple(x / n for x in way)
    spot = tuple(p + (q - p) * hand for p, q in zip(a, b))
    return tuple(s + w * (BUTT - from_butt) for s, w in zip(spot, way)), way


def ordered(breath=0.0, look=(2, 6, 0), sway=0.0, tip=0.0, left=None, twist=0.0):
    """The pike upright beside the right foot, held at the height of the shoulder, the other hand on the hip"""
    return Pose(hips=(-2, 6 + sway * 4, 2.5), trunk=(1 - 2.4 * breath, 2 + twist + sway * 8, -4), look=(look[0] + 1.2 * breath, look[1], look[2]), sink=0.026, aside=-0.030 + sway * 0.03, ahead=0.0,
                R=(0.085, -0.020, 16, 0, 0), L=(0.155, 0.095, 30, 0, 0), at=(-0.315 + 0.02 * sway, BUTT, 0.20 + 0.01 * sway), way=(0.015 + 0.02 * tip, 1, -0.012 + 0.03 * tip), top=(0, 0, 1),
                right=On(0.055 + 0.004 * breath, pole=(-0.50, -0.55, -0.12)), left=left or Free((0.215, 1.015 + 0.006 * breath, 0.075), (-0.75, 0.15, 0.62), pole=(0.60, -0.02, -0.42)))


def leaning(breath=0.0, look=(4, -10, 0), sway=0.0, low=0.0):
    """Both hands around it, his weight on it and on one leg"""
    return Pose(hips=(3, -12, -4), trunk=(9 - 2 * breath + 3 * low, -6 + sway * 8, 6), look=(look[0] - 4, look[1] + 10, look[2] - 3), sink=0.040, aside=0.045 + sway * 0.03, ahead=-0.015,
                R=(0.190, 0.085, 34, 0, 0), L=(0.085, -0.035, 12, 0, 0), at=(0.020, BUTT - 0.005, 0.340 + 0.006 * sway), way=(-0.030 + 0.02 * sway, 1, -0.085), top=(0, 0, 1),
                right=On(0.155 + 0.006 * breath, pole=(-0.62, -0.42, -0.10)), left=On(0.020 + 0.006 * breath, pole=(0.62, -0.50, -0.10)))


def sloped(breath=0.0, look=(0, 0, 0), sway=0.0, nod=0.0, arm=None, steep=0.0):
    """Shouldered: the foot of the pike low in front, its point high behind, the right hand under it"""
    at, way = through((-0.215, 1.045 + 0.01 * breath, 0.400), (-0.185, 1.520 + 0.008 * breath, 0.010 - 0.02 * steep), 0.0, 0.52)
    way = (way[0], way[1] + 0.02 * nod + 0.15 * steep, way[2])
    return Pose(hips=(-1, 2, 0), trunk=(0 - 2 * breath, 0 + sway * 10, 0), look=look, sink=0.030, aside=sway * 0.03, ahead=0.0, R=(0.085, -0.045, 12, 0, 0), L=(0.110, 0.085, 20, 0, 0), at=at, way=way, top=(0, 1, 0),
                right=On(0.52 - BUTT, pole=(-0.42, -0.70, -0.30)), left=arm or Free((0.325, 0.845 + 0.006 * breath, 0.065), (-0.05, 0.10, 1), pole=(0.40, 0.05, -0.55)))


def charged(push=0.0, breath=0.0, dip=0.0, look=(0, 0, 0), high=0.0, turn=0.0):
    """Level below the shoulder, side on: the right hand behind at the shoulder, the left one ahead under the shaft. [push]: 0 drawn back, 1 thrust home"""
    p = push
    if HOLD['high']:  # the heel of the right hand on the butt, its arm stretched back, the left fist in front of the chin with its elbow at the body, 88 cm between them (de Gheyn, plates 14 and 19)
        back = (-0.300 + 0.045 * p, 1.440 - 0.045 * p + 0.20 * max(0.0, 0.30 - p) + high, -0.250 + 0.330 * p)
        front = (-0.215 + 0.030 * p, 1.380 + 0.005 * p + high - dip, 0.560 + 0.060 * p)
    else:  # the rear hand at the right hip, the front one loose as a ring (Ji xiao xin shu)
        # A forearm cannot lie along what its fist holds: the rear arm hangs almost straight down to the hip, and the shaft rises from there
        back = (-0.380 + 0.020 * p, 0.900 - 0.080 * p + high, -0.340 + 0.260 * p)
        front = (-0.220 + 0.020 * p, 1.020 + high - dip, 0.640 + 0.060 * p)
    at, way = through(back, front, 0.0, 0.34)
    return Pose(hips=(4 + 7 * p, -46 + 20 * p + turn, 0), trunk=(6 + 7 * p - 2 * breath, -16 + 16 * p, 2), look=(-6 - 8 * p + look[0], 60 - 34 * p + look[1] - turn, -2 + look[2]), sink=0.095 + 0.065 * p, aside=0.010, ahead=-0.050 + 0.155 * p,
                R=(0.135, -0.300, 62 - 14 * p, 0.045 * max(0, p - 0.4), 26 * max(0, p - 0.4)), L=(0.100, 0.215 + 0.135 * p, 4, 0, 0), at=at, way=way, top=(0, 1, 0), right=On(0.34 - BUTT, pole=(-0.45, 0.10 - 0.3 * p, -0.50)),
                left=On(0.34 - BUTT + 0.80 - 0.20 * p, pole=(0.42, -0.72, -0.05)))


def idles():
    o, l, s = ordered, leaning, sloped
    beard = Free((0.055, 1.515, 0.215), (-0.55, 0.75, 0.10), pole=(0.55, -0.70, 0.05))
    return dict(
        idle=(9.0, [(0.0, o()), (1.2, o(breath=1)), (2.4, o(look=(1, 26, 2), sway=0.3)), (3.5, o(breath=0.9, look=(0, 32, 2), sway=0.4)), (4.6, o(look=(3, -18, -1), sway=-0.3, tip=0.3)), (5.7, o(breath=1, look=(4, -24, -1), sway=-0.4, tip=0.4)), (6.8, o(look=(12, -4, 0))), (7.9, o(breath=0.8, look=(6, 2, 0))), (9.0, o())]),
        idle2=(10.4, [(0.0, l()), (1.3, l(breath=1)), (2.6, l(look=(2, 18, 2), sway=0.5)), (3.8, l(breath=0.8, look=(2, 24, 3), sway=0.6)), (5.2, l(look=(16, -6, 0), low=0.8)), (6.4, l(breath=0.8, look=(18, -8, 0), low=1)), (7.8, l(look=(0, -26, -2), sway=-0.4)), (9.1, l(breath=1, look=(3, -14, 0))), (10.4, l())]),
        idle3=(9.6, [(0.0, s()), (1.2, s(breath=1, look=(1, 8, 0))), (2.3, s(look=(0, 30, 2), sway=0.5)), (3.4, s(breath=0.8, look=(-2, 34, 2), sway=0.6, nod=1)), (4.5, s(look=(4, 6, 0), arm=beard)), (5.2, s(look=(6, 4, 0), arm=beard, breath=0.7)), (6.2, s(look=(3, -10, 0), nod=-1)), (7.4, s(breath=1, look=(0, -28, -2), sway=-0.5)), (8.6, s(look=(2, -12, 0), sway=-0.2)), (9.6, s())]))


def march(k):
    def moved(t, p):
        """The pike nods at every step, the free arm swings against the leg"""
        a = 2 * math.pi * t
        c, b = math.cos(a), math.cos(2 * a - 0.8)
        swing = Free((0.315 - 0.03 * max(0, c), 0.880 + 0.055 * abs(c), 0.085 + 0.190 * c), (-0.05, 0.10 + 0.35 * c, 1), pole=(0.40, 0.05, -0.55))
        x, y, z = p.at
        u, v, w = p.way
        return p.but(at=(x, y + 0.008 * b, z), way=(u + 0.004 * c, v + 0.022 * b, w), left=swing)
    return going(sloped(steep=(0.0, 0.5, 0.25)[k], look=((0, 0, 0), (2, 6, 1), (1, -5, 0))[k]), 1.04, moved=moved, sink=0.030)


def thrust():
    """From the charge: back onto the rear foot, a step in with the whole weight behind it, held, and out again. The point arrives at 0.42 s"""
    c = charged
    return 0.9, [(0.0, c(0.30)), (0.16, c(-0.25, dip=-0.01)), (0.24, c(-0.32, dip=-0.01)), (0.42, c(1.0)), (0.52, c(1.06, dip=0.012)), (0.62, c(0.92, dip=-0.02)), (0.78, c(0.45)), (0.9, c(0.30))]


def flinch():
    c = charged(0.30)
    struck = c.plus(hips=(-10, -6, 4), trunk=(-16, -6, 7), look=(16, 4, -9), sink=0.012, aside=-0.035, ahead=-0.085, at=(-0.02, 0.13, -0.05), way=(0.0, 0.10, 0.0))
    return 0.5, [(0.0, c), (0.11, struck), (0.21, struck), (0.5, c)]


def fall():
    """He is hit, goes back a step that does not hold him, sinks onto his knees and over onto his side. The pike topples away from him"""
    c = charged(0.30)
    reel = Pose(hips=(-10, -18, 3), trunk=(-15, -16, 8), look=(20, 20, -12), sink=0.10, aside=-0.02, ahead=-0.13, R=(0.150, -0.330, 40, 0, 0), L=(0.120, 0.130, 10, 0.02, -10), at=(0.06, 1.50, 0.62), way=(0.16, 0.42, 0.88), top=(0, 1, 0),
                right=Free((-0.400, 1.240, 0.100), (0.1, 0.5, 0.8)), left=On(-0.27, pole=(0.5, -0.6, -0.1)))
    knees = Pose(hips=(16, 6, 4), trunk=(28, 6, 6), look=(20, 0, -8), sink=0.465, aside=-0.01, ahead=-0.140, R=(0.120, -0.440, 8, 0.055, 62), L=(0.120, -0.380, 10, 0.055, 60), at=(0.12, 0.62, 1.35), way=(0.20, 0.12, 0.97), top=(0, 1, 0),
                 right=Free((-0.330, 0.560, 0.240), (0.1, 0.2, 1)), left=Free((0.340, 0.560, 0.260), (0, 0.3, 1)))
    lying = Pose(hips=(64, 22, -46), trunk=(8, 10, -14), look=(12, 14, -16), sink=0.800, aside=-0.10, ahead=0.07, R=(0.140, -0.560, 20, -0.010, 70), L=(-0.020, -0.480, 10, 0.015, 66), at=(0.10, 0.030, 1.75), way=(0.20, 0.0, 0.98), top=(0, 1, 0),
                 right=Free((-0.470, 0.090, 0.560), (0.3, 0.1, 1), pole=(-0.4, 0.5, 0.2)), left=Free((0.300, 0.200, 0.600), (0.2, 0.2, 1), pole=(0.5, 0.4, -0.2)))
    return 1.2, [(0.0, c), (0.16, reel), (0.50, knees), (0.62, knees), (0.90, lying), (1.02, lying.plus(sink=0.012)), (1.2, lying.plus(sink=0.012))]


def braced():
    """Against horse: low behind the pike, its foot held by his own right foot, its point as high as a horse's chest; the right hand on the hilt"""
    def low(breath=0.0, turn=0.0, dip=0.0):
        foot, hand = (-0.095, 0.045, -0.330), (0.075, 0.765 + 0.008 * breath, 0.330)
        at, way = through(foot, hand, 0.0, 0.02)
        return Pose(hips=(14, -30, 0), trunk=(22 - 2 * breath, -12 + turn * 0.3, 0), look=(-22, 40 + turn, 0), sink=0.300 - 0.006 * breath, aside=0.0, ahead=0.045, R=(0.120, -0.325, 62, 0, 0), L=(0.125, 0.330, 6, 0, 0), at=at, way=(way[0], way[1] - 0.01 * dip, way[2]), top=(0, 1, 0),
                    left=On(0.02 - BUTT + 0.995, pole=(0.55, -0.50, -0.15)), right=On(0.02 - BUTT + 0.58, pole=(-0.50, -0.20, -0.55)))
    return 6.0, [(0.0, low()), (1.2, low(breath=1)), (2.3, low(turn=-16)), (3.5, low(turn=-20, breath=0.8, dip=1)), (4.5, low(turn=14)), (5.3, low(turn=12, breath=0.8)), (6.0, low())]


def levelled():
    """Against horse in a long coat, in which nobody can set a pike against his foot: deep in the knees, the shaft level at the hip, the point as high as a horse's chest"""
    def low(breath=0.0, turn=0.0, dip=0.0):
        return charged(0.45, breath=breath, dip=-0.045 + 0.02 * dip, turn=0.3 * turn, look=(-4, turn, 0), high=-0.02).plus(sink=0.075 - 0.006 * breath, trunk=(4, 0, 0), look=(-4, 0, 0))
    return 6.0, [(0.0, low()), (1.2, low(breath=1)), (2.3, low(turn=-14)), (3.5, low(turn=-18, breath=0.8, dip=1)), (4.5, low(turn=12)), (5.3, low(turn=10, breath=0.8)), (6.0, low())]


def resting():
    """On the ground, the pike against his shoulder"""
    def sit(breath=0.0, nod=0.0):
        return Pose(hips=(-22, 6, 0), trunk=(34 - 3 * breath + 5 * nod, 4, 3), look=(8 + 16 * nod, -6, 4), sink=0.800, aside=0.0, ahead=-0.16, R=(0.170, 0.340, 14, 0, 0), L=(0.190, 0.250, 20, 0, 0), at=(-0.215, 1.245, 0.230), way=(-0.02, 1, -0.225), top=(0, 0, 1),
                    right=On(-0.56, pole=(-0.55, -0.15, -0.30)), left=Free((0.290, 0.440, 0.330), (-0.9, 0.1, 0.35), pole=(0.5, -0.05, -0.4)))
    return 7.0, [(0.0, sit()), (1.5, sit(breath=1)), (3.0, sit(nod=0.7)), (4.2, sit(nod=1, breath=0.6)), (5.0, sit(nod=0.1)), (6.0, sit(breath=1)), (7.0, sit())]


def actions(poser, drop, high=True):
    HOLD['high'] = high
    return all_actions(Drill(poser, drop), {**idles(), 'walk': march(0), 'walk2': march(1), 'walk3': march(2), 'attack': thrust(), 'hit': flinch(), 'guard': braced() if high else levelled(), 'rest': resting(), 'die': fall()})

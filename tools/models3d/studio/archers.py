"""
How archers stand, wait, run, draw and loose, flinch and fall. The bow is in the left hand; its string and its arrow are pulls of the poser, see archer.py.
Places in metres (aside, up, ahead); the right hand is at negative x.
"""
import math
from fighters import _stride

# The bow lies in the left hand so that [shaft] is its upper limb and [knuckles] is where it shoots


def nocked(p, breath=0.0, look=(4, 0, 0), sway=0.0, drawn=0.0, raised=0.0):
    """Arrow on the string, the bow held low across the body, ready to be raised"""
    p.body(hips=(2, -34, 0), trunk=(5 - 2 * breath, -18 + sway * 14, 0), look=(look[0] - 2, look[1] + 44, look[2]), sink=0.045 - 0.006 * breath, aside=sway * 0.04, ahead=0.0)
    p.foot('R', 0.140, -0.170, out=52)
    p.foot('L', 0.100, 0.150, out=8)
    p.hand('L', (0.055 + 0.02 * sway, 1.035 + 0.010 * breath + raised, 0.335), (0.62, 0.72, 0.05), (0.38, -0.34, 1), pole=(0.55, -0.35, -0.45))
    p.hand('R', (-0.145 + 0.02 * sway, 1.085 + 0.010 * breath + raised, 0.160), (0.25, 0.95, 0.10), (0.30, -0.10, 1), pole=(-0.65, -0.25, -0.20))
    p.pull('string', 1.0)
    p.pull('shot', 0.0)


def leaning(p, breath=0.0, look=(3, 20, 2), sway=0.0, scratch=0.0):
    """The bow upright before him, weight on one leg"""
    p.body(hips=(-2, 10, 5), trunk=(2 - 2 * breath, 4 + sway * 10, -6), look=look, sink=0.030, aside=-0.05 + sway * 0.06)
    p.foot('R', 0.085, -0.020, out=18)
    p.foot('L', 0.175, 0.115, out=32)
    p.hand('L', (0.275, 1.130 + 0.006 * breath, 0.330), (0.10, 1, -0.12), (0.10, 0.02, 1), pole=(0.35, -0.55, -0.30))
    k = scratch
    p.hand('R', (-0.290 + 0.09 * k, 1.000 + 0.43 * k + 0.008 * breath, 0.120 + 0.13 * k), pole=(-0.55, -0.10, -0.40), wrist=(8, 6, 10 - 30 * k))


def watching(p, breath=0.0, look=(0, -20, 0), sway=0.0, shade=0.0, flex=0.0):
    """The bow hangs from a loose arm; now and then a hand goes up against the light"""
    p.body(hips=(-3, -8, -4), trunk=(0 - 2 * breath, -4 + sway * 12, 5), look=look, sink=0.026, aside=0.050 - sway * 0.07)
    p.foot('R', 0.190, 0.110, out=34)
    p.foot('L', 0.085, -0.030, out=12)
    p.hand('L', (0.360, 0.930 + 0.006 * breath + 0.05 * flex, 0.090 + 0.08 * flex), (-0.05, 0.62, 0.80), (0.30, -0.75, 0.60), pole=(0.40, -0.05, -0.55))
    k = shade
    p.hand('R', (-0.300 + 0.155 * k, 0.960 + 0.650 * k + 0.006 * breath, 0.080 + 0.130 * k), pole=(-0.55, -0.10 - 0.10 * k, -0.30), wrist=(6 + 14 * k, 8 - 10 * k, 20 - 75 * k))


def idles():
    def one():
        g = lambda **k: (lambda p: nocked(p, **k))
        return [(0.0, g()), (1.2, g(breath=1)), (2.3, g(look=(3, 26, 2), sway=0.4)), (3.6, g(breath=0.8, look=(2, 32, 2), sway=0.5)), (4.6, g(look=(8, -6, 0))), (5.3, g(look=(22, 4, 0), raised=0.03, breath=0.6)), (6.3, g(look=(20, 6, 0), breath=0.3)),
                (7.2, g(breath=1, look=(2, -20, 0), sway=-0.4)), (8.3, g(look=(3, -24, 0), sway=-0.5)), (9.4, g())]
    def two():
        g = lambda **k: (lambda p: leaning(p, **k))
        return [(0.0, g()), (1.3, g(breath=1)), (2.5, g(look=(2, 30, 3))), (3.4, g(breath=0.8, look=(4, -24, -2), sway=-0.6)), (5.0, g(look=(3, -30, -2), sway=-0.7)), (6.0, g(scratch=1, look=(8, -6, -3), breath=0.6)), (6.4, g(scratch=0.9, look=(9, -4, -3))),
                (6.8, g(scratch=1, look=(8, -5, -3))), (7.8, g(breath=1, look=(4, 14, 2), sway=0.3)), (9.0, g(look=(3, 20, 2))), (10.2, g())]
    def three():
        g = lambda **k: (lambda p: watching(p, **k))
        return [(0.0, g()), (1.2, g(breath=1)), (2.4, g(look=(-3, 10, 0), sway=0.3)), (3.3, g(shade=1, look=(-4, 24, 2), sway=0.5, breath=0.6)), (4.9, g(shade=1, look=(-4, 38, 2), sway=0.6)), (6.0, g(breath=1, look=(4, 0, 0))), (7.0, g(flex=1, look=(16, 18, 0))),
                (8.0, g(flex=0.8, look=(14, 20, 0), breath=0.7)), (9.3, g())]
    return dict(idle=(9.4, one()), idle2=(10.2, two()), idle3=(9.3, three()))


def run(kind):
    def trailing(p, c, b):  # the bow level beside the hip, the other arm pumps
        p.hand('L', (0.335, 0.985 + 0.014 * b, 0.110 + 0.075 * c), (-0.05, 0.22, 1), (0.45, -0.90, 0.12), pole=(0.40, -0.10, -0.55))
        p.hand('R', (-0.305 + 0.03 * c, 1.075 - 0.08 * c + 0.014 * b, 0.105 - 0.180 * c), pole=(-0.35, 0.05, -0.60), wrist=(4, 2, 16))
    def across(p, c, b):  # both hands on it, held before the body
        p.hand('L', (0.175 + 0.02 * c, 1.060 + 0.014 * b, 0.300 + 0.03 * c), (0.62, 0.76, -0.05), (0.30, -0.10, 1), pole=(0.60, -0.30, -0.40))
        p.hand('R', (-0.325 + 0.03 * c, 1.060 - 0.06 * c + 0.014 * b, 0.120 - 0.150 * c), pole=(-0.45, -0.05, -0.55), wrist=(4, 2, 20))
    def sloped(p, c, b):  # upright in a swinging arm
        p.hand('L', (0.345, 1.030 + 0.03 * abs(c) + 0.012 * b, 0.130 + 0.130 * c), (-0.10, 0.80, 0.62), (0.45, -0.50, 0.75), pole=(0.35, 0.0, -0.60))
        p.hand('R', (-0.325 + 0.03 * c, 1.065 - 0.09 * c + 0.014 * b, 0.095 - 0.190 * c), pole=(-0.35, 0.05, -0.60), wrist=(4, 0, 14))
    arms, lean = (trailing, across, sloped)[kind], (16, 13, 18)[kind]
    return 0.72, [(0.72 * i / 12, lambda p, t=i / 12: _stride(p, t, lean, 0.080, 0.62, 0.19, arms)) for i in range(13)]


def shot():
    """
    Raise, draw with the back to the right corner of the jaw, hold for a breath, loose: the hand flies back past the ear, the bow stays where it aimed.
    The arrow goes past the right cheek, and the string past the chest: he leans his head over the arrow and the bow to the right, as archers do.
    """
    line = -0.128  # aside: of arrow, bow and the hand that draws
    def side_on(p, twist=0.0, lean=0.0):
        p.body(hips=(0, -58, 0), trunk=(0 + lean, -26 + twist, 2), look=(2 - lean, 78 - twist * 0.9, -7), sink=0.045, aside=0.045, ahead=0.0)
        p.foot('R', 0.090, -0.200, out=72)
        p.foot('L', 0.100, 0.190, out=26)
    def bow(p, drop=0.0, up=1.515): p.hand('L', (line + 0.012, up - drop, 0.560), (-0.16, 1, 0.02 - drop), (0.0, 0.02, 1), pole=(0.55, -0.55, -0.20))
    def raised(p):
        side_on(p, 8)
        bow(p, 0.06)
        p.hand('R', (line - 0.045, 1.440, 0.250), pole=(-0.62, -0.10, -0.40), wrist=(0, 0, 0))
        p.pull('string', 1.0), p.pull('shot', 0.0)
    def full(p, more=0.0):
        side_on(p, -6 - 2 * more, -1)
        bow(p)
        p.hand('R', (line - 0.014, 1.525, -0.030 - 0.012 * more), pole=(-0.16, 0.10, -0.60), wrist=(0, 0, 0))
        p.pull('string', 1.0), p.pull('shot', 0.0)
    def loosed(p, late=0.0):
        side_on(p, -12, -2)
        bow(p, 0.02 + 0.05 * late)
        p.hand('R', (line - 0.030 - 0.03 * late, 1.530 - 0.03 * late, -0.120 - 0.04 * late), pole=(-0.25, 0.02, -0.55), wrist=(-12, 4, 10))
        p.pull('string', 0.0), p.pull('shot', 1.0)
    def reaching(p):  # for the next arrow
        side_on(p, 4)
        bow(p, 0.26)
        p.hand('R', (-0.265, 1.560, -0.060), pole=(-0.55, 0.35, -0.10), wrist=(20, 6, 30))
        p.pull('string', 0.0), p.pull('shot', 1.0)
    return 0.9, [(0.0, nocked), (0.14, raised), (0.32, full), (0.46, lambda p: full(p, 1.0)), (0.5, lambda p: full(p, 1.0)), (0.5333, loosed), (0.62, lambda p: loosed(p, 1.0)), (0.74, reaching), (0.9, nocked)]


def flinch():
    def struck(p):
        p.body(hips=(-8, -36, 4), trunk=(-14, -26, 9), look=(16, 46, -10), sink=0.095, aside=-0.045, ahead=-0.095)
        p.foot('R', 0.160, -0.230, out=50)
        p.foot('L', 0.105, 0.150, out=8, pitch=-8, lift=0.02)
        p.hand('R', (-0.400, 1.200, 0.020), pole=(-0.4, -0.4, -0.5), wrist=(10, 4, 20))
        p.hand('L', (0.170, 1.180, 0.290), (0.45, 0.85, 0.10), (0.30, -0.20, 1), pole=(0.6, -0.4, -0.3))
        p.pull('string', 0.0), p.pull('shot', 1.0)
    return 0.5, [(0.0, nocked), (0.10, struck), (0.22, struck), (0.5, nocked)]


def fall():
    def reel(p):
        p.body(hips=(-10, -10, 3), trunk=(-16, -18, 8), look=(22, 20, -12), sink=0.10, aside=-0.02, ahead=-0.13)
        p.foot('R', 0.150, -0.330, out=40)
        p.foot('L', 0.120, 0.130, out=10, pitch=-10, lift=0.02)
        p.hand('R', (-0.440, 1.120, -0.020), pole=(-0.3, -0.3, -0.6), wrist=(16, 10, 20))
        p.hand('L', (0.300, 1.130, 0.260), (0.30, 0.95, 0.1), (0.30, -0.2, 1), pole=(0.5, -0.4, -0.4))
    def knees(p):
        p.body(hips=(16, 6, 4), trunk=(28, 6, 6), look=(20, 0, -8), sink=0.465, aside=-0.01, ahead=-0.140)
        p.foot('R', 0.120, -0.440, out=8, pitch=62, lift=0.055)
        p.foot('L', 0.120, -0.380, out=10, pitch=60, lift=0.055)
        p.hand('R', (-0.180, 0.830, 0.170), pole=(-0.5, 0.1, -0.4), wrist=(14, 10, 10))
        p.hand('L', (0.400, 0.600, 0.240), (0.1, 0.35, 0.95), (0.3, -0.9, 0.3), pole=(0.3, 0.0, -0.5))
    def lying(p, more=0.0):
        p.body(hips=(64, 22, -46), trunk=(8, 10, -14), look=(12, 14, -16), sink=0.800 + 0.012 * more, aside=-0.10, ahead=0.07)
        p.foot('R', 0.140, -0.560, out=20, pitch=70, lift=-0.010)
        p.foot('L', -0.020, -0.480, out=10, pitch=66, lift=0.015)
        p.hand('R', (-0.540, 0.070, 0.480), pole=(-0.4, 0.5, 0.2), wrist=(0, 4, -40))
        p.hand('L', (0.345, 0.170, 0.640), pole=(-0.6, -0.5, -0.6), wrist=(0, 0, 60))
    def gone(pose, **k):
        def f(p): pose(p, **k), p.pull('string', 0.0), p.pull('shot', 1.0)
        return f
    return 1.2, [(0.0, nocked), (0.16, gone(reel)), (0.50, gone(knees)), (0.62, gone(knees)), (0.92, gone(lying)), (1.02, gone(lying, more=1.0)), (1.2, gone(lying, more=1.0))]


def crouch():
    """On one knee, an arrow on the string"""
    def low(p, breath=0.0, turn=0.0):
        p.body(hips=(6, -34, 0), trunk=(8 - 2 * breath, -18 + turn * 0.4, 0), look=(-6, 46 + turn, 0), sink=0.375 - 0.006 * breath, ahead=-0.03)
        p.foot('R', 0.130, -0.345, out=24, pitch=52, lift=0.075)
        p.foot('L', 0.110, 0.215, out=8)
        p.hand('L', (0.085, 0.800 + 0.008 * breath, 0.400), (0.55, 0.80, 0.0), (0.25, -0.15, 1), pole=(0.55, -0.35, -0.40))
        p.hand('R', (-0.120, 0.850 + 0.008 * breath, 0.210), (0.25, 0.95, 0.10), (0.20, -0.05, 1), pole=(-0.65, -0.20, -0.20))
        p.pull('string', 1.0), p.pull('shot', 0.0)
    k = lambda **a: (lambda p: low(p, **a))
    return 6.0, [(0.0, k()), (1.2, k(breath=1)), (2.2, k(turn=-26)), (3.4, k(turn=-30, breath=0.8)), (4.4, k(turn=22)), (5.2, k(turn=20, breath=0.8)), (6.0, k())]


def resting():
    def sit(p, breath=0.0, nod=0.0):
        p.body(hips=(-22, 6, 0), trunk=(36 - 3 * breath + 5 * nod, 4, 3), look=(8 + 16 * nod, -6, 4), sink=0.800, ahead=-0.16)
        p.foot('R', 0.170, 0.340, out=14)
        p.foot('L', 0.190, 0.250, out=20)
        p.hand('R', (-0.290, 0.440, 0.330), pole=(-0.5, -0.05, -0.4), wrist=(16, 30, -35))
        p.hand('L', (0.330, 0.410, 0.260), (-0.75, 0.30, 0.55), (0.3, 0.6, 0.8), pole=(0.5, -0.05, -0.4))
    k = lambda **a: (lambda p: sit(p, **a))
    return 7.0, [(0.0, k()), (1.5, k(breath=1)), (3.0, k(nod=0.7)), (4.2, k(nod=1, breath=0.6)), (5.0, k(nod=0.1)), (6.0, k(breath=1)), (7.0, k())]


def actions(rig):
    from rig import action
    out = {}
    slow = {'torso': 1, 'head': -2}
    for name, (seconds, keys) in idles().items(): out[name] = action(rig, name, seconds, keys, late=slow)
    for k, name in enumerate(('walk', 'walk2', 'walk3')): out[name] = action(rig, name, *run(k))
    for name, clip in (('attack', shot), ('hit', flinch), ('guard', crouch), ('rest', resting)): out[name] = action(rig, name, *clip())
    seconds, keys = fall()
    out['die'] = action(rig, 'die', seconds, keys, cyclic=False)
    return out

"""
People who carry and work: how settlers stand under their loads, walk, sit and cheer (travel), and how workers wait, go to work with a tool over the shoulder and swing it with both hands (toil).
Places in metres (aside, up, ahead); the right hand is at negative x.
"""
import math
from fighters import _stride


# --- On the way. The first has a staff and a pack, the second a basket on her left hip, the third a carrying pole over the right shoulder

def _staff(p, breath=0.0, ahead=0.300, lift=0.0, tilt=0.0, slant=-0.03): p.hand('R', (-0.300, 1.165 + 0.006 * breath + lift, ahead), (slant, 1, -0.02 + tilt), (0.10, 0.02, 1), pole=(-0.40, -0.60, -0.35))
def _free(p, side='L', breath=0.0, up=0.935, ahead=0.100, out=0.320): p.hand(side, ((1 if side == 'L' else -1) * out, up + 0.006 * breath, ahead), pole=((1 if side == 'L' else -1) * 0.18, 0.05, -0.70), wrist=(4, 6, 6))
def _basket(p, breath=0.0, sway=0.0): p.hand('L', (0.345, 0.955 + 0.006 * breath, 0.085 + sway), pole=(0.42, 0.00, -0.50), wrist=(0, 4, 6))
def _pole(p, breath=0.0, up=0.0): p.hand('R', (-0.235, 1.395 + 0.010 * breath + up, 0.285), (0.10, 0.02, 1), (-0.25, 1, 0.10), pole=(-0.35, -0.80, -0.20))


def packed(p, breath=0.0, look=(0, 14, 0), sway=0.0, wipe=0.0):
    """Bent a little against the weight on his back, a hand on the staff"""
    p.body(hips=(4, -8, 0), trunk=(11 - 2 * breath, -4 + sway * 10, 0), look=(look[0] - 8, look[1] + 8, look[2]), sink=0.034 - 0.005 * breath, aside=0.01 + sway * 0.04, ahead=0.01)
    p.foot('R', 0.120, -0.090, out=26)
    p.foot('L', 0.105, 0.120, out=10)
    _staff(p, breath)
    k = wipe
    p.hand('L', (0.320 - 0.170 * k, 0.935 + 0.690 * k + 0.006 * breath, 0.120 + 0.130 * k), pole=(0.45, -0.10 - 0.10 * k, -0.45), wrist=(4 + 10 * k, 6 - 8 * k, 6 - 70 * k))


def burdened(p, breath=0.0, look=(2, -12, 2), sway=0.0, hitch=0.0):
    """Hip out under the basket"""
    p.body(hips=(-3, 8, -8), trunk=(2 - 2 * breath, 2 + sway * 10, 11 - 4 * hitch), look=look, sink=0.028 - 0.016 * hitch, aside=0.055 - sway * 0.05)
    p.foot('R', 0.130, 0.060, out=24)
    p.foot('L', 0.075, -0.030, out=12)
    _basket(p, breath + 4 * hitch)
    _free(p, 'R', breath, up=0.950, ahead=0.095)


def yoked(p, breath=0.0, look=(4, 20, 0), sway=0.0, shift=0.0):
    """Upright under the pole, a hand on it"""
    p.body(hips=(0, 6, 3), trunk=(2 - 2 * breath, 2 + sway * 9, 2), look=(look[0], look[1], look[2]), sink=0.030 - 0.022 * shift, aside=-0.02 + sway * 0.04)
    p.foot('R', 0.095, -0.040, out=18)
    p.foot('L', 0.140, 0.090, out=24)
    _pole(p, breath, 0.02 * shift)
    _free(p, 'L', breath)


def waiting():
    def one():
        g = lambda **k: (lambda p: packed(p, **k))
        return [(0.0, g()), (1.3, g(breath=1)), (2.4, g(look=(0, 32, 2), sway=0.4)), (3.8, g(breath=0.8, look=(-2, 36, 2), sway=0.5)), (4.8, g(wipe=1, look=(6, 4, -2), breath=0.5)), (5.3, g(wipe=0.92, look=(7, 8, -2))), (5.7, g(wipe=1, look=(6, 4, -2))), (6.7, g(breath=1, look=(0, -16, 0), sway=-0.5)), (8.2, g(look=(0, -20, 0), sway=-0.5)), (9.5, g())]
    def two():
        g = lambda **k: (lambda p: burdened(p, **k))
        return [(0.0, g()), (1.2, g(breath=1)), (2.3, g(look=(12, 24, 4), sway=0.3)), (3.5, g(breath=0.8, look=(14, 28, 4), sway=0.3)), (4.3, g(hitch=1, look=(4, 6, 0))), (4.7, g(hitch=-0.1, look=(4, 2, 0))), (5.8, g(breath=1, look=(0, -26, 2), sway=-0.5)), (7.4, g(look=(-1, -30, 2), sway=-0.6)), (8.9, g())]
    def three():
        g = lambda **k: (lambda p: yoked(p, **k))
        return [(0.0, g()), (1.2, g(breath=1)), (2.5, g(look=(2, 30, 0), sway=0.5)), (4.0, g(breath=0.8, look=(2, 34, 0), sway=0.6)), (4.8, g(shift=1, look=(4, 6, 0))), (5.2, g(shift=-0.15, look=(6, 2, 0))), (6.4, g(breath=1, look=(0, -18, 0), sway=-0.6)), (8.0, g(look=(0, -22, 0), sway=-0.6)), (9.3, g())]
    return dict(idle=(9.5, one()), idle2=(8.9, two()), idle3=(9.3, three()))


def drowsy():
    """In a long dress she does not sit down on the ground: on one leg, the head sinks and comes up again"""
    g = lambda **k: (lambda p: burdened(p, **k))
    return 7.2, [(0.0, g(look=(16, -4, 6))), (1.6, g(breath=1, look=(20, -4, 7))), (3.2, g(look=(26, -2, 9), sway=0.15)), (3.9, g(breath=0.4, look=(29, 0, 10), sway=0.2)), (4.3, g(hitch=0.5, look=(8, -8, 3))), (5.4, g(breath=1, look=(11, -8, 4))), (7.2, g(look=(16, -4, 6)))]


def march(kind):
    """A walk with long steps. The game puts the feet; here is what the rest of them does."""
    def with_staff(p, c, b):  # it goes forward with the left foot, and back as he passes it
        _staff(p, b, ahead=0.285 + 0.110 * c, lift=0.020 * max(0, c), tilt=-0.16 * c, slant=0.11)
        p.hand('L', (0.315, 0.925 + 0.06 * abs(c), 0.060 + 0.170 * c), pole=(0.14, 0.05, -0.75), wrist=(4, 4, 10))
    def with_basket(p, c, b):
        _basket(p, b, 0.012 * c)
        p.hand('R', (-0.305, 0.915 + 0.06 * abs(c), 0.060 - 0.160 * c), pole=(-0.14, 0.05, -0.75), wrist=(4, 4, 10))
    def with_pole(p, c, b):
        _pole(p, b)
        p.hand('L', (0.315, 0.925 + 0.06 * abs(c), 0.060 + 0.170 * c), pole=(0.14, 0.05, -0.75), wrist=(4, 4, 10))
    arms, lean = (with_staff, with_basket, with_pole)[kind], (26, 15, 16)[kind]
    def step(p, t):
        _stride(p, t, lean, 0.045, 0.50, 0.10, arms)
    return 0.72, [(0.72 * i / 12, lambda p, t=i / 12: step(p, t)) for i in range(13)]


def sitting():
    """On the ground beside what they carry"""
    def sit(p, breath=0.0, nod=0.0):
        p.body(hips=(-20, 6, 0), trunk=(32 - 3 * breath + 5 * nod, 4, 2), look=(6 + 16 * nod, -6, 4), sink=0.800, ahead=-0.16)
        p.foot('R', 0.170, 0.340, out=14)
        p.foot('L', 0.190, 0.250, out=20)
        p.hand('R', (-0.400, 0.560, 0.250), (-0.10, 1, -0.10), (-0.10, 0.05, 1), pole=(-0.5, -0.10, -0.4))
        p.hand('L', (0.480, 0.270, 0.060), pole=(0.5, 0.20, -0.4), wrist=(0, 4, 6))
    k = lambda **a: (lambda p: sit(p, **a))
    return 7.0, [(0.0, k()), (1.5, k(breath=1)), (3.0, k(nod=0.7)), (4.2, k(nod=1, breath=0.6)), (5.0, k(nod=0.1)), (6.0, k(breath=1)), (7.0, k())]


def cheering():
    """A free arm thrown up; also what they do when they are attacked: they have nothing better"""
    def up(p, k=1.0):
        p.body(hips=(-4, -6, 0), trunk=(-4, -6, -3), look=(-12, 8, 2), sink=0.010)
        p.foot('R', 0.120, -0.090, out=26)
        p.foot('L', 0.105, 0.120, out=10)
        _staff(p, 0, ahead=0.290, lift=0.10 * k)
        p.hand('L', (0.380, 1.250 + 0.34 * k, 0.150), pole=(0.40, -0.55, -0.20), wrist=(0, 6, 30))
    return 0.9, [(0.0, packed), (0.22, lambda p: up(p, 0.6)), (0.42, up), (0.56, up), (0.9, packed)]


def _flinch(base):
    def struck(p):
        p.body(hips=(-7, -18, 4), trunk=(-10, -18, 7), look=(14, 30, -8), sink=0.080, aside=-0.035, ahead=-0.080)
        p.foot('R', 0.150, -0.200, out=40)
        p.foot('L', 0.108, 0.130, out=8, pitch=-8, lift=0.02)
        p.hand('R', (-0.480, 1.150, 0.270), pole=(-0.4, -0.4, -0.4), wrist=(8, 4, 20))
        p.hand('L', (0.300, 1.230, 0.280), pole=(0.5, -0.45, -0.3), wrist=(8, 4, 10))
    return 0.5, [(0.0, base), (0.10, struck), (0.20, struck), (0.5, base)]


def _fall(base):
    def reel(p):
        p.body(hips=(-8, -8, 3), trunk=(-12, -14, 7), look=(18, 16, -10), sink=0.10, aside=-0.02, ahead=-0.12)
        p.foot('R', 0.150, -0.320, out=38)
        p.foot('L', 0.120, 0.130, out=10, pitch=-10, lift=0.02)
        p.hand('R', (-0.505, 1.120, 0.210), pole=(-0.3, -0.4, -0.5), wrist=(10, 6, 20))
        p.hand('L', (0.380, 1.160, 0.240), pole=(0.5, -0.45, -0.3), wrist=(8, 4, 10))
    def knees(p):
        p.body(hips=(16, 6, 4), trunk=(28, 6, 6), look=(20, 0, -8), sink=0.465, aside=-0.01, ahead=-0.140)
        p.foot('R', 0.120, -0.440, out=8, pitch=62, lift=0.055)
        p.foot('L', 0.120, -0.380, out=10, pitch=60, lift=0.055)
        p.hand('R', (-0.440, 0.540, 0.160), pole=(-0.5, 0.1, -0.4), wrist=(14, 22, 10))
        p.hand('L', (0.470, 0.540, 0.160), pole=(0.3, 0.0, -0.5), wrist=(-10, 4, 20))
    def lying(p, more=0.0):
        p.body(hips=(64, 22, -46), trunk=(8, 10, -14), look=(12, 14, -16), sink=0.800 + 0.012 * more, aside=-0.10, ahead=0.07)
        p.foot('R', 0.140, -0.560, out=20, pitch=70, lift=-0.010)
        p.foot('L', -0.020, -0.480, out=10, pitch=66, lift=0.015)
        p.hand('R', (-0.560, 0.090, 0.400), pole=(-0.4, 0.5, 0.2), wrist=(0, 20, -10))
        p.hand('L', (0.380, 0.170, 0.680), pole=(-0.6, -0.5, -0.6), wrist=(0, 0, 50))
    return 1.2, [(0.0, base), (0.16, reel), (0.50, knees), (0.62, knees), (0.92, lying), (1.02, lambda p: lying(p, 1.0)), (1.2, lambda p: lying(p, 1.0))]


def travel(rig):
    from rig import action
    out = {}
    slow = {'torso': 1, 'head': -2}
    for name, (seconds, keys) in waiting().items(): out[name] = action(rig, name, seconds, keys, late=slow)
    for k, name in enumerate(('walk', 'walk2', 'walk3')): out[name] = action(rig, name, *march(k))
    for name, clip in (('attack', cheering()), ('hit', _flinch(packed)), ('rest', sitting()), ('rest2', drowsy())): out[name] = action(rig, name, *clip)
    seconds, keys = _fall(packed)
    out['die'] = action(rig, 'die', seconds, keys, cyclic=False)
    return out


# --- At work. Both hands are on the helve: where the left one is, is the pull 'helve' of the poser, see worker.py

def leaning(p, breath=0.0, look=(4, 12, 0), sway=0.0, wipe=0.0):
    """The head of the tool on the ground before him, both hands on the end of the helve"""
    p.body(hips=(4, -4, 0), trunk=(8 - 2 * breath, sway * 10, 0), look=(look[0] - 2, look[1], look[2]), sink=0.036, aside=sway * 0.05, ahead=0.0)
    p.foot('R', 0.135, -0.060, out=24)
    p.foot('L', 0.125, 0.090, out=16)
    p.hand('R', (-0.110, 0.975 + 0.008 * breath, 0.330), (0.06, -1, 0.16), (-0.30, 0.10, 1), pole=(-0.60, -0.15, -0.35))
    k = wipe
    p.hand('L', (0.130 + 0.020 * k, 1.010 + 0.610 * k + 0.008 * breath, 0.300 + 0.008 * k), pole=(0.55, -0.15 - 0.10 * k, -0.35), wrist=(10 + 8 * k, 6 - 8 * k, 20 - 84 * k))


def shouldered(p, breath=0.0, look=(2, 22, 2), sway=0.0, bounce=0.0):
    p.body(hips=(-3, 8, 5), trunk=(1 - 2 * breath, 6 + sway * 14, -7), look=(look[0], look[1], look[2] + 3), sink=0.036, aside=-0.055 + sway * 0.07)
    p.foot('R', 0.085, -0.030, out=18)
    p.foot('L', 0.180, 0.110, out=34)
    p.hand('R', (-0.325, 1.235 + 0.010 * breath + bounce * 0.035, 0.170), (-0.36, 0.66, -0.66), (0.10, 0.80, 0.60), pole=(-0.25, -0.90, -0.15))
    _free(p, 'L', breath, up=0.915)


def across(p, breath=0.0, look=(6, -10, 0), sway=0.0, spit=0.0):
    """The tool held across the thighs in both hands, ready for the next stroke"""
    p.body(hips=(2, -8, -3), trunk=(6 - 2 * breath, -4 + sway * 12, 3), look=look, sink=0.036, aside=0.03 - sway * 0.05)
    p.foot('R', 0.175, 0.060, out=30)
    p.foot('L', 0.110, -0.010, out=16)
    p.hand('R', (-0.235, 0.900 + 0.008 * breath, 0.235), (0.90, 0.28, 0.10), (-0.05, -0.45, 1), pole=(-0.50, 0.05, -0.50))
    p.hand('L', (0.170, 1.000, 0.260), pole=(0.55, -0.10, -0.45), wrist=(0, 0, 0))
    p.pull('helve', 1.0)


def pauses():
    def one():
        g = lambda **k: (lambda p: leaning(p, **k))
        return [(0.0, g()), (1.2, g(breath=1)), (2.3, g(look=(0, 30, 2), sway=0.5)), (3.7, g(breath=0.8, look=(0, 34, 2), sway=0.5)), (4.7, g(wipe=1, look=(8, 2, -2), breath=0.5)), (5.2, g(wipe=0.92, look=(9, 6, -2))), (5.6, g(wipe=1, look=(8, 2, -2))), (6.6, g(breath=1, look=(2, -18, 0), sway=-0.5)), (8.0, g(look=(2, -22, 0), sway=-0.5)), (9.2, g())]
    def two():
        g = lambda **k: (lambda p: shouldered(p, **k))
        return [(0.0, g()), (1.2, g(breath=1)), (2.3, g(look=(2, 28, 2))), (3.2, g(breath=0.7, look=(3, -18, -2), sway=-0.6)), (4.8, g(look=(2, -22, -2), sway=-0.7)), (5.7, g(breath=1, look=(8, 0, 0), sway=-0.2)), (6.2, g(bounce=1, look=(6, 6, 0))), (6.5, g(bounce=-0.1, look=(7, 8, 0))), (7.9, g(breath=1, sway=0.3)), (9.4, g())]
    def three():
        g = lambda **k: (lambda p: across(p, **k))
        return [(0.0, g()), (1.2, g(breath=1)), (2.4, g(look=(18, -6, 0), sway=0.3)), (3.8, g(breath=0.8, look=(20, 4, 0), sway=0.4)), (5.0, g(breath=1, look=(0, 24, 2), sway=0.7)), (6.6, g(look=(0, 28, 2), sway=0.7)), (7.8, g(breath=0.8, look=(5, -4, 0), sway=0.2)), (9.0, g())]
    return dict(idle=(9.2, one()), idle2=(9.4, two()), idle3=(9.0, three()))


def to_work(kind):
    def sloped(p, c, b):
        p.hand('R', (-0.325, 1.240 + 0.020 * b, 0.170 - 0.030 * c), (-0.36, 0.66, -0.66), (0.10, 0.80, 0.60), pole=(-0.25, -0.90, -0.20))
        p.hand('L', (0.330, 0.995 + 0.05 * abs(c), 0.085 + 0.160 * c), pole=(0.35, 0.05, -0.60), wrist=(4, 4, 10))
    def hanging(p, c, b):  # at the balance, beside the leg
        p.hand('R', (-0.370, 0.925 + 0.014 * b, 0.070 - 0.100 * c), (0.0, 0.16, 1), (-0.25, -1, 0.10), pole=(-0.45, 0.10, -0.55))
        p.hand('L', (0.315, 0.925 + 0.06 * abs(c), 0.060 + 0.170 * c), pole=(0.14, 0.05, -0.75), wrist=(4, 4, 10))
    arms, lean = (sloped, sloped, hanging)[kind], (18, 15, 17)[kind]
    return 0.72, [(0.72 * i / 12, lambda p, t=i / 12: _stride(p, t, lean, 0.045, 0.50, 0.10, arms)) for i in range(13)]


def stroke():
    """Up past the right shoulder, down with the back and the knees, a moment in the ground, and out again"""
    def stance(p, **k):
        p.foot('R', 0.165, -0.110, out=30)
        p.foot('L', 0.145, 0.170, out=14)
        p.body(**k)
        p.pull('helve', 1.0)
    def gather(p):
        stance(p, hips=(6, -16, 0), trunk=(8, -10, -2), look=(8, 16, 0), sink=0.060, ahead=-0.01)
        p.hand('R', (-0.250, 1.040, 0.290), (0.30, 0.55, 0.75), (-0.35, -0.55, 0.80), pole=(-0.60, -0.10, -0.40))
        p.hand('L', (0.060, 0.90, 0.30), pole=(0.60, -0.15, -0.40), wrist=(0, 0, 0))
    def high(p, more=0.0):
        stance(p, hips=(-4, -24, 0), trunk=(-7 - 2 * more, -18, -6), look=(16, 36, 4), sink=0.030, ahead=-0.05)
        p.hand('R', (-0.245, 1.640 + 0.02 * more, 0.060 - 0.03 * more), (-0.10, 0.42 - 0.2 * more, -0.90), (0.05, 0.95, 0.35), pole=(-0.60, -0.45, 0.10))
        p.hand('L', (0.020, 1.55, 0.25), pole=(0.55, -0.55, 0.25), wrist=(0, 0, 0))
    def down(p):
        stance(p, hips=(24, -2, 0), trunk=(30, 2, 0), look=(-6, 0, 0), sink=0.150, ahead=-0.06)
        p.hand('R', (-0.085, 0.800, 0.600), (0.04, -0.52, 0.85), (-0.10, 0.85, 0.52), pole=(-0.60, 0.15, -0.35))
        p.hand('L', (0.04, 0.95, 0.40), pole=(0.60, 0.10, -0.35), wrist=(0, 0, 0))
    def pulled(p):
        stance(p, hips=(20, -6, 0), trunk=(24, -2, 0), look=(-4, 4, 0), sink=0.130, ahead=-0.08)
        p.hand('R', (-0.120, 0.840, 0.490), (0.04, -0.40, 0.90), (-0.10, 0.90, 0.40), pole=(-0.60, 0.15, -0.35))
        p.hand('L', (0.04, 0.95, 0.35), pole=(0.60, 0.10, -0.35), wrist=(0, 0, 0))
    return 0.9, [(0.0, gather), (0.22, high), (0.29, lambda p: high(p, 1.0)), (0.42, down), (0.56, down), (0.70, pulled), (0.9, gather)]


def sitting_down():
    def sit(p, breath=0.0, nod=0.0):
        p.body(hips=(-22, 6, 0), trunk=(36 - 3 * breath + 5 * nod, 4, 3), look=(8 + 16 * nod, -6, 4), sink=0.800, ahead=-0.16)
        p.foot('R', 0.170, 0.340, out=14)
        p.foot('L', 0.190, 0.250, out=20)
        p.hand('R', (-0.580, 0.300, 0.250), (0.20, 0.05, 1), (-0.35, -1, 0.10), pole=(-0.5, 0.35, -0.5))
        p.hand('L', (0.330, 0.400, 0.230), pole=(0.5, -0.05, -0.4), wrist=(-6, 20, 0))
    k = lambda **a: (lambda p: sit(p, **a))
    return 7.0, [(0.0, k()), (1.5, k(breath=1)), (3.0, k(nod=0.7)), (4.2, k(nod=1, breath=0.6)), (5.0, k(nod=0.1)), (6.0, k(breath=1)), (7.0, k())]


def toil(rig):
    from rig import action
    out = {}
    slow = {'torso': 1, 'head': -2}
    for name, (seconds, keys) in pauses().items(): out[name] = action(rig, name, seconds, keys, late=slow)
    for k, name in enumerate(('walk', 'walk2', 'walk3')): out[name] = action(rig, name, *to_work(k))
    seconds, keys = stroke()
    out['attack'] = action(rig, 'attack', seconds, keys, sharp=((0.29, 0.42),))
    for name, clip in (('hit', _flinch(shouldered)), ('rest', sitting_down())): out[name] = action(rig, name, *clip)
    seconds, keys = _fall(shouldered)
    out['die'] = action(rig, 'die', seconds, keys, cyclic=False)
    return out

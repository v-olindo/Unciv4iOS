"""
How men with a long spear in the right hand stand, wait, run, thrust, flinch and fall, with a shield on the left arm or without one.
Places in metres (aside, up, ahead); the right hand is at negative x. The spear's point is on the thumb's side.
"""
import math
from fighters import _stride

SHIELD = True  # what the left arm does, see actions()


def _left(p, kind, breath=0.0, more=0.0):
    """The left arm: with a shield before the body, beside it or let down; without one, free"""
    if SHIELD:
        if kind == 'before': p.hand('L', (0.140, 1.110 + 0.010 * breath + more, 0.340), (0.10, 1, 0.0), (0.25, 0.05, 1), pole=(0.60, -0.55, -0.10))
        elif kind == 'beside': p.hand('L', (0.330, 1.020 + 0.008 * breath + more, 0.190), (0.06, 1, 0.06), (0.85, 0.05, 0.55), pole=(0.45, -0.30, -0.50))
        else: p.hand('L', (0.380, 0.945 + 0.006 * breath + more, 0.130), pole=(0.25, 0.10, -0.60), wrist=(-8, 6, 12))
    else:
        if kind == 'before': p.hand('L', (0.190, 1.060 + 0.010 * breath + more, 0.300), pole=(0.55, -0.35, -0.35), wrist=(0, 4, 10))
        elif kind == 'beside': p.hand('L', (0.300, 0.975 + 0.008 * breath + more, 0.150), pole=(0.50, -0.10, -0.45), wrist=(4, 6, 4))
        else: p.hand('L', (0.320, 0.905 + 0.006 * breath + more, 0.085), pole=(0.35, 0.05, -0.55), wrist=(4, 6, 6))


def planted(p, breath=0.0, look=(4, 10, 0), sway=0.0, lift=0.0, tilt=0.0):
    """The foot of the spear on the ground, shield before the body"""
    p.body(hips=(0, -14, 0), trunk=(3 - 2 * breath, -6 + sway * 12, 0), look=(look[0] - 2, look[1] + 18, look[2]), sink=0.030 - 0.005 * breath, aside=0.015 + sway * 0.04)
    p.foot('R', 0.130, -0.110, out=32)
    p.foot('L', 0.105, 0.130, out=8)
    p.hand('R', (-0.300, 1.185 + 0.006 * breath + lift, 0.290), (-0.04, 1, -0.02 + tilt), (0.10, 0.02, 1), pole=(-0.40, -0.60, -0.35))
    _left(p, 'before', breath)


def shouldered(p, breath=0.0, look=(2, 24, 2), sway=0.0, bounce=0.0):
    """The spear over the shoulder, weight on the right leg"""
    p.body(hips=(-3, 8, 5), trunk=(1 - 2 * breath, 6 + sway * 14, -7), look=(look[0], look[1], look[2] + 3), sink=0.036, aside=-0.055 + sway * 0.07)
    p.foot('R', 0.085, -0.030, out=18)
    p.foot('L', 0.180, 0.110, out=34)
    p.hand('R', (-0.330, 1.225 + 0.010 * breath + bounce * 0.035, 0.185), (-0.28, 0.72, -0.64), (0.10, 0.80, 0.60), pole=(-0.25, -0.90, -0.15))
    _left(p, 'down', breath)


def easy(p, breath=0.0, look=(4, -14, -2), sway=0.0, lean=0.0):
    """Leaning a little on the spear, its foot ahead of him"""
    p.body(hips=(-1, -10, -5), trunk=(4 - 2 * breath + 5 * lean, -8 + sway * 12, 5), look=look, sink=0.026 + 0.008 * lean, aside=0.045 - sway * 0.07)
    p.foot('R', 0.195, 0.100, out=36)
    p.foot('L', 0.085, -0.035, out=14)
    p.hand('R', (-0.285, 1.200 + 0.008 * breath - 0.01 * lean, 0.325), (0.03, 1, -0.12), (0.10, 0.08, 1), pole=(-0.40, -0.60, -0.35))
    _left(p, 'beside', breath)


def idles():
    def one():
        g = lambda **k: (lambda p: planted(p, **k))
        return [(0.0, g()), (1.1, g(breath=1)), (2.2, g(look=(3, 30, 2), sway=-0.5)), (3.7, g(look=(2, 36, 2), sway=-0.6, breath=0.5)), (4.7, g(breath=1, look=(6, -12, 0), sway=0.4)), (5.5, g(lift=0.055, look=(8, -8, 0), sway=0.3)), (5.8, g(lift=0.0, look=(8, -8, 0), sway=0.3)),
                (6.9, g(breath=1, look=(3, -18, 0), sway=0.5)), (8.0, g(breath=0.4, look=(4, 0, 0))), (9.0, g())]
    def two():
        g = lambda **k: (lambda p: shouldered(p, **k))
        return [(0.0, g()), (1.2, g(breath=1)), (2.4, g(look=(2, 30, 3))), (3.3, g(breath=0.7, look=(3, -16, -2), sway=-0.6)), (4.9, g(look=(2, -20, -2), sway=-0.7)), (5.7, g(breath=1, look=(8, 2, 0), sway=-0.2)), (6.2, g(bounce=1.0, look=(6, 8, 0))), (6.5, g(bounce=-0.1, look=(7, 10, 0))), (7.8, g(breath=1, sway=0.3)), (9.4, g())]
    def three():
        g = lambda **k: (lambda p: easy(p, **k))
        return [(0.0, g()), (1.2, g(breath=1)), (2.4, g(look=(10, -20, -4), lean=0.7)), (3.6, g(look=(12, -22, -4), lean=1, breath=0.7)), (4.6, g(look=(6, -10, -2), lean=0.5)), (5.4, g(breath=1, look=(0, 24, 3), sway=0.6)), (7.0, g(look=(0, 30, 3), sway=0.7)), (8.2, g(breath=0.8, look=(5, 4, 0), sway=0.2)), (9.6, g())]
    return dict(idle=(9.0, one()), idle2=(9.4, two()), idle3=(9.6, three()))


def run(kind):
    def left(p, c, b):
        if SHIELD and kind != 1: p.hand('L', (0.205 + 0.03 * c, 1.075 + 0.018 * b, 0.300 + 0.045 * c), (0.16, 1, 0.0), (0.34, 0, 1), pole=(0.60, -0.35, -0.35))
        elif SHIELD: p.hand('L', (0.405, 1.000 + 0.04 * abs(c) + 0.010 * b, 0.110 + 0.150 * c), pole=(0.30, 0.05, -0.60), wrist=(-10, 4, 8))
        else: p.hand('L', (0.385 - 0.03 * c, 1.060 + 0.08 * c + 0.014 * b, 0.110 + 0.185 * c), pole=(0.35, 0.05, -0.60), wrist=(4, 2, 14))
    def levelled(p, c, b):  # held low at the balance, its point ahead
        p.hand('R', (-0.335, 0.930 + 0.014 * b, 0.060 - 0.075 * c), (0.02, 0.10 - 0.03 * b, 1), (-0.25, -1, 0.10), pole=(-0.45, 0.10, -0.55))
        left(p, c, b)
    def sloped(p, c, b):
        p.hand('R', (-0.335, 1.230 + 0.020 * b, 0.185 - 0.030 * c), (-0.28, 0.72, -0.64), (0.10, 0.80, 0.60), pole=(-0.25, -0.90, -0.20))
        left(p, c, b)
    def upright(p, c, b):
        p.hand('R', (-0.370, 1.165 + 0.020 * b, 0.275 - 0.060 * c), (0.05, 1, 0.12), (0.05, -0.15, 1), pole=(-0.45, -0.50, -0.45))
        left(p, c, b)
    arms, lean = (levelled, sloped, upright)[kind], (17, 13, 15)[kind]
    return 0.72, [(0.72 * i / 12, lambda p, t=i / 12: _stride(p, t, lean, 0.085, 0.62, 0.20, arms)) for i in range(13)]


def thrust():
    """Down to the hip, back with the whole body, and in under the other's shield: the step, the hips and then the arm"""
    def lowered(p):
        p.body(hips=(2, -36, 0), trunk=(4, -22, -4), look=(2, 54, 4), sink=0.095, ahead=-0.03)
        p.foot('R', 0.145, -0.225, out=46)
        p.foot('L', 0.110, 0.205, out=4, pitch=6, lift=0.02)
        p.hand('R', (-0.375, 0.985, -0.060), (-0.02, 0.06, 1), (-0.30, -1, 0.10), pole=(-0.45, 0.20, -0.50))
        _left(p, 'before', more=0.03)
    def back(p, more=0.0):
        p.body(hips=(0, -46, 0), trunk=(0, -32 - 4 * more, -7), look=(4, 74, 5), sink=0.110, aside=-0.02, ahead=-0.085 - 0.01 * more)
        p.foot('R', 0.150, -0.235, out=50)
        p.foot('L', 0.112, 0.235, out=3, pitch=14, lift=0.035)
        p.hand('R', (-0.370, 1.005, -0.215 - 0.02 * more), (0.00, 0.05, 1), (-0.30, -1, 0.10), pole=(-0.35, 0.35, -0.45))
        _left(p, 'before', more=0.06)
    def into(p, more=0.0):
        p.body(hips=(13, 10, 0), trunk=(18 + 2 * more, 12, 3), look=(-14, -18, 0), sink=0.165, aside=0.020, ahead=0.165 + 0.01 * more)
        p.foot('R', 0.140, -0.235, out=24, pitch=40, lift=0.090)
        p.foot('L', 0.112, 0.350, out=3)
        p.hand('R', (-0.265, 0.965, 0.640 + 0.02 * more), (0.04, 0.02, 1), (-0.35, -1, 0.20), pole=(-0.50, 0.0, -0.50))
        if SHIELD: p.hand('L', (0.360, 1.060, 0.150), (0.05, 1, 0.12), (1, 0.03, 0.25), pole=(0.20, 0.0, -0.65))
        else: p.hand('L', (0.345, 1.060, -0.060), pole=(0.35, 0.10, -0.40), wrist=(-6, 4, 0))
    def out(p):
        p.body(hips=(6, -14, 0), trunk=(10, -8, 0), look=(-4, 22, 0), sink=0.100, ahead=0.060)
        p.foot('R', 0.145, -0.225, out=36, pitch=16, lift=0.040)
        p.foot('L', 0.110, 0.260, out=5, lift=0.028)
        p.hand('R', (-0.470, 1.090, 0.200), (-0.06, 0.60, 0.80), (-0.30, -0.80, 0.45), pole=(-0.50, 0.05, -0.50))
        _left(p, 'before')
    return 0.9, [(0.0, planted), (0.15, lowered), (0.27, back), (0.32, lambda p: back(p, 1.0)), (0.42, into), (0.53, lambda p: into(p, 1.0)), (0.70, out), (0.9, planted)]


def flinch():
    def struck(p):
        p.body(hips=(-8, -24, 4), trunk=(-14, -24, 9), look=(16, 40, -10), sink=0.085, aside=-0.045, ahead=-0.095)
        p.foot('R', 0.155, -0.220, out=44)
        p.foot('L', 0.108, 0.140, out=8, pitch=-8, lift=0.02)
        p.hand('R', (-0.500, 1.200, 0.420), (0.30, 1, 0.10), (0, 0, 1), pole=(-0.4, -0.5, -0.4))
        _left(p, 'before', more=0.12)
    return 0.5, [(0.0, planted), (0.10, struck), (0.20, struck), (0.5, planted)]


def fall():
    """As in fighters.py: a step back, onto the knees, over onto the side. The spear goes down with the hand."""
    def reel(p):
        p.body(hips=(-10, -10, 3), trunk=(-16, -18, 8), look=(22, 20, -12), sink=0.10, aside=-0.02, ahead=-0.13)
        p.foot('R', 0.150, -0.330, out=40)
        p.foot('L', 0.120, 0.130, out=10, pitch=-10, lift=0.02)
        p.hand('R', (-0.460, 1.200, 0.420), (0.30, 1, 0.10), (0, 0, 1), pole=(-0.4, -0.5, -0.4))
        _left(p, 'before', more=0.08)
    def knees(p):
        p.body(hips=(16, 6, 4), trunk=(28, 6, 6), look=(20, 0, -8), sink=0.465, aside=-0.01, ahead=-0.140)
        p.foot('R', 0.120, -0.440, out=8, pitch=62, lift=0.055)
        p.foot('L', 0.120, -0.380, out=10, pitch=60, lift=0.055)
        p.hand('R', (-0.440, 0.620, 0.170), (-0.55, 0.50, 0.68), (-0.40, -0.6, 0.6), pole=(-0.5, 0.1, -0.4))
        p.hand('L', (0.470, 0.480, 0.060), pole=(0.3, 0.0, -0.5), wrist=(-10, 4, 20))
    def lying(p, more=0.0):
        p.body(hips=(64, 22, -46), trunk=(8, 10, -14), look=(12, 14, -16), sink=0.800 + 0.012 * more, aside=-0.10, ahead=0.07)
        p.foot('R', 0.140, -0.560, out=20, pitch=70, lift=-0.010)
        p.foot('L', -0.020, -0.480, out=10, pitch=66, lift=0.015)
        p.hand('R', (-0.540, 0.090, 0.480), pole=(-0.4, 0.5, 0.2), wrist=(0, 10, -20))
        p.hand('L', (0.290, 0.270, 0.540), pole=(-0.6, -0.5, -0.6), wrist=(0, 0, 66))
    return 1.2, [(0.0, planted), (0.16, reel), (0.50, knees), (0.62, knees), (0.92, lying), (1.02, lambda p: lying(p, 1.0)), (1.2, lambda p: lying(p, 1.0))]


def brace():
    """On one knee behind the shield, the foot of the spear in the ground and its point raised against whoever comes"""
    def low(p, breath=0.0, turn=0.0):
        p.body(hips=(10, -22, 0), trunk=(15 - 2 * breath, -12 + turn * 0.3, 0), look=(-14, 30 + turn, 0), sink=0.345 - 0.008 * breath, ahead=-0.02)
        p.foot('R', 0.150, -0.310, out=24, pitch=48, lift=0.080)
        p.foot('L', 0.130, 0.195, out=8)
        p.hand('R', (-0.470, 0.690 + 0.008 * breath, 0.050), (-0.02, 0.52, 0.85), (-0.25, -0.75, 0.55), pole=(-0.45, 0.20, -0.45))
        if SHIELD: p.hand('L', (0.130, 0.835 + 0.008 * breath, 0.370), (0.2, 1, 0), (0.1, 0.05, 1), pole=(0.6, -0.3, -0.3))
        else: p.hand('L', (0.165, 0.745 + 0.008 * breath, 0.325), pole=(0.5, 0.05, -0.4), wrist=(8, 8, -40))
    k = lambda **a: (lambda p: low(p, **a))
    return 6.0, [(0.0, k()), (1.2, k(breath=1)), (2.2, k(turn=-28)), (3.4, k(turn=-32, breath=0.8)), (4.4, k(turn=22)), (5.2, k(turn=20, breath=0.8)), (6.0, k())]


def resting():
    """Sitting on the ground, a hand on the spear beside him"""
    def sit(p, breath=0.0, nod=0.0):
        p.body(hips=(-22, 6, 0), trunk=(36 - 3 * breath + 5 * nod, 4, 3), look=(8 + 16 * nod, -6, 4), sink=0.800, ahead=-0.16)
        p.foot('R', 0.170, 0.340, out=14)
        p.foot('L', 0.190, 0.250, out=20)
        p.hand('R', (-0.580, 0.300, 0.250), (0.20, 0.05, 1), (-0.35, -1, 0.10), pole=(-0.5, 0.35, -0.5))
        p.hand('L', (0.330, 0.400, 0.230), pole=(0.5, -0.05, -0.4), wrist=(-6, 20, 0))
    k = lambda **a: (lambda p: sit(p, **a))
    return 7.0, [(0.0, k()), (1.5, k(breath=1)), (3.0, k(nod=0.7)), (4.2, k(nod=1, breath=0.6)), (5.0, k(nod=0.1)), (6.0, k(breath=1)), (7.0, k())]


def actions(rig, shield=True):
    global SHIELD
    SHIELD = shield
    from rig import action
    out = {}
    slow = {'torso': 1, 'head': -2, 'hand.ik.L': 1, 'elbow.L': 1}
    for name, (seconds, keys) in idles().items(): out[name] = action(rig, name, seconds, keys, late=slow)
    for k, name in enumerate(('walk', 'walk2', 'walk3')): out[name] = action(rig, name, *run(k))
    seconds, keys = thrust()
    out['attack'] = action(rig, 'attack', seconds, keys, sharp=((0.32, 0.42),))
    for name, clip in (('hit', flinch), ('guard', brace), ('rest', resting)): out[name] = action(rig, name, *clip())
    seconds, keys = fall()
    out['die'] = action(rig, 'die', seconds, keys, cyclic=False)
    return out

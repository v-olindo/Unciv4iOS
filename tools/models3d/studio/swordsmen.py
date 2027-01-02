"""
How men with a short sword and a long shield stand, wait, run, strike, flinch and fall. The shield goes first: behind it the sword waits at the hip, point ahead, and thrusts past its edge.
Places in metres (aside, up, ahead); the right hand is at negative x.
"""
from fighters import _stride


def ready(p, breath=0.0, look=(4, 4, 0), sway=0.0, raised=0.0, shield=0.0):
    """Shield before him, sword low"""
    p.body(hips=(5, -30, 0), trunk=(8 - 2 * breath, -16 + sway * 18, -2), look=(look[0] - 4, look[1] + 38, look[2]), sink=0.090 - 0.008 * breath, aside=0.015 + sway * 0.05, ahead=0.02 + sway * 0.03)
    p.foot('R', 0.150, -0.235, out=44, pitch=7, lift=0.018)
    p.foot('L', 0.110, 0.205, out=6)
    p.hand('R', (-0.390, 1.000 + 0.010 * breath + raised, 0.070), (-0.02, 0.30, 1), (-0.35, -0.90, 0.30), pole=(-0.45, 0.10, -0.50))
    p.hand('L', (0.160 - sway * 0.04, 1.010 + 0.008 * breath + shield, 0.370), (0.03, 1, -0.04), (0.16, 0.05, 1), pole=(0.60, -0.45, -0.15))


def easy(p, breath=0.0, look=(3, 22, 2), sway=0.0, lift=0.0):
    """The shield beside the leg, the sword over the shoulder"""
    p.body(hips=(-3, 8, 5), trunk=(1 - 2 * breath, 6 + sway * 14, -7), look=(look[0], look[1], look[2] + 3), sink=0.036, aside=-0.055 + sway * 0.07)
    p.foot('R', 0.085, -0.030, out=18)
    p.foot('L', 0.180, 0.110, out=34)
    p.hand('R', (-0.365, 1.215 + 0.010 * breath + 0.035 * lift, 0.190), (-0.30, 0.80, -0.50), (0.10, 0.70, 0.70), pole=(-0.25, -0.90, -0.15))
    p.hand('L', (0.400, 0.965 + 0.006 * breath, 0.200), (0.03, 1, 0.05), (1, 0.05, 0.35), pole=(0.40, -0.25, -0.50))


def waiting(p, breath=0.0, look=(6, -14, -3), sway=0.0, wrist=0.0):
    """Weight on the left leg, the point down, the shield against the hip"""
    p.body(hips=(-2, -10, -5), trunk=(3 - 2 * breath, -6 + sway * 12, 6), look=look, sink=0.024, aside=0.055 - sway * 0.08)
    p.foot('R', 0.200, 0.115, out=36)
    p.foot('L', 0.080, -0.035, out=14)
    p.hand('R', (-0.400, 0.950 + 0.006 * breath, 0.140), pole=(-0.35, 0.10, -0.60), wrist=(6, 31, 10 + 18 * wrist))
    p.hand('L', (0.345, 1.000 + 0.008 * breath, 0.250), (0.05, 1, 0.05), (0.80, 0.05, 0.60), pole=(0.50, -0.35, -0.45))


def idles():
    def one():
        g = lambda **k: (lambda p: ready(p, **k))
        return [(0.0, g()), (1.0, g(breath=1)), (2.0, g(look=(3, 6, 0))), (2.8, g(breath=0.6, look=(2, 30, 3), sway=-0.5)), (4.2, g(look=(3, 34, 3), sway=-0.6)), (5.0, g(breath=1, look=(6, -12, 0), sway=0.4)), (5.9, g(shield=0.06, raised=0.03, look=(3, -4, 0), sway=0.3)),
                (6.4, g(shield=-0.02, look=(5, -4, 0), sway=0.4)), (7.5, g(breath=1, sway=0.2)), (8.6, g())]
    def two():
        g = lambda **k: (lambda p: easy(p, **k))
        return [(0.0, g()), (1.2, g(breath=1)), (2.3, g(look=(2, 28, 2))), (3.2, g(breath=0.7, look=(3, -20, -2), sway=-0.6)), (4.8, g(look=(2, -24, -2), sway=-0.7)), (5.7, g(breath=1, look=(8, 0, 0), sway=-0.2)), (6.2, g(lift=1, look=(6, 6, 0))), (6.5, g(lift=-0.1, look=(7, 8, 0))), (7.9, g(breath=1, sway=0.3)), (9.5, g())]
    def three():
        g = lambda **k: (lambda p: waiting(p, **k))
        return [(0.0, g()), (1.2, g(breath=1)), (2.4, g(look=(12, -22, -5), wrist=1)), (3.0, g(look=(14, -24, -5), wrist=-0.4)), (3.7, g(look=(13, -22, -5), wrist=0.7)), (4.8, g(breath=1, look=(0, 24, 3), sway=0.7)), (6.5, g(look=(0, 30, 3), sway=0.8)), (7.8, g(breath=0.8, look=(5, 6, 0), sway=0.3)), (9.2, g())]
    return dict(idle=(8.6, one()), idle2=(9.5, two()), idle3=(9.2, three()))


def run(kind):
    def left(p, c, b, far=0.0): p.hand('L', (0.215 + 0.03 * c + far, 1.005 + 0.018 * b, 0.330 + 0.045 * c), (0.06, 1, -0.02), (0.26 + far, 0, 1), pole=(0.60, -0.35, -0.35))
    def low(p, c, b):
        p.hand('R', (-0.400, 0.985 + 0.014 * b, 0.050 - 0.090 * c), (-0.04, 0.22, 1), (-0.30, -0.95, 0.20), pole=(-0.45, 0.10, -0.55))
        left(p, c, b)
    def shouldered(p, c, b):
        p.hand('R', (-0.370, 1.215 + 0.020 * b, 0.185 - 0.030 * c), (-0.30, 0.80, -0.50), (0.10, 0.70, 0.70), pole=(-0.25, -0.90, -0.20))
        p.hand('L', (0.420, 0.985 + 0.03 * abs(c) + 0.010 * b, 0.200 + 0.080 * c), (0.03, 1, 0.08), (1, 0.05, 0.35), pole=(0.40, -0.20, -0.50))
    def high(p, c, b):
        p.hand('R', (-0.430, 1.360 + 0.020 * b, 0.110 - 0.050 * c), pole=(-0.55, -0.20, 0.50), wrist=(0, 18, -60))
        left(p, c, b, 0.06)
    arms, lean = (low, shouldered, high)[kind], (16, 13, 18)[kind]
    return 0.72, [(0.72 * i / 12, lambda p, t=i / 12: _stride(p, t, lean, 0.085, 0.62, 0.20, arms)) for i in range(13)]


def stab():
    """The shield is pushed into the other, and the sword comes past its right edge from the hip"""
    def coil(p, more=0.0):
        p.body(hips=(0, -44, 0), trunk=(0, -30 - 4 * more, -6), look=(4, 70, 5), sink=0.120, aside=-0.02, ahead=-0.085 - 0.01 * more)
        p.foot('R', 0.150, -0.235, out=50)
        p.foot('L', 0.112, 0.235, out=3, pitch=14, lift=0.035)
        p.hand('R', (-0.400, 1.010, -0.215 - 0.02 * more), (-0.02, 0.06, 1), (-0.30, -1, 0.10), pole=(-0.35, 0.35, -0.45))
        p.hand('L', (0.175, 1.060, 0.380), (0.04, 1, -0.05), (0.10, 0.05, 1), pole=(0.58, -0.45, -0.20))
    def push(p):
        p.body(hips=(7, -18, 0), trunk=(9, -22, -3), look=(-4, 44, 2), sink=0.140, aside=0.01, ahead=0.090)
        p.foot('R', 0.145, -0.235, out=34, pitch=26, lift=0.055)
        p.foot('L', 0.112, 0.345, out=3)
        p.hand('R', (-0.390, 1.000, 0.030), (-0.02, 0.06, 1), (-0.30, -1, 0.10), pole=(-0.45, 0.20, -0.50))
        p.hand('L', (0.190, 1.100, 0.560), (0.02, 1, -0.10), (0.05, 0.05, 1), pole=(0.55, -0.40, -0.30))
    def into(p, more=0.0):
        p.body(hips=(13, 12, 0), trunk=(18 + 2 * more, 14, 3), look=(-14, -20, 0), sink=0.165, aside=0.020, ahead=0.165 + 0.01 * more)
        p.foot('R', 0.140, -0.235, out=24, pitch=40, lift=0.090)
        p.foot('L', 0.112, 0.350, out=3)
        p.hand('R', (-0.255, 1.010, 0.660 + 0.02 * more), (0.05, 0.10, 1), (-0.35, -1, 0.20), pole=(-0.50, 0.0, -0.50))
        p.hand('L', (0.400, 1.070, 0.330), (0.04, 1, 0.05), (0.75, 0.03, 0.70), pole=(0.35, -0.15, -0.55))
    def out(p):
        p.body(hips=(7, -12, 0), trunk=(11, -8, 0), look=(-4, 20, 0), sink=0.110, ahead=0.070)
        p.foot('R', 0.145, -0.225, out=36, pitch=16, lift=0.040)
        p.foot('L', 0.110, 0.270, out=5, lift=0.028)
        p.hand('R', (-0.410, 1.010, 0.170), (-0.02, 0.30, 1), (-0.35, -0.90, 0.30), pole=(-0.50, 0.05, -0.50))
        p.hand('L', (0.220, 1.040, 0.400), (0.03, 1, 0), (0.25, 0.05, 1), pole=(0.58, -0.40, -0.25))
    return 0.9, [(0.0, ready), (0.16, coil), (0.24, lambda p: coil(p, 1.0)), (0.33, push), (0.43, into), (0.54, lambda p: into(p, 1.0)), (0.71, out), (0.9, ready)]


def flinch():
    def struck(p):
        p.body(hips=(-7, -32, 4), trunk=(-13, -28, 9), look=(15, 44, -10), sink=0.105, aside=-0.040, ahead=-0.090)
        p.foot('R', 0.160, -0.240, out=46)
        p.foot('L', 0.110, 0.195, out=8, pitch=-8, lift=0.02)
        p.hand('R', (-0.470, 1.060, 0.000), pole=(-0.4, -0.2, -0.5), wrist=(10, 14, 30))
        p.hand('L', (0.110, 1.170, 0.330), (0.10, 1, -0.08), (0.05, 0.20, 1), pole=(0.6, -0.5, -0.1))
    return 0.5, [(0.0, ready), (0.10, struck), (0.20, struck), (0.5, ready)]


def fall():
    def reel(p):
        p.body(hips=(-10, -10, 3), trunk=(-16, -18, 8), look=(22, 20, -12), sink=0.10, aside=-0.02, ahead=-0.13)
        p.foot('R', 0.150, -0.330, out=40)
        p.foot('L', 0.120, 0.130, out=10, pitch=-10, lift=0.02)
        p.hand('R', (-0.520, 1.050, -0.040), pole=(-0.3, -0.3, -0.6), wrist=(16, 10, 20))
        p.hand('L', (0.180, 1.100, 0.280), (0.1, 1, 0), (0.1, 0.1, 1), pole=(0.6, -0.5, -0.1))
    def knees(p):
        p.body(hips=(16, 6, 4), trunk=(28, 6, 6), look=(20, 0, -8), sink=0.465, aside=-0.01, ahead=-0.140)
        p.foot('R', 0.120, -0.440, out=8, pitch=62, lift=0.055)
        p.foot('L', 0.120, -0.380, out=10, pitch=60, lift=0.055)
        p.hand('R', (-0.440, 0.540, 0.160), pole=(-0.5, 0.1, -0.4), wrist=(14, 22, 10))
        p.hand('L', (0.520, 0.560, 0.100), pole=(0.3, 0.0, -0.5), wrist=(-10, 4, 20))
    def lying(p, more=0.0):
        p.body(hips=(64, 22, -46), trunk=(8, 10, -14), look=(12, 14, -16), sink=0.800 + 0.012 * more, aside=-0.10, ahead=0.07)
        p.foot('R', 0.140, -0.560, out=20, pitch=70, lift=-0.010)
        p.foot('L', -0.020, -0.480, out=10, pitch=66, lift=0.015)
        p.hand('R', (-0.560, 0.090, 0.400), pole=(-0.4, 0.5, 0.2), wrist=(0, 20, -10))
        p.hand('L', (0.330, 0.290, 0.560), pole=(-0.6, -0.5, -0.6), wrist=(0, 0, 66))
    return 1.2, [(0.0, ready), (0.16, reel), (0.50, knees), (0.62, knees), (0.92, lying), (1.02, lambda p: lying(p, 1.0)), (1.2, lambda p: lying(p, 1.0))]


def brace():
    """On one knee, all of him behind the shield, whose foot is on the ground"""
    def low(p, breath=0.0, turn=0.0):
        p.body(hips=(10, -24, 0), trunk=(15 - 2 * breath, -12 + turn * 0.3, 0), look=(-14, 32 + turn, 0), sink=0.345 - 0.008 * breath, ahead=-0.02)
        p.foot('R', 0.150, -0.310, out=24, pitch=48, lift=0.080)
        p.foot('L', 0.130, 0.195, out=8)
        p.hand('R', (-0.450, 0.720 + 0.008 * breath, 0.060), (-0.02, 0.35, 1), (-0.25, -0.90, 0.40), pole=(-0.45, 0.20, -0.45))
        p.hand('L', (0.150, 0.620 + 0.004 * breath, 0.480), (0.02, 1, 0), (0.05, 0.05, 1), pole=(0.6, -0.15, -0.35))
    k = lambda **a: (lambda p: low(p, **a))
    return 6.0, [(0.0, k()), (1.2, k(breath=1)), (2.2, k(turn=-28)), (3.4, k(turn=-32, breath=0.8)), (4.4, k(turn=22)), (5.2, k(turn=20, breath=0.8)), (6.0, k())]


def resting():
    def sit(p, breath=0.0, nod=0.0):
        p.body(hips=(-22, 6, 0), trunk=(36 - 3 * breath + 5 * nod, 4, 3), look=(8 + 16 * nod, -6, 4), sink=0.800, ahead=-0.16)
        p.foot('R', 0.170, 0.340, out=14)
        p.foot('L', 0.190, 0.250, out=20)
        p.hand('R', (-0.330, 0.430, 0.300), pole=(-0.5, -0.05, -0.4), wrist=(10, 0, 30))
        p.hand('L', (0.480, 0.560, 0.260), (0.02, 1, 0), (0.8, 0.05, 0.6), pole=(0.5, -0.15, -0.4))
    k = lambda **a: (lambda p: sit(p, **a))
    return 7.0, [(0.0, k()), (1.5, k(breath=1)), (3.0, k(nod=0.7)), (4.2, k(nod=1, breath=0.6)), (5.0, k(nod=0.1)), (6.0, k(breath=1)), (7.0, k())]


def actions(rig):
    from rig import action
    out = {}
    slow = {'torso': 1, 'head': -2, 'hand.ik.R': 2, 'hand.ik.L': 1, 'elbow.R': 2, 'elbow.L': 1}
    for name, (seconds, keys) in idles().items(): out[name] = action(rig, name, seconds, keys, late=slow)
    for k, name in enumerate(('walk', 'walk2', 'walk3')): out[name] = action(rig, name, *run(k))
    seconds, keys = stab()
    out['attack'] = action(rig, 'attack', seconds, keys, sharp=((0.24, 0.43),))
    for name, clip in (('hit', flinch), ('guard', brace), ('rest', resting)): out[name] = action(rig, name, *clip())
    seconds, keys = fall()
    out['die'] = action(rig, 'die', seconds, keys, cyclic=False)
    return out

"""
How men with a weapon in the right hand and a shield on the left arm stand, wait, run, strike, flinch and fall. Each of a group his own way.
Places in metres (aside, up, ahead); the right hand is at negative x. Made into actions by rig.action.
"""
import math


def guard(p, breath=0.0, look=(6, 4, 0), sway=0.0, raised=0.0, shield=0.0):
    """Left foot and shield foremost, weight on bent knees, the club ready beside the head"""
    p.body(hips=(6, -24, 0), trunk=(9 - 2 * breath, -14 + sway * 20, -2), look=(look[0] - 4, look[1] + 30, look[2]), sink=0.085 - 0.008 * breath, aside=0.02 + sway * 0.05, ahead=0.02 + sway * 0.03)
    p.foot('R', 0.150, -0.235, out=42, pitch=7, lift=0.018)
    p.foot('L', 0.110, 0.205, out=6)
    p.hand('R', (-0.345, 1.235 + 0.012 * breath + raised, 0.150 - raised * 0.3), pole=(-0.30, -0.80, -0.25), wrist=(6, -10 - 60 * raised, 48))
    p.hand('L', (0.130 - sway * 0.05, 1.120 + 0.010 * breath + shield, 0.345), (0.10, 1, 0.0), (0.25, 0.05, 1), pole=(0.60, -0.55, -0.10))


def shouldered(p, breath=0.0, look=(0, 22, 2), sway=0.0, bounce=0.0, down=0.0):
    """Weight on the right leg, the axe over the shoulder, the shield let down against the thigh"""
    p.body(hips=(-3, 8, 5), trunk=(1 - 2 * breath + down * 8, 6 + sway * 14, -7), look=(look[0] + down * 14, look[1], look[2] + 3), sink=0.040, aside=-0.055 + sway * 0.07, ahead=-0.01)
    p.foot('R', 0.085, -0.030, out=18)
    p.foot('L', 0.180, 0.110, out=34)
    p.hand('R', (-0.325, 1.235 + 0.010 * breath + bounce * 0.035, 0.170), (-0.36, 0.66, -0.66), (0.10, 0.80, 0.60), pole=(-0.25, -0.90, -0.15))
    p.hand('L', (0.345, 0.955 + 0.006 * breath, 0.140), pole=(0.25, 0.10, -0.60), wrist=(-8, 6, 12))


def leaning(p, breath=0.0, look=(8, -16, -4), sway=0.0, wipe=0.0, swing=0.0):
    """Weight on the left leg, the club hanging from a loose arm, the shield on the hip"""
    p.body(hips=(-2, -10, -5), trunk=(3 - 2 * breath, -6 + sway * 12, 7), look=(look[0], look[1], look[2]), sink=0.024, aside=0.060 - sway * 0.08, ahead=0.0)
    p.foot('R', 0.205, 0.120, out=38)
    p.foot('L', 0.080, -0.035, out=14)
    p.hand('R', (-0.345 - 0.02 * swing, 0.990 + 0.006 * breath + 0.02 * abs(swing), 0.130 + 0.09 * swing), pole=(-0.35, 0.15, -0.60), wrist=(4, 29 - 16 * swing, 4))
    p.hand('L', (0.300 - 0.03 * wipe, 1.010 + 0.10 * wipe + 0.008 * breath, 0.215 + 0.06 * wipe), (0.10, 1, 0.10), (0.85, 0.05, 0.55), pole=(0.50, -0.35, -0.45))


def idles():
    def one():
        g = lambda **k: (lambda p: guard(p, **k))
        return [(0.0, g()), (0.9, g(breath=1)), (1.8, g(look=(4, 6, 0))), (2.5, g(breath=0.6, look=(2, 42, 3), sway=-0.5)), (3.9, g(look=(3, 46, 3), sway=-0.6, breath=0.2)), (4.7, g(breath=1, look=(7, -8, 0), sway=0.4)),
                (5.5, g(look=(7, -12, 0), sway=0.6, raised=0.03)), (6.1, g(raised=0.10, shield=0.05, breath=0.8, look=(4, 0, 0), sway=0.3)), (6.6, g(raised=-0.02, shield=-0.03, sway=0.5)), (7.5, g(breath=1, sway=0.2)), (8.4, g())]
    def two():
        g = lambda **k: (lambda p: shouldered(p, **k))
        return [(0.0, g()), (1.1, g(breath=1)), (2.2, g(look=(2, 26, 2))), (3.0, g(breath=0.7, look=(3, -30, -2), sway=-0.6)), (4.6, g(look=(2, -36, -2), sway=-0.7)), (5.4, g(breath=1, look=(8, 0, 0), sway=-0.2)),
                (5.9, g(bounce=1.0, look=(6, 6, 0))), (6.2, g(bounce=-0.1, look=(7, 8, 0))), (7.0, g(down=0.9, look=(10, 8, 0), breath=0.4)), (8.0, g(down=1, look=(12, 12, 0))), (8.9, g(breath=0.9, sway=0.3)), (9.8, g())]
    def three():
        g = lambda **k: (lambda p: leaning(p, **k))
        return [(0.0, g()), (1.2, g(breath=1)), (2.3, g(look=(12, -22, -5))), (3.1, g(swing=0.9, look=(20, -24, -4), breath=0.5)), (3.7, g(swing=-0.4, look=(18, -22, -4))), (4.3, g(swing=0.5, look=(14, -14, -3))), (5.0, g(breath=1, look=(0, 26, 3), sway=0.7)),
                (6.6, g(look=(0, 32, 3), sway=0.8)), (7.4, g(wipe=0.8, look=(5, 10, 0), sway=0.4, breath=0.8)), (8.1, g(wipe=0.2, look=(7, -4, -2), sway=0.2)), (9.1, g())]
    return dict(idle=(8.4, one()), idle2=(9.8, two()), idle3=(9.1, three()))


def _stride(p, t, lean, low, step, lift, arms):
    """One moment of a run on the spot. At 0 the right foot comes down ahead, at 0.5 the left one."""
    a = 2 * math.pi * t
    c, s2 = math.cos(a), math.cos(2 * a - 0.9)
    p.body(hips=(lean * 0.35, 9 * c, 3.0 * math.sin(a)), trunk=(lean * 0.65 + 2.0 * s2, -20 * c, -4.0 * math.sin(a)), look=(-lean * 0.72 - 1.5 * s2, 11 * c, 1.5 * math.sin(a)), sink=low + 0.022 * math.cos(2 * a), aside=-0.014 * math.sin(a))
    for side, at in (('R', t % 1), ('L', (t + 0.5) % 1)):
        if at < 0.40: p.foot(side, 0.075, step * (0.5 - at / 0.40), pitch=max(0, at - 0.22) * 200, lift=max(0, at - 0.22) * 0.5)
        else:
            k = (at - 0.40) / 0.60
            p.foot(side, 0.070, step * (-0.5 + (1 - math.cos(k * math.pi)) / 2), lift=0.09 * (1 - k) ** 2 + lift * math.sin(math.pi * k) ** 1.2, pitch=36 * (1 - k) ** 2 + 44 * math.sin(math.pi * k) * (1 - k) - 14 * k ** 3)
    arms(p, c, s2)


def run(kind):
    def warding(p, c, b):  # shield up before the chest, the club pumps beside him
        p.hand('R', (-0.345, 1.090 - 0.06 * c + 0.014 * b, 0.090 - 0.150 * c), pole=(-0.35, -0.15, -0.60), wrist=(4, -4 - 8 * c, 22))
        p.hand('L', (0.195 + 0.03 * c, 1.085 + 0.018 * b, 0.300 + 0.045 * c), (0.22, 1, 0.0), (0.34, 0, 1), pole=(0.60, -0.35, -0.35))
    def sloped(p, c, b):  # axe on the shoulder, the shield swings low
        p.hand('R', (-0.325, 1.240 + 0.020 * b, 0.170 - 0.030 * c), (-0.36, 0.66, -0.66), (0.10, 0.80, 0.60), pole=(-0.25, -0.90, -0.20))
        p.hand('L', (0.335, 0.985 + 0.05 * abs(c) + 0.010 * b, 0.105 + 0.170 * c), pole=(0.30, 0.05, -0.60), wrist=(-10, 4, 8))
    def charging(p, c, b):  # the club raised to the side, mouth open
        p.hand('R', (-0.410, 1.400 + 0.020 * b, 0.120 - 0.050 * c), pole=(-0.55, -0.15, 0.60), wrist=(0, 22, -66))
        p.hand('L', (0.300, 1.060 + 0.03 * abs(c) + 0.010 * b, 0.215 + 0.130 * c), (0.10, 1, 0.20), (0.80, 0.0, 0.60), pole=(0.50, -0.15, -0.60))
    arms = (warding, sloped, charging)[kind]
    lean = (17, 14, 19)[kind]
    return 0.72, [(0.72 * i / 12, lambda p, t=i / 12: _stride(p, t, lean, 0.085, 0.62, 0.20, arms)) for i in range(13)]


def blow():
    """An overhand stroke: coil back onto the rear leg, step in, hips before shoulders before the arm, all the weight behind it, and out again"""
    def coil(p, more=0.0):
        p.body(hips=(-2, -40, 0), trunk=(-9, -32 - 6 * more, -9), look=(7, 66, 6), sink=0.110, aside=-0.030, ahead=-0.075 - 0.01 * more)
        p.foot('R', 0.150, -0.235, out=46)
        p.foot('L', 0.115, 0.225, out=4, pitch=14, lift=0.030)
        p.hand('R', (-0.330, 1.640 + 0.02 * more, -0.135 - 0.02 * more), pole=(-0.55, -0.45, 0.35), wrist=(-22, -14, 20))
        p.hand('L', (0.200, 1.210, 0.345), (0.22, 1, 0.02), (0.15, 0.05, 1), pole=(0.55, -0.50, -0.20))
    def lead(p):  # the hips are already through, the arm still behind
        p.body(hips=(7, 6, 0), trunk=(-4, -30, -5), look=(8, 28, 2), sink=0.120, aside=0.020, ahead=0.085)
        p.foot('R', 0.145, -0.235, out=30, pitch=24, lift=0.055)
        p.foot('L', 0.115, 0.330, out=4)
        p.hand('R', (-0.330, 1.620, 0.130), pole=(-0.45, -0.35, 0.45), wrist=(-30, -16, 15))
        p.hand('L', (0.265, 1.140, 0.300), (0.18, 1, 0.05), (0.50, 0.05, 0.9), pole=(0.55, -0.35, -0.45))
    def through(p):
        p.body(hips=(14, 20, 0), trunk=(20, 20, 6), look=(-6, -20, 0), sink=0.150, aside=0.035, ahead=0.150)
        p.foot('R', 0.135, -0.235, out=22, pitch=42, lift=0.095)
        p.foot('L', 0.115, 0.335, out=4)
        p.hand('R', (-0.085, 1.250, 0.620), pole=(-0.50, -0.55, -0.20), wrist=(2, 24, 10))
        p.hand('L', (0.405, 1.070, 0.060), (0.05, 1, 0.15), (1, 0.03, 0.12), pole=(0.05, 0.02, -0.70))
    def follow(p):
        p.body(hips=(17, 26, 0), trunk=(30, 28, 8), look=(-14, -34, 0), sink=0.175, aside=0.040, ahead=0.160)
        p.foot('R', 0.135, -0.230, out=20, pitch=46, lift=0.105)
        p.foot('L', 0.115, 0.335, out=4)
        p.hand('R', (0.100, 0.870, 0.520), pole=(-0.60, -0.05, -0.15), wrist=(10, 31, 30))
        p.hand('L', (0.400, 1.030, 0.010), pole=(0.10, 0.05, -0.70), wrist=(-12, 4, 5))
    def back(p):
        p.body(hips=(8, -4, 0), trunk=(15, 2, 0), look=(-2, 6, 0), sink=0.110, aside=0.030, ahead=0.070)
        p.foot('R', 0.150, -0.235, out=34, pitch=18, lift=0.045)
        p.foot('L', 0.112, 0.270, out=5, lift=0.030)
        p.hand('R', (-0.260, 1.060, 0.300), pole=(-0.50, -0.35, -0.40), wrist=(6, 8, 30))
        p.hand('L', (0.250, 1.100, 0.260), (0.20, 1, 0.05), (0.50, 0.03, 0.9), pole=(0.55, -0.35, -0.40))
    return 0.9, [(0.0, guard), (0.18, coil), (0.25, lambda p: coil(p, 1.0)), (0.32, lead), (0.39, through), (0.47, follow), (0.56, follow), (0.72, back), (0.9, guard)]


def flinch():
    def struck(p):
        p.body(hips=(-8, -30, 4), trunk=(-14, -30, 9), look=(16, 44, -10), sink=0.105, aside=-0.045, ahead=-0.100)
        p.foot('R', 0.160, -0.240, out=46)
        p.foot('L', 0.110, 0.195, out=8, pitch=-8, lift=0.02)
        p.hand('R', (-0.440, 1.150, -0.020), pole=(-0.4, -0.4, -0.5), wrist=(10, 4, 30))
        p.hand('L', (0.060, 1.290, 0.290), (0.30, 1, -0.05), (0.05, 0.25, 1), pole=(0.6, -0.5, -0.1))
    return 0.5, [(0.0, guard), (0.10, struck), (0.20, struck), (0.5, guard)]


def fall():
    """Hit, a step back that does not hold him, down on the knees, over onto the side; weapon and shield slip with the hands"""
    def reel(p):
        p.body(hips=(-10, -10, 3), trunk=(-16, -18, 8), look=(22, 20, -12), sink=0.10, aside=-0.02, ahead=-0.13)
        p.foot('R', 0.150, -0.330, out=40)
        p.foot('L', 0.120, 0.130, out=10, pitch=-10, lift=0.02)
        p.hand('R', (-0.500, 1.080, -0.060), pole=(-0.3, -0.3, -0.6), wrist=(16, 10, 20))
        p.hand('L', (0.130, 1.180, 0.230), (0.3, 1, 0), (0.1, 0.1, 1), pole=(0.6, -0.5, -0.1))
    def knees(p):
        p.body(hips=(16, 6, 4), trunk=(28, 6, 6), look=(20, 0, -8), sink=0.465, aside=-0.01, ahead=-0.140)
        p.foot('R', 0.120, -0.440, out=8, pitch=62, lift=0.055)
        p.foot('L', 0.120, -0.380, out=10, pitch=60, lift=0.055)
        p.hand('R', (-0.400, 0.560, 0.160), pole=(-0.5, 0.1, -0.4), wrist=(14, 22, 10))
        p.hand('L', (0.360, 0.560, 0.140), pole=(0.3, 0.0, -0.5), wrist=(-10, 10, 5))
    def lying(p, more=0.0):
        p.body(hips=(64, 22, -46), trunk=(8, 10, -14), look=(12, 14, -16), sink=0.800 + 0.012 * more, aside=-0.10, ahead=0.07)
        p.foot('R', 0.140, -0.560, out=20, pitch=70, lift=-0.010)
        p.foot('L', -0.020, -0.480, out=10, pitch=66, lift=0.015)
        p.hand('R', (-0.540, 0.090, 0.480), pole=(-0.4, 0.5, 0.2), wrist=(0, 4, -40))
        p.hand('L', (0.290, 0.270, 0.540), pole=(-0.6, -0.5, -0.6), wrist=(0, 0, 66))
    return 1.2, [(0.0, guard), (0.16, reel), (0.50, knees), (0.62, knees), (0.92, lying), (1.02, lambda p: lying(p, 1.0)), (1.2, lambda p: lying(p, 1.0))]


def crouch():
    """Behind the shield, dug in"""
    def low(p, breath=0.0, turn=0.0):
        p.body(hips=(12, -20, 0), trunk=(18 - 2 * breath, -10 + turn * 0.3, 0), look=(-14, 26 + turn, 0), sink=0.330 - 0.008 * breath, aside=0.0, ahead=-0.02)
        p.foot('R', 0.150, -0.300, out=24, pitch=46, lift=0.085)
        p.foot('L', 0.130, 0.185, out=8)
        p.hand('R', (-0.405, 0.870 + 0.01 * breath, 0.170), pole=(-0.45, -0.5, -0.45), wrist=(10, 24, 46))
        p.hand('L', (0.130, 0.835 + 0.008 * breath, 0.370), (0.2, 1, 0), (0.1, 0.05, 1), pole=(0.6, -0.3, -0.3))
    k = lambda **a: (lambda p: low(p, **a))
    return 6.0, [(0.0, k()), (1.2, k(breath=1)), (2.2, k(turn=-30)), (3.4, k(turn=-34, breath=0.8)), (4.4, k(turn=24)), (5.2, k(turn=22, breath=0.8)), (6.0, k())]


def resting():
    """Sitting on the ground, arms on the knees"""
    def sit(p, breath=0.0, nod=0.0):
        p.body(hips=(-22, 6, 0), trunk=(36 - 3 * breath + 5 * nod, 4, 3), look=(8 + 16 * nod, -6, 4), sink=0.800, aside=0.0, ahead=-0.16)
        p.foot('R', 0.170, 0.340, out=14)
        p.foot('L', 0.190, 0.250, out=20)
        p.hand('R', (-0.290, 0.440, 0.330), pole=(-0.5, -0.05, -0.4), wrist=(16, 30, -35))
        p.hand('L', (0.330, 0.400, 0.230), pole=(0.5, -0.05, -0.4), wrist=(-6, 20, 0))
    k = lambda **a: (lambda p: sit(p, **a))
    return 7.0, [(0.0, k()), (1.5, k(breath=1)), (3.0, k(nod=0.7)), (4.2, k(nod=1, breath=0.6)), (5.0, k(nod=0.1)), (6.0, k(breath=1)), (7.0, k())]


def actions(rig):
    """All clips of somebody with a weapon for one hand and a shield"""
    from rig import action
    out = {}
    slow = {'torso': 1, 'head': -2, 'hand.ik.R': 2, 'hand.ik.L': 1, 'elbow.R': 2, 'elbow.L': 1}
    for name, (seconds, keys) in idles().items(): out[name] = action(rig, name, seconds, keys, late=slow)
    for k, name in enumerate(('walk', 'walk2', 'walk3')): out[name] = action(rig, name, *run(k))
    seconds, keys = blow()
    out['attack'] = action(rig, 'attack', seconds, keys, sharp=((0.25, 0.39),))
    seconds, keys = flinch()
    out['hit'] = action(rig, 'hit', seconds, keys)
    seconds, keys = fall()
    out['die'] = action(rig, 'die', seconds, keys, cyclic=False)
    seconds, keys = crouch()
    out['guard'] = action(rig, 'guard', seconds, keys, late=slow)
    seconds, keys = resting()
    out['rest'] = action(rig, 'rest', seconds, keys, late=slow)
    return out

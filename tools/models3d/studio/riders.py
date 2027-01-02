"""
How riders with a spear and a round shield sit, and what their horses do under them. Hands in metres as for a man on foot (aside, up, ahead), see mounted.Poser; hooves from where they stand.
In the game the legs of the horse are worked out on the way (Gaits.kt); the walk here is for devices that take it as it is.
"""
import math


def _spear(p, breath=0.0, up=1.115, ahead=0.225, lean=0.06): p.hand('R', (-0.345, up + 0.006 * breath, ahead), (-0.03, 1, lean), (0.10, 0.02, 1), pole=(-0.45, -0.45, -0.45))
def _shield(p, breath=0.0, up=1.060, out=0.345, ahead=0.215): p.hand('L', (out, up + 0.006 * breath, ahead), (0.06, 1, 0.06), (0.90, 0.05, 0.42), pole=(0.45, -0.45, -0.45))


def waiting(p, breath=0.0, look=(4, 0, 0), sway=0.0, nod=0.0, tail=0.0, ease=0.0, paw=0.0, ears=0.0):
    """[ease]: how far a hind leg rests, [paw]: a foreleg scrapes, [nod]: the horse's head down"""
    p.horse(up=-0.012 - 0.010 * ease, roll=1.6 * ease, aside=-0.012 * ease, neck=(26 * nod, 5 * ears, 0), head=(-6 * nod + 3 * breath, 6 * ears, 3 * ears), tail=(4, 10 * tail, 7 * tail))
    for leg, s in (('fore', 'R'), ('hind', 'R')): p.hoof(leg, s)
    p.hoof('hind', 'L', ahead=0.06 * ease, up=0.018 * ease, flex=20 * ease)
    p.hoof('fore', 'L', ahead=0.16 * paw, up=0.20 * max(0.0, paw) ** 0.7, flex=40 * max(0.0, paw))
    p.body(trunk=(3 - 2 * breath, 2 + sway * 14, 1 + 2 * sway), look=look)
    _spear(p, breath)
    _shield(p, breath)


def idles():
    g = lambda **k: (lambda p: waiting(p, **k))
    one = [(0.0, g()), (1.2, g(breath=1, tail=0.6)), (2.0, g(look=(3, 26, 2), sway=0.5, tail=-0.5, nod=0.12)), (3.4, g(breath=0.8, look=(3, 30, 2), sway=0.6, nod=0.35, ears=0.6)), (4.2, g(nod=-0.10, look=(5, 6, 0), tail=0.8)),
           (4.9, g(nod=0.30, tail=-0.8, breath=0.5)), (6.2, g(breath=1, look=(2, -28, -2), sway=-0.6, ears=-0.6)), (7.8, g(look=(2, -32, -2), sway=-0.7, nod=0.10, tail=0.4)), (9.2, g())]
    two = [(0.0, g(ease=1)), (1.3, g(ease=1, breath=1, tail=0.7)), (2.4, g(ease=1, look=(10, 14, 2), nod=0.5)), (3.4, g(ease=0.3, nod=0.15, look=(4, 0, 0))), (3.9, g(paw=0.9, nod=0.1, look=(8, 2, 0))), (4.2, g(paw=-0.5, nod=0.2, look=(9, 2, 0))),
           (4.5, g(paw=0.8, nod=0.1, look=(8, 2, 0))), (4.8, g(paw=-0.4, nod=0.2, tail=0.6, look=(8, 2, 0))), (5.3, g(breath=0.8, tail=-0.6)), (7.0, g(ease=0.6, look=(2, -30, -2), sway=-0.5, breath=1)), (8.8, g(ease=1))]
    three = [(0.0, g()), (1.4, g(breath=1, nod=0.6)), (2.8, g(nod=1.5, look=(14, 4, 0), tail=0.5)), (4.2, g(nod=1.65, breath=0.8, look=(12, 20, 2), sway=0.4, tail=-0.6, ears=0.5)), (5.6, g(nod=1.5, look=(4, 30, 2), sway=0.5, ears=-0.4)),
             (6.6, g(nod=0.1, breath=0.9, tail=0.7)), (8.2, g(look=(3, -24, 0), sway=-0.5, ease=0.5)), (9.6, g())]
    return dict(idle=(9.2, one), idle2=(8.8, two), idle3=(9.6, three))


GAIT = dict(beats={('hind', 'L'): 0.0, ('fore', 'R'): 0.0, ('hind', 'R'): 0.50, ('fore', 'L'): 0.50}, down=0.42, step=0.80, lift=0.19)


def _hooves(p, t, g, k_=1.0):
    for (leg, side), beat in g['beats'].items():
        at = (t - beat) % 1
        if at < g['down']:
            k = at / g['down']
            p.hoof(leg, side, g['step'] * (0.5 - k), 0.012 * max(0.0, k - 0.75) * 4, 26 * max(0.0, k - 0.72) / 0.28)
        else:
            k = (at - g['down']) / (1 - g['down'])
            up = math.sin(math.pi * k ** 0.85)
            p.hoof(leg, side, g['step'] * (-0.5 + (1 - math.cos(math.pi * k)) / 2), 0.012 * (1 - k) + g['lift'] * up * (1.15 if leg == 'fore' else 0.85), 26 * (1 - k) ** 2 + 66 * up * (1 - k * 0.55) * (1 if leg == 'fore' else 0.8))


def trot():
    def step(p, t):
        a = 2 * math.pi * t
        p.horse(up=-0.025 + 0.028 * math.cos(2 * a - 2.6), roll=1.0 * math.sin(a), neck=(3 + 1.5 * math.sin(2 * a), 0, 0), head=(-2, 0, 0), tail=(17 + 5 * math.sin(a + 1), 8 * math.sin(a), 0))
        _hooves(p, t, GAIT)
        b = math.cos(2 * a - 1.9)
        p.body(trunk=(9 + 2 * b, 0, 0), look=(-5 - b, 0, 0))
        _spear(p, 2 * b, lean=0.16)
        _shield(p, 2 * b)
    return 0.70, [(0.70 * i / 16, lambda p, t=i / 16: step(p, t)) for i in range(17)]


def thrust():
    """The horse gathers itself and springs, the spear comes from behind the hip, low past its neck, with the weight of both"""
    def base(p): waiting(p)
    def gather(p, more=0.0):
        p.horse(up=-0.050, ahead=-0.060, pitch=-7 - 2 * more, neck=(-10, 0, 0), head=(12, 0, 0), tail=(12, 6, 0))
        p.hoof('fore', 'R', 0.06, 0.16 + 0.05 * more, 46)
        p.hoof('fore', 'L', 0.02, 0.05, 20)
        for s in 'RL': p.hoof('hind', s, 0.05)
        p.body(trunk=(-2, -34 - 4 * more, -3), look=(4, 32, 2))
        p.hand('R', (-0.385, 1.060, -0.160 - 0.03 * more), (0.02, 0.05, 1), (-0.30, -1, 0.10), pole=(-0.35, 0.35, -0.45))
        _shield(p, 0, 1.17, 0.300, 0.290)
    def strike(p, more=0.0):
        p.horse(up=-0.020, ahead=0.200, pitch=5, neck=(12, 0, 0), head=(-14, 0, 0), tail=(22, -6, 0))
        p.hoof('fore', 'R', 0.48, 0.02)
        p.hoof('fore', 'L', 0.26, 0.05, 30)
        for s, k in (('R', 0.02), ('L', -0.06)): p.hoof('hind', s, k, 0.02, 26)
        p.body(trunk=(24 + 3 * more, 26, 3), look=(-18, -24, 0))
        p.hand('R', (-0.285, 1.020 - 0.01 * more, 0.560 + 0.02 * more), (0.05, -0.10, 1), (-0.35, -1, 0.20), pole=(-0.50, 0.00, -0.50))
        _shield(p, 0, 1.08, 0.360, 0.140)
    def back(p):
        p.horse(up=-0.018, ahead=0.080, pitch=-1, neck=(2, 0, 0), head=(2, 0, 0), tail=(16, 4, 0))
        p.hoof('fore', 'R', 0.18, 0.04, 20)
        p.hoof('fore', 'L', 0.12)
        for s in 'RL': p.hoof('hind', s, 0.02)
        p.body(trunk=(10, 4, 1), look=(-4, -4, 0))
        p.hand('R', (-0.320, 1.110, 0.290), (-0.06, 0.60, 0.80), (-0.30, -0.80, 0.45), pole=(-0.50, 0.05, -0.50))
        _shield(p)
    return 0.9, [(0.0, base), (0.20, gather), (0.28, lambda p: gather(p, 1.0)), (0.42, strike), (0.54, lambda p: strike(p, 1.0)), (0.72, back), (0.9, base)]


def flinch():
    def base(p): waiting(p)
    def struck(p):
        p.horse(up=-0.03, ahead=-0.09, pitch=-4, roll=3, neck=(-16, 8, 0), head=(16, 0, 4), tail=(4, 14, 8))
        p.hoof('fore', 'R', -0.04, 0.10, 36)
        p.hoof('fore', 'L', 0.0)
        for s in 'RL': p.hoof('hind', s, -0.03)
        p.body(trunk=(-14, -18, 8), look=(14, 22, -8))
        p.hand('R', (-0.420, 1.160, 0.130), (-0.16, 1, 0.20), (0.10, 0.05, 1), pole=(-0.45, -0.40, -0.45))
        _shield(p, 0, 1.24, 0.220, 0.310)
    return 0.5, [(0.0, base), (0.10, struck), (0.20, struck), (0.5, base)]


def fall():
    """Its forelegs give way, it goes down on its left side and he with it"""
    def base(p): waiting(p)
    def rear(p):
        p.horse(up=0.02, ahead=-0.10, pitch=-14, roll=4, neck=(-22, 0, 0), head=(20, 0, 0), tail=(6, 0, 0))
        p.hoof('fore', 'R', 0.16, 0.34, 70)
        p.hoof('fore', 'L', 0.08, 0.28, 60)
        for s in 'RL': p.hoof('hind', s, 0.06)
        p.body(trunk=(-10, -10, 6), look=(16, 10, -8))
        p.hand('R', (-0.470, 1.280, 0.080), pole=(-0.45, -0.30, -0.50), wrist=(10, 6, 20))
        _shield(p, 0, 1.25, 0.400, 0.230)
    def knees(p):
        p.horse(up=-0.50, ahead=0.06, pitch=16, roll=24, aside=0.10, neck=(14, 8, 0), head=(-8, 0, 0), tail=(10, 0, 0))
        p.hoof('fore', 'R', -0.34, 0.02, 84, roll=16)
        p.hoof('fore', 'L', -0.30, 0.02, 84, roll=16)
        for s, o in (('R', 0.06), ('L', -0.10)): p.hoof('hind', s, 0.20, out=o)
        p.body(trunk=(16, 0, 12), look=(10, 0, -8))
        p.hand('R', (-0.480, 1.140, 0.250), pole=(-0.5, -0.1, -0.4), wrist=(8, 20, 20))
        _shield(p, 0, 1.18, 0.480, 0.180)
    def down(p, more=0.0):
        p.horse(up=-0.735 - 0.01 * more, ahead=0.02, pitch=2, roll=83 + 2 * more, aside=0.28, neck=(20, 2, 10 + 4 * more), head=(-4, 0, 0), tail=(6, 0, 16))
        for leg, a in (('fore', 0.10), ('hind', -0.06)):
            p.hoof(leg, 'L', a + 0.05, -0.075, 26, out=-0.72, roll=84)
            p.hoof(leg, 'R', a - 0.10, 0.10, 34, out=0.44, roll=80)
        p.body(trunk=(10, 6, 10 + 3 * more), look=(10, 10, 6))
        p.hand('R', (-0.300, 1.240, 0.420), pole=(-0.4, 0.3, 0.2), wrist=(0, 20, 0))
        p.hand('L', (0.420, 1.380, 0.360), pole=(0.3, 0.4, 0.3), wrist=(0, 10, 30))
    return 1.2, [(0.0, base), (0.18, rear), (0.52, knees), (0.92, down), (1.02, lambda p: down(p, 1.0)), (1.2, lambda p: down(p, 1.0))]


def watching():
    """Dug in: the horse stands square, the spear is levelled over its neck, the shield up"""
    def low(p, breath=0.0, turn=0.0, tail=0.0):
        p.horse(up=-0.03, neck=(-4 + 2 * breath, turn * 0.15, 0), head=(6, turn * 0.1, 0), tail=(6, 8 * tail, 5 * tail))
        for leg, s, a in (('fore', 'R', 0.06), ('fore', 'L', -0.04), ('hind', 'R', -0.05), ('hind', 'L', 0.06)): p.hoof(leg, s, a)
        p.body(trunk=(12 - 2 * breath, -18 + turn * 0.3, 0), look=(-8, 18 + turn, 0))
        p.hand('R', (-0.380, 1.050 + 0.006 * breath, 0.040), (0.03, 0.08, 1), (-0.30, -1, 0.10), pole=(-0.45, 0.15, -0.55))
        _shield(p, breath, 1.19, 0.290, 0.300)
    k = lambda **a: (lambda p: low(p, **a))
    return 6.0, [(0.0, k()), (1.2, k(breath=1, tail=0.6)), (2.2, k(turn=-26)), (3.4, k(turn=-30, breath=0.8, tail=-0.6)), (4.4, k(turn=22)), (5.2, k(turn=20, breath=0.8, tail=0.4)), (6.0, k())]


def dozing():
    """Both asleep on their feet: the horse's head hangs, a hind leg rests, his chin is on his chest"""
    k = lambda breath=0.0, nod=0.0, tail=0.0: (lambda p: (waiting(p, breath=breath, look=(24 + 8 * nod, -4, 5), nod=1.0 + 0.10 * nod, ease=1, tail=tail), p.body(trunk=(13 - 3 * breath + 4 * nod, 2, 3), look=(24 + 8 * nod, -4, 5)), _spear(p, breath, lean=0.10), _shield(p, breath, 1.02)))
    return 7.0, [(0.0, k()), (1.6, k(breath=1)), (3.0, k(nod=0.7, tail=0.5)), (4.2, k(nod=1, breath=0.6)), (5.0, k(nod=0.1, tail=-0.4)), (6.0, k(breath=1)), (7.0, k())]


def actions(rig):
    from rig import action
    out = {}
    slow = {'torso': 1, 'head': -2, 'poll': 2, 'tail': 3}
    for name, (seconds, keys) in idles().items(): out[name] = action(rig, name, seconds, keys, late=slow)
    out['walk'] = action(rig, 'walk', *trot())
    seconds, keys = thrust()
    out['attack'] = action(rig, 'attack', seconds, keys, sharp=((0.28, 0.42),))
    out['hit'] = action(rig, 'hit', *flinch())
    seconds, keys = fall()
    out['die'] = action(rig, 'die', seconds, keys, cyclic=False)
    out['guard'] = action(rig, 'guard', *watching(), late=slow)
    out['rest'] = action(rig, 'rest', *dozing(), late=slow)
    return out

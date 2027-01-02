"""
How crossbowmen wait, span, run, shoot, kneel and fall. References: docs/ios-port/units/refs/Crossbowman.md. The origin of the weapon is its trigger.
The string is at the nut when its bone is at rest; [LOOSE] is where it goes when it is let go.
"""
import math
from drills import GONE, Drill, Free, On, Pose, all_actions, falling, going_fast, rested, struck, to_the_eye
from longarms import DRAW

LOOSE = ((0.0, 0.0, DRAW * 1.1), (0.0, 0.0, 0.0))
SPANNED, SHOT = {}, {'string': LOOSE, 'bolt': GONE}
GRIP = dict(along=-0.165, off=(0.0, 0.048), slide=0, pole=(-0.55, -0.50, -0.30))   # around tiller and trigger bar
FORE = dict(along=0.165, off=(0.0, 0.036), pole=(0.45, -0.65, -0.10))


def ready(breath=0.0, look=(3, 4, 0), sway=0.0, down=0.0):
    """Low across the body, spanned, a bolt on it, the bow ahead and to the left"""
    return Pose(hips=(0, -22 + sway * 4, 1), trunk=(4 - 2 * breath, -10 + sway * 9, -2), look=(look[0] + breath, look[1] + 26, look[2]), sink=0.040, aside=sway * 0.03, ahead=0.0, R=(0.125, -0.120, 40, 0, 0), L=(0.115, 0.135, 10, 0, 0),
                at=(-0.055 + 0.02 * sway, 1.085 + 0.008 * breath, 0.285), way=(0.42, -0.10 - 0.20 * down, 0.88), top=(-0.10, 1, 0.12), right=On(**GRIP), left=On(**FORE), parts=SPANNED)


def shouldered(breath=0.0, look=(0, 10, 0), sway=0.0, arm=None):
    """Over the right shoulder, bow behind, held near its end; the other hand at the belt"""
    way = (0.05, 0.60, -0.80)
    hand = (-0.245, 1.130 + 0.006 * breath, 0.290)
    return Pose(hips=(-2, 8, 4), trunk=(1 - 2 * breath, 4 + sway * 10, -5), look=(look[0], look[1], look[2] + 2), sink=0.030, aside=-0.045 + sway * 0.05, ahead=0.0, R=(0.085, -0.030, 16, 0, 0), L=(0.165, 0.105, 32, 0, 0),
                at=tuple(h + w * 0.44 for h, w in zip(hand, way)), way=way, top=(-0.15, 0.78, 0.60), right=On(-0.44, off=(0, 0.030), pole=(-0.40, -0.72, -0.25)),
                left=arm or Free((0.215, 1.005 + 0.006 * breath, 0.085), (-0.75, 0.15, 0.62), pole=(0.60, -0.02, -0.42)), parts={'string': LOOSE, 'bolt': GONE})


def spanning(bent=0.0, drawn=0.0, look=(0, 0, 0), hooked=False):
    """His foot in the stirrup, the hook of his belt in the string, held there by the right hand, the left on the end of the tiller: he goes down with a round back, and what draws it is that he stands up"""
    b = bent
    return Pose(hips=(6 + 20 * b, 0, 0), trunk=(12 + 34 * b, 0, 0), look=(14 - 20 * b + look[0], look[1], look[2]), sink=0.035 + 0.250 * b, aside=-0.02, ahead=-0.020 - 0.100 * b, R=(0.050, 0.265, 8, 0.012, 0), L=(0.160, -0.110 - 0.02 * b, 30, 0, 0),
                at=(-0.040, 0.545, 0.335 + 0.03 * b), way=(0.0, -1, 0.10 + 0.05 * (1 - b)), top=(0, 0.05, 1),
                right=On(LOOSE[0][2] * (1 - drawn) - 0.015, off=(0.045, -0.035), way=(1, 0, 0), pole=(-0.62, 0.10, -0.25), slide=0) if hooked else Free((-0.075, 0.900, 0.235), (0.9, 0.1, 0.3), pole=(-0.60, -0.10, -0.35)), left=On(-0.400, off=(0.0, 0.030), flip=True, pole=(0.60, 0.05, -0.25)),
                parts={'string': ((0, 0, LOOSE[0][2] * (1 - drawn)), (0, 0, 0)), 'bolt': GONE})


def loading():
    """A bolt from the quiver at his hip into the groove"""
    held = ready(look=(22, -10, 0))
    fetch = held.but(right=Free((-0.285, 0.990, -0.020), (0.05, 0.9, 0.35), pole=(-0.55, -0.10, -0.45)), parts={'string': ((0, 0, 0), (0, 0, 0)), 'bolt': GONE}, look=(24, -34, 0))
    place = held.but(right=Free((0.015, 1.215, 0.375), (0.42, -0.1, 0.88), pole=(-0.60, -0.45, -0.15)), look=(26, 4, 0), parts={'string': ((0, 0, 0), (0, 0, 0)), 'bolt': GONE})
    there = place.but(parts={})
    return fetch, place, there


def idles():
    r, s, g = ready, shouldered, spanning
    empty = {'string': ((0, 0, 0), (0, 0, 0)), 'bolt': GONE}
    fetch, place, there = loading()
    nose = Free((0.075, 1.575, 0.185), (-0.35, 0.9, 0.1), pole=(0.55, -0.60, 0.05))
    return dict(
        idle=(9.2, [(0.0, r()), (1.2, r(breath=1)), (2.4, r(look=(2, 24, 2), sway=0.4)), (3.5, r(breath=0.8, look=(1, 30, 2), sway=0.5)), (4.7, r(look=(22, 2, 0), down=0.2)), (5.7, r(breath=0.7, look=(24, 4, 0), down=0.3)), (6.9, r(look=(2, -18, -1), sway=-0.4)), (8.1, r(breath=1, look=(3, -10, 0))), (9.2, r())]),
        idle2=(9.8, [(0.0, s()), (1.2, s(breath=1)), (2.5, s(look=(-1, 32, 3), sway=0.5)), (3.7, s(breath=0.8, look=(0, 36, 3), sway=0.6)), (4.8, s(look=(6, 4, 0), arm=nose)), (5.3, s(look=(8, 4, 0), arm=nose, breath=0.4)), (6.4, s(look=(3, -14, 0))), (7.6, s(breath=1, look=(1, -26, -2), sway=-0.4)), (8.8, s(look=(2, 2, 0))), (9.8, s())]),
        # The long work of getting ready: down, up with the string, a bolt from the quiver, a look around, and for its own good the bow is eased again
        idle3=(13.5, [(0.0, g()), (0.9, g(0.95, hooked=True)), (1.4, g(1.0, hooked=True)), (2.3, g(0.25, 0.75, look=(-6, 0, 0))), (2.8, g(0.0, 1.0)), (3.9, r(look=(18, 0, 0)).but(parts=empty)), (4.8, fetch), (5.2, fetch), (6.1, place), (6.35, there), (7.3, r(look=(4, 8, 0))), (8.3, r(breath=1, look=(1, 26, 2), sway=0.4)),
                       (9.4, r(look=(3, -14, 0), sway=-0.3)), (10.2, place.but(parts={})), (10.4, place), (11.3, g(0.0, 1.0)), (12.3, g(0.95, 0.10, hooked=True)), (12.7, g(0.95, 0.0, hooked=True)), (13.5, g())]))


def run(k):
    def port(t, p):
        a = 2 * math.pi * t
        c, b = math.cos(a), math.cos(2 * a - 0.9)
        x, y, z = p.at
        return p.but(at=(x + 0.012 * c, y + 0.016 * b, z + 0.010 * c), way=(p.way[0] + 0.05 * c, p.way[1] + 0.03 * b, p.way[2]))
    def arm(t, p):
        a = 2 * math.pi * t
        c = math.cos(a)
        return port(t, p).but(left=Free((0.325 - 0.03 * max(0, c), 0.960 + 0.070 * abs(c), 0.090 + 0.210 * c), (-0.05, 0.30 + 0.35 * c, 1), pole=(0.40, 0.05, -0.55)))
    if k == 1: return going_fast(shouldered(look=(0, 2, 0)), moved=arm, lean=10)
    carried = ready(look=(0, 0, 0)).but(hips=(0, -4, 0), trunk=(4, -4, 0), look=(0, 8, 0), at=(-0.120, 0.940, 0.330), way=(0.56, -0.08, 0.82), top=(-0.05, 1, 0.20), parts={'string': ((0, 0, 0), (0, 0, 0)), 'bolt': GONE} if k else {})
    return going_fast(carried, moved=port, lean=(14, 0, 17)[k])


AIMS = {}  # of the people in hand, see aims.py


def aimed(**how): return to_the_eye(_aimed(**how), _aimed(), AIMS.get('aim'))


def _aimed(more=0.0, kick=0.0, after=0.0, breath=0.0, turn=0.0, low=0.0):
    """Side on, the end of the tiller over the shoulder, his cheek on the thumb, looking along the bolt"""
    return Pose(hips=(2, -22, 0), trunk=(5 - 5 * kick, -12 + turn, -3 + 2 * kick), look=(4 + 2 * kick, 32 - turn, -13), sink=0.060 + low, aside=0.0, ahead=0.010 - 0.025 * kick, R=(0.130, -0.220, 38, 0, 0), L=(0.110, 0.200, 8, 0, 0),
                at=(-0.118, 1.490 - low - 0.10 * after + 0.006 * breath, 0.325 - 0.030 * kick), way=(0.015, 0.015 + 0.055 * kick - 0.35 * after, 1), top=(-0.05, 1, 0), right=On(**{**GRIP, 'pole': (-0.60, -0.60, -0.05)}), left=On(**{**FORE, 'pole': (0.30, -0.80, -0.10)}), parts=SPANNED)


def shot():
    """Up to the shoulder, a breath, the bar is squeezed at 0.5 s. The bow jumps forward in his hands and up a little"""
    loosed = aimed(kick=1.0).but(parts=SHOT)
    return 0.9, [(0.0, ready(look=(0, 0, 0))), (0.20, aimed(after=0.15)), (0.34, aimed()), (0.495, aimed()), (0.5, aimed().but(parts=SPANNED)), (0.5333, loosed), (0.62, aimed(kick=0.5).but(parts=SHOT)), (0.76, aimed(after=0.5).but(parts=SHOT)), (0.9, ready(look=(0, 0, 0)).but(parts=SHOT))]


def _knelt(breath=0.0, turn=0.0):
    return Pose(hips=(4, -24, 0), trunk=(12 - 2 * breath, -10 + turn * 0.6, -3), look=(-2, 32 + turn * 0.3, -11), sink=0.440, aside=0.0, ahead=-0.02, R=(0.120, -0.395, 24, 0.080, 54), L=(0.115, 0.225, 8, 0, 0), at=(-0.105, 1.050 + 0.006 * breath, 0.345), way=(0.02 + 0.006 * turn, 0.0, 1), top=(-0.05, 1, 0),
                right=On(**{**GRIP, 'pole': (-0.60, -0.60, -0.05)}), left=On(**{**FORE, 'pole': (0.25, -0.85, -0.05)}), parts=SPANNED)


def kneeling():
    """On the right knee, the left elbow on the other, aimed"""
    def low(**how): return to_the_eye(_knelt(**how), _knelt(), AIMS.get('kneel'))
    return 6.0, [(0.0, low()), (1.2, low(breath=1)), (2.3, low(turn=-14)), (3.5, low(turn=-18, breath=0.8)), (4.5, low(turn=12)), (5.3, low(turn=10, breath=0.8)), (6.0, low())]


def actions(poser, drop, aim=None, kneel=None):
    AIMS.update(aim=aim, kneel=kneel)
    d = Drill(poser, drop, parts=('string', 'bolt'))
    steady = ready(look=(0, 0, 0))
    return all_actions(d, {**idles(), 'walk': run(0), 'walk2': run(1), 'walk3': run(2), 'attack': shot(), 'hit': struck(steady), 'die': falling(steady, parts=SHOT), 'guard': kneeling(),
                           'rest': rested(at=(0.02, 0.560, 0.300), way=(0.80, 0.02, 0.45), top=(0, 1, 0), right=On(-0.20, off=(0, 0.045), pole=(-0.5, -0.15, -0.4)), left=On(0.10, off=(0, -0.030), pole=(0.5, -0.05, -0.4)), parts={'string': LOOSE, 'bolt': GONE})})

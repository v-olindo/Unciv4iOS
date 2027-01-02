"""
The drill of musketeers, after Jacob de Gheyn's Wapenhandelinghe (1607): plate 1 marching with the musket on the left shoulder and the fork as a staff, 43 standing ready, 12 giving fire, 6 and 10 at the pan,
23 and 29 charging and ramming with the musket trailed at the left side. References: docs/ios-port/units/refs/Musketman.md. The origin of the gun is its trigger, that of the fork where the gun lies in it.
"""
import math
from drills import GONE, Drill, Free, On, Pose, all_actions, falling, going, sitting, struck, to_the_eye

WRIST = dict(along=-0.095, off=(0.0, 0.020), slide=0)


def fork_to(top, foot):
    way = tuple(a - b for a, b in zip(top, foot))
    n = math.sqrt(sum(x * x for x in way))
    return top, tuple(x / n for x in way)


def on_fork(at, way, along, foot, drop=0.040):
    """The fork under the gun, its spike on the ground at [foot]"""
    top = tuple(a + w * along for a, w in zip(at, way))
    return fork_to((top[0], top[1] - drop, top[2]), foot)


class Musketeer:
    """[gun]: see longarms.Gun. [fork]: or else the gun is light enough to be held up"""
    def __init__(self, gun, fork=True): self.gun, self.fork = gun, fork

    def parts(self, fork=None, rod=None, fire=False):
        out = {'flash': ((0, 0, 0), (0, 0, 0)) if fire else GONE}
        if rod: out['rod'] = rod
        if self.fork: out['fork'] = fork
        return out

    # Standing ready, the gun in its fork, the butt at the hip (43)
    def ready(self, breath=0.0, look=(0, 0, 0), sway=0.0, blow=0.0, right=None):
        at, way = (-0.125 + 0.02 * sway, 1.060 + 0.006 * breath + 0.16 * blow, 0.285 - 0.02 * blow), (0.10, 0.30 - 0.10 * blow, 0.95)
        return Pose(hips=(0, -24 + sway * 4, 2), trunk=(3 - 2 * breath + 5 * blow, -10 + sway * 7, -3), look=(look[0] + 2 + 9 * blow, look[1] + 28 - 20 * blow, look[2] - 4 * blow), sink=0.045, aside=-0.02 + sway * 0.03, ahead=0.0, R=(0.130, -0.160, 46, 0, 0), L=(0.115, 0.190, 8, 0, 0), at=at, way=way, top=(0, 1, -0.3),
                    right=right or On(**WRIST, pole=(-0.62, -0.30, -0.35)), left=On(self.gun.hand, off=(0, 0.045), pole=(0.45, -0.60, -0.10)), parts=self.parts(on_fork(at, way, self.gun.fork, (0.02, 0.0, 0.93))))

    # On the left shoulder, the fork in the right hand (1)
    def shouldered(self, breath=0.0, look=(0, 0, 0), sway=0.0, foot=(-0.40, 0.0, 0.40), top=(-0.370, 1.190, 0.270), nod=0.0):
        way = (0.10, 0.40 + 0.03 * nod, -0.91)
        hand = (0.205, 1.265 + 0.008 * breath, 0.300)
        k = -0.265 if self.gun.butt < -0.3 else -0.13
        at = tuple(h - w * k for h, w in zip(hand, way))
        right = On(-0.085, pole=(-0.42, -0.50, -0.30), of='fork') if self.fork else Free((-0.325, 0.860, 0.060), (0.05, 0.10, 1), pole=(-0.40, 0.05, -0.55))
        return Pose(hips=(-1, -6, -3), trunk=(0 - 2 * breath, -4 + sway * 10, 3), look=(look[0], look[1] + 4, look[2] - 2), sink=0.030, aside=0.035 + sway * 0.04, ahead=0.0, R=(0.160, 0.095, 30, 0, 0), L=(0.085, -0.030, 14, 0, 0), at=at, way=way, top=(0.10, 0.90, 0.42),
                    right=right, left=On(k, off=(0, 0.074 if k < -0.2 else 0.050), pole=(0.42, -0.62, -0.30)), parts=self.parts(fork_to(top, foot) if self.fork else None))

    # Both hands on it before the body, where there is no fork
    def ported(self, breath=0.0, look=(0, 0, 0), sway=0.0):
        return Pose(hips=(0, -10 + sway * 4, 2), trunk=(3 - 2 * breath, -6 + sway * 8, -2), look=(look[0], look[1] + 14, look[2]), sink=0.036, aside=-0.02 + sway * 0.03, ahead=0.0, R=(0.120, -0.090, 34, 0, 0), L=(0.120, 0.120, 12, 0, 0), at=(-0.135, 1.060 + 0.007 * breath, 0.240), way=(0.50, 0.72, 0.48), top=(-0.4, 0.2, 0.9),
                    right=On(**WRIST, pole=(-0.62, -0.35, -0.35)), left=On(self.gun.hand, off=(0, 0.035), pole=(0.55, -0.55, -0.10)), parts=self.parts(None))

    # Trailed at the left side, the muzzle before the chest (23, 29)
    def trailed(self, right, look=(10, 6, 0), rod=None, breath=0.0, low=0.0):
        m = self.gun.muzzle
        way = (-0.115, 0.400, 0.910)
        end = (0.110, 1.085 - 0.03 * low, 0.470)
        at = tuple(e - w * m for e, w in zip(end, way))
        fork = None
        if self.fork:  # it hangs from the left wrist and trails on the ground behind
            hand = tuple(a + w * (m * 0.52) for a, w in zip(at, way))
            fork = fork_to((hand[0] + 0.02, hand[1] - 0.05, hand[2] + 0.06), (0.36, 0.0, -0.98))
        return Pose(hips=(0, 14, 1), trunk=(7 - 2 * breath + 4 * low, 6, 0), look=(look[0], look[1] - 14, look[2]), sink=0.050, aside=0.0, ahead=0.0, R=(0.120, 0.140, 24, 0, 0), L=(0.130, -0.150, 30, 0, 0), at=at, way=way, top=(0.3, 0.9, -0.3),
                    right=right, left=On(m * 0.52, off=(0, 0.030), pole=(0.55, -0.10, -0.45)), parts=self.parts(fork, rod))

    def ramming(self, out, barrel, grip, **how):
        """[out]: how far the rod is drawn, [barrel]: whether it is over the muzzle, [grip]: metres of it above the hand"""
        m = self.gun.muzzle
        return self.trailed(On(m + out - grip, off=(0, -0.012 if barrel else 0.035), pole=(-0.60, -0.35, -0.20)), rod=((0.0, -0.047 * barrel, out), (0, 0, 0)), **how)

    # Giving fire (12): a long step ahead, the weight on the bent left knee, the right elbow high
    def aimed(self, **how): return self._in_fork(to_the_eye(self._aimed(**how), self._aimed(), self.gun.aim), 0.30)

    def _in_fork(self, p, ahead):
        """The gun has been moved to the eye: the fork goes along, its spike [ahead] of where the gun lies in it"""
        if not self.fork: return p
        n = math.sqrt(sum(c * c for c in p.way))
        way = tuple(c / n for c in p.way)
        top = tuple(a + w * self.gun.fork for a, w in zip(p.at, way))
        return p.but(parts={**p.parts, 'fork': on_fork(p.at, way, self.gun.fork, (top[0] + 0.04, 0.0, top[2] + ahead))})

    def knelt(self, **how):
        def plain(**how): return self._aimed(low=0.285 if self.fork else 0.365, **how).but(hips=(4, -34, 0), trunk=(10, -16, -3), look=(-4, 48, -11), ahead=-0.02, R=(0.120, -0.395, 24, 0.080, 54), L=(0.115, 0.235, 8, 0, 0))
        return self._in_fork(to_the_eye(plain(**how), plain(), self.gun.kneel), 0.26)

    def _aimed(self, kick=0.0, late=0.0, fire=False, low=0.0, breath=0.0, turn=0.0):
        if self.fork: at, way, sink, reach = (-0.095 + 0.004 * turn, 1.285 + 0.006 * breath, 0.455 - 0.060 * kick), (0.02 + 0.004 * turn, 0.02 + 0.07 * kick, 1), 0.155, 1.0
        else: at, way, sink, reach = (-0.105 + 0.004 * turn, 1.425 + 0.006 * breath, 0.335 - 0.050 * kick), (0.02 + 0.004 * turn, 0.02 + 0.08 * kick, 1), 0.075, 0.55
        if low: at, sink = (at[0], at[1] - low, at[2] - 0.05), sink + low
        bird = self.gun.butt > -0.3  # its short butt is held to the cheek
        if bird: at = (at[0] + 0.02, at[1] + 0.085, at[2] - 0.02)
        feet = dict(R=(0.130, -0.420 * reach, 48, 0.030 * reach, 20 * reach), L=(0.115, 0.400 * reach, 6, 0, 0))
        return Pose(hips=(5 * reach, -34, 0), trunk=(13 * reach + 3 - 9 * kick, -16 + turn * 0.5, -3), look=(-10 * reach + 5 * kick, 48 - turn * 0.5, -11), sink=sink, aside=0.0, ahead=0.060 * reach - 0.030 * kick, at=at, way=way, top=(-0.04, 1, 0),
                    right=On(**WRIST, pole=(-0.70, -0.42, -0.15)), left=On(self.gun.hand if self.fork else self.gun.hand - 0.02, off=(0, 0.040), pole=(0.30, -0.75, -0.10)), parts=self.parts(on_fork(at, way, self.gun.fork, (0.0, 0.0, 1.10)) if self.fork else None, fire=fire), **feet)

    def give_fire(self, start):
        a = self.aimed
        return 0.9, [(0.0, start), (0.20, a()), (0.34, a()), (0.3999, a()), (0.40, a(fire=True)), (0.4667, a(kick=1.0, fire=True)), (0.5333, a(kick=0.9)), (0.66, a(kick=0.25)), (0.9, start)]

    def loading(self):
        """Prime, cast about, charge, ram three times, back into the fork, blow on the coal"""
        first = self.ready() if self.fork else self.ported()
        pan = Free((-0.030, 1.150, 0.325), (0.55, 0.1, 0.8), pole=(-0.60, -0.10, -0.35))
        flask = Free((-0.255, 0.985, 0.060), (0.2, 0.8, 0.5), pole=(-0.55, -0.10, -0.45))
        m = self.gun.muzzle
        over = self.trailed(On(m + 0.055, off=(0.0, -0.030), pole=(-0.62, -0.20, -0.30)))
        pour = self.trailed(On(m + 0.045, off=(0.0, -0.035), pole=(-0.62, 0.05, -0.25)), look=(18, 2, 0), low=0.5)
        box = self.trailed(Free((-0.075, 1.130, 0.215), (0.3, 0.7, 0.6), pole=(-0.60, -0.25, -0.35)), look=(16, 2, 0))
        r = self.ramming
        # Between its rest and his left side he carries it around before himself
        clear = first.but(at=(-0.080, 1.060, 0.330), way=(0.0, 0.78, 0.62), top=(0, 0.6, -0.8), right=On(**WRIST, pole=(-0.62, -0.30, -0.25)), left=On(self.gun.hand, off=(0, 0.040), pole=(0.55, -0.55, -0.10)))
        # ...around to his left side, or the butt would swing through him
        round_ = clear.but(at=(0.180, 1.070, 0.480), way=(-0.06, 0.75, 0.65), top=(0.1, 0.7, -0.6), right=box.right, parts=self.parts(fork_to((0.25, 1.25, 0.72), (0.42, 0.02, 0.45)) if self.fork else None))
        beside = box.but(at=(0.400, 0.950, 0.130), way=(-0.14, 0.66, 0.74), parts=self.parts(fork_to((0.38, 1.22, 0.40), (0.48, 0.0, -0.40)) if self.fork else None))
        return 15.0, [(0.0, first), (1.0, first.but(right=flask)), (1.7, first.but(right=pan, look=(20, 10, 0))), (2.4, first.but(right=pan, look=(22, 10, 0))), (2.75, clear), (3.0, round_), (3.3, beside), (3.7, box), (4.1, box), (4.7, over), (5.3, pour), (5.9, over),
                      (6.5, r(0.0, False, 0.06)), (7.0, r(0.32, False, 0.10)), (7.35, r(0.34, True, 0.22)), (7.8, r(0.0, True, 0.10, low=1.0)), (8.15, r(0.28, True, 0.16)), (8.5, r(0.0, True, 0.10, low=1.0)), (8.85, r(0.28, True, 0.16)), (9.2, r(0.0, True, 0.10, low=1.0)),
                      (9.7, r(0.32, True, 0.20)), (10.0, r(0.30, False, 0.18)), (10.3, r(0.0, False, 0.06)), (10.65, beside), (10.95, round_), (11.2, clear), (11.6, first), (12.3, self.ready(blow=1.0) if self.fork else self.ported(look=(12, 0, 0))), (12.9, self.ready(blow=0.9, breath=1) if self.fork else self.ported(look=(14, 0, 0), breath=1)), (13.8, first), (15.0, first)]

    def idles(self):
        g, s = (self.ready if self.fork else self.ported), self.shouldered
        return dict(
            idle=(9.0, [(0.0, g()), (1.2, g(breath=1)), (2.4, g(look=(-1, 22, 2), sway=0.4)), (3.5, g(breath=0.8, look=(-2, 28, 2), sway=0.5)), (4.7, g(look=(12, -8, 0))), (5.8, g(breath=0.7, look=(14, -6, 0))), (6.9, g(look=(-1, -20, -1), sway=-0.4)), (8.0, g(breath=1, look=(0, -12, 0))), (9.0, g())]),
            idle2=(9.6, [(0.0, s()), (1.2, s(breath=1)), (2.4, s(look=(-1, 28, 2), sway=0.5)), (3.6, s(breath=0.8, look=(-2, 34, 2), sway=0.6)), (4.6, s(nod=1, look=(4, 6, 0))), (5.1, s(nod=-0.4, look=(5, 4, 0))), (6.4, s(look=(1, -26, -2), sway=-0.5)), (7.8, s(breath=1, look=(2, -30, -2), sway=-0.5)), (8.8, s(look=(6, -6, 0))), (9.6, s())]),
            idle3=self.loading())

    def march(self, k):
        def moved(t, p):
            """The fork is set down with every second step, as a staff"""
            a = 2 * math.pi * t
            c, b = math.cos(a), math.cos(2 * a - 0.8)
            x, y, z = p.at
            p = p.but(at=(x, y + 0.008 * b, z), way=(p.way[0], p.way[1] + 0.02 * b, p.way[2]))
            if not self.fork: return p.but(right=Free((-0.325 + 0.03 * max(0, -c), 0.880 + 0.060 * abs(c), 0.085 - 0.200 * c), (0.05, 0.10 - 0.35 * c, 1), pole=(-0.40, 0.05, -0.55)))
            u = (t + 0.18) % 1
            ahead = 0.52 - 0.95 * (u / 0.62) if u < 0.62 else -0.43 + 0.95 * (0.5 - 0.5 * math.cos(math.pi * (u - 0.62) / 0.38))
            up = 0.0 if u < 0.62 else 0.10 * math.sin(math.pi * (u - 0.62) / 0.38)
            top = (-0.365, 1.170 + up * 0.8, 0.245 + 0.13 * math.cos(2 * math.pi * u))
            return p.but(parts=self.parts(fork_to(top, (-0.43, up, ahead))))
        return going(self.shouldered(look=((0, 0, 0), (1, 6, 0), (2, -5, 0))[k]), 1.04, moved=moved, sink=0.032, sway=3.0)

    def clips(self):
        start = self.ready() if self.fork else self.ported()
        kneel = self.knelt
        guard = 6.0, [(0.0, kneel()), (1.2, kneel(breath=1)), (2.3, kneel(turn=-10)), (3.5, kneel(turn=-13, breath=0.8)), (4.5, kneel(turn=9)), (5.3, kneel(turn=8, breath=0.8)), (6.0, kneel())]
        lay = (fork_to((0.30, 0.055, 0.55), (-0.55, 0.02, 1.45)) if self.fork else None)
        def sat(**k): return sitting(at=(-0.235, 0.475, 0.265), way=(0.10, 1, -0.235), top=(0.2, 0.1, 1), right=On(0.30, off=(0, 0.02), pole=(-0.55, -0.15, -0.30)), left=Free((0.290, 0.440, 0.330), (-0.9, 0.1, 0.35), pole=(0.5, -0.05, -0.4)), parts=self.parts(lay), **k)
        rest = 7.0, [(0.0, sat()), (1.5, sat(breath=1)), (3.0, sat(nod=0.7)), (4.2, sat(nod=1, breath=0.6)), (5.0, sat(nod=0.1)), (6.0, sat(breath=1)), (7.0, sat())]
        lost = self.parts(fork_to((0.55, 0.05, 0.55), (-0.25, 0.02, 1.50)) if self.fork else None)
        hit = struck(start)
        return {**self.idles(), 'walk': self.march(0), 'walk2': self.march(1), 'walk3': self.march(2), 'attack': self.give_fire(start), 'hit': hit, 'die': falling(start, parts=lost), 'guard': guard, 'rest': rest}


def actions(poser, drop, gun, fork=True):
    d = Drill(poser, drop, parts=('rod', 'flash'), apart=('fork',) if fork else (), usual={'flash': GONE})
    return all_actions(d, Musketeer(gun, fork).clips())

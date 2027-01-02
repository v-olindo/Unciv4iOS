"""
The drill of riflemen: order arms and rest on arms, right shoulder shift, loading in nine times with cartridge, rammer and cap (Hardee 1855, Casey 1862) or through the breech, aim and fire, kneel, charge.
References: docs/ios-port/units/refs/Rifleman.md. The origin of the gun is its trigger.
"""
import math
from drills import GONE, Drill, Free, On, Pose, all_actions, falling, going, sitting, struck, to_the_eye

GRIP = dict(along=-0.085, off=(0.0, 0.022), slide=0)


class Rifleman:
    """[gun]: see longarms.Gun; [breech]: None for a muzzle-loader, or 'lever', 'bolt'"""
    def __init__(self, gun, breech=None): self.gun, self.breech = gun, breech

    def parts(self, rod=None, fire=False):
        out = {'flash': ((0, 0, 0), (0, 0, 0)) if fire else GONE}
        if rod: out['rod'] = rod
        return out

    def ordered(self, breath=0.0, look=(0, 4, 0), sway=0.0, left=None, tip=0.0):
        """The butt beside the right foot, the hand around the barrel"""
        stand = -self.gun.butt + 0.012
        return Pose(hips=(-1, 4 + sway * 4, 2), trunk=(0 - 2.4 * breath, 2 + sway * 8, -3), look=(look[0] + breath, look[1], look[2]), sink=0.026, aside=-0.025 + sway * 0.03, ahead=0.0, R=(0.085, -0.030, 18, 0, 0), L=(0.155, 0.090, 32, 0, 0), at=(-0.290 + 0.02 * tip, stand, 0.145), way=(0.05 + 0.05 * tip, 1, 0.02 + 0.10 * tip), top=(0.1, 0, -1),
                    right=On(0.660, off=(0, 0.0), pole=(-0.50, -0.48, -0.25)), left=left or Free((0.335, 0.850 + 0.006 * breath, 0.055), (-0.05, 0.12, 1), pole=(0.42, 0.05, -0.55)), parts=self.parts())

    def leaning(self, breath=0.0, look=(4, -8, 0), sway=0.0, low=0.0):
        """In place, rest: the rifle before him, both hands over the muzzle, one knee bent"""
        stand = -self.gun.butt + 0.012
        m = self.gun.muzzle
        return Pose(hips=(2, -10, -5), trunk=(8 - 2 * breath + 3 * low, -4 + sway * 8, 7), look=(look[0] - 4, look[1] + 8, look[2] - 3), sink=0.040, aside=0.050 + sway * 0.03, ahead=-0.01, R=(0.195, 0.085, 36, 0, 0), L=(0.085, -0.035, 12, 0, 0), at=(-0.020, stand, 0.290), way=(-0.075 + 0.02 * sway, 1, 0.060), top=(0.1, 0, -1),
                    right=On(m - 0.065, off=(0, 0.0), pole=(-0.62, -0.38, -0.15)), left=On(m - 0.165, off=(0, 0.0), pole=(0.62, -0.42, -0.15)), parts=self.parts())

    def shouldered(self, breath=0.0, look=(0, 0, 0), sway=0.0, nod=0.0, steep=0.0, arm=None):
        """Right shoulder shift: the butt in the palm before the breast, the barrel over the shoulder"""
        way = (0.035, 0.66 + 0.03 * nod + 0.30 * steep, -0.75 + 0.25 * steep)
        hand = (-0.190, 1.085 + 0.007 * breath, 0.315 - 0.03 * steep)
        k = self.gun.butt + 0.115
        return Pose(hips=(-1, 2, 0), trunk=(0 - 2 * breath, sway * 10, 0), look=look, sink=0.028, aside=sway * 0.03, ahead=0.0, R=(0.085, -0.040, 12, 0, 0), L=(0.110, 0.080, 20, 0, 0), at=tuple(h - w * k for h, w in zip(hand, way)), way=way, top=(0.0, 0.75, 0.66),
                    right=On(k, off=(0, 0.060), pole=(-0.66, -0.55, -0.10)), left=arm or Free((0.325, 0.855 + 0.006 * breath, 0.065), (-0.05, 0.10, 1), pole=(0.40, 0.05, -0.55)), parts=self.parts())

    def ready(self, breath=0.0, look=(0, 0, 0), sway=0.0, right=None, up=0.0, tip=0.0):
        """Charge bayonet and half cock: the butt at the hip, the muzzle as high as the eyes"""
        return Pose(hips=(0, -30 + sway * 4, 1), trunk=(4 - 2 * breath, -12 + sway * 7, -2), look=(look[0] + 1, look[1] + 38, look[2]), sink=0.050, aside=-0.01 + sway * 0.03, ahead=0.0, R=(0.130, -0.170, 54, 0, 0), L=(0.110, 0.185, 8, 0, 0), at=(-0.135 + 0.02 * sway, 1.080 + 0.007 * breath + 0.06 * up, 0.265), way=(0.13, 0.34 + 0.2 * up + tip, 0.93), top=(0, 1, -0.35),
                    right=right or On(**GRIP, pole=(-0.62, -0.30, -0.35)), left=On(self.gun.hand, off=(0, 0.030), pole=(0.45, -0.62, -0.10)), parts=self.parts())

    def aimed(self, **how): return to_the_eye(self._aimed(**how), self._aimed(), self.gun.aim)

    def knelt(self, **how):
        def plain(**how): return self._aimed(low=0.375, **how).but(hips=(4, -40, 0), trunk=(11, -16, -3), look=(-3, 54, -12), ahead=-0.02, R=(0.120, -0.395, 24, 0.080, 54), L=(0.115, 0.235, 8, 0, 0))
        return to_the_eye(plain(**how), plain(), self.gun.kneel)

    def _aimed(self, kick=0.0, fire=False, low=0.0, breath=0.0, turn=0.0):
        """Side on, cheek on the stock, the right elbow raised; the kick goes into the shoulder"""
        return Pose(hips=(2, -42, 0), trunk=(6 - 7 * kick, -18 + turn * 0.6, -3 + 2 * kick), look=(3 + 2 * kick, 58 - turn * 0.6, -13), sink=0.060 + low, aside=0.0, ahead=0.015 - 0.030 * kick, R=(0.135, -0.235, 60, 0, 0), L=(0.110, 0.215, 8, 0, 0), at=(-0.108 + 0.004 * turn, 1.475 - low + 0.006 * breath, 0.290 - 0.045 * kick), way=(0.012 + 0.005 * turn, 0.012 + 0.060 * kick, 1), top=(-0.04, 1, 0),
                    right=On(**GRIP, pole=(-0.72, -0.40, -0.12)), left=On(self.gun.hand - 0.015, off=(0, 0.034), pole=(0.28, -0.80, -0.10)), parts=self.parts(fire=fire))

    def fire(self):
        a, r = self.aimed, self.ready
        return 0.9, [(0.0, r(up=0.3)), (0.18, a()), (0.32, a()), (0.3999, a()), (0.40, a(fire=True)), (0.4667, a(kick=1.0, fire=True)), (0.5333, a(kick=0.85)), (0.66, a(kick=0.2)), (0.9, r(up=0.3))]

    def loading(self):
        r, o = self.ready, self.ordered
        box = Free((-0.215, 0.985, 0.105), (0.2, 0.7, 0.7), pole=(-0.60, -0.10, -0.40))
        if self.breech:
            lock = Free((-0.040, 1.135, 0.270), (0.5, 0.2, 0.8), pole=(-0.62, -0.20, -0.35))
            pull = On(-0.055, off=(0.030, 0.085 if self.breech == 'lever' else -0.020), pole=(-0.62, -0.25, -0.35))
            keys = [(0.0, r()), (0.8, r(right=pull, look=(20, 6, 0))), (1.1, r(right=pull, look=(22, 6, 0), tip=-0.06)), (1.9, r(right=box, look=(12, -22, 0))), (2.3, r(right=box, look=(12, -22, 0))), (3.0, r(right=lock, look=(23, 6, 0))), (3.4, r(right=lock, look=(23, 6, 0))), (3.8, r(right=pull, look=(20, 4, 0))), (4.4, r()), (5.3, r(breath=1, look=(0, 12, 0))),
                    (6.0, self.aimed()), (7.4, self.aimed(breath=1, turn=6)), (8.6, self.aimed(turn=-4)), (9.4, r(look=(2, 8, 0))), (10.6, r(breath=1, look=(0, -18, 0), sway=-0.4)), (12.0, r())]
            return 12.0, keys
        m, stand = self.gun.muzzle, -self.gun.butt + 0.012
        def load(right, rod=None, look=(14, 4, 0), low=0.0):
            """The butt between the feet, the muzzle before the breast, the left hand below it"""
            return Pose(hips=(2, 0, 0), trunk=(7 + 5 * low, 0, 0), look=look, sink=0.034, aside=0.0, ahead=-0.01, R=(0.130, -0.040, 26, 0, 0), L=(0.120, 0.050, 20, 0, 0), at=(0.045, stand, 0.330), way=(-0.035, 1, 0.065), top=(0.1, 0, -1), right=right, left=On(m - 0.30, off=(0, 0.0), pole=(0.60, -0.45, -0.10)), parts=self.parts(rod))
        # From the hip to the ground and back he brings it upright before himself
        poise = r().but(hips=(0, -14, 1), trunk=(2, -6, -1), look=(8, 16, 0), at=(-0.045, 1.030, 0.430), way=(-0.02, 1, 0.05), top=(0.1, 0.05, -1), right=On(**GRIP, pole=(-0.60, -0.35, -0.25)), left=On(0.300, off=(0, 0.0), pole=(0.60, -0.45, -0.10)))
        mouth = Free((-0.045, 1.560, 0.215), (0.8, 0.5, 0.2), pole=(-0.60, -0.55, -0.05))
        over = On(m + 0.045, off=(-0.01, -0.01), pole=(-0.62, -0.30, -0.15))
        def ram(out, barrel, grip, **k): return load(On(m + out - grip, off=(0, -0.012 if barrel else 0.022), pole=(-0.62, -0.20, -0.15)), ((0, -0.036 * barrel, out), (0, 0, 0)), **k)
        cap = Free((-0.030, 1.150, 0.315), (0.55, 0.1, 0.8), pole=(-0.60, -0.10, -0.35))
        return 14.5, [(0.0, r()), (0.55, poise), (1.1, load(over)), (1.7, load(box, look=(14, -20, 0))), (2.1, load(box, look=(14, -20, 0))), (2.8, load(mouth, look=(4, -4, 4))), (3.1, load(mouth, look=(2, 6, -6))), (3.7, load(over, look=(18, 2, 0))), (4.3, load(over, look=(20, 2, 0), low=0.4)),
                      (4.9, ram(0.0, False, 0.03)), (5.35, ram(0.30, False, 0.06)), (5.7, ram(0.32, True, 0.14)), (6.1, ram(0.0, True, 0.05, low=1.0)), (6.45, ram(0.26, True, 0.12)), (6.8, ram(0.0, True, 0.05, low=1.0)), (7.2, ram(0.32, True, 0.14)), (7.55, ram(0.30, False, 0.10)), (8.0, ram(0.0, False, 0.03)), (8.5, poise),
                      (9.1, r(right=On(**GRIP, pole=(-0.62, -0.30, -0.35)), look=(14, 4, 0))), (9.6, r(right=Free((-0.105, 1.000, 0.135), (0.3, 0.6, 0.7), pole=(-0.60, -0.10, -0.40)), look=(16, -6, 0))), (10.2, r(right=cap, look=(22, 8, 0))), (10.7, r(right=cap, look=(22, 8, 0))), (11.5, r()), (12.6, r(breath=1, look=(0, 20, 0), sway=0.4)), (13.6, r(look=(0, -12, 0))), (14.5, r())]

    def idles(self):
        o, l = self.ordered, self.leaning
        brow = Free((0.060, 1.640, 0.190), (-0.8, 0.35, 0.1), pole=(0.60, -0.55, 0.05))
        return dict(
            idle=(9.4, [(0.0, o()), (1.2, o(breath=1)), (2.4, o(look=(-1, 28, 2), sway=0.4)), (3.6, o(breath=0.8, look=(-2, 34, 2), sway=0.5)), (4.7, o(look=(4, -12, 0), tip=0.3)), (5.6, o(look=(3, -18, 0), tip=0.4, breath=0.7)), (6.5, o(look=(2, -4, 0), left=brow)), (7.2, o(look=(2, 2, 0), left=brow, breath=0.5)), (8.3, o(breath=1, look=(1, 4, 0))), (9.4, o())]),
            idle2=(10.2, [(0.0, l()), (1.3, l(breath=1)), (2.6, l(look=(1, 22, 2), sway=0.5)), (3.9, l(breath=0.8, look=(0, 28, 3), sway=0.6)), (5.2, l(look=(15, -4, 0), low=0.8)), (6.4, l(breath=0.8, look=(17, -6, 0), low=1)), (7.8, l(look=(0, -28, -2), sway=-0.4)), (9.0, l(breath=1, look=(2, -14, 0))), (10.2, l())]),
            idle3=self.loading())

    def march(self, k):
        def moved(t, p):
            a = 2 * math.pi * t
            c, b = math.cos(a), math.cos(2 * a - 0.8)
            x, y, z = p.at
            return p.but(at=(x, y + 0.008 * b, z), way=(p.way[0] + 0.004 * c, p.way[1] + 0.02 * b, p.way[2]), left=Free((0.315 - 0.03 * max(0, c), 0.875 + 0.055 * abs(c), 0.085 + 0.200 * c), (-0.05, 0.10 + 0.35 * c, 1), pole=(0.40, 0.05, -0.55)))
        return going(self.shouldered(look=((0, 0, 0), (1, 5, 1), (1, -5, 0))[k], steep=(0.0, 0.35, 0.15)[k]), 1.0, moved=moved, sink=0.030)

    def clips(self):
        start = self.ready(up=0.3)
        kneel = self.knelt
        guard = 6.0, [(0.0, kneel()), (1.2, kneel(breath=1)), (2.3, kneel(turn=-10)), (3.5, kneel(turn=-13, breath=0.8)), (4.5, kneel(turn=9)), (5.3, kneel(turn=8, breath=0.8)), (6.0, kneel())]
        def sat(**k): return sitting(at=(-0.235, -self.gun.butt + 0.02, 0.265), way=(0.10, 1, -0.235), top=(0.2, 0.1, 1), right=On(0.33, off=(0, 0.02), pole=(-0.55, -0.15, -0.30)), left=Free((0.290, 0.440, 0.330), (-0.9, 0.1, 0.35), pole=(0.5, -0.05, -0.4)), parts=self.parts(), **k)
        rest = 7.0, [(0.0, sat()), (1.5, sat(breath=1)), (3.0, sat(nod=0.7)), (4.2, sat(nod=1, breath=0.6)), (5.0, sat(nod=0.1)), (6.0, sat(breath=1)), (7.0, sat())]
        return {**self.idles(), 'walk': self.march(0), 'walk2': self.march(1), 'walk3': self.march(2), 'attack': self.fire(), 'hit': struck(start), 'die': falling(start, parts=self.parts()), 'guard': guard, 'rest': rest}


def actions(poser, drop, gun, breech=None):
    d = Drill(poser, drop, parts=('flash',) if breech else ('rod', 'flash'), usual={'flash': GONE})
    return all_actions(d, Rifleman(gun, breech).clips())

"""
What crews do with their bodies, for stage.py: standing about, walking and pushing, lifting, flinching, falling. Nobody stands with straight arms or legs, and no two alike.
All places in metres of a man, seen from where he stands: x to his left, up, ahead.
"""
import math
from stage import At, Free, On, Pose


def waiting(at, k, breath=0.0, sway=0.0, look=(0, 0, 0), R=None, L=None):
    """Weight on one leg, the other knee loose. [k]: which of several ways"""
    s = 1 if k % 2 else -1
    return Pose(at=at, hips=(-2, 6 * s, 4.5 * s), trunk=(3 - 2 * breath, (-5 + 10 * sway) * s, -6.5 * s), look=(look[0], look[1], look[2] + 2 * s), sink=0.030 - 0.004 * breath, aside=(0.050 - 0.05 * sway) * -s,
                feet=((0.085, -0.02, 14), (0.185, 0.10, 32)) if s < 0 else ((0.190, 0.11, 34), (0.085, -0.02, 12)), R=R, L=L)


HIP = {'R': lambda b=0: Free((-0.262, 1.000 + 0.006 * b, -0.030), (-0.9, 0.05, -0.55), (-34, 10, -50)), 'L': lambda b=0: Free((0.262, 1.000 + 0.006 * b, -0.030), (0.9, 0.05, -0.55), (-34, 10, -50))}
LOOSE = {'R': lambda swing=0.0, b=0: Free((-0.300, 0.905 + 0.005 * b, 0.085 + swing), (-0.35, 0.05, -0.60), (6, 8, 8)), 'L': lambda swing=0.0, b=0: Free((0.300, 0.905 + 0.005 * b, 0.085 + swing), (0.35, 0.05, -0.60), (6, 8, 8))}
CHEST = {'R': lambda b=0: Free((0.065, 1.180 + 0.008 * b, 0.215), (-0.75, -0.45, -0.15), (0, 4, 40)), 'L': lambda b=0: Free((-0.060, 1.215 + 0.008 * b, 0.235), (0.75, -0.45, -0.15), (0, 4, 40))}
SHADE = {'R': lambda: Free((-0.105, 1.620, 0.185), (-0.75, -0.30, 0.0), (-10, 10, 62)), 'L': lambda: Free((0.105, 1.620, 0.185), (0.75, -0.30, 0.0), (-10, 10, 62))}


def breathing(at, k, seconds, glances, hands=lambda b, t: {}, every=2.4):
    """A script of somebody who waits: [glances] (second, look, sway)"""
    out, times = [], sorted({0.0, seconds, *(g[0] for g in glances), *(every * i / 2 for i in range(1, int(seconds / every * 2)) if all(abs(every * i / 2 - g[0]) > 0.5 for g in glances))})
    for i, t in enumerate(times):
        if t in (0.0, seconds): look, sway = glances[0][1:]
        else: look, sway = [g for g in glances if g[0] <= t][-1][1:]
        b = 0 if t in (0.0, seconds) else i % 2
        out.append((t, waiting(at, k, b, sway, look, **hands(b, t))))
    return out


def gait(at, t, stride, lean=16, duty=0.44, lift=0.15, low=0.05, wide=0.085, hips=0.35, R=None, L=None, look=0, sway=4, back=0.0, bob=0.022):
    """One moment of walking on the spot, 0 to 1. [lean]: how far he throws himself ahead, [back]: how far the feet are behind him because of it"""
    a = 2 * math.pi * t
    feet, lifts, pitches = [], [], []
    for side, p in (('R', t % 1), ('L', (t + 0.5) % 1)):
        step = stride * duty
        if p < duty:
            k = p / duty
            z, up, pitch = step * (0.5 - k), 0.0, max(0, k - 0.62) * 62
            up = max(0, k - 0.62) * 0.11
        else:
            k = (p - duty) / (1 - duty)
            z, up, pitch = step * (-0.5 + (1 - math.cos(k * math.pi)) / 2), 0.042 * (1 - k) ** 2 + lift * math.sin(math.pi * k) ** 1.15, 24 * (1 - k) ** 2 + 34 * math.sin(math.pi * k) * (1 - k) - 15 * k ** 3
        feet.append((wide, z - back, 6))
        lifts.append(up)
        pitches.append(pitch)
    return Pose(at=at, hips=(lean * hips, 7 * math.cos(a), 2.5 * math.sin(a)), trunk=(lean * (1 - hips) + 2 * math.cos(2 * a - 0.9), -12 * math.cos(a), -sway * math.sin(a)), look=(-lean * 0.66 + look, 6 * math.cos(a), 1.5 * math.sin(a)),
                sink=low + bob * math.cos(2 * a), aside=-0.014 * math.sin(a), feet=tuple(feet), lift=tuple(lifts), pitch=tuple(pitches), R=R, L=L)


def going(points, t0, t1, scale, pace=1.30, lean=7, R=None, L=None, last=None):
    """
    Walks from one place of the stage to the next ones, (x, y), in the seconds between [t0] and [t1]: keys for a script, two steps each, without the first and the last place.
    [scale]: of the man, [pace]: metres of his for two steps, [last]: the direction at the end, in degrees
    """
    legs, far = [], 0.0
    for a, b in zip(points, points[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        legs.append((far, d, a, b))
        far += d
    count = max(2, round(far / scale / pace))
    out = []
    for i in range(count + 1):
        s = far * i / count
        f, d, a, b = next(l for l in reversed(legs) if l[0] <= s + 1e-9)
        k = min(1, (s - f) / d)
        # Where he will be a moment later, so that corners are rounded
        s2 = min(far, s + 0.25)
        f2, d2, a2, b2 = next(l for l in reversed(legs) if l[0] <= s2 + 1e-9)
        k2 = min(1, (s2 - f2) / d2)
        x, y = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
        x2, y2 = a2[0] + (b2[0] - a2[0]) * k2, a2[1] + (b2[1] - a2[1]) * k2
        if math.hypot(x2 - x, y2 - y) < 1e-3: x2, y2 = x + (b[0] - a[0]), y + (b[1] - a[1])
        turn = math.degrees(math.atan2(x2 - x, -(y2 - y)))
        t, each = t0 + (t1 - t0) * i / count, (t1 - t0) / count
        swing = lambda s, t, t0=t0, each=each: 0.17 * math.sin(2 * math.pi * (t - t0) / each) * s
        out.append((t, Pose(at=(x, y, turn), hips=(lean * 0.3, 0, 0), trunk=(lean, 0, 0), look=(-lean * 0.5, 0, 0), sink=0.045, feet=((0.085, 0.10, 6), (0.085, -0.28, 6)), R=R or (lambda t, f=swing: LOOSE['R'](-f(1, t))), L=L or (lambda t, f=swing: LOOSE['L'](f(1, t))), even=True)))
    if last is not None: out[-1] = (out[-1][0], out[-1][1].but(at=(*out[-1][1].at[:2], last), even=False))
    return out


def cycle(seconds, fps, make):
    """A script of one moment for each sample"""
    n = round(seconds * fps)
    return [(seconds * i / n, make(i / n)) for i in range(n + 1)]


def flinching(rest, away=1.0):
    """Ducks and turns aside, comes back"""
    hurt = rest.but(hips=(8, -10 * away, 3), trunk=(20, -16 * away, 9 * away), look=(18, 24 * away, -8), sink=0.14, ahead=-0.05,
                    R=Free((-0.190, 1.430, 0.250), (-0.7, -0.5, -0.1), (10, 6, 30)), L=Free((0.120, 1.500, 0.260), (0.7, -0.45, -0.1), (10, 6, 30)))
    return [(0.0, rest), (0.11, hurt), (0.22, hurt), (0.5, rest)]


def falling(rest, k):
    """Three ways: thrown onto the back, down on the knees and over, spun round"""
    x, y, turn = rest.at
    if k == 0:
        reel = rest.but(hips=(-14, -8, 3), trunk=(-20, -14, 8), look=(24, 16, -10), sink=0.10, ahead=-0.14, feet=((0.15, -0.34, 40), (0.12, 0.14, 10)), R=Free((-0.520, 1.220, 0.040), (-0.3, -0.3, -0.6), (16, 10, 20)), L=Free((0.470, 1.300, 0.160), (0.3, -0.4, -0.5), (10, 10, 10)))
        sit = rest.but(hips=(-42, -6, 2), trunk=(-6, -8, 4), look=(28, 8, -6), sink=0.60, ahead=-0.42, feet=((0.17, 0.16, 26), (0.15, 0.30, 16)), R=Free((-0.480, 0.640, -0.520), (-0.4, 0.2, -0.5), (-30, 8, 10)), L=Free((0.440, 0.820, -0.260), (0.5, 0.0, -0.5), (-10, 8, 10)))
        flat = rest.but(hips=(-84, 8, 4), trunk=(-4, 6, 6), look=(6, 26, -8), sink=0.855, ahead=-0.52, feet=((0.24, 0.36, 44), (0.15, 0.12, 20)), R=Free((-0.620, 0.100, -0.780), (-0.5, 0.4, -0.2), (0, 6, -20)), L=Free((0.430, 0.130, -0.420), (0.6, 0.3, -0.1), (0, 6, -30)))
        return [(0.0, rest), (0.16, reel), (0.50, sit), (0.80, flat), (1.2, flat)]
    if k == 1:
        reel = rest.but(hips=(10, 8, 3), trunk=(26, 10, -6), look=(16, -8, 8), sink=0.14, ahead=0.02, feet=((0.13, -0.12, 20), (0.13, 0.16, 12)), R=Free((-0.100, 1.060, 0.240), (-0.7, -0.4, -0.3), (20, 6, 30)), L=Free((0.080, 1.100, 0.250), (0.7, -0.4, -0.3), (20, 6, 30)))
        knees = rest.but(hips=(16, 6, 4), trunk=(30, 6, 6), look=(22, 0, -8), sink=0.465, ahead=-0.140, feet=((0.12, -0.44, 8), (0.12, -0.38, 10)), lift=(0.055, 0.055), pitch=(62, 60), R=Free((-0.220, 0.760, 0.260), (-0.5, 0.0, -0.4), (14, 12, 20)), L=Free((0.300, 0.560, 0.200), (0.3, 0.0, -0.5), (-10, 10, 5)))
        over = rest.but(hips=(64, 22, -46), trunk=(8, 10, -14), look=(12, 14, -16), sink=0.805, aside=-0.10, ahead=0.07, feet=((0.14, -0.56, 20), (-0.02, -0.48, 10)), lift=(-0.01, 0.015), pitch=(70, 66), R=Free((-0.540, 0.090, 0.480), (-0.4, 0.5, 0.2), (0, 4, -40)), L=Free((0.290, 0.270, 0.540), (-0.6, -0.5, -0.6), (0, 0, 66)))
        return [(0.0, rest), (0.20, reel), (0.56, knees), (0.66, knees), (0.98, over), (1.2, over)]
    spun = rest.but(at=(x, y, turn + 46), hips=(-8, 20, -6), trunk=(-12, 26, -12), look=(20, 10, 10), sink=0.12, ahead=-0.06, feet=((0.17, -0.20, 30), (0.16, 0.20, 24)), R=Free((-0.500, 1.380, 0.100), (-0.3, -0.5, -0.4), (10, 10, 10)), L=Free((0.540, 1.160, 0.020), (0.3, -0.3, -0.6), (10, 10, 10)))
    down = rest.but(at=(x, y, turn + 90), hips=(36, 14, 14), trunk=(24, 6, 8), look=(8, -14, 6), sink=0.60, ahead=0.04, feet=((0.13, -0.42, 18), (0.20, -0.26, 20)), lift=(0.05, 0.05), pitch=(60, 52), R=Free((-0.330, 0.300, 0.520), (-0.5, 0.2, -0.4), (-30, 6, 20)), L=Free((0.400, 0.330, 0.480), (0.5, 0.2, -0.4), (-30, 6, 20)))
    face = rest.but(at=(x, y, turn + 96), hips=(82, 6, 6), trunk=(4, 4, 6), look=(-14, 34, 6), sink=0.850, ahead=0.16, feet=((0.13, -0.66, 30), (0.24, -0.58, 40)), lift=(-0.02, -0.02), pitch=(78, 76), R=Free((-0.480, 0.090, 0.980), (-0.5, 0.3, 0.2), (0, 6, -30)), L=Free((0.420, 0.100, 0.640), (0.6, 0.4, 0.1), (0, 6, -50)))
    return [(0.0, rest), (0.20, spun), (0.52, down), (0.84, face), (1.2, face)]


def sitting(at, k, seconds=7.0):
    """On the ground, arms on the knees"""
    def sit(breath=0.0, nod=0.0):
        return Pose(at=at, hips=(-22, 6, 0), trunk=(36 - 3 * breath + 5 * nod, 4, 3), look=(8 + 16 * nod, -6 + 20 * (k % 2), 4), sink=0.800, ahead=-0.16, feet=((0.170, 0.340, 14), (0.190, 0.250, 20)),
                    R=Free((-0.290, 0.440, 0.330), (-0.5, -0.05, -0.4), (16, 30, -35)), L=Free((0.330, 0.400, 0.230), (0.5, -0.05, -0.4), (-6, 20, 0)))
    shift = 0.5 * k
    return [(0.0, sit()), (1.5 + shift, sit(1)), (3.0 + shift, sit(0, 0.7)), (4.2 + shift, sit(0.6, 1)), (5.0 + shift, sit(0, 0.1)), (seconds - 0.3, sit(0.6)), (seconds, sit())]


def kneeling(at, lean=14.0, turn=0.0, look=(0, 0, 0), b=0, right=True, both=False, sink=0.440, **how):
    """One knee on the ground, [right] or left, the other foot flat; or [both] knees"""
    front, rear = (0.130, 0.270, 8), (0.125, -0.400, 6)
    how = {**dict(hips=(6, 0, 0), ahead=-0.060), **how}
    if both: return Pose(at=at, trunk=(lean - 2 * b, turn, 0), look=look, sink=sink + 0.03, feet=((0.13, -0.42, 8), (0.13, -0.38, 10)), lift=(0.055, 0.055), pitch=(62, 60), **how)
    return Pose(at=at, trunk=(lean - 2 * b, turn, 0), look=look, sink=sink, feet=(rear, front) if right else (front, rear), lift=(0.055, 0.0) if right else (0.0, 0.055), pitch=(62, 0) if right else (0, 62), **how)


def sunk(hand, by=0.44):
    """The same hand of somebody who kneels or sits that much lower"""
    return Free((hand.at[0], hand.at[1] - by, hand.at[2]), hand.pole, hand.wrist) if isinstance(hand, Free) else hand


def dropping(rest, k):
    """Falls from his knees: back, or over to one side"""
    if k == 0:
        jolt = rest.but(hips=(-24, -6, 4), trunk=(0, -10, 8), look=(20, 12, -8), R=Free((-0.480, 0.900, 0.100), (-0.4, -0.3, -0.5), (10, 8, 10)), L=Free((0.450, 0.960, 0.180), (0.4, -0.3, -0.5), (10, 8, 10)))
        flat = rest.but(hips=(-82, 8, 4), trunk=(-4, 6, 6), look=(6, 26, -8), sink=0.860, ahead=-0.22, feet=((0.30, 0.56, 44), (0.20, 0.34, 20)), lift=(0, 0), pitch=(0, 0), R=Free((-0.620, 0.100, -0.480), (-0.5, 0.4, -0.2), (0, 6, -20)), L=Free((0.430, 0.130, -0.120), (0.6, 0.3, -0.1), (0, 6, -30)))
        return [(0.0, rest), (0.16, jolt), (0.62, flat), (1.2, flat)]
    s = 1 if k == 1 else -1
    jolt = rest.but(hips=(10, 8 * s, 4 * s), trunk=(24, 10 * s, -10 * s), look=(18, -8 * s, 8), R=Free((-0.240, 0.700, 0.260), (-0.6, -0.3, -0.3), (16, 6, 30)), L=Free((0.240, 0.740, 0.270), (0.6, -0.3, -0.3), (16, 6, 30)))
    over = rest.but(hips=(62, 20 * s, -48 * s), trunk=(10, 10 * s, -12 * s), look=(12, 14 * s, -14 * s), sink=0.805, aside=-0.10 * s, ahead=0.10, feet=((0.13, -0.52, 18), (0.06, -0.44, 12)), lift=(0.0, 0.01), pitch=(70, 66), R=Free((-0.520, 0.100, 0.440), (-0.4, 0.5, 0.2), (0, 4, -40)), L=Free((0.400, 0.120, 0.500), (0.5, 0.5, 0.2), (0, 4, -40)))
    return [(0.0, rest), (0.18, jolt), (0.70, over), (1.2, over)]


class Cross:
    """A cross of two bars on the end of a winch, turned hand over hand by somebody behind it: [hub] the middle of the winch, [out] how far out the cross is, [grip] how far from its middle hands hold it. Bars stand at 45 degrees at rest."""
    def __init__(self, bone, still, hub, out, grip, pole=(0.5, -0.55, -0.25)): self.bone, self.still, self.hub, self.out, self.grip, self.pole = bone, still, hub, out, grip, pole

    def spot(self, s, a, far=0.0):
        """A place [a] degrees from the top towards the men; (place, along the bar, over the bar)"""
        r = math.radians(a)
        return (s * self.out, self.hub[1] + math.sin(r) * (self.grip + far), self.hub[2] + math.cos(r) * (self.grip + far)), (0, math.sin(r), math.cos(r)), (0, -math.cos(r), math.sin(r))

    def _pole(self, side): return (self.pole[0] if side == 'L' else -self.pole[0], *self.pole[1:])

    def fixed(self, side, s, a=45):
        """A hand that rests on a bar"""
        at, shaft, knuckles = self.spot(s, a)
        return On(self.bone, at, shaft, knuckles, self._pole(side))

    def winding(self, side, s, turned):
        """A hand while the winch has [turned] so many degrees: it takes a bar from the top towards itself through 108 degrees, and goes back for the next but one while the other one pulls"""
        first, start, far = 45 + (0 if (side == 'R') == (s > 0) else 90), -8.0, 100.0
        u = (turned + first + 8) % 180
        if u < far:
            at, shaft, knuckles = self.spot(s, start + u - turned)  # where that place is when the winch is at rest: the bone carries it on
            return On(self.bone, (at[0] + (0.02 if side == 'L' else -0.02), *at[1:]), shaft, knuckles, self._pole(side))
        v = (u - far) / (180 - far)
        return _Back(self, side, s, start + far - far * v * v * (3 - 2 * v), 0.10 * self.grip / 0.5 * math.sin(math.pi * v))


class _Back:
    """A hand on its way back to the next bar: along the same circle, a little outside of it"""
    def __init__(self, cross, side, s, angle, off): self.cross, self.side, self.s, self.angle, self.off = cross, side, s, angle, off

    def now(self, st, man):
        from mathutils import Vector
        own = man.place_now.inverted() @ st.whole(self.cross.still)
        at, shaft, knuckles = (Vector(v) for v in self.cross.spot(self.s, self.angle, self.off))
        def axes(v): return Vector((v.x, v.z, -v.y))
        shaft, knuckles = axes((own.to_3x3() @ shaft).normalized()), axes((own.to_3x3() @ knuckles).normalized())
        return axes(own @ at) + man.wrist_from_fist(shaft, knuckles), shaft, knuckles, Vector(self.cross._pole(self.side))

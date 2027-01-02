"""
How the hanging ram is worked, for ram.py: two haul the beam back by ropes at its rear end and let it go, the third stands by the shed. The weight and the swing do the work: the beam takes 2.7 seconds to and fro, as the
length of its chains has it. Places in the metres of the shed until P() takes them to the stage.
"""
import math
from mathutils import Matrix, Vector

CREW = 3
PICTURE = ((1536, 768), [(0, 0, 768), (768, 0, 384), (1152, 0, 384), (768, 384, 384)])
SKIN = 1900
TOUCH = {}


def crew(k):
    from crews import hun
    return hun(k)


def clips(stage):
    from ram import BEAM, BONES, LOG, LONG, MAN, RAIL, ROPE, WHEEL
    from moves import CHEST, HIP, LOOSE, SHADE, breathing, cycle, falling, flinching, gait, going, sitting, waiting
    from stage import Free, On, Pose, smooth
    k, K = stage.k, MAN / 0.65
    def soft(a, b, t): return smooth(min(1, max(0, (t - a) / (b - a))))
    def P(x, y, turn=0): return (x * k, y * k, turn)
    PERIOD = 2 * math.pi * math.sqrt(LONG / 9.81)

    def swung(st, d):
        """The beam [d] metres to the rear: it hangs on both chains and stays level"""
        a = math.asin(max(-0.9, min(0.9, d / LONG)))
        st.shift('beam', y=d, z=LONG * (1 - math.cos(a)))
        for c in ('chainF', 'chainB'): st.turn(c, x=math.degrees(a))
        return Vector((0, d, LONG * (1 - math.cos(a))))
    def ropes(st, d, slack=0.0):
        """Their ends in the hands, which go along"""
        off = swung(st, d)
        for s, bone in ((1, 'haulL'), (-1, 'haulR')):
            st.lay(bone, ROPE[s][1] + Vector((0, off.y, off.z * 0.5 - slack)))
    way = {s: (ROPE[s][1] - ROPE[s][0]).normalized() for s in ROPE}
    def grips(s, low=0.0):
        """Both hands on the rope: the one in front near the beam, the other at the hip"""
        bone, end, along_ = ('haulL' if s > 0 else 'haulR'), ROPE[s][1], tuple(-way[s])
        front, rear = tuple(end - way[s] * 0.07), tuple(end + way[s] * 0.15)
        near = On(bone, front, along_, (0, 0, 1), (0.5 * s, -0.6, -0.1))
        far = On(bone, rear, along_, (0, 0, 1), (-0.5 * s, -0.6, -0.3))
        return dict(L=near, R=far) if s < 0 else dict(R=near, L=far)

    # --- Places: two behind the beam, the third at the left rear corner
    BACK = 0.62
    A, B, C = (lambda d=0.0, turn=0: P(0.74, 3.90 + d, -12 + turn)), (lambda d=0.0, turn=0: P(-0.74, 3.90 + d, 12 + turn)), P(1.74, 2.92, -14)

    # --- Waiting: the beam sways a little, as such things do
    def still(st, t):
        ropes(st, 0.030 * math.sin(2 * math.pi * t / 3.0), 0.0)
    def stands(s, b=0, look=(0, 0, 0), sway=0.0):
        at = (A if s > 0 else B)()
        return waiting(at, 0 if s > 0 else 1, b, sway, look).but(**grips(s), hips=(-1, 4 * s, 2 * s), trunk=(6 - 2 * b, -6 * s, -2 * s))
    a = [(t, stands(1, b, look, sway)) for t, b, look, sway in ((0, 0, (2, 4, 0), 0), (2.0, 1, (-4, 24, 0), 0.3), (4.1, 0, (-6, 10, 0), 0.5), (6.2, 1, (6, -18, 0), 0.3), (8.5, 0, (2, -6, 0), 0.1), (10.4, 1, (0, 8, 0), 0), (12.0, 0, (2, 4, 0), 0))]
    b = [(t, stands(-1, b_, look, sway)) for t, b_, look, sway in ((0, 0, (4, -8, 0), 0), (1.6, 1, (-6, -22, 0), 0.2), (3.8, 0, (2, 16, 0), 0.5), (5.6, 1, (4, 22, 0), 0.4), (7.9, 0, (-5, -10, 0), 0.2), (10.0, 1, (2, -4, 0), 0), (12.0, 0, (4, -8, 0), 0))]
    REST_HAND = On('frame', (1.52, RAIL.y, RAIL.z + 0.02), (1, 0, 0), (0, -0.4, 1), (-0.4, -0.7, -0.4))
    c = breathing(C, 0, 12.0, [(0, (-6, -14, 0), 0), (2.2, (-10, -4, 0), 0.4), (4.8, (4, 36, 0), 0.5), (7.2, (-8, -20, 0), 0.2), (9.8, (-4, -8, 0), 0.0)], lambda b, t: dict(R=REST_HAND, L=SHADE['L']() if 2.0 < t < 4.6 else HIP['L'](b)))
    ready = (a[0][1], b[0][1], c[0][1])
    stage.stand(*ready)
    stage.clip('idle', 12.0, still, (a, b, c), fps=10)

    # --- The blow. Three seconds: hauled back, let go, and it strikes at 1.40, which is where the game wants it (0.42 of every 0.9)
    SECONDS, LET, HIT, HAUL = 3.0, 0.745, 1.40, 0.86
    def beam_at(t):
        if t < LET: return HAUL * soft(0.02, 0.70, t)
        if t < HIT: return -0.14 + (HAUL + 0.14) * math.cos(math.pi / 2 * ((t - LET) / (HIT - LET)) ** 1.15)
        u = t - HIT
        return -0.14 * math.exp(-u * 10) + 0.27 * math.exp(-u * 1.55) * math.sin(2 * math.pi * u / PERIOD) * (1 - soft(1.1, 1.6, u))
    def strikes(st, t):
        u = t - HIT
        ropes(st, beam_at(t), 0.10 * soft(LET, LET + 0.12, t) * (1 - soft(HIT + 0.1, HIT + 0.7, t)))
        if u > 0:
            shake = math.exp(-u * 6)
            st.turn('frame', x=1.5 * shake * math.sin(u * 30), y=0.6 * shake * math.sin(u * 23))
            st.shift('frame', y=0.055 * shake * math.sin(u * 18) + 0.02 * (1 - math.exp(-u * 8)) * (1 - soft(0.8, 1.5, u)), z=0.012 * abs(shake * math.sin(u * 30)))
    def hauls(s):
        at = A if s > 0 else B
        g = grips(s)
        ready_ = ready[0 if s > 0 else 1]
        pull = lambda d, lean, sink, feet=((0.13, 0.20, 10), (0.14, -0.22, 24)): Pose(at=at(d), hips=(-lean * 0.5, 4 * s, 0), trunk=(-lean * 0.5, -8 * s, 0), look=(lean * 0.5, 0, 0), sink=sink, ahead=-0.05, feet=feet, **g)
        run = lambda d, lean, sink, feet: Pose(at=at(d), hips=(lean * 0.4, 4 * s, 0), trunk=(lean * 0.6, -6 * s, 0), look=(-lean * 0.5, 0, 0), sink=sink, ahead=0.02, feet=feet, **g)
        return [(0.0, ready_), (0.16, pull(0.06, 14, 0.10)), (0.42, pull(0.42, 22, 0.16, ((0.13, 0.24, 10), (0.14, -0.10, 24)))), (0.68, pull(0.74, 25, 0.19, ((0.13, 0.10, 10), (0.14, -0.26, 24)))), (0.76, pull(0.76, 18, 0.14, ((0.13, 0.10, 10), (0.14, -0.26, 24)))),
                (0.98, run(0.62, 14, 0.07, ((0.11, -0.14, 10), (0.12, 0.20, 12)))), (1.20, run(0.24, 20, 0.07, ((0.11, 0.24, 8), (0.12, -0.18, 14)))), (1.42, run(-0.06, 18, 0.10, ((0.12, 0.08, 10), (0.13, 0.26, 14)))), (1.62, run(-0.04, 10, 0.12, ((0.12, 0.14, 10), (0.14, -0.16, 20)))), (2.2, run(0.10, 4, 0.06, ((0.12, 0.12, 10), (0.13, -0.10, 18)))), (SECONDS, ready_)]
    beat = ready[2].but(hips=(-3, 4, 0), trunk=(-2, 8, 0), look=(-6, -10, 0), sink=0.03, L=Free((0.300, 1.930, 0.160), (0.7, -0.4, -0.1), (0, 6, 20)))
    falls = ready[2].but(hips=(6, -4, 0), trunk=(12, -8, 0), look=(-4, -12, 0), sink=0.07, L=Free((0.260, 1.060, 0.380), (0.6, -0.5, -0.2), (0, 6, 20)))
    holds = ready[2].but(hips=(8, 0, 0), trunk=(16, -4, 0), look=(-8, -10, 0), sink=0.10, feet=((0.12, 0.20, 10), (0.14, -0.20, 24)), L=Free((0.250, 1.020, 0.300), (0.6, -0.5, -0.2), (0, 6, 20)))
    stage.clip('attack', SECONDS, strikes, (hauls(1), hauls(-1), [(0.0, ready[2]), (0.45, beat), (0.72, beat), (0.86, falls), (1.34, holds), (1.60, holds), (2.3, ready[2].but(look=(-10, -6, 0))), (SECONDS, ready[2])]), fps=30, cyclic=False)

    # --- On the march: all three at the long bar. The beam is lashed to the rear
    STRIDE, LAPS, TIED = 1.35, 0.84, 0.26
    far = STRIDE * K / k
    SLUNG = {s: Vector((s * 0.34, 2.72, 1.14)) for s in (1, -1)}  # the ropes hang over the bar
    def rolls(st, t):
        u = 2 * math.pi * t / LAPS
        for axle in ('axleF', 'axleB'): st.turn(axle, x=math.degrees(far * t / LAPS / WHEEL))
        st.turn('frame', x=0.5 * math.sin(2 * u), y=0.45 * math.sin(u))
        st.shift('frame', z=0.008 * math.sin(2 * u + 0.8))
        swung(st, TIED + 0.01 * math.sin(2 * u))
        for s, bone in ((1, 'haulL'), (-1, 'haulR')): st.lay(bone, SLUNG[s] + Vector((0, 0.02 * math.sin(2 * u), 0)), Matrix.Rotation(math.radians(-50), 3, 'X'))
        st.shift('stores', z=-3.0)
    def pushes(x, shift):
        def make(u): return gait(P(x, RAIL.y + 0.86, 0), u + shift, STRIDE, lean=31, back=0.20, low=0.12, hips=0.45, sway=3, look=-4, R=On('frame', (x - 0.21, RAIL.y, RAIL.z), (1, 0, 0), (0, -0.4, 1), (-0.6, -0.45, -0.3)), L=On('frame', (x + 0.21, RAIL.y, RAIL.z), (1, 0, 0), (0, -0.4, 1), (0.6, -0.45, -0.3)))
        return make
    stage.clip('walk', LAPS, rolls, (cycle(LAPS, 30, pushes(0.60, 0.0)), cycle(LAPS, 30, pushes(-0.60, 0.5)), cycle(LAPS, 30, pushes(1.46, 0.3))), fps=30)

    # Halted: two take the ropes and step back with them, the third goes to his corner
    LASTS = 3.0
    def halts(st, t):
        u = soft(0.0, 0.5, t)
        d = TIED * (1 - soft(0.7, 1.3, t)) + 0.05 * math.sin((t - 1.3) * 2.3) * (t > 1.3) * (1 - soft(2.2, 3.0, t))
        off = swung(st, d)
        v = soft(1.15, 1.85, t)
        for s, bone in ((1, 'haulL'), (-1, 'haulR')):
            st.lay(bone, SLUNG[s].lerp(ROPE[s][1] + Vector((0, off.y, off.z * 0.5)), v), Matrix.Rotation(math.radians(-50 * (1 - v)), 3, 'X'))
        st.shift('stores', z=-0.62 * (1 - soft(0.2, 1.2, t)))
    def takes(s, start):
        first, i = start(0), 0 if s > 0 else 1
        x = 0.70 if s > 0 else -0.70
        at = (A if s > 0 else B)
        bends = Pose(at=P(x, 3.46, -8 * s), hips=(12, 0, 0), trunk=(20, -6 * s, 0), look=(-4, 0, 0), sink=0.10, ahead=-0.02, feet=((0.13, 0.12, 10), (0.14, -0.12, 20)))
        return [(0.0, first), (0.45, first.but(hips=(6, 0, 0), trunk=(8, 0, 0), look=(0, 0, 0), sink=0.05, feet=((0.11, 0.06, 8), (0.11, -0.14, 12)), lift=(0, 0), pitch=(0, 0), R=LOOSE['R'](0.1), L=LOOSE['L'](0.1))), (1.05, bends.but(**grips(s))), (1.18, bends.but(**grips(s))), (1.9, ready[i].but(at=at(-0.05), **grips(s))), (LASTS, ready[i])]
    first = pushes(1.46, 0.3)(0)
    aside = [(0.0, first), (0.45, first.but(hips=(6, 0, 0), trunk=(8, 0, 0), look=(0, 0, 0), sink=0.05, feet=((0.11, 0.06, 8), (0.11, -0.14, 12)), lift=(0, 0), pitch=(0, 0), R=LOOSE['R'](0.1), L=LOOSE['L'](0.1))), *going([P(x, y)[:2] for x, y in ((1.46, 3.3), (1.74, 2.92))], 0.6, 1.3, K, pace=0.9, last=C[2]), (2.1, ready[2].but(look=(-12, -10, 0))), (LASTS, ready[2])]
    stage.clip('settle', LASTS, halts, (takes(1, pushes(0.60, 0.0)), takes(-1, pushes(-0.60, 0.5)), aside), fps=15, cyclic=False)

    # --- Struck, and broken
    def shaken(st, t):
        u = math.exp(-t * 8)
        st.turn('frame', x=-1.6 * math.sin(t * 24) * u, y=2.0 * math.sin(t * 19) * u)
        ropes(st, 0.10 * math.sin(t * 9) * u)
    def winces(i, away):
        script = flinching(ready[i], away)
        return [(t, p.but(**(grips(1 if i == 0 else -1))) if i < 2 else p) for t, p in script]
    stage.clip('hit', 0.5, shaken, (winces(0, 1), winces(1, -1), winces(2, 1)), fps=30)
    def breaks(st, t):
        """A front wheel gives way and the shed goes down on its corner; the front chain tears, the point rams into the ground"""
        u, v = soft(0.05, 0.46, t), soft(0.16, 0.50, t)
        bounce = math.exp(-max(0, t - 0.46) * 7) * abs(math.sin(max(0, t - 0.46) * 15))
        st.turn('frame', x=5.5 * u - 1.5 * bounce, y=-12 * u + 3 * bounce)
        st.shift('frame', z=-0.16 * u + 0.05 * bounce, x=-0.10 * u)
        st.turn('axleF', y=16 * u, z=-10 * v)
        st.shift('axleF', z=0.10 * u)
        st.turn('beam', x=15 * v - 3 * bounce, z=3 * v)
        st.shift('beam', y=-0.30 * v, z=-0.42 * v)
        st.turn('chainF', x=-22 * v + 30 * math.sin(t * 9) * math.exp(-t * 2) * v, y=10 * v)
        st.turn('chainB', x=-9 * v)
        for s, bone in ((1, 'haulL'), (-1, 'haulR')):
            d = soft(0.12, 0.60, t) ** 1.4
            st.lay(bone, ROPE[s][1].lerp(Vector((s * 0.62, 3.30, 0.05)), d), Matrix.Rotation(math.radians(70 * d), 3, 'X'))
    stage.clip('die', 1.2, breaks, tuple(falling(r, j) for j, r in enumerate(ready)), fps=30, cyclic=False)

    def quiet(st, t):
        swung(st, 0.012 * math.sin(2 * math.pi * t / 3.5))
        for s, bone in ((1, 'haulL'), (-1, 'haulR')): st.lay(bone, SLUNG[s] + Vector((0, -TIED, 0)), Matrix.Rotation(math.radians(-50), 3, 'X'))
    stage.clip('rest', 7.0, quiet, (sitting(P(0.85, 3.45, 24), 0), sitting(P(-1.45, 2.75, -20), 1), sitting(P(1.75, 1.95, 34), 2)), fps=10)

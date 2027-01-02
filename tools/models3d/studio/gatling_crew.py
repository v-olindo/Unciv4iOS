"""
How the Gatling gun is served, after the manual of 1878, for gatling.py: one turns the crank at the right, one puts the cases in from the left and takes them out, the gunner stands at the end of the trail on its left, watches where
the shots fall and gives the word.
Nothing recoils: it only shivers. Places in the metres of the gun, around its axle, until P() takes them to the stage.
"""
import math
import bpy
from mathutils import Matrix, Vector

CREW = 3
FIRES = None
TOUCH = {**{(rope, part): 'the loop of the drag rope is worn over the shoulder, its end hangs down' for rope in ('ropeL', 'ropeR') for part in ('trunk', 'legs', 'head', 'arms')}}
PICTURE = ((1536, 768), [(0, 0, 768), (768, 0, 384), (1152, 0, 384), (768, 384, 384)])
SKIN, FAR_MAN = 1900, 560


def crew(k):
    from crews import sack_coat
    return sack_coat(k)


def clips(stage):
    from gatling import ARM, AXIS, CASE, CASE_FOOT, CHEST, CRANK, GAUGE, MAN, TAIL, TRUNNION, WHEEL
    from moves import CHEST as ON_CHEST, HIP, LOOSE, SHADE, breathing, cycle, falling, flinching, gait, going, sitting, waiting
    from stage import Free, On, Pose, smooth
    k, K = stage.k, MAN / 0.65
    def soft(a, b, t): return smooth(min(1, max(0, (t - a) / (b - a))))
    def P(x, y, turn=0): return (x * k, y * k, turn)
    def own(pose, x, ahead, up): return (pose.place(K) @ Vector((x, -ahead, up))) / k
    UP = Vector((0, 0, 1))

    # --- What moves
    def on_gun(st, at): bpy.context.view_layer.update(); return st.rig.matrix_world.inverted() @ st.place('gun', at)
    def laid(st, aside=0.0, up=2.0, shiver=0.0): st.turn('gun', z=aside + 0.35 * shiver, x=-up + 0.5 * shiver)
    def sits(st, lift=0.0):
        """The case in the hopper, or [lift] metres above it"""
        a, b = on_gun(st, CASE_FOOT + UP * lift), on_gun(st, CASE_FOOT + UP * (lift + 1))
        st.carry('case', CASE_FOOT, a, (b - a).normalized())
    def turned(st, rounds):
        st.turn('crank', x=360 * 2 * rounds)
        st.turn('tube', y=360 * rounds)

    # --- Places: 0 at the crank, 1 with the cases, 2 at the end of the trail
    A, B, C = P(-0.50, 0.93, 32), P(0.53, 1.00, -42), P(0.40, 2.28, -10)
    handle = lambda pole=(-0.5, -0.7, -0.2): On('crank', (CRANK.x - 0.082, CRANK.y, CRANK.z - ARM), (1, 0, 0), (0, -1, 0.2), pole)
    upon = lambda at, pole=(-0.6, -0.5, -0.2): On('case', tuple(CASE_FOOT + UP * at), (0, 0, 1), (-1, 0, 0), pole)
    def at_crank(lean=10.0, turn=0.0, look=(4, 0, 0), b=0, **how):
        return Pose(at=A, hips=(lean * 0.45, 2, 0), trunk=(lean - 2 * b, turn - 4, 0), look=look, sink=0.05, ahead=0.02, feet=((0.13, -0.14, 18), (0.12, 0.17, 8)), **{**dict(R=handle(), L=HIP['L'](b)), **how})
    def with_case(lean=4.0, turn=0.0, look=(0, 0, 0), b=0, **how):
        return Pose(at=B, hips=(6, 3, -2), trunk=(lean + 4 - 2 * b, turn, 1), look=look, sink=0.035, feet=((0.12, 0.13, 12), (0.14, -0.08, 22)), **{**dict(R=upon(0.44), L=HIP['L'](b)), **how})
    def watches(b=0, sway=0.0, look=(0, 0, 0), **how): return waiting(C, 1, b, sway, look, **{**dict(R=HIP['R'](b), L=LOOSE['L'](0.02, b)), **how})
    points = Free((-0.260, 1.400, 0.560), (-0.6, -0.5, -0.1), (0, 4, 30))

    # --- Waiting
    def still(st, t):
        laid(st)
        sits(st)
        st.turn('crank', x=0)
    a = [(t, at_crank(lean, turn, look, b, **more)) for t, lean, turn, look, b, more in ((0, 9, 0, (2, 6, 0), 0, {}), (2.2, 6, 10, (-4, 26, 0), 1, {}), (4.4, 10, -2, (4, -4, 0), 0, {}), (6.0, 9, -5, (-8, -34, 0), 1, {}), (7.8, 10, -4, (-6, -28, 0), 0, {}), (9.6, 10, 2, (6, 8, 0), 1, {}), (12.0, 9, 0, (2, 6, 0), 0, {}))]
    b = [(t, with_case(lean, turn, look, b_, **more)) for t, lean, turn, look, b_, more in ((0, 4, 0, (2, 10, 0), 0, {}), (1.8, 5, 4, (-8, -4, 0), 1, {}), (3.6, 3, 16, (-4, 34, 0), 0, {}), (5.8, 3, 18, (-4, 42, 0), 1, dict(L=SHADE['L']())), (7.6, 4, 8, (0, 20, 0), 0, {}), (9.8, 6, -2, (8, -6, 0), 1, {}), (12.0, 4, 0, (2, 10, 0), 0, {}))]
    c = breathing(C, 1, 12.0, [(0, (-2, 8, 0), 0), (2.0, (-6, -16, 0), 0.4), (4.4, (-4, 4, 0), 0.5), (7.0, (4, 30, 0), 0.2), (9.4, (-3, 0, 0), 0.0)], lambda b, t: dict(R=HIP['R'](b), L=SHADE['L']() if 4.2 < t < 6.8 else LOOSE['L'](0.02, b)))
    ready = (a[0][1], b[0][1], c[0][1])
    stage.stand(*ready)
    stage.clip('idle', 12.0, still, (a, b, c), fps=10)

    # --- Fire: the crank is at full speed when the first round goes, at five ninths of the clip
    LONG, BEGIN = 1.70, 0.34
    def round_(t): return soft(BEGIN, LONG - 0.02, t)
    def fires(st, t):
        u = soft(0.90, 1.0, t) * (1 - soft(1.48, 1.60, t))
        laid(st, 0.0, 2.0, u * math.sin(t * 50))
        sits(st)
        turned(st, round_(t))
        st.turn('frame', x=0.12 * u * math.sin(t * 47))
        st.shift('frame', y=0.008 * u)
    def cranked(t):
        """His trunk goes along with the hand"""
        a_ = 2 * math.pi * 2 * round_(t)
        return at_crank(14 - 7 * math.sin(a_), 4 * math.cos(a_), (-2, -8, 0), L=Free((0.240, 0.800, 0.130), (0.6, -0.1, -0.5), (-10, 10, -20)), R=handle((-0.55, -0.6, -0.25)))
    grind = [(0.0, ready[0]), (0.28, cranked(0.0))] + [(t, cranked(t)) for t in (0.40 + 0.065 * i for i in range(19))] + [(1.66, cranked(LONG)), (LONG, cranked(LONG).but(look=(2, 2, 0)))]
    holds = with_case(8, -4, (6, 4, 0), R=upon(0.50))
    shrinks = holds.but(trunk=(12, -6, 2), look=(14, 10, 0), sink=0.07, L=Free((0.140, 1.540, 0.060), (0.8, -0.35, 0.1), (10, 0, 50)))
    orders = watches(0, 0.3, (-4, -4, 0), R=points, L=SHADE['L']())
    after = (cranked(LONG).but(look=(2, 2, 0)), holds, watches(1, 0.3, (-4, -8, 0)))
    stage.clip('attack', LONG, fires, (grind, [(0, ready[1]), (0.5, holds), (0.95, shrinks), (1.5, shrinks), (LONG, after[1])], [(0, ready[2]), (0.24, orders), (0.9, orders), (1.3, watches(0, 0.3, (-3, 0, 0), L=SHADE['L']())), (LONG, after[2])]), fps=30, cyclic=False)

    # --- The next case: the empty one is drawn up and out, goes into the chest, and a full one comes back
    SECONDS, OUT, DROP, TAKE, IN = 7.0, 0.95, 2.45, 3.05, 5.15
    BOX = (1.12, 1.06, 178)
    bend = lambda **how: Pose(at=P(*BOX), feet=((0.16, 0.06, 16), (0.17, -0.10, 20)), **how)
    carries = dict(R=upon(0.47, (-0.6, -0.45, -0.3)), L=upon(0.14, (0.6, -0.45, -0.3)))
    def borne(pose):
        """Upright before his chest"""
        bow = math.radians(pose.hips[0] + pose.trunk[0])
        return own(pose, 0.02, 0.30 + 0.25 * math.sin(bow) + pose.ahead, 0.92 - 0.28 * (1 - math.cos(bow)) - pose.sink), (pose.place(K).to_3x3() @ Vector((-0.10, -0.16, 1))).normalized()
    there = going([(x * k, y * k) for x, y in ((0.53, 1.00), (0.80, 1.08), BOX[:2])], 1.45, 2.10, K, last=BOX[2])
    back = going([(x * k, y * k) for x, y in (BOX[:2], (0.80, 1.08), (0.53, 1.00))], 3.50, 4.15, K, last=-42)
    IN_BOX = (CHEST + Vector((0.02, -0.02, 0.12)), Vector((0.03, 0.05, 1)).normalized())
    def case_at(st, t):
        def mix(a_, b_, u): return a_[0].lerp(b_[0], u), (a_[1] * (1 - u) + b_[1] * u).normalized()
        seat = (on_gun(st, CASE_FOOT), (on_gun(st, CASE_FOOT + UP) - on_gun(st, CASE_FOOT)).normalized())
        high = (seat[0] + seat[1] * 0.16, seat[1])
        if t < 0.50: return seat
        if t < OUT: return mix(seat, high, soft(0.50, OUT, t))
        def along_(script, t):
            i = max(0, min(len(script) - 2, sum(1 for s, _ in script if s <= t) - 1))
            (t0, p0), (t1, p1) = script[i], script[i + 1]
            u = min(1, max(0, (t - t0) / max(1e-6, t1 - t0)))
            return mix(borne(p0), borne(p1), u if p0.even and p1.even else smooth(u))
        if t < 1.45: return mix(high, borne(with_case()), soft(OUT, 1.40, t))
        if t < 2.15: return along_([(1.45, with_case()), *there, (2.20, bend())], t)
        if t < TAKE: return mix(mix(borne(bend()), IN_BOX, soft(2.15, DROP, t)), IN_BOX, 0)
        if t < 3.50: return mix(IN_BOX, borne(bend()), soft(TAKE, 3.45, t))
        if t < 4.20: return along_([(3.50, bend()), *back, (4.25, with_case())], t)
        if t < 4.75: return mix(borne(with_case()), high, soft(4.20, 4.75, t))
        return mix(high, seat, soft(4.80, IN, t))
    def serve(st, t):
        laid(st)
        turned(st, 0.5 * soft(5.35, 6.05, t) + 0.5 * soft(6.05, 6.75, t))
        st.carry('case', CASE_FOOT, *case_at(st, t))
    stoops = bend(hips=(36, 0, 0), trunk=(38, 0, 0), look=(-8, 0, 0), sink=0.30, ahead=-0.10)
    feeds = [(0.0, after[1]), (0.48, with_case(3, -4, (-10, 0, 0), R=upon(0.50))), (OUT, with_case(-2, -4, (-14, 0, 0), R=upon(0.50))), (1.18, with_case(0, 0, (-4, 0, 0), R=upon(0.47), L=upon(0.14))), (1.45, with_case(**carries)), *((t, p.but(**carries)) for t, p in there),
             (DROP, stoops.but(**carries)), (2.58, stoops.but(R=LOOSE['R'](0.10), L=LOOSE['L'](0.10))), (2.86, stoops.but(R=LOOSE['R'](0.14), L=LOOSE['L'](0.08), look=(-4, 8, 0))), (TAKE, stoops.but(**carries)), (3.48, bend(trunk=(0, 0, 0), sink=0.04, **carries)), *((t, p.but(**carries)) for t, p in back),
             (4.25, with_case(**carries)), (4.72, with_case(6, 4, (-14, 0, 0), R=upon(0.42), L=upon(0.14))), (4.86, with_case(7, 4, (-10, 0, 0), R=upon(0.44), L=LOOSE['L'](0.1))), (IN, with_case(8, 0, (0, 0, 0), R=upon(0.47))), (5.6, with_case(4, 0, (2, 4, 0))), (SECONDS, ready[1])]
    cools = at_crank(2, 12, (-6, 22, 0), R=LOOSE['R'](0.06), L=HIP['L']())
    def last(t): return 2 * math.pi * 2 * (0.5 * soft(5.35, 6.05, t) + 0.5 * soft(6.05, 6.75, t))
    sweats = [(0.0, after[0]), (0.55, cools), (1.1, cools.but(R=Free((-0.060, 1.690, 0.180), (-0.75, -0.30, 0.0), (-10, 10, 62)), look=(6, 4, 0))), (1.7, cools.but(R=Free((0.050, 1.690, 0.180), (-0.75, -0.30, 0.0), (-10, 10, 62)), look=(6, -4, 0))), (2.3, cools), (4.6, cools.but(look=(4, -12, 0), trunk=(4, 0, 0))), (5.1, at_crank(10)),
              *((t, at_crank(12 - 5 * math.sin(last(t)), 3 * math.cos(last(t)))) for t in (5.35 + 0.1 * i for i in range(15))), (SECONDS, ready[0])]
    lays = [(0.0, after[2]), (1.4, watches(0, 0.5, (-2, 14, 0), L=SHADE['L']())), (3.2, watches(1, 0.3, (-2, -10, 0), L=SHADE['L']())), (4.4, watches(0, 0.1, (6, -20, 0))), (5.8, watches(1, 0.0, (-3, 0, 0))), (SECONDS, ready[2])]
    stage.clip('reload', SECONDS, serve, (sweats, feeds, lays), fps=15, cyclic=False)

    # --- On the road: two haul, the gunner holds the trail up. The case is in the chest
    STRIDE, LAPS, TILT = 1.55, 0.76, 20.0
    way = STRIDE * K / k
    def rolls(st, t):
        u = 2 * math.pi * t / LAPS
        nod = 0.25 * math.sin(2 * u)
        st.turn('frame', x=TILT + nod)
        st.shift('frame', z=0.007 * math.sin(2 * u + 0.8))
        for axle in ('axleL', 'axleR'): st.turn(axle, x=math.degrees(way * t / LAPS / WHEEL) - TILT - nod)
        for rope in ('ropeL', 'ropeR'): st.shift(rope, y=-2.0, z=6.0)
        st.shift('stores', z=-3.0); st.shift('case', z=-4.0)
    def hauls(s, shift):
        def make(u):
            return gait((s * 0.50 * k, -2.14 * k, 0), u + shift, STRIDE, lean=25, back=0.16, low=0.08, hips=0.45, sway=4, look=-4,
                        R=Free((-0.030 if s < 0 else -0.150, 1.230 if s < 0 else 1.050, 0.280), (-0.6, -0.5, -0.2), (0, 4, 20)), L=Free((0.150 if s < 0 else 0.030, 1.050 if s < 0 else 1.230, 0.280), (0.6, -0.5, -0.2), (0, 4, 20)))
        return make
    grips = lambda s: On('frame', (s * 0.070, 2.03, 0.165), (0, -0.95, 0.30), (0, 0, -1), (0.5 * s, -0.5, -0.5))
    def lifts(u): return gait(P(0.0, 2.66, 0), u + 0.5, STRIDE, lean=23, back=0.02, low=0.10, hips=0.5, look=0, wide=0.13, R=grips(-1), L=grips(1))
    stage.clip('walk', LAPS, rolls, (cycle(LAPS, 30, hauls(-1, 0.0)), cycle(LAPS, 30, hauls(1, 0.45)), cycle(LAPS, 30, lifts)), fps=30)

    # Halted: the trail comes down, each to his post, the case goes in
    LASTS = 3.4
    def halts(st, t):
        u = soft(0.0, 0.5, t)
        st.turn('frame', x=TILT * (1 - u) ** 1.5)
        for axle in ('axleL', 'axleR'): st.turn(axle, x=-TILT * (1 - u) ** 1.5)
        st.shift('stores', z=-0.50 * (1 - soft(0.2, 1.2, t)))
        if t < 0.45:
            for rope in ('ropeL', 'ropeR'): st.shift(rope, y=-2.0, z=6.0 - 1.9 * soft(0.0, 0.45, t))
        laid(st)
        seat = (on_gun(st, CASE_FOOT), (on_gun(st, CASE_FOOT + UP) - on_gun(st, CASE_FOOT)).normalized())
        high = (seat[0] + seat[1] * 0.16, seat[1])
        hold = borne(with_case())
        if t < 1.9: st.shift('case', z=-4.0)
        elif t < 2.05: st.carry('case', CASE_FOOT, *hold)
        else:
            v, d = soft(2.05, 2.55, t), soft(2.60, 2.95, t)
            at = hold[0].lerp(high[0], v).lerp(seat[0], d)
            st.carry('case', CASE_FOOT, at, (hold[1] * (1 - v) + seat[1] * v).normalized())
    def comes(s, start, points, turn, arrives): return [(0.0, start), *going([(x * k, y * k) for x, y in points], 0.30, arrives, K, last=turn)]
    first = comes(-1, hauls(-1, 0.0)(0), ((-0.50, -2.14), (-1.24, -1.5), (-1.40, 0.6), (-1.06, 1.32), (-0.50, 0.93)), 32, 2.2) + [(2.6, at_crank(8)), (LASTS, ready[0])]
    second = comes(1, hauls(1, 0.45)(0), ((0.50, -2.14), (1.24, -1.4), (1.40, 0.5), (1.02, 1.28), (0.53, 1.00)), -42, 1.85) + [(1.98, with_case(**carries)), (2.5, with_case(6, 4, (-14, 0, 0), R=upon(0.42), L=upon(0.14))), (2.66, with_case(8, 4, (-10, 0, 0), R=upon(0.47), L=LOOSE['L'](0.1))), (2.96, with_case(8, -4, (0, 0, 0), R=upon(0.52))), (LASTS, ready[1])]
    c0 = lifts(0)
    sets = c0.but(hips=(40, 0, 0), trunk=(36, 0, 0), look=(-20, 0, 0), sink=0.34, ahead=-0.16, feet=((0.20, 0.05, 12), (0.20, -0.06, 14)), lift=(0, 0), pitch=(0, 0), even=False)
    third = [(0.0, c0), (0.42, sets), (0.58, sets.but(R=LOOSE['R'](0.12), L=LOOSE['L'](0.12))), *going([(x * k, y * k) for x, y in ((0.0, 2.66), (0.26, 2.62), (0.40, 2.28))], 0.9, 1.9, K, last=-14), (LASTS, ready[2])]
    stage.clip('settle', LASTS, halts, (first, second, third), fps=15, cyclic=False)

    # --- Struck, and broken
    def shaken(st, t):
        u = math.exp(-t * 9)
        laid(st, 4 * math.sin(t * 20) * u)
        sits(st)
        st.turn('frame', x=-1.8 * math.sin(t * 24) * u, y=2.4 * math.sin(t * 19) * u)
    stage.clip('hit', 0.5, shaken, (flinching(ready[0], 1), flinching(ready[1], -1), flinching(ready[2], 1)), fps=30)
    def breaks(st, t):
        """The right wheel goes at the hub; the gun swings over in its fork and points into the sky, the case flies off"""
        u, v = soft(0.04, 0.40, t), soft(0.06, 0.90, t)
        bounce = math.exp(-max(0, t - 0.40) * 7) * abs(math.sin(max(0, t - 0.40) * 16))
        st.turn('frame', y=-24 * u + 5 * bounce, x=4 * u - 2 * bounce, z=-9 * u)
        st.shift('frame', z=-0.29 * u + 0.05 * bounce, x=-0.06 * u, y=0.08 * u)
        fall = soft(0.45, 1.10, t)
        st.turn('axleR', x=130 * v, y=24 * u - 76 * fall, z=12 * v)
        st.shift('axleR', x=-0.44 * v - 0.10 * fall, y=-0.70 * v, z=0.05 * u + 0.15 * math.sin(math.pi * v) - 0.22 * fall)
        st.turn('gun', x=-24 * soft(0.12, 0.5, t) + 4 * bounce, z=16 * soft(0.1, 0.5, t))
        d = soft(0.06, 0.62, t)
        a_ = on_gun(st, CASE_FOOT) if t < 0.06 else stage_seat
        st.carry('case', CASE_FOOT, a_.lerp(Vector((0.98, -0.42, 0.03)), d) + UP * 0.55 * math.sin(math.pi * d), (UP * (1 - d) + Vector((0.75, 0.62, 0.03)) * d + Vector((0.6, 0, 0)) * math.sin(math.pi * d)).normalized())
    stage_seat = Vector(CASE_FOOT)
    stage.clip('die', 1.2, breaks, (falling(ready[0], 0), falling(ready[1], 2), falling(ready[2], 1)), fps=30, cyclic=False)

    def quiet(st, t):
        laid(st, 0, -6)
        sits(st)
    stage.clip('rest', 7.0, quiet, (sitting(P(-1.25, 0.60, 40), 0), sitting(P(1.30, 0.62, -40), 1), sitting(P(0.50, 2.50, -20), 2)), fps=10)

"""
How the trebuchet is worked, for trebuchet.py: the throw after the figures of the sheet (docs/ios-port/units/refs/Trebuchet.md, section 4), the long swing afterwards, two men who walk in the drums to draw the arm,
the stone that is carried to the trough, the master with the cord. On the march all of it lies on a wagon and is put up again where they halt.
All places in the metres of the engine until P() takes them to the stage. Angles: of the arm as in the sheet, of the sling from ahead over the top.
"""
import math
from mathutils import Matrix, Vector

CREW = 3
PICTURE = ((1536, 768), [(0, 0, 768), (768, 0, 384), (1152, 0, 384), (768, 384, 384)])
SKIN, FAR_MAN = 1900, 560
# second of the real throw, arm, box, sling: worked out for arms of 10.5 and 1.3 m. This one is half as long and so takes 0.69 of the time.
THROW = ((0.45, -34.7, 0, -5), (0.60, -29, -2, -8), (0.70, -23, -4, -17), (0.80, -18, -4, -24), (1.0, -4, -4, -50), (1.2, 13, -3, -85), (1.4, 33, 2, -124), (1.5, 45, 5, -146), (1.6, 56, 9, -171), (1.75, 73, 15, -210), (1.9, 90, 20, -252), (2.2, 118, 21, -318),
         (2.8, 143, -1, -425), (3.5, 127, -32, -476), (4.5, 108, -9, -438), (5.5, 82, 13, -456), (6.5, 97, -7, -447), (7.5, 87, 3, -451), (8.5, 90, 0, -450), (9.5, 90, 0, -450))
PACE, START = 0.69, 0.10
RELEASE = START + (1.75 - 0.45) * PACE  # 1.0, where the game lets the stone go: five ninths of the clip


def crew(k):
    from crews import engineer
    return engineer(k)


def _curve(keys, t, j):
    """Through all keys, without corners (Catmull and Rom)"""
    if t <= keys[0][0]: return keys[0][j]
    if t >= keys[-1][0]: return keys[-1][j]
    i = max(n for n, key in enumerate(keys) if key[0] <= t)
    a, b = keys[i], keys[i + 1]
    before, after = keys[max(0, i - 1)], keys[min(len(keys) - 1, i + 2)]
    h = b[0] - a[0]
    u = (t - a[0]) / h
    m0 = (b[j] - before[j]) / (b[0] - before[0]) * h if i else 0
    m1 = (after[j] - a[j]) / (after[0] - a[0]) * h
    return (2 * u ** 3 - 3 * u * u + 1) * a[j] + (u ** 3 - 2 * u * u + u) * m0 + (-2 * u ** 3 + 3 * u * u) * b[j] + (u ** 3 - u * u) * m1


def clips(stage):
    from trebuchet import AXLE, CARTWHEEL, COCKED, DEEP, DRUM, HAUL_AT, HINGE, LONG, PILE, POST, POUCH, R_DRUM, SHORT, SIDE, SLING, TIP, TROUGH, X_DRUM, arm_point
    from moves import CHEST, HIP, LOOSE, SHADE, breathing, cycle, falling, flinching, gait, going, sitting, waiting
    from stage import Free, On, Pose, smooth, where
    unit = stage.unit
    k, K = stage.k, unit.MAN / 0.65
    M_ = K / k                                   # metres of the engine in one of a man
    def soft(a, b, t): return smooth(min(1, max(0, (t - a) / (b - a))))
    def P(x, y, turn=0): return (x * k, y * k, turn)
    def own(pose, x, ahead, up): return (pose.place(K) @ Vector((x, -ahead, up))) / k
    def Rx(d): return Matrix.Rotation(math.radians(d), 3, 'X')
    def Rz(d): return Matrix.Rotation(math.radians(d), 3, 'Z')
    def Ry(d): return Matrix.Rotation(math.radians(d), 3, 'Y')
    UP, UNDER = Vector((0, 0, 1)), Vector((0, 0, -DEEP))
    REST = {b: Vector(at) for b, (_, at) in unit.BONES.items()}
    d0 = POUCH - TIP
    beta0 = math.degrees(math.atan2(d0.z, d0.y))

    # --- The engine in any state
    def sling(a, psi):
        """(where the pouch is, how it is turned): it is never below the trough"""
        tip = arm_point(LONG, a)
        drop = (tip.z - TROUGH) / SLING
        if -180 < psi < 0 and drop < 1: psi = max(psi, -math.degrees(math.asin(max(-1, drop))))
        r = math.radians(psi)
        d = Vector((0, -math.cos(r), math.sin(r)))
        return tip + d * SLING, Rx(math.degrees(math.atan2(d.z, d.y)) - beta0)
    def engine(st, a=COCKED, swing=0.0, psi=-5.0, stone=True, rope=True, hand=None):
        """[rope]: whether the hauling rope is on the arm. It stays there and runs off the drum with the shot: nobody could hook it on again up there."""
        st.turn('arm', x=a - COCKED)
        st.lay('box', arm_point(-SHORT, a), Rx(-swing))
        at, turn = sling(a, psi)
        st.lay('pouch', at, turn)
        if stone is True: st.lay('shot', at, turn)
        elif stone is None: st.lay('shot', POUCH + Vector((0, -12, -12)))
        else: st.lay('shot', *stone)
        st.lay('haul', arm_point(HAUL_AT, a) if rope is True else DRUM + UP * 0.16 if not rope else (DRUM + UP * 0.16).lerp(arm_point(HAUL_AT, a), rope))
        st.lay('line', hand if hand is not None else REST['line'])
    def thrown(t):
        """Arm, box and sling so many seconds after the cord is pulled"""
        real = 0.45 + max(0.0, t) / PACE
        return tuple(_curve(THROW, real, j) for j in (1, 2, 3))

    # --- Waiting: drawn, the stone in the sling, everybody at the sides, the cord in the master's hand
    A, B, C = P(2.36, 2.85, -34), P(-2.35, -1.15, 14), P(-1.45, 4.05, 32)
    CORD = lambda b=0: On('line', tuple(REST['line']), (1, 0.2, 0), (0.2, -1, 0.2), (0.6, -0.25, -0.45))
    LYING = own(Pose(at=C), 0.12, 0.40, 0.24)  # the end of the cord, over the last beam of the frame, when nobody holds it
    hand_of = lambda pose, b=0.0: own(pose, 0.250, 0.300, 1.000 + 0.006 * b)
    a = breathing(A, 0, 12.0, [(0, (2, -20, 0), 0), (2.8, (-10, 12, 0), 0.5), (5.0, (6, 30, 0), 0.2), (8.4, (4, -30, 0), 0.0)], lambda b, t: dict(R=HIP['R'](b), L=LOOSE['L'](0.02, b) if t < 5 or t > 9.5 else HIP['L'](b)))
    b = breathing(B, 1, 12.0, [(0, (4, 6, 0), 0), (2.0, (0, 34, 0), 0.5), (4.6, (-12, 24, 0), 0.3), (7.8, (4, -20, 0), 0.1)], lambda b, t: dict(R=LOOSE['R'](0.02, b), L=HIP['L'](b) if t < 4.0 or t > 8.0 else SHADE['L']()))
    c = breathing(C, 1, 12.0, [(0, (2, 10, 0), 0), (2.4, (-8, 24, 0), 0.3), (5.6, (4, -14, 0), 0.1), (9.0, (0, 26, 0), 0.2)], lambda b, t: dict(R=HIP['R'](b) if t < 5.2 or t > 9.4 else CHEST['R'](b), L=CORD(0)))
    ready = (a[0][1], b[0][1], c[0][1])
    stage.stand(*ready)
    def still(st, t):
        engine(st, hand=hand_of(ready[2]))
        st.lay('box', HINGE, Rx(0.7 * math.sin(2 * math.pi * t / 4)))
    stage.clip('idle', 12.0, still, (a, b, c), fps=10)

    stoops = Pose(at=C, hips=(32, 0, 0), trunk=(42, -8, 0), look=(-6, 0, 0), sink=0.26, ahead=-0.10, feet=((0.12, 0.12, 14), (0.12, -0.10, 20)), L=CORD())
    # --- The throw
    def throw(st, t):
        u = t - START
        a_, box, psi = thrown(u)
        pull = soft(0.0, 0.12, t) * (1 - soft(0.5, 1.2, t))
        engine(st, a_, box, psi, stone=True if t < 1.002 else None, hand=hand_of(ready[2]) + Vector((-0.34, 0.30, -0.10)) * pull)
        # The frame is jerked back as the stone is dragged along, then ahead, and creaks as the box swings
        rock = 0.9 * soft(0.1, 0.45, u) * (1 - soft(0.6, 0.95, u)) - 1.3 * soft(0.75, 1.0, u) * (1 - soft(1.1, 1.5, u))
        for bone in ('sideL', 'sideR'): st.turn(bone, x=-rock * 0.5)
        st.turn('stores', x=-0.12 * rock)
    yank = ready[2].but(hips=(-6, -12, -2), trunk=(-8, -16, -6), look=(-2, 20, 4), sink=0.07, ahead=-0.05, L=CORD())
    watch = lambda p, j, up=24: waiting(p, j, 0, 0.3, (-up, (16, 20, 14)[j], 0))
    after = [watch(A, 0).but(R=SHADE['R'](), L=LOOSE['L'](0.05)), watch(B, 1).but(R=LOOSE['R'](0.04), L=SHADE['L']()), watch(C, 2).but(R=HIP['R'](), L=CORD(0))]
    shrink = [ready[0].but(hips=(6, 6, 2), trunk=(12, 8, 4), look=(-4, 10, 0), sink=0.08, R=CHEST['R'](), L=CHEST['L']()), ready[1].but(hips=(6, -6, -2), trunk=(12, -8, -4), look=(-6, 12, 0), sink=0.08, R=CHEST['R'](), L=CHEST['L']())]
    stage.clip('attack', 1.8, throw, ([(0, ready[0]), (0.35, shrink[0]), (0.8, shrink[0]), (1.35, after[0]), (1.8, after[0])], [(0, ready[1]), (0.40, shrink[1]), (0.85, shrink[1]), (1.4, after[1]), (1.8, after[1])], [(0, ready[2]), (0.13, yank), (0.55, yank), (1.2, after[2]), (1.8, after[2])]), fps=30, cyclic=False)

    # --- Drawn again. What takes half an hour at Warwick takes them a quarter of a minute.
    SECONDS = 16.8
    SWUNG, DRAW, DRAWN, LOOSED = 3.9, 4.5, 9.9, 10.3
    TURNS = 540.0                                # degrees of the drums: the spokes stand again as they did, with room between them to climb out
    STRIDE = 1.22                                # metres of a man in two steps
    def walked(t): return TURNS * min(1, max(0, (t - DRAW) / (DRAWN - DRAW)))
    gaits_ = math.radians(1) * (R_DRUM - 0.05) / M_ / STRIDE * TURNS  # how often two steps
    def drawn(t):
        x = min(1, max(0, (t - DRAW) / (DRAWN - DRAW)))
        return 90 + (COCKED - 90) * (x + 0.006 * math.sin(4 * math.pi * gaits_ * x))
    # The third stone of the heap goes up to the sling
    heap = PILE + Vector((0.10, 0.17, 0.44))
    at_pile, at_trough = P(-2.28, -1.42, 38), P(0.0, -1.22, 180)
    carry = {side: On('shot', tuple(POUCH + Vector((x, 0.02, -0.03))), (0, -0.3, 1), (0, -1, -0.3), (x * 4, -0.35, -0.35)) for side, x in (('R', -0.172), ('L', 0.172))}  # between both hands
    carrying = going([(x * k, y * k) for x, y in ((-2.28, -1.42), (-2.05, -2.95), (-0.65, -3.35), (0.0, -2.75))], 12.75, 13.95, K, pace=1.05, R=carry['R'], L=carry['L'], last=180)
    under = ((14.22, -2.25), (14.46, -1.72), (14.70, -1.22))  # bent low: the box hangs over the way to the sling
    ways = [(11.95, at_pile, (0.0, 0.52, 0.20), False), (12.45, at_pile, (0.0, 0.34, 0.90), False), *((t, p.at, (0.0, 0.34, 0.93), p.even) for t, p in carrying), *((t, P(0.0, y, 180), (0.0, 0.50, 0.56), False) for t, y in under), (14.98, at_trough, None, False)]
    def stone_at(t):
        if t < 11.80: return UNDER, None
        if t < 11.95: return heap, Rz(at_pile[2])
        i = max(0, sum(1 for w in ways if w[0] <= t) - 1)
        if i >= len(ways) - 1: return True
        (t0, w0, h0, e0), (t1, w1, h1, e1) = ways[i], ways[i + 1]
        u = min(1, max(0, (t - t0) / max(1e-6, t1 - t0)))
        if not (e0 and e1): u = smooth(u)
        turn = w0[2] + ((w1[2] - w0[2] + 180) % 360 - 180) * u
        place = Pose(at=(w0[0] + (w1[0] - w0[0]) * u, w0[1] + (w1[1] - w0[1]) * u, turn))
        if h1 is None: return own(place, *h0).lerp(POUCH, u), Rz(turn)
        h = [p + (q - p) * u for p, q in zip(h0, h1)]
        here = own(place, *h)
        return heap.lerp(here, soft(11.95, 12.45, t)) if t < 12.45 else here, Rz(turn)
    def serve(st, t):
        if t < SWUNG:
            a_, box, psi = thrown(1.7 + t)
            engine(st, a_, box, psi, stone=None, hand=hand_of(after[2]))
        else:
            a_ = drawn(t)
            hand = hand_of(ready[2])
            hand = hand.lerp(LYING, soft(SWUNG + 0.1, DRAW, t) * (1 - soft(16.05, 16.55, t)))
            engine(st, a_, 1.2 * math.sin(4 * math.pi * gaits_ * (t - DRAW) / (DRAWN - DRAW)) * (DRAW < t < DRAWN), -90.0 if a_ > 40 else min(-5.0, -90.0), stone=stone_at(t), hand=hand)
        for bone in ('treadL', 'treadR'): st.turn(bone, x=walked(t) % 360)
    BEFORE = 0.30  # how far before the shaft they tread
    floor = (DRUM.z - math.sqrt((R_DRUM - 0.05) ** 2 - BEFORE ** 2)) / M_
    def raised(pose, up): return pose.but(sink=pose.sink - up, lift=(pose.lift[0] + up, pose.lift[1] + up))
    def treads(s, shift):
        out = []
        n = 78
        for i in range(n + 1):
            t = DRAW + (DRAWN - DRAW) * i / n
            u = walked(t) / TURNS * gaits_ + shift
            swing = 0.13 * math.sin(2 * math.pi * u)
            out.append((t, raised(gait(P(s * X_DRUM, DRUM.y - BEFORE, 0), u, STRIDE, lean=20, back=0.05, low=0.11, hips=0.4, look=-6, R=Free((-0.15, 1.02, 0.27 - 0.6 * swing), (-0.12, -0.5, -0.6), (0, 6, 20)), L=Free((0.15, 1.02, 0.27 + 0.6 * swing), (0.12, -0.5, -0.6), (0, 6, 20))), floor)))
        return out
    def climb(s, into):
        """Over the brace on the ground and the rim of the drum, between two pairs of spokes: four poses, from outside to inside. [into]: 1 or, on the way out, -1"""
        face = -90 * s * into
        near, far = (0, 1) if into > 0 else (1, 0)  # which foot is inside first
        def on(x, y, turn, up, low, bend, lifts, ahead):
            feet = tuple((0.085, a * into, 8) for a in ahead)
            return Pose(at=P(s * x, y, turn), hips=(bend * 0.45, 0, 0), trunk=(bend * 0.55, 0, 0), look=(-bend * 0.25, 0, 0), sink=low - up, lift=lifts if into > 0 else lifts[::-1], feet=feet if into > 0 else feet[::-1], R=Free((-0.17, 1.02, 0.30), (-0.5, -0.2, -0.5), (0, 6, 20)), L=Free((0.17, 1.02, 0.30), (0.5, -0.2, -0.5), (0, 6, 20)))
        brace = 0.22 / M_
        def bottom(y): return (DRUM.z - math.sqrt((R_DRUM - 0.05) ** 2 - (DRUM.y - y) ** 2)) / M_
        # As far to the front as the drum is open: further back a pair of spokes is in the way of the legs
        y = DRUM.y - 0.97
        return [on(2.04, y - 0.05, face, brace, 0.12, 56, (brace + 0.34, brace), (0.06, -0.06)), on(1.86, y, face, brace + 0.20, 0.14, 88, (bottom(y) + 0.20, brace), (0.27, -0.14)),
                on(1.72, y + 0.03, face, bottom(y) + 0.02, 0.20, 98, (bottom(y) + 0.02, bottom(y) + 0.22), (0.16, -0.20)), on(1.34, y + 0.35, face * 0.30, bottom(y + 0.35), 0.18, 50, (bottom(y + 0.35), bottom(y + 0.35) + 0.03), (0.10, -0.10))]
    def steps_in(s, t0, t1, pose0):
        out = Pose(at=P(s * 2.50, 0.48, -90 * s), trunk=(4, 0, 0), look=(4, 0, 0), sink=0.04)
        return [(t0, out), *((t0 + (t1 - t0) * u, p) for u, p in zip((0.20, 0.42, 0.62, 0.82), climb(s, 1))), (t1, pose0)]
    def steps_out(s, t0, t1):
        return [*((t0 + (t1 - t0) * u, p) for u, p in zip((0.18, 0.38, 0.58, 0.80), climb(s, -1)[::-1])), (t1, Pose(at=P(s * 2.50, 0.48, 90 * s), trunk=(4, 0, 0), sink=0.05))]
    run = lambda way, t0, t1, **how: going([(x * k, y * k) for x, y in way], t0, t1, K, **how)
    left, right = treads(1, 0.0), treads(-1, 0.4)
    first = [(0.0, after[0]), (1.5, watch(A, 0, 10)), *run([(2.36, 2.85), (2.55, 1.9), (2.56, 0.95), (2.50, 0.46)], 1.6, 2.9, last=-90), *steps_in(1, 2.95, 4.45, left[0][1]), *left, *steps_out(1, 9.95, 11.3), *run([(2.56, 0.50), (2.72, 1.1), (2.66, 2.1), (2.36, 2.85)], 11.4, 12.5, last=-34),
             (13.2, waiting(A, 0, 1, 0.4, (4, -10, 0), R=HIP['R'](), L=HIP['L']())), (15.0, waiting(A, 0, 0, 0.2, (0, -34, 0), R=HIP['R'](), L=LOOSE['L']())), (SECONDS, ready[0])]
    second = [(0.0, after[1]), (1.6, watch(B, 1, 8)), *run([(-2.35, -1.15), (-2.72, -0.55), (-2.72, 0.10), (-2.50, 0.46)], 1.7, 2.85, last=90), *steps_in(-1, 2.92, 4.45, right[0][1]), *right, *steps_out(-1, 9.95, 11.0), *run([(-2.56, 0.46), (-2.80, 0.0), (-2.80, -0.8), (-2.46, -1.42)], 11.05, 11.75, last=38),
              (11.98, Pose(at=at_pile, hips=(38, 0, 0), trunk=(42, 0, 0), look=(-10, 0, 0), sink=0.28, ahead=-0.16, feet=((0.17, 0.05, 22), (0.17, -0.10, 22)), **carry)), (12.20, Pose(at=at_pile, hips=(33, 0, 0), trunk=(36, 0, 0), look=(-8, 0, 0), sink=0.25, ahead=-0.12, feet=((0.17, 0.05, 22), (0.17, -0.10, 22)), **carry)), (12.45, Pose(at=at_pile, hips=(-4, 0, 0), trunk=(-6, 0, 0), look=(8, 0, 0), sink=0.05, **carry)),
              *((t, p.but(hips=(-3, 0, 0), trunk=(-6, 0, 0), look=(8, 0, 0), sink=0.07)) for t, p in carrying), *((t, Pose(at=P(0.0, y, 180), hips=(32, 0, 0), trunk=(36, 0, 0), look=(-26, 0, 0), sink=0.20, ahead=-0.06, feet=((0.11, 0.16 * (1 - i % 2 * 2), 8), (0.11, -0.16 * (1 - i % 2 * 2), 8)), **carry)) for i, (t, y) in enumerate(under)),
              (14.98, Pose(at=at_trough, hips=(44, 0, 0), trunk=(46, 0, 0), look=(-14, 0, 0), sink=0.36, ahead=0.02, feet=((0.12, 0.10, 8), (0.12, -0.14, 8)), **carry)),
              *((t, p.but(hips=(26, 0, 0), trunk=(34, 0, 0), look=(-16, 0, 0), sink=0.24) if t < 15.75 else p) for t, p in run([(0.0, -1.30), (0.0, -2.85), (-1.2, -3.25), (-2.75, -2.6), (-2.75, -1.6), (-2.35, -1.15)], 15.25, 16.5, last=14)), (SECONDS, ready[1])]
    HOLDS = {side: On('arm', tuple(arm_point(at) + Vector((-0.10, 0, 0.12))), (0, 1, 0), (1, 0, 0.2)) for side, at in (('R', 4.02), ('L', 4.38))}  # until the hook has it
    SILL = 0.47 / M_
    HOOK = (-SIDE, 3.62, 84)  # he stands on the sill, beside the end of the arm
    minds = lambda **how: raised(Pose(at=P(*HOOK), trunk=(4, 0, 0), look=(4, 0, 0), sink=0.05, feet=((0.15, 0.0, 10), (0.15, 0.0, 10))).but(**how), SILL)
    third = [(0.0, after[2]), (1.4, watch(C, 2, 30).but(L=CORD(0))), (2.8, waiting(C, 1, 1, 0.3, (-20, 20, 0), R=SHADE['R'](), L=CORD(0))), (3.75, waiting(C, 1, 0, 0.3, (6, 10, 0), R=HIP['R'](), L=CORD(0))), (4.42, stoops), *run([(-1.45, 4.05), (-1.25, 3.75), (-1.12, 3.62)], 4.55, 5.1, last=84), (5.30, Pose(at=P(-0.98, 3.62, 84), hips=(10, 0, 0), trunk=(18, 0, 0), sink=0.05, feet=((0.12, 0.26, 6), (0.12, -0.06, 10)), lift=(SILL + 0.08, 0.0))), (5.46, Pose(at=P(-0.74, 3.62, 84), hips=(8, 0, 0), trunk=(14, 0, 0), sink=0.10 - SILL * 0.85, feet=((0.13, 0.08, 6), (0.13, -0.16, 10)), lift=(SILL, SILL + 0.10))), (5.64, minds()),
             (6.0, minds(look=(-24, 0, 0), R=Free((-0.260, 1.700, 0.250), (-0.6, -0.4, -0.2), (0, 6, 20)))), (7.2, minds(look=(-18, -20, 0), R=Free((-0.280, 1.560, 0.280), (-0.6, -0.4, -0.2), (20, 6, 20)))), (8.8, minds(look=(-6, 0, 0))), (9.90, minds(look=(10, 0, 0))), (10.12, minds(hips=(16, 0, 0), trunk=(26, 0, 0), look=(-4, 0, 0), sink=0.12, R=HOLDS['R'], L=HOLDS['L'])),
             (10.60, minds(hips=(16, 0, 0), trunk=(30, 0, 0), look=(4, 0, 0), sink=0.12, R=HOLDS['R'], L=HOLDS['L'])), (11.0, minds()), (14.6, minds(look=(0, -30, 0))), *run([(-1.12, 3.62), (-1.25, 3.85), (-1.45, 4.05)], 15.0, 15.65, last=32),
             (15.98, stoops), (16.1, stoops), (SECONDS, ready[2])]
    stage.clip('reload', SECONDS, serve, (first, second, third), fps=12, cyclic=False)

    # --- On the road: a wagon load
    WY, LAPS, STEP = 1.05, 0.78, 1.45            # the wagon, farther back than the engine stands; two steps
    way = STEP * M_
    PACKED = {'cart': (Vector((0, WY, 0.80)), None), 'sideL': (Vector((-1.78, WY, 1.07)), Ry(90)), 'sideR': (Vector((1.78, WY, 1.33)), Ry(-90)), 'treadL': (Vector((0.0, WY - 1.99, 1.92)), Ry(-90)), 'treadR': (Vector((0.0, WY + 1.03, 1.92)), Ry(90)),
              'arm': (Vector((0.34, WY - 1.70, 2.62)), Rx(-COCKED)), 'pouch': (Vector((0.16, WY + 1.30, 2.42)), None), 'shot': (POUCH + UNDER, None), 'box': (HINGE + Vector((0, 0, -DEEP * 1.25)), None),
              'frame': (REST['frame'] + UNDER, None), 'stores': (REST['stores'] + UNDER, None), 'haul': (DRUM + UP * 0.16 + UNDER, None), 'line': (REST['line'] + UNDER, None)}
    def packed(st, jolt=0.0):
        for bone, (to, turn) in PACKED.items(): st.lay(bone, to + UP * (jolt if bone in ('cart', 'sideL', 'sideR', 'treadL', 'treadR', 'arm', 'pouch') else 0), turn)
    def rolls(st, t):
        u = 2 * math.pi * t / LAPS
        packed(st, 0.012 * math.sin(2 * u))
        for axle in ('axleF', 'axleB'): st.turn(axle, x=math.degrees(way * t / LAPS / CARTWHEEL))
    def hauls(s, shift):
        bar = lambda x: On('cart', (x, -4.02, 1.36 - DEEP), (1, 0, 0), (0, 0.5, 1), (0.6 if x * s > 0.5 * abs(s) * 0.5 and s > 0 or s < 0 and x > -0.46 else -0.6, -0.35, -0.3))
        def make(u):
            x = s * 0.69
            return gait(P(x, WY - 4.02 + 0.50, 0), u + shift, STEP, lean=25, back=0.15, low=0.09, hips=0.45, sway=3, look=-4, R=On('cart', (x - 0.24, -4.02, 1.36 - DEEP), (1, 0, 0), (0, 0.5, 1), (-0.6, -0.35, -0.3)), L=On('cart', (x + 0.24, -4.02, 1.36 - DEEP), (1, 0, 0), (0, 0.5, 1), (0.6, -0.35, -0.3)))
        return make
    def shoves(u): return gait(P(0.0, WY + 3.25 + 0.72, 0), u + 0.2, STEP, lean=28, back=0.18, low=0.10, hips=0.45, sway=3, look=-4, R=On('cart', (-0.26, 3.25, 1.24 - DEEP), (1, 0, 0), (0, 0.5, 1), (-0.6, -0.35, -0.3)), L=On('cart', (0.26, 3.25, 1.24 - DEEP), (1, 0, 0), (0, 0.5, 1), (0.6, -0.35, -0.3)))
    stage.clip('walk', LAPS, rolls, (cycle(LAPS, 30, hauls(1, 0.45)), cycle(LAPS, 30, hauls(-1, 0.0)), cycle(LAPS, 30, shoves)), fps=30)

    # Halted: the ground frame is laid, the drums roll off the wagon, the frames go up, the arm into its bearings, the box is hung and filled
    LASTS = 6.0
    ready_hand = hand_of(ready[2])
    def put(st, bone, u, lift=0.0, to=None, turn=None):
        """[u] of the way from the wagon to its place, over an arc [lift] high"""
        p0, r0 = PACKED[bone]
        end = REST[bone] if to is None else to
        q0, q1 = (r0 or Matrix.Identity(3)).to_quaternion(), (turn or Matrix.Identity(3)).to_quaternion()
        st.lay(bone, p0.lerp(end, u) + UP * lift * math.sin(math.pi * u), q0.slerp(q1, u).to_matrix())
    def sets_up(st, t):
        put(st, 'frame', soft(0.3, 1.2, t))
        put(st, 'stores', soft(0.5, 1.6, t))
        put(st, 'treadL', soft(0.7, 1.9, t), 1.2)
        put(st, 'treadR', soft(0.9, 2.1, t), 1.2)
        put(st, 'sideL', soft(1.7, 3.0, t), 0.3)
        put(st, 'sideR', soft(1.9, 3.2, t), 0.3)
        # The arm hangs high until the frames stand
        up_ = soft(0.5, 1.8, t)
        high = Vector((0, 0.0, AXLE.z + 1.5))
        p0, r0 = PACKED['arm']
        v = soft(3.1, 3.9, t)
        st.lay('arm', p0.lerp(high, up_).lerp(AXLE, v), r0.to_quaternion().slerp(Matrix.Identity(3).to_quaternion(), v).to_matrix())
        sunk = soft(2.0, 3.2, t)
        st.lay('cart', PACKED['cart'][0] + Vector((0, 0.4 * sunk, -DEEP * 0.75 * sunk)))
        w_ = soft(3.5, 4.5, t)
        st.lay('box', PACKED['box'][0].lerp(HINGE, w_) if w_ < 1 else HINGE, Rx(3 * math.sin(6 * (t - 4.5)) * math.exp(-(t - 4.5) * 2.5)) if t > 4.5 else None)
        put(st, 'pouch', soft(3.4, 4.4, t), 0.3)
        st.lay('shot', (POUCH + Vector((0, 0, -1.2))).lerp(POUCH, soft(4.5, 4.8, t)) if t > 4.45 else PACKED['shot'][0])
        st.lay('haul', PACKED['haul'][0].lerp(DRUM + UP * 0.16, soft(0.3, 1.2, t)).lerp(arm_point(HAUL_AT), soft(3.3, 4.1, t)))
        st.lay('line', PACKED['line'][0].lerp(LYING, soft(0.3, 1.2, t)).lerp(ready_hand, soft(5.0, 5.55, t)))
    SILL_ = 0.46 / M_
    def props(s, high):
        """Both hands against the front leg of his side"""
        bone = 'sideL' if s > 0 else 'sideR'
        return {side: On(bone, (s * SIDE + x, -1.98 + (high + z - 0.42) * 0.633 - 0.13, high + z), (0.15, 0.5, 1), (0, 1, 0.15), (0.6 if side == 'L' else -0.6, -0.4, -0.3)) for side, x, z in (('R', 0.07, 0.12), ('L', -0.07, -0.16))}
    def heaves(s, t0, t1):
        """Leans against the side as it comes up, until it stands and is pinned"""
        at = P(s * SIDE, -2.35, 180)
        firm = Pose(at=at, hips=(14, 0, 0), trunk=(20, 0, 0), look=(-26, 0, 0), sink=0.10, ahead=0.09, feet=((0.05, 0.03, 4), (0.05, -0.25, 6)), **props(s, 1.50))
        waits = Pose(at=at, hips=(4, 0, 0), trunk=(6, 0, 0), look=(-26, 0, 0), sink=0.07, feet=firm.feet, R=Free((-0.20, 1.45, 0.40), (-0.6, -0.5, -0.2), (-30, 0, 20)), L=Free((0.20, 1.45, 0.40), (0.6, -0.5, -0.2), (-30, 0, 20)))
        beside = Pose(at=P(s * 1.66, -2.60, 200 * s), look=(-20, 0, 0))
        return [(t0 - 0.3, beside), (t0 + 0.55, beside), (t0 + 0.95, raised(waits, SILL_)), *((t, raised(p, SILL_)) for t, p in ((t0 + 1.35, firm), (t0 + 1.7, firm.but(hips=(17, 0, 0), ahead=0.05)), (t1 - 0.15, firm)))]
    start = (hauls(1, 0.45)(0), hauls(-1, 0.0)(0), shoves(0))
    stage.clip('settle', LASTS, sets_up, ([(0.0, start[0]), *run([(0.69, WY - 3.52), (1.25, -2.62), (1.66, -2.66)], 0.15, 0.7, last=200), *heaves(1, 1.75, 3.65), *run([(0.62, -2.75), (1.7, -2.9), (2.85, -1.6), (2.85, 1.5), (2.36, 2.85)], 3.85, 5.6, last=-34), (LASTS, ready[0])],
                                          [(0.0, start[1]), *run([(-0.69, WY - 3.52), (-1.25, -2.62), (-1.66, -2.66)], 0.15, 0.7, last=-200), *heaves(-1, 1.90, 4.15), *run([(-0.62, -2.75), (-1.7, -2.95), (-2.80, -2.3), (-2.35, -1.15)], 4.4, 5.5, last=14), (LASTS, ready[1])],
                                          [(0.0, start[2]), *run([(0.0, WY + 3.97), (-0.9, 4.6), (-1.50, 3.85)], 0.4, 1.2, last=40), (1.6, Pose(at=P(-1.50, 3.75, 40), look=(-16, 0, 0), R=Free((-0.34, 1.72, 0.20), (-0.6, -0.4, -0.2), (0, 6, 20)))), (2.3, Pose(at=P(-1.50, 3.75, 40), look=(-20, 0, 0), R=Free((-0.30, 1.35, 0.38), (-0.6, -0.4, -0.2), (0, 6, 20)))), (3.0, Pose(at=P(-1.50, 3.75, 36), look=(-20, 0, 0), R=Free((-0.34, 1.75, 0.16), (-0.6, -0.4, -0.2), (0, 6, 20)))), (4.3, waiting(P(-1.50, 3.60, 20), 1, 1, 0.3, (-10, 0, 0), R=HIP['R']())),
                                           (4.95, stoops), (5.05, stoops), (5.6, ready[2]), (LASTS, ready[2])]), fps=15, cyclic=False)

    # --- Struck, and broken
    def shaken(st, t):
        u = math.exp(-t * 8)
        engine(st, hand=hand_of(ready[2]))
        st.lay('box', HINGE, Rx(5 * math.sin(t * 14) * u))
        for bone in ('sideL', 'sideR'): st.turn(bone, x=1.0 * math.sin(t * 26) * u, y=0.8 * math.sin(t * 21) * u)
        st.turn('arm', x=0.9 * math.sin(t * 22) * u)
    stage.clip('hit', 0.5, shaken, tuple(flinching(r, s) for r, s in zip(ready, (1, -1, 1))), fps=30)
    def breaks(st, t):
        """A leg gives way, one side folds outwards, the arm comes down across the other, the box bursts on the ground"""
        u, v, w_ = soft(0.05, 0.60, t), soft(0.10, 0.55, t), soft(0.15, 0.95, t)
        engine(st, rope=1 - soft(0.0, 0.25, t), hand=REST['line'].lerp(LYING, soft(0.05, 0.5, t)))
        bounce = math.exp(-max(0, t - 0.55) * 6) * abs(math.sin(max(0, t - 0.55) * 13))
        st.turn('sideR', y=-74 * u ** 1.4 + 6 * bounce, x=7 * u)
        st.turn('sideL', y=-17 * u, x=-9 * u)
        st.lay('arm', AXLE + Vector((-0.75 * v, -0.2 * v, -2.55 * v ** 1.6 + 0.12 * bounce)), (Matrix.Rotation(math.radians(-14 * v), 3, 'Z') @ Rx(-COCKED * 0.80 * v)))
        st.lay('box', HINGE + Vector((-0.45 * v, -0.55 * v, -(HINGE.z - 2.05) * v ** 1.7 + 0.08 * bounce)), Rx(-9 * v) @ Ry(13 * v))
        st.lay('pouch', POUCH + Vector((-0.3 * v, 0.2 * v, 0)))
        st.lay('shot', POUCH + Vector((-0.9 * w_, -0.9 * w_, -0.20 * v)), Rx(300 * w_))
        st.lay('treadR', REST['treadR'] + Vector((-0.62 * w_, 0.25 * w_, -0.30 * u)), Ry(-38 * u))
        st.lay('treadL', REST['treadL'] + Vector((0.10 * u, 0.35 * w_, -0.30 * u)), Rx(40 * w_) @ Ry(8 * u))
        st.turn('stores', y=0)
    stage.clip('die', 1.2, breaks, tuple(falling(r, j) for j, r in enumerate(ready)), fps=30, cyclic=False)

    # Nobody has drawn it: the arm stands up, the box hangs at the bottom
    def idles(st, t):
        engine(st, 90, 1.5 * math.sin(2 * math.pi * t / 3.5), -90 + 2.5 * math.sin(2 * math.pi * t / 3.5 + 1), stone=None, hand=LYING)
    stage.clip('rest', 7.0, idles, (sitting(P(2.40, 2.05, 40), 0), sitting(P(-2.55, -0.60, -30), 1), sitting(P(-1.55, 3.55, 10), 2)), fps=10)

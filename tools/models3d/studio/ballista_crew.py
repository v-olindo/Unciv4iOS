"""
How the cart ballista is served, for ballista.py. Two wind, hand over hand, each at a cross of the windlass; one of them then takes the end of the stock in one hand and the thong in the other, looks along the bolt
and looses. The third takes bolts out of the tub and lays them into the groove. On the march two draw the cart by its yoke and one pushes. Places in the metres of the engine until P() takes them to the stage.
"""
import math
from mathutils import Matrix, Vector

TOUCH = {('shot', part): 'the bolt is held in the fist, or lies in the crook of the arm' for part in ('arms', 'trunk')}  # contacts that are meant, for mtest.py
LOOSED = 0.50    # the second of the attack in which the game lets the bolt go
AIM = 3.0        # degrees the stock points up
TURNS = -1190.0  # of the windlass to draw it


def clips(stage):
    from ballista import BOLT, CROSS, DRAW, DRAWN, GRIP, MAN, NOCK, OPEN, PIVOT, THONG, WHEEL, WINCH, YOKE, nock
    from moves import CHEST, HIP, LOOSE, SHADE, Cross, breathing, cycle, falling, flinching, gait, going, sitting, waiting
    from stage import Free, On, Pose, smooth
    BONES = stage.unit.BONES
    k, K = stage.k, MAN / 0.65
    def soft(a, b, t): return smooth(min(1, max(0, (t - a) / (b - a))))
    def P(x, y, turn=0): return (x * k, y * k, turn)
    def own(pose, x, ahead, up): return (pose.place(K) @ Vector((x, -ahead, up))) / k  # a place as somebody has it, in the metres of the engine
    UNDER, AHEAD_ = Vector((0, 0, -3.0)), Vector((0, -1, 0))
    TAIL = NOCK + Vector((0, 0, 0.012))  # of the bolt in its groove

    # --- What moves on the engine. 0 let go, 1 drawn
    angles = [(nock(a) - nock(OPEN), a) for a in (OPEN + (DRAWN - OPEN) * i / 40 for i in range(41))]
    def arms(st, drawn, slid=None, tremble=0.0):
        """Arms and string drawn a share of the way; the slider with them, or where it is"""
        far = DRAW * drawn
        i = next((i for i in range(40) if angles[i + 1][0] >= far), 39)
        (d0, a0), (d1, a1) = angles[i], angles[i + 1]
        a = a0 + (a1 - a0) * (far - d0) / (d1 - d0) + tremble
        st.turn('limbL', z=a - DRAWN)
        st.turn('limbR', z=DRAWN - a)
        st.shift('nock', y=-DRAW * (1 - drawn) + 0.004 * tremble)
        st.shift('slider', y=-DRAW * (1 - (drawn if slid is None else slid)))
    def stock(st, up=AIM, side=0.0): st.turn('stock', x=-up, z=side)
    def claw(st, up): st.turn('claw', x=-38 * up)
    def on_stock(st, at): return st.rig.matrix_world.inverted() @ st.place('stock', at)
    def in_groove(st):
        import bpy
        bpy.context.view_layer.update()
        turn = (st.rig.matrix_world.inverted() @ st.whole('stock')).to_3x3().normalized()
        return on_stock(st, TAIL), turn @ AHEAD_
    def hidden(st, *bones):
        for b in bones: st.shift(b, z=-4.0) if b != 'shot' else st.carry('shot', TAIL, UNDER, (0, 0, 1), (0, -1, 0))

    # --- Places. One at the left cross, one at the right one who also aims, the third at the right behind the wheel
    A, B, C, TUB = P(0.56, 1.60, -12), P(-0.54, 1.62, 14), P(-0.98, 0.90, 62), P(-1.06, 1.06, -74)
    cross = Cross('winch', 'stock', WINCH, CROSS, GRIP)
    END = On('stock', (-0.01, 1.16, 1.535), (0.95, 0.3, 0), (0, -0.55, 0.85), (0.3, -0.75, -0.5))     # his left hand on the end of the stock
    PULL = On('line', tuple(THONG + Vector((-0.01, 0.01, -0.045))), (0, 0, 1), (0.25, -1, 0), (-0.6, -0.5, -0.3))  # the thong in his right one
    def held(at, far=0.13): return On('shot', tuple(TAIL + AHEAD_ * far), (0, -1, 0), (0.2, 0, -1), at)

    # --- Waiting, drawn and loaded
    def still(st, t):
        stock(st, AIM + 0.5 * math.sin(2 * math.pi * t / 6), 1.2 * (soft(2.2, 3.4, t) - soft(7.2, 8.4, t)))
        st.carry('shot', TAIL, *in_groove(st), (0, -1, 0))
        st.lay('line', on_stock(st, THONG))
    a = breathing(A, 0, 12.0, [(0, (4, 6, 0), 0), (2.6, (2, 30, 0), 0.5), (5.0, (12, -10, 0), 0.4), (7.4, (0, -26, 0), 0.2), (9.8, (6, 4, 0), 0.1)], lambda b, t: dict(R=cross.fixed('R', 1), L=HIP['L'](b)))
    def sights(b=0, look=(0, 0, 0), lean=0.0):
        return Pose(at=B, hips=(8 + lean, 0, 0), trunk=(16 + lean - 1.5 * b, -6, 3), look=(-12 + look[0], look[1], look[2]), sink=0.06 + 0.003 * b, ahead=0.03, feet=((0.12, 0.14, 10), (0.13, -0.16, 24)), L=END, R=PULL)
    b = [(t, sights(br, look, lean)) for t, br, look, lean in ((0, 0, (2, 10, 0), 0), (1.8, 1, (0, 8, 0), 1), (3.6, 0, (4, 12, 2), 2), (5.2, 1, (0, -20, 0), -2), (6.8, 0, (-2, -24, 0), -2), (8.4, 1, (2, 10, 0), 1), (10.2, 0, (3, 12, 0), 1), (12.0, 0, (2, 10, 0), 0))]
    c = breathing(C, 1, 12.0, [(0, (2, -40, 0), 0), (2.4, (-3, -56, 0), 0.4), (5.0, (10, -6, 0), 0.5), (7.0, (4, -44, 0), 0.1), (9.6, (0, -30, 0), 0.0)], lambda b, t: dict(R=SHADE['R']() if 2.2 < t < 4.9 else HIP['R'](b), L=LOOSE['L'](0.02, b)))
    ready = (a[0][1], b[0][1], c[0][1])
    stage.stand(*ready)
    stage.clip('idle', 12.0, still, (a, b, c), fps=10)

    # --- Loosed: the thong jerks the plate from under the claw, and the arms are forward within a frame
    TUG = THONG + Vector((-0.20, 0.10, 0.02))
    def thong(t, t0=0.34):
        if t < LOOSED: return THONG.lerp(TUG, soft(t0, LOOSED, t))
        return TUG.lerp(THONG, soft(0.62, 0.86, t))
    def shot(st, t):
        u = t - LOOSED
        gone = u > 0.002
        nod = math.exp(-u * 7) * math.sin(u * 30) if gone else 0.0
        st.turn('frame', x=-0.9 * nod)
        st.shift('frame', y=0.020 * math.exp(-u * 5) * math.sin(u * 16) if gone else 0.0)
        stock(st, AIM + 1.6 * nod)
        arms(st, 1 - soft(0.0, 0.034, u) if gone else 1.0, 1.0, 3.0 * math.exp(-u * 8) * math.sin(u * 95) if u > 0.034 else 0.0)
        claw(st, soft(-0.004, 0.02, u) - 0.5 * soft(0.1, 0.3, u))
        st.lay('line', on_stock(st, thong(t)))
        if gone: st.carry('shot', TAIL, UNDER, (0, 0, 1), (0, -1, 0))
        else: st.carry('shot', TAIL, *in_groove(st), (0, -1, 0))
    aims = sights(0, (4, 12, 2), 3)
    jerks = sights(0, (2, 8, 0), 0).but(trunk=(12, -14, 1))
    after = (waiting(A, 0, 0, 0.2, (-4, 10, 0), R=cross.fixed('R', 1), L=LOOSE['L'](0.03)), sights(0, (-6, 4, 0), -3), waiting(C, 1, 0, 0.3, (-4, -46, 0), R=LOOSE['R'](0.02), L=LOOSE['L'](0.05)))
    shies = ready[0].but(hips=(6, 8, 3), trunk=(12, 12, 6), look=(6, -16, -4), sink=0.07)
    watches = ready[2].but(hips=(4, -6, 0), trunk=(8, -8, 0), look=(0, -50, 0), sink=0.06, R=HIP['R'](), L=LOOSE['L'](0.06))
    stage.clip('attack', 0.9, shot, ([(0, ready[0]), (0.34, shies), (0.58, shies), (0.9, after[0])], [(0, ready[1]), (0.24, aims), (0.40, aims), (0.52, jerks), (0.9, after[1])], [(0, ready[2]), (0.36, watches), (0.60, watches), (0.9, after[2])]), fps=30, cyclic=False)

    # --- Drawn and loaded again. [back]: seconds that the same work begins later, after a march
    SECONDS, WIND, TAUT = 7.6, 1.75, 5.9
    def wound(t):  # share of the way: in pulls, with a breath in between
        x = min(1, max(0, (t - WIND) / (TAUT - WIND)))
        return x - 0.011 * math.sin(2 * math.pi * x * TURNS / 90)
    def slides(t): return 1 - soft(0.50, 1.25, t) if t < WIND else wound(t)
    TAKEN, LAID = 2.45, 6.55
    tub_bolt = (Vector((-1.45, 0.98, 0.78)), Vector((0.05, 0.05, -1)).normalized())
    def crook(pose): return own(pose, -0.16, 0.26, 1.02), (pose.place(K).to_3x3() @ Vector((0.55, -0.45, 0.70))).normalized()  # before his chest, the head up
    from_tub = [(2.45, TUB), (2.95, TUB), (3.55, C), (SECONDS, C)]
    def who(t):
        i = max(0, sum(1 for p in from_tub if p[0] <= t) - 1)
        (t0, p0), (t1, p1) = from_tub[i], from_tub[min(i + 1, len(from_tub) - 1)]
        u = smooth(min(1, max(0, (t - t0) / max(1e-6, t1 - t0))))
        return Pose(at=tuple(x + (y - x) * u for x, y in zip(p0, p1)))
    def bolt_at(st, t):
        def mix(p, q, u): return p[0].lerp(q[0], u), (p[1] * (1 - u) + q[1] * u).normalized()
        if t < TAKEN: return UNDER, (0, 0, 1)
        if t < 2.95: return mix(tub_bolt, crook(who(t)), soft(TAKEN + 0.05, 2.95, t))
        if t < 6.05: return crook(who(t))
        groove = in_groove(st)
        above = (groove[0] + Vector((-0.02, 0.0, 0.10)), groove[1])
        if t < 6.40: return mix(crook(who(t)), above, soft(6.05, 6.40, t))
        return mix(above, groove, soft(6.40, LAID, t))
    def serve(st, t):
        stock(st, AIM * (1 - 0.8 * soft(0.2, 0.7, t) * (1 - soft(6.6, 7.3, t))))
        arms(st, max(0.0, wound(t)), slides(t))
        claw(st, 0.5 * (1 - soft(1.25, 1.34, t)))
        st.turn('winch', x=-TURNS * 0.35 * soft(0.50, 1.25, t) * 0 + TURNS * wound(t))
        st.carry('shot', TAIL, *bolt_at(st, t), (0, -1, 0))
        ends = on_stock(st, THONG + Vector((0, -DRAW * (1 - slides(t)), 0)))
        hangs = on_stock(st, Vector((-0.115, NOCK.y + 0.12 - DRAW * (1 - slides(t)), 1.44)))  # down beside the stock as long as nobody has it
        free = soft(0.25, 0.5, t) * (1 - soft(6.45, 6.75, t))
        st.lay('line', ends.lerp(hangs, free))
    SHOVE = On('slider', (-0.03, NOCK.y + 0.105, 1.57), (0.4, 0.9, 0), (0.3, -0.3, 1), (-0.5, -0.7, -0.3))
    def winder(s, place, before, end):
        def pulling(t):
            turned = -TURNS * wound(t)
            p = (turned / 90) % 1
            dip = math.sin(math.pi * p) ** 2
            return Pose(at=place, hips=(7 + 7 * dip, 0, 0), trunk=(12 + 11 * dip, 6 * math.sin(2 * math.pi * p) * s, 0), look=(-6 - 8 * dip, 0, 0), sink=0.06 + 0.07 * dip, ahead=0.02 - 0.05 * dip, feet=((0.13, 0.16, 12), (0.14, -0.20, 22)),
                        R=lambda t: cross.winding('R', s, -TURNS * wound(t)), L=lambda t: cross.winding('L', s, -TURNS * wound(t)))
        n = 64
        work = [(WIND + (TAUT - WIND) * i / n, pulling(WIND + (TAUT - WIND) * i / n)) for i in range(n + 1)]
        grips = Pose(at=place, hips=(5, 0, 0), trunk=(10, 0, 0), look=(-4, 0, 0), sink=0.05, ahead=0.02, feet=((0.13, 0.16, 12), (0.14, -0.20, 22)))
        if s > 0: return [(0.0, before), (1.1, waiting(place, 0, 1, 0.3, (10, -14, 0), R=cross.fixed('R', 1), L=LOOSE['L']())), (WIND - 0.25, grips), *work, (TAUT + 0.7, waiting(place, 0, 1, 0.3, (10, -12, 0), R=cross.fixed('R', 1), L=LOOSE['L']())), (SECONDS, end)]
        return [(0.0, before), (0.9, grips.but(look=(0, 14, 0), R=LOOSE['R'](0.05), L=LOOSE['L'](0.08))), (WIND - 0.25, grips), *work, (TAUT + 0.45, sights(0, (8, 10, 0), 2).but(R=LOOSE['R'](0.10))), (6.80, sights(0, (4, 10, 0), 2)), (SECONDS, end)]
    R_, L_ = (-0.6, -0.5, -0.2), (0.6, -0.5, -0.2)
    stoops = Pose(at=TUB, hips=(26, 0, 0), trunk=(34, 10, 0), look=(0, 0, 0), sink=0.13, ahead=-0.10, feet=((0.14, 0.06, 16), (0.15, -0.12, 22)), R=Free((-0.10, 0.85, 0.42), R_, (0, 6, 30)), L=Free((0.26, 0.86, 0.20), L_, (0, 6, 10)))
    lays = Pose(at=C, hips=(14, 0, 0), trunk=(24, 10, 0), look=(2, 0, 0), sink=0.05, ahead=0.05, feet=((0.13, 0.14, 12), (0.14, -0.18, 24)))
    has = held((-0.5, -0.6, -0.3))
    takes = Pose(at=C, hips=(12, 0, 0), trunk=(22, 14, 0), look=(4, 0, 0), sink=0.05, ahead=0.05, feet=((0.13, 0.16, 12), (0.14, -0.18, 24)), R=SHOVE, L=Free((0.24, 1.08, 0.24), L_, (0, 6, 30)))
    brings = [(0.0, after[2]), (0.40, takes), (0.50, takes), (0.60, takes.but(hips=(14, -26, 0), trunk=(28, -18, 0), ahead=0.12)), (0.74, takes.but(hips=(12, -28, 0), trunk=(24, -20, 0), R=Free((-0.20, 1.20, 0.42), (-0.6, -0.5, -0.2), (0, 6, 20)))), (1.20, waiting(C, 1, 1, 0.5, (10, -30, 0), R=LOOSE['R'](), L=LOOSE['L']())), (1.9, Pose(at=TUB, trunk=(6, 0, 0), look=(24, 0, 0), sink=0.045, R=LOOSE['R'](0.06), L=LOOSE['L'](-0.04))), (2.40, stoops), (TAKEN, stoops.but(R=has)), (2.58, stoops.but(R=has)),
              (2.95, Pose(at=TUB, trunk=(4, 0, 0), look=(18, 0, 0), sink=0.04, R=has, L=LOOSE['L']())), (3.55, waiting(C, 1, 0, 0.4, (14, -10, 0)).but(R=has, L=LOOSE['L']())), (4.7, waiting(C, 1, 1, 0.1, (10, 16, 0)).but(R=has, L=LOOSE['L'](0.02))), (6.0, waiting(C, 1, 0, 0.3, (12, 4, 0)).but(R=has, L=LOOSE['L']())),
              (6.40, lays.but(R=has, L=Free((0.22, 1.16, 0.34), L_, (0, 6, 30)))), (LAID + 0.05, lays.but(R=has, L=Free((0.22, 1.16, 0.34), L_, (0, 6, 30)))), (6.95, waiting(C, 1, 1, 0.2, (8, -10, 0), R=LOOSE['R'](0.08), L=LOOSE['L'](0.05))), (SECONDS, ready[2])]
    works = (winder(1, A, after[0], ready[0]), winder(-1, B, after[1], ready[1]), brings)
    stage.clip('reload', SECONDS, serve, works, fps=15, cyclic=False)

    # --- On the march: two in the yoke, one at the tail of the cart. The springs are slack, the slider is drawn in
    STRIDE, LAPS = 1.50, 0.76
    way = STRIDE * K / k
    def slack(st): arms(st, 0.0, 1.0)
    def rolls(st, t):
        u = 2 * math.pi * t / LAPS
        st.turn('axle', x=math.degrees(way * t / LAPS / WHEEL))
        st.turn('frame', x=0.5 * math.sin(2 * u))
        st.shift('frame', z=0.006 * math.sin(2 * u + 0.8))
        stock(st, 0.6 * math.sin(2 * u + 0.5))
        slack(st)
        st.lay('line', on_stock(st, Vector((-0.115, NOCK.y + 0.12, 1.44))))
        hidden(st, 'shot', 'prop', 'stores')
    def draws(s, shift):
        x = s * 0.41
        def make(u): return gait(P(x, YOKE.y + 0.62, 0), u + shift, STRIDE, lean=23, back=0.14, low=0.08, hips=0.45, sway=3, look=-4, R=On('frame', (x - 0.20, YOKE.y, YOKE.z), (1, 0, 0), (0, 0.5, 1), (-0.6, -0.35, -0.3)), L=On('frame', (x + 0.20, YOKE.y, YOKE.z), (1, 0, 0), (0, 0.5, 1), (0.6, -0.35, -0.3)))
        return make
    def pushes(u): return gait(P(0.56, 1.52, 4), u + 0.25, STRIDE, lean=27, back=0.16, low=0.09, hips=0.45, sway=3, look=-4, R=On('frame', (0.37, 0.745, 1.085), (1, 0, 0), (0, -0.5, 1), (-0.5, -0.5, -0.3)), L=On('frame', (0.50, 0.745, 1.085), (1, 0, 0), (0, -0.5, 1), (0.6, -0.5, -0.3)))
    stage.clip('walk', LAPS, rolls, (cycle(LAPS, 30, draws(1, 0.0)), cycle(LAPS, 30, draws(-1, 0.5)), cycle(LAPS, 30, pushes)), fps=30)

    # Halted: a prop under the pole, everybody to his post, and then it is drawn as after a shot
    LATER = 1.55
    def halts(st, t):
        if t - LATER > 1.3: return serve(st, t - LATER)
        u = soft(0.0, 0.5, t)
        st.shift('prop', z=-1.1 * (1 - soft(0.0, 0.4, t)))
        st.shift('stores', z=-0.75 * (1 - soft(0.3, 1.2, t)))
        stock(st, AIM * 0.2 * u)
        out = soft(2.10, 2.80, t)
        arms(st, 0.0, 1 - out)
        claw(st, 0.5 * out * (1 - soft(2.80, 2.84, t)))
        st.carry('shot', TAIL, UNDER, (0, 0, 1), (0, -1, 0))
        st.lay('line', on_stock(st, Vector((-0.115, NOCK.y + 0.12 - DRAW * out, 1.44))))
    def round_(s, start, rest):
        first = start(0)
        steps = going([P(x, y)[:2] for x, y in ((s * 0.41, -1.86), (s * 1.35, -1.60), (s * 1.66, -0.4), (s * 1.40, 1.15), (s * 0.56, 1.62))], 0.45, 2.55, K, pace=0.95, last=rest[0][1].at[2] if rest else 0)
        return [(0.0, first), (0.42, first.but(hips=(4, 0, 0), trunk=(6, 0, 0), look=(0, 0, 0), sink=0.05, R=LOOSE['R'](0.10), L=LOOSE['L'](0.10))), *steps]
    later = lambda script, since: [(t + LATER, p) for t, p in script if t >= since]
    grips_b = [(WIND - 0.25, None)]
    third = [(0.0, pushes(0)), (0.35, pushes(0).but(hips=(4, 0, 0), trunk=(6, 0, 0), look=(0, 0, 0), sink=0.05, R=LOOSE['R'](0.1), L=LOOSE['L'](0.1))), *going([P(x, y)[:2] for x, y in ((0.56, 1.60), (0.30, 2.30), (-0.35, 2.60), (-1.25, 2.10), (-1.06, 1.06))], 0.45, 3.15, K, pace=0.75, last=TUB[2]), *later(brings, 1.9)]
    stage.clip('settle', SECONDS + LATER, halts, (round_(1, draws(1, 0.0), works[0][1:2]) + later(works[0], WIND - 0.26), round_(-1, draws(-1, 0.5), works[1][1:2]) + later(works[1], WIND - 0.26), third), fps=15, cyclic=False)

    # --- Struck, and broken
    def shaken(st, t):
        u = math.exp(-t * 9)
        st.turn('frame', x=-2.4 * math.sin(t * 24) * u, y=2.8 * math.sin(t * 19) * u)
        stock(st, AIM + 2.5 * math.sin(t * 21) * u, 3.0 * math.sin(t * 15) * u)
        st.carry('shot', TAIL, *in_groove(st), (0, -1, 0))
        st.lay('line', on_stock(st, THONG))
    stage.clip('hit', 0.5, shaken, tuple(flinching(r, s) for r, s in zip(ready, (1, -1, -1))), fps=30)
    def breaks(st, t):
        """The left wheel goes, the corner comes down, the stock swings off its post, the string flies"""
        u, v = soft(0.05, 0.42, t), soft(0.10, 0.40, t)
        bounce = math.exp(-max(0, t - 0.42) * 7) * abs(math.sin(max(0, t - 0.42) * 16))
        st.turn('frame', y=21 * u - 5 * bounce, x=6 * u - 2 * bounce, z=7 * u)
        st.shift('frame', z=-0.20 * u + 0.05 * bounce, x=0.10 * u)
        st.turn('axle', y=-16 * u, x=40 * v)
        st.shift('axle', z=0.10 * u)
        arms(st, 1 - soft(0.05, 0.08, t), 1.0, 9 * soft(0.1, 0.3, t))
        st.turn('stock', x=-AIM - 15 * u + 6 * bounce, z=-28 * u, y=10 * u)
        d = soft(0.08, 0.55, t) ** 1.5
        st.carry('shot', TAIL, TAIL.lerp(Vector((0.95, -0.9, 0.04)), d) + Vector((0, 0, 0.35)) * math.sin(math.pi * d), (Vector((0, -1, 0)) * (1 - d) + Vector((-0.9, -0.5, 0.02)) * d).normalized(), (0, -1, 0))
        st.lay('line', on_stock(st, Vector((-0.115, NOCK.y + 0.12, 1.44))))
    stage.clip('die', 1.2, breaks, tuple(falling(r, j) for j, r in enumerate(ready)), fps=30, cyclic=False)

    def quiet(st, t):
        slack(st)
        stock(st, 0.0)
        st.lay('line', on_stock(st, Vector((-0.115, NOCK.y + 0.12, 1.44))))
        st.carry('shot', TAIL, UNDER, (0, 0, 1), (0, -1, 0))
    stage.clip('rest', 7.0, quiet, (sitting(P(1.35, 1.20, 30), 0), sitting(P(-0.55, 1.85, -12), 1), sitting(P(-1.40, 0.10, -40), 2)), fps=10)

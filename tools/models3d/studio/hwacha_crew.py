"""
How the fire cart is served, for hwacha.py. Loaded and tipped back on its prop it waits; one gunner holds the cord to the fuses, the rows leave one after the other from the top, and two of them carry the next arrows
from the tray to the board, a few rows at a time. On the march it goes with its shafts ahead, and is turned about to shoot. Places in metres; the men are as large as life against it.
"""
import math
from mathutils import Matrix, Vector

CREW = 3
PICTURE = ((1536, 768), [(0, 0, 768), (768, 0, 384), (1152, 0, 384), (768, 384, 384)])
SKIN = 2100
TOUCH = {**{(f'row{r}', part): 'they carry the arrows between them' for r in range(7) for part in ('arms',)}, ('staff', 'arms'): 'he holds it'}


def crew(k):
    from crews import joseon
    return joseon(k)


def clips(stage):
    from hwacha import BOARD, BONES, CORD, GRIPS, HOLE, LEAN, MAN, ROWS, STAFF, TIPPED, UNDER, WHEEL
    from moves import CHEST, HIP, LOOSE, SHADE, breathing, cycle, falling, flinching, gait, going, sitting, waiting
    from stage import At, Free, On, Pose, smooth
    import bpy
    k, K = stage.k, MAN / 0.65
    def soft(a, b, t): return smooth(min(1, max(0, (t - a) / (b - a))))
    def P(x, y, turn=0): return (x * k, y * k, turn)
    def own(pose, x, ahead, up): return (pose.place(K) @ Vector((x, -ahead, up))) / k
    HEAD = -0.5 * HOLE
    OUT = Vector((0, -math.cos(math.radians(LEAN)), math.sin(math.radians(LEAN))))  # the way the arrows point, on a level cart
    ROW = [Vector(BONES[f'row{r}'][1]) for r in range(ROWS)]

    # --- What moves
    def cart(st, tip=TIPPED, about=0.0, nod=0.0, side=0.0):
        r = Matrix.Rotation(math.radians(about), 3, 'Z') @ Matrix.Rotation(math.radians(side), 3, 'Y') @ Matrix.Rotation(math.radians(-tip + nod), 3, 'X')
        st.lay('frame', BONES['frame'][1], r)
    def rows_gone(st, *rows):
        for r in rows: st.shift(f'row{r}', z=-4.0)
    def in_cart(st, at): bpy.context.view_layer.update(); return st.rig.matrix_world.inverted() @ st.place('frame', at)
    STEEP = math.radians(LEAN + TIPPED)
    AIMED = Vector((0, -math.cos(STEEP), math.sin(STEEP)))
    def tipped(v): return Vector(BONES['frame'][1]) + Matrix.Rotation(math.radians(-TIPPED), 3, 'X') @ (Vector(v) - Vector(BONES['frame'][1]))

    # --- Places: A lights and loads at the left, B loads at the right, C gives the sign, left of the board in front
    A, B, C = P(0.98, 0.72, -38), P(-0.92, 0.98, 30), P(1.55, -0.30, 14)
    FUSE = [tipped(ROW[r] + Vector((7.5 * HOLE + 0.02, 0, 0)) - OUT * 0.15) for r in range(ROWS)]
    def staff_in(pose, at=(-0.20, 1.02, 0.34), way=(0.25, 0.9, 0.35)):
        """Carried by its middle: place and direction in the axes of who has it"""
        m = pose.place(K).to_3x3().normalized()
        return own(pose, at[0], at[2], at[1]), (m @ Vector((way[0], -way[2], way[1]))).normalized()
    GRIP_AT = 0.30
    HAS = On('staff', tuple(STAFF + Vector((0, 0, GRIP_AT))), (0, 0, 1), (0.3, -1, 0), (-0.6, -0.5, -0.3))
    def staff(st, at, way): st.carry('staff', STAFF + Vector((0, 0, GRIP_AT)), at, way)
    PLANTED = (Vector((1.42, 0.98, GRIP_AT - 0.05)), Vector((0.10, 0.06, 1)).normalized())
    AROUND = Vector((-0.18, -0.52, 0.0))  # on its way there it passes before him

    # --- Waiting, loaded
    def still(st, t):
        cart(st)
        staff(st, *staff_in(Pose(at=A)))
    rests = On('frame', (-0.52, -0.02, 1.90), (0, 1, 0), (0, 0, 1), (-0.6, -0.5, -0.2))
    a = breathing(A, 1, 12.0, [(0, (4, -6, 0), 0), (2.5, (0, 30, 0), 0.4), (5.2, (-4, 6, 0), 0.5), (7.4, (6, -24, 0), 0.2), (9.6, (2, -4, 0), 0.0)], lambda b, t: dict(R=HAS, L=HIP['L'](b)))
    b = breathing(B, 0, 12.0, [(0, (2, 10, 0), 0), (1.9, (-4, -20, 0), 0.5), (4.4, (8, 14, 0), 0.3), (7.0, (0, 34, 0), 0.1), (9.9, (2, 12, 0), 0.0)], lambda b, t: dict(R=HIP['R'](b), L=LOOSE['L'](0.02, b) if 4.0 < t < 8 else CHEST['L'](b)))
    c = breathing(C, 0, 12.0, [(0, (-4, 6, 0), 0), (3.0, (-6, -10, 0), 0.4), (5.6, (4, 32, 0), 0.5), (8.2, (-2, 20, 0), 0.1), (10.2, (-5, 4, 0), 0.0)], lambda b, t: dict(R=SHADE['R']() if 2.8 < t < 5.2 else LOOSE['R'](0.02, b), L=HIP['L'](b)))
    ready = (a[0][1], b[0][1], c[0][1])
    stage.stand(*ready)
    stage.clip('idle', 12.0, still, (a, b, c), fps=10)

    # --- The sign falls, the cord goes to the fuses, and row after row is gone
    FIRST, EACH = 0.40, 0.072
    lights = ready[0].but(hips=(6, 0, 0), trunk=(12, 8, 0), look=(2, 20, 0), sink=0.06, ahead=0.06, L=Free((0.06, 1.640, 0.240), (0.75, -0.3, 0.1), (-10, 10, 62)), R=HAS)
    def torch(t):
        m0, w0 = staff_in(Pose(at=A))
        u = soft(0.06, 0.30, t) * (1 - soft(0.66, 0.9, t))
        r = min(ROWS - 1, max(0, int((t - FIRST) / EACH) + 1)) if t > FIRST else 0
        target = FUSE[r]
        hand = own(lights, -0.24, 0.52, 1.06)
        way = (target - hand).normalized()
        reach = target - way * (CORD - GRIP_AT + 0.07)
        return m0.lerp(reach.lerp(hand, 0.35), u), (w0 * (1 - u) + way * u).normalized()
    def fires(st, t):
        tremble = sum(math.exp(-(t - FIRST - EACH * r) * 16) for r in range(ROWS) if t > FIRST + EACH * r)
        cart(st, TIPPED, nod=0.35 * tremble * math.sin(t * 110))
        staff(st, *torch(t))
        for r in range(ROWS):
            u = t - FIRST - EACH * r
            if u > 0.10: st.shift(f'row{r}', z=-4.0)
            elif u > 0: st.shift(f'row{r}', *(OUT * (26.0 * u * u / 0.10 + 2.0 * u)))
    shrinks = ready[1].but(hips=(10, -12, -3), trunk=(20, -18, -8), look=(16, -24, 6), sink=0.14, ahead=-0.06, R=Free((-0.140, 1.600, 0.060), (-0.8, -0.35, 0.1), (10, 0, 50)), L=Free((0.140, 1.600, 0.060), (0.8, -0.35, 0.1), (10, 0, 50)))
    sign = ready[2].but(hips=(-2, -4, 0), trunk=(-4, -8, 0), look=(-6, 6, 0), R=Free((-0.300, 1.930, 0.120), (-0.7, -0.4, -0.1), (0, 6, 20)))
    drops = ready[2].but(hips=(5, 4, 0), trunk=(10, 10, 0), look=(-6, 2, 0), sink=0.06, R=Free((-0.220, 1.180, 0.440), (-0.6, -0.5, -0.2), (0, 6, 20)))
    after = (waiting(A, 1, 0, 0.3, (-4, 10, 0), R=HAS, L=LOOSE['L'](0.03)), waiting(B, 0, 0, 0.3, (-6, 14, 0), R=LOOSE['R'](0.03), L=LOOSE['L'](0.02)), waiting(C, 0, 0, 0.3, (-10, 4, 0), R=LOOSE['R'](0.04), L=HIP['L']()))
    stage.clip('attack', 0.9, fires, ([(0, ready[0]), (0.28, lights), (0.66, lights), (0.9, after[0])], [(0, ready[1]), (0.30, shrinks), (0.70, shrinks), (0.9, after[1])], [(0, ready[2]), (0.14, sign), (0.20, sign), (0.34, drops), (0.60, drops), (0.9, after[2])]), fps=30, cyclic=False)

    # --- Loaded again: three times to the tray and back, a few rows between the two of them
    LOADS = ((6, 5), (4, 3), (2, 1, 0))
    SECONDS, BEGIN, TRIP = 8.4, 1.15, 2.05
    HALF = 7.5 * HOLE + 0.02
    LIFT = Vector((0, 2.62, 0.26))
    def stack_at(t):
        """(middle of what they carry, its direction) during one trip; seconds since it began"""
        flat = Vector((0, -1, 0.0))
        before_, home = None, None
        if t < 0.25: return LIFT, flat
        up = Vector((0, 2.55, 1.02))
        near = Vector((0, 1.16, 1.30))
        u = soft(0.25, 0.62, t)
        if t < 0.62: return LIFT.lerp(up, u), (flat * (1 - u) + Vector((0, -1, 0.25)) * u).normalized()
        u = soft(0.62, 1.20, t)
        return up.lerp(near, u), (Vector((0, -1, 0.25)) * (1 - u) + AIMED * u).normalized()
    def load(st, i, t):
        rows = LOADS[i]
        mid = sum((ROW[r] for r in rows), Vector()) / len(rows)
        at, way = stack_at(t)
        for r in rows:
            goal = tipped(ROW[r])
            off = (ROW[r] - mid).length * (1 if r < (rows[0] + rows[-1]) / 2 else -1)
            over = Vector((0, -way.z, way.y)) * -1
            place = at + over * off
            turn = Vector((0, -1, 0)).rotation_difference(way).to_matrix() @ Matrix.Rotation(math.radians(LEAN), 3, 'X')
            w = soft(1.10, 1.36, t)
            if w > 0:
                slid = goal - AIMED * 0.55 * (1 - soft(1.30, 1.50, t))
                place, turn = place.lerp(slid, w), turn.to_quaternion().slerp(Matrix.Rotation(math.radians(-TIPPED), 3, 'X').to_quaternion(), w).to_matrix()
            st.put(f'row{r}', place, turn)
    def serve(st, t):
        cart(st, TIPPED, nod=0.4 * sum(math.exp(-((t - BEGIN - TRIP * i - 1.5) / 0.07) ** 2) for i in range(3)))
        u = soft(0.25, 0.75, t) * (1 - soft(SECONDS - 0.75, SECONDS - 0.3, t))
        m0, w0 = staff_in(Pose(at=A))
        staff(st, m0.lerp(PLANTED[0], u) + AROUND * math.sin(math.pi * u), (w0 * (1 - u) + PLANTED[1] * u).normalized())
        for i, rows in enumerate(LOADS):
            s = t - BEGIN - TRIP * i
            if s < 0.02: rows_gone(st, *rows)
            elif s < 1.5: load(st, i, s)
    def bears(s, i, back=0.0):
        """Half turned towards each other, the hand in front under the heads, the other one at the middle of the shafts. [back]: how far they have slid towards the feathers"""
        r = LOADS[i][0]
        edge = lambda at: tuple(ROW[r] + Vector((s * HALF, 0, 0)) - OUT * (at + back))
        way = tuple(OUT)
        ahead, behind = On(f'row{r}', edge(0.06), way, (-s, 0, -0.5), (0.7 * s, -0.5, -0.2)), On(f'row{r}', edge(0.50), way, (-s * 0.5, 0, -1), (-0.5 * s, -0.4, -0.6))
        return dict(L=ahead, R=behind) if s > 0 else dict(R=ahead, L=behind)
    def porter(s):
        i0 = 0 if s > 0 else 1
        x = s * 0.83
        script = [(0.0, after[i0]), (0.35, after[i0].but(look=(14, 0, 0))), (0.75, after[i0].but(R=LOOSE['R'](0.05)))]
        last = (A if s > 0 else B)
        at_tray, at_cart = P(x, 2.95, -36 * s), P(x, 1.46, -30 * s)
        for i in range(3):
            b_ = BEGIN + TRIP * i
            h = bears(s, i)
            start = (script[-1][1].at[0], script[-1][1].at[1])
            script += going([start, P(x + s * 0.08, 2.1)[:2], at_tray[:2]], script[-1][0] + 0.02, b_ - 0.06, K, pace=0.9, last=at_tray[2])[1:] if i == 0 else going([start, P(x + s * 0.05, 2.2)[:2], at_tray[:2]], script[-1][0] + 0.02, b_ - 0.06, K, pace=0.9, last=at_tray[2])[1:]
            stoop = Pose(at=at_tray, hips=(40, 0, 0), trunk=(42, -14 * s, 0), look=(-8, 0, 0), sink=0.36, ahead=-0.17, feet=((0.17, 0.08, 20), (0.17, -0.08, 20)))
            script += [(b_ + 0.06, stoop.but(**h)), (b_ + 0.24, stoop.but(**h)), (b_ + 0.60, Pose(at=at_tray, trunk=(4, -16 * s, 0), look=(4, 10 * s, 0), sink=0.04, **h))]
            script += [(t, p.but(at=(*p.at[:2], -33 * s), trunk=(5, -18 * s, 0))) for t, p in going([at_tray[:2], at_cart[:2]], b_ + 0.66, b_ + 1.16, K, pace=0.8, R=h['R'], L=h['L'], last=at_cart[2])]
            script += [(b_ + 1.30, Pose(at=at_cart, hips=(8, 0, 0), trunk=(12, -14 * s, 0), look=(0, 0, 0), sink=0.05, ahead=0.03, feet=((0.12, 0.14, 10), (0.13, -0.16, 20)), **bears(s, i, 0.12 if i else -0.05))), (b_ + 1.48, Pose(at=at_cart, hips=(16, 0, 0), trunk=(22, -12 * s, 0), look=(-6, 0, 0), sink=0.07, ahead=0.10, feet=((0.12, 0.18, 10), (0.13, -0.20, 22)), **bears(s, i, 0.46 if i else 0.25))),
                       (b_ + 1.66, Pose(at=at_cart, hips=(6, 0, 0), trunk=(10, 4 * s, 0), look=(0, 0, 0), sink=0.05, R=LOOSE['R'](0.08), L=LOOSE['L'](0.08)))]
        end = BEGIN + TRIP * 2 + 1.66
        script += [(SECONDS - 0.62, last_pose(s).but(R=LOOSE['R'](0.05))), (SECONDS - 0.25, last_pose(s)), (SECONDS, ready[i0])]
        return script
    def last_pose(s): return ready[0] if s > 0 else ready[1]
    minds = [(0.0, after[2]), (1.2, waiting(C, 0, 1, 0.5, (-6, 24, 0), R=LOOSE['R'](0.02), L=HIP['L'](1))), (3.0, waiting(C, 0, 0, 0.3, (-4, 52, 0), R=LOOSE['R'](), L=HIP['L']())), (5.0, waiting(C, 0, 1, 0.1, (-8, -6, 0), R=SHADE['R'](), L=HIP['L'](1))), (6.6, waiting(C, 0, 0, 0.3, (-6, 6, 0), R=SHADE['R'](), L=HIP['L']())), (SECONDS, ready[2])]
    stage.clip('reload', SECONDS, serve, (porter(1), porter(-1), minds), fps=15, cyclic=False)

    # --- On the march the shafts go ahead: two draw at them, the third pushes at the front beam, which is behind now
    STRIDE, LAPS = 1.45, 0.78
    way = STRIDE * K / k
    HAND = UNDER + 0.05
    LOW = 8.0                 # the shafts are held at the hip, and the board looks up a little
    def rolls(st, t):
        u = 2 * math.pi * t / LAPS
        cart(st, 0.6 * math.sin(2 * u) + LOW, 180.0, side=0.5 * math.sin(u))
        st.turn('axle', x=-math.degrees(way * t / LAPS / WHEEL))
        st.lay('staff', Vector((0, 0, -4.0)))
        st.shift('prop', z=-3.0); st.shift('stores', z=-3.0)
    def draws(s, shift):
        x = s * 0.73
        inner = On('frame', (-s * 0.3225, GRIPS - 0.16, HAND), (0, 1, 0), (0.1 * s, 0, -1), (-0.5 * s, -0.8, 0.1))     # the cart is turned about: what is at the left of it is on his right
        def swings(u): return Free((0.30 * s, 0.94, 0.03 + 0.15 * math.sin(2 * math.pi * (u + shift + (0 if s > 0 else 0.5)))), (0.4 * s, -0.5, -0.5), (4, 8, 6))
        def make(u): return gait(P(x, -1.12, 4 * s), u + shift, STRIDE, lean=16, back=0.10, low=0.06, hips=0.4, sway=4, look=-2, **(dict(R=inner, L=swings(u)) if s > 0 else dict(L=inner, R=swings(u))))
        return make
    def shoves(u): return gait(P(0.0, 1.42, 0), u + 0.3, STRIDE, lean=25, back=0.16, low=0.09, hips=0.45, sway=3, look=-4, R=On('frame', (0.20, -0.77, HAND + 0.03), (1, 0, 0), (0, 0.7, 1), (-0.6, -0.45, -0.3)), L=On('frame', (-0.20, -0.77, HAND + 0.03), (1, 0, 0), (0, 0.7, 1), (0.6, -0.45, -0.3)))
    stage.clip('walk', LAPS, rolls, (cycle(LAPS, 30, draws(1, 0.0)), cycle(LAPS, 30, draws(-1, 0.5)), cycle(LAPS, 30, shoves)), fps=30)

    # Halted: they run it round on the spot, tip it back onto the prop, and the leader goes ahead
    LASTS, TURNED = 3.9, 2.05
    def about(t): return 180.0 * (1 - soft(0.25, TURNED, t))
    def halts(st, t):
        tip = TIPPED * soft(TURNED + 0.15, TURNED + 0.75, t)
        cart(st, tip + LOW * (1 - soft(0.1, 0.9, t) * 0.5 - soft(TURNED, TURNED + 0.4, t) * 0.5), about(t), nod=1.2 * math.exp(-max(0, t - TURNED - 0.75) * 8) * math.sin(max(0, t - TURNED - 0.75) * 30))
        st.turn('axle', x=0)
        st.shift('prop', z=-0.5 * (1 - soft(TURNED - 0.3, TURNED + 0.2, t)))
        st.shift('stores', z=-0.35 * (1 - soft(1.9, 2.7, t)))
        v = soft(3.1, 3.5, t)
        st.carry('staff', STAFF + Vector((0, 0, GRIP_AT)), (Vector((1.42, 0.98, -1.2)).lerp(PLANTED[0], soft(1.8, 2.6, t)) if v <= 0 else PLANTED[0].lerp(staff_in(Pose(at=A))[0], v) + AROUND * math.sin(math.pi * v)), (PLANTED[1] * (1 - v) + staff_in(Pose(at=A))[1] * v).normalized())
    def runs(s):
        """Round with the end of his shaft"""
        i0 = 0 if s > 0 else 1
        first = draws(s, 0.0 if s > 0 else 0.5)(0)
        inner = first.R if s > 0 else first.L
        script = [(0.0, first)]
        n = 6
        for i in range(n + 1):
            t = 0.25 + (TURNED - 0.25) * i / n
            a_ = math.radians(about(t) - 180)
            x0, y0 = s * (0.73 + 0.10 * i / n), -1.14
            x, y = x0 * math.cos(a_) - y0 * math.sin(a_), x0 * math.sin(a_) + y0 * math.cos(a_)
            face = about(t) - 180 + (-90 if s > 0 else 90) * 0 + (-70 if s > 0 else -28) * math.sin(math.pi * i / n)
            hold = dict(R=inner, L=LOOSE['L'](0.1)) if s > 0 else dict(L=inner if i in (0, n) else LOOSE['L'](0.1), R=LOOSE['R'](0.1))
            script.append((t, Pose(at=P(x, y, face), hips=(4, 0, 0), trunk=(8, 0, 0), look=(-2, 0, 0), sink=0.06, feet=((0.10, 0.12, 8), (0.10, -0.16, 10)), even=True, **hold)))
        end = script[-1][1]
        hold = dict(R=inner) if s > 0 else dict(L=inner)
        stoops = end.but(at=(*end.at[:2], end.at[2]), hips=(26, 0, 0), trunk=(30, 0, 0), look=(-10, 0, 0), sink=0.24, ahead=-0.10, feet=((0.16, 0.10, 16), (0.16, -0.10, 18)), even=False)
        place = A if i0 == 0 else B
        script += [(TURNED + 0.15, end.but(even=False)), (TURNED + 0.75, stoops), (TURNED + 0.85, stoops), (TURNED + 1.15, end.but(even=False, R=LOOSE['R'](0.05), L=LOOSE['L'](0.05)))]
        script += [(3.45, ready[i0].but(R=LOOSE['R'](0.12) if s > 0 else ready[i0].R)), (3.5, ready[i0]), (LASTS, ready[i0])]
        return script
    first = shoves(0)
    lead = [(0.0, first), (0.4, first.but(hips=(4, 0, 0), trunk=(6, 0, 0), look=(0, 0, 0), sink=0.05, feet=((0.11, 0.06, 8), (0.11, -0.14, 12)), lift=(0, 0), pitch=(0, 0), R=LOOSE['R'](0.1), L=LOOSE['L'](0.1))), *going([P(x, y)[:2] for x, y in ((0.0, 1.5), (0.9, 1.95), (1.95, 1.3), (2.1, 0.2), (1.55, -0.30))], 0.5, 2.5, K, pace=0.95, last=C[2]), (3.1, ready[2].but(look=(-8, -8, 0))), (LASTS, ready[2])]
    stage.clip('settle', LASTS, halts, (runs(1), runs(-1), lead), fps=15, cyclic=False)

    # --- Struck, and broken
    def shaken(st, t):
        u = math.exp(-t * 9)
        cart(st, TIPPED, nod=2.2 * math.sin(t * 24) * u, side=2.4 * math.sin(t * 19) * u)
        staff(st, *staff_in(Pose(at=A)))
    hurt = [flinching(r, s) for r, s in zip(ready, (1, -1, 1))]
    hurt[0] = [(t, p.but(R=HAS, look=(-4, 10, 0))) for t, p in hurt[0]]
    stage.clip('hit', 0.5, shaken, tuple(hurt), fps=30)
    def breaks(st, t):
        """The right wheel goes, the cart falls on that side, and what was loaded flies and falls in all directions"""
        u, v = soft(0.05, 0.42, t), soft(0.10, 0.40, t)
        bounce = math.exp(-max(0, t - 0.42) * 7) * abs(math.sin(max(0, t - 0.42) * 16))
        st.lay('frame', Vector(BONES['frame'][1]) + Vector((-0.10 * u, 0, -0.17 * u + 0.05 * bounce)), Matrix.Rotation(math.radians(-10 * u), 3, 'Z') @ Matrix.Rotation(math.radians(-24 * u + 6 * bounce), 3, 'Y') @ Matrix.Rotation(math.radians(-TIPPED + 8 * u), 3, 'X'))
        st.turn('axle', y=18 * u)
        for r in range(ROWS):
            if r in (1, 3, 5): continue
            d = soft(0.10 + 0.03 * r, 0.62 + 0.05 * r, t)
            s = -1 if r % 4 == 0 else 1
            end = Vector((-0.9 - 0.16 * r, -0.5 + 0.35 * r, 0.05 + 0.02 * (r % 2))) if s < 0 else Vector((-0.55 - 0.2 * r, 1.3 - 0.3 * r, 0.06))
            start = tipped(ROW[r])
            if d > 0: st.put(f'row{r}', start.lerp(end, d) + Vector((0, 0, 0.5)) * math.sin(math.pi * d), Matrix.Rotation(math.radians(s * 70 * d), 3, 'Z') @ Matrix.Rotation(math.radians(-TIPPED * (1 - d) + LEAN * d), 3, 'X'))
        d = soft(0.10, 0.55, t) ** 1.5
        at, w_ = staff_in(Pose(at=A))
        staff(st, at.lerp(Vector((1.25, 0.25, 0.03)), d), (w_ * (1 - d) + Vector((0.8, -0.6, 0.02)) * d).normalized())
    stage.clip('die', 1.2, breaks, tuple(falling(r, j) for j, r in enumerate(ready)), fps=30, cyclic=False)

    def quiet(st, t):
        cart(st)
        staff(st, *PLANTED)
    stage.clip('rest', 7.0, quiet, (sitting(P(1.05, 1.45, 30), 0), sitting(P(-1.05, 1.10, -25), 1), sitting(P(1.20, 0.10, 20), 2)), fps=10)

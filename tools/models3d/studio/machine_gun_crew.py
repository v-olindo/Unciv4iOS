"""
How the MG 08 is served, for machine_gun.py: the gunner sits on the ground between the runners with both hands round the handles and the thumbs on the trigger, one kneels at the right and lets the belt run over his palm, the
third kneels behind him and sends the next box forward. On the march two carry it on its sledge like a stretcher, the front legs laid forward, and the third has the boxes.
Places in the metres of the gun until P() takes them to the stage; Free() hands in metres of a man.
"""
import math
import bpy
from mathutils import Matrix, Vector

CREW = 3
TOUCH = {}
PICTURE = ((1536, 768), [(0, 0, 768), (768, 0, 384), (1152, 0, 384), (768, 384, 384)])
SKIN, FAR_MAN = 1900, 560


def crew_of(nation, k):
    from crews import field_gunner
    return field_gunner(nation, k)


def clips(stage):
    from machine_gun import AXIS, BALL, BOX, FOOT, HANDLE, MAN, PIVOT, SHOE, SPARE, SPARE_TURN
    from moves import LOOSE, cycle, dropping, gait, going, kneeling, sitting
    from stage import Free, On, Pose, smooth
    k, K = stage.k, MAN / 0.65
    UP = Vector((0, 0, 1))
    def soft(a, b, t): return smooth(min(1, max(0, (t - a) / (b - a))))
    def P(x, y, turn=0): return (x * k, y * k, turn)

    # --- What moves
    def laid(st, aside=0.0, up=0.0, shiver=0.0): st.turn('gun', z=aside + 0.30 * shiver, x=-up + 0.35 * shiver)
    def hidden(st, *bones):
        for b in bones: st.shift(b, z=-4.0)

    # --- Hands
    def grip(side, pole=None): return On('gun', (HANDLE.x * (1 if side == 'L' else -1), HANDLE.y, HANDLE.z), (0, -0.05, 1), (0.25 * (1 if side == 'L' else -1), -1, 0), pole or ((0.75, -0.55, -0.15) if side == 'L' else (-0.75, -0.55, -0.15)))
    ball = On('crank', tuple(BALL + Vector((-0.012, 0, 0))), (1, 0, 0), (0, -0.6, 0.8), (-0.8, -0.5, 0.0))
    under = On('belt', (-0.124, 0.100, AXIS - 0.110), (0, 1, 0), (0.2, 0, -1), (0.6, -0.5, -0.5))
    guides = On('belt', (-0.130, 0.102, 0.530), (0, 1, 0), (-0.9, 0, 0.3), (-0.5, -0.5, -0.4))
    def on_box(bone, at, pole=(-0.5, -0.5, -0.3)): return On(bone, tuple(at + Vector((0, 0, 0.184))), (0, 1, 0), (0, 0, 1), pole)
    KNEE = {'R': lambda b=0: Free((-0.265, 0.480 + 0.004 * b, 0.270), (-0.6, -0.1, -0.3), (10, 20, -20)), 'L': lambda b=0: Free((0.265, 0.480 + 0.004 * b, 0.270), (0.6, -0.1, -0.3), (10, 20, 10))}

    # --- Places
    A, B, C = P(0.0, 1.06, 0), P(-0.77, 0.25, 64), P(-0.92, 1.46, 22)
    def gunner(lean=15.0, turn=0.0, look=(0, 0, 0), b=0, tilt=0.0, **how):
        """Seated, his knees over the runners"""
        return Pose(at=A, hips=(-10, 0, 0), trunk=(lean + 10 - 2 * b, turn, tilt), look=(look[0] - 6, look[1], look[2]), sink=0.795, ahead=0.0, feet=((0.395, 0.420, 24), (0.395, 0.400, 24)), **{**dict(R=grip('R'), L=grip('L')), **how})
    def kneels(at, lean=14.0, turn=0.0, look=(0, 0, 0), b=0, right=True, **how): return kneeling(at, lean, turn, look, b, right, **how)
    def feeder(lean=22.0, turn=6.0, look=(0, 0, 0), b=0, **how): return kneels(B, lean, turn, look, b, False, **{**dict(L=under, R=guides), **how})
    def third(lean=8.0, turn=0.0, look=(0, 0, 0), b=0, **how): return kneels(C, lean, turn, look, b, False, **{**dict(R=KNEE['R'](b), L=KNEE['L'](b)), **how})
    shading = dict(L=Free((0.105, 1.620 - 0.455, 0.200), (0.75, -0.30, 0.0), (-10, 10, 62)))

    # --- Waiting: the gun swings a little from side to side, as somebody looks over its sights
    def still(st, t): laid(st, 3.0 * math.sin(2 * math.pi * t / 12.0), 0.0)
    a = [(t, gunner(lean, turn, look, b)) for t, lean, turn, look, b in ((0, 15, 0, (2, 0, 0), 0), (1.7, 19, 2, (4, 2, 4), 1), (3.6, 20, 3, (4, 2, 5), 0), (5.8, 12, -4, (-8, -26, 0), 1), (7.6, 13, -3, (-6, -18, 0), 0), (9.4, 19, -2, (4, -2, 4), 1), (12.0, 15, 0, (2, 0, 0), 0))]
    b = [(t, feeder(lean, turn, look, b_)) for t, lean, turn, look, b_ in ((0, 22, 6, (-10, 20, 0), 0), (2.0, 24, 2, (6, -4, 0), 1), (3.8, 20, 8, (-12, 32, 0), 0), (6.2, 21, 9, (-14, 36, 0), 1), (8.0, 24, 2, (8, -6, 0), 0), (10.2, 22, 5, (-6, 10, 0), 1), (12.0, 22, 6, (-10, 20, 0), 0))]
    c = [(t, third(lean, turn, look, b_, **more)) for t, lean, turn, look, b_, more in ((0, 8, 0, (-2, -10, 0), 0, {}), (2.4, 9, -4, (-4, -24, 0), 1, {}), (4.2, 6, 4, (-6, 12, 0), 0, shading), (7.0, 6, -8, (-6, -20, 0), 1, shading), (8.8, 10, 2, (4, 6, 0), 0, {}), (10.6, 9, 0, (0, -4, 0), 1, {}), (12.0, 8, 0, (-2, -10, 0), 0, {}))]
    ready = (a[0][1], b[0][1], c[0][1])
    stage.stand(*ready)
    stage.clip('idle', 12.0, still, (a, b, c), fps=10)

    # --- A burst: muzzle, crank and belt beat eight times a second, the first round leaves at five ninths of the clip
    LONG, FIRST, LAST, BEAT = 1.70, 0.944, 1.58, 0.118
    def fires(st, t):
        u = 1.0 if FIRST <= t <= LAST else 0.0
        beat = (t - FIRST) / BEAT % 1 if u else 0.0
        kick = max(0.0, 1 - beat * 2.4) * u
        laid(st, 1.6 * (soft(FIRST, LAST, t) - 0.5) * soft(0.2, 0.8, t) * 2 * (1 - soft(LAST, LONG, t)), 0.0, kick * (1 if int((t - FIRST) / BEAT) % 2 else -1))
        st.shift('muzzle', y=0.024 * kick)
        st.turn('crank', x=-78 * kick)
        st.shift('belt', z=0.010 * (1 - beat) * u)
        st.shift('frame', y=0.004 * kick)
    aims = gunner(21, 1, (4, 2, 5))
    block = Free((0.250, 0.905, 0.420), (0.6, -0.5, -0.4), (0, 0, 30))
    pushes = On('gun', (-0.075, 0.110, AXIS + 0.005), (0, 1, 0), (0.3, 0, 1), (-0.5, -0.5, -0.3))
    shakes = [(t, gunner(21 + 1.2 * (i % 2), 1, (4 + 1.5 * (i % 2), 2, 5))) for i, t in enumerate(FIRST + BEAT / 2 * j for j in range(12))]
    feeds = feeder(27, 0, (10, -6, 0))
    spots = third(4, -6, (-4, -14, 0), **shading)
    after = (gunner(19, 1, (0, 2, 2)), feeder(25, 2, (2, 0, 0)), third(5, -4, (-4, -8, 0)))
    stage.clip('attack', LONG, fires, ([(0, ready[0]), (0.55, aims), *shakes, (LONG, after[0])], [(0, ready[1]), (0.5, feeds), (LAST, feeds), (LONG, after[1])], [(0, ready[2]), (0.55, spots), (1.5, spots), (LONG, after[2])]), fps=30, cyclic=False)

    # --- The next belt: the feeder swings the empty box back beside him, the third sends a full one forward and takes the empty one; the tag goes through the block, twice the crank
    SECONDS = 6.4
    ASIDE, HALF = Vector((-1.20, 0.72, 0)), Vector((-0.52, 0.90, 0))
    def hop(a, b, u, high): return a.lerp(b, u) + UP * high * math.sin(math.pi * u)
    def changes(st, t):
        laid(st, 0.0, 0.0)
        st.turn('crank', x=-80 * (math.sin(math.pi * min(1, max(0, (t - 4.55) / 0.42))) + math.sin(math.pi * min(1, max(0, (t - 5.05) / 0.42)))))
        st.shift('belt', z=-3.0 if 0.50 < t < 3.45 else 0.0)
        u, v = soft(0.62, 1.20, t), soft(2.75, 3.55, t)
        at, turn = hop(BOX, ASIDE, u, 0.16), 70 * u
        if t > 2.0: at, turn = hop(ASIDE, SPARE, v, 0.14), 70 * (1 - v) + SPARE_TURN * v
        st.lay('box', at, Matrix.Rotation(math.radians(turn), 3, 'Z'))
        u, v = soft(1.05, 1.70, t), soft(1.80, 2.35, t)
        at, turn = (hop(SPARE, HALF, u, 0.08), SPARE_TURN * (1 - u) + 20 * u) if t < 1.75 else (hop(HALF, BOX, v, 0.06), 20 * (1 - v))
        st.lay('spare', at, Matrix.Rotation(math.radians(turn - SPARE_TURN), 3, 'Z'))
    on_empty = on_box('box', BOX + Vector((0, 0.02, 0)), (-0.6, -0.5, -0.2))
    on_full = on_box('spare', SPARE, (0.6, -0.5, -0.2))
    low_feeder = lambda lean, turn, look=(0, 0, 0), **how: feeder(lean, turn, look, hips=(20, 0, 0), **how)
    serve = [(0.0, after[1]), (0.48, low_feeder(38, 0, (10, -6, 0), L=KNEE['L'](), R=on_empty)), (0.66, low_feeder(38, 0, (10, -10, 0), L=KNEE['L'](), R=on_empty)), (0.84, low_feeder(30, -14, (10, -20, 0), L=KNEE['L'](), R=on_empty)), (1.05, low_feeder(20, -36, (10, -30, 0), L=KNEE['L'](), R=LOOSE['R'](-0.1))), (1.42, low_feeder(28, -30, (14, -24, 0), L=KNEE['L'](), R=KNEE['R']())), (1.78, low_feeder(30, 34, (14, 24, 0), R=KNEE['R'](), L=on_full)),
             (2.35, low_feeder(38, 4, (10, 4, 0), R=KNEE['R'](), L=on_full)), (2.55, low_feeder(38, 4, (10, 4, 0), R=KNEE['R'](), L=on_full)), (3.30, feeder(28, 2, (2, 0, 0), L=block, R=KNEE['R']())), (3.75, feeder(30, 4, (4, 4, 0), R=pushes)), (4.60, feeder(30, 4, (4, 4, 0), R=pushes)), (5.3, feeder(25, 4, (0, 6, 0))), (SECONDS, ready[1])]
    low_third = lambda lean, turn, look=(0, 0, 0), **how: third(lean, turn, look, hips=(20, 0, 0), **how)
    full, empty = on_box('spare', SPARE, (0.5, -0.5, -0.3)), on_box('box', BOX, (-0.5, -0.5, -0.3))
    sends = [(0.0, after[2]), (0.80, low_third(36, 8, (12, 4, 0), L=full)), (1.05, low_third(36, 8, (12, 4, 0), L=full)), (1.68, low_third(44, 22, (-4, 0, 0), L=full)), (1.95, low_third(30, 10, (0, 0, 0))), (2.60, low_third(40, 10, (6, -6, 0), R=empty)), (2.78, low_third(40, 10, (6, -6, 0), R=empty)), (3.55, low_third(38, 12, (10, 4, 0), R=empty)), (3.75, low_third(36, 10, (8, 4, 0))), (4.5, third(10, 0, (-2, 0, 0))), (SECONDS, ready[2])]
    pulls = gunner(29, 8, (-4, -8, 0), R=ball)
    lays = [(0.0, after[0]), (0.8, gunner(8, -14, (4, -34, 0))), (2.0, gunner(6, 8, (-8, 24, 0), R=KNEE['R']())), (3.3, gunner(10, -8, (6, -22, 0), R=KNEE['R']())), (4.35, pulls), (5.55, pulls), (5.95, gunner(17, 0, (4, 0, 2))), (SECONDS, ready[0])]
    stage.clip('reload', SECONDS, changes, (lays, serve, sends), fps=15, cyclic=False)

    # --- On the march: the front legs laid forward, two hold its four ends, the gun points ahead over the first one's back
    STRIDE, LAPS = 1.34, 0.80
    TILT, FOLD, HIGH = 15.5, -47.0, 0.755 * K / k
    way = STRIDE * K / k
    tilt = Matrix.Rotation(math.radians(TILT), 3, 'X')
    pivot = Vector((0, 0, 0.40))
    def ends():
        """Where the four handles are while it hangs between them: the leg's end and the shoe"""
        leg = PIVOT + Matrix.Rotation(math.radians(FOLD), 3, 'X') @ (Vector((FOOT.x, FOOT.y, 0.03)) - PIVOT)
        return [pivot + tilt @ (Vector(v) - pivot) for v in (leg, Vector((SHOE.x, SHOE.y, 0.03)))]
    front, rear = ends()
    LIFT = HIGH - (front.z + rear.z) / 2
    def carried(st, t, h=1.0):
        u = 2 * math.pi * t / LAPS
        st.turn('frame', x=TILT * h + 0.5 * math.sin(2 * u) * h)
        st.shift('frame', z=(LIFT + 0.012 * math.cos(2 * u + 0.6)) * h)
        st.turn('legs', x=FOLD * h)
        st.turn('gun', x=-(TILT + 3) * h)
    HOLDS = {(name, side): On(bone, (at.x * (1 if side == 'L' else -1), at.y, at.z), sh, (0.35 * (1 if side == 'L' else -1), 0, -1), (0.35 * (1 if side == 'L' else -1), -0.75, -0.2))
             for name, bone, at, sh in (('front', 'legs', Vector((FOOT.x * 0.985, FOOT.y + 0.060, 0.065)), (0.1, 0.68, -0.72)), ('rear', 'frame', Vector((SHOE.x, SHOE.y - 0.045, 0.040)), (0.15, 0.95, -0.2))) for side in 'RL'}
    def first(u): return gait((0, (front.y + 0.02) * k, 0), u, STRIDE, lean=7, back=0.02, low=0.05, hips=0.5, sway=2, look=0, wide=0.10, R=HOLDS['front', 'R'], L=HOLDS['front', 'L'])
    def second(u): return gait((0, (rear.y + 0.10) * k, 0), u + 0.5, STRIDE, lean=9, back=0.04, low=0.06, hips=0.5, sway=2, look=2, wide=0.10, R=HOLDS['rear', 'R'], L=HOLDS['rear', 'L'])
    BESIDE = (-1.00 * k, 0.10 * k, 0)
    def porter(u):
        a_ = 2 * math.pi * u
        return gait(BESIDE, u + 0.25, STRIDE, lean=8, back=0.02, low=0.05, hips=0.4, sway=5, look=-2, R=On('box', tuple(BOX + Vector((0, 0, 0.184))), (0, 1, 0), (0, 0, 1), (-0.35, -0.2, -0.6)), L=On('spare', tuple(SPARE + Vector((0, 0, 0.184))), (-math.sin(math.radians(SPARE_TURN)), math.cos(math.radians(SPARE_TURN)), 0), (0, 0, 1), (0.35, -0.2, -0.6)))
    def hung(u, s):
        """A box in the hand at his side, swinging a little"""
        a_ = 2 * math.pi * u
        at = Vector((BESIDE[0] + s * 0.300 * K, BESIDE[1] - (0.02 + 0.05 * s * math.cos(a_)) * K, (0.545 + 0.010 * math.cos(2 * a_)) * K)) / k
        return at, 4 * s * math.cos(a_)
    def marches(st, t):
        carried(st, t)
        hidden(st, 'can', 'belt', 'heap')
        for bone, s, own_ in (('box', -1, 0), ('spare', 1, SPARE_TURN)):
            at, nod = hung(t / LAPS, s)
            st.lay(bone, at, Matrix.Rotation(math.radians(nod), 3, 'X') @ Matrix.Rotation(math.radians(-own_), 3, 'Z'))
    stage.clip('walk', LAPS, marches, (cycle(LAPS, 30, second), cycle(LAPS, 30, first), cycle(LAPS, 30, porter)), fps=30)

    # Halted: down, the front legs swing out, one sits, one goes round to the belt, boxes to their places
    LASTS = 3.8
    c0 = porter(0)
    to_c = going([BESIDE[:2], (-1.10 * k, 0.80 * k), C[:2]], 0.25, 1.35, K, last=C[2])
    def along_(script, t):
        i = max(0, min(len(script) - 2, sum(1 for s, _ in script if s <= t) - 1))
        (t0, p0), (t1, p1) = script[i], script[i + 1]
        u = min(1, max(0, (t - t0) / max(1e-6, t1 - t0)))
        return p0, p1, (u if p0.even and p1.even else smooth(u))
    def halts(st, t):
        u = soft(0.0, 0.75, t)
        carried(st, 0.0, 1 - u)
        st.turn('legs', x=FOLD * (1 - soft(0.30, 0.90, t)))
        st.shift('can', z=-0.95 * (1 - soft(1.3, 1.9, t)))
        st.shift('heap', z=-0.05 * (1 - soft(1.0, 1.9, t)))
        st.shift('belt', z=-3.0 if t < 3.15 else 0.0)
        p, q, v = along_([(0.0, c0), *to_c], min(t, 1.35))
        here = p.place(K).translation.lerp(q.place(K).translation, v) / k
        way_ = math.radians(p.at[2] + ((q.at[2] - p.at[2] + 180) % 360 - 180) * v)
        def beside(s):
            """The box at that side of him, as he walks and turns"""
            v_ = hung(0, s)[0] - c0.place(K).translation / k
            return Matrix.Rotation(way_, 3, 'Z') @ v_ + here
        def turned(a): return Matrix.Rotation(math.radians(a), 3, 'Z')
        # The one in his right hand goes down first and is sent forward to the belt, then the other
        at, down, on_, last = beside(-1), soft(1.30, 1.66, t), soft(1.72, 2.05, t), soft(2.50, 3.00, t)
        st.lay('box', hop(hop(at.lerp(SPARE, down), HALF, on_, 0.05), BOX, last, 0.06), turned(math.degrees(way_) * (1 - down) + SPARE_TURN * down * (1 - last)))
        at, down = beside(1), soft(2.15, 2.55, t)
        st.lay('spare', at.lerp(Vector((-0.60, 1.30, 0.20)), soft(1.3, 1.7, t)).lerp(SPARE, down), turned(math.degrees(way_) * (1 - down) + SPARE_TURN * (down - 1)))
    on_first = on_box('box', BOX, (0.6, -0.5, -0.2))
    squat = lambda p, **how: p.but(**{**dict(hips=(16, 0, 0), trunk=(12, 0, 0), look=(-6, 0, 0), sink=0.44, ahead=-0.16, feet=((0.22, 0.10, 20), (0.22, -0.02, 20)), lift=(0, 0), pitch=(0, 0), even=False), **how})
    low = {s: Free((0.330 * (1 if s == 'L' else -1), 0.520, 0.060), (0.5 * (1 if s == 'L' else -1), -0.1, -0.5), (0, 8, 10)) for s in 'RL'}
    second_ = [(0.0, first(0)), (0.34, squat(first(0), sink=0.14, hips=(8, 0, 0), ahead=-0.06)), (0.58, squat(first(0), sink=0.20, R=LOOSE['R'](0.05), L=LOOSE['L'](0.05))), *going([(0, (front.y + 0.02) * k), (-0.56 * k, -1.06 * k), (-1.02 * k, -0.45 * k), B[:2]], 0.95, 2.05, K, last=B[2]), (2.44, low_feeder(30, 34, (14, 24, 0), R=KNEE['R'](), L=on_first)), (3.02, low_feeder(38, 4, (10, 4, 0), R=KNEE['R'](), L=on_first)), (3.16, feeder(32, 4, (8, 0, 0), R=KNEE['R'](), L=KNEE['L']())), (3.42, feeder(28, 2, (6, -2, 0), R=KNEE['R']())), (LASTS, ready[1])]
    first_ = [(0.0, second(0)), (0.40, squat(second(0))), (0.58, squat(second(0), **low)), (1.25, Pose(at=(A[0], A[1] + 0.10, 0), hips=(-10, 0, 0), trunk=(26, 0, 0), look=(0, 0, 0), sink=0.62, ahead=-0.16, feet=((0.30, 0.20, 22), (0.30, 0.14, 22)), **low)),
              (1.95, gunner(12, 0, (4, 0, 0), R=KNEE['R'](), L=KNEE['L']())), (2.6, gunner(17, 0, (4, 0, 3))), (LASTS, ready[0])]
    third_ = [(0.0, c0), *((t, p.but(R=c0.R, L=c0.L)) for t, p in to_c), (1.68, low_third(36, -6, (12, 4, 0), R=c0.R, L=c0.L)), (2.08, low_third(44, 2, (4, 4, 0), R=c0.R, L=c0.L)), (2.20, low_third(38, 4, (8, 4, 0), R=KNEE['R'](), L=c0.L)), (2.56, low_third(36, 8, (12, 4, 0), L=c0.L)), (2.9, third(14, 4, (0, 6, 0))), (LASTS, ready[2])]
    stage.clip('settle', LASTS, halts, (first_, second_, third_), fps=15, cyclic=False)

    # --- Struck, and broken
    def shaken(st, t):
        u = math.exp(-t * 9)
        laid(st, 5 * math.sin(t * 21) * u)
        st.turn('frame', x=-2.2 * math.sin(t * 24) * u, y=3.0 * math.sin(t * 19) * u)
    def duck(p, away): return [(0.0, p), (0.12, p.but(trunk=(p.trunk[0] + 16 * (away != 1), p.trunk[1] - 10 * away, 8 * away), look=(20, 16 * away, 0))), (0.24, p.but(trunk=(p.trunk[0] + 16 * (away != 1), p.trunk[1] - 10 * away, 8 * away), look=(20, 16 * away, 0))), (0.5, p)]
    stage.clip('hit', 0.5, shaken, (duck(ready[0], 1), duck(ready[1], -1), duck(ready[2], 0.9)), fps=30)
    def breaks(st, t):
        """Thrown over on its left side; one front leg gives way, the barrel digs itself into the earth, box and belt fly"""
        u = soft(0.03, 0.42, t)
        bounce = math.exp(-max(0, t - 0.42) * 8) * abs(math.sin(max(0, t - 0.42) * 17))
        st.turn('frame', y=68 * u - 7 * bounce, z=-16 * u, x=6 * u)
        st.shift('frame', x=0.26 * u, y=0.10 * u, z=-0.115 * u + 0.30 * math.sin(math.pi * min(1, t / 0.45)) * (t < 0.45) * 0.5 + 0.03 * bounce)
        st.turn('legs', x=34 * soft(0.1, 0.5, t))
        st.turn('gun', x=14 * soft(0.1, 0.5, t), z=-18 * soft(0.1, 0.5, t))
        st.turn('crank', x=-70 * u)
        d = soft(0.04, 0.60, t)
        st.lay('box', BOX.lerp(Vector((-0.78, -0.42, 0.045)), d) + UP * 0.50 * math.sin(math.pi * d), Matrix.Rotation(math.radians(70 * d), 3, 'Z') @ Matrix.Rotation(math.radians(-90 * d), 3, 'Y'))
        st.turn('belt', y=-86 * d)
        st.shift('belt', z=-0.690 * d + 0.25 * math.sin(math.pi * d), x=-0.10 * d, y=-0.12 * d)
        st.turn('can', x=84 * d, z=30 * d)
        st.shift('can', z=0.055 * d + 0.20 * math.sin(math.pi * d), y=-0.10 * d)
    stage.clip('die', 1.2, breaks, (dropping(ready[0], 0), dropping(ready[1], 1), dropping(ready[2], 2)), fps=30, cyclic=False)

    def quiet(st, t): laid(st, 0, -2)
    stage.clip('rest', 7.0, quiet, (sitting(P(-0.10, 1.62, 8), 0), sitting(P(-0.95, 0.62, 40), 1), sitting(P(-0.95, 1.55, -10), 2)), fps=10)

"""
What is done on and behind the Assyrian tower, for siege_tower.py: two archers stand waist-deep in the higher tower and draw to the ear, as on the relief; the third pushes at the bar behind. The beam is drawn back along
its line by those inside, whom nobody sees, thrust up between the bricks, and levers them out.
"""
import math
import bpy
from mathutils import Matrix, Quaternion, Vector

CREW = 3
TOUCH = {}
PICTURE = ((1536, 768), [(0, 0, 768), (768, 0, 384), (1152, 0, 384), (768, 384, 384)])
SKIN, FAR_MAN = 1900, 500
RIDE = {0: ('frame', (0, 0, 0)), 1: ('frame', (0, 0, 0))}


def crew(k):
    from crews import assyrian
    return assyrian(k)


def clips(stage):
    from moves import CHEST, HIP, LOOSE, SHADE, cycle, falling, flinching, gait, sitting, waiting
    from siege_tower import AXLES, BAR, BONES, FLOOR, LIMB, M, MAN, NOCK, PARAPET, SHED, TOWER, WAY, WHEEL
    from stage import Free, On, Pose, smooth, where
    k, K = stage.k, MAN / 0.65
    UP = Vector((0, 0, 1))
    HIGH = FLOOR * k
    def soft(a, b, t): return smooth(min(1, max(0, (t - a) / (b - a))))
    def P(x, y, turn=0): return (x * k, y * k, turn)

    # --- Places: shoulder behind shoulder on the tower, one behind the bar
    SPOT = (P(0.36, 0.22, -58), P(-0.34, 0.55, -58))
    C = P(0.52, BAR.y + 0.62, 0)

    # --- A bow, in the metres of the engine: (grip, upper limb, where it shoots, how far it is drawn 0..1). Given in metres of the man who has it, seen from his feet, along the engine
    def state(j, side, up, ahead, tilt, swing, dip, pull):
        """[side]: to the left of where he stands, [tilt]: of the upper limb to his right, [swing]: to the left, [dip]: below the level"""
        x, y, _ = SPOT[j]
        at = Vector((x / k + side * M, y / k - ahead * M, FLOOR + up * M))
        turn = Matrix.Rotation(math.radians(swing), 3, 'Z') @ Matrix.Rotation(math.radians(dip), 3, 'X') @ Matrix.Rotation(math.radians(-tilt), 3, 'Y')
        return at, turn.to_quaternion(), pull
    LOW = lambda j, up=0.0, swing=0.0: state(j, 0.10, 1.10 + up, 0.40, 46, 14 + swing, 8, 0.0)
    AIM = lambda j, pull, dip=4.0: state(j, 0.07, 1.475, 0.60, 8, 0, dip, pull)
    DRAW = 0.50 * M                                # from the string at rest to the ear
    def bows(st, j, a, b=None, u=0.0, flies=0.0, frame=None):
        at, turn, pull = a
        if b is not None: at, turn, pull = at.lerp(b[0], u), turn.slerp(b[1], u), pull + (b[2] - pull) * u
        r = turn.to_matrix()
        if frame is not None: at, r = frame @ at, frame.to_3x3() @ r
        o = Vector(BONES[f'bow{j}'][1])
        st.lay(f'bow{j}', at, r)
        st.lay(f'draw{j}', at + r @ Vector((0, DRAW * pull, 0)), r)
        if flies <= 0: st.lay(f'arrow{j}', at + r @ Vector((0, DRAW * pull, 0)), r)
        elif flies < 1: st.lay(f'arrow{j}', at - r @ Vector((0, 16.0 * flies, 0)) - UP * 1.2 * flies * flies, r)
        else: st.lay(f'arrow{j}', o + Vector((0, 0, -3)), r)
    def _own(st, bone):
        """How the bone has moved, in the metres of the engine"""
        rest = st.rig.data.bones[bone].matrix_local
        return st.p[bone].matrix @ rest.inverted()
    def holds(j):
        o = Vector(BONES[f'bow{j}'][1])
        return dict(L=On(f'bow{j}', tuple(o), (0, 0, 1), (0, -1, 0), (0.5, -0.55, -0.2), firm=True), R=On(f'draw{j}', tuple(o + Vector((0, NOCK + 0.012 * M, 0))), (0, 0, 1), (0, -1, 0.0), (-0.6, 0.25, -0.5)))
    def archer(j, lean=3.0, turn=0.0, look=(0, 50, 0), b=0, tilt=0.0, **how):
        return Pose(at=SPOT[j], up=HIGH, hips=(0, 0, 0), trunk=(lean - 1.5 * b, turn, tilt), look=look, sink=0.030, feet=((0.13, -0.06, 20), (0.13, 0.08, 10)), **{**holds(j), **how})

    # --- Waiting: arrows on the strings, the bows low; the beam lies still
    def lazy(j, t): return LOW(j, 0.012 * math.sin(2 * math.pi * t / 4 + j), 5 * math.sin(2 * math.pi * t / 12 + 2 * j))
    def still(st, t):
        for j in (0, 1): bows(st, j, lazy(j, t))
    a = [(t, archer(0, lean, turn, look, b)) for t, lean, turn, look, b in ((0, 4, 8, (8, 44, 0), 0), (2.0, 4, 8, (4, 60, 0), 1), (4.0, 3, 10, (2, 70, 0), 0), (6.4, 5, 6, (14, 40, 0), 1), (8.6, 4, 8, (6, 30, 0), 0), (10.4, 4, 8, (6, 50, 0), 1), (12.0, 4, 8, (8, 44, 0), 0))]
    b = [(t, archer(1, lean, turn, look, b_)) for t, lean, turn, look, b_ in ((0, 4, 8, (6, 56, 0), 1), (1.6, 4, 6, (10, 36, 0), 0), (3.8, 4, 10, (2, 64, 0), 1), (6.0, 3, 8, (4, 46, 0), 0), (8.0, 5, 8, (12, 58, 0), 1), (10.0, 4, 8, (4, 70, 0), 0), (12.0, 4, 8, (6, 56, 0), 1))]
    bar = lambda x, pole: On('frame', (x, BAR.y, BAR.z), (1, 0, 0), (0, -0.5, 1), pole)
    grip = dict(R=bar(0.52 - 0.24, (-0.6, -0.5, -0.3)), L=bar(0.52 + 0.24, (0.6, -0.5, -0.3)))
    def rests(b_=0, sway=0.0, look=(0, 0, 0), **how): return Pose(at=C, hips=(10, 4, 2), trunk=(16 - 2 * b_, -3 + 6 * sway, -2), look=(look[0] - 14, look[1], look[2]), sink=0.06, feet=((0.13, -0.20, 14), (0.12, 0.10, 10)), **{**grip, **how})
    c = [(t, rests(b_, sway, look, **how)) for t, b_, sway, look, how in ((0, 0, 0, (0, 6, 0), {}), (2.2, 1, 0.2, (-6, 26, 0), {}), (4.0, 0, 0.3, (-10, 10, 0), {}), (6.0, 1, 0.4, (4, -20, 0), dict(L=HIP['L']())), (8.4, 0, 0.3, (0, -6, 0), dict(L=HIP['L'](1))), (10.0, 1, 0, (4, 4, 0), {}), (12.0, 0, 0, (0, 6, 0), {}))]
    ready = (a[0][1], b[0][1], c[0][1])
    stage.stand(*ready)
    stage.clip('idle', 12.0, still, (a, b, c), fps=10)

    # --- The blow: back along its line, up between the bricks at 1.40, and twice up and down to lever them out; one arrow before it, one after
    SECONDS, HIT, BACK = 3.0, 1.40, 0.95
    SHOTS = (0.95, 2.05)
    def beam_at(t):
        if t < 1.10: return -BACK * soft(0.05, 0.95, t)
        if t < HIT: return -BACK + (BACK + 0.16) * ((t - 1.10) / (HIT - 1.10)) ** 1.8
        return 0.16 * (1 - soft(2.3, 2.9, t)) - 0.05 * math.exp(-(t - HIT) * 9)
    def tower(st, t):
        u = t - HIT
        d = beam_at(t)
        st.shift('ram', *(WAY * d))
        lever = soft(0.15, 0.30, u) * (1 - soft(0.9, 1.3, u))
        st.turn('ram', x=-4.5 * math.sin(2 * math.pi * 1.6 * u) * lever if u > 0 else 0.0)
        shake = math.exp(-u * 6) if u > 0 else 0.0
        st.turn('frame', x=-0.9 * shake * math.sin(u * 27) - 0.25 * soft(0.1, 0.9, t) * (t < HIT))
        st.shift('frame', y=0.045 * shake * math.sin(u * 20 + 0.6))
        st.turn('turret', x=-1.0 * shake * math.sin(u * 24))
    def shoots(j, t):
        """(one state, the other, how far between them, how far the arrow has flown)"""
        s = SHOTS[j]
        if t < s - 0.62: return lazy(j, 0), AIM(j, 0.05), soft(s - 0.95, s - 0.62, t), 0.0
        if t < s: return AIM(j, 0.05), AIM(j, 1.0), soft(s - 0.60, s - 0.12, t), 0.0
        if t < s + 0.45: return AIM(j, 1.0), AIM(j, 0.0), min(1.0, (t - s) / 0.035), max(1e-3, (t - s) / 0.30)
        return AIM(j, 0.0), LOW(j), soft(s + 0.45, s + 0.90, t), 1.0
    def strikes(st, t):
        tower(st, t)
        bpy.context.view_layer.update()
        for j in (0, 1):
            one, two, u, flies = shoots(j, t)
            bows(st, j, one, two, u, flies)
    def fights(j, rest):
        s = SHOTS[j]
        drawn = archer(j, 2, 10, (2, 50, 4), tilt=0)
        keys = [(0.0, rest), (max(0.06, s - 0.90), archer(j, 4, 8, (2, 50, 0))), (s - 0.60, archer(j, 3, 2, (2, 52, 2))), (s - 0.10, drawn), (s + 0.01, drawn), (s + 0.06, archer(j, 1, 16, (2, 46, 2), R=Free((-0.230, 1.500, -0.030), (-0.7, 0.2, -0.3), (10, 0, 30)))), (s + 0.42, archer(j, 2, 14, (0, 48, 2), R=Free((-0.240, 1.460, -0.020), (-0.7, 0.1, -0.4), (10, 0, 30))))]
        quiver = archer(j, 4, 12, (6, 44, 0), R=Free((-0.060, 1.000, 0.260), (-0.6, -0.3, -0.5), (0, 6, 20)))
        return keys + [(min(SECONDS - 0.02, s + 0.85), quiver), (SECONDS, quiver)]
    shoves = lambda lean, d, feet, look: Pose(at=C, hips=(lean * 0.45, 0, 0), trunk=(lean * 0.55, 0, 0), look=(look, 0, 0), sink=0.09, ahead=-0.02, feet=feet, **grip)
    leans = [(0.0, ready[2]), (0.7, shoves(26, 0, ((0.14, -0.34, 14), (0.13, -0.04, 10)), -14)), (1.30, shoves(34, 0, ((0.14, -0.42, 14), (0.13, -0.12, 10)), -20)), (1.46, shoves(22, 0, ((0.14, -0.42, 14), (0.13, -0.12, 10)), -6)), (2.2, shoves(28, 0, ((0.14, -0.34, 14), (0.13, -0.06, 10)), -18)), (SECONDS, ready[2])]
    stage.clip('attack', SECONDS, strikes, (fights(0, ready[0]), fights(1, ready[1]), leans), fps=30, cyclic=False)

    # --- On the march
    STRIDE, LAPS = 1.20, 0.90
    way = STRIDE * K / k
    def rolls(st, t):
        u = 2 * math.pi * t / LAPS
        st.turn('frame', x=0.5 * math.sin(u), y=0.5 * math.sin(u + 1.3))
        st.shift('frame', z=0.018 * math.sin(2 * u))
        st.turn('turret', x=0.5 * math.sin(u - 0.5), y=0.5 * math.sin(u + 0.8))
        for n in 'BMF': st.turn(f'axle{n}', x=math.degrees(way * t / LAPS / WHEEL))
        bpy.context.view_layer.update()
        for j in (0, 1): bows(st, j, LOW(j, 0.0, 3 * math.sin(u + j)), frame=_own(st, 'frame'))
    def pushes(u): return gait(C, u, STRIDE, lean=33, back=0.21, low=0.13, hips=0.45, sway=3, look=-6, **grip)
    def sways(j): return lambda u: archer(j, 4 + 1.5 * math.sin(2 * math.pi * u), 8 + 2 * math.sin(2 * math.pi * u + 1), (6, 50, 0))
    stage.clip('walk', LAPS, rolls, (cycle(LAPS, 30, sways(0)), cycle(LAPS, 30, sways(1)), cycle(LAPS, 30, pushes)), fps=30)
    LASTS = 1.5
    def halts(st, t):
        u = math.exp(-t * 4) * math.sin(t * 11)
        st.turn('frame', x=1.0 * u)
        st.turn('turret', x=1.2 * u)
        bpy.context.view_layer.update()
        for j in (0, 1): bows(st, j, LOW(j, 0.0, 3 * math.sin(j)), lazy(j, 0), soft(0, LASTS, t), frame=_own(st, 'frame'))
    stage.clip('settle', LASTS, halts, ([(0, sways(0)(0)), (LASTS, ready[0])], [(0, sways(1)(0)), (LASTS, ready[1])], [(0, pushes(0)), (0.5, pushes(0).but(lift=(0, 0), pitch=(0, 0), even=False)), (LASTS, ready[2])]), fps=15, cyclic=False)

    # --- Struck, and broken
    def shaken(st, t):
        u = math.exp(-t * 9)
        st.turn('frame', x=-0.9 * math.sin(t * 24) * u, y=1.0 * math.sin(t * 19) * u)
        st.turn('turret', y=1.6 * math.sin(t * 21) * u)
        bpy.context.view_layer.update()
        for j in (0, 1): bows(st, j, lazy(j, 0), LOW(j, -0.25), soft(0, 0.12, t) * (1 - soft(0.24, 0.5, t)), frame=_own(st, 'frame'))
    def duck(p): return [(0.0, p), (0.12, p.but(sink=0.28, trunk=(22, 8, 0), look=(20, 30, 0))), (0.24, p.but(sink=0.28, trunk=(22, 8, 0), look=(20, 30, 0))), (0.5, p)]
    stage.clip('hit', 0.5, shaken, (duck(ready[0]), duck(ready[1]), flinching(ready[2], 1)), fps=30)
    def breaks(st, t):
        """The wheels on its left give way, the archers' tower breaks over to that side, the beam drops"""
        u, v = soft(0.02, 0.38, t), (min(1.0, max(0.0, t - 0.10) / 0.80)) ** 2.2
        bounce = math.exp(-max(0, t - 0.38) * 7) * abs(math.sin(max(0, t - 0.38) * 15))
        st.turn('frame', y=9 * u - 2.5 * bounce, x=2.5 * u)
        st.shift('frame', z=-0.40 * u + 0.05 * bounce, x=0.05 * u)
        st.turn('turret', y=84 * v, x=-6 * v, z=7 * v)
        st.shift('turret', x=0.95 * v, z=-1.05 * v)
        st.turn('ram', x=26 * soft(0.05, 0.45, t) - 4 * bounce)
        st.shift('ram', z=-0.25 * u)
        st.turn('axleF', z=14 * u, y=-9 * u); st.shift('axleF', z=0.34 * u)
        for n, a_ in (('M', -5), ('B', 9)): st.turn(f'axle{n}', z=a_ * u, y=-9 * u); st.shift(f'axle{n}', z=0.30 * u)
        for j in (0, 1):
            d = min(1.0, t / 0.85)
            o = lazy(j, 0)
            land = Vector((3.6 + 1.0 * j, 1.3 - 2.0 * j, 0.06))
            flat = Matrix.Rotation(math.radians(86), 3, 'Y') @ Matrix.Rotation(math.radians(40 + 70 * j), 3, 'X')
            bows(st, j, (o[0].lerp(land, d) + UP * (o[0].z - land.z) * (d - d * d), o[1].slerp(flat.to_quaternion(), d), 0.0), flies=1.0)
    def thrown(j, x, y, turn, how):
        """Out of the tower, and down onto the grass"""
        rest = ready[j]
        end = falling(rest.but(at=P(x, y, turn), up=0.0), how)[-1][1]
        spread = dict(R=Free((-0.520, 1.300, 0.200), (-0.4, -0.4, -0.4), (10, 8, 10)), L=Free((0.520, 1.360, 0.140), (0.4, -0.4, -0.4), (10, 8, 10)))
        air = rest.but(at=P(SPOT[j][0] / k + (x - SPOT[j][0] / k) * 0.42, SPOT[j][1] / k + (y - SPOT[j][1] / k) * 0.42, rest.at[2] * 0.5 + turn * 0.5), up=HIGH * 0.88, hips=(34, 20, -24), trunk=(14, 8, 0), look=(-16, 10, 0), sink=0.10, ahead=0.0, feet=((0.12, -0.20, 10), (0.15, 0.16, 14)), lift=(0.16, 0.10), pitch=(30, 10), **spread)
        near = end.but(at=P(x * 0.96 + SPOT[j][0] / k * 0.04, y, turn), up=HIGH * 0.16, **spread)
        return [(0.0, rest), (0.20, rest.but(trunk=(10, 4, -14), **spread)), (0.52, air), (0.86, near), (0.96, end), (1.2, end)]
    stage.clip('die', 1.2, breaks, (thrown(0, 3.5, -0.9, 60, 1), thrown(1, 3.3, 1.5, 100, 0), falling(ready[2], 0)), fps=30, cyclic=False)

    def quiet(st, t):
        for j in (0, 1): bows(st, j, state(j, 0.34, 0.60, 0.30, 10, 90, 0, 0.0))
    def loafs(j): return [(t, archer(j, 10 - 2 * b_, 14, (10 + 6 * b_, 24 + 20 * s, 0), R=HIP['R'](), L=LOOSE['L']())) for t, b_, s in ((0, 0, 0), (2.0, 1, 0), (4.0, 0, 1), (5.5, 1, 1), (7.0, 0, 0))]
    stage.clip('rest', 7.0, quiet, (loafs(0), loafs(1), sitting(P(0.90, 3.70, 14), 1)), fps=10)

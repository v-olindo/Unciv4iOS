"""
How the 6-pounder is served, for atgun.py: low behind the shield. The layer kneels at the left with his shoulder in the pad, one hand on the wheel for height, the other on the firing lever; the loader kneels at the right
behind and pushes the round home with his fist; the third kneels at the open box behind the right trail and hands the rounds on. On the last stretch three men push it by hand, trails closed.
Places in the metres of the gun until P() takes them to the stage.
"""
import math
import bpy
from mathutils import Matrix, Vector

CREW = 3
TOUCH = {}
PICTURE = ((1536, 768), [(0, 0, 768), (768, 0, 384), (1152, 0, 384), (768, 384, 384)])
SKIN, FAR_MAN = 1900, 560


def crew_of(nation, k):
    from crews import rifleman_1944
    return rifleman_1944(nation, k)


def clips(stage):
    from atgun import AXIS, BOX, BREECH, FIRING, GAUGE, REST, SHELL, SPREAD, TAIL, HIP, WHEEL, WHEEL_HAND, along_bore
    from moves import CHEST, LOOSE, SHADE, cycle, dropping, falling, flinching, gait, going, kneeling, sitting, sunk
    from stage import Free, On, Pose, smooth, where
    unit = stage.unit
    k, K = stage.k, unit.MAN / 0.65
    FIRE, SLIDE = 0.13, 0.62  # as the game has it for who fires shells from near
    def soft(a, b, t): return smooth(min(1, max(0, (t - a) / (b - a))))
    def P(x, y, turn=0): return (x * k, y * k, turn)
    bore = along_bore()
    aim, UP = Vector((0, -1, 0)), Vector((0, 0, 1))
    UNDER = Vector((0, 0, -3.0))
    RIM = (0, 0, -2.0 - SHELL / 2)
    def in_bore(z): return bore @ Vector((0, 0, z))  # z along the barrel, forwards
    def own(pose, x, ahead, up): return (pose.place(K) @ Vector((x, -ahead, up))) / k
    def hide(st, *bones):
        for bone in bones: st.carry(bone, unit.BONES[bone][1], UNDER if bone == 'shell' else UNDER * 1.2, UP)
    def mix(a, b, u): return a[0].lerp(b[0], u), (a[1] * (1 - u) + b[1] * u).normalized()

    # --- What moves on the gun
    def slides(st, d): st.shift('tube', y=d)
    def breech(st, u): st.shift('block', z=-0.125 * u)
    def laid(st, aside=0.0, up=0.0):
        st.turn('mount', z=aside)
        st.turn('gun', x=-up)

    # --- Places and holds
    A, B, C = P(0.345, 0.88, 3), P(-0.43, 1.24, 30), P(-0.84, 2.72, -4)
    KNEE = {'R': lambda b=0: Free((-0.265, 0.480 + 0.004 * b, 0.270), (-0.6, -0.1, -0.3), (10, 20, -20)), 'L': lambda b=0: Free((0.265, 0.480 + 0.004 * b, 0.270), (0.6, -0.1, -0.3), (10, 20, 10))}
    def wheel_hand(t=0.0, turns=0.0):
        a = 2 * math.pi * turns
        return On('gun', (WHEEL_HAND.x + 0.012, WHEEL_HAND.y + 0.075 * math.sin(a), WHEEL_HAND.z + 0.075 * math.cos(a)), (1, 0, 0), (0, -1, 0.35), (0.35, -0.9, -0.2))
    lever = On('gun', tuple(FIRING), (0, 0.9, 0.35), (0.3, 0, 1), (-0.15, -0.9, -0.3))
    def lays(lean=13.0, turn=0.0, look=(0, 0, 0), b=0, **how): return kneeling(A, lean, turn, look, b, False, **{**dict(L=wheel_hand(), R=lever), **how})
    def loads(lean=8.0, turn=0.0, look=(0, 0, 0), b=0, **how): return kneeling(B, lean, turn, look, b, both=True, **how)
    def hands_on(lean=12.0, turn=0.0, look=(0, 0, 0), b=0, **how): return kneeling(C, lean, turn, look, b, True, **{**dict(R=KNEE['R'](b), L=KNEE['L'](b)), **how})
    def cradled(pose, sway=0.0):
        """A round across his chest, its point up to his left"""
        bend = math.radians(pose.hips[0] + pose.trunk[0])
        return own(pose, 0.02, 0.285 + 0.30 * math.sin(bend) + pose.ahead, 1.055 - 0.30 * (1 - math.cos(bend)) - pose.sink + 0.006 * sway), (pose.place(K).to_3x3() @ Vector((0.72, -0.10, 0.55))).normalized()
    HOLD = dict(R=On('shell', (0.0, 0.0, -2.0 - 0.17), (0, 0, 1), (-0.2, -0.6, 0.0), (-0.6, -0.45, -0.3)), L=On('shell', (0.0, 0.0, -2.0 + 0.09), (0, 0, 1), (0.2, -0.6, 0.0), (0.6, -0.45, -0.3)))

    # --- Waiting: a round in the barrel, the next one in the loader's arms
    def still(st, t):
        hide(st, 'case')
        laid(st, 2.2 * math.sin(2 * math.pi * t / 12), 0.5 * (soft(2.0, 3.6, t) - soft(7.0, 8.6, t)))
        st.carry('shell', (0, 0, -2.0), *cradled(loads(), math.sin(2 * math.pi * t / 4)))
    def cranks(t): return 1.5 * (soft(2.0, 3.6, t) - soft(7.0, 8.6, t))
    a = [(t, lays(lean, turn, look, b, L=lambda t: wheel_hand(t, cranks(t)))) for t, lean, turn, look, b in ((0, 13, 0, (4, 6, 6), 0), (1.7, 15, 0, (6, 6, 8), 1), (4.2, 15, 0, (6, 6, 8), 0), (5.8, 8, 6, (-10, 24, 0), 1), (6.8, 14, 0, (6, 6, 8), 0), (9.4, 15, 0, (5, 6, 7), 1), (12.0, 13, 0, (4, 6, 6), 0))]
    b = [(t, loads(lean, turn, look, b_, **HOLD)) for t, lean, turn, look, b_ in ((0, 8, 0, (2, 4, 0), 0), (2.2, 8, 0, (-4, -20, 0), 1), (4.0, 8, 0, (-2, -14, 0), 0), (6.4, 8, 0, (8, 10, 0), 1), (8.6, 8, 0, (-6, 16, 0), 0), (10.6, 8, 0, (0, 2, 0), 1), (12.0, 8, 0, (2, 4, 0), 0))]
    shade = dict(L=sunk(SHADE['L']()))
    c = [(t, hands_on(lean, turn, look, b_, **more)) for t, lean, turn, look, b_, more in ((0, 12, 4, (4, 10, 0), 0, {}), (2.0, 14, 8, (10, 16, 0), 1, {}), (4.0, 7, -4, (-6, -14, 0), 0, shade), (6.6, 7, 6, (-6, 20, 0), 1, shade), (8.4, 12, 4, (4, 8, 0), 0, {}), (10.4, 13, 0, (6, 0, 0), 1, {}), (12.0, 12, 4, (4, 10, 0), 0, {}))]
    ready = (a[0][1].but(L=wheel_hand()), b[0][1], c[0][1])
    stage.stand(*ready)
    stage.clip('idle', 12.0, still, (a, b, c), fps=10)

    # --- Fire: three quarters of a metre back in a tenth of a second
    def run(t):
        u = t - FIRE
        if u <= 0: return 0.0
        if u < 0.09: return SLIDE * math.sin(u / 0.09 * math.pi / 2)
        return SLIDE * (1 - soft(0.13, 0.66, u))
    def shot(st, t):
        slides(st, run(t))
        u = max(0.0, t - FIRE)
        jump = math.exp(-u * 11) * math.sin(u * 40) * (u > 0)
        st.turn('frame', x=-1.3 * jump)
        st.shift('frame', y=0.035 * soft(0.0, 0.07, u), z=0.02 * max(0.0, jump))
        hide(st, 'case')
        st.carry('shell', (0, 0, -2.0), *cradled(where(ducks, t)))
    eye = lays(16, 0, (6, 6, 9))
    leant = loads(4, -10, (10, 10, 0), **HOLD)
    leant = leant.but(trunk=(4, -10, -13), hips=(2, 0, -5))
    ducks = [(0, ready[1]), (0.12, leant), (0.50, leant), (0.9, loads(5, 0, (0, 0, 0), **HOLD))]
    covers = hands_on(24, 6, (18, 4, 0), R=sunk(Free((-0.150, 1.480, 0.200), (-0.7, -0.5, -0.1), (10, 6, 30))), L=sunk(Free((0.150, 1.480, 0.200), (0.7, -0.45, -0.1), (10, 6, 30))))
    after = (lays(10, 2, (0, 4, 4)), ducks[-1][1], hands_on(15, 6, (8, 8, 0)))
    stage.clip('attack', 0.9, shot, ([(0, ready[0]), (0.10, eye), (0.13, eye), (0.20, eye.but(trunk=(10, 0, 0))), (0.9, after[0])], ducks, [(0, ready[2]), (0.15, covers), (0.52, covers), (0.9, after[2])]), fps=30, cyclic=False)

    # --- The next round: the block drops, the empty case flies out between the trails; in with the round, and the third hands over another
    SECONDS = 4.8
    OPEN, IN, SHUT, GIVE, TAKE = 0.34, 1.36, 1.44, 2.95, 3.25
    def case_at(t):
        out = in_bore(-BREECH - 0.24)
        if t < OPEN - 0.04 or t > 4.5: return UNDER * 1.2, UP
        u = (t - OPEN + 0.04) / 0.55
        land = Vector((0.26, 2.20, 0.045))
        if u < 1: return out.lerp(land, u) + UP * 0.24 * math.sin(math.pi * u) * (1 - 0.3 * u), (Matrix.Rotation(-1.1 * math.pi * u, 3, 'X') @ aim).normalized()
        v = min(1, (u - 1) / 0.8)
        end = Matrix.Rotation(-1.1 * math.pi, 3, 'X') @ aim
        return land + Vector((0.16 * v, 0.20 * v, 0.04 * abs(math.sin(math.pi * v * 2)) * (1 - v))), Vector((0.7 * v, end.y * (1 - v) + 0.7 * v, end.z * (1 - v))).normalized()
    STORE = (BOX + Vector((-0.05, 0.02, 0.33)), UP)
    def given(u=0.0):
        """Held out by the third to the loader, point forward"""
        return Vector((-0.66, 1.78, 0.76)), (aim + Vector((0.15, 0, 0.35))).normalized()
    def shell_at(t):
        behind = (in_bore(-BREECH - 0.40), aim)
        poised = (Vector((-0.16, 1.28, 0.97)), (aim + Vector((0.10, 0, 0.12))).normalized())
        arms = cradled(after[1])
        if t < 0.42: return arms
        if t < 0.92: return mix(arms, poised, soft(0.42, 0.92, t))
        if t < 1.10: return mix(poised, behind, soft(0.92, 1.10, t))
        if t < IN + 0.02: return in_bore(-BREECH - 0.40 + 0.70 * soft(1.10, IN, t)), aim
        if t < 1.90: return UNDER, UP
        if t < 2.20: return STORE
        if t < 2.90: return mix((STORE[0] + UP * 0.30 * soft(2.15, 2.45, t), STORE[1]), given(), soft(2.35, 2.90, t))
        if t < TAKE: return given()
        return mix(given(), cradled(ready[1]), soft(TAKE, 4.05, t))
    def serve(st, t):
        slides(st, run(0.9 + t))
        breech(st, soft(OPEN - 0.16, OPEN, t) * (1 - soft(SHUT - 0.06, SHUT, t)))
        st.carry('case', (0, 0, -2.6), *case_at(t))
        st.carry('shell', (0, 0, -2.0), *shell_at(t))
        laid(st, 2.0 * math.sin(math.pi * soft(1.8, 4.6, t)), 0.0)
    first = [(0.0, after[0]), (0.7, lays(8, 4, (-6, 10, 0))), (1.8, lays(14, 0, (5, 6, 7))), (4.2, lays(15, 0, (6, 6, 8), 1)), (SECONDS, ready[0])]
    push = dict(R=On('shell', (0.0, 0.0, -2.0 - 0.27), (1, 0, 0), (0, -0.2, 1), (-0.6, -0.5, -0.2)), L=On('shell', (0.0, 0.0, -2.0 - 0.02), (0, 0, 1), (0.5, 0.0, 0.0), (0.6, -0.4, -0.3)))
    turned = lambda **how: loads(**{**dict(lean=12, turn=-50, look=(8, -44, 0), hips=(6, -24, 0)), **how})
    takes = dict(R=On('shell', (0.0, 0.0, -2.0 - 0.19), (0, 0, 1), (-0.2, -0.6, 0.0), (-0.6, -0.5, -0.2)), L=On('shell', (0.0, 0.0, -2.0 + 0.06), (0, 0, 1), (0.2, -0.6, 0.0), (0.6, -0.5, -0.3)))
    second = [(0.0, after[1]), (0.42, loads(6, 2, (4, 0, 0), **HOLD)), (0.92, loads(10, 2, (4, 2, 0), **push)), (1.10, loads(14, 0, (4, 2, 0), **push)), (IN, loads(28, 20, (-6, 6, 0), R=push['R'], L=KNEE['L'](), ahead=0.02)), (1.62, loads(10, 0, (0, 4, 0), R=sunk(CHEST['R']()), L=KNEE['L']())), (2.45, turned(R=sunk(LOOSE['R'](0.1), 0.30), L=sunk(CHEST['L']()))),
              (GIVE, turned(**takes)), (TAKE, turned(**takes)), (4.05, loads(8, 0, (4, -4, 0), **HOLD)), (SECONDS, ready[1])]
    reach = dict(R=On('shell', (0.0, 0.0, -2.0 - 0.10), (0, 0, 1), (0.2, -0.6, 0.0), (-0.5, -0.5, -0.3)), L=On('shell', (0.0, 0.0, -2.0 + 0.14), (0, 0, 1), (0.2, -0.6, 0.0), (0.6, -0.5, -0.3)))
    third = [(0.0, after[2]), (0.9, hands_on(12, 8, (2, 14, 0))), (1.7, hands_on(20, 2, (16, 4, 0))), (2.05, hands_on(34, -4, (10, 4, 0), hips=(16, 0, 0), **reach)), (2.35, hands_on(26, 0, (8, 6, 0), hips=(12, 0, 0), **reach)), (2.90, hands_on(38, -14, (-16, 10, 0), hips=(20, 0, 0), **reach)), (3.12, hands_on(38, -14, (-16, 10, 0), hips=(20, 0, 0), **reach)), (3.5, hands_on(16, 4, (0, 10, 0))), (SECONDS, ready[2])]
    stage.clip('reload', SECONDS, serve, (first, second, third), fps=15, cyclic=False)

    # --- By hand over the last stretch: trails closed and lifted, one at each end of them and one at the shield
    STRIDE, LAPS, TILT = 1.30, 0.82, 17.0
    way = STRIDE * K / k
    def closed(st, u):
        st.turn('trailL', z=SPREAD * 0.93 * u)
        st.turn('trailR', z=-SPREAD * 0.93 * u)
        st.turn('flap', x=-96 * u)
    def rolls(st, t):
        u = 2 * math.pi * t / LAPS
        nod = 0.25 * math.sin(2 * u)
        st.turn('frame', x=TILT + nod)
        st.turn('gun', x=-15)
        for axle in ('axleL', 'axleR'): st.turn(axle, x=math.degrees(way * t / LAPS / WHEEL) - TILT - nod)
        closed(st, 1.0)
        st.shift('stores', z=-3.0)
        hide(st, 'shell', 'case')
    def handle_at(s, out, back=0.915):
        """On the handles of a trail, in its own place at rest"""
        p, q = Vector((s * HIP.x, HIP.y, HIP.z)), Vector((s * TAIL.x, TAIL.y, TAIL.z))
        side = (q - p).cross(UP).normalized()
        if side.x * s < 0: side = -side
        return p.lerp(q, back) + side * out * 0.125 + Vector((0, 0, 0.025)), (q - p).normalized()
    def at_trail(s, shift, where_):
        bone = 'trailL' if s > 0 else 'trailR'
        def make(u):
            outer, shaft = handle_at(s, 1)
            return gait(P(s * 0.755, where_, 0), u + shift, STRIDE, lean=20, back=0.08, low=0.09, hips=0.5, look=2, R=On(bone if s < 0 else 'trailL', tuple(outer if s < 0 else handle_at(1, -1, 0.93)[0]), tuple(shaft), (0, 0, -1), (-0.5, -0.5, -0.5)) if s < 0 else On('trailL', tuple(outer), tuple(shaft), (0, 0, -1), (-0.5, -0.5, -0.5)),
                        L=Free((0.240, 0.800, 0.160), (0.5, -0.2, -0.5), (-10, 10, -10)) if s < 0 else Free((0.300, 0.940, 0.120 + 0.10 * math.cos(2 * math.pi * (u + shift))), (0.35, 0.05, -0.60), (6, 8, 8)))
        return make
    left, right = at_trail(1, 0.5, 2.98), at_trail(-1, 0.0, 2.98)
    def at_wheel(u): return gait(P(0.98, 0.78, 0), u + 0.3, STRIDE, lean=27, back=0.16, low=0.10, hips=0.45, sway=3, look=-4, R=On('mount', (0.70, 0.215, 0.97), (0.77, 0.64, 0.0), (0, -0.6, 0.8), (-0.6, -0.5, -0.2)), L=On('mount', (0.825, 0.325, 1.12), (0, 0, 1), (0, -1, 0), (0.6, -0.5, -0.3)))
    stage.clip('walk', LAPS, rolls, (cycle(LAPS, 30, at_wheel), cycle(LAPS, 30, right), cycle(LAPS, 30, left)), fps=30)

    # Halted: trails down and thrown apart, the flap falls, down on the knees
    LASTS, EARLY = 4.2, 0.45  # seconds; the last of the reload, that much earlier
    def halts(st, t):
        u = soft(0.0, 0.45, t)
        st.turn('frame', x=TILT * (1 - u) ** 1.5)
        for axle in ('axleL', 'axleR'): st.turn(axle, x=-TILT * (1 - u) ** 1.5)
        st.turn('gun', x=-15 * (1 - soft(0.0, 0.6, t)))
        closed(st, 1 - soft(0.35, 1.05, t))
        fall = soft(0.9, 1.15, t)
        st.turn('flap', x=-96 * (1 - fall))
        st.shift('stores', z=-0.60 * (1 - soft(1.2, 1.9, t)))
        hide(st, 'case')
        st.carry('shell', (0, 0, -2.0), *(shell_at(max(1.95, t + EARLY)) if t < 3.7 else cradled(ready[1])))
    one = [(0.0, at_wheel(0)), (0.4, at_wheel(0).but(lift=(0, 0), pitch=(0, 0), even=False)), *going([(0.98 * k, 0.78 * k), (1.08 * k, 1.12 * k), (0.66 * k, 1.22 * k), A[:2]], 0.55, 1.50, K, last=A[2]), (2.05, lays(16, 0, (6, 4, 4), L=KNEE['L'](), R=KNEE['R']())), (2.6, lays(14, 0, (5, 6, 6))), (LASTS, ready[0])]
    r0, l0 = right(0), left(0)
    free = dict(R=LOOSE['R'](0.08), L=LOOSE['L'](0.08))
    drop = lambda p, **how: p.but(hips=(36, 0, 0), trunk=(30, 0, 0), look=(-12, 0, 0), sink=0.30, ahead=-0.10, feet=((0.17, 0.06, 10), (0.17, -0.08, 12)), lift=(0, 0), pitch=(0, 0), even=False, **how)
    second_ = [(0.0, r0), (0.40, drop(r0)), *going([r0.at[:2], (-0.62 * k, 2.20 * k), B[:2]], 0.85, 1.75, K, last=B[2] - 30), (2.15, turned(R=sunk(LOOSE['R'](0.1), 0.30), L=sunk(CHEST['L']()))), *[(t - EARLY, q) for t, q in second if t >= GIVE - 0.01 and t < SECONDS], (LASTS, ready[1])]
    third_ = [(0.0, l0), (0.40, drop(l0)), *going([l0.at[:2], (0.10 * k, 3.60 * k), C[:2]], 0.70, 1.50, K, last=C[2]), *[(t - EARLY, q) for t, q in third if 2.04 < t < SECONDS and t - EARLY > 1.55 + 0.04], (LASTS, ready[2])]
    stage.clip('settle', LASTS, halts, (one, second_, third_), fps=15, cyclic=False)

    # --- Struck, and broken
    def shaken(st, t):
        hide(st, 'case')
        st.carry('shell', (0, 0, -2.0), *cradled(where(hurt[1], t)))
        u = math.exp(-t * 9)
        st.turn('frame', x=-2.0 * math.sin(t * 24) * u, y=2.2 * math.sin(t * 19) * u)
    def duck(p, away): return [(0.0, p), (0.12, p.but(trunk=(p.trunk[0] + 14, p.trunk[1] - 8 * away, 6 * away), look=(20, 16 * away, 0))), (0.24, p.but(trunk=(p.trunk[0] + 14, p.trunk[1] - 8 * away, 6 * away), look=(20, 16 * away, 0))), (0.5, p)]
    hurt = (duck(ready[0], 0.4), duck(ready[1], 0.3), duck(ready[2], 1))
    stage.clip('hit', 0.5, shaken, hurt, fps=30)
    def breaks(st, t):
        """A tyre is gone, the gun leans on its rim, one trail stands up, the barrel has run back and hangs"""
        u, v = soft(0.04, 0.40, t), soft(0.06, 0.90, t)
        bounce = math.exp(-max(0, t - 0.40) * 7) * abs(math.sin(max(0, t - 0.40) * 16))
        st.turn('frame', y=-15 * u + 4 * bounce, x=3 * u - 2 * bounce, z=-9 * u)
        st.shift('frame', z=-0.17 * u + 0.05 * bounce, x=-0.05 * u, y=0.10 * u)
        fall = soft(0.45, 1.10, t)
        st.turn('axleR', x=120 * v, y=15 * u - 82 * fall, z=10 * v)
        st.shift('axleR', x=-0.38 * v - 0.10 * fall, y=-0.70 * v, z=0.05 * u + 0.25 * math.sin(math.pi * v) - 0.10 * fall)
        st.turn('gun', x=8 * soft(0.15, 0.5, t))
        st.turn('mount', z=14 * soft(0.1, 0.6, t))
        st.turn('trailR', x=-16 * u + 6 * bounce, z=-8 * u)
        st.turn('flap', x=20 * u)
        slides(st, 0.40 * soft(0.1, 0.4, t))
        breech(st, soft(0.2, 0.5, t))
        hide(st, 'case')
        at, way_ = cradled(ready[1])
        d = soft(0.10, 0.60, t) ** 1.6
        st.carry('shell', (0, 0, -2.0), at.lerp(Vector((-0.20, 1.70, 0.05)), d), (way_ * (1 - d) + Vector((0.8, -0.6, 0.02)) * d).normalized())
    stage.clip('die', 1.2, breaks, (dropping(ready[0], 1), dropping(ready[1], 0), dropping(ready[2], 2)), fps=30, cyclic=False)

    def quiet(st, t): hide(st, 'shell', 'case')
    stage.clip('rest', 7.0, quiet, (sitting(P(0.62, 1.55, 20), 0), sitting(P(-0.20, 1.60, -20), 1), sitting(P(-0.95, 2.95, -20), 2)), fps=10)

"""
How a quick-firing gun is served, for fieldgun.py: one lays it from the seat on the left, one on the right works the breech and fires, the third brings the shells. The barrel leaps back on its cradle and
comes home again, the case flies out, the next round goes in. Moved by hand with drag ropes. All places in the metres of the gun, around its axle, until P() takes them to the stage.
"""
import math
from mathutils import Matrix, Vector

CREW = 3
TOUCH = {**{(rope, part): 'the loop of the drag rope is worn over the shoulder, its end hangs down' for rope in ('ropeL', 'ropeR') for part in ('trunk', 'legs', 'head', 'arms')}, ('frame', 'trunk'): 'two of them sit on the seats of the gun', ('shell', 'trunk'): 'he carries the round against his chest'}  # contacts that are meant, for mtest.py
PICTURE = ((1536, 768), [(0, 0, 768), (768, 0, 384), (1152, 0, 384), (768, 384, 384)])
SKIN, FAR_MAN = 1900, 560
FIRE = 0.50      # the second of the attack in which the game lets the shot go
SLIDE = 0.98     # how far the barrel runs back


def crew_of(nation, k):
    from crews import field_gunner
    return field_gunner(nation, k)


def clips(stage):
    from fieldgun import AWAY, BORE0, BREECH, DEEP, GAUGE, LINE, PIVOT, SEATS, SHELL, SPECS, SPIKE, WHEEL, along_bore, tilt
    from moves import CHEST, HIP, LOOSE, SHADE, breathing, cycle, falling, flinching, gait, going, sitting, waiting
    from stage import Free, On, Pose, smooth, where
    unit = stage.unit
    spec = SPECS[getattr(unit, 'NATION', 'any')]
    k, K = stage.k, unit.MAN / 0.65
    def soft(a, b, t): return smooth(min(1, max(0, (t - a) / (b - a))))
    def P(x, y, turn=0): return (x * k, y * k, turn)
    bore = tilt() @ along_bore()
    aim = (bore.to_3x3() @ Vector((0, 0, 1))).normalized()
    UP = Vector((0, 0, 1))
    UNDER = Vector((0, 0, -3.0))
    def in_bore(z): return bore @ Vector((0, 0, z))  # z along the barrel, forwards

    # --- What moves on the gun
    def slides(st, d): st.shift('tube', *(-aim * d))
    def breech(st, u):
        """0 shut, 1 open: each maker's own way"""
        if spec['breech'] == 'wedge': st.shift('breech', x=-0.17 * u)
        elif spec['breech'] == 'screw': st.turn('breech', y=118 * u)
        else:
            r = Matrix.Rotation(math.radians(-105 * u), 3, 'Z')
            hinge = in_bore(-BREECH - 0.03) + Vector((-0.115, 0, 0)) - Vector(unit.BONES['breech'][1])
            st.turn('breech', z=-105 * u)
            st.shift('breech', *(hinge - r @ hinge))
    def hide(st, *bones):
        for bone in bones: st.carry(bone, unit.BONES[bone][1], UNDER if bone == 'shell' else UNDER * 1.2, UP)
    def own(pose, x, ahead, up): return (pose.place(K) @ Vector((x, -ahead, up))) / k  # a place as somebody has it, in the metres of the gun

    # --- Places
    def seated(s, lean=14.0, **how):
        at = SEATS[0 if s > 0 else 1]
        base = dict(at=P(at.x - 0.01 * s, at.y + 0.02, 0 if s > 0 else -2), hips=(-4, 0, 0), trunk=(lean, 0, 0), look=(2, 0, 0), sink=0.364, ahead=0.0, feet=((0.072, 0.36, 4), (0.060, 0.30, 4)) if s > 0 else ((0.060, 0.36, 4), (0.072, 0.30, 4)), lift=(0.02, 0.02))
        base.update(how)
        return Pose(**base)
    def wheel_hand(t, turns=0.0):
        a = 2 * math.pi * turns
        return On('frame', (0.300, 0.44 + 0.093 * math.sin(a), 0.84 + 0.093 * math.cos(a)), (1, 0, 0), (0, -1, 0.35), (-0.22, -0.9, -0.2))  # the elbow close to him: the barrel runs back beside it
    KNEE = {'L': lambda b=0: Free((0.155, 0.640 + 0.006 * b, 0.270), (0.7, -0.1, -0.4), (-10, 10, -20)), 'R': lambda b=0: Free((-0.155, 0.640 + 0.006 * b, 0.270), (-0.7, -0.1, -0.4), (-10, 10, -20))}
    a_, b_, c_ = {'wedge': (-0.235, 0.12, -BREECH - 0.14), 'screw': (-0.235, 0.125, -BREECH - 0.14), 'door': (-0.172, 0.17, -BREECH - 0.15)}[spec['breech']]
    LEVER, OVER = bore @ Vector((a_, b_, c_)), 0.22
    def lever(opened=lambda t: 0.0):
        """The left hand of the one on the right. The crank of an interrupted screw goes over to the far side: he flings it there, and has it again when it comes back."""
        def hold(t):
            u, way = opened(t), ((0, 0.15, 1), (1, -0.5, 0), (0.45, -0.65, -0.45))
            if spec['breech'] != 'screw' or u <= OVER: return On('breech', tuple(LEVER), *way)
            hub = Vector(unit.BONES['breech'][1])
            return On('tube', tuple(hub + Matrix.Rotation(math.radians(118 * OVER), 3, 'Y') @ (LEVER - hub)), *way)
        return hold
    STAND, LOAD, CRATE = (0.66, 1.98, -22), (0.38, 1.56, -12), (0.87, 1.62, 62)

    # A shell in two arms
    def cradled(pose, sway=0.0):
        """It goes along with the chest: forwards and down as he bends"""
        bend = math.radians(pose.hips[0] + pose.trunk[0])
        return own(pose, 0.02, 0.280 + 0.30 * math.sin(bend) + pose.ahead, 1.060 - 0.30 * (1 - math.cos(bend)) - pose.sink + 0.006 * sway), (pose.place(K).to_3x3() @ Vector((0.72, -0.10, 0.55))).normalized()
    HOLD = dict(R=On('shell', (0.0, 0.0, -2.0 - 0.20), (0, 0, 1), (-0.2, -0.6, 0.0), (-0.6, -0.45, -0.3)), L=On('shell', (0.0, 0.0, -2.0 + 0.10), (0, 0, 1), (0.2, -0.6, 0.0), (0.6, -0.45, -0.3)))

    # --- Waiting, a round in the barrel and the next one at hand
    loader = lambda b=0, sway=0.0, look=(0, 0, 0): waiting(P(*STAND), 1, b, sway, look).but(**HOLD)
    def still(st, t):
        hide(st, 'case')
        st.carry('shell', (0, 0, -2.0), *cradled(loader(), math.sin(2 * math.pi * t / 4)))
        st.turn('gun', x=0.35 * (soft(2.0, 3.6, t) - soft(7.0, 8.6, t)))
    def cranks(t): return 2.0 * (soft(2.0, 3.6, t) - soft(7.0, 8.6, t))
    lays = [(t, seated(1, lean=lean, trunk=(lean, turn, 0), look=look, R=lambda t: wheel_hand(t, cranks(t)), L=KNEE['L'](b))) for t, lean, turn, look, b in ((0, 16, -6, (6, -4, 0), 0), (1.6, 20, -10, (10, -8, 0), 1), (4.2, 20, -10, (9, -7, 0), 0), (5.6, 8, 8, (-4, 30, 0), 1), (6.6, 19, -9, (9, -8, 0), 0), (9.2, 19, -8, (9, -6, 0), 1), (12.0, 16, -6, (6, -4, 0), 0))]
    shuts = [(t, seated(-1, trunk=(lean, turn, 0), look=look, R=KNEE['R'](b), L=lever() if on else KNEE['L'](b))) for t, lean, turn, look, b, on in ((0, 10, 8, (4, 10, 0), 0, 1), (2.4, 12, 6, (0, 34, 0), 1, 1), (4.0, 8, -6, (-4, -28, 0), 0, 0), (6.8, 14, -2, (10, -8, 0), 1, 0), (8.6, 11, 8, (6, 12, 0), 0, 1), (12.0, 10, 8, (4, 10, 0), 0, 1))]
    brings = [(t, loader(b, sway, look)) for t, b, sway, look in ((0, 0, 0, (6, -4, 0)), (1.8, 1, 0.4, (4, 20, 0)), (3.8, 0, 0.5, (-2, -30, 0)), (6.2, 1, 0.1, (14, 6, 0)), (8.4, 0, -0.1, (4, 26, 0)), (10.4, 1, 0.1, (6, -10, 0)), (12.0, 0, 0, (6, -4, 0)))]
    ready = (lays[0][1], shuts[0][1], brings[0][1])
    stage.stand(*ready)
    stage.clip('idle', 12.0, still, (lays, shuts, brings), fps=10)

    # --- Fire: back in a tenth of a second, home in half a one
    def run(t):
        u = t - FIRE
        if u <= 0: return 0.0
        if u < 0.09: return SLIDE * math.sin(u / 0.09 * math.pi / 2)
        return SLIDE * (1 - soft(0.13, 0.62, u))
    def shot(st, t):
        slides(st, run(t))
        st.put('line', lanyard(t))
        u = max(0.0, t - FIRE)
        jump = math.exp(-u * 12) * math.sin(u * 42) * (u > 0)
        st.turn('frame', x=-1.1 * jump)
        hide(st, 'case')
        st.carry('shell', (0, 0, -2.0), *cradled(loader()))
    braced = seated(1, trunk=(4, 14, 4), look=(8, 16, 4), R=Free((-0.140, 1.585, 0.050), (-0.25, -0.5, 0.85), (10, 0, 50)), L=Free((0.150, 1.585, 0.030), (0.9, -0.2, 0.1), (10, 0, 50)))
    toggle = On('line', tuple(LINE), (0, 1, 0), (0.3, 0, -1), (0.6, -0.1, -0.4))
    pulls = seated(-1, trunk=(4, -8, -4), look=(2, 8, 0), L=toggle, R=KNEE['R']())
    pulled = pulls.but(trunk=(-4, -20, -6))
    def lanyard(t):
        """Taken up, pulled at the very moment, let go"""
        keys = [(0.0, LINE), (0.24, LINE), (0.42, Vector((-0.27, 0.56, 0.98))), (0.46, Vector((-0.27, 0.57, 0.98))), (0.505, Vector((-0.30, 0.80, 0.94))), (0.64, Vector((-0.30, 0.80, 0.92))), (0.84, LINE + Vector((0.02, -0.07, 0.01))), (0.9, LINE)]
        for (t0, a), (t1, b) in zip(keys, keys[1:]):
            if t <= t1: return a.lerp(b, soft(t0, t1, t))
        return LINE
    for p in (braced, pulls, pulled): p.sink = 0.364
    lift = lambda pose, up: pose  # the hands of somebody who sits are as high as written
    low = lambda pose: pose.but(R=_lower(pose.R), L=_lower(pose.L))
    braced = low(braced)
    ducks = loader(0, 0.2, (16, 8, 0)).but(hips=(6, 8, 3), trunk=(12, 6, 4), sink=0.09)
    after = (seated(1, lean=10, look=(0, 10, 0), R=lambda t: wheel_hand(t, 0), L=KNEE['L']()), seated(-1, trunk=(10, 10, 0), look=(6, 14, 0), R=KNEE['R'](), L=_lower(Free((0.150, 1.120, 0.280), (0.15, -0.9, -0.2), (0, 6, 30)))), loader(0, 0.3, (6, -14, 0)))
    stage.clip('attack', 0.9, shot, ([(0, ready[0]), (0.34, braced), (0.60, braced), (0.9, after[0])], [(0, ready[1]), (0.24, pulls), (0.44, pulls), (0.52, pulled), (0.64, pulled), (0.9, after[1])], [(0, ready[2]), (0.36, ducks), (0.62, ducks), (0.9, after[2])]), fps=30, cyclic=False)

    # --- The next round
    SECONDS = 5.6
    OPEN, IN, SHUT = 0.70, 1.72, 2.10
    def case_at(t):
        out = in_bore(-BREECH - 0.20)
        if t < OPEN - 0.06 or t > 5.2: return UNDER * 1.2, UP
        u = (t - OPEN + 0.06) / 0.52
        land = Vector((-0.34, 2.05, 0.045))
        if u < 1:
            at = out.lerp(land, u) + UP * 0.34 * math.sin(math.pi * u) * (1 - 0.3 * u)
            return at, (Matrix.Rotation(-2.2 * math.pi * u, 3, 'X') @ aim).normalized()
        v = min(1, (u - 1) / 0.7)
        end = (Matrix.Rotation(-2.2 * math.pi, 3, 'X') @ aim)
        return land + Vector((-0.10 * v, 0.14 * v, 0.05 * abs(math.sin(math.pi * v * 2)) * (1 - v))), Vector((0.6 * v, end.y * (1 - v) - 0.9 * v, end.z * (1 - v))).normalized()
    brought = going([(x * k, y * k) for x, y in (CRATE[:2], (0.80, 1.90), STAND[:2])], 3.95, 4.95, K, last=STAND[2])
    at_load = lambda **how: Pose(at=P(*LOAD), hips=(6, 0, 0), trunk=(12, -4, 0), look=(8, -4, 0), sink=0.05, feet=((0.045, 0.16, 4), (0.20, -0.12, 20))).but(**how)
    at_crate = lambda **how: Pose(at=P(*CRATE), feet=((0.16, 0.05, 16), (0.17, -0.10, 20))).but(**how)
    bent = at_crate(hips=(38, 0, 0), trunk=(40, 0, 0), look=(-10, 0, 0), sink=0.27, ahead=-0.11)
    def shell_at(t):
        arms = lambda p: cradled(p)
        behind = (in_bore(-BREECH - 0.42), aim)
        def mix(a, b, u): return a[0].lerp(b[0], u), (a[1] * (1 - u) + b[1] * u).normalized()
        if t < 0.65: return arms(after[2])
        if t < 1.28: return mix(arms(after[2]), (own(at_load(), -0.10, 0.24, 1.02), (aim + Vector((0.12, 0, 0.25))).normalized()), soft(0.65, 1.28, t))
        if t < 1.50: return mix((own(at_load(), -0.10, 0.24, 1.02), (aim + Vector((0.12, 0, 0.25))).normalized()), behind, soft(1.28, 1.50, t))
        if t < IN + 0.02: return in_bore(-BREECH - 0.42 + 0.72 * soft(1.50, IN, t)), aim
        if t < 3.10: return UNDER, UP
        box = (Vector((1.24, 2.00, 0.46)), Vector((0.1, 0.0, -1)).normalized())
        if t < 3.55: return mix(box, (own(at_crate(), 0.0, 0.44, 0.98), Vector((0.5, 0.2, 0.6)).normalized()), soft(3.18, 3.55, t)) if t > 3.18 else box
        ps = [(3.55, at_crate()), *brought, (5.1, loader())]
        i = max(0, sum(1 for p in ps if p[0] <= t) - 1)
        (t0, p0), (t1, p1) = ps[i], ps[min(i + 1, len(ps) - 1)]
        u = min(1, max(0, (t - t0) / max(1e-6, t1 - t0)))
        return mix(arms(p0), arms(p1), u if p0.even and p1.even else smooth(u))
    def opened(t): return soft(OPEN - 0.25, OPEN, t) * (1 - soft(SHUT - 0.25, SHUT, t))
    def serve(st, t):
        slides(st, run(0.9 + t))
        breech(st, opened(t))
        st.carry('case', (0, 0, -2.6), *case_at(t))
        st.carry('shell', (0, 0, -2.0), *shell_at(t))
        st.turn('gun', x=0.8 * math.sin(math.pi * soft(2.3, 4.6, t)))
    opens = seated(-1, trunk=(-4 if spec['breech'] == 'screw' else 12, 12, 0), look=(8, 24, 0), R=KNEE['R'](), L=lever(opened))
    clear = seated(-1, trunk=(6, 4, 0), look=(8, 30, 0), R=KNEE['R'](), L=low(seated(-1, L=Free((0.160, 1.160, 0.280), (0.15, -0.9, -0.2), (0, 6, 30)))).L)
    second = [(0.0, after[1]), (0.38, opens), (0.72, opens.but(trunk=(-4 if spec['breech'] == 'screw' else 10, 8, 0))), (0.95, clear), (1.76, clear), (1.88, opens.but(trunk=(-4 if spec['breech'] == 'screw' else 10, 10, 0))), (2.14, opens), (3.2, opens.but(look=(0, -30, 0), trunk=(11, 8, 0))), (4.6, opens.but(look=(6, 6, 0))), (SECONDS, ready[1])]
    turns = lambda t: 3.0 * soft(2.3, 4.6, t)
    first = [(0.0, after[0]), (0.6, seated(1, trunk=(10, 12, 0), look=(4, -30, 0), R=lambda t: wheel_hand(t, turns(t)), L=KNEE['L'](1))), (2.2, seated(1, trunk=(20, -10, 0), look=(10, -8, 0), R=lambda t: wheel_hand(t, turns(t)), L=KNEE['L']())), (4.7, seated(1, trunk=(20, -10, 0), look=(10, -8, 0), R=lambda t: wheel_hand(t, turns(t)), L=KNEE['L'](1))), (SECONDS, ready[0].but(R=lambda t: wheel_hand(t, 0)))]
    push = dict(R=On('shell', (0.0, 0.0, -2.0 - 0.26), (1, 0, 0), (0, -0.4, 1), (-0.6, -0.5, -0.2)), L=On('shell', (0.0, 0.0, -2.0 - 0.08), (0, 0, 1), (0.5, 0.0, 0.0), (0.6, -0.4, -0.3)))
    third = [(0.0, after[2]), (0.62, after[2].but(trunk=(6, -4, 0))), (1.26, at_load(**push)), (1.50, at_load(trunk=(14, -6, 0), **push)), (IN, at_load(hips=(12, 0, 0), trunk=(26, 10, 0), look=(-4, 4, 0), sink=0.08, ahead=0.10, R=push['R'], L=LOOSE['L'](0.04))), (1.95, at_load(R=CHEST['R'](), L=LOOSE['L']())),
             *going([(x * k, y * k) for x, y in ((0.60, 1.58), (0.72, 1.66), CRATE[:2])], 2.25, 2.80, K, last=CRATE[2]), (3.16, bent.but(**HOLD)), (3.55, at_crate(hips=(0, 0, 0), trunk=(-2, 0, 0), look=(8, 0, 0), sink=0.04, **HOLD)), (3.85, at_crate(trunk=(-4, 0, 0), sink=0.04, **HOLD)),
             *((t, p.but(**HOLD)) for t, p in brought), (5.15, loader(0, 0, (4, -16, 0))), (SECONDS, ready[2])]
    stage.clip('reload', SECONDS, serve, (first, second, third), fps=15, cyclic=False)

    # --- On the road
    STRIDE, LAPS, TILT = 1.50, 0.74, 5.0
    way = STRIDE * K / k
    def rolls(st, t):
        u = 2 * math.pi * t / LAPS
        nod = 0.25 * math.sin(2 * u)
        st.turn('frame', x=TILT + nod)
        st.shift('frame', z=0.008 * math.sin(2 * u + 0.8))
        for axle in ('axleL', 'axleR'): st.turn(axle, x=math.degrees(way * t / LAPS / WHEEL) - TILT - nod)
        for rope in ('ropeL', 'ropeR'): st.shift(rope, y=-AWAY, z=DEEP)
        st.shift('stores', z=-3.0)
        hide(st, 'shell', 'case')
    def hauls(s, shift):
        def make(u):
            return gait((s * 0.52 * k, -2.24 * k, 0), u + shift, STRIDE, lean=27, back=0.17, low=0.09, hips=0.45, sway=4, look=-4,
                        R=Free((-0.030 if s < 0 else -0.150, 1.230 if s < 0 else 1.050, 0.280), (-0.6, -0.5, -0.2), (0, 4, 20)), L=Free((0.150 if s < 0 else 0.030, 1.050 if s < 0 else 1.230, 0.280), (0.6, -0.5, -0.2), (0, 4, 20)))
        return make
    spike = lambda u: tuple(SPIKE[0].lerp(SPIKE[1], u))
    shaft = tuple(-(SPIKE[1] - SPIKE[0]).normalized())
    def lifts(u): return gait(P(0.0, 3.65, 0), u + 0.5, STRIDE, lean=17, back=0.04, low=0.07, hips=0.5, look=2, R=On('frame', spike(0.97), shaft, (0.3, 0, 1), (-0.6, -0.3, -0.3)), L=On('frame', spike(1.06), shaft, (-0.3, 0, 1), (0.6, -0.3, -0.3)))
    stage.clip('walk', LAPS, rolls, (cycle(LAPS, 30, hauls(1, 0.45)), cycle(LAPS, 30, hauls(-1, 0.0)), cycle(LAPS, 30, lifts)), fps=30)

    # Halted: the spade goes into the ground, two climb onto their seats, the third opens the chest
    LASTS = 3.6
    got = going([(x * k, y * k) for x, y in ((0.80, 1.70), (0.74, 1.88), STAND[:2])], 2.70, 3.25, K, last=STAND[2])
    def halts(st, t):
        u = soft(0.0, 0.5, t)
        st.turn('frame', x=TILT * (1 - u) ** 1.5)
        for axle in ('axleL', 'axleR'): st.turn(axle, x=-TILT * (1 - u) ** 1.5)
        st.shift('stores', z=-0.55 * (1 - soft(0.2, 1.2, t)))
        if t < 0.45:
            for rope in ('ropeL', 'ropeR'): st.shift(rope, y=-AWAY, z=DEEP - 1.6 * soft(0.0, 0.45, t))
        hide(st, 'case')
        box, arms = (Vector((1.24, 2.00, 0.46)), Vector((0.1, 0.0, -1)).normalized()), cradled(at_crate())
        if t < 2.05: st.carry('shell', (0, 0, -2.0), UNDER, UP)
        else:
            v, w_ = soft(2.20, 2.60, t), soft(2.70, 3.30, t)
            here = cradled(where(third_settles, t))
            a1 = (box[0].lerp(here[0], v), (box[1] * (1 - v) + here[1] * v + Vector((0.02, 0.01, 0))).normalized())
            st.carry('shell', (0, 0, -2.0), *a1)
    def climbs(s, start, end):
        there = 1.80 if s > 0 else 2.15  # the one on the left is off the ground before the third comes by with the chest
        return [(0.0, start), *going([(x * s * k, y * k) for x, y in ((0.52, -2.24), (1.26, -1.5), (1.32, 0.55), (1.22, 1.08), (0.84, 1.28), (0.53, 1.18))], 0.35, there, K, last=6 * s), (there + 0.4, seated(s, lean=24, sink=0.26, R=KNEE['R'](), L=KNEE['L']())), (there + 0.75, seated(s, R=KNEE['R'](), L=KNEE['L']())), (LASTS, end)]
    c0 = lifts(0)
    third_settles = [(0.0, c0), (0.5, c0.but(hips=(22, 0, 0), trunk=(26, 0, 0), sink=0.18, feet=((0.12, 0.05, 10), (0.12, -0.12, 14)), lift=(0, 0), pitch=(0, 0))), *going([(x * k, y * k) for x, y in ((0.30, 3.72), (0.55, 3.2), (0.80, 2.3), CRATE[:2])], 0.80, 1.90, K, last=CRATE[2]), (2.20, bent.but(**HOLD)), (2.62, at_crate(hips=(0, 0, 0), sink=0.04, **HOLD)), *((t, p.but(**HOLD)) for t, p in got), (LASTS, ready[2])]
    stage.clip('settle', LASTS, halts, (climbs(1, hauls(1, 0.45)(0), ready[0].but(R=lambda t: wheel_hand(t, 0))), climbs(-1, hauls(-1, 0.0)(0), ready[1]),
               third_settles), fps=15, cyclic=False)

    # --- Struck, and broken
    def shaken(st, t):
        still(st, 0)
        st.carry('shell', (0, 0, -2.0), *cradled(where(struck, t)))
        u = math.exp(-t * 9)
        st.turn('frame', x=-2.0 * math.sin(t * 24) * u, y=2.2 * math.sin(t * 19) * u)
    def cowers(rest, s):
        hurt = rest.but(trunk=(30, -10 * s, 0), look=(18, 10 * s, 0), R=_lower(Free((-0.150, 1.480, 0.220), (-0.2, -0.9, 0.2) if s > 0 else (-0.7, -0.5, -0.1), (10, 6, 30))), L=_lower(Free((0.150, 1.500, 0.220), (0.7, -0.45, -0.1) if s > 0 else (0.2, -0.9, 0.2), (10, 6, 30))))
        return [(0.0, rest), (0.11, hurt), (0.24, hurt), (0.5, rest)]
    winces = ready[2].but(hips=(8, -3, 1), trunk=(18, -4, 3), look=(18, 18, -6), sink=0.12, ahead=-0.04)
    struck = [(0.0, ready[2]), (0.11, winces), (0.22, winces), (0.5, ready[2])]
    stage.clip('hit', 0.5, shaken, (cowers(ready[0].but(R=lambda t: wheel_hand(t, 0)), 1), cowers(ready[1], -1), struck), fps=30)
    def breaks(st, t):
        u, v = soft(0.04, 0.40, t), soft(0.06, 0.90, t)
        bounce = math.exp(-max(0, t - 0.40) * 7) * abs(math.sin(max(0, t - 0.40) * 16))
        st.turn('frame', y=-25 * u + 5 * bounce, x=5 * u - 2 * bounce, z=-8 * u)
        st.shift('frame', z=-0.30 * u + 0.05 * bounce, x=-0.06 * u, y=0.10 * u)
        fall = soft(0.45, 1.10, t)
        st.turn('axleR', x=120 * v, y=25 * u - 78 * fall, z=10 * v)
        st.shift('axleR', x=-0.42 * v - 0.12 * fall, y=-0.75 * v, z=0.05 * u + 0.15 * math.sin(math.pi * v) - 0.20 * fall)
        st.turn('gun', x=-9 * soft(0.15, 0.5, t), z=6 * soft(0.2, 0.5, t))
        slides(st, 0.45 * soft(0.1, 0.5, t))
        hide(st, 'case')
        at, way_ = cradled(loader())
        d = soft(0.10, 0.60, t) ** 1.6
        st.carry('shell', (0, 0, -2.0), at.lerp(Vector((0.72, 1.45, 0.05)), d), (way_ * (1 - d) + Vector((0.8, -0.6, 0.02)) * d).normalized())
    thrown = [falling(waiting(P(0.98, 1.06, -30), 0), 0), falling(waiting(P(-0.98, 1.02, 30), 1), 1), falling(ready[2], 2)]
    for j in (0, 1): thrown[j] = [(0.0, ready[j])] + [(t, p) for t, p in thrown[j][1:]]
    stage.clip('die', 1.2, breaks, tuple(thrown), fps=30, cyclic=False)

    def quiet(st, t): hide(st, 'shell', 'case')
    stage.clip('rest', 7.0, quiet, (sitting(P(1.36, 0.50, 40), 0), sitting(P(-1.34, 0.72, -35), 1), sitting(P(0.52, 1.95, -25), 2)), fps=10)


def _lower(hand, by=0.35):
    """The same hand of somebody who sits"""
    from stage import Free
    return Free((hand.at[0], hand.at[1] - by, hand.at[2]), hand.pole, hand.wrist) if isinstance(hand, Free) else hand

"""
How a muzzle loader is served, for cannon.py and its variants: three men wait, give fire, run the gun up again after its recoil, sponge, load, ram, prime; haul it over land by drag ropes; are struck, fall and rest.
All places in the metres of the gun, around its axle, until P() takes them to the stage.
"""
import math
from mathutils import Matrix, Vector

CREW = 3
TOUCH = {**{(rope, part): 'the loop of the drag rope is worn over the shoulder, its end hangs down' for rope in ('ropeL', 'ropeR') for part in ('trunk', 'legs', 'head', 'arms')}, ('charge', 'trunk'): 'the cartridge comes out of the pouch at his side', ('charge', 'legs'): 'the same'}  # contacts that are meant, for mtest.py
PICTURE = ((1536, 768), [(0, 0, 768), (768, 0, 384), (1152, 0, 384), (768, 384, 384)])
SKIN, FAR_MAN = 1900, 560
RECOIL = 0.85
FIRE = 0.50  # the second of the attack in which the game lets the shot go


def crew_of(nation, k):
    from crews import musket_age
    return musket_age(nation, k)


def clips(stage):
    from cannon import AWAY, DEEP, GAUGE, LINSTOCK, LONG, MUZZLE, SPIKE, STAFF, TRUNNION, VENT, WHEEL, bore
    from moves import CHEST, HIP, LOOSE, SHADE, breathing, cycle, falling, flinching, gait, going, sitting, waiting
    from stage import Free, On, Pose, smooth, where
    unit = stage.unit
    k, K = stage.k, unit.MAN / 0.65
    def soft(a, b, t): return smooth(min(1, max(0, (t - a) / (b - a))))
    def P(x, y, turn=0): return (x * k, y * k, turn)
    def along_(keys, t):
        """A value between keys (second, number or Vector), softly"""
        for (t0, a), (t1, b) in zip(keys, keys[1:]):
            if t <= t1:
                u = smooth(min(1, max(0, (t - t0) / (t1 - t0))))
                return a + (b - a) * u
        return keys[-1][1]

    def own(pose, x, ahead, up): return (pose.place(K) @ Vector((x, -ahead, up))) / k  # a place as somebody has it, in the metres of the gun
    aim = (bore(unit.ELEVATED) @ Vector((0, 0, 1)) - bore(unit.ELEVATED) @ Vector((0, 0, 0))).normalized()
    mouth = bore(unit.ELEVATED) @ Vector((0, 0, MUZZLE))
    vent = bore(unit.ELEVATED) @ Vector((0, 0.19, VENT + 0.055))
    UP = Vector((0, 0, 1))

    A, B, C = P(-1.50, -1.10, 5), P(1.46, -1.00, -10), P(1.54, 0.74, -84)

    # Hands on the tools, wherever those are
    def staff(q, knuckles=(0, -1, 0), pole=(-0.5, -0.4, -0.3)): return On('rammer', (STAFF.x, STAFF.y, q), (0, 0, 1), knuckles, pole)
    def match(q, knuckles=(-1, 0, 0), pole=(-0.5, -0.4, -0.3)): return On('linstock', (LINSTOCK.x, LINSTOCK.y, q), (0, 0, 1), knuckles, pole)
    EARS = dict(R=Free((-0.150, 1.585, 0.030), (-0.9, -0.2, 0.1), (10, 0, 50)), L=Free((0.150, 1.585, 0.030), (0.9, -0.2, 0.1), (10, 0, 50)))
    def packed(st):
        """Nothing on the road that lies on the ground: ropes out, or under it"""
        for rope in ('ropeL', 'ropeR'): st.shift(rope, y=-AWAY, z=DEEP)
        st.shift('stores', z=-3.0)

    # --- Waiting, loaded and primed
    def still(st, t):
        st.turn('rammer', y=0.6 * math.sin(2 * math.pi * t / 6), x=0.5 * math.sin(2 * math.pi * t / 4))
        st.turn('linstock', x=1.0 * math.sin(2 * math.pi * t / 6 + 1))
    a = breathing(A, 0, 12.0, [(0, (4, 10, 0), 0), (2.6, (2, -34, 0), 0.5), (5.4, (10, 26, 0), 0.3), (7.6, (2, 4, 0), -0.1), (10.0, (5, 14, 0), 0.1)], lambda b, t: dict(R=staff(1.50), L=HIP['L'](b) if t < 5 or t > 9.8 else LOOSE['L'](0.02, b)))
    b = breathing(B, 1, 12.0, [(0, (3, -8, 0), 0), (1.8, (6, -36, 0), 0.5), (4.4, (0, 30, 0), 0.1), (8.0, (12, 4, 0), 0.4), (10.2, (3, -10, 0), 0.0)], lambda b, t: dict(R=HIP['R'](b) if t < 4.0 or t > 9.0 else SHADE['R'](), L=LOOSE['L'](0.0, b) if t < 8 or t > 10 else HIP['L'](b)))
    c = breathing(C, 0, 12.0, [(0, (4, -6, 0), 0), (3.2, (2, -44, 0), 0.4), (6.0, (14, 8, 0), 0.2), (9.2, (3, -16, 0), 0.0)], lambda b, t: dict(R=match(1.10), L=HIP['L'](b) if t < 3.0 or t > 8.6 else CHEST['L'](b)))
    ready = (a[0][1], b[0][1], c[0][1])
    stage.stand(*ready)
    stage.clip('idle', 12.0, still, (a, b, c), fps=10)

    # --- Fire: the match goes to the vent, the gun leaps back on its wheels
    def back(t):  # how far it has run
        u = (t - FIRE) / 0.40
        return 0.0 if u <= 0 else RECOIL * (1 - (1 - min(1, u)) ** 2.6)
    def rolled(st, s, tail=0.0, hop=0.0):
        st.shift('frame', y=s, z=hop)
        st.turn('frame', x=tail)
        for axle in ('axleL', 'axleR'): st.turn(axle, x=-math.degrees(s / WHEEL) - tail)
    held = Vector((1.07, 0.70, 1.36))  # where the corporal's hand is as he reaches over the wheel
    dip = (Vector(vent) - held).normalized()
    def raised_(t): return soft(0.03, 0.24, t) * (1 - soft(0.72, 0.90, t))   # drawn up through the hand, until only its end is in the fist
    def tipped(t): return soft(0.18, 0.42, t) * (1 - soft(0.56, 0.76, t))    # and then over the wheel to the vent
    def in_fist(t): return 1.10 + (0.12 - 1.10) * raised_(t)
    def lights(st, t):
        u = tipped(t)
        way = (UP * (1 - u) + dip * u).normalized()
        grip = (LINSTOCK + UP * 1.10).lerp(held + Vector((0.12, 0.05, 0.10)) * soft(FIRE, 0.56, t), u)
        st.carry('linstock', LINSTOCK, grip - way * in_fist(t), way)
    def shot(st, t):
        u = max(0.0, t - FIRE)
        kick = math.exp(-u * 11) * (u > 0)
        rolled(st, back(t), tail=-2.2 * math.sin(min(1, u / 0.16) * math.pi) * (u < 0.16), hop=0.035 * abs(math.sin(u * 17)) * math.exp(-u * 8))
        st.turn('tube', x=1.6 * math.sin(u * 40) * kick)
        lights(st, t)
    def reach(t): return match(in_fist(t), (-1, 0, -0.1) if tipped(t) < 0.3 else (-0.3, 0.0, 1))
    lean = ready[2].but(hips=(8, -10, 0), trunk=(18, -14, 0), look=(-4, 10, 0), sink=0.08, ahead=0.06, feet=((0.13, -0.18, 30), (0.12, 0.26, 6)), R=reach, L=Free((0.160, 1.590, 0.040), (0.9, -0.2, 0.1), (10, 0, 50)))
    recoils = lean.but(hips=(-2, -16, 0), trunk=(4, -24, 4), look=(10, -30, 6), ahead=-0.03)
    after = [waiting(p, j, 0, 0.2, (4, (-20, 24, -30)[j], 0)) for j, p in enumerate((A, B, C))]
    after[0], after[1], after[2] = after[0].but(R=staff(1.50), L=LOOSE['L'](0.05)), after[1].but(R=LOOSE['R'](0.04), L=LOOSE['L'](-0.02)), after[2].but(R=reach, L=LOOSE['L'](0.05))
    away = [ready[0].but(hips=(4, 14, 0), trunk=(12, 16, 4), look=(10, 20, 4), sink=0.06, R=staff(1.50), L=EARS['L']), ready[1].but(hips=(6, -12, 0), trunk=(14, -14, -4), look=(12, -18, -4), sink=0.08, **EARS)]
    stage.clip('attack', 0.9, shot, ([(0, ready[0]), (0.34, away[0]), (0.62, away[0]), (0.9, after[0])], [(0, ready[1]), (0.34, away[1]), (0.64, away[1]), (0.9, after[1])], [(0, ready[2].but(R=reach)), (0.36, lean), (0.52, lean), (0.62, recoils), (0.9, after[2])]), fps=30, cyclic=False)

    # --- Served again, in nine seconds and a half
    SECONDS = 9.5
    HEAVE, HOME = 1.15, 2.60
    def up(t):  # the gun is run up in two heaves
        x = min(1, max(0, (t - HEAVE) / (HOME - HEAVE)))
        return RECOIL * (1 - (x - 0.10 * math.sin(4 * math.pi * x) / 1.0 * 0.6))
    # Where the men are then
    WA, WB = (-1.20, 0.98), (1.24, 0.98)       # beside the wheels, from behind, when the gun is home
    D = (0.40, 3.28)                            # at the trail
    S, L, V = (-0.70, -2.02), (0.74, -1.84), (0.66, 1.46)
    PLANTED = Vector((1.76, 1.48, -0.05))       # where the corporal sticks his linstock into the ground meanwhile
    # The staff: upright in the hand, or along the bore
    def lies(d, turned=0.0, aside=0.0, lift=0.0):
        """(foot, way) of the staff before the muzzle. [turned] 0: the sponge [d] deep inside, 1: the rammer. In between it swings over its middle."""
        if turned <= 0: return mouth + aim * (LONG - d), -aim
        if turned >= 1: return mouth - aim * d, aim
        middle = mouth + aim * (LONG / 2 - d) + Vector((aside, 0, lift)) * math.sin(math.pi * turned)
        r = math.pi * turned
        way = -aim * math.cos(r) + UP * math.sin(r)
        return middle - way * LONG / 2, way
    IN, OUT = 1.72, -0.10
    sponge = [(3.85, OUT), (4.28, IN), (4.42, IN - 0.28), (4.56, IN), (4.95, OUT)]
    ram = [(5.85, OUT), (6.45, IN - 0.10), (6.62, IN - 0.45), (6.80, IN - 0.10), (6.98, IN - 0.45), (7.16, IN - 0.10), (7.60, OUT)]
    def staff_at(t):
        post = (STAFF, UP)
        def between(a, b, u, lift=0.0):
            way = (a[1] * (1 - u) + b[1] * u).normalized()
            return a[0].lerp(b[0], u) + UP * lift * math.sin(math.pi * u), way
        def carried(t):
            bent = soft(0.9, 1.2, t) * (1 - soft(HOME, HOME + 0.25, t))  # held away from himself while he leans into the wheel
            return own(where(first, t), -0.315 - 0.095 * bent, 0.190 + 0.30 * bent, 0.09), (UP + Vector((0.03, 0.02 - 0.10 * bent, 0))).normalized()
        if t < 3.45: return carried(t)
        if t < 3.85:
            # Held before him first, and only then laid over, or it would go through his head
            (f0, w0), (f1, w1) = carried(t), lies(OUT)
            u = soft(3.55, 3.85, t)
            way = (w0 * (1 - u) + w1 * u).normalized()
            return (f0 + w0 * LONG / 2).lerp(f1 + w1 * LONG / 2, soft(3.45, 3.70, t)) - way * LONG / 2, way
        if t < 4.95: return lies(along_(sponge, t))
        if t < 5.75: return lies(OUT, soft(4.95, 5.75, t), -0.26, 0.10)
        if t < 7.60: return lies(along_(ram, t) if t > 5.85 else OUT, 1)
        return between(lies(OUT, 1), carried(t), soft(7.60, 7.92, t), 0.10) if t < 8.80 else between(carried(8.80), post, soft(8.80, 9.20, t))
    def along_staff(t, side):
        """How far from its foot each hand holds the staff"""
        if t < 3.45: return 1.50 if side == 'R' else 1.05
        foot, way = staff_at(t)
        if t < 3.85: return along_([(3.45, 1.50 if side == 'R' else 1.05), (3.85, 1.20 if side == 'R' else 1.72)], t)
        if 4.95 < t < 5.75:
            a, b = along_staff(4.95, side), along_staff(5.7501, side)
            return a + (b - a) * soft(4.95, 5.75, t)
        if t > 7.60: return along_([(7.60, along_staff(7.60, side)), (7.92, 1.50 if side == 'R' else 1.05), (8.45, 1.28 if side == 'R' else 1.05), (8.80, 1.28 if side == 'R' else 1.05), (9.20, 1.50 if side == 'R' else 1.05)], t)
        d = along_(sponge, t) if t <= 4.95 else along_(ram, t)
        u = min(1, max(0, d / IN))
        y = (-2.30 + 0.62 * u) if side == 'R' else (-1.78 + 0.34 * u)
        return min(LONG - 0.08, max(0.08, (y - foot.y) / way.y))
    def on_staff(side):
        def hold(t):
            q = along_staff(t, side)
            turned_ = soft(3.45, 3.85, t) * (1 - soft(7.6, 7.92, t))
            return staff(q, (turned_, -(1 - turned_), 0.001), (-0.5, -0.4, -0.3) if side == 'R' else (0.5, -0.4, -0.3))
        return hold
    # The cartridge: from the pouch to the muzzle, and down the bore before the rammer
    def charge_at(t):
        if t < 4.55 or t > 7.3: return Vector((0, 0, -3.0)), aim
        pouch, before = Vector((0.92, -1.72, 1.06)), mouth + aim * 0.24
        keys = [(4.55, pouch), (4.95, Vector((0.50, -1.80, 1.34))), (5.30, before), (5.62, mouth - aim * 0.10)]
        at = along_(keys, t)
        if t > 5.85: at = mouth - aim * max(0.10, along_(ram, t) + 0.17 if t < 6.46 else IN + 0.07)
        return at, (Vector((-0.5, 0, 1)).normalized() * (1 - soft(4.6, 5.2, t)) + aim * soft(4.6, 5.2, t)).normalized()
    def serve(st, t):
        s = up(t) if t > 0 else RECOIL
        rolled(st, s, tail=1.2 * math.sin(math.pi * min(1, max(0, (t - HEAVE) / (HOME - HEAVE)))) ** 2)
        st.carry('rammer', STAFF, *staff_at(t))
        st.carry('charge', (0, 0, -2.0), *charge_at(t))
        # The linstock stands in the ground until he is back
        if t < 0.35: at, way = LINSTOCK.lerp(PLANTED, soft(0.03, 0.35, t)), UP
        elif t < 8.30: at, way = PLANTED, Vector((0.04, 0.03, 1)).normalized()
        elif t < 9.05: at, way = PLANTED.lerp(own(where(third, t), -0.20, 0.27, 0.03), soft(8.30, 8.50, t)), UP
        else: at, way = own(where(third, t), -0.20, 0.27, 0.03).lerp(LINSTOCK, soft(9.05, 9.35, t)), UP
        st.carry('linstock', LINSTOCK, at, way)
    def on_wheel(side, s, at0=62.0):
        """The inner hand pushes the rim from behind over the top, as it turns under it"""
        def hold(t):
            rest = math.radians(at0 - math.degrees(RECOIL / WHEEL))
            g = (s * GAUGE, math.sin(rest) * 0.735, WHEEL + math.cos(rest) * 0.735)
            n = (0, math.sin(rest), math.cos(rest))
            return On('axleL' if s > 0 else 'axleR', g, (1, 0, 0), (0, -math.cos(rest) + 0.4 * math.sin(rest), math.sin(rest) + 0.4 * math.cos(rest)), ((0.6 if side == 'L' else -0.6), -0.4, -0.35))
        return hold
    def heaving(w, turn, hands, side):
        out = []
        for i in range(13):
            t = HEAVE + (HOME - HEAVE) * i / 12
            strain = math.sin(2 * math.pi * i / 12) ** 2
            g = gait(P(w[0], w[1] + up(t), turn), 0.25 * side + i / 12, 0.95, lean=24 + 10 * strain, back=0.14, low=0.10, hips=0.45, sway=2, **hands)
            out.append((t, g))
        return out
    HEAD = dict(look=(-6, 0, 0))
    run = lambda way, t0, t1, **how: going([(x * k, y * k) for x, y in way], t0, t1, K, **how)
    start = lambda p, turn, **how: p.but(trunk=(10, 0, 0), sink=0.05, **how)
    # The first: runs to his wheel, pushes, then sponge and rammer
    at_wheel = lambda w, turn, hands: Pose(at=P(w[0], w[1] + RECOIL, turn), hips=(8, 0, 0), trunk=(16, 0, 0), look=(-10, 0, 0), sink=0.08, feet=((0.12, 0.20, 8), (0.12, -0.18, 14)), **hands)
    hands0 = dict(R=on_staff('R'), L=on_wheel('L', -1))
    def at_mouth(t, d, **more):
        u = min(1, max(0, d / IN))
        return (t, Pose(at=P(S[0], S[1] + 0.14 * u, 78 + 6 * u), hips=(6, 4, -5 * u), trunk=(12 + 8 * u, 10 * u, -14 * u), look=(6, 14, 4 * u), sink=0.06 + 0.06 * u, aside=0.02 + 0.10 * u, feet=((0.20, 0.06, 18), (0.24 + 0.05 * u, 0.02, 26)), R=on_staff('R'), L=on_staff('L')).but(**more))
    first = [(0.0, after[0].but(R=on_staff('R'))), *run([(-1.50, -1.10), (-1.50, -0.2), (WA[0], WA[1] + RECOIL)], 0.20, 1.00, R=on_staff('R'), last=-2), (HEAVE, at_wheel(WA, -2, hands0)), *heaving(WA, -2, hands0, 0)[1:],
             *run([(WA[0], WA[1]), (-1.26, -0.8), (-0.60, -1.48), S], HOME + 0.10, 3.42, R=on_staff('R'), last=78),
             *(at_mouth(t, d) for t, d in sponge), at_mouth(5.35, 0, hips=(-4, 0, 0), trunk=(-6, 0, 0), look=(-14, 0, 0), sink=0.04, L=Free((0.20, 1.20, 0.30), (0.6, -0.4, -0.3), (0, 6, 20))), at_mouth(5.75, 0), *(at_mouth(t, d) for t, d in ram),
             *run([S, (-0.72, -1.50), (-1.15, -1.02), (-1.50, -1.10)], 7.95, 8.80, R=on_staff('R'), last=5), (SECONDS, ready[0].but(R=on_staff('R')))]
    # The second: the other wheel, then the cartridge
    hands1 = dict(R=on_wheel('R', 1), L=Free((0.230, 1.060, 0.200), (0.5, -0.1, -0.5), (0, 6, 20)))
    bag = lambda t: On('charge', (0.02, 0.0, -1.99), (0, 0, 1), (-1, 0, 0), (-0.5, -0.4, -0.3))
    by_gun = lambda **how: Pose(at=P(L[0], L[1], -72), trunk=(6, 0, 0), look=(8, 6, 0), sink=0.04, feet=((0.13, 0.10, 14), (0.13, -0.06, 24))).but(**how)
    second = [(0.0, after[1]), *run([(1.46, -1.00), (1.46, -0.2), (WB[0], WB[1] + RECOIL)], 0.36, 1.03, last=2), (HEAVE, at_wheel(WB, 2, hands1)), *heaving(WB, 2, hands1, 1)[1:],
              *run([(WB[0], WB[1]), (1.48, 0.3), (1.44, -0.8), (1.15, -1.6), L], HOME + 0.10, 3.55, last=-72), (3.9, by_gun(look=(10, 20, 0), R=HIP['R']())), (4.30, by_gun(look=(26, -16, 0), trunk=(10, -8, 0), R=Free((0.120, 1.020, 0.170), (-0.6, -0.4, -0.3), (20, 6, 30)), L=Free((0.270, 1.000, 0.030), (0.9, 0.05, -0.5), (-20, 10, -30)))),
              (4.60, by_gun(look=(26, -14, 0), trunk=(12, -8, 0), R=bag)), (4.95, by_gun(R=bag, L=CHEST['L']())), (5.30, by_gun(hips=(6, 0, 0), trunk=(14, 8, 0), look=(10, 10, 0), sink=0.06, ahead=0.04, R=bag, L=Free((0.10, 1.10, 0.36), (0.6, -0.4, -0.3), (0, 6, 30)))),
              (5.62, by_gun(hips=(8, 4, 0), trunk=(16, 14, 0), look=(10, 10, 0), sink=0.07, ahead=0.07, R=bag, L=LOOSE['L']())), (5.95, by_gun(R=CHEST['R'](), L=LOOSE['L']())), (6.9, by_gun(look=(6, 16, 0), R=HIP['R'](1), L=LOOSE['L'](0.02))),
              *run([L, (1.25, -1.45), (1.46, -1.00)], 7.55, 8.5, last=-10), (SECONDS, ready[1])]
    # The corporal: the trail, then his thumb on the vent, the priming, and the match again
    spike = lambda u, x=0.0: (SPIKE[0].lerp(SPIKE[1], u) + Vector((x, 0, 0)))
    sway_ = (SPIKE[1] - SPIKE[0]).normalized()
    grips = dict(R=On('frame', tuple(spike(0.80)), tuple(-sway_), (0, 0.3, 1), (-0.6, -0.4, -0.3)), L=On('frame', tuple(spike(0.97)), tuple(-sway_), (0, 0.3, 1), (0.6, -0.4, -0.3)))
    def shoving():
        out = []
        for i in range(13):
            t = HEAVE + (HOME - HEAVE) * i / 12
            strain = math.sin(2 * math.pi * i / 12) ** 2
            out.append((t, gait(P(D[0], D[1] + up(t), -8), 0.1 + i / 12, 0.95, lean=34 + 8 * strain, back=0.20, low=0.14, hips=0.5, sway=2, **grips)))
        return out
    on_vent = On('tube', tuple(Vector(vent) + Vector((0.030, 0.045, 0.035))), (0.9, 0.35, 0.0), (-0.35, -0.9, 0.25), (0.6, -0.4, -0.2))
    primes = On('tube', tuple(Vector(vent) + Vector((0.0, 0.05, 0.085))), (0.35, 0.2, 1), (-0.6, -0.7, 0.0), (-0.6, -0.4, -0.2))
    tends = lambda **how: Pose(at=P(V[0], V[1], -32), hips=(10, 0, 0), trunk=(22, 0, 0), look=(6, 0, 0), sink=0.08, feet=((0.12, -0.14, 22), (0.13, 0.16, 8)), R=HIP['R'](), L=on_vent).but(**how)
    third = [(0.0, after[2].but(R=match(1.10))), (0.30, Pose(at=P(1.62, 1.00, -100), trunk=(8, 0, 0), sink=0.05, R=match(1.08))), *run([(1.62, 1.00), (1.50, 1.8), (0.98, 2.9), (D[0], D[1] + RECOIL + 0.15), (D[0], D[1] + RECOIL)], 0.38, 1.02, last=-8), (HEAVE, Pose(at=P(D[0], D[1] + RECOIL, -8), hips=(18, 0, 0), trunk=(24, 0, 0), look=(-14, 0, 0), sink=0.14, feet=((0.12, 0.10, 8), (0.12, -0.24, 14)), **grips)), *shoving()[1:],
             *run([D, (0.78, 2.1), V], HOME + 0.12, 3.30, last=-32), (3.60, tends()), (4.9, tends(look=(-10, -14, 0), trunk=(20, 0, 0))), (6.0, tends(look=(4, 4, 0))), (7.16, tends(look=(-8, -10, 0))),
             (7.55, tends(R=primes, L=HIP['L'](), trunk=(26, -8, 0), look=(12, 0, 0))), (7.85, tends(R=primes, L=HIP['L'](), trunk=(25, -6, 0), look=(12, 0, 0))), *run([V, (1.05, 1.80), (1.58, 1.87)], 7.95, 8.34, last=60), (8.50, Pose(at=P(1.58, 1.87, 60), trunk=(6, 0, 0), sink=0.05, R=match(1.10))), *run([(1.58, 1.87), (1.72, 1.3), (1.54, 0.74)], 8.58, 9.05, R=match(1.10), last=-84), (9.35, ready[2]), (SECONDS, ready[2])]
    stage.clip('reload', SECONDS, serve, (first, second, third), fps=15, cyclic=False)

    # --- On the road: two in the ropes, the corporal lifts the trail by the handspike
    STRIDE, LAPS, TILT = 1.50, 0.74, 4.5
    way = STRIDE * K / k
    def shouldered(pose):
        """The staff as its man carries it on the road: over the right shoulder, the sponge behind him"""
        way = (pose.place(K).to_3x3() @ Vector((-0.04, 0.80, 0.60))).normalized()
        return own(pose, -0.215, 0.80, 1.07), way
    TIED = (Vector((0.43, 1.60, 0.62)), Vector((0, -0.935, 0.35)).normalized())
    def rolls(st, t):
        u = 2 * math.pi * t / LAPS
        nod = 0.25 * math.sin(2 * u)
        st.turn('frame', x=TILT + nod)
        st.shift('frame', z=0.008 * math.sin(2 * u + 0.8))
        for axle in ('axleL', 'axleR'): st.turn(axle, x=math.degrees(way * t / LAPS / WHEEL) - TILT - nod)
        packed(st)
        st.carry('rammer', STAFF, *shouldered(pulls(-1, 0.0)(t / LAPS)))
        st.carry('linstock', LINSTOCK, TIED[0] + UP * 0.08, TIED[1] - UP * 0.07)
    def pulls(s, shift):
        def make(u):
            return gait((s * 0.52 * k, -2.42 * k, 0), u + shift, STRIDE, lean=27, back=0.17, low=0.09, hips=0.45, sway=4, look=-4,
                        R=staff(0.42, (-0.3, -0.5, 1), (-0.7, -0.3, -0.3)) if s < 0 else Free((-0.150, 1.050, 0.280), (-0.6, -0.5, -0.2), (0, 4, 20)), L=Free((0.150 if s < 0 else 0.030, 1.050 if s < 0 else 1.230, 0.280), (0.6, -0.5, -0.2), (0, 4, 20)))
        return make
    bar = lambda u, side, x: On('frame', tuple(spike(u)), (x, 0.0, 0.0), (0, 0.2, 1), ((0.6 if side == 'L' else -0.6), -0.3, -0.35))
    def lifts(u): return gait(P(0.0, 3.29, 0), u + 0.5, STRIDE, lean=10, back=0.04, low=0.07, hips=0.5, look=2, R=On('frame', tuple(spike(0.90)), tuple(-sway_), (0.3, 0, 1), (-0.6, -0.3, -0.3)), L=On('frame', tuple(spike(0.99)), tuple(-sway_), (-0.3, 0, 1), (0.6, -0.3, -0.3)))
    stage.clip('walk', LAPS, rolls, (cycle(LAPS, 30, pulls(-1, 0.0)), cycle(LAPS, 30, pulls(1, 0.45)), cycle(LAPS, 30, lifts)), fps=30)

    # Halted: the trail comes down, ropes off, each to his post
    LASTS = 3.4
    def halts(st, t):
        u = soft(0.0, 0.5, t)
        st.turn('frame', x=TILT * (1 - u) ** 1.5)
        for axle in ('axleL', 'axleR'): st.turn(axle, x=-TILT * (1 - u) ** 1.5)
        st.shift('stores', z=-0.60 * (1 - soft(0.2, 1.3, t)))
        if t < 0.45:
            for rope in ('ropeL', 'ropeR'): st.shift(rope, y=-AWAY, z=DEEP - 1.6 * soft(0.0, 0.45, t))
        # The staff comes off the shoulder as he walks back, the linstock off its hooks; both are set down where they are needed
        here = where(settle[0], t)
        (f0, w0), f1 = shouldered(here), own(here, -0.285, 0.190, 0.09)
        v, w_ = soft(0.10, 0.60, t), soft(2.05, 2.35, t)
        way = (w0 * (1 - v) + UP * v).normalized()
        out = own(here, -0.16, 0.10, 0) - own(here, 0, 0, 0)  # clear of his arm as it comes down
        st.carry('rammer', STAFF, (f0.lerp(f1, v) + out * math.sin(math.pi * v)).lerp(STAFF, w_), way)
        foot, lying = TIED
        v, w_ = soft(1.45, 1.80, t), soft(2.35, 2.60, t)
        st.carry('linstock', LINSTOCK, (foot + UP * 0.10 * (1 - u)).lerp(own(where(settle[2], t), -0.20, 0.27, 0.05), v).lerp(LINSTOCK, w_) + (UP * 0.60 + Vector((0.25, 0, 0))) * math.sin(math.pi * v), (lying * (1 - v) + UP * v).normalized())
    a0, b0, c0 = pulls(-1, 0.0)(0), pulls(1, 0.45)(0), lifts(0)
    grab = lambda q, t0: lambda t: staff(q) if t >= t0 else staff(1.45, (0, -1, 0.3))
    def off_shoulder(t):
        u = soft(0.10, 0.60, t)
        return staff(along_([(0.10, 0.42), (0.60, 1.18), (1.90, 1.18), (2.35, 1.50)], t), (-0.3 * (1 - u), -0.5 - 0.5 * u, 1 - 0.9 * u), (-0.7 + 0.2 * u, -0.3, -0.3))
    settle = ([(0.0, a0), (0.30, a0.but(R=off_shoulder)), *run([(-0.52, -2.42), (-1.00, -2.05), (-1.28, -1.55), (-1.50, -1.10)], 0.35, 1.75, R=off_shoulder, last=5), (2.35, ready[0].but(R=off_shoulder)), (LASTS, ready[0])],
              [(0.0, b0), *run([(0.52, -2.42), (1.10, -1.9), (1.46, -1.02)], 0.40, 1.55, last=-10), (2.3, waiting(B, 1, 1, 0.4, (4, -20, 0), R=LOOSE['R'](), L=LOOSE['L']())), (LASTS, ready[1])],
              [(0.0, c0), (0.5, c0.but(hips=(20, 0, 0), trunk=(24, 0, 0), sink=0.16, feet=((0.12, 0.05, 10), (0.12, -0.12, 14)), lift=(0, 0), pitch=(0, 0))), *run([(0.12, 3.42), (0.80, 3.0), (1.40, 1.30)], 0.75, 1.55, last=-80), (1.80, Pose(at=P(1.50, 1.20, -84), trunk=(6, 0, 0), look=(10, 0, 0), sink=0.05, R=match(1.10, (-1, 0, 0.2)))), (2.35, Pose(at=C, trunk=(4, 0, 0), sink=0.04, R=match(1.10))), (2.60, ready[2].but(R=match(1.10))), (LASTS, ready[2])])
    stage.clip('settle', LASTS, halts, settle, fps=15, cyclic=False)

    # --- Struck, and broken: a wheel goes, the gun lies on its axle
    def shaken(st, t):
        u = math.exp(-t * 9)
        st.turn('frame', x=-2.6 * math.sin(t * 24) * u, y=2.6 * math.sin(t * 19) * u)
        still(st, 0)
    hurt = [flinching(r, s) for r, s in zip(ready, (1, -1, 1))]
    hurt[0] = [(t, p.but(R=staff(1.50))) for t, p in hurt[0]]
    hurt[2] = [(t, p.but(R=match(1.10))) for t, p in hurt[2]]
    stage.clip('hit', 0.5, shaken, tuple(hurt), fps=30)
    def breaks(st, t):
        u, v = soft(0.04, 0.40, t), soft(0.06, 0.90, t)
        bounce = math.exp(-max(0, t - 0.40) * 7) * abs(math.sin(max(0, t - 0.40) * 16))
        tip = -26 * u + 5 * bounce
        st.turn('frame', y=tip, x=6 * u - 2 * bounce, z=-7 * u)
        st.shift('frame', z=-0.33 * u + 0.05 * bounce, x=-0.06 * u, y=0.12 * u)
        # The wheel rolls off and falls over
        fall = soft(0.45, 1.10, t)
        st.turn('axleR', x=120 * v, y=26 * u - 78 * fall, z=10 * v)
        st.shift('axleR', x=-0.42 * v - 0.12 * fall, y=-0.75 * v, z=0.05 * u + 0.15 * math.sin(math.pi * v) - 0.22 * fall)
        st.turn('tube', x=-7 * soft(0.2, 0.5, t), z=5 * soft(0.2, 0.5, t))
        drop = soft(0.15, 0.75, t) ** 1.5
        st.carry('rammer', STAFF, STAFF + Vector((-0.35 * drop, -0.10 * drop, 0.07 * drop)), (-0.35 * drop, 1.0 * drop, 1.02 - drop))
        st.carry('linstock', LINSTOCK, LINSTOCK + Vector((0.20 * drop, 0.10, 0.03 * drop)), (0.9 * drop, 0.8 * drop, 1.02 - drop))
    stage.clip('die', 1.2, breaks, tuple(falling(r, j) for j, r in enumerate(ready)), fps=30, cyclic=False)

    def leans(st, t):
        st.carry('rammer', STAFF, (-1.28, -0.72, 0.0), (0.25, 0.42, 1.0))
        st.carry('linstock', LINSTOCK, (1.06, 0.95, 0.0), (-0.10, -0.50, 1.0))
    stage.clip('rest', 7.0, leans, (sitting(P(-1.58, 0.55, -30), 0), sitting(P(1.62, 0.10, 35), 1), sitting(P(0.95, 1.95, 62), 2)), fps=10)

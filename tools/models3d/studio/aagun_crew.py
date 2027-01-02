"""
How the Bofors is served, for aagun.py: two men sit beside it and turn cranks as if they rode a bicycle, the left one for height, the right one for direction; the third stands behind on the platform, drops clips of four
between the horns and fires with his foot. All of them turn with the gun. On the road the gun points backwards over the rear axle; two push and one pulls, and they are carried round when it swings to the front.
Places in the metres of the gun until P() takes them to the stage; those of the crew are in the axes of the platform, see RIDE.
"""
import math
import bpy
from mathutils import Matrix, Vector

CREW = 3
TOUCH = {}
PICTURE = ((1536, 768), [(0, 0, 768), (768, 0, 384), (1152, 0, 384), (768, 384, 384)])
SKIN, FAR_MAN = 1900, 560
RIDE = {k: ('mount', (0, 0, 0)) for k in range(CREW)}


def crew_of(nation, k):
    from crews import rifleman_1944
    return rifleman_1944(nation, k)


def clips(stage):
    from aagun import ARM, BAR, CLIP, CRANK, FLOOR, HORNS, LOADER, PUSH, RACK, SEAT, TRUNNION, UP as LIFT, WHEEL
    from moves import LOOSE, cycle, falling, gait, going, sitting
    from stage import At, Free, On, Pose, smooth, where
    unit = stage.unit
    k, K = stage.k, unit.MAN / 0.65
    UP = Vector((0, 0, 1))
    ON = FLOOR * k
    def soft(a, b, t): return smooth(min(1, max(0, (t - a) / (b - a))))
    def P(x, y, turn=0): return (x * k, y * k, turn)
    def turned(a): return Matrix.Rotation(math.radians(a), 3, 'Z')

    # --- What moves
    def laid(st, aside=0.0, up=0.0):
        st.turn('mount', z=aside)
        st.turn('gun', x=-up)
    def cranked(st, left=0.0, right=0.0):
        st.turn('crankL', x=-left)
        st.turn('crankR', x=-right)
    def clip_to(st, at, turn, tip=0.0):
        """The clip that is not in the gun: the middle of its foot, where its points look (degrees from -y), how far it is tipped up"""
        st.lay('next', Vector(at) + turned(turn) @ Matrix.Rotation(math.radians(-tip), 3, 'X') @ Vector((0, 0, CLIP / 2)), turned(turn) @ Matrix.Rotation(math.radians(-tip), 3, 'X'))
    def in_horns(st, up, over=0.0):
        """Where a clip stands in the gun, [over] above its seat"""
        bpy.context.view_layer.update()
        return st.rig.matrix_world.inverted() @ st.place('gun', HORNS + UP * over)

    # --- Who sits, and who stands
    def rides(s, lean=18.0, turn=0.0, look=(0, 0, 0), b=0, **how):
        """[s]: 1 on the left seat, -1 on the right one. Both hands on the crank: the outer one on the upper handle"""
        bone = 'crankL' if s > 0 else 'crankR'
        upper = On(bone, (s * (CRANK.x + 0.060), CRANK.y, CRANK.z + ARM), (1, 0, 0), (0, -1, 0.2), (0.6 * s, -0.6, -0.2))
        lower = On(bone, (s * (CRANK.x - 0.055), CRANK.y, CRANK.z - ARM), (1, 0, 0), (0, -1, 0.2), (-0.25 * s, -0.9, -0.2))
        outer, inner = ('L', 'R') if s > 0 else ('R', 'L')
        near, far = (0.050, 0.47, 2), (0.120, 0.52, 8)
        return Pose(at=P(s * SEAT.x, SEAT.y + 0.03, 0), up=ON, hips=(-4, 0, 0), trunk=(lean - 1.5 * b, turn, 0), look=look, sink=0.560, ahead=0.0, feet=(near, far) if s > 0 else (far, near), lift=(0.100, 0.100), pitch=(-14, -14), **{**{outer: upper, inner: lower}, **how})
    HOLD = dict(R=On('next', (0.0, 0.150, -2.0 - 0.020), (0, 0, 1), (-0.3, 0.8, 0), (-0.6, -0.5, -0.2)), L=On('next', (0.0, -0.030, -2.0 - CLIP / 2 - 0.012), (1, 0, 0), (0, 0, -1), (0.6, -0.5, -0.3)))
    STAND = (LOADER.x, LOADER.y, 14)
    def stands(lean=5.0, turn=0.0, look=(0, 0, 0), b=0, **how): return Pose(at=P(*STAND), up=ON, trunk=(lean - 2 * b, turn, 0), look=look, sink=0.030, feet=((0.120, 0.15, 10), (0.110, -0.05, 14)), **{**dict(hips=(2, 0, 0)), **HOLD, **how})
    def own(pose, x, ahead, up): return (pose.place(K) @ Vector((x, -ahead, up))) / k
    def at_chest(st, pose, sway=0.0):
        """In the axes of the stage: what he holds goes along with the platform"""
        bend = math.radians(pose.hips[0] + pose.trunk[0])
        at = own(pose, -0.02, 0.330 + 0.30 * math.sin(bend) + pose.ahead, 1.000 - 0.30 * (1 - math.cos(bend)) - pose.sink + 0.006 * sway)
        return _ride(st, at)
    def _ride(st, at):
        bpy.context.view_layer.update()
        return st.rig.matrix_world.inverted() @ st.place('mount', at)
    def heading(pose, aside): return pose.at[2] + aside

    # --- Waiting: they search the sky
    def sweep(t): return 15.0 * math.sin(2 * math.pi * t / 12.0), 27.0 + 7.0 * math.sin(2 * math.pi * t / 6.0 + 0.6)
    def still(st, t):
        aside, up = sweep(t)
        laid(st, aside, up)
        cranked(st, 21.0 * (up - sweep(0)[1]), 14.0 * aside)
        clip_to(st, at_chest(st, stands(), math.sin(2 * math.pi * t / 4)), heading(stands(), aside) + 14, 8)
    a = [(t, rides(1, lean + 6, turn, look, b)) for t, lean, turn, look, b in ((0, 12, 0, (-16, -4, 0), 0), (1.5, 13, 0, (-22, -2, 0), 1), (3.5, 12, 2, (-24, 10, 0), 0), (5.4, 14, 0, (-18, -6, 0), 1), (7.5, 12, 0, (-22, 0, 0), 0), (9.8, 13, -2, (-20, -12, 0), 1), (12.0, 12, 0, (-16, -4, 0), 0))]
    b = [(t, rides(-1, lean + 6, turn, look, b_)) for t, lean, turn, look, b_ in ((0, 13, 0, (-20, 2, 0), 1), (1.9, 12, 0, (-22, 6, 0), 0), (4.1, 13, 0, (-16, -12, 0), 1), (6.0, 12, 2, (-24, 2, 0), 0), (8.3, 14, 0, (-18, 14, 0), 1), (10.2, 12, 0, (-22, 4, 0), 0), (12.0, 13, 0, (-20, 2, 0), 1))]
    c = [(t, stands(lean, turn, look, b_)) for t, lean, turn, look, b_ in ((0, 5, 0, (-14, -10, 0), 0), (2.0, 5, 0, (-22, 10, 0), 1), (4.0, 5, 0, (-24, 24, 0), 0), (6.2, 5, 0, (6, 6, 0), 1), (8.0, 5, 0, (-20, -16, 0), 0), (10.0, 5, 0, (-22, -4, 0), 1), (12.0, 5, 0, (-14, -10, 0), 0))]
    ready = (a[0][1], b[0][1], c[0][1])
    stage.stand(*ready)
    stage.clip('idle', 12.0, still, (a, b, c), fps=10)

    # --- Four rounds at somebody on the ground: the gun comes down, pom-pom-pom-pom, a clip follows
    SHOTS = (0.14, 0.29, 0.44, 0.59)
    def run(t):
        out = 0.0
        for s in SHOTS:
            u = t - s
            if 0 <= u < 0.15: out = math.sin(min(1, u / 0.035) * math.pi / 2) if u < 0.035 else 1 - soft(0.035, 0.15, u)
        return out
    def fires(st, t):
        aside, up = sweep(0)
        v = soft(0.0, 0.13, t)
        laid(st, aside * (1 - v), up * (1 - v) + 1.5 * v + 0.5 * run(t))
        cranked(st, -130 * v, 0)
        st.shift('tube', y=0.20 * run(t))
        st.shift('clip', z=-0.0588 * sum(soft(s, s + 0.06, t) for s in SHOTS))
        st.shift('frame', z=-0.004 * run(t))
        # The next clip on top of it while it goes down
        take = soft(0.16, 0.44, t)
        hand = at_chest(st, stands())
        top = in_horns(st, 0, 0.245 - 0.0588 * sum(soft(s, s + 0.06, t) for s in SHOTS) + 0.16 * (1 - soft(0.44, 0.60, t)))
        clip_to(st, Vector(hand).lerp(top, take) + UP * 0.10 * math.sin(math.pi * take), (heading(stands(), aside * (1 - v)) + 14) * (1 - take), 8 * (1 - take))
    aims = lambda s: rides(s, 20, 0, (2, -3 * s, 0))
    drops = stands(20, -8, (4, -12, 0))
    lets_go = stands(16, -6, (6, -14, 0), R=On('gun', tuple(HORNS + Vector((0, 0.13, 0.30))), (1, 0, 0), (0, 0, 1), (-0.5, -0.5, -0.1)), L=LOOSE['L'](0.06))
    after = (rides(1, 18, 0, (0, -4, 0)), rides(-1, 18, 0, (0, 4, 0)), lets_go)
    stage.clip('attack', 0.9, fires, ([(0, ready[0]), (0.13, aims(1)), (0.7, aims(1)), (0.9, after[0])], [(0, ready[1]), (0.13, aims(-1)), (0.7, aims(-1)), (0.9, after[1])], [(0, ready[2]), (0.38, drops), (0.46, drops), (0.60, drops.but(L=LOOSE['L'](0.1))), (0.74, lets_go), (0.9, lets_go)]), fps=30, cyclic=False)

    # --- He turns to the rack and has the next clip in his hands; the gun goes back to the sky
    SECONDS = 4.0
    SHELF = Vector((RACK.x + 0.14, RACK.y - 0.06, FLOOR + 0.20))
    stoops = stands(36, 0, (4, 10, 0), hips=(34, 0, 0)).but(at=P(LOADER.x - 0.06, LOADER.y - 0.10, -126), sink=0.250, ahead=-0.08, feet=((0.13, 0.05, 10), (0.13, -0.08, 14)))
    rises = stands(6, 0, (0, 0, 0)).but(at=P(LOADER.x - 0.06, LOADER.y - 0.10, -126))
    def refills(st, t):
        v = soft(1.9, 3.8, t)
        aside, up = sweep(0)
        laid(st, aside * v, 1.5 * (1 - v) + up * v)
        cranked(st, 21.0 * (1.5 - up) * (1 - v) - 130 * (1 - v) if t < 1.9 else -130 * (1 - v) - 400 * v * (1 - v), 0)
        lift, back = soft(1.35, 1.95, t), soft(2.1, 2.9, t)
        shelf, mine = _ride(st, SHELF), at_chest(st, rises)
        home = at_chest(st, stands())
        at = Vector(shelf).lerp(mine, lift).lerp(home, back)
        clip_to(st, at, -112 * (1 - back) + (heading(stands(), aside * v) + 14) * back, 8 * lift)
    third = [(0.0, after[2]), (0.35, stands(4, 0, (0, -10, 0), R=LOOSE['R'](0.1), L=LOOSE['L'](0.1))), (1.1, stoops), (1.38, stoops), (1.95, rises), (2.9, ready[2]), (SECONDS, ready[2])]
    stage.clip('reload', SECONDS, refills, ([(0.0, after[0]), (1.0, rides(1, 10, 0, (-6, 14, 0))), (1.9, rides(1, 13, 0, (-8, 0, 0))), (3.6, rides(1, 13, 0, (-18, -4, 0))), (SECONDS, ready[0])],
                                            [(0.0, after[1]), (1.2, rides(-1, 10, 0, (-4, -18, 0))), (2.0, rides(-1, 13, 0, (-10, 0, 0))), (3.6, rides(-1, 12, 0, (-20, 4, 0))), (SECONDS, ready[1])], third), fps=15, cyclic=False)

    # --- On the road. The platform is turned round and LIFT higher, so places of the crew are turned back
    STRIDE, LAPS = 1.36, 0.80
    way = STRIDE * K / k
    def ground(pose, height=0.0):
        """Of somebody who is on the ground while the gun points backwards; [height] of what he stands on, in metres of the gun"""
        x, y, turn = pose.at
        return pose.but(at=(-x, -y, turn + 180), up=height * k - HIGH[0] * k)
    HIGH = [LIFT]
    def folded(st, u, high):
        """[u] 1: as on the road. Arms against the beam, the cross high above its wheels"""
        st.turn('legLeft', z=90 * u)
        st.turn('legRight', z=-90 * u)
        st.shift('frame', z=high)
        for axle in ('axleF', 'axleB'): st.shift(axle, z=-high * (LIFT + 0.42 - WHEEL) / LIFT)
    def rolls(st, t):
        u = 2 * math.pi * t / LAPS
        laid(st, 180, 2)
        folded(st, 1, LIFT)
        for axle in ('axleF', 'axleB'): st.turn(axle, x=math.degrees(way * t / LAPS / WHEEL))
        st.shift('frame', z=LIFT + 0.004 * math.sin(2 * u))
        st.shift('stores', z=-3.0)
        st.lay('next', (0, 0, -4.0))
    def pushes(s, shift):
        return lambda u: ground(gait(P(s * 0.40, 2.50, 0), u + shift, STRIDE, lean=30, back=0.18, low=0.11, hips=0.45, sway=3, look=-4, R=On('frame', (s * 0.40 - 0.20, PUSH.y, PUSH.z), (1, 0, 0), (0, -0.5, 1), (-0.6, -0.45, -0.3)), L=On('frame', (s * 0.40 + 0.20, PUSH.y, PUSH.z), (1, 0, 0), (0, -0.5, 1), (0.6, -0.45, -0.3))))
    def pulls(u): return ground(gait(P(0.0, BAR.y - 0.22, 0), u + 0.3, STRIDE, lean=20, back=0.12, low=0.07, hips=0.45, sway=4, look=-2, R=On('drawbar', (-0.34, BAR.y, BAR.z), (1, 0, 0), (0, -0.6, -0.8), (-0.5, -0.8, 0.0)), L=On('drawbar', (0.34, BAR.y, BAR.z), (1, 0, 0), (0, -0.6, -0.8), (0.5, -0.8, 0.0))))
    left, right = pushes(-1, 0.0), pushes(1, 0.45)     # the seats are on the other side as long as the gun points backwards
    stage.clip('walk', LAPS, rolls, (cycle(LAPS, 30, left), cycle(LAPS, 30, right), cycle(LAPS, 30, pulls)), fps=30)

    # Halted: the cross sinks onto its jacks, arms swing out, they climb up, and the gun carries them round to the front
    LASTS = 4.6
    def sunk_to(t): return LIFT * (1 - soft(0.10, 0.80, t))
    def halts(st, t):
        aside, up = sweep(0)
        v = soft(2.85, 4.1, t)
        laid(st, 180 * (1 - v) + aside * v, 2 + (up - 2) * soft(3.0, 4.4, t))
        folded(st, 1 - soft(0.5, 1.25, t), sunk_to(t))
        cranked(st, 21.0 * (2 - up) * (1 - soft(3.0, 4.4, t)), -420 * (1 - v))
        st.shift('stores', z=-0.55 * (1 - soft(1.0, 1.8, t)))
        shelf = _ride(st, SHELF)
        lift, back = soft(3.35, 3.75, t), soft(3.8, 4.35, t)
        at = Vector(shelf).lerp(at_chest(st, rises), lift).lerp(at_chest(st, stands()), back)
        turn = 180 * (1 - v) + aside * v
        clip_to(st, at, turn - 112 * (1 - back) + 28 * back, 8 * lift)
    def walks(points, t0, t1, last, heights):
        """Across the ground and onto the platform. [heights]: of each key"""
        keys = going([P(*p)[:2] for p in points], t0, t1, K, last=last)
        n = len(keys)
        out = []
        for i, (t, p) in enumerate(keys):
            x = heights(i / (n - 1))
            pose = p.but(at=(-p.at[0], -p.at[1], p.at[2] + 180), up=x * k - sunk_to(t) * k)
            out.append((t, pose))
        return out
    low = dict(R=LOOSE['R'](0.1), L=LOOSE['L'](0.1))
    def climbs(s, start):
        """[s]: of the side he comes from, seen from the front of the carriage"""
        seat = rides(-s, 12, 0, (-6, 0, 0))
        step = walks([(s * 0.40, 2.50), (s * 0.40, 1.30), (s * 0.50, 0.70), (s * 0.52, 0.10)], 0.45, 1.95, 180 * 1, lambda u: FLOOR * soft(0.35, 0.62, u))
        return [(0.0, start), *step, (2.45, seat), (LASTS, ready[0 if s < 0 else 1])]
    mounts = walks([(0.0, BAR.y - 0.22), (-0.62, BAR.y + 0.10), (-0.66, -1.20), (-LOADER.x, -LOADER.y)], 0.45, 2.10, 180 + STAND[2], lambda u: FLOOR * soft(0.60, 0.90, u))
    c_ = [(0.0, pulls(0)), *mounts, (2.5, stands(4, 0, (0, 20, 0), **low)), (3.15, stoops), (3.36, stoops), (3.78, rises), (4.35, ready[2]), (LASTS, ready[2])]
    stage.clip('settle', LASTS, halts, (climbs(-1, left(0)), climbs(1, right(0)), c_), fps=15, cyclic=False)

    # --- Struck, and broken
    def shaken(st, t):
        still(st, 0)
        u = math.exp(-t * 9)
        st.turn('frame', x=-1.6 * math.sin(t * 24) * u, y=1.8 * math.sin(t * 19) * u)
    def cowers(p, s): return [(0.0, p), (0.12, p.but(trunk=(24, -10 * s, 0), look=(22, 8 * s, 0))), (0.24, p.but(trunk=(24, -10 * s, 0), look=(22, 8 * s, 0))), (0.5, p)]
    stage.clip('hit', 0.5, shaken, (cowers(ready[0], 1), cowers(ready[1], -1), [(0, ready[2]), (0.12, stands(16, 0, (16, 10, 0)).but(sink=0.10)), (0.24, stands(16, 0, (16, 10, 0)).but(sink=0.10)), (0.5, ready[2])]), fps=30)
    def breaks(st, t):
        """One arm and one wheel are gone, the cross has come down in front, the barrel hangs to the ground"""
        u, v = soft(0.04, 0.40, t), soft(0.06, 0.90, t)
        bounce = math.exp(-max(0, t - 0.40) * 7) * abs(math.sin(max(0, t - 0.40) * 16))
        aside, up = sweep(0)
        laid(st, aside, up + (-34 - up) * soft(0.15, 0.70, t) + 5 * bounce)
        st.turn('frame', x=5.0 * u - 1.5 * bounce, y=4.0 * u)
        st.shift('frame', z=-0.11 * u + 0.03 * bounce)
        st.turn('axleF', z=24 * v, y=-10 * u)
        st.shift('axleF', x=0.10 * v, y=-0.30 * v, z=0.05 * u)
        st.turn('legRight', z=34 * v, y=8 * u)
        st.turn('drawbar', x=-9 * u)
        d = soft(0.10, 0.60, t) ** 1.5
        clip_to(st, Vector(at_chest(st, stands())).lerp(Vector((1.25, 0.95, 0.03)), d), 30 + 120 * d, 8 + 78 * d)
    def thrown(p, k_, x, y, turn):
        """Off the seat or the platform, down beside it"""
        out = falling(p.but(at=P(x, y, turn), up=0.0, lift=(0, 0), pitch=(0, 0), hips=(0, 0, 0), sink=0.03, feet=((0.1, 0.0, 10), (0.1, 0.0, 10))), k_)
        return [(0.0, p), (0.14, p.but(trunk=(p.trunk[0] - 16, 10, 6), look=(20, 0, 0)))] + [(t + 0.10 if t < 1.1 else t, q) for t, q in out[2:]]
    stage.clip('die', 1.2, breaks, (thrown(ready[0], 0, 1.20, 0.55, -60), thrown(ready[1], 1, -1.15, 0.60, 50), thrown(ready[2], 2, 0.55, 1.45, 160)), fps=30, cyclic=False)

    def quiet(st, t):
        laid(st, 0, 4)
        st.lay('next', (0, 0, -4.0))
    def sits(x, y, turn, j): return [(t, p.but(up=0.0)) for t, p in sitting(P(x, y, turn), j)]
    stage.clip('rest', 7.0, quiet, (sits(1.25, 0.85, 20, 0), sits(-1.25, 0.95, -20, 1), sits(0.55, 2.30, -10, 2)), fps=10)

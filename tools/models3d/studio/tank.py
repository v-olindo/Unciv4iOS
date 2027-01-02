"""
What tanks have in common: tracks of single links that run around sprocket, road wheels and idler, the bones that make them run, and how a tank waits, fires, is struck and burns out.
A file of a tank (m4.py) models its hull, turret and wheels and says how its running gear is laid out.
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
from hard import *

RUNS = 6  # of each side: on the ground, up behind, around the rear wheel, back on top, around the front wheel, down in front


class Gear:
    """
    The running gear of the left side, seen from the left: the front is at -y. [road]: [(y, z, radius)] from front to back; [front], [rear]: the big wheels at the ends;
    [rollers]: those that carry the upper run, front to back; [sag]: how deep it hangs between what carries it
    """
    def __init__(self, x, road, front, rear, rollers=(), pitch=0.15, thick=0.05, sag=0.02, count=None, wide=0.42):
        self.x, self.road, self.front, self.rear, self.rollers, self.pitch, self.thick, self.sag, self.wide = x, list(road), front, rear, list(rollers), pitch, thick, sag, wide
        self.path = self._path()
        self.long = self.path[-1][0]
        self.count = count or round(self.long / pitch)
        self.pitch = self.long / self.count

    def _path(self):
        """[(way so far, point (y, z), run)] of the line of pins, from under the first road wheel backwards"""
        half = self.thick / 2
        def grown(w): return (w[0], w[1], w[2] + half)
        first, last, front, rear = (grown(w) for w in (self.road[0], self.road[-1], self.front, self.rear))
        points = []
        def touch(a, b):
            """Where a belt leaves circle [a] and meets [b], running counter-clockwise with y to the right and z up"""
            dy, dz = b[0] - a[0], b[1] - a[1]
            d = math.hypot(dy, dz)
            t, s = math.atan2(dz, dy), math.asin(max(-1, min(1, (a[2] - b[2]) / d)))
            n = t - math.pi / 2 + s
            return (a[0] + math.cos(n) * a[2], a[1] + math.sin(n) * a[2]), (b[0] + math.cos(n) * b[2], b[1] + math.sin(n) * b[2])
        def line(p, q, run, sag=0.0, steps=8):
            for i in range(steps + 1):
                u = i / steps
                points.append((p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u - sag * 4 * u * (1 - u), run))
        def arc(w, p, q, run):
            a, b = math.atan2(p[1] - w[1], p[0] - w[0]), math.atan2(q[1] - w[1], q[0] - w[0])
            while b < a: b += 2 * math.pi
            if b - a > math.pi * 1.9: return
            n = max(2, int((b - a) / 0.12))
            for i in range(1, n): points.append((w[0] + math.cos(a + (b - a) * i / n) * w[2], w[1] + math.sin(a + (b - a) * i / n) * w[2], run))
        g0, g1 = touch(first, last)
        s0, s1 = touch(last, rear)
        line(g0, g1, 0)
        arc(last, g1, s0, 1)
        line(s0, s1, 1)
        carriers = [grown(r) for r in reversed(self.rollers)]
        ends = []
        a = rear
        for b in [*carriers, front]:
            # On top of rollers the belt runs over them: they are inside of it as well
            ends.append(touch(a, b))
            a = b
        arc(rear, s1, ends[0][0], 2)
        for i, (p, q) in enumerate(ends):
            line(p, q, 3, self.sag)
            if i < len(carriers): arc(carriers[i], q, ends[i + 1][0], 3)
        f0, f1 = touch(front, first)
        arc(front, ends[-1][1], f0, 4)
        line(f0, f1, 5)
        arc(first, f1, g0, 5)
        points.append((*g0, 0))
        out, way, last_ = [], 0.0, None
        for y, z, run in points:
            if last_ is not None:
                d = math.hypot(y - last_[0], z - last_[1])
                if d < 1e-6: continue
                way += d
            out.append((way, (y, z), run))
            last_ = (y, z)
        return out

    def at(self, way):
        """(point, direction, run) after a way"""
        way %= self.long
        for (w0, p, _), (w1, q, run) in zip(self.path, self.path[1:]):
            if way <= w1:
                u = (way - w0) / (w1 - w0)
                d = Vector((0, q[0] - p[0], q[1] - p[1])).normalized()
                return Vector((0, p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u)), d, run
        return Vector((0, *self.path[-1][1])), Vector((0, 1, 0)), 0

    def links(self, side=1):
        """[(matrix, bone)]: from a link around the origin, its way along y, its outer side down, x across"""
        out = []
        for i in range(self.count):
            a, _, _ = self.at((i + 0.0) * self.pitch)
            b, _, _ = self.at((i + 1.0) * self.pitch)
            _, _, run = self.at((i + 0.5) * self.pitch)
            d = (b - a).normalized()
            up = Vector((0, -d.z, d.y))  # inwards
            m = Matrix((Vector((1, 0, 0)), d, up)).transposed().to_4x4()
            m.translation = (a + b) / 2 + Vector((self.x, 0, 0))
            if side < 0: m = Matrix.Diagonal((-1, 1, 1, 1)) @ m
            out.append((m, f'run{"L" if side > 0 else "R"}{run}'))
        return out

    def belt(self, steps=22):
        """All links as one ribbon, for afar"""
        b = bmesh.new()
        rows = []
        for i in range(steps):
            p, d, _ = self.at(self.long * i / steps)
            up = Vector((0, -d.z, d.y)) * self.thick * 0.55
            rows.append([b.verts.new(p + Vector((self.x + s * self.wide / 2, 0, 0)) + u) for s, u in ((-1, -up), (1, -up), (1, up), (-1, up))])
        for p, q in zip(rows, rows[1:] + rows[:1]):
            for k in range(4): b.faces.new((p[k], p[(k + 1) % 4], q[(k + 1) % 4], q[k]))
        return mesh(b, 'belt', sharp=40)

    def bones(self):
        """Of both sides: one for each run of the track, hinged where the run turns, and one for each wheel"""
        out = {}
        for s, x in (('L', self.x), ('R', -self.x)):
            for k in range(RUNS):
                at = (x, self.rear[0], self.rear[1]) if k == 2 else (x, self.front[0], self.front[1]) if k == 4 else (x, 0, 0.3)
                out[f'run{s}{k}'] = ('hull', at)
            for i, (y, z, _) in enumerate([self.front, *self.road, self.rear]): out[f'axle{s}{i}'] = ('hull', (x, y, z))
        return out

    def advance(self, stage, way):
        """Poses tracks and wheels after a [way] of up to one link"""
        half = self.thick / 2
        for s in 'LR':
            for k in range(RUNS):
                if k in (2, 4):
                    w = self.rear if k == 2 else self.front
                    stage.turn(f'run{s}{k}', x=math.degrees(way / (w[2] + half)))
                else:
                    mine = [(p, q) for (_, p, _), (_, q, run) in zip(self.path, self.path[1:]) if run == k]
                    a, b = mine[0][0], mine[0 if k == 0 else -1][1]  # the belt closes where the lower run begins
                    d = Vector((0, b[0] - a[0], b[1] - a[1])).normalized()
                    stage.shift(f'run{s}{k}', y=d.y * way, z=d.z * way)
            for i, (_, _, r) in enumerate([self.front, *self.road, self.rear]): stage.turn(f'axle{s}{i}', x=math.degrees(way / (r + (half if i in (0, len(self.road) + 1) else self.thick))))


def tracks(w, gear, link):
    """Puts [link] (bits of one link around the origin) all around both sides"""
    left, right = gear.links(1), gear.links(-1)
    first, bone = left[0]
    back = first.inverted()
    w.add(bone, link, first, copies=[(m @ back, b) for m, b in left[1:] + right], far=None)
    belt = gear.belt()
    high = belt.copy()
    high.data = belt.data.copy()
    bpy.context.collection.objects.link(high)
    high.name = 'belt high'
    high.data.materials.append(link[0].tall[0].data.materials[0])
    bit = Bit(belt, [high], 'tracks', 'low', 0.25)
    bit.near = False
    w.mirrored('hull', [bit])


def wheels(w, gear, road, front, rear, every=None):
    """[road], [front], [rear]: functions that give the bits of a wheel around x, its outer side to +x. [every]: a matrix for each road wheel, so that not all are turned alike"""
    at = [gear.front, *gear.road, gear.rear]
    def both(bits, i, more=()):
        y, z, _ = at[i]
        here = T((gear.x, y, z))
        copies = []
        for j in (i, *more):
            there = T((gear.x, at[j][0], at[j][1]))
            turn = R(37 * (j - i), 'X')
            for s in (1, -1):
                if j == i and s == 1: continue
                flip = Matrix.Diagonal((s, 1, 1, 1))
                copies.append((flip @ there @ turn @ here.inverted(), f'axle{"L" if s > 0 else "R"}{j}'))
        w.add(f'axleL{i}', bits, here, copies=copies)
    both(road(), 1, range(2, len(gear.road) + 1))
    both(front(), 0)
    both(rear(), len(at) - 1)


def toothed(radius, root, teeth, thick, look, iron_made='tracks', name='sprocket', hole=0.0):
    """The toothed ring of a driving wheel, around x"""
    def outline(steps):
        pts = []
        for k in range(teeth):
            a = 2 * math.pi * k / teeth
            d = 2 * math.pi / teeth
            shape = ((0.00, root), (0.16, root), (0.36, radius), (0.64, radius), (0.84, root)) if steps else ((0.08, root), (0.5, radius))
            pts += [(math.cos(a + d * u) * r, math.sin(a + d * u) * r) for u, r in shape]
        return pts
    def make(steps):
        b = bmesh.new()
        face = b.faces.new([b.verts.new((x, y, -thick / 2)) for x, y in outline(steps)])
        out = bmesh.ops.extrude_face_region(b, geom=[face])
        bmesh.ops.translate(b, verts=[g for g in out['geom'] if isinstance(g, bmesh.types.BMVert)], vec=(0, 0, thick))
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
        return b
    high = mesh(make(1), name + ' high', look)
    bevelled(high, 0.005, 2, 25)
    return put([Bit(mesh(make(0), name, sharp=30), [high], iron_made, None)], LYING)


# --- How they behave

FIRES = 0.13  # second of the attack clip in which the shell leaves, as Fight3D has it for those who shoot at close quarters


def tank_clips(stage, gear, recoil=0.34, hatch=None, pop=1.0, elevation=0.0, rim=None):
    """
    The same for all tanks with a commander in the cupola: bones hull, turret, gun, recoil. [recoil]: metres, [pop]: how high the turret goes when it burns out.
    [rim]: (middle, radius, height) of the cupola's edge, on which the commander's hands lie; two more, such as 24 and 'RL', bring the hands of these sides together in front, that many degrees from the middle, where something stands beside him.
    The suspension is that of the game: there the hull nods on its wheels when it starts and halts. Here it does so for the shot.
    """
    from moves import HIP
    from stage import Free, On, Pose, smooth
    def soft(a, b, t): return smooth(min(1, max(0, (t - a) / (b - a))))
    def on_rim(side, degrees=62.0, elbow=-0.25, out_=0.75):
        """A fist around the edge, that many degrees from straight ahead"""
        middle, radius, height, *narrow = rim
        if narrow and side in narrow[1]: degrees, elbow, out_ = narrow[0], *(narrow[2:] or (-0.9, 0.22))
        s, a = -1 if side == 'R' else 1, math.radians(degrees)
        out = Vector((s * math.sin(a), -math.cos(a), 0))
        return On('turret', tuple(middle + out * (radius + 0.008) + Vector((0, 0, height + 0.022))), (math.cos(a), s * math.sin(a), 0), tuple(out * 0.55 + Vector((0, 0, 1))), (out_ * s, elbow, -0.35))
    def rest(head=(0, 0, 0), turn=0, lean=(2, 0, 0), up=0.0, R=None, L=None):
        return Pose(at=(0, 0, turn), trunk=lean, look=head, sink=0.02 - up, R=R or on_rim('R'), L=L or on_rim('L'))
    glasses = dict(R=Free((-0.085, 1.560, 0.230), (-0.75, -0.45, -0.1), (-12, 4, 40)), L=Free((0.085, 1.560, 0.230), (0.75, -0.45, -0.1), (-12, 4, 40)))
    look = [(0, 0), (2.0, 15), (4.8, 15), (7.2, -12), (9.6, -12), (12.0, 0)]
    def traverse(t):
        for (t0, a), (t1, b) in zip(look, look[1:]):
            if t <= t1: return a + (b - a) * smooth((t - t0) / (t1 - t0))
        return 0
    def idle(st, t):
        st.turn('turret', z=traverse(t))
        st.turn('gun', x=-elevation - 0.9 * (1 - math.cos(2 * math.pi * t / 6)))
    still = rest()
    stage.stand(*[still] * len(stage.men))
    stage.clip('idle', 12.0, idle, [[(0, still), (1.4, rest((2, 30, 0), 7)), (2.9, rest((4, 34, 0), 8, (3, 4, 0))), (3.7, rest((-3, 0, 0), 4, (5, 0, 0), 0.03, **glasses)), (5.9, rest((-3, -8, 0), 0, (5, -4, 0), 0.03, **glasses)), (6.7, rest((6, -32, 0), -7)),
                                     (8.4, rest((3, -52, 3), -5, (2, -3, 1))), (9.6, rest((12, 10, 0), 0, (6, 0, 0))), (10.8, rest((2, 6, 0), 0)), (12.0, still)]] * len(stage.men), fps=10)

    def kicked(t):
        """How far the gun has run back, 0 to 1: at once, and home again with a brake"""
        if t < FIRES: return 0.0
        u = t - FIRES
        return min(1, u / 0.05) * (1 - soft(0.07, 0.52, u))
    def shot(st, t):
        st.turn('turret', z=0)
        st.turn('gun', x=-elevation)
        st.shift('recoil', y=recoil * kicked(t))
        u = t - FIRES
        if u > 0:  # the hull sits back on its springs, comes forward, settles
            st.turn('hull', x=-3.4 * math.sin(u * 11.5) * math.exp(-u * 4.2))
            st.shift('hull', y=0.10 * math.sin(min(1, u / 0.35) * math.pi) * math.exp(-u * 3), z=-0.02 * math.exp(-u * 6) * math.sin(u * 20))
            planted(st)
    def planted(st):
        """Wheels and tracks stay on the ground while the hull moves"""
        bpy.context.view_layer.update()
        m = st.rig.pose.bones['hull'].matrix @ st.rig.data.bones['hull'].matrix_local.inverted()
        back = m.inverted()
        for b in st.p:
            if b.name.startswith(('run', 'axle')):
                rest_ = st.rig.data.bones[b.name].matrix_local
                b.matrix_basis = rest_.inverted() @ back @ rest_
    duck = rest((24, 0, 0), 0, (5, 0, 0), -0.07, R=on_rim('R', 66, 0.55), L=on_rim('L', 66, 0.55))
    stage.clip('attack', 0.9, shot, [[(0, still), (0.11, duck), (0.34, duck), (0.9, rest((-2, 0, 0), 0, (4, 0, 0)))]] * len(stage.men), fps=30, cyclic=False)

    def links(st, t):
        st.turn('gun', x=-elevation)
        gear.advance(st, gear.pitch * t / 0.4)
    stage.clip('walk', 0.4, links, [[(0, rest((-2, 0, 0), 0, (6, 0, 0))), (0.4, rest((-2, 0, 0), 0, (6, 0, 0)))]] * len(stage.men), fps=15, cyclic=False)

    def struck(st, t):
        u = math.exp(-t * 8)
        st.turn('hull', x=-2.2 * math.sin(t * 26) * u, y=3.4 * math.sin(t * 20) * u)
        st.turn('turret', z=7 * math.sin(t * 9) * math.exp(-t * 5))
        planted(st)
    stage.clip('hit', 0.5, struck, [[(0, still), (0.10, duck), (0.30, duck), (0.5, still)]] * len(stage.men), fps=30)

    def burnt(st, t):
        """The ammunition goes up: the turret is lifted, comes down askew across its ring, the gun sinks, the hull slumps to one side on broken springs"""
        u = max(0.0, t - 0.10)
        fly = min(1.0, u / 0.52)
        up = 0.95 * pop * 4 * fly * (1 - fly)
        land = soft(0.55, 1.0, fly)
        bounce = 0.05 * abs(math.sin(max(0, u - 0.52) * 18)) * math.exp(-max(0, u - 0.52) * 7)
        st.turn('turret', x=-13 * math.sin(math.pi * fly) * (1 - land) - 7 * land, y=16 * math.sin(math.pi * fly) * (1 - land) + 9 * land, z=38 * smooth(fly))
        st.shift('turret', x=0.26 * smooth(fly), y=0.20 * smooth(fly), z=up + 0.12 * land + bounce)
        st.turn('gun', x=10 * soft(0.30, 0.75, t))
        if hatch: st.turn(hatch, x=-30 * soft(0.1, 0.2, t))
        st.turn('hull', x=2.2 * soft(0.1, 0.4, t), y=-4.5 * soft(0.12, 0.45, t) + 1.2 * math.sin(u * 30) * math.exp(-u * 6))
        st.shift('hull', z=-0.13 * soft(0.12, 0.42, t))
        planted(st)
    limp = rest((30, 12, 14), 24, (52, 8, 14), -0.20, R=Free((-0.330, 0.820, 0.420), (-0.5, -0.1, -0.5), (30, 6, 10)), L=Free((0.300, 0.780, 0.450), (0.5, -0.1, -0.5), (30, 6, 10)))
    thrown = rest((-16, -6, -8), 10, (-22, 6, -10), 0.10, R=Free((-0.500, 1.420, 0.100), (-0.4, -0.5, -0.3), (10, 10, 0)), L=Free((0.480, 1.500, 0.080), (0.4, -0.5, -0.3), (10, 10, 0)))
    stage.clip('die', 1.2, burnt, [[(0, still), (0.14, thrown), (0.44, thrown.but(sink=0.05)), (0.72, limp), (1.2, limp)]] * len(stage.men), fps=30, cyclic=False)


# --- Small things found on all of them. Each is given around its own foot, z away from what it sits on.

def handle(a, b, out, look, r=0.010, rise=0.055, made_of='armour', tall_only=False):
    """A rail for riders, or a grip: bent rod from [a] to [b], standing off along [out]"""
    a, b, out = Vector(a), Vector(b), Vector(out).normalized() * rise
    way = (b - a).normalized() * r * 2
    bits = rod([a, a + out - way * 0 , a + out + way, b + out - way, b + out, b], r, look, made_of, sides=4, far=False, name='handle', low_step=0.3)
    low = mesh(Tube([a, a + out, b + out, b], r * 1.15, 4), 'handle', sharp=180)
    bpy.data.objects.remove(bits[0].low)
    return bits[0].tall if tall_only else [Bit(low, bits[0].tall, made_of, None, 0.7)]


def Tube(points, radius, sides):
    import hard
    return hard._tube([Vector(p) for p in points], radius, sides)


def lamp(look, glass, r=0.085, deep=0.13):
    """A headlight that looks along z"""
    shell = turned([(0, -deep), (r * 0.55, -deep * 0.92), (r * 0.92, -deep * 0.45), (r, 0.0), (r, 0.018), (r * 0.9, 0.022), (r * 0.86, 0.004), (0, -0.004)], look, 'armour', 10, 6, 0.004, 0.02, name='lamp')
    lens = turned([(r * 0.87, 0.0), (r * 0.6, 0.012), (0, 0.018)], glass, 'glass', 10, 5, 0.002, 0.02, bevel=0, name='lens', far=False)
    return shell + lens


def hook(look, size=0.16, made_of='armour'):
    """For towing: a bent bar on a plate"""
    plate = beam(size * 0.9, size * 0.9, 0.018, look, made_of, name='hook plate', bevel=0.004, rough=0, far=None)
    plate[0].tall += heads([(a * size * 0.3, b * size * 0.3, 0.018) for a in (-1, 1) for b in (-1, 1)], (0, 0, 1), size * 0.16, look, 'hex')
    bar = rod([(0, -size * 0.25, 0.01), (0, -size * 0.25, size * 0.62), (0, size * 0.12, size * 0.80), (0, size * 0.34, size * 0.50)], size * 0.13, look, made_of, sides=5, far=False, name='hook')
    return plate + bar


def grille(wide, long, bars, look, dark, made_of='armour', slant=35):
    """Louvres in a frame: the bars only on the picture"""
    frame = sheet([(-wide / 2, -long / 2), (wide / 2, -long / 2), (wide / 2, long / 2), (-wide / 2, long / 2)], 0.022, dark, 'armour', name='grille', far=None, bevel=0.002)
    tall = frame[0].tall
    for i in range(bars):
        y = -long / 2 + long * (i + 0.5) / bars
        tall += put_all(beam(wide * 0.97, 0.008, long / bars * 0.95, look, name='louvre', bevel=0.002, rough=0)[0].tall, T((0, y, 0.020)) @ R(90 - slant, 'X') @ T((0, 0, -long / bars * 0.45)))
    for s in (-1, 1):
        tall += put_all(beam(0.035, 0.040, long, look, name='frame', bevel=0.004, rough=0)[0].tall, along((s * wide / 2, -long / 2, 0.02), (s * wide / 2, long / 2, 0.02)))
        tall += put_all(beam(0.035, 0.040, wide, look, name='frame', bevel=0.004, rough=0)[0].tall, along((-wide / 2, s * long / 2, 0.02), (wide / 2, s * long / 2, 0.02)))
    return frame


def put_all(things, m):
    for t in things: t.matrix_world = m @ t.matrix_world
    return things


def tools(kind, wood, iron):
    """Lashed on: along y, lying on z 0. Tall and low."""
    if kind == 'shovel':
        return rod([(0, -0.55, 0.025), (0, 0.25, 0.025)], 0.017, wood, 'timber', 5, far=False, name='shovel shaft') + put(sheet([(-0.09, 0), (0.09, 0), (0.10, 0.20), (0.0, 0.29), (-0.10, 0.20)], 0.012, iron, 'forged', name='blade', far=None), T((0, 0.25, 0.02)))
    if kind == 'axe':
        return rod([(0, -0.40, 0.025), (0, 0.32, 0.025)], 0.016, wood, 'timber', 5, far=False, name='axe shaft') + put(sheet([(-0.03, -0.04), (0.05, -0.05), (0.13, -0.08), (0.13, 0.08), (0.05, 0.05), (-0.03, 0.04)], 0.03, iron, 'forged', name='axe head', far=None), T((0, 0.28, 0.01)))
    if kind == 'bar': return rod([(0, -0.75, 0.02), (0, 0.75, 0.02)], 0.014, iron, 'forged', 5, far=False, name='crowbar')
    raise KeyError(kind)


def hinge(wide, look):
    """Of a hatch, for the picture"""
    return [*put_all(rod([(-wide / 2, 0, 0.018), (wide / 2, 0, 0.018)], 0.016, look)[0].tall, Matrix.Identity(4)), *put_all(beam(wide * 0.9, 0.07, 0.014, look, rough=0, bevel=0.003)[0].tall, Matrix.Identity(4))]


def barrel(profile, look, dark, steps=14, made_of='armour', name='barrel'):
    """A gun along z: [profile] from the breech side to the muzzle and back into the bore. The bore is black."""
    bits = turned(profile, look, made_of, steps, 7, 0.006, 0.014, name=name, sharp=40)
    r, z = profile[-1]
    bits += turned([(r * 1.01, z), (0, z)], dark, 'black', 8, 5, far=False, bevel=0, name='bore')
    return bits


def prong(wide, long, high, x=0.0):
    b = bmesh.new()
    base = [b.verts.new((x + i * wide / 2, j * long / 2, 0)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    top = [b.verts.new((x + i * wide * 0.28, j * long * 0.22, high)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4): b.faces.new((base[i], base[(i + 1) % 4], top[(i + 1) % 4], top[i]))
    b.faces.new(top)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    return b


def cast_link(steel, gear, horn=True, ribs=(-0.38, 0.0, 0.38), stringers=(-0.47, -0.24, 0.0, 0.24, 0.47), thick=0.026, horns=((0.0, 0.055, 0.10, 0.085),), pad=None, pins=7, rib=0.018, chevron=False):
    """
    One link around the origin, its way along y, its outer side at -z: a plate, ribs across ([ribs], shares of the pitch) and along ([stringers], shares of the width), knuckles for the pin,
    and [horns] on the inner side: (x, wide, long, high). [pad]: (look, high) of a block of rubber on the outer side instead of ribs, with a [chevron] on it or plain.
    """
    p, wide = gear.pitch, gear.wide
    down = thick * 0.7
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    for v in b.verts: v.co = Vector((v.co.x * wide, v.co.y * p * 0.92, v.co.z * thick - down))
    plate = mesh(b, 'link high', steel)
    bevelled(plate, 0.005, 2)
    tall = [plate]
    under = -down - thick / 2
    if pad:
        look, high = pad
        block = mesh(_cube(wide * 0.93, p * 0.84, high), 'pad', look)
        bevelled(block, 0.010, 2)
        block.matrix_world = T((0, 0, under - high / 2 + 0.004))
        tall.append(block)
        if chevron:
            for q in (-1, 1): tall += put_all(beam(0.030, high * 0.9, wide * 0.52, look, rough=0, bevel=0.006)[0].tall, T((0, p * 0.20, under - high * 1.05)) @ R(90 * q, 'Y') @ R(-24, 'X') @ R(90, 'Z'))
        for s in (-1, 1):  # connectors at the ends of the pins
            tall += put_all(beam(0.05, 0.055, p * 0.80, steel, rough=0, bevel=0.012)[0].tall, T((s * (wide / 2 + 0.012), p * 0.1, -down)) @ R(-90, 'X'))
    else:
        for y in ribs: tall += put_all(beam(wide * 0.98, 0.016, rib, steel, rough=0, bevel=0.004)[0].tall, T((0, y * p, under - rib + 0.002)))
        for x in stringers: tall += put_all(beam(0.018, p * 0.84, rib, steel, rough=0, bevel=0.004)[0].tall, T((x * wide, 0, under - rib + 0.002)))
    for i in range(pins):
        x = (-0.43 + 0.86 * i / max(1, pins - 1)) * wide
        tall += put_all(turned([(0.017, -0.030), (0.017, 0.030)], steel, far=False, bevel=0.003)[0].tall, T((x, (p * 0.46) * (1 if i % 2 else -1), -0.006)) @ R(90, 'Y'))
    low = bmesh.new()
    bmesh.ops.create_cube(low, size=1)
    extra = pad[1] if pad else rib * 0.6
    for v in low.verts: v.co = Vector((v.co.x * wide * (1.06 if pad else 1), v.co.y * p * 0.96, v.co.z * (thick + extra) - down - extra / 2))
    if horn:
        for x, w, l, h in horns:
            high = mesh(prong(w, l, h, x), 'horn high', steel)
            bevelled(high, min(w, l) * 0.2, 2)
            tall.append(high)
            part = prong(w, l, h, x)
            me = bpy.data.meshes.new('horn')
            part.to_mesh(me)
            low.from_mesh(me)
            bpy.data.meshes.remove(me)
    thing = craft.from_bmesh(low, 'link')
    thing.data.polygons.foreach_set('use_smooth', [False] * len(thing.data.polygons))
    return Bit(thing, tall, 'tracks', None)


def _cube(x, y, z):
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    for v in b.verts: v.co = Vector((v.co.x * x, v.co.y * y, v.co.z * z))
    return b


def flank(s):
    """Axes of a wall that looks sideways, to the left for 1: x along the wall as one reads, y up, z outwards"""
    return Matrix((Vector((0, s, 0)), Vector((0, 0, 1)), Vector((s, 0, 0)))).transposed().to_4x4()


BOW = Matrix((Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)))).transposed().to_4x4()  # the same of a wall that looks ahead


def leaning(a, b):
    """Axes of a plate that rises from [a] to [b], both in the middle: x to the left of the tank, y up the plate, z outwards; origin at [a]"""
    a, up = Vector(a), (Vector(b) - Vector(a)).normalized()
    x = Vector((1, 0, 0))
    m = Matrix((x, up, x.cross(up))).transposed().to_4x4()
    m.translation = a
    return m


def jerrycan(look):
    """20 litres, upright, its broad side along x"""
    can = beam(0.345, 0.165, 0.43, look, 'armour', name='jerrycan', bevel=0.035, rough=0.002, far=None)
    for s in (-1, 1):
        for q in (-1, 1): can[0].tall += put_all(beam(0.018, 0.006, 0.36, look, rough=0, bevel=0.003)[0].tall, T((0, s * 0.083, 0.20)) @ R(38 * q, 'Y') @ T((0, 0, -0.18)))
    for x in (-0.055, 0, 0.055): can[0].tall += put_all(rod([(x - 0.0, -0.055, 0.43), (x, -0.045, 0.468), (x, 0.045, 0.468), (x, 0.055, 0.43)], 0.007, look, far=False)[0].tall, Matrix.Identity(4))
    can += turned([(0.030, 0.42), (0.030, 0.460), (0.0, 0.465)], look, 'armour', 6, far=False, name='cap')
    can[-1].low.matrix_world = T((0.12, 0, 0)) @ can[-1].low.matrix_world
    for o in can[-1].tall: o.matrix_world = T((0.12, 0, 0)) @ o.matrix_world
    return can


def bedroll(look, band, long=0.95, r=0.11, seed=0, far=False):
    """A blanket or tarpaulin rolled up, with two straps, around z from its middle"""
    h = long / 2
    roll = turned([(0.0, -h), (r * 0.5, -h), (r * 0.52, -h + 0.02), (r * 0.9, -h + 0.005), (r, -h + 0.04), (r * 0.94, -h * 0.5), (r * 1.02, 0.0), (r * 0.94, h * 0.5), (r, h - 0.04), (r * 0.9, h - 0.005), (r * 0.52, h - 0.02), (r * 0.5, h), (0.0, h)], look, 'canvas', 8, 5, 0.016, 0.04, bevel=0, rough=r * 0.28, seed=seed, name='bedroll', far=far)
    for z in (-h * 0.5, h * 0.5): roll[0].tall += put_all(turned([(r * 0.97, -0.014), (r * 1.05, -0.012), (r * 1.05, 0.012), (r * 0.97, 0.014)], band, far=False)[0].tall, T((0, 0, z)))
    return roll


def bundle(look, size, seed=0, rough=0.07, far=None):
    """Something soft in a heap: a net, a rucksack, folded canvas"""
    import craft
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=1, radius=1, matrix=Matrix.Diagonal((size[0] / 2, size[1] / 2, size[2] / 2, 1)))
    high = bmesh.new()
    bmesh.ops.create_icosphere(high, subdivisions=5, radius=1, matrix=Matrix.Diagonal((size[0] / 2, size[1] / 2, size[2] / 2, 1)))
    tall = mesh(high, 'bundle high', look, sharp=180)
    uneven(tall, rough, 0.16, seed)
    uneven(tall, rough * 0.3, 0.05, seed + 3)
    low = mesh(b, 'bundle', sharp=180)
    return [Bit(low, [tall], 'canvas', far)]


def browning(iron, black, box=None, heavy=True):
    """The .50 in. M2 (or a light one) around its pintle: along -y, the grips behind. [box]: the look of its ammunition box"""
    k = 1.0 if heavy else 0.72
    out = beam(0.085 * k, 0.60 * k, 0.125 * k, iron, 'forged', name='receiver', bevel=0.008, rough=0, far=None)
    put(out, T((0, 0.10 * k, -0.03 * k)))
    tube = turned([(0.042 * k, 0.19 * k), (0.042 * k, 0.33 * k), (0.022 * k, 0.34 * k), (0.019 * k, 1.05 * k), (0.026 * k, 1.06 * k), (0.026 * k, 1.11 * k), (0.0, 1.11 * k)], iron, 'forged', 6, far=False, name='barrel', tolerance=0.008)
    out += put(tube, along((0, 0, 0.035 * k), (0, -1, 0.035 * k)))
    for s in (-1, 1): out[0].tall += put_all(rod([(s * 0.05 * k, 0.40 * k, -0.02 * k), (s * 0.05 * k, 0.47 * k, 0.03 * k), (s * 0.05 * k, 0.42 * k, 0.09 * k)], 0.014 * k, black, far=False)[0].tall, Matrix.Identity(4))
    if box:
        crate = beam(0.17 * k, 0.28 * k, 0.20 * k, box, 'armour', name='ammunition', bevel=0.008, rough=0.002, far=None)
        out += put(crate, T((0.135 * k, 0.0, -0.10 * k)))
    return out

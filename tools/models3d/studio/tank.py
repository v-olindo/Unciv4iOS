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
                    stage.turn(f'run{s}{k}', x=-math.degrees(way / (w[2] + half)) if False else math.degrees(way / (w[2] + half)))
                else:
                    mine = [(p, q) for (_, p, _), (_, q, run) in zip(self.path, self.path[1:]) if run == k]
                    a, b = mine[0][0], mine[-1][1]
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

def clips(stage, gear, recoil=0.30, commander=None, hatch=None, muzzle=None):
    """[commander]: where he stands, in metres of the tank: (x, y, z of his feet)"""
    from moves import CHEST, falling
    from stage import At, Free, On, Pose, smooth
    def soft(a, b, t): return smooth(min(1, max(0, (t - a) / (b - a))))
    k = stage.k
    men = len(stage.men)
    look = [(0, 0), (2.2, 16), (4.6, 16), (7.0, -11), (9.5, -11), (12.0, 0)]
    def traverse(t):
        for (t0, a), (t1, b) in zip(look, look[1:]):
            if t <= t1: return a + (b - a) * smooth((t - t0) / (t1 - t0))
        return 0
    def idle(st, t):
        st.turn('turret', z=traverse(t))
        st.turn('gun', x=-1.2 * math.sin(2 * math.pi * t / 6))
        st.shift('hull', z=0.004 * math.sin(2 * math.pi * t * 2))  # the engine ticks over
    def man(t, turn=0.0, up=0.0, head=(0, 0, 0), lean=4, R=None, L=None):
        """He stands in the turret: his place goes round with it"""
        m = stage.whole('turret')
        at = m @ Vector(commander)
        c = m.to_3x3() @ Vector((0, -1, 0))
        return Pose(at=(at.x, at.y, math.degrees(math.atan2(c.x, -c.y)) + turn), trunk=(lean, 0, 0), look=head, sink=-at.z / stage.men[0].scale - up + 0.02, R=R, L=L)
    return soft, idle, man

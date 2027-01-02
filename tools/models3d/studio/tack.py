"""
What animals wear: bridles with the bits of their people, saddle cloths and pads, girths, breast straps, cruppers, discs and tassels. Every strap lies where it is cast onto the animal's own surface,
found from the bones of its head and trunk, so it fits any build. Who had what, and since when: docs/ios-port/units/Mounted.md. Stirrups do not exist before the 4th century AD and are not here but in stirrups().
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import craft
import materials as M


class Head:
    """Places on a horse's head: [along] from the poll to the lips, 0 to 1, [under]: towards the throat, in metres of the sculpt"""
    def __init__(self, h):
        a, b = h.at('poll'), h.at('poll', True)
        self.a, self.way, self.size = a, (b - a).normalized(), (b - a).length / 0.481
        self.under = Vector((0, -self.way.z, self.way.y))
        if self.under.z > 0: self.under.negate()
        self.long = (b - a).length

    def spot(self, along, under=0.0, x=0.0): return self.a + self.way * along * self.long + self.under * under * self.size + Vector((x * self.size, 0, 0))


CROWN, MOUTH, THROAT, BROW, NOSE = (-0.14, -0.078), (0.886, 0.046), (0.115, 0.118), (0.115, -0.125), (0.66, -0.06)


def _loop(tree, a, b, count=72, off=0.004, reach=0.45):
    """All around in the plane that goes through a, b and straight across: (points, normals)"""
    axis = Vector((1, 0, 0)).cross(b - a).normalized()
    return craft.around(tree, (a + b) / 2, axis, count=count, off=off, reach=reach)


def _stretch(points, normals, keep):
    """The longest run of points that are [keep], of a loop"""
    n = len(points)
    flags = [keep(p) for p in points]
    if all(flags): return points, normals
    best, start = (0, 0), None
    for s in range(n):
        if flags[s] and not flags[s - 1]:
            k = 0
            while flags[(s + k) % n]: k += 1
            best = max(best, (k, s))
    k, s = best
    at = [(s + i) % n for i in range(k)]
    return [points[i] for i in at], [normals[i] for i in at]


def disc(at, out, size, look, name='disc', dome=0.30, rim=True):
    """A turned plate with a boss, as phalerae are"""
    profile = [(0.0, size * dome), (size * 0.18, size * dome * 0.92), (size * 0.34, size * 0.12), (size * 0.72, size * 0.10), (size * 0.82, size * 0.17), (size * 0.95, size * 0.16), (size, size * 0.06), (size * 0.98, 0.0), (0.0, 0.0)]
    if not rim: profile = [(0.0, size * dome), (size * 0.5, size * dome * 0.78), (size * 0.85, size * dome * 0.4), (size, 0.0), (0.0, 0.0)]
    d = craft.lathe(profile, name, look, 28)
    d.data.transform(Matrix.Translation(at) @ out.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    return d


def tassel(at, long, look, cap=None, thick=0.011, sway=(0, 0, 0), name='tassel'):
    """A bound bunch of wool: a knob, and strands below it"""
    things = [craft.lathe([(0.0, thick * 1.1), (thick * 0.8, thick * 0.7), (thick, 0.0), (thick * 0.75, -thick), (0.0, -thick)], name, cap or look, 12)]
    craft.move(things[0], at=at)
    for i in range(9):
        a = i * 2.4
        r = thick * 0.8 * math.sqrt((i + 0.5) / 9)
        out = Vector((math.cos(a), math.sin(a), 0))
        things.append(craft.rope([at + out * r * 0.6 - Vector((0, 0, thick * 0.6)), at + out * r * 1.5 - Vector((0, 0, long * 0.5)) + Vector(sway) * 0.4, at + out * r * 1.7 - Vector((0, 0, long * (0.92 + 0.12 * math.sin(i * 1.7)))) + Vector(sway)],
                                 [thick * 0.34, thick * 0.36, thick * 0.20], name, look, sides=1))
    return things


def bridle(h, leather, metal, bit='disc', wide=0.020, discs=True, browband=True, noseband=True, throat=True, disc_size=0.022, second=None):
    """(things, {side: where the rein is tied}). [bit]: 'disc': round cheek plates with a jointed mouthpiece, 'bars': straight bars with two holes, 's': curved ones, 'ring': loose rings"""
    head, tree, s = Head(h), h.tree, h.size
    things, tied = [], {}
    thick = 0.0045
    crown, mouth = head.spot(*CROWN), head.spot(*MOUTH)
    points, normals = _loop(tree, crown, mouth, 90)
    limit = lambda p: (p - head.a).dot(head.way) < MOUTH[0] * head.long - 0.016 * s
    cheek = _stretch(points, normals, limit)
    things.append(craft.strap(*cheek, wide * s, thick, 'cheek strap', leather))
    def crossing(a, b):
        """Where another strap meets the cheek straps: by side, (place, normal)"""
        out = {}
        for p, n in zip(*cheek):
            side = 'L' if p.x > 0 else 'R'
            far = abs((p - a).dot(Vector((1, 0, 0)).cross(b - a).normalized()))
            if abs(p.x) > 0.02 * s and (side not in out or far < out[side][2]): out[side] = (p, n, far)
        return {k: v[:2] for k, v in out.items()}
    spots = []
    if browband:
        a, b = head.spot(*BROW), head.spot(0.10, 0.03)
        cross = crossing(a, b)
        edge = min((c[0] - a).dot((b - a).normalized()) for c in cross.values())
        run = _stretch(*_loop(tree, a, b), lambda p: (p - a).dot((b - a).normalized()) < edge + 0.004)
        things.append(craft.strap(*run, wide * s * 0.95, thick, 'brow band', second or leather))
        spots += list(cross.values())
    if noseband:
        a, b = head.spot(*NOSE), head.spot(NOSE[0] - 0.02, 0.10)
        things.append(craft.strap(*_loop(tree, a, b, 56), wide * s, thick, 'nose band', leather, closed=True))
        spots += list(crossing(a, b).values())
    if throat:
        a, b = head.spot(-0.10, -0.07), head.spot(*THROAT)
        things.append(craft.strap(*_loop(tree, a, b, 64, 0.006), wide * s * 0.72, thick, 'throat strap', leather, closed=True))
    if discs:
        for p, n in spots: things.append(disc(p + n * 0.003, n, disc_size * s, metal))
    for side, k in (('L', 1), ('R', -1)):
        end = min((p for p in cheek[0] if p.x * k > 0), key=lambda p: -(p - head.a).dot(head.way))
        out = Vector((k, -0.25, 0)).normalized()
        at = end + head.way * 0.016 * s + out * 0.006 * s
        if bit == 'disc':
            things.append(disc(at, out, 0.034 * s, metal, 'cheek plate', 0.35))
        elif bit == 'ring':
            things.append(ring(at, out, 0.030 * s, 0.0042 * s, metal))
        else:
            up = (-head.way * 0.25 - head.under).normalized()
            bend = (0.0, 0.012, 0.0, -0.012, 0.0) if bit == 's' else (0, 0, 0, 0, 0)
            line = [at + up * t * 0.080 * s + head.way * b * 1.6 * s + out * 0.004 for t, b in zip((-1, -0.5, 0, 0.5, 1), bend)]
            things.append(craft.rope(line, [0.0050 * s, 0.0062 * s, 0.0070 * s, 0.0062 * s, 0.0050 * s], 'cheek bar', metal))
            for e in (line[0], line[-1]): things.append(disc(e - out * 0.004, out, 0.0085 * s, metal, 'knob', 0.8, rim=False))
            for t in (-1, 1): things.append(craft.rope([end - head.way * 0.030 * s + out * 0.003, at + up * t * 0.034 * s + out * 0.006], 0.0052 * s, 'forked strap', leather))
        things.append(craft.rope([at, at - out * 0.030 * s], 0.0060 * s, 'mouthpiece', metal))
        tied[side] = at + out * 0.006 * s + head.under * 0.014 * s
    return things, tied


def ring(at, out, size, thick, look, name='ring'):
    x = out.orthogonal().normalized()
    y = out.cross(x)
    return craft.rope([at + x * math.cos(a) * size + y * math.sin(a) * size for a in [2 * math.pi * i / 16 for i in range(16)]], thick, name, look, closed=True)


def reins(h, tied, hand, look, wide=0.014, knot=True):
    """
    From the bit past the neck to the hand that holds them, and the end that hangs from it. Returns (things, weights): each place belongs to head and hand by how near it is to either, so they stay taut whatever both do.
    """
    things = []
    for side, k in (('L', 1), ('R', -1)):
        a, b = tied[side], hand
        rows = []
        for i in range(13):
            t = i / 12
            p = a.lerp(b, t) + Vector((0, 0, -0.085 * 4 * t * (1 - t)))
            near, normal, _, far = h.tree.find_nearest(p)
            if near is not None and (p - near).dot(normal) < 0.016: p = near + normal * 0.016
            rows.append(p)
        things.append(craft.strap(rows, [Vector((k, 0, 0.35)).normalized()] * 13, wide, 0.0040, 'rein', look))
    if knot:
        things.append(craft.rope([hand, hand + Vector((0.010, 0.030, -0.05)), hand + Vector((0.022, 0.045, -0.15)), hand + Vector((0.015, 0.040, -0.24))], [0.008, 0.007, 0.007, 0.005], 'rein end', look))
    mouth = (tied['L'] + tied['R']) / 2
    def weights(p, w):
        t = max(0.0, min(1.0, (p - mouth).dot(hand - mouth) / (hand - mouth).length_squared))
        if t > 0.985: return {'handL': 1.0}
        return {'poll': 1 - t, 'handL': t} if t > 0.03 else {'poll': 1.0}
    return things, weights


# --- On the back

def _across(h, y, count=121, off=0.006):
    """Over the back at one place along the trunk, from its right side to its left: (how far down along the coat, place, normal)"""
    middle = Vector((0, y, h.at('body').z - 0.18 * h.size))
    rows = []
    for i in range(count):
        a = math.radians(-118 + 236 * i / (count - 1))  # 0: straight up
        out = Vector((math.sin(a), 0, math.cos(a)))
        hit, normal, _, _ = h.tree.ray_cast(middle + out * 0.8, -out)
        if hit is None: continue
        if normal.dot(out) < 0: normal = -normal
        rows.append((hit + normal * off, normal))
    top = min(range(len(rows)), key=lambda i: abs(rows[i][0].x))
    far = [0.0] * len(rows)
    for i in range(top + 1, len(rows)): far[i] = far[i - 1] + (rows[i][0] - rows[i - 1][0]).length
    for i in range(top - 1, -1, -1): far[i] = far[i + 1] - (rows[i][0] - rows[i + 1][0]).length
    return [(f, *r) for f, r in zip(far, rows)]


def spread(h, front, rear, drop, look, name='saddle cloth', off=0.006, thick=0.006, edge=None, columns=61, rows=33, folds=0.006, pad=None):
    """
    A cloth over the back, cut as it lies: [front], [rear]: places along the trunk, [drop]: how far down each side, a number or a function of (share from front to rear) → metres.
    [edge]: teeth, steps or scallops, as function (share along the edge) → metres added. [pad]: thickness of stuffing by (share along, metres down) → metres.
    """
    b = bmesh.new()
    where = b.verts.layers.float_vector.new('where')
    grid = []
    for i in range(columns):
        t = i / (columns - 1)
        y = front + (rear - front) * t
        line = _across(h, y, off=off)
        fs = [r[0] for r in line]
        long = (drop(t) if callable(drop) else drop) + (edge(t) if edge else 0)
        row = []
        for j in range(rows):
            d = (2 * j / (rows - 1) - 1) * long
            k = next((n for n in range(1, len(fs)) if fs[n] >= d), len(fs) - 1)
            f = (d - fs[k - 1]) / max(1e-6, fs[k] - fs[k - 1])
            p, n = line[k - 1][1].lerp(line[k][1], f), line[k - 1][2].lerp(line[k][2], f).normalized()
            low = max(0.0, abs(d) / long - 0.45)
            p = p + n * (folds * low * (1 + math.sin(t * 17 + (2 if d > 0 else 0))) + (pad(t, abs(d)) if pad else 0))
            v = b.verts.new(p)
            v[where] = Vector((t, abs(d) / long, long * (1 - abs(d) / long)))
            row.append(v)
        grid.append(row)
    for i in range(columns - 1):
        for j in range(rows - 1): b.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if sum(f.normal.z for f in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
    cloth = craft.from_bmesh(b, name, look)
    craft.modify(cloth, 'SUBSURF', levels=1)
    craft.settle(cloth)
    return cloth


def girth(h, y, leather, wide=0.045, off=0.010, over=None):
    """Around the barrel behind the elbows; over cloth and pad if [over] is given"""
    tree = over or h.tree
    points, normals = craft.around(tree, (0, y, h.at('body').z - 0.18 * h.size), (0, 1, 0), count=90, off=off, reach=0.9)
    return craft.strap(points, normals, wide * h.size, 0.005, 'girth', leather, closed=True)


def breast(h, y, leather, wide=0.034, drop=0.0, over=None, off=0.008):
    """From one side of the saddle around the chest to the other: (strap, points, normals)"""
    shoulder = h.at('foreBladeL', True)
    front = Vector((0, shoulder.y - 0.10 * h.size, shoulder.z + (0.03 - drop) * h.size))
    back = Vector((0, y, h.at('body').z - 0.02 * h.size))
    points, normals = _loop(over or h.tree, front, back, 110, off, 0.9)
    points, normals = _stretch(points, normals, lambda p: p.y < y + 0.02)
    return craft.strap(points, normals, wide * h.size, 0.005, 'breast strap', leather), points, normals


def crupper(h, y, leather, wide=0.026, low=0.16, over=None, off=0.008):
    """From the rear of the saddle around the quarters under the tail: (strap, points, normals)"""
    dock = h.at('tail')
    back = Vector((0, dock.y + 0.05 * h.size, dock.z - low * h.size))
    front = Vector((0, y, h.at('croup').z + 0.02 * h.size))
    points, normals = _loop(over or h.tree, front, back, 110, off, 0.9)
    points, normals = _stretch(points, normals, lambda p: p.y > y - 0.02)
    return craft.strap(points, normals, wide * h.size, 0.005, 'crupper', leather), points, normals


def along(points, normals, shares):
    """Places on a strap, by share of its length: [(place, normal)]"""
    far = [0.0]
    for a, b in zip(points, points[1:]): far.append(far[-1] + (b - a).length)
    out = []
    for s in shares:
        k = min(range(len(far)), key=lambda i: abs(far[i] - s * far[-1]))
        out.append((points[k].copy(), normals[k].copy()))
    return out


def knotted(h, color, band=None, size=1.0):
    """A tail bound up for riding: the dock wrapped, the rest looped into a knot"""
    look = M.strands('mane %.3f %.3f' % color[:2], color, 1.5, rough=0.45)
    a, b = h.at('tail'), h.at('tail2')
    down = Vector((0, 0.02, -1)).normalized()
    line = [a + Vector((0, 0.030, 0.010)), a.lerp(b, 0.55) + Vector((0, 0.024, 0)), b + Vector((0, 0.012, 0)), b + down * 0.12 * h.size, b + down * 0.20 * h.size]
    things = [craft.rope(line, [0.040 * size, 0.046 * size, 0.042 * size, 0.040 * size, 0.030 * size], 'tail', look, sides=6)]
    for i, (r, t) in enumerate(((0.062, 0.030), (0.050, 0.034), (0.040, 0.026))):
        c = b + down * (0.16 + 0.055 * i) * h.size
        things.append(craft.rope([c + Vector((math.cos(k) * r, 0.01 + math.sin(k) * r, 0.014 * math.sin(k * 2 + i))) for k in [2 * math.pi * j / 10 for j in range(10)]], t * size, 'tail', look, closed=True, sides=4))
    for t in things: craft.lumps(t, 0.010, 0.030, 3)
    loose = craft.coat(things[0], 900, 0.20 * h.size, 'tail', look, flow=(0, 0.02, -1), lift=0.25, curl=0.10, thick=0.0018, seed=4, where=lambda p: p.z < b.z - 0.10 * h.size, steps=7, clump=0.6)
    things.append(loose)
    if band:
        things.append(ring(b + down * 0.125 * h.size, down, 0.047 * size, 0.010, band, 'tail band'))
    return things

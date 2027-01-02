"""
What aircraft are made of, for works.py: fuselages from stations as they are measured in photographs, wings with a real section, ribs that show through cloth, propellers with twisted blades, wheels, struts, glass with its
frames, and the marks painted on all of it. Coordinates as everywhere: x to its left, y to its rear, z up, in metres of the aircraft, nose towards -y.
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import finish as F
from hard import *
from hard import _tube
from tank import put_all


def _piped(points, *more): return _tube([Vector(p) for p in points], *more)


# --- Materials

def doped(name, color, second=None, along='y', streak=6.0, rough=0.55, dirt=0.35, below=None):
    """Cloth drawn tight with dope: a dull gloss, brushed on in streaks. [second]: what shines through between them. [along]: the way of the brush, or 'ring': around the body. [below]: another colour on what looks down"""
    m, tree, shader = F._new(name, rough)
    if not tree: return m
    where = tree.nodes.new('ShaderNodeAttribute')
    where.attribute_name = 'whole'
    move = tree.nodes.new('ShaderNodeMapping')
    move.inputs['Scale'].default_value = {'x': (0.5, streak, streak), 'y': (streak, 0.5, streak), 'z': (streak, streak, 0.5), 'ring': (0.5, streak, 0.5)}[along]
    tree.links.new(where.outputs['Vector'], move.inputs[0])
    brush = F._noise(tree, move.outputs[0], 1.0, 6, 0.62)
    base = F._ramp(tree, brush, (0.32, tuple(c * 0.82 for c in color)), (0.60, color), (0.74, second or tuple(min(1, c * 1.15) for c in color)))
    weave = F._noise(tree, F._own(tree), 300, 2, 0.5)
    if below:
        _, way = F._world(tree)
        base = F._blend(tree, base, below, F._between(tree, way[2], -0.02, -0.10))
    base = F._mixed(tree, base, F._ramp(tree, F._noise(tree, F._own(tree), 2.2, 7, 0.65), (0.32, (0.74, 0.70, 0.64)), (0.58, (1, 1, 1))), k=dirt * 2)
    base = F._mixed(tree, base, F._ramp(tree, F._open(tree, 0.05, 0.3, 0.95), (0.0, (0.40, 0.36, 0.31)), (1.0, (1, 1, 1))))
    tree.links.new(base, shader.inputs['Base Color'])
    F._bump(tree, shader, weave, 0.0004, 0.4)
    return m


def skinned(name, color, second=None, third=None, rough=0.42, chips=0.25, dirt=0.35, bare=(0.46, 0.47, 0.48), **more):
    """Painted sheet metal of an aircraft: smoother than a tank, worn to bright metal where people climb"""
    return F.paint(name, color, second, third, rough=rough, chips=chips, under=(0.20, 0.19, 0.09), bare=bare, dust=dirt * 0.5, mud=0.0, height=0.0, streaks=dirt, cast=0, grime=0.5, **more)


def bright(name, color=(0.50, 0.51, 0.52), rough=0.30):
    """Bare aluminium: each sheet a little different, dull where the wind brings dirt"""
    return F.iron(name, color, rough=rough, rust=0.0, beaten=0, dust=0.05, mud=0, worn=None, scale=0.35)


# --- Bodies

def _spline(rows, t):
    """Smooth between rows of numbers, without running over at the ends"""
    n = len(rows)
    i = max(0, min(n - 2, int(t)))
    u = t - i
    a, b = rows[i], rows[i + 1]
    def slope(j, k):
        if j <= 0 or j >= n - 1: return 0.0 if n < 3 else (rows[min(n - 1, j + 1)][k] - rows[max(0, j - 1)][k]) * (0.5 if 0 < j < n - 1 else 0.9)
        d0, d1 = rows[j][k] - rows[j - 1][k], rows[j + 1][k] - rows[j][k]
        if d0 * d1 <= 0: return 0.0
        return 2 * d0 * d1 / (d0 + d1)  # so that nothing bulges beyond what was measured
    out = []
    for k in range(len(a)):
        m0, m1 = slope(i, k), slope(i + 1, k)
        h = u * u
        g = h * u
        out.append(a[k] * (2 * g - 3 * h + 1) + m0 * (g - 2 * h + u) + b[k] * (-2 * g + 3 * h) + m1 * (g - h))
    return out


class Body:
    """
    A fuselage, a cowling, a nacelle, a bomb. [stations]: (y, half width, top, bottom[, height of the greatest width, how square above, how square below, x of the middle]) from front to rear; 2 is an ellipse, 5 nearly a box.
    """
    def __init__(self, stations, x=0.0):
        full = []
        for s in stations:
            y, w, top, low, *rest = s
            mid = rest[0] if len(rest) > 0 and rest[0] is not None else (top + low) / 2
            full.append([y, w, top, low, mid, rest[1] if len(rest) > 1 else 2.0, rest[2] if len(rest) > 2 else 2.0, x + (rest[3] if len(rest) > 3 else 0.0)])
        self.rows = full

    def row(self, y):
        t = 0.0
        for i in range(len(self.rows) - 1):
            a, b = self.rows[i][0], self.rows[i + 1][0]
            if y <= b or i == len(self.rows) - 2: t = i + min(1, max(0, (y - a) / max(1e-9, b - a))); break
        r = _spline(self.rows, t)
        r[0] = y
        return r

    def at(self, y, angle, out=0.0):
        """A place on its skin: [angle] in degrees from the top, to the left"""
        _, w, top, low, mid, above, below, x = self.row(y)
        a = math.radians(angle)
        c, s = math.cos(a), math.sin(a)
        high, p = (top - mid, above) if c >= 0 else (mid - low, below)
        r = (abs(s / max(1e-6, w)) ** p + abs(c / max(1e-6, high)) ** p) ** (-1 / p)
        return Vector((x + s * (r + out), y, mid + c * (r + out)))

    def over(self, x, y):
        """How high its upper side is there"""
        _, w, top, _, mid, above, _, x0 = self.row(y)
        return mid + (top - mid) * max(0.0, 1 - min(1, abs(x - x0) / w) ** above) ** (1 / above)

    def ring(self, y, n, out=0.0, first=0.0):
        """[n]: points around it, 'boxed' for a body with flat sides, whose corners have to be met, or a list of degrees"""
        if n == 'boxed':
            _, w, _, low, mid, *_ = self.row(y)
            corner = 180 - math.degrees(math.atan2(w, mid - low))
            n = [0, 45, 90, corner, -corner, -90, -45]
        return [self.at(y, a, out) for a in (n if isinstance(n, (list, tuple)) else [first + 360 * k / n for k in range(n)])]

    def skin(self, look, made_of='armour', low_rings=None, sides=12, far_sides=6, name='fuselage', ends=(True, True), far=True, dense=1.0, team=1.0, step=0.05, high_sides=72, first=0.0, front=None, rear=None, sharp=50, holes=()):
        """[low_rings]: y of the rings of the low mesh, or those of the stations. [front], [rear]: a part only. [holes]: functions of (fine or not) → something that is cut out of it, with the look its walls shall have"""
        y0, y1 = self.rows[0][0] if front is None else front, self.rows[-1][0] if rear is None else rear
        def tube(ys, n, caps=ends):
            b = bmesh.new()
            rings = [[b.verts.new(p) for p in self.ring(y, n, first=first)] for y in ys]
            m = len(rings[0])
            for p, q in zip(rings, rings[1:]):
                for i in range(m): b.faces.new((p[i], q[i], q[(i + 1) % m], p[(i + 1) % m]))
            if caps[0]: b.faces.new(rings[0])
            if caps[1]: b.faces.new(list(reversed(rings[-1])))
            bmesh.ops.recalc_face_normals(b, faces=b.faces)
            return b
        n = max(8, int((y1 - y0) / step))
        marks = [r[0] for r in self.rows if y0 + 1e-6 < r[0] < y1 - 1e-6]
        ys = sorted({y0, y1, *marks, *(y0 + (y1 - y0) * i / n for i in range(n + 1))})
        high = mesh(tube(ys, high_sides), name + ' high', look, sharp=sharp)
        rings = sorted({y0, y1, *(low_rings if low_rings is not None else marks)})
        low = mesh(tube(rings, sides), name, sharp=sharp)
        distant = None
        if far:
            keep = rings if len(rings) <= 5 else [rings[0], *rings[1:-1:2], rings[-1]]
            distant = mesh(tube(keep, far_sides), name + ' far', sharp=sharp)
        for hole in holes:
            cut(high, hole(True))
            cut(low, hole(False))
        return [Bit(low, [high], made_of, distant, dense, team)]

    def band(self, y, wide, look, out=0.002, first=0, last=360, name='band', steps=48):
        """Painted around it, tall only"""
        b = bmesh.new()
        rows = [[b.verts.new(self.at(q, first + (last - first) * i / steps, out)) for i in range(steps + 1)] for q in [y - wide / 2 + wide * k / max(1, int(wide / 0.04) + 1) for k in range(int(wide / 0.04) + 2)]]
        for p, q in zip(rows, rows[1:]):
            for i in range(steps): b.faces.new((p[i], q[i], q[i + 1], p[i + 1]))
        return craft.from_bmesh(b, name, look)

    def line(self, path, look, r=0.005, name='seam', out=0.0):
        """A seam along (y, angle) on its skin, tall only"""
        fine = []
        for (y0, a0), (y1, a1) in zip(path, path[1:]):
            n = max(2, int((abs(y1 - y0) + abs(a1 - a0) / 90) / 0.06))
            fine += [self.at(y0 + (y1 - y0) * k / n, a0 + (a1 - a0) * k / n, out) for k in range(n)]
        fine.append(self.at(*path[-1], out))
        return mesh(_piped(fine, r, 5), name, look)

    def marked(self, things, side, far=0.6, lift=0.002):
        """Lays painted shapes onto it from that [side]: 1 left, -1 right, 'top', 'low'"""
        return things


# --- Wings

def section(n, thick, camber=0.02, at=0.4, blunt=1.0, flat=0.0):
    """Points of a wing's section for a chord of 1, from the trailing edge over the upper side to the nose and back below: NACA's four digits. [flat] 1: with a flat underside"""
    out = []
    def half(x): return 5 * thick * (0.2969 * blunt * math.sqrt(x) - 0.1260 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1036 * x ** 4)
    def mean(x): return camber / at ** 2 * (2 * at * x - x * x) if x < at else camber / (1 - at) ** 2 * (1 - 2 * at + 2 * at * x - x * x)
    xs = n if isinstance(n, (list, tuple)) else [0.5 * (1 - math.cos(math.pi * k / n)) for k in range(n + 1)]
    for x in reversed(xs): out.append((x, mean(x) + half(x)))
    for x in xs[1:]:
        low = mean(x) - half(x)
        out.append((x, low * (1 - flat) + flat * max(low, -0.012 - 0.02 * math.sin(math.pi * min(1, x * 3)) * (x < 0.33))))
    return out


LOW_MARKS = [0.0, 0.06, 0.30, 0.70, 1.0]


class Wing:
    """
    [rows]: (x, leading edge y, trailing edge y, z of the nose[, thickness as a share of the chord, twist in degrees]) from the root to the tip, for the left one. A fin is a wing that was turned upright.
    """
    def __init__(self, rows, thick=0.12, camber=0.02, flat=0.0, blunt=1.0, at=0.4):
        self.rows = [[*r, *([thick, 0.0][len(r) - 4:])] for r in rows]
        self.camber, self.flat, self.blunt, self.at_ = camber, flat, blunt, at

    def row(self, x):
        for a, b in zip(self.rows, self.rows[1:]):
            if x <= b[0] + 1e-9 or b is self.rows[-1]:
                k = min(1, max(0, (x - a[0]) / max(1e-9, b[0] - a[0])))
                return [p + (q - p) * k for p, q in zip(a, b)]

    def at(self, x, share, upper=True, out=0.0):
        """A place on its skin: [share] of the chord from the nose"""
        r = self.row(x)
        pts = self._ring(r, [0.0, max(1e-4, share)])
        return pts[0 if upper else 2] + Vector((0, 0, out if upper else -out))

    def _ring(self, r, xs, rib=1.0):
        x, lead, trail, z, thick, twist = r
        chord = trail - lead
        a = math.radians(twist)
        out = []
        for u, v in section(xs, thick * rib, self.camber, self.at_, self.blunt, self.flat):
            y, h = u * chord, v * chord
            out.append(Vector((x, lead + y * math.cos(a) + h * math.sin(a), z - y * math.sin(a) + h * math.cos(a))))
        return out

    def skin(self, look, made_of='armour', ribs=0.0, sag=0.06, scallop=0.0, name='wing', dense=1.0, team=1.0, low_x=None, far_x=None, marks=LOW_MARKS, step=0.05, fine=22, closed=(True, True), far=True):
        """[ribs]: metres between ribs that show through the cloth, [sag]: how much thinner it is between them, [scallop]: metres the trailing edge is drawn in between them"""
        def shell(xs, chordwise, ribbed):
            b = bmesh.new()
            rings = []
            for x in xs:
                r = list(self.row(x))
                hollow = math.sin(math.pi * ((x - self.rows[0][0]) / ribs % 1)) ** 2 if ribs and ribbed else 0.0
                r[2] -= scallop * hollow
                rings.append([b.verts.new(p) for p in self._ring(r, chordwise, 1 - sag * hollow)])
            n = len(rings[0])
            for p, q in zip(rings, rings[1:]):
                for i in range(n - 1): b.faces.new((p[i], p[i + 1], q[i + 1], q[i]))
                b.faces.new((p[n - 1], p[0], q[0], q[n - 1]))
            if closed[0]: b.faces.new(rings[0])
            if closed[1]: b.faces.new(list(reversed(rings[-1])))
            bmesh.ops.recalc_face_normals(b, faces=b.faces)
            return b
        x0, x1 = self.rows[0][0], self.rows[-1][0]
        n = max(6, int((x1 - x0) / (step if not ribs else ribs / 6)))
        own = [r[0] for r in self.rows]
        xs = sorted({*own, *(x0 + (x1 - x0) * i / n for i in range(n + 1))})
        smooth = [0.5 * (1 - math.cos(math.pi * k / fine)) for k in range(fine + 1)]
        high = mesh(shell(xs, smooth, True), name + ' high', look, sharp=40)
        low = mesh(shell(sorted(low_x or own), marks, False), name, sharp=40)
        ends = sorted(far_x or ([own[0], own[-1]] if len(own) < 4 else [own[0], own[len(own) // 2], own[-1]]))
        return [Bit(low, [high], made_of, mesh(shell(ends, [0.0, 0.30, 1.0], False), name + ' far', sharp=40) if far else None, dense, team)]

    def line(self, path, look, upper=True, r=0.005, name='gap'):
        """A gap or seam along (x, share of the chord)"""
        pts = []
        for (x0, s0), (x1, s1) in zip(path, path[1:]):
            n = max(1, int((abs(x1 - x0) + abs(s1 - s0)) / 0.12))
            pts += [self.at(x0 + (x1 - x0) * k / n, s0 + (s1 - s0) * k / n, upper) for k in range(n)]
        pts.append(self.at(*path[-1], upper))
        return mesh(_piped(pts, r, 5), name, look)

    def both(self, path, look, r=0.005): return [self.line(path, look, True, r), self.line(path, look, False, r)]


def cut(thing, tool):
    """Takes [tool] out of [thing]: what is left open has the walls and the look of the tool"""
    bpy.context.view_layer.update()
    m = craft.modify(thing, 'BOOLEAN', operation='DIFFERENCE', object=tool, solver='EXACT')
    if hasattr(m, 'material_mode'): m.material_mode = 'TRANSFER' if tool.data.materials else 'INDEX'
    craft.settle(thing)
    bpy.data.objects.remove(tool)
    return thing


def pit(outline, low, high, look, taper=1.0):
    """For holes: an upright prism over (x, y) from [low] to [high]. [taper]: how much wider it is above"""
    def made(fine):
        b = bmesh.new()
        points = outline if fine or len(outline) < 13 else outline[::2]
        cx, cy = (sum(p[i] for p in points) / len(points) for i in (0, 1))
        a, c = ([b.verts.new((cx + (x - cx) * k, cy + (y - cy) * k, z)) for x, y in points] for z, k in ((low, 1.0), (high, taper)))
        n = len(points)
        for i in range(n): b.faces.new((a[i], a[(i + 1) % n], c[(i + 1) % n], c[i]))
        b.faces.new(list(reversed(a)))
        b.faces.new(c)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        return mesh(b, 'pit', look if fine else None, sharp=40)
    return made


def oval(x, y, wide, long, steps=20, square=2.0):
    def power(v): return math.copysign(abs(v) ** (2 / square), v)
    return [(x + power(math.cos(2 * math.pi * k / steps)) * wide, y + power(math.sin(2 * math.pi * k / steps)) * long) for k in range(steps)]


def laid(things, target, way, far=1.2, lift=0.003):
    """Painted shapes that lie flat in x and y, brought before a surface with [way] and pressed onto it"""
    things = things if isinstance(things, list) else [things]
    for t in things: t.matrix_world = way @ t.matrix_world
    bpy.context.view_layer.update()
    return onto(things, target, far=far, lift=lift)


def rect(wide, long, look, name='field'): return decal([[(-wide / 2, -long / 2), (wide / 2, -long / 2), (wide / 2, long / 2), (-wide / 2, long / 2)]], look, name=name, lift=-0.001)


def lifted(w, up):
    """Everything that was built on the ground, to where it flies"""
    done = set()
    for p in w.parts:
        if id(p.bit) in done: continue
        done.add(id(p.bit))
        put([p.bit], T((0, 0, up)))


def disc(r, look, steps=40, inner=0.0, name='disc'):
    if not inner: return decal([[(math.cos(2 * math.pi * k / steps) * r, math.sin(2 * math.pi * k / steps) * r) for k in range(steps)]], look, name=name)
    return decal([[(math.cos(a) * inner, math.sin(a) * inner), (math.cos(a) * r, math.sin(a) * r), (math.cos(b) * r, math.sin(b) * r), (math.cos(b) * inner, math.sin(b) * inner)] for a, b in ((2 * math.pi * k / steps, 2 * math.pi * (k + 1) / steps) for k in range(steps))], look, name=name)


def cross(size, look, edge, bar=0.30, flare=0.12, rim=0.05):
    """The late iron cross of 1918: bars that widen a little to their ends, a white edge"""
    def shape(s, b, f): return [[(-b / 2, 0), (-b / 2 - f / 2, s / 2), (b / 2 + f / 2, s / 2), (b / 2, 0), (b / 2 + f / 2, -s / 2), (-b / 2 - f / 2, -s / 2)], [(0, -b / 2), (s / 2, -b / 2 - f / 2), (s / 2, b / 2 + f / 2), (0, b / 2), (-s / 2, b / 2 + f / 2), (-s / 2, -b / 2 - f / 2)]]
    return [decal(shape(size + 2 * rim, bar * size + 2 * rim, flare * size), edge, name='cross edge', lift=0.001), decal(shape(size, bar * size, flare * size), look, name='cross', lift=0.004)]


def plate(outline, thick, look, ribs=(), far='low', name='tail', made_of='armour', team=1.0, low=None):
    """A thin surface with a round edge, lying in x and y, its middle at z 0: tails of cloth over tube. [ribs]: lines ((x, y), (x, y)) that show"""
    bits = put(sheet(outline if low is None else low, thick * 0.9, look, made_of, name=name, far=far, team=team), T((0, 0, -0.45 * thick)))
    bits[0].tall = put(sheet(outline, thick * 0.62, look, bevel=0.002, far=None), T((0, 0, -0.31 * thick)))[0].tall + [mesh(_piped([(x, y, 0.0) for x, y in outline], thick * 0.5, 8, True), 'edge', look)]
    for (x0, y0), (x1, y1) in ribs:
        for s in (1, -1): bits[0].tall.append(mesh(_piped([(x0, y0, s * thick * 0.25), (x1, y1, s * thick * 0.25)], thick * 0.20, 6), 'rib', look))
    return bits


# --- Propellers, wheels, struts

def propeller(radius, blades, look, chord, twist=(58, 18), thick=0.10, hub=None, spinner=None, tip_look=None, made_of='timber', name='propeller', root=0.10, low_steps=4):
    """It stands in x and z, its axis is y. [chord]: of a share of the radius → metres; [twist]: degrees at the root and at the tip against the plane it turns in"""
    def blade(us, n, sharp_):
        b = bmesh.new()
        rings = []
        for u in us:
            r, c = root + (radius - root) * u, chord(u)
            a = math.radians(twist[0] + (twist[1] - twist[0]) * u ** 0.6)
            t = thick * (1.9 - 1.3 * u)
            ring = []
            for q in range(n):
                w = 2 * math.pi * q / n
                x, h = 0.5 * c * math.cos(w), 0.5 * c * t * math.sin(w) * (1.25 if math.sin(w) > 0 else 0.55)
                ring.append(b.verts.new((x * math.cos(a) + h * math.sin(a), -h * math.cos(a) + x * math.sin(a), r)))
            rings.append(ring)
        for p, q in zip(rings, rings[1:]):
            for i in range(n): b.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i]))
        b.faces.new(list(reversed(rings[0])))
        b.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        return b
    fine = [k / 30 for k in range(31)]
    out = []
    high = [mesh(blade(fine, 20, 60), name + ' high', look, sharp=60)]
    if tip_look: high.append(mesh(_scaled(blade([k / 30 for k in range(28, 31)], 20, 60), 1.0), 'tip', tip_look, sharp=60))
    low = mesh(blade([0.0, 0.30, 0.65, 0.92, 1.0][:low_steps + 1], 4, 40), name, sharp=50)
    bit = Bit(low, high, made_of, mesh(blade([0.0, 0.6, 1.0], 3, 40), name + ' far', sharp=50))
    bit.around = [R(360 / blades * k, 'Y') for k in range(1, blades)]
    out.append(bit)
    return out


def _scaled(b, k): return b


def strut(a, b, wide, thick, look, way=(0, 1, 0), made_of='timber', name='strut', far=None):
    """A drop in section, its broad side along [way]"""
    a, b = Vector(a), Vector(b)
    z = (b - a).normalized()
    y = (Vector(way) - z * z.dot(Vector(way))).normalized()
    x = y.cross(z)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = a
    def bar(n):
        mb = bmesh.new()
        line = [(0.5 * thick * math.sin(t) * (1.0 - 0.30 * math.cos(t)), -0.5 * wide * math.cos(t)) for t in (2 * math.pi * k / n for k in range(n))]
        p, q = ([mb.verts.new((u, v, h)) for u, v in line] for h in (0, (b - a).length))
        for i in range(n): mb.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i]))
        mb.faces.new(list(reversed(p)))
        mb.faces.new(q)
        bmesh.ops.recalc_face_normals(mb, faces=mb.faces)
        return mb
    low = mesh(bar(4), name, sharp=40)
    return put([Bit(low, [mesh(bar(18), name + ' high', look, sharp=60)], made_of, 'low' if far else None)], m)


def wire(a, b, look, r=0.004): return rod([tuple(a), tuple(b)], r, look, 'forged', 3, far=False, name='wire', low_step=99)


# --- What it does: the game turns propellers and leans it into curves, see Gaits.aircraft; here it is how it dives, staggers and falls

HIGH = 1.25  # as all aircraft of the game are shown that high above their place, in units of the map


def fly(stage, props=(), dive=16.0, guns=None, spin=90, pilot=None, falls=170.0):
    """[props]: bones, [pilot]: function of (stage, k) → scripts of somebody in the cockpit for each clip"""
    k = stage.k
    def turning(st, t, slow=1.0):
        for i, p in enumerate(props): st.turn(p, y=spin * round(t / 0.045) * (1 if i % 2 == 0 else -1))
    def soft(a, b, t):
        u = min(1, max(0, (t - a) / (b - a)))
        return u * u * (3 - 2 * u)
    wave = lambda t, n, p=0.0: math.sin(2 * math.pi * t / n + p)
    def idle(st, t):
        st.turn('plane', y=3.5 * wave(t, 3.6), x=0.8 * wave(t, 1.8))
        st.shift('plane', z=0.03 / k * wave(t, 3.6))
        turning(st, t)
    def cruise(st, t):
        st.turn('plane', x=2.0, y=2.0 * wave(t, 0.72))
        st.shift('plane', z=0.012 / k * wave(t, 0.72))
        turning(st, t)
    def attack(st, t):
        u = soft(0.0, 0.24, t) * (1 - soft(0.55, 0.9, t))
        st.turn('plane', x=dive * u)
        st.shift('plane', z=-0.20 / k * soft(0.05, 0.55, t) * (1 - soft(0.55, 0.9, t)))
        turning(st, t)
        if guns: guns(st, t)
    def hit(st, t):
        u = math.sin(math.pi * min(1, t / 0.5)) ** 0.7
        st.turn('plane', x=-4 * u, y=15 * u)
        st.shift('plane', z=0.05 / k * u)
        turning(st, t)
    def die(st, t):
        u = soft(0.0, 0.95, t)
        fall = min(1.0, max(0.0, (t - 0.12) / 0.83)) ** 1.9
        st.turn('plane', x=34 * soft(0.1, 0.7, t) - 12 * soft(0.85, 1.0, t), y=falls * u, z=-14 * u)
        st.shift('plane', z=-(HIGH - 0.11) / k * fall)
        turning(st, t if t < 0.9 else 0.9)
    scripts = pilot or (lambda clip, seconds: [])
    for name, seconds, what, fps, cyclic in (('idle', 3.6, idle, 20, True), ('walk', 0.72, cruise, 30, True), ('attack', 0.9, attack, 30, False), ('hit', 0.5, hit, 30, False), ('die', 1.2, die, 30, False)):
        stage.clip(name, seconds, what, scripts(name, seconds), fps=fps, cyclic=cyclic)

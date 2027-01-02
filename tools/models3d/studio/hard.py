"""
Modelling of hard things: beams, planks, castings, turned barrels, spoked wheels, ropes, plates, bolts and welds. One function for each thing a wright, smith or founder makes.

Each gives Bits. A Bit is one piece as a modeller prepares it for a game: [tall], the piece with all its bevels, heads of bolts, marks of tools; [low], the same outline in few
triangles, onto which the tall one is baked; [far], for afar: the low one again, a simpler one, or None if nobody would miss it. Pieces are built around their own origin, z along
them, and put into place by a matrix, so the grain of wood follows each beam. Metres of the real thing; the machine looks along -y, as people do.
"""
import math
import random
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft

T = Matrix.Translation


def R(degrees, axis): return Matrix.Rotation(math.radians(degrees), 4, axis)


def along(a, b, up=(0, 0, 1)):
    """From z, starting at 0, to the way from [a] to [b]; what was y looks [up] as far as it can"""
    a, b = Vector(a), Vector(b)
    z = (b - a).normalized()
    up = Vector(up)
    if abs(z.dot(up.normalized())) > 0.999: up = Vector((0, 1, 0))
    x = up.cross(z).normalized()
    return T(a) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()


class Bit:
    def __init__(self, low, tall, made_of, far='low', dense=1.0, team=1.0):
        self.low, self.tall, self.made_of, self.far, self.dense, self.team = low, list(tall), made_of, far, dense, team
        self.around = []        # where else the same piece is, with the same part of the picture, from where it is: spokes, links, bolts
        self.far_whole = False  # [far] stands for all of these

    def things(self): return [self.low, *self.tall] + ([self.far] if self.far not in ('low', None) else [])

    def copy(self):
        def twin(o):
            n = o.copy()
            bpy.context.collection.objects.link(n)
            return n
        return Bit(twin(self.low), [twin(t) for t in self.tall], self.made_of, self.far if self.far in ('low', None) else twin(self.far), self.dense, self.team)


def put(bits, m):
    """Moves pieces, on top of where they are. Two may have a tall mesh in common."""
    back, done = m.inverted(), set()
    for bit in bits:
        for o in bit.things():
            if o.name in done: continue
            done.add(o.name)
            o.matrix_world = m @ o.matrix_world
        bit.around = [m @ a @ back for a in bit.around]
    return bits


def add_tall(bit, *things):
    """Bolts, straps and seams that are only baked. They are given in the axes of the piece."""
    for t in things:
        t.matrix_world = bit.low.matrix_world @ t.matrix_world
        bit.tall.append(t)
    return bit


# --- Meshes

def _outwards(b, name=''):
    """Blender cannot tell the inside from the outside of what is open, such as a tube without ends, and guesses. With its openings closed by a fan, what it holds has to be more than nothing."""
    def piece(*corners): return corners[0].dot(corners[1].cross(corners[2])) / 6
    left = set(b.faces)
    while left:
        island, todo = [], [left.pop()]
        while todo:
            f = todo.pop()
            island.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g in left:
                        left.remove(g)
                        todo.append(g)
        rims = [l for f in island for l in f.loops if l.edge.is_boundary]
        if not rims: continue
        holds = 0.0
        for f in island:
            v = [l.vert.co for l in f.loops]
            holds += sum(piece(v[0], p, q) for p, q in zip(v[1:], v[2:]))
        while rims:  # one opening after the other
            loop, ends = [rims.pop()], None
            touched = set(loop[0].edge.verts)
            more = True
            while more:
                more = [l for l in rims if l.edge.verts[0] in touched or l.edge.verts[1] in touched]
                for l in more:
                    rims.remove(l)
                    loop.append(l)
                    touched.update(l.edge.verts)
            middle = sum((v.co for v in touched), Vector()) / len(touched)
            holds += sum(piece(l.link_loop_next.vert.co, l.vert.co, middle) for l in loop)
        if holds < -1e-7:
            bmesh.ops.reverse_faces(b, faces=island)
            print('was inside out:', name)


def mesh(b, name, look=None, sharp=35, smooth=True):
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    _outwards(b, name)
    thing = craft.from_bmesh(b, name, look)
    if smooth and sharp < 180: thing.data.set_sharp_from_angle(angle=math.radians(sharp))
    if not smooth: thing.data.polygons.foreach_set('use_smooth', [False] * len(thing.data.polygons))
    return thing


def bevelled(thing, width, segments=3, angle=30):
    craft.modify(thing, 'BEVEL', width=width, segments=segments, limit_method='ANGLE', angle_limit=math.radians(angle), harden_normals=False, miter_outer='MITER_ARC')
    craft.settle(thing)
    thing.data.polygons.foreach_set('use_smooth', [True] * len(thing.data.polygons))
    thing.data.set_sharp_from_angle(angle=math.radians(50))
    return thing


def uneven(thing, far, size, seed):
    """Not quite straight, as whatever is made by hand"""
    return craft.lumps(thing, far, size, seed, detail=2) if far else thing


def _box(w, d, long, taper=1.0, cuts=0, taper_d=None):
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    td = taper if taper_d is None else taper_d
    for v in b.verts:
        t = v.co.z + 0.5
        v.co = Vector((v.co.x * w * (1 + (taper - 1) * t), v.co.y * d * (1 + (td - 1) * t), t * long))
    if cuts:
        edges = [e for e in b.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > long * 0.5]
        bmesh.ops.subdivide_edges(b, edges=edges, cuts=cuts, use_grid_fill=True)
    return b


def beam(w, d, long, look, made_of='timber', taper=1.0, taper_d=None, bevel=0.012, rough=0.006, seed=None, far='low', dense=1.0, team=1.0, name='beam', ends=True):
    """A timber or bar, w across x, d across y, from 0 to [long] along z"""
    seed = random.Random(f'{w}{d}{long}{name}').random() * 50 if seed is None else seed
    high = mesh(_box(w, d, long, taper, max(2, int(long / 0.16)), taper_d), name + ' high', look)
    craft.modify(high, 'SUBSURF', subdivision_type='SIMPLE', levels=1)
    craft.settle(high)
    uneven(high, rough, 0.22, seed)
    bevelled(high, bevel)
    low = _box(w, d, long, taper, 0, taper_d)
    if not ends: bmesh.ops.delete(low, geom=[f for f in low.faces if abs(f.calc_center_median().z - long / 2) > long * 0.49], context='FACES')
    return [Bit(mesh(low, name, smooth=False), [high], made_of, far, dense, team)]


def _prism(outline, thick, holes=()):
    """[outline]: (u along z, v along x). Thick across y, around 0."""
    b = bmesh.new()
    face = b.faces.new([b.verts.new((v, -thick / 2, u)) for u, v in outline])
    out = bmesh.ops.extrude_face_region(b, geom=[face])
    bmesh.ops.translate(b, verts=[g for g in out['geom'] if isinstance(g, bmesh.types.BMVert)], vec=(0, thick, 0))
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
    return b


def slab(outline, thick, look, made_of='timber', bevel=0.010, rough=0.004, seed=0, low=None, far='low', dense=1.0, team=1.0, name='slab', cuts=()):
    """Sawn from a plank or plate along an [outline] of (along, across), grain along z. [low]: a simpler outline. [cuts]: meshes taken out of the tall one."""
    high = mesh(_prism(outline, thick), name + ' high', look)
    for hole in cuts:
        craft.modify(high, 'BOOLEAN', object=hole, operation='DIFFERENCE', solver='EXACT')
        craft.settle(high)
        bpy.data.objects.remove(hole)
    bevelled(high, bevel, angle=25)
    if rough:
        uneven(high, rough, 0.25, seed)
    return [Bit(mesh(_prism(low or outline, thick), name, smooth=True, sharp=30), [high], made_of, far, dense, team)]


def simplified(profile, tolerance):
    """The points of a line without which it would look different (Ramer, Douglas, Peucker)"""
    if len(profile) < 3: return list(profile)
    a, c = Vector(profile[0]), Vector(profile[-1])
    way = (c - a)
    def off(p):
        p = Vector(p) - a
        return (p - way * (p.dot(way) / way.length_squared)).length if way.length > 1e-9 else p.length
    i = max(range(1, len(profile) - 1), key=lambda k: off(profile[k]))
    if off(profile[i]) <= tolerance: return [profile[0], profile[-1]]
    return simplified(profile[:i + 1], tolerance)[:-1] + simplified(profile[i:], tolerance)


def _spun(profile, steps, closed=False, angle=360):
    b = bmesh.new()
    verts = [b.verts.new((r, 0, z)) for r, z in profile]
    edges = [b.edges.new(pair) for pair in zip(verts, verts[1:])]
    if closed: edges.append(b.edges.new((verts[-1], verts[0])))
    bmesh.ops.spin(b, geom=verts + edges, angle=math.radians(angle), steps=steps, axis=(0, 0, 1), cent=(0, 0, 0))
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(b, dist=1e-6, edges=b.edges)
    return b


def turned(profile, look, made_of='forged', steps=18, far_steps=9, tolerance=0.006, far_tolerance=0.02, bevel=0.004, rough=0.0, seed=0, closed=False, far=True, dense=1.0, team=1.0, name='turned', sharp=35, low_profile=None, high_steps=96):
    """On the lathe, or cast round: [profile] is (radius, height) from one end to the other. [closed]: a ring"""
    high = mesh(_spun(profile, high_steps, closed), name + ' high', look, sharp=25)
    if bevel: bevelled(high, bevel, 2, 22)
    uneven(high, rough, 0.18, seed)
    lows = low_profile or simplified(profile, tolerance)
    low = mesh(_spun(lows, steps, closed), name, sharp=sharp)
    away = mesh(_spun(simplified(lows, far_tolerance), far_steps, closed), name + ' far', sharp=sharp) if far else None
    return [Bit(low, [high], made_of, away, dense, team)]


def _smooth_path(points, step):
    """Points at even distances on a soft curve through others"""
    points = [Vector(p) for p in points]
    if len(points) == 2: dense = [points[0].lerp(points[1], i / 20) for i in range(21)]
    else:
        dense = []
        for i in range(len(points) - 1):
            a, b, c, d = points[max(0, i - 1)], points[i], points[i + 1], points[min(len(points) - 1, i + 2)]
            for k in range(20):
                t = k / 20
                dense.append(b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a))))
        dense.append(points[-1])
    out, left = [dense[0]], step
    for a, b in zip(dense, dense[1:]):
        while (b - a).length >= left:
            a = a + (b - a).normalized() * left
            out.append(a)
            left = step
        left -= (b - a).length
    if (out[-1] - dense[-1]).length > step * 0.3: out.append(dense[-1])
    return out


def _tube(points, radius, sides, closed=False):
    """Rings along a path, turned as little as possible from one to the next"""
    b, rings, n = bmesh.new(), [], len(points)
    up = None
    for i, p in enumerate(points):
        way = (points[(i + 1) % n] - points[i - 1]) if closed else points[min(n - 1, i + 1)] - points[max(0, i - 1)]
        way.normalize()
        up = way.orthogonal().normalized() if up is None else (up - way * up.dot(way)).normalized()
        side = way.cross(up)
        r = radius(i / max(1, n - 1)) if callable(radius) else radius
        rings.append([b.verts.new(p + (up * math.cos(a) + side * math.sin(a)) * r) for a in (2 * math.pi * k / sides for k in range(sides))])
    for one, two in zip(rings, rings[1:] + (rings[:1] if closed else [])):
        for k in range(sides): b.faces.new((one[k], one[(k + 1) % sides], two[(k + 1) % sides], two[k]))
    if not closed:
        for ring in (rings[0], rings[-1]): b.faces.new(ring)
    return b


def rod(points, radius, look, made_of='forged', sides=6, far_sides=4, low_step=None, far=True, dense=1.0, name='rod', closed=False, team=1.0):
    """A bent bar, hose or barrel along points"""
    points = [Vector(p) for p in points]
    total = sum((b - a).length for a, b in zip(points, points[1:]))
    high = mesh(_tube(_smooth_path(points, max(0.004, total / 120)), radius, 20, closed), name + ' high', look, sharp=180)
    straight = len(points) == 2
    lows = points if straight else _smooth_path(points, low_step or total / max(3, len(points) * 2))
    low = mesh(_tube(lows, radius, sides, closed), name, sharp=60)
    away = mesh(_tube(points, radius, far_sides, closed), name + ' far', sharp=60) if far else None
    return [Bit(low, [high], made_of, away, dense, team)]


def cord(points, radius, look, made_of='hemp', sides=5, strands=3, far=True, dense=1.0, name='rope', closed=False, low_step=None, lay=7.0):
    """Rope laid of strands that wind around each other"""
    points = [Vector(p) for p in points]
    total = sum((b - a).length for a, b in zip(points, points[1:]))
    path = _smooth_path(points, max(radius * 0.55, total / 900))
    highs, n = [], len(path)
    for s in range(strands):
        wound, up, way_ = [], None, 0.0
        for i, p in enumerate(path):
            way = (path[min(n - 1, i + 1)] - path[max(0, i - 1)]).normalized()
            up = way.orthogonal().normalized() if up is None else (up - way * up.dot(way)).normalized()
            if i: way_ += (p - path[i - 1]).length
            a = 2 * math.pi * (s / strands + way_ / (radius * lay))
            wound.append(p + (up * math.cos(a) + way.cross(up) * math.sin(a)) * radius * 0.50)
        highs.append(mesh(_tube(wound, radius * 0.56, 8), name + ' high', look, sharp=180))
    lows = points if len(points) == 2 else _smooth_path(points, low_step or total / max(4, len(points) * 2))
    low = mesh(_tube(lows, radius * 1.02, sides, closed), name, sharp=180)
    away = mesh(_tube(points if len(points) < 6 else points[::2] + ([points[-1]] if len(points) % 2 == 0 else []), radius * 1.15, 3), name + ' far', sharp=180) if far else None
    return [Bit(low, highs, made_of, away, dense)]


# --- Small iron, for the tall meshes only

def head(at, out, size, look, kind='square', high=0.45):
    """The head of a bolt or nail at a place, looking [out]"""
    b = bmesh.new()
    if kind == 'dome':
        bmesh.ops.create_uvsphere(b, u_segments=14, v_segments=8, radius=size / 2)
        for v in b.verts: v.co.z = max(0, v.co.z) * high * 2
    else:
        bmesh.ops.create_cone(b, cap_ends=True, segments={'square': 4, 'hex': 6, 'round': 16}[kind], radius1=size * (0.707 if kind == 'square' else 0.56), radius2=size * (0.60 if kind == 'square' else 0.50), depth=size * high)
        for v in b.verts: v.co.z += size * high / 2
    thing = craft.from_bmesh(b, 'bolt', look)
    thing.data.set_sharp_from_angle(angle=math.radians(40))
    if kind != 'dome': bevelled(thing, size * 0.08, 2, 20)
    thing.matrix_world = along(at, Vector(at) + Vector(out)) @ R(random.Random(str(tuple(at))).uniform(-25, 25) if kind != 'dome' else 0, 'Z')
    return thing


def heads(places, out, size, look, kind='square', high=0.45): return [head(p, out, size, look, kind, high) for p in places]


def strap(points, normals, wide, thick, look, name='strap'):
    """Flat iron nailed on along a way"""
    return craft.strap([Vector(p) for p in points], [Vector(n) for n in normals], wide, thick, name, look)


def hoop(w, d, z, wide, thick, look):
    """An iron band all around a beam w by d at the height z"""
    x, y = w / 2 + thick * 0.4, d / 2 + thick * 0.4
    outline, r = [], 0.012
    for cx, cy, a0 in ((x - r, y - r, 0), (-x + r, y - r, 90), (-x + r, -y + r, 180), (x - r, -y + r, 270)):
        for k in range(4): outline.append((cx + r * math.cos(math.radians(a0 + 30 * k)), cy + r * math.sin(math.radians(a0 + 30 * k))))
    b = bmesh.new()
    rings = [[b.verts.new((px * k, py * k, z + h)) for px, py in outline] for h, k in ((-wide / 2, 1.0), (wide / 2, 1.0))]
    outer = []
    for p, (px, py) in enumerate(outline): outer.append(Vector((px, py, 0)).normalized() * thick)
    more = [[b.verts.new(v.co + outer[i]) for i, v in enumerate(ring)] for ring in rings]
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        b.faces.new((more[0][i], more[0][j], more[1][j], more[1][i]))
        b.faces.new((rings[0][i], rings[0][j], more[0][j], more[0][i]))
        b.faces.new((rings[1][i], rings[1][j], more[1][j], more[1][i]))
    return bevelled(mesh(b, 'hoop', look), thick * 0.35, 2)


def weld(points, size, look, seed=0):
    """A bead laid by hand: scales one behind the other"""
    path = _smooth_path(points, size * 0.45)
    b = bmesh.new()
    rnd = random.Random(seed)
    for p in path:
        m = T(p) @ Matrix.Diagonal((*(size * rnd.uniform(0.44, 0.58) for _ in range(3)), 1))
        bmesh.ops.create_icosphere(b, subdivisions=2, radius=1, matrix=m)
    return mesh(b, 'weld', look, sharp=180)


# --- Wheels. Around x, which is the axle: they roll along y.

LYING = R(90, 'Y')  # from around z to around x


def spoked(radius, look, iron, spokes=12, nave=0.15, nave_long=0.34, felloe=(0.075, 0.085), tyre=0.014, dish=0.03, spoke=(0.050, 0.038), made_of='timber', far_spokes=6, strakes=False, painted=None, name='wheel', steps=28, bent=None):
    """
    A wheelwright's wheel. [felloe]: wide across, deep; [dish]: how far the spokes lean out; [spoke]: wide, thick at the nave, [bent]: the look of the felloes, grain all around. Each felloe takes two spokes.
    Returns bits around the axle, the outer side towards +x.
    """
    bits = []
    wide, deep = felloe
    rim = radius - tyre
    # Nave, turned, with its bands
    z0, z1 = -nave_long * 0.5, nave_long * 0.5
    bulge = [(nave * 0.36, z0), (nave * 0.62, z0), (nave * 0.70, z0 + 0.06 * nave_long), (nave * 0.82, z0 + 0.22 * nave_long), (nave, -0.13 * nave_long), (nave, 0.13 * nave_long), (nave * 0.80, z1 - 0.26 * nave_long), (nave * 0.64, z1 - 0.08 * nave_long), (nave * 0.58, z1), (nave * 0.36, z1)]
    hub = turned(bulge, painted or look, made_of, 12, 7, 0.008, 0.02, name=name + ' nave')
    for at, r in ((z0 + 0.03 * nave_long, 0.66), (-0.19 * nave_long, 0.96), (0.19 * nave_long, 0.93), (z1 - 0.04 * nave_long, 0.62)):
        band = [(nave * r, at - 0.02), (nave * r + 0.010, at - 0.018), (nave * r + 0.010, at + 0.018), (nave * r, at + 0.02)]
        hub[0].tall.append(mesh(_spun(band, 64), 'band', iron, sharp=25))
    end = mesh(_spun([(0, z1 + 0.055), (nave * 0.24, z1 + 0.052), (nave * 0.33, z1 + 0.030), (nave * 0.34, z1 - 0.02)], 32), 'axle end', iron)
    cap = mesh(_spun([(0, z1 + 0.05), (nave * 0.30, z1 + 0.035), (nave * 0.36, z1)], 8), name + ' axle end', sharp=50)
    bits += put(hub + [Bit(cap, [end], 'forged', None)], LYING)
    # Spokes: oval, thicker at the nave, leaning outwards by the dish
    w, t = spoke
    def one(segments, steps_):
        b = bmesh.new()
        rings = []
        for k in range(steps_ + 1):
            s = k / steps_
            r = nave * 0.86 + (rim - deep - nave * 0.86) * s
            wide_, thick_ = w * (1.12 - 0.34 * min(1, s * 1.5)), t * (1.10 - 0.22 * s)
            rings.append([b.verts.new((dish * (s - 0.35) + math.cos(a) * thick_ / 2, math.sin(a) * wide_ / 2, r)) for a in (2 * math.pi * (i + 0.5) / segments for i in range(segments))])
        for p, q in zip(rings, rings[1:]):
            for i in range(segments): b.faces.new((p[i], p[(i + 1) % segments], q[(i + 1) % segments], q[i]))
        return b
    low = mesh(one(4, 1), name + ' spoke', sharp=180)
    master = Bit(low, [mesh(one(16, 14), name + ' spoke high', painted or look, sharp=180)], made_of, None)
    master.around = [R(360 * i / spokes, 'X') for i in range(1, spokes)]  # the same spoke, and the same piece of the picture, all around
    bits.append(master)
    if far_spokes:  # from afar: fewer and thicker
        b = bmesh.new()
        for i in range(far_spokes):
            turn = R(360 * i / far_spokes, 'X')
            pts = [turn @ Vector((x, y, r)) for r, k in ((nave * 0.8, 1.5), (rim - deep, 1.5)) for x, y in ((-t * k / 2, 0), (0, w * k / 2), (t * k / 2, 0), (0, -w * k / 2))]
            v = [b.verts.new(p) for p in pts]
            for j in range(4): b.faces.new((v[j], v[(j + 1) % 4], v[4 + (j + 1) % 4], v[4 + j]))
        master.far = mesh(b, name + ' spokes far', sharp=180)
        master.far_whole = True
    # Felloes, sawn, doweled end to end; the tyre shrunk on
    x0 = dish * 0.65
    ring = [(rim - deep, x0 - wide / 2), (rim - deep, x0 + wide / 2), (rim, x0 + wide / 2), (rim, x0 - wide / 2)]
    highs = []
    count = spokes // 2
    for i in range(count):
        part = mesh(_spun(ring, 14, True, 360 / count - 0.45), name + ' felloe high', bent or painted or look)
        bmesh_caps(part)
        bevelled(part, 0.006, 2)
        part.matrix_world = R(360 * (i + 0.5) / count, 'Z')
        highs.append(part)
    iron_ring = [(rim - 0.002, x0 - wide / 2 - 0.001), (radius, x0 - wide / 2 + 0.002), (radius, x0 + wide / 2 - 0.002), (rim - 0.002, x0 + wide / 2 + 0.001)]
    for i in range(count):  # bolts through tyre and felloe
        for s in (-1, 1):
            a = math.radians(360 * (i + 0.5) / count + s * 160 / count)
            highs.append(head((math.cos(a) * (rim - deep), math.sin(a) * (rim - deep), x0), (-math.cos(a), -math.sin(a), 0), 0.022, iron, 'square'))
    if strakes:
        for i in range(count):
            part = mesh(_spun(iron_ring, 12, True, 360 / count - 0.9), name + ' strake', iron)
            bmesh_caps(part)
            bevelled(part, 0.004, 2)
            part.matrix_world = R(360 * (i + 0.05) / count, 'Z')
            highs.append(part)
            for k in range(5):
                for s in (-1, 1):
                    a = math.radians(360 * (i + 0.1 + 0.2 * k) / count)
                    highs.append(head((math.cos(a) * radius, math.sin(a) * radius, x0 + s * wide * 0.25), (math.cos(a), math.sin(a), 0), 0.024, iron, 'square', 0.5))
    wood_low = mesh(_spun([(rim - deep, x0 + wide / 2), (rim - deep, x0 - wide / 2)], steps), name + ' rim inside', sharp=50)
    sides = mesh(_spun([(rim - deep, x0 + wide / 2), (radius, x0 + wide / 2)], steps), name + ' rim out', sharp=50)
    back = mesh(_spun([(radius, x0 - wide / 2), (rim - deep, x0 - wide / 2)], steps), name + ' rim in', sharp=50)
    tread = mesh(_spun([(radius, x0 - wide / 2), (radius, x0 + wide / 2)], steps), name + ' tread', sharp=50)
    for o, out in ((wood_low, -1), (tread, 1)):  # open strips have no outside of their own
        b = bmesh.new()
        b.from_mesh(o.data)
        for f in b.faces:
            c = f.calc_center_median()
            if (f.normal.x * c.x + f.normal.y * c.y) * out < 0: f.normal_flip()
        b.to_mesh(o.data)
    for o, out in ((sides, 1), (back, -1)):
        b = bmesh.new()
        b.from_mesh(o.data)
        for f in b.faces:
            if f.normal.z * out < 0: f.normal_flip()
        b.to_mesh(o.data)
    tyre_high = mesh(_spun(iron_ring, 128, True), name + ' tyre high', iron, sharp=30)
    face = [Bit(sides, [*highs, tyre_high], made_of, None), Bit(back, [*highs, tyre_high], made_of, None, 0.6), Bit(wood_low, highs, made_of, None, 0.6), Bit(tread, [tyre_high, *([h for h in highs if 'strake' in h.name or 'bolt' in h.name] if strakes else [])], 'forged', None, 0.5)]
    far = mesh(_spun([(rim - deep, x0 + wide / 2), (radius, x0 + wide / 2), (radius, x0 - wide / 2), (rim - deep, x0 - wide / 2)], 14, True), name + ' rim far', sharp=40)
    face[0].far = far
    face[0].far_whole = True
    return bits + put(face, LYING)


def bmesh_caps(thing):
    """Closes the open ends of a piece of a ring"""
    b = bmesh.new()
    b.from_mesh(thing.data)
    bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=8)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(thing.data)
    b.free()


# --- Armour: rolled plates welded to a box, castings, and what is bolted on

def box_of(points, faces, look, made_of='armour', bevel=0.012, rough=0.0, seed=0, welds=(), bead=0.022, weld_look=None, far='low', dense=1.0, team=1.0, name='hull', subdivide=0, sharp=25, drop=()):
    """
    A body of flat plates: [points] by name or number, [faces] as tuples of them. [welds]: edges along which a bead was laid. [drop]: faces nobody sees, which the low mesh does without.
    """
    keys = list(points) if isinstance(points, dict) else list(range(len(points)))
    at = points if isinstance(points, dict) else dict(enumerate(points))
    def make(which):
        b = bmesh.new()
        v = {k: b.verts.new(at[k]) for k in keys}
        for f in which: b.faces.new([v[k] for k in f])
        for k in keys:
            if not v[k].link_faces: b.verts.remove(v[k])
        return b
    full = make(faces)
    bmesh.ops.recalc_face_normals(full, faces=full.faces)
    high = craft.from_bmesh(full, name + ' high', look)
    if subdivide:
        craft.modify(high, 'SUBSURF', subdivision_type='SIMPLE', levels=subdivide)
        craft.settle(high)
    uneven(high, rough, 0.3, seed)
    bevelled(high, bevel, 3, 18)
    tall = [high]
    for i, line in enumerate(welds): tall.append(weld([Vector(at[k]) if k in at else Vector(k) for k in line], bead, weld_look or look, seed + i))
    low = make(faces)
    bmesh.ops.recalc_face_normals(low, faces=low.faces)
    if drop:
        low.faces.ensure_lookup_table()
        bmesh.ops.delete(low, geom=[low.faces[i] for i in drop], context='FACES')
    thing = craft.from_bmesh(low, name)
    thing.data.polygons.foreach_set('use_smooth', [True] * len(thing.data.polygons))
    thing.data.set_sharp_from_angle(angle=math.radians(sharp))
    return [Bit(thing, tall, made_of, far, dense, team)]


def loft(levels, look, made_of='armour', smooth=3, low_smooth=1, rough=0.004, grain=0.05, seed=0, top=True, bottom=False, far_smooth=0, creases=(), name='casting', dense=1.0, team=1.0, sharp=48, mirror=True, thin_to=None):
    """
    A casting: outlines one above the other, rounded off by subdivision. [levels]: (z, [(x, y), ...]) from below to the top, each with as many points, from front to back on the left if [mirror].
    [creases]: (level, how sharp 0 to 1). [low_smooth]: how often the low one is subdivided, [thin_to]: triangles it may have
    """
    def cage():
        b = bmesh.new()
        crease = b.edges.layers.float.new('crease_edge')
        rings = []
        for z, line in levels:
            pts = list(line)
            if mirror: pts = pts + [(-x, y) for x, y in reversed(pts) if abs(x) > 1e-6]
            rings.append([b.verts.new((x, y, z(x, y) if callable(z) else z)) for x, y in pts])
        n = len(rings[0])
        for p, q in zip(rings, rings[1:]):
            for i in range(n): b.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i]))
        if top: b.faces.new(rings[-1])
        if bottom: b.faces.new(list(reversed(rings[0])))
        for level, k in creases:
            ring = rings[level]
            for i in range(n):
                e = b.edges.get((ring[i], ring[(i + 1) % n]))
                if e: e[crease] = k
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        return b
    high = craft.from_bmesh(cage(), name + ' high', look)
    craft.modify(high, 'SUBSURF', levels=smooth)
    craft.settle(high)
    high.data.polygons.foreach_set('use_smooth', [True] * len(high.data.polygons))
    if rough:
        craft.lumps(high, rough, grain * 5, seed, detail=3)
    def lower(k, label):
        o = craft.from_bmesh(cage(), label)
        if k:
            craft.modify(o, 'SUBSURF', levels=k)
            craft.settle(o)
        if thin_to and k == low_smooth:
            import maps
            maps.thin(o, thin_to)
        o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
        o.data.set_sharp_from_angle(angle=math.radians(sharp))
        return o
    # A cage that is not subdivided lies outside of what it makes
    return [Bit(lower(low_smooth, name), [high], made_of, lower(far_smooth, name + ' far') if far_smooth is not None else None, dense, team)]


def sheet(outline, thick, look, made_of='armour', bevel=0.004, name='sheet', far='low', dense=1.0, rough=0.0, team=1.0, seed=0):
    """A flat piece with any outline in x and y, thick along z from 0"""
    def make():
        b = bmesh.new()
        face = b.faces.new([b.verts.new((x, y, 0)) for x, y in outline])
        out = bmesh.ops.extrude_face_region(b, geom=[face])
        bmesh.ops.translate(b, verts=[g for g in out['geom'] if isinstance(g, bmesh.types.BMVert)], vec=(0, 0, thick))
        return b
    high = mesh(make(), name + ' high', look)
    uneven(high, rough, 0.3, seed)
    bevelled(high, bevel, 2, 25)
    low = make()
    bmesh.ops.triangulate(low, faces=[f for f in low.faces if len(f.verts) > 4])
    return [Bit(mesh(low, name, sharp=30), [high], made_of, far, dense, team)]


def strip(points, wide, look, axis=(1, 0, 0), thick=0.006, made_of='armour', name='strip', far='low', dense=1.0, team=1.0):
    """Sheet metal bent along a line of points, such as a mudguard. [axis]: the way across"""
    points, axis = [Vector(p) for p in points], Vector(axis).normalized() * wide / 2
    def make(pts, solid):
        b = bmesh.new()
        rows = [[b.verts.new(p - axis), b.verts.new(p + axis)] for p in pts]
        for (a, c), (d, e) in zip(rows, rows[1:]): b.faces.new((a, c, e, d))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        o = craft.from_bmesh(b, name, look if solid else None)
        if solid:
            craft.modify(o, 'SOLIDIFY', thickness=thick, offset=0)
            craft.settle(o)
            bevelled(o, thick * 0.3, 2, 25)
        else:
            craft.modify(o, 'SOLIDIFY', thickness=max(thick, 0.012), offset=0)
            craft.settle(o)
            o.data.set_sharp_from_angle(angle=math.radians(35))
        return o
    high = make(points, True)
    high.name = name + ' high'
    return [Bit(make(points, False), [high], made_of, far, dense, team)]


def decal(outline_sets, look, name='marking', lift=0.0015):
    """Flat shapes in x and y to be painted on by baking, just above a surface at z 0. Tall only."""
    b = bmesh.new()
    for outline in outline_sets: b.faces.new([b.verts.new((x, y, lift)) for x, y in outline])
    bmesh.ops.triangulate(b, faces=b.faces)
    return craft.from_bmesh(b, name, look)


def star(r, inner=0.382, turn=90): return [(math.cos(math.radians(turn + 36 * k)) * (r if k % 2 == 0 else r * inner), math.sin(math.radians(turn + 36 * k)) * (r if k % 2 == 0 else r * inner)) for k in range(10)]


def ring_of(r, wide, gaps=0, steps=48, gap=14):
    """Outlines of a painted ring, broken [gaps] times as by a stencil"""
    out, parts = [], max(1, gaps)
    for g in range(parts):
        a0, a1 = 360 * g / parts + (gap / 2 if gaps else 0), 360 * (g + 1) / parts - (gap / 2 if gaps else 0)
        n = max(3, steps // parts)
        for k in range(n):
            p, q = math.radians(a0 + (a1 - a0) * k / n), math.radians(a0 + (a1 - a0) * (k + 1) / n)
            out.append([(math.cos(p) * (r - wide), math.sin(p) * (r - wide)), (math.cos(p) * r, math.sin(p) * r), (math.cos(q) * r, math.sin(q) * r), (math.cos(q) * (r - wide), math.sin(q) * (r - wide))])
    return out


def text(words, high, look, name='lettering', lift=0.0015, font=None, space=1.0, bold=0.0):
    """Painted letters, lying in x and y around the middle. Blender's own font."""
    curve = bpy.data.curves.new(name, 'FONT')
    curve.body, curve.size, curve.align_x, curve.align_y, curve.fill_mode = words, high * 1.38, 'CENTER', 'CENTER', 'FRONT'
    curve.offset, curve.space_character, curve.resolution_u = bold * high, space, 3
    thing = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(thing)
    made = bpy.data.meshes.new_from_object(thing.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(thing)
    for v in made.vertices: v.co.z = lift
    out = craft.add(made, name, look)
    return out


def onto(things, target, far=0.25, lift=0.002):
    """Lays painted shapes, each in its place before a surface, onto it: along their own -z"""
    tree = None
    from mathutils.bvhtree import BVHTree
    b = bmesh.new()
    for t in target if isinstance(target, (list, tuple)) else [target]:
        part = t.data.copy()
        part.transform(t.matrix_world)
        b.from_mesh(part)
        bpy.data.meshes.remove(part)
    tree = BVHTree.FromBMesh(b)
    b.free()
    for o in things:
        craft.modify(o, 'SUBSURF', subdivision_type='SIMPLE', levels=2)
        craft.settle(o)
        m, back = o.matrix_world.copy(), o.matrix_world.inverted()
        down = (m.to_3x3() @ Vector((0, 0, -1))).normalized()
        for v in o.data.vertices:
            p = m @ v.co
            hit, n, _, _ = tree.ray_cast(p - down * far, down, far * 2)
            if hit: v.co = back @ (hit - down * lift)
    return things

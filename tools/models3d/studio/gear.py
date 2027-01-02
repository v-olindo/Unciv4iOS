"""What people carry who do not fight: baskets, jars, packs, tools. Made like clothes of wardrobe.py: each brings its own low mesh."""
import math
import random
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import armour
import craft
import maps
import materials as M
from wardrobe import grasp, held, placed, smoothly


def wicker(): return M.wood('wicker', (0.44, 0.28, 0.13), 0.75, (9, 9, 9))


def basket(at, radius=0.15, high=0.20, load=None, turn=None, stakes=20, rows=11, name='basket'):
    """
    Woven: rods that go before one stake and behind the next, each row the other way round, a plaited rim. [load]: what it is heaped with. (tall things, low mesh)
    """
    look, tall, rnd = wicker(), [], random.Random(7)
    def wide(t): return radius * (0.72 + 0.28 * math.sin(math.pi * (0.12 + 0.62 * t)) ** 1.0 + 0.10 * t)
    for i in range(stakes):
        a = 2 * math.pi * i / stakes
        tall.append(craft.rope([Vector((wide(t) * math.cos(a), wide(t) * math.sin(a), high * t)) for t in (0, 0.25, 0.5, 0.75, 1.0)], 0.0048, 'stake', look, sides=1))
    for j in range(rows):
        t = (j + 0.5) / rows
        ring = []
        for i in range(stakes * 2):
            a = 2 * math.pi * i / (stakes * 2)
            r = wide(t) + 0.0062 * math.cos(stakes / 2 * a + math.pi * (j % 2))
            ring.append((r * math.cos(a), r * math.sin(a), high * t))
        tall.append(craft.rope(ring, high / rows * 0.58, 'weave', look, closed=True, sides=1))
    for k in (0, 1):
        ring = [((wide(1) + 0.007 * math.cos(11 * a + k * math.pi)) * math.cos(a), (wide(1) + 0.007 * math.cos(11 * a + k * math.pi)) * math.sin(a), high + 0.007 * math.sin(11 * a + k * math.pi)) for a in [2 * math.pi * i / 66 for i in range(66)]]
        tall.append(craft.rope(ring, 0.0085, 'plait', look, closed=True, sides=1))
    low = [craft.lathe([(0.0, 0.0), (wide(0.0) + 0.004, 0.0), (wide(0.33) + 0.009, high * 0.33), (wide(0.7) + 0.009, high * 0.7), (wide(1) + 0.016, high), (wide(1) - 0.002, high + 0.014), (wide(1) - 0.014, high - 0.005)] + ([(0.0, high - 0.02)] if not load else []), 'low basket', None, 14)]
    if load:
        color, size, count, kind = load
        heap = craft.lathe([(wide(1) * 0.96, high - 0.030), (wide(1) * 0.80, high + 0.012), (wide(1) * 0.45, high + 0.042), (0.0, high + 0.055)], 'heap', color, 28)
        tall.append(craft.lumps(heap, 0.020, 0.05, 3))
        for i in range(count):
            a, r = i * 2.4, wide(1) * 0.84 * math.sqrt((i + 0.5) / count)
            b = bmesh.new()
            bmesh.ops.create_icosphere(b, subdivisions=2, radius=size * rnd.uniform(0.8, 1.15))
            for v in b.verts: v.co.z *= 0.86
            thing = craft.from_bmesh(b, kind, color)
            tall.append(craft.move(thing, at=(r * math.cos(a), r * math.sin(a), high + 0.052 * (1 - (r / wide(1)) ** 2) + 0.004)))
        low.append(craft.lathe([(wide(1) * 0.97, high - 0.022), (wide(1) * 0.78, high + 0.030), (wide(1) * 0.42, high + 0.062), (0.0, high + 0.072)], 'low heap', None, 12))
    low = craft.join(low, 'low basket')
    m = Matrix.Translation(at) @ (turn or Matrix.Identity(4))
    for t in (*tall, low): t.data.transform(m)
    low.hide_render = True
    return tall, low


def jar(at, radius=0.105, high=0.27, color=(0.46, 0.21, 0.095), bands=True, turn=None):
    """Thrown on the wheel: a narrow foot, a full belly, a neck with two handles; bands and a wave of dark slip. (tall things, low mesh)"""
    clay, slip = M.plain('clay', color, 0.75, bumps=60, deep=0.0012), M.plain('slip', (0.10, 0.055, 0.035), 0.55)
    shape = [(0.0, 0.0), (0.40, 0.0), (0.42, 0.03), (0.62, 0.16), (0.90, 0.36), (1.0, 0.54), (0.92, 0.68), (0.66, 0.80), (0.44, 0.86), (0.40, 0.92), (0.50, 0.985), (0.52, 1.0), (0.46, 1.0), (0.36, 0.93), (0.0, 0.90)]
    pot = craft.lathe([(r * radius, z * high) for r, z in shape], 'jar', clay, 44)
    craft.modify(pot, 'SUBSURF', levels=1)
    craft.settle(pot)
    tall = [pot]
    def girth(z): return next(a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) for a, b in zip(shape[1:], shape[2:]) if a[1] <= z <= b[1] and b[1] > a[1]) * radius
    if bands:
        for z in (0.44, 0.70): tall.append(craft.rope([(girth(z) * math.cos(a), girth(z) * math.sin(a), z * high) for a in [2 * math.pi * i / 40 for i in range(40)]], 0.0036, 'band', slip, closed=True, sides=1))
        tall.append(craft.rope([(girth(0.57 + 0.055 * math.sin(a * 9)) * math.cos(a), girth(0.57 + 0.055 * math.sin(a * 9)) * math.sin(a), (0.57 + 0.055 * math.sin(a * 9)) * high) for a in [2 * math.pi * i / 90 for i in range(90)]], 0.0036, 'band', slip, closed=True, sides=1))
    for s in (-1, 1): tall.append(craft.rope([(s * radius * r, 0, z * high) for r, z in ((0.44, 0.93), (0.78, 0.96), (0.98, 0.84), (0.86, 0.71))], 0.0095, 'handle', clay, sides=2))
    low = craft.lathe([(r * radius * 1.012, z * high) for r, z in shape if (r, z) not in ((0.42, 0.03), (0.50, 0.985), (0.46, 1.0))], 'low jar', None, 13)
    grips = [maps.thin(maps.duplicate([t], 'low jar'), 24) for t in tall if t.name.startswith('handle')]
    low = craft.join([low, *grips], 'low jar')
    m = Matrix.Translation(at) @ (turn or Matrix.Identity(4))
    for t in (*tall, low): t.data.transform(m)
    low.hide_render = True
    return tall, low


def sack(at, size=(0.13, 0.11, 0.17), color=(0.50, 0.40, 0.26), turn=None, seed=1):
    """Coarse linen, full of seed corn, its mouth tied"""
    look, cord = M.woven('sacking', color, threads=130, deep=0.72), M.plain('hemp', (0.46, 0.36, 0.22), 0.85)
    b = bmesh.new()
    bmesh.ops.create_uvsphere(b, u_segments=28, v_segments=20, radius=1)
    for v in b.verts:
        x, y, z = v.co
        k = 1 - 0.72 * smoothly(0.62, 0.98, z) + 0.30 * smoothly(0.985, 1.0, z)
        v.co = Vector((x * size[0] * k * (1.12 - 0.12 * z), y * size[1] * k * (1.12 - 0.12 * z), (z + (0.25 * (z - 0.9) / 0.1 if z > 0.9 else 0)) * size[2]))
    bag = craft.from_bmesh(b, 'sack', look)
    craft.modify(bag, 'SUBSURF', levels=1)
    craft.settle(bag)
    craft.lumps(bag, 0.030, 0.10, seed)
    craft.lumps(bag, 0.010, 0.03, seed + 2)
    ring = [(size[0] * 0.36 * math.cos(a), size[1] * 0.36 * math.sin(a), size[2] * 0.90) for a in [2 * math.pi * i / 20 for i in range(20)]]
    tie = craft.rope(ring, 0.008, 'tie', cord, closed=True)
    m = Matrix.Translation(at) @ (turn or Matrix.Identity(4))
    for t in (bag, tie): t.data.transform(m)
    return [bag, tie]


def roll(a, b, radius, look, ends=None, name='roll', straps=None):
    """Hide or cloth rolled up from a to b, with the spiral to be seen at both ends and two straps around it"""
    a, b = Vector(a), Vector(b)
    way = (b - a).normalized()
    x = way.orthogonal().normalized()
    y = way.cross(x)
    b_ = bmesh.new()
    rows = []
    for j in range(15):
        t = j / 14
        row = []
        for i in range(70):
            k = i / 69
            turn = 2 * math.pi * 3.2 * k
            r = radius * (0.22 + 0.78 * k) * (1 + 0.03 * math.sin(turn * 2 + j))
            pinch = 1 - 0.10 * (math.exp(-((t - 0.24) / 0.05) ** 2) + math.exp(-((t - 0.76) / 0.05) ** 2))
            row.append(b_.verts.new(a + (b - a) * t + (x * math.cos(turn) + y * math.sin(turn)) * r * pinch))
        rows.append(row)
    for r, q in zip(rows, rows[1:]):
        for i in range(69): b_.faces.new((r[i], r[i + 1], q[i + 1], q[i]))
    bmesh.ops.recalc_face_normals(b_, faces=b_.faces)
    thing = craft.from_bmesh(b_, name, look)
    craft.modify(thing, 'SOLIDIFY', thickness=radius * 0.16, offset=0)
    craft.settle(thing)
    tall = [craft.lumps(thing, 0.012, 0.07, 5)]
    for t in (0.24, 0.76):
        c = a + (b - a) * t
        ring = [c + (x * math.cos(q) + y * math.sin(q)) * radius * 1.0 for q in [2 * math.pi * i / 30 for i in range(30)]]
        tall.append(craft.strap(ring, [(p - c).normalized() for p in ring], 0.022, 0.006, 'roll strap', straps or M.hide('leather 0', (0.15, 0.075, 0.035), rough=0.6), closed=True))
    low = craft.lathe([(0.0, 0.004), (radius * 1.01, 0.0), (radius * 0.97, (b - a).length * 0.24), (radius * 1.02, (b - a).length * 0.5), (radius * 0.97, (b - a).length * 0.76), (radius * 1.01, (b - a).length), (0.0, (b - a).length - 0.004)], 'low roll', None, 11)
    low.data.transform(Matrix.Translation(a) @ way.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    low.hide_render = True
    return tall, low


def tool(p, kind, long=0.98, low_at=0.30):
    """
    Two-handed: 'mattock', 'axe' or 'hoe', its head away from the thumbs' side at the far end. The right hand holds it [low_at] from the foot. The blade looks where the knuckles look.
    """
    ash, cord, metal = M.wood('ash', (0.36, 0.235, 0.115)), M.plain('sinew', (0.42, 0.32, 0.20), 0.8), armour.bronze()
    down, up = -low_at, long - low_at
    shape = [(0.0, down), (0.0185, down + 0.004), (0.0195, down + 0.03), (0.0165, down + 0.08), (0.0155, 0.0), (0.0160, up * 0.6), (0.0190, up - 0.06), (0.0200, up), (0.0, up + 0.003)]
    helve = craft.lathe(shape, 'helve', ash, 18)
    craft.modify(helve, 'SUBSURF', levels=1)
    craft.settle(helve)
    craft.lumps(helve, 0.005, 0.07, p.seed)
    def blade(rows, name='tool head'):
        """A solid from sections along -y: (y, half width across, half height, z of its middle, whether it is flat)"""
        b = bmesh.new()
        loops = []
        for y, wide, high, z in rows:
            loops.append([b.verts.new((wide * math.cos(a) * (1 if abs(math.cos(a)) > 0.01 else 0), y, z + up - 0.055 + high * math.sin(a))) for a in [2 * math.pi * (i + 0.5) / 16 for i in range(16)]])
        for r, q in zip(loops, loops[1:]):
            for i in range(16): b.faces.new((r[i], r[(i + 1) % 16], q[(i + 1) % 16], q[i]))
        b.faces.new(loops[0]), b.faces.new(loops[-1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        t = craft.from_bmesh(b, name, metal)
        craft.modify(t, 'BEVEL', width=0.003, segments=2)
        craft.modify(t, 'SUBSURF', levels=1)
        return craft.settle(t)
    if kind == 'mattock': heads = [blade([(-0.255, 0.045, 0.0035, -0.045), (-0.17, 0.034, 0.011, -0.016), (-0.07, 0.024, 0.019, 0.0), (0.0, 0.031, 0.024, 0.0), (0.06, 0.020, 0.018, 0.0), (0.14, 0.013, 0.014, -0.012), (0.215, 0.004, 0.004, -0.034)])]
    elif kind == 'axe': heads = [blade([(-0.165, 0.0025, 0.066, -0.010), (-0.135, 0.0085, 0.056, -0.006), (-0.08, 0.014, 0.036, 0.0), (0.0, 0.029, 0.031, 0.0), (0.045, 0.022, 0.030, 0.0)])]
    else: heads = [blade([(-0.185, 0.082, 0.0035, -0.100), (-0.15, 0.080, 0.005, -0.075), (-0.10, 0.062, 0.007, -0.036), (-0.05, 0.030, 0.014, -0.008), (0.0, 0.029, 0.021, 0.0), (0.035, 0.022, 0.019, 0.0)])]
    over = craft.tree_of(helve)
    points, _ = craft.around(over, (0, 0, up - 0.115), (0, 0, 1), 6, 0.030, 70, 0.002, 0.1)
    things = [helve, craft.rope(points, 0.0036, 'lashing', cord)]
    at = held(p.rig, 'R')
    low = craft.lathe([(0.0, down), (0.0195, down + 0.01), (0.0165, down + 0.09), (0.0160, up * 0.55), (0.0200, up - 0.02), (0.0, up)], 'low helve', None, 8)
    far = craft.lathe([(0.0, down), (0.0195, down + 0.01), (0.0195, up - 0.02), (0.0, up)], 'far helve', None, 4)
    far.data.attributes.new('team', 'FLOAT', 'FACE').data.foreach_set('value', [1.0] * len(far.data.polygons))
    placed([*things, *heads, low, far], *at)
    for t in (low, far): t.hide_render = True
    p.put('weapon', *things, *heads)
    p.simple(things, 999, 'wood', 'handR', alone=True, reach=0.007, shape=[low], away=far)
    p.simple(heads, 200, 'bronze', 'handR', alone=True, reach=0.006)


def staff(p, long=1.62, grip_at=1.08, side='R'):
    """A hazel stick, as it grew, with a crook"""
    look = M.wood('hazel', (0.25, 0.15, 0.075))
    down, up = -grip_at, long - grip_at
    path = [Vector((0.016 * math.sin(z * 4.1 + p.seed) * smoothly(0.05, 0.3, abs(z)), 0.014 * math.sin(z * 3.0 + 1) * smoothly(0.05, 0.3, abs(z)), z)) for z in [down + (up - down) * i / 16 for i in range(17)]]
    path += [path[-1] + Vector(q) for q in ((0.0, -0.020, 0.040), (0, -0.055, 0.058), (0, -0.088, 0.040), (0, -0.094, 0.008))]
    thing = craft.rope(path, [0.0145 + 0.0025 * math.sin(i * 2.3) for i in range(17)] + [0.0150, 0.0145, 0.0135, 0.0105], 'staff', look, sides=3)
    craft.lumps(thing, 0.006, 0.05, p.seed)
    low = craft.rope(path[::2] + [path[-1]], 0.0165, 'low staff', None, sides=0)
    far = craft.rope([path[0], path[8], path[16], path[19]], 0.019, 'far staff', None, sides=0)
    for t, most in ((low, 130), (far, 34)): maps.thin(t, most)
    far.data.attributes.new('team', 'FLOAT', 'FACE').data.foreach_set('value', [1.0] * len(far.data.polygons))
    placed([thing, low, far], *held(p.rig, side))
    for t in (low, far): t.hide_render = True
    p.put('weapon', thing)
    p.simple([thing], 999, 'wood', 'hand' + side, alone=True, reach=0.010, shape=[low], away=far)


# --- On the head

def straw_hat(p, wide=0.200, team_band=0.5):
    """Plaited straw sewn in rings, its brim bent by rain, a dyed band around the crown"""
    straw, h = M.woven('straw', (0.62, 0.47, 0.22), threads=95, deep=0.60), armour.Head(p)
    shape = [(1.0, 0.16), (1.06, 0.30), (1.02, 0.55), (0.90, 0.86), (0.66, 1.06), (0.30, 1.14), (0.0, 1.16)]
    hat = armour.bowl(h, shape, 'hat', straw, room=0.016)
    b = bmesh.new()
    rows = []
    for j in range(7):
        t = j / 6
        row = []
        for i in range(60):
            a = 2 * math.pi * i / 60
            inner, outer = Vector((math.sin(a) * (h.wide + 0.016), -math.cos(a) * (h.deep + 0.016), 0)), Vector((math.sin(a) * wide, -math.cos(a) * wide * 1.08, 0))
            q = inner.lerp(outer, t)
            sag = -0.040 * t ** 1.5 - 0.020 * t * t * math.cos(2 * a + p.seed) + 0.010 * t * math.sin(5 * a + p.seed)
            row.append(b.verts.new(h.middle + q + Vector((0, 0, 0.16 * (h.high + 0.016) + sag))))
        rows.append(row)
    for r, q in zip(rows, rows[1:]):
        for i in range(60): b.faces.new((r[i], r[(i + 1) % 60], q[(i + 1) % 60], q[i]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    brim = craft.from_bmesh(b, 'brim', straw)
    sheets = [p.sheet(t, 0.003) for t in (hat, brim)]
    for t in (hat, brim):
        craft.modify(t, 'SUBSURF', levels=1)
        craft.modify(t, 'SOLIDIFY', thickness=0.006, offset=0)
        craft.settle(t)
    lie = craft.tree_of(hat)
    points, normals = craft.around(lie, h.middle + Vector((0, 0, 0.30 * h.high)), (0, 0, 1), count=48, off=0.004, reach=0.3)
    dye = M.woven('dyed wool', (0.80, 0.80, 0.80), threads=700, deep=0.88)
    band = craft.strap(points, normals, 0.030, 0.005, 'hat band', dye, closed=True)
    p.put('hat', hat, brim, band)
    p.hats += [hat, brim]
    low = maps.duplicate(sheets, 'low hat')
    low.hide_render = True
    p.simple([hat, brim], 420, 'linen', 'head', shape=[low])
    p.simple([band], 110, 'wool', 'head', team=team_band, reach=0.006, margin=0.006)
    p.covers.append(({'head'}, h.brow + 0.065))
    return h


def kerchief(p, look, team=0.5):
    """A cloth over the hair, tied at the nape, two ends hanging"""
    h = armour.Head(p)
    thing = armour.bowl(h, [(1.05, 0.02), (1.08, 0.10), (1.08, 0.26), (1.04, 0.46), (0.94, 0.70), (0.70, 0.91), (0.38, 1.02), (0.0, 1.05)], 'kerchief', look, back=0.085)
    craft.evenly(thing, 0.010)
    edge, nape = p._edges(thing), h.middle + Vector((0, h.deep + 0.004, -0.085))
    for v in thing.data.vertices:  # drawn together at the nape, where it is tied
        k = max(0.0, 1 - (v.co - nape).length / 0.11)
        v.co.x *= 1 - 0.55 * k ** 1.5
    under = p.collider()
    lie, c = craft.tree_of(under), h.middle + Vector((0, 0.01, 0.03))
    for v in thing.data.vertices:  # nothing starts inside of the head
        way = (v.co - c).normalized()
        hit = lie.ray_cast(c + way * 0.4, -way, 0.4)[0]
        if hit: v.co = c + way * max((v.co - c).length, (hit - c).length + 0.007)
    held = thing.vertex_groups.new(name='held')
    held.add([i for i in edge if thing.data.vertices[i].co.y < h.middle.y - 0.02 or (thing.data.vertices[i].co - nape).length < 0.05], 1.0, 'REPLACE')
    craft.drape(thing, under, frames=30, pin='held', stiff=5, gap=0.005, shrink=-0.06, mass=0.25, itself=0.003, bend=0.08)
    bpy.data.objects.remove(under)
    craft.modify(thing, 'SUBSURF', levels=2)
    craft.settle(thing)
    for v in thing.data.vertices:
        way = (v.co - c).normalized()
        hit = p.tree.ray_cast(c + way * 0.4, -way, 0.4)[0]
        if hit: v.co = c + way * max((v.co - c).length, (hit - c).length + 0.006)
    sheet = p.sheet(thing, 0.004)
    hems = [craft.rope(ring, 0.0034, 'hem', look, closed=True) for ring in armour._rims(sheet)]
    craft.modify(thing, 'SOLIDIFY', thickness=0.004, offset=1)
    craft.settle(thing)
    p.worn.append(thing)
    p.hats += [thing]
    back = craft.tree_of(thing).ray_cast(nape + Vector((0, 0.3, 0.006)), Vector((0, -1, 0)), 0.5)[0] or nape
    knot = craft.lathe([(0.0, 0.013), (0.012, 0.011), (0.018, 0.0), (0.012, -0.011), (0.0, -0.013)], 'knot', look, 20)
    for v in knot.data.vertices: v.co = Vector((v.co.x, v.co.y * 0.8, v.co.z * 1.1))
    craft.move(craft.lumps(knot, 0.008, 0.02, p.seed), at=back + Vector((0, 0.006, 0)))
    tails = [p.tail(back + Vector((0.007 * s, 0.010, -0.004)), 0.15 - 0.02 * s, 0.042, look, 0.005, lean=0.25 * s, out=(0, 1, 0), name='kerchief end', first=0.004 * (s > 0)) for s in (-1, 1)]
    p.put('hat', thing, *hems, knot, *tails)
    p.simple([thing, *hems], 420, 'wool', 'head', team=team, shape=[sheet])
    p.simple([knot, *tails], 130, 'wool', lambda q, w: {'head': 1 - smoothly(0.0, 0.07, back.z - q.z), 'torso': smoothly(0.0, 0.07, back.z - q.z) + 1e-5}, team=team, reach=0.008)
    p.covers.append(({'head'}, h.brow + 0.055))
    return h


def braid(p, side=1, long=0.36):
    """Plaited over the shoulder; hung there by its weight when everything is put on"""
    p.later.append(lambda: _braid(p, side, long))


def _braid(p, side, long):
    import bmesh
    h = armour.Head(p)
    o = h.middle + Vector((side * 0.045, h.deep - 0.012, -0.118))
    guess = []
    for i in range(25):
        t = i / 24
        guess.append(o + Vector((side * 0.055 * min(1, t * 2.2), -0.215 * min(1.0, t * 2.4) ** 1.5, -0.055 * min(1, t * 2.4) - long * max(0.0, t - 0.30))))
    # Over the shoulder it starts above everything, and then falls
    lie = p.over(head=False)
    for i, q in enumerate(guess):
        top = lie.ray_cast(q + Vector((0, 0, 0.07)), Vector((0, 0, -1)), 0.30)[0]
        if top is not None and i < 13 and q.z < top.z + 0.022: q.z = top.z + 0.022
        front = lie.ray_cast(q + Vector((0, -0.30, 0)), Vector((0, 1, 0)), 0.45)[0]
        if front is not None and i >= 13 and q.y > front.y - 0.022: q.y = front.y - 0.022
    b, rows = bmesh.new(), []
    for i, q in enumerate(guess):
        along = (guess[min(24, i + 1)] - guess[max(0, i - 1)]).normalized()
        out = Vector((0, 0, 1)) if i < 11 else Vector((0, -1, 0))
        across = along.cross(out).normalized() * 0.012
        rows.append((b.verts.new(q - across), b.verts.new(q + across)))
    for r, q in zip(rows, rows[1:]): b.faces.new((r[0], r[1], q[1], q[0]))
    ribbon = craft.from_bmesh(b, 'braid guide')
    grip = ribbon.vertex_groups.new(name='held')
    grip.add(range(0, 6), 1.0, 'REPLACE')
    grip.add(range(6, 50), 0.25, 'REPLACE')  # she laid it there
    under = p.collider()
    craft.drape(ribbon, under, frames=36, pin='held', stiff=20, gap=0.016, mass=0.5)
    bpy.data.objects.remove(under)
    c = [v.co.copy() for v in ribbon.data.vertices]
    bpy.data.objects.remove(ribbon)
    fell = [(c[2 * i] + c[2 * i + 1]) / 2 for i in range(25)]
    path = [(fell[2 * i - 1] + fell[2 * i] * 2 + fell[2 * i + 1]) / 4 if 0 < i < 12 else fell[2 * i] for i in range(13)]
    things = []
    for k in range(3):
        strand = []
        for i in range(60):
            t = i / 59 * 12
            j = min(11, int(t))
            c = path[j].lerp(path[j + 1], t - j)
            w = 2 * math.pi * (i / 59 * 6.5 + k / 3)
            strand.append(c + Vector((0.011 * math.sin(w), 0.006 * math.sin(2 * w), 0)))
        things.append(craft.rope(strand, [0.0115 * (1 - 0.45 * i / 59) for i in range(60)], 'braid', p.hair_look, sides=2))
    things.append(craft.rope([path[-1], path[-1] + Vector((0, 0, -0.045))], [0.011, 0.004], 'braid', p.hair_look))
    # Its outline shows the plait: knob after knob, to one side and the other
    knobs = [path[min(11, int(t))].lerp(path[min(11, int(t)) + 1], t - min(11, int(t))) + Vector((0.0045 * (-1) ** i, 0, 0)) for i, t in enumerate(12 * i / 26 for i in range(27))]
    low = craft.rope(knobs + [path[-1] + Vector((0, 0, -0.045))], [0.0195 * (1 - 0.35 * i / 26) for i in range(27)] + [0.005], 'low braid', None, sides=1)
    low.hide_render = True
    p.put('hair', *things)
    top = path[0].z
    p.simple(things, 999, 'fur', lambda q, w: {'head': 1.0} if q.z > top - 0.025 else {'torso': 1.0}, shape=[low], reach=0.012)

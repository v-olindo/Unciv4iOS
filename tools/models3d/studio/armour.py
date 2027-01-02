"""
Armour and arms, fitted to a person of wardrobe.py: helmets over the measured head, plates and mail over the measured trunk, shields and blades for a closed hand.
Everything brings its low mesh along, as clothes do.
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import maps
import materials as M
from wardrobe import cut, grasp, held, part_of, placed, shield_place, smoothly

BRONZE, IRON = (0.47, 0.275, 0.115), (0.27, 0.265, 0.26)  # the game brightens metals by 1.7, see METAL_LIGHT in UnitMaterials.kt


def bronze(): return M.metal('bronze', BRONZE)
def iron(): return M.metal('iron', IRON, 0.42, patina=(0.155, 0.070, 0.034), corroded=0.7)


class Head:
    """Measures of a head, for what sits on it"""
    def __init__(self, p):
        self.brow = p.at('eye.L').z + 0.038
        ring = [v.co for v in p.body.data.vertices if abs(v.co.z - self.brow - 0.03) < 0.02 and p.bone_of and (v.co - p.head).length < 0.30]
        self.wide = max(abs(c.x) for c in ring)
        front, back = min(c.y for c in ring), max(c.y for c in ring)
        self.middle, self.deep = Vector((0, (front + back) / 2, self.brow)), (back - front) / 2
        self.high = p.top - self.brow


def bowl(h, profile, name, look, steps=56, room=0.012, back=0.0, flare=None):
    """A helmet turned around an upright axis and pressed to the oval of the head. [profile]: (share of the radius, share of the height). [back]: how far its rim goes down behind."""
    thing = craft.lathe([(r, z * (h.high + room)) for r, z in profile], name, look, steps)
    for v in thing.data.vertices:
        out = math.atan2(v.co.x, -v.co.y)
        behind = max(0.0, -math.cos(out))
        low = max(0.0, 1 - v.co.z / (h.high * 0.40)) if v.co.z < h.high * 0.40 else 0.0
        r = math.hypot(v.co.x, v.co.y)
        v.co.x *= h.wide + room
        v.co.y *= h.deep + room
        v.co.z -= back * behind ** 1.5 * low
        if flare and r > 1.02: v.co.y += flare * behind * (r - 1.0) / 0.3
        v.co += h.middle
    return thing


def cheeks(p, h, look, low=0.095, name='cheek piece'):
    """Plates that hang from the rim over ears and cheeks, cut after the face and hammered smooth"""
    out = []
    eye, jaw = p.at('eye.L'), p.at('jaw')
    for s in (-1, 1):
        b = bmesh.new()
        outline = [(0.030, 0.012), (-0.046, 0.012), (-0.050, -0.030), (-0.066, -0.058), (-0.050, -0.100), (-0.018, -0.112), (0.018, -0.086), (0.030, -0.040)]  # ahead is less
        ys = [y for y, _ in outline]
        grid = {}
        n, m = 9, 12
        for i in range(n + 1):
            for j in range(m + 1):
                z = 0.012 - 0.124 * j / m
                # where the outline is at this height
                cross = []
                for (y0, z0), (y1, z1) in zip(outline, outline[1:] + outline[:1]):
                    if (z0 - z) * (z1 - z) <= 0 and z0 != z1: cross.append(y0 + (y1 - y0) * (z - z0) / (z1 - z0))
                a, e = (min(cross), max(cross)) if cross else (-0.03, -0.02)
                y = a + (e - a) * i / n
                spot = Vector((0, h.middle.y + 0.005 + y, h.brow + z))
                hit = p.tree.ray_cast(spot + Vector((s * 0.30, 0, 0)), Vector((-s, 0, 0)))[0]
                x = abs(hit.x) if hit else 0.07
                x = max(x, h.wide * (0.99 - 0.28 * (j / m) ** 1.6) - 0.02 * max(0, -y / 0.066))
                grid[i, j] = b.verts.new((s * (x + 0.010), spot.y, spot.z))
        for i in range(n):
            for j in range(m): b.faces.new((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        plate = craft.from_bmesh(b, name, look)
        if sum(f.normal.x * s for f in plate.data.polygons) < 0: plate.data.flip_normals()
        craft.modify(plate, 'SMOOTH', factor=0.6, iterations=6)
        craft.modify(plate, 'SUBSURF', levels=1)
        craft.modify(plate, 'SOLIDIFY', thickness=0.004, offset=1)
        craft.settle(plate)
        out.append(plate)
        # a boss with rings on it, as on the finds
        for dz, r in ((-0.045, 0.019), (-0.088, 0.012)):
            hit = craft.tree_of(plate).ray_cast(Vector((s * 0.3, h.middle.y - 0.020, h.brow + dz)), Vector((-s, 0, 0)))[0]
            if hit:
                boss = craft.lathe([(0.0, 0.006), (r * 0.35, 0.005), (r * 0.5, 0.002), (r * 0.8, 0.004), (r, 0.0)], name, look, 20)
                boss.data.transform(Matrix.Translation(hit) @ Vector((s, 0, 0)).to_track_quat('Z', 'Y').to_matrix().to_4x4())
                out.append(boss)
    return out


def montefortino(p, look, feathers=True, plume=False, made_of='bronze'):
    """A high bowl with a knob, a rope pattern around the rim, a small guard for the neck, cheek pieces with bosses"""
    h = Head(p)
    shape = [(1.10, -0.030), (1.085, 0.0), (1.055, 0.05), (1.04, 0.16), (1.00, 0.34), (0.91, 0.54), (0.74, 0.74), (0.50, 0.90), (0.24, 0.99), (0.13, 1.02), (0.10, 1.07), (0.15, 1.11), (0.15, 1.16), (0.08, 1.20), (0.0, 1.205)]
    helmet = bowl(h, shape, 'helmet', look, back=0.030, flare=0.030)
    craft.modify(helmet, 'SUBSURF', levels=1)
    craft.modify(helmet, 'SOLIDIFY', thickness=0.0035, offset=-1)
    craft.settle(helmet)
    things = [craft.lumps(helmet, 0.0022, 0.05, p.seed)]
    lie = craft.tree_of(helmet)
    points, _ = craft.around(lie, h.middle + Vector((0, 0, 0.012)), (0, 0, 1), count=72, off=0.0015, reach=0.3)
    things.append(craft.rope([q + Vector((0, 0, 0.0022 * (-1) ** i)) for i, q in enumerate(points)], 0.0042, 'cable', look, closed=True))
    things += cheeks(p, h, look)
    p.put('helmet', *things)
    p.hats += [things[0]]
    p.simple(things, 700, made_of, 'head', reach=0.010)
    top = h.middle + Vector((0, 0, 1.17 * (h.high + 0.012)))
    if feathers: upright_feathers(p, top + Vector((0, 0.004, -0.030)))
    if plume: tail_of_hair(p, top)
    p.covers.append(({'head'}, h.brow + 0.045))
    return h


def italic(p, look, crest=True, made_of='bronze'):
    """Of the south of Italy, after the Attic helmet: a close cap with a raised peak over the brow, cheek pieces, a neck guard, and a crest of horsehair along it"""
    h = Head(p)
    shape = [(1.07, -0.10), (1.05, 0.0), (1.05, 0.10), (1.05, 0.22), (1.02, 0.38), (0.94, 0.56), (0.79, 0.74), (0.56, 0.89), (0.28, 0.98), (0.0, 1.01)]
    helmet = bowl(h, shape, 'helmet', look, back=0.075)
    for v in helmet.data.vertices:  # the peak: a band that rises to a point in front
        q = v.co - h.middle
        front = max(0.0, -q.y / (h.deep + 0.012))
        lift = max(0.0, 1 - abs(q.z - 0.030) / 0.030) * front ** 2
        v.co += Vector((q.x, q.y, 0)).normalized() * 0.0075 * lift * (1 - 0.3 * abs(q.x) / h.wide)
    craft.modify(helmet, 'SUBSURF', levels=1)
    craft.modify(helmet, 'SOLIDIFY', thickness=0.0035, offset=-1)
    craft.settle(helmet)
    things = [craft.lumps(helmet, 0.0020, 0.05, p.seed + 3)]
    lie = craft.tree_of(helmet)
    for z in (0.000, 0.052):
        points, _ = craft.around(lie, h.middle + Vector((0, 0, z)), (0, 0.10, 1), count=60, off=0.001, reach=0.3)
        things.append(craft.rope(points, 0.0030, 'cable', look, closed=True))
    things += cheeks(p, h, look)
    if crest:
        keel = []
        for i in range(13):  # the holder, along the middle from brow to nape
            a = math.radians(-58 + 150 * i / 12)
            way = Vector((0, math.sin(a), math.cos(a)))
            hit = lie.ray_cast(h.middle + Vector((0, 0, 0.03)) + way * 0.4, -way)[0]
            if hit: keel.append((hit, way))
        things.append(craft.strap([q + w * 0.008 for q, w in keel], [Vector((1, 0, 0))] * len(keel), 0.020, 0.012, 'crest holder', look))
        crest_of_hair(p, [(q + w * 0.014, w) for q, w in keel])
    p.put('helmet', *things)
    p.hats += [things[0]]
    p.simple(things, 760, made_of, 'head', reach=0.010)
    p.covers.append(({'head'}, h.brow + 0.045))
    return h


def _fan(rows, name, look, thick):
    """A flat thing from rows of points, with a little thickness"""
    b = bmesh.new()
    verts = [[b.verts.new(q) for q in row] for row in rows]
    for a, c in zip(verts, verts[1:]):
        for i in range(len(a) - 1): b.faces.new((a[i], a[i + 1], c[i + 1], c[i]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    out = craft.from_bmesh(b, name, look)
    craft.modify(out, 'SOLIDIFY', thickness=thick, offset=0)
    return craft.settle(out)


def crest_of_hair(p, keel, long=0.085, team=0.5):
    """Horsehair, stiff and cut to one height, dyed"""
    look = M.strands('dyed hair', (0.66, 0.66, 0.66), 1.25, change=0.22)
    path = [q for q, _ in keel]
    ridge = craft.strap(path, [w for _, w in keel], 0.014, 0.004, 'ridge', look)
    def way(q, n):
        near = min(keel, key=lambda e: (e[0] - q).length)
        return near[1] + Vector((q.x * 6, 0.16, 0))
    strands = craft.coat(ridge, 4200, long, 'crest', look, flow=way, lift=0.1, curl=0.035, thick=0.0034, seed=p.seed + 5, steps=4, clump=0.12)
    rows = []
    for side in (1,):
        for k in (0.0, 0.5, 1.0): rows.append([q + w * (long * 1.0 * k) + Vector((0, 0.012 * k, 0)) for q, w in keel])
    low = _fan(rows, 'low crest', None, 0.026)
    _comb(low, [w for _, w in keel], path)
    p.put('crest', ridge, strands)
    p.piece(low, [ridge, strands], 'fur', 'head', team=team, hair=look)


def _comb(low, ways, path):
    """Places on the swatch of hair: across along the keel, along the strands"""
    layer = low.data.uv_layers.new(name='atlas').data
    for l in low.data.loops:
        q = low.data.vertices[l.vertex_index].co
        i = min(range(len(path)), key=lambda i: (path[i] - q).length - (q - path[i]).dot(ways[i]) * 0.9)
        far = sum((b - a).length for a, b in zip(path[:i], path[1:i + 1]))
        layer[l.index].uv = (far + q.x * 0.5, max(0.0, (q - path[i]).dot(ways[i])))


def tail_of_hair(p, top, long=0.24, team=0.5):
    """A plume of horsehair from the knob, falling back"""
    look = M.strands('dyed hair', (0.66, 0.66, 0.66), 1.25, change=0.22)
    path = [top + Vector(q) for q in ((0, 0, -0.01), (0, 0.004, 0.035), (0, 0.040, 0.060), (0, 0.090, 0.030), (0, 0.120, -0.040), (0, 0.130, -0.130))]
    core = craft.rope(path, [0.010, 0.013, 0.018, 0.022, 0.020, 0.006], 'plume core', look)
    def way(q, n):
        i = min(range(len(path) - 1), key=lambda i: ((path[i] + path[i + 1]) / 2 - q).length)
        return (path[i + 1] - path[i]).normalized()
    strands = craft.coat(core, 2600, 0.085, 'plume', look, flow=way, lift=0.25, curl=0.10, thick=0.0030, seed=p.seed + 9, steps=4, clump=0.5)
    low = craft.rope(path, [0.012, 0.018, 0.027, 0.031, 0.026, 0.004], 'low plume', None, sides=1)
    maps.thin(low, 190)
    layer = low.data.uv_layers.new(name='atlas').data
    for l in low.data.loops:
        q = low.data.vertices[l.vertex_index].co
        i = min(range(len(path)), key=lambda i: (path[i] - q).length)
        layer[l.index].uv = (0.06 + math.atan2(q.x, 0.02) * 0.03, 0.045 * i)
    p.put('crest', core, strands)
    p.piece(low, [core, strands], 'fur', 'head', team=team, hair=look)


def upright_feathers(p, at, count=3, long=0.27, team=0.5):
    """Three tall feathers, as Polybius tells of the hastati"""
    look, quill = M.woven('dyed feather', (0.78, 0.78, 0.78), threads=700, deep=0.85), M.plain('quill', (0.60, 0.55, 0.42), 0.5)
    things = []
    for i in range(count):
        lean = (i - (count - 1) / 2) * 19
        rows = []
        for j in range(9):
            t = j / 8
            wide = 0.021 * math.sin(math.pi * min(1, 0.10 + 0.80 * t) ) ** 0.7 * (1 if t < 0.97 else 0.2)
            bend = -0.035 * t * t
            rows.append([Vector((x * wide, -bend * (1 if True else 0) + 0.006 * abs(x), 0.03 + long * t)) for x in (-1, -0.5, 0, 0.5, 1)])
        vane = _fan(rows, 'feather', look, 0.0026)
        rib = craft.rope([(0, 0, 0), (0, 0.002, long * 0.4), (0, 0.020, long * 0.8), (0, 0.032, long)], [0.0036, 0.0030, 0.0022, 0.001], 'quill', quill)
        for t in (vane, rib):
            craft.move(t, turn=(0, lean, 0))
            craft.move(t, at=at + Vector(((i - 1) * 0.006, 0.0, 0)))
            things.append(t)
    p.put('crest', *things)
    p.simple([t for t in things if t.name.startswith('feather')], 64 * count, 'wool', 'head', team=team, reach=0.006)
    p.simple([t for t in things if t.name.startswith('quill')], 14 * count, 'horn', 'head', reach=0.005, far=False)


# --- On the body

def _rims(thing):
    """The open edges of a sheet, each as a ring of places in order"""
    b = bmesh.new()
    b.from_mesh(thing.data)
    left, rings = {e for e in b.edges if e.is_boundary}, []
    while left:
        e = left.pop()
        ring, v = [e.verts[0]], e.verts[1]
        while v is not ring[0]:
            ring.append(v)
            e = next((x for x in v.link_edges if x in left), None)
            if e is None: break
            left.discard(e)
            v = e.other_vert(v)
        if len(ring) > 8: rings.append([x.co.copy() for x in ring[::2]])
    b.free()
    return rings


def samnite_belt(p, look):
    """Of sheet bronze, a hand wide, sewn onto leather through holes along its edges, closed with two hooks that end in leaves"""
    band, points, normals = p._hoop(p.over(blouse=False), p.waist.z - 0.012, 0.085, 0.005, 0.002, look, 'belt')
    on = craft.tree_of(band)
    studs, hooks = [], []
    for i in range(0, 72, 2):
        for s in (-1, 1):
            stud = craft.lathe([(0.0, 0.0030), (0.0026, 0.0022), (0.0036, -0.001)], 'rivet', look, 8)
            n = normals[i % len(points)]
            q = points[i % len(points)] + Vector((0, 0, s * 0.036))
            q = on.ray_cast(q + n * 0.06, -n, 0.12)[0] or q
            stud.data.transform(Matrix.Translation(q) @ normals[i % len(points)].to_track_quat('Z', 'Y').to_matrix().to_4x4())
            studs.append(stud)
    front = min(points, key=lambda q: q.y + abs(q.x) * 0.3)
    for z in (-0.020, 0.020):
        o = front + Vector((0, -0.008, z))
        hooks.append(craft.rope([o + Vector(q) for q in ((0.070, 0.006, 0), (0.030, -0.001, 0), (-0.010, -0.003, 0), (-0.030, -0.007, 0), (-0.036, -0.002, 0))], [0.0035, 0.0060, 0.0052, 0.0042, 0.0020], 'hook', look))
        for a in (-38, 0, 38): hooks.append(craft.rope([o + Vector((0.060, 0.003, 0)), o + Vector((0.060 + 0.022 * math.cos(math.radians(a)), 0.006, 0.022 * math.sin(math.radians(a))))], [0.0055, 0.0022], 'hook', look))
    p.put('belt', band, *studs, *hooks)
    p.worn.append(band)
    p.simple([band, *studs], 300, 'bronze', 'hips', shape=[band], reach=0.010)
    p.simple(hooks, 110, 'bronze', 'hips', reach=0.006, far=False)


def _front(p, x, z, back=False):
    """A place on the trunk with its clothes, and the way out"""
    tree = p.over()
    s = 1 if back else -1
    spots = [tree.ray_cast(Vector((x + dx, s * 1.0, z + dz)), Vector((0, -s, 0)))[0] for dx, dz in ((0, 0), (0.03, 0), (-0.03, 0), (0, 0.03), (0, -0.03))]
    if None in spots: return None
    n = (spots[1] - spots[2]).cross(spots[3] - spots[4]).normalized()
    if n.y * s < 0: n = -n
    return spots[0], n


def _with(p, plates):
    """What straps lie on: trunk and clothes, and the plates they hold"""
    b = bmesh.new()
    bare = p._no_sleeves(part_of(p.body, lambda i, c: p.bone_of[i] in ('torso', 'hips'), 'trunk'))  # adds the clothes, and removes this
    for t in plates: b.from_mesh(t.data)
    held_ = craft.from_bmesh(b, 'plates')
    tree = craft.tree_of(held_)
    bpy.data.objects.remove(held_)
    def hit(origin, way, far=0.6):
        """The outermost of both, seen from outside"""
        found = [h for h in (tree.ray_cast(origin, way, far), bare.ray_cast(origin, way, far)) if h[0] is not None]
        return min(found, key=lambda h: (h[0] - origin).length)[0] if found else None
    return hit


def _taut(points, normals, rounds=6):
    """A strap under tension spans what is hollow: every point that lies behind the line between its neighbours comes out to it"""
    for _ in range(rounds):
        for i in range(1, len(points) - 1):
            middle = (points[i - 1] + points[i + 1]) / 2
            behind = (middle - points[i]).dot(normals[i])
            if behind > 0: points[i] = points[i] + normals[i] * behind * 0.9
    return points, normals


def _strap_over(hit, center, plane, start, end, wide, look, steps=34, off=0.005, name='plate strap', until=None):
    """From angle to angle (degrees: 0 up, 90 back, -90 front) in an upright [plane] through [center], on top of whatever is there. (strap, its points, its normals)"""
    points, normals = [], []
    for i in range(steps + 1):
        a = math.radians(start + (end - start) * i / steps)
        way = plane(a)
        spot = hit(center(a) + way * 0.5, -way)
        if spot is None: continue
        points.append(spot + way * off)
        normals.append(way)
        if until and until(points[-1]): break
    points, normals = _taut(points, normals)
    return craft.strap(points, normals, wide, 0.006, name, look), points, normals


def _riveted(p, plates):
    """Weights of straps: as stiff as the plate where they are riveted to it, and a hand's breadth on with the cloth they lie on, or it would come over them when an arm is lifted"""
    b = bmesh.new()
    for t in plates: b.from_mesh(t.data)
    whole = craft.from_bmesh(b, 'riveted')
    tree, as_shirt = craft.tree_of(whole), p.like_shirt()
    bpy.data.objects.remove(whole)
    def on(q, w):
        k = smoothly(0.012, 0.075, tree.find_nearest(q)[3])
        cloth = as_shirt(q, w)
        total = sum(cloth.values()) or 1
        out = {b: x / total * k for b, x in cloth.items()}
        out['torso'] = out.get('torso', 0) + 1 - k
        return out
    return on


def _rivets(points, normals, wide, look, at=(1,), size=0.0062):
    """Heads of bronze through a strap, in pairs, and a plate beneath them"""
    out = []
    for i in at:
        q, n = points[i], normals[i]
        along = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        side = along.cross(n).normalized()
        n = side.cross(along).normalized() * (1 if side.cross(along).dot(n) > 0 else -1)
        for s in (-0.28, 0.28):
            head = craft.lathe([(0.0, size * 0.75), (size * 0.6, size * 0.6), (size, 0.0), (size * 0.9, -0.002)], 'rivet', look, 12)
            head.data.transform(Matrix.Translation(q + side * wide * s + n * 0.0032) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4())
            out.append(head)
    return out


def three_discs(p, look, strap):
    """Breast and back plates of three discs each, hung over the shoulders and closed at the sides by straps that are riveted onto their rims"""
    things, belts, heads = [], [], []
    r, spots = 0.083, {}
    for back in (False, True):
        for x, dz in ((-0.088, -0.145), (0.088, -0.145), (0.0, -0.290)):
            found = _front(p, x, p.neck.z + dz, back)
            if not found: continue
            at, n = found
            n = (n + Vector((0, 1 if back else -1, 0)) * 1.2).normalized()
            disc = craft.lathe([(0.0, 0.026), (0.010, 0.025), (0.016, 0.019), (0.019, 0.014), (0.024, 0.0135), (0.028, 0.019), (0.032, 0.0205), (0.036, 0.019), (0.040, 0.0125), (0.050, 0.0115), (0.054, 0.0165), (0.058, 0.0175), (0.062, 0.0160), (0.066, 0.0085), (r - 0.008, 0.0080), (r - 0.004, 0.0105), (r, 0.006), (r - 0.002, -0.003)], 'disc', look, 44)
            disc.data.transform(Matrix.Translation(at + n * 0.010) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4())
            things.append(disc)
            spots[back, x] = at
    # The discs of a plate are one piece: bridges of sheet between them
    for back in (False, True):
        for a, b in ((-0.088, 0.088), (-0.088, 0.0), (0.088, 0.0)):
            if (back, a) in spots and (back, b) in spots:
                one, two = spots[back, a], spots[back, b]
                out = Vector((0, 1 if back else -1, 0))
                things.append(craft.strap([one.lerp(two, k) + out * (0.013 + 0.004 * math.sin(math.pi * k)) for k in (0.30, 0.42, 0.5, 0.58, 0.70)], [out] * 5, 0.046, 0.006, 'bridge', look))
    hit = _with(p, things)
    for s in (-1, 1):
        middle = p.neck.z - 0.145
        plane = lambda a: Vector((0, math.sin(a), math.cos(a)))
        center = lambda a, s=s: Vector((s * (0.088 + 0.018 * max(0.0, math.cos(a))), p.neck.y + 0.01, middle + 0.058))
        band, points, normals = _strap_over(hit, center, plane, -90, 90, 0.036, strap)
        belts.append(band)
        heads += _rivets(points, normals, 0.036, look, (0, len(points) - 1))
    low = Vector((0, p.waist.y, p.neck.z - 0.290))
    for s in (-1, 1):
        plane = lambda a, s=s: Vector((s * math.cos(a), math.sin(a), 0))
        # From rim to rim: the discs reach 8 cm to either side, and the strap a finger's breadth onto them
        front = math.degrees(math.atan2(spots.get((False, 0.0), low).y - low.y, 0.066))
        behind = math.degrees(math.atan2(spots.get((True, 0.0), low).y - low.y, 0.066))
        band, points, normals = _strap_over(hit, lambda a: low, plane, front, behind, 0.032, strap, 44, off=0.008)
        belts.append(band)
        heads += _rivets(points, normals, 0.032, look, (0, len(points) - 1))
    p.put('plates', *things, *belts, *heads)
    p.simple(things, 700, 'bronze', 'torso', reach=0.010)
    p.simple(belts, 340, 'leather', _riveted(p, things), reach=0.008)
    p.simple(heads, 16 * 12, 'bronze', 'torso', reach=0.005, far=False)


def breastplate(p, look, strap):
    """The square plate of those who could not pay for mail, a span wide, on straps that are riveted onto its corners and sides and meet on the back"""
    at, n = _front(p, 0.0, p.neck.z - 0.190)
    half = 0.098
    b = bmesh.new()
    bmesh.ops.create_grid(b, x_segments=14, y_segments=14, size=half)
    for v in b.verts:
        x, y = v.co.x / half, v.co.y / half
        r = math.hypot(x, y)
        v.co.z = -0.022 * (x * x * 0.9 + y * y * 0.25) + 0.0045 * (1 if 0.52 < r < 0.62 else 0) + 0.006 * max(0, 1 - r / 0.28) + 0.004 * (max(abs(x), abs(y)) > 0.90)
    plate = craft.from_bmesh(b, 'plate', look)
    craft.modify(plate, 'SUBSURF', levels=1)
    craft.modify(plate, 'SOLIDIFY', thickness=0.004, offset=1)
    craft.settle(plate)
    n = (n + Vector((0, -1, 0))).normalized()
    plate.data.transform(Matrix.Translation(at + n * 0.010) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    # As close as the cloth beneath lets it come
    bare, short = p.over(head=False), 0.0
    for v in plate.data.vertices:
        hit = bare.ray_cast(v.co + Vector((0, -0.5, 0)), Vector((0, 1, 0)), 1.0)[0]
        if hit: short = max(short, v.co.y - hit.y + 0.003)
    plate.data.transform(Matrix.Translation((0, -short, 0)))
    belts, heads = [], []
    hit = _with(p, [plate])
    top = max(v.co.z for v in plate.data.vertices)
    low = Vector((0, p.waist.y, at.z - 0.032))
    for s in (-1, 1):
        plane = lambda a: Vector((0, math.sin(a), math.cos(a)))
        center = lambda a, s=s: Vector((s * (0.070 + 0.026 * max(0.0, math.cos(a)) ** 2), p.neck.y + 0.01, top - 0.024))
        band, points, normals = _strap_over(hit, center, plane, -90, 150, 0.032, strap, until=lambda q: q.y > p.neck.y + 0.03 and q.z < low.z + 0.004)
        belts.append(band)
        heads += _rivets(points, normals, 0.032, look, (0, len(points) - 1))
    plane = lambda a: Vector((math.sin(a), -math.cos(a), 0))
    side = math.degrees(math.atan2(half - 0.040, low.y - (at.y - 0.02)))
    band, points, normals = _strap_over(hit, lambda a: low, plane, side, 360 - side, 0.034, strap, 72, off=0.008)
    belts.append(band)
    heads += _rivets(points, normals, 0.034, look, (0, len(points) - 1))
    p.put('plates', plate, *belts, *heads)
    p.simple([plate], 260, 'bronze', 'torso', reach=0.010)
    p.simple(belts, 380, 'leather', _riveted(p, [plate]), reach=0.008)
    p.simple(heads, 12 * 12, 'bronze', 'torso', reach=0.005, far=False)


def mail(p, sleeve=0.42, long=0.20, doubling=True, clasp=None, triangles=1500):
    """A shirt of riveted rings, heavy and close, with flaps over the shoulders held by hooks"""
    look = M.mail('mail')
    p.shirt(look, sleeve=sleeve, slack=0.03, made_of='mail', folds=0.008, thick=0.007, gap=0.014, name='mail shirt', triangles=triangles)
    if long: p.skirt(look, long=long, flare=0.20, folds=7, deep=0.05, made_of='mail', triangles=420, thick=0.007, name='mail skirt', stiff=14)
    if not doubling: return
    flaps, ends = [], []
    hit = _with(p, [])
    for s in (-1, 1):
        plane = lambda a: Vector((0, math.sin(a), math.cos(a)))
        center = lambda a, s=s: Vector((s * (0.088 + 0.024 * max(0.0, math.cos(a))), p.neck.y + 0.01, p.neck.z - 0.150))
        flap, points, normals = _strap_over(hit, center, plane, -90, 78, 0.078, look, off=0.004, name='flap')
        flaps.append(flap)
        ends.append((points[1], normals[1]))
    p.put('mail', *flaps)
    p.worn.extend(flaps)
    p.simple(flaps, 260, 'mail', p.calm, reach=0.010)
    if clasp:
        # Two serpents that hook into studs on the flaps
        (a, n), (e, m) = ends
        a, e = a + n * 0.009, e + m * 0.009
        mid = (a + e) / 2 + Vector((0, -0.014, -0.004))
        hook = craft.rope([a + Vector((0.006, 0, 0.012)), a + Vector((-0.010, -0.002, 0.010)), a + Vector((-0.010, -0.002, -0.010)), a + Vector((0.012, -0.004, -0.010)), a.lerp(mid, 0.5) + Vector((0, -0.006, 0.012)), mid, e.lerp(mid, 0.5) + Vector((0, -0.006, -0.012)),
                           e + Vector((-0.012, -0.004, 0.010)), e + Vector((0.010, -0.002, 0.010)), e + Vector((0.010, -0.002, -0.010)), e + Vector((-0.006, 0, -0.012))], 0.0052, 'hook', clasp)
        studs = []
        for q, n in ((a, n), (e, m), (mid, Vector((0, -1, 0.1)).normalized())):
            stud = craft.lathe([(0.0, 0.009), (0.006, 0.0075), (0.0095, 0.002), (0.0085, -0.004)], 'rivet', clasp, 16)
            stud.data.transform(Matrix.Translation(q) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4())
            studs.append(stud)
        p.put('mail', hook, *studs)
        p.simple([hook, *studs], 190, 'bronze', 'torso', reach=0.006, far=False)


def greaves(p, look, sides='RL', made_of='bronze'):
    """Sprung around the calf, with a ridge along the shin and the knee worked out"""
    for s in sides:
        a, c = p.at('lowerleg01.' + s), p.at('foot.' + s)
        b = bmesh.new()
        b.from_mesh(p.body.data)
        b.faces.ensure_lookup_table()
        bmesh.ops.delete(b, geom=[f for f in b.faces if p.bone_of[f.index] not in ('shin' + s, 'leg' + s, 'foot' + s)], context='FACES')
        cut(b, a + Vector((0, 0, 0.055)), (0, 0, 1))
        cut(b, c + Vector((0, 0, 0.028)), (0, 0, -1))
        cut(b, Vector((0, a.y + 0.055, 0)), (0, 1, 0))
        b.normal_update()
        for v, n in [(v, v.normal.copy()) for v in b.verts]:
            t = (v.co.z - c.z) / (a.z - c.z)
            ridge = max(0.0, 1 - abs(v.co.x - a.x) / 0.018) * (n.y < 0)
            knee = math.exp(-((v.co.z - a.z + 0.005) / 0.030) ** 2) * max(0.0, -n.y)
            v.co += n * (0.009 + 0.004 * ridge + 0.008 * knee)
        plate = craft.from_bmesh(b, 'greave')
        plate.data.materials.clear()
        plate.data.materials.append(look)
        craft.modify(plate, 'SMOOTH', factor=0.5, iterations=4)
        craft.modify(plate, 'SUBSURF', levels=1)
        craft.settle(plate)
        sheet = p.sheet(plate, 0.003)
        craft.modify(plate, 'SOLIDIFY', thickness=0.004, offset=1)
        craft.settle(plate)
        rolled = [craft.rope(loop, 0.0040, 'greave edge', look, closed=True) for loop in _rims(sheet)]
        straps, lie = [], p.tree
        for z in (c.z + 0.072, a.z - 0.060):
            points, normals = craft.around(lie, Vector(((a.x + c.x) / 2, a.y + (c.y - a.y) * (a.z - z) / (a.z - c.z), z)), (0, 0, 1), count=40, off=0.006, reach=0.14)
            behind = [(q, n) for q, n in zip(points, normals) if q.y > a.y + 0.022]
            behind.sort(key=lambda e: e[0].x)
            if len(behind) > 3: straps.append(craft.strap([q for q, _ in behind], [n for _, n in behind], 0.017, 0.005, 'greave strap', M.hide('leather 0', (0.15, 0.075, 0.035), rough=0.6)))
        p.put('greaves', plate, *rolled, *straps)
        p.worn.append(plate)
        if straps: p.simple(straps, 60, 'leather', 'shin' + s, reach=0.007, far=False)
        p.simple([plate, *rolled], 250, made_of, 'shin' + s, shape=[sheet], reach=0.012)


# --- In the hands

def _shield(p, tall, low, far, marks_low, marks_far, made_of='wood', reach=0.016, handle=()):
    m = shield_place(p.rig)
    for t in tall: t.data.transform(m)
    for t, marks in ((low, marks_low), (far, marks_far)):
        a = t.data.attributes.new('team', 'FLOAT', 'FACE')
        a.data.foreach_set('value', [marks(f.center, f.normal) for f in t.data.polygons])
        t.data.transform(m)
        t.hide_render = True
    p.put('shield', *tall)
    teams = [d.value for d in low.data.attributes['team'].data]
    p.piece(low, [t for t in tall if t not in handle], made_of, 'handL', team=lambda f: teams[f.index], alone=True, reach=reach, away=far)


def round_shield(p, radius=0.40, look=None):
    """Of wood faced with painted hide, hollow as a dish, its rim and boss of bronze"""
    edge = look or bronze()
    q = min(1.0, radius / 0.40)  # a rider's is smaller, and so is all that is on it
    def dome(r): return 0.085 * max(0.0, 1 - (r / (radius - 0.035)) ** 2.4) + 0.006
    rings = [x * q for x in (0.0, 0.03, 0.07, 0.105, 0.14, 0.18, 0.22, 0.255, 0.29, 0.325)] + [radius - 0.035]
    face = craft.lathe([(r, dome(r)) for r in rings], 'face', None, 72)
    paint, second, raw = M.dyed('paint outer'), M.dyed('paint inner'), M.hide('rawhide', (0.42, 0.29, 0.17))
    for m in (paint, second, raw): face.data.materials.append(m)
    def mark(c, n=None):
        r, a = math.hypot(c.x, c.y), (math.atan2(c.y, c.x) / (2 * math.pi)) % 1
        if r < 0.075 * q or r > radius - 0.045: return 1.0
        r /= q
        return 0.0 if 0.255 < r < 0.300 or 0.105 < r < 0.245 and (a * 6) % 1 < 0.5 - (r - 0.105) * 1.2 else 0.5
    for f in face.data.polygons: f.material_index = {1.0: 2, 0.5: 0, 0.0: 1}[mark(f.center)]
    craft.modify(face, 'SUBSURF', levels=2)
    craft.settle(face)
    craft.lumps(face, 0.006, 0.12, p.seed)
    craft.modify(face, 'SOLIDIFY', thickness=0.008, offset=-1)
    craft.settle(face)
    rim = craft.lathe([(radius - 0.052, dome(radius - 0.052) + 0.004), (radius - 0.030, 0.014), (radius - 0.010, 0.012), (radius, 0.004), (radius - 0.006, -0.006), (radius - 0.040, -0.004)], 'rim', edge, 72)
    boss = craft.lathe([(0.0 * q, dome(0) + 0.050), (0.018 * q, dome(0) + 0.046), (0.036 * q, dome(0) + 0.032), (0.050 * q, dome(0) + 0.012), (0.056 * q, dome(0) + 0.006), (0.078 * q, dome(0.078 * q) + 0.005), (0.080 * q, dome(0.08 * q) - 0.002)], 'boss', edge, 40)
    nails = []
    for i in range(20):
        a = 2 * math.pi * i / 20
        nail = craft.lathe([(0.0, 0.006), (0.004, 0.005), (0.0065, 0.0)], 'rivet', edge, 10)
        nails.append(craft.move(nail, at=((radius - 0.022) * math.cos(a), (radius - 0.022) * math.sin(a), 0.0125)))
    plank = M.wood('limewood', (0.36, 0.25, 0.14), stretch=(1.2, 14, 14))
    inside = craft.lathe([(r, dome(r) - 0.012) for r in (0.0, 0.1 * q, 0.2 * q, 0.3 * q, radius - 0.04)], 'inside', plank, 48)
    inside.data.flip_normals()
    grip = craft.rope([(0, -0.11 * q, 0.055), (0, -0.075, -0.004), (0, 0, -0.008), (0, 0.075, -0.004), (0, 0.11 * q, 0.055)], 0.0125, 'grip', M.hide('grip', (0.12, 0.06, 0.03)))
    low = craft.lathe([(0.0 * q, dome(0) + 0.050), (0.036 * q, dome(0) + 0.033), (0.055 * q, dome(0) + 0.008), (0.078 * q, dome(0.078 * q) + 0.006), (0.105 * q, dome(0.105 * q) + 0.003), (0.180 * q, dome(0.18 * q) + 0.003), (0.255 * q, dome(0.255 * q) + 0.003), (0.300 * q, dome(0.30 * q) + 0.003),
                       (radius - 0.045, dome(radius - 0.045) + 0.005), (radius - 0.022, 0.014), (radius, 0.004), (radius - 0.030, -0.006), (0.24 * q, dome(0.24 * q) - 0.013), (0.0 * q, dome(0) - 0.013)], 'low shield', None, 30)
    far = craft.lathe([(0.0 * q, dome(0) + 0.045), (0.078 * q, dome(0.078 * q) + 0.006), (0.25 * q, dome(0.25 * q) + 0.005), (radius - 0.045, 0.014), (radius, 0.004), (0.0 * q, dome(0) - 0.02)], 'far shield', None, 12)
    def marks(c, n): return 1.0 if n.z < 0.25 else mark(c)
    def marks_far(c, n): return 1.0 if n.z < 0.25 or math.hypot(c.x, c.y) > radius - 0.05 or math.hypot(c.x, c.y) < 0.06 * q else 0.0 if math.hypot(c.x, c.y) < 0.20 * q else 0.5
    _shield(p, [face, rim, boss, *nails, inside, grip], low, far, marks, marks_far, 'bronze', handle=[grip])


def scutum(p, high=1.06, wide=0.62, bend=0.42):
    """Oblong with round corners, bent around the body: two layers of wood under canvas and calfskin, a rib down the middle that swells to a boss, its edge bound. Painted."""
    edge = bronze()
    def place(u, v, off=0.0):
        """[u], [v]: -1 to 1 across and up"""
        # corners rounded as a superellipse
        k = (abs(u) ** 5 + abs(v) ** 5) ** 0.2
        m = max(abs(u), abs(v)) / k if k > 1e-6 else 1
        x, y = u * m * wide / 2, v * m * high / 2
        a = x / bend
        return Vector(((bend + off) * math.sin(a), y, (bend + off) * math.cos(a) - bend + 0.075))
    def board(nu, nv, off, name, look=None):
        b = bmesh.new()
        grid = [[b.verts.new(place(2 * i / nu - 1, 2 * j / nv - 1, off)) for j in range(nv + 1)] for i in range(nu + 1)]
        for i in range(nu):
            for j in range(nv): b.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
        return craft.from_bmesh(b, name, look)
    paint, second = M.dyed('paint outer'), M.dyed('paint inner')
    def mark(c, n=None):
        """A frame inside the edge and two bands across: along the rows and columns of the low mesh, so that no steps are seen. Of this game, not from any legion."""
        u, v = abs(math.asin(max(-1.0, min(1.0, c.x / bend))) * bend) / (wide / 2), abs(c.y) / (high / 2)
        column, row = int(min(u, 0.999) * 8), int(min(v, 0.999) * 11)  # cells from the middle to the edge
        return 0.0 if column == 6 and row < 10 or row == 9 and column < 7 or row == 4 and column < 7 else 0.5
    face = board(44, 72, 0.0, 'face')
    for m in (paint, second): face.data.materials.append(m)
    for f in face.data.polygons: f.material_index = 0 if mark(f.center) else 1
    craft.modify(face, 'SUBSURF', levels=1)
    craft.settle(face)
    craft.lumps(face, 0.005, 0.12, p.seed)
    plank = M.wood('limewood', (0.36, 0.25, 0.14), stretch=(1.2, 14, 14))
    inside = board(12, 20, -0.010, 'inside', plank)
    inside.data.flip_normals()
    ring = []
    for i in range(96):
        a = 2 * math.pi * i / 96
        c, s = math.cos(a), math.sin(a)
        k = max(abs(c), abs(s))
        ring.append(place(c / k, s / k, -0.004))
    rim = craft.rope(ring, 0.0095, 'rim', edge, closed=True)
    rib_look = M.wood('rib', (0.30, 0.19, 0.10))
    rib = craft.rope([place(0, v, 0.004) for v in [-0.86 + 1.72 * i / 20 for i in range(21)]], [0.006 + 0.012 * math.exp(-((i - 10) / 4.0) ** 2) * 1.0 + 0.004 for i in range(21)], 'rib', rib_look, sides=4)
    boss = craft.lathe([(0.0, 0.046), (0.018, 0.043), (0.036, 0.032), (0.050, 0.014), (0.060, 0.006), (0.080, 0.003), (0.082, -0.002)], 'boss', edge, 36)
    for v in boss.data.vertices: v.co.y *= 1.35; v.co.z += 0.078
    nails = []
    for x, y in ((-0.062, 0.05), (0.062, 0.05), (-0.062, -0.05), (0.062, -0.05)):
        nail = craft.lathe([(0.0, 0.007), (0.005, 0.005), (0.007, 0.0)], 'rivet', edge, 10)
        nails.append(craft.move(nail, at=(x, y, 0.078)))
    grip = craft.rope([(0, -0.10, 0.045), (0, -0.07, -0.004), (0, 0, -0.008), (0, 0.07, -0.004), (0, 0.10, 0.045)], 0.0125, 'grip', M.hide('grip', (0.12, 0.06, 0.03)))
    def whole(nu, nv, name, bossed):
        front, back = board(nu, nv, 0.004, name), board(max(2, nu // 3), max(2, nv // 3), -0.012, name)
        for v in front.data.vertices:
            x, y = v.co.x, v.co.y
            v.co.z += 0.014 * max(0, 1 - abs(x) / 0.03) * (abs(y) < high * 0.44) + bossed * 0.042 * max(0.0, 1 - (x / 0.065) ** 2 - (y / 0.085) ** 2)
        back.data.flip_normals()
        b = bmesh.new()
        for t in (front, back): b.from_mesh(t.data)
        for t in (front, back): bpy.data.objects.remove(t)
        bmesh.ops.bridge_loops(b, edges=[e for e in b.edges if e.is_boundary])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        out = craft.from_bmesh(b, name)
        return out
    low = whole(16, 22, 'low shield', 1)
    far = whole(4, 6, 'far shield', 0)
    def edge_of(c): return max(abs(math.asin(max(-1, min(1, c.x / bend))) * bend) / (wide / 2), abs(c.y) / (high / 2)) > 0.975
    def marks(c, n): return 1.0 if n.z < 0.2 or edge_of(c) or (c.x / 0.062) ** 2 + (c.y / 0.085) ** 2 < 1 or abs(c.x) < 0.012 and abs(c.y) < high * 0.44 else mark(c)
    _shield(p, [face, inside, rim, rib, boss, *nails, grip], low, far, marks, lambda c, n: 1.0 if n.z < 0.2 else 0.0 if abs(c.x) < wide * 0.12 else 0.5, 'paint', handle=[grip], reach=0.014)


def spear(p, side='R', long=2.30, grip_at=1.10, head=0.30, look=None, butt=True, name='spear', shaft=(0.36, 0.235, 0.115), thick=1.0, ready=True):
    """Of ash, its blade with a midrib as long as a forearm, a spike at the foot, and hide where the hand is. [grip_at]: from the foot"""
    metal = look or bronze()
    down, up = -grip_at, long - grip_at
    wood = M.wood('ash', shaft)
    things = [craft.lathe([(0.0, down), (0.0115 * thick, down + 0.002), (0.0135 * thick, 0.0), (0.0115 * thick, up + 0.004), (0.0, up + 0.006)], name + ' shaft', wood, 16)]
    craft.lumps(things[0], 0.0025, 0.10, p.seed)
    b = bmesh.new()
    rows = []
    for j in range(17):
        t = j / 16  # from the socket to the tip
        z = up - 0.02 + head * t
        if t < 0.28: wide, deep = 0.0150 * thick, 0.0150 * thick
        else:
            u = (t - 0.28) / 0.72
            wide = 0.0150 + 0.024 * math.sin(math.pi * u ** 0.62) * (1 - u * 0.25) - 0.013 * u
            deep = 0.0140 * (1 - u) + 0.0015
        rows.append([b.verts.new((wide * c if t >= 0.28 else wide * math.cos(a), deep * (1 - abs(c)) ** 1.0 * sgn if t >= 0.28 else deep * math.sin(a), z))
                     for a, c, sgn in [(2 * math.pi * i / 12, math.cos(2 * math.pi * i / 12), 1 if math.sin(2 * math.pi * i / 12) >= 0 else -1) for i in range(12)]])
    for r, q in zip(rows, rows[1:]):
        for i in range(12): b.faces.new((r[i], r[(i + 1) % 12], q[(i + 1) % 12], q[i]))
    b.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    blade = craft.from_bmesh(b, name + ' head', metal)
    craft.modify(blade, 'SUBSURF', levels=1)
    metals = [craft.settle(blade)]
    metals.append(craft.lathe([(0.0158 * thick, up - 0.03), (0.0185 * thick, up - 0.022), (0.0158 * thick, up - 0.014)], name + ' head', metal, 16))
    if butt: metals.append(craft.lathe([(0.0125 * thick, down + 0.07), (0.0150 * thick, down + 0.06), (0.0135 * thick, down), (0.007, down - 0.05), (0.0, down - 0.10)], name + ' foot', metal, 14))
    over = craft.tree_of(things[0])
    points, _ = craft.around(over, (0, 0, -0.075), (0, 0, 1), 15, 0.15, 170, 0.0012, 0.1)
    things.append(craft.rope(points, 0.0036, 'grip', M.hide('grip', (0.12, 0.06, 0.03))))
    at = held(p.rig, side)
    if ready: placed([*things, *metals], *at)
    p.put('weapon', *things, *metals)
    if ready:
        # Thinned, so slender a thing would become a line: its low mesh is turned anew with seven sides, and with four for afar
        low, far = list(craft.lathe([(0.0, down), (r * thick, down + 0.002), (r * 1.10 * thick, -0.078), (r * 1.22 * thick, -0.070), (r * 1.22 * thick, 0.070), (r * 1.10 * thick, 0.078), (r * thick, up - 0.045), (0.0, up - 0.043)][::step], 'low shaft', None, n) for r, step, n in ((0.0138, 1, 7),))[0], craft.lathe([(0.0, down), (0.0165 * thick, down + 0.002), (0.0165 * thick, up - 0.045), (0.0, up - 0.043)], 'far shaft', None, 4)
        for t in (low, far): t.data.transform(grasp(*at)); t.hide_render = True
        far.data.attributes.new('team', 'FLOAT', 'FACE').data.foreach_set('value', [1.0] * len(far.data.polygons))
        p.simple(things, 999, 'wood', 'hand' + side, alone=True, reach=0.006, shape=[low], away=far)
        p.simple(metals, 250, 'bronze' if not look else 'iron', 'hand' + side, alone=True, reach=0.006)
    return things, metals


def sword(p, look=None, blade=0.60, wide=0.050, sheath=True):
    """After the Spanish sword of the legions: two edges, a waist, a long point; grip of bone, pommel like three balls, a guard faced with bronze"""
    steel = look or M.metal('steel', (0.36, 0.36, 0.37), 0.28, dents=0.0008, patina=(0.155, 0.070, 0.034), corroded=0.1, polish=0.14)
    brass, bone, wood = bronze(), M.plain('bone', (0.62, 0.53, 0.38), 0.45), M.wood('sword wood', (0.20, 0.11, 0.055))
    b = bmesh.new()
    rows = []
    for j in range(15):
        t = j / 14
        half = wide / 2 * (1 - 0.10 * math.sin(math.pi * min(1, t / 0.72)) if t < 0.72 else (1 - (t - 0.72) / 0.28) ** 0.85)
        half = max(half, 0.0006)
        rows.append([b.verts.new((half * x, y * 0.0042 * (1 - 0.5 * t), 0.075 + blade * t)) for x, y in ((-1, 0), (-0.55, 1), (0, 1.35), (0.55, 1), (1, 0), (0.55, -1), (0, -1.35), (-0.55, -1))])
    for r, q in zip(rows, rows[1:]):
        for i in range(8): b.faces.new((r[i], r[(i + 1) % 8], q[(i + 1) % 8], q[i]))
    b.faces.new(rows[0][::-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    edge = craft.from_bmesh(b, 'blade', steel)
    edge.data.polygons.foreach_set('use_smooth', [False] * len(edge.data.polygons))
    guard = craft.lathe([(0.0, 0.048), (0.030, 0.050), (0.036, 0.058), (0.034, 0.074), (0.0, 0.078)], 'guard', wood, 28)
    for v in guard.data.vertices: v.co.y *= 0.55
    plate = craft.lathe([(0.0, 0.0775), (0.0355, 0.0765), (0.0370, 0.0740), (0.0350, 0.0715)], 'guard plate', brass, 28)
    for v in plate.data.vertices: v.co.y *= 0.56
    grip = craft.lathe([(0.0125, -0.050), (0.0150, -0.040), (0.0120, -0.028), (0.0150, -0.014), (0.0122, 0.0), (0.0150, 0.014), (0.0122, 0.028), (0.0145, 0.040), (0.0130, 0.050)], 'hilt', bone, 20)
    knobs = []
    for x, r, z in ((0.0, 0.020, -0.068), (-0.021, 0.013, -0.062), (0.021, 0.013, -0.062)):
        k = bmesh.new()
        bmesh.ops.create_uvsphere(k, u_segments=18, v_segments=12, radius=r)
        knobs.append(craft.move(craft.from_bmesh(k, 'pommel', wood), at=(x, 0, z)))
    hilt = [guard, grip, *knobs]
    placed([edge, plate, *hilt], *held(p.rig, 'R'))
    p.put('weapon', edge, plate, *hilt)
    p.simple([edge], 90, 'steel', 'handR', alone=True, reach=0.005)
    p.simple([plate, *hilt], 260, 'horn', 'handR', alone=True, reach=0.005)
    if not sheath: return
    hide = M.hide('scabbard', (0.16, 0.06, 0.035), rough=0.55)
    case = craft.lathe([(0.0, -blade), (0.010, -blade + 0.004), (0.026, -blade * 0.80), (0.0300, -blade * 0.5), (0.0325, 0.0), (0.0, 0.002)], 'scabbard', hide, 24)
    metal = []
    for z, r in ((-0.006, 0.0345), (-0.11, 0.0340), (-0.21, 0.0335), (-blade * 0.82, 0.0275)):
        ring = [Vector((r * math.cos(a), r * math.sin(a), z)) for a in [2 * math.pi * i / 24 for i in range(24)]]
        metal.append(craft.strap(ring, [Vector((q.x, q.y, 0)).normalized() for q in ring], 0.018, 0.004, 'scabbard band', brass, closed=True))
    metal.append(craft.lathe([(0.0, -blade - 0.028), (0.010, -blade - 0.022), (0.013, -blade - 0.008), (0.010, -blade + 0.008)], 'chape', brass, 16))
    for s in (-1, 1): metal.append(craft.rope([(s * 0.031, 0, -0.01), (s * 0.030, 0, -blade * 0.5), (s * 0.025, 0, -blade * 0.82), (s * 0.006, 0, -blade)], 0.004, 'scabbard edge', brass))
    for t in (case, *metal):
        for v in t.data.vertices: v.co.y *= 0.36
    hit = p.over().ray_cast(Vector((-1, p.waist.y - 0.02, p.waist.z - 0.05)), Vector((1, 0, 0)))[0]
    m = Matrix.Translation(Vector((hit.x - 0.018, p.waist.y - 0.015, p.waist.z + 0.005))) @ Matrix.Rotation(math.radians(14), 4, 'X') @ Matrix.Rotation(math.radians(7), 4, 'Y') @ Matrix.Rotation(math.radians(90), 4, 'Z')
    for t in (case, *metal): t.data.transform(m)
    p.put('belt', case, *metal)
    p.simple([case], 80, 'leather', 'hips', reach=0.008)
    p.simple(metal, 200, 'bronze', 'hips', reach=0.006, far=False)

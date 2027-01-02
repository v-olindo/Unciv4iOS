"""
Scout, generic and for the peoples of Europe: pathfinders of the Bronze Age in green and brown, with little to carry: a light spear, a satchel, a rope, what the day's hunt gave.
One in a hooded cape, one in a deer's spotted skin, one with a cap of fur. References: docs/ios-port/Unit-models.md.
"""
import math
import os
import random
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import armour
import craft
import human
import maps
import materials as M
from wardrobe import Somebody, cut, held, part_of, smoothly

def _man(build, seed, scowl, **more):
    body, details = human.somebody(build, {'caucasian': 1.0}, seed, scowl)
    return dict(body=body, details=details, **more)

MEN = (
    _man('lean', 71, 0.3, skin='young_caucasian_male', tint=(0.84, 0.68, 0.57), hair=(0.14, 0.075, 0.035), iris=(0.07, 0.10, 0.06), grips={'L': (24, 30, 18)}),
    _man('youth', 72, 0.2, skin='young_caucasian_male2', tint=(0.80, 0.63, 0.51), hair=(0.24, 0.13, 0.055), iris=(0.10, 0.12, 0.13), grips={'L': (24, 30, 18)}),
    _man('veteran', 73, 0.5, skin='middleage_caucasian_male', tint=(0.78, 0.61, 0.49), hair=(0.20, 0.17, 0.14), iris=(0.10, 0.09, 0.06), grips={'L': (24, 30, 18)}),
)
COUNT, MODEL = 3, 'Scout'
ALSO = ['Scout-NorthEurope', 'Scout-Mediterranean', 'Scout-EastEurope']
SLOTS = [(-0.32, 0, 0.46), (0.32, 0, -0.46)]  # by together.py
LARGER = {}


def spots(name, color=(0.34, 0.175, 0.075)):
    """The summer coat of a fallow deer: reddish brown with white spots in rows"""
    m = M.hide(name, color)
    if m.node_tree.nodes.get('spots'): return m
    tree = m.node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    place = M._place(tree, (1, 1, 1))
    cells = M._node(tree, 'ShaderNodeTexVoronoi', Scale=17.0, Randomness=0.6)
    cells.name = 'spots'
    tree.links.new(place, cells.inputs['Vector'])
    dots = M._ramp(tree, cells.outputs[0], (0.22, (1, 1, 1)), (0.30, (0, 0, 0)))
    before = shader.inputs['Base Color'].links[0].from_socket
    tree.links.new(M._blend(tree, before, (0.74, 0.66, 0.52), dots), shader.inputs['Base Color'])
    return m


def hood(p, look, team=0.5):
    """Pulled over the head, open before the face, its edge turned back; what hangs below it covers the shoulders"""
    head, eye, chin = p.head, p.at('eye.L'), p.at('jaw')
    top = p.top
    middle = head + Vector((0, 0.010, (top - head.z) * 0.50))
    b = bmesh.new()
    count, low, high = 56, 9, 15
    verts = []
    def reach(way, least):
        hit = p.tree.ray_cast(middle + way * 0.45, -way, 0.45)[0]
        return max(least, (hit - middle).length if hit else 0.0)
    for j in range(low + high):
        phi = math.radians(90 * (j - low) / (high - 1)) if j >= low else None
        up = 0.0 if phi is None else math.sin(phi)
        # Open before the face, closed over the brow
        gap = math.radians(40) * (1 - smoothly(0.45, 0.86, up)) if phi is not None else math.radians(40 - 8 * (1 - j / low))
        row = []
        for i in range(count + 1):
            a = gap + (2 * math.pi - 2 * gap) * i / count
            out = Vector((math.sin(a), -math.cos(a), 0))
            behind = max(0.0, -math.cos(a)) ** 3
            if phi is None:  # down to the shoulders
                z = p.neck.z - 0.010 + (middle.z - p.neck.z + 0.010) * j / low
                c = Vector((0, middle.y, z))
                hit = p.tree.ray_cast(c + out * 0.45, -out, 0.45)[0]
                r = max((hit - c).length if hit else 0.0, 0.088 + 0.016 * j / low) + 0.016 + 0.010 * behind
                spot = c + out * r
            else:
                way = (out * math.cos(phi) + Vector((0, 0, 1)) * math.sin(phi)).normalized()
                spot = middle + way * (reach(way, 0.100) + 0.018 + 0.034 * behind * math.sin(2 * phi) * (phi < math.pi / 2))
                if gap < math.radians(39) and math.cos(a) > 0: spot += Vector((0, -0.012 * math.cos(a) * math.cos(phi), 0.0))  # a little eave
            row.append(b.verts.new(spot))
        verts.append(row)
    for j in range(len(verts) - 1):
        for i in range(count): b.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
        if j >= low and max((verts[q][0].co - verts[q][-1].co).length for q in (j, j + 1)) < 0.03: b.faces.new((verts[j][count], verts[j][0], verts[j + 1][0], verts[j + 1][count]))
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.0015)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    thing = craft.from_bmesh(b, 'hood', look)
    if sum(f.normal.dot(f.center - middle) for f in thing.data.polygons) < 0: thing.data.flip_normals()
    craft.modify(thing, 'SMOOTH', factor=0.5, iterations=6)
    craft.modify(thing, 'SUBSURF', levels=1)
    craft.settle(thing)
    p.keep_out(thing, [p.body], gap=0.010, rounds=2, far=0.05)
    craft.lumps(thing, 0.012, 0.06, p.seed)
    sheet = p.sheet(thing, 0.005)
    edge = [v.co.copy() for v in _edge(thing, lambda c: c.y < middle.y + 0.02 and c.z > p.neck.z + 0.020)]
    craft.modify(thing, 'SOLIDIFY', thickness=0.006, offset=1)
    craft.settle(thing)
    edge.sort(key=lambda c: math.atan2(c.x, c.z - middle.z))
    hem = craft.rope(edge[::3], 0.0095, 'hood hem', look)
    things = [thing, hem]
    p.put('hood', *things)
    p.hats += [thing]
    def on(q, w):
        k = smoothly(p.neck.z + 0.03, p.head.z + 0.03, q.z)
        if k >= 1: return {'head': 1.0}
        under = p.calm(q, w)  # its cape lies on the shoulders
        whole = sum(under.values()) or 1
        out = {b: x / whole * (1 - k) for b, x in under.items()}
        out['head'] = out.get('head', 0) + k
        return out
    p.simple([thing], 620, 'wool', on, team=team, shape=[sheet], margin=0.085)
    p.simple([hem], 130, 'wool', on, team=team, reach=0.008, far=False)


def _edge(thing, where):
    b = bmesh.new()
    b.from_mesh(thing.data)
    numbers = sorted({v.index for e in b.edges if e.is_boundary for v in e.verts})
    b.free()
    return [thing.data.vertices[i] for i in numbers if where(thing.data.vertices[i].co)]


def fur_cap(p, color):
    """Round, of fox or marten, its tail left on"""
    look, h = M.strands('cap fur', color, 1.5), armour.Head(p)
    cap = armour.bowl(h, [(1.02, 0.02), (1.06, 0.10), (1.07, 0.25), (1.04, 0.45), (0.94, 0.68), (0.72, 0.90), (0.40, 1.04), (0.0, 1.08)], 'cap', M.hide('cap hide', color))
    strands, low = p.grow('cap', cap, 3600, 60, 0.034, 'cap fur', look, flow=lambda q, n: (q - (q - h.middle).length * Vector((0, 0, 1)) - h.middle).normalized() + Vector((0, 0.15, -0.5)), lift=0.7, seed=p.seed + 3, steps=3, clump=0.5, thick=0.0034)
    p.put('cap', cap)
    p.hats += [cap]
    p.fur([cap], strands, low, look, 620, h.middle + Vector((0, 0, 0.1)), 'head')
    path = [h.middle + Vector(q) for q in ((0.02, h.deep + 0.005, 0.01), (0.03, h.deep + 0.035, -0.04), (0.035, h.deep + 0.035, -0.12), (0.035, h.deep + 0.030, -0.20))]
    tail = craft.rope(path, [0.014, 0.020, 0.018, 0.005], 'tail', M.hide('cap hide', color))
    strands, low = p.grow('cap', tail, 900, 22, 0.030, 'tail fur', look, flow=(0, 0.05, -1), lift=0.5, seed=p.seed + 4, steps=3, clump=0.5, thick=0.0034)
    p.put('cap', tail)
    p.fur([tail], strands, low, look, 260, h.middle, lambda q, w: {'hair': 1.0} if q.z < h.middle.z - 0.03 else {'head': 1.0})
    p.covers.append(({'head'}, h.brow + 0.055))
    return h


def deer_skin(p, k):
    """A whole skin around the shoulders, its forelegs knotted on the chest"""
    look = spots('deer')
    p.mantle(look, reach=0.25, open_at=0, team=1.0, made_of='leather', triangles=820, fold=0.025, name='deer skin', thick=0.006, stiff=12)
    lie = p.over()
    for s in (-1, 1):  # the legs of it
        spots_ = []
        for i, (x, z) in enumerate(((0.075, -0.045), (0.030, -0.075), (-0.012, -0.095), (-0.035, -0.150), (-0.040, -0.215))):
            hit = lie.ray_cast(Vector((s * x, -1, p.neck.z + z)), Vector((0, 1, 0)))[0]
            spots_.append(Vector((s * x, (hit.y if hit else p.neck.y - 0.1) - 0.014 - 0.006 * (s > 0), p.neck.z + z)))
        leg = craft.rope(spots_, [0.022, 0.017, 0.012, 0.010, 0.006], 'deer leg', look, sides=3)
        p.put('mantle', leg)
        p.worn.append(leg)
        p.simple([leg], 80, 'leather', 'torso', reach=0.008)


def satchel(p, look, strap, side=1):
    """Of hide, with a flap, on the hip"""
    points = p.strap(strap, 'L' if side < 0 else 'R', wide=0.024, on='torso')
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    bmesh.ops.subdivide_edges(b, edges=b.edges, cuts=6, use_grid_fill=True)
    for v in b.verts:
        x, y, z = v.co
        v.co = Vector((x * 0.070 * (1 + 0.45 * (0.25 - y * y) * 4 * 0.5), y * 0.215 * (1 - 0.10 * (z + 0.5)), z * 0.190))
    bag = craft.from_bmesh(b, 'satchel', look)
    craft.modify(bag, 'SUBSURF', levels=2)
    craft.settle(bag)
    craft.lumps(bag, 0.014, 0.07, p.seed + 1)
    b = bmesh.new()
    rows = []
    for j in range(9):
        t = j / 8
        a = math.radians(-90 + 150 * min(1, t / 0.45)) if t < 0.45 else None
        x, z = (0.040 * math.sin(a), 0.085 + 0.018 * math.cos(a)) if a is not None else (0.046 + 0.004 * math.sin(t * 9), 0.080 - (t - 0.45) * 0.230)
        rows.append([b.verts.new((x, y * 0.215 * (1 - 0.25 * max(0, t - 0.7) * abs(y) * 2), z - (0.02 * (1 - (2 * y) ** 2) if t == 1 else 0))) for y in (-0.5, -0.3, -0.1, 0.1, 0.3, 0.5)])
    for r, q in zip(rows, rows[1:]):
        for i in range(5): b.faces.new((r[i], r[i + 1], q[i + 1], q[i]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    flap = craft.from_bmesh(b, 'flap', strap)
    craft.modify(flap, 'SUBSURF', levels=1)
    craft.modify(flap, 'SOLIDIFY', thickness=0.005, offset=1)
    craft.settle(flap)
    toggle = craft.rope([(0.056, -0.018, -0.030), (0.058, 0.018, -0.030)], 0.006, 'toggle', M.plain('bone', (0.62, 0.53, 0.38), 0.45))
    hit = p.over().ray_cast(Vector((side * 1, p.waist.y + 0.02, p.waist.z - 0.10)), Vector((-side, 0, 0)))[0]
    m = Matrix.Translation(Vector((hit.x + side * 0.045, p.waist.y + 0.02, p.waist.z - 0.085))) @ Matrix.Rotation(0 if side > 0 else math.pi, 4, 'Z') @ Matrix.Rotation(math.radians(-6), 4, 'Y')
    for t in (bag, flap, toggle): t.data.transform(m)
    p.put('satchel', bag, flap, toggle)
    p.simple([bag, flap, toggle], 330, 'leather', 'hips', reach=0.012)


def hare(p, x=-0.085):
    """Hung from the back of the belt by its hind legs, out of the way of arm and spear; it swings with the skirt it lies on"""
    look, hide = M.strands('hare', (0.30, 0.22, 0.145), 1.5), M.hide('hare hide', (0.30, 0.215, 0.135))
    hit = p.over().ray_cast(Vector((x, 1, p.waist.z - 0.10)), Vector((0, -1, 0)))[0]
    o = Vector((x, hit.y + 0.045, p.waist.z - 0.02))
    at = lambda *places: [o + Vector(q) * 0.98 for q in places]
    parts = [craft.rope(at((0, 0, -0.085), (0, 0.004, -0.125), (0, 0.008, -0.200), (0, 0.004, -0.265), (0, -0.004, -0.300)), [0.022, 0.050, 0.046, 0.044, 0.024], 'hare', hide, sides=4),
             craft.rope(at((0, -0.004, -0.300), (0.004, 0.004, -0.325), (0.012, 0.016, -0.350), (0.018, 0.026, -0.385)), [0.022, 0.034, 0.030, 0.011], 'hare', hide, sides=4)]  # the head hangs aside
    for dx in (-0.020, 0.020):
        parts.append(craft.rope(at((dx * 0.7, 0, 0.0), (dx * 1.2, 0.006, -0.05), (dx * 1.7, 0.004, -0.10), (dx, 0, -0.14)), [0.009, 0.010, 0.021, 0.024], 'hare', hide))  # hind legs, tied
        parts.append(craft.rope(at((dx, 0.010, -0.255), (dx * 2.0, 0.030, -0.315), (dx * 2.1, 0.022, -0.385)), [0.018, 0.011, 0.007], 'hare', hide))
        parts.append(craft.rope(at((0.012 + dx * 0.5, 0.004, -0.350), (0.014 + dx * 1.2, -0.004, -0.400), (0.016 + dx * 1.6, 0.002, -0.455)), [0.009, 0.015, 0.004], 'hare', hide, flat=1))  # ears
    body = craft.join(parts, 'hare')
    p.against([body], (0, -1, 0))
    strands, low = p.grow('hare', body, 3600, 4, 0.016, 'hare fur', look, flow=(0, 0, -1), lift=0.35, seed=p.seed + 6, steps=3, clump=0.4, thick=0.0024)
    bpy.data.objects.remove(low)
    p.put('hare', body)
    p.simple([body, strands], 420, 'fur', lambda q, w: {'hips': 0.35, 'skirtB': 0.65}, shape=[body], reach=0.020)


def fur(self, things, strands, low, look, triangles, center, on=None, voxel=0.009, smooth=14, **how):
    self.piece(lambda: maps.tufts([*things, strands], low, 'low ' + strands.name, triangles, center, voxel, smooth), [*things, strands], 'fur', on, hair=look, **how)


Somebody.fur = fur


def coil(p, look, side=1):
    """Rope, coiled and hung from the belt"""
    hit = p.over().ray_cast(Vector((side * 1, p.waist.y + 0.07, p.waist.z - 0.12)), Vector((-side, 0, 0)))[0]
    o = Vector((hit.x + side * 0.040, p.waist.y + 0.07, p.waist.z - 0.115))
    things = []
    for i in range(5):
        r = 0.078 + 0.006 * math.sin(i * 2.1)
        ring = [o + Vector((side * (0.008 * (i % 3) - 0.004) + 0.004 * math.sin(a * 2 + i), r * math.cos(a) * 0.86, r * math.sin(a) * 1.18)) for a in [2 * math.pi * j / 22 for j in range(22)]]
        things.append(craft.rope(ring, 0.0062, 'rope', look, closed=True))
    p.against(things, (-side, 0, 0))
    p.put('rope', *things)
    p.simple(things, 190, 'linen', 'hips', reach=0.010, far=False)


def build(k=0):
    global _p
    p = _p = Somebody(MEN[k], k)
    wool = lambda name, color: M.woven(name, color, threads=700, deep=0.88)
    dye = M.woven('dyed wool', (0.80, 0.80, 0.80), threads=700, deep=0.88)
    leather = M.hide(f'leather {k}', ((0.15, 0.075, 0.035), (0.10, 0.055, 0.030), (0.20, 0.105, 0.05))[k], rough=0.6)
    hide, cord = M.hide(f'shoe {k}', (0.23, 0.115, 0.050)), M.plain('sinew', (0.42, 0.32, 0.20), 0.8)
    green = (wool('green wool', (0.155, 0.175, 0.070)), wool('moss wool', (0.225, 0.215, 0.095)), wool('brown green wool', (0.19, 0.165, 0.085)))[k]
    p.shirt(green, sleeve=(1.50, 0.50, 1.70)[k], slack=0.05)
    p.skirt(green, long=(0.34, 0.31, 0.37)[k], flare=0.42, folds=(9, 11, 8)[k])
    p.belt(leather)
    p.legwraps((wool('grey wool', (0.30, 0.26, 0.21)), wool('ochre wool', (0.42, 0.29, 0.13)), wool('brown wool', (0.26, 0.17, 0.095)))[k], top=(0.07, 0.10, 0.06)[k], cord=leather)
    p.shoes(hide, high=0.030, cord=cord)
    if k == 0:
        p.mantle(dye, reach=0.20, team=0.5, trim=(0.10, dye), trim_team=0.0, fold=0.030)
        hood(p, dye)
        p.hair(long=0.05, lift=0.15, count=900, few=26, triangles=300)
        hare(p)
    elif k == 1:
        deer_skin(p, k)
        p.scarf(dye, team=0.5)
        p.hair(long=0.07, lift=0.30, curl=0.35)
        p.band(leather, wide=0.018, team=1.0, off=0.014, made_of='leather')
        coil(p, M.plain('hemp', (0.46, 0.36, 0.22), 0.85), -1)
    else:
        p.mantle(dye, reach=0.15, open_at=24, team=0.5, clasp=armour.bronze())
        fur_cap(p, (0.34, 0.16, 0.055))
        p.hair(long=0.05, lift=0.15, count=900, few=26, triangles=360)
        p.beard(0.055)
        hare(p)
    p.brows()
    satchel(p, hide, leather, 1)
    p.cuff(leather, 'R', far=0.075)
    armour.spear(p, long=(2.05, 1.95, 2.10)[k], head=0.20, butt=False, thick=0.92)
    p.finish()
    return p.body, p.rig, p.parts


def pieces(body, rig, parts, k): return _p.pieces(3600)


def actions(rig):
    import spearmen
    return spearmen.actions(rig, shield=False)

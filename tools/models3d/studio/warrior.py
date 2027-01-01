"""
Warrior, generic: first fighters of the Ancient era. Tanned hide and fur, a wooden club set with a stone or a hafted stone axe, a round shield of hide over wicker.
Three men who differ in build, face, hair and kit. Built from scratch in Blender: blender/bin/python tools/models3d/studio/warrior.py
"""
import math
import os
import random
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import human
import materials as M

U = 'macrodetails/universal-male-young-'
MEN = (
    dict(body=dict(muscle=1.0, weight=0.50, tall=0.52, ideal=0.8), skin='young_caucasian_male', tint=(0.86, 0.72, 0.62), hair=(0.105, 0.055, 0.028), iris=(0.13, 0.07, 0.03),
         face={'chin/chin-width-incr': .5, 'nose/nose-hump-incr': .6}, scowl=0.8, beard=0.075, weapon='club'),
    dict(body=dict(muscle=0.95, weight=0.60, tall=0.46, ideal=0.5, people={'caucasian': .6, 'asian': .4}), skin='middleage_caucasian_male', tint=(0.80, 0.64, 0.52), hair=(0.21, 0.095, 0.036), iris=(0.10, 0.12, 0.07),
         face={'nose/nose-width1-incr': .6, 'head/head-square': .5}, scowl=0.4, beard=0.13, weapon='axe'),
    dict(body=dict(muscle=0.95, weight=0.35, tall=0.58, ideal=0.7, people={'caucasian': .6, 'african': .4}), skin='young_caucasian_male', tint=(0.70, 0.54, 0.43), hair=(0.045, 0.034, 0.026), iris=(0.07, 0.04, 0.02),
         face={'cheek/l-cheek-bones-incr': .6, 'cheek/r-cheek-bones-incr': .6}, scowl=1.0, beard=0.03, weapon='club'),
)


def person(k):
    who = MEN[k]
    known = human.names()
    details = {U + 'maxmuscle-averageweight': .30, U + 'averagemuscle-averageweight': -.30, **{n: v for n, v in who['face'].items() if n in known}}
    for side in ('left', 'right'): details[f'expression/units/caucasian/eyebrows-{side}-down'] = who['scowl']
    body, rig = human.build('man', who['body'], details)
    human.neutral(rig, head=1.10, hands=1.14)
    for side in 'RL': human.grip(rig, side)
    human.freeze(body, rig)
    body.data.materials.clear()
    body.data.materials.append(M.skin(f'skin {k}', who['skin'], who['tint']))
    return body, rig, human.eyes(rig, who['iris'])


LOCKS = {}


def grow(put, kind, thing, count, few, length, name, material, steps=5, thick=0.003, clump=0.0, **how):
    """Strands for the tall mesh, and a few broad locks that grow the same way for the low one"""
    put(kind, craft.coat(thing, count, length, name, material, steps=steps, thick=thick, clump=clump, **how))
    how['seed'] = how.get('seed', 0) + 7
    low = craft.coat(thing, few, (lambda p: length(p) * 1.12) if callable(length) else length * 1.12, 'locks', None, steps=3, thick=0.0125, flat=0.55, **how)
    low.hide_render = True
    LOCKS.setdefault(name, []).append(low)


def kilt(body, tree, waist, k):
    """Hide, hung from the belt by Blender's cloth simulation; the edge is as it was cut from the animal"""
    rnd = random.Random(k + 5)
    b = bmesh.new()
    count, rows, long = 72, 20, 0.40
    ring, _ = craft.around(tree, (0, waist.y, waist.z), (0, 0, 1), count=count, off=0.012)
    grid = []
    for r in range(rows + 1):
        t = r / rows
        line = []
        for i, p in enumerate(ring):
            out = Vector((p.x, p.y - waist.y, 0))
            a = 2 * math.pi * i / count
            ragged = 1 + 0.07 * math.sin(a * 3 + k) + 0.05 * math.sin(a * 7 + 2 * k)
            wide = 1 + 0.52 * t + 0.07 * t * math.sin(a * 9 + k)
            line.append(b.verts.new((out.x * wide, waist.y + out.y * wide * (1 + 0.10 * t), p.z - long * t * ragged)))
        grid.append(line)
    for r in range(rows):
        for i in range(count): b.faces.new((grid[r][i], grid[r][(i + 1) % count], grid[r + 1][(i + 1) % count], grid[r + 1][i]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    cloth = craft.from_bmesh(b, 'kilt', M.hide('hide kilt %d' % k, ((0.30, 0.17, 0.085), (0.22, 0.13, 0.075), (0.36, 0.22, 0.12))[k]))
    held = cloth.vertex_groups.new(name='held')
    held.add(range(count * 2), 1.0, 'REPLACE')
    craft.drape(cloth, body, frames=40, pin='held', stiff=14, gap=0.008)
    craft.modify(cloth, 'SUBSURF', levels=1)
    craft.modify(cloth, 'SOLIDIFY', thickness=0.007, offset=1)
    craft.settle(cloth)
    return craft.lumps(cloth, 0.008, 0.06, k)


def build(k=0):
    LOCKS.clear()
    who = MEN[k]
    body, rig, balls = person(k)
    tree = craft.tree_of(body)
    hair_look = M.strands(f'hair {k}', who['hair'], 1.3)
    fur_color = ((0.30, 0.225, 0.16), (0.20, 0.115, 0.06), (0.40, 0.30, 0.20))[k]
    fur_look = M.strands(f'fur {k}', fur_color, 1.5)
    leather = M.hide(f'leather {k}', (0.15, 0.075, 0.035), rough=0.6)
    cord = M.plain('sinew', (0.42, 0.32, 0.20), 0.8)
    parts = {'body': [body], 'eyes': balls}
    def put(kind, *things): parts.setdefault(kind, []).extend(things)

    waist = (human.at(rig, 'spine05') + human.at(rig, 'spine04')) / 2
    # Cloth must not catch on the hands that hang beside it
    names = {g.index for g in body.vertex_groups if g.name.startswith(('wrist', 'finger', 'lowerarm', 'upperarm', 'metacarpal'))}
    arms = {v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in names) > 0.5}
    lower = bmesh.new()
    lower.from_mesh(body.data)
    bmesh.ops.delete(lower, geom=[v for v in lower.verts if v.index in arms], context='VERTS')
    trunk = craft.from_bmesh(lower, 'trunk')
    trunk_tree = craft.tree_of(trunk)
    skirt = kilt(trunk, trunk_tree, waist, k)
    bpy.data.objects.remove(trunk)
    put('kilt', skirt)
    worn = craft.tree_of(skirt)
    def edge(p): return p.z < waist.z - 0.33
    grow(put, 'fur', skirt, 1500, 90, 0.060, 'fringe', fur_look, flow=(0, 0, -1), lift=0.45, seed=k, where=edge, steps=3, clump=0.7, thick=0.0034)

    # Belt: a broad strap, knotted in front, one end hanging
    points, normals = craft.around(worn, waist - Vector((0, 0, 0.018)), (0, 0, 1), count=64, off=0.006)
    put('belt', craft.strap(points, normals, 0.055, 0.008, 'belt', leather, closed=True))
    front = min(points, key=lambda p: p.y)
    for s in (-1, 1):
        put('belt', craft.rope([front + Vector((0, -0.012, 0)), front + Vector((s * 0.022, -0.030, 0.014)), front + Vector((s * 0.040, -0.014, -0.006)), front + Vector((s * 0.028, -0.020, -0.07)), front + Vector((s * 0.034, -0.026, -0.17))],
                               [0.008, 0.008, 0.008, 0.007, 0.006], 'knot', leather, flat=1))

    # A woven sash in the nation's colour: once around under the belt, and a broad end hanging in front, held off the hide by what is beneath it
    cloth = M.woven('homespun')
    lie = craft.tree_of(skirt)
    points, normals = craft.around(lie, waist - Vector((0, 0, 0.066)), (0, 0, 1), count=64, off=0.006)
    put('sash', craft.strap(points, normals, 0.050, 0.006, 'sash', cloth, closed=True))
    wide, long = (0.135, 0.150, 0.120)[k], (0.34, 0.30, 0.36)[k]
    b = bmesh.new()
    rows, columns, grid = 16, 8, []
    for i in range(rows + 1):
        t = i / rows
        line = []
        for j in range(columns + 1):
            x = (j / columns - 0.5) * wide * (1 + 0.12 * t) + (0.018, -0.014, 0.010)[k]
            z = waist.z - 0.060 - long * t
            hit = lie.ray_cast(Vector((x, -1, max(z, waist.z - 0.36))), Vector((0, 1, 0)))[0]
            line.append(b.verts.new((x, (hit.y if hit else front.y) - 0.010 - 0.006 * math.sin(j * 1.9 + k) * t, z)))
        grid.append(line)
    for i in range(rows):
        for j in range(columns): b.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    panel = craft.from_bmesh(b, 'sash', cloth)
    craft.modify(panel, 'SUBSURF', levels=1)
    craft.modify(panel, 'SOLIDIFY', thickness=0.005, offset=0)
    put('sash', craft.settle(panel))
    for j in range(13):  # its warp ends are left long
        p = Vector((((j + 0.5) / 13 - 0.5) * wide * 1.12 + (0.018, -0.014, 0.010)[k], 0, waist.z - 0.060 - long))
        hit = lie.ray_cast(Vector((p.x, -1, waist.z - 0.36)), Vector((0, 1, 0)))[0]
        p.y = (hit.y if hit else front.y) - 0.012
        put('sash', craft.rope([p + Vector((0, 0, 0.01)), p + Vector((0.002, -0.003, -0.02)), p + Vector((rnd_(j), 0, -0.045))], [0.004, 0.004, 0.002], 'tassel', cloth))

    # A wolf's skin over the left shoulder, held by a strap across the chest
    neck, shoulder = human.at(rig, 'neck01'), human.at(rig, 'upperarm01.L')
    def pelt(p):
        across = (p.x + 0.045) * 0.80 + (p.z - neck.z + 0.02) * 0.62  # above a line from the neck down to the left flank
        arm = p.x > shoulder.x + 0.035 and p.z < shoulder.z - 0.10
        return across > 0.0 and p.z < neck.z + 0.035 and p.z > neck.z - (0.40 if p.y > 0 else 0.24) and not arm
    if k != 2:
        skin = craft.skin_of(body, pelt, 'pelt', M.hide(f'pelt {k}', fur_color), 0.016)
        craft.modify(skin, 'SMOOTH', factor=0.7, iterations=8)
        craft.modify(skin, 'SOLIDIFY', thickness=0.010, offset=1)
        craft.settle(skin)
        put('pelt', skin)
        grow(put, 'fur', skin, 5200, 120, lambda p: 0.060 + 0.02 * math.sin(p.x * 40), 'pelt fur', fur_look,
                              flow=lambda p, n: (0.25 * (1 if p.x > 0 else -1), 0.05, -1), lift=0.50, seed=k + 20, steps=4, hits=tree, clump=0.78, curl=0.20, thick=0.0036)

    # Shins wrapped in fur and bound crosswise
    for side in 'LR':
        a, c = human.at(rig, 'lowerleg01.' + side), human.at(rig, 'foot.' + side)
        def shin(p, a=a, c=c): return c.z + 0.015 < p.z < a.z - 0.10 and abs(p.x - a.x) < 0.12
        wrap = craft.skin_of(body, shin, 'wrap', M.hide(f'pelt {k}', fur_color), 0.007)
        craft.modify(wrap, 'SOLIDIFY', thickness=0.006, offset=1)
        craft.settle(wrap)
        put('wraps', wrap)
        grow(put, 'fur', wrap, 1500, 34, 0.040, 'shin fur', fur_look, flow=(0, 0, -1), lift=0.45, seed=k + 40, steps=3, clump=0.7, thick=0.0033)
        over = craft.tree_of(wrap)
        for turns, start in ((3.0, 0.0), (-3.0, 0.6)):
            points, normals = craft.around(over, (a + c) / 2 - Vector((0, 0, 0.13)), (0, 0, 1), turns, 0.24, 70, 0.020, 0.16, start)
            put('belt', craft.rope(points, 0.0062, 'binding', leather))
        # Hide shoe
        def foot(p, c=c): return p.z < c.z + 0.02 and abs(p.x - c.x) < 0.11
        shoe = craft.skin_of(body, foot, 'shoe', M.hide(f'shoe {k}', (0.20, 0.11, 0.055)), 0.006)
        craft.modify(shoe, 'SMOOTH', factor=0.8, iterations=22)  # no toes
        craft.modify(shoe, 'DISPLACE', strength=0.011, mid_level=0.0)
        craft.modify(shoe, 'SOLIDIFY', thickness=0.005, offset=1)
        put('wraps', craft.settle(shoe))

    # Wristband on the right, strips around the left forearm
    for side, count in (('R', 7), ('L', 4)):
        a, c = human.at(rig, 'lowerarm01.' + side), human.at(rig, 'wrist.' + side)
        d = (c - a).normalized()
        def band(p, a=a, d=d, l=(c - a).length): return l - 0.115 < (p - a).dot(d) < l - 0.025 and ((p - a) - d * (p - a).dot(d)).length < 0.09
        cuff = craft.skin_of(body, band, 'cuff', leather, 0.004)
        craft.modify(cuff, 'SOLIDIFY', thickness=0.005, offset=1)
        put('belt', craft.settle(cuff))
        over = craft.tree_of(cuff)
        points, _ = craft.around(over, c - d * 0.105, d, count, 0.07, 60, 0.004, 0.12)
        if len(points) > 3: put('belt', craft.rope(points, 0.0030, 'binding', cord))

    # Claws and a tooth on a cord
    chest, _ = craft.around(tree, neck + Vector((0, 0.0, -0.045)), Vector((0, -0.50, 1)), count=48, off=0.008, reach=0.3)
    put('belt', craft.rope(chest, 0.0030, 'cord', leather, closed=True))
    low = sorted(chest, key=lambda p: p.y)[:9]
    bone = M.plain('bone', (0.62, 0.53, 0.38), 0.45)
    for i, p in enumerate(sorted(low, key=lambda p: p.x)):
        long = 0.040 if i != 4 else 0.055
        put('gear', craft.rope([p, p + Vector((0, -0.010, -long * .5)), p + Vector((0.003, -0.004, -long))], [0.0062, 0.0052, 0.0008], 'claw', bone))

    hair_and_beard(put, body, rig, tree, hair_look, who, k)
    if k != 1:  # a band of the same cloth keeps the hair out of the eyes
        brow = human.at(rig, 'eye.L').z + 0.050
        points, normals = craft.around(tree, (0, human.at(rig, 'head').y - 0.01, brow), Vector((0, 0.16, 1)), count=56, off=(0.021, 0, 0.016)[k], reach=0.4)
        put('band', craft.strap(points, normals, 0.030, 0.006, 'band', cloth, closed=True))
    weapon(put, rig, who, k, cord)
    shield(put, rig, k, leather)
    return body, rig, parts


def rnd_(j): return 0.006 * math.sin(j * 12.9898)


def hair_and_beard(put, body, rig, tree, look, who, k):
    head = human.at(rig, 'head')
    eye, jaw = human.at(rig, 'eye.L'), human.at(rig, 'jaw')
    top = max(v.co.z for v in body.data.vertices)
    size = top - head.z
    middle = head + Vector((0, 0, size * 0.55))
    def scalp(p):
        """Above the brow in front, down to the nape behind, around the ears"""
        if p.z < head.z - 0.02: return False
        back = (p.y - eye.y) / 0.19  # 0 at the eyes, 1 at the back of the head
        line = eye.z + 0.066 - max(0, back - 0.18) * 0.30
        if back > 0.42 and abs(p.x) > 0.060: line = min(line, eye.z + 0.02)
        return p.z > line and back > -0.02
    whorl = Vector((0, middle.y + 0.045, top))
    def comb(p, n):
        """Along the skull, away from the whorl at the back of the crown, and down where there is no skull any more"""
        away = p - whorl
        along = away - n * away.dot(n)
        return along.normalized() + Vector((0, 0.15, -1.1 if p.z < middle.z + 0.06 else -0.45))
    long = (0.15, 0.20, 0.055)[k]
    grow(put, 'hair', body, 3600 if k < 2 else 3000, 110 if k < 2 else 70, lambda p: long * (0.40 + 0.60 * min(1, max(0, (p.y - eye.y) / 0.13))), 'hair', look, flow=comb, lift=(0.22, 0.16, 0.34)[k], curl=(0.28, 0.20, 0.5)[k],
                           thick=0.0032, seed=k + 60, where=scalp, steps=7, hits=tree, clump=0.80)
    mouth = (human.at(rig, 'oris05') + human.at(rig, 'oris01')) / 2
    def chin(p):
        if p.y > eye.y + 0.075 or p.z < jaw.z - 0.13: return False
        side = abs(p.x)
        if p.z > mouth.z + 0.022 + max(0, side - 0.045) * 0.9: return False
        lips = side < 0.030 and abs(p.z - mouth.z) < 0.011
        return not lips and (p - head).length < 0.24 and p.z > mouth.z - 0.075 and not (side < 0.02 and p.z > mouth.z + 0.016)
    grow(put, 'hair', body, 2400, 46, lambda p: who['beard'] * (1.0 if p.z < mouth.z - 0.012 else 0.28) * (1 - min(0.7, abs(p.x) * 7)) + 0.014, 'beard', look,
                           flow=lambda p, n: (p.x * 2.0, -0.28, -1), lift=0.5, curl=0.3, thick=0.0028, seed=k + 80, where=chin, steps=6, hits=tree, clump=0.72)
    for s in (-1, 1):  # brows
        e = human.at(rig, 'eye.L' if s > 0 else 'eye.R')
        put('hair', craft.coat(body, 150, 0.010, 'brow', look, flow=(s * 1.0, 0, 0.15), lift=0.25, curl=0.15, thick=0.0009, seed=k + 90 + s, steps=3, hits=tree,
                               where=lambda p, e=e: 0.018 < p.z - e.z < 0.026 and abs(p.x - e.x) < 0.026 and p.y < e.y + 0.02))


def held(rig, side):
    """Where a shaft lies in the closed hand: the middle, the way out on the thumb's side, and away from the palm"""
    def p(b, tail=False): return human.at(rig, f'{b}.{side}', tail)
    out = (p('finger2-1') - p('finger5-1')).normalized()
    middle = (p('finger3-1') + p('finger3-3', True) + p('finger3-2') + p('finger3-3')) / 4
    middle = middle + out * 0.0
    back = (p('finger3-1') + p('finger3-2')) / 2 - middle
    return middle, out, (back - out * back.dot(out)).normalized()


def placed(things, middle, out, back):
    """From z up, front -y to where the hand holds it"""
    turn = Matrix((out.cross(back).normalized(), -back, out)).transposed()
    assert turn.determinant() > 0  # or everything would be inside out
    m = Matrix.Translation(middle) @ turn.to_4x4()
    for thing in things: thing.data.transform(m)
    return things


def weapon(put, rig, who, k, cord):
    middle, out, back = held(rig, 'R')
    made = []
    ash = M.wood(f'shaft {k}', ((0.26, 0.145, 0.065), (0.34, 0.20, 0.10), (0.16, 0.085, 0.045))[k])
    flint = M.stone('flint', (0.17, 0.165, 0.16))
    if who['weapon'] == 'club':
        # Grown, not turned: a root ball, slightly bent, knots, with a girdled stone set into the head
        shaft = craft.lathe([(0.0, -0.13), (0.020, -0.128), (0.024, -0.115), (0.0165, -0.09), (0.0155, 0.0), (0.019, 0.16), (0.026, 0.30), (0.040, 0.42), (0.056, 0.50), (0.060, 0.56), (0.050, 0.62), (0.026, 0.652), (0.0, 0.658)], 'club', ash, 32)
        craft.modify(shaft, 'SUBSURF', levels=2)
        craft.settle(shaft)
        for v in shaft.data.vertices: v.co.x += 0.030 * math.sin((v.co.z + 0.13) * 3.2) ; v.co.y += 0.010 * math.sin(v.co.z * 9)
        for v in shaft.data.vertices:
            if abs(v.co.z) < 0.06: v.co.x -= 0.0125
        craft.lumps(shaft, 0.016, 0.07, k)
        craft.lumps(shaft, 0.004, 0.015, k + 1)
        made.append(shaft)
        for a, z in ((0.3, 0.52), (2.2, 0.57), (4.1, 0.50), (5.4, 0.585), (1.3, 0.455), (3.3, 0.60)):
            b = bmesh.new()
            bmesh.ops.create_icosphere(b, subdivisions=2, radius=0.020)
            bmesh.ops.scale(b, vec=(1.9, 0.75, 0.85), verts=b.verts)
            chip = craft.from_bmesh(b, 'flint', flint)
            craft.lumps(chip, 0.012, 0.02, a)
            craft.modify(chip, 'DECIMATE', ratio=0.45)
            craft.settle(chip)
            chip.data.polygons.foreach_set('use_smooth', [False] * len(chip.data.polygons))
            x = 0.030 * math.sin((z + 0.13) * 3.2)
            made.append(craft.move(chip, at=(x + 0.058 * math.cos(a), 0.058 * math.sin(a), z), turn=(0, 0, math.degrees(a))))
    else:
        # Polished axe in a slotted haft, lashed with sinew
        shaft = craft.lathe([(0.0, -0.16), (0.021, -0.157), (0.022, -0.14), (0.0155, -0.11), (0.0150, 0.0), (0.0165, 0.25), (0.022, 0.40), (0.030, 0.47), (0.031, 0.53), (0.020, 0.57), (0.0, 0.575)], 'haft', ash, 28)
        craft.modify(shaft, 'SUBSURF', levels=2)
        craft.settle(shaft)
        craft.lumps(shaft, 0.008, 0.05, k)
        made.append(shaft)
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1)
        bmesh.ops.subdivide_edges(b, edges=b.edges, cuts=5, use_grid_fill=True)
        for v in b.verts:
            t = v.co.y + 0.5  # 0 at the edge, 1 at the butt; the edge looks to the front
            wide, thick = 0.105 - 0.055 * t, 0.045 * math.sin(math.pi * min(1, 0.06 + t * 0.62)) + 0.002
            v.co = Vector((v.co.x * thick, -0.155 + t * 0.235, 0.485 + v.co.z * wide + 0.018 * (1 - t) * (4 * v.co.z ** 2)))
        blade = craft.from_bmesh(b, 'axe', M.stone('greenstone', (0.10, 0.125, 0.105), 0.32))
        craft.modify(blade, 'SUBSURF', levels=2)
        craft.settle(blade)
        made.append(craft.lumps(blade, 0.004, 0.03, 3))
        over = craft.tree_of(shaft)
        for z, rise in ((0.425, 0.030), (0.525, 0.030)):
            points, _ = craft.around(over, (0, 0, z), (0, 0, 1), 6, rise, 90, 0.003, 0.15)
            made.append(craft.rope(points, 0.0032, 'lashing', cord))
        for s in (-1, 1): made.append(craft.rope([(s * 0.030, -0.028, 0.430), (s * 0.033, -0.002, 0.485), (s * 0.030, 0.026, 0.545)], 0.0038, 'lashing', cord)); made.append(craft.rope([(s * 0.030, 0.026, 0.430), (s * 0.034, 0.0, 0.485), (s * 0.030, -0.026, 0.545)], 0.0038, 'lashing', cord))
    over = craft.tree_of(shaft)
    points, _ = craft.around(over, (0, 0, -0.055), (0, 0, 1), 11, 0.115, 130, 0.0015, 0.1)
    made.append(craft.rope(points, 0.0045, 'grip', M.hide('grip', (0.12, 0.06, 0.03))))
    put('weapon', *placed(made, middle, out, back))


def shield_place(rig):
    """The hand closes around the grip; the face looks away from the knuckles"""
    middle, out, back = held(rig, 'L')
    turn = Matrix((out.cross(back).normalized() * -1, out, back)).transposed()
    if turn.determinant() < 0: turn = Matrix((out.cross(back).normalized(), out, back)).transposed()
    return Matrix.Translation(middle + back * 0.006) @ turn.to_4x4()


def shield(put, rig, k, leather):
    """Raw hide stretched over a wicker frame, sewn around the rim, painted in the nation's colours"""
    made = []
    radius = 0.285
    def dome(r): return 0.060 * (1 - (r / radius) ** 2)
    b = craft.lathe([(r, dome(r)) for r in (0.0, 0.03, 0.06, 0.09, 0.115, 0.14, 0.165, 0.19, 0.215, 0.24, 0.265, radius)], 'hide', None, 64)
    white, red, raw = M.dyed('paint outer'), M.dyed('paint inner'), M.hide('rawhide', (0.42, 0.29, 0.17))
    for m in (raw, white, red): b.data.materials.append(m)
    for f in b.data.polygons:
        c = f.center
        r, a = math.hypot(c.x, c.y), (math.atan2(c.y, c.x) / (2 * math.pi)) % 1
        f.material_index = 2 if r < 0.075 or (0.10 < r < 0.225 and (a * 8) % 1 < 0.5) else 0 if r > 0.25 else 1
    craft.modify(b, 'SUBSURF', levels=2)
    craft.settle(b)
    craft.lumps(b, 0.012, 0.11, k)
    craft.modify(b, 'SOLIDIFY', thickness=0.008, offset=-1, material_offset=0)
    made.append(craft.settle(b))
    ring = [Vector((radius * math.cos(a), radius * math.sin(a), 0.0)) for a in [2 * math.pi * i / 48 for i in range(48)]]
    rim = craft.rope(ring, 0.0125, 'rim', leather, closed=True)
    made.append(craft.lumps(rim, 0.005, 0.03, k))
    cord = M.plain('sinew', (0.42, 0.32, 0.20), 0.8)
    for i in range(32):
        a = 2 * math.pi * i / 32
        d = Vector((math.cos(a), math.sin(a), 0))
        made.append(craft.rope([d * (radius - 0.024) + Vector((0, 0, dome(radius - 0.024) + 0.007)), d * (radius + 0.002) + Vector((0, 0, 0.0155)), d * (radius + 0.0145), d * (radius) + Vector((0, 0, -0.014))], 0.0032, 'stitch', cord))
    # Behind: crossed withies and the grip
    twig = M.wood('withy', (0.30, 0.19, 0.10))
    for i in range(-2, 3):
        o = i * 0.10
        half = math.sqrt(radius ** 2 - o * o) - 0.01
        for way in (0, 1):
            path = []
            for t in (-1, -0.5, 0, 0.5, 1):
                p = (half * t, o) if way else (o, half * t)
                path.append(Vector((*p, dome(math.hypot(*p)) - 0.014 - 0.006 * way)))
            made.append(craft.rope(path, 0.006, 'withy', twig))
    made.append(craft.rope([(0, -0.11, 0.020), (0, -0.075, -0.004), (0, 0, -0.008), (0, 0.075, -0.004), (0, 0.11, 0.020)], 0.013, 'grip', M.wood('withy', (0.30, 0.19, 0.10))))
    m = shield_place(rig)
    for thing in made: thing.data.transform(m)
    put('shield', *made)


# --- For the game, see unit.py

COUNT, MODEL = 3, 'Warrior'
ALSO = ['Warrior-NorthEurope']  # peoples who wear the same
SLOTS = [(0.0, 0, 0.30), (-0.44, 0, -0.14), (0.44, 0, -0.12)]
LARGER = {'stone': 1.2}


def pieces(body, rig, parts, k):
    """The low meshes, and what is baked onto each"""
    import maps
    from unit import Piece
    named = {}
    for things in parts.values():
        for t in things: named.setdefault(t.name.split('.')[0], []).append(t)
    waist = (human.at(rig, 'spine05') + human.at(rig, 'spine04')) / 2
    head = human.at(rig, 'head')
    hands = [human.at(rig, 'finger3-1.' + s) for s in 'RL']
    ankle, knee = human.at(rig, 'foot.R').z, human.at(rig, 'lowerleg01.R').z
    fur_look, hair_look = bpy.data.materials[f'fur {k}'], bpy.data.materials[f'hair {k}']
    crown = head + Vector((0, 0, 0.11))
    def loose(p, w):
        """What hangs below the ears swings"""
        free = min(1.0, max(0.0, (head.z + 0.045 - p.z) / 0.09)) * min(1.0, max(0.0, (p.y - head.y + 0.03) / 0.05))
        return {'head': 1 - free, 'hair': free} if k < 2 else {'head': 1.0}
    out = []

    # The body, without what kilt, wraps and shoes hide for good
    low = craft.skin_of(body, lambda p: not (waist.z - 0.30 < p.z < waist.z - 0.035 and abs(p.x) < 0.24 and min((p - h).length for h in hands) > 0.13) and p.z > knee - 0.125, 'low body')
    low.data.uv_layers[0].name = 'atlas'
    regions = [(lambda p: p.z > head.z + 0.0 and p.y < head.y - 0.01, 2000), (lambda p: p.z > head.z + 0.02, 350), (lambda p: min((p - h).length for h in hands) < 0.11, 1100), (lambda p: True, 1750)]
    out.append(Piece(maps.thin(low, 4100, regions), [body, *named['brow']], 'skin', reach=0.012))
    eyes = maps.duplicate(named['eye L'] + named['eye R'], 'low eyes')
    out.append(Piece(maps.thin(eyes, 160), named['eye L'] + named['eye R'], 'skin', 'head', far=False, reach=0.004))

    def skirt(p, w):
        down = min(1.0, max(0.0, (waist.z - 0.03 - p.z) / 0.20))
        # Front and back ride on the thighs; at the sides both pull
        side = min(1.0, max(0.0, 0.5 - p.y / 0.10 * 0.5))
        if down < 0.97: return {'hips': 1 - down, 'skirtF' if side > 0.5 else 'skirtB': down}
        return {'skirtF': side, 'skirtB': 1 - side}
    out.append(Piece(maps.thin(maps.duplicate(named['kilt'], 'low kilt'), 640), named['kilt'], 'leather', skirt))
    out.append(Piece(maps.tufts(named['fringe'], LOCKS['fringe'][0], 'low fringe', 1050, waist), named['fringe'], 'fur', skirt, hair=fur_look))
    straps = named['belt'] + named['knot']
    out.append(Piece(maps.thin(maps.duplicate(straps, 'low belt'), 420), straps, 'leather', 'hips'))
    dyed = named['sash'] + named['tassel']
    out.append(Piece(maps.thin(maps.duplicate(dyed, 'low sash'), 330), dyed, 'wool', skirt, team=0.5, reach=0.006))
    if 'band' in named: out.append(Piece(maps.thin(maps.duplicate(named['band'], 'low band'), 130), named['band'], 'wool', 'head', team=0.0, reach=0.006))
    if 'pelt' in named:
        fur = named['pelt'] + named['pelt fur']
        out.append(Piece(maps.tufts(fur, LOCKS['pelt fur'][0], 'low pelt', 1480, Vector((0, 0.02, head.z - 0.30))), fur, 'fur', hair=fur_look))
    for s in (1, -1):
        mine = lambda name: [t for t in named[name] if sum(v.co.x for v in t.data.vertices) * s > 0]
        legs = [t for t in mine('binding') if max(v.co.z for v in t.data.vertices) < knee]
        fur = mine('wrap') + mine('shin fur')
        out.append(Piece(maps.thin(maps.duplicate(legs, 'low binding'), 260), legs, 'leather', 'shinL' if s > 0 else 'shinR', far=False, reach=0.005))
        out.append(Piece(maps.tufts(fur, LOCKS['shin fur'][0 if s > 0 else 1], 'low shin', 640, human.at(rig, 'lowerleg01.' + ('L' if s > 0 else 'R')) + Vector((0, 0, 0.1))), fur, 'fur', 'shinL' if s > 0 else 'shinR', hair=fur_look))
        out.append(Piece(maps.thin(maps.duplicate(mine('shoe'), 'low shoe'), 230), mine('shoe'), 'leather', 'footL' if s > 0 else 'footR'))
        arms = [t for t in mine('binding') if t not in legs]
        out.append(Piece(maps.thin(maps.duplicate(mine('cuff'), 'low cuff'), 150), mine('cuff') + arms, 'leather', 'foreL' if s > 0 else 'foreR'))
    beads = named['cord'] + named['claw']
    out.append(Piece(maps.thin(maps.duplicate(beads, 'low beads'), 180), beads, 'stone', 'torso', far=False, reach=0.006))
    out.append(Piece(maps.tufts(named['hair'], LOCKS['hair'][0], 'low hair', 1320, crown), named['hair'], 'fur', loose, hair=hair_look))
    out.append(Piece(maps.tufts(named['beard'], LOCKS['beard'][0], 'low beard', 900, crown), named['beard'], 'fur', 'head', hair=hair_look))

    cords = named.get('lashing', [])
    if cords: out.append(Piece(maps.thin(maps.duplicate(cords, 'low lashing'), 220), cords, 'leather', 'handR', far=False, alone=True, reach=0.004))
    arm = [t for t in parts['weapon'] if t not in cords]
    out.append(Piece(maps.thin(maps.duplicate(arm, 'low weapon'), 650), arm, 'wood', 'handR', alone=True, reach=0.008))
    out.append(low_shield(rig, parts['shield'], k))
    return out


def low_shield(rig, tall, k):
    from unit import Piece
    radius = 0.298
    def dome(r): return 0.063 * max(0.0, 1 - (r / 0.285) ** 2)
    front = [(0.0, dome(0) + 0.004), (0.075, dome(0.075) + 0.004), (0.10, dome(0.10) + 0.004), (0.17, dome(0.17) + 0.003), (0.225, dome(0.225) + 0.003), (0.262, dome(0.262) + 0.004)]
    rim = [(0.283, 0.0125), (radius, 0.0), (0.285, -0.0125), (0.262, 0.004)]
    behind = [(0.17, dome(0.17) - 0.020), (0.0, dome(0) - 0.020)]
    low = craft.lathe(front + rim + behind, 'low shield', None, 32)
    marks = {}
    for f in low.data.polygons:
        c = f.center
        r, a = math.hypot(c.x, c.y), (math.atan2(c.y, c.x) / (2 * math.pi)) % 1
        marks[f.index] = 1.0 if r > 0.250 or f.normal.z < 0.3 else 0.0 if r < 0.075 or (0.10 < r < 0.225 and (a * 8) % 1 < 0.5) else 0.5
    a = low.data.attributes.new('team', 'FLOAT', 'FACE')
    a.data.foreach_set('value', [marks[i] for i in range(len(low.data.polygons))])
    low.data.transform(shield_place(rig))
    far = craft.lathe([(0.0, dome(0) + 0.006), (0.115, dome(0.115) + 0.006), (0.255, dome(0.255) + 0.006), (radius, 0.0), (0.0, dome(0) - 0.020)], 'far shield', None, 12)
    a = far.data.attributes.new('team', 'FLOAT', 'FACE')
    a.data.foreach_set('value', [1.0 if math.hypot(f.center.x, f.center.y) > 0.26 or f.normal.z < 0.2 else 0.0 if math.hypot(f.center.x, f.center.y) < 0.112 else 0.5 for f in far.data.polygons])
    far.data.transform(shield_place(rig))
    far.hide_render = True
    handle = [t for t in tall if t.name.split('.')[0] == 'grip']
    return Piece(low, [t for t in tall if t not in handle], 'leather', 'handL', team=lambda f: marks[f.index], alone=True, reach=0.016, away=far)


def actions(rig):
    import fighters
    return fighters.actions(rig)


if __name__ == '__main__':
    import look
    bpy.ops.wm.read_factory_settings(use_empty=True)
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    out = sys.argv[2] if len(sys.argv) > 2 else '/tmp'
    body, rig, parts = build(k)
    for kind, things in parts.items(): print(kind, len(things), sum(len(t.data.polygons) for t in things))
    bpy.ops.wm.save_as_mainfile(filepath=f'{out}/warrior{k}.blend', compress=True)
    look.shoot(f'{out}/w{k}a.jpg', yaw=25, size=(560, 720))
    look.shoot(f'{out}/w{k}b.jpg', yaw=-150, size=(560, 720))
    look.shoot(f'{out}/w{k}c.jpg', at=human.at(rig, 'head') + Vector((0, 0, .04)), yaw=35, tall=.55, size=(560, 720))

"""
Warrior, generic: first fighters of the Ancient era. Tanned hide and fur, a wooden club set with a stone or a hafted stone axe, a round shield of hide over wicker.
Three men who differ in build, face, hair and kit. Built from scratch in Blender: blender/bin/python tools/models3d/studio/warrior.py
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import human
import materials as M
from wardrobe import Somebody, held, placed

U = 'macrodetails/universal-male-young-'
def _man(build, seed, scowl, **more):
    body, details = human.somebody(build, {'caucasian': 1.0}, seed, scowl)
    return dict(body=body, details=details, **more)

MEN = (
    _man('veteran', 61, 0.8, skin='young_caucasian_male', tint=(0.86, 0.72, 0.62), hair=(0.105, 0.055, 0.028), iris=(0.13, 0.07, 0.03), grime=1.1, weapon='club'),
    _man('broad', 62, 0.4, skin='middleage_caucasian_male', tint=(0.82, 0.66, 0.54), hair=(0.21, 0.095, 0.036), iris=(0.10, 0.12, 0.10), grime=1.1, weapon='axe'),
    _man('soldier', 63, 1.0, skin='young_caucasian_male', tint=(0.76, 0.60, 0.49), hair=(0.045, 0.034, 0.026), iris=(0.07, 0.04, 0.02), grime=1.1, weapon='club'),
)
FURS = ((0.30, 0.225, 0.16), (0.20, 0.115, 0.06), (0.40, 0.30, 0.20))


def kilt(p, k, look):
    """Hide with the hair left on along its edge, which is as it was cut from the animal"""
    skirt = p.skirt(M.hide(f'hide kilt {k}', ((0.30, 0.17, 0.085), (0.22, 0.13, 0.075), (0.36, 0.22, 0.12))[k]), long=0.39, flare=0.44, folds=8, deep=0.08, ragged=1.0, made_of='leather', stiff=16, thick=0.008, name='skirt hide')
    hem = p.waist.z - 0.33
    strands, low = p.grow('fur', skirt, 1500, 90, 0.060, 'fringe', look, flow=(0, 0, -1), lift=0.40, seed=k, where=lambda q: q.z < hem, steps=3, clump=0.7, thick=0.0034)
    p.fur([], strands, low, look, 900, p.waist, p.hang())


def pelt(p, k, look):
    """A wolf's skin over the left shoulder, held by a strap across the chest"""
    neck, shoulder = p.neck, p.at('upperarm01.L')
    def where(q):
        across = (q.x + 0.045) * 0.80 + (q.z - neck.z + 0.02) * 0.62  # above a line from the neck down to the left flank
        arm = q.x > shoulder.x + 0.035 and q.z < shoulder.z - 0.10
        return across > 0.0 and q.z < neck.z + 0.020 and q.z > neck.z - (0.40 if q.y > 0 else 0.24) and not arm
    skin = craft.skin_of(p.body, where, 'pelt', M.hide(f'pelt {k}', FURS[k]), 0.014)
    craft.modify(skin, 'SMOOTH', factor=0.7, iterations=8)
    craft.settle(skin)
    p.keep_out(skin, [p.body], gap=0.010, rounds=1, far=0.03)
    craft.modify(skin, 'SOLIDIFY', thickness=0.010, offset=1)
    craft.settle(skin)
    p.put('pelt', skin)
    p.worn.append(skin)
    strands, low = p.grow('pelt', skin, 5200, 120, lambda q: 0.055 + 0.02 * math.sin(q.x * 40), 'pelt fur', look, flow=lambda q, n: (0.25 * (1 if q.x > 0 else -1), 0.05, -1), lift=0.45, seed=k + 20, steps=4,
                          hits=p.tree, clump=0.78, curl=0.20, thick=0.0036)
    p.fur([skin], strands, low, look, 1480, Vector((0, 0.02, p.head.z - 0.30)), p.calm)


def leggings(p, k, look, leather):
    """Shins wrapped in fur and bound crosswise"""
    for s in 'LR':
        a, c = p.at('lowerleg01.' + s), p.at('foot.' + s)
        wrap = craft.skin_of(p.body, lambda q: c.z + 0.015 < q.z < a.z - 0.10 and abs(q.x - a.x) < 0.12 and q.y < a.y + 0.2, 'wrap', M.hide(f'pelt {k}', FURS[k]), 0.006)
        craft.modify(wrap, 'SOLIDIFY', thickness=0.006, offset=1)
        craft.settle(wrap)
        p.put('wraps', wrap)
        strands, low = p.grow('wraps', wrap, 1500, 34, 0.040, 'shin fur', look, flow=(0, 0, -1), lift=0.40, seed=k + 40, steps=3, clump=0.7, thick=0.0033)
        p.fur([wrap], strands, low, look, 640, a + Vector((0, 0, 0.1)), p._ankle(s))
        over, bindings = craft.tree_of(wrap), []
        for turns, start in ((3.0, 0.0), (-3.0, 0.6)):
            points, _ = craft.around(over, (a + c) / 2 - Vector((0, 0, 0.13)), (0, 0, 1), turns, 0.24, 70, 0.016, 0.16, start)
            bindings.append(craft.rope(points, 0.0062, 'binding', leather))
        p.put('wraps', *bindings)
        p.simple(bindings, 260, 'leather', p._ankle(s), far=False, reach=0.005)
    p.covers.append(({'shinR', 'shinL'}, (0.13, 0.0)))


def claws(p, leather):
    """Claws and a tooth on a cord, which lies over the fur"""
    chest, _ = craft.around(p.over(head=False), p.neck + Vector((0, 0.0, -0.045)), Vector((0, -0.50, 1)), count=48, off=0.006, reach=0.3)
    cord = craft.rope(chest, 0.0030, 'cord', leather, closed=True)
    low, bone, beads = sorted(chest, key=lambda q: q.y)[:9], M.plain('bone', (0.62, 0.53, 0.38), 0.45), [cord]
    for i, q in enumerate(sorted(low, key=lambda q: q.x)):
        long = 0.040 if i != 4 else 0.055
        beads.append(craft.rope([q, q + Vector((0, -0.010, -long * .5)), q + Vector((0.003, -0.004, -long))], [0.0062, 0.0052, 0.0008], 'claw', bone))
    p.put('gear', *beads)
    p.simple(beads, 180, 'stone', 'torso', far=False, reach=0.006)


def build(k=0):
    global _p
    p = _p = Somebody(MEN[k], k)
    look = M.strands(f'fur {k}', FURS[k], 1.5)
    leather, cord = M.hide(f'leather {k}', (0.15, 0.075, 0.035), rough=0.6), M.plain('sinew', (0.42, 0.32, 0.20), 0.8)
    dye = M.woven('dyed wool', (0.80, 0.80, 0.80), threads=700, deep=0.88)
    kilt(p, k, look)
    p.panel(dye, wide=(0.135, 0.150, 0.120)[k], long=(0.34, 0.30, 0.36)[k], aside=(0.018, -0.014, 0.010)[k], team=0.5)
    p.belt(leather, wide=0.055)
    if k != 2: pelt(p, k, look)
    leggings(p, k, look, leather)
    p.shoes(M.hide(f'shoe {k}', (0.23, 0.115, 0.050)), high=0.030, cord=cord)
    p.cuff(leather, 'R', cord=cord, turns=7)
    p.cuff(leather, 'L', cord=cord)
    claws(p, leather)
    if k != 1: p.band(dye, off=(0.021, 0, 0.016)[k], team=0.0)
    p.hair(long=(0.15, 0.20, 0.055)[k], lift=(0.22, 0.16, 0.34)[k], curl=(0.28, 0.20, 0.5)[k], count=(3600, 3600, 3000)[k], few=(110, 110, 70)[k], triangles=1320, swings=k < 2)
    p.beard((0.075, 0.13, 0.03)[k], triangles=900)
    p.brows(0.0009, 150)
    weapon(p, p.rig, MEN[k], k, cord)
    shield(p, p.rig, k, leather)
    p.finish()
    return p.body, p.rig, p.parts


def weapon(p, rig, who, k, cord):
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
    p.put('weapon', *placed(made, middle, out, back))
    cords = [x for x in made if x.name.startswith('lashing')]
    if cords: p.simple(cords, 220, 'leather', 'handR', far=False, alone=True, reach=0.004)
    p.simple([x for x in made if x not in cords], 650, 'wood', 'handR', alone=True, reach=0.008)


def shield_place(rig):
    """The hand closes around the grip; the face looks away from the knuckles"""
    middle, out, back = held(rig, 'L')
    turn = Matrix((out.cross(back).normalized() * -1, out, back)).transposed()
    if turn.determinant() < 0: turn = Matrix((out.cross(back).normalized(), out, back)).transposed()
    return Matrix.Translation(middle + back * 0.006) @ turn.to_4x4()


def shield(p, rig, k, leather):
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
                q = (half * t, o) if way else (o, half * t)
                path.append(Vector((*q, dome(math.hypot(*q)) - 0.014 - 0.006 * way)))
            made.append(craft.rope(path, 0.006, 'withy', twig))
    made.append(craft.rope([(0, -0.11, 0.020), (0, -0.075, -0.004), (0, 0, -0.008), (0, 0.075, -0.004), (0, 0.11, 0.020)], 0.013, 'grip', M.wood('withy', (0.30, 0.19, 0.10))))
    m = shield_place(rig)
    for thing in made: thing.data.transform(m)
    p.put('shield', *made)
    p.low.append(lambda: low_shield(rig, made, k))


# --- For the game, see unit.py

COUNT, MODEL = 3, 'Warrior'
ALSO = ['Warrior-NorthEurope', 'Warrior-Mediterranean', 'Warrior-EastEurope']  # peoples who wear the same
SLOTS = [(-0.13, 0, 0.50), (-0.38, 0, -0.33), (0.51, 0, -0.17)]  # by together.py
LARGER = {'stone': 1.2}


def pieces(body, rig, parts, k): return _p.pieces(3700)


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

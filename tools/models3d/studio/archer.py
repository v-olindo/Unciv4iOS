"""
Archer, generic and for the peoples of Europe: bowmen of the Bronze Age in undyed wool and hide, with a self bow of yew, a deep quiver of leather and a bracer against the string.
References: docs/ios-port/Unit-models.md. The bow bends, and its string follows the hand that draws it: two bones and two constraints, see BONES and rigged().
"""
import math
import os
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
from wardrobe import Somebody, grasp, held, part_of, placed

EUROPE = {'caucasian': 1.0}
def _man(build, seed, scowl, **more):
    body, details = human.somebody(build, more.pop('people', EUROPE), seed, scowl)
    return dict(body=body, details=details, **more)

MEN = (
    _man('lean', 11, 0.35, skin='young_caucasian_male', tint=(0.90, 0.76, 0.66), hair=(0.16, 0.085, 0.040), iris=(0.10, 0.12, 0.08)),
    _man('veteran', 27, 0.55, skin='middleage_caucasian_male', tint=(0.84, 0.68, 0.56), hair=(0.085, 0.060, 0.045), iris=(0.13, 0.08, 0.04)),
    _man('youth', 5, 0.15, skin='young_caucasian_male2', tint=(0.80, 0.62, 0.50), hair=(0.30, 0.17, 0.075), iris=(0.09, 0.12, 0.16)),
)
COUNT, MODEL = 3, 'Archer'
ALSO = ['Archer-NorthEurope', 'Archer-Mediterranean', 'Archer-EastEurope']
SLOTS = [(-0.14, 0, 0.58), (-0.35, 0, -0.42), (0.49, 0, -0.16)]  # by together.py
LARGER = {'stone': 1.2}

HALF, BRACE = 0.66, 0.165   # the bow, from the grip to a nock, and how far its string is from the grip
REST = Vector((-0.021, -0.012, 0.028))  # where the arrow lies on the bow, beside the knuckle


def _in_bow(full, p): return grasp(*held(full, 'L')) @ Vector(p)


def _nock(full):  # between the fingers that draw
    middle, out, back = held(full, 'R')
    return middle + back * 0.012


BONES = {
    'string': ('handL', lambda f: (_in_bow(f, (0, BRACE, 0.012)), _in_bow(f, (0, BRACE, 0.10)))),
    'arrow': ('string', lambda f: (_in_bow(f, (REST.x * 0.3, BRACE, 0.016)), _in_bow(f, REST))),
}


def rigged(poser, done):
    """Blender's constraints: the string follows the drawing hand as far as it holds it, the arrow points over the bow, and a shot arrow waits under the ground"""
    rig = poser.rig
    full = next((o for o in bpy.data.objects if o.type == 'ARMATURE' and o is not rig), None)
    if not done:
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode='EDIT')
        for name, parent, at in (('nock', 'handR', _nock(full)), ('rest', 'handL', _in_bow(full, REST)), ('spent', None, Vector((0, -3.0, -9.0)))):
            e = rig.data.edit_bones.new(name)
            e.head, e.tail, e.use_deform = at, at + Vector((0, 0, 0.05)), False
            if parent: e.parent = rig.data.edit_bones[parent]
        bpy.ops.object.mode_set(mode='OBJECT')
        c = rig.pose.bones['string'].constraints.new('COPY_LOCATION')
        c.name, c.target, c.subtarget, c.influence = 'drawn', rig, 'nock', 0
        c = rig.pose.bones['arrow'].constraints.new('DAMPED_TRACK')
        c.name, c.target, c.subtarget, c.track_axis = 'aimed', rig, 'rest', 'TRACK_Y'
        c = rig.pose.bones['arrow'].constraints.new('COPY_LOCATION')
        c.name, c.target, c.subtarget, c.influence = 'hidden', rig, 'spent', 1
    poser.pulls = {'string': ('string', 'drawn', 0.0), 'shot': ('arrow', 'hidden', 1.0)}


# --- Gear

def arrow(x=0.0, y=0.0, z=0.0, long=0.74, head=None, fletch=True, shaft=None, seed=0):
    """Along -z from its nock at the top, where its feathers are"""
    wood = shaft or M.wood('arrow shaft', (0.42, 0.28, 0.15))
    out = [craft.lathe([(0.0, 0.002), (0.0052, 0.0), (0.0050, -0.02), (0.0046, -long + 0.03), (0.0, -long + 0.028)], 'shaft', wood, 10)]
    if fletch:
        vane = M.feather(f'vane {seed % 3}', ((0.72, 0.68, 0.60), (0.34, 0.24, 0.16), (0.60, 0.56, 0.50))[seed % 3])
        for i in range(3):
            b = bmesh.new()
            pts = [(0.004, -0.022), (0.019, -0.030), (0.0205, -0.060), (0.017, -0.100), (0.004, -0.128)]
            b.faces.new([b.verts.new((r, 0, h)) for r, h in pts])
            v = craft.from_bmesh(b, 'vane', vane)
            craft.modify(v, 'SOLIDIFY', thickness=0.0016, offset=0)
            out.append(craft.move(craft.settle(v), turn=(0, 0, 120 * i + seed * 37)))
        for h in (-0.016, -0.134): out.append(craft.lathe([(0.0066, h + 0.008), (0.0070, h), (0.0066, h - 0.008)], 'binding', M.plain('sinew', (0.42, 0.32, 0.20), 0.8), 10))
    if head:
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1)
        bmesh.ops.subdivide_edges(b, edges=b.edges, cuts=3, use_grid_fill=True)
        for v in b.verts:
            t = v.co.z + 0.5  # 0 at the tip
            wide = 0.021 * math.sin(math.pi * min(1, 0.02 + t * 0.62)) + 0.001
            v.co = Vector((v.co.x * 2 * wide, v.co.y * 0.010 * (1 - (2 * abs(v.co.x)) ** 2 * 0.8), -long - 0.030 + t * 0.065))
        out.append(craft.from_bmesh(b, 'tip', head))
    for t in out: craft.move(t, at=(x, y, z))
    return out


def bow(p, k):
    """Of one piece of yew: heartwood inside, pale sapwood outside, tips of horn, bent by the string"""
    yew = M.wood(f'yew {k}', ((0.42, 0.21, 0.085), (0.34, 0.16, 0.07), (0.48, 0.27, 0.12))[k], 0.5)
    horn = M.plain('horn', (0.16, 0.12, 0.085), 0.35)
    def curve(t):  # t: -1 to 1; the back looks to -y
        return Vector((0, BRACE * abs(t) ** 1.9 * 0.93 - 0.035 * max(0, abs(t) - 0.86) / 0.14, HALF * t * (1 - 0.03 * t * t)))
    steps = [i / 24 - 1 for i in range(49)]
    stave = craft.rope([curve(t) for t in steps], [0.0165 * (1 - 0.55 * abs(t) ** 1.6) for t in steps], 'stave', yew, sides=4)
    for v in stave.data.vertices:  # a belly as round as a D, broad limbs
        t = v.co.z / HALF
        v.co.x *= 1.15 + 0.35 * max(0, 1 - abs(abs(t) - 0.35) * 3)
    craft.lumps(stave, 0.004, 0.05, k)
    wood = [stave]
    for s in (-1, 1): wood.append(craft.rope([curve(s * 0.955), curve(s), curve(s) + Vector((0, -0.022, s * 0.022))], [0.0105, 0.0085, 0.003], 'horn tip', horn))
    over = craft.tree_of(stave)
    points, _ = craft.around(over, (0, 0, -0.050), (0, 0, 1), 13, 0.100, 150, 0.0018, 0.1)
    wood.append(craft.rope(points, 0.0040, 'grip', M.hide('grip', (0.12, 0.06, 0.03))))
    for z in (-0.40, 0.40):
        points, _ = craft.around(over, (0, curve(z / HALF).y, z), (0, 0, 1), 5, 0.022, 50, 0.0012, 0.1)
        if len(points) > 4: wood.append(craft.rope(points, 0.0022, 'binding', M.plain('sinew', (0.42, 0.32, 0.20), 0.8)))
    ends = [curve(s * 0.985) for s in (-1, 1)]
    rows = [ends[0].lerp(Vector((0, BRACE, 0.012)), i / 6) for i in range(7)] + [Vector((0, BRACE, 0.012)).lerp(ends[1], i / 6) for i in range(1, 7)]
    string = craft.rope(rows, 0.0036, 'string', M.plain('bowstring', (0.70, 0.62, 0.46), 0.7), sides=1)
    head = armour.bronze()
    shot = arrow(head=head, seed=k)
    way = (REST - Vector((REST.x * 0.3, BRACE, 0.016))).normalized()
    m = Matrix.Translation(Vector((REST.x * 0.3, BRACE, 0.016))) @ (-way).to_track_quat('Z', 'X').to_matrix().to_4x4()
    for t in shot: t.data.transform(m)
    at = held(p.rig, 'L')
    placed([*wood, string, *shot], *at)
    p.put('bow', *wood, string, *shot)
    back = grasp(*at).inverted()
    def bends(q, w):
        t = abs((back @ q).z) / HALF
        give = 0.16 * min(1, t) ** 2
        return {'handL': 1 - give, 'string': give}
    def follows(q, w):
        z = (back @ q).z - 0.012
        t = min(1.0, abs(z) / (HALF * 0.955))
        return {'handL': t * 0.85 + 1e-4, 'string': 1 - 0.85 * t}
    far = craft.rope([curve(s * i / 5) for s, i in [(-1, j) for j in range(5, 0, -1)] + [(1, j) for j in range(6)]], [0.019 * (1 - 0.5 * abs(j / 5 - 1) ** 1.6) for j in range(11)], 'far bow', None, sides=0)
    far.data.transform(grasp(*at))
    far = maps.thin(far, 90)
    far.data.attributes.new('team', 'FLOAT', 'FACE').data.foreach_set('value', [1.0] * len(far.data.polygons))
    far.hide_render = True
    p.simple(wood, 520, 'wood', bends, alone=True, reach=0.006, away=far)
    p.piece(lambda: craft.rope([grasp(*at) @ r for r in rows], 0.0042, 'low string', None, sides=0), [string], 'linen', follows, alone=True, reach=0.006)
    p.simple(shot, 190, 'wood', 'arrow', alone=True, reach=0.006, far=False)


def quiver(p, k, at, turn, long=0.52, arrows=9, strap=True, on='torso'):
    """Stiff leather, sewn up the back, wider at its mouth, which is bound twice; the arrows stand well over it"""
    hide = M.hide(f'quiver {k}', ((0.22, 0.105, 0.045), (0.13, 0.065, 0.035), (0.30, 0.17, 0.08))[k], rough=0.6)
    dark, thread = M.hide('quiver rim', (0.09, 0.045, 0.025), rough=0.6), M.plain('sinew', (0.42, 0.32, 0.20), 0.8)
    case = craft.lathe([(0.0, -long), (0.030, -long), (0.037, -long + 0.012), (0.043, -long * 0.6), (0.052, -long * 0.2), (0.060, 0.0), (0.054, 0.002), (0.045, -long * 0.25), (0.0, -long * 0.3)], 'case', hide, 40)
    for v in case.data.vertices: v.co.y *= 0.80
    things = [craft.lumps(case, 0.006, 0.08, k)]
    for z, r in ((-0.012, 0.0615), (-0.045, 0.0585), (-long + 0.03, 0.0385)):
        ring = [Vector((r * math.cos(a), r * 0.80 * math.sin(a), z)) for a in [2 * math.pi * i / 32 for i in range(32)]]
        things.append(craft.strap(ring, [Vector((q.x, q.y, 0)).normalized() for q in ring], 0.020, 0.005, 'hoop', dark, closed=True))
    for i in range(15):
        z = -0.07 - i * (long - 0.12) / 15
        r = 0.060 + (0.040 - 0.060) * (-z / long)
        things.append(craft.rope([(-0.010, r * 0.80 + 0.001, z), (0, r * 0.80 + 0.004, z - 0.006), (0.010, r * 0.80 + 0.001, z - 0.012)], 0.0026, 'stitch', thread))
    for i in range(3):  # a tassel
        things.append(craft.rope([(0.045, 0, -0.06), (0.062 + i * 0.006, 0.004 * i, -0.12), (0.060 + i * 0.010, 0.006 * i, -0.20)], [0.0045, 0.0045, 0.0032], 'tassel', dark))
    shafts = []
    for i in range(arrows):
        a, r = i * 2.4, 0.036 * math.sqrt((i + 0.5) / arrows)
        more = arrow(head=None, seed=i + k, long=0.34)
        for t in more: craft.move(t, turn=(6 * math.sin(a), 6 * math.cos(a), 30 * i)), craft.move(t, at=(r * math.cos(a), r * 0.8 * math.sin(a), 0.165 + 0.030 * math.sin(i * 1.7)))
        shafts += more
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn[2]), 4, 'Z') @ Matrix.Rotation(math.radians(turn[1]), 4, 'Y') @ Matrix.Rotation(math.radians(turn[0]), 4, 'X')
    for t in things + shafts: t.data.transform(m)
    shift = Matrix.Translation(p.against(things, (0, -1, 0) if on == 'torso' else (1, 0, 0)))  # the strap holds it there
    for t in shafts: t.data.transform(shift)
    p.put('quiver', *things, *shafts)
    p.simple(things, 420, 'leather', on)
    p.simple([t for t in shafts if t.name.startswith('shaft')], 11 * arrows, 'wood', on, reach=0.006, far=False)
    bunch = craft.lathe([(0.0, 0.175), (0.040, 0.165), (0.032, 0.0), (0.0, -0.01)], 'far fletchings', None, 6)
    bunch.data.transform(shift @ m)
    bunch.data.attributes.new('team', 'FLOAT', 'FACE').data.foreach_set('value', [1.0] * len(bunch.data.polygons))
    bunch.hide_render = True
    p.simple([t for t in shafts if not t.name.startswith('shaft')], 42 * arrows, 'linen', on, reach=0.006, away=bunch)


def build(k=0):
    global _p
    who = MEN[k]
    p = _p = Somebody(who, k)
    cloth = lambda name, color: M.woven(name, color, threads=700, deep=0.88)
    dye = M.woven('dyed wool', (0.80, 0.80, 0.80), threads=700, deep=0.88)
    leather = M.hide(f'leather {k}', ((0.15, 0.075, 0.035), (0.10, 0.055, 0.030), (0.20, 0.105, 0.05))[k], rough=0.6)
    cord, hide = M.plain('sinew', (0.42, 0.32, 0.20), 0.8), M.hide(f'shoe {k}', (0.23, 0.115, 0.050))
    bronze = armour.bronze()
    if k == 0:  # an undyed tunic with a dyed hem, a short cape in the nation's colour
        wool = cloth('cream wool', (0.48, 0.39, 0.26))
        p.shirt(wool, sleeve=0.50)
        p.skirt(wool, long=0.36, flare=0.42, folds=10, trim=(0.13, dye), trim_team=0.0)
        p.belt(leather)
        p.legwraps(cloth('grey wool', (0.30, 0.26, 0.21)), top=0.09, cord=leather)
        p.mantle(dye, reach=0.17, open_at=20, clasp=bronze, team=0.5)
        p.hair(long=0.075, lift=0.24, curl=0.25, swings=False)
    elif k == 1:  # a jerkin of hide over bare arms, a sash, a full beard
        wool = cloth('brown wool', (0.30, 0.19, 0.105))
        p.skirt(wool, long=0.40, flare=0.40, folds=8, trim=(0.10, dye), trim_team=0.5)
        p.shirt(M.hide('jerkin', (0.24, 0.135, 0.065)), sleeve=0.10, slack=0.02, made_of='leather', stiff=12, thick=0.007, bottom=-0.045)
        p.panel(dye, wide=0.13, long=0.36, team=0.5)
        p.belt(leather, wide=0.060, buckle=bronze, knot=False)
        p.legwraps(cloth('ochre wool', (0.42, 0.29, 0.13)), top=0.12, cord=leather)
        p.hair(long=0.12, lift=0.18, curl=0.22, count=3600, few=100, swings=True)
        p.beard(0.075)
    else:  # a wide shirt with long sleeves, a scarf round the neck
        wool = cloth('ochre shirt', (0.46, 0.35, 0.20))
        p.shirt(wool, sleeve=1.55, slack=0.06)
        p.skirt(wool, long=0.30, flare=0.45, folds=11)
        p.belt(dye, wide=0.075, team=0.5, made_of='wool')
        p.legwraps(cloth('cream wraps', (0.42, 0.34, 0.23)), top=0.07, cord=leather)
        p.scarf(dye, team=0.0)
        p.hair(long=0.045, lift=0.5, curl=0.5)
    p.brows()
    p.shoes(hide, high=0.030, cord=cord)
    p.cuff(leather, 'L', cord=cord)
    if k != 2: p.cuff(leather, 'R', far=0.070)
    if k == 0: p.band(leather, wide=0.018, team=1.0, off=0.014, made_of='leather')
    if k == 1: p.band(dye, off=0.016, team=0.0)
    p.strap(leather, 'L' if k == 2 else 'R', wide=0.030, on='torso')
    chest = p.at('spine02')
    if k == 2: quiver(p, k, (-0.215, p.waist.y + 0.045, p.waist.z + 0.035), (26, -10, 0), long=0.44, arrows=8, on='hips')
    else: quiver(p, k, (-0.115, chest.y + 0.150, p.neck.z + 0.010), (-12, -24, 12), arrows=(10, 8)[k])
    bow(p, k)
    p.finish()
    return p.body, p.rig, p.parts


def pieces(body, rig, parts, k): return _p.pieces(3900)


def actions(rig):
    import archers
    return archers.actions(rig)

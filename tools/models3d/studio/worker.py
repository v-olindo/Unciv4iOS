"""
Worker, generic and for the peoples of Europe: three who clear, dig and hoe with tools of bronze on long helves, held in both hands. Short tunics or a bare back, aprons of leather, straw hats
against the sun. References: docs/ios-port/Unit-models.md.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Matrix, Vector
import armour
import craft
import gear
import human
import materials as M
from wardrobe import Somebody, grasp, held

def _man(build, seed, scowl, **more):
    body, details = human.somebody(build, {'caucasian': 1.0}, seed, scowl)
    return dict(body=body, details=details, **more)

MEN = (
    _man('broad', 91, 0.2, skin='middleage_caucasian_male', tint=(0.80, 0.63, 0.51), hair=(0.17, 0.10, 0.055), iris=(0.09, 0.09, 0.06), grime=1.2),
    _man('soldier', 92, 0.3, skin='young_caucasian_male', tint=(0.78, 0.61, 0.49), hair=(0.075, 0.048, 0.030), iris=(0.10, 0.06, 0.04), grime=1.2),
    _man('stout', 93, 0.1, skin='young_caucasian_male2', tint=(0.84, 0.67, 0.56), hair=(0.25, 0.135, 0.055), iris=(0.08, 0.11, 0.12), grime=1.2),
)
COUNT, MODEL = 3, 'Worker'
ALSO = ['Worker-NorthEurope', 'Worker-Mediterranean', 'Worker-EastEurope']
SLOTS = [(-0.34, 0, 0.31), (0.34, 0, -0.31)]  # by together.py
LARGER = {}
APART = 0.235  # how far the left hand is from the right one, towards the foot of the helve


def rigged(poser, done):
    """The left hand keeps hold of the helve wherever the right one takes it: a constraint onto a place that hangs on the right hand"""
    rig = poser.rig
    if not done:
        full = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and o is not rig)
        right, left = grasp(*held(full, 'R')), grasp(*held(full, 'L'))
        control = rig.data.bones['hand.ik.L'].matrix_local
        m = right @ Matrix.Translation((0, 0, -APART)) @ Matrix.Rotation(math.radians(-38), 4, 'Z') @ left.inverted() @ control
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode='EDIT')
        e = rig.data.edit_bones.new('helve')
        e.head, e.tail, e.use_deform = (0, 0, 0), (0, 0.1, 0), False
        e.matrix = m
        e.length, e.parent = 0.08, rig.data.edit_bones['handR']
        bpy.ops.object.mode_set(mode='OBJECT')
        c = rig.pose.bones['hand.ik.L'].constraints.new('COPY_TRANSFORMS')
        c.name, c.target, c.subtarget, c.influence = 'helve', rig, 'helve', 0
    poser.pulls = {'helve': ('hand.ik.L', 'helve', 0.0)}


def apron(p, look):
    """Of one hide, from the chest to the knees, tied behind"""
    import bmesh
    lie = p.over(head=False)
    b = bmesh.new()
    rows, columns, grid = 26, 12, []
    top, low = p.neck.z - 0.150, p.waist.z - 0.400
    for i in range(rows + 1):
        t = i / rows
        z = top + (low - top) * t
        wide = 0.105 + 0.036 * min(1, t * 2.4) + 0.040 * t
        line, last = [], None
        for j in range(columns + 1):
            x = (j / columns * 2 - 1) * wide
            hit = lie.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))[0]
            y = hit.y if hit else 0.05
            if grid and z < p.waist.z: y = min(y, grid[-1][j].co.y + 0.004)
            line.append(b.verts.new((x, y - 0.014 - 0.007 * math.sin(j * 1.3) * max(0, t - 0.45) * 2, z - 0.02 * math.cos(x * 9) * t)))
        grid.append(line)
    for i in range(rows):
        for j in range(columns): b.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    thing = craft.from_bmesh(b, 'apron', look)
    if sum(f.normal.y for f in thing.data.polygons) > 0: thing.data.flip_normals()
    craft.modify(thing, 'SUBSURF', levels=1)
    craft.settle(thing)
    # Drawn tight by the belt, and hung by its upper corners; the rest falls over shirt and skirt
    under = p.collider()
    solid = craft.tree_of(under)
    for v in thing.data.vertices:
        hit = solid.ray_cast(Vector((v.co.x, -1, v.co.z)), Vector((0, 1, 0)))[0]
        if hit: v.co.y = min(v.co.y, hit.y - 0.008)
    grip = thing.vertex_groups.new(name='held')
    grip.add([v.index for v in thing.data.vertices if abs(v.co.z - p.waist.z + 0.018) < 0.028 or v.co.z > top - 0.012], 1.0, 'REPLACE')
    craft.drape(thing, under, frames=30, pin='held', stiff=18, gap=0.006, mass=0.6, bend=2.0)
    bpy.data.objects.remove(under)
    craft.modify(thing, 'SMOOTH', factor=0.5, iterations=2)
    craft.modify(thing, 'SUBSURF', levels=1)
    craft.settle(thing)
    for v in thing.data.vertices:
        hit = lie.ray_cast(Vector((v.co.x, -1, v.co.z)), Vector((0, 1, 0)))[0]
        if hit: v.co.y = min(v.co.y, hit.y - 0.005)
    sheet = p.sheet(thing, 0.005)
    craft.modify(thing, 'SOLIDIFY', thickness=0.006, offset=1)
    craft.settle(thing)
    p.put('apron', thing)
    p.worn.append(thing)
    p.simple([thing], 330, 'leather', p.hang(), shape=[sheet], reach=0.012)
    # Hung from the neck by a cord, knotted through its upper corners
    lie = p.over(head=False)
    way, points = [(0.100, None, -0.150), (0.098, None, -0.125), (0.088, None, -0.070), (0.074, -0.045, -0.008), (0.072, 0.012, 0.030), (0.048, 0.062, 0.030), (0.0, 0.085, 0.022)], []
    for s, half in ((1, way), (-1, way[-2::-1])):
        for x, y, z in half:
            q = Vector((s * x, p.neck.y + (y or 0), p.neck.z + z))
            if y is None: q.y = lie.ray_cast(Vector((q.x, -1, q.z)), Vector((0, 1, 0)))[0].y - 0.006
            else:
                c = Vector((0, p.neck.y + 0.015, p.neck.z - 0.13))
                out = (q - c).normalized()
                q = lie.ray_cast(c + out * 0.5, -out, 0.5)[0] + out * 0.007
            points.append(q)
    cord = craft.rope(points, 0.0052, 'apron cord', look)
    knots = [craft.move(craft.lathe([(0.0, 0.009), (0.008, 0.006), (0.010, 0.0), (0.006, -0.008), (0.0, -0.010)], 'apron knot', look, 14), at=q + Vector((0, -0.003, 0))) for q in (points[0], points[-1])]
    cord = craft.join([cord, *knots], 'apron cord')
    p.put('apron', cord)
    p.simple([cord], 90, 'leather', p.calm, reach=0.006)


def build(k=0):
    global _p
    p = _p = Somebody(MEN[k], k)
    wool = lambda name, color: M.woven(name, color, threads=700, deep=0.88)
    dye = M.woven('dyed wool', (0.80, 0.80, 0.80), threads=700, deep=0.88)
    leather = M.hide(f'leather {k}', ((0.15, 0.075, 0.035), (0.10, 0.055, 0.030), (0.20, 0.105, 0.05))[k], rough=0.6)
    hide, cord = M.hide(f'shoe {k}', (0.23, 0.115, 0.050)), M.plain('sinew', (0.42, 0.32, 0.20), 0.8)
    if k == 0:  # the mattock; an apron over a sleeveless tunic
        ochre = wool('ochre wool', (0.46, 0.33, 0.155))
        p.shirt(ochre, sleeve=0.30, slack=0.05)
        p.skirt(ochre, long=0.33, flare=0.42, folds=10)
        apron(p, M.hide('apron', (0.26, 0.145, 0.065)))
        p.belt(dye, wide=0.060, team=0.5, made_of='wool')
        gear.straw_hat(p)
        p.beard(0.060)
        gear.tool(p, 'mattock')
    elif k == 1:  # the axe; a bare back
        p.skirt(wool('sand linen', (0.46, 0.37, 0.24)), long=0.37, flare=0.44, folds=9, trim=(0.11, dye), trim_team=0.0)
        p.panel(dye, wide=0.15, long=0.27, team=0.5)
        p.belt(leather, wide=0.060)
        gear.kerchief(p, dye, team=0.5)
        gear.tool(p, 'axe', long=0.92)
    else:  # the hoe
        grey = wool('brown wool', (0.30, 0.20, 0.115))
        p.shirt(grey, sleeve=0.55, slack=0.05)
        p.skirt(grey, long=0.36, flare=0.42, folds=11)
        p.scarf(dye, team=0.5)
        p.belt(leather)
        gear.straw_hat(p, 0.210, team_band=0.0)
        gear.tool(p, 'hoe', long=1.06)
    p.hair(long=0.045, lift=0.15, count=900, few=26, triangles=360)
    p.brows()
    p.legwraps((wool('grey wool', (0.30, 0.26, 0.21)), wool('cream wraps', (0.42, 0.34, 0.23)), wool('moss wool', (0.225, 0.215, 0.095)))[k], top=(0.08, 0.13, 0.07)[k], cord=leather)
    p.shoes(hide, high=0.030, cord=cord)
    p.cuff(leather, 'R', far=0.085)
    p.finish()
    return p.body, p.rig, p.parts


def pieces(body, rig, parts, k): return _p.pieces(3700)


def actions(rig):
    import farmers
    return farmers.toil(rig)

"""
The light war chariot of the Late Bronze Age, with two horses, a driver and an archer:
  Levant  Chariot Archer: bare bent wood, rawhide and a painted apron of hide, as Syrian and Canaanite charioteers had it
  Egypt   War Chariot of the New Kingdom: shell of leather and gilt, crossed bow case and quiver, plumes, long horse cloths
References: docs/ios-port/units/Mounted.md. Choose with `choose(people)`; unit.py takes `chariot:Levant 0`.

One horse is modelled and baked; it stands there twice, the second time mirrored, so that it leads with the other leg. Both share the bones of trunk and legs, which only turn around the line across; each has a neck of its own.
The car turns on its axle as the yoke goes up and down with the horses' withers, and the pole gives between the two.
"""
import json
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Quaternion, Vector
import machine  # before mounted, which changes the bones it remembers
import archer
import craft
import horse
import horse_gaits as gaits
import horse_hair
import horse_rig
import human
import maps
import materials as M
import mounted
import rig as rigging
import saddlery
import tack
from rider import Rider
from rig import _against, _pole_angle
from wardrobe import Somebody, grasp, held, smoothly

PEOPLE = 'Levant'
COUNT, MODEL, ALSO = 1, 'Chariot Archer', []
FAR, SIDE, PICTURE, RELIEF, SCALE = 2900, 1280, 1024, 768, 1.0
SLOTS, BROADSIDE = [(0, 0, 0)], True

APART = 0.40                             # from the pole to the middle of each horse
WHEEL, TRACK = 0.46, 0.87                # radius; middle of a wheel from the pole
FLOOR, FRONT, REAR, HALF = 0.515, 1.06, 1.56, 0.50   # height of the floor; its front and rear behind the horses' middle; half its width
YOKE = -0.49                             # along the horse's trunk, by its size
AXLE = Vector((0, REAR - 0.03, WHEEL))
CREW = {'b_': ('driver', Vector((0.235, FRONT + 0.20, FLOOR + 0.02)), 0), '': ('archer', Vector((-0.235, FRONT + 0.31, FLOOR + 0.02)), -38)}  # (who, where, turned to the left)
MAN = 0.97
AWAY = Vector((-6, 0, 0))                # the car is modelled beside the horse, or each would shade and hide the other

ARMS = ('torso', 'head', 'armR', 'foreR', 'armL', 'foreL')
OF_THE_FIRST = ('neck', 'neck2', 'poll', 'ears')


def install():
    """Bones: 30 of the horses, 2 for the second one's neck, car and axle, 6 for each of the crew, string and arrow"""
    rigging.LOOSE.clear()
    rigging.BONES.clear()
    rigging.BONES.update({b: (parent, None) for b, (parent, _, _) in horse_rig.bones().items()})
    rigging.BONES.update({'b_neck': ('body', None), 'b_poll': ('b_neck', None), 'car': (None, None), 'axle': ('car', None)})
    for p in CREW: rigging.BONES.update({p + b: (p + parent if parent else 'car', None) for b, parent in zip(ARMS, (None, 'torso', 'torso', 'armR', 'torso', 'armL'))})
    rigging.BONES.update({'string': ('foreL', None), 'arrow': ('string', None)})
    mounted.materials()
    rigging.merged = machine._on_foot


install()


def choose(people):
    global PEOPLE, MODEL
    PEOPLE, MODEL = people, {'Levant': 'Chariot Archer', 'Egypt': 'War Chariot'}[people]


def _man(build, seed, scowl, people={'caucasian': 1.0}, **more):
    body, details = human.somebody(build, people, seed, scowl)
    return dict(body=body, details=details, **more)


MEN = {
    'Levant': {'driver': _man('soldier', 41, 0.30, skin='middleage_caucasian_male', tint=(0.70, 0.52, 0.39), hair=(0.040, 0.026, 0.020), iris=(0.08, 0.05, 0.03)),
               'archer': _man('lean', 52, 0.40, skin='young_caucasian_male', tint=(0.74, 0.55, 0.42), hair=(0.032, 0.022, 0.018), iris=(0.09, 0.05, 0.03))},
    'Egypt': {'driver': _man('soldier', 61, 0.20, {'caucasian': 0.55, 'african': 0.45}, skin='young_caucasian_male', tint=(0.56, 0.37, 0.26), hair=(0.020, 0.016, 0.014), iris=(0.06, 0.035, 0.02)),
              'archer': _man('lean', 72, 0.35, {'caucasian': 0.5, 'african': 0.5}, skin='young_caucasian_male2', tint=(0.50, 0.33, 0.23), hair=(0.018, 0.014, 0.012), iris=(0.06, 0.035, 0.02))},
}
HORSES = {
    'Levant': dict(coat='dark bay', build='mediterranean', white=(0, 0, 0.16, 0), blaze=0.25, mane='short', tail='long', forelock='loose', seed=11),
    'Egypt': dict(coat='chestnut', build='arabian', white=(0.12, 0, 0, 0.18), blaze=0.55, mane='hogged', tail='long', forelock=None, seed=12),
}


class Crewman(Rider):
    """Somebody who stands in the car, with the arms about as they will be most of the time: what they hold then bends little. With the clothes of riders besides those of people on foot"""
    def __init__(self, who, seed, arms):
        self.sheets, self.back, self.posed = [], [], arms
        plate = bmesh.new()
        bmesh.ops.create_grid(plate, size=0.5, matrix=Matrix.Translation((0, 0, -9)))
        nothing = craft.from_bmesh(plate, 'nothing')
        self.mount = craft.tree_of(nothing)
        bpy.data.objects.remove(nothing)
        Somebody.__init__(self, who, seed)
        self.carried = []

    def seat(self):
        for side, s in (('L', 1), ('R', -1)):
            ahead, bend, across = self.posed[side]
            human.turn(self.rig, f'upperarm01.{side}', (1, 0, 0), -ahead)
            human.turn(self.rig, f'lowerarm01.{side}', (1, 0, 0), -bend)
            human.turn(self.rig, f'lowerarm01.{side}', (0, 0, 1), -s * across)
            human.turn(self.rig, f'upperleg01.{side}', (1, 0, 0), -11)  # knees give with the floor
            human.turn(self.rig, f'lowerleg01.{side}', (1, 0, 0), 20)
            human.turn(self.rig, f'foot.{side}', (1, 0, 0), -9)
            human.turn(self.rig, f'upperleg01.{side}', (0, 1, 0), -s * 5)


# --- The car. Everything is made where it will be, beside the horse by AWAY

def _looks():
    gilt = M.metal('gilt', (0.76, 0.53, 0.20), 0.36, patina=(0.30, 0.17, 0.08), corroded=0.35)
    return dict(
        wood=M.wood('bent ash', (0.205, 0.112, 0.052), 0.50, stretch=(30, 30, 30)), pale=M.wood('spokes', (0.290, 0.170, 0.080), 0.50, stretch=(30, 30, 30)), rawhide=saddlery.leather('rawhide', (0.40, 0.285, 0.165), 0.62, 0.25),
        tyre=saddlery.leather('tyre hide', (0.120, 0.066, 0.038), 0.72, 0.3), hide=saddlery.leather('car leather', (0.24, 0.105, 0.048), 0.50), dark=saddlery.leather('case leather', (0.105, 0.050, 0.028), 0.5), bronze=M.metal('bronze', (0.56, 0.34, 0.13)), gilt=gilt,
        bone=M.plain('alabaster', (0.72, 0.66, 0.54), 0.40), dye=saddlery.painted('painted hide', (0.80, 0.80, 0.80)), cream=saddlery.painted('limed hide', (0.52, 0.43, 0.29)), red=saddlery.leather('red leather', (0.38, 0.050, 0.026), 0.46, 0.3), sewn=saddlery.thread())


def _bound(path, at, radius, look, turns=5, thick=0.0038, name='binding'):
    """Thong wound around a rod that runs along [path], at one of its places"""
    a, b = Vector(path[max(at - 1, 0)]), Vector(path[min(at + 1, len(path) - 1)])
    way, c = (b - a).normalized(), Vector(path[at])
    x = way.orthogonal().normalized()
    y = way.cross(x)
    n = turns * 12
    return craft.rope([c + way * thick * 1.9 * turns * (i / n - 0.5) + (x * math.cos(i * math.pi / 6) + y * math.sin(i * math.pi / 6)) * radius for i in range(n + 1)], thick, name, look)


def _smooth(points, steps=6):
    """A line bent like wood over steam: Catmull-Rom through [points]"""
    p = [Vector(q) for q in points]
    p = [p[0] * 2 - p[1], *p, p[-1] * 2 - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            t = i / steps
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return [*out, p[-2]]


def wheel(k, gold):
    """Six spokes, each of two halves that bend into the next at the nave; the rim in two pieces, lapped and bound; a tyre of hide. Its axle is z, its outer side up"""
    r, things = WHEEL, []
    ring = lambda a, q, z=0.0: Vector((math.cos(a) * q, math.sin(a) * q, z))
    things.append(craft.lathe([(r - 0.056, -0.016), (r - 0.050, -0.020), (r - 0.014, -0.021), (r - 0.008, -0.016), (r - 0.008, 0.016), (r - 0.014, 0.021), (r - 0.050, 0.020), (r - 0.056, 0.016), (r - 0.056, -0.016)], 'rim', k['wood'], 96))
    things.append(craft.lathe([(r - 0.012, -0.023), (r - 0.002, -0.022), (r, -0.014), (r, 0.014), (r - 0.002, 0.022), (r - 0.012, 0.023)], 'tyre', k['tyre'], 96))
    for a in (0.35, 0.35 + math.pi):
        for d in (-0.055, 0.055):
            path = [ring(a + d + e, r - 0.032) for e in (-0.02, 0, 0.02)]
            things.append(_bound(path, 1, 0.0305, k['rawhide'], 4, 0.0040, 'rim binding'))
    for i in range(6):
        a = math.pi / 3 * i + 0.1
        things.append(craft.rope([ring(a, q) for q in (0.040, 0.085, 0.14, 0.24, 0.34, r - 0.048)], [0.0270, 0.0235, 0.0180, 0.0140, 0.0125, 0.0155], 'spoke', k['pale']))
        b = a + math.pi / 3  # the half that bends over into the next spoke
        things.append(craft.rope(_smooth([ring(a + 0.06, 0.155), ring(a + 0.16, 0.100), ring((a + b) / 2, 0.068), ring(b - 0.16, 0.100), ring(b - 0.06, 0.155)], 4), [0.006 + 0.010 * math.sin(math.pi * (j + 0.5) / 17) for j in range(17)], 'web', k['gilt'] if gold else k['rawhide']))
    nave = craft.lathe([(0.0, -0.175), (0.034, -0.175), (0.040, -0.168), (0.039, -0.125), (0.047, -0.060), (0.063, -0.034), (0.063, 0.034), (0.047, 0.060), (0.039, 0.125), (0.041, 0.168), (0.036, 0.176), (0.0, 0.176)], 'nave', k['wood'], 36)
    things.append(nave)
    for z, q in ((0.150, 0.043), (0.078, 0.047), (-0.078, 0.047), (-0.150, 0.043)): things.append(craft.lathe([(q - 0.004, z - 0.011), (q, z - 0.010), (q + 0.001, z), (q, z + 0.010), (q - 0.004, z + 0.011)], 'nave band', k['gilt'] if gold else k['rawhide'], 30))
    things.append(craft.lathe([(0.0, 0.240), (0.018, 0.238), (0.023, 0.230), (0.024, 0.180), (0.0, 0.178)], 'axle end', k['bronze'] if gold else k['wood'], 20))
    things.append(craft.rope([(0, -0.045, 0.200), (0, 0.040, 0.200), (0, 0.058, 0.201)], [0.0062, 0.0062, 0.0115], 'linchpin', k['bronze']))
    return things


def _out(t):
    """Along the edge of the floor, from its left rear corner (-1) around the front to the right rear one (1): (x, y)"""
    a = t * math.pi / 2
    x = -HALF * math.copysign(abs(math.sin(a)) ** 0.78, a)
    return x, REAR - (REAR - FRONT) * abs(math.cos(a)) ** 0.62


def _rail(t):
    """Height of the rail over the floor: highest at the front, a dip, then up again over the corners behind"""
    b = abs(t)
    return 0.700 + 0.045 * smoothly(0.42, 0.0, b) + 0.020 * smoothly(0.55, 0.85, b)


def car(k, gold):
    """[(name, things, made of, triangles, weights, team)]"""
    z0, out = FLOOR, []
    edge = [Vector((*_out(t), z0)) for t in [i / 24 - 1 for i in range(49)]]
    frame = [craft.rope(edge, 0.022, 'floor frame', k['wood']), craft.rope([(-HALF - 0.01, REAR, z0), (HALF + 0.01, REAR, z0)], 0.024, 'rear bar', k['wood']),
             craft.rope([(-TRACK - 0.10, REAR - 0.03, WHEEL), (0, REAR - 0.03, WHEEL + 0.004), (TRACK + 0.10, REAR - 0.03, WHEEL)], [0.024, 0.031, 0.024], 'axle tree', k['wood'])]
    for x in (-HALF + 0.03, 0, HALF - 0.03): frame.append(_bound([(x - 0.05, REAR - 0.015, WHEEL + 0.03), (x, REAR - 0.015, WHEEL + 0.03), (x + 0.05, REAR - 0.015, WHEEL + 0.03)], 1, 0.056, k['rawhide'], 6, 0.0055, 'axle lashing'))
    # The pole: under the floor, up in a double bend before it, then straight to the yoke
    pole = _smooth([(0, REAR + 0.01, z0 - 0.045), (0, FRONT + 0.16, z0 - 0.048), (0, FRONT - 0.01, z0 - 0.018), (0, FRONT - 0.14, z0 + 0.085), (0, FRONT - 0.34, z0 + 0.195), (0, (FRONT + YOKE_AT.y) / 2 - 0.12, (z0 + 0.235 + YOKE_AT.z) / 2 + 0.01), (0, YOKE_AT.y + 0.10, YOKE_AT.z - 0.060), (0, YOKE_AT.y - 0.07, YOKE_AT.z - 0.028)])
    far = [0.036 - 0.008 * i / len(pole) for i in range(len(pole))]
    shaft = [craft.rope(pole, far, 'pole', k['wood'])]
    at = min(range(len(pole)), key=lambda i: abs(pole[i].y - (FRONT - 0.42)))
    shaft.append(_bound(pole, at, 0.037, k['rawhide'], 11, 0.0045))
    shaft += [_bound(pole, i, 0.035, k['gilt'] if gold else k['rawhide'], 4, 0.0045) for i in (at + 8, len(pole) - 4)]
    shaft.append(craft.lathe([(0.0, 0.030), (0.026, 0.026), (0.034, 0.010), (0.033, -0.020), (0.0, -0.022)], 'pole cap', k['gilt'] if gold else k['bronze'], 20))
    craft.move(shaft[-1], turn=(90, 0, 0)), craft.move(shaft[-1], at=pole[-1])
    def gives(p, w=None):
        t = smoothly(YOKE_AT.y + 0.10, FRONT - 0.30, p.y)
        return {'body': 1 - t, 'car': t} if 0.01 < t < 0.99 else {'car': 1.0} if t > 0.5 else {'body': 1.0}
    # The rail: one hoop from corner to corner, on thin uprights
    top = [Vector((*(c * (1 + 0.02 * abs(t)) for c in _out(t)), z0 + _rail(t))) for t in [i / 40 * 0.90 for i in range(-40, 41)]]
    left, right = [Vector((HALF, REAR + 0.005, z)) for z in (z0, z0 + 0.30, z0 + 0.58)], [Vector((-HALF, REAR + 0.005, z)) for z in (z0 + 0.58, z0 + 0.30, z0)]
    rail = _smooth([*left, *top[::5], *right], 5)
    hoop = [craft.rope(rail, 0.0175, 'rail', k['wood'])]
    for t in (-0.30, 0.0, 0.30):
        x, y = _out(t)
        hoop.append(craft.rope(_smooth([(x, y, z0), (x * 1.01, y - 0.012, z0 + 0.35), (x, y, z0 + _rail(t))], 5), [0.0135] * 11, 'upright', k['wood']))
        hoop.append(_bound([(x - 0.03, y, z0 + _rail(t)), (x, y, z0 + _rail(t)), (x + 0.03, y, z0 + _rail(t))], 1, 0.0195, k['rawhide'], 6, 0.0040))
    for s in (1, -1): hoop.append(craft.rope(_smooth([(s * 0.035, FRONT, z0 + _rail(0) - 0.01), (s * 0.030, FRONT - 0.20, z0 + 0.45), (s * 0.018, pole[at].y + 0.02, pole[at].z + 0.030)], 5), 0.0095, 'brace', k['wood']))
    # Floor: thongs plaited over each other
    mesh = []
    for d in (1, -1):
        for i in range(-16, 17):
            line = []
            for j in range(-20, 21):
                u, v = i * 0.045 + 0.0 * j, j * 0.035
                x, y = (u + v) * 0.7071 * d, (REAR + FRONT) / 2 + (v - u) * 0.7071
                front = next((_out(t)[1] for t in [q / 40 for q in range(41)] if -_out(t)[0] >= abs(x)), REAR)
                if abs(x) < HALF - 0.012 and front + 0.012 < y < REAR - 0.012: line.append(Vector((x, y, z0 + 0.004 + 0.0035 * d * (1 if (j + i) % 2 else -1))))
            if len(line) > 3: mesh.append(craft.rope(line, 0.0115, 'floor thong', k['rawhide'], flat=1.0))
    for t in mesh:
        for v in t.data.vertices: v.co.z = z0 + 0.004 + (v.co.z - z0 - 0.004) * 0.32
    # The skin of the car: hide or gilt leather between rail and floor, open behind
    def shell(t0, t1, low, high, look, name, off=0.020, thick=0.005, steps=40):
        b, grid = bmesh.new(), []
        for i in range(steps + 1):
            t = t0 + (t1 - t0) * i / steps
            (x, y), (x1, y1), (x2, y2) = _out(t), _out(max(-1, t - 0.01)), _out(min(1, t + 0.01))
            n = Vector((y1 - y2, x2 - x1, 0)).normalized()
            if n.dot(Vector((x, y - REAR, 0))) < 0: n.negate()
            a, e = low(t), high(t)
            grid.append([b.verts.new(Vector((x, y, z0 + a + (e - a) * j / 10)) + n * (off - 0.010 * math.sin(math.pi * j / 10))) for j in range(11)])
        for p, q in zip(grid, grid[1:]):
            for j in range(10): b.faces.new((p[j], q[j], q[j + 1], p[j + 1]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        f = b.faces[len(b.faces) // 2] if b.faces.ensure_lookup_table() is None else None
        if f.normal.dot(f.calc_center_median() - Vector((0, REAR, z0 + 0.3))) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        sheet = craft.from_bmesh(b, name, look)
        line = [[Vector(v.co) for v in row] for row in grid] if grid[0][0].is_valid else None
        rim = saddlery.border(sheet)
        craft.modify(sheet, 'SOLIDIFY', thickness=thick, offset=1)
        craft.settle(sheet)
        return sheet, rim
    skin, trim = [], []
    if gold:
        skin.append(shell(-0.86, 0.86, lambda t: -0.010, lambda t: _rail(t) - 0.005, k['gilt'], 'gilt shell'))
        for a, b in ((-0.80, -0.10), (0.10, 0.80)):
            skin.append(shell(a, b, lambda t, a=a, b=b: 0.10 + 0.24 * abs((t - (a + b) / 2) / (b - a) * 2) ** 2.6, lambda t: _rail(t) - 0.050, k['dye'], 'painted panel', off=0.0265))
    else:
        skin.append(shell(-0.93, 0.93, lambda t: -0.008, lambda t: 0.46 - 0.17 * smoothly(0.45, 0.93, abs(t)) + 0.03 * math.cos(9 * t), k['dye'], 'apron'))
    for sheet, rim in skin:
        p, n = [q for q, _ in rim], [q for _, q in rim]
        trim += saddlery.strap(p, n, 0.030 if gold else 0.034, 0.0055, 'panel edge', k['gilt'] if gold and sheet.name.startswith('painted') else k['cream'] if not gold else k['red'], closed=True, stitches=k['sewn'], seed=3)
    if gold:  # a row of bosses on the front of the shell
        for t in (-0.05, 0.05):
            x, y = _out(t)
            for j in range(6): trim.append(saddlery.rivet(Vector((x, y - 0.030, z0 + 0.09 + 0.105 * j)), Vector((0, -1, 0)), k['bronze'], 0.011))
    for group in (frame, hoop, mesh, [s for s, _ in skin], trim): out.append(group)
    return out, shaft, gives, pole


def yoke(k, gold):
    """A bar bent twice, its ends curled back, pegged and lashed onto the pole. Over each neck it carries a yoke saddle, which is harness and goes with the horse, see harness()"""
    c = YOKE_AT
    line = []
    for s in (-1, 1):
        half = _smooth([c + Vector((s * x, y, z)) for x, y, z in ((0.0, 0, 0.012), (0.12, 0, 0.045), (0.27, 0, 0.100), (APART, 0, 0.112), (0.52, 0.004, 0.070), (0.600, 0.012, 0.030), (0.655, 0.018, 0.045), (0.668, 0.022, 0.085), (0.640, 0.024, 0.112), (0.612, 0.024, 0.100))], 6)
        line = half[::-1] + half[1:] if s == -1 else line[:len(half)] + half[1:]
    n = len(line)
    bar = craft.rope(line, [0.021 - 0.011 * max(0, abs(i / (n - 1) - 0.5) * 2 - 0.55) / 0.45 for i in range(n)], 'yoke', k['wood'])
    things = [bar]
    for e, o in ((line[0], line[1]), (line[-1], line[-2])): things.append(craft.move(craft.lathe([(0.0, 0.020), (0.012, 0.014), (0.016, 0.0), (0.011, -0.014), (0.0, -0.016)], 'yoke end', k['bone'], 14), at=e))
    for d in (-0.035, 0.035): things.append(craft.rope([c + Vector((d * math.cos(a) * 0.4 + 0.045 * math.sin(a) * (1 if d > 0 else -1), 0.036 * math.cos(a), -0.012 + 0.046 * math.sin(a))) for a in [2 * math.pi * i / 20 for i in range(20)]], 0.0072, 'yoke lashing', k['rawhide'], closed=True))
    things.append(craft.move(craft.lathe([(0.0, 0.125), (0.018, 0.120), (0.024, 0.108), (0.018, 0.096), (0.011, 0.090), (0.011, 0.0), (0.0, -0.01)], 'yoke peg', k['bone'], 16), at=c + Vector((0, 0, 0.020))))
    if gold: things.append(tack.disc(c + Vector((0, -0.004, 0.205)), Vector((0, -1, 0.10)), 0.085, k['gilt'], 'sun disc', 0.12))
    return things


def harness(k, h, gold):
    """What each horse wears: {kind: (things, made of, triangles, bone, team)}, where the reins are tied, where they pass the yoke saddle, what lies on the back, its upper sides"""
    s, leather = h.size, k['red'] if gold else k['hide']
    metal = k['gilt'] if gold else k['bronze']
    head, tied = tack.bridle(h, leather, metal, 'disc', wide=0.021, sewn=k['sewn'], disc_size=0.018)
    place = tack.Head(h)
    if gold:  # blinkers, and a crown of plumes on a poll cap
        for x in (1, -1):
            b = craft.lathe([(0.0, 0.006), (0.030, 0.004), (0.044, 0.0), (0.030, 0.001), (0.0, 0.003)], 'blinker', k['gilt'], 24)
            eye = place.spot(0.365, -0.020)
            hit, n, _, _ = h.tree.ray_cast(eye + Vector((x * 0.3, 0, 0)), Vector((-x, 0, 0)))
            n = (Vector((x, 0.35, 0)) if hit is None else Vector((x, 0.45, 0.0))).normalized()
            b.data.transform(Matrix.Translation(hit + n * 0.026) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1.0, 1.15, 1, 1)))
            head.append(b)
    y = YOKE * s
    # Yoke saddle: a fork of bent wood astride the neck before the withers, on a thick pad
    row = tack._across(h, y, off=0.0)
    over = lambda most, off: [(p + n * off, n) for f, p, n in row if abs(f) < most * s]
    pad = saddlery.strap([p for p, _ in over(0.40, 0.004)], [n for _, n in over(0.40, 0.004)], 0.115 * s, 0.022, 'yoke pad', k['cream'] if gold else k['rawhide'], stitches=k['sewn'], seed=2)
    fork = over(0.33, 0.041)
    line = _smooth([p for p, _ in fork[::max(1, len(fork) // 14)]], 3)
    top = max(line, key=lambda p: p.z)
    line = [p + Vector((0, 0, 0.045 * smoothly(0.10, 0.0, abs(p.x)))) for p in line]
    top = max(line, key=lambda p: p.z)
    saddle = [craft.rope(line, [0.0125 + 0.0095 * math.sin(math.pi * (i + 0.5) / len(line)) for i in range(len(line))], 'yoke saddle', k['wood'])]
    saddle.append(craft.move(craft.lathe([(0.0, 0.105), (0.020, 0.100), (0.028, 0.086), (0.022, 0.070), (0.013, 0.062), (0.015, 0.0), (0.0, -0.005)], 'saddle knob', k['bone'], 18), at=top))
    for e in (line[0], line[-1]): saddle.append(tack.disc(e, Vector((e.x, 0, -0.02)).normalized(), 0.027 * s, metal, 'terminal', 0.45))
    rings = {}
    for x in (1, -1):
        p, n = min(((p, n) for p, n in over(0.40, 0.052)), key=lambda q: abs(q[0].x - x * 0.118 * s))
        rings['L' if x > 0 else 'R'] = p
        saddle.append(tack.ring(p, Vector((0.3 * x, 1, 0)).normalized(), 0.022, 0.0042, metal, 'rein ring'))
    band, p, n = tack.breast(h, y + 0.01, leather, wide=0.090, drop=-0.02, off=0.006, sewn=k['sewn'])
    low = tack.girth(h, h.at('foreBladeL').y + 0.14 * s, leather, wide=0.036)
    bits = [tack.disc(a + o * 0.0065, o, 0.020 * s, metal) for a, o in tack.along(p, n, (0.22, 0.36, 0.5, 0.64, 0.78))]
    front, rear = y + 0.085 * s, h.at('croup').y + (0.24 if gold else -0.02) * s
    cloth = tack.spread(h, front, rear, (lambda t: (0.52 + 0.06 * t) * s) if gold else 0.36 * s, saddlery.blanket('horse cloth', (0.80, 0.80, 0.80), 0.30), off=0.008)
    more, sheet = saddlery.finished(cloth, saddlery.blanket('horse cloth border', (0.66, 0.56, 0.36), 0.25), 0.007, 0.0060, 0.050 if gold else 0.030, (0.66, 0.56, 0.36), seed=2)
    stripes = []
    for d in ((0.44, 0.34) if gold else (0.30,)):
        for x in (1, -1):
            q = []
            for i in range(25):
                line_ = tack._across(h, front + 0.012 + (rear - front - 0.024) * i / 24, off=0.0155)
                j = min(range(len(line_)), key=lambda j: abs(line_[j][0] - x * d * s))
                q.append(line_[j][1:])
            stripes += saddlery.strap([a for a, _ in q], [b for _, b in q], 0.030, 0.0035, 'cloth stripe', k['gilt_wool'] if gold else k['border'], seed=4)
    kinds = dict(head=(head, 'leather', 480, 'poll', 1.0), cloth=([cloth, more[0], *stripes], 'wool', 360, None, 0.0), pads=([*pad, *low], 'leather', 170, None, 1.0), band=([*band, *bits], 'leather', 170, None, 1.0), saddle=(saddle, 'wood', 230, 'body', 1.0))
    return kinds, tied, rings, [cloth, *pad], [sheet], more[1:], place


def plumes(h, place):
    """Ostrich feathers on the poll: (strands for pictures, bands and backing to bake, low mesh)"""
    root = place.spot(-0.10, -0.095)
    hair, tall, cores = [], [], []
    for i, (x, back, long) in enumerate(((0.0, 0.05, 0.30), (0.055, 0.00, 0.26), (-0.055, 0.00, 0.26), (0.030, 0.13, 0.24), (-0.030, 0.13, 0.24))):
        path = [root + Vector((x * t * 1.6, back * t - 0.13 * max(0, t - 0.55) ** 1.5 * 3, long * (t - 0.42 * max(0, t - 0.6) ** 2 * 2.2))) for t in (0, 0.2, 0.4, 0.6, 0.8, 1.0)]
        lot = horse_hair.brush(path, [0.007, 0.022, 0.032, 0.038, 0.036, 0.022], ((0.74, 0.70, 0.62), (0.62, 0.55, 0.46))[i % 2], 5000, 20 + i, kind='plume', fray=0.5)
        hair.append(lot.curves())
        tall.append(lot.bands(380, 0.0095, turn=0.25))
        tall[-1]['bake only'] = True
        cores.append(craft.rope(path, [0.008, 0.020, 0.030, 0.036, 0.033, 0.010], 'plume core', None, sides=1))
    core = craft.join(cores, 'low plumes')
    under = mounted.backed(core, M.plain('plume within', (0.40, 0.36, 0.30), 0.9), 0.006)
    for t in (core, under): t.hide_render = True
    return hair, [*tall, under], core


def quiver(k, at, turn, long, wide, look, arrows, trim):
    """A case that tapers to its foot, flat on the side to the car; arrows or a bow stand out of it. Along -z from its mouth"""
    case = craft.lathe([(0.0, -long), (wide * 0.62, -long + 0.004), (wide * 0.66, -long + 0.02), (wide * 0.86, -long * 0.45), (wide, 0.0), (wide * 0.92, 0.002), (wide * 0.80, -long * 0.3), (0.0, -long * 0.32)], 'case', look, 32)
    for v in case.data.vertices: v.co.x *= 0.72
    things = [case]
    for z, q in ((-0.014, 1.03), (-0.07, 1.01), (-long * 0.45, 0.89), (-long + 0.03, 0.70)):
        ring = [Vector((wide * q * 0.72 * math.cos(a), wide * q * math.sin(a), z)) for a in [2 * math.pi * i / 28 for i in range(28)]]
        things += saddlery.strap(ring, [Vector((p.x / 0.72, p.y * 0.72, 0)).normalized() for p in ring], 0.022, 0.0042, 'case band', trim, closed=True, seed=1)
    shafts = []
    for i in range(arrows):
        a, q = i * 2.4, wide * 0.66 * math.sqrt((i + 0.5) / arrows)
        one = archer.arrow(head=None, seed=i, long=0.36)
        for t in one: craft.move(t, turn=(5 * math.sin(a), 5 * math.cos(a), 30 * i)), craft.move(t, at=(q * 0.7 * math.cos(a), q * math.sin(a), 0.15 + 0.03 * math.sin(i * 1.7)))
        shafts += one
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn[2]), 4, 'Z') @ Matrix.Rotation(math.radians(turn[1]), 4, 'Y') @ Matrix.Rotation(math.radians(turn[0]), 4, 'X')
    for t in things + shafts: t.data.transform(m)
    return things, shafts


# --- The crew

def _scales(r, hide, bronze, cord):
    """A corselet of bronze scales sewn on hide, in rows from the collar to below the belt"""
    n = len(r.low)
    vest = r.vest(hide, gap=0.020, triangles=720, name='mail', bottom=-0.10)
    low, high = r.waist.z - 0.085, r.neck.z - 0.045
    rows = [high - 0.031 * i for i in range(40) if high - 0.031 * i > low]
    r.extended(n, r.plates(vest, rows, (0.030, 0.040), bronze, cord, 'scales', overlap=0.30, side=0.168, thick=0.0016, dome=0.0016), 0.020)


def _shield(r, k, gold):
    """Egyptian: a board round at the top, straight below, covered with dappled hide. Levantine: square with a waist"""
    from wardrobe import shield_place
    tall, wide = (0.74, 0.44) if gold else (0.66, 0.42)
    b, grid = bmesh.new(), []
    for i in range(23):
        v = i / 22 * 2 - 1
        z = v * tall / 2
        half = wide / 2 * ((math.sqrt(max(0.0, 1 - ((v - 0.35) / 0.65) ** 2)) if v > 0.35 else 1 - 0.10 * (0.35 - v) ** 2) if gold else 1 - 0.14 * math.cos(v * math.pi / 2) ** 2)
        half = max(half, 0.004)
        grid.append([b.verts.new((half * u, z, 0.045 * (1 - u * u * 0.9) * (1 - 0.35 * v * v))) for u in [j / 7 - 1 for j in range(15)]])
    for p, q in zip(grid, grid[1:]):
        for j in range(14): b.faces.new((p[j], p[j + 1], q[j + 1], q[j]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if sum(f.normal.z for f in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
    face = craft.from_bmesh(b, 'shield face', k['dye'])
    rim = saddlery.border(face)
    craft.modify(face, 'SOLIDIFY', thickness=0.011, offset=-1)
    craft.settle(face)
    edge = saddlery.strap([p for p, _ in rim], [n for _, n in rim], 0.030, 0.005, 'shield rim', k['red'] if gold else k['cream'], closed=True, stitches=k['sewn'])
    boss = [tack.disc(Vector((0, 0.10 if gold else 0.0, 0.046)), Vector((0, 0, 1)), 0.055, k['bronze'], 'shield boss', 0.35)]
    if not gold: boss += [saddlery.rivet(Vector((x, y, 0.030)), Vector((0, 0, 1)), k['bronze'], 0.010) for x in (-0.12, 0.12) for y in (-0.22, 0.22)]
    # Aslant in the hand: before the crew and before their open flank, and upright although the fist hangs
    place = shield_place(r.rig, 'L') @ Matrix.Rotation(math.radians(48), 4, 'Y') @ Matrix.Rotation(math.radians(-14), 4, 'X') @ Matrix.Translation((0, -0.10, 0.052))
    for t in (face, *edge, *boss): t.data.transform(place)
    r.put('shield', face, *edge, *boss)
    r.simple([face, *edge[:1]], 280, 'leather', 'foreL', team=0.5, alone=True, reach=0.012)
    r.simple(boss[:1], 50, 'bronze', 'foreL', alone=True, reach=0.008, far=False)


def _dressed(name, k, gold):
    wool, arms = saddlery.wool, {'driver': {'L': (14, 48, 14), 'R': (14, 50, 14)}, 'archer': {'L': (20, 30, 10), 'R': (-8, 62, 24)}}[name]
    r = Crewman(MEN[PEOPLE][name], 0 if name == 'driver' else 1, arms)
    dye, linen = wool('dyed wool', (0.80, 0.80, 0.80)), wool('white linen', (0.70, 0.66, 0.57), 1300, 0.7)
    cream, ochre = wool('tunic wool', (0.56, 0.45, 0.30)), wool('ochre wool', (0.44, 0.27, 0.11))
    hide, dark = saddlery.leather('vest hide', (0.15, 0.075, 0.040), 0.6), k['dark']
    bronze, cord = k['bronze'], M.plain('scale cord', (0.30, 0.16, 0.08), 0.8)
    if gold:
        r.skirt(linen, long=0.40, flare=0.30, folds=16, trim=(0.05, dye), trim_team=0.5)
        r.panel(dye, wide=0.13, long=0.40, team=0.0)
        if name == 'archer':
            r.shirt(linen, sleeve=0.42, slack=0.02, triangles=700, loose=0.0, belted=0.0)
            _scales(r, hide, bronze, cord)
        else:
            r.strap(k['red'], 'R', wide=0.050, on='torso')
            r.strap(k['red'], 'L', wide=0.050, on='torso', off=0.014)
        r.belt(dye, wide=0.060, knot=name == 'driver', made_of='wool', team=0.5)
        r.cuff(k['gilt'], 'R', far=0.060, made_of='bronze')
        r.cuff(dark if name == 'archer' else k['gilt'], 'L', far=0.110 if name == 'archer' else 0.060, made_of='leather' if name == 'archer' else 'bronze')
        r.shoes(k['rawhide'], high=0.004)
        # Hair cut straight above the shoulders, as charioteers of the reliefs wear theirs; a band holds it
        r.hair(long=0.150 if name == 'archer' else 0.100, lift=0.03, curl=0.06, count=3600, triangles=520, few=60)
        r.mass(330 if name == 'archer' else 280, locks=22)
        r.band(linen if name == 'driver' else dye, wide=0.022, off=0.016, team=1.0 if name == 'driver' else 0.5)
    else:
        long = name == 'driver'
        r.shirt(cream if long else ochre, sleeve=0.62 if long else 0.55, slack=0.03, triangles=800, loose=0.0 if not long else None, belted=0.0 if not long else 0.024)
        r.skirt(cream if long else ochre, long=0.50 if long else 0.42, flare=0.36, folds=9, trim=(0.085, dye), trim_team=0.5 if long else 0.0)
        if not long: _scales(r, hide, bronze, cord)
        r.belt(k['hide'], wide=0.052, buckle=bronze, knot=False)
        if long: r.mantle(dye, reach=0.15, open_at=24, clasp=bronze, team=0.5)
        r.cuff(dark, 'L', far=0.110)
        r.shoes(k['hide'], high=0.020, cord=dark)
        r.hair(long=0.130, lift=0.10, curl=0.20, count=3600, triangles=520, few=60)
        r.mass(310, locks=22)
        r.beard(0.050)
        r.mass(190, locks=9, size=0.40, lift=0.002)
        r.band(dye, wide=0.024, off=0.016, team=0.0 if long else 0.5)
    r.brows()
    if name == 'archer': _bow(r)
    else: _shield(r, k, gold)
    r.finish()
    return r


def _bow(r):
    """That of archer.py: on its own two bones, see armature(). Its low mesh is a bent rod: thinned, grip and bindings would keep all corners and the limbs none"""
    first = len(r.low)
    archer.bow(r, 1)
    made, at = r.low[first], held(r.rig, 'L')
    def rod():
        piece, b, rings = made(), bmesh.new(), []
        for i in range(19):
            t = i / 9 - 1
            wide = 0.0178 * (1 - 0.50 * abs(t) ** 1.6) * (0.45 if i in (0, 18) else 1)
            c = Vector((0, archer.BRACE * abs(t) ** 1.9 * 0.93 - 0.035 * max(0, abs(t) - 0.86) / 0.14, archer.HALF * t * (1.022 - 0.03 * t * t)))
            broad = 1.15 + 0.35 * max(0, 1 - abs(abs(t) - 0.35) * 3)
            rings.append([b.verts.new(c + Vector((wide * broad * math.cos(a), wide * math.sin(a), 0))) for a in [math.pi * (j / 3 + 1 / 6) for j in range(6)]])
        for p, q in zip(rings, rings[1:]):
            for j in range(6): b.faces.new((p[j], p[(j + 1) % 6], q[(j + 1) % 6], q[j]))
        b.faces.new(rings[0][::-1]), b.faces.new(rings[-1])
        bmesh.ops.triangulate(b, faces=b.faces)
        low = craft.from_bmesh(b, 'low stave')
        low.data.transform(grasp(*at))
        for f in low.data.polygons: f.use_smooth = True
        bpy.data.objects.remove(piece.low)
        piece.low = low
        return piece
    r.low[first] = rod


def _whole(t): return {**{b: 'car' for b in ('hips', 'legR', 'legL', 'shinR', 'shinL', 'footR', 'footL', 'skirtF', 'skirtB', 'skirtR', 'skirtL')}, **t}


class Names(dict):
    """Bones of a person on foot → those of one of the crew"""
    def __init__(self, prefix):
        super().__init__({b: prefix + b for b in ARMS})
        self.update({'handR': prefix + 'foreR', 'handL': prefix + 'foreL', 'hair': prefix + 'head', 'string': 'string', 'arrow': 'arrow'})

    def __missing__(self, b): return 'car'


_made, YOKE_AT = None, Vector((0, -0.47, 1.40))


def build(k=0):
    global _made, YOKE_AT
    gold = PEOPLE == 'Egypt'
    looks = _looks()
    looks['gilt_wool'], looks['border'] = saddlery.wool('yellow wool', (0.62, 0.42, 0.12), 700), saddlery.wool('cream border', (0.62, 0.52, 0.34), 700)
    h = horse.Horse(**HORSES[PEOPLE])
    top = max((p for _, p, _ in tack._across(h, YOKE * h.size, off=0.0)), key=lambda p: p.z)
    YOKE_AT = Vector((0, top.y, top.z + 0.005))  # the bar arches up over each saddle
    kinds, tied, rings, on_back, sheets, fringe, place = harness(looks, h, gold)
    thing = machine.Thing()
    for kind, (things, *_) in kinds.items(): thing.put('tack ' + kind, *things)
    thing.put('fringe', *fringe)
    feathers = plumes(h, place) if gold else None
    if feathers: thing.put('hair', *feathers[0])
    groups, shaft, gives, _ = car(looks, gold)
    bar = yoke(looks, gold)
    turning = wheel(looks, gold)
    right, more = quiver(looks, (-HALF - 0.085, REAR + 0.02, FLOOR + 0.62), (0, 0, 0), 0.66, 0.085, looks['red'] if gold else looks['dark'], 9, looks['gilt'] if gold else looks['rawhide'])
    m = Matrix.Translation((-HALF - 0.075, REAR - 0.05, FLOOR + 0.60)) @ Matrix.Rotation(math.radians(-32), 4, 'X') @ Matrix.Translation((HALF + 0.085, -REAR - 0.02, -FLOOR - 0.62))
    for t in right + more: t.data.transform(m)
    left, spare = quiver(looks, (-HALF - 0.125, FRONT + 0.16, FLOOR + 0.66), (34, 0, 0), 0.74, 0.080, looks['dark'] if gold else looks['hide'], 0, looks['gilt'] if gold else looks['cream'])
    people = {}
    for prefix, (name, at, turned) in CREW.items():
        r = people[prefix] = _dressed(name, looks, gold)
        r.place = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turned), 4, 'Z') @ Matrix.Scale(MAN, 4) @ Matrix.Translation((0, -r.waist.y, -r.ground))
    hands = {s: people['b_'].place @ held(people['b_'].rig, s)[0] for s in 'LR'}
    reins = []
    for n, x in enumerate((APART, -APART)):  # by horse: bit, ring of the yoke saddle, hand. He holds all four in the right one, as the left has the shield
        for side in 'LR':
            s = side if x > 0 else {'L': 'R', 'R': 'L'}[side]
            flip = lambda p: Vector((x + p.x, p.y, p.z)) if x > 0 else Vector((x - p.x, p.y, p.z))
            a, b, hand = flip(tied[s]), flip(rings[s]) + Vector((0, 0, 0.0)), hands['R'] + Vector((0.006 * x / APART, 0, 0.004 * (1 if side == 'L' else -1)))
            line = [a.lerp(b, i / 8) - Vector((0, 0, 0.035 * 4 * i / 8 * (1 - i / 8))) for i in range(9)] + [b.lerp(hand, i / 8) - Vector((0, 0, 0.045 * 4 * i / 8 * (1 - i / 8))) for i in range(1, 9)]
            body = Matrix.Translation((x, 0, 0))
            for i, p in enumerate(line):  # along cheek and neck, not through them
                q = body.inverted() @ p
                near, n, _, _ = h.tree.find_nearest(q)
                if near is not None and (q - near).dot(n) < 0.018: line[i] = body @ (near + n * 0.018)
            reins.append((craft.rope(line, 0.0052, 'rein', looks['red'] if gold else looks['hide'], sides=1), 'poll' if x > 0 else 'b_poll', a, b, hand, 'b_foreR'))
    joints_ = _places(h, people)
    h.rig['joints'] = json.dumps({b: list(p) for b, p in joints_.items()})
    _made = dict(h=h, kinds=kinds, groups=groups, shaft=shaft, gives=gives, bar=bar, wheel=turning, cases=(right, more, left), people=people, reins=reins, feathers=feathers, looks=looks)
    for thing_kind, things in (('car', [t for g in groups for t in g]), ('pole', shaft), ('yoke', bar), ('wheel', turning), ('cases', [*right, *more, *left]), ('reins', [r[0] for r in reins])): thing.put(thing_kind, *things)
    for kind, things in h.parts.items(): thing.put('horse ' + kind, *things)
    for kind, things in thing.parts.items():
        for t in things:
            if t.type == 'MESH' and not kind.startswith('horse'): saddlery.boxed(t)
    for r in people.values():
        for kind, things in r.parts.items():
            for t in things:
                if t.type == 'MESH' and kind not in ('body', 'eyes'): saddlery.boxed(t)
    worn = maps.duplicate([t for things, *_ in kinds.values() for t in things if t.type == 'MESH'], 'tack')
    h.sweated(craft.tree_of(worn), h.hair['rough'])
    bpy.data.objects.remove(worn)
    _made['thing'] = thing
    return groups[0][0], None, thing.parts


def _places(h, people):
    """Where every bone begins, as the game has the whole"""
    at = {b: h.at(b) for b in horse_rig.bones()}
    for b in OF_THE_FIRST: at[b] = at[b] + Vector((APART, 0, 0))
    at['b_neck'], at['b_poll'] = h.at('neck') - Vector((APART, 0, 0)), h.at('poll') - Vector((APART, 0, 0))
    at['car'] = at['axle'] = AXLE.copy()
    for p, r in people.items():
        for b, j in {'torso': 'spine04', 'head': 'neck02', **{x + s: f'{y}.{s}' for s in 'RL' for x, y in (('arm', 'upperarm01'), ('fore', 'lowerarm01'), ('hand', 'wrist'))}}.items(): at[p + b] = r.place @ r.at(j)
    r = people['']
    _, shafted, knuckled = held(r.rig, 'L')
    at.update(string=r.place @ archer._in_bow(r.rig, (0, archer.BRACE, 0.012)), arrow=r.place @ archer._in_bow(r.rig, (archer.REST.x * 0.3, archer.BRACE, 0.016)), rest=r.place @ archer._in_bow(r.rig, archer.REST), nock=r.place @ archer._nock(r.rig))
    at['up'] = at['foreL'] + (r.place.to_3x3() @ shafted).normalized()
    return at


def joints(full=None):
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and 'joints' in o)
    at = {b: Vector(p) for b, p in json.loads(rig['joints']).items()}
    return {b: at[b] for b in rigging.BONES}


def _moved(things, by):
    for t in things: t.data.transform(Matrix.Translation(by))


def pieces(body, rig, parts, k):
    from unit import Piece
    d = _made
    h, thing = d['h'], d['thing']
    for o in bpy.data.objects:
        if o.type == 'CURVES': o.hide_render = True
    for kind in parts: parts[kind] = [t for t in parts[kind] if t.type == 'MESH']
    for r in d['people'].values():
        for kind in r.parts: r.parts[kind] = [t for t in r.parts[kind] if t.type == 'MESH']
    saddlery.coarser([t for things in [*parts.values(), *(x for r in d['people'].values() for x in r.parts.values())] for t in things])
    # The horse and its harness, twice
    on, out = mounted.coat_weights(h.body), []
    first, second = Matrix.Translation((APART, 0, 0)), Matrix.Translation((-APART, 0, 0)) @ Matrix.Diagonal((-1, 1, 1, 1))
    def of(weights, place, other):
        back = place.inverted()
        def there(p, w=None):
            found = {weights: 1.0} if isinstance(weights, str) else (weights or on)(back @ p, w)
            if not other: return found
            out_ = {}
            for b, x in found.items():
                for c, y in {'neck': (('b_neck', 1),), 'neck2': (('b_neck', 0.5), ('b_poll', 0.5)), 'poll': (('b_poll', 1),), 'ears': (('b_poll', 1),)}.get(b, ((b, 1),)): out_[c] = out_.get(c, 0) + x * y
            return out_
        return there
    def twice(p):
        p.copies = [(first, of(p.on, first, False)), (second, of(p.on, second, True))]
        return p
    for p in mounted.pieces(h, body=4700, mane=420, tail=380): out.append(twice(p))
    for kind, (things, made_of, triangles, bone, team) in d['kinds'].items():
        solid = [t for t in things if not t.name.startswith(('rivet', 'hole', 'keeper', 'buckle tongue')) and 'stitches' not in t.name]
        out.append(twice(Piece(maps.thin(maps.duplicate(solid, 'low ' + kind), triangles), things, made_of, bone, team=team, reach=0.012)))
    if d['feathers']: out.append(twice(Piece(maps.thin(d['feathers'][2], 300), d['feathers'][1], 'fur', 'poll', reach=0.045)))
    # The car stands beside the horse while pictures are taken, and then behind it
    frame, hoop, mesh, skin, trim = d['groups']
    right, more, left = d['cases']
    def put(things, triangles, made_of, bone, team=1.0, copies=None, shape=None, **how):
        low = maps.thin(maps.duplicate([t for t in shape or things if 'stitches' not in t.name], 'low ' + things[0].name), triangles) if not callable(triangles) else triangles()
        out.append(Piece(low, things, made_of, bone, team=team, copies=copies or [(Matrix.Translation(-AWAY), bone)], **how))
    back = Matrix.Translation(-AWAY)
    bent = lambda p, w=None: d['gives'](p)
    every = [t for group in (frame, hoop, mesh, skin, trim, d['shaft'], d['bar'], right, more, left, d['wheel'], [r[0] for r in d['reins']]) for t in group]
    _moved(every, AWAY)
    put(frame, 420, 'wood', 'car', reach=0.010)
    put(hoop, 760, 'wood', 'car', reach=0.008)
    def floor():
        b = bmesh.new()
        line = [b.verts.new(Vector((*_out(i / 9 - 1), FLOOR + 0.008)) + AWAY) for i in range(19)]
        b.faces.new(line)
        bmesh.ops.triangulate(b, faces=b.faces)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if sum(f.normal.z for f in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        return craft.from_bmesh(b, 'low floor')
    put(mesh, floor, 'leather', 'car', reach=0.020)
    put(skin[:1], 300, 'bronze' if PEOPLE == 'Egypt' else 'leather', 'car', team=1.0 if PEOPLE == 'Egypt' else 0.5, reach=0.012)
    if skin[1:]: put(skin[1:], 260, 'leather', 'car', team=0.0, reach=0.010)
    put(trim, 340, 'leather', 'car', reach=0.008, far=False)
    put(d['shaft'], 300, 'wood', bent, copies=[(back, bent)], reach=0.010)
    put(d['bar'], 420, 'wood', 'body', reach=0.008)
    put(right, 220, 'leather', 'car', reach=0.008)
    put([t for t in more if t.name.startswith('shaft')], 90, 'wood', 'car', reach=0.006, far=False)
    put([t for t in more if not t.name.startswith('shaft')], 300, 'linen', 'car', reach=0.006)
    put(left, 200, 'leather', 'car', reach=0.008)
    # Wheels: modelled lying on their side
    _moved(d['wheel'], -AWAY * 2)
    rolled = lambda s: Matrix.Translation((s * TRACK, AXLE.y, AXLE.z)) @ Matrix.Rotation(s * math.pi / 2, 4, 'Y') @ Matrix.Translation(AWAY)
    put(d['wheel'], 980, 'wood', 'axle', copies=[(rolled(1), 'axle'), (rolled(-1), 'axle')], reach=0.009)
    for t, poll, a, b, hand, fore in d['reins']:
        def taut(p, w=None, poll=poll, a=a, b=b, hand=hand, fore=fore):
            if p.y < b.y:
                x = max(0.0, min(1.0, (p - a).dot(b - a) / (b - a).length_squared))
                return {poll: 1 - x, 'body': x} if 0.02 < x < 0.98 else {'body': 1.0} if x > 0.5 else {poll: 1.0}
            x = max(0.0, min(1.0, (p - b).dot(hand - b) / (hand - b).length_squared))
            return {'body': 1 - x, fore: x} if 0.02 < x < 0.98 else {fore: 1.0} if x > 0.5 else {'body': 1.0}
        put([t], 70, 'leather', taut, copies=[(back, taut)], alone=True, reach=0.006, far=False)
    for p in out:
        if maps.count(p.low) > 40: maps.charts(p.low)
    for prefix, r in d['people'].items():
        group = machine.crewman(thing, r, r.place, Names(prefix), 4400 if prefix else 4800, kept=('low stave', 'low hair', 'low beard'))
        for p in group:
            if not p.hair and maps.count(p.low) > 40: maps.charts(p.low)
        face, hands = r.head.z - 0.03, [Vector((5.0 * thing.crew, 0, 0)) + r.at('finger3-1.' + s) for s in 'RL']
        group[0].small = lambda c, face=face, hands=hands: 2.0 if c.z > face else 1.3 if min((c - h).length for h in hands) < 0.12 else 1.0
        out += group
    for p in out:
        share = SHARES.get(p.low.name.split('.')[0][4:])
        if share: p.small = share
    poll = d['h'].at('poll')
    out[[p.low.name.split('.')[0] for p in out].index('low horse')].small = lambda c: 1.35 if c.y < poll.y + 0.08 and c.z > poll.z - 0.45 else 1.0
    return out


# How much larger than the rest something is on the pictures: what one looks at, and what one hardly sees
SHARES = {'mail': 1.5, 'shield face': 1.3, 'shield boss': 1.3, 'plumes': 1.3, 'head': 1.25, 'eyes': 2.2, 'horse eyes': 2.2, 'band': 1.3, 'hair': 1.5, 'beard': 1.8, 'floor': 0.5, 'floor frame': 0.6, 'pole': 0.7, 'gilt shell': 0.85, 'rim': 0.9, 'case': 0.8, 'string': 0.5, 'rein': 0.6}


# --- How they move

def armature(full=None):
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and 'joints' in o)
    at = {b: Vector(p) for b, p in json.loads(rig['joints']).items()}
    men = sorted((o for o in bpy.data.objects if o.type == 'ARMATURE' and o.name.startswith('man')), key=lambda o: o.name)
    rig['thumbs'] = json.dumps({p: list(Matrix.Rotation(math.radians(CREW[p][2]), 3, 'Z') @ held(man, 'L')[1]) for p, man in zip(CREW, men)})  # which way what they hold in the left hand points
    for o in [o for o in bpy.data.objects if o.type == 'MESH' or o.type == 'CURVES']: bpy.data.objects.remove(o)
    rig.name = 'rig'
    for b in rig.data.bones: b.inherit_scale = 'FULL'
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bones = rig.data.edit_bones
    for b in OF_THE_FIRST: bones[b].head, bones[b].tail = bones[b].head + Vector((APART, 0, 0)), bones[b].tail + Vector((APART, 0, 0))
    def new(name, head, tail, parent=None, deform=True):
        e = bones.new(name)
        e.head, e.tail, e.use_deform = head, tail, deform
        if parent: e.parent = bones[parent]
        return e
    new('b_neck', at['b_neck'], at['b_poll'], 'body')
    new('b_poll', at['b_poll'], at['b_poll'] + (bones['poll'].tail - bones['poll'].head), 'b_neck')
    for b in ('b_neck', 'b_poll'): bones[b].align_roll(Vector((1, 0, 0)))
    new('car', at['car'], at['car'] + Vector((0, -0.5, 0)))
    new('axle', at['axle'], at['axle'] + Vector((0.3, 0, 0)), 'car')
    for p in CREW:
        for b, parent in zip(ARMS, (None, 'torso', 'torso', 'armR', 'torso', 'armL')):
            end = {'torso': 'head', 'armR': 'foreR', 'armL': 'foreL', 'foreR': 'handR', 'foreL': 'handL'}.get(b)
            new(p + b, at[p + b], at[p + end] if end else at[p + b] + Vector((0, 0, 0.2)), p + parent if parent else 'car')
        for s, x in (('L', 1), ('R', -1)):
            new(f'{p}hand.ik.{s}', at[f'{p}hand{s}'], at[f'{p}hand{s}'] + Vector((0, 0, 0.08)), 'car', False)
            new(f'{p}elbow.{s}', at[f'{p}fore{s}'] + Vector((0.1 * x, 0.40, -0.1)), at[f'{p}fore{s}'] + Vector((0.1 * x, 0.40, -0.02)), 'car', False)
    new('string', at['string'], at['string'] + Vector((0, 0, 0.09)), 'foreL')
    new('arrow', at['arrow'], at['rest'], 'string')
    new('nock', at['nock'], at['nock'] + Vector((0, 0, 0.05)), 'foreR', False)
    new('rest', at['rest'], at['rest'] + Vector((0, 0, 0.05)), 'foreL', False)
    new('spent', Vector((0, -3, -9)), Vector((0, -3, -8.9)), None, False)
    bpy.ops.object.mode_set(mode='POSE')
    for p in CREW:
        for s in 'LR':
            c = rig.pose.bones[f'{p}fore{s}'].constraints.new('IK')
            c.target, c.subtarget, c.pole_target, c.pole_subtarget, c.chain_count = rig, f'{p}hand.ik.{s}', rig, f'{p}elbow.{s}', 2
            c.pole_angle = _pole_angle(rig, f'{p}arm{s}', f'{p}fore{s}', f'{p}elbow.{s}')
    for bone, name, kind, target, influence in (('string', 'drawn', 'COPY_LOCATION', 'nock', 0), ('arrow', 'aimed', 'DAMPED_TRACK', 'rest', 1), ('arrow', 'hidden', 'COPY_LOCATION', 'spent', 1)):
        c = rig.pose.bones[bone].constraints.new(kind)
        c.name, c.target, c.subtarget, c.influence = name, rig, target, influence
        if kind == 'DAMPED_TRACK': c.track_axis = 'TRACK_Y'
    for b in rig.pose.bones: b.rotation_mode = 'QUATERNION'
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    return rig


class Poser(rigging.Poser):
    """Horses, car and crew. Places of the crew's hands: (aside, up, ahead) in metres from where each stands on the floor of the car"""
    def __init__(self, rig, grips=None):
        self.rig, self.p, self.wrists, self.short, self.rolled = rig, rig.pose.bones, {}, {}, {}
        self.horse = horse_rig.Poser(rig)
        self.size = rig.get('size', 1.0)
        self.pulls = {'string': ('string', 'drawn', 0.0), 'shot': ('arrow', 'hidden', 1.0)}
        self.thumb = {p: Vector(v).normalized() for p, v in json.loads(rig['thumbs']).items()}  # bow and shield, at rest

    CARRIES = {p: 'car' for p in CREW}       # the bone each of the crew is on
    STANDS = {p: c[1] for p, c in CREW.items()}  # what places of their hands count from
    CONTROLS = ('b_neck', 'b_poll', 'car', 'axle', *(p + b for p in CREW for b in ('torso', 'head', 'hand.ik.L', 'hand.ik.R', 'elbow.L', 'elbow.R')))

    def whole(self, bone): return self._whole(bone)

    def second(self, neck=0.0, poll=0.0, left=0.0):
        """The head of the other horse"""
        self._turned('b_neck', neck, left, 0)
        self._turned('b_poll', poll, left * 0.4, 0)

    def ride(self, pitch=0.0, up=0.0, roll=0.0, turned=0.0):
        """The car goes with the yoke; [pitch], [up], [roll]: on top of that"""
        bpy.context.view_layer.update()
        m = self.p['body'].matrix @ self.rig.data.bones['body'].matrix_local.inverted()
        reach = AXLE.y - YOKE * self.size
        rise = (m @ Vector((0, YOKE * self.size, 1.3))).z - 1.3
        self._turned('car', pitch - math.degrees(math.asin(max(-1, min(1, rise / reach)))), 0, roll)
        self.p['car'].location = self.rig.data.bones['car'].matrix_local.to_3x3().inverted() @ Vector((0, 0, up))
        self._turned('axle', turned, 0, 0)

    def crew(self, who, lean=0.0, twist=0.0, tilt=0.0, look=(0, 0, 0)):
        self._turned(who + 'torso', lean, twist, tilt)
        self._turned(who + 'head', *look)

    def reach(self, who, side, at, pole, upright=None):
        """[upright]: the elbow goes around the line from shoulder to hand, no further than it must, until what is held points that way"""
        s = self.STANDS[who]
        spot = Vector((s.x + at[0], s.y - at[2], s.z + at[1]))
        def put(name, where):
            rest = self.rig.data.bones[name].matrix_local
            self.p[name].matrix_basis = rest.inverted() @ Matrix.Translation(where) @ rest.to_3x3().to_4x4()
        put(f'{who}hand.ik.{side}', spot)
        far = Vector((pole[0], -pole[2], pole[1]))
        put(f'{who}elbow.{side}', spot + far)
        if upright is None: return
        want, best = Vector((upright[0], -upright[2], upright[1])).normalized(), None
        bpy.context.view_layer.update()
        line = (spot - self.p[f'{who}arm{side}'].head).normalized()
        for degrees in range(-90, 91, 6):
            put(f'{who}elbow.{side}', spot + Matrix.Rotation(math.radians(degrees), 3, line) @ far)
            bpy.context.view_layer.update()
            now = self._whole(self.CARRIES[who]).inverted() @ self._whole(f'{who}fore{side}') @ self.thumb[who]
            cost = math.degrees(now.angle(want)) + 0.05 * abs(degrees)
            if best is None or cost < best[0]: best = (cost, degrees)
        if best[0] > 16: print(f'what the {CREW[who][0] if who in CREW else who} holds leans {best[0]:.0f} degrees')
        put(f'{who}elbow.{side}', spot + Matrix.Rotation(math.radians(best[1]), 3, line) @ far)

    def key(self, frame, late={}):
        for c in self.CONTROLS:
            at = frame + late.get(c, 0)
            self.p[c].keyframe_insert('location', frame=at)
            self.p[c].keyframe_insert('rotation_quaternion', frame=at)
        self.horse.key(frame)
        for bone, constraint, _ in self.pulls.values(): self.p[bone].constraints[constraint].keyframe_insert('influence', frame=frame)


def sampled(rig, act, fps=30, step=2):
    """As in mounted.py. What both horses hang on turns only around the line across, as it would throw one up and the other down"""
    scene, axes = bpy.context.scene, mounted.AXES
    rig.animation_data.action = act
    if hasattr(rig.animation_data, 'action_slot') and act.slots: rig.animation_data.action_slot = act.slots[0]
    last = act['seconds'] * fps
    frames = [last * i / 24 for i in range(25)] if act.name.startswith('gait') else [*range(0, round(last), step), last]
    both = [b for b in horse_rig.bones() if b not in OF_THE_FIRST]
    out = []
    for frame in frames:
        scene.frame_set(int(frame), subframe=frame % 1)
        bpy.context.view_layer.update()
        row = {}
        for b, (parent, _) in rigging.BONES.items():
            if parent: local, moved = _against(rig, b, parent)
            else:
                local = rigging.action.poser._whole(b)
                moved = rig.pose.bones[b].matrix.translation - rig.data.bones[b].head_local
            q = (axes @ local @ axes.transposed()).to_quaternion()
            if b in both:
                q = Quaternion((q.w, q.x, 0, 0))
                q.normalize()
            row[b] = ((q.x, q.y, q.z, q.w), tuple(axes @ moved) if b in ('body', 'car', 'string', 'arrow') else None)
        out.append((frame / fps, row))
    return out


# Hands of the driver over the rail, those of the archer as he waits: the bow low before him, an arrow on its string
def _drive(p, give=0.0, lean=0.0, look=(0, 0, 0), up=0.0):
    p.crew('b_', lean=4 + lean, look=(look[0] - lean * 0.6, look[1], look[2]))
    p.reach('b_', 'L', (0.215, 1.065 + up, 0.350 - give), (0.30, -0.50, -0.40), upright=(-0.06, 1, 0.16))  # the shield before hip and flank
    p.reach('b_', 'R', (-0.085, 1.045 + up, 0.395 - give), (-0.50, -0.45, -0.40))


def _wait(p, lean=0.0, twist=0.0, look=(0, 30, 0), up=0.0, drawn=True):
    p.crew('', lean=3 + lean, twist=twist, look=(look[0] - lean * 0.5, look[1], look[2]))
    p.reach('', 'L', (0.030, 1.160 + up, 0.430), (0.55, -0.45, -0.25), upright=(0.45, 0.90, 0.05))
    p.reach('', 'R', (-0.165, 1.175 + up, 0.215), (-0.60, -0.30, -0.15))
    p.pull('string', 1.0 if drawn else 0.0), p.pull('shot', 0.0 if drawn else 1.0)


def _stand(p, nod=0.0, look=0.0, ears=0.0, other=(0, 0, 0), swish=0.0, breath=0.0):
    """Both stand; [other]: how the second one holds neck and head, and where it looks"""
    mounted.stand(p, nod=nod, look=look, ears=ears, rest=None)
    p.horse.turn('tail', down=4 + 0.2 * abs(swish))
    p.horse.turn('tail2', down=2 + 0.5 * swish)
    p.second(3 + other[0], 4 + other[1], other[2])


def _idle():
    def one(t=0, **how):
        horse_, driver, man = ({k: v for k, v in how.items() if k in keys} for keys in (('nod', 'look', 'ears', 'other', 'swish'), ('give', 'seen', 'rein'), ('man', 'eyes', 'turned', 'bow')))
        def pose(p):
            _stand(p, **horse_)
            p.ride()
            _drive(p, driver.get('give', 0), 0.8 * t, (0, driver.get('seen', 0), 0), driver.get('rein', 0))
            _wait(p, 0.8 * t, man.get('turned', 0), (0, man.get('eyes', 34), 0), man.get('bow', 0))
        return pose
    return 9.0, [(0.0, one()), (1.1, one(1, nod=4, ears=-12, swish=12, other=(2, 2, 0))), (2.0, one(nod=10, look=7, other=(-4, 3, -6), eyes=10, seen=-14)), (3.0, one(1, nod=13, look=9, ears=6, other=(-10, 8, -8), swish=-10, eyes=4, turned=8, seen=-16)),
                 (3.7, one(nod=-6, ears=-16, other=(6, -4, 3), give=0.05, rein=0.03, eyes=30)), (4.4, one(nod=2, other=(12, 2, 4), give=0.02, eyes=44)), (5.6, one(1, nod=5, look=-5, other=(16, 4, 5), swish=14, eyes=58, turned=-6, seen=18, bow=0.03)),
                 (6.8, one(nod=3, look=-4, ears=8, other=(5, 2, 0), eyes=52, turned=-5, seen=10)), (8.0, one(1, other=(1, 0, 0), eyes=36)), (9.0, one())]


def _going(rig, gait, name):
    g, keys = gaits.GAITS[gait], 24
    hard = {'walk': 0.35, 'trot': 0.8, 'canter': 1.0, 'gallop': 1.4}[gait]
    def key(i):
        def pose(p):
            t, a = i / keys, 2 * math.pi * i / keys
            b = gaits.pose(p.horse, gait, t)
            low, chin = gaits.NECK[gait]
            late = gaits.trunk(gait, (t - 0.06) % 1.0)
            p.second(low * 0.8 + late['nod'] * 0.85, chin + late['head'] + 0.2 * late['nod'], 0)
            rattle = hard * (0.55 * math.sin(3 * a) + 0.35 * math.sin(7 * a + 1))
            p.ride(0.45 * rattle, 0.004 * abs(rattle), 0.5 * rattle, turned=-60 * round(g['stride'] * p.size / (WHEEL * math.pi / 3)) * t)
            sway = hard * math.sin(2 * a + 0.5)
            _drive(p, 0.020 * sway, 3.0 * hard + 1.6 * sway, (0, 0, 0), 0.006 * sway)
            _wait(p, 3.5 * hard - 1.8 * sway, 2 * sway, (0, 34, 0), 0.010 * sway)
        return pose
    return mounted.action(rig, name, g['seconds'], [(g['seconds'] * i / keys, key(i)) for i in range(keys + 1)], late={})


def _shot():
    """He raises the bow over the rail, draws to the corner of his jaw, holds for a breath and looses; the horses throw up their heads, the driver holds them"""
    line = 0.060
    def steady(p, toss=0.0, give=0.0):
        _stand(p, nod=-9 * toss, ears=-14 - 10 * toss, other=(-7 * toss, 3 * toss, 0))
        p.ride()
        _drive(p, give, -2 * give / 0.05)
    def bow(p, up=1.490, ahead=0.712): p.reach('', 'L', (line, up, ahead), (0.60, -0.55, -0.10), upright=(-0.10, 1, 0.02))
    def raised(p):
        steady(p, 0.2)
        p.crew('', lean=1, twist=-16, look=(0, 54, -2))
        bow(p, 1.440, 0.670)
        p.reach('', 'R', (line - 0.060, 1.420, 0.300), (-0.62, -0.10, -0.30))
        p.pull('string', 1.0), p.pull('shot', 0.0)
    def full(p, more=0.0):
        steady(p, 0.3, 0.02)
        p.crew('', lean=-1, twist=-32 - 2 * more, look=(1, 70, -6))
        bow(p)
        p.reach('', 'R', (line - 0.050, 1.497, 0.020 - 0.012 * more), (-0.30, 0.06, -0.55))
        p.pull('string', 1.0), p.pull('shot', 0.0)
    def loosed(p, late=0.0):
        steady(p, 0.8 + 0.2 * late, 0.05)
        p.crew('', lean=-2, twist=-38, look=(1, 74, -5))
        bow(p, 1.478 - 0.05 * late, 0.712 - 0.03 * late)
        p.reach('', 'R', (line - 0.080 - 0.03 * late, 1.510 - 0.03 * late, -0.085 - 0.04 * late), (-0.30, 0.0, -0.50))
        p.pull('string', 0.0), p.pull('shot', 1.0)
    def reaching(p):  # down to the quiver at his side
        steady(p, 0.4, 0.02)
        p.crew('', lean=6, twist=-20, tilt=-6, look=(10, 30, -4))
        bow(p, 1.250, 0.50)
        p.reach('', 'R', (-0.360, 1.060, -0.060), (-0.45, 0.10, -0.50))
        p.pull('string', 0.0), p.pull('shot', 1.0)
    def waiting(p):
        steady(p)
        _wait(p)
    return 0.9, [(0.0, waiting), (0.14, raised), (0.32, full), (0.46, lambda p: full(p, 1.0)), (0.5, lambda p: full(p, 1.0)), (0.5333, loosed), (0.62, lambda p: loosed(p, 1.0)), (0.74, reaching), (0.9, waiting)]


def _flinch():
    def pose(k):
        def set_(p):
            _stand(p, nod=-22 * k, ears=-30 * k, other=(-16 * k, 8 * k, -6 * k), swish=20 * k)
            p.horse.shift(up=-0.03 * k, ahead=-0.05 * k)
            p.horse.turn('body', down=-3.5 * k)
            p.ride(1.5 * k, 0.01 * k, 3 * k)
            _drive(p, 0.10 * k, -12 * k, (10 * k, 0, 0), 0.05 * k)
            _wait(p, -14 * k, 12 * k, (12 * k, 30 - 20 * k, 0), 0.06 * k, drawn=k < 0.1)
        return set_
    return 0.5, [(0.0, pose(0)), (0.12, pose(1)), (0.28, pose(0.45)), (0.5, pose(0))]


def _fall():
    """The team goes down on its knees and then on its belly, the yoke with it; the car tips forward and throws the crew over the rail"""
    def pose(down, pitch, nod, fold, hind, lean, limp, ahead=0.0, tip=0.0):
        def set_(p):
            h = p.horse
            h.shift(up=-down, ahead=ahead)
            h.turn('body', down=pitch)
            h.turn('croup', down=-pitch * 0.6)
            h.turn('neck', down=nod * 0.5)
            h.turn('neck2', down=nod * 0.5)
            h.turn('poll', down=12 * limp)
            h.turn('tail', down=8 + 8 * limp)
            p.second(nod * 0.9 + 6 * limp, 16 * limp, -14 * limp)
            for leg, k in (('fore', fold), ('hind', hind)):
                for side, s in (('L', 1), ('R', -1)):
                    h.leg(leg, side, ahead=((0.16 if leg == 'fore' else 0.34) * k / 90 + ahead * 0.6), up=(0.09 if leg == 'fore' else 0.03) * k / 90, hoof=k * (1.0 if leg == 'fore' else 0.15), pastern=k * (0.9 if leg == 'fore' else 0.3), cannon=k * (0.95 if leg == 'fore' else -0.55))
            p.ride(tip * 0.4, 0, 5 * limp)
            _drive(p, -0.10 * limp, lean, (14 * limp, 12 * limp, 0), -0.30 * limp)
            p.crew('', lean=lean * 1.05, twist=10 * limp, tilt=-8 * limp, look=(16 * limp, 20, 0))
            p.reach('', 'L', (0.03 + 0.10 * limp, 1.16 - 0.45 * limp, 0.43 + 0.20 * limp), (0.55, -0.45, -0.25))
            p.reach('', 'R', (-0.165 - 0.12 * limp, 1.175 - 0.45 * limp, 0.215 + 0.28 * limp), (-0.60, -0.30, -0.15))
            p.pull('string', 1.0 if limp < 0.1 else 0.0), p.pull('shot', 0.0 if limp < 0.1 else 1.0)
        return set_
    return 1.2, [(0.0, pose(0, 0, 0, 0, 0, 0, 0)), (0.16, pose(0.02, -5, -20, 10, 4, -12, 0.2)), (0.45, pose(0.30, 12, 14, 84, 20, 26, 0.5, 0.08, 4)), (0.75, pose(0.56, 10, 22, 92, 62, 48, 0.8, 0.14, 8)), (0.98, pose(0.72, 3, 26, 92, 90, 62, 1.0, 0.16, 8)), (1.2, pose(0.73, 2, 28, 92, 92, 60, 1.0, 0.16, 8))]


def actions(rig):
    out = {}
    slow = {'head': -2, 'b_head': -2, 'torso': 1, 'b_torso': 1}
    seconds, keys = _idle()
    out['idle'] = mounted.action(rig, 'idle', seconds, keys, late=slow)
    for gait, name in (('walk', 'gait0'), ('trot', 'gait1'), ('canter', 'gait2'), ('gallop', 'gait3')): out[name] = _going(rig, gait, name)
    out['walk'] = _going(rig, 'trot', 'walk')
    seconds, keys = _shot()
    out['attack'] = mounted.action(rig, 'attack', seconds, keys)
    seconds, keys = _flinch()
    out['hit'] = mounted.action(rig, 'hit', seconds, keys)
    seconds, keys = _fall()
    out['die'] = mounted.action(rig, 'die', seconds, keys, cyclic=False)
    return out


if __name__ == '__main__':
    # For pictures: everything at its place, all hair grown, both horses
    S, people = sys.argv[1], sys.argv[2]
    choose(people)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build(0)
    d = _made
    d['h'].grow(int(sys.argv[3]) if len(sys.argv) > 3 else 700000)
    both = [*d['h'].things(), *(t for things, *_ in d['kinds'].values() for t in things), *(d['feathers'][0] if d['feathers'] else ()), *d['thing'].parts.get('fringe', ())]
    for t in both:
        twin = bpy.data.objects.new(t.name + ' twin', t.data)
        bpy.context.scene.collection.objects.link(twin)
        twin.matrix_world = Matrix.Translation((-APART, 0, 0)) @ Matrix.Diagonal((-1, 1, 1, 1))
        t.matrix_world = Matrix.Translation((APART, 0, 0))
    for s in (1, -1):
        m = Matrix.Translation((s * TRACK, AXLE.y, AXLE.z)) @ Matrix.Rotation(s * math.pi / 2, 4, 'Y')
        for t in d['wheel']:
            one = t if s > 0 else bpy.data.objects.new(t.name + ' other', t.data)
            if s < 0: bpy.context.scene.collection.objects.link(one)
            one.matrix_world = m
    for r in d['people'].values():
        for t in {t for things in r.parts.values() for t in things}: t.matrix_world = r.place
    for o in bpy.data.objects:
        if o.type == 'MESH' and (o.name.split('.')[0].endswith(('sheet', 'locks', 'core', 'within', 'backing')) or o.get('bake only')): o.hide_render = True
    bpy.ops.wm.save_as_mainfile(filepath=f'{S}/work/ch-{people}.blend')

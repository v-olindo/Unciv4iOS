"""
Catapult: the one-armed onager, which the Romans called wild ass for its kick. An arm in a skein of twisted sinew between two great beams of oak; it is wound down with a winch and flies up
against a cushion of chaff. Two men serve it, and push it when it has to go somewhere. Lengths are those of the game. References: docs/ios-port/Unit-models.md.
"""
import math
import os
import random
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import bmesh
from mathutils import Matrix, Vector
import craft
import gear
import human
import machine
import materials as M
from machine import at
from wardrobe import Somebody

MAN, ASIDE, BEHIND = 0.92, 0.30, -1.30   # size of the men, and where the two stand
PIVOT, WHEEL, AXLES = (0, 0.47, 0.20), 0.235, (0.50, -0.50)
BAR = (0.86, -0.985)                     # height and place of what they push


def _joints(x):
    """Of a man of 1.75 m who stands with hanging arms, (aside, up, ahead); the same for everybody, see machine.crewman"""
    j = {'torso': (0, 1.02, -0.02), 'head': (0, 1.50, 0.00), 'armR': (-0.175, 1.43, -0.02), 'foreR': (-0.285, 1.17, -0.03), 'wristR': (-0.385, 0.945, 0.03)}
    j.update({k[:-1] + 'L': (-a, b, c) for k, (a, b, c) in list(j.items()) if k.endswith('R')})
    return {b: (x + p[0] * MAN, p[1] * MAN, BEHIND + p[2] * MAN) for b, p in j.items()}


def _bones():
    a, b = _joints(-ASIDE), _joints(ASIDE)
    out = {'frame': (None, (0, 0.30, 0)), 'axleF': ('frame', (0, WHEEL, AXLES[0])), 'axleB': ('frame', (0, WHEEL, AXLES[1])), 'arm': ('frame', PIVOT), 'shot': ('arm', (0, 0.72, -0.70)),
           'hips': ('frame', (0, 0.95 * MAN, BEHIND))}
    for s, k in (('R', -1), ('L', 1)):
        out['leg' + s] = ('hips', (k * 0.10 * MAN, 0.90 * MAN, BEHIND))
        out['shin' + s] = ('leg' + s, (k * 0.11 * MAN, 0.49 * MAN, BEHIND + 0.01))
    for pre, j in (('', a), ('b_', b)):
        out[pre + 'torso'] = ('hips', j['torso'])
        out[pre + 'head'] = (pre + 'torso', j['head'])
        for s in 'RL':
            out[pre + 'arm' + s] = (pre + 'torso', j['arm' + s], j['fore' + s])
            out[pre + 'fore' + s] = (pre + 'arm' + s, j['fore' + s], j['wrist' + s])
    return out


RIGID = _bones()
REACHING = {f'{pre}fore{s}': (f'{pre}arm{s}', (k * 0.30, -0.25, -0.45)) for pre in ('', 'b_') for s, k in (('R', -1), ('L', 1))}
BROADSIDE, SCALE, FAR, SIDE, PICTURE, RELIEF = True, 1.0, 3900, 1280, 1024, 768
FRAME = {'at': (0, 0.15, 0.72), 'tall': 2.55, 'yaw': 42, 'size': (620, 620)}  # for proof.py
COUNT, MODEL, ALSO, SLOTS, LARGER = 1, 'Catapult', [], [(0, 0, 0)], {'skin': 1.4}


def _block(x, y, z, size, look, name, bevel=0.007, turn=(0, 0, 0), seed=0):
    """A squared timber, its edges broken by use. [size]: aside, up, ahead"""
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    bmesh.ops.subdivide_edges(b, edges=b.edges, cuts=3, use_grid_fill=True)
    for v in b.verts: v.co = Vector((v.co.x * size[0], -v.co.y * size[2], v.co.z * size[1]))
    out = craft.from_bmesh(b, name, look)
    craft.modify(out, 'BEVEL', width=bevel, segments=3, limit_method='ANGLE')
    craft.modify(out, 'SUBSURF', levels=2, subdivision_type='SIMPLE')
    craft.settle(out)
    craft.lumps(out, 0.005, 0.07, seed)
    out.data.transform(Matrix.Translation(at(x, y, z)) @ machine.turned(*turn).to_4x4())
    return out


def frame(p, oak, dark, iron, rope, bronze):
    beams, straps, rnd = [], [], random.Random(5)
    upright, across = (M.wood(n, (0.34, 0.20, 0.10), stretch=s) for n, s in (('oak upright', (16, 16, 2.0)), ('oak across', (2.0, 16, 16))))  # the grain goes along each timber
    # Side beams: deepest where the skein goes through them, tapered to both ends
    outline = [(-0.88, 0.300), (-0.88, 0.400), (-0.55, 0.440), (-0.10, 0.590), (0.02, 0.615), (0.40, 0.615), (0.52, 0.585), (0.84, 0.430), (0.90, 0.390), (0.90, 0.300), (0.55, 0.285), (-0.55, 0.285)]
    for s in (-1, 1):
        b = bmesh.new()
        faces = [[b.verts.new(at(s * 0.335 + k * 0.060, y, z)) for z, y in outline] for k in (-1, 1)]
        b.faces.new(faces[0])
        b.faces.new(faces[1])
        for i in range(len(outline)): b.faces.new((faces[0][i], faces[0][(i + 1) % 12], faces[1][(i + 1) % 12], faces[1][i]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        beam = craft.from_bmesh(b, 'beam', oak)
        craft.modify(beam, 'BEVEL', width=0.011, segments=3, limit_method='ANGLE')
        craft.modify(beam, 'REMESH', mode='VOXEL', voxel_size=0.010)
        craft.settle(beam)
        beams.append(craft.lumps(beam, 0.006, 0.09, s + 3))
        # Iron bands, shrunk on, with their bolts
        for z, y0, y1 in ((-0.72, 0.290, 0.423), (-0.30, 0.285, 0.530), (0.66, 0.290, 0.525)):
            ring = [at(s * 0.335 + a * 0.066, y, z) for a, y in ((-1, y0 - 0.006), (1, y0 - 0.006), (1, y1 + 0.006), (-1, y1 + 0.006))]
            dense, normals = [], []
            for a, c in zip(ring, ring[1:] + ring[:1]):
                for k in range(5):
                    q = a.lerp(c, k / 5)
                    dense.append(q)
                    normals.append((q - at(s * 0.335, (y0 + y1) / 2, z)).normalized())
            straps.append(craft.strap(dense, normals, 0.042, 0.007, 'iron band', iron, closed=True))
            for dy in (0.25, 0.75):
                bolt = craft.lathe([(0.0, 0.009), (0.008, 0.008), (0.012, 0.0), (0.0, -0.002)], 'bolt', iron, 12)
                bolt.data.transform(Matrix.Translation(at(s * (0.335 + 0.070), y0 + (y1 - y0) * dy, z)) @ Matrix.Rotation(math.radians(90 * s), 4, 'Y'))
                straps.append(bolt)
    for z, y in ((-0.80, 0.345), (-0.40, 0.350), (0.80, 0.350)):  # cross beams, their tenons through the sides and wedged
        beams.append(_block(0, y, z, (0.92, 0.085, 0.085), dark, 'cross beam', seed=int(z * 10)))
        for s in (-1, 1): beams.append(_block(s * 0.428, y, z, (0.026, 0.150, 0.045), upright, 'wedge', 0.004, (0, 0, 4 * s)))
    for i in range(5): beams.append(_block(-0.216 + 0.108 * i, 0.408, -0.60, (0.100, 0.024, 0.40), oak, 'plank', 0.004, (0, rnd.uniform(-1, 1), 0), i))
    # Uprights, struts and the beam that stops the arm
    for s in (-1, 1):
        beams.append(_block(s * 0.300, 0.900, 0.405, (0.090, 0.68, 0.110), upright, 'upright', seed=s + 9))
        a, c = at(s * 0.300, 1.13, 0.44), at(s * 0.325, 0.52, 0.80)
        strut = _block(0, 0, 0, (0.070, (a - c).length, 0.070), dark, 'strut', seed=s + 12)
        strut.data.transform(Matrix.Translation((a + c) / 2) @ (a - c).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4())
        beams.append(strut)
        straps.append(_block(s * 0.300, 1.150, 0.405, (0.104, 0.042, 0.126), iron, 'iron shoe', 0.004))
    beams.append(_block(0, 1.215, 0.405, (0.80, 0.115, 0.130), across, 'stop beam', seed=21))
    # Skein: ropes side by side, each twisted around the others, and the washers that keep them tight
    x0, (_, py, pz) = 0.40, PIVOT
    skein = []
    for i in range(16):
        a, r = 2 * math.pi * i / 9 + (i > 8) * 0.3, 0.068 if i < 9 else 0.034
        skein.append(craft.rope([at(x, py + r * (0.72 + 0.28 * abs(x) / x0) * math.cos(a + x * 3.4), pz + r * (0.72 + 0.28 * abs(x) / x0) * math.sin(a + x * 3.4)) for x in [-x0 + 2 * x0 * k / 14 for k in range(15)]], 0.0165, 'skein', rope, sides=3))
    washers = []
    for s in (-1, 1):
        w = craft.lathe([(0.088, 0.0), (0.150, 0.0), (0.155, 0.008), (0.152, 0.018), (0.128, 0.024), (0.118, 0.052), (0.126, 0.060), (0.122, 0.068), (0.092, 0.068), (0.088, 0.050), (0.088, 0.0)], 'washer', bronze, 48)
        w.data.transform(Matrix.Translation(at(s * 0.396, py, pz)) @ Matrix.Rotation(math.radians(90 * s), 4, 'Y'))
        washers.append(w)
        washers.append(_block(s * 0.452, py, pz, (0.030, 0.200, 0.040), iron, 'lever', 0.005, (28 * s, 0, 0)))
        for i in range(8):
            a = 2 * math.pi * i / 8
            bolt = craft.lathe([(0.0, 0.012), (0.009, 0.010), (0.012, 0.0), (0.0, -0.002)], 'bolt', bronze, 10)
            bolt.data.transform(Matrix.Translation(at(s * 0.414, py + 0.138 * math.cos(a), pz + 0.138 * math.sin(a))) @ Matrix.Rotation(math.radians(90 * s), 4, 'Y'))
            washers.append(bolt)
    # Winch at the back, with handspikes, and what they push
    winch = [craft.lathe([(0.0, -0.44), (0.030, -0.44), (0.032, -0.34), (0.046, -0.25), (0.046, 0.25), (0.032, 0.34), (0.030, 0.44), (0.0, 0.44)], 'winch', dark, 28)]
    winch[0].data.transform(Matrix.Translation(at(0, 0.520, -0.80)) @ Matrix.Rotation(math.radians(90), 4, 'Y'))
    for s in (-1, 1):
        beams.append(_block(s * 0.335, 0.480, -0.80, (0.070, 0.200, 0.100), upright, 'cheek', 0.006))
        for a in (20, 110): winch.append(craft.rope([at(s * 0.415, 0.520 + 0.20 * math.cos(math.radians(a + k)), -0.80 + 0.20 * math.sin(math.radians(a + k))) for k in (0, 180)], 0.0125, 'spike', oak))
        beams.append(craft.rope([at(s * 0.300, 0.40, -0.84), at(s * 0.300, 0.62, -0.91), at(s * 0.300, BAR[0], BAR[1])], [0.030, 0.027, 0.024], 'push strut', dark, sides=4))
    beams.append(craft.rope([at(x, BAR[0], BAR[1]) for x in (-0.62, -0.2, 0.2, 0.62)], 0.0235, 'push bar', dark, sides=4))
    coil = craft.rope([at(0.030 * math.sin(a * 0.11), 0.520 + 0.052 * math.cos(a), -0.80 + 0.052 * math.sin(a)) for a in [k * 0.55 for k in range(70)]], 0.0085, 'winch rope', rope, sides=2)
    # A cushion of chaff in cloth of the nation's colour, tied to the beam: the blow would shatter it otherwise
    sack = craft.lathe([(0.0, -0.235), (0.050, -0.230), (0.088, -0.200), (0.096, -0.10), (0.099, 0.0), (0.096, 0.10), (0.088, 0.200), (0.050, 0.230), (0.0, 0.235)], 'cushion', M.woven('dyed wool', (0.80, 0.80, 0.80), threads=700, deep=0.88), 40)
    for v in sack.data.vertices:
        v.co.x *= 0.92
        for k in (-0.13, 0.0, 0.13):
            squeeze = max(0.0, 1 - abs(v.co.z - k) / 0.030)
            v.co.x *= 1 - 0.13 * squeeze
            v.co.y *= 1 - 0.13 * squeeze
    sack.data.transform(Matrix.Translation(at(0, 1.185, 0.275)) @ Matrix.Rotation(math.radians(90), 4, 'Y'))
    craft.modify(sack, 'SUBSURF', levels=1)
    craft.settle(sack)
    craft.lumps(sack, 0.014, 0.06, 4)
    cords = [craft.rope([at(x, 1.200 + 0.092 * math.cos(a) * (1.0 if math.sin(a) < 0.3 else 0.86), 0.330 + 0.150 * math.sin(a)) for a in [2 * math.pi * k / 18 for k in range(18)]], 0.0085, 'sack cord', rope, closed=True) for x in (-0.13, 0.0, 0.13)]
    # Stones, ready on the planks
    stones = []
    for x, z, r in ((-0.17, -0.48, 0.072), (-0.15, -0.66, 0.066), (0.17, -0.56, 0.070)):
        b = bmesh.new()
        bmesh.ops.create_icosphere(b, subdivisions=4, radius=r)
        stones.append(craft.move(craft.lumps(craft.from_bmesh(b, 'stone', M.stone('limestone', (0.42, 0.395, 0.34))), 0.016, 0.06, int(x * 50)), at=at(x, 0.415 + r, z)))
    p.put('frame', *beams, *straps, *skein, *washers, *winch, coil, sack, *cords, *stones)
    p.simple(beams, 2600, 'wood', 'frame', reach=0.016)
    p.simple(straps, 620, 'iron', 'frame', reach=0.008)
    p.simple(skein, 620, 'linen', 'frame', reach=0.012)
    p.simple(washers, 760, 'bronze', 'frame', reach=0.008)
    p.simple([*winch, coil], 420, 'wood', 'frame', reach=0.010)
    p.simple([sack, *cords], 320, 'wool', 'frame', team=1.0, reach=0.014)
    p.simple(stones, 240, 'stone', 'frame', reach=0.012)


def arm(p, dark, iron, rope, leather):
    """Spliced and bound all along, as it is beaten against the cushion a hundred times a day; a sling hangs from its hook"""
    (x, y, z), tip = PIVOT, (0, 0.74, -0.58)
    a, c = at(x, y, z), at(*tip)
    stick = craft.rope([a + (a - c).normalized() * 0.07, a, a.lerp(c, 0.5), c], [0.050, 0.060, 0.050, 0.036], 'arm', dark, sides=5)
    craft.lumps(stick, 0.006, 0.08, 7)
    way = (c - a).normalized()
    lie, binding = craft.tree_of(stick), []
    for k in (0.20, 0.36, 0.52, 0.68, 0.86):
        points, _ = craft.around(lie, a.lerp(c, k), way, 7, 0.055, 110, 0.003, 0.15)
        binding.append(craft.rope(points, 0.0052, 'binding', rope, sides=2))
    hook = craft.rope([c - way * 0.05, c + way * 0.03, c + way * 0.055 + Vector((0, 0, 0.045)), c + way * 0.030 + Vector((0, 0, 0.075))], [0.022, 0.018, 0.013, 0.008], 'hook', iron)
    hold = at(0, 0.655, -0.755)
    pouch = craft.lathe([(0.0, -0.062), (0.050, -0.056), (0.092, -0.032), (0.114, 0.006), (0.120, 0.022), (0.113, 0.022), (0.086, -0.020), (0.046, -0.044), (0.0, -0.050)], 'pouch', leather, 32)
    craft.move(craft.lumps(pouch, 0.008, 0.05, 2), at=hold)
    cords = [craft.rope([c + way * 0.03 + Vector((s * 0.008, 0, 0.055)), c.lerp(hold, 0.5) + Vector((s * 0.07, 0, 0.060)), hold + Vector((s * 0.108, k, 0.012))], 0.0065, 'sling', rope, sides=2) for s in (-1, 1) for k in (-0.03, 0.05)]
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=4, radius=0.098)
    shot = craft.move(craft.lumps(craft.from_bmesh(b, 'shot', M.stone('limestone', (0.42, 0.395, 0.34))), 0.018, 0.07, 11), at=hold + Vector((0, 0, 0.048)))
    p.put('arm', stick, *binding, hook, pouch, *cords, shot)
    p.simple([stick, *binding], 420, 'wood', 'arm', reach=0.012)
    p.simple([hook], 50, 'iron', 'arm', reach=0.006)
    p.simple([pouch, *cords], 300, 'leather', 'arm', reach=0.008)
    p.simple([shot], 170, 'stone', 'shot', reach=0.012)


def wheels(p, oak, dark, iron):
    """Solid, of three planks held by battens, an iron tyre around them"""
    for z, bone in zip(AXLES, ('axleF', 'axleB')):
        things, metal = [], []
        axle = craft.rope([at(x, WHEEL, z) for x in (-0.56, 0, 0.56)], 0.030, 'axle', dark, sides=5)
        for s in (-1, 1):
            c = Matrix.Translation(at(s * 0.480, WHEEL, z)) @ Matrix.Rotation(math.radians(90 * s), 4, 'Y')
            disc = craft.lathe([(0.0, -0.030), (WHEEL - 0.022, -0.030), (WHEEL - 0.012, -0.024), (WHEEL - 0.012, 0.024), (WHEEL - 0.022, 0.030), (0.0, 0.030)], 'wheel', oak, 64)
            craft.modify(disc, 'REMESH', mode='VOXEL', voxel_size=0.0055)
            craft.settle(disc)
            for v in disc.data.vertices:  # seams between the planks
                for k in (-0.072, 0.072):
                    gap = max(0.0, 1 - abs(v.co.x - k) / 0.006)
                    v.co.z *= 1 - 0.22 * gap
            craft.lumps(disc, 0.004, 0.05, s)
            tyre = craft.lathe([(WHEEL - 0.014, -0.029), (WHEEL, -0.027), (WHEEL + 0.001, 0.0), (WHEEL, 0.027), (WHEEL - 0.014, 0.029)], 'tyre', iron, 64)
            hub = craft.lathe([(0.0, 0.075), (0.040, 0.073), (0.052, 0.060), (0.056, 0.030), (0.062, 0.026), (0.062, -0.030)], 'hub', dark, 32)
            pin = craft.rope([(0, -0.055, 0.084), (0, 0.055, 0.084)], 0.0085, 'pin', iron)
            battens = []
            for y in (-0.10, 0.10):
                b = bmesh.new()
                bmesh.ops.create_cube(b, size=1)
                for v in b.verts: v.co = Vector((v.co.x * 0.33, y + v.co.y * 0.046, 0.036 + v.co.z * 0.020))
                t = craft.from_bmesh(b, 'batten', dark)
                craft.modify(t, 'BEVEL', width=0.004, segments=2)
                craft.modify(t, 'SUBSURF', levels=2, subdivision_type='SIMPLE')
                battens.append(craft.settle(t))
            nails = [craft.move(craft.lathe([(0.0, 0.006), (0.006, 0.004), (0.008, 0.0)], 'bolt', iron, 10), at=(x, y, 0.046)) for x in (-0.13, 0.0, 0.13) for y in (-0.10, 0.10)]
            for t in (disc, tyre, hub, pin, *battens, *nails): t.data.transform(c)
            things += [disc, hub, *battens]
            metal += [tyre, pin, *nails]
        p.put('wheels', axle, *things, *metal)
        p.simple([axle, *things], 760, 'wood', bone, reach=0.012)
        p.simple(metal, 420, 'iron', bone, reach=0.007)


def _man(build, seed, scowl, **more):
    body, details = human.somebody(build, {'caucasian': 1.0}, seed, scowl)
    return dict(body=body, details=details, **more)


FIST = (52, 66, 42)


def crew(p):
    dye, leather, cord = M.woven('dyed wool', (0.80, 0.80, 0.80), threads=700, deep=0.88), M.hide('leather 0', (0.15, 0.075, 0.035), rough=0.6), M.plain('sinew', (0.42, 0.32, 0.20), 0.8)
    wool = lambda name, color: M.woven(name, color, threads=700, deep=0.88)
    one = Somebody(_man('broad', 101, 0.4, skin='middleage_caucasian_male', tint=(0.84, 0.67, 0.55), hair=(0.11, 0.07, 0.04), iris=(0.1, 0.06, 0.04), grime=1.2, grips={'R': FIST, 'L': FIST}), 1)
    flax = wool('crew linen', (0.47, 0.39, 0.27))
    one.shirt(flax, sleeve=0.40, slack=0.05)
    one.skirt(flax, long=0.36, flare=0.42, folds=10, trim=(0.14, dye), trim_team=0.0)
    one.belt(leather, wide=0.060)
    one.legwraps(wool('grey wool', (0.30, 0.26, 0.21)), top=0.08, cord=leather)
    one.beard(0.05)
    one.cuff(leather, 'R')
    one.cuff(leather, 'L')
    gear.kerchief(one, dye, team=0.5)
    two = Somebody(_man('soldier', 102, 0.3, skin='young_caucasian_male', tint=(0.78, 0.61, 0.49), hair=(0.06, 0.04, 0.03), iris=(0.1, 0.06, 0.04), grime=1.2, grips={'R': FIST, 'L': FIST}), 2)
    rust = wool('rust wool', (0.34, 0.155, 0.075))
    two.skirt(rust, long=0.38, flare=0.42, folds=9, trim=(0.12, dye), trim_team=0.5)
    two.panel(dye, wide=0.14, long=0.28, team=0.5)
    two.belt(leather, wide=0.060)
    two.legwraps(wool('cream wraps', (0.42, 0.34, 0.23)), top=0.11, cord=leather)
    two.band(dye, off=0.014, team=0.0)
    two.cuff(leather, 'R')
    out = []
    for who, x, pre in ((one, -ASIDE, ''), (two, ASIDE, 'b_')):
        who.hair(long=0.045, lift=0.15, count=900, few=26, triangles=300)
        who.brows()
        who.shoes(M.hide('shoe 0', (0.23, 0.115, 0.050)), high=0.030, cord=cord)
        who.finish()
        names = {**{b: 'hips' for b in ('hips', 'skirtF', 'skirtB', 'skirtR', 'skirtL')}, 'torso': pre + 'torso', 'head': pre + 'head', 'hair': pre + 'head'}
        for s in 'RL': names.update({'arm' + s: f'{pre}arm{s}', 'fore' + s: f'{pre}fore{s}', 'hand' + s: f'{pre}fore{s}', 'leg' + s: 'leg' + s, 'shin' + s: 'shin' + s, 'foot' + s: 'shin' + s})
        # Skirts give way to the thigh beneath them: half of each side goes with its leg
        names.update({'skirtR': 'legR', 'skirtL': 'legL'})
        place = Matrix.Translation(at(x, 0, BEHIND)) @ Matrix.Scale(MAN, 4) @ Matrix.Translation((0, -who.waist.y, 0))
        out.append(machine.crewman(p, who, place, names, 13000))
    return out


def build(k=0):
    global _p
    p = _p = machine.Thing()
    oak, dark = M.wood('oak', (0.34, 0.20, 0.10), stretch=(16, 2.0, 16)), M.wood('oak dark', (0.185, 0.105, 0.055), stretch=(2.0, 14, 14))
    iron, bronze, rope, leather = M.metal('iron fittings', (0.20, 0.19, 0.18), 0.5), M.metal('bronze', (0.47, 0.275, 0.115)), M.plain('hemp', (0.46, 0.36, 0.22), 0.85), M.hide('leather 0', (0.15, 0.075, 0.035), rough=0.6)
    frame(p, oak, dark, iron, rope, bronze)
    arm(p, dark, iron, rope, leather)
    wheels(p, oak, dark, iron)
    p.people = crew(p)
    return p.parts['frame'][0], None, p.parts


def pieces(body, rig, parts, k): return _p.pieces() + [q for group in _p.people for q in group]


GRIP = {'': (-0.007, -0.215), 'b_': (-0.010, -0.219)}  # from where the bones of the forearms end to the middle of the fists is not the same for both: up, ahead


def _hands(up=0.0, ahead=0.0, apart=0.235):
    """All four on the bar"""
    return {f'{pre}fore{s}': (x + k * apart, BAR[0] + GRIP[pre][0] + up, BAR[1] + GRIP[pre][1] + ahead) for pre, x in (('', -ASIDE), ('b_', ASIDE)) for s, k in (('R', -1), ('L', 1))}


def actions(rig):
    from machine import action
    def crew_(a=(), b=(), hips=(0, 0, 0), legs=(0, 0, 0, 0), **more):
        """[a], [b]: how trunk and head of the two are turned, on top of leaning on the bar; [legs]: thigh and shin, right and left"""
        add = lambda base, more_: tuple(x + y for x, y in zip(base, (*more_, 0, 0, 0)[:3]))
        (ta, ha), (tb, hb) = a or ((), ()), b or ((), ())
        return {'torso': add((17, 0, 0), ta), 'head': add((-10, 0, 0), ha), 'b_torso': add((15, 0, 0), tb), 'b_head': add((-8, 0, 0), hb), 'hips': (0, 0, 0, *hips),
                'legR': (legs[0] + 9, 0, 0), 'shinR': (legs[1] + 5, 0, 0), 'legL': (legs[2] - 12, 0, 0), 'shinL': (legs[3] + 9, 0, 0), **_hands(), **more}
    idle = [(0.0, crew_()), (1.4, crew_(((-1.5, 0, 0), (1, 0, 0)), ((-1.5, 3, 0), (0, -26, 0)))), (3.0, crew_((), ((0, 3, 0), (0, -32, 0)))), (4.2, crew_(((-1.5, 0, 0), ()), ((-1.5, 0, 0), ()))),
            (5.4, crew_(((-2, -4, 0), (2, 34, 0)), ())), (7.2, crew_(((-3, -4, 0), (2, 38, 0)), ((-1.5, 0, 0), (4, 0, 0)))), (8.4, crew_((), ((2, 0, 0), (18, 0, 0)))), (9.6, crew_())]
    walk = []
    for i, swing in enumerate((1, 0, -1, 0, 1)):
        bend = ((10, 14), (8, 55), (14, 10), (55, 8), (10, 14))[i]
        walk.append((i * 0.18, crew_(((8, 4 * swing, 0), (-4, 0, 0)), ((8, -3 * swing, 0), (-4, 0, 0)), (0, -0.02, 0), (-28 * swing - (18 if i == 3 else 0), bend[0], 28 * swing - (18 if i == 1 else 0), bend[1]))))
    # One jerks the cord of the trigger, the other turns his face away. The arm is up in a seventh of a second, and the whole beast jumps.
    def shot(arm_=0, jump=0, lift=0, stone=(0, 0, 0), **more): return {'arm': (arm_, 0, 0), 'frame': (jump, 0, 0, 0, lift, 0), 'shot': (0, 0, 0, *stone), **more}
    pull = lambda k: {'foreR': (-ASIDE - 0.16 - 0.06 * k, BAR[0] + GRIP[''][0] + 0.06 * k, BAR[1] + GRIP[''][1] - 0.22 * k)}
    away = (((-3, -12, 0), (6, -22, 0)), ((4, 16, 0), (14, 24, 0)))
    attack = [(0.0, {**crew_(), **shot()}), (0.14, {**crew_(*away), **shot(-3)}), (0.20, {**crew_(*away), **shot(-4), **pull(1)}), (0.32, {**crew_(*away), **shot(88, 0, 0.0), **pull(1)}), (0.37, {**crew_(*away), **shot(81, -4, 0.030, (0, 0.8, -0.5)), **pull(0.9)}),
              (0.46, {**crew_(*away), **shot(84, 1, 0.0, (0, 2.2, -0.75)), **pull(0.5)}), (0.60, {**crew_(), **shot(84, 0, 0, (0, 4.0, -1.0))}), (0.61, {**crew_(), **shot(82)}), (0.9, {**crew_(), **shot()})]
    hit = [(0.0, crew_()), (0.12, {**crew_(((-26, 8, 0), (-6, 0, 0)), ((-24, -8, 0), (-8, 0, 0))), 'frame': (-2, 0, 1)}), (0.5, crew_())]
    drop = {f'{pre}fore{s}': (x + k * 0.42, 0.20, BEHIND + 0.30) for pre, x in (('', -ASIDE), ('b_', ASIDE)) for s, k in (('R', -1), ('L', 1))}
    die = [(0.0, crew_()), (0.45, {**crew_(((14, 8, 0), (20, 0, 0)), ((18, -8, 0), (20, 0, 0)), (0, -0.36, 0.0), (-4, 80, 14, 82)), 'frame': (4, 0, 1.5, 0, 0.02, 0), 'axleF': (0, 0, 6, 0.05, 0.09, 0.06), **{b: (v[0], 0.45, v[2]) for b, v in drop.items()}}),
           (0.95, {**crew_(((52, 10, 0), (10, 20, 0)), ((56, -10, 0), (8, -20, 0)), (0, -0.56, -0.05), (-4, 86, 14, 84)), 'frame': (6, 0, 3, 0, 0.04, 0), 'axleF': (0, 0, 11, 0.10, 0.19, 0.12), 'arm': (30, 0, 14), **drop}),
           (1.2, {**crew_(((53, 10, 0), (10, 20, 0)), ((57, -10, 0), (8, -20, 0)), (0, -0.57, -0.05), (-4, 86, 14, 84)), 'frame': (6, 0, 3, 0, 0.035, 0), 'axleF': (0, 0, 11, 0.10, 0.185, 0.12), 'arm': (32, 0, 15), **drop})]
    return {'idle': action(rig, 'idle', idle), 'walk': action(rig, 'walk', walk), 'attack': action(rig, 'attack', attack, sharp=((0.20, 0.32),)), 'hit': action(rig, 'hit', hit), 'die': action(rig, 'die', die, cyclic=False)}

"""
Horseman: cavalry of the Classical era, before there were stirrups, of three peoples so far:
  Mediterranean  Italic and Roman horse of the 2nd century BC, after the relief of Domitius Ahenobarbus: mail open at the thighs, Boeotian helmet with a crest, round shield, long spear
  EastAsia       riders of Qin and early Han after the figures of Lintong and Yangjiawan
  NearEast       Persian horse of the Achaemenids after the sarcophagus of Altikulac, Persepolis and the Alexander mosaic
References: docs/ios-port/units/Mounted.md. Choose with `choose(people)`; unit.py takes `horseman:Mediterranean 0`.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import horse
import horse_hair
import human
import maps
import materials as M
import saddlery
import tack
import mounted
from mounted import Poser, armature, joints, sampled
from rider import Rider
from wardrobe import grasp, part_of, shield_place, smoothly
import wardrobe

PEOPLE = 'Mediterranean'
COUNT, MODEL, ALSO = 2, 'Horseman-Mediterranean', ['Horseman']
FAR, SIDE, PICTURE, RELIEF = 2110, 768, 768, 512
SLOTS, BROADSIDE = [(-0.28, 0, 0.17), (0.28, 0, -0.17)], True


mounted.install()


def choose(people):
    global PEOPLE, MODEL, ALSO
    PEOPLE, MODEL = people, 'Horseman-' + people
    if people != 'Mediterranean':
        import importlib
        its = importlib.import_module('horseman_' + people.lower())
        MEN[people], HORSES[people], DRESS[people], TACK[people] = its.MEN, its.HORSES, its.dress, its.tack_of
    Poser.opened = {'EastAsia': 0.018, 'NearEast': 0.006}.get(people, 0.0)
    ALSO = {'Mediterranean': ['Horseman'], 'EastAsia': [], 'NearEast': []}[people]


def _man(build, seed, scowl, people={'caucasian': 1.0}, **more):
    body, details = human.somebody(build, people, seed, scowl)
    return dict(body=body, details=details, **more)


MEN = {
    'Mediterranean': (
        _man('soldier', 31, 0.45, skin='young_caucasian_male', tint=(0.80, 0.62, 0.50), hair=(0.050, 0.032, 0.022), iris=(0.10, 0.06, 0.03)),
        _man('lean', 14, 0.25, skin='middleage_caucasian_male', tint=(0.74, 0.57, 0.45), hair=(0.090, 0.055, 0.033), iris=(0.09, 0.07, 0.04))),
}
HORSES = {
    'Mediterranean': (dict(coat='bay', build='mediterranean', white=(0, 0, 0.20, 0), blaze=0.32, mane='short', seed=1), dict(coat='chestnut', build='mediterranean', white=(0.17, 0, 0.24, 0.20), blaze=0.95, mane='short', seed=5)),
}


# --- Gear that is turned, hammered and lashed

def spear(long, look, head, butt=None, behind=0.42, blade=0.26, wide=0.021, thick=0.0125, socket=None):
    """Along z through the hand at 0: [behind]: share of its length behind the hand. Leaf-shaped head with a mid-rib, a socket, a spike at the other end"""
    low, top = -long * behind, long * (1 - behind)
    things = [craft.lathe([(0.0, low), (thick * 0.86, low + 0.002), (thick, 0.0), (thick * 0.80, top - 0.05), (0.0, top - 0.04)], 'spear shaft', look, 12)]
    b = bmesh.new()
    rows = []
    for i in range(13):
        t = i / 12
        w = wide * (math.sin(math.pi * min(1.0, t * 0.80 + 0.20)) ** 0.9 * 1.0 if t < 1 else 0) * (1 if t > 0.06 else 0.55)
        z = top + blade * (t - 0.10)
        rows.append([b.verts.new(v) for v in ((-max(w, 0.0006), 0, z), (0, -0.0062 * (1 - t) - 0.0008, z), (max(w, 0.0006), 0, z), (0, 0.0062 * (1 - t) + 0.0008, z))])
    for a, c in zip(rows, rows[1:]):
        for k in range(4): b.faces.new((a[k], a[(k + 1) % 4], c[(k + 1) % 4], c[k]))
    b.faces.new(rows[0]), b.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    things.append(craft.from_bmesh(b, 'spear head', head))
    things.append(craft.lathe([(0.0, top - 0.115), (thick * 1.0, top - 0.110), (thick * 1.25, top - 0.100), (thick * 0.95, top - 0.085), (thick * 0.72, top + 0.010), (0.0, top + 0.02)], 'spear socket', head, 14))
    if butt: things.append(craft.lathe([(0.0, low - 0.10), (0.0045, low - 0.07), (thick * 1.1, low + 0.01), (thick * 1.15, low + 0.07), (0.0, low + 0.075)], 'spear butt', butt, 14))
    return things


def held(rig, side):
    """As wardrobe.held; but a shaft that is to point ahead lies a little aslant in the fist, from the heel of the hand to the forefinger, or no wrist could bring it level"""
    middle, out, back = wardrobe.held(rig, side)
    if side == 'R': out = (out * math.cos(math.radians(ASLANT)) + out.cross(back).normalized() * math.sin(math.radians(ASLANT))).normalized()
    return middle, out, back


ASLANT = 10


def in_hand(r, things, side='R', turn=None):
    m = grasp(*held(r.rig, side))
    if turn: m = m @ turn
    for t in things: t.data.transform(m)
    return things


def skull(r):
    """(middle, half width, half depth, top) of the head above the brow, hair pressed flat"""
    eye, top = r.at('eye.L'), r.top
    points = [v.co for v in r.body.data.vertices if v.co.z > eye.z + 0.030 and abs(v.co.x) < 0.14]
    y0, y1 = min(p.y for p in points), max(p.y for p in points)
    return Vector((0, (y0 + y1) / 2, eye.z + 0.035)), max(abs(p.x) for p in points) + 0.006, (y1 - y0) / 2 + 0.006, top + 0.006


def helmet(r, profile, look, name='helmet', shape=None, thick=0.0022, triangles=460, made_of='bronze', steps=56, on='head', lining=None):
    """
    Turned over the skull and then hammered into form: [profile] in shares, (radius against the skull at the brow, height from brow to crown), from the crown to the rim;
    [shape]: function (place in shares, angle from ahead) → place, for brims, folds and guards.
    """
    c, wide, deep, top = skull(r)
    bowl = craft.lathe([(max(q, 0.0), h) for q, h in profile], name, look, steps)
    for v in bowl.data.vertices:
        p = v.co.copy()
        if shape: p = shape(p, math.atan2(p.x, -p.y))
        v.co = Vector((c.x + p.x * wide, c.y + p.y * deep, c.z + p.z * (top - c.z)))
    b = bmesh.new()
    b.from_mesh(bowl.data)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if sum(f.normal.dot(f.calc_center_median() - c) for f in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
    b.to_mesh(bowl.data)
    b.free()
    craft.modify(bowl, 'SUBSURF', levels=1)
    craft.settle(bowl)
    sheet = r.sheet(bowl, 0.001)
    craft.modify(bowl, 'SOLIDIFY', thickness=thick, offset=1)
    craft.settle(bowl)
    r.put('helmet', bowl)
    r.worn.append(bowl)
    r.hats.append(bowl)
    r.simple([bowl], triangles, made_of, on, reach=0.010, shape=[sheet], lining=70)
    return bowl, c, wide, deep, top


def round_shield(r, size, face, rim, boss, dish=0.10, side='L', boss_size=0.30, wood=None, emblem=None, triangles=340):
    """A convex round shield on the left forearm, its face away from the knuckles"""
    steps = 48
    front = craft.lathe([(0.0, size * dish), (size * 0.35, size * dish * 0.88), (size * 0.70, size * dish * 0.50), (size * 0.965, 0.0)], 'shield face', face, steps)
    back = craft.lathe([(0.0, size * dish - 0.012), (size * 0.5, size * dish * 0.75 - 0.012), (size * 0.965, -0.010)], 'shield back', wood or M.wood('shield boards', (0.30, 0.18, 0.09)), steps)
    edge = craft.rope([(math.cos(a) * size * 0.97, math.sin(a) * size * 0.97, -0.004) for a in [2 * math.pi * i / 40 for i in range(40)]], 0.0095, 'shield rim', rim, closed=True)
    knob = craft.lathe([(0.0, size * dish + 0.062), (size * boss_size * 0.42, size * dish + 0.050), (size * boss_size * 0.66, size * dish + 0.014), (size * boss_size, size * dish * 0.97 + 0.003), (0.0, size * dish * 0.9)], 'shield boss', boss, 28)
    things = [front, back, edge, knob]
    if emblem: things += emblem(size, size * dish)
    place = shield_place(r.rig, side) @ Matrix.Translation((0, 0, 0.035))
    for t in things: t.data.transform(place)
    r.put('shield', *things)
    bone = 'hand' + side
    r.simple([front], 110, 'leather', bone, team=0.5, alone=True, reach=0.012)
    if emblem: r.simple(things[4:], 130, 'bronze', bone, alone=True, reach=0.008, far=False)
    r.simple([back], 60, 'wood', bone, alone=True, reach=0.012, far=False)
    r.simple([edge], 150, 'bronze', bone, alone=True, reach=0.010)
    r.simple([knob], 130, 'bronze', bone, alone=True, reach=0.010)


def sword(at, turn, long, hilt, blade_wide, sheath, metal, grip, r, on='hips', triangles=170, pommel='ball', wide=0.030, lay=False):
    """In its scabbard: a flat wooden case with a metal throat and chape, grip and pommel above it. [lay]: moved aside until it hangs free of leg and saddle"""
    case = craft.lathe([(0.0, -long), (wide * 0.35, -long + 0.006), (wide * 0.95, -long + 0.050), (wide * 1.05, -long * 0.5), (wide * 1.12, 0.0), (0.0, 0.004)], 'scabbard', sheath, 20)
    for v in case.data.vertices: v.co.y *= 0.42
    bits = [case]
    for z, h in ((-0.006, 0.030), (-long * 0.28, 0.014), (-long + 0.035, 0.050)):
        band = craft.lathe([(wide * 1.10, z + h / 2), (wide * 1.18, z + h / 2 - 0.003), (wide * 1.18, z - h / 2 + 0.003), (wide * 1.10, z - h / 2)], 'scabbard mount', metal, 20)
        for v in band.data.vertices: v.co.y *= 0.46
        bits.append(band)
    bits.append(craft.lathe([(0.0, 0.006), (wide * 1.25, 0.008), (wide * 1.3, 0.018), (wide * 0.6, 0.026), (0.0110, 0.030), (0.0135, 0.052), (0.0115, 0.066), (0.0135, 0.082), (0.0105, hilt - 0.012), (0.0, hilt - 0.010)], 'hilt', grip, 16))
    if pommel == 'ball': bits.append(craft.lathe([(0.0, hilt + 0.030), (0.014, hilt + 0.024), (0.020, hilt + 0.008), (0.014, hilt - 0.010), (0.0, hilt - 0.014)], 'pommel', metal, 16))
    elif pommel == 'ring': bits.append(tack.ring(Vector((0, 0, hilt + 0.014)), Vector((0, 1, 0)), 0.022, 0.0045, metal, 'pommel'))
    else:  # two lobes, as on an akinakes
        bits.append(craft.rope([(-0.026, 0, hilt + 0.006), (0, 0, hilt - 0.002), (0.026, 0, hilt + 0.006)], [0.009, 0.0095, 0.009], 'pommel', metal))
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn[2]), 4, 'Z') @ Matrix.Rotation(math.radians(turn[1]), 4, 'Y') @ Matrix.Rotation(math.radians(turn[0]), 4, 'X')
    for t in bits: t.data.transform(m)
    if lay: r.hung(bits, (math.copysign(1, at[0]), 0.10, 0.05))
    r.put('sword', *bits)
    r.simple(bits, triangles, 'leather', on, reach=0.008)
    return bits


# --- The Mediterranean horseman

def _mediterranean(k, h, r, tied):
    wool = saddlery.wool
    dye, cream = wool('dyed wool', (0.80, 0.80, 0.80)), wool('tunic wool', ((0.60, 0.52, 0.40), (0.42, 0.10, 0.06))[k])
    leather, dark = saddlery.leather('belt leather', (0.17, 0.075, 0.035)), saddlery.leather('boot leather', (0.155, 0.075, 0.038), 0.55, 0.3)
    bronze, iron = M.metal('bronze', (0.56, 0.34, 0.13)), M.metal('iron', (0.30, 0.29, 0.285), 0.42, patina=(0.115, 0.060, 0.034))
    rings = saddlery.ringmail('mail')
    # Tunic, mail over it, open in front and behind for the saddle, doubled on the shoulders
    r.shirt(cream, sleeve=0.62, slack=0.02, triangles=560, folds=0.006, loose=0.0, belted=0.0)
    r.lap(cream, long=0.50, trim=(0.10, dye), trim_team=0.5, name='lap', triangles=520)
    coat = r.shirt(rings, sleeve=0.24, slack=0.01, made_of='mail', name='mail', gap=0.022, thick=0.004, stiff=14, folds=0.002, triangles=760, loose=0.004, belted=0.0)
    r.lap(rings, long=0.34, name='mail lap', made_of='mail', slit=True, stiff=3, mass=0.9, steep=0.45, thick=0.004, off=0.016, triangles=460, edge=lambda a: 1 - 0.55 * max(0, math.cos(2 * math.pi * a)) ** 6 - 0.45 * max(0, -math.cos(2 * math.pi * a)) ** 8)
    _doubling(r, coat, rings, leather, bronze)
    front = r.belt(leather, wide=0.042, buckle=bronze, knot=False, triangles=200, off=0.010)
    sword(r.waist + Vector((-0.190, 0.010, -0.055)), (34, 8, 0), 0.66, 0.105, 0.028, M.hide('scabbard', (0.20, 0.060, 0.030), rough=0.5), bronze, M.wood('grip wood', (0.40, 0.25, 0.12)), r, lay=True)
    r.boots(dark, high=0.11, laces=leather)
    # Boeotian helmet: a cavalry hat of bronze, its brim folded down at the sides
    def brim(p, a):
        rim = smoothly(1.02, 1.42, math.hypot(p.x, p.y))
        side, back = abs(math.sin(a)) ** 1.6, max(0.0, -math.cos(a))
        wave = 0.26 * math.sin(3 * a + math.pi / 2) * rim
        return Vector((p.x * (1 - 0.14 * rim * side), p.y * (1 + 0.10 * rim * back), p.z - rim * (0.62 * side + 0.42 * back - 0.10 * (1 - side)) + wave * 0.35))
    bowl, c, wide, deep, top = helmet(r, [(0.0, 1.10), (0.28, 1.06), (0.60, 0.90), (0.86, 0.58), (1.0, 0.18), (1.05, -0.02), (1.20, -0.14), (1.44, -0.24)], bronze, shape=brim)
    _crest(r, c, deep, top, ((0.62, 0.60, 0.56), (0.055, 0.045, 0.040))[k], bronze)
    chin = craft.rope([Vector((s * wide * 1.00, c.y + 0.004, c.z + 0.002)) if abs(s) == 1 else Vector((s * 0.062, c.y - 0.030, c.z - 0.105)) if s else Vector((0, r.at('jaw').y - 0.040, r.at('jaw').z - 0.045)) for s in (1, 0.75, 0, -0.75, -1)], 0.0042, 'chin strap', leather)
    r.put('helmet', chin)
    r.simple([chin], 40, 'leather', 'head', reach=0.006, far=False)
    r.cloak(dye, long=0.84, team=0.5, trim=(0.06, wool('cloak border', (0.62, 0.55, 0.42))), trim_team=1.0, clasp=bronze) if k == 0 else None
    r.hair(long=0.035, count=900, triangles=240, few=20, under=c.z - 0.01)
    r.brows()
    ash = M.wood('ash', (0.44, 0.31, 0.17), 0.55)
    shaft = in_hand(r, spear(2.35, ash, iron, bronze, behind=0.46, blade=0.27, wide=0.024, thick=0.0125))
    r.put('spear', *shaft)
    r.simple(shaft, 190, 'wood', 'handR', alone=True, reach=0.008)
    def ribs(size, high):
        star = []
        for i in range(8):
            a = math.pi / 4 * i
            star.append(craft.rope([(math.cos(a) * size * q, math.sin(a) * size * q, high * (1 - q * q) + 0.004) for q in (0.32, 0.55, 0.80)], [0.014, 0.022, 0.004], 'emblem', bronze))
        return star
    round_shield(r, 0.400, saddlery.painted('painted hide'), bronze, bronze, dish=0.14, emblem=ribs)


def _doubling(r, coat, rings, leather, bronze):
    """Two broad flaps of mail over the shoulders, hooked together on the chest, and a yoke behind"""
    n = r.neck
    def flap(c):
        x = abs(c.x)
        if c.z < n.z - 0.19 + 0.0 * x: return False
        if c.y < n.y - 0.02: return 0.050 < x < 0.150 and c.z > n.z - 0.185
        return x < 0.165 and c.z > n.z - 0.150
    b = bmesh.new()
    b.from_mesh(coat.data)
    bmesh.ops.delete(b, geom=[f for f in b.faces if not flap(f.calc_center_median()) or f.normal.dot(f.calc_center_median() - Vector((0, n.y + 0.02, n.z - 0.2))) < 0], context='FACES')
    for v, q in [(v, v.normal.copy()) for v in b.verts]: v.co += q * 0.009
    top = craft.from_bmesh(b, 'mail shoulders')
    top.data.materials.clear()
    top.data.materials.append(rings)
    craft.modify(top, 'SMOOTH', factor=0.5, iterations=3)
    craft.settle(top)
    sheet = r.sheet(top, 0.004)
    craft.modify(top, 'SOLIDIFY', thickness=0.005, offset=1)
    craft.settle(top)
    r.put('shirt', top)
    r.worn.append(top)
    r.simple([top], 260, 'mail', r._shirt_weights(), shape=[sheet], reach=0.012)
    tree = craft.tree_of(top)
    marks = [tree.find_nearest(Vector((s * 0.075, n.y - 0.20, n.z - 0.165)))[0] for s in (1, -1)]
    middle = (marks[0] + marks[1]) / 2 + Vector((0, -0.014, 0))
    hook = craft.rope([marks[0], middle + Vector((0.02, 0, 0.010)), middle, middle + Vector((-0.02, 0, -0.010)), marks[1]], 0.0052, 'hook', bronze)
    studs = [tack.disc(p + Vector((0, -0.004, 0)), Vector((0, -1, 0.1)), 0.013, bronze, 'stud', 0.5, rim=False) for p in (*marks, middle)]
    r.put('shirt', hook, *studs)
    r.simple([hook, *studs], 90, 'bronze', 'torso', reach=0.006, far=False)


def plume(r, path, spread_, look, count=14000, seed=1, on='head', triangles=240, name='plume'):
    """Long hair bound at its root: strands that leave together along [path] and spread to [spread_] metres at each of its points; [look]: their colour"""
    lot = horse_hair.brush(path, spread_, look, count, seed, kind=name)
    hair = lot.curves()
    band = lot.bands(1300, 0.0095, turn=0.25)
    band['bake only'] = True
    r.put('hair', hair)
    core = craft.rope(path, [max(0.004, s * 0.92) for s in spread_], 'plume core', None, sides=1)
    core.hide_render = True
    under = mounted.backed(core, M.plain(f'{name} within', tuple(c * 0.5 for c in look), 0.9), 0.006)
    under.hide_render = True
    r.simple([band, under], triangles, 'fur', on, shape=[core], reach=0.03)
    return hair


def _crest(r, c, deep, top, color, metal):
    """A tail of horsehair from a holder on the crown, falling behind"""
    at = Vector((0, c.y + 0.020, top))
    knob = craft.lathe([(0.0, 0.050), (0.0085, 0.048), (0.0125, 0.040), (0.010, 0.028), (0.008, 0.016), (0.013, 0.008), (0.024, 0.0), (0.0, -0.004)], 'crest holder', metal, 16)
    craft.move(knob, at=at)
    r.put('helmet', knob)
    r.simple([knob], 50, 'bronze', 'head', reach=0.006, far=False)
    path = [at + Vector(p) for p in ((0, 0, 0.040), (0, 0.012, 0.085), (0, 0.050, 0.112), (0, 0.100, 0.095), (0, 0.145, 0.040), (0, 0.170, -0.040), (0, 0.182, -0.125), (0, 0.186, -0.200))]
    plume(r, path, [0.006, 0.014, 0.022, 0.027, 0.030, 0.031, 0.028, 0.018], color, seed=r.seed + 5)


# --- Horse and tack of each

def _tack(k, h):
    """(things by kind with how they are made into low pieces, where the reins are tied, what lies on the back, its upper sides)"""
    leather = saddlery.leather(f'bridle leather {k}', ((0.175, 0.072, 0.030), (0.100, 0.052, 0.030))[k])
    bronze, sewn = M.metal('bronze', (0.56, 0.34, 0.13)), saddlery.thread()
    head, tied = tack.bridle(h, leather, bronze, 'disc', wide=0.021, sewn=sewn)
    s = h.size
    front, rear = h.at('foreBladeL').y + 0.02 * s, h.at('body').y - 0.02 * s
    team = (0.80, 0.80, 0.80)
    cloth = tack.spread(h, front, rear, 0.50 * s, saddlery.blanket(f'saddle wool {k}', team, 0.35), off=0.009)
    edges, sheet = saddlery.finished(cloth, saddlery.blanket(f'saddle border {k}', ((0.62, 0.52, 0.34), (0.20, 0.16, 0.13))[k], 0.3), 0.007, 0.0055, 0.034, ((0.60, 0.50, 0.33), (0.20, 0.16, 0.13))[k], seed=k + 1, skip=lambda p: p.z > h.at('body').z + 0.02)
    over = craft.tree_of(cloth)
    belt = tack.girth(h, h.at('foreBladeL').y + 0.16 * s, leather, over=over, sewn=sewn)
    strap, p, n = tack.breast(h, front + 0.03, leather, sewn=sewn)
    hind, p2, n2 = tack.crupper(h, rear - 0.05, leather, sewn=sewn)
    metal = []
    for lines, shares, size in (((p, n), (0.18, 0.34, 0.50, 0.66, 0.82), 0.030), ((p2, n2), (0.25, 0.75), 0.027)):
        for at, out in tack.along(*lines, shares):
            metal.append(tack.disc(at + out * 0.006, out, size * s, bronze))
        for share in shares:
            for e in (-0.030, 0.030):
                at, out = tack.along(*lines, (share + e,))[0]
                metal.append(saddlery.rivet(at + out * 0.0056, out, bronze))
    for at, out in tack.along(p, n, (0.34, 0.50, 0.66)):  # pendants like a half moon
        metal.append(craft.rope([at + out * 0.008 + Vector((0, 0, -0.030 * s)) + out.cross(Vector((0, 0, 1))) * x * s - Vector((0, 0, z * s)) for x, z in ((-0.020, 0.008), (-0.018, 0.028), (0, 0.040), (0.018, 0.028), (0.020, 0.008))], [0.002, 0.0055, 0.008, 0.0055, 0.002], 'lunula', bronze))
    return dict(head=(head, 'leather', 620, 'poll'), cloth=([cloth, edges[0]], 'wool', 420, None, 0.0 if k == 0 else 0.5), straps=([*belt, *strap, *hind], 'leather', 420, None), metal=(metal, 'bronze', 330, None), fringe=(edges[1:], None, 0, None)), tied, [cloth], [sheet]


TACK = {'Mediterranean': _tack}
DRESS = {'Mediterranean': _mediterranean}
_made = None


def build(k=0):
    global _made
    h = horse.Horse(**HORSES[PEOPLE][k])
    kinds, tied, on_back, sheets = TACK[PEOPLE](k, h)
    under = maps.duplicate([h.body, *on_back], 'mount')
    r = Rider(MEN[PEOPLE][k], k, craft.tree_of(under), [h.body, *on_back], 'bareback', at=h.at('foreBladeL').y + 0.185 * h.size, sheets=sheets)
    bpy.data.objects.remove(under)
    DRESS[PEOPLE](k, h, r, tied)
    r.finish()
    hand = held(r.rig, 'L')[0]
    seat, (x, up, ahead) = human.at(r.rig, 'spine05'), REIN_HAND.get(PEOPLE, REIN_HAND[None])
    lines, pull = tack.reins(h, tied, hand, kinds['head'][0][0].data.materials[0], usual=seat + Vector((x, -ahead, up)) + hand - human.at(r.rig, 'wrist.L'))
    for kind, (things, *_) in kinds.items(): r.put('tack ' + kind, *things)
    r.put('tack reins', *lines)
    for kind, things in r.parts.items():
        for t in things:
            if t.type == 'MESH' and kind not in ('body', 'eyes'): saddlery.boxed(t)
    for kind, things in h.parts.items(): r.put('horse ' + kind, *things)
    worn = maps.duplicate([t for things, *_ in kinds.values() for t in things if t.type == 'MESH'], 'tack')
    h.sweated(craft.tree_of(worn), h.hair['rough'])
    bpy.data.objects.remove(worn)
    _made = (h, r, kinds, lines, pull)
    return r.body, r.rig, r.parts


def pieces(body, rig, parts, k):
    from unit import Piece
    h, r, kinds, lines, pull = _made
    for o in bpy.data.objects:
        if o.type == 'CURVES': o.hide_render = True
    for kind in parts: parts[kind] = [t for t in parts[kind] if t.type == 'MESH']  # strands are for pictures; bands stand for them in the bake
    saddlery.coarser([t for things in parts.values() for t in things])
    out = mounted.folded(r.pieces(3500))
    on = mounted.coat_weights(h.body)
    pull.coat = on
    for kind, (things, made_of, triangles, bone, *team) in kinds.items():
        things = [t for t in things if t.type == 'MESH']
        if not triangles: continue
        solid = [t for t in things if not t.name.startswith(('rivet', 'hole', 'keeper', 'buckle tongue')) and 'stitches' not in t.name]  # the rest is only in the picture
        out.append(Piece(maps.thin(maps.duplicate(solid, 'low ' + kind), triangles), things, made_of, bone or on, team=team[0] if team else 1.0, reach=0.010))
    out.append(Piece(maps.thin(maps.duplicate([t for t in lines if 'stitches' not in t.name], 'low reins'), 130), lines, 'leather', pull, alone=True, reach=0.006))
    out += mounted.pieces(h)
    for p in out:
        if not p.hair and maps.count(p.low) > 40: maps.charts(p.low)
    return out


# --- How they move

# The fist with the reins, from the seat: (aside, up, ahead). Over the withers; whoever carries a shield holds it further out and lower, where it covers thigh and flank
REIN_HAND = {'Mediterranean': (0.215, 0.130, 0.290), None: (0.060, 0.170, 0.300)}


def _reins(p, up=0.0, ahead=0.0, aside=0.0):
    """Thumb up"""
    x, y, z = REIN_HAND.get(PEOPLE, REIN_HAND[None])
    shielded = PEOPLE == 'Mediterranean'
    p.arm('L', (x + aside, y + up, z + ahead), knuckles=(1, 0, 0.30) if shielded else (0.81, 0, 0.58), pole=(0.15 if shielded else 0.20, -0.60, -0.35))


def _arms(p, t, jolt, gait):
    """Reins low over the withers, shield at the side; the spear upright, and lower the faster they go"""
    give = 0.010 * math.sin(4 * math.pi * t) if gait == 'walk' else 0.0
    up, ahead = {'canter': (0.066, 0.075), 'gallop': (0.040, 0.085)}.get(gait, (0.008, 0.0))  # leaning ahead he would otherwise push his fist into belly and crest
    _reins(p, 0.003 * jolt + up, give + ahead)
    wide = 0.040 if PEOPLE == 'NearEast' else 0.0  # past the thick coat and its belt
    if gait == 'gallop': p.arm('R', (-0.300 - wide, 0.205 + 0.6 * wide + 0.004 * jolt, 0.060 + 0.5 * wide), shaft=(0.05, 0.08, 1), pole=(-0.30, 0.22, -0.45))
    elif gait == 'canter': p.arm('R', (-0.305, 0.270 + 0.004 * jolt, 0.110), shaft=(0.02, 0.62, 0.80), pole=(-0.3, 0.05, -0.5))
    else: p.arm('R', (-0.300, 0.240 + 0.003 * jolt, 0.190), shaft=(-0.06, 1, 0.16), pole=(-0.3, -0.05, -0.5))


def _idles():
    def one(nod=0, look=0, ears=0, swish=0, rest='L', lean=0, twist=0, head=(0, 0, 0), jolt=0, breath=0):
        def pose(p):
            mounted.stand(p, nod=nod, look=look, ears=ears, swish=swish, rest=rest)
            p.rider(lean=lean + breath, twist=twist, look=head, trunk=(-breath * 0.6, 0, 0), cloak=(-3, 0, swish * 0.05))
            _arms(p, 0, jolt, 'walk')
        return pose
    first = [(0.0, one()), (1.1, one(nod=3, ears=-12, swish=16, breath=1.2)), (1.8, one(nod=4, swish=-20, ears=6, head=(0, 8, 0))), (3.0, one(nod=14, look=8, swish=4, head=(2, 22, 0), twist=6, breath=1.2)), (4.2, one(nod=18, look=10, ears=10, head=(0, 24, 0), twist=7)),
             (5.0, one(nod=-9, look=2, ears=-8, head=(0, 4, 0), jolt=2)), (5.4, one(nod=3, look=0, ears=4)), (6.4, one(rest=None, swish=-14, breath=1.3, head=(0, -14, 0), twist=-4)), (7.4, one(rest=None, swish=18, head=(2, -18, 0))), (8.6, one())]
    def paw(up, ahead, fold, **how):
        def pose(p):
            one(**how)(p)
            p.horse.leg('fore', 'R', ahead=ahead, up=up, hoof=fold, pastern=fold * 0.9, cannon=fold * 0.8)
        return pose
    second = [(0.0, one(rest=None)), (1.4, one(rest=None, look=-9, ears=8, swish=-18, breath=1.2, head=(0, -20, 0), twist=-5)), (2.6, one(rest=None, nod=8, look=-4, swish=10)), (3.3, paw(0.20, 0.10, 62, rest=None, nod=14)), (3.6, paw(0.02, 0.26, 4, rest=None, nod=16)),
              (4.0, paw(0.0, -0.10, 8, rest=None, nod=13)), (4.4, paw(0.18, 0.08, 58, rest=None, nod=12, swish=-20)), (4.8, paw(0.0, 0.02, 0, rest=None, nod=5)), (6.0, one(rest='R', nod=3, ears=-14, breath=1.2, head=(3, 12, 0))), (7.6, one(rest='R', nod=6, look=6, swish=22, head=(0, 18, 0), twist=5)), (9.4, one(rest=None))]
    return {'idle': (8.6, first), 'idle2': (9.4, second)}


def _blow():
    """A thrust from the hip, as riders without stirrups fought: the horse gathers itself and half rears, the arm goes back, and he leans his weight into the spear as it plunges ahead"""
    def pose(front, lean, twist, hand, shaft, reach=0.0, nod=0, fold=(0, 0), up=0.0, head=(0, 0, 0), elbow=(-0.30, 0.22, -0.45)):
        def set_(p):
            h = p.horse
            h.shift(up=-0.02 - 0.22 * math.sin(math.radians(front)) * 0.6, ahead=reach)
            h.turn('body', down=-front)
            h.turn('croup', down=front * 0.28)
            h.turn('neck', down=front * 0.35 + nod * 0.6)
            h.turn('neck2', down=nod * 0.4 + 2)
            h.turn('poll', down=front * 0.30 + 4)
            h.turn('ears', down=-26)
            h.turn('tail', down=18)
            h.turn('tail2', down=10)
            rise = 0.70 * math.sin(math.radians(front))
            for side, k in (('L', 0), ('R', 1)): h.leg('fore', side, ahead=(0.20 if fold[k] else 0.05) + reach + 0.10 * k, up=rise * (1.0 if fold[k] else 0.9), hoof=fold[k], pastern=fold[k], cannon=fold[k] * 0.95)
            for side, k in (('L', 0.10), ('R', -0.06)): h.leg('hind', side, ahead=k + reach * 0.4, cannon=-6)
            p.rider(lean=lean + front * 0.75, twist=twist, up=up, ahead=0.02, look=(-lean * 0.5 - front * 0.5 + head[0], head[1], 0), cloak=(20 - lean * 0.8, 0, 0))
            _reins(p, 0.02 + 0.0015 * front, 0.03)
            p.arm('R', hand, shaft=shaft, pole=elbow)
        return set_
    # The hand stays low: with the forearm sloping down and ahead a wrist can bring the shaft level. Further up it would point at the sky
    at_hip = dict(hand=(-0.300, 0.205, 0.060), shaft=(0.05, 0.05, 1))
    return 0.9, [(0.0, pose(2, 6, 0, **at_hip)),
                 (0.20, pose(17, 0, -28, (-0.325, 0.235, -0.150), (0.10, 0.06, 1), fold=(66, 48), up=0.03, reach=-0.06, nod=-6, elbow=(-0.22, 0.30, -0.45))),
                 (0.36, pose(1, 27, 26, (-0.235, 0.165, 0.535), (0.13, -0.04, 1), up=0.02, reach=0.14, nod=13, head=(4, 0, 0), elbow=(-0.30, 0.25, -0.35))),
                 (0.50, pose(0, 25, 22, (-0.235, 0.165, 0.505), (0.13, -0.03, 1), reach=0.12, nod=10, elbow=(-0.30, 0.25, -0.35))),
                 (0.72, pose(2, 10, 2, (-0.285, 0.215, 0.160), (0.06, 0.02, 1), reach=0.04, nod=2)),
                 (0.9, pose(2, 6, 0, **at_hip))]


def _flinch():
    def pose(k):
        def set_(p):
            mounted.stand(p, nod=-22 * k, ears=-30 * k, swish=14 * k)
            p.horse.shift(up=-0.03 * k, ahead=-0.05 * k)
            p.horse.turn('body', down=-4 * k)
            p.rider(lean=-15 * k, twist=14 * k, look=(10 * k, 6 * k, 0), cloak=(8 * k, 0, 0))
            _reins(p, 0.15 * k, 0.03 * k, -0.04 * k)
            p.arm('R', (-0.300 - 0.05 * k, 0.240 + 0.06 * k, 0.190 - 0.1 * k), shaft=(-0.06, 1, 0.16 + 0.30 * k), pole=(-0.3, -0.05, -0.5))
        return set_
    return 0.5, [(0.0, pose(0)), (0.12, pose(1)), (0.28, pose(0.45)), (0.5, pose(0))]


def _fall(arms=None):
    """The forelegs give way, it goes down on its knees and rolls onto its side; the rider slumps over its neck and goes with it. [arms]: function (poser, how limp, the nod of the neck) for those who hold something else"""
    def pose(down, roll, pitch, nod, fold, hind, lean, limp, slide=0.0, tilt=0.0):
        def set_(p):
            h, z = p.horse, p.size
            h.shift(up=-down, ahead=slide, aside=-0.34 * math.sin(math.radians(roll)))
            h.turn('body', down=pitch, lean=-roll)
            h.turn('croup', down=-pitch * 0.5)
            h.turn('neck', down=nod * 0.5)
            h.turn('neck2', down=nod * 0.5)
            h.turn('poll', down=10 * limp)
            h.turn('tail', down=8, left=20 * limp)
            h.turn('tail2', down=6, left=24 * limp)
            # Legs hang on the falling trunk: where they stood, moved by what it does
            q = Matrix.Rotation(math.radians(-roll), 4, 'Y')
            for leg, k in (('fore', fold), ('hind', hind)):
                for side, s in (('L', 1), ('R', -1)):
                    lie = math.sin(math.radians(roll))
                    h.leg(leg, side, ahead=(0.30 if leg == 'fore' else 0.22) * k / 90 + slide * 0.7 + 0.10 * s * lie, up=lie * (0.05 + 0.20 * (s > 0)) + 0.10 * k / 90 * (1 - lie), hoof=k, pastern=k * 0.9, cannon=k * (0.95 if leg == 'fore' else -0.25), aside=lie * (0.66 if s > 0 else -0.92))
            p.rider(lean=lean, tilt=-tilt, look=(18 * limp, 10 * limp, 0), trunk=(14 * limp, 0, -10 * limp), cloak=(-10, 0, 20 * limp))
            if arms: return arms(p, limp, nod)
            _reins(p, 0.045 * limp + 0.0048 * max(0, -nod), 0.05, 0.03 * limp)  # a neck thrown up lifts the hand
            p.arm('R', (-0.30 - 0.18 * limp, 0.24 - 0.10 * limp, 0.19 + 0.20 * limp), shaft=(-0.06, 1 - 0.95 * limp, 0.16 + 0.84 * limp), pole=(-0.3, -0.05, -0.5))
        return set_
    return 1.2, [(0.0, pose(0.0, 0, 0, 4, 0, 0, 0, 0)), (0.16, pose(0.02, 0, -6, -22, 10, 6, -10, 0.2)), (0.45, pose(0.30, 6, 13, 16, 84, 18, 22, 0.5, 0.10)), (0.72, pose(0.58, 30, 9, 26, 96, 50, 34, 0.8, 0.16, 8)),
                 (0.95, pose(0.80, 76, 2, 20, 50, 34, 30, 1.0, 0.18, 10)), (1.06, pose(0.86, 87, 0, 12, 34, 22, 28, 1.0, 0.18, 8)), (1.2, pose(0.86, 85, 0, 14, 36, 24, 28, 1.0, 0.18, 8))]


def actions(rig):
    out = {}
    slow = {'head': -2, 'torso': 1}
    for name, (seconds, keys) in _idles().items(): out[name] = mounted.action(rig, name, seconds, keys, late=slow)
    for gait, name in (('walk', 'gait0'), ('trot', 'gait1'), ('canter', 'gait2'), ('gallop', 'gait3')): out[name] = mounted.going(rig, gait, _arms, name=name)
    out['walk'] = mounted.going(rig, 'trot', _arms, name='walk')
    seconds, keys = _blow()
    out['attack'] = mounted.action(rig, 'attack', seconds, keys, sharp=((0.20, 0.36),))
    seconds, keys = _flinch()
    out['hit'] = mounted.action(rig, 'hit', seconds, keys)
    seconds, keys = _fall()
    out['die'] = mounted.action(rig, 'die', seconds, keys, cyclic=False)
    return out


if __name__ == '__main__':
    S, people, k = sys.argv[1], sys.argv[2], int(sys.argv[3])
    sys.path.insert(0, S)
    import lookat
    choose(people)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build(k)
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.split('.')[0].endswith(('sheet', 'locks')) : o.hide_render = True
    bpy.ops.wm.save_as_mainfile(filepath=f'{S}/work/hm-{people}{k}.blend')

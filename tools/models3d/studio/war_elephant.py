"""
Elephants of war with those who ride them:
  India     War Elephant: a tusker under a great cloth and a quilted pad, the mahout on its neck with his goad, an archer on his knees behind him, as the back is too broad to straddle, as on the reliefs of Sanchi; no tower and no box
  Siam      Naresuan's Elephant: the king himself on the neck with a long glaive in both hands, behind him the man who gives signs with two bundles of peacock feathers; red and gold, white tassels at the ears
  Carthage  African Forest Elephant: a small animal with round ears, one driver in a cloak with a javelin, as on the coins; no tower
References: docs/ios-port/units/Mounted.md. Choose with `choose(people)`; unit.py takes `war_elephant:India 0`.

30 bones of every animal, 4 more for trunk and ears, 6 for each of the crew, string and arrow: 54 at most, of the 64 the shader takes. The crew's hands go with the bone they sit on: the mahout's with the neck, the others' with the trunk of the body.
"""
import json
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import machine  # before mounted, which changes the bones it remembers
import archer
import chariot
import craft
import elephant
import horse_gaits as gaits
import horse_hair
import horse_rig
import human
import maps
import materials as M
import mounted
import mounted_archer as bows
import rig as rigging
import rider
import saddlery
import tack
from headgear import brimmed, turban
from rider import Rider
from rig import _against, _pole_angle
from wardrobe import grasp, held, smoothly

PEOPLE = 'India'
COUNT, MODEL, ALSO = 1, 'War Elephant', []
FAR, SIDE, PICTURE, RELIEF, SCALE = 2900, 1280, 1024, 768, 1.0
SLOTS, BROADSIDE = [(0, 0, 0)], True
MODELS = {'India': 'War Elephant', 'Siam': "Naresuan's Elephant", 'Carthage': 'African Forest Elephant'}
ARMS = chariot.ARMS
CREW = {'India': {'b_': ('mahout', -1.215, 'neck', 0), '': ('archer', -0.060, 'body', 0), 'd_': ('guard', 0.600, 'body', 168)},
        'Siam': {'b_': ('king', -1.215, 'neck', 0), 'c_': ('signaller', -0.300, 'body', 0), 'd_': ('steersman', 0.620, 'body', 0)},
        'Carthage': {'b_': ('driver', -1.190, 'neck', 0)}}       # prefix of the bones: (who, where on the back, the bone they sit on, turned to the left)
rider.SEATS.update(neck=dict(thigh=56, knee=78, toes=16, lean=3, out=4, deep=0.45))  # legs hang between neck and ears

elephant.install()
mounted.materials()


SMALL = 0.83        # the whole animal, whose people are made that much larger


def install():
    rigging.LOOSE.clear()
    rigging.BONES.clear()
    spine = {**horse_rig.SPINE, **elephant.SPINE}
    legs = {b + s: (p if p in spine else p + s) for s in 'LR' for b, (p, _, _) in elephant.LEGS.items()}
    rigging.BONES.update({b: (p, None) for b, (p, _, _) in elephant.SPINE.items()})
    rigging.BONES.update({b: (p, None) for b, p in legs.items()})
    for p, (_, _, on, _) in CREW[PEOPLE].items(): rigging.BONES.update({p + b: (p + parent if parent else on, None) for b, parent in zip(ARMS, (None, 'torso', 'torso', 'armR', 'torso', 'armL'))})
    if '' in CREW[PEOPLE]: rigging.BONES.update({'string': ('foreL', None), 'arrow': ('string', None)})


def choose(people):
    global PEOPLE, MODEL, SCALE
    PEOPLE, MODEL, SCALE = people, MODELS[people], SMALL if people == 'Carthage' else 1.0
    install()


_man = chariot._man
MEN = {'India': {'mahout': _man('lean', 81, 0.15, {'caucasian': 0.65, 'african': 0.35}, skin='middleage_caucasian_male', tint=(0.42, 0.275, 0.190), hair=(0.014, 0.011, 0.010), iris=(0.050, 0.028, 0.016)),
                 'archer': _man('lean', 92, 0.35, {'caucasian': 0.70, 'african': 0.30}, skin='young_caucasian_male', tint=(0.50, 0.335, 0.235), hair=(0.014, 0.011, 0.010), iris=(0.055, 0.030, 0.018)),
                 'guard': _man('soldier', 97, 0.40, {'caucasian': 0.60, 'african': 0.40}, skin='young_caucasian_male2', tint=(0.40, 0.265, 0.185), hair=(0.014, 0.011, 0.010), iris=(0.050, 0.028, 0.016))},
       'Siam': {'king': _man('soldier', 101, 0.45, {'asian': 1.0}, skin='young_asian_male', tint=(0.70, 0.50, 0.37), hair=(0.012, 0.010, 0.010), iris=(0.045, 0.026, 0.016)),
                'signaller': _man('lean', 112, 0.20, {'asian': 1.0}, skin='young_asian_male', tint=(0.60, 0.42, 0.30), hair=(0.012, 0.010, 0.010), iris=(0.045, 0.026, 0.016)),
                'steersman': _man('lean', 117, 0.25, {'asian': 1.0}, skin='middleage_asian_male', tint=(0.55, 0.385, 0.275), hair=(0.012, 0.010, 0.010), iris=(0.045, 0.026, 0.016))},
       'Carthage': {'driver': _man('lean', 121, 0.25, {'caucasian': 0.55, 'african': 0.45}, skin='middleage_caucasian_male', tint=(0.46, 0.31, 0.215), hair=(0.016, 0.012, 0.010), iris=(0.055, 0.030, 0.018))}}
ANIMALS = {'India': dict(kind='asian', seed=3), 'Siam': dict(kind='asian', seed=8), 'Carthage': dict(kind='forest', seed=5)}


# --- What the animal wears

def _cast(h, y, z, side, off=0.0):
    """On the flank of the animal, from outside"""
    hit, n, _, _ = h.tree.ray_cast(Vector((side * 2.5, y, z)), Vector((-side, 0, 0)))
    return hit + n * off, n


def _without_ears(h):
    """What lies around the neck, or hangs there, is behind the ears"""
    import numpy as np
    p = np.array([v.co for v in h.light.data.vertices], np.float32)
    near = np.flatnonzero((np.abs(p[:, 0]) > 0.38) & (p[:, 1] < -0.85) & (p[:, 1] > -2.0) & (p[:, 2] > 1.5))
    ear = np.zeros(len(p), bool)
    ear[near] = h._eared(p[near], 0.04)[0] > 0.02
    b = bmesh.new()
    b.from_mesh(h.light.data)
    b.verts.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[b.verts[i] for i in np.flatnonzero(ear)], context='VERTS')
    h.earless = craft.from_bmesh(b, 'without ears')
    h.earless.hide_render = True
    return craft.tree_of(h.earless)


def _looks():
    wool = saddlery.wool
    return dict(dye=wool('dyed wool', (0.80, 0.80, 0.80)), linen=wool('white cotton', (0.68, 0.63, 0.53), 1300, 0.8), cream=wool('cream cotton', (0.58, 0.49, 0.35), 1100), red=wool('madder cotton', (0.34, 0.040, 0.026), 1100), indigo=wool('indigo cotton', (0.030, 0.045, 0.110), 1100),
                rope=wool('hemp rope', (0.37, 0.27, 0.155), 260, 0.5), leather=saddlery.leather('belt leather', (0.20, 0.090, 0.042)), hide=saddlery.leather('strap hide', (0.33, 0.20, 0.115), 0.6, 0.25), iron=M.metal('iron', (0.30, 0.29, 0.285), 0.42, patina=(0.115, 0.060, 0.034)),
                brass=M.metal('brass', (0.56, 0.345, 0.100)), gold=M.metal('gilt', (0.66, 0.385, 0.085), 0.36, patina=(0.27, 0.135, 0.045), corroded=0.35), wood=M.wood('goad wood', (0.25, 0.135, 0.062), 0.5), bamboo=M.wood('bamboo', (0.46, 0.30, 0.130), 0.45, stretch=(30, 30, 30)))


def _bell(at, size, look, clapper):
    bell = craft.lathe([(0.0, 0.0), (0.16, -0.01), (0.26, -0.06), (0.30, -0.30), (0.36, -0.62), (0.50, -0.94), (0.52, -1.0), (0.47, -0.98), (0.32, -0.62), (0.0, -0.20)], 'bell', look, 28)
    bell.data.transform(Matrix.Translation(at) @ Matrix.Scale(size, 4))
    tongue = craft.rope([at - Vector((0, 0, size * 0.3)), at - Vector((0, 0, size * 1.02))], [size * 0.03, size * 0.09], 'bell tongue', clapper)
    return [bell, tack.ring(at + Vector((0, 0, size * 0.10)), Vector((0, 1, 0)), size * 0.13, size * 0.035, look, 'bell ring'), tongue]


def cloths(h, k):
    """The great cloth and the quilted pad on it: (things by kind, upper sides)"""
    pale, dark, gold = (0.62, 0.52, 0.34), (0.065, 0.022, 0.018), (0.56, 0.36, 0.10)
    if PEOPLE == 'Siam':  # over neck, shoulders and back, red and gold with a deep tasselled hem
        great = tack.spread(h, -1.06, 1.02, lambda t: 0.62 + 0.20 * smoothly(0.0, 0.35, t), saddlery.blanket('elephant cloth', (0.80, 0.80, 0.80), 0.25, threads=330, stripes=[(0.020, 0.034, gold), (0.044, 0.052, gold), (0.062, 0.120, dark), (0.082, 0.100, gold), (0.130, 0.144, gold), (0.24, 0.252, gold)]),
                            'elephant cloth', off=0.010, columns=97, rows=65, folds=0.014)
        hem, sheet = saddlery.finished(great, None, 0.008, 0.008, 0.16, (0.52, 0.30, 0.07), seed=4)
        return dict(great=([great, hem[0]], 'wool', 1000, None, 0.0, [sheet]), fringe=(hem[1:], 'wool', 0, None, 0.5)), [great], [sheet]
    if PEOPLE == 'Carthage':
        great = tack.spread(h, -0.98, 0.60, 0.80, saddlery.blanket('elephant cloth', (0.80, 0.80, 0.80), 0.45, threads=330, stripes=[(0.05, 0.10, pale)]), 'elephant cloth', off=0.010, columns=97, rows=65, folds=0.022)
        hem, sheet = saddlery.finished(great, None, 0.008, 0.008, 0.05, pale, seed=4)
        return dict(great=([great, hem[0]], 'wool', 1000, None, 0.0, [sheet]), fringe=(hem[1:], 'wool', 0, None, 0.5)), [great], [sheet]
    great = tack.spread(h, -0.74, 1.12, lambda t: 1.06 + 0.10 * math.sin(math.pi * t), saddlery.blanket('elephant cloth', (0.80, 0.80, 0.80), 0.35, threads=330, stripes=[(0.030, 0.042, gold), (0.055, 0.120, dark), (0.072, 0.082, pale), (0.095, 0.104, pale), (0.135, 0.147, gold), (0.205, 0.215, pale)]),
                        'elephant cloth', off=0.010, columns=97, rows=65, folds=0.020)
    hem, sheet = saddlery.finished(great, None, 0.008, 0.008, 0.075, pale, seed=4)
    def quilt(t, d):
        edge = smoothly(0.0, 0.07, t) * smoothly(1.0, 0.93, t) * smoothly(0.50, 0.42, d)
        lines = (abs(math.sin(t * math.pi * 14)) * abs(math.sin(d * math.pi / 0.098))) ** 0.45
        return 0.004 + edge * (0.034 + 0.030 * lines)
    pad = tack.spread(h, -0.60, 1.06, 0.50, saddlery.blanket('quilted pad', (0.56, 0.46, 0.31), 0.45, threads=420), 'quilted pad', off=0.020, columns=167, rows=81, folds=0.0, pad=quilt)
    rim, pad_sheet = saddlery.finished(pad, None, 0.010, 0.011, seed=7)
    return dict(great=([great, hem[0]], 'wool', 1000, None, 0.0, [sheet]), fringe=(hem[1:], 'wool', 0, None, 0.5), pad=([pad, rim[0]], 'linen', 800, None, 1.0, [pad_sheet])), [great, pad], [sheet, pad_sheet]


def ropes(h, k, over):
    """Girths around belly and pad, a breast band, a crupper under the tail, the mahout's neck rope, bells on both flanks"""
    low = h.at('body').z - 0.26
    lines, bells = [], []
    for y in {'India': (-0.50, 0.98), 'Siam': (-0.62, 0.94), 'Carthage': (-0.40,)}[PEOPLE]:
        for d in (-0.020, 0.018):
            points, _ = craft.around(over, (0, y + d, low), (0, 1, 0), count=110, off=0.015, reach=1.6, start=0.01)
            lines.append(craft.rope(points, 0.0165, 'girth rope', k['rope'], closed=True))
        for a in range(4):  # lashed where both strands meet above the cloth
            for s in (1, -1):
                hit, n, _, _ = over.ray_cast(Vector((s * 2.2, y, 2.28 + 0.012 * a)), Vector((-s, 0, 0)))
                if hit: lines.append(tack.ring(hit + n * 0.014, Vector((0.1 * s, 0, 1)).normalized(), 0.038, 0.007, k['rope'], 'lashing'))
    neck = []
    for d in (0.0, 0.034):
        points, _ = craft.around(h.bare, (0, -1.45 - d, 2.10), (0, 1.0, 0.08), count=90, off=0.016, reach=1.5)
        neck.append(craft.rope(points, 0.0150, 'neck rope', k['rope'], closed=True))
    breast, points, normals = tack.breast(h, -0.50 if PEOPLE != 'Carthage' else -0.42, k['dye'], wide=0.062, drop=0.10, over=over, off=0.012)
    hung = []
    for p, n in tack.along(points, normals, (0.26, 0.34, 0.42, 0.50, 0.58, 0.66, 0.74) if PEOPLE != 'Carthage' else ()): hung += _bell(p + n * 0.035 - Vector((0, 0, 0.045)), 0.085, k['brass'], k['iron'])
    rear = tack.crupper(h, {'India': 0.96, 'Siam': 0.92}[PEOPLE], k['dye'], wide=0.046, low=0.20, over=over, off=0.010)[0] if PEOPLE != 'Carthage' else []
    for s in (1, -1) if PEOPLE == 'India' else ():
        p, n = _cast(h, -0.47, 1.52, s, 0.055)
        hung += _bell(p, 0.17, k['brass'], k['iron'])
    if PEOPLE == 'Carthage': hung = _bell(points[len(points) // 2] + normals[len(points) // 2] * 0.06 - Vector((0, 0, 0.05)), 0.20, k['brass'], k['iron'])
    return dict(girths=(lines, 'linen', 760, None, 1.0), neck=(neck, 'linen', 260, 'neck', 1.0), breast=([*breast, *rear], 'wool', 760, None, 0.5), bells=(hung, 'bronze', 560, None, 1.0))


def frontlet(h, k):
    """Band across the brow with gilt discs, strings of beads hanging from it over the forehead, rings on the tusks"""
    def brow(x, z):
        hit, n, _, _ = h.tree.ray_cast(Vector((x, -4.0, z)), Vector((0, 1, 0)))
        return hit, n
    line = [brow(0.40 * (i / 20 - 1), 2.66 - 0.16 * abs(i / 20 - 1) ** 2) for i in range(41)]
    line = [(p, n) for p, n in line if p is not None]
    band = saddlery.strap([p + n * 0.013 for p, n in line], [n for _, n in line], 0.062, 0.007, 'brow band', k['dye'])
    gold = []
    for i in range(3, len(line) - 2, 5):
        p, n = line[i]
        gold.append(tack.disc(p + n * 0.021, n, 0.027, k['gold'], 'gilt disc'))
    beads = []
    for x, long in ((0.0, 0.40), (0.085, 0.31), (-0.085, 0.31), (0.170, 0.22), (-0.170, 0.22), (0.255, 0.14), (-0.255, 0.14)):
        z0 = 2.635 - 0.16 * (x / 0.40) ** 2
        count = round(long / 0.0165)
        for i in range(count):
            p, n = brow(x * (1 - 0.25 * i / count), z0 - 0.0165 * (i + 0.5))
            if p is None: continue
            r = 0.0085 if i % 5 else 0.0120
            bead = craft.lathe([(0.0, r), (r * 0.7, r * 0.7), (r, 0), (r * 0.7, -r * 0.7), (0.0, -r)], 'bead', k['gold'] if i % 5 == 0 else k['pearl'], 8)
            beads.append(craft.move(bead, at=p + n * (r + 0.002)))
        p, n = brow(x * 0.75, z0 - long - 0.030)
        if p is not None: gold.append(tack.disc(p + n * 0.010, n, 0.034 if x else 0.050, k['gold'], 'gilt pendant', 0.4))
    path = [Vector((x, y, z + 0.10 * ((-2.30 - y) / 0.96) ** 1.6 if y < -2.30 else z)) for x, y, z in elephant.TUSK]
    rings = []
    for s in (1, -1):
        for t in (0.9, 1.45, 2.15) if PEOPLE == 'India' else (0.75, 0.95, 1.9, 2.1):
            i = int(t)
            a, b = path[i], path[i + 1]
            c, way = a.lerp(b, t - i), (b - a).normalized()
            points, normals = craft.around(h.tree, (s * c.x, c.y, c.z), (s * way.x, way.y, way.z), count=40, off=0.003, reach=0.16)
            if len(points) > 30: rings += saddlery.strap(points, normals, 0.034, 0.005, 'tusk ring', k['brass'], closed=True)
    return dict(brow=(band, 'wool', 200, 'poll', 0.5), gold=(gold, 'bronze', 260, 'poll', 1.0), beads=(beads, 'horn', 320, 'poll', 1.0), rings=(rings, 'bronze', 190, 'poll', 1.0))


def ear_tassels(h, k):
    """Long white ones of yak's hair that hang before the ears from the band across the brow"""
    out, cores = [], []
    for s in (1, -1):
        hit, n, _, _ = h.tree.ray_cast(Vector((s * 2.0, -1.90, 2.52)), Vector((-s, 0, 0)))
        top = hit + n * 0.030
        path = [top + n * 0.010, top + n * 0.050 - Vector((0, 0, 0.10)), top + n * 0.050 - Vector((0, 0, 0.30)), top + n * 0.040 - Vector((0, 0, 0.50)), top + n * 0.030 - Vector((0, 0, 0.66))]
        lot = horse_hair.brush(path, [0.022, 0.045, 0.060, 0.055, 0.020], (0.68, 0.64, 0.55), 6000, 9, 0.002, 0.006, kind='tassel', fray=0.35)
        out += [lot.curves(), lot.bands(420, 0.012, turn=0.25)]
        out[-1]['bake only'] = True
        cores.append(craft.rope(path, [0.024, 0.048, 0.062, 0.052, 0.014], 'tassel core', None, sides=1))
        cores[-1].hide_render = True
        cap = craft.lathe([(0.0, 0.030), (0.022, 0.024), (0.032, 0.0), (0.034, -0.035), (0.028, -0.040)], 'tassel cap', k['gold'], 24)
        out.append(craft.move(cap, at=path[0]))
    return dict(tassels=([*out, *cores], 'wool', 300, 'poll', 1.0))


# --- The crew

def goad(r, k):
    """Ankusha: a spike ahead and a hook that looks back, on a shaft as long as a forearm"""
    shaft = craft.rope([(0, 0, -0.130), (0, 0, 0.100), (0, 0, 0.395)], [0.0125, 0.0115, 0.0110], 'goad shaft', k['wood'])
    bits = [shaft]
    for z in (-0.125, 0.085, 0.385): bits.append(craft.lathe([(0.0115, z - 0.014), (0.0165, z - 0.010), (0.0165, z + 0.010), (0.0115, z + 0.014)], 'goad ferrule', k['brass'], 20))
    bits.append(craft.lathe([(0.0, 0.535), (0.0050, 0.500), (0.0095, 0.455), (0.0070, 0.420), (0.0135, 0.402), (0.0135, 0.390), (0.0, 0.388)], 'goad spike', k['iron'], 16))
    hook = [(0, 0.000, 0.412), (0, 0.028, 0.436), (0, 0.062, 0.438), (0, 0.090, 0.412), (0, 0.098, 0.372), (0, 0.090, 0.338)]
    bits.append(craft.rope(hook, [0.0095, 0.0090, 0.0082, 0.0066, 0.0045, 0.0012], 'goad hook', k['iron'], flat=0.75))
    at = grasp(*held(r.rig, 'R'))
    for t in bits: t.data.transform(at)
    r.put('goad', *bits)
    r.simple(bits[:4], 90, 'wood', 'foreR', alone=True, reach=0.006)
    r.simple(bits[4:], 110, 'iron', 'foreR', alone=True, reach=0.006)


def glaive(r, k):
    """Ngao: a long shaft lacquered red, a broad blade that curves back, with a hook at its foot to steer the animal. The left hand holds it half a metre further up"""
    low, high = -0.62, 1.26
    shaft = craft.rope([(0, 0, low), (0, 0, 0.3), (0, 0, high)], [0.0155, 0.0165, 0.0150], 'glaive shaft', M.wood('lacquered shaft', (0.20, 0.022, 0.015), 0.32, stretch=(30, 30, 30)))
    bits = [shaft]
    for z, h in ((low, 0.050), (0.86, 0.030), (1.02, 0.030), (high - 0.02, 0.070)): bits.append(craft.lathe([(0.0160, z - h / 2), (0.0215, z - h / 2 + 0.006), (0.0215, z + h / 2 - 0.006), (0.0160, z + h / 2)], 'glaive ferrule', k['gold'], 20))
    b, rings = bmesh.new(), []
    for i in range(25):  # back and edge of the blade, thick at its back
        t = i / 24
        back = Vector((0, 0.020 + 0.115 * t ** 2.1, high + 0.50 * t))
        wide = (0.040 + 0.045 * math.sin(math.pi * min(1, t * 0.72 + 0.10))) * (1 - smoothly(0.72, 1.0, t)) + 0.0015
        edge = back + Vector((0, -wide, 0.020 * t))
        th = 0.0042 * (1 - 0.7 * t)
        rings.append([b.verts.new(p) for p in (back + Vector((th, 0, 0)), back.lerp(edge, 0.55) + Vector((th * 0.75, 0, 0)), edge, back.lerp(edge, 0.55) - Vector((th * 0.75, 0, 0)), back - Vector((th, 0, 0)))])
    for p, q in zip(rings, rings[1:]):
        for j in range(5): b.faces.new((p[j], p[(j + 1) % 5], q[(j + 1) % 5], q[j]))
    b.faces.new(rings[0][::-1]), b.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    blade = craft.from_bmesh(b, 'glaive blade', k['iron'])
    hook = craft.rope([(0, 0.016, high + 0.010), (0, 0.046, high + 0.004), (0, 0.072, high - 0.018), (0, 0.076, high - 0.050)], [0.0090, 0.0080, 0.0058, 0.0012], 'glaive hook', k['iron'], flat=0.7)
    at = grasp(*held(r.rig, 'R'))
    for t in (*bits, blade, hook): t.data.transform(at)
    r.put('glaive', *bits, blade, hook)
    r.simple(bits, 170, 'wood', 'foreR', alone=True, reach=0.006)
    r.simple([blade, hook], 120, 'iron', 'foreR', alone=True, reach=0.006)
    return at @ Vector((0, 0, 0.47))


def javelin(r, k, long=1.45):
    shaft = craft.rope([(0, 0, -0.52 * long), (0, 0, 0), (0, 0, 0.42 * long)], [0.0070, 0.0100, 0.0080], 'javelin shaft', k['wood'])
    z = 0.42 * long
    head = craft.lathe([(0.0, z + 0.200), (0.0060, z + 0.165), (0.0150, z + 0.090), (0.0085, z + 0.050), (0.0100, z + 0.030), (0.0105, z - 0.030), (0.0080, z - 0.032)], 'javelin head', k['iron'], 20)
    for v in head.data.vertices:
        if v.co.z > z + 0.045: v.co.y *= 0.28
    bind = craft.rope([(0.0125 * math.cos(a), 0.0125 * math.sin(a), -0.03 + 0.0011 * a) for a in [i * math.pi / 6 for i in range(110)]], 0.0026, 'javelin grip', k['hide'])
    at = grasp(*held(r.rig, 'R'))
    for t in (shaft, head, bind): t.data.transform(at)
    r.put('javelin', shaft, head, bind)
    r.simple([shaft, bind], 70, 'wood', 'foreR', alone=True, reach=0.006)
    r.simple([head], 60, 'iron', 'foreR', alone=True, reach=0.006)


def fans(r, k):
    """Bundles of peacock tail feathers on short handles, with which the man behind the king gives signs"""
    green, bronze, blue = M.plain('peacock green', (0.045, 0.080, 0.022), 0.45), M.plain('peacock bronze', (0.230, 0.105, 0.022), 0.38), M.plain('peacock blue', (0.006, 0.045, 0.150), 0.30)
    for s in 'RL':
        things, low = [], bmesh.new()
        things.append(craft.rope([(0, 0, -0.10), (0, 0, 0.05), (0, 0, 0.20)], [0.014, 0.0125, 0.0120], 'fan handle', k['wood']))
        things.append(craft.lathe([(0.0125, 0.150), (0.0200, 0.160), (0.0220, 0.200), (0.0120, 0.215)], 'fan binding', k['red'], 20))
        for i in range(34):
            a, lift = math.radians(-54 + 108 * i / 33), (-0.012, 0.004, -0.004, 0.012)[i % 4]
            long = (0.45, 0.39, 0.33, 0.27)[i % 4] * (1 + 0.03 * math.sin(i * 2.3))
            way, across = Vector((math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, -math.sin(a)))
            foot = Vector((0, lift * 0.4, 0.195))
            things.append(craft.rope([foot, foot + way * long * 0.5, foot + way * long * 0.9], [0.0022, 0.0016, 0.0008], 'quill', k['linen'], sides=1))
            for look, start, end, wide, up in ((green, 0.18, 1.0, 0.0265, 0.0), (bronze, 0.76, 0.985, 0.0225, 0.0), (blue, 0.82, 0.955, 0.0130, 0.0)):
                b = bmesh.new()
                row = []
                for j in range(13):
                    t = j / 12
                    c = foot + way * long * (start + (end - start) * t) + Vector((0, lift, 0))
                    w = wide * math.sin(math.pi * min(1, 0.04 + 0.96 * t ** (1.9 if look is green else 1.0))) ** 0.7
                    row.append((b.verts.new(c - across * w), b.verts.new(c + across * w)))
                for p, q in zip(row, row[1:]): b.faces.new((p[0], p[1], q[1], q[0]))
                leaf = craft.from_bmesh(b, 'feather', look)
                craft.modify(leaf, 'SOLIDIFY', thickness={green: 0.0012, bronze: 0.0030, blue: 0.0046}[look], offset=0)  # the eye shows on both sides
                craft.settle(leaf)
                things.append(leaf)
        grid = []
        for j in range(4):
            row = []
            for i in range(9):
                a, q = math.radians(-58 + 116 * i / 8), (0.04, 0.20, 0.36, 0.455)[j]
                row.append(low.verts.new((math.sin(a) * q, 0.0, 0.195 + math.cos(a) * q)))
            grid.append(row)
        for p, q in zip(grid, grid[1:]):
            for i in range(8): low.faces.new((p[i], p[i + 1], q[i + 1], q[i]))
        flat = craft.from_bmesh(low, 'low fan')
        at = grasp(*held(r.rig, s))
        for t in (*things, flat): t.data.transform(at)
        flat.hide_render = True
        r.put('fan', *things)
        r.piece(lambda flat=flat: flat, things[2:], 'linen', 'fore' + s, alone=True, reach=0.030)
        r.simple(things[:2], 50, 'wood', 'fore' + s, alone=True, reach=0.006, far=False)


def _earrings(r, k):
    for s in 'LR':
        c = r.at('eye.' + s)
        side = 1 if s == 'L' else -1
        hit, n, _, _ = r.tree.ray_cast(Vector((side * 0.3, c.y + 0.100, c.z - 0.040)), Vector((-side, 0, 0)))
        if hit is None: continue
        r.put('rings', tack.ring(hit + Vector((side * 0.004, 0, -0.016)), Vector((0.3 * side, 1, 0)).normalized(), 0.015, 0.0034, k['gold'], 'earring'))
        r.simple(r.parts['rings'][-1:], 24, 'bronze', 'head', alone=True, reach=0.004, far=False)


def dressed(name, k, r):
    if name in ('king', 'signaller', 'steersman'): return _siamese(name, k, r)
    if name == 'driver': return _african(k, r)
    r.waist = r.waist + Vector((0, 0, 0.050))  # above the crease of the belly
    if name == 'mahout':
        r.lap(k['linen'], long=0.44, trim=(0.06, k['red']), name='lap', triangles=520, steep=0.30, folds=13)
        r.belt(k['red'], wide=0.065, knot=True, made_of='wool', triangles=200)
        r.cuff(k['gold'], 'R', far=0.045, made_of='bronze', triangles=60)
        r.cuff(k['gold'], 'L', far=0.045, made_of='bronze', triangles=60)
        turban(r, k['cream'], wraps=7, end=0.26)
    elif name == 'guard':
        r.lap(k['indigo'], long=0.46, trim=(0.06, k['cream']), name='lap', triangles=520, steep=0.30, folds=11)
        r.belt(k['cream'], wide=0.070, knot=True, made_of='wool', triangles=200)
        r.strap(k['leather'], 'L', wide=0.050, on='torso', low=0.055)
        r.cuff(k['gold'], 'R', far=0.045, made_of='bronze', triangles=60)
        r.cuff(k['leather'], 'L', far=0.095)
        turban(r, k['cream'], wraps=6, pleats=3, end=0.22)
    else:
        r.shirt(k['cream'], sleeve=0.50, slack=0.03, triangles=800, loose=0.0, belted=0.0)
        r.lap(k['linen'], long=0.50, trim=(0.07, k['dye']), trim_team=0.5, name='lap', triangles=560, steep=0.30, folds=12)
        r.belt(k['dye'], wide=0.085, knot=True, made_of='wool', team=0.0, triangles=220)
        r.strap(k['leather'], 'R', wide=0.040, on='torso', low=0.055)
        r.cuff(k['leather'], 'L', far=0.105)
        r.cuff(k['gold'], 'R', far=0.045, made_of='bronze', triangles=60)
        turban(r, k['dye'], wraps=9, end=0.30, team=0.0)
        bows.case(r, r.waist + Vector((-0.215, 0.050, -0.070)), (26, 8, 0), 0.60, 0.115, 0.085, saddlery.leather('quiver', (0.24, 0.085, 0.036), 0.5), k['leather'], arrows=10, name='quiver', decorated=(0.35, 0.65))
    _earrings(r, k)
    r.brows()
    if name == 'archer':
        r.beard(0.050)
        r.mass(190, locks=9, size=0.40, lift=0.002)
    if name == 'mahout': goad(r, k)
    elif name == 'guard': javelin(r, k, 1.70)
    else: bows.bow(r, k['bamboo'], None, M.hide('grip', (0.17, 0.060, 0.030)), half=0.66, brace=0.165, wide=0.026, head=k['iron'], long=0.78, seed=5, bands=(-0.5, 0.5))
    r.finish()
    return r


def _siamese(name, k, r):
    r.waist = r.waist + Vector((0, 0, 0.050))
    green, dark = saddlery.wool('green silk', (0.030, 0.095, 0.050), 1300), saddlery.wool('dark war coat', (0.040, 0.026, 0.032), 1300)
    king = name == 'king'
    r.trousers(k['red'] if king else green, 0.030, bottom=0.25, triangles=460, folds=0.014)
    r.shirt(dark if king else k['dye'], sleeve=1.72 if king else 0.60, slack=0.03, triangles=900, loose=0.0, belted=0.0, team=1.0 if king else 0.0)
    if king: chariot._scales(r, saddlery.leather('red lacquer', (0.26, 0.030, 0.020), 0.35), k['gold'], M.plain('scale cord', (0.35, 0.05, 0.03), 0.8))
    r.lap(dark if king else k['dye'], long=0.27, trim=(0.18, k['yellow']), name='lap', triangles=420, steep=0.30, folds=10, team=1.0 if king else 0.0, trim_team=0.5)
    r.belt(k['dye'], wide=0.075, knot=True, made_of='wool', team=0.5 if king else 1.0, triangles=220)
    if king:
        for s in 'LR': r.cuff(k['gold'], s, far=0.060, made_of='bronze', triangles=70)
        brimmed(r, saddlery.leather('black lacquer', (0.022, 0.018, 0.018), 0.25, 0.9), k['gold'])
    else: turban(r, k['red'], wraps=5, pleats=3, rise=0.55, end=0.20)
    r.brows()
    r.hair(long=0.030, lift=0.20, curl=0.05, count=2400, triangles=300, few=50)
    r.mass(190, locks=16)
    mark = None
    if king: mark = glaive(r, k)
    elif name == 'steersman': goad(r, k)
    else: fans(r, k)
    r.finish()
    r.mark = mark
    return r


def _african(k, r):
    r.waist = r.waist + Vector((0, 0, 0.050))
    cream = saddlery.wool('tunic wool', (0.56, 0.47, 0.33))
    r.shirt(cream, sleeve=0.55, slack=0.04, triangles=800)
    r.lap(cream, long=0.46, trim=(0.10, k['dye']), trim_team=0.0, name='lap', triangles=520, steep=0.30, folds=10)
    r.belt(k['leather'], wide=0.042, buckle=k['brass'], knot=False, triangles=180)
    r.cuff(k['leather'], 'R', far=0.085)
    r.brows()
    r.hair(long=0.045, lift=0.35, curl=0.9, count=3200, triangles=480, few=60)
    r.mass(300, locks=24)
    r.beard(0.040)
    r.mass(170, locks=9, size=0.38, lift=0.002)
    r.band(k['dye'], wide=0.022, off=0.014, team=0.5)
    r.cloak(k['dye'], long=0.72, team=0.0, trim=(0.06, cream), trim_team=1.0, clasp=k['brass'])
    javelin(r, k)
    r.finish()
    return r


class Names(dict):
    """Bones of a person → those of one of the crew; what sits still goes with the bone they sit on"""
    def __init__(self, prefix, on):
        super().__init__({b: prefix + b for b in ARMS})
        self.update({'handR': prefix + 'foreR', 'handL': prefix + 'foreL', 'hair': prefix + 'head', 'cloak': prefix + 'torso', 'string': 'string', 'arrow': 'arrow'})
        self.on = on

    def __missing__(self, b): return self.on


_made = None


def build(k=0):
    global _made
    looks = _looks()
    looks['yellow'] = saddlery.wool('yellow silk', (0.60, 0.40, 0.10), 1300)
    looks['pearl'] = M.plain('pearl', (0.74, 0.68, 0.58), 0.28)
    h = elephant.Elephant(**ANIMALS[PEOPLE])
    h.light = maps.duplicate([h.body], 'light body')  # half a million points with their weights, several times over, do not fit into the memory
    h.light.vertex_groups.clear()
    craft.modify(h.light, 'DECIMATE', ratio=0.20)
    craft.settle(h.light)
    h.light.hide_render = True
    h.WIDE, h.bare = 1.5, _without_ears(h)
    kinds, on_back, sheets = cloths(h, looks)
    shape = craft.join([maps.duplicate([h.light], 'x'), *(maps.duplicate([t], 'x') for t in on_back)], 'under saddle')
    over = craft.tree_of(shape)
    bpy.data.objects.remove(shape)
    kinds.update(ropes(h, looks, over))
    if PEOPLE != 'Carthage': kinds.update(frontlet(h, looks))
    if PEOPLE == 'Siam': kinds.update(ear_tassels(h, looks))
    solid = [h.light, *on_back]
    under = maps.duplicate([h.earless, *on_back, *kinds['girths'][0], *kinds['neck'][0]], 'mount')
    made = [under]
    people = {}
    for i, (prefix, (name, at, on, turned)) in enumerate(CREW[PEOPLE].items()):
        place = Matrix.Translation((0, at, 0)) @ Matrix.Rotation(math.radians(turned), 4, 'Z') @ Matrix.Translation((0, -at, 0)) @ Matrix.Scale(1 / SCALE, 4)
        tree, lies, over_ = craft.tree_of(under), solid, sheets
        if turned or SCALE != 1:  # everybody is made looking ahead and at their own size, on a copy of the animal that is turned and as small as it is to them, and then put in their place
            back = place.inverted()
            def other(t):
                made.append(maps.duplicate([t], 'other ' + t.name.split('.')[0]))
                made[-1].data.transform(back)
                made[-1].hide_render = True
                return made[-1]
            tree, lies, over_ = craft.tree_of(other(under)), [other(t) for t in solid], [other(t) for t in sheets]
        r = Rider(MEN[PEOPLE][name], i, tree, lies, 'neck' if on == 'neck' else 'kneel', at=at * SCALE, above=0.006, sheets=over_, elbows=12)
        print(name, 'thighs and calves', r.opened, 'sits at', [round(c, 3) for c in r.waist])
        people[prefix] = dressed(name, looks, r)
        r.place = place
    for t in (*made, h.earless, h.light): bpy.data.meshes.remove(t.data)  # and with it the object
    thing = machine.Thing()
    for kind, (things, *_) in kinds.items(): thing.put('tack ' + kind, *things)
    for kind, things in h.parts.items(): thing.put('horse ' + kind, *things)
    for kind, things in thing.parts.items():
        for t in things:
            if t.type == 'MESH' and not kind.startswith('horse'): saddlery.boxed(t)
    for r in people.values():
        for kind, things in r.parts.items():
            for t in things:
                if t.type == 'MESH' and kind not in ('body', 'eyes'): saddlery.boxed(t)
    at = {b: h.at(b) for b in rigging.BONES if b in h.rig.data.bones}
    for p, r in people.items():
        for b, j in {'torso': 'spine04', 'head': 'neck02', **{x + s: f'{y}.{s}' for s in 'RL' for x, y in (('arm', 'upperarm01'), ('fore', 'lowerarm01'), ('hand', 'wrist'))}}.items(): at[p + b] = r.place @ r.at(j)
    if '' in people:
        full = people[''].rig
        at.update(string=bows._in_bow(full, (0, 0.165, 0.012)), arrow=bows._in_bow(full, (bows.REST.x * 0.3, 0.165, 0.016)), rest=bows._in_bow(full, bows.REST), nock=archer._nock(full))
    if PEOPLE == 'Siam':  # his left hand is led by the middle of the fist, which slides to its place on the shaft
        king = people['b_']
        at.update({'b_handL': held(king.rig, 'L')[0], 'mark': king.mark})
    h.rig['points'] = json.dumps({p: list(r.place.to_3x3() @ held(r.rig, 'R')[1]) for p, r in people.items()})
    h.rig['joints'] = json.dumps({b: list(p) for b, p in at.items()})
    h.rig['stands'] = json.dumps({p: list(r.place @ r.at('spine05')) for p, r in people.items()})
    h.rig['thumbs'] = json.dumps({p: list(r.place.to_3x3() @ held(r.rig, 'L')[1]) for p, r in people.items()})
    _made = dict(h=h, kinds=kinds, people=people, looks=looks, thing=thing)
    return h.body, None, thing.parts


def joints(full=None):
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and 'joints' in o)
    at = {b: Vector(p) for b, p in json.loads(rig['joints']).items()}
    return {b: at[b] for b in rigging.BONES}


def pieces(body, rig, parts, k):
    from unit import Piece
    h, kinds, thing = _made['h'], _made['kinds'], _made['thing']
    for o in bpy.data.objects:
        if o.type == 'CURVES': o.hide_render = True
    for kind in parts: parts[kind] = [t for t in parts[kind] if t.type == 'MESH']
    for r in _made['people'].values():
        for kind in r.parts: r.parts[kind] = [t for t in r.parts[kind] if t.type == 'MESH']
    saddlery.coarser([t for things in [*parts.values(), *(x for r in _made['people'].values() for x in r.parts.values())] for t in things])
    on, out = mounted.coat_weights(h.body), []
    low = maps.duplicate([h.body], 'low horse')
    craft.modify(low, 'DECIMATE', ratio=0.10)
    craft.settle(low)
    for a in [a.name for a in low.data.color_attributes]: low.data.color_attributes.remove(low.data.color_attributes[a])
    regions = [(lambda p: abs(p.x) > 0.47 and -1.95 < p.y < -0.95 and p.z > 1.70, 1000), (lambda p: p.y < -2.22 and p.z < 1.95, 1900), (lambda p: p.y < -1.55, 1500), (lambda p: p.z < 0.20, 900), (lambda p: p.z < 1.25, 1500), (lambda p: True, 2400)]
    out.append(Piece(maps.thin(low, 9200, regions), [h.body], 'leather', on, reach=0.020))
    out.append(Piece(maps.thin(maps.duplicate(h.parts['eyes'], 'low horse eyes'), 150), list(h.parts['eyes']), 'wet', 'poll', far=False, reach=0.005))
    lot, bend = h.groom()['tail'], h.at('tail2')
    for o in bpy.data.objects:
        if o.type == 'CURVES': o.hide_render = True
    def hangs(p, w=None):
        x = max(0.0, min(1.0, 0.5 + (bend.z + 0.05 - p.z) / 0.30))
        return {'tail': 1 - x, 'tail2': x}
    brush = mounted._closed(lot, 150, 'tail', h.size)
    out.append(Piece(brush, [lot.bands(1600, 0.016, turn=0.16), mounted.backed(brush, M.plain('between the hair of the tail', (0.03, 0.024, 0.020), 0.9), 0.008)], 'fur', hangs, reach=0.030))
    out.append(Piece(maps.thin(maps.duplicate(h.parts['cord'], 'low cord'), 150), list(h.parts['cord']), 'leather', hangs, reach=0.010))
    for kind, (things, made_of, triangles, bone, team, *shape) in kinds.items():
        if not triangles: continue
        solid = [t for t in (shape[0] if shape else things) if t.type == 'MESH' and 'stitches' not in t.name and t.name.split('.')[0] not in ('bell tongue',)]
        out.append(Piece(maps.thin(maps.duplicate(solid, 'low ' + kind), triangles), [t for t in (*things, *(kinds['fringe'][0] if kind == 'great' else ())) if t.type == 'MESH'], made_of, bone or on, team=team, reach=0.022 if kind in ('great', 'pad') else 0.012, far=kind not in ('beads', 'gold', 'rings'), alone=kind in ('bells', 'rings', 'beads', 'gold')))
    for p in out:
        if maps.count(p.low) > 40: maps.charts(p.low)
    for prefix, r in _made['people'].items():
        group = machine.crewman(thing, r, r.place, Names(prefix, CREW[PEOPLE][prefix][2]), 4400, kept=('low stave', 'low string', 'low beard'))
        for p in group:
            if not p.hair and maps.count(p.low) > 40: maps.charts(p.low)
        face, hands = r.head.z - 0.03, [Vector((5.0 * thing.crew, 0, 0)) + r.at('finger3-1.' + s) for s in 'RL']
        group[0].small = lambda c, face=face, hands=hands: 2.0 if c.z > face else 1.3 if min((c - h).length for h in hands) < 0.12 else 1.0
        out += group
    for p in out:
        share = SHARES.get(p.low.name.split('.')[0][4:])
        if share: p.small = share
    out[0].small = lambda c: 0.85 if c.y < -1.5 and c.z > 1.5 else 0.42
    return out


# How much larger than on the thing itself its part of the pictures is: an elephant has ten times the skin of a man
SHARES = {'great': 0.50, 'pad': 0.50, 'girths': 0.7, 'breast': 0.7, 'bells': 1.0, 'eyes': 2.2, 'horse eyes': 2.0, 'beard': 1.6, 'turban': 1.3, 'brow': 1.0}


# --- How they move

def armature(full=None):
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and 'joints' in o)
    at = {b: Vector(p) for b, p in json.loads(rig['joints']).items()}
    for o in [o for o in bpy.data.objects if o.type in ('MESH', 'CURVES')]: bpy.data.objects.remove(o)
    rig.name = 'rig'
    for b in rig.data.bones: b.inherit_scale = 'FULL'
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bones = rig.data.edit_bones
    def new(name, head, tail, parent=None, deform=True):
        e = bones.new(name)
        e.head, e.tail, e.use_deform = head, tail, deform
        if parent: e.parent = bones[parent]
        return e
    for p, (_, _, on, _) in CREW[PEOPLE].items():
        for b, parent in zip(ARMS, (None, 'torso', 'torso', 'armR', 'torso', 'armL')):
            end = {'torso': 'head', 'armR': 'foreR', 'armL': 'foreL', 'foreR': 'handR', 'foreL': 'handL'}.get(b)
            new(p + b, at[p + b], at[p + end] if end else at[p + b] + Vector((0, 0, 0.2)), p + parent if parent else on)
        for s, x in (('L', 1), ('R', -1)):
            new(f'{p}hand.ik.{s}', at[f'{p}hand{s}'], at[f'{p}hand{s}'] + Vector((0, 0, 0.08)), on, False)
            new(f'{p}elbow.{s}', at[f'{p}fore{s}'] + Vector((0.1 * x, 0.40, -0.1)), at[f'{p}fore{s}'] + Vector((0.1 * x, 0.40, -0.02)), on, False)
    shoots = 'string' in at
    if 'mark' in at: new('mark', at['mark'], at['mark'] + Vector((0, 0, 0.05)), 'b_foreR', False)
    if shoots:
        new('string', at['string'], at['string'] + Vector((0, 0, 0.09)), 'foreL')
        new('arrow', at['arrow'], at['rest'], 'string')
        new('nock', at['nock'], at['nock'] + Vector((0, 0, 0.05)), 'foreR', False)
        new('rest', at['rest'], at['rest'] + Vector((0, 0, 0.05)), 'foreL', False)
        new('spent', Vector((0, -3, -9)), Vector((0, -3, -8.9)), None, False)
    bpy.ops.object.mode_set(mode='POSE')
    for p in CREW[PEOPLE]:
        for s in 'LR':
            c = rig.pose.bones[f'{p}fore{s}'].constraints.new('IK')
            c.target, c.subtarget, c.pole_target, c.pole_subtarget, c.chain_count = rig, f'{p}hand.ik.{s}', rig, f'{p}elbow.{s}', 2
            c.pole_angle = _pole_angle(rig, f'{p}arm{s}', f'{p}fore{s}', f'{p}elbow.{s}')
    if 'mark' in at:
        c = rig.pose.bones['b_hand.ik.L'].constraints.new('COPY_LOCATION')
        c.name, c.target, c.subtarget = 'grips', rig, 'mark'
    for bone, name, kind, target, influence in (('string', 'drawn', 'COPY_LOCATION', 'nock', 0), ('arrow', 'aimed', 'DAMPED_TRACK', 'rest', 1), ('arrow', 'hidden', 'COPY_LOCATION', 'spent', 1)) if shoots else ():
        c = rig.pose.bones[bone].constraints.new(kind)
        c.name, c.target, c.subtarget, c.influence = name, rig, target, influence
        if kind == 'DAMPED_TRACK': c.track_axis = 'TRACK_Y'
    for b in rig.pose.bones: b.rotation_mode = 'QUATERNION'
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    return rig


class Poser(chariot.Poser):
    """Animal and crew. Places of hands: (aside, up, ahead) in metres from the seat of each, in the frame of the bone they sit on"""
    def __init__(self, rig, grips=None):
        super().__init__(rig, grips)
        if 'string' not in rig.data.bones: self.pulls = {}
        if 'mark' in rig.data.bones: self.pulls = {'grips': ('b_hand.ik.L', 'grips', 1.0)}
        self.points = {p: Vector(v).normalized() for p, v in json.loads(rig['points']).items()}  # what the right hand holds, at rest
        self.STANDS = {p: Vector(v) for p, v in json.loads(rig['stands']).items()}
        self.CARRIES = {p: c[2] for p, c in CREW[PEOPLE].items()}
        self.turned = {p: Matrix.Rotation(math.radians(c[3]), 3, 'Z') for p, c in CREW[PEOPLE].items()}
        self.CONTROLS = tuple(p + b for p in self.STANDS for b in ('torso', 'head', 'hand.ik.L', 'hand.ik.R', 'elbow.L', 'elbow.R'))

    def _seen(self, who, v, size=1.0):
        """(aside, up, ahead) as they see it → as the animal does"""
        q = self.turned[who] @ Vector((v[0], -v[2], v[1])) * size
        return q.x, q.z, -q.y

    def reach(self, who, side, at, pole, upright=None):
        super().reach(who, side, self._seen(who, at, 1 / SCALE), self._seen(who, pole, 1 / SCALE), self._seen(who, upright) if upright else None)

    def crew(self, who, lean=0.0, twist=0.0, tilt=0.0, look=(0, 0, 0)):
        for bone, (x, y, z) in (('torso', (lean, twist, tilt)), ('head', look)):
            m, way = Matrix.Rotation(math.radians(y), 3, 'Z') @ Matrix.Rotation(math.radians(x), 3, 'X') @ Matrix.Rotation(math.radians(z), 3, 'Y'), self.turned[who]
            rest = self.rig.data.bones[who + bone].matrix_local.to_3x3()
            self.p[who + bone].rotation_quaternion = (rest.inverted() @ way @ m @ way.transposed() @ rest).to_quaternion()

    def aim(self, who, side, at, pole, want, fine=4):
        """As reach(), the elbow where what the hand holds points the [want] way, (aside, up, ahead), as well as it can"""
        stand, keep = self.STANDS[who], self.thumb[who]
        if side == 'R': self.thumb[who] = self.points[who]
        self.reach(who, side, at, pole, upright=want)
        self.thumb[who] = keep

    def trunk(self, down=0.0, tip=0.0, left=0.0, tip_left=0.0):
        """[down]: towards the chest, less than 0 up and ahead"""
        self.horse.turn('trunk', down=down, left=left)
        self.horse.turn('trunkTip', down=tip, left=tip_left)

    def ears(self, out=0.0, other=None):
        """Away from the neck"""
        self.horse.turn('earL', left=-out)
        self.horse.turn('earR', left=out if other is None else other)


def sampled(rig, act, fps=30, step=2):
    scene, axes = bpy.context.scene, mounted.AXES
    rig.animation_data.action = act
    if hasattr(rig.animation_data, 'action_slot') and act.slots: rig.animation_data.action_slot = act.slots[0]
    last = act['seconds'] * fps
    frames = [last * i / 24 for i in range(25)] if act.name.startswith('gait') else [*range(0, round(last), step), last]
    out = []
    for frame in frames:
        scene.frame_set(int(frame), subframe=frame % 1)
        bpy.context.view_layer.update()
        row = {}
        for b, (parent, _) in rigging.BONES.items():
            if parent: local, moved = _against(rig, b, parent)
            else: local, moved = rigging.action.poser._whole(b), rig.pose.bones[b].matrix.translation - rig.data.bones[b].head_local
            q = (axes @ local @ axes.transposed()).to_quaternion()
            row[b] = ((q.x, q.y, q.z, q.w), tuple(axes @ moved) if b in ('body', 'string', 'arrow') else None)
        out.append((frame / fps, row))
    return out


def _third(p, lean=0.0, look=(0, 0, 0), limp=0.0):
    """The last man: in India back to back with the archer, a javelin upright beside him; in Siam over the hips with the goad, one hand on the girth"""
    if 'd_' not in p.STANDS: return
    p.crew('d_', lean=4 + lean + 20 * limp, twist=0.4 * look[1], tilt=8 * limp, look=(look[0] + 16 * limp, 0.6 * look[1], look[2]))
    p.reach('d_', 'L', (0.180, 0.075, 0.300), (0.55, -0.35, -0.35))
    p.aim('d_', 'R', (-0.255, 0.190 - 0.05 * limp, 0.250 + 0.05 * limp), (-0.60, -0.40, -0.30), (-0.10, 1.0, 0.10 + 0.8 * limp) if PEOPLE == 'India' else (-0.05, 0.85, 0.50))


def _armed(p, lean=0.0, twist=0.0, look=(0, 0, 0), hand=(-0.235, 0.150, 0.235), want=(0.62, 0.52, 0.58), more=0.0):
    """The king: the glaive across his body, its blade ahead to the left. The driver of Carthage: a javelin upright on his thigh, the left hand on the rope"""
    p.crew('b_', lean=4 + lean, twist=twist, look=look)
    if 'mark' in p.rig.data.bones:
        p.aim('b_', 'R', hand, (-0.55, -0.35, -0.35), want)
        p.reach('b_', 'L', (0.15, 0.35, 0.45), (0.60, -0.45, -0.20))
    else:
        p.reach('b_', 'L', (0.115, 0.165, 0.335), (0.55, -0.50, -0.30))
        p.aim('b_', 'R', hand, (-0.60, -0.40, -0.30), want)
    _third(p, 0.6 * lean, (0, 0.5 * look[1], 0), max(0.0, (look[0] - 12) / 8))


def _signs(p, lean=0.0, twist=0.0, look=(0, 0, 0), right=0.0, left=0.0):
    """He holds his fans before him; [right], [left]: how far each is raised"""
    if 'c_' not in p.STANDS: return
    p.crew('c_', lean=3 + lean, twist=twist, look=look)
    for s, k, up in (('R', -1, right), ('L', 1, left)): p.reach('c_', s, (k * (0.235 + 0.10 * up), 0.280 + 0.36 * up, 0.330 - 0.05 * up), (k * 0.60, -0.40, -0.25))


def _drive(p, lean=0.0, twist=0.0, look=(0, 0, 0), goad=0.0, prod=0.0, limp=0.0):
    """The mahout: left hand on the neck rope, the goad in the right one over his thigh; [goad]: lifted, [prod]: put to the animal's head"""
    p.crew('b_', lean=5 + lean + 14 * prod, twist=twist - 10 * prod, look=(look[0] - 4 - 8 * prod, look[1], look[2]))
    p.reach('b_', 'L', (0.115, 0.165, 0.335), (0.55, -0.50, -0.30))
    p.reach('b_', 'R', (-0.285 + 0.03 * prod, 0.262 + 0.24 * goad + 0.20 * prod, 0.285 + 0.04 * goad + 0.17 * prod), (-0.60, -0.40, -0.30))
    _third(p, -0.6 * lean, (0, -25 + look[1], 0), limp)


def _wait(p, lean=0.0, twist=0.0, look=(0, 20, 0), up=0.0, drawn=True):
    """The archer with the bow across his lap, an arrow on its string"""
    p.crew('', lean=3 + lean, twist=twist, look=(look[0] - lean * 0.5, look[1], look[2]))
    p.reach('', 'L', (0.215, 0.285 + up, 0.420), (0.55, -0.45, -0.25), upright=(0.45, 0.85, 0.30))
    p.reach('', 'R', (-0.030, 0.300 + up, 0.300), (-0.60, -0.35, -0.15))
    p.pull('string', 1.0 if drawn else 0.0), p.pull('shot', 0.0 if drawn else 1.0)


def _stand(p, nod=0.0, look=0.0, ears=0.0, trunk=(0, 0, 0, 0), swish=0.0, shift=0.0, rest=None):
    """It is never still: weight goes from side to side, the trunk swings after the head, ears fan"""
    h = p.horse
    h.shift(up=-0.004 - 0.006 * (rest is not None), aside=0.030 * shift)
    h.turn('body', lean=1.1 * shift)
    h.turn('croup', lean=-0.5 * shift + {None: 0, 'L': 1.6, 'R': -1.6}[rest])
    h.turn('neck', down=0.45 * nod, left=0.35 * look)
    h.turn('neck2', down=0.35 * nod, left=0.45 * look)
    h.turn('poll', down=0.20 * nod, left=0.20 * look, lean=0.25 * look)
    h.turn('tail', down=2, left=0.5 * swish)
    h.turn('tail2', down=1, left=swish)
    p.trunk(*trunk)
    p.ears(ears)
    for leg in ('fore', 'hind'):
        for side in 'LR':
            if leg == 'hind' and side == rest: h.leg(leg, side, ahead=0.045, up=0.020, hoof=16, pastern=4, cannon=-2)
            else: h.leg(leg, side, ahead={'foreL': 0.035, 'foreR': -0.030, 'hindL': 0.045, 'hindR': -0.040}[leg + side])


def _idle():
    def one(**how):
        beast_, driver, man = ({k: v for k, v in how.items() if k in keys} for keys in (('nod', 'look', 'ears', 'trunk', 'swish', 'shift', 'rest'), ('seen', 'goad', 'prod'), ('eyes', 'turned', 'bow', 'bent')))
        def pose(p):
            _stand(p, **beast_)
            if '' not in p.STANDS:
                _armed(p, 2 * driver.get('prod', 0), 0.25 * man.get('turned', 0), (0, driver.get('seen', 0) + 0.3 * man.get('eyes', 20), 0), hand=(-0.235, 0.150 + 0.05 * driver.get('goad', 0) + 0.04 * driver.get('prod', 0), 0.235), want=REST_OF_ARMS[PEOPLE])
                _signs(p, man.get('bent', 0), man.get('turned', 0), (0, man.get('eyes', 20), 0), driver.get('prod', 0), 0.8 * driver.get('goad', 0))
                return
            _drive(p, 0, 0, (0, driver.get('seen', 0), 0), driver.get('goad', 0), driver.get('prod', 0))
            _wait(p, man.get('bent', 0), man.get('turned', 0), (0, man.get('eyes', 20), 0), man.get('bow', 0))
        return pose
    return 10.0, [(0.0, one()), (0.9, one(ears=22, shift=0.6, trunk=(4, 8, 6, 8), swish=14, nod=2)), (1.7, one(ears=-4, shift=1, trunk=(-3, 10, 12, 18), nod=3, look=4, eyes=34, seen=12)), (2.5, one(ears=24, shift=0.4, trunk=(2, -6, 5, 8), swish=-16, look=6, eyes=46, seen=16)),
                  (3.4, one(ears=0, shift=-0.5, trunk=(8, 26, -8, -12), nod=-2, eyes=30, goad=0.3)), (4.1, one(ears=20, shift=-1, trunk=(-14, -34, -12, -18), nod=-5, look=-5, prod=0.8, eyes=10, turned=-6)), (4.8, one(ears=-3, shift=-0.9, trunk=(-20, -52, -6, -8), nod=-7, look=-6, prod=0.2, eyes=-8, turned=-10)),
                  (5.8, one(ears=18, shift=-0.2, trunk=(-6, -10, 2, 4), nod=-1, look=-3, swish=18, eyes=-20, turned=-8, seen=-20)), (6.8, one(ears=2, shift=0.5, trunk=(6, 18, 9, 14), nod=4, eyes=-4, bow=0.03, seen=-10)), (7.8, one(ears=22, shift=0.9, trunk=(3, 6, 5, 9), nod=4, swish=-14, eyes=14, bent=3)),
                  (8.9, one(ears=-2, shift=0.3, trunk=(0, 2, -3, -5), nod=1, eyes=22)), (10.0, one())]


def _going(rig, gait, name):
    g, keys = gaits.GAITS[gait], 24
    hard = {'walk': 0.35, 'trot': 0.7, 'canter': 1.0, 'gallop': 1.3}[gait]
    carried = {'walk': (3, 4), 'trot': (10, 22), 'canter': (20, 46), 'gallop': (24, 62)}[gait]  # the faster it goes the more it curls up its trunk
    spread = {'walk': 8, 'trot': 12, 'canter': 24, 'gallop': 34}[gait]
    def key(i):
        def pose(p):
            a = 2 * math.pi * i / keys
            gaits.pose(p.horse, gait, i / keys)
            p.trunk(carried[0] + 4.5 * math.sin(2 * a + 0.9), carried[1] + 6 * math.sin(2 * a + 0.1), 4.5 * math.sin(a + 0.4), 6.5 * math.sin(a - 0.3))
            p.ears(spread + (7 + 3 * hard) * math.sin(2 * a + 0.3))
            sway, side = math.sin(2 * a + 0.5), math.sin(a - 0.6)
            if '' not in p.STANDS:
                _armed(p, 3 * hard + 1.5 * hard * sway, 2 * side, (-2 * hard, 0, -1.5 * side), hand=(-0.235, 0.160 + 0.010 * hard * sway + 0.05 * hard, 0.240), want=REST_OF_ARMS[PEOPLE])
                _signs(p, 3 * hard - 1.5 * hard * sway, 2 * side, (0, 0, -1.5 * side), 0.3 * hard, 0.3 * hard)
                return
            _drive(p, 3 * hard + 1.5 * hard * sway, 2 * side, (-2 * hard, 0, -1.5 * side), 0.15 * hard)
            _wait(p, 4 * hard - 1.8 * hard * sway, 3 * side, (0, 20, -1.5 * side), 0.010 * hard * sway)
            p.crew('', lean=3 + 4 * hard - 1.8 * hard * sway, twist=3 * side, tilt=-1.6 * side, look=(-2 * hard, 20, -1.5 * side))
        return pose
    return mounted.action(rig, name, g['seconds'], [(g['seconds'] * i / keys, key(i)) for i in range(keys + 1)], late={})


def _shot():
    """The archer draws over the left ear and looses; the animal throws up its trunk and spreads its ears"""
    line = 0.070
    def steady(p, loud=0.0, goad=0.0):
        _stand(p, nod=-12 * loud, ears=8 + 30 * loud, trunk=(-30 * loud, -62 * loud, 0, 0), swish=10 * loud)
        _drive(p, -3 * loud, 0, (0, 0, 0), goad)
    def bow(p, up=0.612, ahead=0.690): p.reach('', 'L', (line + 0.060, up, ahead), (0.60, -0.55, -0.10), upright=(-0.06, 1, 0.02))
    def raised(p):
        steady(p, 0.25, 0.2)
        p.crew('', lean=1, twist=-14, look=(0, 30, -2))
        bow(p, 0.545, 0.640)
        p.reach('', 'R', (line - 0.060, 0.540, 0.300), (-0.62, -0.10, -0.30))
        p.pull('string', 1.0), p.pull('shot', 0.0)
    def full(p, more=0.0):
        steady(p, 0.6 + 0.2 * more, 0.5)
        p.crew('', lean=-1, twist=-32 - 2 * more, look=(1, 44, -6))
        bow(p)
        p.reach('', 'R', (line - 0.145, 0.628, 0.098 - 0.012 * more), (-0.30, 0.06, -0.55))
        p.pull('string', 1.0), p.pull('shot', 0.0)
    def loosed(p, late=0.0):
        steady(p, 1.0, 0.8 - 0.3 * late)
        p.crew('', lean=-2, twist=-38, look=(1, 48, -5))
        bow(p, 0.602 - 0.05 * late, 0.690 - 0.03 * late)
        p.reach('', 'R', (line - 0.225 - 0.12 * late, 0.625 - 0.05 * late, 0.060 - 0.05 * late), (-0.30, 0.0, -0.50))
        p.pull('string', 0.0), p.pull('shot', 1.0)
    def over(p):  # the hand goes around the shoulder, not through it
        steady(p, 0.7, 0.35)
        p.crew('', lean=1, twist=-24, tilt=-3, look=(6, 30, -6))
        bow(p, 0.460, 0.580)
        p.reach('', 'R', (-0.400, 0.430, 0.020), (-0.50, 0.05, -0.40))
        p.pull('string', 0.0), p.pull('shot', 1.0)
    def reaching(p):  # down to the quiver at his side
        steady(p, 0.5, 0.2)
        p.crew('', lean=5, twist=-16, tilt=-6, look=(12, 10, -6))
        bow(p, 0.340, 0.480)
        p.reach('', 'R', (-0.375, 0.215, -0.020), (-0.45, 0.10, -0.50))
        p.pull('string', 0.0), p.pull('shot', 1.0)
    def waiting(p):
        steady(p)
        _wait(p)
    return 1.1, [(0.0, waiting), (0.18, raised), (0.42, full), (0.56, lambda p: full(p, 1.0)), (0.60, lambda p: full(p, 1.0)), (0.6333, loosed), (0.72, lambda p: loosed(p, 1.0)), (0.81, over), (0.92, reaching), (1.1, waiting)]


REST_OF_ARMS = {'Siam': (0.62, 0.52, 0.58), 'Carthage': (-0.10, 1.0, 0.16)}


def _charge():
    """It throws up its head, comes down on the enemy with its tusks and tosses them; whoever sits on its neck strikes over its brow as it comes down"""
    def pose(nod, ahead, up, pitch, trunk, ears, hand, want, lean, twist, sign=(0, 0), step=0.0):
        def set_(p):
            _stand(p, nod=nod, ears=ears, trunk=(*trunk, 0, 0), swish=0.6 * nod)
            h = p.horse
            h.shift(up=up, ahead=ahead)
            h.turn('body', down=pitch)
            h.turn('croup', down=-0.6 * pitch)
            h.leg('fore', 'L', ahead=0.035 + 0.24 * step, up=0.05 * math.sin(math.pi * min(1, step)) if step < 1 else 0, hoof=0)
            _armed(p, lean, twist, (-0.6 * lean, 0, 0), hand=hand, want=want)
            _signs(p, 0.4 * lean, 0, (0, 0, 0), *sign)
        return set_
    rest, still = REST_OF_ARMS[PEOPLE], (-0.235, 0.150, 0.235)
    if PEOPLE == 'Siam': back, chop, deep = ((-0.200, 0.330, 0.180), (0.10, 0.95, -0.35)), ((-0.120, 0.400, 0.330), (0.22, 0.30, 0.95)), ((-0.130, 0.290, 0.330), (0.22, -0.28, 0.95))
    else: back, chop, deep = ((-0.300, 0.600, -0.080), (0.05, -0.05, 1.0)), ((-0.200, 0.560, 0.360), (0.10, -0.35, 1.0)), ((-0.160, 0.420, 0.470), (0.12, -0.62, 0.9))
    return 1.3, [(0.0, pose(0, 0, 0, 0, (0, 0), 0, still, rest, 0, 0)), (0.28, pose(-20, -0.05, 0.010, -3.5, (-34, -70), 36, *back, -8, -10, (1, 0.2), 0.5)), (0.40, pose(-22, -0.03, 0.010, -3.5, (-30, -64), 38, *back, -9, -12, (1, 0.2), 0.8)),
                 (0.60, pose(20, 0.16, -0.045, 4.0, (34, 62), 24, *chop, 14, 8, (1, 1), 1)), (0.68, pose(24, 0.18, -0.050, 4.5, (38, 70), 20, *deep, 20, 10, (1, 1), 1)), (0.86, pose(-16, 0.13, 0.005, -2.0, (-20, -48), 30, *deep, 8, 6, (0.6, 1), 1)),
                 (1.06, pose(-4, 0.05, 0, 0, (4, 6), 14, still, rest, 3, 0, (0.2, 0.3), 0.5)), (1.3, pose(0, 0, 0, 0, (0, 0), 0, still, rest, 0, 0))]


def _flinch():
    def pose(k):
        def set_(p):
            _stand(p, nod=-10 * k, look=8 * k, ears=34 * k, trunk=(20 * k, 50 * k, 8 * k, 0), swish=24 * k)
            p.horse.shift(up=-0.020 * k, ahead=-0.040 * k)
            p.horse.turn('body', down=-2.0 * k, lean=1.5 * k)
            if '' not in p.STANDS:
                _armed(p, -14 * k, 8 * k, (12 * k, 0, 0), hand=(-0.235, 0.150 + 0.10 * k, 0.235), want=REST_OF_ARMS[PEOPLE])
                _signs(p, -14 * k, 10 * k, (10 * k, 0, 0), 0.5 * k, 0.5 * k)
                return
            _drive(p, -12 * k, 8 * k, (10 * k, 0, 0), 0.25 * k)
            _wait(p, -14 * k, 12 * k, (12 * k, 20 - 12 * k, 0), 0.06 * k, drawn=k < 0.1)
        return set_
    return 0.6, [(0.0, pose(0)), (0.14, pose(1)), (0.34, pose(0.45)), (0.6, pose(0))]


def _fall():
    """It goes down on its knees, then on its belly, and leans over; the head sinks, the trunk lies out on the ground"""
    def pose(down, pitch, nod, fold, hind, limp, ahead=0.0, lean=0.0):
        def set_(p):
            h = p.horse
            h.shift(up=-down, ahead=ahead, aside=-0.10 * lean / 10)
            h.turn('body', down=pitch, lean=lean)
            h.turn('croup', down=-pitch * 0.5)
            h.turn('neck', down=nod * 0.5, left=-6 * limp)
            h.turn('neck2', down=nod * 0.4, left=-8 * limp)
            h.turn('poll', down=nod * 0.2, lean=6 * limp)
            h.turn('tail', down=6 * limp, left=8 * limp)
            p.trunk(-58 * limp - nod * 0.9, -18 * limp, 10 * limp, 16 * limp)
            p.ears(26 * (1 - limp) * min(1, down * 8) + 4 * limp)
            for leg, k in (('fore', fold), ('hind', hind)):
                for side, s in (('L', 1), ('R', -1)):
                    h.leg(leg, side, ahead=((-0.05 if leg == 'fore' else 0.10) * k / 90 + ahead * 0.7), up=(0.055 if leg == 'fore' else 0.02) * k / 90, aside=0.05 * k / 90, hoof=k * (1.0 if leg == 'fore' else 0.35), pastern=k * (1.0 if leg == 'fore' else 0.25), cannon=k * (1.0 if leg == 'fore' else 0.10))
            if '' not in p.STANDS:
                _armed(p, 22 * limp - 10 * (1 - limp) * min(1, down * 6), 8 * limp, (20 * limp, 10 * limp, 0), hand=(-0.235, 0.150 - 0.02 * limp, 0.235 + 0.06 * limp), want=REST_OF_ARMS[PEOPLE])
                _signs(p, 18 * limp, 10 * limp, (20 * limp, 0, 0), -0.3 * limp, -0.3 * limp)
                return
            _drive(p, 18 * limp - 10 * (1 - limp) * min(1, down * 6), 0, (20 * limp, 10 * limp, 0), goad=0.7 * min(1, down * 30) * (1 - limp), limp=limp)
            p.crew('', lean=16 * limp, twist=12 * limp, tilt=-10 * limp, look=(20 * limp, 10, 0))
            p.reach('', 'L', (0.215 + 0.06 * limp, 0.285 - 0.08 * limp, 0.420 + 0.05 * limp), (0.55, -0.45, -0.25))
            p.reach('', 'R', (-0.030 - 0.16 * limp, 0.300 - 0.06 * limp, 0.300 + 0.08 * limp), (-0.60, -0.35, -0.15))
            p.pull('string', 1.0 if limp < 0.1 else 0.0), p.pull('shot', 0.0 if limp < 0.1 else 1.0)
        return set_
    return 1.6, [(0.0, pose(0, 0, 0, 0, 0, 0)), (0.22, pose(0.02, -3, -14, 6, 4, 0.05)), (0.62, pose(0.26, 11, -4, 78, 20, 0.3, 0.05)), (1.0, pose(0.48, 7, 4, 90, 62, 0.65, 0.08, 3)), (1.3, pose(0.69, 0, 7, 92, 84, 0.95, 0.09, 7)), (1.6, pose(0.70, 0, 8, 92, 86, 1.0, 0.09, 7))]


def actions(rig):
    out, slow = {}, {'head': -2, 'b_head': -2, 'torso': 1, 'b_torso': 1}
    seconds, keys = _idle()
    out['idle'] = mounted.action(rig, 'idle', seconds, keys, late=slow)
    for gait, name in (('walk', 'gait0'), ('trot', 'gait1'), ('canter', 'gait2'), ('gallop', 'gait3')): out[name] = _going(rig, gait, name)
    out['walk'] = _going(rig, 'trot', 'walk')
    for name, (seconds, keys), again in (('attack', _shot() if '' in CREW[PEOPLE] else _charge(), True), ('hit', _flinch(), True), ('die', _fall(), False)): out[name] = mounted.action(rig, name, seconds, keys, cyclic=again)
    return out


install()

if __name__ == '__main__':
    # For pictures: everything at its place, all hair grown
    S, people = sys.argv[1], sys.argv[2]
    choose(people)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build(0)
    _made['h'].grow()
    for r in _made['people'].values():
        for t in {t for things in r.parts.values() for t in things}: t.matrix_world = r.place
    for o in bpy.data.objects:
        if o.type == 'MESH' and (o.name.split('.')[0].endswith(('sheet', 'locks', 'core', 'within', 'backing')) or o.get('bake only') or o.name.startswith(('under saddle', 'low '))): o.hide_render = True
    bpy.ops.wm.save_as_mainfile(filepath=f'{S}/work/we-{people}.blend')

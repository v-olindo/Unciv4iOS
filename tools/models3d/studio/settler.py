"""
Settler, generic and for the peoples of Europe: a family of the Bronze Age on its way with all it has. A man with a staff under a pack frame like that of Oetzi, a hazel rod and two boards,
with the rolled tent, seed corn and a pot; a woman in a long dress with a basket on her hip; a man with a carrying pole. References: docs/ios-port/Unit-models.md.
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
import maps
import materials as M
from wardrobe import Somebody, grasp, held, smoothly

LOOSE_HAND = (30, 38, 22)
def _man(build, seed, scowl, **more):
    body, details = human.somebody(build, {'caucasian': 1.0}, seed, scowl)
    return dict(body=body, details=details, **more)

MEN = (
    _man('veteran', 81, 0.15, skin='middleage_caucasian_male', tint=(0.86, 0.70, 0.59), hair=(0.15, 0.095, 0.055), iris=(0.10, 0.10, 0.07), grips={'L': LOOSE_HAND}),
    _man('woman', 82, -0.05, skin='young_caucasian_female', tint=(0.92, 0.78, 0.68), hair=(0.19, 0.095, 0.035), iris=(0.08, 0.11, 0.07), hands=1.10, grips={'R': LOOSE_HAND}),
    _man('soldier', 83, 0.1, skin='young_caucasian_male2', tint=(0.84, 0.67, 0.55), hair=(0.085, 0.052, 0.032), iris=(0.11, 0.07, 0.04), grips={'L': LOOSE_HAND}),
)
COUNT, MODEL = 3, 'Settler'
ALSO = ['Settler-NorthEurope', 'Settler-Mediterranean', 'Settler-EastEurope']
SLOTS = [(-0.11, 0, 0.49), (-0.44, 0, -0.40), (0.55, 0, -0.09)]  # by together.py
LARGER = {}


def pack(p):
    """A hazel rod bent to a U, two boards tied across; on it the rolled tent, a sack, a blanket, a pot and a spare pair of shoes' worth of rope"""
    hazel, board, rope = M.wood('hazel', (0.25, 0.15, 0.075)), M.wood('larch', (0.33, 0.19, 0.09)), M.plain('hemp', (0.46, 0.36, 0.22), 0.85)
    back = p.at('spine02').y + 0.135
    low, high = p.waist.z - 0.02, p.neck.z + 0.20
    rod = craft.rope([(-0.165, back, low), (-0.170, back + 0.006, low + 0.25), (-0.165, back + 0.004, high - 0.12), (-0.110, back, high - 0.015), (0, back, high + 0.015), (0.110, back, high - 0.015), (0.165, back + 0.004, high - 0.12), (0.170, back + 0.006, low + 0.25), (0.165, back, low)], 0.0135, 'rod', hazel, sides=3)
    craft.lumps(rod, 0.005, 0.05, 2)
    frame = [rod]
    import bmesh
    for z in (low + 0.06, low + 0.33):
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1)
        for v in b.verts: v.co = Vector((v.co.x * 0.40, v.co.y * 0.014, v.co.z * 0.060))
        plank = craft.from_bmesh(b, 'board', board)
        craft.modify(plank, 'BEVEL', width=0.004, segments=2)
        craft.settle(plank)
        frame.append(craft.move(plank, at=(0, back - 0.016, z)))
        for s in (-1, 1): frame.append(craft.rope([(s * 0.150, back - 0.026, z + 0.022), (s * 0.185, back, z), (s * 0.150, back + 0.018, z - 0.022), (s * 0.140, back - 0.026, z + 0.010)], 0.0042, 'tie', rope, closed=True))
    hide, dye, leather = M.hide('tent hide', (0.40, 0.26, 0.135)), M.woven('dyed wool', (0.80, 0.80, 0.80), threads=700, deep=0.88), M.hide('leather 0', (0.15, 0.075, 0.035), rough=0.6)
    tent, low_tent = gear.roll((-0.29, back + 0.085, high - 0.115), (0.29, back + 0.085, high - 0.100), 0.083, hide, straps=leather)
    blanket, low_blanket = gear.roll((-0.235, back + 0.075, low + 0.055), (0.235, back + 0.075, low + 0.050), 0.066, dye, name='blanket', straps=leather)
    bags = gear.sack((0.045, back + 0.095, low + 0.240), (0.125, 0.085, 0.140))
    pot, low_pot = gear.jar((-0.150, back + 0.095, low + 0.145), 0.070, 0.165, bands=False, color=(0.20, 0.12, 0.08))
    p.put('pack', *frame, *tent, *blanket, *bags, *pot)
    p.simple(frame, 230, 'wood', 'torso', reach=0.010)
    p.simple(tent, 999, 'leather', 'torso', shape=[low_tent], reach=0.014)
    p.simple(blanket, 999, 'wool', 'torso', shape=[low_blanket], team=0.5, reach=0.012)
    p.simple(bags, 200, 'linen', 'torso', reach=0.014)
    p.simple(pot, 999, 'stone', 'torso', shape=[low_pot], reach=0.008)
    # Shoulder straps: from the upper board over the shoulder, down the chest, under the arm and back to the lower board
    lie, as_shirt = p.over(head=False), p.like_shirt()
    for s in (-1, 1):
        points, normals = [], []
        c = Vector((s * 0.108, p.neck.y + 0.015, p.neck.z - 0.165))
        for i in range(39):
            a = math.radians(50 - 272 * i / 38)  # 90 behind, 0 up, -90 before, -180 below
            high = math.cos(a)
            aside = s * (0.12 + 1.1 * smoothly(0.35, -0.9, high) if high < 0.35 else 0.12)
            way = Vector((aside, math.sin(a), high if high > 0 else high * 0.75)).normalized()
            hit = lie.ray_cast(c + way * 0.45, -way, 0.45)[0]
            if hit: points.append(hit + way * 0.010); normals.append(way)
        for _ in range(4):  # taut
            for i in range(1, len(points) - 1):
                behind = ((points[i - 1] + points[i + 1]) / 2 - points[i]).dot(normals[i])
                if behind > 0: points[i] = points[i] + normals[i] * behind * 0.9
        points = [Vector((s * 0.125, back - 0.008, low + 0.345))] + points + [Vector((s * 0.158, back - 0.030, low + 0.115)), Vector((s * 0.158, back - 0.008, low + 0.075))]
        normals = [Vector((0, 0.3, 1))] + normals + [Vector((s, 0, -0.6)), Vector((s, 0, -0.6))]
        band = craft.strap(points, normals, 0.036, 0.007, 'pack strap', leather)
        p.put('pack', band)
        p.worn.append(band)
        p.simple([band], 150, 'leather', lambda q, w: {'torso': 1.0} if q.y > back - 0.05 else as_shirt(q, w), reach=0.008, margin=0.008)


def hip_basket(p):
    """On the left hip, the hand over its rim"""
    grain = M.plain('bread', (0.50, 0.29, 0.11), 0.8, bumps=70)
    middle, out, back = held(p.rig, 'L')
    at = Vector((middle.x + 0.020, middle.y - 0.035, middle.z - 0.185))
    tall, low = gear.basket(at, 0.150, 0.185, load=(grain, 0.045, 9, 'loaf'), turn=Matrix.Scale(0.80, 4, (1, 0, 0)))
    p.put('basket', *tall)
    p.simple(tall, 999, 'wood', 'handL', shape=[low], alone=True, reach=0.016)


POLE = (-0.150, 0.045)  # aside, and how far over the shoulder joint


def carrying_pole(p):
    """Over the right shoulder, bent by its load: a basket before him, a jar in a net behind"""
    look, rope = M.wood('ash', (0.36, 0.235, 0.115)), M.plain('hemp', (0.46, 0.36, 0.22), 0.85)
    x, top = POLE[0], p.at('upperarm01.R').z + POLE[1] + 0.045
    y0 = p.neck.y + 0.02
    path = [Vector((x, y0 + 0.68 * t, top - 0.075 * t * t)) for t in [-1 + i / 8 for i in range(17)]]
    pole = craft.rope(path, [0.0165 - 0.003 * abs(1 - i / 8) for i in range(17)], 'pole', look, sides=3)
    low_pole = craft.rope(path[::4], 0.0180, 'low pole', None, sides=0)
    low_pole.hide_render = True
    fruit = M.plain('apple', (0.42, 0.10, 0.045), 0.5, bumps=25)
    front, low_front = gear.basket(Vector((x, y0 - 0.64, top - 0.64)), 0.155, 0.19, load=(fruit, 0.032, 26, 'apple'))
    behind, low_behind = gear.jar(Vector((x, y0 + 0.64, top - 0.66)), 0.125, 0.31)
    cords = []
    for y, r, z in ((y0 - 0.64, 0.165, top - 0.455), (y0 + 0.64, 0.085, top - 0.400)):
        knot = Vector((x, y, top - 0.065))
        cords.append(craft.rope([knot + Vector((0, 0, 0.030)), knot + Vector((0.024, 0, 0.005)), knot + Vector((0, 0, -0.020)), knot + Vector((-0.024, 0, 0.005))], 0.006, 'cord', rope, closed=True))
        for i in range(4):
            a = math.pi / 4 + math.pi / 2 * i
            cords.append(craft.rope([knot, Vector((x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a), (knot.z + z) / 2)), Vector((x + r * math.cos(a), y + r * math.sin(a), z))], 0.0052, 'cord', rope, sides=1))
    p.put('pole', pole, *front, *behind, *cords)
    p.simple([pole], 999, 'wood', 'torso', shape=[low_pole], reach=0.008, alone=True)
    p.simple(front, 999, 'wood', 'torso', shape=[low_front], reach=0.016, alone=True)
    p.simple(behind, 999, 'stone', 'torso', shape=[low_behind], reach=0.008, alone=True)
    low = maps.thin(maps.duplicate(cords, 'low cords'), 150)
    low.hide_render = True
    p.simple(cords, 150, 'linen', 'torso', shape=[low], reach=0.006, alone=True)


def build(k=0):
    global _p
    p = _p = Somebody(MEN[k], k)
    wool = lambda name, color: M.woven(name, color, threads=700, deep=0.88)
    dye = M.woven('dyed wool', (0.80, 0.80, 0.80), threads=700, deep=0.88)
    leather = M.hide(f'leather {k}', ((0.15, 0.075, 0.035), (0.10, 0.055, 0.030), (0.20, 0.105, 0.05))[k], rough=0.6)
    hide, cord = M.hide(f'shoe {k}', (0.23, 0.115, 0.050)), M.plain('sinew', (0.42, 0.32, 0.20), 0.8)
    if k == 0:
        cream = wool('cream wool', (0.48, 0.39, 0.26))
        p.shirt(cream, sleeve=1.60, slack=0.06)
        p.skirt(cream, long=0.40, flare=0.42, folds=9, trim=(0.10, dye), trim_team=0.0)
        p.belt(leather)
        p.legwraps(wool('brown wool', (0.26, 0.17, 0.095)), top=0.06, cord=leather)
        p.scarf(dye, team=0.5)
        p.hair(long=0.085, lift=0.22, curl=0.25, swings=False)
        p.beard(0.085)
        pack(p)
        gear.staff(p)
    elif k == 1:
        flax = wool('pale linen', (0.50, 0.42, 0.30))
        p.shirt(flax, sleeve=1.35, slack=0.05)
        p.skirt(flax, long=0.84, flare=0.34, folds=9, deep=0.10, trim=(0.06, dye), trim_team=0.5, triangles=900, hide=True)
        p.belt(dye, wide=0.045, team=0.0, made_of='wool')
        p.mantle(dye, reach=0.17, open_at=0, team=0.5, clasp=armour.bronze())
        gear.kerchief(p, flax, team=1.0)
        p.hair(long=0.045, lift=0.10, curl=0.15, count=900, few=26, triangles=360)
        gear.braid(p, -1)
        hip_basket(p)
    else:
        rust = wool('rust wool', (0.34, 0.155, 0.075))
        p.shirt(rust, sleeve=0.45, slack=0.05)
        p.skirt(rust, long=0.37, flare=0.42, folds=10)
        p.belt(dye, wide=0.070, team=0.5, made_of='wool')
        p.legwraps(wool('grey wool', (0.30, 0.26, 0.21)), top=0.08, cord=leather)
        gear.straw_hat(p)
        p.hair(long=0.04, lift=0.15, count=900, few=26, triangles=360)
        p.cuff(leather, 'L')
        carrying_pole(p)
    p.brows(0.0009, 170) if k == 1 else p.brows()
    p.shoes(hide, high=0.030, cord=cord)
    p.finish()
    return p.body, p.rig, p.parts


def pieces(body, rig, parts, k): return _p.pieces(3600)


def actions(rig):
    import farmers
    return farmers.travel(rig)

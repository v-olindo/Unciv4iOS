"""
Horseman, generic and for the Mediterranean: riders of Italy in the age of the painted tombs of Paestum, when nobody had a stirrup or a saddle, only a cloth. A Campanian noble with feathers on his helmet
and three discs on his chest, a Celt in mail and trousers, a Lucanian with a cloak. Each on a horse of another coat. References: docs/ios-port/Unit-models.md.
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
import mounted
from wardrobe import held

RIDES = True
def _man(build, seed, scowl, **more):
    body, details = human.somebody(build, {'caucasian': 1.0}, seed, scowl)
    return dict(body=body, details=details, **more)

MEN = (
    _man('soldier', 71, 0.4, skin='young_caucasian_male', tint=(0.84, 0.67, 0.55), hair=(0.075, 0.048, 0.030), iris=(0.10, 0.06, 0.04)),
    _man('broad', 72, 0.5, skin='middleage_caucasian_male', tint=(0.90, 0.75, 0.66), hair=(0.32, 0.17, 0.07), iris=(0.09, 0.12, 0.16)),
    _man('lean', 73, 0.3, skin='young_caucasian_male2', tint=(0.80, 0.62, 0.50), hair=(0.055, 0.038, 0.028), iris=(0.11, 0.07, 0.04)),
)
COATS = (dict(coat=(0.20, 0.085, 0.032), hair=(0.020, 0.014, 0.010)), dict(coat=(0.29, 0.275, 0.26), hair=(0.085, 0.080, 0.078), dapples=0.60), dict(coat=(0.235, 0.105, 0.040), hair=(0.30, 0.17, 0.08), points=False))
BROADSIDE, SCALE, FAR, SIDE, PICTURE, RELIEF = True, 0.86, 2200, 768, 576, 416  # as the other riders of the game; two of them are seen
FRAME = {'at': (0, -0.10, 1.25), 'tall': 2.75, 'yaw': 50, 'size': (600, 620)}  # for proof.py
COUNT, MODEL = 3, 'Horseman'
ALSO = ['Horseman-Mediterranean']
SLOTS = [(-0.66, 0, 0.20), (0.66, 0, -0.20)]  # by together.py
LARGER = {'mail': 1.5}


def build(k=0):
    global _p
    p = _p = mounted.Rider(MEN[k], k)
    h = p.mount(**COATS[k])
    dye = M.woven('dyed wool', (0.80, 0.80, 0.80), threads=700, deep=0.88)
    wool = lambda name, color: M.woven(name, color, threads=700, deep=0.88)
    leather = M.hide(f'leather {k}', ((0.15, 0.075, 0.035), (0.10, 0.055, 0.030), (0.20, 0.105, 0.05))[k], rough=0.6)
    bronze, cord = armour.bronze(), M.plain('sinew', (0.42, 0.32, 0.20), 0.8)
    cloth = h.cloth((wool('red brown wool', (0.30, 0.095, 0.050)), dye, M.hide('goat skin', (0.34, 0.26, 0.18)))[k], trim=(0.16, dye) if k != 1 else (0.14, wool('dark wool', (0.10, 0.075, 0.055))), team=(1.0, 0.5, 1.0)[k])
    p.carried += h.worn[1:]
    h.harness(leather, bronze)
    if k == 0:
        linen = wool('linen 0', (0.50, 0.42, 0.30))
        p.shirt(linen, sleeve=0.42, slack=0.04, belted=0.036, triangles=850)
        p.tunic(linen, long=0.34, trim=(0.15, dye), trim_team=0.5)
        armour.three_discs(p, bronze, leather)
        armour.samnite_belt(p, bronze)
        p.shoes(leather, high=0.030, cord=cord)
        helmet = armour.montefortino(p, bronze, feathers=True, plume=False)
    elif k == 1:
        p.trousers(wool('checked wool', (0.20, 0.155, 0.095)))
        armour.mail(p, sleeve=0.42, long=0.0, clasp=bronze, triangles=1100)
        p.tunic(M.mail('mail'), long=0.16, flare=0.30, made_of='mail', name='mail skirt', triangles=420)
        p.belt(leather, wide=0.050, knot=False, buckle=bronze, down=0.014)
        p.shoes(leather, high=0.030, cord=cord)
        helmet = armour.montefortino(p, bronze, feathers=False, plume=True)
        p.beard(0.045)
    else:
        rust = wool('rust wool', (0.34, 0.155, 0.075))
        p.shirt(rust, sleeve=0.55, slack=0.06, triangles=800)
        p.tunic(rust, long=0.33)
        p.belt(leather, knot=False, buckle=bronze)
        p.legwraps(wool('cream wraps', (0.42, 0.34, 0.23)), top=0.10, cord=leather)
        p.shoes(leather, high=0.030, cord=cord)
        p.mantle(dye, reach=0.29, open_at=-38, team=0.5, clasp=bronze, fold=0.05, triangles=640)
        helmet = armour.italic(p, bronze)
        p.beard(0.022)
    p.hair(long=0.030, lift=0.12, count=900, few=20, triangles=240)
    p.brows()
    p.cuff(leather, 'R', far=0.080)
    h.reins(leather)
    armour.round_shield(p, radius=0.30)
    armour.spear(p, long=2.05, grip_at=0.95, head=0.24)
    h.hang_hair()
    h.dress(2400)
    p.finish()
    return p.body, p.rig, p.parts


def pieces(body, rig, parts, k): return _p.pieces(2200)


def actions(rig):
    import riders
    return riders.actions(rig)

"""
Swordsman, generic and of the Mediterranean: hastati of the Roman republic, 3rd to 2nd century BC. Two in mail, one with the square plate of those who could not pay for it; helmets of the
Montefortino kind with three tall feathers, the long oblong shield, the Spanish sword, a greave on the leading leg. References: docs/ios-port/Unit-models.md.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import armour
import human
import materials as M
from wardrobe import Somebody, held

def _man(build, seed, scowl, **more):
    body, details = human.somebody(build, {'caucasian': 1.0}, seed, scowl)
    return dict(body=body, details=details, **more)

MEN = (
    _man('soldier', 61, 0.7, skin='young_caucasian_male', tint=(0.80, 0.62, 0.50), hair=(0.070, 0.045, 0.030), iris=(0.09, 0.06, 0.03)),
    _man('veteran', 62, 0.6, skin='middleage_caucasian_male', tint=(0.78, 0.60, 0.48), hair=(0.11, 0.075, 0.050), iris=(0.11, 0.09, 0.05)),
    _man('lean', 63, 0.5, skin='young_caucasian_male2', tint=(0.82, 0.65, 0.53), hair=(0.055, 0.038, 0.028), iris=(0.08, 0.05, 0.03)),
)
COUNT, MODEL = 3, 'Swordsman'
ALSO = ['Swordsman-Mediterranean']
SLOTS = [(-0.14, 0, 0.59), (-0.44, 0, -0.46), (0.59, 0, -0.13)]  # by together.py
LARGER = {}


def build(k=0):
    global _p
    p = _p = Somebody(MEN[k], k)
    dye = M.woven('dyed wool', (0.80, 0.80, 0.80), threads=700, deep=0.88)
    leather = M.hide(f'leather {k}', ((0.15, 0.075, 0.035), (0.10, 0.055, 0.030), (0.20, 0.105, 0.05))[k], rough=0.6)
    cord, bronze = M.plain('sinew', (0.42, 0.32, 0.20), 0.8), armour.bronze()
    if k != 2:  # the tunic shows at neck, sleeve and hem
        p.skirt(dye, long=0.36, flare=0.42, folds=(10, 9)[k], team=0.5)
        armour.mail(p, sleeve=(0.50, 0.42)[k], long=(0.20, 0.17)[k], clasp=bronze)
    else:
        p.shirt(dye, sleeve=0.45, slack=0.05, team=0.5)
        p.skirt(dye, long=0.36, flare=0.44, folds=11, team=0.5)
        armour.breastplate(p, bronze, leather)
    p.strap(leather, 'L', wide=0.026, on='torso')
    p.belt(leather, wide=0.050, knot=False, buckle=bronze, down=0.014)
    armour.greaves(p, bronze, 'L' if k else 'RL')
    p.shoes(leather, high=0.030, cord=cord)
    p.cuff(leather, 'R', far=0.080)
    h = armour.montefortino(p, bronze, feathers=k != 1, plume=k == 1)
    p.hair(long=0.030, lift=0.12, count=900, few=26, triangles=360)
    if k == 1: p.beard(0.030)
    p.brows()
    armour.scutum(p)
    armour.sword(p)
    p.finish()
    return p.body, p.rig, p.parts


def pieces(body, rig, parts, k): return _p.pieces(3700)


def actions(rig):
    import swordsmen
    return swordsmen.actions(rig)

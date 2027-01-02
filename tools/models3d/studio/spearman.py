"""
Spearman, generic and of the Mediterranean: foot soldiers of the south of Italy, 5th to 4th century BC. Breastplate of three discs, helmet with a crest, greaves, a broad belt of bronze,
a round shield and a long spear. References: docs/ios-port/Unit-models.md.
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
    _man('soldier', 41, 0.6, skin='young_caucasian_male', tint=(0.80, 0.62, 0.50), hair=(0.060, 0.040, 0.028), iris=(0.10, 0.06, 0.03)),
    _man('veteran', 42, 0.5, skin='middleage_caucasian_male', tint=(0.76, 0.58, 0.46), hair=(0.095, 0.060, 0.038), iris=(0.09, 0.06, 0.03)),
    _man('broad', 43, 0.8, skin='young_caucasian_male2', tint=(0.74, 0.56, 0.44), hair=(0.050, 0.036, 0.028), iris=(0.07, 0.045, 0.03)),
)
COUNT, MODEL = 3, 'Spearman'
ALSO = ['Spearman-Mediterranean']
SLOTS = [(0.0, 0, 0.66), (-0.62, 0, -0.40), (0.63, 0, -0.26)]  # by together.py
LARGER = {}


def build(k=0):
    global _p
    p = _p = Somebody(MEN[k], k)
    dye = M.woven('dyed wool', (0.80, 0.80, 0.80), threads=700, deep=0.88)
    linen = M.woven(f'linen {k}', ((0.50, 0.42, 0.30), (0.42, 0.31, 0.19), (0.47, 0.38, 0.25))[k], threads=700, deep=0.88)
    leather = M.hide(f'leather {k}', ((0.15, 0.075, 0.035), (0.10, 0.055, 0.030), (0.20, 0.105, 0.05))[k], rough=0.6)
    cord, bronze = M.plain('sinew', (0.42, 0.32, 0.20), 0.8), armour.bronze()
    p.shirt(linen, sleeve=(0.42, 0.30, 0.46)[k], slack=0.04, belted=0.036)
    p.skirt(linen, long=(0.34, 0.36, 0.33)[k], flare=0.42, folds=(10, 9, 11)[k], trim=(0.15, dye), trim_team=0.5)
    if k == 1: armour.breastplate(p, bronze, leather)
    else: armour.three_discs(p, bronze, leather)
    armour.samnite_belt(p, bronze)
    armour.greaves(p, bronze, 'RL' if k != 1 else 'L')
    p.shoes(leather, high=0.012, cord=cord)
    p.cuff(leather, 'R', far=0.080)
    if k == 1:
        h = armour.montefortino(p, bronze, feathers=False, plume=True)
        p.beard(0.045)
    else:
        h = armour.italic(p, bronze)
        if k == 2: p.beard(0.022)
    p.hair(long=0.030, lift=0.12, count=900, few=26, triangles=360)
    p.brows()
    armour.round_shield(p)
    armour.spear(p)
    p.finish()
    return p.body, p.rig, p.parts


def pieces(body, rig, parts, k): return _p.pieces(3700)


def actions(rig):
    import spearmen
    return spearmen.actions(rig)

"""
Longswordsman: dismounted men-at-arms with a sword for two hands. References: docs/ios-port/units/refs/Longswordsman.md.
Europe: one company between 1400 and 1470, when coats of arms, mail and the first white harnesses were worn side by side.
"""
import math
import bpy  # before bmesh, which it brings along
from mathutils import Vector
import blades
import craft
import drills
import materials as M
import stuffs as S
import sword_drill
from armoury import Soldier
from pikeman import EUROPE, who
from wardrobe import held

DROP = 0.95


def europe(k):
    """One in a bascinet with its snout down, a dyed coat over mail and plate; one in a brigandine, sallet and bevor, his arms in plate; one in full harness with an armet, a plume and a sash"""
    import kit_europe as E
    men = (who('broad', 51, 0.5, skin='middleage_caucasian_male', tint=(0.86, 0.70, 0.58), hair=(0.085, 0.060, 0.045), iris=(0.13, 0.08, 0.04)),
           who('soldier', 62, 0.45, skin='middleage_caucasian_male', tint=(0.88, 0.72, 0.60), hair=(0.22, 0.14, 0.07), iris=(0.10, 0.13, 0.15)),
           who('veteran', 73, 0.3, skin='young_caucasian_male', tint=(0.90, 0.76, 0.66), hair=(0.16, 0.085, 0.040), iris=(0.10, 0.12, 0.08)))
    p = Soldier(men[k], k)
    steel, mail = S.plate('steel', ((0.50, 0.495, 0.48), (0.54, 0.53, 0.515), (0.60, 0.595, 0.58))[k], rough=(0.32, 0.30, 0.22)[k]), S.mail('mail')
    brass, hide = M.metal('brass', (0.62, 0.45, 0.20)), S.leather('belt', (0.085, 0.045, 0.025))
    p.brows()
    if k == 0:
        p.hose((S.cloth('black hose', (0.045, 0.042, 0.045)),) * 2)
        E.leg_harness(p, steel, wing=0.020, point=0.7)
        E.mail_sleeves(p, S.mail('mail on arms', scale=S.BODY), to=1.55)
        E.mail_skirt(p, mail, long=0.27)
        p.bodice(S.cloth('jupon'), bottom=-0.05, off=0.024, smooth=16, team=0.5, sleeve=0.24, neck=-0.02, lid=True, triangles=760, detail=p.quilted(0.055, 0.004))
        p.tails(S.cloth('jupon'), long=0.19, top=0.0, flare=0.16, folds=8, deep=0.04, team=0.5, few=(18, 2), off=0.018, trim=[(0.80, 1.0, S.cloth('hem'), 0.0)])
        p.girdle(hide, wide=0.040, down=0.075, buckle=brass, strap=0.16, tilt=0.02, off=0.008)
        E.arm_harness(p, steel, upper=True)
        E.gauntlets(p, steel, cuff=0.085, flare=0.034)
        E.bascinet(p, steel, 'hounskull', up=0, trim=brass)
        E.aventail(p, mail)
        blades.longsword(p, 'XVIa', hilt=S.plate('hilt', (0.36, 0.35, 0.34), rough=0.35))
    elif k == 1:
        p.hair(long=0.05, under=p.skull()[0].z + 0.004, count=1400, triangles=360, few=36)
        p.hose((S.cloth('nation hose'),) * 2, teams=(0.0, 0.0))
        E.leg_harness(p, steel, greaves=False, sabatons=False)
        E.doublet(p, S.cloth('black fustian', (0.045, 0.043, 0.050)), body=False)
        E.brigandine(p, S.cloth('velvet', (0.50, 0.50, 0.50)), M.plain('white studs', (0.98, 0.98, 0.98), 0.4), team=0.5)
        p.girdle(hide, buckle=brass, strap=0.08)
        E.pauldrons(p, steel, lames=2, size=0.86, rondel=True)
        E.arm_harness(p, steel, upper=False)
        E.gauntlets(p, steel)
        E.sallet(p, steel, tail=0.120, visor=True), E.bevor(p, steel, high=0.060)
        p.footwear(S.leather('tall boots', (0.11, 0.055, 0.028)), high=0.30, slouch=0.005, flare=0.008)
        E.sword(p, steel, brass, long=0.30, side='R', angle=(12, 4), grip=0.085, guard=0.030)
        blades.longsword(p, 'XVIIIa', long=0.95, wide=0.056, hilt=brass, cover=S.leather('grip leather', (0.05, 0.045, 0.045)))
    else:
        p.hose((S.cloth('black hose', (0.045, 0.042, 0.045)),) * 2)
        E.leg_harness(p, steel, wing=0.034, point=0.5)
        E.mail_sleeves(p, S.mail('mail on arms', scale=S.BODY), to=1.2)
        E.mail_skirt(p, mail, long=0.20)
        p.bodice(S.cloth('arming doublet', (0.10, 0.05, 0.035)), bottom=-0.04, off=0.012, sleeve=0.16, triangles=420)
        E.breastplate(p, steel, plackart=True), E.backplate(p, steel)
        E.fauld(p, steel, lames=4, tassets=0.19)
        E.pauldrons(p, steel, lames=3, size=1.06, flute=0.003)
        E.arm_harness(p, steel, upper=True, wing=0.036)
        E.gauntlets(p, steel, cuff=0.13, flare=0.036)
        E.standard(p, mail, brass)
        E.armet(p, steel, plume=S.cloth('plume'), trim=brass)
        p.taut(S.cloth('sash'), 'R', wide=0.085, made_of='silk', team=0.5, name='sash', off=0.006, low=0.02, fine=lambda u, v: 0.004 * math.sin(v * 15 + u * 9))
        blades.longsword(p, 'XVIa', long=0.96, hilt=brass, cover=S.leather('grip leather', (0.16, 0.03, 0.02)))
    return p


PEOPLES = {'Europe': (europe, 'Longswordsman', ['Longswordsman-NorthEurope', 'Longswordsman-Mediterranean', 'Longswordsman-EastEurope', 'Longswordsman-America'])}


def version(people):
    dress, model, also = PEOPLES[people]
    state = {}
    def build(k=0):
        p = state['p'] = dress(k)
        return p.body, p.rig, p.parts
    def rigged(poser, done): state['poser'] = poser
    return dict(MODEL=model, ALSO=also, COUNT=3, SLOTS=[(0.0, 0, 0.30), (-0.44, 0, -0.14), (0.44, 0, -0.12)], BONES=drills.bones(DROP), LARGER={}, build=build, pieces=lambda body, rig, parts, k: state['p'].pieces(3300),
                held=held, rigged=rigged, actions=lambda rig: sword_drill.actions(state['poser'], DROP))

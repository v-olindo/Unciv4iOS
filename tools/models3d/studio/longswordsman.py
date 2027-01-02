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
from pikeman import EAST, EUROPE, NEAR, who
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
        E.brigandine(p, S.cloth('velvet'), M.metal('gilt studs', (0.72, 0.55, 0.26)), team=0.5)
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


def east_asia(k):
    """Armoured foot of the Southern Song with the great sabre that stopped the Jin horse, 1130 to 1160: a file leader with plume and ear wings, his suit of laced plates complete; a second man with a red tassel; a third with his helmet on his back and a cloth on his head"""
    import kit_east as K
    import kit_near as N
    men = (who('broad', 503, 0.55, EAST, skin='middleage_asian_male', tint=(0.80, 0.62, 0.46), hair=(0.022, 0.018, 0.016), iris=(0.045, 0.028, 0.016)),
           who('lean', 509, 0.35, EAST, skin='young_asian_male', tint=(0.86, 0.69, 0.53), hair=(0.020, 0.017, 0.016), iris=(0.040, 0.026, 0.016)),
           who('stout', 521, 0.40, EAST, skin='middleage_asian_male', tint=(0.76, 0.58, 0.43), hair=(0.026, 0.020, 0.017), iris=(0.050, 0.030, 0.018)))
    p = Soldier(men[k], k)
    iron = S.plate('lamellae', ((0.36, 0.355, 0.345), (0.30, 0.295, 0.29), (0.27, 0.262, 0.255))[k], rough=(0.28, 0.36, 0.42)[k], rust=(0.05, 0.15, 0.28)[k])
    lace, edge = S.cloth('lacing', ((0.34, 0.055, 0.035), (0.20, 0.11, 0.06), (0.16, 0.09, 0.05))[k]), S.cloth('border')
    brass, hide, red = M.metal('gilt', (0.66, 0.47, 0.18)), S.leather('belt', (0.075, 0.045, 0.030)), S.leather('red belt', (0.24, 0.022, 0.014), rough=0.4)
    hemp, white = S.cloth('hemp', (0.44, 0.39, 0.30)), S.cloth('white silk', (0.66, 0.62, 0.54))
    cap = p.skull()[0].z + 0.002
    p.brows()
    p.hair(long=0.028, lift=0.10, under=cap, count=1600, triangles=320, few=40)
    if k != 1: p.beard((0.040, 0.024)[k > 0], triangles=(340, 260)[k > 0], count=(1000, 800)[k > 0])
    else: p.beard(0.006, triangles=160, count=500)
    if k == 1: p.footwear(S.cloth('black cloth', (0.035, 0.033, 0.035), rough=0.8), high=0.0, toe=0.006, sole=0.010, shaft=0.003, off=0.004)
    else: K.cloth_boots(p, (S.cloth('blue boots', (0.030, 0.070, 0.26)), None, None)[k], high=0.26, sole=k == 0)
    p.trousers(hemp, ease=(0.010, 0.036), widen=(0.52, 0.42), bottom=0.24 if k == 1 else 0.20, gathered=True, slack=0.10, triangles=820, made_of='linen')
    if k == 1: K.leg_cloths(p, hemp, turns=8)
    K.robe(p, S.cloth('war robe'), long=(0.62, 0.58, 0.58)[k], team=0.5, sleeve=1.93, cross=False, collar=white, folds=8, ease=0.024, flare=0.22)
    K.lamellar(p, iron, lace, edge, skirts=(0.54, 0.50, 0.48)[k], shoulders=k != 2, rows=9, team=1.0)
    if k == 0:
        K.belly_cloth(p, S.brocade('belly silk', (0.46, 0.46, 0.46), (0.98, 0.94, 0.80), size=0.06), edge=S.cloth('belly edge', (0.10, 0.20, 0.19)), team=0.5)
        N.belt_of_plates(p, red, brass, wide=0.044, count=11, down=-0.004, off=0.036)
    K.sash(p, white if k != 1 else hemp, wide=0.050, ends=0.40, off=0.026 if k == 0 else 0.018, side=-14, z=-0.03 if k == 0 else 0.0)
    if k: p.girdle(hide, wide=0.034, down=0.0, off=0.030, buckle=brass)
    p.scarf(S.cloth('neck silk'), team=(0.0, 0.5, 0.0)[k], thick=0.020, triangles=300, end=0.10)
    if k < 2:
        at = K.spired_helmet(p, iron, brass, plume=M.strands('tassel', (0.42, 0.045, 0.035) if k else (0.80, 0.80, 0.80), 1.2), plume_team=1.0 if k else 0.5, feather=None)
        if k == 0:
            K.ear_wings(p, at, brass)
            K.horse_plume(p, M.strands('plume hair', (0.80, 0.80, 0.80), 1.2), at(0, 0.0) + Vector((0, 0, 0.080)), team=0.0)
        K.neck_plates(p, iron, lace, edge, rows=4, top=0.055)
    else:
        K.head_cloth(p, S.cloth('black cloth', (0.035, 0.033, 0.035), rough=0.8))
        K.helmet_on_back(p, iron, brass)
    blades.sabre(p, long=0.97, wide=0.046, grip=0.37, curve=0.052, straight=4.0, widen=0.10, taper=0.90, disc=0.042, collar=0.11, hilt=brass, cover=S.cloth('grip cord', ((0.36, 0.05, 0.035), (0.30, 0.24, 0.16), (0.10, 0.07, 0.05))[k]), pommel=False, ring=(S.cloth('ring cloth'), 0.0))
    return p


def near_east(k):
    """Chosen men on foot at the storming of a wall, 1470 to 1517: a veteran in mail and plates, arm guards, knee cups and greaves; a young one with the great disc and a cane shield; a broad one in a shorter coat and yellow boots, a mace at his belt"""
    import kit_east as E
    import kit_near as K
    men = (who('broad', 541, 0.50, NEAR, skin='middleage_caucasian_male', tint=(0.66, 0.47, 0.34), hair=(0.060, 0.050, 0.045), iris=(0.055, 0.032, 0.018)),
           who('lean', 547, 0.30, NEAR, skin='young_caucasian_male2', tint=(0.78, 0.60, 0.47), hair=(0.055, 0.034, 0.022), iris=(0.12, 0.13, 0.12)),
           who('stout', 557, 0.45, NEAR, skin='middleage_caucasian_male', tint=(0.70, 0.51, 0.38), hair=(0.030, 0.022, 0.018), iris=(0.06, 0.035, 0.02)))
    p = Soldier(men[k], k)
    steel = S.plate('steel', ((0.44, 0.435, 0.425), (0.52, 0.515, 0.50), (0.40, 0.392, 0.38))[k], rough=(0.28, 0.24, 0.36)[k], rust=(0.06, 0.0, 0.18)[k])
    mail, gilt, hide = S.mail('mail', (0.36, 0.345, 0.33)), M.metal('gilt', (0.66, 0.47, 0.18)), S.leather('belt', (0.20, 0.10, 0.05))
    cap = p.skull()[0].z - 0.008
    p.brows()
    p.hair(long=0.022, lift=0.12, under=cap, count=1500, triangles=300, few=36)
    p.beard((0.050, 0.006, 0.026)[k], triangles=(520, 160, 380)[k], count=(2000, 600, 1500)[k])
    K.soft_boots(p, (S.leather('red boots', (0.28, 0.050, 0.032)), S.leather('red boots', (0.28, 0.050, 0.032)), S.leather('yellow boots', (0.42, 0.25, 0.075)))[k], high=(0.16, 0.28, 0.28)[k])
    if k == 0: K.sirwal(p, S.cloth('trousers'), team=0.0, full=0.026, end=0.14, under=0.40, slack=0.08, made_of='wool')
    else: K.sirwal(p, S.cloth('trousers'), team=(0, 0.5, 0.0)[k], full=0.048, end=0.24, under=0.40, made_of='wool')
    if k == 0: K.knees_and_shins(p, steel, mail, trim=gilt)
    E.robe(p, S.cloth('undercoat', ((0.19, 0.040, 0.045), (0.34, 0.30, 0.21), (0.11, 0.15, 0.24))[k]), long=(0.40, 0.46, 0.42)[k], team=1.0, top=False, sleeve=1.93, ease=0.016, flare=0.16, folds=6)
    K.mail_and_plates(p, mail, steel, gilt, long=(0.34, 0.36, 0.30)[k], disc=k == 1, disc_behind=False, columns=(2, 4, 2)[k], rows=(7, 6, 6)[k])
    K.arm_guards(p, steel, hide, trim=gilt if k == 0 else None, sides=('RL', 'R', 'RL')[k])
    E.sash(p, S.cloth('silk sash'), team=0.5 if k != 1 else 0.0, wide=0.075, ends=0.32, side=(-22, 26, -22)[k], off=0.014)
    p.girdle(hide, wide=0.030, down=0.0, off=0.030, buckle=gilt)
    K.mail_helmet(p, steel, mail, tall=(0.060, 0.050, 0.045)[k], fluted=(36, 30, 0)[k], high=0.036, pad=0.021, trim=gilt, nose=k != 1, open_=(36, 24, 40)[k])
    if k != 1: K.turban(p, S.cloth('helmet cloth'), team=0.0 if k == 0 else 0.5, turns=4, fat=0.030, high=0.045, tail=0.18, low=0.000)
    if k == 1: K.round_shield(p, S.cloth('silk on cane', (0.66, 0.66, 0.66), rough=0.45), steel, radius=0.28, team=0.5, rings=[(0.55, S.cloth('white silk', (1.0, 1.0, 1.0))), (0.88, S.cloth('white silk', (1.0, 1.0, 1.0)))])
    if k == 2: K.mace(p, steel)
    blades.sabre(p, long=(0.94, 0.94, 0.84)[k], wide=(0.050, 0.050, 0.042)[k], grip=0.225, curve=0.085, straight=2.6, widen=0.24, taper=0.74, cross=0.078, hilt=gilt if k != 2 else steel, cover=M.plain('ivory', (0.66, 0.58, 0.44), 0.35) if k != 2 else S.leather('black grip', (0.035, 0.028, 0.025)))
    return p


SWORDS = {'EastAsia': dict(back=-0.285, tip=0.97 * 1.08, plant=(-0.17, -0.29)), 'NearEast': dict(back=-0.190, tip=0.94 * 1.08, plant=(-0.15, -0.21))}
PEOPLES = {'Europe': (europe, 'Longswordsman', ['Longswordsman-NorthEurope', 'Longswordsman-Mediterranean', 'Longswordsman-EastEurope', 'Longswordsman-America']),
           'EastAsia': (east_asia, 'Longswordsman-EastAsia', []), 'NearEast': (near_east, 'Longswordsman-NearEast', [])}


def version(people):
    dress, model, also = PEOPLES[people]
    state = {}
    def build(k=0):
        p = state['p'] = dress(k)
        return p.body, p.rig, p.parts
    def rigged(poser, done): state['poser'] = poser
    return dict(MODEL=model, ALSO=also, COUNT=3, SLOTS=[(0.0, 0, 0.44), (-0.60, 0, -0.3), (0.60, 0, -0.26)], BONES=drills.bones(DROP), LARGER={}, build=build, pieces=lambda body, rig, parts, k: state['p'].pieces(3300),
                held=held, rigged=rigged, actions=lambda rig: sword_drill.actions(state['poser'], DROP, **SWORDS.get(people, {})))

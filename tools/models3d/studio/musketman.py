"""
Musketman: foot soldiers with a matchlock. References: docs/ios-port/units/refs/Musketman.md.
Europe: a musketeer of the Dutch and Swedish wars, 1600 to 1635, with fork, bandolier and smouldering match.
"""
import bpy  # before bmesh, which it brings along
from mathutils import Vector
import craft
import drills
import longarms
import materials as M
import musket_drill
import stuffs as S
from armoury import Soldier
from pikeman import EUROPE, who
from wardrobe import held

DROP = 0.95


def europe(k):
    """A sergeant's favourite in a buff coat and plumed hat, with a scarf in the army's colour; one in doublet and montero cap; one with a broad plain hat, his doublet in the nation's colours"""
    import kit_europe as E
    import kit_shot as K
    men = (who('soldier', 104, 0.35, skin='middleage_caucasian_male', tint=(0.90, 0.74, 0.63), hair=(0.20, 0.11, 0.05), iris=(0.10, 0.13, 0.15)),
           who('stout', 117, 0.40, skin='middleage_caucasian_male', tint=(0.86, 0.69, 0.57), hair=(0.085, 0.060, 0.045), iris=(0.12, 0.08, 0.04)),
           who('lean', 131, 0.25, skin='young_caucasian_male2', tint=(0.90, 0.75, 0.65), hair=(0.33, 0.19, 0.08), iris=(0.09, 0.13, 0.17)))
    p = Soldier(men[k], k)
    brass, hide = M.metal('brass', (0.62, 0.45, 0.20)), S.leather('belt', (0.16, 0.085, 0.04))
    steel, shoe = S.plate('steel'), S.leather('shoe', ((0.05, 0.030, 0.022), (0.09, 0.05, 0.03), (0.045, 0.032, 0.028))[k])
    cap = p.skull()[0].z + 0.002
    p.brows()
    grey, wood = S.cloth('grey knit', (0.33, 0.31, 0.28)), M.wood('measures', ((0.15, 0.06, 0.03), (0.10, 0.10, 0.07), (0.20, 0.11, 0.05))[k], 0.5)
    if k == 0:
        p.hair(long=0.115, under=cap, count=2400, triangles=620, few=60, swings=True)
        p.beard(0.016, triangles=300, count=1400)
        K.stockings(p, S.cloth('white knit', (0.60, 0.56, 0.48)))
        K.breeches(p, S.cloth('breeches'), team=0.5)
        K.garters(p, S.cloth('ribbon'), team=0.0)
        K.doublet(p, S.cloth('sleeves'), team=0.0, body=False, skirt=0, collar=False)
        K.buff_coat(p, S.leather('buff', (0.46, 0.31, 0.135), rough=0.75, worn=0.25), lace=S.cloth('lace', (0.10, 0.06, 0.04)))
        K.scarf(p, S.cloth('scarf'), team=0.5)
        K.band(p)
        K.bandolier(p, hide, wood)
        K.hat(p, S.felt('black felt', (0.045, 0.040, 0.038)), crown=0.075, brim=0.110, cock=(62, 0.075), ribbon=S.cloth('hat band'), ribbon_team=0.0, plume=S.cloth('plume'), plume_team=0.5)
    elif k == 1:
        p.beard(0.030, triangles=480)
        K.stockings(p, grey)
        K.breeches(p, S.cloth('russet breeches', (0.13, 0.085, 0.06)), full=0.050)
        K.garters(p, S.cloth('grey ribbon', (0.33, 0.31, 0.28)), bow=False)
        K.doublet(p, S.cloth('dyed doublet'), team=0.5, buttons=M.plain('button', (0.97, 0.97, 0.97), 0.4), collar=False)
        K.band(p, reach=0.034)
        p.girdle(hide, buckle=brass)
        K.bandolier(p, hide, wood)
        K.montero(p, S.cloth('cap cloth'), team=0.0)
    else:
        p.hair(long=0.090, under=cap, count=2200, triangles=560, few=56)
        K.stockings(p, S.cloth('dyed knit'), team=0.5)
        K.breeches(p, S.cloth('grey breeches', (0.26, 0.24, 0.215)), full=0.034)
        K.garters(p, S.cloth('ribbon'), team=0.5)
        K.doublet(p, S.cloth('grey doublet', (0.30, 0.275, 0.24)), teams=(0.5, 0.5), looks=(S.cloth('dyed sleeve'),) * 2, buttons=brass, collar=False)
        K.band(p, reach=0.038)
        K.scarf(p, S.cloth('scarf'), team=0.0, wide=0.085)
        K.bandolier(p, hide, wood)
        K.hat(p, S.felt('brown felt', (0.125, 0.085, 0.055)), crown=0.095, brim=0.095, flat=0.55, ribbon=S.leather('hat cord', (0.04, 0.03, 0.025)), droop=0.022)
    K.latchet_shoes(p, shoe, rose=S.cloth('rose') if k == 0 else None, team=0.0)
    K.flask(p, M.plain('horn', (0.16, 0.10, 0.06), 0.4), brass)
    if k != 1: E.sword(p, steel, brass if k == 0 else steel, long=0.78, angle=(56, 6), guard=0.085, scabbard=S.leather('scabbard', (0.03, 0.022, 0.018)))
    longarms.musket(p, 'europe', wood=((0.20, 0.10, 0.045), (0.14, 0.075, 0.035), (0.24, 0.13, 0.06))[k])
    return p


GUNS = {'Europe': longarms.Gun(1.14 * 1.05, butt=-0.405 * 1.05)}
PEOPLES = {'Europe': (europe, 'Musketman', ['Musketman-NorthEurope', 'Musketman-Mediterranean', 'Musketman-EastEurope', 'Musketman-America'], True)}


def version(people):
    dress, model, also, fork = PEOPLES[people]
    state = {}
    def build(k=0):
        p = state['p'] = dress(k)
        return p.body, p.rig, p.parts
    def rigged(poser, done): state['poser'] = poser
    return dict(MODEL=model, ALSO=also, COUNT=3, SLOTS=[(0.0, 0, 0.30), (-0.44, 0, -0.14), (0.44, 0, -0.12)], BONES=drills.bones(DROP, longarms.musket_bones(fork)), LARGER={}, build=build, pieces=lambda body, rig, parts, k: state['p'].pieces(3300),
                held=held, rigged=rigged, actions=lambda rig: musket_drill.actions(state['poser'], DROP, GUNS[people], fork))

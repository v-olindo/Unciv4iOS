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
from pikeman import EAST, EUROPE, NEAR, who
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
        K.doublet(p, S.cloth('dyed doublet'), team=0.5, buttons=M.metal('pewter button', (0.52, 0.51, 0.48)), collar=False)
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


def east_asia(k):
    """Gunners of the Ming and of Joseon with the light bird gun, 1580 to 1640: a southern Chinese in felt hat and short coat, his legs bound; a Korean in white coat and dark vest, a red plume on his black hat; a northern Chinese in a studded vest"""
    import kit_east as E
    men = (who('soldier', 601, 0.35, EAST, skin='middleage_asian_male', tint=(0.79, 0.61, 0.45), hair=(0.022, 0.018, 0.016), iris=(0.045, 0.028, 0.016)),
           who('lean', 613, 0.25, EAST, skin='young_asian_male', tint=(0.87, 0.71, 0.56), hair=(0.020, 0.017, 0.016), iris=(0.040, 0.026, 0.016)),
           who('stout', 617, 0.40, EAST, skin='middleage_asian_male', tint=(0.82, 0.65, 0.49), hair=(0.030, 0.025, 0.022), iris=(0.050, 0.030, 0.018)))
    p = Soldier(men[k], k)
    white, black = S.cloth('white cotton', (0.64, 0.61, 0.54)), S.cloth('black cloth', (0.035, 0.033, 0.035), rough=0.8)
    hide, brass, bamboo = S.leather('belt', (0.075, 0.045, 0.030)), M.metal('brass', (0.62, 0.45, 0.20)), M.wood('bamboo', (0.42, 0.30, 0.13), 0.45)
    cap = p.skull()[0].z + 0.002
    p.brows()
    p.hair(long=0.028, lift=0.10, under=cap, count=1600, triangles=320, few=40)
    p.beard((0.014, 0.008, 0.030)[k], triangles=(220, 180, 300)[k], count=(700, 500, 900)[k])
    p.footwear(black, high=0.0 if k != 2 else 0.10, toe=0.006, sole=0.010, shaft=0.004, off=0.004, sole_look=S.cloth('white sole', (0.55, 0.52, 0.46)))
    p.trousers((S.cloth('blue trousers', (0.075, 0.095, 0.15)), white, S.cloth('grey trousers', (0.25, 0.235, 0.21)))[k], ease=(0.012, 0.044), widen=(0.64, 0.50), bottom=0.26 if k != 2 else 0.10, gathered=True, slack=0.12, triangles=900, made_of='linen')
    if k != 2: E.leg_cloths(p, (white, S.cloth('leg cloth', (0.50, 0.47, 0.41)))[k], cord=S.cloth('tie', (0.05, 0.05, 0.07)), turns=7)
    if k == 0:
        E.robe(p, S.cloth('war coat'), long=0.34, team=0.5, cross=True, collar=S.cloth('collar band'), collar_team=0.0, sleeve=1.90, folds=8, hem=S.cloth('hem'), hem_team=0.0)
        E.sash(p, S.cloth('red sash', (0.36, 0.055, 0.040)), wide=0.055, ends=0.24, side=22, off=0.012)
        E.felt_hat(p, S.felt('black felt', (0.040, 0.037, 0.036)), brim=0.075, crown=0.040, band=S.cloth('hat band', (0.34, 0.055, 0.035)), plume=M.strands('tassel', (0.42, 0.045, 0.035), 1.2), plume_team=1.0, cord=black)
    elif k == 1:
        E.robe(p, white, long=0.46, team=1.0, cross=True, collar=white, sleeve=1.94, folds=10, ease=0.036, flare=0.20, stiff_top=True)
        p.bodice(S.cloth('vest'), bottom=-0.04, off=0.036, smooth=16, team=0.5, sleeve=0.02, neck=-0.018, triangles=620, name='vest', lid=True, thick=0.005)
        p.tails(S.cloth('vest'), long=0.40, top=-0.012, flare=0.40, folds=8, deep=0.03, team=0.5, few=(20, 4), span=(-170, 170), stiff=10, off=0.028, gap=0.022)
        E.sash(p, S.cloth('belt cloth'), team=0.0, wide=0.045, ends=0.34, side=-12, off=0.014)
        E.head_band(p, white, ends=0.12)
        E.felt_hat(p, S.felt('black felt', (0.030, 0.028, 0.030)), brim=0.100, crown=0.048, plume=M.strands('tassel', (0.42, 0.045, 0.035), 1.2), plume_team=1.0, cord=black)
    else:
        E.robe(p, S.cloth('long coat', (0.085, 0.10, 0.13)), long=0.50, team=1.0, cross=True, collar=white, sleeve=1.93, folds=9, flare=0.30, stiff_top=True)
        E.studded_coat(p, S.cloth('studded cloth'), M.metal('brass studs', (0.72, 0.55, 0.26)), long=0.16, team=0.5, sleeve=0, edge=S.cloth('vest border'), edge_team=0.0, collar=False, across=0.042, off=0.034, flare=0.60)
        E.sash(p, S.cloth('silk sash'), team=0.0, wide=0.050, ends=0.28, side=18, off=0.014)
        E.head_cloth(p, S.cloth('red cloth', (0.34, 0.050, 0.035)))
    E.powder_tubes(p, bamboo, hide, count=10)
    K_flask(p, M.plain('gourd', (0.30, 0.13, 0.06), 0.35), brass)
    import kit_line as L
    L.pouch(p, hide, -62, p.waist.z - 0.060, size=(0.10, 0.10, 0.045), flap=0.6, name='match bag', triangles=28, off=0.014)
    if k != 1:
        import kit_europe
        kit_europe.sword(p, S.plate('steel'), brass, long=0.60, guard=0.030, angle=(40, 6), scabbard=S.leather('black scabbard', (0.028, 0.022, 0.020), rough=0.3))
    longarms.musket(p, 'east', wood=((0.17, 0.085, 0.04), (0.24, 0.10, 0.05), (0.12, 0.055, 0.028))[k], fork=False, trim=brass)
    return p


def K_flask(p, look, mount):
    import kit_shot
    kit_shot.flask(p, look, mount)


def near_east(k):
    """Musketeers of Safavid Persia and the lands beside it, 1600 to 1660: one after Habiballah's drawing, his doublet closed with frogs, his shins bound with striped cloth; one after the portrait of an African soldier of Isfahan, in a wide-skirted coat and turned-up hat; one in turban and long kaftan"""
    import kit_east as E
    import kit_line as L
    import kit_near as K
    men = (who('lean', 631, 0.30, NEAR, skin='young_caucasian_male2', tint=(0.80, 0.62, 0.49), hair=(0.035, 0.024, 0.018), iris=(0.06, 0.035, 0.02)),
           who('soldier', 643, 0.30, {'african': 1.0}, skin='young_african_male', tint=(0.66, 0.52, 0.43), hair=(0.016, 0.014, 0.013), iris=(0.035, 0.022, 0.015)),
           who('stout', 653, 0.40, NEAR, skin='middleage_caucasian_male', tint=(0.70, 0.51, 0.38), hair=(0.060, 0.050, 0.044), iris=(0.06, 0.035, 0.02)))
    p = Soldier(men[k], k)
    white, brass, steel = S.cloth('white linen', (0.66, 0.62, 0.54)), M.metal('brass', (0.62, 0.45, 0.20)), S.plate('steel')
    hide, black = S.leather('belt', (0.16, 0.080, 0.040)), S.cloth('black cloth', (0.030, 0.028, 0.032))
    gold = S.cloth('gold braid', (0.62, 0.44, 0.15))
    cap = p.skull()[0].z - 0.006
    p.brows()
    p.hair(long=(0.050, 0.014, 0.022)[k], lift=0.14, under=cap, count=(1700, 1300, 1400)[k], triangles=300, few=36)
    if k != 1: p.beard((0.010, 0, 0.046)[k], triangles=(200, 0, 480)[k], count=(700, 0, 1700)[k])
    if k == 2: K.soft_boots(p, S.leather('yellow boots', (0.42, 0.25, 0.075)), high=0.20)
    else: K.slippers(p, S.leather('pale shoes', (0.56, 0.50, 0.40)))
    if k == 0:
        import kit_shot
        kit_shot.breeches(p, S.brocade('figured breeches', (0.20, 0.095, 0.030), (0.34, 0.20, 0.070), size=0.05, scale=S.BODY), full=0.040, below=0.070, made_of='silk')
        K.striped_wraps(p, S.cloth('blue wraps', (0.030, 0.045, 0.12)), gold, turns=8, top=0.03)
        p.bodice(S.cloth('doublet'), bottom=-0.04, off=0.016, smooth=14, team=0.5, sleeve=0.085, triangles=720, name='robe', made_of='silk')
        K.frogs(p, gold, count=6, half=20, start=0.040, step=0.060, pair=0.011)
        p.tails(S.cloth('doublet'), long=0.11, top=-0.014, flare=0.34, folds=6, deep=0.02, team=0.5, few=(18, 2), stiff=14, made_of='silk')
        p.sleeves(S.cloth('doublet'), to=1.93, ease=0.019, slack=0.10, team=0.5, made_of='silk', near=0.022, start=0.062)
        p.collar(S.cloth('green collar', (0.06, 0.13, 0.07)), high=0.026)
        E.sash(p, S.cloth('patterned sash', (0.52, 0.50, 0.46)), wide=0.090, ends=0.24, side=8, off=0.012)
        K.cap(p, S.cloth('grey cap', (0.34, 0.36, 0.40)), high=0.095, point=0.95)
        K.turban(p, S.striped('fringed shawl', (0.045, 0.030, 0.025), (0.45, 0.30, 0.12), wide=0.012), turns=6, fat=0.042, high=0.070, tail=0.26)
    elif k == 1:
        K.sirwal(p, S.cloth('orange trousers'), team=0.5, full=0.030, end=0.30, under=0.40, slack=0.08, made_of='wool')
        K.striped_wraps(p, white, S.cloth('green ribbon', (0.045, 0.085, 0.060)), turns=5, top=0.03)
        E.robe(p, S.cloth('coat'), long=0.40, team=0.5, cross=False, sleeve=1.92, folds=12, flare=0.55)
        at = L.chest(p)
        K.braids(p, [[at(s_ * a, p.neck.z - 0.085 - i * 0.032, 0.002) for a in (26, 34, 43)] for i in range(8) for s_ in (-1, 1)], gold)
        K.lapels(p, black, white)
        p.girdle(S.leather('pouch belt', (0.10, 0.050, 0.028)), wide=0.040, down=0.0, off=0.013, buckle=brass)
        for a in (-38, -62, 38, 62): L.pouch(p, S.leather('tooled leather', (0.075, 0.045, 0.030)), a, p.waist.z - 0.050, size=(0.085, 0.085, 0.032), mark=brass, name='cartridge pouch', triangles=26, off=0.006)
        K.fur_cap(p, S.cloth('hat cloth'), brim=S.cloth('hat brim', (0.97, 0.95, 0.90)), team=0.5, brim_team=0.5, plume=S.cloth('white feather', (0.72, 0.70, 0.66)), plume_team=1.0)
    else:
        K.sirwal(p, S.cloth('red trousers', (0.28, 0.050, 0.038)), full=0.040, end=0.16, under=0.52, made_of='wool')
        E.robe(p, S.cloth('undercoat', (0.52, 0.45, 0.32)), long=0.54, team=1.0, top=False, sleeve=1.93, ease=0.018, flare=0.20)
        K.kaftan(p, S.cloth('kaftan'), long=0.50, team=0.5, buttons=gold, sleeve=1.10, flare=0.30, front=S.cloth('facing'), front_team=0.0)
        E.sash(p, S.cloth('sash'), team=0.0, wide=0.090, ends=0.28, side=24, off=0.014)
        K.cap(p, S.cloth('red cap', (0.36, 0.050, 0.035)), high=0.060, point=0.3)
        K.turban(p, white, turns=8, fat=0.046, high=0.085, tail=0.0)
    if k != 1: p.girdle(hide, wide=0.030, down=0.0, off=0.030, buckle=brass)
    K_flask(p, M.plain('boiled leather', (0.050, 0.035, 0.028), 0.4), brass)
    import kit_europe
    kit_europe.sword(p, steel, brass, long=0.70, guard=0.062, angle=(40, 6), scabbard=S.leather('scabbard', (0.040, 0.026, 0.020)))
    longarms.musket(p, 'near', wood=((0.050, 0.032, 0.024), (0.28, 0.14, 0.06), (0.17, 0.085, 0.04))[k], fork=False, trim=brass if k != 1 else S.plate('silver', (0.60, 0.59, 0.57), rough=0.25))
    return p


GUNS = {'Europe': longarms.Gun(1.14 * 1.05, butt=-0.405 * 1.05), 'EastAsia': longarms.Gun(0.96 * 1.05, butt=longarms.STOCKS['bird'][0][0] * 1.05), 'NearEast': longarms.Gun(1.16 * 1.05, butt=longarms.STOCKS['faceted'][0][0] * 1.05)}
PEOPLES = {'Europe': (europe, 'Musketman', ['Musketman-NorthEurope', 'Musketman-Mediterranean', 'Musketman-EastEurope', 'Musketman-America'], True),
           'EastAsia': (east_asia, 'Musketman-EastAsia', [], False), 'NearEast': (near_east, 'Musketman-NearEast', [], False)}


def version(people):
    dress, model, also, fork = PEOPLES[people]
    state = {}
    def build(k=0):
        p = state['p'] = dress(k)
        return p.body, p.rig, p.parts
    def rigged(poser, done): state['poser'] = poser
    return dict(MODEL=model, ALSO=also, COUNT=3, SLOTS=[(0.0, 0, 0.46), (-0.60, 0, -0.3), (0.60, 0, -0.26)], BONES=drills.bones(DROP, longarms.musket_bones(fork)), LARGER={}, build=build, pieces=lambda body, rig, parts, k: state['p'].pieces(3300),
                held=held, rigged=rigged, actions=lambda rig: musket_drill.actions(state['poser'], DROP, GUNS[people].like(longarms.aims('musketman.' + people)), fork))

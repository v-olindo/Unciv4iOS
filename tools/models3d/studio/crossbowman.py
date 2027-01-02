"""
Crossbowman: soldiers of the towns and of hired companies, with a heavy crossbow that is spanned with a hook at the belt. References: docs/ios-port/units/refs/Crossbowman.md.
Europe: Burgundy, Flanders and Swabia, about 1440 to 1470.
"""
import math
import bpy  # before bmesh, which it brings along
from mathutils import Matrix, Vector
import craft
import crossbow_drill
import drills
import longarms
import materials as M
import stuffs as S
from armoury import Soldier
from pikeman import EAST, EUROPE, NEAR, who
from wardrobe import held

DROP = 0.95


def bolts(p, hide, fur=None, side='R', count=9):
    """A quiver for bolts, wider below, points up under a flap; some covered with the skin of a badger or boar"""
    s = 1 if side == 'L' else -1
    from armoury import grid, many
    m = Matrix.Translation(p.waist + Vector((s * 0.215, 0.045, -0.085))) @ Matrix.Rotation(math.radians(s * 8), 4, 'Y') @ Matrix.Rotation(math.radians(16), 4, 'X')
    def place(u, v, more=0.0):
        a = 2 * math.pi * u
        w = 0.046 + 0.030 * v
        return m @ Vector(((0.030 + more) * math.cos(a), (w + more) * math.sin(a), 0.16 - 0.42 * v))
    case = grid(place, 24, 16, 'bolt quiver', hide, True)
    craft.modify(case, 'SOLIDIFY', thickness=0.004, offset=1)
    craft.settle(case)
    things = [case]
    for v in (0.05, 0.45, 0.93): things.append(craft.rope([place(i / 24, v, 0.005) for i in range(24)], 0.0045, 'band', S.leather('quiver band', (0.05, 0.028, 0.018)), closed=True, sides=1))
    strands = low = None
    if fur: strands, low = p.grow('quiver', case, 900, 26, 0.045, 'quiver fur', fur, flow=(0, 0.2, -1), lift=0.35, seed=5, steps=4, clump=0.5)
    shafts = []
    for i in range(count):
        a = i * 2.4
        r = math.sqrt((i + 0.5) / count)
        spot = m @ Vector((0.020 * r * math.cos(a), 0.034 * r * math.sin(a), 0.155))
        up = (m.to_3x3() @ Vector((0, 0, 1))).normalized()
        shafts.append(craft.rope([spot, spot + up * (0.060 + 0.012 * (i % 3))], 0.0055, 'bolt', M.wood('bolt', (0.46, 0.33, 0.18), 0.6), sides=1))
        shafts.append(craft.rope([spot + up * (0.058 + 0.012 * (i % 3)), spot + up * (0.100 + 0.012 * (i % 3))], [0.0085, 0.002], 'bolt point', S.plate('bolt head', (0.34, 0.33, 0.32), rough=0.4), sides=1))
    p.put('quiver', *things, *shafts)
    p.piece(lambda: grid(lambda u, v: place(u, v, 0.005), 8, 3, 'low quiver', None, True), things, 'leather', 'hips', reach=0.010)
    if fur: p.fur([], strands, low, fur, 330, p.waist + Vector((s * 0.215, 0.05, 0.0)), 'hips', far=False)
    p.simple(shafts, 110, 'wood', 'hips', reach=0.006, far=False)


def belt_hook(p, iron, hide):
    """Two claws on a thick strap, in front on the belt"""
    lie = p.over()
    z = p.waist.z - 0.02
    front = lie.ray_cast(Vector((0.03, -1, z)), Vector((0, 1, 0)))[0]
    top = front + Vector((0, -0.006, 0))
    strap = craft.strap([top + Vector((0, -0.002 * i, -0.030 * i)) for i in range(5)], [Vector((0, -1, 0.05))] * 5, 0.030, 0.005, 'hook strap', hide)
    low = top + Vector((0, -0.010, -0.125))
    claws = [craft.rope([low + Vector((s * 0.008, 0, 0)), low + Vector((s * 0.014, -0.006, -0.045)), low + Vector((s * 0.014, -0.030, -0.062)), low + Vector((s * 0.014, -0.042, -0.040))], 0.0048, 'claw', iron, sides=2) for s in (-1, 1)]
    p.put('belt', strap, *claws)
    p.simple([strap, *claws], 90, 'iron', 'hips', reach=0.006, far=False)


def europe(k):
    """A townsman in a jack with full shoulders, kettle hat and hood, his pavise on his back; a hired man in a brigandine with a sallet; a young one in livery, his hood thrown back"""
    import kit_europe as E
    men = (who('stout', 41, 0.45, skin='middleage_caucasian_male', tint=(0.87, 0.71, 0.59), hair=(0.20, 0.16, 0.12), iris=(0.10, 0.12, 0.13)),
           who('soldier', 19, 0.50, skin='middleage_caucasian_male', tint=(0.84, 0.68, 0.56), hair=(0.05, 0.038, 0.030), iris=(0.10, 0.06, 0.03)),
           who('lean', 33, 0.20, skin='young_caucasian_male', tint=(0.90, 0.75, 0.64), hair=(0.24, 0.10, 0.04), iris=(0.09, 0.14, 0.10)))
    p = Soldier(men[k], k)
    steel, mail, iron = S.plate('steel'), S.mail('mail'), S.plate('iron', (0.30, 0.295, 0.29), rough=0.45, rust=0.3)
    brass, hide = M.metal('brass', (0.62, 0.45, 0.20)), S.leather('belt', (0.085, 0.045, 0.025))
    shoe = S.leather('shoe', ((0.05, 0.032, 0.024), (0.075, 0.042, 0.026), (0.10, 0.055, 0.03))[k])
    cap = p.skull()[0].z + 0.004
    p.brows()
    if k == 0:
        p.beard(0.022, triangles=420)
        p.hose((S.cloth('black hose', (0.050, 0.046, 0.050)),) * 2)
        E.jack(p, S.cloth('cream jack', (0.56, 0.49, 0.37)), skirt=0.26, wide=0.046, puffed=0.030)
        p.girdle(hide, buckle=brass, strap=0.10)
        E.hood(p, S.cloth('nation hood'), up=True, team=0.5)
        E.kettle_hat(p, steel, brim=0.070)
        p.footwear(S.leather('tall boots', (0.20, 0.085, 0.035)), high=0.30, slouch=0.006, flare=0.012)
        E.pavise(p, S.cloth('painted hide', rough=0.5), cross=[[(0.14 + 0.72 * i / 8, 0.14 + 0.72 * i / 8) for i in range(9)], [(0.86 - 0.72 * i / 8, 0.14 + 0.72 * i / 8) for i in range(9)]])
    elif k == 1:
        p.hair(long=0.06, under=cap, count=1500, triangles=420, few=40)
        p.beard(0.012, triangles=300, count=1500)
        p.hose((S.cloth('nation hose'),) * 2, teams=(0.0, 0.0))
        E.doublet(p, S.cloth('green wool', (0.055, 0.085, 0.050)), body=False)
        E.brigandine(p, S.cloth('velvet'), M.metal('gilt studs', (0.72, 0.55, 0.26)), team=0.5)
        p.girdle(hide, buckle=brass, strap=0.08)
        E.sallet(p, steel, visor=True)
        p.footwear(shoe, high=0.045, laces=hide)
    else:
        p.hose((S.cloth('nation hose r'), S.cloth('nation hose l')), teams=(0.5, 0.0))
        E.doublet(p, S.cloth('madder', (0.30, 0.055, 0.035)), body=False)
        E.livery(p, S.cloth('livery'), team=0.0, long=0.20)
        p.girdle(hide, buckle=brass, strap=0.10)
        E.hood(p, S.cloth('dark hood', (0.060, 0.065, 0.10)), up=False)
        p.hair(long=0.065, lift=0.26, count=2600, few=70)
        p.footwear(shoe, high=0.14, slouch=0.004, turned=(0.035, S.leather('lining', (0.28, 0.17, 0.09))))
    belt_hook(p, iron, hide)
    bolts(p, S.leather('quiver', ((0.14, 0.07, 0.035), (0.10, 0.05, 0.028), (0.18, 0.10, 0.05))[k]), fur=M.strands('badger', (0.16, 0.13, 0.11), 1.6) if k == 1 else None)
    if k != 2: E.sword(p, steel, brass, long=0.50)
    longarms.crossbow(p, 'europe', wood=((0.20, 0.10, 0.045), (0.26, 0.15, 0.07), (0.15, 0.075, 0.035))[k])
    return p


def east_asia(k):
    """Foot of the Song emperor's army with the great crossbow, 1050 to 1250: one in the whole suit of laced plates with a brimmed iron hat; one in breast and skirts, white coat, plumed helmet; one in a coat with its front tucked up and a gauze cap"""
    import kit_east as K
    men = (who('stout', 311, 0.40, EAST, skin='middleage_asian_male', tint=(0.82, 0.64, 0.48), hair=(0.022, 0.018, 0.016), iris=(0.045, 0.028, 0.016)),
           who('lean', 323, 0.35, EAST, skin='young_asian_male', tint=(0.86, 0.69, 0.53), hair=(0.020, 0.017, 0.016), iris=(0.040, 0.026, 0.016)),
           who('soldier', 337, 0.35, EAST, skin='young_asian_male', tint=(0.80, 0.62, 0.46), hair=(0.026, 0.020, 0.017), iris=(0.050, 0.030, 0.018)))
    p = Soldier(men[k], k)
    iron, lace = S.plate('lamellae', (0.30, 0.295, 0.29), rough=0.38, rust=0.22), S.cloth('lacing', (0.34, 0.055, 0.035))
    edge, hemp = S.cloth('red border', (0.34, 0.055, 0.035)), S.cloth('hemp', (0.52, 0.45, 0.33))
    black, hide = S.cloth('black cloth', (0.035, 0.033, 0.035), rough=0.8), S.leather('belt', (0.075, 0.045, 0.030))
    brass, steel = M.metal('bronze', (0.50, 0.36, 0.17)), S.plate('steel')
    cap = p.skull()[0].z + 0.004
    p.brows()
    p.hair(long=0.030, lift=0.10, under=cap, count=1700, triangles=330, few=40)
    if k != 1: p.beard((0.030, 0.012)[k > 0], triangles=(300, 200)[k > 0], count=(900, 600)[k > 0])
    if k == 0: K.cloth_boots(p, high=0.25)
    elif k == 1: K.straw_shoes(p)
    else: K.straw_shoes(p)
    p.trousers(hemp if k else S.cloth('grey trousers', (0.25, 0.235, 0.21)), ease=(0.012, 0.042), widen=(0.62, 0.48), bottom=0.24, gathered=True, slack=0.12, made_of='linen', triangles=900)
    if k: K.leg_cloths(p, S.cloth('wrappings', ((0.36, 0.30, 0.22), (0.11, 0.105, 0.095))[k > 1]), cord=hide if k == 2 else None)
    coat = S.cloth('war coat')
    K.robe(p, coat, long=(0.56, 0.50, 0.40)[k], team=(0.5, 0.0, 0.5)[k], cross=k == 2, collar=(None, edge, S.cloth('collar band'))[k] if k else None, collar_team=0.0 if k == 2 else 1.0, sleeve=(1.93, 1.90, 1.45)[k], hem=S.cloth('hem band') if k == 1 else None, hem_team=0.5, top=True, folds=8)
    if k < 2: K.lamellar(p, iron, lace, edge, skirts=(0.50, 0.40)[k], shoulders=k == 0)
    K.sash(p, S.cloth('belly cloth') if k != 1 else S.cloth('belt cloth', (0.30, 0.20, 0.12)), team=(0.0, 1.0, 0.0)[k], wide=0.075 if k < 2 else 0.055, ends=0.36, off=0.018 if k < 2 else 0.012, side=-34)
    p.girdle(hide, wide=0.028, down=0.0, off=0.028 if k < 2 else 0.022, buckle=brass)
    if k < 2: p.scarf(S.cloth('neck cloth'), team=0.5 if k == 1 else 0.0, thick=0.019, triangles=300, end=0.06)
    if k == 0:
        K.brim_hat(p, iron)
        K.neck_plates(p, iron, lace, edge)
    elif k == 1:
        K.spired_helmet(p, iron, brass, plume=M.strands('tassel', (0.80, 0.80, 0.80), 1.2), plume_team=0.5)
        K.neck_plates(p, iron, lace, edge, rows=3, top=0.045)
    else: K.head_cloth(p, black)
    belt_hook(p, S.plate('iron', (0.30, 0.295, 0.29), rough=0.45, rust=0.3), hide)
    bolts(p, S.leather('black lacquer', (0.030, 0.024, 0.022), rough=0.3))
    longarms.crossbow(p, 'east', wood=((0.050, 0.030, 0.022), (0.075, 0.032, 0.022), (0.055, 0.040, 0.030))[k])
    return p


def near_east(k):
    """Foot of Saladin's heirs and the first Mamluks, 1180 to 1300: a veteran in turban and quilted coat, mail within; one in a coat of laced leather and helmet; a young one in cap and blue coat with bands on his arms"""
    import kit_east as E
    import kit_near as K
    men = (who('soldier', 347, 0.40, NEAR, skin='middleage_caucasian_male', tint=(0.66, 0.47, 0.34), hair=(0.030, 0.022, 0.018), iris=(0.055, 0.032, 0.018)),
           who('stout', 359, 0.40, NEAR, skin='middleage_caucasian_male', tint=(0.62, 0.43, 0.31), hair=(0.075, 0.068, 0.062), iris=(0.06, 0.035, 0.02)),
           who('lean', 373, 0.35, NEAR, skin='young_african_male', tint=(0.80, 0.66, 0.56), hair=(0.020, 0.016, 0.014), iris=(0.040, 0.025, 0.016)))
    p = Soldier(men[k], k)
    white, mail = S.cloth('white linen', (0.62, 0.58, 0.50)), S.mail('mail', (0.34, 0.33, 0.32))
    brown, red = S.leather('red brown leather', (0.17, 0.075, 0.040)), S.cloth('cap red', (0.36, 0.060, 0.040))
    brass, iron, hide = M.metal('brass', (0.62, 0.45, 0.20)), S.plate('iron', (0.30, 0.295, 0.29), rough=0.45, rust=0.3), S.leather('hook belt', (0.13, 0.070, 0.035))
    cap = p.skull()[0].z + 0.004
    p.brows()
    p.hair(long=0.022, lift=0.12, under=cap - 0.012, count=1500, triangles=300, few=36)
    if k != 2: p.beard((0.040, 0.055)[k], triangles=520)
    if k == 1: K.soft_boots(p, brown, high=0.28)
    else: K.slippers(p, brown if k == 0 else S.leather('black shoes', (0.035, 0.028, 0.025)))
    K.sirwal(p, white, full=0.046, end=0.24)
    if k != 1: K.bindings(p, S.cloth('leg bindings', ((0.44, 0.36, 0.23), (0.35, 0.245, 0.225))[k > 0]))
    coat = S.cloth('coat')
    if k == 0:
        E.robe(p, S.cloth('blue coat', (0.10, 0.17, 0.26)), long=0.53, team=1.0, cross=False, top=False, sleeve=1.93, folds=10, ease=0.016, flare=0.24)
        K.quilted_coat(p, S.brocade('brocade', (0.46, 0.46, 0.46), (0.98, 0.94, 0.80), size=0.075), on_body=S.brocade('brocade body', (0.46, 0.46, 0.46), (0.98, 0.94, 0.80), size=0.075, scale=S.BODY), long=0.42, edge=S.cloth('border', (0.50, 0.34, 0.12)), mail=mail, frogs=S.cloth('frogs', (0.62, 0.45, 0.16)))
    elif k == 1:
        E.robe(p, coat, long=0.56, team=0.5, cross=True, collar=white, sleeve=1.93, folds=10)
        K.tiraz(p, S.cloth('tiraz black', (0.045, 0.030, 0.022)), letters=S.cloth('gold thread', (0.56, 0.38, 0.14)), at_=0.95)
        lacquer = S.leather('lacquered plates', (0.20, 0.085, 0.040), rough=0.35)
        E.lamellar(p, lacquer, S.cloth('lacing', (0.50, 0.40, 0.22)), brown, skirts=0.34, shoulders=True, rows=6)
    else:
        E.robe(p, coat, long=0.52, team=0.5, cross=True, collar=S.cloth('facing'), collar_team=0.0, sleeve=1.93, folds=10, hem=S.cloth('hem'), hem_team=0.0)
        K.tiraz(p, S.cloth('tiraz black', (0.045, 0.030, 0.022)), letters=S.cloth('gold thread', (0.56, 0.38, 0.14)))
    E.sash(p, white if k != 2 else S.cloth('sash', (0.42, 0.33, 0.20)), wide=0.060, ends=0.30 if k else 0.0, off=0.016 if k < 2 else 0.012, side=-20)
    p.girdle(hide, wide=0.040, down=0.0, off=0.026 if k < 2 else 0.023, buckle=brass)
    if k == 0:
        K.cap(p, red, high=0.045, point=0.55)
        K.turban(p, white, tail_team=0.5)
    elif k == 1:
        K.mail_helmet(p, iron, mail, tall=0.030, nose=False)
        K.turban(p, S.cloth('helmet cloth'), team=0.0, turns=4, fat=0.026, high=0.045, tail=0.20, low=0.004)
    else: K.cap(p, S.cloth('red cap', (0.38, 0.055, 0.035)), high=0.075, point=0.85, pad=0.017)
    if k == 0: K.standing_shield(p, S.cloth('painted hide', rough=0.5), squares=(4, 9), out=0.085)
    belt_hook(p, iron, hide)
    bolts(p, S.leather('quiver', ((0.22, 0.10, 0.045), (0.14, 0.07, 0.035), (0.26, 0.15, 0.07))[k]))
    longarms.crossbow(p, 'near', wood=((0.28, 0.16, 0.075), (0.20, 0.105, 0.05), (0.32, 0.19, 0.09))[k])
    return p


PEOPLES = {'Europe': (europe, 'Crossbowman', ['Crossbowman-NorthEurope', 'Crossbowman-Mediterranean', 'Crossbowman-EastEurope', 'Crossbowman-America']),
           'EastAsia': (east_asia, 'Crossbowman-EastAsia', []), 'NearEast': (near_east, 'Crossbowman-NearEast', [])}


def version(people):
    dress, model, also = PEOPLES[people]
    state = {}
    def build(k=0):
        p = state['p'] = dress(k)
        return p.body, p.rig, p.parts
    def rigged(poser, done): state['poser'] = poser
    return dict(MODEL=model, ALSO=also, COUNT=3, SLOTS=[(0.0, 0, 0.46), (-0.60, 0, -0.3), (0.60, 0, -0.26)], BONES=drills.bones(DROP, longarms.CROSSBOW_BONES), LARGER={}, build=build, pieces=lambda body, rig, parts, k: state['p'].pieces(3300),
                held=held, rigged=rigged, actions=lambda rig: crossbow_drill.actions(state['poser'], DROP, **longarms.aims('crossbowman.' + people)))

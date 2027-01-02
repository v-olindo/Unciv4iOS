"""
Rifleman: infantry of the line with a rifle and bayonet. References: docs/ios-port/units/refs/Rifleman.md.
America: Union infantry of 1863. England: a line regiment abroad, 1879. Near East: Ottoman infantry (nizam) of 1877.
"""
import bpy  # before bmesh, which it brings along
from mathutils import Vector
import craft
import drills
import kit_line as L
import kit_shot as K
import longarms
import materials as M
import rifle_drill
import stuffs as S
from armoury import Soldier
from pikeman import who
from wardrobe import held

DROP = 0.95


def america(k):
    """A corporal in frock coat and forage cap with all his leather; a man of the western regiments in hat and blanket roll; one in sack coat with knapsack and leggings"""
    men = (who('soldier', 211, 0.35, skin='middleage_caucasian_male', tint=(0.90, 0.75, 0.64), hair=(0.16, 0.09, 0.045), iris=(0.10, 0.13, 0.15)),
           who('lean', 223, 0.40, skin='middleage_caucasian_male', tint=(0.84, 0.66, 0.54), hair=(0.30, 0.17, 0.075), iris=(0.13, 0.10, 0.05)),
           who('soldier', 237, 0.35, skin='young_caucasian_male2', tint=(0.92, 0.78, 0.69), hair=(0.055, 0.040, 0.030), iris=(0.08, 0.055, 0.03)))
    p = Soldier(men[k], k)
    brass, black = M.metal('brass', (0.70, 0.52, 0.23)), S.leather('black leather', (0.030, 0.026, 0.026), rough=0.38)
    sky, white, shoe = S.cloth('sky blue kersey', (0.215, 0.295, 0.42)), S.cloth('canvas', (0.56, 0.51, 0.42)), S.leather('brogans', (0.050, 0.036, 0.030))
    cap = p.skull()[0].z + 0.002
    p.brows()
    p.hair(long=(0.050, 0.075, 0.045)[k], under=cap, count=1900, triangles=420, few=46)
    if k == 1: p.beard(0.075, triangles=620)
    elif k == 0: p.beard(0.022, triangles=300, count=1200)
    p.footwear(shoe, high=0.03, shaft=0.006, toe=0.016, laces=S.leather('laces', (0.02, 0.018, 0.016)), heel=0.012)
    L.trousers(p, sky, **(dict(bottom=0.235, gathered=True) if k == 2 else {}), stripe=S.cloth('corporal stripe', (0.10, 0.14, 0.24)) if k == 0 else None)
    if k == 2: L.gaiters(p, white, high=0.27)
    dark = S.cloth('coat cloth')
    if k == 0: L.coat(p, dark, team=0.5, skirt=0.38, buttons=9, button=brass, facing=None, piping=S.cloth('cord', (0.215, 0.295, 0.42)), collar=0.040)
    else: L.coat(p, dark, team=0.5, skirt=0.23, buttons=4, button=brass, fold=True, loose=0.035, straps=False)
    p.girdle(black, wide=0.046, down=-0.002, off=0.013)
    L.plate_buckle(p, brass)
    L.bayonet_sheath(p, black, brass, angle=104)
    L.pouch(p, black, -42, p.waist.z - 0.035, size=(0.085, 0.085, 0.034), mark=None, name='cap pouch', triangles=28)
    p.taut(black, 'L', wide=0.052, low=-0.02, name='box sling', hip=0.17)
    L.pouch(p, black, -104, p.waist.z - 0.115, size=(0.175, 0.135, 0.048), mark=brass, flap=0.95, name='cartridge box', triangles=40)
    if k == 0:
        at = L.chest(p)
        q, out = at(8, p.waist.z + 0.245, 0.004)
        eagle = craft.lathe([(0.0, 0.008), (0.018, 0.0065), (0.028, 0.003), (0.031, 0.0), (0.0, -0.001)], 'eagle plate', brass, 24)
        eagle.data.transform(facing_out_z(out, q))
        p.put('belt', eagle)
        p.simple([eagle], 22, 'brass', 'torso', reach=0.006)
    L.haversack(p, S.leather('painted canvas', (0.055, 0.050, 0.048), rough=0.55) if k != 1 else white, button=brass)
    L.canteen(p, (sky, S.cloth('grey cover', (0.30, 0.27, 0.23)), S.cloth('brown cover', (0.22, 0.145, 0.085)))[k], angle=118, z=p.waist.z - 0.06, strap_side='R')
    if k == 1: L.blanket_roll(p, S.cloth('grey blanket', (0.36, 0.34, 0.31)), shoulder='L')
    if k == 2: L.knapsack(p, S.leather('pack', (0.045, 0.040, 0.038), rough=0.5), roll=S.cloth('grey blanket', (0.33, 0.31, 0.285)))
    if k == 1: K.hat(p, S.felt('hat felt', (0.055, 0.048, 0.044)), crown=0.088, brim=0.085, flat=0.62, dent=0.030, pinch=0.022, cock=(-80, 0.050), ribbon=S.cloth('hat cord', (0.215, 0.295, 0.42)), droop=0.018)
    else: L.cap(p, S.cloth('cap cloth'), 'forage' if k == 2 else 'kepi', team=0.5, badge=horn(brass))
    longarms.rifle(p, 'springfield', sling=S.leather('rifle sling', (0.20, 0.105, 0.05)) if k != 1 else None)
    return p


def facing_out_z(out, at):
    from mathutils import Matrix
    return Matrix.Translation(at) @ out.to_track_quat('Z', 'Y').to_matrix().to_4x4()


def horn(brass):
    """The bugle horn of the infantry, on top of the cap"""
    import math
    def made(place):
        return [craft.rope([place(0.5 + 0.030 * math.cos(t), 0.70 + 0.045 * math.sin(t), 0.003) for t in [2 * math.pi * i / 14 for i in range(14)]], 0.0026, 'horn', brass, closed=True, sides=1)]
    return made


def england(k):
    """A sergeant with the sun helmet and every strap pipeclayed; a private with rolled greatcoat; a bearded old soldier in the Glengarry"""
    men = (who('stout', 241, 0.35, skin='middleage_caucasian_male', tint=(0.90, 0.68, 0.56), hair=(0.20, 0.095, 0.040), iris=(0.11, 0.14, 0.17)),
           who('lean', 257, 0.35, skin='young_caucasian_male2', tint=(0.94, 0.76, 0.66), hair=(0.34, 0.20, 0.095), iris=(0.10, 0.13, 0.16)),
           who('soldier', 269, 0.35, skin='middleage_caucasian_male', tint=(0.86, 0.66, 0.54), hair=(0.085, 0.055, 0.035), iris=(0.09, 0.07, 0.04)))
    p = Soldier(men[k], k)
    brass, clay = M.metal('brass', (0.70, 0.52, 0.23)), S.leather('pipeclayed buff', (0.66, 0.63, 0.56), rough=0.75, worn=0.12)
    black, boot = S.leather('black leather', (0.030, 0.026, 0.026), rough=0.38), S.leather('ammunition boots', (0.035, 0.028, 0.025))
    dark, red = S.cloth('dark trousers', (0.040, 0.046, 0.075)), S.cloth('welt', (0.40, 0.035, 0.030))
    cap = p.skull()[0].z + 0.002
    p.brows()
    p.hair(long=0.032, under=cap, count=1700, triangles=360, few=40)
    if k == 2: p.beard(0.055, triangles=560)
    elif k == 0: p.beard(0.018, triangles=280, count=1100)
    p.footwear(boot, high=0.05, shaft=0.006, toe=0.016, laces=S.leather('laces', (0.02, 0.018, 0.016)))
    L.trousers(p, dark, stripe=red, stripe_wide=0.008, bottom=0.260 if k != 1 else 0.165, gathered=True)
    L.gaiters(p, black, high=0.30 if k != 1 else 0.20, made_of='leather', button=brass if k == 0 else None)
    L.coat(p, S.cloth('tunic cloth'), team=0.5, skirt=0.20, buttons=8, button=brass, facing=S.cloth('facings'), facing_team=0.0, collar=0.038, piping=S.cloth('white cord', (0.66, 0.63, 0.57)))
    if k == 0: chevrons(p, S.cloth('gold lace', (0.62, 0.45, 0.16)))
    p.girdle(clay, wide=0.048, down=-0.002, off=0.013)
    L.plate_buckle(p, brass, oval=False)
    for a in (-44, 44): L.pouch(p, clay if k != 1 else black, a, p.waist.z - 0.050, size=(0.120, 0.090, 0.044), mark=brass if k != 1 else None, name='ammunition pouch', triangles=32)
    L.braces(p, clay)
    L.bayonet_sheath(p, black, brass, angle=112, long=0.50)
    L.pouch(p, black, 180, p.waist.z - 0.075, size=(0.230, 0.110, 0.070), flap=0.8, name='valise', triangles=36, off=0.022)
    if k != 2: L.coat_roll(p, S.cloth('greatcoat', (0.155, 0.150, 0.155)), ties=clay)
    L.haversack(p, S.cloth('haversack', (0.55, 0.49, 0.38)), angle=82, size=(0.24, 0.22))
    L.canteen(p, M.wood('water bottle', (0.24, 0.16, 0.09), 0.6), angle=-98, z=p.waist.z - 0.09, radius=0.075, strap_side='L', strap=clay)
    if k != 2: L.helmet_tropical(p, S.cloth('helmet cotton', (0.62, 0.575, 0.48), threads=900))
    else: L.glengarry(p, S.cloth('glengarry cloth', (0.040, 0.046, 0.075)), border=S.cloth('border'), border_team=0.0, badge=brass)
    longarms.rifle(p, 'martini', sling=clay)
    return p


def near_east(k):
    """A corporal in the dark tunic; a recruit of the redif with turban cloth around the fez; a veteran in blue zouave jacket and sash"""
    men = (who('soldier', 281, 0.35, skin='middleage_caucasian_male', tint=(0.74, 0.54, 0.41), hair=(0.030, 0.022, 0.018), iris=(0.06, 0.035, 0.02)),
           who('lean', 293, 0.35, skin='young_caucasian_male2', tint=(0.76, 0.57, 0.44), hair=(0.040, 0.028, 0.020), iris=(0.07, 0.04, 0.02)),
           who('stout', 307, 0.35, skin='middleage_caucasian_male', tint=(0.66, 0.47, 0.35), hair=(0.11, 0.095, 0.085), iris=(0.06, 0.035, 0.02)))
    p = Soldier(men[k], k)
    brass, brown, black = M.metal('brass', (0.70, 0.52, 0.23)), S.leather('brown leather', (0.20, 0.105, 0.05)), S.leather('black leather', (0.030, 0.026, 0.026), rough=0.38)
    white, shoe = S.cloth('white linen', (0.66, 0.63, 0.56)), S.leather('shoes', (0.060, 0.038, 0.026))
    red = S.cloth('fez felt', (0.36, 0.030, 0.030), rough=0.95, threads=1200)
    cap = p.skull()[0].z + 0.004
    p.brows()
    p.hair(long=0.022, under=cap, count=1500, triangles=300, few=36)
    p.beard((0.020, 0.014, 0.050)[k], triangles=(280, 220, 520)[k], count=(1100, 900, 2000)[k])
    cloth = S.cloth('uniform cloth')
    K.breeches(p, cloth if k != 1 else S.cloth('grey breeches', (0.30, 0.275, 0.24)), full=0.046, team=0.5 if k != 1 else 1.0, below=0.140)
    p.footwear(shoe, high=0.02, shaft=0.005, toe=0.014)
    L.gaiters(p, white if k != 2 else brown, high=0.31, made_of='linen' if k != 2 else 'leather', off=0.014)
    cord = S.cloth('red cord', (0.42, 0.035, 0.030))
    if k != 2: L.coat(p, cloth, team=0.5, skirt=0.19, buttons=8, button=brass, facing=cord if k == 0 else None, facing_team=1.0, piping=cord if k == 0 else None, straps=k == 0, loose=0.0 if k == 0 else 0.02, flare=0.34)
    else: L.jacket(p, cloth, braid=S.cloth('braid'), team=0.5, waistcoat=S.cloth('waistcoat'), under_team=0.5, braid_team=0.0)
    if k == 2: K.scarf(p, S.cloth('sash', (0.36, 0.030, 0.030)), team=1.0, wide=0.15)
    p.girdle(brown if k else black, wide=0.046, down=-0.002, off=0.013 if k != 2 else 0.018, buckle=brass)
    for a in (-42, 42): L.pouch(p, brown if k else black, a, p.waist.z - 0.046, size=(0.130, 0.085, 0.042), mark=brass if k == 0 else None, name='cartridge pouch', triangles=32)
    L.bayonet_sheath(p, black, brass, angle=108, long=0.50)
    L.haversack(p, S.cloth('bread bag', (0.50, 0.43, 0.32)), angle=86, size=(0.25, 0.23))
    L.canteen(p, M.wood('flask', (0.26, 0.15, 0.075), 0.6), angle=-96, z=p.waist.z - 0.08, radius=0.070, strap_side='L', strap=brown)
    if k != 1: L.knapsack(p, M.strands('cowhide', (0.17, 0.10, 0.06), 1.2), roll=S.cloth('grey coat', (0.27, 0.255, 0.24)), straps=brown if k else black)
    else: L.blanket_roll(p, S.cloth('brown blanket', (0.26, 0.19, 0.13)), shoulder='L')
    L.fez(p, red, tassel=M.strands('tassel', (0.030, 0.032, 0.055), 1.3), tassel_team=1.0)
    if k == 1: L.turban_cloth(p, white)
    longarms.rifle(p, 'martini', sling=brown)
    return p


def chevrons(p, look):
    """Three stripes on the right sleeve, point downwards"""
    from armoury import Around
    from kit_europe import bell
    import math
    lie = p.limb('upperarm01', 'lowerarm01', 'R', front=(-1, 0, 0), bridge=6, smooth=3)
    things = []
    for i in range(3):
        path = [(lie.at(a, 0.50 + 0.055 * i - 0.10 * abs(a) / 50, 0.002), lie.out(a, 0.5)) for a in range(-50, 51, 10)]
        things.append(craft.strap([q for q, _ in path], [n for _, n in path], 0.011, 0.003, 'chevron', look))
    p.put('cloth', *things)
    p.parts_of_last(*things)


GUNS = {'America': ('springfield', None), 'England': ('martini', 'lever'), 'NearEast': ('martini', 'lever')}
PEOPLES = {'America': (america, 'Rifleman-America', []), 'England': (england, 'Rifleman-England', []), 'NearEast': (near_east, 'Rifleman-NearEast', [])}


def version(people):
    dress, model, also = PEOPLES[people]
    style, breech = GUNS[people]
    muzzle = longarms.RIFLES[style][0]
    gun = longarms.Gun(muzzle * 1.05, hand=0.32, butt=-0.350 * 1.05)
    state = {}
    def build(k=0):
        p = state['p'] = dress(k)
        return p.body, p.rig, p.parts
    def rigged(poser, done): state['poser'] = poser
    bones = {'flash': ((0, 0, muzzle), (0, 0, muzzle + 0.2))}
    if not breech: bones['rod'] = ((0, 0.022, 0.30), (0, 0.022, 0.60))
    return dict(MODEL=model, ALSO=also, COUNT=3, SLOTS=[(0.0, 0, 0.38), (-0.56, 0, -0.26), (0.56, 0, -0.2)], BONES=drills.bones(DROP, bones), LARGER={}, build=build, pieces=lambda body, rig, parts, k: state['p'].pieces(3300),
                held=held, rigged=rigged, actions=lambda rig: rifle_drill.actions(state['poser'], DROP, gun.like(longarms.aims('rifleman.' + people)), breech))

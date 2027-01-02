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
from pikeman import EUROPE, who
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
        E.brigandine(p, S.cloth('velvet', (0.50, 0.50, 0.50)), M.plain('white studs', (0.98, 0.98, 0.98), 0.4), team=0.5)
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


PEOPLES = {'Europe': (europe, 'Crossbowman', ['Crossbowman-NorthEurope', 'Crossbowman-Mediterranean', 'Crossbowman-EastEurope', 'Crossbowman-America'])}


def version(people):
    dress, model, also = PEOPLES[people]
    state = {}
    def build(k=0):
        p = state['p'] = dress(k)
        return p.body, p.rig, p.parts
    def rigged(poser, done): state['poser'] = poser
    return dict(MODEL=model, ALSO=also, COUNT=3, SLOTS=[(0.0, 0, 0.30), (-0.44, 0, -0.14), (0.44, 0, -0.12)], BONES=drills.bones(DROP, longarms.CROSSBOW_BONES), LARGER={}, build=build, pieces=lambda body, rig, parts, k: state['p'].pieces(3300),
                held=held, rigged=rigged, actions=lambda rig: crossbow_drill.actions(state['poser'], DROP))

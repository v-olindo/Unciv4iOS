"""
Pikeman: foot soldiers of the late Middle Ages with a pike of four and a half metres. References and sources: docs/ios-port/units/refs/Pikeman.md.
Europe: the towns of Switzerland, the Upper Rhine and Burgundy, about 1475.
"""
import math
import bpy  # before bmesh, which it brings along
from mathutils import Vector
import craft
import drills
import human
import materials as M
import pike_drill
import stuffs as S
from armoury import Soldier, grid, many
from wardrobe import held

LONG, DROP = 4.55, 0.95


def pike(p, long=LONG, head='leaf', wood=(0.40, 0.27, 0.14), steel=None, grip=None):
    """Of ash, thickest where the hands are; a small head on two long straps of iron that guard the wood"""
    B = pike_drill.BUTT
    ash, iron = M.wood('ash', wood, 0.55, stretch=(16, 16, 0.9)), steel or S.plate('pike steel')
    def thick(z):
        t = (z + B) / long
        return 0.0175 + 0.0015 * math.sin(math.pi * min(1, t * 2.2)) - 0.0062 * t ** 1.3
    cuts = [-B + long * i / 4 for i in range(5)]
    shafts, rest = [], drills.resting(DROP)
    top = long - B
    for a, e in zip(cuts, cuts[1:]):
        shaft = craft.lathe([(thick(a + (e - a) * i / 8), a + (e - a) * i / 8) for i in range(9)], 'shaft', ash, 12)
        shafts.append(shaft)
    def blade(z, wide, long_, flat=0.006):
        """A leaf with a ridge down its middle"""
        import bmesh
        b = bmesh.new()
        rows = 14
        rings = []
        for i in range(rows + 1):
            t = i / rows
            w = wide * (math.sin(math.pi * min(1.0, 0.16 + 0.84 * t) ** 0.72) ** 0.8 if t < 1 else 0) + 0.0012
            f = flat * (1 - t * 0.7)
            rings.append([b.verts.new(q) for q in ((w, 0, z + long_ * t), (0, f, z + long_ * t), (-w, 0, z + long_ * t), (0, -f, z + long_ * t))])
        for one, two in zip(rings, rings[1:]):
            for i in range(4): b.faces.new((one[i], one[(i + 1) % 4], two[(i + 1) % 4], two[i]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        return craft.from_bmesh(b, 'blade', iron)
    metal = [blade(top + 0.02, 0.020, 0.20), craft.lathe([(0.0, top + 0.03), (0.010, top + 0.025), (0.0135, top - 0.02), (thick(top - 0.09) + 0.003, top - 0.09), (thick(top - 0.09), top - 0.095)], 'socket', iron, 12)]
    for s in (-1, 1): metal.append(craft.rope([(0, s * (thick(top - z) + 0.0015), top - z) for z in (0.08, 0.25, 0.42)], [0.0045, 0.0042, 0.003], 'strap', iron, sides=1))
    metal.append(craft.lathe([(0.0, -B - 0.03), (0.006, -B - 0.02), (thick(-B) + 0.002, -B + 0.01), (thick(-B) + 0.002, -B + 0.07), (thick(-B), -B + 0.072)], 'shoe', iron, 12))
    for t in (*shafts, *metal): t.data.transform(rest)
    p.put('pike', *shafts, *metal)
    def tube(a, e, steps, sides):
        out = grid(lambda u, v: rest @ Vector((thick(e + (a - e) * v) * math.sin(2 * math.pi * u) * 1.08, -thick(e + (a - e) * v) * math.cos(2 * math.pi * u) * 1.08, e + (a - e) * v)), sides, steps, 'low shaft', None, True)
        return out
    # Seen from afar it is a line that must not break up: thicker than life
    far = craft.rope([rest @ Vector((0, 0, -B + long * i / 4)) for i in range(5)], [0.032, 0.032, 0.031, 0.029, 0.026], 'far pike', None, sides=0)
    tip = craft.lathe([(0.0, top + 0.26), (0.048, top + 0.10), (0.024, top - 0.06)], 'far head', None, 4)
    tip.data.transform(rest)
    for t in (far, tip):
        t.hide_render = True
        t.data.attributes.new('team', 'FLOAT', 'FACE').data.foreach_set('value', [1.0] * len(t.data.polygons))
    for i, (a, e) in enumerate(zip(cuts, cuts[1:])):
        p.piece(lambda a=a, e=e: tube(a, e, 1, 6), [shafts[i]], 'wood', drills.WEAPON, alone=True, reach=0.008, small=0.24, away=far if i == 0 else None, far=i == 0)
    p.simple(metal, 110, 'steel', drills.WEAPON, alone=True, reach=0.006, away=tip)


EUROPE, EAST, NEAR = {'caucasian': 1.0}, {'asian': 1.0}, {'caucasian': 0.80, 'african': 0.20}


def who(build, seed, scowl, people=EUROPE, **more):
    body, details = human.somebody(build, people, seed, scowl)
    return dict(body=body, details=details, **more)


def europe(k):
    """An old hand in a jack under a breastplate, mi-parti hose; one in a brigandine with sallet and bevor; a young one in half armour without a helmet"""
    import kit_europe as E
    men = (who('veteran', 27, 0.5, skin='middleage_caucasian_male', tint=(0.86, 0.70, 0.58), hair=(0.085, 0.060, 0.045), iris=(0.13, 0.08, 0.04)),
           who('soldier', 11, 0.35, skin='young_caucasian_male', tint=(0.90, 0.76, 0.66), hair=(0.16, 0.085, 0.040), iris=(0.10, 0.12, 0.08)),
           who('youth', 5, 0.15, skin='young_caucasian_male2', tint=(0.84, 0.68, 0.57), hair=(0.30, 0.17, 0.075), iris=(0.09, 0.12, 0.16)))
    p = Soldier(men[k], k)
    steel, mail = S.plate('steel'), S.mail('mail')
    brass, hide = M.metal('brass', (0.62, 0.45, 0.20)), S.leather('belt', (0.085, 0.045, 0.025))
    shoe = S.leather('shoe', ((0.075, 0.042, 0.026), (0.05, 0.032, 0.024), (0.10, 0.055, 0.03))[k])
    dye = lambda name='dyed cloth': S.cloth(name)
    cap = p.skull()[0].z + 0.004
    p.brows()
    if k == 0:
        p.hair(long=0.07, under=cap, count=1500, triangles=520, few=40)
        p.beard(0.022, triangles=420)
        p.hose((dye('right hose'), dye('left hose')), teams=(0.5, 0.0))
        E.jack(p, S.cloth('linen', (0.50, 0.42, 0.29)), skirt=0.20)
        E.breastplate(p, steel), E.backplate(p, steel)
        p.girdle(hide, buckle=brass, strap=0.10)
        E.standard(p, mail, brass), E.kettle_hat(p, steel)
        p.footwear(shoe, high=0.045, laces=hide)
        E.sword(p, steel, brass), E.purse(p, hide)
    elif k == 1:
        p.hair(long=0.05, under=cap, count=1500, triangles=420, few=40)
        p.hose((S.cloth('grey hose', (0.17, 0.155, 0.14)),) * 2)
        E.doublet(p, S.cloth('black wool', (0.045, 0.042, 0.048)), body=False)
        E.brigandine(p, S.cloth('velvet', (0.50, 0.50, 0.50)), M.plain('white studs', (0.98, 0.98, 0.98), 0.4), team=0.5)
        p.girdle(hide, buckle=brass, strap=0.08)
        E.sallet(p, steel), E.bevor(p, steel)
        p.footwear(shoe, high=0.13, slouch=0.004)
        E.sword(p, steel, brass)
    else:
        p.hair(long=0.10, lift=0.20, swings=True, count=3200, few=90)
        p.hose((dye('right hose'), dye('left hose')), teams=(0.0, 0.5))
        E.doublet(p, dye('doublet'), team=0.5, teams=(0.0, 0.5))
        E.breastplate(p, steel, plackart=True), E.backplate(p, steel), E.fauld(p, steel, tassets=0.17)
        p.footwear(shoe, high=0.02, point=1, toe=0.03)
        E.sword(p, steel, brass)
    pike(p)
    return p


PEOPLES = {'Europe': (europe, 'Pikeman', ['Pikeman-NorthEurope', 'Pikeman-Mediterranean', 'Pikeman-EastEurope', 'Pikeman-America'])}


def version(people):
    dress, model, also = PEOPLES[people]
    state = {}
    def build(k=0):
        p = state['p'] = dress(k)
        return p.body, p.rig, p.parts
    def rigged(poser, done): state['poser'] = poser
    return dict(MODEL=model, ALSO=also, COUNT=3, SLOTS=[(0.0, 0, 0.30), (-0.44, 0, -0.14), (0.44, 0, -0.12)], BONES=drills.bones(DROP), LARGER={}, build=build, pieces=lambda body, rig, parts, k: state['p'].pieces(3300),
                held=held, rigged=rigged, actions=lambda rig: pike_drill.actions(state['poser'], DROP))

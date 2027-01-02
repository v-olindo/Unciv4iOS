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


def pike(p, long=LONG, head='leaf', wood=(0.40, 0.27, 0.14), steel=None, grip=None, tassel=None, tassel_team=1.0):
    """Of ash, thickest where the hands are; a small head on two long straps of iron that guard the wood. [tassel]: dyed horsehair below the head, which keeps blood and rain off the shaft"""
    B = pike_drill.BUTT
    ash, iron = M.wood('shaft wood', wood, 0.55 if wood[1] > 0.1 else 0.35, stretch=(16, 16, 0.9)), steel or S.plate('pike steel')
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
    if tassel:
        hairs = []
        for i in range(44):
            a = i * 2.39996
            out = Vector((math.cos(a), math.sin(a), 0))
            fall = 0.12 * (0.85 + 0.15 * math.sin(i * 1.9))
            hairs.append(craft.rope([Vector((0, 0, top - 0.045)) + out * 0.014, Vector((0, 0, top - 0.060)) + out * 0.034, Vector((0, 0, top - 0.060 - fall * 0.5)) + out * 0.046, Vector((0, 0, top - 0.060 - fall)) + out * 0.040], [0.0035, 0.0045, 0.0045, 0.0016], 'hair', tassel, sides=0))
        for t in hairs: t.data.transform(rest)
        p.put('pike', *hairs)
        def low_tassel(more=1.0, sides=8):
            t = craft.lathe([(0.014, top - 0.040), (0.040 * more, top - 0.064), (0.052 * more, top - 0.125), (0.040 * more, top - 0.180), (0.0, top - 0.160)], 'low tassel', None, sides)
            t.data.transform(rest)
            return t
        far_tassel = low_tassel(1.5, 4)
        far_tassel.hide_render = True
        far_tassel.data.attributes.new('team', 'FLOAT', 'FACE').data.foreach_set('value', [tassel_team] * len(far_tassel.data.polygons))
        p.piece(low_tassel, hairs, 'silk', drills.WEAPON, alone=True, reach=0.018, team=tassel_team, away=far_tassel)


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
        E.brigandine(p, S.cloth('velvet'), M.metal('gilt studs', (0.72, 0.55, 0.26)), team=0.5)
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


def east_asia(k):
    """Spearmen of the Ming, about 1540 to 1600, as the scroll of the Departure Herald shows them: one in a short studded vest and a red iron hat; one in the long studded coat with arm strips and a plumed helmet; a young one dressed like the first, in other colours"""
    import kit_east as K
    men = (who('soldier', 401, 0.40, EAST, skin='middleage_asian_male', tint=(0.80, 0.62, 0.46), hair=(0.022, 0.018, 0.016), iris=(0.045, 0.028, 0.016)),
           who('stout', 419, 0.45, EAST, skin='middleage_asian_male', tint=(0.84, 0.67, 0.51), hair=(0.028, 0.023, 0.020), iris=(0.050, 0.030, 0.018)),
           who('lean', 433, 0.25, EAST, skin='young_asian_male', tint=(0.87, 0.70, 0.55), hair=(0.020, 0.017, 0.016), iris=(0.040, 0.026, 0.016)))
    p = Soldier(men[k], k)
    steel, hide = S.plate('steel'), S.leather('belt', (0.075, 0.045, 0.030))
    white, black = S.cloth('white cloth', (0.62, 0.58, 0.50)), S.cloth('black cloth', (0.035, 0.033, 0.035), rough=0.8)
    brass, lacquer = M.metal('bronze', (0.50, 0.36, 0.17)), S.leather('red lacquer', (0.33, 0.045, 0.030), rough=0.30)
    cap = p.skull()[0].z + 0.002
    p.brows()
    p.hair(long=0.028, lift=0.10, under=cap, count=1600, triangles=320, few=40)
    if k < 2: p.beard((0.016, 0.034)[k], triangles=(220, 320)[k], count=(700, 900)[k])
    if k == 1: K.cloth_boots(p, high=0.24)
    else: p.footwear(black, high=0.0, toe=0.006, sole=0.010, shaft=0.003, off=0.004, sole_look=S.cloth('white sole', (0.55, 0.52, 0.46)))
    p.trousers((S.cloth('madder trousers', (0.30, 0.060, 0.042)), S.cloth('grey trousers', (0.25, 0.235, 0.21)), S.cloth('hemp trousers', (0.42, 0.38, 0.30)))[k], ease=(0.012, 0.040), widen=(0.58, 0.46), bottom=0.26 if k != 1 else 0.20, gathered=True, slack=0.12, triangles=880, made_of='linen')
    if k != 1: K.leg_cloths(p, white, cord=S.cloth('tie', (0.34, 0.055, 0.035)), turns=7)
    if k == 0:
        K.robe(p, S.cloth('green robe', (0.075, 0.135, 0.085)), long=0.44, team=1.0, cross=True, collar=white, sleeve=1.93, folds=11, flare=0.34, stiff_top=True)
        K.studded_coat(p, S.cloth('studded cloth'), M.metal('brass studs', (0.72, 0.55, 0.26)), long=0.13, team=0.5, sleeve=0, edge=S.cloth('vest border'), edge_team=0.0, collar=False, across=0.040, off=0.034, flare=0.62)
        K.sash(p, S.cloth('silk sash'), team=0.0, wide=0.055, ends=0.34, off=0.014, side=20)
        K.brim_hat(p, lacquer, brim=0.034, droop=0.022)
    elif k == 1:
        K.robe(p, S.cloth('undercoat', (0.20, 0.17, 0.14)), long=0, team=1.0, top=False, sleeve=1.90, ease=0.016)
        K.studded_coat(p, S.cloth('studded cloth'), M.metal('brass studs', (0.72, 0.55, 0.26)), long=0.50, team=0.5, sleeve=0, edge=S.cloth('coat border'), edge_team=0.0)
        K.banded_arms(p, steel, edge=lacquer, top=0.12)
        K.sash(p, S.cloth('red sash', (0.36, 0.055, 0.040)), wide=0.050, ends=0.30, off=0.014, side=-16)
        p.girdle(hide, wide=0.030, down=0.0, off=0.023, buckle=brass)
        K.spired_helmet(p, steel, brass, plume=M.strands('tassel', (0.80, 0.80, 0.80), 1.2), plume_team=0.0)
        K.horse_plume(p, M.strands('plume hair', (0.80, 0.80, 0.80), 1.2), p.skull()[0] + Vector((0, 0.004, p.skull()[3] + 0.030 + 0.030 + 0.080)), team=0.5)
        K.cheek_cloth(p, S.cloth('neck cloth', (0.62, 0.62, 0.62)), M.metal('brass studs', (0.72, 0.55, 0.26)), team=0.5)
    else:
        K.robe(p, S.cloth('grey violet robe', (0.20, 0.155, 0.215)), long=0.42, team=1.0, cross=True, collar=white, sleeve=1.93, folds=12, flare=0.34, stiff_top=True)
        K.studded_coat(p, S.cloth('studded cloth'), M.metal('brass studs', (0.72, 0.55, 0.26)), long=0.13, team=0.0, sleeve=0, edge=S.cloth('vest border'), edge_team=0.5, collar=False, across=0.040, off=0.034, flare=0.62)
        K.sash(p, S.cloth('silk sash'), team=0.5, wide=0.055, ends=0.34, off=0.014, side=-26)
        K.brim_hat(p, lacquer, brim=0.034, droop=0.022)
    if k == 1: E_sword(p, steel, brass)
    pike(p, wood=(0.27, 0.040, 0.026), steel=S.plate('spear steel', (0.50, 0.495, 0.485), rough=0.3), tassel=M.strands('horsehair', (0.42, 0.045, 0.035) if k != 1 else (0.80, 0.80, 0.80), 1.2), tassel_team=1.0 if k != 1 else 0.5)
    return p


def E_sword(p, steel, brass):
    import kit_europe as E
    E.sword(p, steel, brass, long=0.66, guard=0.026, angle=(48, 6), scabbard=S.leather('black scabbard', (0.028, 0.022, 0.020), rough=0.3))


def near_east(k):
    """Foot with long spears of the Ottoman and Mamluk lands, 1450 to 1530: an azab of the levy in a red cap, his coat tucked up, a cane shield on his back; a veteran in mail and plates with a fluted helmet; a town guard in a quilted coat and turban"""
    import kit_east as E
    import kit_near as K
    men = (who('lean', 443, 0.30, NEAR, skin='young_caucasian_male2', tint=(0.76, 0.57, 0.44), hair=(0.045, 0.030, 0.022), iris=(0.07, 0.04, 0.02)),
           who('stout', 457, 0.45, NEAR, skin='middleage_caucasian_male', tint=(0.68, 0.49, 0.36), hair=(0.040, 0.032, 0.028), iris=(0.055, 0.032, 0.018)),
           who('soldier', 461, 0.35, NEAR, skin='middleage_caucasian_male', tint=(0.62, 0.43, 0.31), hair=(0.14, 0.125, 0.115), iris=(0.06, 0.035, 0.02)))
    p = Soldier(men[k], k)
    steel, brass, hide = S.plate('steel'), M.metal('brass', (0.62, 0.45, 0.20)), S.leather('belt', (0.13, 0.070, 0.035))
    white, mail = S.cloth('white linen', (0.62, 0.58, 0.50)), S.mail('mail', (0.40, 0.39, 0.38))
    cap = p.skull()[0].z - 0.008
    p.brows()
    p.hair(long=0.022, lift=0.12, under=cap, count=1500, triangles=300, few=36)
    p.beard((0.012, 0.040, 0.052)[k], triangles=(220, 440, 520)[k], count=(800, 1600, 2200)[k])
    yellow, red = S.leather('yellow boots', (0.42, 0.25, 0.075)), S.leather('red boots', (0.28, 0.050, 0.032))
    if k == 2: K.slippers(p, S.leather('dark shoes', (0.060, 0.038, 0.026)))
    else: K.soft_boots(p, (yellow, red)[k], high=(0.20, 0.29)[k])
    K.sirwal(p, (S.cloth('blue trousers', (0.09, 0.13, 0.20)), S.cloth('red trousers', (0.30, 0.050, 0.038)), white)[k], full=0.050, end=(0.16, 0.24, 0.24)[k], under=(0.34, 0.44, 0.50)[k], made_of='linen')
    if k == 2: K.bindings(p, S.cloth('leg bindings', (0.35, 0.28, 0.19)))
    if k == 0:
        K.kaftan(p, S.cloth('kaftan'), long=0.36, team=0.5, buttons=S.cloth('gold braid', (0.62, 0.44, 0.15)), front=S.cloth('facing'), front_team=0.0, flare=0.44)
        E.sash(p, S.cloth('sash'), team=0.0, wide=0.085, ends=0.26, side=34, off=0.012)
        K.cap(p, S.cloth('red cap', (0.38, 0.050, 0.035)), high=0.085, point=0.35, pad=0.016)
        K.turban(p, white, turns=5, fat=0.026, high=0.052, tail=0.20)
        K.round_shield(p, S.cloth('silk on cane', (0.62, 0.62, 0.62), rough=0.45), steel, radius=0.27, team=0.5, rings=[(0.55, S.cloth('white silk', (1.0, 1.0, 1.0))), (0.88, S.cloth('white silk', (1.0, 1.0, 1.0)))])
    elif k == 1:
        E.robe(p, S.cloth('undercoat'), long=0.50, team=0.5, top=False, sleeve=1.93, ease=0.018, flare=0.16, folds=6)
        K.mail_and_plates(p, mail, steel, brass, long=0.34)
        E.sash(p, S.cloth('sash'), team=0.0, wide=0.055, ends=0.28, side=-24, off=0.016)
        K.mail_helmet(p, steel, mail, tall=0.050, fluted=28, high=0.034, pad=0.020, trim=brass)
    else:
        E.robe(p, S.cloth('brown coat', (0.20, 0.135, 0.085)), long=0.52, team=1.0, top=False, sleeve=1.93, ease=0.016, flare=0.24)
        K.quilted_coat(p, S.cloth('quilted cotton', (0.66, 0.66, 0.66)), long=0.40, edge=S.cloth('coat border'), edge_team=0.0, mail=None, frogs=S.cloth('light braid', (0.62, 0.57, 0.46)))
        E.sash(p, white, wide=0.060, ends=0.24, off=0.016, side=-20)
        K.cap(p, S.cloth('cap', (0.30, 0.055, 0.040)), high=0.040, point=0.5)
        K.turban(p, S.cloth('turban'), team=0.0, tail_team=0.0)
    p.girdle(hide, wide=0.032, down=0.0, off=0.026 if k else 0.030, buckle=brass)
    import kit_europe
    kit_europe.sword(p, steel, brass, long=0.68, guard=0.060, angle=(44, 7), scabbard=S.leather('scabbard', ((0.05, 0.030, 0.022), (0.17, 0.035, 0.024), (0.06, 0.045, 0.030))[k]))
    pike(p, long=3.30, wood=((0.34, 0.22, 0.11), (0.17, 0.085, 0.045), (0.40, 0.27, 0.14))[k], tassel=M.strands('horsehair', (0.80, 0.80, 0.80), 1.2) if k == 1 else None, tassel_team=0.5)
    return p


PEOPLES = {'Europe': (europe, 'Pikeman', ['Pikeman-NorthEurope', 'Pikeman-Mediterranean', 'Pikeman-EastEurope', 'Pikeman-America']),
           'EastAsia': (east_asia, 'Pikeman-EastAsia', []), 'NearEast': (near_east, 'Pikeman-NearEast', [])}


def version(people):
    dress, model, also = PEOPLES[people]
    state = {}
    def build(k=0):
        p = state['p'] = dress(k)
        return p.body, p.rig, p.parts
    def rigged(poser, done): state['poser'] = poser
    return dict(MODEL=model, ALSO=also, COUNT=3, SLOTS=[(0.0, 0, 0.44), (-0.56, 0, -0.28), (0.56, 0, -0.24)], BONES=drills.bones(DROP), LARGER={}, build=build, pieces=lambda body, rig, parts, k: state['p'].pieces(3300),
                held=held, rigged=rigged, actions=lambda rig: pike_drill.actions(state['poser'], DROP, high=people == 'Europe'))

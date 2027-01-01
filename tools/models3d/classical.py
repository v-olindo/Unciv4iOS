"""Units of the Classical era. See units.py."""
import ancient
import armour
import early
import kit
import mounts
import props
from cultures import CULTURES, IRON, dress
from figure import NATION1, NATION2, PLAIN, RIDERS, SQUAD, WHOLE, Figure
from geometry import Leather, Metal
from rigs import ARCHER, BALLISTA, CATAPULT, ELEPHANT, HUMANOID, LANCER

STEEL, MAIL = armour.STEEL, armour.DARK_STEEL


# --- What the heavier troops of each culture wear over their everyday dress: armour, helmet, sword and shield

def _scales(color, trim=armour.GOLD, team=PLAIN): return lambda f: kit.scale_vest(f, color, trim, team)


def _none(f): pass


_BRONZE_SCALES, _LEATHER, _IRON_SCALES = _scales((0.74, 0.55, 0.28), kit.WHITE, NATION1), _scales((0.44, 0.31, 0.21), kit.WHITE, NATION1), _scales(MAIL, kit.WHITE, NATION1)

_MAIL = lambda f: armour.mail_shirt(f, kit.Metal((0.62, 0.63, 0.66)))


def _feathered(f):
    if early.who() == 1: kit.short_hair(f, (0.20, 0.13, 0.09))
    else:
        early.montefortino(f)
        early.feathers(f)


ARMS = {
    '': (_LEATHER, armour.cap_helmet, early.war_sword, lambda f: kit.round_shield(f, 0.31)),
    '-Egypt': (armour.linen_corslet, armour.nemes, armour.khopesh, kit.cowhide_shield),
    '-EastAsia': (_LEATHER, lambda f: kit.crested_helmet(f, kit.BRONZE, kit.WHITE, NATION2), lambda f: early.war_sword(f, 0.70), kit.tall_shield),
    '-Mediterranean': (_MAIL, _feathered, early.war_sword, early.scutum),
    '-Mesoamerica': (armour.quilted_armour, lambda f: kit.feather_band(f, kit.WHITE, NATION2), armour.macuahuitl, armour.feather_shield),
    '-SubSaharan': (_LEATHER, lambda f: kit.head_wrap(f, kit.WHITE, NATION2), armour.leaf_sword, armour.oval_shield),
    '-NorthEurope': (_MAIL, armour.spangen_helmet, lambda f: early.war_sword(f, 0.72), armour.oval_shield),
    '-NearEast': (_BRONZE_SCALES, armour.conical_helmet, armour.khopesh, lambda f: kit.round_shield(f, 0.32)),
    '-Steppe': (_IRON_SCALES, armour.pointed_fur_hat, props.curved_sabre, lambda f: kit.round_shield(f, 0.27)),
    '-SouthAsia': (_LEATHER, lambda f: armour.turban(f, kit.WHITE, NATION2), armour.leaf_sword, lambda f: kit.round_shield(f, 0.31)),
    '-Andes': (armour.quilted_armour, armour.wool_cap, armour.star_mace, armour.square_shield),
    '-EastEurope': (_MAIL, armour.spangen_helmet, lambda f: early.war_sword(f, 0.70), lambda f: kit.round_shield(f, 0.33)),
    '-Oceania': (_none, armour.fibre_helmet, armour.tooth_club, _none),
    '-America': (_LEATHER, armour.felt_hat, lambda f: early.war_sword(f), lambda f: kit.round_shield(f, 0.31)),
    '-NorthAmerica': (armour.slat_armour, armour.standing_feathers, armour.ball_club, lambda f: kit.round_shield(f, 0.27)),
}


def swordsman(culture):
    """Heavy foot of the Iron Age, with the blade the culture is known for"""
    f = Figure(HUMANOID)
    f.gear = 1.12
    dress(culture, f, 'spearman')
    for part in ARMS[culture]: part(f)
    early.scabbard(f)
    return f, SQUAD


def composite_bowman(culture):
    """Archer with body armour, a helmet and a laminated recurve bow"""
    f = Figure(ARCHER)
    with early.for_work(): dress(culture, f, 'archer')
    ARMS[culture][0](f)
    ARMS[culture][1](f)
    early.bracers(f, CULTURES[culture].tip if CULTURES[culture].tip in (kit.BRONZE, kit.COPPER, IRON) else kit.LEATHER)
    early.war_bow(f, kit.RECURVE_BOW, Leather((0.74, 0.38, 0.16)))
    early.war_arrow(f, CULTURES[culture].tip)
    early.full_quiver(f, Leather((0.62, 0.24, 0.15)))
    return f, SQUAD


COATS = {'-NearEast': mounts.GREY, '-Steppe': mounts.DUN, '-SubSaharan': mounts.CHESTNUT, '-Mesoamerica': mounts.CHESTNUT, '-Andes': mounts.DUN, '-NorthAmerica': mounts.GREY,
         '-Egypt': mounts.GREY, '-EastAsia': mounts.CHESTNUT, '-SouthAsia': mounts.GREY}


def horseman(culture):
    """Light cavalry without stirrups: spear, helmet, small round shield"""
    f = Figure(LANCER, 0.86)
    f.broadside = True
    mounts.horse(f, COATS.get(culture, mounts.BAY))
    mounts.saddle_cloth(f, kit.WHITE, NATION1, kit.WHITE, NATION2)
    mounts.bridle(f)
    early.breast_strap(f)
    p = mounts.rider(f)
    p.gear = 1.10
    dress(culture, p, 'spearman')
    if culture in ('-Mediterranean', '-NorthEurope', '-EastEurope'): ARMS[culture][0](p)
    ARMS[culture][1](p)
    early.war_spear(p, IRON, 0.90, 0.60)
    early.parma(p)
    return f, RIDERS


# --- Uniques

def legion():
    """Early Empire legionary: segmented plate, helmet with neck guard and crest, curved shield, short sword"""
    f = Figure(HUMANOID)
    kit.body(f, (0.80, 0.60, 0.45), kit.WHITE, NATION1, shoes=kit.LEATHER)
    kit.kilt(f, kit.WHITE, 0.42, 0.215, NATION1)
    armour.segmented_plate(f, STEEL)
    kit.belt(f, kit.LEATHER)
    for x in (-0.05, 0.0, 0.05): f.put('hips', kit.box((x, 0.86, 0.190), 0.030, 0.28, 0.014), kit.BRONZE)
    armour.gallic_helmet(f, STEEL)
    armour._crest(f, kit.WHITE, NATION2, height=0.07)
    armour.scutum(f)
    props.straight_sword(f, STEEL, length=0.46)
    return f, SQUAD


def mohawk_warrior():
    """Haudenosaunee: roached hair, war paint, leggings, tomahawk or ball-headed club"""
    f = Figure(HUMANOID)
    k = early.who()
    f.gear = 1.25
    kit.body(f, (0.74, 0.50, 0.36), shoes=(0.66, 0.48, 0.30))
    kit.trousers(f, (0.80, 0.62, 0.42))
    kit.loincloth(f, kit.WHITE, NATION1)
    kit.sash_panel(f, kit.WHITE, NATION2, 0.40)
    kit.fringe(f, (0.92, 0.80, 0.60), 0.90, 0.155)
    armour.warpaint(f, (0.66, 0.12, 0.09) if k != 1 else (0.10, 0.09, 0.09))
    kit.cropped_hair(f)
    armour.roach(f, (0.72, 0.16, 0.10))
    f.put('head', kit.moved(kit.plate([(-0.022, 0), (0.022, 0), (0.036, 0.20), (0, 0.30), (-0.036, 0.20)], 0.012), kit.multiply(kit.translation((0.03, 1.74, -0.10)), kit.rotation(-40, 0, -14))), kit.WHITE, NATION1)
    kit.necklace(f, (0.94, 0.92, 0.95))
    ancient.baldric(f, kit.WHITE, NATION1, wide=0.060)
    early.bracers(f, Leather((0.66, 0.46, 0.28)))
    if k == 1: armour.ball_club(f)
    else: armour.tomahawk(f)
    kit.round_shield(f, 0.26)
    return f, SQUAD


def companion_cavalry():
    """Macedonian: wide-brimmed Boeotian helmet, linen corslet, cloak, long lance, a leopard skin for a saddle"""
    f = Figure(LANCER, 0.88)
    f.broadside = True
    mounts.horse(f, mounts.CHESTNUT if early.who() != 1 else mounts.BAY)
    pelt = (0.90, 0.70, 0.36)
    mounts.saddle_cloth(f, pelt, PLAIN, kit.WHITE, NATION1)
    for s in (-1, 1):
        for y, z in ((1.02, -0.20), (0.95, 0.02), (0.88, -0.14), (1.05, 0.10), (0.86, 0.12), (0.94, -0.28)): f.put('body', kit.spot((s * 0.272, y, z), (s, 0.2, 0), 0.032), (0.30, 0.17, 0.08))
    mounts.bridle(f, plume=kit.WHITE, plume_team=NATION1)
    early.breast_strap(f)
    p = mounts.rider(f)
    p.gear = 1.10
    kit.body(p, (0.80, 0.60, 0.45), kit.WHITE, NATION1, shoes=kit.LEATHER)
    kit.kilt(p, kit.WHITE, 0.30, 0.20, NATION1)
    if early.who() == 1: armour.bronze_cuirass(p)
    else: armour.linen_corslet(p)
    kit.cloak(p, kit.WHITE, NATION1, 0.70)
    kit.sun_hat(p, armour.GOLD)
    ancient.falling_plume(p)
    early.war_spear(p, IRON, 1.34, 1.00, pennon=None)
    return f, RIDERS


def cataphract():
    """Man and horse in scale armour down to the knees, mail over the face, lance held low and a mace"""
    f = Figure(LANCER, 0.92)
    f.broadside = True
    mounts.horse(f, (0.30, 0.24, 0.21))
    mounts.barding(f, Metal((0.72, 0.72, 0.74)) if early.who() != 1 else kit.BRONZE)
    mounts.bridle(f, armour.GOLD, plume=kit.WHITE, plume_team=NATION2)
    p = mounts.rider(f)
    p.gear = 1.10
    kit.body(p, (0.80, 0.60, 0.45), MAIL, shoes=MAIL)
    armour.lamellar(p, STEEL)
    kit.trousers(p, MAIL)
    kit.cloak(p, kit.WHITE, NATION1, 0.62)
    kit.belt(p, armour.GOLD)
    armour.spangen_helmet(p, STEEL)
    p.put('head', kit.tube((0, 1.50, 0.0), (0, 1.625, 0.004), 0.128, 0.114, 12, 0.98, caps=False), MAIL)
    armour._crest(p, kit.WHITE, NATION2, height=0.10)
    early.war_spear(p, STEEL, 1.20, 0.90, pennon=NATION1)
    early.parma(p, 0.20)
    return f, RIDERS


def african_forest_elephant():
    """Carthaginian: large ears, no heavy cloths, a wooden tower with a spearman, bronze on the brow"""
    f = Figure(ELEPHANT, 0.84)
    f.broadside = True
    mounts.elephant(f, (0.52, 0.45, 0.40), ears=1.30)
    mounts.howdah(f)
    ancient.tusk_rings(f)
    for z in (-0.44, 0.10):
        arc = [(-0.55, 1.10), (-0.565, 1.30), (-0.45, 1.68), (0, 1.94), (0.45, 1.68), (0.565, 1.30), (0.55, 1.10)]
        f.put('body', kit.skin([[(-x, y, z + dz) for x, y in arc] for dz in (-0.05, 0.05)], close=False, caps=False), Leather((0.56, 0.28, 0.16)))
    for s in (-1, 1):
        for z in (-0.44, 0.10): f.put('body', kit.moved(kit.plate(kit.ring_points(0.085, 0.085, 14), 0.025, 0.03), kit.multiply(kit.translation((s * 0.575, 1.22, z)), kit.rotation(0, 90 * s, 0))), kit.BRONZE)
        # Shields hung along the tower
        for z in (-0.38, 0.04):
            at = kit.multiply(kit.translation((s * 0.47, 2.25, z)), kit.rotation(0, 90 * s, 0))
            f.put('body', kit.moved(kit.plate(kit.ring_points(0.19, 0.19, 18), 0.025, 0.05), at), kit.WHITE, NATION1)
            f.put('body', kit.moved(kit.plate(kit.ring_points(0.115, 0.115, 14), 0.016, 0.02), kit.multiply(at, kit.translation((0, 0, 0.045)))), kit.WHITE, NATION2)
            f.put('body', kit.moved(kit.ball((0, 0, 0.070), 0.045, 0.045, 0.025, 9, 5), at), kit.BRONZE)
    f.put('neck', kit.moved(kit.plate([(-0.13, -0.14), (0.13, -0.14), (0.17, 0.14), (-0.17, 0.14)], 0.03), kit.multiply(kit.translation((0, 1.74, 1.13)), kit.rotation(-34, 0, 0))), kit.BRONZE)
    m = mounts.mahout(f)
    kit.body(m, (0.48, 0.32, 0.22))
    kit.kilt(m, kit.WHITE, 0.22, 0.17, NATION1)
    kit.cropped_hair(m)
    p = mounts.howdah_archer(f)
    kit.body(p, (0.74, 0.53, 0.38), kit.WHITE, NATION1)
    armour.linen_corslet(p)
    early.montefortino(p)
    early.feathers(p)
    early.war_bow(p, kit.SELF_BOW)
    early.war_arrow(p)
    early.full_quiver(p)
    return f, WHOLE


def _crew(f, people):
    for p in people:
        kit.body(p, (0.76, 0.56, 0.42), (0.88, 0.82, 0.68), shoes=kit.LEATHER)
        kit.tunic(p, (0.88, 0.82, 0.68), 0.36, trim=kit.WHITE, trim_team=NATION1)
        kit.belt(p, kit.WHITE, NATION1)
        kit.short_hair(p, (0.22, 0.14, 0.09))


def catapult():
    f = Figure(CATAPULT, 1.0)
    f.broadside = True
    early.onager(f)
    for p in mounts.crew(f):
        kit.body(p, (0.76, 0.56, 0.42), kit.WHITE, NATION1, shoes=kit.LEATHER)
        kit.tunic(p, kit.WHITE, 0.38, NATION1, trim=kit.WHITE, trim_team=NATION2)
        kit.scale_vest(p, Leather((0.52, 0.34, 0.20)), kit.LEATHER)
        kit.belt(p, kit.LEATHER)
        armour.cap_helmet(p, kit.BRONZE)
    return f, WHOLE


def ballista():
    """Two springs of sinew in frames plated with bronze, a slider, a winch and an iron-headed bolt, on a field carriage"""
    f = Figure(BALLISTA, 1.0)
    f.broadside = True
    ancient.bolt_thrower(f)
    for i, p in enumerate(mounts.crew(f)):
        kit.body(p, (0.76, 0.56, 0.42), kit.WHITE, NATION1, shoes=kit.LEATHER)
        kit.tunic(p, kit.WHITE, 0.38, NATION1, trim=kit.WHITE, trim_team=NATION2)
        _MAIL(p)
        kit.belt(p, kit.LEATHER)
        early.montefortino(p)
    return f, WHOLE


UNITS = {
    'Legion': legion, 'Mohawk Warrior': mohawk_warrior, 'Companion Cavalry': companion_cavalry, 'Cataphract': cataphract,
    'African Forest Elephant': african_forest_elephant, 'Catapult': catapult, 'Ballista': ballista,
}
for _role in (swordsman, composite_bowman, horseman):
    for _culture in CULTURES:
        UNITS[_role.__name__.replace('_', ' ').title() + _culture] = lambda role=_role, culture=_culture: role(culture)

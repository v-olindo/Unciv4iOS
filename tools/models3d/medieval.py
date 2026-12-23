"""Units of the Medieval era. See units.py."""
import armour
import kit
import mounts
import props
import rigs
import ships
from armour import DARK_STEEL, STEEL
from classical import COATS
from cultures import CULTURES
from figure import NATION1, NATION2, PLAIN, RIDERS, SQUAD, WHOLE, Figure
from rigs import ARCHER, CAMEL_ARCHER, ELEPHANT, HUMANOID, LANCER, MOUNTED_ARCHER, ROCKET_CART, SHOOTER, SPEARMAN, TREBUCHET, ship

WEST = ('', '-Mediterranean', '-NorthEurope', '-EastEurope', '-America')
_none = lambda f: None


def _mail_and_surcoat(f):
    armour.mail_sleeves(f)
    armour.surcoat(f)


def _lamellar(color): return lambda f: armour.lamellar(f, color)


def _brigandine(f):
    kit.scale_vest(f, (0.44, 0.31, 0.21), kit.WHITE, NATION1)
    armour.mail_sleeves(f, legs=False)


# armour, helmet for foot, sword, shield
ARMS = {
    '': (_mail_and_surcoat, armour.great_helm, armour.long_sword, armour.heater_shield),
    '-Mediterranean': (_mail_and_surcoat, armour.bascinet, armour.long_sword, armour.heater_shield),
    '-NorthEurope': (_mail_and_surcoat, armour.great_helm, armour.long_sword, armour.heater_shield),
    '-EastEurope': (_lamellar((0.62, 0.63, 0.66)), armour.spangen_helmet, armour.long_sword, armour.heater_shield),
    '-America': (_mail_and_surcoat, armour.kettle_hat, armour.long_sword, armour.heater_shield),
    '-Egypt': (_lamellar((0.80, 0.62, 0.30)), armour.turban_helmet, props.curved_sabre, lambda f: kit.round_shield(f, 0.30)),
    '-NearEast': (_lamellar((0.56, 0.57, 0.61)), armour.turban_helmet, props.curved_sabre, lambda f: kit.round_shield(f, 0.30)),
    '-Steppe': (_lamellar((0.45, 0.30, 0.20)), lambda f: kit.crested_helmet(f, STEEL, kit.WHITE, NATION2), props.curved_sabre, lambda f: kit.round_shield(f, 0.27)),
    '-EastAsia': (_lamellar((0.30, 0.30, 0.34)), lambda f: kit.crested_helmet(f, STEEL, kit.WHITE, NATION2), lambda f: props.straight_sword(f, STEEL, length=0.80), kit.tall_shield),
    '-SouthAsia': (_lamellar((0.72, 0.52, 0.28)), lambda f: armour.turban(f, kit.WHITE, NATION2), armour.leaf_sword, lambda f: kit.round_shield(f, 0.31)),
    '-SubSaharan': (armour.quilted_armour, armour.turban_helmet, armour.leaf_sword, armour.oval_shield),
    '-Mesoamerica': (armour.quilted_armour, armour.eagle_helmet, armour.macuahuitl, armour.feather_shield),
    '-Andes': (armour.quilted_armour, armour.cap_helmet, armour.star_mace, armour.square_shield),
    '-Oceania': (kit.shoulder_wrap_feathers, armour.fibre_helmet, armour.tooth_club, _none),
    '-NorthAmerica': (armour.slat_armour, armour.standing_feathers, armour.ball_club, lambda f: kit.round_shield(f, 0.27)),
}


HOSE = ((0.40, 0.34, 0.27), (0.34, 0.24, 0.20), (0.30, 0.32, 0.36), (0.42, 0.30, 0.22), (0.36, 0.36, 0.28))


def _dress(f, culture):
    CULTURES[culture].dress(f)
    ARMS[culture][0](f)


def _townsman(f, culture):
    """Hose, a padded jack in the lord's colour over a wool coat, a hood"""
    kit.body(f, (0.86, 0.66, 0.53), HOSE[WEST.index(culture)], shoes=kit.LEATHER, covered=rigs.REALISTIC)
    if not rigs.REALISTIC: kit.trousers(f, HOSE[WEST.index(culture)])
    armour.quilted_armour(f, kit.scale(kit.WHITE, 0.92), kit.WHITE, NATION2, NATION1)
    kit.belt(f, kit.LEATHER)


def longswordsman(culture):
    """The best armoured foot of the age"""
    f = Figure(HUMANOID)
    if culture in WEST: kit.body(f, (0.86, 0.66, 0.53), DARK_STEEL, shoes=DARK_STEEL, covered=True)
    else: CULTURES[culture].dress(f)
    for part in ARMS[culture]: part(f)
    if culture in WEST: kit.belt(f, kit.LEATHER)
    return f, SQUAD


def pikeman(culture):
    """Townsmen and levies: light armour, an open helmet and a pike twice a man's height"""
    f = Figure(SPEARMAN)
    if culture in WEST:
        _townsman(f, culture)
        armour.kettle_hat(f)
    else:
        CULTURES[culture].dress(f)
        if culture not in ('-Oceania', '-NorthAmerica'): kit.scale_vest(f, (0.44, 0.31, 0.21), kit.WHITE, NATION1)
        CULTURES[culture].hat(f, 'scout')
    armour.pike(f, {'-Oceania': kit.DARK_WOOD, '-Mesoamerica': armour.OBSIDIAN, '-Andes': kit.BRONZE, '-NorthAmerica': kit.STONE}.get(culture, STEEL))
    return f, SQUAD


def crossbowman(culture):
    """Bolt case at the hip, a large shield on the back to reload behind"""
    f = Figure(SHOOTER)
    if culture in WEST:
        _townsman(f, culture)
        armour.kettle_hat(f)
        armour.pavise(f)
    else:
        CULTURES[culture].dress(f)
        if culture not in ('-Oceania', '-NorthAmerica'): kit.scale_vest(f, (0.44, 0.31, 0.21), kit.WHITE, NATION1)
        CULTURES[culture].hat(f, 'archer')
    armour.bolt_case(f)
    armour.crossbow(f, (0.62, 0.34, 0.16) if culture not in WEST else DARK_STEEL)
    return f, SQUAD


def knight(culture):
    """Heavy cavalry with the lance"""
    f = Figure(LANCER, 0.88)
    f.broadside = True
    mounts.horse(f, COATS.get(culture, mounts.BAY))
    p = mounts.rider(f)
    if culture in WEST:
        mounts.caparison_horse(f, head=STEEL)
        kit.body(p, (0.86, 0.66, 0.53), DARK_STEEL, shoes=DARK_STEEL, covered=True)
        armour.mail_sleeves(p)
        armour.surcoat(p, length=0.34)
        armour.great_helm(p) if culture != '-EastEurope' else armour.spangen_helmet(p)
        armour.lance(p)
    else:
        mounts.saddle_cloth(f, kit.WHITE, NATION1, kit.WHITE, NATION2)
        mounts.bridle(f, armour.GOLD if culture in ('-NearEast', '-SouthAsia', '-Egypt') else kit.LEATHER, plume=kit.WHITE, plume_team=NATION2)
        _dress(p, culture)
        ARMS[culture][1](p)
        armour.long_spear(p, STEEL, 1.10, 0.62, tassel=NATION2)
    return f, RIDERS


# --- Uniques

def landsknecht():
    """German mercenary in slashed and puffed clothes with a plumed beret, breastplate and halberd"""
    f = Figure(SPEARMAN)
    kit.body(f, (0.88, 0.69, 0.56), kit.WHITE, NATION1, shoes=kit.LEATHER, covered=True)
    armour.slashed_clothes(f)
    armour.plate_cuirass(f, tassets=False)
    kit.beard(f, (0.52, 0.32, 0.16))
    armour.plumed_beret(f)
    armour.halberd(f)
    return f, SQUAD


def longbowman():
    """English archer: padded jack, open helmet, yew bow taller than himself, arrows at the belt"""
    f = Figure(ARCHER)
    kit.body(f, (0.88, 0.69, 0.56), kit.WHITE, NATION1, shoes=kit.LEATHER)
    kit.trousers(f, (0.40, 0.36, 0.30))
    armour.quilted_armour(f, (0.84, 0.76, 0.58))
    f.put('torso', kit.box((0, 1.28, 0.172), 0.20, 0.24, 0.018), kit.WHITE, NATION1)
    f.put('torso', kit.box((0, 1.28, 0.180), 0.045, 0.22, 0.018), kit.WHITE, NATION2)
    f.put('torso', kit.box((0, 1.31, 0.180), 0.17, 0.045, 0.018), kit.WHITE, NATION2)
    kit.belt(f, kit.LEATHER)
    kit.short_hair(f, (0.42, 0.28, 0.15))
    armour.kettle_hat(f)
    kit.bow(f, [(0, 0.09), (0.42, 0.06), (0.76, -0.02), (0.98, -0.12)], (0.70, 0.50, 0.26))
    kit.arrow(f)
    for i in range(4): f.put('hips', kit.moved(kit.box((0, 0, 0), 0.026, 0.36, 0.026), kit.multiply(kit.translation((-0.20 + 0.012 * i, 0.94, -0.06 + 0.028 * i)), kit.rotation(18, 0, 12))), (0.86, 0.78, 0.60) if i % 2 else kit.WHITE, NATION1 if i % 2 == 0 else PLAIN)
    return f, SQUAD


def chu_ko_nu():
    """Chinese crossbowman with the repeating crossbow"""
    f = Figure(SHOOTER)
    CULTURES['-EastAsia'].dress(f)
    armour.lamellar(f, (0.36, 0.22, 0.17))
    kit.crested_helmet(f, STEEL, kit.WHITE, NATION2)
    armour.bolt_case(f)
    armour.repeating_crossbow(f)
    return f, SQUAD


def samurai():
    f = Figure(HUMANOID)
    kit.body(f, (0.88, 0.70, 0.54), kit.WHITE, NATION2, shoes=(0.80, 0.70, 0.46))
    kit.trousers(f, (0.90, 0.88, 0.82))
    armour.samurai_armour(f)
    kit.belt(f, kit.WHITE, NATION2)
    armour.kabuto(f)
    armour.katana(f)
    f.put('hips', kit.moved(kit.tube((0, -0.10, 0.30), (0, 0.06, -0.50), 0.020, 0.017, 5), kit.translation((0.215, 1.0, 0))), (0.13, 0.12, 0.14))
    # Banner on the back
    f.put('torso', kit.tube((0.07, 1.10, -0.20), (0.07, 2.16, -0.24), 0.013, 0.011, 4), kit.DARK_WOOD)
    f.put('torso', kit.box((-0.045, 1.94, -0.235), 0.22, 0.42, 0.012), kit.WHITE, NATION1)
    f.put('torso', kit.moved(kit.plate(kit.ring_points(0.070, 0.070, 8), 0.022), kit.translation((-0.045, 1.98, -0.235))), kit.WHITE, NATION2)
    return f, SQUAD


def berserker():
    """Norse: bear pelt over a bare chest, long two-handed axe, wild fair beard"""
    f = Figure(HUMANOID)
    kit.body(f, (0.90, 0.71, 0.58), shoes=kit.FUR)
    kit.trousers(f, (0.40, 0.36, 0.31))
    for side, s in (('R', -1), ('L', 1)):
        for y in (0.40, 0.26): f.put('shin' + side, kit.tube((s * 0.11, y, 0), (s * 0.11, y - 0.03, 0), 0.075, 0.073, 6, caps=False), (0.72, 0.64, 0.46))
    kit.belt(f, kit.WHITE, NATION1)
    kit.sash_panel(f, kit.WHITE, NATION1, 0.26)
    armour.warpaint(f, (0.13, 0.22, 0.40))
    fair = (0.80, 0.56, 0.26)
    armour.wild_hair(f, fair)
    kit.beard(f, fair)
    f.put('head', kit.tube((0, 1.55, 0.085), (0, 1.40, 0.110), 0.052, 0.012, 5), fair)
    kit.shoulder_fur(f, (0.30, 0.21, 0.15))
    kit.fur_hood(f, (0.30, 0.21, 0.15))
    for s in (-1, 1): f.put('head', kit.ball((s * 0.072, 1.785, -0.02), 0.030, 0.034, 0.018, 7, 4), (0.30, 0.21, 0.15))
    armour.dane_axe(f)
    return f, SQUAD


def conquistador():
    """Spanish horseman: morion, breastplate, striped sleeves, lance and a round shield on the saddle"""
    f = Figure(LANCER, 0.88)
    f.broadside = True
    mounts.horse(f, (0.24, 0.18, 0.15))
    mounts.saddle_cloth(f, kit.WHITE, NATION1, armour.GOLD, PLAIN)
    mounts.bridle(f, (0.56, 0.16, 0.12))
    p = mounts.rider(f)
    kit.body(p, (0.84, 0.64, 0.49), kit.WHITE, NATION1, shoes=kit.LEATHER, covered=True)
    armour.slashed_clothes(p)
    for side, s in (('R', -1), ('L', 1)):
        p.put('fore' + side, kit.tube((s * 0.24, 1.12, 0), (s * 0.25, 0.92, 0.01), 0.060, 0.044, 10, caps=False), STEEL)
        p.put('shin' + side, kit.tube((s * 0.11, 0.54, 0), (s * 0.11, 0.07, -0.01), 0.076, 0.056, 10, caps=False), kit.LEATHER)
    armour.plate_cuirass(p, tassets=False)
    kit.beard(p, (0.16, 0.10, 0.07))
    armour.morion(p)
    armour.long_spear(p, STEEL, 1.20, 0.60, tassel=NATION1)
    return f, RIDERS


def keshik():
    """Mongol guard: horse archer in lamellar with a plumed helmet"""
    f = Figure(MOUNTED_ARCHER, 0.86)
    f.broadside = True
    mounts.horse(f, mounts.CHESTNUT)
    mounts.saddle_cloth(f, kit.WHITE, NATION1, kit.WHITE, NATION2)
    mounts.bridle(f, armour.GOLD)
    p = mounts.rider(f)
    kit.body(p, (0.82, 0.62, 0.45), kit.WHITE, NATION1, shoes=kit.LEATHER)
    kit.trousers(p, (0.36, 0.26, 0.18))
    armour.lamellar(p, (0.46, 0.31, 0.20))
    armour.moustache(p, kit.BLACK)
    kit.crested_helmet(p, STEEL, kit.WHITE, NATION2)
    p.put('head', kit.tube((0, 1.50, -0.02), (0, 1.67, -0.012), 0.124, 0.120, 8, 0.92, caps=False), (0.46, 0.31, 0.20))
    kit.bow(p, kit.RECURVE_BOW, kit.DARK_WOOD)
    kit.arrow(p)
    kit.quiver(p, (0.52, 0.22, 0.14))
    return f, RIDERS


def camel_archer():
    """Arab archer on a one-humped camel"""
    f = Figure(CAMEL_ARCHER, 0.80)
    f.broadside = True
    mounts.camel(f)
    p = mounts.camel_rider(f)
    kit.body(p, (0.66, 0.46, 0.32), (0.94, 0.91, 0.83), shoes=kit.LEATHER)
    kit.trousers(p, (0.94, 0.91, 0.83))
    kit.tunic(p, (0.94, 0.91, 0.83), 0.30)
    kit.cloak(p, kit.WHITE, NATION1, 0.62)
    kit.belt(p, kit.WHITE, NATION2)
    kit.beard(p, kit.BLACK)
    p.put('head', kit.ball((0, 1.70, -0.012), 0.114, 0.095, 0.120, 8, 4), (0.96, 0.94, 0.88))
    p.put('head', kit.tube((0, 1.42, -0.07), (0, 1.70, -0.04), 0.150, 0.110, 7, 0.60, caps=False), (0.96, 0.94, 0.88))
    p.put('head', kit.tube((0, 1.695, -0.004), (0, 1.725, -0.006), 0.119, 0.117, 8, 1.04, caps=False), kit.WHITE, NATION1)
    kit.bow(p, kit.RECURVE_BOW, (0.62, 0.34, 0.16))
    kit.arrow(p)
    kit.quiver(p)
    return f, RIDERS


def mandekalu_cavalry():
    """Songhai heavy horse: quilted, patterned horse cloth, mail and turban helmet, long spear"""
    f = Figure(LANCER, 0.88)
    f.broadside = True
    mounts.horse(f, mounts.BAY)
    mounts.caparison_horse(f, (0.94, 0.88, 0.72), PLAIN, kit.WHITE, NATION1)
    for s in () if rigs.REALISTIC else (-1, 1):
        for i, (y, z) in enumerate(((0.62, -0.44), (0.62, -0.26), (0.78, -0.35), (0.62, 0.22), (0.62, 0.38), (0.78, 0.30))):
            f.put('body', kit.moved([kit.flat((-0.062, 0, 0), (0, -0.075, 0), (0.062, 0, 0)), kit.flat((-0.062, 0, 0), (0.062, 0, 0), (0, 0.075, 0))], kit.multiply(kit.translation((s * 0.345, y, z)), kit.rotation(0, 90 * s, 0))), kit.WHITE, NATION1 if i % 2 else NATION2)
    mounts.bridle(f, armour.GOLD, plume=kit.WHITE, plume_team=NATION2)
    p = mounts.rider(f)
    kit.body(p, (0.32, 0.20, 0.14), kit.WHITE, NATION1, shoes=kit.LEATHER)
    kit.trousers(p, kit.LINEN)
    armour.mail_shirt(p)
    kit.shoulder_wrap(p, kit.WHITE, NATION1, 0.02)
    kit.belt(p, armour.GOLD)
    armour.turban_helmet(p)
    armour.long_spear(p, STEEL, 1.16, 0.62, leaf=1.3)
    return f, RIDERS


def naresuans_elephant():
    """Siam: the commander fights from the neck with a long glaive, under a tiered parasol; signalman and steersman behind"""
    f = Figure(ELEPHANT, 0.84)
    f.broadside = True
    mounts.elephant(f, (0.42, 0.39, 0.38))
    mounts.caparison(f)
    skin = (0.66, 0.47, 0.32)
    f.put('body', kit.box((0, 1.90, -0.18), 0.66, 0.10, 0.70), armour.GOLD)
    for s in (-1, 1): f.put('body', kit.box((s * 0.33, 2.02, -0.18), 0.045, 0.20, 0.70), (0.62, 0.14, 0.12))
    driver = mounts.mahout(f)
    kit.body(driver, skin, (0.62, 0.14, 0.12))
    kit.kilt(driver, kit.WHITE, 0.26, 0.17, NATION1)
    kit.cropped_hair(driver)
    kit.headband(driver, kit.WHITE, NATION2)
    p = mounts.howdah_archer(f)
    kit.body(p, skin, kit.WHITE, NATION1)
    kit.trousers(p, kit.WHITE)
    armour.lamellar(p, (0.80, 0.58, 0.22))
    # Spired crown helmet
    p.put('head', kit.ball((0, 1.70, -0.004), 0.114, 0.095, 0.120, 8, 4), armour.GOLD)
    for y, r in ((1.76, 0.085), (1.82, 0.060), (1.88, 0.038)): p.put('head', kit.tube((0, y, -0.006), (0, y + 0.075, -0.006), r, r * 0.45, 7), armour.GOLD)
    # Ngao: a curved blade on a pole
    at = kit._in_right_hand((10, -50, 8))
    p.hold('foreR', kit.tube((0, -0.40, 0), (0, 0.98, 0), 0.019, 0.017, 6), (0.62, 0.14, 0.12), at=at)
    p.hold('foreR', kit.plate([(-0.02, 0.96), (0.03, 0.96), (0.075, 1.16), (0.055, 1.36), (-0.03, 1.46), (0.0, 1.20)], 0.018), STEEL, at=at)
    # Chattra
    f.put('body', kit.tube((0, 1.90, -0.60), (0, 3.30, -0.60), 0.022, 0.018, 5), armour.GOLD)
    for y, r, team in ((2.96, 0.46, NATION1), (3.12, 0.34, NATION2), (3.26, 0.22, NATION1)): f.put('body', kit.tube((0, y, -0.60), (0, y + 0.14, -0.60), r, r * 0.25, 10), kit.WHITE, team)
    f.put('body', kit.tube((0, 3.38, -0.60), (0, 3.54, -0.60), 0.035, 0.0, 5), armour.GOLD)
    return f, WHOLE


def galleass():
    """Heavy galley of Lepanto: high castles fore and aft, guns at the bow, lateen sails and one bank of great oars"""
    f = Figure(ship(rowlock=(0.36, 0.26), crew_at=(0, 0.42, 0.36), crew_size=0.40, sail_at=(0, 0.4, 0)), 1.08)
    f.broadside = True
    ships.hull(f, [(-1.24, 0.13, 0.18, 0.78), (-0.98, 0.27, -0.02, 0.62), (-0.50, 0.350, -0.11, 0.48), (0.45, 0.350, -0.11, 0.48), (0.92, 0.23, -0.05, 0.56), (1.18, 0.09, 0.06, 0.64)], (0.54, 0.34, 0.19))
    ships.prow(f, (0.46, 1.16), [(0.56, 1.36), (0.60, 1.58)], 0.045)
    # Round gun castle at the bow
    f.put('hull', kit.tube((0, 0.44, 0.84), (0, 0.74, 0.84), 0.245, 0.225, 10), (0.62, 0.43, 0.25))
    f.put('hull', kit.tube((0, 0.72, 0.84), (0, 0.79, 0.84), 0.250, 0.250, 10), kit.WHITE, NATION1)
    for a in (-52, 0, 52):
        out = (kit.sin(a * kit.pi / 180), kit.cos(a * kit.pi / 180))
        f.put('hull', kit.tube((out[0] * 0.18, 0.60, 0.84 + out[1] * 0.18), (out[0] * 0.38, 0.61, 0.84 + out[1] * 0.38), 0.040, 0.032, 6), kit.BRONZE)
    # Stern castle with a lantern
    f.put('hull', kit.box((0, 0.72, -0.98), 0.44, 0.30, 0.38), (0.62, 0.43, 0.25))
    f.put('hull', kit.box((0, 0.885, -0.98), 0.50, 0.05, 0.44), kit.WHITE, NATION2)
    for s in (-1, 1):
        for z in (-1.08, -0.90): f.put('hull', kit.box((s * 0.222, 0.74, z), 0.012, 0.10, 0.07), (0.14, 0.12, 0.12))
    f.put('hull', kit.tube((0, 0.90, -1.18), (0, 1.02, -1.18), 0.030, 0.045, 6), armour.GOLD)
    ships.oars(f, [-0.60 + 0.15 * i for i in range(8)], (0.38, 0.31), 0.56)
    for z, top, length, team in ((0.40, 1.32, 1.00, NATION1), (-0.16, 1.52, 1.20, NATION1), (-0.72, 1.24, 0.76, NATION2)):
        ships.mast(f, z, 0.42, top, 0.026)
        ships.lateen_sail(f, z, 0.86 if z > -0.5 else 1.0, top + 0.16, length, kit.WHITE if team == NATION2 else ships.CANVAS, team if team == NATION2 else PLAIN)
    # Cross-less device on the main sail: a band of the nation's colour
    props.standard(f, 'hull', (0, 0.90, -1.14), 1.62, 0.34)
    p = ships.leader(f, (0, 0.44, 0.40), 0.40)
    ships.sailor(p, cloth=STEEL, team=PLAIN, helmet=STEEL)
    armour.long_spear(p, STEEL, 0.8)
    for x, z in ((-0.14, 0.16), (0.14, 0.10), (-0.14, -0.40)): ships.deckhand(f, (x, 0.44, z), 0.38, helmet=STEEL)
    ships.steersman(f, (0, 0.92, -0.94), 0.38, cloth=kit.WHITE, team=NATION1)
    return f, WHOLE


def _gunners(f, west=True):
    for i, p in enumerate(mounts.crew(f)):
        if west:
            kit.body(p, (0.86, 0.66, 0.53), kit.WHITE, NATION1, shoes=kit.LEATHER)
            kit.trousers(p, (0.42, 0.36, 0.30))
            kit.tunic(p, kit.WHITE, 0.30, NATION1 if i else NATION2)
            kit.belt(p, kit.LEATHER)
            armour.kettle_hat(p) if i else armour.wool_hood(p)
        else:
            CULTURES['-EastAsia'].dress(p)
            armour.lamellar(p, (0.30, 0.30, 0.34))
            # Joseon felt hat with a round brim
            p.put('head', kit.tube((0, 1.700, 0), (0, 1.715, 0), 0.195, 0.190, 9), (0.16, 0.14, 0.15))
            p.put('head', kit.ball((0, 1.72, 0), 0.108, 0.105, 0.110, 7, 4), (0.16, 0.14, 0.15))
            p.put('head', kit.ball((0, 1.84, 0), 0.030, 0.040, 0.030, 5, 3), kit.WHITE, NATION2)


def trebuchet():
    f = Figure(TREBUCHET, 0.96)
    f.broadside = True
    mounts.trebuchet(f)
    _gunners(f)
    return f, WHOLE


def hwacha():
    """Korean rocket cart"""
    f = Figure(ROCKET_CART, 1.0)
    f.broadside = True
    mounts.rocket_cart(f)
    _gunners(f, west=False)
    return f, WHOLE


UNITS = {
    'Landsknecht': landsknecht, 'Longbowman': longbowman, 'Chu-Ko-Nu': chu_ko_nu, 'Samurai': samurai, 'Berserker': berserker, 'Conquistador': conquistador, 'Keshik': keshik,
    'Camel Archer': camel_archer, 'Mandekalu Cavalry': mandekalu_cavalry, "Naresuan's Elephant": naresuans_elephant, 'Galleass': galleass, 'Trebuchet': trebuchet, "Hwach'a": hwacha,
}
for _role in (longswordsman, pikeman, crossbowman, knight):
    for _culture in CULTURES:
        UNITS[_role.__name__.title() + _culture] = lambda role=_role, culture=_culture: role(culture)

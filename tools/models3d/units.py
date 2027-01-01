"""Every unit model. The key is the file name: Unit, Unit-Culture or Unit-Nation."""
import armour
import atomic
import classical
import commanders
import early
import industrial
import information
import kit
import later_life
import later_people
import life  # noqa: adds clips to the rigs
import medieval
import modern
import mounts
import props
import renaissance
import ships
from cultures import CULTURES, IRON, dress
from figure import NATION1, NATION2, PAIR, PLAIN, RIDERS, SINGLE, SQUAD, WHOLE, Figure
from rigs import ARCHER, BATTERING_RAM, CHARIOT, ELEPHANT, HUMANOID, MOUNTED_ARCHER, RIDER, SPEARMAN, ship


def warrior_generic():
    """Late Stone Age fighter: strips of hide, pelt, stone axe or studded club, painted hide shield"""
    f = Figure(HUMANOID)
    f.gear = 1.20
    kit.body(f, (0.76, 0.56, 0.42), shoes=kit.LEATHER)
    kit.short_hair(f, (0.24, 0.15, 0.09))
    kit.beard(f, (0.24, 0.15, 0.09))
    kit.belt(f, kit.LEATHER)
    _hide_and_stone(f, kit.STONE)
    return f, SQUAD


def warrior_egypt():
    """Old to Middle Kingdom foot soldier: linen kilt, bobbed hair, copper axe with a crescent blade, tall cowhide shield"""
    f = Figure(HUMANOID)
    f.gear = 1.20
    kit.body(f, (0.60, 0.40, 0.26))
    kit.kilt(f, kit.LINEN, 0.42, 0.20)
    kit.sash_panel(f, kit.WHITE, NATION1, 0.30)
    kit.belt(f, kit.WHITE, NATION1)
    kit.bobbed_hair(f, kit.BLACK)
    kit.headband(f, kit.WHITE, NATION2)
    kit.crescent_axe(f)
    kit.cowhide_shield(f)
    return f, SQUAD


def warrior_east_asia():
    """Shang-era foot soldier: hide armour over a robe, bronze helmet with a plume, dagger-axe (ge), framed hide shield"""
    f = Figure(HUMANOID)
    f.gear = 1.20
    kit.body(f, (0.86, 0.68, 0.52), kit.WHITE, NATION1, shoes=kit.BLACK)
    kit.kilt(f, kit.WHITE, 0.50, 0.22, NATION1)
    kit.scale_vest(f, kit.LEATHER, kit.BRONZE)
    kit.belt(f, kit.BLACK)
    kit.short_hair(f, kit.BLACK)
    kit.crested_helmet(f, kit.BRONZE, kit.WHITE, NATION2)
    kit.dagger_axe(f)
    kit.tall_shield(f)
    return f, SQUAD


# --- Roles. What tells them apart is in early.py.

def settler(culture):
    """A family on its way with all it has: pack frame and staff, a basket on the head, a yoke with jar and basket"""
    f = Figure(HUMANOID)
    k = early.who()
    f.gear = 1.15
    with early.as_woman(k == 1): dress(culture, f, 'settler')
    if k == 1:
        early.woman(f, culture)
    elif k == 2: early.shoulder_yoke(f)
    else:
        early.pack_frame(f)
        kit.staff(f, 1.84, hook=culture == '-Egypt')
    if k != 1: CULTURES[culture].hat(f, 'settler')
    return f, early.FAMILY


def worker(culture):
    """Two at it: one with the tool of the region, the other with a log or a spade"""
    f = Figure(HUMANOID)
    k = early.who()
    f.gear = 1.22
    dress(culture, f, 'worker')
    metal = {IRON: armour.STEEL, kit.DARK_WOOD: kit.STONE}.get(CULTURES[culture].tip, CULTURES[culture].tip)  # as far as the culture has any
    if culture not in early.WARM: early.apron(f)
    if k == 1:
        early.log_on_shoulder(f)
        early.big_axe(f, metal)
    elif k == 2:
        early.tool_belt(f)
        early.spade(f, metal)
    else:
        kit.waterskin(f)
        CULTURES[culture].tool(f)
    if k != 1: CULTURES[culture].hat(f, 'worker')
    return f, early.PARTY


def scout(culture):
    """Travels light, in the colours of the land: hide cape, scarf, satchel, spear, what was hunted on the way"""
    f = Figure(SPEARMAN)
    f.gear = 1.15
    dress(culture, f, 'scout')
    if culture not in early.WARM:
        early.scout_cape(f)
        early.scout_scarf(f)
    early.satchel(f)
    if early.who() != 1: early.hare(f)
    early.war_spear(f, CULTURES[culture].tip, 0.94, 0.66, pennon=None)
    CULTURES[culture].hat(f, 'scout')
    return f, PAIR


def archer(culture):
    """Bow of the region, a full quiver on the back, arrow in hand"""
    f = Figure(ARCHER)
    dress(culture, f, 'archer')
    early.bracers(f)
    early.war_bow(f, CULTURES[culture].bow, CULTURES[culture].bow_wood)
    early.war_arrow(f, CULTURES[culture].tip)
    early.full_quiver(f)
    CULTURES[culture].hat(f, 'archer')
    return f, SQUAD


def _hide_and_stone(f, metal):
    """Pelt, strips of hide, painted hide shield; axe, club and axe again"""
    early.pelt(f)
    early.hide_skirt(f)
    early.nation_cloth(f)
    early.war_paint(f)
    kit.headband(f, kit.WHITE, NATION2)
    early.big_club(f) if early.who() == 1 else early.big_axe(f, metal)
    early.shield(f)


def warrior(culture):
    """First fighters of a culture without a warrior of its own: everyday dress, the region's striking weapon and a shield"""
    f = Figure(HUMANOID)
    f.gear = 1.20
    dress(culture, f, 'warrior')
    if culture == '-Mesoamerica':
        kit.headband(f, kit.WHITE, NATION2)
        armour.macuahuitl(f)
        armour.feather_shield(f, 0.25)
    elif culture == '-Andes':
        kit.headband(f, (0.80, 0.30, 0.20))
        armour.star_mace(f)
        armour.square_shield(f)
    elif culture == '-NorthAmerica':
        armour.roach(f)
        armour.ball_club(f)
        kit.round_shield(f, 0.25)
    elif culture == '-Oceania':
        armour.leaf_wreath(f)
        kit.club(f)
    elif culture == '-SubSaharan':
        kit.headband(f, kit.WHITE, NATION2)
        armour.ball_club(f)
        armour.oval_shield(f)
    elif culture == '-SouthAsia':
        armour.turban(f, kit.WHITE, NATION2)
        armour.ball_club(f, IRON)
        kit.round_shield(f, 0.27)
    elif culture == '-NearEast':
        armour.cap_helmet(f, kit.COPPER)
        armour.ball_club(f, kit.STONE)
        kit.round_shield(f, 0.29)
    elif culture == '-Steppe':
        armour.pointed_fur_hat(f)
        early.big_axe(f, IRON)
        kit.round_shield(f, 0.25)
    elif culture == '-Mediterranean':
        _hide_and_stone(f, kit.BRONZE)
    else:  # Europe and its settlers
        CULTURES[culture].hat(f, 'scout')
        _hide_and_stone(f, kit.BRONZE)
    return f, SQUAD


def atlatlist():
    """Maya dart thrower"""
    f = Figure(HUMANOID)
    CULTURES['-Mesoamerica'].dress(f)
    kit.feather_band(f, kit.WHITE, NATION2)
    kit.atlatl(f)
    return f, SQUAD


def slinger():
    """Andean slinger: knee-length tunic (unku), headband, sling and a bag of stones"""
    f = Figure(HUMANOID)
    kit.body(f, (0.66, 0.44, 0.31), kit.WHITE, NATION1, shoes=kit.LEATHER)
    kit.tunic(f, kit.WHITE, 0.46, NATION1, trim=kit.WHITE, trim_team=NATION2)
    kit.belt(f, kit.WHITE, NATION2)
    kit.bobbed_hair(f, kit.BLACK)
    kit.headband(f, (0.80, 0.30, 0.20))
    kit.sling(f)
    return f, SQUAD


# --- Ancient spearmen

def _spear(f, head, length=1.02, leaf=1.0, tassel=NATION2): early.war_spear(f, head, length + 0.04, pennon=tassel)


def spearman(culture):
    """Bronze Age line infantry: spear, large shield and as much armour as the region wore"""
    f = Figure(SPEARMAN)
    f.gear = 1.12
    if culture == '-Egypt':
        # New Kingdom: striped headcloth, quilted linen, cowhide shield
        kit.body(f, (0.60, 0.40, 0.26), kit.LINEN)
        armour.linen_corslet(f, kit.LINEN)
        kit.kilt(f, kit.LINEN, 0.42, 0.20)
        kit.sash_panel(f, kit.WHITE, NATION1, 0.34)
        kit.belt(f, kit.WHITE, NATION1)
        armour.nemes(f)
        kit.cowhide_shield(f)
        _spear(f, kit.BRONZE, 0.92)
    elif culture == '-EastAsia':
        # Zhou: lamellar over a robe, crested bronze helmet, tasselled spear (mao)
        kit.body(f, (0.86, 0.68, 0.52), kit.WHITE, NATION1, shoes=kit.BLACK)
        kit.trousers(f, (0.62, 0.55, 0.44))
        kit.kilt(f, kit.WHITE, 0.44, 0.225, NATION1)
        kit.scale_vest(f, (0.42, 0.30, 0.22), kit.BRONZE)
        for y in (1.08, 1.17, 1.26): f.put('torso', kit.tube((0, y, 0.005), (0, y + 0.022, 0.006), 0.196, 0.200, 8, 0.76, caps=False), kit.BRONZE)
        kit.belt(f, kit.BLACK)
        kit.short_hair(f, kit.BLACK)
        kit.crested_helmet(f, kit.BRONZE, kit.WHITE, NATION2)
        kit.tall_shield(f)
        _spear(f, kit.BRONZE, 1.0, tassel=NATION2)
    elif culture == '-Mediterranean':
        # Early Italic and Punic: bronze helmet with a tall crest, breastplate of three discs and greaves over pale linen, cloak, round shield
        kit.body(f, (0.80, 0.60, 0.45), (0.92, 0.84, 0.68), shoes=kit.LEATHER)
        kit.tunic(f, (0.92, 0.84, 0.68), 0.40, trim=kit.WHITE, trim_team=NATION1)
        kit.cloak(f, kit.WHITE, NATION1, 0.62)
        kit.belt(f, kit.BRONZE)
        early.breastplate(f)
        kit.short_hair(f, (0.20, 0.13, 0.09))
        armour.comb_helmet(f)
        kit.round_shield(f, 0.35)
        _spear(f, kit.BRONZE)
    elif culture == '-Mesoamerica':
        # Quilted cotton, obsidian-edged lance, feathered shield
        kit.body(f, (0.66, 0.43, 0.29), shoes=kit.LEATHER)
        kit.loincloth(f, kit.WHITE, NATION2)
        armour.quilted_armour(f)
        kit.bobbed_hair(f, kit.BLACK)
        kit.feather_band(f, kit.WHITE, NATION2, 3)
        armour.feather_shield(f)
        armour.obsidian_lance(f)
    elif culture == '-SubSaharan':
        # Broad-bladed spear and a tall oval hide shield
        kit.body(f, (0.36, 0.23, 0.16))
        kit.kilt(f, (0.93, 0.88, 0.76), 0.40, 0.20)
        kit.shoulder_wrap(f, kit.WHITE, NATION1)
        kit.belt(f, kit.LEATHER)
        kit.cropped_hair(f)
        kit.headband(f, kit.WHITE, NATION2)
        armour.oval_shield(f)
        _spear(f, (0.42, 0.42, 0.45), 0.94, leaf=1.35)
    elif culture == '-NorthEurope':
        # La Tene: long oval shield, iron spear, bronze cap with a knob
        dress(culture, f, 'spearman')
        armour.moustache(f, (0.76, 0.54, 0.26))
        armour.cap_helmet(f)
        f.put('head', kit.ball((0, 1.815, -0.004), 0.024, 0.030, 0.024, 5, 3), kit.BRONZE)
        armour.oval_shield(f)
        _spear(f, IRON, 0.98)
    elif culture == '-NearEast':
        # Assyrian line: pointed helmet, scale armour, round shield
        dress(culture, f, 'spearman')
        kit.scale_vest(f, (0.60, 0.50, 0.36), kit.WHITE, NATION1)
        armour.conical_helmet(f, kit.BRONZE)
        kit.round_shield(f, 0.33)
        _spear(f, kit.BRONZE, 0.98)
    elif culture == '-Steppe':
        # Dismounted nomad: leather lamellar over the coat, small round shield
        dress(culture, f, 'spearman')
        kit.scale_vest(f, (0.44, 0.31, 0.21), armour.GOLD)
        armour.pointed_fur_hat(f)
        kit.round_shield(f, 0.27)
        _spear(f, IRON, 1.0, tassel=NATION2)
    elif culture == '-SouthAsia':
        # Mauryan foot: turban, bare chest, a long narrow hide shield
        dress(culture, f, 'spearman')
        armour.turban(f, kit.WHITE, NATION2)
        armour.moustache(f, kit.BLACK)
        kit.tall_shield(f)
        _spear(f, IRON, 0.98)
    elif culture == '-Andes':
        # Quilted cotton over the tunic, feathered cap, square shield
        kit.body(f, (0.66, 0.44, 0.31), kit.WHITE, NATION1, shoes=kit.LEATHER)
        kit.kilt(f, kit.WHITE, 0.46, 0.225, NATION1)
        armour.quilted_armour(f, (0.92, 0.86, 0.70), kit.WHITE, NATION2)
        kit.bobbed_hair(f, kit.BLACK)
        armour.wool_cap(f)
        armour.square_shield(f)
        _spear(f, kit.BRONZE, 0.94, tassel=NATION2)
    elif culture == '-EastEurope':
        # Early Slavic levy: long shirt, fur-edged cap, large round shield
        dress(culture, f, 'spearman')
        armour.fur_cap(f, kit.WHITE, NATION2)
        kit.round_shield(f, 0.34)
        _spear(f, IRON, 0.98)
    elif culture == '-Oceania':
        # No shields: a long hardwood spear and a helmet of woven fibre with a crest
        dress(culture, f, 'spearman')
        armour.fibre_helmet(f)
        _spear(f, kit.DARK_WOOD, 1.02, leaf=0.9)
    elif culture == '-America':
        dress(culture, f, 'spearman')
        armour.felt_hat(f)
        kit.round_shield(f, 0.32)
        _spear(f, IRON, 0.98)
    elif culture == '-NorthAmerica':
        # Armour of wooden slats, as worn before firearms, and a bark shield
        dress(culture, f, 'spearman')
        armour.slat_armour(f)
        armour.standing_feathers(f)
        armour.oval_shield(f, spine=False)
        _spear(f, kit.STONE, 0.94)
    else:
        # Early Mesopotamian phalanx: copper cap, cloak with metal discs, tower shield
        kit.body(f, (0.76, 0.56, 0.42), shoes=kit.LEATHER)
        kit.kilt(f, (0.90, 0.84, 0.70), 0.44, 0.22)
        kit.sash_panel(f, kit.WHITE, NATION1, 0.40)
        kit.belt(f, kit.LEATHER)
        kit.cloak(f, kit.HIDE, length=0.66)
        kit.beard(f, (0.20, 0.13, 0.09))
        armour.cap_helmet(f, kit.COPPER)
        armour.tower_shield(f)
        _spear(f, kit.COPPER)
    return f, SQUAD


def hoplite():
    """Archaic Greek: Corinthian helmet, bell cuirass, greaves, hoplon and dory"""
    f = Figure(SPEARMAN)
    kit.body(f, (0.80, 0.60, 0.45), kit.WHITE, NATION1, shoes=kit.LEATHER)
    kit.kilt(f, (0.93, 0.89, 0.80), 0.36, 0.20)
    armour.bronze_cuirass(f)
    armour.greaves(f)
    armour.corinthian_helmet(f)
    armour.hoplon(f)
    armour.long_spear(f, (0.50, 0.50, 0.54), 1.06, butt=kit.BRONZE)
    return f, SQUAD


def persian_immortal():
    """Royal guard as on the glazed bricks of Susa: patterned robe, felt tiara, spear with a silver pomegranate, bow on the back"""
    f = Figure(SPEARMAN)
    kit.body(f, (0.72, 0.50, 0.35), (0.93, 0.74, 0.32), shoes=(0.62, 0.40, 0.20))
    armour.long_robe(f, (0.93, 0.74, 0.32), trim=kit.WHITE, trim_team=NATION1, dots=(0.96, 0.92, 0.80))
    kit.belt(f, kit.WHITE, NATION2)
    armour.square_beard(f)
    kit.short_hair(f, kit.BLACK)
    armour.soft_tiara(f)
    armour.back_quiver_and_bow(f)
    armour.wicker_shield(f)
    armour.long_spear(f, (0.60, 0.60, 0.64), 0.98, butt=armour.SILVER)
    return f, SQUAD


def pictish_warrior():
    """Bare-chested and painted blue, with a small square shield"""
    f = Figure(SPEARMAN)
    kit.body(f, (0.88, 0.68, 0.55), shoes=kit.LEATHER)
    armour.warpaint(f)
    kit.kilt(f, kit.WHITE, 0.32, 0.20, NATION1)
    kit.belt(f, kit.LEATHER)
    red = (0.66, 0.26, 0.10)
    armour.wild_hair(f, red)
    kit.beard(f, red)
    armour.square_shield(f)
    armour.long_spear(f, (0.45, 0.45, 0.48), 0.90)
    return f, SQUAD


def marauder():
    """Barbarian raider: pelts, a skull on the belt, a hacked shield"""
    f = Figure(SPEARMAN)
    kit.body(f, (0.72, 0.52, 0.40), shoes=kit.FUR)
    kit.kilt(f, (0.40, 0.30, 0.22), 0.42, 0.22)
    kit.shoulder_fur(f, (0.24, 0.19, 0.16))
    kit.belt(f, kit.WHITE, NATION1)
    armour.skull_trophy(f)
    kit.beard(f, (0.16, 0.10, 0.07))
    kit.fur_hood(f, (0.24, 0.19, 0.16))
    armour.ragged_shield(f)
    armour.long_spear(f, (0.36, 0.34, 0.35), 0.92, leaf=1.2)
    return f, SQUAD


# --- Warriors and archers of their own

def maori_warrior():
    """Taiaha held across the body, flax skirt, facial tattoo; no shield"""
    f = Figure(HUMANOID)
    kit.body(f, (0.60, 0.40, 0.27))
    armour.flax_skirt(f)
    armour.hair_with_feathers(f)
    armour.moko(f)
    f.put('torso', kit.box((0, 1.33, 0.150), 0.030, 0.085, 0.018), armour.JADE)
    kit.shoulder_wrap(f, kit.WHITE, NATION1)
    armour.taiaha(f)
    return f, SQUAD


def jaguar():
    """Aztec jaguar warrior in a full suit, with macuahuitl and feathered shield"""
    f = Figure(HUMANOID)
    kit.body(f, (0.66, 0.43, 0.29), (0.90, 0.64, 0.24), shoes=kit.LEATHER, covered=True)
    armour.jaguar_suit(f)
    kit.sash_panel(f, kit.WHITE, NATION2, 0.34)
    kit.belt(f, kit.WHITE, NATION1)
    armour.feather_shield(f, 0.25)
    armour.macuahuitl(f)
    return f, SQUAD


def brute():
    """Barbarian with a studded club"""
    f = Figure(HUMANOID)
    kit.body(f, (0.70, 0.50, 0.38), shoes=kit.FUR)
    kit.kilt(f, (0.36, 0.27, 0.20), 0.40, 0.23)
    kit.belt(f, kit.WHITE, NATION1)
    kit.shoulder_fur(f, (0.28, 0.22, 0.18))
    armour.wild_hair(f, (0.16, 0.11, 0.08))
    kit.beard(f, (0.16, 0.11, 0.08))
    kit.headband(f, kit.WHITE, NATION1)
    for y in (1.02, 0.98): f.put('foreL', kit.tube((0.245, y, 0), (0.247, y - 0.022, 0), 0.050, 0.049, 6, caps=False), kit.LEATHER)
    armour.great_club(f)
    return f, SQUAD


def skirmisher():
    """Barbarian archer in a wolf's pelt"""
    f = Figure(ARCHER)
    kit.body(f, (0.72, 0.52, 0.40), shoes=kit.FUR)
    kit.tunic(f, (0.42, 0.33, 0.25), 0.36, trim=kit.WHITE, trim_team=NATION1)
    kit.belt(f, kit.WHITE, NATION1)
    grey = (0.40, 0.38, 0.37)
    kit.fur_hood(f, grey)
    for s in (-1, 1): f.put('head', kit.tube((s * 0.07, 1.75, -0.03), (s * 0.085, 1.85, -0.04), 0.036, 0.0, 4), grey)
    f.put('torso', kit.ball((0, 1.22, -0.125), 0.16, 0.26, 0.055, 7, 4), grey)
    kit.bow(f, kit.SELF_BOW, kit.DARK_WOOD)
    kit.arrow(f)
    return f, SQUAD


def bowman():
    """Babylonian archer: pointed helmet, curled beard, fringed robe, composite bow"""
    f = Figure(ARCHER)
    kit.body(f, (0.70, 0.49, 0.34), kit.WHITE, NATION1, shoes=kit.LEATHER)
    armour.fringed_wrap(f, kit.WHITE)
    kit.belt(f, kit.WHITE, NATION2)
    kit.bobbed_hair(f, kit.BLACK)
    armour.square_beard(f)
    armour.conical_helmet(f, kit.BRONZE, flaps=False)
    kit.bow(f, kit.ANGULAR_BOW, kit.DARK_WOOD)
    kit.arrow(f)
    kit.quiver(f)
    return f, SQUAD


# --- Mounted and wheeled

def chariot_archer():
    """Bronze Age light chariot: driver and archer behind two horses"""
    f = Figure(CHARIOT, 0.88)
    f.broadside = True
    mounts.chariot(f)
    mounts.team(f)
    mounts.reins(f)
    driver = mounts.chariot_driver(f)
    kit.body(driver, (0.76, 0.56, 0.42), (0.88, 0.80, 0.64))
    kit.tunic(driver, (0.88, 0.80, 0.64), 0.36)
    kit.short_hair(driver, (0.20, 0.13, 0.09))
    archer = mounts.chariot_archer(f)
    kit.body(archer, (0.76, 0.56, 0.42), kit.WHITE, NATION1)
    kit.tunic(archer, kit.WHITE, 0.36, NATION1)
    armour.cap_helmet(archer)
    kit.beard(archer, (0.20, 0.13, 0.09))
    kit.bow(archer, kit.RECURVE_BOW)
    kit.arrow(archer)
    return f, WHOLE


def war_chariot():
    """New Kingdom Egyptian: six-spoked wheels, plumed horses under striped cloths, an archer in the blue war crown"""
    f = Figure(CHARIOT, 0.88)
    f.broadside = True
    mounts.chariot(f, armour.GOLD, (0.86, 0.66, 0.36), front_height=0.48)
    mounts.team(f, (mounts.GREY, (0.90, 0.88, 0.84)), cloth=(kit.WHITE, NATION1, kit.WHITE, NATION2), plume=kit.WHITE, plume_team=NATION2, leather=armour.GOLD)
    mounts.reins(f)
    brown = (0.60, 0.40, 0.26)
    driver = mounts.chariot_driver(f)
    kit.body(driver, brown)
    kit.kilt(driver, kit.LINEN, 0.40, 0.20)
    kit.bobbed_hair(driver, kit.BLACK)
    archer = mounts.chariot_archer(f)
    kit.body(archer, brown, kit.LINEN)
    armour.linen_corslet(archer, kit.LINEN)
    kit.kilt(archer, kit.LINEN, 0.40, 0.20)
    kit.blue_crown(archer)
    archer.put('head', kit.tube((0, 1.670, 0.0), (0, 1.695, -0.002), 0.122, 0.121, 8, 1.03, caps=False), armour.GOLD)
    kit.bow(archer, kit.ANGULAR_BOW, kit.DARK_WOOD)
    kit.arrow(archer)
    # Bow case on the side of the car
    for s in (-1, 1): f.put('car', kit.moved(kit.tube((0, -0.2, 0), (0, 0.24, 0), 0.05, 0.07, 5), kit.multiply(kit.translation((s * 0.46, 0.76, -0.62)), kit.rotation(-38, 0, 0))), armour.GOLD)
    return f, WHOLE


def horse_archer():
    """Hun: sturdy steppe horse, pointed fur-trimmed hat, caftan, asymmetrical bow and a quiver at the hip"""
    f = Figure(MOUNTED_ARCHER, 0.86)
    f.broadside = True
    mounts.horse(f, mounts.DUN)
    mounts.saddle_cloth(f, kit.WHITE, NATION1, kit.WHITE, NATION2)
    mounts.bridle(f)
    p = mounts.rider(f)
    kit.body(p, (0.80, 0.60, 0.44), kit.WHITE, NATION1, shoes=kit.LEATHER)
    kit.trousers(p, (0.42, 0.30, 0.20))
    armour.caftan(p)
    kit.belt(p, armour.GOLD)
    kit.short_hair(p, kit.BLACK)
    armour.moustache(p, kit.BLACK)
    armour.pointed_fur_hat(p)
    kit.bow(p, [(0, 0.04), (0.18, 0.12), (0.42, 0.04), (0.54, -0.10), (0.64, -0.07)], kit.DARK_WOOD)
    kit.arrow(p)
    p.put('hips', kit.moved(kit.tube((0, -0.26, 0), (0, 0.18, 0), 0.055, 0.075, 6), kit.multiply(kit.translation((-0.24, 0.96, -0.10)), kit.rotation(-34, 0, 0))), kit.LEATHER)
    for dz in (-0.03, 0.02): p.put('hips', kit.box((-0.24, 1.16, -0.23 + dz), 0.030, 0.12, 0.014), kit.WHITE, NATION1)
    return f, RIDERS


def war_elephant():
    """Indian war elephant under a caparison: mahout on the neck, archer in the howdah"""
    f = Figure(ELEPHANT, 0.86)
    f.broadside = True
    mounts.elephant(f)
    mounts.caparison(f)
    mounts.howdah(f)
    brown = (0.50, 0.33, 0.22)
    m = mounts.mahout(f)
    kit.body(m, brown)
    kit.loincloth(m, kit.LINEN)
    armour.turban(m, kit.LINEN, PLAIN)
    p = mounts.howdah_archer(f)
    kit.body(p, brown, kit.WHITE, NATION1)
    kit.tunic(p, kit.WHITE, 0.20, NATION1)
    armour.turban(p, kit.WHITE, NATION2)
    armour.moustache(p, kit.BLACK)
    kit.bow(p, kit.LONG_BOW)
    kit.arrow(p)
    return f, WHOLE


def battering_ram():
    """Hunnic: iron-headed log under a roof of raw hides"""
    f = Figure(BATTERING_RAM, 1.0)
    f.broadside = True
    mounts.ram_shed(f)
    for i, p in enumerate(mounts.pushers(f)):
        kit.body(p, (0.80, 0.60, 0.44), shoes=kit.LEATHER)
        kit.trousers(p, (0.42, 0.30, 0.20))
        kit.tunic(p, (0.62, 0.46, 0.30) if i else (0.46, 0.34, 0.24), 0.24)
        kit.belt(p, kit.WHITE, NATION2)
        armour.pointed_fur_hat(p)
    return f, WHOLE


# --- Ships

def work_boats():
    """Fishing boat: one man casts, one steers, the net and the catch amidships"""
    f = Figure(ship(rowlock=(0.24, 0.17), crew_at=(0, 0.10, 0.42), crew_size=0.52, sail_at=(0, 0.2, 0)), 1.08)
    f.broadside = True
    ships.hull(f, [(-0.92, 0.05, 0.12, 0.34), (-0.70, 0.17, -0.04, 0.26), (-0.30, 0.27, -0.10, 0.20), (0.25, 0.27, -0.10, 0.20), (0.68, 0.16, -0.04, 0.27), (0.92, 0.03, 0.12, 0.38)], deck_drop=0.11, band_height=0.05)
    ships.prow(f, (0.05, 0.86), [(0.34, 0.95), (0.46, 0.96)], 0.03)
    ships.eyes(f, 0.115, 0.20, 0.76, 28, 0.042)
    ships.oars(f, [-0.12], (0.24, 0.19), 0.42)
    ships.mast(f, -0.16, 0.08, 1.02, 0.024)
    ships.square_sail(f, -0.12, 0.42, 0.94, 0.62, stripes=1, belly=0.10)
    ships.rigging(f, -0.16, 1.0, [(0, 0.40, 0.90), (0, 0.32, -0.90)])
    # Catch, nets and baskets
    for x, z in ((-0.10, 0.12), (0.10, 0.06)):
        f.put('hull', kit.tube((x, 0.09, z), (x, 0.20, z), 0.075, 0.095, 7), armour.WICKER)
        f.put('hull', kit.ball((x, 0.20, z), 0.080, 0.035, 0.080, 6, 3), (0.62, 0.72, 0.78))
    f.put('hull', kit.ball((0.02, 0.13, -0.40), 0.15, 0.06, 0.13, 7, 3), (0.66, 0.60, 0.44))
    p = ships.leader(f, (0, 0.09, 0.44), 0.52)
    ships.sailor(p, cloth=kit.WHITE, team=NATION1, helmet=None)
    kit.straw_hat(p, 0.175, 0.10)
    x, y, z = kit.HAND_R
    p.hold('foreR', kit.tube((x, y - 0.1, z), (x - 0.10, y + 0.62, z + 0.62), 0.018, 0.012, 4), kit.WOOD)
    p.hold('foreR', kit.tube((x - 0.10, y + 0.62, z + 0.62), (x - 0.10, y - 0.55, z + 0.78), 0.005, 0.005, 3), (0.9, 0.9, 0.85))
    ships.steersman(f, (0, 0.10, -0.66), 0.48, cloth=kit.LINEN, team=PLAIN)
    ships.steering_oars(f, 0.13, 0.20, -0.72, both=False)
    props.standard(f, 'hull', (0, 0.34, -0.86), 0.82, 0.18)
    return f, WHOLE


def galley():
    """Barbarian raider: one bank of oars, open deck, a patched dark sail and shields on the rail"""
    f = Figure(ship(rowlock=(0.27, 0.20), crew_at=(0, 0.13, 0.74), crew_size=0.44, sail_at=(0, 0.3, 0)), 1.03)
    f.broadside = True
    dark = (0.36, 0.26, 0.18)
    ships.hull(f, [(-1.16, 0.04, 0.20, 0.44), (-0.86, 0.19, -0.02, 0.31), (-0.35, 0.29, -0.10, 0.25), (0.35, 0.29, -0.10, 0.25), (0.86, 0.17, -0.03, 0.31), (1.16, 0.03, 0.18, 0.44)], dark, dark, PLAIN, deck_drop=0.12)
    ships.prow(f, (0.12, 1.10), [(0.46, 1.20), (0.68, 1.14), (0.74, 1.24)], 0.04)
    ships.prow(f, (0.14, -1.10), [(0.48, -1.20), (0.66, -1.10)], 0.04)
    f.put('hull', kit.ball((0, 0.75, 1.25), 0.05, 0.05, 0.075, 6, 3), (0.86, 0.82, 0.72))
    ships.shields(f, [-0.58, -0.36, -0.14, 0.08, 0.30, 0.52], 0.305, 0.24)
    ships.oars(f, [-0.56, -0.33, -0.10, 0.13, 0.36, 0.59], (0.27, 0.18), 0.48)
    ships.rowers(f, [-0.42, 0.42], 0.13, 0.02, 0.36, cloth=(0.34, 0.26, 0.20), team=PLAIN)
    ships.mast(f, 0.0, 0.1, 1.28)
    ships.square_sail(f, 0.04, 0.56, 1.18, 0.92, (0.52, 0.42, 0.34), stripes=1)
    f.put('sail', ([kit.flat((-0.36, 0.72, 0.16), (-0.22, 0.70, 0.19), (-0.24, 0.88, 0.20))]), (0.70, 0.60, 0.46))
    ships.rigging(f, 0.0, 1.26, [(0, 0.52, 1.14), (0, 0.48, -1.12)])
    p = ships.leader(f, (0, 0.18, 0.76), 0.44)
    ships.sailor(p, cloth=(0.30, 0.23, 0.18), team=PLAIN)
    kit.shoulder_fur(p, (0.24, 0.19, 0.16))
    armour.great_club(p)
    ships.steersman(f, (0, 0.20, -0.82), 0.42, cloth=(0.34, 0.26, 0.20), team=PLAIN)
    ships.steering_oars(f, 0.17, 0.28, -0.88)
    props.standard(f, 'hull', (0, 0.44, -0.98), 1.06, 0.22)
    return f, WHOLE


def trireme():
    """Greek pattern: long and narrow, three rows of oars, an outrigger for the uppermost, rowers under a narrow deck, ram, eyes, curled stern, two masts"""
    f = Figure(ship(rowlock=(0.27, 0.22), crew_at=(0, 0.535, 0.62), crew_size=0.36, sail_at=(0, 0.4, 0)), 0.96)
    f.broadside = True
    early.trireme_hull(f)
    early.trireme_deck(f)
    early.trireme_oars(f)
    early.trireme_ends(f)
    early.trireme_shields(f)
    ships.mast(f, 0.06, 0.3, 1.52, 0.030)
    ships.square_sail(f, 0.10, 0.84, 1.40, 1.02, stripes=2, belly=0.18)
    ships.mast(f, 0.84, 0.4, 1.10, 0.020)
    ships.square_sail(f, 0.87, 0.78, 1.04, 0.44, color=kit.WHITE, team=NATION1, belly=0.09)
    ships.rigging(f, 0.06, 1.50, [(0, 0.66, 1.34), (0, 0.90, -1.30), (-0.30, 0.40, -0.10), (0.30, 0.40, -0.10)])
    p = ships.leader(f, (0, 0.535, 0.62), 0.36)
    ships.sailor(p, cloth=kit.BRONZE, team=PLAIN, helmet=kit.BRONZE)
    armour.long_spear(p, kit.BRONZE, 0.80)
    kit.round_shield(p, 0.34)
    for z in (0.36, -0.30, -0.58): ships.deckhand(f, (0, 0.535, z), 0.35, cloth=kit.WHITE, team=NATION1)
    ships.steersman(f, (0, 0.50, -0.98), 0.35, cloth=kit.LINEN, team=PLAIN)
    ships.steering_oars(f, 0.17, 0.40, -1.00)
    props.standard(f, 'hull', (0, 0.62, -1.14), 1.30, 0.26)
    return f, WHOLE


def quinquereme():
    """Carthaginian: broader and taller than a trireme, shields along the rail, a fighting tower and marines, horse-head stern post"""
    f = Figure(ship(rowlock=(0.36, 0.26), crew_at=(0, 0.44, 0.52), crew_size=0.42, sail_at=(0, 0.5, 0)), 1.05)
    f.broadside = True
    ships.hull(f, [(-1.24, 0.08, 0.16, 0.60), (-0.96, 0.25, -0.02, 0.51), (-0.50, 0.345, -0.11, 0.47), (0.45, 0.345, -0.11, 0.47), (0.94, 0.20, -0.05, 0.50), (1.22, 0.05, -0.04, 0.56)], (0.44, 0.29, 0.17))
    for s in (-1, 1): f.put('hull', kit.box((s * 0.37, 0.33, -0.02), 0.08, 0.13, 1.30), kit.DARK_WOOD)
    ships.ram(f, 1.22, 0.0, 0.26)
    ships.prow(f, (0.36, 1.19), [(0.62, 1.26), (0.76, 1.22)], 0.045)
    ships.prow(f, (0.40, -1.18), [(0.74, -1.30), (0.96, -1.22), (1.02, -1.08)], 0.05, tip=kit.WHITE, tip_team=NATION2)
    ships.eyes(f, 0.150, 0.31, 1.06, 28, 0.065)
    ships.shields(f, [-0.60, -0.40, -0.20, 0.0, 0.20, 0.40, 0.60], 0.375, 0.475, 0.082)
    along = [-0.60 + 0.15 * i for i in range(9)]
    ships.oars(f, along, (0.40, 0.30), 0.50)
    ships.oars(f, [z + 0.075 for z in along[:-1]], (0.36, 0.17), 0.44)
    ships.mast(f, -0.10, 0.4, 1.44, 0.032)
    ships.square_sail(f, -0.06, 0.78, 1.34, 1.08, stripes=1)
    ships.rigging(f, -0.10, 1.42, [(0, 0.70, 1.20), (0, 0.78, -1.24)])
    # Tower on the foredeck
    f.put('hull', kit.box((0, 0.58, 0.80), 0.30, 0.28, 0.26), (0.62, 0.45, 0.28))
    f.put('hull', kit.box((0, 0.70, 0.80), 0.34, 0.05, 0.30), kit.WHITE, NATION1)
    for x in (-0.14, 0.0, 0.14): f.put('hull', kit.box((x, 0.77, 0.93), 0.07, 0.09, 0.03), (0.62, 0.45, 0.28))
    p = ships.leader(f, (0, 0.43, 0.46), 0.42)
    ships.sailor(p, cloth=kit.BRONZE, team=PLAIN, helmet=kit.BRONZE)
    armour.long_spear(p, kit.BRONZE, 0.80)
    kit.round_shield(p, 0.30)
    for x, z in ((-0.12, 0.20), (0.13, 0.12), (-0.10, -0.42)): ships.deckhand(f, (x, 0.43, z), 0.40, cloth=kit.WHITE, team=NATION1, helmet=kit.BRONZE)
    ships.steersman(f, (0, 0.46, -0.90), 0.40, cloth=kit.LINEN, team=PLAIN)
    ships.steering_oars(f, 0.23, 0.44, -0.98)
    props.standard(f, 'hull', (0, 0.58, -1.06), 1.18, 0.26)
    return f, WHOLE


def dromon():
    """Byzantine: two lateen sails, a wooden castle, and the siphon for Greek fire at the bow"""
    f = Figure(ship(rowlock=(0.31, 0.24), crew_at=(0, 0.38, 0.78), crew_size=0.42, sail_at=(0, 0.4, 0)), 1.05)
    f.broadside = True
    ships.hull(f, [(-1.22, 0.07, 0.20, 0.62), (-0.94, 0.22, -0.02, 0.48), (-0.50, 0.305, -0.10, 0.41), (0.45, 0.305, -0.10, 0.41), (0.92, 0.18, -0.05, 0.45), (1.22, 0.04, 0.10, 0.56)], (0.50, 0.31, 0.18))
    ships.prow(f, (0.40, -1.16), [(0.72, -1.30), (0.92, -1.26), (0.98, -1.14)], 0.045)
    ships.prow(f, (0.30, 1.18), [(0.58, 1.28), (0.60, 1.50)], 0.040)
    ships.eyes(f, 0.13, 0.30, 1.04, 28, 0.050)
    ships.shields(f, [-0.60, -0.40, -0.20, 0.0, 0.20, 0.40, 0.60], 0.325, 0.42)
    along = [-0.60 + 0.15 * i for i in range(9)]
    ships.oars(f, along, (0.31, 0.29), 0.48)
    ships.oars(f, [z + 0.075 for z in along[:-1]], (0.29, 0.16), 0.44)
    for z, top, length in ((0.34, 1.26, 1.10), (-0.52, 1.10, 0.86)):
        ships.mast(f, z, 0.35, top)
        ships.lateen_sail(f, z, 0.66 if z > 0 else 0.68, top + 0.16, length, kit.WHITE, NATION1 if z > 0 else NATION2)
    # Castle amidships and the bronze siphon with its flame
    f.put('hull', kit.box((0, 0.50, -0.10), 0.36, 0.24, 0.30), (0.62, 0.45, 0.28))
    f.put('hull', kit.box((0, 0.62, -0.10), 0.40, 0.05, 0.34), kit.WHITE, NATION2)
    f.put('hull', kit.tube((0, 0.52, 0.94), (0, 0.60, 1.24), 0.050, 0.036, 6), kit.BRONZE)
    f.put('hull', kit.tube((0, 0.60, 1.24), (0, 0.61, 1.31), 0.052, 0.060, 6), kit.BRONZE)
    p = ships.leader(f, (0, 0.38, 0.76), 0.42)
    ships.sailor(p, cloth=armour.SILVER, team=PLAIN, helmet=armour.SILVER)
    kit.bow(p, kit.RECURVE_BOW)
    ships.deckhand(f, (0.0, 0.63, -0.10), 0.38, cloth=kit.WHITE, team=NATION1, helmet=armour.SILVER)
    ships.steersman(f, (0, 0.45, -0.90), 0.40, cloth=kit.LINEN, team=PLAIN)
    ships.steering_oars(f, 0.21, 0.42, -0.96)
    props.standard(f, 'hull', (0, 0.56, -1.06), 1.14, 0.24)
    return f, WHOLE


# --- Great people and clergy. They belong to no era; the everyday dress of their culture suits the first ones best.

def great_artist(culture):
    f = Figure(HUMANOID)
    CULTURES[culture].dress(f)
    if culture != '-EastAsia': props.beret(f)  # hides the topknot
    props.palette_and_brush(f)
    return f, SINGLE


def great_scientist(culture):
    """Astronomer with an armillary sphere and a scroll"""
    f = Figure(HUMANOID)
    CULTURES[culture].dress(f)
    kit.cloak(f, kit.WHITE, NATION2, 0.86)
    kit.headband(f, armour.GOLD)
    props.armillary_sphere(f)
    props.open_scroll(f)
    return f, SINGLE


def great_merchant(culture):
    f = Figure(HUMANOID)
    CULTURES[culture].dress(f)
    CULTURES[culture].hat(f, 'settler')
    props.bales(f)
    props.scales(f)
    props.money_bag(f)
    return f, SINGLE


def great_engineer(culture):
    f = Figure(HUMANOID)
    CULTURES[culture].dress(f)
    props.leather_apron(f)
    kit.headband(f, kit.WHITE, NATION2)
    props.set_square(f)
    props.rolled_plans(f)
    return f, SINGLE


def missionary(culture):
    """Carries the word: undyed mantle over local dress, book and ringed staff"""
    f = Figure(HUMANOID)
    CULTURES[culture].dress(f)
    kit.cloak(f, (0.93, 0.90, 0.83), length=0.94)
    props.ring_staff(f)
    props.book(f, kit.WHITE, NATION1)
    return f, SINGLE


def great_prophet():
    """Of no particular faith: long white robe, white beard, a disc of rays behind the head"""
    f = Figure(HUMANOID)
    kit.body(f, (0.70, 0.49, 0.35), (0.95, 0.93, 0.87), shoes=kit.LEATHER)
    armour.long_robe(f, (0.95, 0.93, 0.87), trim=armour.GOLD, trim_team=PLAIN)
    kit.shoulder_wrap(f, kit.WHITE, NATION1, 0.02)
    kit.belt(f, kit.WHITE, NATION2)
    props.white_beard(f)
    props.sun_disc(f)
    kit.staff(f, 1.85, hook=True)
    return f, SINGLE


def inquisitor():
    """Dark hooded robe, torch and book"""
    f = Figure(HUMANOID)
    dark = (0.20, 0.18, 0.20)
    kit.body(f, (0.84, 0.65, 0.52), dark, shoes=kit.BLACK)
    armour.long_robe(f, dark, trim=kit.WHITE, trim_team=NATION1)
    kit.belt(f, (0.86, 0.80, 0.66))
    props.long_hood(f, dark)
    props.torch(f)
    props.book(f, (0.48, 0.12, 0.12))
    return f, SINGLE


def great_general():
    """Commander on a caparisoned grey, with cuirass, cloak, crested helmet and his standard behind him"""
    f = Figure(RIDER, 1.0)
    f.broadside = True
    mounts.horse(f, mounts.GREY, (0.90, 0.88, 0.84))
    mounts.saddle_cloth(f, kit.WHITE, NATION1, armour.GOLD, PLAIN)
    mounts.bridle(f, armour.GOLD, plume=kit.WHITE, plume_team=NATION2)
    p = mounts.rider(f)
    kit.body(p, (0.80, 0.60, 0.45), kit.WHITE, NATION1, shoes=kit.LEATHER)
    armour.bronze_cuirass(p, armour.GOLD)
    armour.greaves(p, armour.GOLD)
    kit.cloak(p, kit.WHITE, NATION1, 0.72)
    armour.cap_helmet(p, armour.GOLD)
    armour._crest(p, kit.WHITE, NATION2)
    props.straight_sword(p)
    props.standard(f, 'body', (0.20, 0.95, -0.42), 2.45)
    return f, WHOLE


def khan():
    """Mongol: steppe horse, lamellar over a silk-trimmed deel, gilt helmet with a horsehair plume, sabre, horsetail standard"""
    f = Figure(RIDER, 1.0)
    f.broadside = True
    mounts.horse(f, mounts.CHESTNUT)
    mounts.saddle_cloth(f, kit.WHITE, NATION1, kit.WHITE, NATION2)
    mounts.bridle(f, armour.GOLD)
    p = mounts.rider(f)
    kit.body(p, (0.82, 0.62, 0.45), kit.WHITE, NATION1, shoes=kit.LEATHER)
    kit.trousers(p, (0.42, 0.30, 0.20))
    armour.caftan(p)
    kit.scale_vest(p, (0.50, 0.36, 0.24), armour.GOLD)
    kit.belt(p, armour.GOLD)
    kit.short_hair(p, kit.BLACK)
    armour.moustache(p, kit.BLACK)
    kit.beard(p, kit.BLACK)
    kit.crested_helmet(p, armour.GOLD, kit.WHITE, NATION2)
    p.put('head', kit.tube((0, 1.665, -0.004), (0, 1.720, -0.006), 0.130, 0.126, 8, 1.04), kit.FUR)
    props.curved_sabre(p)
    # Tug: a standard of black horsetails under a trident
    f.put('body', kit.tube((0.20, 0.95, -0.42), (0.20, 2.45, -0.42), 0.018, 0.014, 5), kit.DARK_WOOD)
    for i in range(5):
        a = 2 * kit.pi * i / 5
        x, z = 0.20 + 0.07 * kit.cos(a), -0.42 + 0.07 * kit.sin(a)
        f.put('body', kit.tube((0.20 + 0.04 * kit.cos(a), 2.32, -0.42 + 0.04 * kit.sin(a)), (x, 1.98, z), 0.036, 0.010, 4), kit.BLACK)
    f.put('body', kit.tube((0.20, 2.30, -0.42), (0.20, 2.35, -0.42), 0.095, 0.080, 7), armour.GOLD)
    for dz in (-0.07, 0.0, 0.07): f.put('body', kit.tube((0.20, 2.38, -0.42 + dz * 0.4), (0.20, 2.58, -0.42 + dz), 0.014, 0.0, 4), armour.GOLD)
    return f, WHOLE


def great_admiral():
    """Flagship: canopy on the stern, great banner, sail in the nation's colours, the admiral at the bow"""
    f = Figure(ship(rowlock=(0.32, 0.25), crew_at=(0, 0.40, 0.72), crew_size=0.48, sail_at=(0, 0.4, 0)), 1.06)
    f.broadside = True
    ships.hull(f, [(-1.24, 0.08, 0.18, 0.62), (-0.94, 0.23, -0.02, 0.50), (-0.50, 0.315, -0.10, 0.43), (0.45, 0.315, -0.10, 0.43), (0.92, 0.18, -0.05, 0.46), (1.22, 0.05, 0.02, 0.56)], (0.46, 0.27, 0.15), armour.GOLD, PLAIN)
    ships.prow(f, (0.34, 1.18), [(0.64, 1.28), (0.84, 1.24)], 0.045, armour.GOLD)
    ships.prow(f, (0.42, -1.18), [(0.80, -1.30), (0.98, -1.20)], 0.050, armour.GOLD)
    ships.eyes(f, 0.13, 0.30, 1.04, 28, 0.055)
    ships.oars(f, [-0.60 + 0.15 * i for i in range(9)], (0.33, 0.28), 0.50)
    ships.mast(f, 0.05, 0.35, 1.48, 0.032)
    ships.square_sail(f, 0.09, 0.72, 1.36, 1.12, kit.WHITE, NATION1, stripes=1, stripe_team=NATION2)
    ships.rigging(f, 0.05, 1.46, [(0, 0.76, 1.22), (0, 0.86, -1.24)])
    for x in (-0.17, 0.17):
        for z in (-0.92, -0.56): f.put('hull', kit.tube((x, 0.42, z), (x, 0.86, z), 0.014, 0.014, 4), armour.GOLD)
    roof = [[(0.21, 0.84, z), (0.12, 0.95, z), (-0.12, 0.95, z), (-0.21, 0.84, z)] for z in (-0.97, -0.51)]
    f.put('hull', kit.skin(roof, close=False, caps=False), kit.WHITE, NATION1)
    props.standard(f, 'hull', (0, 0.60, -1.18), 1.42, 0.30)
    p = ships.leader(f, (0, 0.42, 0.72), 0.48)
    ships.sailor(p, helmet=armour.GOLD)
    kit.cloak(p, kit.WHITE, NATION1, 0.80)
    props.straight_sword(p)
    for x, z in ((-0.13, 0.34), (0.13, 0.30)): ships.deckhand(f, (x, 0.39, z), 0.40, helmet=kit.BRONZE)
    ships.steersman(f, (0, 0.46, -0.74), 0.42, cloth=kit.LINEN, team=PLAIN)
    ships.steering_oars(f, 0.22, 0.44, -0.98)
    return f, WHOLE


# --- Land units at sea

def transport(military):
    """Broad cargo ship with one sail, for anyone crossing water before the age of ocean-going ships"""
    f = Figure(ship(rowlock=(0.33, 0.24), crew_at=(0, 0.16, 0.46), crew_size=0.46, sail_at=(0, 0.3, 0)), 1.03)
    f.broadside = True
    ships.hull(f, [(-1.00, 0.08, 0.18, 0.56), (-0.76, 0.26, -0.02, 0.42), (-0.30, 0.36, -0.12, 0.33), (0.30, 0.36, -0.12, 0.33), (0.76, 0.24, -0.04, 0.42), (1.02, 0.05, 0.16, 0.58)], (0.56, 0.38, 0.22), deck_drop=0.17)
    ships.prow(f, (0.40, 0.98), [(0.66, 1.06), (0.76, 1.04)], 0.04)
    ships.prow(f, (0.40, -0.96), [(0.70, -1.06), (0.84, -0.96)], 0.04, tip=kit.WHITE, tip_team=NATION2)
    ships.eyes(f, 0.175, 0.30, 0.86, 30, 0.05)
    ships.mast(f, -0.02, 0.1, 1.34, 0.030)
    ships.square_sail(f, 0.02, 0.62, 1.24, 1.02, stripes=2 if military else 1)
    ships.rigging(f, -0.02, 1.32, [(0, 0.68, 1.02), (0, 0.72, -1.00)])
    ships.oars(f, [-0.36, -0.12, 0.12, 0.36] if military else [-0.24, 0.24], (0.34, 0.26), 0.44)
    p = ships.leader(f, (0, 0.18, 0.50), 0.46)
    if military:
        ships.shields(f, [-0.42, -0.21, 0.0, 0.21, 0.42], 0.372, 0.33, 0.085)
        ships.sailor(p, helmet=kit.BRONZE)
        armour.long_spear(p, kit.BRONZE, 0.80)
        kit.round_shield(p, 0.30)
        for x, z in ((-0.16, 0.22), (0.16, 0.20), (-0.15, -0.30), (0.15, -0.34)): ships.deckhand(f, (x, 0.15, z), 0.44, helmet=kit.BRONZE)
    else:
        ships.sailor(p)
        kit.staff(p, 1.6)
        for x, y, z, color in ((-0.15, 0.22, 0.10, kit.WOOD), (0.13, 0.22, 0.16, (0.66, 0.50, 0.30)), (-0.10, 0.22, -0.36, kit.DARK_WOOD)): f.put('hull', kit.box((x, y, z), 0.20, 0.15, 0.17), color)
        for x, z in ((0.14, -0.14), (0.15, -0.36)): f.put('hull', kit.tube((x, 0.14, z), (x, 0.32, z), 0.060, 0.045, 7), (0.72, 0.42, 0.26))
        ships.deckhand(f, (0.02, 0.15, 0.30), 0.42, cloth=kit.LINEN, team=PLAIN)
    ships.steersman(f, (0, 0.26, -0.72), 0.44, cloth=kit.LINEN, team=PLAIN)
    ships.steering_oars(f, 0.24, 0.36, -0.78)
    props.standard(f, 'hull', (0, 0.60, -0.90), 1.02, 0.22)
    return f, WHOLE


def voyaging_canoe():
    """Polynesian double-hulled canoe with a crab-claw sail"""
    f = Figure(ship(rowlock=(0.40, 0.18), crew_at=(0, 0.22, 0.44), crew_size=0.48, sail_at=(0, 0.3, 0)), 1.05)
    f.broadside = True
    for s in (-1, 1):
        rows = [[(s * 0.32 + x, y, z) for x, y in ((-w, top), (-w * 0.9, 0.04), (0, keel), (w * 0.9, 0.04), (w, top))]
                for z, w, keel, top in ((-1.12, 0.02, 0.24, 0.42), (-0.80, 0.075, -0.01, 0.23), (-0.30, 0.095, -0.08, 0.18), (0.30, 0.095, -0.08, 0.18), (0.80, 0.075, -0.01, 0.23), (1.12, 0.02, 0.24, 0.42))]
        f.put('hull', kit.skin(rows, close=False, caps=False), (0.40, 0.25, 0.15))
        f.put('hull', kit.skin([[(row[4][0], row[4][1] - 0.01, row[4][2]), (row[0][0], row[0][1] - 0.01, row[0][2])] for row in rows], close=False, caps=False), kit.WHITE, NATION1)
        for z in (-1.12, 1.12): f.put('hull', kit.tube((s * 0.32, 0.38, z), (s * 0.32, 0.60, z * 1.05), 0.022, 0.014, 5), kit.DARK_WOOD)
    for z in (-0.52, -0.26, 0.0, 0.26, 0.52): f.put('hull', kit.box((0, 0.195, z), 0.80, 0.03, 0.06), kit.DARK_WOOD)
    f.put('hull', kit.box((0, 0.215, 0), 0.50, 0.02, 1.12), (0.78, 0.64, 0.42))
    # Thatched shelter
    f.put('hull', kit.skin([[(-0.20, 0.23, z), (-0.14, 0.40, z), (0, 0.46, z), (0.14, 0.40, z), (0.20, 0.23, z)][::-1] for z in (-0.44, -0.10)], close=False, caps=False), (0.80, 0.68, 0.40))
    ships.mast(f, 0.12, 0.22, 0.86)
    foot = (0.0, 0.30, 0.16)
    left, right = [foot, (-0.20, 0.72, 0.24), (-0.52, 1.30, 0.14)], [foot, (0.20, 0.72, 0.24), (0.52, 1.30, 0.14)]
    middle = [foot, (0.0, 0.76, 0.30), (0.0, 1.02, 0.26)]
    f.put('sail', kit.skin([[a, m] for a, m in zip(left, middle)], close=False, caps=False), (0.88, 0.76, 0.50))
    f.put('sail', kit.skin([[m, b] for m, b in zip(middle, right)], close=False, caps=False), kit.WHITE, NATION1)
    for side in (left, right):
        for a, b in zip(side, side[1:]): f.put('sail', kit.tube(a, b, 0.018, 0.014, 5), kit.WOOD)
    ships.oars(f, [-0.40, 0.40], (0.41, 0.20), 0.36)
    brown = (0.60, 0.40, 0.27)
    p = ships.leader(f, (0, 0.22, 0.46), 0.48)
    ships.sailor(p, brown, brown, PLAIN)
    armour.flax_skirt(p)
    armour.taiaha(p)
    ships.steersman(f, (0, 0.22, -0.62), 0.46, skin=brown, cloth=kit.WHITE, team=NATION1)
    ships.steering_oars(f, 0.10, 0.28, -0.84, both=False)
    props.standard(f, 'hull', (0, 0.22, -0.92), 0.80, 0.20)
    return f, WHOLE


def war_canoe():
    """Maori war canoe: one long hull, a tall carved stern post with feathers, a figurehead, warriors at the paddles and one standing to call the stroke"""
    f = Figure(ship(rowlock=(0.24, 0.18), crew_at=(0, 0.20, 0.16), crew_size=0.44, sail_at=(0, 0.3, 0)), 1.05)
    f.broadside = True
    red = (0.45, 0.17, 0.11)
    rows = [[(x, y, z) for x, y in ((-w, top), (-w * 0.94, 0.05), (-w * 0.5, keel), (w * 0.5, keel), (w * 0.94, 0.05), (w, top))]
            for z, w, keel, top in ((-1.14, 0.03, 0.10, 0.34), (-0.90, 0.13, -0.03, 0.26), (-0.40, 0.21, -0.09, 0.20), (0.35, 0.21, -0.09, 0.20), (0.86, 0.13, -0.03, 0.24), (1.12, 0.03, 0.08, 0.30))]
    f.put('hull', kit.skin(rows, close=False, caps=False), (0.36, 0.21, 0.13))
    f.put('hull', kit.skin([[(row[5][0], row[5][1] - 0.05, row[5][2]), (row[0][0], row[0][1] - 0.05, row[0][2])] for row in rows], close=False, caps=False), (0.58, 0.43, 0.27))
    # Washboards along the sides, painted, with tufts of white feathers
    for s in (-1, 1):
        for a, b in zip(rows, rows[1:]):
            (xa, ya, za), (xb, yb, zb) = a[5], b[5]
            f.put('hull', kit.tube((s * (xa + 0.008), ya, za), (s * (xb + 0.008), yb, zb), 0.026, 0.026, 5), kit.WHITE, NATION1)
        for i in range(9): f.put('hull', kit.ball((s * 0.236, 0.165, -0.56 + 0.14 * i), 0.012, 0.026, 0.015, 5, 3), (0.94, 0.93, 0.89))
    for z in (-0.62, -0.32, -0.02, 0.44, 0.70): f.put('hull', kit.box((0, 0.165, z), 0.36, 0.022, 0.070), kit.DARK_WOOD)
    # Stern post: an openwork board of two ribs and spirals
    for inner in (0.0, 0.06):
        path = [(0.26, -1.08 + inner), (0.52, -1.20 + inner), (0.80, -1.25 + inner * 0.8), (1.02, -1.20 + inner * 0.4)]
        for (y0, z0), (y1, z1) in zip(path, path[1:]): f.put('hull', kit.tube((0, y0, z0), (0, y1, z1), 0.022, 0.016, 6), red)
    for y, z in ((0.40, -1.10), (0.56, -1.17), (0.72, -1.20), (0.86, -1.20)): f.put('hull', kit.moved(kit.plate(kit.ring_points(0.050, 0.050, 9), 0.022), kit.multiply(kit.translation((0, y, z)), kit.rotation(0, 90, 0))), red)
    for i in range(3): f.put('hull', kit.tube((0, 1.00 - 0.10 * i, -1.22), (0, 0.90 - 0.13 * i, -1.44 - 0.02 * i), 0.012, 0.024, 4), (0.94, 0.93, 0.89))
    # Figurehead with its tongue out, breaking waves behind it
    f.put('hull', kit.tube((0, 0.22, 1.02), (0, 0.33, 1.34), 0.050, 0.034, 6), red)
    f.put('hull', kit.ball((0, 0.37, 1.38), 0.052, 0.058, 0.066, 8, 5), red)
    f.put('hull', kit.tube((0, 0.350, 1.43), (0, 0.320, 1.49), 0.018, 0.010, 5), red)
    for s in (-1, 1): f.put('hull', kit.ball((s * 0.034, 0.392, 1.420), 0.013, 0.013, 0.010, 6, 4), (0.80, 0.90, 0.86))
    f.put('hull', kit.box((0, 0.30, 1.02), 0.24, 0.13, 0.030), red)
    ships.oars(f, [-0.50, -0.20, 0.10, 0.56], (0.24, 0.20), 0.36, reach=0.8, color=(0.52, 0.32, 0.19))
    brown = (0.58, 0.39, 0.26)
    for z in (-0.62, -0.32, -0.02, 0.44):
        for s in (-1, 1): ships.sailor(ships.Person(f, 'hull', (s * 0.092, -0.06, z), 0.36, pose=ships.ROWING), brown, brown, PLAIN, legs=False)
    p = ships.leader(f, (0, 0.18, 0.20), 0.46)
    ships.sailor(p, brown, brown, PLAIN)
    armour.flax_skirt(p)
    armour.taiaha(p)
    kit.feather_band(p, kit.WHITE)
    ships.steersman(f, (0, 0.14, -0.90), 0.42, skin=brown, cloth=kit.WHITE, team=NATION1)
    props.standard(f, 'hull', (0, 0.16, -0.74), 0.94, 0.20)
    return f, WHOLE


UNITS = {
    'EmbarkedUnit-Civilian': lambda: transport(False),
    'EmbarkedUnit-Military': lambda: transport(True),
    'EmbarkedUnit-Civilian-Oceania': voyaging_canoe,
    'EmbarkedUnit-Military-Oceania': war_canoe,
    'Warrior': warrior_generic,
    'Warrior-Egypt': warrior_egypt,
    'Warrior-EastAsia': warrior_east_asia,
    'Atlatlist': atlatlist,
    'Slinger': slinger,
}
for _make in (hoplite, persian_immortal, pictish_warrior, marauder, maori_warrior, jaguar, brute, skirmisher, bowman, chariot_archer, war_chariot, horse_archer,
              war_elephant, battering_ram, work_boats, galley, trireme, quinquereme, dromon,
              great_prophet, inquisitor, great_general, khan, great_admiral):
    UNITS[_make.__name__.replace('_', ' ').title()] = _make
for _role in (settler, worker, scout, archer, spearman, warrior, missionary, great_artist, great_scientist, great_merchant, great_engineer):
    for _culture in CULTURES:
        UNITS.setdefault(_role.__name__.replace('_', ' ').title() + _culture, lambda role=_role, culture=_culture: role(culture))
for _era in (classical, medieval, renaissance, industrial, modern, atomic, information, later_life, later_people, commanders): UNITS.update(_era.UNITS)

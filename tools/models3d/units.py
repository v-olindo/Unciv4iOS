"""Every unit model. The key is the file name: Unit, Unit-Culture or Unit-Nation."""
import kit
from g3dj import NATION1, NATION2, Figure
from rigs import ARCHER, HUMANOID

# Where figures stand on the tile, in world units: three for soldiers, two for scouts, one for civilians
SQUAD = [(0.0, 0, 0.30), (-0.44, 0, -0.14), (0.44, 0, -0.12)]
PAIR = [(-0.24, 0, 0.14), (0.27, 0, -0.12)]
SINGLE = [(0.0, 0, 0.10)]


def warrior():
    """Late Stone Age fighter: hide kilt, pelt, stone-headed club, painted hide shield"""
    f = Figure(HUMANOID)
    kit.body(f, (0.76, 0.56, 0.42), shoes=kit.LEATHER)
    kit.kilt(f, kit.HIDE, 0.38, 0.215)
    kit.sash_panel(f, kit.WHITE, NATION1)
    kit.belt(f, kit.LEATHER)
    kit.shoulder_fur(f, kit.FUR)
    kit.short_hair(f, (0.24, 0.15, 0.09))
    kit.beard(f, (0.24, 0.15, 0.09))
    kit.headband(f, kit.WHITE, NATION2)
    kit.club(f)
    kit.round_shield(f)
    return f, SQUAD


def warrior_egypt():
    """Old to Middle Kingdom foot soldier: linen kilt, bobbed hair, copper axe with a crescent blade, tall cowhide shield"""
    f = Figure(HUMANOID)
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
    kit.body(f, (0.86, 0.68, 0.52), kit.WHITE, NATION1, shoes=kit.BLACK)
    kit.kilt(f, kit.WHITE, 0.50, 0.22, NATION1)
    kit.scale_vest(f, kit.LEATHER, kit.BRONZE)
    kit.belt(f, kit.BLACK)
    kit.short_hair(f, kit.BLACK)
    kit.crested_helmet(f, kit.BRONZE, kit.WHITE, NATION2)
    kit.dagger_axe(f)
    kit.tall_shield(f)
    return f, SQUAD


# --- Everyday dress of each culture. A role adds its tools on top, so a new culture dresses every unit at once.
# Each puts the nation's colour on a large piece of cloth, to be recognised from afar.

def dress_generic(f):
    """Stitched hide and coarse wool of early farmers"""
    kit.body(f, (0.78, 0.58, 0.44), shoes=kit.LEATHER)
    kit.tunic(f, (0.74, 0.62, 0.44), 0.40, trim=kit.WHITE, trim_team=NATION1)
    kit.shoulder_wrap(f, kit.WHITE, NATION1, 0.035)
    kit.belt(f, kit.LEATHER)
    kit.short_hair(f, (0.30, 0.19, 0.11))


def dress_egypt(f):
    """Pleated linen kilt, bare chest, close-cropped or bobbed hair"""
    kit.body(f, (0.60, 0.40, 0.26))
    kit.kilt(f, kit.LINEN, 0.44, 0.21)
    kit.belt(f, kit.WHITE, NATION1)
    kit.sash_panel(f, kit.WHITE, NATION1, 0.36)
    kit.bobbed_hair(f, kit.BLACK)


def dress_east_asia(f):
    """Crossed hemp jacket with a sash over trousers, hair in a topknot"""
    kit.body(f, (0.86, 0.68, 0.52), shoes=kit.BLACK)
    kit.trousers(f, (0.80, 0.75, 0.64))
    kit.tunic(f, kit.WHITE, 0.30, NATION1)
    kit.belt(f, kit.WHITE, NATION2)
    kit.topknot(f)


def dress_mediterranean(f):
    """Short wool chiton with a cloak"""
    kit.body(f, (0.80, 0.60, 0.45), shoes=kit.LEATHER)
    kit.tunic(f, (0.93, 0.89, 0.80), 0.40, trim=kit.WHITE, trim_team=NATION1)
    kit.cloak(f, kit.WHITE, NATION1, 0.62)
    kit.belt(f, kit.LEATHER)
    kit.short_hair(f, (0.20, 0.13, 0.09))


def dress_mesoamerica(f):
    """Loincloth (maxtlatl) and a cotton cape (tilmatli) knotted at the shoulder"""
    kit.body(f, (0.66, 0.43, 0.29), shoes=kit.LEATHER)
    kit.loincloth(f, (0.93, 0.90, 0.82))
    kit.cloak(f, kit.WHITE, NATION1, 0.60)
    kit.bobbed_hair(f, kit.BLACK)


def dress_sub_saharan(f):
    """Woven cloth wrapped round the body and over one shoulder"""
    kit.body(f, (0.36, 0.23, 0.16))
    kit.kilt(f, (0.93, 0.88, 0.76), 0.50, 0.20)
    kit.shoulder_wrap(f, kit.WHITE, NATION1)
    kit.belt(f, kit.WHITE, NATION2)
    kit.cropped_hair(f)


CULTURES = {
    '': dress_generic,
    '-Egypt': dress_egypt,
    '-EastAsia': dress_east_asia,
    '-Mediterranean': dress_mediterranean,
    '-Mesoamerica': dress_mesoamerica,
    '-SubSaharan': dress_sub_saharan,
}


# --- Roles

def settler(culture):
    """Carries a household: basket, bedding, pot, and a staff for the road"""
    f = Figure(HUMANOID)
    CULTURES[culture](f)
    kit.back_basket(f)
    kit.bedroll(f, kit.WHITE, NATION2)
    kit.cooking_pot(f)
    kit.staff(f, 1.70, hook=culture == '-Egypt')
    if culture == '-EastAsia': kit.straw_hat(f)
    if culture == '-Mediterranean': kit.sun_hat(f)
    if culture == '-SubSaharan': kit.head_wrap(f, kit.WHITE, NATION2)
    return f, SINGLE


def worker(culture):
    """Dressed for the sun, with the farming or digging tool of the region"""
    f = Figure(HUMANOID)
    CULTURES[culture](f)
    kit.waterskin(f)
    if culture == '-EastAsia':
        kit.straw_hat(f)
        kit.hoe(f, kit.BRONZE)
    elif culture == '-Mediterranean':
        kit.sun_hat(f)
        kit.pickaxe(f)
    elif culture == '-Mesoamerica':
        kit.straw_hat(f, 0.165, 0.10)
        kit.digging_stick(f)
    elif culture == '-Egypt':
        kit.head_wrap(f, kit.LINEN)
        kit.hoe(f, kit.DARK_WOOD, 0.40)
    elif culture == '-SubSaharan':
        kit.head_wrap(f, kit.WHITE, NATION2)
        kit.hoe(f, (0.34, 0.34, 0.36), 0.36)
    else:
        kit.hoe(f, kit.STONE)
    return f, SINGLE


def scout(culture):
    """Travels light: spear and waterskin"""
    f = Figure(HUMANOID)
    CULTURES[culture](f)
    kit.waterskin(f)
    kit.spear(f, {'': kit.STONE, '-Mesoamerica': kit.BLACK, '-Egypt': kit.COPPER}.get(culture, kit.BRONZE))
    if culture == '': kit.fur_hood(f)
    elif culture == '-Mesoamerica': kit.feather_band(f, kit.WHITE, NATION2, 3)
    elif culture == '-Mediterranean': kit.sun_hat(f)
    else: kit.headband(f, kit.WHITE, NATION2)
    return f, PAIR


def archer(culture):
    """Bow of the region, quiver on the back, arrow in hand"""
    f = Figure(ARCHER)
    CULTURES[culture](f)
    shape = {'-Egypt': kit.ANGULAR_BOW, '-EastAsia': kit.RECURVE_BOW, '-Mediterranean': kit.RECURVE_BOW, '-SubSaharan': kit.LONG_BOW}
    kit.bow(f, shape.get(culture, kit.SELF_BOW), kit.DARK_WOOD if culture == '-EastAsia' else kit.WOOD)
    kit.arrow(f)
    kit.quiver(f)
    if culture == '-Mesoamerica': kit.feather_band(f, kit.WHITE, NATION2)
    else: kit.headband(f, kit.WHITE, NATION2)
    return f, SQUAD


def atlatlist():
    """Maya dart thrower"""
    f = Figure(HUMANOID)
    dress_mesoamerica(f)
    kit.feather_band(f, kit.WHITE, NATION2)
    kit.atlatl(f)
    return f, SQUAD


def slinger():
    """Andean slinger: knee-length tunic (unku), headband, sling and a bag of stones"""
    f = Figure(HUMANOID)
    kit.body(f, (0.66, 0.44, 0.31), shoes=kit.LEATHER)
    kit.tunic(f, kit.WHITE, 0.46, NATION1, trim=kit.WHITE, trim_team=NATION2)
    kit.belt(f, kit.WHITE, NATION2)
    kit.bobbed_hair(f, kit.BLACK)
    kit.headband(f, (0.80, 0.30, 0.20))
    kit.sling(f)
    return f, SQUAD


UNITS = {
    'Warrior': warrior,
    'Warrior-Egypt': warrior_egypt,
    'Warrior-EastAsia': warrior_east_asia,
    'Atlatlist': atlatlist,
    'Slinger': slinger,
}
for _role in (settler, worker, scout, archer):
    for _culture in CULTURES:
        UNITS[_role.__name__.capitalize() + _culture] = lambda role=_role, culture=_culture: role(culture)

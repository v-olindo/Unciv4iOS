"""
What people of each culture wear, and the tools and arms of its region. Roles in units.py put them together, so a culture described here
is dressed in every role at once. Which nation belongs to which culture is in Models3D/Cultures.json.
"""
import armour
import kit
from figure import NATION1, NATION2
from geometry import scale


# Undyed cloth is another one for each role, so that they differ at a glance where the cut is the same. The nation's own colour stays as it is.
ROLES = {'settler': (0.98, 0.94, 0.86), 'worker': (0.84, 0.74, 0.54), 'scout': (0.72, 0.74, 0.50), 'warrior': (0.66, 0.50, 0.35), 'archer': (0.98, 0.88, 0.66), 'spearman': (0.86, 0.74, 0.60)}
_role = None


def wool(color): return scale(color, 1) if _role not in ROLES else tuple(a * b for a, b in zip(color, ROLES[_role]))


def dress(culture, f, role):
    """Everyday dress in the cloth of a role"""
    global _role
    _role = role
    try: CULTURES[culture].dress(f)
    finally: _role = None


# --- Everyday dress of each culture. A role adds its tools on top, so a new culture dresses every unit at once.
# Each puts the nation's colour on a large piece of cloth, to be recognised from afar.

def dress_generic(f):
    """Stitched hide and coarse wool of early farmers"""
    kit.body(f, (0.78, 0.58, 0.44), wool((0.74, 0.62, 0.44)), shoes=kit.LEATHER)
    kit.tunic(f, wool((0.74, 0.62, 0.44)), 0.40, trim=kit.WHITE, trim_team=NATION1)
    kit.shoulder_wrap(f, kit.WHITE, NATION1, 0.035)
    kit.belt(f, kit.LEATHER)
    kit.short_hair(f, (0.30, 0.19, 0.11))


def dress_egypt(f):
    """Pleated linen kilt, bare chest, close-cropped or bobbed hair"""
    kit.body(f, (0.60, 0.40, 0.26))
    kit.kilt(f, wool(kit.LINEN), 0.44, 0.21)
    kit.belt(f, kit.WHITE, NATION1)
    kit.sash_panel(f, kit.WHITE, NATION1, 0.36)
    kit.bobbed_hair(f, kit.BLACK)


def dress_east_asia(f):
    """Crossed hemp jacket with a sash over trousers, hair in a topknot"""
    kit.body(f, (0.86, 0.68, 0.52), kit.WHITE, NATION1, shoes=kit.BLACK)
    kit.trousers(f, wool((0.80, 0.75, 0.64)))
    kit.tunic(f, kit.WHITE, 0.30, NATION1)
    kit.belt(f, kit.WHITE, NATION2)
    kit.topknot(f)


def dress_mediterranean(f):
    """Short wool chiton with a cloak"""
    kit.body(f, (0.80, 0.60, 0.45), wool((0.93, 0.89, 0.80)), shoes=kit.LEATHER)
    kit.tunic(f, wool((0.93, 0.89, 0.80)), 0.40, trim=kit.WHITE, trim_team=NATION1)
    kit.cloak(f, kit.WHITE, NATION1, 0.62)
    kit.belt(f, kit.LEATHER)
    kit.short_hair(f, (0.20, 0.13, 0.09))


def dress_mesoamerica(f):
    """Loincloth (maxtlatl) and a cotton cape (tilmatli) knotted at the shoulder"""
    kit.body(f, (0.66, 0.43, 0.29), shoes=kit.LEATHER)
    kit.loincloth(f, wool((0.93, 0.90, 0.82)))
    kit.cloak(f, kit.WHITE, NATION1, 0.60)
    kit.bobbed_hair(f, kit.BLACK)


def dress_sub_saharan(f):
    """Woven cloth wrapped round the body and over one shoulder"""
    kit.body(f, (0.36, 0.23, 0.16))
    kit.kilt(f, wool((0.93, 0.88, 0.76)), 0.50, 0.20)
    kit.shoulder_wrap(f, kit.WHITE, NATION1)
    kit.belt(f, kit.WHITE, NATION2)
    kit.cropped_hair(f)


def dress_north_europe(f):
    """Iron Age wool: checked trousers, belted tunic, cloak on the shoulders, long fair hair"""
    kit.body(f, (0.90, 0.71, 0.58), kit.WHITE, NATION1, shoes=kit.LEATHER)
    kit.trousers(f, (0.46, 0.42, 0.34))
    for side, s in (('R', -1), ('L', 1)):
        for y in (0.33,): f.put('shin' + side, kit.tube((s * 0.11, y, 0), (s * 0.11, y - 0.03, 0), 0.075, 0.073, 6, caps=False), (0.72, 0.64, 0.46))
    kit.tunic(f, kit.WHITE, 0.32, NATION1)
    kit.cloak(f, (0.40, 0.34, 0.26), length=0.62)
    kit.belt(f, kit.LEATHER)
    armour.wild_hair(f, (0.76, 0.54, 0.26))


def dress_near_east(f):
    """Fringed robe wound round the body, curled beard, hair to the shoulders"""
    kit.body(f, (0.72, 0.51, 0.36), kit.WHITE, NATION1, shoes=kit.LEATHER)
    armour.fringed_wrap(f, kit.WHITE)
    kit.belt(f, kit.WHITE, NATION2)
    kit.bobbed_hair(f, kit.BLACK)
    armour.square_beard(f)


def dress_steppe(f):
    """Fur-lined riding coat, trousers and boots"""
    kit.body(f, (0.82, 0.62, 0.45), kit.WHITE, NATION1, shoes=kit.LEATHER)
    kit.trousers(f, (0.42, 0.30, 0.20))
    armour.caftan(f)
    kit.belt(f, armour.GOLD)
    kit.short_hair(f, kit.BLACK)
    armour.moustache(f, kit.BLACK)


def dress_south_asia(f):
    """White dhoti, a dyed shawl over the shoulder, gold at neck and arms"""
    kit.body(f, (0.55, 0.36, 0.24))
    kit.trousers(f, wool((0.95, 0.92, 0.85)))
    kit.kilt(f, wool((0.95, 0.92, 0.85)), 0.46, 0.20)
    kit.shoulder_wrap(f, kit.WHITE, NATION1)
    kit.belt(f, kit.WHITE, NATION2)
    kit.necklace(f, armour.GOLD)
    for side, s in (('R', -1), ('L', 1)): f.put('arm' + side, kit.tube((s * 0.226, 1.30, 0), (s * 0.229, 1.27, 0), 0.057, 0.056, 6, caps=False), armour.GOLD)
    kit.short_hair(f, kit.BLACK)


def dress_andes(f):
    """Knee-length unku of woven wool with a stepped border, and a shoulder cloth"""
    kit.body(f, (0.66, 0.44, 0.31), kit.WHITE, NATION1, shoes=kit.LEATHER)
    kit.tunic(f, kit.WHITE, 0.46, NATION1, trim=kit.WHITE, trim_team=NATION2)
    kit.hem_squares(f)
    kit.belt(f, kit.WHITE, NATION2)
    kit.bobbed_hair(f, kit.BLACK)


def dress_east_europe(f):
    """Long linen shirt with an embroidered hem and collar, worn over trousers, and a full beard"""
    kit.body(f, (0.90, 0.71, 0.58), wool((0.94, 0.90, 0.82)), shoes=(0.70, 0.56, 0.36))
    kit.trousers(f, (0.50, 0.44, 0.36))
    kit.tunic(f, wool((0.94, 0.90, 0.82)), 0.44, trim=kit.WHITE, trim_team=NATION1)
    f.put('torso', kit.box((0, 1.33, 0.140), 0.070, 0.24, 0.020), kit.WHITE, NATION1)
    kit.cloak(f, kit.WHITE, NATION1, 0.60)
    kit.belt(f, kit.WHITE, NATION1)
    kit.short_hair(f, (0.50, 0.34, 0.18))
    kit.beard(f, (0.50, 0.34, 0.18))


def dress_oceania(f):
    """Bark cloth round the hips and over the shoulder, shell necklace"""
    kit.body(f, (0.60, 0.40, 0.27))
    kit.kilt(f, wool((0.88, 0.76, 0.56)), 0.40, 0.205)
    kit.hem_band(f, (0.42, 0.25, 0.15))
    kit.shoulder_wrap(f, kit.WHITE, NATION1)
    kit.belt(f, kit.WHITE, NATION2)
    armour.wild_hair(f, kit.BLACK)
    kit.necklace(f, (0.96, 0.92, 0.84))


def dress_america(f):
    """Frontier buckskin with fringed seams and a neckerchief"""
    skin = (0.72, 0.53, 0.32)
    kit.body(f, (0.86, 0.66, 0.52), skin, shoes=kit.LEATHER)
    kit.trousers(f, (0.36, 0.34, 0.36))
    kit.tunic(f, skin, 0.32)
    kit.fringe(f, scale(skin, 1.18), 0.74, 0.225)
    f.put('torso', kit.tube((0, 1.42, 0.004), (0, 1.50, 0), 0.145, 0.085, 8, 0.80, caps=False), kit.WHITE, NATION1)
    kit.shoulder_wrap(f, kit.WHITE, NATION1, 0.03)
    kit.belt(f, kit.LEATHER)
    kit.short_hair(f, (0.40, 0.25, 0.14))


def dress_north_america(f):
    """Haudenosaunee: breechcloth, fringed deerskin leggings, a blanket over the shoulder"""
    kit.body(f, (0.70, 0.46, 0.33), shoes=(0.66, 0.48, 0.30))
    kit.trousers(f, (0.76, 0.58, 0.38))
    kit.loincloth(f, kit.WHITE, NATION1)
    kit.shoulder_wrap(f, kit.WHITE, NATION1)
    kit.legging_fringe(f, (0.92, 0.80, 0.60))
    kit.necklace(f, (0.94, 0.92, 0.95))
    kit.cropped_hair(f)


# --- What each culture works and fights with

class Culture:
    """[hats]: headgear by role, called with the figure. [tool]: of the worker. [tip]: metal or stone of its weapons."""
    def __init__(self, dress, tool, hats=None, tip=kit.BRONZE, bow=kit.SELF_BOW, bow_wood=kit.WOOD):
        self.dress, self.tool, self.hats, self.tip, self.bow, self.bow_wood = dress, tool, hats or {}, tip, bow, bow_wood

    def hat(self, f, role):
        if role in self.hats: self.hats[role](f)


IRON = kit.Metal((0.64, 0.63, 0.62))
_BAND = lambda f: kit.headband(f, kit.WHITE, NATION2)
_FEATHERS = lambda f: kit.feather_band(f, kit.WHITE, NATION2)
_FEW_FEATHERS = lambda f: kit.feather_band(f, kit.WHITE, NATION2, 3)
_WRAP = lambda f: kit.head_wrap(f, kit.WHITE, NATION2)
_TURBAN = lambda f: armour.turban(f, kit.WHITE, NATION2)
_FUR_HAT = armour.pointed_fur_hat
_FUR_CAP = lambda f: armour.fur_cap(f, kit.WHITE, NATION2)

CULTURES = {
    '': Culture(dress_generic, lambda f: kit.hoe(f, kit.STONE), {'scout': kit.fur_hood, 'archer': _BAND}, kit.STONE),
    '-Egypt': Culture(dress_egypt, lambda f: kit.hoe(f, kit.DARK_WOOD, 0.40), {'worker': lambda f: kit.head_wrap(f, kit.LINEN), 'scout': _BAND, 'archer': _BAND}, kit.COPPER, kit.ANGULAR_BOW),
    '-EastAsia': Culture(dress_east_asia, lambda f: kit.hoe(f, kit.BRONZE), {'settler': kit.straw_hat, 'worker': kit.straw_hat, 'scout': _BAND, 'archer': _BAND}, bow=kit.RECURVE_BOW, bow_wood=kit.DARK_WOOD),
    '-Mediterranean': Culture(dress_mediterranean, kit.pickaxe, {'settler': kit.sun_hat, 'worker': kit.sun_hat, 'scout': kit.sun_hat, 'archer': _BAND}, bow=kit.RECURVE_BOW),
    '-Mesoamerica': Culture(dress_mesoamerica, kit.digging_stick, {'worker': lambda f: kit.straw_hat(f, 0.165, 0.10), 'scout': _FEW_FEATHERS, 'archer': _FEATHERS}, kit.BLACK),
    '-SubSaharan': Culture(dress_sub_saharan, lambda f: kit.hoe(f, (0.34, 0.34, 0.36), 0.36), {'settler': _WRAP, 'worker': _WRAP, 'scout': _BAND, 'archer': _BAND}, bow=kit.LONG_BOW),
    '-NorthEurope': Culture(dress_north_europe, lambda f: armour.felling_axe(f, IRON), {'settler': armour.wool_hood, 'worker': _BAND, 'scout': armour.wool_hood, 'archer': _BAND}, IRON, kit.LONG_BOW),
    '-NearEast': Culture(dress_near_east, kit.pickaxe, {'settler': _WRAP, 'worker': lambda f: kit.head_wrap(f, kit.LINEN), 'scout': _BAND, 'archer': _WRAP}, bow=kit.ANGULAR_BOW, bow_wood=kit.DARK_WOOD),
    '-Steppe': Culture(dress_steppe, lambda f: kit.hoe(f, IRON, 0.40), {r: _FUR_HAT for r in ('settler', 'worker', 'scout', 'archer')}, IRON, kit.RECURVE_BOW, kit.DARK_WOOD),
    '-SouthAsia': Culture(dress_south_asia, lambda f: kit.hoe(f, IRON, 0.44), {r: _TURBAN for r in ('settler', 'worker', 'scout', 'archer')}, IRON, kit.LONG_BOW),
    '-Andes': Culture(dress_andes, armour.foot_plough, {'settler': armour.wool_cap, 'worker': armour.wool_cap, 'scout': _FEW_FEATHERS, 'archer': _BAND}),
    '-EastEurope': Culture(dress_east_europe, lambda f: armour.felling_axe(f, IRON), {r: _FUR_CAP for r in ('settler', 'worker', 'scout', 'archer')}, IRON, kit.RECURVE_BOW),
    '-Oceania': Culture(dress_oceania, kit.digging_stick, {'settler': armour.leaf_wreath, 'worker': armour.leaf_wreath, 'scout': _BAND, 'archer': _BAND}, kit.DARK_WOOD, kit.LONG_BOW),
    '-America': Culture(dress_america, lambda f: armour.felling_axe(f, IRON), {'settler': armour.felt_hat, 'worker': armour.felt_hat, 'scout': armour.raccoon_cap, 'archer': armour.felt_hat}, IRON),
    '-NorthAmerica': Culture(dress_north_america, lambda f: kit.hoe(f, (0.86, 0.80, 0.66), 0.44), {'worker': armour.roach, **{r: armour.standing_feathers for r in ('settler', 'scout', 'archer')}}, kit.STONE, kit.LONG_BOW),
}

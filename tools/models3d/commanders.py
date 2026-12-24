"""Great Generals of each era and part of the world, up to the Industrial era; see general_modern in later_life.py for those after, and UnitModelLookup for who gets which.
On horseback, except where there were no horses. `Great General-<culture>` lead in the Ancient and Classical eras, `-Medieval`, `-Renaissance` and `-Industrial` later on.
What marks them out from their troops: gold on armour and harness, a cloak or sash, a plume, a sword or baton instead of a lance, and the nation's flag behind them."""
import armour
import guns
import kit
import mounts
import props
from armour import DARK_STEEL, GOLD, STEEL
from classical import ARMS as CLASSICAL_ARMS, COATS
from cultures import CULTURES
from figure import NATION1, NATION2, PLAIN, SINGLE, WHOLE, Figure
from geometry import Leather, tube
from medieval import ARMS as MEDIEVAL_ARMS
from renaissance import BLACK, BROWN, SKIN
from rigs import HUMANOID, RIDER

GREY_HAIR, BUFF, BREECHES = (0.62, 0.58, 0.54), (0.84, 0.70, 0.42), (0.93, 0.90, 0.82)
WITHOUT_HORSES = ('-Mesoamerica', '-Andes', '-NorthAmerica', '-Oceania')


def _mounted(coat, dress, cloth=None, bridle=GOLD, plume=True):
    """[dress] puts clothes and arms on the rider. [cloth]: what the horse wears instead of a saddle cloth with a golden hem."""
    f = Figure(RIDER, 1.0)
    f.broadside = True
    mounts.horse(f, coat, (0.90, 0.88, 0.84)) if coat is mounts.GREY else mounts.horse(f, coat)
    if cloth: cloth(f)
    else: mounts.saddle_cloth(f, kit.WHITE, NATION1, GOLD, PLAIN)
    mounts.bridle(f, bridle, **(dict(plume=kit.WHITE, plume_team=NATION2) if plume else {}))
    dress(mounts.rider(f))
    props.standard(f, 'body', (0.20, 0.95, -0.42), 2.45)
    return f, WHOLE


def _on_foot(dress):
    f = Figure(HUMANOID, 1.12)
    dress(f)
    props.standard(f, 'hips', (-0.02, 0.62, -0.30), 2.30)
    return f, SINGLE


def _baton(f): f.hold('foreR', tube((0, -0.10, 0), (0, 0.30, 0), 0.017, 0.017, 8), GOLD, at=kit._in_right_hand((40, -30, 10)))


# --- Ancient and Classical eras

def ancient(culture):
    armoured, helmet, sword, _ = CLASSICAL_ARMS[culture]

    def dress(p):
        CULTURES[culture].dress(p)
        if culture == '-EastAsia': armour.lamellar(p, (0.46, 0.13, 0.11))
        elif culture in ('-NearEast', '-Egypt', '-SouthAsia'): kit.scale_vest(p, GOLD, kit.WHITE, NATION1)
        elif culture == '-SubSaharan': kit.scale_vest(p, (0.44, 0.31, 0.21), GOLD, PLAIN)
        else: armoured(p)
        if culture not in ('-Mesoamerica', '-EastAsia'): kit.cloak(p, kit.WHITE, NATION1, 0.72)
        if culture in WITHOUT_HORSES: kit.necklace(p, GOLD if culture != '-NorthAmerica' else (0.94, 0.92, 0.95))
        kit.blue_crown(p) if culture == '-Egypt' else armour.eagle_helmet(p) if culture == '-Mesoamerica' else helmet(p)
        if culture == '-NorthEurope': armour.moustache(p, (0.76, 0.54, 0.26))
        elif culture == '-NearEast': armour.square_beard(p)
        elif culture in ('-EastAsia', '-SouthAsia', '-Steppe'): armour.moustache(p, BLACK)
        sword(p)
    return _on_foot(dress) if culture in WITHOUT_HORSES else _mounted(COATS.get(culture, mounts.BAY), dress)


# --- Medieval era

def _trousers(p, culture):
    """Where the people in cultures.py go with bare legs, riders of later times wore wide trousers and boots"""
    if culture not in ('-NearEast', '-SubSaharan'): return
    kit.trousers(p, kit.LINEN if culture == '-SubSaharan' else (0.52, 0.16, 0.14))
    guns.boots(p, Leather((0.40, 0.22, 0.12)), high=0.46)


def medieval_western():
    """A king or great lord: horse in his colours, mail, surcoat and cloak, an open helmet with a crown"""
    def dress(p):
        kit.body(p, SKIN[''], DARK_STEEL, shoes=DARK_STEEL, covered=True)
        armour.mail_sleeves(p)
        armour.surcoat(p, length=0.34)
        kit.cloak(p, kit.WHITE, NATION2, 0.72)
        kit.belt(p, GOLD)
        armour.bascinet(p)
        p.put('head', tube((0, 1.735, 0), (0, 1.785, 0), 0.128, 0.134, 14, 1.06, caps=False), GOLD)
        kit.beard(p, BROWN)
        armour.long_sword(p)
    return _mounted(mounts.GREY, dress, lambda f: mounts.caparison_horse(f, head=STEEL))


def medieval_east_european():
    """Prince of the Rus: scale armour, a tall helmet, red-lined cloak, full beard"""
    def dress(p):
        kit.body(p, SKIN['-EastEurope'], kit.WHITE, NATION1, shoes=(0.62, 0.14, 0.12), covered=True)
        kit.trousers(p, (0.40, 0.36, 0.31))
        kit.tunic(p, kit.WHITE, 0.32, NATION1)
        armour.lamellar(p, (0.62, 0.63, 0.66))
        kit.cloak(p, kit.WHITE, NATION2, 0.72)
        kit.belt(p, GOLD)
        armour.conical_helmet(p, GOLD)
        kit.beard(p, (0.42, 0.28, 0.16))
        armour.long_sword(p)
    return _mounted(mounts.GREY, dress)


def medieval(culture):
    def dress(p):
        CULTURES[culture].dress(p)
        _trousers(p, culture)
        if culture == '-SubSaharan':
            armour.quilted_armour(p)
            kit.shoulder_wrap(p, kit.WHITE, NATION1, 0.02)
        else: armour.lamellar(p, {'-EastAsia': (0.46, 0.13, 0.11), '-Steppe': (0.45, 0.30, 0.20), '-SouthAsia': (0.72, 0.52, 0.28)}.get(culture, (0.56, 0.57, 0.61)))
        kit.belt(p, GOLD)
        if culture != '-EastAsia': kit.cloak(p, kit.WHITE, NATION1 if culture != '-SubSaharan' else NATION2, 0.72)
        if culture in ('-EastAsia', '-Steppe'): kit.crested_helmet(p, GOLD, kit.WHITE, NATION2)
        elif culture == '-SouthAsia': armour.turban(p, kit.WHITE, NATION2)
        else: armour.turban_helmet(p)
        if culture == '-NearEast': kit.beard(p, BLACK)
        elif culture != '-SubSaharan': armour.moustache(p, BLACK)
        MEDIEVAL_ARMS[culture][2](p)
    return _mounted(COATS.get(culture, mounts.BAY), dress, plume=culture != '-Steppe')


def daimyo():
    """Laced armour, a helmet with golden horns, a surcoat without sleeves, sword"""
    def dress(p):
        kit.body(p, SKIN['-EastAsia'], kit.WHITE, NATION2, shoes=(0.80, 0.70, 0.46))
        kit.trousers(p, (0.90, 0.88, 0.82))
        armour.samurai_armour(p)
        kit.belt(p, kit.WHITE, NATION2)
        kit.cloak(p, kit.WHITE, NATION1, 0.50)
        armour.kabuto(p)
        armour.moustache(p, BLACK)
        armour.katana(p)
    return _mounted(mounts.CHESTNUT, dress)


# --- Renaissance era

def renaissance_western():
    """Thirty Years' War: blackened breastplate over a buff coat, broad sash, falling collar, plumed hat, baton"""
    def dress(p):
        kit.body(p, SKIN[''], BUFF, shoes=kit.LEATHER, covered=True)
        guns.long_coat(p, BUFF, PLAIN, facing=BUFF, facing_team=PLAIN, crossbelts=None, breeches=(0.46, 0.20, 0.16), gaiters=kit.LEATHER, length=0.32)
        armour.plate_cuirass(p, DARK_STEEL, tassets=False)
        armour.bandolier(p, kit.WHITE, NATION1, wide=0.115)
        kit.belt(p, kit.WHITE, NATION1)
        kit.bobbed_hair(p, BROWN)
        armour.moustache(p, BROWN)
        kit.beard(p, BROWN)
        guns.wide_hat(p, (0.17, 0.14, 0.13), kit.WHITE, NATION2)
        _baton(p)
    return _mounted(mounts.GREY, dress, plume=False)


def hetman():
    """Kaftan under a fur-trimmed cloak, high fur hat with a feather, sabre, long moustache"""
    def dress(p):
        kit.body(p, SKIN['-EastEurope'], kit.WHITE, NATION1, shoes=(0.80, 0.60, 0.20), covered=True)
        kit.trousers(p, (0.52, 0.16, 0.14))
        armour.caftan(p, trim=GOLD)
        kit.belt(p, kit.WHITE, NATION2)
        kit.cloak(p, kit.WHITE, NATION2, 0.66)
        kit.shoulder_fur(p, kit.FUR)
        armour.moustache(p, BROWN)
        armour.fur_cap(p, kit.WHITE, NATION1)
        guns.sabre(p)
    return _mounted(mounts.BAY, dress)


def renaissance(culture):
    """Coats of silk or brocade over the armour of the age: Ming, Safavid and Ottoman, Mughal, Songhai"""
    def dress(p):
        CULTURES[culture].dress(p)
        _trousers(p, culture)
        if culture == '-EastAsia':
            armour.lamellar(p, (0.60, 0.61, 0.64))
            kit.cloak(p, kit.WHITE, NATION1, 0.72)
            kit.crested_helmet(p, GOLD, kit.WHITE, NATION2)
            armour.moustache(p, BLACK)
            kit.beard(p, BLACK)
        else:
            if culture != '-SubSaharan': armour.caftan(p, trim=GOLD if culture == '-SouthAsia' else kit.FUR)
            armour.mail_shirt(p)
            armour.bronze_disc(p, GOLD)
            if culture == '-SubSaharan': kit.shoulder_wrap(p, kit.WHITE, NATION1, 0.02)
            armour.turban(p, kit.WHITE, NATION2 if culture != '-NearEast' else PLAIN)
            if culture == '-NearEast': kit.beard(p, BLACK)
            else: armour.moustache(p, BLACK)
        kit.belt(p, kit.WHITE, NATION2)
        props.curved_sabre(p) if culture != '-EastAsia' else props.straight_sword(p, STEEL, length=0.80)
    return _mounted(COATS.get(culture, mounts.BAY), dress)


# --- Industrial era

HATS = {
    '': lambda p: __import__('later_life')._bicorne(p),
    '-America': guns.slouch_hat,
    '-England': lambda p: __import__('later_life')._bicorne(p),
    '-France': lambda p: guns.kepi(p, (0.66, 0.12, 0.12), PLAIN),
    '-Germany': guns.pickelhaube,
    '-Russia': lambda p: guns.peaked_cap(p, (0.92, 0.91, 0.88), PLAIN),
    '-The Ottomans': guns.fez,
    '-NearEast': lambda p: armour.turban(p, kit.WHITE, NATION2),
    '-SouthAsia': lambda p: armour.turban(p, kit.WHITE, NATION2),
    '-SubSaharan': lambda p: armour.turban(p, kit.WHITE, PLAIN),
}
FACE = {'-America': '', '-England': '', '-France': '', '-Germany': '', '-Russia': '', '-The Ottomans': '-NearEast', '-Japan': '-EastAsia'}


def industrial(key):
    """Tunic or tail coat with epaulettes, sash, sabre. The hat tells the army."""
    face = FACE.get(key, key)

    def dress(p):
        kit.body(p, SKIN[face], kit.WHITE, NATION1, shoes=kit.BLACK, covered=True)
        guns.tunic_uniform(p, trousers={'-France': (0.62, 0.13, 0.13), '-America': (0.42, 0.50, 0.62), '-Germany': (0.24, 0.24, 0.28)}.get(key, BREECHES), boots=kit.BLACK,
                           belt=None if key not in ('-America', '-Japan', '-EastAsia') else GOLD, collar=GOLD, collar_team=PLAIN, length=0.20 if key != '-America' else 0.34, pack=False)
        if key != '-America': armour.bandolier(p, kit.WHITE, NATION2, wide=0.075)
        guns.fringed_epaulettes(p, (0.88, 0.70, 0.30))
        kit.short_hair(p, GREY_HAIR if face == '' else BLACK)
        if key in ('-America', '-Russia'): kit.beard(p, GREY_HAIR if key == '-Russia' else BROWN)
        if key in ('-France', '-Germany', '-NearEast', '-The Ottomans', '-SouthAsia', '-Japan'): armour.moustache(p, GREY_HAIR if face == '' else BLACK)
        HATS.get(key, lambda q: guns.kepi(q, (0.14, 0.14, 0.18), PLAIN))(p)
        guns.sabre(p)
    return _mounted({'-America': mounts.CHESTNUT, '-Germany': mounts.BAY, '-Japan': mounts.CHESTNUT}.get(key, mounts.GREY), dress, plume=False)


UNITS = {}
for _culture in ('-EastAsia', '-SouthAsia', '-NearEast', '-Egypt', '-Steppe', '-SubSaharan', '-NorthEurope', '-EastEurope') + WITHOUT_HORSES:
    UNITS['Great General' + _culture] = lambda c=_culture: ancient(c)
UNITS.update({'Great General-Medieval': medieval_western, 'Great General-Medieval-EastEurope': medieval_east_european, 'Great General-Medieval-Japan': daimyo,
              'Great General-Renaissance': renaissance_western, 'Great General-Renaissance-EastEurope': hetman, 'Great General-Renaissance-Japan': daimyo})
for _culture in ('-EastAsia', '-SouthAsia', '-NearEast', '-Steppe', '-SubSaharan'): UNITS['Great General-Medieval' + _culture] = lambda c=_culture: medieval(c)
for _culture in ('-EastAsia', '-SouthAsia', '-NearEast', '-SubSaharan'): UNITS['Great General-Renaissance' + _culture] = lambda c=_culture: renaissance(c)
for _key in ('', '-America', '-England', '-France', '-Germany', '-Russia', '-The Ottomans', '-Japan', '-EastAsia', '-NearEast', '-Andes', '-SouthAsia', '-SubSaharan'):
    UNITS['Great General-Industrial' + _key] = lambda k=_key: industrial(k)

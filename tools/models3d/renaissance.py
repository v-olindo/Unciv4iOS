"""Units of the Renaissance era. See units.py."""
import armour
import guns
import kit
import mounts
import props
import ships
from armour import DARK_STEEL, STEEL
from classical import COATS
from cultures import CULTURES
from figure import NATION1, NATION2, PLAIN, RIDERS, SQUAD, WHOLE, Figure
from medieval import ARMS as MEDIEVAL_ARMS, WEST
from rigs import GUNNER, HUMANOID, LANCER, RIDER, SPEARMAN, field_gun, ship

SKIN = {'': (0.86, 0.66, 0.53), '-NorthEurope': (0.90, 0.71, 0.58), '-Mediterranean': (0.82, 0.62, 0.47), '-EastEurope': (0.90, 0.71, 0.58), '-America': (0.87, 0.67, 0.54),
        '-NearEast': (0.72, 0.51, 0.36), '-Egypt': (0.62, 0.42, 0.28), '-EastAsia': (0.88, 0.70, 0.54), '-SouthAsia': (0.55, 0.36, 0.24), '-Steppe': (0.82, 0.62, 0.45),
        '-SubSaharan': (0.36, 0.23, 0.16), '-Mesoamerica': (0.66, 0.43, 0.29), '-Andes': (0.66, 0.44, 0.31), '-Oceania': (0.60, 0.40, 0.27), '-NorthAmerica': (0.70, 0.46, 0.33)}
BROWN, BLACK = (0.34, 0.22, 0.13), kit.BLACK


def _european(f, culture, hat, **coat):
    kit.body(f, SKIN[culture], kit.WHITE, NATION1, shoes=kit.BLACK, covered=True)
    guns.long_coat(f, **coat)
    kit.short_hair(f, BROWN)
    hat(f)


def musketman(culture):
    f = Figure(GUNNER)
    if culture in ('', '-Mediterranean'):
        _european(f, culture, guns.wide_hat, crossbelts=None, gaiters=kit.LEATHER, breeches=(0.42, 0.34, 0.26))
        kit.belt(f, kit.LEATHER)
        armour.moustache(f, BROWN)
        f.put('torso', kit.moved(kit.box((0, 0, 0), 0.040, 0.48, 0.022), kit.multiply(kit.translation((0, 1.24, 0.165)), kit.rotation(0, 0, -28))), kit.LEATHER)
        for i in range(4): f.put('torso', kit.tube((-0.09 + 0.055 * i, 1.38 - 0.10 * i, 0.180), (-0.09 + 0.055 * i, 1.32 - 0.10 * i, 0.185), 0.014, 0.014, 4), (0.78, 0.62, 0.36))
    elif culture in ('-NorthEurope', '-America'):
        _european(f, culture, guns.tricorn)
        kit.belt(f, kit.WHITE)
    elif culture == '-EastEurope':
        # Streltsy: long caftan with bars of braid across the chest, fur-edged cap, bandolier
        kit.body(f, SKIN[culture], kit.WHITE, NATION1, shoes=(0.72, 0.50, 0.18), covered=True)
        guns.long_coat(f, length=0.62, facing=kit.WHITE, facing_team=NATION1, crossbelts=None, breeches=(0.40, 0.34, 0.30), gaiters=(0.72, 0.50, 0.18))
        for y in (1.12, 1.22, 1.32): f.put('torso', kit.box((0, y, 0.166), 0.20, 0.022, 0.016), kit.WHITE, NATION2)
        kit.belt(f, kit.WHITE, NATION2)
        kit.beard(f, BROWN)
        armour.fur_cap(f, kit.WHITE, NATION1)
    elif culture in ('-NearEast', '-Egypt', '-Steppe', '-SouthAsia'):
        kit.body(f, SKIN[culture], kit.WHITE, NATION1, shoes=(0.70, 0.40, 0.18))
        kit.trousers(f, (0.90, 0.86, 0.76) if culture != '-Steppe' else (0.36, 0.26, 0.18))
        armour.caftan(f, trim=armour.GOLD if culture != '-Steppe' else kit.FUR)
        kit.belt(f, kit.WHITE, NATION2)
        armour.moustache(f, BLACK)
        {'-NearEast': lambda: armour.turban(f, (0.95, 0.93, 0.87), PLAIN), '-Egypt': lambda: armour.turban(f, (0.95, 0.93, 0.87), PLAIN),
         '-Steppe': lambda: armour.pointed_fur_hat(f), '-SouthAsia': lambda: armour.turban(f, kit.WHITE, NATION2)}[culture]()
        kit.waterskin(f)
    elif culture == '-EastAsia':
        # Arquebusier under a lacquered field hat
        CULTURES[culture].dress(f)
        armour.lamellar(f, (0.20, 0.18, 0.20))
        kit.straw_hat(f, 0.190, 0.120, (0.22, 0.19, 0.20))
        f.put('head', kit.moved(kit.plate(kit.ring_points(0.036, 0.036, 7), 0.012), kit.multiply(kit.translation((0, 1.745, 0.112)), kit.rotation(-52, 0, 0))), kit.WHITE, NATION2)
        armour.bolt_case(f)
    else:
        CULTURES[culture].dress(f)
        CULTURES[culture].hat(f, 'scout')
        armour.bolt_case(f)
    guns.musket(f, bayonet=culture in ('-NorthEurope', '-America'))
    return f, SQUAD


def lancer(culture):
    """Western lancers wear three-quarter plate; elsewhere the armour of the last age serves on, under a longer lance"""
    f = Figure(LANCER, 0.88)
    f.broadside = True
    mounts.horse(f, COATS.get(culture, mounts.CHESTNUT))
    mounts.bridle(f, plume=kit.WHITE, plume_team=NATION1)
    mounts.saddle_cloth(f, kit.WHITE, NATION1, armour.GOLD, PLAIN)
    p = mounts.rider(f)
    if culture in WEST:
        kit.body(p, SKIN[culture], STEEL, shoes=kit.LEATHER, covered=True)
        armour.plate_limbs(p)
        armour.plate_cuirass(p, tassets=False)
        p.put('torso', kit.moved(kit.box((0, 0, 0), 0.10, 0.50, 0.030), kit.multiply(kit.translation((0, 1.24, 0.168)), kit.rotation(0, 0, -34))), kit.WHITE, NATION1)
        # Closed helmet with a plume streaming back
        p.put('head', kit.ball((0, 1.665, 0.0), 0.120, 0.135, 0.130, 8, 5), STEEL)
        p.put('head', kit.box((0, 1.665, 0.124), 0.16, 0.018, 0.022), (0.05, 0.05, 0.06))
        for i, (y, z) in enumerate(((1.84, -0.05), (1.82, -0.15), (1.74, -0.23))): p.put('head', kit.ball((0, y, z), 0.040, 0.050, 0.070, 5, 3), kit.WHITE, NATION2 if i % 2 else NATION1)
    else:
        CULTURES[culture].dress(p)
        MEDIEVAL_ARMS[culture][0](p)
        MEDIEVAL_ARMS[culture][1](p)
    armour.lance(p, 1.62)
    return f, RIDERS


# --- Foot of particular nations

def musketeer():
    """The King's Musketeers: blue tabard with a white cross, wide hat, boots"""
    f = Figure(GUNNER)
    kit.body(f, SKIN[''], kit.WHITE, NATION1, shoes=kit.LEATHER, covered=True)
    guns.long_coat(f, (0.64, 0.12, 0.12), PLAIN, crossbelts=None, gaiters=kit.LEATHER, breeches=(0.40, 0.30, 0.22), length=0.34)
    armour.surcoat(f, NATION1, PLAIN, length=0.34)
    f.put('torso', kit.ball((0, 1.485, 0.0), 0.155, 0.030, 0.120, 8, 3), kit.LINEN)
    for side, s in (('R', -1), ('L', 1)): f.put('shin' + side, kit.tube((s * 0.11, 0.54, 0), (s * 0.11, 0.44, 0), 0.106, 0.084, 7, caps=False), kit.LEATHER)
    kit.bobbed_hair(f, BROWN)
    armour.moustache(f, BROWN)
    guns.wide_hat(f, (0.18, 0.15, 0.14), (0.96, 0.94, 0.90), PLAIN)
    guns.musket(f, bayonet=False)
    return f, SQUAD


def janissary():
    """Ottoman: tall white felt cap falling down the back with a gold spoon-holder, long coat hitched up at the belt"""
    f = Figure(GUNNER)
    kit.body(f, SKIN['-NearEast'], kit.WHITE, NATION1, shoes=(0.78, 0.56, 0.18))
    kit.trousers(f, (0.92, 0.88, 0.80))
    armour.caftan(f, trim=armour.GOLD)
    kit.belt(f, armour.GOLD)
    armour.moustache(f, BLACK)
    white = (0.95, 0.93, 0.88)
    f.put('head', kit.tube((0, 1.690, 0.004), (0, 1.900, -0.02), 0.110, 0.088, 8), white)
    f.put('head', kit.tube((0, 1.690, 0.002), (0, 1.735, 0.0), 0.118, 0.115, 8, 1.04, caps=False), armour.GOLD)
    f.put('head', kit.box((0, 1.790, 0.108), 0.030, 0.13, 0.020), armour.GOLD)
    f.put('head', kit.moved(kit.plate([(-0.10, -0.40), (0.10, -0.40), (0.088, 0.0), (-0.088, 0.0)], 0.030), kit.multiply(kit.translation((0, 1.895, -0.055)), kit.rotation(16, 0, 0))), white)
    guns.musket(f, bayonet=False)
    f.put('hips', kit.moved(kit.tube((0, -0.26, 0), (0, 0.16, 0), 0.020, 0.018, 5), kit.multiply(kit.translation((0.215, 0.98, -0.02)), kit.rotation(38, 0, 0))), kit.LEATHER)
    return f, SQUAD


def minuteman():
    """American militia: hunting shirt or homespun, waistcoat, tricorn, powder horn"""
    f = Figure(GUNNER)
    kit.body(f, SKIN['-America'], kit.LINEN, shoes=kit.LEATHER)
    kit.trousers(f, (0.86, 0.80, 0.66))
    for side, s in (('R', -1), ('L', 1)):
        f.put('shin' + side, kit.tube((s * 0.11, 0.50, 0), (s * 0.11, 0.08, -0.01), 0.078, 0.060, 6, caps=False), (0.94, 0.92, 0.86))
        f.put('arm' + side, kit.tube((s * 0.205, 1.46, 0), (s * 0.24, 1.12, 0), 0.084, 0.064, 6, caps=False), kit.LINEN)
        f.put('fore' + side, kit.tube((s * 0.24, 1.17, 0), (s * 0.25, 1.02, 0.01), 0.066, 0.058, 6, caps=False), kit.LINEN)
    f.put('torso', kit.tube((0, 0.98, 0), (0, 1.27, 0.01), 0.164, 0.202, 8, 0.76, caps=False) + kit.tube((0, 1.27, 0.01), (0, 1.47, 0), 0.202, 0.120, 8, 0.72), kit.WHITE, NATION1)
    f.put('hips', kit.tube((0, 1.03, 0), (0, 0.84, 0), 0.166, 0.196, 8, 0.86, caps=False), kit.WHITE, NATION1)
    for y in (1.08, 1.18, 1.28): f.put('torso', kit.ball((0, y, 0.158), 0.013, 0.013, 0.010, 5, 3), armour.GOLD)
    kit.bobbed_hair(f, BROWN)
    guns.tricorn(f, (0.30, 0.22, 0.16), kit.LEATHER, PLAIN)
    f.put('hips', kit.tube((0.20, 0.98, 0.08), (0.22, 0.90, -0.02), 0.030, 0.042, 6), (0.88, 0.80, 0.62))
    f.put('hips', kit.tube((0.20, 0.98, 0.08), (0.18, 1.06, 0.13), 0.030, 0.008, 6), (0.30, 0.22, 0.15))
    f.put('torso', kit.moved(kit.box((0, 0, 0), 0.026, 0.52, 0.018), kit.multiply(kit.translation((0, 1.22, 0.168)), kit.rotation(0, 0, 30))), kit.LEATHER)
    guns.musket(f, bayonet=False, wood=(0.56, 0.36, 0.18), length=0.96)
    return f, SQUAD


def tercio():
    """Spanish pike and shot: pikemen in morion and half armour"""
    f = Figure(SPEARMAN)
    kit.body(f, SKIN['-Mediterranean'], kit.WHITE, NATION1, shoes=kit.LEATHER, covered=True)
    for side, s in (('R', -1), ('L', 1)):
        for y, r, bone, x, team in ((1.36, 0.098, 'arm', 0.215, NATION1), (1.22, 0.088, 'arm', 0.232, NATION2), (1.07, 0.070, 'fore', 0.244, NATION1)): f.put(bone + side, kit.ball((s * x, y, 0), r, 0.075, r, 7, 3), kit.WHITE, team)
        for y, r, team in ((0.82, 0.130, NATION1), (0.66, 0.112, NATION2)): f.put('leg' + side, kit.ball((s * 0.105, y, 0), r, 0.10, r, 7, 3), kit.WHITE, team)
        f.put('shin' + side, kit.tube((s * 0.11, 0.56, 0), (s * 0.11, 0.08, -0.01), 0.068, 0.046, 6, caps=False), (0.90, 0.86, 0.76))
    armour.plate_cuirass(f)
    f.put('torso', kit.ball((0, 1.490, 0.004), 0.140, 0.032, 0.120, 9, 3), (0.97, 0.96, 0.93))
    kit.beard(f, (0.18, 0.11, 0.07))
    armour.morion(f)
    armour.pike(f, length=1.70)
    return f, SQUAD


# --- Horse of particular nations

def sipahi():
    """Ottoman: mail and plate, turban helmet, lance, a round shield of wicker and silk"""
    f = Figure(LANCER, 0.88)
    f.broadside = True
    mounts.horse(f, mounts.GREY)
    mounts.saddle_cloth(f, kit.WHITE, NATION1)
    mounts.bridle(f, armour.GOLD, plume=kit.WHITE, plume_team=NATION2)
    p = mounts.rider(f)
    kit.body(p, SKIN['-NearEast'], kit.WHITE, NATION1, shoes=(0.78, 0.56, 0.18))
    kit.trousers(p, kit.WHITE)
    armour.caftan(p, trim=armour.GOLD)
    armour.mail_shirt(p)
    p.put('torso', kit.box((0, 1.27, 0.160), 0.11, 0.11, 0.02), armour.GOLD)
    armour.turban_helmet(p)
    kit.round_shield(p, 0.27)
    armour.lance(p, 1.55)
    return f, RIDERS


def hakkapeliitta():
    """Finnish light horse of Gustavus Adolphus: buff coat, pot helmet or felt hat, sword, pistols at the saddle"""
    f = Figure(RIDER, 0.88)
    f.broadside = True
    mounts.horse(f, mounts.BAY)
    mounts.saddle_cloth(f, kit.WHITE, NATION1, kit.WHITE, NATION2)
    mounts.bridle(f)
    for s in (-1, 1): f.put('body', kit.moved(kit.tube((0, -0.12, 0), (0, 0.13, 0), 0.040, 0.052, 6), kit.multiply(kit.translation((s * 0.26, 1.12, 0.26)), kit.rotation(-34, 0, 0))), kit.LEATHER)
    p = mounts.rider(f)
    buff = (0.84, 0.70, 0.42)
    kit.body(p, SKIN['-NorthEurope'], buff, shoes=kit.LEATHER, covered=True)
    guns.long_coat(p, buff, PLAIN, facing=buff, facing_team=PLAIN, crossbelts=None, breeches=(0.46, 0.38, 0.30), gaiters=kit.LEATHER, length=0.32)
    p.put('torso', kit.moved(kit.box((0, 0, 0), 0.085, 0.52, 0.030), kit.multiply(kit.translation((0, 1.24, 0.162)), kit.rotation(0, 0, -32))), kit.WHITE, NATION1)
    armour.wild_hair(p, (0.80, 0.58, 0.30))
    armour.moustache(p, (0.80, 0.58, 0.30))
    # Lobster-tailed pot
    p.put('head', kit.ball((0, 1.705, -0.004), 0.120, 0.110, 0.126, 8, 4), DARK_STEEL)
    p.put('head', kit.tube((0, 1.56, -0.09), (0, 1.68, -0.05), 0.135, 0.110, 7, 0.60, caps=False), DARK_STEEL)
    p.put('head', kit.box((0, 1.640, 0.135), 0.014, 0.12, 0.014), DARK_STEEL)
    p.put('head', kit.moved(kit.plate([(-0.095, 0), (0.095, 0), (0.060, 0.080), (-0.060, 0.080)], 0.012), kit.multiply(kit.translation((0, 1.690, 0.110)), kit.rotation(74, 0, 0))), DARK_STEEL)
    props.straight_sword(p, STEEL, length=0.78)
    return f, RIDERS


# --- Artillery and ships

def cannon():
    f = Figure(field_gun((0, 0.77, 1.08)), 1.0)
    f.broadside = True
    guns.cannon(f)
    for i, p in enumerate(mounts.crew(f)):
        kit.body(p, SKIN[''], kit.WHITE, NATION1, shoes=kit.BLACK, covered=True)
        guns.long_coat(p, crossbelts=None)
        kit.short_hair(p, BROWN)
        guns.tricorn(p)
    return f, WHOLE


def _sail_ship(size=1.10, rowlock=(0.36, 0.30), crew_at=(0, 0.50, 0.42)): return Figure(ship(rowlock=rowlock, crew_at=crew_at, crew_size=0.34, sail_at=(0, 0.5, 0), guns=[(0.30, 0.50)]), size)


def _crew(f, captain_at, others, helm_at, cloth=kit.WHITE, team=NATION1, hat=guns.tricorn):
    p = ships.leader(f, captain_at, 0.34)
    ships.sailor(p, cloth=cloth, team=team)
    hat(p)
    for at in others: ships.deckhand(f, at, 0.32, cloth=kit.LINEN, team=PLAIN)
    ships.steersman(f, helm_at, 0.32, cloth=cloth, team=team)


def caravel():
    """Portuguese type: small, high-sterned, lateen sails and a cross in the nation's colour"""
    f = _sail_ship(1.06, crew_at=(0, 0.40, 0.44))
    f.broadside = True
    st = [(-0.98, 0.15, 0.14, 0.80), (-0.76, 0.27, -0.03, 0.68), (-0.30, 0.34, -0.12, 0.46), (0.28, 0.33, -0.12, 0.44), (0.74, 0.22, -0.04, 0.54), (1.02, 0.05, 0.16, 0.70)]
    ships.hull(f, st, (0.52, 0.34, 0.20))
    x_at = ships.width_at(st)
    ships.gun_deck(f, (-0.24, 0.0, 0.24), x_at, 0.25)
    ships.broadside(f, (-0.12, 0.14), x_at, 0.25)
    ships.stern_gallery(f, -0.99, 0.62, 0.15, 0.26)
    ships.bowsprit(f, 0.66, 0.94, 0.42)
    ships.square_rig(f, 0.44, 0.40, 1.42, 0.86, 2, striped=1)
    ships.shrouds(f, 0.44, 0.48, 1.2, 0.30)
    for z, top, length in ((-0.12, 1.50, 1.05), (-0.66, 1.22, 0.74)):
        ships.mast(f, z, 0.44, top, 0.026)
        ships.lateen_sail(f, z, 0.86 if z > -0.5 else 0.98, top + 0.14, length)
    _crew(f, (0, 0.34, 0.24), [(-0.14, 0.40, 0.02), (0.14, 0.38, -0.20)], (0, 0.62, -0.74))
    return f, WHOLE


def turtle_ship():
    """Geobukseon: iron-spiked roof over the whole deck, dragon's head at the bow, oars and two junk sails"""
    f = Figure(ship(rowlock=(0.40, 0.26), crew_at=(0, 0.6, -0.8), crew_size=0.34, sail_at=(0, 0.6, 0), guns=[(0.30, 0.50)]), 1.10)
    f.broadside = True
    st = [(-1.02, 0.24, 0.12, 0.46), (-0.76, 0.36, -0.02, 0.42), (-0.20, 0.42, -0.11, 0.40), (0.36, 0.42, -0.11, 0.40), (0.84, 0.34, -0.02, 0.42), (1.00, 0.27, 0.10, 0.44)]
    ships.hull(f, st, (0.46, 0.29, 0.17))
    x_at = ships.width_at(st)
    ships.gun_deck(f, (-0.56, -0.34, -0.12, 0.10, 0.32, 0.54), x_at, 0.30, 0.050)
    ships.broadside(f, (-0.34, 0.10, 0.54), x_at, 0.30)
    roof = [(-0.98, 0.25, 0.46, 0.60), (-0.60, 0.42, 0.42, 0.74), (0.0, 0.46, 0.40, 0.79), (0.60, 0.43, 0.42, 0.74), (0.96, 0.29, 0.44, 0.60)]
    rows = [[(w * kit.cos(a), y + (top - y) * kit.sin(a), z) for a in (kit.pi * i / 6 for i in range(7))] for z, w, y, top in roof]
    f.put('hull', kit.skin([row[::-1] for row in rows], close=False, caps=False), (0.36, 0.40, 0.38))
    for k, (za, zb) in enumerate(((-0.80, 0.80),)):
        for i in range(9):
            z = za + (zb - za) * i / 8
            w, y, top = 0.44 - 0.12 * abs(z), 0.41, 0.78 - 0.10 * abs(z)
            for a in (0.75, 1.25, 1.89, 2.39):
                base = (w * kit.cos(a), y + (top - y) * kit.sin(a), z)
                f.put('hull', kit.tube(base, (base[0] * 1.18, base[1] + 0.075, z), 0.016, 0.0, 3, caps=False), STEEL)
    # Dragon
    green = (0.24, 0.50, 0.30)
    f.put('hull', kit.tube((0, 0.42, 0.96), (0, 0.66, 1.14), 0.085, 0.068, 7), green)
    f.put('hull', kit.ball((0, 0.70, 1.20), 0.092, 0.080, 0.125, 7, 4), green)
    f.put('hull', kit.box((0, 0.665, 1.31), 0.10, 0.030, 0.13), (0.72, 0.16, 0.12))
    for s in (-1, 1):
        f.put('hull', kit.ball((s * 0.060, 0.755, 1.25), 0.024, 0.026, 0.022, 5, 3), armour.GOLD)
        f.put('hull', kit.tube((s * 0.045, 0.76, 1.14), (s * 0.085, 0.90, 1.02), 0.022, 0.0, 4), armour.GOLD)
    ships.oars(f, [-0.50 + 0.20 * i for i in range(6)], (0.42, 0.26), 0.48)
    for z, top in ((0.34, 1.52), (-0.34, 1.42)):
        ships.mast(f, z, 0.74, top, 0.028)
        ships.square_sail(f, z + 0.03, 0.96, top - 0.06, 0.62, (0.86, 0.76, 0.54), belly=0.05)
        for y in (1.08, 1.20, 1.32): f.put('sail', kit.box((0, y, z + 0.075), 0.60, 0.012, 0.014), kit.WOOD)
    props.standard(f, 'hull', (0, 0.56, -0.96), 1.20, 0.34)
    return f, WHOLE


def privateer():
    """Fast two-masted raider with raked masts"""
    f = _sail_ship(1.08, crew_at=(0, 0.36, 0.52))
    f.broadside = True
    st = [(-1.02, 0.13, 0.18, 0.54), (-0.76, 0.25, -0.02, 0.47), (-0.28, 0.31, -0.11, 0.40), (0.32, 0.30, -0.11, 0.40), (0.78, 0.19, -0.04, 0.46), (1.08, 0.03, 0.18, 0.58)]
    ships.hull(f, st, (0.20, 0.17, 0.16))
    x_at = ships.width_at(st)
    ships.gun_deck(f, (-0.46, -0.23, 0.0, 0.23, 0.46), x_at, 0.23)
    ships.broadside(f, (-0.23, 0.10, 0.40), x_at, 0.23)
    ships.stern_gallery(f, -1.02, 0.42, 0.13, 0.18)
    ships.bowsprit(f, 0.55, 1.00, 0.52)
    ships.square_rig(f, 0.34, 0.36, 1.46, 0.88, 3)
    ships.square_rig(f, -0.34, 0.36, 1.52, 0.86, 3, flag=False)
    ships.spanker(f, -0.40, 0.58, 1.12, 0.62, kit.WHITE, NATION1)
    for z in (0.34, -0.34): ships.shrouds(f, z, 0.44, 1.2, 0.29)
    ships.jib(f, (0, 0.62, 1.10), (0, 1.26, 0.40), (0.10, 0.60, 0.50))
    props.standard(f, 'hull', (0, 0.50, -1.00), 0.98, 0.30)
    _crew(f, (0, 0.36, 0.62), [(-0.12, 0.36, 0.06), (0.13, 0.36, -0.08), (-0.12, 0.38, -0.52)], (0, 0.42, -0.76), kit.WHITE, NATION1, lambda p: kit.headband(p, kit.WHITE, NATION2))
    return f, WHOLE


def sea_beggar():
    """Dutch flyboat: shallow and tubby, a high narrow stern, gaff mainsail and a great flag"""
    f = _sail_ship(1.04, crew_at=(0, 0.36, 0.50))
    f.broadside = True
    st = [(-0.92, 0.17, 0.10, 0.84), (-0.70, 0.29, -0.04, 0.64), (-0.26, 0.37, -0.11, 0.44), (0.28, 0.37, -0.11, 0.42), (0.70, 0.28, -0.05, 0.50), (0.94, 0.10, 0.12, 0.64)]
    ships.hull(f, st, (0.66, 0.44, 0.24))
    x_at = ships.width_at(st)
    ships.gun_deck(f, (-0.36, -0.12, 0.12, 0.36), x_at, 0.24)
    ships.broadside(f, (-0.24, 0.10), x_at, 0.24)
    ships.stern_gallery(f, -0.93, 0.62, 0.17, 0.30, (0.30, 0.50, 0.34))
    ships.bowsprit(f, 0.60, 0.88, 0.44)
    ships.square_rig(f, 0.42, 0.38, 1.36, 0.80, 2, NATION1, color=kit.WHITE)
    ships.mast(f, -0.14, 0.40, 1.58, 0.030)
    ships.spanker(f, -0.16, 0.66, 1.34, 0.70)
    ships.square_sail(f, -0.10, 1.10, 1.46, 0.70, belly=0.08)
    ships.shrouds(f, -0.14, 0.46, 1.4, 0.34)
    ships.jib(f, (0, 0.72, 1.12), (0, 1.24, 0.46), (0.10, 0.62, 0.54), kit.WHITE, NATION2)
    # Leeboards, as on every Dutch coaster
    for s in (-1, 1): f.put('hull', kit.moved(kit.plate(kit.ring_points(0.13, 0.20, 9), 0.028), kit.multiply(kit.translation((s * 0.392, 0.12, -0.04)), kit.rotation(0, 90, 0))), kit.DARK_WOOD)
    props.standard(f, 'hull', (0, 0.80, -0.90), 1.42, 0.44)
    _crew(f, (0, 0.38, 0.58), [(-0.15, 0.38, 0.06), (0.15, 0.40, -0.32)], (0, 0.62, -0.68), hat=guns.wide_hat)
    return f, WHOLE


def _man_of_war(size, decks, st, hull_color, stripe, masts, yards):
    f = _sail_ship(size, crew_at=(0, st[2][3] - 0.04, 0.58))
    f.broadside = True
    ships.hull(f, st, hull_color, armour.GOLD, PLAIN, band_height=0.04)
    x_at = ships.width_at(st)
    for y in decks:
        for s in (-1, 1):
            rows = [[(s * (x_at(z) + 0.004), y - 0.055, z), (s * (x_at(z) + 0.006), y + 0.055, z)] for z in (-0.92, -0.70, -0.30, 0.30, 0.70, 0.92)]
            f.put('hull', kit.skin(rows, close=False, caps=False), *stripe)
        ships.gun_deck(f, [-0.66 + 0.19 * i for i in range(8)], x_at, y, 0.050)
        if y == decks[len(decks) // 2]: ships.broadside(f, (-0.45, 0.0, 0.45), x_at, y)
    top = st[2][3]
    ships.stern_gallery(f, st[0][0] - 0.005, (decks[0] + st[0][3]) / 2, st[0][1], st[0][3] - decks[0])
    ships.bowsprit(f, st[-1][3] - 0.04, st[-1][0] - 0.06, 0.56)
    for (z, height), width in zip(masts, yards):
        ships.square_rig(f, z, top, height, width, 3)
        ships.shrouds(f, z, top + 0.06, height * 0.8, x_at(z) - 0.02)
    ships.spanker(f, masts[-1][0] - 0.03, top + 0.18, top + 0.58, 0.46)
    ships.jib(f, (0, st[-1][3] + 0.16, st[-1][0] + 0.36), (0, masts[0][1] * 0.86, masts[0][0] + 0.05), (0.10, top + 0.16, masts[0][0] + 0.16))
    props.standard(f, 'hull', (0, st[0][3] - 0.06, st[0][0] + 0.04), st[0][3] + 0.52, 0.44)
    _crew(f, (0, top - 0.02, 0.64), [(-0.14, top, 0.18), (0.14, top, 0.02), (-0.14, top, -0.24)], (0, st[1][3] - 0.04, st[1][0]))
    return f


def frigate():
    f = _man_of_war(1.08, (0.27,), [(-1.10, 0.20, 0.10, 0.70), (-0.82, 0.29, -0.03, 0.58), (-0.30, 0.345, -0.12, 0.50), (0.34, 0.345, -0.12, 0.50), (0.84, 0.23, -0.05, 0.56), (1.12, 0.05, 0.14, 0.68)],
                    (0.40, 0.25, 0.15), (kit.WHITE, NATION1), ((0.62, 1.48), (0.02, 1.66), (-0.62, 1.40)), (0.84, 0.94, 0.72))
    return f, WHOLE


def ship_of_the_line():
    """British first-rate in Nelson's chequer: black hull, yellow bands along three gun decks"""
    f = _man_of_war(1.12, (0.20, 0.35, 0.50), [(-1.14, 0.25, 0.08, 0.90), (-0.86, 0.35, -0.04, 0.76), (-0.30, 0.40, -0.13, 0.66), (0.36, 0.40, -0.13, 0.66), (0.86, 0.29, -0.06, 0.72), (1.14, 0.09, 0.12, 0.84)],
                    (0.13, 0.12, 0.13), ((0.84, 0.66, 0.28), PLAIN), ((0.62, 1.66), (0.02, 1.84), (-0.64, 1.54)), (0.96, 1.06, 0.80))
    return f, WHOLE


def merchantman(military):
    """Transport of the age of sail: a tubby three-master, with ports and soldiers when it carries troops"""
    st = [(-0.98, 0.20, 0.10, 0.74), (-0.74, 0.31, -0.04, 0.60), (-0.28, 0.37, -0.12, 0.44), (0.30, 0.37, -0.12, 0.44), (0.76, 0.26, -0.05, 0.52), (1.02, 0.07, 0.14, 0.66)]
    f = _sail_ship(1.06, crew_at=(0, 0.40, 0.56))
    f.broadside = True
    ships.hull(f, st, (0.54, 0.36, 0.20))
    x_at = ships.width_at(st)
    if military:
        ships.gun_deck(f, (-0.40, -0.14, 0.12, 0.38), x_at, 0.24)
        ships.broadside(f, (-0.14, 0.38), x_at, 0.24)
    ships.stern_gallery(f, -0.99, 0.56, 0.20, 0.26)
    ships.bowsprit(f, 0.62, 0.94, 0.46)
    for z, top, width, courses in ((0.50, 1.34, 0.84, 2), (-0.06, 1.50, 0.98, 2)):
        ships.square_rig(f, z, 0.42, top, width, courses, striped=1 if military else 0)
        ships.shrouds(f, z, 0.46, top * 0.8, 0.34)
    ships.spanker(f, -0.60, 0.72, 1.10, 0.42)
    ships.mast(f, -0.58, 0.44, 1.22, 0.022)
    props.standard(f, 'hull', (0, 0.70, -0.96), 1.22, 0.34)
    if not military:
        for x, z, c in ((-0.14, 0.24, kit.WOOD), (0.13, 0.20, (0.66, 0.50, 0.30)), (0.12, -0.32, kit.DARK_WOOD)): f.put('hull', kit.box((x, 0.47, z), 0.17, 0.13, 0.16), c)
    _crew(f, (0, 0.38, 0.62), [(-0.15, 0.40, 0.06), (0.15, 0.40, -0.10)] if not military else [], (0, 0.56, -0.74))
    if military:
        for x, z in ((-0.17, 0.26), (0.17, 0.22), (-0.17, -0.26), (0.17, -0.30)): ships.deckhand(f, (x, 0.40, z), 0.34, hair=(0.15, 0.13, 0.13))
    return f, WHOLE


UNITS = {
    'EmbarkedUnit-Civilian-Sail': lambda: merchantman(False), 'EmbarkedUnit-Military-Sail': lambda: merchantman(True),
    'Musketeer': musketeer, 'Janissary': janissary, 'Minuteman': minuteman, 'Tercio': tercio, 'Sipahi': sipahi, 'Hakkapeliitta': hakkapeliitta, 'Cannon': cannon,
    'Caravel': caravel, 'Turtle Ship': turtle_ship, 'Privateer': privateer, 'Sea Beggar': sea_beggar, 'Frigate': frigate, 'Ship of the Line': ship_of_the_line,
}
for _role in (musketman, lancer):
    for _culture in CULTURES:
        UNITS[_role.__name__.title() + _culture] = lambda role=_role, culture=_culture: role(culture)

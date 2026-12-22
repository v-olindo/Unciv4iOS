"""Units of the Atomic era. See units.py."""
import guns
import kit
import planes
import vehicles
from figure import NATION1, NATION2, PLAIN, SQUAD, Figure
from modern import OLIVE, SECOND_WAR, TAN, _crewed, soldier
from rigs import AUTOMATIC, field_gun

ELITE = ('', '-America', '-England', '-Germany', '-France', '-Russia', '-Japan', '-China', '-SouthAsia', '-NearEast', '-SubSaharan', '-Mesoamerica', '-Oceania')


def marine(key):
    """Lands first: life belt, camouflaged helmet cover, submachine gun"""
    f = Figure(AUTOMATIC)
    face, color, helmet, details = SECOND_WAR.get(key, SECOND_WAR[''])
    soldier(f, (face, (0.50, 0.53, 0.36), guns.m1_helmet if key in ('', '-America') else helmet, {**details, 'boots': (0.42, 0.27, 0.16)}))
    for x, y in ((-0.07, 1.78), (0.06, 1.755), (0.0, 1.80), (-0.03, 1.73)): f.put('head', kit.spot((x, y, 0.115 - abs(x) * 0.4 - (y - 1.73) * 0.9), (x * 3, 0.6, 1), 0.030), (0.30, 0.24, 0.15))
    f.put('hips', kit.tube((0, 0.985, 0), (0, 1.055, 0), 0.215, 0.215, 9, 0.86), (0.66, 0.62, 0.46))
    f.put('hips', kit.tube((0, 1.000, 0), (0, 1.040, 0), 0.219, 0.219, 9, 0.86, caps=False), kit.WHITE, NATION1)
    guns.smg(f)
    return f, SQUAD


def paratrooper(key):
    """Rimless helmet with a chin strap, smock, beret-coloured scarf, main and reserve parachutes"""
    f = Figure(AUTOMATIC)
    face, color, _, details = SECOND_WAR.get(key, SECOND_WAR[''])
    smock = {'-Germany': (0.44, 0.50, 0.42), '-England': (0.50, 0.47, 0.30), '-Russia': (0.42, 0.50, 0.56), '-Japan': TAN}.get(key, (0.56, 0.52, 0.36))
    soldier(f, (face, smock, lambda g: None, {**details, 'length': 0.36, 'pack': False}))
    f.put('head', kit.ball((0, 1.712, -0.002), 0.124, 0.116, 0.130, 9, 4), kit.scale(smock, 0.78))
    guns._helmet_band(f, 1.676, 0.125)
    for s in (-1, 1): f.put('head', kit.box((s * 0.096, 1.590, 0.035), 0.012, 0.16, 0.022), (0.30, 0.20, 0.12))
    f.put('torso', kit.box((0, 1.24, -0.225), 0.34, 0.42, 0.15), (0.72, 0.70, 0.52))
    f.put('torso', kit.box((0, 1.30, -0.305), 0.26, 0.17, 0.02), kit.WHITE, NATION1)
    f.put('hips', kit.box((0, 1.03, 0.225), 0.28, 0.16, 0.11), (0.72, 0.70, 0.52))
    f.put('torso', kit.ball((0, 1.485, 0.02), 0.115, 0.045, 0.105, 7, 3), kit.WHITE, NATION1)
    for s in (-1, 1): f.put('torso', kit.moved(kit.box((0, 0, 0), 0.034, 0.44, 0.022), kit.multiply(kit.translation((s * 0.055, 1.24, 0.168)), kit.rotation(0, 0, s * 12))), (0.86, 0.84, 0.70))
    guns.smg(f, drum=key == '-Russia')
    return f, SQUAD


def anti_tank_gun(): return _crewed(field_gun((0, 0.74, 1.60), 0.16, jump=3), guns.anti_tank_gun, SECOND_WAR[''], 0.98)


UNITS = {
    'Fighter': planes.mustang, 'Fighter-America': planes.mustang, 'Fighter-England': planes.spitfire, 'Fighter-Germany': planes.messerschmitt, 'Fighter-Austria': planes.messerschmitt,
    'Fighter-Russia': planes.yak, 'Fighter-France': planes.dewoitine, 'Fighter-Mediterranean': planes.dewoitine, 'Zero': planes.zero,
    'Bomber': planes.mitchell, 'Bomber-England': planes.lancaster, 'Bomber-Germany': planes.heinkel, 'Bomber-Austria': planes.heinkel, 'B17': planes.b17, 'Atomic Bomb': planes.atomic_bomber,
    'Tank': vehicles.sherman, 'Tank-America': vehicles.sherman, 'Tank-Russia': vehicles.t34, 'Tank-China': vehicles.t34, 'Tank-Steppe': vehicles.t34, 'Tank-England': vehicles.churchill,
    'Tank-Japan': vehicles.chi_ha, 'Tank-France': vehicles.char_b1, 'Tank-Austria': vehicles.panther, 'Panzer': vehicles.panther,
    'Anti-Tank Gun': anti_tank_gun, 'Rocket Artillery': vehicles.rocket_launcher, 'Rocket Artillery-Russia': lambda: vehicles.rocket_launcher(True), 'Rocket Artillery-China': lambda: vehicles.rocket_launcher(True),
    'Mobile SAM': vehicles.sam_launcher, 'Helicopter Gunship': planes.gunship, 'Helicopter Gunship-Russia': lambda: planes.gunship(True), 'Helicopter Gunship-China': lambda: planes.gunship(True),
}
for _role in (marine, paratrooper):
    for _key in ELITE: UNITS[_role.__name__.title() + _key] = lambda role=_role, key=_key: role(key)

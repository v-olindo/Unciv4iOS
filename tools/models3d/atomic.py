"""Units of the Atomic era. See units.py."""
import guns
import kit
import modern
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
    guns.cloth_cover(f)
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
    guns.rimless_helmet(f, kit.scale(smock, 0.78))
    f.put('torso', kit.box((0, 1.24, -0.225), 0.34, 0.42, 0.15), (0.72, 0.70, 0.52))
    f.put('torso', kit.box((0, 1.30, -0.305), 0.26, 0.17, 0.02), kit.WHITE, NATION1)
    f.put('hips', kit.box((0, 1.03, 0.225), 0.28, 0.16, 0.11), (0.72, 0.70, 0.52))
    kit.neck_cloth(f)
    if hasattr(f, 'shell'): guns.harness(f)
    for s in () if hasattr(f, 'shell') else (-1, 1): f.put('torso', kit.moved(kit.box((0, 0, 0), 0.034, 0.44, 0.022), kit.multiply(kit.translation((s * 0.055, 1.24, 0.168)), kit.rotation(0, 0, s * 12))), (0.86, 0.84, 0.70))
    guns.smg(f, drum=key == '-Russia')
    return f, SQUAD


def anti_tank_gun(): return _crewed(field_gun((0, 0.50, 1.66), 0.16, jump=2, hands=((-0.16, 0.50, 0.06), (-0.08, 0.53, -0.03)), at=(0.30, -0.38), kneel=True, axle=(0.215, 0.44)), modern._real('anti_tank', guns.anti_tank_gun), SECOND_WAR[''], 0.98)


UNITS = {
    'Fighter': planes.mustang, 'Fighter-America': planes.mustang, 'Fighter-England': planes.spitfire, 'Fighter-Germany': planes.messerschmitt, 'Fighter-Austria': planes.messerschmitt,
    'Fighter-Russia': planes.yak, 'Fighter-France': planes.dewoitine, 'Fighter-Mediterranean': planes.dewoitine, 'Zero': planes.zero,
    'Bomber': planes.mitchell, 'Bomber-England': planes.lancaster, 'Bomber-Germany': planes.heinkel, 'Bomber-Austria': planes.heinkel, 'B17': planes.b17, 'Atomic Bomb': planes.atomic_bomber,
    'Tank': vehicles.sherman, 'Tank-America': vehicles.sherman, 'Tank-Russia': vehicles.t34, 'Tank-China': vehicles.t34, 'Tank-Steppe': vehicles.t34, 'Tank-England': vehicles.churchill,
    'Tank-Japan': vehicles.chi_ha, 'Tank-France': vehicles.char_b1, 'Tank-Austria': vehicles.panther, 'Panzer': vehicles.panther,
    'Anti-Tank Gun': anti_tank_gun, 'Rocket Artillery': vehicles.rocket_launcher, 'Rocket Artillery-Russia': vehicles.rocket_truck, 'Rocket Artillery-China': vehicles.rocket_truck,
    'Mobile SAM': vehicles.sam_launcher, 'Helicopter Gunship': planes.gunship, 'Helicopter Gunship-Russia': lambda: planes.gunship(True), 'Helicopter Gunship-China': planes.gunship,
}
for _role in (marine, paratrooper):
    for _key in ELITE: UNITS[_role.__name__.title() + _key] = lambda role=_role, key=_key: role(key)

"""Units of the Information era. See units.py."""
import rigs
import geometry
import guns
import kit
import planes
import props
import ships
import vehicles
from figure import NATION1, NATION2, PLAIN, WHOLE, Figure
from geometry import loft
from modern import _warship
from rigs import ROBOT, ship
from ships import SEA_GREY


def giant_death_robot():
    """Three storeys of armour plate: gun arm, missile racks on the shoulders, one eye"""
    if geometry.LEVEL and rigs.REALISTIC:
        import real_steel
        return real_steel.giant_death_robot()
    f = Figure(ROBOT, 1.75)
    steel, dark, light = (0.52, 0.55, 0.60), (0.22, 0.23, 0.27), (0.68, 0.71, 0.75)
    f.put('hips', kit.box((0, 0.93, 0), 0.30, 0.16, 0.22), dark)
    f.put('hips', kit.box((0, 0.90, 0.115), 0.13, 0.18, 0.04), kit.WHITE, NATION1)
    f.put('torso', loft([(1.22, -0.17, 0.17, 0.16), (1.25, -0.10, 0.235, 0.22), (1.25, 0.08, 0.235, 0.22), (1.22, 0.17, 0.15, 0.14)], 8), steel)
    f.put('torso', kit.box((0, 1.03, 0), 0.22, 0.10, 0.16), dark)
    f.put('torso', kit.box((0, 1.25, 0.165), 0.20, 0.17, 0.05), kit.WHITE, NATION1)
    f.put('torso', kit.tube((0, 1.25, 0.18), (0, 1.25, 0.20), 0.055, 0.055, 8), (0.55, 0.90, 1.0))
    for s in (-1, 1):
        f.put('torso', kit.tube((s * 0.09, 1.10, -0.20), (s * 0.09, 1.42, -0.22), 0.045, 0.040, 7), dark)
        f.put('torso', kit.box((s * 0.215, 1.545, -0.01), 0.15, 0.13, 0.24), light)
        for i in range(2):
            for j in range(2): f.put('torso', kit.tube((s * (0.18 + 0.07 * i), 1.52 + 0.055 * j, 0.10), (s * (0.18 + 0.07 * i), 1.52 + 0.055 * j, 0.155), 0.024, 0.010, 6), (0.80, 0.26, 0.18))
        f.put('torso', kit.box((s * 0.215, 1.615, -0.01), 0.15, 0.012, 0.10), kit.WHITE, NATION1)
    f.put('head', kit.box((0, 1.60, 0.0), 0.15, 0.13, 0.16), steel)
    f.put('head', kit.box((0, 1.605, 0.082), 0.125, 0.030, 0.012), (1.0, 0.25, 0.15))
    f.put('head', kit.box((0, 1.675, -0.01), 0.05, 0.03, 0.13), kit.WHITE, NATION2)
    f.put('head', kit.tube((0.06, 1.66, -0.04), (0.075, 1.80, -0.05), 0.008, 0.004, 4), dark)
    for side, s in (('R', -1), ('L', 1)):
        f.put('arm' + side, kit.ball((s * 0.225, 1.41, 0), 0.090, 0.090, 0.095, 8, 4), light)
        f.put('arm' + side, kit.box((s * 0.250, 1.43, 0), 0.10, 0.13, 0.19), kit.WHITE, NATION1)
        f.put('arm' + side, kit.tube((s * 0.225, 1.38, 0), (s * 0.24, 1.15, 0), 0.055, 0.050, 7), dark)
        f.put('fore' + side, kit.tube((s * 0.24, 1.18, 0), (s * 0.25, 0.90, 0.01), 0.078, 0.066, 7), steel)
        f.put('fore' + side, kit.box((s * 0.25, 0.86, 0.015), 0.09, 0.10, 0.09), dark)
        f.put('leg' + side, kit.tube((s * 0.095, 0.93, 0), (s * 0.11, 0.52, 0), 0.098, 0.082, 7), steel)
        f.put('leg' + side, kit.box((s * 0.105, 0.72, 0.075), 0.12, 0.24, 0.05), light)
        f.put('shin' + side, kit.ball((s * 0.11, 0.50, 0.02), 0.075, 0.070, 0.085, 7, 4), dark)
        f.put('shin' + side, kit.tube((s * 0.11, 0.48, 0), (s * 0.11, 0.10, -0.01), 0.074, 0.105, 7), steel)
        f.put('shin' + side, kit.box((s * 0.11, 0.30, 0.085), 0.12, 0.26, 0.05), kit.WHITE, NATION1)
        f.put('shin' + side, kit.box((s * 0.11, 0.045, 0.045), 0.17, 0.09, 0.33), dark)
    at = guns._level(4)
    for i in range(5):
        a = 2 * kit.pi * i / 5
        f.hold('foreR', kit.tube((0.030 * kit.cos(a), 0.030 * kit.sin(a), 0.05), (0.030 * kit.cos(a), 0.030 * kit.sin(a), 0.44), 0.012, 0.012, 5), guns.GUNMETAL, at=at)
    f.hold('foreR', kit.tube((0, 0, -0.10), (0, 0, 0.12), 0.075, 0.066, 8), steel, at=at)
    for z in (0.22, 0.40): f.hold('foreR', kit.tube((0, 0, z), (0, 0, z + 0.022), 0.050, 0.050, 8), light, at=at)
    guns._flash(f, at, 0.44, 1.3, False)
    return f, WHOLE


def missile_cruiser():
    """Aegis pattern: high, slab-sided superstructure with flat radar panels, vertical launch cells, helicopter deck"""
    if geometry.LEVEL:
        import real_navy
        return real_navy.real('burke')
    f = _warship(1.12)
    st = [(-1.22, 0.13, 0.02, 0.25), (-0.94, 0.19, -0.06, 0.25), (-0.40, 0.215, -0.11, 0.26), (0.36, 0.205, -0.11, 0.29), (0.86, 0.115, -0.07, 0.34), (1.24, 0.012, 0.06, 0.42)]
    ships.steel_hull(f, st, (0.62, 0.66, 0.70), (0.38, 0.41, 0.43))
    c = (0.64, 0.68, 0.72)
    ships.gun_turret(f, 0.82, 0.335, 1, 1, 0.70, c)
    f.put('hull', kit.box((0, 0.315, 0.58), 0.17, 0.022, 0.18), (0.30, 0.32, 0.35))
    for i in range(3):
        for j in range(3): f.put('hull', kit.box((-0.052 + 0.052 * i, 0.329, 0.525 + 0.052 * j), 0.036, 0.006, 0.036), (0.74, 0.77, 0.80))
    # Sloping deckhouse
    def house(z0, z1, y0, y1, w0, w1, lean=0.05):
        low = [(-w0, y0, z0), (w0, y0, z0), (w0, y0, z1), (-w0, y0, z1)]
        high = [(-w1, y1, z0 + lean), (w1, y1, z0 + lean), (w1, y1, z1 - lean), (-w1, y1, z1 - lean)]
        f.put('hull', kit.skin([low[::-1], high[::-1]]), c)
    house(0.08, 0.46, 0.27, 0.56, 0.200, 0.150)
    house(0.14, 0.38, 0.56, 0.66, 0.140, 0.120, 0.02)
    f.put('hull', kit.box((0, 0.615, 0.375), 0.22, 0.030, 0.012), (0.12, 0.16, 0.20))
    for s in (-1, 1): f.put('hull', kit.moved(kit.plate(kit.ring_points(0.062, 0.062, 8), 0.010), kit.multiply(kit.translation((s * 0.105, 0.44, 0.425)), kit.rotation(-10, s * 24, 0))), (0.84, 0.86, 0.88))
    house(-0.62, -0.22, 0.25, 0.44, 0.185, 0.155)
    for z in (0.0, -0.32):
        f.put('hull', kit.box((0, 0.46 if z else 0.38, z), 0.17, 0.24, 0.15), c)
        f.put('hull', kit.box((0, 0.585 if z else 0.505, z), 0.15, 0.03, 0.13), (0.14, 0.14, 0.15))
    ships.lattice_mast(f, 0.10, 0.60, 1.10, 0.15, True, c)
    ships.lattice_mast(f, -0.20, 0.44, 0.86, 0.11, False, c)
    for s in (-1, 1): f.put('hull', kit.ball((s * 0.10, 0.70, 0.18), 0.042, 0.050, 0.042, 7, 4), (0.90, 0.91, 0.92))
    # Helicopter deck
    f.put('hull', kit.tube((0, 0.256, -0.92), (0, 0.260, -0.92), 0.135, 0.135, 12), (0.30, 0.33, 0.35))
    f.put('hull', kit.tube((0, 0.258, -0.92), (0, 0.263, -0.92), 0.105, 0.105, 12), kit.WHITE, NATION1)
    f.put('hull', kit.box((0, 0.266, -0.92), 0.020, 0.004, 0.13), kit.WHITE, NATION2)
    props.standard(f, 'hull', (0, 0.24, -1.18), 0.54, 0.22)
    # A missile leaving its cell
    f.put('flash', kit.tube((0, 0.62, 0.58), (0, 1.02, 0.60), 0.026, 0.024, 6), (0.93, 0.93, 0.92))
    f.put('flash', kit.tube((0, 1.02, 0.60), (0, 1.12, 0.605), 0.024, 0.0, 6), kit.WHITE, NATION1)
    f.put('flash', kit.tube((0, 0.62, 0.58), (0, 0.30, 0.575), 0.045, 0.0, 6), guns.FIRE)
    for y, r in ((0.40, 0.085), (0.34, 0.110)): f.put('flash', kit.ball((0.05 * (1 if y > 0.36 else -1), y, 0.58), r, r * 0.7, r, 6, 4), guns.SMOKE)
    return f, WHOLE


def nuclear_submarine():
    """Teardrop hull almost awash, tall sail with planes, a row of missile hatches"""
    if geometry.LEVEL:
        import real_navy
        return real_navy.real('ohio')
    f = Figure(ship(rowlock=(0.2, 0.1), crew_at=(0, 0.52, 0.36), crew_size=0.15, sail_at=(0, 0.3, 0), guns=[(0.30, 0.55)]), 1.10)
    f.broadside = f.painted = True
    black = (0.20, 0.22, 0.25)
    f.put('hull', loft([(0.02, -1.26, 0.012, 0.012), (0.02, -1.00, 0.085, 0.085), (0.02, -0.55, 0.175, 0.165), (0.02, 0.60, 0.185, 0.175), (0.02, 0.98, 0.135, 0.130), (0.02, 1.18, 0.030, 0.030)], 10), black)
    f.put('hull', loft([(0.32, 0.14, 0.018, 0.16), (0.32, 0.24, 0.052, 0.17), (0.32, 0.44, 0.048, 0.17), (0.32, 0.54, 0.012, 0.16)], 8), black)
    for s in (-1, 1):
        f.put('hull', kit.box((s * 0.16, 0.38, 0.35), 0.24, 0.014, 0.11), black)
        f.put('hull', kit.box((s * 0.053, 0.32, 0.34), 0.010, 0.12, 0.13), kit.WHITE, NATION1)
        f.put('hull', kit.box((s * 0.056, 0.32, 0.34), 0.010, 0.06, 0.065), kit.WHITE, NATION2)
        for i in range(5): f.put('hull', kit.tube((s * 0.055, 0.180, -0.02 - 0.13 * i), (s * 0.057, 0.197, -0.02 - 0.13 * i), 0.042, 0.042, 7), (0.32, 0.34, 0.38))
        f.put('hull', kit.box((s * 0.16, 0.02, -1.06), 0.26, 0.014, 0.11), black)
    f.put('hull', kit.skin([[(0, 0.05, -0.94), (0, 0.05, -1.16)], [(0, 0.34, -1.04), (0, 0.34, -1.16)]], close=False, caps=False), black)
    f.put('hull', kit.box((0, 0.30, -1.10), 0.018, 0.06, 0.10), kit.WHITE, NATION1)
    for x, top in ((0.0, 0.78), (0.015, 0.68)): f.put('hull', kit.tube((x, 0.46, 0.34 - x * 4), (x, top, 0.34 - x * 4), 0.009, 0.007, 4), guns.GUNMETAL)
    f.put('flash', kit.tube((0.055, 0.62, -0.28), (0.055, 1.04, -0.28), 0.040, 0.038, 7), (0.93, 0.93, 0.92))
    f.put('flash', kit.tube((0.055, 1.04, -0.28), (0.055, 1.16, -0.28), 0.038, 0.0, 7), kit.WHITE, NATION1)
    f.put('flash', kit.tube((0.055, 0.62, -0.28), (0.055, 0.24, -0.28), 0.060, 0.0, 7), guns.FIRE)
    for x, y, r in ((0.10, 0.30, 0.10), (-0.02, 0.24, 0.12)): f.put('flash', kit.ball((x, y, -0.28), r, r * 0.7, r, 6, 4), guns.SMOKE)
    return f, WHOLE


UNITS = {
    'Giant Death Robot': giant_death_robot, 'Missile Cruiser': missile_cruiser, 'Nuclear Submarine': nuclear_submarine, 'Guided Missile': planes.missile, 'Nuclear Missile': lambda: planes.missile(True),
    'Mechanized Infantry': vehicles.ifv, 'Mechanized Infantry-Russia': lambda: vehicles.ifv(True), 'Mechanized Infantry-China': lambda: vehicles.ifv(True), 'Mechanized Infantry-Steppe': lambda: vehicles.ifv(True),
    'Modern Armor': vehicles.abrams, 'Modern Armor-America': vehicles.abrams, 'Modern Armor-Germany': vehicles.leopard, 'Modern Armor-NorthEurope': vehicles.leopard, 'Modern Armor-Mediterranean': vehicles.leopard,
    'Modern Armor-England': vehicles.challenger, 'Modern Armor-France': vehicles.leclerc, 'Modern Armor-Russia': vehicles.t90, 'Modern Armor-China': vehicles.type99, 'Modern Armor-SouthAsia': vehicles.t90, 'Modern Armor-Steppe': vehicles.t90,
    'Jet Fighter': planes.f16, 'Jet Fighter-America': planes.f22, 'Jet Fighter-Russia': planes.su27, 'Jet Fighter-China': planes.j10, 'Jet Fighter-SouthAsia': planes.tejas, 'Jet Fighter-France': planes.rafale,
    'Jet Fighter-England': planes.typhoon, 'Jet Fighter-Germany': planes.tornado, 'Jet Fighter-Austria': planes.typhoon, 'Jet Fighter-Spain': planes.typhoon, 'Jet Fighter-Sweden': planes.gripen,
    'Stealth Bomber': planes.stealth_bomber,
    'SS Booster': lambda: vehicles.transporter('booster'), 'SS Engine': lambda: vehicles.transporter('engine'), 'SS Cockpit': lambda: vehicles.transporter('cockpit'), 'SS Stasis Chamber': lambda: vehicles.transporter('stasis'),
}

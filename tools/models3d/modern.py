"""Units of the Modern era, from the trenches to the Second World War. Vehicles, ships and uniforms are those of the nation where it built its own. See units.py."""
import geometry
import armour
import guns
import kit
import outfits
import mounts
import planes
import props
import ships
import vehicles
from cultures import CULTURES
from figure import NATION1, NATION2, PLAIN, SQUAD, WHOLE, Figure
from renaissance import BLACK, BROWN, SKIN
from rigs import AUTOMATIC, GUNNER, field_gun, ship
from ships import SEA_GREY

KHAKI, FELDGRAU, HORIZON, OLIVE, GYMNASTERKA, TAN = (0.56, 0.49, 0.33), (0.44, 0.48, 0.44), (0.50, 0.58, 0.70), (0.44, 0.46, 0.30), (0.58, 0.54, 0.36), (0.68, 0.58, 0.38)
WEB_LEATHER = (0.42, 0.27, 0.16)
ANKLETS, RUSSET = (0.64, 0.60, 0.46), (0.42, 0.25, 0.14)
# The rifle each nation is known by, in the First and Second World War
RIFLE_1 = {'-Germany': 'long mauser', '-Austria': 'long mauser', '-The Ottomans': 'long mauser', '-NorthEurope': 'long mauser', '-France': 'lebel', '-Russia': 'mosin', '-America': 'mauser', '-Mediterranean': 'long mauser', '-EastAsia': 'arisaka'}
RIFLE_2 = {**{k: 'enfield' for k in ('-England', '-SouthAsia', '-NearEast', '-Egypt', '-SubSaharan', '-Oceania')}, '-Germany': 'mauser', '-Austria': 'mauser', '-China': 'mauser', '-France': 'mas', '-Russia': 'mosin', '-Steppe': 'mosin', '-Japan': 'arisaka'}

# key -> (face, tunic, helmet, details). Two sets: 1914-18 and 1939-45
GREAT_WAR = {
    '': ('', KHAKI, guns.brodie, {'puttees': (0.52, 0.45, 0.30), 'load': 'british'}),
    '-England': ('-NorthEurope', KHAKI, guns.brodie, {'puttees': (0.52, 0.45, 0.30), 'load': 'british'}),
    '-Germany': ('-NorthEurope', FELDGRAU, guns.stahlhelm, {'webbing': WEB_LEATHER, 'load': 'german'}),
    '-Austria': ('-NorthEurope', (0.52, 0.57, 0.60), guns.stahlhelm, {'webbing': WEB_LEATHER, 'load': 'german'}),
    '-France': ('-Mediterranean', HORIZON, guns.adrian, {'puttees': (0.46, 0.54, 0.66), 'length': 0.48, 'webbing': WEB_LEATHER, 'load': 'french'}),
    '-Russia': ('-EastEurope', GYMNASTERKA, lambda f: guns.peaked_cap(f, GYMNASTERKA, PLAIN), {'length': 0.36, 'webbing': WEB_LEATHER, 'load': 'soviet'}),
    '-America': ('-America', OLIVE, guns.brodie, {'puttees': (0.48, 0.46, 0.32), 'load': 'american'}),
    '-The Ottomans': ('-NearEast', KHAKI, lambda f: guns.papakha(f, (0.56, 0.50, 0.36)), {'puttees': (0.52, 0.45, 0.30), 'load': 'british'}),
    '-Mediterranean': ('-Mediterranean', (0.52, 0.54, 0.46), guns.adrian, {'puttees': (0.50, 0.52, 0.44), 'load': 'british'}),
    '-NorthEurope': ('-NorthEurope', (0.50, 0.52, 0.52), guns.adrian, {'webbing': WEB_LEATHER, 'load': 'british'}),
    '-EastAsia': ('-EastAsia', TAN, lambda f: guns.kepi(f, TAN, PLAIN), {'puttees': (0.60, 0.51, 0.34), 'load': 'british'}),
    '-SouthAsia': ('-SouthAsia', KHAKI, lambda f: armour.turban(f, KHAKI, PLAIN), {'puttees': (0.52, 0.45, 0.30), 'load': 'british'}),
    '-NearEast': ('-NearEast', TAN, lambda f: guns.fez(f), {'puttees': (0.62, 0.53, 0.36), 'load': 'british'}),
    '-Egypt': ('-Egypt', TAN, lambda f: guns.fez(f), {'puttees': (0.62, 0.53, 0.36), 'load': 'british'}),
    '-SubSaharan': ('-SubSaharan', TAN, guns.pith_helmet, {'puttees': (0.62, 0.53, 0.36), 'load': 'british'}),
}
SECOND_WAR = {
    '': ('', OLIVE, guns.m1_helmet, {'load': 'american', 'boots': RUSSET, 'leggings': ANKLETS}),
    '-America': ('-America', OLIVE, guns.m1_helmet, {'trousers': (0.56, 0.50, 0.34), 'boots': RUSSET, 'leggings': ANKLETS, 'load': 'american'}),
    '-England': ('-NorthEurope', (0.50, 0.43, 0.30), guns.brodie, {'length': 0.10, 'anklets': ANKLETS, 'load': 'british'}),
    '-Germany': ('-NorthEurope', FELDGRAU, guns.stahlhelm, {'webbing': (0.14, 0.13, 0.13), 'load': 'german'}),
    '-Austria': ('-NorthEurope', FELDGRAU, guns.stahlhelm, {'webbing': (0.14, 0.13, 0.13), 'load': 'german'}),
    '-France': ('-Mediterranean', (0.52, 0.47, 0.32), lambda f: guns.adrian(f, (0.46, 0.43, 0.30)), {'puttees': (0.50, 0.44, 0.30), 'length': 0.44, 'webbing': WEB_LEATHER, 'load': 'french'}),
    '-Russia': ('-EastEurope', GYMNASTERKA, guns.ssh_helmet, {'length': 0.36, 'webbing': WEB_LEATHER, 'load': 'soviet'}),
    '-Japan': ('-EastAsia', TAN, guns.type90, {'puttees': (0.60, 0.51, 0.34), 'webbing': WEB_LEATHER, 'load': 'japanese'}),
    '-China': ('-EastAsia', (0.46, 0.52, 0.50), guns.stahlhelm, {'puttees': (0.42, 0.48, 0.46), 'load': 'german'}),
    '-SouthAsia': ('-SouthAsia', KHAKI, lambda f: armour.turban(f, KHAKI, PLAIN), {'anklets': ANKLETS, 'load': 'british'}),
    '-NearEast': ('-NearEast', TAN, guns.brodie, {'anklets': ANKLETS, 'load': 'british'}),
    '-Egypt': ('-Egypt', TAN, guns.brodie, {'anklets': ANKLETS, 'load': 'british'}),
    '-SubSaharan': ('-SubSaharan', TAN, guns.brodie, {'anklets': ANKLETS, 'load': 'british'}),
    '-EastAsia': ('-EastAsia', TAN, guns.m1_helmet, {'puttees': (0.60, 0.51, 0.34), 'load': 'american'}),
    '-Mesoamerica': ('-Mesoamerica', OLIVE, guns.m1_helmet, {'load': 'american', 'boots': RUSSET, 'leggings': ANKLETS}),
    '-Andes': ('-Andes', OLIVE, guns.m1_helmet, {'load': 'american', 'boots': RUSSET, 'leggings': ANKLETS}),
    '-Steppe': ('-Steppe', GYMNASTERKA, guns.ssh_helmet, {'webbing': WEB_LEATHER, 'load': 'soviet'}),
    '-Oceania': ('-Oceania', OLIVE, lambda f: guns.slouch_hat(f, TAN, kit.WHITE, NATION1), {'load': 'british'}),
    '-NorthAmerica': ('-NorthAmerica', OLIVE, guns.m1_helmet, {'load': 'american', 'boots': RUSSET, 'leggings': ANKLETS}),
}


def soldier(f, spec, **more):
    face, color, helmet, details = spec
    kit.body(f, SKIN[face], color, shoes=RUSSET if details.get('boots') is RUSSET else kit.BLACK, covered=True)
    guns.field_dress(f, color, **{**details, **more})
    kit.cropped_hair(f, BROWN if face in ('', '-NorthEurope', '-EastEurope', '-America', '-Mediterranean') else BLACK)
    helmet(f)
    if outfits.CURRENT == 1 and geometry.LEVEL and face not in ('-EastAsia',) and spec in GREAT_WAR.values(): armour.moustache(f, BLACK if sum(SKIN[face]) / 3 < 0.62 else BROWN)


def great_war_infantry(key):
    f = Figure(GUNNER)
    soldier(f, GREAT_WAR[key])
    # Gas mask bag on the chest
    f.put('torso', kit.box((0.0, 1.25, 0.180), 0.15, 0.13, 0.05), (0.66, 0.60, 0.44))
    guns.rifle(f, bayonet=True, length=0.76, kind=RIFLE_1.get(key, 'enfield'))
    return f, SQUAD


def infantry(key):
    f = Figure(GUNNER)
    soldier(f, SECOND_WAR[key])
    guns.rifle(f, length=0.68, kind=RIFLE_2.get(key, 'garand'))
    return f, SQUAD


def foreign_legion():
    """White kepi with a neck cloth, blue sash, greatcoat buttoned back, tan trousers"""
    f = Figure(GUNNER)
    coat = (0.24, 0.29, 0.44)
    kit.body(f, SKIN['-Mediterranean'], coat, shoes=kit.BLACK, covered=True)
    guns.long_coat(f, coat, PLAIN, facing=coat, facing_team=PLAIN, crossbelts=None, breeches=(0.93, 0.90, 0.80), gaiters=(0.93, 0.90, 0.80), length=0.50)
    guns.fringed_epaulettes(f, (0.62, 0.12, 0.10))
    f.put('hips', kit.tube((0, 0.98, 0), (0, 1.09, 0), 0.186, 0.182, 8, 0.86, caps=False), kit.WHITE, NATION1)
    for side, s in (('R', -1), ('L', 1)):
        f.put('torso', kit.box((s * 0.085, 1.30, 0.155), 0.030, 0.34, 0.030), WEB_LEATHER)
        f.put('hips', kit.box((s * 0.12, 0.99, 0.165), 0.10, 0.080, 0.050), WEB_LEATHER)
    f.put('torso', kit.box((0, 1.26, -0.215), 0.27, 0.27, 0.13), (0.86, 0.82, 0.70))
    f.put('torso', kit.tube((-0.19, 1.43, -0.215), (0.19, 1.43, -0.215), 0.062, 0.062, 7), kit.WHITE, NATION1)
    kit.beard(f, (0.40, 0.26, 0.14))
    guns.kepi(f, (0.95, 0.94, 0.90), PLAIN, cover=(0.95, 0.94, 0.90))
    guns.rifle(f, bayonet=True, length=0.80)
    return f, SQUAD


def _real(name, plain):
    """The gun of real_guns.py where people are realistic too"""
    if not geometry.LEVEL: return plain
    import real_guns
    return getattr(real_guns, name)


def _crewed(rig, make, spec, size=0.96):
    f = Figure(rig, size)
    f.broadside = f.painted = True
    make(f)
    for i, p in enumerate(mounts.crew(f)):
        soldier(p, spec, pack=False)
        if i and geometry.LEVEL and getattr(rig, 'loaded', False): _real('loader_shell', None)(p)
    return f, WHOLE


def machine_gun(): return _crewed(field_gun((0, 0.62, 0.74), 0.03, [(0.16 + 0.10 * i, 0.21 + 0.10 * i) for i in range(6)], jump=0.6, hands=((-0.05, 0.445, -0.150), (0.045, 0.445, -0.150)), at=(0.20, -0.56), kneel=True, feed={'R': (0.09, 0.440, 0.02), 'L': (0.22, 0.300, 0.02)}), _real('machine_gun', guns.machine_gun_post), SECOND_WAR[''])


def anti_aircraft_gun(): return _crewed(field_gun((0, 1.56, 0.74), 0.06, [(0.20 + 0.13 * i, 0.26 + 0.13 * i) for i in range(5)], jump=1.0, hands=((-0.24, 0.62, 0.10), (-0.09, 0.62, -0.26)), at=(0.34, -0.56)), _real('anti_aircraft', guns.flak), SECOND_WAR[''])


# --- Ships

def _warship(size, crew_at=(0, 0.4, 0.9)): return _broad(Figure(ship(rowlock=(0.3, 0.2), crew_at=crew_at, crew_size=0.17, sail_at=(0, 0.6, 0), guns=[(0.30, 0.50)]), size))


def _broad(f):
    f.broadside = f.painted = True
    return f


BB = [(-1.28, 0.07, 0.02, 0.30), (-1.02, 0.20, -0.06, 0.29), (-0.42, 0.275, -0.12, 0.29), (0.32, 0.265, -0.12, 0.30), (0.88, 0.155, -0.08, 0.34), (1.30, 0.02, 0.06, 0.40)]


def battleship(kind=''):
    """Generic; Iowa for America, Bismarck for Germany, Yamato for Japan"""
    if geometry.LEVEL:
        import real_navy
        return real_navy.real({'-Germany': 'bismarck', '-Japan': 'yamato', '-England': 'george'}.get(kind, 'iowa'))
    f = _warship(1.12)
    color = {'-Germany': (0.60, 0.63, 0.65), '-Japan': (0.46, 0.49, 0.52), '-England': (0.52, 0.57, 0.62)}.get(kind, SEA_GREY)
    ships.steel_hull(f, BB, color)
    n = 2 if kind == '-Germany' else 3
    ships.gun_turret(f, 0.74, 0.35, 1, n, 1.0, color)
    ships.gun_turret(f, 0.46, 0.43, 1, n, 1.0, color, flash=False)
    ships.blocks(f, [(0.46, 0.29, 0.26, 0.10, 0.24)], color)
    if kind == '-Germany': ships.gun_turret(f, -0.60, 0.41, -1, n, 1.0, color, flash=False); ships.blocks(f, [(-0.60, 0.29, 0.26, 0.08, 0.24)], color)
    ships.gun_turret(f, -0.88, 0.33, -1, n, 1.0, color)
    ships.blocks(f, [(-0.06, 0.29, 0.36, 0.13, 0.72), (0.0, 0.42, 0.25, 0.08, 0.52)], color)
    if kind == '-Japan':
        # Tall pagoda bridge and a raked funnel
        for i, (y, w) in enumerate(((0.50, 0.17), (0.59, 0.14), (0.68, 0.15), (0.77, 0.11), (0.85, 0.12))):
            f.put('hull', kit.box((0, y + 0.04, 0.17 + 0.006 * i), w, 0.085, 0.14), color if i % 2 == 0 else kit.scale(color, 0.85))
            ships.windows(f, 0.245 + 0.006 * i, y + 0.05, w * 0.9)
        f.put('hull', kit.box((0, 0.97, 0.18), 0.26, 0.030, 0.035), color)
        ships.funnel(f, -0.12, 0.50, 0.22, 0.085, -0.12, color)
        ships.lattice_mast(f, -0.36, 0.42, 0.98, 0.17, color=color)
    else:
        ships.blocks(f, [(0.18, 0.50, 0.17, 0.15, 0.17), (0.18, 0.65, 0.12, 0.13, 0.12)], color)
        ships.windows(f, 0.268, 0.60, 0.15)
        f.put('hull', kit.box((0, 0.80, 0.18), 0.20, 0.035, 0.040), color)
        ships.funnel(f, 0.0, 0.50, 0.21, 0.080, -0.02, color)
        if kind != '-Germany': ships.funnel(f, -0.26, 0.42, 0.24, 0.074, -0.02, color, smoke=False)
        ships.lattice_mast(f, 0.12, 0.76, 1.06, 0.15, color=color)
        ships.lattice_mast(f, -0.42, 0.42, 0.88, 0.13, color=color)
    ships.secondary(f, (-0.34, -0.16, 0.02, 0.20), 0.205, 0.44, color)
    ships.lifeboats(f, (-0.30, -0.10), 0.165, 0.50)
    props.standard(f, 'hull', (0, 0.28, -1.22), 0.62, 0.26)
    if kind == '-Germany':
        for s in (-1, 1):
            for z in (-0.52, 0.42):
                for i in range(3) if not geometry.LEVEL else (): f.put('hull', [kit.flat((s * 0.262, 0.05, z + 0.09 * i), (s * 0.262, 0.05, z + 0.09 * i + 0.045), (s * 0.272, 0.27, z + 0.09 * i + 0.10)), kit.flat((s * 0.262, 0.05, z + 0.09 * i), (s * 0.272, 0.27, z + 0.09 * i + 0.10), (s * 0.272, 0.27, z + 0.09 * i + 0.055))], (0.93, 0.93, 0.92) if i % 2 else (0.13, 0.13, 0.14))
                for i in range(3) if geometry.LEVEL else ():
                    import real_steel
                    lines, a = real_steel._dense(BB), z + 0.09 * i
                    rows = [[real_steel._on_side(lines, s, a + 0.10 * t + d, 0.075 + 0.185 * t, 0.004) for d in (0, 0.022, 0.045)] for t in (0, 0.33, 0.66, 1)]
                    f.put('hull', geometry.outward(kit.skin(rows, close=False, caps=False), (0, 0.15, a)), (0.93, 0.93, 0.92) if i % 2 else (0.13, 0.13, 0.14))
    return f, WHOLE


def destroyer(kind=''):
    if geometry.LEVEL:
        import real_navy
        return real_navy.real({'-Germany': 'zerstorer', '-Japan': 'akizuki', '-England': 'tribal', '-Russia': 'gnevny', '-France': 'fantasque'}.get(kind, 'fletcher'))
    f = _warship(1.08)
    st = [(-1.14, 0.07, 0.02, 0.23), (-0.90, 0.15, -0.05, 0.22), (-0.36, 0.185, -0.09, 0.22), (0.30, 0.175, -0.09, 0.24), (0.36, 0.170, -0.09, 0.34), (0.80, 0.105, -0.06, 0.37), (1.16, 0.015, 0.06, 0.42)]
    ships.steel_hull(f, st, SEA_GREY, (0.40, 0.42, 0.42))
    ships.gun_turret(f, 0.70, 0.38, 1, 1, 0.72)
    ships.gun_turret(f, 0.50, 0.45, 1, 1, 0.72, flash=False)
    ships.blocks(f, [(0.48, 0.33, 0.17, 0.10, 0.20), (0.24, 0.24, 0.22, 0.24, 0.24), (0.25, 0.48, 0.17, 0.11, 0.17), (-0.50, 0.22, 0.17, 0.12, 0.26)])
    ships.windows(f, 0.338, 0.55, 0.15)
    ships.lattice_mast(f, 0.14, 0.46, 0.98, 0.15, True)
    ships.funnel(f, 0.0, 0.22, 0.32, 0.062, -0.05)
    ships.funnel(f, -0.24, 0.22, 0.28, 0.058, -0.05, smoke=False)
    for z in (-0.12, -0.36):
        for i in range(4): f.put('hull', kit.tube((-0.045 + 0.030 * i, 0.27, z - 0.10), (-0.045 + 0.030 * i, 0.27, z + 0.10), 0.014, 0.014, 5), kit.scale(SEA_GREY, 0.7))
    ships.gun_turret(f, -0.52, 0.36, -1, 1, 0.72, flash=False)
    ships.gun_turret(f, -0.78, 0.26, -1, 1, 0.72)
    ships.lifeboats(f, (0.12,), 0.125, 0.36)
    props.standard(f, 'hull', (0, 0.22, -1.08), 0.50, 0.22)
    # Depth charges
    for x in (-0.06, 0.06):
        for z in (-0.96, -1.02): f.put('hull', kit.tube((x - 0.03, 0.25, z), (x + 0.03, 0.25, z), 0.026, 0.026, 6), (0.25, 0.27, 0.28))
    return f, WHOLE


def _submarine(color, st, size=1.06):
    f = _warship(size)
    f.put('hull', kit.loft(st, 9), color)
    return f


def submarine(kind=''):
    """Type VII or Gato: slim casing, conning tower, deck gun"""
    if geometry.LEVEL:
        import real_navy
        return real_navy.real({'-America': 'gato', '-Japan': 'b1', '-England': 't_class', '-Russia': 'stalinets'}.get(kind, 'type_vii'))
    f = Figure(ship(rowlock=(0.2, 0.1), crew_at=(0, 0.33, 0.06), crew_size=0.17, sail_at=(0, 0.3, 0), guns=[(0.30, 0.45)]), 1.06)
    f.broadside = f.painted = True
    grey = (0.38, 0.42, 0.45)
    f.put('hull', kit.loft([(0.04, -1.18, 0.015, 0.03), (0.02, -0.92, 0.075, 0.09), (0.0, -0.40, 0.125, 0.13), (0.0, 0.36, 0.125, 0.13), (0.02, 0.86, 0.085, 0.10), (0.06, 1.18, 0.012, 0.06)], 9), grey)
    st = [(-1.10, 0.015, 0.02, 0.13), (-0.70, 0.055, 0.02, 0.15), (0.0, 0.070, 0.02, 0.16), (0.70, 0.055, 0.02, 0.17), (1.20, 0.010, 0.04, 0.20)]
    f.put('hull', geometry.outward(kit.skin([[(-w, y0, z), (-w, y1, z), (w, y1, z), (w, y0, z)] for z, w, y0, y1 in st], close=False, caps=False), (0, -0.2, 0)), kit.scale(grey, 0.82))
    f.put('hull', kit.loft([(0.23, -0.18, 0.030, 0.12), (0.23, -0.06, 0.065, 0.13), (0.23, 0.12, 0.062, 0.13), (0.22, 0.22, 0.020, 0.11)], 8), grey)
    f.put('hull', kit.box((0, 0.34, 0.03), 0.10, 0.03, 0.24), grey)
    for s in (-1, 1):
        f.put('hull', kit.box((s * 0.069, 0.26, 0.03), 0.010, 0.10, 0.12), kit.WHITE, NATION1)
        f.put('hull', kit.box((s * 0.066, 0.26, 0.03), 0.020, 0.05, 0.06), kit.WHITE, NATION2)
        f.put('hull', kit.box((s * 0.12, 0.02, -1.02), 0.18, 0.012, 0.10), kit.scale(grey, 0.8))
    f.put('hull', kit.tube((0, 0.34, 0.06), (0, 0.62, 0.06), 0.010, 0.008, 4), guns.GUNMETAL)
    f.put('hull', kit.tube((0, 0.34, -0.02), (0, 0.54, -0.02), 0.008, 0.008, 4), guns.GUNMETAL)
    f.put('hull', kit.tube((0, 0.15, 0.44), (0, 0.23, 0.44), 0.034, 0.024, 6), guns.GUNMETAL)
    f.put('hull', kit.tube((0, 0.235, 0.36), (0, 0.26, 0.70), 0.018, 0.013, 5), guns.GUNMETAL)
    guns.muzzle_flash(f, (0, 0.26, 0.70), 0.55)
    for z in (1.12, -1.06): f.put('hull', kit.tube((0, 0.19, z), (0, 0.46 if z > 0 else 0.42, 0.10 if z > 0 else -0.05), 0.005, 0.005, 3, caps=False), (0.2, 0.2, 0.2))
    p = ships.leader(f, (0, 0.33, 0.02), 0.19)
    ships.sailor(p, cloth=(0.16, 0.18, 0.24), team=PLAIN, hair=(0.95, 0.94, 0.92))
    return f, WHOLE


def carrier(kind=''):
    """Fleet carrier: flight deck from end to end, island to starboard, aircraft ranged aft"""
    if geometry.LEVEL:
        import real_navy
        return real_navy.real('essex', {'-Japan': 'japan', '-England': 'england'}.get(kind, ''))
    f = _warship(1.16, (0.16, 0.42, 0.5))
    st = [(-1.26, 0.13, 0.02, 0.30), (-0.98, 0.21, -0.06, 0.30), (-0.40, 0.26, -0.12, 0.30), (0.36, 0.25, -0.12, 0.30), (0.88, 0.15, -0.08, 0.31), (1.22, 0.03, 0.06, 0.33)]
    ships.steel_hull(f, st)
    outline = [(-0.27, -1.28), (0.27, -1.28), (0.33, -0.60), (0.33, 0.60), (0.24, 1.26), (-0.24, 1.26), (-0.33, 0.60), (-0.33, -0.60)]
    rows = [[(x, 0.36, z) for x, z in outline], [(x, 0.40, z) for x, z in outline]]
    f.put('hull', geometry.outward(kit.skin(rows, caps=False), (0, 0.38, 0)), SEA_GREY)
    deck = rows[1]
    f.put('hull', [tuple((p, (0, 1, 0)) for p in ((0, 0.40, 0), a, b)) for a, b in zip(deck, deck[1:] + deck[:1])], (0.52, 0.46, 0.38))
    for z in [-1.10 + 0.27 * i for i in range(9)]: f.put('hull', kit.box((0, 0.404, z), 0.018, 0.004, 0.14), (0.95, 0.94, 0.90))
    f.put('hull', kit.box((0, 0.403, 1.10), 0.40, 0.004, 0.10), kit.WHITE, NATION1)
    f.put('hull', kit.box((0, 0.403, -1.12), 0.40, 0.004, 0.10), kit.WHITE, NATION1)
    # Island (to starboard, which is the right hand looking forward: negative x)
    x = -0.27
    f.put('hull', kit.box((x, 0.49, 0.06), 0.10, 0.18, 0.40), SEA_GREY)
    f.put('hull', kit.box((x, 0.62, 0.16), 0.11, 0.09, 0.18), SEA_GREY)
    f.put('hull', kit.box((x, 0.63, 0.253), 0.10, 0.024, 0.010), (0.10, 0.13, 0.17))
    f.put('hull', kit.tube((x, 0.56, -0.04), (x, 0.78, -0.05), 0.055, 0.050, 8), SEA_GREY)
    f.put('hull', kit.tube((x, 0.74, -0.05), (x, 0.79, -0.05), 0.056, 0.056, 8), (0.13, 0.13, 0.14))
    f.put('hull', kit.tube((x, 0.66, 0.12), (x, 1.00, 0.11), 0.014, 0.008, 5), SEA_GREY)
    f.put('hull', kit.box((x, 0.90, 0.11), 0.16, 0.055, 0.016), kit.scale(SEA_GREY, 0.75))
    f.put('hull', [kit.flat((x, 0.98, 0.11), (x, 0.88, 0.11), (x + 0.01, 0.92, -0.12))], kit.WHITE, NATION1)
    for i, (dx, z, turn) in enumerate(((0.10, -0.95, 0), (-0.10, -0.92, 0), (0.12, -0.66, 0), (-0.09, -0.62, 0), (0.10, -0.38, 0), (0.0, 0.62, 0))):
        place = lambda solid: kit.moved(solid, kit.translation((dx, 0.44, z)))
        f.put('hull', place(kit.loft([(0.0, 0.10, 0.018, 0.018), (0.0, 0.04, 0.026, 0.026), (0.004, -0.12, 0.006, 0.010)], 5)), (0.24, 0.32, 0.44))
        for s in (-1, 1): f.put('hull', place(geometry.outward([kit.flat((0, 0.0, 0.05), (s * 0.135, 0.008, 0.035), (s * 0.135, 0.008, 0.0)), kit.flat((0, 0.0, 0.05), (s * 0.135, 0.008, 0.0), (0, 0.0, -0.01))], (0, -9, 0))), kit.WHITE, NATION1)
        f.put('hull', place([kit.flat((-0.05, 0.004, -0.10), (0.05, 0.004, -0.10), (0, 0.004, -0.07)), kit.flat((0, 0.004, -0.08), (0, 0.045, -0.12), (0, 0.004, -0.12))]), (0.24, 0.32, 0.44))
    ships.secondary(f, (-0.90, -0.70, 0.66, 0.84), 0.30, 0.33)
    guns.muzzle_flash(f, (0.40, 0.38, 0.84), 0.4, toward=(1, 0.3, 0))
    return f, WHOLE


def transport(military):
    """Steamer: derricks and hatches for civilians; grey, with landing craft in the davits, for troops"""
    f = _warship(1.10)
    side, deck = ((0.50, 0.54, 0.58), (0.42, 0.43, 0.42)) if military else ((0.16, 0.17, 0.20), (0.62, 0.48, 0.33))
    st = [(-1.14, 0.11, 0.04, 0.36), (-0.90, 0.23, -0.06, 0.32), (-0.36, 0.27, -0.12, 0.30), (0.40, 0.26, -0.12, 0.30), (0.86, 0.16, -0.07, 0.36), (1.16, 0.025, 0.08, 0.46)]
    ships.steel_hull(f, st, side, deck)
    house = side if military else (0.94, 0.93, 0.89)
    ships.blocks(f, [(-0.10, 0.28, 0.40, 0.12, 0.40), (-0.08, 0.40, 0.32, 0.10, 0.30), (0.0, 0.50, 0.24, 0.09, 0.14)], house)
    ships.windows(f, 0.072, 0.55, 0.20)
    ships.windows(f, 0.072, 0.46, 0.28)
    ships.funnel(f, -0.16, 0.50, 0.24, 0.075, -0.02, side if military else (0.80, 0.62, 0.24))
    f.put('hull', kit.tube((0, 0.60, -0.166), (0, 0.67, -0.170), 0.084, 0.082, 9, caps=False), kit.WHITE, NATION1)
    for z in (0.44, -0.62):
        ships.lattice_mast(f, z, 0.28, 0.90, 0.10, color=house)
        for s in (-1, 1): f.put('hull', kit.tube((0, 0.36, z), (s * 0.10, 0.74, z + (0.26 if z > 0 else -0.24)), 0.011, 0.008, 4), house)
        for dz in (-0.17, 0.19): f.put('hull', kit.box((0, 0.325, z + dz), 0.22, 0.05, 0.19), kit.WHITE if dz > 0 else (0.52, 0.46, 0.34), NATION1 if dz > 0 else PLAIN)
    if military:
        for s in (-1, 1):
            for z in (-0.36, -0.06, 0.24): f.put('hull', kit.box((s * 0.275, 0.40, z), 0.075, 0.075, 0.23), (0.40, 0.43, 0.40))
        ships.gun_turret(f, 0.86, 0.35, 1, 1, 0.55, side)
        for x, z in ((-0.12, 0.64), (0.12, 0.60), (0.0, -0.86), (-0.10, -0.42), (0.11, -0.40)): ships.deckhand(f, (x, 0.32, z), 0.24, cloth=OLIVE, team=PLAIN, hair=(0.36, 0.40, 0.25))
    else:
        ships.lifeboats(f, (-0.20, 0.0), 0.225, 0.43)
        for x, z in ((-0.10, 0.66), (0.12, -0.40)): ships.deckhand(f, (x, 0.32, z), 0.24)
    props.standard(f, 'hull', (0, 0.34, -1.08), 0.68, 0.26)
    return f, WHOLE


UNITS = {
    'EmbarkedUnit-Civilian-Steam': lambda: transport(False), 'EmbarkedUnit-Military-Steam': lambda: transport(True),
    'Foreign Legion': foreign_legion, 'Triplane': planes.triplane, 'Great War Bomber': planes.great_war_bomber, 'Machine Gun': machine_gun, 'Anti-Aircraft Gun': anti_aircraft_gun,
    'Landship': vehicles.rhomboid, 'Landship-France': vehicles.renault_ft, 'Landship-America': vehicles.renault_ft, 'Landship-Germany': vehicles.a7v, 'Landship-Austria': vehicles.a7v,
    'Submarine': submarine, 'Carrier': carrier, 'Destroyer': destroyer,
}
for _key in ('', '-America', '-Germany', '-Japan', '-England'): UNITS['Battleship' + _key] = lambda key=_key: battleship(key)
for _key in ('-America', '-Germany', '-Japan', '-England', '-Russia', '-France'): UNITS['Destroyer' + _key] = lambda key=_key: destroyer(key)
for _key in ('-America', '-Japan', '-England', '-Russia'): UNITS['Submarine' + _key] = lambda key=_key: submarine(key)
for _key in ('-Japan', '-England'): UNITS['Carrier' + _key] = lambda key=_key: carrier(key)
for _key in GREAT_WAR: UNITS['Great War Infantry' + _key] = lambda key=_key: great_war_infantry(key)
for _key in SECOND_WAR: UNITS['Infantry' + _key] = lambda key=_key: infantry(key)

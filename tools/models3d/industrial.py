"""Units of the Industrial era. Riflemen and cavalry wear the uniform of their nation where it was famous, else that of their culture. See units.py."""
import armour
import geometry
import guns
import kit
import mounts
import props
import ships
from armour import GOLD, STEEL
from classical import COATS
from cultures import CULTURES
from figure import NATION1, NATION2, PLAIN, RIDERS, SQUAD, WHOLE, Figure
from renaissance import BLACK, BROWN, SKIN
from rigs import CARBINEER, GUNNER, RIDER, field_gun, ship

GREY, KHAKI, RED = (0.46, 0.47, 0.50), (0.70, 0.61, 0.42), (0.72, 0.15, 0.13)


def _hat(name, **kw): return lambda f: getattr(guns, name)(f, **kw)


# key -> (culture for the face, hat, what differs from the plain uniform)
UNIFORMS = {
    '': ('', _hat('shako'), {}),
    '-NorthEurope': ('-NorthEurope', _hat('shako'), {}),
    '-Mediterranean': ('-Mediterranean', _hat('kepi'), {'trousers': (0.62, 0.62, 0.64)}),
    '-EastEurope': ('-EastEurope', _hat('peaked_cap'), {'trousers': (0.24, 0.27, 0.26), 'length': 0.44}),
    '-NearEast': ('-NearEast', _hat('fez'), {'trousers': kit.WHITE, 'stripe': (kit.WHITE, NATION2)}),
    '-Egypt': ('-Egypt', _hat('fez'), {'trousers': (0.93, 0.91, 0.85)}),
    '-Steppe': ('-Steppe', armour.pointed_fur_hat, {'trousers': (0.36, 0.26, 0.18), 'length': 0.40}),
    '-EastAsia': ('-EastAsia', _hat('kepi'), {'trousers': (0.88, 0.86, 0.80)}),
    '-SouthAsia': ('-SouthAsia', lambda f: armour.turban(f, kit.WHITE, NATION2), {'trousers': (0.90, 0.86, 0.74)}),
    '-SubSaharan': ('-SubSaharan', lambda f: kit.head_wrap(f, kit.WHITE, NATION2), {'trousers': (0.92, 0.89, 0.80), 'boots': SKIN['-SubSaharan']}),
    '-Mesoamerica': ('-Mesoamerica', lambda f: kit.straw_hat(f, 0.225, 0.140), {'trousers': (0.93, 0.90, 0.82), 'boots': SKIN['-Mesoamerica']}),
    '-Andes': ('-Andes', _hat('kepi'), {'trousers': (0.80, 0.76, 0.66)}),
    '-Oceania': ('-Oceania', lambda f: kit.headband(f, kit.WHITE, NATION2), {'trousers': (0.88, 0.76, 0.56), 'boots': SKIN['-Oceania'], 'pack': False}),
    '-America': ('-America', _hat('kepi'), {'trousers': (0.46, 0.58, 0.72)}),
    '-NorthAmerica': ('-NorthAmerica', armour.standing_feathers, {'trousers': (0.76, 0.58, 0.38), 'boots': (0.66, 0.48, 0.30)}),
    # Nations
    '-Germany': ('-NorthEurope', _hat('pickelhaube'), {'trousers': (0.24, 0.25, 0.29)}),
    '-Austria': ('-NorthEurope', _hat('kepi', cover=None), {'trousers': (0.42, 0.52, 0.66)}),
    '-England': ('-NorthEurope', _hat('pith_helmet', color=(0.94, 0.93, 0.90)), {'trousers': (0.16, 0.17, 0.24), 'stripe': (RED, PLAIN), 'belt': (0.96, 0.95, 0.92)}),
    '-France': ('-Mediterranean', _hat('kepi'), {'trousers': RED, 'length': 0.46, 'epaulettes': True}),
    '-Russia': ('-EastEurope', _hat('peaked_cap'), {'trousers': (0.22, 0.27, 0.24), 'length': 0.52}),
    '-Japan': ('-EastAsia', _hat('kepi', color=RED, team=PLAIN), {'trousers': (0.93, 0.92, 0.88)}),
}


def _soldier(f, key, **more):
    face, hat, uniform = UNIFORMS[key]
    kit.body(f, SKIN[face], kit.WHITE, NATION1, shoes=kit.BLACK, covered=True)
    guns.tunic_uniform(f, **{**uniform, **more})
    if face not in ('-Oceania', '-NorthAmerica', '-Mesoamerica'): kit.short_hair(f, BLACK if face not in ('', '-NorthEurope', '-EastEurope', '-America', '-Mediterranean') else BROWN)
    else: kit.bobbed_hair(f, BLACK) if face == '-Mesoamerica' else kit.cropped_hair(f, BLACK)
    if key in ('-Germany', '-France', '-England', '-Austria', '-NearEast'): armour.moustache(f, BROWN if key != '-NearEast' else BLACK)
    if key == '-Russia': kit.beard(f, BROWN)
    hat(f)


def rifleman(key):
    f = Figure(GUNNER)
    _soldier(f, key)
    guns.rifle(f, bayonet=True, length=0.80)
    return f, SQUAD


def cavalry(key):
    """Sabre and carbine: the sabre is in the hand"""
    f = Figure(RIDER, 0.88)
    f.broadside = True
    mounts.horse(f, COATS.get(key, mounts.CHESTNUT if key != '-America' else mounts.BAY))
    mounts.saddle_cloth(f, kit.WHITE, NATION1, GOLD, PLAIN)
    mounts.bridle(f, kit.BLACK)
    f.put('body', kit.tube((-0.20, 1.20, -0.38), (0.20, 1.20, -0.38), 0.070, 0.070, 7), (0.62, 0.60, 0.56))
    f.put('body', kit.moved(kit.tube((0, -0.30, 0), (0, 0.30, 0), 0.032, 0.026, 5), kit.multiply(kit.translation((-0.29, 0.98, 0.10)), kit.rotation(-38, 0, 0))), kit.LEATHER)
    p = mounts.rider(f)
    _soldier(p, key, pack=False, boots=kit.BLACK)
    if key == '-America':
        guns.slouch_hat(p, (0.16, 0.15, 0.18))
        p.put('torso', kit.ball((0, 1.49, 0.02), 0.100, 0.045, 0.095, 7, 3), (0.94, 0.76, 0.26))
    guns.sabre(p)
    return f, RIDERS


# --- Uniques

def norwegian_ski_infantry():
    """White smock, knitted cap, rifle slung in the hands, long wooden skis"""
    f = Figure(GUNNER)
    snow = (0.93, 0.94, 0.95)
    kit.body(f, SKIN['-NorthEurope'], snow, shoes=kit.LEATHER, covered=True)
    guns.tunic_uniform(f, snow, PLAIN, trousers=(0.46, 0.50, 0.56), boots=kit.LEATHER, length=0.36, buttons=False)
    kit.knitted_cap(f)
    f.put('head', kit.ball((0, 1.840, -0.012), 0.034, 0.034, 0.034, 5, 3), kit.WHITE, NATION2)
    kit.beard(f, (0.72, 0.52, 0.28))
    for side, s in (('R', -1), ('L', 1)):
        for z0, y0, z1, y1 in ((-0.62, 0.012, 0.62, 0.012), (0.62, 0.012, 0.86, 0.12)):
            f.put('shin' + side, kit.moved(kit.box((0, 0, 0), 0.075, 0.018, ((z1 - z0) ** 2 + (y1 - y0) ** 2) ** 0.5), kit.multiply(kit.translation((s * 0.11, (y0 + y1) / 2, (z0 + z1) / 2)), kit.rotation(-0 if y0 == y1 else -26, 0, 0))), (0.74, 0.54, 0.30))
        f.put('torso', kit.moved(kit.tube((0, -0.52, 0), (0, 0.44, 0), 0.012, 0.012, 4), kit.multiply(kit.translation((s * 0.05, 1.24, -0.30)), kit.rotation(0, 0, s * 24))), (0.74, 0.54, 0.30))
    guns.rifle(f, length=0.80)
    return f, SQUAD


def carolean():
    """Charles XII's infantry: long blue coat with yellow facings, tricorn, musket and bayonet"""
    f = Figure(GUNNER)
    kit.body(f, SKIN['-NorthEurope'], kit.WHITE, NATION1, shoes=kit.BLACK, covered=True)
    guns.long_coat(f, length=0.56, breeches=(0.92, 0.80, 0.42), gaiters=(0.94, 0.92, 0.86), crossbelts=(0.86, 0.72, 0.44))
    kit.belt(f, (0.86, 0.72, 0.44))
    f.put('torso', kit.ball((0, 1.495, 0.02), 0.095, 0.045, 0.090, 7, 3), BLACK)
    armour.wild_hair(f, (0.78, 0.58, 0.32))
    guns.tricorn(f, trim=GOLD, team=PLAIN)
    guns.musket(f)
    f.put('hips', kit.moved(kit.tube((0, -0.42, 0), (0, 0.18, 0), 0.020, 0.018, 5), kit.multiply(kit.translation((0.215, 0.92, -0.06)), kit.rotation(34, 0, 0))), GOLD)
    return f, SQUAD


def mehal_sefari():
    """Ethiopian imperial guard at Adwa: white shamma with a coloured band, lion's mane headdress, rifle and shotel"""
    f = Figure(GUNNER)
    white = (0.95, 0.93, 0.88)
    kit.body(f, SKIN['-SubSaharan'], white)
    kit.trousers(f, white)
    kit.tunic(f, white, 0.34)
    kit.shoulder_wrap(f, white, PLAIN, 0.03)
    f.put('torso', kit.tube((-0.09, 1.08, 0.0), (0.03, 1.22, 0.0), 0.238, 0.226, 8, 0.80, caps=False), kit.WHITE, NATION1)
    kit.belt(f, kit.WHITE, NATION1)
    kit.cropped_hair(f, BLACK)
    kit.beard(f, BLACK)
    guns.lion_mane(f)
    kit.headband(f, kit.WHITE, NATION2)
    guns.rifle(f, length=0.80)
    at = kit.multiply(kit.translation((0.22, 0.98, -0.02)), kit.rotation(30, 90, 0))
    pts = [(-0.02, 0.10), (0.03, -0.10), (0.12, -0.24), (0.24, -0.30), (0.34, -0.28)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]): f.put('hips', kit.moved(kit.tube((x0, y0, 0), (x1, y1, 0), 0.026, 0.018, 5), at), (0.60, 0.16, 0.12))
    return f, SQUAD


def cossack():
    """Don or Kuban Cossack: long cherkeska with cartridge tubes on the chest, papakha, sabre held high"""
    f = Figure(RIDER, 0.88)
    f.broadside = True
    mounts.horse(f, mounts.CHESTNUT)
    mounts.saddle_cloth(f, kit.WHITE, NATION1, kit.WHITE, NATION2)
    mounts.bridle(f)
    p = mounts.rider(f)
    dark = (0.22, 0.20, 0.24)
    kit.body(p, SKIN['-EastEurope'], dark, shoes=kit.BLACK, covered=True)
    guns.tunic_uniform(p, dark, PLAIN, trousers=(0.26, 0.28, 0.36), length=0.44, pack=False, buttons=False, stripe=(kit.WHITE, NATION1), collar=kit.WHITE, collar_team=NATION1)
    for s in (-1, 1):
        for i in range(4): p.put('torso', kit.tube((s * (0.045 + 0.030 * i), 1.300, 0.158 - 0.010 * i), (s * (0.045 + 0.030 * i), 1.380, 0.140 - 0.010 * i), 0.012, 0.012, 4), armour.SILVER)
    p.put('torso', kit.ball((0, 1.46, -0.05), 0.175, 0.060, 0.120, 7, 3), kit.WHITE, NATION1)
    kit.beard(p, BROWN)
    armour.moustache(p, BROWN)
    guns.papakha(p)
    guns.sabre(p)
    return f, RIDERS


def hussar():
    """Austro-Hungarian hussar: braided dolman, fur-edged pelisse hung from one shoulder, shako or busby, tight breeches"""
    f = Figure(RIDER, 0.88)
    f.broadside = True
    mounts.horse(f, mounts.GREY)
    mounts.saddle_cloth(f, kit.WHITE, NATION1, GOLD, PLAIN)
    mounts.bridle(f, (0.60, 0.14, 0.12), plume=kit.WHITE, plume_team=NATION1)
    p = mounts.rider(f)
    kit.body(p, SKIN['-NorthEurope'], kit.WHITE, NATION1, shoes=kit.BLACK, covered=True)
    guns.tunic_uniform(p, trousers=RED, length=0.10, pack=False, buttons=False, collar=GOLD, collar_team=PLAIN)
    for y in (1.08, 1.15, 1.22, 1.29, 1.36): p.put('torso', kit.box((0, y, 0.160 - 0.02 * (y > 1.3)), 0.21, 0.018, 0.016), GOLD)
    # Pelisse
    p.put('torso', kit.moved(kit.tube((0, 0.24, 0), (0, -0.26, 0), 0.095, 0.155, 7, 0.60), kit.translation((0.215, 1.22, -0.10))), kit.WHITE, NATION1)
    p.put('torso', kit.moved(kit.tube((0, -0.22, 0), (0, -0.29, 0), 0.160, 0.166, 7, 0.62), kit.translation((0.215, 1.22, -0.10))), kit.FUR)
    armour.moustache(p, BROWN)
    guns.fur_busby(p)
    guns.sabre(p)
    return f, RIDERS


def _gunners(f):
    for i, p in enumerate(mounts.crew(f)):
        _soldier(p, '', pack=False)
        if i and geometry.LEVEL and getattr(f.rig, 'loaded', False):
            import real_guns
            real_guns.loader_shell(p)


def gatling_gun():
    f = Figure(field_gun((0, 0.72, 1.02), 0.02, [(0.20 + 0.12 * i, 0.26 + 0.12 * i) for i in range(5)], jump=1, hands=((-0.19, 0.74, 0.02), (-0.02, 0.70, -0.08)), feed={'R': (0.10, 0.90, 0.10), 'L': (0.24, 0.86, 0.08)}, axle=(0.40, 0.44)), 0.98)
    f.broadside = f.painted = True
    guns.gatling(f)
    _gunners(f)
    return f, WHOLE


def artillery(key=''):
    f = Figure(field_gun((0, 0.92, 1.27), 0.26, hands=((-0.16, 0.66, 0.08), (-0.06, 0.66, -0.06)), at=(0.32, -0.42)), 1.02)
    f.broadside = f.painted = True
    if geometry.LEVEL:
        import real_guns
        real_guns.field_piece(f, {'-Germany': (0.42, 0.45, 0.44), '-France': (0.44, 0.50, 0.52), '-Russia': (0.36, 0.41, 0.28), '-America': (0.38, 0.40, 0.26), '-EastAsia': (0.50, 0.46, 0.31)}.get(key, (0.43, 0.45, 0.35)))
    else: guns.howitzer(f)
    # In use far longer than the coats and shakos of those who had it first
    import modern
    for i, p in enumerate(mounts.crew(f)):
        modern.soldier(p, modern.GREAT_WAR[key], pack=False)
        if i and geometry.LEVEL and getattr(f.rig, 'loaded', False): real_guns.loader_shell(p)
    return f, WHOLE


def ironclad():
    """Central battery steamer: iron sides, ram bow, funnel, a turret fore and aft, light masts"""
    f = Figure(ship(rowlock=(0.33, 0.24), crew_at=(0, 0.40, 0.80), crew_size=0.26, sail_at=(0, 0.4, 0), guns=[(0.30, 0.50)]), 1.10)
    f.broadside = f.painted = True
    iron, light = (0.24, 0.25, 0.28), (0.80, 0.74, 0.58)
    st = [(-1.16, 0.10, 0.10, 0.38), (-0.88, 0.26, -0.04, 0.35), (-0.36, 0.33, -0.12, 0.34), (0.40, 0.33, -0.12, 0.34), (0.88, 0.22, -0.06, 0.36), (1.18, 0.03, -0.02, 0.40)]
    ships.hull(f, st, iron, kit.WHITE, NATION1, (0.42, 0.14, 0.12), (0.72, 0.60, 0.42), band_height=0.05)
    f.put('hull', kit.tube((0, 0.02, 1.12), (0, 0.0, 1.34), 0.055, 0.010, 6), iron)
    x_at = ships.width_at(st)
    f.put('hull', kit.box((0, 0.42, 0.0), 0.50, 0.18, 0.66), iron)
    for s in (-1, 1):
        for z in (-0.20, 0.0, 0.20):
            f.put('hull', kit.box((s * 0.252, 0.42, z), 0.012, 0.075, 0.095), (0.10, 0.10, 0.12))
            f.put('hull', kit.tube((s * 0.24, 0.42, z), (s * 0.37, 0.42, z), 0.024, 0.019, 6), guns.GUNMETAL)
        guns.muzzle_flash(f, (s * 0.38, 0.42, 0.10), 0.42, toward=(s, 0, 0))
    for z, facing in ((0.60, 1), (-0.62, -1)):
        f.put('hull', kit.tube((0, 0.32, z), (0, 0.47, z), 0.150, 0.150, 10), light)
        for dx in (-0.045, 0.045): f.put('hull', kit.tube((dx, 0.41, z + facing * 0.12), (dx, 0.42, z + facing * 0.36), 0.024, 0.019, 6), guns.GUNMETAL)
    guns.muzzle_flash(f, (0, 0.42, 0.97), 0.5)
    f.put('hull', kit.tube((0, 0.50, 0.0), (0, 0.96, -0.02), 0.080, 0.075, 9), light)
    f.put('hull', kit.tube((0, 0.88, -0.018), (0, 0.97, -0.02), 0.084, 0.084, 9), (0.12, 0.12, 0.13))
    f.put('hull', kit.box((0, 0.57, 0.26), 0.42, 0.12, 0.14), light)
    for i, (y, z, r) in enumerate(((1.04, -0.06, 0.070), (1.13, -0.16, 0.090), (1.22, -0.30, 0.110))): f.put('sail', kit.ball((0.02 * i, y, z), r, r * 0.85, r, 7, 4), (0.42, 0.41, 0.42))
    for z, top in ((0.40, 1.12), (-0.34, 1.20)):
        ships.mast(f, z, 0.36, top, 0.020)
        f.put('hull', kit.tube((-0.17, top - 0.16, z), (0.17, top - 0.16, z), 0.010, 0.010, 4), kit.WOOD)
        ships.tops(f, z, top - 0.28, 0.055)
    props.standard(f, 'hull', (0, 0.36, -1.10), 0.82, 0.30)
    for x, z in ((-0.12, 0.84), (0.12, 0.80), (0.10, -0.86)): ships.deckhand(f, (x, 0.32, z), 0.25, cloth=(0.14, 0.17, 0.30), team=PLAIN, hair=(0.95, 0.94, 0.92))
    return f, WHOLE


UNITS = {
    'Norwegian Ski Infantry': norwegian_ski_infantry, 'Carolean': carolean, 'Mehal Sefari': mehal_sefari, 'Cossack': cossack, 'Hussar': hussar,
    'Gatling Gun': gatling_gun, **{'Artillery' + key: lambda key=key: artillery(key) for key in ('', '-Germany', '-France', '-Russia', '-America', '-EastAsia', '-SouthAsia', '-NearEast')}, 'Ironclad': ironclad,
}
for _role in (rifleman, cavalry):
    for _key in UNIFORMS:
        UNITS[_role.__name__.title() + _key] = lambda role=_role, key=_key: role(key)

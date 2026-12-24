"""People who are not soldiers, and commanders, once the clothes of the first ages are out of place: see UnitModelLookup for who gets them when.
`Worker-Industrial`: shirt, waistcoat and pickaxe. `Worker-Modern`: hard hat and safety vest. `Settler-Industrial`: hat, overcoat and suitcase.
`Great General-Powder`: on horseback with sword and two-cornered hat. `Great General-Modern`: service dress, peaked cap, field glasses and map."""
from math import cos, pi, sin
import armour
import geometry
import guns
import kit
import modern_dress
import mounts
import props
from figure import NATION1, NATION2, PLAIN, SINGLE, WHOLE, Figure
from geometry import Leather, Metal, ball, box, moved, multiply, plate, rotation, scale, translation, tube
from modern import KHAKI, SECOND_WAR
from renaissance import BLACK, BROWN, SKIN
from rigs import HUMANOID, RIDER

# Everyone else is close enough to one of these, see UnitModelLookup.SIMILAR
FACES = ('', '-EastAsia', '-NearEast', '-Andes', '-SouthAsia', '-SubSaharan')
STEEL, STRAW = Metal((0.62, 0.63, 0.66)), (0.86, 0.80, 0.66)
ORANGE, SILVER = (0.96, 0.42, 0.10), (0.88, 0.90, 0.92)


def _hair(face): return BROWN if face == '' else BLACK


def _dress(f, face, shirt, shirt_team, vest, vest_team, trousers, boots, low=0.10, cut='WORK', seed=1):
    """Shirt sleeves under a sleeveless front; trousers over the boots"""
    kit.body(f, SKIN[face], shirt, shoes=boots, covered=True)
    if not geometry.LEVEL:
        guns.tunic_uniform(f, vest, vest_team, trousers=trousers, boots=boots, collar=shirt, collar_team=shirt_team, length=0.06, buttons=False, pack=False)
        return
    import civil_cloth
    import real_cloth
    from real_dress import _material
    cut = getattr(civil_cloth, cut)
    f.dressed = f.armoured = True
    f.shell, f.belt_out = civil_cloth.smooth(cut), 0.008
    civil_cloth.trousers(f, trousers, cut, seed, low=low)
    real_cloth.soles(f)
    front = scale(vest, 0.92) if vest is kit.WHITE else vest
    back = scale(shirt, 0.92) if shirt is kit.WHITE else shirt
    civil_cloth.coat(f, front, vest_team, _material(vest), cut, seed, dip=0.085)
    civil_cloth.sleeves(f, back, shirt_team, _material(shirt), cut, seed)
    real_cloth.collar(f, back, shirt_team)
    real_cloth.placket(f, front, vest_team, 5, scale(front, 0.5))


def _peak(f, color, y=1.700, z=0.125, wide=0.085, reach=0.070, team=PLAIN):
    ring = [(wide * cos(pi * i / 8), reach * sin(pi * i / 8)) for i in range(9)]
    f.put('head', moved(plate(ring, 0.012), multiply(translation((0, y, z - 0.035)), rotation(100, 0, 0))), color, team)


def _flat_cap(f, color=(0.34, 0.31, 0.27)):
    f.put('head', tube((0, 1.690, -0.008), (0, 1.735, 0.004), 0.112, 0.132, 14, 1.12, caps=False), color)
    f.put('head', ball((0, 1.738, 0.006), 0.134, 0.036, 0.150, 14, 4), scale(color, 1.08))
    f.put('head', ball((0, 1.774, 0.004), 0.014, 0.008, 0.014, 6, 3), color)
    _peak(f, scale(color, 0.86))


def _bowler(f, color=(0.17, 0.15, 0.15)):
    f.put('head', ball((0, 1.735, -0.008), 0.108, 0.098, 0.124, 14, 7), color)
    # The brim is curled up at the sides
    for a, b, r, q in ((1.708, 1.712, 0.108, 0.140), (1.712, 1.726, 0.140, 0.149), (1.726, 1.722, 0.149, 0.138), (1.722, 1.716, 0.138, 0.108)): f.put('head', tube((0, a, -0.008), (0, b, -0.008), r, q, 20, 1.14, caps=False), color)
    f.put('head', tube((0, 1.722, -0.008), (0, 1.748, -0.008), 0.112, 0.111, 16, 1.13, caps=False), kit.WHITE, NATION1)


def _hard_hat(f):
    """In the colour of the nation, as every firm has its own"""
    f.put('head', ball((0, 1.722, -0.006), 0.124, 0.110, 0.140, 16, 8), kit.WHITE, NATION1)
    f.put('head', tube((0, 1.700, 0.0), (0, 1.712, 0.0), 0.138, 0.134, 18, 1.18), kit.WHITE, NATION1)
    _peak(f, scale(kit.WHITE, 0.9), y=1.704, z=0.170, wide=0.100, reach=0.055, team=NATION1)
    for x in (-0.045, 0.0, 0.045): f.put('head', box((x, 1.824 - abs(x) * 0.30, -0.006), 0.012, 0.012, 0.10), scale(kit.WHITE, 0.85), NATION1)


def _bicorne(f, color=(0.12, 0.11, 0.13)):
    """Worn with its points to the sides"""
    left = [(0.225 * cos(a), 0.118 * max(0.0, sin(a)) ** 0.75) for a in (pi * i / 12 for i in range(13))]
    for z, k in ((-0.045, 1.0), (0.055, 0.86)):
        f.put('head', moved(plate([(x, y * k) for x, y in left], 0.022), translation((0, 1.690, z))), color)
        for (x0, y0), (x1, y1) in zip(left, left[1:]): f.put('head', tube((x0, 1.690 + y0 * k, z), (x1, 1.690 + y1 * k, z), 0.009, 0.009, 4, caps=False), armour.GOLD)
    f.put('head', ball((0, 1.735, 0.0), 0.110, 0.075, 0.112, 10, 5), color)
    f.put('head', moved(plate([(0.030 * cos(2 * pi * i / 10), 0.030 * sin(2 * pi * i / 10)) for i in range(10)], 0.012), translation((-0.070, 1.755, 0.074))), kit.WHITE, NATION2)
    f.put('head', ball((-0.070, 1.835, 0.050), 0.024, 0.060, 0.024, 6, 4), kit.WHITE, NATION1)


def _shovel(f):
    at = kit._handled(f, 0.40, lean=(16, -90, 10))
    blade = [(-0.075, 0.0), (-0.080, 0.15), (-0.045, 0.22), (0.0, 0.245), (0.045, 0.22), (0.080, 0.15), (0.075, 0.0)]
    f.hold('foreR', moved(plate(blade[::-1], 0.012), multiply(translation((0, 0.38, 0.012)), rotation(0, 90, 0))), (0.58, 0.59, 0.62), at=at)
    f.hold('foreR', tube((-0.050, -0.345, 0), (0.050, -0.345, 0), 0.016, 0.016, 6), kit.DARK_WOOD, at=at)


def _suitcase(f):
    x, y, z = kit.HAND_L
    at = translation((x + 0.03, y - 0.19, z))
    brown = Leather((0.46, 0.28, 0.15))
    f.hold('foreL', box((0, 0, 0), 0.115, 0.25, 0.37), brown, at=at)
    for dz in (-0.11, 0.11): f.hold('foreL', box((0, 0, dz), 0.121, 0.256, 0.026), Leather((0.30, 0.18, 0.10)), at=at)
    for dy in (-0.10, 0.10):
        for dz in (-0.165, 0.165): f.hold('foreL', box((0, dy, dz), 0.122, 0.050, 0.045), Leather((0.62, 0.44, 0.24)), at=at)
    f.hold('foreL', box((0, 0.150, 0), 0.022, 0.018, 0.115), Leather((0.30, 0.18, 0.10)), at=at)
    f.hold('foreL', box((0.062, 0.02, 0.0), 0.004, 0.090, 0.120), kit.WHITE, NATION2, at=at)


def worker_industrial(face):
    f = Figure(HUMANOID)
    _dress(f, face, STRAW, PLAIN, kit.WHITE, NATION1, (0.36, 0.30, 0.25), Leather((0.30, 0.19, 0.12)))
    kit.belt(f, kit.LEATHER)
    kit.neck_cloth(f, NATION2)
    kit.cropped_hair(f, _hair(face))
    if face == '-SouthAsia': armour.turban(f, STRAW, PLAIN)
    else: _flat_cap(f)
    if face in ('', '-NearEast', '-SouthAsia'): armour.moustache(f, _hair(face))
    kit.pickaxe(f, STEEL)
    return f, SINGLE


def worker_modern(face):
    f = Figure(HUMANOID)
    _dress(f, face, (0.32, 0.40, 0.52), PLAIN, ORANGE, PLAIN, (0.24, 0.29, 0.40), Leather((0.56, 0.38, 0.20)), seed=14)
    if geometry.LEVEL:
        from real_medieval import _onto_front
        from civil_cloth import around
        from real import _strap
        for y in (1.115, 1.255): f.put('torso', _strap(around(f.shell, y), 0.040, (0, y, 0)), SILVER)
        for s in (-1, 1): f.put('torso', _strap([_onto_front(f.shell, s * 0.098, 1.265 + 0.19 * k / 6, 0.004) for k in range(7)], 0.034, (0, 1.30, 0)), SILVER)
    else:
        for y in (1.10, 1.24): f.put('torso', tube((0, y, 0), (0, y + 0.04, 0), 0.196, 0.198, 9, 0.80, caps=False), SILVER)
    kit.belt(f, Leather((0.62, 0.45, 0.24)))
    f.put('hips', box((0.165, 0.965, 0.055), 0.070, 0.130, 0.110), Leather((0.62, 0.45, 0.24)))
    kit.cropped_hair(f, _hair(face))
    _hard_hat(f)
    _shovel(f)
    return f, SINGLE


def settler_industrial(face):
    f = Figure(HUMANOID)
    coat = (0.34, 0.27, 0.22)
    from later_people import _jacket
    _jacket(f, face, coat, (0.26, 0.25, 0.27), length=0.42, shirt=scale(coat, 0.8), open_=False, shoes=kit.BLACK, seed=15)
    kit.neck_cloth(f, NATION1)
    kit.cropped_hair(f, _hair(face))
    if face == '': kit.beard(f, BROWN)
    elif face in ('-NearEast', '-SouthAsia'): armour.moustache(f, BLACK)
    if face == '-SouthAsia': armour.turban(f, kit.WHITE, NATION1)
    elif face == '-NearEast': guns.fez(f)
    else: _bowler(f)
    kit.bedroll(f, kit.WHITE, NATION2)
    _suitcase(f)
    return f, SINGLE


def general_powder(face):
    f = Figure(RIDER, 1.0)
    f.broadside = True
    mounts.horse(f, mounts.GREY, (0.90, 0.88, 0.84))
    mounts.saddle_cloth(f, kit.WHITE, NATION1, armour.GOLD, PLAIN)
    mounts.bridle(f, armour.GOLD)
    p = mounts.rider(f)
    kit.body(p, SKIN[face], kit.WHITE, NATION1, shoes=kit.BLACK, covered=True)
    guns.tunic_uniform(p, trousers=(0.93, 0.90, 0.82), boots=kit.BLACK, belt=None, collar=armour.GOLD, collar_team=PLAIN, length=0.20, pack=False)
    armour.bandolier(p, kit.WHITE, NATION2, wide=0.075)
    guns.fringed_epaulettes(p, (0.88, 0.70, 0.30))
    kit.short_hair(p, (0.62, 0.58, 0.54) if face == '' else BLACK)
    if face in ('-NearEast', '-SouthAsia'):
        armour.moustache(p, BLACK)
        armour.turban(p, kit.WHITE, NATION2)
    else: _bicorne(p)
    guns.sabre(p)
    props.standard(f, 'body', (0.20, 0.95, -0.42), 2.45)
    return f, WHOLE


def general_modern(key):
    """In the cloth of the nation's army, see modern.SECOND_WAR"""
    face, color, _, details = SECOND_WAR.get(key, SECOND_WAR[''])
    if key == '': color = KHAKI
    f = Figure(HUMANOID, 1.12)
    kit.body(f, SKIN[face], color, shoes=kit.BLACK, covered=True)
    guns.tunic_uniform(f, color, PLAIN, trousers=scale(color, 0.90), boots=kit.BLACK, belt=Leather((0.26, 0.15, 0.09)), collar=scale(color, 0.88), collar_team=PLAIN, length=0.22, buttons=False, pack=False)
    for s in (-1, 1):
        f.put('arm' + ('R' if s < 0 else 'L'), box((s * 0.176, 1.500, 0), 0.105, 0.014, 0.052), armour.GOLD)
        f.put('torso', box((s * 0.040, 1.480, 0.098), 0.030, 0.034, 0.010), (0.72, 0.10, 0.10) if key in ('', '-England', '-Germany', '-Austria') else armour.GOLD)
    # Strap over the shoulder, to carry the weight at the belt
    armour.bandolier(f, Leather((0.26, 0.15, 0.09)), PLAIN, wide=0.030)
    # Ribbons over the pocket
    for i in range(3):
        for j in range(3): f.put('torso', box((0.056 + 0.030 * j, 1.392 - 0.017 * i, 0.166 - 0.004 * i), 0.028, 0.014, 0.010), kit.WHITE if (i + j) % 3 else armour.GOLD, (NATION1, NATION2, PLAIN)[(i * 2 + j) % 3])
    # Field glasses on a strap
    for s in (-1, 1):
        f.put('torso', tube((s * 0.030, 1.215, 0.185), (s * 0.034, 1.215, 0.275), 0.026, 0.034, 9), (0.12, 0.12, 0.12))
        f.put('torso', tube((s * 0.105, 1.500, 0.050), (s * 0.040, 1.235, 0.190), 0.008, 0.008, 4, caps=False), kit.LEATHER)
    f.put('torso', box((0, 1.215, 0.215), 0.040, 0.026, 0.050), (0.12, 0.12, 0.12))
    kit.cropped_hair(f, (0.60, 0.58, 0.55) if face in ('', '-NorthEurope', '-America', '-EastEurope') else BLACK)
    if face == '-SouthAsia':
        armour.moustache(f, BLACK)
        armour.turban(f, kit.WHITE, NATION1)
    elif key == '-France': guns.kepi(f, (0.16, 0.18, 0.26), PLAIN)
    elif key == '-NearEast': modern_dress.headcloth(f)
    elif key == '-SubSaharan': guns.slouch_hat(f, scale(color, 0.80), kit.WHITE, NATION1)
    elif key == '-Andes': guns.kepi(f, color, PLAIN)
    else: guns.peaked_cap(f, color, PLAIN)
    if key == '-Japan': modern_dress.long_sword(f)
    props.rolled_plans(f)
    f.hold('foreR', tube((0, -0.10, 0), (0, 0.34, 0), 0.013, 0.009, 6), Leather((0.36, 0.20, 0.10)), at=kit._in_right_hand((30, -20, 6)))
    props.standard(f, 'hips', (-0.02, 0.62, -0.30), 2.30)
    return f, SINGLE


UNITS = {}
for _face in FACES:
    for _name, _make in (('Worker-Industrial', worker_industrial), ('Worker-Modern', worker_modern), ('Settler-Industrial', settler_industrial), ('Great General-Powder', general_powder)):
        UNITS[_name + _face] = lambda make=_make, face=_face: make(face)
for _key in ('', '-EastAsia', '-NearEast', '-Andes', '-SouthAsia', '-SubSaharan', '-England', '-Germany', '-Austria', '-France', '-Russia', '-Japan', '-China'):
    UNITS['Great General-Modern' + _key] = lambda key=_key: general_modern(key)

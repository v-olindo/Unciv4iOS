"""Great people, clergy, admirals and fishermen once the dress and ships of the first ages are out of place. See later_life.py and UnitModelLookup.LATER_DRESS."""
from math import cos, pi, sin
import armour
import geometry
import guns
import industrial
import kit
import medieval
import modern
import modern_dress
import props
import renaissance
import ships
from figure import NATION1, NATION2, PLAIN, SINGLE, WHOLE, Figure
from geometry import Leather, Metal, ball, box, moved, multiply, plate, rotation, scale, translation, tube
from later_life import FACES, _bowler, _dress, _flat_cap, _hair, _hard_hat, _suitcase
from renaissance import BLACK, BROWN, SKIN
from rigs import HUMANOID, ship

LINEN, INK, SHOES = (0.94, 0.93, 0.90), (0.15, 0.15, 0.18), Leather((0.12, 0.10, 0.09))
GREY_HAIR = (0.66, 0.64, 0.61)


def _jacket(f, face, color, trousers, length=0.16, shirt=LINEN, tie=NATION1, open_=True, shoes=SHOES, loose=False, buttons=2, seed=1, flare=0.12, collar=True, knobs=1.9):
    """A coat over a shirt and tie, trousers over the shoes. [length]: of the skirts below the belt. [flare]: how much wider they get. [knobs]: how light the buttons are."""
    kit.body(f, SKIN[face], color, shoes=shoes, covered=True)
    if not geometry.LEVEL:
        guns.tunic_uniform(f, color, PLAIN, trousers=trousers, boots=shoes, belt=None, collar=shirt, collar_team=PLAIN, length=length, buttons=False, pack=False)
        f.put('torso', box((0, 1.34, 0.158), 0.040, 0.26, 0.022), kit.WHITE, tie)
        return
    import civil_cloth
    import real_cloth
    from real import _skirt_mesh, sheet
    from real_dress import _material
    from real_medieval import _onto_front
    f.dressed = f.armoured = True
    cut = civil_cloth.LOOSE if loose else civil_cloth.TAILORED
    f.shell = shell = civil_cloth.smooth(cut)
    civil_cloth.trousers(f, trousers, civil_cloth.TAILORED, seed, low=0.10)
    real_cloth.soles(f)
    civil_cloth.coat(f, color, PLAIN, _material(color), cut, seed, skirt=True)
    civil_cloth.sleeves(f, color, PLAIN, _material(color), cut, seed)
    _skirt_mesh(f, color, PLAIN, 1.040, length - 0.010, 0.186, 0.190 + flare * length, 4 + seed % 4, 0.030 if loose else 0.016, 420, 0.82)
    if collar: real_cloth.collar(f, shirt)
    if open_:
        def strip(rows, paint, team, lift): f.put('torso', sheet([[_onto_front(shell, x, y, lift) for x in xs] for y, xs in rows], 0.004, (0, 1.25, 0)), paint, team)
        strip([(y, (-w, -w / 2, 0.0, w / 2, w)) for y, w in ((1.460, 0.056), (1.40, 0.048), (1.33, 0.036), (1.26, 0.022), (1.20, 0.006))], shirt, PLAIN, 0.003)
        strip([(y, (-w, 0.0, w)) for y, w in ((1.455, 0.018), (1.425, 0.013), (1.34, 0.020), (1.27, 0.024), (1.225, 0.004))], kit.WHITE, tie, 0.015)
        for s in (-1, 1): strip([(y, (s * a, s * (a + b) / 2, s * b)) for y, a, b in ((1.468, 0.054, 0.080), (1.41, 0.049, 0.096), (1.36, 0.042, 0.086), (1.28, 0.026, 0.050), (1.195, 0.004, 0.014))], scale(color, 0.84), PLAIN, 0.008)
    for i in range(buttons):
        y = 1.165 - 0.075 * i if buttons == 2 else 1.43 - 0.055 * i
        f.put('torso', ball(_onto_front(shell, 0.012 if buttons == 2 else 0.0, y, 0.008), 0.009, 0.009, 0.006, 6, 3), scale(color, 0.5) if buttons == 2 else scale(color, knobs))


def _tie(f, team):
    if not geometry.LEVEL: return f.put('torso', box((0, 1.33, 0.170), 0.036, 0.24, 0.020), kit.WHITE, team)
    from real import sheet
    from real_medieval import _onto_front
    f.put('torso', sheet([[_onto_front(f.shell, x, y, 0.017) for x in (-w, 0.0, w)] for y, w in ((1.455, 0.018), (1.425, 0.013), (1.34, 0.020), (1.24, 0.026), (1.175, 0.027), (1.145, 0.004))], 0.004, (0, 1.25, 0)), kit.WHITE, team)


def _bib(f, cloth):
    """The front of dungarees and the straps that hold it, buckled"""
    if not geometry.LEVEL: return f.put('torso', box((0, 1.22, 0.150), 0.21, 0.28, 0.040), cloth)
    from civil_cloth import around
    from real import _strap, sheet
    from real_medieval import _onto_front
    f.put('torso', sheet([[_onto_front(f.shell, w * i / 4, y, 0.006) for i in range(-4, 5)] for y, w in ((1.375, 0.092), (1.32, 0.098), (1.25, 0.106), (1.18, 0.122), (1.11, 0.148), (1.05, 0.165), (1.00, 0.172))], 0.005, (0, 1.2, 0)), cloth)
    f.put('torso', sheet([[_onto_front(f.shell, 0.050 * i / 2, y, 0.012) for i in range(-2, 3)] for y in (1.330, 1.290, 1.245)], 0.004, (0, 1.2, 0)), scale(cloth, 0.86))
    f.put('hips', _strap(around(f.shell, 1.028, 0.009), 0.084, (0, 1.028, 0)), cloth)
    for s in (-1, 1):
        f.put('torso', _strap([_onto_front(f.shell, s * 0.078, 1.350, 0.010), _onto_front(f.shell, s * 0.084, 1.410, 0.007), _onto_front(f.shell, s * 0.092, 1.460, 0.007), (s * 0.100, 1.512, 0.012), (s * 0.096, 1.505, -0.060), (s * 0.070, 1.430, -0.150), (s * 0.030, 1.300, -0.175)], 0.030, (0, 1.30, -0.01)), cloth)
        f.put('torso', ball(_onto_front(f.shell, s * 0.078, 1.352, 0.014), 0.012, 0.012, 0.005, 9, 3), armour.GOLD)


def _glasses(f):
    for s in (-1, 1):
        ring = [(s * 0.034 + 0.022 * cos(2 * pi * i / 10), 1.640 + 0.020 * sin(2 * pi * i / 10), 0.122) for i in range(11)]
        for a, b in zip(ring, ring[1:]): f.put('head', tube(a, b, 0.0035, 0.0035, 4, caps=False), (0.12, 0.11, 0.10))
        f.put('head', tube((s * 0.056, 1.642, 0.120), (s * 0.084, 1.646, 0.020), 0.0035, 0.0035, 4, caps=False), (0.12, 0.11, 0.10))
    f.put('head', tube((-0.012, 1.643, 0.124), (0.012, 1.643, 0.124), 0.0035, 0.0035, 4, caps=False), (0.12, 0.11, 0.10))


def _top_hat(f):
    f.put('head', tube((0, 1.700, -0.008), (0, 1.712, -0.008), 0.160, 0.163, 20, 1.14), INK)
    f.put('head', tube((0, 1.705, -0.008), (0, 1.885, -0.012), 0.108, 0.114, 18, 1.13), INK)
    f.put('head', tube((0, 1.714, -0.008), (0, 1.748, -0.009), 0.111, 0.112, 18, 1.13, caps=False), kit.WHITE, NATION1)


def _broad_hat(f, color=INK):
    f.put('head', tube((0, 1.700, -0.008), (0, 1.710, -0.008), 0.205, 0.208, 22, 1.05), color)
    f.put('head', ball((0, 1.725, -0.008), 0.112, 0.080, 0.124, 14, 6), color)
    f.put('head', tube((0, 1.712, -0.008), (0, 1.730, -0.008), 0.115, 0.114, 18, 1.12, caps=False), kit.WHITE, NATION1)


def _flask(f):
    """Conical, with something in the colour of the nation in it"""
    x, y, z = kit.HAND_R
    at = translation((x, y - 0.02, z + 0.02))
    glass = (0.80, 0.90, 0.93)
    f.hold('foreR', tube((0, 0.16, 0), (0, 0.24, 0), 0.020, 0.020, 10), glass, at=at)
    f.hold('foreR', tube((0, 0.10, 0), (0, 0.16, 0), 0.052, 0.020, 12), glass, at=at)
    f.hold('foreR', tube((0, 0.02, 0), (0, 0.10, 0), 0.080, 0.052, 12), kit.WHITE, NATION1, at=at)


def _notes(f):
    at = props._left((-48, 14, 0), 0.08, 0.06)
    f.hold('foreL', box((0, 0, 0), 0.215, 0.29, 0.012), Leather((0.42, 0.28, 0.16)), at=at)
    f.hold('foreL', box((0, -0.01, 0.009), 0.190, 0.25, 0.006), LINEN, at=at)
    f.hold('foreL', box((0, 0.130, 0.014), 0.070, 0.024, 0.012), Metal((0.62, 0.63, 0.66)), at=at)
    for i in range(5): f.hold('foreL', box((-0.01, 0.075 - 0.036 * i, 0.013), 0.14, 0.006, 0.003), INK, at=at)


def _satchel(f):
    f.put('hips', box((0.205, 0.93, 0.02), 0.075, 0.20, 0.25), Leather((0.45, 0.28, 0.15)))
    f.put('hips', box((0.247, 0.97, 0.02), 0.012, 0.12, 0.255), Leather((0.36, 0.21, 0.11)))
    armour.bandolier(f, Leather((0.36, 0.21, 0.11)), PLAIN, wide=0.034)


def _older(f, face):
    kit.cropped_hair(f, GREY_HAIR)
    if face in ('', '-NearEast', '-SouthAsia'): armour.moustache(f, GREY_HAIR)


# --- Great people

def artist_industrial(face):
    """In a smock over his trousers"""
    f = Figure(HUMANOID)
    _jacket(f, face, (0.62, 0.66, 0.74), (0.30, 0.27, 0.25), length=0.50, open_=False, loose=True, seed=2)
    kit.neck_cloth(f, NATION1)
    kit.cropped_hair(f, _hair(face))
    if face == '': kit.beard(f, BROWN)
    props.beret(f)
    props.palette_and_brush(f)
    return f, SINGLE


def artist_modern(face):
    """Dark pullover, dungarees with splashes of paint. Elsewhere what painters of the time wore there, see modern_dress.py."""
    f = Figure(HUMANOID)
    if face in ('-EastAsia', '-SouthAsia'):
        # The long gown of a scholar; a long shirt with a shawl
        color = (0.25, 0.31, 0.42) if face == '-EastAsia' else (0.93, 0.89, 0.80)
        _jacket(f, face, color, INK if face == '-EastAsia' else LINEN, shirt=color, length=0.93 if face == '-EastAsia' else 0.44, open_=False, buttons=5 if face == '-EastAsia' else 3, loose=True, seed=3, flare=0.075 if face == '-EastAsia' else 0.12, collar=face == '-EastAsia', knobs=0.6)
        if face == '-SouthAsia': kit.shoulder_wrap(f, kit.WHITE, NATION1, 0.02)
        kit.cropped_hair(f, _hair(face))
        if face == '-SouthAsia': armour.moustache(f, _hair(face))
        _glasses(f)
        props.palette_and_brush(f)
        return f, SINGLE
    if face == '-SubSaharan':
        # A pale coat over shirt and tie
        _jacket(f, face, (0.86, 0.83, 0.74), (0.36, 0.30, 0.25), length=0.34, seed=3)
        kit.cropped_hair(f, _hair(face))
        kit.beard(f, _hair(face))
        modern_dress.round_cap(f)
        props.palette_and_brush(f)
        return f, SINGLE
    denim = (0.32, 0.42, 0.58)
    _dress(f, face, INK, PLAIN, INK, PLAIN, denim, Leather((0.50, 0.33, 0.19)), cut='LOOSE', seed=3)
    _bib(f, denim)
    if face != '-Andes': # they would show through the poncho
        for i, (x, y, z, c) in enumerate(((-0.07, 1.30, 0.190, (0.90, 0.25, 0.18)), (0.06, 1.22, 0.190, (0.95, 0.80, 0.22)), (0.02, 1.36, 0.186, (0.92, 0.92, 0.90)), (-0.03, 1.15, 0.186, (0.25, 0.66, 0.42)))):
            f.put('torso', ball((x, y, z), 0.018, 0.022, 0.008, 7, 3), c)
    kit.cropped_hair(f, _hair(face))
    _glasses(f)
    if face == '-NearEast': guns.fez(f)
    elif face == '-Andes':
        modern_dress.poncho(f)
        armour.felt_hat(f)
    else: props.beret(f)
    props.palette_and_brush(f)
    return f, SINGLE


# Of Europe only: elsewhere what people wear in cultures.py went on until the Industrial era

def _gown(f, color, team=PLAIN, trim=kit.FUR, trim_team=PLAIN):
    kit.body(f, SKIN[''], color, team, shoes=SHOES, covered=True)
    armour.long_robe(f, color, team, trim=trim, trim_team=trim_team)


def _doublet(f, color, team, hose, seed):
    """Padded doublet to the hips, close breeches and stockings, white collar"""
    kit.body(f, SKIN[''], color, team, shoes=SHOES, covered=True)
    guns.tunic_uniform(f, color, team, trousers=hose, boots=hose, belt=Leather((0.26, 0.17, 0.10)), collar=LINEN, collar_team=PLAIN, length=0.16, pack=False)


def _chaperon(f, team=NATION1):
    """Rolled cloth round the head with an end hanging down"""
    f.put('head', tube((0, 1.690, -0.004), (0, 1.755, -0.004), 0.140, 0.136, 14, 1.06), kit.WHITE, team)
    f.put('head', ball((0.02, 1.765, -0.01), 0.112, 0.050, 0.116, 12, 4), kit.scale(kit.WHITE, 0.86), team)
    f.put('head', tube((0.125, 1.74, -0.03), (0.150, 1.50, -0.05), 0.030, 0.044, 7), kit.WHITE, team)


def artist_medieval():
    """Painter of a guild: short belted gown over hose, coif"""
    f = Figure(HUMANOID)
    kit.body(f, SKIN[''], (0.56, 0.42, 0.28), shoes=SHOES, covered=True)
    kit.trousers(f, (0.42, 0.24, 0.20))
    kit.tunic(f, (0.56, 0.42, 0.28), 0.44, trim=kit.WHITE, trim_team=NATION1)
    kit.shoulder_wrap(f, kit.WHITE, NATION1, 0.02)
    kit.belt(f, kit.LEATHER)
    kit.bobbed_hair(f, BROWN)
    _chaperon(f)
    props.palette_and_brush(f)
    return f, SINGLE


def artist_renaissance():
    f = Figure(HUMANOID)
    _doublet(f, kit.WHITE, NATION1, (0.24, 0.20, 0.22), 21)
    kit.cloak(f, (0.24, 0.18, 0.16), length=0.50)
    kit.bobbed_hair(f, BROWN)
    kit.beard(f, BROWN)
    props.beret(f)
    props.palette_and_brush(f)
    return f, SINGLE


def scientist_medieval():
    """Doctor of a university: long dark gown edged in the nation's colour, red hood"""
    f = Figure(HUMANOID)
    _gown(f, (0.26, 0.22, 0.27), trim=kit.WHITE, trim_team=NATION1)
    props.long_hood(f, (0.50, 0.13, 0.15))
    kit.beard(f, GREY_HAIR)
    props.armillary_sphere(f)
    props.book(f, (0.48, 0.18, 0.12))
    return f, SINGLE


def scientist_renaissance():
    """Astronomer: black gown with a fur edge, square cap, long beard"""
    f = Figure(HUMANOID)
    _gown(f, (0.18, 0.17, 0.19))
    f.put('torso', tube((0, 1.455, 0.006), (0, 1.505, 0.004), 0.118, 0.096, 14, 0.95), LINEN)
    kit.cropped_hair(f, GREY_HAIR)
    props.white_beard(f, (0.80, 0.78, 0.74))
    f.put('head', tube((0, 1.700, -0.006), (0, 1.752, -0.006), 0.118, 0.150, 4, 1.05), kit.WHITE, NATION1)
    props.armillary_sphere(f)
    props.open_scroll(f)
    return f, SINGLE


def merchant_medieval():
    f = Figure(HUMANOID)
    _gown(f, kit.WHITE, NATION1)
    kit.belt(f, armour.GOLD)
    kit.bobbed_hair(f, BROWN)
    _chaperon(f, NATION2)
    props.scales(f)
    props.money_bag(f)
    return f, SINGLE


def merchant_renaissance():
    """Fur-lined coat over a doublet, flat cap, golden chain"""
    f = Figure(HUMANOID)
    _doublet(f, (0.42, 0.14, 0.13), PLAIN, (0.20, 0.17, 0.18), 24)
    kit.cloak(f, kit.WHITE, NATION1, 0.72)
    kit.shoulder_fur(f, kit.FUR)
    kit.necklace(f, armour.GOLD, y=1.43, drop=0.060)
    kit.beard(f, BROWN)
    kit.cropped_hair(f, BROWN)
    _flat_cap(f, (0.18, 0.15, 0.16))
    props.scales(f)
    props.money_bag(f)
    return f, SINGLE


def engineer_medieval():
    """Master mason: wool tunic, leather apron, felt hat"""
    f = Figure(HUMANOID)
    kit.body(f, SKIN[''], kit.WHITE, NATION1, shoes=kit.LEATHER, covered=True)
    kit.trousers(f, (0.40, 0.34, 0.27))
    kit.tunic(f, kit.WHITE, 0.40, NATION1)
    props.leather_apron(f)
    kit.beard(f, BROWN)
    kit.bobbed_hair(f, BROWN)
    armour.felt_hat(f)
    props.set_square(f)
    props.rolled_plans(f)
    return f, SINGLE


def engineer_renaissance():
    f = Figure(HUMANOID)
    _doublet(f, (0.36, 0.27, 0.20), PLAIN, (0.46, 0.40, 0.32), 26)
    armour.bandolier(f, kit.WHITE, NATION1, wide=0.085)
    kit.bobbed_hair(f, GREY_HAIR)
    props.white_beard(f, (0.80, 0.78, 0.74))
    props.beret(f)
    props.set_square(f)
    props.rolled_plans(f)
    return f, SINGLE


def scientist_industrial(face):
    f = Figure(HUMANOID)
    _jacket(f, face, (0.24, 0.22, 0.24), (0.38, 0.36, 0.34), length=0.52, seed=4)
    _older(f, face)
    if face == '': kit.beard(f, GREY_HAIR)
    _glasses(f)
    if face == '-SouthAsia': armour.turban(f, kit.WHITE, NATION2)
    props.armillary_sphere(f)
    props.book(f, kit.WHITE, NATION1)
    return f, SINGLE


def scientist_modern(face):
    f = Figure(HUMANOID)
    white = (0.90, 0.91, 0.92)
    if face == '-EastAsia': _jacket(f, face, white, (0.26, 0.28, 0.34), shirt=white, length=0.46, open_=False, buttons=6, seed=5)
    else: _jacket(f, face, white, (0.26, 0.28, 0.34) if face != '-SubSaharan' else (0.45, 0.37, 0.27), length=0.46, seed=5)
    _older(f, face)
    if face == '-SouthAsia': armour.turban(f, LINEN, PLAIN)
    elif face == '-NearEast': guns.fez(f)
    elif face == '-SubSaharan': modern_dress.round_cap(f)
    elif face == '-Andes': modern_dress.scarf(f)
    _glasses(f)
    _flask(f)
    _notes(f)
    return f, SINGLE


def merchant_industrial(face):
    f = Figure(HUMANOID)
    _jacket(f, face, (0.30, 0.20, 0.16), (0.52, 0.48, 0.42), length=0.52, seed=6)
    _older(f, face)
    if face == '-SouthAsia': armour.turban(f, kit.WHITE, NATION1)
    elif face == '-NearEast': guns.fez(f)
    else: _top_hat(f)
    kit.staff(f, 0.98)
    props.money_bag(f)
    return f, SINGLE


def merchant_modern(face):
    f = Figure(HUMANOID)
    cloth = {'-SouthAsia': (0.88, 0.84, 0.74), '-SubSaharan': (0.36, 0.30, 0.25), '-EastAsia': (0.30, 0.33, 0.36)}.get(face, (0.20, 0.23, 0.32))
    if face in ('-EastAsia', '-SouthAsia'):
        _jacket(f, face, cloth, cloth, shirt=cloth, open_=False, buttons=5, seed=7, knobs=0.5)
        modern_dress.pockets(f, cloth, low=face == '-EastAsia')
    else: _jacket(f, face, cloth, cloth, seed=7)
    kit.cropped_hair(f, _hair(face))
    {'-NearEast': guns.fez, '-SouthAsia': modern_dress.cotton_cap, '-SubSaharan': modern_dress.round_cap, '-Andes': armour.felt_hat}.get(face, lambda f: None)(f)
    _suitcase(f)
    # A telephone
    x, y, z = kit.HAND_R
    at = multiply(translation((x, y + 0.05, z + 0.03)), rotation(-20, 0, 0))
    f.hold('foreR', box((0, 0.03, 0), 0.062, 0.215, 0.046), (0.72, 0.69, 0.62), at=at)
    f.hold('foreR', box((0, 0.02, 0.025), 0.044, 0.085, 0.005), (0.20, 0.20, 0.21), at=at)
    f.hold('foreR', tube((0.018, 0.13, 0), (0.018, 0.25, 0), 0.008, 0.006, 6), (0.12, 0.12, 0.13), at=at)
    return f, SINGLE


def engineer_industrial(face):
    f = Figure(HUMANOID)
    _dress(f, face, LINEN, PLAIN, (0.34, 0.29, 0.25), PLAIN, (0.27, 0.26, 0.28), SHOES, seed=8)
    kit.neck_cloth(f, NATION1)
    _older(f, face)
    if face == '': kit.beard(f, GREY_HAIR)
    if face == '-SouthAsia': armour.turban(f, LINEN, PLAIN)
    else: _bowler(f)
    props.set_square(f)
    props.rolled_plans(f)
    return f, SINGLE


def engineer_modern(face):
    f = Figure(HUMANOID)
    if face in ('-EastAsia', '-SubSaharan'):
        # Closed to the neck; the safari jacket worn open over a shirt without a tie
        cloth = (0.34, 0.39, 0.45) if face == '-EastAsia' else (0.72, 0.62, 0.45)
        _jacket(f, face, cloth, (0.26, 0.27, 0.31) if face == '-EastAsia' else scale(cloth, 0.94), shirt=cloth, open_=False, buttons=5, length=0.20, seed=9, knobs=0.5)
        modern_dress.pockets(f, cloth)
        if face == '-SubSaharan': kit.belt(f, cloth)
    else: _jacket(f, face, (0.46, 0.43, 0.38), (0.26, 0.27, 0.31), seed=9)
    kit.cropped_hair(f, _hair(face))
    if face == '-SouthAsia':
        kit.beard(f, _hair(face))
        armour.turban(f, kit.WHITE, NATION1)
    elif face == '-NearEast': guns.fez(f)
    elif face == '-Andes': armour.felt_hat(f)
    else: _hard_hat(f)
    _glasses(f)
    props.set_square(f)
    props.rolled_plans(f)
    return f, SINGLE


# --- Clergy, of no particular faith

def missionary_industrial(face):
    f = Figure(HUMANOID)
    _jacket(f, face, INK, INK, length=0.80, open_=False, buttons=8, seed=10)
    kit.cropped_hair(f, _hair(face))
    if face == '-SouthAsia': armour.turban(f, LINEN, PLAIN)
    else: _broad_hat(f)
    _satchel(f)
    kit.staff(f, 1.55)
    props.book(f, kit.WHITE, NATION1)
    return f, SINGLE


def missionary_modern(face):
    """Shirt, tie and backpack; elsewhere the long gowns of the region"""
    f = Figure(HUMANOID)
    if face in ('-EastAsia', '-NearEast', '-SubSaharan', '-SouthAsia'):
        color, length = {'-EastAsia': ((0.47, 0.48, 0.49), 0.84), '-NearEast': ((0.92, 0.91, 0.87), 0.86), '-SubSaharan': ((0.88, 0.86, 0.80), 0.80), '-SouthAsia': ((0.90, 0.55, 0.20), 0.56)}[face]
        _jacket(f, face, color, color, shirt=color, length=length, open_=False, buttons=3, loose=True, seed=11, flare=0.09, collar=face != '-SouthAsia', knobs=0.7)
        if face != '-EastAsia': kit.cropped_hair(f, _hair(face))
        if face == '-NearEast':
            armour.moustache(f, _hair(face))
            modern_dress.headcloth(f, check=(0.93, 0.91, 0.86))
        elif face == '-SubSaharan': modern_dress.round_cap(f)
        elif face == '-SouthAsia': kit.shoulder_wrap(f, kit.WHITE, NATION1, 0.02)
        else: kit.shoulder_wrap(f, kit.WHITE, NATION1, 0.02)
        _satchel(f)
        props.book(f, INK, PLAIN)
        return f, SINGLE
    _dress(f, face, LINEN, PLAIN, LINEN, PLAIN, (0.20, 0.21, 0.26), SHOES, cut='LOOSE', seed=11)
    _tie(f, NATION1)
    kit.cropped_hair(f, _hair(face))
    f.put('torso', box((0, 1.27, -0.235), 0.28, 0.36, 0.14), (0.24, 0.30, 0.40))
    f.put('torso', box((0, 1.20, -0.315), 0.20, 0.17, 0.05), (0.19, 0.24, 0.33))
    if geometry.LEVEL:
        from real import _strap
        from real_medieval import _onto_front
        for s in (-1, 1): f.put('torso', _strap([(s * 0.110, 1.500, -0.060), (s * 0.110, 1.508, 0.010)] + [_onto_front(f.shell, s * (0.110 + 0.0008 * k * k), 1.465 - 0.035 * k, 0.005) for k in range(8)] + [(s * 0.200, 1.180, 0.030), (s * 0.170, 1.150, -0.130)], 0.034, (0, 1.30, -0.02)), (0.19, 0.24, 0.33))
    else:
        for s in (-1, 1): f.put('torso', tube((s * 0.105, 1.500, -0.05), (s * 0.125, 1.20, 0.150), 0.017, 0.017, 6), (0.19, 0.24, 0.33))
    props.book(f, INK, PLAIN)
    return f, SINGLE


def inquisitor_industrial():
    f = Figure(HUMANOID)
    _jacket(f, '', INK, INK, length=0.80, open_=False, buttons=8, seed=12)
    kit.cloak(f, scale(INK, 0.8), length=0.80)
    kit.cropped_hair(f, GREY_HAIR)
    _broad_hat(f)
    # A lantern
    x, y, z = kit.HAND_R
    at = translation((x, y - 0.20, z + 0.02))
    brass = Metal((0.72, 0.56, 0.28))
    for dy, r in ((-0.11, 0.058), (0.05, 0.058)): f.hold('foreR', tube((0, dy, 0), (0, dy + 0.018, 0), r, r, 10), brass, at=at)
    f.hold('foreR', tube((0, -0.09, 0), (0, 0.05, 0), 0.045, 0.045, 10), (1.0, 0.82, 0.42), at=at)
    f.hold('foreR', tube((0, 0.068, 0), (0, 0.13, 0), 0.050, 0.012, 10), brass, at=at)
    f.hold('foreR', tube((0, 0.13, 0), (0, 0.19, 0), 0.006, 0.006, 5), brass, at=at)
    props.book(f, (0.48, 0.12, 0.12))
    return f, SINGLE


def prophet_modern():
    """White linen, a shawl in the nation's colours; the disc of rays stays"""
    f = Figure(HUMANOID)
    _jacket(f, '', (0.93, 0.92, 0.88), (0.90, 0.88, 0.83), length=0.40, open_=False, loose=True, seed=13)
    kit.shoulder_wrap(f, kit.WHITE, NATION1, 0.02)
    props.white_beard(f)
    props.sun_disc(f)
    kit.staff(f, 1.85, hook=True)
    return f, SINGLE


# --- At sea

def _flagship(make, foot, top, size, pole=0.016):
    """A warship of the time under the great banner of an admiral"""
    def banner(f):
        x, y, z = foot
        f.put('hull', tube(foot, (x, top, z), pole, pole * 0.75, 6), kit.WOOD)
        f.put('hull', ball((x, top + 0.02, z), pole * 1.6, pole * 1.6, pole * 1.6, 7, 4), armour.GOLD)
        long = size * 1.25
        f.flags = []  # instead of the ship's own
        f.flag('hull', (x, top - 0.02, z - pole), (0, -0.03 * long, -long), (0, -long * 0.64, 0))
        return f
    usual, props.standard = props.standard, lambda *a, **k: None  # the banner takes its place
    try: f, slots = make()
    finally: props.standard = usual
    far = getattr(f, 'far', None)
    if far: f.far = lambda: banner(far())
    return banner(f), slots


def admiral_medieval(): return _flagship(medieval.galleass, (0, 0.90, -1.14), 1.62, 0.46)
def admiral_powder(): return _flagship(renaissance.ship_of_the_line, (0, 0.80, -1.12), 1.50, 0.52)
def _turret_ship():
    """Like HMS Devastation of 1871: low iron hull, a twin turret at each end of the breastwork, two funnels one behind the other and a single mast without sails"""
    f = Figure(ship(rowlock=(0.33, 0.24), crew_at=(0, 0.40, 0.80), crew_size=0.26, sail_at=(0, 0.4, 0), guns=[(0.30, 0.50)]), 1.14)
    f.broadside = f.painted = True
    iron, light, buff = (0.17, 0.18, 0.21), (0.86, 0.85, 0.80), (0.80, 0.66, 0.38)
    st = [(-1.18, 0.12, 0.08, 0.27), (-0.90, 0.27, -0.04, 0.25), (-0.36, 0.33, -0.12, 0.25), (0.40, 0.33, -0.12, 0.25), (0.90, 0.22, -0.06, 0.27), (1.20, 0.03, -0.02, 0.31)]
    ships.hull(f, st, iron, kit.WHITE, NATION1, (0.42, 0.14, 0.12), (0.66, 0.55, 0.40), deck_drop=0.02, band_height=0.040)
    f.put('hull', tube((0, 0.0, 1.14), (0, -0.02, 1.34), 0.055, 0.010, 7), iron)
    f.put('hull', box((0, 0.30, 0.0), 0.50, 0.13, 1.06), iron)
    f.put('hull', box((0, 0.37, 0.0), 0.47, 0.014, 1.02), (0.66, 0.55, 0.40))
    for z, facing in ((0.66, 1), (-0.66, -1)):
        f.put('hull', tube((0, 0.24, z), (0, 0.46, z), 0.165, 0.165, 18), light)
        f.put('hull', tube((0, 0.46, z), (0, 0.475, z), 0.172, 0.160, 18), iron)
        for dx in (-0.055, 0.055): f.put('hull', tube((dx, 0.39, z + facing * 0.13), (dx, 0.405, z + facing * 0.42), 0.032, 0.024, 9), guns.GUNMETAL)
    guns.muzzle_flash(f, (0, 0.41, 1.10), 0.55)
    f.put('hull', box((0, 0.45, -0.02), 0.26, 0.15, 0.62), light)
    f.put('hull', box((0, 0.545, 0.02), 0.44, 0.020, 0.78), (0.66, 0.55, 0.40))
    for s in (-1, 1):
        for z in (-0.32, 0.0, 0.34): f.put('hull', tube((s * 0.21, 0.37, z), (s * 0.21, 0.54, z), 0.010, 0.010, 5), light)
        for z in (-0.20, 0.14):
            f.put('hull', geometry.ball((s * 0.215, 0.60, z), 0.032, 0.030, 0.105, 9, 5), light)
    for z in (-0.12, 0.12):
        f.put('hull', tube((0, 0.55, z), (0, 0.90, z - 0.01), 0.062, 0.058, 14), buff)
        f.put('hull', tube((0, 0.84, z - 0.008), (0, 0.91, z - 0.01), 0.063, 0.063, 14), INK)
        for i, (y, dz, r) in enumerate(((0.97, -0.04, 0.050), (1.04, -0.12, 0.066), (1.12, -0.23, 0.082))): f.put('sail', ball((0.02 * i, y, z + dz), r, r * 0.85, r, 8, 5), (0.42, 0.41, 0.42))
    f.put('hull', box((0, 0.60, 0.32), 0.40, 0.10, 0.10), light)
    # The mast carries a fighting top and signal yard only
    f.put('hull', tube((0, 0.55, 0.24), (0, 1.36, 0.22), 0.022, 0.010, 7), buff)
    f.put('hull', tube((0, 0.92, 0.232), (0, 0.97, 0.231), 0.050, 0.066, 12), light)
    f.put('hull', tube((-0.20, 1.12, 0.226), (0.20, 1.12, 0.226), 0.008, 0.008, 5), buff)
    props.standard(f, 'hull', (0, 0.26, -1.10), 0.82, 0.30)
    for at in ((-0.17, 0.25, 0.80), (0.16, 0.25, 0.86), (0.17, 0.25, -0.84), (-0.17, 0.555, 0.26)): ships.deckhand(f, at, 0.17, cloth=(0.12, 0.14, 0.26), team=PLAIN, hair=(0.95, 0.94, 0.92))
    return f, WHOLE


def admiral_industrial(): return _flagship(_turret_ship, (0, 0.24, -1.08), 0.86, 0.42, 0.012)
def admiral_modern(): return _flagship(modern.battleship, (0, 0.20, -1.10), 0.66, 0.32, 0.008)


def _fishing_rig(): return Figure(ship(rowlock=(0.24, 0.17), crew_at=(0, 0.22, 0.52), crew_size=0.36, sail_at=(0, 0.2, 0)), 1.08)


def _seaman(f, at, size, oilskin):
    """In oilskins from neck to boots, with a hat against the spray"""
    p = ships.deckhand(f, at, size, cloth=oilskin, team=PLAIN)
    p.put('hips', tube((0, 0.84, 0), (0, 1.02, 0), 0.185, 0.175, 8, 0.76), oilskin)
    for side, s in (('R', -1), ('L', 1)):
        p.put('arm' + side, tube((s * 0.200, 1.45, 0), (s * 0.24, 1.13, 0), 0.080, 0.062, 6), oilskin)
        p.put('fore' + side, tube((s * 0.24, 1.16, 0), (s * 0.25, 0.92, 0.01), 0.062, 0.056, 6), oilskin)
        p.put('leg' + side, tube((s * 0.095, 0.95, 0), (s * 0.11, 0.47, 0), 0.112, 0.082, 6), oilskin)
        p.put('shin' + side, tube((s * 0.11, 0.51, 0), (s * 0.11, 0.0, 0), 0.080, 0.070, 6), INK)
    p.put('head', tube((0, 1.690, -0.02), (0, 1.706, -0.02), 0.165, 0.140, 8, 1.15), oilskin)
    p.put('head', ball((0, 1.715, -0.014), 0.112, 0.085, 0.120, 8, 4), oilskin)
    return p


def _net(f, x, y, z, wide=0.16):
    f.put('hull', ball((x, y, z), wide, 0.075, wide * 0.8, 12, 5), (0.24, 0.46, 0.40))
    for i in range(7):
        a = 2 * pi * i / 7
        f.put('hull', ball((x + wide * 0.85 * cos(a), y + 0.035, z + wide * 0.66 * sin(a)), 0.024, 0.024, 0.024, 7, 4), (0.95, 0.48, 0.12))


def work_boats_steam():
    """Steam drifter: wooden hull, tall funnel, a small sail to keep her steady, the catch in baskets"""
    f = _fishing_rig()
    f.broadside = True
    ships.hull(f, [(-0.98, 0.10, 0.10, 0.40), (-0.70, 0.23, -0.05, 0.31), (-0.25, 0.28, -0.11, 0.26), (0.30, 0.27, -0.11, 0.28), (0.72, 0.16, -0.05, 0.37), (0.98, 0.025, 0.10, 0.48)], (0.20, 0.24, 0.28), below=(0.44, 0.16, 0.12), deck_drop=0.09)
    f.put('hull', box((0, 0.34, -0.38), 0.26, 0.26, 0.30), (0.56, 0.38, 0.22))
    f.put('hull', box((0, 0.485, -0.38), 0.31, 0.024, 0.35), LINEN)
    ships.windows(f, -0.228, 0.41, 0.20)
    f.put('hull', tube((0, 0.22, -0.12), (0, 0.78, -0.14), 0.056, 0.052, 12), INK)
    f.put('hull', tube((0, 0.60, -0.133), (0, 0.68, -0.137), 0.058, 0.057, 12, caps=False), kit.WHITE, NATION1)
    for i, (y, z, r) in enumerate(((0.85, -0.18, 0.055), (0.93, -0.27, 0.072), (1.01, -0.39, 0.088))): f.put('sail', ball((0.02 * i, y, z), r, r * 0.85, r, 8, 5), (0.46, 0.45, 0.46))
    ships.mast(f, 0.36, 0.16, 0.98, 0.022)
    f.put('hull', tube((0, 0.40, 0.36), (0, 0.72, 0.80), 0.014, 0.010, 6), kit.WOOD)
    f.put('hull', tube((0, 0.72, 0.80), (0, 0.42, 0.80), 0.004, 0.004, 3), kit.WOOD)
    ships.mast(f, -0.72, 0.24, 0.92, 0.018)
    ships.spanker(f, -0.72, 0.42, 0.84, 0.26, (0.62, 0.26, 0.18))
    _net(f, 0.0, 0.24, 0.60, 0.12)
    for x, z in ((-0.13, 0.14), (0.13, 0.10)):
        f.put('hull', tube((x, 0.17, z), (x, 0.28, z), 0.065, 0.080, 10), armour.WICKER)
        f.put('hull', ball((x, 0.28, z), 0.070, 0.030, 0.070, 8, 4), Metal((0.66, 0.74, 0.80)))
    for at in ((0.02, 0.18, 0.30), (-0.10, 0.19, -0.10)): _seaman(f, at, 0.30, (0.86, 0.68, 0.22))
    props.standard(f, 'hull', (0, 0.38, -0.95), 0.92, 0.18)
    return f, WHOLE


def work_boats_modern():
    """Stern trawler: steel hull in the nation's colour, white wheelhouse forward, a gantry and net drum aft"""
    f = _fishing_rig()
    f.broadside = f.painted = True
    ships.hull(f, [(-0.98, 0.23, 0.02, 0.32), (-0.70, 0.28, -0.08, 0.30), (-0.20, 0.30, -0.12, 0.30), (0.34, 0.28, -0.12, 0.36), (0.74, 0.17, -0.06, 0.48), (1.00, 0.03, 0.12, 0.60)], (0.90, 0.91, 0.91), kit.WHITE, NATION1, below=(0.52, 0.16, 0.13), deck=(0.44, 0.50, 0.47), deck_drop=0.08, band_height=0.11)
    white = (0.94, 0.94, 0.92)
    f.put('hull', box((0, 0.44, 0.30), 0.40, 0.24, 0.40), white)
    f.put('hull', box((0, 0.65, 0.34), 0.34, 0.19, 0.28), white)
    for z, facing in ((0.482, 1), (0.198, -1)): f.put('hull', box((0, 0.675, z), 0.30, 0.070, 0.008), INK)
    for s in (-1, 1): f.put('hull', box((s * 0.172, 0.675, 0.34), 0.008, 0.070, 0.22), INK)
    f.put('hull', box((0, 0.755, 0.34), 0.38, 0.020, 0.33), kit.WHITE, NATION1)
    f.put('hull', tube((0, 0.76, 0.30), (0, 1.10, 0.28), 0.014, 0.010, 6), white)
    f.put('hull', box((0, 0.98, 0.29), 0.20, 0.022, 0.030), (0.30, 0.32, 0.34))
    for s in (-1, 1): f.put('hull', tube((s * 0.15, 0.55, 0.12), (s * 0.15, 0.80, 0.10), 0.030, 0.028, 8), INK)
    yellow = (0.93, 0.70, 0.16)
    for z in (-0.86, -0.36):
        for s in (-1, 1): f.put('hull', tube((s * 0.20, 0.24, z), (s * 0.17, 0.80, z), 0.020, 0.018, 7), yellow)
        f.put('hull', tube((-0.19, 0.80, z), (0.19, 0.80, z), 0.022, 0.022, 7), yellow)
    f.put('hull', tube((0, 0.80, -0.36), (0, 0.90, -0.98), 0.016, 0.014, 6), yellow)
    f.put('hull', tube((-0.13, 0.33, -0.58), (0.13, 0.33, -0.58), 0.095, 0.095, 14), (0.24, 0.46, 0.40))
    for s in (-1, 1): f.put('hull', tube((s * 0.13, 0.33, -0.58), (s * 0.15, 0.33, -0.58), 0.125, 0.125, 14), yellow)
    for s in (-1, 1): f.put('hull', box((s * 0.262, 0.40, -0.90), 0.026, 0.19, 0.15), (0.50, 0.33, 0.20))
    _net(f, 0.0, 0.24, -0.16, 0.14)
    for x in (-0.15, 0.16): f.put('hull', box((x, 0.265, -0.34), 0.13, 0.070, 0.10), (0.30, 0.52, 0.80))
    for at in ((-0.17, 0.22, -0.06), (0.16, 0.22, -0.74)): _seaman(f, at, 0.28, (0.95, 0.50, 0.12))
    props.standard(f, 'hull', (0, 0.80, -0.86), 1.06, 0.18)
    return f, WHOLE


UNITS = {'Great Admiral-Medieval': admiral_medieval, 'Inquisitor-Industrial': inquisitor_industrial, 'Great Prophet-Modern': prophet_modern, 'Great Admiral-Powder': admiral_powder, 'Great Admiral-Industrial': admiral_industrial,
         'Great Admiral-Modern': admiral_modern, 'Work Boats-Industrial': work_boats_steam, 'Work Boats-Modern': work_boats_modern}
for _face in FACES:
    for _name, _make in (('Great Artist-Industrial', artist_industrial), ('Great Artist-Modern', artist_modern), ('Great Scientist-Industrial', scientist_industrial), ('Great Scientist-Modern', scientist_modern),
                         ('Great Merchant-Industrial', merchant_industrial), ('Great Merchant-Modern', merchant_modern), ('Great Engineer-Industrial', engineer_industrial), ('Great Engineer-Modern', engineer_modern),
                         ('Missionary-Industrial', missionary_industrial), ('Missionary-Modern', missionary_modern)):
        UNITS[_name + _face] = lambda make=_make, face=_face: make(face)
for _role, _makes in (('Artist', (artist_medieval, artist_renaissance)), ('Scientist', (scientist_medieval, scientist_renaissance)), ('Merchant', (merchant_medieval, merchant_renaissance)), ('Engineer', (engineer_medieval, engineer_renaissance))):
    for _era, _make in zip(('Medieval', 'Renaissance'), _makes): UNITS[f'Great {_role}-{_era}'] = _make

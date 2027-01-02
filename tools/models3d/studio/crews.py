"""
Who serves guns and tanks: gunners and commanders by nation and time, dressed from the wardrobe (wardrobe.py, uniforms.py). Sheets: docs/ios-port/units/refs.
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import materials as M
from uniforms import EUROPE, cloth, dye, gunner


def goggles(p, strap, glass, up=0.085, team=1.0):
    """Pushed up onto the helmet"""
    c = p.crown() + Vector((0, 0, up))
    points, normals = craft.around(craft.tree_of(p.parts['hat'][0]), c, Vector((0, 0.25, 1)), count=40, off=0.004, reach=0.3)
    things = [craft.strap(points, normals, 0.022, 0.005, 'goggle strap', strap, closed=True)]
    front = min(points, key=lambda q: q.y)
    for s in (-1, 1):
        lens = craft.lathe([(0.0, 0.016), (0.022, 0.016), (0.027, 0.010), (0.030, 0.0), (0.030, -0.006)], 'lens', glass, 20)
        craft.move(lens, turn=(90, 0, 14 * s))
        craft.move(lens, at=front + Vector((s * 0.034, 0.004, 0.0)))
        things.append(lens)
    p.extra(things, 120, 'leather', 'head', reach=0.012)


def phones(p, look):
    """Headphones over cap or beret"""
    things, c = [], p.crown()
    for s in (-1, 1):
        r = p.skull(s * math.pi / 2, -0.03)
        cup = craft.lathe([(0.0, 0.030), (0.026, 0.028), (0.034, 0.018), (0.036, 0.0), (0.036, -0.006)], 'phone', look, 20)
        craft.move(cup, turn=(0, 90 * s, 0))
        craft.move(cup, at=c + Vector((s * (r + 0.004), 0.004, -0.035)))
        things.append(cup)
    arch = [c + Vector((math.cos(a) * 0.103, 0.004, -0.03 + math.sin(a) * 0.158)) for a in (math.pi * k / 14 for k in range(15))]
    things.append(craft.rope(arch, 0.006, 'band', look, flat=1))
    p.extra(things, 150, 'leather', 'head', reach=0.014)


def commander(nation):
    """From the belt up: he looks out of the cupola of his tank"""
    leather, brass, glass = M.hide('tank leather', (0.060, 0.032, 0.018), rough=0.5), M.metal('brass', (0.55, 0.40, 0.16)), M.plain('goggle glass', (0.03, 0.04, 0.045), 0.15, bumps=5)
    black = cloth('black wool', (0.022, 0.022, 0.025))
    if nation == 'Russia':
        p = gunner('broad', 71, 0.5, 0, people={'caucasian': 0.85, 'asian': 0.15}, tint=(0.90, 0.74, 0.62), hair=(0.20, 0.12, 0.06), iris=(0.10, 0.13, 0.15))
        suit = cloth('khaki overall', (0.115, 0.105, 0.052))
        pad = cloth('padded black', (0.030, 0.029, 0.030))
    elif nation == 'America':
        p = gunner('soldier', 72, 0.3, 0, skin='young_caucasian_male2', tint=(0.92, 0.76, 0.64), hair=(0.28, 0.17, 0.08), iris=(0.08, 0.13, 0.19))
        suit = cloth('tanker jacket', (0.235, 0.190, 0.105))
        pad = M.hide('M1938 leather', (0.135, 0.070, 0.032), rough=0.55)
    elif nation == 'England':
        p = gunner('veteran', 73, 0.45, 0, tint=(0.93, 0.76, 0.66), hair=(0.17, 0.095, 0.05), iris=(0.10, 0.14, 0.12))
        suit = cloth('denim overall', (0.170, 0.150, 0.092))
        pad = black
    else:
        p = gunner('lean', 74, 0.4, 0, tint=(0.90, 0.74, 0.64), hair=(0.32, 0.22, 0.12), iris=(0.09, 0.13, 0.20))
        suit = black
        pad = black
    p.upper = True
    p.shirt(suit, sleeve=1.90, triangles=760, folds=0.012, bottom=-0.16, slack=0.05)
    p.collar(suit, high=0.036, triangles=70)
    p.belt(leather, wide=0.045, knot=False, buckle=brass, triangles=110)
    if nation == 'Russia':
        low = lambda a: -0.050 * abs(math.sin(a)) ** 3 - 0.022 * max(0, -math.cos(a))
        p.hat([(-0.012, 0.012, 0.15, 0, low), (0.014, 0.022, 0.15, 0, lambda a: 0.6 * low(a)), (0.045, 0.024, 0.25, 0), (0.085, 0.014, 0.55, 0), (0.113, -0.014, 0.85, 0), (0.126, -0.060, 1.0, 0), (0.128, -0.096, 1.0, 0)], pad, triangles=210, thick=0.006)
        ridges, c = [], p.crown()
        for x in (-0.042, 0.0, 0.042):
            ridges.append(craft.rope([c + Vector((x, -math.cos(a) * (0.118 - abs(x) * 0.25), 0.026 + math.sin(a) * (0.118 - abs(x) * 0.35))) for a in (math.pi * (0.06 + 0.88 * k / 10) for k in range(11))], 0.012, 'ridge', pad))
        p.extra(ridges, 110, 'wool', 'head', reach=0.012)
        goggles(p, leather, glass, 0.060)
    elif nation == 'America':
        low = lambda a: -0.062 * abs(math.sin(a)) ** 4
        p.hat([(0.006, 0.010, 0.1, 0, low), (0.030, 0.016, 0.1, 0, lambda a: 0.5 * low(a)), (0.060, 0.018, 0.25, 0), (0.095, 0.006, 0.55, 0), (0.118, -0.020, 0.85, 0), (0.130, -0.062, 1.0, 0), (0.131, -0.097, 1.0, 0)], pad, 'leather', triangles=210, thick=0.006)
        p.parts['hat'] += p.buttons(M.plain('vent', (0.015, 0.010, 0.008), 0.9), 0)
        goggles(p, leather, glass, 0.055)
        phones(p, M.plain('phone black', (0.02, 0.02, 0.02), 0.5))
    elif nation == 'England':
        slouch = lambda a: 0.018 * math.sin(a)
        p.hat([(0.030, 0.010, 0.1, 0), (0.052, 0.012, 0.15, 0), (0.066, 0.036, 0.35, 0, slouch), (0.086, 0.030, 0.6, 0, slouch), (0.100, -0.010, 0.9, 0, slouch), (0.104, -0.060, 1.0, 0, slouch)], black, triangles=170, thick=0.005, tilt=3)
        badge = craft.lathe([(0.0, 0.006), (0.012, 0.005), (0.016, 0.0)], 'badge', M.metal('cap badge', (0.72, 0.70, 0.66)), 16)
        craft.move(badge, turn=(90, 0, 0))
        r = p.skull(0.45, 0.04)
        p.extra([craft.move(badge, at=p.crown() + Vector((0.040, -r * 0.93 - 0.014, 0.048)))], 12, 'silver', 'head', far=False)
        phones(p, M.plain('phone black', (0.02, 0.02, 0.02), 0.5))
    else:
        p.hat([(0.018, 0.010, 0.1, 0), (0.045, 0.014, 0.12, 0), (0.088, 0.012, 0.30, 0, lambda a: 0.010 * math.cos(a)), (0.100, 0.000, 0.55, 0, lambda a: 0.010 * math.cos(a)), (0.090, -0.045, 0.9, 0)], black, triangles=150, thick=0.005)
        peak, c = bmesh.new(), p.crown()
        inner, outer = [], []
        for k in range(13):
            a = math.radians(-62 + 124 * k / 12)
            r = p.skull(a, 0.02) + 0.010
            inner.append(peak.verts.new(c + Vector((math.sin(a) * r, -math.cos(a) * r, 0.022))))
            o = r + 0.058 * math.cos(a * 1.35)
            outer.append(peak.verts.new(c + Vector((math.sin(a) * o, -math.cos(a) * o, 0.004 - 0.012 * math.cos(a)))))
        for k in range(12): peak.faces.new((inner[k], inner[k + 1], outer[k + 1], outer[k]))
        brim = craft.from_bmesh(peak, 'peak', black)
        craft.modify(brim, 'SOLIDIFY', thickness=0.005, offset=0)
        p.extra([craft.settle(brim)], 48, 'wool', 'head', reach=0.010)
        white = M.plain('insignia', (0.60, 0.60, 0.57), 0.6)
        patch = craft.lathe([(0.0, 0.004), (0.014, 0.003), (0.016, 0.0)], 'eagle', white, 14)
        craft.move(patch, turn=(90, 0, 0))
        craft.move(patch, at=c + Vector((0, -p.skull(0, 0.04) - 0.016, 0.060)))
        p.extra([patch], 12, 'wool', 'head', far=False)
        phones(p, M.plain('phone black', (0.02, 0.02, 0.02), 0.5))
        p.facing(black, wide=0.060, triangles=60)
    if nation != 'Russia': p.hair(long=0.022, lift=0.25, curl=0.3, triangles=240, few=10, count=1600, under=p.crown().z + 0.018)
    p.brows()
    return p


# --- Gunners of the time of muzzle loaders, 1790 to 1860

def shako(p, felt, black, brass, plume=None, team=1.0, plume_team=1.0, front=0.0, band=None, high=0.185, flare=0.022, cords=None):
    """A tall cap of felt with a peak, a plate and a plume. [front]: how much higher the front stands, [band]: look of a band around its foot"""
    rise = lambda a: front * max(0.0, math.cos(a)) ** 2
    p.hat([(0.012, 0.011, 0.10, 0), (0.045, 0.010, 0.25, 0), (0.105, 0.010, 0.60, 0), (high, flare, 1.0, 0.004, rise), (high + 0.006, flare - 0.006, 1.0, 0.004, rise), (high + 0.004, -0.060, 1.0, 0.004, lambda a: 0.4 * rise(a))], felt, triangles=150, thick=0.005, team=team)
    c = p.crown()
    peak, inner, outer = bmesh.new(), [], []
    for k in range(13):
        a = math.radians(-66 + 132 * k / 12)
        r = p.skull(a, 0.02) + 0.010
        inner.append(peak.verts.new(c + Vector((math.sin(a) * r, -math.cos(a) * r, 0.022))))
        o = r + 0.055 * max(0.05, math.cos(a * 1.3))
        outer.append(peak.verts.new(c + Vector((math.sin(a) * o, -math.cos(a) * o, 0.006 - 0.016 * math.cos(a)))))
    for k in range(12): peak.faces.new((inner[k], inner[k + 1], outer[k + 1], outer[k]))
    brim = craft.from_bmesh(peak, 'peak', black)
    craft.modify(brim, 'SOLIDIFY', thickness=0.005, offset=0)
    p.extra([craft.settle(brim)], 44, 'leather', 'head', reach=0.010)
    ahead = p.skull(0, 0.05) * 0.5 + 0.049 + 0.012
    plate = craft.lathe([(0.0, 0.007), (0.020, 0.006), (0.034, 0.003), (0.038, 0.0)], 'plate', brass, 24)
    craft.move(plate, turn=(84, 0, 0))
    craft.move(plate, at=c + Vector((0, -ahead - 0.006, 0.092)))
    things = [plate]
    if band: things.append(craft.strap(*craft.around(craft.tree_of(p.parts['hat'][0]), c + Vector((0, 0, high - 0.012 + front * 0.5)), Vector((0, front * 2.0, 1)), count=40, off=0.003, reach=0.3), 0.024, 0.004, 'lace', band, closed=True))
    p.extra(things, 60, 'bronze', 'head', far=False, reach=0.012)
    chin = []
    for s in (-1, 1):
        r = p.skull(s * math.pi / 2, -0.03)
        chin.append(craft.strap([c + Vector((s * (r + 0.008), -0.006, 0.012)), c + Vector((s * (r + 0.008), -0.022, -0.05)), c + Vector((s * (r * 0.78), -0.046, -0.105)), c + Vector((s * 0.012, -0.066, -0.150))], [Vector((s, -0.2, 0))] * 3 + [Vector((0, -0.4, -1))], 0.014, 0.004, 'chin strap', black))
    p.extra(chin, 40, 'leather', 'head', far=False, reach=0.010)
    if plume:
        foot = c + Vector((0, -0.098 - flare * 0.4, high - 0.010 + front))
        b = [foot + Vector((0, -0.004 * i, 0.021 * i)) for i in range(9)]
        tuft = craft.lumps(craft.rope(b, [0.008, 0.013, 0.018, 0.021, 0.023, 0.024, 0.023, 0.019, 0.008], 'plume', plume), 0.007, 0.012, 3)
        p.extra([tuft], 46, 'wool', 'head', team=plume_team, reach=0.012)


def forage_cap(p, cloth_, band, team=1.0, band_team=1.0, tassel=True):
    """The soft cap for work, with its turned-up band and the end that hangs to one side"""
    lean = lambda a: 0.020 * math.sin(a)
    p.hat([(0.016, 0.014, 0.1, 0), (0.030, 0.019, 0.1, 0), (0.064, 0.017, 0.25, 0), (0.068, 0.010, 0.3, 0)], band, triangles=90, thick=0.006, team=band_team, close=False, name='cap band')
    p.hat([(0.055, 0.010, 0.3, 0), (0.095, 0.006, 0.6, 0, lean), (0.126, -0.020, 0.9, 0, lambda a: 2 * lean(a)), (0.136, -0.070, 1.0, 0, lambda a: 2 * lean(a))], cloth_, triangles=110, thick=0.005, team=team)
    if tassel:
        c = p.crown()
        end = [c + Vector((0.03, 0.0, 0.130)), c + Vector((0.085, 0.01, 0.125)), c + Vector((0.118, 0.012, 0.075)), c + Vector((0.120, 0.012, 0.030))]
        p.extra([craft.rope(end, [0.034, 0.028, 0.016, 0.010], 'cap end', cloth_)], 50, 'wool', 'head', team=team, reach=0.012)


def shoulder_rolls(p, look, team=1.0, fringe=True):
    """Epaulettes with their fringes"""
    things = []
    for s, side in ((1, 'L'), (-1, 'R')):
        a = p.at('upperarm01.' + side)
        lie = p.over()
        points, normals = [], []
        for t in (0.0, 0.5, 1.0):
            x = a.x * 0.52 + (a.x * 0.98 - a.x * 0.52) * t
            hit, n, _, _ = lie.ray_cast(Vector((x, a.y, a.z + 0.3)), Vector((0, 0, -1)))
            if hit is None: continue
            points.append(hit + n * 0.006)
            normals.append(n)
        if len(points) < 2: continue
        things.append(craft.strap(points, normals, 0.052, 0.007, 'epaulette', look))
        if fringe:
            c = points[-1]
            around = [c + Vector((s * (0.014 + 0.032 * math.cos(q)), 0.052 * math.sin(q), -0.030 - 0.010 * math.cos(q))) for q in (math.radians(-88 + 176 * k / 8) for k in range(9))]
            things.append(craft.lumps(craft.rope(around, 0.021, 'fringe', look), 0.006, 0.010, 5))
    p.extra(things, 110, 'wool', 'torso', team=team, reach=0.012)


def musket_age(nation, k):
    """
    The crew of a muzzle loader: [k] 0 sponges in his shirt with the sleeves rolled up, 1 loads, the pouch of cartridges at his side, 2 is the corporal who gives fire.
    nation: any (coats in the nation's colour), France (the foot artillery of 1807), England (the Royal Artillery of 1812)
    """
    build, seed, scowl, photo, tint, hair, iris = (
        ('broad', 81, 0.35, 'young_caucasian_male', (0.88, 0.71, 0.60), (0.075, 0.045, 0.026), (0.12, 0.08, 0.04)),
        ('lean', 92, 0.20, 'young_caucasian_male2', (0.92, 0.76, 0.64), (0.22, 0.125, 0.055), (0.10, 0.13, 0.17)),
        ('veteran', 103, 0.60, 'middleage_caucasian_male', (0.86, 0.68, 0.57), (0.050, 0.036, 0.028), (0.10, 0.09, 0.06)))[k]
    p = gunner(build, seed, scowl, k, skin=photo, tint=tint, hair=hair, iris=iris)
    p.seed = seed
    white, linen = cloth('white wool', (0.56, 0.54, 0.48)), cloth('shirt linen', (0.60, 0.56, 0.48))
    belt_white, black = cloth('pipeclayed belt', (0.60, 0.585, 0.53), deep=0.96), M.hide('black leather', (0.022, 0.020, 0.019), rough=0.42)
    brown, brass = M.hide('brown leather', (0.10, 0.052, 0.028), rough=0.55), M.metal('brass', (0.62, 0.44, 0.17))
    gaiter = cloth('gaiter', (0.018, 0.018, 0.020))
    felt = cloth('black felt', (0.016, 0.015, 0.016))
    if nation == 'France': coat, trim, legs, plume = (cloth('blue coat', (0.018, 0.028, 0.085)), 1.0), (cloth('scarlet', (0.40, 0.022, 0.018)), 1.0), (cloth('blue breeches', (0.020, 0.030, 0.088)), 1.0), (cloth('red plume', (0.50, 0.022, 0.016)), 1.0)
    elif nation == 'England': coat, trim, legs, plume = (cloth('blue jacket', (0.016, 0.022, 0.060)), 1.0), (cloth('scarlet', (0.38, 0.020, 0.018)), 1.0), (cloth('grey trousers', (0.170, 0.175, 0.185)), 1.0), (cloth('white plume', (0.62, 0.61, 0.57)), 1.0)
    else: coat, trim, legs, plume = (dye('dyed coat'), 0.5), (dye('dyed trim'), 0.0), (white, 1.0), (dye('dyed plume'), 0.0)
    if nation == 'England': p.trousers(legs[0], bottom=0.02, wide=0.026, team=legs[1], triangles=420)
    else: p.trousers(legs[0], wide=0.012, team=legs[1], triangles=330, knee=0.095, folds=0.007)
    if k == 0:
        p.shirt(linen, sleeve=1.18, triangles=760, folds=0.014, slack=0.03)
        p.belt(brown, wide=0.040, knot=False, buckle=brass, triangles=100)
        for side in 'RL':
            p.strap(belt_white, side, wide=0.034, triangles=90)
            _even(p)
        forage_cap(p, coat[0], trim[0] if nation != 'any' else cloth('dark band', (0.045, 0.043, 0.050)), coat[1])
    else:
        p.shirt(coat[0], sleeve=1.90, triangles=760, folds=0.008, slack=0.02, team=coat[1], bottom=-0.04)
        p.tails(coat[0], long=0.34 if k == 2 or nation == 'France' else 0.17, open_=52, flare=0.14, team=coat[1], triangles=170)
        p.facing(trim[0] if nation != 'England' else cloth('yellow lace', (0.50, 0.33, 0.07)), wide=0.055 if nation != 'England' else 0.020, team=trim[1], triangles=60)
        p.collar(trim[0], high=0.040, team=trim[1], triangles=70, off=0.007)
        for s in 'RL': p.cuff(trim[0], s, near=0.004, far=0.075, made_of='wool', team=trim[1], triangles=50, turns=1)
        p.belt(belt_white, wide=0.050, knot=False, buckle=brass, triangles=100)
        p.strap(belt_white, 'R', wide=0.056, triangles=110)
        _even(p)
        if k == 1:
            # The pouch in which one cartridge after the other is carried up
            hip = p.waist + Vector((0.205, 0.030, -0.120))
            bag = craft.lumps(_bag(brown, (0.105, 0.20, 0.19)), 0.006, 0.06, 4)
            craft.move(bag, at=hip)
            p.extra([bag], 60, 'leather', 'hips', reach=0.014)
        if k == 2 or nation == 'France': shoulder_rolls(p, trim[0], trim[1])
        elif nation == 'any': shoulder_rolls(p, trim[0], trim[1], fringe=False)
        shako(p, felt, black, brass, plume[0] if k == 2 or nation != 'any' else None, plume_team=plume[1], front=0.055 if nation == 'England' else 0.0, band=trim[0] if nation == 'France' else None)
    if nation == 'England': p.boots(black, high=0.085, triangles=170)
    else: p.boots(gaiter, high=0.385, triangles=230, made_of='wool')
    p.hair(long=(0.024, 0.026, 0.020)[k], lift=0.18, curl=0.35, triangles=240, few=12, count=1600, under=p.crown().z + 0.018)
    p.brows()
    if k == 2: moustache(p, hair)
    return p


def _bag(look, size, plain=False):
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    for v in b.verts: v.co = Vector((v.co.x * size[0] * (1 if v.co.z < 0 else 0.8), v.co.y * size[1], v.co.z * size[2]))
    bag = craft.from_bmesh(b, 'pouch', look)
    craft.modify(bag, 'BEVEL', width=0.012 if plain else 0.022, segments=1 if plain else 4)
    if not plain: craft.modify(bag, 'SUBSURF', subdivision_type='SIMPLE', levels=3)
    return craft.settle(bag)


def _even(p):
    """A belt of stiff leather lies over the folds, not in them"""
    thing = p.parts['belt'][-1]
    craft.modify(thing, 'SMOOTH', factor=0.5, iterations=14)
    craft.settle(thing)


def moustache(p, color=None, wide=0.036, thick=0.0062, droop=0.010): p.moustache(wide, droop, count=int(1500 * thick / 0.006))


# --- Gunners of the field guns, 1914 to 1918

def helmet(p, kind, look, strap, team=1.0):
    """Adrian's of France with its crest, the steel helmet of Germany that comes down over ears and neck, Brodie's wide basin of the British"""
    c = p.crown()
    if kind == 'adrian':
        brim = lambda a: 0.006 - 0.018 * abs(math.cos(a))
        p.hat([(0.006, 0.046, 0.30, 0, brim), (0.012, 0.016, 0.20, 0), (0.060, 0.018, 0.35, 0), (0.105, 0.002, 0.65, 0), (0.132, -0.032, 0.9, 0), (0.142, -0.085, 1.0, 0)], look, 'armour', triangles=190, thick=0.003, team=team)
        ridge = [c + Vector((0, -math.cos(a) * 0.108, 0.030 + math.sin(a) * 0.125)) for a in (math.pi * (0.12 + 0.72 * k / 10) for k in range(11))]
        p.extra([craft.rope(ridge, 0.0105, 'crest', look, flat=0.9)], 50, 'armour', 'head', reach=0.012)
        badge = craft.lathe([(0.0, 0.006), (0.014, 0.005), (0.018, 0.0)], 'badge', look, 16)
        craft.move(badge, turn=(70, 0, 0))
        p.extra([craft.move(badge, at=c + Vector((0, -p.skull(0, 0.055) - 0.020, 0.070)))], 12, 'armour', 'head', far=False)
    elif kind == 'stahl':
        low = lambda a: -0.012 * max(0, math.cos(a)) - 0.058 * max(0, math.sin(abs(a) - 0.75)) ** 0.8 if abs(a) > 0.75 else -0.012 * max(0, math.cos(a))
        out = lambda a: 0.044 if abs(a) < 0.9 else 0.036
        p.hat([(0.010, out, 0.15, 0, low), (0.022, 0.022, 0.15, 0, lambda a: 0.75 * low(a)), (0.060, 0.022, 0.30, 0), (0.105, 0.008, 0.60, 0), (0.132, -0.026, 0.9, 0), (0.142, -0.080, 1.0, 0)], look, 'armour', triangles=210, thick=0.003, team=team)
        for s in (-1, 1):
            lug = craft.lathe([(0.0, 0.014), (0.007, 0.012), (0.009, 0.0)], 'lug', look, 12)
            craft.move(lug, turn=(0, 78 * s, 0))
            p.extra([craft.move(lug, at=c + Vector((s * (p.skull(s * math.pi / 2, 0.05) + 0.016), -0.01, 0.088)))], 10, 'armour', 'head', far=False)
    elif kind == 'm1':  # a deep pot with a narrow rim that dips a little before and behind, canvas chin strap
        low = lambda a: -0.006 * abs(math.cos(a)) + 0.004 * abs(math.sin(a))
        p.hat([(0.004, lambda a: 0.032 + 0.009 * max(0, math.cos(a)), 0.18, 0, low), (0.013, 0.027, 0.18, 0, low), (0.045, 0.027, 0.22, 0), (0.090, 0.020, 0.42, 0), (0.122, -0.004, 0.75, 0), (0.140, -0.040, 0.95, 0), (0.146, -0.085, 1.0, 0)], look, 'armour', triangles=200, thick=0.003, team=team)
    else:
        p.hat([(0.020, 0.070, 0.45, 0, lambda a: 0.006 * abs(math.sin(a))), (0.032, 0.034, 0.35, 0), (0.048, 0.016, 0.35, 0), (0.088, 0.010, 0.55, 0), (0.118, -0.016, 0.9, 0), (0.130, -0.075, 1.0, 0)], look, 'armour', triangles=190, thick=0.003, team=team)
    chin = [c + Vector((math.sin(a) * (p.skull(a, -0.03) + 0.006), -math.cos(a) * 0.045 - 0.016, 0.0 - 0.145 * max(0.0, math.cos(a)) ** 0.6)) for a in (math.radians(-90 + 180 * k / 12) for k in range(13))]
    p.extra([craft.strap(chin, [Vector((q.x - c.x, q.y - c.y - 0.02, -0.04)) for q in chin], 0.013, 0.003, 'chin strap', strap)], 36, 'leather', 'head', far=False, reach=0.010)


def peaked_cap(p, look, band, black, team=1.0, band_team=1.0, badge=None, high=0.095, peak=True):
    """The cap of armies since 1870: a band, a flat crown that stands over it, a peak of leather. Without the peak the field cap of the German soldier."""
    p.hat([(0.014, 0.011, 0.1, 0), (0.050, 0.013, 0.18, 0), (0.052, 0.010, 0.2, 0)], band, triangles=80, thick=0.005, team=band_team, close=False, name='cap band')
    wave = lambda a: 0.007 * math.cos(a) + 0.005 * math.sin(3 * a + p.seed)
    p.hat([(0.047, 0.010, 0.2, 0), (high - 0.012, 0.032 if peak else 0.014, 0.55, 0, wave), (high, 0.026 if peak else 0.008, 0.7, 0, wave), (high + 0.004, -0.045, 0.9, 0, wave)], look, triangles=120, thick=0.005, team=team)
    c = p.crown()
    if peak:
        rim, inner, outer = bmesh.new(), [], []
        for k in range(13):
            a = math.radians(-62 + 124 * k / 12)
            r = p.skull(a, 0.02) + 0.010
            inner.append(rim.verts.new(c + Vector((math.sin(a) * r, -math.cos(a) * r, 0.018))))
            o = r + 0.050 * max(0.05, math.cos(a * 1.35))
            outer.append(rim.verts.new(c + Vector((math.sin(a) * o, -math.cos(a) * o, 0.002 - 0.018 * math.cos(a)))))
        for k in range(12): rim.faces.new((inner[k], inner[k + 1], outer[k + 1], outer[k]))
        brim = craft.from_bmesh(rim, 'peak', black)
        craft.modify(brim, 'SOLIDIFY', thickness=0.004, offset=0)
        p.extra([craft.settle(brim)], 44, 'leather', 'head', reach=0.010)
    if badge:
        thing = craft.lathe([(0.0, 0.006), (0.010, 0.005), (0.014, 0.0)], 'badge', badge, 14)
        craft.move(thing, turn=(84, 0, 0))
        p.extra([craft.move(thing, at=c + Vector((0, -p.skull(0, 0.03) - 0.017, 0.034)))], 10, 'bronze', 'head', far=False)


def pouches(p, look, sides=(-1, 1), size=(0.062, 0.040, 0.075), x=0.095):
    things, low = [], []
    for s in sides:
        hit, n, _, _ = p.over().ray_cast(Vector((s * x, -1, p.waist.z - 0.010)), Vector((0, 1, 0)))
        if hit is None: continue
        for into, plain in ((things, False), (low, True)): into.append(craft.move(_bag(look, size, plain), at=hit + Vector((0, -size[1] * 0.45, -0.012))))
    for o in low: o.hide_render = True
    if things: p.extra(things, 88, 'leather', 'hips', reach=0.016, shape=low)


def field_gunner(nation, k):
    """0 lays the gun, 1 works the breech, 2 carries the shells"""
    build, seed, scowl, photo, tint, hair, iris = (
        ('veteran', 121, 0.45, 'middleage_caucasian_male', (0.87, 0.70, 0.59), (0.10, 0.065, 0.040), (0.10, 0.11, 0.10)),
        ('soldier', 132, 0.30, 'young_caucasian_male', (0.90, 0.73, 0.62), (0.060, 0.038, 0.026), (0.12, 0.08, 0.05)),
        ('broad', 143, 0.25, 'young_caucasian_male2', (0.92, 0.75, 0.64), (0.20, 0.12, 0.06), (0.09, 0.13, 0.18)))[k]
    p = gunner(build, seed, scowl, k, skin=photo, tint=tint, hair=hair, iris=iris)
    p.seed = seed
    brown, black, brass = M.hide('brown leather', (0.110, 0.055, 0.028), rough=0.55), M.hide('black leather', (0.022, 0.020, 0.019), rough=0.42), M.metal('brass', (0.55, 0.40, 0.17))
    suits = {'France': (0.150, 0.200, 0.262), 'Germany': (0.140, 0.150, 0.112), 'England': (0.185, 0.145, 0.072), 'Russia': (0.240, 0.215, 0.120), 'America': (0.180, 0.140, 0.070), 'any': (0.205, 0.165, 0.090)}
    color = suits[nation]
    worn = tuple(c * (1.0, 0.90, 1.08)[k] for c in color)
    suit, legs = cloth(f'field coat {k}', worn), cloth(f'field trousers {k}', tuple(c * 0.93 for c in worn))
    wool = cloth('puttee', tuple(c * 0.85 for c in color), deep=0.8)
    linen = cloth('grey shirt', (0.36, 0.33, 0.27))
    sleeves = k == 2 and nation in ('England', 'America', 'any')  # he works in his shirt
    high = nation in ('Germany', 'Russia')  # marching boots
    if high: p.trousers(legs, bottom=0.245, wide=0.018, triangles=330, folds=0.010)
    else: p.trousers(legs, wide=0.024, triangles=330, knee=0.075, folds=0.010)
    if sleeves:
        p.shirt(linen, sleeve=1.25, triangles=760, folds=0.013, slack=0.03)
        for side in 'RL':
            p.strap(brown, side, wide=0.028, triangles=80)
            _even(p)
        p.belt(brown, wide=0.045, knot=False, buckle=brass, triangles=100)
    else:
        long = nation == 'France' and k != 2
        p.shirt(suit, sleeve=1.90, triangles=760, folds=0.010, slack=0.03, bottom=-0.05)
        p.tails(suit, long=0.50 if long else 0.20, open_=24 if long else 8, flare=0.26 if long else 0.14, triangles=230 if long else 170, back=0.02)
        p.collar(dye('collar patch') if nation == 'any' else suit, high=0.034, triangles=60, off=0.008, team=0.5 if nation == 'any' else 1.0)
        p.parts['shirt'] += p.buttons(brass, 6, top=-0.06)
        p.belt(black if nation in ('Germany', 'Russia') else brown, wide=0.048, knot=False, buckle=brass, triangles=100)
        if k: pouches(p, black if nation == 'Germany' else brown)
        if nation == 'France':
            for side in 'RL':
                p.strap(brown, side, wide=0.026, triangles=80)
                _even(p)
    if high: p.boots(black, high=0.305, triangles=230, off=0.022)
    else:
        p.legwraps(wool, top=0.02, turns=8, triangles=180, seed=seed)
        p.boots(brown, high=0.085, triangles=170)
    steel = {'France': (0.108, 0.142, 0.180), 'Germany': (0.095, 0.105, 0.080), 'England': (0.095, 0.100, 0.050), 'America': (0.090, 0.090, 0.046)}.get(nation)
    if k == 0 and nation in ('Germany', 'Russia', 'any') or nation in ('Russia', 'any'):
        band = (dye('cap band'), 0.5) if nation == 'any' else (cloth('red band', (0.30, 0.03, 0.025)), 1.0) if nation == 'Germany' else (suit, 1.0)
        peaked_cap(p, suit, band[0], black, band_team=band[1], badge=brass, peak=nation != 'Germany')
    else: helmet(p, {'France': 'adrian', 'Germany': 'stahl'}.get(nation, 'brodie'), cloth('helmet paint', steel, deep=0.97), brown)
    p.hair(long=0.016, lift=0.15, curl=0.25, triangles=200, few=10, count=1500, under=p.crown().z + 0.012)
    p.brows()
    if k == 0 or nation == 'France' and k == 1: moustache(p, hair)
    return p


# --- Crews of 1940 to 1955

def rifleman_1944(nation, k):
    """Field jacket or battledress, long trousers over laced boots with gaiters, webbing, steel helmet. 0 aims, 1 loads, 2 brings. For everybody: of any people, a neckerchief in the nation's colour"""
    white = nation in ('America', 'England', 'France', 'Germany', 'Russia')
    build, seed, scowl, photo, people, tint, hair, iris = (
        ('veteran', 221, 0.45, 'middleage_caucasian_male', EUROPE, (0.88, 0.71, 0.60), (0.11, 0.07, 0.042), (0.10, 0.12, 0.13)),
        ('soldier', 232, 0.35, *(('young_caucasian_male', EUROPE, (0.91, 0.74, 0.63)) if white else ('young_asian_male', {'asian': 1.0}, (0.88, 0.72, 0.57))), (0.045, 0.032, 0.025), (0.09, 0.055, 0.03)),
        ('broad', 243, 0.25, *(('young_caucasian_male2', EUROPE, (0.93, 0.76, 0.65)) if nation != 'any' else ('young_african_male', {'african': 1.0}, (0.80, 0.70, 0.62))), (0.16, 0.10, 0.055) if white else (0.020, 0.016, 0.014), (0.11, 0.12, 0.10) if white else (0.06, 0.035, 0.02)))[k]
    p = gunner(build, seed, scowl, k, people=people, skin=photo, tint=tint, hair=hair, iris=iris)
    p.seed = seed
    shade = (1.0, 0.90, 1.08)[k]
    coat = {'America': (0.185, 0.170, 0.098), 'England': (0.140, 0.100, 0.055)}.get(nation, (0.130, 0.122, 0.066))
    below = {'America': (0.105, 0.082, 0.048), 'England': (0.136, 0.097, 0.053)}.get(nation, (0.112, 0.105, 0.060))
    suit, legs = cloth(f'field jacket {k}', tuple(c * shade for c in coat)), cloth(f'field trousers {k}', tuple(c * shade for c in below))
    web = cloth('webbing', (0.235, 0.205, 0.125) if nation != 'England' else (0.225, 0.205, 0.120), deep=0.8)
    brown, brass = M.hide('brown leather', (0.085, 0.044, 0.024), rough=0.55), M.metal('dull brass', (0.40, 0.29, 0.13))
    rolled = k == 2
    p.trousers(legs, bottom=0.085, wide=0.026, triangles=360, folds=0.014, blouse=0.018)
    p.shirt(suit, sleeve=1.25 if rolled else 1.90, triangles=760, folds=0.013, slack=0.04, bottom=-0.02)
    if nation != 'England': p.tails(suit, long=0.13, open_=6, flare=0.10, triangles=150, back=0.01)  # battledress ends at the waist
    p.collar(suit, high=0.032, triangles=60, off=0.010)
    if not rolled: p.parts['shirt'] += p.buttons(brass, 5, top=-0.06)
    p.belt(web, wide=0.055, knot=False, buckle=brass, triangles=100)
    if k: pouches(p, web, size=(0.075, 0.042, 0.095) if nation == 'England' else (0.062, 0.036, 0.070))
    if k == 1:  # the sling of a haversack
        p.strap(web, 'R', wide=0.030, triangles=80)
        _even(p)
    if nation == 'any': p.scarf(dye('neckerchief'), team=0.5, triangles=150, end=0.05, thick=0.014)
    p.legwraps(web, top=0.16, turns=3, triangles=120, seed=seed)
    p.boots(brown, high=0.085, triangles=170)
    steel = {'America': (0.052, 0.050, 0.028), 'England': (0.060, 0.056, 0.030)}.get(nation, (0.056, 0.056, 0.032))
    helmet(p, 'brodie' if nation == 'England' else 'm1', cloth('helmet paint', steel, deep=0.97), web)
    p.hair(long=0.013, lift=0.12, curl=0.25 if k < 2 or white else 0.9, triangles=200, few=10, count=1500, under=p.crown().z + 0.010)
    p.brows()
    if k == 0 and nation == 'England': p.moustache(0.030, 0.004, count=900, long=0.009)
    return p


# --- Engineers of the 13th century

def engineer(k):
    """Two labourers in wool, one with his sleeves up; the master in the lord's colour, with hood and long tunic"""
    build, seed, scowl, photo, tint, hair, iris = (
        ('broad', 161, 0.30, 'middleage_caucasian_male', (0.86, 0.68, 0.56), (0.115, 0.070, 0.038), (0.11, 0.08, 0.04)),
        ('soldier', 172, 0.40, 'young_caucasian_male', (0.90, 0.73, 0.61), (0.050, 0.034, 0.024), (0.12, 0.08, 0.04)),
        ('lean', 183, 0.55, 'middleage_caucasian_male', (0.84, 0.67, 0.56), (0.200, 0.175, 0.150), (0.10, 0.12, 0.11)))[k]
    p = gunner(build, seed, scowl, k, skin=photo, tint=tint, hair=hair, iris=iris)
    p.seed = seed
    leather, bronze = M.hide(f'leather {k}', (0.110, 0.056, 0.029), rough=0.6), M.metal('bronze', (0.50, 0.34, 0.16))
    linen = cloth('linen', (0.58, 0.55, 0.47))
    russet, ochre, green, grey = cloth('russet wool', (0.245, 0.085, 0.045)), cloth('ochre wool', (0.330, 0.215, 0.085)), cloth('green hose', (0.070, 0.095, 0.045)), cloth('grey hose', (0.160, 0.150, 0.135))
    tunic, team = ((russet, 1.0), (ochre, 1.0), (dye('livery'), 0.5))[k]
    hose = (green, grey, russet)[k]
    p.trousers(hose, bottom=0.00, wide=0.006, triangles=330, folds=0.005, name='hose')
    p.shirt(tunic, sleeve=(1.20, 1.15, 1.88)[k], team=team, triangles=800, folds=0.013)
    p.skirt(tunic, long=(0.34, 0.30, 0.52)[k], flare=0.32, folds=(9, 8, 11)[k], team=team, triangles=420)
    p.belt(leather, wide=0.038, knot=k != 2, buckle=bronze if k == 2 else None, triangles=180)
    if k == 2:
        p.mantle(cloth('blue hood', (0.045, 0.060, 0.110)), reach=0.17, team=1.0, triangles=420, thick=0.006)
        p.hat([(0.000, 0.026, 0.1, 0, lambda a: -0.045 * max(0, -math.cos(a))), (0.030, 0.022, 0.15, 0), (0.072, 0.016, 0.30, 0), (0.108, -0.006, 0.55, -0.01), (0.130, -0.040, 0.85, -0.03), (0.139, -0.080, 1.0, -0.05)], cloth('blue hood', (0.045, 0.060, 0.110)), triangles=200, thick=0.006)
        pouches(p, leather, sides=(1,), size=(0.085, 0.045, 0.10), x=0.12)
    else:
        # A coif of linen, tied under the chin
        p.hat([(-0.030, 0.008, 0.05, 0, lambda a: -0.045 * max(0, -math.cos(a)) + 0.045 * max(0, math.cos(a)) ** 2), (0.020, 0.010, 0.1, 0, lambda a: 0.02 * max(0, math.cos(a)) ** 2), (0.055, 0.008, 0.20, 0), (0.088, -0.003, 0.35, 0), (0.112, -0.026, 0.6, 0), (0.124, -0.062, 0.9, 0), (0.127, -0.096, 1.0, 0)], linen, triangles=190, thick=0.004)
    if k == 2: p.hair(long=0.040, lift=0.2, curl=0.4, triangles=260, few=12, count=1500, under=p.crown().z)  # of the others a coif leaves none to be seen
    if k != 1: p.beard(0.016 if k == 0 else 0.030, triangles=260, count=1300)
    p.brows()
    p.boots(leather, high=0.075, triangles=180)
    return p


# --- Huns of the fifth century

def hun(k):
    """Coats that cross over the chest, wide trousers in the boots, a round cap of felt with fur at its edge. Two with wool dyed in the nation's colour; the third, who gives the beat, in a dun one with the cap of a headman."""
    build, seed, scowl, photo, tint, hair, iris = (
        ('broad', 211, 0.40, 'young_asian_male', (0.90, 0.74, 0.60), (0.020, 0.015, 0.012), (0.07, 0.04, 0.02)),
        ('soldier', 222, 0.30, 'young_asian_male', (0.86, 0.69, 0.55), (0.026, 0.018, 0.014), (0.08, 0.05, 0.02)),
        ('veteran', 233, 0.60, 'middleage_asian_male', (0.84, 0.67, 0.53), (0.045, 0.038, 0.034), (0.07, 0.045, 0.025)))[k]
    p = gunner(build, seed, scowl, k, people={'asian': 0.8, 'caucasian': 0.2}, skin=photo, tint=tint, hair=hair, iris=iris)
    p.seed = seed
    leather, boot, iron_ = M.hide(f'leather {k}', (0.085, 0.045, 0.025), rough=0.6), M.hide(f'boot {k}', (0.130, 0.070, 0.038)), M.metal('iron', (0.35, 0.34, 0.33), 0.45)
    dun, linen, rust, slate = cloth('dun wool', (0.300, 0.215, 0.120)), cloth('hemp linen', (0.500, 0.440, 0.330)), cloth('rust wool', (0.215, 0.080, 0.042)), cloth('grey wool', (0.130, 0.130, 0.135))
    coat, team = ((dye('dyed coat'), 0.5), (linen, 1.0), (dun, 1.0))[k]
    edge, edge_team = ((rust, 1.0), (dye('dyed band'), 0.5), (dye('dyed band'), 0.5))[k]
    p.trousers((slate, rust, slate)[k], bottom=0.20, wide=0.034, blouse=0.022, triangles=420, folds=0.014, name='wide trousers')
    p.shirt(coat, sleeve=(1.86, 1.10, 1.86)[k], team=team, triangles=820, folds=0.012)
    p.skirt(coat, long=(0.40, 0.34, 0.50)[k], flare=0.30, folds=(8, 9, 10)[k], team=team, triangles=420, trim=(0.045, edge), trim_team=edge_team)
    p.belt(leather, wide=0.042, knot=False, buckle=iron_, triangles=180)
    felt, fur = M.woven('felt', ((0.330, 0.270, 0.190), None, (0.120, 0.070, 0.045))[k] or (0.3, 0.3, 0.3), threads=900, deep=0.9), M.strands('fur', (0.120, 0.070, 0.038))
    if k != 1:
        tall = 0.030 if k == 2 else 0.0
        p.hat([(0.006, 0.010, 0.1, 0), (0.040, 0.012, 0.15, 0), (0.075 + tall * 0.4, 0.004, 0.30, 0), (0.104 + tall * 0.8, -0.018, 0.55, 0), (0.122 + tall, -0.050, 0.85, 0), (0.132 + tall * 1.5, -0.094, 1.0, 0)], felt, triangles=200, thick=0.006, name='felt cap')
        p.hat([(-0.012, 0.016, 0.1, 0), (0.004, 0.032, 0.1, 0), (0.026, 0.034, 0.1, 0), (0.044, 0.018, 0.1, 0)], F_fur(), triangles=170, thick=0.006, close=False, name='fur edge')
    p.hair(long=(0.045, 0.085, 0.050)[k], lift=0.18, curl=0.15, triangles=(260, 620, 260)[k], few=(14, 40, 14)[k], count=(1500, 2600, 1500)[k], **({} if k == 1 else dict(under=p.crown().z - 0.02)))
    moustache(p, tuple(c * 0.9 for c in hair), wide=0.040, thick=0.0050, droop=0.022)
    if k == 2: p.beard(0.030, triangles=240, count=900)
    p.brows()
    p.boots(boot, high=0.26, triangles=300)
    if k == 2: pouches(p, leather, sides=(1,), size=(0.085, 0.045, 0.10), x=0.12)
    return p


def F_fur():
    import finish as F
    return F.canvas('sheepskin', (0.155, 0.095, 0.055), rough=0.95, stains=0.8)


# --- Gunners of Joseon, fifteenth century

def sack_coat(k):
    """The US Army between 1874 and 1885: dark blue sack coat, sky-blue trousers with the red stripe of the artillery, forage cap. 0 turns the crank in his grey shirt and braces, 1 has the cases, 2 is the sergeant"""
    build, seed, scowl, photo, tint, hair, iris = (
        ('broad', 411, 0.35, 'young_caucasian_male2', (0.93, 0.74, 0.62), (0.21, 0.12, 0.06), (0.09, 0.13, 0.18)),
        ('lean', 422, 0.25, 'young_caucasian_male', (0.84, 0.66, 0.54), (0.055, 0.036, 0.026), (0.11, 0.07, 0.04)),
        ('veteran', 433, 0.50, 'middleage_caucasian_male', (0.90, 0.72, 0.61), (0.16, 0.11, 0.07), (0.10, 0.13, 0.14)))[k]
    p = gunner(build, seed, scowl, k, skin=photo, tint=tint, hair=hair, iris=iris)
    p.seed = seed
    brown, black, brass = M.hide('brown leather', (0.120, 0.060, 0.030), rough=0.55), M.hide('black leather', (0.022, 0.020, 0.019), rough=0.42), M.metal('brass', (0.55, 0.40, 0.17))
    navy, sky, grey = cloth('dark blue flannel', (0.028, 0.036, 0.072)), cloth(f'sky blue kersey {k}', ((0.150, 0.215, 0.300), (0.135, 0.195, 0.280), (0.155, 0.220, 0.310))[k]), cloth('grey shirt', (0.300, 0.290, 0.265))
    p.trousers(sky, bottom=0.10, wide=0.026, triangles=360, folds=0.011)
    if k == 0:
        p.shirt(grey, sleeve=1.20, triangles=760, folds=0.013, slack=0.035)
        for side in 'RL':
            p.strap(brown, side, wide=0.028, triangles=80)
            _even(p)
        p.belt(brown, wide=0.045, knot=False, buckle=brass, triangles=100)
    else:
        p.shirt(navy, sleeve=1.90, triangles=780, folds=0.011, slack=0.035, bottom=-0.05)
        p.tails(navy, long=0.26, open_=10, flare=0.16, triangles=190, back=0.02)
        p.collar(navy, high=0.030, triangles=60, off=0.010)
        p.parts['shirt'] += p.buttons(brass, 5, top=-0.05)
        p.belt(black, wide=0.046, knot=False, buckle=brass, triangles=100)
        if k == 1: pouches(p, black)
    p.boots(black, high=0.110, triangles=190)
    peaked_cap(p, navy, dye('cap band'), black, band_team=0.5, badge=brass, peak=True)
    p.hair(long=0.020, lift=0.15, curl=0.25, triangles=200, few=10, count=1500, under=p.crown().z + 0.012)
    p.brows()
    if k != 1: moustache(p, hair, wide=0.040, thick=0.0065, droop=0.016 if k else 0.010)
    return p


def landsman():
    """Of the Tank Corps, 1917: brown overalls over the service dress, the leather skull cap with a ridge from front to back, red in the face from fifty degrees of heat"""
    leather, brass = M.hide('cap leather', (0.155, 0.078, 0.036), rough=0.55), M.metal('brass', (0.55, 0.40, 0.16))
    p = gunner('soldier', 391, 0.45, 0, skin='young_caucasian_male', tint=(0.96, 0.70, 0.58), hair=(0.19, 0.11, 0.06), iris=(0.10, 0.14, 0.17), grime=1.4)
    suit, khaki = cloth('brown overall', (0.150, 0.120, 0.072)), cloth('khaki serge', (0.110, 0.092, 0.050))
    p.upper = True
    p.shirt(suit, sleeve=1.90, triangles=760, folds=0.014, bottom=-0.16, slack=0.06)
    p.collar(khaki, high=0.040, triangles=70)
    p.belt(M.hide('belt leather', (0.120, 0.062, 0.030), rough=0.5), wide=0.045, knot=False, buckle=brass, triangles=110)
    low = lambda a: -0.046 * abs(math.sin(a)) ** 3 - 0.018 * max(0, -math.cos(a))
    p.hat([(-0.006, 0.012, 0.12, 0, low), (0.020, 0.020, 0.12, 0, lambda a: 0.6 * low(a)), (0.050, 0.021, 0.25, 0), (0.088, 0.012, 0.55, 0), (0.112, -0.014, 0.85, 0), (0.124, -0.060, 1.0, 0), (0.126, -0.096, 1.0, 0)], leather, triangles=300, thick=0.006, name='leather cap')
    c = p.crown()
    ridge = craft.rope([c + Vector((0, -math.cos(a) * 0.118, 0.026 + math.sin(a) * 0.118)) for a in (math.pi * (0.06 + 0.88 * k / 10) for k in range(11))], 0.011, 'ridge', leather)
    p.extra([ridge], 60, 'leather', 'head', reach=0.012)
    p.brows()
    moustache(p, (0.17, 0.10, 0.05), wide=0.034, thick=0.005, droop=0.006)
    return p


def hides_all(piece):
    """A coat without sleeves: of the shirt below it nothing stays but what one sees, or its sides look through under the arms (unit.covered)"""
    def made():
        out = piece()
        out.margin = 0.0
        return out
    return made


def joseon(k):
    """White hemp jackets and wide trousers tied under the knee, over them a sleeveless coat in the colour of the division, which is the nation's here; a black felt hat with a flat brim. The leader in a pleated coat of dark blue."""
    build, seed, scowl, photo, tint, hair, iris = (
        ('soldier', 311, 0.25, 'young_asian_male', (0.92, 0.77, 0.64), (0.018, 0.014, 0.012), (0.07, 0.04, 0.02)),
        ('lean', 322, 0.30, 'young_asian_male', (0.89, 0.73, 0.60), (0.020, 0.015, 0.013), (0.06, 0.035, 0.02)),
        ('veteran', 333, 0.50, 'middleage_asian_male', (0.88, 0.72, 0.58), (0.040, 0.036, 0.034), (0.07, 0.045, 0.025)))[k]
    p = gunner(build, seed, scowl, k, people={'asian': 1.0}, skin=photo, tint=tint, hair=hair, iris=iris)
    p.seed = seed
    hemp, white, dark = cloth('hemp cloth', (0.560, 0.520, 0.430)), cloth('white cotton', (0.620, 0.600, 0.540)), cloth('dark leggings', (0.050, 0.050, 0.060))
    navy, belt_, straw = cloth('navy cotton', (0.030, 0.045, 0.105)), cloth('cloth belt', (0.040, 0.040, 0.048) if k != 2 else (0.300, 0.050, 0.035)), M.woven('straw', (0.360, 0.260, 0.120), threads=300, deep=0.7)
    felt, lace = M.woven('black felt', (0.022, 0.021, 0.021), threads=900, deep=0.9), M.plain('cord', (0.30, 0.04, 0.03), 0.8)
    p.trousers((hemp, white, hemp)[k], bottom=0.20, wide=0.040, blouse=0.026, triangles=430, folds=0.015, name='wide trousers')
    coat, team = ((dye('dyed cotton'), 0.5), (dye('dyed cotton'), 0.5), (navy, 1.0))[k]
    if k == 2: p.shirt(coat, sleeve=1.90, team=team, triangles=820, folds=0.014)
    else: p.shirt((white, hemp)[k], sleeve=(1.84, 1.12)[k], team=1.0, triangles=760, folds=0.012)
    p.skirt(coat, long=(0.36, 0.34, 0.58)[k], flare=0.30, folds=(6, 6, 16)[k], team=team, triangles=440)
    if k != 2:
        p.shirt(coat, sleeve=0.10, team=team, triangles=420, gap=0.024, folds=0.006, name='sleeveless coat')
        p.low[-1] = hides_all(p.low[-1])
    p.belt(belt_, wide=0.040, knot=True, triangles=200)
    wide = 0.088 if k == 2 else 0.064
    p.hat([(0.004, wide, 1.0, 0), (0.010, wide, 1.0, 0), (0.014, wide * 0.5, 0.9, 0), (0.016, 0.010, 0.5, 0), (0.040, 0.008, 0.45, 0), (0.078, 0.002, 0.60, 0), (0.108, -0.016, 0.85, 0), (0.122, -0.050, 1.0, 0), (0.126, -0.094, 1.0, 0)], felt, triangles=320, thick=0.005, name='felt hat')
    p.hair(long=0.020, lift=0.10, curl=0.05, triangles=240, few=10, count=1400, under=p.crown().z - 0.005)
    if k: moustache(p, tuple(c * 0.9 for c in hair), wide=0.036, thick=0.0045, droop=0.014)
    if k == 2: p.beard(0.034, triangles=220, count=700)
    p.brows()
    p.boots(straw, high=0.060, triangles=170)
    return p


# --- Assyrians of the 9th century BC

def scales(p, look, bottom, top, rows=13, each=46, size=1.0):
    """A corselet of small plates in rows that overlap, sewn onto leather, laid on whatever the trunk wears. Tall only: for the shirt beneath"""
    lie, center = p.over(head=False, blouse=False), p.waist + Vector((0, 0.01, 0))
    b = bmesh.new()
    for r in range(rows):
        z = bottom + (top - bottom) * r / (rows - 1)
        points, normals = craft.around(lie, Vector((center.x, center.y, z)), (0, 0, 1), count=each, off=0.004 + 0.0012 * (r % 2), reach=0.45)
        for i, (q, n) in enumerate(zip(points, normals)):
            if r % 2: q, n = (q + points[(i + 1) % len(points)]) / 2, (n + normals[(i + 1) % len(normals)]).normalized()
            if n.length < 0.5 or abs(n.z) > 0.85: continue
            side = Vector((0, 0, 1)).cross(n).normalized()
            up = n.cross(side).normalized()
            wide, high = 0.0125 * size, (top - bottom) / (rows - 1) * 0.86
            grid = []
            for v, (k, out) in enumerate(((0.5, 0.000), (0.0, 0.0022), (-0.42, 0.0040), (-0.62, 0.0036))):
                w_ = wide * (1.0 if v < 2 else 0.86 if v == 2 else 0.42)
                grid.append([b.verts.new(q + up * high * k + side * s * w_ + n * (out + (0.0022 if s == 0 else 0))) for s in (-1, 0, 1)])
            for g, h in zip(grid, grid[1:]):
                for s in (0, 1): b.faces.new((g[s], g[s + 1], h[s + 1], h[s]))
    thing = craft.from_bmesh(b, 'scales', look)
    for f in thing.data.polygons: f.use_smooth = True
    craft.modify(thing, 'SOLIDIFY', thickness=0.0014, offset=-1)
    return craft.settle(thing)


def assyrian(k):
    """Two archers in corselets of scales over fringed tunics, pointed helmets, long curled beards; the third pushes, in his tunic with a band round the hair. Dyed wool in the nation's colour"""
    build, seed, scowl, photo, tint, hair, iris = (
        ('broad', 311, 0.55, 'middleage_caucasian_male', (0.80, 0.60, 0.46), (0.024, 0.017, 0.013), (0.07, 0.04, 0.02)),
        ('soldier', 322, 0.40, 'young_caucasian_male', (0.77, 0.58, 0.44), (0.020, 0.014, 0.011), (0.08, 0.045, 0.02)),
        ('veteran', 333, 0.45, 'middleage_caucasian_male', (0.74, 0.55, 0.41), (0.030, 0.022, 0.017), (0.06, 0.035, 0.02)))[k]
    p = gunner(build, seed, scowl, k, people={'caucasian': 0.75, 'african': 0.10, 'asian': 0.15}, skin=photo, tint=tint, hair=hair, iris=iris)
    p.seed = seed
    leather, bronze, iron_ = M.hide(f'leather {k}', (0.125, 0.062, 0.030), rough=0.6), M.metal('bronze', (0.58, 0.40, 0.20)), M.metal('iron', (0.36, 0.35, 0.34), 0.44, patina=(0.155, 0.070, 0.034), corroded=0.5)
    wool, blue = cloth('bleached wool', (0.56, 0.50, 0.38)), cloth('blue wool', (0.055, 0.075, 0.170))
    dyed = dye('dyed wool')
    coat, team = ((dyed, 0.5), (wool, 1.0), (dyed, 0.5))[k]
    fringe, fringe_team = ((blue, 1.0), (dyed, 0.5), (wool, 1.0))[k]
    p.shirt(coat, sleeve=0.52, team=team, triangles=820, folds=0.010)
    p.skirt(coat, long=0.38, flare=0.26, folds=8, team=team, triangles=380, trim=(0.055, fringe), trim_team=fringe_team)
    if k < 2:
        p.parts['shirt'].append(scales(p, iron_ if k else bronze, p.waist.z - 0.02, p.neck.z - 0.085))
        p.belt(leather, wide=0.070, knot=False, buckle=bronze, triangles=150)
        p.strap(leather, 'R', wide=0.040, triangles=90)
        pot = iron_ if k else bronze
        p.hat([(-0.006, 0.012, 0.10, 0), (0.030, 0.014, 0.15, 0), (0.075, 0.006, 0.35, 0), (0.118, -0.014, 0.62, 0), (0.158, -0.042, 0.88, 0), (0.196, -0.066, 1.0, 0), (0.232, -0.084, 1.0, 0), (0.262, -0.0965, 1.0, 0)], pot, 'bronze' if k == 0 else 'forged', triangles=190, thick=0.003)
        p.hat([(-0.010, 0.016, 0.10, 0), (0.016, 0.019, 0.12, 0)], bronze if k else iron_, 'bronze', triangles=70, thick=0.003, close=False, name='helmet band')
    else:
        p.belt(leather, wide=0.055, knot=False, buckle=bronze, triangles=150)
        p.hat([(0.022, 0.012, 0.10, 0), (0.046, 0.012, 0.14, 0)], blue, triangles=70, thick=0.005, close=False, name='head band')
    p.hair(long=(0.090, 0.085, 0.080)[k], lift=0.16, curl=0.85, triangles=420, few=30, count=2200, **(dict(under=p.crown().z) if k < 2 else {}))
    p.beard((0.085, 0.060, 0.050)[k], triangles=300, count=1700)
    p.moustache(0.036, 0.016, count=1400, long=0.014)
    p.brows()
    p.boots(leather, high=0.17, triangles=180, laces=M.plain('boot lace', (0.34, 0.22, 0.10), 0.8), cap=False)
    return p


def aviator(kind):
    """From the belt up, in an open or glazed cockpit: '1917' in black leather, '1940' in a flying suit, 'jet' with a hard helmet and mask"""
    leather, glass = M.hide('strap leather', (0.095, 0.050, 0.026), rough=0.55), M.plain('goggle glass', (0.05, 0.065, 0.07), 0.12, bumps=5)
    if kind == '1917':
        p = gunner('lean', 417, 0.35, 0, tint=(0.95, 0.76, 0.66), hair=(0.30, 0.20, 0.10), iris=(0.10, 0.15, 0.21), grime=1.1)
        coat, cap = M.hide('flying coat', (0.050, 0.034, 0.025), rough=0.50), M.hide('flying cap', (0.090, 0.050, 0.028), rough=0.50)
    else:
        p = gunner('soldier', 418, 0.35, 0, skin='young_caucasian_male2', tint=(0.93, 0.76, 0.66), hair=(0.20, 0.12, 0.06), iris=(0.09, 0.14, 0.17))
        coat, cap = cloth('flying suit', (0.150, 0.130, 0.085)), M.hide('flying helmet', (0.075, 0.042, 0.025), rough=0.5)
    p.upper = True
    p.shirt(coat, sleeve=1.90, triangles=700, folds=0.014, bottom=-0.10, slack=0.05)
    fur = M.hide('fur collar', (0.150, 0.095, 0.055), rough=0.95)
    p.collar(fur, high=0.055, triangles=90)
    low = lambda a: -0.072 * abs(math.sin(a)) ** 3 - 0.040 * max(0, -math.cos(a)) + 0.014 * max(0, math.cos(a))
    p.hat([(-0.012, 0.007, 0.10, 0, low), (0.020, 0.012, 0.10, 0, lambda a: 0.6 * low(a)), (0.050, 0.014, 0.25, 0), (0.088, 0.006, 0.55, 0), (0.108, -0.020, 0.85, 0), (0.119, -0.064, 1.0, 0), (0.120, -0.098, 1.0, 0)], cap, 'leather', triangles=300, thick=0.006, name='flying cap')
    goggles(p, leather, glass, 0.026)
    if kind == '1917': p.scarf(dye('silk', gain=1.3) if 'gain' in dye.__code__.co_varnames else dye('silk'), team=0.3)
    p.brows()
    return p

"""
Ships that live by the wind. Metres of the real ship, the sea at 0, bow towards -y, port is +x.

Caravel: Portuguese caravela latina of about 1490 after the replica Vera Cruz: 23.8 m of hull, 6.6 m wide, lateens on two masts; her main yard is longer than she is.
Frigate: one gun deck, about 1780, after the French Hermione of 12-pounders: 47 m of hull, 11.6 m wide, 26 guns below and 6 above, ship-rigged.
Sources and what was taken from each: docs/ios-port/units/naval/.
"""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import maps
import materials as M
import shipwright as S
from fittings import Build, between, clamp, curve, patch, spot_on, spun
from shipyard import Act, Ship


def adrift(rig, seconds, b, roll=2.2, pitch=0.9, lift=0.06, full=0.5, gust=0.16, **more):
    """Idle under sail: a long swell, the cloth filling and falling"""
    a = Act(rig, 'idle', seconds, True)
    for i in range(9):
        t = 2 * math.pi * i / 8
        k = full + gust * math.sin(t) + gust * 0.5 * math.sin(2 * t + 1)
        a.key(seconds * i / 8, hull=(0, 0, lift * math.sin(t + 0.6), pitch * math.sin(t), 0, roll * math.sin(t + 1.1)), sway=(-0.03 * roll * math.sin(t + 1.1), 0.02 * math.sin(t), 0), steer=(0, 0, 0, 0, 2 * math.sin(t), 0),
              **{s: v for s, v in b.slack(k).items()}, **{n: f(t) for n, f in more.items()})
    return a.done()


def under_way(rig, b, seconds=2.4, roll=1.2, pitch=1.3, **more):
    a = Act(rig, 'walk', seconds, True)
    for i in range(9):
        t = 2 * math.pi * i / 8
        a.key(seconds * i / 8, hull=(0, 0, 0.06 * math.sin(t), pitch * math.sin(t - 0.4), 0, roll * math.sin(t)), **b.slack(0.95 + 0.05 * math.sin(t)), sway=(0, 0.04 * math.sin(t), 0), **{n: f(t) for n, f in more.items()})
    return a.done()


def struck(rig, b, size=1.0):
    a = Act(rig, 'hit', 0.5)
    a.key(0, **b.slack(0.5))
    a.key(0.10, hull=(0.2 * size, 0, -0.05, 0.6, 1.0, 5.0), sway=(0.30, 0.05, 0), **b.slack(0.15))
    a.key(0.28, hull=(0.1 * size, 0, 0.03, -0.3, 0.3, -2.4), sway=(-0.14, 0, 0), **b.slack(0.7))
    a.key(0.5, hull=(0, 0, 0), sway=(0, 0, 0), **b.slack(0.5))
    return a.done()


def lost(rig, b, deep=14.0):
    a = Act(rig, 'die', 1.2)
    a.key(0, **b.slack(0.5))
    a.key(0.4, hull=(0, 0, -deep * 0.08, 6, 0, 14), sway=(0.5, 0.2, 0), **b.slack(0))
    a.key(1.2, hull=(0, 0.5, -deep, 30, 0, 28), sway=(0.9, 0.5, 0), **b.slack(0))
    return a.done()


def asleep(rig, b):
    a = Act(rig, 'slack', 0.1)
    a.key(0, **b.slack(0))
    return a.done()


def strip(lines, name, low, high, y0, y1, n, off):
    """A band along the side between two heights (functions of y)"""
    rows = []
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        s = clamp(lines.s_of(y), 0.002, 0.998)
        rows.append([lines.at(s, lines.v_of(s, h(y)), 1, off) for h in (low, high)])
    return patch(rows, name, towards=(1, 0, 0))


def along(lines, up, y0, y1, n, off):
    """Places on the side at a height, and which way it looks there"""
    p, m = [], []
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        s = clamp(lines.s_of(y), 0.003, 0.997)
        v = lines.v_of(s, up(y))
        p.append(lines.at(s, v, 1, off))
        m.append(lines.normal(s, v))
    return p, m


def wale(b, lines, name, up, deep, thick, y0, y1, low=18, far=None, swatch=None):
    p, n = along(lines, up, y0, y1, low, thick * 0.35)
    q, m = along(lines, up, y0, y1, far or 6, thick * 0.35)
    return b.add(name, S.beam(p, name + ' low', None, thick, deep, n, tall=False), None, swatch=swatch or b.oak, mirror=True, far=[S.beam(q, name + ' far', None, thick * 1.2, deep * 1.2, m, tall=False)] if far else None, sharp=30)


def caravel():
    b = Build(oak=(0.060, 0.042, 0.030), pale=(0.42, 0.27, 0.14))
    lines = S.Lines([
        (11.1, [(0.08, -1.66, 2.0), (0.12, -1.05, 1.55), (0.22, -0.35, 1.1), (0.62, 0.42, 0.72), (1.34, 1.60, 0.28), (1.60, 3.95, 0.0)]),
        (7.6, [(0.10, -1.85), (0.55, -1.45), (1.20, -0.75), (1.92, 0.20), (2.38, 1.50), (2.24, 3.45)]),
        (4.0, [(0.12, -1.90), (1.25, -1.62), (2.20, -0.86), (2.82, 0.14), (3.00, 1.30), (2.72, 2.72)]),
        (0.0, [(0.12, -1.92), (1.55, -1.70), (2.60, -0.92), (3.12, 0.10), (3.22, 1.10), (2.95, 2.18)]),
        (-4.0, [(0.12, -1.88), (1.25, -1.62), (2.22, -0.86), (2.82, 0.14), (3.04, 1.15), (2.88, 2.30)]),
        (-7.6, [(0.10, -1.76), (0.50, -1.36), (1.10, -0.66), (1.76, 0.24), (2.24, 1.40), (2.42, 3.00)]),
        (-10.0, [(0.09, -1.35), (0.18, -0.95), (0.42, -0.32), (0.80, 0.50), (1.26, 1.70), (1.56, 3.55)]),
        (-11.75, [(0.07, -1.35, -2.4), (0.07, -0.95, -1.75), (0.08, -0.35, -1.10), (0.08, 0.60, -0.50), (0.10, 1.95, -0.10), (0.12, 3.95, 0.10)]),
    ])
    wood = S.timber('caravel planks', (0.125, 0.078, 0.048), sea=(0.040, 0.033, 0.029), wet=(0.0, 0.45), change=0.34, weathered=0.12, pegs=0.55, salt=0.4)
    decking = S.timber('caravel deck', (0.56, 0.42, 0.25), change=0.22, weathered=0.55)
    b.add('hull', S.grid(lines, 'hull low', 30, 10, seams=(0.5,)), [S.planks(lines, 'hull', wood, strakes=17, long=6.0, thick=0.05, fine=60)], mirror=True, far=[S.grid(lines, 'hull far', 12, 5)], larger=1.25)
    # The flat stern
    edge = [lines.at(0.0, i / 10) for i in range(3, 11)]
    def transom(n, name, off=0.0):
        pts = [lines.at(0.0, 0.3 + 0.7 * i / n) for i in range(n + 1)]
        pts.append(Vector((pts[-1].x - 0.04, pts[-1].y + 0.08, pts[-1].z + 0.80)))
        return patch([[(p.x * k, p.y + off, p.z) for k in (1, 0.5, 0, -0.5, -1)] for p in pts], name, towards=(0, 1, 0))
    t = transom(14, 'transom', 0.06)
    t.data.materials.append(S.timber('transom planks', (0.13, 0.08, 0.05), 'X', change=0.2, weathered=0.2))
    b.add('transom', transom(4, 'transom low', 0.07), [t], far=[transom(2, 'transom far', 0.07)], reach=0.05)
    # Wales: three heavy belts, and riders up the side that fend off boats and quays
    for name, h, y0, y1, far in (('first wale', lambda y: 0.62 + 0.0062 * y * y * (1.0 if y > 0 else 1.15), 10.6, -11.3, 7), ('second wale', lambda y: 1.22 + 0.0085 * y * y * (1.0 if y > 0 else 1.1), 10.5, -11.4, 7), ('third wale', lambda y: 1.80 + 0.0105 * y * y * (1.0 if y > 0 else 1.05), 10.6, -11.4, None)):
        wale(b, lines, name, h, 0.20, 0.16, y0, y1, far=far)
    for k, y in enumerate((-4.6, -3.0, -1.4, 0.2, 1.8, 3.4)):
        s = lines.s_of(y)
        pts = [lines.at(s, lines.v_of(s, h), 1, 0.13) for h in (0.25, 0.8, 1.4, lines.at(s, 1).z - 0.02)]
        b.add(f'rider {k}', S.beam(pts, 'rider', None, 0.13, 0.13, (1, 0, 0.1), tall=False), None, swatch=b.oak, mirror=True)
    # Her side steps up to the castle in a quarter of a circle
    def step(y):
        k = clamp((y - 2.7) / 1.5, 0, 1)
        return (1.12 - 0.045 * max(0, y - 4.2)) * (1 - math.sqrt(max(0.0, 1 - k * k)))
    def side(y, z, off=0.0):
        s_ = clamp(lines.s_of(y), 0.002, 0.998)
        high = lines.sheer(y)
        p = lines.at(s_, lines.v_of(s_, min(z, high)), 1, off)
        return p if z <= high else Vector((p.x - 0.05 * (z - high), p.y, z))
    edge_of = lambda y: lines.sheer(y) + step(y)
    ys_ = [11.0, 9.6, 8.0, 6.4, 5.0, 4.2, 4.0, 3.7, 3.3, 2.7]
    def castle(off, name, rows, turned=False): return patch([[side(y, lines.sheer(y) - 0.1 + (step(y) + 0.1) * k / 2, off) for k in range(3)] for y in rows], name, towards=(-1 if turned else 1, 0, 0))
    wall = castle(0.02, 'castle', [11.0 - 8.3 * i / 40 for i in range(41)])
    wall.data.materials.append(S.timber('castle planks', (0.13, 0.08, 0.05), 'Y', change=0.3, weathered=0.15))
    b.add('castle', castle(0.03, 'castle low', ys_), [wall], mirror=True, far=[castle(0.03, 'castle far', ys_[::3])], reach=0.05)
    b.add('castle inside', castle(-0.09, 'castle inside', ys_, True), None, swatch=b.pine, mirror=True)
    # Rail, and the sheer strake painted in the nation's colour
    rail = [side(y, edge_of(y)) for y in (11.0, 9.0, 7.0, 5.4, 4.3, 4.1, 3.9, 3.6, 3.2, 2.7)] + [lines.at(i / 24, 1.0, 1, 0.0) for i in range(25) if lines.at(i / 24, 1.0).y < 2.4]
    b.add('rail', S.beam(rail, 'rail low', None, 0.22, 0.14, tall=False), None, swatch=b.oak, mirror=True, far=[S.beam([rail[0], *rail[4:10:2], *rail[10::4], rail[-1]], 'rail far', None, 0.24, 0.18, tall=False)])
    def strake(off, name, places, low, high): return patch([[side(y, edge_of(y) - d, off) for d in (low if y > 4.1 else 0.33, high)] for y in places], name, towards=(1, 0, 0))
    b.add('painted strake', strake(0.05, 'strake low', [10.85, 9.6, 8.2, 6.8, 5.4, 4.3, 4.0, 3.7, 3.3, 2.7] + [2.0 - 13.2 * i / 12 for i in range(13)], 0.62, 0.10), None, 'paint', team=0.5, swatch=b.paint, mirror=True, far=[strake(0.06, 'strake far', [10.85, 7.0, 4.3, 3.6, 2.7, 0.0, -4.0, -8.0, -11.2], 0.70, 0.08)])
    b.timber('stem', [(0, -9.3, -1.5), (0, -10.5, -0.75), (0, -11.35, 0.4), (0, -11.75, 1.9), (0, -11.95, 3.4), (0, -12.05, 5.3)], 0.26, 0.38, (0, 1, 0.01), low=8, far=3)
    b.timber('keel', [(0, 9.2, -1.85), (0, 4, -2.05), (0, -4, -2.05), (0, -9.3, -1.55)], 0.26, 0.28, low=4)
    b.timber('sternpost', [(0, 9.1, -1.85), (0, 10.3, 0.3), (0, 11.15, 2.9)], 0.26, 0.24, (0, 1, 0.01), low=3)

    # --- Decks: the waist, the quarterdeck with its shelter below, a small platform at the bow
    def inside(z): return lambda y: max(0.05, lines.half(y, z(y)) - 0.06)
    waist = lambda y: 1.22 + 0.011 * y * y * (0.55 if y > 0 else 0.9)
    poop = lambda y: 3.12 + 0.045 * (y - 4.6)
    fore = lambda y: 2.55 + 0.08 * (-8.2 - y)
    hatch = (-0.75, 0.75, 0.2, 2.2)
    b.add('waist', S.sheet(inside(waist), lambda x, y: waist(y) + 0.03, 'waist low', (4.9, -8.4), 9, 4), [S.floor(inside(waist), lambda x, y: waist(y), 'waist', decking, (4.9, -8.4), 0.24, 5, holes=[hatch])], far=[S.sheet(inside(waist), lambda x, y: waist(y) + 0.03, 'waist far', (4.9, -8.4), 4, 2)])
    b.add('quarterdeck', S.sheet(inside(poop), lambda x, y: poop(y) + 0.03, 'quarterdeck low', (11.0, 4.5), 5, 4), [S.floor(inside(poop), lambda x, y: poop(y), 'quarterdeck', decking, (11.0, 4.5), 0.24, 5, seed=3)], far=[S.sheet(inside(poop), lambda x, y: poop(y) + 0.03, 'quarterdeck far', (11.0, 4.5), 2, 2)])
    b.add('foredeck', S.sheet(inside(fore), lambda x, y: fore(y) + 0.03, 'foredeck low', (-8.2, -11.2), 3, 2), [S.floor(inside(fore), lambda x, y: fore(y), 'foredeck', decking, (-8.2, -11.3), 0.24, 4, seed=4)], far=1.0)
    for name, y, low_, high_ in (('bulkhead', 4.5, waist, poop), ('fore bulkhead', -8.2, waist, fore)):
        w = inside(low_)(y)
        bulk = patch([[(-w, y, low_(y)), (-w, y, high_(y))], [(0, y, low_(y)), (0, y, high_(y))], [(w, y, low_(y)), (w, y, high_(y))]], name, towards=(0, -1 if y > 0 else 1, 0))
        b.add(name, bulk, None, swatch=b.pine, far=1.0)
    b.add('door', S.box((0.9, 4.46, waist(4.5) + 0.72), (0.8, 0.05, 1.35), 'door', tall=False), None, swatch=b.dark)
    # Inner side of the bulwarks
    def inner(z, y0, y1, n, name):
        rows = []
        for i in range(n + 1):
            y = y0 + (y1 - y0) * i / n
            rows.append([(inside(z)(y), y, z(y)), (max(0.05, lines.at(clamp(lines.s_of(y), 0, 1), 1).x - 0.08), y, lines.sheer(y) - 0.04)])
        return patch(rows, name, towards=(-1, 0, 0))
    b.add('bulwark in the waist', inner(waist, 4.9, -8.3, 9, 'bulwark'), None, swatch=b.pine, mirror=True, far=[inner(waist, 4.9, -8.3, 3, 'bulwark far')])
    b.add('bulwark aft', inner(poop, 11.0, 4.5, 4, 'bulwark aft'), None, swatch=b.pine, mirror=True, far=[inner(poop, 11.0, 4.5, 2, 'bulwark aft far')])
    b.add('bulwark forward', inner(fore, -8.2, -11.3, 3, 'bulwark forward'), None, swatch=b.pine, mirror=True)
    top_rail = [(side(y, edge_of(y)).x - 0.05, y, edge_of(y) + 0.72) for y in (10.9, 9.2, 7.4, 5.6, 4.7)]
    b.timber('poop rail', top_rail, 0.14, 0.12, low=4, mirror=True, far=2)
    b.timber('rail across the stern', [(-1.5, 11.0, edge_of(10.9) + 0.72), (1.5, 11.0, edge_of(10.9) + 0.72)], 0.14, 0.12, low=1)
    b.timber('rail of the stern', [(-1.55, 11.05, edge_of(10.95)), (1.55, 11.05, edge_of(10.95))], 0.18, 0.14, low=1)
    baluster = S.spar((0, 0, 0), (0, 0, 0.72), (0.05, 0.075, 0.05), 'baluster', None, 4)
    b.add('balusters', baluster, None, swatch=b.oak, places=[Matrix.Translation((side(y, edge_of(y)).x - 0.05, y, edge_of(y))) for y in [4.8 + 0.68 * i for i in range(10)]], mirror=True)
    # Railing of turned posts round the quarterdeck, hatch with grating, windlass, pump, boat, barrels
    grate = [S.box((0, 1.2 - 0.9 + 0.3 * i, waist(1.2) + 0.17), (1.5, 0.10, 0.08), 'bar', b.light) for i in range(7)] + [S.box((-0.6 + 0.3 * i, 1.2, waist(1.2) + 0.17), (0.10, 2.0, 0.08), 'bar', b.light) for i in range(5)]
    coaming = [S.box((x, 1.2, waist(1.2) + 0.12), (0.12, 2.2, 0.28), 'coaming', b.heavy) for x in (-0.8, 0.8)] + [S.box((0, y, waist(1.2) + 0.12), (1.7, 0.12, 0.28), 'coaming', b.heavy) for y in (0.15, 2.25)]
    hole = S.box((0, 1.2, waist(1.2) + 0.02), (1.5, 2.0, 0.02), 'below', M.plain('the hold', (0.035, 0.028, 0.022), 0.9))
    b.add('hatch', S.box((0, 1.2, waist(1.2) + 0.12), (1.74, 2.24, 0.28), 'hatch low', tall=False), grate + coaming + [hole], far=1.0, reach=0.16, larger=1.3)
    b.spar('windlass', (-1.5, -6.6, waist(-6.6) + 0.55), (1.5, -6.6, waist(-6.6) + 0.55), (0.20, 0.24, 0.24, 0.20), b.oak, 8, far=False)
    for x in (-1.5, 1.5): b.add('bitt', S.box((x, -6.6, waist(-6.6) + 0.5), (0.22, 0.28, 1.1), 'bitt', tall=False), None, swatch=b.oak)
    barrel = craft.lathe([(0.0, 0.0), (0.24, 0.0), (0.31, 0.25), (0.32, 0.42), (0.31, 0.60), (0.24, 0.84), (0.0, 0.84)], 'barrel', S.timber('staves', (0.36, 0.23, 0.12), 'Z', change=0.1), steps=24)
    hoops = [craft.lathe([(r + 0.012, z - 0.03), (r + 0.018, z), (r + 0.012, z + 0.03)], 'hoop', M.metal('iron hoops', (0.12, 0.115, 0.11), 0.6, patina=(0.12, 0.05, 0.02)), steps=24) for r, z in ((0.27, 0.12), (0.318, 0.33), (0.318, 0.52), (0.27, 0.72))]
    b.add('barrels', craft.lathe([(0.0, 0.0), (0.25, 0.0), (0.33, 0.42), (0.25, 0.84), (0.0, 0.84)], 'barrel low', None, steps=8), [barrel, *hoops], far=None, places=[spun(-5.0, 1.9, waist(-5)), spun(-5.7, 1.75, waist(-5.7)), spun(3.9, -1.9, waist(3.9)), spun(3.2, -2.1, waist(3.2))], larger=0.8)
    # Her boat, bottom up would hide it: it lies upright on chocks in the waist
    dinghy = S.Lines([(1.9, [(0.05, 0.0, 0.25), (0.30, 0.10, 0.1), (0.45, 0.35, 0.0), (0.50, 0.62, 0.0)]), (0.9, [(0.05, -0.05), (0.42, 0.06), (0.62, 0.30), (0.68, 0.56)]), (-0.6, [(0.05, -0.05), (0.42, 0.06), (0.62, 0.30), (0.68, 0.56)]), (-1.9, [(0.03, 0.10, 0.0), (0.04, 0.25, 0.10), (0.05, 0.45, 0.22), (0.06, 0.72, 0.30)])])
    at = Matrix.Translation((-0.9, -2.9, waist(-2.9) + 0.14))
    def boat(al, ar, name):
        t = craft.join([S.grid(dinghy, name, al, ar), S.grid(dinghy, name, al, ar, side=-1)], name)
        t.data.transform(at)
        return t
    b.add('boat', boat(7, 3, 'boat low'), None, swatch=b.pine, both=True, far=[boat(4, 2, 'boat far')])
    for dy in (-0.9, 0.0, 0.9): b.add('thwart', S.box((-0.9, -2.9 + dy, waist(-2.9) + 0.55), (1.1, 0.22, 0.05), 'thwart', tall=False), None, swatch=b.pine)

    # --- Rudder and tiller
    blade = [(0, 9.45, -1.85), (0, 10.45, 0.1), (0, 11.35, 2.5)]
    b.timber('rudder', [(0, 9.65, -1.85), (0, 10.75, 0.3), (0, 11.55, 2.75)], 0.16, 0.85, (0, 1, -0.42), low=2, far=1, on='steer', taper=0.45)
    b.bones['steer'] = ('hull', (0, 10.4, 0.0))
    # Falconets on the rail
    iron = b.swatch('iron', (0.075, 0.075, 0.08), 'black iron', 0.6, True)
    tail = {}
    for k, y in enumerate((6.2, 8.4)):
        p = side(y, edge_of(y))
        gun = S.spar((p.x - 0.55, y, p.z + 0.30), (p.x + 0.75, y, p.z + 0.26), (0.10, 0.085, 0.07, 0.085), 'falconet', None, 6)
        # Each on a bone of its own, which tells the game where shots come from
        # The bar at its tail by which it is pointed
        tail[k] = Vector((p.x - 0.62, y, p.z + 0.305)), Vector((p.x - 1.00, y, p.z + 0.34))
        gun = craft.join([gun, S.spar(Vector((p.x - 0.50, y, p.z + 0.297)), tail[k][1], (0.03, 0.03), 'tail', None, 4)], 'falconet')
        b.add('falconet', gun, None, 'black iron', swatch=iron, far=0.5, places=[(Matrix.Identity(4), f'swivelL{k}'), (Matrix.Scale(-1, 4, (1, 0, 0)), f'swivelR{k}')])
        for s_, name in ((1, 'L'), (-1, 'R')): b.bones[f'swivel{name}{k}'] = ('hull', (s_ * (p.x + 0.75), y, p.z + 0.26))
        b.add('swivel', S.box((p.x, y, p.z + 0.14), (0.09, 0.09, 0.30), 'swivel', tall=False), None, 'black iron', swatch=iron, mirror=True)
    # Anchors at the bow
    shank = S.beam([(0, 0, 0), (0, 0, -2.1)], 'shank', None, 0.13, 0.13, (0, 1, 0), tall=False)
    arm = S.beam([Vector((0, 0.62 * math.sin(a), -1.55 - 0.55 * math.cos(a))) for a in (-1.25, -0.6, 0, 0.6, 1.25)], 'arms', None, 0.12, 0.12, (1, 0, 0), tall=False)
    stock = S.beam([(-0.8, 0, -0.1), (0.8, 0, -0.1)], 'stock', None, 0.15, 0.15, tall=False)
    p = lines.at(lines.s_of(-9.6), 0.95, 1, 0.22)
    b.add('anchors', craft.join([shank, arm, stock], 'anchor'), None, 'black iron', swatch=iron, places=[Matrix.Translation(p) @ Matrix.Rotation(math.radians(20), 4, 'X')], mirror=True)

    # --- Two masts with lateens, measured on a photograph of Vera Cruz from the side: the main mast leans ahead, the mizzen aft, and no ladder of ropes leads up either
    cloth = S.canvas('canvas of caravels', (0.95, 0.90, 0.77), 0.80, 0.22)
    def cross(x, z, high, wide, arm):
        """Of the Order of Christ, as Vera Cruz carries it: slender arms that flare at their ends, a pale line within, in the nation's two colours"""
        h, w, r, e = high / 2, wide / 2, arm / 2, arm * 1.15
        out = [([(x - r, z - h), (x + r, z - h), (x + r, z + h), (x - r, z + h)], 0.5), ([(x - w, z - r), (x + w, z - r), (x + w, z + r), (x - w, z + r)], 0.5)]
        for s_ in (1, -1):
            out.append(([(x - r, z + s_ * (h - e)), (x + r, z + s_ * (h - e)), (x + r * 2.4, z + s_ * h), (x - r * 2.4, z + s_ * h)], 0.5))
            out.append(([(x + s_ * (w - e), z - r), (x + s_ * (w - e), z + r), (x + s_ * w, z + r * 2.4), (x + s_ * w, z - r * 2.4)], 0.5))
        i = r * 0.36
        out += [([(x - i, z - h + r), (x + i, z - h + r), (x + i, z + h - r), (x - i, z + h - r)], 0.0), ([(x - w + r, z - i), (x + w - r, z - i), (x + w - r, z + i), (x - w + r, z + i)], 0.0)]
        k = r * 1.5
        return out, [([(x - k, z - h), (x + k, z - h), (x + k, z + h), (x - k, z + h)], 0.5), ([(x - w, z - k), (x + w, z - k), (x + w, z + k), (x - w, z + k)], 0.5)]
    wind = (1, -0.42, 0.08)
    for name, bone, foot, top, r, lo, hi, clew, cells, far, c in (
            ('mainsail', 'belly', (0, -1.7, 0.8), (0, -3.5, 18.0), 0.20, (-0.4, -9.9, 4.4), (1.5, 6.5, 24.5), (2.3, 5.2, 4.7), (13, 8), (5, 3), cross(0.7, -0.9, 6.7, 4.9, 0.66)),
            ('mizzen', 'belly2', (0, 6.5, 2.6), (0, 7.5, 16.2), 0.15, (-0.3, 2.3, 5.9), (1.1, 15.1, 20.9), (1.2, 13.2, 5.9), (10, 7), (4, 2), cross(0.5, -0.6, 4.2, 3.1, 0.46))):
        foot, top = Vector(foot), Vector(top)
        b.spar(name + ' mast', foot, top, (r * 1.25, r * 1.15, r * 0.70), sides=8)
        sail, ends = b.lateen(name, bone, lo, hi, clew, cloth, r=0.17 if bone == 'belly' else 0.14, low=cells, far=far, wind=wind, full=0.085)
        b.emblem(name, sail, *c)
        high = foot.lerp(top, 0.97)
        y = foot.y
        half = lines.at(lines.s_of(min(10.3, y + 1.2)), 1)
        # Tackles that are let go on the side to which the yard swings
        b.shrouds(((half.x + 0.02, y + 0.3, half.z - 0.3), (half.x + 0.02, y + (3.4 if bone == 'belly' else 2.2), half.z - 0.25)), high, 4 if bone == 'belly' else 3, 0.05, sides=(-1,))  # let go to leeward, where the sail is
        b.rope(sail.place(1, 1), (2.2, 7.4, 4.3) if bone == 'belly' else (0, 15.5, 3.9), 0.05, 0.03, hangs=bone.replace('belly', 'yard'))
        b.rope(ends[0], (0.5, max(-11.2, lo[1] - 1.2), 3.6 if y < 0 else 2.6), 0.045, 0.03)
        # What holds the yard up, and guys to its peak
        b.rope(high, Vector(ends[0]).lerp(Vector(ends[1]), 0.50), 0.05, 0)
        b.rope(ends[1], (-1.9, 9.8, 4.4) if bone == 'belly' else (-0.4, 15.2, 3.9), 0.045, 0.03)
    b.spar('boomkin', (0, 10.6, 3.5), (0, 15.7, 3.95), (0.13, 0.08), sides=5)
    b.rope((0, -3.4, 17.3), (0, -11.9, 4.4), 0.055, 0.01, tarred=True)

    # --- People
    # The tiller of these ships worked under the castle, so nobody steers on top of it. This one has the after gun by its tail.
    a_, b_ = tail[1]
    gunner = (8.4, b_.x - 0.26, poop(8.4), 90)
    b.people('mariner', 'steering', [gunner], seed=41, how=dict(side=-1, at=spot_on(gunner, a_.lerp(b_, 0.30), a_.lerp(b_, 0.85))), holds={'L': 'hull', 'R': 'hull'})
    b.people('captain', 'pointing', [(6.0, -1.0, poop(6.0), 14)], seed=42)
    b.haul('mariner', [(-1.0, 1.42, waist(-1.0), 0), (0.25, 1.47, waist(0.25), 0)], [(0.12, -3.1, 16.4), (1.42, -2.9, waist(-2.9) + 1.0)], seed=43, dress=dict(shirt=(0.50, 0.15, 0.10)))
    b.people('mariner', 'standing', [(-9.0, -1.25, fore(-9.0), 30), (3.0, 1.3, waist(3), 160)], seed=44, dress=dict(shirt=(0.20, 0.26, 0.36)))
    b.people('mariner', 'bending', [(-5.35, 1.25, waist(-5.35), 200)], seed=45)
    b.people('mariner', 'sitting', [(3.55, 0.3, waist(3.55) - 0.05, 20)], seed=46, dress=dict(shirt=(0.62, 0.48, 0.24)))
    b.rigging()
    b.add('ensign staff', S.spar((0, 11.1, 4.0), (0, 11.9, 8.2), (0.07, 0.05), 'staff', None, 4), None, swatch=b.pine, far=1.0)
    flags = [('hull', (0, 11.9, 8.1), (0, 2.5, 0), (0, 0, -1.6)), ('hull', (0, -3.62, 20.0), (0, 3.0, 0), (0, 0, -0.85))]
    b.add('main pole', S.spar((0, -3.48, 17.9), (0, -3.62, 20.1), (0.08, 0.05), 'pole', None, 4), None, swatch=b.pine, far=1.0)

    def actions(rig):
        a = Act(rig, 'attack', 0.9)
        a.key(0, **b.slack(0.6))
        a.key(0.30, hull=(0, -0.5, 0.05, 1.4, 0, 1.5), sway=(0, 0.14, 0), **b.slack(0.95))
        a.key(0.52, hull=(0, -1.1, 0, -0.5, 0, -2.0), sway=(0, 0.05, 0), **b.slack(1.0))
        a.key(0.58, hull=(0, -0.9, 0.06, -1.6, 0.6, 2.2), sway=(0, -0.3, 0))
        a.key(0.9, hull=(0, 0, 0), sway=(0, 0, 0), **b.slack(0.6))
        return {'idle': adrift(rig, 5.2, b), 'walk': under_way(rig, b), 'attack': a.done(), 'hit': struck(rig, b, 0.7), 'die': lost(rig, b, 20), 'slack': asleep(rig, b)}
    return Ship('Caravel', b.pieces, b.bones, actions, 2.0, flags, picture=768, hull_of=23.3)


def frigate():
    b = Build(oak=(0.045, 0.038, 0.034), pale=(0.50, 0.335, 0.165), rope=(0.33, 0.25, 0.15))
    thick = 1.65  # ropes of a ship drawn this small have to be stouter to be seen at all
    lines = S.Lines([
        (22.9, [(0.20, -4.7, 2.2), (0.25, -2.7, 1.8), (0.5, -0.8, 1.3), (1.5, 0.8, 0.9), (3.5, 2.5, 0.45), (3.85, 4.5, 0.05), (3.45, 7.5, -0.55)]),
        (18.0, [(0.20, -5.25), (0.7, -3.8), (1.9, -1.9), (3.7, 0.05), (4.8, 1.55), (4.68, 3.45), (4.05, 6.95)]),
        (11.0, [(0.22, -5.2), (2.4, -4.35), (4.25, -2.4), (5.30, -0.05), (5.62, 1.45), (5.35, 3.3), (4.68, 6.35)]),
        (0.0, [(0.22, -5.1), (3.4, -4.55), (5.05, -2.6), (5.78, -0.05), (5.88, 1.35), (5.55, 3.1), (4.90, 5.92)]),
        (-11.0, [(0.22, -5.0), (2.5, -4.25), (4.35, -2.4), (5.40, -0.05), (5.68, 1.45), (5.42, 3.2), (4.85, 6.12)]),
        (-17.5, [(0.20, -4.8), (0.8, -3.7), (2.05, -1.9), (3.5, 0.05), (4.30, 1.65), (4.48, 3.5), (4.40, 6.55)]),
        (-21.0, [(0.18, -4.2), (0.3, -2.9), (0.65, -1.2), (1.3, 0.5), (2.05, 2.1), (2.55, 3.9), (3.05, 6.85)]),
        (-22.9, [(0.15, -3.9, -2.2), (0.15, -2.6, -1.4), (0.16, -1.0, -0.75), (0.17, 0.7, -0.35), (0.20, 2.4, -0.1), (0.30, 4.2, 0.0), (0.60, 7.05, 0.0)]),
    ])
    copper = (0.20, 0.155, 0.105)
    black = (0.040, 0.037, 0.036)
    def hull_look(name):
        """Black sides with a broad band of ochre along the guns, copper below the water"""
        m, tree, shader = M._new(name, 0.5)
        if not tree: return m
        attribute = tree.nodes.new('ShaderNodeAttribute')
        attribute.attribute_name = 'band'
        grain = tree.nodes.new('ShaderNodeUVMap')
        grain.uv_map = 'grain'
        place = tree.nodes.new('ShaderNodeMapping')
        place.inputs['Scale'].default_value = (0.5, 9, 1)
        tree.links.new(grain.outputs[0], place.inputs[0])
        lines_ = M._noise(tree, place.outputs[0], 2.0, 8, 0.6)
        tone = M._ramp(tree, S._each(tree), (0.0, (0.84, 0.83, 0.82)), (1.0, (1.12, 1.11, 1.09)))
        ochre = M._ramp(tree, lines_, (0.3, (0.58, 0.36, 0.165)), (0.7, (0.74, 0.49, 0.25)))
        dark = M._ramp(tree, lines_, (0.3, tuple(c * 0.8 for c in black)), (0.7, tuple(c * 1.5 for c in black)))
        def mix(a, c, k):
            n = tree.nodes.new('ShaderNodeMix')
            n.data_type = 'RGBA'
            tree.links.new(k, n.inputs[0])
            for v, s in ((a, n.inputs[6]), (c, n.inputs[7])):
                if isinstance(v, tuple): s.default_value = (*v, 1)
                else: tree.links.new(v, s)
            return n.outputs[2]
        split = tree.nodes.new('ShaderNodeSeparateColor')
        tree.links.new(attribute.outputs['Color'], split.inputs[0])
        base = mix(dark, ochre, split.outputs[0])
        sheets = M._ramp(tree, M._noise(tree, M._place(tree), 0.9, 6), (0.35, tuple(c * 0.7 for c in copper)), (0.65, (0.17, 0.21, 0.16)))
        base = mix(M._mixed(tree, base, tone), sheets, split.outputs[1])
        tree.links.new(base, shader.inputs['Base Color'])
        M._bump(tree, shader, lines_, 0.006, 0.4)
        return m
    sheer = lambda y: (0.0052 if y > 0 else 0.0034) * y * y / 2.2  # how much decks and wales rise towards the ends
    low_edge, high_edge = (lambda y: 1.98 + sheer(y)), (lambda y: max(3.92 + sheer(y) + 0.72, lines.sheer(y) - 1.22))
    tall_hull = S.planks(lines, 'hull', hull_look('sides of frigates'), strakes=34, long=8.5, thick=0.09, fine=90, gap=0.02)
    band = tall_hull.data.color_attributes.new('band', 'FLOAT_COLOR', 'POINT')
    for i, v in enumerate(tall_hull.data.vertices):
        y, z = v.co.y, v.co.z
        band.data[i].color = (1.0 if low_edge(y) < z < high_edge(y) else 0.0, 1.0 if z < 0.28 else 0.0, 0, 1)
    b.add('hull', S.grid(lines, 'hull low', 36, 13, seams=(0.34, 0.67)), [tall_hull], 'paint', mirror=True, far=[S.grid(lines, 'hull far', 12, 6)], reach=0.2, larger=1.25)
    # Wales, and mouldings that frame the band
    wale(b, lines, 'great wale', lambda y: 1.50 + sheer(y), 0.55, 0.22, 21.6, -22.2, 20)
    wale(b, lines, 'lower moulding', low_edge, 0.16, 0.16, 21.4, -22.2, 18)
    # Upper works in the nation's colour, and the cap above
    hood = lambda y: lines.sheer(y)
    b.add('upper works', strip(lines, 'upper works low', lambda y: high_edge(y) + 0.05, lambda y: hood(y) - 0.12, 22.75, -21.8, 20, 0.05), None, 'paint', team=0.5, swatch=b.paint, mirror=True,
          far=[strip(lines, 'upper works far', high_edge, hood, 22.75, -21.8, 8, 0.06)])
    gold = b.swatch('gilding', (0.72, 0.50, 0.14), 'gold', 0.4, True)
    wale(b, lines, 'gilded moulding', high_edge, 0.20, 0.18, 22.7, -22.0, 18, far=6, swatch=gold)
    rail = [lines.at(i / 24, 1.0, 1, 0.0) for i in range(25)]
    b.add('rail', S.beam(rail, 'rail low', None, 0.36, 0.20, tall=False), None, swatch=b.oak, mirror=True, far=[S.beam(rail[::4], 'rail far', None, 0.4, 0.28, tall=False)])

    # --- Stern after Hermione: the nation's colour between gilded mouldings, a row of white windows, all of it under a golden arch
    tuck = lambda v: lines.at(0.0, v)
    low_v = lines.v_of(0.0, 1.2)
    def crown(k): return 6.9 + 1.55 * math.sqrt(max(0.0, 1 - k * k))
    def on_stern(x, z, off=0.0):
        t = tuck(lines.v_of(0.0, min(z, 6.9)))
        k = clamp(x / max(0.1, t.x), -1, 1)
        return Vector((x, t.y + 0.25 * (1 - k * k) + off + 0.10 * max(0, z - 6.9), z))
    def stern(z0, z1, n, across, name, off=0.0):
        """Between two heights, or up to the arch if [z1] is not given"""
        rows = []
        for i in range(n + 1):
            row = []
            for j in range(across + 1):
                k = 1 - 2 * j / across
                z = z0 + ((z1 or crown(k)) - z0) * i / n
                row.append(on_stern(tuck(lines.v_of(0.0, min(z, 6.9))).x * k * (1.0 if z <= 6.9 else 0.995), z, off))
            rows.append(row)
        return patch(rows, name, towards=(0, 1, 0))
    b.add('stern', stern(1.2, None, 7, 10, 'stern low', 0.03), None, 'paint', team=0.5, swatch=b.paint, far=[stern(1.2, None, 2, 4, 'stern far', 0.04)], both=True)
    glass, gilt, pale_ = M.plain('glass', (0.10, 0.15, 0.17), 0.1, bumps=3), M.metal('gilded carving', (0.72, 0.50, 0.14), 0.4, patina=(0.50, 0.33, 0.09)), M.plain('white frames', (0.75, 0.72, 0.62), 0.5)
    low_row, high_row = 3.42, 4.92
    ground = stern(low_row, high_row, 6, 24, 'window ground', 0.06)
    ground.data.materials.append(M.plain('yellow paint', (0.66, 0.43, 0.06), 0.5, bumps=6))
    carved = [ground]
    for i in range(8):
        at = on_stern((i - 3.5) * 0.86, 4.17, 0.13)
        carved.append(S.box(at, (0.56, 0.10, 1.12), 'pane', glass))
        for dx in (-0.31, 0.31): carved.append(S.box(at + Vector((dx, 0.05, 0)), (0.09, 0.14, 1.28), 'frame', pale_))
        for dz in (-0.60, -0.20, 0.20, 0.60): carved.append(S.box(at + Vector((0, 0.06, dz)), (0.62, 0.10, 0.06 if abs(dz) < 0.5 else 0.11), 'frame', pale_))
        carved.append(S.box(at + Vector((0, 0.06, 0)), (0.05, 0.10, 1.2), 'frame', pale_))
    for z in (low_row, high_row):
        t = tuck(lines.v_of(0.0, z)).x
        carved.append(S.beam([on_stern(t * (1 - 2 * j / 12), z, 0.12) for j in range(13)], 'moulding', gilt, 0.14, 0.17))
    b.add('stern windows', stern(low_row - 0.06, high_row + 0.06, 1, 8, 'windows low', 0.10), carved, 'paint', far=[stern(low_row, high_row, 1, 3, 'windows far', 0.12)], larger=1.7, reach=0.4)
    arch = [on_stern(tuck(lines.v_of(0.0, z)).x, z, 0.05) for z in (1.9, 3.4, 5.2, 6.9)] + [on_stern(tuck(1.0).x * k, crown(k), 0.05) for k in (0.94, 0.80, 0.55, 0.28, 0.0)]
    arch += [Vector((-p.x, p.y, p.z)) for p in arch[-2::-1]]
    b.add('golden arch', S.beam(arch, 'arch low', None, 0.26, 0.24, (0, 1, 0.1), tall=False), None, 'gold', swatch=gold, far=[S.beam(arch[::3] + [arch[-1]], 'arch far', None, 0.30, 0.30, (0, 1, 0.1), tall=False)])
    for z in (2.55, 5.9):
        t = tuck(lines.v_of(0.0, z)).x
        b.add('gilded line', S.beam([on_stern(t * (1 - 2 * j / 6), z, 0.08) for j in range(7)], 'line', None, 0.10, 0.14, tall=False), None, 'gold', swatch=gold)
    arms = craft.lathe([(0.0, 0.22), (0.20, 0.18), (0.42, 0.0)], 'arms', None, steps=8)
    b.add('coat of arms', craft.move(arms, turn=(-90, 0, 0)), None, 'gold', swatch=gold, places=[Matrix.Translation(on_stern(0, 6.55, 0.05))])
    plate = stern(1.3, None, 2, 2, 'plate')
    def gallery(nz, ny, name, off):
        rows = []
        for i in range(nz + 1):
            k = i / nz
            z = 2.35 + 4.15 * k
            # Hangs from the side like a lantern: a bracket below, a small dome above
            long = 4.3 * min(1.0, 0.30 + 3.2 * k, 0.45 + 2.6 * (1 - k))
            bulge = math.sin(math.pi * clamp(0.02 + 0.96 * k, 0, 1)) ** 0.55
            rows.append([(lines.half(y, z) + 0.05 + 0.68 * bulge * math.sin(math.pi * clamp((22.6 - y) / (long + 0.15), 0.01, 0.99)) ** 0.5 + off, y, z) for y in [22.5 - long * j / ny for j in range(ny + 1)]])
        return patch(rows, name, towards=(1, 0, 0))
    bpy.data.objects.remove(plate)
    side = gallery(12, 12, 'gallery', 0.0)
    side.data.materials.append(M.plain('yellow paint', (0.66, 0.43, 0.06), 0.5, bumps=6))
    extra = []
    def out(y, z):
        k = clamp((z - 2.35) / 4.15, 0, 1)
        long = 4.3 * min(1.0, 0.30 + 3.2 * k, 0.45 + 2.6 * (1 - k))
        return lines.half(y, z) + 0.07 + 0.68 * math.sin(math.pi * clamp(0.02 + 0.96 * k, 0, 1)) ** 0.55 * math.sin(math.pi * clamp((22.6 - y) / (long + 0.15), 0.01, 0.99)) ** 0.5
    for j in range(3):
        y = 21.5 - 1.15 * j
        x = out(y, 4.3)
        extra += [S.box((x, y, 4.3), (0.14, 0.72, 1.15), 'pane', glass)] + [S.box((x + 0.05, y + d, 4.3), (0.14, 0.12 if d else 0.07, 1.3), 'frame', pale_) for d in (-0.40, 0.40, 0)] + [S.box((x + 0.05, y, 4.3 + d), (0.14, 0.86, 0.12 if d else 0.07), 'frame', pale_) for d in (-0.64, 0.0, 0.64)]
    for z in (3.2, 5.25): extra.append(S.beam([Vector((out(y, z) + 0.05, y, z)) for y in [22.4 - 4.1 * j / 10 for j in range(11)]], 'moulding', gilt, 0.16, 0.20))
    b.add('quarter gallery', gallery(6, 5, 'gallery low', 0.06), [side, *extra], 'paint', mirror=True, far=[gallery(3, 2, 'gallery far', 0.08)], larger=2.4, reach=0.3)
    lamp = craft.lathe([(0.0, -0.1), (0.16, 0.0), (0.30, 0.55), (0.22, 0.66), (0.10, 0.85), (0.0, 1.0)], 'lantern', None, steps=6)
    b.add('lantern', lamp, None, 'gold', swatch=gold, places=[Matrix.Translation((0, 23.9, 8.5))], far=1.0)
    b.timber('rudder', [(0, 21.1, -4.9), (0, 21.9, -1.6), (0, 22.7, 1.9)], 0.32, 1.25, (0, 1, -0.25), low=3, on='steer', taper=0.7)
    b.bones['steer'] = ('hull', (0, 21.6, -1.0))

    # --- Bow: the knee of the head with its figure, rails that sweep up to it, catheads with their anchors, the bowsprit
    # The knee is one solid plate of timbers that grows out of the stem up to the figure's feet
    knee = [((-20.8, -4.4), (-20.4, -4.6)), ((-22.3, -2.4), (-21.2, -2.2)), ((-23.2, -0.4), (-22.0, 0.0)), ((-23.9, 1.6), (-22.4, 2.0)), ((-24.7, 3.3), (-22.5, 3.6)), ((-25.6, 4.6), (-22.6, 4.6)), ((-26.6, 5.5), (-25.2, 5.45))]
    plate = lambda rows, name: patch([[(0.24, i[0], i[1]), (0.15, o[0], o[1]), (-0.15, o[0], o[1]), (-0.24, i[0], i[1])] for o, i in rows], name, towards=(0, -1, 0), seams=())
    low_plate = plate(knee, 'knee low')
    bpy.context.view_layer.update()
    for f in low_plate.data.polygons:
        if abs(f.normal.x) > 0.5 and f.normal.x * f.center.x < 0: f.flip()
    b.add('stem', low_plate, None, swatch=b.oak, far=[plate(knee[1::2] + knee[-1:], 'knee far')], both=True)
    nose = lambda n, name: patch([[(x * k, y - 0.03, z) for k in (1, 0, -1)] for x, y, z in [tuple(lines.at(1.0, 0.45 + 0.55 * i / n)) for i in range(n + 1)]], name, towards=(0, -1, 0))
    b.add('beakhead bulkhead', nose(5, 'beakhead'), None, swatch=b.oak, far=[nose(2, 'beakhead far')])
    b.timber('keel', [(0, 20.6, -5.1), (0, 11, -5.45), (0, -11, -5.25), (0, -20.5, -4.6)], 0.36, 0.45, low=4)
    rails = {}
    for name, y0, z0, dip, z1, k, colour in (('upper head rail', -19.6, 6.15, 5.35, 6.5, 0.20, gold), ('middle head rail', -20.6, 5.0, 4.45, 5.75, 0.17, gold), ('lower head rail', -21.2, 3.9, 3.55, 4.9, 0.17, b.oak)):
        x0 = lines.half(y0, z0) + 0.06
        rails[name] = [Vector(p) for p in ((x0, y0, z0), (x0 * 0.84, -21.9, (z0 + dip) / 2 - 0.06), (x0 * 0.58, -23.4, dip), (x0 * 0.32, -24.7, (dip + z1) / 2 - 0.12), (0.20, -25.7, z1))]
        b.timber(name, rails[name], k, 0.26, swatch=colour, low=7, mirror=True, far=2 if k > 0.19 else None)
    for i in (1, 2, 3):
        top, foot = rails['upper head rail'][i], rails['lower head rail'][i]
        b.timber('head timber', [top, foot.lerp(top, 0.5) + Vector((0.10, 0, 0)), foot], 0.16, 0.16, swatch=gold, low=2, mirror=True)
    head = lambda r: patch([[(k * (p.x - 0.06), p.y, p.z - 0.22) for k in (1, 0, -1)] for p in [S.Vector(q) for q in r]], 'head deck', towards=(0, 0, 1))
    b.add('head deck', head(rails['upper head rail']), None, swatch=b.pine, far=None)
    # The figurehead leans out below the bowsprit: a lion rampant would be a nation's own, this is a plain crowned figure
    from crew import figure
    body, small = figure('captain', 'pointing', seed=77, triangles=220)
    for t in (body, small):
        t.data.transform(Matrix.Translation((0, -26.0, 5.1)) @ Matrix.Rotation(math.radians(20), 4, 'X') @ Matrix.Scale(1.5, 4))
        if 'team' in t.data.attributes: t.data.attributes.remove(t.data.attributes['team'])
        if 'made' in t.data.attributes: t.data.attributes.remove(t.data.attributes['made'])
        t.data.materials.clear()
    b.add('figurehead', small, None, 'gold', swatch=gold, far=0.3, sharp=0)
    for l in small.data.uv_layers['atlas'].data: l.uv = l.uv * 0.4
    sprit0, sprit1, boom1 = Vector((0, -20.2, 6.5)), Vector((0, -31.2, 13.0)), Vector((0, -38.0, 17.0))
    b.spar('bowsprit', sprit0, sprit1, (0.42, 0.40, 0.28), b.pine, 8)
    b.spar('jibboom', Vector((0, -28.6, 11.7)), boom1, (0.20, 0.18, 0.11), b.pine, 6)
    b.timber('dolphin striker', [(0, -31.0, 12.6), (0, -31.6, 9.6)], 0.14, 0.14, (0, 1, 0), low=1, swatch=b.oak)
    for x0 in (1,): b.timber('cathead', [(2.9, -20.0, 6.9), (5.0, -21.4, 7.4)], 0.34, 0.34, low=1, mirror=True)
    iron = b.swatch('iron', (0.055, 0.055, 0.06), 'black iron', 0.6, True)
    shank = S.beam([(0, 0, 0), (0, 0, -3.6)], 'shank', None, 0.24, 0.24, (0, 1, 0), tall=False)
    arm = S.beam([Vector((0, 1.25 * math.sin(a), -2.75 - 0.85 * math.cos(a))) for a in (-1.25, -0.6, 0, 0.6, 1.25)], 'arms', None, 0.26, 0.26, (1, 0, 0), tall=False)
    stock = S.beam([(-1.6, 0, -0.25), (1.6, 0, -0.25)], 'stock', None, 0.30, 0.30, tall=False)
    b.add('anchors', craft.join([shank, arm, stock], 'anchor'), None, 'black iron', swatch=iron, places=[Matrix.Translation((4.95, -21.2, 6.6)) @ Matrix.Rotation(math.radians(38), 4, 'X') @ Matrix.Rotation(math.radians(90), 4, 'Z')], mirror=True, far=0.5)

    # --- Gun deck: thirteen ports a side with their lids, guns run out. Each third of a side recoils by itself
    ports = [(-15.6 + 2.76 * i) for i in range(13)]
    sill = lambda y: 2.90 + sheer(y)
    red = b.swatch('port red', (0.42, 0.06, 0.04))
    hole = S.box((0, 0, 0), (0.10, 0.96, 0.84), 'port', tall=False)
    lid = S.box((0.44, 0, 0), (0.88, 0.96, 0.09), 'lid', tall=False)
    barrel = S.spar((-0.9, 0, 0), (1.45, 0, 0), (0.25, 0.22, 0.19, 0.15, 0.20), 'gun', None, 7)
    bore = S.box((1.46, 0, 0), (0.03, 0.14, 0.14), 'bore', tall=False)
    def side_places(s, extra=0.0, dz=0.0, turn=None, bones=False, which=ports):
        out = []
        for i, y in enumerate(which):
            z = sill(y) + dz
            x = lines.half(y, z) + extra
            m = Matrix.Translation((x, y, z)) @ (turn or Matrix.Identity(4))
            if s < 0: m = Matrix.Scale(-1, 4, (1, 0, 0)) @ m
            out.append((m, f'gun{"LR"[s < 0]}{i * 3 // len(which)}') if bones else m)
        return out
    b.add('ports', hole, None, swatch=b.dark, places=side_places(1, 0.02), mirror=True, far=(S.box((0.05, 0, 0), (0.001, 0.96, 0.84), 'port far', tall=False, faces='+x'),))
    b.add('port lids', lid, None, 'paint', swatch=red, places=side_places(1, 0.06, 0.48, Matrix.Rotation(math.radians(-28), 4, 'Y')), mirror=True, far=(S.box((0.44, 0, 0.045), (0.88, 0.96, 0.001), 'lid far', tall=False, faces='+z'),))
    guns = side_places(1, 0, 0, bones=True) + side_places(-1, 0, 0, bones=True)
    b.add('guns', barrel, None, 'black iron', swatch=iron, places=guns, far=(S.spar((-0.3, 0, 0), (1.45, 0, 0), (0.26, 0.22), 'gun far', None, 3),))
    b.add('bores', bore, None, swatch=b.dark, places=guns)
    for s, side_ in ((1, 'L'), (-1, 'R')):
        for k in range(3): b.bones[f'gun{side_}{k}'] = ('hull', (5.3 * s, ports[2 + k * 4], 3.0))

    # --- Decks. One level from stem to stern, with the waist open down to the gun deck
    spar = lambda y: 4.86 + sheer(y)
    inside = lambda y: max(0.1, lines.half(y, spar(y)) - 0.10)
    decking = S.timber('frigate deck', (0.64, 0.49, 0.30), change=0.16, weathered=0.5)
    well = (-2.35, 2.35, -8.6, 2.4)
    laid = S.floor(inside, lambda x, y: spar(y) + 0.10 * (1 - (x / 5) ** 2), 'deck', decking, (22.3, -21.4), 0.30, 7, thick=0.08, holes=[well], gap=0.02)
    frame = [S.beam([(x, -8.7, spar(-3) + 0.16), (x, 2.5, spar(-3) + 0.16)], 'coaming', b.heavy, 0.20, 0.34) for x in (-2.4, 2.4)] + [S.beam([(-2.5, y, spar(-3) + 0.16), (2.5, y, spar(-3) + 0.16)], 'coaming', b.heavy, 0.20, 0.34) for y in (-8.7, 2.5)]
    grates = []
    for y0 in (5.2, 9.2, 17.6, -12.2, -17.2):
        z = spar(y0) + 0.18
        grates += [S.box((-0.75 + 0.3 * i, y0, z), (0.10, 1.7, 0.12), 'bar', b.light) for i in range(6)] + [S.box((0, y0 - 0.75 + 0.3 * i, z), (1.7, 0.10, 0.12), 'bar', b.light) for i in range(6)] + [S.box((0, y0, z - 0.06), (1.95, 1.95, 0.10), 'frame', b.heavy)]
    b.add('deck', S.sheet(inside, lambda x, y: spar(y) + 0.10 * (1 - (x / 5) ** 2) + 0.03, 'deck low', (22.3, -21.4), 16, 6, seams=(0.0,)), [laid, *frame, *grates, S.box((0, -3.1, 3.2), (4.9, 11.4, 0.1), 'below', M.plain('the hold', (0.05, 0.04, 0.032), 0.9))],
          far=[S.sheet(inside, lambda x, y: spar(y) + 0.06, 'deck far', (22.3, -21.4), 6, 2)], reach=0.35)
    def inner(n, name):
        rows = []
        for i in range(n + 1):
            y = 22.2 - 43.8 * i / n
            rows.append([(inside(y), y, spar(y)), (max(0.08, lines.at(clamp(lines.s_of(y), 0, 1), 1).x - 0.18), y, lines.sheer(y) - 0.05)])
        return patch(rows, name, towards=(-1, 0, 0))
    b.add('bulwark', inner(16, 'bulwark low'), None, 'paint', swatch=red, mirror=True, far=[inner(6, 'bulwark far')])
    # Hammocks stowed along the rail, white canvas above the waist
    white = b.swatch('hammock cloths', (0.80, 0.77, 0.68), 'canvas', 0.9)
    ham = [lines.at(lines.s_of(y), 1) + Vector((-0.04, 0, 0.20)) for y in [3.0 - 12.5 * i / 6 for i in range(7)]]
    b.add('hammocks', S.beam(ham, 'hammocks low', None, 0.46, 0.42, tall=False), None, 'canvas', swatch=white, mirror=True, far=[S.beam(ham[::3], 'hammocks far', None, 0.5, 0.5, tall=False)])
    # Boats on the beams over the waist
    def boat(size, at, name, al, ar, inner_=False):
        k = size
        d = S.Lines([(k, [(0.05, 0.0, 0.2), (0.28 * k / 3, 0.12, 0.1), (0.24 * k, 0.45, 0.0), (0.26 * k, 0.95, 0.0)]), (k * 0.45, [(0.05, -0.08), (0.22 * k, 0.06), (0.31 * k, 0.42), (0.33 * k, 0.88)]), (-k * 0.35, [(0.05, -0.08), (0.21 * k, 0.06), (0.30 * k, 0.42), (0.32 * k, 0.90)]), (-k, [(0.03, 0.10, 0.0), (0.04, 0.35, 0.12), (0.05, 0.70, 0.26), (0.07, 1.15, 0.36)])])
        t = craft.join([S.grid(d, name, al, ar), S.grid(d, name, al, ar, side=-1)], name)
        t.data.transform(Matrix.Translation(at))
        return t
    for name, size, at in (('longboat', 3.9, (-0.95, -3.2, spar(-3) + 0.42)), ('cutter', 3.1, (1.35, -3.0, spar(-3) + 0.46))):
        b.add(name, boat(size, at, name, 8, 3), None, swatch=b.pine, both=True, far=[boat(size, at, name, 3, 2)])
        for dy in (-1.4, 0, 1.4): b.add('thwart', S.box((at[0], at[1] + dy * size / 3.9, at[2] + 0.72), (size * 0.56, 0.28, 0.07), 'thwart', tall=False), None, swatch=b.pine)
    for y in (-7.0, -4.2, -1.4, 1.2): b.timber('beam', [(-4.6, y, spar(y) + 0.05), (4.6, y, spar(y) + 0.05)], 0.34, 0.30, low=1)
    # Quarterdeck guns on their carriages, wheel, binnacle, capstan, belfry, galley funnel
    carriage = S.box((-0.25, 0, -0.34), (1.25, 0.62, 0.42), 'carriage', tall=False)
    short = S.spar((-0.95, 0, 0), (0.95, 0, 0), (0.20, 0.17, 0.13, 0.16), 'short gun', None, 6)
    decks = [(y, spar(y) + 0.66) for y in (8.2, 11.4, 14.6, 17.8, -13.6, -17.0)]
    spots = [Matrix.Translation((inside(y) - 0.15, y, z)) for y, z in decks]
    b.add('carriages', carriage, None, 'paint', swatch=red, places=spots, mirror=True)
    b.add('deck guns', short, None, 'black iron', swatch=iron, places=spots, mirror=True)
    wheel = craft.rope([(0.72 * math.cos(2 * math.pi * i / 20), 0, 0.72 * math.sin(2 * math.pi * i / 20)) for i in range(20)], 0.05, 'wheel', None, closed=True)
    rim = [S.beam([Vector((0.78 * math.cos(2 * math.pi * i / 10), 0, 0.78 * math.sin(2 * math.pi * i / 10))) for i in range(10)], 'rim', None, 0.12, 0.12, [Vector((math.cos(2 * math.pi * i / 10), 0, math.sin(2 * math.pi * i / 10))) for i in range(10)], closed=True, tall=False)]
    rim += [S.beam([(-0.98 * math.cos(a), 0, -0.98 * math.sin(a)), (0.98 * math.cos(a), 0, 0.98 * math.sin(a))], 'spoke', None, 0.06, 0.06, (0, 1, 0), tall=False) for a in [math.pi * i / 4 for i in range(4)]]
    bpy.data.objects.remove(wheel)
    few = [Vector((math.cos(math.pi * i / 3), 0, math.sin(math.pi * i / 3))) for i in range(6)]
    b.add('wheel', craft.join(rim, 'wheel low'), None, swatch=b.pine, far=[S.beam([v * 0.84 for v in few], 'wheel far', None, 0.20, 0.16, few, closed=True, tall=False)], places=[Matrix.Translation((0, 13.4, spar(13.4) + 1.25)), Matrix.Translation((0, 12.6, spar(12.6) + 1.25))])
    capstan = craft.lathe([(0.0, 0.0), (0.72, 0.0), (0.50, 0.25), (0.46, 0.85), (0.80, 1.0), (0.80, 1.25), (0.0, 1.3)], 'capstan', None, steps=10)
    b.add('capstan', capstan, None, swatch=b.oak, places=[spun(7.2, 0, spar(7.2))], far=None)
    b.add('galley funnel', S.box((0, -14.6, spar(-14.6) + 0.55), (0.55, 0.55, 1.2), 'funnel', tall=False), None, 'black iron', swatch=iron)
    for x in (-0.55, 0.55): b.add('belfry', S.box((x, -9.6, spar(-9.6) + 0.95), (0.16, 0.16, 1.9), 'belfry', tall=False), None, swatch=b.pine)

    # --- Masts in three parts, tops, yards, sails
    ladders = {}
    plain = S.canvas('canvas of frigates', (0.93, 0.89, 0.78), 1.15, 0.20)
    def reefed(name, bands): return S.canvas(name, (0.93, 0.89, 0.78), 1.15, 0.20, reefs=bands)
    brace = 14  # degrees that all yards are turned, as with a wind over the quarter
    wind = (0.06, -1, 0.10)
    rigs = (  # name, bone, place, heights of the three caps, then (height of the yard, head, foot, depth) of course, topsail, topgallant, royal
        ('main', 'belly', 2.6, (18.76, 31.2, 44.41), ((16.32, 21.5, 22.5, 10.2), (27.42, 15.5, 20.5, 10.4), (35.86, 10.8, 15.0, 7.8), (41.19, 7.4, 10.4, 4.9)), 0.46),
        ('fore', 'belly2', -14.2, (17.65, 28.98, 40.74), ((15.43, 19.5, 20.0, 8.9), (25.42, 14.0, 18.6, 9.4), (33.08, 9.8, 13.6, 7.0), (37.86, 6.8, 9.4, 4.3)), 0.42),
        ('mizzen', 'belly3', 14.8, (15.66, 24.76, 33.86), (None, (21.87, 10.4, 14.0, 7.8), (28.53, 7.2, 10.0, 6.0), None), 0.32))
    for name, bone, y, caps, sails, r in rigs:
        rake = 0.02 * (1 if name != 'fore' else 0)
        b.spar(name + ' lower mast', (0, y, 3.0), (0, y + rake * caps[0], caps[0]), (r, r * 0.95, r * 0.75), sides=8)
        b.spar(name + ' topmast', (0, y - 0.35 + rake * (caps[0] - 2.2), caps[0] - 2.2), (0, y - 0.3 + rake * caps[1], caps[1]), (r * 0.62, r * 0.45), sides=6)
        b.spar(name + ' topgallant mast', (0, y - 0.6 + rake * (caps[1] - 1.6), caps[1] - 1.6), (0, y - 0.5 + rake * caps[2], caps[2]), (r * 0.36, r * 0.18), sides=5)
        top = S.sheet(lambda yy: 1.0, lambda x, yy: 0.0, 'top', (1.1, -1.1), 1, 1)
        platform = S.box((0, y - 0.25, caps[0] - 2.1), (r * 9.5, r * 6.2, 0.20), name + ' top', tall=False)
        bpy.data.objects.remove(top)
        b.add(name + ' top', platform, None, swatch=b.oak, far=1.0)
        cells = ((9, 6), (8, 6), (7, 4), (6, 3))
        for k, sail in enumerate(sails):
            if not sail: continue
            z, head, foot, deep = sail
            label = f"{name} {('course', 'topsail', 'topgallant', 'royal')[k]}"
            look = reefed(f'canvas with {"two" if k == 0 else "three"} reefs', (1.3, 2.5) if k == 0 else (1.2, 2.3, 3.4)) if k < 2 else plain
            # The nation's colour: one broad band down the middle of the largest topsail
            cloth, ends = b.square(label, bone, y + rake * z, z, head, foot, deep, look, brace=brace, ahead=(0.80, 0.92, 0.95, 0.86)[k], r=(0.30, 0.24, 0.17, 0.12)[k] * (r / 0.46), low=cells[k], far=((4, 2), (4, 2), (3, 2), (2, 2))[k], full=0.085, wind=wind, larger=0.72,
                                   back=0.35, furls=False)  # four on one bone
            for s, e in ((1, ends[0]), (-1, ends[1])):
                b.rope(e, (s * 0.5, y + 6.0, max(7.5, z - 9)) if name != 'mizzen' else ((0.45, 19.3, 15.9) if k < 2 else (0.85, 22.8, 18.3)), 0.05 * thick, 0.015, 3)  # those of the mizzen to its gaff: ahead they would go through its own sails
                if k < 3: b.rope((0, y - 0.3, z + 2.2), e, 0.045 * thick, 0.0)
        if name == 'mizzen': b.spar('crossjack yard', (7.4, y - 1.6, 13.21), (-7.4, y + 1.2, 13.21), (0.12, 0.18, 0.12), sides=5)
        # Channels, shrouds with ratlines, backstays
        n = 7 if name != 'mizzen' else 5
        a, c = y + 0.4, y + (5.4 if name != 'mizzen' else 3.6)
        pa, pc = (Vector((lines.half(t, hood(t) - 0.6) + 0.55, t, hood(t) - 0.75)) for t in (a, c))
        b.timber(name + ' channel', [pa + Vector((-0.25, -0.4, 0)), pc + Vector((-0.25, 0.5, 0))], 0.62, 0.14, low=1, mirror=True, far=1)
        b.shrouds((pa, pc), (0, y, caps[0] - 2.0), n, 0.050 * thick, ratlines=1.25)
        ladders[name] = ((pa, pc), (0, y, caps[0] - 2.0), n)
        b.shrouds(((r * 4.2, y, caps[0] - 2.0), (r * 4.2, y + 1.1, caps[0] - 2.0)), (0, y - 0.3, caps[1] - 1.3), 3, 0.040 * thick, ratlines=1.5)
        for s in (1, -1): b.rope((0, y, caps[1] - 0.5), (s * (pc.x - 0.1), c + 1.2, pc.z), 0.05 * thick, 0.0, tarred=True)
    for a, c in (((0, 2.5, 16.99), (0, -13.4, 11.2)), ((0, 2.4, 30.09), (0, -14.0, 15.66)), ((0, 14.7, 23.65), (0, 2.9, 16.77)), ((0, -14.3, 16.1), (0, -29.2, 12.0)), ((0, -14.5, 27.64), (0, -31.0, 13.0)), ((0, -14.6, 38.86), tuple(boom1)), ((0, 2.3, 42.74), (0, -14.4, 28.2))):
        b.rope(a, c, 0.055 * thick, 0.004, 2, tarred=True)
    # Spanker on its gaff and boom, jibs on their stays
    throat, peak, clew, tack = (0, 15.35, 12.99), (0.9, 23.2, 18.54), (1.3, 25.6, 8.5), (0.1, 15.5, 8.0)
    b.spar('gaff', throat, Vector(peak) + Vector((0.1, 0.9, 0.55)), (0.20, 0.11), sides=5)
    b.spar('boom', (0.1, 15.5, 7.75), (1.35, 26.3, 8.3), (0.22, 0.14), sides=5)
    b.fore_and_aft('spanker', 'belly3', (0, 15.5, 12.77), peak, clew, tack, plain, low=(6, 6), far=(2, 2), wind=(1, -0.45, 0.05), larger=0.72)
    b.staysail('jib', 'belly4', tuple(boom1 + Vector((0, 0.5, 0.1))), (0, -15.3, 31.64), (2.3, -23.0, 12.4), plain, low=(8, 4), far=(3, 1), wind=(1, -0.35, 0), larger=0.72)
    b.staysail('fore topmast staysail', 'belly4', (0, -30.9, 13.0), (0, -20.0, 22.60), (0.8, -21.4, 10.4), plain, low=(6, 4), far=(3, 1), wind=(1, -0.35, 0), larger=0.72)

    # --- People
    d = spar
    helm = (13.72, 1.05, d(13.4), 0)
    b.people('tar', 'steering', [helm], seed=51, people='north', how=dict(side=-1, at=spot_on(helm, (0.69, 13.4, d(13.4) + 1.25 + 0.34), (0.75, 13.4, d(13.4) + 1.25 - 0.14))), holds={'L': 'hull', 'R': 'hull'})
    b.people('sea_officer', 'pointing', [(16.6, -1.6, d(16.6), 24)], seed=52, people='north', made='wool')
    b.people('sea_officer', 'standing', [(15.9, 1.7, d(15.9), -30)], seed=53, people='north')
    b.people('marine', 'standing', [(19.2 - 1.15 * i, 2.5 - 0.02 * i, d(19), -84) for i in range(4)] + [(20.6, -1.4, d(20.6), 180)], seed=54, people='north')
    b.haul('tar', [(9.05 - 1.25 * i, -3.1, d(7), 180) for i in range(4)], [(-0.4, 14.5, 15.5), (-3.05, 10.6, d(10.6) + 0.95)], r=0.07, seed=55, people='north', dress=dict(jacket=(0.55, 0.50, 0.42)))
    b.haul('tar', [(-11.2 + 1.3 * i, 3.1, d(-10), 0) for i in range(3)], [(0.4, -14.0, 16.0), (3.05, -12.5, d(-12.5) + 0.95)], r=0.07, seed=55, people='north', dress=dict(jacket=(0.55, 0.50, 0.42)))
    b.people('tar', 'standing', [(-18.9, 0.7, d(-19), 20), (4.1, 3.2, d(4), -120), (-9.9, -2.9, d(-10), 70)], seed=56, people='north')
    b.people('tar', 'bending', [(8.3, 3.0, d(8), 60), (-13.4, -2.6, d(-13), -70)], seed=57, people='north', dress=dict(jacket=(0.46, 0.13, 0.10), hat=None))
    # Two on their way up the shrouds
    for s_, name, j, aside in ((1, 'main', 2, 0.0), (-1, 'fore', 3, 0.06)):
        (pa, pc), top, n = ladders[name]
        flip = Matrix.Scale(-1, 4, (1, 0, 0)) if s_ < 0 else Matrix.Identity(4)
        two = [flip @ pa.lerp(pc, i / (n - 1)) for i in (j, j + 1)]
        b.climb('tar', two, flip @ Vector(top), 1 - 0.34 / (two[0] - two[1]).length, 58, aside, people='north', dress=dict(jacket=(0.62, 0.58, 0.48)))
    b.people('tar', 'pointing', [(-13.5, 0.9, 15.65, 30)], seed=59, people='north')
    b.rigging()
    b.add('ensign staff', S.spar((0, 23.4, 7.6), (0, 24.9, 13.2), (0.12, 0.08), 'staff', None, 4), None, swatch=b.pine, far=1.0)
    flags = [('hull', (0, 24.9, 13.0), (0, 4.6, 0), (0, 0, -2.95)), ('hull', (0, 3.0, 44.8), (0, 6.5, 0), (0, 0, -1.1))]

    def actions(rig):
        a = Act(rig, 'attack', 0.9)
        a.key(0, **b.slack(0.85))
        # The game throws the guns back when each of them goes off (UnitModel.recoil), from 0.5 on. She shudders and leans a little.
        a.key(0.50, hull=(0, 0, 0), sway=(0, 0, 0))
        a.key(0.64, hull=(0, 0, -0.10, 0.3, 0, -1.8), sway=(0.16, 0, 0))
        a.key(0.78, hull=(0, 0, 0.04, -0.2, 0, 0.9), sway=(-0.08, 0, 0))
        a.key(0.9, hull=(0, 0, 0), sway=(0, 0, 0), **b.slack(0.85))
        return {'idle': adrift(rig, 6.0, b, roll=1.5, pitch=0.5, lift=0.10), 'walk': under_way(rig, b, 3.0, 0.9, 0.9), 'attack': a.done(), 'hit': struck(rig, b, 1.2), 'die': lost(rig, b, 44), 'slack': asleep(rig, b)}
    return Ship('Frigate', b.pieces, b.bones, actions, 3.05, flags, picture=768, hull_of=65.0)

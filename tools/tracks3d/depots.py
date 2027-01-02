"""The five stations, modelled in Blender in the metres of the game (drawn at 1.35 by it). Sources and pictures: docs/ios-port/Continuity.md.

The ground they have: 22 m along the track, from the street at y = -5.1 to the platform's edge at y = 5.91. The track's middle is at 8.1."""
from joinery import *

DEPOTS = {}


def depot(name):
    def keep(make):
        make.sculpted = True
        DEPOTS[name] = make
        return make
    return keep


def yard(w, y0, y1, material="setts", seed=1, x=0.0):
    """What people arrive on: laid stone, darker where carts turn, ragged at its rim"""
    n, m = L(24, 7, 1), L(10, 2, 1)
    rows = []
    for k in range(m + 1):
        y = y0 + (y1 - y0) * k / m
        rows.append([Vector((x + w * (i / n - 0.5) * (1.0 + (0.04 * math.sin(k * 5 + seed) if L.fine else 0)), y - (0.14 * (1 + math.sin(i * 2.4 + seed)) if k == 0 and L.fine else 0), 0.06)) for i in range(n + 1)])
    top = grid(rows, look(material), "yard", smooth=False)
    if L.fine: modify(top, "SOLIDIFY", thickness=0.4, offset=-1, use_rim=True, use_rim_only=True); settle(top)
    return [paint(top, lambda p, n: 0.96 + 0.16 * speckle(p, 1.5, seed))]


def people(*places_):
    from timber import M, person
    out = []
    for i, (x, y, turn) in enumerate(places_): out += person(x, y, turn, wool=[look("iron"), look("maroon"), look("leather"), look("blue"), look("cream paint")][i % 5], z=DECK if y > 1.6 else 0.06)
    return slight(out)


def _along_curve(wall, coping, floor, line="white paint", tactile=None):
    """A piece of the platform in front of a station on a curve, of the same make. Five of them, a little turned each, lie side by side. The track is at y > 0"""
    def make():
        rnd, w, edge = random.Random(5), 4.62, 1.87
        out = [paint(box((w, 3.5, DECK + 1.1), (0, 0, -1.2), look(wall)), lambda p, n: 0.62 + 0.25 * max(0, p.z / DECK))]
        out.append(paint(grid([[Vector((w * (i / 3 - 0.5), y, DECK)) for i in range(4)] for y in (-1.75, 0, edge - 0.6)], look(floor), "slabs", smooth=False), lambda p, n: 1.0 + 0.10 * speckle(p, 0.9, 4)))
        n = 4 if L.fine else 1
        for i in range(n):
            x = w * ((i + 0.5) / n - 0.5)
            out.append(toned(box((w / n - 0.03, 0.62, 0.16), (x, edge - 0.31, DECK - 0.13), look(coping), 0.03 if L.high else 0), rnd.uniform(0.9, 1.06)))
            if line: out.append(toned(box((w / n - 0.02, 0.13, 0.022), (x, edge - 0.16, DECK + 0.02), look(line)), rnd.uniform(0.75, 1.0)))
        if tactile and L.fine: out.append(box((w, 0.34, 0.02), (0, edge - 0.82, DECK + 0.005), look(tactile)))
        return out
    make.sculpted = False
    return make


DEPOTS.update({"platform": _along_curve("blue brick", "dressed", "ash"), "Mediterranean/platform": _along_curve("travertine", "pale dressed", "pale flags"), "EastAsia/platform": _along_curve("granite", "grey dressed", "slab"),
               "NearEast/platform": _along_curve("jerusalem", "pale dressed", "sand flags"), "platform@6": _along_curve("concrete", "concrete", "plates", None, "yellow")})


@depot("halt")
def steam():
    """England about 1870, as the Great Eastern and the Midland built: red brick with bands and quoins of Portland stone, two cross gables with fretted boards, a waiting room between
    them, tall chimneys, and along the platform a canopy on cast iron with a sawn valance"""
    brick, stone = "brick", "dressed"
    out = yard(17.5, -5.1, -2.2) + platform(floor="ash")
    arch = lambda **k: window(0.95, 1.45, "round", sill=stone, trim=stone, keystone=True, panes=(2, 2), **k)
    flat = lambda w=0.85, h=1.35, **k: window(w, h, "flat", sill=stone, trim=stone, panes=(2, 2), **k)
    # The middle: booking hall, one floor
    out += walled(7.4, 4.4, -0.6, 4.3, (0.3, -0.7, 0), brick, [(0, -2.3, 1.0, 0.95, 1.45, "round", arch(seed=1)), (0, 2.3, 1.0, 0.95, 1.45, "round", arch(seed=2)), (0, 0, 0.12, 1.45, 2.15, "round", door(1.45, 2.15, "round", "maroon", trim=stone)),
                  (2, -2.5, DECK + 0.75, 0.95, 1.25, "round", window(0.95, 1.25, "round", sill=stone, trim=stone)), (2, 2.5, DECK + 0.75, 0.95, 1.25, "round", window(0.95, 1.25, "round", sill=stone, trim=stone)), (2, 0, DECK, 1.35, 1.75, "round", door(1.35, 1.75, "round", "green paint", trim=stone, step=None))], paints=worn(5, 3, soot=0.10))
    out += band(7.4, 4.4, 0.42, (0.3, -0.7, 0), stone, 0.13, 0.09) + band(7.4, 4.4, 3.50, (0.3, -0.7, 0), stone, 0.20, 0.14) + dentils(7.3, -2.97, 3.36, 20, brick, x=0.3, size=(0.15, 0.14, 0.14)) + dentils(7.3, 1.57, 3.36, 20, brick, x=0.3, size=(0.15, 0.14, 0.14))
    out += pitched(7.4, 4.4, 3.70, 2.05, (0.3, -0.7, 0), seed=3, boards=None, ends=0.9)
    # Two wings across it. The station master lives on the two floors of the left one
    for s, w, d, h, rise in ((-1, 4.0, 5.3, 5.5, 2.7), (1, 3.5, 5.0, 3.9, 2.35)):
        at = (-5.3 if s < 0 else 5.6, -0.75, 0)
        front = [(0, 0, 0.85, 1.5, 1.45, "flat", window(1.5, 1.45, "flat", sill=stone, trim=stone, panes=(3, 2), seed=5 + s))]
        if s < 0: front += [(0, x, 3.35, 0.72, 1.25, "round", window(0.72, 1.25, "round", sill=stone, trim=stone, panes=(1, 2), seed=8, hood=None)) for x in (-0.55, 0.55)]
        side = [(1 if s > 0 else 3, x, 1.0, 0.85, 1.35, "flat", flat(seed=9 + k)) for k, x in enumerate((-1.1, 1.1))]
        if s < 0: side += [(3, x, 3.55, 0.8, 1.2, "flat", flat(0.8, 1.2, seed=12 + k)) for k, x in enumerate((-1.1, 1.1))]
        back = [(2, 0.7, DECK + 0.7, 0.9, 1.2, "flat", flat(0.9, 1.2, seed=15)), (2, -0.8, DECK, 0.95, 2.0, "flat", door(0.95, 2.0, "flat", "green paint", trim=stone, step=None))]
        out += walled(w, d, -0.6, h + 0.6, at, brick, front + side + back, paints=worn(h, 5 + s, soot=0.10))
        out += quoins(w, d, 0.5, h - 0.65, at, stone, seed=3 + s) + band(w, d, 0.42, at, stone, 0.13, 0.09) + band(w, d, h - 0.16, at, stone, 0.18, 0.12)
        if s < 0: out += band(w, d, 2.95, at, stone, 0.16, 0.08)
        out += pitched(d, w, h, rise, at, 90, wall=brick, fretted=True, finials="iron", seed=5 + s, ends=0.38)
    out += _roundels(((-5.3, -0.75, 5.3, 5.5, 2.7), (5.6, -0.75, 5.0, 3.9, 2.35)))
    out += chimney(-3.55, -0.4, 5.6, 9.1, brick, stone, 3, (1.15, 0.52)) + chimney(-6.9, 0.6, 5.2, 8.7, brick, stone, 2) + chimney(2.3, -0.7, 5.3, 7.4, brick, stone, 2) + chimney(6.9, -0.9, 4.0, 7.2, brick, stone, 2)
    out += downpipe(-3.22, -3.0, 0, 3.55) + downpipe(3.78, -3.0, 0, 3.55) + downpipe(-7.38, 1.85, 0, 5.4)
    # The porch for cabs, on two iron columns
    if L.fine:
        porch = box((2.7, 1.5, 0.10), (0.3, -3.65, 2.95), look("lead"), 0.02)
        out += [porch] + place(valance(2.7, 0, 3.02, drop=0.36, pitch=0.27), (0.3, -4.40, 0))
        for s in (-1, 1): out += iron_column(0.3 + s * 1.15, -4.25, 0.05, 2.9, r=0.06, brackets=(90,), reach=0.7, drop=0.7)
    out += _canopy(15.4, 1.60, 5.25, 3.95, (-6.6, -2.2, 2.2, 6.6))
    out += clock((-1.1, 4.3, 3.15), 0.34, 90) + clock((-1.0, 4.3, 3.15), 0.34, -90)
    if L.fine: out.append(ribbon([(0, 0), (0, 0.5)], 0.06, 0.06, look("iron"))); move(out[-1], (-1.05, 4.3, 3.45))
    out += lamp(-8.5, 3.9) + lamp(8.5, 3.9) + name_board(-8.0, 2.35, w=2.0) + bench(1.9, 2.2) + bench(-2.4, 2.2) + posters(4.5, 1.80, DECK + 0.75, 180) + posters(-2.9, 1.52, DECK + 0.8, 180, ("blue", "red"))
    out += trolley(5.6, 3.7, turn=12) + churn(7.3, 2.3) + churn(7.65, 2.45) + churn(7.45, 2.75) + tub(-7.4, 3.0) + tub(8.3, 2.2) + tub(-1.3, -3.2, 0.06) + tub(1.9, -3.2, 0.06)
    out += railing([(-9.1, 1.75), (-7.6, 1.75)], DECK) + railing([(7.6, 1.75), (9.1, 1.75)], DECK)
    return out + people((-4.4, 4.2, 150), (-3.7, 4.4, 200), (0.9, 3.8, 170), (3.4, 4.6, 20), (-1.9, -4.3, 30))


def _roundels(gables):
    """A round light high up in each gable, front and back"""
    if not L.fine: return []
    out, n = [], L(18, 9, 5)
    circle = [(-math.cos(2 * math.pi * i / n) * 0.26, math.sin(2 * math.pi * i / n) * 0.26) for i in range(n + 1)]
    for x, y, d, h, rise in gables:
        for t, s in ((0, -1), (180, 1)): out += place(flat_ring(circle, 0.15, "dressed") + [sheet(circle[:-1], -0.012, look("glass"))], (x, y + s * d / 2, h + rise * 0.34), t)
    return out


def _canopy(length, near, far, h, posts, metal="green paint", cover="lead", light="pale glass", edge="cream paint", row=None):
    """Flat ridge of glass over the platform between two strips of lead, on trusses that the columns carry"""
    out, row = [], row or (far - 1.0)
    mid = (near + far) / 2
    fall = 0.30
    a, b, c, e = near, near + (far - near) * 0.30, far - (far - near) * 0.30, far
    levels = (h + fall, h + fall + 0.22, h + fall * 0.8 + 0.10, h)
    for (y0, z0), (y1, z1), m in (((a, levels[0]), (b, levels[1]), cover), ((b, levels[1]), (c, levels[2]), light), ((c, levels[2]), (e, levels[3]), cover)):
        k = L(8, 4, 1)
        g = grid([[Vector((length * (i / k - 0.5), y0, z0)) for i in range(k + 1)], [Vector((length * (i / k - 0.5), y1, z1)) for i in range(k + 1)]], look(m), "canopy", smooth=False)
        if L.fine: modify(g, "SOLIDIFY", thickness=0.06, offset=-1); settle(g)
        out.append(paint(g, weather(3, 1.0, 0.10)))
    if L.fine:
        n = L(34, 17, 0)
        for i in range(n + 1): x = length * (i / n - 0.5) * 0.995; out.append(pole((x, b, levels[1] + 0.04), (x, c, levels[2] + 0.04), 0.03, look(edge), sides=3, cap=False))
        for y, z in ((b, levels[1]), (c, levels[2])): out.append(box((length, 0.10, 0.07), (0, y, z), look(edge)))
    out += valance(length, far, h + 0.04, edge)
    if L.fine: out += place(valance(far - near - 0.1, 0, h + 0.04, edge), (-length / 2, mid, 0), 90) + place(valance(far - near - 0.1, 0, h + 0.04, edge), (length / 2, mid, 0), 90)
    for x in posts:
        out += iron_column(x, row, DECK, h - DECK, metal, brackets=(0, 90, 180) if L.fine else (0,))
        if L.fine: out.append(box((0.09, far - near, 0.16), (x, mid, h - 0.02), look(metal)))
    return out


@depot("Mediterranean/halt")
def southern():
    """Italy about 1880: ochre stucco on a base of travertine, quoins and string courses, three arches to the street, green shutters, a low roof of barrel tiles on a deep cornice,
    the clock in a raised gable, and an arcade with a terrace along the platform"""
    wall, stone = "stucco", "pale dressed"
    out = yard(17.0, -5.1, -2.4, "pale flags") + platform(wall="travertine", coping="pale dressed", floor="pale flags")
    def upper(s=1): return window(0.80, 1.45, sill=stone, trim=stone, panes=(2, 3), frame="white paint", shutters="shutter", seed=s)
    # Middle: two floors
    at = (0, -0.9, 0)
    out += walled(7.2, 4.9, -0.6, 6.9, at, wall, [(0, x, 0.12, 1.25, 1.95, "round", door(1.25, 1.95, "round", "shutter", trim=stone)) for x in (-2.2, 0, 2.2)] + [(0, x, 3.95, 0.80, 1.45, "square", upper(3 + k)) for k, x in enumerate((-2.2, 0, 2.2))]
                  + [(2, x, DECK, 1.15, 1.75, "round", door(1.15, 1.75, "round", "shutter", trim=stone, step=None)) for x in (-2.2, 0, 2.2)] + [(2, x, 3.95, 0.80, 1.45, "square", upper(7 + k)) for k, x in enumerate((-2.2, 0, 2.2))]
                  + [(s, x, 3.95, 0.80, 1.45, "square", upper(11)) for s in (1, 3) for x in (-1.2, 1.2)], paints=worn(6.3, 6, 1.1))
    out += quoins(7.2, 4.9, 0.55, 5.4, at, stone, (0.52, 0.30, 0.34), 0.36, 4)
    for (w, d, a) in ((7.2, 4.9, at),): out += band(w, d, -0.1, a, stone, 0.62, 0.07) + band(w, d, 3.22, a, stone, 0.20, 0.10) + band(w, d, 5.95, a, stone, 0.12, 0.14) + band(w, d, 6.18, a, stone, 0.16, 0.30)
    out += dentils(7.3, -3.52, 6.04, 22, stone) + dentils(7.3, 1.72, 6.04, 22, stone)
    out += hipped(7.2, 4.9, 6.35, 1.45, at, over=0.42, seed=4, soffit=None, gutter="iron")
    # The raised gable with the clock
    gable_ = block([(-1.35, 0), (-1.35, 0.95), (-1.05, 1.05), (-0.75, 1.45), (0, 1.75), (0.75, 1.45), (1.05, 1.05), (1.35, 0.95), (1.35, 0)], -0.22, 0.22, look(wall), "gable") if L.fine else box((2.4, 0.4, 1.5), (0, 0, 0), look(wall))
    out += place([paint(gable_, lambda p, n: 1.03)], (0, -3.28, 6.30))
    if L.fine:
        out += place([ribbon([(-1.42, 1.0), (-1.05, 1.10), (-0.75, 1.50), (0, 1.82), (0.75, 1.50), (1.05, 1.10), (1.42, 1.0)], 0.14, 0.62, look(stone))], (0, -3.28, 6.30))
        out += place([lathe([(0.10, 0), (0.17, 0.12), (0.06, 0.2), (0.14, 0.42), (0, 0.58)], look(stone), L(16, 7, 4), "urn")], (0, -3.28, 8.14)) + [place([lathe([(0.10, 0), (0.17, 0.12), (0.06, 0.2), (0.14, 0.42), (0, 0.58)], look(stone), L(16, 7, 4), "urn")], (s * 1.25, -3.28, 7.32))[0] for s in (-1, 1)]
    out += clock((0, -3.52, 7.05), 0.46, rim="pale dressed")
    # Two low wings with round windows to the street
    for s in (-1, 1):
        w, a = 3.9, (s * 5.5, -0.55, 0)
        out += walled(w, 4.1, -0.6, 4.1, a, wall, [(0, x, 0.95, 0.90, 1.25, "round", window(0.90, 1.25, "round", sill=stone, trim=stone, shutters=None, seed=20 + s)) for x in (-0.95, 0.95)] + [(2 + s * -1 if s > 0 else 3, x, 0.95, 0.90, 1.25, "round", window(0.90, 1.25, "round", sill=stone, trim=stone, seed=22)) for x in (-1.0, 1.0)]
                      + [(2, 0, DECK, 1.15, 1.70, "round", door(1.15, 1.70, "round", "shutter", trim=stone, step=None))], paints=worn(3.5, 8 + s, 1.1))
        out += quoins(w, 4.1, 0.55, 2.7, a, stone, (0.46, 0.28, 0.32), 0.34, 5 + s) + band(w, 4.1, -0.1, a, stone, 0.62, 0.07) + band(w, 4.1, 3.30, a, stone, 0.22, 0.20)
        out += hipped(w, 4.1, 3.52, 0.95, a, over=0.34, seed=6 + s, soffit=None, gutter=None, short=1.7)
    out += chimney(-2.6, -0.4, 6.8, 8.5, wall, stone, 1, (0.6, 0.6)) + chimney(2.6, -1.4, 6.8, 8.5, wall, stone, 1, (0.6, 0.6)) + chimney(-6.2, -0.6, 4.0, 5.4, wall, stone, 1, (0.55, 0.5))
    # Arcade: seven arches on square piers, a terrace on top with balusters
    n, long, y = 7, 14.4, 4.35
    if L.fine:
        front = box((long, 0.42, 2.75), (0, 0, 0), look(wall))
        bay = long / n
        carve(front, *[move(block(outline(1.42, 1.50, "round", L(18, 8, 4)), -0.6, 0.6, look(stone)), ((i - (n - 1) / 2) * bay, 0, -0.01)) for i in range(n)])
        paint(front, worn(2.8, 9, 0.7))
        part = [front]
        for i in range(n):
            part += place(ring(outline(1.42, 1.50, "round", L(18, 8, 4))[1:-1], 0.20, -0.26, 0.0, [look(stone)], seed=i), ((i - (n - 1) / 2) * bay, 0, 0), 180)
        for i in range(n + 1): part += [box((0.62 if 0 < i < n else 0.40, 0.50, 0.14), (((i - n / 2) * bay) * (0.987 if i in (0, n) else 1), 0, 1.42), look(stone)), box((0.66 if 0 < i < n else 0.44, 0.52, 0.30), (((i - n / 2) * bay) * (0.987 if i in (0, n) else 1), 0, 0), look(stone))]
        out += place(part, (0, y, DECK))
        out += [box((long + 0.3, y - 1.35 + 0.4, 0.18), (0, (y + 1.5) / 2 + 0.1, DECK + 2.72), look(stone), 0.02), box((long - 0.3, y - 1.9, 0.05), (0, (y + 1.5) / 2, DECK + 2.89), look("pale flags"))]
        k = L(72, 30, 0)
        for i in range(k):
            x = long * ((i + 0.5) / k - 0.5)
            out.append(toned(lathe([(0.055, 0), (0.085, 0.16), (0.04, 0.36), (0.06, 0.46)], look(stone), L(10, 4, 3), "baluster", (x, y + 0.08, DECK + 2.90)), 0.9 + 0.2 * (i % 3) / 2))
        out.append(box((long + 0.1, 0.26, 0.12), (0, y + 0.08, DECK + 3.36), look(stone), 0.02))
        for i in range(n + 1): out.append(box((0.34, 0.34, 0.66), ((i - n / 2) * bay * 0.985, y + 0.08, DECK + 2.90), look(stone), 0.02))
    else:
        out += [box((long, 0.5, 1.25), (0, y, DECK + 1.5), look(wall)), box((long, y - 1.4, 0.4), (0, (y + 1.5) / 2, DECK + 2.72), look(stone))] + [box((0.6, 0.5, 1.6), ((i / 7 - 0.5) * (long - 0.6), y, DECK), look(wall)) for i in range(8)]
    out += lamp(-8.6, 3.4, iron="iron") + lamp(8.6, 3.4, iron="iron") + name_board(8.2, 2.2, w=1.7, back="blue", letters="white paint", posts="white paint", high=1.5)
    out += bench(-3.1, 5.0, turn=180) + bench(3.1, 5.0, turn=180) + trolley(-7.9, 4.6, turn=80, body="shutter")
    for x, yy, z in ((-7.9, 2.4, DECK), (-1.1, -3.7, 0.06), (1.1, -3.7, 0.06), (-3.3, -3.7, 0.06), (3.3, -3.7, 0.06)): out += _pot(x, yy, z)
    return out + _umbrella_table(-5.6, -4.1) + people((-0.7, 5.2, 190), (4.9, 5.1, 160), (-6.0, 5.3, 20), (2.2, -4.4, 40), (-4.9, -4.5, 90))


def _pot(x, y, z, size=1.0):
    """Cypress in a clay pot"""
    if not L.fine: return []
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=L(3, 1, 1), radius=0.30)
    bush = paint(from_bmesh(b, "bush", look("leaves"), True), lambda p, n: 0.72 + 0.4 * max(0, n.z))
    return slight(place([lathe([(0.16, 0), (0.25, 0.38), (0.21, 0.38), (0.2, 0.32)], look("ridge clay"), L(16, 7, 4), "pot"), move(bush, (0, 0, 0.95), size=(0.85, 0.85, 2.1))], (x, y, z), 0, size))


def _umbrella_table(x, y):
    if not L.fine: return []
    return slight([lathe([(0.40, 0.72), (0.40, 0.76), (0, 0.76)], look("white paint"), L(20, 8, 5), "table", (x, y, 0.06)), pole((x, y, 0.06), (x, y, 2.3), 0.035, look("white paint"), sides=4, cap=False), lathe([(1.05, 1.95), (0, 2.45)], look("red"), 8, "parasol", (x, y, 0.06), smooth=False)]
                  + [box((0.36, 0.36, 0.46), (x + dx, y + dy, 0.06), look("oak")) for dx, dy in ((0.75, 0.1), (-0.7, 0.2))])


@depot("EastAsia/halt")
def eastern():
    """Japan, 1924, after the old Taisha station: dark timber and white plaster under roofs of black glazed tiles with lime at their ridges, the hall raised in the middle with a small
    gable on its roof, a pavilion at each end with its gable to the street, a porch, lattices before the glass, and a low roof over the platform on wooden posts"""
    timber, white, tile = "bare timber", "white plaster", "grey tile"
    out = yard(17.0, -5.1, -2.6, "slab") + platform(wall="granite", coping="grey dressed", floor="slab")
    def lattice(w, h, n=7, rows=2, s=1):
        if not L.fine: return [box((w, 0.06, h), (0, -0.03, 0), look("dark"))]
        m = L(n * 2, n, 0)
        return [sheet(outline(w, h, "square", 1), 0.18, look("lit" if s % 3 == 0 else "glass"))] + [box((0.05, 0.06, h), (w * ((i + 0.5) / m - 0.5), 0.08, 0), look(timber)) for i in range(m)] + [box((w, 0.07, 0.07), (0, 0.06, h * (k + 1) / (rows + 1)), look(timber)) for k in range(rows)] + [box((w + 0.24, 0.14, 0.14), (0, -0.01, z), look(timber)) for z in (-0.13, h)]
    def framed(w, d, h, at, openings, bays, sides=3):
        """White plaster between posts and beams that stand out from it"""
        part = walled(w, d, -0.6, h + 0.6, at, white, openings, reveal=timber, paints=worn(h, 4, 0.8, strength=0.22))
        part += band(w, d, -0.1, at, "granite", 0.42, 0.16)
        for z, k in ((0.38, 0.16), (h - 1.02, 0.13), (h - 0.24, 0.22)): part += [box((w + 0.12, d + 0.12, k), (at[0], at[1], z), look(timber))] if not L.fine and z > 2 else _frame(w, d, z, k, at, timber) if L.fine else []
        if L.fine:
            for i in range(bays + 1):
                for s in (-1, 1): part.append(box((0.20, 0.14, h - 0.4), (at[0] + w * (i / bays - 0.5) * 0.985, at[1] + s * (d / 2 + 0.01), 0.35), look(timber)))
            for i in range(1, sides):
                for s in (-1, 1): part.append(box((0.14, 0.20, h - 0.4), (at[0] + s * (w / 2 + 0.01), at[1] + d * (i / sides - 0.5), 0.35), look(timber)))
        return part
    hall, h = (0, -0.9, 0), 4.3
    out += framed(6.0, 4.9, h, hall, [(0, 0, 0.14, 1.9, 2.3, "square", _slide(1.9, 2.3, timber))] + [(0, x, 0.95, 1.05, 1.5, "square", lattice(1.05, 1.5, 6, s=k)) for k, x in enumerate((-2.0, 2.0))] + [(2, 0, DECK, 1.9, 1.9, "square", _slide(1.9, 1.9, timber))] + [(2, x, DECK + 0.7, 1.05, 1.1, "square", lattice(1.05, 1.1, 6, s=3)) for x in (-2.0, 2.0)]
                  + [(s, x, 3.42, 1.1, 0.5, "square", lattice(1.1, 0.5, 7, 0, s=1)) for s in (1, 3) for x in (-1.1, 1.1)], 4)
    for s in (-1, 1):
        at = (s * 5.35, -0.55, 0)
        out += framed(4.7, 3.9, 3.05, at, [(0, x, 0.95, 1.10, 1.1, "square", lattice(1.10, 1.1, 6, s=k + (s > 0))) for k, x in enumerate((-1.42, 0.0, 1.42))] + [(1 if s > 0 else 3, x, 0.95, 1.0, 1.1, "square", lattice(1.0, 1.1, 6, s=k)) for k, x in enumerate((-1.1, 1.1))] + [(2, x, DECK + 0.55, 1.10, 1.1, "square", lattice(1.10, 1.1, 6, s=k)) for k, x in enumerate((-1.42, 1.42))] + [(2, 0, DECK, 1.1, 1.75, "square", _slide(1.1, 1.75, timber))], 3)
        out += _irimoya(3.9, 4.7, 3.05, 2.0, at, 90, tile, seed=5 + s, over=0.62)
    out += _irimoya(6.0, 4.9, h, 2.45, hall, 0, tile, seed=9, over=0.90)
    out += pitched(2.3, 2.5, h + 0.62, 1.05, (0, -3.10, 0), 90, tile, ridge="ridge black", wall=white, over=0.28, ends=0.30, boards=timber, gutter=None, seed=8)
    # Porch: a curved gable on two posts before the door
    if L.fine:
        y = -4.55
        for s in (-1, 1): out += [box((0.22, 0.22, 2.75), (s * 1.45, y, 0.06), look(timber), 0.02), box((0.42, 0.42, 0.22), (s * 1.45, y, 0), look("granite"), 0.03), pole((s * 1.45, y, 2.72), (s * 1.45, -3.3, 2.95), 0.10, look(timber), sides=4)]
        out.append(box((3.5, 0.18, 0.24), (0, y, 2.66), look(timber), 0.02))
        n = L(20, 8, 2)
        curve = [(x, 3.05 + 0.85 * (0.5 + 0.5 * math.cos(math.pi * x / 2.1)) + 0.10 * abs(x / 2.1) ** 4) for x in [2.1 * (2 * i / n - 1) for i in range(n + 1)]]
        roof = grid([[Vector((x, yy, z)) for x, z in curve] for yy in (y - 0.45, -3.2)], look(tile), "porch", smooth=True)
        if roof.data.polygons[0].normal.z < 0: roof.data.flip_normals()
        modify(roof, "SOLIDIFY", thickness=0.14, offset=-1); settle(roof); roof.data.set_sharp_from_angle(angle=math.radians(40)); out.append(paint(roof, weather(4)))
        out += place([ribbon([(x, z - 0.22) for x, z in curve], 0.20, 0.07, look(timber))], (0, y - 0.38, 0)) + [pole((0, y - 0.5, 3.98), (0, -3.0, 3.98), 0.12, look("ridge black"), sides=L(8, 5, 3))]
        out += [sheet([(x, z - 0.3) for x, z in curve[1:-1]], y - 0.02, look(white))] + [box((0.16, 0.10, 0.85), (0, y - 0.05, 2.85), look(timber))]
    out += clock((0, -4.27, h + 0.98), 0.30) if L.fine else []
    # Roof over the platform: posts with braces, a shallow slope of tiles
    y0, y1, length = 1.35, 5.20, 15.8
    roof = slab([(length / 2, y1, 3.35), (-length / 2, y1, 3.35), (-length / 2, y0, 3.98), (length / 2, y0, 3.98)], tile, 0.14, 7)
    out += roof
    for i in range(7 if L.fine else 4):
        x = (i / (6 if L.fine else 3) - 0.5) * (length - 1.0)
        out.append(box((0.19, 0.19, 2.45), (x, 4.45, DECK), look(timber)) if L.fine else pole((x, 4.45, DECK), (x, 4.45, 3.35), 0.12, look(timber), sides=3, cap=False))
        if L.fine:
            out += [box((0.34, 0.34, 0.16), (x, 4.45, DECK), look("granite")), pole((x, 1.5, 3.66), (x, 5.1, 3.12), 0.08, look(timber), sides=4)]
            for s in (-1, 1): out.append(pole((x, 4.45, 2.55), (x + s * 0.72, 4.45, 3.22), 0.055, look(timber), sides=4, cap=False))
    if L.fine:
        out += [box((length - 0.4, 0.16, 0.20), (0, 4.45, 3.18), look(timber)), pole((-length / 2, y1 + 0.02, 3.30), (length / 2, y1 + 0.02, 3.30), 0.06, look("iron"), sides=4)]
        k = L(60, 26, 0)
        out += slight([pole((length * ((i + 0.5) / k - 0.5), 4.3, 3.36), (length * ((i + 0.5) / k - 0.5), y1 - 0.02, 3.21), 0.035, look(timber), sides=3, cap=False) for i in range(k)])
    out += bench(-2.5, 2.1, slats="bare timber") + bench(2.6, 2.1, slats="bare timber") + name_board(-7.9, 3.0, w=1.8, back="white paint", letters="black", posts="bare timber", high=1.3) + trolley(6.4, 3.0, turn=8, body="oak")
    out += _lantern(-8.6, 4.4) + _lantern(8.6, 4.4) + _stone_lantern(-3.1, -4.2) + _stone_lantern(3.1, -4.2) + _pine(6.9, -3.7) + _pine(-7.2, -3.8, 4)
    return out + people((-4.4, 4.9, 180), (0.6, 3.6, 150), (4.0, 5.0, 200), (-0.9, -4.9, 20))


def _slide(w, h, timber):
    """Sliding doors of glass between thin bars"""
    if not L.fine: return [box((w, 0.06, h), (0, -0.03, 0), look("dark"))]
    out = [sheet(outline(w, h, "square", 1), 0.20, look("glass"))]
    for i in range(5): out.append(box((0.07, 0.07, h), (w * (i / 4 - 0.5) * 0.96, 0.13, 0), look(timber)))
    return out + [box((w, 0.06, k), (0, 0.13, z), look(timber)) for z, k in ((0, 0.55), (h * 0.62, 0.06), (h * 0.82, 0.06))] + [box((w + 0.3, 0.16, 0.18), (0, 0, h), look(timber))]


def _frame(w, d, z, k, at, material):
    """Beams on all four sides, standing out from a wall"""
    return [box((w + 0.16, 0.12, k), (at[0], at[1] + s * d / 2, z), look(material)) for s in (-1, 1)] + [box((0.12, d + 0.16, k), (at[0] + s * w / 2, at[1], z), look(material)) for s in (-1, 1)]


def _irimoya(w, d, eave, rise, at, turn, tile, seed=1, over=0.75, name=False):
    """Hip and gable: a skirt on all four sides, and out of it a gabled roof whose ends stand upright, with boards and a hanging ornament. Ridge along x"""
    cut, a, b = 0.46, w / 2 + over, d / 2 + over
    z0, top = eave - 0.30, eave + rise
    zc = z0 + (top - z0) * 0.40
    ga, gb = w / 2 - 0.05, b * (1 - cut)
    out = []
    n, m = L(8, 3, 1), L(12, 6, 1)
    curl, belly = 0.26, 0.10
    for s in (-1, 1):       # eaves along x
        rows = []
        for i in range(n + 1):
            t = i / n
            rows.append([Vector((s * -q * (a + (ga - a) * t), s * (b + (gb - b) * t), z0 + (zc - z0) * (t - belly * math.sin(math.pi * t)) + curl * (1 - t) ** 2 * abs(q) ** 3)) for q in [-1 + 2 * k / m for k in range(m + 1)]])
        out.append(grid(rows, look(tile), "skirt"))
        rows = []
        for i in range(n + 1):
            t = i / n
            rows.append([Vector((s * (a + (ga - a) * t), s * q * (b + (gb - b) * t), z0 + (zc - z0) * (t - belly * math.sin(math.pi * t)) + curl * (1 - t) ** 2 * abs(q) ** 3)) for q in [-1 + 2 * k / m for k in range(m + 1)]])
        out.append(grid(rows, look(tile), "skirt"))
        reach = ga + 0.42
        rows = [[Vector((s * -q * reach, s * gb * 1.06 * (1 - t), zc - 0.05 + (top - zc + 0.05) * (t - 0.06 * math.sin(math.pi * t)) + 0.10 * abs(q) ** 3 * (1 - t))) for q in [-1 + 2 * k / m for k in range(m + 1)]] for t in [i / n for i in range(n + 1)]]
        out.append(grid(rows, look(tile), "upper slope"))
    for g in out:
        if g.data.polygons[0].normal.z < 0: g.data.flip_normals()
        if L.fine: modify(g, "SOLIDIFY", thickness=0.15, offset=-1, use_rim=True, use_rim_only=True); settle(g); g.data.set_sharp_from_angle(angle=math.radians(38))
        paint(g, weather(seed))
    for s in (-1, 1):
        x = s * (ga + 0.02)
        out.append(face([(x, -s * gb, zc - 0.1), (x, s * gb, zc - 0.1), (x, 0, top - 0.12)], look("white plaster")))
        if L.fine:
            xx = s * (ga + 0.36)
            for q in (-1, 1):
                board = grid([[Vector((xx, q * gb * 1.06, zc - 0.36)), Vector((xx, q * gb * 0.5, (zc + top) / 2 - 0.42)), Vector((xx, 0, top - 0.30))], [Vector((xx, q * gb * 1.06, zc - 0.10)), Vector((xx, q * gb * 0.5, (zc + top) / 2 - 0.14)), Vector((xx, 0, top - 0.02))]], look("bare timber"), "bargeboard", smooth=False)
                modify(board, "SOLIDIFY", thickness=0.08, offset=0); settle(board); out.append(board)
            out.append(move(block([(-0.16, 0), (-0.20, 0.25), (0, 0.45), (0.20, 0.25), (0.16, 0), (0, -0.22)], -0.05, 0.05, look("bare timber"), "gegyo"), (xx + s * 0.05, 0, top - 0.72), 90))
            k = L(8, 4, 0)
            out += [box((0.05, 0.07, (top - zc) * (1 - abs(2 * (i + 0.5) / k - 1)) * 0.86), (x + s * 0.03, gb * (2 * (i + 0.5) / k - 1), zc - 0.05), look("bare timber")) for i in range(k)]
    # Ridges: courses of flat tiles under a round one, demon tiles at the ends
    reach = ga + 0.5
    if L.fine: out.append(box((2 * reach, 0.34, 0.07), (0, 0, top - 0.02), look("white paint")))
    out.append(box((2 * reach, 0.30, 0.25), (0, 0, top + 0.04), look("ridge black")) if L.fine else pole((-reach, 0, top), (reach, 0, top), 0.16, look("ridge black"), sides=3))
    if L.fine:
        out.append(pole((-reach, 0, top + 0.32), (reach, 0, top + 0.32), 0.12, look("ridge black"), sides=L(10, 6, 3)))
        for s in (-1, 1):
            out.append(move(block([(-0.28, -0.12), (-0.32, 0.25), (-0.16, 0.50), (0, 0.72), (0.16, 0.50), (0.32, 0.25), (0.28, -0.12)], -0.08, 0.08, look("ridge black"), "onigawara"), (s * (reach + 0.04), 0, top - 0.02), 90))
            for q in (-1, 1):
                line = [Vector((s * (a + (ga - a) * t), q * (b + (gb - b) * t), z0 + (zc - z0) * (t - belly * math.sin(math.pi * t)) + curl * (1 - t) ** 2 + 0.07)) for t in [i / n for i in range(n + 1)]]
                out += [pole(p, r, 0.11, look("ridge black"), sides=L(8, 5, 3), cap=i == 0) for i, (p, r) in enumerate(zip(line, line[1:]))]
                out.append(pole((s * (reach - 0.12), q * gb * 1.04, zc + 0.08), (s * (reach - 0.12), 0, top + 0.04), 0.10, look("ridge black"), sides=L(8, 5, 3)))
        out.append(box((2 * a - 0.5, 2 * b - 0.5, 0.10), (0, 0, z0 - 0.06), look("bare timber")))
        k = L(40, 16, 0)
        ends = [pole((a * 0.96 * (2 * (i + 0.5) / k - 1), s * (b - 0.6), z0 + 0.06), (a * 0.96 * (2 * (i + 0.5) / k - 1), s * (b - 0.06), z0 - 0.08), 0.045, look("white paint"), sides=3) for i in range(k) for s in (-1, 1)]
        out += slight(ends)
    return place(out, at, turn)


def _lantern(x, y):
    """Paper lantern on a wooden post with a small roof"""
    if not L.fine: return [pole((x, y, DECK), (x, y, DECK + 2.6), 0.07, look("bare timber"), sides=3)]
    return slight([box((0.14, 0.14, 2.3), (x, y, DECK), look("bare timber")), box((0.36, 0.36, 0.50), (x, y, DECK + 2.3), look("lit")), box((0.44, 0.44, 0.05), (x, y, DECK + 2.27), look("bare timber")), lathe([(0.42, 2.80), (0.1, 3.05), (0, 3.06)], look("ridge black"), 4, "roof", (x, y, DECK), smooth=False)])


def _stone_lantern(x, y):
    if not L.fine: return []
    return slight([lathe([(0.30, 0), (0.30, 0.12), (0.13, 0.20), (0.11, 0.85), (0.28, 0.98), (0.28, 1.06), (0.17, 1.07), (0.17, 1.38), (0.38, 1.42), (0.14, 1.66), (0.10, 1.74), (0, 1.86)], look("granite"), L(16, 6, 4), "stone lantern", (x, y, 0.05), smooth=False)])


def _pine(x, y, seed=1):
    """Clipped into clouds"""
    if not L.fine: return []
    out = [pole((x, y, 0), (x + 0.35, y, 1.5), 0.08, look("oak"), 0.05, sides=5, bend=0.3, cap=False)]
    for dx, dz, r in ((0.35, 1.75, 0.55), (-0.25, 1.15, 0.45), (0.7, 1.1, 0.38)):
        b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=L(3, 1, 1), radius=r)
        out.append(move(paint(from_bmesh(b, "cloud", look("leaves"), True), lambda p, n: 0.62 + 0.45 * max(0, n.z)), (x + dx, y, dz), size=(1, 0.85, 0.5)))
    return slight(out)


@depot("NearEast/halt")
def oriental():
    """Istanbul and Damascus, 1890 to 1913: a hall in courses of brick and pale stone with a tall pointed portal, a rose window and a square dome of lead between two clock towers with
    lanterns; wings in red plaster with corners of brick and stone in turn, pointed windows with stones of two colours and round lights over them, a band of blue tiles, battlements"""
    pale, dark, stone = "jerusalem", "basalt", "pale dressed"
    trims = (stone, "red dressed")
    out = yard(17.0, -5.1, -2.7, "sand flags") + platform(wall="jerusalem", coping=stone, floor="sand flags")
    win = lambda s=1, w=0.85, h=1.30: window(w, h, "pointed", frame="bare timber", sill=stone, trim=stone, trims=trims, panes=(2, 2), seed=s)
    for s in (-1, 1):
        at, w, d, h = (s * 5.35, -0.55, 0), 4.9, 4.1, 3.85
        holes = [(0, x, 0.85, 0.85, 1.30, "pointed", win(k + 2)) for k, x in enumerate((-1.45, 0, 1.45))] + [(1 if s > 0 else 3, x, 0.85, 0.85, 1.30, "pointed", win(k + 5)) for k, x in enumerate((-1.0, 1.0))] + [(2, x, DECK + 0.5, 0.85, 1.05, "pointed", win(8, h=1.05)) for x in (-1.5, 1.5)] + [(2, 0, DECK, 1.1, 1.65, "pointed", door(1.1, 1.65, "pointed", "blue", trim=stone, trims=trims, frame="bare timber", step=None))]
        out += walled(w, d, -0.6, h + 0.6, at, "rose paint", holes, paints=worn(h, 4 + s, 1.0), reveal=stone)
        out += quoins(w, d, 0.46, h - 0.90, at, stone, (0.50, 0.50, 0.3), 0.29, 3, other="old brick")
        if L.fine:
            n = L(16, 8, 4)
            circle = [(-math.cos(2 * math.pi * i / n) * 0.17, math.sin(2 * math.pi * i / n) * 0.17) for i in range(n + 1)]
            for turn, xs, y in ((0, (-1.45, 0, 1.45), -d / 2), (90 * s, (-1.0, 1.0), -w / 2)):
                for x in xs: out += place(place(flat_ring(circle, 0.11, stone) + [sheet(circle[:-1], -0.012, look("glass"))], (x, y, 3.05)), at, turn)
        out += band(w, d, -0.1, at, dark, 0.55, 0.08) + band(w, d, h - 0.42, at, "turquoise", 0.22, 0.03) + band(w, d, h - 0.20, at, stone, 0.12, 0.10) + band(w, d, h - 0.05, at, stone, 0.16, 0.20)
        out += [toned(box((w - 0.5, d - 0.5, 0.06), (at[0], at[1], h + 0.14), look("flat")), 0.95)] + _crenels(w, d, h + 0.10, at, stone)
    hall, w, d, h = (0, -0.85, 0), 5.0, 5.2, 5.3
    out += _coursed(w, d, h, hall, pale, "old brick", [(0, 0, 0.12, 1.7, 2.0, "pointed", door(1.7, 2.0, "pointed", "maroon", trim=stone, trims=trims, frame="bare timber")), (2, 0, DECK, 1.6, 1.8, "pointed", door(1.6, 1.8, "pointed", "maroon", trim=stone, trims=trims, frame="bare timber", step=None))], 7)
    out += band(w, d, -0.1, hall, dark, 0.55, 0.08) + band(w, d, h - 0.06, hall, stone, 0.20, 0.20) + dentils(w, -0.85 - d / 2 - 0.10, h - 0.20, 16, stone) + _crenels(w, d, h + 0.14, hall, stone, 0.46)
    # Rose windows over the doors, coloured glass in them
    for turn, y in ((0, -0.85 - d / 2), (180, -0.85 + d / 2)):
        n = L(24, 12, 6)
        circle = [(-math.cos(2 * math.pi * i / n) * 0.52, math.sin(2 * math.pi * i / n) * 0.52) for i in range(n + 1)]
        rose = [sheet(circle[:-1], -0.02, look("glass"))]
        if L.fine:
            rose += flat_ring(circle, 0.20, stone, "red dressed")
            for i in range(6): a = math.pi * i / 3; rose.append(sheet([(math.cos(a) * 0.32 + math.cos(2 * math.pi * k / 6) * 0.12, math.sin(a) * 0.32 + math.sin(2 * math.pi * k / 6) * 0.12) for k in range(6)][::-1], -0.035, look(("red", "yellow", "blue")[i % 3])))
        out += place(rose, (0, y, 4.15), turn)
    # Square dome of lead, its ribs at the corners, a railing of iron around its flat top
    rows, n, a, high = [], L(12, 5, 2), 2.15, 2.1
    for i in range(n + 1):
        t = math.pi / 2 * (i / n) * 0.80
        rows.append((a * math.cos(t) ** 0.9, high * math.sin(t) / math.sin(math.pi * 0.40)))
    for k in range(4):
        g = grid([[Vector((u * r, -r, z)) for u in (-1, -0.5, 0, 0.5, 1)] for r, z in rows], look("lead"), "dome", smooth=True)
        if L.fine: g.data.set_sharp_from_angle(angle=math.radians(50))
        out += place([paint(g, weather(k, 1.0, 0.16))], (0, -0.85, h + 0.12), 90 * k)
        if L.fine: out += place([pole((-r0, -r0, z0 + 0.02), (-r1, -r1, z1 + 0.02), 0.09, look("ridge grey"), sides=L(8, 4, 3), cap=False) for (r0, z0), (r1, z1) in zip(rows, rows[1:])], (0, -0.85, h + 0.12), 90 * k)
    r = rows[-1][0]
    out += [box((2 * r + 0.3, 2 * r + 0.3, 0.14), (0, -0.85, h + 0.10 + high), look("ridge grey"), 0.02)]
    if L.fine:
        for k in range(4): out += place([box((2 * r + 0.2, 0.05, 0.05), (0, -r - 0.05, 0.42), look("iron"))] + [pole((u * (r + 0.05), -r - 0.05, 0), (u * (r + 0.05), -r - 0.05, 0.55), 0.03, look("iron"), sides=3, cap=False) for u in (-1, -0.33, 0.33)], (0, -0.85, h + 0.2 + high), 90 * k)
        out += [pole((0, -0.85, h + high), (0, -0.85, h + high + 2.3), 0.045, look("white paint"), 0.02, sides=4)]
        from timber import M
        flag = grid([[Vector((0.03 + 1.15 * i / 3, 0.07 * math.sin(i * 2.1), -0.62 * q)) for i in range(4)] for q in (0, 1)], look("red"), "flag")
        modify(flag, "SOLIDIFY", thickness=0.03); settle(flag); out += slight(place([flag], (0, -0.85, h + high + 2.25)))
    # Clock towers at both front corners of the hall, open lanterns on them
    for s in (-1, 1):
        x, y, tw, th = s * 2.55, -3.05, 1.40, 6.2
        t = (x, y, 0)
        holes = [(0, 0, 1.6, 0.42, 1.0, "pointed", window(0.42, 1.0, "pointed", sill=None, trim=stone, trims=trims, panes=(1, 1), frame="bare timber"))]
        out += _coursed(tw, tw, th, t, pale, "old brick", holes, 11 + s)
        out += band(tw, tw, -0.1, t, dark, 0.55, 0.08) + band(tw, tw, 3.55, t, stone, 0.14, 0.09) + band(tw, tw, 5.35, t, stone, 0.14, 0.09) + band(tw, tw, th - 0.05, t, stone, 0.20, 0.20)
        for k in ((0, 90, -90) if L.fine else (0,)): out += place(clock((0, -tw / 2 - 0.02, 4.55), 0.44, rim=stone), t, k)
        z = th + 0.15
        if L.fine:
            for i in range(6): a = math.pi * (i + 0.5) / 3; out.append(box((0.17, 0.17, 1.0), (x + math.cos(a) * 0.50, y + math.sin(a) * 0.50, z), look(stone), turn=math.degrees(a)))
            out += [lathe([(0.34, 0), (0.34, 1.0)], look("dark"), 6, "inside", (x, y, z), smooth=False), lathe([(0.66, 0.98), (0.70, 1.02), (0.70, 1.14), (0.62, 1.16)], look(stone), L(24, 12, 5), "ring", (x, y, z), smooth=False)]
        else: out += [lathe([(0.58, 0), (0.62, 1.1)], look(stone), 5, "lantern", (x, y, z), smooth=False)]
        out += [lathe([(0.62, 1.14), (0.60, 1.38), (0.44, 1.70), (0.20, 1.92), (0, 2.0)], look("lead"), L(24, 10, 5), "cap", (x, y, z))]
        if L.fine: out += [lathe([(0.05, 1.96), (0.09, 2.08), (0.02, 2.18), (0.012, 2.75), (0, 2.76)], look("gilt"), L(10, 5, 3), "finial", (x, y, z))]
    out += _canopy(15.0, 1.45, 5.20, 3.75, (-6.4, -2.15, 2.15, 6.4), "cream paint", "lead", "pale glass", "cream paint")
    out += lamp(-8.5, 3.9, iron="white paint") + lamp(8.5, 3.9, iron="white paint") + name_board(8.1, 2.3, w=1.8, back="blue", letters="white paint", posts="white paint") + bench(-3.0, 2.2) + bench(3.0, 2.2) + trolley(-5.6, 3.6, turn=-10, body="oak")
    from timber import jar
    out += [_as(o, "ridge clay") for x, y, k in ((7.5, 2.4, 0.8), (7.95, 2.7, 0.6)) for o in (jar(x, y, k, DECK) if L.fine else [])]
    for x in (-6.7, 6.7): out += _date_palm(x, -4.0, 4.4, int(x))
    return out + people((-4.2, 4.5, 160), (0.8, 4.0, 190), (4.6, 4.5, 20), (-1.0, -4.9, 10), (1.5, -4.6, 60))


def _as(thing, name):
    thing.data.materials.clear(); thing.data.materials.append(look(name))
    return thing


def _date_palm(x, y, h, seed):
    from masonry import palm
    parts = palm(x, y, h, abs(seed))
    for o in parts: _as(o, "oak" if o.name.startswith("pole") else "leaves")
    return slight(parts)


def _coursed(w, d, h, at, pale, dark, openings, seed=1, course=0.58):
    """Courses in two stones in turn, as masons of Damascus and Cairo lay them. Cut out of one block, so that both run around the openings"""
    out = walled(w, d, -0.6, h + 0.6, at, pale, openings, paints=worn(h, seed, 1.0))
    if not L.fine: return out
    body = out[0]
    b = bmesh.new(); b.from_mesh(body.data)
    levels, z = [], 0.62
    while z < h - 0.45: levels += [z, z + course * 0.44]; z += course
    for z in levels: bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1))
    body.data.materials.append(look(dark))
    k = len(body.data.materials) - 1
    for f in b.faces:
        m = f.calc_center_median().z
        if abs(f.normal.z) < 0.2 and any(lo < m < hi for lo, hi in zip(levels[::2], levels[1::2])): f.material_index = k
    b.to_mesh(body.data); b.free()
    return out


def _crenels(w, d, z, at, material, size=0.50):
    """Stepped battlements on all four sides"""
    out = []
    for turn, long, deep in ((0, w, d), (90, d, w), (180, w, d), (270, d, w)):
        if not L.fine: out += place([box((long + 0.2, 0.26, 0.42), (0, -deep / 2 - 0.02, z), look(material))], at, turn); continue
        n = max(3, int((long + 0.3) / (size * 1.75)))
        part = [box((long + 0.3, 0.28, 0.16), (0, -deep / 2 - 0.02, z), look(material))]
        b = bmesh.new()
        for i in range(n):
            x, y = (long + 0.3 - size) * (i / (n - 1) - 0.5), -deep / 2 - 0.02
            shape = [(-size / 2, 0), (-size / 2, 0.22), (-size / 4, 0.22), (-size / 4, 0.40), (size / 4, 0.40), (size / 4, 0.22), (size / 2, 0.22), (size / 2, 0)]
            f = [b.verts.new((x + p, y - 0.12, z + 0.16 + q)) for p, q in shape]
            g = [b.verts.new((x + p, y + 0.12, z + 0.16 + q)) for p, q in shape]
            b.faces.new(f); b.faces.new(g[::-1])
            for k in range(len(shape) - 1): b.faces.new((f[k], g[k], g[k + 1], f[k + 1]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        part.append(from_bmesh(b, "crenels", look(material)))
        out += place(part, at, turn)
    return out


@depot("halt@6")
def modern():
    """The high-speed age: ribs of white steel that spring from behind the hall and reach over the platform, glass between them, a glazed hall with a stair and a lift under it, sawtooth
    screens, signs in blue"""
    white, glass = "white steel", "glass"
    out = yard(17.5, -5.1, -2.9, "plates") + platform(18.2, "concrete", "concrete", "plates", None, "yellow", back=0.2)
    # The hall: glass from floor to roof behind slender mullions, a core of concrete with the lift
    w, d, h, y = 13.0, 3.6, 3.5, -0.9
    out += [box((w + 0.7, d + 0.7, 0.34), (0, y, -0.15), look("concrete"), 0.03)]
    if L.fine:
        inside = box((w - 0.6, d - 0.6, 0.06), (0, y, 0.18), look("plates")); out.append(inside)
        n = L(26, 13, 1)
        for side, yy in ((0, y - d / 2), (180, y + d / 2)):
            for i in range(n):
                x0, x1 = w * (i / n - 0.5) + 0.03, w * ((i + 1) / n - 0.5) - 0.03
                for z0, z1 in ((0.22, 2.35), (2.45, h)):
                    p = sheet([(x0, z0), (x0, z1), (x1, z1), (x1, z0)], 0, look("lit" if (i * 5 + (z0 > 1)) % 11 == 0 else glass))
                    out += place([toned(p, 0.85 + 0.35 * ((i * 37 + int(z0 * 10)) % 10) / 10)], (0, yy, 0), side)
        for side, xx in ((90, w / 2), (-90, -w / 2)):
            for i in range(4):
                x0, x1 = d * (i / 4 - 0.5) + 0.03, d * ((i + 1) / 4 - 0.5) - 0.03
                out += place([sheet([(x0, 0.22), (x0, h), (x1, h), (x1, 0.22)], 0, look(glass))], (xx, y, 0), side)
        for i in range(n + 1):
            x = w * (i / n - 0.5)
            for s in (-1, 1): out.append(box((0.07, 0.16, h - 0.2), (x, y + s * (d / 2 + 0.04), 0.2), look(white)))
        for z in (0.16, 2.36, h - 0.02): out += _frame(w, d, z, 0.10, (0, y, 0), white)
        # Sliding doors with a blade of a canopy over each
        for x in (-3.0, 3.0): out += [box((1.9, 0.30, 2.15), (x, y - d / 2 - 0.05, 0.16), look("steel")), sheet_at(x, y - d / 2 - 0.21, 0.24, 1.66, 1.98), box((0.05, 0.05, 1.98), (x, y - d / 2 - 0.23, 0.24), look(white)), box((2.6, 1.2, 0.09), (x, y - d / 2 - 0.55, 2.36), look(white), 0.02)]
    else: out.append(box((w, d, h), (0, y, 0), look(glass)))
    out += [box((w + 1.0, d + 0.9, 0.24), (0, y, h + 0.02), look(white), 0.04), toned(box((w + 0.4, d + 0.3, 0.06), (0, y, h + 0.25), look("concrete")), 0.95)]
    if L.fine:
        # Cells for the sun on the roof, and what moves the air
        for i in range(6): out.append(move(box((1.45, 1.05, 0.05), (0, 0, 0), look("blue")), (-4.6 + i * 1.65, y - 0.45, h + 0.48), tilt=(18, 0)))
        out += [box((0.9, 0.7, 0.55), (5.6, y - 0.2, h + 0.3), look("steel"), 0.03)]
    # Tower of the lift with the clock and the sign
    tx = 7.55
    out += [paint(box((1.9, 2.6, 8.3), (tx, y, -0.4), look("concrete"), 0.05), worn(8, 3, 1.5, strength=0.16))]
    if L.fine:
        out += [box((0.9, 0.06, 6.6), (tx, y - 1.31, 0.3), look(glass))] + [box((1.0, 0.10, 0.07), (tx, y - 1.33, 0.3 + i * 1.1), look(white)) for i in range(7)] + [box((2.1, 2.8, 0.14), (tx, y, 7.9), look("grey dressed"), 0.02)]
        out += clock((tx + 0.96, y, 6.9), 0.55, 90, "steel") + clock((tx - 0.96, y, 6.9), 0.55, -90, "steel")
        out += [box((0.10, 1.9, 0.75), (tx + 1.0, y, 5.2), look("blue"))] + _letters(tx + 1.06, y, 5.42, 90, 1.5)
    # Ribs: each one springs from a shoe of concrete in the street, goes over the hall and out over the edge of the platform
    count, length = (13 if L.fine else 5), 15.6
    rib = [(-3.95, 0.1), (-3.75, 2.2), (-3.0, 4.2), (-1.6, 5.65), (0.3, 6.35), (2.4, 6.25), (4.3, 5.55), (5.75, 4.55)]
    def along(t):
        k = t * (len(rib) - 1); i = min(len(rib) - 2, int(k)); f = k - i
        p = [rib[max(0, i - 1)], rib[i], rib[i + 1], rib[min(len(rib) - 1, i + 2)]]
        return tuple(0.5 * (2 * p[1][j] + (p[2][j] - p[0][j]) * f + (2 * p[0][j] - 5 * p[1][j] + 4 * p[2][j] - p[3][j]) * f * f + (3 * p[1][j] - p[0][j] - 3 * p[2][j] + p[3][j]) * f ** 3) for j in (0, 1))
    n = L(28, 11, 4)
    shift = -0.85
    for i in range(count):
        x = length * (i / (count - 1) - 0.5) + shift
        b = bmesh.new()
        rows = []
        for k in range(n + 1):
            t = k / n
            yy, z = along(t); y2, z2 = along(min(1, t + 0.01)); y1, z1 = along(max(0, t - 0.01))
            m = math.hypot(y2 - y1, z2 - z1); ny, nz = -(z2 - z1) / m, (y2 - y1) / m
            deep = 0.16 + 0.34 * math.sin(math.pi * min(1, t * 1.05)) ** 1.0
            rows.append([b.verts.new((x + sx * 0.065, yy + o * ny, z + o * nz)) for sx, o in ((-1, 0.05), (1, 0.05), (1, -deep), (-1, -deep))])
        for r, s in zip(rows, rows[1:]):
            for k in range(4): b.faces.new((r[k], r[(k + 1) % 4], s[(k + 1) % 4], s[k]))
        b.faces.new(rows[-1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        out.append(from_bmesh(b, "rib", look(white)))
        if L.fine: out.append(box((0.42, 0.75, 0.55), (x, -3.95, -0.1), look("concrete"), 0.04))
    # Glass over the ribs, in panes with their joints, and open below the eaves on the street's side
    k0, k1 = 0.30, 0.985
    panes = L(12, 7, 2)
    bays = count - 1
    for i in range(bays):
        x0, x1 = length * (i / bays - 0.5) + shift + 0.07, length * ((i + 1) / bays - 0.5) + shift - 0.07
        for k in range(panes):
            (ya, za), (yb, zb) = along(k0 + (k1 - k0) * (k + 0.03) / panes), along(k0 + (k1 - k0) * (k + 0.97) / panes)
            g = face([(x0, ya, za + 0.07), (x1, ya, za + 0.07), (x1, yb, zb + 0.07), (x0, yb, zb + 0.07)], look("pale glass"), "pane")
            if g.data.polygons[0].normal.z < 0: g.data.flip_normals()
            out.append(toned(g, 0.86 + 0.28 * ((i * 53 + k * 29) % 10) / 10))
            if L.fine:
                under = face([(x0, ya, za + 0.04), (x0, yb, zb + 0.04), (x1, yb, zb + 0.04), (x1, ya, za + 0.04)], look("pale glass"), "under")
                if under.data.polygons[0].normal.z > 0: under.data.flip_normals()
                out.append(under)
    for t in (0.30, 0.5, 0.72, 0.99): yy, z = along(t); out.append(pole((-length / 2 + shift, yy, z), (length / 2 + shift, yy, z), 0.07, look(white), sides=L(8, 4, 3)))
    # Platform: screens, signs on hangers, seats of steel, bins
    if L.fine:
        for x in (-5.2, 2.2): out += [box((2.0, 0.10, 0.50), (x, 4.1, 3.55), look("blue")), pole((x - 0.8, 4.1, 4.0), (x - 0.8, 4.1, 5.5), 0.02, look("steel"), sides=3), pole((x + 0.8, 4.1, 4.0), (x + 0.8, 4.1, 5.5), 0.02, look("steel"), sides=3)] + _letters(x, 4.16, 3.68, 180, 1.5) + _letters(x, 4.04, 3.68, 0, 1.5)
        for x in (-6.6, -2.6, 0.6, 4.6): out += slight([box((1.7, 0.46, 0.05), (x, 2.6, DECK + 0.42), look("steel"), 0.01), box((1.7, 0.05, 0.36), (x, 2.38, DECK + 0.50), look("steel"))] + [box((0.07, 0.36, 0.42), (x + s * 0.6, 2.6, DECK), look("iron")) for s in (-1, 1)])
        for x in (-4.5, 2.5): out.append(slight([lathe([(0.17, 0), (0.17, 0.75), (0.12, 0.8), (0, 0.8)], look("steel"), L(16, 8, 4), "bin", (x, 2.6, DECK))])[0])
        out += slight([box((1.1, 0.34, 1.9), (-8.2, 1.2, DECK), look("red"), 0.03), box((0.8, 0.03, 1.1), (-8.2, 1.38, DECK + 0.6), look("lit"))])
        for s in (-1, 1): out += slight([pole((s * 8.9, 4.3, DECK), (s * 8.9, 4.3, DECK + 3.4), 0.055, look("steel"), sides=L(8, 5, 3)), box((0.24, 1.3, 0.07), (s * 8.9, 4.5, DECK + 3.4), look(white)), box((0.18, 1.1, 0.02), (s * 8.9, 4.55, DECK + 3.38), look("lit"))])
        for i in range(5): out += slight([pole((-6.0 + i * 3.0, -4.75, 0.05), (-6.0 + i * 3.0, -4.75, 0.85), 0.07, look("steel"), sides=L(10, 6, 3))])
    return out + people((-3.6, 4.0, 170), (-0.8, 4.3, 190), (1.4, 3.5, 20), (5.4, 4.4, 180), (-3.2, -4.3, 15), (2.4, -4.4, 200))


def sheet_at(x, y, z, w, h): return move(sheet([(-w / 2, 0), (-w / 2, h), (w / 2, h), (w / 2, 0)], 0, look("glass")), (x, y, z))


def _letters(x, y, z, turn, w):
    """A line of signs in white"""
    rnd, q, out = random.Random(int(x * 10)), -w / 2, []
    while q < w / 2 - 0.1:
        e = rnd.choice((0.07, 0.10, 0.12)); out.append(sheet([(q, 0), (q, 0.24), (q + e, 0.24), (q + e, 0)], 0, look("white paint"))); q += e + (0.045 if rnd.random() < 0.8 else 0.13)
    return slight(place(out, (x, y, z), turn))


def arrays(name, far):
    """As build.py wants them: in units of the game's model, each corner with its material, what is painted on it and its light, baked from the high-poly"""
    import craft
    import export
    import numpy as np
    make, source = DEPOTS[name], None
    craft.reset()
    if not far and getattr(make, "sculpted", False):
        craft.L.at = craft.HIGH
        source = export.joined([t for t in make() if not t.get("slight")], "high")
    craft.L.at = craft.FAR if far else craft.NEAR
    a = export.arrays(export.joined(seen(make()), name), source)
    a["pos"] = a["pos"] / 1.35          # Roads.SCALE
    a["slot"] = np.zeros(len(a["pos"]), np.int32)
    return a


def main():
    """Pictures for working on them: depots.py folder [name ...]; with "high" the one that is baked from, with "far" the simple one"""
    import look as studio
    import craft
    import export
    folder, wanted = sys.argv[1], [a for a in sys.argv[2:] if a not in ("high", "far", "back", "side", "parts")]
    for name, make in DEPOTS.items():
        if wanted and name not in wanted: continue
        craft.reset(); craft.L.at = craft.HIGH if "high" in sys.argv else craft.FAR if "far" in sys.argv else craft.NEAR
        parts = make()
        thing = export.joined(parts if L.high else seen(parts), name.replace("/", "_"))
        thing.data.calc_loop_triangles()
        if "parts" in sys.argv:
            from collections import Counter
            craft.reset(); counts = Counter()
            for o in seen(make()): o.data.calc_loop_triangles(); counts[f"{o.name.split('.')[0]} {o.data.materials[0].name}"] += len(o.data.loop_triangles)
            print(name, sum(counts.values()), counts.most_common(28)); continue
        print(name, len(thing.data.loop_triangles), "triangles", [round(v, 2) for v in (*thing.bound_box[0], *thing.bound_box[6])], flush=True)
        for what, yaw in (("front", 18), ("back", 200), ("side", -60)):
            if what != "front" and what not in sys.argv: continue
            studio.shoot(os.path.join(folder, name.replace("/", "_") + "-" + what + ("-high" if "high" in sys.argv else "") + ".png"), [thing], yaw=yaw, pitch=38, size=(1100, 800), samples=32)


if __name__ == "__main__": main()

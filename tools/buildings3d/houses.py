"""Dwellings. One set of plans, built in the materials and with the roofs of each culture."""
import math
from mesh import Model, Paint, STOREY, FOOT, WALL, ROOF, NATION1, NATION2

STONE = Paint("ashlar", (0.80, 0.77, 0.70))
TIMBER = Paint("planks", (0.50, 0.38, 0.27))
DARK = Paint("planks", (0.16, 0.13, 0.11))


class Style:
    """How a culture builds"""
    def __init__(self, ground, upper, roof, pitch, over, kind="gable", plain="plaster", end=None, storey=STOREY, chimney=None, tree="round", trim=TIMBER, roof_slot=ROOF, wall_slot=WALL, thick=0.004):
        self.thick = thick              # of the roof at its eaves
        self.ground, self.upper = Paint(ground, (1, 1, 1), wall_slot), Paint(upper, (1, 1, 1), wall_slot)
        self.plain = Paint(plain, (1, 1, 1), wall_slot)
        self.roof = Paint(roof, (1, 1, 1), roof_slot)
        self.pitch, self.over, self.kind, self.end, self.storey, self.chimney, self.tree, self.trim = pitch, over, kind, end, storey, chimney, tree, trim


def block(m, s, w, d, floors, x=0.0, z=0.0, y=0.0, ground=True, foot=True, skip=()):
    """Walls of so many storeys; returns their height"""
    with m.at(x, z):
        o = m.ring(w, d)
        for i in range(floors):
            low = y + i * s.storey
            m.walls(o, low, low + s.storey, s.ground if ground and i == 0 else s.upper, below=-FOOT if i == 0 and foot and y == 0 else 0, skip=skip)
    return y + floors * s.storey


def roof(m, s, w, d, y, x=0.0, z=0.0, kind=None, turn=0.0, pitch=None, over=None):
    kind = kind or s.kind
    pitch = pitch or s.pitch
    over = s.over if over is None else over
    small = min(w, d)
    if kind == "gable":
        if d > w: m.gable(d, w, y, w / 2 * pitch, s.roof, s.plain, over, x, z, turn + math.pi / 2, s.thick, end=s.end)
        else: m.gable(w, d, y, d / 2 * pitch, s.roof, s.plain, over, x, z, turn, s.thick, end=s.end)
    elif kind == "hip": m.hip(w, d, y, small / 2 * pitch, s.roof, over, x, z, turn)
    elif kind == "swept": swept(m, s, w, d, y, small / 2 * pitch, over, x, z, turn)
    elif kind == "flat": m.terrace(w, d, y, Paint("flat", (1.02, 1.0, 0.96), WALL), s.plain, 0.012, x, z)
    elif kind == "vault": m.vault(w, d, y, small / 2 * pitch, s.roof, s.plain, x, z, turn, over)


def swept(m, s, w, d, y, rise, over, x=0.0, z=0.0, turn=0.0, gablets=True, roof_paint=None, ends=None):
    """East Asian roof: a shallow skirt with raised corners, a steeper part above it, ridges with ornaments"""
    if d > w: return swept(m, s, d, w, y, rise, over, x, z, turn + math.pi / 2, gablets, roof_paint, ends)
    paint = roof_paint or s.roof
    with m.at(x, z, y, turn):
        hw, hd = w / 2 + over, d / 2 + over
        mw, md, mh = w / 2 * 0.80, d / 2 * 0.52, rise * 0.42
        lift = over * 0.55
        drop = -over * 0.30
        parts = 1 if m.far else 2
        # Skirt: every side in two halves, so that the corners can rise
        corners = [(-hw, hd), (hw, hd), (hw, -hd), (-hw, -hd)]
        inner = [(-mw, md), (mw, md), (mw, -md), (-mw, -md)]
        for i in range(4):
            a, b = corners[i], corners[(i + 1) % 4]
            c, e = inner[(i + 1) % 4], inner[i]
            half = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            top = ((c[0] + e[0]) / 2, (c[1] + e[1]) / 2)
            m.slope((a[0], drop + lift, a[1]), (half[0], drop, half[1]), (top[0], mh, top[1]), (e[0], mh, e[1]), paint, 0.004)
            m.slope((half[0], drop, half[1]), (b[0], drop + lift, b[1]), (c[0], mh, c[1]), (top[0], mh, top[1]), paint, 0.004)
            if m.fine: m.ridge((a[0], drop + lift, a[1]), (e[0], mh, e[1]), paint, 0.0035)
        # Upper part with gable ends
        for t in (1, -1): m.slope((-mw * t, mh, md * t), (mw * t, mh, md * t), (mw * t, rise, 0), (-mw * t, rise, 0), paint, 0)
        wall = ends or s.plain
        for t in (1, -1): m.face([(t * mw * 0.98, mh, t * md), (t * mw * 0.98, mh, -t * md), (t * mw * 0.98, rise, 0)], [(0, 0), (.1, 0), (.05, .6)], wall)
        if m.fine:
            m.ridge((-mw, rise, 0), (mw, rise, 0), paint.shade(0.9), 0.006)
            for t in (1, -1): m.box(0.008, 0.013, 0.007, paint.shade(0.8), t * mw, rise - 0.001, 0)


def chimney(m, s, x, z, y, h=0.03):
    if s.chimney and m.fine:
        m.box(0.012, h, 0.012, s.chimney, x, y, z)
        m.box(0.015, 0.004, 0.015, s.chimney.shade(0.8), x, y + h, z)


def yard(m, s, x, z, turn=0.0):
    """What stands about beside the oldest houses: a stack of wood under the eaves and a few jars"""
    if s.thick < 0.008 or m.far: return
    with m.at(x, z, 0, turn):
        m.box(0.034, 0.016, 0.011, Paint("logs", (0.62, 0.46, 0.32)), -0.012, 0, 0.004, foot=-0.02)
        for i, (jx, jz, h) in enumerate(((0.016, 0.006, 0.016), (0.026, 0.002, 0.013))):
            m.lathe([(h * 0.26, -0.01), (h * 0.46, h * 0.55), (h * 0.24, h)], 5, Paint("plaster", (0.80, 0.50, 0.34)), jx, 0, jz)


# --- plans, front to +z ---

def cottage(m, s):
    """One storey, shed behind, a tree"""
    w, d = 0.115, 0.080
    h = block(m, s, w, d, 1)
    roof(m, s, w, d, h)
    chimney(m, s, w * 0.28, -0.006, h + d / 2 * s.pitch * 0.55)
    if s.kind != "flat": m.lean(0.05, 0.034, 0.030, 0.043, s.roof, s.plain, -0.02, -d / 2 - 0.016, math.pi)
    yard(m, s, -0.030, d / 2 + 0.010)


def house(m, s):
    """Two storeys, a lower wing at the side"""
    w, d = 0.100, 0.092
    h = block(m, s, w, d, 2, -0.018)
    roof(m, s, w, d, h, -0.018)
    chimney(m, s, -0.045, -0.01, h + d / 2 * s.pitch * 0.6)
    w2, d2 = 0.052, 0.070
    low = block(m, s, w2, d2, 1, 0.054, -0.006, skip=(3,))
    roof(m, s, w2, d2, low, 0.054, -0.006, "flat" if s.kind == "flat" else None, over=s.over * 0.6)
    yard(m, s, 0.056, d2 / 2 + 0.004)


def row(m, s):
    """Narrow houses side by side, of different heights"""
    x = -0.085
    for i, (w, floors) in enumerate(((0.052, 2), (0.060, 3), (0.056, 2))):
        d = 0.088 + 0.008 * (i % 2)
        with m.at(x + w / 2, 0):
            h = block(m, s, w, d, floors, y=0)
            roof(m, s, w, d, h, over=s.over * 0.4, kind="gable" if s.kind == "hip" else None)
            chimney(m, s, w * 0.3, 0.02, h + w * 0.25 * s.pitch)
        x += w


def tenement(m, s):
    """Four storeys around the corner of a street, the top one set back"""
    w, d = 0.135, 0.105
    h = block(m, s, w, d, 3)
    if m.fine:  # cornice
        m.box(w + 0.008, 0.004, d + 0.008, s.plain.shade(1.05), y=h - 0.002)
    if s.kind == "flat":
        roof(m, s, w, d, h)
        top = block(m, s, w * 0.52, d * 0.60, 1, -w * 0.18, -d * 0.12, h, ground=False)
        roof(m, s, w * 0.52, d * 0.60, top, -w * 0.18, -d * 0.12)
    else:
        w2 = w * 0.60
        top = block(m, s, w2, d, 1, -(w - w2) / 2, 0, h, ground=False)
        roof(m, s, w2, d, top, -(w - w2) / 2)
        roof(m, s, w - w2, d, h, w2 / 2, over=s.over * 0.8)
        chimney(m, s, -0.03, -0.02, top + 0.01)


def courtyard(m, s):
    """Wings around a yard with a garden, open to the sky"""
    w, d, t = 0.180, 0.150, 0.048
    if s.kind == "flat":
        for x, z, a, b, f in ((0, d / 2 - t / 2, w, t, 1), (0, -d / 2 + t / 2, w, t, 2), (-w / 2 + t / 2, 0, t, d - 2 * t, 1), (w / 2 - t / 2, 0, t, d - 2 * t, 2)):
            roof(m, s, a, b, block(m, s, a, b, f, x, z), x, z)
    else:
        # Roofs fall towards the street and into the yard
        front = block(m, s, w, t, 1, 0, d / 2 - t / 2)
        back = block(m, s, w, t, 2, 0, -d / 2 + t / 2)
        roof(m, s, w, t, front, 0, d / 2 - t / 2)
        roof(m, s, w, t, back, 0, -d / 2 + t / 2)
        for sign in (-1, 1):
            h = block(m, s, t, d - 2 * t, 1, sign * (w / 2 - t / 2), 0)
            m.gable(d - 1.2 * t, t, h, t / 2 * s.pitch, s.roof, s.plain, s.over * 0.8, sign * (w / 2 - t / 2), 0, math.pi / 2, end=0.0)
    m.cover(m.ring(w - 2 * t, d - 2 * t), 0.004, Paint("paving", (0.92, 0.88, 0.80)))
    if m.fine: m.box(0.026, 0.004, 0.018, Paint("pool", (1, 1, 1)), 0.0, 0.003, 0.004)
    m.tree(-0.026, -0.008, 0.075, kind=s.tree)
    if m.fine: m.crown(0.030, 0.002, 0.012, 0.012, 0.018)


def villa(m, s):
    """Larger house with a tower and a portico"""
    w, d = 0.125, 0.085
    h = block(m, s, w, d, 2, 0.02, -0.015)
    roof(m, s, w, d, h, 0.02, -0.015)
    t = 0.048
    top = block(m, s, t, t, 3, -0.058, -0.005)
    roof(m, s, t, t, top, -0.058, -0.005, "flat" if s.kind == "flat" else "swept" if s.kind == "swept" else "hip", over=s.over * 0.9)
    # Porch
    n = 5
    if m.fine: m.colonnade(-0.020, 0.052, 0.076, 0.052, n, 0, 0.034, 0.0035, s.trim.sized(0.6), 5, capital=False)
    m.slope((-0.028, 0.034, 0.060), (0.084, 0.034, 0.060), (0.084, 0.046, 0.0275), (-0.028, 0.046, 0.0275), s.roof if s.kind != "flat" else s.trim, 0.0035)


PLANS = {"cottage": cottage, "house": house, "row": row, "tenement": tenement, "courtyard": courtyard, "villa": villa}

ROMAN = Style("roman_ground", "roman_upper", "tiles", 0.46, 0.010, "gable", tree="cypress")

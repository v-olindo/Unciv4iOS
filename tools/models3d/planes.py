"""Aircraft, helicopters and missiles. They fly at rigs.FLIGHT; coordinates here are relative to the middle of the fuselage, nose towards +z. Lengths about a fifth of the real ones."""
from math import cos, pi, sin
import guns
from figure import NATION1, NATION2, PLAIN, WHOLE, Figure
from geometry import add, ball, box, flat, loft, moved, multiply, plate, ring_points, rotation, scale, skin, translation, tube
from guns import GUNMETAL, IRON
from kit import WHITE
from rigs import FLIGHT, MISSILE, aircraft

GLASS, SILVER = (0.30, 0.42, 0.52), (0.72, 0.74, 0.77)


class Plane:
    def __init__(self, color, props=(), size=0.95, under=None, muzzle=(0, 0, 0.8), **rig):
        up = lambda p: (p[0], p[1] + FLIGHT, p[2])
        self.color, self.under, self.props = color, under or scale(color, 0.85), props
        rig = {k: up(v) if k in ('rotor', 'tail') else v for k, v in rig.items()}
        self.f = Figure(aircraft([up(p) for p in props], up(muzzle), **rig), size)
        self.f.broadside = True
        self.at = translation((0, FLIGHT, 0))
        for dx, dy, dz, r in ((0.0, 0.05, -0.3, 0.13), (0.06, 0.16, -0.55, 0.17), (-0.05, 0.30, -0.85, 0.20)): self.put(ball((dx, dy, dz), r, r, r, 6, 4), (0.17, 0.16, 0.16), bone='smoke')

    def put(self, solid, color, team=PLAIN, bone='plane'): self.f.put(bone, moved(solid, self.at), color, team)

    def body(self, sections, sides=8, color=None): self.put(loft(sections, sides), color or self.color)

    def wing(self, y, root, tip, span, thick=0.035, dihedral=0.0, start=0.0, color=None, team=PLAIN, points=None):
        """[root], [tip]: (leading edge z, trailing edge z). [points]: further (x, lead, trail) between them."""
        rows = [(start, *root)] + list(points or []) + [(span, *tip)]
        for s in (-1, 1):
            for (x0, l0, t0), (x1, l1, t1) in zip(rows, rows[1:]):
                y0, y1 = y + dihedral * x0, y + dihedral * x1
                h0, h1 = thick / 2 * (1 - 0.6 * x0 / span), thick / 2 * (1 - 0.6 * x1 / span)
                m0, m1 = l0 * 0.7 + t0 * 0.3, l1 * 0.7 + t1 * 0.3
                for sign, c in ((1, color or self.color), (-1, self.under)):
                    a, b, m, n, e, d = (s * x0, y0, l0), (s * x1, y1, l1), (s * x0, y0 + sign * h0, m0), (s * x1, y1 + sign * h1, m1), (s * x0, y0, t0), (s * x1, y1, t1)
                    faces = [(a, b, n), (a, n, m), (m, n, d), (m, d, e)]
                    self.put([flat(*(q if (s > 0) == (sign > 0) else q[::-1])) for q in faces], c, team)

    def fin(self, x, y, root, tip, height, lean=0.0, color=None, team=PLAIN, thick=0.022):
        for d in (-thick / 2, thick / 2):
            p = [(x + d, y, root[0]), (x + d, y, root[1]), (x + lean, y + height, tip[1]), (x + lean, y + height, tip[0])]
            q = [flat(p[0], p[1], p[2]), flat(p[0], p[2], p[3])]
            self.put(q if d < 0 else [tuple((c, scale(n, -1)) for c, n in reversed(tri)) for tri in q], color or self.color, team)

    def canopy(self, y, z, w, h, length, frames=True):
        self.put(ball((0, y, z), w, h, length, 8, 4), GLASS)
        if frames:
            for dz in (-0.35, 0.25): self.put(tube((0, y, z + dz * length - 0.006), (0, y, z + dz * length + 0.006), w * 0.98, w * 0.98, 8, h / w, caps=False), scale(self.color, 0.7))

    def propeller(self, i, length=0.20, blades=3, spinner=0.05, disc=True, color=(0.16, 0.16, 0.17), nose=None):
        x, y, z = self.props[i]
        for k in range(blades):
            a = 2 * pi * k / blades
            self.put(moved(plate([(-0.014, 0.0), (0.014, 0.0), (0.022, length * 0.6), (0.010, length), (-0.012, length)], 0.010), multiply(translation((x, y, z)), rotation(0, 0, 360 * k / blades))), color, bone=f'prop{i}')
        self.put(tube((x, y, z - 0.03), (x, y, z + spinner * 1.5), spinner, 0.004, 7), nose or WHITE, PLAIN if nose else NATION1, bone=f'prop{i}')

    def roundels(self, wing=None, side=None, r=0.075):
        """[wing]: (x, y, z) on top of both wings, [side]: (x, y, z) on both sides of the fuselage"""
        for s in (-1, 1):
            for spot, turn in ((wing, (-90, 0, 0)), (side, (0, 90 * s, 0))):
                if not spot: continue
                where = multiply(translation((s * spot[0], spot[1], spot[2])), rotation(*turn))
                self.put([tuple((p, n) for p, n in t) for t in _disc(r, where)], WHITE, NATION1)
                self.put(_disc(r * 0.55, multiply(where, translation((0, 0, 0.004)))), WHITE, NATION2)

    def guns(self, points, size=0.28, smoke=False):
        for x, y, z in points:
            for s in ((-1, 1) if x else (1,)):
                self.put(tube((s * x, y, z - 0.10), (s * x, y, z), 0.010, 0.010, 4), GUNMETAL)
                self.put(tube((s * x, y, z), (s * x, y, z + size), 0.045 * size / 0.28, 0.0, 5), guns.FIRE, bone='flash')

    def bombs(self, points, r=0.045, length=0.22, color=(0.22, 0.24, 0.20)):
        """They fall when the flash comes"""
        for x, y, z in points:
            for bone, dy in (('flash', -0.35),):
                self.put(loft([(y + dy, z - length / 2, 0.004, 0.004), (y + dy, z - length * 0.2, r, r), (y + dy, z + length * 0.25, r, r), (y + dy, z + length / 2, 0.006, 0.006)], 6), color, bone=bone)

    def finish(self): return self.f, WHOLE


def _disc(r, where, count=9):
    ring = ring_points(r, r, count)
    return [moved([flat((0, 0, 0), (*a, 0), (*b, 0))], where)[0] for a, b in zip(ring, ring[1:] + ring[:1])]


# --- Great War

def triplane():
    """Fokker Dr.I pattern: three short wings, rotary engine, all in the nation's colour"""
    p = Plane((0.66, 0.60, 0.44), [(0, 0.02, 0.62)], 1.0, muzzle=(0, 0.14, 0.60))
    p.put(loft([(0.0, 0.58, 0.150, 0.150), (0.0, 0.36, 0.155, 0.155), (0.01, 0.10, 0.12, 0.14), (0.02, -0.30, 0.075, 0.10), (0.03, -0.72, 0.022, 0.05)], 8), WHITE, NATION1)
    p.put(tube((0, 0.0, 0.57), (0, 0.0, 0.60), 0.13, 0.12, 9), IRON)
    for y, span in ((0.34, 0.72), (0.08, 0.66), (-0.14, 0.60)): p.wing(y, (0.42, 0.16), (0.40, 0.18), span, 0.045, color=WHITE, team=NATION1)
    for s in (-1, 1):
        p.put(box((s * 0.52, 0.09, 0.30), 0.016, 0.48, 0.055), (0.55, 0.40, 0.24))
        for dz in (0.0, 0.10): p.put(tube((s * 0.10, 0.10, 0.24 + dz), (s * 0.12, 0.34, 0.26 + dz), 0.011, 0.011, 4), IRON)
        p.put(tube((s * 0.18, -0.36, 0.34), (s * 0.23, -0.36, 0.34), 0.082, 0.082, 9), (0.14, 0.14, 0.14))
        p.put(tube((s * 0.10, -0.12, 0.30), (s * 0.19, -0.35, 0.34), 0.011, 0.011, 4), IRON)
    p.put(tube((-0.20, -0.36, 0.34), (0.20, -0.36, 0.34), 0.012, 0.012, 4), IRON)
    p.wing(0.04, (-0.58, -0.84), (-0.64, -0.82), 0.24, 0.02, color=WHITE, team=NATION1)
    p.fin(0, 0.02, (-0.62, -0.88), (-0.68, -0.86), 0.20, color=WHITE, team=NATION2)
    p.put(ball((0, 0.17, -0.02), 0.052, 0.060, 0.055, 6, 4), (0.42, 0.28, 0.18))
    p.put(box((0.0, 0.10, -0.06), 0.13, 0.05, 0.10), (0.25, 0.18, 0.12))
    for wing in ((0.52, 0.366, 0.29),): p.roundels(wing, (0.085, 0.03, -0.36), 0.075)
    p.propeller(0, 0.26, 2, 0.045, color=(0.50, 0.34, 0.18), nose=IRON)
    p.guns([(0.05, 0.17, 0.50)])
    return p.finish()


def great_war_bomber():
    """Gotha or Handley Page: long biplane wings, two engines between them, open positions"""
    linen = (0.62, 0.58, 0.44)
    p = Plane(linen, [(0.30, 0.10, -0.12), (-0.30, 0.10, -0.12)], 1.02, muzzle=(0, -0.3, 0.1), dive=5)
    p.body([(0.04, 0.78, 0.05, 0.07), (0.03, 0.64, 0.115, 0.135), (0.03, 0.10, 0.120, 0.14), (0.05, -0.50, 0.07, 0.09), (0.06, -0.92, 0.022, 0.04)])
    for y in (-0.08, 0.32): p.wing(y, (0.22, -0.10), (0.16, -0.10), 1.10, 0.035)
    for s in (-1, 1):
        for x in (0.20, 0.55, 0.92):
            for z in (0.16, -0.06): p.put(tube((s * x, -0.08, z), (s * x, 0.32, z), 0.010, 0.010, 4), (0.50, 0.36, 0.22))
        p.put(loft([(0.10, 0.26, 0.04, 0.05), (0.10, 0.14, 0.068, 0.075), (0.10, -0.10, 0.05, 0.055)], 7), scale(linen, 0.7))
        for z in (0.12, -0.02): p.put(tube((s * 0.30, -0.30, z), (s * 0.35, -0.30, z), 0.070, 0.070, 8), (0.14, 0.14, 0.14))
        p.put(tube((s * 0.30, -0.08, 0.04), (s * 0.32, -0.28, 0.05), 0.014, 0.014, 4), IRON)
    p.wing(0.12, (-0.74, -0.98), (-0.78, -0.96), 0.34, 0.02)
    p.fin(0, 0.08, (-0.74, -1.02), (-0.84, -1.00), 0.26, color=WHITE, team=NATION1)
    for z in (0.66, -0.12): p.put(ball((0, 0.20, z), 0.052, 0.060, 0.055, 6, 4), (0.42, 0.28, 0.18))
    p.put(tube((0, 0.20, 0.74), (0.02, 0.24, 0.94), 0.012, 0.010, 4), GUNMETAL)
    p.roundels((0.78, 0.342, 0.03), (0.095, 0.05, -0.36), 0.100)
    for i in (0, 1): p.propeller(i, 0.22, 2, 0.035, color=(0.50, 0.34, 0.18), nose=IRON)
    p.bombs([(-0.05, -0.16, 0.10), (0.05, -0.16, 0.0), (0.0, -0.20, 0.22)])
    return p.finish()


# --- Second World War fighters

def _fighter(color, nose, wing, tail_h=0.24, canopy=(0.145, -0.02, 0.062, 0.075, 0.20), under=None, radial=False, blades=3, guns_at=((0.34, 0.0, 0.34),), band=None, scoop=None, spinner=None, length=0.0):
    """Single-engined monoplane. [nose]: half width at the engine; [wing]: arguments of Plane.wing"""
    p = Plane(color, [(0, 0, 0.84 + length)], 0.98, under, muzzle=(0, 0, 0.5))
    if radial: p.body([(0.0, 0.82 + length, nose * 0.94, nose * 0.94), (0.0, 0.76 + length, nose, nose), (0.0, 0.50, nose, nose * 1.02), (0.02, 0.05, nose * 0.80, nose * 1.02), (0.03, -0.40, nose * 0.52, nose * 0.68), (0.05, -0.88, 0.018, 0.035)])
    else: p.body([(0.0, 0.80 + length, 0.055, 0.060), (0.0, 0.58, nose, nose * 1.12), (0.0, 0.26, nose * 1.10, nose * 1.36), (0.02, -0.08, nose * 1.06, nose * 1.36), (0.03, -0.46, nose * 0.62, nose * 0.82), (0.05, -0.90, 0.018, 0.035)])
    if radial: p.put(tube((0, 0, 0.80 + length), (0, 0, 0.825 + length), nose * 0.76, nose * 0.70, 9), (0.14, 0.14, 0.15))
    p.wing(**wing)
    p.wing(0.05, (-0.66, -0.88), (-0.72, -0.86), 0.30, 0.022)
    p.fin(0, 0.05, (-0.62, -0.92), (-0.76, -0.90), tail_h)
    p.fin(0, 0.05 + tail_h * 0.45, (-0.815, -0.928), (-0.822, -0.915), tail_h * 0.42, color=WHITE, team=NATION1, thick=0.030)
    p.canopy(*canopy)
    if band: p.put(tube((0, 0.036, -0.56), (0, 0.030, -0.44), nose * 0.60, nose * 0.70, 8, 1.28, caps=False), WHITE, NATION2)
    if scoop: p.put(box(*scoop), scale(color, 0.8))
    p.propeller(0, 0.25, blades, 0.060 if not radial else 0.045, nose=spinner)
    p.guns(guns_at)
    return p


def mustang():
    """North American P-51D: bare metal, bubble canopy, belly scoop, invasion stripes in the nation's colour"""
    p = _fighter(SILVER, 0.085, dict(y=-0.05, root=(0.36, -0.06), tip=(0.22, 0.04), span=0.86, dihedral=0.06), canopy=(0.115, 0.0, 0.060, 0.085, 0.20), blades=4, guns_at=((0.30, -0.03, 0.34), (0.37, -0.03, 0.33)),
                 scoop=((0, -0.155, -0.10), 0.10, 0.10, 0.34), band=True)
    for x in (0.46, 0.56): p.put([t for s in (-1, 1) for t in [flat((s * x, 0.004 + 0.06 * (x - 0.4), 0.30), (s * (x + 0.05), 0.007 + 0.06 * (x - 0.4), 0.29), (s * (x + 0.05), 0.0 + 0.06 * (x - 0.4), 0.0)), flat((s * x, 0.004 + 0.06 * (x - 0.4), 0.30), (s * (x + 0.05), 0.0 + 0.06 * (x - 0.4), 0.0), (s * x, 0.0 + 0.06 * (x - 0.4), 0.0))]], WHITE, NATION1)
    p.roundels((0.72, 0.022, 0.12), (0.078, 0.02, -0.34), 0.070)
    return p.finish()


def spitfire():
    """Supermarine Spitfire: elliptical wings, brown and green over sky"""
    green, earth = (0.28, 0.34, 0.24), (0.44, 0.35, 0.24)
    p = _fighter(green, 0.078, dict(y=-0.05, root=(0.34, -0.10), tip=(0.16, 0.08), span=0.88, dihedral=0.09, points=[(0.40, 0.335, -0.085), (0.66, 0.285, -0.02), (0.80, 0.225, 0.04)]), canopy=(0.120, -0.02, 0.055, 0.072, 0.18), under=(0.62, 0.72, 0.72),
                 guns_at=((0.36, -0.02, 0.42),), band=True)
    p.put([t for x0, x1 in ((0.14, 0.34), (0.50, 0.64)) for s in (-1, 1) for t in [flat((s * x0, -0.005 + 0.09 * x0, 0.30), (s * x1, -0.002 + 0.09 * x1, 0.26), (s * (x1 - 0.06), -0.004 + 0.09 * x1, -0.02))]], earth)
    p.roundels((0.60, 0.032, 0.10), (0.072, 0.02, -0.34), 0.082)
    return p.finish()


def messerschmitt():
    """Bf 109G: narrow, square-cut canopy, grey splinter camouflage, yellow nose band replaced by the nation's colour"""
    grey, dark = (0.56, 0.60, 0.64), (0.36, 0.40, 0.44)
    p = _fighter(grey, 0.080, dict(y=-0.06, root=(0.34, -0.04), tip=(0.24, 0.05), span=0.84, dihedral=0.10), canopy=(0.110, -0.03, 0.052, 0.068, 0.17), under=(0.66, 0.74, 0.80), guns_at=((0.0, 0.0, 0.98), (0.0, 0.10, 0.62)), band=True, spinner=(0.12, 0.13, 0.14))
    p.put(tube((0, 0.0, 0.66), (0, 0.0, 0.77), 0.088, 0.070, 8, 1.1, caps=False), WHITE, NATION1)
    p.put([t for x0, x1 in ((0.16, 0.38), (0.52, 0.70)) for s in (-1, 1) for t in [flat((s * x0, -0.012 + 0.10 * x0, 0.30), (s * x1, -0.010 + 0.10 * x1, 0.27), (s * x1, -0.016 + 0.10 * x1, 0.0)), flat((s * x0, -0.012 + 0.10 * x0, 0.30), (s * x1, -0.016 + 0.10 * x1, 0.0), (s * (x0 + 0.08), -0.014 + 0.10 * x0, -0.02))]], dark)
    # Crosses instead of roundels
    for s in (-1, 1):
        for w, l, team, up in ((0.19, 0.065, NATION1, 0.0), (0.065, 0.19, NATION1, 0.0), (0.155, 0.030, NATION2, 0.004), (0.030, 0.155, NATION2, 0.004)):
            p.put(box((s * 0.60, 0.022 + up, 0.13), w, 0.006, l), WHITE, team)
            p.put(box((s * (0.076 + up), 0.02, -0.34), 0.008, w * 0.75, l * 0.75), WHITE, team)
    return p.finish()


def yak():
    """Soviet Yak-9: grey patches, red star reduced to the nation's roundel"""
    p = _fighter((0.42, 0.47, 0.50), 0.080, dict(y=-0.05, root=(0.36, -0.06), tip=(0.18, 0.05), span=0.82, dihedral=0.08, points=[(0.68, 0.25, 0.01)]), canopy=(0.115, -0.03, 0.055, 0.075, 0.20), under=(0.62, 0.74, 0.82), guns_at=((0.0, 0.0, 0.98), (0.04, 0.09, 0.62)), band=True)
    p.roundels((0.58, 0.018, 0.12), (0.076, 0.02, -0.34), 0.076)
    return p.finish()


def zero():
    """Mitsubishi A6M: light grey-green, black cowling, long glasshouse canopy"""
    p = _fighter((0.72, 0.75, 0.68), 0.095, dict(y=-0.05, root=(0.36, -0.08), tip=(0.20, 0.06), span=0.92, dihedral=0.08, points=[(0.76, 0.26, 0.0)]), canopy=(0.118, -0.06, 0.058, 0.082, 0.26), radial=True, guns_at=((0.36, -0.02, 0.36), (0.04, 0.10, 0.60)), band=True, spinner=SILVER)
    p.put(tube((0, 0.0, 0.54), (0, 0.0, 0.79), 0.099, 0.099, 9, caps=False), (0.13, 0.14, 0.17))
    p.roundels((0.66, 0.026, 0.13), (0.082, 0.02, -0.34), 0.092)
    return p.finish()


def dewoitine():
    """D.520: French camouflage, cockpit set far back"""
    p = _fighter((0.40, 0.44, 0.36), 0.080, dict(y=-0.05, root=(0.36, -0.06), tip=(0.20, 0.06), span=0.84, dihedral=0.09), canopy=(0.120, -0.12, 0.055, 0.072, 0.18), under=(0.60, 0.70, 0.78), guns_at=((0.32, -0.02, 0.36), (0.0, 0.0, 0.98)))
    p.put([flat((s * 0.18, 0.0, 0.30), (s * 0.42, 0.020, 0.27), (s * 0.30, 0.004, -0.02)) for s in (-1, 1)], (0.46, 0.33, 0.22))
    p.roundels((0.58, 0.026, 0.12), (0.076, 0.02, -0.38), 0.078)
    return p.finish()


# --- Second World War bombers

def _bomber(color, engines, span, wing, body, tail='single', under=None, turrets=(), size=1.0, prop=0.17, glass_nose=True):
    p = Plane(color, [(s * x, y, z + 0.17) for x, y, z in engines for s in (-1, 1)], size, under, muzzle=(0, -0.3, 0.1), dive=4)
    p.body(body)
    p.wing(**wing)
    for x, y, z in engines:
        for s in (-1, 1):
            p.put(moved(loft([(0, 0.15, 0.052, 0.052), (0, 0.10, 0.068, 0.068), (0, -0.10, 0.060, 0.064), (0, -0.30, 0.012, 0.016)], 7), translation((s * x, y, z))), scale(color, 0.92))
    for i in range(len(engines) * 2): p.propeller(i, prop, 3, 0.030)
    end = body[-1][1]
    if tail == 'single':
        p.wing(0.05, (end + 0.26, end + 0.04), (end + 0.20, end + 0.06), 0.38, 0.022)
        p.fin(0, 0.05, (end + 0.40, end - 0.02), (end + 0.14, end), 0.34)
        p.fin(0, 0.22, (end + 0.11, end - 0.025), (end + 0.10, end - 0.012), 0.13, color=WHITE, team=NATION1, thick=0.032)
    else:
        p.wing(0.08, (end + 0.24, end + 0.04), (end + 0.22, end + 0.05), 0.34, 0.022)
        for s in (-1, 1):
            p.fin(s * 0.34, -0.02, (end + 0.26, end), (end + 0.20, end + 0.02), 0.27)
            p.fin(s * 0.34, 0.09, (end + 0.10, end - 0.01), (end + 0.10, end + 0.0), 0.12, color=WHITE, team=NATION1, thick=0.032)
    for y, z, r in turrets:
        p.put(ball((0, y, z), r, r * 0.8, r, 7, 4), GLASS)
        for dx in (-0.018, 0.018): p.put(tube((dx, y + (0.02 if y > 0 else -0.02), z), (dx, y + (0.05 if y > 0 else -0.05), z - 0.14), 0.007, 0.007, 3), GUNMETAL)
    if glass_nose: p.put(ball((0, body[0][0], body[0][1] - 0.01), body[0][2] * 1.12, body[0][3] * 1.12, 0.075, 7, 4), GLASS)
    p.bombs([(-0.05, -0.12, 0.16), (0.05, -0.12, 0.06), (0.0, -0.18, 0.24), (0.0, -0.24, 0.0)])
    return p


def mitchell():
    """B-25 type medium bomber: two engines, gull wing, twin fins"""
    p = _bomber((0.40, 0.43, 0.30), [(0.30, 0.0, 0.24)], 0.95, dict(y=0.02, root=(0.30, -0.10), tip=(0.18, 0.0), span=0.98, dihedral=0.03), [(-0.02, 0.86, 0.055, 0.055), (0.0, 0.70, 0.085, 0.095), (0.01, 0.20, 0.090, 0.115), (0.03, -0.40, 0.065, 0.085), (0.06, -0.92, 0.020, 0.035)], 'twin', (0.62, 0.66, 0.66), [(0.125, -0.12, 0.055)])
    p.canopy(0.105, 0.52, 0.062, 0.055, 0.12)
    p.roundels((0.70, 0.048, 0.06), (0.086, 0.02, -0.22), 0.085)
    return p.finish()


def b17():
    """Boeing Flying Fortress: four engines, sweeping dorsal fin, turrets everywhere, bare metal"""
    p = _bomber((0.66, 0.68, 0.66), [(0.28, 0.0, 0.32), (0.58, 0.02, 0.26)], 1.1, dict(y=0.0, root=(0.40, -0.08), tip=(0.14, 0.02), span=1.12, dihedral=0.06), [(0.0, 0.92, 0.055, 0.060), (0.0, 0.78, 0.090, 0.095), (0.0, 0.20, 0.098, 0.110), (0.02, -0.50, 0.065, 0.080), (0.06, -1.04, 0.020, 0.035)], 'single', None,
                [(0.135, 0.28, 0.052), (-0.125, -0.22, 0.055), (0.03, -1.03, 0.040)], 1.02)
    p.fin(0, 0.06, (-0.20, -0.72), (-0.70, -0.72), 0.24)
    p.canopy(0.105, 0.48, 0.062, 0.050, 0.12)
    p.roundels((0.86, 0.068, 0.09), (0.090, 0.02, -0.34), 0.095)
    p.put([t for s in (-1, 1) for t in [flat((s * 1.02, 0.074, 0.165), (s * 1.12, 0.080, 0.14), (s * 1.12, 0.078, 0.02)), flat((s * 1.02, 0.074, 0.165), (s * 1.12, 0.078, 0.02), (s * 1.02, 0.072, 0.012))]], WHITE, NATION1)
    return p.finish()


def lancaster():
    """Avro Lancaster: four engines, twin fins, long bomb bay, night black below"""
    p = _bomber((0.30, 0.33, 0.24), [(0.28, 0.0, 0.30), (0.58, 0.03, 0.26)], 1.1, dict(y=0.02, root=(0.34, -0.12), tip=(0.18, 0.0), span=1.12, dihedral=0.05), [(0.0, 0.94, 0.060, 0.065), (0.0, 0.80, 0.085, 0.110), (0.0, 0.10, 0.088, 0.115), (0.02, -0.50, 0.062, 0.085), (0.05, -1.04, 0.030, 0.045)], 'twin', (0.12, 0.12, 0.13),
                [(0.10, 0.88, 0.050), (0.130, -0.30, 0.050), (0.05, -1.06, 0.050)], 1.02)
    p.canopy(0.120, 0.58, 0.060, 0.055, 0.17)
    p.roundels((0.84, 0.080, 0.08), (0.082, 0.02, -0.34), 0.098)
    p.put([flat((s * 0.14, 0.050, 0.30), (s * 0.42, 0.062, 0.26), (s * 0.30, 0.050, -0.08)) for s in (-1, 1)], (0.42, 0.33, 0.22))
    return p.finish()


def heinkel():
    """Heinkel He 111: glazed nose, elliptical wings, splinter green"""
    p = _bomber((0.34, 0.40, 0.32), [(0.32, -0.01, 0.28)], 1.0, dict(y=-0.03, root=(0.38, -0.14), tip=(0.14, 0.06), span=1.02, dihedral=0.05, points=[(0.60, 0.30, -0.10), (0.90, 0.20, 0.0)]), [(0.0, 0.84, 0.060, 0.060), (0.0, 0.66, 0.088, 0.095), (0.0, 0.20, 0.092, 0.105), (0.02, -0.40, 0.060, 0.075), (0.05, -0.94, 0.018, 0.030)], 'single', (0.58, 0.68, 0.76), [(0.115, -0.06, 0.055)])
    p.put(ball((0, 0.02, 0.66), 0.094, 0.098, 0.17, 8, 5), GLASS)
    p.put([t for x0, x1 in ((0.16, 0.44), (0.56, 0.82)) for s in (-1, 1) for t in [flat((s * x0, -0.002 + 0.05 * x0, 0.33), (s * x1, 0.0 + 0.05 * x1, 0.26), (s * x1, -0.006 + 0.05 * x1, -0.06))]], (0.24, 0.29, 0.25))
    for s in (-1, 1):
        for w, l, team, up in ((0.22, 0.075, NATION1, 0.0), (0.075, 0.22, NATION1, 0.0), (0.18, 0.034, NATION2, 0.004), (0.034, 0.18, NATION2, 0.004)): p.put(box((s * 0.72, 0.028 + up, 0.09), w, 0.006, l), WHITE, team)
    return p.finish()

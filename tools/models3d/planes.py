"""Aircraft, helicopters and missiles. They fly at rigs.FLIGHT; coordinates here are relative to the middle of the fuselage, nose towards +z. Lengths about a fifth of the real ones."""
import geometry
from math import cos, pi, sin
import guns
from figure import NATION1, NATION2, PLAIN, WHOLE, Figure
from geometry import Metal, add, ball, box, flat, loft, moved, multiply, plate, ring_points, rotation, scale, skin, smooth, translation, tube
from guns import GUNMETAL, IRON
from kit import WHITE
from rigs import FLIGHT, MISSILE, aircraft

GLASS, SILVER = Metal((0.24, 0.34, 0.42)), Metal((0.72, 0.74, 0.77))


class Plane:
    def __init__(self, color, props=(), size=0.95, under=None, muzzle=(0, 0, 0.8), camo=(), **rig):
        up = lambda p: (p[0], p[1] + FLIGHT, p[2])
        self.color, self.under, self.props = color, under or scale(color, 0.85), props
        self.camo = camo if geometry.LEVEL else ()  # [(colour, [(from, to) across the wing])]
        rig = {k: up(v) if k in ('rotor', 'tail') else v for k, v in rig.items()}
        self.f = Figure(aircraft([up(p) for p in props], up(muzzle), **rig), size)
        self.f.broadside, self.f.painted = True, 5 if geometry.LEVEL else True
        self.panels = []  # of the main wing
        self.stains = None  # height and front end of the soot behind the exhausts
        self.at = translation((0, FLIGHT, 0))
        for dx, dy, dz, r in ((0.0, 0.05, -0.3, 0.13), (0.06, 0.16, -0.55, 0.17), (-0.05, 0.30, -0.85, 0.20)): self.put(ball((dx, dy, dz), r, r, r, 6, 4), (0.17, 0.16, 0.16), bone='smoke')

    def put(self, solid, color, team=PLAIN, bone='plane'):
        if geometry.LEVEL and team != PLAIN and all(n[1] < -0.9 for t in solid for _, n in t): solid = geometry.outward(solid, (0, -9, 0))  # paint is on top
        self.f.put(bone, moved(solid, self.at), color, team)

    def body(self, sections, sides=8, color=None):
        self.sections = sections
        if geometry.LEVEL:
            import real_air
            return real_air.fuselage(self, sections, color or self.color)
        self.put(loft(sections, sides), color or self.color)

    def around(self, z, wide=0.0045, color=None, team=PLAIN, out=0.0015):
        """A seam or a painted band round the fuselage"""
        s = sorted(self.sections, key=lambda e: e[1])
        def at(z):
            for a, b in zip(s, s[1:]):
                if a[1] <= z <= b[1]: return [a[i] + (b[i] - a[i]) * (z - a[1]) / max(b[1] - a[1], 1e-6) for i in (0, 2, 3)]
        a, b = at(z - wide / 2), at(z + wide / 2)
        if not a or not b: return
        rows = [[((w + out) * cos(2 * pi * i / 24), y + (h + out) * sin(2 * pi * i / 24), q) for i in range(24)] for (y, w, h), q in ((a, z - wide / 2), (b, z + wide / 2))]
        self.put(geometry.outward(skin(rows, caps=False), (0, (a[0] + b[0]) / 2, z)), color or scale(self.color, 0.74), team)

    def wing(self, y, root, tip, span, thick=0.035, dihedral=0.0, start=0.0, color=None, team=PLAIN, points=None):
        """[root], [tip]: (leading edge z, trailing edge z). [points]: further (x, lead, trail) between them."""
        rows = [(start, *root)] + list(points or []) + [(span, *tip)]
        is_main = not self.panels
        for s in (-1, 1):
            for (x0, l0, t0), (x1, l1, t1) in zip(rows, rows[1:]):
                y0, y1 = y + dihedral * x0, y + dihedral * x1
                h0, h1 = thick / 2 * (1 - 0.6 * x0 / span), thick / 2 * (1 - 0.6 * x1 / span)
                m0, m1 = l0 * 0.7 + t0 * 0.3, l1 * 0.7 + t1 * 0.3
                if geometry.LEVEL:
                    if is_main and s > 0: self.panels.append(((x0, y0, l0, t0, h0), (x1, y1, l1, t1, h1), self._SECTION))
                    self._panel(s, (x0, y0, l0, t0, h0), (x1, y1, l1, t1, h1), color or self.color, team, x1 == rows[-1][0])
                    continue
                for sign, c in ((1, color or self.color), (-1, self.under)):
                    a, b, m, n, e, d = (s * x0, y0, l0), (s * x1, y1, l1), (s * x0, y0 + sign * h0, m0), (s * x1, y1 + sign * h1, m1), (s * x0, y0, t0), (s * x1, y1, t1)
                    faces = [(a, b, n), (a, n, m), (m, n, d), (m, d, e)]
                    self.put([flat(*(q if (s > 0) == (sign > 0) else q[::-1])) for q in faces], c, team)

    # Height of a wing's surface along its chord, from the leading edge back
    _SECTION = ((0.0, 0.0), (0.03, 0.42), (0.12, 0.82), (0.30, 1.0), (0.55, 0.78), (0.76, 0.45), (1.0, 0.02))

    def _panel(self, s, inner, outer, color, team, is_tip):
        """A piece of wing with a rounded nose, a flap or aileron behind a gap, and lines where sheets of metal meet"""
        import real_air
        def at(end, k, sign, lift=0.0):
            x, y, lead, trail, h = end
            c, t = self._SECTION[k]
            return s * x, y + sign * (h * t * (real_air.root(x) if h > 0.012 else 1) + lift), lead + (trail - lead) * c
        real_air.wing_piece(self, s, inner, outer, color, team, self._SECTION, at)
        if is_tip: self.put(geometry.outward([flat(at(outer, 0, 1), at(outer, k, 1), at(outer, k + 1, 1)) for k in range(1, 6)] + [flat(at(outer, 0, -1), at(outer, k, -1), at(outer, k + 1, -1)) for k in range(1, 6)], (0, outer[1], 0)), color, team)
        dark = scale(color, 0.72)
        def line(a, b, wide=0.0035): self.put([tuple((p, (0, 1, 0)) for p in t) for t in (((a[0], a[1], a[2] - wide), (b[0], b[1], b[2] - wide), (b[0], b[1], b[2] + wide)), ((a[0], a[1], a[2] - wide), (b[0], b[1], b[2] + wide), (a[0], a[1], a[2] + wide)))], dark, team)
        if outer[0] - inner[0] < 0.06: return
        line(at(inner, 5, 1, 0.0015), at(outer, 5, 1, 0.0015), 0.0045)
        line(at(inner, 2, 1, 0.0015), at(outer, 2, 1, 0.0015), 0.0022)
        for q in (0.35, 0.70):
            mid = [tuple(a + (b - a) * q for a, b in zip(inner, outer))][0]
            pts = [at(mid, k, 1, 0.0015) for k in range(1, 7)]
            for a, b in zip(pts, pts[1:]): self.put([tuple((p, (0, 1, 0)) for p in t) for t in (((a[0] - 0.002, *a[1:]), (a[0] + 0.002, *a[1:]), (b[0] + 0.002, *b[1:])), ((a[0] - 0.002, *a[1:]), (b[0] + 0.002, *b[1:]), (b[0] - 0.002, *b[1:])))], dark, team)

    def fin(self, x, y, root, tip, height, lean=0.0, color=None, team=PLAIN, thick=0.022):
        if geometry.LEVEL:
            # A wing on its side: thickest at a third of its chord, with a rudder behind a gap
            c = color or self.color
            def at(up, k, side):
                lead, trail = root[0] + (tip[0] - root[0]) * up, root[1] + (tip[1] - root[1]) * up
                q, t = self._SECTION[k]
                return x + lean * up + side * (thick / 2 * t * (1 - 0.5 * up) + 0.0005), y + height * up, lead + (trail - lead) * q
            for side in (-1, 1):
                rows = [[at(u, k, side) for u in (0, 0.5, 0.93, 1.0)] for k in range(len(self._SECTION))]
                import real_air
                paint = real_air.finish_of(self, c, camouflage=c is self.color)
                if getattr(c, 'material', 0): paint.material = c.material
                real_air.grid(self, rows, paint if team == PLAIN else c, team, middle=(x + lean / 2 - side * 0.2, y + height / 2, (root[0] + root[1]) / 2))
                if height > 0.16:
                    a, b = at(0.04, 5, side), at(0.95, 5, side)
                    self.put(tube((a[0] + side * 0.001, a[1], a[2]), (b[0] + side * 0.001, b[1], b[2]), 0.0022, 0.0022, 3, caps=False), scale(c, 0.45), team)
            self.put([tuple((p, (0, 1, 0)) for p in (at(1, k, -1), at(1, k + 1, -1), at(1, k + 1, 1))) for k in range(6)] + [tuple((p, (0, 1, 0)) for p in (at(1, k, -1), at(1, k + 1, 1), at(1, k, 1))) for k in range(6)], c, team)
            return
        for d in (-thick / 2, thick / 2):
            p = [(x + d, y, root[0]), (x + d, y, root[1]), (x + lean, y + height, tip[1]), (x + lean, y + height, tip[0])]
            q = [flat(p[0], p[1], p[2]), flat(p[0], p[2], p[3])]
            self.put(q if d > 0 else [tuple((c, scale(n, -1)) for c, n in reversed(tri)) for tri in q], color or self.color, team)

    def canopy(self, y, z, w, h, length, frames=True):
        if geometry.LEVEL:
            import real_air
            return real_air.canopy(self, y, z, w, h, length, frames)
        self.put(ball((0, y, z), w, h, length, 8, 4), GLASS)
        if frames:
            for dz in (-0.35, 0.25): self.put(tube((0, y, z + dz * length - 0.006), (0, y, z + dz * length + 0.006), w * 0.98, w * 0.98, 8, h / w, caps=False), scale(self.color, 0.7))

    def propeller(self, i, length=0.20, blades=3, spinner=0.05, disc=True, color=(0.16, 0.16, 0.17), nose=None):
        x, y, z = self.props[i]
        for k in range(blades):
            a = 2 * pi * k / blades
            blade = [(-0.010, 0.0), (0.010, 0.0), (0.017, length * 0.25), (0.024, length * 0.55), (0.019, length * 0.86), (0.008, length), (-0.004, length), (-0.012, length * 0.80), (-0.014, length * 0.45)] if geometry.LEVEL else [(-0.014, 0.0), (0.014, 0.0), (0.022, length * 0.6), (0.010, length), (-0.012, length)]
            self.put(moved(plate(blade, 0.007 if geometry.LEVEL else 0.010), multiply(multiply(translation((x, y, z)), rotation(0, 0, 360 * k / blades)), rotation(0, 22 if geometry.LEVEL else 0, 0))), color, bone=f'prop{i}')
            if geometry.LEVEL: self.put(moved(plate([(-0.012, length * 0.90), (0.017, length * 0.90), (0.008, length + 0.001), (-0.005, length + 0.001)], 0.0085), multiply(multiply(translation((x, y, z)), rotation(0, 0, 360 * k / blades)), rotation(0, 22, 0))), (0.86, 0.70, 0.16), bone=f'prop{i}')
        if geometry.LEVEL:
            import real_air
            return real_air.spinner(self, x, y, z, spinner, nose or WHITE, PLAIN if nose else NATION1, f'prop{i}')
        self.put(tube((x, y, z - 0.03), (x, y, z + spinner * 1.5), spinner, 0.004, 7), nose or WHITE, PLAIN if nose else NATION1, bone=f'prop{i}')

    def roundels(self, wing=None, side=None, r=0.075):
        """[wing]: (x, y, z) on top of both wings, [side]: (x, y, z) on both sides of the fuselage"""
        if geometry.LEVEL and self.panels and hasattr(self, 'sections'):
            import real_air
            return real_air.roundel(self, wing, side, r)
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

def _fighter(color, nose, wing, tail_h=0.24, canopy=(0.145, -0.02, 0.062, 0.075, 0.20), under=None, radial=False, blades=3, guns_at=((0.34, 0.0, 0.34),), band=None, scoop=None, spinner=None, length=0.0, camo=()):
    """Single-engined monoplane. [nose]: half width at the engine; [wing]: arguments of Plane.wing"""
    p = Plane(color, [(0, 0, 0.84 + length)], 0.98, under, muzzle=(0, 0, 0.5), camo=camo)
    p.stains = (0.03, 0.50 if radial else 0.42)
    if radial: p.body([(0.0, 0.82 + length, nose * 0.94, nose * 0.94), (0.0, 0.76 + length, nose, nose), (0.0, 0.50, nose, nose * 1.02), (0.02, 0.05, nose * 0.80, nose * 1.02), (0.03, -0.40, nose * 0.52, nose * 0.68), (0.05, -0.88, 0.018, 0.035)])
    else: p.body([(0.0, 0.80 + length, 0.055, 0.060), (0.0, 0.58, nose, nose * 1.12), (0.0, 0.26, nose * 1.10, nose * 1.36), (0.02, -0.08, nose * 1.06, nose * 1.36), (0.03, -0.46, nose * 0.62, nose * 0.82), (0.05, -0.90, 0.018, 0.035)])
    if radial: p.put(tube((0, 0, 0.80 + length), (0, 0, 0.825 + length), nose * 0.76, nose * 0.70, 9), (0.14, 0.14, 0.15))
    p.wing(**wing)
    p.wing(0.05, (-0.66, -0.88), (-0.72, -0.86), 0.30, 0.022)
    p.fin(0, 0.05, (-0.62, -0.92), (-0.76, -0.90), tail_h)
    p.fin(0, 0.05 + tail_h * 0.45, (-0.815, -0.928), (-0.822, -0.915), tail_h * 0.42, color=WHITE, team=NATION1, thick=0.026 if geometry.LEVEL else 0.030)
    p.canopy(*canopy)
    if band and geometry.LEVEL: p.around(-0.50, 0.085, WHITE, NATION2, 0.0022)
    elif band: p.put(tube((0, 0.036, -0.56), (0, 0.030, -0.44), nose * 0.60, nose * 0.70, 8, 1.28, caps=False), WHITE, NATION2)
    if scoop and geometry.LEVEL:
        # A duct that swells out of the belly, with a dark mouth
        (x, y, z), w, h, l = scoop
        p.put(smooth(loft([(y + h * 0.55, z - l * 0.75, 0.012, 0.006), (y + h * 0.25, z - l * 0.45, w * 0.42, h * 0.38), (y, z, w * 0.52, h * 0.55), (y, z + l * 0.48, w * 0.46, h * 0.50)], 10)), scale(color, 0.94))
        p.put(tube((0, y, z + l * 0.47), (0, y, z + l * 0.485), w * 0.38, w * 0.38, 12, h / w), (0.05, 0.05, 0.05))
    elif scoop: p.put(box(*scoop), scale(color, 0.8))
    if geometry.LEVEL:
        for z in (0.50, 0.24, -0.20, -0.44, -0.64): p.around(z)
        if radial:
            p.around(0.50, 0.014, (0.10, 0.10, 0.10))
            for k in range(9): p.put(tube((nose * 0.30 * cos(2 * pi * k / 9), nose * 0.30 * sin(2 * pi * k / 9), 0.822 + length), (nose * 0.66 * cos(2 * pi * k / 9), nose * 0.66 * sin(2 * pi * k / 9), 0.822 + length), 0.011, 0.013, 7), Metal((0.34, 0.34, 0.35)))
        else:
            for s in (-1, 1):
                for i in range(6): p.put(tube((s * nose * 0.94, 0.034, 0.60 - 0.042 * i), (s * (nose * 0.94 + 0.020), 0.030, 0.582 - 0.042 * i), 0.0085, 0.0080, 7), Metal((0.30, 0.22, 0.17)))
        p.put(tube((0, canopy[0] + canopy[3] * 0.5, canopy[1] - canopy[4] * 1.05), (0, canopy[0] + canopy[3] * 0.5 + 0.075, canopy[1] - canopy[4] * 1.10), 0.0045, 0.0025, 5), scale(color, 0.7))
        p.put(tube((0, canopy[0] + canopy[3] * 0.5 + 0.073, canopy[1] - canopy[4] * 1.10), (0, 0.05 + tail_h * 0.96, -0.80), 0.0009, 0.0009, 3, caps=False), GUNMETAL)
        p.put(tube((0, -0.035, -0.74), (0, -0.070, -0.77), 0.008, 0.007, 6), GUNMETAL)
        p.put(tube((-0.008, -0.075, -0.775), (0.008, -0.075, -0.775), 0.020, 0.020, 10), (0.08, 0.08, 0.08))
    p.propeller(0, 0.25, blades, 0.060 if not radial else 0.045, nose=spinner)
    p.guns(guns_at)
    return p


def mustang():
    """North American P-51D: bare metal, bubble canopy, belly scoop, invasion stripes in the nation's colour"""
    p = _fighter(SILVER, 0.085, dict(y=-0.05, root=(0.36, -0.06), tip=(0.22, 0.04), span=0.86, dihedral=0.06), canopy=(0.115, 0.0, 0.060, 0.085, 0.20), blades=4, guns_at=((0.30, -0.03, 0.34), (0.37, -0.03, 0.33)),
                 scoop=((0, -0.155, -0.10), 0.10, 0.10, 0.34), band=True)
    if geometry.LEVEL:
        import real_air
        for x in (0.44, 0.545): real_air.stripe(p, x, x + 0.05, NATION1)
    else:
      for x in (0.46, 0.56): p.put(geometry.outward([t for s in (-1, 1) for t in [flat((s * x, 0.004 + 0.06 * (x - 0.4), 0.30), (s * (x + 0.05), 0.007 + 0.06 * (x - 0.4), 0.29), (s * (x + 0.05), 0.0 + 0.06 * (x - 0.4), 0.0)), flat((s * x, 0.004 + 0.06 * (x - 0.4), 0.30), (s * (x + 0.05), 0.0 + 0.06 * (x - 0.4), 0.0), (s * x, 0.0 + 0.06 * (x - 0.4), 0.0))]], (0, -9, 0)), WHITE, NATION1)
    p.roundels((0.72, 0.022, 0.12), (0.078, 0.02, -0.34), 0.070)
    return p.finish()


def spitfire():
    """Supermarine Spitfire: elliptical wings, brown and green over sky"""
    green, earth = (0.28, 0.34, 0.24), (0.44, 0.35, 0.24)
    p = _fighter(green, 0.078, dict(y=-0.05, root=(0.34, -0.10), tip=(0.16, 0.08), span=0.88, dihedral=0.09, points=[(0.40, 0.335, -0.085), (0.66, 0.285, -0.02), (0.80, 0.225, 0.04)]), canopy=(0.120, -0.02, 0.055, 0.072, 0.18), under=(0.62, 0.72, 0.72),
                 guns_at=((0.36, -0.02, 0.42),), band=True, camo=((earth, ((0.14, 0.34), (0.52, 0.68))),))
    if not geometry.LEVEL: p.put([t for x0, x1 in ((0.14, 0.34), (0.50, 0.64)) for s in (-1, 1) for t in [flat((s * x0, -0.005 + 0.09 * x0, 0.30), (s * x1, -0.002 + 0.09 * x1, 0.26), (s * (x1 - 0.06), -0.004 + 0.09 * x1, -0.02))]], earth)
    p.roundels((0.60, 0.032, 0.10), (0.072, 0.02, -0.34), 0.082)
    return p.finish()


def messerschmitt():
    """Bf 109G: narrow, square-cut canopy, grey splinter camouflage, yellow nose band replaced by the nation's colour"""
    grey, dark = (0.56, 0.60, 0.64), (0.36, 0.40, 0.44)
    p = _fighter(grey, 0.080, dict(y=-0.06, root=(0.34, -0.04), tip=(0.24, 0.05), span=0.84, dihedral=0.10), canopy=(0.110, -0.03, 0.052, 0.068, 0.17), under=(0.66, 0.74, 0.80), guns_at=((0.0, 0.0, 0.98), (0.0, 0.10, 0.62)), band=True, spinner=(0.12, 0.13, 0.14), camo=((dark, ((0.14, 0.36), (0.50, 0.70))),))
    p.put(tube((0, 0.0, 0.66), (0, 0.0, 0.77), 0.088, 0.070, 8, 1.1, caps=False), WHITE, NATION1)
    if not geometry.LEVEL: p.put([t for x0, x1 in ((0.16, 0.38), (0.52, 0.70)) for s in (-1, 1) for t in [flat((s * x0, -0.012 + 0.10 * x0, 0.30), (s * x1, -0.010 + 0.10 * x1, 0.27), (s * x1, -0.016 + 0.10 * x1, 0.0)), flat((s * x0, -0.012 + 0.10 * x0, 0.30), (s * x1, -0.016 + 0.10 * x1, 0.0), (s * (x0 + 0.08), -0.014 + 0.10 * x0, -0.02))]], dark)
    # Crosses instead of roundels
    for s in (-1, 1):
        for w, l, team, up in ((0.19, 0.065, NATION1, 0.0), (0.065, 0.19, NATION1, 0.0008), (0.155, 0.030, NATION2, 0.003), (0.030, 0.155, NATION2, 0.0038)):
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
    p = _fighter((0.40, 0.44, 0.36), 0.080, dict(y=-0.05, root=(0.36, -0.06), tip=(0.20, 0.06), span=0.84, dihedral=0.09), canopy=(0.120, -0.12, 0.055, 0.072, 0.18), under=(0.60, 0.70, 0.78), guns_at=((0.32, -0.02, 0.36), (0.0, 0.0, 0.98)), camo=(((0.46, 0.33, 0.22), ((0.16, 0.36), (0.62, 0.76))),))
    if not geometry.LEVEL: p.put([flat((s * 0.18, 0.0, 0.30), (s * 0.42, 0.020, 0.27), (s * 0.30, 0.004, -0.02)) for s in (-1, 1)], (0.46, 0.33, 0.22))
    p.roundels((0.58, 0.026, 0.12), (0.076, 0.02, -0.38), 0.078)
    return p.finish()


# --- Second World War bombers

def _bomber(color, engines, span, wing, body, tail='single', under=None, turrets=(), size=1.0, prop=0.17, glass_nose=True, camo=()):
    p = Plane(color, [(s * x, y, z + 0.17) for x, y, z in engines for s in (-1, 1)], size, under, muzzle=(0, -0.3, 0.1), camo=camo, dive=4)
    p.body(body)
    p.wing(**wing)
    for x, y, z in engines:
        for s in (-1, 1):
            p.put(moved(loft([(0, 0.15, 0.052, 0.052), (0, 0.10, 0.068, 0.068), (0, -0.10, 0.060, 0.064), (0, -0.30, 0.012, 0.016)], 7), translation((s * x, y, z))), scale(color, 0.92))
            if geometry.LEVEL:
                p.put(moved(tube((0, 0, 0.142), (0, 0, 0.154), 0.045, 0.044, 14), translation((s * x, y, z))), (0.07, 0.07, 0.07))
                for k in range(9): p.put(moved(tube((0.016 * cos(2 * pi * k / 9), 0.016 * sin(2 * pi * k / 9), 0.156), (0.040 * cos(2 * pi * k / 9), 0.040 * sin(2 * pi * k / 9), 0.156), 0.006, 0.007, 6), translation((s * x, y, z))), Metal((0.36, 0.36, 0.37)))
                p.put(moved(tube((0, 0, 0.055), (0, 0, 0.066), 0.0685, 0.0690, 16, caps=False), translation((s * x, y, z))), scale(color, 0.45))
                p.put(moved(tube((s * 0.055, -0.030, 0.03), (s * 0.060, -0.040, -0.10), 0.012, 0.012, 8), translation((s * x, y, z))), Metal((0.30, 0.22, 0.17)))
    if geometry.LEVEL:
        first, last = max(b[1] for b in body), min(b[1] for b in body)
        for i in range(1, 8): p.around(first + (last - first) * i / 8.5)
        for s in (-1, 1):
            for i in range(5): p.put(box((s * (body[2][2] * 0.985), 0.035, 0.10 - 0.085 * i), 0.008, 0.022, 0.034), GLASS)
    for i in range(len(engines) * 2): p.propeller(i, prop, 3, 0.030)
    end = body[-1][1]
    if tail == 'single':
        p.wing(0.05, (end + 0.26, end + 0.04), (end + 0.20, end + 0.06), 0.38, 0.022)
        p.fin(0, 0.05, (end + 0.40, end - 0.02), (end + 0.14, end), 0.34)
        p.fin(0, 0.22, (end + 0.11, end - 0.025), (end + 0.10, end - 0.012), 0.13, color=WHITE, team=NATION1, thick=0.026 if geometry.LEVEL else 0.032)
    else:
        p.wing(0.08, (end + 0.24, end + 0.04), (end + 0.22, end + 0.05), 0.34, 0.022)
        for s in (-1, 1):
            p.fin(s * 0.34, -0.02, (end + 0.26, end), (end + 0.20, end + 0.02), 0.27)
            p.fin(s * 0.34, 0.09, (end + 0.10, end - 0.01), (end + 0.10, end + 0.0), 0.12, color=WHITE, team=NATION1, thick=0.026 if geometry.LEVEL else 0.032)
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
    p.fin(0, 0.06, (-0.22, -0.92), (-0.80, -0.92), 0.27)
    p.canopy(0.105, 0.48, 0.062, 0.050, 0.12)
    p.roundels((0.86, 0.068, 0.09), (0.090, 0.02, -0.34), 0.095)
    if geometry.LEVEL:
        import real_air
        real_air.stripe(p, 0.99, 1.10, NATION1)
    else: p.put([t for s in (-1, 1) for t in [flat((s * 1.02, 0.074, 0.165), (s * 1.12, 0.080, 0.14), (s * 1.12, 0.078, 0.02)), flat((s * 1.02, 0.074, 0.165), (s * 1.12, 0.078, 0.02), (s * 1.02, 0.072, 0.012))]], WHITE, NATION1)
    return p.finish()


def lancaster():
    """Avro Lancaster: four engines, twin fins, long bomb bay, night black below"""
    p = _bomber((0.30, 0.33, 0.24), [(0.28, 0.0, 0.30), (0.58, 0.03, 0.26)], 1.1, dict(y=0.02, root=(0.34, -0.12), tip=(0.18, 0.0), span=1.12, dihedral=0.05), [(0.0, 0.94, 0.060, 0.065), (0.0, 0.80, 0.085, 0.110), (0.0, 0.10, 0.088, 0.115), (0.02, -0.50, 0.062, 0.085), (0.05, -1.04, 0.030, 0.045)], 'twin', (0.12, 0.12, 0.13),
                [(0.10, 0.88, 0.050), (0.130, -0.30, 0.050), (0.05, -1.06, 0.050)], 1.02, camo=(((0.42, 0.33, 0.22), ((0.14, 0.42), (0.68, 0.92))),))
    p.canopy(0.120, 0.58, 0.060, 0.055, 0.17)
    p.roundels((0.84, 0.080, 0.08), (0.082, 0.02, -0.34), 0.098)
    if not geometry.LEVEL: p.put([flat((s * 0.14, 0.050, 0.30), (s * 0.42, 0.062, 0.26), (s * 0.30, 0.050, -0.08)) for s in (-1, 1)], (0.42, 0.33, 0.22))
    return p.finish()


def heinkel():
    """Heinkel He 111: glazed nose, elliptical wings, splinter green"""
    p = _bomber((0.34, 0.40, 0.32), [(0.32, -0.01, 0.28)], 1.0, dict(y=-0.03, root=(0.38, -0.14), tip=(0.14, 0.06), span=1.02, dihedral=0.05, points=[(0.60, 0.30, -0.10), (0.90, 0.20, 0.0)]), [(0.0, 0.84, 0.060, 0.060), (0.0, 0.66, 0.088, 0.095), (0.0, 0.20, 0.092, 0.105), (0.02, -0.40, 0.060, 0.075), (0.05, -0.94, 0.018, 0.030)], 'single', (0.58, 0.68, 0.76), [(0.115, -0.06, 0.055)], camo=(((0.24, 0.29, 0.25), ((0.16, 0.44), (0.62, 0.86))),))
    p.put(ball((0, 0.02, 0.66), 0.094, 0.098, 0.17, 8, 5), GLASS)
    if not geometry.LEVEL: p.put([t for x0, x1 in ((0.16, 0.44), (0.56, 0.82)) for s in (-1, 1) for t in [flat((s * x0, -0.002 + 0.05 * x0, 0.33), (s * x1, 0.0 + 0.05 * x1, 0.26), (s * x1, -0.006 + 0.05 * x1, -0.06))]], (0.24, 0.29, 0.25))
    for s in (-1, 1):
        for w, l, team, up in ((0.22, 0.075, NATION1, 0.0), (0.075, 0.22, NATION1, 0.0008), (0.18, 0.034, NATION2, 0.003), (0.034, 0.18, NATION2, 0.0038)): p.put(box((s * 0.72, 0.028 + up, 0.09), w, 0.006, l), WHITE, team)
    return p.finish()


# --- Jets

def _jet(color, body, wing, tail, canopy=(0.085, 0.42, 0.055, 0.065, 0.17), fins=((0.0, 0.0),), fin=((-0.44, -0.84), (-0.70, -0.88), 0.28), under=None, intakes=None, engines=((0, 0),), missiles=((0.42, 0.10),), size=1.02, guns_at=((0.10, 0.0, 0.66),), canards=None, roundel=(0.40, 0.0), side_z=0.24, camo=()):
    p = Plane(color, (), size, under, muzzle=(0, -0.05, 0.5), camo=camo, moments=((0.28, 0.40), (0.48, 0.60)))
    p.body(body)
    p.wing(**wing)
    if tail: p.wing(**tail)
    if canards: p.wing(**canards)
    for x, lean in fins:
        for s in ((-1, 1) if x else (1,)):
            p.fin(s * x, 0.04, *fin, lean=s * lean)
            root, tip, h = fin
            p.fin(s * (x + lean * 0.62), 0.04 + h * 0.62, (root[0] + (tip[0] - root[0]) * 0.62, root[1] + (tip[1] - root[1]) * 0.62), (root[0] + (tip[0] - root[0]) * 0.86, root[1] + (tip[1] - root[1]) * 0.86), h * 0.24, lean=s * lean * 0.24, color=WHITE, team=NATION1, thick=0.026 if geometry.LEVEL else 0.032)
    p.canopy(*canopy, frames=False)
    for x, y in engines:
        for s in ((-1, 1) if x else (1,)):
            p.put(tube((s * x, y, body[-1][1] + 0.10), (s * x, y, body[-1][1] - 0.04), 0.066, 0.052, 8 if not geometry.LEVEL else 18, caps=False), (0.20, 0.20, 0.22))
            if geometry.LEVEL:
                # Petals of the nozzle
                for k in range(14):
                    a = 2 * pi * k / 14
                    p.put(tube((s * x + 0.0655 * cos(a), y + 0.0655 * sin(a), body[-1][1] + 0.05), (s * x + 0.0525 * cos(a), y + 0.0525 * sin(a), body[-1][1] - 0.045), 0.0042, 0.0032, 4), Metal((0.42, 0.40, 0.38)))
            p.put(tube((s * x, y, body[-1][1] + 0.01), (s * x, y, body[-1][1] - 0.13), 0.040, 0.006, 7), (1.0, 0.66, 0.30))
    if intakes:
        for x, y, z, w, h, l in intakes:
            for s in ((-1, 1) if x else (1,)):
                if geometry.LEVEL:
                    # Mouth with a sharp lip, faired into the fuselage behind
                    rows = [[(s * x * m + w / 2 * k * a, y * m2 + h / 2 * k * b, q) for a, b in ((-1, -0.7), (-0.7, -1), (0.7, -1), (1, -0.7), (1, 0.7), (0.7, 1), (-0.7, 1), (-1, 0.7))] for q, k, m, m2 in ((z + l / 2, 1.0, 1, 1), (z + l * 0.1, 1.04, 1, 1), (z - l / 2, 0.98, 0.92, 0.9), (z - l * 0.95, 0.55, 0.6, 0.4))]
                    p.put(smooth(geometry.outward(skin(rows, caps=False), (s * x * 0.9, y * 0.9, z - l * 0.2))), color)
                    p.put([tuple((q, (0, 0, 1)) for q in ((s * x, y, z + l / 2 + 0.001), a, b)) for a, b in zip(rows[0], rows[0][1:] + rows[0][:1])], scale(color, 0.7))
                else: p.put(box((s * x, y, z), w, h, l), color)
                p.put(box((s * x, y, z + l / 2 + 0.003), w * 0.8, h * 0.8, 0.006), (0.08, 0.08, 0.09))
    for x, z in missiles:
        for s in (-1, 1):
            p.put(moved(tube((0, 0, -0.16), (0, 0, 0.15), 0.014, 0.012, 5), translation((s * x, -0.045, z))), (0.92, 0.92, 0.90))
            p.put(moved(tube((0, 0, 0.0), (0, 0, 0.34), 0.016, 0.014, 5), translation((s * x, -0.05, z + 0.62))), (0.92, 0.92, 0.90), bone='flash')
            p.put(moved(tube((0, 0, 0.0), (0, 0, -0.26), 0.022, 0.0, 5), translation((s * x, -0.05, z + 0.62))), guns.FIRE, bone='flash')
    if geometry.LEVEL:
        nose = body[0][1]
        p.put(tube((0, body[0][0], nose - 0.01), (0, body[0][0], nose + 0.085), 0.0050, 0.0015, 6), (0.16, 0.16, 0.17))
        p.around(nose - 0.24, 0.006)
        for z in (0.36, 0.14, -0.08, -0.32, -0.56): p.around(z)
        for x, z in missiles:
            for s in (-1, 1):
                p.put(box((s * x, -0.022, z), 0.010, 0.030, 0.16), scale(color, 0.8))
                for turn in (0, 90): p.put(moved(box((0, 0, 0), 0.052, 0.0025, 0.035), multiply(translation((s * x, -0.045, z - 0.13)), rotation(0, 0, turn + 45))), (0.80, 0.80, 0.78))
    p.roundels((roundel[0], 0.022, roundel[1]), None, 0.062)
    for s in (-1, 1) if not geometry.LEVEL else (): p.put(_disc(0.045, multiply(translation((s * (body[2][2] + 0.006), 0.005, side_z)), rotation(0, 90 * s, 0))), WHITE, NATION1)
    if geometry.LEVEL:
        import real_air
        for s in (-1, 1): real_air.disc(p, lambda y, z, o: real_air.beside(p, s, y, z, o), 0.030, side_z + 0.22, 0.026)
    return p


def f16():
    """General Dynamics F-16: single engine, chin intake, bubble canopy"""
    return _jet((0.60, 0.64, 0.68), [(-0.01, 0.98, 0.004, 0.004), (0.0, 0.70, 0.052, 0.052), (0.0, 0.34, 0.078, 0.080), (0.0, -0.30, 0.092, 0.078), (0.0, -0.80, 0.062, 0.062)], dict(y=0.0, root=(0.34, -0.42), tip=(-0.16, -0.36), span=0.62, thick=0.026) if not geometry.LEVEL else dict(y=0.0, root=(0.62, -0.42), tip=(-0.16, -0.36), span=0.62, thick=0.026, points=[(0.135, 0.24, -0.42)]),
                dict(y=0.0, root=(-0.54, -0.82), tip=(-0.74, -0.86), span=0.34, thick=0.018), intakes=((0, -0.095, 0.24, 0.12, 0.075, 0.40),), missiles=((0.63, -0.22), (0.40, -0.10)), roundel=(0.36, -0.14)).finish()


def f22():
    """Lockheed F-22: twin canted fins, diamond wings, two engines"""
    return _jet((0.46, 0.50, 0.55), [(-0.01, 1.00, 0.004, 0.004), (0.0, 0.66, 0.070, 0.050), (0.0, 0.30, 0.135, 0.070), (0.0, -0.30, 0.165, 0.070), (0.0, -0.80, 0.130, 0.050)], dict(y=0.0, root=(0.40, -0.52), tip=(-0.20, -0.36), span=0.74, thick=0.024),
                dict(y=0.0, root=(-0.58, -0.96), tip=(-0.86, -1.02), span=0.46, thick=0.018), fins=((0.165, 0.17),), fin=((-0.36, -0.82), (-0.62, -0.84), 0.33), engines=((0.066, 0.0),), intakes=((0.13, -0.010, 0.34, 0.075, 0.095, 0.24),), missiles=(), roundel=(0.44, -0.18)).finish()


def su27():
    """Sukhoi Su-27: drooped nose, twin upright fins, blue-grey splinter, sting between the engines"""
    p = _jet((0.50, 0.62, 0.72), [(-0.05, 1.08, 0.004, 0.004), (0.0, 0.70, 0.060, 0.062), (0.01, 0.34, 0.080, 0.080), (0.0, -0.20, 0.120, 0.060), (0.0, -0.82, 0.040, 0.034)], dict(y=0.0, root=(0.36, -0.46), tip=(-0.20, -0.38), span=0.72, thick=0.024, points=[(0.14, 0.16, -0.46)]),
             dict(y=-0.01, root=(-0.60, -0.92), tip=(-0.82, -0.98), span=0.44, thick=0.018), fins=((0.17, 0.0),), fin=((-0.46, -0.84), (-0.68, -0.90), 0.32), engines=((0.115, -0.03),), intakes=((0.115, -0.055, -0.20, 0.105, 0.105, 0.92),), missiles=((0.73, -0.24), (0.48, -0.12)), roundel=(0.44, -0.16), side_z=0.36)
    p.put(tube((0, 0.0, -0.80), (0, 0.0, -1.02), 0.030, 0.012, 6), (0.44, 0.56, 0.66))
    p.put([flat(*[(s * x, y, z) for x, y, z in ((0.20, 0.016, 0.08), (0.46, 0.014, -0.10), (0.30, 0.014, -0.34))][::s]) for s in (-1, 1)], (0.32, 0.44, 0.56))
    return p.finish()


def _delta(color, twin, intakes, canopy_z=0.44):
    return _jet(color, [(-0.01, 0.98, 0.004, 0.004), (0.0, 0.68, 0.055, 0.055), (0.0, 0.32, 0.085, 0.085), (0.0, -0.30, 0.105, 0.082), (0.0, -0.76, 0.080 if twin else 0.062, 0.062)], dict(y=-0.01, root=(0.22, -0.64), tip=(-0.50, -0.62), span=0.62, thick=0.024), None,
                canopy=(0.085, canopy_z, 0.052, 0.066, 0.17), fin=((-0.36, -0.76), (-0.68, -0.80), 0.32), engines=((0.055, 0),) if twin else ((0, 0),), canards=dict(y=0.045, root=(0.46, 0.26), tip=(0.28, 0.20), span=0.26, thick=0.014, start=0.07), intakes=intakes, missiles=((0.63, -0.42), (0.36, -0.22)), roundel=(0.32, -0.34))


def rafale(): return _delta((0.52, 0.56, 0.62), True, ((0.095, -0.045, 0.26, 0.060, 0.090, 0.30),)).finish()


def typhoon(): return _delta((0.62, 0.66, 0.70), True, ((0, -0.110, 0.24, 0.19, 0.070, 0.40),), 0.48).finish()


def tornado():
    """Panavia Tornado: wings that swing, shown half swept, two seats in a row, square intakes, one very tall fin, tail planes as large as wings; grey-green patches"""
    p = _jet((0.40, 0.45, 0.42), [(-0.015, 1.00, 0.004, 0.004), (0.0, 0.74, 0.052, 0.054), (0.008, 0.42, 0.082, 0.090), (0.0, 0.05, 0.128, 0.088), (0.0, -0.40, 0.125, 0.082), (0.0, -0.80, 0.100, 0.060)], dict(y=0.045, root=(0.36, -0.30), tip=(-0.205, -0.375), span=0.74, thick=0.028, points=[(0.20, 0.13, -0.28)]),
             dict(y=-0.005, root=(-0.52, -0.88), tip=(-0.84, -0.98), span=0.44, thick=0.020), canopy=(0.090, 0.40, 0.050, 0.068, 0.24), fin=((-0.28, -0.84), (-0.66, -0.90), 0.44), under=(0.55, 0.60, 0.62), engines=((0.056, -0.005),),
             intakes=((0.128, 0.005, 0.24, 0.072, 0.120, 0.32),), missiles=((0.40, -0.05), (0.27, 0.02)), roundel=(0.46, -0.16), side_z=0.30, camo=(((0.29, 0.33, 0.30), ((0.10, 0.36), (0.50, 0.70))),))
    if geometry.LEVEL:
        # Drop tanks under the belly
        for s in (-1, 1):
            p.put(moved(smooth(loft([(-0.115, 0.40, 0.006, 0.006), (-0.115, 0.26, 0.034, 0.034), (-0.115, -0.16, 0.034, 0.034), (-0.115, -0.34, 0.006, 0.006)], 12)), translation((s * 0.075, 0, 0))), (0.50, 0.55, 0.56))
    return p.finish()


def gripen(): return _delta((0.58, 0.63, 0.66), False, ((0.100, 0.0, 0.26, 0.050, 0.095, 0.30),), 0.46).finish()


def j10():
    """Chengdu J-10: one engine, canards, a rectangular intake standing off under the belly, tall fin"""
    p = _delta((0.52, 0.57, 0.60), False, ((0, -0.118, 0.26, 0.115, 0.075, 0.42),), 0.46)
    for s in (-1, 1):
        p.put(tube((s * 0.045, -0.050, 0.36), (s * 0.045, -0.085, 0.36), 0.006, 0.006, 5), scale(p.color, 0.8))
        p.fin(s * 0.055, -0.055, (-0.50, -0.74), (-0.62, -0.76), -0.10, lean=s * 0.045, thick=0.012)
    return p.finish()


def tejas():
    """HAL Tejas: small, tailless, a cranked delta without canards, intakes under the shoulders of the wing"""
    return _jet((0.55, 0.60, 0.64), [(-0.01, 0.88, 0.004, 0.004), (0.0, 0.62, 0.052, 0.054), (0.0, 0.30, 0.080, 0.084), (0.0, -0.28, 0.096, 0.080), (0.0, -0.70, 0.060, 0.060)],
                dict(y=0.02, root=(0.34, -0.56), tip=(-0.40, -0.54), span=0.60, thick=0.022, points=[(0.24, 0.12, -0.56)]), None, canopy=(0.085, 0.42, 0.050, 0.062, 0.15), fin=((-0.30, -0.70), (-0.62, -0.74), 0.30),
                intakes=((0.100, -0.030, 0.20, 0.055, 0.085, 0.28),), missiles=((0.56, -0.40), (0.34, -0.20)), roundel=(0.34, -0.30)).finish()


def stealth_bomber():
    """Northrop B-2: a flying wing with a saw-toothed trailing edge"""
    if geometry.LEVEL:
        import real_air
        return real_air.spirit()
    dark = (0.24, 0.26, 0.30)
    p = Plane(dark, (), 1.05, scale(dark, 0.8), muzzle=(0, -0.3, 0.1), dive=2)
    p.wing(0.0, (0.52, -0.46), (-0.38, -0.46), 1.16, 0.10, points=[(0.22, 0.34, -0.26), (0.46, 0.15, -0.46), (0.70, -0.04, -0.24)])
    p.put(ball((0, 0.045, 0.12), 0.15, 0.080, 0.34, 9, 5), dark)
    p.put(ball((0, 0.092, 0.28), 0.085, 0.042, 0.10, 8, 4), (0.12, 0.17, 0.22))
    for s in (-1, 1):
        p.put(ball((s * 0.24, 0.040, 0.0), 0.085, 0.050, 0.24, 7, 4), dark)
        p.put(box((s * 0.24, 0.055, 0.20), 0.12, 0.026, 0.02), (0.06, 0.06, 0.07))
        p.put([flat((s * 0.86, 0.022, -0.17), (s * 1.02, 0.014, -0.29), (s * 0.98, 0.012, -0.42)), flat((s * 0.86, 0.022, -0.17), (s * 0.98, 0.012, -0.42), (s * 0.84, 0.016, -0.36))], WHITE, NATION1)
    p.roundels((0.52, 0.048, -0.14), None, 0.070)
    p.bombs([(-0.10, -0.14, 0.20), (0.10, -0.14, 0.10), (0.0, -0.20, 0.28), (0.0, -0.26, 0.02)])
    return p.finish()


def atomic_bomber():
    """B-29: silver, four engines, a smooth glazed nose; one great bomb"""
    p = _bomber((0.72, 0.74, 0.77), [(0.30, 0.0, 0.32), (0.64, 0.02, 0.26)], 1.2, dict(y=0.03, root=(0.34, -0.06), tip=(0.12, 0.0), span=1.20, dihedral=0.05), [(0.0, 0.96, 0.070, 0.075), (0.0, 0.84, 0.105, 0.110), (0.0, 0.10, 0.108, 0.112), (0.02, -0.50, 0.075, 0.085), (0.05, -1.08, 0.022, 0.035)], 'single', None, [(0.115, 0.44, 0.045), (0.110, -0.34, 0.045)], 1.05)
    p.put(ball((0, 0.0, 0.90), 0.098, 0.104, 0.13, 8, 5), GLASS)
    p.roundels((0.92, 0.082, 0.08), (0.092, 0.02, -0.34), 0.095)
    for dy in (-0.75,):
        p.put(loft([(dy, -0.20, 0.05, 0.05), (dy, -0.10, 0.11, 0.11), (dy, 0.10, 0.125, 0.125), (dy, 0.22, 0.06, 0.06)], 8), (0.18, 0.20, 0.18), bone='flash')
        for turn in (0, 90): p.put(moved(box((0, 0, 0), 0.20, 0.010, 0.13), multiply(translation((0, dy, -0.24)), rotation(0, 0, turn + 45))), WHITE, NATION1, bone='flash')
    return p.finish()


def gunship(east=False):
    """AH-64 Apache; or the Mi-24, humpbacked with two bubble canopies"""
    if geometry.LEVEL:
        import real_air
        return real_air.hind() if east else real_air.apache()
    color = (0.34, 0.38, 0.24) if not east else (0.46, 0.46, 0.30)
    p = Plane(color, (), 0.98, (0.62, 0.72, 0.78) if east else None, muzzle=(0, -0.16, 0.6), rotor=(0, 0.34, 0.06), tail=(0.085, 0.20, -1.02), dive=12)
    if east: p.body([(-0.04, 0.80, 0.06, 0.06), (0.0, 0.58, 0.115, 0.12), (0.03, 0.20, 0.145, 0.165), (0.04, -0.24, 0.12, 0.14), (0.08, -0.46, 0.055, 0.065), (0.12, -0.98, 0.026, 0.040)])
    else: p.body([(-0.06, 0.76, 0.045, 0.05), (-0.02, 0.60, 0.075, 0.09), (0.02, 0.22, 0.090, 0.14), (0.04, -0.22, 0.085, 0.125), (0.07, -0.44, 0.045, 0.060), (0.10, -0.98, 0.022, 0.034)])
    for y, z in ((0.10, 0.52), (0.18, 0.30)):
        if east: p.put(ball((0, y - 0.01, z), 0.095, 0.095, 0.115, 8, 4), GLASS)
        else: p.put(box((0, y + 0.01, z), 0.11, 0.13, 0.17), GLASS)
    for s in (-1, 1):
        p.put(moved(tube((0, 0, 0.16), (0, 0, -0.26), 0.062, 0.048, 7), translation((s * 0.115, 0.17, 0.0))), scale(color, 0.85))
        p.put(moved(tube((0, 0, 0.158), (0, 0, 0.168), 0.045, 0.045, 7), translation((s * 0.115, 0.17, 0.0))), (0.08, 0.08, 0.09))
        p.put(box((s * 0.26, 0.0, 0.02), 0.36, 0.022, 0.15), color)
        for x in (0.24, 0.40):
            p.put(moved(tube((0, 0, -0.14), (0, 0, 0.15), 0.045, 0.045, 7), translation((s * x, -0.06, 0.03))), GUNMETAL)
            p.put(moved(tube((0, 0, 0.0), (0, 0, 0.26), 0.055, 0.0, 6), translation((s * x, -0.06, 0.20))), guns.FIRE, bone='flash')
        p.put(tube((s * 0.10, -0.06, 0.30), (s * 0.18, -0.26, 0.28), 0.016, 0.016, 4), IRON)
        p.put(tube((s * 0.16, -0.28, 0.28), (s * 0.20, -0.28, 0.28), 0.060, 0.060, 8), (0.14, 0.14, 0.14))
        p.put(_disc(0.055, multiply(translation((s * (0.150 if east else 0.092), 0.04, 0.04)), rotation(0, 90 * s, 0))), WHITE, NATION1)
        p.put(_disc(0.030, multiply(translation((s * (0.154 if east else 0.096), 0.04, 0.04)), rotation(0, 90 * s, 0))), WHITE, NATION2)
    p.put(tube((0, -0.10, 0.52), (0, -0.16, 0.76), 0.020, 0.014, 5), GUNMETAL)
    p.fin(0, 0.08, (-0.80, -0.98), (-0.98, -1.10), 0.30)
    p.fin(0, 0.24, (-0.90, -1.05), (-0.94, -1.07), 0.09, color=WHITE, team=NATION1, thick=0.034)
    p.wing(0.09, (-0.86, -0.98), (-0.88, -0.97), 0.26, 0.018)
    p.put(tube((0, 0.18, 0.06), (0, 0.33, 0.06), 0.045, 0.030, 7), IRON)
    p.put(ball((0, 0.345, 0.06), 0.060, 0.030, 0.060, 7, 3), IRON, bone='rotor')
    for k in range(5 if east else 4):
        a = 2 * pi * k / (5 if east else 4)
        p.put(moved(box((0, 0, 0.47), 0.050, 0.010, 0.86), multiply(translation((0, 0.35, 0.06)), rotation(0, 360 * k / (5 if east else 4), 0))), (0.17, 0.17, 0.18), bone='rotor')
    for k in range(3): p.put(moved(box((0, 0.09, 0), 0.010, 0.18, 0.026), multiply(translation((0.085, 0.20, -1.02)), rotation(120 * k, 0, 0))), (0.17, 0.17, 0.18), bone='tail')
    return p.finish()


# --- Missiles

def missile(nuclear=False):
    """Cruise missile; or a ballistic one on its launch table"""
    if geometry.LEVEL:
        import real_air
        return real_air.ballistic_missile() if nuclear else real_air.cruise_missile()
    f = Figure(MISSILE, 1.0)
    f.broadside = f.painted = True
    at = translation((0, 0.75, 0))
    if nuclear:
        up = multiply(at, rotation(-90, 0, 0))
        put = lambda solid, color, team=PLAIN: f.put('plane', moved(solid, up), color, team)
        put(tube((0, 0, -0.62), (0, 0, 0.70), 0.150, 0.150, 10), (0.90, 0.91, 0.92))
        put(tube((0, 0, 0.70), (0, 0, 1.12), 0.150, 0.0, 10), (0.24, 0.26, 0.28))
        for z in (-0.20, 0.32): put(tube((0, 0, z), (0, 0, z + 0.10), 0.154, 0.154, 10, caps=False), WHITE, NATION1)
        put(tube((0, 0, 0.54), (0, 0, 0.58), 0.154, 0.154, 10, caps=False), WHITE, NATION2)
        put(tube((0, 0, -0.62), (0, 0, -0.74), 0.09, 0.13, 9, caps=False), IRON)
        for turn in range(4): put(moved(plate([(0.14, -0.64), (0.34, -0.72), (0.34, -0.66), (0.14, -0.30)], 0.012), multiply(rotation(0, 0, 90 * turn), rotation(90, 0, 0))), WHITE, NATION1)
    else:
        put = lambda solid, color, team=PLAIN: f.put('plane', moved(solid, at), color, team)
        put(loft([(0, -0.62, 0.05, 0.05), (0, -0.50, 0.082, 0.082), (0, 0.46, 0.085, 0.085), (0, 0.64, 0.045, 0.045), (0, 0.72, 0.004, 0.004)], 9), (0.86, 0.87, 0.88))
        for z in (-0.18, 0.26): put(tube((0, 0, z), (0, 0, z + 0.07), 0.089, 0.089, 9, caps=False), WHITE, NATION1)
        for s in (-1, 1): put(box((s * 0.26, 0.0, 0.02), 0.40, 0.014, 0.12), (0.50, 0.53, 0.56))
        for turn in range(4): put(moved(plate([(0.06, -0.60), (0.21, -0.60), (0.21, -0.55), (0.06, -0.38)], 0.010), multiply(rotation(0, 0, 90 * turn + 45), rotation(90, 0, 0))), WHITE, NATION1)
        put(box((0, -0.10, -0.20), 0.08, 0.06, 0.20), (0.30, 0.31, 0.33))
        put(tube((0, 0, -0.62), (0, 0, -0.84), 0.045, 0.0, 7), guns.FIRE)
    return f, WHOLE

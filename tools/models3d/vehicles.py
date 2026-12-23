"""Tanks and other tracked vehicles. Sizes in metres next to the stylised people, about half of the real length: a medium tank is 2.4 long."""
import geometry
from math import atan2, cos, pi, sin
import guns
from armour import DARK_STEEL
from figure import NATION1, NATION2, PLAIN, WHOLE, Figure
from geometry import Metal, add, ball, box, flat, loft, moved, multiply, plate, ring_points, rotation, scale, skin, smooth, translation, tube
from guns import GUNMETAL, IRON
from kit import WHITE, WOOD
from rigs import tracked

OLIVE, FIELD_GREY, SAND, RUSSIAN, BRONZE_GREEN = (0.36, 0.40, 0.24), (0.42, 0.44, 0.45), (0.74, 0.65, 0.45), (0.30, 0.38, 0.24), (0.27, 0.33, 0.24)
RUBBER, TRACK = (0.13, 0.13, 0.14), (0.25, 0.24, 0.24)


class Tank:
    """[half]: distance from the middle to the centre of a track; [r]: road wheel radius; [front], [back]: ends of the track; [top]: height of its upper run"""
    def __init__(self, axles, r=0.17, half=0.42, track=0.20, front=1.05, back=-1.05, top=0.44, color=OLIVE, size=0.86, muzzle=(0, 0.88, 1.5), turret=(0, 0.72, 0.05), interleaved=False, **rig):
        self.interleaved = interleaved
        self.axles, self.r, self.half, self.track, self.front, self.back, self.top, self.color, self.muzzle, self.turret = axles, r, half, track, front, back, top, color, muzzle, turret
        self.f = Figure(tracked(axles, r + 0.03, muzzle, turret, top=top, **rig), size)
        self.f.broadside = self.f.painted = True
        self.deck = self.roof = None
        self._tracks()

    def _links(self, path):
        """Steel links with a raised bar and a guide horn, all the way round; road wheels with rims, hubs and bolts; toothed sprockets"""
        f, r, w = self.f, self.r, self.track / 2
        steel, pitch = Metal((0.26, 0.25, 0.24)), 0.078
        for s in (-1, 1):
            x = s * self.half
            loop, along = path + path[:1], 0.0
            for (z0, y0), (z1, y1) in zip(loop, loop[1:]):
                length = ((z1 - z0) ** 2 + (y1 - y0) ** 2) ** 0.5
                if length < 1e-6: continue
                turn = atan2(-(y1 - y0), z1 - z0) * 180 / pi
                d = (pitch - along) % pitch
                while d < length:
                    at = multiply(translation((x, y0 + (y1 - y0) * d / length, z0 + (z1 - z0) * d / length)), rotation(turn, 0, 0))
                    # Outwards is down on the ground run, which goes forwards
                    f.put('hull', moved(box((0, 0.004, 0), w * 2.02, 0.018, pitch * 0.86), at), steel)
                    f.put('hull', moved(box((0, -0.010, 0), w * 1.90, 0.014, pitch * 0.30), at), scale(steel, 1.25))
                    d += pitch
                along = (along + length) % pitch
            for i, z in enumerate(self.axles):
                bone, y = f'axle{i}', r + 0.03
                if self.interleaved and i % 2: x = s * (self.half - w * 0.55)
                else: x = s * self.half
                f.put(bone, tube((x - s * w * 0.6, y, z), (x + s * w * 0.98, y, z), r, r, 11), RUBBER)
                f.put(bone, tube((x + s * w * 0.98, y, z), (x + s * w * 1.00, y, z), r * 0.82, r * 0.80, 11), self.color)
                f.put(bone, tube((x + s * w * 1.00, y, z), (x + s * w * 1.12, y, z), r * 0.34, r * 0.26, 8), scale(self.color, 0.9))
                for k in range(6):
                    a = pi * k / 3
                    f.put(bone, ball((x + s * w * 1.02, y + r * 0.56 * sin(a), z + r * 0.56 * cos(a)), r * 0.075, r * 0.10, r * 0.10, 5, 3), scale(self.color, 0.62))
            x, end = s * self.half, self.top / 2
            for z in (self.front - end * 1.02, self.back + end * 1.02):
                f.put('hull', tube((x - s * w * 0.6, end + 0.01, z), (x + s * w * 0.98, end + 0.01, z), end * 0.76, end * 0.76, 12), scale(self.color, 0.72))
                f.put('hull', tube((x + s * w * 0.98, end + 0.01, z), (x + s * w * 1.10, end + 0.01, z), end * 0.30, end * 0.24, 8), self.color)
                for k in range(12):
                    a = pi * k / 6
                    f.put('hull', moved(box((0, end * 0.80, 0), 0.026, end * 0.16, end * 0.13), multiply(translation((x + s * w * 0.84, end + 0.01, z)), rotation(a * 180 / pi, 0, 0))), steel)

    def fittings(self):
        """What every tank carries on the outside: hatches, engine grilles, headlights, tow hooks, tools"""
        if not self.deck: return
        y, back, front, half = self.deck
        dark, light = scale(self.color, 0.55), scale(self.color, 1.10)
        z_t, reach = self.turret[2], 0.42
        # Engine deck: grilles behind the turret, unless something lies there
        room = z_t - reach - back
        if room > 0.22:
            for s in (-1, 1):
                for i in range(int(room / 0.045)): self.put(box((s * half * 0.46, y + 0.006, back + 0.03 + 0.045 * i), half * 0.62, 0.012, 0.022), dark)
        for s in (-1, 1):
            if front - z_t > reach + 0.05:
                self.put(tube((s * half * 0.55, y, front - 0.09), (s * half * 0.55, y + 0.022, front - 0.09), 0.085, 0.080, 12), light)
                self.put(box((s * half * 0.55, y + 0.030, front - 0.05), 0.05, 0.026, 0.024), Metal((0.30, 0.38, 0.42)))
            # Headlights on the fenders and hooks at the bow
            top = self.top + 0.075
            self.put(tube((s * self.half, top, self.front - 0.22), (s * self.half, top, self.front - 0.16), 0.034, 0.040, 10), self.color)
            self.put(tube((s * self.half, top, self.front - 0.162), (s * self.half, top, self.front - 0.156), 0.034, 0.034, 10), Metal((0.86, 0.86, 0.80)))
            self.put(box((s * self.half, self.top + 0.034, self.front - 0.19), 0.02, 0.05, 0.03), dark)
        # Aerial and periscopes on the turret
        tx, ty, tz = self.turret
        top = self.roof or ty + 0.24
        self.f.put('turret', tube((-0.20, top - 0.03, tz - 0.26), (-0.20, top + 0.02, tz - 0.26), 0.014, 0.010, 8), dark)
        self.f.put('turret', tube((-0.20, top + 0.02, tz - 0.26), (-0.22, top + 0.62, tz - 0.34), 0.0045, 0.0020, 4), GUNMETAL)
        # Shovel, bar and cable along the side
        x = self.half + self.track * 0.10
        y0 = self.top + 0.040
        for z0, z1, r, c in ((-0.55, 0.05, 0.011, WOOD), (-0.62, 0.45, 0.008, IRON)):
            self.put(tube((x + 0.03 * (r > 0.01), y0, z0), (x + 0.03 * (r > 0.01), y0, z1), r, r, 6), c)
        self.put(moved(plate([(-0.045, 0), (0.045, 0), (0.050, 0.11), (0, 0.14), (-0.050, 0.11)], 0.008), multiply(translation((x + 0.03, y0, 0.05)), rotation(90, 0, 0))), IRON)

    def _tracks(self):
        f, r, w = self.f, self.r, self.track / 2
        end = self.top / 2
        # The band: along the ground, round the sprocket, back along the top
        path = [(self.back + end * 1.2, 0.0), (self.front - end * 1.2, 0.0)] + [(self.front - end * 0.62 + end * 0.62 * sin(a), end - end * 0.98 * cos(a)) for a in (0.6, 1.25, 1.9, 2.5)] \
            + [(self.front - end, self.top), (self.back + end, self.top)] + [(self.back + end * 0.62 - end * 0.62 * sin(a), end + end * 0.98 * cos(a)) for a in (0.64, 1.25, 1.9, 2.5)]
        if geometry.LEVEL: self._links(path)
        for s in (-1, 1) if not geometry.LEVEL else ():
            x = s * self.half
            rows = [[(x + dx, y, z) for z, y in path + path[:1]] for dx in (-w, w)]
            f.put('hull', skin([list(p) for p in zip(*rows)], close=False, caps=False), TRACK)
            for i, z in enumerate(self.axles):
                f.put(f'axle{i}', tube((x - s * w * 0.6, r + 0.03, z), (x + s * w * 1.04, r + 0.03, z), r, r, 9), RUBBER)
                f.put(f'axle{i}', tube((x + s * w * 1.0, r + 0.03, z), (x + s * w * 1.10, r + 0.03, z), r * 0.66, r * 0.60, 8), self.color)
                f.put(f'axle{i}', box((x + s * w * 1.13, r + 0.03, z), 0.012, r * 1.1, r * 0.24), scale(self.color, 0.6))
            for z in (self.front - end * 1.02, self.back + end * 1.02): f.put('hull', tube((x - s * w * 0.6, end + 0.01, z), (x + s * w * 1.02, end + 0.01, z), end * 0.80, end * 0.80, 9), scale(self.color, 0.72))
            pitch = 0.12
            for bone, y, z0, z1 in (('upper', self.top + 0.012, self.back + end, self.front - end - pitch), ('lower', 0.006, self.back + end * 1.2 + pitch, self.front - end * 1.2)):
                z = z0
                while z < z1:
                    p = [(x - w * 1.02, y, z), (x + w * 1.02, y, z), (x + w * 1.02, y, z + pitch * 0.5), (x - w * 1.02, y, z + pitch * 0.5)]
                    if bone == 'upper': f.put(bone, [flat(p[0], p[2], p[1]), flat(p[0], p[3], p[2])], scale(TRACK, 1.5))
                    z += pitch
        return self

    def put(self, *a, bone='hull', **k): self.f.put(bone, *a, **k)

    def body(self, profile, half=None, color=None, team=PLAIN, bone='hull'):
        """Extrudes a side view, points (z, y) going round, across the width"""
        half = half or self.half - self.track / 2 + 0.01
        rows = [[(-half, y, z), (half, y, z)] for z, y in profile + profile[:1]]
        high = max(y for _, y in profile)
        flat_top = [z for z, y in profile if y > high - 0.01]
        if bone == 'hull' and len(flat_top) > 1 and not self.deck: self.deck = (high, min(flat_top), max(flat_top), half)
        self.f.put(bone, skin(rows, close=False, caps=False), color or self.color, team)
        cy, cz = sum(p[1] for p in profile) / len(profile), sum(p[0] for p in profile) / len(profile)
        for s in (-1, 1):
            for (z0, y0), (z1, y1) in zip(profile, profile[1:] + profile[:1]):
                a, b, c = (s * half, cy, cz), (s * half, y0, z0), (s * half, y1, z1)
                f0 = flat(a, b, c)
                normal = (s, 0, 0)
                self.f.put(bone, [tuple((p, normal) for p, _ in f0)], color or self.color, team)

    def turret_shell(self, plan, low, high, taper=0.86, color=None, forward=0.0):
        """Faceted turret from a plan view, points (x, z)"""
        self.roof = high
        rows = [[(x, low, z) for x, z in plan], [(x * taper, high, z * taper + self.turret[2] * (1 - taper) + forward) for x, z in plan]]
        self.f.put('turret', geometry.outward(skin(rows, caps=False), (0, (low + high) / 2, sum(z for _, z in plan) / len(plan))), color or self.color)
        cx, cz = 0, sum(z for _, z in plan) / len(plan) * taper + self.turret[2] * (1 - taper) + forward
        ring = rows[1]
        self.f.put('turret', [tuple((p, (0, 1, 0)) for p in (((cx, high, cz)), a, b)) for a, b in zip(ring, ring[1:] + ring[:1])], scale(color or self.color, 1.12))

    def round_turret(self, r, low, high, z=0.0, stretch=1.15, top=0.80, color=None):
        if geometry.LEVEL:
            # Cast in one piece: undercut at the ring, bulging, rounded into a flat roof
            count, h, middle = 32, high - low, z + self.turret[2]
            rows = [[(r * k * cos(2 * pi * i / count), low + h * t, middle + r * k * stretch * sin(2 * pi * i / count)) for i in range(count)]
                    for t, k in ((0.0, 0.93), (0.14, 1.0), (0.42, 0.985), (0.68, (1 + top * 2) / 3), (0.86, top * 0.98), (0.97, top * 0.80), (1.0, top * 0.55), (1.0, 0.02))]
            self.f.put('turret', smooth(geometry.outward(skin(rows, caps=False), (0, low + h * 0.3, middle))), color or self.color)
            return
        self.turret_shell([(r * cos(2 * pi * i / 10), z + self.turret[2] + r * stretch * sin(2 * pi * i / 10)) for i in range(10)], low, high, top, color)

    def gun(self, start, radius=0.045, brake=None, sleeve=None, mantlet=(0.30, 0.20, 0.14)):
        x, y, z = self.muzzle
        if geometry.LEVEL:
            paint, dark = scale(self.color, 0.92), (0.03, 0.03, 0.03)
            long = z - start
            self.f.put('barrel', tube((x, y, start), (x, y, start + long * 0.34), radius * 1.25, radius * 1.12, 16), paint)
            self.f.put('barrel', tube((x, y, start + long * 0.34), (x, y, start + long * 0.36), radius * 1.12, radius * 0.95, 16, caps=False), paint)
            self.f.put('barrel', tube((x, y, start + long * 0.36), (x, y, z - 0.012), radius * 0.95, radius * 0.82, 16), paint)
            self.f.put('barrel', tube((x, y, z - 0.030), (x, y, z), radius * 0.92, radius * 0.92, 16), scale(self.color, 0.80))
            self.f.put('barrel', tube((x, y, z - 0.001), (x, y, z + 0.003), radius * 0.56, radius * 0.56, 12), dark)
            if brake:
                # Two baffles with openings to the sides
                for a, b in ((0.17, 0.145), (0.105, 0.080), (0.035, 0.0)): self.f.put('barrel', tube((x, y, z - a), (x, y, z - b), radius * brake * 0.92, radius * brake, 16), scale(self.color, 0.78))
                self.f.put('barrel', box((x, y, z - 0.09), radius * 0.9, radius * brake * 1.7, 0.16), scale(self.color, 0.70))
                self.f.put('barrel', tube((x, y, z - 0.001), (x, y, z + 0.004), radius * 0.6, radius * 0.6, 12), dark)
            if sleeve:
                for a, b, k in ((0.0, 0.02, 1.0), (0.02, 0.15, 1.50), (0.15, 0.17, 1.0)): self.f.put('barrel', tube((x, y, start + sleeve + a), (x, y, start + sleeve + b), radius * (1.50 if k > 1 else 0.95 if a == 0 else 1.50), radius * (1.50 if a < 0.15 else 0.95), 16), scale(self.color, 0.86))
                for q in (0.30, 0.52, 0.86): self.f.put('barrel', tube((x, y, start + long * q), (x, y, start + long * q + 0.012), radius * 1.04, radius * 1.04, 16, caps=False), scale(self.color, 0.68))
            if mantlet:
                w, h, d = mantlet
                self.f.put('barrel', ball((x, y, start), w * 0.54, h * 0.56, d * 0.85, 16, 9), scale(self.color, 0.90))
                self.f.put('barrel', tube((x, y, start), (x, y, start + d * 1.15), radius * 2.0, radius * 1.45, 16), scale(self.color, 0.90))
                self.f.put('barrel', tube((x + w * 0.34, y + h * 0.08, start + d * 0.3), (x + w * 0.34, y + h * 0.08, start + d * 0.95), 0.013, 0.011, 7), GUNMETAL)
            guns.muzzle_flash(self.f, (x, y, z), 1.0)
            return
        self.f.put('barrel', tube((x, y, start), (x, y, z), radius * 1.15, radius, 8), scale(self.color, 0.9))
        self.f.put('barrel', tube((x, y, z - 0.004), (x, y, z + 0.004), radius * 0.7, radius * 0.7, 6), (0.05, 0.05, 0.05))
        if brake: self.f.put('barrel', tube((x, y, z - 0.15), (x, y, z - 0.01), radius * brake, radius * brake, 8), scale(self.color, 0.75))
        if sleeve: self.f.put('barrel', tube((x, y, start + sleeve), (x, y, start + sleeve + 0.16), radius * 1.55, radius * 1.55, 8), scale(self.color, 0.8))
        if mantlet: self.f.put('barrel', box((x, y, start), *mantlet), scale(self.color, 0.86))
        guns.muzzle_flash(self.f, (x, y, z), 1.0)

    def cupola(self, x, y, z, r=0.10, h=0.08):
        if geometry.LEVEL:
            # Ring of vision blocks under a hatch
            self.f.put('turret', tube((x, y - 0.01, z), (x, y + h * 0.75, z), r, r * 0.94, 18), scale(self.color, 0.90))
            for i in range(7):
                a = 2 * pi * i / 7
                self.f.put('turret', moved(box((0, 0, 0), r * 0.44, h * 0.30, 0.012), multiply(translation((x + r * 0.96 * sin(a), y + h * 0.42, z + r * 0.96 * cos(a))), rotation(0, a * 180 / pi, 0))), Metal((0.20, 0.27, 0.32)))
            self.f.put('turret', tube((x, y + h * 0.72, z), (x, y + h * 0.95, z), r * 0.86, r * 0.78, 18), scale(self.color, 1.02))
            self.f.put('turret', box((x, y + h, z + r * 0.30), r * 0.5, 0.010, 0.012), scale(self.color, 0.6))
            return
        self.f.put('turret', tube((x, y, z), (x, y + h, z), r, r * 0.9, 8), scale(self.color, 0.85))

    def machine_gun(self, x, y, z):
        self.f.put('turret', tube((x, y, z), (x, y + 0.12, z), 0.016, 0.016, 4), GUNMETAL)
        self.f.put('turret', tube((x, y + 0.13, z - 0.10), (x, y + 0.14, z + 0.34), 0.020, 0.012, 5), GUNMETAL)
        self.f.put('turret', box((x, y + 0.13, z - 0.06), 0.05, 0.07, 0.16), GUNMETAL)

    def marks(self, z, y, size=0.11, at=None, bone='turret'):
        """The nation's roundel on both sides"""
        for s in (-1, 1):
            where = multiply(translation((s * (at or self.half * 0.8), y, z)), rotation(0, 90 * s, 0))
            self.f.put(bone, moved(plate(ring_points(size, size, 8), 0.016), where), WHITE, NATION1)
            self.f.put(bone, moved(plate(ring_points(size * 0.55, size * 0.55, 6), 0.024), where), WHITE, NATION2)

    def panel(self, x, y, z, w, h, d, bone='hull', team=NATION1): self.f.put(bone, box((x, y, z), w, h, d), WHITE, team)

    def finish(self):
        if geometry.LEVEL: self.fittings()
        y = self.turret[1]
        for dx, dy, dz, r in ((0.0, 0.10, 0.0, 0.20), (0.10, 0.36, -0.10, 0.24), (-0.08, 0.66, -0.22, 0.28)): self.f.put('smoke', ball((dx, y + dy, dz), r, r, r, 6, 4), (0.17, 0.16, 0.16))
        return self.f, WHOLE


def fenders(t, y, thickness=0.03, color=None):
    for s in (-1, 1): t.put(box((s * t.half, y, (t.front + t.back) / 2), t.track * 1.25, thickness, t.front - t.back - 0.10), color or t.color)


def stowage(t, z, y, team=NATION1):
    """Tarpaulin roll and boxes behind the turret, in the nation's colour"""
    t.put(tube((-0.30, y + 0.07, z), (0.30, y + 0.07, z), 0.075, 0.075, 7), WHITE, team)
    for s in (-0.18, 0.18): t.put(tube((s - 0.015, y + 0.07, z), (s + 0.015, y + 0.07, z), 0.080, 0.080, 7, caps=False), (0.30, 0.22, 0.14))


def _real(name):
    """The same tank in the realistic style, a model of its own"""
    import real_tanks
    figure, slots = getattr(real_tanks, name)()
    figure.far = lambda: real_tanks.from_afar(name)
    return figure, slots


# --- Great War

def rhomboid():
    """British Mark IV or V: tracks round the whole hull, guns in sponsons at the sides"""
    color = (0.44, 0.40, 0.28)
    f = Figure(tracked([0.0], 0.24, (0.62, 0.46, 0.44), (0, 0.8, 0.2), recoil=0.10), 0.84)
    f.broadside = f.painted = True
    outline = [(-1.05, 0.14), (-0.70, 0.0), (0.45, 0.0), (0.90, 0.22), (1.22, 0.62), (1.16, 0.86), (0.86, 0.92), (-0.30, 0.76), (-1.02, 0.46), (-1.15, 0.28)]
    for s in (-1, 1):
        x = s * 0.40
        rows = [[(x - 0.12, y, z), (x + 0.12, y, z)] for z, y in outline + outline[:1]]
        f.put('hull', skin(rows, close=False, caps=False), TRACK)
        cz, cy = sum(p[0] for p in outline) / 10, sum(p[1] for p in outline) / 10
        for (z0, y0), (z1, y1) in zip(outline, outline[1:] + outline[:1]):
            k = 0.94
            tri = [(x + s * 0.125, cy, cz), (x + s * 0.125, cy + (y0 - cy) * k, cz + (z0 - cz) * k), (x + s * 0.125, cy + (y1 - cy) * k, cz + (z1 - cz) * k)]
            f.put('hull', [tuple((p, (s, 0, 0)) for p in tri)], color)
            length = ((z1 - z0) ** 2 + (y1 - y0) ** 2) ** 0.5
            n = max(1, round(length / 0.17))
            for i in range(n):
                q = (i + 0.25) / n
                z, y = z0 + (z1 - z0) * q, y0 + (y1 - y0) * q
                uz, uy = (z1 - z0) / length, (y1 - y0) / length
                out = (uy * 0.016, -uz * 0.016)
                p = [(x + dx, y + out[1] + uy * d, z + out[0] + uz * d) for dx, d in ((-0.125, 0), (0.125, 0), (0.125, 0.075), (-0.125, 0.075))]
                f.put('hull', [flat(p[0], p[1], p[2]), flat(p[0], p[2], p[3])], scale(TRACK, 1.5))
        # Sponson with its six-pounder
        f.put('hull', box((s * 0.60, 0.46, 0.08), 0.20, 0.34, 0.48), color)
        gun = 'barrel' if s > 0 else 'hull'
        f.put(gun, tube((s * 0.62, 0.46, 0.26), (s * 0.62, 0.46, 0.62), 0.042, 0.032, 7), GUNMETAL)
        f.put('hull', box((s * 0.71, 0.46, 0.08), 0.012, 0.20, 0.30), WHITE, NATION1)
        for z in (-0.62, 0.70):
            f.put('hull', box((s * 0.53, 0.42 if z < 0 else 0.60, z), 0.014, 0.17, 0.13), WHITE, NATION2)
    f.put('hull', box((0, 0.42, 0.0), 0.58, 0.56, 1.46), color)
    f.put('hull', box((0, 0.80, 0.62), 0.42, 0.26, 0.34), color)
    f.put('hull', box((0, 0.84, 0.795), 0.30, 0.050, 0.012), (0.06, 0.06, 0.06))
    f.put('hull', tube((0.0, 0.70, -0.16), (0.0, 0.86, -0.16), 0.045, 0.045, 6), IRON)
    guns.muzzle_flash(f, (0.62, 0.46, 0.62), 0.8)
    for dx, dy, dz, r in ((0.0, 0.10, 0.0, 0.20), (0.10, 0.36, -0.10, 0.24), (-0.08, 0.66, -0.22, 0.28)): f.put('smoke', ball((dx, 0.8 + dy, dz), r, r, r, 6, 4), (0.17, 0.16, 0.16))
    return f, WHOLE


def renault_ft():
    """French light tank, the first with a turret on top"""
    t = Tank([-0.40, -0.20, 0.0, 0.20, 0.40], 0.095, 0.34, 0.17, 0.86, -0.80, 0.52, (0.46, 0.46, 0.30), 0.98, (0, 0.98, 0.78), (0, 0.84, 0.14))
    t.body([(-0.72, 0.24), (0.60, 0.20), (0.84, 0.44), (0.50, 0.56), (0.40, 0.82), (-0.18, 0.82), (-0.72, 0.60)])
    t.put(moved(box((0, 0, 0), 0.40, 0.05, 0.34), multiply(translation((0, 0.22, -0.96)), rotation(24, 0, 0))), t.color)
    t.round_turret(0.235, 0.82, 1.08, stretch=1.0, top=0.90)
    t.f.put('turret', ball((0, 1.09, 0.14), 0.11, 0.075, 0.11, 7, 3), t.color)
    t.gun(0.36, 0.030, mantlet=(0.15, 0.15, 0.08))
    t.marks(0.14, 0.95, 0.085, 0.236)
    stowage(t, -0.50, 0.68)
    return t.finish()


def a7v():
    """German box on tracks, guns all round"""
    t = Tank([-0.66, -0.40, -0.13, 0.13, 0.40, 0.66], 0.10, 0.36, 0.20, 0.98, -0.98, 0.34, FIELD_GREY, 0.88, (0, 0.52, 1.52), (0, 1.0, 0.0), recoil=0.10)
    t.body([(-1.02, 0.22), (1.02, 0.22), (1.18, 0.52), (1.00, 0.92), (-1.00, 0.92), (-1.18, 0.52)], 0.50)
    t.f.put('turret', box((0, 1.02, 0.0), 0.50, 0.22, 0.50), t.color)
    t.f.put('turret', box((0, 1.03, 0.255), 0.34, 0.045, 0.012), (0.06, 0.06, 0.06))
    t.gun(1.10, 0.034, mantlet=(0.18, 0.18, 0.06))
    for s in (-1, 1):
        for z in (-0.50, 0.50): t.put(tube((s * 0.50, 0.60, z), (s * 0.68, 0.60, z), 0.034, 0.022, 6), GUNMETAL)
        t.panel(s * 0.505, 0.60, 0.0, 0.014, 0.26, 0.26)
        t.panel(s * 0.512, 0.60, 0.0, 0.014, 0.13, 0.13, team=NATION2)
    return t.finish()


# --- Second World War

def sherman():
    """American M4: tall rounded hull, cast turret, three bogies a side"""
    if geometry.LEVEL: return _real('sherman')
    t = Tank([-0.72, -0.48, -0.14, 0.10, 0.44, 0.68], 0.12, 0.43, 0.20, 1.10, -1.06, 0.46, OLIVE, 0.86, (0, 0.95, 1.42), (0, 0.82, 0.04))
    t.body([(-1.06, 0.40), (-0.96, 0.24), (0.86, 0.20), (1.10, 0.38), (1.08, 0.50), (0.68, 0.80), (-0.86, 0.80), (-1.08, 0.66)], 0.36)
    for s in (-1, 1): t.put(box((s * 0.42, 0.64, -0.12), 0.22, 0.30, 1.60), t.color)
    t.round_turret(0.34, 0.80, 1.10, -0.02, 1.22, 0.80)
    t.f.put('turret', box((0, 0.98, -0.42), 0.36, 0.20, 0.22), t.color)
    t.gun(0.42, 0.042, mantlet=(0.36, 0.22, 0.12))
    t.cupola(0.13, 1.09, -0.08); t.machine_gun(0.13, 1.16, -0.02)
    # White star, as on every Allied tank, over a disc in the nation's colour
    for s in (-1, 1):
        where = multiply(translation((s * 0.535, 0.65, 0.02)), rotation(0, 90 * s, 0))
        t.put(moved(plate(ring_points(0.125, 0.125, 9), 0.012), where), WHITE, NATION1)
        star = [(0.10 * cos(pi / 2 + pi * i / 5) * (1 if i % 2 == 0 else 0.42), 0.10 * sin(pi / 2 + pi * i / 5) * (1 if i % 2 == 0 else 0.42)) for i in range(10)]
        t.put(moved(plate(star, 0.020), where), (0.95, 0.95, 0.93))
    stowage(t, -0.94, 0.80)
    return t.finish()


def t34():
    """Soviet T-34/85: sloped on all sides, five large wheels, spare fuel drums"""
    if geometry.LEVEL: return _real('t34')
    t = Tank([-0.76, -0.38, 0.0, 0.38, 0.76], 0.185, 0.42, 0.22, 1.12, -1.14, 0.46, RUSSIAN, 0.86, (0, 0.88, 1.62), (0, 0.74, 0.24))
    t.body([(-1.14, 0.46), (-0.90, 0.22), (0.86, 0.22), (1.14, 0.44), (0.62, 0.74), (-0.72, 0.74)], 0.32)
    for s in (-1, 1): t.put(skin([[(s * 0.54, 0.47, z), (s * 0.34, 0.74, z * 0.86)] for z in (-1.0, 0.86)], close=False, caps=False), t.color)
    t.turret_shell([(-0.17, 0.74), (0.17, 0.74), (0.32, 0.44), (0.32, 0.02), (0.20, -0.34), (-0.20, -0.34), (-0.32, 0.02), (-0.32, 0.44)], 0.74, 1.02, 0.82)
    t.gun(0.66, 0.045, mantlet=(0.26, 0.20, 0.16))
    t.cupola(-0.11, 1.01, 0.02)
    t.marks(0.20, 0.88, 0.085, 0.315)
    for z in (-0.28, -0.72): t.put(tube((-0.47, 0.64, z - 0.16), (-0.47, 0.64, z + 0.16), 0.085, 0.085, 8), scale(t.color, 0.85))
    stowage(t, -0.86, 0.72)
    return t.finish()


def panther():
    """German Panther: long gun, sloped glacis, interleaved wheels, side skirts, dark yellow with green stripes"""
    if geometry.LEVEL: return _real('panther')
    t = Tank([-0.84, -0.60, -0.36, -0.12, 0.12, 0.36, 0.60, 0.84], 0.185, 0.46, 0.24, 1.22, -1.22, 0.46, SAND, 0.86, (0, 0.95, 1.98), (0, 0.80, 0.02), interleaved=True, recoil=0.18)
    t.body([(-1.22, 0.74), (-1.02, 0.24), (0.94, 0.22), (1.22, 0.42), (0.70, 0.80), (-1.10, 0.80)], 0.36)
    for s in (-1, 1):
        t.put(skin([[(s * 0.60, 0.50, z), (s * 0.40, 0.80, z * 0.94)] for z in (-1.14, 0.90)], close=False, caps=False), t.color)
        for i in range(5): t.put(box((s * 0.590, 0.43, -0.80 + 0.40 * i), 0.016, 0.17, 0.37), scale(t.color, 0.92 if i % 2 else 0.80))
        for z in (-0.90, -0.40, 0.10, 0.60): t.put([flat((s * 0.605, 0.51, z), (s * 0.605, 0.51, z + 0.16), (s * 0.408, 0.80, z + 0.06))], (0.34, 0.40, 0.24))
    t.turret_shell([(-0.20, 0.44), (0.20, 0.44), (0.32, 0.18), (0.32, -0.34), (0.22, -0.50), (-0.22, -0.50), (-0.32, -0.34), (-0.32, 0.18)], 0.80, 1.08, 0.80)
    t.gun(0.48, 0.040, brake=1.75, mantlet=(0.40, 0.20, 0.14))
    t.cupola(-0.12, 1.07, -0.16, 0.10, 0.10)
    # Balkenkreuz in the nation's colours
    for s in (-1, 1):
        for w, h, team, x in ((0.21, 0.075, NATION1, 0.318), (0.075, 0.21, NATION1, 0.318), (0.17, 0.035, NATION2, 0.326), (0.035, 0.17, NATION2, 0.326)): t.f.put('turret', box((s * x, 0.93, -0.10), 0.014, h, w), WHITE, team)
    for x in (-0.18, 0.18): t.put(tube((x, 0.56, -1.24), (x, 0.80, -1.28), 0.040, 0.040, 6), IRON)
    stowage(t, -0.86, 0.80)
    return t.finish()


def churchill():
    """British infantry tank: long, low, tracks right round, many little wheels"""
    if geometry.LEVEL: return _real('churchill')
    t = Tank([-0.90 + 0.18 * i for i in range(11)], 0.072, 0.44, 0.20, 1.22, -1.20, 0.56, BRONZE_GREEN, 0.86, (0, 0.94, 1.36), (0, 0.76, 0.12))
    t.body([(-1.06, 0.24), (1.00, 0.24), (1.08, 0.50), (0.84, 0.56), (0.80, 0.76), (-0.62, 0.76), (-1.10, 0.62)], 0.34)
    for s in (-1, 1): t.put(box((s * 0.545, 0.36, 0.0), 0.014, 0.18, 1.70), t.color)
    t.turret_shell([(-0.28, 0.50), (0.28, 0.50), (0.35, 0.36), (0.35, -0.16), (0.27, -0.28), (-0.27, -0.28), (-0.35, -0.16), (-0.35, 0.36)], 0.76, 1.10, 0.94)
    t.gun(0.46, 0.040, brake=1.6, mantlet=(0.26, 0.26, 0.08))
    t.cupola(0.14, 1.10, 0.02)
    t.marks(0.12, 0.93, 0.095, 0.352)
    stowage(t, -0.80, 0.70)
    return t.finish()


def chi_ha():
    """Japanese Type 97: small, riveted, hoop aerial round the turret, bands of camouflage"""
    if geometry.LEVEL: return _real('chi_ha')
    t = Tank([-0.66, -0.38, -0.12, 0.14, 0.40, 0.66], 0.135, 0.38, 0.18, 1.02, -1.00, 0.44, (0.56, 0.50, 0.30), 0.92, (0.04, 0.90, 0.98), (0.04, 0.76, 0.10))
    t.body([(-1.00, 0.40), (-0.86, 0.22), (0.84, 0.22), (1.00, 0.42), (0.62, 0.54), (0.46, 0.76), (-0.52, 0.76), (-0.96, 0.62)], 0.32)
    for s in (-1, 1): t.put(box((s * 0.36, 0.60, -0.08), 0.14, 0.22, 1.0), t.color)
    for z, c in ((-0.40, (0.34, 0.38, 0.22)), (0.18, (0.44, 0.28, 0.17))):
        for s in (-1, 1): t.put(box((s * 0.434, 0.60, z), 0.012, 0.20, 0.20), c)
    t.round_turret(0.29, 0.76, 1.02, stretch=1.05, top=0.88)
    t.gun(0.40, 0.036, mantlet=(0.20, 0.17, 0.10))
    for i in range(10):
        a, b = 2 * pi * i / 10, 2 * pi * (i + 1) / 10
        t.f.put('turret', tube((0.04 + 0.33 * cos(a), 1.10, 0.10 + 0.34 * sin(a)), (0.04 + 0.33 * cos(b), 1.10, 0.10 + 0.34 * sin(b)), 0.014, 0.014, 4, caps=False), GUNMETAL)
    t.marks(0.10, 0.90, 0.090, 0.318)
    stowage(t, -0.72, 0.70)
    return t.finish()


def char_b1():
    """French Char B1 bis: great tracks, a small turret and a howitzer in the hull"""
    if geometry.LEVEL: return _real('char_b1')
    t = Tank([-0.76, -0.54, -0.32, -0.10, 0.12, 0.34, 0.56, 0.78], 0.095, 0.42, 0.20, 1.18, -1.14, 0.64, (0.40, 0.46, 0.34), 0.86, (0, 1.14, 0.96), (0, 0.92, 0.18))
    t.body([(-1.04, 0.26), (0.96, 0.24), (1.14, 0.46), (0.96, 0.66), (0.56, 0.92), (-0.38, 0.92), (-1.06, 0.72)], 0.33)
    for s in (-1, 1): t.put(box((s * 0.528, 0.38, 0.0), 0.014, 0.30, 1.76), scale(t.color, 0.9))
    t.put(tube((0.16, 0.52, 0.92), (0.16, 0.54, 1.34), 0.050, 0.042, 7), GUNMETAL)
    t.round_turret(0.25, 0.92, 1.20, stretch=1.1, top=0.84)
    t.cupola(0, 1.19, 0.12, 0.10, 0.09)
    t.gun(0.44, 0.032, mantlet=(0.18, 0.16, 0.10))
    t.marks(0.18, 1.06, 0.080, 0.245)
    t.put(box((-0.535, 0.40, 0.45), 0.012, 0.22, 0.30), (0.52, 0.36, 0.20))
    stowage(t, -0.80, 0.82)
    return t.finish()


# --- After 1945

def _mbt(color, muzzle_z=1.86, wheels=7, **kw): return Tank([-0.84 + 1.68 * i / (wheels - 1) for i in range(wheels)], 0.145 if wheels > 6 else 0.155, 0.46, 0.24, 1.20, -1.24, 0.46, color, 0.88, (0, 0.86, muzzle_z), (0, 0.70, 0.0), recoil=0.16, **kw)


def _skirts(t, low=0.24, high=0.62, color=None, panels=6, nation=None):
    for s in (-1, 1):
        for i in range(panels):
            z = -0.95 + 1.9 * (i + 0.5) / panels
            t.put(box((s * 0.592, (low + high) / 2, z), 0.018, high - low, 1.9 / panels - 0.02), WHITE if i == nation else (color or t.color), NATION1 if i == nation else PLAIN)


def abrams():
    """M1: flat, angular turret, desert sand, turbine grille at the back"""
    if geometry.LEVEL: return _real('abrams')
    t = _mbt(SAND)
    t.body([(-1.24, 0.70), (-1.14, 0.26), (0.98, 0.24), (1.26, 0.46), (0.76, 0.66), (-1.20, 0.70)], 0.36)
    for s in (-1, 1): t.put(box((s * 0.46, 0.63, -0.16), 0.26, 0.10, 2.02), t.color)
    _skirts(t, nation=2)
    t.turret_shell([(-0.20, 0.70), (0.20, 0.70), (0.46, 0.36), (0.48, -0.62), (-0.48, -0.62), (-0.46, 0.36)], 0.70, 0.95, 0.90)
    t.gun(0.60, 0.044, sleeve=0.62, mantlet=(0.24, 0.18, 0.16))
    t.cupola(-0.18, 0.95, -0.06, 0.10, 0.06); t.machine_gun(-0.18, 0.99, 0.0); t.cupola(0.18, 0.95, -0.10, 0.08, 0.04)
    t.f.put('turret', box((0, 0.84, -0.70), 0.80, 0.16, 0.13), scale(t.color, 0.7))
    t.f.put('turret', box((0.24, 0.88, -0.74), 0.30, 0.14, 0.12), WHITE, NATION1)
    t.put(box((0, 0.56, -1.245), 0.60, 0.18, 0.02), (0.20, 0.19, 0.18))
    return t.finish()


def leopard():
    """Leopard 2A6: arrow-shaped add-on armour, very long gun, three-colour camouflage"""
    if geometry.LEVEL: return _real('leopard')
    green, brown = (0.30, 0.38, 0.24), (0.36, 0.25, 0.17)
    t = _mbt(green, 2.10)
    t.body([(-1.24, 0.68), (-1.14, 0.26), (0.96, 0.24), (1.26, 0.44), (0.72, 0.68), (-1.20, 0.68)], 0.36)
    for s in (-1, 1): t.put(box((s * 0.46, 0.62, -0.16), 0.26, 0.10, 2.02), t.color)
    _skirts(t, nation=2)
    t.turret_shell([(-0.07, 0.80), (0.07, 0.80), (0.44, 0.30), (0.42, -0.66), (-0.42, -0.66), (-0.44, 0.30)], 0.70, 0.97, 0.88)
    t.gun(0.70, 0.042, sleeve=0.68, mantlet=(0.20, 0.16, 0.14))
    for s in (-1, 1):
        t.f.put('turret', box((s * 0.395, 0.86, -0.24), 0.014, 0.17, 0.26), brown)
        t.put(box((s * 0.604, 0.44, -0.62), 0.010, 0.34, 0.24), brown)
        t.put(box((s * 0.604, 0.44, 0.62), 0.010, 0.34, 0.20), (0.14, 0.14, 0.14))
    t.put(box((0.12, 0.70, 0.74), 0.34, 0.012, 0.22), brown)
    t.cupola(-0.15, 0.97, -0.10, 0.09, 0.05); t.machine_gun(0.16, 0.97, -0.12)
    t.f.put('turret', tube((-0.12, 0.97, 0.14), (-0.12, 1.09, 0.14), 0.05, 0.05, 7), scale(t.color, 0.8))
    t.f.put('turret', box((0, 0.84, -0.72), 0.70, 0.16, 0.12), WHITE, NATION1)
    for s in (-1, 1):
        for w, h, team, x in ((0.15, 0.052, NATION1, 0.412), (0.052, 0.15, NATION1, 0.412), (0.12, 0.024, NATION2, 0.419), (0.024, 0.12, NATION2, 0.419)): t.f.put('turret', box((s * x, 0.86, -0.50), 0.012, h, w), WHITE, team)
    return t.finish()


def t90():
    """T-90: low round turret studded with reactive bricks, red eyes either side of the gun, fuel drums"""
    if geometry.LEVEL: return _real('t90')
    t = _mbt(RUSSIAN, 1.80, 6)
    t.body([(-1.18, 0.62), (-1.10, 0.26), (0.96, 0.24), (1.22, 0.42), (0.70, 0.60), (-1.14, 0.62)], 0.36)
    for s in (-1, 1): t.put(box((s * 0.46, 0.60, -0.10), 0.26, 0.08, 1.96), t.color)
    _skirts(t, 0.30, 0.60, (0.18, 0.19, 0.17), nation=2)
    t.round_turret(0.37, 0.62, 0.86, 0.0, 1.05, 0.76)
    for i in range(7):
        a = (30 + 20 * i) * pi / 180
        t.f.put('turret', moved(box((0, 0, 0), 0.12, 0.13, 0.05), multiply(translation((0.385 * cos(a), 0.76, 0.40 * sin(a))), rotation(-24, 90 - a * 180 / pi, 0))), scale(t.color, 1.18))
    for x in range(-2, 3): t.put(moved(box((0, 0, 0), 0.13, 0.035, 0.18), multiply(translation((x * 0.14, 0.535, 0.96)), rotation(20, 0, 0))), scale(t.color, 1.18))
    t.gun(0.40, 0.042, sleeve=0.62, mantlet=(0.16, 0.14, 0.12))
    for s in (-1, 1): t.f.put('turret', box((s * 0.17, 0.80, 0.44), 0.10, 0.09, 0.07), (0.62, 0.12, 0.10))
    t.cupola(0.14, 0.86, -0.06, 0.10, 0.07); t.machine_gun(0.14, 0.92, 0.0)
    for s in (-1, 1): t.put(tube((s * 0.04, 0.60, -1.26), (s * 0.40, 0.60, -1.26), 0.095, 0.095, 8), scale(t.color, 0.85))
    t.f.put('turret', box((0, 0.78, -0.42), 0.46, 0.13, 0.12), WHITE, NATION1)
    return t.finish()


def type99():
    """Chinese Type 99: six wheels, an angular turret with arrow-shaped add-on armour, digital green and brown"""
    if geometry.LEVEL: return _real('type99')
    green, brown = (0.40, 0.44, 0.28), (0.42, 0.33, 0.20)
    t = _mbt(green, 1.94, 6)
    t.body([(-1.20, 0.64), (-1.10, 0.26), (0.96, 0.24), (1.24, 0.42), (0.70, 0.62), (-1.16, 0.64)], 0.36)
    for s in (-1, 1): t.put(box((s * 0.46, 0.60, -0.12), 0.26, 0.09, 2.00), t.color)
    _skirts(t, 0.24, 0.60, nation=2)
    t.turret_shell([(-0.09, 0.64), (0.09, 0.64), (0.40, 0.24), (0.36, -0.40), (0.26, -0.58), (-0.26, -0.58), (-0.36, -0.40), (-0.40, 0.24)], 0.64, 0.90, 0.86)
    for s in (-1, 1):
        # Wedges either side of the gun, crates and grenade launchers on the flanks
        t.f.put('turret', geometry.outward(skin([[(s * 0.07, 0.66, 0.62), (s * 0.07, 0.84, 0.56)], [(s * 0.26, 0.66, 0.46), (s * 0.26, 0.86, 0.40)], [(s * 0.42, 0.66, 0.20), (s * 0.40, 0.86, 0.18)]], close=False, caps=False), (0, 0.75, 0)), scale(green, 1.06))
        for i in range(5): t.f.put('turret', tube((s * 0.36, 0.76, 0.06 - 0.055 * i), (s * 0.43, 0.81, 0.09 - 0.055 * i), 0.020, 0.020, 8), GUNMETAL)
        for i, (y, z, w, h) in enumerate(((0.42, -0.70, 0.20, 0.14), (0.50, 0.10, 0.16, 0.10), (0.36, 0.66, 0.22, 0.12), (0.46, -0.16, 0.10, 0.16))): t.put(box((s * 0.604, y, z), 0.008, h, w), brown)
        t.put(box((s * 0.30, 0.655, -0.90), 0.20, 0.03, 0.22), brown)
    t.gun(0.52, 0.042, sleeve=0.62, mantlet=(0.16, 0.15, 0.12))
    t.cupola(-0.14, 0.90, -0.08, 0.10, 0.07); t.machine_gun(-0.14, 0.95, -0.02); t.cupola(0.15, 0.90, -0.06, 0.08, 0.04)
    t.f.put('turret', box((0.14, 0.95, 0.20), 0.13, 0.10, 0.11), scale(green, 0.8))
    t.f.put('turret', box((0, 0.78, -0.64), 0.56, 0.15, 0.13), WHITE, NATION1)
    return t.finish()


def challenger():
    """Challenger 2: long wedge turret, smoke dischargers, desert and black"""
    if geometry.LEVEL: return _real('challenger')
    t = _mbt((0.66, 0.58, 0.40), 1.90, 6)
    t.body([(-1.26, 0.66), (-1.14, 0.26), (0.96, 0.24), (1.24, 0.48), (0.74, 0.68), (-1.22, 0.70)], 0.36)
    for s in (-1, 1): t.put(box((s * 0.46, 0.62, -0.16), 0.26, 0.10, 2.02), t.color)
    _skirts(t, 0.18, 0.62, nation=2)
    t.turret_shell([(-0.13, 0.66), (0.13, 0.66), (0.42, 0.20), (0.44, -0.58), (0.34, -0.72), (-0.34, -0.72), (-0.44, -0.58), (-0.42, 0.20)], 0.70, 0.95, 0.84)
    t.gun(0.54, 0.042, sleeve=0.60, mantlet=(0.20, 0.17, 0.14))
    for s in (-1, 1):
        for i in range(4): t.f.put('turret', tube((s * 0.30, 0.84, 0.36 - 0.05 * i), (s * 0.40, 0.90, 0.42 - 0.05 * i), 0.022, 0.022, 5), GUNMETAL)
        t.f.put('turret', box((s * 0.405, 0.82, -0.20), 0.014, 0.15, 0.28), (0.18, 0.17, 0.16))
    t.cupola(-0.16, 0.95, -0.08, 0.10, 0.06); t.machine_gun(0.17, 0.95, -0.10)
    t.f.put('turret', box((0, 0.84, -0.78), 0.56, 0.15, 0.12), WHITE, NATION1)
    return t.finish()


def leclerc():
    """AMX Leclerc: compact, with a long bustle"""
    if geometry.LEVEL: return _real('leclerc')
    t = _mbt((0.36, 0.42, 0.28), 1.92, 6)
    t.body([(-1.20, 0.66), (-1.10, 0.26), (0.96, 0.24), (1.24, 0.44), (0.74, 0.66), (-1.16, 0.66)], 0.36)
    for s in (-1, 1): t.put(box((s * 0.46, 0.61, -0.14), 0.26, 0.10, 1.98), t.color)
    _skirts(t, 0.22, 0.62, nation=2)
    t.turret_shell([(-0.20, 0.52), (0.20, 0.52), (0.40, 0.30), (0.40, -0.70), (-0.40, -0.70), (-0.40, 0.30)], 0.70, 0.94, 0.94)
    t.gun(0.50, 0.042, sleeve=0.64, mantlet=(0.18, 0.17, 0.12))
    t.f.put('turret', box((-0.20, 0.98, 0.24), 0.15, 0.10, 0.16), scale(t.color, 0.8))
    t.cupola(0.14, 0.94, -0.04, 0.10, 0.07); t.machine_gun(0.14, 1.00, -0.02)
    for s in (-1, 1):
        t.f.put('turret', box((s * 0.402, 0.82, -0.36), 0.014, 0.16, 0.26), (0.34, 0.24, 0.16))
        t.put(box((s * 0.604, 0.42, -0.62), 0.010, 0.34, 0.24), (0.16, 0.16, 0.15))
    t.f.put('turret', box((0, 0.83, -0.76), 0.66, 0.15, 0.12), WHITE, NATION1)
    return t.finish()


def _cage(points, r, color): return [t for a, b in zip(points, points[1:]) for t in tube(a, b, r, r, 4)]


def ifv(east=False):
    """Infantry fighting vehicle: Bradley, or a BMP with its boat bow"""
    if geometry.LEVEL: return _real('carrier_east' if east else 'carrier_west')
    color = RUSSIAN if east else SAND
    t = Tank([-0.72, -0.44, -0.16, 0.12, 0.40, 0.68], 0.135, 0.40, 0.18, 1.06, -1.02, 0.42, color, 0.92, (0.0, 0.98 if not east else 0.86, 1.02), (0.0, 0.84 if not east else 0.70, 0.02), moments=((0.20, 0.26), (0.32, 0.38), (0.44, 0.50), (0.56, 0.62)), recoil=0.05)
    if east: t.body([(-1.06, 0.68), (-1.00, 0.26), (0.80, 0.24), (1.22, 0.54), (0.80, 0.66), (0.20, 0.70)], 0.50)
    else: t.body([(-1.04, 0.84), (-1.00, 0.26), (0.92, 0.24), (1.12, 0.44), (0.62, 0.80), (0.30, 0.84)], 0.50)
    y = t.turret[1]
    t.round_turret(0.26, y, y + 0.20, stretch=1.1, top=0.82)
    t.gun(0.26, 0.024, mantlet=(0.16, 0.13, 0.10))
    t.f.put('turret', box((0.30, y + 0.13, 0.02), 0.11, 0.17, 0.50), scale(color, 0.85))
    t.cupola(-0.10, y + 0.20, -0.04, 0.08, 0.05)
    for s in (-1, 1):
        t.panel(s * 0.506, 0.54, -0.44, 0.014, 0.20, 0.30)
        t.panel(s * 0.512, 0.54, -0.44, 0.014, 0.10, 0.15, team=NATION2)
        t.put(box((s * 0.18, y + 0.02, -0.68), 0.26, 0.03, 0.42), scale(color, 1.12))
    stowage(t, -0.98, y - 0.02)
    return t.finish()


def rocket_launcher():
    """M270: twelve rockets in a box, on tracks"""
    if geometry.LEVEL: return _real('rocket_box')
    color = OLIVE
    t = Tank([-0.72, -0.44, -0.16, 0.12, 0.40, 0.68], 0.135, 0.40, 0.18, 1.06, -1.02, 0.42, color, 0.92, (0, 1.42, 0.56), (0, 0.66, -0.36), moments=((0.16, 0.24), (0.32, 0.40), (0.48, 0.56), (0.64, 0.72)), recoil=0.02)
    t.body([(-1.06, 0.60), (-1.00, 0.26), (0.92, 0.24), (1.14, 0.44), (1.10, 0.62)], 0.50)
    t.body([(0.34, 0.60), (1.08, 0.60), (1.02, 0.84), (0.84, 1.04), (0.38, 1.04)], 0.48)
    t.put(moved(box((0, 0, 0), 0.80, 0.17, 0.016), multiply(translation((0, 0.945, 0.945)), rotation(-42, 0, 0))), (0.16, 0.22, 0.28))
    for s in (-1, 1): t.put(box((s * 0.486, 0.90, 0.62), 0.012, 0.15, 0.24), (0.16, 0.22, 0.28)); t.panel(s * 0.506, 0.45, 0.0, 0.014, 0.16, 0.34)
    lay = lambda solid: moved(solid, multiply(translation((0, 0.94, -0.42)), rotation(-26, 0, 0)))
    t.f.put('turret', tube((0, 0.60, -0.42), (0, 0.74, -0.42), 0.26, 0.24, 9), scale(color, 0.8))
    t.f.put('turret', lay(box((0, 0, 0.12), 0.86, 0.38, 1.20)), color)
    t.f.put('turret', lay(box((0, 0.195, 0.12), 0.88, 0.012, 0.30)), WHITE, NATION1)
    for i in range(6):
        for row in (-0.095, 0.095):
            x = -0.33 + 0.132 * i
            t.f.put('turret', lay(tube((x, row, 0.70), (x, row, 0.728), 0.052, 0.052, 7)), (0.10, 0.10, 0.10))
            t.f.put('turret', lay(tube((x, row, 0.72), (x, row, 0.77), 0.030, 0.0, 6)), (0.80, 0.30, 0.18))
    guns.muzzle_flash(t.f, (0, 1.30, 0.40), 1.2, toward=(0, 0.44, 0.90))
    # Two rockets on their way
    for x in (-0.2, 0.2):
        a, b = (x, 1.62, 1.05), (x, 1.74, 1.30)
        t.f.put('flash', tube(a, b, 0.034, 0.030, 6), (0.86, 0.86, 0.84))
        t.f.put('flash', tube(a, (x, 1.44, 0.68), 0.045, 0.0, 6), guns.FIRE)
    return t.finish()


class Truck(Tank):
    """Six wheels on tyres instead of tracks"""
    def _tracks(self):
        f, r, w, y = self.f, self.r, self.track / 2, self.r + 0.03
        for i, z in enumerate(self.axles):
            bone = f'axle{i}'
            self.put(tube((-self.half, y, z), (self.half, y, z), 0.035, 0.035, 8), scale(self.color, 0.5))
            for s in (-1, 1):
                x = s * self.half
                # Rounded shoulders, bars of tread, a dished rim with nuts
                f.put(bone, smooth(tube((x - w * 0.70, y, z), (x - w, y, z), r * 0.97, r * 0.84, 20) + tube((x - w * 0.70, y, z), (x + w * 0.70, y, z), r * 0.97, r * 0.97, 20, caps=False) + tube((x + w * 0.70, y, z), (x + w, y, z), r * 0.97, r * 0.84, 20)), RUBBER)
                for k in range(16):
                    f.put(bone, moved(box((0, r * 0.98, 0), w * 1.7, r * 0.07, r * 0.15), multiply(translation((x, y, z)), rotation(k * 22.5, 0, 0))), scale(RUBBER, 0.8))
                side = lambda out, a, b, sides=14: tube((x + s * w * out, y, z), (x + s * w * (out + 0.05), y, z), r * a, r * b, sides)
                f.put(bone, side(0.99, 0.60, 0.56), self.color)
                f.put(bone, side(1.03, 0.40, 0.38), scale(self.color, 0.55))
                f.put(bone, tube((x + s * w * 1.05, y, z), (x + s * w * 1.35, y, z), r * 0.22, r * 0.17, 10), scale(self.color, 0.85))
                for k in range(8):
                    a = pi * k / 4
                    f.put(bone, ball((x + s * w * 1.05, y + r * 0.49 * sin(a), z + r * 0.49 * cos(a)), r * 0.06, r * 0.055, r * 0.055, 5, 3), scale(self.color, 0.6))

    def fittings(self): pass


def rocket_truck():
    """BM-21 Grad, also made in China as the Type 81: forty tubes in four rows on a lorry with a long bonnet and six driven wheels"""
    color, glass, dark = RUSSIAN, Metal((0.16, 0.22, 0.28)), scale(RUSSIAN, 0.5)
    t = Truck([0.80, -0.36, -0.80], 0.185, 0.36, 0.15, 1.16, -1.16, 0.42, color, 0.92, (0, 1.42, 0.56), (0, 0.66, -0.56), moments=((0.16, 0.24), (0.32, 0.40), (0.48, 0.56), (0.64, 0.72)), recoil=0.02)
    for s in (-1, 1):
        t.put(box((s * 0.15, 0.36, -0.02), 0.05, 0.09, 2.24), dark)
        # Mudguards arch over the front wheels and run down to the step
        arc = [(0.80 + 0.235 * cos(a), 0.215 + 0.245 * sin(a)) for a in (0.15, 0.6, 1.05, 1.57, 2.1, 2.6)] + [(0.46, 0.27), (0.10, 0.27)]
        x0, x1 = s * 0.24, s * 0.445
        rows = [[(x0, y, z), (x1, y, z), (x1, y - 0.028, z), (x0, y - 0.028, z)] for z, y in arc]
        for near, far in zip(rows, rows[1:]):
            middle = [sum(p[k] for p in near + far) / 8 for k in range(3)]
            t.put(geometry.outward(skin([near, far], close=True), middle), color)
        # Lamps, tanks and boxes along the frame, mud flaps at the back
        t.put(tube((s * 0.345, 0.545, 0.92), (s * 0.345, 0.545, 1.00), 0.034, 0.050, 12), color)
        t.put(tube((s * 0.345, 0.545, 0.998), (s * 0.345, 0.545, 1.004), 0.042, 0.042, 12), Metal((0.86, 0.86, 0.80)))
        t.put(box((s * 0.36, 0.34, -0.03), 0.15, 0.15, 0.20), scale(color, 0.85))
        t.panel(s * 0.437, 0.34, -0.03, 0.010, 0.10, 0.15)
        t.put(box((s * 0.36, 0.24, -1.06), 0.15, 0.20, 0.012), RUBBER)
        # Mirrors
        t.put(tube((s * 0.38, 0.80, 0.42), (s * 0.46, 0.86, 0.46), 0.007, 0.007, 5), GUNMETAL); t.put(box((s * 0.465, 0.86, 0.46), 0.05, 0.085, 0.012), GUNMETAL)
    t.put(box((0, 0.36, 1.13), 0.80, 0.095, 0.05), scale(color, 0.8))
    # Bonnet with a grille of upright slats, cab with a sloping windscreen in two halves
    t.body([(0.40, 0.44), (1.02, 0.42), (1.04, 0.66), (0.98, 0.715), (0.40, 0.76)], 0.235)
    t.put(box((0, 0.55, 1.036), 0.36, 0.19, 0.012), dark)
    for i in range(9): t.put(box((-0.16 + 0.04 * i, 0.55, 1.046), 0.012, 0.19, 0.014), color)
    for s in (-1, 1):
        for i in range(6): t.put(box((s * 0.236, 0.60, 0.56 + 0.05 * i), 0.008, 0.10, 0.018), dark)
    t.body([(-0.04, 0.42), (0.44, 0.42), (0.45, 0.76), (0.36, 1.02), (0.30, 1.055), (0.00, 1.055), (-0.04, 1.02)], 0.375)
    for s in (-1, 1):
        t.put(moved(box((0, 0, 0), 0.32, 0.19, 0.012), multiply(translation((s * 0.175, 0.89, 0.413)), rotation(-19, 0, 0))), glass)
        t.put(box((s * 0.377, 0.89, 0.20), 0.010, 0.17, 0.24), glass)
        t.put(box((s * 0.378, 0.60, 0.20), 0.006, 0.34, 0.006), dark); t.put(box((s * 0.381, 0.72, 0.09), 0.012, 0.016, 0.05), GUNMETAL)
        t.put(box((s * 0.378, 0.60, 0.20), 0.007, 0.13, 0.20), WHITE, NATION1)
        t.put(tube((s * 0.02, 0.80, 0.462), (s * 0.12, 0.92, 0.418), 0.004, 0.004, 4), GUNMETAL)
    t.put(box((0, 0.90, -0.045), 0.46, 0.14, 0.010), glass)
    # Spare wheel behind the cab, platform, and the frame that turns
    t.put(tube((-0.16, 0.66, -0.13), (0.16, 0.66, -0.13), 0.16, 0.16, 16), scale(color, 0.75))
    t.put(box((0, 0.44, -0.64), 0.80, 0.05, 1.00), color)
    for s in (-1, 1): t.put(box((s * 0.37, 0.50, -0.64), 0.06, 0.07, 0.96), scale(color, 0.92))
    turret = lambda *a: t.f.put('turret', *a)
    turret(tube((0, 0.46, -0.56), (0, 0.58, -0.56), 0.27, 0.25, 16), dark)
    lay = lambda solid: moved(solid, multiply(translation((0, 0.94, -0.54)), rotation(-24, 0, 0)))
    for s in (-1, 1): turret(geometry.outward(skin([[(s * 0.20 + d, 0.56, -0.40), (s * 0.20 + d, 0.56, -0.74), (s * 0.20 + d, 0.86, -0.62), (s * 0.20 + d, 0.90, -0.46)] for d in (-0.02, 0.02)]), (s * 0.20, 0.72, -0.55)), color)
    pitch = 0.066
    for row in range(4):
        for i in range(10):
            x, y = pitch * (i - 4.5), pitch * (row - 1.5)
            turret(lay(tube((x, y, -0.56), (x, y, 0.60), 0.031, 0.031, 8, caps=False)), scale(color, 0.94 + 0.05 * ((i + row) % 2)))
            for z, d in ((0.592, 1), (-0.552, -1)): turret(lay(tube((x, y, z), (x, y, z + 0.004 * d), 0.026, 0.026, 8)), (0.05, 0.05, 0.05))
            if (i * 7 + row * 3) % 4: turret(lay(tube((x, y, 0.590), (x, y, 0.618), 0.019, 0.004, 7)), (0.72, 0.36, 0.20))
    for z in (-0.40, 0.02, 0.44): turret(lay(box((0, 0, z), 0.69, 0.292, 0.035)), scale(color, 0.82))
    turret(lay(box((0, 0.150, 0.23), 0.66, 0.010, 0.26)), WHITE, NATION1)
    guns.muzzle_flash(t.f, (0, 1.24, 0.24), 1.2, toward=(0, 0.42, 0.90))
    for x in (-0.2, 0.2):
        a, b = (x, 1.56, 0.95), (x, 1.68, 1.20)
        t.f.put('flash', tube(a, b, 0.026, 0.022, 7), (0.60, 0.62, 0.56))
        t.f.put('flash', tube(a, (x, 1.38, 0.58), 0.045, 0.0, 6), guns.FIRE)
    return t.finish()


def sam_launcher():
    """Tracked launcher with three missiles on rails and a radar"""
    if geometry.LEVEL: return _real('missile_carrier')
    t = Tank([-0.72, -0.44, -0.16, 0.12, 0.40, 0.68], 0.135, 0.40, 0.18, 1.06, -1.02, 0.42, OLIVE, 0.92, (0, 1.66, 0.86), (0, 0.66, -0.14), moments=((0.24, 0.60),), recoil=0.0)
    t.body([(-1.06, 0.62), (-1.00, 0.26), (0.92, 0.24), (1.14, 0.44), (0.90, 0.62)], 0.50)
    for s in (-1, 1): t.panel(s * 0.506, 0.46, 0.0, 0.014, 0.16, 0.34)
    t.put(box((0, 0.68, 0.66), 0.50, 0.12, 0.34), t.color)
    t.f.put('turret', tube((0, 0.60, -0.14), (0, 0.78, -0.14), 0.28, 0.24, 9), scale(t.color, 0.8))
    lay = lambda solid: moved(solid, multiply(translation((0, 0.94, -0.14)), rotation(-34, 0, 0)))
    for x in (-0.24, 0.0, 0.24):
        t.f.put('turret', lay(box((x, -0.02, 0.0), 0.06, 0.06, 1.10)), GUNMETAL)
        for turn in (0, 90): t.f.put('turret', lay(moved(box((0, 0, 0), 0.25, 0.010, 0.13), multiply(translation((x, 0.09, -0.52)), rotation(0, 0, turn + 45)))), WHITE, NATION1)
        t.f.put('turret', lay(moved(loft([(0, -0.66, 0.050, 0.050), (0, 0.42, 0.054, 0.054), (0, 0.62, 0.038, 0.038), (0, 0.78, 0.004, 0.004)], 7), translation((x, 0.09, 0)))), (0.92, 0.92, 0.90))
    t.f.put('turret', moved(plate(ring_points(0.20, 0.13, 10), 0.03, -0.04), multiply(translation((0, 1.00, -0.62)), rotation(-14, 180, 0))), scale(t.color, 1.3))
    t.f.put('turret', tube((0, 0.74, -0.44), (0, 0.98, -0.60), 0.03, 0.025, 5), GUNMETAL)
    guns.muzzle_flash(t.f, (0, 0.80, -0.62), 1.2, toward=(0, -0.3, -0.9))
    t.f.put('flash', moved(loft([(0, -0.5, 0.05, 0.05), (0, 0.42, 0.054, 0.054), (0, 0.70, 0.004, 0.004)], 7), multiply(translation((0.0, 2.05, 1.40)), rotation(-34, 0, 0))), (0.92, 0.92, 0.90))
    t.f.put('flash', moved(tube((0, 0, -0.5), (0, 0, -1.0), 0.06, 0.0, 6), multiply(translation((0.0, 2.05, 1.40)), rotation(-34, 0, 0))), guns.FIRE)
    return t.finish()


def transporter(load):
    """Crawler that carries the parts of the spaceship to the pad"""
    grey = (0.60, 0.62, 0.64)
    t = Tank([-0.72, -0.44, -0.16, 0.12, 0.40, 0.68], 0.135, 0.44, 0.24, 1.06, -1.02, 0.42, grey, 0.96, (0, 0.6, 1.0), (0, 0.6, 0))
    t.put(box((0, 0.50, 0.0), 1.14, 0.12, 2.16), grey)
    for s in (-1, 1):
        t.panel(s * 0.576, 0.50, 0.0, 0.014, 0.09, 1.30)
        for i in range(7): t.put(box((s * 0.40, 0.563, -0.90 + 0.30 * i), 0.20, 0.006, 0.12), (0.92, 0.74, 0.16) if i % 2 else (0.16, 0.16, 0.16))
    t.put(box((-0.36, 0.68, 0.94), 0.32, 0.26, 0.24), grey)
    t.put(box((-0.36, 0.72, 1.065), 0.26, 0.10, 0.012), (0.16, 0.22, 0.28))
    white, dark = (0.93, 0.94, 0.95), (0.20, 0.21, 0.24)
    y = 0.96
    if load == 'booster':
        t.put(loft([(y, -0.92, 0.19, 0.19), (y, -0.80, 0.30, 0.30), (y, 0.62, 0.30, 0.30), (y, 0.94, 0.10, 0.10), (y, 1.00, 0.01, 0.01)], 10), white)
        for z in (-0.62, 0.0, 0.52): t.put(tube((0, y, z), (0, y, z + 0.06), 0.325, 0.325, 10, caps=False), dark)
        t.put(tube((0, y, -0.40), (0, y, -0.12), 0.325, 0.325, 10, caps=False), WHITE, NATION1)
        t.put(tube((0, y, -0.92), (0, y, -1.12), 0.12, 0.22, 9, caps=False), dark)
    elif load == 'engine':
        t.put(tube((0, y + 0.02, 0.20), (0, y + 0.02, 0.66), 0.34, 0.30, 10), white)
        t.put(tube((0, y + 0.02, 0.30), (0, y + 0.02, 0.44), 0.362, 0.356, 10, caps=False), WHITE, NATION1)
        for a in range(4):
            x, h = 0.17 * (1 if a % 2 else -1), 0.17 * (1 if a < 2 else -1)
            t.put(tube((x, y + 0.02 + h, 0.22), (x, y + 0.02 + h, 0.02), 0.06, 0.05, 7), (0.70, 0.50, 0.32))
            t.put(tube((x, y + 0.02 + h, 0.02), (x, y + 0.02 + h, -0.36), 0.05, 0.155, 9, caps=False), dark)
    elif load == 'cockpit':
        t.put(loft([(y - 0.04, -0.62, 0.30, 0.24), (y - 0.04, 0.10, 0.31, 0.25), (y - 0.06, 0.56, 0.20, 0.17), (y - 0.08, 0.84, 0.03, 0.03)], 10), white)
        t.put(ball((0, y + 0.09, 0.30), 0.17, 0.12, 0.24, 8, 4), (0.20, 0.34, 0.46))
        t.put(tube((0, y - 0.04, -0.40), (0, y - 0.04, -0.18), 0.335, 0.337, 10, 0.80, caps=False), WHITE, NATION1)
        for s in (-1, 1): t.put([flat((s * 0.29, y - 0.10, -0.10), (s * 0.54, y - 0.12, -0.58), (s * 0.29, y - 0.10, -0.60))], dark)
        t.put([flat((0, y + 0.20, -0.20), (0, y + 0.44, -0.62), (0, y + 0.18, -0.62))], WHITE, NATION1)
    else:
        for z in (-0.52, 0.0, 0.52):
            t.put(loft([(y - 0.10, z - 0.20, 0.28, 0.16), (y - 0.10, z + 0.20, 0.28, 0.16)], 8), white)
            t.put(ball((0, y - 0.01, z), 0.20, 0.13, 0.17, 8, 4), (0.42, 0.78, 0.86))
            t.put(box((0, y - 0.24, z), 0.62, 0.06, 0.44), dark)
        t.put(box((0, y - 0.05, 0.255), 0.50, 0.10, 0.06), WHITE, NATION1)
        t.put(box((0, y - 0.05, -0.255), 0.50, 0.10, 0.06), WHITE, NATION1)
    for z in (-0.5, 0.45):
        for s in (-1, 1): t.put(moved(box((0, 0, 0), 0.05, 0.26, 0.10), multiply(translation((s * 0.26, 0.66, z)), rotation(0, 0, s * 26))), dark)
    return t.finish()

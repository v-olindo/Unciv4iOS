"""
Field guns of the realistic style with what they are known by. About 0.6 of the real size next to people at 0.92, as guns would fill the tile otherwise.
Crews: drill.served. The front is +z.
"""
from math import cos, pi, radians, sin
import numpy as np
import guns
from figure import NATION1, NATION2, PLAIN
from geometry import Leather, Metal, ball, box, moved, multiply, plate, rotation, scale, smooth, translation, tube, wheel
from guns import BRONZE, GOLD, GUNMETAL, IRON
from kit import WHITE, WOOD
from sculpt import mesh, waves
from vehicles import RUBBER

STEEL, BRASS, BORE = Metal((0.42, 0.42, 0.42)), Metal((0.80, 0.62, 0.30)), (0.02, 0.02, 0.02)


def _spoked(f, x, y, z, r, paint, spokes=12):
    """Wooden wheel with an iron tyre, on the bone of the axle"""
    for s in (-1, 1):
        f.put('axleF', wheel((s * x, y, z), r - 0.008, spokes, 0.050, 0.046, 18), paint)
        f.put('axleF', tube((s * x - 0.026, y, z), (s * x + 0.026, y, z), r, r, 24, caps=False), IRON)
        f.put('axleF', tube((s * x - 0.045, y, z), (s * x + 0.050, y, z), 0.052, 0.046, 12), scale(paint, 0.8)); f.put('axleF', tube((s * x + s * 0.048, y, z), (s * x + s * 0.066, y, z), 0.030, 0.026, 10), IRON)
    f.put('axleF', tube((-x, y, z), (x, y, z), 0.030, 0.030, 10), IRON)


def _tyred(f, x, y, z, r, paint):
    """Pressed steel wheel with a rubber tyre"""
    for s in (-1, 1):
        f.put('axleF', smooth(tube((s * x - 0.045, y, z), (s * x - 0.030, y, z), r * 0.84, r, 20, caps=False) + tube((s * x - 0.030, y, z), (s * x + 0.030, y, z), r, r, 20, caps=False) + tube((s * x + 0.030, y, z), (s * x + 0.045, y, z), r, r * 0.84, 20, caps=False)), RUBBER)
        for k in range(18): f.put('axleF', moved(box((0, r, 0), 0.070, 0.0115, 0.022), multiply(translation((s * x, y, z)), rotation(20 * k, 0, 0))), scale(RUBBER, 0.8))
        for d in (-1, 1):
            f.put('axleF', tube((s * x + d * 0.040, y, z), (s * x + d * 0.022, y, z), r * 0.84, r * 0.34, 18, caps=False), paint)
            f.put('axleF', tube((s * x, y, z), (s * x + d * 0.048, y, z), r * 0.34, r * 0.26, 12), scale(paint, 0.85))
        for k in range(6): f.put('axleF', ball((s * (x + 0.036), y + r * 0.55 * sin(pi * k / 3), z + r * 0.55 * cos(pi * k / 3)), 0.006, 0.020, 0.020, 5, 3), scale(paint, 0.4))
    f.put('axleF', tube((-x, y, z), (x, y, z), 0.032, 0.032, 10), scale(paint, 0.7))
    f.put('axleB', tube((-0.02, 0.10, -0.44), (0.02, 0.10, -0.44), 0.01, 0.01, 3), IRON)


def _rivets(f, points, paint, r=0.0075, bone='frame'):
    for p in points: f.put(bone, ball(p, r, r, r, 4, 3), scale(paint, 0.75))


def _plate(f, outline, at, tilt, paint, turn=0, thick=0.014, rim=True, bone='frame', team=PLAIN):
    """A shield plate from its outline (x, y), leaning back by [tilt] degrees"""
    where = multiply(translation(at), rotation(-tilt, turn, 0))
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1])) < 0: outline = outline[::-1]
    f.put(bone, moved(plate(outline, thick), where), paint, team)
    if rim: _rivets(f, [tuple(np.array(where)[:3, :3] @ np.array((p[0] * 0.93 + sum(q[0] for q in outline) / len(outline) * 0.07, p[1] * 0.95 + sum(q[1] for q in outline) / len(outline) * 0.05, thick / 2 + 0.002)) + np.array(where)[:3, 3]) for a, b in zip(outline, outline[1:] + outline[:1]) for t in (0.1, 0.5, 0.9) for p in [((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1])]], paint, bone=bone)


def _handwheel(f, x, y, z, r, axis='x'):
    ring = [(x, y + r * sin(2 * pi * k / 14), z + r * cos(2 * pi * k / 14)) if axis == 'x' else (x + r * cos(2 * pi * k / 14), y + r * sin(2 * pi * k / 14), z) for k in range(15)]
    for a, b in zip(ring, ring[1:]): f.put('frame', tube(a, b, 0.0065, 0.0065, 5, caps=False), STEEL)
    for k in (0, 5, 9): f.put('frame', tube((x, y, z), ring[k], 0.005, 0.005, 5), STEEL)


def _shells(f, places, long=0.27, r=0.030):
    """Fixed rounds standing on the ground: brass case, driving band, painted shell"""
    for x, z in places:
        f.put('frame', tube((x, 0.0, z), (x, long * 0.62, z), r, r * 0.94, 12), BRASS); f.put('frame', tube((x, 0.0, z), (x, 0.010, z), r * 1.12, r * 1.12, 12), BRASS)
        _head(f, (x, long * 0.62, z), (0, 1, 0), r * 0.90, long * 0.40)


def _head(f, a, d, r, long, bone='frame', put=None):
    put = put or (lambda solid, c: f.put(bone, solid, c))
    p = lambda t: tuple(a[i] + d[i] * long * t for i in range(3))
    put(tube(p(0), p(0.40), r, r, 12), (0.30, 0.33, 0.24)); put(tube(p(0.02), p(0.08), r * 1.04, r * 1.04, 12, caps=False), Metal((0.66, 0.38, 0.22)))
    put(tube(p(0.40), p(0.78), r, r * 0.62, 12, caps=False), (0.30, 0.33, 0.24)); put(tube(p(0.78), p(1.0), r * 0.62, r * 0.10, 10), STEEL)


def loader_shell(p, long=0.36, r=0.034):
    """In the arms of the second man, see drill.CRADLE"""
    a, d = (-0.150, 1.150, 0.262), np.array((1.0, 0.18, -0.03)) / np.linalg.norm((1.0, 0.18, -0.03))
    at = lambda t: tuple(a[i] + d[i] * long * t for i in range(3))
    p.put('torso', tube(at(0), at(0.62), r, r * 0.95, 14), BRASS); p.put('torso', tube(at(-0.01), at(0.02), r * 1.12, r * 1.12, 14), BRASS)
    _head(p, at(0.62), tuple(d), r * 0.90, long * 0.40, put=lambda solid, c: p.put('torso', solid, c))


def field_piece(f, paint=(0.43, 0.47, 0.40)):
    """French 75 mm of 1897: long low cradle that swallowed the recoil, rollers under the muzzle, two-part shield, pole trail with a spade. On rubber tyres, as it served from the 1930s on: the game keeps it from the age of rifles to that of rockets"""
    _tyred(f, 0.44, 0.33, 0.44, 0.33, scale(paint, 0.96))
    f.put('axleB', tube((-0.02, 0.10, -0.44), (0.02, 0.10, -0.44), 0.01, 0.01, 3), IRON)
    tilt = -13
    lay = lambda solid: moved(solid, multiply(translation((0, 0.66, 0.36)), rotation(tilt, 0, 0)))
    b = lambda a, c, r0, r1, color, n=20, y=0.050, **k: f.put('barrel', lay(tube((0, y, a), (0, y, c), r0, r1, n, **k)), color)
    b(-0.32, 0.10, 0.074, 0.070, paint); b(0.10, 0.86, 0.058, 0.042, paint); b(0.86, 0.94, 0.054, 0.050, scale(paint, 0.9)); b(0.939, 0.943, 0.028, 0.028, BORE, 14)
    for z in (0.10, 0.13): b(z, z + 0.012, 0.073, 0.073, STEEL)
    # The rollers it slides on, and the breech with its eccentric screw
    for s in (-1, 1): f.put('barrel', lay(tube((s * 0.030, 0.000, 0.90), (s * 0.062, 0.000, 0.90), 0.024, 0.024, 12)), STEEL)
    b(-0.40, -0.32, 0.092, 0.092, STEEL, 24); b(-0.416, -0.40, 0.066, 0.062, STEEL, 20, 0.040); f.put('barrel', lay(tube((0.0, 0.06, -0.425), (-0.085, 0.10, -0.425), 0.011, 0.013, 8)), STEEL)
    # Cradle with the brake inside
    f.put('frame', lay(box((0, -0.045, 0.20), 0.125, 0.095, 1.06)), scale(paint, 0.92)); f.put('frame', lay(tube((0, -0.045, 0.72), (0, -0.045, 0.80), 0.045, 0.038, 14)), STEEL)
    for z in (-0.20, 0.05, 0.30, 0.55): f.put('frame', lay(box((0, -0.045, z), 0.137, 0.105, 0.018)), scale(paint, 0.8))
    # Carriage: box over the axle, tapering pole, spade
    f.put('frame', box((0, 0.44, 0.40), 0.26, 0.10, 0.20), paint)
    for s in (-1, 1): f.put('frame', tube((s * 0.10, 0.50, 0.30), (s * 0.035, 0.12, -0.86), 0.046, 0.034, 10), paint)
    f.put('frame', box((0, 0.27, -0.42), 0.19, 0.035, 0.05), scale(paint, 0.8)); f.put('frame', box((0, 0.10, -0.90), 0.15, 0.12, 0.06), IRON); f.put('frame', moved(plate([(-0.11, -0.12), (0.11, -0.12), (0.09, 0.05), (-0.09, 0.05)], 0.014), multiply(translation((0, 0.09, -0.94)), rotation(24, 0, 0))), IRON)
    f.put('frame', tube((0, 0.16, -0.86), (0, 0.40, -1.04), 0.016, 0.013, 8), Leather(WOOD))
    # Shield in halves, with a gap for the barrel and shutters for the sight
    for s in (-1, 1):
        _plate(f, [(s * 0.082, -0.24), (s * 0.375, -0.24), (s * 0.375, 0.20), (s * 0.320, 0.27), (s * 0.082, 0.27)], (0, 0.70, 0.545), 9, paint)
        _plate(f, [(s * 0.090, 0.0), (s * 0.310, 0.0), (s * 0.290, 0.085), (s * 0.090, 0.085)], (0, 0.975, 0.500), 30, scale(paint, 1.06), rim=False)
        _plate(f, [(s * 0.330, -0.02), (s * 0.365, -0.02), (s * 0.365, 0.12), (s * 0.330, 0.12)], (0, 0.70, 0.555), 9, WHITE, rim=False, team=NATION1)
        f.put('frame', tube((s * 0.30, 0.86, 0.50), (s * 0.16, 0.50, 0.30), 0.012, 0.012, 7), IRON)
        # Seats on the trail
        f.put('frame', box((s * 0.215, 0.44, 0.02), 0.12, 0.020, 0.11), Leather((0.34, 0.22, 0.13))); f.put('frame', tube((s * 0.085, 0.36, 0.06), (s * 0.215, 0.43, 0.02), 0.012, 0.012, 7), IRON)
    _plate(f, [(-0.045, 0.0), (0.045, 0.0), (0.045, 0.05), (-0.045, 0.05)], (-0.200, 0.805, 0.545), 9, scale(paint, 0.35), rim=False)
    _handwheel(f, -0.130, 0.62, 0.10, 0.070); _handwheel(f, 0.130, 0.58, 0.14, 0.055)
    f.put('frame', tube((-0.105, 0.70, 0.18), (-0.105, 0.86, 0.18), 0.012, 0.012, 8), STEEL); f.put('frame', tube((-0.105, 0.86, 0.13), (-0.105, 0.86, 0.25), 0.018, 0.016, 10), GUNMETAL)
    a = radians(-tilt)
    guns.muzzle_flash(f, (0, 0.66 + 0.05 + 0.94 * sin(a), 0.36 + 0.94 * cos(a)), 1.0, toward=(0, sin(a), cos(a)))
    _shells(f, [(0.62, -0.62), (0.70, -0.60), (0.63, -0.70), (0.71, -0.69), (0.79, -0.64)])


def anti_tank(f, paint=(0.42, 0.44, 0.33)):
    """Low gun of the 1940s: two sloped shields one behind the other, long barrel with a muzzle brake, trail split into two legs, rubber tyres"""
    _tyred(f, 0.43, 0.215, 0.44, 0.215, scale(paint, 0.95))
    y, z0 = 0.50, 0.34
    b = lambda a, c, r0, r1, color, n=18, **k: f.put('barrel', tube((0, y, a), (0, y + 0.012 * (c - a), c), r0, r1, n, **k), color)
    b(0.10, 0.62, 0.052, 0.044, paint); b(0.62, 1.52, 0.038, 0.029, paint)
    for a, c in ((1.52, 1.548), (1.580, 1.606), (1.638, 1.664)): b(a, c, 0.052, 0.052, scale(paint, 0.85))
    b(1.52, 1.66, 0.036, 0.036, scale(paint, 0.7)); b(1.664, 1.668, 0.022, 0.022, BORE, 12)
    f.put('barrel', box((0, y, 0.02), 0.135, 0.135, 0.20), STEEL); f.put('barrel', box((0, y + 0.012, -0.084), 0.075, 0.095, 0.014), scale(GUNMETAL, 1.2)); f.put('barrel', tube((-0.068, y, -0.02), (-0.115, y - 0.06, -0.05), 0.009, 0.011, 7), STEEL)
    f.put('frame', box((0, y - 0.080, 0.42), 0.105, 0.070, 0.80), scale(paint, 0.9)); f.put('frame', tube((0, y + 0.075, 0.20), (0, y + 0.080, 0.70), 0.026, 0.026, 12), scale(paint, 0.85))
    f.put('frame', box((0, 0.30, 0.42), 0.34, 0.12, 0.18), paint)
    # Legs spread wide, with spades and the handles to lift them
    for s in (-1, 1):
        f.put('frame', tube((s * 0.15, 0.28, 0.38), (s * 0.46, 0.055, -0.86), 0.040, 0.030, 10), paint)
        f.put('frame', moved(plate([(-0.075, -0.09), (0.075, -0.09), (0.060, 0.05), (-0.060, 0.05)], 0.014), multiply(translation((s * 0.475, 0.055, -0.92)), rotation(20, s * -14, 0))), IRON)
        f.put('frame', tube((s * 0.42, 0.11, -0.70), (s * 0.47, 0.11, -0.72), 0.009, 0.009, 6), IRON)
        # Shield: a front and a back plate, wings folded back at the sides
        _plate(f, [(s * 0.070, -0.22), (s * 0.360, -0.20), (s * 0.380, 0.10), (s * 0.300, 0.265), (s * 0.150, 0.230), (s * 0.070, 0.245)], (0, 0.50, 0.640), 24, paint)
        _plate(f, [(s * 0.075, -0.20), (s * 0.340, -0.18), (s * 0.355, 0.10), (s * 0.285, 0.240), (s * 0.075, 0.225)], (0, 0.50, 0.600), 24, scale(paint, 0.85), rim=False)
        _plate(f, [(-0.075, -0.185), (0.075, -0.155), (0.065, 0.085), (-0.080, 0.120)], (s * 0.437, 0.50, 0.605), 20, scale(paint, 0.96), turn=s * 42, rim=False)
        _plate(f, [(s * 0.250, -0.120), (s * 0.335, -0.120), (s * 0.335, 0.010), (s * 0.250, 0.010)], (0, 0.50, 0.652), 24, WHITE, rim=False, team=NATION1)
        _plate(f, [(s * 0.272, -0.090), (s * 0.313, -0.090), (s * 0.313, -0.020), (s * 0.272, -0.020)], (0, 0.50, 0.656), 24, WHITE, rim=False, team=NATION2)
    _plate(f, [(-0.30, -0.13), (0.30, -0.13), (0.30, 0.02), (-0.30, 0.02)], (0, 0.265, 0.700), 4, scale(paint, 0.92), rim=False)
    _handwheel(f, -0.150, 0.47, 0.12, 0.060); _handwheel(f, -0.120, 0.42, 0.22, 0.050)
    f.put('frame', tube((-0.110, 0.56, 0.16), (-0.110, 0.60, 0.42), 0.018, 0.020, 10), GUNMETAL)
    guns.muzzle_flash(f, (0, y + 0.015, 1.67), 0.9)
    # Open crate with rounds
    f.put('frame', box((0.66, 0.050, -0.48), 0.20, 0.100, 0.36), (0.45, 0.40, 0.26)); f.put('frame', box((0.66, 0.098, -0.48), 0.165, 0.012, 0.32), (0.16, 0.13, 0.09))
    for x in (0.61, 0.66, 0.71):
        f.put('frame', tube((x, 0.110, -0.62), (x, 0.110, -0.42), 0.022, 0.021, 10), BRASS); _head(f, (x, 0.110, -0.42), (0, 0, 1), 0.020, 0.10)


def anti_aircraft(f, paint=(0.41, 0.44, 0.33)):
    """Bofors 40 mm: cross-shaped platform on jacks, spring round the root of the barrel, flash hider like a funnel, clips of four on top, seats and ring sights for two"""
    for a in (45, 135, 225, 315):
        x, z = 0.66 * cos(radians(a)), 0.62 * sin(radians(a))
        f.put('frame', tube((x * 0.2, 0.135, z * 0.2), (x, 0.120, z), 0.042, 0.032, 10), paint)
        f.put('frame', tube((x, 0.020, z), (x, 0.190, z), 0.018, 0.018, 8), STEEL); f.put('frame', tube((x, 0.0, z), (x, 0.024, z), 0.090, 0.075, 14), paint); f.put('frame', tube((x - 0.045, 0.190, z), (x + 0.045, 0.190, z), 0.008, 0.008, 6), STEEL)
    for y0, y1, r0, r1, c in ((0.10, 0.19, 0.23, 0.21, 1.0), (0.19, 0.22, 0.25, 0.25, 0.8), (0.22, 0.25, 0.23, 0.22, 1.05)): f.put('frame', tube((0, y0, 0), (0, y1, 0), r0, r1, 26), scale(paint, c))
    for s in (-1, 1):
        f.put('frame', moved(plate([(-0.15, 0), (0.15, 0), (0.09, 0.40), (0.04, 0.52), (-0.06, 0.52), (-0.10, 0.40)], 0.026), multiply(translation((s * 0.135, 0.25, 0.0)), rotation(0, 90, 0))), paint)
        f.put('frame', tube((s * 0.115, 0.70, -0.01), (s * 0.165, 0.70, -0.01), 0.050, 0.046, 14), STEEL)
        # Seat, footrest, handwheels and ring sight of each layer
        f.put('frame', tube((s * 0.15, 0.27, -0.02), (s * 0.33, 0.33, -0.10), 0.016, 0.014, 8), IRON); f.put('frame', box((s * 0.34, 0.345, -0.11), 0.14, 0.026, 0.13), Leather((0.30, 0.20, 0.12))); f.put('frame', box((s * 0.34, 0.42, -0.175), 0.14, 0.10, 0.018), paint)
        f.put('frame', tube((s * 0.15, 0.25, 0.10), (s * 0.34, 0.20, 0.20), 0.013, 0.012, 7), IRON); f.put('frame', box((s * 0.34, 0.195, 0.21), 0.13, 0.014, 0.07), IRON)
        f.put('frame', tube((s * 0.15, 0.56, 0.08), (s * 0.235, 0.56, 0.12), 0.012, 0.012, 7), IRON); _handwheel(f, s * 0.24, 0.56, 0.12, 0.060)
        f.put('frame', tube((s * 0.15, 0.74, 0.0), (s * 0.27, 0.92, 0.06), 0.010, 0.010, 7), IRON)
        for r in (0.028, 0.056):
            ring = [(s * 0.27 + r * cos(2 * pi * k / 14), 0.95 + r * sin(2 * pi * k / 14), 0.07) for k in range(15)]
            for a, b in zip(ring, ring[1:]): f.put('frame', tube(a, b, 0.0035, 0.0035, 4, caps=False), GUNMETAL)
        _plate(f, [(s * 0.150, -0.10), (s * 0.400, -0.10), (s * 0.400, 0.10), (s * 0.150, 0.14)], (0, 0.50, 0.235), 8, paint)
        _plate(f, [(s * 0.250, -0.05), (s * 0.350, -0.05), (s * 0.350, 0.05), (s * 0.250, 0.05)], (0, 0.50, 0.247), 8, WHITE, rim=False, team=NATION1)
    lay = lambda solid: moved(solid, multiply(translation((0, 0.70, -0.01)), rotation(-48, 0, 0)))
    b = lambda a, c, r0, r1, color, n=16, **k: f.put('barrel', lay(tube((0, 0, a), (0, 0, c), r0, r1, n, **k)), color)
    f.put('barrel', lay(box((0, 0.000, -0.10), 0.150, 0.165, 0.42)), paint); f.put('barrel', lay(box((0, 0.105, -0.10), 0.095, 0.060, 0.20)), scale(paint, 0.85)); b(-0.40, -0.31, 0.050, 0.058, GUNMETAL)
    b(0.10, 0.17, 0.066, 0.060, scale(paint, 0.9)); b(0.17, 0.46, 0.034, 0.034, GUNMETAL)
    for k in range(11): b(0.175 + 0.026 * k, 0.188 + 0.026 * k, 0.047, 0.047, STEEL, 14)
    b(0.46, 1.02, 0.029, 0.023, paint); b(1.02, 1.12, 0.024, 0.050, GUNMETAL); b(1.115, 1.1205, 0.043, 0.043, BORE, 14)
    # A clip in the tray, another on the way
    for k in range(4):
        for up in (0.155, 0.235): f.put('barrel', lay(tube((0, up, -0.215 + 0.062 * k), (0, up + 0.066, -0.215 + 0.062 * k), 0.020, 0.018, 9)), BRASS)
    f.put('axleF', tube((-0.02, 0.10, 0.44), (0.02, 0.10, 0.44), 0.01, 0.01, 3), GUNMETAL); f.put('axleB', tube((-0.02, 0.10, -0.44), (0.02, 0.10, -0.44), 0.01, 0.01, 3), GUNMETAL)
    a = radians(48)
    guns.muzzle_flash(f, (0, 0.70 + 1.12 * sin(a), -0.01 + 1.12 * cos(a)), 0.7, toward=(0, sin(a), cos(a)))
    for k, (x, z) in enumerate(((0.62, -0.20), (0.62, -0.31), (0.73, -0.25))):
        f.put('frame', box((x, 0.055 + 0.0 * k, z), 0.10, 0.11, 0.095), (0.36, 0.38, 0.26)); f.put('frame', box((x, 0.112, z), 0.104, 0.010, 0.099), (0.28, 0.30, 0.20))


def _sandbag(f, x, y, z, turn, seed, color=(0.60, 0.52, 0.36)):
    """Filled, sagging, tied at one end"""
    def bag(p):
        # A flattened pillow: square in plan, thick in the middle
        d = (np.abs(p[:, 0] / 0.150) ** 3.2 + np.abs(p[:, 2] / 0.082) ** 2.6 + np.abs(p[:, 1] / 0.052) ** 2.4) ** (1 / 2.7)
        return (d - 1) * 0.05 + 0.004 * waves(p * 2.2, seed)
    m = mesh(bag, (-0.18, -0.075, -0.11), (0.18, 0.075, 0.11), 90, 0.012, ('sandbag', seed % 4))
    at = multiply(translation((x, y, z)), rotation(0, turn, 0))
    solid = [tuple((tuple(m.points[i]), tuple(m.normals[i])) for i in t) for t in m.triangles]
    f.put('frame', moved(solid, at), tuple(c * (0.90 + 0.06 * (seed % 4)) for c in color))
    f.put('frame', moved(tube((0.140, 0.0, 0), (0.185, 0.012, 0.004), 0.018, 0.032, 7), at), scale(color, 0.8))


def machine_gun(f, paint=(0.36, 0.38, 0.30)):
    """Water-cooled gun on a low tripod: fluted jacket, spade grips, cloth belt out of a box, hose to the water can, a nest of sandbags"""
    y = 0.445
    b = lambda a, c, r0, r1, color, n=16, **k: f.put('barrel', tube((0, y, a), (0, y, c), r0, r1, n, **k), color)
    b(0.12, 0.60, 0.044, 0.044, paint, 20); b(0.60, 0.625, 0.044, 0.026, paint, 20); b(0.625, 0.70, 0.015, 0.015, GUNMETAL); b(0.700, 0.735, 0.026, 0.030, GUNMETAL); b(0.7345, 0.737, 0.012, 0.012, BORE, 8)
    for k in range(10): b(0.145 + 0.045 * k, 0.163 + 0.045 * k, 0.0475, 0.0475, scale(paint, 0.88), 20)
    f.put('barrel', box((0, y + 0.004, 0.00), 0.066, 0.105, 0.24), GUNMETAL); f.put('barrel', box((0, y + 0.062, 0.01), 0.056, 0.018, 0.20), scale(GUNMETAL, 1.25)); f.put('barrel', box((0, y + 0.090, -0.06), 0.010, 0.050, 0.030), GUNMETAL)
    for s in (-1, 1): f.put('barrel', tube((s * 0.030, y - 0.050, -0.150), (s * 0.030, y + 0.040, -0.150), 0.011, 0.011, 8), Leather(WOOD)); f.put('barrel', tube((s * 0.030, y + 0.034, -0.12), (s * 0.030, y + 0.036, -0.150), 0.006, 0.006, 6), STEEL); f.put('barrel', tube((s * 0.030, y - 0.044, -0.12), (s * 0.030, y - 0.046, -0.150), 0.006, 0.006, 6), STEEL)
    # Belt over the feed into its box
    belt = [(0.036, y + 0.018, 0.03), (0.080, y + 0.014, 0.03), (0.120, y - 0.030, 0.03), (0.140, y - 0.110, 0.03), (0.150, y - 0.180, 0.03)]
    for (x0, y0, z0), (x1, y1, z1) in zip(belt, belt[1:]):
        for t in (0.0, 0.34, 0.67):
            p = (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0)
            f.put('barrel', tube((p[0], p[1], p[2] - 0.040), (p[0], p[1], p[2] + 0.025), 0.0075, 0.0070, 7), BRASS); f.put('barrel', tube((p[0], p[1], p[2] + 0.025), (p[0], p[1], p[2] + 0.046), 0.0062, 0.0015, 6), Metal((0.70, 0.42, 0.26)))
    f.put('frame', box((0.165, 0.160, 0.02), 0.115, 0.190, 0.170), (0.33, 0.35, 0.22)); f.put('frame', box((0.2235, 0.165, 0.02), 0.004, 0.090, 0.090), WHITE, NATION1)
    # Tripod
    f.put('frame', tube((0, 0.330, 0.05), (0, 0.400, 0.05), 0.040, 0.030, 14), paint); f.put('frame', box((0, 0.395, 0.06), 0.085, 0.045, 0.13), scale(paint, 0.85))
    for x, z in ((-0.30, 0.36), (0.30, 0.36), (0.0, -0.44)): f.put('frame', tube((0, 0.335, 0.05), (x, 0.012, z), 0.020, 0.016, 9), paint); f.put('frame', ball((x, 0.012, z), 0.032, 0.014, 0.032, 10, 4), IRON)
    f.put('frame', tube((0, 0.36, 0.02), (0, 0.20, -0.18), 0.010, 0.010, 7), STEEL); _handwheel(f, 0.016, 0.33, -0.06, 0.034)
    # Hose and can
    hose = [(0.020, y - 0.042, 0.56), (0.09, 0.22, 0.60), (0.20, 0.05, 0.52), (0.30, 0.10, 0.42), (0.32, 0.20, 0.38)]
    for a, c in zip(hose, hose[1:]): f.put('frame', tube(a, c, 0.010, 0.010, 7), RUBBER)
    f.put('frame', box((0.34, 0.085, 0.37), 0.075, 0.170, 0.125), (0.31, 0.33, 0.22))
    seed = 0
    for row, count in ((0, 7), (1, 6), (2, 3)):
        for i in range(count):
            a = (i - (count - 1) / 2) * 0.375 + (0 if row < 2 else (-0.75 if i == 0 else 0.75 if i == 2 else 9))
            if a > 8: continue
            seed += 1
            _sandbag(f, 0.84 * sin(a), 0.048 + 0.088 * row, 0.80 * cos(a) - 0.04, a * 57.3 + (6 if seed % 2 else -5), seed)
    f.put('axleF', tube((-0.02, 0.10, 0.44), (0.02, 0.10, 0.44), 0.01, 0.01, 3), GUNMETAL); f.put('axleB', tube((-0.02, 0.10, -0.44), (0.02, 0.10, -0.44), 0.01, 0.01, 3), GUNMETAL)
    guns.muzzle_flash(f, (0, y, 0.74), 0.6)


def rammer(f, x=0.46, z=-0.10):
    """Sponge and rammer on one staff, planted on the ground beside the loader"""
    f.put('frame', tube((x, 0.10, z), (x, 1.30, z), 0.013, 0.013, 9), Leather(WOOD)); f.put('frame', tube((x, 0.0, z), (x, 0.13, z), 0.045, 0.045, 14), Leather(scale(WOOD, 0.8))); f.put('frame', tube((x, 1.27, z), (x, 1.44, z), 0.042, 0.042, 14), (0.86, 0.82, 0.72))

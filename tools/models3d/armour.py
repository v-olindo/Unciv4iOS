"""Armour, helmets, shields and weapons of particular armies. Same conventions as kit.py."""
from math import cos, pi, sin
from g3dj import NATION1, NATION2, PLAIN
from geometry import add, ball, box, flat, moved, multiply, plate, ring_points, rotation, scale, spot as mark, translation, tube
from kit import (BLACK, BRONZE, COPPER, DARK_WOOD, FUR, HAND_L, HAND_R, HIDE, LEATHER, LINEN, STONE, WHITE, WOOD, _in_right_hand, _on_left_arm)

GOLD, SILVER, OBSIDIAN, JADE = (0.95, 0.74, 0.28), (0.82, 0.83, 0.86), (0.14, 0.15, 0.19), (0.30, 0.62, 0.46)
STRAW, WICKER = (0.86, 0.76, 0.50), (0.78, 0.62, 0.36)


# --- Helmets and headgear

def cap_helmet(f, color=BRONZE):
    """Plain bowl with a rolled brim"""
    f.put('head', ball((0, 1.70, -0.004), 0.112, 0.105, 0.120, 8, 4), color)
    f.put('head', tube((0, 1.672, -0.004), (0, 1.695, -0.004), 0.122, 0.120, 8, 1.06, caps=False), color)


def conical_helmet(f, color=BRONZE, flaps=True):
    """Tall Mesopotamian cone with cheek pieces"""
    f.put('head', tube((0, 1.67, -0.004), (0, 1.76, -0.008), 0.118, 0.098, 8, 1.06, caps=False), color)
    f.put('head', tube((0, 1.76, -0.008), (0, 1.94, -0.014), 0.098, 0.008, 8, 1.06), color)
    f.put('head', tube((0, 1.665, -0.004), (0, 1.69, -0.004), 0.123, 0.121, 8, 1.06, caps=False), scale(color, 0.7))
    if flaps:
        for s in (-1, 1): f.put('head', box((s * 0.092, 1.60, 0.01), 0.022, 0.13, 0.085), color)


def _crest(f, color, team, across=False, height=0.10, low=1.79):
    """Brush of horsehair along the helmet, or across it"""
    points = []
    for i in range(6):
        a = 0.35 + (pi - 0.55) * i / 5
        points.append((cos(a) * 0.150, sin(a) * 0.115))
    outer = [(p[0] * 1.65, p[1] * (1 + height / 0.10)) for p in points]
    outline = outer + points[::-1]
    solid = []
    for i in range(5):
        quad = [outer[i], outer[i + 1], points[i + 1], points[i]]
        solid += plate(quad, 0.046)
    turn = 0 if across else -90
    f.put('head', moved(solid, multiply(translation((0, low - 0.10, -0.01)), rotation(0, turn, 0))), color, team)


def corinthian_helmet(f, color=BRONZE, crest=WHITE, team=NATION1):
    """Covers the whole head but for the eyes and a slit over the mouth"""
    f.put('head', ball((0, 1.672, -0.006), 0.116, 0.130, 0.128, 8, 5), color)
    f.put('head', tube((0, 1.54, -0.030), (0, 1.66, -0.012), 0.112, 0.118, 8, 0.95, caps=False), color)
    for s in (-1, 1):
        f.put('head', box((s * 0.056, 1.575, 0.090), 0.070, 0.125, 0.055), color)          # cheeks
        f.put('head', box((s * 0.044, 1.652, 0.116), 0.046, 0.022, 0.020), (0.05, 0.04, 0.04))  # eyes
    f.put('head', box((0, 1.635, 0.124), 0.022, 0.075, 0.022), color)                         # nose guard
    f.put('head', box((0, 1.560, 0.100), 0.020, 0.095, 0.050), (0.05, 0.04, 0.04))
    _crest(f, crest, team)


def comb_helmet(f, color=BRONZE, crest=BRONZE, team=PLAIN):
    """Villanovan: a tall metal comb from front to back"""
    f.put('head', ball((0, 1.695, -0.004), 0.114, 0.108, 0.122, 8, 4), color)
    f.put('head', moved(plate([(-0.17, 0.0), (0.17, 0.0), (0.12, 0.10), (0.0, 0.21), (-0.12, 0.10)], 0.020), multiply(translation((0, 1.745, -0.006)), rotation(0, 90, 0))), crest, team)


def soft_tiara(f, color=(0.93, 0.80, 0.42), band=WHITE, team=NATION2):
    """Persian felt cap with the top flopped over, its flaps wrapped round chin and neck"""
    f.put('head', ball((0, 1.70, -0.012), 0.116, 0.110, 0.124, 8, 4), color)
    f.put('head', ball((0, 1.79, 0.010), 0.070, 0.055, 0.075, 7, 3), color)
    f.put('head', ball((0, 1.80, 0.070), 0.045, 0.040, 0.045, 6, 3), color)
    f.put('head', tube((0, 1.50, -0.01), (0, 1.60, -0.008), 0.115, 0.108, 8, 0.98, caps=False), color)
    f.put('head', tube((0, 1.672, 0), (0, 1.700, -0.004), 0.121, 0.120, 8, 1.04, caps=False), band, team)


def pointed_fur_hat(f, cloth=WHITE, team=NATION1, fur=FUR):
    f.put('head', tube((0, 1.71, -0.01), (0, 1.90, -0.03), 0.104, 0.015, 8), cloth, team)
    f.put('head', tube((0, 1.665, -0.004), (0, 1.735, -0.006), 0.134, 0.126, 8, 1.04), fur)
    f.put('head', ball((0, 1.91, -0.03), 0.026, 0.03, 0.026, 5, 3), GOLD)


def nemes(f, cloth=LINEN, stripe=WHITE, team=NATION1):
    """Striped headcloth with lappets on the chest"""
    f.put('head', ball((0, 1.69, -0.015), 0.118, 0.105, 0.124, 8, 4), cloth)
    f.put('head', tube((0, 1.68, 0), (0, 1.705, -0.003), 0.122, 0.121, 8, 1.03, caps=False), stripe, team)
    for s in (-1, 1):
        f.put('head', moved(plate([(-0.045, -0.22), (0.045, -0.22), (0.055, 0.02), (-0.04, 0.02)], 0.03), multiply(translation((s * 0.108, 1.63, 0.035)), rotation(0, s * 26, 0))), cloth)
        f.put('head', moved(plate([(-0.046, -0.225), (0.046, -0.225), (0.046, -0.17), (-0.046, -0.17)], 0.034), multiply(translation((s * 0.108, 1.63, 0.035)), rotation(0, s * 26, 0))), stripe, team)


def turban(f, cloth=WHITE, team=NATION1, jewel=GOLD):
    f.put('head', ball((0, 1.725, -0.012), 0.138, 0.078, 0.140, 9, 4), cloth, team)
    f.put('head', ball((0.02, 1.765, -0.02), 0.095, 0.060, 0.095, 7, 3), cloth, team)
    f.put('head', ball((0, 1.735, 0.125), 0.024, 0.030, 0.018, 5, 3), jewel)


def wild_hair(f, color):
    """Long, thick and swept back"""
    f.put('head', ball((0, 1.68, -0.022), 0.112, 0.112, 0.118, 7, 4), color)
    f.put('head', ball((0, 1.57, -0.095), 0.112, 0.150, 0.062, 7, 4), color)
    for s in (-1, 1): f.put('head', ball((s * 0.092, 1.58, -0.02), 0.036, 0.110, 0.055, 5, 3), color)


def moustache(f, color):
    for s in (-1, 1): f.put('head', tube((s * 0.006, 1.592, 0.110), (s * 0.062, 1.535, 0.088), 0.017, 0.007, 4), color)


# --- On the body

def bronze_cuirass(f, color=BRONZE, flaps=WHITE, team=NATION1):
    """Bell-shaped breastplate with modelled muscles over leather strips"""
    f.put('torso', tube((0, 1.03, 0), (0, 1.27, 0.012), 0.156, 0.202, 8, 0.74, caps=False) + tube((0, 1.27, 0.012), (0, 1.475, 0), 0.202, 0.130, 8, 0.72), color)
    f.put('torso', tube((0, 1.00, 0), (0, 1.05, 0), 0.180, 0.160, 8, 0.78, caps=False), scale(color, 0.8))
    for s in (-1, 1): f.put('torso', ball((s * 0.075, 1.335, 0.118), 0.072, 0.055, 0.035, 6, 3), color)
    for i in range(9):
        a = 2 * pi * i / 9
        x, z = sin(a), cos(a)
        at = multiply(translation((x * 0.175, 0.92, z * 0.142)), rotation(0, 360 * i / 9, 0))
        f.put('hips', moved(box((0, 0, 0), 0.085, 0.20, 0.016), at), flaps, team)


def greaves(f, color=BRONZE):
    for side, s in (('R', -1), ('L', 1)):
        f.put('shin' + side, tube((s * 0.11, 0.12, -0.004), (s * 0.11, 0.53, 0.004), 0.050, 0.070, 6, caps=False), color)


def quilted_armour(f, color=(0.94, 0.91, 0.82), trim=WHITE, team=NATION1):
    """Mesoamerican ichcahuipilli: knotted cotton, thick as a finger"""
    f.put('torso', tube((0, 0.98, 0), (0, 1.27, 0.01), 0.178, 0.214, 8, 0.78, caps=False) + tube((0, 1.27, 0.01), (0, 1.475, 0), 0.214, 0.130, 8, 0.72), color)
    f.put('hips', tube((0, 1.04, 0), (0, 0.80, 0.01), 0.178, 0.206, 8, 0.80, caps=False), color)
    for y, w in ((1.10, 0.196), (1.24, 0.214)): f.put('torso', tube((0, y, 0.004), (0, y + 0.018, 0.004), w, w + 0.004, 8, 0.80, caps=False), scale(color, 0.72))
    f.put('hips', tube((0, 0.85, 0.01), (0, 0.79, 0.01), 0.208, 0.214, 8, 0.80, caps=False), trim, team)


def linen_corslet(f, color=(0.92, 0.89, 0.80), trim=WHITE, team=NATION1):
    f.put('torso', tube((0, 0.99, 0), (0, 1.27, 0.01), 0.168, 0.204, 8, 0.74, caps=False) + tube((0, 1.27, 0.01), (0, 1.475, 0), 0.204, 0.130, 8, 0.70), color)
    f.put('torso', tube((0, 1.10, 0.004), (0, 1.15, 0.005), 0.188, 0.192, 8, 0.76, caps=False), trim, team)
    for s in (-1, 1): f.put('torso', box((s * 0.105, 1.40, 0.095), 0.065, 0.14, 0.03), trim, team)


def bronze_disc(f, color=BRONZE):
    f.put('torso', moved(plate(ring_points(0.085, 0.085, 9), 0.016, 0.02), translation((0, 1.30, 0.150))), color)
    f.put('torso', box((0.0, 1.38, 0.120), 0.26, 0.030, 0.02), LEATHER)


def long_robe(f, color, team=PLAIN, trim=WHITE, trim_team=NATION1, sleeves=True, dots=None):
    """To the ankles, with wide sleeves"""
    f.put('torso', tube((0, 0.98, 0), (0, 1.27, 0.01), 0.166, 0.206, 8, 0.74, caps=False) + tube((0, 1.27, 0.01), (0, 1.475, 0), 0.206, 0.118, 8, 0.70), color, team)
    f.put('hips', tube((0, 1.05, 0), (0, 0.30, 0.015), 0.168, 0.275, 9, 0.84, caps=False), color, team)
    f.put('hips', tube((0, 0.36, 0.015), (0, 0.27, 0.015), 0.274, 0.286, 9, 0.84, caps=False), trim, trim_team)
    f.put('torso', box((0, 1.24, 0.150), 0.075, 0.42, 0.018), trim, trim_team)
    if sleeves:
        for side, s in (('R', -1), ('L', 1)):
            f.put('arm' + side, tube((s * 0.205, 1.46, 0), (s * 0.24, 1.13, 0), 0.080, 0.078, 6, caps=False), color, team)
            f.put('fore' + side, tube((s * 0.24, 1.17, 0), (s * 0.25, 0.98, 0.01), 0.076, 0.098, 6, caps=False), color, team)
            f.put('fore' + side, tube((s * 0.249, 1.00, 0.01), (s * 0.25, 0.965, 0.01), 0.098, 0.102, 6, caps=False), trim, trim_team)
    if dots:
        for i in range(8):
            a = 2 * pi * (i + 0.5) / 8
            for y, k in ((0.62, 0.222),): f.put('hips', mark((sin(a) * k, y, cos(a) * k * 0.86 + 0.01), (sin(a), 0, cos(a)), 0.032), dots)


def caftan(f, color=WHITE, team=NATION1, trim=FUR):
    """Belted riding coat"""
    f.put('torso', tube((0, 0.98, 0), (0, 1.27, 0.01), 0.164, 0.206, 8, 0.74, caps=False) + tube((0, 1.27, 0.01), (0, 1.475, 0), 0.206, 0.120, 8, 0.70), color, team)
    f.put('hips', tube((0, 1.05, 0), (0, 0.78, 0.0), 0.166, 0.225, 8, 0.90, caps=False), color, team)
    f.put('torso', box((0.02, 1.24, 0.148), 0.050, 0.44, 0.018), trim)
    f.put('torso', tube((0, 1.44, 0), (0, 1.50, 0), 0.115, 0.095, 7, 0.95), trim)
    for side, s in (('R', -1), ('L', 1)):
        f.put('arm' + side, tube((s * 0.205, 1.46, 0), (s * 0.24, 1.12, 0), 0.078, 0.062, 6, caps=False), color, team)
        f.put('fore' + side, tube((s * 0.24, 1.17, 0), (s * 0.25, 0.94, 0.01), 0.062, 0.050, 6, caps=False), color, team)
        f.put('fore' + side, tube((s * 0.25, 0.97, 0.01), (s * 0.25, 0.92, 0.01), 0.056, 0.058, 6, caps=False), trim)


def warpaint(f, color=(0.13, 0.30, 0.55)):
    """Bands and spirals painted on bare skin"""
    for y, r in ((1.12, 0.166), (1.22, 0.186)): f.put('torso', tube((0, y, 0.008), (0, y + 0.028, 0.009), r, r + 0.004, 8, 0.70, caps=False), color)
    for s in (-1, 1): f.put('torso', moved(plate(ring_points(0.045, 0.045, 7), 0.012), translation((s * 0.075, 1.345, 0.118))), color)
    for side, s in (('R', -1), ('L', 1)):
        for y in (1.30, 1.22): f.put('arm' + side, tube((s * 0.226, y, 0), (s * 0.229, y - 0.03, 0), 0.054, 0.053, 6, caps=False), color)
        f.put('fore' + side, tube((s * 0.243, 1.07, 0), (s * 0.245, 1.03, 0), 0.044, 0.043, 6, caps=False), color)
        for y, r in ((0.40, 0.056), (0.32, 0.052)): f.put('shin' + side, tube((s * 0.11, y, 0), (s * 0.11, y - 0.035, 0), r, r - 0.002, 6, caps=False), color)
    f.put('head', box((0, 1.665, 0.098), 0.13, 0.022, 0.026), color)


def flax_skirt(f, color=(0.80, 0.68, 0.40), dark=(0.22, 0.15, 0.10)):
    """Piupiu: strips of rolled flax with dyed bands, on a woven belt"""
    f.put('hips', tube((0, 1.04, 0), (0, 0.98, 0.004), 0.166, 0.180, 9, 0.80, caps=False), WHITE, NATION1)
    for i in range(14):
        a = 2 * pi * i / 14
        x, z = sin(a), cos(a)
        top, low = (x * 0.172, 0.99, z * 0.138), (x * 0.235, 0.60, z * 0.198)
        for k0, k1, c in ((0, 0.35, color), (0.35, 0.55, dark), (0.55, 1.0, color)):
            p, q = (tuple(top[n] + (low[n] - top[n]) * k for n in range(3)) for k in (k0, k1))
            f.put('hips', tube(p, q, 0.030, 0.034, 3, caps=False), c)


def jaguar_suit(f, fur=(0.90, 0.64, 0.24), spot=(0.17, 0.10, 0.06)):
    """Ocelotl: the warrior looks out through the open jaws"""
    f.put('torso', tube((0, 0.98, 0), (0, 1.27, 0.01), 0.158, 0.202, 8, 0.74, caps=False) + tube((0, 1.27, 0.01), (0, 1.475, 0), 0.202, 0.125, 8, 0.72), fur)
    f.put('hips', tube((0, 1.05, 0), (0, 0.85, 0), 0.162, 0.165, 8, 0.80), fur)
    for side, s in (('R', -1), ('L', 1)):
        f.put('arm' + side, tube((s * 0.205, 1.46, 0), (s * 0.24, 1.12, 0), 0.078, 0.060, 6, caps=False), fur)
        f.put('fore' + side, tube((s * 0.24, 1.17, 0), (s * 0.25, 0.94, 0.01), 0.060, 0.048, 6, caps=False), fur)
        f.put('leg' + side, tube((s * 0.095, 0.95, 0), (s * 0.11, 0.49, 0), 0.098, 0.072, 6, caps=False), fur)
        f.put('shin' + side, tube((s * 0.11, 0.52, 0), (s * 0.11, 0.12, -0.01), 0.072, 0.052, 6, caps=False), fur)
        for bone, y, x, r in (('arm', 1.33, 0.222, 0.066), ('arm', 1.22, 0.232, 0.062), ('leg', 0.80, 0.10, 0.088), ('leg', 0.64, 0.105, 0.080), ('shin', 0.36, 0.11, 0.062)):
            for a in (0.3, 2.4, 4.2): f.put(bone + side, mark((s * x + r * sin(a), y + 0.02 * cos(a * 3), r * cos(a)), (sin(a), 0, cos(a)), 0.026), spot)
    for a, y, r in ((0.5, 1.12, 0.176), (-0.5, 1.18, 0.186), (0.1, 1.30, 0.200), (0.9, 1.32, 0.200), (-0.9, 1.34, 0.198), (2.4, 1.20, 0.19), (3.6, 1.30, 0.20), (3.0, 1.10, 0.18)):
        f.put('torso', mark((r * sin(a), y, r * 0.74 * cos(a)), (sin(a), 0, cos(a)), 0.030), spot)
    # Head: skull over the brow, ears, eyes, teeth, and the lower jaw under the chin
    f.put('head', ball((0, 1.715, -0.012), 0.130, 0.112, 0.138, 8, 4), fur)
    f.put('head', ball((0, 1.735, 0.110), 0.080, 0.050, 0.075, 7, 3), fur)
    f.put('head', box((0, 1.752, 0.180), 0.050, 0.030, 0.022), spot)
    f.put('head', ball((0, 1.530, 0.050), 0.085, 0.036, 0.080, 7, 3), fur)
    for s in (-1, 1):
        f.put('head', ball((s * 0.090, 1.825, -0.02), 0.036, 0.044, 0.022, 5, 3), fur)
        f.put('head', ball((s * 0.058, 1.775, 0.110), 0.018, 0.016, 0.016, 5, 3), GOLD)
        f.put('head', tube((s * 0.045, 1.705, 0.160), (s * 0.045, 1.655, 0.158), 0.012, 0.0, 3), WHITE)
        f.put('head', ball((s * 0.075, 1.80, 0.045), 0.020, 0.018, 0.022, 4, 2), spot)
        f.put('head', ball((s * 0.115, 1.72, 0.03), 0.018, 0.022, 0.024, 4, 2), spot)


def skull_trophy(f):
    f.put('hips', ball((0.0, 0.985, 0.165), 0.042, 0.048, 0.040, 6, 3), (0.92, 0.88, 0.78))
    for s in (-1, 1): f.put('hips', box((s * 0.017, 0.990, 0.200), 0.016, 0.018, 0.012), (0.08, 0.06, 0.06))


def fringed_wrap(f, color, team=NATION1, fringe=(0.93, 0.84, 0.62)):
    """Mesopotamian robe wound round the body, with a fringed edge spiralling down"""
    f.put('torso', tube((0, 0.98, 0), (0, 1.27, 0.01), 0.166, 0.206, 8, 0.74, caps=False) + tube((0, 1.27, 0.01), (0, 1.475, 0), 0.206, 0.118, 8, 0.70), color, team)
    f.put('hips', tube((0, 1.05, 0), (0, 0.52, 0.01), 0.168, 0.232, 9, 0.84, caps=False), color, team)
    f.put('hips', tube((0, 0.60, 0.01), (0, 0.47, 0.01), 0.230, 0.246, 9, 0.84, caps=False), fringe)
    f.put('hips', tube((0.02, 0.82, 0.0), (-0.02, 0.74, 0.01), 0.206, 0.214, 9, 0.86, caps=False), fringe)
    f.put('torso', tube((-0.07, 1.10, 0.0), (0.08, 1.16, 0.0), 0.208, 0.212, 8, 0.78, caps=False), fringe)
    for side, s in (('R', -1), ('L', 1)): f.put('arm' + side, tube((s * 0.205, 1.46, 0), (s * 0.232, 1.25, 0), 0.080, 0.072, 6, caps=False), color, team)


# --- Shields

def _shield(f, outline, color, team, rim, at, bulge=0.05, inner=0.88):
    f.hold('foreL', plate(outline, 0.025, bulge), rim, at=at)
    f.hold('foreL', plate([(x * inner, y * inner) for x, y in outline], 0.02, bulge), color, team, at=multiply(at, translation((0, 0, 0.012))))


def boss(f, at, radius=0.075, color=BRONZE, out=0.055): f.hold('foreL', moved(ball((0, 0, 0), radius, radius, 0.05, 7, 3), translation((0, 0, out))), color, at=at)


def hoplon(f, radius=0.36):
    """Deep bronze-rimmed round shield with the city's lambda-like device"""
    at = _on_left_arm(0.0)
    f.hold('foreL', plate(ring_points(radius, radius, 14), 0.03, 0.03), BRONZE, at=at)
    f.hold('foreL', plate(ring_points(radius * 0.85, radius * 0.85, 14), 0.03, 0.10), WHITE, NATION1, at=multiply(at, translation((0, 0, 0.012))))
    for s in (-1, 1):
        bar = [(0.0, 0.17), (s * 0.13, -0.15), (s * 0.075, -0.15), (0.0, 0.05)]
        if s < 0: bar = bar[::-1]
        f.hold('foreL', plate(bar[::-1], 0.03, 0.02), WHITE, NATION2, at=multiply(at, translation((0, 0, 0.085))))


def tower_shield(f, color=WHITE, team=NATION1, rim=LEATHER):
    """Early Mesopotamian: a door of leather with bronze discs"""
    at = _on_left_arm(-0.10)
    _shield(f, [(-0.24, -0.50), (0.24, -0.50), (0.24, 0.44), (-0.24, 0.44)], color, team, rim, at, 0.02)
    for x, y in ((0, 0.24), (0, -0.04), (0, -0.32)): boss(f, multiply(at, translation((x, y, 0))), 0.062, BRONZE, 0.035)


def wicker_shield(f):
    """Figure-of-eight (dipylon) shield of the guard, wicker edged with leather"""
    at = _on_left_arm(-0.02)
    half = [(0.0, 0.46), (0.16, 0.41), (0.25, 0.27), (0.22, 0.13), (0.135, 0.0), (0.22, -0.13), (0.25, -0.27), (0.16, -0.41), (0.0, -0.46)]
    outline = half[::-1] + [(-x, y) for x, y in half[1:-1]]
    _shield(f, outline, WHITE, NATION1, WICKER, at, 0.05, 0.84)
    boss(f, at, 0.085, SILVER, 0.07)


def square_shield(f):
    """Small Pictish shield with a round boss, studs at the corners"""
    at = _on_left_arm(0.04)
    _shield(f, [(-0.21, -0.21), (0.21, -0.21), (0.21, 0.21), (-0.21, 0.21)], WHITE, NATION1, WOOD, at, 0.02, 0.86)
    boss(f, at, 0.08, BRONZE, 0.045)
    for x in (-0.14, 0.14):
        for y in (-0.14, 0.14): boss(f, multiply(at, translation((x, y, 0))), 0.026, BRONZE, 0.030)


def feather_shield(f, radius=0.27):
    """Chimalli: round, feather mosaic, with a hanging fringe"""
    at = _on_left_arm(0.04)
    for i in range(9):
        a = pi + pi * (i + 0.5) / 9
        x, y = cos(a) * radius * 0.92, sin(a) * radius * 0.92
        p = [(x - 0.034, y - 0.15, 0), (x + 0.034, y - 0.15, 0), (x + 0.040, y, 0), (x - 0.040, y, 0)]
        f.hold('foreL', [flat(*p[:3]), flat(p[0], p[2], p[3])], WHITE, NATION2 if i % 2 else NATION1, at=at)
    _shield(f, ring_points(radius, radius, 12), WHITE, NATION1, GOLD, at, 0.03)
    f.hold('foreL', plate(ring_points(radius * 0.60, radius * 0.60, 10), 0.02, 0.02), WHITE, NATION2, at=multiply(at, translation((0, 0, 0.030))))
    f.hold('foreL', plate(ring_points(radius * 0.36, radius * 0.36, 8), 0.02, 0.02), WHITE, NATION1, at=multiply(at, translation((0, 0, 0.044))))


def oval_shield(f, color=WHITE, team=NATION1, rim=LEATHER, spine=True):
    at = _on_left_arm(-0.04)
    _shield(f, ring_points(0.235, 0.44, 12), color, team, rim, at, 0.05)
    if spine: f.hold('foreL', moved(tube((0, -0.40, 0), (0, 0.40, 0), 0.020, 0.020, 5), translation((0, 0, 0.055))), DARK_WOOD, at=at)
    f.hold('foreL', plate(ring_points(0.075, 0.095, 8), 0.02, 0.03), WHITE, NATION2, at=multiply(at, translation((0, 0, 0.060))))


def ragged_shield(f):
    """Boards and rawhide, hacked about"""
    at = _on_left_arm(0.0)
    f.hold('foreL', plate([(-0.24, -0.28), (-0.02, -0.33), (0.20, -0.27), (0.26, -0.02), (0.21, 0.22), (0.03, 0.31), (-0.20, 0.26), (-0.27, 0.02)], 0.03, 0.03), DARK_WOOD, at=at)
    f.hold('foreL', plate([(-0.17, -0.20), (0.12, -0.24), (0.19, 0.0), (0.08, 0.22), (-0.16, 0.18), (-0.21, 0.0)], 0.02, 0.04), WHITE, NATION1, at=multiply(at, translation((0, 0, 0.014))))
    boss(f, at, 0.07, (0.40, 0.38, 0.38), 0.05)


# --- Weapons

def long_spear(f, head=BRONZE, length=1.02, tail=0.78, butt=None, shaft=WOOD, leaf=1.0, tassel=None):
    at = _in_right_hand((4, 0, 3))
    f.hold('foreR', tube((0, -tail, 0), (0, length, 0), 0.018, 0.016, 6), shaft, at=at)
    f.hold('foreR', plate([(-0.014, -0.05), (0.014, -0.05), (0.052 * leaf, 0.06), (0.0, 0.25), (-0.052 * leaf, 0.06)], 0.026), head, at=multiply(at, translation((0, length, 0))))
    if butt: f.hold('foreR', ball((0, -tail + 0.02, 0), 0.036, 0.042, 0.036, 6, 3), butt, at=at)
    if tassel is not None: f.hold('foreR', tube((0, length - 0.17, 0), (0, length - 0.04, 0), 0.058, 0.016, 6), WHITE, tassel, at=at)


def obsidian_lance(f):
    """Tepoztopilli: broad wooden head edged with blades"""
    at = _in_right_hand((4, 0, 3))
    f.hold('foreR', tube((0, -0.70, 0), (0, 0.74, 0), 0.019, 0.018, 6), WOOD, at=at)
    head = [(-0.022, -0.05), (0.022, -0.05), (0.085, 0.08), (0.055, 0.24), (0.0, 0.33), (-0.055, 0.24), (-0.085, 0.08)]
    f.hold('foreR', plate([(x * 1.32, y * 1.06) for x, y in head], 0.012), OBSIDIAN, at=multiply(at, translation((0, 0.74, 0))))
    f.hold('foreR', plate(head, 0.030), DARK_WOOD, at=multiply(at, translation((0, 0.74, 0))))


def macuahuitl(f):
    """Oak paddle with obsidian blades set along both edges"""
    at = _in_right_hand((10, -30, 10))
    f.hold('foreR', tube((0, -0.15, 0), (0, 0.10, 0), 0.020, 0.022, 6), DARK_WOOD, at=at)
    f.hold('foreR', plate([(-0.030, 0.08), (0.030, 0.08), (0.062, 0.24), (0.062, 0.66), (0.0, 0.70), (-0.062, 0.66), (-0.062, 0.24)], 0.034), WOOD, at=at)
    for s in (-1, 1):
        for i in range(5):
            y = 0.24 + i * 0.088
            f.hold('foreR', [flat((s * 0.056, y, 0), (s * 0.102, y + 0.020, 0), (s * 0.102, y + 0.062, 0)), flat((s * 0.056, y, 0), (s * 0.102, y + 0.062, 0), (s * 0.056, y + 0.082, 0))], OBSIDIAN, at=at)


def taiaha(f):
    """Hardwood fighting staff: a flat striking blade above, a carved tongue with a collar of feathers below"""
    at = _in_right_hand((22, -40, 24))
    f.hold('foreR', tube((0, -0.50, 0), (0, 0.30, 0), 0.023, 0.024, 6), DARK_WOOD, at=at)
    f.hold('foreR', plate([(-0.024, 0.28), (0.024, 0.28), (0.048, 0.66), (0.038, 0.86), (-0.038, 0.86), (-0.048, 0.66)], 0.022), DARK_WOOD, at=at)
    f.hold('foreR', tube((0, -0.62, 0), (0, -0.46, 0), 0.050, 0.026, 6), WHITE, NATION1, at=at)
    f.hold('foreR', plate([(-0.012, -0.84), (0.012, -0.84), (0.044, -0.72), (0.030, -0.60), (-0.030, -0.60), (-0.044, -0.72)], 0.032), DARK_WOOD, at=at)
    for s in (-1, 1): f.hold('foreR', ball((s * 0.020, -0.65, 0.018), 0.011, 0.011, 0.008, 5, 3), (0.55, 0.85, 0.75), at=at)


def great_club(f):
    """Tree root studded with stones"""
    at = _in_right_hand((14, 0, 12))
    f.hold('foreR', tube((0, -0.16, 0), (0, 0.34, 0), 0.024, 0.052, 6), DARK_WOOD, at=at)
    f.hold('foreR', ball((0, 0.46, 0), 0.098, 0.155, 0.098, 7, 4), DARK_WOOD, at=at)
    for i in range(7):
        a, y = i * 2.4, 0.38 + 0.024 * i
        base = (0.085 * cos(a), y, 0.085 * sin(a))
        f.hold('foreR', tube(base, add(base, (0.075 * cos(a), 0.018, 0.075 * sin(a))), 0.026, 0.0, 4), (0.80, 0.77, 0.70), at=at)


def back_quiver_and_bow(f):
    """Slung for later: only the guard's spear is in hand"""
    lean = multiply(translation((0.05, 1.26, -0.165)), rotation(0, 0, -28))
    f.put('torso', moved(tube((0, -0.24, 0), (0, 0.22, 0), 0.052, 0.068, 6), lean), WHITE, NATION2)
    for x in (-0.025, 0.02): f.put('torso', moved(box((x, 0.27, 0.0), 0.030, 0.12, 0.012), lean), WHITE, NATION1)
    other = multiply(translation((-0.02, 1.26, -0.205)), rotation(0, 0, 32))
    for s in (1, -1):
        for (y0, x0), (y1, x1) in zip([(0, 0.04), (0.20, 0.10), (0.42, 0.0)], [(0.20, 0.10), (0.42, 0.0), (0.50, 0.04)]):
            f.put('torso', moved(tube((x0, s * y0, 0), (x1, s * y1, 0), 0.020, 0.014, 4), other), WOOD)


def square_beard(f, color=BLACK):
    """Long and curled, cut straight"""
    f.put('head', ball((0, 1.565, 0.050), 0.074, 0.060, 0.062, 6, 3), color)
    f.put('head', moved(box((0, 0, 0), 0.095, 0.15, 0.055), translation((0, 1.475, 0.085))), color)


def hair_with_feathers(f, color=BLACK):
    """Maori topknot with huia-style feathers"""
    f.put('head', ball((0, 1.672, -0.012), 0.096, 0.094, 0.105, 7, 4), color)
    f.put('head', ball((0, 1.790, -0.03), 0.046, 0.046, 0.046, 6, 3), color)
    for lean in (-16, 6):
        at = multiply(translation((0.0, 1.80, -0.05)), rotation(-16, 0, lean))
        f.put('head', moved(plate([(-0.018, 0), (0.018, 0), (0.026, 0.15), (0, 0.19), (-0.026, 0.15)], 0.010), at), (0.12, 0.11, 0.12))
        f.put('head', moved(plate([(-0.024, 0.145), (0.024, 0.145), (0.0, 0.195)], 0.014), at), WHITE)


def moko(f, color=(0.10, 0.14, 0.13)):
    """Facial tattoo: curved lines on cheeks, brow and chin"""
    for s in (-1, 1):
        f.put('head', box((s * 0.050, 1.606, 0.090), 0.036, 0.014, 0.022), color)
        f.put('head', box((s * 0.054, 1.582, 0.082), 0.034, 0.012, 0.022), color)
        f.put('head', moved(box((0, 0, 0), 0.055, 0.012, 0.018), multiply(translation((s * 0.036, 1.690, 0.092)), rotation(0, 0, s * 20))), color)
    f.put('head', box((0, 1.545, 0.075), 0.040, 0.026, 0.024), color)

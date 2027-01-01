"""Armour, helmets, shields and weapons of particular armies. Same conventions as kit.py."""
from math import cos, pi, sin
from figure import NATION1, NATION2, PLAIN
from geometry import Lacquer, Leather, Metal, add, ball, box, flat, moved, multiply, plate, ring_points, rotation, scale, spot as mark, translation, tube
from kit import (BLACK, BRONZE, COPPER, DARK_WOOD, FUR, HAND_L, HAND_R, HIDE, LEATHER, LINEN, STONE, WHITE, WOOD, _in_right_hand, _on_left_arm)

GOLD, SILVER, OBSIDIAN, JADE = Metal((1.0, 0.86, 0.52)), Metal((0.94, 0.93, 0.92)), Lacquer((0.10, 0.10, 0.13)), Lacquer((0.24, 0.50, 0.38))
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
    for s in (-1, 1): f.put('head', tube((s * 0.006, 1.592, 0.110), (s * 0.062, 1.535, 0.088), 0.017, 0.007, 3, caps=False), color)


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


def quilted_armour(f, color=(0.94, 0.91, 0.82), trim=WHITE, team=NATION1, cloth_team=PLAIN):
    """Mesoamerican ichcahuipilli: knotted cotton, thick as a finger"""
    f.put('torso', tube((0, 0.98, 0), (0, 1.27, 0.01), 0.178, 0.214, 8, 0.78, caps=False) + tube((0, 1.27, 0.01), (0, 1.475, 0), 0.214, 0.130, 8, 0.72), color, cloth_team)
    f.put('hips', tube((0, 1.04, 0), (0, 0.80, 0.01), 0.178, 0.206, 8, 0.80, caps=False), color, cloth_team)
    for y, w in ((1.10, 0.196), (1.24, 0.214)): f.put('torso', tube((0, y, 0.004), (0, y + 0.018, 0.004), w, w + 0.004, 8, 0.80, caps=False), scale(color, 0.72), cloth_team)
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


# --- Hats and hair of further cultures

def wool_hood(f, color=(0.44, 0.38, 0.30)):
    f.put('head', ball((0, 1.68, -0.030), 0.122, 0.122, 0.120, 7, 4), color)
    f.put('head', tube((0, 1.76, -0.08), (0, 1.76, -0.19), 0.055, 0.012, 5), color)
    f.put('torso', ball((0, 1.465, -0.01), 0.175, 0.060, 0.135, 7, 3), color)


def fur_cap(f, cloth=WHITE, team=NATION2, fur=FUR):
    """Round cloth cap with a fur edge"""
    f.put('head', ball((0, 1.735, -0.012), 0.112, 0.095, 0.116, 7, 4), cloth, team)
    f.put('head', tube((0, 1.665, -0.004), (0, 1.735, -0.006), 0.134, 0.128, 8, 1.04), fur)


def wool_cap(f):
    """Chullo: knitted, with ear flaps and tassels"""
    f.put('head', ball((0, 1.705, -0.012), 0.114, 0.115, 0.120, 8, 4), WHITE, NATION2)
    f.put('head', tube((0, 1.675, -0.002), (0, 1.710, -0.004), 0.121, 0.119, 8, 1.03, caps=False), WHITE, NATION1)
    f.put('head', ball((0, 1.835, -0.012), 0.026, 0.026, 0.026, 5, 3), (0.95, 0.92, 0.84))
    for s in (-1, 1):
        f.put('head', moved(plate([(-0.050, 0.05), (0.0, -0.11), (0.050, 0.05)], 0.020), multiply(translation((s * 0.108, 1.63, -0.005)), rotation(0, 90, 0))), WHITE, NATION2)
        f.put('head', tube((s * 0.112, 1.53, -0.005), (s * 0.118, 1.43, 0.0), 0.007, 0.016, 4), (0.95, 0.92, 0.84))


def leaf_wreath(f, color=(0.30, 0.52, 0.22)):
    f.put('head', tube((0, 1.705, -0.002), (0, 1.735, -0.006), 0.116, 0.113, 8, 1.03, caps=False), scale(color, 0.7))
    for i in range(12):
        at = multiply(translation((0, 1.71, -0.004)), rotation(0, 30 * i, 0))
        lean = 0.030 if i % 2 else -0.030
        leaf = [flat((-0.028, 0.0, 0.118), (0.028, 0.0, 0.118), (lean, 0.055, 0.128))]
        f.put('head', moved(leaf, at), color)


def felt_hat(f, color=(0.42, 0.30, 0.20)):
    """Low crown and a broad brim turned up at the sides"""
    f.put('head', tube((0, 1.705, 0), (0, 1.720, 0), 0.190, 0.198, 9), color)
    f.put('head', tube((0, 1.715, 0), (0, 1.830, -0.004), 0.112, 0.092, 8), color)
    f.put('head', tube((0, 1.722, 0), (0, 1.750, 0), 0.116, 0.112, 8, caps=False), WHITE, NATION2)


def raccoon_cap(f, fur=(0.46, 0.38, 0.30), dark=(0.20, 0.16, 0.13)):
    f.put('head', ball((0, 1.720, -0.010), 0.124, 0.085, 0.128, 8, 4), fur)
    for i in range(5):
        y = 1.68 - 0.062 * i
        f.put('head', tube((0.055, y, -0.125 - 0.004 * i), (0.055, y - 0.062, -0.129 - 0.004 * i), 0.036, 0.034 if i < 4 else 0.008, 5, caps=False), dark if i % 2 else fur)


def roach(f, color=BLACK):
    """Head plucked at the sides, a stiff crest of hair along the middle"""
    f.put('head', ball((0, 1.665, -0.030), 0.090, 0.092, 0.096, 7, 4), color)
    _crest(f, color, PLAIN, height=0.05, low=1.755)


def standing_feathers(f):
    """Gustoweh: a fitted cap with upright feathers"""
    f.put('head', ball((0, 1.705, -0.012), 0.112, 0.100, 0.118, 8, 4), (0.76, 0.58, 0.38))
    f.put('head', tube((0, 1.675, -0.002), (0, 1.715, -0.004), 0.119, 0.117, 8, 1.03, caps=False), WHITE, NATION2)
    for lean, back in ((-14, -8), (0, 0), (14, -8)):
        at = multiply(translation((-lean * 0.0018, 1.78, -0.015)), rotation(back, 24, -lean))
        f.put('head', moved(plate([(-0.016, 0), (0.016, 0), (0.026, 0.16), (0, 0.23), (-0.026, 0.16)], 0.010), at), WHITE if lean else (0.96, 0.94, 0.90), NATION1 if lean else PLAIN)


def fibre_helmet(f, color=(0.80, 0.66, 0.36)):
    """Mahiole: basketwork cap with a high crest covered in feathers"""
    f.put('head', ball((0, 1.700, -0.008), 0.116, 0.112, 0.124, 8, 4), color)
    _crest(f, WHITE, NATION2, height=0.05, low=1.79)


def slat_armour(f, color=(0.70, 0.54, 0.34)):
    """Wooden rods laced side by side round the chest"""
    for i in range(12):
        a = 2 * pi * (i + 0.5) / 12
        x, z = sin(a), cos(a)
        f.put('torso', tube((x * 0.186, 0.98, z * 0.142), (x * 0.206, 1.38, z * 0.158 + 0.008), 0.044, 0.044, 4, caps=False), scale(color, 1.0 if i % 2 else 0.86))
    for y, r in ((1.08, 0.234), (1.28, 0.246)): f.put('torso', tube((0, y, 0.005), (0, y + 0.024, 0.006), r, r, 8, 0.82, caps=False), LEATHER)


# --- Tools and weapons of further cultures

def _hafted(f, low=-0.20, high=0.50, lean=(8, -90, 8), wood=WOOD):
    at = _in_right_hand(lean)
    f.hold('foreR', tube((0, low, 0), (0, high, 0), 0.019, 0.019, 6), wood, at=at)
    return at


def _axe_head(f, at, y, metal, size=1.0):
    blade = [(-0.045, -0.028), (0.03, -0.034), (0.15, -0.085), (0.165, 0.0), (0.15, 0.070), (0.03, 0.034), (-0.045, 0.028)]
    f.hold('foreR', plate([(a * size, b * size) for a, b in blade], 0.030), metal, at=multiply(at, translation((0, y, 0))))


def battle_axe(f, metal=BRONZE): _axe_head(f, _hafted(f), 0.44, metal)


def felling_axe(f, metal): _axe_head(f, _hafted(f, -0.34, 0.52, (16, -90, 10)), 0.46, metal, 1.15)


def ball_club(f, head=None):
    """Hardwood club with a round head; or a mace, with a head of stone or metal"""
    at = _hafted(f, -0.14, 0.40, (12, 0, 10), DARK_WOOD)
    f.hold('foreR', ball((0, 0.45, 0.02 if head is None else 0), 0.072, 0.072, 0.072, 7, 4), head or DARK_WOOD, at=at)
    if head is None: f.hold('foreR', tube((0, 0.45, 0.08), (0, 0.46, 0.15), 0.020, 0.0, 4), STONE, at=at)
    else: f.hold('foreR', tube((0, 0.36, 0), (0, 0.40, 0), 0.032, 0.040, 6), LEATHER, at=at)


def star_mace(f, metal=BRONZE):
    """Andean champi: six-pointed star on a shaft"""
    at = _hafted(f, -0.20, 0.52, (10, 0, 8))
    points = []
    for i in range(12):
        a, r = 2 * pi * i / 12, 0.115 if i % 2 == 0 else 0.052
        points.append((r * cos(a), r * sin(a)))
    f.hold('foreR', moved(plate(points, 0.050), multiply(rotation(0, 90, 0), rotation(-40, 0, 0))), metal, at=multiply(at, translation((0, 0.44, 0))))


def foot_plough(f):
    """Chaquitaclla: long pole with a foot rest and a narrow blade"""
    x, y, z = HAND_R
    f.hold('foreR', tube((x, 0.58, z + 0.08), (x, 1.62, z - 0.04), 0.022, 0.020, 6), WOOD)
    f.hold('foreR', tube((x - 0.09, 0.78, z + 0.06), (x + 0.10, 0.78, z + 0.06), 0.018, 0.018, 5), WOOD)
    f.hold('foreR', moved(plate([(-0.022, -0.17), (0.022, -0.17), (0.034, 0.05), (-0.034, 0.05)], 0.022), translation((x, 0.56, z + 0.082))), BRONZE)
    f.hold('foreR', tube((x, 1.40, z), (x, 1.52, z + 0.12), 0.016, 0.016, 5), WOOD)


# --- Classical era

def mail_shirt(f, color=Metal((0.50, 0.51, 0.55))):
    """Iron rings to the hips, doubled at the shoulders"""
    f.put('torso', tube((0, 0.98, 0), (0, 1.27, 0.01), 0.170, 0.208, 8, 0.76, caps=False) + tube((0, 1.27, 0.01), (0, 1.475, 0), 0.208, 0.130, 8, 0.72), color)
    f.put('hips', tube((0, 1.04, 0), (0, 0.80, 0.01), 0.170, 0.212, 8, 0.82, caps=False), color)
    f.put('hips', tube((0, 0.82, 0.01), (0, 0.785, 0.01), 0.210, 0.216, 8, 0.82, caps=False), scale(color, 0.65))
    for side, s in (('R', -1), ('L', 1)):
        f.put('arm' + side, tube((s * 0.205, 1.46, 0), (s * 0.232, 1.24, 0), 0.084, 0.070, 6, caps=False), color)
        f.put('torso', box((s * 0.115, 1.42, 0.02), 0.085, 0.10, 0.225), scale(color, 1.12))


def segmented_plate(f, color):
    """Lorica segmentata: hoops of steel on the body, curved plates on the shoulders"""
    for i in range(5):
        y = 1.00 + 0.062 * i
        r = 0.176 + 0.008 * i
        f.put('torso', tube((0, y, 0.004), (0, y + 0.070, 0.006), r + 0.008, r - 0.002, 8, 0.78, caps=False), color)
    f.put('torso', tube((0, 1.30, 0.01), (0, 1.475, 0), 0.208, 0.125, 8, 0.74), color)
    for side, s in (('R', -1), ('L', 1)):
        for i in range(3):
            f.put('arm' + side, tube((s * (0.200 + 0.010 * i), 1.475 - 0.062 * i, 0), (s * (0.210 + 0.010 * i), 1.405 - 0.062 * i, 0), 0.080 + 0.004 * i, 0.094 - 0.004 * i, 7, caps=i == 0), color)
    import geometry
    if geometry.LEVEL:
        for i in range(5):
            y, r = 1.034 + 0.062 * i, 0.176 + 0.008 * i
            for a in (-0.62, -0.30, 0.30, 0.62): f.put('torso', ball(((r + 0.006) * sin(a), y, (r + 0.006) * 0.78 * cos(a) + 0.005), 0.0085, 0.0085, 0.0085, 5, 3), BRONZE)
        for s in (-1, 1):
            for z in (0.045, -0.045): f.put('torso', box((s * 0.095, 1.425, 0.075 + z * 0.4), 0.018, 0.085, 0.012), BRONZE)
        # Focale: the scarf that keeps the plates off the neck
        f.put('torso', ball((0, 1.480, 0.012), 0.092, 0.040, 0.088, 8, 4), (0.62, 0.20, 0.16))
        f.put('torso', ball((0.0, 1.445, 0.092), 0.036, 0.034, 0.026, 6, 3), (0.62, 0.20, 0.16))
    for y in (1.06, 1.18, 1.30): f.put('torso', box((0, y, 0.158 + 0.005 * (y > 1.1)), 0.05, 0.022, 0.016), BRONZE)


def gallic_helmet(f, color=BRONZE):
    """Bowl with a brow band, broad neck guard and hinged cheek pieces"""
    f.put('head', ball((0, 1.700, -0.006), 0.116, 0.112, 0.124, 8, 4), color)
    f.put('head', tube((0, 1.668, 0.004), (0, 1.692, 0.002), 0.128, 0.122, 8, 1.06, caps=False), scale(color, 0.72))
    f.put('head', moved(plate([(-0.115, -0.045), (0.115, -0.045), (0.100, 0.045), (-0.100, 0.045)], 0.014), multiply(translation((0, 1.600, -0.150)), rotation(64, 0, 0))), color)
    for s in (-1, 1): f.put('head', box((s * 0.094, 1.590, 0.022), 0.020, 0.135, 0.090), color)


def spangen_helmet(f, color=Metal((0.62, 0.63, 0.67)), bands=BRONZE):
    """Pointed helmet of plates riveted to a bronze frame, with a nose guard"""
    f.put('head', tube((0, 1.670, -0.004), (0, 1.775, -0.008), 0.120, 0.100, 8, 1.06, caps=False), color)
    f.put('head', tube((0, 1.775, -0.008), (0, 1.880, -0.012), 0.100, 0.006, 8, 1.06), color)
    f.put('head', tube((0, 1.665, -0.004), (0, 1.700, -0.005), 0.127, 0.123, 8, 1.06, caps=False), bands)
    f.put('head', box((0, 1.640, 0.124), 0.022, 0.085, 0.018), bands)
    for a in (0, 90, 180, 270):
        x, z = sin(a * pi / 180), cos(a * pi / 180)
        f.put('head', tube((x * 0.118, 1.70, z * 0.124), (0, 1.878, -0.012), 0.014, 0.008, 3, caps=False), bands)


def scutum(f):
    """Tall curved shield with a spine, an iron boss, and wings painted either side"""
    at = _on_left_arm(-0.06)
    def surface(w, h, out): return [[(w * k, y, out - 0.085 * k * k) for k in (-1, -0.5, 0, 0.5, 1)] for y in (-h, h)]
    from geometry import skin
    f.hold('foreL', skin(surface(0.265, 0.455, 0.050), close=False, caps=False), BRONZE, at=at)
    f.hold('foreL', skin(surface(0.245, 0.435, 0.062), close=False, caps=False), WHITE, NATION1, at=at)
    f.hold('foreL', box((0, 0, 0.066), 0.030, 0.84, 0.014), WHITE, NATION2, at=at)
    from geometry import LEVEL
    up = 0.010 if LEVEL else 0
    for s in (-1, 1):
        for t in (-1, 1):
            wing = [(s * 0.03, t * 0.12, 0.074 + up), (s * 0.19, t * 0.34, 0.032 + up), (s * 0.19, t * 0.20, 0.032 + up), (s * 0.10, t * 0.10, 0.062 + up)]
            f.hold('foreL', [flat(wing[0], wing[1], wing[2]), flat(wing[0], wing[2], wing[3])], WHITE, NATION2, at=at)
    boss(f, at, 0.080, Metal((0.62, 0.63, 0.67)), 0.080)
    import geometry
    if geometry.LEVEL:
        for s in (-1, 1):
            f.hold('foreL', box((0, s * 0.448, 0.022), 0.50, 0.018, 0.022), BRONZE, at=at)
            for y in (-0.36, -0.18, 0.0, 0.18, 0.36): f.hold('foreL', ball((s * 0.243, y, -0.012), 0.012, 0.012, 0.012, 5, 3), BRONZE, at=at)
        for a in range(4): f.hold('foreL', ball((0.060 * cos(pi * a / 2 + 0.78), 0.060 * sin(pi * a / 2 + 0.78), 0.092), 0.009, 0.009, 0.008, 5, 3), BRONZE, at=at)


def khopesh(f, metal=BRONZE):
    """Sickle sword"""
    at = _in_right_hand((20, -70, 12))
    f.hold('foreR', tube((0, -0.09, 0), (0, 0.06, 0), 0.018, 0.018, 5), DARK_WOOD, at=at)
    f.hold('foreR', tube((0, 0.05, 0), (0, 0.24, 0), 0.016, 0.018, 5), metal, at=at)
    outer = [(0.012, 0.22), (0.115, 0.32), (0.150, 0.44), (0.110, 0.56), (0.020, 0.66)]
    inner = [(-0.024, 0.24), (0.045, 0.34), (0.072, 0.44), (0.050, 0.53)]
    for i in range(3): f.hold('foreR', plate([inner[i], outer[i], outer[i + 1], inner[i + 1]], 0.016), metal, at=at)
    f.hold('foreR', plate([inner[3], outer[3], outer[4]], 0.016), metal, at=at)


def leaf_sword(f, metal=Metal((0.62, 0.63, 0.67))):
    """Broad iron blade, widest near the tip"""
    at = _in_right_hand((22, -30, 14))
    f.hold('foreR', tube((0, -0.09, 0), (0, 0.06, 0), 0.018, 0.018, 5), DARK_WOOD, at=at)
    f.hold('foreR', box((0, 0.065, 0), 0.10, 0.026, 0.034), GOLD, at=at)
    f.hold('foreR', plate([(-0.024, 0.07), (0.024, 0.07), (0.034, 0.24), (0.064, 0.42), (0.052, 0.54), (0.0, 0.65), (-0.052, 0.54), (-0.064, 0.42), (-0.034, 0.24)], 0.016), metal, at=at)


def tooth_club(f):
    """Leiomano: a hardwood paddle edged with shark teeth"""
    at = _in_right_hand((14, -30, 12))
    f.hold('foreR', tube((0, -0.14, 0), (0, 0.14, 0), 0.020, 0.024, 6), DARK_WOOD, at=at)
    paddle = [(-0.030, 0.12), (0.030, 0.12), (0.090, 0.28), (0.100, 0.42), (0.055, 0.56), (-0.055, 0.56), (-0.100, 0.42), (-0.090, 0.28)]
    f.hold('foreR', plate(paddle, 0.034), DARK_WOOD, at=at)
    for (x0, y0), (x1, y1) in zip(paddle[1:7], paddle[2:]):
        dx, dy = y1 - y0, x0 - x1
        for k in (0.05, 0.52):
            a, b = (x0 + (x1 - x0) * k, y0 + (y1 - y0) * k), (x0 + (x1 - x0) * (k + 0.40), y0 + (y1 - y0) * (k + 0.40))
            length = (dx * dx + dy * dy) ** 0.5
            tip = ((a[0] + b[0]) / 2 + dx / length * 0.045, (a[1] + b[1]) / 2 + dy / length * 0.045)
            f.hold('foreR', [flat((*a, 0), (*tip, 0), (*b, 0))], (0.96, 0.94, 0.88), at=at)


def tomahawk(f):
    """Narrow-bladed hatchet with a spike behind and feathers on the haft"""
    at = _hafted(f, -0.18, 0.44)
    f.hold('foreR', plate([(-0.03, -0.024), (0.05, -0.026), (0.155, -0.068), (0.165, 0.0), (0.155, 0.050), (0.05, 0.026), (-0.03, 0.024)], 0.026), (0.62, 0.63, 0.67), at=multiply(at, translation((0, 0.38, 0))))
    f.hold('foreR', tube((-0.02, 0.38, 0), (-0.13, 0.36, 0), 0.020, 0.0, 4), (0.62, 0.63, 0.67), at=at)
    for z in (-0.02, 0.02): f.hold('foreR', [flat((0, -0.12, z), (-0.035, -0.32, z * 2), (0.035, -0.30, z * 2))], WHITE, NATION1, at=at)


# --- Medieval

STEEL, DARK_STEEL = Metal((0.79, 0.77, 0.75)), Metal((0.56, 0.55, 0.54))


def surcoat(f, team=NATION1, cross=NATION2, length=0.46):
    """Cloth coat over mail with a cross on the chest"""
    f.put('torso', tube((0, 0.98, 0), (0, 1.27, 0.01), 0.182, 0.218, 8, 0.78, caps=False) + tube((0, 1.27, 0.01), (0, 1.45, 0), 0.218, 0.140, 8, 0.74, caps=False), WHITE, team)
    f.put('hips', tube((0, 1.04, 0), (0, 1.04 - length, 0.01), 0.182, 0.250, 8, 0.84, caps=False), WHITE, team)
    f.put('torso', box((0, 1.26, 0.166), 0.045, 0.26, 0.016), WHITE, cross)
    f.put('torso', box((0, 1.31, 0.166), 0.17, 0.045, 0.018), WHITE, cross)


def mail_sleeves(f, color=DARK_STEEL, legs=True):
    for side, s in (('R', -1), ('L', 1)):
        f.put('arm' + side, tube((s * 0.205, 1.46, 0), (s * 0.24, 1.12, 0), 0.080, 0.060, 6, caps=False), color)
        f.put('fore' + side, tube((s * 0.24, 1.17, 0), (s * 0.25, 0.92, 0.01), 0.060, 0.048, 6, caps=False), color)
        if legs:
            f.put('leg' + side, tube((s * 0.095, 0.95, 0), (s * 0.11, 0.49, 0), 0.100, 0.074, 6, caps=False), color)
            f.put('shin' + side, tube((s * 0.11, 0.52, 0), (s * 0.11, 0.08, -0.01), 0.074, 0.054, 6, caps=False), color)


def great_helm(f, color=STEEL):
    """Flat-topped barrel with a brass cross and eye slits"""
    f.put('head', tube((0, 1.50, 0.005), (0, 1.69, 0.0), 0.118, 0.128, 9, 1.04), color)
    f.put('head', tube((0, 1.69, 0.0), (0, 1.80, -0.004), 0.128, 0.104, 9, 1.04), color)
    f.put('head', box((0, 1.650, 0.128), 0.19, 0.020, 0.030), (0.05, 0.05, 0.06))
    f.put('head', box((0, 1.640, 0.134), 0.026, 0.25, 0.022), GOLD)
    f.put('head', box((0, 1.676, 0.130), 0.20, 0.022, 0.026), GOLD)


def kettle_hat(f, color=STEEL):
    f.put('head', ball((0, 1.715, -0.004), 0.112, 0.105, 0.118, 8, 4), color)
    f.put('head', tube((0, 1.672, -0.002), (0, 1.720, -0.002), 0.172, 0.112, 10, 1.0), color)


def bascinet(f, color=STEEL, coif=DARK_STEEL):
    """Pointed skull cap with a mail curtain over neck and shoulders"""
    f.put('head', tube((0, 1.665, -0.006), (0, 1.78, -0.014), 0.120, 0.096, 8, 1.06, caps=False), color)
    f.put('head', tube((0, 1.78, -0.014), (0, 1.89, -0.030), 0.096, 0.006, 8, 1.06), color)
    f.put('head', tube((0, 1.50, -0.02), (0, 1.67, -0.012), 0.124, 0.120, 8, 0.92, caps=False), coif)
    f.put('torso', tube((0, 1.38, 0), (0, 1.52, 0), 0.200, 0.105, 8, 0.80, caps=False), coif)


def lamellar(f, color=(0.42, 0.14, 0.12), lace=WHITE, team=NATION1):
    """Rows of small laced plates, with shoulder flaps and a split skirt"""
    f.put('torso', tube((0, 0.98, 0), (0, 1.27, 0.01), 0.176, 0.214, 8, 0.76, caps=False) + tube((0, 1.27, 0.01), (0, 1.46, 0), 0.214, 0.135, 8, 0.72), color)
    for y, r in ((1.08, 0.190), (1.20, 0.206)): f.put('torso', tube((0, y, 0.005), (0, y + 0.020, 0.006), r, r + 0.003, 8, 0.78, caps=False), lace, team)
    f.put('hips', tube((0, 1.03, 0), (0, 0.72, 0.01), 0.178, 0.238, 8, 0.86, caps=False), color)
    for y, r in ((0.84, 0.221),): f.put('hips', tube((0, y, 0.006), (0, y - 0.020, 0.007), r, r + 0.004, 8, 0.86, caps=False), lace, team)
    for side, s in (('R', -1), ('L', 1)):
        f.put('arm' + side, box((s * 0.265, 1.36, 0), 0.040, 0.22, 0.20), color)
        for y in (1.36,): f.put('arm' + side, box((s * 0.268, y, 0), 0.042, 0.020, 0.205), lace, team)


def samurai_armour(f):
    """O-yoroi: broad laced shoulder boards and skirt plates in the clan's colour"""
    black = (0.13, 0.12, 0.14)
    f.put('torso', tube((0, 1.00, 0), (0, 1.27, 0.01), 0.182, 0.206, 8, 0.80) + tube((0, 1.27, 0.01), (0, 1.46, 0), 0.206, 0.130, 8, 0.74), black)
    f.put('torso', box((0, 1.22, 0.155), 0.24, 0.30, 0.02), WHITE, NATION1)
    for side, s in (('R', -1), ('L', 1)):
        for i in range(4): f.put('arm' + side, box((s * 0.285, 1.42 - 0.072 * i, 0), 0.030, 0.062, 0.26), WHITE if i % 2 else black, NATION1 if i % 2 else PLAIN)
        f.put('fore' + side, tube((s * 0.24, 1.14, 0), (s * 0.25, 0.92, 0.01), 0.056, 0.046, 6, caps=False), black)
        f.put('shin' + side, tube((s * 0.11, 0.50, 0.004), (s * 0.11, 0.10, 0.0), 0.072, 0.056, 6, caps=False), black)
    for k in range(4):
        at = multiply(rotation(0, 45 + 90 * k, 0), translation((0, 0.88, 0.205)))
        for i in range(3): f.put('hips', moved(box((0, 0.09 - 0.085 * i, 0.012 * i), 0.25, 0.076, 0.022), at), WHITE if i % 2 else black, NATION1 if i % 2 else PLAIN)


def kabuto(f):
    """Bowl with a flared neck guard, gilt horns, and a fierce mask"""
    black = (0.13, 0.12, 0.14)
    f.put('head', ball((0, 1.715, -0.004), 0.118, 0.105, 0.124, 8, 4), black)
    f.put('head', tube((0, 1.560, -0.030), (0, 1.690, -0.010), 0.195, 0.124, 9, 0.90, caps=False), WHITE, NATION1)
    f.put('head', tube((0, 1.680, 0.020), (0, 1.705, 0.010), 0.138, 0.120, 8, 1.05, caps=False), black)
    for s in (-1, 1): f.put('head', [flat((s * 0.012, 1.715, 0.130), (s * 0.055, 1.735, 0.128), (s * 0.135, 1.900, 0.118)), flat((s * 0.012, 1.715, 0.130), (s * 0.135, 1.900, 0.118), (s * 0.085, 1.780, 0.124))], GOLD)
    f.put('head', ball((0, 1.565, 0.062), 0.070, 0.060, 0.058, 6, 3), (0.42, 0.12, 0.10))


def heater_shield(f):
    at = _on_left_arm(0.0)
    outline = [(-0.23, 0.26), (-0.225, 0.02), (-0.16, -0.18), (0.0, -0.36), (0.16, -0.18), (0.225, 0.02), (0.23, 0.26)]
    _shield(f, outline, WHITE, NATION1, STEEL, at, 0.05, 0.90)
    f.hold('foreL', box((0, -0.01, 0.052), 0.060, 0.50, 0.022), WHITE, NATION2, at=at)
    f.hold('foreL', box((0, 0.09, 0.052), 0.36, 0.060, 0.022), WHITE, NATION2, at=at)


def long_sword(f, metal=STEEL, length=0.86):
    at = _in_right_hand((22, -30, 14))
    f.hold('foreR', tube((0, -0.16, 0), (0, 0.055, 0), 0.017, 0.017, 5), LEATHER, at=at)
    f.hold('foreR', box((0, 0.06, 0), 0.23, 0.026, 0.034), DARK_STEEL, at=at)
    f.hold('foreR', ball((0, -0.17, 0), 0.032, 0.032, 0.022, 6, 3), GOLD, at=at)
    f.hold('foreR', plate([(-0.032, 0.07), (0.032, 0.07), (0.024, length), (0.0, length + 0.09), (-0.024, length)], 0.014), metal, at=at)


def katana(f):
    at = _in_right_hand((24, -60, 14))
    f.hold('foreR', tube((0, -0.15, 0), (0, 0.055, 0), 0.017, 0.017, 5), WHITE, NATION1, at=at)
    f.hold('foreR', tube((0, 0.055, 0), (0, 0.075, 0), 0.046, 0.046, 7), GOLD, at=at)
    line = [(-0.020, 0.07, 0.022), (-0.014, 0.30, 0.026), (0.006, 0.52, 0.042), (0.040, 0.74, 0.066)]
    for (x0, y0, e0), (x1, y1, e1) in zip(line, line[1:]): f.hold('foreR', plate([(x0, y0), (e0, y0), (e1, y1), (x1, y1)], 0.012), STEEL, at=at)


def dane_axe(f):
    at = _hafted(f, -0.42, 0.66, (14, -90, 10))
    f.hold('foreR', plate([(-0.04, -0.030), (0.03, -0.036), (0.16, -0.15), (0.215, 0.0), (0.16, 0.12), (0.03, 0.036), (-0.04, 0.030)], 0.026), STEEL, at=multiply(at, translation((0, 0.58, 0))))


def pike(f, head=STEEL, length=1.62):
    at = _in_right_hand((5, 0, 4))
    f.hold('foreR', tube((0, -0.64, 0), (0, length, 0), 0.018, 0.015, 6), WOOD, at=at)
    f.hold('foreR', plate([(-0.012, -0.05), (0.012, -0.05), (0.030, 0.05), (0.0, 0.22), (-0.030, 0.05)], 0.024), head, at=multiply(at, translation((0, length, 0))))
    f.hold('foreR', [flat((0.012, length - 0.10, 0), (0.012, length - 0.28, 0), (0.24, length - 0.19, 0.03))], WHITE, NATION1, at=at)


def halberd(f, head=STEEL):
    at = _in_right_hand((5, -60, 4))
    f.hold('foreR', tube((0, -0.64, 0), (0, 1.02, 0), 0.018, 0.017, 6), WOOD, at=at)
    f.hold('foreR', plate([(0.0, -0.12), (0.10, -0.14), (0.135, 0.0), (0.10, 0.12), (0.0, 0.09)], 0.022), head, at=multiply(at, translation((0.01, 0.88, 0))))
    f.hold('foreR', tube((0, 0.90, 0), (-0.13, 0.86, 0), 0.028, 0.0, 4), head, at=at)
    f.hold('foreR', tube((0, 1.0, 0), (0, 1.26, 0), 0.026, 0.0, 4), head, at=at)


def _level(up=8, turn=4): return multiply(translation(add(HAND_R, (0.02, 0.03, 0.02))), rotation(-up, turn, 0))


def crossbow(f, bow_color=DARK_STEEL):
    """Stock along +z with the grip at the right hand"""
    at = _level()
    f.hold('foreR', box((0, 0, 0.10), 0.050, 0.060, 0.72), WOOD, at=at)
    f.hold('foreR', box((0, -0.035, -0.22), 0.045, 0.085, 0.16), WOOD, at=at)
    for s in (-1, 1):
        f.hold('foreR', tube((0, 0.012, 0.42), (s * 0.18, 0.012, 0.38), 0.024, 0.020, 5), bow_color, at=at)
        f.hold('foreR', tube((s * 0.18, 0.012, 0.38), (s * 0.30, 0.012, 0.27), 0.020, 0.012, 5), bow_color, at=at)
        f.hold('foreR', tube((s * 0.30, 0.012, 0.27), (0, 0.034, 0.06), 0.006, 0.006, 3), (0.92, 0.86, 0.70), at=at)
    f.hold('foreR', tube((0, 0.042, 0.06), (0, 0.042, 0.46), 0.010, 0.010, 4), (0.84, 0.72, 0.50), at=at)
    f.hold('foreR', tube((0, 0.042, 0.46), (0, 0.042, 0.53), 0.018, 0.0, 4), STEEL, at=at)


def repeating_crossbow(f):
    """Zhuge nu: a box of bolts on top, worked by a lever"""
    crossbow(f, (0.62, 0.34, 0.16))
    at = _level()
    f.hold('foreR', box((0, 0.125, 0.14), 0.062, 0.140, 0.30), WHITE, NATION1, at=at)
    f.hold('foreR', box((0, 0.200, 0.14), 0.070, 0.022, 0.32), DARK_WOOD, at=at)
    f.hold('foreR', tube((0.045, 0.02, 0.06), (0.045, 0.23, -0.10), 0.013, 0.013, 4), WOOD, at=at)


def bolt_case(f):
    f.put('hips', moved(box((0, 0, 0), 0.10, 0.25, 0.075), multiply(translation((-0.225, 0.88, -0.05)), rotation(16, 0, 0))), LEATHER)
    for dx in (-0.025, 0.025): f.put('hips', box((-0.225 + dx, 1.04, -0.09), 0.026, 0.09, 0.03), WHITE, NATION1)


def pavise(f):
    """Large shield carried on the back"""
    at = multiply(translation((0, 1.16, -0.21)), rotation(0, 180, 0))
    f.put('torso', moved(plate([(-0.23, -0.42), (0.23, -0.42), (0.23, 0.30), (0.0, 0.36), (-0.23, 0.30)], 0.03, 0.03), at), WOOD)
    f.put('torso', moved(plate([(-0.20, -0.39), (0.20, -0.39), (0.20, 0.28), (0.0, 0.33), (-0.20, 0.28)], 0.02, 0.04), multiply(at, translation((0, 0, 0.014)))), WHITE, NATION1)


def slashed_clothes(f, color=(0.92, 0.80, 0.30)):
    """Landsknecht: puffed and slashed sleeves and breeches in clashing stripes"""
    f.put('torso', tube((0, 0.98, 0), (0, 1.27, 0.01), 0.166, 0.206, 8, 0.76, caps=False) + tube((0, 1.27, 0.01), (0, 1.475, 0), 0.206, 0.125, 8, 0.72), WHITE, NATION1)
    for x in (-0.10, 0.0, 0.10): f.put('torso', box((x, 1.22, 0.150 - abs(x) * 0.15), 0.030, 0.34, 0.02), WHITE, NATION2)
    for side, s in (('R', -1), ('L', 1)):
        for y, r, bone, x in ((1.36, 0.098, 'arm', 0.215), (1.22, 0.088, 'arm', 0.232), (1.06, 0.074, 'fore', 0.244)):
            f.put(bone + side, ball((s * x, y, 0), r, 0.075, r, 7, 3), WHITE, NATION1 if y != 1.22 else NATION2)
        for y, r, team in ((0.82, 0.128, NATION2), (0.68, 0.118, NATION1), (0.55, 0.098, NATION2)): f.put('leg' + side, ball((s * 0.105, y, 0), r, 0.085, r, 7, 3), WHITE, team)
        f.put('shin' + side, tube((s * 0.11, 0.51, 0), (s * 0.11, 0.08, -0.01), 0.062, 0.044, 6, caps=False), color)


def plumed_beret(f):
    f.put('head', tube((0, 1.705, 0), (0, 1.735, 0), 0.185, 0.178, 9), WHITE, NATION1)
    f.put('head', ball((0, 1.745, 0), 0.120, 0.045, 0.120, 8, 3), WHITE, NATION1)
    for lean, team in ((-30, NATION2), (-52, PLAIN), (-72, NATION2)):
        at = multiply(translation((0.05, 1.74, -0.04)), rotation(lean, -24, 0))
        f.put('head', moved(plate([(-0.030, 0), (0.030, 0), (0.050, 0.16), (0.0, 0.28), (-0.050, 0.16)], 0.014), at), (0.95, 0.94, 0.90), team)


def morion(f, color=STEEL):
    """Spanish helmet: tall comb and a brim swept up to points"""
    f.put('head', ball((0, 1.715, -0.004), 0.114, 0.112, 0.122, 8, 4), color)
    _crest(f, color, PLAIN, height=0.02, low=1.80)
    left, right = [(-0.125, 1.675, 0.0), (0, 1.700, 0.130)], None
    rim = [((0.0, 1.735, 0.235), (0, 1.70, 0.125)), ((0.135, 1.670, 0.10), (0.095, 1.69, 0.08)), ((0.170, 1.655, 0.0), (0.114, 1.69, 0.0)), ((0.135, 1.670, -0.10), (0.095, 1.69, -0.09)), ((0.0, 1.735, -0.235), (0, 1.70, -0.13))]
    for s in (-1, 1):
        for (a, b), (c, d) in zip(rim, rim[1:]):
            a, b, c, d = ((s * p[0], p[1], p[2]) for p in (a, b, c, d))
            f.put('head', [flat(a, b, d), flat(a, d, c)], scale(color, 0.85))


def plate_cuirass(f, color=STEEL, tassets=True):
    f.put('torso', tube((0, 1.00, 0), (0, 1.27, 0.016), 0.170, 0.214, 8, 0.80) + tube((0, 1.27, 0.016), (0, 1.47, 0), 0.214, 0.125, 8, 0.74), color)
    f.put('torso', box((0, 1.24, 0.172), 0.016, 0.34, 0.016), scale(color, 1.15))
    if tassets:
        for s in (-1, 1): f.put('hips', moved(plate([(-0.075, -0.13), (0.075, -0.13), (0.085, 0.10), (-0.085, 0.10)], 0.022), multiply(translation((s * 0.105, 0.90, 0.165)), rotation(-14, s * 24, 0))), color)


def bandolier(f, color, team=PLAIN, wide=0.040):
    f.put('torso', moved(box((0, 0, 0), wide, 0.50, 0.026), multiply(translation((0, 1.24, 0.166)), rotation(0, 0, -32))), color, team)


def waistcoat(f, team=NATION1, length=0.20):
    f.put('torso', tube((0, 0.98, 0), (0, 1.27, 0.01), 0.164, 0.202, 8, 0.76, caps=False) + tube((0, 1.27, 0.01), (0, 1.47, 0), 0.202, 0.120, 8, 0.72), WHITE, team)
    f.put('hips', tube((0, 1.03, 0), (0, 1.04 - length, 0), 0.166, 0.196, 8, 0.86, caps=False), WHITE, team)
    for y in (1.08, 1.18, 1.28): f.put('torso', ball((0, y, 0.158), 0.013, 0.013, 0.010, 5, 3), GOLD)


def closed_helmet(f, color=STEEL):
    """Closed helmet with a plume streaming back"""
    f.put('head', ball((0, 1.665, 0.0), 0.120, 0.135, 0.130, 8, 5), color)
    f.put('head', box((0, 1.665, 0.124), 0.16, 0.018, 0.022), (0.05, 0.05, 0.06))
    for i, (y, z) in enumerate(((1.84, -0.05), (1.82, -0.15), (1.74, -0.23))): f.put('head', ball((0, y, z), 0.040, 0.050, 0.070, 5, 3), WHITE, NATION2 if i % 2 else NATION1)


def plate_limbs(f, color=STEEL):
    """Harness of late medieval knights: shoulders, elbows, knees and all"""
    for side, s in (('R', -1), ('L', 1)):
        f.put('arm' + side, ball((s * 0.225, 1.425, 0), 0.098, 0.085, 0.095, 7, 3), color)
        f.put('arm' + side, tube((s * 0.222, 1.38, 0), (s * 0.24, 1.13, 0), 0.066, 0.056, 6, caps=False), color)
        f.put('fore' + side, ball((s * 0.24, 1.14, 0), 0.062, 0.055, 0.062, 6, 3), scale(color, 0.85))
        f.put('fore' + side, tube((s * 0.242, 1.11, 0), (s * 0.25, 0.90, 0.01), 0.056, 0.052, 6, caps=False), color)
        f.put('leg' + side, tube((s * 0.095, 0.93, 0), (s * 0.11, 0.52, 0), 0.098, 0.074, 6, caps=False), color)
        f.put('shin' + side, ball((s * 0.11, 0.51, 0.012), 0.074, 0.062, 0.076, 6, 3), scale(color, 0.85))
        f.put('shin' + side, tube((s * 0.11, 0.48, 0), (s * 0.11, 0.08, -0.01), 0.070, 0.056, 6, caps=False), color)


def turban_helmet(f, color=STEEL):
    """Tall fluted helmet with a cloth wound round it"""
    f.put('head', tube((0, 1.70, -0.004), (0, 1.80, -0.008), 0.116, 0.092, 8, 1.05, caps=False), color)
    f.put('head', tube((0, 1.80, -0.008), (0, 1.94, -0.012), 0.092, 0.006, 8, 1.05), color)
    f.put('head', tube((0, 1.660, -0.004), (0, 1.735, -0.006), 0.142, 0.130, 9, 1.02), WHITE, NATION1)
    f.put('head', tube((0, 1.50, -0.02), (0, 1.67, -0.012), 0.124, 0.120, 8, 0.92, caps=False), DARK_STEEL)


def eagle_helmet(f):
    """Aztec eagle warrior: the face looks out of the open beak"""
    brown, beak = (0.40, 0.26, 0.15), (0.95, 0.76, 0.26)
    f.put('head', ball((0, 1.72, -0.012), 0.130, 0.118, 0.138, 8, 4), brown)
    f.put('head', tube((0, 1.735, 0.09), (0, 1.700, 0.245), 0.072, 0.010, 6), beak)
    f.put('head', tube((0, 1.530, 0.05), (0, 1.545, 0.170), 0.058, 0.008, 6), beak)
    for s in (-1, 1): f.put('head', ball((s * 0.082, 1.765, 0.085), 0.024, 0.026, 0.020, 5, 3), WHITE)
    for i in range(5):
        lean = (i - 2) * 20
        f.put('head', moved(plate([(-0.022, 0), (0.022, 0), (0.030, 0.15), (0, 0.22), (-0.030, 0.15)], 0.010), multiply(translation((0, 1.77, -0.09)), rotation(-24, 0, -lean))), WHITE, NATION1 if i % 2 else NATION2)


def lance(f, length=1.42):
    """Couched lance with a flared grip and a pennon"""
    at = _in_right_hand((4, 0, 3))
    f.hold('foreR', tube((0, -0.52, 0), (0, length, 0), 0.028, 0.014, 6), WHITE, NATION1, at=at)
    f.hold('foreR', tube((0, 0.05, 0), (0, 0.19, 0), 0.080, 0.028, 7), DARK_STEEL, at=at)
    f.hold('foreR', tube((0, length, 0), (0, length + 0.13, 0), 0.026, 0.0, 5), STEEL, at=at)
    f.hold('foreR', [flat((0, length - 0.04, 0), (0, length - 0.24, 0), (0.26, length - 0.14, 0.03))], WHITE, NATION2, at=at)

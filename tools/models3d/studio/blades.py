"""Swords for two hands, out of their scabbards. Origin at the cross, z along the blade, edges up and down (y), flat sides left and right (x)."""
import math
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import craft
import drills
import materials as M
import stuffs as S
from armoury import grid
from longarms import Weapon, at, box


def blade(long, wide, look, curve=0.0, taper=0.55, thick=0.0042, fuller=0.45, single=False, tip=0.10, widen=0.0, late=2.0):
    """[curve]: how far the point is off the line, backwards; [fuller]: how far a groove runs; [single]: sharp on one side; [widen]: how much broader before the point"""
    b = bmesh.new()
    rows, rings = 40, []
    for i in range(rows + 1):
        t = i / rows
        w = wide / 2 * (1 - (1 - taper) * t) * (1 + widen * math.exp(-((t - 0.78) / 0.13) ** 2))
        if t > 1 - tip: w *= max(0.02, 1 - ((t - 1 + tip) / tip) ** (1.6 if not single else 2.2))
        f = thick * (1 - 0.55 * t) * max(0.15, min(1, (1 - t) / 0.04))
        off = curve * t ** late
        g = f * (0.45 if t < fuller else 1.0)
        z = long * t
        edge, back = -w, w  # up is the edge that strikes
        if single: pts = [(0, edge), (f * 0.9, edge * 0.2), (f, back * 0.75), (f * 0.5, back), (-f * 0.5, back), (-f, back * 0.75), (-f * 0.9, edge * 0.2)]
        else: pts = [(0, edge), (f * 0.75, edge * 0.45), (g, 0), (f * 0.75, back * 0.45), (0, back), (-f * 0.75, back * 0.45), (-g, 0), (-f * 0.75, edge * 0.45)]
        rings.append([b.verts.new((x, y + off, z)) for x, y in pts])
    n = len(rings[0])
    for one, two in zip(rings, rings[1:]):
        for i in range(n): b.faces.new((one[i], one[(i + 1) % n], two[(i + 1) % n], two[i]))
    b.faces.new(rings[0]), b.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    return craft.from_bmesh(b, 'blade', look)


def low_blade(long, wide, curve=0.0, taper=0.55, thick=0.006, rows=5, tip=0.10, late=2.0):
    """A flat diamond: two faces to a side"""
    def place(u, v):
        t = 1 - v
        w = wide / 2 * (1 - (1 - taper) * t) * (1.0 if t < 1 - tip else max(0.05, 1 - (t - 1 + tip) / tip))
        a = 2 * math.pi * u
        return Vector((math.sin(a) * thick, -math.cos(a) * w + curve * t ** late, long * t))
    return grid(place, 4, rows, 'low blade', None, True)


def longsword(p, style='XVIa', long=0.93, wide=0.050, grip=0.215, guard=0.105, steel=None, hilt=None, cover=None, larger=1.08):
    """A cross, a grip of wood wound with cord under leather, a wheel for a pommel"""
    w = Weapon(p, larger)
    steel, hilt = steel or S.plate('blade', (0.60, 0.595, 0.585), rough=0.22, age=0.10), hilt or S.plate('hilt', (0.36, 0.35, 0.34), rough=0.35)
    hide = cover or S.leather('grip leather', (0.12, 0.035, 0.022))
    b = blade(long, wide, steel, taper=0.42 if style != 'XVIIIa' else 0.30, fuller=0.55 if style == 'XVIa' else 0.0)
    cross = craft.rope([(0, -guard, 0.014), (0, -guard * 0.55, 0.004), (0, 0, 0.0), (0, guard * 0.55, 0.004), (0, guard, 0.014)], [0.0068, 0.0062, 0.0092, 0.0062, 0.0068], 'cross', hilt, sides=2)
    handle = craft.lathe([(0.0, -0.006), (0.0125, -0.008), (0.0150, -0.05), (0.0160, -grip * 0.45), (0.0135, -grip * 0.55), (0.0120, -grip + 0.012), (0.0, -grip + 0.010)], 'grip', hide, 16)
    turns = [craft.rope([(0.0160 * math.cos(a), 0.0160 * math.sin(a), z) for a in [2 * math.pi * i / 14 for i in range(14)]], 0.0016, 'riser', hide, closed=True, sides=1) for z in (-0.022, -grip * 0.5, -grip * 0.9)]
    wheel = craft.move(craft.lathe([(0.0, 0.0165), (0.010, 0.0160), (0.014, 0.0120), (0.0245, 0.0105), (0.0275, 0.0), (0.0245, -0.0105), (0.014, -0.0120), (0.010, -0.0160), (0.0, -0.0165)], 'pommel', hilt, 24), turn=(0, 90, 0), at=(0, 0, -grip - 0.018))
    w.tall(b, cross, handle, *turns, wheel)
    w.piece(lambda: low_blade(long, wide * 1.04, taper=0.42, rows=4), [b], 'steel', away=lambda: low_blade(long, wide * 1.5, taper=0.6, thick=0.012, rows=1), reach=0.008)
    w.thinned([cross, handle, *turns, wheel], 210, 'steel', reach=0.007)
    w.done()


def sabre(p, long=0.92, wide=0.046, grip=0.34, curve=0.075, disc=0.040, steel=None, hilt=None, cover=None, widen=0.0, taper=0.86, larger=1.08, cross=None, pommel=True, ring=None, straight=2.0, collar=0.0, slabs=None):
    """One edge, a long grip: the sabres of China and Korea with a round guard, or those of the Near East with a [cross]. [ring]: the pommel is an open ring with a strip of that cloth tied to it, [straight]: how late the blade begins to curve, [collar]: length of a brass sleeve around its root, [slabs]: grips of bone or ivory with rivets"""
    w = Weapon(p, larger)
    steel, hilt = steel or S.plate('blade', (0.60, 0.595, 0.585), rough=0.22, age=0.10), hilt or M.metal('brass', (0.62, 0.45, 0.20))
    hide = cover or S.leather('grip cord', (0.10, 0.03, 0.022))
    b = blade(long, wide, steel, curve=curve, taper=taper, fuller=0.6, single=True, widen=widen, thick=0.0050, late=straight)
    bow = -curve * 0.25
    path = [(0, bow * (i / 8) ** 2 * 0.6, -0.008 - (grip - 0.008) * i / 8) for i in range(9)]
    handle = craft.rope(path, [0.0150, 0.0155, 0.0150, 0.0145, 0.0145, 0.0140, 0.0140, 0.0145, 0.0150], 'grip', hide, sides=3)
    things = [b, handle]
    for i in range(int(grip / 0.018)):
        t = (i + 0.5) / int(grip / 0.018)
        c = Vector((0, bow * t ** 2 * 0.6, -0.010 - (grip - 0.012) * t))
        things.append(craft.rope([c + Vector((0.0155 * math.cos(a), 0.0155 * math.sin(a), 0.005 * math.sin(a))) for a in [2 * math.pi * k / 12 for k in range(12)]], 0.0018, 'cord', hide, closed=True, sides=1))
    if cross: things.append(craft.rope([(0, -cross, 0.020), (0, -cross * 0.9, 0.010), (0, 0, 0), (0, cross * 0.9, -0.004), (0, cross, -0.012)], [0.0060, 0.0055, 0.0085, 0.0055, 0.0060], 'cross', hilt, sides=2))
    else: things.append(craft.lathe([(0.0, 0.004), (disc * 0.9, 0.0045), (disc, 0.001), (disc, -0.002), (disc * 0.9, -0.004), (0.0, -0.004)], 'disc', hilt, 24))
    if pommel: things.append(craft.move(craft.lathe([(0.0, 0.010), (0.017, 0.008), (0.018, -0.006), (0.012, -0.016), (0.0, -0.018)], 'pommel', hilt, 16), at=path[-1]))
    if collar: things.append(grid(lambda u, v: Vector((0.0062 * math.sin(2 * math.pi * u), -math.cos(2 * math.pi * u) * wide * 0.56, 0.002 + collar * v)), 16, 4, 'collar', hilt, True))
    if ring:
        c = Vector(path[-1]) + Vector((0, 0, -0.040))
        iron = S.plate('ring iron', (0.33, 0.325, 0.32), rough=0.45)
        things.append(craft.rope([c + Vector((0, 0.036 * math.cos(a), 0.036 * math.sin(a))) for a in [2 * math.pi * i / 20 for i in range(20)]], 0.0065, 'ring', iron, closed=True, sides=2))
        for s_ in (-1, 1):
            strip = craft.strap([c + Vector((0.006 * s_, 0.004 * s_, -0.034 - 0.004 * i)) + Vector((0.010 * s_ * i / 6, 0.016 * s_ * i / 6, -0.030 * i)) for i in range(7)], [Vector((1, 0.2, 0))] * 7, 0.026, 0.0025, 'strip', ring[0])
            w.tall(strip)
            w.thinned([strip], 16, 'silk', reach=0.008, team=ring[1])
    w.tall(*things)
    w.piece(lambda: low_blade(long, wide * (1.04 + widen * 0.5), curve, taper, rows=6, late=straight), [b], 'steel', away=lambda: low_blade(long, wide * 1.6, curve, 0.9, thick=0.012, rows=2, late=straight), reach=0.010)
    # The handle with its cords is a tube of eight sides: thinned together with them it fell into shreds
    cords, rest = [t for t in things[2:] if t.name.startswith('cord')], [t for t in things[2:] if not t.name.startswith('cord')]
    def tube():
        return grid(lambda u, v: Vector((math.cos(2 * math.pi * u) * 0.0162, bow * v ** 2 * 0.6 + math.sin(2 * math.pi * u) * 0.0162, -0.006 - (grip - 0.006) * v)), 8, 4, 'low grip', None, True)
    w.piece(tube, [handle, *cords], 'leather', reach=0.008, far=False)
    w.thinned(rest, 190, 'brass' if not ring else 'steel', reach=0.008)
    w.done()

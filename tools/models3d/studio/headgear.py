"""What is wound, draped or turned over a head, for riders and others, besides the helmets of armour.py and horseman.py."""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
from mathutils import Vector
import craft
import maps


def _skull(r):
    """(middle, half width, half depth, top) of the head above the brow"""
    eye, top = r.at('eye.L'), r.top
    points = [v.co for v in r.body.data.vertices if v.co.z > eye.z + 0.030 and abs(v.co.x) < 0.14]
    y0, y1 = min(p.y for p in points), max(p.y for p in points)
    return Vector((0, (y0 + y1) / 2, eye.z + 0.035)), max(abs(p.x) for p in points) + 0.006, (y1 - y0) / 2 + 0.006, top + 0.006


def turban(r, look, wraps=8, pleats=4, thick=0.0085, rise=1.0, team=1.0, end=0.0, cap=None, triangles=460, made_of='linen', low=0.012, full=1.0):
    """
    Long cloth wound over a cap, each turn aslant to the one before and laid in [pleats]: ropes of cloth side by side. [rise]: how far up it goes, as share of the skull, [low]: where it begins above the brow's middle,
    [full]: how far it stands out, [end]: length of the tail that hangs behind
    """
    c, wide, deep, top = _skull(r)
    dome = craft.lathe([(0.0, 1.03), (0.30, 1.00), (0.62, 0.84), (0.88, 0.50), (1.0, 0.10), (1.02, -0.05)], 'turban cap', cap or look, 40)
    for v in dome.data.vertices: v.co = Vector((c.x + v.co.x * wide, c.y + v.co.y * deep, c.z + v.co.z * (top - c.z)))
    things, tree = [dome], craft.tree_of(dome)
    high = (top - c.z) * rise
    for i in range(wraps):
        t = i / max(1, wraps - 1)
        slant = math.radians((17 if i % 2 else -15) * (1 - 0.35 * t) + 3 * math.sin(i * 2.1))
        pitch = math.radians(-9 + 8 * math.sin(i * 1.3))
        axis = Vector((math.sin(slant), math.sin(pitch), 1)).normalized()
        for k in range(pleats):
            lift = low + high * 0.70 * t + (k - (pleats - 1) / 2) * thick * 1.45
            out = full * (0.010 + 0.026 * math.sin(math.pi * (0.16 + 0.62 * t)) + 0.004 * math.sin(k * 2.0 + i))
            line = []
            for j in range(44):
                a = 2 * math.pi * j / 44
                way = Vector((math.cos(a), math.sin(a), 0))
                at = c + axis * lift
                flat = way - axis * way.dot(axis)
                hit = tree.ray_cast(at + flat.normalized() * 0.3, -flat.normalized(), 0.5)[0]
                if hit is None: hit = at + flat.normalized() * wide * 0.35
                line.append(hit + flat.normalized() * (out + 0.0022 * math.sin(3 * a + i * 1.9 + k)))
            things.append(craft.rope(line, [thick * (1 + 0.20 * math.sin(j * 0.9 + i + 2 * k)) for j in range(len(line))], 'turban', look, closed=True, sides=2))
    for i, q in enumerate((0.66, 0.50, 0.34, 0.18, 0.04)):  # the last turns close the crown
        line = []
        for j in range(36):
            a = 2 * math.pi * j / 36
            at = c + Vector((math.cos(a) * wide * q + 0.006 * math.sin(i * 2.2), math.sin(a) * deep * q + 0.006 * math.cos(i * 1.7), 0.5))
            hit = tree.ray_cast(at, Vector((0, 0, -1)))[0]
            line.append((hit if hit is not None else at - Vector((0, 0, 0.5 - high))) + Vector((0, 0, thick * 0.7 + 0.002 * math.sin(2 * a + i))))
        things.append(craft.rope(line, [thick * (1.25 + 0.20 * math.sin(j * 0.9 + 2 * i)) for j in range(len(line))], 'turban', look, closed=True, sides=2))
    shell = maps.duplicate(things, 'low turban')
    craft.modify(shell, 'REMESH', mode='VOXEL', voxel_size=0.009)
    craft.modify(shell, 'SMOOTH', factor=0.5, iterations=6)
    craft.settle(shell)
    shell.hide_render = True
    r.put('turban', *things)
    r.hats.append(shell)
    r.worn.append(shell)
    if end:
        ribbon = r.tail(c + Vector((0.030, deep + 0.030, 0.010)), end, 0.085, look, 0.0045, lean=0.10, out=(0, 1, 0), name='turban end', first=0.004)
        r.put('turban', ribbon)
        r.simple([ribbon], 40, made_of, 'head' if end < 0.16 else 'torso', team=team, reach=0.010)
    r.piece(lambda: maps.thin(maps.duplicate([shell], 'low turban'), triangles), things, made_of, 'head', team=team, reach=0.014, grain=True)
    return shell


def brimmed(r, look, trim, wide=0.185, high=0.125, triangles=300, made_of='leather'):
    """A lacquered hat with a brim, as Siamese lords wore over the head cloth: high crown, a gilt band and a gilt knob; the brim droops a little before and behind"""
    c, half, deep, top = _skull(r)
    hat = craft.lathe([(0.0, high), (0.022, high - 0.004), (0.060, high - 0.030), (0.088, high - 0.075), (0.100, 0.022), (0.104, 0.010), (0.135, 0.002), (wide, -0.014), (wide + 0.004, -0.018), (wide, -0.021), (0.135, -0.006), (0.100, 0.002), (0.0, 0.004)], 'hat', look, 56)
    for v in hat.data.vertices:
        far = smoothly_(0.100, wide, math.hypot(v.co.x, v.co.y))
        v.co.z -= 0.020 * far * (v.co.y / wide) ** 2 - 0.012 * far * (v.co.x / wide) ** 2
        v.co.y *= deep / half * 0.97 + 0.03
    bits = [hat]
    for z, q, h in ((0.020, 0.1025, 0.014), (-0.0185, wide + 0.003, 0.006)):
        band = craft.lathe([(q, z + h / 2), (q + 0.0030, z + h / 2 - 0.002), (q + 0.0030, z - h / 2 + 0.002), (q, z - h / 2)], 'hat band', trim, 56)
        for v in band.data.vertices:
            far = smoothly_(0.100, wide, math.hypot(v.co.x, v.co.y))
            v.co.z -= 0.020 * far * (v.co.y / wide) ** 2 - 0.012 * far * (v.co.x / wide) ** 2
            v.co.y *= deep / half * 0.97 + 0.03
        bits.append(band)
    bits.append(craft.lathe([(0.0, high + 0.045), (0.006, high + 0.034), (0.012, high + 0.022), (0.007, high + 0.012), (0.018, high - 0.002), (0.0, high - 0.004)], 'hat knob', trim, 20))
    for t in bits: craft.move(t, turn=(-5, 0, 0), at=c + Vector((0, 0, max(0.0, top - c.z - high + 0.018) + 0.012)))
    r.put('hat', *bits)
    r.hats.append(hat)
    r.simple(bits, triangles, made_of, 'head', alone=True, reach=0.008)
    return hat


def smoothly_(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def veil(r, look, team=1.0, triangles=130, made_of='linen', below=0.10):
    """One end of the turban across nose, mouth and chin, and around behind"""
    c, wide, deep, _ = _skull(r)
    eye, jaw = r.at('eye.L'), r.at('jaw')
    nose = Vector((0, eye.y - 0.02, eye.z - 0.030))
    rows, trees = [], r.tree
    for i in range(7):
        t = i / 6
        at = Vector((0, c.y, nose.z - (nose.z - jaw.z + below) * t))
        axis = Vector((0, -0.30 + 0.25 * t, 1))
        points, _ = craft.around(trees, at, axis, count=48, off=0.0065 + 0.004 * math.sin(i * 2.4) + 0.012 * t, reach=0.3)
        rows.append(points)
    import bmesh
    b = bmesh.new()
    grid = [[b.verts.new(p) for p in row] for row in rows if len(row) == 48]
    for p, q in zip(grid, grid[1:]):
        for j in range(48): b.faces.new((p[j], p[(j + 1) % 48], q[(j + 1) % 48], q[j]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    cloth = craft.from_bmesh(b, 'veil', look)
    craft.modify(cloth, 'SMOOTH', factor=0.5, iterations=4)
    craft.modify(cloth, 'SUBSURF', levels=1)
    craft.settle(cloth)
    craft.lumps(cloth, 0.004, 0.03, r.seed)
    sheet = r.sheet(cloth, 0.002)
    craft.modify(cloth, 'SOLIDIFY', thickness=0.003, offset=1)
    craft.settle(cloth)
    r.put('turban', cloth)
    r.worn.append(cloth)
    r.simple([cloth], triangles, made_of, 'head', shape=[sheet], team=team, reach=0.012)
    return cloth

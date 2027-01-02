"""Saddles with a tree of wood: seat between a high pommel and a cantle, flaps, girths, stirrups. What lies on the coat itself is in tack.py."""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Vector
import craft
import maps
import materials as M
import saddlery
import tack
from wardrobe import smoothly


def arch(h, y, high, half, look, lean=0.0, off=0.030, thick=0.020, shape=None, edge=None, name='pommel'):
    """A board that stands across the back at [y], sawn to an arch: [high] in the middle, down to nothing [half] metres from it on each side. [lean]: ahead at its top, metres; [shape]: share of the height by share of the way out"""
    shape = shape or (lambda u: math.cos(u * math.pi / 2) ** 0.55)
    line = [(f, p, n) for f, p, n in tack._across(h, y, off=off) if abs(f) <= half]
    b, rows = bmesh.new(), []
    for f, p, n in line:
        u = abs(f) / half
        up = Vector((0.35 * n.x, 0, 1)).normalized()
        rows.append([b.verts.new(q + Vector((0, d, 0))) for q in (p - n * off * 0.6, p + up * high * 0.5 * shape(u) + Vector((0, -lean * 0.4 * shape(u), 0)), p + up * (high * shape(u) + 0.006) + Vector((0, -lean * shape(u), 0))) for d in (-thick / 2, thick / 2)])
    for p, q in zip(rows, rows[1:]):
        for a, c in ((0, 2), (2, 4), (4, 5), (5, 3), (3, 1), (1, 0)): b.faces.new((p[a], q[a], q[c], p[c]))
    for end in (rows[0], rows[-1]): b.faces.new([end[i] for i in (0, 2, 4, 5, 3, 1)])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    board = craft.from_bmesh(b, name, look)
    craft.modify(board, 'BEVEL', width=0.0035, segments=2)
    craft.settle(board)
    things = [board]
    ridge = [p + Vector((0.35 * n.x, 0, 1)).normalized() * (high * shape(abs(f) / half) + 0.007) + Vector((0, -lean * shape(abs(f) / half), 0)) for f, p, n in line]
    if edge: things.append(craft.rope(ridge, 0.0055, name + ' edge', edge))
    return things, ridge


def frame(h, look, seat, felt, metal=None, pommel=0.150, cantle=0.130, long=0.42, half=0.20, lean=(0.030, -0.035), flap=0.40, drop=0.43, sewn=None, trim=None, back=0.045, girths=2, leather=None, ends=0.060, fringe=0.0, boards=None):
    """
    [look]: of the wooden tree, [seat]: of what it is covered with, [felt]: the cloth beneath. Returns ({kind: (things, made of, triangles, bone, team)}, what lies on the back, its upper sides, where the stirrup leathers hang from)
    """
    s = h.size
    front = h.at('foreBladeL').y + back * s
    rear, leather = front + long * s, leather or seat
    cloth = tack.spread(h, front - ends * s, rear + ends * 1.6 * s, drop * s, felt, 'saddle cloth', off=0.007, pad=lambda t, d: 0.010 * smoothly(0.30, 0.10, d))
    rims, sheet = saddlery.finished(cloth, trim, 0.008, 0.0058, fringe, seed=3)
    flaps = tack.spread(h, front + 0.055 * s, rear - 0.075 * s, lambda t: flap * s * (1 - 0.16 * abs(2 * t - 1) ** 2), leather, 'saddle flap', off=0.020, folds=0.003)
    craft.modify(flaps, 'SOLIDIFY', thickness=0.005, offset=1)
    craft.settle(flaps)
    def rise(t, d):  # the seat dips between its two arches
        k = smoothly(half * s, half * s * 0.45, d)
        return 0.012 + k * (0.018 + pommel * 0.55 * smoothly(0.20, 0.0, t) + cantle * 0.62 * smoothly(0.78, 1.0, t)) + 0.012 * smoothly(0.5, 0.0, abs(t - 0.5))
    top = tack.spread(h, front + 0.006, rear - 0.006, half * 1.06 * s, seat, 'saddle seat', off=0.026, pad=rise, folds=0.0)
    seat_sheet = maps.duplicate([top], 'saddle sheet')
    for v, n in [(v, v.normal.copy()) for v in seat_sheet.data.vertices]: v.co += n * 0.002
    seat_sheet.hide_render = True
    craft.modify(top, 'SOLIDIFY', thickness=0.010, offset=-1)
    craft.settle(top)
    a, ridge = arch(h, front, pommel * s, half * s, look, lean[0], edge=metal, name='pommel', **(boards or {}))
    b, ridge2 = arch(h, rear, cantle * s, half * 1.08 * s, look, lean[1], edge=metal, name='cantle', **(boards or {}))
    over = craft.tree_of(craft.join([maps.duplicate([t], 'x') for t in (h.body, cloth, flaps)], 'under girth'))
    belts = []
    for i in range(girths): belts += tack.girth(h, front + (0.17 + 0.14 * i) * s, leather, wide=0.038, over=over, sewn=sewn)
    studs = []
    if metal:
        for line, out in ((ridge, -1), (ridge2, 1)):
            for i in range(2, len(line) - 2, 3): studs.append(saddlery.rivet(line[i] + Vector((0, out * 0.012, -0.020)), Vector((0, out, 0.1)).normalized(), metal, 0.006))
    hang = {side: (front + 0.155 * s, k) for side, k in (('L', 1), ('R', -1))}
    kinds = dict(cloth=([cloth, rims[0]], 'wool', 380, None, 0.5), flaps=([flaps], 'leather', 150, None, 1.0), seat=([top], 'leather', 200, 'body', 1.0), tree=([*a, *b, *studs], 'wood', 380, 'body', 1.0), girths=(belts, 'leather', 160, None, 1.0))
    if fringe: kinds['fringe'] = (rims[1:], None, 0, None)
    return kinds, [cloth, flaps, top], [sheet, seat_sheet], hang


def stirrups(r, h, hang, metal, leather, size=0.060, high=0.145, sole=0.036, sewn=None, over=None, bar=0.0045):
    """
    For the feet of a rider who sits: an iron under each ball of the foot, with a flat tread, and its leather up the inside of the leg to the saddle. Returns (things, weights): irons go with the shin, leathers from the trunk to it
    """
    irons, straps, tops = [], [], {}
    for side, k in (('L', 1), ('R', -1)):
        heel, toe = r.at('foot.' + side), r.at('toe2-1.' + side)
        ahead = (toe - heel).normalized()
        down = Vector((0, 0, -1))
        down = (down - ahead * down.dot(ahead)).normalized()
        across = ahead.cross(down).normalized()
        ball = heel.lerp(toe, 0.92)
        points = [v.co for v in r.body.data.vertices if (v.co - ball).length < 0.055]
        low = max((p - ball).dot(down) for p in points) if points else 0.02
        tread = ball + down * (low + 0.013)
        plate = []
        for i in range(21):
            a = 2 * math.pi * i / 20
            plate.append(tread + across * size * 0.92 * math.copysign(abs(math.cos(a)) ** 0.6, math.cos(a)) + ahead * sole * math.copysign(abs(math.sin(a)) ** 0.6, math.sin(a)))
        b = bmesh.new()
        b.faces.new([b.verts.new(p) for p in plate[:-1]])
        iron = craft.from_bmesh(b, 'stirrup tread', metal)
        craft.modify(iron, 'SOLIDIFY', thickness=0.0055, offset=0)
        craft.modify(iron, 'BEVEL', width=0.0015, segments=2)
        irons.append(craft.settle(iron))
        up = Vector((0, 0, 1))
        bow = [tread + across * size * math.cos(a) * (1 if abs(math.cos(a)) > 0.5 else 1.0) + up * high * 0.86 * math.sin(a) ** 0.85 for a in [math.pi * i / 16 for i in range(17)]]
        irons.append(craft.rope(bow, [bar * (1.7 - 0.9 * math.sin(math.pi * i / 16)) for i in range(17)], 'stirrup bow', metal, flat=1.5))
        eye = tread + up * high
        irons.append(tack.ring(eye, ahead, 0.013, bar, metal, 'stirrup eye'))
        y, _ = hang[side]
        line = tack._across(h, y, off=0.030)
        top = min(line, key=lambda q: abs(q[0] - k * 0.16 * h.size))[1]
        rows = []
        for i in range(25):
            p = top.lerp(eye, i / 24)
            near, n, _, _ = h.tree.find_nearest(p)
            if near is not None and (p - near).dot(n) < 0.028: p = near + n * 0.028
            rows.append(p)
        rows = [rows[0], *[(a + b + c) / 3 for a, b, c in zip(rows, rows[1:], rows[2:])], rows[-1]]
        straps += saddlery.strap(rows, [Vector((k, 0, 0.1)).normalized()] * len(rows), 0.026, 0.0045, 'stirrup leather', leather, stitches=sewn, seed=5 + k)
        tops[k] = (top, eye)
    def weights(p, w=None):
        k = 1 if p.x > 0 else -1
        top, eye = tops[k]
        t = max(0.0, min(1.0, (top.z - p.z) / (top.z - eye.z)))
        t = smoothly(0.15, 1.0, t)
        return {'body': 1 - t, 'shin' + ('L' if k > 0 else 'R'): t + 1e-6}
    return irons, straps, weights

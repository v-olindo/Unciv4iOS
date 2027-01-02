"""
What engines are covered and hung with: hides as they came off the beast, hurdles of woven willow, chains of forged links. They lie in x and y and look along z; a chain hangs down from its origin.
"""
import math
import random
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector, noise
import finish as F
from hard import *
from hard import _tube


def cow(name, kind):
    """Raw hide, hair side out: red-brown, black-brown, dun, or pied; or the bare side of one"""
    if kind == 'flesh': return F.canvas(name, (0.250, 0.170, 0.095), rough=0.82, dust=0.2, stains=0.85)
    color, patch = {'red': ((0.110, 0.045, 0.021), None), 'black': ((0.026, 0.019, 0.015), None), 'dun': ((0.205, 0.130, 0.068), None), 'pied': ((0.085, 0.037, 0.020), (0.500, 0.450, 0.370))}[kind]
    return F.pelt(name, color, patch)


def _outline(a, wide, high, rnd):
    """How far the edge of a hide is from its middle: a body with four legs and a neck"""
    c, s = math.cos(a), math.sin(a)
    box = 1 / max(abs(c) / (wide / 2), abs(s) / (high / 2))
    round_ = 1 / math.sqrt((c / (wide / 2)) ** 2 + (s / (high / 2)) ** 2)
    r = 0.38 * box + 0.62 * round_
    corner = math.atan2(high, wide)
    for q in (corner, math.pi - corner, -corner, corner - math.pi):  # the legs
        d = (a - q + math.pi) % (2 * math.pi) - math.pi
        r *= 1 + 0.17 * math.exp(-(d / 0.15) ** 2)
    return r * (1 + 0.050 * math.sin(3 * a + rnd[0]) + 0.04 * math.sin(7 * a + rnd[1]) + 0.022 * math.sin(17 * a + rnd[2]) + 0.014 * math.sin(41 * a + rnd[0]))


def hide(wide, high, look, seed=0, curl=0.030, made_of='rawhide', name='hide', dense=1.0):
    """One skin, its edges curled up as it dried. Far away it is five corners."""
    r = random.Random(seed)
    phase = [r.uniform(0, 6.28) for _ in range(3)]
    def spread(rings, steps, thick):
        b = bmesh.new()
        rows = []
        for i in range(rings + 1):
            q = i / rings
            row = []
            for j in range(steps if i else 1):
                a = 2 * math.pi * j / steps
                d = _outline(a, wide, high, phase) * q
                x, y = math.cos(a) * d, math.sin(a) * d
                z = 0.016 + 0.014 * noise.noise(Vector((x * 3.1 + seed * 7.7, y * 3.1, 1.3))) + curl * q ** 7 * (0.55 + 0.9 * noise.noise(Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, seed * 3.1))))
                row.append(b.verts.new((x, y, z)))
            rows.append(row)
        for i in range(rings):
            for j in range(steps):
                k = (j + 1) % steps
                b.faces.new((rows[0][0], rows[1][j], rows[1][k]) if i == 0 else (rows[i][j], rows[i + 1][j], rows[i + 1][k], rows[i][k]))
        if thick:
            out = [b.verts.new((v.co.x, v.co.y, v.co.z - thick)) for v in rows[-1]]
            for j in range(steps): b.faces.new((rows[-1][j], out[j], out[(j + 1) % steps], rows[-1][(j + 1) % steps]))
        return b
    high_ = mesh(spread(12, 144, 0.02), name + ' high', look, sharp=180)
    low = spread(2, 13, 0.02)
    away = spread(1, 5, 0)
    return [Bit(mesh(low, name, sharp=70), [high_], made_of, mesh(away, name + ' far', sharp=180), dense)]


def hurdle(wide, high, look, made_of='timber', name='hurdle', every=0.12, withe=0.0105, far='low', dense=1.0, outline=None):
    """Woven willow from (0, 0) to (wide, high): uprights, and withes that go in front of one and behind the next. [outline]: of (x, y), what is outside is cut off"""
    rnd = random.Random(f'{name}{wide}')
    def within(x, y):
        if not outline: return True
        inside = False
        for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
            if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0: inside = not inside
        return inside
    things, count = [], max(2, round(wide / every))
    for i in range(count + 1):
        x = wide * i / count
        ys = [y for y in (high * k / 24 for k in range(25)) if within(x, y)]
        if len(ys) > 1: things.append(mesh(_tube([Vector((x + rnd.uniform(-0.01, 0.01), y, 0)) for y in (ys[0], (ys[0] + ys[-1]) / 2, ys[-1] + 0.02)], lambda t: 0.014, 6), 'upright', look, sharp=180))
    rows = int(high / (withe * 1.75))
    steps = count * 4
    for j in range(rows):
        y, phase, lean = (j + 0.5) * high / rows, math.pi * (j % 2), rnd.uniform(-0.006, 0.006)
        run = []
        for i in range(steps + 1):
            x = wide * i / steps
            if within(x, y): run.append(Vector((x, y + lean * math.sin(3 * x) + 0.003 * math.sin(9 * x + j), 0.017 * math.cos(math.pi * x / (wide / count) + phase))))
            elif len(run) > 2: break
        if len(run) > 2: things.append(mesh(_tube(run, lambda t, r=withe * rnd.uniform(0.85, 1.1): r, 5), 'withe', look, sharp=180))
    base = sheet(outline or [(0, 0), (wide, 0), (wide, high), (0, high)], 0.036, look, made_of, 0.002, name, far, dense)
    bpy.data.objects.remove(base[0].tall.pop())
    base[0].low.matrix_world = Matrix.Translation((0, 0, -0.018))
    base[0].tall = things
    return base


def chain(long, look, link=0.095, wire=0.0075, name='chain', far=True):
    """Hangs from the origin down along -z"""
    count = max(2, round(long / (link * 0.78)))
    step, things = long / count, []
    for i in range(count):
        pts = []
        for k in range(16):
            a = 2 * math.pi * k / 16
            x, z = math.sin(a) * link * 0.27, math.cos(a) * link * 0.30 + math.copysign(link * 0.20, math.cos(a))
            pts.append(Vector((x if i % 2 else 0, 0 if i % 2 else x, z - step * (i + 0.5))))
        things.append(mesh(_tube(pts, lambda t: wire, 6, True), 'link', look, sharp=180))
    low = mesh(_tube([Vector((0, 0, 0)), Vector((0, 0, -long))], lambda t: link * 0.25, 4), name, sharp=60)
    return [Bit(low, things, 'forged', mesh(_tube([Vector((0, 0, 0)), Vector((0, 0, -long))], lambda t: link * 0.25, 3), name + ' far', sharp=60) if far else None)]

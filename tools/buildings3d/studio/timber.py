"""Parts that several peoples build with: thatch, daub, posts, palisades, and what stands about at a house. All in metres, fronts along -y."""
import math
import random
import bpy
import bmesh
from mathutils import Vector, noise
from craft import L, PLAINER, add, array, box, carve, face, from_bmesh, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle, strands
from slots import NATION1, NATION2, PLAIN, ROOF, WALL, slot

GROUND = -3.0


def materials():
    """By name, as long as this Blender session lasts"""
    return {
        "thatch": slot("thatch", "thatch", (1.0, 0.97, 0.92), ROOF, 1.0, scale=1 / DENSER), "straw": slot("straw", "thatch", (1.05, 0.88, 0.58), rough=1.0, scale=1 / DENSER),
        "daub": slot("daub", "plaster", (1.02, 0.95, 0.84), WALL), "wattle": slot("wattle", "wattle", (0.86, 0.70, 0.52)), "earth": slot("earth", "plaster", (0.84, 0.70, 0.52)),
        "oak": slot("oak", "planks", (0.70, 0.52, 0.37)), "bark": slot("bark", "planks", (0.56, 0.41, 0.29)), "silver": slot("silver", "planks", (0.82, 0.74, 0.64)), "pale": slot("pale", "planks", (1.0, 0.82, 0.60)),
        "dark": slot("dark", "planks", (0.10, 0.075, 0.055)), "stone": slot("stone", "rubble", (0.92, 0.88, 0.80)), "rock": slot("rock", "rock", (0.90, 0.86, 0.78)), "turf": slot("turf", "garden", (0.66, 0.80, 0.46)),
        "clay": slot("clay", "plaster", (0.78, 0.44, 0.28)), "grain": slot("grain", "plaster", (0.95, 0.73, 0.36)), "ash": slot("ash", "plaster", (0.30, 0.28, 0.27)), "fire": slot("fire", "flat", (1.5, 0.62, 0.20)),
        "cloth": slot("cloth", "cloth", (1.0, 1.0, 1.0), NATION1), "cloth2": slot("cloth2", "cloth", (1.0, 1.0, 1.0), NATION2), "painted": slot("painted", "planks", (1.5, 1.5, 1.5), NATION1), "bone": slot("bone", "plaster", (1.1, 1.05, 0.94)),
        "skin": slot("skin", "plaster", (0.86, 0.60, 0.44)), "wool": slot("wool", "cloth", (0.62, 0.36, 0.26)), "linen": slot("linen", "cloth", (0.94, 0.88, 0.74)), "bronze": slot("bronze", "metal", (0.94, 0.68, 0.34), rough=0.4, metal=1.0),
    }


class _Lazy:
    def __getattr__(self, name):
        known = bpy.data.materials.get(name)
        return known or materials()[name]


M = _Lazy()


# A loop close above each cut edge keeps the shade there from running over the whole course.
def loops(): return L([0, 0.1, 0.2, 0.4, 0.6, 0.8, 1], [0, 0.18, 1], [0, 1])


# Straw has a picture of its own for roofs modelled here (tools/materials3d/patterns/straw.py): stalks without any edges of courses, 96 pixels high, 26.7 of them to the metre where others
# have 10.7. Every course gets half of its height, so that it is as sharp along the stalks as across them. Before, a course had 8 pixels for a metre and a half.
DENSER = 2.5


def fringe(edge, seed=1, every=0.34, long=(0.10, 0.34), material=None):
    """Ends of straw that stick out over a cut edge: thin blades, each of its own length and colour. [edge]: points along it, each with the way down the roof and the way out of it"""
    if not L.fine: return []
    rnd = random.Random(seed * 31 + 7)
    b = bmesh.new()
    tones = b.verts.layers.float_color.new("paint")
    for (p, down, out), (q, down1, out1) in zip(edge, edge[1:]):
        side = q - p
        for _ in range(max(1, round(side.length / (every * L(0.25, 1.6 if PLAINER.on else 1, 1)) + rnd.uniform(-0.4, 0.4)))):
            t = rnd.random()
            at, way, up = p.lerp(q, t), down.lerp(down1, t).normalized(), out.lerp(out1, t).normalized()
            across = side.normalized() * rnd.uniform(0.045, 0.10)
            far = rnd.uniform(*long)
            tip = at + way * far + up * rnd.uniform(-0.03, 0.05) + across * rnd.uniform(-1.2, 1.2)
            root = at - way * rnd.uniform(0.18, 0.32) - up * 0.03
            f = b.faces.new([b.verts.new(v) for v in (root - across, root + across, tip)])
            tone = rnd.uniform(0.74, 1.16)
            for v in f.verts: v[tones] = (tone, tone, tone * 0.96, 1)
            f.normal_update()
            if f.normal.dot(up) < 0: f.normal_flip()
    thing = from_bmesh(b, "fringe", material or M.thatch)
    return slight([thing])


def bands(rows_of):
    """[rows_of]: for each strip between two rows its course and whether it is the cut edge"""
    out = []
    for course, edge, t0, t1 in rows_of:
        along = (0.37 * course + 0.11, DENSER)           # no two courses with the same stalks above each other
        low = 0.04 + 0.46 * (course % 2)
        out.append((low, low + 0.08, *along) if edge else (low + 0.46 * t0, low + 0.46 * t1, *along))
    return out


def thatching(z0, z1, seed, moss=0.3, sooty=True):
    """Streaks down the slope, darker under each course, green where it stays wet, black around the smoke hole"""
    def shade(p, n):
        t = (p.z - z0) / max(0.1, z1 - z0)
        # Between corners paint is spread wide: what is as narrow as a stalk has to come from the picture
        streak = 1 + L(0.16, 0.06, 0.06) * noise.noise((math.atan2(p.y, p.x) * 7 + seed, p.x * 1.1, seed * 1.7)) + 0.10 * speckle(p, 0.9, seed)
        wet = max(0.0, speckle(p, 2.6, seed + 9) + 0.05) * moss * (1.2 - t)
        soot = max(0.0, (t - 0.84) / 0.16) * (0.22 if sooty else 0.0)
        lip = 0.60 if n.z < 0.12 else 1.0
        k = 1.10 * streak * (0.94 + 0.10 * t) * (1 - soot) * lip
        return k * (1 - wet * 0.55), k * (1 - wet * 0.18), k * (1 - wet * 0.70)
    return shade


def thatch(w, d, eave, top, ridge=0.0, power=2.0, courses=3, thick=0.42, seed=1, lift=(), moss=0.35, rag=0.10, over=0.0, belly=0.10, sooty=True, material=None):
    """
    Roof of thatch over an outline of [w] by [d] (rounder or squarer by [power]) up to a ridge of that length along x: cone, hipped or anything between. Laid in courses, each ending in a thick
    cut edge above the next; uneven at the eaves and swept up over doors. [lift]: (angle in degrees with 270 at the front, half width, metres).
    """
    material = material or M.thatch
    around, across = L(120, 22, 10), courses if L.fine else 1
    rnd = random.Random(seed)

    def edge(a):
        c, s = math.cos(a), math.sin(a)
        k = (abs(c) ** power + abs(s) ** power) ** (-1 / power)
        return c * k * w / 2, s * k * d / 2

    def raised(a):
        up = 0
        for at, half, by in lift:
            far = abs((math.degrees(a) - at + 180) % 360 - 180)
            if far < half * 1.6: up += by * (0.5 + 0.5 * math.cos(math.pi * min(1, far / (half * 1.6))))
        return up

    def at(a, t, out=0.0, down=0.0):
        """Point on the slope: t from eave to ridge, [out] along the slope's own outward side"""
        x, y = edge(a)
        rx = max(-ridge / 2, min(ridge / 2, x * ridge / w if ridge else 0))
        q = t + belly * math.sin(math.pi * t) * 0.5
        px, py = x + (rx - x) * t, y * (1 - t)
        z = eave + (top - eave) * q + raised(a) * (1 - t) ** 2.2 - down
        wob = noise.noise((math.cos(a) * 2.2 + seed, math.sin(a) * 2.2, t * 3)) * 0.10
        side = math.hypot(x, y) or 1
        return Vector((px + x / side * (out + wob), py + y / side * (out + wob), z + (out * 0.5)))

    rows = []
    angles = [2 * math.pi * k / around for k in range(around)]
    if power > 3.5:                     # its corners have to be points of it
        corners = [math.atan2(b * d, a * w) % (2 * math.pi) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        if not L.fine: angles = sorted(corners + [0, math.pi / 2, math.pi, 1.5 * math.pi]); around = 8
        else:
            for c in corners: k = min(range(around), key=lambda i: abs(angles[i] - c)); angles[k] = c
    ragged = lambda a, c: rag * (noise.noise((math.cos(a) * 6 + c * 3.3, math.sin(a) * 6, seed * 2.1)) + 0.5 * noise.noise((math.cos(a) * 17, math.sin(a) * 17 + c, seed)))
    strips = []
    if L.fine:
        rows.append([at(a, 0.16, -0.25, 0.30) for a in angles])                      # below the eaves, back to the wall
        strips.append((0, True, 0, 0))
    for c in range(across):
        t0, t1 = c / across * 0.93, (c + 1) / across * 0.93
        drop = thick * (1.0 if c == 0 else 0.55)
        low = [at(a, t0, 0.02, drop + ragged(a, c)) for a in angles]
        rim = [at(a, t0 + 0.012, 0.12 if c == 0 else 0.13, drop * 0.28 + ragged(a, c) * 0.8) for a in angles]
        if L.fine: rows += [low, rim]; strips.append((c, True, 0, 0))
        else: rows.append([at(a, 0, 0.05, thick * 0.6) for a in angles])
        for s in loops()[1:-1]: rows.append([at(a, t0 + (t1 - t0) * s, 0.07) for a in angles])
        strips += [(c, False, s, e) for s, e in zip(loops(), loops()[1:])]
    rows.append([at(a, 0.93, 0.03) for a in angles])
    if ridge < 0.1:
        rows.append([at(a, 0.975, 0.10) for a in angles])
        rows.append([Vector((0, 0, top + 0.05))] * around)
    else: rows.append([Vector((max(-ridge / 2, min(ridge / 2, edge(a)[0] * ridge / w)), 0, top + 0.06)) for a in angles])
    ends = []
    if L.fine:
        for c in range(across):
            t0 = c / across * 0.93
            points = []
            for a in angles + angles[:1]:
                p, q = at(a, t0, 0.04, thick * (0.55 if c == 0 else 0.30) + ragged(a, c)), at(a, t0 + 0.05, 0.04)
                way = (p - q).normalized(); out_ = Vector((math.cos(a), math.sin(a), 0.9)); points.append((p, (way + Vector((0, 0, -0.25))).normalized(), (out_ - way * out_.dot(way)).normalized()))
            ends += fringe(points, seed + c, 0.30 if c == 0 else 0.42, material=material)
    while len(strips) < len(rows) - 1: strips.append((courses - 1, False, 0.8, 1.0))
    girth = math.pi * (w + d) / 2 * 0.8
    roof = grid(rows, material, "thatch", closed=True, bands=bands(strips) if L.fine else None, across=[girth * a / (2 * math.pi) for a in angles + [2 * math.pi]])
    b = bmesh.new(); b.from_mesh(roof.data)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if sum(f.normal.z * f.calc_area() for f in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
    b.to_mesh(roof.data); b.free()
    if L.fine: roof.data.set_sharp_from_angle(angle=math.radians(48))
    roof["unwrap"], roof["fit"] = "round", 1
    paint(roof, thatching(eave, top, seed, moss, sooty))
    out = [roof] + ends
    if L.high:
        mesh = roof.data
        up = [f for f in mesh.polygons if f.normal.z > 0.2]
        points = [f.center.copy() for f in up]; normals = [f.normal.copy() for f in up]
        flow = [(Vector((0, 0, -1)) + n * n.z).normalized() for n in normals]
        out.append(strands(points, normals, flow, 0.55, M.thatch, 9000, 0.016, seed))
    return out


def gable_thatch(length, width, eave, top, seed=1, thick=0.42, courses=2, moss=0.35, sag=0.12, over=0.35, hips=0.0, material=None):
    """Thatch over two slopes, ridge along x, sagging between its gables. [hips]: how much shorter the ridge is than the eaves, on both ends"""
    material = material or M.thatch
    along, n = L(40, 7, 2), courses if L.fine else 1
    half, reach = width / 2, length / 2 + over

    def at(s, t, side, out=0.0, down=0.0):
        x = s * (reach - hips * t)
        bow = -sag * (1 - s * s) * t
        wob = noise.noise((x * 0.9 + seed, t * 3, side * 2.0)) * 0.10
        y = side * (half * (1 - t) + out + wob * (1 - t))
        return Vector((x, y, eave + (top - eave) * (t + 0.05 * math.sin(math.pi * t)) + bow + out * 0.6 - down))

    stations = [(-1 + 2 * k / along) for k in range(along + 1)]
    ragged = lambda s, c, side: 0.10 * (noise.noise((s * reach * 1.6, c * 3.3 + side, seed)) + 0.5 * noise.noise((s * reach * 5, c, seed + side)))
    section, ends = [], []
    for side in (-1, 1):
        for c in range(n if L.fine else 0):
            t0, points = c / n * 0.95, []
            for s in stations:
                p, q = at(s, t0, side, 0.05, thick * (0.55 if c == 0 else 0.30) + ragged(s, c, side)), at(s, t0 + 0.05, side, 0.05)
                way = (p - q).normalized(); out_ = Vector((0, side, 1.0)); points.append((p, (way + Vector((0, 0, -0.25))).normalized(), (out_ - way * out_.dot(way)).normalized()))
            ends += fringe(points, seed * 3 + c * 2 + side, 0.26 if c == 0 else 0.38, material=material)
        half_rows, strips = [], []
        for c in range(n):
            t0 = c / n * 0.95
            drop = thick * (1.0 if c == 0 else 0.55)
            half_rows.append([at(s, t0, side, 0.03, drop * (1 if L.fine else 0.6) + ragged(s, c, side)) for s in stations])
            if L.fine: half_rows.append([at(s, t0 + 0.014, side, 0.12 if c == 0 else 0.13, drop * 0.28 + ragged(s, c, side) * 0.8) for s in stations]); strips.append((c, True, 0, 0))
            strips += [(c, False, s, e) for s, e in zip(loops(), loops()[1:])]
            for q in loops()[1:-1]: half_rows.append([at(s, t0 + 0.95 / n * q, side, 0.07) for s in stations])
        section.append(half_rows)
    crown = [[at(s, 1.0, 1, 0.0) + Vector((0, 0, 0.10)) for s in stations]]
    rows = section[0] + crown + section[1][::-1]
    slope = bands(strips)
    roof = grid(rows, material, "thatch", bands=slope + [(q[1], q[0], *q[2:]) for q in slope[::-1]] if L.fine else None, across=[(s + 1) * reach for s in stations])
    b = bmesh.new(); b.from_mesh(roof.data)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if sum(f.normal.z * f.calc_area() for f in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
    b.to_mesh(roof.data); b.free()
    if L.fine:                            # the cut ends over the gables, as thick as the roof
        modify(roof, "SOLIDIFY", thickness=thick * 0.85, offset=-1.0, use_rim=True, use_rim_only=True); settle(roof)
    roof.data.polygons.foreach_set("use_smooth", [True] * len(roof.data.polygons))
    roof.data.set_sharp_from_angle(angle=math.radians(48))
    shade = thatching(eave, top, seed, moss, False)
    paint(roof, lambda p, m: shade(Vector((p.x, p.y, p.z)), m))
    roof["fit"] = 1
    out = [roof] + ends
    if L.fine:                            # spars over the ridge
        count = L(14, max(4, int(length / 1.1)), 0)
        for i in range(count):
            x = (i / (count - 1) - 0.5) * (length - hips) * 0.94
            z = top + 0.05 - sag * (1 - (x / reach) ** 2)
            for s in (1, -1): out.append(pole((x - 0.05 * s, -0.42 * s, z - 0.16), (x + 0.05 * s, 0.34 * s, z + 0.40), 0.05, M.silver, sides=L(8, 3, 3), cap=False))
    if L.high:
        up = [f for f in roof.data.polygons if f.normal.z > 0.2]
        normals = [f.normal.copy() for f in up]
        out.append(strands([f.center.copy() for f in up], normals, [(Vector((0, 0, -1)) + q * q.z).normalized() for q in normals], 0.55, M.thatch, 9000, 0.016, seed))
    return out


def dirty(h, seed=0, splash=0.45, strength=0.34):
    """Rain splashes earth up a wall, and it is paler under the eaves"""
    def shade(p, n):
        low = max(0.0, 1 - max(0.0, p.z) / splash) if p.z < splash else 0.0
        k = 1 + 0.12 * speckle(p, 1.1, seed) + 0.05 * min(1, max(0, p.z / h))
        return k * (1 - strength * low), k * (1 - (strength + 0.06) * low), k * (1 - (strength + 0.14) * low)
    return shade


def round_wall(r, h, seed=1, oval=1.0, door=True, power=2.0):
    """Daub over wattle on a footing of stones, the door cut into it"""
    steps = L(72, 18, 9)
    profile = [(r * 1.02, GROUND), (r * 1.02, 0.0), (r, 0.42), (r * 0.985, h)] if L.fine else [(r, GROUND), (r * 0.99, h)]
    wall = lathe(profile, M.daub, steps, "wall", oval=oval)
    lumps(wall, 0.05, 0.9, seed)
    paint(wall, dirty(h, seed))
    out = [wall]
    if L.fine:
        foot = lathe([(r * 1.10, GROUND), (r * 1.09, 0.20), (r * 1.01, 0.30)], M.stone, steps, "footing", smooth=False, oval=oval)
        lumps(foot, 0.10, 0.5, seed + 3)
        out.append(foot)
    return out


def doorway(y, w=1.0, h=1.6, turn=0.0, x=0.0, leaf=True, z=0.0, frame=None, lintel=True):
    """Posts, lintel and a threshold; the leaf stands half open before the dark inside. [y]: where the wall is, in front of it is less"""
    frame = frame or M.oak
    out = [box((w, 0.10, h), (0, y - 0.02, z), M.dark)]
    if L.fine:
        for s in (1, -1): out.append(box((0.22, 0.30, h + 0.10), (s * (w / 2 + 0.06), y - 0.10, z - 0.05), frame, 0.03, turn=s * 2))
        if lintel: out.append(box((w + 0.75, 0.36, 0.22), (0, y - 0.10, z + h), frame, 0.04, turn=1.5))
        out.append(box((w + 0.3, 0.55, 0.12), (0, y - 0.30, z), M.stone, 0.03))
        if leaf: out.append(box((w * 0.55, 0.07, h * 0.94), (-w * 0.48, y - 0.40, z + 0.04), M.oak, turn=-62))
    return [move(t, (x, 0, 0), 0) for t in place(out, (0, 0, 0), turn)]


def jar(x, y, h=0.8, z=0.0, material=None):
    return [paint(lathe([(h * 0.20, 0), (h * 0.40, h * 0.34), (h * 0.40, h * 0.58), (h * 0.20, h * 0.84), (h * 0.27, h), (h * 0.20, h * 0.98), (0, h * 0.86)] if L.fine else [(h * 0.3, 0), (h * 0.36, h * 0.6), (0, h)], material or M.clay, L(24, 8, 4), "jar", (x, y, z)), lambda p, n: 1 + 0.10 * speckle(p, 0.3))]


def basket(x, y, r=0.35, z=0.0, full=None):
    if not L.fine: return []
    if PLAINER.on and not L.high: return [lathe([(r * 0.8, 0), (r, r * 0.9), (0, r * 1.05)], full or M.grain, 6, "basket", (x, y, z))]
    return [lathe([(r * 0.78, 0), (r, r * 0.9), (r * 0.9, r * 0.92), (r * 0.82, r * 0.70)], M.wattle, L(20, 8, 4), "basket", (x, y, z), smooth=False), lathe([(r * 0.86, r * 0.70), (r * 0.5, r * 1.0), (0, r * 1.08)], full or M.grain, L(20, 8, 4), "grain", (x, y, z))]


def woodpile(x, y, turn=0.0, w=1.8, rows=3, deep=0.9):
    if not L.fine: return [move(box((w, deep, rows * 0.25), (0, 0, 0), M.bark), (x, y, 0), turn)]
    out, rnd = [], random.Random(int(x * 100) + int(y * 10))
    for k in range(rows):
        n = int(w / 0.30) - k % 2
        for i in range(n):
            px = (i - (n - 1) / 2) * 0.30 + rnd.uniform(-0.03, 0.03)
            far = deep / 2 * rnd.uniform(0.85, 1.1)
            log = pole((px, -far, 0.14 + k * 0.25), (px, far, 0.14 + k * 0.25), 0.14 * rnd.uniform(0.85, 1.1), M.bark, sides=L(10, 5, 3))
            log.data.materials.append(M.pale)
            for f in log.data.polygons:
                if abs(f.normal.y) > 0.8: f.material_index = 1
            out.append(log)
    return place(out, (x, y, 0), turn)


def hurdle(points, h=0.95, seed=1):
    """Woven fence between posts"""
    out = []
    for i, (a, b) in enumerate(zip(points, points[1:])):
        long = math.hypot(b[0] - a[0], b[1] - a[1]); turn = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        n = max(1, int(long / L(0.12, 0.8, 9)))
        if L.high:
            for r in range(9):
                z = 0.08 + r * 0.10
                out.append(pole((a[0], a[1], z), (b[0], b[1], z + 0.02), 0.045, M.wattle, sides=6, bend=0.03))
        else:
            rows = [[Vector((long * k / n, 0.06 * math.sin(k * 1.9 + i), z + 0.05 * noise.noise((k * 0.7, i, seed)))) for k in range(n + 1)] for z in (-0.1, h)]
            sheet = grid(rows, M.wattle, "hurdle", smooth=False)
            if L.fine: modify(sheet, "SOLIDIFY", thickness=0.09, offset=0); settle(sheet)
            out.append(move(sheet, (a[0], a[1], 0), turn))
        if L.fine:
            posts = max(1, int(long / 1.1))
            for k in range(posts + (i == len(points) - 2)):
                t = k / posts
                out.append(pole((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, -0.3), (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, h * 1.18), 0.065, M.bark, 0.045, sides=L(8, 4, 3)))
    return out


def hearth(x, y, r=0.55):
    if not L.fine: return []
    out = [lathe([(r * 1.1, 0.0), (r * 0.7, 0.05), (0, 0.07)], M.ash, L(20, 9, 5), "ash", (x, y, 0))]
    n = L(11, 7, 0)
    for i in range(n):
        a = i * 2 * math.pi / n
        s = box((0.30, 0.24, 0.22), (x + math.cos(a) * r, y + math.sin(a) * r, -0.04), M.rock, 0.05, turn=i * 47)
        out.append(s)
    for i in range(3): out.append(pole((x + math.cos(i * 2.1) * r * 0.7, y + math.sin(i * 2.1) * r * 0.7, 0.05), (x, y, 0.36), 0.05, M.bark, sides=4))
    return out


def rack(x, y, turn=0.0, w=1.9, h=1.5, hangs=None):
    if not L.fine: return []
    out = [pole((s * w / 2, 0, 0), (s * w / 2, 0, h), 0.055, M.bark, sides=L(8, 4, 3)) for s in (1, -1)] + [pole((-w / 2 - 0.15, 0, h * 0.95), (w / 2 + 0.15, 0, h * 0.97), 0.045, M.bark, sides=L(8, 4, 3))]
    sheet = grid([[Vector((-w * 0.38 + w * 0.76 * k / 4, 0.05 * math.sin(k * 1.7 + r), h * 0.94 - r * h * 0.30)) for k in range(5)] for r in range(3)], hangs or M.linen, "hanging")
    modify(sheet, "SOLIDIFY", thickness=0.03, offset=0); settle(sheet)
    return place(out + [sheet], (x, y, 0), turn)


def store(x, y, turn=0.0, seed=1, w=2.2, d=1.9, lift=0.75):
    """Store on four posts, out of reach of mice: wattle walls, a cap of thatch, a ladder"""
    out = []
    for a in (1, -1):
        for b in (1, -1):
            out.append(pole((a * w * 0.36, b * d * 0.36, -0.5), (a * w * 0.36, b * d * 0.36, lift), 0.13, M.bark, sides=L(10, 5, 3)))
            if L.fine: out.append(lathe([(0.26, 0), (0.28, 0.07), (0, 0.08)], M.rock, L(16, 6, 4), "cap", (a * w * 0.36, b * d * 0.36, lift - 0.08)))
    wall = box((w, d, 1.15), (0, 0, lift + 0.06), M.wattle, 0.0, taper=1.06)
    out += [box((w * 1.10, d * 1.12, 0.12), (0, 0, lift), M.oak), wall] + place(thatch(w * 1.55, d * 1.70, lift + 1.05, lift + 2.55, ridge=w * 0.30, power=3.0, courses=2, thick=0.30, seed=seed, sooty=False))
    if L.fine:
        out += doorway(-d / 2 * 1.02, 0.55, 0.75, leaf=False, z=lift + 0.15, lintel=False)
        for s in (1, -1): out.append(pole((s * 0.22, -d * 0.5 - 0.75, 0), (s * 0.22, -d * 0.5 - 0.05, lift + 0.5), 0.05, M.silver, sides=L(8, 4, 3)))
        for k in range(4): t = (k + 0.6) / 4.6; out.append(pole((-0.26, -d * 0.5 - 0.75 + 0.70 * t, t * (lift + 0.5)), (0.26, -d * 0.5 - 0.75 + 0.70 * t, t * (lift + 0.5)), 0.04, M.silver, sides=L(8, 3, 3), cap=False))
    return place(out, (x, y, 0), turn)


def stack(x, y, r=1.0, h=2.1, seed=1):
    """Hay around a pole"""
    s = lathe([(r * 0.86, 0), (r * 1.04, h * 0.28), (r * 0.92, h * 0.52), (r * 0.50, h * 0.82), (r * 0.12, h), (0, h * 1.02)] if L.fine else [(r, 0), (r * 0.9, h * 0.5), (0, h)], M.straw, L(40, 11, 6), "stack", (x, y, 0))
    lumps(s, 0.14, 0.6, seed, keep_foot=True)
    paint(s, lambda p, n: 1 + 0.18 * speckle(p, 0.5, seed) - 0.20 * max(0, 1 - p.z / 0.5))
    return [s] + ([pole((x, y, h * 0.9), (x + 0.05, y, h * 1.28), 0.06, M.bark, sides=L(8, 4, 3))] if L.fine else [])


def person(x, y, turn=0.0, wool=None, h=1.75, z=0.0):
    """Small figure: cloak, head, one arm out. Seen from high above"""
    if not L.fine: return []
    wool = wool or M.wool
    body = lathe([(h * 0.13, 0.0), (h * 0.155, h * 0.25), (h * 0.125, h * 0.55), (h * 0.145, h * 0.74), (h * 0.05, h * 0.84)], wool, L(20, 7, 4), "cloak", oval=0.72)
    head = lathe([(h * 0.045, h * 0.82), (h * 0.075, h * 0.89), (h * 0.070, h * 0.96), (0, h * 1.0)], M.skin, L(20, 6, 4), "head")
    hair = lathe([(h * 0.080, h * 0.92), (h * 0.070, h * 0.99), (0, h * 1.03)], M.bark, L(20, 6, 4), "hair")
    arms = [pole((s * h * 0.11, 0, h * 0.72), (s * h * 0.16, -h * 0.13, h * 0.48), h * 0.035, M.skin if s > 0 else wool, sides=L(8, 4, 3)) for s in (1, -1)]
    return place([body, head, hair] + arms, (x, y, z), turn)


def banner(x, y, z, w, h, material=None, turn=0.0):
    """Cloth that hangs, with a border of the second colour"""
    material = material or M.cloth
    n = L(12, 3, 1)
    sheet = grid([[Vector((-w / 2 + w * k / n, 0.05 * math.sin(k * 2.0 + r * 1.3) * (r / 2), -h * r / 2)) for k in range(n + 1)] for r in range(3)], material, "banner")
    out = [sheet]
    if L.fine: out.append(grid([[Vector((-w / 2 + w * k / n, 0.05 * math.sin(k * 2.0 + 2.6) - 0.02, -h * q)) for k in range(n + 1)] for q in (0.84, 1.0)], M.cloth2, "border"))
    for t in out: modify(t, "SOLIDIFY", thickness=0.03, offset=0); settle(t)
    return slight(place(out, (x, y, z), turn))


def standard(x, y, h=7.5, w=1.1, long=2.6, turn=0.0):
    """Pole with a cross-bar, a long banner and a point of bronze"""
    out = [pole((0, 0, -0.5), (0, 0, h), 0.085, M.oak, 0.06, sides=L(10, 5, 3)), pole((-w * 0.62, -0.06, h * 0.93), (w * 0.62, -0.06, h * 0.93), 0.05, M.oak, sides=L(10, 4, 3))]
    if L.fine: out.append(lathe([(0.09, h), (0.15, h + 0.16), (0.06, h + 0.34), (0, h + 0.55)], M.bronze, L(16, 6, 4), "point"))
    return place(out + banner(0, -0.10, h * 0.92, w, long), (x, y, 0), turn)


def stake_row(length, h, r=0.15, seed=1, y=0.0, gap=1.02, material=None, tall=0.10):
    """Trunks side by side, each of its own height and girth, pointed with an axe"""
    material = material or M.bark
    rnd = random.Random(seed)
    if not L.fine:
        wall = box((length, r * 1.8, h - GROUND * 0), (0, y, 0), material)
        return [wall, box((length, r * 1.8, 1.0), (0, y, -1.0), material)]
    out, n = [], max(1, round(length / (2 * r * gap)))
    for i in range(n):
        x = ((i + 0.5) / n - 0.5) * length
        k, top = r * rnd.uniform(0.88, 1.10), h * (1 + rnd.uniform(-tall, tall))
        b = (x + rnd.uniform(-0.04, 0.04), y + rnd.uniform(-0.05, 0.05), 0)
        sides = L(12, 5, 3)
        s = lathe([(k * 1.05, -0.8), (k, top * 0.90), (0, top + 0.28)], material, sides, "stake", b)
        s.data.transform(__import__("mathutils").Matrix.Translation(b) @ __import__("mathutils").Matrix.Rotation(rnd.uniform(0, 1.2), 4, 'Z') @ __import__("mathutils").Matrix.Translation([-q for q in b]))
        s.data.materials.append(M.pale)
        s.data.set_sharp_from_angle(angle=math.radians(25))
        for f in s.data.polygons:
            if f.center.z > top * 0.92: f.material_index = 1
        s["unwrap"], s["axis"] = "along", (0, 0, 1)
        t = rnd.uniform(0.86, 1.14)
        out.append(paint(s, lambda p, q, t=t: t * (0.80 + 0.20 * min(1, max(0, p.z) / 0.8))))
    return out


def bank(length, w, h, y=0.0, seed=1, material=None):
    """Earth thrown up, grass on it"""
    n, rows = L(40, 6, 2), [(-1.0, -0.4), (-0.80, 0.18), (-0.45, 0.80), (0.0, 1.0), (0.45, 0.85), (0.80, 0.20), (1.0, -0.4)]
    sheet = grid([[Vector(((k / n - 0.5) * length, y + q * w / 2, t * h * (1 + 0.14 * noise.noise((math.cos(2 * math.pi * k / n) * 1.3, math.sin(2 * math.pi * k / n) * 1.3, q * 2 + seed))))) for k in range(n + 1)] for q, t in rows], material or M.turf, "bank")
    paint(sheet, lambda p, n_: 1 + 0.18 * speckle((p.x % length, p.y, p.z), 1.2, seed))
    return [sheet]

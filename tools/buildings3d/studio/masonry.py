"""Parts of earth, stone and tile: mud brick with soft corners and openings cut into it, dressed and rough stone, tiled roofs, columns, awnings. Metres, fronts along -y."""
import math
import random
import bpy
import bmesh
from mathutils import Matrix, Vector, noise
from craft import L, add, box, carve, face, from_bmesh, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle
from slots import PLAIN, WALL, slot
import timber
from timber import GROUND, M, dirty

EXTRA = {
    "mud": ("plaster", (1.00, 0.86, 0.66), WALL), "lime": ("plaster", (1.10, 1.05, 0.94), WALL), "brown": ("plaster", (0.90, 0.70, 0.48), PLAIN), "chalk": ("plaster", (1.08, 1.03, 0.92), PLAIN), "floor": ("plaster", (0.98, 0.86, 0.68), PLAIN),
    "red": ("plaster", (0.72, 0.27, 0.18), PLAIN), "blue": ("plaster", (0.24, 0.44, 0.62), PLAIN), "ochre": ("plaster", (0.92, 0.66, 0.28), PLAIN), "green": ("plaster", (0.34, 0.54, 0.38), PLAIN),
    "palmmat": ("wattle", (0.96, 0.84, 0.58), PLAIN), "sandstone": ("ashlar", (1.04, 0.90, 0.70), PLAIN), "tuff": ("ashlar", (0.90, 0.74, 0.54), PLAIN), "tile": ("tiles", (0.84, 0.46, 0.33), PLAIN), "ridge": ("plaster", (0.72, 0.36, 0.25), PLAIN), "cream": ("plaster", (1.04, 0.94, 0.77), PLAIN),
    "water": ("pool", (0.80, 1.0, 1.02), PLAIN), "gold": ("metal", (0.98, 0.76, 0.32), PLAIN), "leaf": ("foliage", (0.60, 0.80, 0.42), PLAIN), "lacquer": ("planks", (0.76, 0.22, 0.14), PLAIN), "loess": ("plaster", (1.02, 0.86, 0.60), PLAIN), "granite": ("rock", (1.0, 0.72, 0.60), PLAIN),
    "splitwood": ("planks", (0.76, 0.69, 0.61), PLAIN), "shakes": ("shingles", (0.96, 0.90, 0.80), PLAIN), "logs": ("planks", (0.84, 0.62, 0.42), PLAIN), "white": ("plaster", (1.10, 1.05, 0.95), PLAIN), "slab": ("paving", (1.0, 0.92, 0.80), PLAIN),
}


class _Lazy:
    def __getattr__(self, name):
        if name in EXTRA: return bpy.data.materials.get(name) or slot(name, *EXTRA[name], rough=0.35 if name in ("gold", "water") else 0.9, metal=1.0 if name == "gold" else 0.0)
        return getattr(M, name)


S = _Lazy()


def mud(w, d, h, material=None, soft=0.28, batter=0.05, parapet=0.38, rim=0.26, seed=1, at=(0, 0, 0), foot=True, floor=None, rough=0.05):
    """Block of mud brick under a coat of mud: corners worn round, walls leaning in, a parapet around a sunken roof"""
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    low = GROUND if foot else 0.0
    for v in b.verts:
        k = 1 - batter * (1 if v.co.z > 0 else 0)
        v.co = Vector((v.co.x * w * k, v.co.y * d * k, h if v.co.z > 0 else low))
    if L.fine:
        upright = [e for e in b.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 0.1]
        bmesh.ops.bevel(b, geom=upright, offset=soft, segments=L(6, 2, 1), profile=0.5, affect='EDGES')
    top = max(b.faces, key=lambda f: f.calc_center_median().z)
    if parapet:
        bmesh.ops.inset_region(b, faces=[top], thickness=rim, use_even_offset=True)
        if L.fine:
            hole = bmesh.ops.extrude_face_region(b, geom=[top])
            sunk = [g for g in hole["geom"] if isinstance(g, bmesh.types.BMVert)]
            for v in sunk: v.co.z -= parapet
            bmesh.ops.delete(b, geom=[top], context='FACES') if top.is_valid else None
            top = max((f for f in hole["geom"] if isinstance(f, bmesh.types.BMFace)), key=lambda f: f.calc_area())
    if L.fine and foot:
        for z in L((0.0, 0.35, 0.8, h * 0.6), (0.0, 0.55), ()): bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1))
    if L.high: bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if e.calc_length() > 0.5], cuts=3, use_grid_fill=True)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for f in b.faces: f.material_index = 1 if f.is_valid and f.normal.z > 0.9 and f.calc_center_median().z < h - 0.05 and f.calc_center_median().z > 0.2 else 0
    thing = from_bmesh(b, "mud", material or S.mud, True)
    thing.data.materials.append(floor or S.floor)
    if L.fine: thing.data.set_sharp_from_angle(angle=math.radians(50))
    if rough and L.fine: lumps(thing, rough, 0.9, seed)
    paint(thing, dirty(h, seed, 0.6, 0.26))
    return move(thing, at)


def openings(thing, holes, frame=None, beam=True):
    """Doors and windows cut into the front of a block, dark inside. [holes]: (x, y of the wall, z, width, height); a door stands on the ground"""
    out = [thing]
    for x, y, z, w, h in holes:
        if not L.fine:
            if h > 1.1: out.append(box((w, 0.08, h), (x, y - 0.02, z), M.dark))
            continue
        cutter = box((w, 0.9, h - 0.04), (x, y + 0.12, z + 0.04), M.dark)
        carve(thing, cutter)
        if beam: out.append(box((w + 0.5, 0.30, 0.16), (x, y - 0.03, z + h), frame or M.oak, 0.03, turn=(x * 7) % 3 - 1.5))
        if h > 1.1:
            out.append(box((w * 0.50, 0.07, h * 0.95), (x - w * 0.40, y - 0.25, z + 0.02), frame or M.oak, turn=-68))
            out.append(box((w + 0.3, 0.45, 0.10), (x, y - 0.22, z - 0.02), S.chalk, 0.02))
    return out


def beam_ends(w, y, z, count, r=0.085, out=0.34, material=None):
    return slight([pole((((i + 0.5) / count - 0.5) * w, y + 0.2, z), (((i + 0.5) / count - 0.5) * w, y - out, z - 0.02), r, material or M.oak, sides=L(10, 4, 3)) for i in range(count)]) if L.fine else []


def awning(x, y, z, w, d, h=2.0, cloth=None, sag=0.18, turn=0.0):
    """Cloth or matting on four poles, hanging through"""
    light = timber.PLAINER.on and not L.high
    n = L(10, 2 if light else 3, 1)
    sheet = grid([[Vector(((u / n - 0.5) * w, (v / n - 0.5) * d, h + 0.25 * (v / n) - sag * math.sin(math.pi * u / n) * math.sin(math.pi * v / n) * (1 if L.fine else 0))) for u in range(n + 1)] for v in range(n + 1)], cloth or M.cloth, "awning")
    if L.fine and not light: modify(sheet, "SOLIDIFY", thickness=0.05, offset=0); settle(sheet)
    out = [sheet]
    for a in (1, -1):
        for b in (1, -1): out.append(pole((a * w * 0.47, b * d * 0.46, 0), (a * w * 0.47, b * d * 0.46, h + 0.12 + (0.22 if b > 0 else 0)), 0.065, M.oak, sides=L(8, 4, 3)))
    return place(out, (x, y, z), turn)


def stair(x, y, w, h, run, steps, turn=0.0, material=None):
    """Solid steps that climb along +x"""
    steps = L(steps, steps, 2)
    out = [box((run / steps + 0.02, w, h * (i + 1) / steps + (1.0 if L.fine else 1.0)), ((i + 0.5) / steps * run, 0, -1.0), material or S.mud, 0.03) for i in range(steps)]
    return place(out, (x, y, 0), turn)


def flight(w, h, steps, y, run=0.42, material=None, z=0.0):
    """Steps in front of a platform, climbing away from the viewer. [y]: the platform's edge"""
    steps = L(steps, steps, 2)
    rise = h / steps
    return [box((w, run + 0.06 if not i == steps - 1 else run + 0.3, rise * (i + 1) + 1.0), (0, y - run * (steps - i - 0.5), z - 1.0), material or S.chalk, 0.03) for i in range(steps)]


def oven(x, y, r=0.62):
    """Dome of clay with a glowing mouth"""
    if not L.fine: return [lathe([(r, 0), (r * 0.8, r * 0.8), (0, r * 1.2)], S.brown, 6, "oven", (x, y, 0))]
    dome = lathe([(r * 1.05, -0.1), (r, 0.3), (r * 0.82, r * 0.85), (r * 0.42, r * 1.22), (r * 0.16, r * 1.28), (r * 0.14, r * 1.15)], S.brown, L(28, 11, 6), "oven", (x, y, 0))
    return [lumps(dome, 0.05, 0.4, 3), box((r * 0.7, 0.12, r * 0.55), (x, y - r * 0.95, 0.05), M.dark), box((r * 0.4, 0.05, r * 0.2), (x, y - r * 1.02, 0.08), M.fire)]


def palm(x, y, h=5.5, seed=1, z=0.0):
    """Leaning trunk, fronds that arch over, dates"""
    rnd = random.Random(seed)
    lean = Vector((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.3, 0.3), 0))
    top = Vector((x, y, z + h)) + lean
    out = [pole((x, y, z - 0.3), top, 0.20, M.bark, 0.12, sides=L(12, 5, 3), bend=0.25, cap=False)]
    count = L(22, 10, 6)
    for i in range(count):
        a = 2 * math.pi * i / count + rnd.uniform(-0.2, 0.2)
        way, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        far, drop = h * rnd.uniform(0.34, 0.44), rnd.uniform(0.2, 0.5)
        n = L(7, 3, 2)
        rows = []
        for k in range(n + 1):
            t = k / n
            p = top + way * far * t + Vector((0, 0, h * 0.10 * math.sin(math.pi * t * 0.9) - h * 0.20 * t * t * (0.6 + drop)))
            wide = h * 0.055 * math.sin(math.pi * min(1, 0.15 + t * 0.85))
            rows.append([p + side * wide - Vector((0, 0, wide * 0.5)), p, p - side * wide - Vector((0, 0, wide * 0.5))])
        frond = grid(rows, S.leaf, "frond")
        # One layer in the game: nobody sees them from below
        if sum(f.normal.z for f in frond.data.polygons) < 0: frond.data.flip_normals()
        if L.high: modify(frond, "SOLIDIFY", thickness=0.02, offset=-1); settle(frond)
        out.append(paint(frond, lambda p, q, k=rnd.uniform(0.8, 1.2): k))
    return out


def tiled(w, d, eave, rise, over=0.45, ends=0.30, material=None, trim=None, seed=1, hip=0.0, thick=0.16):
    """Gable roof along x. HIGH lays every cover tile; the game's level has the slab, the raised ridge, verges and a painted board under the eaves"""
    material, half, reach = material or S.tile, d / 2 + over, w / 2 + ends
    slope = rise / (d / 2)
    eave += 0.09                                            # lies on the walls, which must not look through it
    top, low = eave + rise, eave - over * slope
    out = []
    for s in (1, -1):
        slab = grid([[Vector((x, s * half, low)) for x in (-reach, reach)], [Vector((x * (1 - hip), 0, top)) for x in (-reach, reach)]] if L.at == 0 else
                    [[Vector((-reach + 2 * reach * k / 2, s * half * (1 - t), low + (top - low) * t - (0.05 * math.sin(math.pi * t)))) for k in range(3)] for t in (0, 0.5, 1)], material, "roof", smooth=True)
        b = bmesh.new(); b.from_mesh(slab.data); b.normal_update()
        if sum(f.normal.z for f in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        b.to_mesh(slab.data); b.free()
        if L.fine: modify(slab, "SOLIDIFY", thickness=thick, offset=-1, use_rim=True, use_rim_only=True); settle(slab); slab.data.set_sharp_from_angle(angle=math.radians(35))
        slab["fit"] = 0
        k = 1 + 0.03 * s
        paint(slab, lambda p, n, k=k: k * (1 + 0.16 * speckle(p, 1.3, seed)) * (0.90 + 0.12 * (p.z - low) / max(0.1, top - low)))
        out.append(slab)
        if L.high:
            n = int(2 * reach / 0.34)
            for i in range(n): x = -reach + 0.17 + i * 0.34; out.append(pole((x, s * half * 1.01, low + 0.05), (x, 0, top + 0.05), 0.085, material, sides=8))
    if L.fine:
        out.append(pole((-reach - 0.05, 0, top + 0.06), (reach + 0.05, 0, top + 0.06), 0.17, S.ridge, sides=L(12, 6, 3)))
        for s in (1, -1):
            for q in (1, -1): out.append(pole((q * (reach - 0.02), s * half, low + 0.07), (q * (reach - 0.02), 0, top + 0.07), 0.10, S.ridge, sides=L(8, 4, 3), cap=False))
            if trim: out.append(box((2 * reach, 0.07, 0.26), (0, s * (half - 0.02), low - thick - 0.10), trim))
    return out


def gables(w, d, eave, rise, material):
    """The walls under a roof along x"""
    return [face([(s * w / 2, -s * d / 2, eave - 0.02), (s * w / 2, s * d / 2, eave - 0.02), (s * w / 2, 0, eave + rise * 0.97)], material) for s in (1, -1)]


def stones(a, b, z0, z1, rows, size, material, seed=1, batter=0.05, gap=0.035, out=0.10, skew=0.1, corner=False):
    """Face of dressed or rough blocks from a to b, outside on the right hand going there: each block its own, with worn edges"""
    (x0, y0), (x1, y1) = a, b
    long = math.hypot(x1 - x0, y1 - y0)
    ax, ay = (x1 - x0) / long, (y1 - y0) / long
    nx, ny = ay, -ax
    h = z1 - z0
    back = lambda s, z, o: Vector((x0 + ax * s + nx * (batter * (z1 - z) + o), y0 + ay * s + ny * (batter * (z1 - z) + o), z))
    e = batter * h if corner else 0
    low = GROUND if z0 <= 0 else z0
    sheet = grid([[back(-e, z0, 0) + Vector((0, 0, low - z0)), back(long + e, z0, 0) + Vector((0, 0, low - z0))], [back(0, z1, 0), back(long, z1, 0)]], material, "joints", smooth=False)
    if not L.fine: return [sheet]
    paint(sheet, lambda p, n: 0.40)
    rnd = random.Random(seed)
    m = bmesh.new()
    tones = m.verts.layers.float_color.new("paint")
    levels = [0.0] + [(i + rnd.uniform(-0.18, 0.18)) / rows for i in range(1, rows)] + [1.0]
    for r in range(rows):
        za, zb = z0 + h * levels[r], z0 + h * levels[r + 1]
        grow = batter * (z1 - (za + zb) / 2) if corner else 0
        cuts, s = [-grow], -grow
        while s < long + grow - size * 0.6:
            s += size * rnd.uniform(0.65, 1.45)
            cuts.append(min(s, long + grow))
        if cuts[-1] < long + grow: cuts[-1] = long + grow
        for sa, sb in zip(cuts, cuts[1:]):
            if sb - sa < 0.08: continue
            tone = rnd.uniform(0.80, 1.14)
            lean = lambda: rnd.uniform(-skew, skew) * size * 0.3
            g, c = gap / 2, min(0.07, (zb - za) * 0.16)
            q = [(sa + g + lean() * (sa > 0), za + g), (sb - g + lean() * (sb < long), za + g), (sb - g + lean() * (sb < long), zb - g), (sa + g + lean() * (sa > 0), zb - g)]
            mid = (sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4)
            outer = [m.verts.new(back(s_, z_, 0.01)) for s_, z_ in q]
            inner = [m.verts.new(back(s_ + (c if s_ < mid[0] else -c), z_ + (c if z_ < mid[1] else -c), out * rnd.uniform(0.75, 1.2))) for s_, z_ in q]
            for v in outer: v[tones] = (tone * 0.62,) * 3 + (1,)
            for v in inner: v[tones] = (tone,) * 3 + (1,)
            m.faces.new(inner)
            for k in range(4): m.faces.new((outer[k], outer[(k + 1) % 4], inner[(k + 1) % 4], inner[k]))
    blocks = from_bmesh(m, "blocks", material)
    if L.high: modify(blocks, "SUBSURF", levels=2, render_levels=2, subdivision_type='SIMPLE'); settle(blocks); lumps(blocks, 0.04, 0.25, seed)
    return [sheet, blocks]


def block_tower(w, h, rows, size, material, seed=1, batter=0.05, top=None, skew=0.1):
    q = w / 2
    c = [(-q, -q), (q, -q), (q, q), (-q, q)]
    out = []
    for i in range(4): out += stones(c[i], c[(i + 1) % 4], 0, h, rows, size, material, seed + i, batter, skew=skew, corner=True)
    return out + [box((w * 1.0, w * 1.0, 0.06), (0, 0, h - 0.06), top or material)]


def battlements(w, z, material, count, size=(0.55, 0.36, 0.62), y=0.0, x=0.0, turn=0.0):
    if not L.fine: return [move(box((w, size[1], size[2] * 0.55), (0, y, z), material), (x, 0, 0), turn)]
    return [move(box(size, (((i + 0.5) / count - 0.5) * w, y, z), material, 0.05), (x, 0, 0), turn) for i in range(count)]


def crown(w, z, material, count, size=(0.85, 0.45, 0.80)):
    """Battlements on all four sides of a tower, the corners only once"""
    out, d = [], w / 2 - size[1] / 2
    for t in range(4):
        side = t % 2
        if not L.fine: part = [box((w - 2 * size[1] * side, size[1], size[2] * 0.55), (0, -d, z), material)]
        else: part = [box(size if 0 < i < count - 1 else (size[0], size[1], size[2]), (((i / (count - 1)) - 0.5) * (w - size[0]), -d, z), material, 0.05) for i in range(count) if not (side and i in (0, count - 1))]
        out += place(part, (0, 0, 0), 90 * t)
    return out


def column(x, y, z, h, r, material, style="plain", band=None):
    """plain: a post with a cushion; lotus: a bundle that swells under its top, painted; fluted"""
    if not L.fine: return [pole((x, y, z), (x, y, z + h), r, material, sides=4, cap=False)]
    shape = {"plain": [(r * 1.5, 0), (r * 1.5, h * 0.03), (r, h * 0.05), (r * 0.90, h * 0.90), (r * 1.35, h * 0.95), (r * 1.35, h)],
             "lotus": [(r * 1.5, 0), (r * 1.45, h * 0.04), (r * 0.92, h * 0.06), (r * 1.08, h * 0.22), (r * 0.90, h * 0.74), (r * 1.42, h * 0.86), (r * 0.95, h * 0.97), (r * 0.95, h)],
             "fluted": [(r * 1.35, 0), (r * 1.35, h * 0.04), (r, h * 0.06), (r * 0.84, h * 0.90), (r * 1.3, h * 0.95), (r * 1.45, h)]}[style]
    c = [lathe([(a, b + z) for a, b in shape], material, L(32, 9, 4), "column", (x, y, 0))]
    c[0].data.set_sharp_from_angle(angle=math.radians(40))
    if band: c.append(lathe([(r * 1.06, z + h * 0.66), (r * 1.06, z + h * 0.74)], band, L(32, 9, 4), "band", (x, y, 0)))
    return c


def small_tree(x, y, h=2.4, z=0.0, seed=1, material=None):
    """Crown of several clumps of leaves on a forked trunk: one ball would show its corners"""
    material, rnd = material or S.leaf, random.Random(seed * 13 + 5)
    r = h * 0.25
    clumps = [(0.0, 0.0, h * 0.74, r * 1.08)] + [(math.cos(a) * r * 0.92, math.sin(a) * r * 0.92, h * rnd.uniform(0.54, 0.68), r * rnd.uniform(0.66, 0.90)) for a in [2 * math.pi * (k + rnd.uniform(-0.2, 0.2)) / L(6, 3 if timber.PLAINER.on else 4, 2) + seed for k in range(L(6, 3 if timber.PLAINER.on else 4, 2))]]
    out = []
    for i, (cx, cy, cz, cr) in enumerate(clumps):
        b = bmesh.new()
        bmesh.ops.create_icosphere(b, subdivisions=L(4, 2, 1), radius=cr)
        for v in b.verts: v.co = Vector((v.co.x + cx, v.co.y + cy, v.co.z * 0.86 + cz))
        crown = from_bmesh(b, "crown", material, True); crown["unwrap"] = "round"          # leaves that go on over the edges of faces, or each of them shows
        lumps(crown, cr * L(0.30, 0.22, 0.1), cr * 0.75, seed + i * 3)
        # Light from above, dark between the clumps and under them
        tone = rnd.uniform(0.90, 1.10)
        out.append(paint(crown, lambda p, n, cz=cz, cr=cr, tone=tone: tone * (0.58 + 0.30 * max(0, min(1, (p.z - cz + cr) / (2 * cr))) + 0.22 * max(0, n.z) + 0.26 * speckle(p, cr * 0.5, seed))))
    for t in out: move(t, (x, y, z))
    trunk = [pole((x, y, z - 0.3), (x + 0.03 * h, y, z + h * 0.56), h * 0.030, M.bark, h * 0.022, sides=L(10, 5, 3), bend=0.06 if L.high else 0, cap=False)]
    if L.fine and not timber.PLAINER.on: trunk += [pole((x + 0.02 * h, y, z + h * 0.34), (x + clumps[k][0] * 0.8, y + clumps[k][1] * 0.8, z + clumps[k][2]), h * 0.018, M.bark, h * 0.010, sides=L(8, 4, 3), cap=False) for k in (1, 2)]
    return out + trunk

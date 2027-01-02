"""Houses of more than one floor and what goes with them: walls with windows set back into them, slopes of tiles that meet in hips and valleys, arcades, galleries, balconies, shops. Metres, fronts along -y."""
import math
import random
import bpy
import bmesh
from mathutils import Vector, noise
from craft import L, box, carve, face, from_bmesh, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle
from slots import PLAIN, WALL, slot
from timber import GROUND, M, dirty, jar, basket, banner, person
import masonry
from masonry import S

masonry.EXTRA.update({
    "travertine": ("ashlar", (1.08, 1.00, 0.88), PLAIN), "marble": ("marble", (1.04, 1.01, 0.95), PLAIN), "shaft": ("flutes", (1.05, 1.02, 0.96), PLAIN), "pompeii": ("plaster", (0.66, 0.20, 0.14), PLAIN), "stucco": ("plaster", (1.02, 0.95, 0.82), PLAIN),
    "rose": ("plaster", (1.00, 0.70, 0.52), PLAIN), "stubble": ("garden", (0.90, 0.92, 0.50), PLAIN), "hedge": ("foliage", (0.42, 0.62, 0.30), PLAIN), "cypress": ("foliage", (0.34, 0.50, 0.26), PLAIN), "lead": ("sheet", (0.62, 0.64, 0.66), PLAIN), "rubble": ("rubble", (0.96, 0.88, 0.76), PLAIN),
})


def hole(x, z, w=0.55, h=0.75, kind="window"): return (x, z, w, h, kind)


def windows(w, bays, z, size=(0.50, 0.72), skip=()): return [hole(((i + 0.5) / bays - 0.5) * w, z, *size) for i in range(bays) if i not in skip]


def shell(w, d, h, wall, front=(), back=(), left=(), right=(), deep=0.16, band=None, trim=None, z=0.0, seed=1, foot=True, batter=0.0, top=True, shutters=None):
    """
    Four walls in one piece. Each is cut into loops along the edges of its openings, and these are pushed in, as one would inset and extrude them: real reveals with the dark at their back.
    [band]: (height, material) of paint along the foot. [trim]: for lintels and sills. Openings are (x along the wall as one looks at it, height of the sill, width, height, kind)
    """
    sides = [(front, w, d, 0), (right, d, w, 90), (back, w, d, 180), (left, d, w, 270)]
    out, b = [], bmesh.new()
    mats = [wall, M.dark, band[1] if band else wall]
    low = GROUND if foot else 0.0
    for holes, long, across, turn in sides:
        a = math.radians(turn)
        c, s = math.cos(a), math.sin(a)
        def at(x, zz, inward=0.0):
            lean = batter * zz if zz > 0 else 0
            px, py = x * (1 - 2 * lean / long), -across / 2 + lean + inward
            return (px * c - py * s, px * s + py * c, zz + z)
        holes = [q for q in holes] if L.fine else []
        xs = sorted({round(v, 4) for x, _, ww, _, _ in holes for v in (x - ww / 2, x + ww / 2)} | {-long / 2, long / 2})
        zs = sorted({round(v, 4) for _, zz, _, hh, _ in holes for v in (zz, zz + hh)} | {low, h} | ({0.0} if foot and L.fine else set()) | ({band[0]} if band else set()))
        if L.fine and not holes and long > 5: xs = sorted(set(xs) | {0.0})
        ids = {}
        def vert(x, zz, inward=0.0):
            key = (round(x, 4), round(zz, 4), inward)
            if key not in ids: ids[key] = b.verts.new(at(x, zz, inward))
            return ids[key]
        for x0, x1 in zip(xs, xs[1:]):
            for z0, z1 in zip(zs, zs[1:]):
                mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
                q = next((o for o in holes if abs(mx - o[0]) < o[2] / 2 and o[1] < mz < o[1] + o[3]), None)
                painted = 2 if band and mz < band[0] else 0
                if not q: b.faces.new((vert(x0, z0), vert(x1, z0), vert(x1, z1), vert(x0, z1))).material_index = painted; continue
                inner = (vert(x0, z0, deep), vert(x1, z0, deep), vert(x1, z1, deep), vert(x0, z1, deep))
                b.faces.new(inner).material_index = 1
                edge = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
                for k in range(4):
                    p, r = edge[k], edge[(k + 1) % 4]
                    # Only where the wall goes on, not between two loops of one opening
                    nx, nz = (p[0] + r[0]) / 2 + (-1e-3 if k == 3 else 1e-3 if k == 1 else 0), (p[1] + r[1]) / 2 + (-1e-3 if k == 0 else 1e-3 if k == 2 else 0)
                    if abs(nx - q[0]) < q[2] / 2 and q[1] < nz < q[1] + q[3]: continue
                    b.faces.new((vert(*p), vert(*r), vert(*r, deep), vert(*p, deep)))
    if top: b.faces.new([b.verts.new((x, y, h + z)) for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))])
    body = from_bmesh(b, "shell", mats[0])
    for m in mats[1:]: body.data.materials.append(m)
    out.append(paint(body, dirty(h, seed, 0.6, 0.24) if foot else (lambda p, n: 1 + 0.10 * speckle(p, 1.1, seed))))
    for holes, long, across, turn in sides:
        extra = []
        for i, (x, zz, ww, hh, kind) in enumerate(holes):
            if not L.fine: extra.append(face([(x - ww / 2, -across / 2 - 0.03, zz + z), (x + ww / 2, -across / 2 - 0.03, zz + z), (x + ww / 2, -across / 2 - 0.03, zz + hh + z), (x - ww / 2, -across / 2 - 0.03, zz + hh + z)], M.dark)) if turn == 0 or kind != "window" else None; continue
            y = -across / 2 + batter * zz
            if trim and (turn == 0 or kind != "window"):
                extra.append(box((ww + 0.26, 0.14, 0.13), (x, y - 0.03, zz + hh + z), trim))
                if kind == "window": extra.append(box((ww + 0.18, 0.16, 0.08), (x, y - 0.04, zz - 0.08 + z), trim))
                elif kind == "door":
                    for s in (1, -1): extra.append(box((0.13, 0.13, hh), (x + s * (ww / 2 + 0.06), y - 0.03, zz + z), trim))
            if shutters and kind == "window" and turn == 0 and (i * 5 + seed) % 3:
                for s in (1, -1): extra.append(box((ww * 0.50, 0.05, hh), (x + s * (ww * 0.78), y - 0.03, zz + z), shutters))
            if kind == "door": extra.append(box((ww * 0.50, 0.06, hh * 0.96), (x - ww * 0.36, y - 0.16, zz + 0.02 + z), M.oak, turn=-66))
        out += slight(place(extra, (0, 0, 0), turn))
    return out


def slope(a, b, c, d, material=None, seed=1, thick=0.15, step=0.34, lower=0.03, sheet=None):
    """Side of a roof: [a] to [b] along the eaves from left to right as it is seen from outside, [c] above b, [d] above a. On the high-poly each row of cover tiles lies on it"""
    material = material or S.tile
    a, b, c, d = (Vector(p) for p in (a, b, c, d))
    normal = (b - a).cross(d - a) if (d - a).length > 1e-3 else (b - a).cross(c - a)
    normal.normalize()
    n = L(6, 2, 1)
    pointed = (c - d).length < 1e-3
    rows = [[(a + (b - a) * k / n) * (1 - t) + (d + (c - d) * k / n) * t - normal * (0.05 * math.sin(math.pi * t) if L.fine else 0) for k in range(n + 1)] for t in ((0, 0.5, 1) if L.fine else (0, 1))]
    bm = bmesh.new()
    ids = [[bm.verts.new(p) for p in row] for row in rows]
    for p, q in zip(ids, ids[1:]):
        for k in range(n):
            if pointed and q is ids[-1]: bm.faces.new((p[k], p[k + 1], q[0]))
            else: bm.faces.new((p[k], p[k + 1], q[k + 1], q[k]))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    slab = from_bmesh(bm, "slope", material, True)
    if L.fine: modify(slab, "SOLIDIFY", thickness=thick, offset=-1, use_rim=True, use_rim_only=True); settle(slab); slab.data.set_sharp_from_angle(angle=math.radians(35))
    low, high = min(a.z, b.z), max(c.z, d.z)
    tone = 1 + 0.04 * ((seed * 7) % 3 - 1)
    paint(slab, lambda p, q: tone * (1 + 0.16 * speckle(p, 1.3, seed)) * (0.90 + 0.12 * (p.z - low) / max(0.1, high - low)))
    out = [slab]
    if L.high and step:
        # Rows run straight up the slope, and end where a hip or valley cuts them
        along = (b - a).normalized(); up = normal.cross(along).normalized()
        flat = [((p - a).dot(along), (p - a).dot(up)) for p in (a, b, c, d)]
        count = int((max(p[0] for p in flat) - min(p[0] for p in flat)) / step)
        start = min(p[0] for p in flat)
        for i in range(count):
            x = start + (i + 0.5) * step
            cuts = []
            for (x0, y0), (x1, y1) in zip(flat, flat[1:] + flat[:1]):
                if (x0 - x) * (x1 - x) < 0: cuts.append(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
            if len(cuts) >= 2 and max(cuts) - min(cuts) > 0.15: out.append(pole(a + along * x + up * min(cuts) + normal * 0.04, a + along * x + up * max(cuts) + normal * 0.04, step * 0.25, material, sides=8))
    return out


def ridge(points, r=0.15, material=None):
    return [pole(p, q, r, material or S.ridge, sides=L(12, 5, 3), cap=False) for p, q in zip(points, points[1:])] if L.fine else []


def hipped(w, d, eave, rise, over=0.45, material=None, seed=1, thick=0.15, ridges=None, board=None, step=0.34):
    """Four slopes; the longer side has the ridge"""
    if d > w: return place(hipped(d, w, eave, rise, over, material, seed, thick, ridges, board, step), (0, 0, 0), 90)
    slant = rise / (d / 2)
    x, y, low, top, run = w / 2 + over, d / 2 + over, eave + 0.08 - over * slant, eave + 0.08 + rise, (w - d) / 2
    a, b, c, e = (-x, -y, low), (x, -y, low), (x, y, low), (-x, y, low)
    p, q = (-run, 0, top), (run, 0, top)
    out = slope(a, b, q, p, material, seed, thick, step) + slope(c, e, p, q, material, seed + 1, thick, step) + slope(b, c, q, q, material, seed + 2, thick, step) + slope(e, a, p, p, material, seed + 3, thick, step)
    out += ridge([p, q], 0.16, ridges) if run > 0.05 else []
    for u, v in ((a, p), (e, p), (b, q), (c, q)): out += ridge([Vector(u) + Vector((0, 0, 0.05)), Vector(v) + Vector((0, 0, 0.05))], 0.10, ridges)
    if board and L.fine: out += [box((2 * x - 0.05, 0.06, 0.22), (0, s * (y - 0.02), low - thick - 0.08), board) for s in (1, -1)] + [box((0.06, 2 * y - 0.05, 0.22), (s * (x - 0.02), 0, low - thick - 0.08), board) for s in (1, -1)]
    return out


def gabled(w, d, eave, rise, wall, over=0.42, ends=0.34, material=None, trim=None, seed=1, thick=0.15, ridges=None, step=0.34):
    """Two slopes with the ridge along x, and the walls under its ends"""
    slant = rise / (d / 2)
    x, y, low, top = w / 2 + ends, d / 2 + over, eave + 0.08 - over * slant, eave + 0.08 + rise
    out = masonry.gables(w, d, eave, rise, wall) + slope((-x, -y, low), (x, -y, low), (x, 0, top), (-x, 0, top), material, seed, thick, step) + slope((x, y, low), (-x, y, low), (-x, 0, top), (x, 0, top), material, seed + 1, thick, step)
    out += ridge([(-x - 0.04, 0, top + 0.03), (x + 0.04, 0, top + 0.03)], 0.16, ridges)
    if L.fine:
        for s in (1, -1):
            for q in (1, -1): out.append(pole((q * (x - 0.02), s * y, low + 0.05), (q * (x - 0.02), 0, top + 0.05), 0.09, ridges or S.ridge, sides=L(8, 4, 3), cap=False))
            if trim: out.append(box((2 * x, 0.06, 0.22), (0, s * (y - 0.02), low - thick - 0.08), trim))
    return out


def lean_to(w, y0, y1, z0, z1, material=None, seed=1, step=0.34, thick=0.13):
    """One slope against a wall at [y1], its eaves at [y0] in front"""
    return slope((-w / 2, y0, z0), (w / 2, y0, z0), (w / 2, y1, z1), (-w / 2, y1, z1), material, seed, thick, step)


def inward(w, d, iw, id_, outer, inner, material=None, seed=1):
    """Roofs around an opening that slope down to it: an atrium, a garden in a colonnade"""
    o, i = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], [(-iw / 2, -id_ / 2), (iw / 2, -id_ / 2), (iw / 2, id_ / 2), (-iw / 2, id_ / 2)]
    out = []
    for k in range(4):
        p, q = k, (k + 1) % 4
        out += slope((*i[q], inner), (*i[p], inner), (*o[p], outer), (*o[q], outer), material, seed + k, 0.13)
        out += ridge([(*i[p], inner + 0.02), (*o[p], outer + 0.02)], 0.08)
    return out


def posts(points, h, r, material, z=0.0, style=None, sides=None):
    out = []
    for x, y in points:
        if style and L.fine:
            shape = {"doric": [(r, 0), (r * 0.84, h * 0.90), (r * 1.25, h * 0.94), (r * 1.5, h * 0.955), (r * 1.5, h)], "corinthian": [(r * 1.4, 0), (r * 1.3, h * 0.03), (r, h * 0.05), (r * 0.86, h * 0.84), (r * 0.95, h * 0.86), (r * 1.15, h * 0.93), (r * 1.6, h * 0.985), (r * 1.6, h)]}[style]
            c = lathe([(a, b + z) for a, b in shape], material, sides or L(32, 9, 4), "column", (x, y, 0)); c.data.set_sharp_from_angle(angle=math.radians(40)); out.append(c)
        else: out.append(pole((x, y, z), (x, y, z + h), r, material, sides=L(12, 6, 4) if sides is None else sides, cap=False))
    return out


def line(a, b, count): return [(a[0] + (b[0] - a[0]) * i / (count - 1), a[1] + (b[1] - a[1]) * i / (count - 1)) for i in range(count)]


def porch(w, y, out, h, count, material, roof=None, beam=None, r=0.13, z=0.0, style=None, seed=1, step=0.34, rise=0.55):
    """Colonnade before a wall at [y], under a slope of its own"""
    made = posts(line((-w / 2 + 0.2, y - out), (w / 2 - 0.2, y - out), L(count, count, max(2, count // 2))), h, r, material, z, style)
    made.append(box((w, 0.24, 0.24), (0, y - out, z + h), beam or material, 0.02))
    return made + place(lean_to(w + 0.3, y - out - 0.32, y, h + 0.20, h + 0.24 + rise, roof, seed, step), (0, 0, z))


def balcony(x, y, z, w, out=0.95, material=None, rail=0.85, cloth=None):
    """Floor on beams, a railing, perhaps a cloth over it"""
    material = material or M.oak
    made = [box((w, out, 0.12), (x, y - out / 2, z), material)]
    if not L.fine: return made + [box((w, 0.06, rail * 0.7), (x, y - out + 0.03, z + 0.1), material)]
    n = L(11, 6, 2)
    made += [pole((x - w / 2 + 0.05 + (w - 0.1) * i / (n - 1), y - out + 0.06, z + 0.1), (x - w / 2 + 0.05 + (w - 0.1) * i / (n - 1), y - out + 0.06, z + rail), 0.035, material, sides=L(8, 3, 3), cap=False) for i in range(n)]
    made += [pole((x - w / 2, y - out + 0.06, z + rail), (x + w / 2, y - out + 0.06, z + rail), 0.05, material, sides=4)] + [pole((x + s * (w / 2 - 0.03), y - out + 0.06, z + rail), (x + s * (w / 2 - 0.03), y, z + rail), 0.045, material, sides=3) for s in (1, -1)]
    made += [box((0.14, 0.5, 0.16), (x + s * w * 0.34, y - 0.24, z - 0.16), material) for s in (1, -1)]
    if cloth: made += banner(x + w * 0.16, y - out + 0.01, z + rail - 0.02, w * 0.30, 0.8, cloth)
    return slight(made)


def shops(w, y, n, h=2.1, skip=(), cloths=None, trim=None):
    """What stands before wide openings on the street: counters with jars let into them, awnings, goods. The openings are [shop_holes]"""
    out = []
    cloths = cloths or (M.cloth, M.linen, M.cloth2, S.red)
    for i in range(n):
        if i in skip: continue
        x, b = ((i + 0.5) / n - 0.5) * w, w / n * 0.66
        sheet = grid([[Vector((x + (k / 2 - 0.5) * (b + 0.3), y - out_, zz - 0.06 * (k == 1))) for k in range(3)] for out_, zz in ((1.15, h - 0.30), (0.55, h - 0.02), (0.0, h + 0.16))], cloths[i % len(cloths)], "awning")
        if L.fine: modify(sheet, "SOLIDIFY", thickness=0.04, offset=0); settle(sheet)
        out.append(sheet)
        if L.fine:
            out += [pole((x + s * (b / 2 + 0.1), y - 1.12, 0), (x + s * (b / 2 + 0.1), y - 1.12, h - 0.32), 0.045, M.oak, sides=L(8, 3, 3), cap=False) for s in (1, -1)]
            out.append(box((b * 0.60, 0.42, 0.85), (x - b * 0.16, y - 0.28, 0), (S.travertine, M.oak)[i % 2], 0.03))
            out += basket(x + b * 0.30, y - 0.62, 0.26, 0, (M.grain, S.red, S.green)[i % 3]) + ([jar(x - b * 0.1, y - 0.30, 0.34, 0.85)[0]] if i % 2 else [])
    return out


def shop_holes(w, n, h=2.0, skip=()): return [hole(((i + 0.5) / n - 0.5) * w, 0.02, w / n * 0.66, h, "shop") for i in range(n) if i not in skip]


def cypress(x, y, h=4.2, seed=1, z=0.0):
    t = lathe([(h * 0.05, h * 0.05), (h * 0.115, h * 0.20), (h * 0.12, h * 0.42), (h * 0.085, h * 0.72), (h * 0.03, h * 0.95), (0, h)], S.cypress, L(28, 8, 5), "cypress", (x, y, z))
    lumps(t, h * 0.03, h * 0.07, seed)
    paint(t, lambda p, n: (0.66 + 0.34 * max(0, n.z + 0.35) + 0.22 * speckle(p, 0.4, seed)) * (0.75 + 0.35 * min(1, (p.z - z) / h)))
    return [t, pole((x, y, z - 0.2), (x, y, z + h * 0.1), h * 0.03, M.bark, sides=L(8, 4, 3), cap=False)]


def statue(x, y, z=0.0, h=1.7, material=None, base=0.9, stone=None, turn=0.0):
    """Figure on its base, an arm raised"""
    material = material or M.bronze
    out = [box((0.62, 0.62, base), (0, 0, 0), stone or S.marble, 0.05)]
    body = lathe([(h * 0.13, 0), (h * 0.12, h * 0.22), (h * 0.10, h * 0.48), (h * 0.135, h * 0.72), (h * 0.05, h * 0.83), (h * 0.072, h * 0.90), (h * 0.065, h * 0.97), (0, h)], material, L(20, 7, 4), "figure", (0, 0, base), oval=0.75)
    out.append(body)
    if L.fine: out += [pole((h * 0.11, 0, base + h * 0.70), (h * 0.22, -h * 0.10, base + h * 0.98), h * 0.035, material, sides=L(8, 4, 3)), pole((-h * 0.11, 0, base + h * 0.70), (-h * 0.14, -h * 0.06, base + h * 0.40), h * 0.035, material, sides=L(8, 4, 3))]
    return place(out, (x, y, z), turn)


def hedge(x, y, w, d, h=0.5, seed=1, z=0.0):
    b = box((w, d, h), (x, y, z), S.hedge, 0.10)
    return [paint(b, lambda p, n: 0.80 + 0.30 * max(0, n.z) + 0.2 * speckle(p, 0.4, seed))]


def pool(x, y, w, d, z=0.0, rim=None, lip=0.22):
    return [box((w + 0.5, d + 0.5, lip), (x, y, z), rim or S.marble, 0.05), box((w, d, 0.04), (x, y, z + lip - 0.01), S.water)]


def arcade(w, h, d, count, material, pier=0.55, z=0.0, spring=None, trim=None, seed=1, back=True):
    """Wall with round arches cut through it, or only into it with the dark behind"""
    body = box((w, d, h), (0, 0, z), material)
    each = (w - pier) / count
    open_ = each - pier
    spring = spring or h * 0.52
    if L.fine:
        for i in range(count):
            x = (i - (count - 1) / 2) * each
            deep = d * 3
            cut = box((open_, deep, spring + 0.1), (x, 0, z - 0.1), M.dark if back else material)
            bow = move(lathe([(0, -deep / 2), (open_ / 2, -deep / 2), (open_ / 2, deep / 2), (0, deep / 2)], M.dark if back else material, L(28, 10, 6), "bow"), (x, 0, z + spring), tilt=(90, 0))
            carve(body, cut, bow)
        paint(body, lambda p, n: 1 + 0.10 * speckle(p, 1.0, seed))
        out = [body]
        if trim:
            for i in range(count):
                x = (i - (count - 1) / 2) * each
                out += [box((0.26, d + 0.12, 0.34), (x, 0, z + spring + open_ / 2 - 0.05), trim, 0.03)] + [box((pier + 0.10, d + 0.10, 0.14), (x + s * each / 2, 0, z + spring - 0.14), trim) for s in ((-1, 1) if i == count - 1 else (-1,))]
        return out
    out = [body]
    for i in range(count):
        x = (i - (count - 1) / 2) * each
        out.append(face([(x - open_ / 2, -d / 2 - 0.03, z), (x + open_ / 2, -d / 2 - 0.03, z), (x + open_ / 2, -d / 2 - 0.03, z + spring + open_ * 0.25), (x, -d / 2 - 0.03, z + spring + open_ * 0.5), (x - open_ / 2, -d / 2 - 0.03, z + spring + open_ * 0.25)], M.dark))
    return out


def pediment(w, y, z, rise, field, rake, deep=0.16, seed=1):
    """Triangle over a front, set back behind its frame"""
    out = [face([(-w / 2, y, z), (w / 2, y, z), (0, y, z + rise)], field), box((w + 0.3, 0.34, 0.18), (0, y - 0.05, z - 0.16), rake, 0.03)]
    if L.fine: out += [pole((s * (w / 2 + 0.22), y - 0.14, z + 0.02), (0, y - 0.14, z + rise + 0.16), 0.13, rake, sides=L(8, 4, 3)) for s in (1, -1)]
    return out


def figure(x, y, z, h, material): return [lathe([(h * 0.17, 0), (h * 0.24, h * 0.3), (h * 0.12, h * 0.62), (h * 0.16, h * 0.78), (0, h)], material, L(16, 6, 4), "figure", (x, y, z))]


def paved(w, d, z=0.0, h=0.12, material=None, seed=1, foot=True):
    b = box((w, d, h + (1.0 if foot else 0)), (0, 0, z - (1.0 if foot else 0)), material or S.slab)
    return [paint(b, lambda p, n: 1 + 0.12 * speckle(p, 1.7, seed))]

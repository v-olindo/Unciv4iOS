"""India of the Mauryas and Satavahanas as the reliefs of Sanchi and Bharhut show it: barrel roofs ending in horseshoe gables, galleries behind railings of wood, walls with stepped battlements, eight-sided bastions, the stupa. Sources: docs/ios-port/Buildings.md. Run as celtic.py."""
import random
from craft import L, box, carve, face, from_bmesh, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle, within
from timber import *
from timber import bands, fringe, thatching
from masonry import *
from storeys import *
from slots import PIXELS
import bmesh
import masonry
import yards

MODELS = {}
masonry.EXTRA.update({"teak": ("planks", (0.62, 0.34, 0.22), PLAIN), "redbrick": ("brick", (1.02, 0.62, 0.46), PLAIN), "indiawall": ("plaster", (1.06, 0.92, 0.74), WALL), "whitelime": ("plaster", (1.12, 1.07, 0.98), PLAIN), "indiatile": ("tiles", (0.86, 0.50, 0.36), PLAIN), "polished": ("marble", (1.06, 0.92, 0.76), PLAIN), "gablered": ("plaster", (0.74, 0.34, 0.24), PLAIN), "domewhite": ("cloth", (1.18, 1.13, 1.04), PLAIN), "vedika": ("planks", (1.00, 0.62, 0.40), PLAIN)})


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = out_on_the_land(name, make)
        return make
    return register


# --- what the reliefs have ---

CURVE = ((1.0, 0.0), (1.05, 0.20), (1.00, 0.46), (0.80, 0.72), (0.46, 0.89), (0.16, 0.955), (0.0, 1.0))      # half a horseshoe: out over its foot, drawn up to a point


def curve(n):
    """That many points along it, evenly"""
    import numpy as np
    p = np.array(CURVE); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    fine = np.linspace(0, s[-1], 60)
    x, y = (np.interp(fine, s, p[:, k]) for k in (0, 1))
    for _ in range(3): x[1:-1], y[1:-1] = (x[:-2] + 2 * x[1:-1] + x[2:]) / 4, (y[:-2] + 2 * y[1:-1] + y[2:]) / 4
    pick = np.round(np.linspace(0, 59, n + 1)).astype(int)
    return [(float(x[i]), float(y[i])) for i in pick]


def vault(w, d, eave, rise, over=0.30, ends=0.40, material=None, trim=None, field=None, seed=1, thick=0.20, window=True, finials=True, straw=False):
    """Barrel roof along x. Its ends are horseshoes: a wooden rib, behind it a wall with a window under an arch of its own"""
    material, trim, field = material or (M.thatch if straw else S.indiatile), trim or S.teak, field or S.gablered
    half, reach = d / 2 + over, w / 2 + ends
    n = L(14, 5 if Plain.on else 6, 3)
    c = curve(n)
    line_ = [(-y * half, eave + z * rise) for y, z in c] + [(y * half, eave + z * rise) for y, z in c[::-1][1:]]
    long = [0.0]
    for p, q in zip(line_, line_[1:]): long.append(long[-1] + math.dist(p, q))
    side = long[n]
    along = L(14, max(1, round(w / 2.6)), 1)
    xs = [-reach + 2 * reach * k / along for k in range(along + 1)]
    wob = (lambda x, y, k: 0.07 * noise.noise((x * 0.8 + seed, k * 0.7, seed))) if straw and L.fine else lambda x, y, k: 0.0
    rows = [[Vector((x, y, z + wob(x, y, k))) for x in xs] for k, (y, z) in enumerate(line_)]
    if straw: laid = [bands([(0 if min(a, b) < side * 0.5 else 1, False, *(lambda s0, s1: (s0 % 0.5 * 2 if s0 < 0.999 else 1, 1 if abs(s1 % 0.5) < 1e-3 or s1 > 0.999 else s1 % 0.5 * 2))(min(a, b) / side, max(a, b) / side))])[0] for a, b in zip([min(s, 2 * side - s) for s in long], [min(s, 2 * side - s) for s in long][1:])]
    else:
        fit = max(1.0, side * PIXELS / 48 / 0.94)
        laid = [tuple(0.03 + min(s, 2 * side - s) * PIXELS / 48 / fit for s in pair) for pair in zip(long, long[1:])]
    if straw: laid = [(q[1], q[0], *q[2:]) if k >= n else q for k, q in enumerate(laid)]
    roof = grid(rows, material, "vault", bands=laid, across=[x + reach for x in xs])
    b = bmesh.new(); b.from_mesh(roof.data); b.normal_update()
    if sum(f.normal.z * f.calc_area() for f in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
    b.to_mesh(roof.data); b.free()
    if L.fine: modify(roof, "SOLIDIFY", thickness=thick, offset=-1, use_rim=True, use_rim_only=True); settle(roof); roof.data.set_sharp_from_angle(angle=math.radians(46))
    if straw: shade = thatching(eave, eave + rise, seed, 0.3, False); paint(roof, lambda p, m: shade(Vector(p), m))
    else: paint(roof, lambda p, m: (1 + 0.14 * speckle(p, 1.2, seed)) * (0.88 + 0.14 * (p.z - eave) / rise))
    out = [roof]
    if straw and L.fine:
        for s in (-1, 1): out += fringe([(Vector((x, s * half, eave - 0.05)), Vector((0, 0, -1)), Vector((0, s, 0.2))) for x in xs], seed + s, 0.30, material=material)
    for s in (1, -1):
        x = s * (reach - 0.24)
        ring = [(y * 0.94, eave + (z - eave) * 0.95) for y, z in line_]
        wall = face([(x, y, z) for y, z in ring], field)
        out.append(wall)
        if not L.fine: out.append(face([(x + s * 0.03, y * d, eave + z * rise) for y, z in ((-0.18, 0.06), (0.18, 0.06), (0.18, 0.46), (0, 0.66), (-0.18, 0.46))], M.dark)) if window else None; continue
        m = L(1, 1, 1)
        rib = line_[:: m]
        out += [pole((s * reach, *p), (s * reach, *q), 0.11 if d > 2 else 0.08, trim, sides=L(8, 4, 3), cap=False) for p, q in zip(rib, rib[1:])]
        if window:
            a = [(y * 0.50, eave + (z - eave) * 0.66 + 0.05) for y, z in line_]
            out.append(face([(x + s * 0.03, y, z) for y, z in a], M.dark))
            if not Plain.on:
                inner = a[:: L(1, 2, 2)]
                out += slight([pole((x + s * 0.07, *p), (x + s * 0.07, *q), 0.055, trim, sides=L(8, 3, 3), cap=False) for p, q in zip(inner, inner[1:])])
                out += slight([pole((x + s * 0.05, yy, eave + 0.05), (x + s * 0.05, yy * 0.55, eave + rise * zz), 0.035, trim, sides=L(8, 3, 3), cap=False) for yy, zz in ((-d * 0.11, 0.56), (0, 0.66), (d * 0.11, 0.56))])
        if finials: out += slight([move(lathe([(0.0, 0), (0.17, 0.14), (0.15, 0.28), (0.0, 0.62)], trim, L(12, 4, 3), "leaf", oval=0.45), (s * reach, 0, eave + rise - 0.06), 90)])
    if finials and L.fine:
        k = L(5, 3, 0) if w > 3 else L(3, 2, 0)
        out += [lathe([(0.10, 0), (0.05, 0.08), (0.13, 0.20), (0.05, 0.33), (0, 0.52)], S.gold if w > 7 else M.clay, L(14, 5, 3), "pot", (((i + 0.5) / k - 0.5) * w, 0, eave + rise - 0.05)) for i in range(k)]
    return out


def railing(points, z=0.0, h=0.85, material=None, gap=0.62, closed=False):
    """Posts with three rails let into them, as around the stupa and along every gallery of the reliefs"""
    material = material or S.vedika
    points = list(points) + ([points[0]] if closed else [])
    out = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        long, turn, mid = math.hypot(x1 - x0, y1 - y0), math.degrees(math.atan2(y1 - y0, x1 - x0)), ((x0 + x1) / 2, (y0 + y1) / 2, z)
        if not L.fine: out.append(move(box((long, 0.08, h * 0.9), (0, 0, 0), material), mid, turn)); continue
        n = max(1, round(long / (gap * (1.5 if Plain.on else 1.0) if not L.high else gap)))
        part = [box((0.11, 0.11, h), ((i / n - 0.5) * long, 0, 0), material) for i in range(n + 1)] + [box((long + 0.1, 0.14, 0.12), (0, 0, h - 0.06), material, 0.03)]
        part += [box((long, 0.06, h * 0.17), (0, 0, h * q), material, L(0.03, 0, 0)) for q in ((0.14, 0.40, 0.66) if not Plain.on or L.high else (0.22, 0.58))]
        out += slight(place(part, mid, turn))
    return out


def merlons(w, z, material, count, y=0.0, size=(0.95, 0.30, 0.95), turn=0.0, x=0.0):
    """Battlements in steps"""
    if not L.fine: return place([box((w * 0.94, size[1], size[2] * 0.62), (0, y, z), material)], (x, 0, 0), turn)
    a, h = size[0] / 2, size[2]
    shape = [(-a, 0), (a, 0), (a, h * 0.36), (a * 0.62, h * 0.36), (a * 0.62, h * 0.70), (a * 0.26, h * 0.70), (a * 0.26, h), (-a * 0.26, h), (-a * 0.26, h * 0.70), (-a * 0.62, h * 0.70), (-a * 0.62, h * 0.36), (-a, h * 0.36)]
    out = []
    for i in range(count):
        m = ((i + 0.5) / count - 0.5) * w
        b = bmesh.new()
        f = b.faces.new([b.verts.new((m + px, y - size[1] / 2, z + pz)) for px, pz in shape])
        made = bmesh.ops.extrude_face_region(b, geom=[f])["geom"]
        bmesh.ops.translate(b, verts=[v for v in made if isinstance(v, bmesh.types.BMVert)], vec=(0, size[1], 0))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        out.append(from_bmesh(b, "merlon", material))
    return place(out, (x, 0, 0), turn)


def arch_window(x, y, z, w=0.55, h=0.8, trim=None):
    """Window under a horseshoe of wood"""
    if not L.fine: return []
    trim = trim or S.teak
    out = [box((w, 0.05, h * 0.66), (x, y - 0.02, z), M.dark), box((w + 0.30, 0.16, 0.09), (x, y - 0.06, z - 0.09), trim)]
    c = [(-p * (w / 2 + 0.07), q * h * 0.55) for p, q in curve(L(8, 3, 2))]
    c = c + [(-p, q) for p, q in c[::-1][1:]]
    out.append(face([(x + p * 0.86, y - 0.045, z + h * 0.6 + q * 0.9) for p, q in c], M.dark))
    return slight(out + [pole((x + p[0], y - 0.07, z + h * 0.6 + p[1]), (x + q[0], y - 0.07, z + h * 0.6 + q[1]), 0.05, trim, sides=L(8, 3, 3), cap=False) for p, q in zip(c, c[1:])] + [box((0.07, 0.10, h * 0.62), (x + s * (w / 2 + 0.03), y - 0.05, z), trim) for s in (1, -1)])


def gallery(w, d, z, h=1.45, out=0.55, seed=1, bays=4, inner=True, sides=True):
    """Open storey of posts behind a railing, standing out over the walls on beams"""
    ww, dd = w + 2 * out, d + 2 * out
    made = [box((ww, dd, 0.16), (0, 0, z), S.teak)]
    if inner: made += [box((w - 0.5, d - 0.5, h), (0, 0, z + 0.1), M.dark if not L.fine else S.gablered)]
    corner = [(-ww / 2 + 0.1, -dd / 2 + 0.1), (ww / 2 - 0.1, -dd / 2 + 0.1), (ww / 2 - 0.1, dd / 2 - 0.1), (-ww / 2 + 0.1, dd / 2 - 0.1)]
    made += railing(corner, z + 0.16, 0.66, closed=True) if L.fine else [box((ww, dd, 0.55), (0, 0, z + 0.12), S.vedika)]
    spots = line(corner[0], corner[1], bays + 1) + ([corner[2], corner[3]] if not sides else line(corner[1], corner[2], 3)[1:] + [corner[3]] + [line(corner[3], corner[0], 3)[1]])
    made += posts(spots, h, 0.075, S.teak, z + 0.14, sides=L(10, 4, 3)) if L.fine else []
    made += [box((ww + 0.1, dd + 0.1, 0.15), (0, 0, z + h + 0.08), S.teak)]
    if L.fine and not Plain.on: made += slight([box((0.14, 0.42, 0.18), (((i + 0.5) / bays - 0.5) * w, -d / 2 - 0.2, z - 0.17), S.teak) for i in range(bays)])
    return made


def block(w, d, h, seed=1, doors=(0.0,), lights=(), wall=None, band=True, z=0.0, foot=True, batter=0.015, back=True):
    """Floor of brick under lime, a red band along its foot, windows under horseshoes"""
    o = shell(w, d, h, wall or S.indiawall, [hole(x, 0.03, 0.92, 1.5, "door") for x in doors], windows(w, 2, h * 0.5, (0.4, 0.5)) if back and not Plain.on else (), (), (), band=(0.42, S.gablered) if band else None, trim=S.teak, z=z, foot=foot, seed=seed, batter=batter)
    for x in lights: o += arch_window(x, -d / 2 + batter * h * 0.5, z + h * 0.42)
    return o


def parasol(x, y, z, r, material=None): return [lathe([(r, 0), (r * 0.92, r * 0.14), (r * 0.5, r * 0.34), (0, r * 0.42)], material or S.whitelime, L(28, 10, 6), "parasol", (x, y, z)), pole((x, y, z - r * 1.0), (x, y, z + r * 0.3), 0.045, S.teak, sides=L(8, 4, 3), cap=False)]


def torana(x, y, w=2.6, h=4.2, turn=0.0, material=None, z=0.0, beams=3):
    """Gate of two posts and curved beams that end in spirals, wheels and lions on it"""
    material = material or S.polished
    o = [box((0.34, 0.34, h * 0.66 + 0.4), (s * w / 2, 0, -0.4), material, 0.03) for s in (1, -1)]
    for k in range(beams if L.fine else 2):
        zz, wide = h * 0.66 + k * h * 0.15, w * 1.62
        n = L(10, 5, 2)
        top = [(-0.5 + i / n) * wide for i in range(n + 1)]
        up = lambda q: 0.16 * h * 0.14 * math.cos(q / wide * 2 * math.pi * 0.9) * 4
        o += [move(box((wide / n + 0.02, 0.24, 0.20), (0, 0, 0), material), ((p + q) / 2, 0, zz + (up(p) + up(q)) / 2), tilt=(0, -math.degrees(math.atan2(up(q) - up(p), q - p)))) for p, q in zip(top, top[1:])] if L.fine else [box((wide, 0.24, 0.22), (0, 0, zz), material)]
        if L.fine:
            o += [move(lathe([(0.17, -0.13), (0.17, 0.13), (0, 0.13)], material, L(16, 7, 4), "scroll"), (s * wide / 2, 0, zz + up(wide / 2) + 0.10), tilt=(90, 0)) for s in (1, -1)]
            if k < beams - 1: o += [box((0.16, 0.18, h * 0.15 - 0.12), (s * w * q, 0, zz + 0.18), material) for s in (1, -1) for q in ((0.5, 0.17) if not Plain.on else (0.5,))]
    o += figure(0, 0, h * 0.66 + (beams - 1) * h * 0.15 + 0.28, h * 0.16, S.gold) + ([q for s in (1, -1) for q in figure(s * w * 0.42, 0, h * 0.66 + (beams - 1) * h * 0.15 + 0.22, h * 0.11, material)] if L.fine else [])
    return place(o, (x, y, z), turn)


def lion_pillar(x, y, h=8.0, z=0.0):
    """Pillar of Ashoka: one polished shaft, a bell, a lion"""
    r = h * 0.040
    o = [lathe([(r * 1.1, -0.3), (r * 0.72, h * 0.80), (r * 0.9, h * 0.81), (r * 1.5, h * 0.84), (r * 1.1, h * 0.885), (r * 1.7, h * 0.89), (r * 1.7, h * 0.92), (0, h * 0.92)] if L.fine else [(r, 0), (r * 0.8, h * 0.84), (r * 1.6, h * 0.90), (0, h * 0.92)], S.polished, L(32, 10, 5), "pillar", (x, y, z))]
    if L.fine: o += [move(lathe([(r * 1.1, 0), (r * 1.2, r * 1.6), (r * 0.9, r * 2.6), (0, r * 3.0)], S.polished, L(20, 7, 4), "lion", oval=1.3), (x, y, z + h * 0.92)), move(lathe([(0, -r), (r * 1.15, -r * 0.5), (r * 1.25, r * 0.3), (0, r * 1.1)], S.polished, L(20, 7, 4), "head"), (x, y - r * 0.9, z + h * 0.92 + r * 3.0))]
    return o


def tree(x, y, h=4.0, seed=1, z=0.0): return small_tree(x, y, h, seed=seed, z=z)


# --- houses ---

@model("SouthAsia/cottage@=1", "works/SouthAsia/cottage@=1")
def cottage():
    """Hut of the forest dwellers on the reliefs: round, a dome of leaves and straw, a pot on its top"""
    o = round_wall(1.75, 1.55, 3) + doorway(-1.72, 0.85, 1.35) + thatch(4.7, 4.7, 1.30, 3.55, courses=2, seed=4, belly=0.55, sooty=False)
    if L.fine: o += [lathe([(0.16, 3.4), (0.10, 3.6), (0.24, 3.78), (0.09, 3.98), (0, 4.15)], M.clay, L(16, 6, 4), "pot")]
    return o + jar(1.7, -1.6, 0.65) + jar(2.1, -1.25, 0.5) + basket(-1.7, -1.75, 0.32)


@model("SouthAsia/house@=1", "works/SouthAsia/house@=1")
def house():
    """One floor under a barrel of straw, a railed platform before the door"""
    w, d = 4.6, 3.0
    o = block(w, d, 2.05, 7, (0.0,), (-1.5, 1.5)) + vault(w, d, 1.95, 1.95, 0.42, 0.45, straw=True, seed=8)
    o += [box((w, 1.0, 1.25), (0, -d / 2 - 0.5, -1.0), S.redbrick, 0.03)] + railing([(-w / 2 + 0.1, -d / 2 - 0.92), (-0.65, -d / 2 - 0.92)], 0.25, 0.62) + railing([(0.65, -d / 2 - 0.92), (w / 2 - 0.1, -d / 2 - 0.92)], 0.25, 0.62)
    return o + jar(-2.7, -2.2, 0.7) + jar(2.8, -1.8, 0.55)


@model("SouthAsia/villa@=1", "works/SouthAsia/villa@=1")
def villa():
    """Two floors: lime below, an open gallery behind a railing above, a barrel of tiles with its horseshoe to the side"""
    w, d = 4.4, 3.2
    return place(block(w, d, 2.1, 11, (-0.9,), (0.9,)) + gallery(w, d, 2.1, 1.45, 0.42, 12, 4, sides=not Plain.on) + vault(w, d, 3.72, 1.95, 0.52, 0.55, seed=13), (-0.6, 0.2, 0)) + tree(3.0, 0.6, 3.6, 14) + jar(2.4, -1.5, 0.7) + hurdle([(1.9, -2.2), (3.8, -1.9)], 0.8, 15)


@model("SouthAsia/row@=1")
def row():
    """Street of shops: horseshoes to the front, a flat roof with a railing between them"""
    o = []
    for i, (x, w, h) in enumerate(((-2.95, 2.8, 2.2), (0.05, 2.9, 3.0), (3.0, 2.7, 2.2))):
        d = 3.5
        o += place(shell(w, d, h, S.indiawall, [hole(0, 0.05, 1.7, 1.55, "shop")], (), (), (), band=(0.3, S.gablered), trim=S.teak, seed=21 + i, top=i == 1), (x, 0.2, 0))
        if i != 1: o += place(vault(d, w, h - 0.05, 1.75, 0.16, 0.45, seed=23 + i, straw=i == 2), (x, 0.2, 0), 90)
        else: o += place(railing([(-w / 2 + 0.1, -d / 2 + 0.1), (w / 2 - 0.1, -d / 2 + 0.1)], h, 0.7) + awning(0, 0.4, h, 1.8, 1.6, 1.4, S.palmmat) + arch_window(0, -d / 2, 1.95, 0.6, 0.7) + jar(0.9, 1.1, 0.5, h), (x, 0.2, 0))
        o += place(shops(w, -1.55, 1, 1.9, (), ((M.cloth, S.ochre, M.cloth2)[i],)), (x, 0, 0))
    return o + person(-1.5, -2.9, 30, M.linen) + person(1.6, -2.8, 300, S.red)


def yard_of(rx, oval, seed):
    yard = lathe([(rx, -0.3), (rx - 0.2, 0.05), (0, 0.10)], M.earth, L(40, 17, 10), "yard", oval=oval)
    return [paint(yard, lambda p, n: 1 + 0.16 * speckle(p, 1.3, seed))]


def lime_wall(points, h=1.5, seed=1):
    o = []
    for i, (a, b) in enumerate(zip(points, points[1:])):
        long, turn = math.hypot(b[0] - a[0], b[1] - a[1]), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        o += place([paint(box((long + 0.22, 0.24, h + 1.0), (0, 0, -1.0), S.indiawall, 0.03), dirty(h, seed + i, 0.5, 0.3)), box((long + 0.3, 0.36, 0.14), (0, 0, h), S.redbrick, 0.03)], ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), turn)
    return o


@model("SouthAsia/courtyard@=1")
def courtyard():
    """Great merchant's house: a hall of two floors, wings with terraces on their roofs, a tank for bathing, a mango tree, behind a wall with a gate of two beams"""
    w, d = 9.2, 7.6
    o = [paint(box((w, d, 1.06), (0, 0, -1.0), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 1.3, 31))]
    o += place(block(5.0, 2.7, 2.1, 32, (0.0,), (-1.6, 1.6)) + gallery(5.0, 2.7, 2.1, 1.4, 0.36, 33, 4, sides=False) + vault(5.0, 2.7, 3.66, 1.75, 0.45, 0.5, seed=34), (0.4, 2.2, 0))
    for s, l in ((-1, 3.4), (1, 2.9)):
        o += place(block(l, 1.9, 2.0, 36 + s, (0.0,), ()) + railing([(-l / 2 + 0.1, -0.85), (l / 2 - 0.1, -0.85)], 2.0, 0.62) + on_roof(l - 0.5, 1.6, 2.04, 36 + s, False), (s * 3.55, -0.7, 0), -s * 90)
    o += lime_wall([(-w / 2 + 0.1, -d / 2 + 0.15), (-1.0, -d / 2 + 0.15)], 1.35, 38) + lime_wall([(1.0, -d / 2 + 0.15), (w / 2 - 0.1, -d / 2 + 0.15)], 1.35, 39) + torana(0, -d / 2 + 0.15, 1.7, 3.2, 0, S.teak, beams=2)
    return o + pool(-0.5, -1.0, 1.7, 1.3, 0.05, S.redbrick) + tree(1.6, -2.2, 3.4, 40) + jar(-1.9, -2.6, 0.7) + person(0.4, -2.7, 30, S.ochre) + person(1.3, 0.1, 200, M.linen)


@model("SouthAsia/tenement@=1")
def tenement():
    """Palace street of the reliefs: two floors of lime, a gallery, a storey set back, a barrel on top of it"""
    w, d = 6.4, 3.9
    o = shell(w, d, 4.1, S.indiawall, [hole(x, 0.04, 0.95, 1.6, "door") for x in (-1.9, 1.9)], windows(w, 3, 2.6, (0.5, 0.7)), windows(d, 1, 2.6, (0.5, 0.7)), windows(d, 1, 2.6, (0.5, 0.7)), band=(0.5, S.gablered), trim=S.teak, seed=41, batter=0.012)
    for x in (-2.2, 0, 2.2): o += arch_window(x, -d / 2 + 0.03, 2.45, 0.62, 0.85)
    o += [box((w + 0.1, d + 0.1, 0.16), (0, 0, 2.05), S.gablered)] + gallery(w, d, 4.1, 1.5, 0.45, 42, 6)
    o += place(shell(3.9, 2.9, 1.5, S.indiawall, [hole(0, 0.05, 0.8, 1.2, "door")], (), (), (), trim=S.teak, z=5.8, foot=False, seed=43) + vault(3.9, 2.9, 7.2, 1.75, 0.35, 0.45, seed=44), (1.2, 0.2, 0)) + place(railing([(-1.2, -2.1), (1.3, -2.1)], 5.8, 0.6) + awning(0, 0, 5.8, 1.8, 1.8, 1.4, M.cloth), (-2.2, 0, 0))
    return o + banner(0, -2.46, 4.85, 0.9, 1.5) + jar(-3.0, -2.6, 0.75) + person(0.4, -2.8, 20, S.ochre) + person(-1.0, -3.0, 320, S.red)


# --- works ---

W = 10.81


@model("SouthAsia/wall@=1")
def wall():
    """Brick under lime, leaning in, battlements in steps, slits for bows, a red foot"""
    h, t = 4.3, 2.2
    lean = 0.34
    prof = [(-t / 2 - lean - 0.10, -3.0), (-t / 2 - lean - 0.10, 0.0), (-t / 2 - lean, 0.75), (-t / 2 - lean + 0.02, 0.78), (-t / 2, h), (t / 2, h), (t / 2 + 0.25, 0), (t / 2 + 0.25, -3.0)]
    o = []
    for (a, b), m in zip(zip(prof, prof[1:]), (S.redbrick, S.redbrick, S.redbrick, S.whitelime, S.slab, S.whitelime, S.redbrick)):
        n = L(12, 3, 1)
        g = grid([[Vector((-W / 2 + W * k / n, *p)) for k in range(n + 1)] for p in (a, b)], m, "wall", smooth=False); o.append(paint(g, dirty(h, 51, 1.1, 0.30)))
    o += [face([(s * W / 2, *p) for p in prof], S.redbrick) for s in (1, -1)]
    o += [box((W, 0.34, 0.40), (0, -t / 2 + 0.14, h), S.whitelime), box((W, 0.42, 0.14), (0, -t / 2 + 0.10, h - 0.16), S.gablered)] + merlons(W, h + 0.38, S.whitelime, 9, -t / 2 + 0.14, (1.02, 0.30, 0.95))
    if L.fine: o += slight([box((0.16, 0.10, 0.62), (((i + 0.5) / 5 - 0.5) * W, -t / 2 - 0.12, 2.75), M.dark) for i in range(5)])
    return within(o, W / 2)


@model("SouthAsia/tower@=1")
def tower():
    """Bastion of eight sides"""
    r, h = 2.25, 5.4
    body = lathe([(r * 1.10, -3.0), (r * 1.10, 0), (r * 1.06, 0.78)], S.redbrick, 8, "bastion", smooth=False), lathe([(r * 1.06, 0.78), (r * 0.95, h), (r * 1.06, h + 0.16), (r * 1.06, h + 0.42), (r * 0.90, h + 0.42), (r * 0.90, h + 0.05), (0, h + 0.05)] if L.fine else [(r * 1.06, 0.78), (r * 0.95, h), (r * 1.06, h + 0.4), (0, h + 0.2)], S.whitelime, 8, "bastion", smooth=False)
    o = [paint(t, dirty(h, 53, 1.1, 0.30)) for t in body]
    o = place(o, (0, 0, 0), 22.5)
    a = r * 1.06 * math.cos(math.pi / 8)
    for k in range(8): o += place(merlons(1.55, h + 0.40, S.whitelime, 1, -a + 0.14, (1.15, 0.26, 0.95)) + (slight([box((0.34, 0.10, 0.62), (0, -a + 0.10, 3.3), M.dark), box((0.55, 0.14, 0.10), (0, -a + 0.09, 3.95), S.teak)]) if L.fine and k in (0, 1, 2, 6, 7) else []), (0, 0, 0), 45 * k)
    return o + [pole((0, 0, h), (0, 0, h + 2.9), 0.07, S.teak, sides=L(8, 4, 3))] + banner(0.5, -0.02, h + 2.8, 0.95, 1.1)


@model("SouthAsia/gate@=1")
def gate():
    """Two towers with galleries one over the other and crossed barrels on them, curved beams over the way in, after the gate of Kushinagara at Sanchi"""
    o = []
    for s in (1, -1):
        w = 3.1
        t = [paint(box((w + 0.25, w + 0.25, 3.78), (0, 0, -3.0), S.redbrick, taper=0.985), dirty(1, 55, 1.0, 0.3)), paint(box((w + 0.16, w + 0.16, 3.5), (0, 0, 0.78), S.whitelime, taper=0.94), dirty(4, 56, 1.0, 0.1))] + arch_window(0, -w / 2 - 0.02, 2.2, 0.7, 0.95)
        t += gallery(w - 0.2, w - 0.2, 4.25, 1.25, 0.42, 57, 3) + gallery(w - 0.7, w - 0.7, 5.75, 1.0, 0.36, 58, 2, sides=False)
        with Plain(): t += place(vault(2.5, 2.3, 6.9, 1.55, 0.25, 0.42, seed=59), (0, 0, 0), 90)
        o += place(t, (s * 3.42, 0, 0)) + banner(s * 3.42, -2.05, 4.9, 1.1, 2.2)
    for k in range(2):
        z = 3.55 + 0.85 * k
        o += [box((4.4, 0.34, 0.30), (0, -1.15, z), S.teak, 0.04)] + ([box((0.20, 0.24, 0.6), (x, -1.15, z + 0.27), S.teak) for x in (-1.4, -0.5, 0.5, 1.4)] if k == 0 and L.fine else [])
    o += [box((3.7, 2.1, 0.20), (0, 0.1, 3.5), S.teak)] + railing([(-1.75, 1.05), (1.75, 1.05)], 3.7, 0.7) + figure(0, -1.15, 4.7, 0.9, S.gold)
    if L.fine: o += [box((1.3, 0.14, 2.9), (s * 1.46, 1.6, 0.02), S.teak, 0.02, turn=s * 82) for s in (1, -1)]
    return o


# --- seats ---

@model("SouthAsia/palace@=1")
def palace():
    """Pataliputra: on a terrace of brick an open hall of polished pillars with a gallery and three barrels over it, towers of galleries beside it, a lotus tank, a pillar with a lion"""
    w, d, lift = 22.4, 18.4, 1.7
    o = [paint(box((w, d, lift + 3.0), (0, 0, -3.0), S.redbrick), dirty(lift, 61, 0.7, 0.25)), box((w + 0.35, d + 0.35, 0.22), (0, 0, lift - 0.20), S.whitelime, 0.05), box((w + 0.3, d + 0.3, 0.30), (0, 0, 0), S.whitelime, 0.05), paint(box((w - 0.5, d - 0.5, 0.06), (0, 0, lift), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 2.0, 62))] + flight(4.6, lift, 7, -d / 2 - 0.15, 0.36, S.whitelime)
    edge = [(-2.6, -d / 2 + 0.25), (-w / 2 + 0.25, -d / 2 + 0.25), (-w / 2 + 0.25, d / 2 - 0.25)]
    t = railing(edge, 0.02, 0.85, gap=1.5) + railing([(-x, y) for x, y in edge], 0.02, 0.85, gap=1.5)
    hw, hd, h = 11.4, 5.6, 3.3
    hall = [box((hw + 0.6, hd + 0.6, 0.35), (0, 0, 0), S.whitelime, 0.05), box((hw - 0.6, 0.3, h), (0, hd / 2 - 0.4, 0.35), S.gablered)]
    rows = (-hd / 2 + 0.3, 0.0) if L.fine else (-hd / 2 + 0.3,)
    for y in rows: hall += posts(line((-hw / 2 + 0.3, y), (hw / 2 - 0.3, y), 8 if L.fine else 5), h, 0.24, S.polished, 0.35, "corinthian" if y < -0.1 else None, L(24, 8, 4))
    hall += [box((0.3, hd - 0.4, h), (s * (hw / 2 - 0.2), 0.1, 0.35), S.indiawall) for s in (1, -1)] + [box((hw + 0.3, hd + 0.2, 0.34), (0, 0, h + 0.35), S.teak)]
    hall += gallery(hw - 0.9, hd - 0.9, h + 0.69, 1.7, 0.55, 63, 8) + place(vault(hw - 1.2, hd - 1.2, h + 2.55, 2.5, 0.45, 0.6, seed=64), (0, 0, 0))
    hall += place(vault(5.4, 2.7, h + 2.55, 2.35, 0.25, 0.45, seed=65), (0, -0.55, 0), 90)
    t += place(hall, (0, 4.5, 0))
    for s in (1, -1):
        k = block(3.6, 3.6, 4.2, 66 + s, (0.0,), (), S.whitelime) + arch_window(0, -1.75, 2.5, 0.75, 1.0) + gallery(3.4, 3.4, 4.2, 1.35, 0.45, 67, 3) + gallery(2.7, 2.7, 5.8, 1.1, 0.40, 68, 2, sides=False) + vault(2.9, 2.5, 7.05, 1.8, 0.25, 0.5, seed=69)
        t += place(k, (s * 8.7, 5.1, 0)) + banner(s * 8.7, 2.6, 4.9, 1.1, 2.3)
        with Plain(): t += place(block(5.0, 2.6, 2.3, 70 + s, (-1.2, 1.2), (0.0,)) + vault(5.0, 2.6, 2.2, 1.7, 0.30, 0.4, seed=72 + s), (s * 9.0, -2.4, 0), -90 * s)
        t += tree(s * 5.9, -6.6, 3.2, 74 + s) + place(standard(0, 0, 8.2, 1.25, 2.9), (s * 3.2, -7.9, 0))
    t += pool(-3.5, -3.5, 3.6, 2.6, 0.02, S.whitelime) + lion_pillar(3.6, -3.7, 7.6)
    if L.fine: t += slight([lathe([(0.20, 0), (0.24, 0.03), (0, 0.05)], S.green, L(12, 6, 4), "lotus", (x, y, 0.24)) for x, y in ((-4.5, -3.0), (-3.0, -4.2), (-2.6, -2.9), (-4.1, -4.1))] + [lathe([(0.05, 0), (0.13, 0.14), (0, 0.10)], M.cloth, L(12, 6, 4), "flower", (-3.5, -3.3, 0.24))])
    for x, y, a, m in ((-0.6, -5.2, 20, S.ochre), (1.1, -5.9, 300, M.linen), (-0.2, -0.3, 10, S.red), (5.6, -3.4, 200, S.ochre)): t += person(x, y, a, m)
    return o + place(t, (0, 0, lift + 0.04))


@model("SouthAsia/temple@=1")
def stupa():
    """The great stupa: a dome of brick under white lime on a terrace, a railing around the walk, gates of three beams at the four sides, the square railing and parasols on top"""
    r = 3.5
    ground = lathe([(5.5, -0.3), (5.4, 0.10), (0, 0.12)], S.slab, L(48, 20, 10), "walk", smooth=False)
    o = [paint(ground, lambda p, n: 1 + 0.10 * speckle(p, 1.6, 81))]
    drum = lathe([(r * 1.20, 0), (r * 1.17, 1.15), (r * 1.20, 1.20), (r * 1.20, 1.32), (r * 1.0, 1.32)] if L.fine else [(r * 1.2, 0), (r * 1.17, 1.3), (r * 1.0, 1.3)], S.polished, L(56, 22, 11), "drum", smooth=False)
    m = L(16, 6, 3)
    dome = lathe([(r * 1.0 * math.cos(k / m * 1.36) ** 0.92, 1.30 + 3.0 * math.sin(k / m * 1.36)) for k in range(m + 1)] + [(0, 1.30 + 3.0 * math.sin(1.36))], S.domewhite, L(56, 22, 11), "dome")          # polished lime would mirror the sky
    o += [drum, paint(dome, lambda p, n: (1 + 0.07 * speckle(p, 1.4, 82)) * (0.90 + 0.10 * min(1, (p.z - 1.3) / 1.6)))]
    if L.fine: o += slight([lathe([(r * 1.012, 1.9), (r * 1.005, 2.15)], S.gablered, L(56, 22, 11), "garland"), lathe([(r * 1.25, 1.32), (r * 1.25, 1.45)], S.polished, L(56, 22, 11), "rim")])
    top = 1.30 + 3.0 * math.sin(1.36) - 0.05
    q = 0.62
    o += [box((1.05, 1.05, 0.6), (0, 0, top - 0.25), S.polished, 0.03)] + railing([(-q, -q), (q, -q), (q, q), (-q, q)], top, 0.62, S.polished, 0.62, closed=True)
    for k in range(3): o += parasol(0, 0, top + 0.85 + 0.42 * k, 0.72 - 0.16 * k, S.gold if k == 2 else S.polished)
    n = L(28, 28, 8)
    ring = lambda a: (math.sin(math.radians(a)) * 5.0, -math.cos(math.radians(a)) * 5.0)
    for g in range(4):
        pts = [ring(90 * g + 13 + (64 * i / L(8, 4, 2))) for i in range(L(8, 4, 2) + 1)]
        with Plain(): o += railing(pts, 0.12, 1.25, S.polished, 0.85)
        x, y = ring(90 * g)
        with Plain(): o += torana(x * 1.03, y * 1.03, 1.75, 4.3 if g != 2 else 3.9, 90 * g, z=0.1, beams=3 if g in (0, 1, 3) else 2)
    o += [lathe([(0.16, 0), (0.13, 0.5), (0.22, 0.55), (0, 0.62)], S.polished, L(16, 7, 4), "lamp", (s * 1.5, -5.9, 0)) for s in (1, -1)]
    return o + person(0.4, -6.0, 20, S.ochre) + person(-2.4, -5.9, 330, S.ochre) + person(3.0, -5.6, 30, M.linen) + banner(-1.75 / 2, -5.35, 2.9, 0.4, 1.2, S.ochre) + banner(1.75 / 2, -5.35, 2.9, 0.4, 1.2, M.cloth)


def stall(x, y, cloth, goods, turn=0.0):
    o = awning(0, 0, 0.08, 1.9, 1.35, 1.7, cloth)
    if L.fine: o += [box((1.4, 0.55, 0.42), (0, 0, 0.08), S.teak)] + [q for j in range(3) for q in basket(-0.45 + 0.45 * j, 0, 0.19, 0.50, goods[j % len(goods)])]
    return place(o, (x, y, 0), turn)


@model("SouthAsia/market@=1")
def market():
    """Bazaar around a tree: open halls of pillars, cloth, pepper, pots"""
    o = yard_of(5.4, 0.82, 91)
    for s, l in ((-1, 3.9), (1, 3.9)):
        k = [box((l, 2.2, 1.2), (0, 0, -1.0), S.redbrick, 0.03)] + posts(line((-l / 2 + 0.2, -0.9), (l / 2 - 0.2, -0.9), 4 if L.fine else 2), 1.9, 0.11, S.teak, 0.2, sides=L(12, 5, 3)) + [box((l, 0.16, 1.9), (0, 0.95, 0.2), S.gablered), box((l + 0.1, 0.2, 0.2), (0, -0.9, 2.1), S.teak)] + vault(l, 2.1, 2.15, 1.35, 0.30, 0.35, seed=92 + s, straw=s > 0)
        if L.fine: k += [q for i in range(4) for q in jar(-1.3 + 0.85 * i, 0.3, 0.65, 0.2, (M.clay, S.ochre, M.clay, S.red)[i])]
        o += place(k, (s * 2.3, 2.5, 0), -s * 8)
    for i, (x, y) in enumerate(((-3.5, -0.6), (3.5, -0.5), (-2.3, -2.6), (0.3, -3.1), (2.7, -2.5))): o += stall(x, y, (M.cloth, S.ochre, M.linen, S.red, M.cloth2)[i], ((S.red, S.ochre, M.grain), (S.green, M.grain, S.red), (S.blue, M.linen, S.red))[i % 3], (20, -20, 10, 0, -10)[i])
    return o + tree(0.0, -0.3, 4.0, 95) + [lathe([(0.95, 0), (0.95, 0.38), (0, 0.42)], S.redbrick, L(28, 11, 6), "bench", (0, -0.3, 0))] + person(-0.9, -2.0, 30, S.ochre) + person(1.5, -1.5, 200, M.linen) + person(-1.8, -1.0, 100, S.red)


@model("works/SouthAsia/post@=1")
def post():
    with Plain(): return market()


@model("SouthAsia/library@=1")
def library():
    """Monastery where the learned teach: cells around a court with pillars, a hall with its round end behind it, a tree with a seat under it"""
    w, d = 9.0, 7.4
    o = [paint(box((w, d, 1.35), (0, 0, -1.0), S.redbrick, 0.04), lambda p, n: 1 + 0.08 * speckle(p, 1.3, 101)), paint(box((w - 0.3, d - 0.3, 0.05), (0, 0, 0.35), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 1.3, 102))]
    o += place(block(5.6, 2.8, 2.5, 103, (0.0,), (-1.8, 1.8), S.whitelime) + vault(5.6, 2.8, 2.4, 2.05, 0.35, 0.5, seed=104), (0, 2.1, 0.38))
    for s in (1, -1):
        l = 4.2
        wing = block(l, 1.6, 1.95, 105 + s, (-1.2, 1.2), (), S.whitelime) + posts(line((-l / 2 + 0.15, -1.55), (l / 2 - 0.15, -1.55), 4 if L.fine else 2), 1.75, 0.10, S.teak, sides=L(12, 5, 3)) + [box((l + 0.1, 2.5, 0.16), (0, -0.4, 1.9), S.floor), box((l + 0.14, 0.14, 0.24), (0, -1.6, 1.84), S.teak)] + railing([(-l / 2 + 0.05, -1.6), (l / 2 - 0.05, -1.6)], 2.06, 0.55, gap=0.8)
        o += place(wing, (s * 3.55, -1.2, 0.38), -s * 90)
    with Plain(): o += torana(0, -3.5, 1.6, 3.0, 0, S.teak, 0.36, 2)
    return o + tree(0, -0.9, 3.2, 107, 0.4) + [lathe([(0.8, 0.38), (0.8, 0.72), (0, 0.75)], S.polished, L(24, 10, 6), "seat", (0, -0.9, 0))] + person(0.9, -2.0, 300, S.ochre, z=0.4) + person(-0.9, -2.1, 40, S.ochre, z=0.4) + person(0.0, -2.5, 0, S.ochre, z=0.4)


@model("SouthAsia/granary@=1")
def granary():
    """Round bins of brick and clay on a platform, under caps of straw"""
    o = [paint(box((7.0, 4.8, 1.5), (0, 0, -1.0), S.redbrick, 0.04), lambda p, n: 1 + 0.08 * speckle(p, 1.3, 111))]
    for i, (x, y) in enumerate(((-2.1, 0.9), (0.1, 1.1), (2.3, 0.9), (-1.1, -1.1), (1.3, -1.1))):
        r, h = 0.92 + 0.06 * (i % 2), 1.75 + 0.2 * (i % 3)
        b = lathe([(r * 0.95, 0), (r * 1.05, h * 0.4), (r * 0.92, h), (0, h)] if L.fine else [(r, 0), (r, h)], S.indiawall, L(32, 12, 6), "bin"); paint(b, dirty(h, 112 + i, 0.5, 0.3))
        q = [b] + thatch(r * 2.9, r * 2.9, h - 0.12, h + 1.25, courses=1, thick=0.24, belly=0.4, seed=113 + i, sooty=False)
        if L.fine: q += [box((0.46, 0.10, 0.46), (0, -r * 1.0, h * 0.55), M.dark), box((0.62, 0.14, 0.09), (0, -r * 1.02, h * 0.55 + 0.46), S.teak)]
        o += place(q, (x, y, 0.5), 15 * (i - 2))
    return o + flight(1.5, 0.5, 2, -2.4, 0.3, S.redbrick) + basket(2.6, -2.9, 0.34) + basket(2.1, -3.2, 0.28) + person(-1.4, -3.1, 40, M.linen)


@model("works/SouthAsia/barn@=1")
def farm():
    return yard_of(4.6, 0.86, 120) + place(house(), (-0.9, 1.4, 0), 4) + place(granary_bin(122), (2.9, -0.3, 0)) + stack(-3.2, -1.5, 0.8, 1.9, 123) + tree(3.0, 2.0, 3.4, 124) + hurdle([(0.2, -3.1), (1.9, -3.0), (3.4, -2.2)], 0.9, 125) + person(0.9, -2.0, 200, M.linen)


def granary_bin(seed, r=0.85, h=1.5): return [paint(lathe([(r * 0.95, -0.3), (r * 1.05, h * 0.4), (r * 0.92, h), (0, h)], S.indiawall, L(32, 9, 5), "bin"), dirty(h, seed, 0.5, 0.3))] + thatch(r * 2.9, r * 2.9, h - 0.12, h + 1.2, courses=1, thick=0.24, belly=0.4, seed=seed, sooty=False)


@model("works/SouthAsia/byre@=1")
def stable():
    l = 5.6
    k = posts(line((-l / 2 + 0.2, -1.0), (l / 2 - 0.2, -1.0), 5 if L.fine else 2), 1.75, 0.10, M.bark, 0, sides=L(12, 5, 3)) + [paint(box((l, 0.2, 2.7), (0, 1.05, -1.0), S.indiawall), dirty(1.7, 131, 0.5, 0.3)), box((l + 0.1, 0.18, 0.18), (0, -1.0, 1.72), S.teak)] + vault(l, 2.4, 1.75, 1.45, 0.35, 0.35, seed=132, straw=True, window=False)
    return yard_of(4.3, 0.78, 130) + place(k, (0, 1.3, 0)) + yards.beast("ox", -0.5, -1.4, 75) + yards.beast("ox", 1.8, -1.3, 105) + stack(-3.0, -1.2, 0.65, 1.4, 6) + hurdle([(-2.5, -2.6), (-0.9, -2.9), (0.9, -2.9)], 0.9, 133) + person(3.0, -1.2, 200, M.linen)


@model("works/SouthAsia/fort@=1")
def fort():
    """Eight sides of brick under lime with battlements in steps, a gate under a gallery, barracks around a tank"""
    r, h = 7.0, 2.9
    o = yard_of(r + 0.5, 1.0, 140)
    corners = [(math.cos(math.radians(292.5 + 45 * i)) * r, math.sin(math.radians(292.5 + 45 * i)) * r) for i in range(8)]
    for i, (a, b) in enumerate(zip(corners, corners[1:])):
        long, turn = math.hypot(b[0] - a[0], b[1] - a[1]), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        seg = [paint(box((long + 0.5, 1.35, h + 1.0), (0, 0, -1.0), S.whitelime, taper=0.94), dirty(h, 141 + i, 0.8, 0.3)), box((long + 0.55, 1.45, 1.5), (0, 0, -1.0), S.redbrick, taper=0.99), box((long + 0.3, 0.28, 0.28), (0, -0.46, h), S.whitelime)] + merlons(long, h + 0.26, S.whitelime, 5, -0.46, (0.92, 0.26, 0.72))
        o += place(seg, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), turn)
    for s in (1, -1): o += place([paint(box((1.9, 1.9, 4.6), (0, 0, -1.0), S.whitelime, taper=0.95), dirty(3.6, 150, 0.8, 0.3))], (s * 2.0, -6.5, 0))
    o += place(gallery(5.2, 1.7, 3.6, 1.3, 0.22, 151, 4, sides=False) + vault(5.0, 1.8, 5.05, 1.35, 0.25, 0.35, seed=152), (0, -6.5, 0)) + banner(0, -7.72, 4.3, 1.0, 1.4)
    o += place(block(5.4, 2.5, 2.0, 153, (-1.3, 1.3), ()) + vault(5.4, 2.5, 1.9, 1.5, 0.30, 0.35, seed=154, straw=True), (0, 3.9, 0)) + place(block(3.6, 2.2, 1.9, 155, (0.0,), ()) + vault(3.6, 2.2, 1.8, 1.35, 0.28, 0.35, seed=156), (-4.1, 0.2, 0), 80)
    return o + pool(2.6, -0.3, 2.2, 1.7, 0.05, S.redbrick) + place(standard(0, 0, 6.8, 1.0, 2.2), (-0.4, -1.4, 0)) + person(-0.9, -4.5, 20, S.red) + person(0.9, -4.5, 340, S.red) + person(0.7, 1.1, 200, M.linen)


if __name__ == "__main__":
    import family
    family.main("sanchi", MODELS)

"""Machu Picchu, 15th century. Terraces, walls and houses are the survey model of Peru's Ministry of Culture (CC BY), a third steeper than true, with materials of its own here.
The ridge it lies on, the jungle on its flanks and Huayna Picchu behind it, which rises 260 m above the town, are modelled."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

import kit
import matter
import scans
from matter import linear

NAME = "Machu Picchu"
SCALE = 0.00100
VIEWS = ((0, 30), (40, 30), (180, 20), (-50, 40))
REACH = 5.0
CLOSE, USUAL = 22000, 6000
UP = 1.30
NORTH = -42.0     # the survey's own place, so that town and peak together stand in the middle


def town(walls, lawn, thatch):
    o = scans.load("machu")
    low, high = scans.bounds(o)
    o.data.transform(Matrix.Diagonal((0.01, 0.01, 0.01 * UP, 1)) @ Matrix.Translation((-(low.x + high.x) / 2, -(low.y + high.y) / 2, -low.z)))
    o.data.transform(Matrix.Translation((0, NORTH, 0)))
    kinds = [2 if "Siding" in m.name else 0 if "Stone_Ashlar" in m.name else 1 for m in o.data.materials]
    index = [kinds[p.material_index] for p in o.data.polygons]
    o.data.materials.clear()
    for m in (walls, lawn, thatch): o.data.materials.append(m)
    o.data.polygons.foreach_set("material_index", index)
    kit.outwards(o)
    with kit.edit(o) as b:
        # Straight cuts through the survey's block: south of the guardhouse, and where the peak begins
        bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(98, -165, 0), plane_no=(0.8, -0.6, 0), clear_outer=True)
        # Nor does the survey's stepped block to the west belong to it: there the ridge falls away
        for at, away in (((-77, 0), (-1, 0)), ((-76, -54), (-0.919, -0.395)), ((-76, -54), (-0.990, 0.137)), ((126, 0), (1, 0))):
            bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(*at, 0), plane_no=(*away, 0), clear_outer=True)
        for y, side in ((-158 + NORTH, -1), (186 + NORTH, 1)):
            bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, y, 0), plane_no=(0, side, 0), clear_outer=True)
        for f in b.faces:
            f.smooth = False
            # Floors and the tops of terraces are turf, and the walls stone, whatever they were called
            if f.material_index == 1 and abs(f.normal.z) < 0.45: f.material_index = 0
    # Terraces first, from below upwards; then the houses, one half of the town after the other; the roofs last.
    # Each house by itself: as surveyed in the fine version, in the simple one its hull, onto which the open walls are baked
    o.name = "terraces"
    groups = []
    with kit.edit(o) as b:
        seen = set()
        for f in b.faces:
            if f in seen: continue
            group, rest = [f], [f]
            seen.add(f)
            while rest:
                for v in rest.pop().verts:
                    for g in v.link_faces:
                        if g not in seen:
                            seen.add(g)
                            group.append(g)
                            rest.append(g)
            at = [v.co for g in group for v in g.verts]
            size = [max(p[i] for p in at) - min(p[i] for p in at) for i in range(3)]
            if max(size[:2]) < 19 and len(group) > 4 and size[2] > 1.2: groups.append((group, size))
        pieces = []
        for group, size in groups:
            pieces.append(([[v.co.copy() for v in g.verts] for g in group], [g.material_index for g in group], size))
        bmesh.ops.delete(b, geom=[f for group, _ in groups for f in group], context="FACES")
    parts = {(half, kind): bmesh.new() for half in (0, 1) for kind in ("walls", "hull")}
    thatched = []
    for faces, index, size in pieces:
        points = [p for f in faces for p in f]
        x = sum(p.x for p in points) / len(points)
        fine = parts[int(x > 5), "walls"]
        for f, k in zip(faces, index):
            if k == 2: continue      # the surveyors' own sheds
            try: fine.faces.new([fine.verts.new(p) for p in f]).material_index = 0
            except ValueError: pass
        b = parts[int(x > 5), "hull"]
        corners = [b.verts.new(p) for p in {tuple(round(c, 2) for c in p) for p in points}]
        hull = bmesh.ops.convex_hull(b, input=corners)
        bmesh.ops.delete(b, geom=list({g for g in hull["geom_interior"] + hull["geom_unused"] if isinstance(g, bmesh.types.BMVert)}), context="VERTS")
        # Two gables of the same height carry a ridge
        top = max(p.z for p in points)
        peaks = [p for p in points if p.z > top - 0.35]
        a = peaks[0]
        c = max(peaks, key=lambda p: (p - a).length)
        along = Vector((c.x - a.x, c.y - a.y, 0))
        if 3.5 < along.length < 17 and size[2] > 4.5 and all(min((p.xy - a.xy).length, (p.xy - c.xy).length) < 1.6 for p in peaks):
            d = along.normalized()
            side = Vector((-d.y, d.x, 0))
            half = max(abs((p - a).dot(side)) for p in points)
            if 1.5 < half < 7: thatched.append((a, c, d, side, half, top))
    made = [o]
    for (half, kind), b in parts.items():
        m = bpy.data.meshes.new(f"{kind} {half}")
        bmesh.ops.recalc_face_normals(b, faces=b.faces) if kind == "hull" else None
        b.to_mesh(m)
        b.free()
        h = kit.link(bpy.data.objects.new(m.name, m))
        m.materials.append(walls)
        h["from"], h["texels"] = 3 + half, 1.5
        h["fine only" if kind == "walls" else "plain only"] = True
        if kind == "hull":
            d = h.modifiers.new("plain hull", "DECIMATE")
            d.decimate_type, d.angle_limit = "DISSOLVE", math.radians(14)
        made.append(h)
    for a, c, d, side, half, top in thatched:
        r = 0.55
        ridge_ = [a - d * 0.9, c + d * 0.9]
        for p in ridge_: p.z = top + 0.9
        drop = min(half + 0.7, 4.2) * 1.15
        v = []
        for p in ridge_: v += [p + side * (half + 0.8) - Vector((0, 0, drop)), p, p - side * (half + 0.8) - Vector((0, 0, drop)), p - side * (half + 0.8) - Vector((0, 0, drop + r)), p - Vector((0, 0, r * 1.5)), p + side * (half + 0.8) - Vector((0, 0, drop + r))]
        t = kit.mesh("thatch", v, [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)] + [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)], thatch)
        with kit.edit(t) as b: bmesh.ops.recalc_face_normals(b, faces=b.faces)
        kit.worn(t, 0.25, 0.5, 2, name="fine straw")
        t["from"], t["texels"] = 5, 1.6
        made.append(t)
    print(f"  {len(pieces)} houses, {len(thatched)} thatched")
    d = o.modifiers.new("plain walls", "DECIMATE")
    d.decimate_type, d.angle_limit = "DISSOLVE", math.radians(6)
    o["texels"] = 1.5
    o["rise"] = [46.0, 999.0, 999.0, 999.0]
    return made


def works(stone, wood, board):
    out = []
    rng = random.Random(2)
    for stage, places in ((1, ((-20, -100, 62), (60, -40, 40), (30, 30, 40))), (2, ((10, -60, 52), (40, 40, 50), (-50, 10, 66))), (3, ((20, -20, 42), (60, 20, 50), (55, -70, 45))), (4, ((20, 10, 42), (-35, -70, 66)))):
        parts = []
        for x, y, z in places:
            h = SITE.ray_cast(Vector((x, y, 400)), Vector((0, 0, -1)))[0]
            z = h.z if h else z
            parts += kit.heap("blocks", (x, y, z), 4.2, stone, 8, stage + int(x))
            parts += kit.crane("lever", (x + 9, y + 4, z), 17, 12, wood, turn=rng.uniform(0, 6))
        out += kit.stage(parts, stage, stage)
    return out


SITE = None


def ridge(site, jungle):
    """Falls away from the edge of the town on all sides, and rises to the peak behind it"""
    tree = BVHTree.FromObject(site, bpy.context.evaluated_depsgraph_get())
    nx, ny = 130, 168
    x0, x1, y0, y1 = -204, 204, -262, 262
    peaks = [(-10, 148, 305, 52), (-26, 160, 262, 46), (-76, 138, 198, 34), (44, 165, 196, 40), (80, 150, 128, 34)]
    verts, faces = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
            hit = tree.ray_cast(Vector((x, y, 600)), Vector((0, 0, -1)))
            rough = noise.fractal(Vector((x * 0.022, y * 0.022, 4)), 1.0, 2.1, 5)
            ribs = abs(noise.noise(Vector((x * 0.035, y * 0.012, 9))))
            if hit[0] is not None: h = hit[0].z - 3
            else:
                near = []
                for z in (20, 50, 80, 110):
                    p = tree.find_nearest(Vector((x, y, z)))[0]
                    near.append((math.hypot(p.x - x, p.y - y), p.z))
                best = min(near)[0]
                h = max(z for far, z in near if far < best + 30)
                h = h + 3 - 0.70 * best - 0.014 * best * best + (16 * rough + 14 * ribs) * min(1, best / 18)
            for px, py, top, wide in peaks:
                away = math.hypot((x - px) / 1.0, (y - py) / 1.1) / wide
                # Sugar loaves: a round head on walls that grow steeper and then run out
                away *= 1 + 0.30 * rough + 0.22 * ribs
                loaf = top * (1 - min(1, away * 0.56) ** 2.3) if away < 1.78 else -99
                h = max(h, loaf - (40 if hit[0] is not None and y < 150 + NORTH else 0))
            # The edge of all of it sinks into the ground in a curve
            edge = math.hypot(x / 198, (y + 5) / (252 if y < 0 else 245))
            h -= 330 * max(0, edge - 0.80 + 0.10 * rough) ** 1.2
            verts.append((x, y, max(h, -24)))
            if i < nx and j < ny: faces.append((j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i))
    o = kit.mesh("ridge", verts, faces, jungle, smooth=True)
    with kit.edit(o) as b: bmesh.ops.delete(b, geom=[f for f in b.faces if all(v.co.z <= -23.9 for v in f.verts)], context="FACES")
    d = o.modifiers.new("plain ridge", "DECIMATE")
    d.ratio = 0.24
    kit.worn(o, 13, 13, 2, "CLOUDS", "fine crowns", simple=False, depth=2)
    o["bends"], o["ground"] = 1, 13.0
    return o


def build():
    walls = matter.material("Inca masonry", linear("#BDB3A2"), 0.88, tones=[linear("#A79D8C"), linear("#CCC3B3")], dirt=linear("#4C4638"), hollow=0.85, reach=3.0, blocks=(1.5, 0.75, 0.16, linear("#6B6353"), 0.20), grain=(0.4, 0.2),
                            top=(linear("#6F7C3E"), 0.55))
    lawn = matter.material("turf", linear("#7C9440"), 0.95, tones=[linear("#8FA24C"), linear("#688436"), linear("#A3A25A")], dirt=linear("#3F5222"), hollow=0.85, reach=7.0, grain=(0.10, 0.14),
                           more=lambda n, c, r: (n.mix(n.ramp(n.math("ABSOLUTE", n.up()), 0.72, 0.45), c, linear("#8E8672")), r))
    thatch = matter.material("thatch", linear("#B59B66"), 0.95, tones=[linear("#A98A4E")], dirt=linear("#5E4A26"), hollow=0.5, reach=1.5, grain=(1, 0.2))

    def steep(n, c, r):
        rock = n.mix(n.ramp(n.noise(0.03, 5, (1, 1, 0.25)), 0.4, 0.65), linear("#8C8479"), linear("#5F594F"))
        rock = n.mix(n.ramp(n.noise(0.06, 4), 0.5, 0.7), rock, linear("#A89F90"))
        bare = n.times(n.ramp(n.math("ABSOLUTE", n.up()), 0.55, 0.28), n.ramp(n.noise(0.018, 4), 0.34, 0.50))
        return n.mix(bare, c, n.mix(n.times(n.hollow(14), 0.7), rock, linear("#3A352D"))), r
    jungle = matter.material("jungle", linear("#4C6A2C"), 0.92, tones=[linear("#5F7D34"), linear("#395522"), linear("#76853C")], dirt=linear("#182610"), hollow=0.95, reach=9.0, grain=(0.055, 0.30), more=steep)
    parts = town(walls, lawn, thatch)
    bpy.context.view_layer.update()
    global SITE
    SITE = BVHTree.FromObject(parts[0], bpy.context.evaluated_depsgraph_get())
    return parts + [ridge(parts[0], jungle)] + works(walls, matter.timber(), matter.timber("boards", "#C29A66"))

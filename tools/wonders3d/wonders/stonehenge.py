"""Stonehenge as it stood around 2400 BC: thirty uprights under a closed ring of lintels, 30 m across, five trilithons in a horseshoe, bluestones between them.
The stones are the real ones, from hermes3's photogrammetry of the ruin (CC BY). What still stands, stands in its place; the gaps are filled with copies of it, turned to their places.
Heights are a quarter more than true, and the bank is nearer than it is."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import kit
import matter
import scans
from matter import linear

NAME = "Stonehenge"
SCALE = 0.0098
VIEWS = ((0, 30), (40, 30), (180, 24), (0, 62))
REACH = 0.6

MIDDLE = Vector((6.43, 1.14))       # of the ring, in the scan's own metres, which are 1.15 of ours
SIZE, TALL = 1.15, 1.25
PLANE = (0.00273, -0.0034, -54.80, 8.03, 4.34)
AXIS = 59.0                         # the great trilithon, seen from the middle; the entrance lies opposite
TURN = 42.0                         # so that one looks in through the entrance, a little from the side
SLOTS = [-5.4 + 12 * k for k in range(30)]


def polar(p): return math.hypot(p.x, p.y), math.degrees(math.atan2(p.y, p.x))


def near(a, b): return abs((a - b + 180) % 360 - 180)


def pieces():
    """The scan without its meadow: stone by stone, standing on z = 0, the middle of the ring at 0"""
    o = scans.load("stonehenge")
    with kit.edit(o) as b:
        for v in b.verts:
            ground = PLANE[2] + PLANE[0] * (v.co.x - PLANE[3]) + PLANE[1] * (v.co.y - PLANE[4])
            v.co = Vector(((v.co.x - MIDDLE.x) * SIZE, (v.co.y - MIDDLE.y) * SIZE, (v.co.z - ground) * SIZE))
        bmesh.ops.delete(b, geom=[f for f in b.faces if min(v.co.z for v in f.verts) < 0.26 or f.calc_center_median().xy.length > 22], context="FACES")
    return o


def split(o):
    """Its separate parts as objects, with holes closed"""
    out = []
    source = bmesh.new()
    source.from_mesh(o.data)
    bmesh.ops.holes_fill(source, edges=[e for e in source.edges if e.is_boundary], sides=0)
    seen = set()
    for f in source.faces:
        if f in seen: continue
        group, rest = [f], [f]
        seen.add(f)
        while rest:
            for e in rest.pop().edges:
                for g in e.link_faces:
                    if g not in seen:
                        seen.add(g)
                        group.append(g)
                        rest.append(g)
        if len(group) < 120: continue
        keep = set(group)
        b = source.copy()
        b.faces.ensure_lookup_table()
        source.faces.index_update()
        index = {g.index for g in keep}
        bmesh.ops.delete(b, geom=[g for i, g in enumerate(b.faces) if i not in index], context="FACES")
        bmesh.ops.triangulate(b, faces=[g for g in b.faces if len(g.verts) > 3])
        m = bpy.data.meshes.new("stone")
        b.to_mesh(m)
        b.free()
        for k in o.data.materials: m.materials.append(k)
        for p in m.polygons: p.use_smooth = True
        out.append(kit.link(bpy.data.objects.new("stone", m)))
    source.free()
    return out


def cut_at(o, z):
    """Lower and upper part"""
    parts = []
    for side in (1, -1):
        c = o.copy()
        c.data = o.data.copy()
        kit.link(c)
        with kit.edit(c) as b: bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, side), clear_outer=True)
        parts.append(c)
    bpy.data.objects.remove(o)
    return parts


def middle(o):
    low, high = scans.bounds(o)
    return (low + high) / 2, low, high


def turned(o, angle, name, height=None, foot=-0.5, move=None, spin=None, wide=1.0):
    """A copy, turned about the middle of the ring by `angle` degrees, or moved to `move` and turned by `spin` about itself; `height`: of its top"""
    c = o.copy()
    c.data = o.data.copy()
    c.name = name
    kit.link(c)
    at, low, high = middle(c)
    m = Matrix.Rotation(math.radians(angle), 4, "Z")
    if move is not None: m = Matrix.Translation((move.x, move.y, 0)) @ Matrix.Rotation(math.radians(spin), 4, "Z") @ Matrix.Scale(wide, 4) @ Matrix.Translation((-at.x, -at.y, 0))
    c.data.transform(m)
    for v in c.data.vertices:
        z = v.co.z
        if height is not None:
            k = height / (high.z * (wide if move is not None else 1))
            z *= k
        # Below the turf
        if v.co.z < 0.45 and foot is not None: z = foot
        v.co.z = z
    c.data.update()
    return c


def build():
    def skin(n, c):
        """Sarsen: silver grey, ochre where lichen sits. The low evening sun in the pictures is taken back, their grain kept"""
        light = n.new("ShaderNodeRGBToBW", [c])
        tone = n.mix(n.ramp(n.noise(0.55, 5), 0.38, 0.64), linear("#B4AB9C"), linear("#948C7F"))
        tone = n.mix(n.ramp(n.noise(0.9, 5, (1, 1, 0.45)), 0.52, 0.72), tone, linear("#CBC2B1"))
        tone = n.mix(n.times(n.ramp(n.noise(1.7, 5), 0.56, 0.72), 0.55), tone, linear("#8F8A4E"))
        tone = n.mix(n.times(n.ramp(n.noise(3.1, 4), 0.62, 0.74), 0.5), tone, linear("#5F5A50"))
        tone = n.mix(1.0, tone, n.new("ShaderNodeCombineColor", [n.ramp(light, 0.03, 0.42, 0.82, 1.14)] * 3), "MULTIPLY")
        green = n.ramp(n.height(), 1.1, 0.1)
        tone = n.mix(n.times(green, 0.45), tone, linear("#66683F"))
        return n.mix(n.times(n.hollow(0.7), 0.65), tone, linear("#453E34"))

    whole = pieces()
    scans.surface(whole, 0.9, 0.0, skin)
    parts = split(whole)
    bpy.data.objects.remove(whole)
    uprights, lintels, trilithons, small = [], [], [], []
    for o in parts:
        at, low, high = middle(o)
        r, a = polar(at)
        if high.z > 4.4 and 13 < r < 17:            # with their lintels still on them
            lower, upper = cut_at(o, 3.95)
            for p in split(lower): uprights.append(p)
            if high.x - low.x > 7:                  # three lintels in a row
                for k in (-132.4, -120.4, -108.4):
                    c = upper.copy()
                    c.data = upper.data.copy()
                    kit.link(c)
                    with kit.edit(c) as b:
                        for side in (-1, 1):
                            e = math.radians(k + side * 6.0)
                            bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, 0), plane_no=(-math.sin(e) * side, math.cos(e) * side, 0), clear_outer=True)
                    lintels += split(c)[:1]
                    bpy.data.objects.remove(c)
            else: lintels += split(upper)[:1]
            for p in (lower, upper): bpy.data.objects.remove(p)
        elif high.z > 3.5 and 13 < r < 17: uprights.append(o)
        elif high.z > 5.4 and high.z < 6.5 and 6 < r < 10: trilithons.append(o)
        elif 1.5 < high.z < 2.9 and max(high.x - low.x, high.y - low.y) < 1.5: small.append(o)
    print(f"  {len(uprights)} uprights, {len(lintels)} lintels, {len(trilithons)} trilithons, {len(small)} bluestones")
    rng = random.Random(4)
    out = []

    def place(o, faces, *stage, rise=None):
        scans.plain_share(o, faces)
        o["from"], o["to"] = stage if len(stage) == 2 else (stage[0], 5)
        out.append(o)
        return o

    # The ring. First those that stand where they stood, then copies in the gaps
    top = 4.05
    left = list(SLOTS)
    for o in uprights:
        _, a = polar(middle(o)[0])
        slot = min(left, key=lambda s: near(s, a))
        if near(slot, a) < 4:
            left.remove(slot)
            o["slot"] = slot
            place(turned(o, 0, "upright", top), 190, 2 if near(slot, 120) < 75 else 3 if near(slot, 120) < 128 else 4)
    standing = len(SLOTS) - len(left)
    for i, slot in enumerate(left):
        o = uprights[(i * 5 + 2) % len(uprights)]
        _, a = polar(middle(o)[0])
        place(turned(o, slot - a, "upright", top), 190, 2 if near(slot, 120) < 75 else 3 if near(slot, 120) < 128 else 4)
    print(f"  {standing} uprights in their own places")
    free = [s + 6 for s in SLOTS]
    for o in list(lintels):
        _, a = polar(middle(o)[0])
        slot = min(free, key=lambda s: near(s, a))
        if near(slot, a) < 4:
            free.remove(slot)
            place(turned(o, 0, "lintel", foot=None), 110, 3 if near(slot, 120) < 40 else 4 if near(slot, 120) < 100 else 5)
    for i, slot in enumerate(free):
        o = lintels[(i * 5 + 1) % len(lintels)]
        _, a = polar(middle(o)[0])
        place(turned(o, slot - a, "lintel", foot=None), 110, 3 if near(slot, 120) < 40 else 4 if near(slot, 120) < 100 else 5)

    # The horseshoe: three stand, the great one in the middle and the fifth are copies
    by = sorted(trilithons, key=lambda o: near(polar(middle(o)[0])[1], 177))
    for o in by: place(turned(o, 0, "trilithon"), 620, 1 if o is by[0] else 2)
    second = min(trilithons, key=lambda o: near(polar(middle(o)[0])[1], 116))
    place(turned(second, 0, "trilithon", 7.6, move=Vector((math.cos(math.radians(AXIS)), math.sin(math.radians(AXIS)))) * 8.4, spin=-57, wide=1.1), 620, 2)
    a = math.radians(2 * AXIS - 177)
    place(turned(by[0], 0, "trilithon", move=Vector((math.cos(a), math.sin(a))) * 8.1, spin=160), 620, 3)

    # Bluestones, as tall as a man: a ring between the sarsens and the trilithons, and a horseshoe within
    for i in range(36):
        a = i * 10 + rng.uniform(-1.5, 1.5)
        if near(a, AXIS + 180) < 7: continue
        o = small[i % len(small)]
        place(turned(o, 0, "bluestone", rng.uniform(1.5, 2.3), move=Vector((math.cos(math.radians(a)), math.sin(math.radians(a)))) * 12.0, spin=rng.uniform(0, 360), wide=1.15), 46, 5)
    for i in range(13):
        a = AXIS + (i - 6) * 21
        o = small[(i * 3 + 1) % len(small)]
        r = 5.3 + 0.9 * (abs(i - 6) / 6) ** 2
        place(turned(o, 0, "bluestone", 2.5 - 0.10 * abs(i - 6), move=Vector((math.cos(math.radians(a)), math.sin(math.radians(a)))) * r, spin=rng.uniform(0, 360), wide=1.1), 46, 4)
    for o in parts + uprights + lintels:
        try: bpy.data.objects.remove(o)
        except ReferenceError: pass
    stone = out[0].data.materials[0]
    alt = kit.box("altar", (4.6, 1.1, 0.6), (math.cos(math.radians(AXIS)) * 3.6, math.sin(math.radians(AXIS)) * 3.6, -0.15), stone, 0.12, math.radians(AXIS + 90))
    kit.worn(alt, 0.2, 0.8, 3)
    alt["from"] = 4
    out.append(alt)

    out += works(stone, matter.timber(), matter.timber("boards", "#C29A66"), matter.material("chalk", linear("#B8AD94"), 0.95, tones=[linear("#978A6B"), linear("#7F8453")], dirt=linear("#7D6F55"), hollow=0.5, reach=0.5, grain=(1.5, 0.15)))
    kit.moved(out, Matrix.Diagonal((1, 1, TALL, 1)) @ Matrix.Rotation(math.radians(TURN), 4, "Z"))
    out += meadow()
    return out


def works(stone, wood, board, chalk):
    """Stones come on sledges over logs, are tipped into pits and pulled upright with shear legs; lintels go up on cribs of timber"""
    out = []
    def at(r, a, z=0.0): return Vector((r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z))
    def sledge(r, a, turn):
        m = Matrix.Translation(at(r, a)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
        parts = [kit.box("load", (1.5, 4.9, 0.95), (0, 0, 0.62), stone, 0.14)]
        kit.worn(parts[0], 0.2, 0.9, 3)
        for s in (-1, 1): parts.append(kit.box("runner", (0.3, 6.0, 0.35), (s * 0.55, 0.2, 0.27), wood, 0.04))
        for k in range(7): parts.append(kit.bar("roller", (-1.6, -4.5 + 1.5 * k, 0.14), (1.6, -4.5 + 1.5 * k, 0.14), 0.24, wood))
        for s in (-1, 1): parts.append(kit.bar("rope", (s * 0.5, -3.0, 0.6), (s * 1.3, -8.5, 0.7), 0.09, board))
        return kit.moved(parts, m)
    def legs(r, a, height=7.5):
        """Shear legs over a stone that is being raised, and the stone on its way up"""
        m = Matrix.Translation(at(r, a)) @ Matrix.Rotation(math.radians(a), 4, "Z")
        parts = [kit.bar("leg", (1.5, s * 2.2, -0.3), (2.6, 0, height), 0.30, wood) for s in (-1, 1)] + [kit.bar("tie", (1.9, -1.35, height * 0.35), (1.9, 1.35, height * 0.35), 0.2, wood)]
        b = kit.box("rising", (1.1, 2.1, 5.2), (0, 0, 0), stone, 0.16)
        kit.worn(b, 0.25, 0.9, 3)
        b.matrix_world = Matrix.Translation((0, 0, -0.6)) @ Matrix.Rotation(math.radians(-38), 4, "Y")
        parts += [b, kit.bar("rope", (-2.6, 0, 3.7), (2.6, 0, height), 0.09, board), kit.bar("rope", (2.6, 0, height), (9.0, 0, 0.3), 0.09, board), kit.bar("prop", (-3.2, 0.8, 0), (-1.7, 0.4, 2.2), 0.22, wood)]
        return kit.moved(parts, m)
    def crib(r, a, height):
        """Layers of timbers crosswise, with the lintel on top"""
        m = Matrix.Translation(at(r, a)) @ Matrix.Rotation(math.radians(a), 4, "Z")
        parts = []
        n = round(height / 0.5)
        for k in range(n):
            for s in (-1, 0, 1):
                if k % 2: parts.append(kit.box("crib", (2.6, 0.32, 0.5), (0, s * 1.4, 0.5 * k), wood, 0.03))
                else: parts.append(kit.box("crib", (0.32, 3.9, 0.5), (s * 0.95, 0, 0.5 * k), wood, 0.03))
        b = kit.box("waiting", (1.0, 3.1, 0.75), (0, 0, 0.5 * n), stone, 0.12)
        kit.worn(b, 0.15, 0.8, 3)
        parts.append(b)
        return kit.moved(parts, m)
    def pits(angles, r=15.0):
        parts = []
        for a in angles:
            p = at(r, a)
            e = kit.lathe("spoil", [(0.0, 0.05), (0.75, 0.05), (1.05, 0.30), (1.7, 0.02), (1.75, -0.2)], p, chalk, 16, 8)
            kit.worn(e, 0.3, 0.6, 1, name="fine spoil", simple=False)
            parts.append(e)
        return parts
    out += kit.stage(legs(8.0, 116) + sledge(18.0, 212, 120) + sledge(18.0, 262, 165) + pits([s for s in SLOTS if near(s, 120) < 75]), 1, 1)
    out += kit.stage(legs(15.0, 210.6) + sledge(18.0, 240, 150) + crib(8.1, -59, 4.0) + pits([s for s in SLOTS if near(s, 120) >= 75 and near(s, 210.6) > 2]), 2, 2)
    out += kit.stage(crib(18.2, 192.6, 4.0) + crib(18.2, 72.6, 3.0) + sledge(18.5, 250, 160), 3, 3)
    out += kit.stage(crib(18.2, 264.6, 4.0) + crib(18.2, -23.4, 2.5) + sledge(18.5, 225, 135), 4, 4)
    return out


def meadow():
    """Downland turf, worn to chalk where people walk; ditch and bank around it, open at the entrance"""
    gate = math.radians(AXIS + 180 + TURN)
    rings, n = 62, 150
    verts, faces = [], []
    for r in range(rings + 1):
        k = 27.8 * r / rings
        for i in range(n):
            a = math.tau * i / n
            x, y = k * math.cos(a), k * math.sin(a)
            away = abs((a - gate + math.pi) % math.tau - math.pi) * k
            open_ = min(1, max(0, (away - 2.0) / 2.5))
            z = 0.16 + 0.30 * noise.noise(Vector((x * 0.12, y * 0.12, 1)))
            z += open_ * (1.25 * math.exp(-((k - 20.0) / 1.05) ** 2) - 0.75 * math.exp(-((k - 22.3) / 0.9) ** 2))
            verts.append((x, y, z))
            if r: faces.append(((r - 1) * n + i, r * n + i, r * n + (i + 1) % n, (r - 1) * n + (i + 1) % n))
    def turf(n_, c, rough):
        x, y, z = n_.split(n_.place())
        far = n_.math("SQRT", n_.plus(n_.times(x, x), n_.times(y, y)))
        gx, gy = math.cos(gate), math.sin(gate)
        aside = n_.math("ABSOLUTE", n_.plus(n_.times(x, -gy), n_.times(y, gx)))
        ahead = n_.plus(n_.times(x, gx), n_.times(y, gy))
        way = n_.times(n_.ramp(n_.plus(aside, n_.times(n_.noise(0.5, 4), 2.4)), 3.2, 1.6), n_.ramp(ahead, 1.0, 5.0))
        tread = n_.times(n_.ramp(n_.math("ABSOLUTE", n_.math("SUBTRACT", far, 10.2)), 1.9, 0.5), n_.ramp(n_.noise(0.35, 5), 0.40, 0.62))
        bare = n_.math("MAXIMUM", way, tread)
        ditch = n_.times(n_.ramp(n_.math("ABSOLUTE", n_.math("SUBTRACT", far, 20.0)), 1.5, 0.3), n_.times(n_.ramp(n_.noise(0.5, 5), 0.42, 0.62), 0.6))
        soil = n_.mix(n_.ramp(n_.noise(0.8, 5), 0.35, 0.65), linear("#B9AC8B"), linear("#8F8160"))
        return n_.mix(n_.times(n_.math("MAXIMUM", bare, ditch), 0.85), c, soil), rough
    grass = matter.material("downland", linear("#6F8640"), 0.95, tones=[linear("#87974C"), linear("#587335"), linear("#9C9A58")], dirt=linear("#3C4A24"), hollow=0.7, reach=1.0, grain=(0.55, 0.2), more=turf)
    o = kit.mesh("meadow", verts, faces, grass, smooth=True)
    d = o.modifiers.new("plain turf", "DECIMATE")
    d.ratio = 0.13
    kit.worn(o, 0.18, 0.45, 2, name="fine turf", simple=False)
    o["fade"] = [22.5, 27.4]
    o["bends"] = 1
    o["texels"] = 0.8
    return [o]

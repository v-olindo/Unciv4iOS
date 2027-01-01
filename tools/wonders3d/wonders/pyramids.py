"""The pyramids of Giza, 26th century BC: Khufu's (230 m wide, 139 m high today), Khafre's with the last of its casing at the top, Menkaure's with its queens, and the Sphinx.
Modelled block by block: the scans there are, made from films, are too coarse. They stand closer together than they do, in their true order and sizes.
The Sphinx is artfletch's scan of the one in Crystal Palace Park (CC BY), a cast after the sphinx of Tanis in the Louvre, drawn out to the longer body of that of Giza and enlarged by half."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import kit
import matter
import scans
from matter import linear

NAME = "The Pyramids"
SCALE = 0.00080
VIEWS = ((0, 24), (40, 26), (180, 20), (-50, 40))
REACH = 5.0

# x, y, height of the ground, half its width, height, courses, how much of the top still has its casing, turn
KHUFU = (120, 78, 3.0, 115.2, 146.5, 50, 0.0, 139.0)
KHAFRE = (-106, 26, 9.0, 107.6, 143.5, 48, 0.25, 136.4)
MENKAURE = (-208, -140, 4.0, 52.0, 65.0, 27, 0.0, 61.5)
QUEENS = [(-244, -214, 2.0, 19.0, 28.0, 7, 0.0, 22.0), (-200, -216, 2.0, 16.0, 22.0, 6, 0.0, 20.0), (-160, -213, 2.0, 16.0, 22.0, 6, 0.0, 19.0)]


def slope(x, z, half, high): return half * (1 - z / high)


def blocks(name, p, stone, seed):
    """Every course a ring of blocks, each a little further out or in than its neighbour, some gone. Only for the fine version"""
    x0, y0, z0, half, high, courses, cased, top = p
    rng = random.Random(seed)
    step = high / courses
    verts, faces = [], []
    last = int(courses * top / high)
    def cube(a, b, c, d, low, up):
        """Four corners, outer edge a-b"""
        n = len(verts)
        for z in (low, up):
            for q in (a, b, c, d): verts.append((q[0] + x0, q[1] + y0, z + z0))
        faces.extend([(n + 4, n + 5, n + 6, n + 7), (n, n + 1, n + 5, n + 4), (n + 1, n + 2, n + 6, n + 5), (n + 3, n, n + 4, n + 7)])
    for k in range(last):
        if cased and k * step > high * (1 - cased) * 1.04: break
        z = k * step
        w = half * (1 - z / high)
        long = max(3.2, step * 1.65)
        n = max(1, int(2 * w / long))
        deep = half / courses * 2.3 + 1.5
        for side in range(4):
            c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
            def at(u, v): return (u * c - v * s, u * s + v * c)     # along the side, and outwards at v = -w
            cuts = sorted([-w + 2 * w * (i + (rng.uniform(-0.22, 0.22) if 0 < i < n else 0)) / n for i in range(n + 1)])
            for i in range(n):
                u0, u1 = cuts[i], cuts[i + 1]
                um = (u0 + u1) / 2
                # The middle of the faces is a little hollow, as it is in truth, and the corners have crumbled most
                corner = max(0.0, abs(um) / max(w, 1) - 0.90) * 10
                worn = noise.noise(Vector((um * 0.06, z * 0.08, side + seed)))
                out = rng.uniform(-0.55, 0.45) + 1.1 * worn - 1.6 * corner * rng.random()
                if worn < -0.34 and rng.random() < 0.6: out -= step * 0.7
                if rng.random() < 0.025: out -= step * 0.9
                v = -w - out
                up = z + step * rng.uniform(0.93, 1.0)
                cube(at(u0 + 0.06, v), at(u1 - 0.06, v), at(u1 - 0.06, -w + deep), at(u0 + 0.06, -w + deep), z, up)
    o = kit.mesh(name, verts, faces, stone)
    kit.bevel(o, 0.22, 1, 40)
    # What is behind the blocks, should one see between them
    inner = pyramid(name + " core", p, stone, 1.9)
    o["fine only"] = inner["fine only"] = True
    return [o, inner]


def pyramid(name, p, mat, less=0.0, levels=14):
    """Plain faces, whose arrises are not quite straight"""
    x0, y0, z0, half, high, courses, cased, top = p
    verts, faces = [], []
    for r in range(levels + 1):
        z = top * r / levels
        w = half * (1 - z / high) - less
        w = max(w, 0.6)
        ring = []
        for side in range(4):
            c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
            for u in (-1, -0.5, 0, 0.5):
                # Corners are blunt
                a, v = u * w, -w
                if u == -1: a, v = a + 0.9, v + 0.9
                ring.append((a * c - v * s + x0, a * s + v * c + y0, z + z0))
        verts += ring
        if r: faces += [((r - 1) * 16 + i, (r - 1) * 16 + (i + 1) % 16, r * 16 + (i + 1) % 16, r * 16 + i) for i in range(16)]
    faces.append(tuple(levels * 16 + i for i in range(16)))
    return kit.mesh(name, verts, faces, mat)


def casing(p, mat):
    """Smooth stones that are left on Khafre's, with a torn lower edge that stands out over the courses below"""
    x0, y0, z0, half, high, courses, cased, top = p
    verts, faces = [], []
    n, rows = 26, 11
    for side in range(4):
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
        base = len(verts)
        for r in range(rows + 1):
            for i in range(n + 1):
                u = 2 * i / n - 1
                edge = high * (1 - cased) + 6.0 * noise.noise(Vector((u * 2.2 + side * 2, 3, 1))) + 3.0 * noise.noise(Vector((u * 9 + side * 9, 7, 1)))
                if abs(u) == 1: edge = high * (1 - cased) + 2.5
                z = edge + (top - edge) * (r / rows)
                w = half * (1 - z / high) + 1.2
                a, v = u * w, -w
                verts.append((a * c - v * s + x0, a * s + v * c + y0, z + z0))
                if r and i: faces.append((base + (r - 1) * (n + 1) + i - 1, base + (r - 1) * (n + 1) + i, base + r * (n + 1) + i, base + r * (n + 1) + i - 1))
    o = kit.mesh("casing", verts, faces, mat)
    with kit.edit(o) as b: bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.05)
    kit.thick(o, 2.2)
    d = o.modifiers.new("plain casing", "DECIMATE")
    d.ratio = 0.22
    kit.worn(o, 0.5, 2.5, 2, name="fine wear")
    return o


def land_at(x, y):
    """The plateau, a little higher to the back left; it runs out on all sides"""
    h = 2.2 + 1.6 * noise.noise(Vector((x * 0.011, y * 0.011, 2))) + 0.7 * noise.noise(Vector((x * 0.035, y * 0.035, 5)))
    for px, py, z, half, *_ in [KHUFU, KHAFRE, MENKAURE] + QUEENS:
        away = max(abs(x - px), abs(y - py)) - half - 8
        k = min(1, max(0, 1 - away / 38))
        h = h * (1 - k) + (z + 0.6) * k
    # The hollow in which the Sphinx lies
    d = math.hypot((x - SPHINX[0]) * 0.72 + (y - SPHINX[1]) * 0.42, ((y - SPHINX[1]) * 0.72 - (x - SPHINX[0]) * 0.42) * 1.5)
    return h - 2.2 * min(1, max(0, (74 - d) / 14))


SPHINX = (60, -142)


def build():
    def quarry(n, c, r):
        """Rows of slightly different stone, darker where the desert has polished it"""
        row = n.noise(0.16, 3, (0.12, 0.12, 3.0))
        c = n.mix(n.times(n.ramp(row, 0.40, 0.62), 0.5), c, linear("#A78661"))
        return n.mix(n.times(n.ramp(n.noise(0.022, 4), 0.50, 0.66), 0.35), c, linear("#CBAE84")), r
    stone = matter.material("limestone", linear("#B5936A"), 0.92, tones=[linear("#A38158"), linear("#C4A57C")], dirt=linear("#6B4F34"), hollow=0.85, reach=3.4, worn=linear("#DCC093"), edge=0.45, grain=(0.20, 0.16), more=quarry)
    smooth = matter.material("casing of Tura stone", linear("#DCC8A4"), 0.7, tones=[linear("#CBB187"), linear("#E4D5B8")], dirt=linear("#8C7350"), hollow=0.6, reach=3.0, streaks=(linear("#B29A73"), 0.5), grain=(0.15, 0.08), blocks=(5.0, 2.6, 0.25, linear("#B9A27B"), 0.05))
    granite = matter.material("red granite", linear("#A66F57"), 0.75, tones=[linear("#8F5D49")], dirt=linear("#55362A"), hollow=0.7, reach=2.0, blocks=(5.0, 2.4, 0.3, linear("#6E4536"), 0.14), grain=(0.3, 0.15))

    def desert(n, c, r):
        """Sand that turns to dry grass towards the edge, before it is the land of the game"""
        x, y, _ = n.split(n.place())
        far = n.math("SQRT", n.plus(n.times(n.times(x, 1 / 276), n.times(x, 1 / 276)), n.times(n.times(y, 1 / 212), n.times(y, 1 / 212))))
        far = n.plus(far, n.times(n.math("SUBTRACT", n.noise(0.022, 5), 0.5), 0.55))
        c = n.mix(n.times(n.ramp(far, 0.66, 0.92), 0.95), c, n.mix(n.ramp(n.noise(0.09, 4), 0.4, 0.6), linear("#8C8A4C"), linear("#A79A60")))
        return n.mix(n.times(n.ramp(n.noise(0.035, 5, (1, 2.2, 1)), 0.55, 0.72), 0.5), c, linear("#B08E62")), r
    sand = matter.material("desert", linear("#BB9A6C"), 0.96, tones=[linear("#A98757"), linear("#C9AC7E")], dirt=linear("#87683F"), hollow=0.6, reach=5.0, grain=(0.12, 0.10), more=desert)
    wood, board = matter.timber(), matter.timber("boards", "#C29A66")
    mud = matter.material("ramp of rubble and clay", linear("#B08B5E"), 0.96, tones=[linear("#9C784E"), linear("#C09C6E")], dirt=linear("#654A2D"), hollow=0.6, reach=4.0, grain=(0.18, 0.2))

    out = []
    # When each pyramid has grown how high: Khufu's first, as it was. 999: done
    plan = {"khufu": (KHUFU, [52.0, 112.0, 999.0, 999.0], 0), "khafre": (KHAFRE, [0.0, 26.0, 88.0, 999.0], 1), "menkaure": (MENKAURE, [0.0, 0.0, 12.0, 40.0], 2)}
    for name, (p, rise, seed) in plan.items():
        plain = pyramid(name, p, stone)
        plain["plain only"] = True
        parts = blocks(name, p, stone, seed) + [plain]
        for o in parts:
            o["rise"] = [p[2] + h if h < 900 else h for h in rise]
            o["bends"] = 1
        if name == "khafre":
            cap = casing(p, smooth)
            cap["from"] = 4
            parts.append(cap)
        if name == "menkaure":
            # Sixteen courses of granite around its foot, and the breach of 1196 in its north side is left out: one looks from the south
            w = p[3] + 1.0
            foot = kit.mesh("granite foot", [(x * w * k + p[0], y * w * k + p[1], z + p[2]) for z, k in ((-1, 1), (13.0, 1 - 13.0 / p[4])) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], granite)
            kit.worn(foot, 1.4, 4.0, 5, "VORONOI", "fine joints")
            foot["from"] = 4
            parts.append(foot)
        out += parts
        # Until it is begun there is only the levelled rock, marked out with cord
        waits = sum(1 for h in rise if h == 0)
        if waits:
            pad = kit.box("levelled rock", (2 * p[3] + 6, 2 * p[3] + 6, 6.0), (p[0], p[1], p[2] - 4.0), stone, 0.5)
            kit.worn(pad, 1.2, 7.0, 5, "VORONOI", "fine joints")
            marks = [pad] + [kit.box("first course", (2 * p[3] * 0.96 if k % 2 == 0 else 7, 7 if k % 2 == 0 else 2 * p[3] * 0.96, 2.6), (p[0] + (0, 1, 0, -1)[k] * p[3] * 0.93, p[1] + (-1, 0, 1, 0)[k] * p[3] * 0.93, p[2] + 1.8), stone, 0.4) for k in range(4) if k != 0]
            for o in marks[1:]: kit.worn(o, 1.2, 5.0, 4, "VORONOI", "fine joints")
            out += kit.stage(marks, 1, waits)
        # What is not finished is a level floor with blocks on it, and a ramp leads up
        for stage, h in enumerate(rise, 1):
            if not 0 < h < 900: continue
            w = p[3] * (1 - h / p[4])
            works = [kit.box("working floor", (2 * w - 2, 2 * w - 2, 3.0), (p[0], p[1], p[2] + h - 3.2), stone)]
            kit.worn(works[0], 1.0, 7.0, 4, "VORONOI", "fine joints")
            rng = random.Random(stage * 7 + seed)
            for i in range(int(6 + w / 4)):
                a = rng.uniform(3.5, 6.5)
                b = kit.box("block", (a, a * 0.8, 3.6), (p[0] + rng.uniform(-0.8, 0.8) * w, p[1] + rng.uniform(-0.8, 0.8) * w, p[2] + h - 0.3), stone, 0.3, rng.uniform(0, 3))
                works.append(b)
            works += kit.crane("lever", (p[0] - w * 0.4, p[1] - w * 0.2, p[2] + h), 17, 12, wood, turn=rng.uniform(3, 6)) + kit.crane("lever", (p[0] + w * 0.5, p[1] - w * 0.55, p[2] + h), 17, 12, wood, turn=rng.uniform(3, 6))
            works += ramp(p, h, mud)
            out += kit.stage(works, stage, stage)
    for i, q in enumerate(QUEENS):
        plain = pyramid("queen", q, stone, levels=3)
        plain["plain only"] = True
        for o in blocks("queen", q, stone, 7 + i) + [plain]:
            o["from"] = 4 if i == 0 else 5
            o["bends"] = 1
            out.append(o)
    out += tombs(stone, smooth) + [sphinx(stone), temple(stone)] + [land(sand)] + palms(wood) + quarries(stone, wood)
    return out


def ramp(p, h, mud):
    """Straight up the south side, as it has been found at Meidum, and narrower the higher it gets"""
    x0, y0, z0, half, high, *_ = p
    w = half * (1 - h / high)
    length = min(95.0, 1.7 * h + 20)
    foot, top = y0 - half - length * 0.42, y0 - w + 2
    wide = max(9.0, 24 - h * 0.13)
    x = x0 + half * 0.12
    verts = []
    for y, z in ((foot, z0 - 1), (top, z0 + h)):
        lean = 0.32 * (z - z0 + 1)
        verts += [(x - wide / 2, y, z), (x + wide / 2, y, z), (x + wide / 2 + lean, y, z0 - 3), (x - wide / 2 - lean, y, z0 - 3)]
    o = kit.mesh("ramp", verts, [(0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7), (0, 3, 2, 1), (4, 5, 6, 7)], mud)
    with kit.edit(o) as b: bmesh.ops.recalc_face_normals(b, faces=b.faces)
    kit.worn(o, 1.6, 6.0, 5, "CLOUDS", "fine rubble")
    return [o]


def sphinx(stone):
    o = scans.load("sphinx", faces=130000)
    low, high = scans.bounds(o)
    plinth = low.z + (high.z - low.z) * 0.20
    scans.keep(o, lambda c: c.z > plinth)
    scans.largest(o, 0.05)
    low, high = scans.bounds(o)
    size = 36.0 / (high.z - low.z)
    neck = low.x + (high.x - low.x) * 0.57
    for v in o.data.vertices:
        # The body between shoulders and haunches longer than that of Tanis
        x = v.co.x - neck
        a, b = -(neck - low.x) * 0.62, 0.0
        x += 0.42 * min(0, max(x, a))
        v.co = Vector((x * size, (v.co.y - (low.y + high.y) / 2) * size * 0.95, (v.co.z - low.z) * size - 1.0))
    o.data.transform(Matrix.Translation((SPHINX[0] + 10, SPHINX[1] - 10, land_at(*SPHINX))) @ Matrix.Rotation(math.radians(-38), 4, "Z"))
    o.data.materials.clear()
    o.data.materials.append(stone)
    o["texels"], o["from"], o["bends"] = 2.0, 4, 1
    return scans.plain_share(o, 1900)


def temple(stone):
    """Court before its paws"""
    a = math.radians(-38)
    d = Vector((math.cos(a), math.sin(a), 0))
    at = Vector((*SPHINX, 0)) + d * 92
    outer = [(-15, -22), (15, -22), (15, 22), (-15, 22)]
    inner = [(-11, -18), (11, -18), (11, 18), (-11, 18)]
    o = kit.frame("temple", outer, inner, 9.0, (at.x, at.y, land_at(at.x, at.y) - 2.0), stone, 0.4)
    o.rotation_euler = (0, 0, a)
    kit.worn(o, 1.4, 4.0, 3, "VORONOI", "fine joints")
    o["from"] = 4
    return o


def tombs(stone, smooth):
    """Mastabas in streets, east and west of Khufu's"""
    out = []
    rng = random.Random(9)
    first = None
    for x0, y0, nx, ny in ((252, 30, 2, 7), (-60, 168, 4, 2)):
        for i in range(nx):
            for j in range(ny):
                if rng.random() < 0.12: continue
                x, y = x0 + i * 21, y0 + j * 15
                o = kit.box("tomb", (15, 8.5, rng.uniform(3.5, 5.5)), (x, y, land_at(x, y) - 0.5), stone, 0.3, taper=0.88)
                kit.worn(o, 0.8, 3.0, 3, "VORONOI", "fine joints")
                o["from"] = 3 if x > 0 else 4
                out.append(o)
    return out


def land(sand):
    nx, ny = 150, 120
    x0, x1, y0, y1 = -330, 330, -280, 250
    verts, faces = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
            # Ends in a wide curve, not in a rectangle
            edge = math.hypot(x / 312, (y + 14) / 252) + 0.05 * noise.noise(Vector((x * 0.012, y * 0.012, 8)))
            verts.append((x, y, land_at(x, y) + 0.8 - 16 * max(0, edge - 0.80) ** 1.3))
            if i < nx and j < ny: faces.append((j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i))
    o = kit.mesh("desert", verts, faces, sand, smooth=True)
    with kit.edit(o) as b: bmesh.ops.delete(b, geom=[f for f in b.faces if all(v.co.z < -1.0 for v in f.verts)], context="FACES")
    d = o.modifiers.new("plain desert", "DECIMATE")
    d.ratio = 0.06
    kit.worn(o, 2.0, 6.0, 2, name="fine dunes", simple=False)
    o["ground"], o["bends"], o["texels"] = 2.0, 1, 0.75
    return o


def palms(wood):
    """Date palms where the plateau ends"""
    rng = random.Random(21)
    leaf = matter.material("palm", linear("#6E8040"), 0.85, tones=[linear("#87914E"), linear("#55692F")], dirt=linear("#28331A"), hollow=0.8, reach=4.0, grain=(0.3, 0.2))
    out = []
    places = [(176 + rng.uniform(-16, 16), -186 + rng.uniform(-10, 10)) for _ in range(6)] + [(-70 + rng.uniform(-14, 14), -214 + rng.uniform(-7, 7)) for _ in range(5)] + [(252 + rng.uniform(-9, 9), -92 + rng.uniform(-18, 18)) for _ in range(5)] + [(-272 + rng.uniform(-8, 8), 10 + rng.uniform(-20, 20)) for _ in range(4)]
    for x, y in places:
        z, h = land_at(x, y), rng.uniform(13, 20)
        lean = Vector((rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 2.5), 0))
        top = Vector((x, y, z + h)) + lean
        out.append(kit.pipe("trunk", [(x, y, z - 1), tuple(Vector((x, y, z + h * 0.5)) + lean * 0.3), tuple(top)], 0.75, wood, 8, 3))
        verts, faces = [], []
        for k in range(9):
            a = k * math.tau / 9 + rng.uniform(-0.2, 0.2)
            d, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
            r, up = rng.uniform(7.5, 9.5), rng.uniform(1.0, 3.5)
            n = len(verts)
            for t, w in ((0, 0.4), (0.4, 1.7), (0.75, 1.5), (1, 0.2)):
                p = top + d * r * t + Vector((0, 0, up * math.sin(t * 2.2) - 5.0 * t * t))
                verts += [p - side * w - Vector((0, 0, w * 0.5)), p + Vector((0, 0, 0.15)), p + side * w - Vector((0, 0, w * 0.5))]
            for t in range(3):
                for q in (0, 1): faces.append((n + t * 3 + q, n + t * 3 + q + 1, n + t * 3 + q + 4, n + t * 3 + q + 3))
        crown = kit.mesh("crown", verts, faces, leaf, smooth=True)
        kit.thick(crown, 0.25, 0.0)
        d = crown.modifiers.new("plain crown", "DECIMATE")
        d.ratio = 0.45
        out.append(crown)
    return out


def quarries(stone, wood):
    """Blocks on their way from the quarry, before the pyramid that is being built"""
    out = []
    for stage, spots in ((1, ((60, -96), (176, -92))), (2, ((-6, -130), (150, -100))), (3, ((-30, -122), (-110, -140))), (4, ((-90, -120),))):
        parts = []
        for k, (x, y) in enumerate(spots): parts += kit.heap("blocks", (x, y, land_at(x, y) + 0.3), 7.5, stone, 12, stage * 5 + k) + kit.crane("lever", (x + 22, y + 5, land_at(x, y)), 20, 14, wood, turn=k + 2.0)
        out += kit.stage(parts, stage, stage)
    return out

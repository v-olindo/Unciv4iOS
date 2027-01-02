"""
What most ships have, each put on with one call: timbers, spars, ropes, shrouds with their ratlines, square sails, lateens, staysails, guns, people. A Build collects the pieces, bones
and ropes of one ship; shipyard.py takes them from there. Metres of the ship, bow towards -y, port is +x.
"""
import math
import random
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
import crew
import craft
import materials as M
import shipwright as S
from shipyard import Act, Piece, Ship, Swatch


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))


def spun(y, x=0.0, z=0.0, turn=0.0, size=1.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Scale(size, 4)


def between(points, y):
    """Straight from one (y, value) to the next"""
    points = sorted(points)
    if y <= points[0][0]: return points[0][1]
    for (a, p), (b, q) in zip(points, points[1:]):
        if y <= b: return p + (q - p) * (y - a) / (b - a)
    return points[-1][1]


def curve(points, n):
    """Evenly along a smooth curve through the points"""
    points = [Vector(p) for p in points]
    dense = []
    for i in range(len(points) - 1):
        a, b, c, d = points[max(0, i - 1)], points[i], points[i + 1], points[min(len(points) - 1, i + 2)]
        dense += [S._between(a, b, c, d, k / 12) for k in range(12)]
    dense.append(points[-1])
    far = [0.0]
    for p, q in zip(dense, dense[1:]): far.append(far[-1] + (q - p).length)
    out, k = [], 0
    for i in range(n + 1):
        want = far[-1] * i / n
        while k < len(far) - 2 and far[k + 1] < want: k += 1
        out.append(dense[k].lerp(dense[k + 1], (want - far[k]) / max(1e-9, far[k + 1] - far[k])))
    return out


def leaning(bone, low, high, rest='hull'):
    """Sways from the hips up"""
    def on(p):
        t = clamp((p.z - low) / (high - low))
        return {bone: t, rest: 1 - t}
    return on


def above(thing, z):
    """Without what the ship hides of somebody who sits or stands in it"""
    b = bmesh.new()
    b.from_mesh(thing.data)
    bmesh.ops.delete(b, geom=[f for f in b.faces if all(v.co.z < z for v in f.verts)], context='FACES')
    b.to_mesh(thing.data)
    b.free()
    return thing


def patch(rows, name, material=None, towards=None, seams=(), even=False):
    """A surface through rows of places, with 'atlas' in metres. [even]: as a band of one width, so that boards along it are straight on the picture"""
    b = bmesh.new()
    layer = b.loops.layers.uv.new('atlas')
    grid = [[b.verts.new(p) for p in row] for row in rows]
    far = [0.0]
    for p, q in zip(rows, rows[1:]): far.append(far[-1] + (Vector(q[len(q) // 2]) - Vector(p[len(p) // 2])).length)
    for i, (r, q) in enumerate(zip(grid, grid[1:])):
        across = [0.0]
        for a, c in zip(r, r[1:]): across.append(across[-1] + (c.co - a.co).length)
        if even:
            if not i: whole = across[-1]
            across = [whole * k / (len(r) - 1) for k in range(len(r))]
        for j in range(len(r) - 1):
            f = b.faces.new((r[j], r[j + 1], q[j + 1], q[j]))
            shift = 1000.0 * sum(1 for k in seams if i >= k)
            for l, (u, v) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))): l[layer].uv = (far[u] + shift, across[v])
    bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-5)
    b.normal_update()
    if towards and sum(f.normal.dot(Vector(towards)) * f.calc_area() for f in b.faces) < 0:
        for f in b.faces: f.normal_flip()
    return craft.from_bmesh(b, name, material)


def hanging(a, b, bone, rest='hull'):
    """Weights of a rope whose upper end, at [a], goes where [bone] goes: a sheet when its sail is drawn up"""
    a, b = Vector(a), Vector(b)
    def on(p):
        t = clamp(1 - (p - a).dot(b - a) / (b - a).length_squared)
        return {bone: t, rest: 1 - t}
    return on


def on_yard(sail, c):
    """Where the yard is nearest to a place"""
    a, b = sail.corners[:2]
    return a + (b - a) * ((c - a).dot(b - a) / (b - a).length_squared)


class Build:
    def __init__(self, oak=(0.20, 0.115, 0.06), pale=(0.50, 0.35, 0.19), rope=(0.30, 0.22, 0.13), tarred=(0.05, 0.042, 0.035)):
        self.pieces, self.bones = [], {'hull': (None, (0, 0, 0))}
        self.heavy = S.timber('oak', oak, 'long', change=0.15, weathered=0.2)
        self.light = S.timber('pine', pale, 'long', change=0.22, weathered=0.25)
        self.oak, self.pine = Swatch('oak', self.heavy, 'wood'), Swatch('pine', self.light, 'wood')
        def laid(material):
            return lambda x, y: [craft.rope([(dx, -x / 2 + x * i / 30, 0.0) for i in range(31)], 0.022, 'strand', material) for dx in [-y / 2 + y * k / 5 for k in range(6)]]
        hemp, tar = S.hemp('hemp', rope), S.hemp('tarred hemp', tarred, True)
        self.hemp, self.tarred = Swatch('hemp', hemp, 'rope', 2.0, 0.12, laid(hemp)), Swatch('tarred', tar, 'rope', 2.0, 0.12, laid(tar))
        self.dark = Swatch('dark', M.plain('the hold', (0.035, 0.028, 0.022), 0.9), 'wood', 1, 1)
        self.paint = Swatch('paint', M.plain('painted band', (0.80, 0.80, 0.80), 0.6, bumps=8, deep=0.006), 'paint', 2.4, 0.5)
        self.ropes, self.stays, self.far_ropes = [], [], []
        self.thin = {False: [], True: []}  # as thick as they were, for pictures
        self.groups = {}  # bone: sails on it

    def add(self, *a, **k):
        self.pieces.append(Piece(*a, **k))
        return self.pieces[-1]

    def swatch(self, name, color, made_of='paint', rough=0.5, metal=False, **how):
        look = M.metal(name, color, rough, patina=tuple(c * 0.7 for c in color)) if metal else M.plain(name, color, rough, bumps=8, deep=0.006)
        return Swatch(name, look, made_of, 2.0, 0.4, **how)

    # --- Timbers and spars

    def timber(self, name, points, wide, deep, up=(0, 0, 1), swatch=None, low=None, far=None, mirror=False, taper=1.0, **k):
        """Squared, along a smooth curve. [low], [far]: into how many pieces it is cut on the phone; [far]: None to leave it out"""
        n = low or max(1, len(points) - 1)
        smooth = len(points) > 2
        ups = up if not callable(up) else None
        def at(m): return curve(points, m) if smooth else [Vector(points[0]).lerp(Vector(points[-1]), i / m) for i in range(m + 1)]
        def made(m, name_, kw, kd):
            p = at(m)
            return S.beam(p, name_, None, wide * kw, deep * kd, [up(q) for q in p] if callable(up) else up, taper=taper, tall=False)
        piece = self.add(name, made(n, name + ' low', 1, 1), None, swatch=swatch or self.oak, far=[made(far, name + ' far', 1.3, 1.3)] if far else None, mirror=mirror, **k)
        fine = at(n * 5 if smooth else 1)
        piece.show = [S.beam(fine, name, piece.swatch.material, wide, deep, [up(q) for q in fine] if callable(up) else up, taper=taper, ease=min(0.03, wide * 0.15, deep * 0.15))]  # for pictures only
        return piece

    def spar(self, name, a, b, radii, swatch=None, sides=7, far=True, on='hull', rings=1):
        low = S.spar(a, b, radii, name + ' low', None, sides, rings)
        fat = [S.spar(a, b, [max(r, 0.10) * 1.35 for r in (radii[0], radii[-1])], name + ' far', None, 4)] if far else None
        piece = self.add(name, low, None, swatch=swatch or self.pine, far=fat, on=on)
        piece.show = [S.spar(a, b, radii, name, piece.swatch.material, 20, max(3, rings))]
        return piece

    # --- Ropes: none thinner than about a pixel where one is as close as one can be

    def rope(self, a, b, r=0.055, sag=0.02, n=4, tarred=False, far=False, hangs=None):
        """[hangs]: the bone that its first end is on, if that is not the hull"""
        if hangs:
            piece = self.add('sheet of ' + hangs, S.line(S.sagging(a, b, sag, n if sag else 1), r, 'sheet low'), None, 'rope', on=hanging(a, b, hangs), swatch=self.hemp, sharp=0)
            piece.show = [S.line(S.sagging(a, b, sag, 14), r * 0.45, 'sheet', self.hemp.material, sides=8)]
            return
        (self.stays if tarred else self.ropes).append(S.line(S.sagging(a, b, sag, n if sag else 1), r, 'rope'))
        self.thin[tarred].append(S.line(S.sagging(a, b, sag, 14 if sag else 1), r * 0.45, 'rope', (self.tarred if tarred else self.hemp).material, sides=8))
        if far: self.far_ropes.append(S.line([a, b], r * 1.7, 'rope far'))

    def shrouds(self, foot, head, count, r=0.055, ratlines=None, mirror=True, rise=0.0, sides=None):
        """From a channel, [foot]: (first, last) places, to the mast [head]. [ratlines]: metres between them. [sides]: 1 to port, -1 to starboard, both if nothing is said"""
        a, b, head = Vector(foot[0]), Vector(foot[1]), Vector(head)
        feet = [a.lerp(b, i / max(1, count - 1)) for i in range(count)]
        heads = [head + Vector((0.10, 0, -0.06 * i)) for i in range(count)]
        for side in sides or ((1, -1) if mirror else (1,)):
            f = Matrix.Scale(-1, 4, (1, 0, 0)) if side < 0 else Matrix.Identity(4)
            for p, q in zip(feet, heads): 
                self.stays.append(S.line([f @ p, f @ q], r, 'shroud'))
                self.thin[True].append(S.line([f @ p, f @ q], r * 0.5, 'shroud', self.tarred.material, sides=8))
            if ratlines:
                n = int((head - feet[0]).length / ratlines)
                for k in range(1, n - 1):
                    t = k / n
                    across = [f @ p.lerp(q, t) for p, q in ((feet[0], heads[0]), (feet[-1], heads[-1]))]
                    self.stays.append(S.line(across, r * 0.62, 'ratline'))
                    self.thin[True].append(S.line(across, r * 0.25, 'ratline', self.tarred.material, sides=6))

    def rigging(self):
        for name, ropes, swatch in (('running rigging', self.ropes, self.hemp), ('standing rigging', self.stays, self.tarred)):
            if not ropes: continue
            self.add(name, craft.join(ropes, name), None, 'rope', swatch=swatch, sharp=0)
            thin = self.thin[swatch is self.tarred]
            if thin: self.pieces[-1].show = [craft.join(thin, name + ' thin')]
        if self.far_ropes: self.pieces[-1].far = [craft.join(self.far_ropes, 'rigging far')]

    # --- Sails. Those of one mast hang on one bone: each place moves as far as its cloth does, measured against the one that moves most

    def _hang(self, name, bone, sail, far_cells, team, larger, sail_far=True, furls=True):
        """[furls]: it can be drawn up to its yard, which needs a bone there, see ShipGait.kt. Only for a sail that has its own."""
        group = self.groups.setdefault(bone, [])
        group.append(sail)
        def on(p):
            most = max(s.most for s in group)
            t = round(sail.give(p) * sail.most / most * 15) / 15
            return {bone: t, (yard if furls else 'hull'): 1 - t}
        c = sum(sail.corners, Vector()) / 4
        self.bones.setdefault(bone, ('hull', tuple(c)))
        yard = bone.replace('belly', 'yard')
        if furls: self.bones[yard] = ('hull', tuple(on_yard(sail, c)))
        made = self.add(name, sail.low, [sail.cut], 'canvas', on=on, team=team, far=[sail._mesh(far_cells, name + ' far')] if sail_far else None, larger=larger, both=True, sharp=0, reach=0.15 + 0.06 * max((p - q).length for p in sail.corners for q in sail.corners))
        made.show = [sail.tall]  # what it is baked from goes on over its edges
        return sail

    def emblem(self, name, sail, shapes, simple=None):
        """
        Painted on the sail called [name]: cut out of its own cloth, so that it follows every fold. [shapes]: (corners of a convex shape, team), x towards the sail's second corner, z up, in
        metres on the flat sail from its middle; later ones lie over earlier ones. [simple]: the same for afar.
        """
        piece = next(p for p in self.pieces if p.name == name)
        a, b, c, d = sail.corners
        out = (b - a).cross(c - a).normalized()
        north = (Vector((0, 0, 1)) - out * out.z).normalized()
        east = out.cross(north)
        if east.dot(b - a) < 0: east = -east
        mid = (a + b + c + d) / 4
        def cut(thing, shapes_):
            # Cuts leave slivers, whose corners would look anywhere. So every corner looks where the whole sail did before.
            thing.data.calc_loop_triangles()
            spots, looks, tris = [v.co.copy() for v in thing.data.vertices], [v.normal.copy() for v in thing.data.vertices], [tuple(t.vertices) for t in thing.data.loop_triangles]
            whole = BVHTree.FromPolygons(spots, tris)
            bm = bmesh.new()
            bm.from_mesh(thing.data)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            flat = lambda p: ((p - mid).dot(east), (p - mid).dot(north))
            def near(f, box):
                q = [flat(v.co) for v in f.verts]
                return min(x for x, _ in q) < box[1] and max(x for x, _ in q) > box[0] and min(z for _, z in q) < box[3] and max(z for _, z in q) > box[2]
            for corners, _ in shapes_:
                box = (min(x for x, _ in corners), max(x for x, _ in corners), min(z for _, z in corners), max(z for _, z in corners))
                for (x0, z0), (x1, z1) in zip(corners, corners[1:] + corners[:1]):
                    faces = [f for f in bm.faces if near(f, box)]
                    geom = list({*faces, *(e for f in faces for e in f.edges), *(v for f in faces for v in f.verts)})
                    along = east * (x1 - x0) + north * (z1 - z0)
                    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=mid + east * x0 + north * z0, plane_no=along.cross(out).normalized(), dist=0.01)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.07)
            mark = bm.faces.layers.float.get('team') or bm.faces.layers.float.new('team')
            for f in bm.faces:
                x, z = flat(f.calc_center_median())
                f[mark] = 1.0
                for corners, t in shapes_:
                    turns = [(q[0] - p[0]) * (z - p[1]) - (q[1] - p[1]) * (x - p[0]) for p, q in zip(corners, corners[1:] + corners[:1])]
                    if all(k >= 0 for k in turns) or all(k <= 0 for k in turns): f[mark] = t
            look = bm.verts.layers.float_vector.get('look') or bm.verts.layers.float_vector.new('look')
            for v in bm.verts:
                at, _, i, _ = whole.find_nearest(v.co)
                t = tris[i]
                v[look] = barycentric_transform(at, *(spots[k] for k in t), *(looks[k] for k in t)).normalized()
            bm.to_mesh(thing.data)
            bm.free()
        # Baked onto the cloth as it was before, as slivers make dents
        piece.plain = piece.low.copy()
        piece.plain.data = piece.low.data.copy()
        bpy.context.scene.collection.objects.link(piece.plain)
        cut(piece.low, shapes)
        for thing in piece.far or []: cut(thing, simple or shapes)

    def slack(self, full=0.0):
        """{bone: shift} with sails that are [full], 1 blown out, 0 asleep"""
        out = {}
        for bone, sails in self.groups.items():
            way = sum((s.way * s.most for s in sails), Vector()) / len(sails)
            most = max(s.most for s in sails)
            out[bone] = tuple(-way.normalized() * most * (1 - full))
        return out

    def square(self, name, bone, y, z, head, foot, deep, material, x=0.0, brace=0.0, ahead=0.30, r=0.10, low=(8, 6), far=(4, 2), full=0.10, team=1.0, larger=0.8, wind=(0, -1, 0.10), yard=None, arms=1.06, back=0.25, furls=True):
        """On a yard at height [z] before a mast at [y]. [brace]: degrees the yard is turned, starboard arm forward. Returns (sail, its yard's ends)"""
        turn = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(brace), 4, 'Z')
        def at(px, py, pz): return turn @ Vector((px, py - ahead, pz))
        corners = (at(head / 2, 0, z), at(-head / 2, 0, z), at(-foot / 2, -back, z - deep), at(foot / 2, -back, z - deep))
        w = (turn.to_3x3() @ Vector(wind)).normalized()
        sail = S.Sail(name, corners, w, full, low=low, material=material)
        self._hang(name, bone, sail, far, team, larger, furls=furls)
        ends = at(head / 2 * arms, 0.0, z + 0.12), at(-head / 2 * arms, 0.0, z + 0.12)
        middle = at(0, 0.0, z + 0.12)
        self.add(name + "'s yard", craft.join([S.spar(ends[0], middle, (r * 0.55, r), 'yard', None, 5), S.spar(middle, ends[1], (r, r * 0.55), 'yard', None, 5)], name + ' yard low'), None, swatch=yard or self.pine,
                 far=[S.spar(ends[0], ends[1], (max(0.13, r * 1.2),) * 2, 'yard far', None, 3)])
        return sail, ends

    def lateen(self, name, bone, low_end, peak, clew, material, r=0.12, low=(9, 6), far=(5, 2), full=0.09, team=1.0, larger=0.9, wind=(-1, -0.35, 0.05), tack=0.7, yard=None, mast=None):
        """Triangular on a long yard from [low_end], which is forward and down, to its [peak]; [clew]: where its sheet is"""
        a, b, c = Vector(low_end), Vector(peak), Vector(clew)
        way = (b - a).normalized()
        d = a + Vector((0, 0.15, -tack))
        sail = S.Sail(name, (a + way * 0.3, b - way * 0.4, c, d), wind, full, low=low, material=material, calm=4)
        self._hang(name, bone, sail, far, team, larger)
        bow = (b - a).length * 0.02
        pts = [a.lerp(b, i / 4) + Vector((0, 0, bow * 4 * (i / 4) * (1 - i / 4))) - sail.wind * 0.12 for i in range(5)]
        radii = (r * 0.6, r, r, r * 0.75, r * 0.4)
        self.add(name + "'s yard", craft.join([S.spar(p, q, (radii[i], radii[i + 1]), 'yard', None, 5) for i, (p, q) in enumerate(zip(pts, pts[1:]))], name + ' yard low'), None, swatch=yard or self.pine,
                 far=[S.spar(pts[0], pts[-1], (max(0.14, r * 1.3), 0.09), 'yard far', None, 3)])
        return sail, (pts[0], pts[-1])

    def staysail(self, name, bone, foot_of_stay, top_of_stay, clew, material, low=(7, 4), far=(3, 1), full=0.07, team=1.0, larger=0.9, wind=(-1, -0.2, 0)):
        """A jib on its stay"""
        a, b, c = Vector(foot_of_stay), Vector(top_of_stay), Vector(clew)
        way = (b - a).normalized()
        sail = S.Sail(name, (a + way * 0.5, b - way * 0.3, c, a + way * 0.35 + (c - a).normalized() * 0.5), wind, full, low=low, material=material, held=('head',))
        self._hang(name, bone, sail, far, team, larger, furls=False)
        return sail

    def fore_and_aft(self, name, bone, throat, peak, clew, tack, material, low=(5, 6), far=(2, 2), full=0.08, team=1.0, larger=0.9, wind=(-1, -0.2, 0)):
        """Spanker: luff to the mast, head to a gaff"""
        sail = S.Sail(name, (throat, peak, clew, tack), wind, full, held=('head', 'luff'), low=low, material=material)
        return self._hang(name, bone, sail, far, team, larger, furls=False)

    # --- People

    def people(self, kind, pose, places, people='south', build='lean', seed=1, triangles=300, far=0.18, larger=1.1, height=1.9, bone='sway', made='wool', dress=None, how=None, cut=None, every=1, hair=(0.05, 0.035, 0.025), size=1.0, rest='hull', holds=None):
        """[places]: (y, x, z, turn). All of them are the same figure, so turn them differently"""
        self.bones.setdefault(bone, ('hull', (0, 0, 3.5)))
        tall, low = crew.figure(kind, pose, people=people, build=build, seed=seed, triangles=triangles, dress=dress, how=how, hair=hair)
        if cut: low = above(low, cut)
        spots = []
        for y, x, z, turn in places:
            at, on = spun(y, x, z, turn, size), leaning(bone, z + (0.5 if pose in ('rowing', 'sitting') else 0), z + height, rest)
            spots.append((at, crew.holding(at, pose, how, on, holds) if holds else on))
        piece = self.add(f'{kind} {pose} {seed}', low, [tall], made, places=spots,
                        larger=larger, far=far, every=every, sharp=0)
        piece.pose = (pose, how or {}, size)  # for shipcheck.py
        return piece

    def haul(self, kind, places, lead, r=0.045, low=0.0, bone='sway', **k):
        """Men one behind the other on one rope, which comes along [lead] and runs through all their hands; the first of [places] is the nearest to it. Its end lies on the deck behind the last one."""
        how = dict(low=low, aside=0.30)
        men = self.people(kind, 'hauling', places, bone=bone, how=how, **k)
        line, near = [Vector(p) for p in lead], []
        for at, on in men.places:
            hands = crew.grips('hauling', how)
            for side in 'LR':
                line.append(at @ hands[side])
                near.append((line[-1], on))
        last = men.places[-1][0]
        line += [last @ Vector((-0.44, 0.45, 0.55)), last @ Vector((-0.40, 0.85, 0.06)), last @ Vector((-0.1, 1.3, 0.05))]
        def on(p):
            spot, his = min(near, key=lambda e: (e[0] - p).length_squared)
            t = clamp(1.6 - (spot - p).length / 0.9)
            w = {b: v * t for b, v in his(spot).items()}
            w['hull'] = w.get('hull', 0) + 1 - t
            return w
        # In pieces of no more than a metre near the men, so that it can give way with them
        full = [line[0]]
        for a, b in zip(line, line[1:]):
            n = max(1, min(4, round((b - a).length / 1.2)))
            full += [a.lerp(b, i / n) for i in range(1, n + 1)]
        self.add('hauled rope', S.line(full, r, 'hauled rope'), None, 'rope', on=on, swatch=self.hemp, sharp=0)
        return men

    def climb(self, kind, feet, head, t, seed, aside=0.0, **k):
        """Up the shrouds between two of them, [feet] on the channel, that meet at [head]; [t]: how far up, chosen so that the two are as far apart as his hands; [aside]: to his left, as the ropes do not quite meet"""
        a, b, head = (Vector(p) for p in (*feet, head))
        p, up = ((a + b) / 2).lerp(head, t), (head - (a + b) / 2).normalized()
        inward = Vector((-1 if p.x > 0 else 1, 0, 0))
        ahead = up.cross(b - a).normalized()
        if ahead.dot(inward) < 0: ahead = -ahead
        beside = (-ahead).cross(up)
        at = Matrix((beside, -ahead, up)).transposed().to_4x4()
        at.translation = p - ahead * 0.565 + beside * aside
        men = self.people(kind, 'climbing', [(0, 0, 0, 0)], seed=seed, **k)
        men.places = [(at, 'hull')]
        return men


def spot_on(place, *points):
    """Where [points] of the ship are for somebody at [place] (y, x, z, turn): for how=dict(at=...)"""
    inside = spun(*place).inverted()
    return [(round(q.x, 3), round(q.z, 3), round(-q.y, 3)) for q in (inside @ Vector(p) for p in points)]


def rest(**bones): return bones

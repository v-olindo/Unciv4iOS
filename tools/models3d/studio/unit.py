"""
From the scenes of a unit file (warrior.py) to a model of the game. Each person of the group in a process of its own:
  blender/bin/python studio/unit.py warrior 0|1|2     models, bakes, keeps <work>/warrior0.blend and .npz
  blender/bin/python studio/unit.py warrior join      actions, one model and its two pictures, and blend/warrior.blend to open and change
  blender/bin/python studio/unit.py warrior edited    the same with the actions as they now are in that file
The work folder is $STUDIO_WORK or studio/work.
"""
import copy
import importlib
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import bmesh
import numpy as np
from mathutils import Vector
import craft
import human
import maps
import rig as rigging

DRAFT = bool(os.environ.get('STUDIO_DRAFT'))  # no pictures: for clash.py and layers.py
WORK = os.environ.get('STUDIO_WORK') or os.path.join(HERE, 'work')
BLENDS = os.path.join(HERE, 'blend')
SIDE = int(os.environ.get('STUDIO_SIDE', 640))  # pixels of one person's part of the atlas
FAR = 1380  # triangles of one person, seen from afar
PICTURED = not os.environ.get('STUDIO_PLAIN')  # or colours in the corners, without pictures
SWATCH_LARGER = 2.6
PICTURE, RELIEF = 512, 384  # pixels of one person's part in the game: of the colours, and of normals, hollows and gloss. A unit may name others, and a SIDE and FAR of its own


class Piece:
    """A part of the low mesh: [tall] is baked onto [low], [made_of] says of what, [on]: a bone, a function from place to weights, or None to follow the body"""
    def __init__(self, low, tall, made_of, on=None, team=1.0, far=True, alone=False, reach=0.022, hair=None, away=None, small=1.0, calm=False, margin=0.022, copies=None):
        self.copies = copies  # [(matrix, bone)]: where else it stands, all with one place on the pictures. It is then gone from where it was made
        self.margin = margin  # how far inside its edge what it covers is gone for good
        self.moves = low.name.startswith(('low skirt', 'low kilt', 'low apron')) or getattr(on, 'hangs', False)  # legs go their own way beneath
        self.legs = False  # trousers and hose, which do as legs do
        self.narrow = False  # straps: nothing beneath one is hidden for good
        self.arm = False  # sleeves and what is worn on them: they hide nothing of the trunk, as arms are lifted from it
        self.on_arm = lambda c: False  # but for the places of a trunk's piece that lie on the arm, as the head of a sleeve
        self.sides = False  # has sides along which arms hang: those hide nothing of a sleeve either
        self.calm = calm  # unwrapped as if its folds were ironed, so that it stays in few pieces
        self.small = small  # of its place on the picture
        self.away = away  # a simpler one made for afar, with its own 'team', where thinning would lose what matters
        self.low, self.tall, self.made_of, self.on, self.team, self.far, self.alone, self.reach, self.hair = low, tall, made_of, on, team, far, alone, reach, hair  # [hair]: the material of the swatch it lies on


def finished(name, k, draft=False):
    """The file of a finished person; with [draft] the newer one of that and a draft without pictures"""
    files = [f'{WORK}/{name}{k}.npz'] + [f'{WORK}/{name}{k}-draft.npz'] * draft
    return max((f for f in files if os.path.exists(f)), key=os.path.getmtime)


def load(name):
    """The module of a unit, with the bones only it has"""
    unit = importlib.import_module(name)
    if hasattr(unit, 'RIGID'):
        import machine
        machine.use(unit.RIGID, getattr(unit, 'REACHING', {}))
    if getattr(unit, 'RIDES', False):
        import mounted
        mounted.use()
    rigging.extend(getattr(unit, 'BONES', {}))
    return unit


def beneath(pieces, room=0.007):
    """
    Thinned out, two layers that lie close come through each other between their corners, and more so when somebody bends. Wherever one is hidden by another it gives way inwards, so that
    there is [room] between them. Which of two is the upper one: the one that lies over the other at more places.
    """
    able = [not p.alone and not p.low.name.startswith('low eyes') for p in pieces]
    trees = [craft.tree_of(p.low) if ok else None for p, ok in zip(pieces, able)]
    above = {}
    for i, p in enumerate(pieces):
        if not able[i]: continue
        for v in p.low.data.vertices:
            n = v.normal
            for j, tree in enumerate(trees):
                if tree is None or j == i or pieces[j].arm and not p.arm and not p.on_arm(v.co): continue
                hit = tree.ray_cast(v.co - n * 0.010, n, 0.045)
                if hit[0] is not None and p.arm and pieces[j].sides and not pieces[j].on_arm(hit[0]): continue
                if hit[0] is not None and hit[1].dot(n) > 0.2: above.setdefault((i, j), []).append((v.index, hit[3] - 0.010))
    for i, p in enumerate(pieces):
        if not able[i]: continue
        push = {}
        for j in range(len(pieces)):
            mine = above.get((i, j), [])
            over, under = sum(d > 0.001 for _, d in mine), sum(d > 0.001 for _, d in above.get((j, i), []))
            clear = over / max(1, len(p.low.data.vertices)) > 3 * under / max(1, len(pieces[j].low.data.vertices))
            for v, d in mine:
                if d > 0.0 or clear: push[v] = max(push.get(v, 0), room - d)
        if not push: continue
        mesh = p.low.data
        normals = [v.normal.copy() for v in mesh.vertices]
        for v, far in push.items():
            if far > 0: mesh.vertices[v].co -= normals[v] * min(far, 0.014)


def covered(pieces):
    """
    What other things cover for good is taken out of the low meshes: it cannot be seen, and when somebody moves it would be the first to look through. A face is covered if it, and everything
    around it as far as the margin of what covers it, lies within 6 cm behind the inner side of something.
    """
    trees = [None if p.alone or p.low.name.startswith('low eyes') else craft.tree_of(p.low) for p in pieces]
    for i, p in enumerate(pieces):
        if p.alone: continue
        legs = p.made_of == 'skin' or p.legs
        gone = []
        b = bmesh.new()
        b.from_mesh(p.low.data)
        b.faces.ensure_lookup_table()
        def over(q, n):
            best = None
            for j, tree in enumerate(trees):
                if tree is None or j == i or pieces[j].narrow or pieces[j].moves and legs or pieces[j].arm and not p.arm and not p.on_arm(q): continue
                hit = tree.ray_cast(q + n * 0.0005, n, 0.06)
                if hit[0] is not None and p.arm and pieces[j].sides and not pieces[j].on_arm(hit[0]): continue
                if hit[0] is not None and hit[1].dot(n) > 0.15 and (best is None or hit[3] < best[1]): best = (j, hit[3])
            return best
        for f in b.faces:
            c, n = f.calc_center_median(), f.normal
            first = over(c, n)
            if not first: continue
            m = max(pieces[first[0]].margin, 0.045 if legs else 0.07 if p.low.name.startswith('low horse') else 0)  # one may look into sleeves and cuffs
            x = n.orthogonal().normalized()
            y = n.cross(x)
            if all(over(c + (x * u + y * v) * m, n) for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1), (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7), (-0.7, -0.7))) and all(over(c.lerp(v.co, 0.95), n) for v in f.verts): gone.append(f)
        if gone and len(gone) < len(b.faces):
            print('covered:', p.low.name, len(gone), 'of', len(b.faces))
            bmesh.ops.delete(b, geom=gone, context='FACES')
            b.to_mesh(p.low.data)
        b.free()


def _few(thing, most):
    """Many loose bits cannot be thinned any further than to the bits themselves: from afar the smallest of them are left out"""
    if maps.count(thing) <= most: return thing
    b = bmesh.new()
    b.from_mesh(thing.data)
    rest, bits = set(b.faces), []
    while rest:
        bit, open_ = [], [rest.pop()]
        while open_:
            f = open_.pop()
            bit.append(f)
            near = {g for v in f.verts for g in v.link_faces} & rest
            rest -= near
            open_ += near
        bits.append(bit)
    bits.sort(key=lambda bit: -sum(f.calc_area() for f in bit))
    left, gone = most, []
    for i, bit in enumerate(bits):
        left -= sum(len(f.verts) - 2 for f in bit)
        if i and left < 0: gone += bit
    bmesh.ops.delete(b, geom=gone, context='FACES')
    b.to_mesh(thing.data)
    b.free()
    return thing


def thin_each(thing, triangles, weight):
    """Every piece gets its share: more for larger ones, though not as much more as they are larger. Thinned as one, small and thin things would eat up the rest."""
    def size(faces): return sum(f.area for f in faces)
    faces = {}
    layer = thing.data.attributes['piece'].data
    for f in thing.data.polygons: faces.setdefault(layer[f.index].value, []).append(f)
    have = {i: sum(len(f.vertices) - 2 for f in fs) for i, fs in faces.items()}
    want = {i: size(fs) ** 0.62 * weight[i] for i, fs in faces.items()}
    share, left, open_ = {}, triangles, set(want)
    while open_:  # who needs fewer than their share leaves the rest to others
        per = left / sum(want[i] for i in open_)
        done = [i for i in open_ if want[i] * per >= have[i]]
        if not done:
            share.update({i: max(8, int(want[i] * per)) for i in open_})
            break
        for i in done:
            share[i] = have[i]
            left -= have[i]
            open_.discard(i)
    parts = []
    for i in faces:
        b = bmesh.new()
        b.from_mesh(thing.data)
        mine = b.faces.layers.int['piece']
        bmesh.ops.delete(b, geom=[f for f in b.faces if f[mine] != i], context='FACES')
        parts.append(_few(maps.thin(craft.from_bmesh(b, 'part'), share[i]), share[i] * 2))
    over = {i: (maps.count(p), share[i]) for i, p in zip(faces, parts) if maps.count(p) > share[i] * 1.15}
    if over: print('from afar more than their share:', over)
    whole = craft.join(parts, 'thinned')
    thing.data = whole.data
    bpy.data.objects.remove(whole)


def person(name, k):
    global SIDE
    unit = load(name)
    SIDE = getattr(unit, 'SIDE', SIDE)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body, full, parts = unit.build(k)
    os.makedirs(WORK, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=f'{WORK}/{name}{k}.blend', compress=True)
    rows = rigging.weights(body)
    pieces = unit.pieces(body, full, parts, k)
    tall_all = [t for things in parts.values() for t in things]

    beneath(pieces)
    covered(pieces)
    named = [type('P', (), dict(low=type('L', (), dict(name=p.low.name)), alone=p.alone)) for p in pieces]  # joining takes the meshes away
    # One mesh with an attribute that says which piece a face is of
    hairs = {}
    for look in dict.fromkeys(p.hair for p in pieces if p.hair):
        low, tall = maps.swatch(look, 'swatch ' + look.name, len(hairs) + 1, at=(len(hairs), 0, -5))
        hairs[look] = Piece(low, tall, 'fur', far=False, reach=0.045)
    drawn = pieces
    pieces = pieces + list(hairs.values())
    meshes, later = [], []
    for i, p in enumerate(pieces):
        if 'atlas' not in p.low.data.uv_layers: maps.unwrap(p.low, ironed=p.calm)
        for layer in [l.name for l in p.low.data.uv_layers if l.name != 'atlas']: p.low.data.uv_layers.remove(p.low.data.uv_layers[layer])
        a = p.low.data.attributes.new('piece', 'INT', 'FACE')
        a.data.foreach_set('value', [i] * len(p.low.data.polygons))
        t = p.low.data.attributes.get('team') or p.low.data.attributes.new('team', 'FLOAT', 'FACE')
        if callable(p.team): t.data.foreach_set('value', [p.team(f) for f in p.low.data.polygons])
        else: t.data.foreach_set('value', [p.team] * len(p.low.data.polygons))
        p.low.data.polygons.foreach_set('use_smooth', [True] * len(p.low.data.polygons))
        (later if p.hair else meshes).append(p.low)
    whole = craft.join(meshes, 'low')
    owner = np.array([d.value for d in whole.data.attributes['piece'].data])
    team = np.array([d.value for d in whole.data.attributes['team'].data])
    head, hands = (human.at(full, 'head'), [human.at(full, 'finger3-1.' + s) for s in 'RL']) if full else (Vector((0, 0, 99)), [Vector((0, 0, 99))])
    def larger(f):
        if f.center.z < -1: return SWATCH_LARGER
        if pieces[owner[f.index]].small != 1: return pieces[owner[f.index]].small
        if owner[f.index] == 0 and full: return 1.9 if f.center.z > head.z - 0.03 else 1.25 if min((f.center - h).length for h in hands) < 0.12 else 1.0
        return unit.LARGER.get(pieces[owner[f.index]].made_of, 1.0) if hasattr(unit, 'LARGER') else 1.0
    maps.pack(whole, larger)
    maps.widen(whole, SIDE)
    for look, swatch in hairs.items():
        i = pieces.index(swatch)
        face = next(f for f in whole.data.polygons if owner[f.index] == i)
        spot = {}
        for l in face.loop_indices:
            p = whole.data.vertices[whole.data.loops[l].vertex_index].co - face.center
            spot[p.x > 0, p.y > 0] = whole.data.uv_layers['atlas'].data[l].uv.copy()
        corner = spot[False, True]  # strands run towards -y
        for p in pieces:
            if p.hair is look: maps.onto_swatch(p.low, corner, spot[True, True] - corner, spot[False, False] - corner)
    whole = craft.join([whole, *later], 'low')
    owner = np.array([d.value for d in whole.data.attributes['piece'].data])
    team = np.array([d.value for d in whole.data.attributes['team'].data])

    pictures = maps.pictures(SIDE, f'{name}{k}')
    scene = bpy.context.scene
    scene.world = scene.world or bpy.data.worlds.new('sky')
    scene.world.light_settings.distance = 0.30
    whole.hide_render = True
    for i, p in enumerate(pieces):
        if p.hair or DRAFT: continue
        b = bmesh.new()
        b.from_mesh(whole.data)
        layer = b.faces.layers.int['piece']
        bmesh.ops.delete(b, geom=[f for f in b.faces if f[layer] != i], context='FACES')
        part = craft.from_bmesh(b, 'part')
        # What is carried throws no shade onto who carries it: it is elsewhere a moment later
        for t in tall_all: t.hide_render = t not in p.tall if p.alone else any(t in q.tall for q in pieces if q.alone)
        maps.bake(part, p.tall, pictures, p.reach)
        bpy.data.objects.remove(part)

    # The swatches have done their work
    swatched = maps.coverage(whole, SIDE)
    b = bmesh.new()
    b.from_mesh(whole.data)
    bmesh.ops.delete(b, geom=[f for f in b.faces if f[b.faces.layers.int['piece']] >= len(drawn)], context='FACES')
    pieces = drawn
    layer = b.faces.layers.int['piece']
    for i, p in enumerate(list(drawn)):
        if not p.copies: continue
        mine = [f for f in b.faces if f[layer] == i]
        for m, bone in p.copies:
            new = bmesh.ops.duplicate(b, geom=mine)['geom']
            bmesh.ops.transform(b, matrix=m, verts=[v for v in new if isinstance(v, bmesh.types.BMVert)])
            if bone != p.on:
                twin = copy.copy(p)
                twin.on = bone
                pieces = pieces + [twin]
                named.append(named[i])
                for f in new:
                    if isinstance(f, bmesh.types.BMFace): f[layer] = len(pieces) - 1
        bmesh.ops.delete(b, geom=mine, context='FACES')
    b.to_mesh(whole.data)
    b.free()
    owner = np.array([d.value for d in whole.data.attributes['piece'].data])
    team = np.array([d.value for d in whole.data.attributes['team'].data])

    # Weights: of the piece's bone, or as the body beneath
    mesh = whole.data
    piece_of = np.zeros(len(mesh.vertices), int)
    for f in mesh.polygons:
        for v in f.vertices: piece_of[v] = owner[f.index]
    near = maps.given_weights(whole, body, rows)
    sleeve = mesh.attributes['sleeve'].data if 'sleeve' in mesh.attributes else None
    for v in mesh.vertices:
        on = pieces[piece_of[v.index]].on
        if on: near[v.index] = {on: 1.0} if isinstance(on, str) else on(v.co, near[v.index], sleeve[v.index].value) if sleeve and getattr(on, 'sleeves', False) else on(v.co, near[v.index])
    near = [rigging.carried(w) for w in near]
    joints = {b: np.array(p) for b, p in rigging.joints(full).items()}
    grips = {s: [np.array(v) for v in unit.held(full, s)[1:]] if full else [np.array((0, 0, 1.0)), np.array((0, 1.0, 0))] for s in 'RL'}
    kinds = [pieces[i].made_of for i in owner]

    import export
    covered_ = maps.coverage(whole, SIDE)
    covered_ = np.where((covered_ < 0) & (swatched >= len(drawn)), swatched, covered_)
    known = maps.found(maps.pixels(pictures['colour']), covered_)
    print('pixels without anything:', int(((covered_ >= 0) & ~known).sum()), 'of', int((covered_ >= 0).sum()))
    colour, normal, hollow, rough = (maps.filled(maps.pixels(pictures[p]), known, covered_) for p in maps.PASSES)
    # Already encoded for the eye, which is what vertices take too (square roots of light)
    lit = colour * np.sqrt(0.30 + 0.70 * hollow[:, :, :1])

    def data(thing, kinds, team, weights, colors=None):
        m = thing.data
        m.calc_loop_triangles()
        return dict(places=np.array([v.co[:] for v in m.vertices]), normals=np.array([n.vector[:] for n in m.corner_normals]), triangles=np.array([t.vertices[:] for t in m.loop_triangles]),
                    loops=np.array([t.loops[:] for t in m.loop_triangles]), faces=np.array([t.polygon_index for t in m.loop_triangles]), kinds=np.array(kinds), team=np.array(team),
                    bones=np.array([[w.get(b, 0.0) for b in rigging.BONES] for w in weights]), uv=np.array([l.uv[:] for l in m.uv_layers['atlas'].data]), **({} if colors is None else {'colors': colors}))
    out = {'near_' + key: value for key, value in data(whole, kinds, team, near).items()}
    out.update(near_owner=owner, names=np.array([p.low.name if p.low.name else '' for p in named]), alone=np.array([p.alone for p in named]))

    if DRAFT:
        out.update(joints=np.array([joints[b] for b in rigging.BONES]), grips=np.array([[grips[s][0], grips[s][1]] for s in 'RL']))
        np.savez_compressed(f'{WORK}/{name}{k}-draft.npz', **out)
        print(name, k, 'draft', maps.count(whole))
        return

    # For afar: the same mesh thinned out, its colours taken from the pictures around the middle of each corner's faces
    away = whole.copy()
    away.data = whole.data.copy()
    bpy.context.collection.objects.link(away)
    b = bmesh.new()
    b.from_mesh(away.data)
    layer = b.faces.layers.int['piece']
    bmesh.ops.delete(b, geom=[f for f in b.faces if not pieces[f[layer]].far or pieces[f[layer]].away], context='FACES')
    b.to_mesh(away.data)
    b.free()
    simple = [(i, p.away) for i, p in enumerate(pieces) if p.away]
    thin_each(away, getattr(unit, 'FAR', FAR) - sum(maps.count(t) for _, t in simple), {i: 1.5 if p.made_of == 'skin' else 1.15 if p.alone else 1.0 for i, p in enumerate(pieces)})
    for i, t in simple:
        t.data.attributes.new('piece', 'INT', 'FACE').data.foreach_set('value', [i] * len(t.data.polygons))
        t.data.uv_layers.new(name='atlas')
        away = craft.join([away, t], 'low.away')
    owner2 = np.array([d.value for d in away.data.attributes['piece'].data])
    from mathutils.kdtree import KDTree
    kd = KDTree(len(mesh.vertices))
    for v in mesh.vertices: kd.insert(v.co, v.index)
    kd.balance()
    layer = mesh.uv_layers['atlas'].data
    total, seen = np.zeros((len(mesh.vertices), 3)), np.zeros(len(mesh.vertices))
    at_vertex = {}
    for f in mesh.polygons:
        uv = np.mean([layer[i].uv[:] for i in f.loop_indices], 0)
        x, y = np.clip((uv * SIDE).astype(int), 2, SIDE - 3)
        c = lit[y - 2:y + 3, x - 2:x + 3].reshape(-1, 3).mean(0)
        for v in f.vertices: at_vertex.setdefault(v, []).append(c)
    shades = {v: np.mean(c, 0) for v, c in at_vertex.items()}
    spots = np.array([v.co[:] for v in mesh.vertices])
    corner = np.zeros((len(away.data.loops), 3))
    for f in away.data.polygons:
        for i in f.loop_indices:
            co = away.data.vertices[away.data.loops[i].vertex_index].co
            mine = [(j, d) for _, j, d in kd.find_n(co, 24) if piece_of[j] == owner2[f.index] and j in shades][:8] or [(kd.find(co)[1], 0)]
            corner[i] = np.average([shades.get(j, (0.2, 0.15, 0.1)) for j, _ in mine], 0, [1 / (d + 0.01) for _, d in mine])
    low_weights, belongs = [], {v: owner2[f.index] for f in away.data.polygons for v in f.vertices}
    for v in away.data.vertices:
        w = {}
        # Of the same thing, or a stone would hang on the sling that it flies out of
        for _, j, d in [e for e in kd.find_n(v.co, 24) if piece_of[e[1]] == belongs.get(v.index, -1)][:3] or kd.find_n(v.co, 1):
            for bone, x in near[j].items(): w[bone] = w.get(bone, 0) + x / (d + 0.002)
        low_weights.append(w)
    out.update({'far_' + key: value for key, value in data(away, [pieces[i].made_of for i in owner2], [d.value for d in away.data.attributes['team'].data], low_weights, np.clip(corner, 0, 1)).items()})
    out.update(colour=colour, normal=normal, hollow=hollow, rough=rough[:, :, :1], joints=np.array([joints[b] for b in rigging.BONES]), grips=np.array([[grips[s][0], grips[s][1]] for s in 'RL']))
    np.savez_compressed(f'{WORK}/{name}{k}.npz', **out)
    for p in drawn:  # for proof.py
        for t in p.tall if p.copies else (): t['copies'] = [x for m, _ in p.copies for row in m for x in row]
    bpy.ops.wm.save_as_mainfile(filepath=f'{WORK}/{name}{k}-low.blend', compress=True)
    print(name, k, 'near', maps.count(whole), 'far', maps.count(away), {p.made_of + str(i): int(sum(1 for o in owner if o == i)) for i, p in enumerate(pieces)})


class _Mesh:
    """What export.rows_of needs of a mesh"""
    class Triangle:
        def __init__(self, loops, vertices, face): self.loops, self.vertices, self.polygon_index = loops, vertices, face
    class Normal:
        def __init__(self, v): self.vector = v
    def __init__(self, d, kind):
        self.corner_normals = [self.Normal(n) for n in d[kind + '_normals']]
        self.loop_triangles = [self.Triangle(*t) for t in zip(d[kind + '_loops'], d[kind + '_triangles'], d[kind + '_faces'])]
    def calc_loop_triangles(self): pass


def corner_colors(d):
    """The pictures, with their hollows, put into the corners of the near mesh: what each corner's triangles have around them"""
    lit = d['colour'] * np.sqrt(0.30 + 0.70 * d['hollow'][:, :, :1])
    side = lit.shape[0]
    out, count = np.zeros((len(d['near_uv']), 3)), np.zeros(len(d['near_uv']))
    for loops in d['near_loops']:
        uv = d['near_uv'][loops]
        middle = uv.mean(0)
        for i, at in zip(loops, uv):
            spots = np.clip(np.array([at + (middle - at) * k for k in (0.12, 0.35)]) * side, 1, side - 2).astype(int)
            for x, y in spots: out[i] += lit[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3).mean(0) / 2
            count[i] += 1
    # Corners at one place and on one side of an edge look alike
    vertex = np.zeros(len(out), int)
    vertex[d['near_loops']] = d['near_triangles']
    total, seen = np.zeros((len(d['near_places']), 3)), np.zeros(len(d['near_places']))
    np.add.at(total, vertex, out / np.maximum(count, 1)[:, None])
    np.add.at(seen, vertex, 1)
    return np.clip(total / np.maximum(seen, 1)[:, None], 0, 1)[vertex]


def open_file(name, armature, people, common):
    """<unit>.blend for people to open: the group as the game has it, with its pictures, on the armature with all actions. Hidden: all but the first. See README.md on what to do with it."""
    for o in list(bpy.data.objects):
        if o is not armature: bpy.data.objects.remove(o)
    for k, d in enumerate(people):
        mesh = bpy.data.meshes.new(f'{name} {k + 1}')
        w = d['near_bones'] / d['near_bones'].sum(1, keepdims=True)
        mesh.from_pydata((d['near_places'] + w @ (common - d['joints'])).tolist(), [], d['near_triangles'].tolist())
        mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
        mesh.uv_layers.new(name='atlas').data.foreach_set('uv', d['near_uv'][d['near_loops']].ravel().astype(np.float32))
        thing = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(thing)
        for i, b in enumerate(rigging.BONES):
            group = thing.vertex_groups.new(name=b)
            for v in np.flatnonzero(w[:, i] > 0.01): group.add((int(v),), float(w[v, i]), 'REPLACE')
        thing.modifiers.new('rig', 'ARMATURE').object = armature
        m = bpy.data.materials.new(mesh.name)
        m.use_nodes = True
        tree = m.node_tree
        shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
        shader.inputs['Roughness'].default_value = 0.65
        for key, space in (('colour', 'sRGB'), ('normal', 'Non-Color')):
            side = len(d[key])
            image = bpy.data.images.new(f'{mesh.name} {key}', side, side)
            image.colorspace_settings.name = space
            image.pixels.foreach_set(np.concatenate((d[key], np.ones((side, side, 1), np.float32)), 2).astype(np.float32).ravel())
            image.file_format = 'JPEG'
            image.pack()
            n = tree.nodes.new('ShaderNodeTexImage')
            n.image = image
            if key == 'colour': tree.links.new(n.outputs[0], shader.inputs['Base Color'])
            else:
                bump = tree.nodes.new('ShaderNodeNormalMap')
                tree.links.new(n.outputs[0], bump.inputs['Color'])
                tree.links.new(bump.outputs[0], shader.inputs['Normal'])
        mesh.materials.append(m)
        thing.hide_render = k > 0
        thing.hide_set(k > 0)
    armature.show_in_front = True
    armature.animation_data.action = bpy.data.actions['idle']
    if bpy.data.actions['idle'].slots: armature.animation_data.action_slot = bpy.data.actions['idle'].slots[0]
    bpy.context.scene.render.fps, bpy.context.scene.frame_end = 30, round(bpy.data.actions['idle']['seconds'] * 30)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    os.makedirs(BLENDS, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=f'{BLENDS}/{name}.blend', compress=True)


def parts_whole(d, bones, own):
    """Weights of the mesh for afar. They come from the nearest corners of the near one, and beside the muzzle these are of the barrel and of the flash, which waits under the ground until somebody fires:
    triangles half a man long hang between both. A part that is a thing of its own in the near mesh stays one: each of its loose bits belongs to it wholly or not at all."""
    w = d['far_bones'].copy()
    own = [bones.index(b) for b in own if b in bones]
    near, main = d['near_triangles'], d['near_bones'].argmax(1)
    own = [i for i in own if (main == i).any() and not ((main[near] == i).any(1) & ~(main[near] == i).all(1)).any()]
    if not own: return w
    bit, triangles = np.arange(len(w)), d['far_triangles']
    while True:  # every corner takes the lowest number of its triangles until nothing changes
        low = bit[triangles].min(1)
        new = bit.copy()
        for c in range(3): np.minimum.at(new, triangles[:, c], low)
        if (new == bit).all(): break
        bit = new
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    for one in np.unique(bit):
        mine = bit == one
        for i in own:
            share = w[mine, i].mean()
            if not 0 < share < 1: continue
            if share > 0.5: w[mine] = np.eye(len(bones))[i]
            else:
                rest = w[mine].copy()
                rest[:, i] = 0
                if (rest.sum(1) <= 0).any(): rest[rest.sum(1) <= 0] = rest.sum(0)  # corners that had nothing else move as the others of their bit
                w[mine] = rest / rest.sum(1, keepdims=True)
    return w


def join(name, edited=False):
    import export
    from PIL import Image
    unit = load(name)
    people = [np.load(f'{WORK}/{name}{k}.npz') for k in range(unit.COUNT)]
    bones = list(rigging.BONES)
    common = people[0]['joints']
    scale = getattr(unit, 'SCALE', 1.0)
    meshes = {'near': ([], []), 'far': ([], [])}
    for k, d in enumerate(people):
        for kind, (rows, order) in meshes.items():
            w = d[kind + '_bones'] if kind == 'near' else parts_whole(d, bones, getattr(unit, 'BONES', ()))
            places = (d[kind + '_places'] + (w / w.sum(1, keepdims=True)) @ (common - d['joints'])) * scale
            weights = [{b: x for b, x in zip(bones, row) if x > 0} for row in w]
            uv = (d['near_uv'] * (1 / len(people), 1) + (k / len(people), 0)) if kind == 'near' else None
            colors = d.get(kind + '_colors')
            if kind == 'near': colors, uv = corner_colors(d), uv if PICTURED else None
            r, o = export.rows_of(_Mesh(d, kind), places, d[kind + '_kinds'], d[kind + '_team'], weights, 1 << k if len(people) > 1 else 0, colors, uv)
            # Two who hold the same bow would share its corners, and then not lie one after the other in the file: see `stretches` in PackedModel.kt
            taken, moved = {row[:3] for row in rows}, {}
            for row in r:
                spot = row[:3]
                while spot in taken: spot = (spot[0] + 1, *spot[1:])
                moved[row[:3]] = spot
            r = [(*moved[row[:3]], *row[3:]) for row in r]
            order.extend(len(rows) + i for i in o)
            rows.extend(r)
    grips = {s: tuple(Vector(v) for v in people[0]['grips'][i]) for i, s in enumerate('RL')}
    if edited:
        # What somebody changed by hand in Blender counts, not what the script would make
        bpy.ops.wm.open_mainfile(filepath=f'{BLENDS}/{name}.blend')
        armature = bpy.data.objects['rig']
        rigging.action.poser = rigging.Poser(armature, grips)
        if hasattr(unit, 'rigged'): unit.rigged(rigging.action.poser, True)
        actions = {a.name: a for a in bpy.data.actions if 'seconds' in a}
    else:
        bpy.ops.wm.open_mainfile(filepath=f'{WORK}/{name}0.blend')
        full = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None)
        armature = rigging.build(full)
        rigging.action.poser = rigging.Poser(armature, grips)
        if hasattr(unit, 'rigged'): unit.rigged(rigging.action.poser, False)
        actions = unit.actions(armature)
        open_file(name, armature, people, common)
    clips = {n: rigging.sampled(armature, a) for n, a in sorted(actions.items())}
    clips = {n: [(second, {b: (q, tuple(c * scale for c in shift) if shift else None) for b, (q, shift) in row.items()}) for second, row in samples] for n, samples in clips.items()}
    head = export.skeleton({b: common[i] * scale for i, b in enumerate(bones)}, unit.SLOTS, clips, getattr(unit, 'BROADSIDE', False))
    path = export.write(unit.MODEL, head, meshes['far'], meshes['near'], PICTURED)
    export.same(unit.MODEL, unit.ALSO)
    colour = np.concatenate([d['colour'] for d in people], 1)[::-1]
    relief = np.concatenate([np.concatenate((d['normal'][:, :, :2], d['hollow'][:, :, :1], d['rough']), 2) for d in people], 1)[::-1]
    for picture, suffix, side in ((colour, '', getattr(unit, 'PICTURE', PICTURE)), (relief, '-relief', getattr(unit, 'RELIEF', RELIEF))):
        image = Image.fromarray((np.clip(picture, 0, 1) * 255 + 0.5).astype(np.uint8))
        image = image.resize((side * len(people), side), Image.LANCZOS)
        export.ktx(path[:-4] + suffix + '.ktx', image)
    for n in ('.u3d', '.ktx', '-relief.ktx'): print(unit.MODEL + n, os.path.getsize(path[:-4] + n) // 1024, 'KB')
    print({k: (len(o) // 3, len(r)) for k, (r, o) in meshes.items()}, 'triangles and corners;', len(head), 'bytes of bones and clips')


if __name__ == '__main__':
    if sys.argv[2] in ('join', 'edited'): join(sys.argv[1], sys.argv[2] == 'edited')
    else: person(sys.argv[1], int(sys.argv[2]))

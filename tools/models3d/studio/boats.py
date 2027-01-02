"""
Small craft. Metres of the real boat, the sea at 0, bow towards -y, port is +x.

Work Boats: fishermen of the ancient Mediterranean with a seine between two boats. The larger one after the boat of the 1st century found at Ginosar on the Sea of Galilee: 8.2 m long and 2.3 m
wide, a fine bow and a full round stern, narrow strakes, rowed by four or sailed; the smaller a skiff of 5 m. Sources: docs/ios-port/units/naval/Work-Boats.md.
"""
import math
import random
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import crew
import craft
import maps
import materials as M
import shipwright as S
from fittings import Build, above, between, clamp, curve, leaning, patch, spot_on, spun
from galleys import _flipped, oar, oarlock, stroke
from shipyard import Act, Ship


def moved(lines, x, y):
    """The same lines elsewhere: kept as they are, what is made from them is moved"""
    return Matrix.Translation((x, y, 0))


def mesh_of_net(name, color=(0.33, 0.235, 0.13)):
    """Knotted twine, so dense where it lies in heaps that only its pattern shows"""
    m, tree, shader = M._new(name, 0.95)
    if not tree: return m
    place = M._place(tree)
    brick = tree.nodes.new('ShaderNodeTexVoronoi')
    brick.feature = 'DISTANCE_TO_EDGE'
    brick.inputs['Scale'].default_value = 13
    tree.links.new(place, brick.inputs['Vector'])
    thread = M._ramp(tree, brick.outputs[0], (0.0, tuple(c * 1.5 for c in color)), (0.10, color), (0.30, tuple(c * 0.35 for c in color)))
    tree.links.new(thread, shader.inputs['Base Color'])
    M._bump(tree, shader, brick.outputs[0], 0.03, 0.8)
    return m


def heap(at, size, seed, name, material, low=90):
    """Something soft that was thrown down: (tall, low)"""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=1.0)
    for v in bm.verts:
        v.co.z = max(-0.15, v.co.z)
    t = craft.from_bmesh(bm, name, material)
    craft.lumps(t, 0.55, 0.6, seed, 4)
    t.data.transform(Matrix.Translation(at) @ Matrix.Diagonal((*size, 1)))
    l = maps.duplicate([t], name + ' low')
    l.data.materials.clear()
    for layer in [x.name for x in l.data.uv_layers]: l.data.uv_layers.remove(l.data.uv_layers[layer])
    maps.thin(l, low)
    return t, l


def work_boats():
    b = Build(oak=(0.23, 0.13, 0.065), pale=(0.50, 0.33, 0.17), rope=(0.42, 0.32, 0.18))
    thin = 0.42  # ropes: this is drawn much larger than a ship
    big = S.Lines([
        (4.15, [(0.03, -0.16, 0.95), (0.04, -0.06, 0.62), (0.045, 0.12, 0.34), (0.05, 0.40, 0.12), (0.055, 0.72, 0.02), (0.06, 1.10, 0.0)]),
        (3.75, [(0.04, -0.24), (0.20, -0.12), (0.42, 0.08), (0.60, 0.36), (0.68, 0.66), (0.70, 1.00)]),
        (2.9, [(0.05, -0.34), (0.40, -0.26), (0.72, -0.04), (0.92, 0.22), (1.00, 0.50), (1.02, 0.84)]),
        (0.9, [(0.05, -0.38), (0.56, -0.32), (0.92, -0.08), (1.08, 0.18), (1.14, 0.44), (1.15, 0.72)]),
        (-1.2, [(0.05, -0.37), (0.44, -0.30), (0.78, -0.06), (0.96, 0.20), (1.04, 0.47), (1.07, 0.76)]),
        (-3.0, [(0.04, -0.32), (0.18, -0.22), (0.36, 0.0), (0.52, 0.26), (0.62, 0.56), (0.68, 0.94)]),
        (-4.15, [(0.03, -0.22, -0.55), (0.035, -0.10, -0.35), (0.04, 0.10, -0.14), (0.045, 0.36, 0.0), (0.05, 0.72, 0.08), (0.055, 1.24, 0.20)])])
    wood = S.timber('planks of fishing boats', (0.36, 0.205, 0.10), sea=(0.050, 0.040, 0.034), wet=(-0.05, 0.26), change=0.36, weathered=0.35, pegs=0.35, salt=0.4)
    inner = S.timber('inside of fishing boats', (0.46, 0.30, 0.16), change=0.30, weathered=0.45)
    white = b.swatch('limewash', (0.78, 0.74, 0.64), 'paint', 0.7)

    def hull(name, lines, at, bone, al, ar, strakes, frames, band):
        place = [at]
        outside = S.planks(lines, name, wood, strakes=strakes, long=2.6, thick=0.022, fine=54, gap=0.007, side=1)
        b.add(name, S.grid(lines, name + ' low', al, ar), [outside], on=bone, places=place, far=[S.grid(lines, name + ' far', al // 2, ar // 2)], larger=1.1, reach=0.05)
        # The other side is not its mirror image in its place, so it is a piece of its own
        other = S.grid(lines, name + ' low', al, ar, side=-1)
        b.add(name + ' starboard', other, [S.planks(lines, name, wood, strakes=strakes, long=2.6, thick=0.022, fine=54, gap=0.007, side=-1, seed=5)], on=bone, places=place, far=[S.grid(lines, name + ' far', al // 2, ar // 2, side=-1)], larger=1.1, reach=0.05)
        ribs = []
        for i in range(frames):
            y = lines.ys[0] - 0.5 + (lines.ys[-1] - lines.ys[0] + 1.1) * i / (frames - 1)
            s = lines.s_of(y)
            for side in (1, -1): ribs.append(S.beam([lines.at(s, v, side, -0.05) for v in (0.05, 0.25, 0.45, 0.65, 0.82, 0.97)], 'rib', S.timber('ribs', (0.33, 0.20, 0.10), 'Y', change=0.25), 0.06, 0.07, (0, 1, 0)))
        for side in (1, -1):
            lining = S.grid(lines, 'lining', al, ar, off=-0.035, side=side)
            lining.data.flip_normals()
            skin = S.planks(lines, 'lining', inner, strakes=strakes, long=2.6, thick=0.01, fine=40, gap=0.0025, side=side, seed=9)
            skin.data.transform(Matrix.Translation((0, 0, 0.03)))
            b.add(f'{name} inside {side}', lining, [skin, *ribs], on=bone, places=place, far=[_flipped(S.grid(lines, 'lining far', al // 2, max(2, ar // 3), off=-0.035, side=side))], larger=0.9, reach=0.11)
        for side in (1, -1):
            rail = [lines.at(i / 20, 1.0, side, 0.0) + at.translation for i in range(21)]
            b.add(f'{name} gunwale', S.beam(rail[::2], 'gunwale', None, 0.085, 0.06, tall=False), None, on=bone, swatch=b.oak, far=[S.beam(rail[::5], 'gunwale far', None, 0.11, 0.09, tall=False)])
            rows, far_rows = [], []
            for i in range(17):
                s = clamp(0.115 + 0.873 * i / 16)
                rows.append([lines.at(s, v, side, 0.05) + at.translation for v in (0.80, 0.935)])
            b.add(f'{name} painted strake', patch(rows, 'strake', towards=(side, 0, 0)), None, 'paint', on=bone, team=band, swatch=b.paint, far=[patch(rows[::4], 'strake far', towards=(side, 0, 0))])
        return at

    # --- The larger boat
    here = Matrix.Translation((-1.5, -0.9, 0))
    hull('boat', big, here, 'hull', 20, 8, 15, 13, 0.5)
    o = here.translation
    def add(name, thing, bone='hull', swatch=None, at=here, **k):
        thing.data.transform(at)
        for t in k.get('far') or [] if isinstance(k.get('far'), list) else []: t.data.transform(at)
        return b.add(name, thing, k.pop('tall', None), on=bone, swatch=swatch, **k)
    add('stem', S.beam(curve([(0, -3.55, -0.30), (0, -4.0, 0.05), (0, -4.24, 0.60), (0, -4.42, 1.20), (0, -4.62, 1.56)], 6), 'stem', None, 0.09, 0.13, (0, 1, 0.01), tall=False), swatch=b.oak, far=1.0)
    add('sternpost', S.beam(curve([(0, 3.4, -0.25), (0, 3.9, 0.12), (0, 4.15, 0.66), (0, 4.24, 1.30)], 5), 'sternpost', None, 0.09, 0.13, (0, 1, 0.01), tall=False), swatch=b.oak, far=1.0)
    add('keel', S.beam([(0, 3.4, -0.30), (0, 0, -0.44), (0, -3.55, -0.34)], 'keel', None, 0.09, 0.10, tall=False), swatch=b.oak)
    for y, z in ((-2.55, 0.52), (-1.25, 0.44), (0.35, 0.42), (1.9, 0.48)):
        w = big.half(y, z) - 0.03
        add('thwart', S.box((0, y, z), (2 * w, 0.24, 0.045), 'thwart', tall=False), swatch=b.pine, far=1.0)
    add('bottom boards', S.sheet(lambda y: max(0.02, big.half(y, 0.12) - 0.02), lambda x, y: 0.12, 'boards', (3.9, -3.75), 9, 2), swatch=b.pine, far=1.0)
    # Small decks at both ends, on which one stands to steer and to cast
    for name, y0, y1, z in (('stern deck', 4.0, 2.75, lambda y: 0.80 + 0.10 * (y - 2.75)), ('bow deck', -3.0, -3.95, lambda y: 0.80 + 0.16 * (-3.0 - y))):
        add(name, S.sheet(lambda y: max(0.02, big.half(y, z(y)) - 0.03), lambda x, y: z(y), name, (max(y0, y1), min(y0, y1)), 4, 2), swatch=b.pine, far=1.0)
    # A mast that can be lifted out, and a small sail brailed up to let them work
    add('mast', S.spar((0, -1.25, -0.2), (0, -1.15, 4.7), (0.065, 0.06, 0.04), 'mast', None, 6), swatch=b.pine, far=[S.spar((0, -1.25, 0.2), (0, -1.15, 4.7), (0.07, 0.055), 'mast far', None, 4)])
    cloth = S.canvas('canvas of fishermen', (0.90, 0.83, 0.68), 0.42, 0.45)
    def striped(f):
        across = 8 if len(f.id_data.polygons) == 40 else 4
        k = f.index % across
        return 0.5 if k in ((2, 5) if across == 8 else (1,)) else 0.0 if across == 4 and k == 2 else 1.0
    sail, ends = b.square('sail', 'belly', -1.2 + o.y, 4.35, 2.9, 2.7, 1.9, cloth, x=o.x, brace=16, ahead=0.10, r=0.035, low=(8, 5), far=(4, 2), full=0.20, team=striped, larger=1.0, back=0.25)
    def rope(p, q, r=0.055 * thin, sag=0.03, n=4, **k): b.rope(p, q, r, sag, n, **k)
    top = o + Vector((0, -1.16, 4.62))
    rope(top, o + Vector((0, -4.5, 1.42)), sag=0.0)
    for s_ in (1, -1):
        rope(top, o + Vector((0.95 * s_, 1.5, 0.78)), sag=0.0)
        rope(ends[0 if s_ > 0 else 1], o + Vector((0.8 * s_, 2.6, 0.9)), sag=0.05)
        rope(sail.place(0 if s_ > 0 else 1, 1), o + Vector((0.95 * s_, 1.0, 0.75)), sag=0.06, hangs='yard')
        rope(top, ends[0 if s_ > 0 else 1], sag=0.0)

    # Oars: four, by two men; they trail while the net is hauled
    LONG = 3.43
    tall_oar, low_oar, simple = oar(long=LONG, blade=0.64, wide=0.15)
    places, handles = [], {}
    for y in (-2.0, 1.1):
        # As much of them inboard as leaves a hand's breadth between the two handles, with a fist on the end of each
        inboard = 1.0
        for _ in range(20): inboard = (big.half(y, 0.70) + 0.03 - 0.065) / math.cos(math.asin(0.96 / (LONG - inboard)))
        for side in (1, -1):
            at, on, (hx, hz), _ = oarlock(big.half(y, 0.70) + 0.03, 0.80, 0, 0.16, long=LONG, inboard=inboard, side=side)
            at = Matrix.Translation(o + Vector((0, y, 0))) @ at
            handles[y] = hz
            def on(p, hx=hx, tip=hx + LONG * math.cos(math.asin(0.96 / (LONG - inboard))), s_='L' if side > 0 else 'R'):
                t = round(clamp((abs(p.x - o.x) - hx) / (tip - hx)) * 15) / 15
                return {'blade' + s_: t, 'loom' + s_: 1 - t}
            places.append((at, on))
    b.add('oars', low_oar, [tall_oar], places=places, larger=1.0, reach=0.05, sharp=0, far=1.0)
    # One man at two oars, the handles of both before his chest
    hand = crew.grips('rowing', dict(pull=0.35))['L']
    for y, k in ((-2.0, dict(seed=71, dress=dict(bare=True, color=(0.66, 0.56, 0.40)))), (1.1, dict(seed=72, build='broad', dress=dict(color=(0.50, 0.20, 0.10), straw=False)))):
        hz = handles[y]
        b.people('fisher', 'rowing', [(y + hand.y + o.y, o.x, hz - 0.03 - hand.z, 180)], bone='loomR', triangles=520, larger=1.5, far=0.34, height=2.6, how=dict(pull=0.35), holds={'L': 'loomR', 'R': 'loomL'}, **k)
        b.add('thwart of the rower', S.box((o.x, y + hand.y + o.y, hz - 0.03 - hand.z + 0.38), (2 * big.half(y + hand.y, 0.5) - 0.08, 0.24, 0.05), 'thwart', tall=False), None, swatch=b.pine, far=1.0)
    helmsman = (2.99 + o.y, o.x - 0.05, 0.85, 0)
    b.people('fisher', 'steering', [helmsman], seed=73, bone='sway', triangles=620, larger=1.6, far=0.34, how=dict(side=-1, at=spot_on(helmsman, o + Vector((-0.333, 2.66, 1.806)), o + Vector((-0.274, 2.48, 1.949)))), holds={'L': 'steer', 'R': 'steer'}, dress=dict(color=(0.34, 0.36, 0.34)))
    helm = craft.join([S.spar((-0.235, 2.36, 2.045), (-0.95, 4.55, 0.30), (0.035, 0.035), 'loom', None, 5), S.beam([(-0.93, 4.5, 0.36), (-1.05, 4.80, 0.05), (-1.22, 5.15, -0.36)], 'blade', None, 0.24, 0.04, (1, 0, 0), tall=False)], 'steering oar')
    add('steering oar', helm, bone='steer', swatch=b.pine, far=1.0)
    b.bones['steer'] = ('hull', tuple(o + Vector((-0.6, 3.8, 1.1))))

    # Hauling the net over the quarter: one pulls, one shakes out the fish
    puller1 = b.people('fisher', 'hauling', [(2.45 + o.y, o.x + 0.46, 0.13, 62)], seed=74, build='soldier', bone='haul', holds={'L': 'haul', 'R': 'haul'}, triangles=620, larger=1.6, far=0.34, how=dict(low=0.45), dress=dict(bare=True, color=(0.24, 0.30, 0.42)))

    # --- The skiff on the other wing of the net
    small = S.Lines([
        (2.5, [(0.02, -0.08, 0.55), (0.03, 0.02, 0.36), (0.035, 0.22, 0.16), (0.04, 0.50, 0.04), (0.045, 0.84, 0.0)]),
        (2.2, [(0.03, -0.12), (0.18, -0.02), (0.34, 0.18), (0.44, 0.44), (0.46, 0.74)]),
        (1.4, [(0.04, -0.20), (0.34, -0.12), (0.56, 0.08), (0.66, 0.32), (0.68, 0.58)]),
        (0.0, [(0.04, -0.22), (0.40, -0.15), (0.64, 0.05), (0.74, 0.28), (0.76, 0.52)]),
        (-1.4, [(0.03, -0.20), (0.24, -0.12), (0.44, 0.08), (0.55, 0.32), (0.58, 0.60)]),
        (-2.5, [(0.02, -0.08, -0.35), (0.03, 0.06, -0.18), (0.035, 0.26, -0.04), (0.04, 0.52, 0.04), (0.045, 0.90, 0.12)])])
    b.bones['hull2'] = ('hull', (2.5, 3.0, 0))
    there = Matrix.Translation((2.5, 3.3, 0))
    hull('skiff', small, there, 'hull2', 12, 6, 10, 9, 0.0)
    add('skiff stem', S.beam(curve([(0, -2.1, -0.16), (0, -2.42, 0.20), (0, -2.60, 0.66), (0, -2.74, 1.06)], 4), 'stem', None, 0.07, 0.10, (0, 1, 0.01), tall=False), 'hull2', b.oak, there, far=1.0)
    for y in (-1.1, 0.5): add('skiff thwart', S.box((0, y, 0.34), (2 * small.half(y, 0.34) - 0.05, 0.22, 0.04), 'thwart', tall=False), 'hull2', b.pine, there, far=1.0)
    add('skiff boards', S.sheet(lambda y: max(0.02, small.half(y, 0.10) - 0.02), lambda x, y: 0.10, 'boards', (2.25, -2.2), 6, 2), 'hull2', b.pine, there, far=1.0)
    p = there.translation
    puller2 = b.people('fisher', 'hauling', [(1.1 + p.y, p.x - 0.12, 0.11, -52)], rest='hull2', seed=75, bone='haul', holds={'L': 'haul', 'R': 'haul'}, triangles=620, larger=1.6, far=0.34, how=dict(low=0.35), dress=dict(color=(0.62, 0.50, 0.30)))
    b.people('fisher', 'sitting', [(-0.75 + p.y, p.x, 0.30 - 0.42, 168)], rest='hull2', seed=76, people='africa', bone='haul', triangles=520, larger=1.5, far=0.34, dress=dict(color=(0.58, 0.24, 0.12), straw=False))

    # --- The seine: floats of cork in a wide bight astern of both, a little rope between them
    wing1, wing2 = o + Vector((0.9, 3.0, 0.0)), p + Vector((-0.55, 1.9, 0.0))
    line = curve([wing1, wing1 + Vector((0.35, 1.5, 0)), (-0.1, 5.4, 0), (1.0, 5.95, 0), (1.95, 5.75, 0), wing2 + Vector((0.05, 0.55, 0)), wing2], 26)
    for q in line: q.z = 0.035
    cork = craft.lathe([(0.0, -0.06), (0.10, -0.05), (0.13, 0.0), (0.10, 0.06), (0.0, 0.075)], 'cork', None, steps=7)
    corks = b.swatch('cork', (0.56, 0.36, 0.18), 'wood', 0.9)
    b.bones['net'] = (None, (1.0, 4.5, 0.0))
    b.add('floats', cork, None, on='net', swatch=corks, places=[(Matrix.Translation(q), None) for q in line[1:-1]], far=(craft.lathe([(0.0, -0.06), (0.135, 0.0), (0.0, 0.075)], 'cork far', None, steps=4),))
    b.add('float line', S.line(line, 0.022, 'float line'), None, 'rope', on='net', swatch=b.hemp, sharp=0)
    netting = mesh_of_net('netting')
    nets = b.swatch('net', (0.33, 0.235, 0.13), 'rope', 0.95)
    nets.material = netting
    # From the hands over the gunwale into the water
    for man, root, side in ((puller1, o + Vector((1.06, 2.35, 0.90)), 1), (puller2, p + Vector((-0.68, 1.45, 0.62)), -1)):
        hands = [man.places[0][0] @ v for v in (crew.grips('hauling', man.pose[1])[s_] for s_ in 'RL')]
        rows = [[h + Vector((0, (k - 2.5) * 0.035, 0.02 * math.sin(k * 2.0))) for k in range(6)] for h in hands]
        rows.insert(0, [hands[0] + Vector((-side * 0.10, (k - 2.5) * 0.07 + 0.05, -0.28)) for k in range(6)])
        for i in range(6):
            t = i / 5
            drop = Vector((side * (0.02 + 0.26 * t ** 0.7 + 0.05 * math.sin(i * 2.1)), 0.30 * t, -(root.z + 0.15) * t ** 1.4))
            rows.append([root + drop + Vector((side * 0.05 * math.sin(k * 2.3 + i), (k - 2.5) * (0.10 + 0.10 * t), 0)) for k in range(6)])
        b.add('net over the side', patch(rows, 'net', towards=(side, 0, 0.3)), None, 'rope', on=leaning('haul', 0.45, 1.05, 'hull' if side > 0 else 'hull2'), swatch=nets, both=True, far=0.35, sharp=0)
    for name, at, size, seed, bone in (('net in the boat', o + Vector((-0.10, 1.72, 0.10)), (0.62, 0.48, 0.30), 3, 'hull'), ('net in the skiff', p + Vector((0.0, 1.75, 0.08)), (0.34, 0.42, 0.24), 5, 'hull2')):
        t, l = heap(at, size, seed, name, netting, 80)
        b.add(name, l, [t], 'rope', on=bone, far=0.3, reach=0.06, larger=0.8, sharp=0)

    # --- Catch, baskets, jars, a coil
    wicker = S.timber('wicker', (0.55, 0.40, 0.20), 'X', change=0.0)
    basket_tall = [craft.lathe([(0.17 + 0.05 * z / 0.3 + 0.010 * (k % 2), z), (0.19 + 0.05 * z / 0.3 + 0.012 * (k % 2), z + 0.012), (0.17 + 0.05 * z / 0.3 + 0.010 * (k % 2), z + 0.024)], 'wicker', wicker, steps=24) for k, z in enumerate([0.025 * i for i in range(12)])]
    fish = []
    rnd = random.Random(4)
    silver = M.metal('scales', (0.56, 0.60, 0.62), 0.25, dents=0.002, patina=(0.20, 0.25, 0.28))
    for i in range(34):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=1.0)
        a, r = rnd.uniform(0, 6.3), 0.16 * math.sqrt(rnd.random())
        f = craft.from_bmesh(bm, 'fish', silver)
        f.data.transform(Matrix.Translation((r * math.cos(a), r * math.sin(a), 0.27 + rnd.uniform(0, 0.06))) @ Matrix.Rotation(rnd.uniform(0, 6.3), 4, 'Z') @ Matrix.Diagonal((0.105, 0.028, 0.032, 1)))
        fish.append(f)
    basket = craft.lathe([(0.17, 0.0), (0.24, 0.30), (0.16, 0.33), (0.0, 0.36)], 'basket low', None, steps=10)
    b.add('baskets of fish', basket, [*basket_tall, *fish], 'wood', places=[(Matrix.Translation(o + Vector((-0.45, 2.25, 0.06))), 'hull'), (Matrix.Translation(o + Vector((-0.30, -0.45, 0.05))), 'hull'), (Matrix.Translation(o + Vector((0.28, -0.42, 0.05))), 'hull'), (Matrix.Translation(p + Vector((0.10, 0.0, 0.05))), 'hull2')], far=0.5, larger=1.6, reach=0.08, sharp=0)
    jar = craft.lathe([(0.0, 0.0), (0.04, 0.0), (0.12, 0.2), (0.15, 0.38), (0.12, 0.54), (0.055, 0.62), (0.07, 0.72), (0.0, 0.72)], 'jar', None, steps=8)
    clay = b.swatch('clay', (0.56, 0.29, 0.15), 'stone', 0.8)
    b.add('jars', jar, None, 'stone', swatch=clay, places=[(Matrix.Translation(o + Vector((-0.25, -3.0, 0.16))), 'hull'), (Matrix.Translation(o + Vector((0.10, -2.95, 0.16))), 'hull')], far=0.5)
    b.rigging()
    b.add('flagstaff', S.spar(o + Vector((0.0, 4.15, 1.2)), o + Vector((0.0, 4.35, 3.1)), (0.03, 0.022), 'flagstaff', None, 4), None, swatch=b.pine, far=1.0)
    flags = [('hull', tuple(o + Vector((0, 4.35, 3.06))), (0, 0.95, 0), (0, 0, -0.62))]
    b.bones.update(bladeR=('hull', (-4.5, 0, 0)), bladeL=('hull', (1.5, 0, 0)), loomR=('hull', (-1.9, 0, 1.0)), loomL=('hull', (-1.1, 0, 1.0)), haul=('hull', (0, 3, 0.9)))

    def actions(rig):
        # The oars trail along the sides while they fish
        rest = {n + s_: v for s_ in 'LR' for n, v in (('blade', (0, 0.42, 0.20)), ('loom', (0, -0.19, -0.09)))}
        out = {}
        a = Act(rig, 'idle', 4.8, True)
        for i in range(13):
            t = 2 * math.pi * i / 12
            # Three pulls on the net, hand over hand, all together
            pull = max(0.0, math.sin(3 * t)) ** 0.8
            a.key(4.8 * i / 12, hull=(0, 0, 0.018 * math.sin(t + 0.6), 1.0 * math.sin(t), 0, 2.4 * math.sin(t + 1.1) + 0.9 * pull), hull2=(0, 0, 0.030 * math.sin(t + 2.2), 1.2 * math.sin(t + 2), 0, 2.6 * math.sin(t + 2.9) - 1.0 * pull),
                  net=(0, -0.02 * pull, 0.02 * math.sin(2 * t)), haul=(-0.04 * math.sin(t), -0.16 * pull, 0), sway=(-0.02 * math.sin(t + 1.1), 0, 0), steer=(0, 0, 0, 0, 3 * math.sin(t), 0),
                  **b.slack(0.30 + 0.22 * math.sin(t) + 0.12 * math.sin(2 * t + 1)), **rest)
        out['idle'] = a.done()
        a = Act(rig, 'walk', 1.7, True)
        stroke(a, 1.7, sweep=1.0, high=0.50, gear=0.36)
        for i in range(5):
            t = 2 * math.pi * i / 4
            a.key(1.7 * i / 4, hull=(0, 0, 0.02 * math.sin(t), 1.0 * math.sin(t - 0.5), 0, 0.6 * math.sin(t)), hull2=(0, 0.05 * math.sin(t), 0.02 * math.sin(t + 1)), net=(0, 0, -1.2), haul=(0, 0.03 * math.sin(t), 0), sway=(0, 0.02 * math.sin(t), 0), **b.slack(0.9 + 0.1 * math.sin(t)))
        out['walk'] = a.done()
        for name, seconds in (('attack', 0.9), ('hit', 0.5)):
            a = Act(rig, name, seconds)
            a.key(0, **rest, **b.slack(0.4))
            a.key(seconds * 0.25, hull=(0.05, 0, -0.03, 0.9, 1.0, 7.0), haul=(0.2, 0.05, 0), sway=(0.2, 0, 0), **b.slack(0.1))
            a.key(seconds * 0.6, hull=(0.02, 0, 0.02, -0.5, 0.3, -3.0), haul=(-0.1, 0, 0), sway=(-0.1, 0, 0))
            a.key(seconds, hull=(0, 0, 0), haul=(0, 0, 0), sway=(0, 0, 0), **b.slack(0.4))
            out[name] = a.done()
        a = Act(rig, 'die', 1.2)
        a.key(0, **rest)
        a.key(0.4, hull=(0, 0, -0.3, 8, 0, 18), haul=(0.3, 0.1, 0), **b.slack(0))
        a.key(1.2, hull=(0, 0.3, -5.5, 30, 0, 36))
        out['die'] = a.done()
        a = Act(rig, 'slack', 0.1)
        a.key(0, **b.slack(0))
        out['slack'] = a.done()
        return out
    return Ship('Work Boats', b.pieces, b.bones, actions, 2.05, flags, picture=768, hull_of=11.2)

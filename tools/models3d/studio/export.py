"""
Writes what was made in Blender as a model of the game (see PackedModel.kt): skeleton, clips sampled from the actions, a mesh for afar with the baked colours in its corners,
and the detailed mesh with its own pictures, `<name>.jpg` (colour) and `<name>-relief.jpg` (normals in red and green, hollows in blue).
Measuring and packing only: shapes, poses and pictures come from Blender.
"""
import os
import struct
import sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, '..'))
import matter
import pack
import share
from figure import _sparse
from rig import BONES

METRE = 0.64 * 1.015  # as figure.py
OUTPUT = os.environ.get('MODELS_OUT') or os.path.join(HERE, *'../../../android/assets/Models3D/Units'.split('/'))
UV_STEPS = 32256  # of 32767: larger ones could make a float that is not a number
# What the shader takes a kind for as it is, without saying more. The others are codes of matter.py
USUAL = ('fur',)
HIDE = 13  # tanned, not polished: a sheen makes small things look like plastic
SKIN = 12  # as rough as 12 / 16, which also says that it is painted: PAINTED_SKIN in UnitMaterials.kt
# material number of the shader: 0 cloth, 1 skin, 2 leather and wood, 3 metal, 4 fur
SORTS = {'wool': 0, 'linen': 0, 'skin': 1, 'leather': 2, 'wood': 2, 'bronze': 3, 'iron': 3, 'steel': 3, 'gold': 3, 'fur': 4, 'stone': 5, 'mail': 3, 'copper': 3, 'silver': 3, 'brass': 3, 'horn': 2, 'paint': 2}


UNIT = pack.PLACES * METRE


def axes(v): return (v[0], v[2], -v[1])


def rows_of(mesh, places, made_of, teams, weights, outfit, colors=None, uv=None):
    """
    Rows as pack.py takes them and the order of triangles. [places]: of its vertices (moved onto the common skeleton), [made_of], [teams]: for each face, [weights]: for each vertex,
    [colors]: for each corner, or white.
    """
    unit = UNIT
    normals = np.array([n.vector[:] for n in mesh.corner_normals])
    names = list(BONES)
    rows, order, index = [], [], {}
    mesh.calc_loop_triangles()
    for t in mesh.loop_triangles:
        face = t.polygon_index
        kind = made_of[face]
        for loop, v in zip(t.loops, t.vertices):
            best = sorted(weights[v].items(), key=lambda e: -e[1])[:2]
            (a, wa), (b, wb) = best[0], best[1] if len(best) > 1 else (best[0][0], 0.0)
            share_ = wa / (wa + wb)
            if share_ > 0.97: b, share_ = a, 1.0
            r, g, bl = (min(63, round(c * 63)) for c in (colors[loop] if colors is not None else (1, 1, 1)))
            p = axes(places[v])
            n = axes(normals[loop])
            row = (*(round(c * METRE / unit) for c in p), *pack.folded(n), g, r - g, bl - g, round(teams[face] * 2), names.index(a), names.index(b), round(share_ * 15), SORTS[kind] + 8 * outfit, 3 + 4 * (0 if kind in USUAL else SKIN if kind == 'skin' else HIDE if kind == 'leather' else matter.code(kind)))
            if uv is not None: row += (round(uv[loop][0] * UV_STEPS), round((1 - uv[loop][1]) * UV_STEPS))  # from the top, as pictures are read
            if row not in index:
                index[row] = len(rows)
                rows.append(row)
            order.append(index[row])
    return rows, order


def skeleton(rest, slots, clips, broadside=False):
    """[rest]: {bone: place}, [clips]: {name: samples of rig.sampled}"""
    out = bytearray()
    def put(form, *values): out.extend(struct.pack('>' + form, *values))
    def text(value): put('H', len(value)); out.extend(value.encode('ascii'))
    def sized(v): put('3f', *(c * METRE for c in v))
    names = list(BONES)
    at = {b: np.array(axes(p)) for b, p in rest.items()}
    put('B', len(names))
    for b in names:
        parent = BONES[b][0]
        text(b)
        put('b', names.index(parent) if parent else -1)
        sized(at[b] - at[parent] if parent else at[b])
        sized(at[b])
    put('B', len(slots))
    for s in slots: put('3f', *s)
    put('?', broadside)
    put('B', len(clips))
    for name, samples in clips.items():
        text(name)
        for b in names:
            keys, last = [], None
            for second, row in samples:
                q, shift = row[b]
                if last and sum(x * y for x, y in zip(q, last)) < 0: q = tuple(-c for c in q)
                last = q
                keys.append((second, q, list(at[b] + np.array(shift) - (at[BONES[b][0]] if BONES[b][0] else 0)) if shift else None))
            keys = _sparse(keys)
            put('B?', len(keys), keys[0][2] is not None)
            for second, q, lift in keys:
                put('H4h', round(second * 1000), *(round(c * 32767) for c in q))
                if lift: sized(lift)
    return bytes(out)


def packed(unit, rows, order, pictured): return pack.packed(rows, order, unit, -1.0 if pictured else 1.0)


def ktx(path, picture):
    """ASTC 6 x 6 in KTX 1 with all its smaller sizes, as libGDX reads it. [picture]: PIL, the first row on top"""
    from PIL import Image
    from astc_encoder import ASTCConfig, ASTCContext, ASTCImage, ASTCProfile, ASTCSwizzle, ASTCType
    levels, (w, h) = [], picture.size
    # Alpha is a picture of its own here (gloss, or what keeps its own colour). Resized together, Pillow would multiply it into the colours: black wherever it is 0
    layers = picture.convert('RGBA').split()
    while True:
        raw = np.asarray(Image.merge('RGBA', [layer.resize((w, h), Image.BOX) for layer in layers])).tobytes()
        levels.append(ASTCContext(ASTCConfig(ASTCProfile.LDR, 6, 6, quality=98)).compress(ASTCImage(ASTCType.U8, w, h, 1, raw), ASTCSwizzle.from_str('RGBA')))
        if w == h == 1: break
        w, h = max(1, w // 2), max(1, h // 2)
    out = [b'\xabKTX 11\xbb\r\n\x1a\n', struct.pack('<13I', 0x04030201, 0, 1, 0, 0x93B4, 0x1908, *picture.size, 0, 0, 1, len(levels), 0)]
    for level in levels: out += [struct.pack('<I', len(level)), level]
    with open(path, 'wb') as file: file.write(b''.join(out))


def same(name, others):
    """Files for those who wear exactly the same: all they hold is where to find it"""
    share.stand_alone(OUTPUT, others)  # as in `write`
    blocks = share.read(os.path.join(OUTPUT, name + '.u3d'))
    for other in others:
        parts = [share.difference(b, b, share._index(b)) for b in blocks]
        with open(os.path.join(OUTPUT, other + '.u3d'), 'wb') as file: file.write(share.container(name, parts))


def write(name, head, far, near, pictured=True):
    path = os.path.join(OUTPUT, name + '.u3d')
    share.stand_alone(OUTPUT, [name])  # others may be stored as what sets them apart from the one that is replaced
    with open(path, 'wb') as file: file.write(share.container('', [head + packed(UNIT, *far, False), packed(UNIT, *near, pictured)]))
    return path

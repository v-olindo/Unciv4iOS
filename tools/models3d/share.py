#!/usr/bin/env python3
"""
Stores models of one family (the soldiers of all nations, the workers of all cultures) as what sets them apart from one of them, their base. Nothing is lost: what is read
from the file is, byte for byte, what was written. build.py does this at the end. On its own: share.py [folder] does it again for all models.

File, big-endian: "U3D6", name of the base (empty for a model that stands alone), length of the first block, then one or two blocks compressed with gzip: skeleton, clips and
the mesh seen from afar; and the detailed mesh. With a base a block holds its real length, the length of the list of copies, that list, and all bytes that are new.
A copy is three numbers of 7 bits a byte: how many new bytes come first, how many follow from the base, and how far the base is to be moved on for that. Read by PackedModel.kt.
"""
import collections
import gzip
import os
import struct
import sys
import zlib
from multiprocessing import Pool

KEY = 12        # bytes that have to agree before a copy is looked at
SHORTEST = 24   # shorter copies cost more than they save
MOST_BASES = 6
FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'android', 'assets', 'Models3D', 'Units')


def container(base, blocks):
    packed = [gzip.compress(b, 9, mtime=0) for b in blocks]
    name = base.encode('ascii')
    return b'U3D6' + struct.pack('>H', len(name)) + name + struct.pack('>I', len(packed[0])) + b''.join(packed)


def _parts(path):
    data = open(path, 'rb').read()
    assert data[:4] == b'U3D6', path
    n = struct.unpack('>H', data[4:6])[0]
    at = 10 + n
    first = struct.unpack('>I', data[6 + n:at])[0]
    return data[6:6 + n].decode('ascii'), [gzip.decompress(b) for b in (data[at:at + first], data[at + first:]) if b]


def read(path):
    """The blocks of a model as they were before they were shared"""
    base, blocks = _parts(path)
    if not base: return blocks
    other, bases = _parts(os.path.join(os.path.dirname(path), base + '.u3d'))
    assert not other, f'{path}: a base must stand alone'
    return [restored(b, a) for a, b in zip(bases, blocks)]


def _index(base):
    places = {}
    for i in range(len(base) - KEY, -1, -1): places[base[i:i + KEY]] = i
    return places


def _agree(a, i, b, j):
    """How many bytes are the same from there on"""
    n, most, step = 0, min(len(a) - i, len(b) - j), 64
    while n < most:
        q = min(step, most - n)
        if a[i + n:i + n + q] == b[j + n:j + n + q]:
            n += q
            step *= 2
        elif q == 1: return n
        else: step = max(1, q // 2)
    return n


def _number(out, v):
    while v > 127:
        out.append(v & 127 | 128)
        v >>= 7
    out.append(v)


def difference(new, base, places):
    fresh, copies, i, start, source = bytearray(), bytearray(), 0, 0, 0
    while i < len(new) - KEY:
        length = at = 0
        # Most often it goes on where the last copy would by now be
        guess = source + i - start
        if guess < len(base) and new[i:i + KEY] == base[guess:guess + KEY]: length, at = _agree(new, i, base, guess), guess
        other = places.get(new[i:i + KEY])
        if other is not None and length < 64:
            n = _agree(new, i, base, other)
            if n > length + 4: length, at = n, other
        if length < SHORTEST:
            i += 1
            continue
        move = at - guess
        for v in (i - start, length, move * 2 if move >= 0 else -move * 2 - 1): _number(copies, v)
        fresh += new[start:i]
        i += length
        start, source = i, at + length
    fresh += new[start:]
    return struct.pack('>II', len(new), len(copies)) + bytes(copies) + bytes(fresh)


def restored(block, base):
    size, length = struct.unpack('>II', block[:8])
    at, end, fresh, source, out = 8, 8 + length, 8 + length, 0, bytearray()
    def number():
        nonlocal at
        v = shift = 0
        while True:
            b = block[at]
            at += 1
            v |= (b & 127) << shift
            shift += 7
            if b < 128: return v
    while at < end:
        before, count, move = number(), number(), number()
        out += block[fresh:fresh + before]
        fresh += before
        source += before + (move // 2 if move % 2 == 0 else -(move + 1) // 2)
        out += base[source:source + count]
        source += count
    out += block[fresh:]
    assert len(out) == size
    return bytes(out)


def _cost(blocks): return sum(len(zlib.compress(b, 9)) for b in blocks)


def _share(job):
    folder, family, names = job
    path = lambda n: os.path.join(folder, n + '.u3d')
    whole = {n: read(path(n)) for n in names}
    alone = {n: _cost(whole[n]) for n in names}
    best = {n: (alone[n], '', whole[n]) for n in names}
    bases, candidate = [], family if family in whole else names[0]
    while len(names) > 1 and len(bases) < MOST_BASES:
        places = [_index(b) for b in whole[candidate]]
        found = {}
        for n in names:
            if n == candidate or n in bases or len(whole[n]) != len(whole[candidate]): continue
            blocks = [difference(a, b, p) for a, b, p in zip(whole[n], whole[candidate], places)]
            found[n] = (_cost(blocks), candidate, blocks)
        gain = sum(max(0, best[n][0] - f[0]) for n, f in found.items()) - (alone[candidate] - best[candidate][0])
        if gain <= alone[candidate] * 0.02:
            if bases: break
            bases.append(candidate)  # helps nobody, but do not try it again
        else:
            bases.append(candidate)
            best[candidate] = (alone[candidate], '', whole[candidate])
            for n, f in found.items(): best[n] = min(best[n], f, key=lambda b: b[0])
        # Next, the one that is least like any so far
        rest = [n for n in names if n not in bases]
        if not rest: break
        candidate = max(rest, key=lambda n: (best[n][0] / alone[n], n))
    files = {n: container(best[n][1], best[n][2]) for n in names}
    before = sum(os.path.getsize(path(n)) for n in names)
    for n, data in files.items():
        with open(path(n), 'wb') as file: file.write(data)
    for n in names: assert read(path(n)) == whole[n], n
    return family, len(names), before, sum(map(len, files.values()))


def stand_alone(folder, names):
    """Before models are written again: those that build on them have to do without"""
    changing = set(names)
    for file in sorted(os.listdir(folder)):
        if not file.endswith('.u3d'): continue
        path = os.path.join(folder, file)
        with open(path, 'rb') as start:
            head = start.read(6)
            base = start.read(struct.unpack('>H', head[4:6])[0]).decode('ascii')
        if base in changing:
            data = container('', read(path))
            with open(path, 'wb') as out: out.write(data)


def share(folder, wanted=None):
    """[wanted]: names of models that have changed, all if not given. Their whole families are done, as others may be based on them."""
    families = collections.defaultdict(list)
    # The game looks for pictures under the name of the model another is a difference from, so those with pictures of their own stay whole, and who wears the same as they do stays with them
    pictured = {file[:-4] for file in os.listdir(folder) if file.endswith('.ktx')}
    for file in sorted(os.listdir(folder)):
        if file.endswith('.u3d') and not pictured & {file[:-4], _parts(os.path.join(folder, file))[0]}: families[file[:-4].split('-')[0]].append(file[:-4])
    if wanted is not None: families = {k: v for k, v in families.items() if k in {n.split('-')[0] for n in wanted}}
    jobs = sorted(((folder, k, v) for k, v in families.items()), key=lambda j: -len(j[2]))
    with Pool() as pool: done = list(pool.imap_unordered(_share, jobs, chunksize=1))
    print(f'{sum(d[1] for d in done)} models of {len(done)} families, {sum(d[2] for d in done) // 1024} KB, shared {sum(d[3] for d in done) // 1024} KB')


if __name__ == '__main__': share(sys.argv[1] if len(sys.argv) > 1 else FOLDER)

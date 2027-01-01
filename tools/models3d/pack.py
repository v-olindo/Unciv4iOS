"""
Packs a mesh so that gzip finds little left to do: triangles are visited like a strip, each new corner is guessed from its neighbours, and only the
difference is written. Read by PackedModel.kt, which has to follow every step here exactly.

Corners that share a place but not their looks (another colour, a crease, another direction of the pattern) share the place in the file, too.
"""
import struct

PLACES = 0.0006  # of the figure's metres: how exact positions are
NORMALS = 40     # steps from the middle to the edge of the octahedron that normals are unfolded onto
LOOKS = 11       # numbers per vertex besides its place: 2 normal, 3 colour, team, 2 bones, weight, material and outfits, axis
RESTART, KNOWN, SAME_WAY, ELSEWHERE = 12, 3, 6, 16


def folded(n):
    """A direction as a point on a square"""
    x, y, z = n
    size = abs(x) + abs(y) + abs(z) or 1.0
    x, y = x / size, y / size
    if z < 0: x, y = (1 - abs(y)) * (1 if x >= 0 else -1), (1 - abs(x)) * (1 if y >= 0 else -1)
    return round(x * NORMALS), round(y * NORMALS)


def _walk(triangles):
    """Order of visit: [(triangle, reference triangle in the order of visit or None, its edge, whether it runs the same way)]"""
    edges = {}
    for t, (a, b, c) in enumerate(triangles):
        for e, (p, q) in enumerate(((a, b), (b, c), (c, a))): edges.setdefault((min(p, q), max(p, q)), []).append(t)
    done, order, coded, stack, start = [False] * len(triangles), [], [], [], 0
    while len(order) < len(triangles):
        found = None
        while stack and found is None:
            at = stack[-1]
            corners = coded[at]
            for e in (1, 2, 0):
                p, q = corners[e], corners[(e + 1) % 3]
                t = next((t for t in edges[(min(p, q), max(p, q))] if not done[t]), None)
                if t is not None:
                    found = (t, at, e, p, q)
                    break
            else: stack.pop()
        if found is None:
            while done[start]: start += 1
            t, corners = start, triangles[start]
            order.append((t, None, 0, False))
        else:
            t, at, e, p, q = found
            a = triangles[t]
            k = next(i for i in range(3) if {a[i], a[(i + 1) % 3]} == {p, q})
            same = a[k] == p
            corners = (a[k], a[(k + 1) % 3], a[(k + 2) % 3])
            order.append((t, at, e, same))
        done[t] = True
        coded.append(corners)
        stack.append(len(coded) - 1)
    return order, coded


def packed(rows, order, unit, pattern):
    """
    [rows]: per vertex 3 whole numbers for its place, then [LOOKS] for its looks. [order]: three of them for each triangle.
    Models with pictures of their own (studio/export.py) have two more in each row, the place in the picture. [pattern] is then negative, and they follow at the end.
    """
    pictured = []
    places, number, looks = [], {}, []
    place_of = []
    for r in rows:
        if r[:3] not in number:
            number[r[:3]] = len(number)
            places.append(r[:3])
        place_of.append(number[r[:3]])
        looks.append(r[3:])
    triangles, wedge = [], {}
    for i in range(0, len(order), 3):
        t = tuple(place_of[k] for k in order[i:i + 3])
        if len(set(t)) < 3: continue
        for k in order[i:i + 3]: wedge[len(triangles), place_of[k]] = looks[k]
        triangles.append(t)
    visits, coded = _walk(triangles)

    steps, jumps, known, corners, guesses, columns = [], [], [], [], [[], [], []], [[] for _ in range(LOOKS)]
    new, met, last_place, last_look, vertices = {}, {}, (0, 0, 0), (0,) * (LOOKS + 2), 0
    def place(p, guess):
        """Writes whether a place is new, and where it is if so"""
        nonlocal last_place
        if p in new:
            known.append(len(new) - new[p])
            return
        known.append(0)
        locate(p, guess)
    def locate(p, guess):
        nonlocal last_place
        new[p] = len(new)
        for k in range(3): guesses[k].append(places[p][k] - guess[k])
        last_place = places[p]
    for i, ((t, at, e, same), c) in enumerate(zip(visits, coded)):
        if at is None:
            steps.append(RESTART)
            place(c[0], last_place)
            place(c[1], places[c[0]])
            place(c[2], places[c[1]])
        else:
            step = e + (0 if c[2] not in new else KNOWN) + (SAME_WAY if same else 0)
            if at != i - 1:
                step += ELSEWHERE
                jumps.append(i - at)
            steps.append(step)
            if c[2] in new: known.append(len(new) - new[c[2]])
            else:
                opposite = places[coded[at][(e + 2) % 3]]
                locate(c[2], tuple(x + y - z for x, y, z in zip(places[c[0]], places[c[1]], opposite)))
        for p in c:
            look, there = wedge[t, p], met.setdefault(p, [])
            k = there.index(look) if look in there else len(there)
            if there: corners.append(k)
            if k == len(there):
                near = there[0] if there else last_look
                for j in range(LOOKS): columns[j].append(look[j] - near[j])
                if len(look) > LOOKS: pictured.append(look[LOOKS:])
                vertices += 1
            else: there.pop(k)
            there.insert(0, look)
            last_look = look
    out = bytearray(struct.pack('>ffHHIIII', unit, pattern, len(new), vertices, len(coded), len(jumps), len(known), len(corners)))
    def narrow(values): out.extend(v & 255 for v in values)
    def signed(values): return [v * 2 if v >= 0 else -v * 2 - 1 for v in values]
    def wide(z):
        assert max(z, default=0) < 65536
        out.extend(v >> 8 for v in z)
        out.extend(v & 255 for v in z)
    narrow(steps)
    wide(jumps)
    wide(known)
    narrow(corners)
    for g in guesses: wide(signed(g))
    for c in columns: narrow(signed(c))
    if pictured:
        assert pattern < 0
        for k in (0, 1): wide([at[k] for at in pictured])
    assert len(new) < 65536 and vertices < 65536
    return bytes(out)

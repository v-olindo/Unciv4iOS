"""Things several sitters wear, each cut to the head and shoulders of the one who wears it"""
import numpy as np

import studio as st
from bust import gauss, unit
from head import smooth

AROUND = np.linspace(-180, 180, 120, endpoint=False)


def gold():
    return st.metal("gold", "#d9a441")


def silver():
    return st.metal("silver", "#dcdad4", .2, .25)




# ------------------------------------------------------------ beards and hair

def beard(b, material, length=.6, count=9000, jaw=1., line=.0, neck=.12, moustache=True, spread=.3, clump=.55, curl=0., curl_size=.04, point=.6, radius=.003, lift=.07,
          frizz=.014, width=1., moustache_length=.34, droop=1.):
    """A full beard. `point` gathers it towards the middle, `spread` widens it, `droop` how far the moustache hangs"""
    h = b.head

    def way(p, t, r):
        side = np.sign(r[:, 0]) * np.minimum(1, np.abs(r[:, 0]) * 3)
        x = side * spread * (1 - t) - r[:, 0] * 1.4 * point * t
        return np.stack([x, -1 + 0 * x, .34 - .40 * t + 0 * x], 1)

    def long(r):
        low = smooth(h.mouth[1] + .3, h.chin[1], r[:, 1])
        return length * (.30 + .70 * low) * (1 - .35 * smooth(.2, .6, np.abs(r[:, 0])) / width)
    b.grow("beard", lambda p: b.beard_area(p, chin=1, jaw=jaw, line=line, neck=neck, soul=1), count, long, way, material, lift=lift, rise=.45, clump=clump, curl=curl, curl_size=curl_size,
           radius=radius, frizz=frizz, clumps=26)
    if moustache:
        whiskers(b, material, moustache_length, droop, count=int(count * .22), radius=radius)


def whiskers(b, material, length=.34, droop=1., count=1600, radius=.0028, lift=.035, up=0., thick=1.):
    b.grow("moustache", lambda p: b.beard_area(p, moustache=1), count, lambda r: length * (.55 + 1.6 * np.abs(r[:, 0])),
           lambda p, t, r: np.stack([np.sign(r[:, 0]) * ((1.5 if up else 1.05) - .8 * t * droop), -.45 * droop - 1.1 * t * droop + up * 2.4 * t ** 2 + 0 * p[:, 0], .38 - .5 * t + 0 * p[:, 0]], 1),
           material, lift=lift * thick, rise=.35 * thick, clump=.5, radius=radius, clumps=22)


def curled_beard(b, material, length=1.15, half=.40, columns=9, coil=.062):
    """The dressed beard of Mesopotamian and Persian kings: rows of coils, cut square"""
    h = b.head
    curls(b, material, lambda p: b.beard_area(p, jaw=1, chin=1, line=.02, neck=.02), 210, .055)
    for row in range(2):
        for i, u in enumerate(np.linspace(-1, 1, columns)):
            x = u * half
            top = h.chin[1] + .16 * (1 - u * u) - .02 + .10 * u * u
            z = h.chin[2] + .06 - .24 * u * u - .10 * row
            end = h.chin[1] - length
            n = int(26 + 90 * length)
            b.lock(f"coil{row}{i}", [(x * .92, top, z), (x, (top + end) / 2, z + .10), (x * 1.04, end, z + .06)], [coil * .5, coil * .55, coil * .5], material, count=420, twist=1., curl=length * 7.5,
                   curl_size=coil * .62, samples=n, seed=i + 20 * row, frizz=.004, radius=.0036)
    whiskers(b, material, .36, .7, 1500)


def curls(b, material, density, number, size, seed=0, lift=.6, strands=70):
    """Small snail curls all over an area"""
    rng = np.random.default_rng(seed)
    root, normal = b.sample(density, number * 12, seed + 3)
    keep = []
    for i in range(len(root)):  # Evenly spaced
        if all(np.linalg.norm(root[i] - root[k]) > size * 1.35 for k in keep):
            keep.append(i)
        if len(keep) >= number:
            break
    paths = []
    t = np.linspace(0, 1, 20)
    for i in keep:
        n = normal[i]
        a = unit(np.cross(n, [0, 1, .1]))
        c = np.cross(n, a)
        turn, hand = rng.uniform(0, 6.28), rng.choice([-1, 1])
        for _ in range(strands):
            w = turn + hand * t * 2 * np.pi * 1.35
            r = size * (1 - .75 * t) * rng.uniform(.72, 1.05)
            up = size * lift * (.4 + .8 * t) * rng.uniform(.6, 1.1)
            paths.append(root[i] + r[:, None] * (np.cos(w)[:, None] * a + np.sin(w)[:, None] * c) + up[:, None] * n)
    return st.strands("curls", np.array(paths), .0036, material, tip_tone(rng, len(paths)))


def tip_tone(rng, n):
    return np.clip(.5 + .2 * rng.normal(size=n), 0, 1)


def short_hair(b, material, line, length=.28, count=15000, forward=.0, lift=.05, curl=0., clump=.6, frizz=.015, seed=0, side=.0, radius=.0034, down=.55, rise=.35, clumps=40):
    """Cropped hair growing from the crown outwards; `forward` combs it into the forehead, `side` parts it"""
    centre = b.head.crown + (0, .1, -.12)

    def way(p, t, r):
        out = unit(p - centre)
        front = smooth(-.7, .3, r[:, 2] - b.head.centre[2])
        return np.stack([out[:, 0] + side, out[:, 1] * .3 - down, out[:, 2] * (1 - front) + front * (forward * 2 - (1 - forward))], 1)
    b.grow("hair", b.hairline(line), count, length, way, material, lift=lift, rise=rise, hug=.9, clump=clump, clumps=clumps, curl=curl, curl_size=.035, frizz=frizz, seed=seed, radius=radius)


def long_hair(b, material, start=(0, 178), end=-2.2, count=26000, top=8., wave=.03, waves=3., width=1.12, part=0., front=62., thickness=.10, behind=False, seed=0, back=.0, radius=.0036, high=48.):
    """Hair falling from a parting over the ears to the height `end`. `front`: how far forward, in degrees, it hangs. `high`: where the parting starts, 90 is above"""
    rng = np.random.default_rng(seed)
    h = b.head
    side = rng.choice([-1, 1], count)
    along = rng.uniform(-.75, 1, count)            # place on the parting, from the forehead (-1) to the back
    a = front + (178 - front) * rng.random(count) ** .9  # where it hangs
    deep = rng.random(count)
    k1, k2 = 16, 24
    t1 = np.linspace(0, 1, k1)[None]
    # On the skull: from the parting down to the level of the ears
    lateral = np.radians(part - 1.5) + np.radians(89.5) * t1
    pitch0 = np.radians(high + (110 - high) * (along + 1) / 2)
    pitch1 = np.radians(a)
    pitch = pitch0[:, None] * (1 - t1 ** 1.3) + (pitch1 * .98)[:, None] * t1 ** 1.3
    x, y, z = np.sin(lateral) * np.ones_like(pitch), np.cos(lateral) * np.sin(pitch), np.cos(lateral) * np.cos(pitch)
    # Towards the hanging place on the level ring
    ring = np.stack([np.sin(np.radians(a)), 0 * a, np.cos(np.radians(a))], 1)[:, None]
    d = np.stack([x, y, z], -1) * (1 - t1[..., None] ** 2) + ring * t1[..., None] ** 2
    d = unit(d)
    d[..., 0] *= side[:, None]
    turn, down = np.degrees(np.arctan2(d[..., 0], d[..., 2])), np.degrees(np.arccos(np.clip(d[..., 1], -1, 1)))
    r = b.skull.radius(turn, down) + .03 + thickness * deep[:, None] * np.minimum(1, t1 * 3 + .3)
    q = b.skull.centre + b.skull.ray(turn, down) * r[..., None]
    # Then straight down, over the shoulders
    last = q[:, -1]
    ys = np.linspace(0, 1, k2 + 1)[1:][None] * (end * rng.uniform(.9, 1.06, count) - last[:, 1])[:, None]
    fall = np.repeat(last[:, None], k2, 1)
    fall[..., 1] += ys
    s = np.linspace(0, 1, k2 + 1)[1:][None]
    fall[..., 0] *= 1 + (width - 1) * s
    fall[..., 2] += (-.10 - back) * s
    q = np.concatenate([q, fall], 1)
    for _ in range(14):   # No kink where the fall begins
        q[:, 1:-1] = (q[:, :-2] + 2 * q[:, 1:-1] + q[:, 2:]) / 4
    # Shoulders push it out
    p = q.reshape(-1, 3)
    low = p[:, 1] < h.chin[1]
    near = b.tree.query(p[low])[1]
    height = np.einsum("ij,ij->i", p[low] - b.p[near], b.n[near])
    want = .17 + .10 * np.repeat(deep, q.shape[1])[low]
    p[low] += b.n[near] * np.clip(want - height, 0, .8)[:, None] * (np.abs(height) < .8)[:, None]
    q = p.reshape(q.shape)
    if behind:
        q[..., 2] -= .2 * smooth(h.chin[1] + .3, h.chin[1] - .6, q[..., 1])
    lock = np.argsort(np.argsort(a + 400 * (side > 0))) * 70 // count
    phase, tone = rng.random(71)[lock], np.clip(.5 + .2 * rng.normal(size=count) + .3 * (rng.random(71)[lock] - .5), 0, 1)
    t = np.linspace(0, 1, q.shape[1])[None]
    w = wave * np.minimum(1, t * 3) * np.sin(2 * np.pi * (waves * t + phase[:, None]))
    out = unit(q - h.centre * (1, 0, 1) - q * (0, 1, 0))
    q = q + w[..., None] * out + (w * .7)[..., None] * np.stack([-out[..., 2], 0 * w, out[..., 0]], -1)
    q = q + .010 * np.cumsum(rng.normal(size=q.shape), 1) / 6
    return st.strands("long", q, radius, material, tone)


# ------------------------------------------------------------ headgear

def band(b, name, material, low, high, lift=.05, tilt=.10, thickness=.03, start=-180, end=180, n=140, flare=0., attributes=None, levels=1):
    """A band around the head between two heights, which may be functions of the turn. Returns its rows of points"""
    closed = end - start >= 360
    turn = np.linspace(start, end, n, endpoint=not closed)
    lo = low(turn) if callable(low) else np.full(n, low)
    hi = high(turn) if callable(high) else np.full(n, high)
    foot = b.ring(turn, float(np.mean(lo)), lift, tilt)
    foot[:, 1] += lo - np.mean(lo)
    out = unit((foot - b.head.centre) * (1, 0, 1))
    rows = np.array([foot + (0, 1, 0) * ((hi - lo) * s)[:, None] + out * (flare * s) for s in np.linspace(0, 1, 14)])
    extra = {k: f(np.broadcast_to(turn, rows.shape[:2]), np.broadcast_to(np.linspace(0, 1, 14)[:, None], rows.shape[:2])) for k, f in (attributes or {}).items()}
    st.grid(name, rows, material, wrap_v=closed, thickness=thickness, levels=levels, attributes=extra)
    return rows


def studs(rows, share, count, size, material, name="studs", squash=(1, 1, 1), out=.035):
    """Stones on a band"""
    line = rows[int(round(share * (len(rows) - 1)))]
    i = np.linspace(0, len(line), count, endpoint=False).astype(int)
    c = rows.mean((0, 1)) * (1, 0, 1)
    st.balls(name, line[i] + unit((line[i] - c) * (1, 0, 1)) * out, size, material, squash=squash, subdivisions=3)


def clear(b, rows, lift):
    """Moves points out until they are at least `lift` above the skull"""
    c = b.head.centre
    q = rows - c
    r = np.linalg.norm(q, axis=-1)
    turn, down = np.degrees(np.arctan2(q[..., 0], q[..., 2])), np.degrees(np.arccos(np.clip(q[..., 1] / np.maximum(r, 1e-6), -1, 1)))
    need = b.skull.radius(turn, down) + lift
    return c + q * np.maximum(1, need / np.maximum(r, 1e-6))[..., None]


def turban(b, material, height=.75, bulge=.32, y=.52, tilt=.16, folds=11, slant=1.6, depth=.05, lift=.05, top=.0, seed=0, attributes=None):
    """Wound cloth. folds wraps with a slant around a rounded mass"""
    turn = np.linspace(-180, 180, 200, endpoint=False)
    foot = b.ring(turn, y, lift, tilt)
    c = foot.mean(0)
    rng = np.random.default_rng(seed)
    rows = []
    s = np.linspace(0, 1, 70)
    for q in s:
        a = q * np.pi / 2
        up = height * np.sin(a) ** .9 + top * q ** 4
        r = np.cos(a) ** .62 + bulge * np.sin(np.pi * q ** .75) ** 1.0 if q < 1 else 0.
        p = folds * (q ** 1.1) + slant * np.sin(np.radians(turn) + .6) + .5 * np.sin(np.radians(turn) * 2 + 1.)
        groove = np.abs(np.sin(np.pi * p)) ** .55 - .7
        edge = min(1, q * 9) * min(1, (1 - q) * 7)
        w = (foot - c)
        rr = 1 + (r - 1)
        point = c + w * (r, 1, r) + (0, up, 0)
        point += unit(w * (1, 0, 1) + (0, .4 * q, 0)) * (groove * depth * edge)[:, None]
        rows.append(point)
    rows = clear(b, np.array(rows), lift)
    st.grid("turban", rows, material, wrap_v=True, levels=1, attributes={k: f(turn, s) for k, f in (attributes or {}).items()})
    return rows


def cap(b, material, y=.55, tilt=.16, height=.6, lift=.04, power=.6, name="cap", bulge=0., wrinkle=0., attributes=None):
    """A soft or stiff cap over the skull"""
    turn = np.linspace(-180, 180, 120, endpoint=False)
    foot = b.ring(turn, y, lift, tilt)
    c = foot.mean(0)
    s = np.linspace(0, 1, 30)
    rows = []
    for q in s:
        a = q * np.pi / 2
        k = np.cos(a) ** power + bulge * np.sin(np.pi * q)
        p = c + (foot - c) * (k, 1, k) + (0, height * np.sin(a), 0)
        p += unit((foot - c) * (1, 0, 1)) * (wrinkle * np.sin(np.radians(turn) * 9 + 5 * q) * np.sin(np.pi * q))[:, None]
        rows.append(p)
    rows = clear(b, np.array(rows), lift)
    extra = {k: f(np.broadcast_to(turn, rows.shape[:2]), np.broadcast_to(s[:, None], rows.shape[:2])) for k, f in (attributes or {}).items()}
    st.grid(name, rows, material, wrap_v=True, levels=1, attributes=extra)
    return rows


def feather(points, width, colour, tip=None, count=1500, seed=0, curl=.12, quill="#e8dcc0", stiff=1., radius=.0042):
    """A quill with barbs on both sides. `tip`: another colour towards the end"""
    line = st.spline(points, 80)
    t, a, _ = st.frames(line)
    # The blade lies across the view from the front
    face = np.array([0, 0, 1.])
    a = unit(np.cross(t, face) + 1e-6)
    normal = unit(np.cross(a, t))
    st.tube("quill", points, [.016, .012, .005], st.plain("quill", quill, rough=.4), n=40, sides=8)
    rng = np.random.default_rng(seed)
    for part in ((0, .72), (.72, 1.)) if tip else ((0, 1.),):
        n = int(count * (part[1] - part[0]))
        s = np.sort(rng.uniform(.10 if part[0] == 0 else part[0], part[1], n))
        side = rng.choice([-1, 1], n)
        i = (s * 79).astype(int)
        w = width * np.sin(np.pi * np.clip(.12 + .80 * s, 0, 1)) ** .55 * rng.uniform(.93, 1.04, n)
        k = np.linspace(0, 1, 8)[None, :, None]
        way = a[i] * side[:, None] * .82 + t[i] * .62 * stiff
        p = line[i][:, None] + way[:, None] * w[:, None, None] * k - normal[i][:, None] * curl * width * k ** 2 + rng.normal(0, .0025, (n, 8, 3))
        st.strands("barbs", p, radius, st.hair_material(tip if part[0] else colour, rough=.5, name="barb"), tip_tone(rng, n), .6)


# ------------------------------------------------------------ dress

def ring_line(line):
    """[(turn, down)] for 0..180, mirrored into a closed line"""
    t = np.linspace(-180, 180, 72, endpoint=False)
    x, y = np.array(sorted(line), float).T
    return np.stack([t, np.interp(np.abs(t), x, y)], 1)


def edging(on, line, width, material, n=220, lift=.02, thickness=.03, belly=.02, attributes=None, start=-180, end=180, inward=False, across=8):
    """A border along a neckline"""
    t = np.linspace(start, end, n)
    x, y = np.array(sorted(line), float).T
    d = np.interp(t if x[0] < 0 else np.abs(t), x, y)
    w = np.linspace(0, 1, across)[None]
    dd = d[:, None] + (-width if inward else width) * w
    tt = np.broadcast_to(t[:, None], dd.shape)
    points = on(tt, dd, lift + belly * np.sin(np.pi * w) * np.ones((n, 1)))
    extra = {k: f(np.broadcast_to(np.linspace(0, 1, n)[:, None], dd.shape), np.broadcast_to(w, dd.shape)) for k, f in (attributes or {}).items()}
    st.grid("edging", points[:, ::-1] if not inward else points, material, thickness=thickness, levels=1, attributes={k: v[:, ::-1] if not inward else v for k, v in extra.items()})


def crossed(b, cloth, trim, inner=None, open_at=62., trim_width=8., lift=.12, folds=.03, drape=.12, left_over=True, neck=(24, 21), bottom=128, attributes=None, trim_attributes=None, **kw):
    """A robe that closes with one side over the other, as in East Asia"""
    side = 1 if left_over else -1
    if inner:
        line = [(0, open_at - 14), (22, 36), (60, neck[0] - 1), (120, neck[1] - 2), (180, neck[1] - 2)]
        b.garment("inner", inner, top=line, bottom=110, lift=lift - .06, folds=0, thickness=.03)
    line = [(0, open_at), (20, 42), (45, neck[0] + 5), (90, neck[0]), (180, neck[1])]
    on = b.garment("robe", cloth, top=line, bottom=bottom, lift=lift, folds=folds, drape=drape, attributes=attributes, **kw)
    for s, up in ((-side, .02), (side, .07)):
        a = [(s * 178, neck[1]), (s * 90, neck[0]), (s * 45, neck[0] + 5), (s * 20, 42), (0, open_at), (-s * 22, open_at + 24), (-s * 36, open_at + 46)]
        c = [(t + (0 if i < 3 else s * trim_width * 1.3), d + trim_width * (1 if i < 3 else .55)) for i, (t, d) in enumerate(a)]
        b.strip("trim", on, a, c, trim, n=160, across=8, lift=up, thickness=.035, belly=.015, attributes=trim_attributes)
    return on


def ruff(b, material, y=None, radius=1.05, height=.16, pleats=26, tilt=.22, layers=1, inner=.05):
    """Starched pleats around the neck: figures of eight"""
    n = b.head.joints["neck"][1]
    y = n + .10 if y is None else y
    c = np.array([0, y, b.head.joints["neck"][2] + .20])
    a = np.linspace(0, 2 * np.pi, pleats * 14, endpoint=False)
    for layer in range(layers):
        rows = []
        for s in np.linspace(0, 1, 16):
            r = .50 + inner + (radius - .50 - inner) * s
            w = np.sin(pleats * a + layer * np.pi) * height * (.25 + .75 * s ** .7)
            x = a + .32 / pleats * np.sin(2 * pleats * a) * s
            rows.append(np.stack([c[0] + r * np.sin(x), c[1] + w - tilt * r * np.cos(x) - layer * .08 + .05 * s, c[2] + r * np.cos(x)], 1))
        st.grid("ruff", np.array(rows), material, wrap_v=True, thickness=.008, levels=1)
    return c


def stand_collar(b, material, low=-.40, high=.12, lift=.07, gap=0., name="collar", flare=0., attributes=None, dip=.20):
    """A stiff collar standing around the neck, open by `gap` degrees in front"""
    n = b.head.joints["neck"][1]
    closed = gap == 0
    t = np.linspace(-180, 180, 110, endpoint=False) if closed else np.linspace(gap, 360 - gap, 110)
    front = np.cos(np.radians(t))
    rows = [b.neck_ring(t, n + low + (high - low) * s - dip * front * (.5 + .5 * front), lift + flare * s) for s in np.linspace(0, 1, 9)]
    rows = np.array(rows)
    extra = {k: f(np.broadcast_to(t, rows.shape[:2]), np.broadcast_to(np.linspace(0, 1, 9)[:, None], rows.shape[:2])) for k, f in (attributes or {}).items()}
    st.grid(name, rows, material, wrap_v=closed, thickness=.03, levels=1, attributes=extra)
    return rows


def buttons(on, places, size, material):
    p = np.array([on(t, d, .02) for t, d in places])
    st.balls("buttons", p, size, material, squash=(1, 1, .55), subdivisions=3)


def epaulettes(b, on, material, turn=84, down=43, size=.36, fringe=True, board=None):
    for s in (1, -1):
        c = on(s * turn, down, .06)
        out = np.array([s * 1., -.28, 0])
        out = unit(out)
        fore = np.array([0, 0, 1.])
        up = np.array([s * .28, 1., 0.])
        a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        pad = np.array([[c + (out * np.cos(w) + fore * np.sin(w)) * size * r + up * (.05 * (1 - r ** 4)) for w in a] for r in np.linspace(.02, 1, 7)])
        st.grid("pad", pad, material, wrap_v=True, thickness=.03, levels=1)
        st.tube("roll", [c + (out * np.cos(w) + fore * np.sin(w)) * size for w in a[::4]], .035, material, n=64, closed=True)
        neck = on(s * turn * .75, down * .62, .05)
        st.tube("strap", [c - out * size * .6, (c + neck) / 2 + up * .03, neck], .13, board or material, flat=.22)
        if fringe:
            w = np.linspace(-1.9, 1.9, 60)
            for q in w:
                p = c + (out * np.cos(q) + fore * np.sin(q)) * (size + .02)
                st.tube("bullion", [p, p + (s * .02, -.16, 0) + out * .02, p + (s * .01, -.34, 0)], .018, material, n=8, sides=6)


def star(centre, normal, size, material, points=8, middle=None, enamel=None):
    """An order: a rayed star with a round middle"""
    normal = unit(np.asarray(normal, float))
    a = unit(np.cross([0, 1, 0], normal))
    c = np.cross(normal, a)
    w = np.linspace(0, 2 * np.pi, points * 2, endpoint=False)
    rim = np.array([centre + (a * np.sin(q) + c * np.cos(q)) * size * (1 if i % 2 == 0 else .46) for i, q in enumerate(w)])
    verts = np.concatenate([[centre + normal * size * .22], rim, [centre - normal * .01]])
    n = len(rim)
    faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(n + 1, 1 + (i + 1) % n, 1 + i) for i in range(n)]
    st.mesh("star", verts, faces, material, smooth=False)
    st.balls("starmid", [centre + normal * size * .16], size * .30, enamel or st.gem("enamel", middle or "#a01a22"), squash=(1, 1, .8), subdivisions=3)


def cross_pattee(centre, normal, size, material, edge=None):
    normal = unit(np.asarray(normal, float))
    a = unit(np.cross([0, 1, 0], normal))
    c = np.cross(normal, a)
    for m, k, up in ((edge, 1.14, 0.), (material, 1., .018)):
        if m is None:
            continue
        for i in range(4):
            q = np.pi / 2 * i
            x, y = a * np.cos(q) + c * np.sin(q), -a * np.sin(q) + c * np.cos(q)
            r = size * k
            v = [centre + normal * (up + z) + p for z in (0, .02) for p in (y * r * .10, x * r + y * r * .42, x * r - y * r * .42, -y * r * .10)]
            st.mesh("cross", np.array(v), [(4, 7, 6, 5), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], m, smooth=False)


def disc(centre, normal, size, material, ring=None, boss=None):
    """A flat round jewel: brooch, ear disc, medal"""
    normal = unit(np.asarray(normal, float))
    a = unit(np.cross([.05, 1, 0], normal))
    c = np.cross(normal, a)
    w = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    rows = [[centre + (a * np.cos(q) + c * np.sin(q)) * size * r + normal * z for q in w] for r, z in ((1., 0), (1., .03), (.92, .05), (.80, .035), (.4, .045), (.01, .05))]
    st.grid("disc", np.array(rows), material, wrap_v=True, levels=1)
    if ring:
        st.balls("discring", [centre + (a * np.cos(q) + c * np.sin(q)) * size * .66 + normal * .05 for q in w[::4]], size * .10, ring)
    if boss:
        st.balls("boss", [centre + normal * .06], size * .30, boss, squash=(1, 1, 1), subdivisions=3)


def lobes(b, drop=.0):
    """Where earrings hang: (side, point)"""
    for s in (1, -1):
        ear = b.p[(b.m["ears"] > .5) & (np.sign(b.p[:, 0]) == s)]
        yield s, ear[ear[:, 1] < ear[:, 1].min() + .07].mean(0) + (s * .02, -.02 - drop, .02)


def necklace(b, down, size, material, count=60, back=7., lift=.05, squash=(1, 1, 1), start=-180, end=180, on=None, name="beads"):
    t = np.linspace(start, end, count, endpoint=end - start < 360)
    d = down - back * smooth(20, 120, np.abs(t))
    st.balls(name, on(t, d, lift) if on else b.trunk.at(t, d, lift), size, material, squash=squash)


def laurel(b, material, y=.62, tilt=.16, leaves=17, size=.30, lift=.05, berries=None, gap=6.):
    """A wreath, open at the front"""
    rng = np.random.default_rng(4)
    for s in (1, -1):
        for k in range(leaves):
            turn = s * (gap + k * (165. - gap) / leaves)
            for layer in (0, 1):
                p = b.ring([turn + s * layer * 3], y + (.07 if layer else -.03), lift + .02 * layer, tilt)[0]
                q = b.ring([turn - s * 5], y, lift, tilt)[0]
                fwd = unit(q - p + 1e-6)
                out = unit((p - b.head.centre) * (1, 0, 1))
                way = unit(fwd + (0, .75 if layer else -.10, 0) + out * rng.uniform(.10, .35))
                side = unit(np.cross(way, out))
                u = np.linspace(0, 1, 9)
                g = np.array([[p + way * size * v + side * j * size * .19 * np.sin(np.pi * v ** .8) + out * (.05 * v - .02 * abs(j)) for j in (-1, 0, 1)] for v in u])
                st.grid("leaf", g, material, levels=1, thickness=.008)
            if berries and k % 2:
                st.balls("berry", [p + out * .05], .03, berries)


def pattern_cloth(name, ground, figure, gold=False, **kw):
    return st.cloth(name, ground, pattern=("figure", figure, gold), **kw)


def repeat(kind, scale=3.2, skew=.35):
    """Woven patterns as attributes for garments: takes (turn, down, points)"""
    def f(t, d, p):
        u = np.radians(t) * 1.55 * scale
        v = np.radians(d) * 1.6 * scale
        if kind == "check":
            a, c = u % 1, v % 1
            return np.clip(((a < .36).astype(float) + (c < .36)) * .5 + .35 * ((np.abs(a - .7) < .04) | (np.abs(c - .7) < .04)), 0, 1)
        if kind == "stripe":
            return smooth(.35, .45, np.abs(v % 1 - .5) * 2)
        if kind == "rosette":
            row = np.floor(v)
            a, c = (u + .5 * (row % 2)) % 1 - .5, v % 1 - .5
            r, w = np.hypot(a, c), np.arctan2(a, c)
            return np.clip(smooth(.36 + .05 * np.cos(8 * w), .30 + .05 * np.cos(8 * w), r) - smooth(.12, .08, r) * .8, 0, 1)
        if kind == "diamond":
            a, c = (u + v) % 1 - .5, (u - v) % 1 - .5
            return np.clip(np.maximum(gauss(np.abs(a) - .5, .06), gauss(np.abs(c) - .5, .06)) + gauss(np.hypot(a, c), .15), 0, 1)
        if kind == "damask":
            row = np.floor(v)
            a, c = (u + .5 * (row % 2)) % 1 - .5, v % 1 - .5
            leaf = smooth(.05, .0, np.abs(np.abs(a) - .26 * np.cos(np.pi * c) ** 2 * (1 - .4 * np.cos(6 * np.pi * c))) - .035)
            heart = smooth(.16, .11, np.hypot(a * 1.5, c + .05)) - smooth(.07, .04, np.hypot(a, c + .05))
            return np.clip(leaf + heart, 0, 1)
        if kind == "dots":
            a, c = u % 1 - .5, v % 1 - .5
            return smooth(.24, .17, np.hypot(a, c))
        raise KeyError(kind)
    return f


def band_figure(kind, count=40):
    """Patterns along a border: takes (along 0..1, across 0..1)"""
    def f(s, w):
        a = (s * count) % 1 - .5
        c = w - .5
        if kind == "greek":
            k = (s * count) % 1
            return (((k < .15) | (w > .85) | ((k < .75) & (np.abs(w - .22) < .09)) | ((np.abs(k - .72) < .08) & (w < .62)) | ((np.abs(w - .56) < .08) & (k > .36) & (k < .8)))).astype(float)
        if kind == "discs":
            return smooth(.36, .28, np.hypot(a, c * 1.1)) - smooth(.14, .08, np.hypot(a, c * 1.1))
        if kind == "zigzag":
            return smooth(.16, .08, np.abs(c - .36 * (np.abs(a) * 4 - 1)))
        if kind == "script":  # Reads as a line of angular writing, says nothing
            k = np.floor(s * count * 3)
            tall = np.sin(k * 12.9898) * 43758.5453 % 1
            x = (s * count * 3) % 1
            return np.clip(((x < .42) & (w < .28 + .62 * tall) & (w > .12)) * 1. + (np.abs(w - .17) < .07), 0, 1)
        if kind == "edge":
            return np.maximum(smooth(.10, .05, np.abs(w - .12)), smooth(.10, .05, np.abs(w - .88)))
        raise KeyError(kind)
    return f

"""The sitters. Each function builds one person, named after the leader in the ruleset. Sources: REFERENCES.md"""
import numpy as np

import ornament
import studio as st
from bust import Bust, gauss, unit
from head import smooth

SITTERS = {}


def sitter(name, **view):
    """`view`: height of the picture in dm, its centre, turn of the camera; `face`: height of the middle and size of the round crop in dm"""
    def add(f):
        SITTERS[name] = (f, dict(dict(height=4.3, centre=(0, -.55, -.4), turn=-28.), **view))
        return f
    return add


def rand(seed, n, *ranges):
    rng = np.random.default_rng(seed)
    return [rng.uniform(a, b, n) for a, b in ranges]


def over_the_top(start_turn, start_down, end_pitch, k=30):
    """Combed straight back: each way keeps to its own plane from front to back. `end_pitch`: 90 is above, 180 level behind"""
    from bust import Surface
    d = Surface.ray(start_turn, start_down)
    side, pitch = np.arcsin(np.clip(d[:, 0], -1, 1)), np.arctan2(d[:, 1], d[:, 2])
    t = np.linspace(0, 1, k)[None]
    m = pitch[:, None] * (1 - t) + np.radians(end_pitch)[:, None] * t
    side = side[:, None] * (1 - .35 * t ** 2)
    x, y, z = np.sin(side), np.cos(side) * np.sin(m), np.cos(side) * np.cos(m)
    return np.degrees(np.arctan2(x, z)), np.degrees(np.arccos(np.clip(y, -1, 1)))


def swept(start_turn, start_down, end_turn, end_down, k=26, bow=None):
    """Ways over the head from starts to ends, `bow` an extra (turn, down) in the middle"""
    t = np.linspace(0, 1, k)[None]
    a = start_turn[:, None] * (1 - t) + end_turn[:, None] * t
    b = start_down[:, None] * (1 - t) + end_down[:, None] * t
    if bow:
        a = a + np.asarray(bow[0]).reshape(-1, 1) * np.sin(np.pi * t)
        b = b + np.asarray(bow[1]).reshape(-1, 1) * np.sin(np.pi * t)
    return a, b


@sitter("Sejong", centre=(0, -.35, -.4), height=4.5)
def sejong():
    b = Bust(sex="male", age=44, ancestry={"asian": 1}, weight=.62, muscle=.45, skin="#e2b893", lips="#b87a6a", flush=.45, eyes="#3a2416", wrinkles=.20, lashes=.2, scalp=([(0, .66), (42, .52), (54, .36), (63, .14), (71, -.08), (80, -.14), (100, -.1), (140, -.45), (180, -.55)], "#2a2320"),
             shape={"head-round": .45, "head-fat": .40, "cheek-volume": .35, "cheek-bones": .25, "eye-scale": .15, "eye-eyefold": .15, "nose-scale-horiz": -.1, "nose-scale-vert": .2, "nose-volume": .15, "mouth-scale-horiz": .2, "chin-width": .15, "eyebrows-trans": -.3, "neck-scale-vert": -.4, "neck-scale-horiz": .1},
             expression={"mouth-compression": .3, "mouth-corner-puller": .05, "eyebrows-left-inner-up": .6, "eyebrows-right-inner-up": .6, "mouth-corner-puller": .3}, gaze=(-20, 1))
    ink = st.hair_material("#17120f", rough=.3)
    b.brows("#17120f", points=((.10, .15), (.22, .155), (.38, .145), (.53, .085)), width=.034, count=260, radius=.0021)
    b.grow("moustache", lambda p: b.beard_area(p, moustache=1), 300, lambda r: .16 + .6 * np.abs(r[:, 0]),
           lambda p, t, r: np.stack([np.sign(r[:, 0]) * (1.5 - 1.1 * t), -.55 - 1.2 * t + 0 * p[:, 0], .25 - .2 * t + 0 * p[:, 0]], 1), ink, lift=.018, rise=.2, clump=.35, radius=.0026)
    b.grow("goatee", lambda p: b.beard_area(p, chin=.8, soul=1) * (np.abs(p[:, 0]) < .13), 330, .50,
           lambda p, t, r: np.stack([-r[:, 0] * 1.6 * t, -1 + 0 * p[:, 0], .30 - .35 * t + 0 * p[:, 0]], 1), ink, lift=.03, rise=.4, clump=.5, radius=.0026)

    side = lambda s: smooth(44, 54, np.abs(b.skull_angles(s)[0]))
    b.grow("temples", lambda p: b.hairline([(0, .62), (42, .50), (54, .34), (63, .10), (71, -.12), (80, -.16), (100, -.1), (140, -.45), (180, -.55)])(p) * side(p), 11000, .5,
           lambda p, t, r: np.stack([0 * p[:, 0], .9 + 0 * p[:, 0], -.5 + 0 * p[:, 0]], 1), ink, lift=.045, rise=.10, hug=.9, clump=.25, radius=.0036)
    # Ikseongwan: the king's black silk cap, a low front and a higher back, with two wings standing up behind
    silk = st.cloth("silk", "#141318", rough=.42, sheen=.5, weave=160, strength=.2)
    turn = np.linspace(-180, 180, 96, endpoint=False)
    low = b.ring(turn, .56, .035, tilt=.09)
    rows = [low + (0, h, 0) for h in np.linspace(0, .30, 8)]
    c = low.mean(0)
    for s in np.linspace(.12, 1, 12):   # rounded top of the lower step
        rows.append(c + (rows[7] - c) * (1 - s ** 2.2 * .98, 1, 1 - s ** 2.2 * .98) + (0, .30 * np.sin(s * np.pi / 2), 0))
    st.grid("cap", np.array(rows), silk, wrap_v=True, levels=1)
    back = []
    for s in np.linspace(0, 1, 16):     # the higher step, set back
        h = .22 + .80 * np.sin(min(1, s * 1.35) * np.pi / 2) ** .8
        k = .90 * (1 - max(0, s - .55) ** 2 / .45 ** 2 * .97)
        q = c + (low - c) * (k, 0, k * .74) + (0, h, -.24)
        q[:, 1] += (low - c)[:, 1] + .05 * (np.abs(np.sin(np.radians(turn)))) * (s > .5)
        back.append(q)
    st.grid("crown", np.array(back), silk, wrap_v=True, levels=1)
    trim = st.cloth("trim", "#2a2830", rough=.3, sheen=.6)
    st.tube("band", low + (0, .035, 0), .026, trim, n=120, closed=True, flat=.5)
    gauze = st.cloth("gauze", "#1b1a20", rough=.35, sheen=.8, weave=240, strength=.4)
    for s in (1, -1):
        u = np.linspace(0, 1, 24)
        leaf = np.array([[(s * (.30 + .22 * a + w * .19 * np.sin(np.pi * min(1, a * .92 + .08)) ** .7), .75 + 1.02 * a, -1.62 - .10 * a - .06 * w * w) for w in np.linspace(-1, 1, 9)] for a in u])
        st.grid("wing", leaf, gauze, thickness=.012, levels=1)
        st.tube("wingrim", np.concatenate([leaf[:, 0], leaf[::-1, -1]]), .014, trim, n=80, sides=8)
    # Gonryongpo: red silk with gold dragon medallions on chest and shoulders over a white collar
    white = st.cloth("white", "#efe9dc", rough=.7)
    b.garment("inner", white, top=[(0, 25), (40, 23), (90, 21), (180, 20)], bottom=60, lift=.045, folds=.0, thickness=.03)
    red = st.cloth("red", "#b3151b", rough=.46, sheen=.4, weave=150)
    on = b.garment("robe", red, top=[(0, 32), (40, 28), (90, 25), (180, 23)], bottom=128, lift=.13, folds=.022, fold_count=7, drape=.18, blur=9)
    edge = [(t, np.interp(abs(t), (0, 40, 90, 180), (32, 28, 25, 23))) for t in np.linspace(-180, 180, 40)]
    st.tube("collar", on(*np.array(edge[:-1]).T, .0), .036, st.cloth("redtrim", "#8f1015", rough=.4), n=140, closed=True, flat=.7)
    dragon = ornament.dragon_roundel()
    gold = st.cloth("medal", "#a8141a", pattern=("gold", "#e0b04c", True), rough=.5, weave=170)
    for turn0, down0, size in ((0, 68, 23), (78, 50, 19), (-78, 50, 19)):
        u, v = np.meshgrid(np.linspace(-1, 1, 200), np.linspace(-1, 1, 200), indexing="ij")
        r, a = np.maximum(np.abs(u), np.abs(v)), np.arctan2(v, u)   # square grid to disc
        x, y = r * np.cos(a), r * np.sin(a)
        q = on(turn0 + x * size / np.sin(np.radians(down0)), down0 - y * size, .012)
        st.grid("medallion", q[:, ::-1], gold, thickness=.008, attributes={"gold": ornament.sample(dragon, x[:, ::-1] / 2 + .5, y[:, ::-1] / 2 + .5)})


@sitter("George Washington", centre=(0, -.70, -.4), height=4.6)
def washington():
    b = Bust(sex="male", age=60, weight=.58, muscle=.55, skin="#e6b698", lips="#bb7d70", flush=.70, under=(.06, "#141216"), eyes="#66747c", wrinkles=.26, stubble=.10, stubble_colour="#8f949c", lashes=.18,
             shape={"head-rectangular": .7, "head-square": .55, "head-fat": .12, "nose-greek": .55, "eye-push1": -.3, "eyebrows-trans-forward": .25, "neck-scale-horiz": -.6, "eyebrows-trans": -.6, "eyebrows-angle": -.5, "head-scale-vert": .35, "forehead-scale-vert": .2, "nose-scale-vert": .75, "nose-scale-depth": .35, "nose-hump": .1, "nose-width1": .7, "nose-width2": .6,
                    "nose-width3": .35, "nose-volume": .45, "nose-point-width": .5, "mouth-scale-horiz": .55, "mouth-upperlip-height": -.5, "mouth-lowerlip-height": -.35, "mouth-philtrum-volume": .7,
                    "mouth-angles": -.45, "chin-height": .4, "chin-width": .5, "chin-prominent": .2, "chin-bones": .5, "cheek-volume": .2, "neck-double": .2, "eye-eyefold": -.45, "eye-bag": .5, "eye-scale": .18},
             scalp=([(0, .78), (30, .76), (50, .62), (62, .40), (72, .12), (84, -.1), (100, -.1), (140, -.4), (180, -.5)], "#cfc8bd"),
             expression={"mouth-compression": .4, "eyebrows-left-down": .05, "eyebrows-right-down": .05, "eyebrows-left-inner-up": .25, "eyebrows-right-inner-up": .25}, gaze=(-20, 1))
    b.brows("#8f7c68", points=((.10, .125), (.22, .125), (.37, .105), (.50, .04)), width=.034, count=210, second="#d8d2c8", share=.35, radius=.0020)
    white = st.hair_material("#dedad1", "#b3aca2", .22, rough=.45)
    line = [(0, .76), (18, .75), (34, .66), (46, .56), (56, .36), (64, .10), (72, -.08), (84, -.12), (100, -.1), (140, -.4), (180, -.5)]
    b.grow("scalp", b.hairline(line, .08), 34000, 1.4, lambda p, t, r: np.stack([.30 * np.sign(r[:, 0]) * (1 - 2 * t) + 0 * p[:, 0], .50 - 1.1 * t + 0 * p[:, 0], -1 + 0 * p[:, 0]], 1),
           white, lift=lambda r: .04 + .05 * smooth(.3, .9, r[:, 1]), rise=1., hug=.85, clump=.38, clumps=45, points=18, radius=.0036, frizz=.030)
    # The sides are frizzed out into a soft mass that covers the ears, tied behind
    n = 26000
    side, u, q = rand(3, n, (-1, 1), (0, 1), (0, 1))
    side = np.sign(side)
    start_turn, start_down = side * (60 + 10 * u + 12 * q), 52 + 48 * u
    ta, td = swept(start_turn, start_down, side * (146 + 18 * q), 74 + 46 * u + 6 * q, k=30)
    bulge = lambda t, d: .04 + .30 * np.sin(np.clip((np.abs(t) - 62) / 78, 0, 1) * np.pi) ** 1.3 * np.exp(-((d - 104) / 24) ** 2)
    b.hairdo("sides", ta, td, bulge, white, locks=54, groove=.07, depth=.16, wave=.035, waves=3.2, root=2.6, frizz=.034, radius=.0036)
    # A thinner veil of hair in front, so that the mass grows out of the temple instead of ending in an edge
    m = 5200
    va, vd = swept(side[:m] * (55 + 9 * u[:m]), 48 + 48 * q[:m], side[:m] * (128 + 24 * u[:m]), 70 + 50 * q[:m], k=26)
    b.hairdo("veil", va, vd, lambda t, d: .6 * bulge(t, d) + .012, white, depth=.05, frizz=.030, root=2.2, wave=.02, locks=40, groove=.02, radius=.0030)
    b.hairdo("fly", ta[::40], td[::40], lambda t, d: bulge(t, d) + .07, white, frizz=.055, depth=.05, radius=.0024)
    b.grow("flyaway", b.hairline(line), 500, 1.1, lambda p, t, r: np.stack([.3 * np.sign(r[:, 0]) + 0 * p[:, 0], .5 - t + 0 * p[:, 0], -1 + 0 * p[:, 0]], 1), white, lift=.16, rise=1.2, hug=.5, clump=0., frizz=.045, radius=.0022)
    h = b.head
    b.lock("queue", [(0, .1, -1.62), (0, -.4, -1.72), (0, -1., -1.62), (0, -1.7, -1.7)], [.28, .18, .13, .11], white, count=2600, twist=.6)
    black = st.cloth("ribbon", "#1b1a20", rough=.35, sheen=.5)
    for s in (1, -1):
        st.tube("bow", [(0, -.42, -1.80), (s * .24, -.24, -1.78), (s * .50, -.34, -1.62), (s * .26, -.54, -1.74), (0, -.42, -1.8)], .08, black, flat=.3)
    # Linen: a stock wound about the neck, and the frill of the shirt
    linen = st.cloth("linen", "#f1ece2", rough=.75, weave=150, strength=.25)
    turn = np.linspace(-180, 180, 160, endpoint=False)
    n0 = h.joints["neck"][1]
    rng = np.random.default_rng(5)
    rows = []
    for v in np.linspace(0, 1, 30):
        y = n0 - .66 + .78 * v - .13 * np.cos(np.radians(turn))
        fold = .020 * np.sin(v * 26 + 1.6 * np.sin(np.radians(turn) * 2 + 1)) + .010 * np.sin(v * 47 + 3 * np.sin(np.radians(turn)))
        rows.append(b.neck_ring(turn, y, .13 - .05 * v + fold - .05 * (v > .97)))
    st.grid("stock", np.array(rows), linen, wrap_v=True, levels=1)
    b.garment("shirt", linen, top=[(0, 21), (26, 23), (44, 60), (180, 70)], bottom=125, lift=.03, folds=.012, thickness=.02)
    waist = st.cloth("waistcoat", "#2a272d", rough=.42, sheen=.5, weave=160)
    vest = b.garment("vest", waist, top=[(0, 104), (5, 88), (11, 70), (20, 52), (60, 30), (180, 22)], bottom=127, lift=.07, folds=.012, thickness=.03)
    brass = st.metal("brass", "#b8934a", .3)
    w_ = np.linspace(-1, 1, 41)
    for layer, (wide, up) in enumerate(((.27, .10), (.17, .17))):   # The frill: gathered in the middle, its edges running in waves
        sheet = []
        for v in np.linspace(0, 1, 220):   # Long soft folds that fan out as they fall
            d = 27 + 66 * v
            half = np.degrees(wide * (.55 + .75 * v ** .7))
            wave = np.sin(w_ * (8.5 - 1.5 * layer) + 1.1 * np.sin(v * 5 + layer) + layer) * (.35 + .65 * v)
            hem = np.abs(w_) ** 2 * np.sin(v * 19 + 1.7 * (w_ > 0) + layer)
            sheet.append(b.trunk.at(half * w_ / max(.45, np.sin(np.radians(d))) + 1.2 * hem, d, up + .042 * wave + .030 * hem + .05 * (1 - np.abs(w_)) ** 2))
        st.grid("frill", np.array(sheet), linen, thickness=.006, levels=1)
    # Coat of black velvet: seams, cut-back front, covered buttons, a high turned collar
    coat = st.cloth("coat", "#141217", rough=.75, sheen=1., pile=.16, weave=150, strength=.2)
    lapel_line = [(0, 124), (8, 112), (15, 88), (22, 64), (30, 52), (45, 44), (60, 34), (85, 20), (180, 14)]
    seam = lambda t, d, s: -.035 * gauss(np.abs(t) - 66 - .12 * d, 1.6) - .03 * gauss(np.abs(t) - 104, 1.8)
    on = b.garment("coat", coat, top=lapel_line, bottom=130, lift=.15, folds=.055, fold_count=6, drape=.10, blur=7, thickness=.05, shape=seam, cols=420, rows=160)
    for s in (1, -1):
        b.strip("facing", on, [(s * 9, 120), (s * 15, 90), (s * 22, 64), (s * 31, 45)], [(s * 26, 122), (s * 36, 92), (s * 43, 68), (s * 44, 50)], coat, lift=.03, belly=.05, thickness=.045, across=14)
        p = np.array([on(s * k, d, .06) for k, d in ((30, 112), (34, 97), (38, 82), (40, 68))])
        st.balls("buttons", p, .058, st.cloth("button", "#3a343a", rough=.4, sheen=.8), squash=(1, 1, .6), subdivisions=3)
        st.tube("edge", [on(s * k, d, .055) for k, d in ((9, 120), (15, 90), (22, 64), (31, 45))], .014, coat, n=60)
    st.balls("vestbuttons", [vest(2, d, .02) for d in (108, 118)], .042, brass, squash=(1, 1, .6), subdivisions=3)
    rows = []
    tt = np.linspace(-138, 138, 120) + 180
    front = smooth(70, 138, np.abs(tt - 180))
    for y, l in ((-.55, .21), (-.3, .19), (-.02, .19), (.14, .22), (.15, .27), (.02, .33), (-.18, .38), (-.42, .42)):
        rows.append(b.neck_ring(tt, n0 + y - .66 * front, l + .03 * front + .012 * np.sin(np.radians(tt) * 7 + y * 9)))
    st.grid("collar", np.array(rows), coat, thickness=.035, levels=2)


@sitter("Montezuma I", centre=(0, -.40, -.4), height=4.4)
def montezuma():
    b = Bust(sex="male", age=48, ancestry={"asian": .5, "caucasian": .5}, weight=.45, muscle=.62, skin="#b0754c", lips="#93594a", flush=.45, eyes="#2e1c11", wrinkles=.42, lashes=.2,
             shape={"head-oval": .2, "nose-hump": 1., "nose-scale-depth": .6, "head-rectangular": .5, "head-square": .2, "eye-scale": .2, "nose-scale-vert": .35, "nose-point": -.5, "nose-width2": .3, "cheek-bones": .9, "cheek-volume": -.45, "eyebrows-trans": -.4, "mouth-scale-horiz": .2, "mouth-lowerlip-volume": .3, "chin-prominent": .1},
             expression={"mouth-compression": .5, "eyebrows-left-down": .3, "eyebrows-right-down": .3}, gaze=(-20, 1))
    black = st.hair_material("#120d0b", rough=.28)
    b.brows("#120d0b", points=((.09, .11), (.21, .125), (.37, .12), (.51, .06)), width=.038, count=400, radius=.0024)
    b.grow("goatee", lambda p: b.beard_area(p, chin=.35) * (np.abs(p[:, 0]) < .14), 420, .34, lambda p, t, r: np.tile([0, -1., .15], (len(p), 1)), black, lift=.02, rise=.4, clump=.5, radius=.0026)
    n = 42000
    a, d = rand(1, n, (-180, 180), (2, 60))
    end = np.where(np.abs(a) < 48, 62 + 4 * gauss(a, 40), 0)
    front = np.abs(a) < 48
    ta, td = swept(a[front], np.minimum(d[front], 40), a[front], end[front], k=20)
    b.hairdo("fringe", ta, td, lambda t, q: .07 + .04 * smooth(20, 60, q), black, locks=60, groove=.02)
    h = b.head
    # Straight, to the shoulders
    rest = np.where(~front)[0]
    q = b.skull.at(a[rest], d[rest], .06)
    rng = np.random.default_rng(3)
    paths = [q]
    deep = rng.random(len(rest))
    sign = np.sign(a[rest])
    for i in range(24):
        q = q.copy()
        t = np.radians(a[rest])
        ring = np.stack([h.centre[0] + np.sin(t) * .93, 0 * t, h.centre[2] + np.cos(t) * 1.02 - .06], 1)
        if i < 12:
            down = d[rest] + (92 - d[rest]) * (i + 1) / 12
            q = b.skull.at(a[rest], down, .07 + .03 * deep)
            out = np.hypot(q[:, 0], q[:, 2] - h.centre[2]) < .9
            q[:, 0] = np.where(np.abs(a[rest]) < 100, sign * np.maximum(np.abs(q[:, 0]), .82 * smooth(20, 80, down) * np.abs(np.sin(t))), q[:, 0])
        else:
            q[:, 1] -= .125
            q[:, 0] *= 1.006
        paths.append(q)
    paths = np.stack(paths, 1) + .016 * np.cumsum(rng.normal(size=(len(rest), 25, 3)), 1) / 5
    # Locks that part and move, uneven at the ends, a few hairs astray
    lock = np.argsort(np.argsort(a[rest])) * 70 // len(rest)
    s = np.linspace(0, 1, 25)[None] ** 1.5
    phase, reach = rng.random(71)[lock], rng.uniform(-.14, .10, 71)[lock] + rng.normal(0, .035, len(rest))
    paths[..., 0] += .040 * s * np.sin(2 * np.pi * (1.3 * s + phase[:, None])) + s * .05 * (phase[:, None] - .5)
    paths[..., 2] += .050 * s * np.cos(2 * np.pi * (1.1 * s + phase[:, None]))
    paths[..., 1] += s ** 3 * reach[:, None]
    stray = rng.random(len(rest)) < .012
    paths[stray] += s[..., None] * rng.normal(0, .10, (stray.sum(), 1, 3))
    st.strands("long", paths, .0038, black)
    # Xiuhuitzolli: the pointed diadem in turquoise mosaic, tied at the back with a red knot
    stone = ornament.mosaic("turquoise", "#2fa6a0", "#7fd3c4", 24.)
    gold = st.metal()
    turn = np.linspace(-120, 120, 121)
    low = b.ring(turn, .60, .09, tilt=.16)
    rows = []
    peak = .10 + .74 * np.clip(1 - np.abs(turn) / 95, 0, 1) ** 1.25
    for s in np.linspace(0, 1, 26):
        q = low.copy()
        q[:, 1] += peak * s
        q[:, 2] += -.10 * s * peak + .10 * np.sin(np.pi * s) * peak * .4
        q[:, 0] *= 1 - .06 * s * peak
        rows.append(q)
    rows = np.array(rows)
    st.grid("diadem", rows, stone, thickness=.035, levels=1)
    st.tube("rim", rows[-1] + (0, 0, .01), .026, gold, n=160, sides=8)
    st.tube("rim2", rows[0] + (0, .01, .01), .030, gold, n=160, sides=8)
    disc = rows[9, 60] + (0, 0, .06)
    st.balls("disc", [disc], .12, gold, squash=(1, 1, .25), subdivisions=4)
    st.balls("jade", [disc + (0, 0, .03)], .065, st.gem("jade", "#1f7a55"), squash=(1, 1, .4), subdivisions=3)
    crimson = st.cloth("crimson", "#a3202a", rough=.7)
    st.tube("tie", b.ring(np.linspace(110, 250, 30), .55, .13, tilt=.08), .05, crimson, n=60, flat=.4)
    for s in (1, -1):
        st.tube("knot", [(0, .62, -1.86), (s * .24, .85, -1.92), (s * .46, .70, -1.86), (s * .22, .52, -1.86), (0, .62, -1.86)], [.05, .09, .09, .05], crimson, flat=.35)
        st.tube("ends", [(s * .05, .60, -1.88), (s * .22, .1, -1.95), (s * .30, -.6, -1.90)], [.05, .10, .12], crimson, flat=.25)
        # Ear spools
        ear = b.p[(b.m["ears"] > .5) & (np.sign(b.p[:, 0]) == s)]
        lobe = ear[ear[:, 1] < ear[:, 1].min() + .10].mean(0) + (s * .10, -.05, .02)
        a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        for r, w, m in ((.15, .035, gold), (.095, .03, stone)):
            st.tube("spool", np.stack([lobe[0] + s * (.05 if m is gold else .07) + 0 * a, lobe[1] + r * np.cos(a), lobe[2] + r * np.sin(a)], 1), w, m, n=48, closed=True)
        st.balls("spoolmid", [lobe + (s * .06, 0, 0)], .07, st.gem("jade2", "#1f7a55"), squash=(.5, 1, 1), subdivisions=3)
    # Nose ornament of turquoise and a gold labret
    nose = h.nose + (0, -.115, -.15)
    st.tube("nosebar", [nose + (-.17, -.07, -.01), nose + (-.08, -.04, .05), nose + (0, 0, .06), nose + (.08, -.04, .05), nose + (.17, -.07, -.01)], [.010, .036, .026, .036, .010], stone, sides=14)
    lip = np.array([0, h.mouth[1] - .15, 0])
    lip[2] = b.front([(0, lip[1])])[0][0, 2]
    st.balls("labret", [lip + (0, 0, .02)], .045, gold, squash=(1, 1, .5), subdivisions=3)
    st.tube("labret2", [lip, lip + (0, -.01, .09), lip + (0, -.05, .13)], [.026, .022, .016], gold)
    # Collar of gold bells and jade beads
    jade = st.gem("beads", "#2c9a72")
    for row, (down, size, m, count) in enumerate(((38, .060, jade, 54), (43, .048, gold, 66), (48, .066, jade, 58))):
        t = np.linspace(-180, 180, count, endpoint=False)
        st.balls("beads", b.trunk.at(t, down - 7 * smooth(20, 120, np.abs(t)), .06), size, m)
    t = np.linspace(-75, 75, 23)
    st.balls("bells", b.trunk.at(t, 54 - 6 * smooth(20, 120, np.abs(t)), .07), .055, gold, squash=(1, 1.6, 1))
    # Tilmatli: the blue cloak of rulers, with a net of diamonds and a dot in each, knotted on the right shoulder

    def net(t, d, p):
        u, v = p[..., 0] * 3.4 + p[..., 2] * 2.2, p[..., 1] * 3.4 - .4 * p[..., 2]
        a, c = (u + v) % 1 - .5, (u - v) % 1 - .5
        line = np.maximum(gauss(np.abs(a) - .5, .07), gauss(np.abs(c) - .5, .07))
        return np.clip(line + gauss(np.hypot(a, c), .13), 0, 1)
    blue = st.cloth("blue", "#1f7f93", pattern=("net", "#e9e2cc", False), rough=.8, weave=110)
    line = [(-180, 34), (-130, 38), (-95, 42), (-70, 40), (-50, 50), (-25, 66), (0, 68), (30, 62), (60, 48), (90, 37), (130, 32), (180, 34)]
    on = b.garment("cloak", blue, top=line, bottom=130, lift=.13, folds=.05, fold_count=8, drape=.15, blur=8, cols=420, rows=200, attributes={"net": net})
    band = st.cloth("band", "#a3202a", pattern=("eyes", "#f0e2b8", False), rough=.7)
    pts = [(t, d) for t, d in line[1:-1]]
    b.strip("border", on, pts, [(t, d + 7) for t, d in pts], band, n=300, across=14, lift=.015,
            attributes={"eyes": lambda s, w: gauss(np.hypot((s * 44) % 1 - .5, (w - .5) * 1.1), .22) - gauss(np.hypot((s * 44) % 1 - .5, (w - .5) * 1.1), .09)})
    k = on(-72, 40, .06)
    st.balls("knotball", [k], .19, blue, squash=(1.1, .8, .9), subdivisions=3)
    for q in ((-.10, -.55, .30), (-.42, -.45, .18)):
        st.tube("knotend", [k, k + np.array(q) * .5 + (0, .08, .08), k + np.array(q)], [.10, .13, .19], blue, flat=.35)


@sitter("Catherine", centre=(0, -.10, -.4), height=5.0, face=(.72, 3.7))
def catherine():
    b = Bust(sex="female", age=50, weight=.9, muscle=.4, skin="#ecc8b4", lips="#c56a62", flush=.6, eyes="#75868c", wrinkles=.20, rouge=.40, lashes=.35,
             scalp=([(0, .80), (30, .78), (55, .55), (75, .30), (95, .05), (130, -.4), (180, -.6)], "#8f8880"),
             shape={"head-oval": .3, "head-square": .25, "head-fat": .55, "cheek-volume": .3, "eye-scale": .25, "nose-scale-vert": .45, "nose-width2": .2, "eyebrows-trans": -.3, "mouth-scale-vert": -.1, "nose-scale-depth": .2, "nose-hump": .15, "chin-prominent": .3, "chin-width": .2, "neck-double": .5, "forehead-scale-vert": .2,
                    "mouth-scale-horiz": .05},
             expression={"mouth-corner-puller": .35, "mouth-compression": .2}, gaze=(-20, 1))
    b.brows("#6d5a4c", points=((.10, .135), (.22, .165), (.37, .16), (.51, .095)), width=.026, count=260, radius=.0021)
    grey = st.hair_material("#b9b1a8", "#e8e2d8", .35, rough=.42)
    # Powdered hair combed up over a roll and pinned high at the back
    n = 30000
    a, w = rand(1, n, (-125, 125), (0, 1))
    line = np.interp(np.abs(a), (0, 25, 45, 65, 80, 100, 125), (52, 53, 62, 80, 94, 104, 116))
    sa, sd = a, line - 2 + 0 * w

    def lift(t, d):
        up = np.interp(np.abs(t), (0, 60, 100, 180), (.52, .42, .22, .30))
        edge = np.interp(np.abs(t), (0, 25, 45, 65, 80, 100, 125, 180), (52, 53, 62, 80, 94, 104, 116, 120))
        return .02 + up * np.sin(np.clip((edge - d) / 42, 0, 1) * np.pi / 2) ** .75
    ta, td = over_the_top(sa, sd, 125 + 20 * w, k=34)
    b.hairdo("comb", ta, td, lift, grey, locks=90, groove=.05, depth=.09, wave=.012, waves=2.5, radius=.0042)
    a2, w2 = rand(2, 20000, (84, 276), (0, 1))
    ta, td = swept(a2, np.full(len(a2), 118.), a2 * .4 + 108, 20 + 10 * w2, k=26)
    b.hairdo("back", ta, td, lambda t, d: .26 + 0 * d, grey, locks=40, groove=.05, radius=.0042)
    for i, (x, y, z) in enumerate([(.30, 1.42, -1.25), (-.30, 1.42, -1.25), (0, 1.52, -1.45), (.40, 1.10, -1.60), (-.40, 1.10, -1.60), (0, 1.08, -1.78), (.50, .70, -1.62), (-.50, .70, -1.62)]):
        s = np.sign(x) or 1
        w = np.linspace(0, 2 * np.pi * 1.6, 20)
        roll = np.stack([x + s * .03 * w / 6, y + .13 * np.cos(w) * (1 - w / 20), z + .16 * np.sin(w) * (1 - w / 20)], 1)
        b.lock(f"roll{i}", roll, [.12, .15, .12], grey, count=2200, twist=.2, seed=i, radius=.0042, frizz=.02)
    # Ringlets on the shoulders
    for i, (s, z, x, y, end) in enumerate([(1, -.95, .72, -.1, -1.95), (1, -1.15, .78, 0, -2.35), (-1, -.95, .72, -.1, -1.75), (-1, -1.15, .78, 0, -2.2)]):
        b.lock(f"ringlet{i}", [(s * x, y, z), (s * (x + .02), y - .5, z + .05), (s * (x + .08), -1.25, z + .22), (s * (x + .16), end, z + .62)], [.10, .14, .15, .09], grey, count=2600, twist=2.6,
               curl=3.2, curl_size=.085, samples=80, seed=i, radius=.0042, frizz=.02)
    for s in (1, -1):   # Three soft rolls over the ear, where the ringlets begin
        for k in range(3):
            c0 = np.array([s * (.86 + .03 * k), .62 - .34 * k, -.98 - .02 * k])
            q = np.linspace(0, 2 * np.pi * 1.3, 18)
            roll = c0 + np.stack([s * .05 * np.sin(q / 2), .13 * np.cos(q) * (1 - q / 16), .17 * np.sin(q) * (1 - q / 16)], 1)
            b.lock(f"side{k}", roll, [.12, .16, .10], grey, count=2600, twist=.25, radius=.0040, frizz=.022, seed=60 + k)
    # Small crown of diamonds on a wreath of laurel
    silver, gold = st.metal("silver", "#e9e6df", .16, .15), st.metal()
    diamond = st.gem("diamond", "#eef4ff")
    c = np.array([0, 1.60, -.80])
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    circle = lambda r, y: np.stack([c[0] + r * np.sin(a), c[1] + y + 0 * a, c[2] + r * np.cos(a)], 1)
    st.tube("circlet", circle(.36, 0), .035, silver, n=80, closed=True)
    st.tube("circlet2", circle(.37, .10), .022, silver, n=80, closed=True)
    st.balls("stones", circle(.385, .05)[::2], .036, diamond)
    for k in range(8):
        w = 2 * np.pi * k / 8
        d = np.array([np.sin(w), 0, np.cos(w)])
        arch = [c + d * r + (0, y, 0) for r, y in ((.37, .10), (.43, .26), (.34, .42), (.16, .47), (.02, .42))]
        st.tube("arch", arch, .022, silver, n=30, sides=8)
        st.balls("archstones", st.spline(arch, 12) + (0, .022, 0), .026, diamond)
    top = c + (0, .50, 0)
    st.balls("orb", [top + (0, .02, 0)], .07, gold, subdivisions=3)
    st.tube("cross", [top + (0, .08, 0), top + (0, .26, 0)], .016, diamond, n=8)
    st.tube("cross2", [top + (-.065, .19, 0), top + (.065, .19, 0)], .016, diamond, n=8)
    leaf = st.plain("laurel", "#3f6a35", rough=.45, bumpy=.2)
    rng = np.random.default_rng(4)
    for s in (1, -1):
        for k in range(17):
            w = np.radians(s * (8 + k * 8.5))
            base = c + np.array([np.sin(w) * .50, -.10 - .012 * k, np.cos(w) * .50])
            way = unit(np.array([-s * np.cos(w) * .6, .55 + .3 * rng.normal(), s * np.sin(w) * .6]) * 1. + np.array([np.sin(w), 0, np.cos(w)]) * rng.uniform(-.1, .5))
            side = unit(np.cross(way, [np.sin(w), .3, np.cos(w)]))
            u = np.linspace(0, 1, 9)
            q = np.array([[base + way * .30 * v + side * j * .055 * np.sin(np.pi * v ** .8) + np.array([np.sin(w), 0, np.cos(w)]) * (.05 * v * v - .02 * abs(j)) for j in (-1, 0, 1)] for v in u])
            st.grid("leaf", q, leaf, levels=1, thickness=.006)
    # Ermine over a dress of silver brocade, the sash and star of her orders
    brocade = st.cloth("brocade", "#c9c9c4", rough=.35, sheen=.4, weave=60, strength=.35, metallic=.35)
    on = b.garment("dress", brocade, top=[(0, 74), (25, 71), (45, 62), (70, 56), (100, 50), (180, 40)], bottom=128, lift=.05, folds=.018, fold_count=12, blur=4)
    lace = st.cloth("lace", "#f3eee4", rough=.8, weave=60, strength=.6)
    t = np.linspace(-75, 75, 260)
    d = np.interp(np.abs(t), (0, 25, 45, 70, 100), (74, 71, 62, 56, 50))
    st.grid("lacing", np.array([on(t, d - 5 * v + 1.0 * v * np.abs(np.sin(np.radians(t * 14))), .02 + .035 * v * np.sin(np.radians(t * 28))) for v in np.linspace(-.2, 1, 9)]), lace, thickness=.006)
    sash = st.cloth("sash", "#2f6fae", rough=.4, sheen=.5, weave=170)
    b.strip("sash", on, [(52, 57), (30, 74), (5, 96), (-20, 118)], [(76, 58), (52, 80), (25, 104), (0, 126)], sash, lift=.03, belly=.03)
    fur = st.cloth("fur", "#f2ede2", rough=1., sheen=.8, strength=.05)
    edge = [(0, 125), (22, 108), (34, 84), (44, 62), (62, 47), (100, 39), (180, 34)]
    over = b.garment("mantle", fur, top=edge, bottom=130, lift=.20, folds=.035, fold_count=6, drape=.10, blur=9)
    hair = st.hair_material("#f4efe6", name="ermine", rough=.6)
    tail = st.hair_material("#15110f", name="tails")
    rng = np.random.default_rng(6)
    n = 52000
    t = rng.uniform(-110, 110, n)
    lo = np.interp(np.abs(t), [e[0] for e in edge], [e[1] for e in edge])
    d = lo + (128 - lo) * rng.random(n)
    q = over(t, d)
    out = unit(q - b.trunk.centre)
    way = unit(np.array([0, -1., 0]) + .5 * out + rng.normal(0, .25, (n, 3)))
    s = np.linspace(0, 1, 5)[None, :, None]
    st.strands("ermine", q[:, None] + (way[:, None] * s + out[:, None] * .5 * s * (1 - s)) * .13, .0036, hair)
    for t0, d0 in [(s * t, d) for s in (1, -1) for t, d in ((46, 72), (62, 60), (84, 52), (52, 92), (72, 80), (96, 70), (40, 104), (66, 104), (88, 94))]:
        p0 = over(t0, d0, .06)
        p1 = over(t0 + 1, d0 + 7, .09)
        p2 = over(t0 + 2, d0 + 13, .05)
        b.lock("tail", [p0, p1, p2], [.02, .05, .012], tail, count=420, twist=.2, samples=12, frizz=.03, radius=.0032)
    chain = np.array([over(t, np.interp(np.abs(t), [e[0] for e in edge], [e[1] for e in edge]) + 6, .09) for t in np.linspace(-62, 62, 21) if abs(t) > 25])
    st.balls("chain", chain, .085, gold, squash=(1, 1, .5), subdivisions=3)
    st.balls("chainstones", chain + unit(chain - b.trunk.centre) * .05, .042, diamond)
    # Pearls at the neck, a jewel on the breast, earrings
    pearl = st.plain("pearl", "#f3ebdf", rough=.18, coat=1., bumpy=0.)
    tt = np.linspace(-180, 180, 56, endpoint=False)
    st.balls("pearls", b.neck_ring(tt, b.head.joints["neck"][1] - .22 - .16 * np.cos(np.radians(tt)), .03), .042, pearl)
    j = on(0, 80, .06)
    st.balls("jewel", [j], .10, st.gem("ruby", "#9a1020"), squash=(.8, 1.1, .5), subdivisions=3)
    w = np.linspace(0, 2 * np.pi, 14, endpoint=False)
    st.balls("jewelring", j + np.stack([.12 * np.cos(w), .15 * np.sin(w), 0 * w], 1), .032, diamond)
    for s in (1, -1):
        ear = b.p[(b.m["ears"] > .5) & (np.sign(b.p[:, 0]) == s)]
        lobe = ear[ear[:, 1] < ear[:, 1].min() + .06].mean(0) + (s * .02, -.05, .02)
        st.balls("earring", [lobe, lobe + (0, -.09, 0)], [.030, .048], pearl)

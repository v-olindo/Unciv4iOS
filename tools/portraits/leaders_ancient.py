"""Sitters of the ancient world. Sources: REFERENCES.md"""
import numpy as np

import studio as st
import wardrobe as w
from bust import Bust, gauss, unit
from head import smooth
from leaders import sitter


@sitter("Ramesses II", centre=(0, -.42, -.4), height=4.5)
def ramesses():
    b = Bust(sex="male", age=30, ancestry={"caucasian": .6, "african": .4}, weight=.42, muscle=.68, skin="#9a6440", lips="#8c4e3c", flush=.2, eyes="#1d110a", kohl=1.,
             shape={"head-oval": .6, "nose-hump": .5, "nose-scale-vert": .3, "nose-scale-depth": .3, "nose-scale-horiz": -.1, "cheek-bones": .3, "mouth-lowerlip-volume": .4, "mouth-upperlip-volume": .3,
                    "eye-scale": .2, "mouth-scale-horiz": .1},
             expression={"mouth-corner-puller": .3}, gaze=(-14, 1))
    b.brows("#15100d", points=((.09, .165), (.21, .20), (.37, .20), (.56, .13)), width=.03, count=700, length=.09, radius=.0026)
    gold = w.gold()
    lapis = st.gem("lapis", "#1c3f94")
    # Nemes: pleated cloth of blue and gold over the head, spread behind the ears, falling in two lappets
    stripes = st.cloth("nemes", "#dba83f", pattern=("stripe", "#1d3f8f", False), rough=.42, sheen=.3, weave=60, metallic=.45)
    line = [(0, 71), (40, 73), (56, 80), (68, 98), (80, 116), (110, 126), (180, 130)]
    turn = np.linspace(-180, 180, 220, endpoint=False)
    edge = np.interp(np.abs(turn), *np.array(line, float).T)
    s = np.linspace(0, 1, 120)[:, None]
    down = edge[None] * (1 - s) + .5 * s
    wide = np.exp(-((np.abs(turn)[None] - 100) / 32) ** 2) * smooth(40, 118, down)
    r = b.skull.radius(np.broadcast_to(turn, down.shape), np.minimum(down, 100)) + .11 + .58 * wide
    rows = b.head.centre + b.skull.ray(np.broadcast_to(turn, down.shape), down) * r[..., None]
    k = (down / 4.6) % 1
    rows += b.skull.ray(np.broadcast_to(turn, down.shape), down) * (.012 * np.sin(2 * np.pi * down / 4.6))[..., None]
    st.grid("nemes", rows, stripes, wrap_v=True, levels=1, thickness=.03, attributes={"stripe": smooth(.40, .50, np.abs(k - .5) * 2)})
    for sgn in (1, -1):
        v = np.linspace(0, 1, 160)[:, None]
        u = np.linspace(-1, 1, 24)[None]
        x0 = .98 - .20 * v
        half = .36 - .06 * v
        y = -.36 - 2.1 * v
        base = np.stack([sgn * (x0 + half * u), y * np.ones_like(u), (-.86 + .95 * smooth(0, .75, v)) * np.ones_like(u) - .10 * u ** 2], -1)
        near = b.tree.query(base.reshape(-1, 3))[1]
        gap = np.einsum("ij,ij->i", base.reshape(-1, 3) - b.p[near], b.n[near]).reshape(base.shape[:2])
        base += b.n[near].reshape(base.shape) * np.clip(.16 - gap, 0, .8)[..., None]
        q = (v * 24) % 1
        st.grid("lappet", base, stripes, levels=1, thickness=.05, attributes={"stripe": smooth(.40, .50, np.abs(q - .5) * 2) * np.ones_like(u)})
    w.band(b, "browband", gold, .47, .60, .13, .07, .03, start=-64, end=64)
    # The cobra on the forehead
    f = b.skull.at(0, 67, .15)
    st.tube("cobra", [f + (0, -.05, .02), f + (0, .10, .14), f + (0, .30, .20), f + (0, .46, .16), f + (0, .50, .26)], [.05, .06, .085, .055, .035], gold, flat=.7)
    hood = np.array([[f + (x * .17 * np.sin(np.pi * v ** .8), .02 + .40 * v, .13 + .08 * v - .06 * x * x) for x in np.linspace(-1, 1, 11)] for v in np.linspace(.02, 1, 16)])
    st.grid("hood", hood, gold, thickness=.02, levels=1)
    st.balls("hoodgem", [f + (0, .18, .23), f + (0, .30, .25)], [.045, .035], lapis)
    # The braided beard of gods and kings
    c = b.head.chin + (0, 0, .16)
    st.tube("beard", [c + (0, .05, .10), c + (0, -.25, .12), c + (0, -.62, .17), c + (0, -.80, .27)], [.105, .115, .135, .12, .07], st.cloth("faience", "#1d3f8f", pattern=("ring", "#dba83f", True), rough=.3), n=90, sides=20,
            attributes={"ring": (np.sin(np.linspace(0, 1, 90) * 90) > .55)[:, None] * np.ones(20)})
    # Broad collar of tubular beads
    linen = st.cloth("linen", "#efe8d8", rough=.8, weave=120)
    on = b.garment("tunic", linen, top=[(0, 46), (90, 40), (180, 36)], bottom=128, lift=.05, folds=.012, fold_count=14)
    for i, (d, colour) in enumerate(zip(range(27, 71, 6), ("#dba83f", "#1d3f8f", "#c0452c", "#dba83f", "#2a9c94", "#1d3f8f", "#dba83f", "#c0452c"))):
        m = gold if colour == "#dba83f" else st.gem("b" + colour + str(i), colour)
        t = np.linspace(-180, 180, int(168 * np.sin(np.radians(d))), endpoint=False)
        back = 6 * smooth(30, 130, np.abs(t))
        o = b.trunk.at(t, d - back, .085)
        st.balls("collar", o, .056, m, squash=(.8, 1.35, .8))
    t = np.linspace(-180, 180, 160, endpoint=False)
    st.balls("drops", b.trunk.at(t, 73.5 - 6 * smooth(30, 130, np.abs(t)), .085), .045, gold, squash=(1, 1.7, 1))


@sitter("Augustus Caesar", centre=(0, -.55, -.4))
def augustus():
    b = Bust(sex="male", age=38, weight=.42, muscle=.58, skin="#d2a07e", lips="#a7614f", flush=.3, eyes="#7d8791", wrinkles=.22,
             shape={"head-invertedtriangular": .6, "nose-hump": .35, "nose-scale-vert": .2, "nose-greek": .3, "cheek-bones": .4, "cheek-volume": -.2, "chin-width": -.2, "mouth-scale-horiz": -.1, "eye-scale": .12,
                    "ear-wing": .3},
             scalp=([(0, .74), (25, .72), (44, .64), (54, .50), (62, .30), (70, .06), (78, -.14), (84, -.2), (100, -.1), (140, -.44), (180, -.55)], "#4a321e"),
             expression={"mouth-compression": .25, "eyebrows-left-down": .4, "eyebrows-right-down": .4}, gaze=(-14, 1))
    b.brows("#6a4a2c", points=((.08, .14), (.20, .16), (.36, .165), (.52, .10)), width=.042, count=420)
    hair = st.hair_material("#6b4a2b", "#8c6638", .3, rough=.36)
    w.short_hair(b, hair, [(0, .70), (25, .68), (44, .60), (54, .46), (62, .26), (70, .02), (78, -.18), (84, -.2), (100, -.1), (140, -.44), (180, -.55)], length=.36, count=38000, forward=.7, lift=.06, clump=.72, clumps=85, curl=.35, frizz=.006)
    for i, (turn, sway) in enumerate(((-26, .10), (-17, .10), (-8, .09), (1, -.10), (9, -.10), (18, -.10), (28, -.09))):   # The forked locks that identify every statue of his
        p = b.ring([turn], .86, .06)[0], b.ring([turn], .70, .07)[0], b.ring([turn + sway * 60], .56, .03)[0]
        b.lock(f"comma{i}", p, [.05, .075, .012], hair, count=420, twist=.15, frizz=.006, seed=i)
    leaf = st.metal("goldleaf", "#c99a35", .30, .3)
    w.laurel(b, leaf, y=.72, tilt=.12, leaves=17, size=.30, lift=.08, berries=w.gold(), gap=12)
    white = st.cloth("wool", "#e9e1cf", rough=.9, sheen=.5, weave=90, strength=.35)
    tunic = b.garment("tunic", white, top=[(0, 32), (90, 24), (180, 20)], bottom=128, lift=.06, folds=.02, fold_count=9)
    b.strip("clavus", tunic, [(20, 36), (17, 70), (15, 120)], [(29, 36), (25, 70), (22, 120)], st.cloth("clavus", "#5c1740", rough=.7), lift=.01)
    toga = st.cloth("toga", "#efe7d6", rough=.92, sheen=.6, weave=80, strength=.4)
    purple = st.cloth("purple", "#5c1740", rough=.75, sheen=.6)
    line = [(-180, 26), (-120, 46), (-95, 76), (-70, 96), (-40, 92), (-10, 72), (15, 52), (38, 36), (70, 26), (110, 23), (180, 24)]
    on = b.garment("toga", toga, top=line, bottom=130, lift=.16, folds=.05, fold_count=5, drape=.12, blur=7, seed=2)
    b.strip("praetexta", on, [(150, 24), (70, 26), (38, 36), (15, 52), (-10, 72), (-40, 92), (-70, 97)], [(150, 31), (75, 34), (46, 44), (24, 61), (0, 82), (-34, 102), (-68, 107)], purple, n=160, lift=.03, belly=.03)
    for i, k in enumerate((10, 20, 31, 43)):   # Folds from the left shoulder across the breast
        a = [(110, 26 + k * .3), (72, 32 + k * .6), (46, 46 + k * .8), (22, 66 + k * .9), (-8, 88 + k * .8), (-40, 108 + k * .5)]
        q = np.array(a, float)
        st.tube("fold", on(q[:, 0], q[:, 1], .02), [.05, .085, .10, .085, .05], toga, n=80, flat=.75)


@sitter("Nebuchadnezzar II", centre=(0, -.38, -.4), height=4.7)
def nebuchadnezzar():
    b = Bust(sex="male", age=48, ancestry={"caucasian": .85, "african": .15}, weight=.62, muscle=.62, skin="#b27f58", lips="#8f5040", flush=.25, eyes="#22140c", wrinkles=.40, kohl=.35,
             shape={"head-square": .2, "nose-hump": .75, "nose-scale-depth": .45, "nose-scale-vert": .25, "nose-volume": .2, "cheek-volume": .15, "eye-scale": .2}, stubble=.75, stubble_colour="#241a14",
             expression={"mouth-compression": .2}, gaze=(-14, 1))
    black = st.hair_material("#14100e", rough=.32)
    b.brows("#14100e", points=((.05, .15), (.19, .19), (.36, .195), (.54, .11)), width=.05, count=650)
    w.curled_beard(b, black, 1.12, .40, 10)
    # Hair in rows of curls to the shoulders
    for row in range(3):
        for i, turn in enumerate(np.linspace(100, 260, 14)):
            p = b.ring([turn], .15, .10 + .11 * row)[0]
            low = p * (1.10, 0, 1.0) + (0, -1.28 + .05 * row, -.05)
            b.lock(f"hair{row}{i}", [p, (p + low) / 2 + unit((p - b.head.centre) * (1, 0, 1)) * .10, low], [.045, .05, .045], black, count=260, twist=1., curl=11, curl_size=.05, samples=110, frizz=.004, seed=i + 40 * row)
    b.grow("nape", b.hairline([(0, 1.3), (60, .6), (72, .45), (80, .05), (90, -.1), (180, -.5)]), 9000, .25, lambda p, t, r: np.tile([0, -1., -.3], (len(p), 1)), black, lift=.03, hug=.8)
    # Pointed royal cap with a ribbon hanging behind
    felt = st.cloth("cap", "#e8dcc0", pattern=("figure", "#b9853a", True), rough=.6, weave=90)
    turn = np.linspace(-180, 180, 140, endpoint=False)
    foot = b.ring(turn, .58, .10, .12)
    c = foot.mean(0)
    s = np.linspace(0, 1, 50)
    rows = []
    for q in s:
        k = (1 - q) ** .62 * (1 - .18 * q) if q < .9 else (1 - q) ** .62 * .84
        rows.append(c + (foot - c) * (k, 1 - .5 * q, k) + (0, 1.02 * q ** .92 + .18 * smooth(.88, 1, q), -.10 * q))
    rows = w.clear(b, np.array(rows), .06)
    figure = lambda: np.clip(w.repeat("rosette", 2.2)(np.broadcast_to(turn, rows.shape[:2]), np.broadcast_to((s * 105)[:, None], rows.shape[:2]), rows) * (s[:, None] < .78) * (s[:, None] > .14), 0, 1)
    st.grid("cap", rows, felt, wrap_v=True, levels=1, attributes={"figure": figure()})
    gold = w.gold()
    band = w.band(b, "band", gold, .52, .72, .13, .12, .035)
    w.studs(band, .5, 26, .055, st.gem("lapis", "#1c4796"))
    st.balls("tip", [rows[-1].mean(0) + (0, .05, 0)], .075, gold, subdivisions=3)
    robe = st.cloth("robe", "#1f3f7d", pattern=("figure", "#d8a94a", True), rough=.7, weave=100)
    on = b.garment("robe", robe, top=[(0, 34), (90, 25), (180, 21)], bottom=128, lift=.12, folds=.0, drape=.14, blur=8, cols=420, rows=200, attributes={"figure": w.repeat("rosette", 3.6)})
    w.edging(on, [(0, 34), (90, 25), (180, 21)], 6, gold, lift=.02, belly=.02)
    shawl = st.cloth("shawl", "#8c2a22", rough=.85, sheen=.5, weave=80)
    a, e = [(170, 24), (90, 28), (50, 42), (16, 68), (-24, 98), (-52, 124)], [(170, 46), (104, 56), (72, 70), (44, 92), (6, 118), (-30, 134)]
    b.strip("shawl", on, a, e, shawl, n=120, across=20, lift=.05, belly=.05, thickness=.04)
    fringe = st.hair_material("#d8a94a", name="fringe", rough=.5)
    q = st.spline(a, 700)
    p = on(q[:, 0], q[:, 1], .10)
    way = unit(on(q[:, 0] - 6, q[:, 1] - 5, .10) - p)
    k = np.linspace(0, 1, 6)[None, :, None]
    rng = np.random.default_rng(0)
    paths = (p[:, None] + (way[:, None] + (0, -.35, 0) * k) * k * .22)[None] + rng.normal(0, .008, (12, len(p), 1, 3))
    st.strands("fringe", paths.reshape(-1, 6, 3), .005, fringe)
    for sgn, l in w.lobes(b):
        st.tube("ear", [l + (0, .02, 0), l + (sgn * .03, -.08, .03), l + (0, -.17, 0), l + (-sgn * .02, -.08, -.03)], [.02, .03, .045, .02], gold, closed=True)


@sitter("Darius I", centre=(0, -.42, -.4), height=4.6)
def darius():
    b = Bust(sex="male", age=45, weight=.52, muscle=.62, skin="#c08f68", lips="#96594a", flush=.3, eyes="#2f1d10", wrinkles=.35, kohl=.2,
             shape={"head-oval": .4, "nose-hump": 1., "nose-scale-depth": .55, "nose-scale-vert": .3, "nose-point": -.4, "cheek-bones": .35, "eye-scale": .15, "nose-scale-horiz": -.1}, stubble=.75, stubble_colour="#33221a",
             expression={"mouth-compression": .2, "eyebrows-left-down": .2, "eyebrows-right-down": .2}, gaze=(-14, 1))
    brown = st.hair_material("#2a1a11", rough=.32)
    b.brows("#2a1a11", points=((.07, .14), (.20, .18), (.37, .19), (.55, .10)), width=.05, count=620)
    w.curled_beard(b, brown, .92, .34, 9, .058)
    # Fringe of curls under the crown and the great bunch at the nape
    w.curls(b, brown, lambda p: b.hairline([(0, .46), (50, .42), (62, .22), (72, -.02), (84, -.2), (180, -.4)])(p) * smooth(.78, .7, p[:, 1]), 190, .085, seed=2)
    rng = np.random.default_rng(5)
    paths = []
    t = np.linspace(0, 1, 20)
    core = [(np.sin(a) * .98, y, b.head.centre[2] + np.cos(a) * 1.06) for a in np.radians(np.linspace(98, 262, 15)) for y in (-.15, -.45, -.75)]
    st.balls("core", core, .13, st.plain("core", "#1a100a", rough=.9), subdivisions=2)
    for i in range(620):
        u, v = rng.uniform(-1, 1), rng.uniform(0, 1)
        a = np.radians(180 + 88 * u)
        c = np.array([np.sin(a) * (.98 + .24 * np.sin(np.pi * v)), .12 - 1.10 * v, b.head.centre[2] + np.cos(a) * (1.06 + .28 * np.sin(np.pi * v)) - .02])
        n = unit(np.array([np.sin(a), .25 - .5 * v, np.cos(a)]))
        s = unit(np.cross(n, [0, 1, .1]))
        up = np.cross(n, s)
        for _ in range(70):
            q = rng.uniform(0, 1) + t * 2 * np.pi * 1.4
            r = .105 * (1 - .7 * t) * rng.uniform(.7, 1.05)
            paths.append(c + (r * np.cos(q))[:, None] * s + (r * np.sin(q))[:, None] * up + (.08 * t)[:, None] * n)
    st.strands("bunch", np.array(paths), .0038, brown, w.tip_tone(rng, len(paths)))
    # The battlemented crown of the king of kings
    gold = w.gold()

    def teeth(turn):
        k = (turn / 360 * 14) % 1
        return 1.04 + .24 * (np.abs(k - .5) < .30)
    rows = w.band(b, "crown", gold, .56, teeth, .16, .08, .05, n=720, flare=.06, levels=0)
    w.band(b, "crownlow", gold, .50, .60, .20, .08, .03)
    lapis, red = st.gem("lapis", "#1d4a9c"), st.gem("carnelian", "#b23a22")
    w.studs(rows, .30, 24, .065, lapis, squash=(1, 1, 1))
    w.studs(np.roll(rows, 15, 1), .30, 24, .045, red)
    w.cap(b, st.cloth("cap", "#6b1d4b", rough=.7), y=.72, tilt=.08, height=.45, lift=.08)
    purple = st.cloth("purple", "#5a1c56", pattern=("figure", "#dcae50", True), rough=.65, weave=110)
    on = b.garment("robe", purple, top=[(0, 40), (60, 30), (90, 26), (180, 22)], bottom=128, lift=.14, folds=.05, fold_count=9, drape=.2, blur=8, cols=420, rows=200, attributes={"figure": w.repeat("rosette", 2.7)})
    line = [(0, 40), (60, 30), (90, 26), (180, 22)]
    w.edging(on, line, 9, st.cloth("hem", "#e9ddc0", pattern=("figure", "#b03a26", False), rough=.7), n=420, across=16, lift=.03, belly=.015, attributes={"figure": w.band_figure("discs", 44)})
    t = np.linspace(0, 2 * np.pi, 80, endpoint=False)
    q = b.neck_ring(np.degrees(t), b.head.joints["neck"][1] - .42 - .22 * np.cos(t), .14)
    st.tube("torc", q, .065, gold, n=160, closed=True)
    for sgn, l in w.lobes(b):
        w.disc(l + (sgn * .02, -.10, .02), (sgn, 0, .4), .12, gold, None, lapis)


@sitter("Alexander", centre=(0, -.55, -.4))
def alexander():
    b = Bust(sex="male", age=28, weight=.42, muscle=.72, skin="#d6a27c", lips="#b2614f", flush=.4, eyes="#5c6e6a", wrinkles=.06,
             shape={"head-square": .2, "head-oval": .2, "nose-greek": .8, "nose-scale-vert": .15, "eye-scale": .3, "chin-prominent": .25, "mouth-lowerlip-volume": .4, "mouth-upperlip-volume": .3, "mouth-scale-horiz": -.1, "neck-scale-horiz": .2},
             expression={"mouth-part-later": .15}, gaze=(-14, 5))
    b.brows("#6e4a26", points=((.08, .14), (.20, .165), (.36, .16), (.52, .085)), width=.044, count=430)
    tawny = st.hair_material("#8a5a2a", "#b8823f", .35, rough=.34)
    line = [(0, .80), (18, .78), (36, .66), (50, .54), (60, .32), (68, .06), (76, -.22), (84, -.25), (100, -.1), (140, -.46), (180, -.6)]
    w.short_hair(b, tawny, line, length=.5, count=16000, lift=.09, rise=.9, clump=.8, clumps=70, curl=.5, frizz=.01, down=.6)
    rng = np.random.default_rng(3)
    # Leonine waves springing up from the parting over the forehead
    for i, (turn, side) in enumerate([(-6, -1), (4, 1), (-13, -1), (12, 1), (-21, -1), (21, 1), (-31, -1), (31, 1)]):
        p = b.ring([turn], .80, .02)[0]
        k = 1 - abs(turn) / 60
        b.lock(f"anastole{i}", [p, p + (side * .06, .19 * k + .04, .08), p + (side * .24, .21 * k + .02, .07), p + (side * .40, .02, -.02), p + (side * .47, -.22, -.12)], [.04, .075, .08, .06, .015], tawny, count=800, twist=.3, frizz=.012, seed=i)
    for i in range(84):   # A mane down to the nape
        turn, y = rng.uniform(50, 310), rng.uniform(-.1, 1.0)
        if y < .28 and (turn < 104 or turn > 256):
            continue
        p = b.ring([turn], min(y, .92), .05)[0]
        out = unit((p - b.head.centre) * (1, .3, 1))
        s = np.cross(out, [0, 1, 0]) * rng.choice([-1, 1])
        b.lock(f"mane{i}", [p, p + out * .13 + (0, -.10, 0) + s * .06, p + out * .13 + (0, -.28, 0) - s * .05, p + out * .06 + (0, -.44, 0) + s * .05], [.05, .09, .08, .012], tawny, count=420, twist=.3, frizz=.012, seed=i)
    w.band(b, "diadem", st.cloth("diadem", "#f0ead8", rough=.6), .70, .79, .12, .16, .02)
    # Linen cuirass with gorgon and shoulder flaps, purple cloak
    gold = w.gold()
    linen = st.cloth("linothorax", "#e6ddc6", rough=.8, weave=80, strength=.3)
    red = st.cloth("tunic", "#9a2a20", rough=.8)
    b.garment("tunic", red, top=[(0, 27), (90, 22), (180, 19)], bottom=80, lift=.04, folds=.01)
    on = b.garment("cuirass", linen, top=[(0, 44), (50, 36), (90, 28), (180, 24)], bottom=128, lift=.12, folds=0, drape=.03, blur=10, thickness=.06)
    key = st.cloth("key", "#e6ddc6", pattern=("figure", "#a5261f", False), rough=.7)
    for s in (1, -1):
        b.strip("flap", on, [(s * 88, 26), (s * 58, 40), (s * 34, 60), (s * 22, 78)], [(s * 62, 24), (s * 34, 38), (s * 14, 58), (s * 6, 78)], key, n=180, across=22, lift=.05, belly=.02, thickness=.06,
                attributes={"figure": lambda q, v: np.maximum(np.maximum(smooth(.10, .06, np.abs(v - .10)), smooth(.10, .06, np.abs(v - .90))), smooth(.18, .10, np.abs(v - .5 - .16 * np.sign(np.sin(q * 60)))) * (np.abs(v - .5) < .3))})
        st.balls("flapknob", [on(s * 14, 76, .14)], .06, gold, subdivisions=3)
    p = on(0, 96, .05)
    w.disc(p, (0, -.05, 1), .32, gold)
    st.balls("gorgon", [p + (0, 0, .07)], .17, gold, squash=(1, 1.1, .5), subdivisions=3)
    st.balls("gorgoneyes", [p + (x, .03, .15) for x in (-.06, .06)], .028, st.gem("onyx", "#111115"))
    for k in range(12):
        a = 2 * np.pi * k / 12
        st.tube("snake", [p + np.array([np.cos(a) * r + .03 * np.sin(r * 40), np.sin(a) * r + .03 * np.cos(r * 40), .09]) for r in (.14, .19, .24, .28)], [.024, .02, .016], gold, n=24, sides=8)
    cloak = st.cloth("cloak", "#4e1a5c", rough=.75, sheen=.7, weave=110)
    line = [(-180, 27), (-120, 32), (-90, 44), (-74, 76), (-66, 120), (-20, 129), (30, 128), (52, 100), (58, 64), (68, 38), (100, 27), (180, 26)]
    over = b.garment("cloak", cloak, top=line, bottom=130, lift=.24, folds=.07, fold_count=7, drape=.10, blur=7, seed=4)
    w.edging(over, line, 4, gold, lift=.01, n=300)
    q = over(66, 42, .06)
    w.disc(q, unit(q - b.trunk.centre), .16, gold, None, st.gem("garnet", "#8a1020"))


@sitter("Dido", centre=(0, -.50, -.4))
def dido():
    b = Bust(sex="female", age=30, ancestry={"caucasian": .85, "african": .15}, weight=.45, muscle=.42, skin="#cf9e78", lips="#a8483e", flush=.3, eyes="#3a2415", kohl=.75, rouge=.12,
             shape={"head-oval": .6, "nose-hump": .4, "nose-scale-vert": .2, "nose-scale-horiz": -.2, "eye-scale": .3, "mouth-lowerlip-volume": .4, "mouth-upperlip-volume": .3, "cheek-bones": .4, "chin-width": -.1},
             scalp=([(0, .74), (30, .70), (55, .50), (75, .25), (95, .0), (130, -.4), (180, -.6)], "#1c120d"), expression={"mouth-compression": .1}, gaze=(-14, 1))
    b.brows("#1c120d", points=((.08, .155), (.21, .195), (.37, .20), (.54, .12)), width=.032, count=460, radius=.0023)
    dark = st.hair_material("#1f130d", "#3a2416", .25, rough=.28)
    w.long_hair(b, dark, end=-2.3, front=62, width=1.18, wave=.055, waves=4.5, thickness=.14, count=34000)
    gold = w.gold()
    veil = st.cloth("veil", "#6a1a5e", pattern=("figure", "#dcae50", True), rough=.6, sheen=.9, weave=170, strength=.12)
    t = np.linspace(-1, 1, 160)
    sheet = []
    for q in np.linspace(0, 1, 60):
        lateral, pitch = np.radians(90 * t), np.radians(82 + 108 * min(1, q * 1.7))
        d = np.stack([np.sin(lateral), np.cos(lateral) * np.sin(pitch), np.cos(lateral) * np.cos(pitch)], 1)
        turn, down = np.degrees(np.arctan2(d[:, 0], d[:, 2])), np.degrees(np.arccos(np.clip(d[:, 1], -1, 1)))
        p = b.skull.at(turn, np.minimum(down, 96), .26)
        drop = max(0, q - .25) / .75
        p[:, 1] -= drop * 2.4 * smooth(.0, .5, np.abs(t) + drop * .8)
        p[:, 0] *= 1 + .42 * drop
        p[:, 2] -= .25 * drop
        p += unit((p - b.head.centre) * (1, 0, 1)) * (.07 * np.sin(22 * t + 3 * drop) * drop)[:, None]
        sheet.append(p)
    sheet = np.array(sheet)
    u, v = np.meshgrid(np.linspace(0, 1, 60), t, indexing="ij")
    st.grid("veil", sheet, veil, thickness=.012, levels=1, attributes={"figure": np.clip(smooth(.045, .02, np.abs(u - .04)) + smooth(.03, .015, np.abs(np.abs(v) - .96)) + smooth(.16, .10, np.hypot((u * 14) % 1 - .5, (v * 9) % 1 - .5)), 0, 1)})
    # Diadem with a disc and crescent, sign of Tanit
    rows = w.band(b, "diadem", gold, .66, lambda q: .80 + .16 * gauss(q, 26), .14, .14, .025, start=-104, end=104)
    f = rows[8, 70] + (0, 0, .05)
    w.disc(f, (0, .1, 1), .11, gold, None, st.gem("carnelian", "#b0301c"))
    a = np.linspace(np.pi * 1.12, np.pi * 1.88, 24)
    st.tube("crescent", np.stack([f[0] + .20 * np.cos(a), f[1] + .24 + .20 * np.sin(a), f[2] - .02 + 0 * a], 1), [.008, .04, .008], gold)
    w.studs(rows, .35, 16, .04, st.gem("lapis", "#1d4a9c"))
    for s, l in w.lobes(b):
        w.disc(l + (0, -.10, .03), (s * .8, 0, .7), .11, gold, None, st.gem("carnelian", "#b0301c"))
        st.balls("eardrops", [l + (x, -.29, .03) for x in (-.07, 0, .07)], .038, gold, squash=(1, 1.7, 1))
    dress = st.cloth("dress", "#efe6d2", rough=.8, sheen=.5, weave=100, strength=.3)
    line = [(0, 62), (30, 55), (55, 42), (85, 33), (180, 27)]
    on = b.garment("dress", dress, top=line, bottom=128, lift=.07, folds=.035, fold_count=15, drape=.05)
    w.edging(on, line, 6, st.cloth("hem", "#6a1a5e", pattern=("figure", "#dcae50", True), rough=.6), n=420, across=14, lift=.02, belly=.01, attributes={"figure": w.band_figure("zigzag", 60)})
    for d, size, m, count in ((33, .045, gold, 60), (39, .055, st.gem("lapis2", "#1d4a9c"), 54), (45.5, .055, st.gem("carn2", "#b0301c"), 60)):
        w.necklace(b, d, size, m, count, back=9)
    q = b.trunk.at(0, 53, .10)
    w.disc(q, (0, .2, 1), .14, gold, None, st.gem("lapis3", "#1d4a9c"))


@sitter("Boudicca", centre=(0, -.55, -.4))
def boudicca():
    b = Bust(sex="female", age=36, weight=.48, muscle=.62, skin="#e9bfa4", lips="#b4574a", flush=.65, eyes="#5b8a72", wrinkles=.12,
             shape={"head-square": .25, "head-oval": .3, "nose-scale-vert": .15, "nose-greek": .3, "cheek-bones": .5, "chin-prominent": .25, "chin-width": .15, "mouth-scale-horiz": .1, "eye-scale": .1},
             expression={"mouth-compression": .45, "eyebrows-left-down": .5, "eyebrows-right-down": .5}, gaze=(-14, 2),
             scalp=([(0, .78), (30, .74), (55, .52), (75, .25), (95, .0), (130, -.4), (180, -.6)], "#7a3010"))
    b.brows("#8a4218", points=((.08, .13), (.20, .165), (.36, .175), (.53, .10)), width=.036, count=380)
    red = st.hair_material("#a63c0e", "#cf6a22", .3, rough=.32)
    w.long_hair(b, red, end=-2.7, high=33, front=74, width=1.42, wave=.075, waves=4., thickness=.20, count=42000)
    for s in (1, -1):   # Two war braids in front
        p = b.ring([s * 56], .42, .10)[0]
        b.braid("braid", [p, p + (s * .10, -.55, .06), (s * .82, -1.15, -.10), (s * .74, -1.75, .42), (s * .66, -2.4, .72)], [.10, .12, .12, .11, .07], red, turns=7, count=420)
        st.tube("clasp", [(s * .67, -2.2, .69), (s * .66, -2.34, .73)], .10, w.gold(), n=10)
    gold = w.gold()
    # The great twisted torc
    n = b.head.joints["neck"][1]
    t = np.radians(np.linspace(16, 344, 200))
    ring = b.neck_ring(np.degrees(t), n - .46 - .26 * np.cos(t), .20)
    _, a, c = st.frames(ring)
    for k in range(5):
        q = np.linspace(0, 1, 200) * 2 * np.pi * 17 + k * 2 * np.pi / 5
        st.tube("torc", ring + .062 * (np.cos(q)[:, None] * a + np.sin(q)[:, None] * c), .042, gold, n=420, sides=8)
    for e in (ring[0], ring[-1]):
        st.balls("terminal", [e + (0, -.02, .03)], .15, gold, squash=(1, 1, 1), subdivisions=3)
    tunic = st.cloth("tunic", "#2f5a3a", rough=.9, sheen=.5, weave=70, strength=.35)
    line = [(0, 44), (45, 38), (90, 28), (180, 22)]
    on = b.garment("tunic", tunic, top=line, bottom=128, lift=.07, folds=.02, fold_count=8, drape=.05)
    w.edging(on, line, 6, st.cloth("hem", "#c9973a", pattern=("figure", "#7a2018", False), rough=.7), n=420, across=14, lift=.02, belly=.01, attributes={"figure": w.band_figure("zigzag", 56)})
    plaid = st.cloth("plaid", "#3f6b86", pattern=("figure", "#a33422", False), rough=.95, sheen=.6, weave=60, strength=.45)
    edge = [(-180, 27), (-120, 30), (-88, 40), (-66, 60), (-40, 94), (-10, 126), (20, 124), (38, 96), (52, 66), (70, 44), (100, 30), (180, 27)]
    over = b.garment("cloak", plaid, top=edge, bottom=130, lift=.22, folds=.06, fold_count=6, drape=.12, blur=7, seed=5, cols=420, rows=220, attributes={"figure": w.repeat("check", 3.4)})
    p = on(-2, 88, .22)
    st.tube("pin", [over(-44, 90, .05), p, over(36, 98, .05)], .035, gold)
    w.disc(p, (0, .1, 1), .24, gold, st.gem("enamel", "#a3221c"), st.gem("enamel2", "#1f5a7a"))


@sitter("Attila the Hun", centre=(0, -.42, -.4), height=4.5)
def attila():
    b = Bust(sex="male", age=45, ancestry={"asian": .8, "caucasian": .2}, weight=.62, muscle=.72, skin="#b58258", lips="#8f5444", flush=.4, eyes="#1f130b", wrinkles=.55,
             shape={"head-round": .4, "head-square": .4, "head-scale-horiz": .25, "nose-scale-horiz": .45, "nose-hump": -.3, "nose-scale-depth": -.2, "eye-scale": -.3, "cheek-bones": .7, "chin-width": .3, "neck-scale-horiz": .4},
             expression={"mouth-compression": .4, "eyebrows-left-down": .6, "eyebrows-right-down": .6}, gaze=(-14, 1))
    black = st.hair_material("#15100d", "#6d655d", .14, rough=.34)
    b.brows("#15100d", points=((.09, .13), (.21, .17), (.37, .18), (.53, .11)), width=.045, count=420)
    w.whiskers(b, black, .42, 1.5, 950, .0027)
    b.grow("chin", lambda p: b.beard_area(p, chin=.7, soul=1) * smooth(.24, .16, np.abs(p[:, 0])), 1000, .52, lambda p, t, r: np.stack([-r[:, 0] * 1.4 * t, -1 + 0 * p[:, 0], .3 - .3 * t + 0 * p[:, 0]], 1), black, lift=.04, rise=.4, clump=.6)
    b.grow("jaw", lambda p: b.beard_area(p, jaw=.4), 700, .16, lambda p, t, r: np.tile([0, -1., .1], (len(p), 1)), black, lift=.02, rise=.2)
    w.long_hair(b, black, end=-1.5, front=84, width=1.05, wave=.03, waves=3, thickness=.10, count=22000)
    # Pointed cap, felt and iron, with a brim of wolf fur
    felt = st.cloth("felt", "#7a2a1c", pattern=("figure", "#d2a24a", True), rough=.9, weave=70, strength=.35)
    turn = np.linspace(-180, 180, 140, endpoint=False)
    foot = b.ring(turn, .58, .10, .14)
    c = foot.mean(0)
    s = np.linspace(0, 1, 46)
    rows = np.array([c + (foot - c) * ((1 - q) ** .7, 1 - .6 * q, (1 - q) ** .7) + (0, 1.25 * q ** 1.05, -.08 * q) for q in s])
    rows = w.clear(b, rows, .07)
    k = (turn / 45) % 1
    st.grid("cap", rows, felt, wrap_v=True, levels=1, attributes={"figure": np.clip(smooth(.09, .05, np.abs(k - .5))[None] + smooth(.05, .02, np.abs(s - .42))[:, None], 0, 1)})
    iron = st.metal("iron", "#8b8d90", .3, .5)
    st.tube("spike", [rows[-1].mean(0) - (0, .16, 0), rows[-1].mean(0) + (0, .12, 0), rows[-1].mean(0) + (0, .32, 0)], [.13, .06, .012], iron)
    fur = st.hair_material("#5a4230", "#a08468", .35, name="fur", rough=.5)
    rng = np.random.default_rng(2)

    def pelt(roots, out, length, count_bend=(0, -.5, 0), radius=.0048):
        q = np.linspace(0, 1, 7)[None, :, None]
        way = unit(out + rng.normal(0, .34, out.shape))
        st.strands("pelt", roots[:, None] + (way[:, None] + np.array(count_bend) * q) * q * (length * rng.uniform(.6, 1.15, (len(roots), 1, 1))), radius, fur)
    a = rng.uniform(-180, 180, 24000)
    y = rng.uniform(0, 1, len(a))
    ringp = b.ring(np.arange(-180, 180, 2), .60, .16, .14)
    i = ((a + 180) / 2).astype(int) % 180
    base = ringp[i] + np.stack([0 * y, -.10 + .34 * y, 0 * y], 1)
    out = unit((ringp[i] - b.head.centre) * (1, 0, 1)) + np.stack([0 * y, y * 1.1 - .5, 0 * y], 1)
    w.band(b, "roll", st.cloth("pelt", "#4a3626", rough=1.), .52, .82, .14, .14, .06)
    pelt(base, unit(out), .22)
    # Lamellar armour under a fur mantle
    leather = st.cloth("leather", "#3a2417", rough=.7, weave=20)
    on = b.garment("under", leather, top=[(0, 30), (90, 24), (180, 20)], bottom=128, lift=.10, folds=0, drape=.08, blur=9)
    for row, d in enumerate(np.arange(48, 128, 9.5)):
        verts, faces = [], []
        for col, t0 in enumerate(np.arange(-62, 62, 7.2)):
            t0 = t0 + (row % 2) * 3.6
            quad = on(np.array([t0, t0 + 7.6, t0 + 7.6, t0 + 3.8, t0]), np.array([d - 6, d - 6, d + 3, d + 6.5, d + 3]), np.array([.02, .02, .09, .10, .09]))
            n0 = len(verts)
            verts += list(quad)
            faces.append(tuple(range(n0, n0 + 5))[::-1])
        st.mesh("plates", np.array(verts), faces, iron, thickness=.018, smooth=False)
    edge = [(0, 128), (24, 118), (40, 84), (56, 56), (80, 36), (120, 28), (180, 25)]
    over = b.garment("mantle", st.cloth("hide", "#4a3626", rough=1.), top=edge, bottom=130, lift=.22, folds=.03, drape=.12, blur=8)
    t0 = rng.uniform(-180, 180, 42000)
    lo = np.interp(np.abs(t0), *np.array(edge, float).T)
    q = over(t0, lo + (128 - lo) * rng.random(len(t0)) ** 1.3)
    pelt(q, unit(unit(q - b.trunk.centre) + (0, -.9, 0)), .26, (0, -.3, 0))
    gold = w.gold()
    for s_, l in w.lobes(b):
        a = np.linspace(0, 2 * np.pi, 30, endpoint=False)
        st.tube("hoop", np.stack([l[0] + 0 * a + s_ * .02, l[1] - .10 + .10 * np.sin(a), l[2] + .10 * np.cos(a)], 1), .018, gold, n=40, closed=True)

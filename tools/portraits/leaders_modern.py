"""Sitters from the Renaissance to the 20th century. Sources: REFERENCES.md"""
import numpy as np

import studio as st
import wardrobe as w
from bust import Bust, gauss, unit
from head import smooth
from leaders import over_the_top, rand, sitter



@sitter("Napoleon", centre=(0, -.30, -.4), height=4.5)
def napoleon():
    # By eye beside David (1812) and Ingres: a broad, full, smooth face, eyes set wide with room under the brow, a short straight nose,
    # a small firm mouth and a round strong chin. The measured fit hooded the eyes and is not used
    b = Bust(sex="male", age=42, weight=.62, muscle=.5, skin="#dfbb9f", lips="#b58374", flush=.22, eyes="#6e7f88", wrinkles=.06, stubble=.18, weather=.20, matte=.8, stubble_colour="#77706c",
             lids=(.44, .90), fit={"eyes/l-eye-trans-out": .15, "eyes/l-eye-trans-down": .20, "head/head-scale-horiz-incr": .12},
             shape={"head-round": .35, "head-fat": .34, "cheek-volume": .45, "forehead-scale-vert": -.3, "eyebrows-trans": .30, "eye-scale": .5,
                    "nose-greek": .5, "nose-scale-vert": -.2, "nose-point": .1, "nose-scale-depth": .12, "nose-scale-horiz": .10, "nose-width1": .15, "nose-point-width": .3, "nose-flaring": -.3,
                    "mouth-trans": .35, "chin-height": -.4, "head-scale-vert": -.15,
                    "mouth-scale-horiz": -.25, "mouth-scale-depth": -.2, "mouth-cupidsbow": .4, "chin-prominent": .45, "chin-width": .35, "chin-bones": .3, "chin-jaw-drop": .1, "mouth-lowerlip-volume": -.25,
                    "neck-double": .3, "neck-scale-vert": -.4, "eye-bag": .1},
             expression={"mouth-compression": .18, "eyebrows-left-down": .08, "eyebrows-right-down": .08}, gaze=(-20, 1))
    b.brows("#4f3b2b", points=((.09, .135), (.21, .158), (.37, .152), (.52, .104)), width=.036, count=260, radius=.0021)   # Soft, and well above the lid: David shows the whole upper lid and a shadowed socket
    brown = st.hair_material("#2b1d14", rough=.34)
    w.short_hair(b, brown, [(0, .84), (25, .80), (42, .60), (54, .48), (62, .28), (70, .04), (78, -.18), (84, -.2), (100, -.1), (140, -.42), (180, -.5)], length=.24, count=17000, forward=.5, lift=.035, clump=.5, frizz=.01)
    # The lock that falls on his forehead, from under the hat
    b.grow("fringe", lambda p: gauss(p[:, 0] - .03, .11) * smooth(.54, .64, p[:, 1]) * (p[:, 1] < .86) * (p[:, 2] > -.5), 1500, .36,
           lambda p, t, r: np.stack([-.50 + 0 * p[:, 0], -1 + .15 * t + 0 * p[:, 0], .10 + 0 * p[:, 0]], 1), brown, lift=.03, rise=.25, hug=.85, clump=.75, clumps=50, frizz=.012, radius=.0028)
    # Locks brushed forward over the ears
    b.grow("sidelocks", lambda p: gauss(np.abs(p[:, 0]) - .70, .10) * smooth(.05, .25, p[:, 1]) * (p[:, 1] < .60) * gauss(p[:, 2] + .55, .30), 2400, .30,
           lambda p, t, r: np.stack([0 * p[:, 0], -1 + 0 * p[:, 0], .55 - .3 * t + 0 * p[:, 0]], 1), brown, lift=.03, rise=.25, hug=.8, clump=.7, clumps=40, frizz=.012, radius=.0028)
    # The hat, worn sideways
    felt = st.cloth("felt", "#17161a", rough=.85, sheen=.7, weave=200, strength=.1)
    crown = w.cap(b, felt, y=.75, tilt=.05, height=.56, lift=.07, power=.5, name="crown")   # Level and low on the brow
    x = np.linspace(-1, 1, 90)
    for side, back in ((1, 0), (-1, 1)):
        rows = []
        for q in np.linspace(0, 1, 22):
            wide = 1.86 * x * (1 - .10 * q)
            z0 = b.head.centre[2] + side * (.98 * np.sqrt(np.clip(1 - np.abs(x) ** 2.6, 0, 1)) + .02)
            top = (.98 if side > 0 else 1.12) * (1 - .62 * np.abs(x) ** 2.2)
            y = .71 - .14 * np.abs(x) ** 1.6 + 1.12 * top * q
            z = z0 + side * (.10 * np.sin(np.pi * q * .5) - .30 * q ** 2 * (1 - np.abs(x)))
            rows.append(np.stack([wide, y, z], 1))
        rows = np.array(rows)
        st.grid("brim", rows, felt, thickness=.04, levels=1)
        st.tube("brimedge", rows[-1], .030, st.cloth("galloon", "#26252b", rough=.4, sheen=.6), n=120, sides=8)
    c = np.array([.46, 1.14, b.head.centre[2] + .92])
    for r, col in ((.17, "#b01c22"), (.115, "#efeae0"), (.065, "#22459a")):
        st.balls("cockade", [c + (0, 0, .02 * (.17 - r) * 10)], r, st.cloth("cock" + col, col, rough=.6), squash=(1, 1, .28), subdivisions=3)
    gold = w.gold()
    st.tube("loop", [c + (0, .02, .06), c + (.03, -.18, .05), c + (.06, -.40, .02)], .03, gold, flat=.5)
    # Uniform of the grenadiers: blue with white lapels, gold epaulettes, red ribbon
    white, blue = st.cloth("white", "#ece7da", rough=.7), st.cloth("blue", "#1c2747", rough=.75, sheen=.5)
    red = st.cloth("red", "#a5161c", rough=.5, sheen=.4)
    on = b.garment("vest", white, top=[(0, 24), (180, 20)], bottom=128, lift=.06, folds=.006, thickness=.03)
    t = np.linspace(-180, 180, 100, endpoint=False)
    n = b.head.joints["neck"][1]
    st.grid("cravat", np.array([b.neck_ring(t, n + y - .16 * np.cos(np.radians(t)), l + .012 * np.sin(8 * np.radians(t) + 11 * y)) for y, l in ((-.5, .12), (-.3, .12), (-.12, .11), (.04, .09), (.10, .05))]),
            st.cloth("black", "#19181c", rough=.5, sheen=.5), wrap_v=True, levels=1)
    line = [(0, 118), (8, 108), (15, 80), (22, 52), (40, 33), (70, 25), (180, 19)]
    coat = b.garment("coat", blue, top=line, bottom=130, lift=.13, folds=.012, drape=.06, blur=8)
    for s in (1, -1):
        b.strip("lapel", coat, [(s * 9, 108), (s * 15, 80), (s * 22, 53), (s * 36, 38)], [(s * 34, 112), (s * 40, 86), (s * 46, 62), (s * 48, 45)], white, lift=.025, belly=.03, thickness=.035)
        w.buttons(coat, [(s * k, d) for k, d in ((33, 104), (37, 88), (41, 73), (44, 59))], .045, gold)
    rows = w.stand_collar(b, red, low=-.46, high=.08, lift=.17, gap=26, flare=.10, dip=.10)
    w.epaulettes(b, coat, gold)
    b.strip("ribbon", on, [(48, 40), (22, 70), (-6, 118)], [(62, 44), (36, 76), (8, 124)], red, lift=.03, belly=.03)
    p = coat(46, 78, .10)
    w.star(p, p - b.trunk.centre, .21, w.silver(), 10, "#1f3c8a")
    p = coat(42, 96, .08)
    w.cross_pattee(p, p - b.trunk.centre, .13, st.gem("whiteenamel", "#f0ece4"), gold)


@sitter("Otto von Bismarck", centre=(0, -.55, -.4))
def bismarck():
    b = Bust(sex="male", age=68, weight=.80, muscle=.6, skin="#dcae92", lips="#a9665a", flush=.5, eyes="#7d93a0", wrinkles=.75, under=(.10, "#1e2433"),
             fit="Otto von Bismarck", shape={"head-fat": .45, "eye-bag": .7, "neck-double": .4, "cheek-volume": .3, "neck-scale-vert": -.3, "ear-scale": .25},
             expression={"mouth-compression": .4, "eyebrows-left-down": .5, "eyebrows-right-down": .5}, gaze=(-20, 2))
    white = st.hair_material("#d3cec4", "#8f887e", .25, rough=.42)
    b.brows("#cfc9be", points=((.07, .109), (.20, .151), (.36, .160), (.46, .076)), width=.075, count=700, length=.20, second="#8a8074", share=.3, radius=.0032)
    w.short_hair(b, white, [(0, 1.3), (62, 1.25), (76, .52), (84, .16), (92, -.05), (110, -.1), (140, -.4), (180, -.48)], length=.26, count=9000, lift=.05, clump=.4, frizz=.02)
    w.short_hair(b, white, [(0, .94), (40, .90), (75, .5), (180, .2)], length=.35, count=1500, lift=.02, clump=.5, frizz=.02, seed=4)
    # The moustache that covers the mouth
    w.whiskers(b, white, .46, 1.25, 5200, .0036, lift=.12, thick=1.5)
    b.grow("side", lambda p: b.beard_area(p, jaw=.5) * smooth(-.35, -.05, p[:, 1]), 900, .13, lambda p, t, r: np.tile([0, -1., -.2], (len(p), 1)), white, lift=.02, rise=.3)
    blue = st.cloth("blue", "#1e2433", rough=.8, sheen=.55, weave=130)
    gold, silver = w.gold(), w.silver()
    on = b.garment("tunic", blue, top=[(0, 26), (90, 22), (180, 19)], bottom=128, lift=.11, folds=.012, fold_count=5, drape=.12, blur=8)
    red = st.cloth("piping", "#a8232a", rough=.6)
    rows = w.stand_collar(b, st.cloth("collar", "#b7a05a", rough=.6, weave=40), low=-.52, high=.04, lift=.10, gap=3, flare=.05, dip=.16)
    st.tube("pipe", rows[-1], .022, red, n=120, sides=8)
    st.tube("pipe2", rows[0], .022, red, n=120, sides=8)
    st.tube("closing", [on(16, 32, .02), on(20, 60, .02), on(20, 90, .02), on(18, 124, .02)], .018, red, sides=8)
    w.buttons(on, [(s * 21, d) for s in (1, -1) for d in (50, 68, 86, 104)], .062, silver)
    for s in (1, -1):  # Plaited shoulder boards of a general
        a, c = on(s * 88, 46, .07), on(s * 62, 27, .06)
        side = unit(np.cross(c - a, [0, 1, 0]))
        for k in range(3):
            q = np.linspace(0, 1, 40)
            st.tube("plait", a + (c - a) * q[:, None] + side * (.09 * np.sin(q * 16 + k * 2.1))[:, None] + (0, .02, 0), .038, silver if k else gold, n=80, sides=8)
    n = b.head.joints["neck"][1]
    p = b.neck_ring([-2.], n - .60, .30)[0]
    st.tube("neckribbon", [p + (-.16, .22, -.06), p + (0, .10, 0), p + (.16, .22, -.06)], .035, st.cloth("bw", "#0e0e10"), flat=.4)
    w.cross_pattee(p, (0, .1, 1), .15, st.gem("enamelblue", "#2c58a8"), gold)
    p = on(38, 86, .07)
    w.cross_pattee(p, p - b.trunk.centre, .17, st.plain("iron", "#131315", rough=.4), silver)


@sitter("Gandhi", centre=(0, -.45, -.4), height=4.2)
def gandhi():
    b = Bust(sex="male", age=70, ancestry={"caucasian": .72, "african": .28}, weight=.22, muscle=.3, skin="#94684c", lips="#865a50", flush=.2, eyes="#2a1a10", wrinkles=.50,
             fit=("Gandhi", .75), shape={"ear-scale": .75, "ear-wing": .8, "eye-bag": .4},
             expression={"mouth-corner-puller": .65, "mouth-compression": .2, "eyebrows-left-up": .55, "eyebrows-right-up": .55, "eyebrows-left-inner-up": .3, "eyebrows-right-inner-up": .3, "eye-left-slit": .12, "eye-right-slit": .12}, gaze=(-20, 1))
    b.brows("#8d8680", points=((.09, .126), (.21, .151), (.37, .151), (.52, .084)), width=.05, count=330, second="#d6d0c8", share=.4)
    grey = st.hair_material("#b9b4ac", "#6d665f", .3, rough=.42)
    w.short_hair(b, grey, [(0, 1.3), (70, 1.2), (82, .45), (92, .1), (110, 0), (140, -.35), (180, -.45)], length=.07, count=7000, lift=.02, clump=.1, frizz=.004)
    w.whiskers(b, grey, .20, 1.2, 1900, .0028, lift=.04)
    # Round wire spectacles
    wire = st.metal("wire", "#a08a62", .22, .1)
    lenses = []
    for e in b.head.eyes:
        a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        c = e + (0, -.04, .245)
        ring = c + np.stack([.215 * np.cos(a), .215 * np.sin(a), -.05 * np.abs(np.cos(a)) * (np.sign(np.cos(a)) == np.sign(e[0]))], 1)
        st.tube("frame", ring, .013, wire, n=80, closed=True, sides=10)
        s = np.sign(e[0])
        st.tube("temple", [c + (s * .21, .05, -.04), (s * .70, .02, -.35), (s * .86, .02, -.85)], .011, wire, sides=8)
        lenses.append(c)
    st.tube("bridge", [lenses[1] + (.20, .06, 0), (0, .06, lenses[0][2] + .03), lenses[0] + (-.20, .06, 0)], .013, wire, sides=8)
    # Homespun shawl
    khadi = st.cloth("khadi", "#e9e2d2", rough=.95, sheen=.5, weave=70, strength=.45)
    on = b.garment("shawl", khadi, top=[(-180, 24), (-120, 26), (-80, 34), (-45, 52), (-15, 62), (15, 54), (45, 38), (80, 28), (130, 24), (180, 24)], bottom=130, lift=.15, folds=.075, fold_count=7, drape=.16, blur=7, seed=3)
    b.strip("fold", on, [(150, 26), (90, 28), (50, 38), (20, 56), (-15, 82), (-50, 112)], [(150, 44), (100, 56), (66, 68), (40, 84), (10, 104), (-30, 128)], khadi, n=120, across=22, lift=.05, belly=.10, thickness=.05)
    b.strip("fold2", on, [(-150, 27), (-90, 33), (-62, 50), (-50, 76), (-60, 112)], [(-150, 44), (-110, 58), (-88, 74), (-80, 94), (-86, 122)], khadi, n=100, across=18, lift=.03, belly=.08, thickness=.04)


def powdered(b, material, height, line, seed=1, n=26000, locks=80):
    a, q = rand(seed, n, (-125, 125), (0, 1))
    t0, d0 = np.array(line).T
    start = np.interp(np.abs(a), t0, d0)

    def lift(t, d):
        edge = np.interp(np.abs(t), np.append(t0, 180), np.append(d0, 120))
        return .02 + np.interp(np.abs(t), (0, 60, 100, 180), height) * np.sin(np.clip((edge - d) / 42, 0, 1) * np.pi / 2) ** .75
    ta, td = over_the_top(a, start - 2, 130 + 25 * q, k=34)
    b.hairdo("comb", ta, td, lift, material, locks=locks, groove=.045, depth=.08, wave=.010, waves=2.5, radius=.0042)
    a, q = rand(seed + 1, 18000, (84, 276), (0, 1))
    from leaders import swept
    ta, td = swept(a, np.full(len(a), 116.), a * .4 + 108, 22 + 10 * q, k=26)
    b.hairdo("back", ta, td, lambda t, d: height[3] + 0 * d, material, locks=40, groove=.045, radius=.0042)


def gown(b, material, square=((0, 72), (25, 70), (45, 62), (70, 55), (100, 48), (180, 38)), **kw):
    return b.garment("gown", material, top=list(square), bottom=128, lift=.05, folds=.012, fold_count=12, blur=4, **kw)


def lace_edge(on, square, material, reach=5., frills=14):
    t = np.linspace(-85, 85, 300)
    d = np.interp(np.abs(t), *np.array(square).T)
    st.grid("lace", np.array([on(t, d - reach * v + v * np.abs(np.sin(np.radians(t * frills))), .02 + .035 * v * np.sin(np.radians(t * frills * 2))) for v in np.linspace(-.2, 1, 9)]), material, thickness=.006)


@sitter("Elizabeth", centre=(0, -.28, -.4), height=4.6)
def elizabeth():
    b = Bust(mood="proud", sex="female", age=45, weight=.28, muscle=.4, skin="#e6c9b5", lips="#b8433f", flush=.18, eyes="#4b3a2a", wrinkles=.10, weather=.30, matte=.6, rouge=.26,
             fit="Elizabeth", shape={"nose-scale-depth": .25},
             scalp=([(0, .92), (30, .86), (55, .60), (75, .30), (95, .05), (130, -.4), (180, -.6)], "#8a4a22"), expression={"mouth-compression": .35}, gaze=(-20, 1))
    b.brows("#9c6038", points=((.10, .143), (.22, .168), (.37, .172), (.52, .109)), width=.022, count=200, radius=.0019)
    red = st.hair_material("#b5571f", "#d98a3f", .25, rough=.33)
    # Tight curls, high in front in the shape of a heart
    line = [(0, 41), (18, 40), (40, 50), (62, 72), (85, 90), (125, 112)]
    powdered(b, red, (.24, .30, .26, .22), line, locks=60, n=16000)
    rng = np.random.default_rng(2)
    roots = []
    for turn in np.linspace(-115, 115, 27):
        base = np.interp(abs(turn), *np.array(line, float).T)
        for k in range(5):
            roots.append((turn + rng.normal(0, 1.5), base - 4 - k * 8.5, .16 + .055 * k * (1 - .3 * (k > 3))))
    t = np.linspace(0, 1, 22)
    paths = []
    for turn, down, lift in roots:
        c = b.skull.at(turn, down, lift)
        n = unit(c - b.head.centre)
        a = unit(np.cross(n, [0, 1, .1]))
        u = np.cross(n, a)
        for _ in range(110):
            q = rng.uniform(0, 6.28) * .15 + t * 2 * np.pi * 1.5
            r = .125 * (1 - .7 * t) * rng.uniform(.75, 1.05)
            paths.append(c + (r * np.cos(q))[:, None] * a + (r * np.sin(q))[:, None] * u + (.11 * t * rng.uniform(.6, 1.1))[:, None] * n)
    st.strands("curls", np.array(paths), .0036, red, w.tip_tone(rng, len(paths)))
    pearl, gold = st.plain("pearl", "#f5eee2", rough=.18, coat=1., bumpy=0.), w.gold()
    ruby, sapphire = st.gem("ruby", "#9a1020"), st.gem("emerald", "#0f6a4a")
    # Jewelled caul behind the curls
    arch = np.array([b.skull.at(t0, d0, .44) for t0, d0 in [(-96, 62), (-80, 38), (-50, 19), (0, 9), (50, 19), (80, 38), (96, 62)]])
    st.tube("caul", arch, .055, gold, n=120)
    p = st.spline(arch, 27)
    out = unit(p - b.head.centre)
    st.balls("caulpearls", p[::2] + out[::2] * .06, .062, pearl)
    st.balls("caulstones", p[1::4] + out[1::4] * .06, .060, ruby)
    st.balls("caulstones2", p[3::4] + out[3::4] * .06, .060, sapphire)
    st.balls("drops", p[::2] + out[::2] * .17, .036, pearl)
    for s, q in w.lobes(b):
        st.balls("earring", [q, q + (0, -.10, 0)], [.03, .058], pearl, squash=(1, 1.2, 1))
    lawn = st.cloth("lawn", "#f6f1e8", rough=.7, weave=160, strength=.2)
    square = [(0, 66), (25, 64), (45, 58), (70, 50), (100, 40), (180, 28)]
    brocade = st.cloth("brocade", "#7c1f24", pattern=("figure", "#d8a94e", True), rough=.5, weave=90)
    b.garment("partlet", lawn, top=[(0, 22), (180, 20)], bottom=100, lift=.025, folds=.006, thickness=.015)
    on = b.garment("gown", brocade, top=square, bottom=128, lift=.06, folds=.0, drape=.02, blur=4, cols=420, rows=220, attributes={"figure": w.repeat("damask", 4.6)})
    w.edging(on, square, 5, gold, lift=.03, belly=.02, start=-110, end=110)
    t = np.linspace(-104, 104, 47)
    d = np.interp(np.abs(t), *np.array(square, float).T) + 2.5
    st.balls("edgepearls", on(t, d, .08), .046, pearl)
    satin = st.cloth("satin", "#efe4d0", rough=.35, sheen=.4)
    # Puffed shoulders with slashes
    for s in (1, -1):
        for k in range(9):
            q = np.linspace(0, 1, 14)
            st.tube("puff", on(s * (56 + 7.5 * k) + 0 * q, 40 + q * 48, .06 + .22 * np.sin(np.pi * q) ** .7), [.05, .12, .13, .12, .06], satin if k % 2 else brocade, n=40, flat=.7)
        st.tube("roll", on(s * np.linspace(52, 122, 12), 39 + 0 * q[:12], .08), .07, gold, n=60)
    w.ruff(b, lawn, radius=1.02, height=.095, pleats=30, tilt=.26, layers=2)
    for down, count, size in ((60, 56, .038), (74, 60, .044)):
        w.necklace(b, down, size, pearl, count, back=18, on=on, start=-100, end=100)
    p = on(0, 80, .06)
    w.disc(p, (0, 0, 1), .15, gold, pearl, ruby)
    st.balls("pendant", [p + (0, -.22, .05)], .06, pearl, squash=(1, 1.35, 1), subdivisions=3)


@sitter("Maria Theresa", centre=(0, -.40, -.4), height=4.4)
def maria_theresa():
    b = Bust(mood="warm", sex="female", age=38, weight=.78, muscle=.4, skin="#efcbb4", lips="#c4574f", flush=.4, eyes="#5f86a8", wrinkles=.04, matte=.6, rouge=.35,
             fit="Maria Theresa", shape={"head-fat": .35, "chin-prominent": .15, "neck-double": .35},
             scalp=([(0, .84), (30, .80), (55, .58), (75, .30), (95, .05), (130, -.4), (180, -.6)], "#a59c92"), expression={"mouth-corner-puller": .3, "mouth-compression": .2}, gaze=(-20, 1))
    b.brows("#7a6554", points=((.10, .139), (.22, .168), (.37, .172), (.52, .109)), width=.026, count=260, radius=.0021)
    powder = st.hair_material("#cfc8bd", "#efe9df", .35, rough=.42)
    powdered(b, powder, (.17, .16, .13, .16), [(0, 49), (25, 51), (45, 60), (65, 78), (80, 92), (100, 103), (125, 114)])
    for s in (1, -1):   # Rows of small curls at the sides, two ringlets behind
        for k in range(4):
            p = b.skull.at(s * (80 + 5 * k), 62 + 15 * k, .16)
            a = np.linspace(0, 2 * np.pi * 1.4, 18)
            roll = p + np.stack([s * .02 * a / 6, .085 * np.cos(a) * (1 - a / 22), .10 * np.sin(a) * (1 - a / 22)], 1)
            b.lock(f"curl{k}", roll, [.07, .10, .07], powder, count=1500, twist=.2, seed=k, frizz=.012)
        b.lock("ringlet", [(s * .62, -.2, -1.2), (s * .66, -.8, -1.1), (s * .72, -1.4, -.8), (s * .70, -2.0, -.35)], [.08, .11, .12, .06], powder, count=2200, twist=2.4, curl=3., curl_size=.07, samples=70, frizz=.015)
    gold, silver, diamond = w.gold(), w.silver(), st.gem("diamond", "#eef4ff")
    pearl = st.plain("pearl", "#f5eee2", rough=.18, coat=1., bumpy=0.)
    # Diadem of diamonds
    t = np.linspace(-62, 62, 90)
    foot = np.array([b.skull.at(q, 26 + 10 * (abs(q) / 62) ** 2, .21) for q in t])
    out = unit(foot - b.head.centre)
    st.tube("circlet", foot, .028, silver, n=120)
    st.balls("stones", foot[::4] + out[::4] * .03, .036, diamond)
    for i in range(6, 85, 11):
        h = .30 - .16 * abs(t[i]) / 62
        up = unit(out[i] * .35 + (0, 1, 0))
        st.tube("point", [foot[i - 4], foot[i] + up * h * .6, foot[i] + up * h, foot[i] + up * h * .6, foot[i + 4]], .016, silver, n=30, sides=8)
        st.balls("tops", [foot[i] + up * h, foot[i] + up * h * .5], [.045, .040], [pearl, diamond][i % 2])
    satin = st.cloth("satin", "#a9bfd2", pattern=("figure", "#e6e9e6", False), rough=.32, sheen=.5, weave=170)
    square = [(0, 74), (25, 71), (45, 62), (70, 54), (100, 48), (180, 38)]
    on = gown(b, satin, square, attributes={"figure": w.repeat("damask", 3.4)}, cols=420, rows=200)
    lace_edge(on, square, st.cloth("lace", "#f6f1e8", rough=.8, weave=60, strength=.6), 6.)
    for d, size in ((82, .15), (100, .13)):  # Bows down the front
        p = on(0, d, .05)
        for s in (1, -1):
            st.tube("bow", [p, p + (s * .16, .08, .06), p + (s * .28, 0, .02), p + (s * .15, -.05, .05), p], [.02, .07, .08, .06, .02], satin, flat=.45)
        st.balls("bowstone", [p + (0, 0, .05)], .06, diamond, subdivisions=3)
    # Red mantle lined with ermine, off the shoulders
    red = st.cloth("mantle", "#a31a22", rough=.6, sheen=.9, weave=200)
    edge = [(0, 128), (34, 120), (52, 92), (66, 66), (90, 50), (130, 40), (180, 36)]
    over = b.garment("mantle", red, top=edge, bottom=130, lift=.19, folds=.04, fold_count=6, drape=.12, blur=8)
    fur = st.cloth("fur", "#f2ede2", rough=1., sheen=.9, strength=.05)
    w.edging(over, edge, 11, fur, lift=.03, belly=.09, start=-170, end=170, across=12)
    tail = st.hair_material("#15110f", name="tails")
    for s in (1, -1):
        for t0 in (38, 47, 57, 68, 82, 100):
            d0 = np.interp(t0, *np.array(edge, float).T) + 4
            p = over(s * t0, d0, .13)
            b.lock("tail", [p, p + (0, -.08, .03), p + (0, -.17, 0)], [.02, .042, .012], tail, count=300, twist=.2, samples=12, frizz=.02)
    w.necklace(b, 32, .040, pearl, 52, back=9)
    for s, q in w.lobes(b):
        st.balls("earring", [q, q + (0, -.09, .01), q + (0, -.19, .02)], [.035, .045, .055], diamond)


@sitter("William of Orange", centre=(0, -.45, -.4))
def william():
    # By eye beside Key's portrait of about 1579: a gaunt, sallow man of nearly fifty, eyes sunk under heavy lids, long nose, dark hair and a beard going grey
    b = Bust(mood="weary", sex="male", age=52, weight=.38, muscle=.5, skin="#cfa184", lips="#9c6052", flush=.30, eyes="#4a4034", wrinkles=.65, weather=.70, lids=(.34, .86),
             shape={"head-oval": .6, "head-scale-vert": .2, "nose-scale-vert": .45, "nose-hump": .15, "nose-scale-depth": .3, "cheek-bones": .5, "cheek-volume": -.45, "eye-bag": .7, "eye-push1": -.3, "forehead-scale-vert": .2},
             expression={"mouth-compression": .2, "eyebrows-left-inner-up": .2, "eyebrows-right-inner-up": .2}, gaze=(-20, 1))
    b.brows("#3f2e22", points=((.09, .130), (.21, .147), (.37, .143), (.52, .084)), width=.042, count=380)
    brown, grizzled = st.hair_material("#3d2c20", "#9a9088", .30, rough=.36), st.hair_material("#5a4a3e", "#b5aca1", .50, rough=.38)
    w.short_hair(b, brown, [(0, .74), (40, .66), (56, .44), (64, .24), (71, .02), (78, -.18), (84, -.2), (100, -.1), (140, -.4), (180, -.48)], length=.26, count=11000, lift=.03, forward=.2)
    w.beard(b, grizzled, length=.23, count=8000, jaw=.75, point=.8, clump=.45, moustache_length=.34, line=.04, lift=.04)
    velvet = st.cloth("velvet", "#16151a", rough=.75, sheen=1., weave=220, strength=.08)
    w.cap(b, velvet, y=.62, tilt=.28, height=.68, lift=.09, power=.5, wrinkle=.02)
    w.band(b, "capband", velvet, .58, .68, .06, .28, .035)
    n = b.head.joints["neck"][1]
    doublet = st.cloth("doublet", "#1a171c", pattern=("figure", "#b98a3a", True), rough=.6, weave=120)
    on = b.garment("doublet", doublet, top=[(0, 26), (90, 22), (180, 19)], bottom=128, lift=.10, folds=.006, drape=.08, blur=7, cols=420, rows=200, attributes={"figure": lambda t, d, p: w.repeat("damask", 3.)(t, d, p) * .9})
    gold = w.gold()
    for d in range(42, 122, 13):  # Frogs of gold braid
        for s in (1, -1):
            st.tube("frog", [on(0, d, .03), on(s * 7, d - 2.5, .05), on(s * 14, d, .04), on(s * 8, d + 2.5, .05), on(s * 1, d + .5, .03)], .022, gold, sides=8)
        st.balls("button", [on(0, d, .06)], .05, gold, subdivisions=3)
    fur = st.hair_material("#4a2f1c", "#6b472b", .4, name="fur", rough=.5)
    gown_ = b.garment("gown", velvet, top=[(0, 126), (24, 112), (32, 80), (40, 56), (60, 38), (100, 28), (180, 24)], bottom=130, lift=.20, folds=.03, drape=.12, blur=8)
    rng = np.random.default_rng(1)
    t = rng.uniform(-175, 175, 26000)
    line = np.interp(np.abs(t), (0, 24, 32, 40, 60, 100, 180), (126, 112, 80, 56, 38, 28, 24))
    q = gown_(t, line + rng.uniform(-3, 9, len(t)), 0)
    out = unit(q - b.trunk.centre)
    k = np.linspace(0, 1, 6)[None, :, None]
    way = unit(out + (0, -.7, 0) + rng.normal(0, .35, q.shape))
    st.strands("collarfur", q[:, None] + way[:, None] * k * rng.uniform(.12, .22, (len(t), 1, 1)), .0042, fur)
    w.ruff(b, st.cloth("linen", "#f3eee4", rough=.7, weave=160, strength=.2), radius=1.06, height=.12, pleats=24, tilt=.24, layers=2)


@sitter("Gustavus Adolphus", centre=(0, -.55, -.4))
def gustavus():
    b = Bust(mood="bold", sex="male", age=36, weight=.66, muscle=.6, skin="#d8a688", lips="#a96356", flush=.65, eyes="#6f94ad", wrinkles=.14, weather=.30, matte=.4,
             fit=("Gustavus Adolphus", .5), shape={"head-fat": .3, "nose-scale-depth": .4, "eye-bag": .25, "neck-double": .2},
             expression={"mouth-compression": .3}, gaze=(-20, 1))
    fair = st.hair_material("#b98a4c", "#dcb878", .35, rough=.34)
    b.brows("#a37a45", points=((.09, .130), (.21, .151), (.37, .151), (.52, .092)), width=.036, count=320)
    w.short_hair(b, fair, [(0, .76), (18, .78), (34, .66), (48, .58), (56, .42), (64, .22), (71, .0), (78, -.18), (84, -.2), (100, -.1), (140, -.4), (180, -.5)], length=.36, count=19000, lift=.10, rise=1.1, forward=0., clump=.6)
    w.whiskers(b, fair, .40, .30, 2200, .0028, lift=.045, up=.75)
    b.grow("goatee", lambda p: b.beard_area(p, chin=1, soul=1) * smooth(.19, .12, np.abs(p[:, 0])), 1700, .46, lambda p, t, r: np.stack([-r[:, 0] * 2.2 * t, -1 + 0 * p[:, 0], .30 - .25 * t + 0 * p[:, 0]], 1), fair,
           lift=.05, rise=.5, clump=.6, radius=.0028)
    steel, gold = st.metal("steel", "#5f656c", .24, .3), w.gold()
    on = b.garment("cuirass", steel, top=[(0, 27), (90, 22), (180, 19)], bottom=128, lift=.12, folds=0, drape=.10, blur=12, thickness=.05)
    for t0 in (22, 44, 66, 88):
        st.balls("rivets", on(np.array([t0, -t0]), np.full(2, 112. - abs(t0) * .2), .02), .032, gold)
    st.tube("ridge", [on(0, d, .015) for d in (58, 80, 100, 126)], .03, steel, flat=.6)
    # Falling band of lace
    lace = st.cloth("lace", "#f4efe5", rough=.8, weave=60, strength=.5)
    n = b.head.joints["neck"][1]
    t = np.linspace(8, 352, 320)
    u = np.abs(((t + 180) % 360) - 180)
    rows = [b.neck_ring(t, n - .02 - .14 * np.cos(np.radians(t)), .07), b.neck_ring(t, n + .06 - .16 * np.cos(np.radians(t)), .10), b.neck_ring(t, n + .02 - .16 * np.cos(np.radians(t)), .16)]
    for v in np.linspace(.1, 1, 12):
        rows.append(on(((t + 180) % 360) - 180, 25 + v * (31 + 6 * np.cos(np.radians(u))) + 3.2 * smooth(.72, 1, v) * np.abs(np.sin(np.radians(t * 9))), .05 + .02 * np.sin(np.pi * v)))
    rows = np.array(rows)
    v = np.linspace(0, 1, len(rows))[:, None] * np.ones(len(t))
    st.grid("collar", rows, lace, thickness=.012, levels=1)
    for v0, k in ((.70, 40), (.88, 40)):   # Openwork: rosettes along the edge
        q = on(((np.linspace(10, 350, k) + 180) % 360) - 180, 25 + v0 * 34 + 0 * np.linspace(0, 1, k), .085)
        st.balls("rosette", q, .045, lace, squash=(1, 1, .6))
    sash = st.cloth("sash", "#2b5c9c", rough=.4, sheen=.6, weave=170)
    b.strip("sash", on, [(74, 48), (40, 72), (6, 100), (-24, 124)], [(92, 62), (62, 88), (30, 112), (0, 130)], sash, lift=.05, belly=.07, across=16)
    for k in (.3, .55, .8):
        a, c = np.array([(74, 48), (40, 72), (6, 100), (-24, 124)]), np.array([(92, 62), (62, 88), (30, 112), (0, 130)])
        q = a * (1 - k) + c * k
        st.tube("sashfold", on(q[:, 0], q[:, 1], .13), .022, sash)


@sitter("Isabella", centre=(0, -.50, -.4))
def isabella():
    b = Bust(mood="stern", sex="female", age=40, weight=.62, muscle=.4, skin="#e0b79c", lips="#b0605a", flush=.5, eyes="#5f7f86", wrinkles=.08, weather=.25, matte=.6, rouge=.1,
             fit=("Isabella", .45), lids=(.35, .90), shape={"mouth-lowerlip-volume": -.25, "mouth-scale-depth": -.2, "head-fat": .45, "head-round": .3, "cheek-volume": .3, "chin-prominent": .1, "neck-double": .4},
             scalp=([(0, .86), (30, .80), (55, .56), (75, .30), (95, .0), (130, -.4), (180, -.6)], "#6a3d1f"), expression={"mouth-compression": .12}, gaze=(-20, 0))
    b.brows("#8a5a38", points=((.10, .134), (.22, .160), (.37, .160), (.52, .101)), width=.024, count=240, radius=.002)
    auburn = st.hair_material("#8a4a22", "#a9682f", .3, rough=.32)
    w.long_hair(b, auburn, end=-1.15, front=60, width=1.02, wave=.015, waves=2, thickness=.08, count=24000)
    # White coif under a crown of castles and lions
    veil = st.cloth("veil", "#f1ece0", rough=.75, weave=170, strength=.15, sheen=.6)
    t = np.linspace(-1, 1, 120)
    sheet = []
    for q in np.linspace(0, 1, 46):   # From above the forehead back over the head and down to the shoulders
        lateral = np.radians(90 * t)
        pitch = np.radians(66 + 126 * min(1, q * 1.7))
        d = np.stack([np.sin(lateral), np.cos(lateral) * np.sin(pitch), np.cos(lateral) * np.cos(pitch)], 1)
        turn, down = np.degrees(np.arctan2(d[:, 0], d[:, 2])), np.degrees(np.arccos(np.clip(d[:, 1], -1, 1)))
        p = b.skull.at(turn, np.minimum(down, 96), .17)
        drop = max(0, q - .30) / .70
        p[:, 1] -= drop * (1.9 + .2 * np.abs(t)) * smooth(.0, .5, np.abs(t) + drop * .8)
        p[:, 0] *= 1 + .22 * drop
        p += unit((p - b.head.centre) * (1, 0, 1)) * (.04 * np.sin(26 * t + 3 * drop) * drop)[:, None]
        sheet.append(p)
    st.grid("veil", np.array(sheet), veil, thickness=.012, levels=1)
    gold = w.gold()
    rows = w.band(b, "crown", gold, .92, 1.14, .20, .10, .03)
    ruby, green, pearl = st.gem("ruby", "#a01020"), st.gem("emerald", "#0f7a4a"), st.plain("pearl", "#f5eee2", rough=.18, coat=1., bumpy=0.)
    w.studs(rows, .5, 12, .055, ruby)
    w.studs(np.roll(rows, 6, 1), .5, 12, .045, pearl)
    for i in range(0, 140, 14):   # Fleurons
        p, c = rows[-1][i], b.head.centre
        out = unit((p - c) * (1, 0, 1))
        side = np.cross(out, [0, 1, 0])
        st.tube("stem", [p - (0, .05, 0), p + (0, .16, 0) + out * .02, p + (0, .34, 0) + out * .05], [.05, .035, .012], gold, flat=.5)
        for s in (1, -1):
            st.tube("leaf", [p + (0, .06, 0), p + side * s * .09 + (0, .15, 0) + out * .02, p + side * s * .13 + (0, .10, 0) + out * .03], [.03, .03, .012], gold, flat=.6)
        st.balls("tip", [p + (0, .20, 0) + out * .06], .032, green if i % 28 else ruby)
    # Gown of crimson and gold, square neck with a band of embroidery, cross of Santiago's scallop
    square = [(0, 62), (28, 61), (42, 55), (60, 40), (100, 30), (180, 26)]
    shift = st.cloth("shift", "#f3eee2", rough=.8, weave=150)
    b.garment("shift", shift, top=[(0, 54), (30, 53), (44, 47), (60, 36), (180, 24)], bottom=100, lift=.03, folds=.006, thickness=.015)
    cloth = st.cloth("brocade", "#6e1420", pattern=("figure", "#c99a3f", True), rough=.6, weave=110)
    on = b.garment("gown", cloth, top=square, bottom=128, lift=.08, folds=.02, fold_count=7, drape=.08, blur=5, cols=420, rows=200, attributes={"figure": w.repeat("damask", 2.8)})
    w.edging(on, square, 8, st.cloth("orphrey", "#1c1a1e", pattern=("figure", "#d8ab50", True), rough=.6), lift=.025, belly=.01, n=500, across=16, attributes={"figure": w.band_figure("discs", 46)})
    w.necklace(b, 47, .034, gold, 60, back=16, lift=.05)
    p = b.trunk.at(0, 60, .10)
    w.cross_pattee(p + (0, -.05, .06), (0, .1, 1), .15, gold)
    st.balls("crossgem", [p + (0, -.05, .10)], .045, ruby)


@sitter("Haile Selassie", centre=(0, -.62, -.4))
def haile_selassie():
    b = Bust(mood="weary", sex="male", age=42, ancestry={"african": .55, "caucasian": .45}, weight=.24, muscle=.45, skin="#80543a", lips="#7a463a", flush=.15, eyes="#1e120b", wrinkles=.30,
             fit="Haile Selassie", shape={"nose-scale-depth": .2, "cheek-volume": -.3},
             expression={"mouth-compression": .3, "eyebrows-left-inner-up": .2, "eyebrows-right-inner-up": .2}, gaze=(-20, 1))
    black = st.hair_material("#14100e", "#4a4440", .06, rough=.4)
    b.brows("#14100e", points=((.09, .122), (.21, .147), (.37, .147), (.52, .084)), width=.045, count=460)
    line = [(0, .78), (20, .80), (38, .68), (52, .54), (60, .34), (69, .06), (78, -.18), (84, -.2), (100, -.08), (140, -.38), (180, -.48)]
    w.short_hair(b, black, line, length=.42, count=30000, lift=lambda r: .10 + .12 * smooth(.4, 1., r[:, 1]), rise=1.4, down=.0, clump=.25, frizz=.05, curl=2.6, radius=.0032)
    w.beard(b, black, length=.20, count=15000, jaw=1, point=.35, clump=.25, frizz=.03, curl=1.6, curl_size=.02, moustache_length=.24, lift=.06, neck=.08)
    navy, gold = st.cloth("navy", "#141a2c", rough=.8, sheen=.55, weave=140), w.gold()
    on = b.garment("tunic", navy, top=[(0, 26), (90, 22), (180, 19)], bottom=128, lift=.10, folds=.01, fold_count=5, drape=.10, blur=8)
    # Field marshal's collar and front, embroidered with oak leaves
    rows = w.stand_collar(b, st.cloth("collar", "#141a2c", pattern=("figure", "#dcae50", True), rough=.6), low=-.52, high=.06, lift=.09, gap=3, flare=.04, dip=.16,
                          attributes={"figure": lambda t, s: np.clip(smooth(.30, .22, np.abs(s - .5 - .22 * np.sin(np.radians(t * 9)))) + smooth(.42, .47, np.abs(s - .5)), 0, 1)})
    b.strip("plastron", on, [(-7, 34), (-7, 60), (-7, 90), (-6, 126)], [(7, 34), (7, 60), (7, 90), (6, 126)], st.cloth("plastron", "#141a2c", pattern=("figure", "#dcae50", True), rough=.6), n=240, across=30, lift=.02,
            attributes={"figure": lambda s, v: np.clip(smooth(.12, .05, np.abs(v - .5 - .26 * np.sin(s * 46))) + smooth(.12, .05, np.abs(v - .5 + .26 * np.sin(s * 46))) + smooth(.40, .45, np.abs(v - .5)), 0, 1)})
    w.epaulettes(b, on, gold, fringe=True)
    sash = st.cloth("sash", "#1f7a45", rough=.4, sheen=.5, weave=170)
    b.strip("sash", on, [(-66, 38), (-34, 70), (0, 104), (22, 126)], [(-86, 48), (-52, 82), (-20, 114), (2, 132)], sash, lift=.045, belly=.04)
    for k in range(3):   # Aiguillettes on the right
        st.tube("cord", [on(-76, 40, .08), on(-52, 60 + 7 * k, .12), on(-26, 54 + 10 * k, .10), on(-9, 46 + 4 * k, .05)], .028, gold, sides=8)
    colours = ["#a5262c", "#2f63a8", "#e4c23c", "#2f7f4a", "#efe9dc", "#7a2f6a", "#d77a2a"]
    for row, (d, count) in enumerate(((66, 9), (72, 9))):   # Ribbons, then the stars of orders
        for i in range(count):
            t0 = 22 + i * 4.2
            b.strip("ribbon", on, [(t0, d), (t0, d + 5)], [(t0 + 4, d), (t0 + 4, d + 5)], st.cloth(f"r{row}{i}", colours[(i * 3 + row * 2) % 7], pattern=("stripe", colours[(i * 5 + row + 3) % 7], False), rough=.6), n=6, across=14, lift=.04, thickness=.02,
                    attributes={"stripe": lambda s, v: smooth(.22, .15, np.abs(v - .5))})
    for t0, d0, size, metal, enamel in ((34, 86, .19, gold, "#1f6f43"), (56, 88, .18, w.silver(), "#a01a22"), (38, 106, .18, w.silver(), "#24509a"), (60, 107, .17, gold, "#a01a22")):
        p = on(t0, d0, .06)
        w.star(p, p - b.trunk.centre, size, metal, 9, enamel)

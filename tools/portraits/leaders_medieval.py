"""Sitters from late antiquity to the age of sail, and of peoples outside Europe. Sources: REFERENCES.md"""
import numpy as np

import ornament
import studio as st
import wardrobe as w
from bust import Bust, gauss, unit
from head import smooth
from leaders import sitter

HAIRLINE = [(0, .76), (25, .74), (44, .64), (54, .48), (62, .26), (70, .02), (78, -.18), (84, -.2), (100, -.1), (140, -.4), (180, -.5)]


@sitter("Harun al-Rashid", centre=(0, -.42, -.4), height=4.5)
def harun():
    b = Bust(mood="warm", sex="male", age=40, ancestry={"caucasian": 1}, weight=.55, muscle=.5, skin="#c4946c", lips="#985a4a", flush=.3, eyes="#2f1d10", wrinkles=.22,
             shape={"head-oval": .5, "nose-hump": .6, "nose-scale-vert": .25, "nose-scale-depth": .35, "nose-point": -.25, "eye-scale": .2, "cheek-bones": .2, "eye-eyefold": -.2},
             expression={"mouth-corner-puller": .15}, gaze=(-20, 1), stubble=.6, stubble_colour="#241a15")
    black = st.hair_material("#17110e", rough=.33)
    b.brows("#17110e", points=((.07, .122), (.20, .155), (.37, .160), (.54, .097)), width=.045, count=560)
    w.beard(b, black, length=.58, count=16000, jaw=1, point=.55, clump=.5, curl=.6, frizz=.018, moustache_length=.34)
    w.short_hair(b, black, HAIRLINE, length=.2, count=7000)
    # The black of the Abbasids: turban and robe, with bands of gold script
    wound = st.cloth("wound", "#17171c", pattern=("figure", "#d8aa4c", True), rough=.75, sheen=.25, weave=150)
    cap = w.cap(b, st.cloth("qalansuwa", "#8a1f24", pattern=("figure", "#d8aa4c", True), rough=.6), y=.70, tilt=.08, height=.92, lift=.05, power=.42, attributes={"figure": lambda t, s: smooth(.12, .06, np.abs((t / 22.5) % 1 - .5))})
    rows = w.turban(b, wound, height=.60, bulge=.34, y=.55, tilt=.16, folds=6, slant=1.0, depth=.05, lift=.07, attributes={"figure": lambda t, s: smooth(.035, .015, np.abs(s[:, None] - .30 - .05 * np.sin(np.radians(t))[None]))})
    gold = w.gold()
    top = cap[-1].mean(0)
    f = rows[14, 100]
    w.disc(f + (0, .02, .06), (0, .1, 1), .13, gold, st.plain("pearl", "#f5eee2", rough=.2, coat=1.), st.gem("ruby", "#a01020"))
    st.balls("captip", [top + (0, .03, 0)], .06, gold)
    robe = st.cloth("robe", "#1a191e", pattern=("figure", "#3a3432", False), rough=.6, sheen=.6, weave=120)
    inner = st.cloth("inner", "#e9e0cc", rough=.8)
    tiraz = st.cloth("tiraz", "#1a191e", pattern=("figure", "#dcae50", True), rough=.55, weave=120)
    b.garment("shirt", inner, top=[(0, 34), (90, 24), (180, 20)], bottom=100, lift=.05, folds=.01)
    line = [(0, 84), (14, 60), (30, 42), (60, 29), (100, 25), (180, 22)]
    on = b.garment("robe", robe, top=line, bottom=128, lift=.13, folds=.035, fold_count=7, drape=.16, blur=8, cols=420, rows=200, attributes={"figure": w.repeat("damask", 3.2)})
    w.edging(on, line, 9, tiraz, n=700, across=24, lift=.025, belly=.01, attributes={"figure": lambda s, v: np.maximum(w.band_figure("script", 26)(s, v), w.band_figure("edge")(s, v))})
    for s in (1, -1):   # Bands with an inscription on the upper arms
        a = np.linspace(50, 124, 14)
        b.strip("tiraz", on, np.stack([s * a, 63 + 6 * np.sin((a - 50) / 74 * np.pi)], 1), np.stack([s * a, 74 + 6 * np.sin((a - 50) / 74 * np.pi)], 1), tiraz, n=300, across=24, lift=.03, thickness=.015,
                attributes={"figure": lambda q, v: np.maximum(w.band_figure("script", 11)(q, 1 - v), w.band_figure("edge")(q, v))})


@sitter("Theodora", centre=(0, -.35, -.4), height=4.5)
def theodora():
    b = Bust(mood="shrewd", sex="female", age=36, weight=.25, muscle=.35, skin="#dcb594", lips="#a84a44", flush=.35, eyes="#2a1a10", wrinkles=.12, kohl=.45, rouge=.2,
             shape={"head-oval": .8, "head-invertedtriangular": .3, "eye-scale": .75, "nose-scale-vert": .35, "nose-scale-horiz": -.4, "nose-hump": .2, "mouth-scale-horiz": -.35, "chin-width": -.25, "cheek-volume": -.3, "cheek-bones": .3},
             scalp=([(0, .66), (40, .60), (56, .40), (66, .14), (76, -.10), (100, -.1), (140, -.4), (180, -.5)], "#241710"), expression={"mouth-compression": .15}, gaze=(-20, 1))
    b.brows("#241710", points=((.06, .168), (.20, .210), (.38, .206), (.56, .134)), width=.034, count=560, radius=.0025)
    dark = st.hair_material("#241710", rough=.3)
    w.short_hair(b, dark, [(0, .66), (40, .60), (56, .40), (66, .14), (76, -.10), (100, -.1), (140, -.4), (180, -.5)], length=.3, count=14000, down=-.8, clump=.1, frizz=.004, lift=.03)
    # Hair rolled in a thick padded band
    a = np.linspace(-118, 118, 60)
    roll = np.array([b.skull.at(q, 49 + 40 * (abs(q) / 118) ** 1.4, .16) for q in a])
    b.lock("roll", roll, [.15, .20, .21, .20, .15], dark, count=7000, twist=5, samples=120, frizz=.01)
    gold, pearl = w.gold(), st.plain("pearl", "#f5eee2", rough=.18, coat=1., bumpy=0.)
    emerald, ruby, sapphire = st.gem("emerald", "#0d7a50"), st.gem("ruby", "#a8201c"), st.gem("sapphire", "#1c4aa8")
    rows = w.band(b, "stemma", gold, .84, lambda t: 1.24 + .14 * gauss(t, 30), .24, .12, .04, flare=.05)
    for share, k, m, size in ((.08, 56, pearl, .040), (.98, 50, pearl, .046)):
        w.studs(rows, share, k, size, m)
    for i, m in enumerate((emerald, ruby, sapphire)):
        w.studs(np.roll(rows, i * 5, 1), .50, 9, .075, m, squash=(1, 1.25, .8))
    w.studs(np.roll(rows, 2, 1), .5, 27, .028, pearl)
    f = rows[-1, 70]
    for x, y, m, s in ((0, .16, emerald, .085), (-.15, .10, pearl, .06), (.15, .10, pearl, .06), (-.08, .26, pearl, .045), (.08, .26, pearl, .045), (0, .34, ruby, .06)):
        st.balls("crest", [f + (x, y, 0)], s, m, subdivisions=3)
    w.cap(b, st.cloth("cap", "#5a1c56", rough=.6), y=.9, tilt=.12, height=.42, lift=.12)
    # Prependulia: strings of pearls hanging beside the face
    for s in (1, -1):
        for k, (turn, length) in enumerate(((74, 1.15), (86, 1.5), (98, 1.25))):
            top = b.ring([s * turn], .72, .34)[0]
            n = int(length / .085)
            p = np.array([top + (s * .05 * np.sin(i / n * 2), -.085 * i, .10 * i / n) for i in range(n)])
            st.balls("strand", p, .042, pearl)
            st.balls("strandgem", [p[-1] + (0, -.10, 0)], .065, (emerald, sapphire, ruby)[k], squash=(1, 1.5, 1), subdivisions=3)
            st.balls("strandgold", p[[n // 3, 2 * n // 3]], .055, gold)
    # Chlamys of Tyrian purple with embroidered hem and the great jewelled collar
    purple = st.cloth("chlamys", "#4b1a4a", rough=.65, sheen=.8, weave=150)
    on = b.garment("chlamys", purple, top=[(0, 40), (90, 28), (180, 22)], bottom=128, lift=.11, folds=.045, fold_count=8, drape=.14, blur=8)
    plate = st.cloth("maniakis", "#c8963a", pattern=("figure", "#f0d68a", True), rough=.35, metallic=.8)
    line = [(0, 27), (60, 24), (180, 19)]
    w.edging(on, line, 36, plate, n=300, across=20, lift=.05, belly=.03, attributes={"figure": lambda s, v: w.band_figure("discs", 30)(s, (v * 2) % 1)})
    for i, (d, m, size, k) in enumerate(((28, pearl, .045, 64), (35, None, .075, 34), (43, pearl, .045, 88), (51, None, .085, 40), (60, pearl, .052, 104))):
        t = np.linspace(-180, 180, k, endpoint=False)
        dd = d - 6 * smooth(30, 140, np.abs(t))
        if m:
            st.balls("collar", on(t, dd, .11), size, m)
        else:
            for j, g in enumerate((emerald, ruby, sapphire, pearl)):
                st.balls("collar", on(t[j::4], dd[j::4], .11), size, g, squash=(1, 1.2, .8), subdivisions=3)
    t = np.linspace(-100, 100, 23)
    st.balls("pendants", on(t, 67.5 - 5 * smooth(30, 140, np.abs(t)), .09), .062, pearl, squash=(.9, 1.7, .9), subdivisions=3)


@sitter("Wu Zetian", centre=(0, -.12, -.4), height=4.85)
def wu():
    b = Bust(mood="shrewd", sex="female", age=56, ancestry={"asian": 1}, weight=.72, muscle=.4, skin="#e2bd9c", lips="#b3282a", flush=.15, eyes="#22140c", wrinkles=.24, rouge=.45,
             shape={"head-round": .3, "head-oval": .3, "head-fat": .4, "cheek-volume": .3, "nose-scale-horiz": -.2, "mouth-scale-horiz": -.35, "mouth-upperlip-volume": .3, "chin-width": .1, "eye-eyefold": .1, "neck-double": .2},
             scalp=([(0, .80), (30, .76), (55, .55), (75, .28), (95, .02), (130, -.4), (180, -.55)], "#0f0b0a"), expression={"mouth-compression": .25}, gaze=(-20, 1))
    b.brows("#1a1210", points=((.10, .160), (.22, .197), (.38, .206), (.52, .168)), width=.050, count=620, length=.10, radius=.0025)
    # The painted flower on the brow and dots beside the mouth, as at the Tang court
    red = st.plain("vermilion", "#c0201e", rough=.6)
    for a in np.linspace(0, 2 * np.pi, 6)[:-1]:
        q, n = b.front([(.042 * np.sin(a), .33 + .050 * np.cos(a))])
        st.balls("huadian", q + n * .002, .024, red, squash=(.8, 1.2, .35))
    q, n = b.front([(0, .33)])
    st.balls("huadianmid", q + n * .006, .016, w.gold())
    black = st.hair_material("#0f0b0a", rough=.24)
    from leaders import over_the_top, rand, swept
    n = 26000
    a, k = rand(1, n, (-125, 125), (0, 1))
    line = ((0, 20, 45, 65, 80, 100, 125), (52, 53, 63, 80, 94, 104, 116))
    ta, td = over_the_top(a, np.interp(np.abs(a), *line) - 1, 100 + 14 * k, k=30)
    edge = lambda t: np.interp(np.abs(t), line[0] + (180,), line[1] + (122,))
    b.hairdo("comb", ta, td, lambda t, d: .03 + np.interp(np.abs(t), (0, 60, 100, 180), (.26, .30, .26, .2)) * np.sin(np.clip((edge(t) - d) / 40, 0, 1) * np.pi / 2) ** .7, black, locks=0, depth=.05, radius=.0036, frizz=.004)
    a, k = rand(2, 18000, (84, 276), (0, 1))
    ta, td = swept(a, np.full(len(a), 119.), a * .3 + 126, 14 + 10 * k, k=26)
    b.hairdo("back", ta, td, lambda t, d: .20 + 0 * d, black, depth=.05, radius=.0036, frizz=.004)
    # High double-looped topknot
    base = np.array([0, 1.25, -.95])
    for s in (1, -1):
        b.lock("loop", [base + (s * .10, -.05, .05), base + (s * .34, .22, .06), base + (s * .33, .50, .02), base + (s * .10, .66, 0), base + (-s * .02, .42, -.04), base + (0, .10, -.10)], [.17, .19, .18, .17, .16, .14], black, count=5200, twist=.4, samples=60, frizz=.005)
    b.lock("bun", [base + (-.42, .05, .0), base + (-.2, .20, .12), base + (0, .24, .16), base + (.2, .20, .12), base + (.42, .05, 0)], [.10, .17, .19, .17, .10], black, count=4200, twist=.8, frizz=.005)
    # Gold phoenix with a string of pearls in its beak, flower pins at the sides
    gold, pearl, coral, jade = w.gold(), st.plain("pearl", "#f5eee2", rough=.18, coat=1., bumpy=0.), st.gem("coral", "#c8382a"), st.gem("jade", "#4c9a78")
    c = base + (0, .22, .36)
    st.tube("body", [c + (0, -.12, .02), c + (0, .02, .10), c + (0, .18, .14), c + (0, .30, .12), c + (0, .34, .20)], [.05, .095, .06, .045, .02], gold)
    for s in (1, -1):
        for k, (x, y) in enumerate(((.50, .10), (.54, .28), (.46, .44), (.32, .55), (.16, .62))):
            st.tube("plume", [c + (s * .04, 0, .04), c + (s * x * .55, y * .75, .08), c + (s * x, y, .02), c + (s * (x + .05), y - .06, .0)], [.03, .055, .05, .012], gold, flat=.35)
            st.balls("eye", [c + (s * x * .96, y, .05)], .034, (coral, jade)[k % 2], subdivisions=3)
    st.balls("string", [c + (0, .32 - .075 * i, .24 + .02 * np.sin(i)) for i in range(5)], .030, pearl)
    st.balls("stringend", [c + (0, -.08, .25)], .05, coral, squash=(1, 1.5, 1), subdivisions=3)
    for s in (1, -1):
        for turn, down in ((52, 42), (70, 58)):
            p = b.skull.at(s * turn, down, .34)
            out = unit(p - b.head.centre)
            u = unit(np.cross(out, [0, 1, 0]))
            v = np.cross(u, out)
            for a in np.linspace(0, 2 * np.pi, 7)[:-1]:
                st.balls("petal", [p + (u * np.cos(a) + v * np.sin(a)) * .085 + out * .03], .058, gold, squash=(1, 1, .7))
            st.balls("flower", [p + out * .07], .050, coral, subdivisions=3)
            for j in range(3):
                q = p + u * (j - 1) * .07 - (0, .12, 0) + out * .06
                st.balls("tassel", [q - (0, .075 * i, 0) for i in range(5)], .022, pearl)
    for s, l in w.lobes(b):
        st.balls("earring", [l, l - (0, .10, 0)], [.03, .055], jade, squash=(1, 1.3, 1), subdivisions=3)
    yellow = st.cloth("silk", "#d9a21f", pattern=("figure", "#9a2418", False), rough=.38, sheen=.6, weave=170)
    trim = st.cloth("trim", "#8c1a1c", pattern=("figure", "#e2b552", True), rough=.45, weave=150)
    on = w.crossed(b, yellow, trim, st.cloth("inner", "#efe6d4", rough=.6), open_at=70, trim_width=11, neck=(30, 24), folds=.03, drape=.18, cols=420, rows=200, attributes={"figure": w.repeat("rosette", 2.6)},
                   trim_attributes={"figure": lambda s, v: np.maximum(w.band_figure("discs", 26)(s, v), w.band_figure("edge")(s, v))})
    dragon = ornament.dragon_roundel()
    medal = st.cloth("medal", "#d9a21f", pattern=("gold", "#8c1a1c", False), rough=.4, weave=170)
    for t0 in (74, -74):
        u, v = np.meshgrid(np.linspace(-1, 1, 180), np.linspace(-1, 1, 180), indexing="ij")
        r, a = np.maximum(np.abs(u), np.abs(v)), np.arctan2(v, u)
        x, y = r * np.cos(a), r * np.sin(a)
        st.grid("medallion", on(t0 + x * 23, 56 - y * 18, .015)[:, ::-1], medal, thickness=.006, attributes={"gold": ornament.sample(dragon, x[:, ::-1] / 2 + .5, y[:, ::-1] / 2 + .5)})


@sitter("Oda Nobunaga", centre=(0, -.50, -.4), height=4.3)
def nobunaga():
    b = Bust(mood="stern", sex="male", age=44, ancestry={"asian": 1}, weight=.28, muscle=.5, skin="#dfb48c", lips="#a5604f", flush=.2, eyes="#20130b", wrinkles=.30,
             shape={"head-oval": .6, "head-invertedtriangular": .4, "head-scale-vert": .2, "nose-scale-vert": .4, "nose-hump": .45, "nose-scale-depth": .3, "nose-scale-horiz": -.3, "cheek-bones": .4, "cheek-volume": -.4, "eye-scale": -.05},
             scalp=([(0, 1.3), (56, 1.2), (66, .52), (74, .20), (84, -.15), (100, -.1), (140, -.4), (180, -.5)], "#3a3230"),
             expression={"mouth-compression": .4, "eyebrows-left-down": .4, "eyebrows-right-down": .4, "eyebrows-left-extern-up": .4, "eyebrows-right-extern-up": .4}, gaze=(-20, 1))
    black = st.hair_material("#14100e", rough=.25)
    b.brows("#14100e", points=((.09, .105), (.21, .139), (.37, .160), (.53, .126)), width=.034, count=360, radius=.0022)
    w.whiskers(b, black, .15, .9, 420, .0023)
    b.grow("chin", lambda p: b.beard_area(p, soul=1, chin=.6) * smooth(.10, .06, np.abs(p[:, 0])), 260, .17, lambda p, t, r: np.tile([0, -1., .2], (len(p), 1)), black, lift=.02, radius=.0023)
    # Shaven crown; sides combed back into a folded topknot
    knot = np.array([0, .98, -1.62])

    def way(p, t, r):
        return knot + (0, 0, -.1) - p
    b.grow("sides", b.hairline([(0, 1.3), (56, 1.2), (64, .55), (72, .16), (78, -.15), (84, -.2), (100, -.1), (140, -.45), (180, -.55)]), 30000,
           lambda r: np.linalg.norm(r - knot, axis=1) * 1.02, way, black, lift=.045, rise=.3, hug=.97, clump=.15, frizz=.004, points=18, radius=.0036)
    b.lock("topknot", [knot + (0, -.12, .02), knot + (0, .06, -.02), knot + (0, .20, .14), knot + (0, .24, .40), knot + (0, .20, .66)], [.13, .10, .085, .10, .115], black, count=4200, twist=.1, frizz=.003, tip=1.)
    cord = st.cloth("cord", "#efe7d6", rough=.6)
    for k in range(4):
        st.tube("cord", [knot + (.115 * np.cos(q), .03 + .035 * k + .02 * np.sin(q), -.01 + .115 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 13)[:-1]], .022, cord, closed=True, n=30)
    # Kataginu: the sleeveless coat with stiff shoulders, green with his crest, over red and white
    white, red = st.cloth("white", "#efe8d8", rough=.7), st.cloth("red", "#a82420", rough=.6)
    silk = st.cloth("kosode", "#efe7d4", pattern=("figure", "#cfc3a2", False), rough=.55, sheen=.4, weave=150)
    on = w.crossed(b, silk, white, red, open_at=66, trim_width=7, neck=(27, 23), folds=.03, drape=.12, attributes={"figure": w.repeat("diamond", 3.)}, cols=300)
    green = st.cloth("green", "#2f4f30", pattern=("figure", "#4a6d43", False), rough=.7, sheen=.4, weave=110)
    crest = st.cloth("crest", "#2f4f30", pattern=("mon", "#efe7d4", False), rough=.7)
    for s in (1, -1):
        rows = []
        for q in np.linspace(0, 1, 40):   # from the neck, over the shoulder, out to the stiff wing
            lo = on(np.array([s * (28 - 14 * v) for v in np.linspace(0, 1, 50)]), np.linspace(34, 126, 50), .07)
            wing = np.stack([s * (2.28 - .80 * np.linspace(0, 1, 50) ** 1.3), -1.55 - 2.6 * np.linspace(0, 1, 50), -.95 + 1.45 * np.linspace(0, 1, 50) ** .8], 1)
            mid = (lo + wing) / 2 + np.stack([0 * wing[:, 0], .24 * (1 - np.linspace(0, 1, 50)), .34 * np.linspace(0, 1, 50) ** .5], 1)
            rows.append(lo * (1 - q) ** 2 + mid * 2 * q * (1 - q) + wing * q ** 2)
        rows = np.array(rows)
        u, v = np.meshgrid(np.linspace(0, 1, 40), np.linspace(0, 1, 50), indexing="ij")
        st.grid("kataginu", rows, green, thickness=.03, levels=1, attributes={"figure": smooth(.12, .06, np.abs((u * 9) % 1 - .5)) * .5})
        # The crest: a five-lobed quince flower
        i, j = np.meshgrid(np.linspace(.36, .66, 70), np.linspace(.20, .44, 70), indexing="ij")
        from scipy.ndimage import map_coordinates
        p = np.stack([map_coordinates(rows[..., k], [i * 39, j * 49], order=1) for k in range(3)], -1)
        x, y = np.meshgrid(np.linspace(-1, 1, 70), np.linspace(-1, 1, 70), indexing="ij")
        r, a = np.hypot(x, y), np.arctan2(x, -y)
        lobe = .62 + .22 * np.abs(np.cos(2.5 * a))
        mon = smooth(lobe + .05, lobe - .02, r) - smooth(lobe - .12, lobe - .18, r) * .9 + smooth(.42 * lobe + .1, .42 * lobe, r) - smooth(.16, .10, r)
        nrm = unit(np.cross(rows[30, 25] - rows[10, 25], rows[20, 30] - rows[20, 10]))
        nrm *= np.sign(nrm[2])
        st.grid("mon", p + nrm * .035, crest, levels=0, attributes={"mon": np.clip(mon, 0, 1)})


@sitter("Suleiman I", centre=(0, -.10, -.4), height=4.9)
def suleiman():
    b = Bust(mood="weary", sex="male", age=52, weight=.22, muscle=.45, skin="#cb9a76", lips="#a0604f", flush=.3, eyes="#3a2618", wrinkles=.34,
             shape={"head-oval": .7, "head-scale-vert": .15, "nose-hump": .9, "nose-scale-depth": .55, "nose-scale-vert": .4, "nose-point": -.6, "nose-scale-horiz": -.2, "cheek-volume": -.4, "cheek-bones": .3, "neck-scale-vert": .3, "chin-width": -.2},
             expression={"mouth-compression": .4}, gaze=(-20, 1))
    brown = st.hair_material("#3a2417", rough=.34)
    b.brows("#2f1d13", points=((.08, .122), (.20, .155), (.37, .160), (.54, .092)), width=.036, count=430)
    w.whiskers(b, brown, .34, 1.15, 1500, .0027)
    b.grow("stubble", lambda p: b.beard_area(p, jaw=.9, chin=.9), 9000, .10, lambda p, t, r: np.tile([0, -1., .15], (len(p), 1)), brown, lift=.015, rise=.2, clump=.1, radius=.0024)
    w.short_hair(b, brown, HAIRLINE, length=.15, count=6000)
    # The enormous turban of the sultan: fine pleats over a tall core, red tip, heron plume
    white = st.cloth("muslin", "#f3eee2", rough=.8, sheen=.6, weave=170, strength=.15)
    turn = np.linspace(-180, 180, 420, endpoint=False)
    foot = b.ring(turn, .50, .06, .20)
    c = foot.mean(0)
    s = np.linspace(0, 1, 90)
    profile = np.interp(s, (0, .06, .2, .4, .6, .78, .9, .97, 1), (1.0, 1.12, 1.42, 1.62, 1.56, 1.24, .82, .42, .02))
    height = np.interp(s, (0, .06, .2, .4, .6, .78, .9, .97, 1), (0, .10, .32, .74, 1.14, 1.46, 1.60, 1.65, 1.66))
    for _ in range(8):
        profile[1:-1] = (profile[:-2] + profile[1:-1] + profile[2:]) / 3
        height[1:-1] = (height[:-2] + height[1:-1] + height[2:]) / 3
    rows = []
    for q, k, h in zip(s, profile, height):
        lean = .16 * q
        pleat = 1 + .022 * np.abs(np.sin(np.radians(turn) * 21 + 5.5 * q)) * np.sin(np.pi * min(1, q * 1.02)) ** .5
        rows.append(c + (foot - c) * np.stack([k * pleat, 0 * pleat + 1 - q, k * pleat], 1) + (0, h, -lean))
    rows = w.clear(b, np.array(rows), .06)
    st.grid("turban", rows, white, wrap_v=True, levels=1)
    w.band(b, "roll", white, .46, .62, .10, .20, .06)
    red = st.cloth("red", "#a5161c", rough=.5, sheen=.7)
    top = rows[-1].mean(0)
    st.balls("tip", [top + (0, .02, 0)], .26, red, squash=(1, .75, 1), subdivisions=4)
    gold = w.gold()
    f = rows[30, 188] + (0, 0, .03)
    w.disc(f, (.1, .15, 1), .15, gold, st.gem("em", "#0d7a50"), st.gem("ruby", "#a01020"))
    w.feather([f + (0, .06, .02), f + (.02, .42, .10), f + (.10, .80, .04), f + (.26, 1.04, -.08)], .12, "#1b1a1c", None, 1500)
    # Red kaftan with small gold buttons under a coat lined with black fur
    kaftan = st.cloth("kaftan", "#b5282a", pattern=("figure", "#d8a64a", True), rough=.55, sheen=.5, weave=130)
    line = [(0, 28), (90, 23), (180, 20)]
    on = b.garment("kaftan", kaftan, top=line, bottom=128, lift=.09, folds=.01, drape=.08, blur=8, cols=420, rows=200, attributes={"figure": w.repeat("damask", 3.)})
    w.stand_collar(b, st.cloth("collar", "#b5282a", rough=.5), low=-.45, high=-.14, lift=.07, gap=8, flare=.03, dip=.16)
    for d in range(33, 126, 7):
        st.balls("button", [on(0, d, .03)], .040, gold, subdivisions=3)
        for s_ in (1, -1):
            st.tube("frog", [on(s_ * 1.5, d, .02), on(s_ * 10, d - .5, .025), on(s_ * 17, d, .02)], .013, gold, sides=6, n=20)
    coat = st.cloth("coat", "#1c2446", pattern=("figure", "#c79a45", True), rough=.6, sheen=.6, weave=130)
    edge = [(0, 128), (22, 120), (30, 88), (38, 58), (56, 36), (100, 27), (180, 23)]
    over = b.garment("coat", coat, top=edge, bottom=130, lift=.20, folds=.02, drape=.14, blur=8, cols=420, rows=200, attributes={"figure": w.repeat("diamond", 1.8)})
    fur = st.hair_material("#17120f", "#3a2c22", .3, name="fur", rough=.45)
    rng = np.random.default_rng(1)
    t = rng.uniform(-175, 175, 36000)
    lo = np.interp(np.abs(t), *np.array(edge, float).T)
    q = over(t, lo + rng.uniform(-2, 13, len(t)))
    out = unit(q - b.trunk.centre)
    k = np.linspace(0, 1, 6)[None, :, None]
    st.strands("fur", q[:, None] + unit(out + (0, -.8, 0) + rng.normal(0, .3, q.shape))[:, None] * k * rng.uniform(.12, .2, (len(t), 1, 1)), .0045, fur)


@sitter("Hiawatha", centre=(0, -.05, -.4), height=5.0)
def hiawatha():
    b = Bust(mood="warm", sex="male", age=38, ancestry={"asian": .5, "caucasian": .5}, weight=.40, muscle=.66, skin="#a9704a", lips="#8f5140", flush=.3, eyes="#1f130b", wrinkles=.22,
             shape={"head-oval": .3, "head-square": .2, "nose-hump": .75, "nose-scale-depth": .4, "nose-scale-vert": .3, "cheek-bones": .7, "mouth-scale-horiz": .2, "chin-prominent": .2, "eye-scale": .05},
             expression={"mouth-compression": .25}, gaze=(-20, 2))
    black = st.hair_material("#120e0c", rough=.25)
    b.brows("#120e0c", points=((.09, .109), (.21, .134), (.37, .139), (.52, .080)), width=.036, count=360, radius=.0023)
    w.long_hair(b, black, end=-2.3, front=80, width=1.1, wave=.012, waves=2, thickness=.09, count=30000)
    # Gustoweh of the Mohawk: a cap covered in split turkey feathers, band of quillwork, three eagle feathers upright
    hide = st.cloth("hide", "#8a5a36", rough=.95, weave=30)
    rows = w.cap(b, hide, y=.62, tilt=.14, height=.66, lift=.09, power=.6)
    band = w.band(b, "band", st.cloth("quill", "#efe6d2", pattern=("figure", "#7a1f1a", False), rough=.7), .50, .72, .12, .14, .04, attributes={"figure": lambda t, s: np.clip(
        smooth(.18, .10, np.abs(np.abs((t / 24) % 1 - .5) * 1.6 - np.abs(s - .5) * 1.4 - .1)) + smooth(.07, .04, np.abs(s - .06)) + smooth(.07, .04, np.abs(s - .94)), 0, 1)}, levels=2, n=280)
    rng = np.random.default_rng(2)
    for i in range(190):   # The layer of small feathers
        turn, q = rng.uniform(-180, 180), rng.uniform(.10, .95)
        p = rows[int(q * 29), int((turn + 180) / 3) % 120]
        out = unit(p - b.head.centre + (0, -.2, 0))
        side = unit(np.cross(out, [0, 1, .1]))
        fall = unit(np.cross(side, out))
        fall = fall * (-1 if fall[1] > 0 else 1)
        way = unit(fall * .75 + out * .4 + side * rng.normal(0, .3))
        w.feather([p, p + way * .20 + out * .05, p + way * .40 + out * .04], .065, rng.choice(["#5a3d28", "#7a5a3c", "#cbbfa8", "#3a2a1e"]), None, 260, seed=i, radius=.0052)
    top = rows[-1].mean(0)
    for x, lean, turn in ((0, 0., 0.), (-.16, -.40, -.1), (.16, .40, .1)):
        f = top + (x, -.03, .02)
        st.tube("socket", [f - (0, .05, 0), f + (lean * .10, .22, 0)], .045, st.plain("bone", "#d9ccb0", rough=.5))
        w.feather([f + (lean * .06, .10, 0), f + (lean * .45, .58, .02), f + (lean * .95, 1.04, -.06)], .16, "#efe9dc", "#1d1815", 2600, seed=int(x * 100) + 30)
    # Deerskin shirt with fringe, wampum with the pattern of the league's belt
    skin_ = st.cloth("deerskin", "#b98d5c", rough=.95, sheen=.5, weave=25, strength=.3)
    line = [(0, 46), (30, 38), (90, 27), (180, 22)]
    on = b.garment("shirt", skin_, top=line, bottom=128, lift=.11, folds=.03, fold_count=6, drape=.12, blur=7)
    w.edging(on, line, 7, st.cloth("quillwork", "#efe6d2", pattern=("figure", "#7a1f1a", False), rough=.7), n=420, across=14, lift=.02, belly=.01, attributes={"figure": w.band_figure("zigzag", 44)})
    fringe = st.hair_material("#b98d5c", name="fringe", rough=.8)
    for s in (1, -1):
        q = np.linspace(26, 118, 260)
        p = on(s * q, 50 + 8 * np.sin(np.radians(q)), .03)
        k = np.linspace(0, 1, 6)[None, :, None]
        out = unit(p - b.trunk.centre)
        st.strands("fringe", p[:, None] + (out[:, None] * .10 + np.array([0, -.42, 0])) * k + rng.normal(0, .012, (260, 6, 3)) * k, .014, fringe, taper=.7)
    purple, white = st.gem("wampum", "#3d2352"), st.plain("shell", "#efe6d6", rough=.3, coat=.6)
    # Belt of wampum worn across the breast: squares joined to a tree
    beads = {0: [], 1: []}
    for i in range(110):
        for j in range(9):
            u, v = i / 109 * 2 - 1, j - 4
            au = abs(u)
            tree = au < .13 and abs(v) <= 3 * (1 - au / .13) + .5
            box = any(abs(au - c) < .085 and not (abs(au - c) < .05 and abs(v) < 2) for c in (.36, .74)) and abs(v) <= 3
            link = v == 0 and (.13 < au < .28 or .44 < au < .66)
            t0, d0 = u * 66, 62 + v * 2.15 + 14 * (1 - u * u)
            beads[int(tree or box or link)].append(on(t0, d0, .05))
    st.balls("wampum0", np.array(beads[0]), .031, purple, squash=(1.1, 1, 1), subdivisions=2)
    st.balls("wampum1", np.array(beads[1]), .031, white, squash=(1.1, 1, 1), subdivisions=2)
    for s, l in w.lobes(b):
        w.disc(l + (s * .02, -.06, .04), (s * .7, 0, .7), .10, white, None, purple)


@sitter("Kamehameha I", centre=(0, -.28, -.4), height=4.7)
def kamehameha():
    b = Bust(mood="stern", sex="male", age=58, ancestry={"asian": .5, "african": .5}, weight=.72, muscle=.8, skin="#7a4c31", lips="#6f4034", flush=.2, eyes="#1a0f09", wrinkles=.65,
             shape={"head-square": .6, "head-rectangular": .3, "nose-scale-horiz": .55, "nose-volume": .4, "nose-nostrils-width": .4, "mouth-lowerlip-volume": .6, "mouth-upperlip-volume": .5, "mouth-scale-horiz": .3, "cheek-bones": .5, "chin-width": .4,
                    "eye-bag": .5, "neck-scale-horiz": .5},
             expression={"mouth-compression": .2, "eyebrows-left-down": .5, "eyebrows-right-down": .5}, gaze=(-20, 1))
    grey = st.hair_material("#5a544e", "#b5aea4", .45, rough=.4)
    b.brows("#3a3430", points=((.08, .109), (.21, .143), (.38, .147), (.54, .084)), width=.05, count=420, second="#9a948a", share=.4)
    w.short_hair(b, grey, HAIRLINE, length=.22, count=16000, clump=.3, curl=1.6, frizz=.03, lift=.06)
    # Mahiole: the crested helmet of feathers
    def down_feathers(rows, colour, wrap, count, length=.09, seed=0, mask=None):
        rng = np.random.default_rng(seed)
        n = np.cross(np.gradient(rows, axis=0), (np.roll(rows, -1, 1) - np.roll(rows, 1, 1)) if wrap else np.gradient(rows, axis=1))
        n = unit(n)
        n *= np.sign(np.einsum("ijk,ijk->ij", n, rows - rows.mean((0, 1)))).mean()
        i, j = rng.uniform(0, rows.shape[0] - 1.01, count), rng.uniform(0, rows.shape[1] - 1.01, count)
        i0, j0 = i.astype(int), j.astype(int)
        fi, fj = (i - i0)[:, None], (j - j0)[:, None]
        p = (rows[i0, j0] * (1 - fi) + rows[i0 + 1, j0] * fi) * (1 - fj) + (rows[i0, j0 + 1] * (1 - fi) + rows[i0 + 1, j0 + 1] * fi) * fj
        m = n[i0, j0]
        down = unit(rows[i0, j0] - rows[i0 + 1, j0] + 1e-6)
        way = unit(m * .45 + down + rng.normal(0, .22, p.shape))
        k = np.linspace(0, 1, 5)[None, :, None]
        use = np.ones(count, bool) if mask is None else mask(i / rows.shape[0], j / rows.shape[1])
        st.strands("feathers", (p[:, None] + m[:, None] * .01 + way[:, None] * k * length * rng.uniform(.7, 1.2, (count, 1, 1)))[use], .0062, st.hair_material(colour, name="f" + colour, rough=.45))
    red, yellow = "#a5161a", "#eda31c"
    turn = np.linspace(-180, 180, 160, endpoint=False)
    edge = np.interp(np.abs(turn), (0, 40, 62, 78, 90, 110, 180), (69, 71, 80, 96, 104, 112, 120))
    s = np.linspace(0, 1, 40)[:, None]
    down = edge[None] * (1 - s) + 1. * s
    shell = b.skull.at(np.broadcast_to(turn, down.shape), np.minimum(down, 112), .11)
    base = st.cloth("base", "#7a1216", rough=.95)
    st.grid("helmet", shell, base, wrap_v=True, thickness=.03, levels=1)
    down_feathers(shell, red, True, 46000)
    # The crest from the forehead to the nape
    q = np.linspace(-1, 1, 70)
    pitch = np.radians(24 + 152 * (q + 1) / 2)
    root = b.skull.at(np.where(pitch < np.pi / 2, 0., 180.), np.degrees(np.abs(np.pi / 2 - pitch)), .10)
    way = np.stack([0 * q, np.sin(pitch), np.cos(pitch)], 1)
    tall = .30 + .16 * np.cos(q * 1.4 + .5)
    sides = []
    for x in (.15, -.15):
        rows = np.array([root + way * (tall * v)[:, None] + (x * (1 - .25 * v ** 2), 0, 0) for v in np.linspace(0, 1, 14)])
        sides.append(rows)
        st.grid("crest", rows, base, levels=1)
    ridge = np.array([sides[0][-1] * (1 - v) + sides[1][-1] * v + way * (.05 * np.sin(np.pi * v)) for v in np.linspace(0, 1, 9)])
    st.grid("ridge", ridge, st.cloth("ridgebase", "#b8881a", rough=.95), levels=1)
    for rows in sides:
        down_feathers(rows, red, False, 9000)
        down_feathers(rows[8:], yellow, False, 9000, seed=3)
    down_feathers(ridge, yellow, False, 14000, seed=5)
    # ʻAhu ʻula: the great cloak of yellow feathers with red crescents
    cloak = st.cloth("cloak", "#b8881a", rough=.95)
    line = [(0, 62), (14, 50), (40, 36), (90, 26), (180, 22)]
    over = b.garment("cloak", cloak, top=line, bottom=130, lift=.18, folds=.05, fold_count=6, drape=.18, blur=8)
    rng = np.random.default_rng(7)
    n = 90000
    t = rng.uniform(-125, 125, n)
    lo = np.interp(np.abs(t), *np.array(line, float).T)
    d = lo + (129 - lo) * np.sqrt(rng.random(n))
    p = over(t, d)
    out = unit(p - b.trunk.centre)
    fall = unit(over(t, d + 1) - p)
    way = unit(out * .35 + fall + rng.normal(0, .22, p.shape))
    k = np.linspace(0, 1, 5)[None, :, None]
    paths = p[:, None] + way[:, None] * k * rng.uniform(.07, .12, (n, 1, 1))
    crescent = (np.hypot((np.abs(t) - 62) / 30, (d - 60) / 26) < 1) & (np.hypot((np.abs(t) - 62) / 30, (d - 46) / 24) > 1)
    crescent |= (np.hypot(t / 26, (d - 122) / 28) < 1) & (np.hypot(t / 24, (d - 134) / 24) > 1)
    crescent |= d - lo < 5
    st.strands("yellow", paths[~crescent], .0066, st.hair_material(yellow, name="fy", rough=.45))
    st.strands("red", paths[crescent], .0066, st.hair_material(red, name="fr", rough=.45))
    # Lei niho palaoa: a hook of whale ivory on braided hair
    hook = b.trunk.at(0, 54, .20)
    st.tube("hook", [hook + (0, .20, -.02), hook + (0, 0, .04), hook + (0, -.20, .06), hook + (0, -.27, .18), hook + (0, -.19, .28)], [.055, .10, .105, .075, .02], st.plain("ivory", "#eadfc0", rough=.3, coat=.5))
    for s_ in (1, -1):
        for j in range(5):
            st.tube("braids", [hook + (s_ * .01, .17, 0), b.trunk.at(s_ * (20 + j), 40 + 1.5 * j, .10), b.trunk.at(s_ * 60, 27 + 1.5 * j, .08), b.trunk.at(s_ * 110, 22 + j, .08)], .024, st.cloth("cordhair", "#1a1310", rough=.6), sides=8)


@sitter("Ramkhamhaeng", centre=(0, -.12, -.4), height=4.9)
def ramkhamhaeng():
    b = Bust(mood="warm", sex="male", age=38, ancestry={"asian": 1}, weight=.45, muscle=.62, skin="#b8835a", lips="#94564a", flush=.2, eyes="#1e120b", wrinkles=.12,
             shape={"head-oval": .7, "nose-scale-vert": .25, "nose-scale-horiz": .15, "nose-hump": .1, "mouth-lowerlip-volume": .5, "mouth-upperlip-volume": .5, "mouth-scale-horiz": .1, "ear-lobe": .8, "eye-eyefold": -.2, "eye-scale": .05},
             expression={"mouth-corner-puller": .3, "mouth-compression": .1}, gaze=(-20, 0))
    black = st.hair_material("#14100e", rough=.28)
    b.brows("#14100e", points=((.07, .143), (.20, .181), (.37, .181), (.54, .109)), width=.028, count=460, radius=.0023)
    w.whiskers(b, black, .09, .8, 420, .002)
    w.short_hair(b, black, HAIRLINE, length=.12, count=9000, clump=.1, frizz=.004, lift=.03)
    gold = w.gold()
    ruby, green = st.gem("ruby", "#a51420"), st.gem("green", "#0d7a50")
    # Tiered crown rising to a spire
    band = w.band(b, "band", gold, .54, lambda t: .84 + .16 * gauss(t, 24) + .05 * np.abs(np.sin(np.radians(t * 6))), .09, .10, .05, flare=.05, n=280)
    w.studs(band, .35, 22, .05, ruby)
    w.studs(np.roll(band, 6, 1), .35, 22, .032, green)
    foot = b.ring(np.linspace(-180, 180, 96, endpoint=False), .82, .08, .06)
    c = foot.mean(0)
    s = np.linspace(0, 1, 120)
    steps = np.interp(s, (0, .10, .11, .24, .25, .36, .37, .47, .48, .57, .58, .66, .67, .74, 1.), (1.0, 1.0, .84, .80, .67, .63, .52, .48, .39, .36, .28, .25, .19, .16, .012))
    high = np.interp(s, (0, .10, .11, .24, .25, .36, .37, .47, .48, .57, .58, .66, .67, .74, 1.), (0, .10, .12, .28, .30, .44, .46, .58, .60, .71, .73, .83, .85, .95, 1.55))
    rows = w.clear(b, np.array([c + (foot - c) * (k, .3, k) + (0, h, -.02) for k, h in zip(steps, high)]), .05)
    st.grid("spire", rows, gold, wrap_v=True, levels=1)
    for i, k in ((11, 40), (31, 34), (44, 28), (57, 22), (69, 16)):
        line = rows[i]
        q = np.linspace(0, 96, k, endpoint=False).astype(int)
        out = unit((line[q] - line.mean(0)) * (1, 0, 1))
        for p, o in zip(line[q], out):
            st.tube("flame", [p + o * .02, p + o * .05 + (0, .07, 0), p + o * .03 + (0, .15, 0)], [.03, .026, .006], gold, n=10, sides=6)
    f = band[-1, 140]
    st.balls("frontgem", [band[8, 140] + (0, .02, .05)], .085, green, squash=(1, 1.3, .7), subdivisions=3)
    st.tube("frontflame", [f + (0, -.05, .02), f + (0, .12, .03), f + (0, .32, -.02)], [.08, .06, .008], gold, flat=.4)
    for s_ in (1, -1):   # Flame-shaped ear ornaments
        p = b.ring([s_ * 78], .46, .12, .1)[0]
        for k, (x, y) in enumerate(((.16, .62), (.22, .40), (.20, .18), (.12, -.05))):
            st.tube("wing", [p + (0, -.35 + .10 * k, 0), p + (s_ * x * .7, y * .5 - .15, -.02), p + (s_ * x * 1.3, y, -.08)], [.06, .06, .008], gold, flat=.4)
        st.balls("winggem", [p + (s_ * .04, -.10, .04)], .05, ruby)
    # Broad collar, armlets and a sash of silk over one shoulder
    plate = st.cloth("collar", "#c8963a", pattern=("figure", "#f2d98c", True), rough=.32, metallic=.85)
    on = lambda t, d, up=0.: b.trunk.at(t, d, np.asarray(up) + .03)
    w.edging(on, [(0, 38), (60, 32), (180, 24)], 19, plate, n=420, across=20, lift=.03, belly=.03, attributes={"figure": lambda s, v: np.maximum(w.band_figure("discs", 40)(s, v), w.band_figure("edge")(s, v))})
    t = np.linspace(-110, 110, 45)
    st.balls("collargems", on(t, 47.5 - 6 * smooth(20, 150, np.abs(t)), .09), .05, ruby)
    st.balls("collardrops", on(t, 60 - 6 * smooth(20, 150, np.abs(t)), .05), .05, gold, squash=(1, 1.7, 1))
    silk = st.cloth("silk", "#8f1c1c", pattern=("figure", "#dcae50", True), rough=.4, sheen=.6, weave=170)
    b.strip("sash", on, [(140, 34), (84, 44), (44, 68), (6, 94), (-34, 120)], [(150, 62), (106, 74), (70, 96), (34, 118), (-6, 138)], silk, n=200, across=60, lift=.07, belly=.05, thickness=.03,
            attributes={"figure": lambda s, v: np.maximum(smooth(.30, .22, np.hypot((s * 16) % 1 - .5, ((v * 4) % 1 - .5))), w.band_figure("edge")(s, v))})
    lower = st.cloth("lower", "#d9b04c", pattern=("figure", "#8f1c1c", False), rough=.45, sheen=.6, weave=150)
    b.garment("wrap", lower, top=[(0, 104), (60, 100), (180, 92)], bottom=132, lift=.07, folds=.02, attributes={"figure": w.repeat("diamond", 3.)}, cols=300)


@sitter("Askia", centre=(0, -.38, -.4), height=4.5)
def askia():
    b = Bust(mood="weary", sex="male", age=52, ancestry={"african": 1}, weight=.48, muscle=.62, skin="#4f3224", lips="#5a342b", flush=.05, eyes="#170d08", wrinkles=.45,
             shape={"head-oval": .5, "head-rectangular": .2, "nose-scale-vert": .15, "nose-scale-horiz": .1, "cheek-bones": .5, "cheek-volume": -.2, "chin-prominent": .1, "eye-bag": .3},
             expression={"mouth-compression": .2, "eyebrows-left-down": .3, "eyebrows-right-down": .3}, gaze=(-20, 1), stubble=.5, stubble_colour="#1a1210")
    grey = st.hair_material("#2a2422", "#a59e95", .38, rough=.45)
    b.brows("#1a1412", points=((.09, .109), (.21, .139), (.37, .143), (.53, .084)), width=.045, count=460, second="#8a847c", share=.2)
    w.beard(b, grey, length=.26, count=17000, jaw=1, point=.4, clump=.2, frizz=.03, curl=2., curl_size=.02, moustache_length=.16, lift=.05)
    # Turban wound under the chin, as worn on the road to Mecca and across the Sahara
    indigo = st.cloth("indigo", "#1d2f5e", rough=.7, sheen=.9, weave=110, strength=.3)
    white = st.cloth("white", "#ece5d6", rough=.85, sheen=.5, weave=110, strength=.3)
    rows = w.turban(b, white, height=.72, bulge=.36, y=.55, tilt=.14, folds=7, slant=1.5, depth=.075, lift=.08)
    n = b.head.joints["neck"][1]
    t = np.linspace(-180, 180, 160, endpoint=False)
    a = np.radians(t)
    rng = np.random.default_rng(3)
    for k in range(6):   # Loose coils about the neck
        ring = b.neck_ring(t, n + .02 - .11 * k + .05 * np.sin(a + k) - .22 * np.cos(a), .10 + .055 * k)
        st.tube("coil", ring[::8] + rng.normal(0, .012, (20, 3)), .115, white, n=160, closed=True, flat=.7)
    for s in (1, -1):   # and up past the ears into the turban
        for k in range(3):
            p = b.ring([s * (84 + 9 * k)], .60, .13)[0]
            st.tube("side", [p, p + (s * .06, -.45, .03), (s * (.72 + .03 * k), -.95, -.75 - .1 * k), (s * .62, -1.45, -.62 - .1 * k)], [.09, .12, .12, .10], white, flat=.5)
    robe = st.cloth("robe", "#1d2f5e", rough=.6, sheen=.9, weave=110, strength=.25)
    gold = w.gold()
    line = [(0, 58), (20, 48), (50, 34), (90, 27), (180, 22)]
    on = b.garment("robe", robe, top=line, bottom=128, lift=.14, folds=.05, fold_count=8, drape=.2, blur=8)
    w.edging(on, line, 9, st.cloth("orphrey", "#1d2f5e", pattern=("figure", "#e0b04c", True), rough=.6), n=560, across=22, lift=.02, belly=.01, attributes={"figure": lambda s, v: np.maximum(w.band_figure("zigzag", 40)(s, v), w.band_figure("edge")(s, v))})
    # Embroidered pocket of the boubou with eight knives
    b.strip("plate", on, [(-20, 72), (-21, 90), (-22, 122)], [(26, 72), (27, 90), (28, 122)], st.cloth("knives", "#1d2f5e", pattern=("figure", "#e0b04c", True), rough=.6), n=160, across=120, lift=.02, thickness=.012,
            attributes={"figure": lambda s, v: np.clip(smooth(.07, .03, np.abs(np.hypot((s - .45) * 1.6, v - .5) - .34)) + smooth(.05, .02, np.abs(np.hypot((s - .45) * 1.6, v - .5) - .22)) +
                                                      smooth(.16, .08, np.abs(np.sin(4 * np.arctan2(v - .5, (s - .45) * 1.6)))) * (np.hypot((s - .45) * 1.6, v - .5) < .34) + smooth(.03, .015, np.minimum(np.abs(v - .03), np.abs(v - .97))), 0, 1)})
    f = rows[14, 92] + (0, 0, .05)
    w.disc(f, (0, .1, 1), .12, gold, None, st.gem("carnelian", "#a53018"))
    p = b.trunk.at(0, 56, .28)
    st.tube("cord", [b.trunk.at(-60, 34, .24), b.trunk.at(-30, 46, .26), p, b.trunk.at(30, 46, .26), b.trunk.at(60, 34, .24)], .02, gold)
    st.mesh("amulet", p + np.array([(x, y, z) for z in (0, .06) for x, y in ((-.13, .10), (.13, .10), (.13, -.12), (-.13, -.12))]), [(4, 7, 6, 5), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], gold, smooth=False)
    st.balls("amuletgem", [p + (0, 0, .07)], .05, st.gem("carn", "#a53018"), subdivisions=3)


@sitter("Genghis Khan", centre=(0, -.55, -.4), height=4.4)
def genghis():
    b = Bust(mood="shrewd", sex="male", age=60, ancestry={"asian": 1}, weight=.80, muscle=.6, skin="#c4906a", lips="#9c5c4c", flush=.55, eyes="#22150d", wrinkles=.42,
             shape={"head-round": .5, "head-square": .3, "head-scale-horiz": .2, "head-fat": .3, "nose-scale-horiz": .25, "nose-volume": .2, "eye-scale": -.12, "cheek-bones": .5, "cheek-volume": .2, "eye-eyefold": .2, "neck-scale-vert": -.3},
             expression={"mouth-compression": .3}, gaze=(-20, 1))
    b.brows("#4a4038", points=((.10, .139), (.22, .160), (.38, .160), (.53, .109)), width=.034, count=280, second="#a8a096", share=.35, radius=.0022)
    grey = st.hair_material("#6d655d", "#cfc8bc", .5, rough=.4)
    w.whiskers(b, grey, .30, 1.35, 800, .0026)
    b.grow("beard", lambda p: b.beard_area(p, chin=1, soul=1, jaw=.12, neck=.05), 2600, lambda r: 1.25 - 1.2 * np.abs(r[:, 0]), lambda p, t, r: np.stack([-r[:, 0] * .9 * t, -1 + 0 * p[:, 0], .30 - .42 * t + 0 * p[:, 0]], 1),
           grey, lift=.07, rise=.4, clump=.4, frizz=.03, points=20, radius=.0028)
    # Hat of white felt with a turned-up brim and flaps over the neck
    felt = st.cloth("felt", "#e9e0cc", rough=.95, sheen=.7, weave=50, strength=.25)
    w.cap(b, felt, y=.66, tilt=.08, height=.60, lift=.09, power=.55)
    w.band(b, "brim", felt, .52, lambda t: .80 + .05 * gauss(t, 40), .11, .06, .05, flare=.05)
    turn = np.linspace(84, 276, 80)
    foot = b.ring(turn, .60, .14, .06)
    rows = []
    for q in np.linspace(0, 1, 26):
        out = unit((foot - b.head.centre) * (1, 0, 1))
        rows.append(foot + (0, -1.25 * q, 0) + out * (.05 + .34 * q ** 1.6))
    st.grid("flap", np.array(rows), felt, thickness=.035, levels=1)
    # Looped braids behind the ears
    dark = st.hair_material("#3a322c", "#a49b90", .35, rough=.35)
    for s in (1, -1):
        p = np.array([s * .88, .0, -.98])
        b.braid("braid", [p, p + (s * .10, -.35, .06), p + (s * .12, -.75, .10), p + (s * .02, -.98, .08), p + (-s * .06, -.70, .02), p + (-s * .04, -.25, -.04)], [.085, .095, .095, .09, .085, .07], dark, turns=5, count=360)
    b.grow("fringe", lambda p: gauss(p[:, 0], .16) * smooth(.52, .62, p[:, 1]) * (p[:, 1] < .8) * (p[:, 2] > 0), 700, .28, lambda p, t, r: np.tile([0, -1., .1], (len(p), 1)), dark, lift=.03, rise=.2)
    cream = st.cloth("deel", "#e6dabd", pattern=("figure", "#cdbb8f", False), rough=.8, sheen=.6, weave=90)
    trim = st.cloth("trim", "#8a5a2c", pattern=("figure", "#dcae50", True), rough=.6)
    w.crossed(b, cream, trim, st.cloth("inner", "#f0e9da", rough=.8), open_at=66, trim_width=9, neck=(29, 24), folds=.045, drape=.2, cols=420, attributes={"figure": w.repeat("damask", 2.4)},
              trim_attributes={"figure": lambda s, v: np.maximum(w.band_figure("greek", 40)(s, .1 + .8 * v) * (np.abs(v - .5) < .34), w.band_figure("edge")(s, v))})
    for s, l in w.lobes(b):
        a = np.linspace(0, 2 * np.pi, 30, endpoint=False)
        st.tube("hoop", np.stack([l[0] + 0 * a + s * .02, l[1] - .08 + .09 * np.sin(a), l[2] + .09 * np.cos(a)], 1), .018, w.gold(), n=40, closed=True)
        st.balls("hoopbead", [l + (s * .02, -.18, 0)], .035, st.gem("turq", "#2fa6a0"))


@sitter("Pachacuti", centre=(0, -.10, -.4), height=4.8)
def pachacuti():
    b = Bust(mood="proud", sex="male", age=45, ancestry={"asian": .6, "caucasian": .4}, weight=.48, muscle=.66, skin="#a5683f", lips="#8c4c3b", flush=.35, eyes="#1d110a", wrinkles=.32,
             shape={"head-square": .3, "head-oval": .2, "nose-hump": .95, "nose-scale-depth": .5, "nose-scale-vert": .3, "nose-point": -.4, "cheek-bones": .8, "mouth-scale-horiz": .2, "mouth-lowerlip-volume": .3, "chin-prominent": .2},
             expression={"mouth-compression": .4, "eyebrows-left-down": .3, "eyebrows-right-down": .3}, gaze=(-20, 2))
    black = st.hair_material("#110d0b", rough=.25)
    b.brows("#110d0b", points=((.09, .109), (.21, .134), (.37, .139), (.52, .080)), width=.038, count=380, radius=.0023)
    w.short_hair(b, black, [(0, .60), (40, .56), (56, .40), (66, .10), (76, -.25), (100, -.35), (180, -.5)], length=.5, count=30000, forward=1., lift=.06, clump=.3, frizz=.004, down=1.1)
    gold = w.gold()
    red, yellow = st.hair_material("#b3141a", name="redwool", rough=.6), st.hair_material("#e2b01f", name="yellowwool", rough=.6)
    # Llautu: a braid wound around the head in many colours; from it hangs the royal fringe, the mascapaicha
    turn = np.linspace(-180, 180, 200, endpoint=False)
    colours = [st.cloth(f"wool{i}", c, rough=.9, sheen=.6) for i, c in enumerate(("#a5161c", "#e2b01f", "#1d5a8c", "#efe6d2"))]
    for k in range(5):
        ring = b.ring(turn, .56 + .085 * k, .13 + .015 * np.sin(k), .12)
        _, a, c = st.frames(ring, True)
        for j in range(3):
            q = np.radians(turn) * 24 + j * 2 * np.pi / 3
            st.tube("llautu", ring + .026 * (np.cos(q)[:, None] * a + np.sin(q)[:, None] * c), .034, colours[(k + j) % 4], n=460, sides=6, closed=True)
    rng = np.random.default_rng(1)
    x = rng.uniform(-24, 24, 3600)
    p = b.ring(np.linspace(-24, 24, 60), .62, .22, .12)[((x + 24) / 48 * 59).astype(int)] + rng.normal(0, .012, (3600, 3))
    k = np.linspace(0, 1, 9)[None, :, None]
    st.strands("mascapaicha", p[:, None] + np.array([0, -.40, .05]) * k + (0, 0, .05) * np.sin(np.pi * k), .0065, red, taper=.9)
    st.balls("tubes", b.ring(np.linspace(-23, 23, 13), .60, .27, .12), .034, gold, squash=(1, 2.6, 1))
    # Gold plate with the sun, and two feathers of the mountain caracara
    f = b.ring([0], .98, .22, .10)[0]
    plate = np.array([[f + (x * (.16 + .16 * v), -.12 + .62 * v + .05 * np.cos(x * 9) * v ** 3, .02 - .05 * v - .05 * x * x) for x in np.linspace(-1, 1, 25)] for v in np.linspace(0, 1, 20)])
    st.grid("plate", plate, gold, thickness=.025, levels=1)
    w.disc(f + (0, .20, .03), (0, .05, 1), .16, gold, None, gold)
    for i in range(12):
        a = 2 * np.pi * i / 12
        st.tube("ray", [f + (np.cos(a) * .17, .20 + np.sin(a) * .17, .05), f + (np.cos(a) * .25, .20 + np.sin(a) * .25, .04)], [.022, .006], gold, n=8, sides=6)
    for s, tip in ((1, "#17130f"), (-1, "#17130f")):
        w.feather([f + (s * .05, .35, -.04), f + (s * .16, .85, -.02), f + (s * .36, 1.30, -.08)], .13, "#f0eadc", tip, 1900, seed=5 + s)
    # Ear discs of gold that gave the nobles their name, big ears
    for s, l in w.lobes(b):
        c = l + (s * .13, -.10, .05)
        w.disc(c, (s, 0, .55), .27, gold, st.gem("turq", "#2fa6a0"), st.gem("shell", "#c23a22"))
        st.tube("spool", [l + (0, -.05, .02), c], .09, gold)
    # Tunic of royal tocapu: every square another figure

    def tocapu(t, d, p):
        u, v = np.radians(t) * 4.4, np.radians(d) * 4.4
        i, j = np.floor(u), np.floor(v)
        a, c = u % 1 - .5, v % 1 - .5
        kind = (np.abs(i * 7 + j * 3) % 5).astype(int)
        r = np.maximum(np.abs(a), np.abs(c))
        shapes = [((r < .34) & (r > .22)) | (r < .10), (np.abs(a) < .09) | (np.abs(c) < .09), np.abs(np.abs(a) - np.abs(c)) < .09, ((a > 0) ^ (c > 0)) & (r < .36), (np.abs(a) + np.abs(c) < .36) & (np.abs(a) + np.abs(c) > .16)]
        return np.clip(np.choose(kind, [q.astype(float) for q in shapes]) * (r < .40) + (r > .455), 0, 1)
    cloth = st.cloth("tocapu", "#9a1f1c", pattern=("figure", "#e8c45a", False), rough=.85, sheen=.5, weave=90)
    line = [(0, 42), (45, 34), (90, 27), (180, 22)]
    on = b.garment("uncu", cloth, top=line, bottom=128, lift=.11, folds=.012, fold_count=5, drape=.12, blur=9, cols=640, rows=320, attributes={"figure": tocapu})
    w.edging(on, line, 6, st.cloth("hem", "#17130f", pattern=("figure", "#efe6d2", False), rough=.8), n=420, across=14, lift=.02, belly=.01, attributes={"figure": w.band_figure("zigzag", 50)})
    w.disc(on(0, 72, .05), (0, .1, 1), .34, gold, st.gem("turq2", "#2fa6a0"), gold)
    for i in range(16):
        a = 2 * np.pi * i / 16
        q = on(0, 72, .06)
        st.tube("sunray", [q + (np.cos(a) * .34, np.sin(a) * .34, 0), q + (np.cos(a) * .46, np.sin(a) * .46, -.02)], [.035, .008], gold, n=8, sides=6)
    mantle = st.cloth("mantle", "#e0c070", pattern=("figure", "#9a1f1c", False), rough=.85, sheen=.6, weave=80)
    edge = [(-180, 26), (-110, 32), (-84, 48), (-70, 80), (-64, 124), (0, 129), (64, 124), (70, 80), (84, 48), (110, 32), (180, 26)]
    b.garment("mantle", mantle, top=edge, bottom=130, lift=.22, folds=.05, fold_count=6, drape=.12, blur=7, cols=420, attributes={"figure": w.repeat("stripe", 3.)})


@sitter("Harald Bluetooth", centre=(0, -.55, -.4), height=4.4)
def harald():
    b = Bust(mood="stern", sex="male", age=52, weight=.62, muscle=.78, skin="#d9a98c", lips="#a6604f", flush=.7, eyes="#7597ab", wrinkles=.55,
             shape={"head-square": .5, "head-rectangular": .3, "nose-scale-vert": .1, "nose-volume": .3, "nose-hump": .2, "cheek-bones": .3, "chin-width": .3, "eye-scale": -.1, "neck-scale-horiz": .4},
             scalp=([(0, .80), (30, .76), (55, .55), (75, .28), (95, .02), (130, -.4), (180, -.55)], "#8a5f34"), expression={"mouth-compression": .2, "eyebrows-left-down": .5, "eyebrows-right-down": .5}, gaze=(-20, 1))
    fair = st.hair_material("#a8743a", "#d8c6a8", .28, rough=.36)
    b.brows("#8a6236", points=((.08, .101), (.21, .134), (.38, .139), (.46, .076)), width=.050, count=560, length=.13)
    w.long_hair(b, fair, end=-1.9, high=34, front=78, width=1.25, wave=.045, waves=3.5, thickness=.15, count=34000)
    w.beard(b, fair, length=.62, count=20000, jaw=1, point=.45, clump=.55, frizz=.022, moustache_length=.46, lift=.10, droop=1.1)
    c = b.head.chin
    gold, silver = w.gold(), w.silver()
    for s, l in ((0, 1.35), (1, 1.0), (-1, 1.0)):   # Beard plaited in three
        b.braid("plait", [c + (s * .22, -.16, .20), c + (s * .26, -.50, .32), c + (s * .27, -.35 - l * .55, .40), c + (s * .26, -.3 - l, .44)], [.13, .12, .10, .055], fair, turns=4.5, count=460)
        q = c + (s * .265, -.24 - l * .85, .43)
        st.tube("bead", [q + (0, .06, 0), q - (0, .06, 0)], .095, silver if s else gold, n=10)
    rows = w.band(b, "crown", gold, .62, .80, .17, .14, .035)
    w.studs(rows, .5, 14, .05, st.gem("garnet", "#8a1420"))
    for i in range(0, 140, 35):
        p = rows[-1][i]
        out = unit((p - b.head.centre) * (1, 0, 1))
        side = np.cross(out, [0, 1, 0])
        st.tube("lily", [p - (0, .04, 0), p + (0, .14, 0), p + (0, .30, 0)], [.05, .05, .01], gold, flat=.5)
        for s in (1, -1):
            st.tube("lily2", [p, p + side * s * .10 + (0, .10, 0), p + side * s * .15 + (0, .03, 0)], [.03, .03, .01], gold, flat=.5)
    wool = st.cloth("tunic", "#23406b", rough=.9, sheen=.5, weave=70, strength=.35)
    line = [(0, 46), (30, 36), (90, 26), (180, 21)]
    on = b.garment("tunic", wool, top=line, bottom=128, lift=.09, folds=.02, drape=.08)
    w.edging(on, line, 7, st.cloth("tablet", "#9a2420", pattern=("figure", "#e0b04c", True), rough=.6), n=460, across=16, lift=.02, belly=.01, attributes={"figure": lambda s, v: np.maximum(w.band_figure("zigzag", 54)(s, v), w.band_figure("edge")(s, v))})
    cloak = st.cloth("cloak", "#6e1f1d", rough=.9, sheen=.7, weave=60, strength=.4)
    edge = [(-180, 27), (-120, 31), (-86, 42), (-62, 62), (-46, 88), (-34, 124), (0, 129), (30, 124), (42, 84), (54, 56), (74, 38), (110, 29), (180, 27)]
    over = b.garment("cloak", cloak, top=edge, bottom=130, lift=.22, folds=.05, fold_count=6, drape=.12, blur=7)
    fur = st.hair_material("#6b5a48", "#cdbfa8", .35, name="fur", rough=.5)
    rng = np.random.default_rng(1)
    t = rng.uniform(-178, 178, 46000)
    lo = np.interp(t, *np.array(edge, float).T)
    q = over(t, np.minimum(lo + rng.uniform(-3, 17, len(t)), 129))
    out = unit(q - b.trunk.centre)
    k = np.linspace(0, 1, 6)[None, :, None]
    st.strands("fur", q[:, None] + unit(out + (0, -.7, 0) + rng.normal(0, .34, q.shape))[:, None] * k * rng.uniform(.18, .30, (len(t), 1, 1)), .005, fur)
    # Penannular brooch on the right shoulder and the hammer that he gave up for the cross
    p = over(-60, 66, .16)
    out = unit(p - b.trunk.centre)
    u = unit(np.cross([0, 1, 0], out))
    v = np.cross(out, u)
    a = np.linspace(.5, 2 * np.pi - .5, 40) - np.pi / 2
    st.tube("brooch", p + (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v) * .23, .042, silver, n=70)
    st.balls("broochends", [p + (np.cos(q_) * u + np.sin(q_) * v) * .23 for q_ in (a[0], a[-1])], .075, silver, subdivisions=3)
    st.tube("broochpin", [p + v * .45, p + out * .05, p - v * .42], [.03, .022, .008], silver)
    p = on(0, 66, .10)
    st.tube("chain", [on(-40, 34, .05), on(-16, 52, .06), p, on(16, 52, .06), on(40, 34, .05)], .018, silver)
    w.cross_pattee(p - (0, .14, -.03), (0, .1, 1), .15, silver)


@sitter("Pacal", centre=(0, .10, -.4), height=5.1)
def pacal():
    b = Bust(mood="proud", sex="male", age=36, ancestry={"asian": .7, "caucasian": .3}, weight=.32, muscle=.56, skin="#a3663d", lips="#8c4a38", flush=.2, eyes="#1c1009", wrinkles=.12,
             shape={"head-oval": .8, "head-scale-vert": .45, "head-back-scale-depth": .2, "forehead-scale-vert": .8, "forehead-trans": -.7, "nose-hump": 1., "nose-greek": 1., "nose-scale-depth": .75, "nose-scale-vert": .6, "nose-point": -.4,
                    "mouth-lowerlip-volume": .7, "mouth-upperlip-volume": .6, "cheek-bones": .6, "cheek-volume": -.3, "eye-eyefold-angle": .3, "chin-prominent": -.2},
             expression={"mouth-part-later": .15}, gaze=(-20, 0))
    black = st.hair_material("#110d0b", rough=.25)
    b.brows("#110d0b", points=((.09, .126), (.21, .151), (.37, .151), (.52, .084)), width=.026, count=260, radius=.0021)
    w.short_hair(b, black, [(0, .70), (40, .64), (54, .44), (64, .10), (76, -.2), (100, -.2), (180, -.5)], length=.7, count=22000, lift=.06, clump=.5, down=-.6, rise=.8)
    jade, dark, shell = ornament.mosaic("jade", "#3f9a72", "#8cc9a0", 17., "#1a2a20"), st.gem("jadebead", "#2f8a63"), st.plain("shell", "#efe4cf", rough=.35, coat=.5)
    red = st.gem("spondylus", "#c2442a")
    # Headband of jade plaques with the jester god
    rows = w.band(b, "band", jade, .66, .96, .12, .16, .05, n=200)
    st.tube("rim", rows[0], .035, dark, n=200, closed=True)
    st.tube("rim2", rows[-1], .035, dark, n=200, closed=True)
    f = rows[7, 100] + (0, 0, .05)
    w.disc(f, (0, .1, 1), .19, dark, shell, red)
    for x in (-1, 0, 1):
        st.tube("leaf", [f + (x * .08, .14, 0), f + (x * .20, .34, .02), f + (x * .32, .42 + .10 * (x == 0), .06)], [.055, .05, .012], dark)
    # Quetzal plumes sweeping up and forward from a tuft, as on the stucco head from his tomb
    top = b.head.crown + (0, .02, .25)
    st.tube("tuft", [top - (0, .15, 0), top + (0, .22, .02), top + (0, .34, .04)], [.24, .20, .16], jade)
    st.tube("tuftring", [top + (.20 * np.cos(a), .24, .02 + .20 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 13)[:-1]], .045, red, closed=True)
    rng = np.random.default_rng(3)
    for i in range(30):
        a = rng.uniform(-1, 1)
        lean = rng.uniform(.4, 1.)
        side = a * 1.05
        back = rng.uniform(-.7, .5)
        g = rng.choice(["#1c7a4a", "#23935a", "#146a58", "#2fa56a"])
        q = top + (a * .12, .22, back * .1)
        w.feather([q, q + (side * .30, .34, back * .3), q + (side * .80, .56 - .12 * abs(a), back * .7 + .1), q + (side * 1.25 * lean, .36 - .45 * abs(a), back * 1. + .25)], .10, g, "#0f4f7a" if i % 3 == 0 else None, 620, seed=i, radius=.0055)
    for i in range(9):
        a = (i - 4) / 4
        q = top + (a * .16, .20, .16)
        w.feather([q, q + (a * .20, .20, .12), q + (a * .42, .30, .26)], .075, "#b3221c", None, 420, seed=50 + i, radius=.0055)
    # Ear flares with counterweights
    for s, l in w.lobes(b):
        c = l + (s * .12, .02, .08)
        a = np.linspace(0, 2 * np.pi, 5)[:-1] + np.pi / 4
        n = unit(np.array([s * .8, 0, .6]))
        u, v = unit(np.cross([0, 1, 0], n)), np.array([0, 1., 0])
        st.tube("flare", [c + (u * np.cos(q) + v * np.sin(q)) * .25 for q in a], .055, dark, n=60, closed=True)
        w.disc(c, n, .20, jade, None, shell)
        st.tube("weight", [c + n * .08, c + n * .20], .05, shell)
        st.balls("drop", [c - v * .34, c - v * .46], [.06, .085], dark, squash=(1, 1.4, 1), subdivisions=3)
    # Net of jade: broad collar of tubular beads over a jaguar pelt
    on = b.garment("base", st.cloth("cotton", "#e8dcc0", rough=.85), top=[(0, 60), (90, 45), (180, 36)], bottom=128, lift=.05, folds=.01)
    for i, d in enumerate(range(33, 76, 6)):
        t = np.linspace(-180, 180, int(118 * np.sin(np.radians(d))), endpoint=False)
        st.balls("collar", b.trunk.at(t, d - 6 * smooth(30, 130, np.abs(t)), .10), .072, red if i in (3,) else (shell if i in (6,) else dark), squash=(.85, 1.35, .85))
    p = b.trunk.at(0, 82, .12)
    m = np.array([[p + (x * .24 * (1 - .25 * v * v), .28 - .56 * v, .14 * (1 - x * x) * np.sin(np.pi * (.15 + .7 * v))) for x in np.linspace(-1, 1, 15)] for v in np.linspace(0, 1, 15)])
    st.grid("mask", m, jade, thickness=.03, levels=1)   # A small mask as pendant
    st.balls("maskeyes", [p + (x, .06, .145) for x in (-.09, .09)], .040, shell)
    st.balls("maskpupils", [p + (x, .06, .180) for x in (-.09, .09)], .018, st.gem("obsidian", "#0a0a0a"))
    st.tube("masknose", [p + (0, .12, .14), p + (0, -.04, .19)], [.02, .04], dark)
    st.tube("maskmouth", [p + (-.09, -.13, .12), p + (0, -.12, .15), p + (.09, -.13, .12)], .022, red)

    def spots(t, d, q):
        u, v = np.radians(t) * 7, np.radians(d) * 7
        row = np.floor(v)
        a, c = (u + .5 * (row % 2) + .15 * np.sin(v * 5)) % 1 - .5, v % 1 - .5
        r = np.hypot(a, c * 1.1)
        return np.clip(smooth(.34, .29, r) - smooth(.20, .15, r) * .85, 0, 1)
    pelt = st.cloth("jaguar", "#c98a3c", pattern=("figure", "#1c130c", False), rough=.95, sheen=.9, weave=30)
    edge = [(-180, 34), (-110, 44), (-80, 60), (-58, 92), (-50, 126), (0, 129), (50, 126), (58, 92), (80, 60), (110, 44), (180, 34)]
    b.garment("pelt", pelt, top=edge, bottom=130, lift=.20, folds=.02, drape=.12, blur=8, cols=520, rows=260, attributes={"figure": spots})


@sitter("Envoy", centre=(0, -.40, -.4), height=4.5)
def envoy():
    """For leaders without a portrait: someone who speaks for them. Grey, so that the game can tint it"""
    b = Bust(sex="male", age=40, weight=.45, skin="#8a8a8a", lips="#6e6e6e", flush=0., eyes="#303030", wrinkles=.2, expression={"mouth-compression": .3}, gaze=(-20, 0))
    b.brows("#3a3a3a")
    grey = st.hair_material("#3a3a3a", rough=.4)
    w.beard(b, grey, length=.25, count=8000, jaw=1, clump=.4)
    cloth = st.cloth("hood", "#b9b9b9", rough=.95, sheen=.5, weave=60, strength=.4)
    # The edge of the hood runs from one side of the breast over the head to the other; behind it closes to a round
    a = np.linspace(-1, 1, 200)
    s = np.clip((np.abs(a) - .5) / .5, 0, 1)
    arch = np.clip(a / .5, -1, 1) * np.pi / 2
    x = 1.02 * np.sin(arch) + np.sign(a) * (.34 * s ** 1.4 + .04 * np.sin(s * 13) * s)
    y = .28 + 1.12 * np.cos(arch) ** .9 - 2.05 * s
    rows = []
    for v in np.linspace(0, 1, 50):
        close = np.cos(v * np.pi / 2 * .985) ** .5
        z = .48 - .30 * np.sin(np.abs(arch)) ** 2 - .35 * s - 2.5 * v
        top = .10 * np.sin(np.pi * min(1, v * 1.6)) * np.cos(arch)
        rows.append(np.stack([x * (close * (1 - s) + s * (1 - .3 * v)), np.where(s > 0, y, .28 + (y - .28) * close) + top, z], 1))
    st.grid("hood", np.array(rows), cloth, thickness=.05, levels=1)
    on = b.garment("cloak", cloth, top=[(0, 40), (60, 30), (180, 20)], bottom=130, lift=.20, folds=.06, fold_count=7, drape=.16, blur=7)
    p = on(0, 50, .06)
    w.disc(p, (0, .15, 1), .17, st.metal("steel", "#d8d8d8", .3), None, st.gem("stone", "#6a6a6a"))

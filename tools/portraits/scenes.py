"""What stands behind each sitter"""
import numpy as np

from present import Backdrop, hexa, smooth

SCENES = {}


def behind(name):
    def add(f):
        SCENES[name] = lambda size: f(size).paint()
        return f
    return add


def poly(*points):
    return lambda d, n: d.polygon([(x * n, y * n) for x, y in points], fill=255)


@behind("Sejong")
def five_peaks(n):
    """The screen behind the Joseon throne: sun, moon and five peaks"""
    b = Backdrop(n, "#6f8f86", "#3c5e5c", 3)
    b.shape(lambda d, s: d.ellipse([q * s for q in (.84, .08, .95, .19)], fill=255), "#c8432c")
    b.shape(lambda d, s: d.ellipse([q * s for q in (.05, .08, .16, .19)], fill=255), "#e9e3d0")
    for x, y, w, c in ((.5, .10, .20, "#2d5a57"), (.24, .26, .17, "#35695f"), (.76, .26, .17, "#35695f"), (.03, .36, .16, "#2b5450"), (.97, .36, .16, "#2b5450")):
        u = np.abs(b.x - x) / w
        top = y + .62 * u ** 1.5 + .012 * np.sin(b.x * 60)
        b.lay(b.y > top, c)
        for k in (.10, .20, .32):
            b.lay(np.exp(-((b.y - top - k) / .010) ** 2) * (u < 1), "#9ab08a", .45)
    b.lay(b.y > .80 + .02 * np.sin(b.x * 30), "#24474e")
    for k in range(5):
        b.lay(np.exp(-((b.y - .83 - .035 * k - .012 * np.abs(np.sin(b.x * 24 + k * 1.6))) / .005) ** 2), "#d7d9c6", .6)
    return b


@behind("George Washington")
def study(n):
    """A column and a drawn curtain; beyond, evening over the river and his house at Mount Vernon"""
    b = Backdrop(n, "#2c2419", "#29241a", 5, ("#5a5236", .5, .45, .4))
    b.drape(-1, .30, "#24405f", 2)
    out = b.x > .60
    t = smooth(.10, .62, b.y)
    b.c = np.where(out[..., None], (hexa("#5f86a4") * (1 - t[..., None]) + hexa("#dcb684") * t[..., None]), b.c)
    for y, k in ((.17, .05), (.28, .04), (.38, .03)):
        b.lay(out * np.exp(-((b.y - y - .02 * np.sin(b.x * 14)) / k) ** 2), "#a58f7c", .45)
    b.lay(out * (b.y > .575 + .012 * np.sin(b.x * 30)), "#4a5138")
    b.lay(out * (b.y > .66) * (b.y < .74), "#7d8076", .8)     # The Potomac
    b.lay(out * (b.y > .74 + .02 * np.sin(b.x * 9)), "#3a3f28")
    b.shape(rect(.80, .505, .985, .580), "#cfc2a2")   # The house: long white front, red roof, cupola, piazza
    b.shape(poly((.790, .507), (.995, .507), (.965, .462), (.820, .462)), "#7d4634")
    b.shape(rect(.880, .435, .905, .464), "#cfc2a2")
    b.shape(poly((.874, .437), (.911, .437), (.8925, .408)), "#7d4634")
    for k in range(8):
        b.shape(rect(.808 + .0225 * k, .520, .813 + .0225 * k, .580), "#efe6cc")
        b.shape(rect(.815 + .0225 * k, .530, .824 + .0225 * k, .566), "#5b4c3a", .8)
    for x, y, r in ((.755, .545, .035), (.725, .560, .025)):
        b.lay(np.hypot(b.x - x, b.y - y) < r, "#2f3a24", .9)
    column(b, .625, .045, "#857a62", "#c2b48c", 0, 1, 4)
    b.c = b.c * .92
    return b


@behind("Montezuma I")
def lake_city(n):
    """Dawn over the lake, the twin temples and the volcanoes"""
    b = Backdrop(n, "#3f6f86", "#e2a45c", 7, ("#ffe0a0", .80, .46, .30))
    b.ridge(.50, .030, "#6d7f92", .8, 3)
    for x, h, w in ((.90, .30, .30), (.62, .37, .24)):
        u = np.abs(b.x - x) / w
        b.lay(b.y > h + .20 * u ** .9 + .05 * smooth(.05, 0, u) * 0, "#5b6d85", .85)
        b.lay((b.y > h + .20 * u ** .9) * (b.y < h + .055 + .012 * np.sin(b.x * 90)), "#e9dcc8", .8)
    b.lay(b.y > .62, "#6f7f7c")
    for k in range(9):
        b.lay(np.exp(-((b.y - .64 - .035 * k) / .004) ** 2) * (np.sin(b.x * 40 + k * 2) > -.2), "#e8c48a", .5)
    for i in range(5):   # The Great Temple: a stepped pyramid with a double stair and twin shrines
        w, y = .30 - .040 * i, .67 - .062 * i
        b.shape(rect(.15 - w, y - .062, .15 + w, y), "#a5785a", 1, .1)
        b.shape(rect(.15 - w, y - .062, .15 + w, y - .050), "#d0a57c")
        b.shape(rect(.15 - w, y - .008, .15 + w, y), "#6d4a38", .8)
    for x in (.095, .205):
        b.shape(rect(x - .045, .36, x + .045, .67), "#c79a70")
        for q in range(16):
            b.shape(rect(x - .036, .366 + .019 * q, x + .036, .371 + .019 * q), "#7d563f", .7)
        b.shape(rect(x - .048, .36, x - .038, .67), "#e0bd90")
        b.shape(rect(x + .038, .36, x + .048, .67), "#8f6448")
    for x, c, dark in ((.095, "#b23a2a", "#7a2018"), (.205, "#2f86a0", "#1c5568")):
        b.shape(rect(x - .050, .255, x + .050, .360), "#e2d2ae")
        b.shape(rect(x - .018, .285, x + .018, .360), "#33201a")
        b.shape(rect(x - .050, .255, x + .050, .272), c)
        b.shape(poly((x - .050, .256), (x + .050, .256), (x + .038, .165), (x - .038, .165)), c)
        for q in range(3):
            for r in (-.022, 0, .022):
                b.lay(np.hypot(b.x - x - r, b.y - .185 - .025 * q) < .0065, "#f0e2bc")
        for q in (-.030, -.010, .010, .030):
            b.shape(poly((x + q - .008, .166), (x + q + .008, .166), (x + q, .138)), dark)
    for x in (.02, .28):   # Braziers
        shine(b, x, .345, .022, "#ffb64a", .95)
    return b


@behind("Catherine")
def palace(n):
    """A gilded hall: mirrors, candles, and the square and the river through a tall window"""
    b = Backdrop(n, "#2f4f49", "#1b2c29", 9, ("#5f8276", .60, .36, .42))
    gold, dim = "#c9a24a", "#8a6a2c"
    b.shape(rect(.70, .04, .97, .86), dim)
    arch(b, .835, .06, .120, "#7f9db0", .84)
    out = (np.abs(b.x - .835) < .120)
    b.lay(out * np.exp(-((b.y - .40) / .12) ** 2), "#e3c39a", .8)
    b.lay(out * (b.y > .48) * (b.y < .60), "#c9b27c")    # Winter Palace, green and white
    b.lay(out * (b.y > .485) * (b.y < .60) * ((b.x * 44) % 1 < .5), "#6f9a86", .9)
    b.lay(out * (b.y > .47) * (b.y < .487), "#efe6cc")
    b.shape(rect(.832, .36, .838, .475), gold)
    b.lay(out * (np.hypot(b.x - .835, (b.y - .465) * .8) < .022), gold)
    b.lay(out * (b.y > .60) * (b.y < .84), "#b9c4c6")
    b.lay(out * (b.y > .68) * (b.y < .72), "#7f98a6")
    for x in (.795, .875):
        b.shape(rect(x - .004, .08, x + .004, .84), "#d9c07a")
    for y in (.30, .56):
        b.shape(rect(.715, y - .004, .955, y + .004), "#d9c07a")
    b.lay(np.abs(np.hypot((b.x - .835), (b.y - .18)) - .128) * (b.y < .18) + (b.y >= .18) < .011, gold)
    for x in (.655, .985):
        b.shape(rect(x - .022, .05, x + .022, .90), "#d6d2bc")
        b.shape(rect(x + .006, .05, x + .022, .90), "#7d8a7c", .7)
        b.shape(rect(x - .030, .05, x + .030, .085), gold)
    for y in (.30, .55):   # Candles on the wall
        for q in (-.022, .022):
            b.shape(rect(.655 + q - .004, y - .035, .655 + q + .004, y), "#efe4c4")
            shine(b, .655 + q, y - .045, .016, "#ffd98a", .95)
        b.shape(rect(.625, y, .685, y + .007), gold)
    b.drape(-1, .34, "#6e1a22", 4)
    b.c = b.c * .92
    return b


# ---------------------------------------------------------------- building blocks

def rect(x0, y0, x1, y1):
    return poly((x0, y0), (x1, y0), (x1, y1), (x0, y1))


def bump(b, x, y, w, h):
    """A smooth hill as a mask: centre, top, half width, height below the top"""
    return b.y > y + h * np.clip(np.abs(b.x - x) / w, 0, 9) ** 1.7


def column(b, x, w, colour, light, top=0., bottom=1., flutes=4, capital=None):
    b.shape(rect(x - w, top, x + w, bottom), colour, 1)
    for k in range(flutes):
        u = x - w + (k + .5) * 2 * w / flutes
        b.shape(rect(u - w * .10, top, u + w * .10, bottom), light, .8 - .5 * k / flutes)
    if capital:
        b.shape(poly((x - w * 1.7, top), (x + w * 1.7, top), (x + w, top + .07), (x - w, top + .07)), capital)


def arch(b, x, y, w, colour, height=1., pointed=False, amount=1.):
    """An opening: straight sides under a round or pointed head"""
    u = np.abs(b.x - x) / w
    head = y + w * (1 - np.sqrt(np.clip(1 - u ** 2, 0, 1))) * (1.6 if pointed else 1.) if not pointed else y + w * 1.5 * u ** 1.6
    b.lay((u < 1) * (b.y > head) * (b.y < height), colour, amount)


def water(b, y, colour, glint, rows=9, seed=0):
    b.lay(b.y > y, colour)
    for k in range(rows):
        b.lay(np.exp(-((b.y - y - .02 - .035 * k) / .004) ** 2) * (np.sin(b.x * 40 + k * 2 + seed) > -.2), glint, .5)


def tree(b, x, y, r, colour, seed=0, trunk="#3a2a1c"):
    b.shape(rect(x - r * .07, y, x + r * .07, y + r * 1.8), trunk)
    rng = np.random.default_rng(seed)
    for _ in range(14):
        a, q = rng.uniform(0, 6.28), rng.uniform(0, .8) * r
        cx, cy, k = x + q * np.cos(a), y + .7 * q * np.sin(a), r * rng.uniform(.25, .45)
        b.lay(np.hypot(b.x - cx, b.y - cy) < k, colour, .8)


def conifers(b, y, colour, count=16, size=.10, seed=0, amount=1.):
    rng = np.random.default_rng(seed)
    for i in range(count):
        x, s = (i + rng.uniform(.1, .9)) / count, size * rng.uniform(.6, 1.3)
        for k in range(4):
            b.shape(poly((x, y - s * 2.2 + k * s * .5), (x - s * (.22 + .13 * k), y - s * 1.2 + k * s * .5), (x + s * (.22 + .13 * k), y - s * 1.2 + k * s * .5)), colour, amount)


def palm(b, x, y, h, colour, seed=0):
    b.shape(poly((x - .008, y), (x + .008, y), (x + .014, y + h), (x - .014, y + h)), "#5a4028")
    rng = np.random.default_rng(seed)
    for k in range(9):
        a = -np.pi * (.02 + .96 * k / 8) + rng.normal(0, .06)
        t = np.linspace(0, 1, 9)
        px, py = x + .13 * t * np.cos(a), y + .12 * t * np.sin(a) + .09 * t ** 2
        b.shape(lambda d, n, px=px, py=py: d.line([(q * n, r * n) for q, r in zip(px, py)], fill=255, width=max(2, n // 70)), colour)


def tiles(b, x0, y0, x1, y1, step, colour, light, amount=.6):
    """A star pattern as in glazed tile"""
    u, v = ((b.x - x0) / step) % 1 - .5, ((b.y - y0) / step) % 1 - .5
    m = (b.x > x0) * (b.x < x1) * (b.y > y0) * (b.y < y1)
    b.lay(m, colour)
    r, a = np.hypot(u, v), np.arctan2(u, v)
    b.lay(m * (np.abs(r - .32 - .06 * np.cos(8 * a)) < .05), light, amount)
    b.lay(m * (r < .11), light, amount)


def shine(b, x, y, r, colour, amount=.7):
    b.lay(np.exp(-((b.x - x) ** 2 + (b.y - y) ** 2) / r ** 2), colour, amount)


# ---------------------------------------------------------------- places

@behind("Napoleon")
def smoke(n):
    """Morning before a battle: tents, standards and gunsmoke"""
    b = Backdrop(n, "#5f6f80", "#c79a68", 11, ("#f0cf98", .75, .55, .34))
    b.ridge(.62, .020, "#7c7a70", .8, 2, "#d9c4a0")
    for x, s in ((.08, .10), (.24, .075), (.90, .11), (.76, .07)):
        b.shape(poly((x, .70 - s), (x - s, .78), (x + s, .78)), "#cfc3a8")
        b.shape(poly((x, .70 - s), (x - s * .15, .78), (x + s * .2, .78)), "#6d6250", .8)
    for x, y in ((.14, .30), (.84, .36), (.93, .42)):
        b.shape(rect(x - .003, y, x + .003, .80), "#3c3226")
        for k, c in enumerate(("#22408c", "#e9e2d0", "#a5222a")):
            b.shape(poly((x + .035 * k, y + .01 + .004 * k), (x + .035 * (k + 1), y + .015 + .004 * k), (x + .035 * (k + 1), y + .085), (x + .035 * k, y + .08)), c)
    b.lay(b.y > .78, "#6b5a3c")
    shine(b, .10, .60, .12, "#d8cdb8", .5)
    return b


@behind("Otto von Bismarck")
def panelled_office(n):
    b = Backdrop(n, "#3b2c1f", "#1f1711", 12, ("#6a4e33", .62, .34, .40))
    for x in (.06, .30, .70, .94):
        b.shape(rect(x - .10, .10, x + .10, .92), "#4a3523", .7)
        b.shape(rect(x - .085, .115, x + .085, .905), "#33241a", .8)
    b.shape(rect(.66, .06, .98, .50), "#a98543", .9)   # A map on the wall, in a gilt frame
    b.shape(rect(.68, .08, .96, .48), "#cdbb8c")
    b.shape(rect(.68, .08, .96, .16), "#8fa8ac")   # A map: the two seas, the empire in the middle, its neighbours
    b.shape(poly((.68, .16), (.74, .13), (.76, .16), (.755, .10), (.785, .09), (.79, .155), (.85, .17), (.93, .13), (.96, .15), (.96, .20), (.68, .20)), "#cdbb8c")
    b.shape(poly((.745, .17), (.78, .165), (.83, .18), (.885, .155), (.93, .15), (.925, .20), (.87, .21), (.86, .26), (.885, .31), (.845, .33), (.835, .39), (.785, .40), (.76, .385), (.765, .33), (.725, .30), (.73, .23)), "#6d7f63")
    b.shape(poly((.845, .33), (.885, .31), (.96, .33), (.96, .43), (.86, .42), (.835, .39)), "#c79a58")
    b.shape(poly((.68, .27), (.725, .30), (.765, .33), (.755, .39), (.70, .45), (.68, .45)), "#a58aa0")
    for x, y in ((.835, .215), (.765, .235), (.80, .37)):
        b.lay(np.hypot(b.x - x, b.y - y) < .007, "#8c2a22")
    b.lay((np.abs(b.y - .455) < .004) * (b.x > .84) * (b.x < .94), "#4a3a28")
    b.drape(-1, .22, "#2f4636", 1)
    return b


@behind("Gandhi")
def ashram(n):
    """Whitewashed wall, a window and a spinning wheel in the morning"""
    b = Backdrop(n, "#c9b48c", "#9a7d55", 13, ("#efdcb0", .70, .34, .45))
    b.shape(rect(.72, .12, .97, .52), "#6b4c2e")
    b.shape(rect(.745, .145, .945, .495), "#a9c3b8")
    tree(b, .85, .36, .10, "#5b7f45", 4)
    for x in (.795, .845, .895):
        b.shape(rect(x - .005, .145, x + .005, .495), "#6b4c2e")
    r = np.hypot(b.x - .12, b.y - .66)
    b.lay(np.abs(r - .13) < .010, "#5a3c22")
    b.lay((np.abs(np.sin(6 * np.arctan2(b.y - .66, b.x - .12))) < .13) * (r < .13), "#5a3c22", .9)
    b.shape(rect(.0, .80, .30, .83), "#5a3c22")
    b.lay(b.y > .90, "#8a6a44")
    return b


@behind("Elizabeth")
def great_window(n):
    """The Channel through a leaded window, with ships and their fire"""
    b = Backdrop(n, "#3a2a20", "#241912", 14)
    b.shape(rect(.62, .06, 1.0, .62), "#b9a37c")
    b.lay((b.x > .64) * (b.y > .08) * (b.y < .60), "#8fa6ae")
    b.lay((b.x > .64) * (b.y > .42) * (b.y < .60), "#47656c")
    for x, s in ((.74, .07), (.90, .10)):
        b.shape(poly((x - s * .8, .43), (x + s * .8, .42), (x + s * .5, .47), (x - s * .6, .47)), "#4a3120")
        for q in (-.4, 0, .4):
            b.shape(poly((x + s * q - .016 * s * 10, .42), (x + s * q + .018 * s * 10, .42), (x + s * q + .012 * s * 10, .42 - s * 1.1), (x + s * q - .010 * s * 10, .42 - s * 1.1)), "#e9dfc6")
    u, v = (b.x + b.y) * 17 % 1, (b.x - b.y) * 17 % 1
    b.lay((b.x > .64) * (b.y > .08) * (b.y < .60) * ((u < .06) | (v < .06)), "#2f2a26", .7)
    b.shape(rect(.81, .06, .825, .62), "#b9a37c")
    b.drape(-1, .40, "#7a1f26", 3)
    return b


@behind("Maria Theresa")
def schoenbrunn(n):
    """A white and gold room looking into the gardens"""
    b = Backdrop(n, "#d8d0bd", "#a89b84", 15, ("#f0e8d2", .5, .3, .4))
    b.shape(rect(.68, .04, .98, .80), "#c7a457")
    arch(b, .83, .08, .13, "#9fbcc6", .78)
    b.lay((np.abs(b.x - .83) < .13) * (b.y > .50) * (b.y < .78), "#6f8f5a")
    b.shape(rect(.73, .44, .93, .505), "#d9c27a")   # The Gloriette on its hill
    for k in range(9):
        arch(b, .745 + .0213 * k, .455, .0075, "#7f95a0", .505)
    b.shape(rect(.795, .40, .865, .445), "#d9c27a")
    b.shape(poly((.79, .402), (.87, .402), (.83, .375)), "#c2a75c")
    for x in (.05, .20):
        b.shape(rect(x - .055, .10, x + .055, .86), "#c7a457", .8)
        b.shape(rect(x - .047, .11, x + .047, .85), "#e4dcc8")
        b.lay((np.abs(np.hypot((b.x - x) * 1.3, b.y - .40) - .045) < .007), "#c7a457", .9)
    b.drape(-1, .16, "#9c2230", 5)
    return b


@behind("William of Orange")
def dutch_sky(n):
    """Low land, high sky, sails and a church tower"""
    b = Backdrop(n, "#5f7484", "#d8b98a", 16, ("#ecd9ae", .70, .50, .32))
    for x, y, r in ((.15, .20, .17), (.82, .16, .20), (.60, .30, .14)):
        shine(b, x, y, r, "#b9b3a6", .6)
    b.lay(b.y > .66, "#5d6340")
    water(b, .72, "#6d7c7a", "#d9c79c", 7)
    b.shape(rect(.86, .44, .90, .68), "#5c4a3a")
    b.shape(poly((.855, .44), (.905, .44), (.88, .30)), "#43515a")
    b.shape(poly((.09, .68), (.15, .68), (.14, .50), (.10, .50)), "#6a4c34")
    for a in (.5, 2.07, 3.64, 5.21):
        b.shape(lambda d, s, a=a: d.line([(.12 * s, .50 * s), ((.12 + .12 * np.cos(a)) * s, (.50 + .12 * np.sin(a)) * s)], fill=255, width=s // 60), "#cdbf9f")
    for x in (.68, .76):
        b.shape(poly((x, .60), (x + .045, .71), (x, .71)), "#c9793a")
    return b


@behind("Gustavus Adolphus")
def northern_camp(n):
    b = Backdrop(n, "#54697c", "#a9a59a", 17, ("#dfd8c4", .72, .44, .30))
    b.ridge(.58, .022, "#566a68", .9, 5, "#b9bdb4")
    conifers(b, .74, "#24382f", 15, .11, 3)
    b.lay(b.y > .73, "#5c6048")
    for x in (.10, .90):
        b.shape(rect(x - .004, .18, x + .004, .86), "#3a2c1e")
        b.shape(poly((x, .19), (x + (.20 if x < .5 else -.20), .21), (x + (.18 if x < .5 else -.18), .37), (x, .38)), "#1f4f97")
        y0 = .285
        b.shape(poly((x, y0 - .018), (x + (.19 if x < .5 else -.19), y0 - .010), (x + (.19 if x < .5 else -.19), y0 + .024), (x, y0 + .018)), "#e6b92e")
        cx = x + (.07 if x < .5 else -.07)
        b.shape(rect(cx - .016, .195, cx + .016, .375), "#e6b92e")
    return b


@behind("Isabella")
def alhambra(n):
    """A Moorish arch and a caravel on the sea beyond"""
    b = Backdrop(n, "#8a5f3c", "#5a3a26", 18, ("#b98a58", .5, .3, .4))
    for x in (.13, .87):
        arch(b, x, .10, .17, "#d9a24c", .84, False)
        arch(b, x, .13, .14, "#9fb7bd", .84, False)
        b.lay((np.abs(b.x - x) < .14) * (b.y > .52) * (b.y < .84), "#3d6a78")
        column(b, x - .17, .018, "#d8c6a4", "#f0e4c8", .30, .90, 2, "#e8d8b4")
        column(b, x + .17, .018, "#d8c6a4", "#f0e4c8", .30, .90, 2, "#e8d8b4")
    b.shape(poly((.80, .545), (.94, .54), (.92, .575), (.82, .575)), "#4a2e1c")
    for x, h in ((.845, .16), (.89, .20)):
        b.shape(poly((x - .026, .53), (x + .026, .53), (x + .020, .53 - h), (x - .020, .53 - h)), "#efe6cf")
        b.shape(rect(x - .006, .53 - h * .8, x + .006, .53 - h * .3), "#a5222a")
    tiles(b, 0, .84, 1, 1, .055, "#2f5f7a", "#e3d6b2")
    return b


@behind("Haile Selassie")
def highlands(n):
    """The Simien highlands and a round church"""
    b = Backdrop(n, "#5f8aa0", "#e0b878", 19, ("#f2d9a0", .70, .40, .30))
    for x, y, w, c in ((.10, .36, .16, "#77859a"), (.30, .46, .14, "#8290a0"), (.88, .34, .18, "#6d7a90"), (.68, .48, .13, "#8794a0")):
        b.lay(b.y > y + .5 * np.clip(np.abs(b.x - x) / w - .45, 0, 9) ** .8, c, .9)
    b.ridge(.66, .030, "#5d7048", 1., 4, "#c3bd90")
    b.lay(b.y > .78, "#7a7440")
    b.shape(rect(.74, .60, .94, .74), "#c9a878")
    b.shape(poly((.70, .61), (.98, .61), (.84, .44)), "#7a5a34")
    b.shape(rect(.835, .36, .845, .45), "#d8b04a")
    b.shape(rect(.815, .385, .865, .395), "#d8b04a")
    b.shape(rect(.815, .65, .865, .74), "#4a3322")
    tree(b, .10, .62, .11, "#3f6238", 2)
    return b


@behind("Ramesses II")
def hypostyle(n):
    """Painted columns, and the river beyond"""
    b = Backdrop(n, "#d59a52", "#b06f38", 20, ("#ffe2a0", .5, .36, .32))
    water(b, .66, "#4f8290", "#f0d49a", 4)
    b.lay(b.y > .80, "#c2935a")
    for x, h in ((.36, .20), (.64, .16)):
        b.shape(poly((x, .66 - h), (x - h * .8, .66), (x + h * .8, .66)), "#c98e50", .9)
        b.shape(poly((x, .66 - h), (x + h * .15, .66), (x + h * .8, .66)), "#9c6638", .8)
    for x in (.07, .93):
        b.shape(rect(x - .085, .14, x + .085, 1), "#c9a066")
        b.shape(rect(x + .02, .14, x + .085, 1), "#a87a48", .7)
        b.shape(poly((x - .15, .02), (x + .15, .02), (x + .085, .16), (x - .085, .16)), "#3f7f78")
        for k in range(7):
            q = x - .12 + .04 * k
            b.shape(poly((q - .012, .02), (q + .012, .02), (x + (q - x) * .6, .16)), ("#d8a640", "#b0432c")[k % 2], .9)
        for y, c in ((.18, "#2f5f9a"), (.21, "#b0432c"), (.24, "#d8a640"), (.60, "#2f5f9a"), (.63, "#b0432c")):
            b.shape(rect(x - .085, y, x + .085, y + .022), c, .9)
        for i in range(5):   # Signs that stand for writing
            for j in range(3):
                y0, x0 = .30 + .055 * i, x - .055 + .042 * j
                b.shape((rect(x0, y0, x0 + .022, y0 + .030), poly((x0, y0 + .03), (x0 + .012, y0), (x0 + .025, y0 + .03)), rect(x0, y0 + .012, x0 + .028, y0 + .018))[(i * 2 + j) % 3], "#7a3a24", .8)
    b.shape(rect(0, 0, 1, .035), "#2f5f9a")
    return b


@behind("Augustus Caesar")
def forum(n):
    b = Backdrop(n, "#6f9ab4", "#e2bd88", 21, ("#f7e2b4", .74, .44, .32))
    b.ridge(.56, .018, "#8b9a86", .9, 6)
    for x in (.60, .665, .73, .795, .86, .925, .99):
        b.shape(rect(x - .013, .34, x + .013, .66), "#e6dcc6")
        b.shape(rect(x + .003, .34, x + .013, .66), "#a99a80", .8)
    b.shape(rect(.57, .29, 1.02, .345), "#d8ccb2")
    b.shape(poly((.57, .29), (1.02, .29), (.795, .17)), "#c9bb9c")
    b.shape(poly((.64, .283), (.95, .283), (.795, .20)), "#8f8068", .7)
    b.shape(rect(.55, .66, 1.0, .70), "#cfc0a2")
    b.lay(b.y > .70, "#a89472")
    b.shape(rect(.0, .0, .16, 1), "#b9a988")
    b.shape(rect(.11, .0, .16, 1), "#8c7c60", .8)
    b.drape(-1, .15, "#6a1f3f", 2)

    return b


@behind("Nebuchadnezzar II")
def ishtar_gate(n):
    """Blue glazed brick with bulls in relief"""
    b = Backdrop(n, "#1f4f86", "#163a66", 22, ("#3f78ae", .6, .34, .45))
    b.lay(((b.y * 34) % 1 < .10) | (((b.x * 17 + .5 * (np.floor(b.y * 34) % 2)) % 1) < .05), "#12305a", .45)
    for y in (.06, .50, .90):
        b.lay(np.abs(b.y - y) < .026, "#d8b45c", .9)
        u = (b.x * 13) % 1 - .5
        r, a = np.hypot(u / 13, (b.y - y)), np.arctan2(u, (b.y - y) * 13)
        b.lay((r < .020 + .004 * np.cos(8 * a)), "#efe6cc")
        b.lay(r < .007, "#c9862c")
    for x, y, s in ((.05, .28, 1), (.93, .28, -1), (.05, .70, 1), (.93, .70, -1)):   # Bulls
        q = lambda px, py: (x + s * px * .15, y + py * .15)
        b.shape(poly(q(-.7, -.25), q(.35, -.32), q(.55, -.55), q(.85, -.45), q(1., -.2), q(.75, -.08), q(.55, .12), q(.5, .62), q(.38, .62), q(.33, .18), q(-.35, .15), q(-.42, .62), q(-.56, .62), q(-.62, .1), q(-.78, .5), q(-.84, .5)), "#dcae52")
        b.shape(poly(q(.62, -.5), q(.80, -.86), q(.76, -.48)), "#efe6cc")
    return b


@behind("Darius I")
def apadana(n):
    """Columns with bull capitals at Persepolis, evening"""
    b = Backdrop(n, "#4f6f92", "#e39a5a", 23, ("#ffd694", .54, .56, .30))
    b.ridge(.64, .035, "#7d5f66", .9, 8)
    b.lay(b.y > .74, "#a5764c")
    for x, w in ((.07, .035), (.24, .024), (.78, .024), (.93, .035)):
        top = .20 if w > .03 else .32
        column(b, x, w, "#a8845c", "#e0bf8c", top, .86 if w > .03 else .76, 4)
        k = w / .035
        for s in (-1, 1):   # Kneeling bulls back to back
            b.shape(poly((x, top), (x + s * .085 * k, top - .005), (x + s * .10 * k, top - .05 * k), (x + s * .075 * k, top - .085 * k), (x + s * .05 * k, top - .055 * k), (x, top - .045 * k)), "#c79c68")
            b.shape(poly((x + s * .075 * k, top - .08 * k), (x + s * .095 * k, top - .125 * k), (x + s * .085 * k, top - .07 * k)), "#e8cf9c")
        b.shape(rect(x - .10 * k, top - .065 * k, x + .10 * k, top - .055 * k), "#6d4c34", 0.)
    return b


@behind("Alexander")
def march(n):
    """Long spears under a wide Asian sky"""
    b = Backdrop(n, "#48769a", "#ecc488", 24, ("#fff0c4", .24, .34, .30))
    b.ridge(.60, .055, "#8a8fa0", .8, 9, "#e6cfa8")
    b.ridge(.72, .030, "#a08458", 1., 10)
    b.lay(b.y > .80, "#a5834e")
    rng = np.random.default_rng(6)
    for i in range(26):
        x = rng.uniform(.0, 1.0)
        lean = .10 + rng.normal(0, .015)
        y = rng.uniform(.10, .34)
        b.shape(lambda d, s, x=x, y=y, lean=lean: d.line([(x * s, .92 * s), ((x + lean) * s, y * s)], fill=255, width=max(2, s // 200)), "#4a3420", .9)
        b.shape(poly((x + lean - .008, y + .01), (x + lean + .008, y + .01), (x + lean + .004, y - .04)), "#d6d3c6")
    for i in range(12):
        b.lay(np.hypot(b.x - (i + .5) / 12, b.y - .90) < .055, "#8f6a30" if i % 2 else "#a5762f")
        b.lay(np.abs(np.hypot(b.x - (i + .5) / 12, b.y - .90) - .045) < .005, "#5a3c1c", .8)
    return b


@behind("Dido")
def cothon(n):
    """The round harbour of Carthage"""
    b = Backdrop(n, "#3f7fa0", "#f0c890", 25, ("#ffe6b4", .20, .40, .28))
    b.ridge(.46, .020, "#7f8a94", .8, 3)
    water(b, .52, "#2f7f94", "#f4deb0", 8)
    e = np.hypot((b.x - .82) / .26, (b.y - .62) / .085)
    b.lay((e < 1) & (e > .74), "#e0cba0")
    b.lay(e < .34, "#d6bd90")
    for k in range(9):
        a = np.pi * (k + .3) / 9
        x, y = .82 + .225 * np.cos(a), .62 - .072 * np.sin(a)
        b.shape(rect(x - .008, y - .055, x + .008, y), "#f2e6c8")
    b.shape(rect(.79, .50, .85, .60), "#efe0ba")
    b.shape(rect(.78, .49, .86, .505), "#a5402c")
    for x, y, s in ((.14, .64, .10), (.27, .57, .06)):
        b.shape(poly((x - s, y - s * .10), (x + s, y - s * .10), (x + s * .8, y + s * .16), (x - s * .8, y + s * .16)), "#5a2f1c")
        b.shape(poly((x - s * .5, y - s * .22), (x + s * .5, y - s * .22), (x + s * .42, y - s * 1.1), (x - s * .42, y - s * 1.1)), "#7a2468")
        b.shape(rect(x - s * .5, y - s * .7, x + s * .5, y - s * .6), "#e4c46c", .8)
    b.lay(b.y > .84, "#c9a468")
    column(b, .02, .045, "#d8c49c", "#f4e8c8", 0, 1, 3)
    return b


@behind("Boudicca")
def britain(n):
    """Rain over the downs, a round house and a burning horizon"""
    b = Backdrop(n, "#48545e", "#8f8a78", 26, ("#e08a3c", .12, .60, .18))
    for x, y, r in ((.2, .14, .22), (.6, .10, .2), (.9, .24, .2)):
        shine(b, x, y, r, "#343e48", .7)
    b.ridge(.62, .018, "#50604c", 1., 7)
    for x in (.06, .12, .19):
        shine(b, x, .53, .055, "#3a3230", .8)
        shine(b, x, .60, .024, "#ffb347", .95)
    b.ridge(.74, .025, "#5f7a44", 1., 12)
    b.shape(rect(.76, .66, .98, .77), "#9a8560")   # Round house: low wattle wall under a steep thatch
    for x in np.arange(.77, .98, .022):
        b.shape(rect(x, .66, x + .005, .77), "#5c4a2e", .8)
    b.shape(rect(.835, .675, .890, .77), "#2a2018")
    u = np.abs(b.x - .87) / .155
    b.lay((u < 1) * (b.y > .43 + .245 * u ** .85) * (b.y < .675), "#8a7240")
    b.lay((u < 1) * (b.y > .43 + .245 * u ** .85) * (b.y < .675) * (b.x > .89), "#5c4826", .7)
    b.lay((u < 1) * (b.y > .43 + .245 * u ** .85) * (b.y < .675) * (np.abs((b.x - .87) / np.maximum(b.y - .40, .01)) * 14 % 1 < .22), "#5c4826", .6)
    shine(b, .87, .40, .045, "#9a9a96", .5)
    b.lay((np.abs(np.sin((b.x * 3 - b.y) * 60)) < .10) * (b.y < .7), "#aab4ba", .20)
    return b


@behind("Attila the Hun")
def steppe(n):
    b = Backdrop(n, "#5a5f78", "#d98a4c", 27, ("#ffcf80", .78, .58, .24))
    for y in (.16, .27, .38):
        b.lay(np.exp(-((b.y - y - .02 * np.sin(b.x * 7 + y * 30)) / .022) ** 2), "#a8636a", .5)
    b.ridge(.66, .012, "#7a5a44", 1., 4)
    b.lay(b.y > .70, "#8a6a34")
    for x, s in ((.10, .10), (.27, .06), (.93, .085)):   # Felt tents
        b.lay((np.hypot((b.x - x) / s, (b.y - .74) / (s * .85)) < 1) * (b.y < .74), "#cdbb98")
        b.shape(rect(x - s, .74, x + s, .74 + s * .55), "#b5a07a")
        b.shape(rect(x - s, .74, x + s, .74 + s * .10), "#8a2f22", .9)
    for i in range(7):   # Riders far off
        x = .52 + .055 * i
        b.shape(poly((x - .016, .69), (x + .014, .69), (x + .020, .665), (x - .014, .670)), "#33241c")
        b.shape(rect(x - .003, .635, x + .004, .67), "#33241c")
    return b


@behind("Harun al-Rashid")
def baghdad(n):
    """Night over the round city: domes, a crescent and lamps"""
    b = Backdrop(n, "#14284a", "#3f5f86", 28, ("#7f8fae", .74, .48, .30))
    rng = np.random.default_rng(3)
    for _ in range(46):
        b.lay(np.hypot(b.x - rng.random(), b.y - rng.random() * .45) < rng.uniform(.0015, .0035), "#f2ead0", 1)
    b.lay((np.hypot(b.x - .84, b.y - .16) < .055) & (np.hypot(b.x - .865, b.y - .15) > .050), "#f4e6b4")
    for x, w, y, c in ((.20, .10, .52, "#2f6f78"), (.72, .075, .56, "#3a7f80"), (.90, .11, .50, "#2f6f78")):
        u = np.abs(b.x - x) / w
        b.lay((u < 1) * (b.y > y - w * 1.25 * np.clip(1 - u ** 2.4, 0, 1) ** .6) * (b.y < y + .02), c)
        b.shape(rect(x - w * 1.05, y, x + w * 1.05, .90), "#a88a5c", 1, .3)
        b.shape(rect(x - .003, y - w * 1.25 - .05, x + .003, y - w * 1.2), "#e0b850")
        arch(b, x, y + .10, w * .35, "#f0b860", .86, True)
    for x in (.05, .36):
        b.shape(rect(x - .020, .28, x + .020, .90), "#b0946a")
        b.shape(rect(x - .032, .36, x + .032, .38), "#d6b888")
        b.shape(poly((x - .022, .28), (x + .022, .28), (x, .19)), "#2f6f78")
    b.lay(b.y > .86, "#5a4a3c")
    return b


@behind("Theodora")
def mosaic_gold(n):
    """Gold mosaic and a shell niche, as in Ravenna"""
    b = Backdrop(n, "#c9983a", "#9c6f26", 29, ("#f0cf74", .5, .32, .42))
    arch(b, .5, .02, .40, "#2f6f5c", 1.)
    arch(b, .5, .06, .36, "#c79a3c", 1.)
    a = np.arctan2(b.x - .5, .62 - b.y)
    r = np.hypot(b.x - .5, b.y - .62)
    b.lay((np.sin(a * 22) > .1) * (r < .56) * (r > .20) * (b.y < .5), "#e6c464", .7)
    for x in (.06, .94):
        b.shape(rect(x - .035, .10, x + .035, 1), "#7a2f3a")
        for y in np.arange(.14, 1, .10):
            b.lay(np.abs(b.x - x) / .024 + np.abs(b.y - y) / .036 < 1, "#e6cf8c", .95)
            b.lay(np.abs(b.x - x) / .012 + np.abs(b.y - y) / .018 < 1, "#1f5f56", .95)
    b.lay(((b.x * 90) % 1 < .16) | ((b.y * 90) % 1 < .16), "#5a4018", .30)
    return b


@behind("Wu Zetian")
def tang_hall(n):
    """Red columns, a gilded screen of peonies"""
    b = Backdrop(n, "#a5752c", "#7a4c1c", 30, ("#dcae54", .5, .34, .44))
    rng = np.random.default_rng(8)
    for _ in range(13):   # Branches with peonies
        x, y = rng.uniform(.14, .86), rng.uniform(.10, .86)
        c = rng.choice(["#c8485a", "#e08a8c", "#efe0cc"])
        for k in range(7):
            q = 2 * np.pi * k / 7
            b.lay(np.hypot(b.x - x - .028 * np.cos(q), b.y - y - .028 * np.sin(q)) < .024, c, .8)
        b.lay(np.hypot(b.x - x, b.y - y) < .016, "#d8a030")
        for q in rng.uniform(0, 6.28, 3):
            b.lay(np.hypot((b.x - x - .07 * np.cos(q)) * 1.2, (b.y - y - .07 * np.sin(q)) * 2) < .030, "#3f6a44", .85)
    for x in (.05, .95):
        b.shape(rect(x - .055, 0, x + .055, 1), "#8c1f1c")
        b.shape(rect(x - .030, 0, x - .012, 1), "#c8473a", .7)
    b.shape(rect(0, 0, 1, .055), "#1f5a50")
    for k in range(12):
        b.shape(rect(k / 12 + .015, .010, k / 12 + .068, .045), "#d8a640", .85)
    return b


@behind("Oda Nobunaga")
def azuchi(n):
    """Gold leaf clouds, a pine and the castle on its hill"""
    b = Backdrop(n, "#c79a42", "#a5762c", 31, ("#ecc970", .5, .3, .4))
    b.ridge(.62, .045, "#4c6f5c", .95, 5)
    for i, (y, w) in enumerate(((.56, .135), (.47, .110), (.38, .085), (.30, .060))):
        b.shape(rect(.84 - w * .75, y - .055, .84 + w * .75, y), ("#e9e2d0", "#2a2624", "#b0402c", "#d8a640")[i])
        b.shape(poly((.84 - w * 1.25, y - .045), (.84 + w * 1.25, y - .045), (.84 + w * .7, y - .085), (.84 - w * .7, y - .085)), "#2f4048")
    b.shape(poly((.70, .56), (.98, .56), (1.02, .66), (.66, .66)), "#8d8676")
    for x, y, r, s in ((.10, .20, .16, 2), (.24, .34, .10, 3), (.02, .42, .12, 4)):
        for k in range(3):
            b.lay(np.hypot((b.x - x - .05 * (k - 1)) / 1.7, (b.y - y - .02 * abs(k - 1)) * 1.6) < r * .45, "#2f5038", .95)
    b.shape(poly((.0, 1.), (.05, 1.), (.14, .44), (.24, .32), (.22, .31), (.10, .42), (.0, .62)), "#4a3222")
    for x, y, w in ((.30, .10, .30), (.75, .13, .26), (.45, .74, .40), (.95, .72, .24), (.05, .78, .22)):   # Clouds of gold
        for k in range(4):
            b.lay(np.hypot((b.x - x - w * .4 * (k - 1.5) / 1.5) / (w * .5), (b.y - y - .012 * (k % 2)) / .042) < 1, "#e6bd5c", .92)
    return b


@behind("Suleiman I")
def iznik(n):
    """A wall of Iznik tiles and a window on the Golden Horn"""
    b = Backdrop(n, "#dfe3dc", "#b9c4c4", 32, ("#f4f4ea", .5, .3, .4))
    rng = np.random.default_rng(4)
    step = 1 / 6
    for i in range(7):
        for j in range(7):
            x, y = (i + .5 * (j % 2)) * step, (j + .4) * step
            r, a = np.hypot(b.x - x, b.y - y), np.arctan2(b.x - x, b.y - y)
            b.lay(r < .052 + .010 * np.cos(6 * a), "#1f5a94", .95)
            b.lay(r < .030 + .006 * np.cos(6 * a), "#efeee4", .95)
            b.lay(r < .017, "#b8382a", .95)
            for s in (-1, 1):
                b.lay(np.hypot((b.x - x - s * .078) * 2.2 + s * (b.y - y) * .8, b.y - y - .04) < .036, "#2f8f86", .9)
    b.shape(rect(.70, .10, .99, .70), "#8a5f34")
    arch(b, .845, .14, .125, "#e6b98a", .68, True)
    b.lay((np.abs(b.x - .845) < .125) * (b.y > .52) * (b.y < .68), "#4a7f94")
    b.lay((np.hypot(b.x - .86, (b.y - .52) * 1.2) < .050) * (b.y < .52), "#6d7f94")
    for x in (.79, .915):
        b.shape(rect(x - .004, .36, x + .004, .52), "#6d7f94")
        b.shape(poly((x - .005, .36), (x + .005, .36), (x, .33)), "#6d7f94")
    return b


@behind("Hiawatha")
def longhouse(n):
    """Lake and forest at first light, the white pine and a longhouse"""
    b = Backdrop(n, "#5f8a96", "#f0c48c", 33, ("#ffeec2", .30, .44, .28))
    b.ridge(.52, .025, "#6f8a86", .85, 2, "#d9cda6")
    conifers(b, .60, "#3f6656", 20, .055, 5, .9)
    water(b, .60, "#7fa0a0", "#f8dfae", 5)
    b.lay(b.y > .78, "#5c6a3a")
    conifers(b, .84, "#1f3f30", 4, .20, 8)
    b.lay((b.x > .62) * (b.y > .66 - .10 * np.sqrt(np.clip(1 - ((b.y * 0 + b.x - .86) / .26) ** 2, 0, 1))) * (b.y < .82), "#8a6a44")
    for x in np.arange(.64, 1.0, .055):
        b.shape(rect(x - .003, .58, x + .003, .82), "#54391f", .8)
    for y in (.63, .70, .76):
        b.shape(rect(.62, y - .003, 1, y + .003), "#54391f", .7)
    shine(b, .80, .50, .06, "#d8d2c4", .5)
    return b


@behind("Kamehameha I")
def hawaii(n):
    """Surf, palms and a volcano"""
    b = Backdrop(n, "#3f86a8", "#f6c890", 34, ("#ffe8b8", .22, .42, .28))
    b.lay(b.y > .36 + .9 * np.clip(np.abs(b.x - .78) - .045, 0, 1) ** 1.05, "#5f6f80", .95)
    shine(b, .78, .33, .06, "#e8783c", .75)
    shine(b, .82, .22, .09, "#a89a98", .55)
    water(b, .60, "#2a7f94", "#f2f0dc", 6)
    for k, y in enumerate((.72, .77, .83)):
        b.lay(np.abs(b.y - y - .010 * np.sin(b.x * 16 + k * 2)) < .010, "#f4f2e6", .85)
    b.lay(b.y > .86 + .01 * np.sin(b.x * 12), "#d8bd88")
    palm(b, .10, .26, .64, "#2f6a3c", 1)
    palm(b, .23, .40, .50, "#3a7a44", 2)
    palm(b, .95, .34, .56, "#2f6a3c", 3)
    return b


@behind("Ramkhamhaeng")
def sukhothai(n):
    """Lotus-bud towers of Sukhothai mirrored in a pond"""
    b = Backdrop(n, "#6a8fa0", "#f2b878", 35, ("#ffe2a4", .70, .42, .30))
    b.ridge(.62, .020, "#5f7a5a", 1., 3)

    def chedi(x, base, k, colour):
        for i in range(4):
            b.shape(rect(x - k * (.16 - .025 * i), base - k * .06 * (i + 1), x + k * (.16 - .025 * i), base - k * .06 * i), colour)
        b.shape(rect(x - k * .06, base - k * .50, x + k * .06, base - k * .22), colour)
        y = (base - k * .50 - b.y) / (k * .34)
        b.lay((y > 0) * (y < 1) * (np.abs(b.x - x) < k * .075 * np.sin(np.pi * np.clip(.35 + .65 * y, 0, 1)) ** .9), colour)
        b.shape(poly((x - k * .010, base - k * .80), (x + k * .010, base - k * .80), (x, base - k * 1.0)), "#e0b850")
    chedi(.84, .68, .62, "#b98a5c")
    chedi(.12, .68, .46, "#a87c54")
    chedi(.28, .67, .28, "#b08a64")
    water(b, .72, "#6f8f86", "#f6d49a", 6)
    for x, y in ((.10, .86), (.22, .92), (.82, .88), (.93, .94), (.72, .95)):
        b.lay(np.hypot(b.x - x, (b.y - y) * 2.4) < .055, "#3f7048")
        b.lay(np.hypot(b.x - x, (b.y - y + .02) * 1.2) < .018, "#e58aa0")
    return b


@behind("Askia")
def sahel(n):
    """Mud-brick mosque with its beams, at the edge of the desert"""
    b = Backdrop(n, "#6f96aa", "#f0b46c", 36, ("#ffe0a0", .26, .40, .30))
    b.ridge(.68, .020, "#d9a05c", 1., 3)
    b.lay(b.y > .76, "#c98c4a")
    for x, w, top in ((.86, .13, .22), (.66, .06, .42), (.98, .06, .40)):
        b.shape(poly((x - w, .80), (x + w, .80), (x + w * .45, top), (x - w * .45, top)), "#b5794a")
        b.shape(poly((x + w * .1, .80), (x + w, .80), (x + w * .45, top), (x + w * .1, top)), "#8c5a34", .8)
        for y in np.arange(top + .05, .76, .065):
            for k in (-.5, 0, .5):
                q = x + w * k * (.5 + .5 * (y - top) / (.8 - top))
                b.shape(rect(q - .020, y, q + .020, y + .008), "#54351f")
    for i in range(6):   # Camels in file
        x = .04 + .075 * i
        b.shape(poly((x - .022, .745), (x - .015, .720), (x, .708), (x + .014, .722), (x + .024, .716), (x + .032, .698), (x + .040, .700), (x + .030, .730), (x + .020, .745)), "#5f4028")
        for q in (-.018, .016):
            b.shape(rect(x + q - .003, .74, x + q + .003, .785), "#5f4028")
    return b


@behind("Genghis Khan")
def mongolia(n):
    """Green steppe, white tents and the spirit banner"""
    b = Backdrop(n, "#4f8ab0", "#cfe0d8", 37, ("#f4f4e4", .72, .34, .30))
    for x, y, r in ((.22, .20, .10), (.32, .23, .08), (.80, .14, .11), (.70, .18, .08)):
        shine(b, x, y, r, "#f4f2ea", .8)
    b.ridge(.58, .040, "#6f8fa0", .85, 6)
    b.ridge(.68, .025, "#7f9a5a", 1., 11)
    b.lay(b.y > .76, "#8aa04e")
    for x, s in ((.88, .11), (.70, .06), (.12, .07)):
        b.lay((np.hypot((b.x - x) / s, (b.y - .74) / (s * .62)) < 1) * (b.y < .74), "#efe9da")
        b.shape(rect(x - s, .74, x + s, .74 + s * .62), "#ddd3bd")
        b.shape(rect(x - s, .735, x + s, .75), "#a5402c", .9)
        b.shape(rect(x - s * .17, .74 + s * .10, x + s * .17, .74 + s * .62), "#a5502c")
    b.shape(rect(.215, .16, .225, .90), "#4a3020")
    b.shape(poly((.212, .17), (.228, .17), (.220, .08)), "#d9d6cc")
    for k in range(9):
        q = .22 + .011 * (k - 4)
        b.shape(poly((.22, .18), (q + .008, .40 - .01 * abs(k - 4)), (q - .008, .40 - .01 * abs(k - 4))), "#efeade", .9)
    return b


@behind("Pachacuti")
def machu_picchu(n):
    """Terraces and the steep green peak over the clouds"""
    b = Backdrop(n, "#7fa6b8", "#e8d8b0", 38, ("#fff2cc", .26, .30, .28))
    b.ridge(.44, .050, "#8fa2ac", .85, 5, "#eeeadc")
    rock = .030 * np.sin(b.x * 37) + .018 * np.sin(b.x * 83 + 1) + .010 * np.sin(b.x * 171)
    peak = .20 + 1.9 * np.clip(np.abs(b.x - .85) - .02, 0, 1) ** 1.25 * (1 + .35 * (b.x < .85)) + rock
    b.lay(b.y > peak, "#4f7a54")    # Huayna Picchu, a tooth of rock with forest clinging to it
    for k in (.06, .15, .25, .36):
        b.lay((b.y > peak + k + .5 * rock) * (b.y < peak + k + .035 + .02 * np.sin(b.x * 60 + k * 40)), "#8d9484", .75)
    b.lay((b.y > peak) * (b.x > .87 + .02 * np.sin(b.y * 40)), "#2f5039", .6)
    b.lay(b.y > .50 + 1.1 * np.clip(np.abs(b.x - .60) - .01, 0, 1), "#5f8a5a", .9)
    shine(b, .62, .58, .10, "#f2efe4", .8)
    for i in range(9):   # Terraces
        y = .62 + .042 * i
        x = .40 - .012 * i
        b.shape(poly((-.02, y), (x + .02, y + .006), (x, y + .042), (-.02, y + .042)), "#7f9f56")
        b.shape(poly((-.02, y + .022), (x + .01, y + .026), (x, y + .042), (-.02, y + .042)), "#a59a80")
    for x, y, s in ((.10, .60, .055), (.24, .615, .045), (.03, .56, .04)):
        b.shape(rect(x - s, y - s * .8, x + s, y + .02), "#b5aa90")
        b.shape(poly((x - s * 1.1, y - s * .7), (x + s * 1.1, y - s * .7), (x, y - s * 1.7)), "#9a7a44")
        b.shape(poly((x - s * .22, y + .02), (x + s * .22, y + .02), (x + s * .14, y - s * .4), (x - s * .14, y - s * .4)), "#4a4234")
    return b


@behind("Harald Bluetooth")
def fjord(n):
    """Longships drawn up under a cold sky, and the rune stone of Jelling"""
    b = Backdrop(n, "#4f6a80", "#d9c8b0", 39, ("#f6e4c0", .28, .46, .26))
    for x, y, r in ((.75, .14, .2), (.50, .22, .16)):
        shine(b, x, y, r, "#8a97a2", .6)
    b.ridge(.54, .035, "#5a6f7c", .9, 4)
    water(b, .60, "#567684", "#ecdcb8", 7)
    x = .86
    b.lay((np.abs(b.x - x) < .17) * (b.y > .66 - .55 * np.clip(np.abs(b.x - x) - .07, 0, 1) ** 1.35 * 2.2) * (b.y < .72 - .35 * np.abs(b.x - x)), "#4a2f1e")
    b.shape(poly((.70, .60), (.684, .47), (.70, .43), (.722, .45), (.704, .48), (.716, .60)), "#4a2f1e")
    b.shape(rect(.857, .24, .863, .66), "#3a2618")
    for k in range(6):
        b.shape(rect(.765 + .032 * k, .28, .765 + .032 * (k + 1), .54), "#b0382c" if k % 2 else "#e9dfc8")
    for k in range(6):
        b.lay(np.hypot(b.x - .775 - .034 * k, b.y - .655) < .018, ("#d8a640", "#2f4f7a")[k % 2])
    b.lay(b.y > .80, "#5f6a48")
    b.shape(poly((.03, .92), (.23, .92), (.21, .60), (.14, .50), (.05, .58)), "#8d8a80")
    for r in (.045, .075):
        b.lay(np.abs(np.hypot((b.x - .13), (b.y - .72) * .8) - r) < .006, "#8a2f22", .9)
    b.shape(rect(.122, .62, .138, .84), "#8a2f22", .9)
    b.shape(rect(.075, .69, .185, .705), "#8a2f22", .9)
    return b


@behind("Pacal")
def palenque(n):
    """The Temple of the Inscriptions in the forest"""
    b = Backdrop(n, "#6f9a94", "#d8d29a", 40, ("#f8efc0", .30, .34, .30))
    b.ridge(.46, .050, "#4f7f64", .95, 5, "#c8d6b0")
    for i in range(8):
        w = .30 - .026 * i
        y = .82 - .055 * i
        b.shape(rect(.82 - w, y - .055, .82 + w, y), "#c9bb98")
        b.shape(rect(.82 - w, y - .012, .82 + w, y), "#8a7d60", .8)
    b.shape(poly((.775, .82), (.865, .82), (.850, .38), (.790, .38)), "#ddd0ac")
    for k in range(22):
        b.shape(rect(.778, .39 + .0195 * k, .862, .394 + .0195 * k), "#8a7d60", .5)
    b.shape(rect(.72, .28, .92, .385), "#b5483a")
    for k in range(5):
        b.shape(rect(.735 + .036 * k, .31, .755 + .036 * k, .385), "#3a2620")
    b.shape(poly((.705, .285), (.935, .285), (.90, .22), (.74, .22)), "#a5402f")
    b.shape(rect(.78, .13, .86, .22), "#c9bb98")
    b.lay(b.y > .82, "#5f7f3f")
    for x, y, r, s in ((.06, .40, .17, 3), (.24, .56, .11, 5), (.97, .62, .10, 7)):
        tree(b, x, y, r, ("#2f5f38", "#3f7040")[s % 2], s)
    return b


@behind("Envoy")
def tent(n):
    """Neutral grey: the game tints it"""
    b = Backdrop(n, "#6a6a6a", "#3c3c3c", 41, ("#a8a8a8", .62, .34, .42))
    b.drape(-1, .24, "#4e4e4e", 2)
    b.lay(b.x > -1, "#5a5a5a", .25)
    return b


# ---------------------------------------------------------------- city-states: a place instead of a person

def house(b, x, y, w, h, wall, roof, seed=0, windows=True, gable=.7):
    b.shape(rect(x - w, y - h, x + w, y), wall)
    b.shape(rect(x + w * .25, y - h, x + w, y), "#4a3a2c", .28)
    b.shape(poly((x - w * 1.15, y - h), (x + w * 1.15, y - h), (x, y - h - w * gable)), roof)
    if windows:
        rng = np.random.default_rng(seed)
        for r in np.arange(y - h + .025, y - .03, .045):
            for q in (-.5, 0, .5):
                b.shape(rect(x + q * w - .007, r, x + q * w + .007, r + .020), "#f0c46c" if rng.random() < .4 else "#3a2c24")


def town(b, y, left, right, count, wall, roof, seed=0, low=.06, high=.14):
    rng = np.random.default_rng(seed)
    for i in range(count):
        x = left + (right - left) * (i + rng.uniform(.2, .8)) / count
        house(b, x, y + rng.uniform(-.01, .015), rng.uniform(.030, .045), rng.uniform(low, high), rng.choice(wall), rng.choice(roof), seed + i)


def tower(b, x, y, w, h, stone, light, teeth=4):
    b.shape(rect(x - w, y - h, x + w, y), stone)
    b.shape(rect(x - w, y - h, x - w * .35, y), light, .55)
    b.shape(rect(x + w * .45, y - h, x + w, y), "#2c2620", .35)
    b.shape(rect(x - w * 1.18, y - h, x + w * 1.18, y - h + .018), light)
    for i in range(teeth):
        q = x - w * 1.18 + (i + .15) * 2.36 * w / teeth
        b.shape(rect(q, y - h - .026, q + 1.5 * w / teeth, y - h), stone)
    b.shape(rect(x - .008, y - h * .62, x + .008, y - h * .62 + .040), "#2a221c")


def rampart(b, y, h, stone, light, left=0., right=1., step=.045):
    b.shape(rect(left, y, right, y + h), stone, 1, .15)
    b.lay((b.x > left) * (b.x < right) * (b.y > y) * (b.y < y + h) * (((b.y * 46) % 1 < .12) | (((b.x * 26 + .5 * (np.floor(b.y * 46) % 2)) % 1) < .06)), "#3a3028", .35)
    for q in np.arange(left, right, step):
        b.shape(rect(q, y - .024, q + step * .58, y + .002), stone)
    b.shape(rect(left, y + .006, right, y + .014), light, .8)


def banner(b, x, y, h, colour, side=1):
    b.shape(rect(x - .003, y, x + .003, y + h), "#3a2c20")
    b.shape(poly((x, y + .004), (x + side * .075, y + .018), (x + side * .050, y + .032), (x + side * .075, y + .052), (x, y + .050)), colour)


@behind("City-Maritime")
def harbour(n):
    b = Backdrop(n, "#4a86a8", "#f2cf98", 51, ("#fff0c8", .26, .42, .30))
    b.ridge(.52, .030, "#7a94a0", .8, 3)
    town(b, .62, .46, 1.0, 11, ("#efe4cc", "#e2cfa8", "#d8b890"), ("#b5532f", "#a5452a"), 4)
    town(b, .58, .60, .98, 7, ("#efe4cc", "#e8d8b8"), ("#b5532f", "#9c4a30"), 9, .05, .10)
    tower(b, .82, .58, .030, .26, "#cbb893", "#efe2c2")
    water(b, .62, "#2f7a92", "#f8e6b8", 11)
    b.shape(rect(.40, .605, 1, .640), "#a5906c")
    b.shape(poly((.05, .64), (.25, .64), (.21, .56), (.09, .56)), "#8d8068")   # Lighthouse on its rock
    b.shape(poly((.115, .57), (.185, .57), (.172, .26), (.128, .26)), "#efe4cc")
    for y in (.33, .43, .52):
        b.shape(rect(.115, y, .185, y + .035), "#b5432c", .85)
    b.shape(rect(.122, .20, .178, .26), "#4a3a2c")
    b.shape(poly((.112, .205), (.188, .205), (.15, .15)), "#8c3a26")
    shine(b, .15, .23, .06, "#fff0b0", .9)
    for x, y, s in ((.36, .78, .13), (.72, .73, .085), (.90, .84, .11)):
        b.shape(poly((x - s, y - s * .10), (x + s, y - s * .16), (x + s * .75, y + s * .18), (x - s * .75, y + s * .18)), "#5a3520")
        b.shape(rect(x - .004, y - s * 1.55, x + .004, y), "#3a2416")
        b.shape(poly((x - s * .55, y - s * .35), (x + s * .62, y - s * .30), (x + s * .52, y - s * 1.35), (x - s * .50, y - s * 1.40)), "#f2e8d0")
        b.shape(poly((x + s * .1, y - s * .33), (x + s * .62, y - s * .30), (x + s * .52, y - s * 1.35), (x + s * .1, y - s * 1.37)), "#bda988", .6)
    return b


@behind("City-Mercantile")
def market(n):
    b = Backdrop(n, "#5a92b0", "#f4d6a0", 52, ("#fff2cc", .60, .30, .32))
    town(b, .60, .0, .34, 6, ("#e8d4ac", "#d8b484", "#c99a6c"), ("#a5482c", "#8c3a26"), 2, .14, .26)
    town(b, .60, .68, 1.0, 6, ("#e8d4ac", "#d8b484", "#efe0c0"), ("#a5482c", "#7a4a34"), 5, .14, .26)
    b.shape(rect(.36, .34, .66, .62), "#d8bd8c")   # Exchange with an arcade and a clock tower
    for k in range(5):
        arch(b, .39 + .06 * k, .47, .022, "#5a4030", .62)
        b.shape(rect(.378 + .06 * k, .38, .402 + .06 * k, .43), "#5a4030")
    b.shape(rect(.35, .325, .67, .345), "#efe0c0")
    b.shape(rect(.475, .10, .545, .34), "#e2c898")
    b.shape(poly((.465, .105), (.555, .105), (.51, .02)), "#3f6f68")
    b.lay(np.hypot(b.x - .51, b.y - .17) < .025, "#f4ecd4")
    b.shape(rect(.508, .150, .512, .172), "#3a2c20")
    b.lay(b.y > .61, "#c9a878")
    for i, (x, y, s) in enumerate(((.12, .74, .12), (.40, .72, .10), (.66, .73, .11), (.91, .75, .12))):   # Stalls
        c = ("#b5342a", "#2f6f8a", "#d89a2c", "#3f7a4a")[i]
        b.shape(rect(x - s * .9, y, x + s * .9, y + .10), "#7a5430")
        for k in range(6):
            q = x - s + k * s / 3
            b.shape(poly((q + s * .06, y - .10), (q + s * .28, y - .10), (q + s / 3, y - .02), (q, y - .02)), c if k % 2 else "#f2e6cc")
        for k in range(7):
            b.lay(np.hypot(b.x - x + s * .75 - k * s * .25, b.y - y - .012) < .015, ("#d8782c", "#8c2a3a", "#e0b83c", "#5a7a34")[(k + i) % 4])
    for x, y in ((.25, .88), (.30, .90), (.52, .86), (.57, .88), (.80, .90), (.76, .88)):   # Buyers
        b.shape(poly((x - .018, y + .06), (x + .018, y + .06), (x + .010, y - .02), (x - .010, y - .02)), ("#7a2f3a", "#2f4f6a", "#6a5a34")[int(x * 100) % 3])
        b.lay(np.hypot(b.x - x, b.y - y + .032) < .012, "#a5744c")
    return b


@behind("City-Militaristic")
def fortress(n):
    b = Backdrop(n, "#4a5a70", "#d9a070", 53, ("#ffd89a", .74, .52, .28))
    for x, y, r in ((.2, .15, .22), (.55, .12, .2)):
        shine(b, x, y, r, "#39424f", .6)
    b.ridge(.56, .045, "#5f6474", .9, 7)
    bumpy = bump(b, .5, .50, .75, .30)
    b.lay(bumpy, "#6a6448")
    stone, light = "#8a7d6a", "#b8a88c"
    tower(b, .50, .52, .075, .36, stone, light, 5)
    tower(b, .37, .54, .045, .24, "#7d715f", light)
    tower(b, .64, .54, .045, .26, "#7d715f", light)
    rampart(b, .52, .12, "#83765f", light, .22, .80)
    for x in (.14, .86):
        tower(b, x, .80, .065, .32, stone, light, 5)
    rampart(b, .64, .22, stone, light)
    arch(b, .5, .68, .055, "#2c221a", .86)
    b.lay((np.abs(b.x - .5) < .055) * (b.y > .70) * (b.y < .84) * (((b.x * 70) % 1 < .25) | ((b.y * 50) % 1 < .2)), "#5a4a38", .9)
    for x in (.40, .60):
        tower(b, x, .87, .045, .27, "#94866f", light)
    b.lay(b.y > .86, "#6f6040")
    for x, y, s in ((.50, .05, 1), (.14, .37, -1), (.86, .37, 1), (.37, .19, -1), (.64, .17, 1)):
        banner(b, x, y, .10, "#a5262a", s)
    for i in range(11):   # The guard, drawn up
        x = .05 + .09 * i
        if abs(x - .5) > .07:
            b.shape(rect(x - .002, .80, x + .002, .97), "#3a2c20")
            b.shape(poly((x - .006, .805), (x + .006, .805), (x, .775)), "#dcdad0")
            b.lay(np.hypot(b.x - x - .016, b.y - .925) < .022, "#a5262a")
            b.lay(np.hypot(b.x - x - .016, b.y - .925) < .008, "#e0b850")
            b.lay(np.hypot(b.x - x - .012, b.y - .885) < .012, "#8d8d8a")
    return b


@behind("City-Cultured")
def theatre(n):
    b = Backdrop(n, "#5f86a8", "#f0c49a", 54, ("#ffe8c0", .34, .40, .32))
    b.ridge(.54, .035, "#8390a0", .85, 4)
    b.lay(bump(b, .72, .30, .55, .40), "#7f8a5a")
    b.shape(rect(.56, .27, .90, .31), "#d8c8a4")   # Temple on the hill
    for k in range(8):
        b.shape(rect(.575 + .042 * k, .16, .590 + .042 * k, .27), "#f0e6cc")
    b.shape(rect(.56, .135, .90, .165), "#e2d4b0")
    b.shape(poly((.56, .135), (.90, .135), (.73, .055)), "#cdbb92")
    for i in range(9):   # Theatre cut into the slope
        r = .30 - .024 * i
        e = np.hypot((b.x - .34) / 1.15, (b.y - .82) / .72)
        b.lay((e < r) * (b.y < .82), ("#d8c8a4", "#a8977a")[i % 2])
    e = np.hypot((b.x - .34) / 1.15, (b.y - .82) / .72)
    b.lay((e < .085) * (b.y < .83), "#c9a878")
    for a in (-60, -30, 0, 30, 60):
        q = np.radians(a)
        b.shape(poly((.34 + .10 * np.sin(q), .82 - .063 * np.cos(q)), (.34 + .345 * np.sin(q) - .006, .82 - .216 * np.cos(q)), (.34 + .345 * np.sin(q) + .006, .82 - .216 * np.cos(q))), "#8a7a60", .8)
    b.lay(b.y > .82, "#8f8a5a")
    for x, h in ((.80, .30), (.88, .26), (.95, .32)):
        b.shape(lambda d, s, x=x, h=h: d.ellipse([q * s for q in (x - .028, .80 - h, x + .028, .83)], fill=255), "#2f5038")
    b.shape(rect(.655, .74, .725, .90), "#d8c8a4")   # A bronze poet on a pedestal
    b.shape(rect(.645, .73, .735, .75), "#efe4c8")
    b.shape(poly((.665, .73), (.715, .73), (.708, .60), (.695, .575), (.680, .575), (.670, .60)), "#4f7a68")
    b.lay(np.hypot(b.x - .688, b.y - .555) < .018, "#4f7a68")
    b.shape(poly((.70, .61), (.745, .57), (.750, .58), (.708, .64)), "#4f7a68")
    return b


@behind("City-Religious")
def sanctuary(n):
    b = Backdrop(n, "#40608c", "#f6c88a", 55, ("#fff0c0", .5, .34, .30))
    for k in range(13):   # Light behind the dome
        a = np.pi * (k + .5) / 13
        q = np.arctan2(.46 - b.y, b.x - .5)
        b.lay(np.exp(-((q - a) / .045) ** 2) * (np.hypot(b.x - .5, b.y - .46) < .60) * (b.y < .5), "#ffe9b0", .28)
    b.ridge(.60, .030, "#7f7f8c", .85, 8)
    for x, w, y, c in ((.27, .085, .54, "#3f7f86"), (.73, .085, .54, "#3f7f86"), (.5, .16, .46, "#d8a640")):
        u = np.abs(b.x - x) / w
        b.lay((u < 1) * (b.y > y - w * 1.15 * np.sqrt(np.clip(1 - u ** 2, 0, 1))) * (b.y < y + .02), c)
        b.lay((np.abs((b.x - x) / w + .35) < .10) * (b.y > y - w * 1.0) * (b.y < y), "#fff2c4", .45)
        b.shape(rect(x - w * 1.05, y, x + w * 1.05, y + .05), "#e8d6b0")
        b.shape(rect(x - .004, y - w * 1.15 - .07, x + .004, y - w * 1.1), "#e8c060")
        b.lay(np.hypot(b.x - x, b.y - y + w * 1.15 + .07) < .012, "#f4d880")
    b.shape(rect(.16, .55, .84, .80), "#dcc79c", 1, .1)
    b.shape(rect(.15, .54, .85, .565), "#f0e2c0")
    for k in range(9):
        arch(b, .20 + .075 * k, .62, .024, "#5a4438" if k != 4 else "#f4c468", .80, True)
    for x in (.09, .91):
        b.shape(rect(x - .026, .24, x + .026, .82), "#e2cfa4")
        for y in (.32, .50, .66):
            b.shape(rect(x - .036, y, x + .036, y + .018), "#b8986a")
        b.shape(poly((x - .030, .245), (x + .030, .245), (x, .13)), "#3f7f86")
    b.lay(b.y > .80, "#c2a274")
    for k in range(5):
        b.shape(rect(.36 - .03 * k, .80 + .025 * k, .64 + .03 * k, .82 + .025 * k), ("#e8d6b0", "#c8b48c")[k % 2])
    for x, y in ((.18, .90), (.26, .93), (.74, .90), (.82, .94), (.40, .95), (.61, .96)):   # Pilgrims
        b.shape(poly((x - .020, y + .05), (x + .020, y + .05), (x + .008, y - .035), (x - .008, y - .035)), ("#efe6d4", "#a5543a", "#7a6a8a")[int(x * 100) % 3])
        b.lay(np.hypot(b.x - x, b.y - y + .046) < .011, "#8f6444")
    return b

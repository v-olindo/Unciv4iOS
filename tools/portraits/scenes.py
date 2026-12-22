"""What stands behind each sitter"""
import numpy as np

from present import Backdrop, smooth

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
    b = Backdrop(n, "#5b4f36", "#2c281d", 5, ("#8d7a50", .62, .38, .42))
    b.lay(b.x > .80, "#7f8ea0", .75)
    b.lay((b.x > .80) * np.exp(-((b.y - .55) / .16) ** 2), "#d6b98a", .7)
    b.shape(poly((.74, 0), (.83, 0), (.83, 1), (.74, 1)), "#6d6146")
    b.shape(poly((.745, 0), (.77, 0), (.77, 1), (.745, 1)), "#9a8a66", .6)
    b.drape(-1, .30, "#5d1f1c", 2)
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
    for i in range(5):
        w = .27 - .042 * i
        b.shape(poly((.14 - w, .66 - .072 * i), (.14 + w, .66 - .072 * i), (.14 + w - .025, .588 - .072 * i), (.14 - w + .025, .588 - .072 * i)), "#a5785a", 1, .1)
    b.shape(poly((.09, .66), (.19, .66), (.17, .30), (.11, .30)), "#c79a70", .9)
    for x, c in ((.09, "#a33a2c"), (.19, "#2f7f92")):
        b.shape(poly((x - .045, .30), (x + .045, .30), (x + .040, .20), (x - .040, .20)), c)
        b.shape(poly((x - .035, .20), (x + .035, .20), (x + .028, .13), (x - .028, .13)), "#d8c7a4")
    return b


@behind("Catherine")
def palace(n):
    b = Backdrop(n, "#27403d", "#1b2a28", 9, ("#5f7f74", .60, .36, .42))
    for x in (.66, .93):
        b.shape(poly((x - .045, 0), (x + .045, 0), (x + .045, 1), (x - .045, 1)), "#8f9c8c", .55)
        b.shape(poly((x - .035, 0), (x - .012, 0), (x - .012, 1), (x - .035, 1)), "#d3d4bb", .5)
    b.shape(lambda d, s: d.arc([q * s for q in (.69, .10, .90, .50)], 180, 360, fill=255, width=s // 70), "#c9a24a", .8)
    b.drape(-1, .36, "#6e1a22", 4)
    return b

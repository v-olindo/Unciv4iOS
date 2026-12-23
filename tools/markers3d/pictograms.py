"""Original pictograms of the resources, as SVG in a box of 100 x 100. Light comes from the upper left, outlines are dark brown."""
from math import cos, sin, pi, radians

INK = "#2b1b10"


class Art:
    """Collects gradients while shapes are drawn"""
    def __init__(self, prefix):
        self.prefix, self.defs = prefix, []

    def grad(self, light, dark, kind="linear"):
        name = f"{self.prefix}{len(self.defs)}"
        stops = f'<stop offset="0" stop-color="{light}"/><stop offset="1" stop-color="{dark}"/>'
        self.defs.append(f'<linearGradient id="{name}" x1="0.2" y1="0" x2="0.7" y2="1">{stops}</linearGradient>' if kind == "linear"
                         else f'<radialGradient id="{name}" cx="0.35" cy="0.3" r="0.8">{stops}</radialGradient>')
        return f"url(#{name})"

    def path(self, d, light, dark=None, width=3.4, ink=INK, extra=""):
        fill = light if dark is None else self.grad(light, dark)
        return f'<path d="{d}" fill="{fill}" stroke="{ink}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round" {extra}/>'

    def ball(self, x, y, r, light, dark, ry=None, width=3.0, extra=""):
        return f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{ry or r}" fill="{self.grad(light, dark, "radial")}" stroke="{INK}" stroke-width="{width}" {extra}/>'


def line(d, color=INK, width=3.0, opacity=1.0):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" opacity="{opacity}"/>'


def dot(x, y, r, color=INK, opacity=1.0):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" opacity="{opacity}"/>'


def mirrored(shape):
    return shape + f'<g transform="translate(100 0) scale(-1 1)">{shape}</g>'


def turned(shape, angle, x=50, y=50):
    return f'<g transform="rotate({angle} {x} {y})">{shape}</g>'


def placed(shape, x, y, scale=1.0, angle=0):
    return f'<g transform="translate({x} {y}) rotate({angle}) scale({scale}) translate(-50 -50)">{shape}</g>'


def leaf(a, x, y, angle, length=30, light="#8fc04f", dark="#3f6f26"):
    l = length
    return f'<g transform="translate({x} {y}) rotate({angle})">' + a.path(f"M0 0 C{l*.25} {-l*.35} {l*.75} {-l*.35} {l} 0 C{l*.75} {l*.30} {l*.25} {l*.30} 0 0Z", light, dark, 2.8) + line(f"M{l*.12} 0 L{l*.8} 0", "#2f5220", 1.8, 0.7) + "</g>"


# Animals

def cattle(a):
    horn = a.path("M34 33 C20 32 12 22 14 10 C20 20 30 22 40 24Z", "#fff6dc", "#c9b182")
    ear = a.path("M31 40 C18 34 9 40 8 49 C18 54 28 52 33 48Z", "#b5713c", "#7a4320")
    head = a.path("M31 34 C36 22 64 22 69 34 C73 48 66 58 64 70 C62 84 38 84 36 70 C34 58 27 48 31 34Z", "#c98249", "#7d4521")
    blaze = '<path d="M44 26 C48 24 52 24 56 26 C54 42 56 52 58 62 L42 62 C44 52 46 42 44 26Z" fill="#f6e8d0"/>'
    muzzle = a.path("M35 70 C36 59 64 59 65 70 C66 86 34 86 35 70Z", "#f3c9ae", "#c98d72")
    return mirrored(horn + ear) + head + blaze + muzzle + dot(43, 71, 3) + dot(57, 71, 3) + dot(38, 47, 3.6) + dot(62, 47, 3.6) + dot(37, 46, 1.2, "#fff") + dot(61, 46, 1.2, "#fff")


def sheep(a):
    legs = "".join(a.path(f"M{x} 66 L{x} 86 L{x+7} 86 L{x+7} 66Z", "#4a3a30", "#2e221b", 2.6) for x in (30, 41, 58, 69))
    spots = [(28, 52, 15), (38, 38, 15), (54, 34, 16), (70, 42, 15), (76, 56, 13), (64, 64, 15), (46, 66, 15), (32, 62, 13)]
    wool = "".join(f'<circle cx="{x}" cy="{y}" r="{r+3.0}" fill="{INK}"/>' for x, y, r in spots)
    white = a.grad("#fffdf4", "#d2c6ab")
    wool += "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{white}"/>' for x, y, r in spots) + f'<ellipse cx="52" cy="50" rx="22" ry="16" fill="#f7f1e2"/>'
    wool += line("M42 46 q5 -6 10 0", "#b9aa8b", 2.4) + line("M58 56 q5 -6 10 0", "#b9aa8b", 2.4) + line("M56 40 q5 -6 10 0", "#b9aa8b", 2.4)
    face = a.path("M14 48 C15 38 30 36 34 44 C36 56 30 70 22 70 C14 70 12 58 14 48Z", "#6b5546", "#3a2b22")
    ear = a.path("M32 44 C40 42 44 47 43 52 C37 53 33 51 31 48Z", "#6b5546", "#3a2b22", 2.6)
    return legs + wool + ear + face + dot(21, 52, 2.6, "#fff") + dot(21, 52.4, 1.5)


def deer(a):
    antler = line("M42 34 C34 26 26 24 22 8 M31 25 C24 26 16 24 12 16 M37 29 C38 20 36 14 38 8", INK, 8.4) + line("M42 34 C34 26 26 24 22 8 M31 25 C24 26 16 24 12 16 M37 29 C38 20 36 14 38 8", "#d9bd8a", 4.2)
    ear = a.path("M36 42 C24 36 14 40 12 48 C22 54 32 52 38 50Z", "#c08a52", "#8a5a30", 3)
    head = a.path("M35 42 C40 34 60 34 65 42 C67 56 60 66 58 78 C57 90 43 90 42 78 C40 66 33 56 35 42Z", "#cf9a5e", "#8a5629")
    return mirrored(antler + ear) + head + '<path d="M44 74 C46 68 54 68 56 74 C57 86 43 86 44 74Z" fill="#f2e2c4"/>' + a.ball(50, 82, 5, "#5a4436", "#1f1510", 3.8, 1.5) + dot(41, 54, 3.2) + dot(59, 54, 3.2) + dot(40.3, 53, 1.1, "#fff") + dot(58.3, 53, 1.1, "#fff")


def horses(a):
    mane = a.path("M46 12 C68 10 84 30 84 58 C84 74 82 84 80 90 L58 90 C66 70 60 44 44 30Z", "#5c3a22", "#2e1a0e")
    head = a.path("M46 10 L50 24 C62 32 70 48 68 90 L36 90 C38 78 44 70 42 60 C36 64 28 72 20 72 C12 71 10 62 14 56 C22 46 28 34 38 24Z", "#c17a42", "#7a4220")
    return mane + head + line("M58 34 C66 44 70 56 70 70", "#2e1a0e", 3, 0.6) + dot(36, 40, 3.4) + dot(35.2, 39, 1.2, "#fff") + dot(18, 63, 2.2) + line("M20 70 C24 69 27 67 29 64", INK, 2.4)


def ivory(a):
    tusk = a.path("M44 90 C24 80 8 54 14 14 C24 34 34 52 58 66Z", "#fffdf0", "#cdb68a")
    band = line("M37 85 C40 74 46 66 53 63", INK, 9) + line("M37 85 C40 74 46 66 53 63", "#eab94a", 5)
    grain = line("M36 74 C26 62 20 46 18 32", "#b79c6c", 2, 0.7)
    one = tusk + grain + band
    return f'<g transform="translate(100 0) scale(-1 1)">{one}</g>' + one


def furs(a):
    pelt = a.path("M50 8 C56 8 60 14 60 20 C70 20 80 16 90 20 C88 30 78 34 74 38 C78 50 76 60 72 68 C80 74 88 80 88 88 C78 90 68 84 62 78 C58 84 54 88 50 94 C46 88 42 84 38 78 C32 84 22 90 12 88 C12 80 20 74 28 68 C24 60 22 50 26 38 C22 34 12 30 10 20 C20 16 30 20 40 20 C40 14 44 8 50 8Z", "#b9824a", "#6a3d1c")
    belly = '<path d="M50 28 C60 32 64 46 62 60 C58 70 54 74 50 78 C46 74 42 70 38 60 C36 46 40 32 50 28Z" fill="#e8c795" opacity="0.85"/>'
    hairs = "".join(line(f"M{x} {y} l2 6", "#4d2a12", 2, 0.65) for x, y in ((30, 40), (33, 54), (68, 40), (66, 54), (36, 66), (62, 66), (50, 14)))
    return pelt + belly + hairs


def whales(a):
    body = a.path("M10 56 C10 36 32 28 52 34 C66 38 74 48 82 46 C84 38 80 30 74 26 C84 24 90 30 91 36 C94 30 98 28 99 28 C99 42 94 58 80 68 C64 80 34 82 20 74 C12 70 10 64 10 56Z", "#5f8fb4", "#254a68")
    belly = '<path d="M13 62 C28 70 48 68 66 72 C48 80 30 79 21 73 C16 70 14 66 13 62Z" fill="#dbe8ea"/>' + "".join(line(f"M{x} {69+i*.6} l10 1.6", "#8fa9b3", 1.8) for i, x in enumerate((24, 36, 48)))
    spout = line("M34 26 C34 14 26 10 20 14 M34 26 C34 12 44 8 49 14", INK, 7) + line("M34 26 C34 14 26 10 20 14 M34 26 C34 12 44 8 49 14", "#d8f1fb", 3.6)
    return spout + body + belly + dot(25, 53, 3.2) + dot(24.2, 52, 1.1, "#fff")


def fish(a):
    body = a.path("M8 52 C20 30 48 26 68 46 C76 40 84 32 92 30 C90 42 88 58 92 72 C84 70 76 64 68 58 C48 78 20 74 8 52Z", "#a9d3dc", "#3f7f96")
    fin = a.path("M36 34 C42 24 54 22 60 28 C58 34 56 38 52 40Z", "#6fb0c0", "#2f6b80", 2.8)
    scales = "".join(line(f"M{x} {y} q5 5 0 10", "#2f6b80", 2.2, 0.8) for x, y in ((34, 42), (44, 40), (44, 54), (54, 46), (34, 56)))
    return fin + body + line("M27 38 C32 46 32 58 27 66", INK, 2.6) + scales + dot(18, 48, 3.8, "#fff") + dot(18, 48, 2.2)


def crab(a):
    claw = line("M30 56 C18 52 14 44 18 34", INK, 9) + line("M30 56 C18 52 14 44 18 34", "#d2572f", 4.6) + a.path("M18 36 C6 32 6 16 16 10 C15 18 18 20 21 22 C22 16 26 13 30 14 C34 24 28 34 18 36Z", "#ef7d4c", "#b03a1c")
    legs = "".join(line(d, INK, 6.6) + line(d, "#d2572f", 3) for d in ("M30 64 C20 62 14 66 10 72", "M32 70 C24 70 20 76 17 82", "M36 74 C32 78 30 84 29 89"))
    shell = a.path("M22 60 C24 40 76 40 78 60 C76 80 24 80 22 60Z", "#f58a55", "#b23a1c")
    eyes = line("M42 46 L41 36", INK, 5) + line("M58 46 L59 36", INK, 5) + dot(41, 34, 4.6) + dot(59, 34, 4.6) + dot(40, 33, 1.6, "#fff") + dot(58, 33, 1.6, "#fff")
    return mirrored(claw + legs) + eyes + shell + line("M32 54 C40 47 52 46 60 48", "#ffc09a", 3, 0.8)


def pearls(a):
    lower = a.path("M10 58 C20 82 80 82 90 58 C80 66 20 66 10 58Z", "#d8c3c0", "#8d6c78")
    upper = a.path("M12 54 C8 28 34 10 50 10 C66 10 92 28 88 54 C74 62 26 62 12 54Z", "#fdeee6", "#c39aa6")
    ribs = "".join(line(f"M50 58 L{50+x} {y}", "#a87c8c", 2.4, 0.75) for x, y in ((-32, 34), (-18, 18), (0, 13), (18, 18), (32, 34)))
    return upper + ribs + lower + a.ball(50, 60, 13, "#ffffff", "#b7b4d2") + dot(45, 55, 3.6, "#fff")


# Plants

def wheat(a):
    ear = line("M50 92 L50 40", INK, 6.4) + line("M50 92 L50 40", "#c79a3a", 3)
    grain = a.grad("#ffe38a", "#c98a22")
    for i in range(5):
        y = 48 - i * 8.5
        for s in (-1, 1):
            ear += f'<ellipse cx="{50+s*6.4}" cy="{y}" rx="4.8" ry="7.6" transform="rotate({s*28} {50+s*6.4} {y})" fill="{grain}" stroke="{INK}" stroke-width="2.4"/>'
    ear += f'<ellipse cx="50" cy="6.5" rx="4.4" ry="7" fill="{grain}" stroke="{INK}" stroke-width="2.4"/>'
    tie = a.path("M37 70 C44 74 56 74 63 70 L62 78 C56 81 44 81 38 78Z", "#c4573a", "#86301f", 2.8)
    return turned(ear, -24, 50, 92) + turned(ear, 24, 50, 92) + ear + tie


def cotton(a):
    leaves = leaf(a, 48, 72, 158, 40) + leaf(a, 52, 72, 22, 40)
    stem = line("M50 94 L50 66", INK, 7) + line("M50 94 L50 66", "#8a6a3a", 3.2)
    puffs = [(34, 48, 16), (66, 48, 16), (50, 32, 18), (50, 54, 16)]
    white = a.grad("#ffffff", "#cfd2d4", "radial")
    boll = "".join(f'<circle cx="{x}" cy="{y}" r="{r+3}" fill="{INK}"/>' for x, y, r in puffs) + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{white}"/>' for x, y, r in puffs)
    cup = a.path("M28 60 C34 72 66 72 72 60 C70 78 60 82 50 82 C40 82 30 78 28 60Z", "#a57b45", "#66451f", 3)
    return stem + leaves + boll + line("M42 40 C46 46 54 46 58 40", "#b3b8bb", 2.6) + cup


def dyes(a):
    def bowl(x, y, light, dark):
        heap = a.path(f"M{x-17} {y} C{x-10} {y-22} {x+10} {y-22} {x+17} {y}Z", light, dark, 3)
        pot = a.path(f"M{x-21} {y} L{x+21} {y} C{x+20} {y+16} {x+10} {y+21} {x} {y+21} C{x-10} {y+21} {x-20} {y+16} {x-21} {y}Z", "#d9a674", "#8a5530", 3)
        return heap + pot + line(f"M{x-14} {y+7} C{x-6} {y+10} {x+6} {y+10} {x+14} {y+7}", "#6d3f20", 2, 0.7)
    return bowl(50, 34, "#6d7bff", "#2c2f9c") + bowl(28, 66, "#e45aa6", "#8d1e60") + bowl(72, 66, "#ffc53d", "#c4720f")


def silk(a):
    cloth = a.path("M22 40 C34 46 60 46 76 36 L82 78 C74 90 62 80 54 88 C44 94 36 84 26 90Z", "#e783b4", "#8e2f68")
    folds = line("M38 46 C40 60 38 74 40 84", "#7a2457", 2.6, 0.7) + line("M56 45 C58 58 58 72 58 82", "#7a2457", 2.6, 0.7) + line("M30 50 C31 62 30 74 31 84", "#ffc3dd", 2.6, 0.8) + line("M48 48 C50 60 49 72 50 82", "#ffc3dd", 2.6, 0.8)
    roll = a.path("M18 24 L78 16 C86 18 86 38 78 40 L22 46 C14 44 12 28 18 24Z", "#f7a9cc", "#b04a83")
    return cloth + folds + roll + a.ball(20, 35, 7, "#f3dcae", "#a57735", 10.5) + dot(20, 35, 2.6) + line("M32 27 L70 22", "#ffd9ea", 3, 0.9)


def spices(a):
    heap = a.path("M22 56 C30 28 44 20 52 20 C62 22 72 34 78 56Z", "#f59b3b", "#b8461a")
    grains = "".join(dot(x, y, 2.1, c) for x, y, c in ((44, 36, "#ffd37a"), (54, 32, "#8d2c10"), (60, 44, "#ffd37a"), (38, 47, "#8d2c10"), (50, 47, "#ffd37a"), (66, 51, "#8d2c10")))
    bowl = a.path("M12 54 L88 54 C86 76 70 88 50 88 C30 88 14 76 12 54Z", "#5f9aa0", "#234f58")
    chili = a.path("M60 30 C70 14 84 12 94 16 C88 22 80 34 66 38Z", "#ee4a32", "#93160f", 2.8) + line("M94 16 C96 12 96 9 94 6", INK, 5) + line("M94 16 C96 12 96 9 94 6", "#6fa03c", 2.4)
    return heap + grains + chili + bowl + line("M20 64 C36 72 64 72 80 64", "#e6c473", 3)


def sugar(a):
    def cane(x):
        s = a.path(f"M{x-6} 90 L{x-6} 18 L{x+6} 18 L{x+6} 90Z", "#cfd97a", "#7f9a35", 3)
        return s + "".join(line(f"M{x-6} {y} C{x-2} {y+2.5} {x+2} {y+2.5} {x+6} {y}", "#4f6420", 2.6) for y in (34, 52, 70))
    leaves = leaf(a, 38, 22, -140, 30) + leaf(a, 52, 18, -60, 28) + leaf(a, 40, 24, -20, 40)
    cube = a.path("M62 66 L78 60 L92 67 L76 75Z", "#ffffff", "#f3f0ea", 2.8) + a.path("M62 66 L76 75 L76 92 L62 82Z", "#e6e2da", "#cfc9bd", 2.8) + a.path("M76 75 L92 67 L92 83 L76 92Z", "#cbc4b6", "#aaa292", 2.8)
    return leaves + turned(cane(34), -8, 34, 90) + turned(cane(48), 6, 48, 90) + cube


def wine(a):
    spots = [(34, 38), (50, 36), (66, 38), (28, 52), (42, 51), (58, 51), (72, 52), (36, 65), (50, 65), (64, 65), (43, 78), (57, 78), (50, 90)]
    grapes = "".join(a.ball(x, y, 9, "#b06ad0", "#451458", width=2.6) + dot(x - 3, y - 3, 2, "#ecd0ff", 0.9) for x, y in spots)
    return line("M50 30 C50 20 54 12 62 8", INK, 7) + line("M50 30 C50 20 54 12 62 8", "#8a6135", 3.2) + leaf(a, 50, 24, 196, 38) + leaf(a, 52, 22, 8, 34) + grapes


def incense(a):
    smoke = "".join(line(d, "#7d6d63", 8, 0.55) + line(d, "#f2ece2", 5) for d in ("M44 46 C34 36 52 28 42 10", "M58 46 C68 36 52 26 62 14"))
    bowl = a.path("M20 56 L80 56 C78 74 66 80 50 80 C34 80 22 74 20 56Z", "#e2ab45", "#86521a")
    lid = a.path("M24 54 C28 42 72 42 76 54Z", "#f2c767", "#a86f22")
    foot = a.path("M38 80 L62 80 L70 92 L30 92Z", "#d29a3a", "#7a4a16")
    return smoke + foot + bowl + lid + "".join(dot(x, 50, 2) for x in (38, 50, 62)) + line("M28 64 C40 70 60 70 72 64", "#ffe3a0", 3, 0.9)


def citrus(a):
    whole = a.ball(38, 46, 26, "#ffc04a", "#dd6d0d") + dot(30, 38, 5, "#ffe6a8", 0.8)
    half = a.ball(64, 64, 25, "#ff9f2e", "#e0760f") + f'<circle cx="64" cy="64" r="20" fill="#fff0c4"/>'
    for i in range(8):
        t = i * pi / 4
        p = [(64 + r * cos(t + d), 64 + r * sin(t + d)) for r, d in ((4, 0), (17.5, -0.33), (17.5, 0.33))]
        half += f'<path d="M{p[0][0]:.1f} {p[0][1]:.1f} L{p[1][0]:.1f} {p[1][1]:.1f} A17.5 17.5 0 0 1 {p[2][0]:.1f} {p[2][1]:.1f}Z" fill="#ff9d1f"/>'
    return leaf(a, 38, 22, -28, 34) + whole + half


def bananas(a):
    def one(angle):
        return turned(a.path("M44 12 C36 40 44 66 74 80 C80 82 84 76 80 72 C64 62 58 40 56 12Z", "#ffe36a", "#d79a1c", 3.2) + line("M50 16 C46 40 54 60 74 74", "#a9720f", 2.4, 0.6) + dot(79, 77, 3.4, "#4b3112"), angle, 50, 12)
    return one(34) + one(12) + one(-10) + a.path("M40 6 L60 6 L59 20 L41 20Z", "#8f8a35", "#5a5520", 3)


def truffles(a):
    def lump(x, y, r, light, dark):
        bumps = "".join(dot(x + r * .55 * cos(t), y + r * .5 * sin(t), r * .13, "#1b110b", 0.7) for t in (0.4, 1.5, 2.6, 3.7, 4.9, 5.7))
        return a.path(f"M{x-r} {y} C{x-r} {y-r*.8} {x-r*.4} {y-r*1.05} {x} {y-r*.9} C{x+r*.6} {y-r*1.05} {x+r*1.05} {y-r*.4} {x+r} {y+r*.1} C{x+r} {y+r*.8} {x+r*.3} {y+r} {x-r*.1} {y+r*.9} C{x-r*.7} {y+r} {x-r} {y+r*.5} {x-r} {y}Z", light, dark) + bumps
    cut = a.ball(66, 66, 21, "#c9a47c", "#94683f") + "".join(line(d, "#f4e3c8", 2.8) for d in ("M52 60 C58 66 62 56 68 62 C74 68 78 60 82 64", "M54 72 C60 78 66 70 72 78", "M60 50 C64 56 72 50 76 54"))
    return lump(34, 40, 25, "#75563f", "#2c1a10") + cut


# Minerals

def rock(a, points, light, dark, facets=()):
    return a.path("M" + " L".join(f"{x} {y}" for x, y in points) + "Z", light, dark) + "".join(f'<path d="{d}" fill="{c}" opacity="{o}"/>' for d, c, o in facets)


def stone(a):
    def block(x, y, w, h, d=9):
        return (a.path(f"M{x} {y} L{x+d} {y-d} L{x+w+d} {y-d} L{x+w} {y}Z", "#e2ddd0", "#c9c2b3", 3) + a.path(f"M{x} {y} L{x+w} {y} L{x+w} {y+h} L{x} {y+h}Z", "#bdb6a6", "#8b8475", 3)
                + a.path(f"M{x+w} {y} L{x+w+d} {y-d} L{x+w+d} {y+h-d} L{x+w} {y+h}Z", "#8f8879", "#645e52", 3) + line(f"M{x+w*.3} {y+h*.3} l{w*.2} {h*.25}", "#6b6558", 2.2, 0.8))
    return block(8, 62, 36, 26) + block(48, 62, 36, 26) + block(27, 34, 38, 26)


def marble(a):
    column = a.path("M30 26 L70 26 L68 78 L32 78Z", "#ffffff", "#cfcbd0")
    flutes = "".join(line(f"M{x} 30 L{x + (50-x)*.04} 76", "#a9a4ae", 2.8) for x in (39, 50, 61))
    cap = a.path("M20 14 L80 14 L74 26 L26 26Z", "#fffdf8", "#c6c1c8")
    base = a.path("M24 78 L76 78 L84 90 L16 90Z", "#f7f4f2", "#b9b3bd")
    return column + flutes + cap + base + line("M30 20 C40 17 50 22 62 18", "#8f8a98", 2, 0.8) + line("M28 85 C40 82 52 87 70 83", "#8f8a98", 2, 0.8)


def ingots(a, light, dark, top, side):
    def bar(x, y):
        return (a.path(f"M{x} {y} L{x+9} {y-13} L{x+39} {y-13} L{x+30} {y}Z", top, light, 3) + a.path(f"M{x} {y} L{x+30} {y} L{x+34} {y+15} L{x-4} {y+15}Z", light, dark, 3)
                + a.path(f"M{x+30} {y} L{x+39} {y-13} L{x+44} {y+1} L{x+34} {y+15}Z", side, dark, 3) + line(f"M{x+4} {y+4} L{x+24} {y+4}", "#ffffff", 2.4, 0.55))
    return bar(8, 72) + bar(52, 72) + bar(29, 45)


def iron(a):
    ore = rock(a, [(12, 60), (22, 34), (44, 24), (62, 36), (66, 62), (50, 80), (24, 80)], "#a4654a", "#5a2c1e", (("M22 34 L44 24 L42 46 L26 52Z", "#d99a78", 0.7), ("M42 46 L62 36 L66 62 L48 62Z", "#7b4330", 0.7), ("M30 60 L44 56 L42 70 L30 72Z", "#cfd3d8", 0.75)))
    return ore + placed(a.path("M20 62 L32 44 L76 44 L70 62Z", "#eef2f5", "#b6bec7") + a.path("M20 62 L70 62 L76 80 L14 80Z", "#aab4be", "#626d79") + a.path("M70 62 L76 44 L86 60 L76 80Z", "#8d98a4", "#4f5963"), 66, 74, 0.72)


def coal(a):
    one = rock(a, [(26, 40), (40, 18), (66, 16), (80, 36), (70, 56), (40, 58)], "#5d6066", "#15161a", (("M40 18 L66 16 L58 34 L42 36Z", "#a9afb8", 0.6), ("M58 34 L80 36 L70 56 L54 50Z", "#2b2d33", 0.8)))
    two = rock(a, [(8, 70), (18, 50), (38, 48), (52, 64), (44, 86), (18, 88)], "#54575d", "#101115", (("M18 50 L38 48 L36 62 L20 66Z", "#9aa0a9", 0.55),))
    three = rock(a, [(50, 72), (62, 54), (82, 54), (94, 72), (84, 90), (58, 90)], "#4e5157", "#0e0f12", (("M62 54 L82 54 L76 68 L62 70Z", "#9aa0a9", 0.55),))
    return one + two + three


def oil(a):
    barrel = a.path("M24 22 C24 14 76 14 76 22 L76 80 C76 90 24 90 24 80Z", "#4c7f86", "#17363d") + a.ball(50, 22, 26, "#7fb0b4", "#33636b", 8)
    hoops = "".join(line(f"M24 {y} C30 {y+7} 70 {y+7} 76 {y}", "#d9ab4d", 4.4) for y in (40, 66))
    drop = a.path("M50 36 C60 50 64 57 64 64 C64 73 58 78 50 78 C42 78 36 73 36 64 C36 57 40 50 50 36Z", "#4a4650", "#08070b") + line("M43 62 C43 67 46 70 49 71", "#ffffff", 3, 0.8)
    return barrel + hoops + drop


def aluminum(a):
    return ingots(a, "#dbe6ee", "#7f93a3", "#ffffff", "#a9bac7")


def silver(a):
    coin = a.ball(50, 50, 38, "#ffffff", "#8a93a0") + f'<circle cx="50" cy="50" r="29" fill="none" stroke="#6f7884" stroke-width="2.6"/>'
    crescent = '<path d="M58 28 C40 28 30 40 30 52 C30 64 42 74 58 72 C48 66 44 60 44 50 C44 40 48 34 58 28Z" fill="#f7fafc" stroke="#5d6672" stroke-width="2.4"/>'
    return placed(coin, 62, 60, 0.82) + placed(coin + crescent, 40, 44, 0.9)


def gold(a):
    def nugget(x, y, s):
        return placed(rock(a, [(14, 56), (24, 28), (48, 18), (74, 26), (88, 52), (74, 78), (40, 84)], "#ffe27a", "#b96c0c", (("M24 28 L48 18 L50 40 L30 48Z", "#fff6c9", 0.85), ("M50 40 L74 26 L88 52 L62 58Z", "#e9a01f", 0.75), ("M30 48 L50 40 L62 58 L42 70Z", "#ffcf45", 0.8))), x, y, s)
    return nugget(66, 34, 0.56) + nugget(32, 58, 0.66) + nugget(68, 70, 0.52)


def copper(a):
    return ingots(a, "#e58a50", "#8a3b18", "#ffc79c", "#b9582a")


def gems(a):
    return (a.path("M22 34 L36 16 L64 16 L78 34 L50 88Z", "#ff6a7c", "#8e0f2c") + '<path d="M36 16 L64 16 L60 34 L40 34Z" fill="#ffd0d6" opacity="0.9"/><path d="M22 34 L40 34 L50 88Z" fill="#ff8f9c" opacity="0.7"/><path d="M60 34 L78 34 L50 88Z" fill="#6d0a22" opacity="0.6"/>'
            + line("M22 34 L78 34 M40 34 L50 88 L60 34 M36 16 L40 34 L50 16 L60 34 L64 16", "#4d0718", 2.2) + '<path d="M82 8 L85 17 L94 20 L85 23 L82 32 L79 23 L70 20 L79 17Z" fill="#fff" stroke="#2b1b10" stroke-width="1.8"/>')


def salt(a):
    heap = a.path("M10 84 C20 58 34 34 48 26 C62 32 80 58 90 84 C70 92 30 92 10 84Z", "#ffffff", "#c2c9d4")
    def crystal(x, y, s):
        return a.path(f"M{x-s} {y} L{x} {y-s*.6} L{x+s} {y} L{x} {y+s*.6}Z", "#ffffff", "#e8eef5", 2.6) + a.path(f"M{x-s} {y} L{x} {y+s*.6} L{x} {y+s*1.7} L{x-s} {y+s*1.1}Z", "#dbe4ee", "#b4c1d0", 2.6) + a.path(f"M{x} {y+s*.6} L{x+s} {y} L{x+s} {y+s*1.1} L{x} {y+s*1.7}Z", "#b9c6d6", "#8d9db1", 2.6)
    return heap + "".join(dot(x, y, 1.8, "#8d9db1") for x, y in ((40, 52), (56, 48), (50, 64), (30, 72))) + crystal(34, 68, 12) + crystal(66, 62, 15)


def uranium(a):
    glow = f'<circle cx="50" cy="52" r="44" fill="#9dff4e" opacity="0.22"/>'
    def rod(x, top, w=9):
        return a.path(f"M{x-w} {top+10} L{x} {top} L{x+w} {top+10} L{x+w} 78 L{x-w} 78Z", "#e4ff9a", "#4d9c1c") + f'<path d="M{x-w+2} {top+11} L{x} {top+3} L{x} 76 L{x-w+2} 76Z" fill="#fbffdf" opacity="0.55"/>'
    base = rock(a, [(12, 84), (24, 68), (50, 74), (78, 68), (90, 84), (74, 93), (28, 93)], "#777d70", "#3a3f36")
    return glow + turned(rod(30, 34), -12, 30, 78) + turned(rod(70, 30), 12, 70, 78) + rod(50, 12, 11) + base


def jewelry(a):
    chain = line("M20 14 C16 56 36 66 50 68 C64 66 84 56 80 14", INK, 9) + line("M20 14 C16 56 36 66 50 68 C64 66 84 56 80 14", "#f3c44d", 4.4) + "".join(a.ball(x, y, 5.4, "#fff2b8", "#c9871c", width=2.4) for x, y in ((19, 30), (26, 48), (74, 48), (81, 30)))
    return chain + a.ball(50, 74, 17, "#ffe28a", "#b8720f") + a.path("M50 62 L60 72 L50 88 L40 72Z", "#7fe3ff", "#12669c", 2.6) + line("M40 72 L60 72", "#0b4a73", 2)


def porcelain(a):
    vase = a.path("M40 10 L60 10 C60 20 57 24 60 30 C80 40 82 64 64 88 L36 88 C18 64 20 40 40 30 C43 24 40 20 40 10Z", "#ffffff", "#c3cfe0")
    blue = "#2b57ad"
    art = line("M38 28 C46 31 54 31 62 28", blue, 3.4) + line("M34 80 C44 84 56 84 66 80", blue, 3.4) + "".join(f'<ellipse cx="{50 + 11 * cos(t):.1f}" cy="{54 + 11 * sin(t):.1f}" rx="7" ry="4.2" transform="rotate({t*180/pi:.0f} {50 + 11 * cos(t):.1f} {54 + 11 * sin(t):.1f})" fill="{blue}"/>' for t in [i * pi / 3 for i in range(6)]) + dot(50, 54, 4.4, "#f0c04a")
    return vase + art + line("M30 46 C28 54 29 62 32 68", "#ffffff", 3, 0.9)


def fallback(a):
    """For what a mod adds without a picture of its own: a sack"""
    sack = a.path("M34 30 C10 56 12 90 34 90 L66 90 C88 90 90 56 66 30Z", "#d9b57c", "#8f6534") + a.path("M32 14 C40 20 60 20 68 14 C66 24 64 28 66 32 C56 36 44 36 34 32 C36 28 34 24 32 14Z", "#e8c993", "#a87b46")
    return sack + line("M33 31 C44 36 56 36 67 31", INK, 7) + line("M33 31 C44 36 56 36 67 31", "#c4573a", 3.6) + line("M28 60 C28 72 32 80 38 84", "#fff0d0", 3, 0.7)


def pillaged(a):
    """A broken pickaxe in flames"""
    flame = a.path("M50 96 C20 96 14 70 28 52 C30 60 34 62 38 62 C34 44 44 24 60 12 C58 28 68 34 76 46 C80 42 80 38 80 34 C94 58 86 96 50 96Z", "#ffb43a", "#c8321a")
    inner = '<path d="M50 94 C36 94 30 80 40 68 C44 74 48 72 48 66 C48 58 54 52 58 48 C58 58 70 66 68 80 C66 90 58 94 50 94Z" fill="#ffe58a"/>'
    pick = line("M30 86 L48 66", INK, 10) + line("M30 86 L48 66", "#9b6a38", 5.6) + line("M56 60 L74 40", INK, 10) + line("M56 60 L74 40", "#9b6a38", 5.6) + a.path("M50 22 C66 22 84 36 90 58 C80 46 70 38 60 36Z", "#e3e8ec", "#77828d", 3)
    return flame + inner + pick


# What a tile yields. Larger shapes than the resources, as they are shown at a third of the size. Each keeps the colour that the rest of the game gives it.

def food(a):
    apple = a.path("M50 32 C36 18 8 26 10 54 C12 80 32 96 50 88 C68 96 88 80 90 54 C92 26 64 18 50 32Z", "#e4ff7a", "#5fbe2c", 6)
    return apple + line("M50 34 C50 22 54 12 62 6", INK, 9) + line("M50 34 C50 22 54 12 62 6", "#8b5a2b", 4) + leaf(a, 54, 22, -20, 36) + line("M22 54 C22 44 28 38 34 36", "#f6ffd6", 6, 0.85)


def production(a):
    handle = line("M24 90 L60 40", INK, 21) + line("M24 90 L60 40", "#b87a3e", 12) + line("M22 88 L56 40", "#e0ac6a", 4)
    return handle + a.path("M30 26 L48 8 C64 6 78 14 90 32 L96 42 L80 58 L70 48 L62 56 L36 36Z", "#eef3f6", "#6d7a87", 6) + line("M50 15 C62 14 72 20 80 30", "#fff", 5, 0.8)


def coins(a):
    def coin(x, y):
        return a.ball(x, y + 6, 33, "#c98a1c", "#8a560e", 19, 5.5) + a.ball(x, y - 3, 33, "#fff6b4", "#ffc62e", 19, 5.5) + f'<ellipse cx="{x}" cy="{y-3}" rx="21" ry="11" fill="none" stroke="#b97a14" stroke-width="4.5"/>'
    return coin(38, 74) + coin(62, 54) + coin(42, 32)


def science(a):
    glass = a.path("M38 10 L62 10 L62 38 L86 78 C90 88 84 94 76 94 L24 94 C16 94 10 88 14 78 L38 38Z", "#f2fbff", "#a9cfe6", 6)
    fluid = '<path d="M31 58 C42 52 56 66 70 58 L80 78 C82 84 80 88 74 88 L26 88 C20 88 18 84 20 78Z" fill="#2f86e0"/>'
    return glass + fluid + line("M33 9 L67 9", INK, 12) + line("M34 9 L66 9", "#d9ecf6", 5) + dot(42, 74, 5.5, "#bfe4ff") + dot(58, 80, 4, "#bfe4ff") + dot(57, 68, 3, "#e6f6ff") + line("M44 20 L44 40 L34 57", "#fff", 4.5, 0.9)


def culture(a):
    """A lyre"""
    body = a.path("M22 12 C10 36 14 66 34 78 L34 92 L66 92 L66 78 C86 66 90 36 78 12 C74 6 64 10 68 18 C76 38 72 56 58 64 L42 64 C28 56 24 38 32 18 C36 10 26 6 22 12Z", "#e2a4ff", "#8a2fc4", 6)
    return "".join(line(f"M{x} 28 L{x} 66", INK, 5.5) + line(f"M{x} 28 L{x} 66", "#ffe9a8", 2.6) for x in (42, 50, 58)) + body + line("M26 28 L74 28", INK, 12) + line("M27 28 L73 28", "#ffd873", 6) + line("M22 26 C18 44 22 58 32 66", "#f7e0ff", 4, 0.8)


def happiness(a):
    face = a.ball(50, 50, 42, "#fff3a0", "#f0a81c", width=6)
    return face + '<ellipse cx="35" cy="42" rx="5.5" ry="8.5" fill="#4a2a0c"/><ellipse cx="65" cy="42" rx="5.5" ry="8.5" fill="#4a2a0c"/><path d="M25 58 C36 66 64 66 75 58 C72 82 28 82 25 58Z" fill="#6b2510" stroke="#4a2a0c" stroke-width="4" stroke-linejoin="round"/><path d="M31 63 C42 68 58 68 69 63 L67 68 C56 72 44 72 33 68Z" fill="#fff"/>'


def faith(a):
    """A dove rising"""
    wing = a.path("M46 58 C30 48 26 24 36 6 C44 20 62 24 70 44Z", "#ffffff", "#b9cbe0", 6)
    bird = a.path("M6 78 C18 80 26 74 32 66 C36 50 52 40 66 40 C70 30 82 28 88 36 L97 42 L88 46 C88 70 70 86 46 82 C34 90 18 90 6 78Z", "#ffffff", "#c3d2e4", 6)
    return bird + wing + dot(79, 39, 3.4) + line("M38 74 C50 78 64 74 72 64", "#8ea6c2", 3.5, 0.8)


YIELDS = {"Food": food, "Production": production, "Gold": coins, "Science": science, "Culture": culture, "Happiness": happiness, "Faith": faith}

RESOURCES = {
    "Bonus": {"Cattle": cattle, "Sheep": sheep, "Deer": deer, "Bananas": bananas, "Wheat": wheat, "Stone": stone, "Fish": fish},
    "Strategic": {"Horses": horses, "Iron": iron, "Coal": coal, "Oil": oil, "Aluminum": aluminum, "Uranium": uranium},
    "Luxury": {"Furs": furs, "Cotton": cotton, "Dyes": dyes, "Gems": gems, "Gold Ore": gold, "Silver": silver, "Incense": incense, "Ivory": ivory, "Silk": silk, "Spices": spices, "Wine": wine,
               "Sugar": sugar, "Marble": marble, "Whales": whales, "Pearls": pearls, "Jewelry": jewelry, "Porcelain": porcelain, "Citrus": citrus, "Copper": copper, "Crab": crab, "Salt": salt, "Truffles": truffles},
}

"""Patterns drawn as pictures and laid on cloth as attributes. Everything is computed here."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import studio as st


def sample(image, u, v):
    a = np.asarray(image, float) / 255
    h, w = a.shape
    x, y = np.clip(np.asarray(u) * (w - 1), 0, w - 1), np.clip((1 - np.asarray(v)) * (h - 1), 0, h - 1)
    return a[y.round().astype(int), x.round().astype(int)]


def dragon_roundel(size=700, seed=4):
    """A coiled dragon among clouds in a ring, embroidered in gold"""
    rng = np.random.default_rng(seed)
    im = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(im)
    c = size / 2

    def at(r, a):
        return c + r * c * np.cos(a), c - r * c * np.sin(a)

    def disc(p, r, fill=255):
        d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=fill)
    for r, w in ((.97, .022), (.915, .012)):
        d.ellipse((c - r * c, c - r * c, c + r * c, c + r * c), outline=255, width=int(w * size))
    # Clouds
    for _ in range(46):
        a, r = rng.uniform(0, 6.28), rng.uniform(.25, .84)
        p = at(r, a)
        for k in range(3):
            disc((p[0] + (k - 1) * size * .022, p[1] + abs(k - 1) * size * .010), size * .020)
        d.arc((p[0] - size * .02, p[1] - size * .012, p[0] + size * .02, p[1] + size * .022), 0, 300, fill=0, width=max(1, size // 230))
    # Body: a spiral from the tail outside to the head in the middle
    t = np.linspace(0, 1, 260)
    ang = 1.2 + t * 2 * np.pi * 1.55
    rad = .76 - .50 * t + .045 * np.sin(t * 34)
    thick = size * (.018 + .045 * np.sin(np.pi * np.clip(t * .9 + .08, 0, 1)) ** .8)
    points = np.array([at(r, a) for r, a in zip(rad, ang)])
    for p, w in zip(points, thick):
        disc(p, w + size * .014, 0)
    for i, (p, w) in enumerate(zip(points, thick)):
        disc(p, w)
    for i in range(6, 250, 5):  # scales
        p, w = points[i], thick[i]
        f = np.degrees(np.arctan2(*(points[i + 1] - points[i - 1])[::-1]))
        d.arc((p[0] - w * .8, p[1] - w * .8, p[0] + w * .8, p[1] + w * .8), f - 65, f + 65, fill=30, width=max(1, size // 200))
    for i in range(8, 250, 7):  # mane along the back
        g = points[i + 1] - points[i - 1]
        g = np.array([g[1], -g[0]]) / (np.linalg.norm(g) + 1e-6)
        q = points[i] + g * thick[i]
        d.polygon([tuple(q + (points[i + 3] - points[i]) * .5), tuple(q - (points[i + 3] - points[i]) * .5), tuple(q + g * size * .024)], fill=255)
    for i in (60, 105, 160, 205):  # legs with claws
        g = points[i + 1] - points[i - 1]
        g = np.array([-g[1], g[0]]) / (np.linalg.norm(g) + 1e-6) * (1 if i % 2 else -1)
        foot = points[i] + g * size * .10
        d.line([tuple(points[i]), tuple(foot)], fill=255, width=size // 36)
        for k in (-.7, -.25, .25, .7):
            r = np.array([g[0] * np.cos(k) - g[1] * np.sin(k), g[0] * np.sin(k) + g[1] * np.cos(k)])
            d.line([tuple(foot), tuple(foot + r * size * .045)], fill=255, width=size // 110)
    # Head: face on, in the centre
    disc((c, c), size * .115, 0)
    disc((c, c - size * .01), size * .080)
    d.ellipse((c - size * .055, c + size * .01, c + size * .055, c + size * .085), fill=255)
    for s in (-1, 1):
        d.line([(c + s * size * .04, c - size * .06), (c + s * size * .075, c - size * .12), (c + s * size * .12, c - size * .13)], fill=255, width=size // 60)
        disc((c + s * size * .034, c - size * .018), size * .019, 0)
        disc((c + s * size * .034, c - size * .018), size * .009)
        disc((c + s * size * .018, c + size * .040), size * .007, 0)
        d.line([(c + s * size * .05, c + size * .05), (c + s * size * .12, c + size * .03), (c + s * size * .15, c + size * .07)], fill=255, width=size // 120)
    d.arc((c - size * .04, c + size * .02, c + size * .04, c + size * .075), 20, 160, fill=0, width=size // 120)
    return im.filter(ImageFilter.GaussianBlur(size / 700))


def blob(size, draw, blur=1.):
    im = Image.new("L", (size, size), 0)
    draw(ImageDraw.Draw(im), size)
    return im.filter(ImageFilter.GaussianBlur(blur))


def mosaic(name, colour, second, scale=26., gap="#2a2018"):
    """Cut stone tesserae, as in turquoise mosaic"""
    n = st.Nodes(name)
    cell = n.tree.nodes.new("ShaderNodeTexVoronoi")
    edge = n.tree.nodes.new("ShaderNodeTexVoronoi")
    edge.feature = "DISTANCE_TO_EDGE"
    for q in (cell, edge):
        q.inputs["Scale"].default_value = scale
        n.tree.links.new(n.position(), q.inputs["Vector"])
    f = n.add("SeparateColor", Color=cell.outputs["Color"])
    stone = n.mix(f, st.srgb(colour), st.srgb(second))
    line = n.ramp(edge.outputs[0], (.02, (0, 0, 0)), (.07, (1, 1, 1)))
    b = n.bump(line, .6, .015)
    return n.done(n.add("BsdfPrincipled", Base_Color=n.mix(line, st.srgb(gap), stone), Roughness=.32, Normal=b, Coat_Weight=.3))

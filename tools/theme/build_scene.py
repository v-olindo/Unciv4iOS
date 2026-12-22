#!/usr/bin/env python3
"""Draws the placeholder figures of the diplomacy scene: a leader in profile, as on a coin, and a walled city.

    pip install pillow numpy
    python3 tools/theme/build_scene.py

Outputs android/assets/Theme/{Leader,City}{Fill,Ink}.png and CoinRim.png,
and the crossed swords android/Images.Icons/OtherIcons/War.png. Fill is the silhouette, Ink the engraved lines on it.
Both are white with alpha, so the game can strike them in the colours of a nation. Everything is computed here.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from build_textures import OUT, save_ink, smooth

SIZE, OVER = 512, 2
N = SIZE * OVER


def curve(points, closed=True, steps=14):
    """Catmull-Rom through the points, which are in hundredths of the picture"""
    p = np.array(points, float) * N / 100
    n = len(p)
    out = []
    for i in range(n if closed else n - 1):
        a, b, c, d = (p[(i + k) % n] if closed else p[min(max(i + k, 0), n - 1)] for k in (-1, 0, 1, 2))
        for t in np.linspace(0, 1, steps, endpoint=False):
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return [tuple(q) for q in out]


def mask(draw):
    image = Image.new("L", (N, N), 0)
    draw(ImageDraw.Draw(image))
    return image


def blur(image, radius):
    return np.asarray(image.filter(ImageFilter.GaussianBlur(radius * OVER))).astype(float) / 255


def relief(image, radii=((3, .5), (9, 1.0), (24, 1.7), (52, 2.4))):
    """Height of a shape that bulges like a struck coin"""
    flat = np.asarray(image) / 255.
    return sum(weight * r * blur(image, r) for r, weight in radii) * flat


def light(height):
    dy, dx = np.gradient(height / OVER * 2.2)
    normal = np.dstack([-dx, -dy, np.ones_like(dx)])
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    sun = np.array([-.55, -.62, .56])
    return np.clip(normal @ (sun / np.linalg.norm(sun)), 0, 1)


def engrave(shade, height, inside, pitch=5.4, bend=.55):
    """Parallel lines that bend over the form and swell in the shadow"""
    y, x = np.mgrid[0:N, 0:N].astype(float) / OVER
    phase = (y + .32 * x - bend * height) / pitch
    distance = np.abs(phase - np.round(phase)) * 2
    dark = np.clip(1.02 - shade * 1.22, 0, .92)
    return smooth(-.12, .12, dark - distance) * inside


def finish(name, fill, ink):
    def small(a):
        return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.LANCZOS)).astype(float)
    save_ink(name + "Fill.png", small(fill))
    save_ink(name + "Ink.png", small(ink))


def leader():
    face = [(38, 20), (33.5, 26), (31.5, 32), (31.8, 36), (30.2, 40), (27.6, 45), (26.6, 47.4), (28.4, 49.2), (31, 49.8), (30.6, 52),
            (29.4, 54), (30.6, 55.8), (30, 57.6), (31.2, 59.8), (31.4, 63), (34, 66.4), (39, 67.4), (44, 66), (47, 67), (47.6, 73),
            (45, 80), (39, 87), (45, 93.5), (56, 96), (69, 94), (78, 88), (74, 80), (71, 71), (71.5, 62), (74, 52), (74.5, 40), (70, 27),
            (61, 18.5), (49, 15.5)]
    head = mask(lambda d: d.polygon(curve(face), fill=255))
    hair_line = [(38, 20), (40, 27), (44.5, 32), (47, 38), (49, 45), (53, 47), (57, 52), (60, 57), (66, 63), (72, 68), (74, 55), (75, 38), (69, 25), (58, 17), (47, 15)]
    hair = mask(lambda d: d.polygon(curve(hair_line), fill=255))
    hair_f = np.asarray(hair) / 255. * (np.asarray(head) / 255.)

    # A wreath of leaves around the hair, tied at the back
    leaves = Image.new("L", (N, N), 0)
    veins = Image.new("L", (N, N), 0)
    d, v = ImageDraw.Draw(leaves), ImageDraw.Draw(veins)
    path = np.array(curve([(37.5, 27), (42, 28), (50, 32.5), (59, 40), (67, 48), (72.5, 54)], closed=False, steps=40))
    for i in range(8, len(path) - 6, 17):
        along = path[i + 5] - path[i - 5]
        along /= np.linalg.norm(along)
        for side in (-1, 1):
            normal = np.array([-along[1], along[0]]) * side
            tip = path[i] - along * .060 * N + normal * .040 * N
            root = path[i] + along * .012 * N
            middle = (tip + root) / 2
            across = np.array([-(tip - root)[1], (tip - root)[0]])
            across /= np.linalg.norm(across)
            d.polygon([tuple(q) for q in (tip, middle + across * .0145 * N, root, middle - across * .0145 * N)], fill=255)
            v.line([tuple(tip), tuple(root)], fill=255, width=2 * OVER)
    for bend_x in (77, 80):
        d.line(curve([(72, 53.5), (75.5, 57), (bend_x - 1, 62), (bend_x, 68)], closed=False), fill=255, width=round(4.2 * OVER))
    leaf_f = np.asarray(leaves) / 255.

    height = relief(head) + 6 * blur(hair, 3) * hair_f + 9 * blur(leaves, 2)
    # The eye socket, cheek and jaw
    for (cx, cy, rx, ry, depth) in ((37.2, 41.5, 4.6, 2.6, -15), (35, 37.2, 5.5, 1.5, 8), (42, 52, 7, 6, 9), (34, 53.4, 3, .8, -8), (45, 63, 10, 2.4, 6), (31.2, 47.6, 1.8, 1.4, 4)):
        y, x = np.mgrid[0:N, 0:N] / N * 100
        height += depth * np.exp(-((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2)
    fill = np.clip(np.asarray(head) / 255. + leaf_f, 0, 1)
    shade = light(height)
    ink = engrave(shade, height, fill)

    # Locks of hair, drawn instead of hatched
    locks = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(locks)
    rng = np.random.default_rng(8)
    # Combed from the front over the skull to the nape, each lock a smaller copy of the outline
    crown = np.array([(37, 23), (42, 17.5), (49, 15), (61, 18), (70, 27), (75, 40), (74.4, 52), (72, 62), (71.5, 72)])
    for s in np.linspace(.04, .99, 34):
        wave = rng.normal(0, .35, crown.shape)
        d.line(curve([tuple(q) for q in (52, 50) + (crown - (52, 50)) * s + wave], closed=False), fill=255, width=round((1.0 + 1.1 * rng.random()) * OVER))
    lock_f = np.asarray(locks.filter(ImageFilter.GaussianBlur(.5 * OVER))) / 255.
    in_hair = hair_f * (1 - np.clip(blur(leaves, 1.2) * 2.2, 0, 1))
    ink = np.where(in_hair > .5, np.clip(lock_f * (1.25 - shade) * 1.3 + .8 * np.clip(.55 - shade, 0, 1), 0, 1), ink)
    ink = np.maximum(ink, np.asarray(veins) / 255. * .75)

    # Eye and brow, then the outline of everything
    details = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(details)
    d.line(curve([(33.6, 41.6), (36, 40.2), (39.4, 41.2), (41.4, 42.6)], closed=False), fill=255, width=round(2.4 * OVER))
    d.line(curve([(34, 43.2), (36.6, 43.8), (39.6, 43)], closed=False), fill=210, width=round(1.3 * OVER))
    d.ellipse([q * N / 100 for q in (34.9, 40.7, 37.1, 43.4)], fill=255)
    d.line(curve([(32.4, 37), (36, 35.6), (41, 36.6), (43.6, 38.6)], closed=False), fill=255, width=round(2.6 * OVER))
    d.line(curve([(29.8, 54.1), (33, 53.8), (35.4, 54.6)], closed=False), fill=255, width=round(1.8 * OVER))
    d.line(curve([(29.4, 48.6), (31.6, 47), (32.6, 48.6)], closed=False), fill=220, width=round(1.5 * OVER))
    d.line(curve([(50.5, 48), (54.4, 46.6), (56, 50), (53.6, 54), (51.6, 56.4)], closed=False), fill=255, width=round(1.9 * OVER))
    ink = np.maximum(ink, np.asarray(details) / 255.)
    outline = np.clip(np.hypot(*np.gradient(blur(head, .9))) * 5, 0, 1)
    outline = np.maximum(outline, np.clip(np.hypot(*np.gradient(blur(leaves, .8))) * 4.4, 0, 1))
    finish("Leader", fill, np.maximum(ink, outline * .95))


def city():
    def box(d, x, y, w, h):
        d.rectangle([q * N / 100 for q in (x, y, x + w, y + h)], fill=255)

    def crown(d, x, y, w, teeth):
        step = w / (2 * teeth - 1)
        for i in range(teeth):
            box(d, x + 2 * i * step, y - 3.2, step, 3.4)

    def poly(d, *points):
        d.polygon([(x * N / 100, y * N / 100) for x, y in points], fill=255)

    def keep(d):
        box(d, 40, 26, 20, 50)
        poly(d, (37, 27), (63, 27), (50, 13))

    def houses(d):
        for x, y, w in ((22, 46, 13), (65, 44, 14), (33, 40, 8), (59, 38, 8)):
            box(d, x, y, w, 35)
            poly(d, (x - 1.5, y + .4), (x + w + 1.5, y + .4), (x + w / 2, y - 8))

    def wall(d):
        box(d, 12, 62, 76, 26)
        crown(d, 12, 62, 76, 11)

    def towers(d):
        for x in (8, 78):
            box(d, x, 50, 14, 38)
            crown(d, x - 1, 50, 16, 3)
        for x in (36, 54):
            box(d, x, 55, 10, 33)
            crown(d, x - .8, 55, 11.6, 3)

    layers = [mask(f) for f in (keep, houses, wall, towers)]
    gate = mask(lambda d: (box(d, 46.6, 72, 6.8, 16), d.ellipse([q * N / 100 for q in (46.6, 68.4, 53.4, 75.6)], fill=255)))
    fill = np.zeros((N, N))
    ink = np.zeros((N, N))
    y, x = np.mgrid[0:N, 0:N] / OVER
    for tone, layer in zip((.52, .42, .30, .20), layers):
        inside = np.asarray(layer) / 255.
        fill = np.maximum(fill, inside)
        # Round towers: darker to the right of each shape
        shadow = np.clip((blur(layer, 1) - np.roll(blur(layer, 13), -14 * OVER, 1)) * 1.3, 0, .5)
        lines = np.abs((y + .32 * x) / 5.4 - np.round((y + .32 * x) / 5.4)) * 2
        hatch = smooth(-.12, .12, tone + shadow - lines)
        rim = np.clip(np.hypot(*np.gradient(blur(layer, .9))) * 5, 0, 1)
        ink = np.maximum(ink * (1 - inside), np.maximum(hatch * inside, rim))
    details = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(details)
    for wx, wy in ((48.6, 34), (48.6, 43), (26.5, 52), (71, 50), (13.6, 58), (83.6, 58), (39.8, 62), (57.8, 62)):
        d.rectangle([q * N / 100 for q in (wx, wy, wx + 2.6, wy + 4.6)], fill=255)
    for row in range(3):  # courses of stone
        for column in range(9):
            sx, sy = 24 + column * 7 + (row % 2) * 3, 68 + row * 6
            if not 35 < sx < 65:
                d.line([q * N / 100 for q in (sx, sy, sx + 3.6, sy)], fill=230, width=round(1.4 * OVER))
    d.line([50 * N / 100, 13 * N / 100, 50 * N / 100, 4 * N / 100], fill=255, width=2 * OVER)
    d.polygon([(q[0] * N / 100, q[1] * N / 100) for q in ((50, 4), (59, 6.4), (50, 8.8))], fill=255)
    ink = np.maximum(ink, np.maximum(np.asarray(details) / 255., np.asarray(gate) / 255.))
    finish("City", np.maximum(fill, np.asarray(details) / 255.), ink)


def rim():
    """The raised edge of the coin with a row of beads, in grey: the game multiplies it with its brass"""
    y, x = (np.mgrid[0:N, 0:N].astype(float) + .5 - N / 2) / (N / 2)
    r, angle = np.hypot(x, y), np.arctan2(y, x)
    height = np.zeros_like(r)
    # A rounded band, then beads inside it
    band = np.clip(1 - ((r - .955) / .032) ** 2, 0, 1)
    height += np.sqrt(band) * 13
    count = 96
    step = 2 * np.pi / count
    along = (np.mod(angle, step) - step / 2) * .895
    bead = np.clip(1 - (along ** 2 + (r - .895) ** 2) / .0195 ** 2, 0, 1)
    height += np.sqrt(bead) * 9
    shade = light(height * OVER)
    grey = np.clip(.38 + .72 * shade, 0, 1) * 255
    alpha = np.maximum(smooth(0, .12, band), smooth(0, .25, bead))
    edge = smooth(-.004, .004, .994 - r) * smooth(-.004, .004, r - .916)  # Dark ground for the band
    grey = np.where(alpha < .5, 40, grey)
    alpha = np.maximum(alpha, edge) * 255
    pixels = np.dstack([grey, grey, grey, alpha]).round().astype(np.uint8)
    Image.fromarray(pixels).resize((SIZE, SIZE), Image.LANCZOS).save(os.path.join(OUT, "CoinRim.png"), optimize=True)


def swords():
    """Icon in white for war. Drawn upright and turned both ways."""
    image = Image.new("L", (800, 800), 0)
    d = ImageDraw.Draw(image)
    d.polygon([(400, 10), (437, 80), (437, 560), (363, 560), (363, 80)], fill=255)  # Blade
    d.rectangle((394, 110, 406, 540), fill=0)  # Fuller
    d.rounded_rectangle((270, 560, 530, 612), 24, fill=255)
    d.rectangle((375, 612, 425, 720), fill=255)
    d.ellipse((352, 700, 448, 796), fill=255)
    one = image.rotate(45, Image.BICUBIC)
    other = image.rotate(-45, Image.BICUBIC)
    # A gap where one passes over the other
    halo = np.asarray(other.filter(ImageFilter.MaxFilter(41))).astype(int)
    alpha = np.maximum(np.clip(np.asarray(one).astype(int) - halo, 0, 255), np.asarray(other)).astype(np.uint8)
    white = np.full(alpha.shape + (4,), 255, np.uint8)
    white[..., 3] = alpha
    target = os.path.join(OUT, "..", "..", "Images.Icons", "OtherIcons", "War.png")
    Image.fromarray(white).crop((60, 60, 740, 740)).resize((100, 100), Image.LANCZOS).save(target, optimize=True)


if __name__ == "__main__":
    swords()
    rim()
    leader()
    city()

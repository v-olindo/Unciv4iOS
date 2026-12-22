#!/usr/bin/env python3
"""Draws the theme's paper, desk, compass rose and title lockup.

    pip install pillow numpy
    python3 tools/theme/build_textures.py

Outputs: android/assets/Theme/*.  Everything is computed; the title uses the theme's own display font.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
OUT = os.path.join(ROOT, "android", "assets", "Theme")
DISPLAY_FONT = os.path.join(ROOT, "android", "assets", "ThemeFonts", "UncivChartDisplay.ttf")
SIZE = 512
INK = (43, 32, 19)


def rgb(value):
    return np.array([int(value[i:i + 2], 16) for i in (0, 2, 4)], float)


def noise(seed, slope, low=1, high=SIZE):
    """Random clouds that tile, because they are made of whole waves. Mean 0, deviation 1."""
    wave = np.fft.fft2(np.random.default_rng(seed).normal(size=(SIZE, SIZE)))
    f = np.fft.fftfreq(SIZE) * SIZE
    radius = np.hypot(*np.meshgrid(f, f))
    keep = (radius >= low) & (radius <= high)
    wave *= np.where(keep, np.maximum(radius, 1) ** -slope, 0)
    out = np.fft.ifft2(wave).real
    return out / out.std()


def smooth(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def parchment():
    """The same paper as the 3D map's shader: tan to cream stains with fine grain"""
    stains = smooth(-3.0, 2.6, noise(3, 1.9, low=2) + .30 * noise(4, 1.0, low=8))
    fibres = np.random.default_rng(5).normal(size=(SIZE, SIZE))
    # Fibres: noise smeared along one direction
    fibres = sum(np.roll(fibres, (i // 3, i), (0, 1)) for i in range(12))
    grain = 1 + .016 * noise(6, .35, low=20) + .008 * fibres / fibres.std()
    color = rgb("C3A878") * (1 - stains[..., None]) + rgb("E3CFA2") * stains[..., None]
    specks = noise(7, .6, low=30) > 3.3
    color = color * grain[..., None] * np.where(specks, .90, 1)[..., None]
    save_jpeg("Parchment.jpg", color, 88)


def desk():
    """Dark ink-green leather, with the faint lines of a sea chart pressed into it"""
    color = rgb("12211F") * (1 + .10 * noise(11, 1.5, low=2) + .045 * noise(12, .4, low=24))[..., None]
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(float)
    lines = np.zeros((SIZE, SIZE))
    for nx, ny, period in ((1, 0, 256), (0, 1, 256), (1, 1, 256), (1, -1, 256), (1, 2, 512), (1, -2, 512), (2, 1, 512), (2, -1, 512)):
        distance = (nx * x + ny * y) % period
        distance = np.minimum(distance, period - distance) / np.hypot(nx, ny)
        lines = np.maximum(lines, np.clip(1.2 - distance, 0, 1) * (.5 if period == 512 else .8))
    color += (rgb("9C7438") - color) * (lines * .16)[..., None]
    save_jpeg("Desk.jpg", color, 88)


def save_jpeg(name, color, quality):
    Image.fromarray(np.clip(color, 0, 255).round().astype(np.uint8)).save(os.path.join(OUT, name), quality=quality, subsampling=0)


def compass(size=512, over=3):
    """Compass rose in ink, for the corner of the menu's map"""
    n = size * over
    image = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(image)
    c = n / 2

    def at(radius, angle):
        a = np.radians(angle - 90)
        return c + radius * c * np.cos(a), c + radius * c * np.sin(a)

    def ring(radius, width, value=255):
        r = radius * c
        d.ellipse((c - r, c - r, c + r, c + r), outline=value, width=max(1, round(width * over)))

    for i in range(32):
        d.line((at(.10, i * 11.25), at(.80, i * 11.25)), fill=110, width=over)
    ring(.80, 2.2)
    ring(.765, 1)
    ring(.66, 1)
    for i in range(72):
        long = i % 6 == 0
        d.line((at(.765 if long else .785, i * 5), at(.80, i * 5)), fill=255, width=over * (2 if long else 1))
    for i in range(36):
        if i % 2:
            d.arc((c - .755 * c, c - .755 * c, c + .755 * c, c + .755 * c), i * 10, i * 10 + 10, fill=170, width=round(.075 * c))
    # Points, each half solid and half outlined, small ones first
    for first, length, width in ((45, .66, .085), (0, .94, .115)):
        for angle in range(first, 360, 90):
            tip, heart = at(length, angle), (c, c)
            left, right = at(width * 1.55, angle - 45), at(width * 1.55, angle + 45)
            d.polygon((tip, left, heart), fill=255)
            d.polygon((tip, right, heart), fill=0)
            d.line((tip, right, heart, tip), fill=255, width=round(1.6 * over))
            d.line((tip, left), fill=255, width=round(1.6 * over))
    r = .055 * c
    d.ellipse((c - r, c - r, c + r, c + r), fill=0, outline=255, width=2 * over)
    mask = np.asarray(image.resize((size, size), Image.LANCZOS)).astype(float)
    save_ink("Compass.png", mask * .92)


def title():
    """UNCIV between ruled lines, a small star on each"""
    width, height, over = 1000, 330, 3
    image = Image.new("L", (width * over, height * over), 0)
    d = ImageDraw.Draw(image)
    text, spacing = "UNCIV", 26 * over
    font = ImageFont.truetype(DISPLAY_FONT, 236 * over)
    widths = [d.textlength(ch, font=font) for ch in text]
    x = (width * over - sum(widths) - spacing * (len(text) - 1)) / 2
    # First and last letters stand taller, like the capitals of an engraved title
    for ch, w in zip(text, widths):
        d.text((x, 252 * over), ch, font=font, fill=255, anchor="ls")
        x += w + spacing
    middle = width * over / 2
    for y in (40, 292):
        for offset, thick in ((-5, 1.3), (0, 3.2), (5, 1.3)):
            line = round(thick * over)
            for side in (-1, 1):
                d.line((middle + side * 46 * over, (y + offset) * over, middle + side * 470 * over, (y + offset) * over), fill=255, width=line)
        for k in range(8):
            a = np.radians(k * 45)
            reach = (25 if k % 2 == 0 else 13) * over
            tip = (middle + reach * np.cos(a), y * over + reach * np.sin(a))
            sides = [(middle + 5.4 * over * np.cos(a + s), y * over + 5.4 * over * np.sin(a + s)) for s in (-.8, .8)]
            d.polygon((tip, sides[0], (middle, y * over), sides[1]), fill=255)
    mask = np.asarray(image.resize((width, height), Image.LANCZOS)).astype(float)
    # Worn ink: thinner in places, like a print from a copper plate
    wear = noise(21, 1.0, low=6)[:height, :]
    wear = np.tile(wear, (1, 2))[:, :width] if wear.shape[1] < width else wear[:, :width]
    mask *= np.clip(.93 + .05 * wear, .74, 1)
    # Powers of two only, or GLES 2 can't mipmap it. The game draws it with the original proportions.
    squeezed = Image.fromarray(mask.round().clip(0, 255).astype(np.uint8)).resize((1024, 256), Image.LANCZOS)
    save_ink("Title.png", np.asarray(squeezed).astype(float))


def save_ink(name, mask):
    """White with alpha, so the game can choose the ink"""
    h, w = mask.shape
    pixels = np.full((h, w, 4), 255, np.uint8)
    pixels[..., 3] = np.clip(mask, 0, 255).round()
    Image.fromarray(pixels).save(os.path.join(OUT, name), optimize=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    parchment()
    desk()
    compass()
    title()
    for name in sorted(os.listdir(OUT)):
        print(name, os.path.getsize(os.path.join(OUT, name)) // 1024, "KB")

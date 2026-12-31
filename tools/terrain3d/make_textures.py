#!/usr/bin/env python3
"""Makes the tiling textures of the 3D map's ground and water. Everything is computed here, nothing is taken from elsewhere.

    python3 tools/terrain3d/make_textures.py [ground|water]        needs numpy and Pillow, takes about a minute

android/assets/Terrain3D/Ground.png   height of four materials, one per channel: grass, soil, sand, rock.
                                      The shader takes both brightness and slope from it.
android/assets/Terrain3D/Water.png    red, green: slope of the waves; blue: foam; alpha: caustics
"""
import os
import sys
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "android", "assets", "Terrain3D")
rng = np.random.default_rng(7)


def smooth_noise(size, cells, cells_y=None):
    """Value noise that repeats after [size]"""
    cells_y = cells_y or cells
    grid = rng.random((cells_y, cells))
    x = np.arange(size) * cells / size
    y = np.arange(size) * cells_y / size
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    a = grid[y0 % cells_y][:, x0 % cells]
    b = grid[y0 % cells_y][:, (x0 + 1) % cells]
    c = grid[(y0 + 1) % cells_y][:, x0 % cells]
    d = grid[(y0 + 1) % cells_y][:, (x0 + 1) % cells]
    top = a + (b - a) * fx
    bottom = c + (d - c) * fx
    return top + (bottom - top) * fy[:, None]


def fractal(size, cells, octaves, gain=0.5):
    total, weight, amplitude = 0, 0, 1.0
    for octave in range(octaves):
        total = total + smooth_noise(size, cells << octave) * amplitude
        weight += amplitude
        amplitude *= gain
    return spread(total / weight)


def spread(values):
    """To the range 0 to 1, ignoring the most extreme half percent"""
    low, high = np.percentile(values, [0.5, 99.5])
    return np.clip((values - low) / (high - low), 0, 1)


def cells(size, count, jitter=0.9):
    """Distance to the nearest and second nearest of about count * count scattered points, and a random value per point"""
    px = (np.arange(count)[None, :] + 0.5 + (rng.random((count, count)) - 0.5) * jitter) / count
    py = (np.arange(count)[:, None] + 0.5 + (rng.random((count, count)) - 0.5) * jitter) / count
    value = rng.random((count, count))
    y, x = np.mgrid[0:size, 0:size] / size
    cx, cy = (x * count).astype(int), (y * count).astype(int)
    first = np.full((size, size), 9.0)
    second = np.full((size, size), 9.0)
    owner = np.zeros((size, size))
    for dy in range(-1, 2):
        for dx in range(-1, 2):
            i, j = (cy + dy) % count, (cx + dx) % count
            ox = (px[i, j] - x + 0.5) % 1 - 0.5
            oy = (py[i, j] - y + 0.5) % 1 - 0.5
            distance = np.sqrt(ox * ox + oy * oy) * count
            nearer = distance < first
            second = np.where(nearer, first, np.minimum(second, distance))
            owner = np.where(nearer, value[i, j], owner)
            first = np.where(nearer, distance, first)
    return first, second, owner


def shifted(image, dx, dy):
    """Bends an image that repeats"""
    size = image.shape[0]
    y, x = np.mgrid[0:size, 0:size]
    x, y = x + dx, y + dy
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    at = lambda i, j: image[i % size, j % size]
    return (at(y0, x0) * (1 - fx) + at(y0, x0 + 1) * fx) * (1 - fy) + (at(y0 + 1, x0) * (1 - fx) + at(y0 + 1, x0 + 1) * fx) * fy


def blurred(image, radius):
    """Gaussian, on an image that repeats"""
    size = image.shape[0]
    f = np.fft.fftfreq(size)
    kernel = np.exp(-2 * (np.pi * radius) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(image) * kernel))


def grass(size):
    """Blades lying in all directions, combed into tufts"""
    ground = np.zeros((size, size))
    lean = fractal(size, 7, 3) * 2 * np.pi * 1.5
    dense = fractal(size, 5, 3)
    for layer in range(4):
        count = 26000
        x, y = rng.random(count) * size, rng.random(count) * size
        keep = rng.random(count) < 0.35 + 0.9 * dense[y.astype(int) % size, x.astype(int) % size]
        x, y = x[keep], y[keep]
        angle = lean[y.astype(int) % size, x.astype(int) % size] + rng.normal(0, 0.75, x.size)
        length = rng.uniform(9, 21, x.size)
        bend = rng.normal(0, 0.03, x.size)
        base = 0.16 + 0.12 * layer
        tip = base + rng.uniform(0.18, 0.50, x.size)
        for step in np.linspace(0, 1, 40):
            a = angle + bend * step * length
            atX = (x + np.cos(a) * step * length).astype(int) % size
            atY = (y + np.sin(a) * step * length).astype(int) % size
            height = base + (tip - base) * np.sin(step * np.pi * 0.62)
            np.maximum.at(ground, (atY, atX), height)
            if step < 0.55:  # wider near the root
                np.maximum.at(ground, (atY, (atX + 1) % size), height * 0.93)
    return spread(blurred(ground, 0.75) * 0.8 + 0.35 * dense + 0.12 * fractal(size, 16, 3))


def soil(size):
    """Crumbs and small stones, trodden smooth in places"""
    warp = (fractal(size, 6, 4) - 0.5) * 40
    near, second, value = cells(size, 74)
    crumbs = np.clip(1 - near * 1.35, 0, 1) ** 0.6 * (0.35 + 0.65 * value)
    near, second, value = cells(size, 25)
    stones = np.where(value > 0.72, np.clip(1 - near * 2.3, 0, 1) ** 0.5, 0)
    body = fractal(size, 9, 5, 0.6)
    return spread(0.50 * body + 0.28 * shifted(crumbs, warp, -warp) + 0.42 * stones)


def sand(size):
    """Ripples made by the wind, straight and close together in some places, blurred and gone in others, on low dunes"""
    y, x = np.mgrid[0:size, 0:size] / size
    bend = fractal(size, 3, 2) * 0.55 + fractal(size, 11, 2) * 0.07
    total = 0
    for wavesY, wavesX, weight in ((34, 9, 1.0), (47, 4, 0.55)):
        phase = 2 * np.pi * (y * wavesY + x * wavesX + bend * 3.0 + rng.random())
        # Gentle towards the wind, steep away from it
        total = total + (0.5 + 0.5 * np.sin(phase + 0.7 * np.sin(phase))) * weight * np.clip(fractal(size, 5, 3) * 1.9 - 0.55, 0, 1)
    dunes = fractal(size, 3, 3)
    grit = blurred(rng.random((size, size)), 0.8)
    return spread(0.24 * total + 0.62 * dunes + 0.16 * spread(grit) + 0.16 * fractal(size, 24, 3))


def rock(size):
    """Crags: sharp ribs with smaller ribs between them, cut by the edges of layers that lie nearly level, and a few cracks"""
    y, x = np.mgrid[0:size, 0:size] / size
    total, amplitude, below = np.zeros((size, size)), 1.0, np.ones((size, size))
    for cellsAcross in (5, 10, 21, 43, 88):
        rib = 1 - np.abs(2 * smooth_noise(size, cellsAcross, max(3, cellsAcross * 4 // 5)) - 1)
        rib = rib ** 2 * below
        total += rib * amplitude
        # Fine ribs only on the flanks of large ones
        below = np.clip(rib * 1.7, 0.25, 1)
        amplitude *= 0.62
    warpX, warpY = (fractal(size, 7, 4) - 0.5) * 70, (fractal(size, 7, 4) - 0.5) * 70
    total = spread(shifted(total, warpX, warpY))
    # Each layer juts out and ends in an edge with a shadow under it
    level = y * 15 + (fractal(size, 3, 4) - 0.5) * 5.0
    ledge = (1 - level % 1.0) ** 1.5 * np.clip(fractal(size, 6, 3) * 2.2 - 0.6, 0, 1)
    near, second, value = cells(size, 9, 1.0)
    crack = shifted(np.clip((second - near) * 9.0, 0, 1), warpX, warpY)
    grain = fractal(size, 60, 3, 0.7)
    return spread((0.62 * total + 0.26 * ledge + 0.20 * grain) * (0.72 + 0.28 * crack))


def water(size):
    """Sum of many waves running roughly the same way, sharpened at the crests"""
    y, x = np.mgrid[0:size, 0:size] / size
    height = np.zeros((size, size))
    for i in range(70):
        # Whole numbers of waves, so that it repeats
        length = rng.uniform(3, 34)
        angle = rng.normal(0.6, 0.75)
        kx, ky = round(length * np.cos(angle)), round(length * np.sin(angle))
        k = max(1.0, np.hypot(kx, ky))
        wave = np.sin(2 * np.pi * (kx * x + ky * y) + rng.random() * 6.28)
        height += (1 - np.abs(wave)) ** 1.6 / k ** 0.95
    height = spread(height)
    slopeX = np.roll(height, -1, 1) - np.roll(height, 1, 1)
    slopeY = np.roll(height, -1, 0) - np.roll(height, 1, 0)
    scale = 0.5 / np.percentile(np.abs(np.stack([slopeX, slopeY])), 99.5)
    near, second, _ = cells(size, 22, 1.0)
    warp = (fractal(size, 6, 3) - 0.5) * 34
    lace = shifted(np.clip(1 - (second - near) * 3.2, 0, 1), warp, -warp)
    foam = spread(lace * 0.75 + 0.5 * fractal(size, 10, 4))
    near, second, _ = cells(size, 13, 1.0)
    caustics = shifted(np.clip(1 - (second - near) * 2.4, 0, 1) ** 2.5, warp * 0.8, warp * 0.8)
    return np.stack([0.5 + slopeX * scale, 0.5 + slopeY * scale, foam, spread(blurred(caustics, 1.0))], -1)


def save(name, channels):
    image = Image.fromarray((np.clip(channels, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    path = os.path.join(OUT, name)
    image.save(path, optimize=True)
    print(name, image.size, os.path.getsize(path) // 1024, "kB")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    # One or the other, if named. Water.png was made before sand and rock were changed last, so it comes out slightly different now.
    if "water" not in sys.argv:
        save("Ground.png", np.stack([grass(1024), soil(1024), sand(1024), rock(1024)], -1))
    if "ground" not in sys.argv:
        save("Water.png", water(512))

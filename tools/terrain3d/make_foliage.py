#!/usr/bin/env python3
"""Makes the texture of trees, bushes, trunks and rocks of the 3D map. Everything is painted here, nothing is taken from elsewhere.

    python3 tools/terrain3d/make_foliage.py        needs numpy and Pillow, takes about 20 seconds

android/assets/Terrain3D/Foliage.png, one world unit across, repeats:
    red    leaves of broad-leaved trees: how much light each gets, from the upper left like the sun on the map
    green  how far the bunches of leaves stick out; where that is little, the outline of a crown has gaps
    blue   needles and grasses, hanging down
    alpha  stone and bark: broken faces, cracks and grain
The shader lays it over things as seen by the player, not along their surfaces, so light and shade can be painted in and nothing is stretched.
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from make_textures import OUT, blurred, cells, fractal, shifted, spread

SIZE = 512
FINE = 4  # painted so much larger, then made smaller
rng = np.random.default_rng(11)


def repeated(draw, points, value, size):
    """A shape that goes on at the other side where it reaches over the edge"""
    points = np.asarray(points)
    low, high = points.min(0), points.max(0)
    for dx in (-size, 0, size):
        for dy in (-size, 0, size):
            if low[0] + dx < size and high[0] + dx >= 0 and low[1] + dy < size and high[1] + dy >= 0:
                draw.polygon([(x + dx, y + dy) for x, y in points], fill=int(np.clip(value, 0, 255)))


def bunches(count, radius):
    """Round bunches of leaves, those further down painted last, as they hang in front. Returns height, and slope to the right and down, of what is seen"""
    size = SIZE
    height = np.zeros((size, size))
    right, down = np.zeros((size, size)), np.zeros((size, size))
    y, x = np.mgrid[0:size, 0:size]
    for cx, cy, r in sorted(zip(rng.random(count) * size, rng.random(count) * size, rng.uniform(*radius, count) * size), key=lambda it: rng.random()):
        dx = (x - cx + size / 2) % size - size / 2
        dy = ((y - cy + size / 2) % size - size / 2) * 1.15
        inside = 1 - (dx * dx + dy * dy) / (r * r)
        dome = np.sqrt(np.clip(inside, 0, 1)) * (0.6 + 0.4 * r / (radius[1] * size))
        front = dome > height
        height = np.where(front, dome, height)
        right = np.where(front, dx / r, right)
        down = np.where(front, dy / r, down)
    return height, right, down


def leaves():
    big = SIZE * FINE
    height, right, down = bunches(620, (0.034, 0.072))
    # Upper left is lit, the lower right of each bunch and the gaps between them are dark
    light = 0.50 - 0.30 * right - 0.42 * down
    light = light * (0.30 + 0.85 * np.clip(height * 1.5, 0, 1))
    # Behind the leaves painted one by one are others, too dark to tell apart
    behind = lambda values: Image.fromarray((np.clip(values, 0, 1) * 255).astype(np.uint8)).resize((big, big), Image.BILINEAR)
    picture = behind(light * 0.62)
    cover = behind(height * 0.62)
    paint, hide = ImageDraw.Draw(picture), ImageDraw.Draw(cover)
    count = 30000
    px, py = rng.random(count) * SIZE, rng.random(count) * SIZE
    at = height[py.astype(int), px.astype(int)] + rng.normal(0, 0.10, count)
    for i in np.argsort(at):
        row, column = int(py[i]), int(px[i])
        if height[row, column] < 0.10:
            continue
        # Leaves point outwards and down
        angle = np.arctan2(down[row, column] + 0.35, right[row, column]) + rng.normal(0, 0.7)
        long, wide = rng.uniform(5.5, 9.0) * FINE, rng.uniform(2.3, 3.6) * FINE
        c, s = np.cos(angle), np.sin(angle)
        shape = [(-0.5, 0), (-0.15, 0.5), (0.2, 0.42), (0.5, 0), (0.2, -0.42), (-0.15, -0.5)]
        points = [(px[i] * FINE + u * long * c - v * wide * s, py[i] * FINE + u * long * s + v * wide * c) for u, v in shape]
        value = np.clip(light[row, column] + rng.normal(0, 0.16), 0.03, 1.0)
        repeated(paint, points, value * 255, big)
        # The half away from the light
        repeated(paint, [points[0], points[3], points[2], points[1]] if s * 0.3 + c * 0.8 > 0 else [points[0], points[3], points[4], points[5]], value * 205, big)
        repeated(hide, points, np.clip(0.10 + height[row, column] * 0.9 + rng.normal(0, 0.12), 0, 1) * 255, big)
    small = lambda image: np.asarray(image.resize((SIZE, SIZE), Image.BOX)) / 255.0
    return small(picture), small(cover)


def needles():
    """Twigs hanging down in bunches, each a fan of strokes"""
    big = SIZE * FINE
    height, right, down = bunches(640, (0.030, 0.060))
    light = (0.52 - 0.30 * right - 0.42 * down) * (0.35 + 0.8 * np.clip(height * 1.5, 0, 1))
    picture = Image.fromarray((np.clip(light * 0.55, 0, 1) * 255).astype(np.uint8)).resize((big, big), Image.BILINEAR)
    paint = ImageDraw.Draw(picture)
    count = 30000
    px, py = rng.random(count) * SIZE, rng.random(count) * SIZE
    for i in np.argsort(height[py.astype(int), px.astype(int)] + rng.normal(0, 0.12, count)):
        row, column = int(py[i]), int(px[i])
        angle = np.pi / 2 - right[row, column] * 0.9 + rng.normal(0, 0.28)
        long, wide = rng.uniform(7, 13) * FINE, rng.uniform(0.9, 1.5) * FINE
        c, s = np.cos(angle), np.sin(angle)
        x, y = px[i] * FINE, py[i] * FINE
        value = np.clip(light[row, column] + rng.normal(0, 0.12), 0.04, 1.0)
        repeated(paint, [(x - s * wide / 2, y + c * wide / 2), (x + s * wide / 2, y - c * wide / 2), (x + c * long, y + s * long)], value * 255, big)
    return np.asarray(picture.resize((SIZE, SIZE), Image.BOX)) / 255.0


def broken(size, count, warp):
    """Stone broken along flat faces: each piece leans its own way, so each has its own light. Returns light and how near the next crack is."""
    y, x = np.mgrid[0:size, 0:size] / size
    near, second, value = cells(size, count, 1.0)
    lean = np.cos(value * 40.0) * 0.5 + np.sin(value * 91.0) * 0.5
    return shifted(0.5 + 0.42 * lean, warp[0], warp[1]), shifted(np.clip((second - near) * 4.0, 0, 1), warp[0], warp[1])


def stone():
    warp = [(fractal(SIZE, 6, 4) - 0.5) * 34 for _ in range(2)]
    large, crackA = broken(SIZE, 9, warp)
    small, crackB = broken(SIZE, 23, warp)
    grain = fractal(SIZE, 32, 4, 0.7)
    value = 0.42 * large + 0.26 * small + 0.32 * grain
    return spread(value) * (0.45 + 0.55 * crackA ** 0.6) * (0.75 + 0.25 * crackB ** 0.6)


if __name__ == "__main__":
    light, cover = leaves()
    picture = np.stack([light, cover, needles(), stone()], -1)
    image = Image.fromarray((np.clip(picture, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    path = os.path.join(OUT, "Foliage.png")
    image.save(path, optimize=True)
    print(image.size, os.path.getsize(path) // 1024, "kB; means", picture.mean((0, 1)).round(3))

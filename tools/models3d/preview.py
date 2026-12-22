#!/usr/bin/env python3
"""Draws a contact sheet of the generated models, posed as in the game: preview.py out.ppm [starts of names, comma separated] [clip] [seconds]"""
import os
import sys
from math import cos, floor, radians, sin

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rigs import pose_at
from geometry import direction, point, unit
from units import UNITS

WIDTH, HEIGHT, COLUMNS = 230, 260, 7
NATION = {0.5: (0.16, 0.36, 0.80), 0.0: (1.0, 0.86, 0.25)}
SUN = (-0.485, 0.728, 0.485)
PITCH, TURN, BROADSIDE = radians(35), radians(-25), radians(-60)


def draw(figure, clip, seconds, image, left, top, stride):
    zoom, floor_line = (88, 70) if figure.broadside else (112, 40)
    pose, height = pose_at(figure.rig.clips[clip], seconds)
    turn = BROADSIDE if figure.broadside else TURN
    rig = figure.rig.stylised()
    bones = [rig.posed(b, pose) for b in figure.bones]
    ready = []
    for v in figure.vertices:
        x, y, z = point(bones[v[10]], tuple(c / figure.metre for c in v[:3]))
        nx, ny, nz = unit(direction(bones[v[10]], v[3:6]))
        x, y, z = (c * figure.metre / 0.64 for c in (x, y + height, z))
        x, z = x * cos(turn) + z * sin(turn), -x * sin(turn) + z * cos(turn)
        nx, nz = nx * cos(turn) + nz * sin(turn), -nx * sin(turn) + nz * cos(turn)
        light = 0.45 + 0.65 * max(0, nx * SUN[0] + ny * SUN[1] + nz * SUN[2])
        tint = NATION.get(v[9], (1, 1, 1))
        color = tuple(min(1, c * t * light) for c, t in zip(v[6:9], tint))
        ready.append((WIDTH / 2 + x * zoom, HEIGHT - floor_line - (y * cos(PITCH) - z * sin(PITCH)) * zoom, y * sin(PITCH) + z * cos(PITCH), color))
    depth = {}
    for i in range(0, len(figure.indices), 3):
        a, b, c = (ready[k] for k in figure.indices[i:i + 3])
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(area) < 1e-6: continue
        for py in range(max(0, floor(min(a[1], b[1], c[1]))), min(HEIGHT - 1, floor(max(a[1], b[1], c[1])) + 1)):
            for px in range(max(0, floor(min(a[0], b[0], c[0]))), min(WIDTH - 1, floor(max(a[0], b[0], c[0])) + 1)):
                x, y = px + 0.5, py + 0.5
                wb = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / area
                wc = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / area
                wa = 1 - wb - wc
                if wa < 0 or wb < 0 or wc < 0: continue
                z = wa * a[2] + wb * b[2] + wc * c[2]
                if z <= depth.get((px, py), -1e9): continue
                depth[px, py] = z
                offset = ((top + py) * stride + left + px) * 3
                image[offset:offset + 3] = bytes(int(255 * (wa * a[3][k] + wb * b[3][k] + wc * c[3][k])) for k in range(3))


if __name__ == '__main__':
    wanted = sys.argv[2] if len(sys.argv) > 2 else ''
    clip, seconds = (sys.argv[3] if len(sys.argv) > 3 else 'idle'), (float(sys.argv[4]) if len(sys.argv) > 4 else 0.0)
    names = [n for n in UNITS if any(n.startswith(w) for w in wanted.split(','))]
    stride, rows = WIDTH * min(COLUMNS, len(names)), -(-len(names) // COLUMNS)
    image = bytearray(bytes((122, 138, 96)) * (stride * rows * HEIGHT))
    for i, name in enumerate(names):
        draw(UNITS[name]()[0], clip, seconds, image, i % COLUMNS * WIDTH, i // COLUMNS * HEIGHT, stride)
        print(i // COLUMNS + 1, i % COLUMNS + 1, name)
    with open(sys.argv[1], 'wb') as file:
        file.write(b'P6 %d %d 255\n' % (stride, rows * HEIGHT) + image)

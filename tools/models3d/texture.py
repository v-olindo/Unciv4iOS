#!/usr/bin/env python3
"""Writes Models3D/Surface.png, the tiling pattern of materials: r cloth, g leather and wood, b metal, a fur. Middle grey changes nothing."""
import os
import struct
import zlib
from math import cos, pi, sin
from random import Random

SIZE = 256


def _noise(seed, cells, stretch=(1, 1)):
    """Tiling value noise"""
    random = Random(seed)
    nx, ny = cells * stretch[0], cells * stretch[1]
    grid = [[random.random() for _ in range(nx)] for _ in range(ny)]

    def at(x, y):
        fx, fy = x * nx / SIZE, y * ny / SIZE
        i, j = int(fx), int(fy)
        u, v = fx - i, fy - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        a, b = grid[j % ny][i % nx], grid[j % ny][(i + 1) % nx]
        c, d = grid[(j + 1) % ny][i % nx], grid[(j + 1) % ny][(i + 1) % nx]
        return (a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v
    return at


def rows():
    n4, n8, n16, n32, n64 = (_noise(i, c) for i, c in enumerate((4, 8, 16, 32, 64)))
    scratch, scratch2, strand, strand2 = _noise(11, 4, (32, 1)), _noise(12, 4, (1, 24)), _noise(13, 8, (16, 2)), _noise(14, 4, (24, 3))
    for y in range(SIZE):
        row = bytearray()
        for x in range(SIZE):
            weave = 0.5 + 0.20 * sin(2 * pi * x * 32 / SIZE) * (1 if (y * 32 // SIZE) % 2 else -1) + 0.16 * sin(2 * pi * y * 64 / SIZE)
            # Quiet: seen from where the player is, strong blotches turn cloth into granite. Folds and dye are in the vertex colours.
            cloth = 0.5 + 0.45 * (0.55 * weave + 0.33 * n8(x, y) + 0.12 * n32(x, y) - 0.5)
            pores = n64(x, y)
            leather = 0.45 * n16(x, y) + 0.30 * n4(x, y) + 0.25 * (pores if pores > 0.35 else pores * 0.3)
            # Beaten, with dents: scratches as long as an arm made wood of it
            metal = 0.5 + 0.75 * (0.42 * n8(x, y) + 0.30 * n16(x, y) + 0.10 * scratch(x, y) + 0.18 * n4(x, y) - 0.5)
            fur = 0.22 + 0.56 * (0.62 * strand((x + 9 * sin(2 * pi * y / SIZE * 2)) % SIZE, y) + 0.38 * strand2((x + 6 * cos(2 * pi * y / SIZE * 3)) % SIZE, y))
            row += bytes(max(0, min(255, round(255 * v))) for v in (cloth, leather, metal, fur))
        yield bytes(row)


if __name__ == '__main__':
    chunk = lambda kind, data: struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'android', 'assets', 'Models3D', 'Surface.png')
    with open(path, 'wb') as file:
        file.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', SIZE, SIZE, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(b''.join(b'\0' + r for r in rows()), 9)) + chunk(b'IEND', b''))
    print(os.path.getsize(path) // 1024, 'KB')

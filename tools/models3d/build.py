#!/usr/bin/env python3
"""Writes all generated unit models. Run from anywhere: python3 tools/models3d/build.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from units import UNITS

MAX_TRIANGLES = 3600  # for all figures of a unit together
OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'android', 'assets', 'Models3D', 'Units')

if __name__ == '__main__':
    os.makedirs(OUTPUT, exist_ok=True)
    for name, make in UNITS.items():
        figure, slots = make()
        path = os.path.join(OUTPUT, name + '.g3dj')
        triangles, vertices = figure.write(path, slots)
        print(f'{name}: {triangles} triangles, {vertices} vertices, {os.path.getsize(path) // 1024} KB')
        if triangles * len(slots) > MAX_TRIANGLES: sys.exit(f'{name} is over the budget of {MAX_TRIANGLES} triangles')

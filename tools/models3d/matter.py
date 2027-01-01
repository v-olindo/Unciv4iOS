"""
What units are made of: roughness, whether it is metal, and the pattern of surfaces.py that lies on it. The number of a matter is stored with each corner of a model;
the table goes into the game with [written], as models/Matter.kt. Like the materials of buildings (docs/ios-port/PBR-materials.md): roughness is perceptual, colours of metals are
reflectances, from tools/materials3d/reference.json there (physicallybased.info, CC0). In the vertices all colours are square roots, as everywhere on the 3D map.
"""
import os

# name: roughness, metal, pattern (0 to 7, see surfaces.PACKED; 8: none), repetitions of it, strength of its relief, of its depths, and where the roughness comes from
MATTERS = {
    'wool': (0.94, 0, 0, 1.0, 0.55, 0.30),
    'linen': (0.82, 0, 0, 1.45, 0.40, 0.22),
    'skin': (0.48, 0, 8, 1.0, 0.0, 0.0),
    'leather': (0.56, 0, 1, 1.0, 0.75, 0.55),
    'wood': (0.72, 0, 7, 1.0, 0.55, 0.34),
    'bronze': (0.36, 1, 2, 0.8, 0.34, 0.14),
    'iron': (0.50, 1, 2, 1.3, 0.60, 0.40),
    'steel': (0.30, 1, 2, 0.8, 0.35, 0.15),
    'gold': (0.26, 1, 2, 0.8, 0.30, 0.12),
    'mail': (0.44, 1, 5, 1.0, 1.10, 0.95),
    'lames': (0.38, 1, 6, 1.0, 1.00, 0.85),
    'lacquer': (0.40, 0, 6, 1.0, 1.00, 0.85),
    'fur': (0.86, 0, 3, 1.0, 1.10, 0.85),
    'quilt': (0.88, 0, 4, 1.0, 1.10, 0.80),
    'stone': (0.78, 0, 1, 0.6, 0.35, 0.30),
    'paint': (0.46, 0, 1, 0.5, 0.10, 0.12),
}
NAMES = list(MATTERS)
OF_MATERIAL = ('wool', 'skin', 'leather', None, 'fur', 'paint', 'wool')


def of(color, material):
    """Number of the matter of a colour. Metals are told apart by their hue."""
    name = getattr(color, 'matter', None)
    if name and getattr(color, 'material', material) == material: return NAMES.index(name)
    if material != 3: return NAMES.index(OF_MATERIAL[material])
    r, g, b = (float(c) for c in color)
    if r - b > 0.14: return NAMES.index('gold' if r > 0.95 and g > 0.80 else 'bronze')
    return NAMES.index('steel' if r + g + b > 1.95 else 'iron')


def written():
    """models/Matter.kt"""
    rows = ''.join(f'        {m[0]}f, {m[2] + 16 * m[1]}f, {m[3]}f, {round(m[4] * 100) + min(m[5], 0.99)}f,   // {i} {n}\n' for i, (n, m) in enumerate(MATTERS.items()))
    return f'''package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

/** What units are made of. Written by tools/models3d/matter.py, which says what the numbers mean. */
internal object Matter {{
    /** Four numbers for each: roughness; its pattern, + 16 for metal; repetitions; strength of its relief in hundredths + that of its depths */
    val TABLE = floatArrayOf(
{rows}    )
}}
'''


if __name__ == '__main__':
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), *'../../core/src/com/unciv/ui/screens/worldscreen/worldmap/map3d/models/Matter.kt'.split('/'))
    with open(path, 'w') as file: file.write(written())

"""What things on units are made of, for the shader with physical materials (UnitMaterials.kt, docs/ios-port/PBR-materials.md, "Units").

    BRONZE = made_of(Metal((0.80, 0.56, 0.30)), 'bronze')      # a colour as before, that now also knows how it mirrors

Without it a colour behaves as its kind usually does: cloth, skin, leather and wood, metal, fur, paint. `geometry.Paint` and its classes stay as they are, and
so do files written before. In a file it is 5 bits above the axis of the pattern.
"""

# Name: how rough (1/16 to 15/16, perceptual, as everywhere in this project), whether metal, and what its colour should be: as on the screen, 0 to 1.
# Colours of metals are those of tools/materials3d/reference.json. Brass, bronze and everything that is not metal: estimates.
KINDS = {
    'iron':        (0.50, True, (0.73, 0.72, 0.71)),
    'steel':       (0.31, True, (0.75, 0.74, 0.72)),
    'mail':        (0.56, True, (0.68, 0.67, 0.66)),
    'bronze':      (0.38, True, (0.88, 0.70, 0.48)),
    'brass':       (0.31, True, (0.93, 0.80, 0.50)),
    'copper':      (0.38, True, (0.96, 0.80, 0.72)),
    'silver':      (0.25, True, (0.97, 0.96, 0.95)),
    'gold':        (0.25, True, (0.98, 0.85, 0.57)),
    'blued':       (0.38, True, (0.35, 0.36, 0.40)),      # gun barrels
    'silk':        (0.50, False, None),
    'wool':        (0.94, False, None),
    'linen':       (0.88, False, None),
    'canvas':      (0.81, False, None),      # sails. Of cloth and paint nothing else may be as rough: the shader knows them by it and lets the sun through
    'leather':     (0.62, False, None),
    'boots':       (0.44, False, None),      # waxed
    'wood':        (0.75, False, None),
    'varnish':     (0.31, False, None),
    'paint':       (0.50, False, None),      # ships and tanks
    'hull paint':  (0.69, False, None),      # weathered, on wooden ships
    'enamel':      (0.31, False, None),      # lacquered armour, new paint
    'wet':         (0.19, False, None),
    'stone':       (0.88, False, None),
    'horn':        (0.38, False, None),
}


def code(name):
    """1 to 15: as rough as code / 16. 16 to 31: metal, as rough as (code - 15) / 16."""
    rough, is_metal, _ = KINDS[name]
    return max(1, min(15, round(rough * 16))) + (15 if is_metal else 0)


def made_of(color, name):
    """The same colour, which knows its material. Keeps its class, and with that its pattern."""
    out = type(color)(color)
    out.__dict__.update(getattr(color, '__dict__', {}))
    out.matter = code(name)
    return out


def rgb(name): return KINDS[name][2]


if __name__ == '__main__':
    for name, (rough, metal, color) in KINDS.items():
        k = code(name)
        assert 1 <= k <= 31 and (k > 15) == metal and abs((k - 15 if metal else k) / 16 - rough) <= 0.04, name
        print(f"{name:10} {k:2}  {'metal' if metal else ''}")

"""Flat picture of some patches, for working on them: color as it is, and lit as a wall (or as a roof or street if it is one). Not shipped."""
import sys
import numpy as np
from PIL import Image, ImageDraw
import bake, maps, shade, patterns, format as fmt


def lit(c, slope, time="day"):
    """slope: degrees from upright; 0 a wall facing the viewer, 90 the ground"""
    a = np.radians(slope)
    t, b, n = np.array((1, 0, 0.)), np.array((0, np.cos(a), -np.sin(a))), np.array((0, np.sin(a), np.cos(a)))
    nn = c["normal"][..., :1] * t + c["normal"][..., 1:2] * b + c["normal"][..., 2:3] * n
    v = shade.norm((0, 0.72, 0.69))
    return shade.light(c["color"], nn, c["rough"], c.get("metal", 0), np.ones(c["mask"].shape), c["ao"], np.broadcast_to(v, nn.shape), time)


ROOFS = ("tile_", "thatch", "slates", "shingles", "stone_slabs", "sheet", "corrugated")
GROUND = ("cobbles", "setts", "flagstones", "brick_paving", "rail_track", "gravel", "dirt_road", "packed_earth", "asphalt")


def slope_of(generator): return 60 if generator.startswith(ROOFS) else 90 if generator.startswith(GROUND) else 0


if __name__ == "__main__":
    every = fmt.load()
    rows = []
    for name in sys.argv[2:] or sorted(every):
        m = every[name]
        b = patterns.BUILDERS[m["pattern"]["generator"]]
        c = maps.compose(m, bake.load(m), b.tiles_up, bake.OVERSAMPLE)
        c["metal"] = c["mask"] * m["metallic"]
        n = 512 // b.columns
        def enc(x): return (np.clip(x, 0, 1)[::-1] * 255).astype(np.uint8)
        part = lambda x: x[:, :1024]
        flat = enc(np.sqrt(part(c["color"])))
        sun = enc(shade.toned(part(lit(c, slope_of(m["pattern"]["generator"])))))
        small = maps.shrink({k: v for k, v in c.items()}, b.rows, b.columns)
        small["metal"] = small["mask"] * m["metallic"]
        t = enc(shade.toned(lit(small, slope_of(m["pattern"]["generator"]))))
        t = np.asarray(Image.fromarray(t).resize((t.shape[1] * 4, t.shape[0] * 4), 0))[:, :1024]
        row = np.full((flat.shape[0] + 14, 3 * 1034, 3), 30, np.uint8)
        for i, im in enumerate((flat, sun, t)): row[14:14 + im.shape[0], i * 1034:i * 1034 + im.shape[1]] = im
        im = Image.fromarray(row); ImageDraw.Draw(im).text((4, 1), name + "   base colour | lit | at the atlas's size", fill=(255, 255, 255)); rows.append(np.asarray(im))
    Image.fromarray(np.concatenate(rows)).save(sys.argv[1])

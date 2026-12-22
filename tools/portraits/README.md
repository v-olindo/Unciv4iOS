# Leader portraits

Every leader is a sitter built by a script: a real head shape, hair strand by strand, clothes and regalia, lit like a studio portrait, rendered, then painted over with a brush filter.
No picture of anyone else's is used. Likeness comes from historical portraits, statues, coins and photos: `REFERENCES.md`.

```bash
git clone --depth 1 https://github.com/makehumancommunity/makehuman      # base head and its shape targets, CC0
python3 -m venv venv && venv/bin/pip install bpy pillow numpy scipy numba       # bpy 5.x is Blender without a window
export MAKEHUMAN=$PWD/makehuman
venv/bin/python build.py --draft --out renders Sejong                     # 600 px, about 40 s with four cores
venv/bin/python build.py --out renders                                   # everyone, 900 px, 1 to 2 min each. Add --shots bust,medal for the relief
venv/bin/python present.py renders                                       # paints them and writes the images of the game, about 4 min
```

| File | What |
| --- | --- |
| `head.py` | The base mesh and its targets: sex, age, ancestry, weight, and named shapes such as `nose-hump`. Finds eyes, mouth, chin |
| `bust.py` | `Bust`: painted skin, lines of age, eyes, brows, beards; `grow`, `hairdo`, `lock`, `braid` for hair; `garment`, `strip`, `ring` to lay clothes and headgear on the body |
| `studio.py` | Blender: meshes, strands, materials, lights, camera, and `medal`, which presses the sitter into a low relief |
| `ornament.py` | Embroidery and inlay, drawn by code |
| `leaders.py` | The sitters, one function each |
| `scenes.py` | The backdrops, one function each |
| `brushwork.py` | The painter: repaints a picture stroke by stroke, large brushes first, small ones in the face |
| `present.py` | Palette, backdrop, round crops, and the relief of the medal |

Units are decimetres, the origin is between the eyes, +x is the sitter's left, +y up, +z forward. Directions on the head or body are `(turn, down)` in degrees: turn 0 is the front, down 0 is straight up.

# Natural wonders, sculpted

Makes `android/assets/Models3D/Landmarks/<name>.bin`, which `Landmarks.kt` draws. All of it is original and computed; nothing is traced, and no photograph goes in.
What each is modelled after, with sources: `docs/ios-port/Natural-wonders.md`.

```bash
python3 -m venv venv && venv/bin/pip install numpy scipy pillow trimesh embreex scikit-image meshoptimizer
venv/bin/python tools/landmarks3d/build.py                 # all, some 10 seconds each; or names: build.py Uluru "Grand Mesa"
venv/bin/python tools/landmarks3d/preview.py out.png Uluru # pictures without the game: from the side, from the south, the two simpler levels
python3 tools/landmarks3d/showcase.py /tmp/w               # a map with all of them, and orders for the camera:
scripts/map3d-camera.sh /tmp/w/scene.txt /tmp/w/moment.orders
```

- `places.py`: one function for each. It gives a map of heights, `carve` (what is taken off or added along the surface: beds, columns, caves, ledges), `surface` (colour, what it is made of, gloss or glow), where it ends, and its plants.
- `sculpt.py`: noise, water that erodes, talus that settles, the solid as a distance volume cut into even triangles however steep it is, light from the sky and the (fixed) sun by ray casting, and simplification that keeps edges of shape and of colour.
- `medals.py`: the round pictures on the card, cut from what `moment.orders` has photographed.
- `build.py`: levels of detail and the file. 26,000 triangles from close by, 5,200 at the usual distance, 900 from high above (see `CLOSE_POINTS` and `USUAL_POINTS` in `Landmarks.kt`). 24 bytes a vertex. No textures.

A new one: a function in `places.py`, an entry in `MODELS`, `build.py <name>`. The game takes the file by the wonder's name; without one it falls back to `NaturalWonders.kt`, and for wonders of mods to their sprite.

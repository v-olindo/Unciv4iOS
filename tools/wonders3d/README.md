# World wonders, modelled in Blender

Each world wonder is a small script, `wonders/<name>.py`, that models it in Blender from nothing: `build()` returns the objects, `NAME` and `SCALE` (units of the map per metre) say what and how large. Everything else is shared.

```bash
git clone --depth 1 https://github.com/makehumancommunity/makehuman      # bodies for statues, CC0
python3 -m venv venv && venv/bin/pip install bpy scipy pillow astc-encoder-py        # bpy 5.x is Blender without a window; needs Python 3.13
export MAKEHUMAN=$PWD/makehuman
venv/bin/python tools/wonders3d/build.py petra --look      # the model, in a minute: build/wonders3d/Petra/look.jpg
venv/bin/python tools/wonders3d/build.py petra --draft     # all steps with small pictures; the assets are left alone
venv/bin/python tools/wonders3d/build.py petra             # for the game, 5 to 10 minutes
venv/bin/python tools/buildings3d/build.py --models        # then, for the simple versions among the buildings
```

| File | |
|---|---|
| `kit.py` | thin names for Blender's tools: box, prism, lathe, pipe, bevel, wear (subdivision and displacement), cuts, voxel sculpting, copies; scaffolds, cranes, heaps; aprons of ground and bushes |
| `matter.py` | materials: Principled BSDFs whose dirt, wear, streaks and moss follow from the shape. Base colours from physicallybased.info where it has them |
| `body.py`, `drape.py` | people for statues: MakeHuman's body on its skeleton, in any pose; garments that fall by Blender's cloth simulation |
| `scans.py`, `scans.json` | openly licensed scans of the real thing, with author and licence |
| `export.py` | fine and simple version, unwrapping, baking with Cycles, levels of detail, files |
| `show.py` | pictures: fine, baked, wires, and all stages side by side |
| `blend/` | the models with their modifiers, to open in Blender. Not shipped |

## How a wonder is made

1. **Look for what exists.** Somebody may have measured the real thing: search Sketchfab for an openly licensed scan. Those in Objaverse (on Hugging Face) are fetched by `scans.py` without an account. CC BY, CC BY-SA, CC0 and the NC ones will do for this game; ND will not. Add it to `scans.json` and to `docs/Credits.md`. A scan is a start: it has ragged edges, holes, the light of its day, and no surroundings.
2. **Look at photographs and plans**, and write down what it is not recognised without.
3. **Model the rest**: what the scan lacks, its setting, how it meets the ground.
4. **One model, two versions.** Modifiers named `fine ...` (bevels, chisel marks, weathering) are only in the fine version, those named `plain ...` only in the simple one. `o["fine only"]`, `o["plain only"]` for whole objects. The fine one is baked onto the simple one: colour, roughness, metal, normals, sky, sun.
5. **Stages.** While it is being built it is shown as far as the work has got, a quarter at a time: stages 1 to 4, and 5 when it is done. `o["from"]`, `o["to"]`; `o["rise"] = [z1, z2, z3, z4]` for what grows upwards, `o["sink"]` for what is carved downwards. Build it as it was really built. All stages share the same two pictures.
6. **It must not look placed.** No slab under it. Ground that belongs to it runs out into that of the city: `o["ground"]` (it ends over the lowest so many metres) or `o["fade"] = [from, to]` (distances from the middle). There the game bends it to the land and lets it end in tongues. Put a path, bushes, rubble or paving where a wall meets the ground.
7. **Look at it in the game**: from the card, at the closest and at the usual zoom.

`o["texels"]`: more of the picture for what matters (faces); `o["bends"]`: unwrap in larger pieces, for bodies and land.

## What went wrong before

- A bush as an object of its own with its modifiers takes 25 MB: hundreds of them ended in 11 GB. `kit.crowns` and `kit.shrubs` melt a few shapes together instead.
- `matrix_world` of something just made is not yet what its location says. Move several together with `kit.moved`.
- Voxel remeshing needs closed shapes: whatever was cut open vanishes. Fill the holes first, as `colossus.py` does.
- Scans may consist of thousands of scraps, which `DECIMATE` cannot reduce. Count the triangles of the simple version before baking; if a scan does not get fewer, make the simple one from a skin around it, as the archer in `terracotta.py`.
- `o.data.materials.clear()` sets all material indices to 0: assign them afterwards.
- Small figures unwrapped face by face have more corners than a mesh may have (65,535): `o["bends"] = 1`.
- Wonders have room for 0.44 by 0.42 units in a city, before they are enlarged by 1.25. What is larger only as turf may reach over that.
- Look at the game's card with several cities at work on the same wonder in view, as happens when players race for it.

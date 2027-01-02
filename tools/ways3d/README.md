# Bridges, fords, portals, quays and a quarry face, modelled in Blender

`bridges.py`, `hills.py`, `coast.py` and `breakwaters.py` model the pieces with bpy: profiles extruded in bmesh, arches and vaults cut out by booleans, rings of wedge stones, bevels, displaced rock. `build.py` joins each piece, bakes
its occlusion with Cycles (over the water, and under a deck for what stands below one), makes a version for far away and packs all of them into `android/assets/Models3D/Ways.bin`.

```bash
python3 -m venv venv && venv/bin/pip install bpy numpy scipy pillow trimesh
venv/bin/python tools/ways3d/build.py                # ten seconds
venv/bin/python tools/ways3d/build.py bridge-span@1  # only tries a piece, writes nothing
venv/bin/python tools/ways3d/build.py --preview sheet.png quay@1 mole@1   # a picture of pieces
```

Helpers for modelling and the packer are those of `tools/tracks3d` and `tools/buildings3d`. When the packer, the strips of the atlas or the materials change, run this again: it writes whichever format the packer has.

- A bridge is put together by `buildings/Bridges.kt`. What is below the deck is modelled for a deck 0.14 above the water, and is stretched to the real height; what is above it never is.
- `@1`, `@5`, `@6` mean from that era on; `EastAsia/` is for that culture only.
- `deck-*` carries the texture of the road or track itself. It is curved like `Ways.HUMP`, and its ends dip under the road: if `HUMP` or `BRIDGE` change in `Ways.kt`, so must `HUMP` and `REACH` in `bridges.py`.
- Pieces of `coast.py` are 0.10 long along x, with the water on the side of -y in Blender (+z in the game), and their top at height 0. `buildings/Waterfront.kt` finds the line, `CityBuilder.harbour` lays them.

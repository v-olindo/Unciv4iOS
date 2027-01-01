# Track furniture, modelled in Blender

Switch stands, buffer stops, level crossings and signals: `pieces.py` models them with bpy (primitives, curves with the profile of a rail, bevel, array, displace and boolean modifiers),
`build.py` bakes their occlusion with Cycles, decimates a version for far away and packs both into `android/assets/Models3D/Tracks.bin`.

```bash
python3 -m venv venv && venv/bin/pip install bpy numpy scipy pillow trimesh
venv/bin/python tools/tracks3d/build.py                       # half a minute
venv/bin/python tools/tracks3d/build.py --preview pieces.png  # rendered in Blender
```

The format and the textures are those of `tools/buildings3d`: when its packer or its strips change, run this again. Pieces replace models of the same name in `Works.bin`; `@6` means from that era on.
What is laid by rule and not modelled as a piece (rails, sleepers, ballast, kerbs of forks): `buildings/TrackWork.kt`, `RoadFork.kt`, see `docs/ios-port/Continuity.md`.

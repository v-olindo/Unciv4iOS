# 3D unit model generator

`python3 tools/models3d/build.py` writes `android/assets/Models3D/Units/*.g3dj`. Standard library only; output is deterministic.

- `geometry.py`: vectors, matrices and the solids models are made of
- `rigs.py`: skeletons and their animation clips, shared by all units of a kind
- `kit.py`: bodies, clothes, weapons and shields
- `units.py`: one short function per model, named like the file it produces: `Unit`, `Unit-Culture` or `Unit-Nation`
- `g3dj.py`: file writer

Authored in metres, facing +z. Kit held in the hands is placed where it should be **in the idle pose**; `Figure.hold` works back to the rest pose.
Everything here is original work. Take real equipment as reference, never another game's models.

Rules for the output (one mesh, vertex colours, team colour in alpha, bone and triangle budgets) are in `docs/ios-port/3D-architecture.md`.

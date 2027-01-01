"""Models a wonder in Blender from nothing and writes it for the game: build.py [names] [--draft] [--blend]

`wonders/<name>.py` has `NAME`, `SCALE` (units of the game per metre) and `build()`, which returns the objects.
"""
import importlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
ASSETS = os.path.join(HERE, "..", "..", "android", "assets", "Models3D", "Wonders")
SHAPES = os.path.join(HERE, "..", "buildings3d", "from_blender")
WORK = os.environ.get("WONDERS_WORK", os.path.join(HERE, "..", "..", "build", "wonders3d"))


def modules():
    return sorted(f[:-3] for f in os.listdir(os.path.join(HERE, "wonders")) if f.endswith(".py") and f != "__init__.py")


def main():
    import bpy
    import export
    import kit
    import show
    names = [a for a in sys.argv[1:] if not a.startswith("-")] or modules()
    draft = "--draft" in sys.argv
    for name in names:
        start = time.time()
        kit.start()
        module = importlib.import_module("wonders." + name)
        objects = [o for o in (module.build() or bpy.context.scene.objects) if not o.get("tool")]
        print(f"{module.NAME}: modelled in {time.time() - start:.0f} s, {len(objects)} objects", flush=True)
        os.makedirs(os.path.join(WORK, module.NAME), exist_ok=True)
        if "--blend" in sys.argv or not draft:
            # The model itself, with its modifiers, for whoever wants to open it. Not shipped.
            bpy.context.preferences.filepaths.save_version = 0
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "blend", module.NAME + ".blend"), compress=True, copy=True)
        views = getattr(module, "VIEWS", ((0, 12), (40, 20), (180, 12), (-60, 34)))
        if "--look" in sys.argv:
            show.fine([o for o in objects if o.get("to", 5) >= 5], os.path.join(WORK, module.NAME, "look.jpg"), views, 640, 24)
            continue
        fine, passing, plain, cost = export.make(module.NAME, objects, module.SCALE, os.path.join(WORK, "draft") if draft else ASSETS, os.path.join(WORK, "draft") if draft else SHAPES, WORK,
                                        side=1024 if draft and "--full" in sys.argv else 512 if draft else getattr(module, "SIDE", 1024), reach=getattr(module, "REACH", None), close=getattr(module, "CLOSE", 18000), usual=getattr(module, "USUAL", 4500))
        show.both(fine, passing, plain, os.path.join(WORK, module.NAME), views, module.NAME)
        with open(os.path.join(WORK, module.NAME, "cost.json"), "w") as f: json.dump(cost, f)
        print(f"{module.NAME}: {time.time() - start:.0f} s in all", flush=True)


if __name__ == "__main__": main()

"""What every family of buildings does when it is run: build, bake, save, draw"""
import os
import sys
import time
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
import craft      # noqa: E402
import export     # noqa: E402
import look       # noqa: E402


def main(family, models):
    folder = sys.argv[sys.argv.index("-p") + 1] if "-p" in sys.argv else None
    only = sys.argv[sys.argv.index("-o") + 1].split(",") if "-o" in sys.argv else None
    done = {}

    def pictures(name, level, thing, source, fuzz):
        if not folder: return
        file = os.path.join(folder, name.replace("/", "_"))
        for o in bpy.context.scene.objects: o.hide_render = False
        if "-q" in sys.argv:            # a quick look while modelling
            look.shoot(file + ("-near.png" if level == craft.NEAR else "-far.png"), [thing], size=(700, 560) if level == craft.NEAR else (350, 280), samples=10)
            return
        if level == craft.NEAR:
            look.bakes(file + "-bakes.png", export.LAST)
            if source: look.shoot(file + "-high.png", [source] + fuzz)
            look.shoot(file + "-near.png", [thing])
            look.shoot(file + "-wire.png", [thing], wires=True)
        else: look.shoot(file + "-far.png", [thing], size=(450, 360))

    kept = []
    for name, make in models.items():
        if only and not any(o in name for o in only): continue
        start = time.time()
        done[name] = export.build(name, make, pictures)
        print(f"{name:30} {len(done[name][1]['tri']):5} near {len(done[name][0]['tri']):4} far  {time.time() - start:.1f} s", flush=True)
    if only:
        if "-u" in sys.argv: export.save(family, done, others=True)          # these anew, the rest of the file as it is; the .blend file is not written
        return done
    export.save(family, done)
    # The scene as a file to open in Blender: all models at the near level side by side, parts not joined
    craft.reset(); craft.L.at = craft.NEAR
    x = 0
    for name, make in models.items():
        group = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(group)
        parts = make()
        wide = max((t.matrix_world @ __import__("mathutils").Vector(c)).x for t in parts for c in t.bound_box) * 2.2
        for t in parts:
            t.location.x = x + wide / 2
            for c in list(t.users_collection): c.objects.unlink(t)
            group.objects.link(t)
        x += wide
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(export.HERE, family + ".blend"), compress=True)
    return done

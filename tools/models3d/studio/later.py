"""
Units with versions for several peoples. Like unit.py, which does the work, with the version behind a dot:
  blender/bin/python studio/later.py pikeman.Europe 0|1|2|join|edited
A family file (pikeman.py) has version(name) → what unit.py expects of a module: MODEL, ALSO, COUNT, SLOTS, BONES, LARGER, build, pieces, held, rigged, actions.
"""
import os
import sys
import types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib


def load(name):
    """Puts the version where unit.py looks for a module of that name"""
    family, people = name.split('.')
    module = types.ModuleType(name)
    module.__dict__.update(importlib.import_module(family).version(people))
    import drills
    import wear
    drills.UNIT = name
    plain = module.build
    def build(k=0):
        made = plain(k)
        wear.lived(*made[:3], seed=k + len(name), mud=(0.55, 0.45, 0.60)[k % 3])
        return made
    module.build = build
    sys.modules[name] = module
    return module


def only(low, tall, image, reach):
    """Bakes what shines by itself from [tall] onto [low], as maps.bake() does the rest"""
    import bpy
    scene = bpy.context.scene
    m = bpy.data.materials['baked']
    node = m.node_tree.nodes['target']
    was, slots = list(low.data.materials), [p.material_index for p in low.data.polygons]
    low.data.materials.clear()
    low.data.materials.append(m)
    bpy.ops.object.select_all(action='DESELECT')
    for t in tall: t.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    others = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and o is not low and o not in tall]
    for o in others: o.hide_render = True
    node.image, scene.cycles.samples = image, 2
    bpy.ops.object.bake(type='EMIT', use_selected_to_active=True, cage_extrusion=reach, max_ray_distance=reach * 2.2, margin=0, use_clear=False, target='IMAGE_TEXTURES')
    for o in others: o.hide_render = False
    low.data.materials.clear()
    for x in was: low.data.materials.append(x)
    low.data.polygons.foreach_set('material_index', slots)


kept = {}  # the pictures of the person that is being baked


def cleanly():
    """
    Pieces are baked one after the other into one atlas, and the margin that each bake adds around its islands goes over the edges of those that are there already: dark slits along
    seams. So nothing gets a margin until all is baked; then whatever no piece has written to takes the colour next to it.
    """
    import numpy as np
    import bpy
    import maps
    NOBODY = (1.0, 0.0, 1.0)
    pictures, pixels, bake = maps.pictures, maps.pixels, maps.bake
    free = {}
    import wear
    def marked(size, name):
        out = pictures(size, name)
        out['colour'].generated_color = (*NOBODY, 1)
        out['own'] = bpy.data.images.new(f'{name} own', size, size, alpha=False)
        out['own'].colorspace_settings.name = 'Non-Color'
        out['own'].generated_color = (0, 0, 0, 1)
        kept['pictures'] = out
        return out
    def filled(image):
        a = pixels(image)
        if image.name.endswith('colour'): free['mask'] = (abs(a - np.array(NOBODY)) < 0.004).all(2) | (a < 0.006).all(2)  # black: a ray that met nothing
        empty = free['mask'].copy()
        a = a.copy()
        for _ in range(12):
            total, count = np.zeros_like(a), np.zeros(empty.shape)
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                near, its = np.roll(a, (dy, dx), (0, 1)), ~np.roll(empty, (dy, dx), (0, 1))
                total += near * its[:, :, None]
                count += its
            new = empty & (count > 0)
            a[new] = total[new] / count[new][:, None]
            empty &= ~new
        a[empty] = (0.2, 0.15, 0.1) if image.name.endswith('colour') else (0.5, 0.5, 1) if image.name.endswith('normal') else (1, 1, 1)
        return a
    def exact(*args, **how):
        part, tall, out = args[:3]
        real = bpy.ops.object.bake
        class Bare:
            def __getattr__(self, n): return (lambda **k: real(**{**k, 'margin': 0})) if n == 'bake' else getattr(bpy.ops.object, n)
        class Ops:
            object = Bare()
            def __getattr__(self, n): return getattr(bpy.ops, n)
        class Blender:
            ops = Ops()
            def __getattr__(self, n): return getattr(bpy, n)
        maps.bpy = Blender()
        try: bake(*args, **how)
        finally: maps.bpy = bpy
        # Once more for what keeps its own colour on a piece in the nation's: white there, black elsewhere
        team = part.data.attributes.get('team')
        if not team or not len(team.data) or min(d.value for d in team.data) > 0.75: return
        mine = {m.name: m for t in tall for m in t.data.materials if m}
        if not any(wear.keeps(m) for m in mine.values()): return
        flat = {}
        for white in (True, False):
            m = flat[white] = bpy.data.materials.new('flat')
            m.use_nodes = True
            m.node_tree.nodes.clear()
            light, end = m.node_tree.nodes.new('ShaderNodeEmission'), m.node_tree.nodes.new('ShaderNodeOutputMaterial')
            light.inputs[0].default_value = (1, 1, 1, 1) if white else (0, 0, 0, 1)
            m.node_tree.links.new(light.outputs[0], end.inputs[0])
        before = [(t, [s for s in t.data.materials]) for t in tall]
        for t, all_ in before:
            for i, m in enumerate(all_):
                if m: t.data.materials[i] = flat[wear.keeps(m)]
        try: only(part, tall, out['own'], args[3] if len(args) > 3 else how.get('reach', 0.01))
        finally:
            for t, all_ in before:
                for i, m in enumerate(all_): t.data.materials[i] = m
            for m in flat.values(): bpy.data.materials.remove(m)
    maps.pictures, maps.pixels, maps.bake = marked, filled, exact


def main(name, what):
    import numpy as np
    load(name)
    cleanly()
    import unit, export
    # Kinds of matter.py that nobody needed before
    export.SORTS.update(silk=0, boots=2, varnish=2, blued=3, paint=5, enamel=5)
    plain = unit.open_file
    def open_file(name, armature, people, common):
        """With what takes the nation's colours, for film.py"""
        plain(name, armature, people, common)
        for k, d in enumerate(people):
            mesh = unit.bpy.data.meshes[f'{name} {k + 1}']
            mesh.attributes.new('team', 'FLOAT', 'FACE').data.foreach_set('value', d['near_team'][d['near_faces']].astype('f4'))
            if 'own' not in d: continue
            image = unit.bpy.data.images.new(f'{mesh.name} own', *d['own'].shape[::-1])
            image.colorspace_settings.name = 'Non-Color'
            image.pixels.foreach_set(np.repeat(d['own'][:, :, None], 4, 2).astype('f4').ravel())
            image.file_format = 'JPEG'
            image.pack()
            node = mesh.materials[0].node_tree.nodes.new('ShaderNodeTexImage')
            node.name, node.image = 'own', image
        unit.bpy.ops.wm.save_as_mainfile(filepath=f'{unit.BLENDS}/{name}.blend', compress=True)
    unit.open_file = open_file
    if what in ('join', 'edited'):
        # What keeps its own colour is see-through in the picture, see MODEL_FRAGMENT in Map3DShaders.kt
        people = [np.load(f'{unit.WORK}/{name}{k}.npz') for k in range(unit.load(name).COUNT)]
        ktx = export.ktx
        def masked(path, picture):
            if all('own' in d for d in people) and not path.endswith('-relief.ktx'):
                from PIL import Image
                own = np.concatenate([d['own'] for d in people], 1)[::-1]
                picture = picture.convert('RGB')
                picture.putalpha(Image.fromarray((255 - np.clip(own, 0, 1) * 255).astype(np.uint8)).resize(picture.size, Image.BOX))
            ktx(path, picture)
        export.ktx = masked
        unit.join(name, what == 'edited')
    else:
        unit.person(name, int(what))
        path = f'{unit.WORK}/{name}{what}.npz'
        d = dict(np.load(path))
        own = unit.maps.pixels(kept['pictures']['own'])[:, :, 0]
        d['own'] = own.astype(np.float16)
        np.savez_compressed(path, **d)


if __name__ == '__main__': main(sys.argv[1], sys.argv[2])

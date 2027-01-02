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
    import armoury
    import drills
    import wear
    drills.UNIT = name
    plain = module.build
    def build(k=0):
        made = plain(k)
        armoury.Soldier.last.finish()
        wear.lived(*made[:3], seed=k + len(name), mud=(0.55, 0.45, 0.60)[k % 3])
        return made
    module.build = build
    import json
    places = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'places.json')))
    if name in places: module.SLOTS = [tuple(p) for p in places[name]]  # where they stand so that nobody meets a neighbour's weapon, found by `better`
    module.__dict__.setdefault('SIDE', 1024)  # four places of it for each pixel of the game: a ray a pixel makes dots of rings, studs and weaves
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


def with_own():
    """Bakes one more picture beside those of maps.py: what keeps its own colour on a piece in the nation's, white there and black elsewhere"""
    import numpy as np
    import bpy
    import maps
    import wear
    pictures, bake, filled = maps.pictures, maps.bake, maps.filled
    def marked(size, name):
        out = pictures(size, name)
        out['own'] = bpy.data.images.new(f'{name} own', size, size, alpha=False)
        out['own'].colorspace_settings.name = 'Non-Color'
        out['own'].generated_color = (0, 0, 0, 1)
        kept['pictures'] = out
        return out
    def remembered(a, known, owner, *more):
        kept['known'] = known, owner
        return filled(a, known, owner, *more)
    def both(*args, **how):
        part, tall, out, reach = args[:4]
        # unit.beneath() has pushed covered layers inwards by up to 14 mm: rays start farther out, or they would begin inside of the cloth and see its back
        args = (part, tall, out, reach + 0.012 if reach >= 0.010 else reach)
        # The skin that renders show is a part of the skin that is baked, in the same place: it would throw its shade on it, half of all light
        twin = bpy.data.objects.get('skin shown')
        twin = twin if twin and twin not in tall and any(t.name.startswith('low skin') for t in tall) else None
        if twin: twin.hide_render = True
        bake(*args, **{'samples': 5, **how})
        if twin: twin.hide_render = False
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
        try: only(part, tall, out['own'], args[3])
        finally:
            for t, all_ in before:
                for i, m in enumerate(all_): t.data.materials[i] = m
            for m in flat.values(): bpy.data.materials.remove(m)
    widen = maps.widen
    maps.widen = lambda thing, side: widen(thing, side, 1.6 * side / 640)
    maps.pictures, maps.bake, maps.filled = marked, both, remembered


def light(d, low):
    """Eyes lie in sockets that are modelled and shaded already, and some thin things (bows, bolts, piping) in the shade of what they lie on: the least that such a thing gets"""
    import numpy as np
    import maps
    names = [str(n).replace('low ', '').split('.')[0] for n in d['names']]
    least = [0.55 if n == 'eyes' else 0.85 if n in ('prod', 'bolt', 'piping', 'staff') or 'shield' in n and n != 'shield back' else 0.0 for n in names]
    (low.data.attributes.get('piece') or low.data.attributes.new('piece', 'INT', 'FACE')).data.foreach_set('value', d['near_owner'].astype('i4'))
    on = maps.coverage(low, d['hollow'].shape[0])
    floor = np.where(on >= 0, np.array(least, np.float32)[np.maximum(on, 0)], 0)
    d['hollow'] = np.maximum(d['hollow'], floor[:, :, None]).astype(d['hollow'].dtype)


def facing_out(path):
    """What is seen cannot face away. Where a tall mesh was inside out, or a ray began within it, its normal is turned round"""
    import numpy as np
    d = dict(np.load(path))
    n = d['normal'] * 2 - 1
    back = n[:, :, 2] < 0
    if back.sum() < 50: return
    print('normals turned round:', int(back.sum()))
    n[back] *= -1
    d['normal'] = (n + 1) / 2
    np.savez_compressed(path, **d)


def as_in_game(unit):
    """The file in blend/ has the pictures as the phone gets them, or renders made from it would promise too much"""
    for image in list(unit.bpy.data.images):
        if not image.size[0]: continue
        side = unit.PICTURE if image.name.endswith(('colour', 'own')) else unit.RELIEF
        if image.size[0] <= side: continue
        image.scale(side, side)
        image.pack()


def main(name, what):
    import numpy as np
    load(name)
    import unit, export
    if what in ('together', 'better'):  # do the three meet each other? and where they would have to stand not to
        import together
        people, u = [together.swept(name, k) for k in range(3)], unit.load(name)
        together.told(name, people, u.SLOTS, together.LOOSE)
        if what == 'better': together.told(name, people, together.better(people, u.SLOTS, together.LOOSE), together.LOOSE)
        return
    if what in ('clash', 'layers'):  # the tests of everybody in the studio
        import clash, layers
        for k in range(3): dict(clash=clash, layers=layers)[what].check(name, k)
        return
    with_own()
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
        as_in_game(unit)
        unit.bpy.ops.wm.save_as_mainfile(filepath=f'{unit.BLENDS}/{name}.blend', compress=True)
    unit.open_file = open_file
    if what in ('join', 'edited'):
        # What keeps its own colour is see-through in the picture, see MODEL_FRAGMENT in Map3DShaders.kt
        for k in range(unit.load(name).COUNT): facing_out(f'{unit.WORK}/{name}{k}.npz')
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
        if unit.DRAFT: return
        import maps
        path = f'{unit.WORK}/{name}{what}.npz'
        d = dict(np.load(path))
        own = maps.filled(maps.pixels(kept['pictures']['own']), *kept['known'])[:, :, 0]
        d['own'] = own.astype(np.float16)
        light(d, unit.bpy.data.objects['low'])
        np.savez_compressed(path, **d)
        facing_out(path)


if __name__ == '__main__': main(sys.argv[1], sys.argv[2])

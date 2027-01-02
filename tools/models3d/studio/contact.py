"""
Contact sheets of a finished machine, to look its actions through: blender/bin/python studio/contact.py onager out-folder
  <out>/<unit>-actions.jpg   every clip at its key frames from the front, the side and above
  <out>/<unit>-hands.jpg     every hand that holds something, from near, at two moments of each clip
The near mesh with its pictures. Where hands hold something is what stage.py wrote down for the grip test.
"""
import json
import math
import os
import subprocess
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

MOMENTS = dict(idle=3, attack=6, reload=9, walk=4, settle=6, hit=3, die=4, rest=1)
VIEWS = (('front', 0, 12), ('side', 90, 12), ('above', 90, 80))
PREFIX = ('', 'b_', 'c_', 'd_')


def moments(d, clip):
    times = d['times_' + clip]
    n = MOMENTS.get(clip, 4)
    if clip in ('idle', 'walk'): return [float(times[-1]) * i / n for i in range(n)]
    if clip == 'rest': return [0.0]
    out = [float(times[-1]) * i / (n - 1) for i in range(n)]
    if clip == 'attack': out[min(range(n), key=lambda i: abs(out[i] - times[-1] * 5 / 9))] = float(times[-1]) * 5 / 9 - 0.004  # as the shot leaves
    return out


def stage_of(d, name):
    """(what sets the mesh to a moment, what takes a picture)"""
    import bpy
    from mathutils import Vector
    from film import posed, scene
    from works import WORK
    thing = scene(d, 'near', f'{WORK}/{name}')
    s = bpy.context.scene
    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    camera.data.type, camera.data.clip_start = 'ORTHO', 0.01
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy, sun.data.angle = 3.4, 0.06
    world = bpy.data.worlds.new('sky')
    s.world = world
    world.use_nodes = True
    sky = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
    sky.inputs[0].default_value, sky.inputs[1].default_value = (0.60, 0.70, 0.85, 1), 0.75
    for o in (camera, sun): s.collection.objects.link(o)
    s.camera, s.render.engine, s.cycles.samples, s.cycles.use_denoising = camera, 'CYCLES', 10, True
    s.view_settings.view_transform = 'Standard'
    s.render.image_settings.file_format = 'JPEG'
    def pose(clip, t):
        p = posed(d, clip, t)
        thing.data.vertices.foreach_set('co', np.stack((p[:, 0], -p[:, 2], p[:, 1]), 1).astype(np.float32).ravel())
        thing.data.update()
    def shoot(file, at, yaw, pitch, wide, size):
        yaw, pitch = math.radians(yaw), math.radians(pitch)
        way = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
        camera.location, camera.rotation_euler = Vector(at) + way * 12, way.to_track_quat('Z', 'Y').to_euler()
        camera.data.ortho_scale = wide
        sun.rotation_euler = (math.radians(48), 0, yaw + math.radians(40))
        s.render.resolution_x, s.render.resolution_y = size
        s.render.filepath = file
        bpy.ops.render.render(write_still=True)
    return pose, shoot


def actions(name, out, part, folder):
    from film import posed
    from works import WORK
    d = dict(np.load(f'{WORK}/{name}-film.npz'))
    clips = [c for c in MOMENTS if 'times_' + c in d]
    pose, shoot = stage_of(d, name)
    # What stands above the ground at any moment but the fall, so that nothing leaves the frame and nothing is lost in it
    seen = np.concatenate([p[p[:, 1] > -0.1] for p in (posed(d, c, t) for c in clips if c != 'die' for t in moments(d, c))])
    lo, hi = np.percentile(seen, 0.15, 0), np.percentile(seen, 99.85, 0)
    size = (232, 180)
    middle = ((lo[0] + hi[0]) / 2, -(lo[2] + hi[2]) / 2, (lo[1] + hi[1]) / 2)
    across = dict(front=(hi[0] - lo[0], hi[1] - lo[1]), side=(hi[2] - lo[2], hi[1] - lo[1]), above=(hi[2] - lo[2], hi[0] - lo[0]))
    wides = {v: max(w, h * size[0] / size[1]) * 1.12 + 0.05 for v, (w, h) in across.items()}
    jobs = [(c, i, t, v) for c in clips for i, t in enumerate(moments(d, c)) for v in VIEWS]
    for n, (clip, i, t, (view, yaw, pitch)) in enumerate(jobs):
        if n * 4 // len(jobs) != part: continue
        pose(clip, t)
        shoot(f'{folder}/{clip}-{view}-{i}-{t:.2f}.jpg', middle, yaw, pitch, wides[view], size)


def hands(name, out, part, folder):
    from film import posed
    from works import WORK
    d = dict(np.load(f'{WORK}/{name}-film.npz'))
    names = [str(n) for n in d['names']]
    pose, shoot = stage_of(d, name)
    jobs = []
    for clip in MOMENTS:
        file = f'{WORK}/{name}-grips-{clip}.json'
        if not os.path.exists(file): continue
        for hand, (_, _, _, _, times) in sorted(json.load(open(file)).items()):
            for share in ((0.25, 0.75) if len(times) > 3 else (0.5,)): jobs.append((clip, hand, times[int((len(times) - 1) * share)]))
    for n, (clip, hand, t) in enumerate(jobs):
        if n * 4 // len(jobs) != part: continue
        k, side = hand.split()
        pose(clip, t)
        i, j = names.index(PREFIX[int(k)] + 'hand' + side), names.index(PREFIX[int(k)] + 'torso')
        m = int(np.argmin(abs(d['times_' + clip] - t)))
        x, y, z = d['at_' + clip][m][i]
        ahead = d['turns_' + clip][m][j] @ np.array((0, 0, 1.0))  # where his chest faces
        facing = math.degrees(math.atan2(ahead[0], ahead[2]))
        # From before him, a little to the side of the hand, or from wherever else nothing stands in the way
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        mesh = posed(d, clip, t)
        tree = BVHTree.FromPolygons([Vector((a, -c, b)) for a, b, c in mesh], d['near_triangles'].tolist())
        aim, side_ = Vector((x, -z, y)), -38 if side == 'R' else 38
        def open_(yaw, pitch):
            a, b = math.radians(yaw), math.radians(pitch)
            way = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
            spots = [Vector((0, 0, 0)), *(Vector(w) * 0.035 for w in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 1, 0), (0, -1, 0)))]
            return sum(tree.ray_cast(aim + s + way * 0.075, way, 6.0)[0] is None for s in spots)
        ways = [(facing + turn, pitch) for pitch in (24, 45, 65) for turn in (side_, 0, side_ * 2.3, -side_, side_ * 3.5, 180)]
        yaw, pitch = max(ways, key=lambda w: open_(*w) - 0.01 * ways.index(w))
        shoot(f'{folder}/hand-{n:03}-{clip}-{hand.replace(" ", "")}-{t:.2f}.jpg', tuple(aim), yaw, pitch, 0.62, (230, 230))


if __name__ == '__main__':
    name, out = sys.argv[1:3]
    if 'PART' in os.environ: {'actions': actions, 'hands': hands}[os.environ['WHAT']](name, out, int(os.environ['PART']), os.environ['FOLDER'])
    else:
        for what in ('actions', 'hands'):
            folder = tempfile.mkdtemp()
            for r in [subprocess.Popen([sys.executable, __file__, name, out], env=dict(os.environ, PART=str(i), FOLDER=folder, WHAT=what), stdout=subprocess.DEVNULL) for i in range(4)]: r.wait()
            files = sorted(os.listdir(folder))
            if not files: continue
            if what == 'hands':
                subprocess.run(['montage', *sum((['-label', '{1} {2}  {3} s'.format(*f[:-4].split('-')[1:] and ('', *f[:-4].split('-')[2:])), f'{folder}/{f}'] for f in files), []), '-pointsize', '11', '-tile', '8x', '-geometry', '+2+2', f'{out}/{name}-hands.jpg'])
                continue
            # Each clip a block of three rows, the blocks side by side as they fit
            from PIL import Image, ImageDraw
            tile, title, wide = (234, 182), 18, 11
            blocks, lines, used = [], [[]], 0
            for clip in MOMENTS:
                n = len([f for f in files if f.startswith(f'{clip}-side-')])
                if n: blocks.append((clip, n))
            for clip, n in blocks:
                if used + n > wide: lines, used = lines + [[]], 0
                lines[-1].append((clip, n, used))
                used += n
            sheet = Image.new('RGB', (wide * tile[0], len(lines) * (3 * tile[1] + title + 6)), 'white')
            pen = ImageDraw.Draw(sheet)
            for l, line in enumerate(lines):
                top = l * (3 * tile[1] + title + 6)
                for clip, n, left in line:
                    for r, (view, *_) in enumerate(VIEWS):
                        for f in (f for f in files if f.startswith(f'{clip}-{view}-')):
                            i, t = int(f.split('-')[2]), f.split('-')[3][:-4]
                            sheet.paste(Image.open(f'{folder}/{f}'), ((left + i) * tile[0], top + title + r * tile[1]))
                            if r == 0: pen.text(((left + i) * tile[0] + 4, top + 4), f'{clip}  {t} s', 'black')
            sheet.save(f'{out}/{name}-actions.jpg', quality=84)
        print(out, name)

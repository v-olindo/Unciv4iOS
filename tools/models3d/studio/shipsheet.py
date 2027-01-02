"""
Two sheets to look a ship's actions over: shipsheet.py <name> <out folder> <slug>
<slug>-actions.jpg: every clip at key frames from ahead, from the side and from above. <slug>-hands.jpg: one of each kind of crewman from near, turned to his hands, once as he begins and once half way.
Reads blend/<name>.blend (what the phone draws).
"""
import json
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw, ImageFont
import crew
import look
import shiplook
from shipyard import BLENDS

CELL, HAND = (400, 250), (400, 360)
# What a clip is for
TITLES = {'idle': 'lying to', 'walk': 'under way', 'attack': 'fighting', 'hit': 'struck', 'die': 'going down (the hull itself: Sinking.kt)'}


def write(sheet, x, y, text):
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14)
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((x + 4, y + 4, x + 12 + draw.textlength(text, font=font), y + 23), fill=(0, 0, 0))
    draw.text((x + 8, y + 5), text, fill=(235, 235, 235), font=font)


def main(name, folder, slug):
    bpy.ops.wm.open_mainfile(filepath=f'{BLENDS}/{name}.blend')
    scene, thing = bpy.context.scene, bpy.data.objects[name]
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    scene.world = None
    scene.render.use_persistent_data = True
    def pose(clip, frame):
        action = bpy.data.actions[clip]
        rig.animation_data.action = action
        if action.slots: rig.animation_data.action_slot = action.slots[0]
        scene.frame_set(frame)
    def places():
        now = thing.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        at = np.zeros(len(now.vertices) * 3, np.float32)
        now.vertices.foreach_get('co', at)
        return at.reshape(-1, 3)
    temp = f'{folder}/{slug}-cell.png'
    pose('idle', 0)
    at = places()
    low, high = at.min(0), at.max(0)
    sea = shiplook.water()
    middle = Vector((0, float(low[1] + high[1]) / 2, float(high[2]) * 0.45))
    long, wide, tall = float(high[1] - low[1]), float(high[0] - low[0]), float(high[2])
    k = CELL[1] / CELL[0]
    views = (('ahead', 12, 10, max(tall * 1.15, wide * k * 1.25)), ('side', 90, 7, max(long * k * 1.1, tall * 1.15)), ('above', 90, 82, max(long * k * 1.1, wide * 1.2)))
    clips = [c for c in TITLES if c in bpy.data.actions]
    sheet = Image.new('RGB', (CELL[0] * 6, CELL[1] * len(clips) * 2), (20, 22, 26))
    # Four key frames of each, two to a row
    for r, clip in enumerate(clips):
        last = int(bpy.data.actions[clip].frame_range[1])
        for j in range(4):
            frame = round(last * (j / 4 if clip in ('idle', 'walk') else (j + 0.5) / 4))
            pose(clip, frame)
            for v, (title, yaw, pitch, size) in enumerate(views):
                shiplook.shoot(temp, middle, yaw, pitch, size, CELL, 6)
                x, y = (j % 2 * 3 + v) * CELL[0], (r * 2 + j // 2) * CELL[1]
                sheet.paste(Image.open(temp).convert('RGB'), (x, y))
                write(sheet, x, y, f'{TITLES[clip]}, {frame / 30:.2f} s, from {title}')
    sheet.save(f'{folder}/{slug}-actions.jpg', quality=82)

    # Hands
    sea.hide_render = True
    things = json.loads(thing.data['things'])
    owner = np.zeros(len(thing.data.polygons), np.int32)
    thing.data.attributes['instance'].data.foreach_get('value', owner)
    tris = np.zeros(len(thing.data.polygons) * 3, np.int32)
    thing.data.polygons.foreach_get('vertices', tris)
    tris = tris.reshape(-1, 3)
    rest = np.zeros(len(thing.data.vertices) * 3, np.float32)
    thing.data.vertices.foreach_get('co', rest)
    rest = rest.reshape(-1, 3)
    kinds = {}
    for i, t in enumerate(things):
        # One in the middle of those that are alike
        if t[4] and not t[3]: kinds.setdefault(t[0], []).append(i)
    cells = []
    for called, all_ in kinds.items():
        i = all_[len(all_) // 2]
        held = crew.grips(things[i][4][0], things[i][4][1])
        m = Matrix(things[i][1])
        flip = -1 if things[i][2] else 1
        mine = np.unique(tris[owner == i])
        corners = {}
        for side, p in held.items():
            p = m @ p
            p.x *= flip
            corners[side] = int(mine[np.argmin(np.linalg.norm(rest[mine] - np.array(p), axis=1))])
        for clip, share in (('walk', 0.0), ('attack', 0.5)):
            frame = round(bpy.data.actions[clip].frame_range[1] * share)
            pose(clip, frame)
            now = places()
            hands = [Vector(now[c]) for c in corners.values()]
            at = sum(hands, Vector()) / len(hands)
            trunk = Vector(now[mine].mean(0))
            # From where both hands are seen: nothing may stand between them and the camera, his own body included
            all_ = BVHTree.FromPolygons([Vector(p) for p in now], [tuple(int(v) for v in t) for t in tris])
            best = None
            for pitch in (24, 40, 58, 8):
                for turn in (48, -48, 75, -75, 20, -20, 110, -110):
                    yaw = math.degrees(math.atan2((at - trunk).x, -(at - trunk).y)) + turn
                    a, b = math.radians(yaw), math.radians(pitch)
                    to = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
                    free = sum(all_.ray_cast(h + to * 0.10, to, 1.0)[0] is None for h in hands)
                    if best is None or free > best[0]: best = (free, yaw, pitch)
            _, yaw, pitch = best
            look.sky()
            camera = scene.camera
            a, b = math.radians(yaw), math.radians(pitch)
            to = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
            aim = at.lerp(trunk, 0.35)
            camera.data.type, camera.data.ortho_scale = 'ORTHO', 1.5
            camera.data.clip_start, camera.data.clip_end = 0.01, 400
            camera.location, camera.rotation_euler = aim + to * 1.15, to.to_track_quat('Z', 'Y').to_euler()
            s = scene.render
            s.resolution_x, s.resolution_y, s.filepath = *HAND, temp
            scene.cycles.samples = 12
            bpy.ops.render.render(write_still=True)
            cells.append((Image.open(temp).convert('RGB'), f'{called}, {TITLES[clip]}'))
    across = 6
    sheet = Image.new('RGB', (HAND[0] * across, HAND[1] * math.ceil(len(cells) / across)), (20, 22, 26))
    for n, (image, text) in enumerate(cells):
        x, y = n % across * HAND[0], n // across * HAND[1]
        sheet.paste(image, (x, y))
        write(sheet, x, y, text)
    sheet.save(f'{folder}/{slug}-hands.jpg', quality=84)
    os.remove(temp)


if __name__ == '__main__': main(*sys.argv[1:])

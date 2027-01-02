"""
A clip of a ship as the phone draws her, seen from a fixed place, as a film and as a sheet of key frames:
  shipfilm.py <name> <clip> <out.gif> <yaw:pitch:metres:x:y:z> [width height frames samples]
  shipfilm.py <name> <clip> <out.jpg> <yaw:pitch:metres:x:y:z> [width height frames samples]     a sheet of that many frames, four in a row
No perspective. Light as in shipproof.py ($SKY, $SUN). Films need ffmpeg and gifsicle.
"""
import math
import os
import subprocess
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont
import shiplook
import shipproof
from shipyard import BLENDS, FPS


def main(name, clip, out, view, width=900, height=420, frames=24, samples=12):
    width, height, frames, samples = int(width), int(height), int(frames), int(samples)
    bpy.ops.wm.open_mainfile(filepath=f'{BLENDS}/{name}.blend')
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    act = bpy.data.actions[next(a.name for a in bpy.data.actions if a.name.split('.')[0] == clip)]
    rig.animation_data.action = act
    if act.slots: rig.animation_data.action_slot = act.slots[0]
    shiplook.water()
    shipproof.light(0.8)
    yaw, pitch, tall, x, y, z = (float(v) for v in view.split(':'))
    shipproof.sun(yaw, 40, 45)
    camera = bpy.data.objects.new('film', bpy.data.cameras.new('film'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    a, b = math.radians(yaw), math.radians(pitch)
    away = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
    camera.data.type, camera.data.ortho_scale, camera.data.clip_end = 'ORTHO', tall * max(1.0, width / height), 1000
    camera.location, camera.rotation_euler = Vector((x, y, z)) + away * 150, away.to_track_quat('Z', 'Y').to_euler()
    if pitch > 89: camera.rotation_euler = (0, 0, math.radians(90))  # from above, the bow to the left
    r = scene.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage = 'CYCLES', width, height, 100
    r.image_settings.file_format = 'PNG'
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = samples, True, 'CPU'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    seconds = act['seconds']
    with tempfile.TemporaryDirectory() as folder:
        paths = []
        for i in range(frames):
            at = seconds * FPS * i / frames
            scene.frame_set(int(at), subframe=at % 1)
            r.filepath = f'{folder}/{i:03d}.png'
            bpy.ops.render.render(write_still=True)
            paths.append(r.filepath)
        if out.endswith('.gif'):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(frames / seconds), '-i', f'{folder}/%03d.png', '-filter_complex', 'split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=none', f'{folder}/film.gif'], check=True)
            subprocess.run(['gifsicle', '-O3', '--lossy=90', '--loopcount=forever', f'{folder}/film.gif', '-o', out], check=True)
            return
        rows = math.ceil(frames / 4)
        sheet = Image.new('RGB', (4 * (width + 6), rows * (height + 28)), (255, 255, 255))
        font = ImageFont.load_default(18)
        for i, p in enumerate(paths):
            at = (i % 4 * (width + 6), i // 4 * (height + 28))
            sheet.paste(Image.open(p).convert('RGB'), (at[0], at[1] + 24))
            ImageDraw.Draw(sheet).text((at[0] + 4, at[1] + 2), f'{seconds * i / frames:.2f} s', (0, 0, 0), font)
        sheet.save(out, quality=88)


if __name__ == '__main__': main(*sys.argv[1:])

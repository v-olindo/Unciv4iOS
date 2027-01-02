"""All clips of a unit, checked: how far its wrists bend, turn and reach in any frame. wrists.py warrior"""
import importlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector
import rig
from unit import WORK
unit = importlib.import_module(sys.argv[1])
bpy.ops.wm.open_mainfile(filepath=f'{WORK}/{sys.argv[1]}0.blend')
armature = rig.build(next(o for o in bpy.data.objects if o.type == 'ARMATURE'))
grips = np.load(f'{WORK}/{sys.argv[1]}0.npz')['grips']
rig.action.poser = rig.Poser(armature, {s: tuple(Vector(v) for v in grips[i]) for i, s in enumerate('RL')})
for name, act in unit.actions(armature).items():
    rig.sampled(armature, act)
    print(f'{name:7}', *(f"{s}: bent {act[f'wrist {s}0'][0]:4.0f}..{act[f'wrist {s}0'][1]:3.0f} aside {act[f'wrist {s}1'][0]:4.0f}..{act[f'wrist {s}1'][1]:3.0f} turned {act[f'wrist {s}2'][0]:4.0f}..{act[f'wrist {s}2'][1]:3.0f}  " for s in 'RL'))

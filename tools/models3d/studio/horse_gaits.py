"""
How a horse goes: walk in four beats, trot in two with both diagonals, canter in three, gallop in four with all feet off the ground and gathered under her after the leading foreleg has pushed off.
What each limb does within its own step (fold of hoof, pastern and cannon, the way of the hoof) is measured, see gaits.json: joint by joint and frame by frame from the walk, trot and run that
creatureanimator published under CC BY. When the feet come down, how long they stay and how far the ground goes by is set here, after measured horses; then a hoof that is down goes back exactly as fast as the
ground does. Every gait is an action of its own on the armature of horse_rig.py.
"""
import json
import math
import os
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
CURVES = json.load(open(os.path.join(HERE, 'gaits.json')))

# seconds and metres of one stride; when each hoof comes down, as a share of it, and how long it stays down. [vigour]: how much of the measured height and fold of the swinging limb
GAITS = {
    'walk': dict(seconds=1.08, stride=1.72, beats=dict(hindL=0.0, foreL=0.25, hindR=0.50, foreR=0.75), down=dict(fore=0.61, hind=0.63), limbs='walk', sink=0.020, vigour=1.0),
    'trot': dict(seconds=0.72, stride=2.45, beats=dict(hindL=0.0, foreR=0.0, hindR=0.50, foreL=0.50), down=dict(fore=0.41, hind=0.42), limbs='trot', sink=0.045, vigour=0.72),
    'canter': dict(seconds=0.60, stride=3.10, beats=dict(hindR=0.0, hindL=0.25, foreR=0.27, foreL=0.48), down=dict(fore=0.36, hind=0.37), limbs='gallop', sink=0.060, vigour=0.55),
    'gallop': dict(seconds=0.46, stride=4.60, beats=dict(hindR=0.0, hindL=0.12, foreR=0.33, foreL=0.50), down=dict(fore=0.225, hind=0.24), limbs='gallop', sink=0.085, vigour=1.0),
}
PACES = False  # camels move both legs of one side together where horses trot
LEADING = 'L'  # foreleg of canter and gallop
CENTRE = {'fore': 0.05, 'hind': 0.15}  # how far ahead of where it stands at rest the middle of a hoof's time on the ground is


def _read(values, t):
    n = len(values)
    x = (t % 1) * n
    i = int(x) % n
    f = x - int(x)
    a, b, c, d = (values[(i + k) % n] for k in (-1, 0, 1, 2))
    return b + 0.5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))


def _mix(a, b, k): return a + (b - a) * k


def _ease(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# How deep the lowest point of a folded hoof is under its joint: toe, heel and coronet, as (behind, up) from the joint
_HOOF = ((-0.085, -0.077), (0.045, -0.079), (-0.030, 0.045))


def _depth(fold):
    a = math.radians(fold)
    return -min(y * math.sin(a) + z * math.cos(a) for y, z in _HOOF)


_PAIRS = {}


def _pair(a, b):
    """Hind legs swing ahead almost together, one a little behind the other, as Muybridge's plates show; in the animation that was measured one ran far ahead of its fellow. So both do what they do on average."""
    key = frozenset((id(a), id(b)))
    if key not in _PAIRS: _PAIRS[key] = {k: (v + b[k]) / 2 if k == 'down' else [(x + y) / 2 for x, y in zip(v, b[k])] for k, v in a.items()}
    return _PAIRS[key]


def limb(gait, leg, side, t):
    """What Poser.leg takes, at the share [t] of the stride"""
    g = GAITS[gait]
    name = f"{g['limbs']} {leg}" + ('' if g['limbs'] != 'gallop' else ' leading' if side == LEADING else ' trailing')
    c = CURVES[name]
    if g['limbs'] == 'gallop' and leg == 'hind': c = _pair(c, CURVES[name.replace('leading', '*').replace('trailing', 'leading').replace('*', 'trailing')])
    p = (t - g['beats'][leg + side]) % 1
    down, was = g['down'][leg], c['down']
    at = p / down * was if p < down else was + (p - down) / (1 - down) * (1 - was)  # the same moment of the measured step
    far = down * g['stride']
    first = CENTRE[leg] + far / 2
    fold, pastern, cannon = (_read(c[k], at) for k in ('hoof', 'pastern', 'cannon'))
    if p < down:
        ahead = first - p * g['stride']
        # Flat on the ground until the heel rises at the end
        fold *= _ease(0.80, 1.0, p / down)
        fold = max(0.0, fold)
        up = _depth(fold) - _depth(0)
    else:
        k = (p - down) / (1 - down)
        # From where it left the ground to where it will come down, and on top of that how far the measured hoof strays from such an even way
        even = _ease(0.0, 1.0, k)
        ahead = first - far + even * far - 0.915 * g['vigour'] * (_read(c['y'], at) - (1 - even) * _read(c['y'], was))
        calm = 1 - 0.45 * (1 - g['vigour']) * math.sin(math.pi * k)
        fold, pastern, cannon = _mix(fold, 0.0, _ease(0.90, 1.0, k)) * calm, pastern * calm, cannon * calm
        up = _depth(fold) - _depth(0) + _read(c['up'], at) * 0.915 * g['vigour'] * _ease(0.0, 0.10, k) * _ease(1.0, 0.90, k)
    up += 0.032 * _ease(4, 34, fold) * (1 if p < down else _ease(0.45, 0.0, (p - down) / (1 - down)))  # the toe, over which the hoof rolls, is lower than the joint tells
    return dict(ahead=ahead, up=up, hoof=fold, pastern=pastern, cannon=cannon)


SWAY = None  # function (gait, t) → what trunk() gives, of an animal that carries itself another way


def trunk(gait, t):
    """Height, pitch and the rest, by the phase of the hind leg that begins"""
    if SWAY: return SWAY(gait, t)
    g = GAITS[gait]
    a = 2 * math.pi * t
    if gait == 'walk':
        pitch, up = 0.35 * _read(CURVES['walk trunk']['turn'], t), 0.011 * math.cos(2 * a + 0.4)
        return dict(pitch=pitch, up=up, croup=0.4 * math.sin(2 * a), nod=4.6 * math.sin(2 * a + 2.1), head=-1.5 * math.sin(2 * a + 1.7), roll=1.5 * math.sin(a + 0.4), yaw=1.2 * math.sin(a), lift=11, flow=4 * math.sin(a))
    if gait == 'trot' and PACES:
        # Both legs of one side carry it, then those of the other: it sways over them, and its head goes back and forth
        up = -0.030 * math.cos(2 * (a - math.pi * g['down']['fore']))
        return dict(pitch=0.9 * math.sin(2 * a + 0.6), up=up, croup=1.2 * math.sin(2 * a + 1), nod=3.4 * math.sin(2 * a + 0.9), head=-2.2 * math.sin(2 * a + 0.6), roll=3.2 * math.sin(a - 0.9), yaw=1.6 * math.sin(a), lift=10, flow=5 * math.sin(a))
    if gait == 'trot':
        # lowest in the middle of each pair's time on the ground, highest while it flies
        up = -0.040 * math.cos(2 * (a - math.pi * g['down']['fore']))
        return dict(pitch=0.6 * _read(CURVES['trot trunk']['turn'], t), up=up, croup=1.0 * math.sin(2 * a + 1), nod=-1.6 * math.cos(2 * a - 2.2), head=1.0 * math.cos(2 * a - 2.0), roll=0.8 * math.sin(a), yaw=0.5 * math.sin(a), lift=14, flow=3 * math.sin(a))
    # Canter and gallop: up in front while the hind legs push, down in front on the leading foreleg, gathered in the air; the loins bend as the hind legs reach ahead
    big = gait == 'gallop'
    off = g['beats']['fore' + LEADING] + g['down']['fore']           # all feet are in the air from here to 1
    middle = (off + 1) / 2
    b = 2 * math.pi * (t - middle)
    pitch = (5.0 if big else 5.5) * math.sin(b - (0.25 if big else 0.10)) * -1
    up = (0.050 if big else 0.045) * math.cos(b - 0.1)
    return dict(pitch=pitch, up=up, croup=(-15 if big else -9) * math.cos(b - 0.45) - (4 if big else 2), nod=-pitch * 0.55 + (7.5 if big else 5.5) * math.sin(b - 0.35), head=-(3.5 if big else 3.0) * math.sin(b - 0.5), roll=0, yaw=0,
                lift=34 if big else 24, flow=5 * math.sin(b))


NECK = {'walk': (3, 2), 'trot': (-5, 5), 'canter': (-2, 4), 'gallop': (16, -10)}  # how the neck is carried, and the head against it


def pose(poser, gait, t):
    g, b = GAITS[gait], trunk(gait, t)
    poser.reset()
    poser.shift(up=b['up'] - g['sink'])
    poser.turn('body', down=b['pitch'], left=b['yaw'], lean=b['roll'])
    poser.turn('croup', down=b['croup'] - b['pitch'] * 0.2, left=-b['yaw'] * 1.6, lean=-b['roll'] * 0.5)
    low, chin = NECK[gait]
    poser.turn('neck', down=low * 0.55 + b['nod'] * 0.6, left=-b['yaw'] * 0.7)
    poser.turn('neck2', down=low * 0.45 + b['nod'] * 0.4, left=-b['yaw'] * 0.7)
    poser.turn('poll', down=chin + b['head'])
    poser.turn('ears', down=(6 if gait != 'gallop' else -24) + 3 * math.sin(4 * math.pi * t))
    poser.turn('tail', down=b['lift'] * 0.9 - 0.35 * b['croup'], left=b['flow'])
    poser.turn('tail2', down=b['lift'] * 0.55 + 0.5 * b['nod'], left=b['flow'] * 1.6)
    for leg in ('fore', 'hind'):
        for side in 'LR':
            m = limb(gait, leg, side, t)
            poser.leg(leg, side, **m)
            if leg == 'fore':  # the blade slides over the ribs, its lower end goes with the leg
                poser.turn('foreBlade' + side, down=-13.0 * m['ahead'] / 0.6 - 8.0 * m['up'] / 0.4)
    return b


def action(rig, gait, keys=24, fps=30):
    from horse_rig import Poser
    from rig import curves
    rig.animation_data_create()
    act = bpy.data.actions.new('horse ' + gait)
    act.use_fake_user = True
    rig.animation_data.action = act
    poser, last = Poser(rig), {}
    for i in range(keys + 1):
        pose(poser, gait, i / keys)
        for b in rig.pose.bones:
            q = b.rotation_quaternion
            if b.name in last and last[b.name].dot(q) < 0: b.rotation_quaternion = -q
            last[b.name] = b.rotation_quaternion.copy()
        poser.key(i / keys * GAITS[gait]['seconds'] * fps)
    for c in curves(act):
        for k in c.keyframe_points: k.interpolation = 'BEZIER'; k.handle_left_type = k.handle_right_type = 'AUTO'
        c.modifiers.new('CYCLES')
        c.update()
    act['seconds'], act['stride'] = GAITS[gait]['seconds'], GAITS[gait]['stride']
    return act

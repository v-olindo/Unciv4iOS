"""
Clips that keep a waiting group from looking like copies: other stances, small habits, kneeling and resting. Added to the finished rigs of rigs.py.
Every loop is long, and the game starts each figure at another point of it at its own pace, so that habits seem to come at random.
"""
import rigs
from rigs import UPPER, _merge, pose_at, together


# Habits: [(seconds since it began, what is added to the pose)]
def _ease_in(pose, start=0.45, hold=1.2, end=0.6):
    half = {b: tuple(a * 0.5 for a in turn) for b, turn in pose.items()}
    return [(0.0, {}), (start * 0.5, half), (start, pose), (start + hold, pose), (start + hold + end * 0.5, half), (start + hold + end, {})]


LOOK_LEFT = _ease_in(dict(head=(2, 38, 0), torso=(0, 9, 0)))
LOOK_RIGHT = _ease_in(dict(head=(2, -40, 0), torso=(0, -8, 0)), hold=1.5)
LOOK_DOWN = _ease_in(dict(head=(20, 8, 0), torso=(4, 0, 0)), hold=0.8)
NOD = [(0.0, {}), (0.25, dict(head=(12, 0, 0))), (0.5, dict(head=(-2, 0, 0))), (0.75, dict(head=(9, 0, 0))), (1.1, {})]
GRIP = [(0.0, {}), (0.2, dict(foreR=(-20, 0, 0), armR=(-8, 0, -3))), (0.45, dict(foreR=(-14, 0, 0), armR=(-6, 0, -2))), (0.65, dict(foreR=(-22, 0, 0), armR=(-9, 0, -3))), (1.1, {})]
HEAVE = [(0.0, {}), (0.3, dict(armL=(-16, 0, 3), foreL=(-10, 0, 0), torso=(-4, -4, 0))), (0.6, dict(armL=(-10, 0, 2), foreL=(-12, 0, 0), torso=(-2, -2, 0))), (1.1, {})]
STRETCH = _ease_in(dict(torso=(-11, 0, 0), head=(-14, 0, 0), armR=(10, 0, -14), armL=(8, 0, 14)), 0.7, 0.5, 0.8)
SHIFT = _ease_in({'hips': (0, 4, 1.5, 0.030, 0, 0), 'torso': (0, -4, -3), 'legR': (0, 0, -3.5), 'legL': (-3, 0, -3.5), 'shinL': (6, 0, 0)}, 0.6, 2.6, 0.7)
SHIFT_BACK = _ease_in({'hips': (0, -4, -1.5, -0.030, 0, 0), 'torso': (0, 4, 3), 'legL': (0, 0, 3.5), 'legR': (3, 0, 3.5), 'shinR': (5, 0, 0)}, 0.6, 2.6, 0.7)


def _times(habit, begin): return [(round(begin + t, 3), {}, 0) for t, _ in habit]


def loop(seconds, base, height=0.0, breath=1.0, habits=(), breathing=None):
    """[habits]: (when it begins, habit)"""
    breathing = breathing if breathing is not None else dict(torso=(-1.6, 0, 0), head=(1.0, 0, 0), armR=(1.2, 0, -0.8), armL=(1.2, 0, 0.8))
    breaths = max(2, round(seconds / 1.7))
    breaths += breaths % 2
    times = {round(seconds * i / breaths, 3) for i in range(breaths + 1)} | {round(begin + t, 3) for begin, habit in habits for t, _ in habit}
    keys = []
    for t in sorted(times):
        assert t <= seconds, t
        k = t / seconds * breaths % 2
        k = k if k <= 1 else 2 - k
        pose = _merge(base, **{b: tuple(a * k * breath for a in turn) for b, turn in breathing.items() if b in base or b in UPPER})
        for begin, habit in habits:
            if begin <= t <= begin + habit[-1][0]:
                extra, _ = pose_at([(s, p, 0) for s, p in habit], t - begin)
                pose = _merge(pose, **extra)
        keys.append((t, pose, height))
    return keys


# --- People on foot

EASY = dict(torso=(1, -14, 1), head=(2, 12, 0), armR=(8, 0, -3), foreR=(16, 0, 0), armL=(6, 0, 3), foreL=(10, 0, 0), legR=(4, 0, -1), shinR=(0, 0, 0), legL=(-6, 10, 5), shinL=(6, 0, 0))
ALERT = dict(torso=(7, 16, 0), head=(-5, -14, 0), armR=(6, 0, -9), foreR=(-14, 0, 0), armL=(-12, 0, -3), foreL=(-10, 0, 0), legR=(12, 0, -4), shinR=(9, 0, 0), legL=(-13, 0, 3), shinL=(17, 0, 0))
# One knee on the ground, the shield in front
KNEEL = dict(torso=(12, 10, 0), head=(-10, -8, 0), armR=(14, 0, -8), foreR=(4, 0, 0), armL=(-22, 0, -4), foreL=(-4, 0, 0), legR=(2, 0, -2), shinR=(84, 0, 0), legL=(-78, 0, 2), shinL=(82, 0, 0))
# On the ground, knees drawn up, the arms resting on them
SIT = dict(torso=(20, 0, 0), head=(12, 0, 0), armR=(-24, 0, 6), foreR=(34, 0, 0), armL=(-16, 0, -6), foreL=(30, 0, 0), legR=(-142, 0, -6), shinR=(106, 0, 0), legL=(-120, 0, 10), shinL=(84, 0, 0))


def _on_foot(rig):
    base = rig.clips['idle'][0][1]
    rig.clips.update({
        'idle': loop(11.0, base, habits=((1.3, LOOK_LEFT), (4.9, GRIP), (6.6, SHIFT))),
        'idle2': loop(13.0, _merge(base, **ALERT), -0.030, habits=((2.0, HEAVE), (4.2, LOOK_RIGHT), (8.4, NOD), (10.2, LOOK_LEFT))),
        'idle3': loop(12.0, _merge(base, **EASY), -0.004, habits=((0.9, LOOK_RIGHT), (3.6, STRETCH), (6.6, LOOK_DOWN), (9.6, GRIP))),
        'guard': loop(9.0, _merge(base, **KNEEL), -0.440, habits=((1.6, LOOK_LEFT), (4.9, HEAVE), (6.4, LOOK_RIGHT))),
        'rest': loop(10.0, _merge(base, **SIT), -0.795, 1.5, habits=((3.0, NOD), (6.0, LOOK_LEFT))),
    })


# --- Animals

FLICK = [(0.0, {}), (0.18, dict(tail=(8, 0, 26))), (0.42, dict(tail=(6, 0, -24))), (0.66, dict(tail=(4, 0, 14))), (0.95, {})]
TOSS = [(0.0, {}), (0.22, dict(neck=(-16, 6, 0))), (0.5, dict(neck=(8, -4, 0))), (0.75, dict(neck=(-7, 3, 0))), (1.15, {})]
TURN = _ease_in(dict(neck=(4, 20, 0)), 0.7, 1.6, 0.8)
PAW = [(0.0, {}), (0.3, dict(foreLegR=(-34, 0, 0), foreShinR=(52, 0, 0))), (0.55, dict(foreLegR=(-20, 0, 0), foreShinR=(16, 0, 0))), (0.8, dict(foreLegR=(-34, 0, 0), foreShinR=(52, 0, 0))), (1.05, dict(foreLegR=(-18, 0, 0), foreShinR=(14, 0, 0))), (1.5, {})]
REST_LEG = _ease_in(dict(hindLegL=(-9, 0, 0), hindShinL=(20, 0, 0), body=(0, 0, -0.8)), 0.6, 3.6, 0.7)
_STILL = dict(neck=(0, 0, 0), tail=(0, 0, 0), foreLegR=(0, 0, 0), foreShinR=(0, 0, 0), hindLegL=(0, 0, 0), hindShinL=(0, 0, 0), body=(0, 0, 0))
_CALM = dict(neck=(2.2, 0, 0), tail=(2, 0, 3))


def _others(rig, seconds, moving):
    """Bones that neither the animal nor its people use stay as they are at the start of the idle clip"""
    pose = {b: turn for b, turn in rig.clips['idle'][0][1].items() if b not in moving}
    return [(0.0, pose, 0), (seconds, pose, 0)]


def _mounted(rig, graze=56):
    base = {b: rig.clips['idle'][0][1].get(b, (0, 0, 0)) for b in UPPER if b in rig.bones}
    legs = [b for b in _STILL if b in rig.bones]
    still = {b: _STILL[b] for b in legs}
    def animal(seconds, pose, habits): return loop(seconds, _merge(still, **pose), breathing=_CALM, habits=habits)
    def people(seconds, pose, habits): return loop(seconds, _merge(base, **pose), habits=habits) if base else _others(rig, seconds, rig.bones)
    moving = {*legs, *base}
    clips = {
        'idle': (11.0, animal(11.0, {}, ((1.0, FLICK), (3.2, TOSS), (5.6, REST_LEG))), people(11.0, {}, ((2.4, LOOK_LEFT), (7.2, GRIP)))),
        'idle2': (13.0, animal(13.0, dict(neck=(graze, 0, 0)), ((2.2, FLICK), (5.4, TURN), (9.4, FLICK), (11.0, [(t, {b: tuple(a * 0.5 for a in v) for b, v in p.items()}) for t, p in TOSS]))),
                  people(13.0, dict(torso=(3, 8, 0), head=(4, 10, 0)), ((3.0, LOOK_RIGHT), (8.0, STRETCH)))),
        'idle3': (12.0, animal(12.0, dict(neck=(-6, -5, 0)), ((1.4, PAW), (4.4, TURN), (8.6, TOSS), (10.4, FLICK))), people(12.0, dict(torso=(-2, -10, 0), armR=(6, 0, -4), foreR=(8, 0, 0)), ((5.0, LOOK_LEFT), (9.0, NOD)))),
    }
    for name, (seconds, a, p) in clips.items(): rig.clips[name] = together(together(a, p), _others(rig, seconds, moving))


SWAY = [(0.0, {}), (0.8, dict(trunk=(-8, 0, 9), trunkTip=(-10, 0, 10))), (1.8, dict(trunk=(4, 0, -9), trunkTip=(8, 0, -12))), (2.8, dict(trunk=(-4, 0, 6), trunkTip=(-14, 0, 8))), (3.6, {})]
REACH = [(0.0, {}), (0.7, dict(trunk=(-34, 0, 0), trunkTip=(-46, 0, 0))), (1.3, dict(trunk=(-46, 0, 0), trunkTip=(-84, 0, 0))), (2.0, dict(trunk=(-46, 0, 0), trunkTip=(-78, 0, 0))), (3.0, {})]
FAN = [(0.0, {}), (0.35, dict(earR=(0, 24, 0), earL=(0, -24, 0))), (0.75, dict(earR=(0, -4, 0), earL=(0, 4, 0))), (1.1, dict(earR=(0, 22, 0), earL=(0, -22, 0))), (1.6, {})]


def _elephant(rig):
    _mounted(rig, graze=10)
    extra = {b: (0, 0, 0) for b in ('trunk', 'trunkTip', 'earR', 'earL')}
    for name, habits in (('idle', ((0.6, SWAY), (4.6, FAN), (6.8, SWAY))), ('idle2', ((1.0, FAN), (3.4, REACH), (7.0, SWAY), (11.0, FAN))), ('idle3', ((0.4, SWAY), (4.4, FAN), (6.4, REACH), (9.9, FAN)))):
        keys = [(t, {b: turn for b, turn in pose.items() if b not in extra}, h) for t, pose, h in rig.clips[name]]
        rig.clips[name] = together(keys, loop(keys[-1][0], extra, breathing=dict(trunk=(3, 0, 2), trunkTip=(5, 0, 2)), habits=habits))


def install():
    for rig in {id(r): r for r in vars(rigs).values() if isinstance(r, rigs.Rig)}.values():
        if 'trunk' in rig.bones: _elephant(rig)
        elif 'neck' in rig.bones and 'foreLegR' in rig.bones: _mounted(rig)
        elif 'legR' in rig.bones and 'hips' in rig.bones and rig.bones['hips'][0] is None: _on_foot(rig)


install()

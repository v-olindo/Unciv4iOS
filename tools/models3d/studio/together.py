"""
Do the people of a unit run into each other? layers.py and clash.py look at one person; this one puts the group together as the game does (Individual.kt, Figure in Map3DView.kt):
who wears what, where in the group, how far out of line and turned how far all follow from the unit's number, and the whole group may face any way.
What each ever touches in a clip is taken together, as everybody is somewhere else in it; only blows are struck and taken at the same time. blender/bin/python studio/together.py settler [better]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import clash
import export

CELL = 0.05  # metres
WIDE, TALL = 96, 64
LOOSE = 0.055  # Figure.looseFormation, world units
SAME = ('attack', 'hit')
TURNS = (-4.0, 24.0, -24.0)
# What the three do at the same time, how much of their own turn they keep
TIMES = {'peace': (('idle', 'idle2', 'idle3'), 1.0), 'dug in': (('guard', 'guard', 'idle2'), 1.0), 'asleep': (('rest', 'rest2', 'idle3'), 1.0), 'on the way': (('walk', 'walk2', 'walk3'), 0.0), 'attack': (('attack',) * 3, 0.2), 'hit': (('hit',) * 3, 0.2)}


class Chance:
    """Individual.next, in Kotlin's whole numbers"""
    def __init__(self, unit, index): self.seed = self.whole(self.whole(unit * 73_856_093) ^ self.whole((index + 1) * 19_349_663))

    @staticmethod
    def whole(n): return (n + 2 ** 31) % 2 ** 32 - 2 ** 31

    def next(self):
        self.seed = self.whole(self.seed * 1_664_525 + 1_013_904_223)
        return ((self.seed % 2 ** 32 >> 8) & 0xFFFF) / 32_767.5 - 1


def group(unit, count):
    """(outfit, aside x, aside z, degrees) of each"""
    out = []
    for i in range(count):
        c = Chance(unit, i)
        x, z, turning = c.next(), c.next(), c.next() * 9
        stance = (int(unit * 7 / 3) % 3 + i) % 3
        out.append((stance, x, z, TURNS[stance] + turning))
    return out


def swept(name, k):
    """For each time: (the cells it ever touches, their middles), in metres, x to its left, z ahead as the game has it"""
    posed = clash.Posed(name, k)
    actions = posed.unit.actions(posed.rig)
    scale = getattr(posed.unit, 'SCALE', 1)
    faces = posed.triangles
    out = {}
    for time, (clips, _) in TIMES.items():
        clip = clips[k] if clips[k] in actions else {'guard': 'idle', 'rest2': 'rest'}.get(clips[k], 'idle')
        if clip not in actions: continue
        parts = []
        for _, places in posed.moments(actions[clip], 4 if time in SAME else 8):
            corners = places[faces]
            # Long triangles have corners at their ends only
            points = np.concatenate([corners[:, a] * (1 - s) + corners[:, (a + 1) % 3] * s for a in range(3) for s in (0, 0.2, 0.4, 0.6, 0.8)]) * scale
            parts.append(np.unique(np.floor(points / CELL).astype(int), axis=0))
        # One does what the other did a moment ago
        if time in SAME: parts = [np.concatenate(parts[max(0, i - 1):i + 1]) for i in range(len(parts))]
        else: parts = [np.concatenate(parts)]
        out[time] = [_cells(p) for p in parts]
    return out


def _cells(cells):
    cells = np.unique(cells, axis=0)
    cells = cells[(np.abs(cells[:, :2]) < WIDE // 2).all(1) & (cells[:, 2] >= 0) & (cells[:, 2] < TALL)]
    grid = np.zeros((WIDE, WIDE, TALL), bool)
    grid[cells[:, 0] + WIDE // 2, cells[:, 1] + WIDE // 2, cells[:, 2]] = True
    return grid, (cells + 0.5) * CELL


def meets(people, slots, room, units, facings):
    """{time: [(cells two people share, unit, facing, outfits)]}"""
    out = {}
    for time, (_, share) in TIMES.items():
        if any(time not in p for p in people): continue
        found = out[time] = []
        for unit in units:
            them = group(unit, len(slots))
            for facing in facings:
                for i in range(len(slots)):
                    for j in range(i + 1, len(slots)):
                        a, b = them[i], them[j]
                        # Blender's y points back, z of the world ahead
                        apart = np.array((slots[j][0] - slots[i][0] + (b[1] - a[1]) * room, -(slots[j][2] - slots[i][2] + (b[2] - a[2]) * room))) / export.METRE
                        one, two = (np.radians(facing + p[3] * share) for p in (a, b))
                        # A turn about the world's y is one about Blender's z
                        turn = np.array(((np.cos(two), np.sin(two)), (-np.sin(two), np.cos(two))))
                        back = np.array(((np.cos(one), -np.sin(one)), (np.sin(one), np.cos(one))))
                        count = 0
                        for (grid, _), (_, points) in zip(people[a[0]][time], people[b[0]][time]):
                            flat = (points[:, :2] @ turn + apart) @ back
                            at = np.floor(flat / CELL).astype(int) + WIDE // 2
                            fits = ((at >= 0) & (at < WIDE)).all(1)
                            count = max(count, int(grid[at[fits, 0], at[fits, 1], np.floor(points[fits, 2] / CELL).astype(int)].sum()))
                        found.append((count, unit, facing, (a[0], b[0])))
    return out


def told(name, people, slots, room, units=range(1, 61), facings=range(0, 360, 45)):
    for time, found in meets(people, slots, room, units, facings).items():
        bad = [f for f in found if f[0] > 2]
        pairs = {}
        for f in bad: pairs[f[3]] = pairs.get(f[3], 0) + 1
        print(f'{name} {time}: {len(bad)} of {len(found)} pairs meet', f'worst {max(bad)}; {pairs}' if bad else '')


def better(people, slots, room, reach=0.62):
    """Moves the places apart until nobody meets anybody, and no further"""
    rng = np.random.default_rng(3)
    units, facings = range(1, 31), range(0, 360, 45)
    flat = np.array([(s[0], s[2]) for s in slots], float)
    def cost(f):
        total = sum(min(c[0], 40) for found in meets(people, [(x, 0, z) for x, z in f], room, units, facings).values() for c in found if c[0] > 2)
        return total + 400 * ((f - f.mean(0)) ** 2).sum() + 1e4 * max(0, np.abs(f).max() - reach), total
    best = cost(flat)
    step = 0.12
    for turn in range(50):
        trial = flat + rng.normal(0, step, flat.shape)
        trial -= trial.mean(0)
        c = cost(trial)
        if c[0] < best[0]: flat, best = trial, c
        else: step = max(0.015, step * 0.95)
    print('places', [(round(float(x), 2), 0, round(float(z), 2)) for x, z in flat], 'left', best[1])
    return [(float(x), 0, float(z)) for x, z in flat]


if __name__ == '__main__':
    name = sys.argv[1]
    people = [swept(name, k) for k in range(3)]
    import unit
    module = unit.load(name)
    told(name, people, module.SLOTS, LOOSE)
    if 'better' in sys.argv: told(name, people, better(people, module.SLOTS, LOOSE), LOOSE)

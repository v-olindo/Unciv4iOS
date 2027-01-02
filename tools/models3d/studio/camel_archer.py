"""
Camel Archer: bowmen of the Arab armies of the 7th to 9th century on dromedaries, on the North Arabian saddle (shadad): two arches of tamarisk before and behind the hump, each with a tall knob, lashed to crossed sticks on stuffed
cushions, sheepskin over it, woven bags with tassels behind. No stirrups; one rope to the halter. References: docs/ios-port/units/Mounted.md
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # before bmesh, which it brings along
import bmesh
from mathutils import Matrix, Vector
import camel
import craft
import horse_fur
import horse_hair
import horseman
import human
import maps
import materials as M
import mounted
import mounted_archer as bows
import saddlery
import tack
from headgear import turban, veil
from horseman import _man, sword
from mounted import armature, joints, sampled
from mounted_archer import BONES, rigged
from rider import Rider
from wardrobe import held, smoothly

COUNT, MODEL, ALSO = 2, 'Camel Archer', []
FAR, SIDE, PICTURE, RELIEF = 1700, 768, 768, 512
SLOTS, BROADSIDE = [(-0.34, 0, 0.20), (0.34, 0, -0.20)], True
ARAB = {'caucasian': 0.85, 'african': 0.15}
MEN = (_man('lean', 51, 0.40, ARAB, skin='middleage_caucasian_male', tint=(0.60, 0.43, 0.31), hair=(0.018, 0.013, 0.011), iris=(0.055, 0.030, 0.016)),
       _man('soldier', 62, 0.30, ARAB, skin='young_caucasian_male', tint=(0.66, 0.48, 0.35), hair=(0.020, 0.014, 0.012), iris=(0.060, 0.032, 0.016)))
CAMELS = (dict(coat='sand', hump=0.55, seed=1), dict(coat='cream', hump=0.55, seed=4))
ARCHES = (-0.050, 0.800)   # along the back, before and behind the hump

mounted.install()
camel.install()
horse_fur.CURL = 3.5


class Poser(mounted.Poser):
    opened = 0.024  # his heels lie on the wool, not in it


class How(bows.How):
    low, aim, jaw, rest = (0.200, 0.200, 0.340), (0.150, 0.500, 0.600), (0.045, 0.545, 0.005), (-20, 0, 0)


def shadad(h, k):
    """(things by kind, what the seat lies on, its upper sides, where the front knob is)"""
    wood, hide = M.wood('tamarisk', (0.235, 0.130, 0.060), 0.55, stretch=(30, 30, 30)), saddlery.leather('rawhide lashing', (0.42, 0.30, 0.18), 0.62, 0.25)
    team = (0.80, 0.80, 0.80)
    def padding(t, d):  # stuffed: thick beside the spine, and under the seat so that it is level
        seat = math.exp(-((t - 0.36) / 0.20) ** 2) * smoothly(0.30, 0.12, d)
        return 0.018 + 0.050 * smoothly(0.50, 0.32, d) * smoothly(0.02, 0.14, d) * smoothly(0.0, 0.10, t) * smoothly(1.0, 0.90, t) + 0.045 * seat
    pad = tack.spread(h, ARCHES[0] - 0.09, ARCHES[1] + 0.10, 0.47, saddlery.blanket(f'palm sacking {k}', (0.40, 0.29, 0.17), 0.35, threads=300), 'saddle pad', off=0.006, pad=padding, folds=0.010)
    edges, sheet = saddlery.finished(pad, None, 0.008, 0.007, seed=k + 3)
    over = craft.tree_of(craft.join([maps.duplicate([h.body], 'x'), maps.duplicate([pad], 'x')], 'under saddle'))
    def down(y, x, lift=0.0):  # where a stick rests on the cushions
        hit, n, _, _ = over.ray_cast(Vector((x, y, 3.2)), Vector((0, 0, -1)))
        return hit + n * lift
    sticks, knobs = [], []
    for y, lean in zip(ARCHES, (-0.10, 0.10)):
        top = down(y, 0.0) + Vector((0, 0, 0.055))
        for s in (1, -1):
            foot = down(y + 0.10 * (1 if lean < 0 else -1), s * 0.262, 0.030) - Vector((0, 0, 0.10))
            mid = down(y + 0.03 * (1 if lean < 0 else -1), s * 0.170, 0.036)
            sticks.append(craft.rope([top + Vector((-s * 0.02, 0, 0.012)), top.lerp(mid, 0.45) + Vector((0, 0, 0.020)), mid, mid.lerp(foot, 0.55) + Vector((s * 0.010, 0, 0)), foot], [0.024, 0.026, 0.023, 0.021, 0.018], 'arch', wood))
        knob = craft.lathe([(0.0, 0.235), (0.020, 0.232), (0.034, 0.214), (0.036, 0.194), (0.027, 0.170), (0.019, 0.148), (0.019, 0.075), (0.024, 0.030), (0.027, 0.0), (0.0, -0.01)], 'knob', wood, 24)
        craft.move(knob, turn=(-math.degrees(lean) * 1.2, 0, 0), at=top)
        sticks.append(knob)
        knobs.append(top + Vector((0, lean * 0.2, 0.20)))
        for dz in (-0.004, 0.010, 0.024): sticks.append(tack.ring(top + Vector((0, 0, dz)), Vector((0.15, 0.1, 1)).normalized(), 0.036, 0.0052, hide, 'lashing'))
    for s in (1, -1):  # two sticks on each side cross between the arches
        for (ya, xa), (yb, xb) in (((ARCHES[0] - 0.05, 0.235), (ARCHES[1] + 0.05, 0.150)), ((ARCHES[0] - 0.05, 0.160), (ARCHES[1] + 0.05, 0.245))):
            line = [down(ya + (yb - ya) * i / 8, s * (xa + (xb - xa) * i / 8), 0.040) for i in range(9)]
            line = [a.lerp((b + c) / 2, 0.5) for a, b, c in zip([line[0], *line[1:-1], line[-1]], [line[0], *line[:-2], line[-1]], [line[0], *line[2:], line[-1]])]
            sticks.append(craft.rope(line, 0.0155, 'saddle stick', wood))
        for y, x in ((ARCHES[0], 0.198), (ARCHES[1], 0.198)):
            at = down(y, s * x, 0.040)
            for d in (-0.009, 0.002, 0.013): sticks.append(tack.ring(at + Vector((0, d, 0)), Vector((0.5 * s, 0.25, 1)).normalized(), 0.033, 0.0050, hide, 'lashing'))
    # Over it a folded rug and a sheepskin
    rug = tack.spread(h, ARCHES[0] + 0.045, ARCHES[1] - 0.06, 0.36, saddlery.blanket(f'saddle rug {k}', team, 0.25, threads=520, stripes=[(0.030, 0.045, (0.62, 0.54, 0.40)), (0.060, 0.090, (0.035, 0.028, 0.024)), (0.105, 0.120, (0.62, 0.54, 0.40)), (0.20, 0.23, (0.035, 0.028, 0.024))]), 'saddle rug', off=0.032, pad=lambda t, d: padding((t * 0.645 + 0.145) / 0.945 * 1.0, d) + 0.030 * smoothly(0.34, 0.24, d), folds=0.008)
    rims, rug_sheet = saddlery.finished(rug, None, 0.007, 0.0055, 0.060, (0.60, 0.50, 0.36), seed=k + 6)
    return dict(pad=([pad, edges[0]], 'wool', 320, None, 1.0), frame=(sticks, 'wood', 700, 'body', 1.0), rug=([rug, rims[0]], 'wool', 360, None, 0.0 if k == 0 else 0.5), fringe=(rims[1:], None, 0, None)), [pad, rug], [sheet, rug_sheet], knobs, over


def bags(h, k, over):
    """Two woven bags on one cloth across the rear of the saddle, striped, with long tassels"""
    dark, pale, red = (0.030, 0.024, 0.021), (0.58, 0.50, 0.37), (0.30, 0.035, 0.022)
    cloth = tack.spread(h, 0.56, 0.90, 0.80, saddlery.blanket(f'khurj {k}', (0.80, 0.80, 0.80) if k else red, 0.35, threads=480, stripes=[(0.05, 0.065, pale), (0.075, 0.105, dark), (0.115, 0.13, pale), (0.17, 0.20, dark), (0.24, 0.255, pale), (0.265, 0.295, dark), (0.305, 0.32, pale), (0.36, 0.40, dark)]),
                        'saddle bag', off=0.050, pad=lambda t, d: 0.020 * smoothly(0.50, 0.40, d) + 0.075 * smoothly(0.44, 0.54, d) * smoothly(0.80, 0.72, d) * smoothly(0.0, 0.16, t) * smoothly(1.0, 0.84, t) + 0.030, folds=0.006)
    rim, hang = list(saddlery.border(cloth)), []
    edges, sheet = saddlery.finished(cloth, None, 0.007, 0.006, 0.0, seed=k + 9)
    for s in (1, -1):
        side = [(p, n) for p, n in rim if p.x * s > 0.1]
        low = min(p.z for p, _ in side)
        row = sorted([(p, n) for p, n in side if p.z < low + 0.03], key=lambda q: q[0].y)
        for i in range(6):
            p, n = row[round(i * (len(row) - 1) / 5)]
            out = Vector((s, 0, 0))
            lot = horse_hair.brush([p + out * 0.006, p + out * 0.010 - Vector((0, 0, 0.05)), p + out * 0.008 - Vector((0, 0.004 * (i - 3), 0.16)), p + out * 0.006 - Vector((0, 0.008 * (i - 3), 0.27))], [0.010, 0.013, 0.016, 0.014], (red, dark)[i % 2], 1500, 5 + i, 0.0014, 0.003, kind='tassel', fray=0.3)
            hang += [lot.curves(), lot.bands(150, 0.0075, turn=0.25)]
            hang[-1]['bake only'] = True
            core = craft.rope([tuple(q) for q in (p + out * 0.006, p + out * 0.010 - Vector((0, 0, 0.05)), p + out * 0.008 - Vector((0, 0.004 * (i - 3), 0.16)), p + out * 0.006 - Vector((0, 0.008 * (i - 3), 0.27)))], [0.011, 0.014, 0.017, 0.010], 'tassel core', None, sides=0)
            core.hide_render = True
            hang.append(core)
    return dict(bags=([cloth, edges[0]], 'wool', 420, None, 0.0 if k else 1.0), tassels=(hang, 'wool', 300, None, 1.0)), sheet


def halter(h, k, knob):
    """Headstall of woven cord without a bit, and one rope from under the jaw over the neck to the front knob"""
    red, brass = saddlery.wool('halter cord', ((0.30, 0.035, 0.022), (0.085, 0.060, 0.042))[k], 600, 0.4), M.metal('brass', (0.62, 0.42, 0.15))
    head, tied = tack.bridle(h, red, brass, 'ring', wide=0.022, discs=False, browband=False, buckles=None)
    jaw = tied['L'] + Vector((0.004, 0.006, -0.010))
    line = [jaw + (knob - jaw) * t - Vector((0, 0, 0.95 * t * (1 - t))) + Vector((0.07 * math.sin(math.pi * t), 0, 0)) for t in [i / 20 for i in range(21)]]
    for i, p in enumerate(line):  # past the left side of the neck, never through it
        near, n, _, _ = h.tree.find_nearest(p)
        if near is not None and 0 < i < 20 and (p - near).dot(n) < 0.022: line[i] = near + n * 0.022
    line = [line[0], *[(a + 2 * b + c) / 4 for a, b, c in zip(line, line[1:], line[2:])], line[-1]]
    rope = [craft.rope(line, 0.0075, 'halter rope', red), tack.ring(jaw, Vector((0.3, 1, 0.2)).normalized(), 0.013, 0.0070, red, 'halter rope'), *[tack.ring(knob - Vector((0, 0, 0.05 + 0.014 * i)), Vector((0.1, 0.1, 1)).normalized(), 0.028, 0.0070, red, 'halter rope') for i in range(3)]]
    places = [(0.0, 'poll'), (0.28, 'neck2'), (0.62, 'neck'), (0.90, 'body')]
    def hangs(p, w=None):
        t = max(0.0, min(1.0, (p.y - jaw.y) / (knob.y - jaw.y)))
        i = max(j for j, (a, _) in enumerate(places) if a <= t)
        if i == len(places) - 1: return {'body': 1.0}
        u = (t - places[i][0]) / (places[i + 1][0] - places[i][0])
        return {places[i][1]: 1 - u, places[i + 1][1]: u + 1e-6}
    return dict(head=(head, 'wool', 460, 'poll', 1.0)), rope, hangs


def dress(k, r):
    wool = saddlery.wool
    dye, white = wool('dyed wool', (0.80, 0.80, 0.80), 1000), wool('white linen', (0.66, 0.61, 0.50), 1300, 0.7)
    brown, pale = wool('aba wool', ((0.115, 0.062, 0.034), (0.42, 0.33, 0.22))[k], 700, 1.2), wool('pale wool', (0.60, 0.53, 0.40), 900)
    leather, dark = saddlery.leather('belt leather', (0.16, 0.070, 0.034)), saddlery.leather('boot leather', (0.20, 0.095, 0.045), 0.6, 0.2)
    iron, brass = M.metal('iron', (0.30, 0.29, 0.285), 0.42, patina=(0.115, 0.060, 0.034)), M.metal('brass', (0.62, 0.42, 0.15))
    r.trousers(white, 0.020, bottom=0.030, triangles=420)
    r.boots(dark, high=0.045, laces=leather, triangles=200)
    own = white if k == 0 else dye
    r.shirt(own, sleeve=1.75, slack=0.06, triangles=900, folds=0.010, team=1.0 if k == 0 else 0.5)
    r.lap(own, long=0.62, trim=(0.06, pale if k else brown), trim_team=1.0, name='lap', triangles=620, steep=0.26, folds=13, slit=True, team=1.0 if k == 0 else 0.5)
    r.belt(dye if k == 0 else leather, wide=0.070 if k == 0 else 0.040, knot=k == 0, buckle=None if k == 0 else brass, triangles=200, off=0.010, made_of='wool' if k == 0 else 'leather', team=0.5 if k == 0 else 1.0)
    r.strap(leather, 'R', wide=0.030, on='torso')
    sword(r.waist + Vector((0.205, 0.030, -0.045)), (30, -8, 0), 0.72, 0.110, 0.026, M.hide('scabbard', (0.060, 0.032, 0.022), rough=0.5), brass, M.wood('grip wood', (0.30, 0.17, 0.08)), r, lay=True, wide=0.029)
    bows.case(r, r.waist + Vector((-0.215, 0.050, -0.020)), (30, 6, 0), 0.56, 0.125, 0.085, saddlery.leather('quiver', (0.24, 0.085, 0.036), 0.5), leather, arrows=10, name='quiver', decorated=(0.35, 0.65))
    r.cuff(leather, 'L', far=0.100)
    r.brows()
    if k == 0:
        turban(r, white, end=0.30)
        r.beard(0.040)
        r.mass(170, locks=8, size=0.40, lift=0.002)
        r.cloak(brown, long=0.92, team=1.0, trim=(0.07, pale), trim_team=1.0, clasp=None)
    else:
        turban(r, dye, end=0.0, team=0.0)
        veil(r, dye, team=0.0)
    horn, wrap = M.plain('horn belly', (0.085, 0.055, 0.035), 0.32), M.hide('grip', (0.17, 0.060, 0.030))
    bows.bow(r, M.wood('bow bark', (0.27, 0.15, 0.070), 0.5), horn, wrap, half=0.62, brace=0.170, head=iron, long=0.76, seed=k + 2)


_made = None


def build(k=0):
    global _made
    h = camel.Camel(**CAMELS[k])
    kinds, on_back, sheets, knobs, over = shadad(h, k)
    more, sheet = bags(h, k, over)
    kinds.update(more)
    head, rope, hangs = halter(h, k, knobs[0])
    kinds.update(head)
    solid = [h.body, *on_back, more['bags'][0][0]]
    under = maps.duplicate([*solid, *kinds['frame'][0]], 'mount')
    r = Rider(MEN[k], k, craft.tree_of(under), solid, 'camel', at=0.310, above=0.010, sheets=[*sheets, sheet], elbows=15)
    bpy.data.objects.remove(under)
    dress(k, r)
    r.finish()
    for kind, (things, *_) in kinds.items(): r.put('tack ' + kind, *things)
    r.put('tack rope', *rope)
    for kind, things in r.parts.items():
        for t in things:
            if t.type == 'MESH' and kind not in ('body', 'eyes'): saddlery.boxed(t)
    for kind, things in h.parts.items(): r.put('horse ' + kind, *things)
    worn = maps.duplicate([t for things, *_ in kinds.values() for t in things if t.type == 'MESH'], 'tack')
    h.sweated(craft.tree_of(worn), h.hair['rough'])
    bpy.data.objects.remove(worn)
    _made = (h, r, kinds, rope, hangs)
    return r.body, r.rig, r.parts


def pieces(body, rig, parts, k):
    from unit import Piece
    h, r, kinds, rope, hangs = _made
    for o in bpy.data.objects:
        if o.type == 'CURVES': o.hide_render = True
    for kind in parts: parts[kind] = [t for t in parts[kind] if t.type == 'MESH']
    saddlery.coarser([t for things in parts.values() for t in things])
    out = mounted.folded(r.pieces(3500))
    on = mounted.coat_weights(h.body)
    for kind, (things, made_of, triangles, bone, *team) in kinds.items():
        things = [t for t in things if t.type == 'MESH']
        if not triangles: continue
        solid = [t for t in things if 'stitches' not in t.name]
        if kind == 'tassels': solid, things = [t for t in things if 'core' in t.name], [t for t in things if 'core' not in t.name]
        out.append(Piece(maps.thin(maps.duplicate(solid, 'low ' + kind), triangles), things, made_of, bone or on, team=team[0] if team else 1.0, reach=0.016 if kind in ('pad', 'rug', 'bags', 'tassels') else 0.010, far=kind != 'tassels'))
    out.append(Piece(maps.thin(maps.duplicate(rope, 'low rope'), 120), rope, 'wool', hangs, alone=True, reach=0.008))
    out += mounted.pieces(h)
    for p in out:
        if not p.hair and maps.count(p.low) > 40: maps.charts(p.low)
    return out


def _couch(arms):
    """A camel goes down as it lies down: onto its knees, then its haunches, then its belly; its neck sinks last, and the rider over the front knob"""
    def pose(down, pitch, nod, fold, hind, lean, limp, lean_over=0.0):
        def set_(p):
            h = p.horse
            h.shift(up=-down, ahead=0.10 * limp)
            h.turn('body', down=pitch, lean=lean_over)
            h.turn('croup', down=-pitch * 0.6)
            h.turn('neck', down=nod * 0.55, left=8 * limp)
            h.turn('neck2', down=nod * 0.45, left=10 * limp)
            h.turn('poll', down=8 * limp)
            h.turn('tail', down=6, left=14 * limp)
            for leg, k in (('fore', fold), ('hind', hind)):
                for side in 'LR':
                    h.leg(leg, side, ahead=(0.16 if leg == 'fore' else 0.34) * k / 90 + 0.06 * limp, up=(0.09 if leg == 'fore' else 0.03) * k / 90, hoof=k * (1.0 if leg == 'fore' else 0.15), pastern=k * (0.9 if leg == 'fore' else 0.3), cannon=k * (0.95 if leg == 'fore' else -0.55))
            p.rider(lean=lean, tilt=-9 * limp, twist=10 * limp, look=(20 * limp, 12 * limp, 0), trunk=(18 * limp, 0, -8 * limp), cloak=(-10, 0, 10 * limp))
            arms(p, limp, nod)
        return set_
    return 1.5, [(0.0, pose(0, 0, 4, 0, 0, 0, 0)), (0.18, pose(0.02, -5, -16, 10, 4, -10, 0.1)), (0.55, pose(0.34, 15, 10, 86, 20, 16, 0.4)), (0.95, pose(0.60, 6, 16, 92, 66, 26, 0.75, 3)), (1.25, pose(0.72, 1, 34, 92, 90, 34, 1.0, 6)), (1.5, pose(0.73, 1, 38, 92, 92, 34, 1.0, 6))]


def actions(rig):
    out, how = {}, How
    slow = {'head': -2, 'torso': 1}
    for name, (seconds, keys) in bows.idles(how).items(): out[name] = mounted.action(rig, name, seconds, keys, late=slow)
    arms = bows.arms_of(how)
    for gait, name in (('walk', 'gait0'), ('trot', 'gait1'), ('canter', 'gait2'), ('gallop', 'gait3')): out[name] = mounted.going(rig, gait, arms, name=name)
    out['walk'] = mounted.going(rig, 'trot', arms, name='walk')
    seconds, keys = bows.shooting(how)
    out['attack'] = mounted.action(rig, 'attack', seconds, keys)
    seconds, keys = bows.flinch(how)
    out['hit'] = mounted.action(rig, 'hit', seconds, keys)
    seconds, keys = bows.fall(how, _couch)
    out['die'] = mounted.action(rig, 'die', seconds, keys, cyclic=False)
    return out


if __name__ == '__main__':
    S, k = sys.argv[1], int(sys.argv[2])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build(k)
    _made[0].grow(int(sys.argv[3]) if len(sys.argv) > 3 else 800000)
    for o in bpy.data.objects:
        if o.type == 'MESH' and (o.name.split('.')[0].endswith(('sheet', 'locks', 'core', 'within', 'backing')) or o.get('bake only') or o.name.startswith(('under saddle', 'low '))): o.hide_render = True
    bpy.ops.wm.save_as_mainfile(filepath=f'{S}/work/hm-Camel{k}.blend')

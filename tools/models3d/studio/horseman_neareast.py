"""
The horsemen of the Near East: riders of the Persian satraps, about 400 to 330 BC, after the painted sarcophagus of Altikulac and the colours of the Alexander Sarcophagus. Both wear the soft yellow cap that covers chin
and mouth. The first is armoured: smooth red-brown corselet, two rows of pale strips below the belt, a tall guard behind the neck. The second wears the crimson coat with its blue border, and a cloak flies behind him.
A cloth with pointed tongues along its rear edge is all the saddle there is. The horse: tall and heavy, its mane cut, the forelock bound in a tuft, the tail knotted up. Sources: docs/ios-port/units/Mounted.md
"""
import math
import bpy  # before bmesh, which it brings along
from mathutils import Matrix, Vector
import craft
import horse_hair
import materials as M
import saddlery
import tack
from horseman import _doubling, _man, in_hand, spear, sword

MEN = (_man('soldier', 12, 0.50, {'caucasian': 0.8, 'asian': 0.2}, skin='middleage_caucasian_male', tint=(0.70, 0.52, 0.40), hair=(0.022, 0.016, 0.013), iris=(0.060, 0.032, 0.016)),
       _man('lean', 41, 0.35, {'caucasian': 0.8, 'asian': 0.2}, skin='young_caucasian_male', tint=(0.68, 0.50, 0.38), hair=(0.028, 0.019, 0.014), iris=(0.055, 0.030, 0.016)))
HORSES = (dict(coat='chestnut', build='nisean', white=(0, 0, 0.14, 0), blaze=0.22, mane='hogged', tail='knotted', forelock='tuft', seed=6, rough=0.25),
          dict(coat='white', build='nisean', mane='hogged', tail='knotted', forelock='tuft', seed=9, rough=0.25))


def tack_of(k, h):
    s = h.size
    leather, bronze = saddlery.leather(f'rein leather {k}', ((0.26, 0.045, 0.022), (0.12, 0.060, 0.034))[k]), M.metal('bronze', (0.60, 0.37, 0.12))
    sewn = saddlery.thread()
    head, tied = tack.bridle(h, leather, bronze, 's', wide=0.021, sewn=sewn, disc_size=0.020, buckles=None)
    front, rear = h.at('foreBladeL').y + 0.01 * s, h.at('body').y + 0.03 * s
    border, field = ((0.62, 0.52, 0.34), (0.56, 0.47, 0.32))[k], (0.80, 0.80, 0.80)
    cloth = tack.spread(h, front, rear, 0.47 * s, saddlery.blanket(f'saddle cloth {k}', field, 0.25, threads=560, stripes=[(0.022, 0.030, (0.055, 0.075, 0.19)), (0.040, 0.046, border)]), off=0.008)
    edges, sheet = saddlery.finished(cloth, saddlery.blanket(f'cloth border {k}', border, 0.25), 0.006, 0.0050, seed=k + 1)
    tongues = tack.lappets(h, rear - 0.006, [0.055 + 0.050 * i for i in range(9)], 0.105, 0.046, saddlery.wool(f'tongues {k}', (0.80, 0.80, 0.80), 700, 0.5))
    over = craft.tree_of(cloth)
    belt = tack.girth(h, h.at('foreBladeL').y + 0.16 * s, leather, over=over, sewn=sewn)
    strap, p, n = tack.breast(h, front + 0.03, leather, wide=0.030, sewn=sewn)
    wool_ = saddlery.wool('tassel wool', ((0.055, 0.075, 0.19), (0.36, 0.035, 0.030))[k], 500, 0.4)
    metal, hang = [], []
    for a, o in tack.along(p, n, (0.22, 0.36, 0.50, 0.64, 0.78)):
        metal.append(tack.disc(a + o * 0.006, o, 0.016 * s, bronze))
        lot = horse_hair.brush([a + o * 0.012 + Vector((0, 0, -0.012)), a + o * 0.014 + Vector((0, 0, -0.045)), a + o * 0.012 + Vector((0, 0, -0.085))], [0.006, 0.012, 0.011], ((0.055, 0.075, 0.19), (0.36, 0.035, 0.030))[k], 1500, 5, 0.0012, 0.002, kind='tassel')
        hang += [lot.curves(), lot.bands(160, 0.0030)]
        hang[-1]['bake only'] = True
    skin = horse_hair._Skin(h.body)
    red = saddlery.wool('red ribbon', (0.44, 0.050, 0.030), 800, 0.3)
    b = skin.now((0, 0.600, 1.180))[0]
    f, _ = skin.now((0, -1.262, 1.858 - 0.024))
    ties = [tack.binding(h, b + (0, 0.014 * s, -0.060 * s), (0, 0.1, -1), 0.028 * s, red, 4, 0.0040, rest=False)]
    tie2 = [tack.binding(h, f + (0, -0.010 * s, 0.045 * s), (0, -0.3, 1), 0.0125 * s, red, 4, 0.0032, rest=False)]
    return dict(head=(head, 'leather', 560, 'poll'), cloth=([cloth, edges[0]], 'wool', 400, None, 0.5 if k else 0.0), tongues=(tongues, 'wool', 420, None, 0.0 if k else 0.5), straps=([*belt, *strap], 'leather', 300, None),
                metal=(metal, 'bronze', 120, None), hang=(hang, 'wool', 0, None), ties=(ties, 'wool', 44, 'tail'), ties2=(tie2, 'wool', 36, 'poll')), tied, [cloth], [sheet]


def dress(k, h, r, tied):
    wool = saddlery.wool
    dye, crimson = wool('dyed wool', (0.80, 0.80, 0.80), 1000), wool('crimson wool', (0.300, 0.022, 0.030), 1000)
    ochre, pale, blue = wool('ochre felt', (0.62, 0.36, 0.060), 500, 1.0, soft=0.6), wool('pale linen', (0.62, 0.56, 0.44), 1300, 0.6), wool('blue wool', (0.035, 0.080, 0.22), 1000)
    leather, shoe = saddlery.leather('belt leather', (0.15, 0.065, 0.032)), saddlery.leather('blue shoe', (0.115, 0.135, 0.165), 0.6, 0.2)
    bronze, iron = M.metal('bronze', (0.60, 0.37, 0.12)), M.metal('iron', (0.30, 0.29, 0.285), 0.42, patina=(0.115, 0.060, 0.034))
    gold = M.metal('gold', (0.72, 0.46, 0.13), 0.28, corroded=0.0, patina=(0.45, 0.27, 0.08))
    r.trousers(ochre, 0.008, bottom=0.018, triangles=430)
    r.boots(shoe, high=0.045, laces=pale, triangles=210, toe=0.010)
    own = crimson if k == 0 else dye
    r.shirt(own, sleeve=1.90, slack=0.04, triangles=900, team=1.0 if k == 0 else 0.5, **(dict(folds=0.006, loose=0.0, belted=0.0) if k == 0 else dict(folds=0.010)))
    for s in 'LR': r.turnup(blue if k else pale, s, near=0.006, far=0.036, off=0.022, triangles=70)
    if k == 0:
        r.lap(own, long=0.50, trim=(0.08, pale), trim_team=1.0, name='lap', triangles=460, steep=0.28)
        body = M.plain('red corselet', (0.235, 0.060, 0.042), 0.55, bumps=18, deep=0.0016)
        vest = r.vest(body, thick=0.007, triangles=520, scoop=0.25)
        linen = saddlery.leather('pale hide strips', (0.56, 0.49, 0.37), 0.7, 0.1)
        r.pteryges(linen, 0.235, 27, 0.043, 0.006, hem=(0.34, 0.030, 0.034))
        r.pteryges(linen, 0.145, 27, 0.045, 0.011, turned=0.5, hem=(0.34, 0.030, 0.034))
        _doubling(r, vest, body, leather, bronze)
        r.belt(linen, wide=0.050, buckle=bronze, knot=True, triangles=190, off=0.016)
        r.neckguard(body, linen)
    else:
        r.lap(own, long=0.47, trim=(0.10, blue), trim_team=1.0, name='lap', triangles=560, steep=0.26, team=0.5, folds=13)
        r.band_on(blue, [r.neck + Vector((0, -0.05, -0.030)), r.neck + Vector((0, -0.05, -0.12)), r.waist + Vector((0, -0.05, 0.02))], 0.062, 'border')
        r.belt(leather, wide=0.034, buckle=gold, knot=True, triangles=190, off=0.009)
    sword(r.waist + Vector((-0.185, -0.040, -0.050)), (-34, 6, 0), 0.44, 0.110, 0.026, M.hide('akinakes case', (0.16, 0.070, 0.035), rough=0.5), gold, M.wood('grip wood', (0.30, 0.17, 0.08)), r, pommel='lobes', lay=True, triangles=160, wide=0.029)
    r.hood(ochre, [((0, 0.000, -0.060), 0.084), ((0, 0.004, 0.006), 0.076), ((0, -0.014, 0.052), 0.056), ((0, -0.052, 0.066), 0.040), ((0, -0.088, 0.044), 0.026)], low=0.074, high=0.020, half=0.054)
    for s in (1, -1):  # the long flaps, crossed and hanging
        c = r.neck
        r.band_on(ochre, [c + Vector((s * 0.055, -0.05, 0.030)), c + Vector((s * 0.020, -0.05, -0.020)), c + Vector((-s * 0.030, -0.05, -0.085))], 0.044, 'flap', triangles=44, thick=0.0045, lie=r.over())
    r.brows()
    if k: r.cloak(wool('kandys', (0.255, 0.018, 0.026), 800, 1.4), long=0.95, team=1.0, trim=(0.05, pale), trim_team=1.0, clasp=gold)
    cornel = M.wood('cornel', (0.36, 0.20, 0.10), 0.5)
    shaft = in_hand(r, spear(2.15 if k == 0 else 1.75, cornel, iron, bronze, behind=0.45, blade=0.21, wide=0.019, thick=0.0115))
    if k:  # the second javelin, in the same fist
        other = in_hand(r, spear(1.70, cornel, iron, bronze, behind=0.43, blade=0.19, wide=0.017, thick=0.0108), turn=Matrix.Translation((0.004, 0.021, 0.03)) @ Matrix.Rotation(math.radians(1.6), 4, 'X'))
        shaft += other
    r.put('spear', *shaft)
    r.simple(shaft, 190 if k == 0 else 260, 'wood', 'handR', alone=True, reach=0.008)

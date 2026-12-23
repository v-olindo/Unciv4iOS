"""
Soft shadows where parts meet (ambient occlusion), baked into the vertex colours of the detailed meshes.
Uses Blender's ray caster, a build-time tool only: pip install bpy (see README.md).
"""
from math import cos, pi, sin, sqrt
import geometry
from figure import ALL
from rigs import pose_at

RAYS, REACH = 48, 0.34  # of the figure's metres
_DIRECTIONS = []
for i in range(RAYS):
    # Even over the upper hemisphere, denser around the normal
    r, a = sqrt((i + 0.5) / RAYS), i * 2.399963
    _DIRECTIONS.append((r * cos(a), r * sin(a), sqrt(1 - r * r)))


def trim(figure, moments=(('idle', 0.0), ('walk', 0.18), ('walk', 0.54), ('attack', 0.25), ('attack', 0.45), ('die', 1.2), ('guard', 0.0), ('rest', 0.0), ('idle2', 0.0)), rays=14):
    """Drops triangles that no light reaches in any of these moments: skin under clothes, cloth under armour"""
    import bpy  # noqa
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    rig = figure.rig.stylised()
    v = figure.vertices
    points, normals = np.array([a[:3] for a in v]) / figure.metre, np.array([a[3:6] for a in v])
    first, second, weight = np.array([a[10] for a in v]), np.array([a[11] for a in v]), np.array([a[12] for a in v])[:, None]
    triangles = np.array(figure.indices).reshape(-1, 3)
    apart = np.isin(first[triangles[:, 0]], [i for i, b in enumerate(figure.bones) if b in ('flash', 'smoke', 'shot')])
    spots = np.concatenate((triangles, triangles[:, :1]), 1)
    masks = np.array([v[t[0]][15] for t in triangles])
    left = np.zeros(len(triangles), int)
    for bit in ((1, 2, 4) if (masks != ALL).any() else (ALL,)):
        worn = (masks & bit) > 0
        left[worn & _seen(figure, rig, points, normals, first, second, weight, triangles, spots, apart, worn, moments, rays)] |= bit
    # A triangle that nobody sees in one outfit is left out of that one only
    before = len(triangles)
    whole = {}
    vertices, indices = [], []
    for triangle, mask in zip(triangles, left):
        if not mask: continue
        for i in triangle:
            key = (int(i), int(mask))
            if key not in whole:
                whole[key] = len(vertices)
                vertices.append(v[i][:15] + (int(mask),) + v[i][16:])
            indices.append(whole[key])
    figure.vertices, figure.indices, figure.index = vertices, indices, {}
    return before - len(indices) // 3


def _seen(figure, rig, points, normals, first, second, weight, triangles, spots, apart, worn, moments, rays):
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    seen = apart | ~worn
    directions = np.array(_DIRECTIONS)[np.linspace(0, RAYS - 1, rays).astype(int)]
    for moment, (clip, seconds) in enumerate(moments):
        if clip not in figure.rig.clips: continue
        pose, _ = pose_at(figure.rig.clips[clip], seconds)
        bones = np.array([rig.posed(b, pose) for b in figure.bones])
        def turned(x, w): return (np.einsum('nij,nj->ni', bones[first][:, :, :3], x) + w * bones[first][:, :, 3]) * weight + (np.einsum('nij,nj->ni', bones[second][:, :, :3], x) + w * bones[second][:, :, 3]) * (1 - weight)
        p, n = turned(points, 1), turned(normals, 0)
        tree = BVHTree.FromPolygons(p.tolist(), triangles[~apart & worn].tolist(), epsilon=0.0)
        middle, out = p[triangles].mean(axis=1), n[triangles].mean(axis=1)
        for t in np.flatnonzero(~seen):
            up = geometry.unit(tuple(out[t]))
            side, across = geometry.frame(up)
            corners = p[triangles[t]]
            # Thoroughly at rest; what is still hidden then only gets a glance in the other poses
            for start in (middle[t], *(middle[t] * 0.2 + c * 0.8 for c in corners)) if not moment else (middle[t],):
                start = Vector(start) + Vector(up) * 0.004
                if any(tree.ray_cast(start, Vector([side[k] * d[0] + across[k] * d[1] + up[k] * d[2] for k in range(3)]), 0.6)[0] is None for d in (directions if not moment else directions[::2])):
                    seen[t] = True
                    break
    return seen


def _bulge(points, normals, triangles):
    """How much the surface bends outwards (above 0) or inwards at each point"""
    places, around, count = {}, {}, {}
    keys = [tuple(round(c, 4) for c in p) for p in points]
    for triangle in triangles:
        for i in triangle:
            for j in triangle:
                away = geometry.sub(points[i], points[j])
                length = geometry.dot(away, away) ** 0.5
                if length < 1e-5: continue
                around[keys[i]] = around.get(keys[i], 0.0) + geometry.dot(normals[i], away) / length
                count[keys[i]] = count.get(keys[i], 0) + 1
    return [around.get(k, 0.0) / count.get(k, 1) for k in keys]


# How much light and wear there is on ridges, by material: cloth, skin, leather and wood, metal, fur, paint of ships
_WEAR = (0.55, 0.22, 0.60, 0.75, 0.40, 0.30)


def bake(figure, strength=0.80):
    outfits = {v[15] for v in figure.vertices}
    shades = [_shades(figure, strength, bit) for bit in ((1, 2, 4) if outfits != {ALL} else (ALL,))]
    points, normals, ground = shades[0][1:]
    out = []
    triangles = [tuple(figure.indices[i:i + 3]) for i in range(0, len(figure.indices), 3)]
    bulge = _bulge(points, normals, triangles)
    for i, (v, p, b) in enumerate(zip(figure.vertices, points, bulge)):
        light = [s[0][i] for s in shades if s[0][i] is not None]
        if not light:
            out.append(v)
            continue
        k = sum(light) / len(light) * (1 + _WEAR[v[13]] * max(-0.5, min(0.5, b)))
        # Dust of the road up to the knees, not at sea
        dust = 0.0 if v[13] == 5 else 0.55 * max(0.0, 1 - (p[1] - ground) / 0.42) ** 1.5
        # Shadows keep some warmth
        warm = (1.0, 1.0) if v[13] == 3 else (1.12, 1.18)  # but not on metal
        out.append(v[:6] + tuple(min(1.0, c * k ** w * (1 - dust * (1 - d))) for c, w, d in zip(v[6:9], (1.0, *warm), (0.86, 0.76, 0.62))) + v[9:])
    figure.vertices = out
    return figure


def _shades(figure, strength, bit):
    """How much light reaches each vertex when a person wears one of the outfits (None: not there), places, normals, height of the ground"""
    import bpy  # noqa: makes mathutils available
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    pose, _ = pose_at(figure.rig.clips['idle'], 0.0)
    rig = figure.rig.stylised()
    bones = [rig.posed(b, pose) for b in figure.bones]
    metre = figure.metre
    points, normals = [], []
    for v in figure.vertices:
        p, n = tuple(c / metre for c in v[:3]), v[3:6]
        a, b, w = bones[v[10]], bones[v[11]], v[12]
        points.append(geometry.lerp(geometry.point(b, p), geometry.point(a, p), w))
        normals.append(geometry.unit(geometry.lerp(geometry.direction(b, n), geometry.direction(a, n), w)))
    hidden = {i for i, b in enumerate(figure.bones) if b in ('flash', 'smoke')}
    triangles = [tuple(figure.indices[i:i + 3]) for i in range(0, len(figure.indices), 3) if figure.vertices[figure.indices[i]][15] & bit]
    tree = BVHTree.FromPolygons(points, [t for t in triangles if figure.vertices[t[0]][10] not in hidden], epsilon=0.0)
    ground = min(p[1] for p, v in zip(points, figure.vertices) if v[10] not in hidden)
    shade, buried = {}, set()
    keys = []
    for v, p, n in zip(figure.vertices, points, normals):
        if v[10] in hidden or not v[15] & bit:
            keys.append(None)
            continue
        key = tuple(round(c, 3) for c in p) + tuple(round(c, 1) for c in n)
        if key not in shade:
            side, up = geometry.frame(n)
            start = Vector(geometry.add(p, geometry.scale(n, 0.006)))
            dark, inside = 0.0, 0
            for x, y, z in _DIRECTIONS:
                d = tuple(side[k] * x + up[k] * y + n[k] * z for k in range(3))
                hit = tree.ray_cast(start, Vector(d), REACH)
                if hit[0] is not None:
                    dark += 1 - (hit[3] / REACH) ** 2 * 0.8
                    inside += hit[1].dot(Vector(d)) > 0
                elif d[1] < 0 and p[1] - ground < REACH * -d[1]: dark += 0.35
            shade[key] = 1 - strength * dark / RAYS
            if inside > RAYS * 0.45 or dark > RAYS * 0.88: buried.add(key)
        keys.append(key)
    # Corners inside another part are dark but not seen. They must not darken what is seen between them and the next corner.
    next_to = {}
    for triangle in triangles:
        for i in triangle:
            for j in triangle:
                if keys[i] in buried and keys[j] is not None and keys[j] not in buried: next_to.setdefault(keys[i], set()).add(keys[j])
    for key in buried: shade[key] = sum(shade[k] for k in next_to[key]) / len(next_to[key]) if key in next_to else max(shade[key], 0.8)
    return [None if key is None else shade[key] for key in keys], points, normals, ground

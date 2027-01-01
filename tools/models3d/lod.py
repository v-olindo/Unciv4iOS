"""The realistic figure for afar: the finished detailed mesh, thinned out by Blender to about the size of the simple one."""
import numpy as np

GRID = 0.026  # of a tile
SMALLEST = 0.030  # of the figure's metres: rivets, buttons and laces are gone at this distance
PASSING = ('flash', 'smoke', 'shot')  # bones of what appears for a moment only


def _pieces(points, triangles):
    """Number of the connected piece of each point"""
    parent = np.arange(len(points))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a, b, c in triangles.tolist():
        ra, rb, rc = find(a), find(b), find(c)
        parent[rb] = ra
        parent[find(rc)] = ra
    return np.array([find(i) for i in range(len(points))])


def thinned(figure, count):
    """A figure with the same bones and looks and at most [count] triangles"""
    if len(figure.indices) // 3 <= count: return figure
    smallest, aim = SMALLEST, count
    while True:
        out = _thinned(figure, aim, smallest)
        if len(out.indices) // 3 <= count: return out
        # Loose bits cannot be thinned any further, so more of them have to go
        smallest, aim = smallest * 1.35, max(round(aim * 0.94), count // 3)


def _thinned(figure, count, smallest):
    import bpy
    from mathutils.bvhtree import BVHTree
    v = figure.vertices
    rows = np.array([a[:16] for a in v], float)
    triangles = np.array(figure.indices).reshape(-1, 3)
    # Wind every triangle so that its corners tell the outside, as its normals do: thinning keeps that
    p = rows[triangles][:, :, :3]
    turned = np.einsum('ij,ij->i', np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), rows[triangles][:, :, 3:6].sum(axis=1)) < 0
    triangles[turned] = triangles[turned][:, ::-1]
    # Join what only colours or creases kept apart
    # But never a flash with the muzzle it touches: it is hidden far away, and would draw the muzzle along
    passing = np.isin(rows[:, 10], [i for i, name in enumerate(figure.bones) if name in PASSING])
    keys, first, number = np.unique(np.column_stack((np.round(rows[:, :3] / figure.metre, 4), passing)), axis=0, return_index=True, return_inverse=True)
    keys, number = keys[:, :3], number.reshape(-1)
    points, joined = keys, number[triangles]
    # The same shape in other colours for another outfit: twins that are joined could not be thinned
    _, which, times = np.unique(np.sort(joined, axis=1), axis=0, return_inverse=True, return_counts=True)
    layer = np.where(times[which.reshape(-1)] > 1, rows[triangles[:, 0]][:, 15].astype(int), 0)
    if layer.any():
        apart, number = np.unique(np.stack((np.repeat(layer, 3), joined.reshape(-1)), 1), axis=0, return_inverse=True)
        points, first, joined = keys[apart[:, 1]], first[apart[:, 1]], number.reshape(-1, 3)
    fine = (joined[:, 0] != joined[:, 1]) & (joined[:, 1] != joined[:, 2]) & (joined[:, 0] != joined[:, 2])
    triangles, joined = triangles[fine], joined[fine]
    piece = _pieces(points, joined)
    # Hair and fur are full of holes where trimming has been, which thinning cannot close: points of one cell of a grid become one
    number = np.arange(len(points))
    for p in np.unique(piece[joined[rows[triangles[:, 0]][:, 13] == 4][:, 0]]):
        own = np.flatnonzero(piece == p)
        if (piece[joined[:, 0]] == p).sum() < 200 or np.ptp(points[own], axis=0).max() > 0.42: continue
        _, start, cell = np.unique(np.floor(points[own] / GRID), axis=0, return_index=True, return_inverse=True)
        cell = cell.reshape(-1)
        middle = np.stack([np.bincount(cell, points[own][:, k]) / np.bincount(cell) for k in range(3)], 1)
        number[own] = own[start][cell]
        points[own[start]] = middle
    joined = number[joined]
    fine = (joined[:, 0] != joined[:, 1]) & (joined[:, 1] != joined[:, 2]) & (joined[:, 0] != joined[:, 2])
    triangles, joined = triangles[fine], joined[fine]
    _, once = np.unique(np.sort(joined, axis=1), axis=0, return_index=True)
    triangles, joined = triangles[np.sort(once)], joined[np.sort(once)]
    # What bake.trim hid of a piece in one outfit only leaves seams that stop the thinning. Hidden it stays without being left out.
    outfits = rows[triangles[:, 0]][:, 15].astype(int)
    union = np.zeros(len(points), int)
    np.bitwise_or.at(union, piece[joined[:, 0]], outfits)
    outfits = union[piece[joined[:, 0]]]
    keep, whole = np.ones(len(points), bool), np.zeros(len(points), bool)
    counts = dict(zip(*np.unique(piece[joined[:, 0]], return_counts=True)))
    for p in np.unique(piece):
        own = piece == p
        size = np.sort(np.ptp(points[own], axis=0))
        if size[2] < smallest or size[1] < smallest * 0.37: keep[own] = False
        elif counts.get(p, 0) <= 8 and size[1] > 0.018: whole[own] = True  # painted shapes: nothing to gain
    chosen = keep[joined[:, 0]]
    as_is = triangles[chosen & whole[joined[:, 0]]]
    as_is_outfits = outfits[chosen & whole[joined[:, 0]]]
    if len(as_is) > count * 0.25: as_is = as_is[:0]
    else: chosen &= ~whole[joined[:, 0]]
    count -= len(as_is)
    triangles, joined = triangles[chosen], joined[chosen]
    used, joined = np.unique(joined, return_inverse=True)
    joined = joined.reshape(-1, 3)
    points = points[used]
    groups, group = np.unique(np.column_stack((rows[triangles[:, 0]][:, [9, 13]], outfits[chosen])), axis=0, return_inverse=True)  # team, material, outfits
    group = group.reshape(-1)

    data = bpy.data.meshes.new('figure')
    data.from_pydata(points.tolist(), [], joined.tolist())
    for i in range(len(groups)): data.materials.append(bpy.data.materials.new('m'))
    data.polygons.foreach_set('material_index', group.astype(np.int32))
    paint = data.color_attributes.new('paint', 'FLOAT_COLOR', 'CORNER')
    paint.data.foreach_set('color', np.concatenate((rows[triangles.reshape(-1), 6:9], np.ones((len(triangles) * 3, 1))), 1).reshape(-1))
    thing = bpy.data.objects.new('figure', data)
    bpy.context.scene.collection.objects.link(thing)
    for name in figure.bones: thing.vertex_groups.new(name=name)
    source = first[used]
    for i, k in enumerate(source.tolist()):
        thing.vertex_groups[int(rows[k, 10])].add([i], rows[k, 12], 'ADD')
        if rows[k, 11] != rows[k, 10]: thing.vertex_groups[int(rows[k, 11])].add([i], 1 - rows[k, 12], 'ADD')
    thin = thing.modifiers.new('thin', 'DECIMATE')
    thin.ratio = min(1.0, count / len(joined))
    thin.use_collapse_triangulate = True
    finished = thing.evaluated_get(bpy.context.evaluated_depsgraph_get())
    result = finished.to_mesh()
    result.calc_loop_triangles()
    at = np.array([p.co[:] for p in result.vertices])
    weights = []
    for p in result.vertices:
        best = sorted(((g.weight, g.group) for g in p.groups), reverse=True)[:2] or [(1.0, 0)]
        total = sum(w for w, _ in best) or 1.0
        weights.append((best[0][1], best[1][1] if len(best) > 1 else best[0][1], best[0][0] / total if len(best) > 1 else 1.0))
    colors = np.array([c.color[:3] for c in result.color_attributes['paint'].data])
    faces = [(tuple(t.vertices), tuple(t.loops), groups[result.polygons[t.polygon_index].material_index]) for t in result.loop_triangles]
    finished.to_mesh_clear()
    bpy.data.objects.remove(thing)
    bpy.data.meshes.remove(data)

    # Light falls on it as on the original: normals from the nearest place there that faces the same way
    tree = BVHTree.FromPolygons(points.tolist(), joined.tolist())
    smooth = rows[triangles][:, :, 3:6].mean(axis=1)
    out, index, indices, met = [], {}, [], {}
    for corners, loops, (team, material, outfits) in faces:
        a, b, c = (at[i] for i in corners)
        own = np.cross(b - a, c - a)
        size = np.linalg.norm(own)
        if size < 1e-9: continue
        own /= size
        for i, loop in zip(corners, loops):
            near = [smooth[k] for _, _, k, _ in tree.find_nearest_range(at[i].tolist(), 0.03)[:14]]
            near = [n for n in near if n @ own > 0.35]
            n = np.mean(near, axis=0) if near else own
            n /= max(np.linalg.norm(n), 1e-9)
            # One vertex does for all the triangles around it that bend gently and share a surface
            known = met.setdefault((i, team, material, outfits), [])
            again = next((k for m, k in known if m @ n > 0.55), None)
            if again is not None:
                indices.append(again)
                continue
            bone0, bone1, w = weights[i]
            vertex = tuple(round(k * figure.metre, 4) for k in at[i].tolist()) + tuple(round(k, 2) for k in n.tolist()) + tuple(round(min(1.0, max(0.0, k)), 2) for k in colors[loop].tolist()) \
                + (team, bone0, bone1, round(w, 2), int(material), 3, int(outfits))
            known.append((n, len(out)))
            indices.append(len(out))
            out.append(vertex)
    for i, mask in zip(as_is.reshape(-1).tolist(), np.repeat(as_is_outfits, 3).tolist() if len(as_is) else ()):
        vertex = tuple(v[i][:14]) + (3 + v[i][14] // 4 * 4, mask)
        if vertex not in index:
            index[vertex] = len(out)
            out.append(vertex)
        indices.append(index[vertex])
    figure = figure.copy_empty()
    figure.vertices, figure.indices = out, indices
    return figure

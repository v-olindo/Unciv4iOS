"""Models a patch of a wall, roof or street in Blender, in metres: x along it, y up it, z out of it. It repeats in x, and in y unless it has a foot.

Each piece is made with Blender's own tools: stones and bricks are outlines that are extruded, bevelled and inset (bmesh), tiles are profiles extruded along the slope and
given a thickness, stalks and logs are curves with a round bevel, pebbles are convex hulls laid out by Instance on Points, and surfaces without units are grids
shaped by Geometry Nodes (fields.py). What is uneven is displaced by Blender's Noise Texture. numpy draws lots for where things lie, and carries lists to and fro.

Every point has three attributes, which bake.py reads:
  own    colour relative to the material's base colour, times the mask      mask 1: the material itself
  other  a colour of its own (linear), times 1 - mask                       mask 0: something else, such as mortar, earth or glass
  wear   factor on the material's roughness times the mask, roughness itself times 1 - mask, the mask
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, geometry

from fields import X, Y, Color, Field, Graph, made, math as step, pick


class Patch:
    def __init__(self, width, height, seed, second=(0.3, 0.27, 0.22), tiles_up=True):
        self.w, self.h, self.second, self.tiles_up = width, height, np.array(second, float), tiles_up
        self.rng = np.random.default_rng(seed)
        self.pieces, self.stalks, self.faces = {}, {}, 0
        # By whether it is repeated in x and in y. What runs all along is there already; twice in one place it would shade itself
        self.groups = {}

    def noise(self, x, y, cell, seed=0, octaves=3, cell_y=None):
        """Smooth, about -1 to 1, repeating with the patch. Of fields only, see fields.py"""
        return made("noise", x, y, self.w, self.h, cell, cell_y or cell, seed, octaves)

    def tone(self, spread, hue=0.0):
        """Of one brick or tile: a factor for each channel"""
        f, w = math.exp(self.rng.normal(0, spread)), self.rng.normal(0, hue)
        return np.array([f * (1 + w), f, f * (1 - w)])

    # --- putting things into the scene ---

    def _group(self, across, up):
        key = bool(across), bool(up and self.tiles_up)
        if key not in self.groups: self.groups[key] = bpy.data.collections.new("repeated %d %d" % key)
        return self.groups[key]

    def _enter(self, name, mesh, across=True, up=True):
        item = bpy.data.objects.new(name, mesh)
        self._group(across, up).objects.link(item)
        return item

    def _nodes(self, item, name):
        """A Geometry Nodes modifier. @return its tree, what comes in, and what to call with what goes out"""
        tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
        for way in ("INPUT", "OUTPUT"): tree.interface.new_socket("Geometry", in_out=way, socket_type="NodeSocketGeometry")
        come, go = tree.nodes.new("NodeGroupInput"), tree.nodes.new("NodeGroupOutput")
        item.modifiers.new(name, "NODES").node_group = tree
        def finish(socket):
            smooth = tree.nodes.new("GeometryNodeSetShadeSmooth")
            tree.links.new(socket, smooth.inputs[0]); tree.links.new(smooth.outputs[0], go.inputs[0])
        return tree, come.outputs[0], finish

    def surface(self, x0, x1, y0, y1, nx, ny, height, color, mask=1.0, rough=1.0, move=None):
        """A grid that Geometry Nodes shape and paint. height, color, mask and rough: values, or functions of x and y. move: how far the points slide"""
        item = self._enter("surface", bpy.data.meshes.new("surface"), x1 - x0 < self.w * 1.001, y1 - y0 < self.h * 1.001)
        tree, _, finish = self._nodes(item, "surface")
        grid = tree.nodes.new("GeometryNodeMeshGrid")
        for name, value in (("Size X", x1 - x0), ("Size Y", y1 - y0), ("Vertices X", int(nx)), ("Vertices Y", int(ny))): grid.inputs[name].default_value = value
        graph = Graph(tree)
        placed = graph.move(grid.outputs[0], (x0 + x1) / 2, (y0 + y1) / 2)
        value = lambda of: of(X, Y) if callable(of) else of
        painted = graph.paint(placed, value(color), value(mask), value(rough))
        shift = move(X, Y) if move else (0.0, 0.0)
        finish(graph.move(painted, *shift, value(height)))
        self.faces += int(nx - 1) * int(ny - 1)

    def _take(self, bm, color, mask, rough, grain=0.0, cell=(0.1, 0.1), uneven=0.0, free=None, seed=None, across=None):
        """A finished piece, to be joined with the others. Its noise belongs to it, so that it is the same at both edges of the patch.
        uneven: height of its bumps, free: for each point how much of that it gets"""
        mesh = bpy.data.meshes.new("piece")
        bm.to_mesh(mesh); bm.free()
        n, loops = len(mesh.vertices), len(mesh.loops)
        co, turn, count = np.empty(n * 3, np.float32), np.empty(loops, np.int32), np.empty(len(mesh.polygons), np.int32)
        mesh.vertices.foreach_get("co", co); mesh.loops.foreach_get("vertex_index", turn); mesh.polygons.foreach_get("loop_total", count)
        bpy.data.meshes.remove(mesh)
        self._join(co.reshape(-1, 3), turn, count, color, mask, rough, grain, cell, uneven, free, seed, across)

    def _join(self, co, turn, count, color, mask, rough, grain=0.0, cell=(0.1, 0.1), uneven=0.0, free=None, seed=None, across=None):
        n = len(co)
        # What runs all along is there already; twice in one place it would shade itself
        key = co[:, 0].max() - co[:, 0].min() < self.w if across is None else across, co[:, 1].max() - co[:, 1].min() < self.h
        seed = self.rng.integers(1 << 16) if seed is None else seed
        at = np.column_stack([co[:, 0] / cell[0], co[:, 1] / cell[1], np.full(n, seed * 1.37)])
        full = lambda v, *shape: np.broadcast_to(np.asarray(v, np.float32), (n, *shape))
        self.pieces.setdefault(key, []).append((co, turn, count, full(color, 3), full(mask), full(rough), at, full(uneven) * (1 if free is None else free), full(grain)))
        return co

    def finish(self):
        """Joins the pieces, and lets Blender's noise make them uneven. To be called once, when all is laid"""
        for sides, (a, b, r0, r1, tones, masks, roughs, more) in self.stalks.items(): self._bevelled(sides[0], a, b, r0, r1, tones, masks, roughs, more)
        for (across, up), parts in self.pieces.items():
            co, turn, count, color, mask, rough, at, uneven, grain = (np.concatenate([p[k] for p in parts]) for k in range(9))
            turn = turn + np.repeat(np.cumsum([0] + [len(p[0]) for p in parts[:-1]]), [len(p[1]) for p in parts]).astype(np.int32)
            mesh = bpy.data.meshes.new("pieces")
            mesh.vertices.add(len(co)); mesh.vertices.foreach_set("co", co.astype(np.float32).ravel())
            mesh.loops.add(len(turn)); mesh.loops.foreach_set("vertex_index", turn.astype(np.int32))
            mesh.polygons.add(len(count)); mesh.polygons.foreach_set("loop_start", (np.cumsum(count) - count).astype(np.int32))
            for name, kind, key, values in (("tone", "FLOAT_COLOR", "color", np.column_stack([color, mask])), ("at", "FLOAT_VECTOR", "vector", at), ("uneven", "FLOAT", "value", uneven), ("grain", "FLOAT", "value", grain), ("roughness", "FLOAT", "value", rough)):
                mesh.attributes.new(name, kind, "POINT").data.foreach_set(key, values.astype(np.float32).ravel())
            mesh.update(); mesh.validate()
            self.faces += len(count)
            self._unevenness(self._enter("pieces", mesh, across, up))

    def _unevenness(self, item):
        tree, come, finish = self._nodes(item, "uneven")
        graph = Graph(tree)
        def read(name, kind):
            node = tree.nodes.new("GeometryNodeInputNamedAttribute")
            node.data_type = kind
            node.inputs[0].default_value = name
            return node.outputs[0]
        def noise(shift, detail):
            move, node = tree.nodes.new("ShaderNodeVectorMath"), tree.nodes.new("ShaderNodeTexNoise")
            move.inputs[1].default_value = (shift, shift * 1.7, shift * 0.6)
            tree.links.new(read("at", "FLOAT_VECTOR"), move.inputs[0]); tree.links.new(move.outputs[0], node.inputs["Vector"])
            node.inputs["Scale"].default_value, node.inputs["Detail"].default_value, node.inputs["Roughness"].default_value = 1.0, detail, 0.55
            return graph.math("MULTIPLY", graph.math("SUBTRACT", node.outputs[0], 0.5), Graph.NOISE)
        tone = tree.nodes.new("FunctionNodeSeparateColor")
        tree.links.new(read("tone", "FLOAT_COLOR"), tone.inputs[0])
        light = graph.math("MAXIMUM", graph.math("ADD", graph.math("MULTIPLY", noise(5.3, 2.0), read("grain", "FLOAT")), 1.0), 0.05)
        # As fields, so that `paint` can go on from there
        def field(socket):
            out = Field("socket")
            graph.known[id(out)] = socket; graph.keep.append(out)
            return out
        light = field(light)
        painted = graph.paint(come, Color(*(field(tone.outputs[k]) * light for k in range(3))), field(tone.outputs[3]), field(read("roughness", "FLOAT")))
        finish(graph.move(painted, 0.0, 0.0, field(graph.math("MULTIPLY", noise(0.0, 2.0), read("uneven", "FLOAT")))))

    def place(self, scene):
        """Into the scene, once for each side on which it goes on"""
        self.finish()
        for (across, up), group in self.groups.items():
            for i in ((-1, 0, 1) if across else (0,)):
                for j in ((-1, 0, 1) if up else (0,)):
                    copy = bpy.data.objects.new("copy", None)
                    copy.instance_type, copy.instance_collection, copy.location = "COLLECTION", group, (i * self.w, j * self.h, 0)
                    scene.collection.objects.link(copy)

    # --- pieces ---

    def bed(self, z, step=0.04, bumps=0.004, cell=0.15, color=None, mask=0.0, rough=0.95, tone=0.15, height=None):
        """What everything lies in, or a whole surface. height(x, y) is added to z"""
        second = self.second if color is None else color
        self.surface(0, self.w, 0, self.h, math.ceil(self.w / step) + 1, math.ceil(self.h / step) + 1,
                     lambda x, y: z + bumps * self.noise(x, y, cell, 1) + (0.0 if height is None else height(x, y)),
                     second if callable(second) else lambda x, y: (1 + tone * self.noise(x, y, cell * 1.5, 2))[:, None] * np.asarray(second, float), mask, rough)

    def stone(self, outline, top, depth, chamfer=0.01, bulge=0.0, rough_face=0.0, cell=0.08, chips=0.0, tilt=(0, 0), tone=(1, 1, 1), step=0.05, grain=0.08, rough=1.0, mask=1.0, edge_tone=0.12, margin=0.0, worn=0.0):
        """A dressed or natural stone, a brick, a slab: a convex outline, extruded, its arrises bevelled and chipped, the face inset in rings that swell.
        margin: a drafted edge of this width, from which the middle stands proud. worn: how deep feet and wheels have hollowed it"""
        p = [Vector((float(x), float(y), 0)) for x, y in outline]
        if len(p) < 3: return
        centre = sum(p, Vector()) / len(p)
        size = sum((a - centre).length for a in p) / len(p)
        if size < 1e-3: return
        within = min(abs((b - a).cross(centre - a).z) / max((b - a).length, 1e-9) for a, b in zip(p, p[1:] + p[:1]))       # from the middle to the nearest side
        inset = min(chamfer, 0.3 * size, 0.6 * within)
        bm = bmesh.new()
        face = bm.faces.new([bm.verts.new(a) for a in p])
        face.normal_update()
        if face.normal.z < 0: face.normal_flip()
        for e in bm.edges[:]:
            # Not shorter than the bevel needs, or it would be held back
            n, from_ = min(40, int(round(e.calc_length() / max(step, 2.2 * inset)))), e.verts[0]
            for k in range(n, 1, -1): e, from_ = bmesh.utils.edge_split(e, from_, 1 / k)
        if chips > 0:
            for v in bm.verts:
                bite = self.rng.normal(0, 0.5) - 0.35
                if bite > 0: v.co += (centre - v.co) * min(0.12, bite * chips * 0.25)
        face = bm.faces[:][0]
        raised = bmesh.ops.extrude_face_region(bm, geom=[face])["geom"]
        rim = [e for e in raised if isinstance(e, bmesh.types.BMEdge)]
        bmesh.ops.translate(bm, verts=[v for v in bm.verts if v not in {w for e in rim for w in e.verts}], vec=(0, 0, -depth))
        if inset > 1e-4: bmesh.ops.bevel(bm, geom=rim + list({v for e in rim for v in e.verts}), offset=inset, offset_type="OFFSET", segments=2, profile=0.6, affect="EDGES", clamp_overlap=True)
        bm.normal_update()
        face = max((f for f in bm.faces if f.normal.z > 0.9), key=lambda f: f.calc_area(), default=None)
        edge = {v for v in bm.verts if -inset * 1.01 < v.co.z}
        left = within - inset
        if face is not None and left > 1e-3:
            if margin > 0 and left > margin + 0.03:
                # Blocks are as good as rectangular, so the same width all round is two scales
                wide, high = (max(v.co[k] for v in face.verts) - min(v.co[k] for v in face.verts) for k in (0, 1))
                for by, up in ((margin, 0.0), (0.02, 0.03)):
                    face = bmesh.ops.extrude_discrete_faces(bm, faces=[face])["faces"][0]
                    bmesh.ops.scale(bm, verts=face.verts[:], vec=(1 - 2 * by / wide, 1 - 2 * by / high, 1), space=Matrix.Translation(-centre))
                    bmesh.ops.translate(bm, verts=face.verts[:], vec=(0, 0, up))
                    wide, high = wide - 2 * by, high - 2 * by
                left -= margin + 0.02
            rings = max(1, min(8, int(size / step)))
            swell = lambda t: bulge * (1 - (1 - t) ** 2.5)
            for k in range(rings):
                # Drawn in towards the middle, which no corner can cross
                face = bmesh.ops.extrude_discrete_faces(bm, faces=[face])["faces"][0]
                small = (1 - (k + 1) / (rings + 1)) / (1 - k / (rings + 1))
                bmesh.ops.scale(bm, verts=face.verts[:], vec=(small, small, 1), space=Matrix.Translation(-centre))
                bmesh.ops.translate(bm, verts=face.verts[:], vec=(0, 0, swell((k + 1) / (rings + 1)) - swell(k / (rings + 1))))
            bmesh.ops.poke(bm, faces=[face], offset=bulge * 0.05)
        if tilt[0] or tilt[1]: bmesh.ops.rotate(bm, verts=bm.verts[:], cent=centre, matrix=Matrix.Rotation(-float(tilt[0]), 3, "Y") @ Matrix.Rotation(float(tilt[1]), 3, "X"))
        bmesh.ops.translate(bm, verts=bm.verts[:], vec=(0, 0, float(top)))
        bm.verts.index_update()
        light, free = np.ones(len(bm.verts)), np.ones(len(bm.verts))
        for v in bm.verts:
            if v in edge: light[v.index], free[v.index] = 1 + edge_tone, 0.5
            elif v.co.z < top - depth * 0.9: free[v.index] = 0
        if worn > 0:
            # A hollow where most feet go, by proportion from the middle
            for v in bm.verts: v.co.z -= worn * max(0.0, 1 - ((v.co - centre).xy.length / max(size, 1e-6)) ** 2) * (v.co.z > top - depth * 0.5)
        assert all((v.co - centre).xy.length < 3 * size + 0.1 for v in bm.verts), "a stone has burst"
        self._take(bm, light[:, None] * np.asarray(tone, float), mask, rough, grain, (cell, cell), rough_face, free)

    def block(self, x0, x1, y0, y1, top, depth, **more): self.stone([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], top, depth, **more)

    def curved(self, xs, zs, y0, y1, z0, z1, thick, tone=(1, 1, 1), mask=1.0, rough=1.0, rows=5, turn=0.0, grain=0.10, seed=0, under=0.55):
        """A tile or sheet: the section (xs, zs) extruded from its lower end y0, where it rests at z0, to y1 and z1, then made solid downwards"""
        bm = bmesh.new()
        line = [bm.verts.new((float(x), float(y0), float(z) + z0)) for x, z in zip(xs, np.broadcast_to(zs, np.shape(xs)))]
        edges = [bm.edges.new(pair) for pair in zip(line, line[1:])]
        by = (turn * (y1 - y0) / (rows - 1), (y1 - y0) / (rows - 1), (z1 - z0) / (rows - 1))
        for _ in range(rows - 1):
            made = bmesh.ops.extrude_edge_only(bm, edges=edges)["geom"]
            edges = [e for e in made if isinstance(e, bmesh.types.BMEdge)]
            bmesh.ops.translate(bm, verts=[v for v in made if isinstance(v, bmesh.types.BMVert)], vec=by)
        bm.normal_update()
        if sum(f.normal.z * f.calc_area() for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        above = len(bm.verts)
        if thick > 0: bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=thick)
        bm.verts.index_update()
        light = np.where(np.arange(len(bm.verts)) < above, 1.0, under)
        self._take(bm, light[:, None] * np.asarray(tone, float), mask, rough, grain, (0.07, 0.07), 0.0, None, seed)

    def strand(self, a, b, r0, r1, tone=(1, 1, 1), mask=1.0, rough=1.0, sides=6):
        """A stalk, stick or round beam from a to b, or many at once: a and b may be lists of points. All of a patch are one curve object with a round bevel"""
        a, b = np.atleast_2d(np.asarray(a, float)), np.atleast_2d(np.asarray(b, float))
        n = len(a)
        across, up = np.ptp(np.stack([a, b])[..., 0], 0) < self.w, np.ptp(np.stack([a, b])[..., 1], 0) < self.h
        for key in {(bool(i), bool(j)) for i, j in zip(across, up)}:
            pick = (across == key[0]) & (up == key[1])
            mine = self.stalks.setdefault((max(4, sides // 2 * 2), key), ([], [], [], [], [], [], [], []))
            for store, value in zip(mine, (a, b, r0, r1)): store.append(np.broadcast_to(value, (n, 3) if np.ndim(value) == 2 else (n,))[pick])
            for store, value in zip(mine[4:], (np.broadcast_to(np.asarray(tone, float), (n, 3)), np.full(n, mask, float), np.full(n, rough, float), np.zeros(n))): store.append(value[pick])

    def _bevelled(self, sides, a, b, r0, r1, tones, masks, roughs, more):
        a, b, r0, r1, tones, masks, roughs = (np.concatenate(k) for k in (a, b, r0, r1, tones, masks, roughs))
        self._tubes([np.stack(pair) for pair in zip(a, b)], list(zip(r0, r1)), sides, tones, masks, roughs)

    def _tubes(self, lines, radii, sides, tones, masks, roughs, grain=0.06, cell=(0.1, 0.1), uneven=0.0, flat=1.0):
        """Curves along the lines, as thick as the radii, turned into meshes"""
        curve = bpy.data.curves.new("stalks", "CURVE")
        curve.dimensions, curve.bevel_depth, curve.bevel_resolution, curve.twist_mode = "3D", 1.0, (sides - 4) // 2, "Z_UP"
        for line, radius in zip(lines, radii):
            spline = curve.splines.new("POLY")
            spline.points.add(len(line) - 1)
            spline.points.foreach_set("co", np.column_stack([line, np.ones(len(line))]).astype(np.float32).ravel())
            spline.points.foreach_set("radius", np.broadcast_to(radius, (len(line),)).astype(np.float32))
        item = bpy.data.objects.new("stalks", curve)
        bpy.context.scene.collection.objects.link(item)
        mesh = bpy.data.meshes.new_from_object(item.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(item); bpy.data.curves.remove(curve)
        points = np.array([len(line) for line in lines])
        ring = len(mesh.vertices) // points.sum()
        co, turn, count = np.empty(len(mesh.vertices) * 3, np.float32), np.empty(len(mesh.loops), np.int32), np.empty(len(mesh.polygons), np.int32)
        mesh.vertices.foreach_get("co", co); mesh.loops.foreach_get("vertex_index", turn); mesh.polygons.foreach_get("loop_total", count)
        bpy.data.meshes.remove(mesh)
        co = co.reshape(-1, 3)
        of = np.repeat(np.arange(len(lines)), points * ring)
        out = []
        lengths = np.array([np.ptp(line[:, 0]) for line in lines]) < self.w
        for across in (True, False):
            pick = lengths[of] == across
            if not pick.any(): continue
            new = np.cumsum(pick) - 1
            whole = np.repeat(pick[turn[np.cumsum(count) - count]], count)
            out.append(self._join(co[pick], new[turn[whole]], count[pick[turn[np.cumsum(count) - count]]], np.asarray(tones)[of][pick], np.asarray(masks)[of][pick], np.asarray(roughs)[of][pick], grain, cell, uneven, None, None, across))
        return out

    def log(self, x0, x1, y, z, radius, tone, flat=0.0, every=0.3, mask=1.0, rough=1.0):
        """A trunk lying along x: a curve that is not quite straight nor everywhere as thick, grooved lengthways. flat: how much of its front is hewn away"""
        n = max(3, int((x1 - x0) / every) + 1)
        x = np.linspace(x0, x1, n)
        line = np.column_stack([x, np.full(n, y), z + self.rng.normal(0, 0.03 * radius, n)])
        parts = self._tubes([line], [radius * (1 + self.rng.normal(0, 0.012, n))], 16, [tone], [mask], [rough], 0.30, (0.9, 0.045), 0.05 * radius)
        if flat > 0:
            for co in parts: np.minimum(co[:, 2], z + radius * (1 - 0.35 * flat), out=co[:, 2])

    def dome(self, x, y, z, r, tone=(1, 1, 1), mask=1.0, rough=1.0):
        """The head of a rivet or a boss"""
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=r)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True)
        bmesh.ops.scale(bm, verts=bm.verts[:], vec=(1, 1, 0.7))
        bmesh.ops.translate(bm, verts=bm.verts[:], vec=(float(x), float(y), float(z)))
        self._take(bm, tone, mask, rough, 0.04)

    def board(self, x0, x1, y0, y1, top, thick, tone, upright=True, grain=0.5, mask=1.0, rough=1.0, color=None):
        """A board: a box with eased edges, cut finely enough for Blender's noise to draw its grain"""
        w, h = x1 - x0, y1 - y0
        bm = bmesh.new()
        nx, ny = max(3, min(400, int(w / (0.02 if upright else 0.08)))), max(3, min(400, int(h / (0.08 if upright else 0.02))))
        bmesh.ops.create_grid(bm, x_segments=nx, y_segments=ny, size=0.5)
        ease = min(0.006, 0.2 * min(w, h))
        bmesh.ops.scale(bm, verts=bm.verts[:], vec=(w - 2 * ease, h - 2 * ease, 1))
        for out, down in ((ease, -ease), (0.0, ease - thick)):
            made = bmesh.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if e.is_boundary])["geom"]
            rim = [v for v in made if isinstance(v, bmesh.types.BMVert)]
            if out: bmesh.ops.scale(bm, verts=rim, vec=(w / (w - 2 * ease), h / (h - 2 * ease), 1))
            bmesh.ops.translate(bm, verts=rim, vec=(0, 0, down))
        bmesh.ops.translate(bm, verts=bm.verts[:], vec=(float(x0 + x1) / 2, float(y0 + y1) / 2, float(top)))
        bm.normal_update()
        self._take(bm, tone if color is None else color, mask, rough, 0.22 * grain, (0.05, 1.1) if upright else (1.1, 0.05), grain * 0.004)

    def pebbles(self, count, size, place, jitter=0.5, tone=None, z=None, mask=1.0, rough=1.0, spread=0.25):
        """Broken stones: a handful of convex hulls with eased edges, laid out by Instance on Points. place(n) draws n places up the patch; z and tone may be functions"""
        count = min(count, 9000)
        if count < 1: return
        kinds = bpy.data.collections.new("stones")
        for k in range(8):
            bm = bmesh.new()
            points = self.rng.normal(0, 1, (11, 3))
            for p in points / np.linalg.norm(points, axis=1)[:, None] * self.rng.uniform(0.85, 1.1, (11, 1)) * (0.56, 0.50, 0.42): bm.verts.new(p)
            hull = bmesh.ops.convex_hull(bm, input=bm.verts[:])
            for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
            bmesh.ops.dissolve_limit(bm, angle_limit=0.35, verts=bm.verts[:], edges=bm.edges[:])
            bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=0.07, segments=1, affect="EDGES", clamp_overlap=True)
            mesh = bpy.data.meshes.new("stone")
            bm.to_mesh(mesh); bm.free()
            kinds.objects.link(bpy.data.objects.new("stone", mesh))
            self.faces += len(mesh.polygons) * count // 8
        points = bpy.data.meshes.new("places")
        points.vertices.add(count)
        points.vertices.foreach_set("co", np.column_stack([self.rng.uniform(0, self.w, count), place(count), np.zeros(count)]).astype(np.float32).ravel())
        big = np.exp(self.rng.normal(0, 0.35 * jitter, count))[:, None] * self.rng.uniform(0.8, 1.15, (count, 3)) * size
        for name, kind, key, values in (("turn", "FLOAT_VECTOR", "vector", np.column_stack([self.rng.normal(0, 0.5, (count, 2)), self.rng.uniform(0, 6.3, count)])), ("big", "FLOAT_VECTOR", "vector", big),
                                        ("pick", "INT", "value", self.rng.integers(0, 8, count)), ("light", "FLOAT", "value", np.exp(self.rng.normal(0, spread, count)))):
            points.attributes.new(name, kind, "POINT").data.foreach_set(key, np.asarray(values, np.int32 if kind == "INT" else np.float32).ravel())
        tree, come, finish = self._nodes(self._enter("pebbles", points), "pebbles")
        graph = Graph(tree)
        def read(name, kind):
            node = tree.nodes.new("GeometryNodeInputNamedAttribute")
            node.data_type = kind
            node.inputs[0].default_value = name
            return node.outputs[0]
        light = Field("socket")
        graph.known[id(light)] = read("light", "FLOAT")
        color = (1.0, 1.0, 1.0) if tone is None else tone(X, Y) if callable(tone) else tuple(tone)
        painted = graph.paint(come, step("multiply", color, light), mask, rough)
        raised = graph.move(painted, 0.0, 0.0, (z(X, Y) if z else 0.0) + 0.15 * size)
        lay, turn, pick = tree.nodes.new("GeometryNodeInstanceOnPoints"), tree.nodes.new("FunctionNodeEulerToRotation"), tree.nodes.new("GeometryNodeCollectionInfo")
        pick.inputs[0].default_value, pick.inputs["Separate Children"].default_value = kinds, True
        lay.inputs["Pick Instance"].default_value = True
        tree.links.new(read("turn", "FLOAT_VECTOR"), turn.inputs[0])
        for source, name in ((raised, "Points"), (pick.outputs[0], "Instance"), (read("pick", "INT"), "Instance Index"), (turn.outputs[0], "Rotation"), (read("big", "FLOAT_VECTOR"), "Scale")): tree.links.new(source, lay.inputs[name])
        real = tree.nodes.new("GeometryNodeRealizeInstances")
        tree.links.new(lay.outputs[0], real.inputs[0])
        finish(real.outputs[0])

    def pick(self, number, values):
        """The value with that number, where the number is a field. Values: numbers or colours"""
        return pick(number, values)

    # --- layouts: where things lie ---

    def courses(self, height, length, jitter=0.0, uneven=0.0, shift=0.5, gap=0.0):
        """Rows of units with a whole number each way: yields row, number, x0, x1, y0, y1, gaps taken off"""
        rows = max(1, round(self.h / height))
        edges = np.linspace(0, self.h, rows + 1)
        if uneven: edges[1:-1] += self.rng.uniform(-uneven, uneven, rows - 1) * self.h / rows
        count = max(1, round(self.w / length))
        unit = self.w / count
        for row in range(rows):
            cuts = (np.arange(count) + (row * shift) % 1.0) * unit + self.rng.uniform(-jitter, jitter, count) * unit
            for i in range(count):
                x0, x1 = cuts[i], cuts[i + 1] if i + 1 < count else cuts[0] + self.w
                yield row, i, x0 + gap / 2, x1 - gap / 2, edges[row] + gap / 2, edges[row + 1] - gap / 2

    def cells(self, size, jitter=0.5, gap=0.0, squash=1.0, relax=2):
        """Stones of any shape that fill the patch: cells around scattered points, from Blender's Delaunay triangulation, as polygons"""
        nx, ny = max(2, round(self.w / size)), max(2, round(self.h / size / squash))
        gx, gy = np.meshgrid(np.arange(nx), np.arange(ny))
        p = np.stack([(gx + 0.5 * (gy % 2) + 0.25 + self.rng.uniform(-jitter, jitter, gx.shape) * 0.5) * self.w / nx, (gy + 0.5 + self.rng.uniform(-jitter, jitter, gx.shape) * 0.5) * self.h / ny], 2).reshape(-1, 2)
        box = np.array([self.w, self.h])
        for turn in range(relax + 1):
            p = p % box
            every = [Vector(q) for q in np.concatenate([p + np.array((i, j)) * box for j in (0, -1, 1) for i in (0, -1, 1)]).tolist()]
            places, _, triangles, origin, _, _ = geometry.delaunay_2d_cdt(every, [], [], 0, 1e-6)
            around = {}
            for a, b, c in triangles:
                middle = geometry.circumcircle(places[a], places[b], places[c]) if hasattr(geometry, "circumcircle") else circumcentre(places[a], places[b], places[c])
                for k in (a, b, c): around.setdefault(origin[k][0], []).append(middle)
            out = []
            for k in range(len(p)):
                q = np.array([tuple(m)[:2] for m in around[k]])
                angle = np.arctan2(*(q - q.mean(0)).T[::-1])
                out.append(q[np.argsort(angle)])
            if turn < relax: p = p * 0.6 + np.array([q.mean(0) for q in out]) * 0.4
        return [inset(q, gap / 2) for q in out]


def circumcentre(a, b, c):
    """Where the three sides' middle lines meet"""
    bx, by, cx, cy = b.x - a.x, b.y - a.y, c.x - a.x, c.y - a.y
    d = 2 * (bx * cy - by * cx) or 1e-12
    return a.x + (cy * (bx * bx + by * by) - by * (cx * cx + cy * cy)) / d, a.y + (bx * (cx * cx + cy * cy) - cx * (bx * bx + by * by)) / d


def inset(p, d):
    """A convex outline, smaller by d on every side"""
    out = p
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        along = b - a
        length = np.linalg.norm(along)
        if length < 1e-9: continue
        normal = np.array([-along[1], along[0]]) / length       # inwards, as it runs counterclockwise
        out = clip(out, a + normal * d, normal)
        if len(out) < 3: return out
    return out


def clip(p, at, normal):
    out = []
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        da, db = float((a - at) @ normal), float((b - at) @ normal)
        if da >= 0: out.append(a)
        if (da > 0) != (db > 0) and abs(da - db) > 1e-12: out.append(a + (b - a) * da / (da - db))
    return np.array(out).reshape(-1, 2)

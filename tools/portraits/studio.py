"""Blender side: meshes, strands, materials, light and camera. Uses `bpy` as a module, no window."""
import bpy
import numpy as np
from mathutils import Vector


def to_blender(p):
    p = np.asarray(p, float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)


def from_blender(p):
    return np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    world = bpy.data.worlds.new("w")
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.72, .66, .60, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .22


def srgb(c):
    """'#rrggbb' or 0..1 sRGB to linear rgba"""
    if isinstance(c, str):
        c = [int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = np.asarray(c, float)
    return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)) + (1.,)


# ---------------------------------------------------------------- geometry

def mesh(name, verts, faces, material=None, levels=0, thickness=0., attributes=None, smooth=True):
    m = bpy.data.meshes.new(name)
    m.from_pydata(to_blender(verts).tolist(), [], [list(map(int, f)) for f in faces])
    m.update()
    if smooth:
        m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
    for key, values in (attributes or {}).items():
        values = np.asarray(values, float)
        if values.ndim == 1:
            m.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", values)
        else:
            rgba = np.concatenate([values[:, :3], np.ones((len(values), 1))], 1)
            m.attributes.new(key, "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    if thickness:
        s = o.modifiers.new("s", "SOLIDIFY")
        s.thickness, s.offset = thickness, 1
    if levels:
        s = o.modifiers.new("d", "SUBSURF")
        s.levels = s.render_levels = levels
    if material:
        m.materials.append(material)
    return o


def evaluated(o):
    """Vertices (our axes), normals and triangles after modifiers"""
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = e.to_mesh()
    m.calc_loop_triangles()
    n = len(m.vertices)
    p, q = np.empty(n * 3), np.empty(n * 3)
    m.vertices.foreach_get("co", p)
    m.vertices.foreach_get("normal", q)
    t = np.empty(len(m.loop_triangles) * 3, int)
    m.loop_triangles.foreach_get("vertices", t)
    e.to_mesh_clear()
    return from_blender(p.reshape(-1, 3)), from_blender(q.reshape(-1, 3)), t.reshape(-1, 3)


def grid(name, points, material=None, wrap_u=False, wrap_v=False, **kw):
    """A sheet from points[u, v]"""
    points = np.asarray(points, float)
    a, b = points.shape[:2]
    faces = [(i * b + j, i * b + (j + 1) % b, ((i + 1) % a) * b + (j + 1) % b, ((i + 1) % a) * b + j)
             for i in range(a - (not wrap_u)) for j in range(b - (not wrap_v))]
    attributes = {k: np.asarray(v).reshape((a * b,) + np.asarray(v).shape[2:]) for k, v in kw.pop("attributes", {}).items()}
    return mesh(name, points.reshape(-1, 3), faces, material, attributes=attributes, **kw)


def spline(points, n, closed=False):
    """Catmull-Rom through points, n samples evenly spaced along the length"""
    p = np.asarray(points, float)
    q = np.concatenate([p[-1:], p, p[:2]]) if closed else np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.concatenate(out + [p[:1] if closed else p[-1:]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))])
    want = np.linspace(0, s[-1], n, endpoint=not closed)
    return np.stack([np.interp(want, s, out[:, k]) for k in range(out.shape[1])], 1)


def frames(path, closed=False):
    t = (np.roll(path, -1, 0) - np.roll(path, 1, 0)) if closed else np.gradient(path, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    side = np.zeros_like(t)
    s = np.cross(t[0], [0.1, 1, .05])
    if np.linalg.norm(s) < .2:
        s = np.cross(t[0], [0, 0, 1.])
    for i in range(len(t)):
        s = s - t[i] * (s @ t[i])
        s /= np.linalg.norm(s)
        side[i] = s
    return t, side, np.cross(t, side)


def tube(name, points, radius, material, n=40, sides=12, closed=False, flat=1., **kw):
    """`radius` may be a list along the way. `flat` squeezes one axis of the section"""
    path = spline(points, n, closed)
    t, a, b = frames(path, closed)
    r = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, np.size(radius)), np.atleast_1d(radius))[:, None, None]
    w = np.linspace(0, 2 * np.pi, sides, endpoint=False)[None, :, None]
    return grid(name, path[:, None] + r * (np.cos(w) * a[:, None] + np.sin(w) * flat * b[:, None]), material, wrap_u=closed, wrap_v=True, **kw)


def balls(name, centres, radius, material, squash=(1, 1, 1), subdivisions=2):
    """Many small spheres as one mesh"""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1)
    v = from_blender(np.array([q.co[:] for q in bm.verts]))
    f = np.array([[q.index for q in p.verts] for p in bm.faces])
    bm.free()
    centres = np.asarray(centres, float)
    radius = np.broadcast_to(np.asarray(radius, float), len(centres))
    verts = (centres[:, None] + radius[:, None, None] * v[None] * np.asarray(squash)).reshape(-1, 3)
    faces = (f[None] + (np.arange(len(centres)) * len(v))[:, None, None]).reshape(-1, 3)
    return mesh(name, verts, faces, material)


def strands(name, paths, radius, material, tone=None, taper=.35):
    """Hair: paths[n, k, 3]"""
    n, k = paths.shape[:2]
    h = bpy.data.hair_curves.new(name)
    h.add_curves([k] * n)
    h.attributes["position"].data.foreach_set("vector", to_blender(paths).ravel())
    r = np.broadcast_to(np.atleast_1d(radius)[:, None] if np.ndim(radius) else np.full((1, 1), radius), (n, 1)) * \
        np.linspace(1, taper, k)[None]
    (h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", r.ravel())
    h.attributes.new("tone", "FLOAT", "CURVE").data.foreach_set("value", np.random.default_rng(1).random(n) if tone is None else tone)
    h.materials.append(material)
    o = bpy.data.objects.new(name, h)
    bpy.context.collection.objects.link(o)
    return o


# ---------------------------------------------------------------- materials

class Nodes:
    """Terse node trees: n.add("ShaderNodeX", Input=value or socket)"""

    def __init__(self, name):
        self.material = bpy.data.materials.new(name)
        self.material.use_nodes = True
        self.tree = self.material.node_tree
        self.tree.nodes.clear()
        self.out = self.tree.nodes.new("ShaderNodeOutputMaterial")

    def add(self, kind, out=0, props=None, **inputs):
        node = self.tree.nodes.new("ShaderNode" + kind)
        for k, v in (props or {}).items():
            setattr(node, k, v)
        for k, v in inputs.items():
            k = k.replace("_", " ")
            socket = node.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else node.inputs[k]
            if hasattr(v, "is_output"):
                self.tree.links.new(v, socket)
            else:
                socket.default_value = v
        return node.outputs[out]

    def math(self, op, a, b=0., c=0., clamp=False):
        return self.add("Math", props=dict(operation=op, use_clamp=clamp), i0=a, i1=b, i2=c)

    def mix(self, f, a, b, mode="MIX"):
        node = self.tree.nodes.new("ShaderNodeMix")
        node.data_type, node.blend_type = "RGBA", mode
        for i, v in ((0, f), (6, a), (7, b)):
            if hasattr(v, "is_output"):
                self.tree.links.new(v, node.inputs[i])
            else:
                node.inputs[i].default_value = v
        return node.outputs[2]

    def ramp(self, f, *stops):
        node = self.tree.nodes.new("ShaderNodeValToRGB")
        self.tree.links.new(f, node.inputs[0])
        e = node.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for q, (pos, col) in zip(e, stops):
            q.position = pos
            q.color = col if len(col) == 4 else tuple(col) + (1,)
        return node.outputs[0]

    def attribute(self, name, out=0, instancer=False):
        return self.add("Attribute", out=out, props=dict(attribute_name=name))

    def position(self):
        return self.add("TexCoord", out=3)

    def noise(self, scale, detail=4., rough=.55, vector=None, stretch=None, distortion=0.):
        vector = vector or self.position()
        if stretch:
            vector = self.add("Mapping", Vector=vector, Scale=stretch)
        return self.add("TexNoise", Vector=vector, Scale=scale, Detail=detail, Roughness=rough, Distortion=distortion)

    def bump(self, height, strength=.3, distance=.02, normal=None):
        kw = dict(Normal=normal) if normal else {}
        return self.add("Bump", Height=height, Strength=strength, Distance=distance, **kw)

    def done(self, surface, displacement=None):
        self.tree.links.new(surface, self.out.inputs[0])
        return self.material


def skin(weather=.5, matte=0.):
    """Reads the attributes `colour` (painted) and `wet` of the head. `weather` 0..1: from a child's skin to an old soldier's.
    `matte` 0..1 takes the shine off: a full, pale, smooth face shines like wax otherwise"""
    n = Nodes("skin")
    base = n.attribute("colour")
    mottle = n.noise(9, 5, .6)
    base = n.mix(.18 + .22 * weather, base, n.ramp(mottle, (.3, (.80, .62, .57)), (.7, (1.0, 1.0, .96))), "MULTIPLY")
    fine = n.noise(55, 3, .7)
    base = n.mix(.07, base, n.ramp(fine, (.35, (.6, .42, .38)), (.6, (1, 1, 1))), "MULTIPLY")
    veins = n.noise(20, 6, .75, distortion=2.)
    base = n.mix(.18 + .24 * weather, base, n.ramp(veins, (.42, (1, .76, .72)), (.58, (1., 1., 1.))), "MULTIPLY")
    pores = n.add("TexVoronoi", Vector=n.position(), Scale=150.)
    lines = n.attribute("crease", out=2)
    b = n.bump(n.math("MULTIPLY", pores, 1.), .10 + .10 * weather, .004)
    b = n.bump(n.noise(24, 6, .65), .08 + .26 * weather, .014, b)
    fold = n.noise(11, 5, .7, stretch=(.7, .7, 2.6), distortion=.8)   # Slack, finely creased skin
    b = n.bump(fold, .03 + .30 * weather, .035, b)
    b = n.bump(n.noise(6, 4, .6, stretch=(1, 1, 2.2)), .12, .05, b)
    b = n.bump(lines, .9, .05, b)
    wet = n.attribute("wet", out=2)
    rough = n.math("SUBTRACT", n.math("ADD", .47 + .16 * matte, n.math("MULTIPLY", fine, .10)), n.math("MULTIPLY", wet, .20))
    # Blood under the skin: red light travels far in it, so the edge of every shadow glows warm instead of going grey
    return n.done(n.add("BsdfPrincipled", Base_Color=base, Roughness=rough, Normal=b, Subsurface_Weight=n.math("ADD", .08, n.math("MULTIPLY", n.attribute("deep", out=2), .47)),
                        Subsurface_Radius=(1.0, .40, .25), Subsurface_Scale=.030, Specular_IOR_Level=.45 - .17 * matte, Coat_Weight=.08 * (1 - matte), Coat_Roughness=.30))


def cloth(name, colour, pattern=None, rough=.8, sheen=.3, weave=90., strength=.12, metallic=0., pile=.4):
    """`pattern` is (attribute, second colour, gold?). A low `pile` with much sheen is velvet: black towards you, bright where it turns away"""
    n = Nodes(name)
    base = n.mix(n.math("MULTIPLY", n.noise(3, 4), .5), srgb(colour), n.mix(.5, srgb(colour), (0, 0, 0, 1)))
    metal = metallic
    if pattern:
        mask = n.attribute(pattern[0], out=2)
        base = n.mix(mask, base, srgb(pattern[1]))
        if len(pattern) > 2 and pattern[2]:
            metal = n.math("MULTIPLY", mask, .85)
            rough = n.math("SUBTRACT", rough, n.math("MULTIPLY", mask, rough - .36))
    thread = n.add("TexWave", Vector=n.position(), Scale=weave * .5, Distortion=1.5)
    b = n.bump(thread, strength, .006)
    b = n.bump(n.noise(7, 5), .25, .03, b)
    if pattern:
        b = n.bump(mask, .5, .025, b)
    return n.done(n.add("BsdfPrincipled", Base_Color=base, Roughness=rough, Metallic=metal, Normal=b, Sheen_Weight=sheen, Sheen_Roughness=pile))


def metal(name="gold", colour="#d9a441", rough=.26, wear=.35):
    n = Nodes(name)
    dirt = n.noise(14, 6, .65)
    base = n.mix(n.math("MULTIPLY", dirt, wear), srgb(colour), n.mix(.75, srgb(colour), (.02, .01, 0, 1)))
    return n.done(n.add("BsdfPrincipled", Base_Color=base, Metallic=1., Roughness=n.math("ADD", rough, n.math("MULTIPLY", dirt, .14)),
                        Normal=n.bump(n.noise(30, 4), .12, .01)))


def plain(name, colour, rough=.5, metallic=0., coat=0., subsurface=0., bumpy=.1, scale=20.):
    n = Nodes(name)
    base = n.mix(n.math("MULTIPLY", n.noise(scale / 3, 5), .45), srgb(colour), n.mix(.6, srgb(colour), (0, 0, 0, 1)))
    return n.done(n.add("BsdfPrincipled", Base_Color=base, Roughness=rough, Metallic=metallic, Coat_Weight=coat, Coat_Roughness=.1,
                        Subsurface_Weight=subsurface, Subsurface_Scale=.05, Normal=n.bump(n.noise(scale, 5), bumpy, .02)))


def gem(name, colour):
    n = Nodes(name)
    return n.done(n.add("BsdfPrincipled", Base_Color=srgb(colour), Roughness=.06, Coat_Weight=1., Coat_Roughness=.03, Specular_IOR_Level=.9))


def hair_material(colour, second=None, share=.3, rough=.36, name="hair"):
    """Strands of `colour`, a `share` of them `second` (grey hairs)"""
    n = Nodes(name)
    tone = n.attribute("tone", out=2)
    c = srgb(colour)
    dark, light = tuple(q * .55 for q in c[:3]), tuple(min(1, q * 1.45) for q in c[:3])
    col = n.ramp(tone, (0., dark), (1., light))
    if second:
        col = n.mix(n.math("LESS_THAN", n.math("FRACT", n.math("MULTIPLY", tone, 7.31)), share), col, srgb(second))
    return n.done(n.add("BsdfHairPrincipled", props=dict(model="CHIANG", parametrization="COLOR"), Color=col, Roughness=rough, Radial_Roughness=.45, Coat=.0,
                        IOR=1.5, Random_Roughness=.2))


def eye_material(iris):
    """For a unit sphere looking along +z (our axes), in object space. The window of `lights` is mirrored in it: without that spark an eye is dead"""
    n = Nodes("eye")
    sep = n.tree.nodes.new("ShaderNodeSeparateXYZ")
    n.tree.links.new(n.position(), sep.inputs[0])
    x, front, z = sep.outputs[0], n.math("MULTIPLY", sep.outputs[1], -1.), sep.outputs[2]
    r = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", x, x), n.math("MULTIPLY", z, z)))
    r = n.math("ADD", r, n.math("MULTIPLY", n.math("LESS_THAN", front, 0.), 2.))
    angle = n.math("ARCTAN2", x, z)
    spokes = n.add("TexNoise", Vector=n.add("CombineXYZ", X=n.math("MULTIPLY", angle, 7.), Y=n.math("MULTIPLY", r, 2.5)), Scale=2.2, Detail=5.)
    c = srgb(iris)
    ir = n.mix(spokes, tuple(q * .30 for q in c[:3]) + (1,), tuple(min(1, q * 1.45) for q in c[:3]) + (1,))
    # Light that enters the cornea gathers on the far side of the iris
    geometry = n.tree.nodes.new("ShaderNodeNewGeometry")
    window = n.tree.nodes.new("ShaderNodeCombineXYZ")
    window.name = "window"
    window.inputs[2].default_value = 1.
    local = n.add("VectorTransform", props=dict(vector_type="VECTOR", convert_from="WORLD", convert_to="OBJECT"), Vector=window.outputs[0])
    lsep = n.tree.nodes.new("ShaderNodeSeparateXYZ")
    n.tree.links.new(local, lsep.inputs[0])
    across = n.math("ADD", n.math("MULTIPLY", x, lsep.outputs[0]), n.math("MULTIPLY", z, lsep.outputs[2]))
    ir = n.mix(n.math("MULTIPLY", n.ramp(n.math("MULTIPLY", across, -1.), (.0, (0, 0, 0)), (.42, (1, 1, 1))), .40), ir, tuple(min(1, q * 1.9 + .03) for q in c[:3]) + (1,))
    white = n.mix(n.ramp(n.noise(4, 6, .7, distortion=1.5), (.52, (0, 0, 0)), (.62, (.5, .5, .5))), (.80, .76, .71, 1), (.62, .34, .28, 1))
    white = n.mix(n.ramp(r, (.55, (0, 0, 0)), (.95, (1, 1, 1))), white, (.74, .56, .50, 1))     # Towards the corners the white is veined and in shade
    limbus = n.ramp(r, (.45, (0, 0, 0)), (.55, (1, 1, 1)))
    ring = n.ramp(r, (.17, (0, 0, 0)), (.20, (.8, .8, .8)), (.28, (1, 1, 1)), (.40, (.9, .9, .9)), (.50, (.14, .14, .14)))
    col = n.mix(limbus, n.mix(1., ir, ring, "MULTIPLY"), white)
    # The upper lid and its lashes shade the top of the eye: without that the white stares
    up = n.tree.nodes.new("ShaderNodeSeparateXYZ")
    n.tree.links.new(geometry.outputs["Normal"], up.inputs[0])
    col = n.mix(1., col, n.ramp(up.outputs[2], (.02, (1, 1, 1)), (.40, (.42, .36, .34))), "MULTIPLY")
    surface = n.add("BsdfPrincipled", Base_Color=col, Roughness=.35, Coat_Weight=1., Coat_Roughness=.015, Specular_IOR_Level=.3,
                    Subsurface_Weight=.05, Subsurface_Scale=.05)
    # The mirror image of the window: R = 2 (N.I) N - I, bright where it points at the window
    ni = n.add("VectorMath", out=1, props=dict(operation="DOT_PRODUCT"), i0=geometry.outputs["Normal"], i1=geometry.outputs["Incoming"])
    mirrored = n.add("VectorMath", props=dict(operation="SUBTRACT"),
                     i0=n.add("VectorMath", props=dict(operation="SCALE"), i0=geometry.outputs["Normal"], Scale=n.math("MULTIPLY", ni, 2.)), i1=geometry.outputs["Incoming"])
    at = n.add("VectorMath", out=1, props=dict(operation="DOT_PRODUCT"), i0=mirrored, i1=n.add("VectorMath", props=dict(operation="NORMALIZE"), i0=window.outputs[0]))
    spark = n.ramp(at, (.976, (0, 0, 0)), (.987, (1, 1, 1)))
    spark = n.math("MULTIPLY", spark, n.math("ADD", .25, n.math("MULTIPLY", n.math("SUBTRACT", 1., limbus), .75)))
    glow = n.add("Emission", Color=(1., .97, .90, 1), Strength=n.math("MULTIPLY", spark, 5.))
    return n.done(n.add("AddShader", i0=surface, i1=glow))


# ---------------------------------------------------------------- light and camera

def _aim(o, at):
    o.rotation_euler = (Vector(at) - o.location).to_track_quat("-Z", "Y").to_euler()


def area(position, at, size, power, colour):
    d = bpy.data.lights.new("l", "AREA")
    d.shape, d.size, d.energy, d.color = "DISK", size, power, colour
    o = bpy.data.objects.new("l", d)
    bpy.context.collection.objects.link(o)
    o.location = to_blender(position).tolist()
    _aim(o, to_blender(at))
    return o


def camera(azimuth, elevation, centre, height, distance=16.):
    """`azimuth` 0 is from the front, 90 from the sitter's left. `height` is what fits in the picture at the sitter"""
    a, e = np.radians([azimuth, elevation])
    way = np.array([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)])
    d = bpy.data.cameras.new("c")
    o = bpy.data.objects.new("c", d)
    bpy.context.collection.objects.link(o)
    o.location = to_blender(np.asarray(centre) + way * distance).tolist()
    _aim(o, to_blender(centre))
    d.lens_unit = "FOV"
    d.angle = 2 * np.arctan(height / 2 / distance)
    bpy.context.scene.camera = o
    return o


def lights(azimuth, power=1., key=(-60., 40.), window=(-30., 28.), contrast=1.):
    """Key from the upper left of the picture as in a painter's studio, wide enough for the shade to begin softly; weak warm fill, warm rim
    from behind. `key`: degrees from the camera towards the sitter's left, and up. The eyes mirror a `window` of their own, a little off the
    key, so that the spark sits beside the pupil whatever the head does."""
    def place(az, el, r):
        a, e = np.radians([azimuth + az, el])
        return np.array([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)]) * r
    at = (0, -.3, .4)
    world = bpy.context.scene.world.node_tree.nodes["Background"]
    world.inputs[0].default_value, world.inputs[1].default_value = (.72, .66, .60, 1), .22 / contrast
    area(place(key[0], key[1], 11), at, 4.2, 1060 * power, (1., .92, .81))
    for material in bpy.data.materials:
        if "window" in material.node_tree.nodes:
            for i, q in enumerate(to_blender(place(window[0], window[1], 1.))):
                material.node_tree.nodes["window"].inputs[i].default_value = float(q)
    area(place(55, 4, 12), at, 8, 95 * power / contrast, (1., .80, .62))
    area(place(152, 34, 10), at, 3.0, 800 * power, (1., .90, .78))


def render(path, size=512, samples=64, passes=False, transparent=True, go=True):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = .03
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 6
    s.cycles.transparent_max_bounces = 8
    s.cycles_curves.shape = "RIBBONS"
    s.render.resolution_x = s.render.resolution_y = size
    s.render.film_transparent = transparent
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = .35
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.render.image_settings.color_depth = "16"
    s.render.filepath = path
    if go:
        bpy.ops.render.render(write_still=True)


def medal(centre, height, turn=-68., relief=.16):
    """Presses the whole sitter flat towards the camera, turns everything to metal and lights it from the side: a true low relief"""
    for o in [q for q in bpy.data.objects if q.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(o)
    n = Nodes("struck")
    material = n.done(n.add("BsdfPrincipled", Base_Color=(.62, .62, .62, 1), Metallic=.55, Roughness=.42))
    a = np.radians(turn)
    way = Vector(to_blender([np.sin(a), 0, np.cos(a)]).tolist())
    c = Vector(to_blender(centre).tolist())
    from mathutils import Matrix
    flat = Matrix.Translation(c) @ Matrix.Scale(relief, 4, way) @ Matrix.Translation(-c)
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        o.matrix_world = flat @ o.matrix_world
        for slot in o.material_slots:
            slot.material = material
        if o.type == "CURVES":  # Hair becomes modelled strands, thick enough to be seen as a chiselled line
            r = o.data.attributes["radius"].data
            v = np.empty(len(r))
            r.foreach_get("value", v)
            r.foreach_set("value", v * 2.6)
    cam = camera(turn, 0, centre, height)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = height

    def place(az, el):
        b, e = np.radians([turn + az, el])
        return np.asarray(centre) + 10 * np.array([np.sin(b) * np.cos(e), np.sin(e), np.cos(b) * np.cos(e)])
    area(place(-62, 38), centre, 1.6, 1100, (1, 1, 1))
    area(place(40, 10), centre, 9, 160, (1, 1, 1))

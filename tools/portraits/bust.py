"""One sitter: skin, eyes, hair and beard on the head, and ways to lay clothes and headgear on the body."""
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree

import studio as st
from head import Head, smooth


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def gauss(x, w):
    return np.exp(-(np.asarray(x) / w) ** 2)


def both(name, weight):
    return {name.replace("*", s): weight for s in ("left", "right")}


# What a face says, in units of the muscles that say it. Added to a sitter's own `expression`
MOODS = {
    "stern": {**both("eyebrows-*-down", .45), "mouth-depression": .30, "mouth-compression": .15, **both("eye-*-opened-up", .20)},
    "fierce": {**both("eyebrows-*-down", .60), **both("eye-*-opened-up", .55), "mouth-depression": .25, "mouth-compression": .25},
    "shrewd": {"eyebrows-left-up": .45, "eyebrows-right-down": .30, **both("eye-*-slit", .08), "mouth-compression": .25, "mouth-retraction": .15},
    "weary": {**both("eyebrows-*-inner-up", .35), **both("eye-*-closure", .03), "mouth-depression": .30},
    "proud": {**both("eyebrows-*-up", .30), **both("eye-*-opened-up", .35), "mouth-compression": .30, "mouth-depression": .22},
    "warm": {"mouth-corner-puller": .45, **both("eye-*-slit", .14), **both("eyebrows-*-inner-up", .15)},
    "bold": {**both("eye-*-opened-up", .50), **both("eyebrows-*-down", .20), "mouth-compression": .10},
}


class Surface:
    """Something to shoot rays at from inside: the head, or the trunk"""

    def __init__(self, verts, tris, centre):
        self.centre = np.asarray(centre, float)
        self.tree = BVHTree.FromPolygons(verts.tolist(), tris.tolist())

    @staticmethod
    def ray(turn, down):
        """`turn` in degrees: 0 front, 90 the sitter's left. `down` in degrees from straight up"""
        a, b = np.radians(np.broadcast_arrays(np.asarray(turn, float), np.asarray(down, float)))
        return np.stack([np.sin(a) * np.sin(b), np.cos(b), np.cos(a) * np.sin(b)], -1)

    def radius(self, turn, down):
        d = self.ray(turn, down)
        flat = d.reshape(-1, 3)
        out = np.zeros(len(flat))
        for i, q in enumerate(flat):
            # From outside, so that folds inside the mouth or arms do not count
            hit = self.tree.ray_cast(self.centre + q * 9, -q)
            out[i] = 9 - hit[3] if hit[0] is not None else np.nan
        bad = np.isnan(out)
        if bad.any() and not bad.all():
            good = cKDTree(flat[~bad])
            out[bad] = out[~bad][good.query(flat[bad])[1]]
        return out.reshape(d.shape[:-1])

    def at(self, turn, down, lift=0., radius=None):
        r = self.radius(turn, down) if radius is None else radius
        return self.centre + self.ray(turn, down) * (r + lift)[..., None]


class Bust:
    def __init__(self, skin="#c98f6c", lips="#a85a4a", flush=.5, eyes="#5a3a22", gaze=(0, 0), wrinkles=.0, stubble=0., stubble_colour="#4a4a50",
                 scalp=None, paint=None, lashes=.35, weather=None, mood=None, under=None, kohl=0., rouge=0., matte=0., **person):
        said = dict(person.pop("expression", None) or {})
        for unit_, weight in MOODS.get(mood, {}).items():
            said[unit_] = said.get(unit_, 0) + weight
        self.head = h = Head(expression=said, **person)
        self.sex = person.get("sex", "male")
        self.said = said
        self.wrinkles, self.lash = wrinkles, max(lashes, kohl)
        keep = h.body & (h.v[:, 1] > -5.2)
        verts, faces, used = h.part(keep)
        Bust.last = self
        self.coarse, self.used = (verts, faces), used   # anim.py moves the face with these
        coarse = st.mesh("coarse", verts, faces, levels=3, attributes={k: m[used] for k, m in h.masks.items()})
        e = coarse.evaluated_get(bpy.context.evaluated_depsgraph_get())
        fine = bpy.data.meshes.new_from_object(e)
        n = len(fine.vertices)

        def read(name, kind="value", width=1):
            a = np.empty(n * width)
            fine.attributes[name].data.foreach_get(kind, a)
            return a
        p = np.empty(n * 3)
        fine.vertices.foreach_get("co", p)
        self.p = p = st.from_blender(p.reshape(-1, 3))
        q = np.empty(n * 3)
        fine.vertices.foreach_get("normal", q)
        self.n = st.from_blender(q.reshape(-1, 3))
        self.m = {k: read(k) for k in h.masks}
        polygons = np.array([f.vertices[:] for f in fine.polygons])
        bpy.data.objects.remove(coarse)

        crease = self._creases() * wrinkles
        self.p = p = p + self.n * (crease * .022)[:, None]
        tris = np.concatenate([polygons[:, :3], polygons[:, [0, 2, 3]]])
        self.tris = tris
        colour, wet = self._paint(skin, lips, flush, stubble, stubble_colour, kohl, rouge)
        if scalp:  # (hairline, colour): what shows between the hairs
            roots = self.hairline(scalp[0])(p)[:, None] * .9
            colour = colour * (1 - roots) + np.array(st.srgb(scalp[1])[:3]) * roots
        if under:  # (height below the neck joint, colour): skin that only shows where clothes meet
            low = smooth(h.joints["neck"][1] - under[0] + .04, h.joints["neck"][1] - under[0] - .04, p[:, 1])[:, None]
            colour = colour * (1 - low) + np.array(st.srgb(under[1])[:3]) * low
        if paint:
            colour = paint(self, colour)
        self.colour = colour
        # Lids and nostrils are thin: light that wanders through them would make them glow like a lantern
        thin = np.max([gauss(np.linalg.norm(p - e, axis=1), .24) for e in h.eyes], 0) + .7 * self.m["nose"] * gauss(p[:, 1] - h.nose[1] + .05, .12)
        self.object = st.mesh("head", p, polygons, st.skin(float(np.clip((person.get("age", 45) - 22) / 42, 0, 1)) if weather is None else weather, matte),
                              attributes={"colour": colour, "crease": crease * .5 + .5, "wet": wet, "deep": 1 - np.clip(thin, 0, 1)})

        self.tree = cKDTree(p)
        on_head = p[:, 1] > h.chin[1] - .05
        self.skull = Surface(p, tris[on_head[tris].all(1)], h.centre)
        # The trunk without the head; the neck is a hole
        self.chest_centre = np.array([0, h.joints["neck"][1] - 1.75, h.joints["neck"][2] + .25])
        trunk = p[:, 1] < min(h.joints["neck"][1] + .35, h.chin[1] - .10)
        self.trunk = Surface(p, tris[trunk[tris].all(1)], self.chest_centre)
        self._eyes(eyes, gaze)

    # ------------------------------------------------------------ skin

    def _creases(self):
        """Lines of age in the skin: negative is a groove"""
        p, h = self.p, self.head
        x, y = np.abs(p[:, 0]), p[:, 1]
        front = smooth(-.1, .3, p[:, 2])
        out = np.zeros(len(p))

        def groove(points, width, depth):
            nonlocal out
            line = st.spline(points, 60)
            d, i = cKDTree(line).query(np.stack([x, y], 1))
            t = i / 59
            fade = np.sin(np.pi * np.clip(t * .9 + .05, 0, 1)) ** .6
            out -= depth * fade * (gauss(d, width) - .45 * gauss(d - 2.0 * width, width * 1.1)) * front
        nose, mouth, half = h.nose, h.mouth, h.mouth_half
        ex, ey = h.eyes[0][0], h.eyes[0][1]
        groove([(.13, nose[1] + .08), (.21, nose[1] - .08), (half + .10, mouth[1] + .06), (half + .11, mouth[1] - .10)], .022, 1.)
        groove([(half + .02, mouth[1] - .03), (half + .07, mouth[1] - .14), (half + .05, mouth[1] - .26)], .018, .5)
        for i, d in enumerate((.5, .65, .5)):
            top = ey + .50 + .13 * i
            groove([(0, top - .02), (.15, top + .01), (.34, top + .02), (.50, top - .06)], .016, d)
        groove([(.055, ey + .28), (.045, ey + .19), (.06, ey + .12)], .013, .4)
        groove([(ex - .11, ey - .13), (ex, ey - .19), (ex + .13, ey - .16), (ex + .20, ey - .09)], .018, .7)
        for a in (.12, -.02, -.15):
            groove([(ex + .20, ey + a * .3), (ex + .28, ey + a * .8 + .01), (ex + .36, ey + a * 1.35)], .010, .55)
        out *= .72 + .45 * np.sin(p[:, 0] * 23 + 1.7 * np.sin(y * 9)) * np.sin(y * 17 + 4 * p[:, 0])
        groove([(0, mouth[1] - .17), (.08, mouth[1] - .175), (.14, mouth[1] - .20)], .018, .5)
        return out

    def _paint(self, skin, lips, flush, stubble, stubble_colour, kohl, rouge):
        p, m, h = self.p, self.m, self.head
        base = np.array([int(skin[i:i + 2], 16) for i in (1, 3, 5)]) / 255.
        lip = np.array([int(lips[i:i + 2], 16) for i in (1, 3, 5)]) / 255.
        c = np.tile(base, (len(p), 1))

        def towards(colour, amount):
            nonlocal c
            a = np.clip(amount, 0, 1)[:, None]
            c = c * (1 - a) + np.asarray(colour) * a
        red = base * np.array([1.02, .64, .57])   # Blood seen through skin is brick, not pink
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        ex, ey = h.eyes[0][0], h.eyes[0][1]
        cheek = gauss(np.hypot((x - ex - .10) / 1.1, y - ey + .42), .26) * smooth(0, .4, z)
        towards(red, flush * (1.0 * cheek + .13 * m["nose"] * gauss(y - h.nose[1], .16) + .62 * m["ears"] + .22 * m["chin"]))
        towards(np.array([.80, .28, .24]), rouge * cheek)
        # Three zones of a face: golden brow, red middle, cooler jaw
        towards(np.minimum(1, base * np.array([1.08, 1.06, .94])), .6 * smooth(ey + .3, ey + .6, y) * (y < 1.6))   # The brow is the palest part
        jaw = (1 - smooth(h.mouth[1] - .15, h.nose[1] - .1, y)) * smooth(h.chin[1] - .35, h.chin[1] + .05, y)
        towards(base * np.array([.78, .88, .94]), (.56 if self.sex == "male" else .22) * jaw)   # A shaven beard still shows
        upper_lip = gauss(np.hypot(x / 1.6, y - (h.nose[1] + h.mouth[1]) / 2 + .02), .13) * smooth(0, .4, z)
        towards(base * np.array([.84, .90, .92]), .40 * upper_lip * (1 - m["lips"]))
        # Light catches the forehead, the ridge of the nose and the cheekbones
        towards(np.minimum(1, base * np.array([1.10, 1.08, 1.04])), .22 * gauss(np.hypot(x / 1.4, y - ey - .55), .3) * smooth(0, .4, z))
        # Blood and veins are never even
        patches = np.sin(p[:, 0] * 11 + 3 * np.sin(y * 6)) * np.sin(y * 13 + 2 * np.sin(z * 7 + p[:, 0] * 5)) * np.sin(z * 9 + 1)
        towards(red, .38 * flush * np.clip(patches, 0, 1))
        towards(base * np.array([.90, .92, .82]), .5 * np.clip(-patches, 0, 1))
        nostril = np.abs(self.n[:, 1] + .75) < .35
        towards(np.array([.22, .10, .08]), .75 * nostril * gauss(np.hypot(x - .075, (y - h.nose[1] + .075) * .8), .045) * smooth(h.nose[2] - .32, h.nose[2] - .22, z))
        sockets = gauss(np.hypot((x - ex) / 1.35, y - ey - .02), .19) * smooth(.3, .6, z)
        towards(base * np.array([.80, .68, .60]), .28 * sockets)   # The light does the rest
        # The planes a painter would darken: under the cheekbone, the temple, beside the nose, under the lip and chin
        pale = 1 + .5 * smooth(.62, .82, base.mean())   # Fair skin hides form in strong light, so it needs more drawing
        for cx, cy, wx, wy, k in ((ex + .20, h.mouth[1] + .10, .16, .22, .42), (ex + .36, ey + .20, .12, .22, .30), (.19, h.nose[1] + .10, .06, .22, .32),
                                  (0, h.mouth[1] - .15, .16, .04, .36), (ex - .13, ey + .05, .06, .14, .15)):
            towards(base * np.array([.82, .69, .62]), np.minimum(.9, k * pale) * np.exp(-((x - cx) / wx) ** 2 - ((y - cy) / wy) ** 2) * smooth(-.1, .3, z))
        if stubble:
            grey = np.array([int(stubble_colour[i:i + 2], 16) for i in (1, 3, 5)]) / 255.
            towards(grey, stubble * self.beard_area(p, moustache=1, chin=1, jaw=1) * (1 - m["lips"]))
        edge = smooth(.25, .75, m["lips"])
        towards(lip, .62 * edge)
        # Lips are not one colour: dark where they meet and at the corners, the upper one in its own shade, a lighter swell on the lower
        towards(lip * .72, .32 * edge * gauss(y - self._mouth_line(), .012) + .24 * edge * smooth(.5, 1., x / h.mouth_half))
        towards(lip * .90, .40 * edge * smooth(0, .03, y - self._mouth_line()))
        towards(np.minimum(1, lip * 1.10 + .02), .28 * edge * gauss(x, .10) * gauss(y - self._mouth_line() + .055, .028))
        gap = gauss(y - self._mouth_line(), .010) * (x < h.mouth_half) * smooth(h.mouth[2] - .16, h.mouth[2] - .05, z)
        towards(lip * .35, .3 * gap)
        lash = np.concatenate(h.lashes)
        d = cKDTree(lash[lash[:, 2] < np.median(lash[:, 2]) + .03]).query(p)[0]
        towards(np.array([.16, .09, .08]), (.12 + .4 * self.lash + .4 * kohl) * gauss(d, .014 + .022 * kohl))
        upper = np.concatenate([self._edge(h.lashes[i]) for i in (1, 3)])   # The line under the upper lashes: what makes an eye read from afar
        towards(np.array([.15, .09, .07]), .62 * gauss(cKDTree(upper).query(p)[0], .011))
        if kohl > .5:
            for s in (1, -1):
                line = st.spline([(s * (ex + .15), ey - .01), (s * (ex + .27), ey - .015), (s * (ex + .40), ey + .01)], 40)
                dd = cKDTree(line).query(p[:, :2])[0]
                towards(np.array([.05, .04, .04]), kohl * gauss(dd, .017) * (z > 0))
        inner = [e + np.array([-np.sign(e[0]) * .165, -.02, .08]) for e in h.eyes]
        towards(np.array([.72, .44, .38]), .28 * gauss(np.min([np.linalg.norm(p - q, axis=1) for q in inner], 0), .025))
        wet = np.clip(edge * .8 + .5 * m["nose"] * gauss(y - h.nose[1], .1) + gauss(np.min([np.linalg.norm(p - q, axis=1) for q in inner], 0), .03), 0, 1)
        return np.where(c <= .04045, c / 12.92, ((np.clip(c, 0, 1) + .055) / 1.055) ** 2.4), wet

    @staticmethod
    def _edge(lash, n=40):
        """The roots of a row of lashes as a line"""
        root = lash[lash[:, 2] < np.quantile(lash[:, 2], .5)]
        return st.spline(root[np.argsort(root[:, 0])][::3], n)

    def _mouth_line(self):
        return self.head.mouth[1] - .005

    def _eyes(self, iris, gaze):
        """`gaze` in degrees: to the sitter's left, up"""
        self.gaze = gaze
        material = st.eye_material(iris)
        r = self.head.eye_radius
        for e in self.head.eyes:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=1, location=st.to_blender(e).tolist(),
                                                 rotation=(np.radians(-gaze[1]), 0, np.radians(gaze[0])))
            o = bpy.context.object
            o.name = "eyeball"
            for q in o.data.vertices:  # The cornea stands out a little
                d = np.hypot(q.co.x, q.co.z)
                if q.co.y < 0:
                    q.co.y -= .10 * float(np.exp(-(d / .38) ** 4))
            o.scale = (r, r, r)
            o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
            o.data.materials.append(material)
        # Upper lashes
        paths = []
        rng = np.random.default_rng(3)
        for i, lash in enumerate(self.head.lashes):
            upper = i % 2 == 1
            root = lash[lash[:, 2] < np.quantile(lash[:, 2], .5)]
            root = root[np.argsort(root[:, 0])]
            line = np.array([root[np.abs(root[:, 0] - q) < .03].mean(0) for q in np.linspace(root[2, 0], root[-3, 0], 9) if (np.abs(root[:, 0] - q) < .03).any()])
            if not upper:  # The tear film along the lower lid catches the light
                st.tube("wet", line + (0, .002, .003), .0042, st.gem("tear", "#b98a78"), n=30, sides=8)
            for _ in range(int((130 if upper else 40) * self.lash)):
                k = rng.integers(0, len(root) - 1)
                a = root[k] + (root[k + 1] - root[k]) * rng.random()
                out = unit(np.array([(a[0] - self.head.eyes[i // 2][0]) * 1.6, .10 if upper else -.5, 1.]))
                t = np.linspace(0, 1, 6)[:, None]
                paths.append(a + out * t * (.055 if upper else .025) + np.array([0, .03 if upper else -.005, 0]) * t ** 2)
        st.strands("lashes", np.array(paths), .0014, st.hair_material("#1a1210", name="lash"))

    # ------------------------------------------------------------ hair

    def sample(self, density, count, seed=0, above=-3.):
        """Points on the skin with their normals. `density` takes points and gives 0..1"""
        rng = np.random.default_rng(seed)
        t = self.tris[(self.p[self.tris][:, :, 1] > above).all(1)]
        a, b, c = (self.p[t[:, i]] for i in range(3))
        size = np.linalg.norm(np.cross(b - a, c - a), axis=1) * np.clip(density((a + b + c) / 3), 0, 1)
        if size.sum() <= 0:
            raise ValueError("no hair anywhere")
        i = rng.choice(len(t), count, p=size / size.sum())
        u, v = rng.random((2, count))
        flip = u + v > 1
        u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
        u, v = u[:, None], v[:, None]
        n = self.n
        return a[i] + (b - a)[i] * u + (c - a)[i] * v, unit(n[t[i, 0]] * (1 - u - v) + n[t[i, 1]] * u + n[t[i, 2]] * v)

    def grow(self, name, density, count, length, direction, material, lift=.04, rise=.35, points=14, clump=.5, clumps=30, frizz=.012, curl=0.,
             curl_size=.05, radius=.0035, seed=0, above=-3., spread=.25, hug=0.):
        """Hair growing where `density` says, following `direction(p, t, root)`, never into the skin.

        hug: how much it keeps to the skin instead of flying off. lift: height of the hair above the skin half way. clumps: strands to a lock. curl: turns along the strand
        """
        rng = np.random.default_rng(seed + 10)
        root, normal = self.sample(density, count, seed, above)
        length = (length(root) if callable(length) else np.full(count, float(length))) * rng.uniform(.8, 1.1, count)
        lift = (lift(root) if callable(lift) else np.full(count, float(lift))) * rng.uniform(1 - spread * 2, 1 + spread, count)
        step = (length / (points - 1))[:, None]
        path = [root - normal * .01]
        p = root.copy()
        near_n = normal
        for i in range(1, points):
            t = i / (points - 1)
            d = unit(direction(p, t, root))
            d = unit(d - hug * near_n * np.einsum("ij,ij->i", d, near_n)[:, None])
            d = unit(d + normal * max(0, rise * (1 - 2.5 * t)))
            p = p + d * step
            for _ in range(2):
                near = self.tree.query(p)[1]
                height = np.einsum("ij,ij->i", p - self.p[near], self.n[near])
                want = lift * min(1, t * 3)
                p = p + self.n[near] * np.clip(want - height, -.08 * hug, .2)[:, None]
                near_n = self.n[near]
            path.append(p)
        paths = np.stack(path, 1)
        t = np.linspace(0, 1, points)[None, :, None]
        leaders = rng.choice(count, max(1, count // clumps), replace=False)
        mine = cKDTree(root[leaders]).query(root)[1]
        guide = paths[leaders][mine]
        pull = clump * t ** .7
        paths = paths * (1 - pull) + guide * pull
        if curl:
            turn = 2 * np.pi * (curl * t[..., 0] + rng.random(len(leaders))[mine][:, None])
            side = unit(np.cross(np.gradient(guide, axis=1), [0.02, .1, 1.]))
            up = unit(np.cross(np.gradient(guide, axis=1), side))
            size = curl_size * np.minimum(1, t * 3)
            paths = paths + size * (np.cos(turn)[..., None] * side + np.sin(turn)[..., None] * up)
        wander = np.cumsum(rng.normal(0, 1, paths.shape), axis=1) / np.sqrt(points)
        paths = paths + frizz * wander * t
        tone = np.clip(.5 + .28 * rng.normal(size=count) * .7 + .25 * (rng.random(len(leaders))[mine] - .5), 0, 1)
        return st.strands(name, paths, radius, material, tone)

    def hairdo(self, name, turns, downs, lift, material, depth=.06, radius=.0035, frizz=.01, seed=0, locks=0, wave=0., waves=3., groove=.03, tip=.35, root=99.):
        """Dressed hair and wigs. turns and downs [n, k] are the ways of the strands in degrees over the head, lift(turn, down) the height of the mass, root how fast it rises from the skin"""
        rng = np.random.default_rng(seed + 20)
        n, k = turns.shape
        r = self.skull.radius(turns, downs)
        t = np.linspace(0, 1, k)[None]
        deep = rng.random(n)[:, None] ** 1.5 * depth
        h = lift(turns, downs) - deep * np.minimum(1, lift(turns, downs) / (depth + .03))
        h = h * np.minimum(1, .06 + t * root)
        tone = rng.random(n)
        if locks:  # The mass falls into locks with grooves between them
            which = np.argsort(np.argsort(turns[:, k // 2] + downs[:, k // 2] * .01)) * locks // n
            inside = (np.argsort(np.argsort(turns[:, k // 2] + downs[:, k // 2] * .01)) * locks / n) % 1
            h = h + groove * (np.sin(np.pi * inside)[:, None] - .6) * np.minimum(1, t * 4)
            tone = np.clip(.5 + .22 * rng.normal(size=n) + .3 * (rng.random(locks + 1)[which] - .5), 0, 1)
            h = h + wave * np.sin(2 * np.pi * (waves * t + rng.random(locks + 1)[which][:, None] * .35))
        q = self.skull.centre + self.skull.ray(turns, downs) * (r + np.maximum(h, .006))[..., None]
        q = q + frizz * np.cumsum(rng.normal(size=q.shape), 1) / np.sqrt(k)
        return st.strands(name, q, radius, material, tone, tip)

    def lock(self, name, points, size, material, count=900, twist=1.5, curl=0., curl_size=.0, radius=.0035, samples=40, frizz=.012, seed=0, hollow=0., tip=.4):
        """A lock, ringlet, tail or braid part: strands wound around a line. `size` is its thickness along the way"""
        rng = np.random.default_rng(seed + 30)
        line = st.spline(points, samples)
        _, a, b = st.frames(line)
        s = np.linspace(0, 1, samples)
        if curl:
            w = 2 * np.pi * curl * s + rng.random() * 6
            line = line + curl_size * np.minimum(1, s * 5)[:, None] * (np.cos(w)[:, None] * a + np.sin(w)[:, None] * b)
            _, a, b = st.frames(line)
        thick = np.interp(s, np.linspace(0, 1, np.size(size)), np.atleast_1d(size))
        r = np.sqrt(hollow ** 2 + (1 - hollow ** 2) * rng.random(count))[:, None]
        w = 2 * np.pi * (rng.random(count)[:, None] + twist * s[None])
        q = line[None] + (r * thick)[..., None] * (np.cos(w)[..., None] * a[None] + np.sin(w)[..., None] * b[None])
        q = q + frizz * np.cumsum(rng.normal(size=q.shape), 1) / np.sqrt(samples)
        return st.strands(name, q, radius, material, None, tip)

    def braid(self, name, points, size, material, turns=6., count=500, seed=0, **kw):
        line = st.spline(points, 90)
        _, a, b = st.frames(line)
        s = np.linspace(0, 1, 90)
        thick = np.interp(s, np.linspace(0, 1, np.size(size)), np.atleast_1d(size))
        for i in range(3):
            w = 2 * np.pi * (turns * s + i / 3)
            path = line + (thick * .55)[:, None] * (np.sin(w)[:, None] * a + .5 * np.sin(2 * w)[:, None] * b)
            self.lock(f"{name}{i}", path, thick * .55, material, count, twist=.3, samples=90, frizz=.006, seed=seed + i, **kw)

    def ring(self, turn, y, lift=0., tilt=0.):
        """Points around the head at a height. tilt: rise per decimetre towards the back"""
        turn = np.asarray(turn, float)
        c = self.head.centre
        out = []
        for a in np.radians(turn):
            d = np.array([np.sin(a), 0, np.cos(a)])
            r = 1.
            for _ in range(2):
                here = y - tilt * r * np.cos(a)
                hit = self.skull.tree.ray_cast((c[0] + 3 * d[0], here, c[2] + 3 * d[2]), (-d[0], 0, -d[2]))
                r = 3 - hit[3] if hit[0] is not None else .55
            out.append((c[0] + d[0] * (r + lift), here, c[2] + d[2] * (r + lift)))
        return np.array(out)

    def skull_angles(self, p):
        """Turn and height of points on the head: 0 at the front, height 0 at the eyes, 1 at the crown"""
        q = p - self.head.centre
        return np.degrees(np.arctan2(q[:, 0], q[:, 2])), p[:, 1] / self.head.crown[1]

    def hairline(self, line, soft=.085):
        """Scalp above the line given as [(turn, height)] for 0..180, both sides"""
        t, y = np.array(sorted(line)).T

        def density(p):
            turn, height = self.skull_angles(p)
            ear = np.minimum(cKDTree(self.p[self.m["ears"] > .5]).query(p, distance_upper_bound=.06)[0], 1.)
            return smooth(-soft, soft, height - np.interp(np.abs(turn), t, y)) * smooth(.01, .05, ear)
        return density

    def beard_area(self, p, moustache=0., chin=0., jaw=0., neck=.12, line=.0, soul=0.):
        """Density of a beard. `line` lowers the edge on the cheeks"""
        h = self.head
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        half, mouth, nose, bottom = h.mouth_half, h.mouth[1], h.nose[1], h.chin[1]
        front = smooth(h.mouth[2] - .45, h.mouth[2] - .3, z)
        d = moustache * smooth(mouth + .015, mouth + .045, y + .25 * np.clip(x - half * .8, 0, 1)) * (1 - smooth(nose - .10, nose - .055, y + .55 * x)) * \
            (1 - smooth(half * 1.12, half * 1.4, x)) * front
        d = np.maximum(d, chin * (1 - smooth(mouth - .15, mouth - .09, y - .35 * np.clip(x - .1, 0, 1))) * (1 - smooth(half * .85, half * 1.25, x)) *
                       smooth(bottom - neck - .08, bottom - neck, y) * front)
        d = np.maximum(d, soul * (1 - smooth(mouth - .10, mouth - .07, y)) * (1 - smooth(.03, .07, x)) * smooth(mouth - .24, mouth - .2, y) * front)
        ear = self.p[self.m["ears"] > .5]
        ear_z = np.quantile(ear[:, 2], .85)
        reach = np.clip((h.mouth[2] - z) / (h.mouth[2] - ear_z), 0, 1.2)
        top = mouth - .02 - line + (0 - mouth + .02 + line) * smooth(.45, 1.0, reach)
        cheek = (1 - smooth(top - .05, top + .05, y)) * smooth(ear_z - .06, ear_z + .02, z) * smooth(bottom - neck - .08, bottom - neck, y - .25 * reach)
        cheek *= smooth(half * .7, half * 1.2, x)
        return np.maximum(d, jaw * cheek)

    def front(self, xy):
        """The face seen from straight ahead: points and normals at (x, y)"""
        q, n = [], []
        for x, y in np.atleast_2d(xy):
            hit = self.trunk_all.ray_cast((x, y, 4), (0, 0, -1))
            q.append(hit[0][:] if hit[0] is not None else (x, y, -1))
            n.append(hit[1][:] if hit[0] is not None else (0, 0, 1))
        return np.array(q), np.array(n)

    def brows(self, colour, points=((.07, .20), (.20, .27), (.36, .25), (.46, .17)), width=.045, count=520, length=.13, second=None, radius=.003, share=.3):
        """Points are (x, y) from between the eyes, for one side"""
        rng = np.random.default_rng(5)
        paths = []
        # A brow never lies on the lid: its lower edge keeps 4 mm above the lashes, or the eye has no socket and looks pinched
        low = min(p[1] for p in points[1:3]) - .5 * width - max(float(v[:, 1].max()) for v in self.head.lashes)
        points = np.array(points) + (0, max(0., .040 - low))
        for side in (1, -1):
            line = st.spline(np.array(points) * (side, 1), 100)
            along = np.gradient(line, axis=0)
            along /= np.linalg.norm(along, axis=1, keepdims=True)
            for _ in range(count):
                t = rng.beta(1.1, 1.25)
                i = int(t * 99)
                w = width * (1 - .65 * t) * (.7 + .3 * min(1, t * 8))
                across = rng.normal() * .62   # Loose at the edges: a brow is not a bar
                root = line[i] + np.array([-along[i][1], along[i][0]]) * side * across * w
                way = along[i] + np.array([0, 1.]) * (.75 * (1 - t) ** 2 - .35 * across)
                way /= np.linalg.norm(way)
                s = np.linspace(0, 1, 6)[:, None]
                flat = root + way * s * length * rng.uniform(.6, 1.1)
                q, normal = self.front(flat)
                paths.append(q + normal * (.004 + .018 * np.sin(np.pi * s * .8)))
        return st.strands("brows", np.array(paths), radius * .72, st.hair_material(colour, second, share, name="brow"))

    # ------------------------------------------------------------ clothes

    def garment(self, name, material, top=28., bottom=128., lift=.10, folds=0., fold_count=9., drape=0., thickness=.05, cols=220, rows=110, blur=5, seed=0,
                shape=None, attributes=None):
        """Cloth over the shoulders. `top` is the neckline in degrees from straight up, a number or [(turn, down)] for 0..180 or -180..180.

        shape(turn, down, share): additional height. Returns the function for points on it: (turn, down, lift)
        """
        self._tuck(top)
        turn = np.linspace(-180, 180, cols, endpoint=False)
        s = np.linspace(0, 1, rows)
        edge = self._line(top, turn)
        down = edge[None] + (bottom - edge)[None] * s[:, None]
        turns = np.broadcast_to(turn, down.shape)
        r = self.trunk.radius(turns, down)
        raw = r
        for _ in range(blur):
            r = (r + np.roll(r, 1, 1) + np.roll(r, -1, 1)) / 3
            r[1:-1] = (r[:-2] + r[1:-1] + r[2:]) / 3
        near = 1 - smooth(.10, .40, s)[:, None]   # Around the neck cloth lies on the body, however smooth it is below
        r = np.maximum(r, (raw - lift + .04) * near + r * (1 - near))
        rng = np.random.default_rng(seed)
        a = np.radians(turns)
        w = sum(rng.uniform(.4, 1) * np.sin(k * a + rng.uniform(0, 6) + 1.3 * np.sin(2.2 * s[:, None] * np.pi + rng.uniform(0, 6)))
                for k in (fold_count, fold_count * 1.6 // 1, fold_count * 2.3 // 1)) / 2
        w = np.sign(w) * np.abs(w) ** .8
        r = r + lift + folds * w * smooth(0, .35, s)[:, None] + drape * smooth(.1, 1, s)[:, None]
        if shape:
            r = r + shape(turns, down, np.broadcast_to(s[:, None], down.shape))
        points = self.trunk.at(turns, down, radius=r)
        extra = {k: f(turns, down, points) for k, f in (attributes or {}).items()}
        st.grid(name, points, material, wrap_v=True, thickness=thickness, levels=1, attributes=extra)

        from scipy.interpolate import RegularGridInterpolator
        wide = np.concatenate([turn - 360, turn, turn + 360])
        look = RegularGridInterpolator((s, wide), np.concatenate([r, r, r], 1), bounds_error=False, fill_value=None)

        def on(t, d, up=0.):
            t, d = np.broadcast_arrays(np.asarray(t, float), np.asarray(d, float))
            e = self._line(top, t)
            share = np.clip((d - e) / (bottom - e), 0, 1)
            return self.trunk.at(t, d, radius=look(np.stack([share, t], -1)).reshape(t.shape) + thickness + up)
        return on

    def _tuck(self, top):
        """Pulls the skin in where cloth covers it, so that it never shows through"""
        q = self.p - self.chest_centre
        r = np.linalg.norm(q, axis=1) + 1e-9
        turn, down = np.degrees(np.arctan2(q[:, 0], q[:, 2])), np.degrees(np.arccos(q[:, 1] / r))
        share = smooth(3, 14, down - self._line(top, turn)) * (self.p[:, 1] < self.head.chin[1] - .1)
        self.tucked = share = np.maximum(share, getattr(self, "tucked", 0))
        q = self.p - q / r[:, None] * (share * .38)[:, None]
        self.object.data.vertices.foreach_set("co", st.to_blender(q).ravel())
        self.object.data.update()

    @staticmethod
    def _line(line, turn):
        if np.isscalar(line):
            return np.full(np.shape(turn), float(line))
        t, d = np.array(sorted(line), float).T
        return np.interp(turn if t[0] < 0 else np.abs(turn), t, d)

    def strip(self, name, on, a, b, material, n=60, across=10, lift=.02, thickness=.03, belly=0., attributes=None, levels=1):
        """A band of cloth lying on `on` between two lines of (turn, down)"""
        a, b = st.spline(a, n), st.spline(b, n)
        w = np.linspace(0, 1, across)[None, :, None]
        q = a[:, None] * (1 - w) + b[:, None] * w
        up = lift + belly * np.sin(np.pi * w[..., 0]) * np.ones((n, 1))
        points = on(q[..., 0], q[..., 1], up)
        extra = {k: f(np.broadcast_to(np.linspace(0, 1, n)[:, None], points.shape[:2]), np.broadcast_to(w[..., 0], points.shape[:2])) for k, f in (attributes or {}).items()}
        return st.grid(name, points, material, thickness=thickness, levels=levels, attributes=extra)

    def neck_ring(self, turn, y, lift=0.):
        """Points around the neck at a height"""
        turn, y, lift = np.broadcast_arrays(np.asarray(turn, float), y, lift)
        neck = self.head.joints["neck"]
        out = []
        for t, h, up in zip(np.radians(turn), y, lift):
            c = np.array([0, h, neck[2] + .1 + .12 * (h - neck[1])])
            d = np.array([np.sin(t), 0, np.cos(t)])
            hit = self.trunk_all.ray_cast(c + d * 3, -d)
            out.append(c + d * (min(3 - hit[3] if hit[0] is not None else .6, .78) + up))
        return np.array(out)

    @property
    def trunk_all(self):
        if not hasattr(self, "_all"):
            self._all = BVHTree.FromPolygons(self.p.tolist(), self.tris.tolist())
        return self._all

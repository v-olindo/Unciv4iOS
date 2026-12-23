#!/usr/bin/env python3
"""Life for a finished sitter. Moves the face, eyes and head of everything in the scene, renders the moods and the blink as small pieces of
the picture, and measures how each point of the picture moves, so that the game can do the same to the painting. See README.md

    python anim.py render [--draft] [--out DIR] names...     # the picture, its pieces and its motion, as DIR/<name>*.png and <name>.npz
    python anim.py present DIR [names...]                    # paints them and writes the game's files
"""
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SIZE = 640          # The painting in the game
NODES = 128         # The game warps it with a net of this many cells a side
COARSE = 32         # Slow motion of the whole sitter is stored on a wider net
PAD = 6             # Pixels around a piece in the sheet, so that neighbours do not bleed


def both(name, weight):
    return {name.replace("*", s): weight for s in ("left", "right")}


# What the face does in each state of diplomacy, in MakeHuman's units of expression: brows, lids and the corners of the mouth, and not much of each.
# `keep`: how much of the sitter's own look stays.
# `gaze`: "viewer", or degrees added to the sitter's own (to their left, up)
MOODS = {
    "pleased": dict(units={"mouth-corner-puller": .50, **both("eye-*-slit", .22), **both("eyebrows-*-up", .12)}, keep=.6, gaze="viewer"),
    "angry": dict(units={**both("eyebrows-*-down", .75), **both("eye-*-slit", .12), **both("nose-*-elevation", .18), "mouth-compression": .20, "mouth-depression": .28},
                  keep=.6, gaze="viewer"),
    # Downcast, not shut: the lids only follow the eyes down. Shut eyes with raised brows read as a wince
    "defeated": dict(units={**both("eyebrows-*-inner-up", .50), **both("eye-*-closure", .08), "mouth-depression": .30}, keep=.6, gaze=(4, -12)),
}
SHUT = -9.          # Eyes shut whatever the mood does to the lids
GLANCES = {"glance-a": (9, 1), "glance-b": (-7, -3)}   # Small looks aside, in degrees from the sitter's own gaze
TURN = 2.           # Degrees of the head for the fields `yaw`, `pitch` and `roll`
BREATH = .012       # Decimetres the shoulders rise for the field `breath`


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def meet_the_eye(view):
    """Turns the sitter's eyes to the viewer: a leader looks at the one they are talking to. Looks aside belong to the animation"""
    import bpy
    from bust import Bust
    Bust.last.gaze = gaze = (view["turn"] * .94, 2.5)
    for o in bpy.data.objects:
        if o.name.startswith("eyeball"):
            o.rotation_euler = (np.radians(-gaze[1]), 0, np.radians(gaze[0]))


class Rig:
    """Holds a built sitter as it was, and puts it into a pose"""

    def __init__(self, bust=None):
        import bpy
        from scipy.spatial import cKDTree
        import studio as st
        from bust import Bust
        self.b = b = bust or Bust.last
        self.base = self._fine(b.coarse[0])
        self.tree = cKDTree(self.base)
        self.rest = []
        for o in bpy.data.objects:
            if o.name.startswith("eyeball") or o.get("rigid"):
                continue
            if o.type == "MESH":
                co = np.empty(len(o.data.vertices) * 3)
                o.data.vertices.foreach_get("co", co)
                co = co.reshape(-1, 3)
                if o is b.object:
                    self.rest.append((o, co, np.arange(len(co)), np.ones(len(co))))
                else:
                    d, i = self.tree.query(np.nan_to_num(st.from_blender(co)))   # A sitter may have a stray point that is nowhere
                    self.rest.append((o, co, i, 1 - smooth(.15, .4, d)))
            elif o.type == "CURVES":
                data = o.data.attributes["position"].data
                co = np.empty(len(data) * 3)
                data.foreach_get("vector", co)
                k = len(data) // len(o.data.curves)
                co = co.reshape(-1, k, 3)
                d, i = self.tree.query(np.nan_to_num(st.from_blender(co[:, 0])))   # A hair goes where its root goes
                self.rest.append((o, co.reshape(-1, 3), np.repeat(i, k), np.repeat(1 - smooth(.15, .4, d), k)))
        self.eyes = [(o, tuple(o.rotation_euler)) for o in bpy.data.objects if o.name.startswith("eyeball")]
        self.moved = np.zeros_like(self.base)

    def _fine(self, verts):
        import bpy
        import studio as st
        o = st.mesh("tmp", verts, self.b.coarse[1], levels=3)
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m = e.to_mesh()
        p = np.empty(len(m.vertices) * 3)
        m.vertices.foreach_get("co", p)
        e.to_mesh_clear()
        bpy.data.objects.remove(o)
        return st.from_blender(p.reshape(-1, 3))

    def delta(self, units=None, open=1.):
        """How far each point of the skin moves for these units of expression, and the eyes this far open"""
        if not units and open == 1:
            return np.zeros_like(self.base)
        return self._fine(self.b.head.pose(units, open)[self.b.used]) - self.base

    def mood(self, name):
        """Units to add to the sitter's own expression, and the gaze in degrees"""
        m = MOODS[name]
        units = dict(m["units"])
        for k, w in self.b.said.items():
            if k != "mouth-compression":   # Lips that are closed stay closed: dignity first
                units[k] = units.get(k, 0) - (1 - m["keep"]) * w
        return units, self.gaze(m["gaze"])

    def gaze(self, how):
        mine = self.b.gaze
        if how == "viewer":
            return mine
        return (mine[0] + how[0], mine[1] + how[1])

    def pose(self, units=None, gaze=None, open=1.):
        import bpy
        import studio as st
        self.moved = dp = self.delta(units, open)
        for o, co, i, w in self.rest:
            new = co + st.to_blender(dp[i] * w[:, None])
            if o.type == "MESH":
                o.data.vertices.foreach_set("co", new.ravel())
                o.data.update()
            else:
                o.data.attributes["position"].data.foreach_set("vector", new.ravel())
                o.data.update_tag()
        for o, was in self.eyes:
            o.rotation_euler = was if gaze is None else (np.radians(-gaze[1]), 0, np.radians(gaze[0]))
        bpy.context.view_layer.update()

    # ------------------------------------------------------------ the picture

    def shoot(self, view, size, elevation=3.):
        """Sets up light and camera, and looks where each pixel of the picture is in space"""
        import bpy
        import studio as st
        self.view, self.size = view, size
        st.lights(view["turn"])
        st.camera(view["turn"], elevation, view["centre"], view["height"])
        s = bpy.context.scene
        s.render.use_persistent_data = True
        bpy.context.view_layer.update()
        cam = s.camera
        m = np.array(cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=size, y=size)) @ np.array(cam.matrix_world.inverted())

        def project(p):
            q = np.concatenate([st.to_blender(p), np.ones(p.shape[:-1] + (1,))], -1) @ m.T
            ndc = q[..., :2] / q[..., 3:]
            return np.stack([(ndc[..., 0] * .5 + .5) * size, (.5 - ndc[..., 1] * .5) * size], -1)
        self.project = project

    def where(self, path):
        """Renders where each pixel is: [size, size, 3] in our axes, and whether the sitter is there"""
        import bpy
        import studio as st
        s = bpy.context.scene
        n = st.Nodes("where")
        colour = n.add("Mapping", Vector=n.add("NewGeometry"), Scale=(.04, .04, .04), Location=(.5, .5, .5))
        bpy.context.view_layer.material_override = n.done(n.add("Emission", Color=colour, Strength=1.))
        st.render(path, self.size, 1, go=False)
        s.cycles.use_adaptive_sampling = s.cycles.use_denoising = False
        s.cycles.pixel_filter_type = "BOX"
        s.render.image_settings.file_format = "OPEN_EXR"
        s.render.image_settings.color_depth = "32"
        s.render.use_border = False
        s.render.filepath = path
        bpy.ops.render.render(write_still=True)
        bpy.context.view_layer.material_override = None
        s.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
        image = bpy.data.images.load(path)
        a = np.empty(self.size * self.size * 4, np.float32)
        image.pixels.foreach_get(a)
        bpy.data.images.remove(image)
        a = a.reshape(self.size, self.size, 4)[::-1]
        there = a[..., 3] > .5
        self.p = st.from_blender((a[..., :3] - .5) / .04)
        self.there = there
        return self.p, there

    def render(self, path, samples, box=None):
        """`box`: only this part (x0, y0, x1, y1) in pixels; the rest of the file stays empty"""
        import bpy
        import studio as st
        r = bpy.context.scene.render
        r.use_border = box is not None
        r.use_crop_to_border = False
        if box:
            r.border_min_x, r.border_max_x = box[0] / self.size, box[2] / self.size
            r.border_min_y, r.border_max_y = 1 - box[3] / self.size, 1 - box[1] / self.size
        st.render(path, self.size, samples)

    # ------------------------------------------------------------ how the picture moves

    def flow(self, move):
        """Pixels each point of the picture moves when points in space move by `move(p)`. Around the sitter it fades out"""
        from scipy.ndimage import distance_transform_edt, gaussian_filter
        p = self.p.reshape(-1, 3)
        d = (self.project(p + move(p)) - self.project(p)).reshape(self.size, self.size, 2) * self.there[..., None]
        far, (iy, ix) = distance_transform_edt(~self.there, return_indices=True)
        d = d[iy, ix] * np.exp(-far / (self.size * .035))[..., None]
        return np.stack([gaussian_filter(d[..., i], self.size / 500) for i in range(2)], -1)

    def flow_of_face(self, dp):
        def move(p):
            d, i = self.tree.query(p)
            return dp[i] * (1 - smooth(.15, .4, d))[:, None]
        return self.flow(move)

    def flow_of_head(self, yaw=0., pitch=0., roll=0.):
        """The head turns on the neck: degrees to the sitter's left, down, and tilting to their left"""
        j = self.b.head.joints
        low, high = j["neck"][1], j["head"][1]
        pivot = np.array([0, high, j["head"][2]])
        a, b_, c = np.radians([yaw, pitch, roll])

        def move(p):
            w = smooth(low, high + .1, p[:, 1])
            q = p - pivot
            ya, pa, ra = a * w, b_ * w, c * w
            x, y, z = q[:, 0], q[:, 1], q[:, 2]
            x, z = x * np.cos(ya) + z * np.sin(ya), -x * np.sin(ya) + z * np.cos(ya)
            y, z = y * np.cos(pa) - z * np.sin(pa), y * np.sin(pa) + z * np.cos(pa)
            x, y = x * np.cos(ra) + y * np.sin(ra), -x * np.sin(ra) + y * np.cos(ra)
            return np.stack([x, y, z], 1) - q
        return self.flow(move)

    def flow_of_breath(self):
        bottom = self.view["centre"][1] - self.view["height"] / 2
        top = self.b.head.joints["neck"][1] - .3

        def move(p):
            rise = smooth(bottom, top, p[:, 1])
            return np.stack([0 * rise, BREATH * rise, BREATH * .5 * rise * smooth(top + .5, top - 1, p[:, 1])], 1)
        return self.flow(move)

    def box(self, flows, also=None, margin=2):
        """The part of the picture that these flows move, with what `also` (x0, y0, x1, y1) covers: in crossings of the net"""
        step = self.size / NODES
        moving = np.max([np.abs(f).max(-1) for f in flows], 0) > .4 * self.size / SIZE
        ys, xs = np.nonzero(moving)
        lo = np.floor(np.array([xs.min(), ys.min()]) / step) - margin
        hi = np.ceil(np.array([xs.max(), ys.max()]) / step) + margin
        if also is not None:
            lo, hi = np.minimum(lo, also[:2]), np.maximum(hi, also[2:])
        return np.concatenate([np.clip(lo, 1, NODES - 1), np.clip(hi, 1, NODES - 1)]).astype(int)

    def eyes_box(self):
        """Around the eyeballs, for the glances"""
        step = self.size / NODES
        q = self.project(np.array([e + (s * .24, t * .11, .1) for e in self.b.head.eyes for s in (-1, 1) for t in (-1, 1)]))
        return np.concatenate([np.floor(q.min(0) / step) - 1, np.ceil(q.max(0) / step) + 1])


def render(name, out, draft=False, stills=False, only=()):
    """`only`: moods to render again into what is there already, when just their definition has changed"""
    import time
    import bpy
    import studio as st
    from build import sitters
    started = time.time()
    make, view = sitters()[name]
    size, samples = (600, 14) if draft else (900, 32)
    st.reset()
    make()
    meet_the_eye(view)
    rig = Rig()
    rig.shoot(view, size)
    file = os.path.abspath(os.path.join(out, name))
    rig.where(file + ".where.exr")
    os.remove(file + ".where.exr")
    rig.render(file + ".png", samples)
    if stills:
        print(f"DONE {name}: {time.time() - started:.0f} s", flush=True)
        return
    step = size / NODES
    if only:
        old = np.load(file + ".npz")
        names, kept, boxes = [str(n) for n in old["names"]], old["flows"].copy(), {"face": old["boxes"][0], "eyes": old["boxes"][1]}
        for mood in only:
            units, gaze = rig.mood(mood)
            kept[names.index(mood)] = rig.flow_of_face(rig.delta(units))
            for key, box, shut in ((mood, "face", 1.), (mood + "-blink", "eyes", SHUT)):
                rig.pose(units, gaze, shut)
                rig.render(f"{file}.{key}.png", samples, tuple((boxes[box] + (-2, -2, 2, 2)) * step))
        rig.pose()
        np.savez_compressed(file + ".npz", size=old["size"], boxes=old["boxes"], names=old["names"], flows=kept.astype(np.float32), pieces=old["pieces"])
        print(f"DONE {name} ({', '.join(only)}): {time.time() - started:.0f} s", flush=True)
        return
    flows = {"yaw": rig.flow_of_head(yaw=TURN), "pitch": rig.flow_of_head(pitch=TURN), "roll": rig.flow_of_head(roll=TURN), "breath": rig.flow_of_breath()}
    flows["blink"] = rig.flow_of_face(rig.delta(open=SHUT))
    moods = {mood: rig.mood(mood) for mood in MOODS}
    for mood, (units, gaze) in moods.items():
        flows[mood] = rig.flow_of_face(rig.delta(units))
    boxes = {"eyes": rig.box([flows["blink"]], rig.eyes_box())}
    boxes["face"] = rig.box([flows[m] for m in MOODS], boxes["eyes"])
    pieces = {}   # name: (box, flows that make it)

    def piece(key, box, units, gaze, made_of, open=1.):
        rig.pose(units, gaze, open)
        grown = (boxes[box] + (-2, -2, 2, 2)) * step
        rig.render(f"{file}.{key}.png", samples, tuple(grown))
        pieces[key] = (box, made_of)
    piece("blink", "eyes", None, None, ["blink"], SHUT)
    for key, (side, up) in GLANCES.items():
        piece(key, "eyes", None, rig.gaze((side, up)), [])
    for mood, (units, gaze) in moods.items():
        piece(mood, "face", units, gaze, [mood])
        piece(mood + "-blink", "eyes", units, gaze, [mood, "blink"], SHUT)
    rig.pose()
    np.savez_compressed(file + ".npz", size=size, boxes=np.array([boxes["face"], boxes["eyes"]]), names=np.array(list(flows)),
                        flows=np.stack(list(flows.values())).astype(np.float32),
                        pieces=np.array([f"{k}|{b}|{','.join(m)}" for k, (b, m) in pieces.items()]))
    print(f"DONE {name}: {time.time() - started:.0f} s", flush=True)


# ---------------------------------------------------------------- from renders to the game's files

def _sample(flow, n, size):
    """The flow at the (n + 1)^2 crossings of a net, in pixels of the game's painting"""
    from scipy.ndimage import gaussian_filter, map_coordinates
    k = len(flow) / n
    at = np.mgrid[0:n + 1, 0:n + 1] * k - .5
    soft = [gaussian_filter(flow[..., i], k * .35) for i in range(2)]
    return np.stack([map_coordinates(q, at, order=1, mode="nearest") for q in soft], -1) * (size / len(flow))


def _text(s):
    b = s.encode("ascii")
    return struct.pack(">B", len(b)) + b


def present(renders, name, assets, seed=1, quality=85, stills=False):
    from PIL import Image
    import present as pr
    from scenes import SCENES
    from build import sitters
    view = sitters()[name][1]
    file = os.path.join(renders, name)
    base = pr.load(file + ".png")
    whole = pr.scene(base, SCENES[name], seed=seed)
    os.makedirs(os.path.join(assets, "LeaderAnim"), exist_ok=True)
    Image.fromarray((whole * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.LANCZOS).save(os.path.join(assets, "LeaderIcons", name + ".jpg"), quality=90, optimize=True)
    face = os.path.join(assets, "LeaderFaces", name + ".png")
    pr.round_crop(whole, view).save(face, optimize=True)
    import shutil
    import subprocess
    if shutil.which("pngquant"):   # A third of the size, and no difference to see: the grain of the paint hides the dither
        subprocess.run(["pngquant", "--quality=80-98", "--speed", "1", "--force", "--output", face, face], check=False)
    if stills or not os.path.exists(file + ".npz"):
        return None
    data = np.load(file + ".npz")
    size = int(data["size"])
    step = size / NODES
    boxes = dict(zip(("face", "eyes"), data["boxes"]))
    flows = dict(zip(data["names"], data["flows"]))

    # The pieces: each is painted as part of the whole picture, so that it fits stroke for stroke
    scale = SIZE / size
    tiles, pieces = [], []
    for line in data["pieces"]:
        key, box, made_of = str(line).split("|")
        x0, y0, x1, y1 = boxes[box]
        c, a = pr.load(f"{file}.{key}.png")
        g = (np.array([x0 - 2, y0 - 2, x1 + 2, y1 + 2]) * step).astype(int)
        inside = np.zeros((size, size), bool)
        inside[g[1]:g[3], g[0]:g[2]] = True
        picture = np.where(inside[..., None], c, base[0]), np.where(inside, a, base[1])
        region = np.zeros((size, size), bool)
        pad = int(np.ceil(PAD / scale)) + 2
        region[max(0, int(y0 * step) - pad):int(y1 * step) + pad, max(0, int(x0 * step) - pad):int(x1 * step) + pad] = True
        painted = pr.scene(picture, SCENES[name], seed=seed, region=region)
        small = Image.fromarray((painted * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.LANCZOS)
        cell = SIZE // NODES
        tile = small.crop((x0 * cell - PAD, y0 * cell - PAD, x1 * cell + PAD, y1 * cell + PAD))
        tiles.append(tile)
        pieces.append((key, (x0, y0, x1, y1), [m for m in made_of.split(",") if m]))
    # A sheet: the faces side by side, the eyes in rows beneath
    tall = [i for i, t in enumerate(tiles) if t.height > 110]
    low = [i for i in range(len(tiles)) if i not in tall]
    place, x = {}, 0
    for i in tall:
        place[i] = (x, 0)
        x += tiles[i].width
    width = max(x, max(tiles[i].width for i in low))
    top = max((tiles[i].height for i in tall), default=0)
    x = 0
    for i in low:
        if x + tiles[i].width > width:
            x, top = 0, top + tiles[i].height
        place[i] = (x, top)
        x += tiles[i].width
    sheet = Image.new("RGB", (width, top + tiles[low[-1]].height), (90, 70, 50))
    for i, t in enumerate(tiles):
        sheet.paste(t, place[i])
    sheet.save(os.path.join(assets, "LeaderAnim", name + ".jpg"), quality=quality, optimize=True)

    out = [b"ULA1", struct.pack(">HBBHH", SIZE, NODES, COARSE, *sheet.size), struct.pack(">B", len(flows))]
    for key, flow in flows.items():
        wide = key in ("yaw", "pitch", "roll", "breath")
        net = _sample(flow, COARSE if wide else NODES, SIZE)
        if wide:
            x0, y0, x1, y1 = 0, 0, COARSE, COARSE
        else:   # Only the part that moves
            ys, xs = np.nonzero(np.abs(net).max(-1) > .04)
            x0, y0, x1, y1 = (xs.min(), ys.min(), xs.max(), ys.max()) if len(xs) else (0, 0, 0, 0)
            net = net[y0:y1 + 1, x0:x1 + 1]
        most = max(float(np.abs(net).max()), 1e-3)
        out += [_text(key), struct.pack(">BBBBBf", int(wide), x0, y0, x1 - x0 + 1, y1 - y0 + 1, most / 127),
                np.round(net / most * 127).astype(np.int8).tobytes()]
    out.append(struct.pack(">B", len(pieces)))
    for i, (key, (x0, y0, x1, y1), made_of) in enumerate(pieces):
        out += [_text(key), struct.pack(">BBBBHHB", x0, y0, x1 - x0 + 1, y1 - y0 + 1, place[i][0] + PAD, place[i][1] + PAD, len(made_of))]
        out += [_text(m) for m in made_of]
    with open(os.path.join(assets, "LeaderAnim", name + ".anim"), "wb") as f:
        f.write(b"".join(out))
    return sheet.size


def read(path):
    """The motion file as the game reads it: (size, nodes, coarse, sheet size, {field: net of all nodes [nodes + 1, nodes + 1, 2]}, [pieces])"""
    from scipy.ndimage import zoom
    d = open(path, "rb").read()
    assert d[:4] == b"ULA1"
    size, nodes, coarse, sw, sh = struct.unpack_from(">HBBHH", d, 4)
    at = 12

    def text():
        nonlocal at
        n = d[at]
        at += 1 + n
        return d[at - n:at].decode()
    fields = {}
    count = d[at]
    at += 1
    for _ in range(count):
        key = text()
        wide, x0, y0, w, h, scale = struct.unpack_from(">BBBBBf", d, at)
        at += 9
        net = np.frombuffer(d, np.int8, w * h * 2, at).reshape(h, w, 2) * scale
        at += w * h * 2
        if wide:   # Spread over the fine net
            k = np.linspace(0, coarse, nodes + 1)
            from scipy.ndimage import map_coordinates
            yy, xx = np.meshgrid(k, k, indexing="ij")
            full = np.stack([map_coordinates(net[..., i], [yy, xx], order=1) for i in range(2)], -1)
        else:
            full = np.zeros((nodes + 1, nodes + 1, 2))
            full[y0:y0 + h, x0:x0 + w] = net
        fields[key] = full
    pieces = []
    count = d[at]
    at += 1
    for _ in range(count):
        key = text()
        x0, y0, w, h, sx, sy, n = struct.unpack_from(">BBBBHHB", d, at)
        at += 9
        pieces.append((key, (x0, y0, w, h), (sx, sy), [text() for _ in range(n)]))
    assert at == len(d)
    return size, nodes, coarse, (sw, sh), fields, pieces


def preview(assets, name, weights, shown=None):
    """What the game should show for these weights of the fields. `shown`: {piece: opacity}; by default the pieces of the moods and the blink.
    For checking the files and the game against each other: the same arithmetic in a few lines"""
    from PIL import Image
    size, nodes, coarse, sheet_size, fields, pieces = read(os.path.join(assets, "LeaderAnim", name + ".anim"))
    base = Image.open(os.path.join(assets, "LeaderIcons", name + ".jpg")).convert("RGB")
    sheet = Image.open(os.path.join(assets, "LeaderAnim", name + ".jpg")).convert("RGB")
    cell = size // nodes
    moved = sum(w * fields[k] for k, w in weights.items() if k in fields)
    if shown is None:
        mood = max((k for k in weights if k in MOODS), key=lambda k: weights[k], default=None)
        shown = {k: weights[k] for k in MOODS if weights.get(k)}
        if weights.get("blink"):
            shown[mood + "-blink" if mood and weights[mood] > .5 else "blink"] = weights["blink"]
    rest = np.stack(np.meshgrid(np.arange(nodes + 1) * cell, np.arange(nodes + 1) * cell), -1).astype(float)   # [y, x] -> (x, y)

    def warp(image, source):
        """`source`[node y, node x] = where in `image` the picture's point at that node comes from"""
        mesh = []
        for j in range(nodes):
            for i in range(nodes):
                q = [source[j, i], source[j + 1, i], source[j + 1, i + 1], source[j, i + 1]]
                mesh.append(((i * cell, j * cell, (i + 1) * cell, (j + 1) * cell), tuple(float(v) for p in q for v in p)))
        return image.transform((size, size), Image.MESH, mesh, Image.BILINEAR)
    out = np.asarray(warp(base, rest - moved), float)
    for key, (x0, y0, w, h), (sx, sy), made_of in pieces:
        if not shown.get(key):
            continue
        own = sum(fields[k] for k in made_of) if made_of else 0
        source = rest - moved + own - (x0 * cell, y0 * cell) + (sx, sy)
        layer = np.asarray(warp(sheet, source), float)
        feather = np.zeros((nodes + 1, nodes + 1))
        edge = np.minimum.outer(np.minimum(np.arange(h), np.arange(h)[::-1]), np.minimum(np.arange(w), np.arange(w)[::-1]))
        feather[y0:y0 + h, x0:x0 + w] = np.clip(edge / 3., 0, 1)
        alpha = np.asarray(Image.fromarray((feather * 255).astype(np.uint8)).resize((size + cell, size + cell), Image.BILINEAR), float)[cell // 2:cell // 2 + size, cell // 2:cell // 2 + size] / 255
        alpha = (alpha * shown[key])[..., None]
        out = out * (1 - alpha) + layer * alpha
    return Image.fromarray(out.round().astype(np.uint8))


def _present(job):
    renders, name, assets, stills = job
    return present(renders, name, assets, stills=stills)


def main():
    import argparse
    a = argparse.ArgumentParser()
    a.add_argument("what", choices=("render", "present", "preview"))
    a.add_argument("names", nargs="*")
    a.add_argument("--out", default="portraits-out")
    a.add_argument("--assets", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "android", "assets", "ExtraImages"))
    a.add_argument("--draft", action="store_true")
    a.add_argument("--stills", action="store_true", help="only the picture, no pieces")
    a.add_argument("--only", default="", help="render: just these moods again, comma separated, into the renders that are there")
    o = a.parse_args()
    if o.what == "preview":   # preview NAME out.jpg [field=weight,... ]...   one picture for each set of weights, side by side
        from PIL import Image
        frames = [preview(o.assets, o.names[0], {k: float(v) for k, v in (q.split("=") for q in s.split(",") if q)}) for s in o.names[2:] or [""]]
        strip = Image.new("RGB", (SIZE * len(frames), SIZE))
        for i, f in enumerate(frames):
            strip.paste(f, (SIZE * i, 0))
        strip.save(o.names[1], quality=92)
        return
    from build import sitters
    names = o.names or [n for n in sitters()]
    os.makedirs(o.out, exist_ok=True)
    if o.what == "render":
        for name in names:
            render(name, o.out, o.draft, o.stills, tuple(m for m in o.only.split(",") if m))
        return
    for folder in ("LeaderIcons", "LeaderFaces"):
        os.makedirs(os.path.join(o.assets, folder), exist_ok=True)
    names = [n for n in names if os.path.exists(os.path.join(o.out, n + ".png"))]
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(min(len(names), os.cpu_count() or 1) or 1) as pool:
        for name, size in zip(names, pool.map(_present, [(o.out, n, o.assets, o.stills) for n in names])):
            print(name, size, flush=True)


if __name__ == "__main__":
    main()

"""The person: MakeHuman's CC0 base mesh shaped by its CC0 targets, as numpy arrays.

Units are decimetres. x is the sitter's left, y up, z the way they face; the point between the eyes is the origin.
"""
import os
import numpy as np

DATA = os.path.join(os.environ.get("MAKEHUMAN", "makehuman"), "makehuman", "data")
_cache = {}


def _base():
    if "base" not in _cache:
        verts, faces, groups, group = [], [], {}, None
        with open(os.path.join(DATA, "3dobjs", "base.obj")) as f:
            for line in f:
                if line.startswith("v "):
                    verts.append([float(q) for q in line.split()[1:4]])
                elif line.startswith("g "):
                    group = line.split()[1]
                elif line.startswith("f "):
                    face = [int(t.split("/")[0]) - 1 for t in line.split()[1:]]
                    groups.setdefault(group, set()).update(face)
                    if group == "body":
                        faces.append(face)
        _cache["base"] = np.array(verts), faces, {k: np.array(sorted(v)) for k, v in groups.items()}
    return _cache["base"]


def target(name):
    """Offsets of all vertices. `name` is a path under data/targets"""
    if name not in _cache:
        out = np.zeros_like(_base()[0])
        with open(os.path.join(DATA, "targets", name + ".target")) as f:
            for line in f:
                if line.strip() and line[0] not in "#\"":
                    a = line.split()
                    out[int(a[0])] = [float(q) for q in a[1:4]]
        _cache[name] = out
    return _cache[name]


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _magnitude(*names):
    m = sum(np.linalg.norm(target(n), axis=1) for n in names)
    return m / m.max()


# Short names for the pairs of opposite targets: the sign of the weight picks one
def _pair(name, weight):
    """`nose-hump` with +.5 is nose/nose-hump-incr at .5. Names of eyes, ears and cheeks apply to both sides."""
    folder = {"nose": "nose", "mouth": "mouth", "chin": "chin", "cheek": "cheek", "eye": "eyes", "ear": "ears", "head": "head",
              "forehead": "forehead", "eyebrows": "eyebrows", "neck": "neck"}[name.split("-")[0]]
    ends = [("incr", "decr"), ("up", "down"), ("out", "in"), ("forward", "backward"), ("convex", "concave"), ("compress", "uncompress")]
    for prefix in ("", "l-"):
        for plus, minus in ends:
            path = f"{folder}/{prefix}{name}-{plus if weight >= 0 else minus}"
            if os.path.exists(os.path.join(DATA, "targets", path + ".target")):
                return [path] if not prefix else [path, path.replace("/l-", "/r-")]
        path = f"{folder}/{prefix}{name}"
        if os.path.exists(os.path.join(DATA, "targets", path + ".target")):
            return [path] if not prefix else [path, path.replace("/l-", "/r-")]
    raise KeyError(name)


def fitted(name):
    """Weights of targets found by likeness.py for this sitter"""
    import json
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fits.json")
    if isinstance(name, dict):
        return name
    if isinstance(name, tuple):   # ("Name", strength): a fit taken part of the way, where the whole of it overshoots
        return {k: v * name[1] for k, v in fitted(name[0]).items()}
    if not name or not os.path.exists(path):
        return {}
    with open(path) as f:
        return json.load(f).get(name, {})


LID_UNITS = {"opened-up": .18, "slit": -.40, "closure": -1.}   # MakeHuman's units for the lids, as a share of the opening


class Head:
    """`ancestry` is a dict of weights over caucasian/asian/african, `age` in years, `weight` and `muscle` 0..1 with .5 average.

    `lids`: where the edges of the upper and lower lid lie when the eye is at rest, in radii of the iris above and below the middle of the eye.
    (.40, .90) hides the top of the iris and lets the lower lid touch it, as in most faces at rest; less for heavy lids. Left out, they sink a little with age.
    MakeHuman's own lids hide half the eye.
    """

    def __init__(self, sex="male", age=45, ancestry=None, weight=.5, muscle=.5, shape=None, expression=None, neck_turn=0., lids=None, fit=None):
        base, self.faces, groups = _base()
        self.groups = groups
        v = base.copy()
        old = float(np.clip((age - 25) / 55, 0, 1))
        ages = [("young", 1 - old), ("old", old)]

        def blend(value, low, high):
            return [(low, max(0, 1 - 2 * value)), ("average", 1 - abs(2 * value - 1)), (high, max(0, 2 * value - 1))]
        ancestry = ancestry or {"caucasian": 1}
        for a, wa in ages:
            for race, wr in ancestry.items():
                if wa * wr:
                    v += wa * wr * target(f"macrodetails/{race}-{sex}-{a}")
            for m, wm in blend(muscle, "min", "max"):
                for w, ww in blend(weight, "min", "max"):
                    if wa * wm * ww:
                        v += wa * wm * ww * target(f"macrodetails/universal-{sex}-{a}-{m}muscle-{w}weight")
        for name, w in (shape or {}).items():
            for path in _pair(name, w):
                v += abs(w) * target(path)
        for path, w in fitted(fit).items():   # Bones measured from pictures of the person: likeness.py
            v += w * (target(path) + (target(path.replace("/l-", "/r-")) if "/l-" in path else 0))
        self.race = max(ancestry, key=ancestry.get)
        self.shaped, self.lids, self.said = v, lids or (.42 - .10 * old, .90), dict(expression or {})
        self._lid = None

        v = self.pose()
        self.v = v

        self.lashes = self.lashes_of(v)

        # Soft masks, one value per vertex
        self.masks = {
            "lips": smooth(.18, .6, np.maximum(_magnitude("mouth/mouth-upperlip-volume-incr"), _magnitude("mouth/mouth-lowerlip-volume-incr"))),
            "nose": smooth(.1, .7, _magnitude("nose/nose-volume-incr")),
            "cheeks": smooth(.1, .9, _magnitude("cheek/l-cheek-bones-incr", "cheek/r-cheek-bones-incr")),
            "ears": smooth(.05, .2, _magnitude("ears/l-ear-wing-incr", "ears/r-ear-wing-incr")),
            "bags": smooth(.1, .8, _magnitude("eyes/l-eye-bag-incr", "eyes/r-eye-bag-incr")),
            "chin": smooth(.1, .8, _magnitude("chin/chin-prominent-incr")),
        }
        on_body = np.zeros(len(v), bool)
        on_body[groups["body"]] = True
        self.crown = v[np.where(on_body)[0][v[on_body, 1].argmax()]]
        head = on_body & (v[:, 1] > .1)
        self.centre = np.array([0, .25, (v[head, 2].max() + v[head, 2].min()) / 2])
        self.body = on_body

    def lashes_of(self, v):
        return [v[self.groups[f"helper-{s}-eyelashes-{i}"]] for s in "lr" for i in (1, 2)]

    def pose(self, units=None, open=1.):
        """All vertices with the sitter's own expression plus `units`, and the eyes `open`: 0 shut, 1 as at rest, more for a stare"""
        said = dict(self.said)
        for name, w in (units or {}).items():
            said[name] = said.get(name, 0) + w
        v = self.shaped.copy()
        for name, w in said.items():
            lid = [k for k in LID_UNITS if name.startswith("eye-") and name.endswith(k)]
            if lid:   # Both eyes together: half from each
                open += .5 * w * LID_UNITS[lid[0]]
            elif w:
                v += w * target(f"expression/units/{self.race}/{name}")
        g = self.groups
        v -= (v[g["helper-l-eye"]].mean(0) + v[g["helper-r-eye"]].mean(0)) / 2
        if self._lid is None:   # Measured once, on the face at rest
            self._measure(v)
        v = self._open(v, max(open, 0.))
        self._uneven(v)
        self._lower_arms(v)
        return v

    def _measure(self, v):
        g = self.groups
        on_body = np.zeros(len(v), bool)
        on_body[g["body"]] = True
        lips = smooth(.18, .6, np.maximum(_magnitude("mouth/mouth-upperlip-volume-incr"), _magnitude("mouth/mouth-lowerlip-volume-incr"))) > .5
        nose = np.where(smooth(.1, .7, _magnitude("nose/nose-volume-incr")) > .3)[0]
        self.nose = v[nose[v[nose, 2].argmax()]].copy()
        self.mouth = v[lips].mean(0)
        self.mouth_half = np.abs(v[lips, 0]).max()
        chin = np.where(smooth(.1, .8, _magnitude("chin/chin-prominent-incr")) > .5)[0]
        self.chin = v[chin[v[chin, 1].argmin()]].copy()
        self.joints = joints = {k[6:]: v[q].mean(0) for k, q in g.items() if k.startswith("joint-")}
        self._shoulders = [joints["l-shoulder"], joints["r-shoulder"]]
        self.eyes = [v[g["helper-l-eye"]].mean(0), v[g["helper-r-eye"]].mean(0)]
        self.eye_radius = np.ptp(v[g["helper-l-eye"]], axis=0)[1] / 2
        # The lids: every point near an eye turns about the eye's axis with the edge of its lid
        self._lid = []
        skin = np.concatenate([g["body"]] + [g[f"helper-{s}-eyelashes-{i}"] for s in "lr" for i in (1, 2)])
        for s in "lr":
            eye = v[g[f"helper-{s}-eye"]]
            c, r = eye.mean(0), np.ptp(eye, axis=0)[1] / 2
            edges = []
            for i in (1, 2):
                lash = v[g[f"helper-{s}-eyelashes-{i}"]]
                root = lash[lash[:, 2] < np.quantile(lash[:, 2], .5)]
                root = root[np.argsort(root[:, 0])]
                edges.append((root[:, 0], np.arctan2(root[:, 1] - c[1], root[:, 2] - c[2]), np.hypot(root[:, 1] - c[1], root[:, 2] - c[2])))
            x0, x1 = min(e[0].min() for e in edges), max(e[0].max() for e in edges)
            p = v[skin]
            near = (p[:, 0] > x0 - .01) & (p[:, 0] < x1 + .01) & (np.linalg.norm(p - c, axis=1) < .34) & (p[:, 2] > c[2] - .02)
            index = skin[near]
            p = p[near]
            x = p[:, 0]
            angle = np.arctan2(p[:, 1] - c[1], p[:, 2] - c[2])
            low, high = (np.interp(x, e[0], e[1]) for e in edges)
            # The lids stay joined at the corners
            t = np.clip((x - x0) / (x1 - x0), 0, 1)
            across = np.sin(np.pi * t) ** .55
            iris = .49 * r
            mid = int(np.argmin(np.abs(edges[1][0] - c[0])))
            reach = float(np.median(edges[1][2]))
            want_high = np.arcsin(np.clip(self.lids[0] * iris / reach, -1, 1))
            want_low = -np.arcsin(np.clip(self.lids[1] * iris / reach, -1, 1))
            rest_high = high + (want_high - edges[1][1][mid]) * across
            rest_low = low + (want_low - np.interp(c[0], edges[0][0], edges[0][1])) * across
            upper = angle >= (low + high) / 2
            share = np.where(upper, 1 - smooth(0, .62, angle - high), 1 - smooth(0, .45, low - angle))
            self._lid.append((index, c, upper, share, high, low, rest_high, rest_low))

    def _open(self, v, open):
        v = v.copy()
        for index, c, upper, share, high, low, rest_high, rest_low in self._lid:
            shut = rest_low + .14 * (rest_high - rest_low)   # Where they meet: the upper lid does most of the way
            new_high = shut + open * (rest_high - shut)
            new_low = rest_low + (1 - min(open, 1.)) * (shut - rest_low)
            turn = np.where(upper, new_high - high, new_low - low) * share
            y, z = v[index, 1] - c[1], v[index, 2] - c[2]
            v[index, 1] = c[1] + y * np.cos(turn) + z * np.sin(turn)
            v[index, 2] = c[2] - y * np.sin(turn) + z * np.cos(turn)
        return v

    def _uneven(self, v, amount=1.):
        """No face is the same on both sides: mouth, brows and nose lean a little"""
        x, y = v[:, 0].copy(), v[:, 1].copy()
        near = smooth(-1.1, -.9, y) * np.tanh(x * 4) * smooth(-.6, 0, v[:, 2])
        v[:, 1] += amount * near * (-.012 * np.exp(-((y - self.mouth[1]) / .16) ** 2) - .012 * np.exp(-((y - .16) / .12) ** 2))
        v[:, 0] += amount * .012 * np.exp(-((y - self.nose[1]) / .25) ** 2) * np.exp(-(x / .25) ** 2)

    def _lower_arms(self, v, angle=33.):
        """The base stands with its arms out"""
        for side, pivot in zip((1, -1), self._shoulders):
            x = (v[:, 0] - pivot[0]) * side
            share = smooth(-.35, .5, x) * smooth(pivot[1] - 9, pivot[1] - 8, v[:, 1])
            a = -np.radians(angle) * share * side
            dx, dy = v[:, 0] - pivot[0], v[:, 1] - pivot[1]
            v[:, 0] = pivot[0] + dx * np.cos(a) - dy * np.sin(a)
            v[:, 1] = pivot[1] + dx * np.sin(a) + dy * np.cos(a)

    def part(self, keep):
        """Vertices, faces and masks of the faces whose corners all satisfy `keep`"""
        faces = [f for f in self.faces if all(keep[i] for i in f)]
        used = np.unique([i for f in faces for i in f])
        new = {int(old): i for i, old in enumerate(used)}
        return self.v[used], [[new[i] for i in f] for f in faces], used

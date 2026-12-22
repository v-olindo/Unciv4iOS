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


class Head:
    """`ancestry` is a dict of weights over caucasian/asian/african, `age` in years, `weight` and `muscle` 0..1 with .5 average"""

    def __init__(self, sex="male", age=45, ancestry=None, weight=.5, muscle=.5, shape=None, expression=None, neck_turn=0.):
        base, self.faces, groups = _base()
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
        race = max(ancestry, key=ancestry.get)
        for name, w in (expression or {}).items():
            v += w * target(f"expression/units/{race}/{name}")

        def middle(group):
            return v[groups[group]].mean(0)
        eyes = middle("helper-l-eye"), middle("helper-r-eye")
        origin = (eyes[0] + eyes[1]) / 2
        v -= origin
        self.v = v
        self.eyes = [q - origin for q in eyes]
        self.eye_radius = np.ptp(v[groups["helper-l-eye"]], axis=0)[1] / 2
        self.joints = {k[6:]: v[g].mean(0) for k, g in groups.items() if k.startswith("joint-")}
        self.lashes = [v[groups[f"helper-{s}-eyelashes-{i}"]] for s in "lr" for i in (1, 2)]

        # Soft masks, one value per vertex
        self.masks = {
            "lips": smooth(.18, .6, np.maximum(_magnitude("mouth/mouth-upperlip-volume-incr"), _magnitude("mouth/mouth-lowerlip-volume-incr"))),
            "nose": smooth(.1, .7, _magnitude("nose/nose-volume-incr")),
            "cheeks": smooth(.1, .9, _magnitude("cheek/l-cheek-bones-incr", "cheek/r-cheek-bones-incr")),
            "ears": smooth(.1, .3, _magnitude("ears/l-ear-scale-incr", "ears/r-ear-scale-incr")),
            "bags": smooth(.1, .8, _magnitude("eyes/l-eye-bag-incr", "eyes/r-eye-bag-incr")),
            "chin": smooth(.1, .8, _magnitude("chin/chin-prominent-incr")),
        }
        on_body = np.zeros(len(v), bool)
        on_body[groups["body"]] = True
        lips = self.masks["lips"] > .5
        nose = np.where(self.masks["nose"] > .3)[0]
        self.nose = v[nose[v[nose, 2].argmax()]]
        self.mouth = v[lips].mean(0)
        self.mouth_half = np.abs(v[lips, 0]).max()
        chin = np.where(self.masks["chin"] > .5)[0]
        self.chin = v[chin[v[chin, 1].argmin()]]
        self.crown = v[np.where(on_body)[0][v[on_body, 1].argmax()]]
        head = on_body & (v[:, 1] > .1)
        self.centre = np.array([0, .25, (v[head, 2].max() + v[head, 2].min()) / 2])
        self._uneven()
        self._lower_arms()
        self.body = on_body

    def _uneven(self, amount=1.):
        """No face is the same on both sides: mouth, brows and nose lean a little"""
        x, y = self.v[:, 0], self.v[:, 1]
        near = smooth(-1.1, -.9, y) * np.tanh(x * 4) * smooth(-.6, 0, self.v[:, 2])
        self.v[:, 1] += amount * near * (-.012 * np.exp(-((y - self.mouth[1]) / .16) ** 2) - .012 * np.exp(-((y - .16) / .12) ** 2))
        self.v[:, 0] += amount * .012 * np.exp(-((y - self.nose[1]) / .25) ** 2) * np.exp(-(x / .25) ** 2)

    def _lower_arms(self, angle=33.):
        """The base stands with its arms out"""
        for side in (1, -1):
            pivot = self.joints[("l" if side > 0 else "r") + "-shoulder"]
            x = (self.v[:, 0] - pivot[0]) * side
            share = smooth(-.35, .5, x) * smooth(pivot[1] - 9, pivot[1] - 8, self.v[:, 1])
            a = -np.radians(angle) * share * side
            dx, dy = self.v[:, 0] - pivot[0], self.v[:, 1] - pivot[1]
            self.v[:, 0] = pivot[0] + dx * np.cos(a) - dy * np.sin(a)
            self.v[:, 1] = pivot[1] + dx * np.sin(a) + dy * np.cos(a)

    def part(self, keep):
        """Vertices, faces and masks of the faces whose corners all satisfy `keep`"""
        faces = [f for f in self.faces if all(keep[i] for i in f)]
        used = np.unique([i for f in faces for i in f])
        new = {int(old): i for i, old in enumerate(used)}
        return self.v[used], [[new[i] for i in f] for f in faces], used

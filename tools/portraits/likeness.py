#!/usr/bin/env python3
"""Measures a sitter's face against pictures of the person, and fits the bones to them.

A face detector (MediaPipe Face Landmarker, 478 points) is run on the reference pictures and on a render of our bare head. Where its points
lie on our head is found once; after that the points are a linear function of MakeHuman's shape targets, so the targets that bring the
proportions of our head to those of the pictures can be solved for. Only proportions are measured: nothing of a picture enters the game.

    python likeness.py fit "George Washington" ref1.jpg ref2.jpg ...   # writes the weights into fits.json, prints the distance before and after
    python likeness.py check "George Washington" ref1.jpg ...          # only measures: renders the bare head in the pose of each picture

Needs `pip install mediapipe` and face_landmarker.task from Google's model page; its path in the variable FACE_LANDMARKER.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
FITS = os.path.join(HERE, "fits.json")

OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
INNER_LIPS = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191]
LIDS = [7, 163, 144, 145, 153, 154, 155, 173, 157, 158, 159, 160, 161, 246, 382, 381, 380, 374, 373, 390, 249, 466, 388, 387, 386, 385, 384, 398]
BROWS = [70, 63, 105, 66, 107, 55, 65, 52, 53, 46, 300, 293, 334, 296, 336, 285, 295, 282, 283, 276]
EYES = [33, 263]    # Outer corners: the measure of a face


def importance():
    """What a point says about bones rather than about the expression of the moment"""
    w = np.ones(478)
    w[OVAL] = .4
    w[INNER_LIPS] = .15
    w[LIDS] = .15
    w[BROWS] = .3
    w[468:] = 0
    return w


_detector = None


def detect(picture):
    """478 points [x, y, depth] in pixels, or None. `picture` is a file or an RGB array"""
    global _detector
    import mediapipe as mp
    from mediapipe.tasks import python as tasks
    from mediapipe.tasks.python import vision
    from PIL import Image
    if _detector is None:
        options = vision.FaceLandmarkerOptions(base_options=tasks.BaseOptions(model_asset_path=os.environ["FACE_LANDMARKER"]), num_faces=1, min_face_detection_confidence=.3)
        _detector = vision.FaceLandmarker.create_from_options(options)
    image = Image.open(picture).convert("RGB") if isinstance(picture, str) else Image.fromarray(picture)
    # A face that fills little of a large painting is found more surely in parts of it
    w, h = image.size
    views = [(0, 0, w, h)] + [(w * i // 4, h * j // 4, w * (i + 2) // 4, h * (j + 2) // 4) for j in range(3) for i in range(3)]
    for box in views:
        a = np.ascontiguousarray(np.asarray(image.crop(box)))
        found = _detector.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=a)).face_landmarks
        if found:
            p = np.array([[q.x * a.shape[1] + box[0], q.y * a.shape[0] + box[1], q.z * a.shape[1]] for q in found[0]])
            if np.ptp(p[:, 0]) > 60:
                return p
    return None


def person(name):
    """The arguments a sitter gives to its Bust, without building anything"""
    from build import sitters
    from bust import Bust

    class Caught(Exception):
        pass

    def catch(self, **kw):
        raise Caught(kw)
    make, view = sitters()[name]
    real, Bust.__init__ = Bust.__init__, catch
    try:
        make()
    except Caught as e:
        return e.args[0], view
    finally:
        Bust.__init__ = real


FACE = ("skin", "lips", "flush", "eyes", "gaze", "wrinkles", "stubble", "stubble_colour", "lashes", "weather", "kohl", "rouge")


def bare(kw, turn, size=640, path="/tmp/likeness.png", elevation=3.):
    """Renders the head without hair or clothes. Returns the picture, and where each pixel is in space"""
    import studio as st
    from anim import Rig
    from bust import Bust
    st.reset()
    b = Bust(**{k: v for k, v in kw.items() if k not in ("scalp", "paint", "under", "mood")})
    b.brows("#4a3a2c")
    rig = Rig(b)
    rig.shoot(dict(turn=turn, centre=(0, -.25, -.3), height=3.0), size, elevation)
    where, there = rig.where(path + ".exr")
    os.remove(path + ".exr")
    rig.render(path, 12)
    from PIL import Image
    image = Image.open(path).convert("RGBA")
    ground = Image.new("RGBA", image.size, (112, 104, 96, 255))
    ground.alpha_composite(image)
    return np.asarray(ground.convert("RGB")), where, there, b, rig


def anchors(cache=os.path.join(os.environ.get("LIKENESS_CACHE", "/tmp"), "likeness-anchors.npz")):
    """Where the detector's points lie on MakeHuman's mesh: for each, three vertices and their shares. Found once on an average head"""
    if os.path.exists(cache):
        d = np.load(cache)
        return d["index"], d["share"]
    from scipy.spatial import cKDTree
    spots = []
    for kw in (dict(sex="male", age=40), dict(sex="female", age=35), dict(sex="male", age=60, ancestry={"asian": 1}), dict(sex="male", age=45, ancestry={"african": 1})):
        image, where, there, b, _ = bare(dict(kw, skin="#d2a17e", wrinkles=.2), 0.)
        p = detect(image)
        if p is None:
            continue
        xy = np.clip(p[:, :2].round().astype(int), 0, len(image) - 1)
        on = there[xy[:, 1], xy[:, 0]]
        v = b.head.v
        tree = cKDTree(v[b.head.groups["body"]])
        d, i = tree.query(where[xy[:, 1], xy[:, 0]], k=3)
        spots.append((b.head.groups["body"][i], 1 / (d + .004), on))
    # Each head gives an answer; they agree, so take the first that saw the point
    index = np.zeros((478, 3), int)
    share = np.zeros((478, 3))
    for i, s, on in reversed(spots):
        index[on], share[on] = i[on], s[on]
    share /= np.maximum(share.sum(1, keepdims=True), 1e-9)
    np.savez(cache, index=index, share=share)
    return index, share


def variables():
    """The targets that shape the bones of a face: name to offsets of all vertices. Left and right go together.
    Targets that move things towards or away from the viewer are left out: a picture cannot tell"""
    from head import DATA, target
    out = {}
    for folder in ("head", "forehead", "eyebrows", "eyes", "nose", "mouth", "chin", "cheek"):
        for f in sorted(os.listdir(os.path.join(DATA, "targets", folder))):
            if not f.endswith(".target") or f.startswith("r-") or any(q in f for q in FLESH):
                continue
            name = f"{folder}/{f[:-7]}"
            offsets = target(name) + (target(name.replace("/l-", "/r-")) if "/l-" in name else 0)
            size = (offsets ** 2).sum(0)
            sideways = "/l-" not in name and name.endswith(("-trans-in", "-trans-out"))   # Would push the nose to one side: that is the pose, not the person
            if size[2] < .6 * size.sum() and not sideways:
                out[name] = offsets
    return out


# How fleshy a face is cannot be measured this way: the detector draws the jaw along the bone, and takes fat off every full face. Set by eye
FLESH = ("head-age", "head-fat", "chin-triangle", "cheek-volume", "chin-jaw-drop", "cheek-inner")
OPPOSITES = [("-incr", "-decr"), ("-up", "-down"), ("-out", "-in"), ("-convex", "-concave"), ("-compress", "-uncompress")]


def _cancel(names, x):
    """A target and its opposite at once are a detour"""
    where = {n: i for i, n in enumerate(names)}
    for i, n in enumerate(names):
        for a, b in OPPOSITES:
            if n.endswith(a) and n[:-len(a)] + b in where:
                j = where[n[:-len(a)] + b]
                both = min(x[i], x[j])
                x[i], x[j] = x[i] - both, x[j] - both
    return x


def _pose(model, seen, weight):
    """Scale, turn and shift that lay the points of our head [n, 3] on those of a picture [n, 2]: as if seen from far away"""
    from scipy.optimize import least_squares
    from scipy.spatial.transform import Rotation
    w = np.sqrt(weight)[:, None]
    centre = (model * weight[:, None]).sum(0) / weight.sum()

    def lay(q):
        r = Rotation.from_rotvec(q[:3]).as_matrix()
        return ((model - centre) @ r.T)[:, :2] * q[3] * (1, -1) + q[4:6]

    best = None
    for yaw in (-.6, -.3, 0, .3, .6):
        scale = np.ptp(seen[:, 1]) / np.ptp(model[:, 1])
        start = np.concatenate([Rotation.from_euler("y", yaw).as_rotvec(), [scale], (seen * weight[:, None]).sum(0) / weight.sum()])
        fit = least_squares(lambda q: ((lay(q) - seen) * w).ravel(), start)
        if best is None or fit.cost < best.cost:
            best = fit
    q = best.x
    r = Rotation.from_rotvec(q[:3]).as_matrix()
    return lay, q, r, centre


def distance(model, seen, weight):
    """How far the points are from the picture's when laid on them as well as can be, in hundredths of the distance between the outer corners of the eyes"""
    lay, q, _, _ = _pose(model, seen, weight)
    eyes = np.linalg.norm(seen[EYES[0]] - seen[EYES[1]])
    return 100 * np.sqrt((((lay(q) - seen) ** 2).sum(1) * weight).sum() / weight.sum()) / eyes, q


def _lay(theirs, ours, w):
    """Their points turned, scaled and shifted in the plane onto ours"""
    ca, cb = (theirs * w[:, None]).sum(0) / w.sum(), (ours * w[:, None]).sum(0) / w.sum()
    a, b = theirs - ca, ours - cb
    u, s, vt = np.linalg.svd((a * w[:, None]).T @ b)
    return a @ (u @ vt) * (s.sum() / ((a ** 2).sum(1) * w).sum()) + cb


def _apart(laid, ours, w):
    eyes = np.linalg.norm(ours[EYES[0]] - ours[EYES[1]])
    return 100 * np.sqrt((((laid - ours) ** 2).sum(1) * w).sum() / w.sum()) / eyes


def fit(name, pictures, strength=.006, most=1., rounds=3, gain=1.):
    """Render our head as each picture shows the person, let the detector look at both, and move the bones by what it sees apart. A few rounds"""
    from scipy.spatial.transform import Rotation
    from head import Head
    kw, view = person(name)
    kw = dict(kw)
    kw.pop("fit", None)
    index, share = anchors()
    weight = importance() * (share.sum(1) > 0)
    seen = {p: detect(p) for p in pictures}
    for p in pictures:
        if seen[p] is None:
            print("no face found in", p)
    seen = {p: s[:, :2] for p, s in seen.items() if s is not None}
    h = Head(**{k: v for k, v in kw.items() if k in ("sex", "age", "ancestry", "weight", "muscle", "shape", "expression", "lids")})
    points = lambda v: (v[index] * share[..., None]).sum(1)
    turn, tilt = {}, {}
    for p, s_ in seen.items():   # From where the picture looks at the person: to the side, and from above or below
        yaw, pitch, _ = np.degrees(Rotation.from_rotvec(distance(points(h.v), s_, weight)[1][:3]).as_euler("yxz"))
        turn[p] = -yaw
        if abs(pitch) < 6:
            tilt[p] = 3.
        else:   # Which way is up in the detector's eyes is found by trying
            tried = {}
            for e in (pitch, -pitch):
                ours = detect(bare(kw, turn[p], elevation=float(np.clip(e, -40, 40)))[0])
                tried[e] = 99 if ours is None else _apart(_lay(s_, ours[:, :2], weight), ours[:, :2], weight)
            tilt[p] = float(np.clip(min(tried, key=tried.get), -40, 40))
        print(f"{os.path.basename(p)}: seen from {turn[p]:.0f} degrees to the side, {tilt[p]:.0f} up", flush=True)
    names, offsets = zip(*variables().items())
    basis = np.stack([points(o) for o in offsets])      # [targets, 478, 3]
    x = np.zeros(len(names))
    limit = np.array([.5 if n.startswith("eyebrows/") else most for n in names])   # Brows are faint in many pictures, and move with the mood
    history = []
    for round_ in range(rounds + 1):
        rows, wanted, apart = [], [], []
        for p, s in seen.items():
            image, _, _, b, rig = bare(dict(kw, fit=dict(zip(names, x))), turn[p], elevation=tilt[p])
            ours = detect(image)
            if ours is None:
                print("no face found in our render for", p)
                continue
            ours = ours[:, :2]
            laid = _lay(s, ours, weight)
            apart.append(_apart(laid, ours, weight))
            at = points(b.head.v)
            flat = rig.project(at[None] + basis) - rig.project(at)[None]        # [targets, 478, 2]: what each target does in this picture
            eyes = np.linalg.norm(ours[EYES[0]] - ours[EYES[1]])
            a = (flat * np.sqrt(weight)[None, :, None]).reshape(len(names), -1).T / eyes
            rows.append(a)
            wanted.append(((laid - ours) * np.sqrt(weight)[:, None]).ravel() / eyes * gain + a @ x)
        history.append((np.round(apart, 2).tolist(), x.copy()))
        print(f"round {round_}: apart {np.round(apart, 2)}, mean {np.mean(apart):.2f}", flush=True)
        if round_ == rounds:
            break
        a, b_ = np.concatenate(rows), np.concatenate(wanted)
        step = 1 / np.linalg.norm(a, 2) ** 2
        y = x.copy()
        for _ in range(4000):
            y = np.clip(y - step * (a.T @ (a @ y - b_)) - step * strength, 0, limit)
        x = _cancel(names, y)
    best = min(history, key=lambda q: np.mean(q[0]))
    found = {n: round(float(w), 2) for n, w in zip(names, best[1]) if w >= .05}
    fits = json.load(open(FITS)) if os.path.exists(FITS) else {}
    fits[name] = found
    with open(FITS, "w") as f:
        json.dump(fits, f, indent=1, sort_keys=True)
    print(f"{name}: apart {history[0][0]} -> {best[0]} with {len(found)} targets")
    return found


def check(name, pictures, out=None):
    """The honest measure: our head is rendered in the pose of each picture and the detector looks at both"""
    kw, view = person(name)
    weight = importance()
    index, share = anchors()
    results = []
    from head import Head
    for picture in pictures:
        seen = detect(picture)
        if seen is None:
            print("no face found in", picture)
            continue
        h = Head(**{k: v for k, v in kw.items() if k in ("sex", "age", "ancestry", "weight", "muscle", "shape", "expression", "lids", "fit")})
        model = (h.v[index] * share[..., None]).sum(1)
        _, q = distance(model, seen[:, :2], weight * (share.sum(1) > 0))
        from scipy.spatial.transform import Rotation
        yaw = np.degrees(Rotation.from_rotvec(q[:3]).as_euler("yxz")[0])
        image = bare(kw, -yaw)[0]
        ours = detect(image)
        if ours is None:
            print("no face found in our render for", picture)
            continue
        # Lay their points on ours in the plane: turn, scale, shift
        w = weight
        a, b = seen[:, :2] - (seen[:, :2] * w[:, None]).sum(0) / w.sum(), ours[:, :2] - (ours[:, :2] * w[:, None]).sum(0) / w.sum()
        u, s, vt = np.linalg.svd((a * w[:, None]).T @ b)
        r = u @ vt
        scale = s.sum() / ((a ** 2).sum(1) * w).sum()
        laid = a @ r * scale
        eyes = np.linalg.norm(b[EYES[0]] - b[EYES[1]])
        d = 100 * np.sqrt((((laid - b) ** 2).sum(1) * w).sum() / w.sum()) / eyes
        results.append(d)
        print(f"{name} against {os.path.basename(picture)}: {d:.2f} (pose {yaw:.0f} degrees)", flush=True)
        if out:
            from PIL import Image, ImageDraw
            im = Image.fromarray(image)
            draw = ImageDraw.Draw(im)
            centre = (ours[:, :2] * w[:, None]).sum(0) / w.sum()
            for p_, q_ in zip(b + centre, laid + centre):
                draw.line([tuple(p_), tuple(q_)], fill=(255, 60, 40), width=1)
            im.save(f"{out}-{len(results)}.png")
    return results


if __name__ == "__main__":
    what, name, pictures = sys.argv[1], sys.argv[2], sys.argv[3:]
    if what == "fit":
        fit(name, pictures)
    else:
        check(name, pictures, os.environ.get("LIKENESS_OUT"))

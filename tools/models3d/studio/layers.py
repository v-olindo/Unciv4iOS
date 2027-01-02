"""
Does anything that is worn show through what is worn over it? The finished low mesh, as it stands and in every clip, looked at from several sides.
 - In motion: whatever something else covers when the unit stands as it was dressed must not lie in front of that same thing later on.
 - As it stands: small patches of one thing in the middle of another, which is how cloth looks that a shirt or hair comes through.
Prints how many cm2 were seen at once, between what and when. blender/bin/python studio/layers.py settler 1 [clips]
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage
import clash
import unit

PIXEL = 0.008
VIEWS = [(yaw, 35) for yaw in (20, 110, 200, 290)]
NEAR = 0.045   # metres: what lies farther behind is another part of the person
LOOSE = 0.24   # but a skirt hangs away from the legs, and a leg is thick
SEEN = 3.0     # cm2 in one view that nobody sees from where the player is


def seen_from(tree, places, yaw, pitch, pixel=PIXEL):
    """(triangle, where, direction) for each ray of a picture, triangle -1 for nothing"""
    a, b = math.radians(yaw), math.radians(pitch)
    away = np.array([math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)])
    x = np.array([math.cos(a), math.sin(a), 0.0])
    y = np.cross(away, x)
    u, v, far = places @ x, places @ y, (places @ away).max() + 0.1
    us, vs = np.arange(u.min(), u.max() + pixel, pixel), np.arange(v.min(), v.max() + pixel, pixel)
    look, ids, spots = Vector(-away), np.full((len(vs), len(us)), -1), {}
    for i, t in enumerate(vs):
        row = away * far + y * t
        for j, s in enumerate(us):
            hit = tree.ray_cast(Vector(row + x * s), look)
            if hit[0] is not None: ids[i, j], spots[i, j] = hit[2], hit[0]
    return ids, spots, look


class Layers:
    def __init__(self, name, k):
        self.posed = p = clash.Posed(name, k, draft=True)
        d = p.d
        self.owner = d['near_owner'][d['near_faces']]
        self.names = [n.split('.')[0].replace('low ', '') for n in d['names']]
        self.alone = d['alone']
        tree = BVHTree.FromPolygons([Vector(q) for q in p.places], p.triangles.tolist())
        a, b, c = (p.places[p.triangles[:, i]] for i in range(3))
        n = np.cross(b - a, c - a)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        # What lies over each triangle as it stands, if it lies over nearly all of it
        self.over = np.full(len(a), -1)
        for t in range(len(a)):
            if self.alone[self.owner[t]]: continue
            votes = []
            for w in ((1, 1, 1), (4, 1, 1), (1, 4, 1), (1, 1, 4)):
                q, way = (a[t] * w[0] + b[t] * w[1] + c[t] * w[2]) / sum(w), Vector(n[t])
                at, best = Vector(q) + way * 0.0004, -1
                leg = self.names[self.owner[t]] in ('body', 'wrap', 'greave')
                for _ in range(3):
                    hit = tree.ray_cast(at, way, LOOSE if leg else NEAR)
                    if hit[0] is None or hit[3] > NEAR and not self.names[self.owner[hit[2]]].startswith('skirt'): break
                    if self.owner[hit[2]] != self.owner[t] and not self.alone[self.owner[hit[2]]] and hit[1].dot(way) > 0.2: best = self.owner[hit[2]]; break
                    at = hit[0] + way * 0.0004
                votes.append(best)
            if votes.count(votes[0]) >= 3: self.over[t] = votes[0]

    def through(self, places):
        """{(what, through what): cm2 in the worst view}"""
        tree = BVHTree.FromPolygons([Vector(q) for q in places], self.posed.triangles.tolist())
        out = {}
        for view in VIEWS:
            ids, spots, look = seen_from(tree, places, *view)
            found = {}
            for (i, j), at in spots.items():
                t = ids[i, j]
                above = self.over[t]
                if above < 0: continue
                far = LOOSE if self.names[above].startswith('skirt') and self.names[self.owner[t]] in ('body', 'wrap', 'greave') else NEAR
                hit = tree.ray_cast(at + look * 0.0004, look, far)
                while hit[0] is not None and self.owner[hit[2]] != above:
                    left = far - (hit[0] - at).length
                    hit = tree.ray_cast(hit[0] + look * 0.0004, look, left) if left > 0 else (None,)
                if hit[0] is not None and hit[1].dot(look) < 0:
                    pair = self.owner[t], above
                    found[pair] = found.get(pair, 0) + PIXEL * PIXEL * 1e4
            for pair, much in found.items(): out[pair] = max(out.get(pair, 0), much)
        return out

    def patches(self, most=40.0):
        """Small islands of one thing in the middle of another: [(cm2, what, in what, where)]"""
        p, out = self.posed, {}
        tree = BVHTree.FromPolygons([Vector(q) for q in p.places], p.triangles.tolist())
        for yaw in range(0, 360, 45):
            ids, spots, _ = seen_from(tree, p.places, yaw, 20, 0.005)
            things = np.where(ids >= 0, self.owner[ids], -1)
            for thing in np.unique(things[things >= 0]):
                marks, count = ndimage.label(things == thing)
                whole = (things == thing).sum()
                for m in range(1, count + 1):
                    mine = marks == m
                    size = mine.sum()
                    if size < 2 or size * 0.25 > most or size == whole: continue
                    ring = things[ndimage.binary_dilation(mine, np.ones((3, 3))) & ~mine]
                    kinds, n = np.unique(ring, return_counts=True)
                    b = kinds[n.argmax()]
                    if b < 0 or n.max() < 0.9 * len(ring) or self.alone[thing] or self.alone[b]: continue
                    i, j = np.argwhere(mine)[size // 2]
                    key = (thing, b)
                    if size * 0.25 > out.get(key, (0,))[0]: out[key] = (size * 0.25, yaw, tuple(round(x, 2) for x in spots[i, j]))
        return out


def twice(d):
    """Things of one name in the same place that look the same way: the left one of a pair made twice, or a lining that looks outwards and hides what it lines. Returns their names."""
    names = [str(n) for n in d['names']]
    owner, places = d['near_owner'][d['near_faces']], d['near_places']
    corners = places[d['near_triangles']]
    normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    middles, things, out = corners.mean(1), {}, []
    for i, n in enumerate(names):
        mine = owner == i
        if mine.any(): things.setdefault(n.split('.')[0], []).append((n, middles[mine], normals[mine]))
    for alike in things.values():
        for i, (a, at, way) in enumerate(alike):
            for b, at2, way2 in alike[i + 1:]:
                if max(abs(at.min(0) - at2.min(0)).max(), abs(at.max(0) - at2.max(0)).max()) > 0.02: continue
                near = ((at[:, None] - at2[None]) ** 2).sum(2)
                if np.sqrt(near.min(1)).max() < 0.02 and (way * way2[near.argmin(1)]).sum(1).mean() > 0.3: out.append(f'{a} and {b}')
    return out


def check(name, k, clips=None, step=8):
    it = Layers(name, k)
    fine = True
    for pair in twice(it.posed.d):
        fine = False
        print(f'{name}{k}: {pair} lie in one place and look the same way')
    for (a, b), (much, yaw, at) in sorted(it.patches().items(), key=lambda e: -e[1][0]):
        fine = False
        print(f'{name}{k} standing: a patch of {it.names[a]} in {it.names[b]}, {much:.1f} cm2, seen from {yaw}, at {at}')
    worst, usual = {}, it.through(it.posed.places)  # what one sees between two layers from above is no fault
    actions = it.posed.unit.actions(it.posed.rig)
    for clip, act in actions.items():
        if clip not in clips if clips else not clash.plays(clip, k, actions): continue
        for second, places in it.posed.moments(act, step):
            if clip == 'die' and second > 0.6: continue  # lying on the ground nothing can be told apart
            for (a, b), much in it.through(places).items():
                much -= usual.get((a, b), 0)
                key = it.names[a], it.names[b]
                if much > SEEN and it.names[b] not in ('body', 'rod'):  # cloth on skin is no fault
                    old = worst.get(key, (0, 0, 0, 0))
                    worst[key] = (*max(old[:3], (much, clip, second)), old[3] + 1)
    for (a, b), (much, clip, second, moments) in sorted(worst.items(), key=lambda e: -e[1][0]):
        fine = False
        print(f'{name}{k}: {a} through {b}, {much:.1f} cm2 in {clip} at {second:.2f} s, {moments} moments')
    if fine: print(f'{name}{k}: every layer stays where it is')
    return worst


if __name__ == '__main__': check(sys.argv[1], int(sys.argv[2]), sys.argv[3].split(',') if len(sys.argv) > 3 else None)

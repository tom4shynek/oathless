"""Bones, weights and movements for the creatures of creatures_game.py and elites.py. Works on the finished
assets/source_models/creatures/<id>.gltf: the model and its textures stay as they are, the skeleton, the skin and
the clips go into <id>_rig.bin beside it (running it again replaces them). creatures_game.make() calls it too. Run:
  Blender -b --factory-startup --python tools/blender/creatures_rig.py -- [only=wolf,bear]
Clips: idle, walk, run, attack, hurt, die (+ graze, howl, cast where it makes sense); the blow of attack / cast lands
in the middle of the clip. Prints the ground speed the feet of walk and run are made for (EnemyDefinition wants it).

Here as in Blender: x = the creature's left, -y = forward, z = up. Every bone rests unturned, so a pose is simply how
far each one is turned; legs are placed by their feet (inverse kinematics)."""
import hashlib
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "assets", "source_models", "creatures")
FPS = 24
TAU = math.tau
A = lambda *p: np.array(p, float)  # noqa: E731
I3 = np.eye(3)


# ---------------------------------------------------------------- small maths

def rot(x=0.0, y=0.0, z=0.0):
    """Degrees: x = nose down, y = lean to its left, z = turn to its left."""
    x, y, z = math.radians(x), math.radians(y), math.radians(z)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Z @ Y @ X


def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def quat(m):
    """Rotation matrix -> x, y, z, w."""
    t = np.trace(m)
    if t > 0:
        s = math.sqrt(t + 1) * 2
        q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
    else:
        i = int(np.argmax(np.diag(m)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = math.sqrt(max(1 + m[i, i] - m[j, j] - m[k, k], 1e-12)) * 2
        q = [0, 0, 0, (m[k, j] - m[j, k]) / s]
        q[i], q[j], q[k] = s / 4, (m[j, i] + m[i, j]) / s, (m[k, i] + m[i, k]) / s
    return unit(np.array(q))


def key(t, *keys):
    """Smooth curve through (time, value) pairs; values are numbers or tuples."""
    if t <= keys[0][0]:
        return np.asarray(keys[0][1], float)
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t <= b:
            u = (t - a) / (b - a)
            u = u * u * (3 - 2 * u)
            return np.asarray(va, float) * (1 - u) + np.asarray(vb, float) * u
    return np.asarray(keys[-1][1], float)


def wave(t, shift=0.0):
    return math.sin(TAU * (t + shift))


# ---------------------------------------------------------------- skeleton

class Rig:
    def __init__(self, k=1.0):
        self.k = k
        self.names, self.parent, self.head, self.tail, self.radius = [], {}, {}, {}, {}
        self.held = []      # (bone, a, b, radius): everything within is carried rigidly
        self.no_skin = {"root"}
        self.bone("root", None, (0, 0, 0), (0, 0, 0.01), 0.0)

    def bone(self, name, parent, head, tail, radius):
        self.names.append(name)
        self.parent[name] = parent
        self.head[name], self.tail[name], self.radius[name] = A(*head) * self.k, A(*tail) * self.k, radius * self.k

    def chain(self, parent, names, pts, radii):
        for i, n in enumerate(names):
            self.bone(n, parent, pts[i], pts[i + 1], radii[i])
            parent = n

    def hold(self, bone, a, b, radius, flat=1.0):
        """flat > 1: a disc rather than a ball, thin from front to back (shields)."""
        self.held.append((bone, A(*a) * self.k, A(*b) * self.k, radius * self.k, A(1, flat, 1)))


class Pose:
    """One moment: the turn of each bone against its parent (R), shifts (T) and sizes (S)."""

    def __init__(self, rig):
        self.rig, self.R, self.T, self.S = rig, {}, {}, {}

    def turn(self, name, x=0.0, y=0.0, z=0.0):
        self.R[name] = rot(x, y, z)

    def shift(self, name, v):
        self.T[name] = np.asarray(v, float) * self.rig.k

    def globals(self):
        G = {}
        r = self.rig
        for n in r.names:
            p = r.parent[n]
            local, t, s = self.R.get(n, I3), self.T.get(n, 0.0), self.S.get(n)
            M = local if s is None else local * np.asarray(s)[None, :]
            if p is None:
                G[n] = (M, r.head[n] + t)
            else:
                P, o = G[p]
                G[n] = (P @ M, o + P @ (r.head[n] - r.head[p] + t))
        return G

    def reach(self, up, low, end, target, end_turn=None):
        """Places the joint between `low` and `end` at target (model space); `end` keeps end_turn against the world."""
        r = self.rig
        for n in (up, low, end):
            self.R.pop(n, None)
        G = self.globals()
        o = G[up][1]
        e1, e2 = r.head[low] - r.head[up], r.head[end] - r.head[low]
        l1, l2 = np.linalg.norm(e1), np.linalg.norm(e2)
        n = np.cross(e1, e1 + e2)
        n = unit(n) if np.linalg.norm(n) > 1e-4 * r.k else A(1, 0, 0)
        d = np.asarray(target, float) - o
        L = min(max(np.linalg.norm(d), abs(l1 - l2) * 1.02 + 1e-5), (l1 + l2) * 0.999)
        u = unit(d)
        n1 = unit(n - u * (n @ u))
        ca = max(-1.0, min(1.0, (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L)))
        knee = l1 * (ca * u + math.sqrt(1 - ca * ca) * np.cross(u, n1))
        low_dir = unit(u * L - knee)
        frame = lambda d, n: np.stack([d, n, np.cross(d, n)], 1)  # noqa: E731
        n0a, n0b = unit(n - unit(e1) * (n @ unit(e1))), unit(n - unit(e2) * (n @ unit(e2)))
        Ga = frame(unit(knee), n1) @ frame(unit(e1), n0a).T
        Gb = frame(low_dir, n1) @ frame(unit(e2), n0b).T
        self.R[up] = G[r.parent[up]][0].T @ Ga
        self.R[low] = Ga.T @ Gb
        self.R[end] = Gb.T @ (I3 if end_turn is None else end_turn)


# ---------------------------------------------------------------- weights

def seg_dist(P, a, b):
    ab = b - a
    t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * ab, axis=1)


def islands(P, F):
    _, w = np.unique(np.round(P, 4), axis=0, return_inverse=True)
    w = w.ravel()
    lab = np.arange(w.max() + 1)
    e = w[np.concatenate([F[:, [0, 1]], F[:, [1, 2]]])]
    while True:
        m = np.minimum(lab[e[:, 0]], lab[e[:, 1]])
        new = lab.copy()
        np.minimum.at(new, e[:, 0], m)
        np.minimum.at(new, e[:, 1], m)
        new = new[new]
        if (new == lab).all():
            return w, lab[w], e
        lab = new


def near_weights(rig, P, soft):
    """Nearest bone, shared with its parent and children near the joints."""
    names = rig.names
    D = np.stack([seg_dist(P, rig.head[n], rig.tail[n]) - rig.radius[n] if n not in rig.no_skin else np.full(len(P), 1e3) for n in names], 1)
    first = D.argmin(1)
    kin = np.zeros((len(names), len(names)), bool)
    for i, n in enumerate(names):
        kin[i, i] = True
        if rig.parent[n] in names:
            j = names.index(rig.parent[n])
            kin[i, j] = kin[j, i] = True
    W = np.exp(-(D - D.min(1)[:, None]) / soft) * kin[first]
    W[W < 0.03] = 0
    return W / W.sum(1)[:, None]


def skin(rig, prims, soft=0.03):
    """Weights (vertices x bones) for each (name, P, F) primitive. The big pieces bend, small ones ride along stiffly."""
    out, anchor_p, anchor_w = [], [], []
    for name, P, F in prims:
        W = near_weights(rig, P, soft * rig.k)
        if name not in ("fur", "leaf"):
            w, lab, e = islands(P, F)
            N = w.max() + 1
            acc = np.zeros((N, W.shape[1]))
            np.add.at(acc, w, W)
            acc /= np.bincount(w, minlength=N)[:, None]
            for _ in range(4):
                s, c = acc.copy(), np.ones(N)
                np.add.at(s, e[:, 0], acc[e[:, 1]])
                np.add.at(s, e[:, 1], acc[e[:, 0]])
                np.add.at(c, e[:, 0], 1)
                np.add.at(c, e[:, 1], 1)
                acc = s / c[:, None]
            W = acc[w]
            ids, count = np.unique(lab, return_counts=True)
            big = np.isin(lab, ids[count >= 300])
            anchor_p.append(P[big])
            anchor_w.append(W[big])
            stiff = [(i, np.where(lab == i)[0]) for i in ids[count < 300]]
            every = [(i, np.where(lab == i)[0]) for i in ids]
        else:
            stiff = [(i, np.arange(i, i + 5)) for i in range(0, len(P), 5)] if name == "fur" or len(P) % 5 == 0 else \
                [(i, np.arange(i, i + 3)) for i in range(0, len(P), 3)]
            every = stiff
        out.append([name, P, W, stiff, every])
    Q, QW = np.concatenate(anchor_p), np.concatenate(anchor_w)
    grid = {}
    cell = 0.06 * rig.k
    for i, c in enumerate(np.floor(Q / cell).astype(int)):
        grid.setdefault(tuple(c), []).append(i)

    def nearest(p):
        c = np.floor(p / cell).astype(int)
        for reach in (1, 2, 4):
            cand = [i for x in range(-reach, reach + 1) for y in range(-reach, reach + 1) for z in range(-reach, reach + 1)
                    for i in grid.get((c[0] + x, c[1] + y, c[2] + z), ())]
            if cand:
                d = np.linalg.norm(Q[cand] - p, axis=1)
                j = int(d.argmin())
                return d[j], cand[j]
        d = np.linalg.norm(Q - p, axis=1)
        return d.min(), int(d.argmin())
    res = []
    for name, P, W, stiff, every in out:
        for _, v in stiff:
            probe = v if len(v) <= 5 else v[:: max(1, len(v) // 10)]
            if name in ("fur", "leaf"):
                probe = v[:2]  # its root
            best = min((nearest(P[i]) for i in probe), key=lambda x: x[0])
            W[v] = QW[best[1]]
        for bone, a, b, r, flat in rig.held:
            inside = seg_dist(P * flat, a * flat, b * flat) < r
            j = rig.names.index(bone)
            for _, v in every:
                if inside[v].mean() > 0.85:
                    W[v] = 0
                    W[v, j] = 1
        res.append(W)
    return res


def strongest(W):
    o = np.argsort(-W, 1)[:, :4]
    w = np.take_along_axis(W, o, 1)
    w[w < 0.01] = 0
    w /= w.sum(1)[:, None]
    o[w == 0] = 0
    return o.astype(np.uint8), w.astype(np.float32)


# ---------------------------------------------------------------- four legs

def quadruped(c, k):
    """c: mid, front, back (the line of the trunk), neck [3 points], head end, tail, fore / hind leg points for the left side."""
    r = Rig(k)
    rb, rn, rh = c["r_body"], c["r_neck"], c["r_head"]
    r.bone("body", "root", c["mid"], A(*c["mid"]) + A(0, 0, 0.001), rb * 0.8)
    r.bone("hips", "body", c["mid"], c["back"], rb)
    r.bone("chest", "body", c["mid"], c["front"], rb)
    r.bone("neck", "chest", c["neck"][0], c["neck"][1], rn)
    r.bone("head", "neck", c["neck"][1], c["nose"], rh)
    r.bone("tail", "hips", c["tail"][0], c["tail"][1], c.get("r_tail", 0.04))
    for s, sx in (("L", 1), ("R", -1)):
        for part, root in (("fore", "chest"), ("hind", "hips")):
            pts = [A(sx * p[0], p[1], p[2]) for p in c[part]]
            j = c["stagger"][part] * (1 if s == "L" else -1)
            pts = [p + A(0, j * f, 0) for p, f in zip(pts, (0, 0.35, 1, 1))]
            r.chain(root, ["%s%s%d" % (part, s, i) for i in (1, 2, 3)], pts, c["r_leg"])
    r.c = c
    r.feet = {"%s%s" % (p, s): r.tail["%s%s3" % (p, s)].copy() for p in ("fore", "hind") for s in "LR"}
    for leg in r.feet:  # both feet of a pair stand level when it moves
        other = leg[:4] + ("R" if leg[4] == "L" else "L")
        r.feet[leg] = r.feet[leg] * A(1, 0, 1) + A(0, (r.tail[leg + "3"][1] + r.tail[other + "3"][1]) / 2, 0)
    return r


def stand(p, offsets=None, plant=0.0):
    """Feet on the ground: where the model has them (plant 0) or side by side (1); offsets in creature units, curl in degrees."""
    r = p.rig
    for leg, mid in r.feet.items():
        rest = r.tail[leg + "3"]
        o, curl = (offsets or {}).get(leg, ((0, 0, 0), 0.0))
        target = rest * (1 - plant) + mid * plant + A(*o) * r.k
        E = rot(x=curl)
        p.reach(leg + "1", leg + "2", leg + "3", target - E @ (rest - r.head[leg + "3"]), E)


def gait(p, t, phases, stride, duty, lift, curl):
    off = {}
    for leg, ph in phases.items():
        u = (t + ph) % 1.0
        if u < duty:
            y, z, c = -stride / 2 + stride * u / duty, 0.0, 0.0
        else:
            v = (u - duty) / (1 - duty)
            s = v * v * (3 - 2 * v)
            y, z, c = stride / 2 - stride * s, lift * math.sin(math.pi * v), curl * math.sin(math.pi * v)
        off[leg] = ((0, y, z), c)
    stand(p, off, 1.0)


def quad_clips(r):
    c = r.c
    m = c["moves"]
    b = c["nose"][2]  # sizes of the body's own movements follow its height
    tail = c.get("wag", 10)

    def idle(p, t):
        p.shift("body", (0, 0, -0.008 * b * (1 - wave(t * 2))))
        p.turn("chest", x=0.8 * wave(t * 2))
        p.turn("neck", x=2.0 * wave(t, 0.1), z=5 * wave(t))
        p.turn("head", x=1.5 * wave(t * 2), z=7 * wave(t, -0.08), y=2 * wave(t, 0.3))
        p.turn("tail", z=tail * wave(t * 2, 0.2))
        stand(p)

    def walk(p, t):
        p.shift("body", (0.012 * b * wave(t), 0, 0.012 * b * wave(t * 2) - 0.02 * b))
        p.turn("body", y=1.8 * wave(t, 0.25))
        p.turn("hips", z=4 * wave(t))
        p.turn("chest", z=-4 * wave(t), x=1.5 * wave(t * 2, 0.2))
        p.turn("neck", x=3 * wave(t * 2, 0.4) + m.get("walk_neck", 0), z=3 * wave(t))
        p.turn("head", x=-2 * wave(t * 2, 0.4))
        p.turn("tail", z=tail * 1.2 * wave(t, 0.3), x=-5)
        gait(p, t, {"hindL": 0.0, "foreL": 0.75, "hindR": 0.5, "foreR": 0.25}, m["walk"], 0.62, m["lift"], m["curl"])

    def run(p, t):
        hop = m.get("hop", 0.0)
        f = wave(t, 0.1)  # gathered / stretched
        p.shift("body", (0, 0, (0.05 * b + hop) * max(wave(t, -0.33), -0.5) - 0.03 * b))
        p.turn("body", x=m.get("pitch", 6) * wave(t, 0.36))
        p.turn("hips", x=m.get("flex", 11) * f)
        p.turn("chest", x=-m.get("flex", 11) * 0.8 * f)
        p.turn("neck", x=m.get("run_neck", 14) + 6 * f)
        p.turn("head", x=-m.get("run_neck", 14) * 0.6 - 4 * f)
        p.turn("tail", x=-18 - 14 * f)
        gait(p, t, {"hindL": 0.0, "hindR": -0.1 if not hop else 0.0, "foreL": 0.5, "foreR": 0.4 if not hop else 0.46}, m["run"], 0.36, m["lift"] * 1.5, m["curl"] * 1.3)

    def hurt(p, t):
        p.shift("body", key(t, (0, (0, 0, 0)), (0.25, (0.03 * b, 0.1 * b, -0.07 * b)), (1, (0, 0, 0))))
        p.turn("body", *key(t, (0, (0, 0, 0)), (0.25, (-5, 7, 8)), (1, (0, 0, 0))))
        p.turn("neck", *key(t, (0, (0, 0, 0)), (0.2, (-16, 0, 24)), (0.55, (8, 0, -6)), (1, (0, 0, 0))))
        p.turn("head", *key(t, (0, (0, 0, 0)), (0.25, (-12, 12, 18)), (1, (0, 0, 0))))
        p.turn("tail", x=float(key(t, (0, 0), (0.3, 25), (1, 0))))
        stand(p)

    def die(p, t):
        roll = float(key(t, (0, 0), (0.18, -7), (0.6, 84), (0.7, 79), (0.8, 85)))
        p.turn("root", x=float(key(t, (0, 0), (0.25, 6), (0.6, 0))), y=roll)
        p.turn("neck", *key(t, (0, (0, 0, 0)), (0.25, (-20, 0, 10)), (0.65, (16, 0, -10)), (0.85, (10, 0, 4))))
        p.turn("head", *key(t, (0, (0, 0, 0)), (0.3, (-14, 0, 0)), (0.75, (12, 0, 8))))
        p.turn("tail", x=float(key(t, (0, 0), (0.6, 20))), z=float(key(t, (0, 0), (0.7, 30))))
        for leg in r.feet:
            sag = float(key(t, (0.1, 0), (0.65, 1)))
            fore = leg.startswith("fore")
            side = 1 if leg.endswith("L") else 0.55
            p.turn(leg + "1", x=(24 if fore else -18) * sag * side)
            p.turn(leg + "2", x=(-34 if fore else 30) * sag * side)
            p.turn(leg + "3", x=(26 if fore else -14) * sag)

    clips = {"idle": (3.2, idle), "walk": (m["walk_t"], walk), "run": (m["run_t"], run), "hurt": (0.4, hurt), "die": (1.25, die)}
    style = m.get("attack")
    if style == "bite":
        def attack(p, t):
            y = float(key(t, (0, 0), (0.3, 0.16), (0.5, -0.34), (0.68, -0.2), (1, 0)))
            p.shift("body", (0, y, float(key(t, (0, 0), (0.3, -0.13), (0.45, 0.07), (0.6, -0.02), (1, 0)))))
            p.turn("body", x=float(key(t, (0, 0), (0.3, 4), (0.44, -12), (0.58, 4), (1, 0))))
            p.turn("neck", *key(t, (0, (0, 0, 0)), (0.3, (12, 0, 0)), (0.42, (-26, 0, 0)), (0.54, (22, 0, 0)), (0.7, (14, 0, 14)), (0.82, (10, 0, -12)), (1, (0, 0, 0))))
            p.turn("head", *key(t, (0, (0, 0, 0)), (0.3, (-8, 0, 0)), (0.42, (-24, 0, 0)), (0.54, (20, 0, 0)), (0.7, (6, 10, 8)), (1, (0, 0, 0))))
            p.turn("tail", x=float(key(t, (0, 0), (0.4, -30), (1, 0))))
            f = float(key(t, (0.3, 0), (0.48, -0.36), (0.7, -0.3), (1, 0)))
            up = float(key(t, (0.3, 0), (0.4, 0.2), (0.5, 0), (1, 0)))
            h = float(key(t, (0.36, 0), (0.6, -0.14), (1, 0)))
            stand(p, {"foreL": ((0, f, up), 40 * up / 0.2), "foreR": ((0, f * 0.8, up * 0.8), 40 * up / 0.2), "hindL": ((0, h, 0), 0), "hindR": ((0, h, 0), 0)})
        clips["attack"] = (0.85, attack)
    elif style == "swipe":
        def attack(p, t):
            rear = float(key(t, (0, 0), (0.38, 1), (0.5, 0.45), (0.62, 0), (1, 0)))
            p.shift("body", (0, float(key(t, (0, 0), (0.36, 0.1), (0.54, -0.16), (1, 0))), 0.22 * rear - 0.03))
            p.turn("body", x=-34 * rear, z=float(key(t, (0, 0), (0.36, -14), (0.54, 20), (1, 0))))
            p.turn("chest", x=-10 * rear, z=float(key(t, (0, 0), (0.36, -10), (0.54, 14), (1, 0))))
            p.turn("neck", x=float(key(t, (0, 0), (0.36, 18), (0.54, -8), (1, 0))))
            p.turn("head", x=float(key(t, (0, 0), (0.36, 14), (0.54, -10), (1, 0))), z=float(key(t, (0, 0), (0.4, 8), (0.56, -14), (1, 0))))
            R = key(t, (0, (0, 0, 0)), (0.36, (-0.24, -0.3, 0.86)), (0.46, (0.02, -0.66, 0.66)), (0.56, (0.3, -0.5, 0.12)), (0.74, (0.06, -0.16, 0)), (1, (0, 0, 0)))
            L = key(t, (0, (0, 0, 0)), (0.36, (0.04, -0.08, 0.42)), (0.6, (0, -0.14, 0)), (1, (0, 0, 0)))
            stand(p, {"foreR": (R, float(key(t, (0, 0), (0.36, -50), (0.5, -20), (0.62, 0)))), "foreL": (L, float(key(t, (0, 0), (0.36, 45), (0.56, 0)))),
                      "hindL": ((0, 0, 0), 0), "hindR": ((0, 0, 0), 0)})
        clips["attack"] = (1.15, attack)
    elif style == "gore":
        def attack(p, t):
            y = float(key(t, (0, 0), (0.28, 0.12), (0.5, -0.3), (0.66, -0.18), (1, 0)))
            p.shift("body", (0, y, float(key(t, (0, 0), (0.3, -0.07), (0.52, 0.04), (1, 0)))))
            p.turn("body", x=float(key(t, (0, 0), (0.32, 7), (0.54, -9), (1, 0))))
            p.turn("neck", *key(t, (0, (0, 0, 0)), (0.34, (24, 0, -8)), (0.54, (-26, 0, 12)), (0.7, (-12, 0, 4)), (1, (0, 0, 0))))
            p.turn("head", *key(t, (0, (0, 0, 0)), (0.34, (16, 0, 0)), (0.54, (-22, 14, 0)), (1, (0, 0, 0))))
            p.turn("tail", x=float(key(t, (0, 0), (0.4, -40), (1, 0))))
            f = float(key(t, (0.26, 0), (0.46, -0.24), (0.7, -0.2), (1, 0)))
            up = float(key(t, (0.26, 0), (0.36, 0.1), (0.46, 0)))
            stand(p, {"foreL": ((0, f, up), 200 * up), "foreR": ((0, f * 0.75, up), 200 * up), "hindL": ((0, f * 0.4, 0), 0), "hindR": ((0, f * 0.5, 0), 0)})
        clips["attack"] = (0.8, attack)
    if "graze" in m:
        def graze(p, t):
            d = float(key(t, (0, 0), (0.2, 1), (0.82, 1), (1, 0)))
            p.shift("body", (0, 0, -0.03 * b * d))
            p.turn("chest", x=m["graze"][0] * d)
            p.turn("neck", x=m["graze"][1] * d, z=6 * d * wave(t))
            p.turn("head", x=(m["graze"][2] + 5 * wave(t * 7)) * d)
            p.turn("tail", z=tail * wave(t * 3))
            stand(p)
        clips["graze"] = (4.5, graze)
    if m.get("howl"):
        def howl(p, t):
            d = float(key(t, (0, 0), (0.25, 1), (0.8, 1), (1, 0)))
            p.turn("chest", x=-7 * d)
            p.turn("neck", x=-34 * d, z=3 * d * wave(t * 3))
            p.turn("head", x=-30 * d + 2 * d * wave(t * 6))
            p.turn("tail", x=14 * d)
            stand(p)
        clips["howl"] = (2.6, howl)
    r.speed = {"walk": m["walk"] * r.k / (0.62 * m["walk_t"]), "run": m["run"] * r.k / (0.36 * m["run_t"])}
    return clips


WOLF = {"mid": (0, 0.14, 0.78), "front": (0, -0.36, 0.76), "back": (0, 0.5, 0.78), "neck": [(0, -0.42, 0.83), (0, -0.82, 0.93)], "nose": (0, -1.06, 0.92),
        "tail": [(0, 0.66, 0.8), (0, 0.98, 0.62)], "fore": [(0.125, -0.34, 0.6), (0.125, -0.31, 0.45), (0.125, -0.36, 0.25), (0.125, -0.4, 0.06)],
        "hind": [(0.125, 0.4, 0.66), (0.131, 0.32, 0.46), (0.125, 0.52, 0.28), (0.125, 0.47, 0.06)], "stagger": {"fore": 0.09, "hind": -0.08},
        "r_body": 0.17, "r_neck": 0.12, "r_head": 0.09, "r_tail": 0.05, "r_leg": (0.075, 0.045, 0.04),
        "moves": {"walk": 0.42, "walk_t": 1.0, "run": 0.78, "run_t": 0.52, "lift": 0.1, "curl": 32, "attack": "bite", "howl": True, "run_neck": 8}}
BEAR = {"mid": (0, 0.1, 0.9), "front": (0, -0.5, 0.9), "back": (0, 0.62, 0.86), "neck": [(0, -0.66, 1.06), (0, -1.12, 1.0)], "nose": (0, -1.5, 0.9),
        "tail": [(0, 0.9, 0.95), (0, 0.98, 0.88)], "fore": [(0.25, -0.46, 0.74), (0.262, -0.44, 0.5), (0.25, -0.5, 0.27), (0.25, -0.56, 0.07)],
        "hind": [(0.225, 0.58, 0.7), (0.25, 0.48, 0.46), (0.25, 0.64, 0.27), (0.25, 0.56, 0.07)], "stagger": {"fore": 0.12, "hind": -0.1},
        "r_body": 0.32, "r_neck": 0.22, "r_head": 0.15, "r_tail": 0.04, "r_leg": (0.14, 0.11, 0.09), "wag": 4,
        "moves": {"walk": 0.5, "walk_t": 1.3, "run": 0.8, "run_t": 0.66, "lift": 0.13, "curl": 40, "attack": "swipe", "run_neck": 10, "flex": 8}}
BOAR = {"mid": (0, 0.06, 0.6), "front": (0, -0.3, 0.6), "back": (0, 0.42, 0.58), "neck": [(0, -0.4, 0.64), (0, -0.66, 0.58)], "nose": (0, -1.08, 0.46),
        "tail": [(0, 0.62, 0.66), (0.05, 0.75, 0.47)], "fore": [(0.13, -0.3, 0.45), (0.13, -0.27, 0.3), (0.13, -0.3, 0.17), (0.13, -0.31, 0.04)],
        "hind": [(0.13, 0.43, 0.48), (0.13, 0.36, 0.33), (0.13, 0.48, 0.2), (0.13, 0.44, 0.04)], "stagger": {"fore": 0.065, "hind": -0.06},
        "r_body": 0.23, "r_neck": 0.19, "r_head": 0.12, "r_tail": 0.02, "r_leg": (0.08, 0.05, 0.04), "wag": 22,
        "moves": {"walk": 0.3, "walk_t": 0.85, "run": 0.55, "run_t": 0.42, "lift": 0.08, "curl": 45, "attack": "gore", "run_neck": 8, "flex": 7, "graze": (4, 14, 10)}}
DEER = {"mid": (0, 0.1, 0.98), "front": (0, -0.32, 0.98), "back": (0, 0.46, 0.98), "neck": [(0, -0.4, 1.08), (0, -0.66, 1.58)], "nose": (0, -0.92, 1.56),
        "tail": [(0, 0.59, 1.08), (0, 0.72, 0.98)], "fore": [(0.11, -0.35, 0.82), (0.11, -0.335, 0.62), (0.11, -0.35, 0.3), (0.11, -0.37, 0.05)],
        "hind": [(0.11, 0.43, 0.86), (0.115, 0.36, 0.68), (0.11, 0.55, 0.47), (0.11, 0.5, 0.05)], "stagger": {"fore": 0.045, "hind": -0.055},
        "r_body": 0.16, "r_neck": 0.1, "r_head": 0.08, "r_tail": 0.03, "r_leg": (0.07, 0.04, 0.03), "wag": 14,
        "moves": {"walk": 0.46, "walk_t": 1.1, "run": 1.05, "run_t": 0.56, "lift": 0.13, "curl": 38, "run_neck": 16, "flex": 9, "pitch": 8, "hop": 0.07, "graze": (12, 92, -34)}}
RABBIT = {"mid": (0, 0.03, 0.14), "front": (0, -0.09, 0.145), "back": (0, 0.13, 0.13), "neck": [(0, -0.1, 0.17), (0, -0.155, 0.225)], "nose": (0, -0.25, 0.235),
          "tail": [(0, 0.2, 0.14), (0, 0.25, 0.145)], "fore": [(0.036, -0.09, 0.12), (0.036, -0.08, 0.082), (0.034, -0.11, 0.045), (0.034, -0.125, 0.015)],
          "hind": [(0.066, 0.12, 0.115), (0.07, 0.045, 0.082), (0.068, 0.14, 0.035), (0.068, 0.05, 0.013)], "stagger": {"fore": 0.0, "hind": 0.0},
          "r_body": 0.075, "r_neck": 0.045, "r_head": 0.055, "r_tail": 0.025, "r_leg": (0.035, 0.022, 0.015), "wag": 14,
          "moves": {"walk": 0.12, "walk_t": 0.6, "run": 0.3, "run_t": 0.34, "lift": 0.05, "curl": 40, "run_neck": 6, "flex": 20, "pitch": 12, "hop": 0.06, "graze": (10, 34, 18)}}


# ---------------------------------------------------------------- two legs

def biped(c, k):
    r = Rig(k)
    r.bone("body", "root", c["hips"], A(*c["hips"]) + A(0, 0, 0.001), c["r"][0])
    r.bone("hips", "body", c["hips"], A(*c["hips"]) + A(0, 0, -0.05), c["r"][0])
    r.bone("spine", "body", c["hips"], c["chest"], c["r"][0])
    r.bone("chest", "spine", c["chest"], c["neck"][0], c["r"][1])
    r.bone("head", "chest", c["neck"][0], c["crown"], c["r"][2])
    for s, sx in (("R", -1), ("L", 1)):
        r.chain("chest", ["arm%s%d" % (s, i) for i in (1, 2, 3)], c["arm" + s], c["r_arm"])
        hip, knee, ankle = c["leg" + s]
        toe = A(*ankle) * A(1, 1, 0) + A(0, -c["foot"], 0.3 * ankle[2])
        r.chain("hips", ["leg%s%d" % (s, i) for i in (1, 2, 3)], [hip, knee, ankle, toe], c["r_leg"])
    for h in c.get("held", ()):
        r.hold(*h)
    if "cape" in c:
        r.chain("chest", ["cape1", "cape2"], c["cape"], (0.02, 0.02))
    r.c = c
    return r


def feet(p, off=None, plant=0.0):
    """off: side -> ((x, y, z), pitch of the foot)."""
    r = p.rig
    for s in "LR":
        rest = r.head["leg%s3" % s]
        mid = rest * A(1, 0, 1) + A(0, (r.head["legL3"][1] + r.head["legR3"][1]) / 2, 0)
        o, pitch = (off or {}).get(s, ((0, 0, 0), 0.0))
        p.reach("leg%s1" % s, "leg%s2" % s, "leg%s3" % s, rest * (1 - plant) + mid * plant + A(*o) * r.k, rot(x=pitch))


def steps(p, t, stride, duty, lift, plant=1.0):
    off = {}
    for s, ph in (("L", 0.0), ("R", 0.5)):
        u = (t + ph) % 1.0
        if u < duty:
            q = u / duty
            off[s] = ((0, -stride / 2 + stride * q, 0.22 * stride * max(0, q - 0.75) * 2), float(key(q, (0, -14), (0.2, 0), (0.7, 0), (1, 24))))
        else:
            v = (u - duty) / (1 - duty)
            w = v * v * (3 - 2 * v)
            off[s] = ((0, stride / 2 - stride * w, lift * math.sin(math.pi * v) + 0.11 * stride * (1 - v)), float(key(v, (0, 24), (0.4, 30), (1, -14))))
    feet(p, off, plant)


def two_clips(r):
    c = r.c
    m = c["moves"]
    H = c["hips"][2]
    heavy = m.get("heavy", 1.0)
    carry = m.get("carry", 0.35)  # how little the armed arm swings

    def cape(p, t, back):
        if "cape" in c:
            p.turn("cape1", x=back + 3 * wave(t * 2), z=2 * wave(t))
            p.turn("cape2", x=back * 0.7 + 4 * wave(t * 2, -0.15))

    def idle(p, t):
        p.shift("body", (0.008 * H * wave(t), 0, -0.012 * H * (1 + wave(t * 2))))
        p.turn("spine", x=1.5 * wave(t * 2, 0.1), z=1.5 * wave(t))
        p.turn("chest", x=-1.8 * wave(t * 2, 0.1), z=2 * wave(t, 0.1))
        p.turn("head", x=2 * wave(t * 2, 0.3), z=9 * wave(t, -0.1), y=2 * wave(t))
        for s, d in (("R", 1), ("L", -1)):
            p.turn("arm%s1" % s, x=2.5 * wave(t * 2, 0.15), y=d * 2 * wave(t * 2))
            p.turn("arm%s2" % s, x=3 * wave(t * 2, 0.25))
        cape(p, t, 0)
        feet(p)

    def go(p, t, stride, duty, lift, lean, swing, bob):
        p.shift("body", (0.02 * H * wave(t), 0, bob * H * wave(t * 2, 0.1) - 0.04 * H))
        p.turn("body", x=lean * 0.5, y=2.2 * heavy * wave(t))
        p.turn("hips", z=-7 * wave(t, 0.25))
        p.turn("spine", x=lean * 0.5, z=5 * wave(t, 0.25))
        p.turn("chest", z=7 * wave(t, 0.25), x=1.5 * wave(t * 2))
        p.turn("head", x=-lean * 0.8, z=-9 * wave(t, 0.25))
        # the right arm goes forward with the left foot
        a = wave(t, 0.25)
        p.turn("armR1", x=-swing * carry * a)
        p.turn("armR2", x=-swing * carry * 0.4 * max(a, 0) - lean * 0.4)
        p.turn("armL1", x=swing * m.get("carry_l", 1.0) * a)
        p.turn("armL2", x=-swing * 0.5 * m.get("carry_l", 1.0) * max(-a, 0) - lean * 0.5)
        cape(p, t, 10 if lean < 10 else 28)
        steps(p, t, stride, duty, lift)

    def walk(p, t):
        go(p, t, m["walk"], 0.62, m["lift"], 4 / heavy, 26 / heavy, 0.018)

    def run(p, t):
        go(p, t, m["run"], 0.42, m["lift"] * 1.8, 15 / heavy, 44 / heavy, 0.04)

    def strike(p, t):
        """Over the shoulder and down across."""
        w = key(t, (0, (0, 0)), (0.34, (1, 0)), (0.52, (0, 1)), (0.66, (0, 0.9)), (1, (0, 0)))
        up, down = float(w[0]), float(w[1])
        p.shift("body", (0.02 * H * up, (0.09 * up - 0.26 * down) * H, (-0.03 * up - 0.12 * down) * H))
        p.turn("body", x=-4 * up + 9 * down, z=-14 * up + 13 * down)
        p.turn("spine", x=-7 * up + 12 * down, z=-12 * up + 12 * down)
        p.turn("chest", x=-7 * up + 10 * down, z=-13 * up + 14 * down)
        p.turn("head", x=6 * up - 18 * down, z=26 * up - 24 * down)
        a, b, h = m["strike"]
        p.turn("armR1", x=a[0] * up + b[0] * down, y=a[1] * up + b[1] * down, z=a[2] * up + b[2] * down)
        p.turn("armR2", x=h[0] * up + h[1] * down)
        p.turn("armR3", x=h[2] * up + h[3] * down)
        p.turn("armL1", x=-18 * up + 22 * down, y=8 * up)
        p.turn("armL2", x=-14 * up)
        cape(p, t, 12 * down)
        f = float(key(t, (0.3, 0), (0.48, -1), (0.7, -1), (1, 0)))
        hop = float(key(t, (0.28, 0), (0.39, 1), (0.5, 0)))
        feet(p, {m.get("lead", "L"): ((0, 0.3 * H * f, 0.12 * H * hop), -12 * hop), "R" if m.get("lead", "L") == "L" else "L": ((0, 0, 0), 12 * down)})

    def cast(p, t):
        w = key(t, (0, (0, 0)), (0.36, (1, 0)), (0.52, (0, 1)), (0.68, (0, 1)), (1, (0, 0)))
        up, out = float(w[0]), float(w[1])
        p.shift("body", (0, (0.08 * up - 0.14 * out) * H, (0.02 * up - 0.06 * out) * H))
        p.turn("spine", x=-9 * up + 9 * out, z=-8 * up + 8 * out)
        p.turn("chest", x=-9 * up + 7 * out, z=-8 * up + 12 * out)
        p.turn("head", x=-10 * up + 2 * out)
        p.turn("armR1", x=-46 * up - 44 * out, y=10 * up)
        p.turn("armR2", x=-18 * up + 14 * out)
        p.turn("armR3", x=-6 * up + 34 * out)
        p.turn("armL1", x=-62 * up - 64 * out, y=-24 * up + 10 * out, z=-18 * up)
        p.turn("armL2", x=-34 * up + 14 * out)
        cape(p, t, 16 * up)
        feet(p)

    def slam(p, t):
        """Both arms up and down on the ground."""
        w = key(t, (0, (0, 0)), (0.36, (1, 0)), (0.5, (0, 1)), (0.7, (0, 1)), (1, (0, 0)))
        up, down = float(w[0]), float(w[1])
        p.shift("body", (0, (0.1 * up - 0.16 * down) * H, (0.02 * up - 0.2 * down) * H))
        p.turn("body", x=-7 * up + 15 * down)
        p.turn("spine", x=-9 * up + 20 * down)
        p.turn("chest", x=-9 * up + 16 * down)
        p.turn("head", x=-6 * up - 22 * down)
        for s, d in (("R", -1), ("L", 1)):
            p.turn("arm%s1" % s, x=-112 * up - 30 * down, y=-d * 22 * up, z=-d * 8 * down)
            p.turn("arm%s2" % s, x=-26 * up + 10 * down)
            p.turn("arm%s3" % s, x=-16 * up + 8 * down)
        feet(p)

    def hurt(p, t):
        d = float(key(t, (0, 0), (0.22, 1), (1, 0)))
        p.shift("body", (0.02 * H * d, 0.12 * H * d, -0.05 * H * d))
        p.turn("spine", x=-11 * d, z=12 * d)
        p.turn("chest", x=-9 * d, z=10 * d)
        p.turn("head", x=14 * d, z=-16 * d, y=8 * d)
        p.turn("armR1", x=16 * d, y=10 * d)
        p.turn("armL1", x=-20 * d, y=-16 * d)
        cape(p, t, 14 * d)
        feet(p)

    def die(p, t):
        fall = float(key(t, (0.12, 0), (0.62, -84), (0.72, -79), (0.82, -86)))
        buckle = float(key(t, (0, 0), (0.3, 1), (0.62, 0.25)))
        p.turn("root", x=fall, z=float(key(t, (0.1, 0), (0.7, 12))))
        p.shift("body", (0, 0.04 * H * buckle, -0.3 * H * buckle))
        p.turn("spine", x=float(key(t, (0, 0), (0.18, 16), (0.6, 6), (0.75, -4))))
        p.turn("chest", x=float(key(t, (0, 0), (0.18, 12), (0.6, 4), (0.75, -5))), z=float(key(t, (0, 0), (0.7, 10))))
        p.turn("head", x=float(key(t, (0, 0), (0.2, 22), (0.62, 26), (0.74, -12))), z=float(key(t, (0.6, 0), (0.85, 26))))
        limp = float(key(t, (0.1, 0), (0.7, 1)))
        p.turn("armR1", x=-18 * limp, y=34 * limp)
        p.turn("armR2", x=66 * limp)
        p.turn("armR3", x=m.get("drop", 0) * limp)  # what it held comes to lie on the ground
        p.turn("armL1", x=-26 * limp, y=-42 * limp)
        p.turn("armL2", x=58 * limp)
        cape(p, 0, 0)
        for s, d in (("L", 1), ("R", 0.5)):
            p.turn("leg%s1" % s, x=-46 * buckle * d - 10 * limp * d)
            p.turn("leg%s2" % s, x=62 * buckle * d + 16 * limp * d)
            p.turn("leg%s3" % s, x=20 * limp)

    s = m.get("slow", 1.0)
    clips = {"idle": (3.0 * s, idle), "walk": (m["walk_t"], walk), "run": (m["run_t"], run), "hurt": (0.42, hurt), "die": (1.2 * s, die)}
    clips.update({"strike": {"attack": (0.8 * s, strike)}, "cast": {"attack": (1.0 * s, cast)}, "slam": {"attack": (1.5, slam)}}[m["attack"]])
    if m["attack"] == "cast":
        clips["cast"] = clips["attack"]
    r.speed = {"walk": m["walk"] * r.k / (0.62 * m["walk_t"]), "run": m["run"] * r.k / (0.42 * m["run_t"])}
    return clips


GOBLIN = {"hips": (0, 0.03, 0.52), "chest": (0, -0.01, 0.72), "neck": [(0, -0.05, 0.9)], "crown": (0, -0.14, 1.1), "r": (0.15, 0.15, 0.12),
          "armR": [(-0.17, 0.0, 0.83), (-0.27, 0.05, 0.7), (-0.3, -0.16, 0.66), (-0.31, -0.24, 0.65)], "armL": [(0.17, 0.0, 0.83), (0.29, 0.02, 0.7), (0.3, -0.17, 0.62), (0.31, -0.3, 0.6)],
          "r_arm": (0.06, 0.045, 0.04), "legR": [(-0.085, 0.03, 0.5), (-0.2, -0.06, 0.3), (-0.185, 0.1, 0.085)], "legL": [(0.085, 0.03, 0.5), (0.2, -0.14, 0.31), (0.17, 0.0, 0.085)],
          "r_leg": (0.085, 0.06, 0.045), "foot": 0.12, "held": [("armR3", (-0.335, -0.08, 0.42), (-0.25, -0.31, 0.98), 0.085)],
          "moves": {"walk": 0.32, "walk_t": 0.8, "run": 0.52, "run_t": 0.5, "lift": 0.07, "drop": -85, "attack": "strike", "strike": ((-88, 22, 0), (-34, -6, 26), (-34, 24, -30, 44))}}
MAGE = dict(GOBLIN, held=[("armR3", (-0.39, 0.0, 0.05), (-0.2, -0.46, 1.5), 0.16)], moves=dict(GOBLIN["moves"], attack="cast", carry=0.15, walk_t=0.9, run_t=0.55))
SHAMAN = dict(MAGE, cape=[(0, 0.14, 0.84), (0, 0.24, 0.46), (0, 0.34, 0.06)])
SKELETON = {"hips": (0, 0.03, 0.98), "chest": (0, 0.03, 1.2), "neck": [(0, 0.0, 1.52)], "crown": (0, -0.05, 1.75), "r": (0.13, 0.15, 0.11),
            "armR": [(-0.195, 0.01, 1.43), (-0.3, 0.07, 1.17), (-0.31, -0.15, 1.04), (-0.31, -0.24, 1.02)], "armL": [(0.195, 0.01, 1.43), (0.29, 0.02, 1.16), (0.22, -0.21, 1.15), (0.2, -0.27, 1.15)],
            "r_arm": (0.045, 0.035, 0.04), "legR": [(-0.115, 0.02, 0.96), (-0.14, 0.01, 0.53), (-0.17, 0.12, 0.1)], "legL": [(0.115, 0.02, 0.96), (0.13, -0.09, 0.53), (0.14, -0.06, 0.1)],
            "r_leg": (0.06, 0.05, 0.04), "foot": 0.16, "held": [("armR3", (-0.31, -0.08, 1.0), (-0.42, -0.98, 1.42), 0.14), ("armL3", (0.21, -0.27, 1.05), (0.21, -0.27, 1.25), 0.34, 4.0)],
            "moves": {"walk": 0.5, "walk_t": 1.0, "run": 0.85, "run_t": 0.62, "lift": 0.08, "drop": 49, "attack": "strike", "carry_l": 0.25, "strike": ((-128, 18, 0), (-26, -4, 30), (-40, 22, -50, 6))}}
GUARDIAN = dict(SKELETON, held=[("armR3", (-0.31, -0.08, 1.0), (-0.42, -1.25, 1.5), 0.17), ("armL3", (0.3, -0.29, 0.75), (0.3, -0.29, 1.2), 0.36, 4.0)], cape=[(0, 0.18, 1.46), (0, 0.28, 0.85), (0, 0.4, 0.26)], moves=dict(SKELETON["moves"], slow=1.35, heavy=1.5, walk_t=1.25, run_t=0.8, walk=0.48, run=0.75))
BANDIT = {"hips": (0, 0.02, 0.96), "chest": (0, 0.02, 1.18), "neck": [(0, -0.01, 1.5)], "crown": (0, -0.04, 1.75), "r": (0.16, 0.18, 0.12),
          "armR": [(-0.215, 0.01, 1.41), (-0.33, 0.07, 1.16), (-0.33, -0.15, 1.03), (-0.33, -0.24, 1.0)], "armL": [(0.215, 0.01, 1.41), (0.335, 0.06, 1.17), (0.33, -0.13, 1.0), (0.33, -0.22, 0.98)],
          "r_arm": (0.07, 0.055, 0.045), "legR": [(-0.11, 0.02, 0.93), (-0.16, 0.0, 0.5), (-0.21, 0.14, 0.1)], "legL": [(0.11, 0.02, 0.93), (0.17, -0.12, 0.5), (0.19, -0.1, 0.1)],
          "r_leg": (0.1, 0.075, 0.06), "foot": 0.18, "held": [("armR3", (-0.345, 0.0, 0.88), (-0.29, -0.54, 1.41), 0.12), ("armL3", (0.33, -0.1, 1.0), (0.345, -0.6, 1.06), 0.07)],
          "moves": {"walk": 0.52, "walk_t": 1.0, "run": 0.95, "run_t": 0.62, "lift": 0.09, "drop": 69, "attack": "strike", "strike": ((-100, 20, 0), (-30, -4, 28), (-34, 20, -30, 30))}}
CAPTAIN = dict(BANDIT, cape=[(0, 0.1, 1.46), (0, 0.16, 0.95), (0, 0.24, 0.3)], moves=dict(BANDIT["moves"], slow=1.2, heavy=1.25, walk_t=1.1, run_t=0.68))
TREANT = {"hips": (0, 0.05, 1.05), "chest": (0, 0.02, 1.6), "neck": [(0, 0.0, 2.2)], "crown": (0, 0.0, 3.1), "r": (0.34, 0.34, 0.34),
          "armR": [(-0.32, 0.0, 2.04), (-0.64, 0.1, 1.98), (-0.95, -0.05, 1.72), (-1.0, -0.6, 1.6)], "armL": [(0.32, 0.0, 2.08), (0.62, 0.06, 1.95), (0.86, 0.02, 1.5), (0.88, -0.45, 1.0)],
          "r_arm": (0.13, 0.12, 0.12), "legR": [(-0.14, 0.05, 1.0), (-0.36, 0.02, 0.58), (-0.42, 0.2, 0.16)], "legL": [(0.14, 0.05, 1.0), (0.36, -0.2, 0.58), (0.36, -0.16, 0.16)],
          "r_leg": (0.2, 0.17, 0.16), "foot": 0.25, "moves": {"walk": 0.55, "walk_t": 1.7, "run": 0.75, "run_t": 1.1, "lift": 0.14, "attack": "slam", "heavy": 1.6, "slow": 1.6, "carry": 0.9}}


# ---------------------------------------------------------------- spider, slime

def spider(k):
    r = Rig(k)
    r.bone("body", "root", (0, -0.05, 0.57), (0, -0.2, 0.57), 0.17)
    r.bone("abdomen", "body", (0, 0.2, 0.64), (0, 0.75, 0.82), 0.28)
    r.bone("jaws", "body", (0, -0.38, 0.55), (0, -0.48, 0.38), 0.055)
    table = [((-0.2, 0.16), (0.48, -0.5), (0.62, -0.98), 1.0), ((-0.13, 0.19), (0.66, -0.2), (1.06, -0.42), 1.02),
             ((-0.04, 0.19), (0.64, 0.17), (1.06, 0.36), 0.98), ((0.05, 0.16), (0.5, 0.52), (0.74, 1.04), 1.06)]
    r.tips = {}
    for s, sx in (("L", 1), ("R", -1)):
        for i, ((y, x), (kx, ky), (fx, fy), kz) in enumerate(table):
            j = (0.06 if i % 2 else -0.05) * sx
            hip, knee, tip = A(sx * (x + 0.1), y + (ky - y) * 0.15, 0.6), A(sx * kx, ky + j, kz), A(sx * fx, fy + j, 0)
            shin = knee + (tip - knee) * 0.28 + A(sx * 0.07, 0, 0.1)
            n = "leg%s%d" % (s, i)
            r.bone(n + "a", "body", hip, knee, 0.05)
            r.bone(n + "b", n + "a", knee, shin, 0.045)
            r.bone(n + "c", n + "b", shin, tip, 0.03)
            r.tips[n] = tip * k
    return r


def spider_clips(r):
    def legs(p, off=None):
        """Knee and shin by the tip: the shin joint keeps its place above the tip, so three bones stay two."""
        for n, tip in r.tips.items():
            o, curl = (off or {}).get(n, ((0, 0, 0), 0.0))
            sx = 1 if n[3] == "L" else -1
            E = rot(y=-sx * curl)
            p.reach(n + "a", n + "b", n + "c", tip + A(*o) * r.k - E @ (tip - r.head[n + "c"]), E)

    def go(p, t, stride, duty, lift, bob):
        p.shift("body", (0.015 * wave(t), 0, bob * wave(t * 2) - 0.03))
        p.turn("body", z=2 * wave(t), y=1.5 * wave(t, 0.25))
        p.turn("abdomen", z=-4 * wave(t, -0.1), x=2 * wave(t * 2))
        off = {}
        for n in r.tips:
            i = int(n[4])
            u = (t + (0.5 if (i + (n[3] == "L")) % 2 else 0.0) + i * 0.05) % 1.0
            if u < duty:
                off[n] = ((0, -stride / 2 + stride * u / duty, 0), 0)
            else:
                v = (u - duty) / (1 - duty)
                w = v * v * (3 - 2 * v)
                off[n] = ((0, stride / 2 - stride * w, lift * math.sin(math.pi * v)), 12 * math.sin(math.pi * v))
        legs(p, off)

    def idle(p, t):
        p.shift("body", (0, 0, 0.012 * wave(t * 2)))
        p.turn("body", x=1.2 * wave(t * 2), z=2 * wave(t))
        p.turn("abdomen", x=3 * wave(t * 2, 0.2))
        p.turn("jaws", x=7 * max(0, wave(t * 4)))
        up = max(0, wave(t)) ** 3
        legs(p, {"legL0": ((0, -0.08 * up, 0.12 * up), 8 * up), "legR0": ((0, 0, 0.05 * max(0, -wave(t)) ** 3), 0)})

    def attack(p, t):
        w = key(t, (0, (0, 0)), (0.36, (1, 0)), (0.5, (0, 1)), (0.64, (0, 0.8)), (1, (0, 0)))
        up, bite = float(w[0]), float(w[1])
        p.shift("body", (0, 0.16 * up - 0.34 * bite, 0.14 * up - 0.12 * bite))
        p.turn("body", x=-24 * up + 14 * bite)
        p.turn("abdomen", x=16 * up - 8 * bite)
        p.turn("jaws", x=-34 * up + 24 * bite)
        off = {}
        for s, sx in (("L", 1), ("R", -1)):
            off["leg%s0" % s] = ((-sx * 0.1 * up, -0.12 * up - 0.36 * bite, 0.72 * up), 26 * up)
            off["leg%s1" % s] = ((0, -0.1 * up - 0.14 * bite, 0.16 * up), 0)
        legs(p, off)

    def cast(p, t):
        """The abdomen comes up and over: web or venom."""
        w = key(t, (0, (0, 0)), (0.38, (1, 0)), (0.52, (0.7, 1)), (0.66, (0.5, 0.6)), (1, (0, 0)))
        up, out = float(w[0]), float(w[1])
        p.shift("body", (0, 0.06 * up - 0.1 * out, -0.1 * up))
        p.turn("body", x=17 * up)
        p.turn("abdomen", x=34 * up + 16 * out)
        p.turn("jaws", x=-20 * up)
        legs(p)

    def hurt(p, t):
        d = float(key(t, (0, 0), (0.2, 1), (1, 0)))
        p.shift("body", (0, 0.1 * d, -0.14 * d))
        p.turn("body", x=-9 * d, y=8 * d)
        p.turn("abdomen", x=12 * d)
        legs(p)

    def die(p, t):
        roll = float(key(t, (0.1, 0), (0.5, 172), (0.6, 166), (0.7, 176)))
        lift = float(key(t, (0, 0), (0.28, 0.5), (0.5, 0.0)))
        p.turn("root", y=roll)
        p.shift("root", (0, 0, lift))
        p.turn("abdomen", x=float(key(t, (0, 0), (0.6, -14))))
        curl = float(key(t, (0.15, 0), (0.7, 1), (0.85, 0.9), (1, 1)))
        for n in r.tips:
            sx = 1 if n[3] == "L" else -1
            p.turn(n + "a", y=-sx * 26 * curl)
            p.turn(n + "b", y=sx * 62 * curl)
            p.turn(n + "c", y=sx * 44 * curl)
    r.speed = {"walk": 0.42 * r.k / (0.6 * 0.8), "run": 0.62 * r.k / (0.5 * 0.4)}
    return {"idle": (3.0, idle), "walk": (0.8, lambda p, t: go(p, t, 0.42, 0.6, 0.13, 0.01)), "run": (0.4, lambda p, t: go(p, t, 0.62, 0.5, 0.18, 0.02)),
            "attack": (0.8, attack), "cast": (1.0, cast), "hurt": (0.4, hurt), "die": (1.3, die)}


def slime(k):
    r = Rig(k)
    r.no_skin = set()
    r.bone("body", "root", (0, 0, 0), (0, 0, 0.3), 0.3)
    r.bone("top", "body", (0, 0.04, 0.38), (0, 0.06, 0.9), 0.2)
    r.bone("armL", "body", (0.3, 0, 0.42), (0.74, -0.3, 0.1), 0.1)
    r.bone("armR", "body", (-0.3, 0, 0.46), (-0.74, -0.2, 0.5), 0.1)
    return r


def slime_weights(r, prims):
    """Jelly: everything flows into everything, also what swims in it."""
    ss = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))  # noqa: E731
    out = []
    for _, P, _ in prims:
        W = np.zeros((len(P), len(r.names)))
        up = ss(0.2, 0.75, P[:, 2])
        for n, s in (("armL", 1), ("armR", -1)):
            W[:, r.names.index(n)] = ss(0.36, 0.62, P[:, 0] * s)
        arm = W.sum(1)
        W[:, r.names.index("top")] = (1 - arm) * up
        W[:, r.names.index("body")] = (1 - arm) * (1 - up)
        out.append(W)
    return out


def slime_clips(r):
    def blob(p, sq, lean=0.0, top=0.0, y=0.0, z=0.0, arms=0.0, roll=0.0):
        """sq: height against rest; the width makes up for it."""
        w = 1 / math.sqrt(max(sq, 0.05))
        p.S["body"] = (min(w, 1.7), min(w, 1.7), sq)
        p.shift("root", (0, y, z))
        p.turn("body", x=lean, y=roll)
        p.turn("top", x=top, y=roll)
        p.turn("armL", x=-arms, y=-arms * 0.4)
        p.turn("armR", x=-arms, y=arms * 0.4)

    def idle(p, t):
        blob(p, 1 + 0.045 * wave(t * 2), top=4 * wave(t), arms=5 * wave(t * 2, 0.2), roll=2 * wave(t, 0.25))

    def hop(p, t, h, stretch):
        z = h * max(0.0, math.sin(math.pi * (t - 0.28) / 0.5)) if 0.28 < t < 0.78 else 0.0
        sq = float(key(t, (0, 1), (0.2, 1 - stretch), (0.36, 1 + stretch), (0.6, 1.04), (0.78, 1.1), (0.88, 1 - stretch * 1.2), (1, 1)))
        blob(p, sq, lean=float(key(t, (0, 0), (0.2, -6), (0.4, 10), (0.75, -4), (1, 0))), top=float(key(t, (0, 0), (0.2, 8), (0.4, -14), (0.85, 12), (1, 0))),
             z=z, arms=float(key(t, (0, 0), (0.2, -12), (0.5, 34), (0.85, -8), (1, 0))))

    def attack(p, t):
        blob(p, float(key(t, (0, 1), (0.3, 0.66), (0.46, 1.25), (0.56, 0.72), (0.75, 1.06), (1, 1))), lean=float(key(t, (0, 0), (0.3, -7), (0.48, 8), (0.6, 2), (1, 0))),
             top=float(key(t, (0, 0), (0.3, -14), (0.5, 34), (1, 0))), y=float(key(t, (0, 0), (0.3, 0.1), (0.52, -0.42), (0.7, -0.3), (1, 0))),
             z=float(key(t, (0.3, 0), (0.42, 0.24), (0.52, 0))), arms=float(key(t, (0, 0), (0.3, -30), (0.48, 62), (1, 0))))

    def hurt(p, t):
        blob(p, float(key(t, (0, 1), (0.2, 0.72), (0.5, 1.12), (0.75, 0.95), (1, 1))), lean=float(key(t, (0, 0), (0.2, -14), (1, 0))), roll=float(key(t, (0, 0), (0.3, 9), (0.6, -5), (1, 0))))

    def die(p, t):
        blob(p, float(key(t, (0, 1), (0.15, 1.22), (0.45, 0.45), (0.55, 0.52), (1, 0.12))), top=float(key(t, (0, 0), (0.6, 16))), arms=float(key(t, (0, 0), (0.15, 40), (0.5, -20))))
    r.speed = {"walk": 1.0, "run": 2.2}
    return {"idle": (2.4, idle), "walk": (0.9, lambda p, t: hop(p, t, 0.22, 0.2)), "run": (0.65, lambda p, t: hop(p, t, 0.42, 0.28)), "attack": (0.9, attack), "hurt": (0.4, hurt), "die": (1.1, die)}


# id -> the rig, its clips, softness of the joints, scale. The elites are grown from the common ones (elites.scaled()).
CREATURES = {
    "wolf": (lambda: quadruped(WOLF, 1.0), quad_clips), "alpha_wolf": (lambda: quadruped(WOLF, 1.38), quad_clips),
    "bear": (lambda: quadruped(BEAR, 1.0), quad_clips), "giant_bear": (lambda: quadruped(BEAR, 1.42), quad_clips),
    "wild_boar": (lambda: quadruped(BOAR, 1.0), quad_clips), "deer": (lambda: quadruped(DEER, 1.0), quad_clips),
    "rabbit": (lambda: quadruped(RABBIT, 1.0), quad_clips),
    "forest_goblin": (lambda: biped(GOBLIN, 1.0), two_clips), "goblin_mage": (lambda: biped(MAGE, 1.0), two_clips),
    "goblin_shaman": (lambda: biped(SHAMAN, 1.16), two_clips),
    "forest_skeleton": (lambda: biped(SKELETON, 1.0), two_clips), "ancient_guardian": (lambda: biped(GUARDIAN, 1.32), two_clips),
    "forest_bandit": (lambda: biped(BANDIT, 1.0), two_clips), "bandit_captain": (lambda: biped(CAPTAIN, 1.16), two_clips), "corrupted_treant": (lambda: biped(TREANT, 1.0), two_clips),
    "blighted_treant": (lambda: biped(TREANT, 1.0), two_clips), "elder_treant": (lambda: biped(TREANT, 1.36), two_clips),
    "corrupted_guardian": (lambda: __import__("guardian_rig").rig(), lambda r: __import__("guardian_rig").clips(r)),
    "giant_spider": (lambda: spider(1.0), spider_clips), "forest_slime": (lambda: slime(1.0), slime_clips),
}
SOFT = {"bandit_captain": 0.012, "deer": 0.014, "wolf": 0.02, "alpha_wolf": 0.02, "rabbit": 0.012, "corrupted_treant": 0.07, "blighted_treant": 0.07, "elder_treant": 0.09, "bear": 0.06, "giant_bear": 0.06, "wild_boar": 0.04, "forest_skeleton": 0.012, "ancient_guardian": 0.015, "corrupted_guardian": 0.08}


# ---------------------------------------------------------------- the file

def read(path):
    g = json.load(open(path))
    old = {i for i, b in enumerate(g["buffers"]) if b.get("uri", "").endswith("_rig.bin")}
    if old:  # take the last rig out
        views = [i for i, v in enumerate(g["bufferViews"]) if v["buffer"] not in old]
        accs = [i for i, a in enumerate(g["accessors"]) if a["bufferView"] in views]
        assert views == list(range(len(views))) and accs == list(range(len(accs)))
        g["bufferViews"], g["accessors"], g["buffers"] = g["bufferViews"][:len(views)], g["accessors"][:len(accs)], g["buffers"][:1]
        for p in g["meshes"][0]["primitives"]:
            p["attributes"] = {k: v for k, v in p["attributes"].items() if not k.startswith(("JOINTS", "WEIGHTS"))}
    for k in ("skins", "animations"):
        g.pop(k, None)
    name = os.path.basename(path)[:-5]
    g["nodes"] = [{"mesh": 0, "name": name}]
    g["scenes"] = [{"name": "Scene", "nodes": [0]}]
    data = open(os.path.join(os.path.dirname(path), g["buffers"][0]["uri"]), "rb").read()

    def acc(i, n, t):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        return np.frombuffer(data, t, a["count"] * n, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, n)
    prims = []
    for p in g["meshes"][0]["primitives"]:
        P = acc(p["attributes"]["POSITION"], 3, np.float32).astype(float)
        F = acc(p["indices"], 1, {5121: np.uint8, 5123: np.uint16, 5125: np.uint32}[g["accessors"][p["indices"]]["componentType"]]).reshape(-1, 3).astype(int)
        prims.append((g["materials"][p["material"]]["name"], np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1), F))
    return g, prims


def rig(cid, folder=OUT):
    path = os.path.join(folder, cid + ".gltf")
    g, prims = read(path)
    make, clips_of = CREATURES[cid]
    r = make()
    W = slime_weights(r, prims) if cid == "forest_slime" else skin(r, prims, SOFT.get(cid, 0.03))
    if hasattr(r, "own"):
        W = r.own(r, prims, W)
    clips = clips_of(r)
    blob = bytearray()

    def add(a, kind, target=None, bounds=False):
        while len(blob) % 4:
            blob.append(0)
        v = {"buffer": 1, "byteOffset": len(blob), "byteLength": a.nbytes}
        if target:
            v["target"] = target
        g["bufferViews"].append(v)
        x = {"bufferView": len(g["bufferViews"]) - 1, "componentType": {"float32": 5126, "uint8": 5121}[a.dtype.name], "count": len(a), "type": kind}
        if bounds:
            x["min"], x["max"] = np.atleast_1d(a.min(0)).tolist(), np.atleast_1d(a.max(0)).tolist()
        g["accessors"].append(x)
        blob.extend(a.tobytes())
        return len(g["accessors"]) - 1
    Y = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)  # to glTF: y up, +z forward
    for p, w in zip(g["meshes"][0]["primitives"], W):
        j, v = strongest(w)
        p["attributes"]["JOINTS_0"], p["attributes"]["WEIGHTS_0"] = add(j, "VEC4", 34962), add(v, "VEC4", 34962)
    node = {n: i + 1 for i, n in enumerate(r.names)}
    for n in r.names:
        q = r.parent[n]
        g["nodes"].append({"name": n, "translation": (Y @ (r.head[n] - (r.head[q] if q else 0))).tolist()})
    for n in r.names:
        kids = [node[m] for m in r.names if r.parent[m] == n]
        if kids:
            g["nodes"][node[n]]["children"] = kids
    ibm = np.tile(np.eye(4, dtype=np.float32), (len(r.names), 1, 1))
    for i, n in enumerate(r.names):
        ibm[i, 3, :3] = -(Y @ r.head[n])  # column major
    g["skins"] = [{"name": cid, "joints": [node[n] for n in r.names], "skeleton": node["root"], "inverseBindMatrices": add(ibm.reshape(-1, 16), "MAT4")}]
    g["nodes"][0]["skin"] = 0
    g["scenes"][0]["nodes"] = [0, node["root"]]
    g["animations"] = []
    # A thinned body to find the ground with; carried things may dip into it.
    body = [(P, w) for (name, P, _), w in zip(prims, W) if name not in ("fur", "leaf")]
    BP, BW = np.concatenate([b[0] for b in body])[::7], np.concatenate([b[1] for b in body])[::7]
    free = np.ones(len(BP), bool)
    for bone, *_ in r.held:
        free &= BW[:, r.names.index(bone)] < 0.99
    BP, BW = BP[free], BW[free]
    for name, (length, fn) in clips.items():
        count = max(2, round(length * FPS)) + 1
        times = np.linspace(0, length, count, dtype=np.float32)
        Q, T, S = {n: [] for n in r.names}, {n: [] for n in r.names}, {n: [] for n in r.names}
        for f in range(count):
            p = Pose(r)
            fn(p, f / (count - 1))
            if name == "die" and cid != "forest_slime":
                G = p.globals()
                z = sum(BW[:, i] * ((BP - r.head[n]) @ G[n][0].T + G[n][1])[:, 2] for i, n in enumerate(r.names))
                low = np.percentile(z, 1.5)
                drop = -low if f > count * 0.45 else max(0.0, -low)
                p.T["root"] = np.asarray(p.T.get("root", np.zeros(3)), float) + A(0, 0, drop)
            for n in r.names:
                q = quat(Y @ p.R.get(n, I3) @ Y.T)
                if Q[n] and q @ Q[n][-1] < 0:
                    q = -q
                Q[n].append(q)
                h = r.head[n] - (r.head[r.parent[n]] if r.parent[n] else 0)
                T[n].append(Y @ (h + p.T.get(n, 0.0)))
                s = p.S.get(n, (1, 1, 1))
                S[n].append((s[0], s[2], s[1]))
        tt = add(times, "SCALAR", bounds=True)
        an = {"name": name, "samplers": [], "channels": []}
        for n in r.names:
            for what, vals, kind, rest in (("rotation", Q[n], "VEC4", (0, 0, 0, 1)), ("translation", T[n], "VEC3", T[n][0]), ("scale", S[n], "VEC3", (1, 1, 1))):
                a = np.array(vals, np.float32)
                moving = what == "translation" and n in ("root", "body")
                if what != "rotation" and not moving and np.abs(a - np.array(rest)).max() < 1e-5:
                    continue
                an["samplers"].append({"input": tt, "output": add(a, kind), "interpolation": "LINEAR"})
                an["channels"].append({"sampler": len(an["samplers"]) - 1, "target": {"node": node[n], "path": what}})
        g["animations"].append(an)
    g["buffers"].append({"uri": cid + "_rig.bin", "byteLength": len(blob)})
    open(os.path.join(folder, cid + "_rig.bin"), "wb").write(bytes(blob))
    g["asset"]["extras"] = {"rig": hashlib.md5(bytes(blob)).hexdigest()}  # Godot looks only at this file to see a change
    json.dump(g, open(path, "w"), separators=(",", ":"))
    print("RIG %-17s %2d bones, %d clips, %4d kB, walk %.2f m/s, run %.2f m/s" % (cid, len(r.names), len(clips), len(blob) // 1024, r.speed["walk"], r.speed["run"]))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for c in next((a[5:].split(",") for a in argv if a.startswith("only=")), list(CREATURES)):
        rig(c)


if __name__ == "__main__":
    main()

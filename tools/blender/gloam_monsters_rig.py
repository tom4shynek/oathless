"""Bones, weights and movements of the Gloamfields' monsters (gloam_monsters.py), on top of creatures_rig.py. The clips have the names of the
forest counterparts: scarecrow and effigy = treants, pumpkin head = blighted treant, crawler = spider (with cast), mandrake = slime.
More: field_scarecrow has `lurk` (loop, an ordinary scarecrow) and `wake` (from lurk into idle).

Weights are told part by part (r.rules): the finished file remembers which vertex is of which part, the detailed model has its parts still apart."""
import hashlib
import json
import math
import os

import numpy as np

import creatures_rig as K
from creatures_rig import A, key, wave
from plains_monsters_rig import among, lay, partly, plumb, ss  # noqa: F401

I3 = np.eye(3)
FACES = {"field_scarecrow": ((0, -0.1, 1.9), 0.36), "harvest_effigy": ((0, -0.4, 3.7), 0.6), "pumpkin_head": ((0, -0.3, 2.1), 0.4), "gourd_crawler": ((0, -0.5, 0.65), 0.5), "mandrake": ((0, -0.05, 0.5), 0.2)}


# ---------------------------------------------------------------- weights told by hand

def share(r, n, **w):
    """Weights from arrays: bone=share. They are made to add up to one."""
    W = np.zeros((n, len(r.names)))
    for b, v in w.items():
        W[:, r.names.index(b)] += v
    return W / np.maximum(W.sum(1), 1e-6)[:, None]


def weigh(r, parts):
    """parts: [(name, points, vertices of one lock or 0)] -> weights of each. A rule is a bone's name, a function (r, P) -> weights, or
    ('like', part names): each lock or vertex takes what the nearest point of those parts has."""
    out = [None] * len(parts)
    late = []
    for i, (name, P, lock) in enumerate(parts):
        rule = r.rules.get(name)
        if rule is None:
            rule = next(v for k, v in r.rules.items() if k.endswith("*") and name.startswith(k[:-1]))
        if isinstance(rule, str):
            out[i] = share(r, len(P), **{rule: np.ones(len(P))})
        elif isinstance(rule, tuple):
            late.append((i, rule[1:]))
        else:
            Q = np.repeat(P.reshape(-1, lock, 3)[:, :2].mean(1), lock, 0) if lock and not getattr(rule, "each", False) else P
            out[i] = rule(r, Q)
    for i, names in late:
        _, P, lock = parts[i]
        src = [j for j, p in enumerate(parts) if p[0] in names]
        Q, W = np.concatenate([parts[j][1] for j in src]), np.concatenate([out[j] for j in src])
        if len(Q) > 9000:
            k = np.random.default_rng(1).choice(len(Q), 9000, False)
            Q, W = Q[k], W[k]
        S_ = P.reshape(-1, lock, 3)[:, :2].mean(1) if lock else P
        best = np.concatenate([np.linalg.norm(S_[a:a + 400][:, None] - Q[None], axis=2).argmin(1) for a in range(0, len(S_), 400)])
        w = W[best]
        out[i] = np.repeat(w, lock, 0) if lock else w
    return out


def each(fn):
    """The rule looks at every vertex of a lock, not only at its root."""
    fn.each = True
    return fn


def posed(r, p, P, W):
    G = p.globals()
    out = np.zeros_like(P, dtype=float)
    for i, n in enumerate(r.names):
        w = W[:, i]
        on = w > 1e-4
        if on.any():
            out[on] += w[on, None] * ((P[on] - r.head[n]) @ G[n][0].T + G[n][1])
    return out


# ---------------------------------------------------------------- small tools for movement

def jolt(t, *keys, snap=0.4):
    """Like key(), but it moves as something hung on strings: a jerk at the start of every stretch, a little too far, then still."""
    if t <= keys[0][0]:
        return np.asarray(keys[0][1], float)
    f = lambda u: 1 - math.exp(-5.5 * u) * math.cos(7.5 * u)  # noqa: E731
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t <= b:
            u = min((t - a) / ((b - a) * snap) * 0.6, 1.0 / snap * 0.6)
            return np.asarray(va, float) + (np.asarray(vb, float) - np.asarray(va, float)) * (f(u) / f(0.6 / snap))
    return np.asarray(keys[-1][1], float)


def foot(u, stride, duty, lift, out=0.0):
    """Where a foot is at the share u of its step (0 = set down in front) -> ((x, y, z), how far through the air 0..1 or -1)."""
    u %= 1.0
    if u < duty:
        return A(0, -stride / 2 + stride * u / duty, 0), -1.0
    v = (u - duty) / (1 - duty)
    w = v * v * (3 - 2 * v)
    return A(out * math.sin(math.pi * v), stride / 2 - stride * w, lift * math.sin(math.pi * v)), v


def turn_to(a, b):
    """The smallest turn that brings direction a to b."""
    a, b = K.unit(a), K.unit(b)
    v = np.cross(a, b)
    c = float(a @ b)
    X = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return I3 + X + X @ X / max(1 + c, 1e-6)


def more(p, n, x=0.0, y=0.0, z=0.0):
    p.R[n] = p.R.get(n, I3) @ K.rot(x, y, z)


# ---------------------------------------------------------------- the scarecrow: modelled hanging on its cross

SCARE = {"bar": (0, 0.07, 1.6), "el": 0.5, "wr": 0.9, "head": (0.0, -0.085, 1.875), "tilt": -8, "hipR": (-0.075, 0.02, 0.96), "hipL": (0.095, 0.02, 0.95), "knee": (0.125, -0.03, 0.55), "ankle": (0.13, 0.0, 0.085), "peg": (-0.05, 0.03, 0.0)}


def scarecrow():
    c = SCARE
    r = K.Rig(1.0)
    r.bone("body", "root", (0, 0.02, 1.0), (0, 0.02, 1.01), 0.13)
    r.bone("chest", "body", (0, 0.02, 1.2), (0, 0.02, 1.55), 0.14)
    r.bone("bar", "chest", c["bar"], A(*c["bar"]) + A(0, 0, 0.1), 0.05)
    r.bone("head", "chest", (0, 0.0, 1.67), (0, -0.1, 2.0), 0.12)
    r.bone("hat", "head", A(*c["head"]) + A(0, 0.035, 0.11), A(*c["head"]) + A(0, 0.05, 0.3), 0.1)
    r.bone("eye", "head", A(*c["head"]) + A(-0.054, -0.1, 0.006), A(*c["head"]) + A(-0.05, -0.115, 0), 0.02)
    r.bone("rag", "chest", (0.07, -0.13, 1.62), (0.12, -0.19, 1.3), 0.02)
    y, z = c["bar"][1:]
    for s, sx in (("L", 1), ("R", -1)):
        r.chain("bar", ["fore" + s, "hand" + s], [A(sx * c["el"], y, z), A(sx * c["wr"], y, z), A(sx * (c["wr"] + 0.3), y, z)], (0.06, 0.05))
        r.bone("tail" + s, "body", (sx * 0.12, -0.02, 1.02), (sx * 0.2, -0.05, 0.45), 0.05)
    r.bone("tailB", "body", (0, 0.13, 1.02), (0, 0.28, 0.45), 0.05)
    r.bone("legR", "body", c["hipR"], c["peg"], 0.05)
    r.bone("peg", "legR", c["hipR"], c["peg"], 0.04)
    r.chain("body", ["legL1", "legL2", "legL3"], [c["hipL"], c["knee"], c["ankle"], (0.13, -0.1, 0.02)], (0.08, 0.05, 0.05))
    r.held = [("handL", A(0.9, y, z), A(1.3, y, z), 0.5), ("handR", A(-0.9, y, z), A(-1.3, y, z), 0.5)]

    def coat(r, P):
        x, y, z = P.T
        n = len(P)
        b = ss(0.1, 0.19, np.abs(x)) * ss(1.44, 1.56, z)
        ch = ss(1.05, 1.32, z)
        t = ss(1.02, 0.72, z)
        a = np.abs(np.arctan2(x, -(y - 0.03)))
        back = ss(1.7, 2.7, a) * t
        left = (x > -0.02) * (t - back)
        right = (x <= -0.02) * (t - back)
        return share(r, n, bar=b, chest=(1 - b) * ch, body=(1 - b) * (1 - ch) * (1 - t), tailL=(1 - ch) * left, tailR=(1 - ch) * right, tailB=(1 - ch) * back)

    def breech(r, P):
        on = (P[:, 0] < 0) * ss(0.98, 0.86, P[:, 2])
        return share(r, len(P), legR=on, body=1 - on)

    def scarf(r, P):
        on = ss(1.63, 1.52, P[:, 2]) * (P[:, 1] < -0.1)
        return share(r, len(P), rag=on, chest=1 - on)
    r.rules = {"coat": coat, "breech": breech, "scarf": scarf, "bar": "bar", "lash": "bar", "upL": "bar", "upR": "bar", "st_bar": "bar", "st_elL": "bar", "st_elR": "bar", "eye": "eye", "eye_halo": "eye", "belt": "body", "st_chest": "chest",
               "thigh": "legL1", "st_knee": "legL1", "shin": "legL2", "shintie": "legL2", "st_ankle": "legL2", "foot": "legL3", "peg": "peg", "st_hipR": "legR"}
    for s in "LR":
        r.rules.update({k + s: b + s for k, b in (("fore", "fore"), ("st_fe", "fore"), ("st_wr", "fore"), ("haft", "hand"), ("blade", "hand"), ("tie", "hand"))})
    r.rules.update({n: "head" for n in ("head", "stitches", "button", "cord", "st_neck", "st_face")})
    r.rules.update({"hat": "hat", "st_hat": "hat"})
    return r


def scarecrow_clips(r):
    c = SCARE
    PEG, HIP = A(*c["peg"]), A(*c["hipR"])
    ANK = A(*c["ankle"])
    OUT = {"L": ((1, 0, 0), (0, 0, -1)), "R": ((-1, 0, 0), (0, 0, -1))}  # stretched on the cross: where the arm points, where the blade falls

    def legs(p, R=(0, 0, 0), L=(0, 0, 0), toe=0.0, plant=1.0):
        """The pole reaches its point on the ground by sliding in the breeches; the twig leg has a knee."""
        G, o = p.globals()["body"]
        hip = o + G @ (HIP - r.head["body"])
        tip = PEG + A(*R)
        d = tip - hip
        Rw = turn_to(PEG - HIP, d)
        p.R["legR"] = G.T @ Rw
        slide = np.linalg.norm(d) - np.linalg.norm(PEG - HIP)
        p.T["peg"] = K.unit(PEG - HIP) * slide
        p.reach("legL1", "legL2", "legL3", ANK + A(*L), K.rot(x=toe))

    def arm(p, s, to, blade, f=1.0, wrist=(0, 0, 0)):
        lay(p, "fore" + s, *OUT[s], to, blade, f)
        if any(wrist):
            p.turn("hand" + s, *wrist)

    def tails(p, back=0.0, sway=0.0, side=0.0):
        p.turn("tailB", x=back + sway * 0.6, y=side)
        p.turn("tailL", x=back * 0.7 + sway, y=side - 1.5)
        p.turn("tailR", x=back * 0.7 - sway, y=side + 1.5)

    def eye(p, k):
        k = max(k, 0.002)
        p.S["eye"] = (k, k, k)

    HANG = {"L": ((0.32, -0.34, -1), (0.1, -1, 0.1)), "R": ((-0.36, -0.42, -1), (0.1, -1, 0.1))}

    def hang(s, swing=0.0, out=0.0):
        """The arm hanging from its elbow: swing forward, out to the side."""
        sx = 1 if s == "L" else -1
        a, b = HANG[s]
        return (A(*a) + A(sx * out, -swing, 0.25 * abs(swing)), A(*b) + A(0, 0, -swing))

    def stance(p, t, dz=0.0, lean=0.0, look=(0, 0, 0), bar=(0, 0, 0), roll=0.0, x=0.0, y=0.0):
        p.shift("body", (x, y, -0.05 + dz))
        p.turn("body", x=6 + lean, y=3 + roll)
        p.turn("chest", x=13 + lean, y=3)
        p.turn("bar", x=bar[0], y=-17 + bar[1], z=bar[2])
        p.turn("head", x=-21 - lean * 1.2 + look[0], y=9 + look[1], z=look[2])

    def idle(p, t):
        look = jolt(t, (0.06, (0, 0, 0)), (0.3, (3, 13, -20)), (0.42, (9, -16, -14)), (0.62, (-4, 6, 24)), (0.78, (5, 14, 10)), (1.0, (0, 0, 0)))
        sh = float(jolt(t, (0.28, 0), (0.5, 1), (0.66, 1), (0.9, 0)))
        stance(p, t, 0.006 * wave(t * 2), 1.2 * wave(t * 2, 0.1), look, (0, 5 * sh + 1.5 * wave(t), 5 * sh + 2 * wave(t, 0.2)), 1.6 * wave(t), 0.012 * wave(t))
        for s, ph in (("L", 0.0), ("R", 0.17)):
            tw = float(jolt(t, (0.4 + ph, 0), (0.55 + ph, 1), (0.8, 0)))
            arm(p, s, *hang(s, 0.09 * wave(t * 2, ph) + 0.25 * tw, 0.05 * wave(t, ph)), wrist=(0, 0, (8 if s == "L" else -8) * tw))
        p.turn("rag", x=-3 + 4 * wave(t * 2, 0.3), y=4 * wave(t, 0.1))
        tails(p, 2 + 2 * wave(t * 2), 1.5 * wave(t, 0.3), 2 * wave(t))
        legs(p, (0, 0, 0), (0.06, -0.07, 0))
        eye(p, 1.0 + 0.1 * wave(t * 5))

    def go(p, t, stride, duty, lift, run):
        a, _ = foot(t, stride, duty, lift * 0.6, -0.11)          # the pole: carried round in a half circle
        b, v = foot(t + 0.5, stride, duty, lift, 0.03)
        toe = 26 * math.sin(math.pi * v) if v >= 0 else 0
        # it falls on to the twig leg and vaults over the pole
        drop = float(key(t, (0, -0.02), (0.25, 0.025), (0.46, -0.01), (0.6, -0.085), (0.75, -0.03), (0.92, 0.0), (1, -0.02)))
        side = wave(t, 0.02)
        k = 1.0 if not run else 0.7
        snap = float(jolt(t, (0.0, -1), (0.5, 1), (1.0, -1)))
        stance(p, t, drop - 0.012 - (0.05 if run else 0), (13 if run else 3), (float(jolt(t, (0.08, 6), (0.58, -8), (1.08, 6))) * k, 12 * snap * k, -9 * snap * k), (0, 7 * side * k, 17 * snap * k), -7 * side * k, -0.03 * side)
        for s, sg in (("L", 1), ("R", -1)):
            sw = 0.42 * sg * wave(t, 0.13)
            if run:  # it comes with its arms stretched out again
                f = 0.5 + 0.5 * wave(t * 2, 0.1 if sg > 0 else 0.35)
                arm(p, s, (sg * 1.0, 0.25 - 0.25 * f, 0.12 + 0.28 * f), (0.0, -0.7, -0.75))
            else:
                arm(p, s, *hang(s, sw + 0.1, 0.12 + 0.1 * wave(t, 0.3)))
        p.turn("rag", x=(-16 if run else -5) + 7 * wave(t * 2, 0.2), y=6 * wave(t, 0.1))
        tails(p, (20 if run else 6) + 4 * wave(t * 2, 0.3), 8 * wave(t, 0.1), 4 * wave(t, 0.4))
        legs(p, a, b + A(0.05, 0, 0), toe)
        eye(p, 1.0)

    def attack(p, t):
        """The whole cross swings round: the great sickle comes over and across, the other follows."""
        w = key(t, (0, (0, 0)), (0.34, (1, 0)), (0.47, (0, 1)), (0.64, (0, 1)), (1, (0, 0)))
        up, cut = float(w[0]), float(w[1])
        yaw = float(key(t, (0, 0), (0.34, -46), (0.4, -44), (0.52, 62), (0.64, 70), (1, 0)))
        stance(p, t, -0.02 * up - 0.09 * cut, -9 * up + 13 * cut, (4 * up - 4 * cut, -14 * up + 16 * cut, 28 * up - 34 * cut), (4 * cut, 22 * up - 9 * cut, yaw), 5 * up, 0.0, 0.07 * up - 0.22 * cut)
        p.turn("body", x=6 - 6 * up + 9 * cut, y=3, z=yaw * 0.22)
        hR, hL = hang("R"), hang("L")
        d = key(t, (0, tuple(hR[0])), (0.3, (-1.0, 0.7, 1.0)), (0.4, (-1.0, 0.3, 0.95)), (0.49, (-0.55, -1.0, 0.0)), (0.6, (0.75, -0.75, -0.45)), (0.7, (0.75, -0.7, -0.5)), (1, tuple(hR[0])))
        b = key(t, (0, tuple(hR[1])), (0.3, (-0.3, -1.0, 0.5)), (0.42, (-0.2, -1, 0.1)), (0.5, (0.8, -0.5, -0.5)), (0.64, (0.6, 0.7, -0.4)), (1, tuple(hR[1])))
        arm(p, "R", d, b)
        d = key(t, (0, tuple(hL[0])), (0.32, (0.9, -0.5, 0.1)), (0.5, (1.0, 0.5, 0.35)), (0.66, (0.9, 0.7, 0.2)), (1, tuple(hL[0])))
        b = key(t, (0, tuple(hL[1])), (0.32, (0, -0.4, -1)), (0.6, (0.4, -1, -0.3)), (1, tuple(hL[1])))
        arm(p, "L", d, b)
        p.turn("rag", x=-20 * cut, z=-20 * cut)
        tails(p, 10 * cut, 14 * cut - 10 * up, 10 * cut)
        f = float(key(t, (0.3, 0), (0.47, -1), (0.7, -1), (1, 0)))
        hop = float(key(t, (0.28, 0), (0.38, 1), (0.48, 0)))
        legs(p, (0, 0, 0), (0.06, -0.07 + 0.3 * f, 0.12 * hop), 12 * hop)
        eye(p, 1 + 0.5 * up + 0.3 * cut)

    def hurt(p, t):
        d = float(key(t, (0, 0), (0.2, 1), (1, 0)))
        q = float(jolt(t, (0, 0), (0.45, 1), (1, 0)))
        stance(p, t, -0.03 * d, -14 * d, (-14 * d, 22 * q, 26 * q), (0, 16 * q, -26 * q), -6 * d, 0.02 * d, 0.1 * d)
        for s, sg in (("L", 1), ("R", -1)):
            arm(p, s, *hang(s, 0.7 * q, 0.9 * q))
        tails(p, -10 * d, 6 * d)
        p.turn("rag", x=-20 * d)
        legs(p, (0, 0, 0), (0.06, -0.07, 0))
        eye(p, 1 - 0.6 * d)

    def crossed(p, t, still=1.0):
        """An ordinary scarecrow: it hangs on its cross, the wind stirs it a little."""
        b = wave(t) * still
        p.shift("body", (0, 0, 0.0))
        p.turn("body", y=0.5 * b, x=0.4 * wave(t, 0.3) * still)
        p.turn("chest", x=2, y=-1)
        p.turn("bar", y=-4 + 0.4 * b)
        p.turn("head", x=24 + 0.8 * wave(t * 2, 0.2) * still, y=10 + 0.8 * b, z=8)
        for s in "LR":
            sx = 1 if s == "L" else -1
            p.turn("fore" + s, y=sx * (3 + 0.8 * wave(t, 0.2 * sx) * still), z=sx * 1.0)
            p.turn("hand" + s, y=sx * 1.5 * wave(t * 2, 0.15 * sx) * still, x=2.0 * wave(t, 0.1 + 0.2 * sx) * still)
        p.turn("rag", x=1.5 * wave(t * 2) * still, y=2 * b)
        tails(p, 1 + 1.2 * wave(t * 2, 0.1) * still, 0.8 * wave(t, 0.4) * still, 1.2 * b)
        legs(p, (0.0, 0, 0), (0.012, 0.02 + 0.006 * b, 0.02), 24)
        eye(p, 0.0)

    def between(p, fa, fb, f):
        """Pose fa where f = 0, fb where f = 1; f may differ from bone to bone."""
        a, b = K.Pose(r), K.Pose(r)
        fa(a)
        fb(b)
        for n in r.names:
            g = f(n)
            Ra, Rb = a.R.get(n, I3), b.R.get(n, I3)
            p.R[n] = Ra @ partly(Ra.T @ Rb, g)
            p.T[n] = np.asarray(a.T.get(n, A(0, 0, 0)), float) * (1 - g) + np.asarray(b.T.get(n, A(0, 0, 0)), float) * g

    def wake(p, t):
        """The eye lights; the head comes up in jerks; one arm falls loose, then the other; the twig leg takes the ground."""
        at = lambda a, b: float(jolt(t, (a, 0), (b, 1), snap=0.55))  # noqa: E731
        when = {"foreL": at(0.34, 0.6), "handL": at(0.34, 0.6), "foreR": at(0.5, 0.78), "handR": at(0.5, 0.78), "head": 0.55 * at(0.12, 0.34) + 0.45 * at(0.6, 0.85), "bar": 0.5 * at(0.34, 0.55) + 0.5 * at(0.52, 0.8)}
        slow = float(key(t, (0.45, 0), (0.85, 1)))
        between(p, lambda q: crossed(q, 0.0), lambda q: idle(q, 0.0), lambda n: when.get(n, slow))
        sh = float(key(t, (0.1, 0), (0.2, 1), (0.8, 0.6), (0.95, 0)))
        more(p, "head", y=3.5 * sh * wave(t * 9), z=4 * sh * wave(t * 7))
        more(p, "bar", y=2.5 * sh * wave(t * 8, 0.2), z=3 * sh * wave(t * 5))
        for s, a in (("L", 0.36), ("R", 0.52)):  # they swing out
            u = max(t - a, 0) / 0.4
            more(p, "fore" + s, y=(1 if s == "L" else -1) * 26 * math.exp(-3.5 * u) * math.sin(u * 13) * (u > 0) * (1 if t < 0.999 else 0))
        L0, L1 = A(0.012, 0.02, 0.02), A(0.06, -0.07, 0)
        f = float(key(t, (0.4, 0), (0.62, 1)))
        lift = 0.13 * math.sin(math.pi * f)
        legs(p, (0, 0, 0), L0 * (1 - f) + L1 * f + A(0, 0, lift), 24 * (1 - f))
        eye(p, float(key(t, (0.04, 0), (0.12, 1.3), (0.16, 0.3), (0.22, 1.1), (0.3, 1.0))))

    def die(p, t):
        """It is flung back on to its cross, the light goes out, and it topples over like a post."""
        st = float(jolt(t, (0.0, 0), (0.3, 1), snap=0.5))
        fall = float(key(t, (0.3, 0), (0.44, -14), (0.68, -90), (0.75, -84), (0.83, -89)))
        between(p, lambda q: idle(q, 0.0), lambda q: crossed(q, 0.0, 0), lambda n: st)
        limp = float(key(t, (0.6, 0), (0.9, 1)))
        p.turn("root", x=fall, z=5 * float(key(t, (0.3, 0), (0.7, 1))))
        p.turn("head", x=24 * st * (1 - limp) - 4 * limp, y=10 + 14 * limp, z=8 + 30 * limp)
        off = float(key(t, (0.52, 0), (0.78, 1)))  # the hat flies off and comes to lie behind its head
        roll = float(key(t, (0.52, 0), (0.76, 1), (0.84, 0.93), (0.92, 1)))
        if off > 0:
            G, o = p.globals()["head"]
            lie = K.rot(x=fall).T  # the world's upright, seen from the falling body
            p.R["hat"] = partly(G.T @ K.rot(x=fall) @ lie @ K.rot(x=9, y=6, z=40), roll)
            p.T["hat"] = G.T @ (K.rot(x=fall) @ A(0.16 * off, -0.11 * off - 0.25 * math.sin(math.pi * off), 0.55 * off))
        p.turn("chest", x=2 * (1 - limp) - 2 * limp)
        p.turn("foreL", y=3 - 24 * limp, z=1)
        p.turn("foreR", y=-3 - 42 * limp, z=-1)
        p.T["legR"] = A(0, 0, 0)
        p.R["legR"] = K.rot(y=3 * limp)
        p.T["peg"] = A(0, 0, 0)
        p.turn("legL1", x=-6 * limp, y=-16 * limp)
        p.turn("legL2", x=14 * limp)
        p.turn("legL3", x=20)
        tails(p, -2 - 3 * limp, 0, 3 * limp)
        p.turn("rag", x=10 * limp, y=-20 * limp)
        eye(p, float(key(t, (0.0, 1), (0.1, 1.6), (0.3, 0.2), (0.36, 0.7), (0.42, 0))))
    r.speed = {"walk": 0.46 / (0.62 * 1.3), "run": 0.8 / (0.46 * 0.62)}
    clips = {"idle": (4.6, idle), "walk": (1.3, lambda p, t: go(p, t, 0.46, 0.62, 0.12, False)), "run": (0.62, lambda p, t: go(p, t, 0.8, 0.46, 0.17, True)), "attack": (1.15, attack), "hurt": (0.45, hurt),
             "lurk": (6.0, crossed), "wake": (1.9, wake)}

    def hat(p, t, name):  # a hair's breadth of movement, so that every clip says where the hat is and none keeps it where `die` left it
        p.T["hat"] = A(0, 0, 3e-4 * wave(t))
    return dict(loose(clips, hat), die=(1.7, die))


# ---------------------------------------------------------------- the effigy

EFFIGY = {"hips": (0, 0.06, 1.78), "chest": (0, 0.06, 2.1), "neck": [(0, 0.0, 3.46)], "crown": (0, -0.2, 4.3), "r": (0.3, 0.5, 0.3), "head": (0, -0.14, 3.88),
          "armR": [(-0.82, 0.03, 3.24), (-1.2, 0.08, 2.5), (-1.24, -0.2, 1.78), (-1.24, -0.34, 1.3)], "armL": [(0.84, 0.03, 3.34), (1.2, 0.1, 2.6), (1.24, -0.1, 1.86), (1.24, -0.2, 1.36)],
          "r_arm": (0.15, 0.14, 0.1), "legR": [(-0.3, 0.06, 1.72), (-0.4, -0.08, 0.98), (-0.43, 0.1, 0.16)], "legL": [(0.3, 0.06, 1.72), (0.38, -0.12, 0.98), (0.4, 0.02, 0.16)], "r_leg": (0.2, 0.17, 0.14), "foot": 0.35,
          "moves": {"walk": 0.95, "walk_t": 2.1, "run": 1.25, "run_t": 1.3, "lift": 0.24, "attack": "slam", "heavy": 1.7, "slow": 1.7, "carry": 0.9}}


def limbs_told(r, legs=("thigh", "shank", "foot"), arms=("upper", "lower", "hand")):
    for s in "LR":
        for i in range(3):
            r.rules[legs[i] + s] = "leg%s%d" % (s, i + 1)
            r.rules[arms[i] + s] = "arm%s%d" % (s, i + 1)


def effigy():
    c = EFFIGY
    r = K.biped(c, 1.0)
    for n, q, a, b in (("ragR", "chest", (-0.92, -0.2, 3.3), (-0.95, -0.27, 2.5)), ("ragL", "chest", (0.98, -0.22, 3.42), (0.98, -0.28, 2.72)), ("ragB", "hips", (0.12, -0.32, 2.02), (0.13, -0.38, 1.18)), ("doll", "chest", (0.02, 0.1, 3.4), (0.02, 0.1, 2.8)),
                       ("skirtF", "hips", (0, -0.2, 2.0), (0, -0.4, 1.3)), ("skirtB", "hips", (0, 0.3, 2.0), (0, 0.5, 1.3))):
        r.bone(n, q, a, b, 0.05)

    def skirt(r, P):  # the straw goes with the legs a little
        x, y, z = P.T
        d = ss(2.0, 1.3, z)
        f, b = d * 0.75 * ss(0.0, -0.25, y), d * 0.75 * ss(0.12, 0.35, y)
        sl, sr = d * 0.4 * ss(0.0, 0.25, x), d * 0.4 * ss(0.0, -0.25, x)
        return share(r, len(P), skirtF=f, skirtB=b, legL1=sl * (1 - f - b), legR1=sr * (1 - f - b), hips=np.clip(1 - f - b - (sl + sr) * (1 - f - b), 0, 1))
    r.rules = {"skirt": each(skirt), "pelvis": "hips", "cage": "chest", "board": "chest", "wax": "chest", "flames": "chest", "backmat": "chest", "doll": "doll", "skep": "head", "head_*": "head", "crown": "head", "sheafL": "chest", "sheafR": "chest", "st_sheafL": "chest", "st_sheafR": "chest",
               "st_head": "head", "tie_chest": "chest", "tie_body": "hips", "ragR": "ragR", "ragL": "ragL", "ragB": "ragB", "ragC": "ragB"}
    for s in "LR":
        for q in ("arm%s1", "arm%s2", "leg%s1", "leg%s2"):
            r.rules["st_" + q % s] = r.rules["tie_" + q % s] = q % s
    limbs_told(r)
    return r


def tread(p, t, stride, duty, lift, toe, heel):
    """creatures_rig's steps, but the foot rolls over its heel (that far behind the ankle) and its toes: what carries the weight stays where it was put."""
    r, off = p.rig, {}
    for s, ph in (("L", 0.0), ("R", 0.5)):
        u = (t + ph) % 1.0
        if u < duty:
            q = u / duty
            at, pitch = A(0, -stride / 2 + stride * q, 0), float(key(q, (0, -12), (0.2, 0), (0.7, 0), (1, 24)))
        else:
            v = (u - duty) / (1 - duty)
            w = v * v * (3 - 2 * v)
            at, pitch = A(0, stride / 2 - stride * w, lift * math.sin(math.pi * v)), float(key(v, (0, 24), (0.4, 30), (1, -12)))
        on = A(0, -toe if pitch > 0 else heel, -r.head["leg%s3" % s][2] / r.k)  # what it turns about
        off[s] = (tuple(at + on - K.rot(x=pitch) @ on), pitch)
    K.feet(p, off, 1.0)


TREAD = {"harvest_effigy": (0.39, 0.25), "pumpkin_head": (0.26, 0.08), "mandrake": (0.09, -0.015)}  # from the ankle to the toes, to the heel


def walks(p, t, name, toe, heel):
    m = p.rig.c["moves"]
    if name == "walk":
        tread(p, t, m["walk"], 0.62, m["lift"], toe, heel)
    else:
        tread(p, t, m["run"], 0.42, m["lift"] * 1.8, toe, heel)


def loose(clips, extra):
    """Adds small movements of hanging things to finished clips."""
    out = {}
    for name, (length, fn) in clips.items():
        def f(p, t, fn=fn, name=name):
            fn(p, t)
            extra(p, t, name)
        out[name] = (length, f)
    return out


def effigy_clips(r):
    clips = K.two_clips(r)

    def hang(p, t, name):
        if name in ("walk", "run"):
            walks(p, t, name, *TREAD["harvest_effigy"])
        live = 1.0 if name != "die" else max(0.0, 1 - t * 1.6)
        big = {"idle": 1, "walk": 2.4, "run": 3.4}.get(name, 1.5)
        n = 2 if name in ("idle", "walk", "run") else 1
        for b, ph, f in (("ragR", 0.0, 0.8), ("ragL", 0.3, 0.8), ("ragB", 0.5, 0.7), ("doll", 0.2, 0.9)):
            if name == "die":
                p.turn(b, x=10 * (1 - live))
            else:
                plumb(p, b, f, 3 * big * wave(t * n, ph), 2.4 * big * wave(t * max(n - 1, 1), ph + 0.1))
        for b, ph in (("skirtF", 0.0), ("skirtB", 0.5)):
            p.turn(b, x=(1.5 * big * wave(t * n, ph + 0.1)) * live + (6 if name == "run" else 0) * (1 if b == "skirtB" else -0.3) + (22 * (1 - live) if name == "die" and b == "skirtF" else 0))
        if name in ("idle", "walk", "run"):  # stooping under its sheaves, arms held off
            more(p, "spine", x=6)
            more(p, "chest", x=8, y=-3)
            more(p, "head", x=-9)
            for s, sx in (("L", 1), ("R", -1)):
                more(p, "arm%s1" % s, x=-16, y=-sx * 7)
                more(p, "arm%s2" % s, x=-16)
        if name in ("walk", "run"):  # the head nods late, like something put on
            more(p, "head", x=3.5 * wave(t * 2, -0.2), y=5 * wave(t, 0.1))
        if name == "idle":
            more(p, "head", y=5 * float(jolt(t, (0.2, 0), (0.45, 1), (0.8, 0))), z=-14 * float(jolt(t, (0.25, 0), (0.5, 1), (0.85, 0))))

    def die(p, t):
        """The binding gives way: it goes down on its knees, stands so for a moment and falls on its face."""
        k = float(key(t, (0.04, 0), (0.34, 1)))
        fall = float(key(t, (0.44, 0), (0.7, 1), (0.77, 0.95), (0.84, 1)))
        p.turn("root", x=88 * fall, z=-6 * fall)
        p.shift("body", (0, 0.06 * k, -0.54 * k * (1 - fall)))
        p.turn("body", x=4 * k * (1 - fall))
        for s, d in (("L", 1.0), ("R", 0.92)):
            sx = 1 if s == "L" else -1
            p.turn("leg%s1" % s, x=(-12 * k * (1 - fall) + 9 * fall) * d, y=-sx * 7 * k)
            p.turn("leg%s2" % s, x=(88 * k * (1 - fall) + 1 * fall) * d)
            p.turn("leg%s3" % s, x=36 * k)
            p.turn("arm%s1" % s, x=10 * k * (1 - fall) + (5 if s == "L" else -1) * fall, y=-sx * (34 if s == "L" else 62) * fall)
            p.turn("arm%s2" % s, x=-8 * k + 14 * fall, y=-sx * (14 if s == "L" else 40) * fall)
            p.turn("arm%s3" % s, x=2 * fall)
        p.turn("spine", x=10 * k * (1 - fall))
        p.turn("chest", x=8 * k * (1 - fall) - 2 * fall)
        p.turn("head", x=24 * k * (1 - fall) - 12 * fall, y=8 * k + 12 * fall, z=24 * fall)
    clips["die"] = (2.6, die)
    return loose(clips, hang)


# ---------------------------------------------------------------- pumpkin head

PUMPKIN = {"hips": (0, 0.06, 1.0), "chest": (0, 0.12, 1.3), "neck": [(0, -0.02, 1.8)], "crown": (0, -0.15, 2.3), "r": (0.13, 0.17, 0.2), "head": (0, -0.12, 2.04),
           "armR": [(-0.22, 0.05, 1.67), (-0.45, 0.1, 1.26), (-0.5, -0.12, 0.86), (-0.51, -0.24, 0.56)], "armL": [(0.22, 0.05, 1.67), (0.42, 0.12, 1.24), (0.47, -0.06, 0.82), (0.48, -0.15, 0.5)],
           "r_arm": (0.06, 0.05, 0.05), "legR": [(-0.12, 0.05, 0.98), (-0.2, -0.07, 0.55), (-0.22, 0.12, 0.09)], "legL": [(0.12, 0.05, 0.98), (0.19, -0.1, 0.54), (0.21, 0.05, 0.09)], "r_leg": (0.08, 0.06, 0.05), "foot": 0.2,
           "moves": {"walk": 0.62, "walk_t": 1.25, "run": 0.95, "run_t": 0.72, "lift": 0.14, "attack": "slam", "heavy": 1.2, "slow": 1.25, "carry": 0.8}}


def pumpkin():
    r = K.biped(PUMPKIN, 1.0)
    r.bone("leavesF", "chest", (0, -0.1, 1.66), (0, -0.3, 1.3), 0.05)
    r.bone("leavesB", "chest", (0, 0.18, 1.66), (0, 0.4, 1.2), 0.05)
    r.bone("skirt", "hips", (0, 0.05, 1.03), (0, 0.05, 0.7), 0.05)
    r.bone("light", "head", A(*PUMPKIN["head"]) + A(0, 0, -0.1), PUMPKIN["head"], 0.05)
    r.bone("small", "hips", (-0.12, 0.05, 1.03), (-0.24, 0.06, 0.8), 0.05)

    def mantle(r, P):
        x, y, z = P.T
        far = ss(0.18, 0.5, np.hypot(x, y - 0.05))
        back = ss(-0.05, 0.12, y)
        arm = far * ss(0.25, 0.5, np.abs(x)) * 0.35
        return share(r, len(P), leavesB=(far - arm) * back, leavesF=(far - arm) * (1 - back), armL1=arm * (x > 0), armR1=arm * (x < 0), chest=1 - far)
    r.rules = {"trunk": lambda r, P: among(r, P, ["hips", "spine", "chest", "armL1", "armR1", "legL1", "legR1"], 0.05), "mantle": mantle, "leaves_head": "head", "head": "head", "in_candle": "head", "in_*": "light", "stem": "head", "curl_head": "head", "skirt": "skirt", "small": "small"}
    for s in "LR":
        r.rules["arm" + s] = lambda r, P, s=s: among(r, P, ["arm%s%d" % (s, i) for i in (1, 2, 3)], 0.022)
        r.rules["leg" + s] = lambda r, P, s=s: among(r, P, ["leg%s%d" % (s, i) for i in (1, 2, 3)], 0.022)
        r.rules["leaves" + s] = "arm%s1" % s
        r.rules["curl_arm" + s] = "arm%s1" % s
    return r


def pumpkin_clips(r):
    clips = K.two_clips(r)
    H = 1.0

    def attack(p, t):
        """Two claws one after the other: the right one rakes down, the left one follows from the side."""
        a = key(t, (0, (0, 0)), (0.24, (1, 0)), (0.36, (0, 1)), (0.5, (0, 0.8)), (0.72, (0, 0.2)), (1, (0, 0)))
        b = key(t, (0, (0, 0)), (0.2, (0.2, 0)), (0.44, (1, 0)), (0.57, (0, 1)), (0.7, (0, 0.9)), (1, (0, 0)))
        ua, da, ub, db = float(a[0]), float(a[1]), float(b[0]), float(b[1])
        tw = 26 * (ua - ub) * -1 + 24 * (da - db)
        p.shift("body", (0, (0.08 * ua - 0.2 * max(da, db)) * H, -0.08 * max(da, db)))
        p.turn("body", x=-5 * ua + 11 * max(da, db), z=tw * 0.3)
        p.turn("spine", x=-6 * ua + 12 * max(da, db), z=tw * 0.4)
        p.turn("chest", x=-6 * ua + 10 * max(da, db), z=tw * 0.5)
        p.turn("head", x=-26 * max(da, db) + 8 * ua, z=-tw * 0.9, y=10 * (ua - ub))
        for s, u, d, sg in (("R", ua, da, 1), ("L", ub, db, -1)):
            p.turn("arm%s1" % s, x=-138 * u - 58 * d, y=sg * (34 * u - 8 * d), z=sg * 26 * d)
            p.turn("arm%s2" % s, x=-38 * u - 6 * d)
            p.turn("arm%s3" % s, x=-24 * u + 26 * d)
        f = float(key(t, (0.2, 0), (0.36, -1), (0.72, -1), (1, 0)))
        hop = float(key(t, (0.18, 0), (0.28, 1), (0.36, 0))) + float(key(t, (0.72, 0), (0.86, 0.6), (1, 0)))
        K.feet(p, {"L": ((0, 0.28 * f, 0.08 * hop), -8 * hop)})

    fall_back = clips["die"][1]

    def die(p, t):
        """The vines let go: the knees fold, it drops on its back; the head comes off, rolls aside and goes dark."""
        fall_back(p, t)
        flat = float(key(t, (0.35, 0), (0.62, 1)))
        p.turn("leavesB", x=-46 * flat)
        p.turn("leavesF", x=-10 * flat)
        for s, sg in (("L", 1), ("R", -1)):
            more(p, "leg%s1" % s, y=-sg * 14 * flat)
        off = float(key(t, (0.46, 0), (0.66, 0.62), (0.9, 1)))
        roll = float(key(t, (0.5, 0), (0.7, 0.75), (0.86, 1.06), (0.94, 0.97), (1, 1)))
        if off > 0:
            G = p.globals()
            Gc, o = G["chest"]
            now, at = G["head"]
            ground = 0.24
            on = float(key(t, (0.46, 0), (0.64, 1)))
            low = min(G["chest"][1][2], G["hips"][1][2]) - 0.17  # the ground under its back, before creatures_rig lifts it
            want = K.rot(z=-34) @ K.rot(y=115 * roll) @ K.rot(x=-20)
            M = now @ partly(now.T @ want, min(1.0, roll))
            mid = A(*PUMPKIN["head"]) - r.head["head"]
            start = at + now @ mid
            c = start * (1 - on) + A(start[0], start[1], low + ground) * on + A(0.42, 0.12, 0) * off + A(0, 0, 0.08 * math.sin(math.pi * on))
            p.R["head"] = Gc.T @ M
            p.T["head"] = Gc.T @ (c - M @ mid - o) - (r.head["head"] - r.head["chest"])
        q = max(float(key(t, (0.0, 1), (0.5, 1), (0.56, 0.4), (0.6, 0.85), (0.74, 0.0))), 0.002)
        p.S["light"] = (q, q, q)
    clips["attack"] = (1.25, attack)
    clips["die"] = (1.8, die)

    def leaves(p, t, name):
        if name == "die":
            return
        if name in ("walk", "run"):
            walks(p, t, name, *TREAD["pumpkin_head"])
        n = {"idle": 2, "walk": 2, "run": 2}.get(name, 1)
        big = {"idle": 0.8, "walk": 1.6, "run": 3}.get(name, 1.5) * (1 if name != "die" else max(0, 1 - t * 1.3))
        p.turn("leavesB", x=-(9 if name == "run" else 0) - 3.5 * big * wave(t * n, 0.2), y=2 * big * wave(t, 0.1) if n == 2 else 0)
        p.turn("leavesF", x=3 * big * wave(t * n, 0.45))
        if name != "die":
            plumb(p, "small", 0.8, 5 * big * wave(t * n, 0.3), 4 * big * wave(t, 0.0) if n == 2 else 0)
            plumb(p, "skirt", 0.5, 2.5 * big * wave(t * n, 0.1))
        if name != "die":
            q = 1 + 0.05 * wave(t * (6 if name == "idle" else 3)) * wave(t * 2, 0.2)  # the candle flickers
            p.S["light"] = (q, q, q)
            p.T["head"] = A(0, 0, 3e-4 * wave(t))  # so that every clip says where the head is (die takes it off)
        if name in ("idle", "walk", "run"):  # it stoops, the head is too heavy for its neck and rolls after the steps
            more(p, "spine", x=7)
            more(p, "chest", x=9)
            q = 1.0 if name == "idle" else 1.6
            more(p, "head", x=-16 + 2.5 * q * wave(t * 2, -0.15), y=5 + 4 * q * wave(t, 0.15))
            if name == "idle":
                more(p, "head", z=20 * float(jolt(t, (0.3, 0), (0.5, 1), (0.85, 0))), y=9 * float(jolt(t, (0.3, 0), (0.52, 1), (0.8, 0))))
            for s in "LR":
                more(p, "arm%s1" % s, x=-14)
                more(p, "arm%s2" % s, x=-12 + 3 * wave(t * 2, 0.3))
                more(p, "arm%s3" % s, x=5 * wave(t * 2, 0.4))
    return loose(clips, leaves)


# ---------------------------------------------------------------- the gourd on six legs

GOURD = {"mid": (0, 0.02, 0.62)}


def gourd_legs():
    out = {}
    for s, sx in (("L", 1), ("R", -1)):
        for i, (hip, knee, tip) in enumerate((((0.27, -0.24), (0.58, -0.5, 0.79), (0.72, -0.86)), ((0.33, 0.06), (0.75, 0.05, 0.86), (1.03, 0.02)), ((0.27, 0.32), (0.6, 0.55, 0.82), (0.8, 0.9)))):
            j = 0.05 * sx * (1 if i % 2 else -1)
            k, t = A(sx * knee[0], knee[1] + j, knee[2]), A(sx * tip[0], tip[1] + j, 0)
            shin = k + (t - k) * 0.4 + A(sx * 0.075, 0, 0.08)
            out["leg%s%d" % (s, i)] = (A(sx * hip[0], hip[1], 0.47), k, shin, t)
    return out


def gourd():
    r = K.Rig(1.0)
    r.bone("body", "root", GOURD["mid"], A(*GOURD["mid"]) + A(0, -0.1, 0), 0.3)
    r.bone("lid", "body", (0, 0.42, 0.72), (0, -0.4, 0.8), 0.2)
    r.chain("body", ["tail1", "tail2"], [(0, 0.56, 0.64), (0.06, 0.82, 0.58), (-0.03, 1.26, 0.37)], (0.04, 0.03))
    r.tips = {}
    for n, (hip, knee, shin, tip) in gourd_legs().items():
        r.chain("body", [n + "a", n + "b", n + "c"], [hip, knee, shin, tip], (0.05, 0.04, 0.03))
        r.tips[n] = tip

    def tail(r, P):
        w = among(r, P, ["tail1", "tail2"], 0.04)
        stay = ss(0.64, 0.56, P[:, 1])[:, None]
        w = w * (1 - stay)
        w[:, r.names.index("body")] += stay[:, 0]
        return w
    r.rules = {"lid": "lid", "teethU": "lid", "strings": "lid", "bowl": "body", "teethL": "body", "pulp": "body", "seeds": "body", "tail": tail, "leaves": ("like", "tail"), "curls": ("like", "tail"), "leg*": None}
    for n in r.tips:
        def leg(r, P, n=n):
            w = among(r, P, [n + "a", n + "b", n + "c"], 0.02)
            q = ss(0.86, 0.6, np.linalg.norm(P[:, :2] - r.head[n + "a"][:2], axis=1) * 0 + (np.abs(P[:, 0]) < abs(r.head[n + "a"][0]) - 0.03))[:, None] * 0
            return w * (1 - q)
        r.rules[n] = leg
    del r.rules["leg*"]
    return r


def gourd_clips(r):
    def legs(p, off=None):
        for n, tip in r.tips.items():
            o, curl = (off or {}).get(n, ((0, 0, 0), 0.0))
            sx = 1 if n[3] == "L" else -1
            E = K.rot(y=-sx * curl)
            p.reach(n + "a", n + "b", n + "c", tip + A(*o) - E @ (tip - r.head[n + "c"]), E)

    def tail(p, a, b, z=0.0):
        p.turn("tail1", x=a, z=z)
        p.turn("tail2", x=b, z=z * 1.4)

    def go(p, t, stride, duty, lift, bob, gape):
        p.shift("body", (0.015 * wave(t), 0, bob * wave(t * 2, 0.1) - 0.03))
        p.turn("body", z=3 * wave(t), y=3 * wave(t, 0.25), x=2 * wave(t * 2, 0.2))
        p.turn("lid", x=-gape * (0.55 + 0.45 * wave(t * 2, 0.3)), y=1.5 * wave(t))  # it claps as it runs
        tail(p, 4 * wave(t * 2), 6 * wave(t * 2, -0.2), 9 * wave(t, -0.1))
        off = {}
        for n in r.tips:
            i = int(n[4])
            o, v = foot(t + (0.5 if (i + (n[3] == "L")) % 2 else 0.0) + i * 0.04, stride, duty, lift, 0.04 if n[3] == "L" else -0.04)
            off[n] = (o, 12 * math.sin(math.pi * v) if v >= 0 else 0)
        legs(p, off)

    def idle(p, t):
        br = 0.5 + 0.5 * wave(t * 2)
        twitch = float(jolt(t, (0.55, 0), (0.66, 1), (0.8, 0)))
        p.shift("body", (0, 0, 0.012 * br))
        p.turn("body", x=1.5 * wave(t * 2), z=3 * wave(t), y=5 * twitch)
        p.turn("lid", x=-5 - 6 * br - 13 * twitch)
        tail(p, 2 * wave(t * 2), 3 * wave(t * 2, 0.2), 6 * wave(t))
        up = max(0, wave(t, 0.05)) ** 3
        legs(p, {"legL0": ((0.02 * up, -0.07 * up, 0.12 * up), 8 * up), "legR1": ((0, 0, 0.07 * max(0, -wave(t)) ** 4), 0)})

    def attack(p, t):
        """Rears, gapes, throws itself forward and snaps shut."""
        w = key(t, (0, (0, 0)), (0.36, (1, 0)), (0.5, (0, 1)), (0.64, (0, 0.85)), (1, (0, 0)))
        up, bite = float(w[0]), float(w[1])
        open_ = float(key(t, (0, 6), (0.34, 58), (0.45, 64), (0.52, 0), (0.6, 14), (0.66, 2), (1, 6)))
        p.shift("body", (0, 0.15 * up - 0.4 * bite, 0.1 * up - 0.12 * bite))
        p.turn("body", x=-17 * up + 15 * bite)
        p.turn("lid", x=-open_)
        tail(p, -10 * up + 12 * bite, 14 * up - 14 * bite)
        off = {}
        for s, sx in (("L", 1), ("R", -1)):
            off["leg%s0" % s] = ((-sx * 0.02 * up, 0.02 * up - 0.24 * bite, 0.42 * up), 24 * up)
        legs(p, off)

    def cast(p, t):
        """Squats, opens as wide as it can and spits its seeds."""
        w = key(t, (0, (0, 0)), (0.4, (1, 0)), (0.5, (0, 1)), (0.64, (0, 0.8)), (1, (0, 0)))
        fill, spit = float(w[0]), float(w[1])
        shake = 2.2 * fill * wave(t * 10)
        p.shift("body", (0, 0.1 * fill - 0.12 * spit, -0.12 * fill + 0.11 * spit))
        p.turn("body", x=-13 * fill - 17 * spit, y=shake)
        p.turn("lid", x=-float(key(t, (0, 6), (0.3, 1), (0.4, 1), (0.48, 66), (0.68, 60), (0.9, 2), (1, 6))))
        tail(p, 12 * fill + 12 * spit, 16 * fill + 10 * spit)
        legs(p)

    def hurt(p, t):
        d = float(key(t, (0, 0), (0.2, 1), (1, 0)))
        p.shift("body", (0, 0.1 * d, -0.1 * d))
        p.turn("body", x=-9 * d, y=9 * d)
        p.turn("lid", x=-6 - 24 * d, y=5 * d)
        tail(p, 12 * d, 16 * d)
        legs(p)

    def die(p, t):
        """The legs give, it drops, bursts open and lies there, the roots drawing themselves in."""
        rear = float(key(t, (0, 0), (0.16, 1), (0.34, 0)))
        down = float(key(t, (0.2, 0), (0.42, 1), (0.49, 0.9), (0.56, 1)))
        side = float(key(t, (0.36, 0), (0.62, 1), (0.7, 0.9), (0.78, 1)))
        draw = float(key(t, (0.45, 0), (0.9, 1)))
        p.shift("body", (0, 0, 0.06 * rear - 0.27 * down))
        p.turn("body", x=-14 * rear + 3 * down, y=24 * side)
        p.turn("lid", x=-float(key(t, (0, 6), (0.16, 50), (0.36, 20), (0.44, 12), (0.52, 74), (0.62, 62), (0.72, 69))), y=5 * side, z=7 * side)
        tail(p, -16 * down, -8 * down, 14 * side)
        off = {}
        for n in r.tips:
            sx, i = 1 if n[3] == "L" else -1, int(n[4])
            out = down * (1 - draw)
            off[n] = ((sx * (0.12 * out - (0.2 + 0.05 * i) * draw), (i - 1) * (0.1 * out - 0.16 * draw), 0.05 * draw + 0.04 * math.sin(math.pi * min(draw * 2, 1)) * (i % 2)), -20 * draw)
        legs(p, off)
    r.speed = {"walk": 0.36 / (0.6 * 0.82), "run": 0.56 / (0.5 * 0.42)}
    return {"idle": (3.2, idle), "walk": (0.82, lambda p, t: go(p, t, 0.36, 0.6, 0.12, 0.012, 9)), "run": (0.42, lambda p, t: go(p, t, 0.56, 0.5, 0.16, 0.025, 24)), "attack": (0.9, attack), "cast": (1.1, cast), "hurt": (0.4, hurt), "die": (1.5, die)}


# ---------------------------------------------------------------- the mandrake

MANDRAKE = {"armL": [(0.05, 0.0, 0.302), (0.1, 0.004, 0.258), (0.134, -0.05, 0.292), (0.142, -0.068, 0.33)], "armR": [(-0.05, 0.0, 0.298), (-0.104, 0.0, 0.272), (-0.128, -0.052, 0.236), (-0.128, -0.078, 0.2)],
            "legL": [(0.036, 0.0, 0.15), (0.062, -0.02, 0.085), (0.06, 0.004, 0.022)], "legR": [(-0.036, 0.0, 0.15), (-0.058, -0.012, 0.085), (-0.066, 0.01, 0.022)], "mouth": (0.002, -0.066, 0.372)}


def mandrake():
    c = MANDRAKE
    r = K.Rig(1.0)
    r.bone("body", "root", (0, 0, 0.17), (0, 0, 0.27), 0.066)
    r.bone("head", "body", (0, 0.0, 0.33), (0, 0, 0.51), 0.07)
    r.bone("mouth", "head", c["mouth"], A(*c["mouth"]) + A(0, -0.02, 0), 0.02)
    for n, d in (("hairF", (0, -1, 0)), ("hairB", (0, 1, 0)), ("hairL", (1, 0, 0)), ("hairR", (-1, 0, 0))):
        r.bone(n, "head", A(0, 0.004, 0.545) + A(*d) * 0.025, A(0, 0, 0.62) + A(*d) * 0.18, 0.02)
    for s in "LR":
        r.chain("body", ["arm%s%d" % (s, i) for i in (1, 2, 3)], c["arm" + s], (0.02, 0.017, 0.016))
        a = c["leg" + s]
        r.chain("body", ["leg%s%d" % (s, i) for i in (1, 2, 3)], a + [A(*a[2]) * A(1, 1, 0) + A(0, -0.08, 0.004)], (0.038, 0.027, 0.018))

    def body(r, P):
        w = among(r, P, ["body", "head"] + ["%s%s%d" % (q, s, i) for q in ("arm", "leg") for s in "LR" for i in (1, 2, 3)], 0.011)
        d = np.linalg.norm((P - A(*c["mouth"])) * A(1, 0.55, 1), axis=1)
        m = (ss(0.072, 0.045, d) * (P[:, 1] < -0.02))[:, None]
        w = w * (1 - m)
        w[:, r.names.index("mouth")] += m[:, 0]
        sole = ss(0.034, 0.02, P[:, 2])[:, None]  # what stands on the ground belongs to the foot alone
        w = w * (1 - sole)
        for s, on in (("L", P[:, 0] > 0), ("R", P[:, 0] <= 0)):
            w[:, r.names.index("leg%s3" % s)] += sole[:, 0] * on
        return w

    def hair(r, P):
        x, y, z = P.T
        far = ss(0.03, 0.11, np.hypot(x, y) + 0.5 * np.maximum(z - 0.56, 0))
        a = np.arctan2(x, -y)
        f = [np.clip(np.cos(a - q), 0, 1) ** 2 for q in (0, math.pi, math.pi / 2, -math.pi / 2)]
        return share(r, len(P), hairF=far * f[0], hairB=far * f[1], hairL=far * f[2], hairR=far * f[3], head=1 - far)
    r.rules = {"body": body, "tongue": "mouth", "teeth": "mouth", "eyes": "head", "pupils": "head", "hairs": ("like", "body"), "leaves": hair, "berries": "head", "stalks": "head"}
    return r


def mandrake_clips(r):
    def hair(p, up=0.0, sway=0.0, ph=0.0, t=0.0, n=2):
        """up: degrees the rosette stands up (+) or hangs (-)."""
        for h in ("hairB", "hairL", "hairR"):  # said in every clip, because `die` presses them flat
            p.S[h] = (1.0, 0.999, 1.0)
        a = lambda q: sway * wave(t * n, ph + q)  # noqa: E731
        p.turn("hairF", x=-up + a(0.0))
        p.turn("hairB", x=up + a(0.1))
        p.turn("hairL", y=-up + a(0.25), x=a(0.05))
        p.turn("hairR", y=up + a(0.25), x=a(0.12))

    def mouth(p, w, h):
        p.S["mouth"] = (w, 1.0, h)

    def arms(p, L, R):
        for s, (a, b, c) in (("L", L), ("R", R)):
            p.turn("arm%s1" % s, *a)
            p.turn("arm%s2" % s, *b)
            p.turn("arm%s3" % s, *c)

    def idle(p, t):
        """Shifts from foot to foot, looks about it, tries its voice."""
        look = float(jolt(t, (0.1, 0), (0.25, 1), (0.45, 1), (0.6, -0.8), (0.8, 0)))
        yell = float(key(t, (0.5, 0), (0.56, 1), (0.7, 1), (0.78, 0)))
        p.shift("body", (0.008 * wave(t), 0, -0.007 * (1 + wave(t * 2))))
        p.turn("body", y=5 * wave(t), x=2 * wave(t * 2, 0.2))
        p.turn("head", z=30 * look, y=-7 * wave(t) + 8 * look, x=-10 * yell + 2 * wave(t * 2))
        mouth(p, 0.8 + 0.3 * yell + 0.04 * wave(t * 4), 0.5 + 0.65 * yell + 0.05 * wave(t * 3) + 0.06 * yell * wave(t * 24))
        w = wave(t * 2, 0.1)
        arms(p, ((6 * w, 10 + 6 * w, 0), (10 * w, 0, 0), (12 * wave(t * 4), 0, 0)), ((-6 * w, -8 - 6 * w, 0), (-10 * w, 0, 0), (12 * wave(t * 4, 0.3), 0, 0)))
        hair(p, -4 + 14 * yell, 4, 0.0, t)
        K.feet(p, {"L": ((0, 0, 0.012 * max(0, -wave(t)) ** 2), 0), "R": ((0, 0, 0.012 * max(0, wave(t)) ** 2), 0)})

    def go(p, t, stride, duty, lift, run):
        s = wave(t, 0.02)
        p.shift("body", (0.012 * s, 0, 0.012 * wave(t * 2, 0.1) - 0.012))
        p.turn("body", y=13 * s, z=-10 * wave(t, 0.25), x=(10 if run else 3))
        p.turn("head", y=-9 * wave(t, -0.08), z=10 * wave(t, 0.25), x=(-20 if run else -4) + 5 * wave(t * 2, 0.2))
        if run:  # arms in the air, screaming
            mouth(p, 1.12, 1.15 + 0.12 * wave(t * 4))
            arms(p, ((-20 + 16 * wave(t * 2), -62, 0), (-20 + 22 * wave(t * 2, 0.2), -22, 0), (24 * wave(t * 4), 0, 0)), ((-70 - 16 * wave(t * 2, 0.4), 66, 0), (-34 + 22 * wave(t * 2, 0.6), 22, 0), (24 * wave(t * 4, 0.3), 0, 0)))
            hair(p, 5, 9, 0.2, t)
        else:
            mouth(p, 0.85, 0.6 + 0.12 * wave(t * 2))
            a = wave(t, 0.25)
            arms(p, ((30 * a, 6, 0), (10 * a, 0, 0), (0, 0, 0)), ((-30 * a, -6, 0), (-10 * a, 0, 0), (0, 0, 0)))
            hair(p, -4, 6, 0.2, t)
        tread(p, t, stride, duty, lift, *TREAD["mandrake"])

    def attack(p, t):
        """Draws breath, hops and shrieks with all of its body."""
        w = key(t, (0, (0, 0)), (0.3, (1, 0)), (0.42, (0, 1)), (0.74, (0, 1)), (1, (0, 0)))
        in_, out = float(w[0]), float(w[1])
        hop = float(key(t, (0.3, 0), (0.38, 1), (0.47, 0)))
        shake = out * wave(t * 16)
        p.shift("body", (0.003 * shake, 0.02 * in_ - 0.045 * out, -0.035 * in_ + 0.09 * hop - 0.008 * out))
        p.turn("body", x=16 * in_ - 10 * out, y=2.5 * shake)
        p.turn("head", x=20 * in_ - 25 * out, y=4 * shake)
        mouth(p, 0.8 - 0.2 * in_ + 0.4 * out, 0.5 - 0.2 * in_ + 0.95 * out + 0.07 * shake)
        arms(p, ((26 * in_ - 14 * out, -8 * in_ - 56 * out, 0), (-30 * in_ + 10 * out, 0, 0), (8 * shake, 0, 0)), ((26 * in_ - 40 * out, 8 * in_ + 58 * out, 0), (-30 * in_ - 10 * out, 0, 0), (8 * shake, 0, 0)))
        hair(p, -14 * in_ + 24 * out + 3 * shake)
        z = 0.085 * hop
        K.feet(p, {"L": ((0.012 * out, -0.03 * out, z), 25 * hop), "R": ((-0.012 * out, -0.03 * out, z), 25 * hop)})

    def hurt(p, t):
        d = float(key(t, (0, 0), (0.22, 1), (1, 0)))
        p.shift("body", (0, 0.03 * d, -0.02 * d))
        p.turn("body", x=-16 * d, y=8 * d)
        p.turn("head", x=-14 * d, z=22 * d)
        mouth(p, 0.8 + 0.3 * d, 0.5 + 0.6 * d)
        arms(p, ((-20 * d, -40 * d, 0), (0, 0, 0), (0, 0, 0)), ((-20 * d, 40 * d, 0), (0, 0, 0), (0, 0, 0)))
        hair(p, 16 * d)
        K.feet(p)

    def die(p, t):
        """One last long shriek, stiff as a stick on to its back; a leg twitches, the leaves wilt."""
        yell = float(key(t, (0, 0), (0.12, 1), (0.42, 0.9), (0.62, 0)))
        fall = float(key(t, (0.2, 0), (0.44, -96), (0.5, -78), (0.57, -90)))
        limp = float(key(t, (0.5, 0), (0.85, 1)))
        tw = math.exp(-5 * max(t - 0.6, 0)) * wave((t - 0.6) * 9) * (t > 0.6)
        p.turn("root", x=fall, z=14 * float(key(t, (0.2, 0), (0.5, 1))))
        p.turn("body", x=-6 * yell)
        p.turn("head", x=-16 * yell + 6 * limp, z=24 * limp, y=5 * yell * wave(t * 14))
        mouth(p, 0.8 + 0.35 * yell, 0.5 + 0.9 * yell - 0.12 * limp)
        arms(p, ((-24 * yell, -58 * yell + 34 * limp * 0, 0), (-10 * limp, -18 * limp, 0), (30 * limp, 0, 0)), ((-24 * yell - 20 * limp, 58 * yell + 10 * limp, 0), (0, 24 * limp, 0), (30 * limp, 0, 0)))
        hair(p, 18 * yell - 10 * limp)
        down = float(key(t, (0.3, 0), (0.48, 1)))  # the leaves behind lie down flat instead of standing in the ground
        for n, d in (("hairB", 0.8), ("hairL", 0.65), ("hairR", 0.65)):
            p.S[n] = (1.0, 1 - d * down, 1.0)
        up = float(key(t, (0.3, 0), (0.5, 1), (0.9, 0.35)))
        p.turn("legL1", x=-34 * up + 16 * tw, y=-12 * limp)
        p.turn("legL2", x=26 * up + 22 * tw)
        p.turn("legR1", x=-46 * up - 10 * tw, y=12 * limp)
        p.turn("legR2", x=44 * up)
    r.speed = {"walk": 0.09 / (0.62 * 0.5), "run": 0.15 / (0.46 * 0.27)}
    return {"idle": (3.4, idle), "walk": (0.5, lambda p, t: go(p, t, 0.09, 0.62, 0.035, False)), "run": (0.27, lambda p, t: go(p, t, 0.15, 0.46, 0.055, True)), "attack": (1.0, attack), "hurt": (0.4, hurt), "die": (1.7, die)}


# ---------------------------------------------------------------- hung into creatures_rig

K.CREATURES.update({"field_scarecrow": (scarecrow, scarecrow_clips), "harvest_effigy": (effigy, effigy_clips), "pumpkin_head": (pumpkin, pumpkin_clips), "gourd_crawler": (gourd, gourd_clips), "mandrake": (mandrake, mandrake_clips)})


def rig(cid, folder=K.OUT):
    """Weights by part, then creatures_rig does the file."""
    path = os.path.join(folder, cid + ".gltf")
    parts = json.load(open(path))["meshes"][0]["extras"]["parts"]
    make, clips = K.CREATURES[cid]

    def own(r, prims, _):
        todo, where = [], []
        for i, ((name, P, F), runs) in enumerate(zip(prims, parts["runs"])):
            at = np.repeat(np.array(runs[0::2]), np.array(runs[1::2]))
            for k in np.unique(at):
                on = np.nonzero(at == k)[0]
                todo.append((parts["names"][k], P[on], 5 if name == "leaf" else 0))
                where.append((i, on))
        W = [np.zeros((len(P), len(r.names))) for _, P, _ in prims]
        for (i, on), w in zip(where, weigh(r, todo)):
            W[i][on] = w
        return W

    def with_own():
        r = make()
        r.own = own
        return r
    skin = K.skin
    K.skin = lambda r, prims, soft: None  # every vertex is told by its part
    K.CREATURES[cid] = (with_own, clips)
    try:
        K.rig(cid, folder)
    finally:
        K.skin = skin
        K.CREATURES[cid] = (make, clips)
    raise_dying(cid, folder)


def raise_dying(cid, folder):
    """creatures_rig lays a falling body on the ground by most of its points; what still goes too deep (knees, straw, a brim) lifts the whole a little."""
    import gloam_beasts_rig as B
    names, _, _, M, pose, _ = B.load(cid, folder)
    path = os.path.join(folder, cid + ".gltf")
    g = json.load(open(path))
    an = next(a for a in g["animations"] if a["name"] == "die")
    ch = next(c for c in an["channels"] if g["nodes"][c["target"]["node"]]["name"] == "root" and c["target"]["path"] == "translation")
    a = g["accessors"][an["samplers"][ch["sampler"]]["output"]]
    v = g["bufferViews"][a["bufferView"]]
    n = a["count"]
    up = np.zeros(n)
    for i in range(n):
        z = pose("die", i / (n - 1))[:, 2]
        lying = float(ss(0.7, 0.9, i / (n - 1)))
        up[i] = max(0.0, -0.07 - np.percentile(z[M != "leaf"], 0.05), -(0.2 * (1 - lying) + 0.095 * lying) - z.min())
    wide = np.array([up[max(0, i - 2):i + 3].max() for i in range(n)])
    soft = np.array([wide[np.clip(np.arange(i - 2, i + 3), 0, n - 1)].mean() for i in range(n)])
    bp = os.path.join(folder, g["buffers"][v["buffer"]]["uri"])
    data = bytearray(open(bp, "rb").read())
    T = np.frombuffer(data, np.float32, n * 3, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, 3)
    T[:, 1] += soft.astype(np.float32)  # y is up in the file
    if "min" in a:
        a["min"], a["max"] = T.min(0).tolist(), T.max(0).tolist()
    open(bp, "wb").write(bytes(data))
    g["asset"]["extras"] = {"rig": hashlib.md5(bytes(data)).hexdigest()}
    json.dump(g, open(path, "w"), separators=(",", ":"))
    print("RAISED %s: up to %.2f m while it falls, %.2f m at the end" % (cid, soft.max(), soft[-1]))


def slide(cid):
    """How far standing feet slide in the finished file: the speed over the ground of whatever point of the foot carries it, against r.speed; median and worst tenth."""
    import gloam_beasts_rig as B
    names, J, W, _, pose, clips = B.load(cid)
    bone = np.array(names)[J[np.arange(len(J)), W.argmax(1)]]
    r = K.CREATURES[cid][0]()
    K.CREATURES[cid][1](r)
    feet = {"field_scarecrow": ["peg", "legL3"], "gourd_crawler": [n + "c" for n in getattr(r, "tips", {})]}.get(cid, ["legL3", "legR3"])
    for c in ("walk", "run"):
        n = round(clips[c] * K.FPS)
        Q = [pose(c, f) for f in np.linspace(0, 1, n + 1)]
        out = []
        for b in feet:
            on = np.nonzero(bone == b)[0]
            e = []
            stand = np.quantile([q[on, 2].min() for q in Q], 0.4) + 0.012 * max(1.0, r.k)
            for a, q in zip(Q, Q[1:]):
                k = on[(a[on, 2] + q[on, 2]).argmin()]
                if max(a[k, 2], q[k, 2]) < stand:  # it stands
                    e.append(((q[k, 1] - a[k, 1]) / (clips[c] / n) - r.speed[c]) / r.speed[c])
            out.append("%s %.0f/%.0f %% (%d of %d frames)" % (b, 100 * np.median(np.abs(e)), 100 * np.quantile(np.abs(e), 0.9), len(e), n) if e else b + " never stands")
        print("SLIDE %s %s: %.2f m/s, %s" % (cid, c, r.speed[c], ", ".join(out)))


if __name__ == "__main__":
    import sys
    for c_ in sys.argv[1:] or list(FACES):
        slide(c_)

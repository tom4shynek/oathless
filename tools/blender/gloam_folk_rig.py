"""Bones, weights and movements of the folk of the Gloamfields (gloam_folk.py makes them and imports this).

The finished file remembers which vertex belongs to which part (mesh extras "parts"), so nothing is guessed by distance:
what is held, worn on the head or hung up is 100 % on one bone; skirts, shawls and sleeves have their own rules."""
import json
import math
import os

import numpy as np

import plains_folk as PF
from plains_folk import R, V, aside, bio, grip_of, lerp, nrm, reap_clips, spear_clips, ss, staff_clips  # noqa: F401
import gloam_folk as GF

k_ = lambda t, *keys: float(R.key(t, *keys))  # noqa: E731


def labels(cid, prims):
    """Name of the part for every vertex of every primitive."""
    g = json.load(open(os.path.join(R.OUT, cid + ".gltf")))
    out = []
    for runs, (_, P, _) in zip(g["meshes"][0]["extras"]["parts"], prims):
        a = np.concatenate([np.full(n, name, dtype=object) for name, n in runs])
        assert len(a) == len(P), (cid, len(a), len(P))
        out.append(a)
    return out


# ------------------------------------------------------------------ rules for the weights: f(P, w, col) changes w

def only(*names):
    def f(P, w, col):
        keep = [i for n, i in col.items() if any(n.startswith(x) for x in names)]
        lost = [i for i in range(w.shape[1]) if i not in keep]
        w[:, lost] = 0
        low = w.sum(1) < 1e-4
        if low.any() and not low.all():
            good = np.nonzero(~low)[0]
            for i in np.nonzero(low)[0]:
                w[i] = w[good[np.linalg.norm(P[good] - P[i], axis=1).argmin()]]
        elif low.all():
            w[:, col[names[0]] if names[0] in col else keep[0]] = 1
    return f


def dress(z0, z1, legs=0.5, tail=0.0, y0=0.1, arm=0.0):
    """Cloth on the body: above z0 it goes with the back (and `arm` of the shoulders), below it hangs from the hips and follows both legs a little."""
    def f(P, w, col):
        for n, i in col.items():
            if n.startswith("arm"):
                w[:, i] *= arm if n.endswith("1") else 0
        w[:, col["head"]] = 0
        w[:, col["chest"]] += 1e-3
        w /= w.sum(1)[:, None]
        a = ss(z0, z1, P[:, 2])
        s = ss(-0.14, 0.14, P[:, 0])
        back = ss(y0, y0 + 0.2, P[:, 1]) * tail if tail else 0 * a
        m = np.zeros_like(w)
        m[:, col["hips"]] = 1 - a * legs
        shin = ss(lerp(z0, z1, 0.6), z1, P[:, 2]) * 0.45
        for side, x in (("L", s), ("R", 1 - s)):
            m[:, col["leg%s1" % side]] = a * legs * x * (1 - shin)
            m[:, col["leg%s2" % side]] = a * legs * x * shin
        if tail:
            m *= (1 - back)[:, None]
            m[:, col["cape1"]] += back * (1 - a)
            m[:, col["cape2"]] += back * a
        b = ss(z0 + 0.08, z0 - 0.02, P[:, 2])[:, None]
        w[:] = w * (1 - b) + m * b
    return f


def fists(grips, r=0.085):
    """The hand that holds does not slip: all round the grip is one bone."""
    base = only("arm")

    def f(P, w, col):
        base(P, w, col)
        for side, g in grips.items():
            a = ss(r * 1.35, r, np.linalg.norm(P - g, axis=1))[:, None]
            m = np.zeros_like(w)
            m[:, col["arm%s3" % side]] = 1
            w[:] = w * (1 - a) + m * a
    return f


def below(z, bone, under):
    """Rigid on `bone`, but what hangs below z on `under`."""
    def f(P, w, col):
        w[:] = 0
        w[P[:, 2] >= z, col[bone]] = 1
        w[P[:, 2] < z, col[under]] = 1
    return f


class To:
    """Straw, fringes, herbs: each strand goes stiffly with the very spot of the named parts it grows from."""

    def __init__(self, *parts):
        self.parts = parts


# ------------------------------------------------------------------ things that hang from a hand

class Hung:
    """A bone that keeps hanging down whatever the hand does: L = from its knot to the middle of the thing, r = the thing's half size."""

    def __init__(self, bone, parent, at, L, r, lie=(-1, -0.2), flat=False, sway=7.0):
        self.bone, self.parent, self.at, self.L, self.r, self.lie, self.flat, self.sway = bone, parent, V(*at).astype(float), L, r, nrm(V(lie[0], lie[1], 0)).astype(float), flat, sway


class Hat:
    """The hat: 100 % its own bone, which sits on the head till its owner falls; then it rolls off and stays lying behind the head."""

    def __init__(self, cid, side=0.12, yaw=60):
        H = GF.HEADS[cid]
        c, tilt, R_ = GF.HATS[cid]
        self.at, self.M, self.R, self.side, self.yaw = H.at(*c).astype(float), (H.M @ tilt).astype(float), R_ * H.k, side, yaw


def between(A, B, u):
    """From one turn to another."""
    if u <= 0 or u >= 1:
        return A if u <= 0 else B
    D = A.T @ B
    a = math.acos(max(-1.0, min(1.0, (np.trace(D) - 1) / 2)))
    if a < 1e-4:
        return B
    ax = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]])
    n = np.linalg.norm(ax)
    if n < 1e-3:
        w, v = np.linalg.eigh((D + D.T) / 2)
        ax, n = v[:, -1], 1.0
    ax = ax / n
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return A @ (np.eye(3) + math.sin(a * u) * K + (1 - math.cos(a * u)) * K @ K)


def laid(make, axis, flat, to=(-0.55, 0.85), h=0.0, hat=None, face=0.0, rest=0.05):
    """Dead: the hand sinks to the ground, what it held lies flat beside the body (axis = the shaft, flat = the side its blade spreads to)."""
    a = nrm(V(*axis)).astype(float)
    b = V(*flat).astype(float)
    b = b - a * (b @ a)
    b /= np.linalg.norm(b)
    F0 = np.stack([a, b, np.cross(a, b)], 1)
    d = np.array([to[0], to[1], 0.0]) / math.hypot(*to)

    def clips_of(r):
        clips = make(r)
        L, die = clips["die"]

        def f(p, t):
            die(p, t)
            u = k_(t, (0.3, 0), (0.72, 1))
            if face:
                p.R["head"] = p.R["head"] @ R.rot(z=face * k_(t, (0.5, 0), (0.88, 1)), x=0.2 * abs(face) * k_(t, (0.5, 0), (0.88, 1)))
            if u > 0:
                for _ in range(2):
                    dz = ground(r, p)
                    dz = dz if t > 0.45 else max(0.0, dz)
                    G = p.globals()
                    M, o = G["armR3"]
                    n = np.array([0, 0, 1.0]) if (M @ F0[:, 2])[2] > -0.2 else np.array([0, 0, -1.0])
                    F1 = np.stack([d, np.cross(n, d), n], 1)
                    tgt = o.copy()
                    tgt[2] = lerp(o[2], h - dz, u)
                    p.reach("armR1", "armR2", "armR3", tgt, between(M, F1 @ F0.T, u))
                    M, o = p.globals()["armL3"]  # the empty hand sinks too
                    p.reach("armL1", "armL2", "armL3", np.array([o[0], o[1], lerp(o[2], min(o[2], h + rest - dz), u)]), M)
            if hat is not None:
                G = p.globals()
                M, o = G["head"]
                dz = ground(r, p)
                dz = dz if t > 0.45 else max(0.0, dz)
                v = k_(t, (0.36, 0), (0.8, 1))
                base = M @ (r.head["hat"] - r.head["head"]) + o
                up = M @ (hat.at - r.head["head"]) + o - o
                away = np.array([up[0], up[1], 0.0])
                away /= max(np.linalg.norm(away), 1e-6)
                goal = base + away * hat.R * 0.75 + np.array([hat.side, 0, 0])
                goal[2] = 0.055 * hat.R / 0.25 - dz
                pos = lerp(base, goal, v) + np.array([0, 0, 0.16 * math.sin(math.pi * v)])
                W = between(M, R.rot(z=hat.yaw) @ R.rot(x=5, y=4) @ hat.M.T, v)
                p.T["hat"], p.R["hat"] = M.T @ (pos - base), M.T @ W
        clips["die"] = (L * 1.1, f)
        if hat is not None:  # every clip says where the hat is, else one that follows "die" would leave it lying in the air
            for name in [n for n in clips if n != "die"]:
                L_, fn = clips[name]

                def g(p, t, fn=fn):
                    fn(p, t)
                    p.T["hat"] = np.array([0, 0, 4e-5 * math.sin(math.pi * t)])
                clips[name] = (L_, g)
        return clips
    return clips_of


def ground(r, p):
    """How far a dying body will be let down or lifted, exactly as creatures_rig.py does it."""
    BP, BW = r.body_
    G = p.globals()
    z = sum(BW[:, i] * ((BP - r.head[n]) @ G[n][0].T + G[n][1])[:, 2] for i, n in enumerate(r.names))
    return -np.percentile(z, 1.5)


DUTY = {"walk": 0.62, "run": 0.42}  # as in creatures_rig.py, from which the speeds come


def soles(cid, r):
    """Of the finished model: where the heel and the ball of each foot touch the ground, seen from the ankle (y, z)."""
    import os
    _, prims = R.read(os.path.join(R.OUT, cid + ".gltf"))
    lab, P = np.concatenate(labels(cid, prims)), np.concatenate([p for _, p, _ in prims])
    P = P[np.isin(lab, ("clogs", "bones"))]
    out = {}
    for s in "LR":
        a = r.head["leg%s3" % s]
        Q = P[(np.linalg.norm((P - a)[:, :2], axis=1) < 0.3) & (P[:, 0] * a[0] > 0)]
        Q = Q[Q[:, 2] < Q[:, 2].min() + 0.015]
        lo, hi = Q[:, 1].min(), Q[:, 1].max()
        out[s] = np.array([hi - a[1] - 0.01, Q[:, 2].min() - a[2]]), np.array([lerp(lo, hi, 0.25) - a[1], Q[:, 2].min() - a[2]])
    T = np.concatenate([p for _, p, _ in prims])[np.isin(lab, [n for n, q in RULES[cid].items() if q == "armR3"])]
    if not len(T):  # the miller: his stone hangs from a bone of its own
        out["tool"] = np.zeros((1, 3))
        return out
    d = T - r.head["armR3"]
    far = d[np.argsort(d @ nrm(d[np.linalg.norm(d, axis=1).argmax()]))]
    out["tool"] = np.concatenate([far[:12], far[-12:]])  # both ends of what the right hand holds
    return out


def firm(make, cid):
    """Feet that hold the ground: they come down on the heel, stand still under the moving body and roll off over the ball."""
    def clips_of(r):
        clips = make(r)
        m = r.c["moves"]
        sole = soles(cid, r)

        def targets(name, t):
            duty, S = DUTY[name], m[name]
            strike, push = (-12, 26) if name == "walk" else (-6, 34)
            off = {}

            def stand(s, q):
                pitch = strike * k_(q, (0, 1), (0.2, 0)) if q < 0.5 else push * k_(q, (0.62, 0), (1, 1))
                c = sole[s][0 if pitch < 0 else 1]
                a = math.radians(pitch)
                y, z = c[0] * math.cos(a) - c[1] * math.sin(a), c[0] * math.sin(a) + c[1] * math.cos(a)
                return np.array([c[0] - y - S / 2 + S * q, c[1] - z]), pitch
            for s, ph in (("L", 0.0), ("R", 0.5)):
                u = (t + ph) % 1.0
                if u < duty:
                    a, pitch = stand(s, u / duty)
                else:
                    v = (u - duty) / (1 - duty)
                    (a, p0), (b, p1) = stand(s, 1.0), stand(s, 0.0)
                    g = 0.5 * S * (1 - duty) / duty  # it leaves and comes with some of the speed of the ground
                    h00, h10, h01, h11 = 2 * v ** 3 - 3 * v * v + 1, v ** 3 - 2 * v * v + v, 3 * v * v - 2 * v ** 3, v ** 3 - v * v
                    up = m["lift"] * (1.8 if name == "run" else 1.0) * math.sin(math.pi * v)
                    a = np.array([h00 * a[0] + h01 * b[0] + (h10 + h11) * g, h00 * a[1] + h01 * b[1] + up])
                    pitch = k_(v, (0, p0), (0.35, p0 + 6), (1, p1))
                off[s] = ((0, a[0], a[1]), pitch)
            return off

        for name in ("walk", "run"):
            L, fn = clips[name]
            sink = 0.0
            for t in np.linspace(0, 1, 41)[:-1]:  # how much lower he must go so that no standing leg is too short
                p = R.Pose(r)
                fn(p, t)
                G, off = p.globals(), targets(name, t)
                for s, ph in (("L", 0.0), ("R", 0.5)):
                    if (t + ph) % 1.0 < DUTY[name]:
                        hip, up, low, end = G["leg%s1" % s][1], *(r.head["leg%s%d" % (s, i)] for i in (1, 2, 3))
                        # the feet of a walker stand under the middle of the body
                        mid = np.array([end[0], (r.head["legL3"][1] + r.head["legR3"][1]) / 2, end[2]])
                        d = mid + np.array(off[s][0]) - hip
                        reach = 0.985 * (np.linalg.norm(low - up) + np.linalg.norm(end - low))
                        flat = math.hypot(d[0], d[1])
                        sink = max(sink, -d[2] - math.sqrt(max(reach * reach - flat * flat, 0.0)))

            def go(p, t, fn=fn, name=name, sink=sink):
                fn(p, t)
                p.T["body"] = np.asarray(p.T.get("body", np.zeros(3)), float) - np.array([0, 0, sink])
                R.feet(p, targets(name, t), 1.0)
                M, o = p.globals()["armR3"]
                deep = -0.02 - ((sole["tool"] @ M.T)[:, 2].min() + o[2])
                if deep > 0:  # the staff strikes the ground, it does not go through it
                    p.reach("armR1", "armR2", "armR3", o + np.array([0, 0, deep]), M)
            clips[name] = (L, go)
            r.sink = {**getattr(r, "sink", {}), name: sink}
        return clips
    return clips_of


class Flap:
    """One side of a stiff apron: its own bone, hinged at the belly. Alive it follows the thigh by a share, dead it sinks on to it."""

    def __init__(self, side, at, share=0.62, press=24.0):
        self.bone, self.leg, self.at, self.share, self.press = "apron" + side, "leg%s1" % side, V(*at).astype(float), share, press


def flaps(make, things):
    def clips_of(r):
        clips = make(r)
        for name, (L, fn) in list(clips.items()):
            def f(p, t, fn=fn, name=name):
                fn(p, t)
                G = p.globals()
                MH, oH = G["hips"]
                u = k_(t, (0.12, 0), (0.5, 1)) if name == "die" else 0.0
                for h in things:
                    ML, oL = G[h.leg]
                    W = between(MH, ML, lerp(h.share, 1.0, u))
                    pos = oL + W @ (h.at - r.head[h.leg])
                    p.R[h.bone] = MH.T @ W @ R.rot(x=h.press * u)
                    p.T[h.bone] = MH.T @ (pos - oH) - (h.at - r.head["hips"])
            clips[name] = (L, f)
        return clips
    return clips_of


def flapping(z0, z1):
    """Above z0 cloth on the body, below z1 all on the two flaps."""
    top = dress(1.08, 0.55, 0.0, arm=0.0)

    def f(P, w, col):
        top(P, w, col)
        a = ss(z0, z1, P[:, 2])[:, None]
        s = ss(-0.14, 0.14, P[:, 0])
        m = np.zeros_like(w)
        m[:, col["apronL"]], m[:, col["apronR"]] = s, 1 - s
        w[:] = w * (1 - a) + m * a
    return f


def hangs(make, things, swing=None):
    def clips_of(r):
        clips = make(r)
        for name, (L, fn) in list(clips.items()):
            def f(p, t, fn=fn, name=name):
                fn(p, t)
                drop = 0.0
                if name == "die":
                    d = ground(r, p)
                    drop = d if t > 0.45 else max(0.0, d)
                for h in things:
                    G = p.globals()
                    M, o = G[h.parent]
                    base = M @ (r.head[h.bone] - r.head[h.parent]) + o
                    z = base[2] + drop
                    rest = lerp(h.r, h.flat, k_(t, (0.42, 0), (0.7, 1))) if h.flat and name == "die" else h.r  # on its edge, then on its face
                    phi = swing(name, t) if swing else None
                    if phi is None:
                        s = h.sway
                        x, y = {"idle": (0.35 * s * R.wave(t), 0.25 * s * R.wave(t, 0.2)), "walk": (s * R.wave(t, 0.1), 0.5 * s * R.wave(t, 0.3)), "run": (14 + 1.6 * s * R.wave(t, 0.1), 0.6 * s * R.wave(t, 0.3)),
                                "hurt": (-3 * s * k_(t, (0, 0), (0.4, 1), (1, 0)), 0), "die": (0, 0)}.get(name, (-3.2 * s * k_(t, (0.15, 0), (0.42, 1), (0.62, -1), (0.82, 0.5), (1, 0)), 0))
                        W = R.rot(x=x, y=y)
                    else:
                        W = R.rot(x=phi)
                    c = min(1.0, max(-0.2, (z - rest) / h.L))
                    if z - h.L * W[2, 2] < rest and c < 1:  # it reaches the ground: it leans out, at last it lies
                        a = math.acos(c)
                        away = h.lie if phi is None else np.array([0.0, -1.0, 0.0])
                        if name != "die" and phi is None:
                            away = np.array([0.0, -1.0, 0.0])
                        dn = np.array([0, 0, -math.cos(a)]) + away * math.sin(a)
                        ax = np.cross([0, 0, -1.0], dn)
                        ax /= max(np.linalg.norm(ax), 1e-6)
                        K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
                        W = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
                        if h.flat and name == "die":
                            W = W @ R.rot(z=math.degrees(math.atan2(-h.lie[0], h.lie[1])) * ss(0.35, 1.45, a))
                    p.R[h.bone] = M.T @ W
            clips[name] = (L, f)
        return clips
    return clips_of


# ------------------------------------------------------------------ movements of their own

def gaze(make, deg):
    """Alive the head is held up a little, so that the eyes show to the camera high above."""
    def clips_of(r):
        clips = make(r)
        for name, (L, fn) in list(clips.items()):
            def f(p, t, fn=fn, dead=name == "die"):
                fn(p, t)
                u = 1 - k_(t, (0.1, 0), (0.5, 1)) if dead else 1.0
                p.turn("head", x=-deg * u)
            clips[name] = (L, f)
        return clips
    return clips_of


def tired(make, nod=1.0):
    """The Hexed: the head hangs and jerks up now and then, as in one who falls asleep standing."""
    def clips_of(r):
        clips = make(r)
        L, idle0 = clips["idle"]

        def idle(p, t):
            idle0(p, t)
            n = k_(t, (0, 0), (0.45, 1), (0.52, 1.1), (0.57, -0.25), (0.66, 0), (1, 0))
            p.turn("head", x=11 * nod * n, z=5 * R.wave(t, 0.1), y=6 * n)
            p.turn("chest", x=2.5 * nod * n)
        clips["idle"] = (L * 1.35, idle)
        for name in ("walk",):
            Lw, w0 = clips[name]

            def walk(p, t, w0=w0):
                w0(p, t)
                p.R["head"] = p.R["head"] @ R.rot(x=4 + 3 * R.wave(2 * t), y=5 * R.wave(t))
            clips[name] = (Lw, walk)
        return clips
    return clips_of


def low_reap(r):
    """As the corn is cut: the blade low, a half circle from right to left, the whole back in it."""
    clips = reap_clips(r)
    H = r.c["hips"][2]

    def reap(p, t):
        w = R.key(t, (0, (0, 0)), (0.38, (1, 0)), (0.56, (0, 1)), (0.7, (0, 0.95)), (1, (0, 0)))
        up, out = float(w[0]), float(w[1])
        level = k_(t, (0, 0), (0.32, 1), (0.7, 1), (1, 0))
        s = np.array([0.0, 0.03 * up - 0.14 * out, -0.05 * up - 0.09 * out]) * H
        p.shift("body", s)
        p.turn("body", z=-17 * up + 15 * out, x=5 * level)
        p.turn("spine", z=-16 * up + 17 * out, x=7 * level)
        p.turn("chest", z=-15 * up + 18 * out, x=6 * level)
        p.turn("head", z=36 * up - 32 * out, x=-14 * level)
        p.turn("armL1", x=-34 * up - 8 * out, y=-16 * up - 14 * out)
        p.turn("armL2", x=-20 * up)
        a = np.array([-0.1 * up + 0.24 * out, 0.1 * up - 0.27 * out, 0.0 * up - 0.06 * out])
        p.reach("armR1", "armR2", "armR3", r.head["armR3"] + s + a, R.rot(x=98 * level, z=-64 * up + 62 * out) @ R.rot(z=25 * level))  # turned in the fist till the blade lies flat
        R.feet(p, {"L": ((0, -0.12 * H * k_(t, (0.3, 0), (0.48, 1), (0.72, 1), (1, 0)), 0.06 * H * k_(t, (0.28, 0), (0.39, 1), (0.5, 0)) + 0.05 * H * k_(t, (0.72, 0), (0.86, 1), (1, 0))), 0)})
    clips["attack"] = (0.95 * r.c["moves"].get("slow", 1.0), reap)
    return clips


def flail(r):
    """The millstone goes back, over the head and down in front of him; the ground takes it."""
    clips = R.two_clips(r)
    H = r.c["hips"][2]

    def smash(p, t):
        w = R.key(t, (0, (0, 0)), (0.36, (1, 0)), (0.52, (0, 1)), (0.7, (0, 1)), (1, (0, 0)))
        up, down = float(w[0]), float(w[1])
        p.shift("body", np.array([0.02 * up, 0.1 * up - 0.24 * down, -0.03 * up - 0.13 * down]) * H)
        p.turn("body", x=-5 * up + 9 * down, z=-13 * up + 11 * down)
        p.turn("spine", x=-8 * up + 13 * down, z=-12 * up + 10 * down)
        p.turn("chest", x=-8 * up + 11 * down, z=-12 * up + 12 * down)
        p.turn("head", x=8 * up - 22 * down, z=26 * up - 22 * down)
        p.turn("armR1", x=-138 * up - 52 * down, y=16 * up - 4 * down)
        p.turn("armR2", x=-22 * up + 26 * down)
        p.turn("armL1", x=-24 * up + 24 * down, y=-16 * up - 14 * down)
        p.turn("armL2", x=-16 * up)
        f = k_(t, (0.3, 0), (0.48, -1), (0.76, -1), (1, 0))
        hop = k_(t, (0.28, 0), (0.39, 1), (0.5, 0))
        back = k_(t, (0.76, 0), (0.88, 1), (1, 0))
        R.feet(p, {"L": ((0, 0.3 * H * f, 0.14 * H * hop + 0.06 * H * back), -12 * hop), "R": ((0, 0, 0), 12 * down)})
    clips["attack"] = (1.5, smash)
    return clips


def flail_swing(name, t):
    """The angle of the rope, in degrees, through a whole circle: down, back, up, over, in front."""
    if name != "attack":
        return None
    return -k_(t, (0, 0), (0.1, 16), (0.3, -95), (0.4, -185), (0.46, -265), (0.52, -343), (0.72, -343), (0.86, -374), (1, -360))


# ------------------------------------------------------------------ the six

RULES, HUNG = {}, {}


def maker(cid, d, hung=(), hat=None, flap=()):
    def make():
        r = R.biped(d, 1)
        for h in hung:
            r.bone(h.bone, h.parent, h.at, h.at - V(0, 0, h.L), 0.001)
        if hat is not None:
            r.bone("hat", "head", hat.at, hat.at + V(0, 0, 0.1), 0.001)
        for h in flap:
            r.bone(h.bone, "hips", h.at, h.at - V(0, 0, 0.3), 0.001)
        for bone in ["armR3"] + [h.bone for h in hung] + ["hat"] * (hat is not None):
            r.hold(bone, (9, 9, 9), (9, 9, 9.1), 0.0005)  # nothing is caught by distance; it only says what is carried

        def own(r, prims, W):
            col = {n: i for i, n in enumerate(r.names)}
            lab = labels(cid, prims)
            rules = RULES[cid]
            missing = {n for a in lab for n in set(a)} - set(rules)
            assert not missing, (cid, "no rule for", missing)
            for (name, P, F), w, a in zip(prims, W, lab):
                for n in set(a):
                    v, q = a == n, rules[n]
                    if isinstance(q, To):
                        continue
                    m = w[v]
                    for h in [h.bone for h in (*hung, *flap)] + ["hat"] * (hat is not None):
                        m[:, col[h]] = 0
                    if isinstance(q, str):
                        m[:] = 0
                        m[:, col[q]] = 1
                    else:
                        m += 1e-9
                        q(P[v], m, col)
                        m[m < 0] = 0
                        m /= m.sum(1)[:, None]
                    w[v] = m
            for (name, P, F), w, a in zip(prims, W, lab):
                for n in set(a):
                    if not isinstance(rules[n], To):
                        continue
                    QP = np.concatenate([p[b == x] for (_, p, _), b in zip(prims, lab) for x in rules[n].parts])
                    QW = np.concatenate([u[b == x] for u, b in zip(W, lab) for x in rules[n].parts])
                    idx = np.nonzero(a == n)[0]
                    _, ii, _ = R.islands(P, F)
                    for i in np.unique(ii[idx]):
                        v = idx[ii[idx] == i]
                        dd = np.min([np.linalg.norm(QP - P[x], axis=1) for x in v[:2]], 0)
                        w[v] = QW[dd.argmin()]
            body = [(P, w) for (name, P, _), w in zip(prims, W) if name not in ("fur", "leaf")]
            BP, BW = np.concatenate([b[0] for b in body])[::7], np.concatenate([b[1] for b in body])[::7]
            free = np.ones(len(BP), bool)
            for bone, *_ in r.held:
                free &= BW[:, col[bone]] < 0.99
            r.body_ = BP[free], BW[free]
            stiff = {n: q for n, q in rules.items() if isinstance(q, str)}
            print("STIFF", cid, {n: q for n, q in stiff.items() if any((a == n).any() for a in lab)}, "all one bone:",
                  all(float(w[a == n][:, col[q]].min()) == 1.0 for n, q in stiff.items() for w, a in zip(W, lab) if (a == n).any()))
            return W
        r.own = own
        return r
    return make


LEGS, BODY = only("leg", "hips"), only("hips", "spine", "chest", "body")
def clogs(P, w, col):
    """Wood does not bend: each clog goes with its own foot."""
    w[:] = 0
    w[P[:, 0] > 0, col["legL3"]] = 1
    w[P[:, 0] <= 0, col["legR3"]] = 1


HEADGEAR = {n: "head" for n in ("sack", "sack_cord", "eyes", "face", "eyeballs", "hat", "hat_band", "hair", "feathers", "thorns")}


def register(cid, d, clips, rules, hung=(), swing=None, hat=None, flap=()):
    RULES[cid] = {**HEADGEAR, "hose": LEGS, "bands": LEGS, "clogs": clogs, **({n: "hat" for n in ("hat", "hat_band", "feathers", "thorns")} if hat is not None else {}), **rules}
    clips = firm(clips, cid)
    clips = flaps(clips, flap) if flap else clips
    R.CREATURES[cid] = (maker(cid, d, hung, hat, flap), hangs(clips, hung, swing) if hung else clips)
    R.SOFT[cid] = 0.016


def bag(P, w, col):
    """The bag hangs from the hip, its strap lies on the smock."""
    dress(0.92, 0.6, 0.72, arm=0.6)(P, w, col)
    a = ss(0.19, 0.15, np.linalg.norm((P - V(0.235, 0.02, 0.8)) * V(1, 1, 0.9), axis=1))[:, None]
    m = np.zeros_like(w)
    m[:, col["hips"]] = 1
    w[:] = w * (1 - a) + m * a


_g = GF.grip(GF.FA_ARMS)
FARMER = bio(GF.FA_ARMS, GF.FA_LEGS, (0, 0.05, 0.88), (0, 0.0, 1.12), (0, -0.12, 1.34), (0, -0.23, 1.6), (0.15, 0.17, 0.12), (0.075, 0.06, 0.045), (0.09, 0.066, 0.05), 0.19, [],
             {"walk": 0.3, "walk_t": 1.25, "run": 0.62, "run_t": 0.66, "lift": 0.045, "drop": -50, "heavy": 1.2, "slow": 1.1, "carry": 0.05, "carry_l": 0.45, "attack": "strike", "strike": ((0, 0, 0), (0, 0, 0), (0, 0, 0, 0))})
register("hexed_farmer", FARMER, laid(gaze(tired(spear_clips), 17), GF.FORK, (1, 0, 0), face=24),
         {"smock": dress(0.92, 0.6, 0.72, arm=0.6), "sleeves": only("arm", "chest"), "hands": fists({"R": _g}), "belt": dress(0.92, 0.6, 0.72, arm=0.6), "bag": bag, "fork": "armR3", "fork_iron": "armR3", "fork_tie": "armR3", "straw": To("bag", "sack")})

_g = GF.grip(GF.RE_ARMS)
REAPER = bio(GF.RE_ARMS, GF.RE_LEGS, (0, 0.03, 1.1), (0, 0.0, 1.4), (0, -0.06, 1.72), (0, -0.13, 2.05), (0.13, 0.15, 0.12), (0.065, 0.05, 0.042), (0.08, 0.055, 0.045), 0.19, [],
             {"walk": 0.36, "walk_t": 1.35, "run": 0.66, "run_t": 0.74, "lift": 0.05, "drop": -50, "heavy": 1.5, "slow": 1.2, "carry": 0.05, "carry_l": 0.55, "attack": "strike", "strike": ((0, 0, 0), (0, 0, 0), (0, 0, 0, 0))})
_hat = Hat("hexed_reaper", 0.22)
register("hexed_reaper", REAPER, laid(gaze(tired(low_reap, 0.7), 12), GF.SNATH, (0.9, -0.42, 0), (-0.75, 0.65), hat=_hat, face=22, rest=0.14),
         {"coat": dress(1.1, 0.7, 0.72, arm=0.5), "cape": dress(1.1, 0.7, arm=0.6), "sleeves": only("arm", "chest"), "hands": fists({"R": _g}), "cords": None, "straw": To("sack", "cape", "sleeves", "coat"),
          "scythe": "armR3", "scythe_blade": "armR3", "scythe_iron": "armR3", "scythe_tie": "armR3"}, hat=_hat)


def cords(P, w, col):
    """One rope round the hat, one round the waist."""
    w[:] = 0
    w[P[:, 2] > 1.6, col["hat"]] = 1
    w[P[:, 2] <= 1.6, col["hips"]] = 1


RULES["hexed_reaper"]["cords"] = cords

_g = GF.grip(GF.MI_ARMS, "R", 0.115)
MILLER = bio(GF.MI_ARMS, GF.MI_LEGS, (0, 0.02, 1.02), (0, 0.0, 1.45), (0, -0.14, 1.83), (0, -0.27, 2.2), (0.3, 0.32, 0.18), (0.14, 0.11, 0.08), (0.17, 0.125, 0.09), 0.29, [],
             {"walk": 0.36, "walk_t": 1.4, "run": 0.62, "run_t": 0.86, "lift": 0.05, "drop": 0, "heavy": 1.5, "slow": 1.35, "carry": 0.12, "carry_l": 0.6, "attack": "strike", "strike": ((0, 0, 0), (0, 0, 0), (0, 0, 0, 0))})
_h = [Hung("stone", "armR3", _g, GF.STONE_Z, GF.STONE_R, lie=(-1, -0.35), flat=0.07, sway=5)]
register("hexed_miller", MILLER, laid(gaze(tired(flail, 0.6), 17), (0, 0, -1), (0, 1, 0), (-1, -0.35), h=0.06, face=22),
         {"shirt": dress(1.02, 0.7, 0.6, arm=0.6), "sleeves": only("arm", "chest"), "hands": fists({"R": _g}, 0.12), "apron": flapping(1.12, 0.86), "strings": None, "millstone": "stone", "rope": "stone", "stone_loop": "stone",
          "fist_rope": only("armR2", "armR3")}, _h, flail_swing, flap=[Flap("L", (0.12, -0.38, 1.02)), Flap("R", (-0.12, -0.38, 1.02))])
RULES["hexed_miller"]["strings"] = dress(1.2, 0.7, 0.3, arm=0.2)

_g = GF.grip(GF.HW_ARMS, "R", 0.058)
HEDGE = bio(GF.HW_ARMS, GF.HW_LEGS, (0, 0.06, 0.64), (0, 0.01, 0.87), (0, -0.12, 1.06), (0, -0.21, 1.33), (0.13, 0.14, 0.12), (0.062, 0.05, 0.04), (0.07, 0.045, 0.036), 0.16, [],
            {"walk": 0.3, "walk_t": 1.05, "run": 0.56, "run_t": 0.6, "lift": 0.045, "drop": -50, "slow": 1.15, "attack": "cast", "carry": 0.08, "carry_l": 0.3})
E_ = V(0, 0, 0) + _g + GF.CROOK * (0.98 * 0.8) + V(-0.115, -0.06, 0.2)
_h = [Hung("lantern", "armR3", E_, 0.35, 0.075, lie=(-1, -0.3), sway=8)]
SHAWLS = dress(0.7, 0.4, arm=0.45)
_hat = Hat("hedge_witch", 0.05)
register("hedge_witch", HEDGE, laid(staff_clips, GF.CROOK, (-0.88, -0.47, 0), (-0.6, 0.8), hat=_hat, face=20),
         {"gown": dress(0.66, 0.25, 0.7), "apron": dress(0.7, 0.25, 0.7), "sleeves": only("arm", "chest"), "shawl": SHAWLS, "overshawl": SHAWLS, "knot": "chest", "hands": fists({"R": _g}, 0.07), "staff": "armR3",
          "staff_cord": below(float(E_[2]) - 0.02, "armR3", "lantern"), "gourd": "lantern", "gourd_light": "lantern", "ribbons": "armR3", "belt": "hips", "herbs": "hips", "fringe": To("shawl", "overshawl")}, _h, hat=_hat)


def staff_cord(P, w, col):
    w[:] = 0
    v = (np.hypot(P[:, 0] - E_[0], P[:, 1] - E_[1]) < 0.012) & (P[:, 2] < E_[2] - 0.016)
    w[v, col["lantern"]] = 1
    w[~v, col["armR3"]] = 1


RULES["hedge_witch"]["staff_cord"] = staff_cord

_g, _l = GF.grip(GF.WM_ARMS, "R", 0.068), GF.grip(GF.WM_ARMS, "L", 0.068)
MATRON = bio(GF.WM_ARMS, GF.WM_LEGS, (0, 0.03, 1.02), (0, 0.01, 1.32), (0, -0.045, 1.6), (0, -0.12, 1.95), (0.12, 0.13, 0.11), (0.06, 0.052, 0.045), (0.075, 0.05, 0.04), 0.18, [],
             {"walk": 0.32, "walk_t": 1.35, "run": 0.62, "run_t": 0.74, "lift": 0.035, "drop": -50, "heavy": 2.0, "slow": 1.3, "attack": "cast", "carry": 0.05, "carry_l": 0.25}, cape=[(0, 0.13, 1.1), (0, 0.22, 0.6), (0, 0.36, 0.05)])
_h = [Hung("censer", "armL3", _l, 0.36, 0.085, lie=(1, -0.3), sway=9)]
_hat = Hat("witch_matron", 0.05)
register("witch_matron", MATRON, laid(gaze(PF.solemn(staff_clips, 0.6), 9), (0, -0.03, 1), (1, 0, 0), (-0.6, 0.8), h=0.025, hat=_hat, face=20),
         {"dress": dress(1.04, 0.5, 0.75, 0.7, 0.12), "underdress": dress(1.04, 0.5, 0.75, 0.6, 0.12), "sleeves": only("arm", "chest"), "shawl": dress(1.0, 0.6, arm=0.45), "pin": "chest", "hands": fists({"R": _g, "L": _l}, 0.075), "broom": "armR3", "bindings": "armR3",
          "twigs": "armR3", "censer": "censer", "chains": "censer", "embers": "censer", "belt": dress(1.04, 0.5, 0.75), "fringe": To("shawl"), "charms": "hips"}, _h, hat=_hat)

_g = GF.SW_GRIP
WALKER = dict(R.SKELETON, held=[], moves=dict(R.SKELETON["moves"], heavy=1.25, slow=1.15, walk=0.38, walk_t=1.25, run=0.72, run_t=0.7, lift=0.055))
SK_ = {n: (lambda P, w, col: None) for n in ("bones",)}
register("shroud_walker", WALKER, laid(R.two_clips, GF.SW_AX, (1, 0, 0), (-0.8, 0.6), h=0.1, face=20, rest=0.12),
         {**SK_, "skull": "head", "teeth": "head", "ey": "head", "spade": "armR3", "spade_iron": "armR3", "ropes": None, "earth": only("chest", "hips"), "roots": To("bones"), "grass": To("earth"), "shroud": None})


def shroud(P, w, col):
    """Over the skull it is the head's, on the shoulders the back's, below the ropes it hangs."""
    dress(0.98, 0.55, 0.72, arm=0.3)(P, w, col)
    a = ss(1.5, 1.6, P[:, 2])[:, None]
    m = np.zeros_like(w)
    m[:, col["head"]] = 1
    w[:] = w * (1 - a) + m * a


def grave_ropes(P, w, col):
    up = P[:, 2] > 1.12
    w[:] = 0
    w[up, col["chest"]] = 1
    w[~up, col["hips"]] = 1


def bones(P, w, col):
    g = ss(0.1, 0.075, np.linalg.norm(P - _g, axis=1))[:, None]
    m = np.zeros_like(w)
    m[:, col["armR3"]] = 1
    w[:] = w * (1 - g) + m * g


RULES["shroud_walker"].update(shroud=shroud, ropes=grave_ropes, bones=bones)


def check(cid):
    """What lies too deep, and how far the standing feet slide against the speed the game moves them with."""
    import os
    g, prims = R.read(os.path.join(R.OUT, cid + ".gltf"))
    make, clips_of = R.CREATURES[cid]
    r = make()
    W = np.concatenate(r.own(r, prims, R.skin(r, prims, R.SOFT[cid])))
    lab, P = np.concatenate(labels(cid, prims)), np.concatenate([p for _, p, _ in prims])
    clips = clips_of(r)

    def play(n, t, on=slice(None)):
        p = R.Pose(r)
        clips[n][1](p, t)
        if n == "die":
            d = ground(r, p)
            p.T["root"] = np.asarray(p.T.get("root", np.zeros(3)), float) + R.A(0, 0, d if t > 0.45 else max(0.0, d))
        G = p.globals()
        return sum(W[on, i:i + 1] * ((P[on] - r.head[b]) @ G[b][0].T + G[b][1]) for i, b in enumerate(r.names))
    for n in clips:
        z = np.min([play(n, t)[:, 2] for t in ((1.0,) if n == "die" else np.linspace(0, 1, 13))], 0)
        if n == "die":  # nothing it held may vanish in the grass or hang over it
            print("LIES", cid, {str(x): (round(float(z[lab == x].min()), 2), round(float(z[lab == x].max()), 2)) for x in np.unique(lab) if RULES[cid].get(str(x)) in ("armR3", "stone", "lantern", "censer", "hat")})
        print("LOW", cid, n, {str(x): round(float(z[lab == x].min()), 2) for x in np.unique(lab) if z[lab == x].min() < -0.05})
    for n in ("walk", "run"):
        v, out = r.speed[n], []
        for leg, ph in (("legL3", 0.0), ("legR3", 0.5)):
            on = np.nonzero((W.argmax(1) == r.names.index(leg)) & np.isin(lab, ("clogs", "bones")))[0]
            N = 60
            Q = np.array([play(n, t, on) for t in np.linspace(0, 1, N + 1)])
            s, z = np.diff(Q[..., 1], axis=0) / (clips[n][0] / N), (Q[1:, :, 2] + Q[:-1, :, 2]) / 2
            stand = [k for k in range(N) if ((k + 0.5) / N + ph) % 1.0 < DUTY[n]]
            low = z[stand].min(1)
            bad = np.array([np.median(np.abs(s[k][z[k] < z[k].min() + 0.006] - v)) / v for k in stand])  # what touches the ground in this moment
            out.append("median %.0f%%, worst %.0f%%, sole %.0f..%.0f mm" % (100 * np.median(bad), 100 * bad.max(), 1000 * low.min(), 1000 * low.max()))
        print("SLIDE", cid, n, "%.2f m/s" % v, "body lower by %.0f mm" % (1000 * r.sink[n]), out)

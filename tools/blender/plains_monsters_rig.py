"""Bones and movements of the plains' monsters (plains_monsters.py), on top of creatures_rig.py. The clips have the names
of the forest counterparts: willows = treants, crab = spider, water wisp = slime, moth = blighted treant, heron = crow."""
import json
import math
import os

import numpy as np

import creatures_rig as K
from creatures_rig import A, key, wave

FACES = {"willow_walker": ((0, -0.4, 2.35), 0.5), "elder_willow": ((0, -0.3, 3.3), 0.8), "crystal_crab": ((0, -0.45, 0.6), 0.5), "water_wisp": ((0, -0.2, 1.1), 0.5),
         "glow_moth": ((0, -0.35, 1.4), 0.4), "sky_heron": ((0, -0.4, 1.1), 0.25)}  # where to look for a close picture


# ---------------------------------------------------------------- weights by hand

def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def pieces(name, P, F):
    """For every vertex: the label of its loose piece, that piece's middle, lowest and highest corner."""
    if name in ("fur", "leaf"):
        lab = np.arange(len(P)) // 5
    else:
        _, lab, _ = K.islands(P, F)
    ids, at = np.unique(lab, return_inverse=True)
    at = at.ravel()
    n = np.bincount(at)
    mid = np.stack([np.bincount(at, P[:, i]) / n for i in range(3)], 1)
    lo, hi = np.full((len(ids), 3), 9e9), np.full((len(ids), 3), -9e9)
    np.minimum.at(lo, at, P)
    np.maximum.at(hi, at, P)
    return at, mid[at], lo[at], hi[at]


def give(r, w, on, bone):
    """These vertices go with this bone alone."""
    w[on] = 0
    w[on, r.names.index(bone)] = 1


def among(r, P, bones, soft):
    """Weights shared only by these bones, by distance."""
    D = np.stack([K.seg_dist(P, r.head[b], r.tail[b]) - r.radius[b] for b in bones], 1)
    W = np.exp(-(D - D.min(1)[:, None]) / (soft * r.k))
    W[W < 0.03] = 0
    W /= W.sum(1)[:, None]
    out = np.zeros((len(P), len(r.names)))
    for i, b in enumerate(bones):
        out[:, r.names.index(b)] = W[:, i]
    return out


def stiffen(at, W, P, r, bones):
    """Every piece takes the weights of its vertex nearest to these bones (feathers go with their foot)."""
    D = np.min([K.seg_dist(P, r.head[b], r.tail[b]) for b in bones], 0)
    order = np.lexsort((D, at))
    first = order[np.r_[True, at[order][1:] != at[order][:-1]]]
    best = np.zeros(at.max() + 1, int)
    best[at[first]] = first
    return W[best[at]]


def partly(R, f):
    """A share f of a turn."""
    c = max(-1.0, min(1.0, (np.trace(R) - 1) / 2))
    a = math.acos(c)
    v = A(R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1])
    if a < 1e-4 or np.linalg.norm(v) < 1e-6:
        return np.eye(3)
    v, a = K.unit(v), a * f
    X = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + math.sin(a) * X + (1 - math.cos(a)) * X @ X


def lay(p, bone, axis, side, to_axis, to_side, f):
    """Turns a bone so that what it holds (axis, side in the model) points to_axis, to_side in the world; f = how much of it."""
    fr = lambda a, b: np.stack([K.unit(a), K.unit(np.cross(a, b)), K.unit(np.cross(a, np.cross(a, b)))], 1)  # noqa: E731
    G = p.globals()[p.rig.parent[bone]][0]
    now = p.R.get(bone, np.eye(3))
    want = G.T @ fr(A(*to_axis), A(*to_side)) @ fr(A(*axis), A(*side)).T
    p.R[bone] = now @ partly(now.T @ want, f)


# ---------------------------------------------------------------- what hangs: leaves that know their strand

def hung(r, prims, W):
    """Tagged locks (u = 2 * (20 + tag), v = 2 * level: plains_monsters.Tufts) go with the bones of their strand: r.hang[tag] = [parent, bone, bone].
    Small loose things listed in r.beads (tests of the pieces' middle and size) take the weights of the nearest such leaf."""
    where, ww = [], []
    for (name, P, F), w, uv in zip(prims, W, r.uv):
        if name != "leaf":
            continue
        m = uv.reshape(-1, 5, 2).mean(1)
        tag = np.floor(m[:, 0] / 2).astype(int) - 20
        lev = np.clip(np.floor((1 - m[:, 1]) / 2 + 1e-4), 0, 15) / 15
        for t, bones in r.hang.items():
            on = tag == t
            if not on.any():
                continue
            f = lev[on]
            new = np.zeros((on.sum(), w.shape[1]))
            if len(bones) == 3:
                a, b = ss(0.0, 0.3, f), ss(0.35, 0.95, f)
                part = (1 - a, a * (1 - b), a * b)
            else:
                a = ss(0.0, 0.5, f)
                part = (1 - a, a)
            for bone, v in zip(bones, part):
                new[:, r.names.index(bone)] += v
            w[np.repeat(on, 5)] = np.repeat(new, 5, 0)
        good = tag >= 0
        where.append(P.reshape(-1, 5, 3).mean(1)[good])
        ww.append(w.reshape(-1, 5, w.shape[1])[good, 0])
    if not where:
        return W
    where, ww = np.concatenate(where), np.concatenate(ww)
    test = getattr(r, "beads", None)
    if test:
        for (name, P, F), w in zip(prims, W):
            if name in ("leaf", "fur"):
                continue
            at, mid, lo, hi = pieces(name, P, F)
            on = test(mid, hi - lo, np.bincount(at)[at])
            for i in np.unique(at[on]):
                v = at == i
                w[v] = ww[np.linalg.norm(where - mid[v][0], axis=1).argmin()]
    return W


def plumb(p, bone, f, x=0.0, y=0.0):
    """Lets a bone hang straight down whatever its parent does (f = 1), then swings it a little."""
    G = p.globals()[p.rig.parent[bone]][0]
    p.R[bone] = partly(G.T, f) @ K.rot(x, y)


# ---------------------------------------------------------------- the willows

def ring(n, r, z, c=(0, 0), start=0.0):
    return [(c[0] + r * math.sin(start + i * math.tau / n), c[1] - r * math.cos(start + i * math.tau / n), z) for i in range(n)]


# Curtains: tag -> (parent bone, where the upper bone starts, where the lower one, end). The model hangs its strands on the nearest of them.
WALKER = {"hips": (0, 0.1, 1.0), "chest": (0.05, 0.14, 1.5), "neck": [(0.0, 0.0, 2.12)], "crown": (-0.04, -0.3, 2.75), "r": (0.27, 0.25, 0.24),
          "armR": [(-0.24, 0.02, 2.02), (-0.66, 0.06, 1.68), (-0.78, -0.4, 1.32), (-0.8, -0.72, 1.12)], "armL": [(0.26, 0.04, 2.0), (0.64, 0.14, 1.5), (0.68, -0.2, 0.98), (0.68, -0.42, 0.66)],
          "r_arm": (0.09, 0.07, 0.07), "legR": [(-0.15, 0.1, 0.98), (-0.32, 0.04, 0.56), (-0.36, 0.22, 0.14)], "legL": [(0.15, 0.08, 0.98), (0.3, -0.16, 0.56), (0.32, -0.04, 0.14)],
          "r_leg": (0.14, 0.12, 0.12), "foot": 0.25,
          "moves": {"walk": 0.6, "walk_t": 1.5, "run": 0.95, "run_t": 0.95, "lift": 0.15, "attack": "strike", "strike": ((-120, 34, -10), (-34, -6, 40), (-40, -12, -34, 4)), "heavy": 1.35, "slow": 1.45, "carry": 0.8}}
WALKER_HANG = {i: ("head", p, (p[0] * 1.12, p[1] * 1.12 - 0.03, 1.95), (p[0] * 1.15, p[1] * 1.15 - 0.03, 1.3)) for i, p in enumerate(ring(6, 0.42, 2.62, (0, -0.16), math.pi / 6))}
WALKER_HANG.update({6: ("armL2", (0.68, 0.0, 1.25), (0.68, 0.0, 0.95), (0.68, 0.0, 0.6)), 7: ("armR2", (-0.74, -0.15, 1.5), (-0.74, -0.15, 1.2), (-0.74, -0.15, 0.8)),
                    8: ("armL3", (0.68, -0.4, 0.7), (0.68, -0.4, 0.5), (0.68, -0.4, 0.3)), 9: ("armR3", (-0.8, -0.65, 1.1), (-0.8, -0.65, 0.9), (-0.8, -0.65, 0.6))})

ELDER = {"hips": (0, 0.1, 1.55), "chest": (0, 0.1, 2.05), "neck": [(0, 0.02, 3.02)], "crown": (0, -0.1, 3.8), "r": (0.38, 0.5, 0.3),
         "armR": [(-0.5, 0.04, 2.86), (-1.06, 0.14, 2.5), (-1.2, -0.5, 2.22), (-1.2, -0.85, 2.24)], "armL": [(0.5, 0.04, 2.86), (1.02, 0.2, 2.24), (1.14, -0.28, 1.62), (1.14, -0.55, 1.2)],
         "r_arm": (0.15, 0.12, 0.12), "legR": [(-0.22, 0.12, 1.5), (-0.44, 0.02, 0.86), (-0.5, 0.26, 0.2)], "legL": [(0.22, 0.1, 1.5), (0.42, -0.24, 0.86), (0.46, -0.08, 0.2)],
         "r_leg": (0.2, 0.18, 0.18), "foot": 0.35,
         "moves": {"walk": 0.52, "walk_t": 2.1, "run": 0.78, "run_t": 1.35, "lift": 0.11, "attack": "slam", "heavy": 1.9, "slow": 1.7, "carry": 0.7}}
ELDER_HANG = {i: ("head", p, (p[0] * 1.06, p[1] * 1.06, 3.3), (p[0] * 1.08, p[1] * 1.08, 2.3)) for i, p in enumerate(ring(8, 1.2, 4.3, (0, 0.1), math.pi / 8))}
ELDER_HANG.update({8: ("armL2", (1.1, -0.05, 1.95), (1.1, -0.05, 1.5), (1.1, -0.05, 1.0)), 9: ("armR2", (-1.14, -0.2, 2.36), (-1.14, -0.2, 1.9), (-1.14, -0.2, 1.3)),
                   10: ("hips", (0.38, 0.2, 1.7), (0.5, 0.24, 1.2), (0.6, 0.28, 0.6)), 11: ("hips", (-0.38, 0.2, 1.7), (-0.5, 0.24, 1.2), (-0.6, 0.28, 0.6)),
                   12: ("hips", (0, 0.44, 1.8), (0, 0.6, 1.2), (0, 0.7, 0.5)), 13: ("head", (0, -0.36, 3.05), (0, -0.4, 2.85), (0, -0.4, 2.6))})


# lights and stones of the elder

def elder_beads(mid, size, n):
    """The small lights that hang in her curtains."""
    x, y, z = mid.T
    return (size.max(1) < 0.075) & (n < 200) & (z > 1.7) & (z < 4.35) & (np.hypot(x, y - 0.1) > 0.45) & ~((np.abs(x + 1.2) < 0.2) & (z < 2.5) & (y < -0.4))


def elder_own(r, prims, W):
    for (name, P, F), w in zip(prims, W):
        if name in ("leaf", "fur"):
            continue
        at, mid, lo, hi = pieces(name, P, F)
        n = np.bincount(at)[at]
        x, y, z = mid.T
        few = n < 300
        give(r, w, few & (lo[:, 2] > 3.45), "head")
        give(r, w, few & (np.hypot(x, y) < 0.62) & (z > 1.9) & (z < 3.05), "chest")  # shrine, lantern, stones
        give(r, w, few & (np.hypot(x, y - 0.12) < 0.5) & (z > 0.5) & (z < 1.5) & (hi[:, 2] < 1.75) & (hi[:, 2] > 1.4), "hips")  # hanging roots
    return W


def willow(c, hang, beads=None, own=None):
    r = K.biped(c, 1.0)
    r.hang, r.beads = {}, beads
    for t, (parent, a, b, e) in hang.items():
        r.chain(parent, ["hang%da" % t, "hang%db" % t], [A(*a), A(*b), A(*e)], (0.01, 0.01))
        r.hang[t] = [parent, "hang%da" % t, "hang%db" % t]
    r.no_skin |= {n for n in r.names if n.startswith("hang")}

    def weights(r, prims, W):
        if own:
            own(r, prims, W)
        return hung(r, prims, W)
    r.own = weights
    return r


def swaying(r, clips, breeze=1.0):
    """The curtains hang by themselves: they lag behind the body and stir in the wind in every clip."""
    def wrap(name, length, fn):
        n = max(1, round(length / 2.2)) if name in ("idle", "walk", "run") else 1
        amp = {"idle": 3.5, "walk": 5, "run": 9}.get(name, 5) * breeze

        def f(p, t):
            fn(p, t)
            end = float(key(t, (0.25, 1), (0.6, 0))) if name == "die" else 1.0
            drag = {"walk": 5, "run": 14}.get(name, 0)
            for tag, (parent, a, b) in r.hang.items():
                q = tag * 0.37
                loop = 2 if name in ("walk", "run") else n
                plumb(p, a, 0.8 * end, x=drag * 0.6 + amp * 0.6 * wave(t * loop, q), y=-amp * (0.35 + 0.6 * wave(t * loop, q + 0.2)))
                p.turn(b, x=drag * 0.6 + amp * wave(t * loop, q - 0.2), y=-amp * (0.35 + wave(t * loop, q)))
        return f
    return {k: (l, wrap(k, l, fn)) for k, (l, fn) in clips.items()}


def walker_clips(r):
    out = K.two_clips(r)

    def attack(p, t):
        """The long right arm goes far back and comes across like a whip; the body follows it."""
        w = key(t, (0, (0, 0)), (0.36, (1, 0)), (0.52, (0, 1)), (0.66, (0, 0.95)), (1, (0, 0)))
        up, cut = float(w[0]), float(w[1])
        p.shift("body", (0.05 * up, 0.12 * up - 0.3 * cut, -0.04 * up - 0.1 * cut))
        p.turn("body", x=-5 * up + 8 * cut, z=-16 * up + 16 * cut)
        p.turn("spine", x=-6 * up + 12 * cut, z=-14 * up + 16 * cut)
        p.turn("chest", x=-6 * up + 10 * cut, z=-16 * up + 18 * cut)
        p.turn("head", x=4 * up - 16 * cut, z=34 * up - 30 * cut)
        p.turn("armR1", x=-58 * up - 24 * cut, y=46 * up + 6 * cut, z=-34 * up + 44 * cut)
        p.turn("armR2", x=-34 * up - 4 * cut, z=-10 * up + 22 * cut)
        p.turn("armR3", x=-30 * up + 6 * cut, z=18 * cut)
        p.turn("armL1", x=-22 * up + 20 * cut, y=-16 * up - 10 * cut)
        p.turn("armL2", x=-18 * up)
        f = float(key(t, (0.3, 0), (0.48, -1), (0.7, -1), (1, 0)))
        hop = float(key(t, (0.28, 0), (0.39, 1), (0.5, 0)))
        K.feet(p, {"R": ((0, 0.3 * f, 0.12 * hop), -10 * hop), "L": ((0, 0, 0), 9 * cut)})
    out["attack"] = (1.25, attack)
    return swaying(r, out)


def elder_clips(r):
    out = K.two_clips(r)
    base_idle, base_go = out["idle"][1], {k: out[k][1] for k in ("walk", "run")}

    def idle(p, t):
        base_idle(p, t)
        p.turn("head", x=4 + 2 * wave(t * 2, 0.3), z=6 * wave(t, -0.1), y=3 * wave(t))
        p.turn("armR1", x=-4 + 3 * wave(t, 0.1), y=3 * wave(t))
        p.turn("armR2", x=3 * wave(t, 0.2))
        p.turn("armR3", x=-3 + 4 * wave(t, 0.3))

    def cast(p, t):
        """Lifts the hand with the light and both arms wide: the lights of the crown answer."""
        d = float(key(t, (0, 0), (0.42, 1), (0.6, 1), (1, 0)))
        s = float(key(t, (0.4, 0), (0.5, 1), (0.7, 0)))
        p.shift("body", (0, 0.1 * d - 0.16 * s, 0.05 * d - 0.05 * s))
        p.turn("spine", x=-6 * d + 5 * s)
        p.turn("chest", x=-7 * d + 7 * s)
        p.turn("head", x=-10 * d + 8 * s)
        for q, sx in (("L", 1), ("R", -1)):
            p.turn("arm%s1" % q, x=-52 * d, y=-sx * 36 * d, z=-sx * 14 * s)
            p.turn("arm%s2" % q, x=-26 * d + 12 * s)
            p.turn("arm%s3" % q, x=-20 * d + 16 * s)
        K.feet(p)

    def slam(p, t):
        """Both arms high, then down before its roots."""
        w = key(t, (0, (0, 0)), (0.38, (1, 0)), (0.52, (0, 1)), (0.7, (0, 1)), (1, (0, 0)))
        up, down = float(w[0]), float(w[1])
        p.shift("body", (0, 0.14 * up - 0.3 * down, 0.03 * up - 0.34 * down))
        p.turn("body", x=-5 * up + 12 * down)
        p.turn("spine", x=-7 * up + 17 * down)
        p.turn("chest", x=-7 * up + 14 * down)
        p.turn("head", x=-4 * up - 22 * down)
        for q, sx in (("L", 1), ("R", -1)):
            p.turn("arm%s1" % q, x=-104 * up - (36 if sx > 0 else 14) * down, y=-sx * 24 * up, z=-sx * 10 * down)
            p.turn("arm%s2" % q, x=-22 * up + (8 if sx > 0 else 26) * down)
            p.turn("arm%s3" % q, x=-14 * up + 10 * down)
        K.feet(p)

    def go(name):
        def f(p, t):
            base_go[name](p, t)
            p.turn("armR1", x=-6 + 5 * wave(t, 0.25), y=2)
            p.turn("armR2", x=3 * wave(t, 0.1))
        return f
    out.update({"idle": (5.2, idle), "walk": (out["walk"][0], go("walk")), "run": (out["run"][0], go("run")), "attack": (1.7, slam), "cast": (2.0, cast)})
    return swaying(r, out, 0.8)


# ---------------------------------------------------------------- the crab

CRAB_ARM = [(0.4, -0.3, 0.5), (0.78, -0.48, 0.6), (0.72, -0.86, 0.5)]  # left side: shoulder, elbow, wrist
CRAB_CLAW = {"L": 1.0, "R": 1.42}  # the right one is the great one


def crab_finger(s):
    """Where the moving finger is hinged."""
    k, sx = CRAB_CLAW[s], 1 if s == "L" else -1
    return A(sx * (0.72 - 0.115 * k), -0.86 - 0.27 * k, 0.5 + 0.03 * k)


def crab_legs(sx):
    """hip, knee, shin, tip of the four legs of one side."""
    out = []
    for i, ((x, y), (kx, ky), (fx, fy), kz) in enumerate((((0.46, -0.12), (0.86, -0.24), (1.2, -0.4), 0.72), ((0.48, 0.03), (0.95, 0.03), (1.36, 0.06), 0.78),
                                                         ((0.45, 0.17), (0.88, 0.32), (1.24, 0.5), 0.76), ((0.38, 0.28), (0.7, 0.56), (0.96, 0.9), 0.68))):
        j = (0.05 if i % 2 else -0.04) * sx
        hip, knee, tip = A(sx * x, y, 0.47), A(sx * kx, ky + j, kz), A(sx * fx, fy + j, 0)
        out.append((hip, knee, knee + (tip - knee) * 0.45 + A(sx * 0.07, 0, 0.09), tip))
    return out


def crab():
    r = K.Rig(1.0)
    r.bone("body", "root", (0, 0.05, 0.55), (0, -0.1, 0.55), 0.33)
    r.bone("jaws", "body", (0, -0.36, 0.5), (0, -0.44, 0.4), 0.04)
    r.tips = {}
    for s, sx in (("L", 1), ("R", -1)):
        m = A(sx, 1, 1)
        a, b, c = (A(*p) * m for p in CRAB_ARM)
        k = CRAB_CLAW[s]
        r.bone("eye%s" % s, "body", (sx * 0.12, -0.38, 0.62), (sx * 0.15, -0.44, 0.78), 0.012)
        r.chain("body", ["claw%s%d" % (s, i) for i in (1, 2, 3)], [a, b, c, c + A(sx * 0.02, -0.6 * k, 0)], (0.08, 0.09, 0.1 * k))
        f = crab_finger(s)
        r.bone("snap%s" % s, "claw%s3" % s, f, f + A(sx * 0.03, -0.32 * k, 0), 0.05 * k)
        for i, (hip, knee, shin, tip) in enumerate(crab_legs(sx)):
            n = "leg%s%d" % (s, i)
            r.chain("body", [n + "a", n + "b", n + "c"], [hip, knee, shin, tip], (0.05, 0.045, 0.03))
            r.tips[n] = tip
    r.own = crab_own
    return r


def crab_own(r, prims, W):
    """Crystals, moss and shells ride on the back; every claw piece goes with its own bone."""
    for (name, P, F), w in zip(prims, W):
        at, mid, lo, hi = pieces(name, P, F)
        n = np.bincount(at)[at]
        x, y = mid[:, 0], mid[:, 1]
        back = (np.abs(x) < 0.62) & (y > -0.36) & (mid[:, 2] > 0.55) & ((n < 300) | (name == "leaf"))
        give(r, w, back & ~((np.abs(x) > 0.42) & (y < -0.22)), "body")
    return W


def crab_clips(r):
    def legs(p, off=None):
        for n, tip in r.tips.items():
            o, curl = (off or {}).get(n, ((0, 0, 0), 0.0))
            sx = 1 if n[3] == "L" else -1
            E = K.rot(y=-sx * curl)
            p.reach(n + "a", n + "b", n + "c", tip + A(*o) - E @ (tip - r.head[n + "c"]), E)

    def claws(p, up=0.0, out=0.0, snap=0.0, bend=0.0, only="LR"):
        """up: raised, out: spread (degrees), snap: 1 shut, -1 wide open."""
        for s, sx in (("L", 1), ("R", -1)):
            if s in only:
                p.turn("claw%s1" % s, x=-up, z=sx * out)
                p.turn("claw%s2" % s, x=-up * 0.5, z=-sx * bend)
                p.turn("claw%s3" % s, x=up * 0.9, z=-sx * (bend + out) * 0.4)
                p.turn("snap%s" % s, z=sx * (12 * snap if snap > 0 else 26 * snap))

    def eyes(p, t, down=0.0):
        for s, sx in (("L", 1), ("R", -1)):
            p.turn("eye%s" % s, x=10 * wave(t, 0.1 * sx) + 60 * down, y=8 * wave(t * 2, 0.2 * sx))

    def go(p, t, stride, duty, lift, bob):
        p.shift("body", (0.025 * wave(t), 0, bob * wave(t * 2) - 0.02))
        p.turn("body", z=2.5 * wave(t), y=2.2 * wave(t, 0.25))
        claws(p, 10 + 3 * wave(t * 2), 5 + 3 * wave(t), -0.3 + 0.2 * wave(t * 2))
        eyes(p, t, 0.15)
        off = {}
        for n in r.tips:
            i = int(n[4])
            u = (t + (0.5 if (i + (n[3] == "L")) % 2 else 0.0) + i * 0.05) % 1.0
            if u < duty:
                off[n] = ((0, -stride / 2 + stride * u / duty, 0), 0)
            else:
                v = (u - duty) / (1 - duty)
                w = v * v * (3 - 2 * v)
                off[n] = ((0, stride / 2 - stride * w, lift * math.sin(math.pi * v)), 10 * math.sin(math.pi * v))
        legs(p, off)

    def idle(p, t):
        p.shift("body", (0, 0, 0.014 * wave(t * 2)))
        p.turn("body", x=1.2 * wave(t * 2), z=2 * wave(t))
        p.turn("jaws", x=6 * max(0, wave(t * 6)))
        snip = lambda *at: sum(math.sin(math.pi * min(max((t - a) / 0.06, 0), 1)) for a in at)  # noqa: E731
        claws(p, 6 + 4 * wave(t, 0.2), 3 * wave(t), -0.45 + 1.3 * snip(0.3, 0.38), only="L")
        claws(p, 4 + 3 * wave(t, 0.6), -3 * wave(t), -0.35 + 1.2 * snip(0.7), only="R")
        eyes(p, t)
        up = max(0, wave(t)) ** 3
        legs(p, {"legL0": ((0, -0.05 * up, 0.09 * up), 8 * up), "legR2": ((0, 0, 0.05 * max(0, -wave(t)) ** 3), 0)})

    def attack(p, t):
        """Rears, the great claw high and open, then brings it down and shuts it."""
        w = key(t, (0, (0, 0)), (0.36, (1, 0)), (0.5, (0, 1)), (0.68, (0, 0.95)), (1, (0, 0)))
        up, hit = float(w[0]), float(w[1])
        shut = float(key(t, (0.12, 0), (0.34, -1), (0.5, -0.9), (0.57, 1), (0.75, 0.8), (1, 0)))
        p.shift("body", (0.04 * hit, 0.14 * up - 0.34 * hit, 0.1 * up - 0.05 * hit))
        p.turn("body", x=-17 * up + 10 * hit, z=-10 * up + 15 * hit)
        claws(p, 46 * up - 4 * hit, 18 * up - 8 * hit, shut, bend=4 * up + 16 * hit, only="R")
        claws(p, 22 * up + 8 * hit, 22 * up + 14 * hit, -0.7 * up, only="L")
        p.turn("jaws", x=-18 * up + 12 * hit)
        eyes(p, 0, 0.5 * hit)
        legs(p, {n: ((0, -0.13 * hit if int(n[4]) < 2 else -0.05 * hit, 0), 0) for n in r.tips})

    def cast(p, t):
        """Digs in, tips its back forward and shakes: the crystals flash."""
        d = float(key(t, (0, 0), (0.32, 1), (0.66, 1), (1, 0)))
        s = wave(t * 12) * float(key(t, (0.2, 0), (0.4, 1), (0.6, 1), (0.75, 0)))
        p.shift("body", (0.012 * s, 0.06 * d, -0.14 * d))
        p.turn("body", x=20 * d, z=2 * s, y=1.5 * s)
        claws(p, 4 * d, 30 * d, 0.7 * d, bend=26 * d)
        eyes(p, 0, 0.9 * d)
        legs(p)

    def hurt(p, t):
        d = float(key(t, (0, 0), (0.2, 1), (1, 0)))
        p.shift("body", (0, 0.1 * d, -0.12 * d))
        p.turn("body", x=-8 * d, y=8 * d)
        claws(p, 24 * d, -10 * d, 0.6 * d, bend=12 * d)
        eyes(p, 0, d)
        legs(p)

    def die(p, t):
        """Staggers, drops on its belly; claws and legs slide outwards."""
        rear = float(key(t, (0, 0), (0.2, 1), (0.42, 0)))
        d = float(key(t, (0.2, 0), (0.5, 1), (0.57, 0.93), (0.64, 1)))
        out = float(key(t, (0.2, 0), (0.7, 1)))
        p.shift("body", (0, 0.1 * rear, 0.12 * rear - 0.3 * d))
        p.turn("body", x=-15 * rear + 3 * d, y=9 * d, z=8 * d)
        claws(p, 36 * rear - 14 * d, 12 * rear + 20 * d, -rear - 0.6 * d, bend=-12 * d)
        eyes(p, 0, 1.3 * d)
        p.turn("jaws", x=-14 * d)
        legs(p, {n: (((0.2 if n[3] == "L" else -0.2) * out, 0.07 * out * (int(n[4]) - 1.5), 0.02 * out), -20 * out) for n in r.tips})
    r.speed = {"walk": 0.42 / (0.6 * 0.85), "run": 0.66 / (0.5 * 0.44)}
    return {"idle": (3.6, idle), "walk": (0.85, lambda p, t: go(p, t, 0.42, 0.6, 0.12, 0.012)), "run": (0.44, lambda p, t: go(p, t, 0.66, 0.5, 0.17, 0.02)),
            "attack": (1.0, attack), "cast": (1.4, cast), "hurt": (0.4, hurt), "die": (1.4, die)}


# ---------------------------------------------------------------- the water wisp

WISP_CORE = (0.0, 0.04, 1.07)
WISP_EYE = (0.062, -0.125, 1.35)
WISP_FISH = [(0.0, -0.11, 0.8), (0.03, 0.13, 1.0)]
WISP_ARM = {"L": [(0.13, 0.05, 0.96), (0.3, 0.0, 1.04), (0.45, -0.07, 1.16), (0.55, -0.16, 1.28), (0.62, -0.25, 1.36)],
            "R": [(-0.13, 0.05, 0.98), (-0.3, 0.03, 1.02), (-0.45, -0.06, 0.93), (-0.54, -0.15, 0.76), (-0.57, -0.2, 0.56)]}


def wisp():
    r = K.Rig(1.0)
    r.no_skin = set()
    r.bone("body", "root", (0, 0, 0), (0, 0, 0.3), 0.3)
    r.bone("mid", "body", (0, 0, 0.42), (0, 0, 0.9), 0.3)
    r.bone("top", "mid", (0, 0, 1.08), (0, 0.05, 1.6), 0.2)
    r.bone("armL", "mid", (0.22, 0.02, 1.0), (0.55, -0.16, 1.28), 0.1)
    r.bone("armR", "mid", (-0.22, 0.03, 1.0), (-0.54, -0.15, 0.76), 0.1)
    for n, parent, at in (("core", "mid", WISP_CORE), ("swirl", "mid", (0, 0, 0.75)), ("fishA", "mid", (0, 0, 0.7)), ("fishB", "mid", (0, 0, 1.0)), ("orbA", "body", (0, 0, 0.3)), ("orbB", "mid", (0, 0, 1.25))):
        r.bone(n, parent, at, A(*at) + A(0, 0, 0.05), 0.05)
    r.own = wisp_own
    return r


def wisp_own(r, prims, W):
    """The water flows; the light, the drowned things, the fish and the drops outside each turn on their own bone."""
    J = r.names.index
    for (name, P, F), w in zip(prims, W):
        at, mid, lo, hi = pieces(name, P, F)
        w[:] = 0
        if name == "slime":
            z = P[:, 2]
            a, b = ss(0.22, 0.72, z), ss(1.0, 1.4, z)
            arm = {s: ss(0.24, 0.38, P[:, 0] * sx) * ss(0.42, 0.54, z) * ss(1.5, 1.42, z) * ss(0.2, 0.12, P[:, 1]) for s, sx in (("L", 1), ("R", -1))}
            free = 1 - arm["L"] - arm["R"]
            for n, v in (("body", (1 - a) * free), ("mid", a * (1 - b) * free), ("top", a * b * free), ("armL", arm["L"]), ("armR", arm["R"])):
                w[:, J(n)] = v
            loose = np.bincount(at)[at] < 900
            give(r, w, loose & (mid[:, 2] < 0.75), "orbA")
            give(r, w, loose & (mid[:, 2] >= 0.75), "orbB")
            give(r, w, loose & (mid[:, 2] > 1.45), "top")
            for s, sx in (("L", 1), ("R", -1)):  # drops under the hands
                give(r, w, loose & (np.linalg.norm(mid - A(*WISP_ARM[s][-1]), axis=1) < 0.24) & (np.linalg.norm(hi - lo, axis=1) < 0.12), "arm" + s)
        else:
            w[:, J("swirl")] = 1
            core = np.linalg.norm(mid - A(*WISP_CORE), axis=1) < 0.045
            give(r, w, core & (name != "leaf"), "core")
            for f, at_ in zip(("fishA", "fishB"), WISP_FISH):
                give(r, w, (np.linalg.norm(mid - A(*at_), axis=1) < 0.12) & (np.linalg.norm(hi - lo, axis=1) < 0.3) & (name != "leaf"), f)
            give(r, w, (np.linalg.norm(np.abs(mid) - A(WISP_EYE[0], -WISP_EYE[1], WISP_EYE[2]), axis=1) < 0.03) & (name != "leaf"), "top")  # its eyes
    return W


def wisp_clips(r):
    def turning(p, t, swirl=1, fish=1, orb=1, ease=lambda t: t):
        t = ease(t)
        p.turn("swirl", z=-360 * swirl * t, x=1.5 * wave(t), y=1.5 * wave(t, 0.25))
        p.turn("fishA", z=-360 * fish * t, y=8 * wave(t * 2))
        p.turn("fishB", z=-360 * (fish + 1 if fish else 0) * t, x=8 * wave(t * 2))
        p.turn("orbA", z=-360 * orb * t)
        p.turn("orbB", z=-360 * orb * t)

    def water(p, sq=1.0, lean=0.0, top=0.0, y=0.0, z=0.0, arms=0.0, spread=0.0, roll=0.0, wob=0.0, t=0.0):
        """sq: height against rest, the width makes up for it; wob: how much it ripples through its height."""
        w = min(1 / math.sqrt(max(sq, 0.05)), 1.75)
        p.S["body"] = (w, w, sq)
        p.shift("root", (0, y, z))
        p.turn("body", x=lean, y=roll)
        p.turn("mid", x=lean * 0.7 + wob * wave(t, -0.12), y=roll + wob * wave(t, 0.13))
        p.turn("top", x=top + wob * 1.6 * wave(t, -0.3), y=roll + wob * 1.6 * wave(t, -0.05), z=wob * 1.5 * wave(t))
        b = 1 + 0.02 * wob * wave(t * 2, 0.1)
        p.S["mid"] = (b, b, 2 - b)
        for s, sx, ph in (("L", 1, 0.0), ("R", -1, 0.4)):
            p.turn("arm%s" % s, x=-arms * 0.5 + wob * 2.2 * wave(t, ph), y=-sx * (spread + wob * 1.5 * wave(t, ph + 0.2)))

    def idle(p, t):
        turning(p, t)
        water(p, 1 + 0.03 * wave(t * 2), wob=3.2, t=t, arms=4, z=0.0)
        k = 1 + 0.12 * wave(t * 3)
        p.S["core"] = (k, k, k)

    def go(p, t, lean, wob, n, rise):
        turning(p, t, orb=1)
        water(p, 1.04 + 0.07 * wave(t * n), lean=lean + 2 * wave(t * n), top=-lean * 0.5 - 5 * wave(t * n, -0.2), arms=lean * 2.2, spread=6, wob=wob, t=t, z=rise * (0.5 + 0.5 * wave(t * n, 0.2)))

    def attack(p, t):
        """Draws itself up tall, then breaks forward over you like a wave."""
        turning(p, t, 1, 1, 1)
        w = key(t, (0, (0, 0)), (0.36, (1, 0)), (0.52, (0, 1)), (0.68, (0, 0.8)), (1, (0, 0)))
        up, hit = float(w[0]), float(w[1])
        water(p, 1 + 0.26 * up - 0.12 * hit, lean=-9 * up + 20 * hit, top=-16 * up + 42 * hit, y=0.12 * up - 0.42 * hit, arms=72 * up - 14 * hit, spread=26 * up - 6 * hit)
        k = 1 + 0.5 * hit
        p.S["core"] = (k, k, k)

    def hurt(p, t):
        turning(p, t, 0, 0, 0)
        water(p, float(key(t, (0, 1), (0.2, 0.76), (0.5, 1.1), (0.75, 0.96), (1, 1))), lean=float(key(t, (0, 0), (0.2, -13), (1, 0))), top=float(key(t, (0, 0), (0.25, 20), (1, 0))),
              roll=float(key(t, (0, 0), (0.3, 8), (0.6, -5), (1, 0))), spread=float(key(t, (0, 0), (0.25, 34), (1, 0))))

    def die(p, t):
        """The light goes out and the water, held by nothing any more, falls down and runs apart."""
        turning(p, t, 1, 1, 1, ease=lambda t: 1 - (1 - t) ** 2)
        water(p, float(key(t, (0, 1), (0.18, 1.2), (0.52, 0.3), (0.62, 0.36), (1, 0.05))), top=float(key(t, (0, 0), (0.18, -10), (0.6, 30))), arms=float(key(t, (0, 0), (0.18, 60), (0.55, -30))), spread=float(key(t, (0, 0), (0.18, 30), (0.5, 0))))
        k = float(key(t, (0, 1), (0.15, 1.5), (0.42, 0.02)))
        p.S["core"] = (k, k, k)
        q = float(key(t, (0.45, 1), (0.95, 0.3)))
        for n in ("fishA", "fishB", "orbB"):
            p.S[n] = (q, q, q)
    r.speed = {"walk": 1.0, "run": 2.4}
    return {"idle": (5.0, idle), "walk": (2.4, lambda p, t: go(p, t, 8, 5, 2, 0.05)), "run": (1.5, lambda p, t: go(p, t, 17, 6, 2, 0.08)), "attack": (1.0, attack), "hurt": (0.42, hurt), "die": (1.5, die)}


# ---------------------------------------------------------------- the moth

MOTH_Z = 1.34  # height of the shoulders, the wings lie there
MOTH_FORE = ([(0.1, -0.1), (0.5, -0.4), (1.02, -0.66), (1.5, -0.74), (1.72, -0.5)], [(0.1, 0.14), (0.5, 0.36), (0.98, 0.42), (1.38, 0.2), (1.68, -0.36)])  # leading and trailing edge, x and y
MOTH_HIND = ([(0.06, 0.1), (0.1, 0.55), (0.26, 0.98), (0.47, 1.32), (0.56, 1.7), (0.74, 1.96)], [(0.12, 0.08), (0.82, 0.32), (1.0, 0.8), (0.7, 1.24), (0.66, 1.62), (0.8, 1.93)])  # inner and outer edge
MOTH_LEGS = [[(0.09, -0.16, 1.2), (0.2, -0.3, 1.02), (0.15, -0.42, 0.8), (0.12, -0.52, 0.72)], [(0.1, -0.02, 1.16), (0.25, -0.06, 0.95), (0.2, -0.14, 0.68), (0.17, -0.22, 0.58)], [(0.09, 0.1, 1.16), (0.2, 0.2, 0.92), (0.17, 0.16, 0.62), (0.15, 0.1, 0.5)]]


def moth():
    r = K.Rig(1.0)
    z = MOTH_Z
    r.bone("body", "root", (0, 0.05, z - 0.08), (0, -0.1, z - 0.06), 0.17)
    r.bone("head", "body", (0, -0.22, z + 0.0), (0, -0.4, z + 0.04), 0.1)
    r.chain("body", ["tail1", "tail2", "tail3"], [(0, 0.2, z - 0.13), (0, 0.42, z - 0.26), (0, 0.6, z - 0.44), (0, 0.7, z - 0.64)], (0.13, 0.1, 0.06))
    for s, sx in (("L", 1), ("R", -1)):
        r.bone("ant" + s, "head", (sx * 0.05, -0.36, z + 0.1), (sx * 0.4, -0.62, z + 0.42), 0.02)
        r.chain("body", ["wing%s1" % s, "wing%s2" % s], [(sx * 0.1, 0.0, z), (sx * 0.8, -0.1, z + 0.08), (sx * 1.6, -0.3, z + 0.16)], (0.02, 0.02))
        r.chain("body", ["hind%s1" % s, "hind%s2" % s], [(sx * 0.1, 0.12, z - 0.03), (sx * 0.5, 0.75, z), (sx * 0.66, 1.8, z)], (0.02, 0.02))
        for i, pts in enumerate(MOTH_LEGS):
            r.chain("body", ["leg%s%d%s" % (s, i, q) for q in "ab"], [A(*p) * A(sx, 1, 1) for p in (pts[0], pts[1], pts[2])], (0.025, 0.02))
    r.no_skin |= {n for n in r.names if n.startswith(("wing", "hind", "ant"))}
    r.own = moth_own
    return r


def moth_own(r, prims, W):
    J = r.names.index
    z = MOTH_Z
    for (name, P, F), w in zip(prims, W):
        at, mid, lo, hi = pieces(name, P, F)
        size = hi - lo
        x, y = np.abs(P[:, 0]), P[:, 1]
        for s, sx in (("L", 1), ("R", -1)):
            side = mid[:, 0] * sx > 0
            if name in ("fur", "leaf"):
                give(r, w, side & (np.abs(mid[:, 0]) > 0.02) & (mid[:, 1] < -0.33) & (mid[:, 2] > z + 0.11), "ant" + s)
                continue
            sheet = side & (size[:, 0] > 0.7) & (size[:, 2] < 0.5)
            fore = sheet & (mid[:, 1] < 0.12)
            for on_, a, b, f in ((fore, "wing%s1" % s, "wing%s2" % s, ss(0.55, 1.05, x)), (sheet & ~fore, "hind%s1" % s, "hind%s2" % s, ss(0.6, 1.2, y))):
                w[on_] = 0
                w[on_, J(a)] = 1 - f[on_]
                w[on_, J(b)] = f[on_]
            give(r, w, side & ~sheet & (mid[:, 1] < -0.36) & (mid[:, 2] > z + 0.12) & (size.max(1) > 0.2), "ant" + s)
        if name not in ("fur", "leaf"):
            n = np.bincount(at)[at]
            give(r, w, (n < 300) & (mid[:, 1] < -0.28) & (np.abs(mid[:, 0]) < 0.14) & (mid[:, 2] < z + 0.14) & (mid[:, 2] > z - 0.2), "head")
    return W


def moth_clips(r):
    def wings(p, up, tip, sweep=0.0, twist=0.0, lag=0.0):
        """up: raised, tip: the outer half against it, sweep: forward, twist: leading edge down."""
        for s, sx in (("L", 1), ("R", -1)):
            p.turn("wing%s1" % s, y=-sx * up, z=-sx * sweep, x=twist)
            p.turn("wing%s2" % s, y=-sx * tip, z=-sx * sweep * 0.3, x=twist * 0.7)
            p.turn("hind%s1" % s, y=-sx * (up * 0.86 - 3 + lag), z=-sx * sweep * 0.4, x=twist * 0.3 - lag * 0.5)
            p.turn("hind%s2" % s, y=-sx * tip * 0.4, x=-tip * 0.5 - lag)

    def feelers(p, t, amp=5.0, back=0.0):
        for s, sx in (("L", 1), ("R", -1)):
            p.turn("ant" + s, x=-back + amp * wave(t, 0.1 * sx), z=sx * amp * 0.8 * wave(t * 2, 0.2 * sx))

    def legs(p, t, amp=5.0, tuck=0.0):
        for s, sx in (("L", 1), ("R", -1)):
            for i in range(3):
                q = wave(t, 0.13 * i + 0.21 * sx)
                p.turn("leg%s%da" % (s, i), x=amp * q + tuck * (0.4 + 0.3 * i), y=-sx * amp * 0.5 * q)
                p.turn("leg%s%db" % (s, i), x=amp * 1.4 * wave(t, 0.13 * i - 0.1) + tuck * 0.8)

    def tail(p, a, t=0.0, amp=0.0):
        for i in range(3):
            p.turn("tail%d" % (i + 1), x=a * (0.8 + 0.2 * i) + amp * wave(t, -0.12 * i))

    def beat(p, t, mid, amp, sweep=9):
        """One wing beat a turn of t; the tips, the hind wings and the body come after."""
        b, late, d = wave(t), wave(t, -0.13), wave(t, 0.25)
        wings(p, mid + amp * b, amp * 0.55 * late, sweep * d * 0.6 + 4, 9 * d, lag=amp * 0.22 * wave(t, -0.2))
        return d

    def idle(p, t):
        """Hangs in the air with slow deep beats, turned up so that the eyes of its wings look at you."""
        d = beat(p, t * 3, 8, 31)
        p.shift("body", (0.05 * wave(t), 0.03 * wave(t, 0.25), 0.03 * wave(t * 2) - 0.07 * d))
        p.turn("body", x=-27 + 3 * d, y=3 * wave(t), z=4 * wave(t, 0.2))
        p.turn("head", x=17 + 3 * wave(t * 2), z=9 * wave(t, 0.1))
        tail(p, 4, t * 3, 4)
        feelers(p, t * 2)
        legs(p, t * 3)

    def go(p, t, lean, mid, amp, tuck):
        d = beat(p, t, mid, amp, 13)
        p.shift("body", (0.03 * wave(t, 0.25), 0, -0.09 * d))
        p.turn("body", x=lean + 5 * d)
        p.turn("head", x=-lean * 0.6 - 4 * d)
        tail(p, -4 - lean * 0.5, t, 6)
        feelers(p, t, 4, 14 + lean)
        legs(p, t, 6, tuck)

    def attack(p, t):
        """Up with closed wings, then they burst open and it beats a gust of light dust at you."""
        w = key(t, (0, (0, 0)), (0.34, (1, 0)), (0.5, (0, 1)), (0.66, (0, 0.8)), (1, (0, 0)))
        up, hit = float(w[0]), float(w[1])
        q = 1 - max(up, hit)
        p.shift("body", (0, 0.2 * up - 0.5 * hit, 0.34 * up - 0.16 * hit))
        p.turn("body", x=-27 * q - 40 * up - 6 * hit)
        p.turn("head", x=17 * q + 24 * up - 6 * hit)
        wings(p, 8 * q + 66 * up - 26 * hit, 14 * up - 30 * hit, 4 * q - 6 * up + 26 * hit, 12 * hit, lag=8 * up - 12 * hit)
        tail(p, 4 * q + 22 * up - 26 * hit)
        feelers(p, 0, 0, 20 * up - 14 * hit)
        legs(p, 0, 0, -34 * hit + 20 * up)

    def cast(p, t):
        """Spreads out flat and shivers: the eye spots flare."""
        d = float(key(t, (0, 0), (0.35, 1), (0.7, 1), (1, 0)))
        s = wave(t * 16) * d
        b = wave(t * 2) * (1 - d)
        p.shift("body", (0, 0.05 * d, 0.16 * d))
        p.turn("body", x=-27 - 26 * d)
        p.turn("head", x=17 + 14 * d)
        wings(p, 8 + 31 * b - 2 * d + 3 * s, 15 * b + 5 * s, 4 + 8 * d, 0)
        tail(p, 4 + 12 * d)
        feelers(p, t, 4 * (1 - d) + 2 * s, -10 * d)
        legs(p, t, 5 * (1 - d))

    def hurt(p, t):
        d = float(key(t, (0, 0), (0.24, 1), (1, 0)))
        p.shift("body", (0, 0.16 * d, -0.16 * d))
        p.turn("body", x=-27 - 14 * d, z=16 * d, y=12 * d)
        p.turn("head", x=17 + 16 * d, z=-16 * d)
        wings(p, 8 + 44 * d, 26 * d, -10 * d + 4, 0, lag=10 * d)
        tail(p, 4 + 26 * d)
        feelers(p, 0, 0, 30 * d)
        legs(p, 0, 0, 34 * d)

    def die(p, t):
        """Flutters, tumbles and comes down with its wings laid out over the ground."""
        drop = float(key(t, (0.15, 0), (0.62, 1), (0.7, 0.97), (0.78, 1)))
        f = float(key(t, (0, 1), (0.5, 0.6), (0.72, 0)))
        limp = float(key(t, (0.45, 0), (0.82, 1)))
        p.shift("body", (0.1 * drop, 0.1 * drop, -(MOTH_Z - 0.32) * drop))
        p.turn("body", x=-27 * (1 - drop) + 4 * drop, z=60 * drop, y=8 * f * wave(t * 3) + 5 * limp)
        p.turn("head", x=17 * (1 - limp) + 16 * limp, z=14 * limp)
        wings(p, 8 + 40 * f * wave(t * 3.5) + 22 * f * (1 - limp) - 13 * limp, 14 * f * wave(t * 3.5, -0.15) - 7 * limp, 4 - 16 * limp, 0)
        for i in range(3):
            p.turn("tail%d" % (i + 1), x=(4 + 20 * f) * (1 - limp) - 17 * limp)
        feelers(p, 0, 0, -22 * limp)
        for s, sx in (("L", 1), ("R", -1)):
            for i in range(3):
                p.turn("leg%s%da" % (s, i), y=-sx * 62 * limp, x=20 * limp)
                p.turn("leg%s%db" % (s, i), y=sx * 78 * limp, x=16 * limp)
    r.speed = {"walk": 1.5, "run": 4.4}
    return {"idle": (3.6, idle), "walk": (0.95, lambda p, t: go(p, t, 6, 8, 34, 18)), "run": (0.6, lambda p, t: go(p, t, 24, 6, 40, 40)), "attack": (1.1, attack), "cast": (1.9, cast), "hurt": (0.42, hurt), "die": (1.7, die)}


def winged(r, prims, W, wings, extra):
    """Feathers and arms of the spread wings go stiffly with the bone at their foot."""
    for (name, P, F), w in zip(prims, W):
        at, mid, lo, hi = pieces(name, P, F)
        on = np.zeros(len(P), bool)
        if name not in ("fur", "leaf"):
            on = wings(mid, lo, hi)
            n = np.bincount(at)[at]
            for s, sx in (("L", 1), ("R", -1)):
                side = on & (mid[:, 0] * sx > 0)
                bones = ["wing%s%d" % (s, i) for i in (1, 2, 3)]
                if side.any():
                    v = among(r, P, bones, 0.02)
                    f = stiffen(at, v, P, r, bones)
                    arm = side & (n > 150)
                    w[side] = f[side]
                    w[arm] = v[arm]
        extra(name, P, w, at, mid, lo, hi, on)
    return W


# ---------------------------------------------------------------- the heron

HERON_Z = 0.64  # it is modelled level on straight legs, this high, both pairs of wings on it
HERON_WING = [(0.075, -0.13, HERON_Z + 0.05), (0.33, -0.05, HERON_Z + 0.09), (0.62, -0.17, HERON_Z + 0.1), (0.84, -0.09, HERON_Z + 0.09)]
HERON_LEG = [(0.055, 0.05, HERON_Z - 0.06), (0.058, 0.09, 0.32), (0.058, 0.045, 0.022)]
HERON_NECK = [(0, -0.18, HERON_Z + 0.04), (0, -0.3, HERON_Z + 0.14), (0, -0.315, HERON_Z + 0.28), (0, -0.275, HERON_Z + 0.41), (0, -0.315, HERON_Z + 0.52)]


def heron():
    r = K.Rig(1.0)
    z = HERON_Z
    r.bone("body", "root", (0, 0.03, z), (0, -0.09, z), 0.085)
    r.chain("body", ["neck1", "neck2", "neck3", "neck4"], [A(*p) for p in HERON_NECK], (0.045, 0.03, 0.026, 0.024))
    h = A(*HERON_NECK[-1])
    r.bone("head", "neck4", h, h + A(0, -0.26, -0.01), 0.03)
    r.bone("tail", "body", (0, 0.2, z), (0, 0.4, z), 0.04)
    for s, sx in (("L", 1), ("R", -1)):
        m = A(sx, 1, 1)
        r.chain("body", ["wing%s%d" % (s, i) for i in (1, 2, 3)], [A(*p) * m for p in HERON_WING], (0.02, 0.02, 0.02))
        r.bone("fold" + s, "body", A(sx * 0.09, -0.12, z + 0.05), A(sx * 0.07, 0.25, z), 0.02)
        a, b, c = (A(*p) * m for p in HERON_LEG)
        r.chain("body", ["leg%s%d" % (s, i) for i in (1, 2, 3)], [a, b, c, c + A(0, -0.09, 0)], (0.03, 0.012, 0.01))
    r.no_skin |= {n for n in r.names if n.startswith(("wing", "fold"))}

    def extra(name, P, w, at, mid, lo, hi, on):
        x, y, h_ = np.abs(mid[:, 0]), mid[:, 1], mid[:, 2] - z
        if name in ("fur", "leaf"):
            give(r, w, (h_ > 0.512) | ((h_ > 0.45) & (y > HERON_NECK[-1][1] + 0.045)), "head")
            give(r, w, (y < -0.2) & (h_ < 0.13), "neck1")
            give(r, w, (y > -0.13) & (h_ < 0.4), "body")
            return
        for s, sx in (("L", 1), ("R", -1)):
            side = ~on & (mid[:, 0] * sx > 0)
            give(r, w, side & (x > 0.03) & (x < 0.15) & (y > -0.22) & (y < 0.31) & (h_ > -0.06) & (h_ < 0.2), "fold" + s)
            leg = side & (h_ < -0.1) & (x > 0.02)
            w[leg] = among(r, P, ["leg%s%d" % (s, i) for i in (1, 2, 3)], 0.007)[leg]
        n = np.bincount(at)[at]
        give(r, w, ~on & (y > 0.31) & (h_ < 0.2) & (h_ > -0.2), "tail")
        give(r, w, ~on & (h_ > 0.44) & (n < 2500) & (lo[:, 2] - z > 0.3), "head")
    r.own = lambda r, prims, W: winged(r, prims, W, lambda mid, lo, hi: np.abs(mid[:, 0]) > 0.155, extra)
    r.rest = True
    return r


def heron_clips(r):
    ONE, NONE = 0.9999, 0.001

    def wear(p, spread):
        for s in "LR":
            p.S["wing%s1" % s] = (ONE,) * 3 if spread else (NONE,) * 3
            p.S["fold" + s] = (NONE,) * 3 if spread else (ONE,) * 3

    def wings(p, up, tip, sweep=0.0, twist=0.0):
        for s, sx in (("L", 1), ("R", -1)):
            p.turn("wing%s1" % s, y=-sx * up, z=sx * sweep, x=twist)
            p.turn("wing%s2" % s, y=-sx * tip * 0.6, z=-sx * sweep * 0.8)
            p.turn("wing%s3" % s, y=-sx * tip, z=sx * sweep * 0.5)

    def neck(p, a, look=(0, 0, 0)):
        """a: the turns of the four pieces and of the head, forward and down = plus."""
        for i in range(4):
            p.turn("neck%d" % (i + 1), x=a[i], z=look[2] * 0.12)
        p.turn("head", x=a[4] + look[0], y=look[1], z=look[2] * 0.6)

    def feet(p, legs=None):
        for s in "LR":
            o = (legs or {}).get(s, ((0, 0, 0), 0))
            p.reach("leg%s1" % s, "leg%s2" % s, "leg%s3" % s, r.head["leg%s3" % s] + A(0, -0.1, 0) + A(*o[0]), K.rot(x=o[1]))

    STAND = (12, -2, -6, 4, 20)  # an S, the bill a little down

    def stand(p, pitch=30.0, dz=0.0, n=STAND, look=(0, 0, 0), legs=None, y=0.0):
        p.shift("body", (0, y, -0.012 + dz))
        p.turn("body", x=-pitch)
        neck(p, n, look)
        p.turn("tail", x=10)
        feet(p, legs)

    AIR = (30, -4, 41, 10, -79)

    def air(p, t, amp=1.0, mid=7.0):
        """One beat a turn of t, legs stretched out behind."""
        d = wave(t, 0.25)
        p.shift("body", (0, 0, -0.045 * d * amp))
        p.turn("body", x=2 + 3 * d * amp)
        neck(p, (AIR[0] - 3 * d * amp, AIR[1], AIR[2], AIR[3], AIR[4]))
        p.turn("tail", x=4 * d * amp)
        wings(p, mid + 30 * amp * wave(t), 1 + 20 * amp * wave(t, -0.17), 6 * amp * d + 3, -7 * amp * d)
        for s, sx in (("L", 1), ("R", -1)):
            p.turn("leg%s1" % s, x=73 + 3 * wave(t, -0.1) * amp, z=-sx * 2)
            p.turn("leg%s2" % s, x=13 + 4 * wave(t, -0.3) * amp)
            p.turn("leg%s3" % s, x=66)

    def mix(p, fa, fb, f):
        """Between two poses; the wings worn stay as p has them."""
        a, b = K.Pose(r), K.Pose(r)
        fa(a)
        fb(b)
        for n in r.names:
            Ra, Rb = a.R.get(n, np.eye(3)), b.R.get(n, np.eye(3))
            p.R[n] = Ra @ partly(Ra.T @ Rb, f)
            p.T[n] = np.asarray(a.T.get(n, A(0, 0, 0))) * (1 - f) + np.asarray(b.T.get(n, A(0, 0, 0))) * f

    st = lambda t, a, b: float(key(t, (a, 0), (b, 1)))  # noqa: E731

    def idle(p, t):
        wear(p, False)
        look = 42 * (st(t, 0.1, 0.14) - st(t, 0.34, 0.38)) - 48 * (st(t, 0.5, 0.54) - st(t, 0.74, 0.78))
        tilt = 14 * (st(t, 0.2, 0.22) - st(t, 0.34, 0.36))
        up = st(t, 0.42, 0.5) - st(t, 0.78, 0.86)  # one leg drawn up for a while
        b = wave(t * 3)
        n = tuple(q + o for q, o in zip(STAND, (3 * up + b, -5 * up, 5 * up - b, -3 * up, 0)))
        stand(p, 30 + b * 0.8, 0.002 * b, n, (2 * b, tilt, look), {"L": ((0, 0.05 * up, 0.17 * up), 48 * up)})
        ruffle = math.sin(math.pi * min(max((t - 0.88) / 0.1, 0), 1))
        p.turn("tail", x=10 + 6 * ruffle * wave(t * 44))
        for s, sx in (("L", 1), ("R", -1)):
            p.turn("fold" + s, y=-sx * 7 * ruffle, z=sx * 3 * ruffle)

    def graze(p, t):
        """Fishing: leans out over the water, waits, stabs, swallows."""
        wear(p, False)
        lean = st(t, 0.0, 0.22) - st(t, 0.7, 0.95)
        hit = float(key(t, (0.46, 0), (0.495, 1), (0.56, 1), (0.66, 0)))
        gulp = math.sin(math.pi * min(max((t - 0.66) / 0.16, 0), 1))
        aim = (34, -26, 24, 26, 14)
        far = (66, 38, 16, -30, -18)
        n = [a + (b - a) * lean for a, b in zip(STAND, aim)]
        n = [a + (b - a) * hit for a, b in zip(n, far)]
        n = [a + b * gulp for a, b in zip(n, (-14, -6, 0, 0, -30))]
        stand(p, 30 - 22 * lean - 14 * hit, -0.07 * lean - 0.05 * hit, n, (0, 0, 5 * wave(t * 2) * lean * (1 - hit)), {"R": ((0, 0.1 * lean, 0), 0), "L": ((0, -0.05 * lean, 0), 0)}, y=0.02 * lean - 0.05 * hit)

    def walk(p, t, stride=0.34, lift=0.13, duty=0.64):
        """Slow high steps; the head stays behind, then catches up."""
        wear(p, False)
        legs = {}
        for s, o in (("L", 0.0), ("R", 0.5)):
            u = (t + o) % 1.0
            if u < duty:
                legs[s] = ((0, -stride / 2 + stride * u / duty, 0), 0)
            else:
                v = (u - duty) / (1 - duty)
                w = v * v * (3 - 2 * v)
                legs[s] = ((0, stride / 2 - stride * w, lift * math.sin(math.pi * v)), 52 * math.sin(math.pi * v ** 0.8))
        k = wave(t * 2, 0.1)
        n = tuple(q + o * k for q, o in zip(STAND, (9, -5, -7, 5, -2)))
        stand(p, 25 + 1.5 * wave(t * 2), 0.008 * wave(t * 2) - 0.012, n, legs=legs)
        p.R["body"] = p.R["body"] @ K.rot(z=2.5 * wave(t))
        feet(p, legs)

    def run(p, t):
        """Long strides with half-open beating wings."""
        walk(p, t, 0.62, 0.15, 0.46)
        wear(p, True)
        wings(p, 24 + 22 * wave(t), 4 + 14 * wave(t, -0.15), 16, 0)

    def fly(p, t):
        wear(p, True)
        air(p, t)

    def glide(p, t):
        wear(p, True)
        air(p, 0.0, 0.0)
        p.shift("body", (0.01 * wave(t), 0, 0.02 * wave(t * 2)))
        p.turn("body", x=1.5 * wave(t * 2, 0.2), y=4 * wave(t))
        for s, sx in (("L", 1), ("R", -1)):
            p.turn("wing%s1" % s, y=-sx * (8 + 1.6 * wave(t * 2)), z=sx * 3)
            p.turn("wing%s3" % s, y=-sx * (2 + 3 * wave(t * 3, 0.1 * sx)), x=2 * wave(t * 2, 0.2 * sx), z=sx * 2)

    def take_off(p, t):
        """Crouches, throws its wings up, jumps; two deep beats, the legs trail behind. Ends in the first moment of `fly`."""
        wear(p, t > 0.12)
        c = float(key(t, (0, 0), (0.2, 1), (0.34, 0)))
        f = st(t, 0.3, 0.72)
        jump = float(key(t, (0.24, 0), (0.55, 0.42), (1, 0)))
        ground = lambda q: stand(q, 30 - 14 * c, -0.13 * c, tuple(a + b * c for a, b in zip(STAND, (22, -8, 4, 6, -14))))  # noqa: E731
        mix(p, ground, lambda q: air(q, 0.0), f)
        p.T["body"] = p.T["body"] + A(0, 0, jump)
        # beats: up at .22, down .40, up .56, down .73, up .87, level at 1 (= fly's start, going up)
        a = float(key(t, (0.12, -6), (0.24, 66), (0.4, -34), (0.56, 48), (0.74, -30), (1, 7)))
        late = float(key(t, (0.12, -6), (0.28, 26), (0.45, -26), (0.61, 22), (0.79, -22), (1, 1 - 20 * 0.876)))
        op = 1 - st(t, 0.12, 0.24)
        wings(p, a, late, 3 + 6 * st(t, 0.8, 1) + 72 * op, -7 * st(t, 0.8, 1))

    def land(p, t):
        """From flight: swings its legs down, brakes with wings wide, touches, folds."""
        wear(p, t < 0.84)
        f = st(t, 0.05, 0.5)
        dip = float(key(t, (0.44, 0), (0.6, 1), (0.8, 0)))
        high = float(key(t, (0, 0), (0.2, 0.2), (0.5, 0)))
        ground = lambda q: stand(q, 30 + 16 * (1 - st(t, 0.45, 0.75)), -0.09 * dip, tuple(a + b * dip for a, b in zip(STAND, (12, -6, 4, 4, -8))),
                                 legs={"L": ((0, -0.08 * (1 - st(t, 0.5, 0.8)), 0), 0), "R": ((0, 0.04 * (1 - st(t, 0.5, 0.8)), 0), 0)})  # noqa: E731
        mix(p, lambda q: air(q, 0.0), ground, f)
        p.T["body"] = p.T["body"] + A(0, 0, high)
        a = float(key(t, (0, 7), (0.12, 40), (0.26, -8), (0.38, 46), (0.52, 6), (0.62, 36), (0.84, -6)))
        late = float(key(t, (0, -16.5), (0.16, 20), (0.3, -20), (0.42, 22), (0.56, -10), (0.66, 12), (0.84, -6)))
        cl = st(t, 0.66, 0.84)
        wings(p, a, late, 9 - 12 * f * (1 - cl) + 72 * cl, -7 - 14 * f * (1 - cl) + 21 * cl)

    def attack(p, t):
        """Wings half open for a threat, then the stab."""
        wear(p, 0.08 < t < 0.9)
        w = key(t, (0, (0, 0)), (0.34, (1, 0)), (0.48, (0, 1)), (0.64, (0, 0.85)), (1, (0, 0)))
        up, hit = float(w[0]), float(w[1])
        n = tuple(q + a * up + b * hit for q, a, b in zip(STAND, (-20, -14, 34, 26, -18), (32, 34, 2, -22, -30)))
        stand(p, 30 + 8 * up - 18 * hit, -0.03 * up - 0.05 * hit, n, legs={"L": ((0, -0.12 * hit, 0), 0)}, y=0.05 * up - 0.14 * hit)
        g = max(up, hit)
        wings(p, -6 + 48 * up + 34 * hit, -6 * (1 - g) + 12 * up, 72 * (1 - g) + 10 * g)

    def hurt(p, t):
        wear(p, 0.06 < t < 0.85)
        d = float(key(t, (0, 0), (0.25, 1), (1, 0)))
        stand(p, 30 + 10 * d, -0.05 * d, tuple(q + o * d for q, o in zip(STAND, (-16, -10, 24, 16, -14))), (0, 0, 30 * d), y=0.05 * d)
        wings(p, -6 + 42 * d, -6 + 6 * d, 72 - 60 * d)

    def die(p, t):
        """The legs give way, it sinks down on its breast, wings open over the ground, the neck laid out."""
        wear(p, t > 0.05)
        c = float(key(t, (0, 0), (0.18, 1), (0.4, 0.3), (0.6, 0)))
        f = float(key(t, (0.12, 0), (0.55, 1), (0.62, 0.96), (0.7, 1)))
        limp = st(t, 0.4, 0.85)
        p.shift("body", (0, -0.06 * f, -(HERON_Z - 0.115) * f + 0.03 * c))
        p.turn("body", x=-30 * (1 - f) - 8 * c, y=10 * f)
        far = (52, 42, 26, -34, 2)
        for i in range(4):
            p.turn("neck%d" % (i + 1), x=STAND[i] + (far[i] - STAND[i]) * limp - 14 * c, z=12 * limp)
        p.turn("head", x=STAND[4] + (far[4] - STAND[4]) * limp + 10 * c, z=14 * limp, y=20 * limp)
        p.turn("tail", x=10 - 14 * f)
        feet(p)
        for s, sx, k in (("L", 1, 1.0), ("R", -1, 0.85)):
            for n, R in (("leg%s1", K.rot(74 * k, -sx * 14, 0)), ("leg%s2", K.rot(x=16)), ("leg%s3", K.rot(x=64))):
                p.R[n % s] = p.R[n % s] @ partly(p.R[n % s].T @ R, f)
        g = max(c, f)
        wings(p, -6 * (1 - g) + 36 * c + 26 * math.sin(math.pi * f) - 4 * limp, 8 * c - 6 * limp, 72 * (1 - g) + 10 * limp)
    r.speed = {"walk": 0.34 / (0.64 * 1.3), "run": 0.62 / (0.46 * 0.55)}
    return {"idle": (7.0, idle), "graze": (3.6, graze), "walk": (1.3, walk), "run": (0.55, run), "take_off": (1.3, take_off), "fly": (1.0, fly), "glide": (5.0, glide), "land": (1.4, land),
            "attack": (0.9, attack), "hurt": (0.4, hurt), "die": (1.5, die)}


# ---------------------------------------------------------------- hung into creatures_rig

LIGHT = lambda most: (lambda mid, size, n: (size.max(1) < most) & (n < 200))  # noqa: E731
K.CREATURES.update({
    "willow_walker": (lambda: willow(WALKER, WALKER_HANG), walker_clips),
    "elder_willow": (lambda: willow(ELDER, ELDER_HANG, elder_beads, elder_own), elder_clips),
    "crystal_crab": (crab, crab_clips), "water_wisp": (wisp, wisp_clips), "glow_moth": (moth, moth_clips), "sky_heron": (heron, heron_clips)})
K.SOFT.update({"willow_walker": 0.06, "elder_willow": 0.08, "crystal_crab": 0.012, "glow_moth": 0.02, "sky_heron": 0.022})


def rig(cid, folder=K.OUT):
    path = os.path.join(folder, cid + ".gltf")
    make, clips = K.CREATURES[cid]
    uv = read_uv(path)

    def with_uv():
        r = make()
        r.uv = uv
        return r
    K.CREATURES[cid] = (with_uv, clips)
    K.rig(cid, folder)
    K.CREATURES[cid] = (make, clips)
    if getattr(make(), "rest", False):
        stand_ready(cid, folder)


def read_uv(path):
    g = json.load(open(path))
    data = open(path[:-5] + ".bin", "rb").read()
    out = []
    for p in g["meshes"][0]["primitives"]:
        a = g["accessors"][p["attributes"]["TEXCOORD_0"]]
        v = g["bufferViews"][a["bufferView"]]
        out.append(np.frombuffer(data, np.float32, a["count"] * 2, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, 2).astype(float))
    return out


def stand_ready(cid, folder):
    """Without a clip playing the bird shows the first moment of idle, not the pose it was modelled in."""
    path = os.path.join(folder, cid + ".gltf")
    g = json.load(open(path))
    data = open(os.path.join(folder, cid + "_rig.bin"), "rb").read()
    an = next(a for a in g["animations"] if a["name"] == "idle")
    for c in an["channels"]:
        a = g["accessors"][an["samplers"][c["sampler"]]["output"]]
        n = {"VEC3": 3, "VEC4": 4}[a["type"]]
        g["nodes"][c["target"]["node"]][c["target"]["path"]] = np.frombuffer(data, np.float32, n, g["bufferViews"][a["bufferView"]]["byteOffset"]).astype(float).tolist()
    json.dump(g, open(path, "w"), separators=(",", ":"))

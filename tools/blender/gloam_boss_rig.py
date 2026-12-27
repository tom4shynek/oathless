"""Shape, bones and movements of the Hollow Reeve (gloam_boss.py), on top of creatures_rig.py. The model says of every vertex which part
it belongs to (attribute _PART in the glTF, PART below), so the skin is worked out by hand. Robe, sleeves, rags of the sail and the chain
of office are swung by a small simulation: they trail behind every movement and pile up on the ground.

Clips and their blows: CLIPS at the end of clips(). Again without the model:  tools/blender/blend.sh tools/blender/gloam_boss.py rig"""
import json
import math
import os

import numpy as np

import creatures_rig as K
from creatures_rig import A, I3, key, rot, unit, wave

CID = "hollow_reeve"
# ---------------------------------------------------------------- the shape
HIPS, WAIST, NECK, HEAD, CROWN = A(0, 0.08, 2.35), A(0, 0.1, 2.95), A(0, -0.02, 3.98), A(0, -0.26, 4.3), A(0, -0.28, 5.0)
ARMS = {"L": [A(0.6, 0.05, 3.82), A(1.0, 0.32, 2.88), A(0.9, -0.72, 2.62), A(0.86, -1.0, 2.66)],
        "R": [A(-0.6, 0.05, 3.82), A(-1.04, 0.3, 2.9), A(-1.02, -0.7, 2.7), A(-1.04, -0.95, 2.7)]}
LEGS = {"L": [A(0.2, 0.06, 2.3), A(0.27, -0.12, 1.2), A(0.29, 0.02, 0.22), A(0.31, -0.3, 0.06)], "R": [A(-0.2, 0.06, 2.3), A(-0.27, -0.08, 1.2), A(-0.29, 0.1, 0.22), A(-0.31, -0.22, 0.06)]}
# the scythe as it rests in the hand: grip, the way up its shaft, the way of its blade
GRIP, AXIS = A(-1.05, -0.9, 2.7), unit(A(-0.05, -0.03, 1.0))
BLADE = unit(A(-0.88, -0.48, 0) - AXIS * float(A(-0.88, -0.48, 0) @ AXIS))
BUTT, TOP = -2.66, 1.95  # ends of the shaft, measured from the grip
# left hand: palm, and for each finger its root, joints and tip
PALM = A(0.87, -0.93, 2.65)
FINGERS = {"L%d" % i: q for i, q in enumerate([
    [A(0.74, -0.84, 2.67), A(0.61, -0.96, 2.71), A(0.57, -1.13, 2.76)],                             # thumb
    [A(0.78, -1.04, 2.67), A(0.75, -1.24, 2.72), A(0.745, -1.45, 2.82)],
    [A(0.855, -1.07, 2.67), A(0.85, -1.3, 2.715), A(0.85, -1.54, 2.8)],
    [A(0.925, -1.05, 2.66), A(0.95, -1.27, 2.70), A(0.965, -1.48, 2.77)],
    [A(0.985, -1.0, 2.645), A(1.035, -1.17, 2.68), A(1.065, -1.33, 2.73)]])}
# the sail: its middle, and the four arms: turn from upright (degrees, to his left), length
AXLE, LEAN = A(0, 0.72, 3.72), -4.0
SAILS = {"T": (11, 2.65), "L": (99, 2.55), "B": (190, 2.3), "R": (283, 1.35)}


def sail_point(turn, along, aside=0.0, off=0.0):
    """A point of the sail: along an arm, aside of it (the wide side of the lattice), off = towards his back (-)."""
    a, b = math.radians(turn), math.radians(LEAN)
    X, Z, Y = A(1, 0, 0), A(0, math.sin(b), math.cos(b)), A(0, math.cos(b), -math.sin(b))
    d, s = X * math.sin(a) + Z * math.cos(a), X * math.cos(a) - Z * math.sin(a)
    return AXLE + d * along + s * aside + Y * off


# the robe hangs on chains: name -> joints from the waist to the hem
SKIRT = {}
for _s, _x in (("L", 1), ("R", -1)):
    SKIRT["front" + _s] = [A(_x * 0.2, -0.3, 2.42), A(_x * 0.3, -0.5, 1.6), A(_x * 0.4, -0.68, 0.8), A(_x * 0.5, -0.88, 0.06)]
    SKIRT["side" + _s] = [A(_x * 0.42, -0.05, 2.42), A(_x * 0.68, -0.12, 1.6), A(_x * 0.9, -0.16, 0.8), A(_x * 1.18, -0.2, 0.06)]
    SKIRT["flank" + _s] = [A(_x * 0.4, 0.25, 2.42), A(_x * 0.62, 0.48, 1.6), A(_x * 0.85, 0.72, 0.8), A(_x * 1.1, 1.05, 0.06)]
    SKIRT["back" + _s] = [A(_x * 0.2, 0.4, 2.42), A(_x * 0.33, 0.75, 1.6), A(_x * 0.48, 1.1, 0.8), A(_x * 0.68, 1.85, 0.06)]
SKIRT["train"] = [A(0, 0.42, 2.42), A(0, 0.82, 1.55), A(0, 1.2, 0.65), A(0, 1.85, 0.08), A(0, 2.75, 0.05)]
SLEEVE = {s: [q[1] * 0.45 + q[2] * 0.55 - A(0, 0, 0.1), q[1] * 0.4 + q[2] * 0.6 - A(0, 0, 0.45), q[1] * 0.4 + q[2] * 0.6 - A(0, 0, 0.9)] for s, q in ARMS.items()}
RAGS = {"L": [sail_point(99, 1.3, 0.1), sail_point(99, 1.3, 0.1) - A(0, 0, 0.65), sail_point(99, 1.3, 0.1) - A(0, 0, 1.3)],
        "T": [sail_point(11, 2.0, 0.5), sail_point(11, 2.0, 0.5) + A(0.25, 0.05, -0.4), sail_point(11, 2.0, 0.5) + A(0.35, 0.08, -0.85)],
        "R": [sail_point(283, 0.75, -0.05), sail_point(283, 0.75, -0.05) - A(0, 0, 0.45), sail_point(283, 0.75, -0.05) - A(0, 0, 0.9)]}
OFFICE = [A(0, -0.5, 3.2), A(0, -0.56, 2.9), A(0, -0.55, 2.55)]  # what hangs at the lowest point of the chain of office
HEART = A(0, -0.16, 3.3)
PART = {n: i + 1 for i, n in enumerate(("robe", "bodice", "mantle", "hood", "head", "eyes", "crown", "sleeveL", "sleeveR", "armL", "armR", "handL", "scythe", "sail", "sailT", "sailL", "sailB", "sailR",
                                        "ragT", "ragL", "ragR", "chest", "office", "glow", "legL", "legR", "roots", "belt", "handR"))}


# ---------------------------------------------------------------- bones

SK = {n: len(q) - 1 for n, q in SKIRT.items()}  # bones that turn; one more lies flat at the end of each


def skeleton():
    r = K.Rig(1.0)
    r.bone("body", "root", HIPS, HIPS + A(0, 0, 0.01), 0.4)
    r.bone("hips", "body", HIPS, WAIST, 0.4)
    r.bone("spine", "body", HIPS + A(0, 0, 0.25), A(0, 0.08, 3.15), 0.3)
    r.bone("chest", "spine", A(0, 0.08, 3.15), NECK, 0.35)
    r.bone("trunk", "chest", A(0, 0.08, 3.15), NECK, 0.35)
    r.bone("glow", "chest", HEART, HEART + A(0, 0, 0.1), 0.05)
    r.bone("neck", "chest", NECK, HEAD, 0.2)
    r.bone("head", "neck", HEAD, CROWN, 0.3)
    r.bone("cowl", "head", HEAD, CROWN, 0.3)
    eye = A(0, -0.55, 4.52)
    r.bone("eyes", "head", eye, eye - A(0, 0.1, 0), 0.05)
    r.bone("crown", "head", A(0, -0.3, 4.74), CROWN, 0.3)
    for s in "LR":
        q = ARMS[s]
        r.chain("chest", ["arm%s%d" % (s, i) for i in (1, 2, 3)], q, [0.12] * 3)
        r.chain("arm%s2" % s, ["sleeve%s1" % s, "sleeve%s2" % s], SLEEVE[s], [0.1] * 2)
    r.bone("scythe", "armR3", GRIP, GRIP + AXIS, 0.1)
    for f, q in FINGERS.items():
        r.chain("armL3", ["f%sa" % f, "f%sb" % f], q, [0.03] * 2)
    r.bone("sail", "chest", AXLE, AXLE + A(0, 0, 0.3), 0.2)
    for k, (turn, L) in SAILS.items():
        r.bone("sail" + k, "sail", sail_point(turn, 0.3), sail_point(turn, L), 0.1)
        if k in RAGS:
            r.chain("sail" + k, ["rag%s1" % k, "rag%s2" % k], RAGS[k], [0.1] * 2)
    r.chain("chest", ["office1", "office2"], OFFICE, [0.1] * 2)
    for s in "LR":
        r.chain("hips", ["leg%s%d" % (s, i) for i in (1, 2, 3)], LEGS[s], [0.13] * 3)
    for n, q in SKIRT.items():
        r.chain("hips", ["%s%d" % (n, i + 1) for i in range(SK[n])], q, [0.1] * 9)
        r.bone(n + "F", "%s%d" % (n, SK[n]), q[-1], q[-1] + A(0, 0.1, 0), 0.1)
    r.own = own
    return r


# ---------------------------------------------------------------- weights

def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def chain_w(s, joints, widths):
    """Shares of n bones along a line: joints = where bone i begins (i >= 1), widths = how softly it takes over."""
    up = [np.ones(len(s))] + [ss(j - w, j + w, s) for j, w in zip(joints, widths)] + [np.zeros(len(s))]
    return np.stack([np.minimum.reduce(up[:i + 1]) - np.minimum.reduce(up[:i + 2]) for i in range(len(joints) + 1)], 1)


def leg_param(P, pts):
    """Length down a line and distance from it."""
    best, s, acc = np.full(len(P), 1e9), np.zeros(len(P)), 0.0
    for a, b in zip(pts, pts[1:]):
        L = np.linalg.norm(b - a)
        t = np.clip((P - a) @ (b - a) / (L * L), 0, 1)
        d = np.linalg.norm(P - a - t[:, None] * (b - a), axis=1)
        m = d < best
        best[m], s[m] = d[m], acc + t[m] * L
        acc += L
    return s, best


def robe_w(P, names):
    """The two nearest chains, by their heights; the belt goes with the hips."""
    ch = list(SKIRT)
    D, S = np.zeros((len(P), len(ch))), []
    for k, n in enumerate(ch):
        q = SKIRT[n]
        pts = [q[0] + A(q[0][0] * 0.0, 0, 0.3)] + q
        s, d = leg_param(P, pts)
        D[:, k] = d + 0.02
        # each joint pulls most where it is, and fades to its neighbours: so the cloth between two joints is always between them
        j = np.r_[0, np.cumsum([np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])])]
        S.append(np.stack([np.interp(s, j, np.eye(len(j))[i]) for i in range(len(j))], 1))
    third = np.sort(D, 1)[:, 2:3]
    w = np.maximum(1 / D - 1 / third, 0) ** 1.4 + 1e-12
    w /= w.sum(1, keepdims=True)
    W = np.zeros((len(P), len(names)))
    for k, n in enumerate(ch):
        for i, b in enumerate(["hips"] + ["%s%d" % (n, i + 1) for i in range(SK[n])] + [n + "F"]):
            W[:, names.index(b)] += w[:, k] * S[k][:, i]
    return W


def smooth(W, P, F, n):
    w, lab, e = K.islands(P, F)
    N = w.max() + 1
    acc = np.zeros((N, W.shape[1]))
    np.add.at(acc, w, W)
    acc /= np.bincount(w, minlength=N)[:, None]
    c = np.ones(N)
    np.add.at(c, e[:, 0], 1)
    np.add.at(c, e[:, 1], 1)
    for _ in range(n):
        s = acc.copy()
        np.add.at(s, e[:, 0], acc[e[:, 1]])
        np.add.at(s, e[:, 1], acc[e[:, 0]])
        acc = s / c[:, None]
    return acc[w]


def arm_w(P, s, names, sleeve=False):
    q = ARMS[s]
    t, _ = leg_param(P, q)
    l1, l2 = np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[1])
    W = np.zeros((len(P), len(names)))
    if sleeve:
        w = chain_w(t, [l1], [0.17])
        W[:, names.index("arm%s1" % s)], W[:, names.index("arm%s2" % s)] = w[:, 0], w[:, 1]
        u = np.clip((t - l1) / l2, 0, 1)
        low = (q[1] * (1 - u)[:, None] + q[2] * u[:, None])[:, 2] - P[:, 2]
        a = ss(0.1, 0.36, low) * ss(l1 - 0.25, l1 + 0.1, t)
        b = ss(0.42, 0.72, low)
        W *= (1 - a)[:, None]
        W[:, names.index("sleeve%s1" % s)] += a * (1 - b)
        W[:, names.index("sleeve%s2" % s)] += a * b
    else:
        w = chain_w(t, [l1, l1 + l2], [0.1, 0.07])
        for i in range(3):
            W[:, names.index("arm%s%d" % (s, i + 1))] = w[:, i]
    return W


def own(r, prims, W):
    names = r.names
    ix = names.index
    one = lambda n, b: np.eye(len(names))[np.full(n, ix(b))]  # noqa: E731
    same = {"head": "cowl", "eyes": "eyes", "crown": "crown", "handR": "armR3", "scythe": "scythe", "sail": "sail", "chest": "trunk", "glow": "glow"}
    for i, ((name, P, F), part) in enumerate(zip(prims, r.parts)):
        out = np.zeros((len(P), len(names)))
        for k, pid in PART.items():
            m = part == pid
            if not m.any():
                continue
            Q = np.asarray(P[m], float)
            f = F[m[F].all(1)]
            f = (np.cumsum(m) - 1)[f]
            soft = 0
            if k in same:
                w = one(len(Q), same[k])
            elif k == "robe":
                w, soft = robe_w(Q, names), 4
            elif k == "roots":  # each root and straw stays as it is and lies on the ground
                _, lab, _ = K.islands(Q, f)
                ids, at = np.unique(lab, return_inverse=True)
                at = at.ravel()
                mid = np.stack([np.bincount(at, Q[:, c]) / np.bincount(at) for c in range(3)], 1)
                mid = mid * A(0.8, 0.8, 0)
                ch = list(SKIRT)
                d = np.stack([np.linalg.norm(mid - SKIRT[n][-1] * A(1, 1, 0), axis=1) for n in ch], 1) + 0.02
                third = np.sort(d, 1)[:, 2:3]
                g = np.maximum(1 / d - 1 / third, 0) + 1e-12
                g /= g.sum(1, keepdims=True)
                w = np.zeros((len(Q), len(names)))
                for c, n in enumerate(ch):
                    w[:, ix(n + "F")] = g[at, c]
            elif k == "belt":
                a = ss(2.3, 2.5, Q[:, 2])
                w = robe_w(Q, names) * (1 - a)[:, None] + one(len(Q), "hips") * a[:, None]
            elif k == "bodice":
                a = ss(2.5, 2.8, Q[:, 2])
                b = ss(2.85, 3.3, Q[:, 2])
                w = one(len(Q), "hips") * (1 - a)[:, None] + one(len(Q), "spine") * (a * (1 - b))[:, None] + one(len(Q), "trunk") * (a * b)[:, None]
            elif k == "mantle":
                w = one(len(Q), "trunk")
                for s, x in (("L", 1), ("R", -1)):
                    a = 0.62 * ss(0.34, 0.8, Q[:, 0] * x)
                    w = w * (1 - a)[:, None]
                    w[:, ix("arm%s1" % s)] += a
                soft = 3
            elif k == "hood":
                a = ss(3.86, 4.22, Q[:, 2] + 0.25 * np.abs(Q[:, 1] + 0.1) * (Q[:, 1] < 0))
                n = ss(3.75, 3.98, Q[:, 2])
                w = one(len(Q), "cowl") * a[:, None] + one(len(Q), "neck") * ((1 - a) * n)[:, None] + one(len(Q), "trunk") * ((1 - a) * (1 - n))[:, None]
                soft = 3
            elif k[:6] == "sleeve":
                w, soft = arm_w(Q, k[6], names, True), 3
            elif k[:3] == "arm":
                w = arm_w(Q, k[3], names)
            elif k == "handL":
                w = one(len(Q), "armL3")
                D = np.stack([leg_param(Q, q)[1] for q in FINGERS.values()], 1)
                near = D.argmin(1)
                for j, (n, q) in enumerate(FINGERS.items()):
                    t, _ = leg_param(Q, q)
                    l1 = np.linalg.norm(q[1] - q[0])
                    along = (Q - q[0]) @ unit(q[1] - q[0])
                    c = chain_w(t, [l1], [0.03])
                    a = ss(-0.03, 0.03, along) * (near == j)
                    w = w * (1 - a)[:, None]
                    w[:, ix("f%sa" % n)] += a * c[:, 0]
                    w[:, ix("f%sb" % n)] += a * c[:, 1]
            elif k in ("sailT", "sailL", "sailB", "sailR"):
                w = one(len(Q), k)
            elif k[:3] == "rag":
                pts = RAGS[k[3]]
                h = pts[0][2] - Q[:, 2]
                c = chain_w(h, [0.0, pts[0][2] - pts[1][2]], [0.25, 0.3])
                w = np.zeros((len(Q), len(names)))
                for j, b in enumerate(("sail" + k[3], k + "1", k + "2")):
                    w[:, ix(b)] = c[:, j]
                soft = 2
            elif k == "office":
                a = ss(2.98, 2.85, Q[:, 2])
                w = one(len(Q), "office1") * (1 - a)[:, None] + one(len(Q), "office2") * a[:, None]
            elif k[:3] == "leg":
                q = LEGS[k[3]]
                t, _ = leg_param(Q, q)
                l1 = np.linalg.norm(q[1] - q[0])
                l2 = np.linalg.norm(q[2] - q[1])
                c = chain_w(t, [l1, l1 + l2 - 0.05], [0.15, 0.1])
                c = np.where((Q[:, 2] < 0.3)[:, None], A(0, 0, 1), c)
                w = np.zeros((len(Q), len(names)))
                for j in range(3):
                    w[:, ix("%s%d" % (k, j + 1))] = c[:, j]
            else:
                raise ValueError(k)
            if soft and name not in ("leaf", "fur") and len(f):
                w = smooth(w, Q, f, soft)
            out[m] = w
        W[i] = out
        assert abs(out.sum(1) - 1).max() < 1e-3, (name, out.sum(1).min(), np.unique(part[abs(out.sum(1) - 1) > 1e-3]))
    return W


# ---------------------------------------------------------------- poses

def about(ax, a):
    X = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return I3 + math.sin(a) * X + (1 - math.cos(a)) * X @ X


def between(e, d):
    c, v = float(e @ d), np.cross(e, d)
    n = np.linalg.norm(v)
    return I3 if n < 1e-7 else about(v / n, math.atan2(n, c))


def ortho(axis, blade):
    a = unit(A(*axis))
    b = unit(A(*blade) - a * (A(*blade) @ a))
    return np.stack([a, b, np.cross(a, b)], 1)


REST = ortho(AXIS, BLADE)


def limb(p, s, target, R, pole):
    """Arm s: its wrist at target (world), the hand turned by R, the elbow towards pole."""
    r = p.rig
    a, b, c = ("arm%s%d" % (s, i) for i in (1, 2, 3))
    for n in (a, b, c):
        p.R.pop(n, None)
    G = p.globals()
    o = G[a][1]
    e1, e2 = r.head[b] - r.head[a], r.head[c] - r.head[b]
    l1, l2 = np.linalg.norm(e1), np.linalg.norm(e2)
    d = np.asarray(target, float) - o
    L = min(max(np.linalg.norm(d), 0.25), (l1 + l2) * 0.995)
    u = unit(d)
    w = unit(pole - u * (pole @ u))
    n0, n1 = unit(np.cross(e1, e1 + e2)), np.cross(w, u)
    ca = max(-1.0, min(1.0, (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L)))
    knee = l1 * (ca * u + math.sqrt(1 - ca * ca) * w)
    f = lambda d_, n_: np.stack([d_, n_, np.cross(d_, n_)], 1)  # noqa: E731
    Ga = f(unit(knee), n1) @ f(unit(e1), n0).T
    Gb = f(unit(u * L - knee), n1) @ f(unit(e2), n0).T
    p.R[a], p.R[b], p.R[c] = G[r.parent[a]][0].T @ Ga, Ga.T @ Gb, Gb.T @ R


def place(p, bone, M, o):
    """A bone put anywhere in the world."""
    r = p.rig
    P, q = p.globals()[r.parent[bone]]
    p.R[bone] = P.T @ M
    p.T[bone] = P.T @ (np.asarray(o, float) - q) - (r.head[bone] - r.head[r.parent[bone]])


POLE = {"L": A(0.55, 0.75, -0.6), "R": A(-0.55, 0.75, -0.6)}


def wield(p, grip, axis, blade, slide=0.0, pole=None):
    """The scythe held in the right hand at grip; slide = how far down its shaft (metres, < 0 = towards the foot) the hand has gone."""
    R = ortho(axis, blade) @ REST.T
    C = p.globals()["chest"][0]
    limb(p, "R", A(*grip) + R @ (ARMS["R"][2] - GRIP), R, C @ (POLE["R"] if pole is None else A(*pole)))
    p.T["scythe"] = -AXIS * slide


def lefthand(p, palm, R, pole=None):
    C = p.globals()["chest"][0]
    limb(p, "L", A(*palm) + R @ (ARMS["L"][2] - PALM), R, C @ (POLE["L"] if pole is None else A(*pole)))


def fingers(p, curls):
    """0 = open, 1 = closed; thumb first."""
    for i, c in enumerate(curls):
        if i == 0:
            p.R["fL0a"], p.R["fL0b"] = rot(z=38 * c) @ rot(x=-34 * c, y=20 * c), rot(z=52 * c) @ rot(x=-14 * c)
        else:
            p.turn("fL%da" % i, x=-72 * c, z=(2.5 - i) * 4 * c)
            p.turn("fL%db" % i, x=-88 * c)


def leftgrip(p, at, axis, f, free_palm=PALM, free_R=I3, turn=-50, way=1):
    """The left hand on the shaft at a point (world); f = 0 .. 1 from where it is otherwise."""
    o = p.globals()["armL1"][1]
    x = unit(A(*axis)) * way
    d = unit(np.asarray(at, float) - o)
    n = unit(d - x * (d @ x))
    n = about(x, math.radians(turn)) @ n
    y = np.cross(n, x)
    R = np.stack([x, y, n], 1)
    palm = np.asarray(at, float) - n * 0.075
    c = max(-1.0, min(1.0, (np.trace(free_R.T @ R) - 1) / 2))
    a = math.acos(c)
    D = free_R.T @ R
    v = A(D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1])
    R = free_R @ (I3 if a < 1e-4 or np.linalg.norm(v) < 1e-6 else about(unit(v), a * f))
    lefthand(p, A(*free_palm) * (1 - f) + palm * f, R)


def feet(p, off=None):
    """off: side -> ((x, y, z), heel up in degrees[, turn])."""
    r = p.rig
    for s in "LR":
        o, *t = (off or {}).get(s, ((0, 0, 0), 0.0))
        E = rot(x=t[0], z=t[1] if len(t) > 1 else 0)
        rest = r.head["leg%s3" % s]
        ball = rest * A(1, 1, 0) + A(0, -0.6, 0)
        goal = ball + A(*o) + E @ (rest - ball)
        # there is no flesh in the robe: when he sinks, the legs slide up inside it rather than push their knees through the cloth
        p.T.pop("leg%s1" % s, None)
        G = p.globals()
        M, h = G["hips"][0], G["leg%s1" % s][1]
        up = 0.0
        while up < 0.75 and np.linalg.norm(h + M @ A(0, 0.1, 1) * up - goal) < 2.0:
            up += 0.01
        p.T["leg%s1" % s] = A(0, 0.1, 1) * up
        p.reach("leg%s1" % s, "leg%s2" % s, "leg%s3" % s, goal, E)


# ---------------------------------------------------------------- cloth

class Cloth:
    """Everything that hangs, as one bundle of chains: points under weight, drawn back to where they belong."""

    def __init__(self, r):
        self.r = r
        self.chains = []  # names, root bone, rest points, kind
        for n, q in SKIRT.items():
            self.chains.append((["%s%d" % (n, i + 1) for i in range(SK[n])], "hips", q, "skirt"))
        for s in "LR":
            self.chains.append((["sleeve%s1" % s, "sleeve%s2" % s], "arm%s2" % s, SLEEVE[s], "sleeve"))
        for k in RAGS:
            self.chains.append((["rag%s1" % k, "rag%s2" % k], "sail" + k, RAGS[k], "rag"))
        self.chains.append((["office1", "office2"], "chest", OFFICE, "office"))
        N = self.N = max(len(q) for _, _, q, _ in self.chains)
        C = self.C = len(self.chains)
        self.rest = np.zeros((C, N, 3))
        self.on = np.zeros((C, N), bool)
        self.pull, self.damp = np.zeros((C, N)), np.zeros((C, N))
        for i, (_, _, q, kind) in enumerate(self.chains):
            n = len(q)
            self.rest[i, :n], self.on[i, :n] = q, True
            self.rest[i, n:] = q[-1]
            a, b, d = {"skirt": (0.3, 0.075, 0.9), "sleeve": (0.05, 0.012, 0.93), "rag": (0.05, 0.012, 0.955), "office": (0.1, 0.05, 0.92)}[kind]
            self.pull[i, :n] = np.linspace(a, b, n)
            self.damp[i] = d
        self.seg = np.linalg.norm(np.diff(self.rest, axis=1), axis=2)
        self.live = self.on[:, 1:] & (self.seg > 1e-6)
        self.kind = np.array([c[3] for c in self.chains])
        self.skirt = self.kind == "skirt"

    def goal(self, G, spread):
        X = np.zeros_like(self.rest)
        for i, (_, root, _, kind) in enumerate(self.chains):
            M, o = G[root]
            rel = self.rest[i] - self.r.head[root]
            if kind == "skirt":  # the lower, the less it knows of the hips' lean
                f = np.linspace(0, 1, 4).clip(0, 1)
                f = np.r_[f, np.ones(self.N - 4)] ** 0.7
                fwd = M @ A(0, -1, 0)
                a = math.atan2(fwd[0], -fwd[1])
                Y = about(A(0, 0, 1), a)
                full = o + rel @ M.T
                yaw = o * A(1, 1, 0) + (rel * A(1, 1, 0) * (1 + (spread - 1) * f)[:, None]) @ Y.T
                yaw[:, 2] = self.rest[i, :, 2] * max(o[2], 0.1) / self.r.head[root][2]
                X[i] = full * (1 - f)[:, None] + yaw * f[:, None]
            else:
                X[i] = o + rel @ M.T
        return X

    def swing(self, count, length, fn, loop, wind=0.0, spread=None, short=None):
        r, frames = self.r, []
        for f in range(count):
            p = K.Pose(r)
            fn(p, f / (count - 1))
            # a track that stands still is left out of the file, and then the bone keeps what the clip before did to it
            e = 1.5e-4 * math.sin(math.pi * f / (count - 1))
            for n in ("scythe", "sail", "legL1", "legR1"):
                p.T[n] = np.asarray(p.T.get(n, np.zeros(3)), float) + A(0, 0, e)
            for n in ("glow", "trunk"):
                p.S[n] = tuple(np.array(p.S.get(n, (1.0, 1.0, 1.0))) + e)
            frames.append(p)
        G = [p.globals() for p in frames]
        goals = np.array([self.goal(g, spread(f / (count - 1)) if spread else 1.0) for f, g in enumerate(G)])
        knees = np.array([[[g["leg%s%d" % (s, i)][1] for i in (1, 2, 3)] for s in "LR"] for g in G])
        dt = length / (count - 1) / 4
        X = goals[0].copy()
        V = X.copy()
        store = np.zeros((count,) + X.shape)
        order = ([(0, 0)] * 30 if not loop else [(f, max(f - 1, 0)) for _ in range(2) for f in range(count)]) + [(f, max(f - 1, 0)) for f in range(count)]
        heavy = np.where(self.skirt, 5.0, 9.8)[:, None]
        for f, b in order:
            # the robe gathers when he sinks: its lengths are those of the place it belongs to at this moment
            want = np.linalg.norm(np.diff(goals[f], axis=1), axis=2)
            seg = np.where(self.skirt[:, None], want * (short(f / (count - 1)) if short else 1.0), self.seg)
            for sub in range(1, 5):
                goal = goals[b] + (goals[f] - goals[b]) * sub / 4
                legs = knees[b] + (knees[f] - knees[b]) * sub / 4
                v = (X - V) * self.damp[..., None]
                ground = self.skirt[:, None] & (X[..., 2] < 0.1)
                v[..., :2] *= np.where(ground, 0.82, 1.0)[..., None]
                new = X + v
                new[..., 2] -= heavy * dt * dt
                new[..., 1] += wind * dt * dt * np.where(self.kind == "office", 0.0, 1.0)[:, None]
                V, X = X, new
                X = X + (goal - X) * self.pull[..., None]
                X[self.skirt, 1] += (goal[self.skirt, 1] - X[self.skirt, 1]) * 0.12
                for it in range(5):
                    X[:, 0] = goal[:, 0]
                    d = X[:, 1:] - X[:, :-1]
                    L = np.maximum(np.linalg.norm(d, axis=2), 1e-6)
                    c = d * (np.where(self.live, 1 - seg / L, 0.0))[..., None]
                    for j in range(self.N - 1):  # one joint after the other, from above
                        d = X[:, j + 1] - X[:, j]
                        L = np.maximum(np.linalg.norm(d, axis=1), 1e-6)
                        c = d * np.where(self.live[:, j], 1 - seg[:, j] / L, 0.0)[:, None]
                        if j == 0:
                            X[:, 1] -= c
                        else:
                            X[:, j] += c * 0.35
                            X[:, j + 1] -= c * 0.65
                    # knees and feet push the robe before them
                    for leg in legs:
                        for a, e, rad in ((leg[0], leg[1], 0.32), (leg[1], leg[2], 0.3)):
                            Q = X[self.skirt, 1:]
                            u = np.clip(((Q - a) @ (e - a)) / max((e - a) @ (e - a), 1e-6), 0, 1)
                            q = Q - (a + u[..., None] * (e - a))
                            D = np.maximum(np.linalg.norm(q, axis=2), 1e-6)
                            X[self.skirt, 1:] = Q + q / D[..., None] * np.maximum(rad - D, 0)[..., None]
                    X[..., 2] = np.maximum(X[..., 2], np.minimum(goal[..., 2] * 0 + 0.05, np.maximum(goal[..., 2], 0.05)))
                k = np.nonzero(self.kind == "office")[0][0]  # it lies on his breast, not in it
                M, o = G[f]["chest"]
                loc = (X[k] - o) @ M
                lim = (self.rest[k] - r.head["chest"])[:, 1] + 0.02
                loc[:, 1] = np.minimum(loc[:, 1], lim)
                X[k] = o + loc @ M.T
            store[f] = X
        if loop:
            last = store[-1].copy()
            for k in range(1, 9):
                store[-k] = store[-k] + (store[0] - last) * (9 - k) / 8
        for f, p in enumerate(frames):
            for i, (names, root, q, kind) in enumerate(self.chains):
                M, o = G[f][root]
                P = store[f, i]
                parent, po, ph = M, o, r.head[root]
                fwd = G[f]["hips"][0] @ A(0, -1, 0)
                if kind == "skirt":
                    # the joints go where the cloth is, the skin is drawn between them; nothing is tilted, only pressed flat with his height
                    Y = about(A(0, 0, 1), math.atan2(fwd[0], -fwd[1]))
                    h = min(max(o[2] / r.head["hips"][2], 0.1), 1.1)
                    for j, n in enumerate(names + [names[0][:-1] + "F"]):
                        last = j == len(names)
                        p.R[n] = parent.T @ Y if j == 0 else I3
                        p.S[n] = (1, 1, h) if j == 0 else (1, 1, 1 / h) if last else (1, 1, 1)
                        at = P[j] * A(1, 1, 0) + A(0, 0, r.head[n][2]) if last else P[j]
                        p.T[n] = np.linalg.inv(parent) @ (at - po) - (r.head[n] - ph)
                        parent, po, ph = Y * A(1, 1, h)[None, :], at, r.head[n]
                    continue
                for j, n in enumerate(names):
                    e, d = unit(q[j + 1] - q[j]), unit(M.T @ (P[j + 1] - P[j]))
                    W = M @ between(e, d)
                    p.R[n] = parent.T @ W
                    parent = W
        return frames


# ---------------------------------------------------------------- clips

STRIDE = {"walk": (1.25, 0.6, 1.75), "run": (1.9, 0.5, 1.15)}  # length of a step on the ground, share of the time on it, seconds
OPEN = (0.12, 0.1, 0.05, 0.1, 0.16)
SPIN = {}


def clips(r):
    cloth = Cloth(r)

    def breathe(p, t, n=1, f=1.0):
        b = wave(t * n)
        p.shift("body", (0, 0, 0.012 * f * (b - 0.0)))
        p.S["trunk"] = (1 + 0.008 * f * b, 1 + 0.014 * f * b, 1 + 0.006 * f * b)
        g = 1 + 0.1 * wave(t * n, 0.2) + 0.05 * wave(t * n * 3, 0.1)
        p.S["glow"] = (g, g, g)

    def sway(p, a, b=0.0):
        """The sail on his back gives a little."""
        p.turn("sail", y=a, x=b)
        for k, f in (("T", 0.6), ("L", 0.9), ("R", 0.5)):
            p.turn("sail" + k, y=a * f, x=b * f)

    def stand(p, z=0.0):
        """The scythe's foot on the ground beside him."""
        wield(p, GRIP, AXIS, BLADE)

    def idle(p, t):
        """He counts the sheaves on his fingers, comes to the last one, and it is not there."""
        breathe(p, t, 2)
        lost = float(key(t, (0.5, 0), (0.62, 1), (0.84, 1), (1, 0)))
        no = lost * wave(t * 4.0, 0.1) * float(key(t, (0.62, 0), (0.68, 1), (0.78, 1), (0.84, 0)))
        s = wave(t)
        p.T["body"] = p.T["body"] + A(0.03 * s, 0, 0)
        p.turn("body", y=0.8 * s)
        p.turn("spine", x=2 - 2 * lost, z=1.5 * wave(t, 0.1))
        p.turn("chest", x=2.5 - 4 * lost, z=5 - 5 * lost, y=-0.8 * s)
        beat = [float(key(t, (0.055 + 0.09 * i, 0), (0.1 + 0.09 * i, 1), (0.6 + 0.03 * (4 - i), 1), (0.72 + 0.035 * (4 - i), 0))) for i in range(5)]
        nod = sum(math.exp(-((t - 0.09 - 0.09 * i) / 0.018) ** 2) for i in range(5))
        p.turn("neck", x=2 - 5 * lost + 1.2 * nod, z=7 - 8 * lost)
        p.turn("head", x=2 - 7 * lost + 1.2 * nod, z=11 - 14 * lost + 9 * no, y=4 - 7 * lost)
        feet(p)
        stand(p)
        order = [beat[4], beat[0], beat[1], beat[2], beat[3]]
        lift = A(-0.06 * (1 - lost), 0.02 + 0.06 * lost, 0.14 * (1 - lost) - 0.16 * lost)
        lefthand(p, PALM + lift + A(0, 0, 0.012 * nod), rot(x=-14 + 22 * lost, z=-14 + 10 * lost, y=-8))
        fingers(p, [o + (1 - o) * c for o, c in zip(OPEN, order)])
        sway(p, 0.7 * wave(t, 0.1), 0.5 * wave(t * 2, 0.3))

    def step(p, t, kind):
        stride, duty, _ = STRIDE[kind]
        lift = 0.2 if kind == "walk" else 0.34
        off = {}
        for s, ph in (("L", 0.0), ("R", 0.5)):
            u = (t + ph) % 1.0
            if u < duty:
                y, z, c = -stride / 2 + stride * u / duty, 0.0, 17 * ss(0.72, 1.0, u / duty)
            else:
                v = (u - duty) / (1 - duty)
                q = v * v * (3 - 2 * v)
                y, z, c = stride / 2 - stride * q, lift * math.sin(math.pi * v) ** 0.9, 17 * (1 - v) - 5 * math.sin(math.pi * v) * v
            off[s] = ((0, y, z), c)
        feet(p, off)

    def walk(p, t):
        """Slow, upright, the scythe set down like a staff with every second step."""
        w = wave(t, 0.05)
        p.shift("body", (0.07 * wave(t, 0.98), 0, -0.13 + 0.035 * wave(t * 2, 0.05)))
        p.turn("body", x=3, y=1.8 * wave(t, 0.98), z=-3 * w)
        p.turn("spine", x=1, z=3 * w)
        p.turn("chest", x=2 + 0.8 * wave(t * 2, 0.2), z=4 * w, y=-1.8 * wave(t, 0.98))
        p.turn("neck", x=-1)
        p.turn("head", x=2 + 1.2 * wave(t * 2, 0.3), z=-4 * w)
        step(p, t, "walk")
        stride, duty, _ = STRIDE["walk"]
        u = (t + 0.93) % 1.0  # the staff goes with the left foot
        if u < duty:
            y, z = -stride / 2 + stride * u / duty, 0.0
        else:
            v = (u - duty) / (1 - duty)
            y, z = stride / 2 - stride * v * v * (3 - 2 * v), 0.24 * math.sin(math.pi * v)
        foot = A(-1.12, -0.75 + y, 0.02 + z)
        grip = A(-1.02, -0.72 + y * 0.42, 2.62 + z * 0.8)
        ax = unit(grip - foot)
        wield(p, foot + ax * 2.66, ax, BLADE)
        lefthand(p, PALM + A(0.0, -0.05 - 0.13 * w, -0.2 + 0.03 * wave(t * 2)), rot(x=12, z=-12, y=-22))
        fingers(p, (0.3, 0.35, 0.35, 0.4, 0.45))
        sway(p, 1.3 * wave(t, 0.9), 1.0 * wave(t * 2, 0.9))

    def run(p, t):
        """He leans into it like a man before a plough, the scythe low beside him, its blade behind."""
        w = wave(t, 0.05)
        p.shift("body", (0.06 * wave(t, 0.98), -0.1, -0.3 + 0.075 * wave(t * 2, 0.0)))
        p.turn("body", x=13, y=2.5 * wave(t, 0.98), z=-6 * w)
        p.turn("spine", x=6, z=6 * w)
        p.turn("chest", x=5 + 1.5 * wave(t * 2, 0.2), z=6 * w - 6)
        p.turn("neck", x=-9)
        p.turn("head", x=-11 + 1.5 * wave(t * 2, 0.3), z=-6 * w + 5)
        step(p, t, "run")
        wield(p, (-1.05, -0.55 + 0.1 * w, 2.12 + 0.05 * wave(t * 2, 0.1)), (-0.42 + 0.02 * w, 0.9, -0.06), (-0.88, -0.4, 0.3), 0.0002 * wave(t))
        lefthand(p, A(0.98, -0.75 - 0.4 * w, 2.25 + 0.12 * w), rot(x=5 - 14 * w, z=-6, y=-60))
        fingers(p, (0.35, 0.3, 0.35, 0.4, 0.45))
        sway(p, 2.2 * wave(t, 0.9), 2 * wave(t * 2, 0.85))

    def hurt(p, t):
        d, e = float(key(t, (0, 0), (0.2, 1), (1, 0))), float(key(t, (0, 0), (0.42, 1), (1, 0)))
        p.shift("body", (0.05 * d, 0.16 * d, -0.09 * e))
        p.turn("body", x=-4 * d, z=7 * d)
        p.turn("spine", x=-4 * d + 4 * e)
        p.turn("chest", x=-6 * d + 9 * e, z=9 * d, y=4 * d)
        p.turn("neck", x=-6 * d + 5 * e)
        p.turn("head", x=-10 * d + 9 * e, z=12 * d, y=-7 * d)
        feet(p, {"L": ((0, 0.14 * d, 0), 0)})
        wield(p, GRIP + A(-0.02, 0.06, 0) * d, AXIS + A(0.0, 0.06, 0) * d, BLADE)
        lefthand(p, PALM + A(-0.3, 0.02, 0.45) * e, rot(x=-30 * e, z=-34 * e, y=-20 * e))
        fingers(p, [o + 0.45 * d for o in OPEN])
        sway(p, -4 * d + 2 * e, -3 * d)

    def scythe_at(p, t, az, slope, hold, reach_=1.12, z=1.95, back=0.0, cut=1):
        """Both hands low on the shaft, the blade out over the ground: az = where it points (0 = ahead, + = his left)."""
        a = math.radians(az)
        d = A(math.sin(a), -math.cos(a), 0)
        s = math.radians(slope)
        ax = d * math.cos(s) - A(0, 0, math.sin(s))
        bl = A(math.cos(a), math.sin(a), 0) * cut + A(0, 0, -0.12)
        c = A(0.0, -0.05, 0)
        side = math.radians(max(-62, min(62, az * 0.55)) - 14)
        grip = c + A(math.sin(side) * reach_, -math.cos(side) * reach_, z)
        both = part(REST, ortho(ax, bl), hold)
        ax_, bl_ = both[:, 0], both[:, 1]
        g = GRIP * (1 - hold) + grip * hold
        slide = -2.0 * hold
        wield(p, g, ax_, bl_, slide)
        leftgrip(p, p.globals()["scythe"][1] + unit(p.globals()["scythe"][0] @ AXIS) * (slide - 0.5), ax_, float(ss(0.25, 0.95, hold)))
        fingers(p, [o + (0.8 - o) * float(ss(0.5, 1, hold)) for o in OPEN])

    def mow(p, t, side):
        """side = 1: from his right to his left."""
        k = float(key(t, (0, 0), (0.34, -1), (0.42, -1.04), (0.6, 1.0), (0.68, 1.06), (0.82, 0.45), (1, 0.45))) * side
        hold = float(key(t, (0, 0), (0.24, 1), (0.8, 1), (1, 0)))
        low = float(key(t, (0, 0), (0.34, 0.6), (0.5, 1), (0.7, 0.8), (1, 0)))
        lead = float(key(t + 0.03, (0, 0), (0.34, -1), (0.42, -1.04), (0.6, 1.0), (0.7, 1.06), (1.03, 0))) * side
        p.shift("body", (0.14 * lead, -0.18 * low, -0.27 * low))
        p.turn("body", x=6 * low, z=13 * lead, y=-3 * lead)
        p.turn("spine", x=5 * low, z=13 * lead)
        p.turn("chest", x=6 * low, z=19 * lead, y=4 * k * hold)
        p.turn("neck", x=-4 * low, z=-9 * lead)
        p.turn("head", x=-7 * low, z=-13 * lead)
        feet(p, {"L": ((0.12 * low, -0.32 * low, 0), 0, 8 * lead), "R": ((-0.12 * low, 0.18 * low, 0), 10 * low, 8 * lead)})
        rise = float(key(t, (0, 0), (0.34, 1), (0.5, 0), (0.72, 0.5), (1, 0)))
        scythe_at(p, t, 88 * k, 21 - 15 * rise, hold, z=1.86 + 0.42 * rise, cut=side)
        sway(p, -3.5 * k * hold, 2 * low)

    def attack(p, t):
        mow(p, t, 1)

    def backhand(p, t):
        mow(p, t, -1)

    def whirl(p, t):
        """The whole harvest: once round himself, the scythe at arm's length, the robe flying."""
        turn = 360 * float(key(t, (0.2, 0), (0.72, 1))) - 34 * float(key(t, (0, 0), (0.2, 1), (0.36, 0))) + 14 * float(key(t, (0.6, 0), (0.74, 1), (1, 0)))
        hold = float(key(t, (0, 0), (0.18, 1), (0.78, 1), (1, 0)))
        low = float(key(t, (0, 0), (0.2, 1), (0.74, 1), (1, 0)))
        Y = rot(z=turn)
        # everything is posed as if he stood still; then all of him turns, with small steps
        p.shift("root", (0, 0, 0))
        p.shift("body", (0, 0, -0.2 * low))
        p.turn("body", x=3 * low)
        p.turn("spine", x=3 * low, z=-9 * low)
        p.turn("chest", x=5 * low, z=-12 * low)
        p.turn("neck", x=-3 * low, z=9 * low)
        p.turn("head", x=-5 * low, z=16 * low)
        u = turn / 45.0 * math.pi
        f = float(key(t, (0.18, 0), (0.28, 1), (0.64, 1), (0.74, 0)))
        feet(p, {"L": ((0.1 * low, -0.1 * low, 0.1 * f * max(math.sin(u), 0)), 0), "R": ((-0.1 * low, 0.1 * low, 0.1 * f * max(-math.sin(u), 0)), 0)})
        scythe_at(p, t, -52, 13, hold, z=1.95, cut=1)
        sway(p, 3 * f, -3 * f)
        p.R["root"] = Y

    def slam(p, t):
        """The scythe over his head and down before him, point first."""
        up = float(key(t, (0, 0), (0.36, 1), (0.42, 1), (0.52, 0), (1, 0)))
        dn = float(key(t, (0.42, 0), (0.515, 1), (0.74, 1), (1, 0)))
        h = float(key(t, (0, 0), (0.22, 1), (0.8, 1), (1, 0)))
        p.shift("body", (0, 0.12 * up - 0.42 * dn, 0.05 * up - 0.52 * dn))
        p.turn("body", x=-6 * up + 14 * dn)
        p.turn("spine", x=-7 * up + 13 * dn, z=-5 * up)
        p.turn("chest", x=-10 * up + 15 * dn, z=-8 * up + 4 * dn)
        p.turn("neck", x=6 * up - 12 * dn)
        p.turn("head", x=8 * up - 20 * dn)
        feet(p, {"L": ((0.06 * dn, -0.5 * dn, 0.16 * math.sin(math.pi * float(ss(0.38, 0.52, t)))), 0), "R": ((-0.05 * dn, 0.22 * dn, 0), 14 * dn)})
        g = key(t, (0, GRIP), (0.2, (-0.95, -0.85, 3.4)), (0.37, (-0.62, -0.42, 4.95)), (0.43, (-0.6, -0.4, 4.98)), (0.475, (-0.45, -1.4, 4.0)), (0.515, (-0.3, -1.55, 2.0)), (0.74, (-0.3, -1.52, 1.98)), (0.87, (-0.8, -1.2, 2.6)), (1, GRIP))
        a = key(t, (0, AXIS), (0.2, (-0.06, 0.1, 1)), (0.37, (-0.02, 0.62, 0.78)), (0.43, (-0.02, 0.68, 0.72)), (0.475, (0.0, -0.72, 0.7)), (0.515, (0.03, -1, 0.0)), (0.74, (0.03, -1, 0.0)), (0.87, (-0.02, -0.5, 0.85)), (1, AXIS))
        b = key(t, (0, BLADE), (0.3, (-0.1, -0.85, 0.5)), (0.43, (0, -0.72, 0.68)), (0.475, (0, -0.7, -0.7)), (0.515, (0, 0, -1)), (0.74, (0, 0, -1)), (0.87, (-0.3, -0.7, -0.4)), (1, BLADE))
        slide = -1.7 * h
        wield(p, g, a, b, slide, (-0.8, 0.35, -0.3))
        leftgrip(p, p.globals()["scythe"][1] + unit(a) * (slide - 0.5), a, float(key(t, (0.08, 0), (0.26, 1), (0.8, 1), (0.97, 0))))
        fingers(p, [o + (0.8 - o) * float(key(t, (0.16, 0), (0.28, 1), (0.78, 1), (0.9, 0))) for o in OPEN])
        sway(p, 0, -4 * up + 5 * dn)

    def roots(p, t):
        """The ploughshare at the scythe's foot goes into the ground, slowly up and then with all his weight."""
        up = float(key(t, (0, 0), (0.3, 1), (0.36, 1), (0.45, 0), (1, 0)))
        dn = float(key(t, (0.36, 0), (0.44, 1), (0.78, 1), (1, 0)))
        push = dn * wave(t * 9) * float(key(t, (0.44, 0), (0.48, 1), (0.74, 0.2), (0.8, 0)))
        p.shift("body", (-0.05 * dn, -0.02 * up - 0.14 * dn, 0.06 * up - 0.4 * dn))
        p.turn("body", x=-3 * up + 9 * dn, y=-2 * dn)
        p.turn("spine", x=-4 * up + 9 * dn, z=-5 * dn)
        p.turn("chest", x=-6 * up + 10 * dn, z=-8 * dn - 4 * up, y=0.5 * push)
        p.turn("neck", x=-3 * up + 5 * dn)
        p.turn("head", x=-6 * up + 6 * dn, z=-6 * dn)
        feet(p, {"L": ((0.1 * dn, -0.12 * dn, 0), 0), "R": ((-0.08 * dn, 0.2 * dn, 0), 8 * dn)})
        g = GRIP + A(0.42, -0.18, 0.75) * up + A(0.42, -0.25, -0.36) * dn
        a = AXIS + A(0.0, 0.05, 0) * up + A(0.02 + 0.004 * push, -0.05, 0) * dn
        wield(p, g, a, BLADE)
        h = float(key(t, (0.08, 0), (0.26, 1), (0.8, 1), (0.98, 0)))
        leftgrip(p, p.globals()["scythe"][1] + unit(a) * 0.62, a, h)
        fingers(p, [o + (0.8 - o) * h for o in OPEN])
        sway(p, 1.2 * push, -3 * up + 4 * dn)

    def roar(p, t):
        """He gathers himself and cries out for what is owed; the light in his breast flares."""
        i = float(key(t, (0, 0), (0.24, 1), (0.36, 0)))
        o = float(key(t, (0.24, 0), (0.4, 1), (0.8, 1), (1, 0)))
        sh = wave(t * 21) * o
        p.shift("body", (0, 0.06 * i - 0.05 * o, -0.22 * i + 0.05 * o))
        p.turn("body", x=6 * i - 4 * o)
        p.turn("spine", x=9 * i - 8 * o)
        p.turn("chest", x=14 * i - 13 * o, y=0.4 * sh)
        p.turn("neck", x=9 * i - 12 * o)
        p.turn("head", x=13 * i - 20 * o + 0.8 * sh, z=0.8 * sh + 5 * o * wave(t * 1.5))
        g = 1 + 0.75 * o + 0.12 * sh
        p.S["glow"] = (g, g, g)
        p.S["trunk"] = (1 + 0.05 * o, 1 + 0.05 * o, 1)
        feet(p)
        wield(p, GRIP + A(-0.25, 0.25, 0.42) * o + A(0.08, -0.05, -0.0) * i, AXIS + A(-0.16, 0.1, 0) * o, BLADE + A(0, 0.3, 0) * o)
        lefthand(p, PALM + A(-0.35, 0.1, 0.1) * i + A(0.72, 0.05, 0.62) * o, rot(z=20 * o - 20 * i, x=-26 * o, y=-16 * o))
        fingers(p, [q * (1 - o) + 0.7 * i for q in OPEN])
        sway(p, 0.6 * sh, -5 * o + 3 * i)

    def summon(p, t):
        """An open hand, low, and slowly upwards: what lies in the field gets up."""
        a = float(key(t, (0, 0), (0.22, 1), (0.34, 1), (0.6, 0), (1, 0)))
        u = float(key(t, (0.3, 0), (0.58, 1), (0.8, 1), (1, 0)))
        p.shift("body", (0, -0.06 * a, -0.2 * a + 0.03 * u))
        p.turn("body", x=5 * a - 2 * u, z=4 * a)
        p.turn("spine", x=8 * a - 4 * u, z=6 * a)
        p.turn("chest", x=10 * a - 7 * u, z=8 * a + 4 * u)
        p.turn("neck", x=5 * a - 5 * u, z=3 * a)
        p.turn("head", x=9 * a - 10 * u, z=6 * a)
        feet(p, {"L": ((0.05 * a, -0.1 * a, 0), 0)})
        stand(p)
        sh = u * wave(t * 13) * 0.012
        lefthand(p, PALM + A(0.12, -0.42, -0.95) * a + A(0.28, -0.4, 1.25 + sh) * u, rot(x=16 * a - 34 * u, z=4 * u, y=-6))
        fingers(p, [c * (1 - a) * (1 - u) + 0.32 * u + (0.0 if a > 0.5 else 0.0) for c in OPEN])
        g = 1 + 0.45 * u
        p.S["glow"] = (g, g, g)
        sway(p, 1.2 * a, 2 * a - 3 * u)

    def stagger(p, t):
        """Beaten back; he sinks on one knee, held up by the scythe alone, and gathers himself."""
        b = float(key(t, (0, 0), (0.12, 1), (0.34, 0.35), (1, 0)))
        d = float(key(t, (0.08, 0), (0.32, 1), (0.66, 1), (1, 0)))
        sob = d * wave(t * 5)
        p.shift("body", (-0.12 * d, 0.3 * b, -0.06 * b - 0.8 * d + 0.012 * sob))
        p.turn("body", x=-9 * b + 9 * d, z=8 * b, y=-4 * d)
        p.turn("spine", x=-7 * b + 13 * d)
        p.turn("chest", x=-10 * b + 17 * d + 1.2 * sob, z=11 * b - 7 * d, y=-5 * d)
        p.turn("neck", x=-9 * b + 14 * d)
        p.turn("head", x=-13 * b + 21 * d + 1.5 * sob, y=9 * d, z=9 * b)
        feet(p, {"L": ((-0.02 * d, -0.04 * d, 0), 0), "R": ((0.02 * d, 0.42 * d, 0.01 * d), 14 * d)})
        wield(p, GRIP + A(0.1, 0.0, -0.1) * d + A(-0.02, 0.06, 0) * b, AXIS + A(0.05, 0.02, 0) * d + A(0, 0.05, 0) * b, BLADE, -0.0 - 0.1 * d)
        lefthand(p, PALM + A(0.2, 0.1, 0.2) * b * (1 - d) + A(-0.5, 0.05, -0.55) * d, rot(x=-25 * b + 34 * d, z=-46 * d, y=-20 * d))
        fingers(p, [o + 0.4 * d for o in OPEN])
        g = 1 - 0.35 * d
        p.S["glow"] = (g, g, g)
        sway(p, -5 * b + 6 * d, -4 * b + 5 * d)

    def phase(p, t):
        """He bends under his burden; then the mill in his back turns once more, a full round, and he stands up under it."""
        a = float(key(t, (0, 0), (0.24, 1), (0.36, 1), (0.52, 0), (1, 0)))
        o = float(key(t, (0.34, 0), (0.54, 1), (0.8, 1), (1, 0)))
        sh = wave(t * 26) * float(key(t, (0.2, 0), (0.34, 1), (0.7, 0.8), (0.84, 0)))
        p.shift("body", (0, 0.02 * a, -0.42 * a + 0.05 * o))
        p.turn("body", x=11 * a - 3 * o)
        p.turn("spine", x=13 * a - 7 * o, y=0.4 * sh)
        p.turn("chest", x=17 * a - 11 * o, y=0.5 * sh)
        p.turn("neck", x=10 * a - 8 * o)
        p.turn("head", x=15 * a - 15 * o + 0.6 * sh)
        feet(p, {"L": ((0.0, -0.05 * a, 0), 0), "R": ((0.0, 0.14 * a, 0), 5 * a)})
        wield(p, GRIP + A(-0.32, 0.2, 0.36) * o, AXIS + A(-0.13, 0.08, 0) * o, BLADE)
        lefthand(p, PALM + A(-0.42, 0.1, 0.42) * a + A(0.75, 0.1, 0.55) * o, rot(z=-34 * a + 20 * o, x=-26 * a - 24 * o, y=-14 * o))
        fingers(p, [q * (1 - o) + 0.65 * a for q in OPEN])
        g = 1 + 0.9 * o - 0.3 * a + 0.1 * sh
        p.S["glow"] = (g, g, g)
        turn = 360 * float(key(t, (0.3, 0), (0.88, 1))) - 9 * float(key(t, (0.12, 0), (0.3, 1), (0.4, 0)))
        ax = unit(sail_point(0, 0, 0, 1) - AXLE)
        p.R["sail"] = rot(x=-6 * o + 4 * a) @ about(ax, math.radians(turn))
        p.T["sail"] = A(0, 0.22, 0.1) * float(key(t, (0.24, 0), (0.42, 1), (0.8, 1), (0.95, 0)))
        for k in SAILS:
            p.turn("sail" + k, y=1.2 * sh)

    def die(p, t):
        """The scythe slips from him, his knees give, the robe sinks into itself and is empty; the sail stays standing in the ground."""
        hit = float(key(t, (0, 0), (0.08, 1), (0.24, 0)))
        kn = float(ss(0.12, 0.4, t))      # down on his knees
        fo = float(ss(0.42, 0.7, t))      # and there is nobody in it any more
        fl = float(ss(0.5, 0.78, t))
        a1, a2 = 4 + 2 * kn + 80 * fo, 2 + 84 * kn - 80 * fo
        c = lambda d: math.cos(math.radians(d))  # noqa: E731
        z = max(1.108 * c(a1) + 0.98 * c(a1 + a2) + 0.26, 1.108 * c(a1) + 0.17)
        z0 = 1.108 * c(4) + 0.98 * c(6) + 0.26
        z = max(z, 0.2)
        p.shift("body", (0.04 * kn, 0.12 * hit - 0.25 * kn - 0.15 * fo, z - z0 - 0.0))
        p.turn("body", x=-5 * hit + 5 * kn - 5 * fo)
        for s, q in (("L", 1), ("R", -1)):
            p.turn("leg%s1" % s, x=a1 - 4 - 5 * kn * (1 - fo), z=q * 5 * fo)
            p.turn("leg%s2" % s, x=a2 - 2)
            p.turn("leg%s3" % s, x=78 * kn)
        p.turn("spine", x=-6 * hit + 8 * kn + 20 * fo, z=5 * kn)
        p.turn("chest", x=-8 * hit + 14 * kn + 22 * fo, z=6 * kn, y=4 * kn)
        p.turn("neck", x=-8 * hit + 14 * kn + 14 * fo)
        p.turn("head", x=-10 * hit + 18 * kn + 8 * fo, y=6 * kn, z=8 * kn)
        # the empty clothes: he sinks through them
        G = p.globals()
        ch = G["chest"][1]
        p.T["spine"] = A(0, -0.06, -0.42) * fo
        p.T["neck"] = A(0, 0.05, -0.38) * fo
        p.S["trunk"] = (1 + 0.2 * fl, 1 - 0.45 * fl, 1 - 0.35 * fl)
        p.S["cowl"] = (1 + 0.15 * fl, 1 - 0.5 * fl, 1 - 0.15 * fl)
        for s in "LR":
            q = 1 - 0.35 * kn - 0.3 * fo
            p.S["leg%s1" % s] = (q, q, q)
        g = max(0.001, float(key(t, (0, 1), (0.1, 1.5), (0.4, 0.9), (0.62, 0.001))))
        p.S["glow"] = (g, g, g)
        e = max(0.001, 1 - float(ss(0.46, 0.6, t)))
        p.S["eyes"] = (e, e, e)
        # chest and head may not go into the ground
        G = p.globals()
        for bone, low in (("chest", 0.3), ("head", 0.3)):
            G = p.globals()
            d = low - G[bone][1][2]
            if d > 0:
                q = "spine" if bone == "chest" else "neck"
                p.T[q] = np.asarray(p.T.get(q, np.zeros(3)), float) + G[r.parent[q]][0].T @ A(0, 0, d)
        # the scythe: let go, falls to his right
        fall = float(key(t, (0.3, 0), (0.56, 1)))
        fall = fall * fall
        bounce = 0.05 * math.sin(math.pi * float(ss(0.56, 0.66, t)))
        ang = math.radians(88.2 * fall)
        foot = A(-1.15 - 0.25 * kn, -0.82, 0.05 + 0.035 * fall + bounce)
        dirn = unit(A(-0.62, -0.78, 0))
        ax = A(0, 0, 1) * math.cos(ang) + dirn * math.sin(ang)
        flat = unit(np.cross(dirn, A(0, 0, 1)))
        bl = unit(BLADE) * (1 - fall) + flat * fall
        o_ = foot + ax * -BUTT
        M = ortho(ax, bl) @ REST.T
        off = float(ss(0.24, 0.36, t))  # the hand slides off it
        Gc = p.globals()["chest"]
        grip = o_ * (1 - off) + (A(-1.0, -0.95, 0.75) * (1 - fo) + A(-1.85, -0.5, 0.25) * fo) * off
        R = M if off < 1e-6 else rot(x=20 * off + 40 * fo * 0, z=18 * off, y=0)
        if 0 < off:
            R = about(A(0, 0, 1), 0) @ R
            mixq = REST @ np.eye(3) @ REST.T
            R = part(M, R @ mixq, off)
        limb(p, "R", grip + R @ (ARMS["R"][2] - GRIP), R, Gc[0] @ A(-0.6, 0.8, -0.3 - 0.2 * fo))
        place(p, "scythe", M, o_)
        lefthand(p, PALM * (1 - kn) + (A(0.75, -0.95, 0.95) * (1 - fo) + A(2.1, -0.4, 0.2) * fo) * kn + A(0.15, 0, 0.3) * hit, rot(x=-20 * hit + 24 * kn * (1 - fo), z=-12 * kn, y=-14 * kn), (0.6, 0.8, -0.3 - 0.2 * fo))
        fingers(p, [q * (1 - fo) + 0.42 * fo + 0.2 * kn * (1 - fo) for q in OPEN])
        # the crown rolls off
        off = float(ss(0.5, 0.74, t))
        if off > 0:
            H, h = p.globals()["head"]
            rel = r.head["crown"] - r.head["head"]
            at = h + H @ rel
            hop = 0.16 * math.sin(math.pi * off)
            goal = A(0.95, -2.2, 0.42)
            place(p, "crown", part(H, rot(z=60) @ rot(x=64, y=10), off), at * (1 - off) + goal * off + A(0, 0, hop))
        # the sail lets go of him, slides down and stands
        S_ = float(ss(0.46, 0.66, t))
        S_ = S_ * S_
        if S_ > 0:
            G = p.globals()["chest"]
            at = G[1] + G[0] @ (r.head["sail"] - r.head["chest"])
            end = A(0.0, 0.95, 2.33)
            thud = math.exp(-max(t - 0.66, 0) * 26) * math.sin(max(t - 0.66, 0) * 70) if t > 0.66 else 0
            place(p, "sail", part(G[0], rot(x=5 + 3 * thud, y=-3.5 + 2.5 * thud, z=5), S_), at * (1 - S_) + end * S_)
        else:
            sway(p, 4 * hit, -4 * hit)

    def die_spread(t):
        return 1.0 + 0.28 * float(ss(0.42, 0.8, t))

    LEN = {"idle": 8.0, "walk": STRIDE["walk"][2], "run": STRIDE["run"][2], "hurt": 0.7, "attack": 2.0, "backhand": 1.9, "whirl": 2.6, "slam": 2.3, "roots": 2.5, "roar": 2.8, "summon": 2.8, "stagger": 2.6, "phase": 4.2, "die": 4.6}
    FN = {"idle": idle, "walk": walk, "run": run, "hurt": hurt, "attack": attack, "backhand": backhand, "whirl": whirl, "slam": slam, "roots": roots, "roar": roar, "summon": summon, "stagger": stagger, "phase": phase, "die": die}
    r.speed = {k: STRIDE[k][0] / STRIDE[k][1] / STRIDE[k][2] for k in STRIDE}
    out = {}
    for n in (r.only if getattr(r, "only", None) else FN):
        def moved(name=n, box=[]):  # noqa: B006
            count = max(2, round(LEN[name] * K.FPS)) + 1
            return cloth.swing(count, LEN[name], FN[name], name in ("idle", "walk", "run"), {"walk": 0.8, "run": 3.0}.get(name, 0.0), die_spread if name == "die" else None)
        out[n] = (LEN[n], player(moved))
    return out


HITS = {"attack": 0.5, "backhand": 0.5, "whirl": 0.45, "slam": 0.515, "roots": 0.44, "roar": 0.4, "summon": 0.58, "phase": 0.54}


def player(make):
    """A clip whose frames are all worked out at once, handed out one by one."""
    box = []

    def fn(p, t):
        if not box:
            box.append(make())
        q = box[0][int(round(t * (len(box[0]) - 1)))]
        p.R, p.T, p.S = dict(q.R), dict(q.T), dict(q.S)
    return fn


def part(M, N, f):
    """Between two turns."""
    D = M.T @ N
    c = max(-1.0, min(1.0, (np.trace(D) - 1) / 2))
    a = math.acos(c)
    v = A(D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1])
    return M if a < 1e-5 or np.linalg.norm(v) < 1e-9 else M @ about(unit(v), a * f)


# ---------------------------------------------------------------- into the file

def parts_of(path):
    """_PART of every primitive."""
    g = json.load(open(path))
    data = open(os.path.join(os.path.dirname(path), g["buffers"][0]["uri"]), "rb").read()
    out = []
    for p in g["meshes"][0]["primitives"]:
        a = g["accessors"][p["attributes"]["_PART"]]
        v = g["bufferViews"][a["bufferView"]]
        out.append(np.round(np.frombuffer(data, np.float32, a["count"], v.get("byteOffset", 0) + a.get("byteOffset", 0))).astype(int))
    return out


def make(folder=K.OUT):
    r = skeleton()
    r.parts = parts_of(os.path.join(folder, CID + ".gltf"))
    return r


def rig(folder=K.OUT):
    K.CREATURES[CID] = (lambda: make(folder), clips)
    common, K.skin = K.skin, lambda r, prims, soft: [None] * len(prims)  # the weights are all our own
    try:
        K.rig(CID, folder)
    finally:
        K.skin = common


def check(folder=K.OUT, names=None, frames=13):
    """Per clip: what goes under the ground, whether scythe and crown keep their shape, whether the standing foot slides."""
    _, prims = K.read(os.path.join(folder, CID + ".gltf"))
    r = make(folder)
    r.only = names
    W = own(r, prims, [None] * len(prims))
    P, W, part_ = np.concatenate([p[1] for p in prims]), np.concatenate(W), np.concatenate(r.parts)
    back = {v: k for k, v in PART.items()}
    g = np.random.default_rng(1)
    stiff = {k: g.choice(np.nonzero(part_ == PART[k])[0], 60) for k in ("scythe", "crown", "sail")}
    span = lambda Q, i: np.linalg.norm(Q[i][:, None] - Q[i][None], axis=2)  # noqa: E731
    for n, (L, fn) in clips(r).items():
        c = round(L * K.FPS)
        worst, bad, feet_ = {}, 0.0, []
        for f in sorted(set(int(round(x * c)) for x in np.linspace(0, 1, frames))):
            p = K.Pose(r)
            fn(p, f / c)
            G = p.globals()
            Q = sum(W[:, i, None] * ((P - r.head[b]) @ G[b][0].T + G[b][1]) for i, b in enumerate(r.names))
            for k in np.unique(part_[Q[:, 2] < -0.05]):
                z = float(Q[part_ == k, 2].min())
                if z < worst.get(back[k], (0, 0))[0]:
                    worst[back[k]] = (round(z, 2), round(f / c, 2), int((Q[part_ == k, 2] < -0.05).sum()))
            for i in stiff.values():
                bad = max(bad, np.abs(span(Q, i) - span(P, i)).max())
            if n in ("walk", "run"):
                feet_.append((round(f / c, 2), [G["leg%s3" % s][1].round(2).tolist()[1:] for s in "LR"]))
        print("%-9s %.2f s  blow %s  under the ground %s  rigid to %.4f m" % (n, L, "%.2f s" % (HITS[n] * L) if n in HITS else "-", worst, bad), flush=True)
        for q in feet_:
            print("      ", q)


K.CREATURES[CID] = (make, clips)

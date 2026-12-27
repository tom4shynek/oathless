"""Bones, weights and movements of the Gloamfields' beasts (gloam_beasts.py), on top of creatures_rig.py. No bpy here: rig and clips alone take seconds:
  $(ls /Applications/Blender.app/Contents/Resources/*/python/bin/python3* | head -1) tools/blender/gloam_beasts_rig.py [only=black_goat] [check]
check: measures the finished file: lowest point of every clip, how far standing feet slide, whether held things keep their shape.
Clips as the forest counterparts: deer, hare, sheep, fox idle walk run hurt die graze (the fox hunts mice); hog, goat + attack; hound, black dog attack howl; bull attack;
raven idle graze walk run take_off fly glide land attack hurt die."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import creatures_rig as K  # noqa: E402
import plains_monsters_rig as PR  # noqa: E402
from creatures_rig import A, key, rot, wave  # noqa: E402
from plains_monsters_rig import among, give, partly, pieces, plumb  # noqa: E402

LOCKS = ("fur", "leaf")

# ---------------------------------------------------------------- the beasts' joints (left side; stagger as in the models)

DEER_K, HARE_K, SHEEP_K, SHUCK_K, FOX_K = 0.9, 1.42, 0.95, 1.5, 0.6
DEER = {"mid": (0, 0.1, 1.02), "front": (0, -0.3, 1.0), "back": (0, 0.46, 1.04), "neck": [(0, -0.4, 1.13), (0, -0.71, 1.56)], "nose": (0, -0.97, 1.44),
        "tail": [(0, 0.58, 1.13), (0, 0.67, 1.0), (0, 0.69, 0.86)], "fore": [(0.085, -0.34, 0.9), (0.085, -0.325, 0.69), (0.085, -0.335, 0.49), (0.085, -0.37, 0.04)],
        "hind": [(0.085, 0.42, 0.92), (0.092, 0.345, 0.75), (0.085, 0.545, 0.53), (0.085, 0.48, 0.04)], "stagger": {"fore": -0.055, "hind": 0.065},
        "r_body": 0.14, "r_neck": 0.08, "r_head": 0.065, "r_tail": 0.025, "r_leg": (0.06, 0.035, 0.024), "wag": 16, "held": [("head", (0, -0.62, 1.66), (0, -0.35, 2.4), 0.52)],
        "moves": {"walk": 0.46, "walk_t": 1.15, "run": 1.05, "run_t": 0.56, "lift": 0.11, "curl": 30, "run_neck": 14, "flex": 9, "pitch": 8, "hop": 0.07, "graze": (10, 78, -14),
                  "lie": {"roll": 80, "neck": (-13, 16, -9), "head": (-42, 82, 14)}}}
HARE = {"mid": (0, 0.02, 0.18), "front": (0, -0.1, 0.175), "back": (0, 0.13, 0.17), "neck": [(0, -0.115, 0.205), (0, -0.18, 0.29)], "nose": (0, -0.285, 0.275),
        "tail": [(0, 0.205, 0.165), (0, 0.25, 0.185)], "fore": [(0.03, -0.1, 0.155), (0.031, -0.085, 0.105), (0.029, -0.1, 0.055), (0.029, -0.115, 0.011)],
        "hind": [(0.042, 0.125, 0.155), (0.052, 0.04, 0.105), (0.05, 0.145, 0.05), (0.05, 0.035, 0.012)], "stagger": {"fore": 0.02, "hind": -0.012},
        "r_body": 0.06, "r_neck": 0.034, "r_head": 0.04, "r_tail": 0.02, "r_leg": (0.028, 0.016, 0.012), "wag": 14,
        "moves": {"walk": 0.14, "walk_t": 0.6, "run": 0.38, "run_t": 0.34, "lift": 0.05, "curl": 34, "run_neck": 8, "flex": 22, "pitch": 12, "hop": 0.07, "graze": (14, 52, 2)}}
SHEEP = {"mid": (0, 0.06, 0.62), "front": (0, -0.26, 0.62), "back": (0, 0.38, 0.62), "neck": [(0, -0.38, 0.74), (0, -0.62, 0.9)], "nose": (0, -0.9, 0.72),
         "tail": [(0, 0.58, 0.66), (0, 0.67, 0.5)], "fore": [(0.115, -0.28, 0.49), (0.115, -0.265, 0.37), (0.115, -0.28, 0.215), (0.115, -0.305, 0.035)],
         "hind": [(0.115, 0.34, 0.52), (0.12, 0.28, 0.39), (0.115, 0.43, 0.26), (0.115, 0.385, 0.035)], "stagger": {"fore": -0.045, "hind": 0.045},
         "r_body": 0.2, "r_neck": 0.1, "r_head": 0.075, "r_tail": 0.05, "r_leg": (0.06, 0.035, 0.026), "wag": 16, "fleece": True,
         "chains": {"rope": ("neck", [(-0.07, -0.55, 0.69), (-0.085, -0.56, 0.54), (-0.08, -0.565, 0.36)], 0.05, 0.03)},
         "moves": {"walk": 0.3, "walk_t": 1.0, "run": 0.5, "run_t": 0.46, "lift": 0.07, "curl": 26, "run_neck": 8, "flex": 5, "pitch": 7, "hop": 0.05, "graze": (4, 62, -22),
                   "lie": {"roll": 62, "neck": (24, -8, 0), "head": (10, -14, 0)}}}
HOG = {"mid": (0, 0.1, 0.62), "front": (0, -0.34, 0.62), "back": (0, 0.52, 0.62), "neck": [(0, -0.48, 0.68), (0, -0.8, 0.62)], "nose": (0, -1.2, 0.42),
       "tail": [(0, 0.79, 0.74), (0.02, 0.9, 0.62), (0.03, 0.92, 0.48)], "fore": [(0.155, -0.38, 0.46), (0.155, -0.35, 0.32), (0.155, -0.38, 0.185), (0.155, -0.395, 0.04)],
       "hind": [(0.155, 0.5, 0.5), (0.16, 0.42, 0.35), (0.155, 0.57, 0.23), (0.155, 0.53, 0.04)], "stagger": {"fore": -0.06, "hind": 0.06},
       "r_body": 0.27, "r_neck": 0.2, "r_head": 0.13, "r_tail": 0.02, "r_leg": (0.09, 0.055, 0.042), "wag": 20,
       "moves": {"walk": 0.32, "walk_t": 0.9, "run": 0.6, "run_t": 0.46, "lift": 0.075, "curl": 40, "attack": "gore", "run_neck": 6, "flex": 6, "graze": (4, 20, 8), "root": True}}
GOAT = {"mid": (0, 0.08, 0.74), "front": (0, -0.28, 0.74), "back": (0, 0.42, 0.77), "neck": [(0, -0.36, 0.84), (0, -0.62, 1.14)], "nose": (0, -0.87, 0.98),
        "tail": [(0, 0.52, 0.9), (0, 0.62, 0.95)], "fore": [(0.095, -0.31, 0.64), (0.095, -0.29, 0.48), (0.095, -0.31, 0.3), (0.095, -0.335, 0.035)],
        "hind": [(0.095, 0.38, 0.68), (0.102, 0.31, 0.51), (0.095, 0.475, 0.355), (0.095, 0.43, 0.035)], "stagger": {"fore": -0.05, "hind": 0.055},
        "r_body": 0.17, "r_neck": 0.085, "r_head": 0.07, "r_tail": 0.03, "r_leg": (0.06, 0.035, 0.025), "wag": 22, "held": [("head", (0, -0.6, 1.3), (0, -0.1, 1.62), 0.42)],
        "moves": {"walk": 0.38, "walk_t": 1.0, "run": 0.76, "run_t": 0.5, "lift": 0.09, "curl": 30, "attack": "butt", "run_neck": 12, "flex": 8, "hop": 0.05, "graze": (8, 74, -20),
                  "lie": {"roll": 80, "neck": (3, 35, 13), "head": (-18, 49, 22)}}}
HOUND = {"mid": (0, 0.14, 0.81), "front": (0, -0.33, 0.78), "back": (0, 0.46, 0.81), "neck": [(0, -0.41, 0.88), (0, -0.76, 1.0)], "nose": (0, -1.1, 0.92),
         "tail": [(0, 0.55, 0.83), (0.0, 0.68, 0.6), (0.01, 0.79, 0.34)], "fore": [(0.09, -0.35, 0.67), (0.09, -0.3, 0.49), (0.09, -0.34, 0.25), (0.09, -0.38, 0.05)],
         "hind": [(0.09, 0.41, 0.72), (0.1, 0.32, 0.52), (0.09, 0.56, 0.3), (0.09, 0.48, 0.05)], "stagger": {"fore": -0.095, "hind": 0.085},
         "r_body": 0.13, "r_neck": 0.085, "r_head": 0.07, "r_tail": 0.03, "r_leg": (0.055, 0.036, 0.03), "wag": 12, "held": [("neck", (-0.14, -0.62, 0.78), (0.14, -0.62, 0.78), 0.09)],
         "moves": {"walk": 0.46, "walk_t": 1.0, "run": 0.92, "run_t": 0.5, "lift": 0.09, "curl": 26, "attack": "bite", "howl": True, "stream": 30, "run_neck": 8, "walk_neck": 6, "flex": 13}}
SHUCK = {"mid": (0, 0.14, 0.81), "front": (0, -0.36, 0.79), "back": (0, 0.5, 0.81), "neck": [(0, -0.44, 0.9), (0, -0.82, 0.97)], "nose": (0, -1.2, 0.86),
         "tail": [(0, 0.58, 0.86), (0.0, 0.76, 0.7), (0.02, 0.85, 0.36)], "fore": [(0.125, -0.38, 0.66), (0.125, -0.34, 0.48), (0.125, -0.38, 0.25), (0.125, -0.42, 0.05)],
         "hind": [(0.12, 0.43, 0.7), (0.13, 0.34, 0.51), (0.12, 0.56, 0.3), (0.12, 0.49, 0.05)], "stagger": {"fore": -0.09, "hind": 0.085},
         "r_body": 0.2, "r_neck": 0.15, "r_head": 0.12, "r_tail": 0.05, "r_leg": (0.085, 0.055, 0.047), "wag": 10,
         "chains": {"chain": ("neck", [(-0.1, -0.68, 0.74), (-0.24, -0.58, 0.4), (-0.32, -0.4, 0.014), (-0.36, 0.14, 0.014), (-0.3, 0.72, 0.014)], 0.05, 0)},
         "moves": {"walk": 0.44, "walk_t": 1.15, "run": 0.84, "run_t": 0.58, "lift": 0.09, "curl": 26, "attack": "bite", "howl": True, "stream": 24, "run_neck": 6, "walk_neck": 5, "flex": 10}}
BULL = {"mid": (0, 0.15, 1.08), "front": (0, -0.5, 1.14), "back": (0, 0.78, 1.1), "neck": [(0, -0.76, 1.28), (0, -1.2, 1.26)], "nose": (0, -1.62, 0.84),
        "tail": [(0, 1.1, 1.3), (0.01, 1.2, 1.0), (0.02, 1.2, 0.56)], "fore": [(0.23, -0.52, 0.88), (0.23, -0.49, 0.6), (0.23, -0.53, 0.32), (0.23, -0.555, 0.05)],
        "hind": [(0.215, 0.76, 0.96), (0.23, 0.65, 0.68), (0.215, 0.87, 0.48), (0.215, 0.79, 0.05)], "stagger": {"fore": -0.105, "hind": 0.1},
        "r_body": 0.36, "r_neck": 0.27, "r_head": 0.16, "r_tail": 0.03, "r_leg": (0.15, 0.085, 0.065), "wag": 14, "held": [("head", (-1.0, -1.35, 1.72), (1.0, -1.35, 1.72), 0.5)],
        "moves": {"walk": 0.58, "walk_t": 1.4, "run": 1.08, "run_t": 0.6, "lift": 0.11, "curl": 26, "attack": "charge", "run_neck": 10, "flex": 6, "pitch": 6,
                  "lie": {"roll": 76, "neck": (10, -30, 0), "head": (6, -14, 0)}}}
FOX = {"mid": (0, 0.14, 0.81), "front": (0, -0.33, 0.79), "back": (0, 0.46, 0.82), "neck": [(0, -0.42, 0.88), (0, -0.72, 1.06)], "nose": (0, -1.06, 0.97),
       "tail": [(0, 0.55, 0.86), (0, 0.86, 0.78), (0, 1.22, 0.78), (0, 1.62, 0.92)], "fore": [(0.085, -0.35, 0.67), (0.085, -0.31, 0.49), (0.085, -0.35, 0.25), (0.085, -0.39, 0.045)],
       "hind": [(0.085, 0.41, 0.72), (0.095, 0.32, 0.52), (0.085, 0.55, 0.3), (0.085, 0.48, 0.045)], "stagger": {"fore": -0.09, "hind": 0.08},
       "r_body": 0.13, "r_neck": 0.085, "r_head": 0.075, "r_tail": 0.07, "r_leg": (0.055, 0.034, 0.029), "wag": 9,
       "moves": {"walk": 0.44, "walk_t": 0.85, "run": 0.95, "run_t": 0.46, "lift": 0.09, "curl": 28, "stream": -9, "limp": -14, "run_neck": 6, "walk_neck": 4, "flex": 14, "pounce": True, "hop": 0.05}}


def low(P):
    """The fox is modelled on a dog's legs and then lowered."""
    P = np.array(P, float)
    P[..., 2] = np.where(P[..., 2] < 0.6, P[..., 2] * 0.645, P[..., 2] - 0.213)
    return P


def lowered(c):
    put = lambda v: tuple(low(v)) if isinstance(v, tuple) else [tuple(low(p)) for p in v]  # noqa: E731
    return {k: put(v) if k in ("mid", "front", "back", "neck", "nose", "tail", "fore", "hind") else v for k, v in c.items()}


def legs(c, part):
    """[(side, the four points)] as the model must have them."""
    return [(sx, [A(sx * p[0], p[1] + c["stagger"][part] * sx * f, p[2]) for p, f in zip(c[part], (0, 0.35, 1, 1))]) for sx in (1, -1)]


# ---------------------------------------------------------------- bones and weights

_skin = K.skin


def skin(rig, prims, soft=0.03):
    """creatures_rig.skin() counts five points to a lock; long strands have more, so their number is made up to a multiple of five."""
    full = [(n, np.concatenate([P, np.repeat(P[-1:], -len(P) % 5, 0)]) if n in LOCKS else P, F) for n, P, F in prims]
    return [w[:len(p[1])] for w, p in zip(_skin(rig, full, soft), prims)]


K.skin = skin


def beast(c, k=1.0):
    r = K.quadruped(c, k)
    r.tails, parent = ["tail"], "tail"
    for i in range(2, len(c["tail"])):
        r.bone("tail%d" % i, parent, c["tail"][i - 1], c["tail"][i], c["r_tail"])
        parent = "tail%d" % i
        r.tails.append(parent)
    r.chained = {}
    for n, (parent, pts, reach, soft) in c.get("chains", {}).items():
        names = ["%s%d" % (n, i + 1) for i in range(len(pts) - 1)]
        r.chain(parent, names, pts, [0.0] * len(names))
        r.no_skin |= set(names)
        r.chained[n] = (names, reach * k, soft * k)
        for b in names:
            r.hold(b, (0, 0, -99), (0, 0, -98), 0.0)  # only so that the ground is not looked for with it
    if len(r.tails) > 2:
        r.hold(r.tails[-1], (0, 0, -99), (0, 0, -98), 0.0)
    for h in c.get("held", ()):
        r.hold(*h)
    r.own = own
    return r


def own(r, prims, W):
    """The baked body first (fleece, chain, rope), then every lock, strand and leaf goes with the skin its root stands on."""
    i0 = next(i for i, p in enumerate(prims) if p[0].startswith("cr_"))
    name, P, F = prims[i0]
    at, mid, lo, hi = pieces(name, P, F)
    size = (hi - lo).max(1)
    if r.c.get("fleece"):
        wool = (size > 0.6 * r.k) & (lo[:, 2] > 0.2 * r.k)
        W[i0][wool] = among(r, P, ["hips", "chest", "neck"], 0.07)[wool]
    if r.c is BULL:  # the brambles over the back go with the back, not with the harrow on the horns
        back = (lo[:, 2] > 0.95 * r.k) & (((size > 0.3 * r.k) & (hi[:, 1] > -0.6 * r.k)) | ((size <= 0.3 * r.k) & (mid[:, 1] > -0.76 * r.k)))
        W[i0][back] = among(r, P, ["hips", "chest", "neck"], 0.12)[back]
    for names, reach, soft in r.chained.values():
        D = np.stack([K.seg_dist(mid, r.head[b], r.tail[b]) for b in names], 1)
        on = (D.min(1) < reach) & (size < 0.42 * r.k)
        if soft:
            W[i0][on] = among(r, P, names, soft / r.k)[on]
        else:
            for j, b in enumerate(names):
                give(r, W[i0], on & (D.argmin(1) == j), b)
    Q, QW = P, W[i0]
    tl = [r.names.index(n) for n in r.tails]
    for i, (name, P, F) in enumerate(prims):
        if i == i0:
            continue
        _, lab, _ = K.islands(P, F)
        order = np.argsort(lab, kind="stable")
        first = np.unique(lab[order], return_index=True)[1]
        second = np.minimum(first + 1, len(order) - 1)
        root = (P[order[first]] + P[order[second]]) / 2
        near = np.concatenate([((Q[None] - c[:, None]) ** 2).sum(2).argmin(1) for c in np.array_split(root, max(1, len(root) // 200))])
        W[i] = QW[near][np.searchsorted(np.unique(lab), lab)]
        if len(tl) > 1:
            on = W[i][:, tl].sum(1) > 0.5
            W[i][on] = among(r, P, r.tails, 0.05)[on]
    body = [(p[1], w) for p, w in zip(prims, W) if p[0] not in LOCKS]
    P, w = np.concatenate([b[0] for b in body])[::7], np.concatenate([b[1] for b in body])[::7]
    free = np.ones(len(P), bool)
    for bone, *_ in r.held:
        free &= w[:, r.names.index(bone)] < 0.99
    r.ground = (P[free], w[free])
    return W


RAISE = {"stray_sheep": 0.066, "black_goat": 0.072, "gaunt_hound": 0.01, "black_shuck": 0.054, "bramble_bull": 0.02}  # m, so that no point of the dead lies deeper than 10 cm


def raised(t):
    return float(key(t, (0.35, 0), (0.75, 1)))


def drop(p, late):
    """What creatures_rig.rig() will add to a dying pose so that it lies on the ground."""
    P, w = p.rig.ground
    G = p.globals()
    z = sum(w[:, i] * ((P - p.rig.head[n]) @ G[n][0].T + G[n][1])[:, 2] for i, n in enumerate(p.rig.names))
    low = np.percentile(z, 1.5)
    return -low if late else max(0.0, -low)


# ---------------------------------------------------------------- clips

def clips_of(r):
    c, m, wag = r.c, r.c["moves"], r.c["wag"]
    clips = K.quad_clips(r)
    n01 = lambda t, *k: float(key(t, *k))  # noqa: E731

    if m.get("attack") == "charge":
        def charge(p, t):
            """Head down between the forelegs, two heavy steps, and up with the horns."""
            p.shift("body", (0, n01(t, (0, 0), (0.3, 0.22), (0.5, -0.55), (0.68, -0.4), (1, 0)), n01(t, (0, 0), (0.3, -0.12), (0.52, 0.05), (1, 0))))
            p.turn("body", x=n01(t, (0, 0), (0.32, 7), (0.54, -8), (1, 0)))
            p.turn("neck", *key(t, (0, (0, 0, 0)), (0.32, (26, 0, -6)), (0.46, (18, 0, 0)), (0.56, (-20, 0, 12)), (0.72, (-8, 0, 3)), (1, (0, 0, 0))))
            p.turn("head", *key(t, (0, (0, 0, 0)), (0.32, (24, 0, 0)), (0.46, (22, 0, 0)), (0.56, (-18, 14, 0)), (1, (0, 0, 0))))
            f = n01(t, (0.24, 0), (0.46, -0.46), (0.7, -0.38), (1, 0))
            up = n01(t, (0.24, 0), (0.35, 0.16), (0.46, 0)) + n01(t, (0.72, 0), (0.86, 0.07), (1, 0))
            paw = n01(t, (0.02, 0), (0.1, 0.12), (0.18, 0.0), (0.24, 0))  # scrapes the ground first
            K.stand(p, {"foreL": ((0, f, up), 160 * up), "foreR": ((0, f * 0.75 + paw * 1.3, up + paw), 160 * (up + paw)), "hindL": ((0, f * 0.45, 0), 0), "hindR": ((0, f * 0.55, 0), 0)})
        clips["attack"] = (1.15, charge)
    if m.get("attack") == "butt":
        def butt(p, t):
            """Rises on its hind legs, tucks the chin and comes down with the horns."""
            up = n01(t, (0, 0), (0.32, 1), (0.42, 0.7), (0.52, 0), (1, 0))
            hit = n01(t, (0.3, 0), (0.5, 1), (0.62, 0.85), (1, 0))
            p.shift("body", (0, 0.05 * up - 0.3 * hit, 0.17 * up - 0.05 * hit))
            p.turn("body", x=-30 * up + 6 * hit)
            p.turn("neck", x=20 * up + 34 * hit, z=10 * up)
            p.turn("head", x=22 * up + 34 * hit, y=-8 * up)
            p.turn("tail", x=-26 * max(up, hit))
            lift = n01(t, (0.02, 0), (0.3, 0.42), (0.42, 0.34), (0.5, 0)) + n01(t, (0.68, 0), (0.82, 0.07), (0.96, 0))
            back = n01(t, (0.62, 0), (0.78, 0.06), (0.94, 0))
            K.stand(p, {"foreL": ((0, -0.05 * up - 0.28 * hit, lift), 150 * lift), "foreR": ((0, 0.03 * up - 0.24 * hit, lift * 0.86), 170 * lift),
                        "hindL": ((0, -0.12 * hit, back), 0), "hindR": ((0, -0.16 * hit, back * 0.6), 0)})
        clips["attack"] = (0.95, butt)
    if m.get("root"):
        def rooting(p, t):
            """The snout shoves through the soil, up comes a clod, chewing."""
            d = n01(t, (0, 0), (0.14, 1), (0.86, 1), (1, 0))
            a, b, q = m["graze"]
            push = max(0.0, wave(t * 5)) * d
            p.shift("body", (0, -0.05 * push, -0.02 * d))
            p.turn("chest", x=a * d)
            p.turn("neck", x=(b - 7 * push) * d, z=9 * d * wave(t * 2))
            p.turn("head", x=(q - 12 * push + 2 * wave(t * 15)) * d, z=5 * d * wave(t * 2, 0.1))
            p.turn("tail", z=wag * wave(t * 6))
            K.stand(p)
        clips["graze"] = (3.8, rooting)
    if m.get("pounce"):
        def mousing(p, t):
            """Stands and listens into the grass, crouches, springs and comes down on its forepaws, nose first."""
            hear = n01(t, (0, 0), (0.1, 1), (0.42, 1), (0.5, 0))
            low = n01(t, (0.36, 0), (0.5, 1), (0.56, 0))
            air = max(0.0, math.sin(math.pi * min(max((t - 0.55) / 0.15, 0), 1)))
            dig = n01(t, (0.63, 0), (0.7, 1), (0.86, 1), (0.95, 0))
            y = n01(t, (0.36, 0), (0.5, 0.08), (0.55, 0.05), (0.7, -0.42), (0.86, -0.42), (0.98, 0))
            p.shift("body", (0, y, -0.12 * low + 0.5 * air - 0.05 * dig))
            p.turn("body", x=n01(t, (0.5, 0), (0.58, -24), (0.67, 24), (0.72, 7), (0.86, 7), (0.95, 0)))
            p.turn("chest", x=7 * dig)
            p.turn("neck", x=16 * hear + 26 * low + 44 * dig + 10 * air, z=9 * hear * wave(t * 4))
            p.turn("head", x=18 * hear - 4 * low + 6 * dig + 5 * dig * wave(t * 22), y=24 * hear * wave(t * 3.2), z=6 * hear * wave(t * 4, 0.1))
            p.turn("tail", x=-16 * low + 26 * air - 12 * dig, z=14 * wave(t * 5) * low)
            back = lambda a, b: math.sin(math.pi * min(max((t - a) / (b - a), 0), 1))  # noqa: E731
            foot = lambda a, b, dy: ((0, n01(t, (0.55, 0), (0.68, -0.42), (a, -0.42), (b, 0)) + dy * air, 0.46 * air + 0.07 * back(a, b)), 40 * air + 20 * back(a, b))  # noqa: E731
            K.stand(p, {"foreL": foot(0.86, 0.93, -0.12), "foreR": foot(0.9, 0.97, -0.08), "hindL": foot(0.88, 0.95, 0.14), "hindR": foot(0.92, 0.99, 0.1)})
        clips["graze"] = (4.6, mousing)
    if "lie" in m:  # horns, antlers and a great fleece do not let it lie flat
        T0, fall = clips["die"]
        end = m["lie"]

        def lie(p, t):
            fall(p, t)
            p.turn("root", x=n01(t, (0, 0), (0.25, 5), (0.6, 0)), y=n01(t, (0, 0), (0.18, -6), (0.62, end["roll"]), (0.72, end["roll"] - 4), (0.82, end["roll"])))
            q = n01(t, (0.2, 0), (0.7, 1))
            for b in ("neck", "head"):
                x, y, z = end[b]
                first = key(t, (0, (0, 0, 0)), (0.22, (-14, 0, 6)), (0.6, (0, 0, 0)))
                p.R[b] = rot(*first) @ partly(rot(x, y, z), q)
            for leg in r.feet:  # the legs lie level, whatever the back leans against
                p.R[leg + "1"] = rot(0, (90 - end["roll"]) * 1.1 * q, 0) @ p.R.get(leg + "1", np.eye(3))
        clips["die"] = (T0 * (1.2 if r.k * c["mid"][2] > 1 else 1.0), lie)

    for n, (T, fn) in list(clips.items()):
        def whole(p, t, fn=fn, n=n, T=T):
            fn(p, t)
            f = wave(t, 0.1)
            if len(r.tails) > 1 and not (n == "graze" and m.get("pounce")):  # a hanging tail streams out behind instead of swinging under the belly
                base = {"run": m.get("stream", 40) + (14 if m.get("stream", 40) > 0 else 4) * f, "walk": min(8, m.get("stream", 40)), "attack": n01(t, (0, 0), (0.4, 50), (1, 0)), "hurt": n01(t, (0, 0), (0.3, 25), (1, 0)), "die": n01(t, (0, 0), (0.6, 14))}.get(n, 0)
                q = {"idle": wave(t * 2, 0.02), "walk": wave(t, 0.12), "run": 0.5 * wave(t, 0.2), "graze": wave(t * 3, -0.2), "howl": 0.4 * wave(t * 2)}.get(n, 0.0)
                p.turn("tail", z=wag * 0.8 * q + (m.get("limp", -40) * n01(t, (0, 0), (0.7, 1)) if n == "die" else 0), x=base)
            for i, b in enumerate(r.tails[1:]):
                lag = -0.13 * (i + 1)
                cyc = {"idle": 2, "walk": 1, "run": 1, "graze": 3, "howl": 2}.get(n, 0)
                p.turn(b, z=wag * (1.1 + 0.35 * i) * wave(t * cyc, lag) if cyc else 0, x=(7 * wave(t * cyc, lag + 0.2) if n == "run" else 3 * wave(t * cyc, lag + 0.3)) if cyc else 0)
            if "rope" in r.chained:
                sway = {"walk": 13 * wave(t * 2, 0.1), "run": 26 + 12 * wave(t, 0.1), "idle": 2 * wave(t * 2)}.get(n, n01(t, (0, 0), (0.3, 16), (0.6, -8), (1, 0)))
                limp = 1 - n01(t, (0.3, 0), (0.6, 1)) if n == "die" else 1
                plumb(p, "rope1", limp, sway * 0.6, 4 * wave(t * 2, 0.3))
                p.turn("rope2", x=sway * 0.6)
            if "chain" in r.chained:
                late = t > 0.45
                g = drop(p, late) + (RAISE["black_shuck"] * raised(t) if c is SHUCK else 0.0) if n == "die" else 0.0
                at = r.head["chain3"] + A(0, 0, -g)
                if n == "die":
                    at = at + A(0.62, -0.05, 0) * r.k * n01(t, (0.1, 0), (0.6, 1))
                slide = {"walk": 0.035 * wave(t * 2, 0.2), "run": 0.2 + 0.07 * wave(t, 0.3)}.get(n, 0.0) * r.k
                hop = {"run": 0.03 * max(0.0, wave(t, 0.55))}.get(n, 0.0) * r.k
                p.reach("chain1", "chain2", "chain3", at + A(0, slide, hop), rot(z={"walk": 5 * wave(t), "run": 7 * wave(t, 0.1)}.get(n, 0.0)))
                p.turn("chain4", z={"walk": 9 * wave(t, -0.18), "run": 16 * wave(t, -0.15)}.get(n, 0.0))
        clips[n] = (T, whole)
    return clips


# ---------------------------------------------------------------- the raven

RAVEN_Z = 0.27  # modelled level on straight legs, this high, both pairs of wings on it
RAVEN_WING = [(0.06, -0.1, RAVEN_Z + 0.045), (0.22, -0.035, RAVEN_Z + 0.07), (0.4, -0.13, RAVEN_Z + 0.075), (0.52, -0.075, RAVEN_Z + 0.07)]
RAVEN_LEG = [(0.045, 0.03, RAVEN_Z - 0.05), (0.048, 0.075, 0.12), (0.05, 0.035, 0.016)]
RAVEN_NECK = [(0, -0.14, RAVEN_Z + 0.03), (0, -0.225, RAVEN_Z + 0.09)]


def raven():
    r = K.Rig(1.0)
    z = RAVEN_Z
    r.bone("body", "root", (0, 0.03, z), (0, -0.09, z), 0.08)
    r.bone("neck", "body", RAVEN_NECK[0], RAVEN_NECK[1], 0.055)
    h = A(*RAVEN_NECK[1])
    r.bone("head", "neck", h, h + A(0, -0.19, 0.01), 0.04)
    r.bone("tail", "body", (0, 0.17, z), (0, 0.42, z), 0.03)
    for s, sx in (("L", 1), ("R", -1)):
        m = A(sx, 1, 1)
        r.chain("body", ["wing%s%d" % (s, i) for i in (1, 2, 3)], [A(*p) * m for p in RAVEN_WING], (0.02, 0.02, 0.02))
        r.bone("fold" + s, "body", A(sx * 0.075, -0.1, z + 0.05), A(sx * 0.06, 0.22, z), 0.02)
        a, b, c = (A(*p) * m for p in RAVEN_LEG)
        r.chain("body", ["leg%s%d" % (s, i) for i in (1, 2, 3)], [a, b, c, c + A(0, -0.07, 0)], (0.03, 0.012, 0.01))
    r.no_skin |= {n for n in r.names if n.startswith(("wing", "fold"))}

    def extra(name, P, w, at, mid, lo, hi, on):
        x, y, h_ = np.abs(mid[:, 0]), mid[:, 1], mid[:, 2] - z
        if name in LOCKS:
            root = P.reshape(-1, 5, 3)[:, :2].mean(1).repeat(5, 0) if len(P) % 5 == 0 else mid
            give(r, w, root[:, 1] < -0.215, "head")
            nk = (root[:, 1] >= -0.215) & (root[:, 1] < -0.125)
            w[nk] = among(r, root, ["body", "neck"], 0.02)[nk]
            give(r, w, root[:, 1] >= -0.125, "body")
            return
        n = np.bincount(at)[at]
        for s, sx in (("L", 1), ("R", -1)):
            side = ~on & (mid[:, 0] * sx > 0)
            leg = side & (h_ < -0.085) & (x > 0.02)
            w[leg] = among(r, P, ["leg%s%d" % (s, i) for i in (1, 2, 3)], 0.007)[leg]
            give(r, w, side & ~leg & (x > 0.03) & (x < 0.104) & (y > -0.2) & (y < 0.3) & (hi[:, 0] * sx > 0) & (lo[:, 0] * sx > -0.02), "fold" + s)
        give(r, w, ~on & (y > 0.2) & (x < 0.09) & (lo[:, 1] > 0.1), "tail")
        give(r, w, ~on & (hi[:, 1] < -0.16), "head")
    r.own = lambda r, prims, W: PR.winged(r, prims, W, lambda mid, lo, hi: np.abs(mid[:, 0]) > 0.104, extra)
    r.rest = True
    return r


def raven_clips(r):
    ONE, NONE = 0.9999, 0.001
    st = lambda t, a, b: float(key(t, (a, 0), (b, 1)))  # noqa: E731
    bump = lambda t, a, b: math.sin(math.pi * min(max((t - a) / (b - a), 0), 1)) ** 2  # noqa: E731

    def wear(p, spread):
        for s in "LR":
            p.S["wing%s1" % s] = (ONE,) * 3 if spread else (NONE,) * 3
            p.S["fold" + s] = (NONE,) * 3 if spread else (ONE,) * 3

    def wings(p, up, tip, sweep=0.0, twist=0.0):
        for s, sx in (("L", 1), ("R", -1)):
            p.turn("wing%s1" % s, y=-sx * up, z=sx * sweep, x=twist)
            p.turn("wing%s2" % s, y=-sx * tip * 0.6, z=-sx * sweep * 0.8)
            p.turn("wing%s3" % s, y=-sx * tip, z=sx * sweep * 0.5)

    def feet(p, legs=None):
        for s in "LR":
            o = (legs or {}).get(s, ((0, 0, 0), 0))
            p.reach("leg%s1" % s, "leg%s2" % s, "leg%s3" % s, r.head["leg%s3" % s] + A(0, -0.05, 0) + A(*o[0]), rot(x=o[1]))

    def stand(p, pitch=24.0, dz=0.0, neck=0.0, head=22.0, look=(0, 0, 0), legs=None, y=0.0):
        """head: against the body's pitch, so that the bill stays level."""
        p.shift("body", (0, y, dz))
        p.turn("body", x=-pitch)
        p.turn("neck", x=neck, z=look[2] * 0.3)
        p.turn("head", x=head + look[0], y=look[1], z=look[2] * 0.7)
        p.turn("tail", x=8)
        feet(p, legs)

    def air(p, t, amp=1.0, mid=6.0):
        d = wave(t, 0.25)
        p.shift("body", (0, 0, -0.03 * d * amp))
        p.turn("body", x=3 + 3 * d * amp)
        p.turn("neck", x=14 - 3 * d * amp)
        p.turn("head", x=-15)
        p.turn("tail", x=-3 + 5 * d * amp)
        wings(p, mid + 34 * amp * wave(t), 1 + 24 * amp * wave(t, -0.17), 6 * amp * d + 3, -8 * amp * d)
        for s in "LR":
            p.turn("leg%s1" % s, x=58)
            p.turn("leg%s2" % s, x=22)
            p.turn("leg%s3" % s, x=40)

    def mix(p, fa, fb, f):
        a, b = K.Pose(r), K.Pose(r)
        fa(a)
        fb(b)
        for n in r.names:
            Ra, Rb = a.R.get(n, np.eye(3)), b.R.get(n, np.eye(3))
            p.R[n] = Ra @ partly(Ra.T @ Rb, f)
            p.T[n] = np.asarray(a.T.get(n, A(0, 0, 0))) * (1 - f) + np.asarray(b.T.get(n, A(0, 0, 0))) * f

    def idle(p, t):
        """Looks about, croaks twice with a swollen throat, shakes its feathers."""
        wear(p, False)
        look = 44 * (st(t, 0.08, 0.12) - st(t, 0.3, 0.34)) - 46 * (st(t, 0.68, 0.72) - st(t, 0.86, 0.9))
        tilt = 20 * (st(t, 0.16, 0.19) - st(t, 0.3, 0.33))
        caw = bump(t, 0.4, 0.48) + bump(t, 0.5, 0.58)
        b = wave(t * 3)
        ruffle = math.sin(math.pi * min(max((t - 0.9) / 0.09, 0), 1))
        stand(p, 24 + 0.8 * b - 14 * caw, 0.002 * b, 12 * caw, 22 - 8 * caw + 1.5 * b, (0, tilt, look), y=-0.01 * caw)
        p.turn("tail", x=8 - 12 * caw + 6 * ruffle * wave(t * 44))
        for s, sx in (("L", 1), ("R", -1)):
            p.turn("fold" + s, y=-sx * (9 * ruffle + 5 * caw))

    def graze(p, t):
        """Bows down and tears at something on the ground."""
        wear(p, False)
        d = st(t, 0.04, 0.18) - st(t, 0.78, 0.94)
        peck = sum(bump(t, a, a + 0.09) for a in (0.22, 0.34, 0.6))
        tug = bump(t, 0.44, 0.58)
        stand(p, 24 - 46 * d + 9 * tug, -0.035 * d, 22 * d + 14 * peck, 22 + 14 * d + 20 * peck - 20 * tug, (0, 10 * tug, 16 * d * wave(t * 1.5)), y=0.02 * d)

    def go(p, t, stride, lift, duty, sway):
        wear(p, False)
        legs = {}
        for s, o in (("L", 0.0), ("R", 0.5)):
            u = (t + o) % 1.0
            if u < duty:
                legs[s] = ((0, -stride / 2 + stride * u / duty, 0), 0)
            else:
                v = (u - duty) / (1 - duty)
                w = v * v * (3 - 2 * v)
                legs[s] = ((0, stride / 2 - stride * w, lift * math.sin(math.pi * v)), 46 * math.sin(math.pi * v))
        stand(p, 20 + 2 * wave(t * 2), 0.006 * wave(t * 2) - 0.012, 7 * wave(t * 2, 0.1), 20 - 7 * wave(t * 2, 0.1), legs=legs)
        p.R["body"] = p.R["body"] @ rot(y=sway * wave(t, 0.1), z=sway * 0.7 * wave(t))
        feet(p, legs)

    def walk(p, t):
        go(p, t, 0.15, 0.045, 0.62, 6)  # the raven's swagger

    def run(p, t):
        """Two-footed bounds with half-open wings."""
        up = max(0.0, math.sin(math.tau * t)) ** 0.8
        land = bump(t, 0.5, 1.0)
        o = {"L": ((0, 0, 0), 26 * up), "R": ((0, 0.02, 0), 26 * up)}
        stand(p, 14 - 8 * up + 6 * land, -0.03 * land, 6 * up, 18, legs=o)
        p.T["root"] = A(0, 0, 0.1 * up)
        wear(p, True)
        wings(p, 26 + 26 * wave(t, 0.1), 6 + 14 * wave(t, -0.08), 18, 0)

    def fly(p, t):
        wear(p, True)
        air(p, t)

    def glide(p, t):
        wear(p, True)
        air(p, 0.0, 0.0)
        p.shift("body", (0.01 * wave(t), 0, 0.02 * wave(t * 2)))
        p.turn("body", x=1.5 * wave(t * 2, 0.2), y=5 * wave(t))
        p.turn("head", x=-13, z=16 * wave(t, 0.2))
        for s, sx in (("L", 1), ("R", -1)):
            p.turn("wing%s1" % s, y=-sx * (9 + 1.6 * wave(t * 2)), z=sx * 3)
            p.turn("wing%s3" % s, y=-sx * (3 + 3 * wave(t * 3, 0.1 * sx)), x=2 * wave(t * 2, 0.2 * sx), z=sx * 2)

    def take_off(p, t):
        """Ends in the first moment of `fly`."""
        wear(p, t > 0.12)
        c = float(key(t, (0, 0), (0.2, 1), (0.34, 0)))
        jump = float(key(t, (0.24, 0), (0.55, 0.3), (1, 0)))
        mix(p, lambda q: stand(q, 24 - 16 * c, -0.05 * c, 10 * c, 22 - 6 * c), lambda q: air(q, 0.0), st(t, 0.3, 0.72))
        p.T["body"] = p.T["body"] + A(0, 0, jump)
        a = float(key(t, (0.12, -6), (0.24, 66), (0.4, -34), (0.56, 48), (0.74, -30), (1, 6)))
        late = float(key(t, (0.12, -6), (0.28, 26), (0.45, -26), (0.61, 22), (0.79, -22), (1, 1 - 24 * 0.876)))
        op = 1 - st(t, 0.12, 0.24)
        wings(p, a, late, 3 + 6 * st(t, 0.8, 1) + 72 * op, -8 * st(t, 0.8, 1))

    def land(p, t):
        """From the first moment of `fly` to standing."""
        wear(p, t < 0.84)
        f = st(t, 0.05, 0.5)
        dip = float(key(t, (0.44, 0), (0.6, 1), (0.8, 0)))
        high = float(key(t, (0, 0), (0.2, 0.12), (0.5, 0)))
        mix(p, lambda q: air(q, 0.0), lambda q: stand(q, 24 + 18 * (1 - st(t, 0.45, 0.75)), -0.045 * dip, 8 * dip, 22 + 4 * dip), f)
        p.T["body"] = p.T["body"] + A(0, 0, high)
        a = float(key(t, (0, 6), (0.12, 40), (0.26, -8), (0.38, 46), (0.52, 6), (0.62, 36), (0.84, -6)))
        late = float(key(t, (0, -20), (0.16, 20), (0.3, -20), (0.42, 22), (0.56, -10), (0.66, 12), (0.84, -6)))
        cl = st(t, 0.66, 0.84)
        wings(p, a, late, 9 - 12 * f * (1 - cl) + 72 * cl, -8 - 14 * f * (1 - cl) + 22 * cl)

    def attack(p, t):
        """Wings up for a threat, then the bill comes down."""
        wear(p, 0.08 < t < 0.9)
        w = key(t, (0, (0, 0)), (0.34, (1, 0)), (0.48, (0, 1)), (0.64, (0, 0.85)), (1, (0, 0)))
        up, hit = float(w[0]), float(w[1])
        stand(p, 24 + 16 * up - 34 * hit, 0.01 * up - 0.03 * hit, -16 * up + 34 * hit, 22 - 6 * up + 10 * hit, legs={"L": ((0, -0.07 * hit, 0), 0)}, y=0.03 * up - 0.1 * hit)
        g = max(up, hit)
        wings(p, -6 + 54 * up + 34 * hit, -6 * (1 - g) + 14 * up, 72 * (1 - g) + 10 * g)

    def hurt(p, t):
        wear(p, 0.06 < t < 0.85)
        d = float(key(t, (0, 0), (0.25, 1), (1, 0)))
        stand(p, 24 + 12 * d, -0.03 * d, -14 * d, 22 - 6 * d, (0, 0, 30 * d), y=0.04 * d)
        wings(p, -6 + 42 * d, -6 + 6 * d, 72 - 60 * d)

    def die(p, t):
        """Sinks down on its breast, wings open over the ground, the head turned aside."""
        wear(p, t > 0.05)
        c = float(key(t, (0, 0), (0.18, 1), (0.4, 0.3), (0.6, 0)))
        f = float(key(t, (0.12, 0), (0.55, 1), (0.62, 0.96), (0.7, 1)))
        limp = st(t, 0.4, 0.85)
        p.shift("body", (0, -0.03 * f, -(RAVEN_Z - 0.09) * f + 0.03 * c))
        p.turn("body", x=-24 * (1 - f) - 8 * c, y=3 * f)
        p.turn("neck", x=26 * limp - 12 * c, z=22 * limp)
        p.turn("head", x=22 * (1 - limp) - 6 * limp + 10 * c, z=26 * limp, y=16 * limp)
        p.turn("tail", x=8 - 10 * f)
        feet(p)
        for s, sx, k in (("L", 1, 1.0), ("R", -1, 0.85)):
            for n, R in (("leg%s1", rot(92 * k, -sx * 14, 0)), ("leg%s2", rot(x=6)), ("leg%s3", rot(x=60))):
                p.R[n % s] = p.R[n % s] @ partly(p.R[n % s].T @ R, f)
        g = max(c, f)
        wings(p, -6 * (1 - g) + 36 * c + 26 * math.sin(math.pi * f) - 5 * limp, 8 * c - 8 * limp, 72 * (1 - g) + 12 * limp)
        p.turn("wingR1", y=-13 * limp)
    r.speed = {"walk": 0.15 / (0.62 * 0.7), "run": 1.4}
    return {"idle": (6.0, idle), "graze": (3.2, graze), "walk": (0.7, walk), "run": (0.5, run), "take_off": (1.1, take_off), "fly": (0.75, fly), "glide": (5.0, glide), "land": (1.2, land),
            "attack": (0.85, attack), "hurt": (0.4, hurt), "die": (1.4, die)}


CREATURES = {n: (lambda c=c, k=k: beast(c, k), clips_of) for n, c, k in (
    ("fallow_deer", DEER, DEER_K), ("black_hare", HARE, HARE_K), ("stray_sheep", SHEEP, SHEEP_K), ("field_hog", HOG, 1.0), ("black_goat", GOAT, 1.0), ("gaunt_hound", HOUND, 1.0),
    ("black_shuck", SHUCK, SHUCK_K), ("bramble_bull", BULL, 1.0), ("fog_fox", lowered(FOX), FOX_K))}
CREATURES["gallows_raven"] = (raven, raven_clips)
K.CREATURES.update(CREATURES)
K.SOFT.update({"fallow_deer": 0.016, "black_hare": 0.011, "stray_sheep": 0.02, "field_hog": 0.04, "black_goat": 0.02, "gaunt_hound": 0.018, "black_shuck": 0.024, "bramble_bull": 0.05, "fog_fox": 0.02, "gallows_raven": 0.02})


def rig(cid, folder=K.OUT):
    PR.rig(cid, folder)
    if cid in RAISE:
        raise_dead(cid, folder)


def raise_dead(cid, folder):
    """creatures_rig lays a dying body down by its lowest 1.5 %; the few points below that come up here."""
    path = os.path.join(folder, cid + ".gltf")
    g = json.load(open(path))
    die = next(a for a in g["animations"] if a["name"] == "die")
    ch = next(c for c in die["channels"] if c["target"]["path"] == "translation" and g["nodes"][c["target"]["node"]]["name"] == "root")
    a = g["accessors"][die["samplers"][ch["sampler"]]["output"]]
    v = g["bufferViews"][a["bufferView"]]
    bin_path = os.path.join(folder, g["buffers"][v["buffer"]]["uri"])
    data = bytearray(open(bin_path, "rb").read())
    x = np.frombuffer(data, np.float32, a["count"] * 3, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, 3)
    x[:, 1] += [RAISE[cid] * raised(i / (len(x) - 1)) for i in range(len(x))]
    if "min" in a:
        a["min"], a["max"] = x.min(0).tolist(), x.max(0).tolist()
        json.dump(g, open(path, "w"))
    open(bin_path, "wb").write(data)


# ---------------------------------------------------------------- measuring the finished file

def load(cid, folder=K.OUT):
    """The file as a game reads it -> positions, weights, material of every point, and pose(clip, frame) -> points."""
    g = json.load(open(os.path.join(folder, cid + ".gltf")))
    data = [open(os.path.join(folder, b["uri"]), "rb").read() for b in g["buffers"]]

    def acc(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        t = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}[a["componentType"]]
        n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        return np.frombuffer(data[v["buffer"]], t, a["count"] * n, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, n)
    nodes, sk = g["nodes"], g["skins"][0]
    P, J, W, M = [], [], [], []
    for p in g["meshes"][0]["primitives"]:
        x = p["attributes"]
        P.append(acc(x["POSITION"])), J.append(acc(x["JOINTS_0"])), W.append(acc(x["WEIGHTS_0"]))
        M += [g["materials"][p["material"]]["name"]] * len(P[-1])
    P, J, W, M = np.concatenate(P).astype(float), np.concatenate(J), np.concatenate(W).astype(float), np.array(M)
    ibm = acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
    parent = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}

    def qm(q):
        x, y, z, w = q
        return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

    def pose(clip, f):
        an = next(a for a in g["animations"] if a["name"] == clip)
        tr = {i: {"translation": n.get("translation", (0, 0, 0)), "rotation": n.get("rotation", (0, 0, 0, 1)), "scale": n.get("scale", (1, 1, 1))} for i, n in enumerate(nodes)}
        for c in an["channels"]:
            v = acc(an["samplers"][c["sampler"]]["output"])
            tr[c["target"]["node"]][c["target"]["path"]] = v[min(round(f * (len(v) - 1)), len(v) - 1)]
        G = {}

        def glob(i):
            if i not in G:
                m = np.eye(4)
                m[:3, :3] = qm(tr[i]["rotation"]) * np.asarray(tr[i]["scale"])[None, :]
                m[:3, 3] = tr[i]["translation"]
                G[i] = glob(parent[i]) @ m if i in parent else m
            return G[i]
        B = np.stack([glob(j) @ b for j, b in zip(sk["joints"], ibm)])
        H = np.concatenate([P, np.ones((len(P), 1))], 1)
        q = np.einsum("nk,nkij,nj->ni", W, B[J], H)[:, :3]
        return np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1)
    names = [nodes[j]["name"] for j in sk["joints"]]
    return names, J, W, M, pose, {a["name"]: float(acc(a["samplers"][0]["input"]).max()) for a in g["animations"]}


def check(cid):
    names, J, W, M, pose, clips = load(cid)
    big = J[np.arange(len(J)), W.argmax(1)]
    stiff = W.max(1) > 0.99
    bone = np.array(names)[big]
    line = []
    for c in clips:
        low = []
        for f in ((1.0,) if c == "die" else np.linspace(0, 1, 9)):
            Q = pose(c, f)
            body = ~np.isin(M, ("mist",))
            i = np.where(body)[0][Q[body, 2].argmin()]
            low.append((Q[i, 2], bone[i]))
        a = min(low)
        line.append("%s %.0f cm (%s)" % (c, a[0] * 100, a[1]))
        if c == "die":
            sunk = Q[:, 2] < -0.1
            if sunk.any():
                line[-1] += " SUNK %d: %s" % (sunk.sum(), dict(zip(*np.unique(bone[sunk], return_counts=True))))
    print("CHECK %-14s lowest: %s" % (cid, ", ".join(line)))
    for b in ("head", "neck"):
        on = np.where((bone == b) & stiff)[0]
        if len(on) > 20:
            pick = on[np.random.default_rng(1).integers(0, len(on), (200, 2))]
            d0 = np.linalg.norm(np.diff(pose("idle", 0)[pick], axis=1)[:, 0], axis=1)
            worst = max(np.abs(np.linalg.norm(np.diff(pose(c, f)[pick], axis=1)[:, 0], axis=1) - d0).max() for c in clips for f in (0.3, 0.5, 1.0))
            print("      held by %s: %d points, change at most %.2f mm" % (b, len(on), worst * 1000))
    r = K.CREATURES[cid][0]()
    if hasattr(r, "feet"):
        K.CREATURES[cid][1](r)
        for c in ("walk", "run"):
            v, bad = r.speed[c], []
            for leg in r.feet:
                on = np.where((bone == leg + "3") & (M != "fur"))[0]
                z0 = pose("idle", 0)[on]
                on = on[z0[:, 2] < 0.02 + z0[:, 2].min()]
                n = round(clips[c] * K.FPS)
                y = np.array([pose(c, f)[on].mean(0) for f in np.linspace(0, 1, n + 1)])
                dt = clips[c] / n
                down = y[:, 2] < y[:, 2].min() + 0.012 * r.k
                s = np.diff(y[:, 1]) / dt
                both = down[1:] & down[:-1]
                if both.any():
                    bad.append(np.median(np.abs(s[both] - v)) / v)
            print("      %s: feet against the ground differ from %.2f m/s by (median) %s" % (c, v, ["%.0f%%" % (b * 100) for b in bad]))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    for c in next((a[5:].split(",") for a in argv if a.startswith("only=")), list(CREATURES)):
        if not os.path.exists(os.path.join(K.OUT, c + ".gltf")):
            print("not built yet:", c)
            continue
        if "check" not in argv:
            rig(c)
        check(c)


if __name__ == "__main__":
    main()

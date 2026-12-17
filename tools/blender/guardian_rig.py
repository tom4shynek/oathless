"""Bones and movements of the Corrupted Forest Guardian (called by creatures_rig.py): a giant that walks bent under its own
crown. Clips: idle, walk, run, hurt, attack (the claws of the right arm), slam (both fists), roar, roots (the arms dug into
the ground), die (to its knees and forward, so that the crown does not go under the earth). Units of the model; k = its size."""
import numpy as np

import creatures_rig as K
from creatures_rig import A, key, wave

BODY = {"hips": (0, 0.16, 1.25), "chest": (0, 0.05, 1.95), "neck": [(0, -0.3, 2.7)], "crown": (0, -0.75, 3.0), "r": (0.45, 0.5, 0.25),
        "armR": [(-0.6, 0.1, 2.5), (-1.46, -0.1, 1.6), (-1.36, -0.62, 0.98), (-1.3, -0.95, 0.5)], "armL": [(0.6, 0.1, 2.5), (1.3, 0.02, 1.55), (1.2, -0.42, 0.95), (1.15, -0.7, 0.5)],
        "r_arm": (0.26, 0.24, 0.26), "legR": [(-0.24, 0.16, 1.25), (-0.54, -0.06, 0.7), (-0.62, 0.22, 0.2)], "legL": [(0.24, 0.16, 1.25), (0.56, -0.2, 0.72), (0.56, -0.02, 0.2)],
        "r_leg": (0.3, 0.27, 0.25), "foot": 0.45,
        "moves": {"walk": 0.85, "walk_t": 1.9, "run": 1.15, "run_t": 1.25, "lift": 0.2, "attack": "slam", "heavy": 1.7, "slow": 1.7, "carry": 0.8}}


def rig():
    r = K.biped(BODY, 2.05)
    r.own = own
    return r


def own(r, prims, W):
    """The crown rides on the back, the antlers and the beard on the head."""
    chest, head = r.names.index("chest"), r.names.index("head")
    for (name, P, F), w in zip(prims, W):
        Q = P / r.k
        if name.startswith("WW_"):
            # whole pieces, by their middle
            _, lab, _ = K.islands(P, F)
            ids, at = np.unique(lab, return_inverse=True)
            mid = np.stack([np.bincount(at, Q[:, i]) / np.bincount(at) for i in range(3)], 1)[at]
            on = mid[:, 2] > 2.55
            w[on] = 0
            w[on, chest] = 1
        else:
            on = (Q[:, 2] > 2.95) & (Q[:, 1] < -0.25)
            w[on] = 0
            w[on, head] = 1
    return W


def clips(r):
    out = K.two_clips(r)
    H = BODY["hips"][2]

    def arms(p, up, down, side):
        """side: +1 its left arm, -1 its right one."""
        s = "L" if side > 0 else "R"
        p.turn("arm%s1" % s, x=-104 * up - 34 * down, y=-side * 20 * up, z=-side * 12 * down)
        p.turn("arm%s2" % s, x=-30 * up + 4 * down)
        p.turn("arm%s3" % s, x=-20 * up + 10 * down)

    def swipe(p, t):
        w = key(t, (0, (0, 0)), (0.36, (1, 0)), (0.54, (0, 1)), (0.68, (0, 0.9)), (1, (0, 0)))
        up, go = float(w[0]), float(w[1])
        p.shift("body", (0.03 * H * up, (0.08 * up - 0.2 * go) * H, (-0.02 * up - 0.12 * go) * H))
        p.turn("body", x=-3 * up + 9 * go, z=-16 * up + 16 * go)
        p.turn("spine", x=-5 * up + 12 * go, z=-14 * up + 16 * go)
        p.turn("chest", x=-5 * up + 8 * go, z=-16 * up + 18 * go)
        p.turn("head", x=-4 * up - 12 * go, z=34 * up - 34 * go)
        p.turn("armR1", x=-58 * up - 52 * go, y=34 * up - 8 * go, z=-30 * up + 34 * go)
        p.turn("armR2", x=-34 * up - 8 * go, z=14 * go)
        p.turn("armR3", x=-30 * up + 12 * go)
        p.turn("armL1", x=14 * up + 20 * go, y=10 * up)
        p.turn("armL2", x=-12 * up)
        f = float(key(t, (0.3, 0), (0.5, -1), (0.72, -1), (1, 0)))
        hop = float(key(t, (0.28, 0), (0.4, 1), (0.52, 0)))
        K.feet(p, {"L": ((0, 0.28 * H * f, 0.1 * H * hop), -10 * hop), "R": ((0, 0, 0), 8 * go)})

    def slam(p, t):
        w = key(t, (0, (0, 0)), (0.42, (1, 0)), (0.5, (0, 1)), (0.74, (0, 1)), (1, (0, 0)))
        up, down = float(w[0]), float(w[1])
        p.shift("body", (0, (0.1 * up - 0.18 * down) * H, (0.04 * up - 0.24 * down) * H))
        p.turn("body", x=-6 * up + 13 * down)
        p.turn("spine", x=-9 * up + 18 * down)
        p.turn("chest", x=-9 * up + 14 * down)
        p.turn("head", x=-12 * up - 24 * down)
        arms(p, up, down, 1)
        arms(p, up, down, -1)
        K.feet(p)

    def roar(p, t):
        d = float(key(t, (0, 0), (0.16, -0.5), (0.34, 1), (0.8, 1), (1, 0)))
        o, shake = max(d, 0.0), wave(t * 16) * max(d, 0.0)
        p.shift("body", (0, -0.1 * H * min(d, 0) + 0.06 * H * o, -0.14 * H * abs(min(d, 0)) + 0.02 * H * o))
        p.turn("body", x=-5 * d)
        p.turn("spine", x=-9 * d, z=0.8 * shake)
        p.turn("chest", x=-12 * d, y=0.8 * shake)
        p.turn("head", x=-26 * d + 2 * shake, z=10 * o * wave(t * 1.5))
        for s, sx in (("R", -1), ("L", 1)):
            p.turn("arm%s1" % s, x=20 * o, y=-sx * 34 * o + shake, z=sx * 12 * o)
            p.turn("arm%s2" % s, x=-26 * o)
            p.turn("arm%s3" % s, x=-18 * o + 2 * shake)
        K.feet(p)

    def roots(p, t):
        w = key(t, (0, (0, 0)), (0.3, (1, 0)), (0.5, (0, 1)), (0.8, (0, 1)), (1, (0, 0)))
        up, down = float(w[0]), float(w[1])
        p.shift("body", (0, (0.05 * up - 0.12 * down) * H, -0.3 * down * H + 0.01 * H * down * wave(t * 12)))
        p.turn("body", x=-4 * up + 14 * down)
        p.turn("spine", x=-7 * up + 18 * down)
        p.turn("chest", x=-8 * up + 16 * down)
        p.turn("head", x=-10 * up - 20 * down)
        for s, sx in (("R", -1), ("L", 1)):
            p.turn("arm%s1" % s, x=-50 * up - 26 * down, y=-sx * (26 * up + 6 * down))
            p.turn("arm%s2" % s, x=-24 * up + 2 * down)
            p.turn("arm%s3" % s, x=-24 * up + 14 * down)
        K.feet(p)

    def die(p, t):
        """Staggers back, sinks to its knees, leans on its arms and goes down on its chest."""
        back = float(key(t, (0, 0), (0.12, 1), (0.28, 0)))
        knee = float(key(t, (0.16, 0), (0.42, 1)))
        fall = float(key(t, (0.5, 0), (0.78, 1), (0.84, 0.95), (0.9, 1)))
        p.turn("root", x=24 * knee * (1 - fall) * 0.4 + 62 * fall)
        p.shift("body", (0, 0.1 * H * back, -0.42 * H * knee * (1 - fall) - 0.05 * H * fall))
        p.turn("spine", x=-12 * back + 12 * knee - 2 * fall, z=7 * fall)
        p.turn("chest", x=-12 * back + 8 * knee, z=6 * fall)
        p.turn("head", x=-22 * back + 24 * knee - 58 * fall, z=20 * fall)
        for s, sx, f in (("R", -1, 1.0), ("L", 1, 0.7)):
            p.turn("arm%s1" % s, x=18 * back - 22 * knee - 46 * fall * f, y=-sx * 30 * fall)
            p.turn("arm%s2" % s, x=-18 * knee - 20 * fall)
            p.turn("arm%s3" % s, x=20 * fall)
        for s, f in (("L", 1.0), ("R", 0.8)):
            p.turn("leg%s1" % s, x=-52 * knee * f * (1 - fall) + 8 * fall)
            p.turn("leg%s2" % s, x=96 * knee * f * (1 - 0.7 * fall))
            p.turn("leg%s3" % s, x=30 * knee)

    out.update({"attack": (1.5, swipe), "slam": (2.0, slam), "roar": (2.6, roar), "roots": (2.2, roots), "die": (3.4, die)})
    return out

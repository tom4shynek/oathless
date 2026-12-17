"""The boss of the forest: the Corrupted Forest Guardian (Blender, headless).

An old warden of the wood, plaited from living roots: a stag's mask of wood with branches for antlers, a crown of leaves
growing from his back, stones of the shrine grown into his shoulder, and the Forest Heart burning green in his open chest.
About eight metres tall with the crown. Front faces -Y, feet on z = 0, metres.

  Blender -b --factory-startup --python tools/blender/guardian.py -- look=/dir [size=1400] [views=front,side,back,face]
    saves /dir/guardian.blend and renders /dir/guardian_<view>.png"""
import math
import os
import random
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import creatures as K  # noqa: E402
import sculpt as S  # noqa: E402
import locations as L  # noqa: E402
import resources3d as R  # noqa: E402
import wildwood as W  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, nrm, rgb, rot, smoothstep  # noqa: E402

SIZE = 2.05  # model units -> metres
BARK, DARK, PALE, MOSS, MOSS_L = rgb("#4a4233"), rgb("#17160f"), rgb("#8d7f5e"), rgb("#3f5a1e"), rgb("#6d8f2c")
SAP, SAP_D = rgb("#35e01c"), rgb("#0c5a10")
K.MATS["sap"] = ("none", 0.35, 0.0, 5.0, False)
R.OWN["glow_sap"] = ("detail", False, 0.0, 0.4, "#3be322", 4.5)
R.OWN["glow_blight"] = ("detail", False, 0.0, 0.5, "#2fd01c", 2.6)
L.BLIGHT, L.BLIGHT_D = W.C("#2fae1e"), W.C("#0e4a12")


class Skin:
    """The finished body as a field, quick to ask (distance and normal from its nearest face)."""

    def __init__(self, ob):
        me = ob.data
        self.tree = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices for p in me.polygons])

    def near(self, P):
        P = np.asarray(P, np.float32).reshape(-1, 3)
        out = [self.tree.find_nearest(Vector(p)) for p in P.tolist()]
        return P, np.array([o[0] for o in out], np.float32), np.array([o[1] for o in out], np.float32)

    def eval(self, P):
        q, a, n = self.near(P)
        return (((q - a) * n).sum(-1)).reshape(np.shape(P)[:-1])

    def normal(self, P, e=0.0):
        return self.near(P)[2].reshape(np.shape(P))

    def hit(self, p, d, reach=0.8):
        """The outermost surface met from p along d."""
        d = Vector([float(x) for x in d]).normalized()
        p = Vector([float(x) for x in p])
        h = self.tree.ray_cast(p + d * reach, -d, reach)[0]
        return np.array(h if h is not None else self.tree.find_nearest(p)[0], np.float32)


def limb(s, rng, pts, radii, strands=6, turn=1.6, col=BARK, n=5, thick=0.4):
    """A limb plaited from roots: a thin core and strands that wind round it."""
    p = S.spline([list(a) + [r] for a, r in zip(pts, radii)], n)
    q, r = p[:, :3], p[:, 3]
    s.chain(pts, [a * 0.66 for a in radii], k=0.05, col=col)
    t = nrm(np.gradient(q, axis=0))
    ref = V(0, 1, 0) if abs(t[0][1]) < 0.8 else V(1, 0, 0)
    u = nrm(np.cross(t[0], ref))
    fr = []
    for i in range(len(q)):
        u = nrm(u - t[i] * (u @ t[i]))
        fr.append((u, np.cross(t[i], u)))
    for j in range(strands):
        a0, w, big = j * math.tau / strands + rng.uniform(-0.3, 0.3), turn * rng.uniform(0.6, 1.3), rng.uniform(0.75, 1.2)
        path = []
        for i in range(0, len(q)):
            f = i / (len(q) - 1)
            a = a0 + w * f + 0.35 * math.sin(f * 7 + j * 2)
            o = fr[i][0] * math.cos(a) + fr[i][1] * math.sin(a)
            path.append((q[i] + o * r[i] * (0.7 + 0.16 * math.sin(f * 9 + j)), r[i] * thick * big * (0.85 + 0.25 * math.sin(f * 11 + j * 1.7))))
        for (a, ra), (b, rb) in zip(path, path[1:]):
            s.cone(a, b, ra, rb, k=0.012, col=col)


def head(s, at, col=BARK):
    """The stag's mask; returns centres of the eyes, throat and the roots of the antlers. at = between the eyes."""
    o = V(*at)
    p = lambda x, y, z: o + V(x, y, z)  # noqa: E731
    s.cone(p(0, 0.28, 0.1), p(0, -0.02, 0.02), 0.27, 0.2, k=0.06, col=col)
    s.chain([p(0, -0.02, 0.06), p(0, -0.2, -0.12), p(0, -0.36, -0.34), p(0, -0.42, -0.46)], [0.17, 0.135, 0.115, 0.095], k=0.05, col=col)
    s.chain([p(0.0, -0.13, 0.13), p(0, -0.3, -0.1), p(0, -0.46, -0.36)], [0.05, 0.045, 0.05], k=0.03, col=col)
    s.chain([p(0.03, -0.24, 0.02), p(0.13, -0.22, 0.09), p(0.28, -0.04, 0.27)], [0.06, 0.072, 0.04], k=0.025, col=col, sym=True)
    s.chain([p(0.24, 0.04, -0.02), p(0.17, -0.16, -0.16), p(0.09, -0.34, -0.36)], [0.085, 0.06, 0.05], k=0.03, col=col, sym=True)
    s.ell(p(0.125, -0.19, 0.0), (0.085, 0.14, 0.036), rot(y=-34), k=0.015, mode="-", sym=True)
    s.ell(p(0.05, -0.53, -0.43), (0.022, 0.06, 0.045), rot(y=20), k=0.01, mode="-", sym=True)
    # The lower jaw hangs open.
    s.chain([p(0.2, 0.08, -0.16), p(0.16, -0.06, -0.42), p(0.07, -0.25, -0.66), p(0.0, -0.3, -0.7)], [0.075, 0.06, 0.055, 0.055], k=0.03, col=col, sym=True)
    s.ell(p(0, -0.02, -0.4), (0.12, 0.22, 0.17), rot(x=-25), k=0.02, mode="-")
    return {"eyes": [p(sx * 0.12, -0.115, 0.0) for sx in (-1, 1)], "throat": p(0, 0.06, -0.36), "antlers": [p(sx * 0.13, 0.06, 0.28) for sx in (-1, 1)], "o": o}


def teeth(o, c0, c1):
    out = []
    for sx in (-1, 1):
        for i, (x, y, z, l) in enumerate(((0.045, -0.46, -0.5, 0.12), (0.085, -0.4, -0.46, 0.16), (0.1, -0.32, -0.4, 0.1), (0.12, -0.24, -0.33, 0.09), (0.135, -0.16, -0.26, 0.07))):
            a = o + V(sx * x, y, z + 0.02)
            out.append(([a, a + V(sx * 0.006, -0.012, -l * 0.6), a + V(-sx * 0.004, 0.012, -l)], [0.026, 0.018, 0.001], c0, c1))
        for x, y, z, l in ((0.05, -0.3, -0.66, 0.11), (0.1, -0.23, -0.6, 0.15), (0.135, -0.14, -0.5, 0.09), (0.15, -0.06, -0.4, 0.07)):
            a = o + V(sx * x, y, z)
            out.append(([a, a + V(sx * 0.02, -0.02, l * 0.6), a + V(sx * 0.012, -0.01, l)], [0.028, 0.018, 0.001], c0, c1))
    return out


def bark_field(P):
    """Grooves that run mostly upwards, plates between them."""
    q = P * V(1, 1, 0.16)
    a = np.abs(fbm(q, 9, 3) - 0.5) * 2
    b = np.abs(fbm(q, 22, 2, 5) - 0.5) * 2
    return (0.30 - np.clip(a, 0, 0.6)) * 0.038 + (0.25 - np.clip(b, 0, 0.5)) * 0.022 + (fbm(P, 10, 3, 9) - 0.5) * 0.016


def guardian():
    rng = np.random.default_rng(77)
    rr = random.Random(77)
    s, sp = Sdf(), []
    # ---- trunk: hips, belly, a great hunched back
    s.chain([(0, 0.2, 1.1), (0, 0.12, 1.5), (0, 0.02, 1.95), (0, 0.1, 2.45), (0, 0.2, 2.75)], [0.32, 0.34, 0.43, 0.48, 0.32], k=0.15, col=BARK)
    s.ell((0.5, 0.1, 2.5), (0.4, 0.38, 0.36), k=0.15, col=BARK, sym=True)
    s.ell((0.0, 0.36, 2.72), (0.55, 0.36, 0.34), k=0.15, col=BARK)
    for j in range(26):  # roots that climb from the hips over the flanks to the shoulders
        a = j * math.tau / 26 + rng.uniform(-0.1, 0.1)
        tw = rng.uniform(-0.5, 0.5)
        pts = []
        for z, rx, ry, cy in ((1.0, 0.34, 0.3, 0.2), (1.4, 0.4, 0.38, 0.14), (1.85, 0.5, 0.47, 0.04), (2.3, 0.66, 0.52, 0.08), (2.65, 0.6, 0.46, 0.2), (2.92, 0.3, 0.26, 0.3)):
            b = a + tw * (z - 1.0) / 2
            pts.append((math.sin(b) * rx, cy - math.cos(b) * ry, z + rng.uniform(-0.05, 0.05)))
        r = rng.uniform(0.045, 0.1)
        s.chain(pts, [r, r * 1.1, r, r * 1.2, r, r * 0.6], k=0.012, col=BARK)
    # ---- legs like trunks, feet of roots
    for sx, kn, ft in ((1, V(0.56, -0.2, 0.72), V(0.56, -0.02, 0.2)), (-1, V(-0.54, -0.06, 0.7), V(-0.62, 0.22, 0.2))):
        limb(s, rng, [(sx * 0.24, 0.16, 1.25), kn, ft], [0.32, 0.26, 0.27], 10, 1.3)
        g = ft * V(1, 1, 0)
        for j in range(11):
            a = j * math.tau / 11 + rng.uniform(-0.16, 0.16)
            d = V(math.cos(a), math.sin(a), 0)
            l = rng.uniform(0.34, 0.6) * (1.2 if d[1] < -0.2 else 1)
            sd = V(-d[1], d[0], 0) * rng.uniform(-0.2, 0.2)
            s.chain([ft + d * 0.1 + V(0, 0, 0.16), g + d * 0.28 + V(0, 0, 0.15), g + d * (0.2 + l * 0.6) + sd * 0.4 + V(0, 0, 0.075), g + d * (0.2 + l) + sd + V(0, 0, -0.03)], [0.12, 0.1, 0.06, 0.02], k=0.04, col=BARK)
    # ---- arms: to the ground, the right one swollen by the blight
    hands = []
    for sx, big, pts in ((1, 1.0, [(0.6, 0.1, 2.5), (1.08, 0.1, 2.2), (1.3, 0.02, 1.55), (1.2, -0.42, 0.95)]), (-1, 1.3, [(-0.6, 0.1, 2.5), (-1.14, 0.06, 2.3), (-1.46, -0.1, 1.6), (-1.36, -0.62, 0.98)])):
        limb(s, rng, pts, [0.3 * big ** 0.5, 0.23 * big, 0.19 * big, 0.17 * big], 9, 2.2)
        s.ell(pts[2], 0.2 * big, k=0.08, col=BARK)
        c = V(*pts[3])
        d = nrm(V(*pts[3]) - V(*pts[2]) + V(0, 0, -0.5))
        side = nrm(np.cross(d, V(0, -1, 0.25)))
        up = nrm(np.cross(side, d))
        c = c + d * 0.12 * big
        s.ell(c, (0.2 * big, 0.17 * big, 0.2 * big), k=0.07, col=BARK)
        for a, b, l in ((-0.85, 0.25, 0.5), (-0.3, 0.5, 0.6), (0.3, 0.5, 0.58), (0.85, 0.25, 0.5), (-0.9 * sx, -0.5, 0.42)):
            l *= big ** 0.6
            g = nrm(d + side * a + up * b * 0.7)
            p1 = c + g * 0.3 * big
            p2 = p1 + nrm(d * 1.2 + side * a * 0.35 + up * 0.1) * l * 0.34
            p3 = p2 + nrm(d * 0.9 - up * 0.75) * l * 0.42
            p3[2] = max(p3[2], 0.03)
            s.chain([c + g * 0.1, p1, p2], [0.1 * big, 0.072 * big, 0.055 * big], k=0.03, col=BARK)
            s.ell(p1, 0.08 * big, k=0.025, col=BARK)
            sp.append(([p2 - (p2 - p1) * 0.25, p2, lerp(p2, p3, 0.55), p3], [0.05 * big, 0.056 * big, 0.033 * big, 0.002], BARK * 0.8, PALE * 1.1))
        hands.append((V(*pts[2]), V(*pts[3]), big))
    # ---- head on a thick neck, thrust forward
    for j in range(9):  # sinews of the neck
        a = j * math.tau / 9
        e = V(math.sin(a), 0, math.cos(a))
        s.chain([V(0, 0.1, 2.58) + e * 0.42, V(0, -0.2, 2.7) + e * 0.3, V(0, -0.5, 2.8) + e * 0.2], [0.09, 0.065, 0.05], k=0.015, col=BARK)
    s.chain([(0, 0.0, 2.6), (0, -0.28, 2.74), (0, -0.46, 2.78)], [0.34, 0.24, 0.22], k=0.1, col=BARK)
    h = head(s, (0, -0.72, 2.78))
    # ---- the open chest: hollow, ribs of wood
    heart = V(0, -0.34, 1.86)
    s.ell((0, -0.5, 1.86), (0.25, 0.34, 0.4), k=0.05, mode="-")
    ribs = []
    for i, z in enumerate((2.12, 1.96, 1.8, 1.64)):
        w = (0.27, 0.31, 0.3, 0.25)[i]
        for sx in (-1, 1):
            ribs.append(([(sx * w, -0.36, z + 0.1), (sx * w * 0.86, -0.56, z + 0.04), (sx * w * 0.45, -0.655, z - 0.03), (sx * 0.035, -0.64, z - 0.1 - 0.02 * i)], [0.06, 0.048, 0.034, 0.005], BARK * 0.9, PALE))
    sp += ribs
    s.disp(lambda P: bark_field(P) * smoothstep(0.1, 0.34, np.linalg.norm((P - h["o"] - V(0, -0.12, -0.1)) * V(1, 0.7, 0.7), axis=-1) * 1.0 + 0.05))

    def paint(P, N, C):
        n = fbm(P, 5, 4)
        g = bark_field(P)
        C = lerp(C, DARK, (smoothstep(0.004, 0.026, g) * 0.8)[:, None])
        C = lerp(C, PALE, (smoothstep(-0.006, -0.03, g) * 0.35)[:, None])
        up = smoothstep(0.05, 0.75, N[:, 2] + (fbm(P, 3, 3, 7) - 0.5) * 1.5) * smoothstep(0.25, 1.4, P[:, 2] + 0.5)
        C = lerp(C, lerp(MOSS, MOSS_L, n[:, None]), (up * 0.92)[:, None])
        C = lerp(C, MOSS * 0.8, (smoothstep(0.52, 0.66, fbm(P, 2.2, 3, 3)) * 0.55)[:, None])
        face = smoothstep(0.5, 0.3, np.linalg.norm((P - h["o"] - V(0, -0.2, -0.16)) * V(1.1, 0.9, 0.8), axis=1))
        C = lerp(C, PALE * (0.45 + 0.75 * n)[:, None] * (1 - 0.6 * smoothstep(0.0, 0.02, g))[:, None], (face * 0.7)[:, None])
        for e in h["eyes"]:
            C = lerp(C, DARK * 0.5, smoothstep(0.15, 0.07, np.linalg.norm(P - e, axis=1))[:, None] * 0.9)
            C = C + SAP * (smoothstep(0.2, 0.05, np.linalg.norm(P - e, axis=1)) * 0.10)[:, None]
        near = smoothstep(0.5, 0.2, np.linalg.norm((P - heart) * V(1, 0.9, 0.8), axis=1)) * (P[:, 1] < 0)
        C = lerp(C, lerp(DARK * 0.6, SAP_D, 0.35), (near * 0.85)[:, None])
        return C * (0.55 + 0.9 * n)[:, None]
    body = S.body("body", s, bark_skin(), 0.0135, 0, lambda P, N, C: np.clip(paint(P, N, C) * 2.3, 0, 1), uv=1.7, ao=0.85)
    obs = [body]
    print("body", len(body.data.polygons), flush=True)
    skin = Skin(body)
    # ---- antlers of branches
    ends = []
    for sx in (-1, 1):
        b0 = h["antlers"][0 if sx < 0 else 1]
        q = [b0 + V(-sx * 0.03, 0.05, -0.12), b0 + V(sx * 0.1, 0.0, 0.2), b0 + V(sx * 0.42, 0.06, 0.44), b0 + V(sx * 0.86, 0.02, 0.62), b0 + V(sx * 1.12, -0.12, 1.0), b0 + V(sx * 1.05, -0.2, 1.42)]
        rad = [0.1, 0.085, 0.072, 0.06, 0.042, 0.004]
        sp.append((q, rad, BARK, PALE * 1.15))
        for i, t, d, l in ((1, 0.2, (sx * 0.1, -0.8, 0.75), 0.42), (2, 0.1, (sx * -0.1, -0.2, 1), 0.62), (2, 0.8, (sx * 0.25, -0.55, 0.9), 0.4), (3, 0.2, (sx * 0.15, 0.1, 1), 0.66), (3, 0.6, (sx * 1, -0.2, 0.35), 0.4), (4, 0.3, (sx * 0.9, 0.0, 0.7), 0.4)):
            a = lerp(q[i], q[i + 1], t)
            d = nrm(V(*d))
            r = rad[i] * 0.7
            m1 = a + d * l * 0.5 + V(0, 0, -0.03) + rng.normal(0, 0.02, 3)
            e = a + d * l + V(0, 0, l * 0.22)
            sp.append(([a, m1, e], [r, r * 0.62, 0.003], BARK * 1.1, PALE * 1.2))
            if i > 1:
                f = nrm(d + V(*rng.normal(0, 0.7, 3)))
                sp.append(([m1, m1 + f * l * 0.25, m1 + f * l * 0.42 + V(0, 0, 0.06)], [r * 0.5, r * 0.3, 0.002], BARK, PALE))
        ends += [q[3], q[2]]
    # ---- beard of roots, thorns on the sick arm and the back
    o = h["o"]
    for j in range(24):
        x = rng.uniform(-0.2, 0.2)
        a = o + V(x, -0.2 + abs(x) * 0.9 + rng.uniform(-0.04, 0.06), -0.62 + abs(x) * 1.0)
        l = rng.uniform(0.16, 0.34) + abs(x) * 1.3
        sp.append(([a, a + V(x * 0.25, 0.03, -l * 0.4), a + V(x * 0.1 + rng.uniform(-0.05, 0.05), 0.06, -l * 0.8), a + V(x * 0.3 + rng.uniform(-0.08, 0.08), 0.03, -l)], [0.024, 0.017, 0.01, 0.001], BARK * 0.8, MOSS * 0.9))
    for a, b, n in ((V(-1.14, 0.06, 2.3), V(-1.46, -0.1, 1.6), 9), (V(-1.46, -0.1, 1.6), V(-1.36, -0.62, 0.98), 8), (V(-0.5, 0.2, 2.6), V(-1.14, 0.06, 2.35), 5), (V(0.3, 0.5, 2.7), V(-0.3, 0.5, 2.7), 6)):
        for j in range(n):
            c = lerp(a, b, rng.uniform(0.05, 0.95))
            d = nrm(V(rng.normal(-0.5, 0.7), rng.normal(0.35, 0.8), rng.normal(0.35, 0.6)))
            p = skin.hit(c, d, 0.75)
            l = rng.uniform(0.18, 0.42)
            sp.append(([p - d * 0.05, p + d * l * 0.5, p + d * l + V(0, 0, 0.1 * l)], [0.05, 0.028, 0.001], BARK * 0.7, PALE * 1.1))
    obs.append(S.spikes("sp", sp, K.mat("bark"), 9, 5))
    obs.append(S.spikes("teeth", teeth(o, PALE * 0.7, rgb("#cfc49a")), K.mat("bone"), 7, 4))
    # ---- sap: veins, eyes, throat, the heart
    vn = []
    for p, d, l in (((0.3, -0.45, 1.9), (0.7, 0, 0.8), 1.0), ((-0.3, -0.45, 1.9), (-0.7, 0, 0.8), 1.1), ((0.2, -0.5, 1.5), (0.3, 0, -1), 1.0), ((-0.2, -0.5, 1.5), (-0.4, 0, -1), 1.1), ((0.0, -0.5, 1.4), (0, 0, -1), 0.5), ((0.3, -0.4, 2.2), (0.6, 0, 1), 0.7), ((-0.34, -0.4, 2.2), (-0.7, 0, 1), 0.8),
                    ((-1.2, -0.2, 2.2), (-0.3, 0, -1), 1.1), ((-1.5, -0.3, 1.6), (0.1, -0.6, -0.8), 0.9), ((-1.2, 0.3, 2.2), (-0.3, 0, -1), 0.9), ((1.2, -0.1, 2.0), (0.2, 0, -1), 0.8), ((1.3, -0.3, 1.4), (-0.1, -0.5, -0.8), 0.6), ((0.55, -0.45, 0.9), (0, 0, -1), 0.7), ((-0.55, -0.35, 0.9), (-0.1, 0, -1), 0.7),
                    ((0.1, 0.8, 2.5), (0.1, 0, -1), 1.3), ((-0.3, 0.7, 2.4), (-0.2, 0, -1), 1.2), ((0.06, -0.95, 2.98), (0.2, 0.5, 1), 0.3), ((-0.05, -0.95, 2.95), (-0.3, 0.5, 1), 0.3)):
        q = S.creep(skin, p, d, l, rng, 26, 0.26, 0.004)
        vn.append((q, [0.0095 * (1 - i / 26) ** 0.7 * (0.7 + 0.5 * math.sin(i * 1.3)) + 0.0015 for i in range(26)], SAP, SAP * 0.7))
        for i in (5, 9, 13, 18):
            w = S.creep(skin, q[i], V(*d) + rng.normal(0, 0.9, 3), l * 0.26, rng, 10, 0.4, 0.004)
            vn.append((w, [0.005 * (1 - k / 10) + 0.001 for k in range(10)], SAP, SAP * 0.6))
    obs.append(S.spikes("veins", vn, K.mat("sap"), 6, 2))
    balls = [(e + V(0, 0.02, 0), 0.04, SAP * 1.2) for e in h["eyes"]] + [(h["throat"], 0.13, SAP * 0.45)]
    obs.append(S.eyes("eyes", balls, K.mat("sap"), 16))
    ht = Sdf()
    ht.ell(heart + V(0.02, 0, 0.04), (0.135, 0.12, 0.17), k=0.04, col=SAP)
    ht.ell(heart + V(-0.06, 0, 0.1), (0.1, 0.1, 0.1), k=0.05, col=SAP)
    ht.cone(heart + V(0, 0, 0), heart + V(0.02, 0, -0.2), 0.1, 0.02, k=0.06, col=SAP)
    ht.disp(lambda P: (np.abs(fbm(P, 12, 3) - 0.5)) * -0.06)
    obs.append(S.body("heart", ht, K.mat("sap"), 0.011, 0, lambda P, N, C: lerp(SAP * 0.22, rgb("#b8ff60"), smoothstep(0.35, 0.7, fbm(P, 12, 3))[:, None]), ao=0))
    strings = []
    for j in range(16):
        a = j * math.tau / 16
        e = heart + V(math.cos(a) * 0.26, -0.02 + 0.1 * math.sin(j * 3), math.sin(a) * 0.4)
        strings.append(([heart + V(math.cos(a) * 0.1, -0.03, math.sin(a) * 0.13), lerp(heart, e, 0.6) + V(0, -0.05, 0), e], [0.028, 0.012, 0.03], SAP_D, BARK * 0.5))
    obs.append(S.spikes("strings", strings, K.mat("bark"), 6, 4))
    # ---- moss that hangs and stands, in tufts
    def tufts(P, N):
        k = smoothstep(0.25, 0.8, N[:, 2] + (fbm(P, 3, 3, 7) - 0.5) * 1.2) * (P[:, 2] > 0.75) * (np.linalg.norm(P - h["o"] - V(0, -0.2, -0.15), axis=1) > 0.42)
        return 0.066 * k * (k > 0.35), 0.026
    obs.append(S.fur("moss", body, skin, K.mat("leaf"), lambda P, N: N * 0.2 + V(0, 0, -1) + P * V(0.6, 0.5, 0), tufts, rng, tries=60000, spacing=0.55, lift=0.35, tip=1.5, root=0.5, curl=0.6, thick=0.2, pal=[rgb(c) for c in ("#3d5a1c", "#567a24", "#76963a", "#2f481a", "#8a9c3c")], uv=4))
    ob = S.join("guardian_body", obs)
    ob.data.transform(Matrix.Scale(SIZE, 4))
    # ======== what grows on him, from the kit (metres)
    m = W.M()
    F = lambda p: Vector([float(x) for x in p]) * SIZE  # noqa: E731
    leafy = []

    def bough(start, d, length, r, depth):
        bp = W.path(start, d, length, 6, rr, 0.2, up=0.1)
        L.gnarl(m, rr, bp, r, r * 0.5, "#6a6046", max(6, 4 + depth * 2), 0.8, 0.12)
        if depth == 0:
            leafy.extend([bp[-1], bp[3]])
            return
        for _ in range(rr.randint(2, 3)):
            p, dd = W.point_on(bp, rr.uniform(0.5, 0.97))
            bough(p, (W.rotate_towards(dd, None, rr.uniform(0.4, 0.85), rr) + W.UP * 0.25).normalized(), length * rr.uniform(0.55, 0.72), r * 0.55, depth - 1)
    for p, d, l, r, dp in (((0.36, 0.42, 2.8), (0.5, 0.25, 1), 2.5, 0.42, 3), ((-0.34, 0.45, 2.85), (-0.42, 0.3, 1), 2.8, 0.46, 3), ((0.0, 0.55, 2.75), (0.05, 0.75, 1), 2.4, 0.36, 3), ((0.8, 0.2, 2.6), (0.9, 0.5, 0.9), 1.1, 0.18, 1), ((-0.95, 0.25, 2.5), (-0.8, 0.7, 0.9), 1.0, 0.17, 1)):
        bough(F(p) - Vector(d).normalized() * 0.3, d, l, r, dp)
    cc = sum(leafy, Vector()) / len(leafy)
    for c in leafy:
        for _ in range(9):
            p = c + W.rand_unit(rr) * rr.uniform(0.1, 0.9)
            out = W.foliage_normal(p, cc, squash=0.8)
            dd = (out * 0.6 + W.UP * 0.35 + W.rand_unit(rr) * 0.6).normalized()
            size = rr.uniform(0.85, 1.35)
            col = W.mulc(W.leafc(rr.choice(["green", "deep", "deep", "olive", "yellow"]), rr), W.crown_ao(p, cc, 4.0, 0.55) * 1.15)
            W.card(m, p - dd * size * 0.45, dd, W.rand_unit(rr), size, size, rr.choice(["broadleaf", "broadleaf", "broadleaf_round"]), col, normal=out, segs=1, face=W.facing(out, rr))
    # Ivy and ferns on shoulders, arms and back.
    for x, y, z, sp_, n in ((0.55, -0.3, 2.62, 0.5, 8), (-0.55, -0.3, 2.66, 0.5, 8), (1.15, 0.0, 2.05, 0.3, 6), (-1.3, 0.0, 2.2, 0.4, 7), (0.0, 0.7, 2.6, 0.8, 12), (1.3, -0.1, 1.5, 0.25, 4), (-1.45, -0.3, 1.5, 0.3, 5)):
        for _ in range(n):
            a = F(skin.tree.find_nearest(Vector((x, y * 1.4, z + 0.15)) + Vector([float(q) for q in rng.normal(0, 0.16, 3)]))[0])
            L_ = rr.uniform(0.7, 1.6)
            W.card(m, a, (rr.uniform(-0.15, 0.15), rr.uniform(-0.15, 0.15), -1), W.rand_unit(rr), L_, L_ * 0.55, rr.choice(["ivy", "ivy", "fern"]), W.leafc(rr.choice(["deep", "fern", "olive"]), rr), normal=(Vector((x, y, 0.6))).normalized(), segs=2, face=W.facing(Vector((x, y, 0.3)).normalized(), rr))
    L.greens(m, rr, [F(skin.hit(V(x, y, 2.3), V(0, 0, 1), 1.2)) for x, y in ((0.6, 0.1), (-0.65, 0.15), (0.35, 0.3), (-0.95, 0.1), (0.2, 0.6))])
    # Stones of the shrine, grown into the left shoulder; their old signs still burn teal.
    k0 = len(m.faces)
    R.carved(m, rr, (0.34, 0.24, 0.62), F((0.74, 0.12, 2.68)), L.rot(0.1, 0.42, 0.25), 2, 0.6, 0.2)
    R.carved(m, rr, (0.22, 0.2, 0.4), F((0.95, -0.02, 2.5)), L.rot(0.35, 0.75, -0.3), 1, 0.6, 0.2)
    R.carved(m, rr, (0.26, 0.2, 0.42), F((0.35, 0.5, 2.72)), L.rot(-0.5, 0.2, 0.6), 1, 0.6, 0.2)
    # Glowing caps and hanging pods.
    for x, y, z, dx, dy, dz in ((-0.8, 0.1, 2.45, -0.3, -0.5, 1), (0.5, -0.1, 2.45, 0.1, -0.8, 1), (-0.3, 0.3, 2.5, -0.4, 0.9, 0.8), (-1.4, 0.0, 1.65, -1, 0.1, 0.5), (0.5, 0.0, 0.75, 1, -0.3, 0.3)):
        p = skin.hit(V(x, y, z), nrm(V(dx, dy, dz)), 0.8)
        for j in range(5):
            b = F(skin.tree.find_nearest(Vector([float(q) for q in p]) + W.rand_unit(rr) * 0.14)[0])
            g = rr.uniform(0.07, 0.15)
            t = b + Vector((rr.uniform(-0.06, 0.06), rr.uniform(-0.06, 0.06), g * 1.6))
            W.tube(m, [b - W.UP * 0.12, (b + t) / 2, t], [g * 0.24, g * 0.2, g * 0.18], "detail", sides=6, colfn=lambda f, th, co: W.C("#c4cfa0"))
            R.ball(m, t, g, W.C("#2c8a20"), "glow_cap_green", 0.6, 2, W.C("#8cff50"))
    for j in range(9):
        c = leafy[rr.randrange(len(leafy))]
        l = rr.uniform(0.8, 1.9)
        L.rope(m, c, c - W.UP * l, 0.014, 0)
        R.ball(m, c - W.UP * (l + 0.09), 0.085, W.C("#48c428"), "glow_sap", 1.5, 2)
    extra = m.object("guardian_growth", bpy.context.scene.collection)
    return ob, extra


R.OWN["glow_cap_green"] = ("detail", False, 0.0, 0.45, "#43d82c", 0.9)


def bark_skin():
    """The kit's own bark, with its grooves pressed in."""
    if "root_bark" in bpy.data.materials:
        return bpy.data.materials["root_bark"]
    m = W.material("bark_dead").copy()
    m.name = "root_bark"
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.8
    bump.inputs["Distance"].default_value = 0.05
    nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def green_light(at, r, power, col=(0.3, 1.0, 0.2)):
    l = bpy.data.lights.new("sap", "POINT")
    l.energy, l.color, l.shadow_soft_size = power, col, r
    o = bpy.data.objects.new("sap", l)
    o.location = at
    bpy.context.scene.collection.objects.link(o)
    return o


def hero(at, yaw=0.0):
    """The wanderer, for scale."""
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(K.ROOT, "assets/source_models/hero/wanderer.gltf"))
    new = [o for o in bpy.data.objects if o not in old]
    for o in new:
        if o.animation_data:
            o.animation_data_clear()
        if o.parent is None:
            o.rotation_mode = "XYZ"
            o.location = at
            o.rotation_euler[2] += math.radians(yaw)
    return new


VIEWS = {"front": (-24, 5, 4.9, 25, 62), "side": (-72, 8, 4.9, 25, 62), "back": (150, 14, 4.9, 25, 62), "face": (-20, -2, 5.0, 10.5, 60)}


def main():
    args = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:] if "=" in a)
    out, size = args["look"], int(args.get("size", 1400))
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    t = time.time()
    obs = guardian()
    for o in obs:
        o.data.calc_loop_triangles()
        print("GUARDIAN", o.name, len(o.data.loop_triangles), [round(x, 2) for x in o.dimensions], "%.0f s" % (time.time() - t))
    green_light((0, -0.95 * SIZE, 1.86 * SIZE), 0.2, 160)
    green_light((0, -1.15 * SIZE, 2.5 * SIZE), 0.1, 25)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "guardian.blend"))
    sc, cam = K.studio((size, int(size * 1.0)), 64, True, 3.6, (0, 0, 4))
    sc.view_settings.exposure = 0.9
    K.area("crown", (3, -7, 15), (0, 1.5, 8), 5, 2600, (0.8, 0.9, 1))
    hero((2.6, -3.4, 0), 10)
    for v in args.get("views", "front,side,back,face").split(","):
        yaw, pitch, z, d, lens = VIEWS[v]
        K.shoot(sc, cam, os.path.join(out, "guardian_%s.png" % v), (0, 0 if v != "face" else -1.2, z), yaw, pitch, d, lens)


if __name__ == "__main__":
    main()

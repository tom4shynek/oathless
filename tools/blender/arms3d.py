"""Weapons, arrows and shields of the forest (Content Bible, chapter 6), sculpted and baked like the creatures
(Blender, headless).

Grip = origin, the weapon runs up +Z (Godot +Y), its edge looks to -Y (Godot +Z). A bow's string is on the
+Y side, a shield's face looks to -Y with its handle at the origin, an arrow points up with its middle there.

Run:
  Blender -b --factory-startup --python tools/blender/arms3d.py -- [only=iron_sword,wooden_bow] [look=/dir]
    -> assets/source_models/weapons/<item id>.gltf + textures/;  look = check pictures only, nothing exported
"""
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import creatures as C  # noqa: E402
import creatures_game as G  # noqa: E402
import sculpt as S  # noqa: E402
from creatures import mat, mix  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, noise, nrm, rgb, rot, smoothstep as ss  # noqa: E402

OUT = os.path.join(C.ROOT, "assets", "source_models", "weapons")
C.MATS["steel"] = ("none", 0.36, 0.92, 0.0, False)
C.MATS["stone"] = ("skin", 0.8, 0.0, 0.0, False)
C.MATS["glass"] = ("none", 0.15, 0.0, 0.0, False)

IRON, STEEL, RUST = rgb("#4c4b4b"), rgb("#8d8f90"), rgb("#5a3018")
COPPER, VERDI = rgb("#96604a"), rgb("#4c8a78")
BRASS, BONE, BONE_D = rgb("#94743a"), rgb("#c9b891"), rgb("#6a553a")
LE, LE_D, LE_L = rgb("#4a3020"), rgb("#26180f"), rgb("#7a5230")
WOOD, WOOD_D, WOOD_L, BARK = rgb("#6b4c32"), rgb("#33241a"), rgb("#9c7a54"), rgb("#3c3026")
FIBRE, FLINT, ROCK = rgb("#93825a"), rgb("#2e3034"), rgb("#6c6f70")
RUNE, RUNE_L = rgb("#128a70"), rgb("#4fd6b0")
VIOLET, VIOLET_L = rgb("#4a2aa0"), rgb("#9a7af0")
POISON = rgb("#5fae22")
MOSS, LEAF, LEAF_D = rgb("#5c6e30"), rgb("#6f8f3c"), rgb("#2f4420")


# ------------------------------------------------------------------ parts

class Loc:
    """Draws into a field in a local frame: origin o, rotation R, scale k."""

    def __init__(self, s, o=(0, 0, 0), R=None, k=1.0):
        self.s, self.o, self.R, self.k = s, V(*o), np.eye(3, dtype=np.float32) if R is None else np.array(R, np.float32), k

    def p(self, q):
        return self.o + self.R @ (V(*q) * self.k)

    def ell(self, c, r, R=None, k=0.03, sym=False, **kw):
        r = np.array([r] * 3 if np.isscalar(r) else r) * self.k
        for sx in ((1, -1) if sym else (1,)):
            M = np.eye(3) if R is None else np.array(R)
            if sx < 0:
                F_ = np.diag([-1.0, 1, 1])
                M = F_ @ M @ F_
            self.s.ell(self.p(V(sx * c[0], c[1], c[2])), r, self.R @ M, k=k * self.k, **kw)
        return self

    def cone(self, a, b, ra, rb=None, k=0.03, sym=False, squash=None, **kw):
        for sx in ((1, -1) if sym else (1,)):
            sq = None if squash is None else (self.R @ (V(*squash[0]) * V(sx, 1, 1)), squash[1])
            self.s.cone(self.p(V(sx * a[0], a[1], a[2])), self.p(V(sx * b[0], b[1], b[2])), ra * self.k, None if rb is None else rb * self.k, k=k * self.k, squash=sq, **kw)
        return self

    def chain(self, pts, radii, k=0.03, sym=False, **kw):
        for sx in ((1, -1) if sym else (1,)):
            self.s.chain([tuple(self.p(V(sx * q[0], q[1], q[2]))) for q in pts], [r * self.k for r in radii], k=k * self.k, **kw)
        return self

    def box(self, c, h, R=None, k=0.02, round=0.01, **kw):
        self.s.box(self.p(c), np.array(h) * self.k, self.R @ (np.eye(3) if R is None else np.array(R)), k=k * self.k, round=round * self.k, **kw)
        return self


def frame(d, up=(0, 0, 1)):
    """Rotation whose z runs along d."""
    z = nrm(V(*d))
    x = np.cross(V(*up), z)
    if np.linalg.norm(x) < 1e-3:
        x = np.cross(V(0, 1, 0), z)
    x = nrm(x)
    return np.stack([x, np.cross(z, x), z], 1)


def lash(s, a, b, r, col, pitch=0.009, amp=0.0022, rb=None, flat=1.0, k=0.003, cross=False):
    """Cord or strap wound round a stick from a to b; flat < 1 narrows it sideways (x)."""
    a, b = V(*a), V(*b)
    L = float(np.linalg.norm(b - a))
    M = frame(b - a)
    rb = r if rb is None else rb

    def fn(P):
        q = (P - a) @ M
        x = q[..., 0] / flat
        rho, th = np.sqrt(x * x + q[..., 1] ** 2), np.arctan2(q[..., 1], x) / (2 * math.pi)
        w = np.abs(np.sin(math.pi * (q[..., 2] / pitch + th))) ** 0.6
        if cross:
            w = np.maximum(w, np.abs(np.sin(math.pi * (q[..., 2] / pitch - th))) ** 0.6)
        R_ = lerp(r, rb, np.clip(q[..., 2] / L, 0, 1)) + amp * (w - 0.5)
        return np.maximum((rho - R_) * 0.8 * min(flat, 1), np.abs(q[..., 2] - L / 2) - L / 2)
    m = max(r, rb) + amp + 0.004
    s.fn(fn, np.minimum(a, b) - m, np.maximum(a, b) + m, k=k, col=col)
    return s


def wear(amount=0.45, f=18, dark=0.5):
    """Dirt in patches and a little light and dark."""
    def paint(P, N, c):
        n = fbm(P, f, 4, 3)
        return mix(c, c * dark * np.array([1, 0.94, 0.86]), ss(0.42, 0.72, n) * amount) * (0.74 + 0.52 * fbm(P, f * 3.1, 3, 7))[:, None]
    return paint


def blade(name, z0, z1, width, thick, vox=0.0019, tris=26000, centre=None, back=None, fuller=None, rib=None, nick=0.0016, col=STEEL, flat=0.0, m="steel",
          paint=None, rust=0.35, cut=None, carve=None, power=1.0, edge=0.2):
    """A blade in the yz plane. width(z) = edge side, back(z) = other side (default the same), thick(t) with
    t = 0..1 along it. fuller / rib = (half width, depth, from t, to t). carve(P, u) -> extra depth."""
    back = back or width
    mid = centre or (lambda z: z * 0)

    def parts(P):
        z = np.clip(P[..., 2], z0, z1)
        t = (z - z0) / (z1 - z0)
        y = P[..., 1] - mid(z)
        n = np.maximum(0, noise(P * V(0, 1, 1), 55, 5) - 0.62) * nick * 8 + (noise(P * V(0, 0.3, 1), 22, 9) - 0.5) * nick * (0.4 if m == "steel" else 1)
        W = np.where(y < 0, width(z), back(z)) - n
        u = np.abs(y) / np.maximum(W, 1e-4)
        return t, y, np.maximum(W, 1e-4), u

    def fn(P):
        t, y, W, u = parts(P)
        T = thick(t)
        body = np.clip((1 - np.clip(u, 0, 1)) / max(1 - flat, 1e-3), 0, 1) ** power
        th = 0.0009 + (T - 0.0009) * body
        for q, sg in ((fuller, -1), (rib, 1)):
            if q:
                g = ss(q[0], q[0] * 0.45, np.abs(y)) * ss(q[2], q[2] + 0.05, t) * ss(q[3] + 0.05, q[3], t)
                th = th + sg * q[1] * g
        if carve:
            th = th - carve(P, u)
        d = np.maximum((np.abs(P[..., 0]) - th) * 0.9, (np.abs(y) - W) * 0.6)
        d = np.maximum(d, np.maximum(z0 - P[..., 2], P[..., 2] - z1))
        return d if cut is None else np.maximum(d, cut(P))
    zs = np.linspace(z0, z1, 60)
    w = max(float(np.max(width(zs) - mid(zs))), float(np.max(back(zs) + mid(zs)))) + 0.004
    s = Sdf()
    s.fn(fn, (-0.02, -w, z0 - 0.002), (0.02, w, z1 + 0.002), k=0.001, col=col)

    def coat(P, N, c):
        t, y, W, u = parts(P)
        n = fbm(P, 16, 4, 2)
        c = c * (0.78 + 0.28 * fbm(P * V(1, 1, 0.6), 45, 3, 4))[:, None]
        if m == "steel":
            c = mix(c, RUST * 0.8, ss(0.5, 0.75, n + 0.12 * (1 - t)) * rust)
            c = mix(c, np.clip(col * 1.7, 0, 0.8), ss(1 - edge, 1 - edge * 0.4, u) * 0.75)
            c = mix(c, col * 0.35, ss(0.12, 0.0, t) * 0.6)
        return paint(P, c, t, y, u) if paint else c
    return S.body(name, s, mat(m), vox, tris, coat, uv=2.5 if m == "steel" else 7, ao=0.3)


def lenses(name, items, kind="leaf"):
    """Thin solids: leaves, feathers, ribbons. Items: (points, half widths, face direction, base colour, tip colour[, thickness])."""
    Vt, Fc, Ct = [], [], []
    for it in items:
        pts, w, nd, c0, c1 = it[:5]
        th = it[5] if len(it) > 5 else 0.0012
        p = np.array(pts, np.float32)
        t = nrm(np.gradient(p, axis=0))
        sd = nrm(np.cross(t, np.broadcast_to(V(*nd), p.shape)))
        n = nrm(np.cross(sd, t))
        b0, m = len(Vt), len(p)
        for i in range(m):
            f = i / (m - 1)
            c = lerp(np.array(c0), np.array(c1), f)
            for q, k in ((p[i] - sd[i] * w[i], 0.82), (p[i] + n[i] * th, 1.18), (p[i] + sd[i] * w[i], 0.9), (p[i] - n[i] * th, 0.8)):
                Vt.append(q)
                Ct.append(c * k)
        for i in range(m - 1):
            for k in range(4):
                a, b = b0 + i * 4 + k, b0 + i * 4 + (k + 1) % 4
                Fc += [(a, b, b + 4), (a, b + 4, a + 4)]
        Fc += [(b0, b0 + 2, b0 + 1), (b0, b0 + 3, b0 + 2)]
        e = b0 + (m - 1) * 4
        Fc += [(e, e + 1, e + 2), (e, e + 2, e + 3)]
    Vt, Fc = np.array(Vt, np.float32), np.array(Fc)
    ob = S.to_object(name, Vt, Fc, mat(kind), np.clip(np.array(Ct, np.float32), 0, 1), Vt[:, :2] * 8, smooth=False)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def arc(a, d, n, L, bend=(0, 0, 0), steps=7):
    a, d, bend = V(*a), nrm(V(*d)), V(*bend)
    return [a + d * L * t + bend * t * t for t in np.linspace(0, 1, steps)]


def leaf(a, d, face, L, w, c0=LEAF_D, c1=LEAF, bend=(0, 0, 0)):
    t = np.linspace(0, 1, 7)
    return (arc(a, d, face, L, bend), w * np.sin(math.pi * np.clip(t, 0, 1) ** 0.75) * 0.95 + 0.0006, face, c0, c1)


def feather(a, d, face, L, w, c0, c1, bend=(0, 0, 0), seed=0):
    t = np.linspace(0, 1, 13)
    g = np.random.default_rng(seed)
    q = ss(0.0, 0.2, t) * (1 - ss(0.72, 1.0, t) * 0.9)
    q = q * np.where(g.random(13) < 0.2, 0.78, 1.0)
    return (arc(a, d, face, L, bend, 13), w * q + 0.0008, face, c0, c1, 0.0009)


def crystal(name, items, kind="glow"):
    """Six-sided shards: (foot, direction, length, radius, dark, light)."""
    Vt, Fc, Ct = [], [], []
    g = np.random.default_rng(len(items))
    for a, d, L, r, c0, c1 in items:
        M = frame(d)
        b, turn, a = len(Vt), g.uniform(0, 6), V(*a)
        for z, k, f in ((-0.1, 0.5, 0.0), (0.12, 0.95, 0.15), (0.68, 1.0, 0.6)):
            for i in range(6):
                an = turn + i * math.pi / 3
                Vt.append(a + M @ V(math.cos(an) * r * k, math.sin(an) * r * k, L * (z + (g.uniform(-0.07, 0.07) if z > 0.5 else 0))))
                Ct.append(lerp(c0, c1, f) * g.uniform(0.75, 1.15))
        Vt.append(a + M @ V(g.uniform(-0.3, 0.3) * r, g.uniform(-0.3, 0.3) * r, L))
        Ct.append(c1)
        for j in (0, 6):
            for i in range(6):
                p, q = b + j + i, b + j + (i + 1) % 6
                Fc += [(p, q, q + 6), (p, q + 6, p + 6)]
        Fc += [(b + 12 + i, b + 12 + (i + 1) % 6, b + 18) for i in range(6)]
    Vt = np.array(Vt, np.float32)
    Fc = np.array(Fc)
    v = Vt[Fc].reshape(-1, 3)  # own corners: flat, glittering faces
    return S.to_object(name, v, np.arange(len(v)).reshape(-1, 3), mat(kind), np.clip(np.array(Ct, np.float32)[Fc].reshape(-1, 3), 0, 1), v[:, :2] * 5, smooth=False)


def helix(z0, z1, r, turns, phase=0.0, n=14, sx=1.0, centre=lambda z: (0, 0)):
    out = []
    for i in range(n):
        t = i / (n - 1)
        a, z = phase + turns * 2 * math.pi * t, lerp(z0, z1, t)
        q = r(t) if callable(r) else r
        c = centre(z)
        out.append((c[0] + math.cos(a) * q * sx, c[1] + math.sin(a) * q, z))
    return out


def runes(s, pts, size, normal_x=1, depth=0.0016, seed=1, mode="+", col=RUNE_L, spread=(0, 1, 0), rad=0.0011):
    """Our own signs (a stem with strokes) as little ridges or grooves, on the faces looking along x."""
    g = np.random.default_rng(seed)
    e = V(*spread)
    for p in pts:
        p = V(*p)
        lines = [((0, -1), (0, 1))]
        for _ in range(g.integers(2, 4)):
            y, x = g.choice([-0.7, -0.15, 0.4, 0.8]), g.choice([-0.75, 0.75])
            lines.append(((0, y), (x, y + g.choice([-0.5, 0.5]))))
        for a, b in lines:
            A, B = p + e * a[0] * size + V(0, 0, a[1] * size), p + e * b[0] * size + V(0, 0, b[1] * size)
            s.cone(A, B, rad, k=0.0005, col=col, mode=mode)
    return s


def wolf_head(L, col, dark, pale=None, ears=True):
    """Snarling wolf in a local frame: nose along -Y, 0.3 units long."""
    pale = col if pale is None else pale
    L.ell((0, 0, 0), (0.094, 0.115, 0.083), k=0.04, col=col)
    L.ell((0.062, 0.015, -0.035), (0.042, 0.075, 0.05), k=0.04, col=pale, sym=True)
    L.cone((0, -0.07, 0.0), (0, -0.245, -0.028), 0.06, 0.04, k=0.03, col=col)
    L.cone((0, -0.09, -0.012), (0, -0.245, -0.048), 0.05, 0.033, k=0.02, col=pale)
    L.cone((0.018, -0.1, 0.048), (0.07, -0.03, 0.062), 0.018, 0.022, k=0.015, col=dark, sym=True)
    L.ell((0, -0.28, -0.008), (0.029, 0.022, 0.022), k=0.008, col=dark)
    L.ell((0.05, -0.1, 0.022), (0.021, 0.024, 0.016), k=0.012, mode="-", sym=True)
    L.box((0, -0.2, -0.088), (0.06, 0.115, 0.02), rot(x=9), k=0.008, mode="-")
    L.cone((0, -0.03, -0.07), (0, -0.215, -0.125), 0.042, 0.022, k=0.02, col=pale)
    if ears:
        L.cone((0.056, 0.02, 0.06), (0.088, 0.04, 0.2), 0.044, 0.008, k=0.02, col=dark, sym=True, squash=((0, 1, 0), 0.5))
        L.cone((0.06, -0.01, 0.075), (0.085, 0.016, 0.175), 0.024, 0.003, k=0.008, sym=True, mode="-")
    return L


def teeth(L, c0=BONE_D, c1=BONE):
    out = []
    for sx in (-1, 1):
        for x, y, z, l in ((0.026, -0.235, -0.07, -0.042), (0.034, -0.2, -0.066, -0.02), (0.038, -0.17, -0.064, -0.018), (0.04, -0.14, -0.062, -0.016), (0.018, -0.205, -0.107, 0.034), (0.028, -0.17, -0.1, 0.016)):
            out.append(([L.p((sx * x, y, z)), L.p((sx * x, y - 0.004, z + l * 0.5)), L.p((sx * x, y + 0.002, z + l))], [0.0072 * L.k, 0.005 * L.k, 0.0006], c0, c1))
    return out


def pointed(z0, z1, w, w1=None, tip=0.16, belly=None):
    """Half width of a blade: from w at z0 to w1 before the point. belly = (t, extra)."""
    w1 = w if w1 is None else w1

    def f(z):
        t = np.clip((z - z0) / (z1 - z0), 0, 1)
        v = lerp(w, w1, t / (1 - tip))
        if belly:
            v = v + belly[1] * np.exp(-((t - belly[0]) / belly[2]) ** 2)
        return np.where(t > 1 - tip, lerp(w, w1, 1) * 1.0 * np.sqrt(np.clip((1 - t) / tip, 0, 1)) ** 1.35 + (0 if not belly else belly[1] * np.exp(-((t - belly[0]) / belly[2]) ** 2) * np.clip((1 - t) / tip, 0, 1)), v)
    return f


# ------------------------------------------------------------------ swords

def wooden_sword():
    """Carved from one split oak root: a fire-hardened edge, a guard of two living twigs."""
    def burnt(P, c, t, y, u):
        n = fbm(P, 24, 3, 5)
        c = c * (0.6 + 0.7 * fbm(P * V(1, 1, 0.12), 85, 3, 1))[:, None]
        c = mix(c, rgb("#15100c"), ss(0.55, 0.95, u + (n - 0.5) * 0.55 + t * 0.18) * 0.92)
        return mix(c, rgb("#8a3c14"), ss(0.46, 0.6, u + (n - 0.5) * 0.55) * ss(0.8, 0.64, u + (n - 0.5) * 0.55) * 0.35)
    sway = lambda z: 0.012 * np.sin((z - 0.07) * 5.5)  # noqa: E731
    notch = lambda P, u: 0.004 * ss(0.0022, 0.0008, np.abs(np.mod(P[..., 2] + np.abs(P[..., 1] - sway(P[..., 2])) * 0.8, 0.034) - 0.017)) * (P[..., 2] > 0.14) * (P[..., 2] < 0.42) * (u < 0.5)  # noqa: E731
    out = [blade("blade", 0.07, 0.8, pointed(0.07, 0.8, 0.029, 0.034, 0.2), lambda t: 0.0115 - 0.004 * t, centre=sway, flat=0.35, power=0.8, col=WOOD_L, m="wood", paint=burnt, carve=notch, nick=0.003, vox=0.0022)]
    s = Sdf()
    s.chain([(0, 0.004, -0.125), (0.0, 0.0, -0.05), (0, 0.002, 0.04), (0, 0, 0.1)], [0.021, 0.0155, 0.0165, 0.022], k=0.01, col=WOOD, squash=((1, 0, 0), 0.85))
    s.ell((0.004, 0.006, -0.135), (0.024, 0.027, 0.02), k=0.012, col=WOOD_D)
    s.chain([(0, -0.015, 0.075), (0.004, -0.06, 0.082), (-0.004, -0.095, 0.108), (0, -0.112, 0.15)], [0.016, 0.0115, 0.009, 0.004], k=0.012, col=BARK)
    s.chain([(0, 0.015, 0.078), (-0.005, 0.055, 0.074), (0.004, 0.092, 0.093), (0.006, 0.1, 0.125)], [0.016, 0.012, 0.009, 0.0045], k=0.012, col=BARK)
    s.cone((0.004, 0.06, 0.076), (0.012, 0.075, 0.05), 0.007, 0.003, k=0.006, col=BARK)
    s.disp(lambda P: (fbm(P * V(1, 1, 0.3), 60, 3) - 0.5) * 0.004)
    out.append(S.body("hilt", s, mat("wood"), 0.0022, 9000, wear(), uv=6))
    w = lash(Sdf(), (0, 0, -0.095), (0, 0, 0.055), 0.0195, FIBRE, 0.0085, 0.003)
    lash(w, (0, 0, 0.088), (0, 0, 0.112), 0.0265, FIBRE, 0.0075, 0.003, flat=0.75)
    out.append(S.body("fibre", w, mat("cloth"), 0.0018, 9000, wear(0.5, 30), uv=8))
    out.append(lenses("sprout", [leaf((0, -0.11, 0.148), (0.3, -0.5, 1), (1, 0.2, 0), 0.052, 0.014, bend=(0.005, -0.012, 0)), leaf((0, -0.1, 0.12), (-0.5, -1, 0.3), (0.2, 0, 1), 0.042, 0.012, bend=(0, 0, -0.01)),
                                 leaf((0.006, 0.1, 0.123), (0.4, 0.5, 1), (1, -0.2, 0), 0.045, 0.012, bend=(0.004, 0.012, 0))]))
    return out


def stone_sword():
    """A slab of dark flint knapped to a toothed leaf, bound into a cleft ash handle."""
    def facets(P):  # shell-shaped chips marching along both edges
        y, z = P[..., 1], P[..., 2]
        a = noise(np.stack([np.sign(P[..., 0]) * 3, np.floor(z * 46 + np.abs(y) * 22), np.sign(y) * 5], -1), 1.7, 3)
        f = np.mod(z * 46 + np.abs(y) * 22 + a * 0.4, 1.0)
        return 0.0034 * np.sin(math.pi * f) * ss(0.008, 0.02, np.abs(y)) + 0.0016 * noise(P, 90, 1)
    teeth_ = lambda f: (lambda z: f(z) - 0.0045 * np.abs(np.sin(z * 46 * math.pi / 1.0)))  # noqa: E731
    w = teeth_(pointed(0.09, 0.72, 0.034, 0.046, 0.3))

    def paint(P, c, t, y, u):
        n = fbm(P, 12, 4, 2)
        c = mix(c, rgb("#555a5c"), ss(0.45, 0.7, n) * 0.6)
        c = mix(c, rgb("#8d7a5c"), ss(0.66, 0.8, fbm(P, 9, 3, 8)) * 0.4)
        return mix(c, rgb("#a9adac"), ss(0.75, 1.0, u) * 0.55)
    out = [blade("blade", 0.06, 0.72, w, lambda t: 0.0165 - 0.006 * t, flat=0.1, power=0.75, col=FLINT * 1.4, m="stone", paint=paint, carve=lambda P, u: facets(P), nick=0.002, vox=0.0022)]
    s = Sdf()
    s.chain([(0, 0, -0.14), (0, 0, -0.04), (0, 0, 0.06)], [0.021, 0.0165, 0.019], k=0.01, col=WOOD, squash=((1, 0, 0), 0.9))
    for x in (-1, 1):
        s.chain([(x * 0.008, 0, 0.04), (x * 0.0235, 0, 0.1), (x * 0.021, 0, 0.2)], [0.017, 0.0145, 0.006], k=0.01, col=WOOD, squash=((1, 0, 0), 0.6))
    s.ell((0, 0, -0.15), (0.027, 0.031, 0.023), k=0.008, col=ROCK)
    s.disp(lambda P: (fbm(P * V(1, 1, 0.3), 55, 3) - 0.5) * 0.0045)
    out.append(S.body("hilt", s, mat("wood"), 0.0022, 9000, wear(0.6), uv=6))
    w = lash(Sdf(), (0, 0, -0.085), (0, 0, 0.05), 0.0205, LE, 0.012, 0.0026)
    lash(w, (0, 0, 0.075), (0, 0, 0.15), 0.0385, FIBRE, 0.0105, 0.004, rb=0.04, flat=0.66, cross=True)
    lash(w, (0, 0, -0.142), (0, 0, -0.118), 0.0245, FIBRE, 0.007, 0.003)
    out.append(S.body("binding", w, mat("cloth"), 0.0019, 11000, wear(0.5, 30), uv=8))
    out.append(lenses("feathers", [feather((0.02, 0.026, 0.09), (0.15, 0.5, -1), (1, 0, 0.1), 0.12, 0.013, rgb("#4a4038"), rgb("#b8a68a"), (0, 0.02, 0), 2),
                                   feather((0.022, 0.018, 0.09), (0.2, 0.22, -1), (1, 0, 0.1), 0.1, 0.012, rgb("#3a322c"), rgb("#8e7c66"), (0, 0.012, 0), 5)]))
    return out


def verdigris(strength=0.75, f=20):
    def paint(P, c, *a):
        n = fbm(P, f, 4, 6)
        c = mix(c, COPPER * 0.35, ss(0.4, 0.62, fbm(P, 11, 3, 2)) * 0.6)
        return mix(c, VERDI * (0.7 + 0.5 * noise(P, 60))[..., None], ss(0.52, 0.68, n) * strength)
    return paint


def scroll(s, o, sy, r, col, rad, turns=1.6, k=0.002):
    """Spiral volute in the yz plane."""
    pts = []
    for i in range(16):
        t = i / 15
        a, q = math.pi * 0.5 + sy * turns * 2 * math.pi * t, r * (1 - 0.8 * t)
        pts.append((o[0], o[1] + math.cos(a) * q, o[2] + math.sin(a) * q - r))
    s.chain(pts, [rad * (1 - 0.3 * i / 15) for i in range(16)], n=2, k=k, col=col)


def copper_sword():
    """Leaf-shaped, ribbed and gone green, with a pommel of two great spirals."""
    w = pointed(0.075, 0.78, 0.019, 0.024, 0.22, (0.62, 0.016, 0.24))

    def lines(P, u):
        y = np.abs(P[..., 1])
        return 0.0011 * ss(0.0014, 0.0006, np.abs(u * 0.03 - 0.0165)) + 0.0011 * ss(0.0014, 0.0006, np.abs(u * 0.03 - 0.0205)) * (y > 0)
    out = [blade("blade", 0.075, 0.78, w, lambda t: 0.0058 - 0.0018 * t, rib=(0.0075, 0.0035, 0.0, 0.9), carve=lines, col=COPPER * 1.25, m="steel", rust=0, paint=verdigris(0.7), nick=0.0013)]
    s = Sdf()
    s.chain([(0, 0, -0.075), (0, 0, 0.0), (0, 0, 0.07)], [0.013, 0.0165, 0.014], k=0.006, col=COPPER)
    s.fn(lambda P: np.maximum(np.abs(P[..., 0]) - 0.0135, np.sqrt((P[..., 1] / 1.15) ** 2 + (P[..., 2] - 0.058) ** 2) - 0.042) * 0.8, (-0.015, -0.06, 0.05), (0.015, 0.06, 0.105), k=0.006, col=COPPER)
    s.ell((0, 0, 0.122), (0.03, 0.026, 0.024), k=0.003, mode="-")
    for sy in (-1, 1):
        s.cone((0, 0, -0.07), (0, sy * 0.03, -0.079), 0.0125, 0.009, k=0.006, col=COPPER)
        scroll(s, (0, sy * 0.036, -0.074), -sy, 0.031, COPPER, 0.0062)
        for z in (0.052, 0.07, 0.086):
            s.ell((0, sy * (0.022 + (z < 0.08) * 0.008), z), (0.0165, 0.0048, 0.0048), k=0.002, col=BRASS)
    for z in (-0.045, -0.03, 0.028, 0.042):
        s.ell((0, 0, z), (0.0185, 0.0185, 0.0035), k=0.002, col=BRASS)
    out.append(S.body("hilt", s, mat("metal"), 0.0017, 20000, lambda P, N, c: verdigris(0.8, 24)(P, c * (0.75 + 0.4 * noise(P, 40))[:, None]), uv=7, ao=0.75))
    out.append(S.body("grip", lash(Sdf(), (0, 0, -0.027), (0, 0, 0.026), 0.0185, LE, 0.0072, 0.0022), mat("leather"), 0.0017, 6000, wear(0.5, 30), uv=8))
    return out


def iron_sword():
    """The forester's sword: a broad fullered blade held in a wolf's jaws, its guard two bent fangs."""
    w = pointed(0.1, 0.9, 0.0285, 0.0215, 0.16)

    def weld(P, c, t, y, u):  # twisted bars in the fuller, as old smiths made them
        q = np.sin((P[:, 2] * 1.0 + np.abs(np.sin(P[:, 1] * 260)) * 0.02 + noise(P, 22, 3) * 0.02) * 330)
        c = mix(c, c * 0.5, ss(0.0, 0.5, q) * ss(0.36, 0.26, u) * 0.75)
        return c
    out = [blade("blade", 0.07, 0.9, w, lambda t: 0.0062 - 0.0022 * t, fuller=(0.0105, 0.0032, 0.0, 0.74), paint=weld, col=STEEL, rust=0.3)]
    s = Sdf()
    s.chain([(0, 0, -0.12), (0, 0, 0.05)], [0.0125, 0.0125], col=IRON, k=0.004)
    s.box((0, 0, 0.068), (0.0155, 0.036, 0.0125), round=0.005, k=0.006, col=IRON)
    fangs = []
    for sy in (-1, 1):  # two snarling wolves look out to both sides
        H_ = Loc(s, (0, sy * 0.05, 0.074), rot(z=0 if sy < 0 else 180) @ rot(x=-14), 0.265)
        wolf_head(H_, IRON * 1.3, IRON * 0.8)
        fangs += teeth(H_, IRON, STEEL * 1.2)
        for y in (0.024, 0.03):
            s.ell((0, sy * y, 0.069), (0.018, 0.0022, 0.0165), k=0.0015, col=BRASS)
    # Lobed pommel.
    s.ell((0, 0, -0.118), (0.0155, 0.032, 0.0085), k=0.003, col=BRASS)
    for y, r in ((0, 0.0215), (0.0215, 0.0145), (-0.0215, 0.0145)):
        s.ell((0, y, -0.132), (0.0145, r * 0.75, r), k=0.0025, col=IRON * 1.15)
    out.append(S.body("hilt", s, mat("metal"), 0.0016, 30000, wear(0.5, 26, 0.45), uv=7, ao=0.8, width=0.003))
    out.append(S.spikes("fangs", fangs, mat("metal"), seg=5, steps=2))
    g = lash(Sdf(), (0, 0, -0.11), (0, 0, 0.046), 0.0178, LE, 0.0125, 0.002, flat=0.86, k=0.002)
    lash(g, (0, 0, -0.004), (0, 0, 0.006), 0.0196, BRASS, 0.0034, 0.0012, flat=0.86, k=0.001)
    out.append(S.body("grip", g, mat("leather"), 0.0017, 9000, wear(0.5, 28), uv=8))
    return out


def forestblade():
    """The iron sword the forest took back: ancient roots grip a notched blade and its runes are awake."""
    base = pointed(0.1, 0.96, 0.029, 0.03, 0.24, (0.7, 0.011, 0.16))

    def wd(z):  # two thorn-like steps in the outline
        v = base(z)
        for zt, dz in ((0.36, 0.1), (0.58, 0.1)):
            t = (z - zt) / dz
            v = v + np.where((t > 0) & (t < 1), 0.0125 * (1 - t) ** 1.6, 0)
        return v
    hole = lambda P: -(np.sqrt((P[..., 1] / 0.0075) ** 2 + ((P[..., 2] - 0.235) / 0.052) ** 2) - 1) * 0.006  # noqa: E731
    green = lambda P, c, t, y, u: mix(c, rgb("#38503c"), ss(0.5, 0.7, fbm(P, 13, 4, 4)) * ss(0.75, 0.15, t) * 0.65)  # noqa: E731
    out = [blade("blade", 0.07, 0.96, wd, lambda t: 0.0064 - 0.0022 * t, fuller=(0.0095, 0.0024, 0.0, 0.8), cut=hole, paint=green, col=STEEL * np.array([0.82, 0.95, 0.92]), rust=0.15, vox=0.002)]
    r = Sdf()
    for x in (-1, 1):
        runes(r, [(x * 0.0042, 0, 0.335 + i * 0.052) for i in range(8)], 0.0135, seed=4, col=RUNE_L, rad=0.0013)
    out.append(S.body("runes", r, mat("glow"), 0.001, 5000, lambda P, N, c: mix(c, RUNE, ss(0.45, 0.75, P[:, 2]) * 0.6), uv=5, ao=0))
    s = Sdf()
    s.chain([(0, 0, -0.13), (0, 0, 0.06)], [0.012, 0.014], k=0.006, col=WOOD_D)
    for i in range(3):
        s.chain(helix(-0.12, 0.075, lambda t: 0.0095 + 0.006 * abs(2 * t - 1) ** 2, 0.9, i * 2.094, 12), [0.0075] * 12, n=2, k=0.004, col=WOOD * (0.8 + 0.2 * i))
    # Roots: guard arms and climbers up the blade.
    for sy, z1 in ((-1, 0.16), (1, 0.14)):
        s.chain([(0.003, sy * 0.01, 0.075), (0.007, sy * 0.05, 0.068), (-0.005, sy * 0.088, 0.088), (0.004, sy * 0.108, 0.125), (0, sy * 0.096, z1), (0, sy * 0.08, z1 + 0.004)], [0.017, 0.0135, 0.011, 0.0085, 0.0055, 0.0025], k=0.008, col=WOOD)
        s.chain([(-0.004, sy * 0.012, 0.08), (-0.009, sy * 0.045, 0.092), (0.006, sy * 0.07, 0.072), (0.0, sy * 0.095, 0.058), (0.003, sy * 0.118, 0.066)], [0.012, 0.009, 0.0075, 0.005, 0.0015], k=0.006, col=WOOD_D * 1.3)
    for x, ph in ((1, 0.0), (-1, math.pi)):
        p = [(math.cos(ph + t * 4.6) * lerp(0.016, 0.0085, t), math.sin(ph + t * 4.6) * lerp(0.03, 0.037, t), 0.075 + 0.27 * t) for t in np.linspace(0, 1, 12)]
        s.chain(p, [0.0085 * (1 - 0.8 * i / 11) for i in range(12)], n=2, k=0.005, col=WOOD)
    s.ell((0, 0, 0.078), (0.02, 0.029, 0.018), k=0.012, col=WOOD)
    for i in range(4):  # claws of root round the pommel stone
        a = i * math.pi / 2 + 0.5
        c, q = math.cos(a), math.sin(a)
        s.chain([(c * 0.01, q * 0.01, -0.122), (c * 0.023, q * 0.023, -0.142), (c * 0.021, q * 0.021, -0.166), (c * 0.008, q * 0.008, -0.18)], [0.0075, 0.0065, 0.005, 0.0015], k=0.004, col=WOOD)
    s.disp(lambda P: (fbm(P, 75, 3) - 0.5) * 0.003)
    moss = lambda P, N, c: mix(wear(0.5, 25)(P, N, c), MOSS, ss(0.56, 0.7, fbm(P, 24, 3, 9)) * ss(0.02, 0.08, P[:, 2]) * 0.8)  # noqa: E731
    out.append(S.body("roots", s, mat("bark"), 0.0019, 26000, moss, uv=8))
    out.append(crystal("stone", [((0, 0, -0.138), (0.1, 0.1, -1), 0.034, 0.0155, RUNE * 0.5, RUNE_L)]))
    ls = [leaf(p, d, f, L, w, bend=b) for p, d, f, L, w, b in (
        ((0, -0.105, 0.126), (0.3, -0.6, 1), (1, 0.2, 0), 0.05, 0.013, (0, -0.01, 0)), ((0.004, 0.107, 0.125), (-0.3, 0.8, 0.8), (1, 0, 0.2), 0.052, 0.0135, (0.004, 0.01, -0.006)),
        ((0.009, -0.03, 0.2), (0.35, -0.9, 0.8), (1, 0, 0), 0.04, 0.0105, (0.004, 0, -0.006)), ((-0.009, 0.034, 0.27), (-0.35, 0.8, 0.9), (1, 0, 0), 0.038, 0.01, (-0.004, 0, -0.005)),
        ((-0.008, -0.085, 0.085), (-0.6, -0.5, -0.6), (0.6, 0, 0.4), 0.036, 0.0105, (0, 0, -0.008)))]
    out.append(lenses("leaves", ls))
    return out


# ------------------------------------------------------------------ daggers and spear

def copper_dagger():
    """A flickering blade on a ring pommel."""
    f = pointed(0.06, 0.37, 0.0195, 0.0145, 0.3)
    wave = lambda z: 0.0075 * np.sin((z - 0.06) * 46) * np.clip((z - 0.07) * 8, 0, 1)  # noqa: E731
    out = [blade("blade", 0.06, 0.37, f, lambda t: 0.0048 - 0.0014 * t, centre=wave, rib=(0.0045, 0.0022, 0.0, 0.92), col=COPPER * 1.3, rust=0, paint=verdigris(0.65, 30), nick=0.001, vox=0.0013)]
    s = Sdf()
    s.chain([(0, 0, -0.062), (0, 0, 0), (0, 0, 0.06)], [0.0105, 0.0135, 0.012], k=0.005, col=COPPER)
    ring = [(0, math.sin(a) * 0.019, -0.087 - math.cos(a) * -0.019) for a in np.linspace(0, 2 * math.pi, 17)]
    s.chain(ring, [0.0058] * 17, n=2, k=0.004, col=COPPER)
    for sy in (-1, 1):
        s.chain([(0, 0, 0.058), (0, sy * 0.03, 0.058), (0, sy * 0.042, 0.066)], [0.0115, 0.0085, 0.007], k=0.005, col=COPPER)
        scroll(s, (0, sy * 0.043, 0.079), -sy * 1, 0.0135, COPPER, 0.0038, 1.2)
    for z in (-0.055, 0.044):
        s.ell((0, 0, z), (0.0158, 0.0158, 0.0032), k=0.0015, col=BRASS)
    out.append(S.body("hilt", s, mat("metal"), 0.0014, 15000, lambda P, N, c: verdigris(0.8, 30)(P, c * (0.75 + 0.4 * noise(P, 40))[:, None]), uv=7, ao=0.75))
    out.append(S.body("grip", lash(Sdf(), (0, 0, -0.05), (0, 0, 0.04), 0.0158, LE_L, 0.0075, 0.002), mat("leather"), 0.0014, 7000, wear(0.5, 30), uv=8))
    return out


def iron_dagger():
    """A broken-backed forest knife with brass inlay and a raven for a pommel."""
    z0, z1 = 0.05, 0.4
    edge_ = lambda z: 0.019 * np.sqrt(np.clip((z1 - z) / 0.16, 0, 1)) + 0.004 * np.sin(np.clip((z - z0) / 0.2, 0, 1) * math.pi)  # noqa: E731
    back_ = lambda z: np.where(z < 0.265, 0.0145 + (z - z0) * 0.03, np.maximum(0.021 - (z - 0.265) * 0.155, 0.0004) + 0.0)  # noqa: E731
    inlay = lambda P, c, t, y, u: mix(c, BRASS * 1.2, ((np.abs(y - 0.009) < 0.0012) | ((np.abs(np.mod(P[:, 2] * 1.0, 0.018) - 0.009 + (np.abs(y - 0.0045) - 0.002)) < 0.0012) & (y > 0.001) & (y < 0.0088))) * (P[:, 2] < 0.26) * (P[:, 2] > 0.075) * 0.9)  # noqa: E731
    out = [blade("blade", z0, z1, edge_, lambda t: 0.0056 - 0.002 * t, back=back_, flat=0.4, paint=inlay, vox=0.0013, nick=0.001, rust=0.3, edge=0.3)]
    s = Sdf()
    s.cone((0, 0, -0.07), (0, 0, 0.05), 0.011, k=0.004, col=IRON)
    s.chain([(0, -0.036, 0.04), (0, -0.016, 0.053), (0, 0.02, 0.053), (0, 0.034, 0.06)], [0.0055, 0.0095, 0.0095, 0.006], k=0.004, col=IRON * 1.2)
    b = Loc(s, (0, 0, -0.082), None, 1.0)  # raven head, beak forward
    b.ell((0, 0.002, 0), (0.0165, 0.02, 0.0165), k=0.006, col=IRON * 1.1)
    b.chain([(0, -0.012, -0.001), (0, -0.034, -0.004), (0, -0.05, -0.016)], [0.0115, 0.0075, 0.0012], k=0.004, col=IRON * 0.9)
    b.cone((0.007, -0.04, -0.0125), (0.006, -0.012, -0.0075), 0.0011, k=0.001, mode="-", sym=True)
    b.ell((0.0145, -0.006, 0.004), (0.004, 0.0045, 0.004), k=0.0015, col=BRASS * 1.4, sym=True)
    for i in range(3):
        b.chain([(0, 0.01 + i * 0.004, 0.009 - i * 0.009), (0, 0.032 + i * 0.002, 0.006 - i * 0.011)], [0.009, 0.0015], k=0.002, col=IRON)
    out.append(S.body("hilt", s, mat("metal"), 0.0013, 16000, wear(0.5, 30, 0.45), uv=7, ao=0.8, width=0.003))
    g = lash(Sdf(), (0, 0, -0.062), (0, 0, 0.036), 0.0158, LE, 0.0095, 0.002, flat=0.85, cross=True)
    out.append(S.body("grip", g, mat("leather"), 0.0014, 8000, wear(0.5, 30), uv=8))
    out.append(S.spikes("thong", [([(0.012, 0.004, -0.06), (0.022, 0.02, -0.1), (0.016, 0.03, -0.155)], [0.0028, 0.0026, 0.002], LE, LE_D), ([(0.012, 0.002, -0.06), (0.026, 0.006, -0.095), (0.026, 0.016, -0.135)], [0.0028, 0.0026, 0.002], LE, LE_D)], mat("leather"), seg=6, steps=4))
    return out


def bony(strength=0.6):
    def paint(P, N, c):
        c = mix(c, BONE_D, ss(0.42, 0.7, fbm(P * V(1, 1, 0.4), 26, 4, 3)) * strength)
        c = mix(c, rgb("#3a2a1a"), ss(0.02, 0.006, np.abs(fbm(P * V(1, 1, 0.3), 18, 3, 5) - 0.5)) * 0.5)
        return c * (0.8 + 0.35 * noise(P, 60))[:, None]
    return paint


def bone_dagger():
    """A splintered thigh bone, the joint still on as pommel, wolf teeth set down its back."""
    s = Sdf()
    s.chain([(0, 0.002, -0.09), (0, 0, -0.03), (0, 0, 0.06), (0, 0.004, 0.11)], [0.0165, 0.0125, 0.0145, 0.018], k=0.01, col=BONE)
    for sy in (-1, 1):
        s.ell((0, sy * 0.0165, -0.108), (0.017, 0.0185, 0.018), k=0.009, col=BONE)
    s.ell((0.0, 0.0, -0.126), (0.016, 0.004, 0.008), k=0.005, mode="-")
    out = [S.body("joint", s, mat("bone"), 0.0017, 11000, bony(), uv=7)]
    mid = lambda z: 0.004 - 0.35 * np.clip(z - 0.09, 0, 1) ** 2  # noqa: E731
    split = lambda P, u: 0.006 * ss(0.0055, 0.002, np.abs(P[..., 1] - mid(P[..., 2]) - 0.003)) * ss(0.33, 0.2, P[..., 2])  # marrow channel  # noqa: E731
    jag = lambda f: (lambda z: f(z) * (1 + 0.1 * np.sin(z * 170) * np.sin(z * 61)))  # noqa: E731
    out.append(blade("blade", 0.08, 0.39, jag(pointed(0.08, 0.39, 0.0185, 0.016, 0.45)), lambda t: 0.0125 - 0.007 * t, centre=mid, flat=0.15, power=0.7, col=BONE * 1.05, m="bone", carve=split, nick=0.003, vox=0.0015,
                     paint=lambda P, c, t, y, u: mix(bony(0.5)(P, None, c), rgb("#4a1712"), ss(0.55, 0.75, fbm(P, 22, 3, 2) + t * 0.2) * 0.5)))
    tooth = []
    for i in range(6):
        z = 0.125 + i * 0.031
        y = float(mid(np.array(z))) + 0.0165 - i * 0.0012
        k = 1 - i * 0.09
        tooth.append(([(0, y - 0.004, z), (0, y + 0.014 * k, z + 0.006), (0, y + 0.025 * k, z + 0.019 * k)], [0.0062 * k, 0.0046 * k, 0.0006], BONE_D, BONE * 1.1))
    out.append(S.spikes("teeth", tooth, mat("bone"), seg=7, steps=3))
    w = lash(Sdf(), (0, 0, -0.072), (0, 0, 0.05), 0.0172, FIBRE, 0.0075, 0.0028, rb=0.018)
    lash(w, (0, 0.002, 0.066), (0, 0.003, 0.094), 0.0205, rgb("#6a2a1c"), 0.0065, 0.0028)
    out.append(S.body("fibre", w, mat("cloth"), 0.0015, 11000, wear(0.5, 30), uv=8))
    return out


def bone_spear():
    """A long split-bone point with two rib barbs, hung with feathers and teeth. 2.1 m."""
    s = Sdf()
    bend = lambda z: (0.006 * math.sin(z * 3.1), 0.008 * math.sin(z * 2.3 + 1))  # noqa: E731
    zs = np.linspace(-0.85, 0.8, 10)
    s.chain([(*bend(z), z) for z in zs], [0.0145 + 0.0012 * math.sin(i * 2.4) for i in range(10)], k=0.006, col=WOOD)
    for z, a in ((-0.5, 0.6), (-0.22, 3.2), (0.35, 5.0), (0.56, 2.2)):  # cut-off twigs
        x, y = bend(z)
        s.cone((x, y, z), (x + math.cos(a) * 0.019, y + math.sin(a) * 0.019, z + 0.009), 0.008, 0.006, k=0.006, col=WOOD_D)
    s.disp(lambda P: (fbm(P * V(1, 1, 0.15), 70, 3) - 0.5) * 0.004)
    out = [S.body("shaft", s, mat("wood"), 0.0028, 14000, wear(0.5), uv=6)]
    f = pointed(0.82, 1.22, 0.021, 0.03, 0.55)
    ch = lambda P, u: 0.006 * ss(0.0065, 0.003, np.abs(P[..., 1])) * ss(1.1, 0.95, P[..., 2])  # noqa: E731
    out.append(blade("point", 0.78, 1.22, f, lambda t: 0.0135 - 0.007 * t, flat=0.1, power=0.7, col=BONE * 1.05, m="bone", carve=ch, nick=0.003, vox=0.002, paint=lambda P, c, t, y, u: bony(0.5)(P, None, c)))
    ribs = []
    for sy in (-1, 1):
        ribs.append(([(0, sy * 0.008, 0.79), (0, sy * 0.045, 0.83), (0, sy * 0.072, 0.8), (0, sy * 0.078, 0.735)], [0.0095, 0.0085, 0.0065, 0.0008], BONE_D, BONE * 1.1))
        ribs.append(([(0, sy * 0.008, 0.84), (0, sy * 0.04, 0.885), (0, sy * 0.058, 0.87), (0, sy * 0.064, 0.825)], [0.008, 0.007, 0.005, 0.0008], BONE_D, BONE * 1.1))
    for i, (x, y, L) in enumerate(((0.016, -0.01, 0.06), (0.018, 0.006, 0.08), (-0.016, 0.01, 0.07))):
        ribs.append(([(x, y, 0.685 - L), (x * 1.25, y, 0.67 - L), (x * 1.1, y - 0.006, 0.642 - L)], [0.0052, 0.0045, 0.0006], BONE_D, BONE))
    out.append(S.spikes("ribs", ribs, mat("bone"), seg=9, steps=5))
    x, y = bend(0.78)
    w = lash(Sdf(), (x, y, 0.69), (x, y, 0.85), 0.0195, FIBRE, 0.0095, 0.0036, rb=0.024, cross=True)
    lash(w, (*bend(0.62), 0.6), (*bend(0.62), 0.64), 0.0185, rgb("#6a2a1c"), 0.008, 0.003)
    lash(w, (*bend(0), -0.09), (*bend(0), 0.09), 0.0185, LE, 0.012, 0.0024)
    lash(w, (*bend(-0.85), -0.845), (*bend(-0.85), -0.79), 0.019, FIBRE, 0.0085, 0.003)
    for x, y, L in ((0.016, -0.01, 0.06), (0.018, 0.006, 0.08), (-0.016, 0.01, 0.07)):
        w.cone((x, y, 0.69), (x, y, 0.685 - L), 0.0014, k=0.001, col=FIBRE)
    out.append(S.body("bindings", w, mat("cloth"), 0.002, 18000, wear(0.5, 30), uv=8))
    out.append(lenses("feathers", [feather((0.012 * c, 0.016 * q, 0.625), (0.3 * c, 0.42 * q, -1), (c, q * 0.3, 0.2), L, 0.016, rgb("#2e2a28"), t, (0.01 * c, 0.02 * q, -0.01), i)
                                   for i, (c, q, L, t) in enumerate(((1, -1, 0.17, rgb("#c8b89c")), (0.6, 1, 0.19, rgb("#8c2c1e")), (-1, -0.6, 0.15, rgb("#c8b89c")), (-0.8, 1, 0.16, rgb("#6c6258"))))]))
    return out


def bear_claw_dagger():
    """Three claws of a bear: one for the blade, two to catch the other man's."""
    cl0, cl1 = rgb("#4a3a2a"), rgb("#16110e")
    s = Sdf()

    def claw(pts, rad, fl):
        s.chain(pts, rad, n=5, k=0.008, col=cl0, squash=((1, 0, 0), fl))
    claw([(0, 0.006, 0.05), (0, 0.02, 0.12), (0, 0.012, 0.21), (0, -0.022, 0.29), (0, -0.07, 0.345)], [0.0225, 0.0235, 0.019, 0.011, 0.0012], 0.62)
    for sy, y1, z1 in ((-1, 0.072, 0.178), (1, 0.104, 0.16)):
        claw([(0, sy * 0.012, 0.055), (0, sy * y1 * 0.62, 0.066), (0, sy * y1, 0.105), (0, sy * y1 * 1.03, z1)], [0.0165, 0.0155, 0.011, 0.001], 0.7)

    def horn(P, N, c):
        t = np.clip(np.linalg.norm(P - V(0, 0.01, 0.06), axis=1) / 0.3, 0, 1)
        g = fbm(P * V(2, 1, 0.3), 45, 4, 2)
        c = mix(rgb("#8a6c46") * 1.0, cl1, ss(0.0, 0.5, t + (g - 0.5) * 0.35))
        return c * (0.65 + 0.7 * g)[:, None]
    C.MATS["horn"] = ("bone", 0.28, 0.0, 0.0, False)
    out = [S.body("claws", s, mat("horn"), 0.0018, 16000, horn, uv=7)]
    g = Sdf()
    g.chain([(0, 0, -0.1), (0, 0, -0.03), (0, 0, 0.05)], [0.0165, 0.0135, 0.018], k=0.008, col=WOOD_D)
    g.ell((0, 0, -0.108), (0.0215, 0.0235, 0.0165), k=0.006, col=BONE)
    out.append(S.body("core", g, mat("bone"), 0.0018, 5000, bony(), uv=7))
    w = lash(Sdf(), (0, 0, -0.085), (0, 0, 0.04), 0.0178, LE, 0.0115, 0.0024)
    out.append(S.body("grip", w, mat("leather"), 0.0016, 8000, wear(0.5, 28), uv=8))
    f = Sdf()
    f.ell((0, 0.002, 0.06), (0.026, 0.034, 0.022), k=0.01, col=rgb("#3c2a1c"))
    cuff = S.body("cuff", f, mat("fur"), 0.003, 1500, None, uv=6)
    tone = [rgb("#3c2a1c"), rgb("#241810"), rgb("#5c4028"), rgb("#6e5238")]
    fur = S.fur("cuff_fur", cuff, f, mat("fur"), lambda P, N: np.stack([P[:, 0] * 8, P[:, 1] * 8, P[:, 2] * 0 - 1], 1), lambda P, N: (0.036, 0.0095), np.random.default_rng(3), tries=5000, split=2, stations=5, lift=0.2, spacing=0.36, tip=1.5, root=0.5, pal=tone)
    t = lash(Sdf(), (0, 0, 0.064), (0, 0, 0.078), 0.0315, LE_L, 0.0062, 0.0024, flat=0.8)
    out += [cuff, fur, S.body("tie", t, mat("leather"), 0.0016, 4000, wear(), uv=8)]
    return out


# ------------------------------------------------------------------ bows

def limb(pts, radii, s, col, wide=1.0, n=6):
    """Both limbs of a bow, mirrored in z; flat across the pull (narrow in y)."""
    for sz in (1, -1):
        s.chain([(p[0], p[1], p[2] * sz) for p in pts], radii, n=n, k=0.006, col=col, squash=((0, 1, 0), wide))


def string(top, bottom, r=0.0016):
    return S.spikes("string", [([top, lerp(V(*top), V(*bottom), 0.5), bottom], [r, r, r], rgb("#b8a888"), rgb("#b8a888"))], mat("cloth"), seg=5, steps=2)


def wooden_bow():
    """A crooked hazel stave with the bark on its back, still putting out leaves. 1.35 m."""
    s = Sdf()
    up = [(0, 0, 0), (0.004, -0.006, 0.12), (-0.005, 0.0, 0.3), (0.006, 0.045, 0.48), (0.0, 0.115, 0.62), (0.002, 0.135, 0.665)]
    dn = [(0, 0, 0), (-0.005, -0.004, -0.13), (0.006, 0.004, -0.29), (-0.004, 0.05, -0.47), (0.003, 0.112, -0.61), (0, 0.135, -0.665)]
    for p in (up, dn):
        s.chain(p, [0.0185, 0.0185, 0.0165, 0.0135, 0.0095, 0.0065], n=6, k=0.006, col=WOOD, squash=((0, 1, 0), 0.8))
    s.chain([(-0.004, -0.004, 0.27), (-0.012, -0.03, 0.33), (-0.008, -0.04, 0.385)], [0.009, 0.0062, 0.0025], k=0.006, col=BARK)
    s.cone((0.004, 0.02, -0.38), (0.014, -0.006, -0.42), 0.009, 0.005, k=0.006, col=BARK)
    s.ell((-0.004, -0.008, -0.2), (0.02, 0.016, 0.022), k=0.015, col=BARK)
    s.ell((0.004, 0.066, 0.52), (0.016, 0.013, 0.018), k=0.012, col=BARK)
    s.disp(lambda P: (fbm(P * V(1, 1, 0.25), 55, 3) - 0.5) * 0.006)

    def paint(P, N, c):
        c = mix(WOOD_L * np.ones_like(c), BARK, ss(0.2, -0.25, N[:, 1] + (fbm(P, 16, 3, 2) - 0.5) * 0.9))  # bark on the back, pale wood on the belly
        c = mix(c, MOSS, ss(0.6, 0.72, fbm(P, 14, 3, 6)) * ss(0.1, -0.3, N[:, 1]) * 0.7)
        return c * (0.7 + 0.6 * fbm(P * V(1, 1, 0.2), 60, 3, 4))[:, None]
    out = [S.body("stave", s, mat("wood"), 0.0026, 18000, paint, uv=6)]
    w = lash(Sdf(), (0, 0, -0.06), (0, 0, 0.06), 0.0215, FIBRE, 0.009, 0.0034, flat=1.0)
    for sz in (1, -1):
        lash(w, (0, 0.124, sz * 0.64), (0, 0.134, sz * 0.662), 0.0105, FIBRE, 0.006, 0.0022)
        lash(w, (-0.002, 0.004, sz * 0.31), (0.0, 0.01, sz * 0.335), 0.0185, FIBRE, 0.0075, 0.0026)
    out.append(S.body("fibre", w, mat("cloth"), 0.002, 12000, wear(0.5, 30), uv=8))
    out.append(string((0, 0.137, 0.652), (0, 0.137, -0.652)))
    ls = [leaf((-0.008, -0.04, 0.38), d, f, L, 0.013, bend=b) for d, f, L, b in (((0, -0.5, 1), (1, 0, 0), 0.055, (0, -0.01, 0)), ((-0.8, -0.8, 0.3), (0, 0.3, 1), 0.045, (0, 0, -0.01)), ((0.8, -0.6, 0.2), (0, 0.3, 1), 0.045, (0, 0, -0.012)))]
    ls += [leaf((0.014, -0.006, -0.42), (0.6, -0.9, -0.3), (0.2, 0, 1), 0.045, 0.012, bend=(0, 0, -0.012))]
    out.append(lenses("leaves", ls))
    return out


def hunter_bow():
    """Recurve of dark yew and horn: antler tips, a wolf-fur grip collar and hawk feathers. 1.45 m."""
    s = Sdf()
    prof = [(0, 0.0, 0.0), (0, -0.012, 0.1), (0, -0.018, 0.24), (0, 0.045, 0.44), (0, 0.125, 0.57), (0, 0.142, 0.635)]
    limb(prof, [0.0215, 0.0205, 0.0185, 0.0165, 0.012, 0.0105], s, WOOD_D * 1.5, 0.62)
    s.ell((0, -0.004, 0.0), (0.0165, 0.02, 0.06), k=0.012, col=WOOD_D * 1.5)
    s.box((0.018, -0.005, 0.075), (0.0095, 0.03, 0.012), k=0.006, mode="-", round=0.004)  # arrow shelf

    def lam(P, N, c):  # laminated: horn on the belly, pale sapwood line, dark back
        g = fbm(P * V(1, 1, 0.15), 60, 3, 4)
        c = mix(c, rgb("#1c1512"), ss(0.1, 0.5, N[:, 1]) * 0.8)
        c = mix(c, WOOD_L * 1.1, ss(0.3, 0.12, np.abs(N[:, 1])) * 0.55)
        return c * (0.65 + 0.7 * g)[:, None]
    out = [S.body("stave", s, mat("wood"), 0.0024, 20000, lam, uv=6)]
    hornc = []
    for sz in (1, -1):
        hornc += [([(0, 0.128, sz * 0.585), (0, 0.145, sz * 0.645), (0, 0.128, sz * 0.7), (0, 0.084, sz * 0.735)], [0.0135, 0.0125, 0.0095, 0.0012], rgb("#6e5a40"), BONE * 1.1),
                  ([(0, 0.14, sz * 0.63), (0, 0.168, sz * 0.66), (0, 0.18, sz * 0.7)], [0.009, 0.0068, 0.0008], rgb("#6e5a40"), BONE * 1.1)]
    out.append(S.spikes("antler", hornc, mat("bone"), seg=10, steps=6))
    b = Sdf()
    for sz in (1, -1):  # carved bone plates on the back of the limbs
        b.box((0, -0.029, sz * 0.2), (0.0105, 0.0035, 0.052), rot(x=-sz * 3), round=0.003, k=0.002, col=BONE)
        for q in (-0.03, -0.01, 0.01, 0.03):
            for x in (-1, 1):
                b.cone((0, -0.034, sz * 0.2 + q + 0.007), (x * 0.0085, -0.034, sz * 0.2 + q), 0.0012, k=0.0005, mode="-")
    out.append(S.body("plates", b, mat("bone"), 0.0015, 7000, bony(0.45), uv=7, ao=0.85))
    w = lash(Sdf(), (0, -0.003, -0.055), (0, -0.003, 0.055), 0.0235, LE, 0.0125, 0.0026, flat=0.82)
    for sz in (1, -1):
        for z0, y0, r in ((0.135, -0.0145, 0.0215), (0.262, -0.0145, 0.0205), (0.585, 0.127, 0.0165)):
            e = 0.016 if z0 < 0.5 else 0.022
            lash(w, (0, y0, sz * z0), (0, y0 + (0.006 if z0 < 0.5 else 0.005), sz * (z0 + e)), r, rgb("#6a2a1c") if z0 < 0.5 else LE_L, 0.0065, 0.0024, flat=0.95)
    out.append(S.body("leather", w, mat("leather"), 0.0019, 16000, wear(0.5, 28), uv=8))
    f = Sdf()
    grey = rgb("#5b5249")
    for sz in (1, -1):
        f.ell((0, -0.006, sz * 0.073), (0.0245, 0.0255, 0.012), k=0.004, col=grey)
    cuff = S.body("cuff", f, mat("fur"), 0.003, 1600, None, uv=6)
    out += [cuff, S.fur("cuff_fur", cuff, f, mat("fur"), lambda P, N: np.stack([P[:, 0] * 10, P[:, 1] * 10, np.sign(P[:, 2]) * 1.0], 1), lambda P, N: (0.034, 0.009), np.random.default_rng(7), tries=6000, split=2, stations=5, lift=0.16, spacing=0.36,
                        tip=1.5, root=0.5, pal=[grey, grey * 0.7, grey * 1.3, rgb("#7a6f62")])]
    out.append(string((0, 0.147, 0.665), (0, 0.147, -0.665)))
    out.append(lenses("feathers", [feather((0.006 * (i - 1), 0.118, 0.565), (0.25 * (i - 1), 0.5, -1), (1, 0, 0.1), 0.13 - 0.015 * i, 0.0125, rgb("#33291f"), c, (0, 0.01, -0.01), i + 3) for i, c in enumerate((rgb("#b59a70"), rgb("#d8ccb4"), rgb("#7c5a38")))]))
    return out


# ------------------------------------------------------------------ magic

def wooden_staff():
    """A root pulled from the ground; its fingers closed on a crystal. 1.65 m."""
    s = Sdf()
    c = lambda z: (0.011 * math.sin(z * 5.2), 0.014 * math.sin(z * 4.1 + 1.2))  # noqa: E731
    zs = np.linspace(-0.85, 0.62, 13)
    s.chain([(*c(z), z) for z in zs], [0.0125 + 0.004 * ss(-0.3, 0.6, z) + 0.0016 * math.sin(i * 2.7) for i, z in enumerate(zs)], k=0.008, col=WOOD)
    s.chain([(c(z)[0] + math.cos(z * 9) * 0.012, c(z)[1] + math.sin(z * 9) * 0.012, z) for z in np.linspace(-0.1, 0.66, 12)], [0.003 + 0.0055 * t for t in np.linspace(0, 1, 12)], k=0.006, col=BARK)
    x, y = c(0.62)
    s.ell((x, y, 0.64), (0.027, 0.027, 0.034), k=0.018, col=WOOD)
    for i in range(5):  # fingers
        a = i * 2 * math.pi / 5 + 0.4
        q, w = math.cos(a), math.sin(a)
        top = 0.83 + 0.035 * math.sin(i * 2.1)
        s.chain([(x + q * 0.016, y + w * 0.016, 0.645), (x + q * 0.052, y + w * 0.052, 0.69), (x + q * 0.056 - w * 0.012, y + w * 0.056 + q * 0.012, 0.75), (x + q * 0.034 - w * 0.02, y + w * 0.034 + q * 0.02, top - 0.02), (x + q * 0.012 - w * 0.012, y + w * 0.012 + q * 0.012, top)],
                [0.0135, 0.0115, 0.009, 0.006, 0.0015], k=0.008, col=WOOD)
    for i in range(4):  # rootlets at the foot
        a = i * 1.6
        s.chain([(*c(-0.83), -0.83), (c(-0.85)[0] + math.cos(a) * 0.016, c(-0.85)[1] + math.sin(a) * 0.016, -0.87), (math.cos(a) * 0.014, math.sin(a) * 0.014, -0.91)], [0.009, 0.006, 0.0015], k=0.006, col=BARK)
    s.ell((c(-0.35)[0] + 0.008, c(-0.35)[1], -0.35), (0.018, 0.016, 0.022), k=0.014, col=BARK)
    s.disp(lambda P: (fbm(P * V(1, 1, 0.3), 55, 3) - 0.5) * 0.0055)
    moss = lambda P, N, q: mix(wear(0.55, 16)(P, N, q), MOSS, ss(0.58, 0.72, fbm(P, 14, 3, 9)) * ss(-0.5, 0.5, P[:, 2]) * 0.7)  # noqa: E731
    out = [S.body("root", s, mat("bark"), 0.0028, 22000, moss, uv=7)]
    out.append(crystal("shard", [((x, y, 0.685), (0.05, 0.03, 1), 0.125, 0.026, VIOLET * 0.5, VIOLET_L), ((x + 0.012, y - 0.012, 0.675), (0.5, -0.5, 1), 0.055, 0.0115, VIOLET * 0.5, VIOLET_L),
                                 ((x - 0.014, y + 0.008, 0.675), (-0.6, 0.4, 1), 0.048, 0.01, VIOLET * 0.5, VIOLET_L)]))
    w = lash(Sdf(), (*c(0), -0.09), (*c(0), 0.09), 0.0215, LE, 0.012, 0.0026)
    lash(w, (*c(0.59), 0.575), (*c(0.6), 0.612), 0.0245, FIBRE, 0.008, 0.003)
    out.append(S.body("wrap", w, mat("leather"), 0.002, 9000, wear(0.5, 28), uv=8))
    return out


def forest_staff():
    """Two young trees grown round each other, parting into an antlered ring that holds five shards. 1.85 m."""
    s = Sdf()
    cz = 0.79  # middle of the ring
    R_ = 0.125
    for k, (ph, col) in enumerate(((0.0, WOOD * 1.1), (math.pi, BARK * 1.35))):
        pts = helix(-0.95, 0.56, lambda t: 0.0105 + 0.002 * math.sin(t * 9), 2.6, ph, 22)
        s.chain(pts, [0.0095 + 0.0035 * t for t in np.linspace(0, 1, 22)], n=3, k=0.005, col=col)
        sy = -1 if k else 1
        ring = [(0, sy * 0.01, 0.56), (0, sy * 0.05, 0.645)]
        for a in np.linspace(-0.95, 1.05, 9):
            ring.append((0.006 * math.sin(a * 5 + k), sy * math.cos(a) * R_, cz + math.sin(a) * R_))
        ring += [(0, sy * 0.02, cz + R_ * 1.0), (0, -sy * 0.015, cz + R_ * 1.12)]
        s.chain(ring, [0.0135, 0.0135] + [0.0125 - 0.0008 * i for i in range(9)] + [0.0045, 0.0015], n=4, k=0.006, col=col)
        for a, L, up in ((0.15, 0.1, 0.55), (0.6, 0.12, 0.9), (1.0, 0.085, 1.3)):  # antler tines outwards
            b = V(0, sy * math.cos(a) * R_, cz + math.sin(a) * R_)
            d = nrm(V(0.12 * (1 if k else -1), sy * math.cos(a), up))
            s.chain([tuple(b), tuple(b + d * L * 0.55 + V(0, 0, 0.006)), tuple(b + d * L + V(0, -sy * 0.012, 0.03))], [0.0098, 0.0065, 0.0012], k=0.006, col=lerp(col, BONE, 0.3))
    s.disp(lambda P: (fbm(P * V(1, 1, 0.4), 60, 3) - 0.5) * 0.004)

    def paint(P, N, c):
        c = wear(0.5, 18)(P, N, c)
        c = mix(c, BONE * 0.9, ss(R_ + 0.035, R_ + 0.09, np.hypot(P[:, 1], P[:, 2] - cz)) * (P[:, 2] > 0.6) * 0.85)
        return mix(c, MOSS, ss(0.52, 0.66, fbm(P, 15, 3, 9)) * ss(0.2, 0.6, P[:, 2]) * ss(R_ + 0.05, R_ + 0.01, np.hypot(P[:, 1], P[:, 2] - cz)) * 0.85)
    out = [S.body("wood", s, mat("bark"), 0.0028, 30000, paint, uv=7)]
    sh = [((0, 0, cz - 0.062), (0, 0, 1), 0.135, 0.0245, RUNE * 0.45, RUNE_L)]
    for a, L in ((-0.75, 0.05), (-2.4, 0.05), (0.55, 0.042), (2.6, 0.042)):
        p = V(0, math.cos(a) * 0.075, cz + math.sin(a) * 0.075)
        sh.append((tuple(p - nrm(V(0, -math.cos(a), -math.sin(a))) * 0.0), tuple(nrm(V(0, math.cos(a) * 0.4, 1))), L, 0.0095, RUNE * 0.45, RUNE_L))
    out.append(crystal("shards", sh))
    v = Sdf()  # glowing sap between the trunks
    v.chain([(0.004 * math.sin(z * 30), 0.004 * math.cos(z * 30), z) for z in np.linspace(-0.6, 0.55, 16)], [0.0062 + 0.003 * t for t in np.linspace(0, 1, 16)], k=0.004, col=RUNE)
    out.append(S.body("sap", v, mat("glow"), 0.002, 4000, None, uv=5, ao=0))
    w = lash(Sdf(), (0, 0, -0.085), (0, 0, 0.085), 0.0235, LE, 0.0125, 0.0026)
    lash(w, (0, 0, 0.535), (0, 0, 0.575), 0.0275, FIBRE, 0.0085, 0.003)
    lash(w, (0, 0, -0.93), (0, 0, -0.88), 0.022, BRASS * 0.7, 0.02, 0.001)
    out.append(S.body("wrap", w, mat("leather"), 0.002, 11000, wear(0.5, 28), uv=8))
    g = np.random.default_rng(11)
    ls = []
    for i in range(22):
        a, sy = g.uniform(-0.9, 1.2), g.choice([-1, 1])
        p = V(g.uniform(-0.008, 0.008), sy * math.cos(a) * (R_ + 0.008), cz + math.sin(a) * (R_ + 0.008))
        if i > 17:
            p = V(0.02 * g.choice([-1, 1]), g.uniform(-0.02, 0.02), g.uniform(0.3, 0.55))
        d = nrm(V(g.normal(0, 0.7), sy * 0.8, g.uniform(-0.7, 0.6)))
        ls.append(leaf(p, d, (g.normal(), g.normal() * 0.4, 1), g.uniform(0.035, 0.055), g.uniform(0.01, 0.0145), LEAF_D, lerp(LEAF, rgb("#a39a3c"), g.random() * 0.6), (0, 0, -0.014)))
    out.append(lenses("leaves", ls))
    return out


def shaman_wand():
    """The goblin shaman's staff cut down: a crow's skull with violet eyes, feathers, beads and teeth. 0.62 m."""
    s = Sdf()
    c = lambda z: (0.006 * math.sin(z * 14), 0.01 * math.sin(z * 9 + 0.6))  # noqa: E731
    zs = np.linspace(-0.19, 0.27, 9)
    s.chain([(*c(z), z) for z in zs], [0.0075, 0.0095, 0.011, 0.0115, 0.011, 0.0105, 0.0115, 0.0125, 0.0135], k=0.006, col=BARK * 1.2)
    for sx in (-1, 1):  # a fork behind the skull, like horns
        s.chain([(0, 0.008, 0.25), (sx * 0.025, 0.028, 0.29), (sx * 0.056, 0.03, 0.335), (sx * 0.052, 0.016, 0.395), (sx * 0.03, 0.004, 0.425)], [0.0125, 0.0105, 0.0085, 0.0058, 0.0012], k=0.007, col=BARK * 1.2)
        s.cone((sx * 0.055, 0.03, 0.33), (sx * 0.086, 0.026, 0.355), 0.0068, 0.0012, k=0.005, col=BARK)
    s.disp(lambda P: (fbm(P, 60, 3) - 0.5) * 0.0035)
    out = [S.body("stick", s, mat("bark"), 0.0019, 13000, wear(0.5, 25), uv=7)]
    b = Sdf()
    L = Loc(b, (0, -0.004, 0.308), rot(x=14), 1.0)
    L.ell((0, 0, 0.004), (0.0265, 0.033, 0.0275), k=0.012, col=BONE)
    L.chain([(0, -0.022, 0.0), (0, -0.056, -0.004), (0, -0.094, -0.016), (0, -0.116, -0.034)], [0.0165, 0.0122, 0.0085, 0.0012], k=0.008, col=BONE)
    L.ell((0, -0.016, -0.018), (0.016, 0.02, 0.0085), k=0.008, col=BONE)
    L.ell((0.0215, -0.017, 0.0045), (0.0108, 0.0125, 0.0115), k=0.003, mode="-", sym=True)
    L.ell((0.0085, -0.056, 0.0035), (0.0035, 0.0095, 0.0032), k=0.002, mode="-", sym=True)
    L.cone((0.013, -0.03, -0.0095), (0.004, -0.106, -0.0275), 0.0011, 0.0006, k=0.001, mode="-", sym=True)
    L.cone((0.0, 0.012, 0.0315), (0.006, -0.02, 0.0285), 0.0012, k=0.001, mode="-")
    out.append(S.body("skull", b, mat("bone"), 0.0014, 13000, lambda P, N, q: mix(bony(0.55)(P, N, q), rgb("#1c1410"), ss(-0.075, -0.115, P[:, 1]) * 0.6), uv=7, ao=0.85))
    out.append(S.eyes("eyes", [(L.p((sx * 0.0165, -0.0165, 0.0045)), 0.0078, VIOLET_L) for sx in (-1, 1)], mat("glow"), 10))
    out.append(crystal("shards", [((0, 0.012, 0.325), (0.0, 0.3, 1), 0.085, 0.0125, VIOLET * 0.5, VIOLET_L), ((0.012, 0.012, 0.322), (0.5, 0.4, 1), 0.055, 0.009, VIOLET * 0.5, VIOLET_L),
                                  ((-0.012, 0.012, 0.322), (-0.55, 0.3, 1), 0.06, 0.009, VIOLET * 0.5, VIOLET_L)]))
    w = lash(Sdf(), (*c(0), -0.075), (*c(0), 0.065), 0.0158, rgb("#5a231a"), 0.0085, 0.0024)
    lash(w, (*c(0.25), 0.225), (*c(0.27), 0.275), 0.0185, FIBRE, 0.0068, 0.0028)
    for x, y, L_ in ((0.017, -0.004, 0.06), (-0.016, 0.004, 0.08), (0.006, 0.02, 0.1)):
        w.cone((x, y, 0.24), (x * 1.2, y, 0.24 - L_), 0.0011, k=0.001, col=FIBRE)
    out.append(S.body("cords", w, mat("cloth"), 0.0015, 11000, wear(0.5, 30), uv=8))
    bd = []
    for x, y, L_ in ((0.017, -0.004, 0.06), (-0.016, 0.004, 0.08), (0.006, 0.02, 0.1)):
        for j, col in enumerate((rgb("#7a2418"), BONE, rgb("#3c5a58"))):
            bd.append((V(x * (1.05 + 0.04 * j), y, 0.222 - L_ * 0.35 * j), 0.0052, col))
    out.append(S.eyes("beads", bd, mat("horn" if "horn" in C.MATS else "bone"), 8))
    out.append(S.spikes("teeth", [([(x * 1.2, y, 0.243 - L_), (x * 1.3, y, 0.228 - L_), (x * 1.1, y - 0.005, 0.205 - L_)], [0.0045, 0.0038, 0.0005], BONE_D, BONE) for x, y, L_ in ((0.017, -0.004, 0.06), (-0.016, 0.004, 0.08), (0.006, 0.02, 0.1))], mat("bone"), seg=7, steps=3))
    blk = rgb("#17151c")
    out.append(lenses("feathers", [feather((sx * 0.012, 0.014, 0.252), (sx * a, 0.55, z), (sx * 0.3, -1, 0.35), L_, 0.0135, blk, t, (sx * 0.01, 0.012, -0.022), i) for i, (sx, a, z, L_, t) in enumerate((
        (1, 0.8, -0.3, 0.1, rgb("#2c2a44")), (-1, 0.8, -0.35, 0.105, rgb("#2c2a44")), (1, 1.1, 0.35, 0.095, rgb("#26243a")), (-1, 1.1, 0.3, 0.09, rgb("#26243a")), (1, 0.3, -0.9, 0.11, rgb("#6a2a1c"))))]))
    return out


# ------------------------------------------------------------------ arrows

def arrow(head, fl0, fl1, shaft=WOOD_L, bind=FIBRE, L=0.74):
    s = Sdf()
    h_ = L / 2
    s.chain([(0.0008, 0, -h_), (-0.0008, 0.0008, 0), (0, 0, h_ - 0.05)], [0.0046, 0.0046, 0.0044], n=3, k=0.002, col=shaft)
    s.ell((0, 0, -h_ + 0.003), (0.0062, 0.0062, 0.009), k=0.003, col=shaft * 0.6)
    s.box((0, 0, -h_ - 0.006), (0.0016, 0.02, 0.011), round=0.0008, k=0.001, mode="-")
    out = [S.body("shaft", s, mat("wood"), 0.0013, 5000, wear(0.5, 25), uv=8)]
    w = lash(Sdf(), (0, 0, h_ - 0.085), (0, 0, h_ - 0.045), 0.0066, bind, 0.0042, 0.0018)
    lash(w, (0, 0, -h_ + 0.125), (0, 0, -h_ + 0.14), 0.0058, bind, 0.0036, 0.0016)
    lash(w, (0, 0, -h_ + 0.018), (0, 0, -h_ + 0.028), 0.0058, bind, 0.0036, 0.0016)
    out.append(S.body("bind", w, mat("cloth"), 0.0011, 4500, wear(0.5, 40), uv=8))
    vn = []
    for i in range(3):
        a = i * 2 * math.pi / 3 + math.pi / 6
        d = V(math.cos(a), math.sin(a), 0)
        t = np.linspace(0, 1, 11)
        hgt = 0.021 * np.sin(math.pi * np.clip(t, 0.03, 1) ** 1.7) ** 0.8
        hgt[[4, 8]] *= 0.8
        pts = [d * (0.0035 + q / 2) + V(0, 0, -h_ + 0.135 - 0.115 * u) for q, u in zip(hgt, t)]
        vn.append((pts, hgt / 2 + 0.0005, np.cross(d, V(0, 0, 1)), fl0 if i else fl1, (fl0 if i else fl1) * 1.3, 0.0007))
    out.append(lenses("fletching", vn))
    return out + head(h_)


def wooden_arrow():
    def head(h_):  # a sharpened, fire-hardened point
        s = Sdf()
        s.chain([(0, 0, h_ - 0.08), (0, 0, h_ - 0.05), (0, 0, h_)], [0.0046, 0.0072, 0.0008], n=1, k=0.002, col=WOOD)
        return [S.body("tip", s, mat("wood"), 0.0011, 1500, lambda P, N, c: mix(c, rgb("#14100c"), ss(h_ - 0.06, h_ - 0.02, P[:, 2])), uv=8)]
    return arrow(head, rgb("#a08c70"), rgb("#6a5a48"))


def stone_arrow():
    def head(h_):
        w = lambda z: 0.0145 * np.clip((h_ - z) / 0.06, 0, 1) ** 0.8 * ss(h_ - 0.075, h_ - 0.058, z) + 0.0045 - 0.0013 * np.abs(np.sin(z * 560))  # noqa: E731
        ch = lambda P, u: 0.0014 * np.abs(np.sin(P[..., 2] * 280 + np.abs(P[..., 1]) * 160)) * ss(0.1, 0.5, u)  # noqa: E731
        return [blade("tip", h_ - 0.08, h_, lambda z: np.where(z > h_ - 0.012, w(z) * np.clip((h_ - z) / 0.012, 0, 1), w(z)), lambda t: 0.0052 - 0.0025 * t, flat=0.1, power=0.7, m="stone", col=FLINT * 1.7, carve=ch, nick=0.0008, vox=0.0009, tris=4000,
                      paint=lambda P, c, t, y, u: mix(c, rgb("#a9adac"), ss(0.6, 1.0, u) * 0.5))]
    return arrow(head, rgb("#4a4440"), rgb("#8e7c66"))


def iron_arrow():
    def head(h_):  # swallow-tailed broadhead
        w = lambda z: np.where(z < h_ - 0.078, 0.0, 0.019 * np.clip((h_ - z) / 0.078, 0, 1) ** 0.85)  # noqa: E731
        tail = lambda P: -(np.maximum(np.abs(P[..., 1]) * -1 + 0.0062, (P[..., 2] - (h_ - 0.062)) + (0.019 - np.abs(P[..., 1])) * 1.4))  # noqa: E731
        s = Sdf()
        s.chain([(0, 0, h_ - 0.09), (0, 0, h_ - 0.05), (0, 0, h_ - 0.012)], [0.0062, 0.0055, 0.001], n=2, k=0.002, col=IRON)
        return [blade("tip", h_ - 0.084, h_, w, lambda t: 0.0021, flat=0.3, nick=0.0006, vox=0.0009, tris=4500, rust=0.35, edge=0.35, cut=lambda P: np.minimum(tail(P), 1) * 0.5), S.body("socket", s, mat("metal"), 0.001, 1500, wear(), uv=7)]
    return arrow(head, rgb("#7c241a"), rgb("#c8b89c"), WOOD * 1.1, LE_L)


def poison_arrow():
    def head(h_):  # a thorn grooved to hold the poison, two barbs, green drops
        s = Sdf()
        s.chain([(0, 0, h_ - 0.085), (0, 0, h_ - 0.05), (0, 0, h_)], [0.0058, 0.0078, 0.0007], n=2, k=0.002, col=rgb("#2a2420"))
        for sy in (-1, 1):
            s.chain([(0, 0, h_ - 0.04), (0, sy * 0.011, h_ - 0.056), (0, sy * 0.0165, h_ - 0.077)], [0.0045, 0.0035, 0.0006], k=0.002, col=rgb("#2a2420"))
        s.chain(helix(h_ - 0.07, h_ - 0.008, lambda t: 0.0085 * (1 - 0.85 * t), 2.0, 0.0, 14), [0.0017] * 14, n=2, k=0.001, mode="-")
        g = Sdf()
        g.chain(helix(h_ - 0.07, h_ - 0.01, lambda t: 0.0068 * (1 - 0.85 * t), 2.0, 0.0, 14), [0.0019] * 14, n=2, k=0.001, col=POISON)
        for a, z, r in ((0.5, 0.072, 0.0034), (2.8, 0.06, 0.0028), (4.4, 0.079, 0.003)):
            g.cone((math.cos(a) * 0.008, math.sin(a) * 0.008, h_ - z), (math.cos(a) * 0.0085, math.sin(a) * 0.0085, h_ - z - 0.008), r, r * 0.4, k=0.002, col=POISON * 1.3)
        return [S.body("tip", s, mat("horn"), 0.0009, 4500, wear(), uv=8), S.body("venom", g, mat("glow"), 0.0009, 3000, None, uv=5, ao=0)]
    C.MATS.setdefault("horn", ("bone", 0.28, 0.0, 0.0, False))
    return arrow(head, rgb("#1c1b20"), rgb("#4c7a24"), WOOD_D * 1.4, rgb("#4c6a2c"))


# ------------------------------------------------------------------ shields

def handle(y, z=0.07, col=LE):
    """Iron-studded strap and grip on the back; the fist sits at the origin."""
    s = Sdf()
    s.chain([(0, y - 0.004, z + 0.02), (0, -0.004, z), (0, 0, 0), (0, -0.004, -z), (0, y - 0.004, -z - 0.02)], [0.011, 0.0125, 0.0155, 0.0125, 0.011], k=0.006, col=col)
    return S.body("handle", s, mat("leather"), 0.0025, 3500, wear(), uv=7)


def planks(r_or_f, y, n, w, col, thick=0.011, bulge=0.0, seed=0):
    """Boards side by side, cut to an outline f(P) (negative inside)."""
    def fn(P):
        q = P[..., 1] - y - bulge * (P[..., 0] ** 2 + P[..., 2] ** 2)
        u = P[..., 0] / w + 100.5
        i = np.floor(u)
        gap = (0.5 - np.abs(u - i - 0.5)) * w
        off = (noise(np.stack([i, i * 0 + seed, i * 0], -1), 1.37, 2) - 0.5) * 0.006
        d = np.abs(q - off) - thick - (noise(P * V(1, 1, 0.1), 70, 2) - 0.5) * 0.003
        return np.maximum(np.maximum(d, r_or_f(P)) * 0.9, 0.0022 - gap)
    return fn


def wooden_shield():
    """Split oak boards in a hoop of living bark, with the forest burned into them."""
    R_, y0 = 0.31, -0.07
    s = Sdf()
    s.fn(planks(lambda P: np.hypot(P[..., 0], P[..., 2]) - R_, y0, 7, 0.088, WOOD_L, 0.0105, 0.28), (-0.33, -0.1, -0.33), (0.33, 0.0, 0.33), k=0.002, col=WOOD_L)
    yf = lambda x, z: y0 - 0.0115 + 0.28 * (x * x + z * z)  # noqa: E731

    tree = []  # burned and carved: a trunk with branches and roots
    tree += [[(0, -0.19), (0.004, -0.05), (0, 0.1), (0.003, 0.2)]]
    for sx in (-1, 1):
        tree += [[(0, 0.0), (sx * 0.06, 0.05), (sx * 0.1, 0.12), (sx * 0.095, 0.175)], [(0, 0.06), (sx * 0.035, 0.11), (sx * 0.05, 0.19)], [(sx * 0.06, 0.05), (sx * 0.125, 0.065), (sx * 0.165, 0.11)],
                 [(0, -0.12), (sx * 0.05, -0.165), (sx * 0.12, -0.17), (sx * 0.16, -0.14)], [(0, -0.15), (sx * 0.035, -0.2), (sx * 0.08, -0.225)]]
    segs = []
    for t in tree:
        p = S.spline(np.array(t), 5)
        segs += [(p[i], p[i + 1]) for i in range(len(p) - 1)]

    def dist(P):
        q = P[..., [0, 2]]
        d = np.full(q.shape[:-1], 9.0, np.float32)
        for a, b in segs:
            ab = b - a
            t = np.clip(((q - a) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)
            d = np.minimum(d, np.linalg.norm(q - a - t[..., None] * ab, axis=-1))
        return d
    s.disp(lambda P: 0.004 * ss(0.0095, 0.004, dist(P)) * (P[..., 1] < y0 + 0.28 * (P[..., 0] ** 2 + P[..., 2] ** 2)))

    def paint(P, N, c):
        i = np.floor(P[:, 0] / 0.088 + 100.5)
        c = c * (0.6 + 0.55 * noise(np.stack([i, i * 0, i * 0], 1), 1.37, 8))[:, None]
        c = mix(c, BARK, ss(0.5, 0.72, fbm(P, 7, 4, 1)) * 0.5) * (0.6 + 0.7 * fbm(P * V(1, 1, 0.12), 60, 3))[:, None]
        return mix(c, rgb("#120d0a"), ss(0.0155, 0.006, dist(P) + (noise(P, 60) - 0.5) * 0.006) * (N[:, 1] < -0.2) * 0.93)
    out = [S.body("boards", s, mat("wood"), 0.0034, 26000, paint, uv=5)]
    h = Sdf()
    rim = [(math.cos(a) * (R_ + 0.004), y0 + 0.28 * R_ * R_ + 0.002 * math.sin(a * 7), math.sin(a) * (R_ + 0.004)) for a in np.linspace(0, 2 * math.pi, 33)]
    h.chain(rim, [0.0155 + 0.0022 * math.sin(i * 2.3) for i in range(33)], n=3, k=0.004, col=BARK * 1.3)
    for a, L, t in ((1.1, 0.07, 0.5), (2.5, 0.06, -0.5), (4.1, 0.065, 0.6), (5.6, 0.05, -0.6)):
        b = V(math.cos(a) * R_, y0 + 0.027, math.sin(a) * R_)
        d = nrm(V(math.cos(a + t), -0.15, math.sin(a + t)))
        h.chain([tuple(b), tuple(b + d * L * 0.6), tuple(b + d * L + V(0, 0, 0.012))], [0.0105, 0.0068, 0.0018], k=0.006, col=BARK * 1.2)
    h.disp(lambda P: (fbm(P, 50, 3) - 0.5) * 0.006)
    out.append(S.body("hoop", h, mat("bark"), 0.0034, 14000, lambda P, N, c: mix(wear(0.5, 14)(P, N, c), MOSS, ss(0.55, 0.7, fbm(P, 10, 3, 9)) * 0.8), uv=6))
    w = Sdf()
    for i in range(12):
        a = i * 2 * math.pi / 12 + 0.26
        p = V(math.cos(a), 0, math.sin(a))
        t = V(-math.sin(a), 0, math.cos(a))
        o = p * (R_ - 0.004) + V(0, y0 + 0.028, 0)
        for j in (-1, 0, 1):
            w.chain([tuple(o + t * j * 0.0085 - p * 0.024 + V(0, -0.018, 0)), tuple(o + t * j * 0.008 + p * 0.003 + V(0, -0.02, 0)), tuple(o + t * j * 0.0078 + p * 0.0265), tuple(o + t * j * 0.008 + p * 0.003 + V(0, 0.02, 0)), tuple(o + t * j * 0.0085 - p * 0.024 + V(0, 0.013, 0))],
                    [0.0046] * 5, n=3, k=0.002, col=FIBRE)
    out.append(S.body("fibre", w, mat("cloth"), 0.0026, 13000, wear(0.5, 25), uv=7))
    out.append(handle(y0 + 0.012))
    lv = []
    for a in (1.12, 2.46, 4.15):
        p = V(math.cos(a) * (R_ + 0.05), y0 + 0.01, math.sin(a) * (R_ + 0.05))
        for q in (-0.6, 0.5):
            lv.append(leaf(p, (math.cos(a + q), -0.3, math.sin(a + q)), (0.1, -1, 0.2), 0.058, 0.0165, bend=(0, -0.008, -0.01)))
    del yf
    out.append(lenses("leaves", lv))
    return out


def reinforced_shield():
    """Round war shield in wine red and bone, iron rays from a boss shaped like a snarling wolf."""
    R_, y0 = 0.345, -0.075
    s = Sdf()
    s.fn(planks(lambda P: np.hypot(P[..., 0], P[..., 2]) - R_, y0, 7, 0.094, WOOD, 0.0095, 0.33), (-0.36, -0.1, -0.36), (0.36, 0.01, 0.36), k=0.002, col=WOOD)
    wine, cream = rgb("#5c1d16"), rgb("#a8987a")

    def paint(P, N, c):
        r, a = np.hypot(P[:, 0], P[:, 2]), np.arctan2(P[:, 2], P[:, 0])
        swirl = np.mod((a + r * 4.2) / (2 * math.pi) * 4, 1.0)
        col = np.where((swirl < 0.5)[:, None], wine, cream)
        n = fbm(P * V(1, 1, 0.4), 16, 4, 3)
        wood = c * (0.6 + 0.7 * fbm(P * V(1, 1, 0.12), 60, 3))[:, None]
        worn = ss(0.6, 0.7, n) * 0.85
        scratch = ss(0.02, 0.008, np.abs(fbm(P * V(1, 1, 1), 5, 2, 7) - 0.5)) * 0.8
        q = np.where(N[:, 1] < -0.2, (1 - worn) * (1 - scratch), 0)
        return mix(wood, col * (0.7 + 0.5 * n)[:, None], q * 0.92)
    out = [S.body("boards", s, mat("wood"), 0.0036, 24000, paint, uv=5)]
    y_at = lambda r: y0 + 0.33 * r * r  # noqa: E731
    m = Sdf()
    rim = [(math.cos(a) * R_, y_at(R_), math.sin(a) * R_) for a in np.linspace(0, 2 * math.pi, 33)]
    lea = Sdf()
    lea.chain(rim, [0.0145] * 33, n=3, k=0.003, col=LE)
    out.append(S.body("edge", lea, mat("leather"), 0.0034, 9000, wear(0.5, 14), uv=6))
    for i in range(4):  # straps of iron ending in arrow points
        a = i * math.pi / 2 + math.pi / 4
        d = V(math.cos(a), 0, math.sin(a))
        pts = [tuple(d * r + V(0, y_at(r) - 0.013, 0)) for r in (0.08, 0.15, 0.22, 0.29, 0.335)]
        m.chain(pts, [0.0215, 0.016, 0.0135, 0.0165, 0.01], n=3, k=0.003, col=IRON, squash=((0, 1, 0), 0.25))
        t = V(-math.sin(a), 0, math.cos(a))
        for sg in (-1, 1):
            m.cone(d * 0.285 + V(0, y_at(0.285) - 0.0125, 0), d * 0.245 + t * sg * 0.034 + V(0, y_at(0.245) - 0.0125, 0), 0.011, 0.003, k=0.004, col=IRON, squash=((0, 1, 0), 0.35))
        for r in (0.13, 0.2, 0.31):
            m.ell(d * r + V(0, y_at(r) - 0.0175, 0), (0.0065, 0.0045, 0.0065), k=0.001, col=BRASS)
    for i in range(16):
        a = i * math.pi / 8 + 0.2
        m.ell((math.cos(a) * R_, y_at(R_) - 0.0145, math.sin(a) * R_), (0.0068, 0.0045, 0.0068), k=0.001, col=IRON * 1.4)
    m.fn(lambda P: np.maximum(np.abs(P[..., 1] - y0 + 0.014) - 0.006, np.hypot(P[..., 0], P[..., 2]) - 0.1) * 0.9, (-0.11, y0 - 0.025, -0.11), (0.11, y0, 0.11), k=0.004, col=IRON)
    m.ell((0, y0 - 0.005, 0), (0.073, 0.05, 0.073), k=0.012, col=IRON)
    H_ = Loc(m, (0, y0 - 0.038, 0.004), rot(x=12), 0.4)
    wolf_head(H_, IRON * 1.15, IRON * 0.85)
    out.append(S.body("iron", m, mat("metal"), 0.0026, 42000, wear(0.55, 16, 0.42), uv=6, ao=0.8, width=0.004))
    out.append(S.spikes("teeth", teeth(H_), mat("bone"), seg=6, steps=2))
    out.append(S.eyes("eyes", [(H_.p((sx * 0.05, -0.083, 0.02)), 0.0055, rgb("#c08a2c")) for sx in (-1, 1)], mat("wet"), 10))
    out.append(handle(y0 + 0.01))
    return out


def heater(z):
    """Half width of the iron shield at height z."""
    return np.where(z > 0.2, 0.245, 0.245 * np.sqrt(np.clip((z + 0.43) / 0.63, 0, 1)) ** 1.25)


def iron_shield():
    """The Guardian's shield: a forged plate with a crowned, rooted tree in brass, horned at the shoulders."""
    y0, z1 = -0.085, 0.33

    def face(P):  # height of the plate: keeled and curved
        return y0 + 0.95 * P[..., 0] ** 2 + 0.16 * np.abs(P[..., 0]) + 0.1 * np.clip(P[..., 2], -1, 0) ** 2

    def outline(P, grow=0.0):
        z = P[..., 2]
        top = z1 + 0.6 * np.abs(P[..., 0]) ** 1.5 * 1.1 - 0.03 * np.cos(np.clip(np.abs(P[..., 0]) / 0.11, 0, 1) * math.pi)
        return np.maximum((np.abs(P[..., 0]) - heater(z) - grow) * 0.75, (z - top - grow) * 0.85)
    s = Sdf()
    lo, hi = (-0.27, -0.12, -0.45), (0.27, 0.06, 0.46)
    s.fn(lambda P: np.maximum((np.abs(P[..., 1] - face(P)) - 0.0058) * 0.8, outline(P)), lo, hi, k=0.002, col=IRON * 1.25)
    s.fn(lambda P: np.maximum((np.abs(P[..., 1] - face(P) + 0.003) - 0.0085) * 0.8, np.abs(outline(P) + 0.011) - 0.011), lo, hi, k=0.002, col=IRON * 0.8)
    s.fn(lambda P: np.maximum((np.abs(P[..., 1] - face(P) + 0.005) - 0.0085) * 0.8, np.abs(outline(P) + 0.0255) - 0.0028), lo, hi, k=0.002, col=BRASS)
    b = Sdf()

    def on(x, z, off=0.0095):
        return (x, float(face(V(x, 0, z))) - off, z)
    br = [([(0, -0.2), (0.004, -0.05), (0, 0.08), (0, 0.17)], [0.017, 0.0135, 0.0115, 0.006])]
    for sx in (-1, 1):
        br += [([(0, 0.0), (sx * 0.05, 0.045), (sx * 0.095, 0.1), (sx * 0.1, 0.17), (sx * 0.075, 0.215)], [0.0105, 0.0092, 0.0078, 0.0055, 0.0022]),
               ([(sx * 0.07, 0.065), (sx * 0.12, 0.075), (sx * 0.16, 0.12), (sx * 0.165, 0.18)], [0.0075, 0.0065, 0.005, 0.0018]),
               ([(0, 0.06), (sx * 0.03, 0.11), (sx * 0.045, 0.17), (sx * 0.03, 0.235)], [0.0085, 0.0072, 0.0055, 0.0018]),
               ([(0, -0.13), (sx * 0.035, -0.175), (sx * 0.085, -0.175), (sx * 0.115, -0.13), (sx * 0.1, -0.095)], [0.0115, 0.0088, 0.0072, 0.0052, 0.0018]),
               ([(0, -0.17), (sx * 0.022, -0.225), (sx * 0.05, -0.25), (sx * 0.045, -0.285)], [0.0095, 0.0075, 0.0055, 0.0018])]
    for p, r in br:
        b.chain([on(x, z) for x, z in p], r, n=6, k=0.004, col=BRASS * 1.1)
    b.ell(on(0, 0.02, 0.013), (0.034, 0.012, 0.034), k=0.004, col=BRASS).ell(on(0, 0.02, 0.026), (0.023, 0.012, 0.023), k=0.002, mode="-")
    for x in np.linspace(-0.2, 0.2, 5):
        s.ell((x, float(face(V(x, 0, 0))) - 0.0125, z1 + 0.66 * abs(x) ** 1.5 - 0.022 - 0.028 * math.cos(min(abs(x) / 0.11, 1) * math.pi) * 1.05), (0.0078, 0.0055, 0.0078), k=0.001, col=BRASS * 1.1)
    for z in (0.22, 0.1, -0.02, -0.14, -0.25):
        for sx in (-1, 1):
            x = sx * (float(heater(np.array(z))) * 1.0 - 0.0115)
            s.ell((x, float(face(V(x, 0, z))) - 0.0125, z), (0.0075, 0.0055, 0.0075), k=0.001, col=IRON * 1.5)

    def paint(P, N, c):
        n = fbm(P, 9, 4, 3)
        c = mix(c, RUST, ss(0.55, 0.75, n + 0.15 * ss(0.0, -0.4, P[:, 2])) * 0.5) * (0.6 + 0.65 * fbm(P, 34, 3, 2))[:, None]
        cut = ss(0.014, 0.004, np.abs(fbm(P * V(1, 1, 0.8), 4, 2, 12) - 0.5)) * 0.5  # sword cuts shine
        return mix(c, STEEL, cut * (N[:, 1] < 0))
    out = [S.body("plate", s, mat("metal"), 0.0031, 42000, paint, uv=5, ao=0.6, width=0.004), S.body("tree", b, mat("metal"), 0.0026, 16000, wear(0.6, 22, 0.4), uv=6, ao=0.75)]
    out.append(crystal("heart", [(on(0, 0.02, 0.006), (0, -1, 0.0), 0.022, 0.0185, RUNE * 0.45, RUNE_L)]))
    horns = []
    for sx in (-1, 1):  # forged antler horns at the corners
        o = V(sx * 0.215, float(face(V(0.215, 0, 0))) - 0.002, 0.385)
        horns += [([o, o + V(sx * 0.028, -0.006, 0.035), o + V(sx * 0.03, -0.01, 0.085), o + V(sx * 0.008, -0.012, 0.13)], [0.0125, 0.011, 0.0078, 0.0008], IRON, STEEL), ([o + V(sx * 0.026, -0.006, 0.035), o + V(sx * 0.058, -0.012, 0.058), o + V(sx * 0.064, -0.014, 0.09)], [0.009, 0.0065, 0.0008], IRON, STEEL)]
    out.append(S.spikes("horns", horns, mat("metal"), seg=9, steps=5))
    out.append(handle(y0 + 0.012))
    return out


# ------------------------------------------------------------------ build

#       id: (maker, triangles, texture size, bake reach)
ARMS = {
    "wooden_sword": (wooden_sword, 3200, 1024, 0.005), "stone_sword": (stone_sword, 3600, 1024, 0.005), "copper_sword": (copper_sword, 4200, 1024, 0.004), "iron_sword": (iron_sword, 4600, 1024, 0.004),
    "forestblade": (forestblade, 6000, 1024, 0.004), "copper_dagger": (copper_dagger, 3200, 1024, 0.003), "iron_dagger": (iron_dagger, 3200, 1024, 0.003), "bone_dagger": (bone_dagger, 3200, 1024, 0.004),
    "bone_spear": (bone_spear, 4200, 1024, 0.005), "bear_claw_dagger": (bear_claw_dagger, 2800, 1024, 0.004), "wooden_bow": (wooden_bow, 3600, 1024, 0.005), "hunter_bow": (hunter_bow, 4400, 1024, 0.005),
    "wooden_staff": (wooden_staff, 4000, 1024, 0.005), "forest_staff": (forest_staff, 7000, 1024, 0.005), "shaman_wand": (shaman_wand, 4800, 1024, 0.004), "wooden_arrow": (wooden_arrow, 700, 512, 0.002),
    "stone_arrow": (stone_arrow, 900, 512, 0.002), "iron_arrow": (iron_arrow, 900, 512, 0.002), "poison_arrow": (poison_arrow, 1100, 512, 0.002), "wooden_shield": (wooden_shield, 6000, 1024, 0.008),
    "reinforced_shield": (reinforced_shield, 7000, 1024, 0.007), "iron_shield": (iron_shield, 6500, 1024, 0.007),
}


def check_picture(name, parts, folder):
    P = np.vstack([S.verts(o) for o in parts])
    lo, hi = P.min(0), P.max(0)
    if "shield" not in name:  # lying on its side, flat face to the camera
        M = rot(x=90)
        for o in parts:
            o.data.transform(__import__("mathutils").Matrix(M.tolist()).to_4x4())
        P = P @ M.T
        lo, hi = P.min(0), P.max(0)
    sc, cam = C.studio((800, 800) if "shield" in name else (1400, 560), 24, ground=False, extent=float(np.linalg.norm(hi - lo)) / 2 * 1.1, centre=(lo + hi) / 2)
    C.fit(sc, cam, P, 14 if "shield" in name else -80, 8, margin=1.04)
    sc.render.filepath = os.path.join(folder, name + ".png")
    bpy.ops.render.render(write_still=True)


def light(name, parts, total, size, reach):
    """Detailed parts -> one light, baked object."""
    locks = [p for p in parts if "stations" in p]
    solid = [p for p in parts if p not in locks]
    heavy = sum(G.tris(p) for p in parts)
    lows = G.unwrap([G.decimated(p, t) for p, t in zip(solid, G.budget(solid, total))], size)
    im = G.bake(name, [(lo, [hi]) for lo, hi in zip(lows, solid)], size, reach)
    if not any(p.data.materials[0].name == "glow" for p in solid):
        im.pop("glow")
    m = G.baked_material(name, im)
    for lo in lows:
        lo.data.materials.clear()
        lo.data.materials.append(m)
        S.set_colour(lo.data, np.ones((len(lo.data.vertices), 3), np.float32))
    soft = [G.light_locks(p) for p in locks]
    for p in parts:
        bpy.data.objects.remove(p)
    ob = S.join(name, lows + soft)
    print("ARMS %-18s %7d -> %5d tris" % (name, heavy, G.tris(ob)), np.ptp(S.verts(ob), 0).round(2), flush=True)
    return ob


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = next((a[5:].split(",") for a in argv if a.startswith("only=")), list(ARMS))
    folder = next((a[5:] for a in argv if a.startswith("look=")), None)
    C.MATS["horn"] = ("bone", 0.28, 0.0, 0.0, False)
    os.makedirs(OUT, exist_ok=True)
    import resources3d
    for name in names:
        fn, total, size, reach = ARMS[name]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        parts = fn()
        if folder:
            check_picture(name, parts, folder)
            print("LOOK", name, flush=True)
            continue
        ob = light(name, parts, total, size, reach)
        G.select([ob], ob)
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + ".gltf"), export_format="GLTF_SEPARATE", export_texture_dir="textures", use_selection=True,
                                  export_apply=True, export_vertex_color="MATERIAL", export_normals=True, export_yup=True, export_extras=False, export_cameras=False, export_lights=False)
        resources3d.refresh(name)


if __name__ == "__main__":
    main()

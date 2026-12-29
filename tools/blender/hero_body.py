"""New bodies for the hero, proposals (Blender, headless): one athletic figure on the same skeleton, dressed
in four ways. Cloth breaks into real folds where it is squeezed, every edge has its trim and stitches,
boots and bracers follow the leg and the arm. The first, a_wanderer, is the hero of the game without armour:
hero_game.py makes him light. This script only takes pictures.

Run:
  Blender -b --factory-startup --python tools/blender/hero_body.py -- out=/dir only=a_wanderer [rough=1.4] [views=front,back,close]
"""
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import creatures as C  # noqa: E402
import hero as H  # noqa: E402
import hero_faces as F  # noqa: E402
import hero_sculpt as HS  # noqa: E402
import sculpt as S  # noqa: E402
from creatures import band, mat, mix  # noqa: E402
from sculpt import V, fbm, lerp, noise, nrm, rgb, rot, smoothstep  # noqa: E402

Sdf = F.Local
F.Local.REACH = 0.06
ROUGH = 1.0  # > 1 = coarser and quicker

BASE = dict(shirt="#a3957a", cloth="#5b5140", trousers="#37322b", leather="#4a2f1e", dark="#271a12", pale="#7a5535", boots="#3d281a", metal="#77726b", brass="#94773f",
            cloak=None, fur=None, vest="quilt", sleeves="linen", boot="strapped", skirt=0.74, hood=False, pauldron=None, knees=False)
VARIANTS = {
    # Today's hero grown up: linen shirt, fitted quilted vest, wolf fur and the red cloak.
    "a_wanderer": dict(cloth="#5d5341", cloak="#5c1d16", fur="#5b5249", skirt=0.735),
    # A man of the woods: laced leather jerkin over a green tunic, hood and moss cloak, one leather shoulder.
    "b_ranger": dict(shirt="#4a4c33", cloth="#4b3020", trousers="#3a3126", cloak="#2f3a28", vest="jerkin", sleeves="wool", hood=True, pauldron="one", skirt=0.62, leather="#54361f"),
    # A sword for hire: riveted brigandine, mail under it, leather shoulders and knees.
    "c_mercenary": dict(shirt="#6e6350", cloth="#371a17", trousers="#2b2a2a", leather="#33241b", boots="#2a1d15", vest="brigandine", sleeves="mail", pauldron="two", knees=True, skirt=0.66),
    # From the north: fur vest, bare arms, broad belt, boots bound with fur.
    "d_northman": dict(shirt="#6b5a45", cloth="#46301f", trousers="#40382d", fur="#54432f", vest="hide", sleeves="bare", boot="bound", skirt=0.64),
}


# ------------------------------------------------------------------ shapes shared by all

def arm_axis(z):
    return np.interp(z, [0.74, 0.89, 1.15, 1.43], [0.26, 0.255, 0.235, 0.2]).astype(np.float32), np.interp(z, [0.74, 0.89, 1.15, 1.43], [-0.05, -0.035, 0.0, 0.01]).astype(np.float32)


def leg_axis(z):
    return np.interp(z, [0.07, 0.53, 0.95], [0.108, 0.105, 0.095]).astype(np.float32), np.interp(z, [0.07, 0.53, 0.95], [0.01, -0.008, 0.0]).astype(np.float32)


def on(axis, sx, z, dy=0.0):
    x, y = axis(z)
    return V(sx * float(x), float(y) + dy, z)


def limb(P, axis):
    """Angle round a limb and its side."""
    x, y = axis(P[..., 2])
    return np.arctan2(np.abs(P[..., 0]) - x, -(P[..., 1] - y)), np.sign(P[..., 0])


def crest(n, p=1.6):
    """Narrow ridges with broad hollows between them: how cloth breaks."""
    return np.clip(1 - np.abs(2 * n - 1) * 2.6, 0, 1) ** p


def crumple(P, axis, seed=0, turns=1.1, fine=17.0, tilt=0.02):
    """Folds round a limb: rings that run aslant, meet and die out."""
    a, s = limb(P, axis)
    z = P[..., 2]
    q = lambda k, sd: np.stack([np.cos(a) * turns + s * 3.3, np.sin(a) * turns + sd * 5.1, (z + k * tilt * np.sin(a + sd)) * fine], -1).astype(np.float32)  # noqa: E731
    return np.maximum(crest(noise(q(1.0, seed), 1, seed)), 0.85 * crest(noise(q(-1.6, seed + 1), 1.15, seed + 3)))


def bump(z, c, w):
    return np.exp(-((z - c) / w) ** 2)


#          z     half width, front y, back y: the outline of a strong man seen from the front and from the side
FIGURE = [(0.84, 0.150, -0.070, 0.100), (0.90, 0.166, -0.088, 0.122), (0.96, 0.165, -0.094, 0.120), (1.02, 0.146, -0.096, 0.092), (1.08, 0.130, -0.098, 0.074), (1.14, 0.131, -0.102, 0.074),
          (1.22, 0.147, -0.110, 0.090), (1.30, 0.163, -0.120, 0.110), (1.37, 0.163, -0.112, 0.118), (1.42, 0.145, -0.088, 0.112), (1.46, 0.105, -0.058, 0.096), (1.50, 0.066, -0.040, 0.082)]
SKIRT = [(0.60, 0.200, -0.138, 0.148), (0.70, 0.202, -0.138, 0.148), (0.80, 0.203, -0.132, 0.146), (0.90, 0.190, -0.120, 0.138), (0.96, 0.168, -0.106, 0.124), (1.02, 0.148, -0.099, 0.096), (1.08, 0.132, -0.099, 0.077), (1.14, 0.132, -0.103, 0.076)]


def loft(rows, grow):
    """A body from its outline: at each height an oval with its own width, front and back."""
    T = S.spline(rows, 12)

    def f(P):
        z = P[..., 2]
        w, a, b = (np.interp(z, T[:, 0], T[:, k]).astype(np.float32) for k in (1, 2, 3))
        c = (a + b) / 2
        w, d = w + grow, (b - a) / 2 + grow
        x, y = P[..., 0], P[..., 1] - c
        k0 = np.sqrt((x / w) ** 2 + (y / d) ** 2)
        k1 = np.sqrt((x / (w * w)) ** 2 + (y / (d * d)) ** 2)
        v = np.where(k1 > 1e-6, k0 * (k0 - 1) / np.maximum(k1, 1e-6), -np.minimum(w, d))
        return np.maximum(v, np.maximum(z - rows[-1][0] - grow, rows[0][0] - z))
    m = max(q[1] for q in rows) + grow
    return f, (-m, min(q[2] for q in rows) - grow, rows[0][0]), (m, max(q[3] for q in rows) + grow, rows[-1][0] + grow)


def trunk(grow=0.0, col=(0.5, 0.5, 0.5), k=1.0):
    """Chest over a narrow waist, broad back, hollow loins; grow = the thickness of what is worn on it."""
    g = grow
    t = Sdf()
    f, lo, hi = loft(FIGURE, g)
    t.fn(f, lo, hi, k=0.02, col=col)
    t.ell((0.080, -0.074, 1.345), (0.092 + g, (0.043 if g == 0 else 0.038) + g, 0.066 + g), rot(z=-20, y=10), k=0.045 * k, col=col, sym=True)  # breast
    t.ell((0.134, 0.036, 1.285), (0.046 + g, 0.066 + g, 0.115 + g), rot(y=9), k=0.040 * k, col=col, sym=True)  # the broad back
    t.ell((0.080, 0.080, 1.375), (0.070 + g, 0.040 + g, 0.078 + g), rot(z=14), k=0.035 * k, col=col, sym=True)  # shoulder blades
    t.cone((0.026, 0.034, 1.525), (0.172, 0.014, 1.440), 0.040 + g, 0.042 + g, k=0.045 * k, col=col, sym=True)  # from the neck to the shoulders
    return t


def arm_shape(s, sx, col, grow=0.0, k=1.0, wrist=True):
    """Shoulder, both sides of the upper arm, elbow and the swelling of the forearm."""
    g, f = grow, lambda x, y, z: V(sx * x, y, z)
    s.chain([f(0.215, 0.005, 1.33), f(0.232, 0.004, 1.16), f(0.249, -0.022, 0.99), f(0.255, -0.035, 0.885)][:4 if wrist else 2], [0.0405 + g, 0.0345 + g, 0.0310 + g, 0.0250 + g][:4 if wrist else 2], k=0.004, n=12, col=col)
    s.ell(f(0.211, 0.008, 1.392), (0.050 + g, 0.057 + g, 0.078 + g), rot(y=sx * 9), k=0.034 * k, col=col)
    s.ell(f(0.221, -0.013, 1.270), (0.0345 + g, 0.0340 + g, 0.082 + g), k=0.032 * k, col=col)
    s.ell(f(0.224, 0.021, 1.295), (0.0355 + g, 0.0310 + g, 0.090 + g), k=0.032 * k, col=col)
    if wrist:
        s.ell(f(0.250, -0.002, 1.085), (0.0300 + g, 0.0335 + g, 0.080 + g), rot(y=-sx * 6), k=0.022 * k, col=col)
        s.ell(f(0.227, -0.016, 1.098), (0.0210 + g, 0.0270 + g, 0.066 + g), k=0.020 * k, col=col)


def leg_shape(s, sx, col, grow=0.0, k=1.0, low=True):
    """Thigh swept outwards, narrow knee, calf set back and high."""
    g, f = grow, lambda x, y, z: V(sx * x, y, z)
    s.chain([f(0.098, 0.004, 0.90), f(0.108, 0.000, 0.76), f(0.106, -0.006, 0.60), f(0.105, -0.010, 0.52)], [0.076 + g, 0.066 + g, 0.050 + g, 0.045 + g], k=0.004, n=12, col=col)
    s.ell(f(0.134, -0.016, 0.745), (0.044 + g, 0.058 + g, 0.135 + g), rot(y=sx * 4), k=0.022 * k, col=col)
    s.ell(f(0.104, -0.046, 0.755), (0.042 + g, 0.040 + g, 0.140 + g), k=0.020 * k, col=col)
    s.ell(f(0.083, -0.038, 0.615), (0.030 + g, 0.034 + g, 0.056 + g), k=0.018 * k, col=col)
    s.ell(f(0.104, 0.044, 0.750), (0.052 + g, 0.040 + g, 0.140 + g), k=0.022 * k, col=col)
    s.ell(f(0.080, 0.078, 0.925), (0.078 + g, 0.062 + g, 0.082 + g), k=0.030 * k, col=col)
    s.ell(f(0.105, -0.036, 0.532), (0.032 + g, 0.024 + g, 0.040 + g), k=0.018 * k, col=col)
    if low:
        s.chain([f(0.105, -0.004, 0.52), f(0.107, 0.002, 0.40), f(0.108, 0.006, 0.22), f(0.108, 0.012, 0.07)], [0.044 + g, 0.041 + g, 0.033 + g, 0.030 + g], k=0.004, n=12, col=col)
        s.ell(f(0.127, 0.034, 0.385), (0.030 + g, 0.040 + g, 0.092 + g), rot(y=sx * 5), k=0.020 * k, col=col)
        s.ell(f(0.091, 0.036, 0.365), (0.032 + g, 0.042 + g, 0.098 + g), rot(y=-sx * 4), k=0.020 * k, col=col)


SKIN = rgb("#a87c62")


def skin_paint(P, N, c):
    c = mix(c, rgb("#a3573f"), smoothstep(0.45, 0.7, fbm(P, 9, 3, 2)) * 0.22)
    return mix(c, rgb("#7a4a35"), smoothstep(0.55, 0.8, fbm(P, 14, 4, 5)) * 0.25)


def chest():
    """The bare trunk with its muscles."""
    t = trunk(0.0, SKIN, 0.8)
    for sx in (-1, 1):
        arm_shape(t, sx, SKIN, 0.0, 0.9)
    for z, w, h in ((1.238, 0.033, 0.029), (1.180, 0.032, 0.029), (1.122, 0.031, 0.029)):
        t.ell((0.0315, -0.0905, z), (w, 0.0170, h), rot(z=-8), k=0.016, col=SKIN, sym=True)
    t.ell((0.028, -0.082, 1.050), (0.036, 0.018, 0.056), k=0.025, col=SKIN, sym=True)
    t.ell((0.098, -0.030, 1.085), (0.034, 0.056, 0.062), rot(y=8), k=0.045, col=SKIN, sym=True)
    t.cone((0.016, -0.066, 1.440), (0.150, -0.016, 1.462), 0.0065, 0.0070, k=0.030, col=SKIN, sym=True)
    t.ell((0, -0.124, 1.33), (0.004, 0.008, 0.066), k=0.018, mode="-")
    t.chain([(0, 0.134, 1.38), (0, 0.124, 1.28), (0, 0.094, 1.14), (0, 0.100, 1.04)], [0.010, 0.012, 0.013, 0.010], k=0.030, mode="-")
    t.ell((0.030, 0.062, 1.12), (0.026, 0.020, 0.110), k=0.030, col=SKIN, sym=True)
    t.ell((0, 0.02, 1.62), (0.05, 0.05, 0.12), k=0.02, mode="-")
    return t


def bare(only=("chest", "sleeves"), low=0.93):
    """Trunk and arms cut from one field, so the shoulder has no seam."""
    out = []
    for name in only:
        t = chest()
        cut = lambda P: 0.172 - np.abs(P[..., 0]) + 9 * np.maximum(0, 0.93 - P[..., 2]) * 0  # noqa: E731
        if name == "chest":
            t.clip(lambda P: -cut(P) - 0.004, k=0.0005).clip(lambda P: low - P[..., 2])
        else:
            t.clip(cut, k=0.0005)
        out.append(body("bare_arm" if name == "sleeves" else name, t, "skin", 0.0040, 24000, skin_paint, uv=7))
    return out


def undressed(p):
    """Only the build of the body, in linen drawers."""
    l, d = Sdf(), Sdf()
    for sx in (-1, 1):
        leg_shape(l, sx, SKIN, 0.0, 0.8)
        leg_shape(d, sx, rgb(p["shirt"]), 0.007, 1.3, low=False)
        g = V(sx * 0.108, 0.01, 0)
        l.ell(g + V(0, 0.018, 0.036), (0.030, 0.040, 0.036), k=0.045, col=SKIN)
        l.chain([g + V(0, -0.010, 0.070), g + V(sx * 0.003, -0.062, 0.046), g + V(sx * 0.008, -0.115, 0.026)], [0.032, 0.031, 0.022], k=0.025, col=SKIN)
        l.ell(g + V(sx * 0.008, -0.095, 0.024), (0.041, 0.052, 0.022), k=0.02, col=SKIN)
        for i in range(5):
            x, y, q = -0.024 + i * 0.0148, -0.150 + (0, 0.001, 0.006, 0.013, 0.023)[i], (0.0125, 0.0095, 0.009, 0.0085, 0.008)[i]
            l.cone(g + V(sx * (0.008 + x), y + 0.020, q + 0.004), g + V(sx * (0.008 + x * 1.05), y - 0.008, q + 0.001), q, q * 0.92, k=0.005, col=SKIN)
    f, lo, hi = loft(FIGURE, 0.007)
    d.fn(f, lo, hi, k=0.03, col=rgb(p["shirt"]))
    d.disp(lambda P: -0.004 * crest(noise(P * V(1, 1, 1.4), 15, 4)))
    d.clip(lambda P: P[..., 2] - 1.035, k=0.004).clip(lambda P: 0.735 - P[..., 2], k=0.004)
    l.clip(lambda P: -P[..., 2])
    fists = hands(p)
    bpy.data.objects.remove(fists[1])
    return {"Torso": bare(("chest",)), "Arms": bare(("sleeves",)), "Hands": fists[:1],
            "Legs": [body("legs", l, "skin", 0.0044, 26000, skin_paint, uv=7), body("drawers", d, "cloth", 0.0050, 12000, cloth())]}


def neck_hole(s, r=1.0, low=0.0):
    s.ell((0, -0.055, 1.545 - low), (0.074 * r, 0.105 * r, 0.090 * r + low), k=0.010, mode="-")
    return s


def wear(sdf, P, N, col, pale, amount=0.55, h=0.0032):
    """Rubbed edges: paler where the surface bulges."""
    e = sdf.eval(P)
    b = np.clip(1 - (e - sdf.eval(P - N * h)) / np.maximum(sdf.eval(P + N * h) - e, h * 0.4), 0, 1)
    return mix(col, pale, smoothstep(0.22, 0.75, b * (0.5 + fbm(P, 40, 3, 5))) * amount)


def leather(sdf, pale):
    def f(P, N, col):
        col = col * (0.62 + 0.76 * fbm(P, 9, 4, 2))[:, None]
        col = mix(col, rgb("#120c08"), smoothstep(0.56, 0.72, fbm(P, 24, 3, 8)) * 0.35)
        return C.grime(P, wear(sdf, P, N, col, pale), 0.3, 3)
    return f


def cloth(stain="#2a2219", amount=0.45):
    def f(P, N, col):
        col = mix(col, rgb(stain), smoothstep(0.46, 0.76, fbm(P, 5, 4, 8)) * amount)
        return C.grime(P, col, 0.5, 3, lo=0.78)
    return f


def steel(P, N, c):
    return mix(c * (0.6 + 0.8 * fbm(P, 26, 3))[:, None], rgb("#4a2c1a"), smoothstep(0.55, 0.75, fbm(P, 18, 4, 4)) * 0.5)


def body(name, sdf, kind, vox, tris, paint=None, **kw):
    return S.body(name, sdf, mat(kind), vox * ROUGH, None if ROUGH > 1 else tris, paint, **{"width": 0.006, "uv": 8 if kind == "cloth" else 5, "ao": 0.6, **kw})


# ------------------------------------------------------------------ small things laid on a surface

def curve(base, g, off, lo, hi, gap, seed=1, lift=0.0, tries=30000):
    """Points on base = lift where g = off, about gap apart, and the frames there (along the line, across, out)."""
    rng = np.random.default_rng(seed)
    P = (np.array(lo) + rng.random((tries, 3)) * (np.array(hi) - np.array(lo))).astype(np.float32)
    grad = lambda f, Q: np.stack([f(Q + e) - f(Q - e) for e in np.eye(3, dtype=np.float32) * 0.002], -1) / 0.004  # noqa: E731
    f2 = lambda Q: g(Q) - off  # noqa: E731
    near = np.abs(base.eval(P) - lift) < 0.03
    P = P[near]
    P = P[np.abs(f2(P)) < 0.03]
    for _ in range(7):
        for f in (lambda Q: base.eval(Q) - lift, f2):
            G = grad(f, P)
            P = P - G * (f(P) / np.maximum((G * G).sum(-1), 0.05))[:, None].clip(-0.02, 0.02)
    ok = (np.abs(base.eval(P) - lift) < 0.0012) & (np.abs(f2(P)) < 0.0012) & ((P > np.array(lo) - 0.004) & (P < np.array(hi) + 0.004)).all(1)
    P = P[ok]
    keep, cells = [], {}
    order = np.argsort(np.arctan2(P[:, 0], P[:, 1]) + 0.0 * P[:, 2])
    for i in order:
        c = tuple((P[i] // gap).astype(int))
        if all(((P[i] - P[j]) ** 2).sum() >= gap * gap for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1) for j in cells.get((c[0] + dx, c[1] + dy, c[2] + dz), ())):
            cells.setdefault(c, []).append(i)
            keep.append(i)
    P = P[keep]
    if not len(P):
        return P, np.zeros((0, 3, 3), np.float32)
    N = base.normal(P)
    T = nrm(np.cross(N, nrm(grad(f2, P))))
    return P, np.stack([T, np.cross(N, T), N], -1)


def ball(n=8, m=5):
    v = [(math.sin(math.pi * i / m) * math.cos(2 * math.pi * k / n), math.sin(math.pi * i / m) * math.sin(2 * math.pi * k / n), math.cos(math.pi * i / m)) for i in range(m + 1) for k in range(n)]
    f = [(i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n) for i in range(m) for k in range(n)]
    return np.array(v, np.float32), np.array(f)


def ring(r=0.24, n=10, m=5):
    v = [((1 + r * math.cos(b)) * math.cos(a), (1 + r * math.cos(b)) * math.sin(a), r * math.sin(b)) for a in (2 * math.pi * k / n for k in range(n)) for b in (2 * math.pi * j / m for j in range(m))]
    f = [(k * m + j, ((k + 1) % n) * m + j, ((k + 1) % n) * m + (j + 1) % m, k * m + (j + 1) % m) for k in range(n) for j in range(m)]
    return np.array(v, np.float32), np.array(f)


def stamp(name, kind, shape, P, M, size, col, jitter=0.12, seed=3):
    """The same little thing at every point; size along the frame's three axes."""
    v, f = shape
    rng = np.random.default_rng(seed)
    W = P[:, None] + np.einsum("nij,vj->nvi", M, v * np.array(size, np.float32))
    c = np.repeat((np.array(col)[None] * (1 + rng.normal(0, jitter, (len(P), 1)))), len(v), 0)
    o = S.to_object(name, W.reshape(-1, 3), (f[None] + (np.arange(len(P)) * len(v))[:, None, None]).reshape(-1, 4), mat(kind), np.clip(c, 0, 1))
    S.box_uv(o, 9)
    return o


THREAD = rgb("#b39a6c")


def stitches(name, base, g, off, lo, hi, lift=0.0, gap=0.0115, col=THREAD):
    P, M = curve(base, g, off, lo, hi, gap, lift=lift)
    return [stamp(name, "cloth", ball(6, 4), P, M, (0.0040, 0.0013, 0.0013), col)] if len(P) else []


def rivets(name, base, g, off, lo, hi, gap, r, col, lift=0.0):
    P, M = curve(base, g, off, lo, hi, gap, lift=lift)
    return [stamp(name, "metal", ball(10, 6), P, M, (r, r, r * 0.55), col)] if len(P) else []


def hem(s, base, g, w, t, lo, hi, col, k=0.002):
    """A strip of width 2w sewn on base along g = 0."""
    s.fn(lambda P: np.maximum(np.abs(base.eval(P)) - t, np.abs(g(P)) - w) * 0.85, lo, hi, k=k, col=col)


def buckle(me, q, R, w, h, col, t=0.0035):
    me.box(q, (w, t, h), R, round=0.003, k=0.002, col=col).box(q, (w * 0.62, t * 4, h * 0.62), R, round=0.002, k=0.002, mode="-")
    me.cone(q + R @ V(-w * 0.8, -t, 0), q + R @ V(w * 0.9, -t, 0), t * 0.7, k=0.002, col=col)


# ------------------------------------------------------------------ torso

def armhole(r, low=1.265):
    """Distance from the sleeve's opening: < 0 inside the hole."""
    def f(P):
        x, y = arm_axis(np.maximum(P[..., 2], low))
        dz = np.maximum(low - P[..., 2], 0)
        return np.sqrt((np.abs(P[..., 0]) - x - 0.012) ** 2 + ((P[..., 1] - y) * 0.92) ** 2 + dz * dz) - r
    return f


def skirt(low, grow, col, seed, flare=0.045, slit=0.0, n=9, amp=0.014, dent=None, start=1.02):
    """What hangs below the belt: narrow at the hips, breaking into deep folds."""
    def fold(P):
        a = np.arctan2(P[..., 0], -(P[..., 1] - 0.012))
        w = a * n + noise(np.stack([np.cos(a), np.sin(a), P[..., 2] * 1.6], -1).astype(np.float32), 1.7, seed) * 7
        return (0.45 - np.abs(np.sin(w * 0.5)) ** 0.8) * amp * smoothstep(start, low + 0.02, P[..., 2]) - 0.003 * crest(noise(P * V(1, 1, 0.5), 21, seed))
    f, lo, hi = loft([(z, w + (flare - 0.03) * smoothstep(0.9, 0.62, z), a, b) for z, w, a, b in SKIRT], grow + 0.004)
    d = Sdf().fn(f, lo, hi, k=0.02, col=col)

    def sheet(P):
        v = d.eval(P) + fold(P)
        return np.maximum(v + (dent(P) if dent else 0), -v - 0.0180) * 0.9
    s = Sdf()
    s.fn(lambda P: np.maximum(sheet(P), P[..., 2] - 1.075), (-0.26, -0.22, low - 0.06), (0.26, 0.24, 1.085), k=0.004, col=col)

    def edge(P):
        a = np.arctan2(P[..., 0], -P[..., 1])
        return low + 0.010 * np.sin(a * 2 + seed) + (noise(P, 16, seed) - 0.5) * 0.012 - P[..., 2]
    s.clip(edge, k=0.003)
    if slit:
        s.clip(lambda P: 0.006 + np.clip(slit - P[..., 2], 0, 0.4) * 0.13 - np.abs(np.abs(P[..., 0]) if slit < 0.9 else P[..., 0]) - np.clip(P[..., 2] - slit, 0, 1) * 4, k=0.003)
    return s, d, edge


def torso(p):
    out = []
    shirt, cl, le, dk, pale = (rgb(p[k]) for k in ("shirt", "cloth", "leather", "dark", "pale"))
    LO, HI = (-0.24, -0.22, 0.98), (0.24, 0.22, 1.56)
    # The shirt: seen at the neck, at the arms and under the vest.
    s = neck_hole(trunk(0.001, shirt), 1.0)
    s.disp(lambda P: -0.0025 * crest(noise(P * V(1, 1, 0.45), 19, 4)))
    s.clip(lambda P: 1.0 - P[..., 2])
    col = trunk(0.004)
    neck = Sdf().chain([(0, 0.030, 1.44), (0, 0.030, 1.50), (0, 0.034, 1.565)], [0.088, 0.074, 0.072], k=0.01)
    s.fn(lambda P: np.maximum(np.maximum(np.abs(neck.eval(P)) - 0.0042, np.abs(P[..., 2] - 1.505 - 0.25 * (P[..., 1] - 0.03)) - 0.028), 0.030 + (1.54 - P[..., 2]) * 0.0 - np.abs(P[..., 0]) - np.maximum(P[..., 1], 0) * 5),
         (-0.1, -0.08, 1.45), (0.1, 0.13, 1.56), k=0.006, col=shirt)
    if p["sleeves"] == "bare":  # his chest in the open neck
        out += bare(("chest",), 1.17)  # (the rest is under the vest)
    else:
        out.append(body("shirt", s, "cloth", 0.0052, 14000, cloth()))
    low = p["skirt"]
    flap = low + p.get("flap", {"quilt": 0.10, "jerkin": 0.13, "brigandine": 0.03, "hide": 0.12, "tunic": 0.10, "bodice": 0.13}[p["vest"]])
    whole = p["vest"] == "tunic"  # whole = pulled over the head
    if p["vest"] != "brigandine" and not p.get("gown"):
        sk, sd, _ = skirt(low, -0.004, shirt, 3, slit=0.86, amp=0.022, start=flap + 0.03)
        out.append(body("skirt", sk, "cloth", 0.0052, 16000, cloth(amount=0.6)))
    # The vest on it.
    grow = {"quilt": 0.012, "jerkin": 0.010, "brigandine": 0.014, "hide": 0.011, "tunic": 0.011, "bodice": 0.008}[p["vest"]]
    plain = trunk(grow, cl)
    hole = armhole(0.078)
    v = trunk(grow, cl)
    if whole and not p.get("gown") or p.get("loose"):  # a tunic hangs from the breast to the belt
        for q in (plain, v):
            q.ell((0, -0.055, 1.215), (0.128, 0.078, 0.135), k=0.05, col=cl)
    ang = lambda P: np.arctan2(P[..., 0], -(P[..., 1] - 0.01) * 1.25)  # noqa: E731
    front = lambda P: P[..., 0] - 0.004 + np.maximum(P[..., 1], 0) * 9  # noqa: E731  (the opening down the middle)
    if p["vest"] == "quilt":
        def seam(P):
            a = ang(P) * 0.155
            z = P[..., 2]
            u, w = (a + z * 0.62) / 0.046, (a - z * 0.62) / 0.046
            return np.minimum(np.abs(u - np.round(u)), np.abs(w - np.round(w)))
        v.disp(lambda P: 0.0070 * (1 - smoothstep(0.0, 0.42, seam(P)) ** 0.55) - 0.0015 * crest(noise(P, 30, 2)))
        paint = lambda P, N, c: mix(cloth(amount=0.4)(P, N, c), rgb("#17120c"), smoothstep(0.09, 0.0, seam(P)) * 0.7)  # noqa: E731
        kind = "cloth"
    elif p["vest"] == "jerkin":
        pan = lambda P: np.abs(P[..., 0]) - 0.088 - 0.30 * np.clip(P[..., 2] - 1.12, 0, 0.3) + 0.12 * np.clip(1.12 - P[..., 2], 0, 1)  # noqa: E731
        v.disp(lambda P: 0.0032 * np.exp(-(pan(P) / 0.0032) ** 2) - 0.0032 * crest(noise(P * V(1, 1, 1.5), 13, 6)) * smoothstep(1.25, 1.1, P[..., 2]))
        paint, kind = leather(v, pale), "leather"
    elif p["vest"] == "bodice":  # stiff cloth cut in panels, close to the body
        pan = lambda P: np.minimum(np.abs(np.abs(P[..., 0]) - 0.060 - 0.22 * np.clip(P[..., 2] - 1.12, 0, 0.3)), np.abs(np.abs(P[..., 0]) - 0.112 - 0.10 * np.clip(P[..., 2] - 1.12, 0, 0.3)))  # noqa: E731
        v.disp(lambda P: 0.0024 * np.exp(-(pan(P) / 0.0030) ** 2) - 0.0018 * crest(noise(P * V(1, 1, 2.0), 17, 6)))
        paint, kind = cloth(amount=0.35), "cloth"
    elif whole:
        v.disp(lambda P: -0.0050 * crest(noise(np.stack([P[..., 0], P[..., 1], P[..., 2] * 0.55 + np.abs(P[..., 0]) * 0.5], -1).astype(np.float32), 13, 6)) - 0.0040 * crest(noise(P * V(1, 1, 2.6), 9, 3)) * bump(P[..., 2], 1.13, 0.06))
        soft, kind = cloth(amount=0.5), "cloth"
        paint = lambda P, N, c: p["emblem"](P, N, soft(P, N, c)) if "emblem" in p else soft(P, N, c)  # noqa: E731
    elif p["vest"] == "brigandine":
        def plate(P):
            a = ang(P) * 0.155 / 0.052
            r = np.round((P[..., 2] - 1.02) / 0.056)
            b = a + 0.5 * (r % 2)
            return np.maximum(np.abs(b - np.round(b)) * 2, np.abs((P[..., 2] - 1.02) / 0.056 - r) * 2)
        v.disp(lambda P: 0.0034 * smoothstep(0.72, 1.0, plate(P)))
        paint = lambda P, N, c: mix(cloth(amount=0.35)(P, N, c), rgb("#120b0a"), smoothstep(0.9, 1.0, plate(P)) * 0.5)  # noqa: E731
        kind = "leather"
    else:
        v.disp(lambda P: -0.004 * crest(noise(P * V(1, 1, 0.7), 12, 6)))
        paint, kind = leather(v, pale), "leather"
    deep = p.get("deep", {"quilt": 0.045, "jerkin": 0.075, "brigandine": 0.0, "hide": 0.10, "tunic": 0.030, "bodice": 0.085}[p["vest"]])
    neck_hole(v, 1.12, deep)
    neckline = Sdf().ell((0, -0.055, 1.545 - deep), (0.074 * 1.12, 0.105 * 1.12, 0.090 * 1.12 + deep), k=0.01).eval
    v.clip(lambda P: -hole(P), k=0.004)
    v.clip(lambda P: 1.0 - P[..., 2])
    if not whole:
        v.clip(lambda P: 0.0035 - np.abs(P[..., 0] - 0.004) - np.maximum(P[..., 1], 0) * 5, k=0.004)
    out.append(body("vest", v, kind, 0.0040, 42000, paint))
    # Its flaps under the belt.
    f, fd, fe = skirt(flap, 0.011, cl, 8, flare=0.035, slit=0.92, n=9 if whole else 5, amp=0.016 if whole else 0.008,
                       dent=(lambda P: 0.0055 * (1 - smoothstep(0.0, 0.42, seam(P)) ** 0.55)) if p["vest"] == "quilt" else (lambda P: 0.0034 * smoothstep(0.72, 1.0, plate(P))) if p["vest"] == "brigandine" else None)
    if p.get("gown"):
        out += gown(p)
    else:
        out.append(body("flaps", f, kind, 0.0046, 20000, paint if p["vest"] in ("quilt", "brigandine", "bodice") else cloth(amount=0.6) if whole else leather(f, pale)))
    # Trims with stitches.
    t = Sdf()
    cut = lambda P: np.minimum(hole(P), neckline(P))  # noqa: E731
    hem(t, plain, lambda P: hole(P) - 0.008, 0.0085, 0.0045, (0.10, -0.12, 1.16), (0.26, 0.13, 1.52), le)
    hem(t, plain, lambda P: hole(P) - 0.008, 0.0085, 0.0045, (-0.26, -0.12, 1.16), (-0.10, 0.13, 1.52), le)
    hem(t, plain, lambda P: neckline(P) - 0.007, 0.0085, 0.0045, (-0.12, -0.22, 1.33), (0.12, 0.10, 1.54), le)
    if p["vest"] != "hide" and not whole:
        t.fn(lambda P: np.maximum(np.maximum(np.maximum(np.abs(plain.eval(P)) - 0.0045, np.abs(np.abs(P[..., 0] - 0.004) - 0.0155) - 0.0105), P[..., 1]), -neckline(P)) * 0.85, (-0.04, -0.23, 1.0), (0.05, 0, 1.47), k=0.002, col=le)
    t.clip(lambda P: -cut(P), k=0.002)
    top = 1.435 if p["hood"] else 1.50
    t.clip(lambda P: P[..., 2] - top, k=0.002)
    out.append(body("trim", t, "leather", 0.0032, 26000, leather(t, pale), uv=7))
    for side in ((0.10, -0.14, 1.16), (0.27, 0.14, top)), ((-0.27, -0.14, 1.16), (-0.10, 0.14, top)):
        out += stitches("arm_st", plain, hole, 0.0135, *side, lift=0.0048)
    out += stitches("neck_st", plain, neckline, 0.0125, (-0.12, -0.24, 1.33), (0.12, 0.10, top), lift=0.0048)
    if p["vest"] != "hide" and not whole:
        for x in (-0.0195, 0.0275):
            out += stitches("front_st", plain, lambda P: P[..., 0], x, (-0.05, -0.24, 1.06), (0.06, -0.05, 1.44 - deep), lift=0.0048)
    if whole:
        return out
    me, lace = Sdf(), Sdf()
    z0, z1 = 1.105, (1.425 - deep if p["vest"] != "hide" else 1.245)
    touch = lambda x, z, o=0.0: S.hit(plain, (x, 0, z), (0, -1, 0)) + V(0, -o, 0)  # noqa: E731
    if p["vest"] in ("quilt", "brigandine"):  # straps with buckles
        n = 5 if p["vest"] == "quilt" else 4
        for i in range(n):
            z = lerp(z0 + 0.01, z1 - 0.02, i / (n - 1))
            pts = [touch(x, z + dz, 0.0065) for x, dz in ((-0.050, 0), (-0.025, 0.001), (0.004, 0), (0.03, -0.001), (0.052, 0))]
            lace.chain(pts, [0.0092] * 5, k=0.002, col=dk, squash=((0, 1, 0), 0.34))
            buckle(me, touch(-0.022, z, 0.0105), rot(z=-8), 0.0105, 0.0125, rgb(p["brass"]))
    else:  # a cord drawn through eyelets
        n = 8
        for i in range(n):
            z = lerp(z0, z1, i / (n - 1))
            a, b = touch(-0.016, z, 0.006), touch(0.024, z, 0.006)
            for q in (a, b):
                me.ell(q, (0.0052, 0.0022, 0.0052), k=0.001, col=rgb(p["brass"]))
            if i < n - 1:
                z2 = lerp(z0, z1, (i + 1) / (n - 1))
                for u, w in ((a, touch(0.024, z2, 0.007)), (b, touch(-0.016, z2, 0.007))):
                    m = touch(0.004, (z + z2) / 2, 0.010)
                    lace.chain([u, m, w], [0.0028] * 3, k=0.001, col=pale * 1.1)
        top = touch(0.004, z1, 0.010)
        for sx in (-1, 1):
            lace.chain([top, top + V(sx * 0.02, -0.006, -0.012), top + V(sx * 0.024, -0.002, -0.07)], [0.0028] * 3, k=0.001, col=pale * 1.1)
    out.append(body("lace", lace, "leather", 0.0024, 9000, leather(lace, pale), uv=8))
    out.append(body("fasten", me, "metal", 0.0020, 7000, steel, uv=8, width=0.004))
    if p["vest"] == "brigandine":
        P, M = [], []
        for r in range(8):
            z = 1.02 + 0.056 * (r + 0.32)
            q, m = curve(plain, lambda Q: Q[..., 2], z, (-0.24, -0.24, z - 0.02), (0.24, 0.24, z + 0.02), 0.0172, lift=-0.0002)
            ok = (hole(q) > 0.022) & (neckline(q) > 0.022) & ((np.abs(q[:, 0] - 0.004) > 0.030) | (q[:, 1] > 0))
            P.append(q[ok])
            M.append(m[ok])
        out.append(stamp("studs", "metal", ball(10, 6), np.vstack(P), np.vstack(M), (0.0040, 0.0040, 0.0026), rgb(p["brass"])))
        out += mail_skirt(p, low)
    if p["vest"] == "hide":
        out += [o for o in fur_edge(p, plain, hole, neckline)]
    return out


# A long skirt, to the ankles.
GOWN = [(0.045, 0.290, -0.255, 0.280), (0.25, 0.264, -0.226, 0.250), (0.50, 0.232, -0.185, 0.210), (0.75, 0.206, -0.147, 0.170), (0.90, 0.186, -0.120, 0.140), (0.97, 0.166, -0.107, 0.124),
        (1.03, 0.148, -0.100, 0.097), (1.09, 0.133, -0.100, 0.077), (1.14, 0.132, -0.103, 0.076)]


def gown(p):
    """p["gown"] = its colour; with p["petticoat"] it stands open in front over another; p["braid"] = the colour of its border."""
    def one(name, col, grow, low, seed, amp, open_=False):
        f, lo, hi = loft(GOWN, grow)
        d = Sdf().fn(f, lo, hi, k=0.02, col=col)

        def fold(P):
            a = np.arctan2(P[..., 0], -(P[..., 1] - 0.012))
            z = P[..., 2]
            w = a * 11 + noise(np.stack([np.cos(a), np.sin(a), z * 0.9], -1).astype(np.float32), 1.5, seed) * 7
            return (0.42 - np.abs(np.sin(w * 0.5)) ** 0.75) * amp * smoothstep(1.03, 0.30, z) ** 0.8 - 0.003 * crest(noise(P * V(1, 1, 0.35), 17, seed)) * smoothstep(1.05, 0.95, z)
        s = Sdf()

        def sheet(P):
            v = d.eval(P) + fold(P)
            return np.maximum(np.maximum(v, -v - 0.018) * 0.8, P[..., 2] - 1.075)
        s.fn(sheet, lo - V(0.02, 0.02, 0.03), hi + V(0.02, 0.02, 0), k=0.004, col=col)
        edge = lambda P: low + 0.006 * np.sin(np.arctan2(P[..., 0], -P[..., 1]) * 3 + seed) + (noise(P, 13, seed) - 0.5) * 0.010 - P[..., 2]  # noqa: E731
        s.clip(edge, k=0.003)
        way = lambda P: 0.012 + 0.20 * np.clip(1.0 - P[..., 2], 0, 1) ** 0.8 - np.abs(P[..., 0]) - np.maximum(P[..., 1], 0) * 9  # noqa: E731
        if open_:
            s.clip(way, k=0.004)
        soft, braid = cloth(amount=0.6), rgb(p.get("braid", p["dark"]))

        def paint(P, N, c):
            c = soft(P, N, c)
            e = -edge(P)
            if open_:
                e = np.minimum(e, -way(P) * 1.2)
            if name == "dress":  # a plain woven border: finer patterns turn to stains on the light model
                band = smoothstep(0.010, 0.016, e) * smoothstep(0.048, 0.042, e)
                c = mix(c, braid, band * 0.7)
            return mix(c, rgb("#2a2119"), smoothstep(0.26, 0.04, P[:, 2] + (fbm(P, 9, 3) - 0.5) * 0.16) * 0.55)
        return body(name, s, "cloth", 0.0058, 30000, paint, uv=6)
    if p.get("petticoat"):
        return [one("petticoat", rgb(p["petticoat"]), -0.006, 0.050, 4, 0.024), one("dress", rgb(p["gown"]), 0.012, 0.100, 9, 0.034, True)]
    return [one("dress", rgb(p["gown"]), 0.004, 0.055, 9, 0.036)]


def fur_edge(p, plain, hole, neckline):
    """Fur turned out at the neck and arms of the hide vest."""
    rng = np.random.default_rng(4)
    grey = rgb(p["fur"])
    m = trunk(0.020, grey)
    m.clip(lambda P: np.minimum(np.abs(hole(P) - 0.018) - 0.030, np.abs(neckline(P) - 0.022) - 0.036), k=0.01)
    m.clip(lambda P: -np.minimum(hole(P), neckline(P)), k=0.006)
    ob = body("fur_base", m, "fur", 0.007, 9000)

    def flow(P, N):
        return np.stack([np.sign(P[:, 0]) * smoothstep(0.03, 0.12, np.abs(P[:, 0])) * 0.9, P[:, 1] * 0 - 0.1, P[:, 2] * 0 - 0.9], 1)
    return [ob, S.fur("fur_locks", ob, m, mat("fur"), flow, lambda P, N: (0.050, 0.012), rng, tries=26000, split=3, stations=5, lift=0.30, spacing=0.36, tip=1.5, root=0.45, curl=0.22,
                      pal=[grey, grey * 0.75, grey * 1.3, rgb("#3a2d20"), rgb("#7a6549")])]


def rings_on(name, base, lo, hi, keep, p, step=0.0092):
    """Mail: rows of rings, every other row leaning the other way."""
    P, M, k = [], [], 0
    z = lo[2]
    while z < hi[2]:
        q, m = curve(base, lambda Q, z=z: Q[..., 2], z, (lo[0], lo[1], z - 0.012), (hi[0], hi[1], z + 0.012), step, seed=k + 1, tries=9000)
        ok = keep(q)
        q, m = q[ok], m[ok]
        lean = rot(x=32 if k % 2 else -32) if len(q) else None
        if len(q):
            P.append(q)
            M.append(np.einsum("nij,jk->nik", m, lean))
        z += step * 0.62
        k += 1
    return stamp(name, "metal", ring(), np.vstack(P), np.vstack(M), (0.0058, 0.0058, 0.0058), rgb(p["metal"]) * 0.8, 0.2)


def mail_skirt(p, low):
    s, d, edge = skirt(low + 0.005, -0.002, rgb("#15130f"), 5, flare=0.03, slit=0.80, n=6, amp=0.010)
    under = body("mail_under", s, "cloth", 0.006, 9000)
    cut = lambda q: np.abs(q[:, 0]) > 0.010 + np.clip(0.80 - q[:, 2], 0, 1) * 0.13  # noqa: E731
    outer = Sdf()
    outer.fn(lambda P: s.eval(P), (-0.26, -0.22, low - 0.06), (0.26, 0.24, 1.07), k=0.002, col=rgb("#111111"))
    solid = Sdf()  # outside only
    solid.fn(lambda P: np.minimum(s.eval(P), d.eval(P) + 0.004), (-0.26, -0.22, low - 0.06), (0.26, 0.24, 1.07), k=0.002)
    return [under, rings_on("mail_hem", solid, (-0.26, -0.24, low + 0.012), (0.26, 0.24, 0.80 + 0.05), cut, p)]


# ------------------------------------------------------------------ arms

def arms(p):
    out = []
    col, le, dk, pale = (rgb(p[k]) for k in ("shirt", "leather", "dark", "pale"))
    sl = Sdf()
    kind = p["sleeves"]
    wrist = 1.052
    for sx in (-1, 1):
        if kind == "bare":
            arm_shape(sl, sx, SKIN, 0.0, 0.8)
            continue
        arm_shape(sl, sx, col, 0.0085 if kind == "linen" else 0.0070, 1.6, wrist=False)
        sl.chain([on(arm_axis, sx, 1.17), on(arm_axis, sx, 1.125), on(arm_axis, sx, 1.088), on(arm_axis, sx, wrist - 0.01)], [0.0455, 0.0490, 0.0455, 0.0385], k=0.02, col=col)
    if kind == "bare":
        out += bare(("sleeves",))
        ab = Sdf()  # a ring of leather on the left arm
        for z, w, t, c in ((1.262, 0.0150, 0.0050, le), (1.274, 0.0030, 0.0072, dk), (1.250, 0.0030, 0.0072, dk)):
            band(ab, sl, (0.10, 0, 1), z + 0.0222, w, t, (0.14, -0.10, 1.20), (0.32, 0.12, 1.32), c, k=0.002)
        out.append(body("armband", ab, "leather", 0.0032, 6000, leather(ab, pale), uv=7))
    else:
        full = bump
        sl.disp(lambda P: -crumple(P, arm_axis, 2, 1.0, 15.0, 0.03) * (0.0060 + 0.0085 * full(P[..., 2], 1.16, 0.065) + 0.0060 * full(P[..., 2], 1.33, 0.07)) * smoothstep(1.070, 1.125, P[..., 2]) + 0.0055 * smoothstep(1.070, 1.125, P[..., 2]))
        out.append(body("sleeves", sl, "cloth", 0.0046, 26000, cloth()))
    if kind == "mail":  # short sleeves of mail over the shirt
        m = Sdf()
        for sx in (-1, 1):
            m.ell(on(arm_axis, sx, 1.405) + V(sx * 0.004, 0, 0), (0.069, 0.075, 0.080), k=0.03)
            m.chain([on(arm_axis, sx, 1.40), on(arm_axis, sx, 1.30), on(arm_axis, sx, 1.205)], [0.070, 0.071, 0.074], k=0.02, col=rgb("#15130f"))
        m.ops = [(o[0], o[1], o[2], o[3], o[4], rgb("#15130f")) for o in m.ops]
        cl = Sdf()
        cl.ops = list(m.ops)
        cl.clip(lambda P: 1.212 - P[..., 2], k=0.004)
        out.append(body("mail_sleeve", cl, "cloth", 0.006, 7000))
        for sx in (-1, 1):
            lo, hi = sorted((sx * 0.11, sx * 0.31))
            out.append(rings_on("mail_arm%d" % sx, m, (lo, -0.12, 1.212), (hi, 0.12, 1.47), lambda q: np.abs(q[:, 0]) > 0.135, p))
    # Bracers: shaped to the forearm, bound at both ends, laced inside, strapped outside.
    base = Sdf()
    for sx in (-1, 1):
        base.chain([on(arm_axis, sx, 1.100), on(arm_axis, sx, 1.02), on(arm_axis, sx, 0.96), on(arm_axis, sx, 0.905)], [0.0530, 0.0475, 0.0395, 0.0345], k=0.01, col=le)
    br = Sdf()
    br.ops = list(base.ops)
    top = lambda P: P[..., 2] - 1.070 - 0.016 * np.cos(limb(P, arm_axis)[0] - 1.9)  # noqa: E731
    br.disp(lambda P: 0.0020 * np.exp(-((np.abs(limb(P, arm_axis)[0] - 1.5) - 0.62) / 0.05) ** 2) - 0.0018 * crest(noise(P, 22, 9)))
    br.clip(top, k=0.003).clip(lambda P: 0.898 - P[..., 2], k=0.003)
    out.append(body("bracer", br, "leather", 0.0036, 22000, leather(br, pale), uv=6))
    st, me = Sdf(), Sdf()
    for sx in (-1, 1):
        lo, hi = sorted((sx * 0.16, sx * 0.34))
        L, U = (lo, -0.13, 0.87), (hi, 0.09, 1.13)
        hem(st, base, lambda P: top(P) + 0.006, 0.0060, 0.0040, L, U, dk)
        hem(st, base, lambda P: P[..., 2] - 0.905, 0.0060, 0.0040, L, U, dk)
        for z in (1.030, 0.982, 0.936):
            band(st, base, (0, 0, 1), z, 0.0075, 0.0048, L, U, dk, k=0.002)
            q = S.hit(base, on(arm_axis, sx, z), (sx * 0.75, -0.66, 0)) + nrm(V(sx * 0.75, -0.66, 0)) * 0.0065
            buckle(me, q, rot(z=sx * 48), 0.0095, 0.0105, rgb(p["metal"]))
        out += stitches("bracer_st", base, top, -0.0155, L, U, lift=0.0006)
        out += stitches("bracer_st", base, lambda P: P[..., 2], 0.9145, L, U, lift=0.0006)
    out.append(body("bracer_straps", st, "leather", 0.0032, 16000, leather(st, pale), uv=7))
    out.append(body("bracer_buckles", me, "metal", 0.0020, 5000, steel, uv=8))
    return out


def hands(p):
    """A closed hand with knuckles, in a fingerless glove."""
    s, g, skin, le = Sdf(), Sdf(), SKIN, rgb(p["dark"]) * 1.25
    for sx in (-1, 1):
        c = V(sx * HS.GRIP[0], HS.GRIP[1], HS.GRIP[2])
        ax, back = (0, -1, 0.05), (sx * 0.95, 0, 0.32)
        C.hand(s, c, ax, back, 0.0165, 0.0106, skin, side=-sx, arc=(38, 232))
        w = on(arm_axis, sx, 0.90)
        s.chain([w, on(arm_axis, sx, 0.87), c + V(sx * 0.022, 0.004, 0.038)], [0.028, 0.0255, 0.025], k=0.02, col=skin, squash=((1, 0, 0), 0.84))
        a = nrm(V(*ax))
        f = nrm(V(*back) - a * float(V(*back) @ a))
        palm = c + f * 0.0335
        g.chain([w + V(0, 0, 0.014), on(arm_axis, sx, 0.868), palm + V(-sx * 0.004, 0.004, 0.030)], [0.0325, 0.0290, 0.0275], k=0.018, col=le, squash=((1, 0, 0), 0.86))
        up = nrm(np.cross(a, f) * -sx)
        g.ell(c + f * 0.0325 + up * 0.003, (0.0190, 0.0310, 0.0450), np.stack([f, up, a], 1), k=0.014, col=le)
        for i in range(4):
            o = (i - 1.5) * 0.0217
            k0 = c + a * o + (f * math.cos(0.66) + up * math.sin(0.66)) * 0.0275
            g.ell(k0, (0.0128, 0.0118, 0.0128), k=0.007, col=le)
        s.ell(c + V(-sx * 0.006, -0.010, 0.024), (0.012, 0.020, 0.012), k=0.012, col=skin)
    g.disp(lambda P: -0.0016 * crest(noise(P, 45, 3)))

    def paint(P, N, col):
        col = mix(col, rgb("#a3573f"), smoothstep(0.45, 0.7, fbm(P, 34, 3, 2)) * 0.3)
        return mix(col, rgb("#3a281d"), smoothstep(0.5, 0.75, fbm(P, 18, 4, 5)) * 0.4) * 0.95
    return [body("hands", s, "skin", 0.0028, 20000, paint, uv=7)] + ([] if p.get("gloves") is False else [body("gloves", g, "leather", 0.0028, 16000, leather(g, rgb(p["pale"])), uv=8)])


# ------------------------------------------------------------------ belt

def belt(p):
    out = []
    le, dk, pale, br = (rgb(p[k]) for k in ("leather", "dark", "pale", "brass"))
    b = trunk(0.016)
    s, me = Sdf(), Sdf()
    lo, hi = (-0.24, -0.22, 0.97), (0.24, 0.22, 1.15)
    wide = 0.040 if p["vest"] in ("hide", "jerkin") else 0.030
    mid = 1.062
    band(s, b, (0, 0, 1), mid, wide, 0.0050, lo, hi, le, k=0.002)
    for o in (wide - 0.004, -wide + 0.004):
        band(s, b, (0, 0, 1), mid + o, 0.0040, 0.0072, lo, hi, dk, k=0.0015)
    if wide > 0.035:  # a narrower belt over the broad one
        band(s, b, (0, 0, 1), mid, 0.0145, 0.0100, lo, hi, dk, k=0.0015)
    # The second belt hangs aslant and carries what he needs.
    hf, hlo, hhi = loft(SKIRT, 0.024)
    hip = Sdf().fn(hf, hlo, hhi, k=0.02)
    n = nrm(V(-0.17, 0, 1))
    band(s, hip, n, 0.970, 0.0135, 0.0048, (-0.24, -0.22, 0.86), (0.24, 0.22, 1.06), dk, k=0.002)
    at = lambda f, a, z, o: S.hit(f, (0, 0.012, z), (math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)) + V(math.sin(math.radians(a)), -math.cos(math.radians(a)), 0) * o  # noqa: E731

    def pouch(a, z, w, h, d, c):
        q, R = at(hip, a, z, d * 0.9), rot(z=a)
        s.box(q, (w, d, h), R, round=min(w, d, h) * 0.75, k=0.004, col=c)
        s.ell(q + R @ V(0, -d * 0.35, -h * 0.35), (w * 0.95, d * 0.85, h * 0.62), R, k=0.012, col=c)
        s.box(q + R @ V(0, -d * 0.12, h * 0.48), (w * 1.07, d * 1.08, h * 0.50), R, round=d * 0.5, k=0.002, col=c * 0.75)
        s.box(q + R @ V(0, -d * 1.18, h * 0.10), (0.0065, 0.0030, h * 0.52), R, round=0.002, k=0.001, col=dk)
        me.ell(q + R @ V(0, -d * 1.32, -h * 0.18), (0.0062, 0.0035, 0.0062), R, k=0.001, col=br)
        for x in (-0.6, 0.6):  # loops over the belt
            s.box(q + R @ V(x * w, d * 0.2, h * 0.92), (0.006, d * 0.72, h * 0.26), R, round=0.003, k=0.002, col=dk)
    pouch(40, 0.945, 0.040, 0.043, 0.019, pale * 0.8)
    pouch(74, 0.955, 0.028, 0.035, 0.016, le)
    pouch(-62, 0.930, 0.032, 0.040, 0.017, le * 1.15)
    # A knife in its sheath on the right hip.
    q, R = at(hip, -100, 0.93, 0.014), rot(z=-100) @ rot(y=-10)
    s.chain([q + R @ V(0, 0, 0.03), q + R @ V(0, 0, -0.06), q + R @ V(0, 0, -0.145)], [0.0190, 0.0175, 0.007], k=0.003, col=dk, squash=(tuple(R @ V(0, 1, 0)), 0.42))
    s.chain([q + R @ V(0, 0, 0.045), q + R @ V(0, 0, 0.085), q + R @ V(0, 0, 0.118)], [0.0095, 0.0110, 0.0100], k=0.002, col=pale * 0.6)
    me.box(q + R @ V(0, 0, 0.038), (0.026, 0.008, 0.006), R, round=0.003, k=0.002, col=rgb(p["metal"]))
    me.ell(q + R @ V(0, 0, 0.126), (0.0135, 0.0125, 0.0085), R, k=0.002, col=rgb(p["metal"]))
    me.ell(q + R @ V(0, 0, -0.142), (0.0095, 0.0065, 0.012), R, k=0.002, col=rgb(p["metal"]))
    # The hanging end of the belt and the buckle.
    f = S.hit(b, (0.0, 0, mid), (0, -1, 0))
    s.chain([f + V(0.040, -0.012, 0), f + V(0.052, -0.017, -0.028), f + V(0.050, -0.024, -0.085), f + V(0.056, -0.027, -0.170)], [0.0135, 0.0135, 0.013, 0.012], k=0.002, col=dk, squash=((0, 1, 0), 0.28))
    buckle(me, f + V(0, -0.012, 0), rot(), 0.030, 0.026 if wide < 0.035 else 0.024, br, 0.0045)
    out += [body("straps", s, "leather", 0.0036, 44000, leather(s, pale), uv=6), body("buckles", me, "metal", 0.0022, 9000, steel, uv=8)]
    if wide < 0.035:
        for o in (0.0205, -0.0205):
            out += stitches("belt_st", b, lambda P: P[..., 2], mid + o, lo, hi, lift=0.0052)
    else:
        out += rivets("belt_rv", b, lambda P: P[..., 2], mid + 0.0245, lo, hi, 0.030, 0.0042, br, 0.005)
        out += rivets("belt_rv", b, lambda P: P[..., 2], mid - 0.0245, lo, hi, 0.030, 0.0042, br, 0.005)
    if p.get("baldric", p["vest"] in ("quilt", "jerkin")):
        out += baldric(p)
    return out


def baldric(p):
    """The strap over the chest, from the right shoulder to the left hip."""
    b, dk = trunk(0.019), rgb(p["dark"])
    s, me = Sdf(), Sdf()
    n = nrm(V(0.72, 0, 0.70))
    o = 0.885
    band(s, b, n, o, 0.0165, 0.0050, (-0.2, -0.24, 1.05), (0.24, 0.24, 1.52), dk * 1.2, k=0.002)
    s.clip(lambda P: 1.060 - P[..., 2], k=0.003)
    top = 1.435 if p["hood"] else 1.5
    s.clip(lambda P: P[..., 2] - top, k=0.003)
    q = S.hit(b, V(0.045, 0, (o - 0.045 * n[0]) / n[2]), (0, -1, 0)) + V(0, -0.0080, 0)
    buckle(me, q, rot(y=45) @ rot(z=8), 0.021, 0.023, rgb(p["metal"]), 0.004)
    out = [body("straps_b", s, "leather", 0.0036, 12000, leather(s, rgb(p["pale"])), uv=6), body("buckles_b", me, "metal", 0.0020, 2500, steel, uv=8)]
    for k in (0.0125, -0.0125):
        out += stitches("baldric_st", b, lambda P: P @ n, o + k, (-0.2, -0.24, 1.07), (0.24, 0.24, top), lift=0.0052)
    return out


# ------------------------------------------------------------------ legs

def legs(p):
    s, col = Sdf(), rgb(p["trousers"])
    for sx in (-1, 1):
        leg_shape(s, sx, col, 0.0050, 1.6, low=False)
        s.chain([on(leg_axis, sx, 0.52, -0.006), on(leg_axis, sx, 0.44, 0.008), on(leg_axis, sx, 0.36, 0.014)], [0.0530, 0.0520, 0.046], k=0.02, col=col)
    f, lo, hi = loft(FIGURE, 0.008)
    s.fn(f, lo, hi, k=0.04, col=col)
    s.clip(lambda P: P[..., 2] - 1.04)
    s.disp(lambda P: -crumple(P, leg_axis, 5, 1.2, 12.0, 0.035) * (0.0050 + (0.004 if p["knees"] else 0.010) * bump(P[..., 2], 0.50, 0.075) + 0.0050 * bump(P[..., 2], 0.80, 0.08)) + 0.004 + 0.010 * smoothstep(0.482, 0.450, P[..., 2]))  # tucked into the boots
    out = [body("trousers", s, "cloth", 0.0050, 26000, cloth(amount=0.6))]
    if p["knees"]:
        k, st = Sdf(), Sdf()
        for sx in (-1, 1):
            c = on(leg_axis, sx, 0.535, -0.012)
            k.ell(c + V(0, -0.010, 0.012), (0.0640, 0.0760, 0.0680), k=0.003, col=rgb(p["dark"]))
            k.ell(c + V(0, -0.013, 0.012), (0.0590, 0.0765, 0.0600), k=0.002, col=rgb(p["leather"]) * 1.2)
            k.ell(c + V(0, -0.018, 0.014), (0.0400, 0.0780, 0.0400), k=0.003, col=rgb(p["leather"]) * 1.5)
            for z in (0.050, -0.026):
                st.chain([c + V(0.066 * math.sin(a), 0.004 - 0.062 * math.cos(a), z) for a in np.linspace(1.2, 5.08, 12)], [0.0085] * 12, n=2, k=0.002, col=rgb(p["dark"]))
        k.clip(lambda P: P[..., 1] + 0.012, k=0.006)
        k.disp(lambda P: 0.002 * np.exp(-((np.abs(P[..., 0]) - 0.105) / 0.003) ** 2))
        out += [body("knee", k, "leather", 0.0034, 14000, leather(k, rgb(p["pale"]))), body("knee_st", st, "leather", 0.004, 5000)]
    return out


def boots(p):
    """Boots that follow calf, ankle and instep, on a welted sole with a heel."""
    out, col, dk, pale = [], rgb(p["boots"]), rgb(p["dark"]), rgb(p["pale"])
    bound = p["boot"] == "bound"
    base, sole = Sdf(), Sdf()
    top = 0.455 if not bound else 0.40
    for sx in (-1, 1):
        a = lambda z, dy=0.0: on(leg_axis, sx, z, dy)  # noqa: E731,B023
        base.chain([a(0.485, 0.004), a(0.40, 0.013), a(0.31, 0.017), a(0.21, 0.009), a(0.125, 0.004), a(0.085, 0.004)], [0.0570, 0.0560, 0.0510, 0.0430, 0.0395, 0.0420], k=0.015, col=col)
        for x, z in ((0.125, 0.385), (0.093, 0.365)):
            base.ell(V(sx * x, 0.036, z), (0.0400, 0.0500, 0.1000), k=0.02, col=col)
        g = V(sx * 0.108, 0.01, 0)
        base.ell(g + V(0, 0.030, 0.050), (0.0360, 0.0400, 0.0420), k=0.025, col=col)
        base.chain([g + V(0, -0.012, 0.088), g + V(sx * 0.003, -0.060, 0.066), g + V(sx * 0.008, -0.105, 0.046)], [0.0390, 0.0370, 0.0320], k=0.025, col=col)
        base.ell(g + V(sx * 0.009, -0.112, 0.040), (0.0430, 0.0560, 0.0290), rot(z=-sx * 6), k=0.022, col=col)
        base.ell(g + V(sx * 0.004, -0.150, 0.036), (0.0330, 0.0290, 0.0230), k=0.020, col=col)

        def out2(P, g=g, sx=sx):  # outline of the sole seen from above
            y = P[..., 1] - g[1]
            w = np.interp(y, [-0.186, -0.172, -0.125, -0.05, 0.0, 0.045, 0.070, 0.078], [0.004, 0.026, 0.0475, 0.0390, 0.0345, 0.0385, 0.026, 0.004])
            return np.maximum(np.abs(P[..., 0] - g[0] - sx * 0.010 * smoothstep(0.02, -0.12, y)) - w, np.abs(y + 0.054) - 0.133) * 0.8
        b0, b1 = g + V(-0.07, -0.20, -0.01), g + V(0.07, 0.09, 0.04)
        sole.fn(lambda P, f=out2: np.maximum(f(P), np.abs(P[..., 2] - 0.0150) - 0.0065), b0, b1, k=0.003, col=dk)
        sole.fn(lambda P, f=out2, g=g: np.maximum(np.maximum(f(P) + 0.003, np.abs(P[..., 2] - 0.0050) - 0.0052), -(P[..., 1] - g[1] + 0.004)), b0, b1, k=0.001, col=dk * 0.7)
        sole.fn(lambda P, f=out2, g=g: np.maximum(np.maximum(f(P) + 0.004, np.abs(P[..., 2] - 0.0070) - 0.0040), P[..., 1] - g[1] + 0.055), b0, b1, k=0.001, col=dk * 0.7)
    s = Sdf()
    s.ops = list(base.ops)
    mouth = lambda P: P[..., 2] - top - 0.014 * np.cos(limb(P, leg_axis)[0])  # noqa: E731
    s.disp(lambda P: -crumple(P, leg_axis, 7, 0.9, 21.0, 0.018) * (0.0012 + 0.0070 * bump(P[..., 2], 0.150, 0.045) + 0.0022 * bump(P[..., 2], 0.32, 0.06)) * smoothstep(0.055, 0.09, P[..., 2]) + 0.001)
    cap = lambda P: P[..., 1] + 0.108 + 9 * np.maximum(P[..., 2] - 0.10, 0)  # noqa: E731
    counter = lambda P: P[..., 2] - 0.098 + 0.9 * np.maximum(-P[..., 1] - 0.005, 0)  # noqa: E731
    s.clip(mouth, k=0.004).clip(lambda P: 0.012 - P[..., 2], k=0.002)

    def paint(P, N, c):
        return mix(leather(s, pale)(P, N, c), rgb("#3b3022"), smoothstep(0.11, 0.0, P[:, 2] + (fbm(P, 14, 3) - 0.5) * 0.14) * 0.6)
    out.append(body("boots", s, "leather", 0.0038, 40000, paint, uv=5))
    out.append(body("soles", sole, "leather", 0.0034, 14000, paint, uv=6))
    t, me = Sdf(), Sdf()
    for sx in (-1, 1):
        lo, hi = sorted((sx * 0.02, sx * 0.20))
        L, U = (lo, -0.2, 0.01), (hi, 0.12, 0.50)
        t.fn(lambda P: np.maximum(np.maximum(np.abs(base.eval(P)) - 0.0036, cap(P)), 0.018 - P[..., 2]) * 0.8, (lo, -0.2, 0.015), (hi, -0.09, 0.10), k=0.002, col=col * 0.72)
        t.fn(lambda P: np.maximum(np.maximum(np.abs(base.eval(P)) - 0.0036, counter(P)), 0.018 - P[..., 2]) * 0.8, (lo, -0.03, 0.015), (hi, 0.10, 0.11), k=0.002, col=col * 0.72)
        out += stitches("boot_st", base, cap, -0.006, (lo, -0.2, 0.02), (hi, -0.08, 0.10), lift=0.0038)
        out += stitches("boot_st", base, counter, -0.007, (lo, -0.03, 0.02), (hi, 0.10, 0.11), lift=0.0038)
        if not bound:
            t.fn(lambda P: np.maximum(np.abs(base.eval(P) - 0.002) - 0.0046, np.maximum(mouth(P), top - 0.062 - 0.012 * np.cos(limb(P, leg_axis)[0]) - P[..., 2])) * 0.85, L, U, k=0.003, col=col * 1.35)
            out += stitches("boot_st", base, mouth, -0.052, L, U, lift=0.0068)
            for z, n in ((0.355, (0, 0.10, 1)), (0.262, (0, -0.12, 1)), (0.128, (0, 0.35, 1))):
                nn = nrm(V(*n))
                o = float(on(leg_axis, sx, z) @ nn)
                band(t, base, nn, o, 0.0095, 0.0052, L, U, dk, k=0.002)
                d = nrm(V(sx * 0.80, -0.60, 0))
                q = S.hit(base, on(leg_axis, sx, z), tuple(d)) + d * 0.0070
                q[2] = (o - q[0] * nn[0] - q[1] * nn[1]) / nn[2]
                buckle(me, q, rot(z=sx * 53), 0.0115, 0.0130, rgb(p["brass"]))
    out.append(body("boot_trim", t, "leather", 0.0033, 30000, leather(t, pale), uv=6))
    if bound:  # cords wound crosswise over fur gaiters
        rng = np.random.default_rng(8)
        fur = rgb(p["fur"])
        g2, cord = Sdf(), Sdf()
        for sx in (-1, 1):
            a = lambda z, dy=0.0: on(leg_axis, sx, z, dy)  # noqa: E731,B023
            pts, rr = [a(0.455, 0.006), a(0.38, 0.013), a(0.30, 0.016), a(0.20, 0.009), a(0.155, 0.006)], [0.076, 0.075, 0.069, 0.057, 0.053]
            g2.chain(pts, rr, k=0.012, col=fur)
            for w in (1, -1):
                th = np.linspace(0, 2 * math.pi * 2.5, 60)
                zz = np.linspace(0.175, 0.435, 60)
                cord.chain([a(float(z), 0.012) + V(math.sin(q * w) * r, -math.cos(q * w) * r, 0) for q, z, r in zip(th, zz, np.interp(zz, [0.155, 0.20, 0.30, 0.38, 0.455], [0.060, 0.063, 0.076, 0.083, 0.083]))], [0.0052] * 60, n=1, k=0.002, col=dk * 1.3)
        fb = body("gaiter", g2, "fur", 0.006, 9000)
        out += [fb, S.fur("gaiter_fur", fb, g2, mat("fur"), lambda P, N: np.stack([P[:, 0] * 0, P[:, 1] * 0, P[:, 0] * 0 - 1], 1), lambda P, N: (0.040, 0.011), rng, tries=30000, split=3, stations=5, lift=0.16,
                          spacing=0.36, tip=1.5, root=0.45, curl=0.2, pal=[fur, fur * 0.75, fur * 1.3, rgb("#3a2d20")]), body("boot_cord", cord, "leather", 0.0032, 14000, leather(cord, pale), uv=8)]
    if me.ops:
        out.append(body("boot_buckles", me, "metal", 0.0020, 7000, steel, uv=8))
    return out


# ------------------------------------------------------------------ cloak, fur, hood, shoulders

def cloak(p):
    out = []
    if p["cloak"]:
        col = rgb(p["cloak"])
        d = Sdf()
        d.ell((0, 0.026, 1.425), (0.262, 0.128, 0.090), k=0.06, col=col)
        d.chain([(0, 0.050, 1.30), (0, 0.058, 1.10), (0, 0.075, 0.80), (0, 0.095, 0.36)], [0.205, 0.215, 0.242, 0.292], k=0.06, col=col, squash=((0, 1, 0), 0.64))

        def fold(P):
            z = P[..., 2]
            a = np.arctan2(P[..., 0], P[..., 1] + 0.05)
            w = a * 6.5 + noise(np.stack([a * 1.3, z * 0 + 2, z * 1.1], -1).astype(np.float32), 1, 2) * 5
            deep = (np.sqrt(np.sin(w) ** 2 + 0.05) - 0.6) * 0.042 * smoothstep(1.42, 0.62, z)
            w2 = a * 17 + noise(P * V(1, 1, 0.3), 5, 7) * 6
            sag = 0.010 * crest(noise(np.stack([P[..., 0] * 2.2, P[..., 1] * 0, z * 10 - 26 * P[..., 0] ** 2], -1).astype(np.float32), 1, 5)) * smoothstep(1.05, 1.3, z) * smoothstep(0.03, 0.12, P[..., 1])
            return deep + 0.0045 * np.sin(w2) * smoothstep(1.4, 1.0, z) - sag
        c = Sdf()

        def sheet(P):
            f = lambda Q: d.eval(Q) + fold(Q)  # noqa: E731
            v = f(P)
            slope = np.sqrt(sum((f(P + e) - v) ** 2 for e in np.eye(3, dtype=np.float32) * 0.004)) / 0.004
            return np.abs(v) / np.clip(slope, 0.5, 3) - 0.0088
        c.fn(sheet, (-0.36, -0.2, 0.33), (0.36, 0.36, 1.56), k=0.002, col=col)
        edge = lambda P: lerp(-0.040, 0.066, smoothstep(1.49, 1.30, P[..., 2])) + np.sin(P[..., 2] * 15) * 0.007 - P[..., 1]  # noqa: E731
        c.clip(edge, k=0.004)
        c.clip(lambda P: 0.092 - np.sqrt(P[..., 0] ** 2 + (P[..., 1] - 0.01) ** 2), k=0.008)
        low = C.rag(0.44, 0.022, 5, 2, (0, -0.1))
        c.clip(low, k=0.004)

        def paint(P, N, q):
            n = fbm(P, 6, 4, 6)
            q = mix(q, q * 0.45, smoothstep(0.45, 0.75, n) * 0.7)
            q = mix(q, q * 1.5 + 0.008, smoothstep(0.5, 0.8, fbm(P, 11, 3, 1)) * 0.35)
            rim = smoothstep(-0.050, -0.044, low(P))
            q = mix(q, rgb(p["dark"]), rim * 0.75)
            return mix(q, rgb("#2a211a"), smoothstep(0.80, 0.42, P[:, 2] + (n - 0.5) * 0.35) * 0.65)
        out.append(body("cloak", c, "cloth", 0.0060, 46000, paint, uv=7))
    if p["fur"] and p["vest"] != "hide":
        out += mantle(p)
    if p["hood"]:
        out += hood(p)
    if p["pauldron"]:
        out += pauldrons(p)
    return out


def clasp(p, z=1.392, x=0.066):
    b, dk = trunk(0.020), rgb(p["dark"])
    me, st = Sdf(), Sdf()
    pts = [S.hit(b, (q, 0, w), (0, -1, 0)) + V(0, -0.012, 0) for q, w in ((-x, z), (-x / 2, z - 0.011), (0, z - 0.014), (x / 2, z - 0.011), (x, z))]
    st.chain(pts, [0.0095] * 5, k=0.003, col=dk, squash=((0, 1, 0), 0.35))
    for q in (pts[0], pts[-1]):
        q = q + V(0, -0.010, 0)
        me.ell(q, (0.0215, 0.0070, 0.0215), k=0.002, col=rgb(p["brass"])).ell(q + V(0, -0.0060, 0), (0.0160, 0.0050, 0.0160), k=0.001, mode="-").ell(q + V(0, -0.004, 0), (0.0085, 0.0055, 0.0085), k=0.001, col=rgb(p["brass"]))
        for a in range(8):
            me.ell(q + V(math.cos(a * math.pi / 4) * 0.0185, -0.0060, math.sin(a * math.pi / 4) * 0.0185), 0.0024, k=0.001, col=rgb(p["brass"]))
    return [body("clasp", st, "leather", 0.003, 3000), body("brooch", me, "metal", 0.0017, 9000, steel, uv=8)]


def mantle(p):
    """Wolf fur, soft and close, thinning over the collarbones."""
    rng = np.random.default_rng(31)
    grey = rgb(p["fur"])
    m = Sdf()
    m.ell((0, 0.055, 1.447), (0.215, 0.102, 0.060), k=0.05, col=grey)
    m.ell((0.180, 0.020, 1.440), (0.090, 0.092, 0.060), k=0.05, col=grey, sym=True)
    m.ell((0, 0.095, 1.488), (0.105, 0.050, 0.050), k=0.05, col=grey)
    m.chain([(0.105, 0.0, 1.488), (0.108, -0.068, 1.462), (0.088, -0.118, 1.408)], [0.040, 0.036, 0.024], k=0.04, col=grey, sym=True)
    m.ell((0, -0.04, 1.545), (0.080, 0.118, 0.115), k=0.03, mode="-")
    ob = body("mantle", m, "fur", 0.0075, 8000)

    def flow(P, N):
        return np.stack([P[:, 0] * 3.4, np.where(P[:, 1] > 0.02, 0.8, -0.35), P[:, 2] * 0 - 0.8], 1)
    return [ob, S.fur("mantle_fur", ob, m, mat("fur"), flow, lambda P, N: (0.066, 0.0125), rng, tries=60000, split=3, stations=6, lift=0.22, spacing=0.34, tip=1.55, root=0.42, curl=0.16,
                      pal=[grey, grey * 0.8, grey * 1.25, rgb("#463d35"), rgb("#75695c")])] + clasp(p)


def hood(p):
    """A cowl round the neck with the hood fallen on the back."""
    col = rgb(p["cloak"]) * 1.12
    s = Sdf()
    s.ell((0, 0.016, 1.440), (0.205, 0.142, 0.072), k=0.05, col=col)
    ringp = [(0.086 * math.sin(a), 0.018 - 0.092 * math.cos(a), 1.478 + 0.034 * (1 - math.cos(a)) * 0.5) for a in np.linspace(0, 2 * math.pi, 17)]
    s.chain(ringp, [0.029] * 17, n=2, k=0.03, col=col)
    s.chain([(0, 0.105, 1.520), (0, 0.150, 1.450), (0, 0.158, 1.340), (0, 0.140, 1.235)], [0.060, 0.074, 0.058, 0.016], k=0.05, col=col, squash=((0, 1, 0), 0.62))
    s.ell((0, 0.095, 1.545), (0.070, 0.040, 0.030), k=0.02, mode="-")

    def fold(P):
        a = np.arctan2(P[..., 0], -P[..., 1])
        r = np.sqrt(P[..., 0] ** 2 + P[..., 1] ** 2)
        q = np.stack([np.cos(a) * 1.1, np.sin(a) * 1.1, (P[..., 2] * 1.0 - r * 0.55) * 21], -1).astype(np.float32)
        return -0.0110 * crest(noise(q, 1, 4)) - 0.0035 * crest(noise(P, 17, 2)) + 0.004
    s.disp(fold)
    s.ell((0, -0.012, 1.560), (0.070, 0.088, 0.120), k=0.012, mode="-")
    rim = lambda P: 1.400 - 0.10 * np.maximum(-P[..., 1], 0) - 0.42 * np.abs(P[..., 0]) * 0 + (noise(P, 14, 4) - 0.5) * 0.012 - P[..., 2] - 9 * np.maximum(P[..., 1] - 0.09, 0)  # noqa: E731
    s.clip(rim, k=0.004)
    return [body("cloak_hood", s, "cloth", 0.0050, 30000, cloth(amount=0.5), uv=7)]


def pauldrons(p):
    """Three layered plates of hardened leather over the shoulder."""
    out, le, pale = [], rgb(p["leather"]), rgb(p["pale"])
    for sx in ((1,) if p["pauldron"] == "one" else (1, -1)):
        s, me = Sdf(), Sdf()
        for i, (z, x, r) in enumerate(((1.322, 0.230, 0.070), (1.366, 0.225, 0.077), (1.408, 0.213, 0.084))):
            c = V(sx * x, 0.010, z)
            dome = Sdf().ell(c, (r * 0.92, r * 1.04, r * 0.84), rot(y=sx * 18))
            lowz = z - 0.006
            cutp = lambda P, lowz=lowz: lowz - P[..., 2] + 0.25 * (sx * P[..., 0] - 0.22) - 2.2 * np.maximum(np.abs(P[..., 1] - 0.01) - 0.03, 0) ** 2 * 6  # noqa: E731,B023
            lo, hi = c - V(0.11, 0.11, 0.05), c + V(0.11, 0.11, 0.11)

            def plate(P, dome=dome, cutp=cutp):
                return np.maximum(np.maximum(np.abs(dome.eval(P)) - 0.0040, cutp(P)), 0.150 - sx * P[..., 0]) * 0.85  # noqa: B023
            s.fn(plate, lo, hi, k=0.001, col=le * (0.85 + 0.12 * i))
            s.fn(lambda P, dome=dome, cutp=cutp: np.maximum(np.maximum(np.abs(dome.eval(P)) - 0.0064, np.abs(cutp(P) + 0.005) - 0.005), 0.150 - sx * P[..., 0]) * 0.85, lo, hi, k=0.001, col=rgb(p["dark"]))  # noqa: B023
            out += rivets("mantle_rv", dome, cutp, -0.018, lo + V(0.0, 0, 0), hi, 0.034, 0.0045, rgb(p["brass"]), 0.004)
        s.fn(lambda P: 9.0 + 0 * P[..., 0], (0, 0, 1.4), (0.01, 0.01, 1.41), k=0.001)
        s.ops.pop()
        out.append(body("mantle", s, "leather", 0.0034, 26000, leather(s, pale), uv=6))
        if p["hood"]:
            continue
        # The strap that holds it, over the chest and back.
        b, st = trunk(0.021), Sdf()
        band(st, b, nrm(V(-sx * 0.42, 0, 1)), 1.330 / math.hypot(0.42, 1), 0.0100, 0.0045, (min(0, sx * 0.19), -0.24, 1.25), (max(0, sx * 0.19), 0.24, 1.47), rgb(p["dark"]) * 1.2, k=0.002)
        if sx > 0:
            for y in (-1, 1):
                q = S.hit(b, (0, 0, 1.330), (0, y, 0)) + V(0, y * 0.005, 0)
                me.cone(q, q + V(0, y * 0.004, 0), 0.0200, k=0.002, col=rgb(p["metal"])).cone(q + V(0, y * 0.022, 0), q + V(0, y * 0.030, 0), 0.0135, k=0.002, mode="-")
            out.append(body("brooch", me, "metal", 0.0022, 3000, steel, uv=8))
        out.append(body("clasp", st, "leather", 0.0036, 7000, leather(st, pale), uv=6))
    return out


PIECES = {"Torso": torso, "Belt": belt, "Arms": arms, "Hands": hands, "Legs": legs, "Boots": boots, "Cloak": cloak}


# ------------------------------------------------------------------ pictures

def bone_name(piece, name):
    """Names hero_sculpt.weights knows."""
    if name == "bare_arm":
        return name
    if piece == "Cloak":
        return "cloak" if name.startswith(("cloak", "mantle")) else name
    return name


def dress(name, only=None):
    if name == "now":  # today's body, for comparison
        return {k: f() for k, f in HS.PIECES.items() if k != "Head"}
    if name == "body":
        return undressed(BASE)
    p = {**BASE, **VARIANTS[name]}
    return {k: f(p) for k, f in PIECES.items() if not only or k in only}


def head(kept=None):
    """The Wanderer's head in full detail; kept = a .blend that saves making it again."""
    if kept and os.path.exists(kept):
        with bpy.data.libraries.load(kept) as (a, b):
            b.objects = a.objects
        for o in b.objects:
            bpy.context.scene.collection.objects.link(o)
        return list(b.objects)
    F.Local.REACH = 0.035
    obs = F.head({**F.BASE, **F.VARIANTS["a_wanderer"], "rough": 1.45})
    F.Local.REACH = 0.06
    if kept:
        bpy.data.libraries.write(kept, set(obs))
    return obs


ARMS = 5.0  # degrees back towards the body; hero_sculpt.stance takes them 8 away


def ease(t):
    """Standing at ease: chest up, arms off the body and bent, feet apart, the weight on one leg."""
    r, up = HS.stance(H.idle_pose, True)(t)
    X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    for b, a in {"upper_arm.L": [(Y, ARMS), (X, 3)], "upper_arm.R": [(Y, -ARMS), (X, 2)], "forearm.L": [(X, -9)], "forearm.R": [(X, -7)], "thigh.L": [(Y, -2.5)], "thigh.R": [(Y, 2.5)], "foot.L": [(Y, 2.5)], "foot.R": [(Y, -2.5)],
                 "chest": [(X, -3)], "head": [(X, 3)]}.items():
        r[b] = r.get(b, []) + a
    return r, up


PLAIN = HS.weights


def shoulder(plain):
    """hero_sculpt's weights, with a shoulder that bends softly where the skin is bare."""
    def f(piece, name, P):
        w = plain(piece, name, P)
        if name not in ("chest", "bare_arm"):
            return w
        x, z = np.abs(P[:, 0]), P[:, 2]
        a = smoothstep(0.150, 0.212, x - 0.030 * smoothstep(1.38, 1.24, z)) * smoothstep(1.02, 1.16, z + 9 * (x > 0.185))
        out = {}
        for n, q in (plain("Torso", "chest", P), 1 - a), (plain("Arms", "sleeves", P), a):
            for b, v in n.items():
                out[b] = out.get(b, 0) + v * q
        return out
    return f


def posed(made, arm):
    HS.weights = shoulder(PLAIN)
    for piece, parts in made.items():
        for o in parts:
            HS.bind(o, piece, [(bone_name(piece, o.name.split(".")[0]), len(o.data.vertices))])
            o.parent = arm
            o.modifiers.new("rig", "ARMATURE").object = arm


VIEWS = {"front": (-24, 5, (0, 0.02, 0.905), 4.15, (1000, 1500)), "side": (62, 5, (0, 0.02, 0.905), 4.15, (1000, 1500)), "back": (158, 7, (0, 0.02, 0.905), 4.15, (1000, 1500)),
         "close": (-20, 4, (0, 0, 1.27), 2.30, (1200, 1300)), "low": (-28, 8, (0, 0, 0.42), 2.30, (1200, 1300)), "hand": (-55, 4, (-0.24, 0, 0.95), 1.1, (1000, 1000))}


def shoot(folder, name, views, arm, samples=40):
    """The figure turns, the light stays."""
    sc, cam = C.studio((1000, 1500), samples, ground=False, extent=1.05, centre=(0, 0, 1.0))
    sc.view_settings.exposure = 0.40
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=0.50, fill_type="NGON", location=(0, 0, -0.001))
    g = bpy.context.object
    g.name = "floor"
    m = bpy.data.materials.new("floor")
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.010, 0.012, 0.012, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    g.data.materials.append(m)
    for v in views:
        yaw, pitch, at, dist, size = VIEWS[v]
        sc.render.resolution_x, sc.render.resolution_y = size
        arm.rotation_euler.z = math.radians(-24 - yaw)
        C.shoot(sc, cam, os.path.join(folder, "%s_%s.png" % (name, v)), at, -24, pitch, dist)


def main():
    global ROUGH
    argv = sys.argv[sys.argv.index("--") + 1:]
    opt = dict(a.split("=", 1) for a in argv if "=" in a)
    ROUGH = float(opt.get("rough", 1.0))
    os.makedirs(opt["out"], exist_ok=True)
    only = opt["pieces"].split(",") if "pieces" in opt else None
    for v in opt.get("only", ",".join(VARIANTS)).split(","):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        made = dress(v, only)
        if not only or "Head" in only:
            made["Head"] = head(opt.get("head"))
        arm = H.make_armature()
        posed(made, arm)
        act = H.make_action(arm, "idle", ease if v != "now" else HS.stance(H.idle_pose, True), 75, True)
        arm.animation_data.action = act
        for tr in arm.animation_data.nla_tracks:
            tr.mute = True
        HS.ground(arm, 1.0)
        bpy.context.scene.frame_set(10)
        print("BODY", v, {k: sum(len(o.data.polygons) for o in q) for k, q in made.items()})
        shoot(opt["out"], v, opt.get("views", "front,back,close").split(","), arm)


if __name__ == "__main__":
    main()

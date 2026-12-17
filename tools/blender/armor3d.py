"""The three armour sets (Content Bible, chapter 7) for the hero, sculpted and baked like him (Blender, headless).

  iron_guardian   heavy: weathered iron, brass tree of the forest, a bear on the shoulder
  forest_hunter   light: leather cut into pine-cone scales, a wolf's head for a hood
  forest_druid    magic: layered robe, antlers, bark shoulders with glowing runes

One glTF per set: the hero's skeleton and four skinned meshes named by item id (iron_helmet, iron_chestplate...).
scripts/player/hero_outfit.gd hangs a mesh on the hero and hides the clothes it replaces.

Run:
  Blender -b --factory-startup --python tools/blender/armor3d.py -- [only=iron_guardian] [look=/dir]
    -> assets/source_models/armor/<set>.gltf + textures/;  look = check pictures of the detailed set only
"""
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arms3d as A  # noqa: E402
import creatures as C  # noqa: E402
import creatures_game as G  # noqa: E402
import hero as H  # noqa: E402
import hero_sculpt as HS  # noqa: E402
import sculpt as S  # noqa: E402
from arms3d import Loc, crystal, frame, lash, leaf, lenses, runes, teeth  # noqa: E402
from creatures import angle, band, folds, grime, mat, mix, rag  # noqa: E402
from hero_sculpt import h, joints  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, noise, nrm, rgb, rot, smoothstep as ss  # noqa: E402

OUT = os.path.join(C.ROOT, "assets", "source_models", "armor")
TRIS, SIZE, REACH = 24000, 2048, 0.008
TOTAL = {"iron_guardian": 30000}
SHARE = {"helm": 2.4, "pauldron": 1.8, "shoulder": 1.4, "helm_brass": 1.4}  # smooth shells in plain sight get more triangles
C.MATS["plate"] = ("none", 0.43, 0.9, 0.0, False)  # hammered steel without the streaks of "metal"
C.MATS["mail"] = ("none", 0.5, 0.75, 0.0, False)

IRON, IRON_L, IRON_D = rgb("#6b6b6a"), rgb("#8f8f8c"), rgb("#3d3c3b")
BRASS, RUST = rgb("#a07c3c"), rgb("#5a3018")
MOSS, MOSS_D, MOSS_L = rgb("#3f4329"), rgb("#24281b"), rgb("#5a6038")
LE, LE_D, LE_L = rgb("#4a3020"), rgb("#26180f"), rgb("#74502f")
BARK, BARK_L, ROOT = rgb("#4a3b2e"), rgb("#75604a"), rgb("#4f3a28")
SILK, FIBRE = rgb("#b9b29c"), rgb("#8c7c56")
GREY = rgb("#5f574e")
BONE, BONE_D = rgb("#c9b891"), rgb("#6a553a")
RUNE, RUNE_L = A.RUNE, A.RUNE_L


# ------------------------------------------------------------------ shared parts

def tint(s, col):
    s.ops = [(m, f, a, b, k, None if c is None else col) for m, f, a, b, k, c in s.ops]
    return s


def trunk(grow, col):
    return tint(HS.trunk(grow), col)


def skirted(grow, col, z1, r1, inner=True):
    """Body with a skirt down to z1; hollow from below."""
    s = trunk(grow, col)
    sq = ((0, 1, 0), 0.82)
    s.chain([(0, 0.012, 0.99), (0, 0.012, 0.88), (0, 0.012, z1 - 0.03)], [0.152 + grow, 0.18 + grow, r1], k=0.04, col=col, squash=sq)
    if inner:
        s.chain([(0, 0.012, 0.9), (0, 0.012, 0.8), (0, 0.012, z1 - 0.16)], [0.08, 0.162 + grow, r1 - 0.011], k=0.01, mode="-", squash=sq)
    return s


def neck_hole(s, r=(0.078, 0.11, 0.095)):
    return s.ell((0, -0.055, 1.54), r, k=0.015, mode="-")


def shell(s, base, t, window, lo, hi, col, k=0.003, off=0.0):
    """A plate lying on the field `base`: 2t thick, where window(P) < 0."""
    s.fn(lambda P: np.maximum(np.abs(base.eval(P) - off) - t, window(P)) * 0.8, lo, hi, k=k, col=col)
    return s


def steel(amount=0.5, tone=1.0):
    """Hammered, scratched iron with rust in the corners."""
    def paint(P, N, c):
        n = fbm(P, 9, 4, 3)
        c = mix(c, c * 0.45, ss(0.5, 0.75, n) * amount)
        c = mix(c, RUST, ss(0.6, 0.78, fbm(P, 14, 4, 8)) * amount * 0.7)
        c = c * (0.78 + 0.44 * fbm(P, 42, 3, 5))[:, None] * tone
        return mix(c, IRON_L * 1.3, ss(0.7, 0.78, noise(P * V(1, 1, 6), 60, 2)) * 0.3)
    return paint


def mail_relief(u, z, p=0.0165):
    v = z / p
    row = np.floor(v)
    fu = np.mod(u / p + 0.5 * np.mod(row, 2), 1) - 0.5
    fv = np.mod(v, 1) - 0.5
    return np.exp(-((np.sqrt(fu * fu + fv * fv) - 0.36) / 0.15) ** 2)


def rings_disp(s, f):
    """Carves mail rings; the light model is made without them and only has them baked in."""
    s.rings = len(s.ops)
    return s.disp(lambda P: -0.0036 * mail_relief(*f(P)))


def mail_body(name, s, vox, tris, paint):
    """The detailed mail, and the smooth body it is baked onto."""
    ob = S.body(name, s, mat("mail"), vox, tris, paint, uv=6)
    s.ops[s.rings] = ("d", lambda P: 0 * P[..., 0] - 0.0016, None, None, 0, None)
    ob["plain"] = S.body(name + "_plain", s, mat("mail"), 0.0055, 16000, None, uv=6, ao=0).name
    return ob


def scales(u, z, w, d, seed=1):
    """Pine-cone scales in rows: (height 0..1 rising to the tip, own number 0..1 of each scale, 1 on its rim)."""
    H_, I_, E_ = np.zeros(z.shape, np.float32), np.zeros(z.shape, np.float32), np.zeros(z.shape, np.float32)
    base = np.floor(z / d)
    for i in (0, 1):  # the upper row lies over the lower one
        r = base + i
        t = ((r + 1) * d - z) / (1.75 * d)
        x = u / w + 0.5 * np.mod(r, 2)
        c = np.floor(x)
        f = np.abs(x - c - 0.5)
        half = 0.53 * np.sqrt(np.clip(1 - np.clip((t - 0.3) / 0.7, 0, 1) ** 1.7, 0, 1))
        into = np.clip((half - f) * 6, 0, 1)
        on = (into > 0) & (t >= 0) & (t <= 1)
        rib = np.exp(-(f / 0.05) ** 2) * 0.16
        H_ = np.where(on, (0.25 + 0.6 * t) * into ** 0.4 + rib, H_)
        I_ = np.where(on, np.mod(np.abs(np.sin(r * 12.9898 + c * 78.233 + seed) * 43758.5453), 1), I_)
        E_ = np.where(on, 1 - into, E_)
    return H_, I_, E_


def cape(col, dark, light, hem, window=None, wide=1.0):
    """Worn cloth hanging from the shoulders."""
    d = Sdf()
    d.ell((0, 0.03, 1.41), (0.272 * wide, 0.14, 0.108), k=0.06, col=col)
    d.chain([(0, 0.05, 1.28), (0, 0.06, 1.1), (0, 0.08, 0.8), (0, 0.1, 0.3)], [0.222 * wide, 0.238 * wide, 0.264 * wide, 0.3 * wide], k=0.06, col=col, squash=((0, 1, 0), 0.68))

    def fold(P):
        a = np.arctan2(P[..., 0], P[..., 1] + 0.05)
        return np.sin(a * 9 + noise(P * V(1, 1, 0.35), 4, 5) * 5) * 0.022 * ss(1.42, 0.75, P[..., 2]) + np.sin(a * 21 + noise(P, 5, 7) * 6) * 0.004 * ss(1.45, 1.2, P[..., 2])
    c = Sdf()

    def sheet(P):
        f = lambda Q: d.eval(Q) + fold(Q)  # noqa: E731
        v = f(P)
        slope = np.sqrt(sum((f(P + e) - v) ** 2 for e in np.eye(3, dtype=np.float32) * 0.004)) / 0.004
        return np.abs(v) / np.clip(slope, 0.35, 3) - 0.0085
    c.fn(sheet, (-0.36, -0.2, hem - 0.1), (0.36, 0.36, 1.56), k=0.002, col=col)
    c.clip(lambda P: lerp(-0.01, 0.085, ss(1.5, 1.34, P[..., 2])) + np.sin(P[..., 2] * 17) * 0.008 - P[..., 1], k=0.004)
    c.clip(lambda P: 0.1 - np.sqrt((P[..., 0] / 1.05) ** 2 + P[..., 1] ** 2), k=0.01)
    c.clip(rag(hem, 0.045, 6, 2, (0, -0.1)), k=0.004)
    if window:
        c.clip(window, k=0.004)

    def paint(P, N, c_):
        n = fbm(P, 6, 4, 6)
        c_ = mix(c_, dark, ss(0.45, 0.75, n) * 0.7)
        c_ = mix(c_, light, ss(0.5, 0.8, fbm(P, 11, 3, 1)) * 0.4)
        return mix(c_ * (0.75 + 0.5 * fbm(P, 24, 3))[:, None], rgb("#231c15"), ss(hem + 0.35, hem, P[:, 2] + (n - 0.5) * 0.35) * 0.7)
    return S.body("cape", c, mat("cloth"), 0.0078, 22000, paint, uv=4)


def skull(grow, col):
    """The space that hair and beard need, plus `grow`."""
    s = Sdf()
    s.ell(h + V(0, 0.024, 0.047), (0.079 + grow, 0.098 + grow, 0.087 + grow), k=0.03, col=col)
    s.ell(h + V(0, -0.033, 0.056), (0.064 + grow, 0.053 + grow, 0.055 + grow), k=0.04, col=col)
    s.ell(h + V(0, 0.055, -0.02), (0.068 + grow, 0.062 + grow, 0.075 + grow), k=0.05, col=col)
    return s


def limb(sx, pts, radii, col, s=None, **kw):
    s = s or Sdf()
    s.chain(pts, radii, col=col, **kw)
    return s


def sleeves(col, cuff=0.36, grow=0.0, rings=False, bell=0.0):
    """Both sleeves, shoulder to forearm; bell widens them towards the hand."""
    sl = Sdf()
    for sx in (-1, 1):
        a, b, c = joints(sx)[3:]
        sl.ell(a + V(-sx * 0.002, 0, -0.008), (0.07 + grow, 0.074 + grow, 0.074 + grow), k=0.03, col=col)
        sl.chain([a + V(sx * 0.004, 0, -0.03), lerp(a, b, 0.5) + V(sx * 0.004, -0.004, 0), b], [0.07 + grow, 0.062 + grow, 0.052 + grow], k=0.03, col=col)
        if bell:
            sl.chain([b, lerp(b, c, 0.35), lerp(b, c, 0.8) + V(0, 0.016, 0)], [0.055, 0.061, 0.061 + bell], k=0.02, col=col)
            sl.chain([lerp(b, c, 0.45), lerp(b, c, 1.02) + V(0, 0.02, 0)], [0.046, 0.057 + bell], k=0.006, mode="-")
            n = nrm(c - b)
            sl.fn(lambda P, c=lerp(b, c, 0.8), n=n: -((P - c) @ n), np.minimum(b, c) - 0.14, np.maximum(b, c) + V(0.14, 0.14, -0.06), mode="-", k=0.004)  # cut the end open
        else:
            sl.chain([b, lerp(b, c, cuff * 0.6), lerp(b, c, cuff)], [0.052 + grow, 0.049 + grow, 0.034], k=0.02, col=col)
    if rings:
        rings_disp(sl, lambda P: (np.arctan2(np.abs(P[..., 0]) - 0.225, P[..., 1]) * 0.065, P[..., 2]))
    else:
        sl.disp(lambda P: np.sin(P[..., 2] * 115 + noise(P, 12, 1) * 10) * 0.0032)
    return sl


def forearm(q0, q1, r0, r1, col, rim=None, s=None):
    s = s or Sdf()
    for sx in (-1, 1):
        b, c = joints(sx)[4:]
        M = frame(c - b)
        s.chain([lerp(b, c, q0), lerp(b, c, (q0 + q1) / 2), lerp(b, c, q1)], [r0, (r0 + r1) / 2 + 0.002, r1], k=0.008, col=col)
        if rim is not None:
            for q, r in ((q0, r0 + 0.004), (q1, r1 + 0.004)):
                s.ell(lerp(b, c, q), (r, r, 0.0075), M, k=0.003, col=rim)
    return s


def trousers(col, grow=0.0):
    s = Sdf()
    for sx in (-1, 1):
        a, b, c = joints(sx)[:3]
        s.chain([a + V(0, 0.01, 0.0), lerp(a, b, 0.3) + V(sx * 0.008, 0.006, 0), lerp(a, b, 0.7), b + V(0, -0.006, 0)], [0.083 + grow, 0.084 + grow, 0.071 + grow, 0.061 + grow], k=0.03, col=col)
        s.chain([b + V(0, -0.006, 0), lerp(b, c, 0.22) + V(0, 0.008, 0), lerp(b, c, 0.4)], [0.06 + grow, 0.053, 0.04], k=0.02, col=col)
    return s.ell((0, 0.014, 0.95), (0.14, 0.108, 0.09), k=0.05, col=col)


def shin(sx, q):
    b, c = joints(sx)[1:3]
    return lerp(b, c, q) + V(0, 0.018 * math.sin(math.pi * min(q * 1.3, 1)), 0)


def shoe(s, sx, col, sole, toe=1.0):
    """Foot part of a boot."""
    c = joints(sx)[2]
    g = V(c[0], c[1], 0)
    s.ell(g + V(0, 0.012, 0.055), (0.044, 0.057, 0.055), k=0.03, col=col)
    s.chain([tuple(g + V(0, -0.02, 0.075)), tuple(g + V(sx * 0.006, -0.085, 0.05)), tuple(g + V(sx * 0.01, -0.14, 0.036))], [0.045, 0.043, 0.033 * toe], k=0.03, col=col)
    s.ell(g + V(sx * 0.012, -0.12, 0.034), (0.047, 0.059, 0.031), k=0.02, col=col)
    s.chain([tuple(g + V(0, 0.03, 0.008)), tuple(g + V(sx * 0.004, -0.05, 0.008)), tuple(g + V(sx * 0.012, -0.125, 0.008))], [0.047, 0.046, 0.054], k=0.004, col=sole, squash=((0, 0, 1), 0.28))
    return g


def floor_cut(s):
    return s.box((0, 0, -0.05), (1, 1, 0.05), mode="-", k=0.002, round=0.001)


def muddy(P, N, col):
    return mix(grime(P, col, 0.4, 3), rgb("#3b3022"), ss(0.12, 0.0, P[:, 2] + (fbm(P, 14, 3) - 0.5) * 0.15) * 0.7)


def soil(P, N, col):
    return grime(P, col, 0.4, 3)


def dyed(col2, f=6, amount=0.6):
    def paint(P, N, col):
        return grime(P, mix(col, col2, ss(0.45, 0.72, fbm(P, f, 4, 8)) * amount), 0.4, 3)
    return paint


def on_front(base, x, z, out=0.0):
    return S.hit(base, (x, 0, z), (0, -1, 0)) + V(0, -out, 0)


TREE = [[(0, -0.5), (0, -0.1), (0, 0.28)], [(0, -0.04), (0.2, 0.1), (0.31, 0.3), (0.33, 0.5)], [(0.2, 0.1), (0.4, 0.16), (0.5, 0.34)], [(0, 0.12), (0.11, 0.3), (0.13, 0.62)], [(0, 0.28), (0, 0.5), (0, 0.72)],
        [(0, -0.4), (0.16, -0.52), (0.32, -0.46), (0.42, -0.3)], [(0, -0.46), (0.07, -0.64), (0.17, -0.78)], [(0, -0.5), (0, -0.7), (0, -0.86)]]


def tree(s, base, c, size, rad, col, out=0.002):
    """The rooted tree of the forest, the same sign as on the iron shield."""
    for ln in TREE:
        for sx in ((1, -1) if any(x for x, _ in ln) else (1,)):
            pts = [tuple(on_front(base, c[0] + sx * x * size, c[1] + y * size, out)) for x, y in ln]
            n = len(pts) - 1
            s.chain(pts, [rad * (1.15 - 0.6 * i / n) for i in range(n + 1)], k=0.004, col=col)
    return s


def buckle(me, p, w=0.034, col=BRASS):
    me.box(p, (w, 0.0075, w), round=0.006, k=0.003, col=col).box(p, (w * 0.6, 0.03, w * 0.62), round=0.004, k=0.003, mode="-")
    me.cone(p + V(-w * 0.8, -0.004, 0), p + V(w * 0.8, -0.005, 0), 0.0042, k=0.002, col=col)


def pouch(s, me, c, r, z, col):
    R = rot(z=z)
    s.box(c, r, R, round=0.018, k=0.01, col=col)
    s.box(V(*c) + V(0, 0, r[2] * 0.5) + R @ V(0, -0.004, 0), (r[0] * 1.06, r[1] * 1.1, r[2] * 0.52), R, round=0.013, k=0.003, col=col * 0.78)
    me.ell(V(*c) + R @ V(0, -r[1] * 1.12, 0.002), (0.007, 0.005, 0.007), k=0.002, col=BRASS)


def branch(base, d, L, r, n, seed, c0, c1, up=(0, 0, 1), spread=0.75):
    """An antler: one beam curving towards `up`, with tines. Items for S.spikes."""
    g = np.random.default_rng(seed)
    base, d, up = V(*base), nrm(V(*d)), V(*up)
    pts = [base + d * L * t + up * L * 0.55 * t * t for t in (0, 0.25, 0.5, 0.75, 1.0)]
    items = [([tuple(p) for p in pts], [r, r * 0.86, r * 0.7, r * 0.5, r * 0.1], c0, c1)]
    for i in range(n):
        t = lerp(0.18, 0.8, i / max(n - 1, 1))
        p = base + d * L * t + up * L * 0.55 * t * t
        q = nrm(d * 0.25 + up * 0.8 + V(0, -1 if i % 2 == 0 else 0.35, 0) * spread + g.normal(0, 0.12, 3))
        l = L * lerp(0.42, 0.26, t) * g.uniform(0.85, 1.15)
        w = r * (1 - 0.5 * t) * 0.66
        items.append(([tuple(p), tuple(p + q * l * 0.5), tuple(p + q * l + up * l * 0.22)], [w, w * 0.75, w * 0.1], lerp(c0, c1, 0.4), c1))
    return items


def pelt(name, s, flow, length, rng, tone, vox=0.011, tris=4000, spacing=0.42, tries=20000, split=2):
    """Short-haired body plus its locks."""
    ob = S.body(name, s, mat("fur"), vox, tris, None, uv=4)
    return [ob, S.fur(name + "_fur", ob, s, mat("fur"), flow, length, rng, tries=tries, split=split, stations=5, lift=0.2, spacing=spacing, tip=1.6, root=0.5, pal=tone)]


def pauldron_lame(s, sx, i, r0=0.103, step=0.036, rim=BRASS, col=IRON, drop=0.0):
    a = joints(sx)[3]
    d = nrm(V(sx * 0.42, 0, -1))
    c = a + V(sx * 0.008, 0.002, -0.004) + d * (step * i + drop)
    r = r0 - 0.009 * i
    e = Sdf().ell(c, (r, r * 1.04, r * 0.9))
    cut = 0.028
    lo, hi = c - 0.13, c + 0.13

    def win(P):
        q = (P - c) @ d
        return np.maximum(q - cut - 0.012 * np.cos(np.clip((P[..., 1] - c[1]) * 12, -1.5, 1.5)), np.maximum(0.112 - P[..., 0] * sx, -0.075 - q if i else -1 - q))

    def edge(P):
        q = (P - c) @ d - cut - 0.012 * np.cos(np.clip((P[..., 1] - c[1]) * 12, -1.5, 1.5)) + 0.006
        return np.maximum(np.abs(q) - 0.006, 0.112 - P[..., 0] * sx)
    shell(s, e, 0.0112, win, lo, hi, col, off=-0.007)
    shell(s, e, 0.0144, edge, lo, hi, rim, k=0.002, off=-0.007)
    return c, e


# ------------------------------------------------------------------ Iron Guardian

def iron_helmet():
    out = []
    o = skull(0.027, IRON)
    o.ell(h + V(0, -0.024, -0.035), (0.096, 0.107, 0.108), k=0.05, col=IRON)
    i = skull(0.0145, IRON)
    i.ell(h + V(0, -0.024, -0.035), (0.0835, 0.0945, 0.12), k=0.05, col=IRON)
    s = Sdf()
    s.ops += list(o.ops)
    s.disp(lambda P: -0.005 * ss(0.016, 0.0, np.abs(P[..., 0])) * ss(h[2] + 0.02, h[2] + 0.05, P[..., 2]))
    s.fn(i.eval, h - 0.2, h + 0.2, mode="-", k=0.002)
    base_z = lambda P: h[2] - 0.105 - 0.02 * ss(-0.02, -0.1, P[..., 1] - h[1]) + 0.03 * ss(0.0, 0.09, P[..., 1] - h[1])  # noqa: E731
    s.clip(lambda P: base_z(P) - P[..., 2], k=0.002)

    def opening(P):  # a T: eyes, then a slot for nose and beard
        q = P - h
        x, z = np.abs(q[..., 0]), q[..., 2]
        eye = np.maximum(np.abs(z - 0.006 - 0.16 * np.maximum(x - 0.03, 0)) - lerp(0.0165, 0.011, ss(0.03, 0.07, x)), x - 0.07)
        slot = np.maximum(x - lerp(0.017, 0.042, ss(-0.02, -0.13, z)), z - 0.005)
        return np.maximum(np.minimum(eye, slot), q[..., 1])
    s.fn(opening, h + V(-0.1, -0.2, -0.2), h + V(0.1, 0.0, 0.05), mode="-", k=0.002)
    out.append(("head", S.body("helm", s, mat("plate"), 0.0036, 26000, steel(0.5), uv=6, width=0.0016)))
    b = Sdf()
    lo, hi = h + V(-0.14, -0.2, -0.2), h + V(0.14, 0.2, 0.2)
    cut_back = lambda P: P[..., 1] - h[1] - 0.0  # noqa: E731
    shell(b, o, 0.0048, lambda P: np.maximum(np.abs(opening(P) - 0.0045) - 0.0045, np.maximum(cut_back(P), base_z(P) - P[..., 2])), lo, hi, BRASS)
    shell(b, o, 0.005, lambda P: np.abs(P[..., 2] - base_z(P) - 0.005) - 0.005 + 10 * np.maximum(0, -opening(P)), lo, hi, BRASS)
    shell(b, o, 0.0055, lambda P: np.maximum(np.abs(P[..., 2] - h[2] - 0.052 - 0.02 * ss(0.0, -0.1, P[..., 1] - h[1]) * ss(0.07, 0.0, np.abs(P[..., 0]))) - 0.008, 0 * P[..., 0] - 1), lo, hi, BRASS * 0.85)
    shell(b, o, 0.01, lambda P: np.maximum(np.abs(P[..., 0]) - 0.0055, h[2] + 0.05 - P[..., 2]), lo, hi, BRASS)
    # Nasal, growing out of the brow like a tree trunk.
    p = [on_front(o, 0, h[2] + z, 0.003) for z in (0.07, 0.04, 0.012)] + [h + V(0, -0.134, -0.02)]
    b.chain([tuple(q) for q in p], [0.008, 0.0115, 0.0085, 0.0075], k=0.006, col=BRASS)
    for sx in (-1, 1):
        q = [on_front(o, sx * x, h[2] + z, 0.002) for x, z in ((0.004, 0.034), (0.03, 0.036), (0.056, 0.044), (0.074, 0.066))]
        b.chain([tuple(v) for v in q], [0.0075, 0.0065, 0.0055, 0.003], k=0.005, col=BRASS)
        for z in (-0.06, -0.085):
            b.ell(S.hit(o, h + V(0, -0.05, z), (sx, -0.35, 0)), 0.0055, k=0.002, col=IRON_L)
        for a in (35, 70, 105, 140, 170):
            b.ell(S.hit(o, h + V(0, 0, 0.053), (sx * math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)), 0.0058, k=0.002, col=IRON_L)
    out.append(("head", S.body("helm_brass", b, mat("plate"), 0.0032, 14000, steel(0.35), uv=7, width=0.004)))
    # A crown of forged branches.
    it = []
    for sx in (-1, 1):
        root = S.hit(o, h + V(0, 0.0, 0.07), (sx, -0.12, 0.35))
        it += branch(root - V(sx * 0.006, 0, 0), (sx * 1.0, -0.1, 0.5), 0.15, 0.0135, 3, 4, IRON_D * 1.3, IRON_L * 1.25, spread=0.55)
    out.append(("head", S.spikes("crown", it, mat("plate"), seg=7, steps=4)))
    # Mail curtain: from under the rim onto the shoulders.
    m = Sdf()
    m.chain([tuple(h + V(0, 0.016, -0.03)), tuple(h + V(0, 0.016, -0.12)), (0, 0.022, 1.485), (0, 0.022, 1.44)], [0.088, 0.1, 0.135, 0.165], k=0.02, col=IRON_D)
    m.chain([tuple(h + V(0, 0.016, 0.0)), tuple(h + V(0, 0.016, -0.12)), (0, 0.022, 1.485), (0, 0.022, 1.36)], [0.082, 0.092, 0.126, 0.165], k=0.005, mode="-")
    rings_disp(m, lambda P: (angle(P, (0, 0.02)) * 0.13, P[..., 2]))
    m.clip(lambda P: 1.452 + 0.012 * np.abs(np.sin(angle(P, (0, 0.02)) * 9)) - P[..., 2], k=0.002)
    m.clip(lambda P: 0.055 - np.abs(P[..., 0]) - np.clip(P[..., 1] + 0.03, 0, 1) * 4, k=0.003)  # the beard hangs free

    def rings(P, N, c):
        return mix(steel(0.25)(P, N, c) * 2.1, IRON_D * 0.12, (1 - mail_relief(angle(P, (0, 0.02)) * 0.13, P[:, 2])) * 0.8)
    out.append(("hood", mail_body("aventail", m, 0.0036, 60000, rings)))
    return out


def bear_head(L, col, dark):
    L.ell((0, 0.01, 0), (0.122, 0.125, 0.104), k=0.04, col=col)
    L.ell((0.07, 0.0, -0.045), (0.05, 0.08, 0.055), k=0.04, col=col, sym=True)
    L.cone((0, -0.08, 0.0), (0, -0.175, -0.022), 0.072, 0.058, k=0.03, col=col)
    L.ell((0, -0.226, 0.008), (0.034, 0.024, 0.025), k=0.008, col=dark)
    L.cone((0.02, -0.112, 0.06), (0.085, -0.05, 0.062), 0.02, 0.026, k=0.015, col=col, sym=True)
    L.ell((0.052, -0.118, 0.03), (0.02, 0.02, 0.014), k=0.01, mode="-", sym=True)
    L.box((0, -0.165, -0.088), (0.075, 0.1, 0.022), rot(x=9), k=0.008, mode="-")
    L.cone((0, -0.02, -0.085), (0, -0.155, -0.138), 0.06, 0.04, k=0.02, col=col)
    L.ell((0.092, 0.03, 0.09), (0.042, 0.02, 0.042), rot(y=25), k=0.015, col=col, sym=True)
    L.ell((0.094, 0.008, 0.092), (0.024, 0.014, 0.024), rot(y=25), k=0.006, mode="-", sym=True)
    return L


def iron_chestplate():
    out = []
    # Quilted green coat with a mail shirt over it.
    co = skirted(0.004, MOSS, 0.66, 0.206)
    co.disp(HS.quilt)
    co.disp(folds(7, 0.008, 0.95, 0.7, 5))
    co.clip(rag(0.665, 0.014, 6, 4))
    co.clip(lambda P: 0.012 + np.clip(0.9 - P[..., 2], 0, 0.3) * 0.1 - np.abs(P[..., 0]) - np.clip(P[..., 2] - 0.9, 0, 1) * 4)
    neck_hole(co)
    out.append(("trunk", S.body("coat", co, mat("cloth"), 0.0075, 16000, dyed(MOSS_D, 5, 0.7), uv=5)))
    ma = skirted(0.0115, IRON_D, 0.75, 0.209)
    rings_disp(ma, lambda P: (angle(P, (0, 0.01)) * 0.19, P[..., 2]))
    ma.clip(lambda P: 0.765 + 0.025 * np.abs(np.sin(angle(P) * 8)) - P[..., 2], k=0.002)
    ma.clip(lambda P: 0.02 + np.clip(0.92 - P[..., 2], 0, 0.3) * 0.14 - np.abs(P[..., 0]) - np.clip(P[..., 2] - 0.92, 0, 1) * 4)
    neck_hole(ma, (0.085, 0.118, 0.1))

    def rings(R_, c0):
        return lambda P, N, c: mix(steel(0.25)(P, N, c) * 2.1, IRON_D * 0.12, (1 - mail_relief(angle(P, c0) * R_, P[:, 2])) * 0.8)
    out.append(("trunk", mail_body("mail", ma, 0.0038, 130000, rings(0.19, (0, 0.01)))))
    ms = sleeves(IRON_D, 0.3, 0.003, rings=True)

    def arm_rings(P, N, c):
        return mix(steel(0.25)(P, N, c) * 2.1, IRON_D * 0.12, (1 - mail_relief(np.arctan2(np.abs(P[:, 0]) - 0.225, P[:, 1]) * 0.065, P[:, 2])) * 0.8)
    out.append(("sleeve", mail_body("mail_sleeves", ms, 0.0038, 80000, arm_rings)))
    # Breast plate, waist lames, back plate.
    base = trunk(0.021, IRON)
    base.ell((0, -0.06, 1.3), (0.12, 0.105, 0.13), k=0.08, col=IRON)
    pl, br = Sdf(), Sdf()
    lo, hi = V(-0.3, -0.3, 0.9), V(0.3, 0.3, 1.6)
    top = lambda P: 1.425 - 0.055 * ss(0.11, 0.03, np.abs(P[..., 0])) * (P[..., 1] < 0.02)  # noqa: E731
    low = lambda P: 1.185 - 0.03 * ss(0.12, 0.0, np.abs(P[..., 0]))  # noqa: E731
    arm_hole = lambda P: 0.092 - np.sqrt(((np.abs(P[..., 0]) - 0.235) * 0.95) ** 2 + ((P[..., 2] - 1.4) * 0.72) ** 2)  # noqa: E731
    plate = lambda P: np.maximum(np.maximum(P[..., 2] - top(P), low(P) - P[..., 2]), arm_hole(P))  # noqa: E731
    shell(pl, base, 0.0055, plate, lo, hi, IRON)
    shell(br, base, 0.0078, lambda P: np.maximum(np.abs(P[..., 2] - top(P) + 0.006) - 0.006, arm_hole(P)), lo, hi, BRASS)
    shell(br, base, 0.0072, lambda P: np.maximum(np.abs(P[..., 2] - low(P) - 0.0045) - 0.0045, arm_hole(P)), lo, hi, BRASS)
    shell(br, base, 0.0078, lambda P: np.maximum(np.abs(arm_hole(P) + 0.005) - 0.005, plate(P)), lo, hi, BRASS * 0.9)
    for i in range(4):
        z0 = 1.168 - i * 0.037
        b2 = trunk(0.017 - i * 0.001, IRON)
        f = lambda P, z0=z0: np.abs(P[..., 2] - z0 + 0.03 * ss(0.12, 0.0, np.abs(P[..., 0]))) - 0.0235  # noqa: E731
        shell(pl, b2, 0.0045, f, lo, hi, IRON * (0.92 if i % 2 else 1.04), off=0.0022 * (i % 2))
        for sx in (-1, 1):
            for yy in (-1, 1):
                br.ell(S.hit(b2, (0, 0.01, z0 - 0.005), (sx, yy * 0.75, 0)), 0.0062, k=0.002, col=BRASS)
    pl.disp(lambda P: (noise(P, 26, 4) - 0.5) * 0.0016 - 0.004 * ss(0.012, 0.0, np.abs(P[..., 0])) * (P[..., 1] < 0) * ss(1.2, 1.17, P[..., 2]))
    out.append(("trunk", S.body("plates", pl, mat("plate"), 0.0048, 30000, steel(0.5), uv=5, width=0.0016)))
    tree(br, base, (0, 1.288), 0.128, 0.0078, BRASS, 0.005)
    heart = on_front(base, 0, 1.288, 0.0)
    br.ell(heart + V(0, -0.009, 0), (0.0215, 0.011, 0.0215), k=0.004, col=BRASS)
    out.append(("trunk", S.body("plate_brass", br, mat("plate"), 0.0037, 24000, steel(0.3), uv=7, width=0.0016)))
    out.append(("trunk", crystal("heart", [(heart + V(0, -0.008, 0), (0, -1, 0), 0.016, 0.0135, RUNE, RUNE_L)])))
    # Belt and the plates that guard the hips.
    s, me = Sdf(), Sdf()
    t = skirted(0.017, LE, 0.75, 0.212, inner=False)
    band(s, t, (0, 0, 1), 1.02, 0.024, 0.012, (-0.3, -0.3, 0.97), (0.3, 0.3, 1.07), LE)
    band(s, t, (0, 0, 1), 1.04, 0.003, 0.015, (-0.3, -0.3, 0.97), (0.3, 0.3, 1.07), LE_L, k=0.002)
    band(s, t, (0, 0, 1), 1.0, 0.003, 0.015, (-0.3, -0.3, 0.97), (0.3, 0.3, 1.07), LE_L, k=0.002)
    buckle(me, on_front(t, 0, 1.02, 0.013), 0.033)
    ta, tb = Sdf(), Sdf()
    for c_, hw, z1 in ((0.62, 0.36, 0.765), (1.5, 0.4, 0.8), (2.45, 0.4, 0.78)):
        for sx in (-1, 1):
            an = lambda P, c_=c_, sx=sx: np.abs(angle(P, (0, 0.012)) * sx - c_) / hw  # noqa: E731,B023
            for j in range(3):
                za, zb = 1.0 - j * 0.066, 1.0 - j * 0.066 - 0.082
                zb = max(zb, z1) if j == 2 else zb
                w = lambda P, za=za, zb=zb, j=j, an=an: np.maximum((an(P) - 1 + 0.05 * j) * 0.07, np.maximum(P[..., 2] - za, zb - P[..., 2] + (0.03 if j == 2 else 0.008) * an(P) ** 2))  # noqa: E731
                f = lambda P, w=w, sx=sx: np.maximum(w(P), -P[..., 0] * sx)  # noqa: E731
                shell(ta, t, 0.004, f, (-0.3, -0.3, 0.7), (0.3, 0.3, 1.05), IRON * (1.05 - 0.06 * j), off=0.008 - 0.0025 * j)
                shell(tb, t, 0.0058, lambda P, f=f: np.maximum(np.abs(f(P) + 0.0042) - 0.0042, f(P)), (-0.3, -0.3, 0.7), (0.3, 0.3, 1.05), BRASS if j == 2 else IRON_L * 0.9, off=0.0085 - 0.0025 * j)
    ta.disp(lambda P: (noise(P, 26, 4) - 0.5) * 0.0016)
    out += [("trunk", S.body("tassets", ta, mat("plate"), 0.0048, 22000, steel(0.5), uv=5, width=0.0016)), ("trunk", S.body("tasset_rims", tb, mat("plate"), 0.0042, 18000, steel(0.35), uv=6, width=0.004)),
            ("trunk", S.body("belt", s, mat("leather"), 0.0058, 8000, soil, uv=5, width=0.0016)), ("trunk", S.body("belt_buckle", me, mat("plate"), 0.0035, 2500, steel(0.3), uv=6))]
    # Shoulders: lames on both, a bear keeps watch on the left, branches on the right.
    for sx, n in ((-1, 4), (1, 3)):
        pa = Sdf()
        for i in range(n):
            pauldron_lame(pa, sx, i, drop=0.0 if sx < 0 else 0.016)
        a = joints(sx)[3]
        for i in range(n):
            for yy in (-0.06, 0.06):
                c = a + nrm(V(sx * 0.42, 0, -1)) * (0.036 * i)
                e = Sdf().ell(c + V(sx * 0.008, 0.002, -0.004), (0.103 - 0.009 * i,) * 3)
                pa.ell(S.hit(e, c, (sx * 1, yy * 14, 0.2)), 0.006, k=0.002, col=BRASS)
        out.append(("pauldron", S.body("pauldron", pa, mat("plate"), 0.0046, 16000, steel(0.5), uv=5, width=0.0016)))
    be = Sdf()
    L = Loc(be, (0.226, -0.012, 1.508), rot(z=38) @ rot(x=12), 0.66)
    bear_head(L, IRON * 0.95, IRON_D)
    be.disp(lambda P: np.sin((P[..., 1] * 1.2 + P[..., 2] * 0.5) * 420 + noise(P, 30, 3) * 12) * 0.0009)
    out.append(("pauldron", S.body("bear", be, mat("plate"), 0.0034, 18000, steel(0.45), uv=7, width=0.0016)))
    out.append(("pauldron", S.spikes("bear_teeth", teeth(Loc(be, L.p((0, 0.035, -0.008)), L.R, 0.66), BRASS * 0.7, BRASS * 1.3), mat("plate"), seg=5, steps=2)))
    out.append(("pauldron", S.eyes("bear_eyes", [(L.p((s_ * 0.05, -0.108, 0.028)), 0.0075, RUNE_L) for s_ in (-1, 1)], mat("glow"), 8)))
    it = []
    for y, l in ((-0.045, 0.07), (0.005, 0.1), (0.055, 0.07)):  # three forged thorns
        q = V(-0.225, y, 1.505)
        it.append(([tuple(q), tuple(q + V(-0.4, y * 2, 0.75) * l * 0.6), tuple(q + V(-0.2, y * 3, 1.25) * l)], [0.0165, 0.011, 0.0012], IRON, IRON_L * 1.3))
    out.append(("pauldron", S.spikes("thorns", it, mat("plate"), seg=6, steps=3)))
    # Forearms.
    va = forearm(0.3, 0.97, 0.061, 0.046, IRON, BRASS)
    for sx in (-1, 1):
        b, c = joints(sx)[4:]
        va.ell(b + V(sx * 0.004, 0.008, 0.0), (0.06, 0.062, 0.05), k=0.008, col=IRON)
        va.ell(b + V(sx * 0.05, 0.03, 0.0), (0.018, 0.034, 0.034), k=0.01, col=IRON_L)
        va.chain([tuple(lerp(b, c, q) + V(sx * (0.06 - 0.016 * q), -0.004, 0)) for q in (0.38, 0.6, 0.9)], [0.007, 0.006, 0.004], k=0.004, col=BRASS)
    out.append(("bracer", S.body("vambraces", va, mat("plate"), 0.0046, 14000, steel(0.5), uv=5, width=0.0016)))
    # Half a cape, thrown over the right shoulder.
    out.append(("cape", cape(MOSS, MOSS_D, MOSS_L, 0.5, lambda P: P[..., 0] - 0.1 - 0.16 * ss(1.0, 1.4, P[..., 2]), 0.98)))
    return out


def iron_leggings():
    out = []
    s = trousers(rgb("#2c2a24"), 0.002)
    s.disp(lambda P: np.sin(P[..., 2] * 92 + noise(P, 9, 1) * 10) * 0.004)
    out.append(("legs", S.body("padding", s, mat("cloth"), 0.0085, 9000, soil, uv=5)))
    pl, br, st = Sdf(), Sdf(), Sdf()
    for sx in (-1, 1):
        a, b, c = joints(sx)[:3]
        th = Sdf()
        th.chain([a + V(0, 0.01, 0.0), lerp(a, b, 0.3) + V(sx * 0.008, 0.006, 0), lerp(a, b, 0.7), b + V(0, -0.006, 0)], [0.088, 0.089, 0.077, 0.069], k=0.03)
        lo, hi = V(min(sx * 0.0, sx * 0.24), -0.15, 0.4), V(max(sx * 0.0, sx * 0.24), 0.15, 0.85)
        cx = a[0] + sx * 0.005
        side = lambda P, cx=cx: np.abs(angle(P, (cx, 0.0)) - sx * 0.35) / 1.75  # noqa: E731,B023
        for j in range(3):
            z0, z1 = 0.79 - j * 0.066, 0.79 - j * 0.066 - 0.084
            w = lambda P, z0=z0, z1=z1, side=side: np.maximum((side(P) - 1) * 0.1, np.maximum(P[..., 2] - z0, z1 - P[..., 2] + 0.012 * np.clip(side(P), 0, 1.2) ** 2))  # noqa: E731
            shell(pl, th, 0.0042, w, lo, hi, IRON * (1.05 - 0.05 * j), off=0.007 - 0.002 * j)
            shell(br, th, 0.0056, lambda P, w=w: np.maximum(np.abs(w(P) + 0.004) - 0.004, w(P)), lo, hi, IRON_L if j < 2 else BRASS, off=0.0075 - 0.002 * j)
        k = b + V(0, -0.014, 0.0)
        pl.ell(k, (0.072, 0.075, 0.062), k=0.006, col=IRON)
        pl.cone(k + V(0, -0.066, 0.034), k + V(0, -0.072, -0.034), 0.012, 0.01, k=0.02, col=IRON_L)
        pl.ell(k + V(sx * 0.073, 0.02, 0.0), (0.012, 0.042, 0.044), k=0.008, col=IRON)
        for z in (0.038, -0.038):
            br.ell(k + V(0, 0, z), (0.0625, 0.0645, 0.0065), k=0.003, col=BRASS)
        br.ell(k + V(sx * 0.085, 0.018, 0.0), (0.006, 0.013, 0.013), k=0.002, col=BRASS)
        st.ell(b + V(0, 0.012, 0.0), (0.068, 0.07, 0.013), k=0.003, col=LE)
        st.ell(lerp(a, b, 0.56) + V(sx * 0.004, 0.006, 0), (0.085, 0.086, 0.012), k=0.003, col=LE)
    pl.disp(lambda P: (noise(P, 26, 4) - 0.5) * 0.0016)
    out += [("legs", S.body("cuisses", pl, mat("plate"), 0.0046, 20000, steel(0.5), uv=5, width=0.0016)), ("legs", S.body("cuisse_rims", br, mat("plate"), 0.0038, 14000, steel(0.35), uv=6, width=0.004)),
            ("legs", S.body("leg_straps", st, mat("leather"), 0.0055, 5000, soil, uv=5))]
    return out


def iron_boots():
    s, pl, br = Sdf(), Sdf(), Sdf()
    for sx in (-1, 1):
        s.chain([shin(sx, 0.13), shin(sx, 0.36), shin(sx, 0.65), shin(sx, 0.97)], [0.071, 0.07, 0.055, 0.047], k=0.015, col=LE_D * 1.2)
        g = shoe(s, sx, LE_D * 1.2, LE_D)
        # Greave: front and sides, with a ridge and a point towards the knee.
        c = Sdf().chain([shin(sx, 0.02), shin(sx, 0.36), shin(sx, 0.65), shin(sx, 0.95)], [0.072, 0.074, 0.06, 0.052], k=0.015)
        cx = shin(sx, 0.4)
        an = lambda P, cx=cx: np.abs(angle(P, (cx[0], cx[1] + 0.006)))  # noqa: E731
        w = lambda P, an=an: np.maximum((an(P) - 2.1) * 0.06, np.maximum(P[..., 2] - 0.475 + 0.035 * np.clip(an(P), 0, 1.6), 0.105 + 0.02 * np.cos(an(P)) - P[..., 2]))  # noqa: E731
        lo, hi = V(cx[0] - 0.12, -0.15, 0.08), V(cx[0] + 0.12, 0.15, 0.52)
        shell(pl, c, 0.0048, w, lo, hi, IRON, off=0.005)
        shell(br, c, 0.0066, lambda P, w=w: np.maximum(np.abs(w(P) + 0.005) - 0.005, w(P)), lo, hi, BRASS, off=0.005)
        shell(br, c, 0.009, lambda P, an=an, w=w: np.maximum((an(P) - 0.085) * 0.06, w(P)), lo, hi, BRASS * 0.95, off=0.005)
        for q in (0.3, 0.52, 0.74):
            s.ell(shin(sx, q) + V(0, 0.004, 0), (0.079 - 0.02 * q, 0.08 - 0.02 * q, 0.01), k=0.003, col=LE_L)
        # Sabaton: lames over the instep down to the toe.
        f = Sdf()
        shoe(f, sx, IRON, IRON)
        for j, (y0, r) in enumerate(((-0.02, 0.0082), (-0.05, 0.0072), (-0.08, 0.0062), (-0.11, 0.0052), (-0.138, 0.0044))):
            yy = g[1] + y0
            win = lambda P, yy=yy, j=j: np.maximum(np.abs(P[..., 1] - yy + 0.35 * np.abs(P[..., 0] - g[0]) - (0.0 if j < 4 else -0.03)) - (0.0215 if j < 4 else 0.05), 0.02 - P[..., 2])  # noqa: E731,B023
            shell(pl, f, 0.0042, win, g + V(-0.1, -0.24, 0), g + V(0.1, 0.1, 0.15), IRON * (1.06 if j % 2 else 0.95), off=r)
        br.ell(g + V(0, -0.026, 0.126), (0.016, 0.012, 0.016), k=0.003, col=BRASS)
    floor_cut(s)
    pl.disp(lambda P: (noise(P, 26, 4) - 0.5) * 0.0014)
    return [("boots", S.body("boots", s, mat("leather"), 0.0064, 13000, muddy, uv=4)), ("boots", S.body("greaves", pl, mat("plate"), 0.0044, 18000, lambda P, N, c: muddy(P, N, steel(0.5)(P, N, c)) * 1.15, uv=5, width=0.0016)),
            ("boots", S.body("greave_rims", br, mat("plate"), 0.0038, 10000, steel(0.35), uv=6, width=0.004))]


# ------------------------------------------------------------------ Forest Hunter

WOLF = [GREY, GREY * 0.68, GREY * 1.3, rgb("#4a4138"), rgb("#857a6c")]


def hunter_hood():
    out = []
    rng = np.random.default_rng(8)
    # A dark green cowl, close round the face.
    hd = skull(0.02, MOSS_D)
    hd.ell(h + V(0, -0.004, -0.04), (0.098, 0.108, 0.104), k=0.05, col=MOSS_D)
    hd.chain([tuple(h + V(0, 0.03, -0.1)), (0, 0.02, 1.5), (0, 0.02, 1.43)], [0.104, 0.14, 0.178], k=0.04, col=MOSS_D)
    inner = skull(0.011, MOSS_D)
    inner.ell(h + V(0, -0.004, -0.04), (0.085, 0.112, 0.1), k=0.05)
    inner.chain([tuple(h + V(0, 0.02, -0.1)), (0, 0.016, 1.5), (0, 0.018, 1.4)], [0.086, 0.117, 0.15], k=0.04)
    s = Sdf()
    s.ops += list(hd.ops)
    s.fn(inner.eval, (-0.2, -0.2, 1.35), (0.2, 0.2, 1.85), mode="-", k=0.003)
    s.ell(h + V(0, -0.13, -0.035), (0.071, 0.105, 0.105), k=0.015, mode="-")
    s.disp(lambda P: np.sin((P[..., 2] + np.abs(P[..., 0]) * 0.5) * 100 + noise(P, 9, 2) * 7) * 0.0028 * ss(h[2] - 0.04, h[2] - 0.12, P[..., 2]))
    s.clip(lambda P: 1.452 + 0.02 * np.cos(angle(P) * 2) + 0.01 * np.abs(np.sin(angle(P) * 7)) - P[..., 2], k=0.004)
    out.append(("hood", S.body("cowl", s, mat("cloth"), 0.0058, 14000, dyed(MOSS_L * 0.8, 7, 0.5), uv=5)))
    # The wolf: upper jaw over the brow, ears up, the pelt running down the neck.
    p = Sdf()
    L = Loc(p, h + V(0, -0.022, 0.126), rot(x=20), 0.92)
    L.ell((0, 0.02, -0.01), (0.112, 0.125, 0.072), k=0.04, col=GREY)
    L.cone((0, -0.06, 0.0), (0, -0.215, -0.014), 0.058, 0.031, k=0.03, col=GREY)
    L.cone((0.018, -0.085, 0.043), (0.072, -0.02, 0.056), 0.018, 0.022, k=0.015, col=GREY * 0.6, sym=True)
    L.ell((0, -0.244, 0.0), (0.02, 0.016, 0.0155), k=0.007, col=rgb("#14100e"))
    L.ell((0.05, -0.094, 0.022), (0.022, 0.02, 0.0085), rot(y=-14), k=0.007, mode="-", sym=True)
    L.cone((0.064, 0.035, 0.04), (0.104, 0.05, 0.168), 0.042, 0.007, k=0.02, col=GREY * 0.7, sym=True, squash=((0, 1, 0), 0.5))
    L.cone((0.068, 0.004, 0.055), (0.101, 0.026, 0.148), 0.024, 0.003, k=0.006, sym=True, mode="-")
    p.ell(h + V(0, 0.07, 0.045), (0.108, 0.085, 0.098), k=0.05, col=GREY)
    p.chain([tuple(h + V(0, 0.092, 0.02)), tuple(h + V(0, 0.105, -0.09)), (0, 0.11, 1.5)], [0.088, 0.085, 0.1], k=0.05, col=GREY, squash=((0, 1, 0), 0.6))
    sk = skull(0.016, GREY)
    sk.ell(h + V(0, -0.05, -0.04), (0.085, 0.14, 0.1), k=0.03)
    p.fn(sk.eval, h - 0.2, h + 0.2, mode="-", k=0.004)

    def shade(P, N, c):
        q = P - h
        c = mix(c, rgb("#93887a"), ss(0.02, 0.05, np.abs(q[:, 0])) * ss(-0.1, -0.16, q[:, 1]) * 0.6)
        c = mix(c, rgb("#1a1512"), ss(0.014, 0.004, np.abs(np.abs(q[:, 0]) - 0.046)) * ss(0.014, 0.004, np.abs(q[:, 2] - 0.172)) * 0.8)
        return c * (0.7 + 0.6 * fbm(P * V(2, 1, 2), 45, 3))[:, None]
    ob = S.body("wolf", p, mat("fur"), 0.0046, 14000, shade, uv=6, width=0.006)
    out.append(("head", ob))

    def flow(P, N):
        q = P - h
        return np.stack([q[:, 0] * 4, q[:, 1] * 0 + 0.9, -0.15 - 2.2 * ss(0.02, 0.1, q[:, 1])], 1)

    def region(P, N):
        q = P - h
        ln = 0.016 + 0.05 * ss(-0.1, 0.06, q[:, 1])
        ear = (q[:, 2] > 0.19) & (np.abs(q[:, 0]) > 0.045)
        ok = (q[:, 1] > -0.19) & (N[:, 2] > -0.75) & ~((q[:, 1] < -0.15) & (np.abs(q[:, 0]) < 0.03)) & ~((q[:, 1] < -0.07) & (np.abs(np.abs(q[:, 0]) - 0.046) < 0.022) & (q[:, 2] < 0.19) & (q[:, 2] > 0.15))
        return np.where(ok, np.where(ear, 0.017, ln), 0), np.where(ok, 0.007 + 0.011 * ss(-0.1, 0.06, q[:, 1]), 0)
    out.append(("head", S.fur("wolf_fur", ob, p, mat("fur"), flow, region, rng, tries=26000, split=2, stations=5, lift=0.16, spacing=0.55, tip=1.5, root=0.55, pal=WOLF)))
    tt = []
    for sx in (-1, 1):
        for x, y, l in ((0.026, -0.205, 0.045), (0.035, -0.17, 0.022), (0.041, -0.14, 0.02), (0.046, -0.11, 0.018)):
            tt.append(([L.p((sx * x, y, -0.034)), L.p((sx * x, y - 0.004, -0.034 - l * 0.5)), L.p((sx * x, y + 0.003, -0.034 - l))], [0.0075, 0.0052, 0.0006], BONE_D, BONE))
    out.append(("head", S.spikes("wolf_teeth", tt, mat("bone"), seg=5, steps=2)))
    out.append(("head", S.eyes("wolf_eyes", [(L.p((sx * 0.05, -0.09, 0.02)), 0.0115, rgb("#8a6a1e")) for sx in (-1, 1)], mat("wet"), 8)))
    return out


def scaled(s, w, d, amp, R_, c=(0, 0.01), seed=1, window=None):
    s.disp(lambda P: -amp * scales(angle(P, c) * R_, P[..., 2], w, d, seed)[0] * (1 if window is None else window(P)))

    def paint(P, N, col):
        ht, i, e = scales(angle(P, c) * R_, P[:, 2], w, d, seed)
        k = 1 if window is None else window(P)
        tone = np.array([LE, LE * 0.75, LE_L * 0.85, MOSS * 0.85, MOSS_D * 1.1])[np.minimum((i * 5).astype(int), 4)]
        c_ = mix(col, tone, k * 0.9)
        c_ = c_ * (0.35 + 0.75 * np.clip(ht, 0, 1) ** 0.6)[:, None] if window is None else c_
        c_ = mix(c_, c_ * 1.7, np.clip(e, 0, 1) * (ht > 0.5) * 0.5)
        return grime(P, c_, 0.4, 3)
    return paint


def hunter_tunic():
    out = []
    rng = np.random.default_rng(5)
    # Green wool under the leather.
    un = skirted(0.0, MOSS_D, 0.68, 0.2)
    un.disp(folds(8, 0.008, 0.98, 0.72, 5))
    un.clip(rag(0.69, 0.02, 6, 4))
    un.clip(lambda P: 0.012 + np.clip(0.9 - P[..., 2], 0, 0.3) * 0.1 - np.abs(P[..., 0]) - np.clip(P[..., 2] - 0.9, 0, 1) * 4)
    neck_hole(un)
    out.append(("trunk", S.body("shirt", un, mat("cloth"), 0.0078, 13000, dyed(MOSS, 6, 0.6), uv=5)))
    out.append(("sleeve", S.body("sleeves", sleeves(MOSS_D * 1.15), mat("cloth"), 0.007, 11000, dyed(MOSS, 6, 0.6), uv=5)))
    le = skirted(0.0085, LE, 0.77, 0.21)
    paint = scaled(le, 0.052, 0.046, 0.0105, 0.175)
    le.clip(lambda P: 0.775 + 0.022 * np.abs(np.sin(angle(P, (0, 0.01)) * 0.175 / 0.052 * math.pi)) - P[..., 2], k=0.002)
    le.clip(lambda P: 0.014 + np.clip(0.95 - P[..., 2], 0, 0.3) * 0.22 - np.abs(P[..., 0]) - np.clip(P[..., 2] - 0.95, 0, 1) * 4 - (P[..., 1] > 0) * 1)
    neck_hole(le, (0.092, 0.125, 0.115))
    out.append(("trunk", S.body("scales", le, mat("leather"), 0.0052, 34000, paint, uv=5)))
    # Straps: belt, quiver strap, pouches, hunting knife.
    t = skirted(0.0165, LE, 0.77, 0.216, inner=False)
    s, me = Sdf(), Sdf()
    band(s, t, (0, 0, 1), 1.03, 0.026, 0.012, (-0.3, -0.3, 0.97), (0.3, 0.3, 1.09), LE_D * 1.5)
    band(s, t, (0.08, 0, 1), 0.962, 0.014, 0.011, (-0.3, -0.3, 0.88), (0.3, 0.3, 1.04), LE_L * 0.8)
    band(s, t, (-0.72, 0, 0.7), 0.878, 0.021, 0.013, (-0.3, -0.3, 0.85), (0.3, 0.3, 1.6), LE_D * 1.5)
    for o in (0.016, -0.016):
        band(s, t, (-0.72, 0, 0.7), 0.878 + o, 0.003, 0.0155, (-0.3, -0.3, 0.85), (0.3, 0.3, 1.6), LE_L, k=0.002)
    buckle(me, on_front(t, 0, 1.03, 0.014), 0.034, rgb("#8d8066"))
    pouch(s, me, (0.15, -0.105, 0.94), (0.042, 0.028, 0.05), 52, LE_L)
    pouch(s, me, (-0.13, -0.13, 0.95), (0.03, 0.022, 0.036), -44, LE)
    s.chain([(-0.21, -0.05, 1.0), (-0.228, -0.045, 0.9), (-0.236, -0.035, 0.78)], [0.026, 0.025, 0.011], k=0.006, col=LE_D * 1.7, squash=((1, 0, 0), 0.42))
    s.chain([(-0.206, -0.052, 1.02), (-0.2, -0.056, 1.1)], [0.0125, 0.0135], k=0.004, col=BONE * 0.8)
    out += [("trunk", S.body("straps", s, mat("leather"), 0.0056, 18000, soil, uv=5, width=0.0016)), ("trunk", S.body("buckles", me, mat("plate"), 0.0036, 3500, steel(0.4), uv=6))]
    # Teeth on a cord.
    cord, tt = Sdf(), []
    xs = np.linspace(-0.105, 0.105, 11)
    pts = [on_front(t, x, 1.405 - 0.085 * (1 - (x / 0.105) ** 2), 0.011) for x in xs]
    cord.chain([tuple(p) for p in pts], [0.0042] * 11, k=0.002, col=LE_D)
    for i, p in enumerate(pts[1:-1]):
        l = 0.056 - 0.0065 * abs(i - 4)
        tt.append(([tuple(p), tuple(p + V(0, -0.012, -l * 0.5)), tuple(p + V(0, -0.003, -l))], [0.0078, 0.006, 0.0006], BONE_D, BONE))
        cord.ell(p, 0.0075, k=0.002, col=LE_L)
    out += [("trunk", S.body("cord", cord, mat("leather"), 0.003, 3000, None, uv=6)), ("trunk", S.spikes("teeth", tt, mat("bone"), seg=6, steps=3))]
    # Bracers of two leather leaves, and one armoured shoulder.
    br = forearm(0.27, 0.97, 0.058, 0.043, LE, LE_L)
    for sx in (-1, 1):
        b, c = joints(sx)[4:]
        n = nrm(c - b)
        for q in (0.4, 0.55, 0.7, 0.85):
            r = lerp(0.06, 0.047, q)
            br.ell(lerp(b, c, q), (r + 0.001, r + 0.001, 0.0048), frame(n + V(0, 0.35 * (1 if int(q * 100) % 2 else -1), 0)), k=0.002, col=FIBRE)
    out.append(("bracer", S.body("bracers", br, mat("leather"), 0.005, 13000, soil, uv=5, width=0.0016)))
    pa = Sdf()
    for i in range(4):
        pauldron_lame(pa, -1, i, 0.1, 0.034, LE_L, [LE, MOSS * 0.8, LE * 0.8, MOSS_D * 1.2][i])
    out.append(("pauldron", S.body("shoulder", pa, mat("leather"), 0.0046, 13000, soil, uv=5, width=0.0016)))
    # The rest of the wolf: over the left shoulder and down the back to the tail.
    m = Sdf()
    m.ell((0, 0.07, 1.452), (0.2, 0.105, 0.062), k=0.05, col=GREY)
    m.ell((0.185, 0.02, 1.448), (0.104, 0.108, 0.07), k=0.05, col=GREY)
    m.ell((-0.12, 0.05, 1.46), (0.075, 0.08, 0.05), k=0.05, col=GREY)
    m.chain([(0.1, 0.0, 1.5), (0.13, -0.085, 1.465), (0.125, -0.145, 1.36), (0.115, -0.165, 1.27)], [0.045, 0.045, 0.034, 0.016], k=0.04, col=GREY)
    m.chain([(0.0, 0.135, 1.42), (0.01, 0.165, 1.25), (0.0, 0.16, 1.05), (0.0, 0.175, 0.9)], [0.15, 0.135, 0.12, 0.07], k=0.04, col=GREY, squash=((0, 1, 0), 0.24))
    m.ell((0, -0.05, 1.54), (0.1, 0.14, 0.13), k=0.03, mode="-")
    inside = trunk(0.017, GREY)
    m.fn(inside.eval, (-0.3, -0.3, 0.85), (0.3, 0.3, 1.6), mode="-", k=0.004)

    def flow(P, N):
        return np.stack([P[:, 0] * 2.4, np.where(P[:, 1] > 0.02, 0.5, -0.35), P[:, 2] * 0 - 0.95], 1)
    for o in pelt("mantle", m, flow, lambda P, N: (np.where(P[:, 1] > 0.1, np.where(N[:, 1] > -0.2, 0.085, 0), 0.075), 0.026), rng, WOLF, 0.0095, 5000, spacing=0.62, split=3, tries=26000):
        out.append(("mantle", o))
    tl = Sdf()
    tl.chain([(0, 0.185, 0.97), (0.012, 0.215, 0.82), (0.02, 0.225, 0.66), (0.01, 0.215, 0.54)], [0.026, 0.042, 0.045, 0.012], k=0.02, col=GREY)
    for o in pelt("tail", tl, lambda P, N: np.stack([P[:, 0] * 0, P[:, 1] * 0 + 0.1, P[:, 2] * 0 - 1], 1), lambda P, N: (0.075, 0.021), rng, WOLF, 0.009, 1200, spacing=0.5, tries=6000):
        out.append(("tail", o))
    return out


def hunter_pants():
    out = []
    s = trousers(LE * 0.82, 0.001)
    s.disp(lambda P: np.sin(P[..., 2] * 80 + noise(P, 8, 1) * 10) * 0.0038 * (0.4 + ss(0.75, 0.5, P[..., 2])))
    out.append(("legs", S.body("hide_trousers", s, mat("leather"), 0.0075, 12000, dyed(LE_D, 6, 0.7), uv=4)))
    st, kn = Sdf(), Sdf()
    for sx in (-1, 1):
        a, b, c = joints(sx)[:3]
        ends = []
        for j in range(9):  # lacing down the outer seam
            p = S.hit(s, lerp(a, b, 0.2 + 0.075 * j), (sx, -0.25, 0)) + V(sx * 0.002, 0, 0)
            ends.append(p)
            st.cone(p + V(0, -0.016, 0.011), p + V(0, 0.016, -0.011), 0.0032, k=0.002, col=FIBRE)
            st.cone(p + V(0, 0.016, 0.011), p + V(0, -0.016, -0.011), 0.0032, k=0.002, col=FIBRE)
        for y in (-0.021, 0.021):
            st.chain([tuple(p + V(0, y, 0)) for p in ends], [0.006] * 9, k=0.002, col=LE_L * 0.8)
        k = b + V(0, -0.012, 0)
        w = lambda P, k=k: ss(1.5, 1.1, np.abs(angle(P, (k[0], k[1]))))  # noqa: E731
        kn.chain([k + V(0, 0.004, 0.075), k, k + V(0, 0.01, -0.05)], [0.068, 0.068, 0.055], k=0.01, col=LE, squash=((0, 1, 0), 1.0))
        for z in (0.065, -0.035):
            st.ell(k + V(0, 0.01, z), (0.072 - 0.006 * (z < 0), 0.072 - 0.006 * (z < 0), 0.0085), k=0.002, col=LE_D * 1.5)
    kn.disp(lambda P: -0.008 * scales(np.arctan2(np.abs(P[..., 0]) - 0.105, -(P[..., 1] + 0.008)) * 0.066, P[..., 2], 0.05, 0.04, 4)[0])
    kn.clip(lambda P: P[..., 1] - 0.0, k=0.003)

    def scale_paint(P, N, col):
        ht, i, e = scales(np.arctan2(np.abs(P[:, 0]) - 0.105, -(P[:, 1] + 0.008)) * 0.066, P[:, 2], 0.05, 0.04, 4)
        tone = np.array([LE, LE_L * 0.85, MOSS * 0.85, MOSS_D * 1.1])[np.minimum((i * 4).astype(int), 3)]
        return grime(P, tone * (0.4 + 0.75 * np.clip(ht, 0, 1))[:, None], 0.4, 3)
    out += [("legs", S.body("knees", kn, mat("leather"), 0.0048, 9000, scale_paint, uv=5)), ("legs", S.body("lacing", st, mat("leather"), 0.004, 9000, soil, uv=6))]
    return out


def hunter_boots():
    out = []
    rng = np.random.default_rng(3)
    s, w, f = Sdf(), Sdf(), Sdf()
    for sx in (-1, 1):
        s.chain([shin(sx, 0.17), shin(sx, 0.36), shin(sx, 0.65), shin(sx, 0.97)], [0.07, 0.07, 0.056, 0.049], k=0.015, col=LE)
        g = shoe(s, sx, LE, LE_D)
        s.chain([tuple(g + V(0, -0.168, 0.02)), tuple(g + V(sx * 0.01, -0.15, 0.06)), tuple(g + V(sx * 0.008, -0.1, 0.092))], [0.012, 0.012, 0.009], k=0.006, col=LE_L * 0.8)  # toe seam
        for i, q in enumerate((0.36, 0.47, 0.58, 0.69, 0.8, 0.91)):  # wrapped crosswise
            r = lerp(0.0745, 0.054, (q - 0.3) / 0.65)
            w.ell(shin(sx, q), (r, r, 0.0085), rot(x=16 * (1 if i % 2 else -1), y=9 * (1 if i % 2 else -1)), k=0.002, col=LE_D * 1.7)
        w.chain([tuple(g + V(-0.052, 0.0, 0.03)), tuple(g + V(0, -0.03, 0.128)), tuple(g + V(0.052, 0.0, 0.03))], [0.009, 0.011, 0.009], k=0.003, col=LE_D * 1.7)
        f.ell(shin(sx, 0.2), (0.078, 0.079, 0.04), k=0.01, col=GREY)
    s.disp(lambda P: np.sin(P[..., 2] * 130 + noise(P, 14, 2) * 9) * 0.002 * ss(0.1, 0.16, P[..., 2]))
    floor_cut(s)
    out += [("boots", S.body("boots", s, mat("leather"), 0.0062, 15000, muddy, uv=4)), ("boots", S.body("wraps", w, mat("leather"), 0.0048, 9000, muddy, uv=5))]
    for o in pelt("cuff", f, lambda P, N: np.stack([N[:, 0] * 0.3, N[:, 1] * 0.3, P[:, 2] * 0 - 1], 1), lambda P, N: (0.06, 0.02), rng, WOLF, 0.008, 1600, spacing=0.5, tries=9000):
        out.append(("boots", o))
    return out


# ------------------------------------------------------------------ Forest Druid

def druid_hood():
    out = []
    o = skull(0.031, MOSS)
    o.ell(h + V(0, -0.03, 0.02), (0.108, 0.118, 0.118), k=0.05, col=MOSS)
    o.cone(h + V(0, 0.09, 0.09), h + V(0, 0.185, 0.035), 0.066, 0.016, k=0.06, col=MOSS)
    o.chain([tuple(h + V(0, 0.03, -0.07)), (0, 0.03, 1.52), (0, 0.022, 1.44)], [0.114, 0.146, 0.192], k=0.05, col=MOSS)
    s = Sdf()
    s.ops += list(o.ops)
    i = skull(0.015, MOSS)
    i.ell(h + V(0, -0.05, 0.016), (0.094, 0.13, 0.072), k=0.03)
    i.chain([tuple(h + V(0, 0.02, -0.07)), (0, 0.016, 1.52), (0, 0.018, 1.4)], [0.092, 0.12, 0.16], k=0.04)
    s.fn(i.eval, (-0.22, -0.25, 1.35), (0.22, 0.25, 1.9), mode="-", k=0.003)

    def face(P):  # a pointed arch
        q = P - h
        x, z = np.abs(q[..., 0]), q[..., 2]
        wide = 0.079 * np.sqrt(np.clip(1 - np.clip(z / 0.078, 0, 1) ** 2.4, 0, 1)) - 0.03 * ss(-0.05, -0.2, z) - 0.05 * ss(0.077, 0.095, z)
        return np.maximum(x - wide, q[..., 1] + 0.0)
    s.fn(face, h + V(-0.1, -0.25, -0.3), h + V(0.1, 0.0, 0.11), mode="-", k=0.004)
    s.disp(lambda P: np.sin((P[..., 1] - P[..., 2] * 0.6) * 85 + noise(P, 8, 2) * 7) * 0.003)
    hem = lambda P: 1.455 + 0.025 * np.cos(angle(P) * 2) + 0.016 * np.abs(np.sin(angle(P) * 5))  # noqa: E731
    s.clip(lambda P: hem(P) - P[..., 2], k=0.004)
    out.append(("hood", S.body("hood", s, mat("cloth"), 0.0058, 18000, dyed(MOSS_D, 6, 0.75), uv=5)))
    tr = Sdf()
    lo, hi = h + V(-0.14, -0.2, -0.25), h + V(0.14, 0.02, 0.2)
    shell(tr, o, 0.0062, lambda P: np.maximum(np.maximum(np.abs(face(P) - 0.0085) - 0.0085, P[..., 1] - h[1] - 0.02), np.maximum(hem(P) - P[..., 2], P[..., 2] - h[2] - 0.112)), lo, hi, SILK)
    tr.disp(lambda P: -0.0012 * np.abs(np.sin((P[..., 2] + P[..., 0] * 0.6) * 210)))
    out.append(("hood", S.body("hood_trim", tr, mat("cloth"), 0.0042, 6000, dyed(FIBRE, 12, 0.45), uv=7)))
    # A circlet of root, antlers and leaves grow from it.
    ci, it, lv = Sdf(), [], []
    ring = []
    for a in np.linspace(-115, 115, 17):
        r = math.radians(a)
        ring.append(S.hit(o, h + V(0, 0, 0.085 - 0.00012 * abs(a)), (math.sin(r), -math.cos(r), 0)))
    ci.chain([tuple(p + V(0, 0, 0.004 * math.sin(j * 1.9))) for j, p in enumerate(ring)], [0.0095] * 17, k=0.004, col=ROOT)
    ci.chain([tuple(p + nrm(p - h) * 0.004 + V(0, 0, 0.011 * math.cos(j * 1.55))) for j, p in enumerate(ring)], [0.0058] * 17, k=0.004, col=BARK_L)
    ci.disp(lambda P: (fbm(P, 60, 3) - 0.5) * 0.004)
    out.append(("head", S.body("circlet", ci, mat("bark"), 0.003, 8000, dyed(MOSS_L, 30, 0.5), uv=6)))
    for sx in (-1, 1):
        root = S.hit(o, h + V(0, 0.0, 0.09), (sx, -0.25, 0.3))
        it += branch(root - V(sx * 0.008, 0, 0), (sx * 0.85, 0.1, 0.75), 0.26, 0.0155, 4, 11, BARK * 0.9, BONE, spread=0.6)
    out.append(("head", S.spikes("antlers", it, mat("bone"), seg=8, steps=4)))
    g = np.random.default_rng(6)
    for j in (1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15):
        p = ring[j]
        n = nrm((p - h) * V(1, 1, 0))
        sd = V(-n[1], n[0], 0) * np.sign(j - 8)
        c0, c1 = (A.LEAF_D, A.LEAF * 0.8) if j % 3 else (rgb("#5a3a1a"), rgb("#9a6a2c"))
        lv.append(leaf(p + n * 0.006, n * 0.45 + sd * 0.7 + V(0, 0, g.uniform(0.2, 0.9)), n + V(0, 0, 0.2), g.uniform(0.042, 0.06), g.uniform(0.011, 0.015), c0, c1, n * 0.012))
    out.append(("head", lenses("hood_leaves", lv)))
    q = ring[8]
    out.append(("head", crystal("brow_gem", [(q + V(0, -0.004, -0.016), (0, -0.35, 1), 0.04, 0.0085, RUNE, RUNE_L)])))
    return out


def mushroom(s, p, n, r, col):
    p, n = V(*p), nrm(V(*n))
    s.cone(p, p + n * r * 1.4, r * 0.3, r * 0.24, k=0.003, col=SILK)
    M = frame(n)
    s.ell(p + n * r * 1.4, (r, r, r * 0.55), M, k=0.002, col=col)
    s.ell(p + n * r * 1.0, (r * 0.8, r * 0.8, r * 0.4), M, k=0.002, mode="-")
    s.cone(p, p + n * r * 1.2, r * 0.26, r * 0.22, k=0.002, col=SILK)


def druid_robe():
    out = []
    # Inner robe of brown fibre, then the green one, open in front.
    slit = lambda z0, a, b: (lambda P: a + np.clip(z0 - P[..., 2], 0, 0.7) * b - np.abs(P[..., 0]) - np.clip(P[..., 2] - z0, 0, 1) * 4)  # noqa: E731
    i = skirted(0.002, BARK, 0.4, 0.235)
    i.disp(folds(11, 0.012, 0.98, 0.6, 5))
    i.disp(lambda P: np.sin(P[..., 2] * 60 + noise(P, 7, 3) * 9) * 0.0016)
    i.clip(rag(0.42, 0.03, 7, 4))
    i.clip(slit(0.82, 0.008, 0.12))
    neck_hole(i)
    out.append(("robe", S.body("inner_robe", i, mat("cloth"), 0.0082, 18000, dyed(rgb("#2e231a"), 6, 0.7), uv=5)))
    o = skirted(0.012, MOSS, 0.3, 0.268)
    o2 = skirted(0.012, MOSS, 0.3, 0.268, inner=False)
    o.disp(folds(9, 0.016, 0.98, 0.55, 2))
    o.clip(rag(0.315, 0.04, 6, 9))

    def front(P):  # > 0 where the robe is open
        z = P[..., 2]
        half = 0.028 + 0.1 * ss(1.1, 1.42, z) + np.clip(1.02 - z, 0, 0.8) * 0.2
        return np.where(P[..., 1] < 0.02, half - np.abs(P[..., 0]), -0.5)
    o.clip(front, k=0.003)
    o.clip(lambda P: np.where(P[..., 1] > 0, 0.006 + np.clip(0.75 - P[..., 2], 0, 0.7) * 0.12 - np.abs(P[..., 0]) - np.clip(P[..., 2] - 0.75, 0, 1) * 4, -0.5), k=0.003)
    neck_hole(o)

    def green(P, N, c):
        c = dyed(MOSS_D, 6, 0.75)(P, N, c)
        return mix(c, rgb("#2a2118"), ss(0.62, 0.32, P[:, 2] + (fbm(P, 8, 3) - 0.5) * 0.25) * 0.8)
    out.append(("robe", S.body("robe", o, mat("cloth"), 0.0078, 28000, green, uv=4.5)))
    tr = Sdf()
    fo = folds(9, 0.016, 0.98, 0.55, 2)
    d2 = Sdf().fn(lambda P: o2.eval(P) + fo(P), (-1, -1, 0), (1, 1, 2))
    shell(tr, d2, 0.0066, lambda P: np.maximum(np.maximum(np.abs(front(P) + 0.011) - 0.011, 0.35 - P[..., 2]), np.maximum(P[..., 1] - 0.0, P[..., 2] - 1.45)), (-0.3, -0.32, 0.3), (0.3, 0.05, 1.5), SILK)

    def stitched(P, N, c):  # spider silk with a running vine
        u = np.abs(P[:, 0]) - 0.028 - 0.1 * ss(1.1, 1.42, P[:, 2]) - np.clip(1.02 - P[:, 2], 0, 0.8) * 0.2 - 0.011
        v = ss(0.0032, 0.0012, np.abs(u - 0.005 * np.sin(P[:, 2] * 150)))
        return dyed(FIBRE, 12, 0.45)(P, N, mix(c, MOSS_D, v * 0.85))
    out.append(("robe", S.body("robe_trim", tr, mat("cloth"), 0.0048, 12000, stitched, uv=7)))
    # Wide sleeves over bound forearms.
    sl = sleeves(MOSS, grow=0.004, bell=0.03)
    out.append(("sleeve", S.body("sleeves", sl, mat("cloth"), 0.0062, 16000, dyed(MOSS_D, 6, 0.75), uv=5)))
    w = Sdf()
    for sx in (-1, 1):
        b, c = joints(sx)[4:]
        lash(w, lerp(b, c, 0.3), lerp(b, c, 1.02), 0.048, FIBRE * 0.75, 0.017, 0.003, rb=0.038)
    out.append(("bracer", S.body("wraps", w, mat("cloth"), 0.0048, 8000, soil, uv=5)))
    cu = Sdf()
    for sx in (-1, 1):
        b, c = joints(sx)[4:]
        n, q = nrm(c - b), lerp(b, c, 0.79)
        M = frame(n)

        def ringf(P, q=q, M=M):
            v = (P - q) @ M
            return np.maximum(np.abs(np.sqrt(v[..., 0] ** 2 + v[..., 1] ** 2) - 0.0895) - 0.0052, np.abs(v[..., 2] + 0.006) - 0.011) * 0.8
        cu.fn(ringf, q - 0.11, q + 0.11, k=0.002, col=SILK)
        _ = M
    # Sash of silk and fibre, with vials and bundles.
    t = skirted(0.018, SILK, 0.3, 0.27, inner=False)
    sa, st = Sdf(), Sdf()
    band(sa, t, (0.05, 0, 1), 1.03, 0.042, 0.0125, (-0.3, -0.3, 0.95), (0.3, 0.3, 1.11), SILK * 0.8)
    sa.disp(lambda P: np.sin((P[..., 2] + np.sin(angle(P) * 2) * 0.01) * 240) * 0.0026 * (P[..., 2] > 0.96))
    for x, l in ((0.05, 0.36), (0.085, 0.27)):
        sa.chain([(x, -0.168, 1.02), (x + 0.012, -0.196, 0.9), (x + 0.02, -0.215, 1.02 - l)], [0.026, 0.026, 0.03], k=0.006, col=SILK * 0.8, squash=((0, 1, 0), 0.22))
    sa.ell((0.055, -0.182, 1.02), (0.026, 0.016, 0.03), k=0.01, col=SILK * 0.8)
    out.append(("trunk", S.body("sash", sa, mat("cloth"), 0.0052, 13000, dyed(FIBRE, 9, 0.55), uv=6)))
    band(st, t, (0.02, 0, 1), 1.015, 0.011, 0.019, (-0.3, -0.3, 0.95), (0.3, 0.3, 1.1), LE)
    vials, caps = [], Sdf()
    for k, (an, col) in enumerate(((-38, RUNE_L), (-52, rgb("#8fbf3a")), (-66, rgb("#b0652a")))):
        r = math.radians(an)
        p = S.hit(t, (0, 0.01, 0.955), (math.sin(r), -math.cos(r), 0)) + V(math.sin(r), -math.cos(r), 0) * 0.018
        st.cone(p + V(0, 0, 0.055), p + V(0, 0, 0.03), 0.0055, k=0.002, col=LE_D)
        vials += [(p - V(0, 0, 0.014), 0.0155, col * 0.75), (p - V(0, 0, -0.004), 0.012, col * 0.9)]
        caps.cone(p + V(0, 0, 0.012), p + V(0, 0, 0.03), 0.0085, 0.0075, k=0.002, col=BARK_L)
    out.append(("trunk", S.eyes("vials", vials, mat("glow"), 8)))
    pm = Sdf()
    pouch(st, pm, (0.165, -0.09, 0.95), (0.04, 0.028, 0.048), 62, LE)
    out += [("trunk", S.body("sash_cord", st, mat("leather"), 0.005, 8000, soil, uv=5)), ("trunk", S.body("corks", caps, mat("wood"), 0.003, 1200, None, uv=6)), ("bracer", S.body("cuffs", cu, mat("cloth"), 0.0046, 5000, dyed(FIBRE, 12, 0.45), uv=7)),
            ("trunk", S.body("pouch_pin", pm, mat("plate"), 0.0032, 300, None, uv=6))]
    # A heart of root on the breast.
    ro = Sdf()
    c = on_front(t, 0, 1.262, 0.006)
    for a0 in range(5):
        pts = []
        for q in np.linspace(0, 1, 9):
            a = a0 * 2 * math.pi / 5 + q * 2.4
            rr = lerp(0.028, 0.044, 0.5 + 0.5 * math.sin(q * 9 + a0))
            pts.append(tuple(on_front(t, math.sin(a) * rr, 1.262 + math.cos(a) * rr, 0.008 + 0.006 * math.sin(q * 11 + a0 * 2))))
        ro.chain(pts, [0.0065] * 9, k=0.003, col=ROOT)
    for x, z in ((0.1, 1.41), (0.15, 1.35), (0.135, 1.19), (0.06, 1.14)):
        for sx in (-1, 1):
            pts = [on_front(t, sx * lerp(0.035, x, q), lerp(1.262, z, q) + 0.012 * math.sin(q * 7 + x * 30), 0.006) for q in (0, 0.35, 0.7, 1.0)]
            ro.chain([tuple(p) for p in pts], [0.0078, 0.0064, 0.005, 0.0025], k=0.004, col=ROOT)
    ro.disp(lambda P: (fbm(P, 60, 3) - 0.5) * 0.004)
    out.append(("trunk", S.body("roots", ro, mat("bark"), 0.0036, 14000, dyed(MOSS_L, 24, 0.5), uv=6)))
    out.append(("trunk", crystal("heart_gem", [(c + V(0, 0.004, 0), (0, -1, 0.1), 0.026, 0.022, RUNE, RUNE_L)])))
    # Shoulders of bark with runes, moss and mushrooms; leaves under them.
    lv = []
    g = np.random.default_rng(12)
    for sx in (-1, 1):
        ba = Sdf()
        a = joints(sx)[3]
        n = 3
        for j in range(n):
            d = nrm(V(sx * 0.5, 0, -1))
            cc = a + V(sx * 0.008, 0.002, 0.004) + d * 0.044 * j
            r = 0.108 - 0.012 * j
            e = Sdf().ell(cc, (r, r * 1.06, r * 0.9))
            win = lambda P, cc=cc, d=d, j=j: np.maximum((P - cc) @ d - 0.018 - 0.03 * noise(P * V(0.2, 1, 0.2), 34, j) - 0.012 * np.cos(np.clip((P[..., 1] - cc[1]) * 12, -1.5, 1.5)), 0.108 - P[..., 0] * sx)  # noqa: E731,B023
            shell(ba, e, 0.0075, win, cc - 0.14, cc + 0.14, BARK if j % 2 else BARK * 1.25, k=0.004)
            for y in (-0.085, -0.05, -0.015, 0.02, 0.055, 0.088):
                p = S.hit(e, cc, nrm(d * 0.35 + V(sx * 0.75, y * 9, 0)))
                if j == n - 1:
                    lv.append(leaf(p - d * 0.01, d + V(sx * 0.1, y * 2.5, 0), nrm(p - cc), g.uniform(0.07, 0.095), g.uniform(0.017, 0.022), A.LEAF_D * g.uniform(0.7, 1.1), A.LEAF * g.uniform(0.35, 0.6), nrm(p - cc) * 0.012))
        ba.disp(lambda P: -0.008 * (np.abs(np.sin((P[..., 1] + noise(P, 12, 2) * 0.05) * 85)) ** 0.5 - 0.5) * 0.8)
        out.append(("pauldron", S.body("bark_shoulder", ba, mat("bark"), 0.0048, 18000, lambda P, N, c: mix(dyed(BARK * 0.5, 12, 0.6)(P, N, c), MOSS_L, ss(0.5, 0.66, fbm(P, 17, 4, 4)) * ss(0.1, 0.7, N[:, 2]) * 0.9), uv=5)))
        ru = Sdf()
        e = Sdf().ell(a + V(sx * 0.008, 0.002, 0.004), (0.106, 0.112, 0.0955))
        for k, y in enumerate((-0.8, -0.42, -0.04)):
            dr = nrm(V(sx * 0.85, y * 1.3, 0.42))
            p = S.hit(e, a, dr) + dr * 0.0085
            sp = nrm(np.cross(V(0, 0, 1), dr))
            upv = nrm(np.cross(dr, sp))
            gg = np.random.default_rng(20 + k)
            lines = [((0, -1), (0, 1))] + [((0, yy), (xx, yy + gg.choice([-0.5, 0.5]))) for yy, xx in zip((-0.5, 0.45), gg.choice([-0.75, 0.75], 2))]
            for (x0, y0), (x1, y1) in lines:
                f = lambda x_, y_: S.hit(e, a, p + (sp * x_ + upv * y_) * 0.021 - a) + dr * 0.0155  # noqa: E731,B023
                ru.cone(f(x0, y0), f(x1, y1), 0.0034, k=0.001, col=RUNE_L)
        out.append(("pauldron", S.body("shoulder_runes", ru, mat("glow"), 0.0022, 2400, None, uv=6, ao=0)))
        mu = Sdf()
        for dx, dy, dz, r in ((0.1, 0.35, 1.0, 0.02), (0.35, 0.6, 0.9, 0.0145), (-0.1, 0.7, 0.9, 0.0125)) if sx > 0 else ((0.25, 0.2, 1.0, 0.0165), (0.05, 0.5, 1.0, 0.0215)):
            dr = nrm(V(sx * dx, dy, dz))
            mushroom(mu, S.hit(e, a, dr), dr * 0.5 + V(0, 0, 0.8), r, rgb("#8a4a2a"))
        out.append(("pauldron", S.body("mushrooms", mu, mat("skin"), 0.0028, 5000, lambda P, N, c: c * (0.75 + 0.5 * noise(P, 120))[:, None], uv=6, width=0.003)))
    out.append(("pauldron", lenses("shoulder_leaves", lv)))
    return out


def druid_pants():
    s = trousers(rgb("#3a3024"), 0.0)
    s.disp(lambda P: np.sin(P[..., 2] * 92 + noise(P, 9, 1) * 10) * 0.004 * ss(0.5, 0.65, P[..., 2]))
    out = [("legs", S.body("trousers", s, mat("cloth"), 0.0085, 9000, soil, uv=5))]
    w, kn = Sdf(), Sdf()
    for sx in (-1, 1):
        a, b, c = joints(sx)[:3]
        lash(w, lerp(a, b, 0.6), b + V(0, -0.004, -0.02), 0.076, FIBRE * 0.7, 0.026, 0.004, rb=0.0665)
        for i in (0, 1):
            pts = [tuple(lerp(a, b, 0.45 + 0.075 * j) + V(math.cos(j * 1.0 + i * math.pi + sx) * 0.081, math.sin(j * 1.0 + i * math.pi + sx) * 0.081, 0)) for j in range(9)]
            kn.chain(pts, [0.0065 - 0.0004 * j for j in range(9)], k=0.004, col=ROOT)
    kn.disp(lambda P: (fbm(P, 60, 3) - 0.5) * 0.004)
    out += [("legs", S.body("leg_wraps", w, mat("cloth"), 0.0058, 11000, soil, uv=5)), ("legs", S.body("vines", kn, mat("bark"), 0.0042, 8000, dyed(MOSS_L, 24, 0.6), uv=6))]
    return out


def druid_boots():
    s, r, lv = Sdf(), Sdf(), []
    g0 = np.random.default_rng(2)
    for sx in (-1, 1):
        s.chain([shin(sx, 0.1), shin(sx, 0.36), shin(sx, 0.65), shin(sx, 0.97)], [0.067, 0.068, 0.056, 0.05], k=0.015, col=LE * 0.9)
        g = shoe(s, sx, LE * 0.9, BARK)
        s.chain([tuple(g + V(sx * 0.01, -0.15, 0.035)), tuple(g + V(sx * 0.012, -0.19, 0.045)), tuple(g + V(sx * 0.012, -0.205, 0.068))], [0.03, 0.017, 0.006], k=0.02, col=LE * 0.9)  # a turned-up toe
        for i in range(3):  # roots climb from the sole to the calf
            pts = []
            for j in range(11):
                q = 0.97 - 0.082 * j
                a = i * 2 * math.pi / 3 + j * 0.62 * sx
                rr = lerp(0.054, 0.074, j / 10) + 0.002
                pts.append(tuple(shin(sx, q) + V(math.cos(a) * rr, math.sin(a) * rr, 0)))
            e = V(pts[0][0] - g[0], pts[0][1] - g[1], 0)
            pts = [tuple(g + V(0, -0.03, 0) + e * 1.5 + V(0, 0, 0.012))] + pts
            r.chain(pts, [0.0105] + [0.0088 - 0.0005 * j for j in range(11)], k=0.006, col=ROOT)
            for j in (4, 7, 10, 11):
                p = V(*pts[j])
                n = nrm((p - shin(sx, 0.5)) * V(1, 1, 0))
                lv.append(leaf(p, n * 0.5 + V(-n[1], n[0], 0.7) * sx, n, g0.uniform(0.034, 0.05), g0.uniform(0.009, 0.013), A.LEAF_D * 0.9, A.LEAF * 0.75, n * 0.008))
        for x, y in ((-0.032, -0.09), (0.0, -0.1), (0.036, -0.09)):
            r.chain([tuple(g + V(x * 1.3, -0.17, 0.02)), tuple(g + V(x * 1.2, y - 0.03, 0.064 - abs(x) * 0.5)), tuple(g + V(x * 0.6, -0.04, 0.105))], [0.005, 0.0078, 0.0065], k=0.006, col=ROOT)
    for x in (s, r):
        x.disp(lambda P: (fbm(P, 45, 3) - 0.5) * 0.003)
        floor_cut(x)
    return [("boots", S.body("boots", s, mat("leather"), 0.0062, 14000, muddy, uv=4)), ("boots", S.body("boot_roots", r, mat("bark"), 0.0046, 14000, lambda P, N, c: muddy(P, N, dyed(MOSS_L, 24, 0.5)(P, N, c)), uv=5)), ("boots", lenses("boot_leaves", lv))]


SETS = {"iron_guardian": {"iron_helmet": iron_helmet, "iron_chestplate": iron_chestplate, "iron_leggings": iron_leggings, "iron_boots": iron_boots},
        "forest_hunter": {"hunter_hood": hunter_hood, "hunter_tunic": hunter_tunic, "hunter_pants": hunter_pants, "hunter_boots": hunter_boots},
        "forest_druid": {"druid_hood": druid_hood, "druid_robe": druid_robe, "druid_pants": druid_pants, "druid_boots": druid_boots}}


# ------------------------------------------------------------------ game models

def weights(kind, P):
    """Which bones carry a part of this kind."""
    x, z = P[:, 0], P[:, 2]
    one = np.ones(len(P))
    left = ss(-0.04, 0.04, x)
    if kind == "head":
        return {"head": one}
    if kind == "hood":  # head above, shoulders below
        hd, ch = ss(1.5, 1.6, z), 1 - ss(1.45, 1.52, z)
        hd = hd * (1 - ch)
        return {"head": hd, "chest": ch, "neck": np.clip(1 - hd - ch, 0, 1)}
    if kind == "pauldron":
        u, s = 0.5, 0.5
        return {"upper_arm.L": one * u * left, "upper_arm.R": one * u * (1 - left), "shoulder.L": one * s * left, "shoulder.R": one * s * (1 - left)}
    if kind == "robe":  # like a skirt, but below the knee it half follows the shin
        w = HS.weights("Torso", "", P)
        k = ss(0.56, 0.34, z) * 0.55
        for b in (".L", ".R"):
            w["shin" + b] = w["thigh" + b] * k
            w["thigh" + b] = w["thigh" + b] * (1 - k)
        return w
    if kind == "tail":
        return {"hips": one}
    piece, name = {"trunk": ("Torso", ""), "sleeve": ("Arms", "sleeves"), "bracer": ("Arms", "bracers"), "legs": ("Legs", ""), "boots": ("Boots", ""),
                   "cape": ("Cloak", "cloak"), "mantle": ("Cloak", "mantle")}[kind]
    return HS.weights(piece, name, P)


def bind(ob, parts):
    P, at, W = S.verts(ob), 0, {}
    for kind, n in parts:
        for b, w in weights(kind, P[at:at + n]).items():
            W.setdefault(b, np.zeros(len(P)))[at:at + n] = w
        at += n
    assert at == len(P)
    for b, w in W.items():
        g = ob.vertex_groups.new(name=b)
        for i in np.nonzero(w > 0.01)[0]:
            g.add([int(i)], float(w[i]), "REPLACE")


def game(name, made):
    solid, owner, locks, guests = [], [], [], []
    for piece, parts in made.items():
        for kind, p in parts:
            if "on" in p:  # only baked into the part it lies on
                guests.append(p)
            elif "stations" in p:
                locks.append((piece, kind, p))
            else:
                solid.append(p)
                owner.append((piece, kind))
    heavy = sum(G.tris(p) for p in solid)
    plain = [bpy.data.objects[p["plain"]] if "plain" in p else p for p in solid]
    want = G.budget(plain, TOTAL.get(name, TRIS)) * [SHARE.get(p.name.split(".")[0], 1.0) for p in solid]
    lows = [G.decimated(p, t) for p, t in zip(plain, want)]
    for p, q, lo, t in zip(solid, plain, lows, want):
        if G.tris(lo) > t * 1.1 + 4:
            print("ARMOR ! %s did not get lighter: %d of %d" % (p.name, G.tris(lo), t))
        if q is not p:
            bpy.data.objects.remove(q)
    lows = G.unwrap(lows, SIZE)
    glows = any(p.data.materials[0].name == "glow" for p in solid + guests)
    im = G.bake(name, [(lo, [hi] + [g for g in guests if g["on"] == hi.name]) for lo, hi in zip(lows, solid)], SIZE, REACH)
    if not glows:
        im.pop("glow")
    m = G.baked_material(name, im)
    pieces = {}
    for (piece, kind), lo in zip(owner, lows):
        lo.data.materials.clear()
        lo.data.materials.append(m)
        S.set_colour(lo.data, np.ones((len(lo.data.vertices), 3), np.float32))
        pieces.setdefault(piece, []).append((kind, lo))
    for piece, kind, p in locks:
        pieces[piece].append((kind, G.light_locks(p)))
    for p in solid + guests + [p for _, _, p in locks]:
        bpy.data.objects.remove(p)
    arm = H.make_armature()
    total = 0
    for piece, parts in pieces.items():
        counts = [(k, len(o.data.vertices)) for k, o in parts]
        ob = S.join(piece, [o for _, o in parts])
        bind(ob, counts)
        ob.parent = arm
        ob.modifiers.new("rig", "ARMATURE").object = arm
        total += G.tris(ob)
        print("ARMOR   %-16s %6d tris" % (piece, G.tris(ob)))
    print("ARMOR %s: %d -> %d tris" % (name, heavy, total), flush=True)
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + ".gltf"), export_format="GLTF_SEPARATE", export_texture_dir="textures", export_apply=False, export_yup=True,
                              export_vertex_color="MATERIAL", export_animations=False, export_skins=True, export_cameras=False, export_lights=False, export_extras=False)


VIEWS = [("front", -24, 6, None, (900, 1150)), ("back", 152, 8, None, (900, 1150)), ("close", -18, 4, (1.05, 0.4), (1000, 900))]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    folder = next((a[5:] for a in argv if a.startswith("look=")), None)
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), list(SETS))
    for name in only:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        made = {n: f() for n, f in SETS[name].items()}
        if folder:
            obs = [o for p in made.values() for _, o in p] + HS.head() + HS.hands()
            HS.look(obs, folder, [(name + "_" + v[0],) + v[1:] for v in VIEWS])
        else:
            game(name, made)


if __name__ == "__main__":
    main()

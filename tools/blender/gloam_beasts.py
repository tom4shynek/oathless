"""Animals of the Gloamfields (docs/gloam/GLOAM_PLAN.md), Blender, headless, in the style of creatures.py and plains_beasts.py:

  fallow_deer     thin, dark dun with faint grey spots, palmate antlers with a string of old twine
  black_hare      long and lean, coal-grey, one torn ear
  stray_sheep     not shorn for years: a huge matted fleece with twigs and moss, dark face, a rope end round the neck
  field_hog       farm pig gone wild: lop ears, bristles, tusks, pale saddle, mud
  black_goat      the witches' goat: long hair, ridged horns swept back, slit eyes
  gaunt_hound     farm dog gone wild: ribs, broken collar, wire coat
  black_shuck     the black dog of the lanes: shaggy, dim pale-green eyes, a trailing chain
  bramble_bull    black bull, brambles and a piece of a harrow caught on its horns
  fog_fox         rare: pale grey, its tail thins out into wisps of mist, a faint light in the eyes
  gallows_raven   big raven with a shaggy throat, stands and flies

Check pictures:       tools/blender/blend.sh tools/blender/gloam_beasts.py look=/dir [only=black_goat]
Game versions:        tools/blender/blend.sh tools/blender/gloam_beasts.py [only=black_goat]     -> assets/source_models/creatures/<id>.gltf
Rigs and clips only:  see gloam_beasts_rig.py
Sheets:               tools/blender/blend.sh tools/render/gloam_beasts_sheet.gd --out=/dir [--only=...] [--do=stand,poses]"""
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import creatures as C  # noqa: E402
import creatures_game as G  # noqa: E402
import plains_beasts as PB  # noqa: E402
import plains_monsters as PM  # noqa: E402
import gloam_beasts_rig as GR  # noqa: E402
import sculpt as S  # noqa: E402
from creatures import BONE0, BONE1, DARK, eye_mask, mat, mix  # noqa: E402
from elites import Skin, keep, recolour, relock, shade, warp  # noqa: E402
from plains_beasts import Frame, cells, pad, sleek, teeth, tresses  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, noise, nrm, rgb, rot, smoothstep as ss  # noqa: E402

C.MATS["mist"] = ("none", 0.95, 0.0, 0.0, True)  # see-through towards the tips
C.MATS["rust"] = ("metal", 0.78, 0.45, 0.0, False)
C.MATS["rope"] = ("cloth", 0.95, 0.0, 0.0, False)
X = V(1, 0, 0)
ASH = rgb("#8f918c")
BUILD = False  # True while the game version is made
RUST0, RUST1 = rgb("#241d1a"), rgb("#5a4a40")
ROPE0, ROPE1 = rgb("#4a4338"), rgb("#7d7361")


# ------------------------------------------------------------------ parts for all

def hoofed(s, c, fore, hind, size, fz, col, hf):
    """Four legs with cloven feet that stand exactly on the joints of the rig. fore / hind: radii at top, elbow (stifle), knee (hock), cannon, fetlock; fz: height of the fetlock."""
    for part, r in (("fore", fore), ("hind", hind)):
        back = part == "hind"
        for sx, (a, b, kn, ft) in GR.legs(c, part):
            a, b, kn, ft = V(*a), V(*b), V(*kn), V(*ft)
            fet = V(ft[0], ft[1] + size * (0.5 if back else 0.55), fz)
            if back:
                s.chain([a, b, kn + V(0, -0.8 * r[2], 0.35 * r[2])], r[:3], k=r[2] * 1.1, col=col)
                s.cone(kn + V(0, 0.75 * r[2], 0.9 * r[2]), kn + V(0, 0.05 * r[2], -1.4 * r[2]), r[2] * 0.5, r[2] * 0.74, k=r[2] * 0.7, col=col)
                top = kn + V(0, -0.1 * r[2], -r[2] * 0.9)
            else:
                s.chain([a, b, kn], r[:3], k=r[2], col=col)
                s.ell(kn + V(0, -0.2 * r[2], 0), (r[2] * 0.93, r[2] * 1.02, r[2] * 1.4), k=r[2] * 0.6, col=col)
                top = kn + V(0, 0, -r[2] * 0.8)
            s.chain([top, lerp(top, fet, 0.5) + V(0, 0.1 * r[3], 0), fet + V(0, 0, r[4] * 0.4)], [r[2] * 0.82, r[3], r[4] * 0.95], k=r[3] * 0.6, col=col)
            s.ell(fet + V(0, r[4] * 0.12, -r[4] * 0.1), (r[4], r[4] * 1.08, r[4] * 1.12), k=r[3] * 0.6, col=col)
            s.cone(fet + V(0, 0, -r[4] * 0.4), (ft[0], ft[1] + size * 0.22, size * 1.5), r[4] * 0.9, size * 0.7, k=size * 0.3, col=col)
            C.hoof(s, ft[0], ft[1], size, hf)
            for o in (-1, 1):  # dew claws
                s.ell(fet + V(o * r[4] * 0.5, r[4] * 0.82, -r[4] * 0.75), (r[4] * 0.28, r[4] * 0.28, r[4] * 0.36), k=r[4] * 0.2, col=hf)


def pawed(s, claws, c, fore, hind, size, col, foot, claw=1.0):
    """Four legs of a dog. fore: elbow, joint, wrist, pastern; hind: hip, stifle, hock, pastern."""
    for part, r in (("fore", fore), ("hind", hind)):
        back = part == "hind"
        for sx, (a, b, kn, ft) in GR.legs(c, part):
            a, b, kn, ft = V(*a), V(*b), V(*kn), V(*ft)
            low = V(ft[0], ft[1] + size * 0.6, size * 1.3)
            if back:
                s.chain([a, b, kn + V(0, -0.8 * r[2], 0.4 * r[2])], r[:3], k=r[2], col=col)
                s.cone(kn + V(0, 0.6 * r[2], 0.7 * r[2]), kn + V(0, -0.1 * r[2], -1.2 * r[2]), r[2] * 0.48, r[2] * 0.72, k=r[2] * 0.6, col=col)
                s.chain([kn + V(0, -0.2 * r[2], -0.3 * r[2]), lerp(kn, low, 0.55), low], [r[2] * 0.95, r[3], r[3]], k=r[3] * 0.7, col=col)
            else:
                s.chain([a, b, kn, low], r, k=r[3], col=col)
                s.ell(kn + V(0, -0.25 * r[2], -0.2 * r[2]), (r[2] * 0.92, r[2] * 1.0, r[2] * 1.25), k=r[2] * 0.6, col=col)
            z = size * (0.94 if back else 1.0)
            C.paw(s, claws, ft[0], ft[1], z, foot, claw=claw)
            pad(s, ft[0], ft[1], z, foot)


def ribs(s, y0, y1, n, z, dz, depth, x0, slope=0.35):
    """The cage shows through the skin: n furrows between y0 and y1, leaning back as they go down."""
    pitch = (y1 - y0) / n

    def f(P):
        q = P[..., 1] - slope * (z - P[..., 2])
        w = ss(y0 - pitch * 0.5, y0 + pitch, q) * ss(y1 + pitch * 0.5, y1 - pitch, q) * np.exp(-((P[..., 2] - z) / dz) ** 4) * ss(x0, x0 + 0.03, np.abs(P[..., 0]))
        return depth * (0.5 + 0.5 * np.cos((q - y0) / pitch * math.tau)) * w
    s.disp(f)


def dog_head(s, H, side, back, pale, w=1.0, l=1.0, h=1.0, gape=7.0, flews=1.0):
    """Skull, muzzle, open mouth, sockets; returns the place of the eye (x, along, up)."""
    at = lambda x, a, u: H(x * w, a * l, u * h)  # noqa: E731
    e = lambda x, a, u: (x * w, a * l, u * h)  # noqa: E731
    s.ell(at(0, 0, 0), e(0.075, 0.093, 0.064), H.M, k=0.04, col=side)
    s.ell(at(0.05, 0.012, -0.03), e(0.034, 0.07, 0.044), H.M, k=0.04, col=side, sym=True)
    s.cone(at(0, 0.06, -0.004), at(0, 0.228, -0.012), 0.047 * w, 0.0305 * (w + h) / 2, k=0.035, col=side)
    s.ell(at(0.02, 0.2, -0.026), e(0.019, 0.05, 0.02 * flews), H.M, k=0.015, col=side, sym=True)
    s.ell(at(0, 0.25, 0.0), e(0.0235, 0.0175, 0.0185), H.M, k=0.008, col=DARK)
    s.ell(at(0.0115, 0.262, 0.0), e(0.0055, 0.006, 0.0045), H.M, k=0.003, mode="-", sym=True)
    s.cone(at(0.018, 0.085, 0.038), at(0.055, 0.045, 0.05), 0.013 * w, 0.016 * w, k=0.022, col=back, sym=True)
    s.box(at(0, 0.185, -0.056), e(0.07, 0.105, 0.0105), H.M @ rot(x=-5), k=0.006, round=0.004, mode="-")
    M = H.M @ rot(x=-gape * 0.6)
    j0 = at(0, 0.03, -0.055)
    d = nrm(M @ V(0, 1, 0))
    s.cone(j0, j0 + d * 0.178 * l - H.u * 0.018 * h, 0.036 * w, 0.0185 * w, k=0.02, col=pale)
    eye = V(0.0445 * w, 0.083 * l, 0.021 * h)
    s.ell(H(*eye), e(0.0125, 0.0165, 0.0095), H.M @ rot(x=14), k=0.008, mode="-", sym=True)
    return eye


def dog_face(C_, f, N, H, n, back, pale, w=1.0, l=1.0, h=1.0, brows=0.6):
    q = f / V(w, l, h)
    C_ = mix(C_, pale, ss(0.0, -0.022, q[:, 2] + (n - 0.5) * 0.02) * 0.6)
    C_ = mix(C_, back, ss(0.05, 0.018, np.abs(q[:, 0])) * ss(-0.01, 0.015, q[:, 2]) * 0.8)
    C_ = mix(C_, pale, eye_mask(q, V(0.036, 0.072, 0.047), 0.008, 0.017) * brows)
    C_ = mix(C_, DARK, eye_mask(q, V(0.0445, 0.083, 0.021), 0.0155, 0.026))
    mouth = (q[:, 1] > 0.075) & (q[:, 2] < -0.042) & (q[:, 2] > -0.072) & (np.abs(N @ H.u) > 0.5)
    C_ = mix(C_, rgb("#3a2022"), mouth)
    C_ = mix(C_, DARK, (np.abs(q[:, 2] + 0.043) < 0.006) * (q[:, 1] > 0.07) * 0.8)
    return mix(C_, DARK, ss(0.236, 0.244, q[:, 1]) * (q[:, 2] > -0.025))


def dog_teeth(H, w=1.0, l=1.0, h=1.0, big=1.0):
    return teeth(H, [(x * w, a * l, u * h, t * big, d) for x, a, u, t, d in (
        (0.02, 0.222, -0.036, 0.034, -1), (0.008, 0.238, -0.034, 0.012, -1), (0.026, 0.18, -0.039, 0.014, -1), (0.031, 0.145, -0.041, 0.016, -1),
        (0.0155, 0.2, -0.07, 0.026, 1), (0.02, 0.165, -0.064, 0.012, 1), (0.025, 0.135, -0.06, 0.012, 1))])


def gaze(items, angry=0.35, low=-0.6):
    """Narrow, dim eyes under a heavy lid: (centre, look direction, radius, iris). The light sits deep; outside the iris the ball is black."""
    Vt, Fc, Ct, lid, seg = [], [], [], [], 14
    black = rgb("#07090b")
    for c, d, r, col in items:
        c, d = V(*c) - nrm(V(*d) * V(1, 0, 0)) * r * 0.2, nrm(V(*d))
        s = nrm(np.cross(d, V(0, 0, 1)))
        u = np.cross(s, d)
        b = len(Vt)
        for a, k in ((2, black), (13, black), (17, col * 0.75), (28, col), (40, col * 0.6), (50, col * 0.12), (62, black), (95, black), (140, black), (178, black)):
            a = math.radians(a)
            for i in range(seg):
                q = math.tau * i / seg
                Vt.append(c + r * (d * math.cos(a) + (s * math.cos(q) + u * math.sin(q)) * math.sin(a)))
                Ct.append(k)
        for j in range(9):
            Fc += [(b + j * seg + i, b + j * seg + (i + 1) % seg, b + (j + 1) * seg + (i + 1) % seg, b + (j + 1) * seg + i) for i in range(seg)]
        fwd = 1 if s[1] < 0 else -1  # towards the nose
        for h, thick in ((0.56, 0.36), (low, 0.17)):
            ps = [c + r * 1.0 * nrm(d * 0.85 + s * math.sin(t) * 1.15 + u * (h * math.cos(t) + 0.04 - angry * fwd * math.sin(t) * (h > 0))) for t in np.linspace(-1.35, 1.35, 7)]
            lid.append((ps, [r * thick * k for k in (0.3, 0.75, 1, 1, 1, 0.75, 0.3)], rgb("#1a1a1d"), rgb("#1a1a1d")))
    Vt = np.array(Vt, np.float32)
    return [S.to_object("eyes", Vt, np.array(Fc), mat("glow"), np.array(Ct, np.float32), Vt[:, :2]), S.spikes("lids", lid, mat("skin"), 6, 1)]


def swirls(P, freq, turns, middle, seed=0):
    """Wool: every tuft a small spiral of its own, seen from the outside. Height 0..1."""
    q = P * freq + 50
    i = np.floor(q).astype(int)
    best, off, who = np.full(P.shape[:-1], 9.0, np.float32), np.zeros(P.shape, np.float32), np.zeros(P.shape[:-1], np.float32)
    for o in np.ndindex(3, 3, 3):
        c = i + np.array(o) - 1
        h = (c[..., 0] * 73856093 ^ c[..., 1] * 19349663 ^ c[..., 2] * 83492791 ^ (seed * 7919)) & 0x7FFFFFFF
        e = q - c - 0.15 - 0.7 * np.stack([((h * m) % 1009) / 1009.0 for m in (17, 31, 47)], -1)
        d = np.linalg.norm(e, axis=-1)
        near = d < best
        best, off, who = np.where(near, d, best), np.where(near[..., None], e, off), np.where(near, ((h * 61) % 997) / 997.0, who)
    n = nrm((P - middle) / V(0.37, 0.56, 0.35) ** 2)
    a = nrm(np.cross(n, V(0.13, 0.99, 0.1)))
    b = np.cross(n, a)
    x, y = (off * a).sum(-1), (off * b).sum(-1)
    rr = np.hypot(x, y)
    w = 0.5 + 0.5 * np.cos(np.arctan2(y, x) * np.where(who > 0.5, 1, -1) + rr * turns + who * 6.28)
    return w * ss(0.95, 0.45, best), best, who


def guard(ob, s, flow, where, rng, L, W, pal, spacing=1.35, lift=0.3, uv=5):
    """The rim of lighter hairs: few, long, thin, standing off the coat, so that a dark animal keeps its edge in the fog."""
    fr = S.fur("guard", ob, s, mat("fur"), flow, lambda P, N: (where(P, N) * L, W), rng, tries=14000, split=2, stations=4, spacing=spacing * 1.3, lift=lift, uv=uv, tip=1.35, root=0.8, curl=0.2, pal=[c * 0.62 for c in pal])
    return fr


def horn(path, radii, rings, c0, c1, side=X, flat=0.78, seg=12, depth=0.13, name="horn"):
    """A ridged horn: rings that stand out in front and fade towards the tip."""
    st = rings * 5
    q = S.spline([list(p) + [r] for p, r in zip(path, radii)], max(2, st // (len(path) - 1)))
    p, r = q[:, :3], np.maximum(q[:, 3], 0.0006)
    t = nrm(np.gradient(p, axis=0))
    u = nrm(side - t * (t @ side)[:, None])
    w = np.cross(t, u)
    acc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    f = acc / acc[-1]
    Vt, Ct, Fc = [], [], []
    m = len(p)
    for i in range(m):
        up = 1 + depth * math.cos(math.tau * rings * f[i] ** 0.82) * float(ss(1.0, 0.72, f[i]))
        for k in range(seg):
            a = math.tau * k / seg
            Vt.append(p[i] + (u[i] * math.cos(a) * flat + w[i] * math.sin(a)) * r[i] * up)
            Ct.append(lerp(c0, c1, f[i]) * (0.72 + 0.42 * (up - 1 + depth) / (2 * depth)))
        if i:
            b = (i - 1) * seg
            Fc += [x for k in range(seg) for x in ((b + k, b + (k + 1) % seg, b + seg + (k + 1) % seg), (b + k, b + seg + (k + 1) % seg, b + seg + k))]
    Vt.append(p[-1] + t[-1] * r[-1])
    Ct.append(c1)
    Fc += [((m - 1) * seg + k, (m - 1) * seg + (k + 1) % seg, m * seg) for k in range(seg)]
    Vt = np.array(Vt, np.float32)
    return S.to_object(name, Vt, np.array(Fc), mat("bone"), np.clip(np.array(Ct, np.float32), 0, 1), Vt[:, :2] * 6)


def bare(region, p, ax, a, b, reach):
    """No hair under a collar and just before it, where it would hide it (ax points to the head)."""
    def open_(P):
        d = (P - p) @ ax
        return ~((d > a) & (d < b) & (np.linalg.norm(P - p, axis=1) < reach))

    def f(P, N):
        L, W = region(P, N)
        return np.where(open_(P), L, 0), W
    return f, open_


def strap(name, m, centre, axis, rx, ry, wide, thick, c0, c1, seg=22, buckle=None, wob=0.0, on=None):
    """A collar: a closed band round an oval neck."""
    ax = nrm(V(*axis))
    x = nrm(X - ax * float(X @ ax))
    y = np.cross(ax, x)
    prof = [(-wide, 0), (-wide * 0.9, thick), (0, thick * 1.25), (wide * 0.9, thick), (wide, 0), (0, -thick * 0.2)]
    Vt, Ct, Fc = [], [], []
    for i in range(seg):
        a = math.tau * i / seg
        o = x * math.cos(a) * rx + y * math.sin(a) * ry
        if on:  # it lies on the neck
            h_ = [float(np.linalg.norm(S.hit(on, V(*centre) + ax * k * wide, o, 0.4) - V(*centre) - ax * k * wide)) for k in (-0.8, 0, 0.8)]
            o = nrm(o) * (max(h_) + thick * 0.35)
        n = nrm(x * math.cos(a) * ry + y * math.sin(a) * rx)
        for j, (h, t) in enumerate(prof):
            Vt.append(V(*centre) + o + n * t + ax * (h + wob * math.sin(3 * a)))
            Ct.append(lerp(c0, c1, 0.5 + 0.5 * math.sin(i * 2.7 + j)) * (0.75 if j in (0, 4) else 1.05))
        for j in range(6):
            p, q, r_, s_ = i * 6 + j, i * 6 + (j + 1) % 6, (i + 1) % seg * 6 + (j + 1) % 6, (i + 1) % seg * 6 + j
            Fc += [(p, q, r_), (p, r_, s_)]
    ob = S.to_object(name, np.array(Vt, np.float32), np.array(Fc), mat(m), np.array(Ct, np.float32), np.array(Vt, np.float32)[:, :2] * 6)
    return keep(outward(ob))


def outward(ob):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def links(name, path, size, wire, c0, c1, rng, seg=8, tube=4):
    """An iron chain along a path: (points); each link turned a quarter against the last."""
    q = S.spline(path, 40)
    acc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    n = int(acc[-1] / (size * 1.42))
    Vt, Ct, Fc = [], [], []
    for i in range(n + 1):
        d = acc[-1] * i / n
        c = V(*[np.interp(d, acc, q[:, k]) for k in range(3)])
        e = V(*[np.interp(min(d + 0.01, acc[-1]), acc, q[:, k]) - np.interp(max(d - 0.01, 0), acc, q[:, k]) for k in range(3)])
        t = nrm(e)
        u = nrm(np.cross(t, V(0.05, 0.1, 1)))
        v = np.cross(t, u)
        a = (0.35 if i % 2 else -1.1) + rng.normal(0, 0.12)
        u, v = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a)
        b, cc = len(Vt), lerp(c0, c1, rng.random())
        for k in range(seg):
            g = math.tau * k / seg
            o = t * math.cos(g) * size + u * math.sin(g) * size * 0.6
            on = nrm(t * math.cos(g) * 0.6 + u * math.sin(g))
            for j in range(tube):
                h = math.tau * j / tube
                Vt.append(c + o + (on * math.cos(h) + v * math.sin(h)) * wire)
                Ct.append(cc * (1.25 if j == 0 else 0.85))
        for k in range(seg):
            for j in range(tube):
                p, q_, r, s_ = b + k * tube + j, b + (k + 1) % seg * tube + j, b + (k + 1) % seg * tube + (j + 1) % tube, b + k * tube + (j + 1) % tube
                Fc += [(p, q_, r), (p, r, s_)]
    Vt = np.array(Vt, np.float32)
    return keep(outward(S.to_object(name, Vt, np.array(Fc), mat("rust"), np.array(Ct, np.float32), Vt[:, :2] * 8)))


def rope(name, paths, r, c0=ROPE0, c1=ROPE1):
    """Laid rope: the turns of its strands are painted and pressed in."""
    Vt, Ct, Fc = [], [], []
    seg = 9
    for pts, closed in paths:
        q = S.spline(pts + ([pts[0]] if closed else []), 14)
        t = nrm(np.gradient(q, axis=0))
        acc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        u = nrm(np.cross(t[0], V(0.3, 0.2, 1)))
        b0 = len(Vt)
        for i in range(len(q)):
            u = nrm(u - t[i] * float(u @ t[i]))
            w = np.cross(t[i], u)
            for k in range(seg):
                a = math.tau * k / seg
                g = 0.5 + 0.5 * math.cos(3 * a - acc[i] / r * 1.1)
                Vt.append(q[i] + (u * math.cos(a) + w * math.sin(a)) * r * (0.84 + 0.24 * g))
                Ct.append(lerp(c0, c1, g))
            if i:
                b = b0 + (i - 1) * seg
                Fc += [x for k in range(seg) for x in ((b + k, b + (k + 1) % seg, b + seg + (k + 1) % seg), (b + k, b + seg + (k + 1) % seg, b + seg + k))]
        for end, i in ((b0, 0), (b0 + (len(q) - 1) * seg, -1)):
            Vt.append(q[i])
            Ct.append(c1)
            Fc += [(end + k, end + (k + 1) % seg, len(Vt) - 1) for k in range(seg)]
    Vt = np.array(Vt, np.float32)
    return outward(S.to_object(name, Vt, np.array(Fc), mat("rope"), np.array(Ct, np.float32), Vt[:, :2] * 9))


def bramble(stems, thorns, leaves, path, r, rng, leafy=1.0, every=0.05):
    """A bramble stem with hooked thorns and a few dark three-part leaves (into lists for spikes and Tufts)."""
    q = S.spline(path, 8)
    c0, c1 = rgb("#2c2a24"), rgb("#4a3a36")
    stems.append((list(q[::3]) + [q[-1]], [r * (1 - 0.6 * i / (len(q[::3]))) for i in range(len(q[::3]) + 1)], c0, c1))
    t = nrm(np.gradient(q, axis=0))
    step = np.linalg.norm(np.diff(q, axis=0), axis=1).mean()
    for i in range(1, len(q) - 1):
        if rng.random() < step / every:
            o = rng.normal(0, 1, 3)
            o = nrm(o - t[i] * float(o @ t[i]))
            p = q[i] + o * r * 0.6
            thorns.append(([p, p + o * r * 1.6 - t[i] * r * 0.5, p + o * r * 2.6 - t[i] * r * 1.7], [r * 0.55, r * 0.32, 0.0005], rgb("#4a3a34"), rgb("#8a7a68")))
        if rng.random() < step / every * 0.55 * leafy:
            o = nrm(rng.normal(0, 1, 3) + V(0, 0, 0.8))
            e = q[i] + o * r * 3
            pal = (rgb("#2c4030"), rgb("#354a35"), rgb("#28382e"), rgb("#4a4a38"))[rng.integers(4)]
            side = nrm(np.cross(o, V(0.2, 0.3, 1)))
            for a, k in ((0, 1.0), (1.0, 0.8), (-1.0, 0.8)):
                leaves.add(e, o * math.cos(a) + side * math.sin(a) + V(0, 0, -0.15), np.cross(o, side) + V(0, 0, 0.5), r * 9 * k * rng.uniform(0.8, 1.2), r * 6.2 * k, pal * rng.uniform(0.8, 1.2), 0.2, 1.2, 0.7)


def slit_eyes(items, iris, rim):
    """Goat's eyes: a pale iris with a level bar for a pupil. (centre, look direction, radius)"""
    Vt, Ct, Fc, seg, rows = [], [], [], 14, 9
    for c, d, r in items:
        d = nrm(V(*d))
        x = nrm(np.cross(d, V(0, 0, 1)))
        u = np.cross(x, d)
        b = len(Vt)
        for i in range(rows + 1):
            a = math.pi * (i / rows) ** 1.3
            for k in range(seg):
                g = math.tau * k / seg
                o = V(math.cos(g) * math.sin(a), math.sin(g) * math.sin(a), math.cos(a))
                Vt.append(V(*c) + (x * o[0] + u * o[1] + d * o[2]) * r)
                bar = abs(o[1]) < 0.17 and abs(o[0]) < 0.6 and o[2] > 0
                Ct.append(DARK * 0.4 if bar or o[2] < 0.42 else lerp(iris, rim, float(ss(0.3, 0.9, math.hypot(o[0], o[1])))))
        for i in range(rows):
            Fc += [(b + i * seg + k, b + (i + 1) * seg + k, b + (i + 1) * seg + (k + 1) % seg, b + i * seg + (k + 1) % seg) for k in range(seg)]
    Vt = np.array(Vt, np.float32)
    return outward(S.to_object("slit_eyes", Vt, np.array(Fc), mat("glow"), np.array(Ct, np.float32), Vt[:, :2]))


def locks_on(name, roots, dirs, L, W, face, c0, c1, rng, bend=(0, 0, -0.15), st=3, strand=False, **kw):
    return tresses(name, mat("fur"), roots, np.array(dirs), np.asarray(bend), np.asarray(L), W, face, c0, c1, rng, stations=st, strand=strand, **kw)


# ------------------------------------------------------------------ fallow deer

def fallow_deer():
    rng = np.random.default_rng(401)
    back, side, pale, dark, hf = rgb("#2c2824"), rgb("#574d42"), rgb("#8f8676"), rgb("#26221f"), rgb("#191a1c")
    c, s, H = GR.DEER, Sdf(), Frame((0, -0.745, 1.605), (0, -0.87, -0.5))
    # Trunk: narrow, the belly drawn up, hips and shoulder blades showing.
    s.ell((0, -0.26, 1.0), (0.122, 0.265, 0.205), rot(x=-6), k=0.08, col=side)
    s.chain([(0, -0.12, 1.03), (0, 0.16, 1.06), (0, 0.42, 1.06)], [0.138, 0.106, 0.118], k=0.08, col=side)
    s.ell((0, -0.29, 1.17), (0.042, 0.18, 0.075), k=0.08, col=side)
    s.ell((0.066, 0.43, 0.98), (0.066, 0.155, 0.185), rot(x=10), k=0.06, col=side, sym=True)
    s.ell((0, 0.48, 1.105), (0.07, 0.12, 0.075), k=0.07, col=side)
    s.ell((0.058, 0.33, 1.125), (0.022, 0.05, 0.026), rot(x=-15), k=0.035, col=side, sym=True)
    s.ell((0.066, -0.33, 1.07), (0.028, 0.06, 0.13), rot(x=-22), k=0.05, col=side, sym=True)
    s.ell((0, -0.46, 1.05), (0.062, 0.08, 0.12), k=0.08, col=side)
    s.chain([(0, -0.37, 1.09), (0, -0.53, 1.24), (0, -0.645, 1.41), (0, -0.71, 1.565)], [0.142, 0.106, 0.081, 0.06], k=0.06, col=side, squash=(X, 0.8))
    s.ell((0, -0.745, 1.45), (0.026, 0.03, 0.045), rot(x=-25), k=0.035, col=side)  # the buck's throat
    # Head: long and dry.
    s.ell(H(0, 0, 0), (0.052, 0.078, 0.056), H.M, k=0.03, col=side)
    s.ell(H(0.028, 0.03, -0.03), (0.026, 0.066, 0.034), H.M, k=0.028, col=side, sym=True)
    s.cone(H(0, 0.05, 0.002), H(0, 0.21, -0.004), 0.043, 0.0305, k=0.03, col=side)
    s.cone(H(0, 0.05, -0.036), H(0, 0.195, -0.028), 0.031, 0.0215, k=0.015, col=pale)
    s.ell(H(0, 0.219, 0.0), (0.029, 0.021, 0.025), H.M, k=0.01, col=DARK)
    s.ell(H(0.0145, 0.236, 0.004), (0.0065, 0.007, 0.0052), H.M, k=0.003, mode="-", sym=True)
    s.box(H(0, 0.21, -0.0215), (0.04, 0.045, 0.0015), H.M, k=0.003, round=0.0005, mode="-")
    s.cone(H(0.026, 0.02, 0.04), H(0.047, 0.07, 0.027), 0.01, 0.009, k=0.018, col=side, sym=True)
    eye = V(0.0475, 0.05, 0.008)
    s.ell(H(*eye), (0.013, 0.021, 0.014), H.M, k=0.008, mode="-", sym=True)
    for pts, rr, mode, k in ((((0.036, -0.035, 0.03), (0.094, -0.065, 0.062), (0.165, -0.1, 0.078)), (0.017, 0.037, 0.004), "+", 0.012),
                             (((0.056, -0.034, 0.048), (0.1, -0.052, 0.07), (0.153, -0.086, 0.078)), (0.006, 0.024, 0.002), "-", 0.005)):
        s.chain([tuple(H(*p)) for p in pts], list(rr), k=k, col=side if mode == "+" else None, sym=True, mode=mode, squash=((0.1, -0.85, 0.5), 0.35))
    hoofed(s, c, (0.066, 0.041, 0.0275, 0.0175, 0.0215), (0.118, 0.066, 0.029, 0.0205, 0.022), 0.041, 0.145, side, hf)
    s.chain([(0, 0.565, 1.13), (0, 0.65, 1.06), (0, 0.685, 0.96), (0, 0.69, 0.89)], [0.024, 0.024, 0.019, 0.008], k=0.02, col=dark)
    ribs(s, -0.24, 0.12, 6, 1.02, 0.12, 0.008, 0.07)
    s.disp(lambda P: 0.012 * np.exp(-(((P[..., 1] - 0.22) / 0.07) ** 2 + ((P[..., 2] - 1.08) / 0.07) ** 2)) * (np.abs(P[..., 0]) > 0.05))
    s.disp(lambda P: (fbm(P, 16, 3) - 0.5) * 0.005)

    def paint(P, N, C_):
        n, y, z = fbm(P, 8, 3), P[:, 1], P[:, 2]
        f = H.loc(P)
        hd = (y < -0.66) & (z > 1.42) & (f[:, 1] > -0.09)
        C_ = mix(C_, back, ss(1.02, 1.16, z + (n - 0.5) * 0.14) * (y > -0.42) * 0.9)
        C_ = mix(C_, back, ss(0.0, 0.5, N[:, 1]) * (y < -0.3) * (z > 1.15) * ~hd * 0.75)
        C_ = mix(C_, pale, ss(-0.2, -0.75, N[:, 2]) * (z > 0.75) * (z < 1.2) * 0.75)
        C_ = mix(C_, pale, ss(-0.3, -0.85, N[:, 1]) * (y < -0.4) * (z > 1.0) * ~hd * 0.4)
        rump = ss(0.5, 0.56, y + (n - 0.5) * 0.04) * (z > 0.82) * (z < 1.12) * (np.abs(P[:, 0]) < 0.1)
        edge = ss(0.44, 0.5, y + (n - 0.5) * 0.04) * (z > 0.8) * (z < 1.1)
        C_ = mix(C_, dark, edge * 0.6)
        C_ = mix(C_, rgb("#b0a999"), rump * 0.9)
        C_ = mix(C_, dark, (np.abs(P[:, 0]) < 0.026) * (y > 0.57) * (z > 0.85) * 0.95)
        d, w = cells(P * V(1, 0.85, 1.05), 17, 4)
        on = ss(0.34, 0.24, d + 0.14 * w) * ss(-0.32, -0.15, y) * ss(0.5, 0.42, y) * ss(0.93, 1.0, z) * ss(0.3, 0.6, np.abs(N[:, 0]) + 0.4 * N[:, 2])
        C_ = mix(C_, rgb("#9c9b94"), on * 0.72)
        C_ = mix(C_, dark, ss(0.72, 0.34, z + (n - 0.5) * 0.1) * 0.8)
        C_ = np.where((z < 0.042)[:, None], hf, C_)
        C_ = mix(C_, pale, hd * ss(-0.018, -0.04, f[:, 2]) * ss(-0.03, 0.04, f[:, 1]) * 0.6)
        C_ = mix(C_, back, hd * ss(0.022, 0.0, np.abs(f[:, 0])) * (f[:, 2] > 0.0) * 0.8)
        C_ = mix(C_, DARK, hd * ss(0.207, 0.214, f[:, 1]) * (f[:, 2] > -0.02))
        C_ = mix(C_, pale, hd * eye_mask(f, eye, 0.023, 0.034) * 0.6)
        C_ = mix(C_, DARK, hd * eye_mask(f, eye, 0.0165, 0.024))
        return C_ * (0.8 + 0.4 * n)[:, None]
    ob = S.body("deer", s, mat("fur"), 0.009, 17000, paint, uv=4.5, along=lambda q: (q[:, 2] > 0.82) & (q[:, 2] < 1.22) & (q[:, 1] > -0.42))
    sleek(ob, 4.5, slant=lambda q: (q[:, 1] < -0.4) & (q[:, 2] > 0.95) & (q[:, 2] < 1.45))

    def region(P, N):
        y, z = P[:, 1], P[:, 2]
        f = H.loc(P)
        ruff = ss(1.5, 1.36, z) * ss(0.9, 1.02, z) * ss(-0.32, -0.44, y)
        L = np.where((z > 0.9) & (y > -0.45) & (N[:, 2] > 0.72) & (z < 1.3), 0.05, 0)
        L = np.where(ruff > 0.15, 0.05 + 0.05 * ruff * ss(0.4, -0.5, N[:, 1]), L)
        L = np.where((y > 0.5) & (z > 0.84), 0.08, L)
        L = np.where((f[:, 1] > -0.05) & (z > 1.42), 0, L)
        return L, 0.022 + 0.01 * ruff

    def flow(P, N):
        d = C.backflow(0.3)(P, N)
        d[(P[:, 1] < -0.36) & (P[:, 2] > 0.95)] = (0, 0.3, -1)
        d[P[:, 1] > 0.5] = (0, 0.25, -1)
        return d
    fr = S.fur("coat", ob, s, mat("fur"), flow, region, rng, tries=16000, split=2, stations=4, spacing=0.55, lift=0.12, uv=6, tip=1.4, root=0.8, curl=0.2)
    # Antlers: brow tine, trez tine, then the palm, an open hand with fingers along its back edge.
    a = Sdf()
    c0, c1 = rgb("#2f2a25"), rgb("#81776a")
    ends = []
    for sx in (-1, 1):
        b = H(sx * 0.026, -0.02, 0.046)
        q = lambda x, y, z: b + V(sx * x, y, z)  # noqa: E731
        a.ell(q(0, 0, 0.012), (0.026, 0.026, 0.014), k=0.012, col=c0)
        a.chain([q(0, 0, 0), q(0.075, 0.09, 0.075), q(0.17, 0.2, 0.155), q(0.235, 0.25, 0.27)], [0.021, 0.0185, 0.0185, 0.026], k=0.012, col=c0)
        a.chain([q(0.02, 0.02, 0.03), q(0.05, -0.07, 0.06), q(0.065, -0.14, 0.14)], [0.013, 0.0105, 0.002], k=0.012, col=lerp(c0, c1, 0.6))
        a.chain([q(0.155, 0.185, 0.145), q(0.2, 0.09, 0.18), q(0.225, 0.03, 0.27)], [0.013, 0.01, 0.002], k=0.012, col=lerp(c0, c1, 0.6))
        face = nrm(V(sx * 0.86, -0.42, 0.28))
        palm = [q(0.225, 0.24, 0.25), q(0.28, 0.29, 0.36), q(0.32, 0.33, 0.48), q(0.325, 0.34, 0.6)]
        a.chain(palm, [0.03, 0.082, 0.108, 0.072], k=0.02, col=lerp(c0, c1, 0.3), squash=(face, 0.12))
        along = nrm(palm[3] - palm[0])
        bk = nrm(np.cross(along, face)) * (1 if np.cross(along, face)[1] > 0 else -1)
        for t, o, d, l in ((0.2, 0.05, (-0.1, 1.0), 0.095), (0.42, 0.08, (0.15, 1.0), 0.085), (0.64, 0.095, (0.4, 1.0), 0.09), (0.86, 0.085, (0.75, 0.8), 0.095), (1.05, 0.045, (1.0, 0.4), 0.09), (1.1, -0.02, (1.0, -0.05), 0.075)):
            p = palm[0] + (palm[3] - palm[0]) * t + bk * o + face * 0.012 * math.sin(math.pi * t)
            e = nrm(along * d[0] + bk * d[1])
            a.chain([p, p + e * l * 0.55, p + e * l + V(0, 0, 0.018) - face * 0.012], [0.017, 0.0105, 0.0015], k=0.022, col=c1, squash=(face, 0.55))
            ends.append((p, e, sx))
    a.disp(lambda P: (fbm(P * V(1, 1, 0.35), 55, 3) - 0.5) * 0.007)

    def horny(P, N, C_):
        n = fbm(P, 14, 3)
        C_ = mix(C_, rgb("#4d5344"), ss(0.55, 0.72, noise(P, 13, 3)) * 0.4)  # a little lichen
        return C_ * (0.62 + 0.75 * n)[:, None]
    antl = S.body("antlers", a, mat("bone"), 0.0062, 9000, horny, uv=6, ao=0.4)
    # Somebody's twine, caught in a hedge and worn since.
    p, e, _ = ends[7]
    p2 = ends[9][0] + ends[9][1] * 0.05
    p = p + e * 0.05
    tw = [([p + V(0.01, 0, 0.012), lerp(p, p2, 0.5) + V(0, 0, -0.05), p2 + V(0, 0, 0.01)], [0.0042] * 3, ROPE0, ROPE1),
          ([p, p + V(0.012, 0.01, -0.1), p + V(-0.01, 0.0, -0.21)], [0.0042, 0.004, 0.003], ROPE0, ROPE1), ([p2, p2 + V(0.01, 0.012, -0.08), p2 + V(0.025, 0.0, -0.15)], [0.0042, 0.004, 0.003], ROPE0, ROPE1)]
    parts = [ob, fr, antl, keep(S.spikes("twine", tw, mat("rope"), 4, 4)), S.eyes("eyes", [(H(sx * 0.0425, 0.05, 0.009), 0.0154, rgb("#141110")) for sx in (-1, 1)], mat("wet"))]
    warp(parts, lambda P: P * GR.DEER_K)
    return parts


# ------------------------------------------------------------------ hare

def black_hare():
    rng = np.random.default_rng(411)
    back, side, pale, dark = rgb("#1d1e21"), rgb("#3c3d40"), rgb("#77777a"), rgb("#121315")
    s = Sdf()
    s.ell((0, 0.115, 0.178), (0.05, 0.105, 0.075), rot(x=-24), k=0.045, col=side)  # croup
    s.chain([(0, 0.08, 0.195), (0, 0.0, 0.2), (0, -0.08, 0.182)], [0.052, 0.045, 0.047], k=0.04, col=side)
    s.ell((0, -0.085, 0.172), (0.044, 0.068, 0.062), rot(x=16), k=0.04, col=side)
    s.ell((0.042, 0.1, 0.138), (0.027, 0.075, 0.07), rot(x=-24), k=0.02, col=side, sym=True)
    s.chain([(0, -0.105, 0.2), (0, -0.15, 0.25), (0, -0.18, 0.29)], [0.045, 0.034, 0.028], k=0.03, col=side)
    H = Frame((0, -0.2, 0.313), (0, -0.92, -0.38))
    s.ell(H(0, 0, 0), (0.031, 0.05, 0.034), H.M, k=0.018, col=side)
    s.ell(H(0.016, 0.02, -0.015), (0.018, 0.03, 0.02), H.M, k=0.014, col=side, sym=True)
    s.cone(H(0, 0.028, -0.001), H(0, 0.062, -0.006), 0.0255, 0.0205, k=0.016, col=side)
    s.ell(H(0.0085, 0.072, -0.013), (0.0125, 0.0135, 0.0115), H.M, k=0.006, col=pale, sym=True)
    s.ell(H(0, 0.083, -0.001), (0.0065, 0.0045, 0.0045), H.M, k=0.003, col=rgb("#4a4244"))
    eye = V(0.0285, 0.024, 0.009)
    s.ell(H(*eye), (0.009, 0.0125, 0.0105), H.M, k=0.005, mode="-", sym=True)
    ears = []
    for sx, lean in ((1, 1.0), (-1, 1.35)):  # one stands, the torn one hangs back
        e = [(0.013, -0.022, 0.025), (0.025 * lean, -0.062 * lean, 0.08), (0.037 * lean, -0.115 * lean, 0.13), (0.044 * lean, -0.17 * lean, 0.17)]
        e = [H(sx * p[0], p[1], p[2]) for p in e]
        ears.append(e)
        d = nrm(e[3] - e[0])
        sq = nrm(V(sx * 0.35, -0.75, -0.3) - d * float(V(sx * 0.35, -0.75, -0.3) @ d))
        s.chain(e, [0.0105, 0.0205, 0.0195, 0.003], n=3, k=0.008, col=side, squash=(sq, 0.42))
        s.chain([p + sq * 0.009 for p in e[:3]], [0.004, 0.0125, 0.007], n=3, k=0.004, mode="-", squash=(sq, 0.5))
    t = nrm(ears[1][3] - ears[1][1])
    cut = lerp(ears[1][2], ears[1][3], 0.42)
    s.box(cut + V(-0.012, 0, 0.0), (0.017, 0.03, 0.005), rot(y=38), k=0.002, round=0.001, mode="-")
    s.box(lerp(ears[1][2], ears[1][3], 0.75) + V(-0.004, 0, 0), (0.02, 0.05, 0.012), rot(y=-30), k=0.002, round=0.001, mode="-")
    s.box(lerp(ears[1][1], ears[1][2], 0.75) + V(-0.022, 0, 0), (0.012, 0.03, 0.0035), rot(y=-20), k=0.002, round=0.001, mode="-")
    for part, r in (("fore", (0.022, 0.0145, 0.0105)), ("hind", (0.036, 0.024, 0.0115))):
        for sx, (a, b, kn, ft) in GR.legs(GR.HARE, part):
            a, b, kn, ft = V(*a), V(*b), V(*kn), V(*ft)
            s.chain([a, b, kn], r, k=0.012, col=side)
            if part == "fore":
                s.cone(kn, (ft[0], ft[1] + 0.012, 0.022), 0.0105, 0.0095, k=0.008, col=side)
                s.ell((ft[0], ft[1] - 0.004, 0.012), (0.0125, 0.024, 0.012), k=0.01, col=side)
            else:
                s.cone(kn + V(0, 0.004, 0.0), kn + V(0, -0.012, -0.032), 0.0125, 0.0125, k=0.01, col=side)
                s.chain([(kn[0], kn[1] - 0.008, 0.018), (ft[0], ft[1] + 0.02, 0.014), (ft[0], ft[1] - 0.018, 0.0115)], [0.0125, 0.0125, 0.0105], k=0.01, col=side)
                for o in (-0.0075, 0, 0.0075):
                    s.ell((ft[0] + o, ft[1] - 0.03 + abs(o) * 0.6, 0.0085), (0.0048, 0.013, 0.008), k=0.003, col=side)
    s.ell((0, 0.222, 0.175), (0.019, 0.026, 0.034), rot(x=-35), k=0.012, col=side)
    s.disp(lambda P: (fbm(P, 60, 3) - 0.5) * 0.0032 * ss(0.36, 0.3, P[..., 2]))
    s.box((0, 0, -0.05), (0.5, 0.5, 0.05), mode="-", k=0.003, round=0.001)

    def paint(P, N, C_):
        n, y, z = fbm(P, 28, 3), P[:, 1], P[:, 2]
        f = H.loc(P)
        hd = (f[:, 1] > -0.03) & (z > 0.25)
        C_ = mix(C_, back, ss(0.15, 0.23, z + (n - 0.5) * 0.08) * (y > -0.14) * 0.85)
        C_ = mix(C_, pale, ss(-0.2, -0.85, N[:, 2]) * ~hd * (z > 0.05) * 0.6)
        C_ = mix(C_, pale, ss(0.0, -0.7, N[:, 1]) * (y < -0.1) * (z < 0.26) * (z > 0.12) * 0.55)
        C_ = mix(C_, dark, ss(0.09, 0.02, z) * 0.6)
        C_ = mix(C_, rgb("#a3a2a0"), (y > 0.205) * ss(0.1, -0.4, N[:, 2]) * 0.8)
        ez = f[:, 2] > 0.052
        C_ = mix(C_, back, ez * 0.6)
        C_ = mix(C_, rgb("#675a5e"), ez * ss(-0.1, -0.5, N[:, 1]) * 0.6)
        C_ = mix(C_, dark, ss(0.165, 0.19, f[:, 2] + (n - 0.5) * 0.02))
        C_ = mix(C_, back, hd * ss(0.016, 0.0, np.abs(f[:, 0])) * (f[:, 2] > 0.008) * ~ez * 0.6)
        C_ = mix(C_, pale, hd * ss(-0.01, -0.024, f[:, 2]) * 0.5)
        C_ = mix(C_, pale, hd * eye_mask(f, eye, 0.0145, 0.02) * 0.9)
        C_ = mix(C_, DARK, hd * eye_mask(f, eye, 0.0095, 0.0135))
        return C_ * (0.8 + 0.4 * n)[:, None]
    ob = S.body("hare", s, mat("fur"), 0.0031, 14000, paint, uv=9, along=lambda q: (q[:, 2] > 0.09) & (q[:, 2] < 0.27))
    sleek(ob, 9, H, -0.02, lambda q: q[:, 2] > 0.27, 0.045, 0, 0.032)

    def region(P, N):
        y, z = P[:, 1], P[:, 2]
        f = H.loc(P)
        hd = (f[:, 1] > -0.012) & (z > 0.26)
        L = np.where(hd, np.where((np.abs(f[:, 0]) > 0.022) & (f[:, 2] < -0.004) & (f[:, 1] < 0.03), 0.018, 0), 0.031)
        L = np.where((z < 0.085) | (f[:, 2] > 0.03), 0, L)
        L = np.where((y > 0.2) & (z > 0.1), 0.034, L)
        return L, 0.0125

    def flow(P, N):
        d = C.backflow(0.35)(P, N)
        d[(P[:, 1] < -0.1) & (P[:, 2] > 0.17)] = (0, 0.4, -1)
        d[P[:, 2] < 0.14] = (0, 0.5, -1)
        t = P[:, 1] > 0.205
        d[t] = (0, 0.7, 0.4)
        return d
    fr = S.fur("coat", ob, s, mat("fur"), flow, region, rng, tries=20000, split=2, stations=4, spacing=0.55, lift=0.13, uv=14, tip=1.75, root=0.8, curl=0.16)
    recolour(fr, lambda P, q: shade(q, rgb("#8d8e8e"), (noise(P, 210, 2) > 0.66) * 0.5 * ss(0.1, 0.16, P[:, 2])))  # silver ticking
    rim = guard(ob, s, flow, lambda P, N: (N[:, 2] > -0.1) & (P[:, 2] > 0.13) & (P[:, 1] > -0.13) & (P[:, 2] < 0.3) & (P[:, 1] < 0.21), rng, 0.036, 0.007, [ASH * 0.7, ASH * 0.45, side * 1.3], 1.5, 0.35, 14)
    whisk = []
    for sx in (-1, 1):
        for i in range(3):
            a = H(sx * 0.0175, 0.07, -0.01 - i * 0.003)
            whisk.append(([a, a + V(sx * 0.03, -0.002, 0.004 - 0.004 * i), a + V(sx * 0.056, 0.008, -0.004 - 0.006 * i)], [0.0007, 0.0005, 0.0003], ASH, ASH))
    parts = [ob, fr, rim, keep(S.spikes("whiskers", whisk, mat("bone"), 3, 1)), S.eyes("eyes", [(H(sx * 0.0255, 0.024, 0.009), 0.0101, rgb("#1d120c")) for sx in (-1, 1)], mat("wet"))]
    warp(parts, lambda P: P * GR.HARE_K)
    return parts


# ------------------------------------------------------------------ sheep

def stray_sheep():
    rng = np.random.default_rng(421)
    face, face2, wool, wool_d, dirt, hf = rgb("#242426"), rgb("#4b4947"), rgb("#b8b09d"), rgb("#7d7668"), rgb("#4a453a"), rgb("#1b1b1c")
    c, s, H = GR.SHEEP, Sdf(), Frame((0, -0.69, 0.945), (0, -0.78, -0.625))
    # What is under the fleece: neck, legs, and a long dark roman-nosed face.
    s.ell((0, 0.02, 0.6), (0.17, 0.4, 0.17), k=0.05, col=face2)
    s.chain([(0, -0.3, 0.7), (0, -0.5, 0.8), (0, -0.64, 0.92)], [0.12, 0.09, 0.065], k=0.05, col=face)
    s.ell(H(0, 0, 0), (0.058, 0.078, 0.06), H.M, k=0.03, col=face)
    s.ell(H(0.03, 0.035, -0.032), (0.028, 0.068, 0.036), H.M, k=0.03, col=face, sym=True)
    s.cone(H(0, 0.04, 0.012), H(0, 0.185, -0.004), 0.046, 0.032, k=0.035, col=face)
    s.ell(H(0, 0.12, 0.022), (0.025, 0.075, 0.018), H.M, k=0.03, col=face)
    s.cone(H(0, 0.06, -0.035), H(0, 0.18, -0.03), 0.032, 0.022, k=0.018, col=face2)
    s.ell(H(0, 0.208, -0.008), (0.028, 0.019, 0.024), H.M, k=0.012, col=face2)
    s.ell(H(0.014, 0.222, 0.0), (0.0075, 0.007, 0.0045), H.M @ rot(z=25), k=0.003, mode="-", sym=True)
    s.box(H(0, 0.2, -0.0255), (0.045, 0.045, 0.0017), H.M, k=0.004, round=0.0006, mode="-")
    eye = V(0.05, 0.058, 0.014)
    s.ell(H(*eye), (0.013, 0.019, 0.013), H.M, k=0.008, mode="-", sym=True)
    s.cone(H(0.03, 0.04, 0.045), H(0.052, 0.078, 0.032), 0.011, 0.01, k=0.018, col=face, sym=True)
    for pts, rr, mode, k in ((((0.045, -0.01, 0.018), (0.11, -0.005, 0.006), (0.185, 0.02, -0.035)), (0.018, 0.037, 0.005), "+", 0.012),
                             (((0.066, 0.008, 0.014), (0.115, 0.014, 0.004), (0.17, 0.034, -0.026)), (0.006, 0.023, 0.002), "-", 0.005)):
        s.chain([tuple(H(*p)) for p in pts], list(rr), k=k, col=face if mode == "+" else None, sym=True, mode=mode, squash=((0.12, 0.5, 0.85), 0.36))
    hoofed(s, c, (0.05, 0.036, 0.029, 0.02, 0.024), (0.06, 0.042, 0.03, 0.022, 0.024), 0.043, 0.108, face, hf)
    s.disp(lambda P: (fbm(P, 20, 3) - 0.5) * 0.004)

    def paint(P, N, C_):
        n, z = fbm(P, 12, 3), P[:, 2]
        f = H.loc(P)
        hd = (P[:, 1] < -0.6) & (f[:, 1] > -0.03)
        C_ = mix(C_, face2, hd * ss(0.12, 0.2, f[:, 1]) * 0.6)
        C_ = mix(C_, face2, hd * eye_mask(f, eye, 0.021, 0.032) * 0.8)
        C_ = mix(C_, DARK, hd * eye_mask(f, eye, 0.014, 0.0215))
        C_ = mix(C_, rgb("#5b4c49"), hd * (np.abs(f[:, 0]) > 0.075) * ss(0.0, 0.4, N @ (H.d * 0.5 + H.u * 0.85)) * 0.6)
        C_ = mix(C_, DARK, hd * (np.abs(f[:, 2] + 0.0255) < 0.004) * (f[:, 1] > 0.165) * 0.8)
        C_ = mix(C_, rgb("#4c463b"), (z < 0.2) * ss(0.12, 0.03, z + (n - 0.5) * 0.08) * 0.6)
        C_ = np.where((z < 0.045)[:, None], hf, C_)
        return C_ * (0.78 + 0.44 * n)[:, None]
    ob = S.body("sheep", s, mat("fur"), 0.0072, 11000, paint, uv=7, along=lambda q: q[:, 1] < -0.6)
    sleek(ob, 7, H, 0.0, lambda q: q[:, 1] < -0.62, 0.05, -0.01, 0.07)
    # The fleece: years of it. Great clumps over a body that nobody has seen since.
    w = Sdf()
    w.ell((0, 0.05, 0.74), (0.37, 0.54, 0.35), k=0.1, col=wool)
    w.ell((0.05, 0.4, 0.72), (0.3, 0.28, 0.33), k=0.12, col=wool)
    w.ell((-0.02, -0.26, 0.8), (0.31, 0.29, 0.31), k=0.12, col=wool)
    w.ell((0, -0.52, 0.86), (0.175, 0.13, 0.19), rot(x=-22), k=0.09, col=wool)
    w.ell((0, -0.02, 1.0), (0.2, 0.42, 0.14), k=0.12, col=wool)
    w.ell((0.03, 0.67, 0.64), (0.11, 0.1, 0.17), k=0.08, col=wool)
    for x, y, z, r in ((0.3, -0.12, 0.55, 0.15), (-0.32, 0.12, 0.52, 0.16), (0.3, 0.32, 0.5, 0.14), (-0.27, -0.3, 0.6, 0.14), (-0.28, 0.45, 0.58, 0.14), (0.16, -0.38, 0.55, 0.13), (0.1, 0.1, 1.07, 0.12), (-0.12, 0.3, 1.04, 0.12), (-0.07, -0.2, 1.08, 0.11)):
        w.ell((x, y, z), (r, r * 1.1, r), k=0.09, col=wool)
    w.ell(H(0, -0.03, 0.055), (0.066, 0.055, 0.042), H.M, k=0.03, col=wool)  # the cap between the ears
    w.ell(H(0, -0.085, 0.0), (0.1, 0.07, 0.1), H.M, k=0.06, col=wool)

    def lumps(P):
        a, _ = cells(P + 0.03 * np.stack([noise(P, 9, i) for i in (1, 2, 3)], -1), 9.5, 2)
        b, _ = cells(P, 24, 5)
        return 0.075 * np.clip(a - 0.32, -0.3, 0.5) + 0.02 * (b - 0.45) + 0.012 * (fbm(P, 40, 2) - 0.5)
    w.disp(lumps)
    mid = V(0, 0.05, 0.74)
    warped = lambda P: P + 0.02 * np.stack([noise(P, 14, i) for i in (4, 5, 6)], -1)  # noqa: E731
    low = S.body("low_fleece", w, mat("cloth"), 0.017, 5000, None, uv=14, ao=0) if BUILD else None  # the light version is this, the curls are baked on
    w.disp(lambda P: 0.009 - 0.019 * swirls(warped(P), 15, 9.5, mid, 3)[0])

    def matted(P, N, C_):
        n, z = fbm(P, 6, 3), P[:, 2]
        a, q = cells(P + 0.03 * np.stack([noise(P, 9, i) for i in (1, 2, 3)], -1), 9.5, 2)
        h, _, q = swirls(warped(P), 15, 9.5, mid, 3)
        C_ = C_ * (0.84 + 0.3 * q)[:, None] * (0.55 + 0.6 * h)[:, None]
        C_ = mix(C_, wool_d, ss(0.35, 0.65, a) * 0.8)
        C_ = mix(C_, dirt, ss(0.72, 0.42, z + (n - 0.5) * 0.25) * 0.72)
        C_ = mix(C_, rgb("#55593f"), ss(0.55, 0.68, noise(P, 4.5, 8)) * ss(0.7, 0.95, z) * 0.45)
        return C_ * (0.75 + 0.5 * n)[:, None]
    fl = S.body("fleece", w, mat("cloth"), 0.0072, 90000, matted, uv=14, ao=0.55)

    def curls(P, N):
        d = np.stack([noise(P, 14, i) - 0.5 for i in (1, 2, 3)], -1) * 3 + V(0, 0.2, -0.7)
        return d

    def tufts(P, N):
        f = H.loc(P)
        cap = (P[:, 1] < -0.62)
        L = np.where(P[:, 2] < 0.6, 0.075, 0.05)
        L = np.where(cap, 0.045, L)
        return np.where((f[:, 1] > 0.025) & cap, 0, L), np.where(cap, 0.028, 0.043)
    wf = S.fur("wool", fl, w, mat("fur"), curls, tufts, rng, tries=15000, split=2, stations=4, spacing=1.75, lift=0.12, uv=8, tip=1.1, root=0.8, curl=1.0, thick=0.5)
    if low:
        fl["low"] = low.name
    skin = Skin(fl)
    # Matted cords along the hem and behind.
    rt, dr, ln = [], [], []
    for i in range(150):
        a = rng.uniform(0, math.tau)
        p = V(math.cos(a) * 0.62, 0.08 + math.sin(a) * 0.85, rng.uniform(0.42, 0.56))
        h, n = skin.hit(p, V(0, 0.08, p[2]) - p)
        if h[1] < -0.5:
            continue
        rt.append(h - n * 0.02)
        dr.append(n * 0.35 + V(0, 0, -1))
        ln.append(rng.uniform(0.09, 0.2))
    k = rng.uniform(0.55, 1.05, (len(rt), 1))
    cords = locks_on("cords", rt, dr, ln, 0.042, np.array(dr) * V(1, 1, 0) + V(0, 0, 0.1), dirt * 1.1 * k, wool_d * 1.1 * k, rng, st=3, uv=6)
    # What the hedges left in it: twigs, a bramble, moss, leaves. And the end of somebody's rope.
    stems, thorns, leaves = [], [], PM.Tufts(5)
    bramble(stems, thorns, leaves, [skin.hit((x, y, 1.6), (0, 0, -1))[0] + V(0, 0, 0.028 + 0.02 * (i % 2)) for i, (x, y) in enumerate(((-0.26, -0.18), (-0.14, -0.04), (0.02, 0.06), (0.12, 0.24), (0.27, 0.32)))], 0.0065, rng, 0.8, 0.045)
    for x, y, a in ((0.16, -0.28, 0.6), (-0.12, 0.38, 2.4), (0.22, 0.08, 1.2), (-0.24, 0.2, 0.2), (0.0, 0.55, 1.8), (-0.05, -0.36, 2.9)):
        p, n = skin.hit((x, y, 1.6), (0, 0, -1))
        d = nrm(V(math.cos(a), math.sin(a), 0.45) + n * 0.3)
        l = rng.uniform(0.09, 0.17)
        o = nrm(np.cross(d, V(0, 0, 1)))
        stems.append(([p - d * 0.05, p + d * l * 0.5 + V(0, 0, 0.008), p + d * l], [0.0065, 0.005, 0.0025], rgb("#2b241d"), rgb("#51463a")))
        stems.append(([p + d * l * 0.45, p + d * l * 0.7 + o * l * 0.35], [0.004, 0.0015], rgb("#3b3128"), rgb("#51463a")))
        for _ in range(3):
            leaves.add(p + d * l * rng.uniform(0.5, 1), d + o * rng.uniform(-1, 1) + V(0, 0, 0.3), V(0, 0, 1) + d * 0.3, 0.05, 0.03, (rgb("#3c4a37"), rgb("#4c4838"))[rng.integers(2)], 0.2)
    moss = []
    for x, y, z in ((-0.1, 0.12, 0), (0.1, -0.13, 0), (0.06, 0.42, 0), (-0.22, -0.12, 0), (0.24, 0.2, 0)):
        p, n = skin.hit((x, y, 1.6), (0, 0, -1))
        r = rng.uniform(0.05, 0.085)
        for _ in range(int(r * 420)):
            o = rng.normal(0, r * 0.5, 3) * V(1, 1, 0)
            q, m = skin.hit(p + o + V(0, 0, 0.4), (0, 0, -1))
            leaves.add(q + m * 0.012, m * 0.9 + rng.normal(0, 0.5, 3), rng.normal(0, 1, 3), rng.uniform(0.03, 0.05), 0.013, (rgb("#3f4f32"), rgb("#55633f"), rgb("#34422f"))[rng.integers(3)], 0.1, 1.4, 0.7)
    j = V(0, -0.565, 0.83)
    ax = nrm(V(0, -0.72, 0.69))
    y_ = nrm(np.cross(ax, X))
    loop = []
    for a in np.linspace(0, math.tau, 15)[:-1]:
        o = X * math.cos(a) + y_ * math.sin(a)
        loop.append(skin.hit(j + o * 0.6, -o)[0] + o * 0.004)
    kn = V(-0.07, -0.55, 0.69)
    rp = rope("rope_loop", [(loop, True)], 0.0145)
    end = rope("rope_end", [([kn + V(0.012, 0, 0.012), kn, V(-0.085, -0.56, 0.6), V(-0.092, -0.562, 0.5), V(-0.082, -0.565, 0.39)], False)], 0.0125)
    knot = rope("rope_knot", [([kn + V(-0.02, 0, 0), kn + V(0, -0.022, 0.008), kn + V(0.02, 0, -0.004), kn + V(0, 0.02, 0.006)], True)], 0.0115)
    fray = [([V(-0.082, -0.565, 0.4), V(-0.082, -0.565, 0.37) + o * 0.5, V(-0.082, -0.565, 0.335) + o] , [0.0045, 0.003, 0.0008], ROPE0, ROPE1 * 1.2) for o in rng.normal(0, 0.016, (6, 3)) * V(1, 1, 0.4)]
    parts = [ob, fl, wf, cords, keep(S.spikes("stems", stems + thorns, mat("wood"), 5, 1)), leaves.build("leaves", st=3), rp, end, knot, keep(S.spikes("fray", fray, mat("rope"), 4, 1)),
             S.eyes("eyes", [(H(sx * 0.0455, 0.058, 0.015), 0.0148, rgb("#2a2118")) for sx in (-1, 1)], mat("wet"))]
    parts += [low] if low else []
    warp(parts, lambda P: P * GR.SHEEP_K)
    return parts


# ------------------------------------------------------------------ hog

def field_hog():
    rng = np.random.default_rng(431)
    coal, side, saddle, pink, mud, hf = rgb("#1f1d1d"), rgb("#3a332f"), rgb("#84705f"), rgb("#7b5f58"), rgb("#453b2e"), rgb("#4b4338")
    c, s, H = GR.HOG, Sdf(), Frame((0, -0.84, 0.655), (0, -0.86, -0.51))
    s.chain([(0, -0.36, 0.63), (0, -0.05, 0.605), (0, 0.3, 0.6), (0, 0.56, 0.62)], [0.275, 0.272, 0.258, 0.215], k=0.1, col=side, squash=(X, 0.88))
    s.chain([(0, -0.42, 0.84), (0, -0.1, 0.85), (0, 0.25, 0.83), (0, 0.55, 0.77)], [0.075, 0.07, 0.07, 0.07], k=0.14, col=side)
    s.ell((0.12, -0.38, 0.6), (0.11, 0.18, 0.23), rot(x=-8), k=0.09, col=side, sym=True)
    s.ell((0.11, 0.52, 0.6), (0.115, 0.2, 0.225), rot(x=8), k=0.08, col=side, sym=True)
    s.chain([(0, -0.5, 0.69), (0, -0.68, 0.67), (0, -0.82, 0.64)], [0.235, 0.2, 0.16], k=0.08, col=side)
    s.ell((0, -0.7, 0.5), (0.12, 0.17, 0.1), k=0.08, col=side)  # the dewlap
    # Head: high forehead, dished face, long shovel of a snout.
    s.ell(H(0, 0.0, 0.0), (0.135, 0.13, 0.125), H.M, k=0.06, col=side)
    s.ell(H(0.075, 0.03, -0.075), (0.062, 0.12, 0.075), H.M, k=0.06, col=side, sym=True)
    s.cone(H(0, 0.08, -0.02), H(0, 0.345, -0.03), 0.1, 0.056, k=0.06, col=side)
    s.cone(H(0, 0.06, -0.11), H(0, 0.28, -0.095), 0.07, 0.035, k=0.025, col=side)
    s.ell(H(0, 0.378, -0.024), (0.066, 0.02, 0.054), H.M @ rot(x=12), k=0.018, col=pink)
    s.ell(H(0.024, 0.398, -0.024), (0.0125, 0.013, 0.0165), H.M, k=0.006, mode="-", sym=True)
    s.ell(H(0.05, 0.27, -0.065), (0.034, 0.05, 0.026), H.M, k=0.03, col=pink, sym=True)
    s.cone(H(0.035, 0.07, 0.09), H(0.095, 0.045, 0.085), 0.026, 0.026, k=0.03, col=side, sym=True)
    eye = V(0.096, 0.108, 0.036)
    s.ell(H(*eye), (0.018, 0.022, 0.016), H.M, k=0.012, mode="-", sym=True)
    for a in (0.18, 0.225, 0.27):  # wrinkles over the snout
        s.cone(H(-0.04, a, 0.052 - (a - 0.18) * 0.25), H(0.04, a, 0.052 - (a - 0.18) * 0.25), 0.006, k=0.012, mode="-")
    # Lop ears that hang forward beside the eyes.
    for pts, rr, mode, k in ((((0.085, -0.04, 0.095), (0.16, -0.01, 0.13), (0.215, 0.055, 0.085), (0.22, 0.11, 0.0)), (0.036, 0.07, 0.066, 0.01), "+", 0.02),
                             (((0.115, 0.0, 0.09), (0.16, 0.025, 0.095), (0.2, 0.065, 0.055)), (0.012, 0.045, 0.02), "-", 0.01)):
        s.chain([tuple(H(*p)) for p in pts], list(rr), k=k, col=side if mode == "+" else None, sym=True, mode=mode, squash=((0.62, -0.05, 0.78), 0.2))
    s.box(H(-0.225, 0.13, 0.03), (0.03, 0.03, 0.014), rot(y=30), k=0.004, mode="-")  # a bite out of one
    hoofed(s, c, (0.105, 0.064, 0.044, 0.035, 0.036), (0.135, 0.076, 0.045, 0.036, 0.036), 0.058, 0.115, side, hf)
    s.chain([(0, 0.76, 0.75), (0.012, 0.86, 0.7), (0.025, 0.905, 0.6), (0.028, 0.915, 0.5)], [0.026, 0.017, 0.013, 0.01], k=0.02, col=side)
    s.disp(lambda P: (fbm(P, 16, 3) - 0.5) * 0.013)

    def band(P, n):
        q = P[:, 1] + 0.12 * (P[:, 2] - 0.6) + (n - 0.5) * 0.12
        return ss(-0.56, -0.5, q) * ss(-0.2, -0.27, q)

    def paint(P, N, C_):
        n, y, z = fbm(P, 7, 3), P[:, 1], P[:, 2]
        f = H.loc(P)
        hd = (y < -0.72) & (f[:, 1] > 0.02)
        C_ = mix(C_, coal, ss(0.62, 0.85, z + (n - 0.5) * 0.2) * 0.75)
        C_ = mix(C_, saddle, band(P, n) * (z > 0.2) * 0.92)
        C_ = mix(C_, rgb("#6b5a50"), hd * ss(0.12, 0.3, f[:, 1] + (n - 0.5) * 0.1) * 0.6)
        C_ = mix(C_, pink, hd * ss(0.345, 0.365, f[:, 1]))
        C_ = mix(C_, DARK, hd * eye_mask(f, eye, 0.019, 0.036))
        C_ = mix(C_, DARK, hd * ss(0.013, 0.004, np.abs(f[:, 2] + 0.082 - 0.05 * (f[:, 1] - 0.2))) * (f[:, 1] > 0.1) * 0.75)
        C_ = mix(C_, mud, ss(0.5, 0.2, z + (n - 0.5) * 0.35) * 0.85)
        C_ = mix(C_, mud * 1.15, ss(0.56, 0.7, noise(P, 7, 9)) * ss(0.85, 0.5, z) * 0.7)  # it has lain in it
        C_ = np.where((z < 0.055)[:, None], hf, C_)
        return C_ * (0.75 + 0.5 * n)[:, None]
    ob = S.body("hog", s, mat("fur"), 0.0125, 17000, paint, uv=4, along=lambda q: q[:, 2] > 0.4)
    sleek(ob, 4, H, 0.02, lambda q: q[:, 1] < -0.76, 9, -0.03, 0.1)

    def region(P, N):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        f = H.loc(P)
        mane = ss(0.1, -0.4, y)
        L, W = 0.075 + 0.035 * mane, 0.022 + 0.006 * mane
        L = np.where(z < 0.36, 0, L)
        L = np.where((f[:, 1] > 0.0) & (y < -0.7), np.where((f[:, 2] < -0.02) & (f[:, 1] < 0.12) & (x > 0.06) & (x < 0.15), 0.06, 0), L)
        L = np.where((x > 0.1) & (f[:, 2] > 0.02) & (f[:, 1] > -0.06), 0, L)
        return np.where((y > 0.8), 0, L), W

    def flow(P, N):
        d = C.backflow(0.45, 0.1)(P, N)
        d[P[:, 2] < 0.5] = (0, 0.5, -1)
        return d
    fr = S.fur("coat", ob, s, mat("fur"), flow, region, rng, tries=20000, split=2, stations=4, spacing=0.66, lift=0.2, uv=6, tip=1.9, root=0.75, curl=0.17)
    ridge = lambda P, N: (np.abs(P[:, 0]) < 0.06) & (N[:, 2] > 0.4) & (P[:, 1] < 0.5) & (P[:, 1] > -0.86)  # noqa: E731
    crest = S.fur("crest", ob, s, mat("fur"), flow, lambda P, N: (np.where(ridge(P, N), 0.2 - 0.1 * ss(-0.35, 0.45, P[:, 1]), 0), 0.023), rng, tries=26000, stations=4, spacing=0.36, lift=0.75, tip=2.3, root=0.8, uv=6, curl=0.22)
    rim = guard(ob, s, flow, lambda P, N: (N[:, 2] > -0.2) & (P[:, 2] > 0.5) & (P[:, 1] > -0.78) & (P[:, 1] < 0.72), rng, 0.12, 0.011, [saddle * 0.9, saddle * 0.6, ASH * 0.6], 1.6, 0.4)
    rt = [V(0.028, 0.915, rng.uniform(0.49, 0.55)) for _ in range(14)]
    tuft = locks_on("tuft", rt, [V(rng.normal(0, 0.25), rng.normal(0, 0.25), -1) for _ in rt], 0.13, 0.016, rng.normal(0, 1, (14, 3)), coal, side * 1.6, rng)
    tusks = []
    for sx in (-1, 1):
        a = H(sx * 0.05, 0.265, -0.085)
        tusks.append(([a, a + V(sx * 0.052, -0.03, 0.016), a + V(sx * 0.08, -0.04, 0.075), a + V(sx * 0.07, -0.012, 0.145)], [0.0165, 0.0155, 0.0115, 0.001], BONE0, BONE1 * 0.85))
        a = H(sx * 0.052, 0.22, -0.045)
        tusks.append(([a, a + V(sx * 0.036, -0.016, 0.01), a + V(sx * 0.054, -0.01, 0.05)], [0.012, 0.0105, 0.001], BONE0, BONE1 * 0.85))
    return [ob, fr, crest, rim, tuft, S.spikes("tusks", tusks, mat("bone"), 8, 4), *gaze([(H(sx * 0.092, 0.109, 0.038), H.d * 0.5 + V(sx, 0, 0.45), 0.024, rgb("#8a4a2c")) for sx in (-1, 1)])]


# ------------------------------------------------------------------ goat

def black_goat():
    rng = np.random.default_rng(441)
    coal, side, brown, pale, hf = rgb("#131416"), rgb("#242325"), rgb("#443c36"), rgb("#76726b"), rgb("#1c1c1d")
    c, s, H = GR.GOAT, Sdf(), Frame((0, -0.66, 1.2), (0, -0.74, -0.67))
    s.ell((0, -0.2, 0.75), (0.142, 0.26, 0.205), rot(x=-5), k=0.08, col=side)
    s.chain([(0, -0.05, 0.735), (0, 0.17, 0.72), (0, 0.38, 0.78)], [0.166, 0.172, 0.142], k=0.09, col=side)
    s.ell((0, -0.24, 0.925), (0.05, 0.19, 0.06), k=0.08, col=side)
    s.chain([(0, -0.1, 0.89), (0, 0.18, 0.88), (0, 0.44, 0.9)], [0.05, 0.05, 0.06], k=0.1, col=side)
    s.ell((0.075, 0.41, 0.74), (0.07, 0.14, 0.17), rot(x=10), k=0.06, col=side, sym=True)
    s.ell((0.08, -0.3, 0.76), (0.055, 0.11, 0.17), rot(x=-12), k=0.06, col=side, sym=True)
    s.chain([(0, -0.35, 0.86), (0, -0.48, 0.99), (0, -0.62, 1.15)], [0.135, 0.096, 0.07], k=0.06, col=side, squash=(X, 0.84))
    # Head: a long straight wedge, deep jaw, narrow lips.
    s.ell(H(0, 0, 0), (0.055, 0.075, 0.056), H.M, k=0.03, col=side)
    s.ell(H(0.03, 0.035, -0.034), (0.026, 0.068, 0.038), H.M, k=0.03, col=side, sym=True)
    s.cone(H(0, 0.04, 0.008), H(0, 0.215, -0.004), 0.044, 0.027, k=0.03, col=side)
    s.cone(H(0, 0.05, -0.04), H(0, 0.205, -0.03), 0.032, 0.02, k=0.015, col=side)
    s.ell(H(0, 0.235, -0.006), (0.0265, 0.019, 0.021), H.M, k=0.01, col=coal)
    s.ell(H(0.0135, 0.247, 0.0), (0.0065, 0.006, 0.004), H.M @ rot(z=30), k=0.003, mode="-", sym=True)
    s.box(H(0, 0.22, -0.0235), (0.04, 0.05, 0.0016), H.M, k=0.003, round=0.0005, mode="-")
    s.cone(H(0.03, 0.03, 0.043), H(0.052, 0.082, 0.03), 0.012, 0.01, k=0.018, col=side, sym=True)
    eye = V(0.0475, 0.068, 0.014)
    s.ell(H(*eye), (0.0135, 0.0185, 0.0135), H.M, k=0.008, mode="-", sym=True)
    for pts, rr, mode, k in ((((0.045, -0.02, 0.015), (0.1, -0.02, 0.012), (0.175, 0.0, -0.035)), (0.017, 0.033, 0.004), "+", 0.012),
                             (((0.062, -0.005, 0.014), (0.105, 0.0, 0.01), (0.16, 0.014, -0.026)), (0.006, 0.02, 0.002), "-", 0.005)):
        s.chain([tuple(H(*p)) for p in pts], list(rr), k=k, col=side if mode == "+" else None, sym=True, mode=mode, squash=((0.12, 0.45, 0.88), 0.36))
    hoofed(s, c, (0.062, 0.041, 0.032, 0.0225, 0.026), (0.1, 0.06, 0.032, 0.0245, 0.026), 0.045, 0.115, side, hf)
    s.chain([(0, 0.51, 0.9), (0, 0.575, 0.945), (0, 0.63, 1.0)], [0.028, 0.024, 0.008], k=0.02, col=side)
    s.disp(lambda P: (fbm(P, 18, 3) - 0.5) * 0.006)

    def paint(P, N, C_):
        n, y, z = fbm(P, 9, 3), P[:, 1], P[:, 2]
        f = H.loc(P)
        hd = (y < -0.6) & (f[:, 1] > 0.0)
        C_ = mix(C_, brown, ss(0.45, 0.65, noise(P, 5, 3)) * (z > 0.45) * ~hd * 0.5)
        C_ = mix(C_, coal, ss(0.5, 0.2, z + (n - 0.5) * 0.1) * 0.7)
        C_ = mix(C_, coal, hd * ss(0.03, 0.0, np.abs(f[:, 0])) * (f[:, 2] > 0) * 0.6)
        stripe = hd * eye_mask(f, V(0.036, 0.1, 0.034), 0.006, 0.02)
        C_ = mix(C_, pale, stripe * 0.75)  # the pale line from the horn down the face
        C_ = mix(C_, pale, hd * ss(0.2, 0.225, f[:, 1] + (n - 0.5) * 0.02) * 0.45)
        C_ = mix(C_, pale, hd * eye_mask(f, eye, 0.02, 0.029) * 0.7)
        C_ = mix(C_, DARK, hd * eye_mask(f, eye, 0.0145, 0.02))
        C_ = np.where((z < 0.045)[:, None], hf, C_)
        return C_ * (0.78 + 0.44 * n)[:, None]
    ob = S.body("goat", s, mat("fur"), 0.0085, 15000, paint, uv=5, along=lambda q: (q[:, 2] > 0.6) & (q[:, 1] > -0.4))
    sleek(ob, 5, H, 0.0, lambda q: q[:, 1] < -0.62, 0.05, -0.01, 0.07)

    def region(P, N):
        y, z = P[:, 1], P[:, 2]
        f = H.loc(P)
        neck = ss(-0.32, -0.45, y)
        L = 0.1 + 0.035 * neck + 0.03 * ss(0.85, 0.65, z)
        hd = (f[:, 1] > -0.04) & (y < -0.58)
        L = np.where(hd, np.where((f[:, 2] < -0.02) & (f[:, 1] < 0.09), 0.06, 0), L)
        L = np.where(z < np.where(y < 0, 0.38, 0.46), 0, L)
        return np.where((y > 0.5) & (z > 0.84), 0.1, L), 0.026

    def flow(P, N):
        d = C.backflow(0.9, 0.2)(P, N)
        d[P[:, 2] < 0.74] = (0, 0.2, -1)
        d[P[:, 1] < -0.36] = (0, 0.25, -1)
        d[P[:, 1] > 0.5] = (0, 0.7, 0.9)
        return d
    fr = S.fur("coat", ob, s, mat("fur"), flow, region, rng, tries=20000, split=2, stations=4, spacing=0.56, lift=0.12, uv=6, tip=2.0, root=0.8, curl=0.15)
    recolour(fr, lambda P, q: shade(q, pale, ss(0.56, 0.68, noise(P, 9, 6)) * ss(0.7, 0.95, P[:, 2]) * 0.35))
    rim = guard(ob, s, flow, lambda P, N: (P[:, 2] > 0.6) & (P[:, 1] > -0.55) & (P[:, 1] < 0.5), rng, 0.14, 0.0105, [ASH * 0.75, ASH * 0.42, brown * 1.3], 1.5, 0.28)
    # Long hair: the skirt, the parting along the back, the beard, the forelock.
    rt, dr, ln, wd = [], [], [], []

    def lock(p, d, l, w):
        rt.append(p), dr.append(d), ln.append(l), wd.append(w)
    for sx in (-1, 1):
        for _ in range(115):
            y = rng.uniform(-0.44, 0.5)
            p = S.hit(s, (0, y, rng.uniform(0.6, 0.76)), (sx, 0, -0.15), 0.5)
            lock(p - V(sx * 0.01, 0, 0), V(sx * 0.2, rng.normal(0.06, 0.1), -1), (0.29 + 0.05 * math.sin(y * 9)) * rng.uniform(0.7, 1.15), rng.uniform(0.024, 0.036))
    for _ in range(26):
        x = rng.normal(0, 0.05)
        lock(S.hit(s, (x, rng.uniform(-0.56, -0.38), 0.9), (0, -0.7, -0.5), 0.4), V(x * 2, 0.1, -1), 0.24, 0.032)
    ln, dr = np.array(ln), np.array(dr)
    k = rng.uniform(0.6, 1.25, (len(rt), 1))
    skirt = locks_on("skirt", rt, dr, ln, np.array(wd), dr * V(1, 1, 0) * 3 + np.array(rt) * V(3, 0, 0) + V(0, -0.05, 0.1), rgb("#19191b") * k, rgb("#4f4a46") * k, rng, (0.05, 0.04, -0.1), 4, uv=5, wave_=0.05)
    rt = [S.hit(s, H(rng.normal(0, 0.012), rng.uniform(0.12, 0.2), -0.03), -H.u, 0.2) + H.u * 0.008 for _ in range(34)]
    beard = locks_on("beard", rt, [V(rng.normal(0, 0.1), rng.uniform(0.0, 0.25), -1) for _ in rt], 0.2, 0.017, rng.normal(0, 1, (34, 3)) * V(1, 0.5, 0) + V(0, -0.8, 0), side, pale * 0.9, rng, (0.05, 0.12, -0.1), 4, uv=6, wave_=0.06)
    rt = [S.hit(s, H(rng.uniform(-0.022, 0.022), rng.uniform(-0.035, 0.015), 0.0), H.u, 0.2) - H.u * 0.006 for _ in range(26)]
    fore = tresses("forelock", mat("fur"), rt, np.array([H.d * 1.0 + H.u * rng.uniform(0.15, 0.4) + V(rng.normal(0, 0.22), 0, 0) for _ in rt]), -H.u * 0.25, 0.1, 0.017, H.u, coal * 1.3, brown * 1.3, rng, s, uv=6, stations=3, strand=False)
    # Horns: up, back over the neck and out.
    hs = []
    for sx in (-1, 1):
        b = H(sx * 0.027, -0.012, 0.03)
        p = [b, b + V(sx * 0.03, -0.005, 0.12), b + V(sx * 0.07, 0.085, 0.27), b + V(sx * 0.13, 0.25, 0.35), b + V(sx * 0.215, 0.42, 0.315), b + V(sx * 0.29, 0.51, 0.24)]
        hs.append(horn(p, [0.034, 0.032, 0.028, 0.022, 0.013, 0.002], 17, rgb("#2c2a27"), rgb("#6d675c"), V(sx, 0, 0), 0.7, name="horn%d" % (sx > 0)))
    e = slit_eyes([(H(sx * 0.0415, 0.068, 0.0145), H.d * 0.25 + V(sx, 0, 0.25), 0.015) for sx in (-1, 1)], rgb("#857a48"), rgb("#2e2916"))
    return [ob, fr, rim, skirt, beard, fore, *hs, e]


# ------------------------------------------------------------------ hound

def gaunt_hound():
    rng = np.random.default_rng(451)
    back, side, pale, dark = rgb("#2e2b29"), rgb("#5b544b"), rgb("#8b8274"), rgb("#201e1e")
    c, s, claws, H = GR.HOUND, Sdf(), [], Frame((0, -0.82, 1.025), (0, -0.95, -0.31))
    s.ell((0, -0.25, 0.765), (0.103, 0.275, 0.195), rot(x=-8), k=0.07, col=side)
    s.chain([(0, -0.08, 0.83), (0, 0.16, 0.88), (0, 0.42, 0.84)], [0.108, 0.064, 0.082], k=0.08, col=side)
    s.chain([(0, -0.38, 0.93), (0, -0.1, 0.945), (0, 0.18, 0.95), (0, 0.42, 0.905)], [0.028, 0.02, 0.02, 0.028], k=0.05, col=back)
    for y in np.linspace(-0.3, 0.36, 12):  # the spine can be counted
        s.ell((0, y, 0.945 + 0.028 * math.sin((y + 0.4) * 3.2)), (0.011, 0.014, 0.012), k=0.014, col=back)
    s.ell((0.045, 0.4, 0.885), (0.021, 0.055, 0.026), rot(x=-12), k=0.03, col=side, sym=True)
    s.ell((0.056, 0.43, 0.76), (0.05, 0.13, 0.15), rot(x=8), k=0.05, col=side, sym=True)
    s.ell((0.066, -0.35, 0.83), (0.026, 0.06, 0.13), rot(x=-22), k=0.04, col=side, sym=True)
    s.chain([(0, -0.4, 0.87), (0, -0.58, 0.94), (0, -0.77, 1.01)], [0.115, 0.08, 0.066], k=0.06, col=side)
    eye = dog_head(s, H, side, back, pale, 0.88, 1.12, 0.92, gape=6)
    # Ears: one folds over, of the other only a rag is left.
    s.chain([tuple(H(0.045, -0.03, 0.04)), tuple(H(0.075, -0.06, 0.082)), tuple(H(0.112, -0.03, 0.062)), tuple(H(0.128, 0.0, 0.015))], [0.02, 0.029, 0.026, 0.005], k=0.014, col=back, squash=((0.4, 0.3, 0.85), 0.32))
    s.chain([tuple(H(-0.045, -0.03, 0.04)), tuple(H(-0.074, -0.066, 0.085)), tuple(H(-0.1, -0.075, 0.1))], [0.02, 0.026, 0.009], k=0.014, col=back, squash=((-0.4, 0.3, 0.85), 0.32))
    s.box(H(-0.098, -0.05, 0.085), (0.014, 0.012, 0.03), rot(y=20), k=0.003, mode="-")
    pawed(s, claws, c, (0.062, 0.042, 0.03, 0.025), (0.098, 0.055, 0.03, 0.0245), 0.054, side, side)
    s.chain([(0, 0.53, 0.85), (0, 0.61, 0.74), (0.0, 0.69, 0.585), (0.008, 0.76, 0.43), (0.01, 0.8, 0.33)], [0.03, 0.023, 0.018, 0.013, 0.007], k=0.03, col=side)
    ribs(s, -0.33, 0.13, 8, 0.8, 0.13, 0.013, 0.045)
    s.disp(lambda P: 0.016 * np.exp(-(((P[..., 1] - 0.27) / 0.07) ** 2 + ((P[..., 2] - 0.85) / 0.05) ** 2)) * (np.abs(P[..., 0]) > 0.025))
    s.disp(lambda P: (fbm(P, 22, 3) - 0.5) * 0.005)

    def paint(P, N, C_):
        n, y, z = fbm(P, 9, 3), P[:, 1], P[:, 2]
        f = H.loc(P)
        face = (f[:, 1] > 0.0) & (y < -0.78)
        C_ = mix(C_, back, ss(0.8, 0.95, z + (n - 0.5) * 0.14) * ~face * 0.85)
        bars = ss(0.15, 0.6, np.sin(y * 62 + z * 14 + 7 * fbm(P, 5, 2))) * ss(0.5, 0.68, z) * ~face * (y > -0.6)
        C_ = mix(C_, dark, bars * 0.5)  # brindle
        C_ = mix(C_, pale, ss(0.0, -0.75, N[:, 2]) * (z > 0.5) * ~face * 0.7)
        C_ = mix(C_, pale, ss(-0.2, -0.8, N[:, 1]) * (y < -0.35) * (z > 0.6) * ~face * 0.45)
        C_ = mix(C_, dark, ss(0.4, 0.1, z + (n - 0.5) * 0.1) * 0.55)
        fc = dog_face(C_, f, N, H, n, back, pale, 0.88, 1.12, 0.92)
        C_ = np.where(face[:, None], fc, C_)
        for a, b, r in ((V(0.13, -0.18, 0.86), V(0.13, -0.07, 0.74), 0.011), (V(0.13, -0.13, 0.88), V(0.13, -0.03, 0.77), 0.009), (V(-0.13, 0.36, 0.86), V(-0.13, 0.44, 0.7), 0.012)):  # old scars, bare skin
            ab = b - a
            t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
            d = np.linalg.norm((P - a - t[:, None] * ab) * V(0.35, 1, 1), axis=1)
            C_ = mix(C_, rgb("#6b5550"), ss(r, r * 0.4, d) * 0.85)
        return C_ * (0.8 + 0.4 * n)[:, None]
    ob = S.body("hound", s, mat("fur"), 0.0085, 17000, paint, uv=4.5, along=lambda q: q[:, 2] > 0.58)
    sleek(ob, 4.5, H, -0.05, lambda q: q[:, 1] < -0.8, 0.06, -0.015, 0.05)

    def region(P, N):
        y, z = P[:, 1], P[:, 2]
        f = H.loc(P)
        hd = (f[:, 1] > -0.045) & (y < -0.74)
        flank = (z > 0.68) & (z < 0.9) & (y > -0.3) & (y < 0.2) & (np.abs(N[:, 0]) > 0.5)  # ribs stay bare
        L = np.where(flank, 0, 0.05)
        L = np.where((y < -0.4) & (z > 0.75), 0.06, L)
        L = np.where((N[:, 2] > 0.6) & (z > 0.85), 0.065, L)
        L = np.where(z < np.where(y > 0.15, 0.36, 0.42), 0, L)
        jaw = hd & (f[:, 2] < -0.02) & (f[:, 1] > 0.02) & (f[:, 1] < 0.21) & (N @ H.u < 0.1)
        brow = hd & (f[:, 1] > 0.045) & (f[:, 1] < 0.09) & (f[:, 2] > 0.035) & (np.abs(f[:, 0]) > 0.012)
        L = np.where(hd, np.where(jaw, 0.036, np.where(brow, 0.034, 0)), L)
        tl = (y > 0.58) & (z < 0.82) & (np.abs(P[:, 0]) < 0.05)
        return np.where(tl, 0.055, L), np.where(hd, 0.011, 0.0165)

    def flow(P, N):
        d = C.backflow(0.45, 0.1)(P, N)
        d[P[:, 2] < 0.66] = (0, 0.35, -1)
        d[(P[:, 1] < -0.4) & (P[:, 2] < 0.95)] = (0, 0.5, -1)
        d[(P[:, 1] > 0.58) & (P[:, 2] < 0.82)] = (0.0, 0.5, -1)
        f = H.loc(P)
        d[(f[:, 1] > 0.0) & (P[:, 1] < -0.8)] = V(0, 0.25, -1)
        b = (f[:, 1] > 0.045) & (f[:, 2] > 0.03) & (P[:, 1] < -0.8)
        d[b] = H.d + V(0, 0, -0.1)
        return d
    p, ax = V(0, -0.62, 0.953), nrm(V(0, -0.93, 0.37))
    region, open_ = bare(region, p, ax, -0.02, 0.055, 0.14)
    fr = S.fur("coat", ob, s, mat("fur"), flow, region, rng, tries=24000, split=2, stations=4, spacing=0.82, lift=0.34, uv=6, tip=1.7, root=0.85, curl=0.32)
    rim = guard(ob, s, flow, lambda P, N: open_(P) & (P[:, 2] > 0.5) & (P[:, 1] > -0.76) & (N[:, 2] > 0.1), rng, 0.075, 0.0085, [ASH * 0.8, ASH * 0.5, pale], 1.4, 0.5)
    # The collar of whoever it belonged to: torn through, the end hangs, a ring and two links of the lead.
    col = strap("collar", "leather", p, ax, 0.092, 0.099, 0.021, 0.006, rgb("#33241a"), rgb("#5c4531"), wob=0.004, on=s)
    low = p - V(0, 0.034, 0.092)
    tongue = S.spikes("tongue", [([low + V(0.02, 0, 0.004), low + V(0.045, -0.02, -0.03), low + V(0.05, -0.016, -0.085), low + V(0.035, -0.014, -0.125)], [0.012, 0.0135, 0.012, 0.007], rgb("#33241a"), rgb("#54402e"))], mat("leather"), 6, 3)
    ring = links("ring", [low + V(0, -0.006, -0.008), low + V(0, -0.006, -0.05), low + V(0.0, -0.004, -0.085)], 0.02, 0.0042, RUST0 * 1.3, RUST1, rng, 9, 4)
    studs = [(S.hit(s, p, X * math.cos(a) + nrm(np.cross(ax, X)) * math.sin(a), 0.3) * 1.0 + nrm(X * math.cos(a) + nrm(np.cross(ax, X)) * math.sin(a)) * 0.0085, 0.0065, RUST1 * 1.2) for a in np.linspace(0, math.tau, 13)[:-1]]
    return [ob, fr, rim, col, tongue, ring, S.eyes("studs", studs, mat("rust"), 6), S.spikes("claws", claws + dog_teeth(H, 0.88, 1.12, 0.92), mat("bone"), 6, 2),
            *gaze([(H(sx * (eye[0] - 0.0015), eye[1], eye[2] + 0.004), H.d * 0.5 + V(sx, 0, 0.45), 0.0148, rgb("#94794a")) for sx in (-1, 1)])]


# ------------------------------------------------------------------ black dog

def black_shuck():
    rng = np.random.default_rng(461)
    coal, side, ash, dark = rgb("#0f1012"), rgb("#202124"), rgb("#626462"), rgb("#0e0f10")
    c, s, claws, H = GR.SHUCK, Sdf(), [], Frame((0, -0.92, 0.985), (0, -0.94, -0.34))
    s.ell((0, -0.27, 0.77), (0.158, 0.3, 0.215), rot(x=-5), k=0.08, col=side)
    s.chain([(0, -0.1, 0.8), (0, 0.18, 0.82), (0, 0.45, 0.82)], [0.17, 0.132, 0.135], k=0.09, col=side)
    s.ell((0, -0.38, 0.955), (0.1, 0.2, 0.1), k=0.1, col=side)
    s.ell((0.08, 0.44, 0.75), (0.077, 0.165, 0.175), rot(x=8), k=0.06, col=side, sym=True)
    s.ell((0.105, -0.38, 0.78), (0.055, 0.11, 0.17), rot(x=-15), k=0.07, col=side, sym=True)
    s.chain([(0, -0.44, 0.9), (0, -0.65, 0.95), (0, -0.84, 0.98)], [0.18, 0.145, 0.115], k=0.07, col=side)
    w, l, h = 1.5, 1.08, 1.4
    eye = dog_head(s, H, side, coal, side, w, l, h, gape=13, flews=1.35)
    s.chain([tuple(H(0.075, -0.04, 0.06)), tuple(H(0.115, -0.07, 0.085)), tuple(H(0.16, -0.05, 0.03)), tuple(H(0.168, -0.015, -0.055))], [0.029, 0.04, 0.038, 0.007], k=0.02, col=coal, sym=True, squash=((0.75, 0.2, 0.62), 0.32))
    s.cone(H(0.018, 0.09, 0.062), H(0.085, 0.062, 0.05), 0.017, 0.021, k=0.018, col=coal, sym=True)  # brows that press on the eyes
    for a in (0.15, 0.175, 0.2):  # the lip is drawn up
        s.chain([tuple(H(0.012, a + 0.012, 0.045)), tuple(H(0.04, a, 0.02)), tuple(H(0.05, a - 0.012, -0.01))], [0.004, 0.0055, 0.003], k=0.012, mode="-", sym=True)
    pawed(s, claws, c, (0.09, 0.066, 0.05, 0.041), (0.13, 0.083, 0.046, 0.039), 0.078, side, side, 1.25)
    s.chain([(0, 0.57, 0.87), (0, 0.68, 0.81), (0.005, 0.785, 0.66), (0.015, 0.84, 0.48)], [0.046, 0.05, 0.043, 0.014], k=0.04, col=side)
    s.disp(lambda P: (fbm(P, 18, 3) - 0.5) * 0.008)

    def paint(P, N, C_):
        n, y, z = fbm(P, 8, 3), P[:, 1], P[:, 2]
        f = H.loc(P)
        face = (f[:, 1] > 0.0) & (y < -0.86)
        C_ = mix(C_, coal, ss(0.75, 0.95, z + (n - 0.5) * 0.16) * ~face * 0.7)
        C_ = mix(C_, ash, ss(0.52, 0.7, noise(P, 6, 4)) * (z > 0.5) * ~face * 0.3)
        C_ = mix(C_, dark, ss(0.45, 0.15, z) * 0.5)
        fc = dog_face(C_, f, N, H, n, coal, ash * 0.7, w, l, h, 0.45)
        fc = mix(fc, ash, ss(0.13, 0.21, f[:, 1]) * ss(-0.02, 0.02, f[:, 2]) * ss(0.236, 0.225, f[:, 1]) * 0.35)  # an old dog's grey muzzle
        C_ = np.where(face[:, None], fc, C_)
        return C_ * (0.78 + 0.44 * n)[:, None]
    ob = S.body("shuck", s, mat("fur"), 0.0095, 17000, paint, uv=4.0, along=lambda q: q[:, 2] > 0.58)
    sleek(ob, 4, H, -0.05, lambda q: q[:, 1] < -0.88, 0.075, -0.015, 0.05)

    def region(P, N):
        y, z = P[:, 1], P[:, 2]
        f = H.loc(P)
        ruff = ss(-0.2, -0.45, y) * ss(0.5, 0.72, z)
        L, W = 0.115 + 0.055 * ruff, 0.031 + 0.01 * ruff
        L = np.where(z < 0.55, 0.095, L)
        L = np.where(z < 0.24, 0, L)
        L = np.where((y < 0) & (z < 0.4) & (N[:, 1] < 0.2), 0, L)  # hair only behind the forelegs
        hd = (f[:, 1] > -0.045) & (y < -0.84)
        ck = hd & (f[:, 1] < 0.055) & (np.abs(P[:, 0]) > 0.06) & (f[:, 2] < 0.03)
        ear = (np.abs(f[:, 0]) > 0.085) & (f[:, 1] < 0.02) & (f[:, 1] > -0.1) & (f[:, 2] > -0.05)
        brow = hd & (f[:, 1] < 0.075) & (f[:, 2] > 0.045)
        L = np.where(hd, np.where(ck, 0.1, np.where(brow, 0.055, 0)), L)
        L = np.where(ear, 0.07, L)
        tl = (y > 0.62) & (z < 0.86) & (np.abs(P[:, 0]) < 0.08)
        return np.where(tl, 0.17, L), np.where(tl, 0.034, np.where(hd | ear, 0.022, W))

    def flow(P, N):
        d = C.backflow(0.6, 0.2)(P, N)
        d[P[:, 2] < 0.72] = (0, 0.35, -1)
        d[(P[:, 1] < -0.4) & (P[:, 2] < 0.98)] = (0, 0.45, -1)
        d[(P[:, 1] > 0.62) & (P[:, 2] < 0.86)] = (0.0, 0.35, -1)
        f = H.loc(P)
        d[(np.abs(f[:, 0]) > 0.085) & (P[:, 1] < -0.8)] = (0, 0.1, -1)
        return d
    p, ax = V(0, -0.71, 0.95), nrm(V(0, -0.97, 0.22))
    region, open_ = bare(region, p, ax, -0.03, 0.085, 0.24)
    fr = S.fur("coat", ob, s, mat("fur"), flow, region, rng, tries=24000, split=2, stations=4, spacing=0.54, lift=0.2, uv=5, tip=2.1, root=0.75, curl=0.2)
    recolour(fr, lambda P, q: shade(q, ash, ss(0.55, 0.68, noise(P, 8, 6)) * ss(0.55, 0.9, P[:, 2]) * 0.4))
    # Hackles from the nape to the loins, and the rim of grey.
    rt, dr, ln = [], [], []
    for _ in range(170):
        y0 = lerp(-0.82, 0.3, rng.random() ** 1.1)
        x0 = rng.normal(0, 0.035)
        if -0.83 < y0 < -0.68:
            continue
        rt.append(S.hit(s, (x0, y0, 0.8), (0, -0.25 if y0 < -0.5 else 0, 1), 0.5) - V(0, 0, 0.012))
        t = ss(-0.8, 0.3, y0)
        dr.append(V(x0 * 9 + rng.normal(0, 0.25), 0.9, 0.75 - 0.35 * t))
        ln.append((0.21 - 0.09 * t) * rng.uniform(0.7, 1.2))
    k = np.where(rng.random((len(rt), 1)) < 0.25, 2.3, 1.0)
    hack = locks_on("hackles", rt, dr, ln, 0.024, np.array(dr) * V(1, 0, 0) + V(0, -0.3, 0.8), coal, side * 1.5 * k, rng, (0, 0.1, -0.35), 4, uv=5)
    rim = guard(ob, s, flow, lambda P, N: open_(P) & (P[:, 2] > 0.45) & (P[:, 1] > -0.84) & (N[:, 2] > -0.3), rng, 0.17, 0.0115, [ASH * 0.8, ASH * 0.45, ash], 1.35, 0.42)
    beard = [S.hit(s, H(rng.normal(0, 0.02), rng.uniform(0.05, 0.2), -0.08), -H.u, 0.25) + H.u * 0.006 for _ in range(26)]
    beard = locks_on("beard", beard, [V(rng.normal(0, 0.2), 0.45, -1) for _ in beard], 0.075, 0.014, V(0, -1, 0), coal * 1.4, ash * 0.8, rng, uv=6)
    # The collar and what is left of the chain it broke.
    col = strap("collar", "rust", p, ax, 0.166, 0.176, 0.034, 0.011, RUST0 * 1.3, RUST1 * 1.3, seg=26, on=s)
    spk = []
    for a in np.linspace(0, math.tau, 11)[:-1] + 0.3:
        o = nrm(X * math.cos(a) + nrm(np.cross(ax, X)) * math.sin(a))
        q = S.hit(s, p, o, 0.4) + o * 0.012
        spk.append(([q, q + o * 0.03, q + o * 0.052], [0.011, 0.007, 0.0008], RUST0 * 1.3, RUST1 * 1.3))
    pts = GR.SHUCK["chains"]["chain"][1]
    path = [pts[0], lerp(V(*pts[0]), V(*pts[1]), 0.5) + V(0, 0.0, -0.03), pts[1], lerp(V(*pts[1]), V(*pts[2]), 0.55) + V(0, 0, -0.06), pts[2], lerp(V(*pts[2]), V(*pts[3]), 0.5) + V(-0.05, 0, 0), pts[3], lerp(V(*pts[3]), V(*pts[4]), 0.5) + V(0.05, 0, 0), pts[4]]
    ch = links("chain", path, 0.024, 0.0066, RUST0 * 1.5, RUST1 * 1.25, rng, 8, 4)
    parts = [ob, fr, hack, rim, beard, col, keep(S.spikes("prongs", spk, mat("rust"), 5, 1)), ch, S.spikes("claws", claws + dog_teeth(H, w, l, h, 1.35), mat("bone"), 6, 2),
             *gaze([(H(sx * (eye[0] - 0.002), eye[1], eye[2] + 0.004), H.d * 0.55 + V(sx, 0, 0.45), 0.0205, rgb("#8fb58a")) for sx in (-1, 1)], 0.5)]
    warp(parts, lambda P: np.concatenate([P[:, :2], np.maximum(P[:, 2:], -0.003)], 1) * GR.SHUCK_K)
    return parts


# ------------------------------------------------------------------ bull

def bramble_bull():
    rng = np.random.default_rng(471)
    coal, side, brown, steam, dark, hf = rgb("#0f0f11"), rgb("#1c1b1e"), rgb("#2c2523"), rgb("#5f5e5c"), rgb("#101113"), rgb("#1a1a1c")
    c, s, H = GR.BULL, Sdf(), Frame((0, -1.33, 1.25), (0, -0.66, -0.75))
    # A beast that is all forehand: hump, neck and shoulder, then a drawn-up flank.
    s.ell((0, -0.44, 1.06), (0.335, 0.46, 0.42), k=0.12, col=side)
    s.chain([(0, -0.2, 1.06), (0, 0.25, 1.08), (0, 0.72, 1.12)], [0.385, 0.33, 0.275], k=0.12, col=side, squash=(X, 0.9))
    s.ell((0, -0.58, 1.44), (0.17, 0.38, 0.2), rot(x=6), k=0.16, col=side)
    s.chain([(0, -0.3, 1.45), (0, 0.15, 1.36), (0, 0.6, 1.34), (0, 0.98, 1.33)], [0.1, 0.075, 0.08, 0.07], k=0.14, col=side)
    s.ell((0.2, -0.5, 1.1), (0.14, 0.26, 0.37), rot(x=-14), k=0.09, col=side, sym=True)
    s.ell((0.235, -0.62, 1.0), (0.09, 0.14, 0.2), rot(x=-20), k=0.06, col=side, sym=True)
    s.ell((0.13, 0.78, 1.12), (0.145, 0.26, 0.29), rot(x=8), k=0.09, col=side, sym=True)
    s.ell((0.13, 0.62, 1.33), (0.045, 0.1, 0.045), k=0.06, col=side, sym=True)
    s.chain([(0, -0.7, 1.28), (0, -0.98, 1.31), (0, -1.22, 1.25)], [0.36, 0.3, 0.205], k=0.1, col=side, squash=(X, 0.86))
    s.chain([(0, -1.22, 1.04), (0, -1.02, 0.86), (0, -0.76, 0.74), (0, -0.5, 0.72)], [0.06, 0.09, 0.09, 0.05], k=0.1, col=side, squash=(X, 0.42))  # dewlap
    for i in range(5):  # folds of the neck
        y = -0.82 - 0.085 * i
        s.chain([(0.31 - 0.03 * i, y - 0.06, 1.4), (0.33 - 0.03 * i, y, 1.22), (0.18 - 0.02 * i, y + 0.05, 1.0)], [0.004, 0.008, 0.004], k=0.05, mode="-", sym=True)
    # Head: short, broad, curly brow, wet grey muzzle.
    s.ell(H(0, 0.02, 0.0), (0.15, 0.15, 0.13), H.M, k=0.06, col=side)
    s.ell(H(0, -0.05, 0.07), (0.145, 0.075, 0.065), H.M, k=0.05, col=side)
    s.cone(H(0, 0.1, 0.0), H(0, 0.38, -0.01), 0.13, 0.092, k=0.06, col=side, squash=(X, 0.96))
    s.ell(H(0.065, 0.12, -0.09), (0.065, 0.15, 0.09), H.M, k=0.06, col=side, sym=True)
    s.cone(H(0, 0.16, -0.11), H(0, 0.39, -0.075), 0.078, 0.057, k=0.05, col=side)
    s.ell(H(0, 0.43, -0.01), (0.106, 0.062, 0.076), H.M, k=0.04, col=steam)
    s.ell(H(0, 0.445, -0.083), (0.07, 0.046, 0.035), H.M, k=0.015, col=steam)
    s.ell(H(0.062, 0.475, 0.012), (0.025, 0.028, 0.021), H.M @ rot(z=30), k=0.01, mode="-", sym=True)
    s.box(H(0, 0.465, -0.056), (0.13, 0.09, 0.0045), H.M @ rot(x=5), k=0.01, round=0.002, mode="-")
    s.cone(H(0.09, 0.09, 0.075), H(0.135, 0.17, 0.05), 0.032, 0.026, k=0.03, col=side, sym=True)
    eye = V(0.13, 0.172, 0.01)
    s.ell(H(*eye), (0.022, 0.03, 0.02), H.M, k=0.013, mode="-", sym=True)
    s.chain([tuple(H(0.135, -0.0, 0.0)), tuple(H(0.225, 0.02, -0.015)), tuple(H(0.31, 0.065, -0.05))], [0.03, 0.058, 0.012], k=0.02, col=side, sym=True, squash=((0.1, 0.5, 0.85), 0.4))
    s.chain([tuple(H(0.17, 0.02, 0.012)), tuple(H(0.225, 0.045, 0.005)), tuple(H(0.285, 0.075, -0.03))], [0.01, 0.036, 0.006], k=0.01, sym=True, mode="-", squash=((0.1, 0.5, 0.85), 0.5))
    hoofed(s, c, (0.145, 0.1, 0.073, 0.053, 0.058), (0.205, 0.125, 0.072, 0.055, 0.058), 0.112, 0.235, side, hf)
    s.ell((0, 0.42, 0.74), (0.05, 0.12, 0.05), k=0.06, col=side)
    s.chain([(0, 1.03, 1.34), (0.005, 1.13, 1.27), (0.01, 1.185, 1.05), (0.015, 1.2, 0.82), (0.02, 1.2, 0.66)], [0.042, 0.034, 0.024, 0.02, 0.02], k=0.03, col=side)
    ribs(s, -0.12, 0.42, 7, 1.1, 0.17, 0.012, 0.2)
    s.disp(lambda P: 0.03 * np.exp(-(((P[..., 1] - 0.47) / 0.1) ** 2 + ((P[..., 2] - 1.2) / 0.1) ** 2)) * (np.abs(P[..., 0]) > 0.12))
    s.disp(lambda P: 0.02 * np.exp(-((P[..., 1] + 0.24 + 0.3 * (P[..., 2] - 1.1)) / 0.05) ** 2) * ss(0.8, 0.95, P[..., 2]) * ss(1.5, 1.35, P[..., 2]) * (np.abs(P[..., 0]) > 0.15))
    s.disp(lambda P: (fbm(P, 9, 3) - 0.5) * 0.014)

    def paint(P, N, C_):
        n, y, z = fbm(P, 5, 3), P[:, 1], P[:, 2]
        f = H.loc(P)
        fc = (y < -1.25) & (f[:, 1] > 0.05)
        C_ = mix(C_, brown, ss(1.3, 1.46, z + (n - 0.5) * 0.2) * (y > -1.0) * 0.55)  # weathered rust along the back
        C_ = mix(C_, brown, ss(0.5, 0.66, noise(P, 4, 5)) * (z > 0.6) * 0.35)
        C_ = mix(C_, coal, ss(-0.3, -0.7, y + (n - 0.5) * 0.3) * ~fc * 0.4)
        for q, r_ in (((0.3, -0.56, 1.24), 0.24), ((0.2, 0.56, 1.36), 0.2), ((0.25, 0.92, 1.2), 0.2), ((0.0, -0.5, 1.62), 0.26)):  # worn on the shoulder, the hip, the rump and the hump
            C_ = mix(C_, rgb("#5a4f45"), ss(1.0, 0.35, np.linalg.norm(np.stack([np.abs(P[:, 0]), y, z], 1) - q, axis=1) / r_ + (n - 0.5) * 0.7) * ~fc * 0.6)
        C_ = mix(C_, rgb("#3f3a31"), ss(0.5, 0.15, z + (n - 0.5) * 0.3) * 0.6)  # dried mud
        C_ = mix(C_, steam, fc * ss(0.35, 0.39, f[:, 1] + (n - 0.5) * 0.04))
        C_ = mix(C_, steam, fc * ss(0.3, 0.37, f[:, 1]) * 0.4)
        C_ = mix(C_, DARK, fc * eye_mask(f, V(0.062, 0.49, 0.012), 0.018, 0.03) * 0.9)
        C_ = mix(C_, DARK, fc * (np.abs(f[:, 2] + 0.056 - 0.087 * (f[:, 1] - 0.465)) < 0.007) * ss(0.36, 0.4, f[:, 1]) * 0.8)
        C_ = mix(C_, DARK, (y < -1.1) * eye_mask(f, eye, 0.026, 0.05))
        C_ = np.where((z < 0.1)[:, None], hf, C_)
        return C_ * (0.75 + 0.5 * n)[:, None]
    ob = S.body("bull", s, mat("fur"), 0.0175, 22000, paint, uv=3.2, along=lambda q: q[:, 2] > 0.75)
    sleek(ob, 3.2, H, 0.0, lambda q: q[:, 1] < -1.2, 9, -0.03, 0.12)

    def region(P, N):
        y, z = P[:, 1], P[:, 2]
        f = H.loc(P)
        fore = ss(-0.1, -0.7, y) * ss(0.7, 0.95, z)
        L, W = 0.06 + 0.09 * fore, 0.027 + 0.018 * fore
        L = np.where(z < 0.62, 0, L)
        L = np.where((y > -0.1) & (np.abs(N[:, 0]) > 0.75) & (z < 1.25), 0, L)
        hd = (y < -1.18) & (f[:, 1] > -0.05)
        poll = hd & (f[:, 2] > 0.03) & (f[:, 1] < 0.13) & (np.abs(f[:, 0]) < 0.13)
        L = np.where(hd, np.where(poll, 0.1, np.where((f[:, 2] < -0.1) & (f[:, 1] < 0.3), 0.08, 0)), L)
        return np.where(y > 1.08, 0, L), np.where(poll, 0.036, W)

    def flow(P, N):
        d = C.backflow(0.7, 0.2)(P, N)
        d[(P[:, 1] < -0.45) & (P[:, 2] < 1.35)] = (0.0, 0.35, -1)
        f = H.loc(P)
        hd = (P[:, 1] < -1.18) & (f[:, 1] > -0.05)
        d[hd] = H.d * 0.8 + np.stack([noise(P[hd], 16, i) - 0.5 for i in (1, 2, 3)], -1) * 1.6
        return d
    fr = S.fur("coat", ob, s, mat("fur"), flow, region, rng, tries=24000, split=2, stations=4, spacing=0.98, lift=0.2, uv=5, tip=1.9, root=0.75, curl=0.28)
    recolour(fr, lambda P, q: shade(q, rgb("#7a6f62"), ss(0.52, 0.7, noise(P, 7, 6)) * ss(0.95, 1.35, P[:, 2]) * 0.3))
    rim = guard(ob, s, flow, lambda P, N: (P[:, 2] > 0.8) & (P[:, 1] > -1.2) & (P[:, 1] < 1.0) & (N[:, 2] > 0.0), rng, 0.11, 0.014, [ASH * 0.75, ASH * 0.5, rgb("#6d6253"), rgb("#584d41")], 1.75, 0.35)
    rt = [V(0.02, 1.2, rng.uniform(0.62, 0.76)) + V(math.cos(a), math.sin(a), 0) * 0.014 for a in rng.uniform(0, 6.28, 34)]
    dr = np.array([(p - V(0.02, 1.2, p[2])) * 16 + V(0, 0.05, -1) for p in rt])
    tassel = locks_on("tassel", rt, dr, 0.26, 0.036, dr * V(1, 1, 0), coal, side * 1.9, rng, uv=4)
    # Horns: thick at the root, out, forward and up.
    hs = []
    for sx in (-1, 1):
        b = H(sx * 0.115, -0.05, 0.075)
        k = 1.0 if sx > 0 else 0.93
        hs.append(horn([b, b + V(sx * 0.13, -0.02, 0.02), b + V(sx * 0.31 * k, -0.11, 0.06), b + V(sx * 0.42 * k, -0.27, 0.22 * k), b + V(sx * 0.38 * k, -0.4, 0.43 * k)], [0.072, 0.068, 0.054, 0.034, 0.002], 9, rgb("#4d483f"), rgb("#121214"), V(0, 0, 1), 0.94, 14, 0.05, name="horn%d" % (sx > 0)))
    # A corner of a harrow, torn out of some field: two bars and their iron teeth, wedged across the horns.
    wood, iron = Sdf(), []
    wd = rgb("#4b4136")
    o = H(0, -0.055, 0.0) + V(0.06, 0.03, 0.225)
    d1, d2 = nrm(V(1, 0.1, 0.17)), nrm(V(-0.12, 1, 0.25))
    up = nrm(np.cross(d1, d2))
    M = np.stack([d1, nrm(np.cross(up, d1)), up], 1)
    M2 = np.stack([d2, nrm(np.cross(up, d2)), up], 1)
    wood.box(o, (0.47, 0.034, 0.027), M, round=0.008, k=0.004, col=wd)
    e2 = o + d1 * 0.22 + up * 0.045
    wood.box(e2 + d2 * 0.1, (0.25, 0.031, 0.024), M2, round=0.008, k=0.004, col=wd * 0.85)
    for q, dd, sg in ((o + d1 * 0.47, d1, 1), (o - d1 * 0.47, d1, -1), (e2 + d2 * 0.35, d2, 1)):  # splintered ends
        for _ in range(4):
            r_ = rng.normal(0, 0.016, 3)
            wood.cone(q + r_ - dd * 0.05 * sg, q + r_ + dd * sg * rng.uniform(0.02, 0.09), 0.014, 0.002, k=0.006, col=wd * 1.4)
    wood.disp(lambda P: 0.004 * np.sin((P @ M[:, 1]) * 500 + 6 * fbm(P, 8, 2)) + 0.006 * (fbm(P, 25, 2) - 0.5))
    bars = S.body("harrow", wood, mat("wood"), 0.0075, 4500, lambda P, N, q: mix(q, rgb("#3f4a35"), ss(0.55, 0.7, noise(P, 11, 2)) * 0.5) * (0.6 + 0.75 * fbm(P, 15, 3))[:, None], uv=5)
    for q in (o - d1 * 0.36, o - d1 * 0.1, o + d1 * 0.4, e2 + d2 * 0.02, e2 + d2 * 0.24):
        l = rng.uniform(0.15, 0.2)
        iron.append(([q - up * 0.06, q + up * 0.05, q + up * l * 0.75 - V(0, 0.012, 0), q + up * l - V(0, 0.035, 0)], [0.0125, 0.0125, 0.01, 0.0015], RUST0 * 1.4, RUST1 * 1.35))
    iron = S.spikes("teeth", iron, mat("rust"), 5, 2)
    # And the bramble that came with it.
    stems, thorns, leaves = [], [], PM.Tufts(9)
    hL, hR = H(0.115, -0.05, 0.075), H(-0.115, -0.05, 0.075)
    wind = lambda b, sx, t0, t1, r, turns: [b + V(sx * lerp(0.02, 0.27, t), -0.1 * t * t, 0.055 * t) + V(0, math.cos(a), math.sin(a)) * lerp(r, r * 0.8, t) for t, a in ((t0 + (t1 - t0) * i / 11, turns * math.tau * i / 11) for i in range(12))]  # noqa: E731
    bramble(stems, thorns, leaves, wind(hL, 1, 0.0, 1.0, 0.082, 2.2) + [hL + V(0.36, -0.12, 0.02), hL + V(0.36, -0.06, -0.12), hL + V(0.33, 0.0, -0.27)], 0.0105, rng, 0.42, 0.06)
    bramble(stems, thorns, leaves, wind(hR, -1, 1.0, 0.0, 0.08, 1.7) + [H(-0.05, -0.1, 0.15), H(0.05, -0.1, 0.16) + V(0, 0.05, 0.02), o + d1 * 0.1 + up * 0.05, o + d1 * 0.3 - d2 * 0.05 + up * 0.05], 0.0105, rng, 0.42, 0.06)
    bramble(stems, thorns, leaves, [o - d1 * 0.45 + up * 0.03, o - d1 * 0.25 + up * 0.07 + d2 * 0.06, o + up * 0.05 - d2 * 0.05, o + d1 * 0.18 + up * 0.11, e2 + d2 * 0.2 + up * 0.07, e2 + d2 * 0.38 + up * 0.0, e2 + d2 * 0.48 - up * 0.12], 0.0095, rng, 0.55, 0.06)
    bramble(stems, thorns, leaves, [hR + V(-0.2, -0.03, 0.06), hR + V(-0.24, 0.03, -0.06), hR + V(-0.23, 0.0, -0.2), hR + V(-0.17, -0.05, -0.33)], 0.009, rng, 0.55, 0.06)
    # Long runners torn along with it trail over the withers and the back, dry stalks caught under them.
    def over(x, y, up):
        a = x * 1.35
        d = V(math.sin(a), 0, math.cos(a))
        return S.hit(s, V(0, y, 1.12), d, 0.8) + d * up
    for way, r_, lf in (([(0.1, -0.72), (0.34, -0.5), (0.16, -0.22), (-0.14, 0.06), (0.04, 0.36), (0.3, 0.62), (0.52, 0.78)], 0.0115, 0.7),
                        ([(-0.18, -0.7), (-0.42, -0.42), (-0.24, -0.12), (0.06, 0.12), (-0.2, 0.42), (-0.5, 0.6)], 0.011, 0.75),
                        ([(0.55, -0.62), (0.16, -0.56), (-0.2, -0.5), (-0.6, -0.34), (-0.85, -0.2)], 0.0105, 0.6),
                        ([(0.62, 0.02), (0.3, 0.1), (0.0, 0.3), (-0.12, 0.62), (0.05, 0.9)], 0.0095, 0.6)):
        bramble(stems, thorns, leaves, [over(x, y, 0.03 + 0.045 * (i % 2)) for i, (x, y) in enumerate(way)], r_, rng, lf, 0.075)
    for _ in range(13):
        x, y, a = rng.uniform(-0.45, 0.45), rng.uniform(-0.62, 0.7), rng.uniform(-0.75, 0.75)
        l = rng.uniform(0.16, 0.3)
        ends = [over(x + math.sin(a) * l * q * 1.6, y + math.cos(a) * l * q, u) for q, u in ((-1, 0.075), (0, 0.045), (1, 0.09))]
        tone = rng.uniform(0.75, 1.15)
        stems.append((ends, [0.0065, 0.0055, 0.002], rgb("#6f6248") * tone, rgb("#9a8c68") * tone))
    eyes = gaze([(H(sx * 0.1225, 0.174, 0.012), H.d * 0.3 + V(sx, 0, 0.5), 0.0275, rgb("#7d2c1e")) for sx in (-1, 1)], 0.5)
    return [ob, fr, rim, tassel, *hs, bars, iron, keep(S.spikes("stems", stems, mat("wood"), 5, 1)), keep(S.spikes("thorns", thorns, mat("bone"), 3, 1)), leaves.build("leaves", st=3), *eyes]


# ------------------------------------------------------------------ fog fox

def misty(ob, a0, a1, power=1.0):
    """Locks of mist: from alpha a0 at the root to a1 at the tip."""
    ob["fade"] = (a0, a1, power)
    return ob


def fade(lo, a0, a1, power, st):
    me = lo.data
    n = len(me.vertices)
    m = 2 * (st - 1) + 1
    s_ = np.tile(np.r_[np.repeat(np.arange(st - 1), 2), st - 1] / (st - 1), n // m)
    col = np.empty(n * 4, np.float32)
    me.color_attributes["Color"].data.foreach_get("color", col)
    col = col.reshape(-1, 4)
    col[:, 1] = np.clip(col[:, 1], 0, 1)  # how bright; red carries the alpha through the exporter, which keeps none (see mist_file)
    col[:, 0] = lerp(a0, a1, s_ ** power)
    me.color_attributes["Color"].data.foreach_set("color", col.ravel())
    return lo


def mist_file(cid):
    """Blender writes one kind of vertex colours for the whole mesh, without alpha: here the mist gets its own, colour and alpha."""
    import json
    path = os.path.join(C.OUT, cid + ".gltf")
    g = json.load(open(path))
    for p in g["meshes"][0]["primitives"]:
        if g["materials"][p["material"]]["name"] != "mist":
            continue
        a = g["accessors"][p["attributes"]["COLOR_0"]]
        v = g["bufferViews"][a["bufferView"]]
        b = os.path.join(C.OUT, g["buffers"][v["buffer"]]["uri"])
        raw = bytearray(open(b, "rb").read())
        at, n = v.get("byteOffset", 0), a["count"]
        c = np.frombuffer(bytes(raw[at:at + 12 * n]), np.float32).reshape(n, 3)
        out = np.concatenate([c[:, 1:2] / FOG[1] * FOG[None], c[:, :1]], 1)
        raw[at:at + 4 * n] = np.round(np.clip(out, 0, 1) * 255).astype(np.uint8).tobytes()
        open(b, "wb").write(raw)
        g["materials"][p["material"]].update(alphaMode="BLEND", doubleSided=True)
        a.update(type="VEC4", componentType=5121, normalized=True)
        v["byteLength"] = 4 * n
        for k in ("min", "max"):
            a.pop(k, None)
        print("MIST", cid, n, "points, alpha", c[:, 0].min().round(2), c[:, 0].max().round(2))
    json.dump(g, open(path, "w"))


FOG = rgb("#a9b2b2")
_locks = G.light_locks
G.light_locks = lambda ob: fade(_locks(ob), *ob["fade"], ob["stations"]) if "fade" in ob else _locks(ob)


def fog_fox():
    rng = np.random.default_rng(481)
    back, side, pale, dark, fog = rgb("#6c7072"), rgb("#8f9292"), rgb("#c3c5c1"), rgb("#34373a"), FOG
    c, s, claws, H = GR.FOX, Sdf(), [], Frame((0, -0.79, 1.09), (0, -0.94, -0.34))
    s.ell((0, -0.25, 0.79), (0.108, 0.26, 0.165), rot(x=-6), k=0.07, col=side)
    s.chain([(0, -0.08, 0.81), (0, 0.16, 0.835), (0, 0.42, 0.82)], [0.14, 0.124, 0.124], k=0.08, col=side)
    s.ell((0.062, 0.42, 0.76), (0.058, 0.14, 0.15), rot(x=8), k=0.05, col=side, sym=True)
    s.ell((0.066, -0.34, 0.8), (0.035, 0.08, 0.13), rot(x=-15), k=0.05, col=side, sym=True)
    s.chain([(0, -0.4, 0.88), (0, -0.57, 0.97), (0, -0.73, 1.07)], [0.13, 0.108, 0.088], k=0.06, col=side)
    s.ell((0, -0.47, 0.86), (0.1, 0.12, 0.16), rot(x=-28), k=0.07, col=pale)  # the ruff
    # Head: broad between the ears, fine pointed muzzle.
    s.ell(H(0, 0, 0), (0.104, 0.093, 0.074), H.M, k=0.04, col=side)
    s.ell(H(0.078, 0.012, -0.03), (0.046, 0.066, 0.044), H.M, k=0.04, col=pale, sym=True)
    s.cone(H(0, 0.06, -0.008), H(0, 0.168, -0.024), 0.05, 0.0185, k=0.05, col=side)
    s.cone(H(0, 0.05, -0.04), H(0, 0.145, -0.043), 0.036, 0.012, k=0.018, col=pale)
    s.ell(H(0, 0.186, -0.018), (0.0165, 0.014, 0.0145), H.M, k=0.007, col=DARK)
    s.box(H(0, 0.152, -0.0405), (0.04, 0.056, 0.0016), H.M @ rot(x=-2), k=0.004, round=0.0006, mode="-")
    eye = V(0.054, 0.08, 0.02)
    s.ell(H(*eye), (0.012, 0.0165, 0.0095), H.M @ rot(x=14), k=0.008, mode="-", sym=True)
    s.cone(H(0.068, -0.025, 0.04), H(0.122, -0.045, 0.2), 0.098, 0.008, k=0.024, col=side, sym=True, squash=((0.35, 0.9, 0.2), 0.34))
    s.cone(H(0.082, 0.004, 0.07), H(0.12, -0.026, 0.17), 0.07, 0.003, k=0.008, sym=True, mode="-", squash=((0.35, 0.9, 0.2), 0.5))
    pawed(s, claws, c, (0.056, 0.038, 0.0275, 0.0245), (0.092, 0.054, 0.028, 0.0245), 0.046, side, dark, 0.8)
    s.chain([(0, 0.53, 0.86), (0, 0.72, 0.81), (0, 0.92, 0.775), (0, 1.14, 0.775), (0, 1.32, 0.81)], [0.042, 0.06, 0.076, 0.068, 0.012], k=0.04, col=side)
    s.disp(lambda P: (fbm(P, 22, 3) - 0.5) * 0.005)

    def paint(P, N, C_):
        n, y, z = fbm(P, 9, 3), P[:, 1], P[:, 2]
        f = H.loc(P)
        face = (f[:, 1] > -0.02) & (y < -0.72)
        C_ = mix(C_, back, ss(0.8, 0.94, z + (n - 0.5) * 0.12) * ~face * (y < 0.6) * 0.8)
        C_ = mix(C_, pale, ss(0.0, -0.7, N[:, 2]) * (z > 0.5) * ~face * 0.8)
        C_ = mix(C_, pale, ss(-0.1, -0.7, N[:, 1]) * (y < -0.35) * (z > 0.62) * ~face * 0.85)
        C_ = mix(C_, dark, ss(0.52, 0.26, z + (n - 0.5) * 0.1) * 0.85)  # black stockings
        C_ = mix(C_, pale, face * ss(-0.002, -0.022, f[:, 2] + (n - 0.5) * 0.02) * 0.9)
        C_ = mix(C_, back, face * ss(0.05, 0.015, np.abs(f[:, 0])) * ss(-0.02, 0.01, f[:, 2]) * 0.55)
        C_ = mix(C_, dark, face * eye_mask(f, V(0.036, 0.115, 0.0), 0.006, 0.02) * 0.6)  # tear marks
        ears = (f[:, 2] > 0.07) & (y < -0.65)
        C_ = mix(C_, dark, ears * ss(0.1, 0.16, f[:, 2]) * 0.95)
        C_ = mix(C_, pale, ears * ss(0.2, 0.7, N @ H.d) * ss(0.16, 0.11, f[:, 2]) * 0.5)
        C_ = mix(C_, DARK, face * eye_mask(f, eye, 0.015, 0.024))
        C_ = mix(C_, DARK, face * (np.abs(f[:, 2] + 0.0405) < 0.004) * (f[:, 1] > 0.1) * 0.7)
        C_ = mix(C_, DARK, face * ss(0.173, 0.179, f[:, 1]))
        C_ = mix(C_, fog, ss(0.8, 1.2, y) * 0.8)
        return C_ * (0.84 + 0.32 * n)[:, None]
    ob = S.body("fox", s, mat("fur"), 0.0088, 16000, paint, uv=5, along=lambda q: q[:, 2] > 0.58)
    sleek(ob, 5, H, -0.05, lambda q: q[:, 1] < -0.78, 0.06, -0.015, 0.05)

    def region(P, N):
        y, z = P[:, 1], P[:, 2]
        f = H.loc(P)
        ruff = ss(-0.3, -0.5, y) * ss(0.66, 0.8, z)
        L, W = 0.09 + 0.09 * ruff, 0.028 + 0.013 * ruff
        L = np.where(z < np.where(y > 0.15, 0.5, 0.58), 0, L)
        hd = (f[:, 1] > -0.045) & (y < -0.7)
        ck = hd & (f[:, 1] < 0.055) & (np.abs(P[:, 0]) > 0.062) & (f[:, 2] < 0.02)
        L = np.where(hd, np.where(ck, 0.125, 0), L)
        tl = y > 0.6
        L = np.where(tl & (z > 0.68), 0.17 + 0.09 * ss(0.6, 0.9, y), L)
        return np.where((f[:, 2] > 0.05) & (y < -0.68), 0, L), np.where(tl, 0.034, W)

    def flow(P, N):
        d = C.backflow(0.45, 0.1)(P, N)
        d[P[:, 2] < 0.68] = (0, 0.35, -1)
        d[(P[:, 1] < -0.4) & (P[:, 2] < 1.0)] = (0, 0.5, -1)
        d[P[:, 1] > 0.6] = (0, 1, 0.0)
        return d
    fr = S.fur("coat", ob, s, mat("fur"), flow, region, rng, tries=22000, split=2, stations=4, spacing=0.52, lift=0.17, uv=6, tip=1.3, root=1.0, curl=0.17)
    recolour(fr, lambda P, q: shade(q, dark, ss(0.6, 0.72, noise(P, 40, 5)) * ss(0.82, 0.92, P[:, 2]) * (P[:, 1] < 0.7) * 0.5))
    # The tail thins out: locks, then threads of fog that keep drifting from it.
    line = S.spline([(0, 0.86, 0.78), (0, 1.1, 0.77), (0, 1.32, 0.81), (0, 1.55, 0.89)], 12)
    tan = nrm(np.gradient(line, axis=0))
    rt, dr, bn, ln, wd = [], [], [], [], []
    for i in range(300):
        t = rng.random() ** 0.75
        j = int(t * (len(line) - 1))
        a = rng.uniform(0, math.tau)
        o = X * math.cos(a) + nrm(np.cross(tan[j], X)) * math.sin(a)
        rad = 0.055 * (1 - t) ** 0.7 + 0.012
        rt.append(line[j] + o * rad)
        dr.append(tan[j] + o * rng.uniform(0.1, 0.55))
        bn.append(V(rng.normal(0.08, 0.28), rng.uniform(-0.1, 0.3), rng.uniform(0.0, 0.75)))
        ln.append(lerp(0.26, 0.55, t) * rng.uniform(0.6, 1.25))
        wd.append(lerp(0.05, 0.026, t) * rng.uniform(0.7, 1.4))
    wisps = tresses("wisps", mat("mist"), rt, np.array(dr), np.array(bn), np.array(ln), np.array(wd), np.cross(np.array(dr), rng.normal(0, 1, (300, 3))), fog * 0.85, fog, rng, stations=6, uv=5, wave_=0.13, soft=0.9)
    misty(wisps, 0.62, 0.0, 0.7)
    parts = [ob, fr, wisps, S.spikes("claws", claws, mat("bone"), 5, 1), *gaze([(H(sx * (eye[0] - 0.007), eye[1] - 0.003, eye[2] + 0.002), H.d * 0.55 + V(sx, 0, 0.35), 0.0135, rgb("#b9c6c0")) for sx in (-1, 1)])]
    warp(parts, lambda P: GR.low(P) * GR.FOX_K)
    return parts


# ------------------------------------------------------------------ raven

def gallows_raven():
    rng = np.random.default_rng(491)
    ink, slate, sheen, grey = rgb("#101113"), rgb("#212328"), rgb("#383d47"), rgb("#5c5f5f")
    z = GR.RAVEN_Z
    o = V(0, 0, z)
    nk = [V(*p) for p in GR.RAVEN_NECK]
    s = Sdf()
    s.ell(o + V(0, 0.03, 0), (0.077, 0.165, 0.078), k=0.03, col=slate)
    s.ell(o + V(0, -0.07, 0.006), (0.074, 0.1, 0.082), k=0.05, col=slate)
    s.cone(o + V(0, 0.12, 0.0), o + V(0, 0.21, 0.004), 0.054, 0.024, k=0.05, col=slate)
    s.chain([o + V(0, -0.1, 0.015), nk[0], nk[1]], [0.07, 0.06, 0.048], k=0.04, col=slate)
    s.ell(o + V(0.042, 0.03, -0.05), (0.033, 0.055, 0.05), k=0.03, col=slate, sym=True)
    plain = lambda P, N, q: q * (0.7 + 0.6 * fbm(P, 26, 3))[:, None]  # noqa: E731
    ob = S.body("raven", s, mat("fur"), 0.005, 9000, plain, uv=7)
    # Head: flat brow, a great bill with a hooked tip.
    h = nk[1] + V(0, -0.032, 0.02)
    e = Sdf()
    e.ell(h, (0.041, 0.056, 0.04), k=0.02, col=slate)
    e.cone(nk[1] + V(0, 0.01, -0.01), h, 0.046, 0.038, k=0.03, col=slate)
    e.cone(h + V(0.016, -0.045, 0.017), h + V(0.033, 0.0, 0.022), 0.008, 0.012, k=0.01, col=slate, sym=True)
    e.ell(h + V(0.036, -0.026, 0.009), (0.0095, 0.0115, 0.0095), k=0.004, mode="-", sym=True)

    def crown(P, N, q):
        f = P - h
        q = mix(q, grey, ss(0.02, 0.0135, np.linalg.norm(np.abs(f) * V(1, 1, 1) - V(0.036, 0.026, 0.009), axis=1)) * (f[:, 1] < 0) * 0.55)
        return q * (0.7 + 0.6 * fbm(P, 40, 3))[:, None]
    out = [ob, S.body("head", e, mat("fur"), 0.0034, 5000, crown, uv=10)]
    b = Sdf()
    up = [h + V(0, -0.036, 0.004), h + V(0, -0.075, 0.005), h + V(0, -0.11, 0.0), h + V(0, -0.134, -0.013)]
    b.chain(up, [0.0205, 0.0165, 0.0105, 0.002], k=0.006, col=ink, squash=(X, 0.68))
    lo_ = [h + V(0, -0.036, -0.012), h + V(0, -0.078, -0.0145), h + V(0, -0.117, -0.0135)]
    b.chain(lo_, [0.0135, 0.0105, 0.003], k=0.004, col=ink, squash=(X, 0.75))
    b.cone(h + V(0.0, -0.05, -0.0085), h + V(0, -0.122, -0.0095), 0.0016, 0.0012, k=0.002, mode="-", squash=(X, 9.0))
    out.append(S.body("bill", b, mat("chitin"), 0.0024, 2600, lambda P, N, q: mix(q, grey, ss(0.3, 0.9, N[:, 2]) * 0.4 + ss(-0.05, -0.15, P[:, 1] - h[1]) * 0.15) * (0.8 + 0.4 * fbm(P, 60, 2))[:, None], uv=9))
    out.append(S.eyes("eyes", [(h + V(sx * 0.0335, -0.0265, 0.0095), 0.0088, rgb("#07080a")) for sx in (-1, 1)], mat("wet"), 10))
    out.append(S.eyes("spark", [(h + V(sx * 0.0405, -0.0295, 0.0135), 0.0022, rgb("#cfd6d2")) for sx in (-1, 1)], mat("wet"), 6))
    # Plumage: small scales of feathers over the body, long loose hackles at the throat, bristles over the bill.
    T = PM.Tufts(41)

    def small(P, N):
        return np.where(P[:, 1] < -0.14, 0.036, 0.052), np.where(P[:, 1] < -0.14, 0.015, 0.022)
    down = S.fur("down", ob, s, mat("leaf"), lambda P, N: np.stack([P[:, 0] * 0.5, P[:, 0] * 0 + 1, P[:, 0] * 0 - 0.15], 1), small, rng, tries=12000, spacing=0.62, lift=0.1, tip=1.5, root=0.75, stations=4, curl=0.12, thick=0.16)
    recolour(down, lambda P, q: q * np.repeat(np.random.default_rng(3).uniform(0.7, 1.35, len(P) // 12), 12)[:, None])
    out.append(down)
    fr = S.fur("crown", bpy.data.objects["head"], e, mat("leaf"), lambda P, N: np.stack([P[:, 0] * 0.4, P[:, 0] * 0 + 1, P[:, 0] * 0 - 0.1], 1), lambda P, N: (np.where((P[:, 1] - h[1]) > -0.032, 0.03, 0), 0.0125), rng, tries=6000, spacing=0.66, lift=0.12, tip=1.45, root=0.75, stations=4, curl=0.14, thick=0.14)
    out.append(fr)
    for i in range(74):  # the beard of a very old raven
        a = rng.uniform(-1, 1)
        f = rng.random()
        p = lerp(h + V(0, -0.02, -0.034), nk[0] + V(0, -0.05, -0.02), f) + V(a * 0.042, 0.022 * abs(a), 0.016 * abs(a))
        T.add(p, V(a * 0.5, -0.55 + 0.45 * f, -1), V(a * 0.5, -1, 0.15), rng.uniform(0.06, 0.115), rng.uniform(0.0095, 0.0145), lerp(slate, grey, rng.random() ** 2 * 0.75) * rng.uniform(0.8, 1.2), 0.08, 1.6, 0.6)
    for i in range(14):
        sx = 1 if i % 2 else -1
        T.add(h + V(sx * rng.uniform(0.004, 0.016), -0.042, 0.02 - 0.012 * rng.random()), V(sx * 0.12, -1, 0.02), V(sx * 0.4, 0, 1), 0.045, 0.0055, ink * 1.6, 0.1, 1.3, 0.8)
    for i in range(16):
        a = lerp(-1, 1, i / 15)
        T.add(o + V(a * 0.055, -0.05 + 0.05 * rng.random(), 0.078 - 0.02 * a * a), V(a * 0.3, 1, 0.02), V(a * 0.5, 0, 1), rng.uniform(0.09, 0.14), 0.02, lerp(slate, sheen, rng.random()), 0.05, 1.35, 0.75)
    out.append(T.build("plumes"))
    # Wings, once spread and once folded, and the wedge of the tail.
    look_ = (slate, ink, ink * 0.8, sheen * 0.8)
    fe = []
    for i in range(-5, 6):
        f = i / 5
        fe.append((o + V(0.02 * f, 0.17, 0.006 - 0.0018 * abs(i)), (0.2 * f, 1, -0.02), (0, 0, 1), 0.245 - 0.075 * abs(f), 0.02, (0, 0, -0.008), PM.bars(slate, ink, sheen * 0.7, 1, 0), 0.12))
    out.append(PM.quills("tail", fe, "fur"))
    for sx in (-1, 1):
        fe = []
        arm = PM.wing(fe, sx, GR.RAVEN_WING, (0.02, 1, -0.02), 0.53, look_, rng, ragged=0.16, start=0.34)
        w = Sdf()
        w.chain(arm, [0.02, 0.012, 0.009, 0.004], k=0.02, col=slate)
        out += [S.body("arm", w, mat("fur"), 0.005, 1200, None, uv=6), PM.quills("spread", fe, "fur")]
        fd, fo = Sdf(), []
        fd.ell(o + V(sx * 0.066, -0.045, 0.016), (0.023, 0.095, 0.05), rot(x=8), k=0.02, col=slate)
        out.append(S.body("shoulder", fd, mat("fur"), 0.005, 1000, None, uv=6))
        for row, (n, y0, y1, L, wd, x) in enumerate(((7, 0.03, 0.12, 0.25, 0.017, 0.068), (7, -0.02, 0.04, 0.17, 0.022, 0.078), (7, -0.07, -0.02, 0.115, 0.022, 0.087), (6, -0.115, -0.07, 0.08, 0.02, 0.09))):
            for i in range(n):
                f = i / (n - 1)
                cc = (slate if row == 0 else lerp(slate, sheen, 0.35 * row)) * rng.uniform(0.8, 1.2)
                fo.append((o + V(sx * (x - 0.014 * f), lerp(y1, y0, f), 0.056 - 0.08 * f), (-sx * (0.13 - 0.03 * row), 1, 0.02 - 0.12 * f), (sx, 0, 0.45), L * (1.05 - 0.25 * f), wd, (-sx * 0.01, 0, 0), (lambda t, cc=cc: lerp(cc * 0.8, cc * 1.5, float(ss(0.5, 1, t)))), 0.1))
        out.append(PM.quills("folded", fo, "fur"))
        hip, knee, an = (V(sx * p[0], p[1], p[2]) for p in GR.RAVEN_LEG)
        lg, ft, cl = Sdf(), Sdf(), []
        lg.chain([hip, lerp(hip, knee, 0.55), lerp(hip, knee, 0.92)], [0.036, 0.024, 0.011], k=0.012, col=slate)
        lg.disp(lambda P: 0.003 * np.sin(np.arctan2(P[..., 1] - 0.05, np.abs(P[..., 0]) - 0.046) * 9 + P[..., 2] * 160))
        out.append(S.body("thigh", lg, mat("fur"), 0.0045, 1500, plain, uv=9))
        ft.chain([lerp(hip, knee, 0.8), knee], [0.009, 0.0085], k=0.004, col=ink)
        ft.chain([knee, lerp(knee, an, 0.5), an], [0.0085, 0.0068, 0.0082], k=0.005, col=ink)
        for dx, dy, l in ((0.05, -1, 0.074), (0.5, -0.85, 0.062), (-0.5, -0.85, 0.062), (0.0, 1, 0.055)):
            d = nrm(V(dx, dy, 0))
            p, q = an + d * l * 0.5 + V(0, 0, -0.005), an + d * l + V(0, 0, -0.0095)
            ft.chain([an, p, q], [0.0078, 0.0062, 0.0055], k=0.004, col=ink)
            cl.append(([q - d * 0.003, q + d * 0.011 + V(0, 0, 0.004), q + d * 0.021 + V(0, 0, -0.005)], [0.005, 0.0038, 0.0005], ink, grey * 0.6))
        scale = lambda P, N, q: mix(q, grey, 0.35) * (0.6 + 0.5 * ss(-0.5, 0.6, np.sin(P[:, 2] * 560)) + 0.3 * fbm(P, 60, 3))[:, None]  # noqa: E731
        out += [S.body("foot", ft, mat("skin"), 0.0028, 2600, scale, uv=9), keep(S.spikes("claws", cl, mat("bone"), 5, 1))]
    # A turn of hemp round one leg.
    k, an = V(*GR.RAVEN_LEG[1]), V(*GR.RAVEN_LEG[2])
    m = lerp(k, an, 0.45)
    ax = nrm(an - k)
    u = nrm(np.cross(ax, X))
    coil = [m + ax * (0.011 * (i / 12 - 1)) + (X * math.cos(i * 0.9) + u * math.sin(i * 0.9)) * 0.0105 for i in range(15)]
    out.append(rope("noose", [(coil + [coil[-1] + V(0.006, 0.012, -0.008), coil[-1] + V(0.004, 0.026, -0.024), coil[-1] + V(0.006, 0.03, -0.04)], False)], 0.0036, ROPE0 * 1.2, ROPE1 * 1.2))
    return out


BEASTS = {"fallow_deer": fallow_deer, "black_hare": black_hare, "stray_sheep": stray_sheep, "field_hog": field_hog, "black_goat": black_goat, "gaunt_hound": gaunt_hound,
          "black_shuck": black_shuck, "bramble_bull": bramble_bull, "fog_fox": fog_fox, "gallows_raven": gallows_raven}
HEADS = {"fallow_deer": (0, -0.72, 1.62, 0.36), "black_hare": (0, -0.3, 0.5, 0.2), "stray_sheep": (0, -0.72, 0.8, 0.3), "field_hog": (0, -0.98, 0.58, 0.32), "black_goat": (0, -0.62, 1.22, 0.36),
         "gaunt_hound": (0, -0.92, 0.98, 0.24), "black_shuck": (0, -1.5, 1.42, 0.42), "bramble_bull": (0, -1.5, 1.25, 0.6), "fog_fox": (0, -0.54, 0.55, 0.16), "gallows_raven": (0, -0.28, 0.37, 0.14)}
# triangles of the baked parts, texture size, bake ray reach in metres
GAME = {"fallow_deer": (8800, 2048, 0.009), "black_hare": (4200, 1024, 0.005), "stray_sheep": (10200, 2048, 0.024), "field_hog": (7600, 2048, 0.014), "black_goat": (8000, 2048, 0.009),
        "gaunt_hound": (8800, 2048, 0.009), "black_shuck": (11500, 2048, 0.014), "bramble_bull": (13500, 2048, 0.018), "fog_fox": (6200, 2048, 0.006), "gallows_raven": (12800, 2048, 0.006)}
PB.BEASTS.update(BEASTS)
PB.HEADS.update(HEADS)
PM.MONSTERS.update(BEASTS)
PM.GAME.update(GAME)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    global BUILD
    folder = next((a[5:] for a in argv if a.startswith("look=")), None)
    for n in next((a[5:].split(",") for a in argv if a.startswith("only=")), list(BEASTS)):
        if folder:
            os.makedirs(folder, exist_ok=True)
            PB.look(n, folder)
        else:
            BUILD = True
            PM.make(n)
            if n in GR.RAISE:
                GR.raise_dead(n, GR.K.OUT)
            if n == "fog_fox":
                mist_file(n)
            GR.check(n)


if __name__ == "__main__":
    main()

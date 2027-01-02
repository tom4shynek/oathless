"""Village and kirk of the Gloamfields: a deserted thorpe of tall crooked houses, its inn, smithy and shops, the harvest feast still
laid in the street; the kirk of the Sheaf with its yard of graves; the crossroads. The people's faith is our own: the last sheaf
(given back to the land) and the plough (that opens it). They tied a sack over the Reeve's stone head and boarded up their windows.
  tools/blender/blend.sh tools/blender/gloam_village.py [only=thorpe_house,kirk_church_01]
-> assets/source_models/gloam (see gloam.py, docs/gloam/GLOAM_PLAN.md). Pictures: docs/gloam/village.jpg, kirk.jpg"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector, noise  # noqa: E402

import gloam as P  # noqa: E402
import items3d as I  # noqa: E402
import sculpt as S  # noqa: E402
from forest_finds import into  # noqa: E402
from gloam import *  # noqa: E402,F403
from gloam import C, GREEN, W, WIND, X, Y, _bm_box, _bm_cyl  # noqa: E402,F401

V, ID, TAU = Vector, Matrix.Identity(3), math.tau
MOSS = GREEN("#5a7040")
TIMBER, OLDOAK, BOARD, DARK = "#7c7166", "#8c8176", "#a2978a", "#4a433c"
DAUB, STONE, SLATE, SHINGLE = "#b6b2a4", "#c2beb6", "#b4bcc0", "#b09a86"
PITCH, IRONC, RUST, HEMP, LINEN = (0.012, 0.012, 0.013), "#4c4a48", "#6a4c3c", "#857a62", "#b4ac98"


def NO(p, k=1.0, s=0.0):
    return noise.noise(V((p[0] * k + s, p[1] * k, p[2] * k)))


def RZ(a):
    return Matrix.Rotation(a, 3, "Z")


# ================================================================ colours that know height and weather

def wood(rng, tint=TIMBER, moss=0.35, k=1.0):
    c, sd = mulc(C(tint), rng.uniform(0.8, 1.05) * k), rng.uniform(0, 90)

    def f(co, n=UP):
        q = mulc(c, (0.92 + 0.32 * NO(co, 2.1, sd)) * (0.68 + 0.32 * min(1, max(0, co[2] / 0.9))))
        g = moss * max(smooth01((n[2] - 0.55) * 2 + NO(co, 1.6, sd) * 0.9), 0.8 * smooth01(0.45 - co[2] * 1.4 + NO(co, 1.8, sd) * 0.6))
        return mixc(q, MOSS, min(0.8, g))
    return f


def rockc(rng, tint=STONE, moss=0.5, foot=0.45, k=1.0):
    c, sd = mulc(C(tint), rng.uniform(0.86, 1.02) * k), rng.uniform(0, 90)
    mc = mulc(MOSS, rng.uniform(1.1, 1.4))

    def f(co, n=UP):
        q = mulc(c, (0.86 + 0.25 * NO(co, 0.9, sd) + 0.14 * NO((co[0] * 3, co[1] * 3, co[2] * 0.4), 1, sd)) * (1 - foot * (1 - min(1, max(0, co[2] / 1.0)))))
        return mixc(q, mc, min(0.85, moss * max(smooth01((n[2] - 0.5) * 2.4 + NO(co, 1.4, sd) * 1.2), 0.7 * smooth01(0.4 - co[2] * 1.2 + NO(co, 1.7, sd) * 0.7))))
    return f


def daubc(rng, tint=DAUB):
    """Stained grey daub: green and black at its foot, rain streaks."""
    c, sd = C(tint, rng.uniform(0.92, 1.02)), rng.uniform(0, 90)

    def f(co, n=UP):
        q = mulc(c, 0.84 + 0.24 * NO(co, 0.8, sd) + 0.2 * NO((co[0] * 2.6, co[1] * 2.6, co[2] * 0.3), 1, sd))
        return mixc(q, C("#5c6650"), 0.6 * smooth01(0.7 - co[2] * 0.8 + 0.5 * NO(co, 1.3, sd)))
    return f


# ================================================================ parts

def quad(m, p, mat, cols, out, uv=None, nrm=None):
    """A face (3 or 4 points) turned towards `out`."""
    p = [V(q) for q in p]
    if not isinstance(cols, list):
        cols = [cols] * len(p)
    uv = uv or [(q.x * 0.6 + q.y * 0.6, q.z * 0.6) for q in p]
    keep = [k for k in range(len(p)) if (p[k] - p[k - 1]).length > 1e-4]
    if len(keep) < 3:
        return
    p, cols, uv, nrm = [p[k] for k in keep], [cols[k] for k in keep], [uv[k] for k in keep], [nrm[k] for k in keep] if nrm else None
    fn = (p[1] - p[0]).cross(p[2] - p[0]) if len(p) == 3 else (p[2] - p[0]).cross(p[3] - p[1])
    if fn.length < 1e-9:
        return
    fn.normalize()
    if fn.dot(V(out)) < 0:
        p, cols, uv, fn, nrm = p[::-1], cols[::-1], uv[::-1], -fn, nrm[::-1] if nrm else None
    m.face([m.v(q) for q in p], uv, cols, mat, nrm or [fn] * len(p))


def bar(m, rng, pts, w, t, up=UP, tint=TIMBER, col=None, faces="tbsze", bow=0.0, mat="planks", moss=0.35):
    """Sawn wood along pts, w wide, t thick along `up` (both may be (start, end)). faces: t top, b back, s sides, z start end, e far end."""
    pts = [V(p) for p in pts]
    if bow and len(pts) == 2:
        o = rand_unit(rng) * bow
        pts = [pts[0], pts[0].lerp(pts[1], 0.5) + o - (pts[1] - pts[0]).normalized() * o.dot((pts[1] - pts[0]).normalized()), pts[1]]
    f = col or wood(rng, tint, moss)
    n = len(pts) - 1
    w, t = (w if isinstance(w, tuple) else (w, w)), (t if isinstance(t, tuple) else (t, t))
    st, v = rng.randrange(5) * 0.2, rng.random()
    rows = []
    for k, p in enumerate(pts):
        d = (pts[min(n, k + 1)] - pts[max(0, k - 1)]).normalized()
        s = V(up).cross(d)
        s = (s if s.length > 1e-3 else d.orthogonal()).normalized()
        q = d.cross(s)
        a = k / n
        hw, ht = (w[0] + (w[1] - w[0]) * a) / 2, (t[0] + (t[1] - t[0]) * a) / 2
        if k:
            v += (p - pts[k - 1]).length / 1.6
        rows.append(({(i, j): p + s * i * hw + q * j * ht for i in (-1, 1) for j in (-1, 1)}, s, q, d, v))
    for (a, s0, q0, _, v0), (b, s1, q1, _, v1) in zip(rows, rows[1:]):
        for key, c0, c1, o0, o1, thin in (("t", (-1, 1), (1, 1), q0, q1, 0), ("b", (1, -1), (-1, -1), -q0, -q1, 0), ("s", (1, 1), (1, -1), s0, s1, 1), ("s", (-1, -1), (-1, 1), -s0, -s1, 1)):
            if key in faces:
                p = [a[c0], a[c1], b[c1], b[c0]]
                u1 = st + (0.07 if thin else 0.185)
                quad(m, p, mat, [mulc(f(x, o), 0.8 if thin else 1.0) for x, o in zip(p, (o0, o0, o1, o1))], o0 + o1, [(st + 0.015, v0), (u1, v0), (u1, v1), (st + 0.015, v1)], [o0, o0, o1, o1])
    for key, r, sg in (("z", rows[0], -1), ("e", rows[-1], 1)):
        if key in faces:
            p = [r[0][c] for c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            quad(m, p, mat, [mulc(f(x, V((0, 0, 0))), 0.9) for x in p], r[3] * sg, [(st + 0.02, r[4]), (st + 0.1, r[4]), (st + 0.1, r[4] + 0.05), (st + 0.02, r[4] + 0.05)])


def pole(m, rng, a, b, r=0.06, tint=OLDOAK, sides=6, segs=3, sag=0.03, thin=0.88, caps=(None, "flat"), mat="planks", moss=0.35):
    """Round, crooked wood."""
    a, b, f = V(a), V(b), wood(rng, tint, moss)
    d = (b - a).normalized()
    s = d.orthogonal().normalized()
    q = d.cross(s)
    x, y = rng.uniform(-1, 1) * sag, rng.uniform(-1, 1) * sag
    pts = [a.lerp(b, k / segs) + (s * x + q * y) * math.sin(math.pi * k / segs) for k in range(segs + 1)]
    tube(m, pts, [r * (1 - (1 - thin) * k / segs) for k in range(segs + 1)], mat, sides=sides, tex_w=9, tex_h=1.6, colfn=lambda t, th, co: f(co, V((0, 0, 0))), cap0=caps[0], cap1=caps[1], cap_mat=mat, rng=rng)
    return pts


def line(m, pts, r=0.015, col=HEMP, sides=4, mat="detail"):
    c = C(col) if isinstance(col, str) else col
    tube(m, [V(p) for p in pts], r if isinstance(r, list) else [r] * len(pts), mat, sides=sides, colfn=lambda f, th, co: mulc(c, 0.8 + 0.22 * math.sin(f * 70 + th * 2)), cap1="flat", cap_mat=mat)


def sagline(m, a, b, sag=0.1, r=0.015, col=HEMP, n=6):
    a, b = V(a), V(b)
    line(m, [a.lerp(b, k / n) - UP * sag * math.sin(math.pi * k / n) for k in range(n + 1)], r, col)


def stone(m, rng, c, half, r=ID, col=None, bevel=0.03, wear=0.02, mat="granite", uv=0.9):
    """A hewn stone (44 triangles; bevel 0: 12)."""
    bm = _bm_box(half, min(bevel, min(half) * 0.35), 1, wear, rng)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(V(c)) @ r.to_4x4(), verts=bm.verts)
    bm.normal_update()
    o, k, col, base = (rng.random(), rng.random()), rng.uniform(0.78, 1.04), col or rockc(rng), box_uv(uv)
    m.add_bm(bm, mat, lambda f, l: (base(f, l)[0] + o[0], base(f, l)[1] + o[1]), lambda co, n: mulc(col(co, n), k), sharp=math.radians(40))
    bm.free()


def turned(m, at, prof, col, mat="detail", n=12, axis=UP, bump=0.0, seed=0.0):
    """Body of revolution [(radius, height)]."""
    c = C(col) if isinstance(col, str) else col
    k0 = len(m.faces)
    I.lathe(m, V(at), prof, c if callable(c) else (lambda co, nn: mulc(c, 0.75 + 0.3 * max(0, nn.z) + 0.15 * NO(co, 5))), mat, n=n, axis=axis, bump=bump, seed=seed)
    if mat in ("granite", "planks", "slates", "homespun"):  # the lathe's own picture is too small for big things
        m.faces[k0:] = [(f[0], tuple((u * 0.42, v * 0.42) for u, v in f[1]), *f[2:]) for f in m.faces[k0:]]


def bag(m, rng, at, s=1.0, lie=False, tint="#9a8f7a"):
    """A tied sack, slumped."""
    r = 0.24 * s
    ax = (flat(rng.uniform(0, 6)) + UP * 0.25).normalized() if lie else (UP + rand_unit(rng) * 0.12).normalized()
    c, sd = C(tint, rng.uniform(0.9, 1.05)), rng.uniform(0, 50)
    turned(m, V(at) + (UP * r * 0.8 if lie else V()), [(0, 0), (r * 0.85, 0.0), (r * 1.12, r * 0.45), (r * 1.08, r * 1.1), (r * 0.78, r * 1.8), (r * 0.28, r * 2.2), (r * 0.18, r * 2.3), (r * 0.4, r * 2.65), (0, r * 2.5)],
           lambda co, n: mulc(c, 0.6 + 0.35 * min(1, max(0, (co.z - at[2]) / r)) + 0.25 * NO(co, 4, sd)), "homespun", 10, ax, 0.14, sd)
    turned(m, V(at) + (UP * r * 0.8 if lie else V()) + ax * r * 2.25, [(r * 0.22, -r * 0.08), (r * 0.27, 0), (r * 0.22, r * 0.08)], HEMP, "homespun", 7, ax)


def flame(m, at, h=0.09, r=0.02, mat="glow_candle"):
    at, n = V(at), 5
    c = [C("#ffb860"), C("#ffe0a0")]
    ring_ = [at + flat(k * TAU / n) * r + UP * h * 0.32 for k in range(n)]
    for k in range(n):
        o = flat((k + 0.5) * TAU / n)
        quad(m, [ring_[k], ring_[(k + 1) % n], at + UP * h], mat, c[1], o)
        quad(m, [ring_[k], ring_[(k + 1) % n], at], mat, c[0], o - UP)


def wax(m, rng, at, h=0.16, r=0.03, lit=True, drip=True):
    """A tallow candle, bone coloured, run down on one side."""
    at = V(at)
    turned(m, at, [(r * (1.7 if drip else 1.0), 0), (r * 1.1, h * 0.12), (r, h * 0.9), (r * 0.7, h), (0, h * 0.94)], lambda co, n: mulc(C("#cdc3a8"), 0.7 + 0.35 * min(1, (co.z - at.z) / h)), "detail", 7)
    if lit:
        flame(m, at + UP * (h + 0.005), 0.085, 0.018)


def lamp(m, rng, at, s=1.0, lit=True, hang=0.0):
    """Horn lantern of black iron with a small hipped lid. at = its middle."""
    at = V(at)
    c = C(IRONC)
    for z, a, b in ((-0.17, 0.12, 0.1), (0.13, 0.13, 0.04)):
        lo, hi = [at + V((x * a, y * a, z)) * s for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [at + V((x * b, y * b, z + (0.04 if z < 0 else 0.1))) * s for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for k in range(4):
            j = (k + 1) % 4
            o = (lo[k] + lo[j]) / 2 - at
            quad(m, [lo[k], lo[j], hi[j], hi[k]], "metal_rust", c, V((o.x, o.y, 0.05)))
        quad(m, hi, "metal_rust", mulc(c, 1.2), UP)
        quad(m, lo, "metal_rust", mulc(c, 0.5), -UP)
    for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        bar(m, rng, [at + V((x * 0.095, y * 0.095, -0.14)) * s, at + V((x * 0.095, y * 0.095, 0.14)) * s], 0.02 * s, 0.02 * s, X, col=lambda co, n: c, mat="metal_rust", faces="tbs")
    if lit:
        turned(m, at - UP * 0.13 * s, [(0.035 * s, 0), (0.03 * s, 0.1 * s), (0, 0.1 * s)], "#d0c4a4", n=6)
        flame(m, at - UP * 0.03 * s, 0.13 * s, 0.034 * s)
    line(m, [at + V((math.cos(a) * 0.05, 0, 0.23 + math.sin(a) * 0.05)) * s for a in [k * TAU / 6 for k in range(7)]], 0.008 * s, IRONC, 3, "metal_rust")
    if hang:
        line(m, [at + UP * 0.27 * s, at + UP * (0.27 * s + hang)], 0.008, IRONC, 3, "metal_rust")


def sheaf(m, rng, at, h=0.7, axis=UP, tint="#86866a", mat="straw", n=11, r=None, band="#6e3a34", ears=True):
    """The sign of the faith: a sheaf of barley, bound once, its ears hanging. at = its foot."""
    at, ax = V(at), V(axis).normalized()
    q, r = ax.to_track_quat("Z", "Y").to_matrix(), r or h * 0.13
    c, n = C(tint), int(n * 1.5)
    for k in range(n):
        a = k * TAU / n + rng.uniform(-0.2, 0.2)
        o, w, k_ = q @ flat(a), rng.uniform(0.85, 1.15), rng.uniform(0.7, 1.05)
        e = at + ax * h * 0.86 * w + o * r * 1.9 * w
        tube(m, [at + o * r * 1.35 * w, at + ax * h * 0.42 + o * r * 0.55, at + ax * h * 0.68 + o * r * 1.1 * w, e], [r * 0.2, r * 0.17, r * 0.15, r * 0.05], mat, sides=3, tex_w=9, tex_h=0.5, colfn=lambda f, th, co: mulc(c, (0.6 + 0.45 * f) * k_))
        if ears:
            d = (ax * 0.75 + o * 0.75 + rand_unit(rng) * 0.2).normalized()
            card(m, at + ax * h * 0.6 * w + o * r * 0.6, d, rand_unit(rng), h * 0.56, h * 0.5, "barley", mulc(leafc("barley_pale", rng), rng.uniform(0.6, 0.85)), normal=(o * 0.6 + UP * 0.6), segs=2, sag=o * 0.35 - UP * 0.25, face=o + rand_unit(rng) * 0.6)
    tube(m, [at + ax * h * z for z in (0.02, 0.3, 0.44, 0.5, 0.72)], [r * 1.1, r * 0.85, r * 0.6, r * 0.6, r * 0.9], mat, sides=7, colfn=lambda f, th, co: mulc(c, 0.42), cap0="flat", cap1="flat", cap_mat=mat)
    turned(m, at + ax * h * 0.47, [(r * 0.78, -h * 0.035), (r * 0.86, 0), (r * 0.78, h * 0.035)], band, "detail", 9, ax)


def relief(m, o, right, up, strokes, w, col, mat="granite", h=0.5):
    """Raised strokes on a stone face: [(points in the face's own x, y), width factor]."""
    o, right, up = V(o), V(right).normalized(), V(up).normalized()
    n = right.cross(up).normalized()
    f = col if callable(col) else (lambda co, nn: col)
    for pts, k in strokes:
        p = [o + right * a + up * b for a, b in pts]
        for a, b in zip(p, p[1:]):
            d = (b - a).normalized()
            s, e = n.cross(d) * w * k / 2, d * w * k * 0.2
            top = [a - e, b + e]
            for sg in (-1, 1):
                q = [top[0] + n * w * k * h, top[1] + n * w * k * h, top[1] + s * sg, top[0] + s * sg]
                nn = (n * 0.75 + s.normalized() * sg * 0.65).normalized()
                quad(m, q, mat, [mulc(f(x, nn), g) for x, g in zip(q, (1.55, 1.55, 0.4, 0.4))], nn, [(x.dot(right) * 0.9, x.dot(up) * 0.9) for x in q], [nn] * 4)


def sign_sheaf(k=1.0, ears=3):
    """Strokes of a carved sheaf, k high, standing on 0."""
    out = []
    for j in range(-ears, ears + 1):
        t = j / ears
        out.append(([(t * 0.16 * k, 0), (t * 0.05 * k, 0.42 * k), (t * 0.2 * k, 0.74 * k), (t * 0.36 * k, (0.98 - 0.2 * t * t) * k)], 1.0))
        out.append(([(t * 0.36 * k, (0.98 - 0.2 * t * t) * k), (t * 0.46 * k, (0.86 - 0.24 * t * t) * k)] if j else [(0, 0.95 * k), (0, 1.1 * k)], 1.7))
    return out + [([(-0.11 * k, 0.42 * k), (0.11 * k, 0.42 * k)], 1.8)]


def sign_plough(k=1.0):
    """Strokes of a carved plough, about k wide."""
    return [([(-0.5 * k, 0.5 * k), (-0.22 * k, 0.24 * k), (0.12 * k, 0.24 * k), (0.52 * k, 0.36 * k)], 1.3), ([(-0.42 * k, 0.62 * k), (-0.12 * k, 0.24 * k), (0.0, 0.02 * k)], 1.1), ([(-0.16 * k, 0.03 * k), (0.02 * k, 0.0), (0.26 * k, 0.05 * k)], 2.0), ([(0.26 * k, 0.05 * k), (0.12 * k, 0.24 * k)], 1.1)]


def warp(m, k0, fn):
    for i in range(k0, len(m.verts)):
        m.verts[i] = V(fn(m.verts[i]))


def crooked(lean=0.03, side=0.0, sway_=0.08, ph=0.0, twist=0.0, z0=0.3):
    """Nothing here was built with a plumb line, and what was has given up."""
    def f(p):
        h = max(0.0, p.z - z0)
        a = twist * h
        c, s = math.cos(a), math.sin(a)
        return (p.x * c - p.y * s + lean * h + sway_ * (math.sin(h * 0.62 + ph) - math.sin(ph)), p.x * s + p.y * c + side * h + sway_ * 0.6 * (math.sin(h * 0.5 + ph * 2) - math.sin(ph * 2)), p.z)
    return f


def fit(m, most=6):
    """At most six materials: the nearest kin are joined; points nobody uses fall out."""
    for a, b in (("foliage_grass", "foliage"), ("stone_block", "granite"), ("greystone", "granite"), ("metal_iron", "metal_rust"), ("wood_end", "planks"), ("bark_dead", "planks"), ("bark_oak", "planks"), ("canvas", "homespun"), ("sack", "homespun"), ("gloss_glass", "detail"),
                 ("bone", "detail"), ("wicker", "straw"), ("metal_rust", "detail"), ("straw", "detail"), ("homespun", "detail"), ("detail", "plaster"), ("detail", "granite")):
        have = {f[3] for f in m.faces}
        if len(have) <= most:
            break
        if a in have:
            uv = (lambda t: (t[0] * 0.8, 1 - (1 - t[1]) * 0.8)) if a == "foliage_grass" else (lambda t: (0.42 + 0.06 * (t[0] % 1), 0.75 + 0.06 * (t[1] % 1))) if b == "plaster" else (lambda t: t)
            dim = {"straw": 0.5, "wicker": 0.5, "homespun": 0.6, "metal_rust": 0.8}.get(a, 1.0)  # their pictures were darker than the one they join
            m.faces = [(f[0], tuple(uv(t) for t in f[1]), tuple(mulc(c, dim) for c in f[2]) if dim < 1 else f[2], b, f[4]) if f[3] == a else f for f in m.faces]
    used = sorted({i for f in m.faces for i in f[0]})
    new = {i: k for k, i in enumerate(used)}
    m.verts = [m.verts[i] for i in used]
    m.faces = [(tuple(new[i] for i in f[0]), *f[1:]) for f in m.faces]
    return m


def ivy(m, rng, at, out, n=5, ln=(0.4, 0.8), spread=0.4, tone="ivy", up=False):
    """Ivy lying on a wall round `at`, hanging or climbing."""
    out = V(out).normalized()
    s = UP.cross(out).normalized() if abs(out.z) < 0.9 else X
    for _ in range(n):
        p = V(at) + s * rng.gauss(0, spread) + UP * rng.gauss(0, spread * 0.5) + out * rng.uniform(0.09, 0.17)
        d = (UP * (1 if up else -1) + s * rng.uniform(-0.7, 0.7) + out * 0.08).normalized()
        L = rng.uniform(*ln)
        if d.z < 0 and p.z < L + 0.05:
            d = -d
        p.z = max(0.0, p.z)
        card(m, p, d, s, L, L * 0.85, "ivy", mulc(leafc(tone, rng), rng.uniform(0.9, 1.3)), normal=(out * 0.75 + UP * 0.45), segs=1, face=(out + rand_unit(rng) * 0.35))


def climb(m, rng, a, b, out, n=14, wide=0.5, ln=(0.55, 1.05)):
    """Ivy that has climbed from a to b, dense below."""
    a, b = V(a), V(b)
    for k in range(n):
        t = (k / n) ** 1.3
        ivy(m, rng, a.lerp(b, t), out, 1, ln, wide * (1 - 0.7 * t), "ivy", rng.random() < 0.5)


def pebbles(m, rng, at, n=5, spread=0.8, s=(0.08, 0.2), col=None, mat="granite"):
    for _ in range(n):
        k = rng.uniform(*s)
        stone(m, rng, V((at[0] + rng.uniform(-1, 1) * spread, at[1] + rng.uniform(-1, 1) * spread, k * 0.3)), (k * 1.2, k * 0.85, k * 0.6), rot(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 3)), col, 0.03, 0.02, mat)


# ================================================================ walls. A wall is made lying in its own x (along), z (height, true), outside = -Y

def inop(ops, x, z, pad=0.0):
    return any(abs(x - o[1]) < o[3] / 2 + pad and o[2] - pad < z < o[2] + o[4] + pad for o in ops)


def panel(s, L, z0, top, ops, mat, col, y=0.0, uv=0.4, step=0.9, bulge=0.02, sd=0.0, back=None):
    """The wall's skin, open where the openings are, cut to the roof line top(x)."""
    xs = {0.0, L} | {round(L * k / max(1, round(L / step)), 4) for k in range(1, max(1, round(L / step)))}
    xs = {x for x in xs if not any(abs(x - e) < 0.12 for o in ops for e in (o[1] - o[3] / 2, o[1] + o[3] / 2))} | {0.0, L} | {round(e, 4) for o in ops for e in (o[1] - o[3] / 2, o[1] + o[3] / 2) if 0 < e < L}
    xs = sorted(xs)
    hi = max(top(x) for x in xs)
    n = max(1, round((hi - z0) / step))
    zs = {round(z0 + (hi - z0) * k / n, 4) for k in range(n + 1)}
    zs = sorted({z for z in zs if z in (round(z0, 4), round(hi, 4)) or not any(abs(z - e) < 0.12 for o in ops for e in (o[2], o[2] + o[4]))} | {round(e, 4) for o in ops for e in (o[2], o[2] + o[4]) if z0 < e < hi})
    pt = lambda x, z: V((x, y - bulge * (1 + 1.5 * NO((x, z, sd), 1.1)) * (0.02 < x < L - 0.02), z))  # noqa: E731
    for x0, x1 in zip(xs, xs[1:]):
        t0, t1 = top(x0), top(x1)
        for a, b in zip(zs, zs[1:]):
            if a >= max(t0, t1) or inop(ops, (x0 + x1) / 2, (a + b) / 2):
                continue
            p = [pt(x0, min(a, t0)), pt(x1, min(a, t1)), pt(x1, min(b, t1)), pt(x0, min(b, t0))]
            quad(s, p, mat, [col(q, -Y) for q in p], -Y, [(q.x * uv + sd, q.z * uv) for q in p])
            if back is not None:
                q = [v + Y * back for v in p]
                quad(s, q, mat, [mulc(col(v, Y), 0.8) for v in q], Y, [(v.x * uv + sd + 0.4, v.z * uv) for v in q])


def pillow(s, rng, x0, x1, z0, z1, y, d, col, k=1.0, mat="granite", inset=0.045, sd=0.0):
    """One face stone of a wall, rounded into its joints (10 triangles)."""
    i = min(inset, (x1 - x0) * 0.25, (z1 - z0) * 0.25)
    j = lambda: rng.uniform(0.6, 1.6) * i  # noqa: E731
    r = [V((x0, y, z0)), V((x1, y, z0)), V((x1, y, z1)), V((x0, y, z1))]
    d *= rng.uniform(0.6, 1.25)
    f = [V((x0 + j(), y - d, z0 + j())), V((x1 - j(), y - d, z0 + j())), V((x1 - j(), y - d, z1 - j())), V((x0 + j(), y - d, z1 - j()))]
    e = [V((-1, 0, -1)), V((1, 0, -1)), V((1, 0, 1)), V((-1, 0, 1))]
    nf, nr = [(-Y + v * 0.3).normalized() for v in e], [(-Y * 0.4 + v * 0.7).normalized() for v in e]
    cf, cr = [mulc(col(p, n), k) for p, n in zip(f, nf)], [mulc(col(p, n), k * 0.5) for p, n in zip(r, nr)]
    o = (rng.random(), rng.random())
    uv = lambda p: (p.x * 0.8 + o[0], p.z * 0.8 + o[1])  # noqa: E731
    quad(s, f, mat, cf, -Y, [uv(p) for p in f], nf)
    for a in range(4):
        b = (a + 1) % 4
        quad(s, [r[a], r[b], f[b], f[a]], mat, [cr[a], cr[b], cf[b], cf[a]], e[a] + e[b] - Y * 0.6, [uv(p) for p in (r[a], r[b], f[b], f[a])], [nr[a], nr[b], nf[b], nf[a]])


def rubblework(s, rng, L, z0, top, ops, col=None, cover=0.6, course=0.34, wide=(0.35, 0.75), d=0.05, quoins=(True, True), y=0.0, base="granite", back=None):
    """Fieldstone wall: a rough skin of mortar and small stones, the greater stones standing out of it, squared ones at the corners."""
    col = col or rockc(rng)
    sd = rng.uniform(0, 9)
    panel(s, L, z0, top, ops, base, lambda p, n: mulc(col(p, n), 0.62), y, 0.7, 1.0, 0.0, sd, back)
    z, j = z0, 0
    hi = max(top(L * k / 12) for k in range(13))
    while z < hi - 0.08:
        h = course * rng.uniform(0.85, 1.15)
        x = 0.0
        while x < L - 0.05:
            q0 = quoins[0] and x == 0.0
            w = (0.5 if j % 2 else 0.3) if q0 else rng.uniform(*wide)
            left = L - x - w
            q1 = quoins[1] and left < 0.02
            if quoins[1] and 0.02 < left < 0.6:
                w = L - x - (0.3 if j % 2 else 0.5) if L - x > 0.62 else L - x
            elif left < wide[0] * 0.6:
                w = L - x
            q1 = quoins[1] and x + w > L - 0.02
            c, zc = x + w / 2, z + h / 2
            clear = not any(inop(ops, xx, zz, 0.02) for xx in (x + 0.04, c, x + w - 0.04) for zz in (z + 0.04, z + h - 0.04))
            if clear and z + h < min(top(x), top(x + w)) + 0.06 and (q0 or q1 or rng.random() < cover * (0.75 + 0.6 * NO((c, z, sd), 0.8))):
                pillow(s, rng, x + 0.01, x + w - 0.01, z + 0.01, z + h - 0.01, y, d * (1.3 if q0 or q1 else 1), col, rng.uniform(0.75, 1.08))
            x += w
        z += h
        j += 1


def leaf_(s, rng, x, z, w, h, side=1, ang=0.0, y=-0.02, tint=BOARD, n=3, drop=0.0, straps=True, faces="tbse"):
    """A door or shutter of boards, hung at x, opening outwards by ang; side = 1: it lies towards +x."""
    q = M()
    c = [wood(rng, tint, 0.2) for _ in range(n)]
    for k in range(n):
        xx = (k + 0.5) * w / n
        bar(q, rng, [(xx, 0, z), (xx, 0, z + h)], w / n - 0.008, 0.035, -Y, col=c[k], faces=faces)
    for f in (0.18, 0.8):
        bar(q, rng, [(0.02, -0.03, z + h * f), (w - 0.03, -0.03, z + h * f)], 0.08 if h < 1.4 else 0.1, 0.025, -Y, col=(lambda co, nn: C(IRONC)) if straps else wood(rng, DARK), faces="tse")
    r = RZ(-ang if side > 0 else ang)
    k0 = len(q.verts)
    if side < 0:
        for i in range(k0):
            q.verts[i].x *= -1
        q.faces = [(f[0][::-1], f[1][::-1], f[2][::-1], f[3], tuple(V((-n_.x, n_.y, n_.z)) for n_ in f[4][::-1])) for f in q.faces]
    if drop:  # hangs by its lower hinge only
        t = Matrix.Rotation(drop, 3, "Y")
        o = V((0, 0, z + h * 0.18))
        q.verts = [o + t @ (v - o) for v in q.verts]
    into(s, q, (x, y, 0), r)


def opening(s, rng, op, tint=TIMBER, deep=0.2, jamb=None):
    """What stands in an opening: (kind, middle x, sill z, width, height, options). Kinds: win, door, hole (a dark way in), none.
    options: lit, shut = (left, right) angles of the shutters or None, boards = n nailed across, ajar, bars, arch"""
    kind, x, z, w, h, o = (*op, {})[:6] if len(op) == 5 else op
    if kind == "none":
        return
    deep = o.get("deep", deep)
    x0, x1, z1 = x - w / 2, x + w / 2, z + h
    rc = wood(rng, tint, 0.1, 0.7) if jamb is None else jamb
    rm = "planks" if jamb is None else "granite"
    for p, out in (([(x0, 0, z), (x0, deep, z), (x0, deep, z1), (x0, 0, z1)], X), ([(x1, 0, z), (x1, deep, z), (x1, deep, z1), (x1, 0, z1)], -X), ([(x0, 0, z1), (x1, 0, z1), (x1, deep, z1), (x0, deep, z1)], -UP), ([(x0, 0, z), (x1, 0, z), (x1, deep, z), (x0, deep, z)], UP)):
        quad(s, p, rm, [mulc(rc(V(q), V(out)), 0.9 if q[1] == 0 else 0.4) for q in p], out)
    p = [V((x0, deep, z)), V((x1, deep, z)), V((x1, deep, z1)), V((x0, deep, z1))]
    if o.get("lit"):
        c = V((x + w * 0.12, deep, z + h * 0.36))
        for a in range(4):
            quad(s, [p[a], p[(a + 1) % 4], c], "plaster", [C("#5c4630"), C("#5c4630"), C("#e8b468")], -Y)
        flame(s, c + V((0, -0.035, -0.04)), 0.17, 0.035)
    else:
        quad(s, p, "planks", [mulc(PITCH, 1.0)] * 2 + [C("#2c3436")] * 2 if kind == "win" else [PITCH] * 4, -Y)
    fr = wood(rng, tint, 0.3)
    if kind == "win":
        for a in range(1, o.get("nx", 2)):
            xx = x0 + w * a / o.get("nx", 2)
            bar(s, rng, [(xx, deep - 0.05, z), (xx, deep - 0.05, z1)], 0.045, 0.04, -Y, col=fr, faces="ts")
        for a in range(1, o.get("nz", 3)):
            zz = z + h * a / o.get("nz", 3)
            bar(s, rng, [(x0, deep - 0.045, zz), (x1, deep - 0.045, zz)], 0.03, 0.03, -Y, col=fr, faces="ts")
        if jamb is None:
            bar(s, rng, [(x0 - 0.14, -0.08, z - 0.03), (x1 + 0.14, -0.08, z - 0.03 + rng.uniform(-0.02, 0.02))], 0.2, 0.07, UP, col=fr, faces="tbsze")
        sh = o.get("shut")
        if sh:
            for sd, a in zip((-1, 1), sh):
                if a is not None:  # folded back against the wall = pi; a hinge at the outer edge
                    xh = x0 if sd < 0 else x1
                    leaf_(s, rng, xh, z - 0.02, w / 2 + 0.02, h + 0.04, -sd, a, -0.1, o.get("paint", BOARD), 2, o.get("drop", 0.0) if sd > 0 else 0.0)
    elif kind == "door":
        a = o.get("ajar", 0.0)
        leaf_(s, rng, x0 + 0.02, z + 0.02, w - 0.04, h - 0.03, 1, 0, deep - 0.04 if not a else deep - 0.03, o.get("paint", "#847868"), 4) if not a else leaf_(s, rng, x0 + 0.02, z + 0.02, w - 0.04, h - 0.03, 1, a, -0.02, o.get("paint", "#847868"), 4)
        if not a:
            line(s, [(x1 - 0.14 + 0.05 * math.cos(t), deep - 0.09, z + h * 0.48 + 0.05 * math.sin(t)) for t in [k * TAU / 6 for k in range(7)]], 0.011, IRONC, 4)
    for k in range(o.get("boards", 0)):
        zz = z + h * (k + 0.6) / o["boards"] - 0.05
        t = rng.uniform(-0.22, 0.22)
        bar(s, rng, [(x0 - rng.uniform(0.1, 0.25), -0.1 - 0.012 * k, zz - t * w / 2), (x1 + rng.uniform(0.1, 0.25), -0.1 - 0.012 * k, zz + t * w / 2)], rng.uniform(0.13, 0.19), 0.03, -Y, BOARD, faces="tsze")


def framing(s, rng, L, z0, z1, top, ops, tint=TIMBER, bay=1.05, style="mix", rail=0.45, sill=True, plate=True, w=0.17, prot=0.05):
    """The oak skeleton in front of the daub: posts, rails, braces."""
    y = -prot + 0.04
    kw = dict(faces="ts", tint=tint)

    def b(p, q, ww=w, bow=0.02):
        bar(s, rng, [V((p[0], y - rng.uniform(0, 0.02), p[1])), V((q[0], y - rng.uniform(0, 0.02), q[1]))], ww * rng.uniform(0.9, 1.1), 0.1, -Y, bow=bow, **kw)
    gable = top(L / 2) > z1 + 0.05
    edges = sorted({round(e, 3) for o in ops for e in (o[1] - o[3] / 2 - w * 0.45, o[1] + o[3] / 2 + w * 0.45)})
    posts = [w * 0.5] + [e for e in edges if 0.25 < e < L - 0.25] + [L - w * 0.5]
    more = []
    for a, c in zip(posts, posts[1:]):
        if any(a < o[1] < c for o in ops):
            continue
        n = max(1, round((c - a) / bay))
        more += [a + (c - a) * k / n for k in range(1, n)]
    posts = sorted(posts + more)
    for x in posts:
        zt = min(z1, top(x)) if not gable else top(x) - 0.03
        if zt - z0 > 0.25:
            b((x + rng.uniform(-0.02, 0.02), z0), (x, zt))
    if sill:
        b((0, z0 + 0.09), (L, z0 + 0.09), 0.2)
    if plate:
        b((0, z1 - 0.1), (L, z1 - 0.1), 0.2)
    zr = z0 + (z1 - z0) * rail
    for a, c in zip(posts, posts[1:]):
        inside = [o for o in ops if a < o[1] < c]
        if inside:
            o = inside[0]
            if o[0] in ("win", "hole") and o[2] - z0 > 0.5:
                b((a, o[2] - 0.12), (c, o[2] - 0.12), 0.13)
                if rng.random() < 0.6 and o[2] - z0 > 0.7:
                    b((a, z0 + 0.18), ((a + c) / 2, o[2] - 0.18), 0.11)
                    b((c, z0 + 0.18), ((a + c) / 2, o[2] - 0.18), 0.11)
            if o[2] + o[4] < z1 - 0.2:
                b((a, o[2] + o[4] + 0.07), (c, o[2] + o[4] + 0.07), 0.14)
            continue
        if c - a < 0.45:
            continue
        zz = zr + rng.uniform(-0.05, 0.05)
        kind = style if style != "mix" else rng.choice(("rail", "slash", "bow", "x"))
        if kind != "slash":
            b((a, zz), (c, zz), 0.13)
        if kind == "slash":
            p, q = (a, c) if (a + c) / 2 < L / 2 else (c, a)
            b((p, z0 + 0.15), (q, z1 - 0.2), 0.15)
        elif kind == "x":
            b((a, z0 + 0.18), (c, zz - 0.06), 0.11)
            b((c, z0 + 0.18), (a, zz - 0.06), 0.11)
        elif kind == "bow":
            sg = 1 if (a + c) / 2 < L / 2 else -1
            p0, p1 = (a, c) if sg > 0 else (c, a)
            bar(s, rng, [V((p0, y - 0.01, z1 - 0.95)), V((p0 + (p1 - p0) * 0.3, y - 0.01, z1 - 0.5)), V((p0 + (p1 - p0) * 0.85, y - 0.01, z1 - 0.15))], 0.13, 0.1, -Y, **kw)
    if gable:  # collars across the gable
        for z in (z1 + 1.15, z1 + 2.2, z1 + 3.2):
            xs = [L * k / 60 for k in range(61) if top(L * k / 60) > z + 0.1]
            if xs and xs[-1] - xs[0] > 0.6 and not inop(ops, L / 2, z):
                b((xs[0], z), (xs[-1], z), 0.15)


def storey(m, rng, pts, z0, z1, ops=None, kind="frame", tops=None, tint=TIMBER, daub=DAUB, style="mix", joists=(), floor=True, skip=(), corners=True, cover=0.6, bay=1.05, col=None, dc=None, w=0.17, closed=True, course=0.36, wide=(0.35, 0.75)):
    """One floor on the outline pts (seen from above against the clock; side 0 = the front). ops, tops: by side."""
    ops, tops = ops or {}, tops or {}
    n = len(pts)
    pts = [V((p[0], p[1], 0)) for p in pts]
    sc, dc = col or rockc(rng), dc or daubc(rng, daub)
    for k in range(n if closed else n - 1):
        if k in skip:
            continue
        a, b = pts[k], pts[(k + 1) % n]
        L = (b - a).length
        s, o = M(), ops.get(k, [])
        r = RZ(math.atan2((b - a).y, (b - a).x))
        top = tops.get(k, lambda x: z1)
        loc = lambda f: (lambda p, nn: f(a + r @ V(p), r @ V(nn)))  # noqa: E731,B023
        if kind == "stone":
            rubblework(s, rng, L, z0, top, o, loc(sc), cover, course, wide)
            for q in o:
                opening(s, rng, q, tint, 0.26, loc(sc) if q[0] == "win" else None)
                bar(s, rng, [(q[1] - q[3] / 2 - 0.22, -0.02, q[2] + q[4] + 0.1), (q[1] + q[3] / 2 + 0.22, -0.02, q[2] + q[4] + 0.1)], 0.22, 0.16, -Y, tint, faces="tsze", bow=0.02)
        else:
            panel(s, L, z0, top, o, "plaster", loc(dc), sd=rng.uniform(0, 9))
            framing(s, rng, L, z0, z1, top, o, tint, bay, style, w=w)
            for q in o:
                opening(s, rng, q, tint)
        into(m, s, a, r)
        if k in joists:
            out = r @ -Y
            for i in range(max(2, round(L / 0.62))):
                p = a + r @ V((0.3 + (L - 0.6) * i / (max(2, round(L / 0.62)) - 1), 0, 0)) + UP * (z0 - 0.09)
                bar(m, rng, [p - out * 0.5, p + out * rng.uniform(0.1, 0.17)], 0.15, 0.17, UP, tint, faces="tbse")
    if kind != "stone" and corners:
        for k in range(n):
            if k in skip and (k - 1) % n in skip:
                continue
            q = tops.get(k, lambda x: z1)(0) if k in tops else z1
            d = (pts[k] - (pts[k - 1] + pts[(k + 1) % n]) / 2).normalized()
            bar(m, rng, [pts[k] + d * 0.015 + UP * z0, pts[k] + d * 0.015 + UP * min(q, z1)], 0.23, 0.23, d if n > 4 else -Y, tint, faces="tbs")
    if floor and joists:
        for k in range(1, n - 1):
            quad(m, [pts[0] + UP * z0, pts[k] + UP * z0, pts[k + 1] + UP * z0], "planks", C(DARK, 0.6), -UP)


def box(x, y, w, d):
    return [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]


# ================================================================ roofs

def roof(m, rng, eave, ridge, bell=0.08, tint=SLATE, skip=None, rag=0.06, lift=0.055, under=True, wavy=0.05, course=0.48, moss=0.5, k=1.0, fall=0.0):
    """Slates laid in stepped courses between two lines of points (eave and ridge, the ridge may be one point repeated). bell = how
    hollow the slope hangs; skip(u, v) = fallen; -> Q(i, t, h): a point on it. Every course is two rows of the picture."""
    e, r = [V(p) for p in eave], [V(p) for p in ridge]
    n, sd = len(e) - 1, rng.uniform(0, 90)
    length = sum((b - a).length for a, b in zip(e, r)) / (n + 1)
    rows = max(2, round(length / course))
    nn = []
    for i in range(n):
        q = (e[i + 1] - e[i]).cross((r[i] + r[i + 1] - e[i] - e[i + 1]) / 2).normalized()
        nn.append(q if q.z >= 0 else -q)
    nv = [(nn[max(0, i - 1)] + nn[min(n - 1, i)]).normalized() for i in range(n + 1)]

    def Q(i, t, h=0.0):
        j = min(n - 1, int(i))
        f = i - j
        a, b, no = e[j].lerp(e[j + 1], f), r[j].lerp(r[j + 1], f), nv[j].lerp(nv[j + 1], f)
        p = a.lerp(b, t)
        p.z -= bell * (b.z - a.z) * math.sin(math.pi * min(1, max(0, t)))
        return p + no * (h + wavy * NO(p, 0.75, sd) * (1 if 0 < t < 1 else 0.5))
    widths = [sum((Q(i + 1, t) - Q(i, t)).length for i in range(n)) for t in (0, 1)]
    c, g = C(tint), mulc(MOSS, 1.35)
    for j in range(rows):
        t0, t1 = j / rows, min(1.0, (j + 1.2) / rows)
        w0, w1 = widths[0] + (widths[1] - widths[0]) * t0, widths[0] + (widths[1] - widths[0]) * t1
        for i in range(n):
            if skip and skip((i + 0.5) / n, (j + 0.5) / rows):
                continue
            up = (Q(i + 0.5, t1) - Q(i + 0.5, t0)).normalized()
            dr, dl, li = rng.uniform(0, rag) + 0.03, rng.uniform(0, rag) + 0.03, lift * rng.uniform(0.75, 1.3)
            if rng.random() < fall:
                dr, dl = dr + 0.16, dl + 0.1
            a, b, d, f = Q(i, t0, li) - up * dl, Q(i + 1, t0, li) - up * dr, Q(i + 1, t1, 0.006), Q(i, t1, 0.006)
            kk = k * rng.uniform(0.8, 1.06)
            cc = []
            for p in (a, b, d, f):
                q = mulc(c, kk * (0.86 + 0.22 * NO(p, 0.8, sd)))
                cc.append(mixc(q, g, moss * smooth01(0.1 + NO(p, 0.7, sd + 7) * 2.2 + 0.25 * (1 - t0))))
            v0 = j * 0.2 + sd // 1 * 0.1
            uv = [((i / n - 0.5) * w0 / 2.4, v0 - 0.02), (((i + 1) / n - 0.5) * w0 / 2.4, v0 - 0.02), (((i + 1) / n - 0.5) * w1 / 2.4, v0 + 0.24), ((i / n - 0.5) * w1 / 2.4, v0 + 0.24)]
            quad(m, [a, b, d, f], "slates", cc, nn[i], uv)
            quad(m, [a, b, b - nn[i] * li, a - nn[i] * li], "slates", mulc(cc[0], 0.45), -up, [uv[0], uv[1], (uv[1][0], uv[1][1] + 0.02), (uv[0][0], uv[0][1] + 0.02)])
    if under:
        rr = rows if skip else 3
        dk = C(DARK, 0.75)
        for j in range(rr):
            for i in range(n):
                if skip and skip((i + 0.5) / n, (j + 0.5) / rr):
                    continue
                quad(m, [Q(i, j / rr, -0.045), Q(i + 1, j / rr, -0.045), Q(i + 1, (j + 1) / rr, -0.045), Q(i, (j + 1) / rr, -0.045)], "planks", dk, -nn[i])
    return Q


def span(a, b, n, sag=0.0, out=None, rng=None, wob=0.0):
    """n + 1 points from a to b, hanging in the middle."""
    a, b = V(a), V(b)
    return [a.lerp(b, k / n) - UP * sag * math.sin(math.pi * k / n) + (UP * rng.uniform(-wob, wob) if rng and 0 < k < n else V()) for k in range(n + 1)]


def ridge_cap(m, rng, pts, tint=SLATE, w=0.17, drop=0.13, step=0.42):
    """Bent ridge stones, each lying a little differently."""
    pts = [V(p) for p in pts]
    L = sum((b - a).length for a, b in zip(pts, pts[1:]))
    n = max(1, round(L / step))
    f = rockc(rng, tint, 0.6, 0)
    for k in range(n):
        (a, d), (b, _) = point_on(pts, k / n), point_on(pts, min(1, (k + 1.12) / n))
        s = UP.cross(d).normalized()
        t, z, kk = rng.uniform(-0.03, 0.03), rng.uniform(0.03, 0.06), rng.uniform(0.7, 1.0)
        A, B_ = a + UP * z + s * t, b + UP * (z - 0.02) - s * t
        for sg in (-1, 1):
            o = (UP * 0.7 + s * sg).normalized()
            p = [A, B_, B_ + s * sg * w - UP * drop, A + s * sg * w - UP * drop]
            quad(m, p, "slates", [mulc(f(q, o), kk) for q in p], o, [(0.02, 0.32), (0.1, 0.32), (0.1, 0.38), (0.02, 0.38)])
        quad(m, [A, A + s * w - UP * drop, A - s * w - UP * drop], "slates", mulc(C(tint), 0.35), -d)
        if k == n - 1:
            quad(m, [B_, B_ + s * w - UP * drop, B_ - s * w - UP * drop], "slates", mulc(C(tint), 0.35), d)


def rise(t, z0, z1, bell):
    return z0 + (z1 - z0) * (t - bell * math.sin(math.pi * min(1, max(0, t))))


def gabled(m, rng, x0, x1, y0, y1, ze, zr, over=(0.4, 0.4), ridge=None, bell=0.08, tint=SLATE, sag=0.15, skip=(None, None), n=None, verge=True, off=0.0, shift=0.0, moss=0.5, barge=TIMBER, k=1.0, cap=True, fall=0.03, sides=(0, 1), low=(0.0, 0.0)):
    """Steep two-sided roof, ridge along Y. x0, x1 = the walls' faces, ze = their tops, over = (beyond the gables, beyond the eaves).
    off = the ridge stands off the middle, shift = its far end leans aside. -> top(x) for the gable walls, the ridge's points"""
    xm, ze = (x0 + x1) / 2 + off, ze + 0.16  # over the wall plate
    n = n or max(4, round((y1 - y0 + 2 * over[0]) / 0.62))
    rg = span((xm, y0 - over[0], zr), (xm + shift, y1 + over[0], zr), n, sag, None, rng, 0.03)
    Qs, drops = [], []
    for sg, xw, sk, lo in ((-1, x0, skip[0], low[0]), (1, x1, skip[1], low[1])):
        half = abs(xw - xm)
        xe = xw + sg * (over[1] + lo)
        T = half + over[1] + lo
        tw = (over[1] + lo) / T  # where the wall stands under the slope
        g = tw - bell * math.sin(math.pi * tw)
        z0 = (ze - zr * g) / (1 - g)
        ev = span((xe, y0 - over[0], z0), (xe, y1 + over[0], z0), n, sag * 0.4, None, rng, 0.03)
        if (sg + 1) // 2 in sides:
            Q = roof(m, rng, ev, rg, bell, tint, sk, moss=moss, k=k, fall=fall)
            Qs.append(Q)
            if verge:
                for i, yy in ((0, -0.03), (n, 0.03)):
                    if not (sk and sk(0.02 if i == 0 else 0.98, 0.5)):
                        bar(m, rng, [Q(i, t, 0.03) + V((0, yy, -0.07)) for t in (-0.02, 0.33, 0.66, 1.0)], 0.06, 0.24, UP, barge, faces="tbsz")
        drops.append((xe, T, z0))

    def top(x):
        xe, T, z0 = drops[0] if x < xm else drops[1]
        return rise(abs(x - xe) / T, z0, zr, bell) - 0.07
    if cap:
        ridge_cap(m, rng, [p + UP * 0.02 for p in rg], tint)
    return top, rg


def hat(m, rng, c, r, h, n=8, bend=(0, 0), ph=None, bell=0.12, tint=SLATE, over=0.25, moss=0.4, tip=True, drop=0.3, k=1.0, skip=None, rag=0.05):
    """A pointed roof over an n-cornered tower, its top bent. c = (x, y, z of the wall's top). -> the tip"""
    c = V(c)
    ph = -math.pi / 2 - math.pi / n if ph is None else ph
    apex = c + V((bend[0], bend[1], h))
    m0 = len(m.verts)
    corner = [c + flat(ph + k_ * TAU / n) * (r + over) - UP * drop for k_ in range(n + 1)]
    ev = [p for a, b in zip(corner, corner[1:]) for p in (a, (a + b) / 2 * 0.985 + c * 0.015 - UP * (0.0))] + [corner[-1]] if n < 7 else corner
    top = V((c.x, c.y, apex.z))
    roof(m, rng, ev, [top] * len(ev), bell, tint, skip, rag, 0.05, True, 0.02, 0.48, moss, k)
    z0, H = c.z - drop, h + drop

    def f(p):
        t = max(0.0, (p.z - z0) / H)
        return (p.x + bend[0] * t ** 2.2, p.y + bend[1] * t ** 2.2, p.z)
    warp(m, m0, f)
    if tip:
        line(m, [apex - UP * 0.25, apex + UP * 0.18, apex + UP * 0.34 + V((bend[0], bend[1], 0)) * 0.12], [0.07, 0.045, 0.02], IRONC, 5)
    return apex


def chimney(m, rng, x, y, z0, z1, w=0.6, d=0.6, lean=(0.0, 0.0), pots=1, cover=0.8, course=0.34):
    """A crooked stack of fieldstone, corbelled at the top."""
    s, col = M(), rockc(rng, "#b8b2a8", 0.45, 0.25)
    storey(s, rng, box(0, 0, w, d), z0, z1 - 0.32, kind="stone", cover=cover, col=col, course=course, wide=(0.35, 0.75) if course < 0.4 else (0.45, 0.9))
    for k, (z, g) in enumerate(((z1 - 0.27, 0.07), (z1 - 0.12, 0.13))):
        stone(s, rng, (0, 0, z), (w / 2 + g, d / 2 + g, 0.08), ID, col, 0.025)
    quad(s, box3(0, 0, w * 0.7, d * 0.7, z1 - 0.03), "planks", PITCH, UP)
    for k in range(pots):
        px = (k - (pots - 1) / 2) * 0.32
        turned(s, (px, 0, z1 - 0.06), [(0.13, 0), (0.11, 0.1), (0.1, 0.34), (0.13, 0.38), (0.12, 0.44), (0.08, 0.44), (0.07, 0.2)], "#8a7468", "planks", 8, axis=(UP + rand_unit(rng) * 0.1).normalized())
    warp(s, 0, lambda p: (p.x + lean[0] * (p.z - z0), p.y + lean[1] * (p.z - z0), p.z))
    into(m, s, (x, y, 0))


def box3(x, y, w, d, z):
    return [V((p[0], p[1], z)) for p in box(x, y, w, d)]


def dormer(m, rng, at, yaw=0.0, w=1.1, h=1.0, deep=1.6, rh=0.95, op=None, tint=SLATE, daub=DAUB):
    """A little gabled window out of a roof. at = the middle of its front's foot; it looks to -Y before yaw."""
    s = M()
    z = V(at).z
    top, _ = gabled(s, rng, -w / 2, w / 2, 0, deep, z + h, z + h + rh, (0.22, 0.2), bell=0.06, tint=tint, sag=0.03, n=3)
    o = op or ("win", w / 2, z + 0.2, w * 0.55, h * 0.75, {})
    storey(s, rng, box(0, deep / 2, w, deep), z, z + h, {0: [(o[0], w / 2, *o[2:])]}, tops={0: lambda x: top(x - w / 2)}, daub=daub, style="rail", skip=(2,), bay=9, floor=False, w=0.12)
    into(m, s, (at[0], at[1], 0), RZ(yaw))


def doorstep(m, rng, x, y, w=1.3, n=2, h=0.17, d=0.36, yaw=0.0):
    r = RZ(yaw)
    for k in range(n):
        stone(m, rng, V((x, y, 0)) + r @ V((rng.uniform(-0.04, 0.04), -d * (n - 1 - k) - d * 0.35, h * (k + 0.5) - 0.02)), (w / 2 + 0.12 * (n - 1 - k), d * 0.62, h / 2), r @ RZ(rng.uniform(-0.04, 0.04)), None, 0.035)


def foot(m, rng, pts, n=12, h=(0.3, 0.6)):
    """Grass and nettles along the outline pts of a building."""
    pts = [V((p[0], p[1], 0)) for p in pts]
    c = sum(pts, V()) / len(pts)
    for _ in range(n):
        k = rng.randrange(len(pts))
        p = pts[k].lerp(pts[(k + 1) % len(pts)], rng.random())
        p += (p - c).normalized() * rng.uniform(0.02, 0.18)
        if rng.random() < 0.2:
            tuft(m, rng, p, rng.uniform(h[0] * 1.1, h[1] * 1.3), 2, "nettle", "nettle", 0.8, 0.1)
        else:
            tuft(m, rng, p, rng.uniform(*h), 2)


def bracket_sign(m, rng, at, out, ln=0.95, board=(0.62, 0.5), draw=None, side=None, tint=BOARD, lampz=False):
    """A hanging board on an iron arm: at = on the wall, out = away from it. draw(M, middle, right, up) paints both sides."""
    at, out = V(at), V(out).normalized()
    line(m, [at, at + out * ln], 0.022, IRONC, 5, "metal_rust")
    line(m, [at - UP * 0.5, at - UP * 0.42 + out * ln * 0.35, at - UP * 0.1 + out * ln * 0.75, at + out * ln * 0.8], 0.016, IRONC, 4, "metal_rust")
    line(m, [at + out * ln, at + out * (ln + 0.09) + UP * 0.05, at + out * (ln + 0.04) + UP * 0.13], 0.018, IRONC, 4, "metal_rust")
    if draw is None:
        return
    s = M()
    w, h = board
    n = out.cross(UP).normalized()
    c = at + out * (ln * 0.55) - UP * (0.12 + h / 2)
    r = Matrix((out, -n, UP)).transposed()
    for k in range(3):
        z = h * ((k + 0.5) / 3 - 0.5)
        bar(s, rng, [(-w / 2 * (1 if k < 2 else 0.86), 0, z), (w / 2 * (1 if k < 2 else 0.86), 0, z)], h / 3 - 0.006, 0.035, -Y, tint)
    draw(s, V((0, -0.022, 0)), X, UP)
    draw(s, V((0, 0.022, 0)), -X, UP)
    for x in (-w * 0.36, w * 0.36):
        line(s, [(x, 0, h / 2 - 0.02), (x * 1.02, 0, h / 2 + 0.13)], 0.01, IRONC, 3, "metal_rust")
    into(m, s, c, r @ Matrix.Rotation(rng.uniform(-0.12, 0.12), 3, "X"))


# ================================================================ the houses

def house_gable(rng):
    """The corn chandler's: three floors, each leaning out over the last, a hoist in the gable. Its door is boarded from the outside."""
    m = M()
    P0, P1, P2 = box(0, 0, 3.9, 4.9), box(0.05, -0.12, 4.3, 5.5), box(0.1, -0.3, 4.6, 6.1)
    storey(m, rng, P0, -0.3, 2.35, {0: [("door", 0.95, 0.2, 0.95, 1.85, {"boards": 3}), ("win", 2.75, 0.95, 1.05, 0.95, {"shut": (0.5, 0.0), "nx": 3})], 1: [("win", 3.4, 1.1, 0.6, 0.7, {})], 3: [("win", 1.4, 1.1, 0.6, 0.7, {"boards": 2})]}, "stone")
    storey(m, rng, P1, 2.35, 4.6, {0: [("win", 1.15, 3.3, 0.85, 0.95, {"shut": (2.7, 2.9), "drop": 0.35, "paint": "#6c7a7c"}), ("win", 3.15, 3.3, 0.85, 0.95, {"shut": (2.8, None), "paint": "#6c7a7c"})], 1: [("win", 2.6, 3.3, 0.7, 0.85, {})], 3: [("win", 3.6, 3.3, 0.7, 0.85, {"boards": 2})]}, joists=(0,))
    top, rg = gabled(m, rng, 0.1 - 2.3, 0.1 + 2.3, -0.3 - 3.05, -0.3 + 3.05, 5.7, 9.9, (0.45, 0.42), bell=0.09, sag=0.28, shift=0.15)
    gb = lambda x: top(x - 2.2)  # noqa: E731
    gr = lambda x: top(2.4 - x)  # noqa: E731
    storey(m, rng, P2, 4.6, 5.7, {0: [("win", 2.3, 5.5, 0.8, 1.05, {"lit": True, "nx": 2}), ("hole", 2.3, 7.35, 0.6, 0.7, {})], 2: [("win", 2.3, 5.9, 0.6, 0.7, {})]}, tops={0: gb, 2: gr}, joists=(0, 2), style="slash", bay=1.1)
    # hoist beam with its rope and a last sack
    bar(m, rng, [(0.1, -2.8, 8.32), (0.1, -4.25, 8.36)], 0.16, 0.2, UP, TIMBER)
    bar(m, rng, [(0.1, -3.3, 7.8), (0.1, -3.95, 8.26)], 0.1, 0.12, X, TIMBER)
    line(m, [(0.1, -4.12, 8.3), (0.12, -4.12, 7.0), (0.1, -4.12, 6.55)], 0.022, HEMP, 5, "planks")
    bag(m, rng, (0.1, -4.12, 5.85), 1.1)
    chimney(m, rng, 1.45, 1.3, 5.6, 10.3, 0.7, 0.62, (-0.03, 0.02), 2)
    sheaf(m, rng, (-1.0, -2.62, 2.12), 0.42, -UP, n=7)
    warp(m, 0, crooked(0.022, -0.012, 0.13, 0.6, 0.012))
    doorstep(m, rng, -1.0, -2.45, 1.25, 1)
    climb(m, rng, (2.1, -1.0, 0), (2.4, 0.6, 5.0), X, 24, 0.9)
    foot(m, rng, P0, 14)
    return m


def house_turret(rng):
    """The notary's: broad side to the street, a round-cornered tower room growing out of its first floor under a bent hat."""
    m = M()
    P0, P1 = box(0, 0, 5.0, 4.2), box(0, -0.1, 5.3, 4.8)
    storey(m, rng, P0, -0.3, 2.4, {0: [("door", 2.7, 0.2, 1.0, 1.9, {"ajar": 0.7}), ("win", 4.15, 1.0, 0.75, 0.85, {"shut": (2.6, 2.9), "paint": "#6e5450"})], 1: [("win", 2.1, 1.0, 0.7, 0.8, {})], 2: [("door", 3.4, 0.1, 0.9, 1.8, {})]}, "stone")
    storey(m, rng, P1, 2.4, 4.75, {0: [("win", 3.0, 3.35, 0.8, 0.95, {}), ("win", 4.3, 3.35, 0.8, 0.95, {"shut": (None, 2.7), "drop": -0.3, "paint": "#6e5450"})], 1: [("win", 2.4, 3.35, 0.8, 0.9, {})], 2: [("win", 1.5, 3.4, 0.7, 0.8, {"boards": 2}), ("win", 3.8, 3.4, 0.7, 0.8, {})]}, joists=(0, 2), style="bow")
    s = M()  # main roof: made with its ridge along Y, then turned
    top, _ = gabled(s, rng, -2.4, 2.4, -2.65, 2.65, 4.75, 8.6, (0.4, 0.4), bell=0.1, sag=0.22, tint=SHINGLE)
    into(m, s, (0, -0.1, 0), RZ(math.pi / 2))
    storey(m, rng, P1, 4.75, 4.76, {1: [("win", 2.4, 5.5, 0.6, 0.75, {})]}, tops={1: lambda y: top(2.4 - y), 3: lambda y: top(2.4 - y)}, skip=(0, 2), corners=False, floor=False, bay=1.2)
    # cross gable over the door
    dormer(m, rng, (0.95, -2.58, 4.75), 0, 1.7, 0.75, 2.6, 1.55, ("win", 0, 4.95, 0.7, 0.85, {"lit": True}), SHINGLE)
    # the tower on its corbel
    c, r = V((-2.35, -2.2, 0)), 1.15
    ring_ = lambda q: [(c.x + math.cos(a) * q, c.y + math.sin(a) * q) for a in [-math.pi / 2 - math.pi / 8 + k * TAU / 8 for k in range(8)]]  # noqa: E731
    prof = [(0.12, 1.15), (0.5, 1.6), (0.72, 1.7), (0.78, 2.0), (1.08, 2.3), (1.16, 2.34), (1.16, 2.5)]
    turned(m, (c.x, c.y, 0), prof, rockc(rng, STONE, 0.5, 0), "granite", 8)
    storey(m, rng, ring_(r), 2.5, 6.6, {0: [("win", 0.44, 3.35, 0.5, 1.0, {}), ("win", 0.44, 5.25, 0.46, 0.8, {})], 7: [("win", 0.44, 3.35, 0.5, 1.0, {}), ("win", 0.44, 5.25, 0.46, 0.8, {"lit": True})], 6: [("win", 0.44, 3.35, 0.5, 1.0, {"boards": 2})]}, style="rail", bay=2, floor=False, w=0.12, skip=(3,))
    bar(m, rng, [V((*p, 4.78)) for p in ring_(r + 0.02)] + [V((*ring_(r + 0.02)[0], 4.78))], 0.12, 0.2, UP, TIMBER)
    tip = hat(m, rng, (c.x, c.y, 6.6), r, 3.7, 8, (0.55, 0.12), bell=0.13)
    line(m, [tip + V((0.05, 0, 0.2)), tip + V((0.07, 0, 0.75))], 0.018, IRONC, 4)  # a vane: the plough
    relief(m, tip + V((0.07, -0.01, 0.42)), X, UP, sign_plough(0.6), 0.05, C(IRONC), "detail")
    relief(m, tip + V((0.07, 0.01, 0.42)), -X, UP, [([(-a, b) for a, b in p], w) for p, w in sign_plough(0.6)], 0.05, C(IRONC), "detail")
    chimney(m, rng, 1.9, 0.9, 5.2, 9.2, 0.62, 0.62, (0.04, 0.03), 1)
    warp(m, 0, crooked(-0.02, -0.01, 0.1, 2.0, -0.008))
    doorstep(m, rng, 0.2, -2.1, 1.4, 2, 0.12)
    climb(m, rng, (-2.6, -0.6, 0), (-2.7, 0.8, 4.4), -X, 20, 0.9)
    climb(m, rng, (-1.6, -2.15, 0), (-1.5, -2.2, 2.4), -Y, 8, 0.4)
    foot(m, rng, P0, 14)
    return m


def house_passage(rng):
    """The gate house of a yard: a cart way goes through under it; half-hipped roof, one eye of a dormer, a lantern still burning in the passage."""
    m = M()
    hw, hd = 2.9, 2.1
    storey(m, rng, box(-1.75, 0, 2.3, 4.2), -0.3, 2.65, {0: [("win", 1.15, 1.05, 0.8, 0.85, {"shut": (0.0, 0.35), "paint": "#5e6c60"})], 1: [("door", 1.3, 0.2, 0.9, 1.8, {})], 3: [("win", 2.1, 1.1, 0.7, 0.7, {})]}, "stone", course=0.46, wide=(0.4, 0.85))
    storey(m, rng, box(2.6, 0, 0.6, 4.2), -0.3, 2.65, {}, "stone", course=0.46, wide=(0.4, 0.85))
    for y in (-2.0, 0.0, 2.0):  # the passage's posts and beams
        bar(m, rng, [(-0.65, y, 2.52), (2.4, y, 2.5)], 0.24, 0.26, UP, TIMBER, bow=0.05)
        for x, sg in ((-0.55, 1), (2.25, -1)):
            bar(m, rng, [(x, y, 1.75), (x + sg * 0.25, y, 2.15), (x + sg * 0.7, y, 2.4)], 0.13, 0.15, Y, TIMBER)
    P1, P2 = box(0, -0.15, 6.0, 4.8), box(0, -0.3, 6.2, 5.3)
    storey(m, rng, P1, 2.65, 4.85, {0: [("win", 1.0, 3.55, 0.8, 0.9, {"boards": 2}), ("win", 3.0, 3.55, 1.1, 0.95, {"nx": 3, "shut": (2.8, 2.6)}), ("win", 4.95, 3.55, 0.8, 0.9, {})], 1: [("win", 2.4, 3.6, 0.7, 0.8, {})], 2: [("win", 1.4, 3.6, 0.7, 0.8, {}), ("win", 4.4, 3.6, 0.7, 0.8, {})]}, joists=(0,), style="x")
    storey(m, rng, P2, 4.85, 6.75, {0: [("win", 1.3, 5.6, 0.7, 0.8, {}), ("win", 3.9, 5.6, 0.7, 0.8, {"shut": (2.9, None)}), ("win", 4.95, 5.6, 0.7, 0.8, {})], 2: [("win", 3.1, 5.6, 0.7, 0.8, {})], 3: [("win", 2.6, 5.6, 0.7, 0.8, {})]}, joists=(0,), style="slash", bay=1.2)
    # half-hipped roof, broadside
    s = M()
    e, rz, ov = 2.65, 10.1, 0.42
    y0, y1 = -3.1, 3.1
    n = 9
    z0 = 6.75 - 0.2
    tb, cut = 0.56, 1.35
    xb, zb = (e + ov) * (1 - tb), rise(tb, z0, rz, 0.05)
    for sg in (-1, 1):  # below the break the slope runs to the gables, above it gives way to the hips
        ev = span((sg * (e + ov), y0 - ov, z0), (sg * (e + ov), y1 + ov, z0), n, 0.12, None, rng, 0.03)
        md = span((sg * xb, y0 - ov, zb), (sg * xb, y1 + ov, zb), n, 0.12)
        Q = roof(s, rng, ev, [p + V((-sg * 0.12, 0, 0.16)) for p in md], 0.03, SLATE, None, fall=0.04)
        roof(s, rng, md, span((0, y0 + cut, rz), (0, y1 - cut, rz), n, 0.18), 0.0, SLATE, None, fall=0.04)
        for i in (0, n):
            bar(s, rng, [Q(i, t, 0.02) - UP * 0.08 for t in (-0.02, 0.5, 0.95)], 0.06, 0.24, UP, TIMBER, faces="tbsz")
    for sg, yy, yr in ((-1, y0 - ov, y0 + cut), (1, y1 + ov, y1 - cut)):
        a = [V((sx * (xb + 0.05), yy + sg * 0.12, zb - 0.06)) for sx in (-1, -0.33, 0.33, 1)]
        roof(s, rng, a, [V((0, yr, rz + 0.01))] * 4, 0.0, SLATE, None)
        for sx in (-1, 1):
            ridge_cap(s, rng, [(sx * (xb + 0.03), yy, zb + 0.02), (0, yr, rz + 0.04)], w=0.13, drop=0.1)
    ridge_cap(s, rng, [(0, y0 + cut, rz + 0.03), (0, 0, rz - 0.15), (0, y1 - cut, rz + 0.03)])
    into(m, s, (0, -0.3, 0), RZ(math.pi / 2))

    def tp(y):
        x = abs(y - 2.65)
        return min(rise(1 - x / (e + ov), z0, rz, 0.05) - 0.1, zb + 0.12)
    storey(m, rng, P2, 6.75, 6.76, {1: [("win", 2.65, 7.1, 0.65, 0.8, {})]}, tops={1: tp, 3: tp}, skip=(0, 2), corners=False, floor=False, bay=1.3)
    dormer(m, rng, (0.7, -2.75, 7.0), 0, 1.15, 0.95, 1.7, 1.0, ("win", 0, 7.15, 0.6, 0.7, {"lit": True}))
    chimney(m, rng, -2.1, 0.7, 7.5, 11.0, 0.75, 0.6, (0.05, 0.0), 2)
    lamp(m, rng, (0.85, -1.2, 1.95), 1.0, True, 0.3)
    pole(m, rng, (2.05, 1.55, 0), (2.2, 1.9, 2.1), 0.03)
    warp(m, 0, crooked(0.012, -0.014, 0.12, 4.0, 0.006))
    stone(m, rng, (-0.4, -2.2, 0.18), (0.17, 0.17, 0.36), rot(0.1, 0.1, 0.4))
    stone(m, rng, (2.15, -2.25, 0.18), (0.17, 0.17, 0.36), rot(0.1, -0.1, 0.4))
    climb(m, rng, (2.95, -0.8, 0), (3.1, -0.4, 3.0), X, 14, 0.7)
    foot(m, rng, box(-1.75, 0, 2.3, 4.2), 9)
    foot(m, rng, box(2.6, 0, 0.6, 4.2), 5)
    return m


def house_slice(rng):
    """The widow's: a slice of a house, one room wide and four high, falling so slowly that somebody had time to prop it."""
    m = M()
    P0, P1, P2, P3 = box(0, 0, 2.6, 5.0), box(0.05, 0, 2.8, 5.2), box(0.1, -0.12, 3.0, 5.6), box(0.15, -0.2, 3.15, 5.9)
    storey(m, rng, P0, -0.3, 2.2, {0: [("win", 0.75, 0.95, 0.65, 0.75, {"boards": 2}), ("door", 1.85, 0.1, 0.85, 1.75, {})], 3: [("hole", 3.8, 0.0, 0.9, 1.4, {})]}, "stone")
    storey(m, rng, P1, 2.2, 4.3, {0: [("win", 1.4, 3.0, 1.2, 0.95, {"nx": 4, "shut": (2.7, 2.9), "paint": "#7a7264"})], 3: [("door", 1.35, 2.35, 0.85, 1.75, {"ajar": 1.1})], 1: [("win", 2.0, 3.1, 0.6, 0.7, {})]}, joists=(0,), style="slash")
    storey(m, rng, P2, 4.3, 6.3, {0: [("win", 0.85, 5.05, 0.7, 0.85, {}), ("win", 2.15, 5.05, 0.7, 0.85, {"shut": (None, 2.8), "drop": 0.4, "paint": "#7a7264"})], 1: [("win", 3.2, 5.1, 0.6, 0.7, {"boards": 2})], 3: [("win", 1.9, 5.1, 0.6, 0.7, {})]}, joists=(0,), style="x")
    gone = lambda u, v: u > 0.6 + 0.12 * math.sin(v * 7) and 0.18 + 0.1 * math.sin(u * 17) < v < 0.93  # noqa: E731
    top, rg = gabled(m, rng, 0.15 - 1.575, 0.15 + 1.575, -3.15, 2.75, 7.0, 10.6, (0.4, 0.38), bell=0.06, sag=0.35, off=-0.35, shift=0.1, skip=(None, gone), tint=SHINGLE, moss=0.65, fall=0.1)
    storey(m, rng, P3, 6.3, 7.0, {0: [("win", 1.45, 7.35, 0.65, 0.95, {"lit": True})], 2: []}, tops={0: lambda x: top(x - 1.425), 2: lambda x: top(1.725 - x)}, joists=(0,), style="rail", bay=1.0)
    for k in range(5):  # rafters under the hole
        y = 0.4 + k * 0.55
        bar(m, rng, [(1.75, y, 6.95), (0.75, y, 8.75), (-0.15, y, 10.35)], 0.1, 0.12, X, TIMBER, faces="tbsze") if k != 3 else bar(m, rng, [(1.75, y, 6.95), (1.1, y + 0.1, 8.1)], 0.1, 0.12, X, TIMBER)
    for z in (7.9, 9.0):
        bar(m, rng, [(1.2 - (z - 7.9) * 0.6, 0.1, z), (1.2 - (z - 7.9) * 0.6, 2.9, z - 0.08)], 0.05, 0.08, X, OLDOAK)
    chimney(m, rng, -0.95, 0.9, 7.6, 11.2, 0.55, 0.6, (0.04, 0.02), 1)
    warp(m, 0, crooked(0.055, -0.01, 0.12, 5.3, 0.01))
    # outside stair to the first floor
    for k in range(10):
        z = 0.22 + k * 0.235
        bar(m, rng, [(-1.3, 2.3 - k * 0.27, z), (-2.25, 2.3 - k * 0.27, z + rng.uniform(-0.02, 0.02))], 0.28, 0.05, UP, BOARD, faces="tbse") if k != 4 else None
    for x in (-1.38, -2.2):
        bar(m, rng, [(x, 2.6, -0.05), (x, -0.25, 2.25)], 0.07, 0.22, UP, TIMBER)
    bar(m, rng, [(-1.3, -0.62, 2.3), (-2.35, -0.62, 2.3)], 1.1, 0.07, UP, BOARD)
    for y in (-1.1, -0.15):
        pole(m, rng, (-2.25, y, -0.1), (-2.22, y, 3.2), 0.06)
    pole(m, rng, (-2.25, -1.1, 3.1), (-2.22, -0.15, 3.12), 0.04)
    pole(m, rng, (-2.22, -0.15, 3.12), (-2.22, 2.5, 0.95), 0.04)
    pole(m, rng, (-2.2, 2.5, -0.1), (-2.22, 2.5, 1.05), 0.05)
    # raking shores
    for y, z in ((-1.9, 4.2), (0.1, 5.9), (1.9, 4.2)):
        bar(m, rng, [(1.55 + z * 0.06, y, z), (1.55 + z * 0.42, y - 0.1, -0.1)], 0.18, 0.2, Y, OLDOAK, bow=0.06)
        bar(m, rng, [(1.5 + z * 0.06, y, z - 0.45), (1.5 + z * 0.06, y, z + 0.45)], 0.3, 0.07, X, OLDOAK)
        stone(m, rng, (1.6 + z * 0.42, y - 0.1, 0.05), (0.3, 0.25, 0.14), RZ(0.3))
    bar(m, rng, [(1.55, 0.05, 1.7), (3.15, 0.0, 1.9)], 0.12, 0.12, UP, OLDOAK)
    doorstep(m, rng, 0.55, -2.5, 1.1, 1, 0.12)
    foot(m, rng, P0, 12)
    for k in range(6):
        stone(m, rng, (2.2 + rng.uniform(-0.5, 0.9), 1.0 + rng.uniform(-1, 1.8), 0.04), (0.16, 0.12, 0.018), rot(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 3)), None, 0, 0.01, "slates", 0.4)
    return m


def tally(m, label, k=[0, ""]):
    if "count" in sys.argv:
        n = sum(len(f[0]) - 2 for f in m.faces)
        print("      %-10s %6d" % (label, n - k[0] if n >= k[0] else n))
        k[0] = n


def gen_house(rng, v):
    return fit([house_gable, house_turret, house_passage, house_slice][v](rng))


# ================================================================ things that stand in the street

def crate_(m, rng, at, w=0.6, d=0.45, h=0.35, yaw=0.0, tint=BOARD, fill=None):
    """An open box of thin boards. fill = colour of what lies in it (a heap)."""
    s = M()
    for k in range(2):
        z = h * (k + 0.5) / 2
        for sg in (-1, 1):
            bar(s, rng, [(-w / 2, sg * d / 2, z), (w / 2, sg * d / 2, z)], h / 2 - 0.02, 0.025, Y * sg, tint)
            bar(s, rng, [(sg * w / 2, -d / 2, z), (sg * w / 2, d / 2, z)], h / 2 - 0.02, 0.025, X * sg, tint)
    quad(s, box3(0, 0, w, d, h * 0.25), "planks", C(DARK, 0.7), UP)
    if fill:
        for _ in range(9):
            r = rng.uniform(0.07, 0.1)
            ball(s, V((rng.uniform(-w / 2 + r, w / 2 - r), rng.uniform(-d / 2 + r, d / 2 - r), h * 0.55 + rng.uniform(0, r))), r, mulc(C(rng.choice(fill)), rng.uniform(0.7, 1.05)), sub=1)
    into(m, s, at, RZ(yaw))


def cask(m, rng, at, r=0.3, h=0.8, axis=UP, tint=BOARD, lid=True, n=9):
    prof = [(0, 0.02), (r * 0.86, 0), (r * 0.98, h * 0.3), (r * 0.98, h * 0.7), (r * 0.86, h), (r * 0.78, h), (r * 0.78, h - 0.05), (0, h - 0.05 if lid else 0.15)]
    f = wood(rng, tint, 0.2)
    turned(m, at, prof, lambda co, nn: f(co, nn), "planks", n, axis)
    for k in (0.12, 0.35, 0.65, 0.88):
        q = r * (0.86 + 0.13 * math.sin(math.pi * k) ** 0.7) + 0.008
        turned(m, V(at) + V(axis).normalized() * h * k, [(q, -0.025), (q + 0.006, 0), (q, 0.025)], RUST, "planks", n, axis)


def bench_(m, rng, a, b, h=0.45, w=0.28, back=False, tint=OLDOAK):
    a, b = V(a), V(b)
    d = (b - a).normalized()
    s = V((-d.y, d.x, 0))
    bar(m, rng, [a + UP * h, b + UP * (h + rng.uniform(-0.02, 0.02))], w, 0.05, UP, tint)
    for t in (0.12, 0.88):
        p = a.lerp(b, t)
        bar(m, rng, [p - s * w * 0.45 - UP * 0.03, p - s * w * 0.35 + UP * (h - 0.02)], 0.2, 0.05, s, tint, faces="tbs")
        bar(m, rng, [p + s * w * 0.45 - UP * 0.03, p + s * w * 0.35 + UP * (h - 0.02)], 0.2, 0.05, s, tint, faces="tbs")
        if back:
            bar(m, rng, [p + s * w * 0.5 + UP * (h - 0.05), p + s * w * 0.75 + UP * (h + 0.5)], 0.07, 0.05, s, tint)
    if back:
        for z in (0.25, 0.44):
            bar(m, rng, [a + s * w * (0.52 + 0.45 * z) + UP * (h + z), b + s * w * (0.52 + 0.45 * z) + UP * (h + z)], 0.13, 0.03, s, tint)


def chair(m, rng, at, yaw=0.0, r=None, high=0.55, tint=OLDOAK):
    """A plain chair, its back to +Y. r = how it lies if it has fallen."""
    s = M()
    for x in (-0.19, 0.19):
        bar(s, rng, [(x, -0.18, 0), (x, -0.18, 0.44)], 0.05, 0.05, X, tint, faces="tbs")
        bar(s, rng, [(x, 0.2, 0), (x, 0.18, 0.44), (x, 0.26, 0.46 + high)], 0.05, 0.05, X, tint)
    bar(s, rng, [(0, -0.22, 0.45), (0, 0.22, 0.45)], 0.44, 0.035, UP, tint)
    for z in (0.5, 0.82):
        bar(s, rng, [(-0.2, 0.19 + 0.08 * z, 0.45 + high * z), (0.2, 0.19 + 0.08 * z, 0.45 + high * z)], 0.12, 0.025, Y, tint)
    into(m, s, at, r or RZ(yaw))


def dish(m, at, r=0.12, tint="#8c8678", n=10, food=None):
    turned(m, at, [(0, 0.004), (r * 0.6, 0.004), (r, 0.028), (r * 0.94, 0.03), (r * 0.6, 0.014), (0, 0.012)], tint, "detail", n)
    if food:
        turned(m, V(at) + UP * 0.012, [(r * 0.55, 0), (r * 0.4, 0.04), (0, 0.055)], food, "detail", 7, bump=0.3, seed=V(at).x * 9)


def cup(m, rng, at, h=0.13, r=0.04, tint="#6c6256", fallen=False):
    turned(m, V(at) + (UP * r if fallen else V()), [(0, 0), (r * 0.85, 0), (r, h), (r * 0.85, h), (r * 0.75, h * 0.3), (0, h * 0.28)], tint, "detail", 8, axis=flat(rng.uniform(0, 6)) if fallen else UP)


def jug(m, rng, at, h=0.3, tint="#74706a", n=10):
    at, r = V(at), h * 0.32
    turned(m, at, [(0, 0), (r * 0.7, 0), (r, h * 0.35), (r * 0.85, h * 0.6), (r * 0.45, h * 0.82), (r * 0.55, h), (r * 0.4, h), (r * 0.3, h * 0.8), (0, h * 0.7)], tint, "detail", n)
    a = rng.uniform(0, 6)
    line(m, [at + flat(a) * r * q + UP * h * z for q, z in ((0.5, 0.92), (1.3, 0.85), (1.45, 0.6), (0.95, 0.42))], 0.012, tint, 4)


def loaf(m, rng, at, s=0.14, tint="#7a624a"):
    turned(m, V(at), [(0, 0), (s * 0.8, 0), (s, s * 0.3), (s * 0.75, s * 0.7), (0, s * 0.85)], tint, "detail", 9, bump=0.12, seed=rng.uniform(0, 9))


def gourd(m, rng, at, r, col=None, **k):
    from gloam_fields import pumpkin
    pumpkin(m, rng, at, r, col or rng.choice(P.PUMPKIN[:4]), sides=20, rings=7, **k)


def drape(m, rng, grid, tint, out, stripes=None, dark=0.5, skip=None):
    """Homespun; stripes = (second colour, every n columns)."""
    a, sd = C(tint), rng.uniform(0, 60)
    b = C(stripes[0]) if stripes else a
    cols = len(grid[0]) - 1

    def f(co, t):
        q = mulc(a, 0.82 + 0.35 * NO(co, 1.4, sd))
        return mixc(q, C("#4c5240"), 0.45 * smooth01(NO(co, 1.1, sd + 5) * 2))
    k0 = len(m.faces)
    sheet(m, grid, "homespun", f, 0.9, outward=out, back=mulc(a, dark), skip=skip)
    if stripes:
        sk = [i for j in range(len(grid) - 1) for i in range(cols) if not (skip and skip(j, i))] if False else None
        for q in range(k0, len(m.faces)):
            i = ((q - k0) // 2) % cols if not skip else None
            if i is not None and i % stripes[1] == 0:
                fc = m.faces[q]
                m.faces[q] = (fc[0], fc[1], tuple(tuple(x * y / max(z, 1e-4) for x, y, z in zip(c, b, a)) for c in fc[2]), fc[3], fc[4])


def puppet(m, rng, at, h=0.42, cloth_="#6e5a5c", yaw=0.0, face="#b8ac90"):
    """A wooden doll that sits and looks: round head without a face but for two dots."""
    s = M()
    k = h / 0.42
    turned(s, (0, 0, 0), [(0.075 * k, 0), (0.07 * k, 0.08 * k), (0.04 * k, 0.2 * k), (0, 0.21 * k)], cloth_, "detail", 7)
    ball(s, V((0, -0.005, 0.27 * k)), 0.062 * k, C(face), "detail", 1.12, 2)
    for x in (-1, 1):
        p = V((x * 0.022, -0.063, 0.28)) * k
        quad(s, [p + V((a, 0, b)) * 0.009 * k for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "detail", PITCH, -Y)
        line(s, [V((x * 0.04, 0, 0.18)) * k, V((x * 0.09, -0.03, 0.1)) * k, V((x * 0.07, -0.08, 0.03)) * k], 0.013 * k, cloth_, 4)
        line(s, [V((x * 0.03, -0.03, 0.03)) * k, V((x * 0.04, -0.13, 0.03)) * k, V((x * 0.04, -0.14, -0.09)) * k], 0.015 * k, "#5c5248", 4)
    turned(s, V((0, 0.005, 0.3)) * k, [(0.075 * k, -0.01), (0.066 * k, 0.03 * k), (0.03 * k, 0.07 * k), (0, 0.075 * k)], cloth_, "detail", 7)
    into(m, s, at, RZ(yaw))


# ================================================================ inn, smithy, shops

def gen_inn(rng, v):
    """The Last Sheaf: broad steep roof with two eyes, a gabled wing, a gallery over the door. One lamp is lit, the benches are wiped."""
    m = M()
    M0, W0 = box(-1.0, 0.6, 7.0, 4.8), box(3.4, -0.5, 3.4, 6.2)
    storey(m, rng, M0, -0.3, 2.6, {0: [("win", 1.2, 1.0, 1.1, 0.95, {"lit": True, "nx": 3}), ("door", 3.0, 0.2, 1.15, 1.95, {}), ("win", 4.6, 1.0, 1.0, 0.95, {"nx": 3})], 2: [("door", 2.0, 0.2, 1.0, 1.9, {}), ("win", 5.2, 1.0, 0.8, 0.8, {})]}, "stone", skip=(1,), cover=0.12, course=0.5, wide=(0.5, 1.1))
    storey(m, rng, W0, -0.3, 2.6, {0: [("win", 1.7, 1.0, 1.5, 1.0, {"nx": 4, "shut": (2.7, 2.8), "paint": "#5e6c60"})], 1: [("win", 2.0, 1.1, 0.7, 0.8, {}), ("win", 4.4, 1.1, 0.7, 0.8, {"boards": 2})]}, "stone", cover=0.12, course=0.5, wide=(0.5, 1.1))
    M1, W1 = box(-1.0, 0.6, 7.2, 5.0), box(3.45, -0.7, 3.8, 6.9)
    storey(m, rng, M1, 2.6, 4.75, {0: [("door", 2.7, 2.75, 0.85, 1.75, {}), ("win", 4.3, 3.45, 0.8, 0.9, {"lit": True})], 2: [("win", 3.4, 3.5, 0.7, 0.8, {})], 3: [("win", 1.4, 3.5, 0.7, 0.8, {})]}, joists=(2,), style="slash", skip=(1,), bay=1.8)
    storey(m, rng, W1, 2.6, 4.75, {0: [("win", 1.0, 3.45, 0.75, 0.95, {}), ("win", 2.8, 3.45, 0.75, 0.95, {"shut": (None, 2.8), "paint": "#5e6c60"})], 1: [("win", 3.4, 3.5, 0.7, 0.8, {})]}, joists=(0,), style="bow", bay=1.8)
    s = M()
    top, _ = gabled(s, rng, -2.5, 2.5, -3.6, 3.6, 4.75, 8.8, (0.35, 0.42), bell=0.08, sag=0.3, tint=SHINGLE, n=7)
    into(m, s, (-1.0, 0.6, 0), RZ(math.pi / 2))
    storey(m, rng, M1, 4.75, 4.76, {3: [("win", 2.5, 5.6, 0.6, 0.75, {})]}, tops={3: lambda y: top(2.5 - y)}, skip=(0, 1, 2), corners=False, floor=False, bay=1.5)
    s = M()
    top2, _ = gabled(s, rng, 3.45 - 1.9, 3.45 + 1.9, -4.15, 2.75, 5.3, 9.3, (0.42, 0.4), bell=0.09, sag=0.2, tint=SHINGLE, shift=-0.15, n=7)
    into(m, s)
    storey(m, rng, W1, 4.75, 5.3, {0: [("win", 1.9, 5.7, 0.75, 1.0, {})]}, tops={0: lambda x: top2(x + 1.55), 2: lambda x: top2(5.35 - x)}, joists=(0,), style="rail", bay=1.4)
    for x, l_ in ((-3.0, False), (-0.7, True)):
        dormer(m, rng, (x, -1.55, 5.3), 0, 1.1, 0.95, 2.0, 0.95, ("win", 0, 5.5, 0.58, 0.68, {"lit": l_}), SHINGLE)
    # gallery on posts, a pent roof of the eaves over it
    y0, y1 = -3.15, -1.85
    for x in (-4.3, -2.2, -0.1, 1.4):
        pole(m, rng, (x, y0 + 0.1, -0.1), (x + 0.03, y0 + 0.1, 2.62), 0.09, sides=7)
        bar(m, rng, [(x, y0 + 0.1, 2.0), (x + (0.4 if x < 1 else -0.4), y0 + 0.1, 2.5)], 0.09, 0.09, Y, TIMBER, faces="tbs")
        pole(m, rng, (x, y0 + 0.1, 2.6), (x, y0 + 0.1, 3.6), 0.055)
    for k in range(6):
        bar(m, rng, [(-4.45, y0 + 0.12 + k * 0.235, 2.66), (1.55, y0 + 0.12 + k * 0.235, 2.68)], 0.22, 0.05, UP, BOARD, faces="tbsze")
    for y in (y0 + 0.08, y1):
        bar(m, rng, [(-4.45, y, 2.54), (1.55, y, 2.54)], 0.12, 0.18, UP, TIMBER)
    for z in (3.0, 3.55):
        bar(m, rng, [(-4.4, y0 + 0.1, z), (1.5, y0 + 0.1, z - 0.03)], 0.08, 0.06, UP, OLDOAK)
    for k in range(14):
        if k not in (5, 9):
            bar(m, rng, [(-4.2 + k * 0.42, y0 + 0.1, 2.7), (-4.2 + k * 0.42 + rng.uniform(-0.03, 0.03), y0 + 0.1, 3.5)], 0.09, 0.025, Y, BOARD, faces="tb")
    bar(m, rng, [(-4.35, y0 + 0.1, 3.55), (-4.35, y1, 3.55)], 0.08, 0.06, UP, OLDOAK)
    chimney(m, rng, -4.75, 0.9, -0.3, 10.2, 0.95, 1.1, (0.012, 0.0), 2, 0.1, 0.56)
    chimney(m, rng, 4.4, 1.2, 6.0, 10.3, 0.6, 0.6, (-0.03, 0.0), 1, 0.2, 0.5)
    bracket_sign(m, rng, (3.4, -4.2, 4.35), -Y, 1.25, (0.85, 0.75), lambda s_, o, r, u: relief(s_, o - u * 0.3, r, u, sign_sheaf(0.6, 2), 0.05, C("#a89c74"), "detail"), tint="#7c6a60")
    lamp(m, rng, (-1.55, -3.2, 2.05), 1.0, True, 0.15)
    warp(m, 0, crooked(0.008, -0.008, 0.07, 1.0, -0.003))
    bench_(m, rng, (-4.1, -2.35, 0), (-2.4, -2.35, 0), back=False)
    cask(m, rng, (0.55, -2.3, 0), 0.3, 0.82)
    cup(m, rng, (0.6, -2.35, 0.78))
    doorstep(m, rng, -1.5, -1.85, 1.6, 1, 0.16)
    climb(m, rng, (5.3, -1.0, 0), (5.45, 0.5, 5.0), X, 14, 0.9)
    foot(m, rng, box(0.3, 0.2, 9.0, 5.2), 18)
    return fit(m)


def anvil(m, rng, at, yaw=0.0):
    s = M()
    turned(s, (0, 0, -0.05), [(0.27, 0), (0.24, 0.3), (0.25, 0.55), (0, 0.55)], lambda co, n: mulc(C("#8a7c6c"), 0.7 + 0.3 * n.z), "planks", 10, bump=0.06)
    c = lambda co, n: mulc(C("#6c6c6c"), 0.6 + 0.5 * max(0, n.z))  # noqa: E731
    for z, w, d in ((0.54, 0.17, 0.11), (0.62, 0.1, 0.06), (0.74, 0.2, 0.08)):
        stone(s, rng, (0, 0, z), (w, d, 0.05), ID, c, 0.015, 0, "metal_rust")
    tube(s, [V((0.18, 0, 0.745)), V((0.32, 0, 0.75)), V((0.46, 0, 0.775))], [0.065, 0.045, 0.01], "metal_rust", sides=7, colfn=lambda f, th, co: C("#6c6c6c"))
    into(m, s, at, RZ(yaw))


def cartwheel(m, rng, at, r=0.5, R=ID, spokes=8, broken=False):
    """Lies in its own XZ plane."""
    s, n = M(), 14
    f = wood(rng, OLDOAK, 0.2)
    e = n if not broken else 10
    tube(s, [V((math.cos(k * TAU / n) * r, 0, math.sin(k * TAU / n) * r)) for k in range(e + 1)], [0.045] * (e + 1), "planks", sides=5, tex_w=9, colfn=lambda t, th, co: f(co, V((0, 0, 0))), cap0="flat" if broken else None, cap1="flat" if broken else None, cap_mat="planks")
    for k in range(spokes):
        a = (k + 0.4) * TAU / spokes
        if not broken or a < e * TAU / n:
            bar(s, rng, [V((math.cos(a), 0, math.sin(a))) * 0.06, V((math.cos(a), 0, math.sin(a))) * r * 0.97], 0.05, 0.035, Y, OLDOAK, faces="tbs")
    turned(s, (0, -0.1, 0), [(0, 0), (0.06, 0), (0.09, 0.1), (0.06, 0.2), (0, 0.2)], lambda co, nn: C("#6c6054"), "planks", 8, axis=Y)
    into(m, s, at, R)


def gen_smithy(rng, v):
    """A narrow dwelling and, under the long tail of its roof, the open forge. The fire has been fed; there is no smith."""
    m = M()
    P0, P1 = box(-1.9, 0.2, 2.8, 4.4), box(-1.9, 0.1, 3.1, 4.8)
    storey(m, rng, P0, -0.3, 2.5, {0: [("door", 0.85, 0.1, 0.9, 1.85, {"ajar": 0.4}), ("win", 2.05, 1.1, 0.7, 0.8, {"shut": (2.8, None)})], 3: [("win", 2.2, 1.1, 0.7, 0.7, {"boards": 2})]}, "stone")
    storey(m, rng, P1, 2.5, 4.5, {0: [("win", 1.55, 3.3, 1.1, 0.9, {"nx": 3})], 3: [("win", 2.4, 3.3, 0.7, 0.8, {})], 2: [("win", 1.5, 3.3, 0.7, 0.8, {})]}, joists=(0,), style="x")
    top, _ = gabled(m, rng, -3.45, -0.35, -2.3, 2.5, 4.9, 8.4, (0.4, 0.4), bell=0.07, sag=0.25, tint=SLATE, sides=(0, 1), skip=(None, None))
    storey(m, rng, P1, 4.5, 4.9, {0: [("win", 1.55, 5.3, 0.65, 0.8, {})]}, tops={0: lambda x: top(x - 3.45), 2: lambda x: top(-0.35 - x)}, joists=(0,), style="rail")
    # the forge: back and side wall, posts, the long low roof
    B0 = [(-0.5, 2.4), (-0.5, 2.4)]
    s = M()
    storey(m, rng, [(3.6, -0.6), (3.6, 2.4), (-0.5, 2.4)], -0.3, 2.3, {0: [("hole", 1.8, 1.1, 0.7, 0.7, {"deep": 0.02})]}, "stone", closed=False, tops={1: lambda x: 2.3 + x * 0.33}, floor=False)
    for (a, b), t in ((((3.36, 2.16), (3.36, -0.6)), lambda x: 2.3), (((-0.5, 2.16), (3.36, 2.16)), lambda x: 3.6 - x * 0.33)):
        q = M()
        L = (V((*b, 0)) - V((*a, 0))).length
        rubblework(q, rng, L, -0.1, t, [], rockc(rng, "#8c8880"), 0.12, quoins=(False, False))
        into(m, q, (*a, 0), RZ(math.atan2(b[1] - a[1], b[0] - a[0])))
    del s, B0
    for x, h in ((3.5, 2.12), (1.6, 2.75)):
        bar(m, rng, [(x, -2.2, -0.1), (x - 0.02, -2.2, h)], 0.2, 0.2, Y, TIMBER, bow=0.04)
        bar(m, rng, [(x, -2.2, h - 0.75), (x - 0.65, -2.2, h + 0.1)], 0.12, 0.12, Y, TIMBER)
    bar(m, rng, [(3.8, -2.2, 2.07), (1.7, -2.2, 2.8), (-0.45, -2.2, 3.68)], 0.18, 0.2, Y, TIMBER, bow=0.03)
    bar(m, rng, [(3.45, -2.45, 2.05), (3.45, 2.5, 2.05)], 0.18, 0.18, UP, TIMBER)
    ev, rg = span((3.98, -2.65, 2.22), (3.98, 2.75, 2.22), 8, 0.12, None, rng, 0.03), span((-0.42, -2.65, 3.95), (-0.42, 2.75, 3.95), 8, 0.05)
    Q = roof(m, rng, ev, rg, 0.05, SHINGLE, lambda a, b: 0.3 < a < 0.45 and 0.25 < b < 0.55, moss=0.65, fall=0.08)
    for i in (0, 8):
        bar(m, rng, [Q(i, t, 0.0) - UP * 0.06 for t in (-0.02, 0.5, 1.0)], 0.06, 0.22, UP, TIMBER)
    chimney(m, rng, 2.55, 1.55, -0.1, 6.6, 1.0, 0.95, (-0.02, 0.0), 1, 0.45, 0.42)
    # hearth in front of the stack: table of stone, hood, embers
    stone(m, rng, (2.45, 0.55, 0.38), (0.75, 0.6, 0.42), ID, rockc(rng, "#9c968e", 0.2), 0.05)
    turned(m, (2.45, 0.55, 0.8), [(0.4, 0), (0.3, 0.06), (0, 0.1)], "#2c2826", "detail", 9, bump=0.2)
    for k in range(7):
        ball(m, V((2.45 + rng.uniform(-0.2, 0.2), 0.5 + rng.uniform(-0.16, 0.16), 0.88)), 0.045, C("#ff7a2a"), "glow_ember", sub=0)
    hood = [V((x, y, 1.75)) for x, y in ((1.75, -0.05), (3.15, -0.05), (3.15, 1.1), (1.75, 1.1))]
    up_ = [V((x, y, 2.6)) for x, y in ((2.15, 0.7), (2.85, 0.7), (2.85, 1.1), (2.15, 1.1))]
    for k in (0, 1, 3):
        o = [-Y, X, Y, -X][k]
        quad(m, [hood[k], hood[(k + 1) % 4], up_[(k + 1) % 4], up_[k]], "planks", [C("#3a3430")] * 2 + [C("#221e1c")] * 2, o + UP * 0.3)
        quad(m, [hood[k], hood[(k + 1) % 4], up_[(k + 1) % 4], up_[k]], "planks", C("#141210"), -o - UP * 0.3)
    # bellows
    for sg, z in ((-1, 0.75), (1, 1.12)):
        bar(m, rng, [(0.45, 0.65, z), (1.55, 0.6, 0.92)], (0.6, 0.12), 0.04, UP, OLDOAK)
    bar(m, rng, [(0.5, 0.65, 0.93), (1.5, 0.6, 0.93)], (0.52, 0.08), (0.36, 0.04), UP, col=lambda co, n: mulc(C("#4c3c34"), 0.8 + 0.3 * math.sin(co.x * 40)))
    anvil(m, rng, (1.25, -0.9, 0), 0.3)
    # trough, tools, wheels, iron
    for x in (2.05, 3.0):
        bar(m, rng, [(x, -1.55, 0.0), (x, -1.0, 0.0)], 0.12, 0.12, UP, OLDOAK)
    for (a, b, w, u) in (((1.95, -1.52, 0.27), (3.1, -1.52, 0.27), 0.4, Y), ((1.95, -1.04, 0.27), (3.1, -1.04, 0.27), 0.4, Y), ((2.0, -1.5, 0.27), (2.0, -1.06, 0.27), 0.4, X), ((3.05, -1.5, 0.27), (3.05, -1.06, 0.27), 0.4, X)):
        bar(m, rng, [a, b], w, 0.05, u, OLDOAK)
    quad(m, box3(2.52, -1.28, 1.0, 0.44, 0.38), "detail", C("#1c2424"), UP)
    for k in range(5):
        x = 0.1 + k * 0.28
        bar(m, rng, [(x, 2.06, 1.0 + 0.1 * (k % 2)), (x + 0.03, 2.05, 1.75)], 0.035, 0.03, Y, OLDOAK)
        stone(m, rng, (x, 2.03, 1.02 + 0.1 * (k % 2)), (0.07, 0.035, 0.04), ID, lambda co, n: C("#5c5a58"), 0.01, 0, "metal_rust")
    bar(m, rng, [(-0.1, 2.08, 1.65), (1.5, 2.08, 1.62)], 0.08, 0.04, Y, OLDOAK)
    cartwheel(m, rng, (3.78, -1.35, 0.55), 0.55, RZ(math.pi / 2 + 0.1) @ rot(0.16, 0.4, 0))
    cartwheel(m, rng, (3.95, 0.2, 0.5), 0.5, RZ(math.pi / 2 - 0.1) @ rot(0.25, 0.1, 0), broken=True)
    bracket_sign(m, rng, (-1.9, -2.32, 4.15), -Y, 0.95, (0.5, 0.42), lambda s_, o, r, u: relief(s_, o - u * 0.15, r, u, [([(math.cos(a) * 0.12, 0.17 + math.sin(a) * 0.15) for a in [-0.9 + k * (math.pi + 1.8) / 8 for k in range(9)]], 1.4)], 0.045, C("#6c6864"), "detail"))
    warp(m, 0, crooked(-0.01, -0.006, 0.06, 3.0, 0.002, 1.5))
    doorstep(m, rng, -2.45, -2.0, 1.2, 1, 0.12)
    foot(m, rng, [(-3.3, -2.0), (-0.5, -2.0), (-0.5, 2.4), (-3.3, 2.4)], 10)
    foot(m, rng, [(3.6, 0), (3.6, 2.4), (0, 2.4)], 7)
    return fit(m)


def shop_baker(rng):
    """The baker: a counter under a raised flap, the oven's round back pushed out of the side wall. The loaves are stone."""
    m = M()
    P0, P1 = box(0, 0, 3.6, 4.4), box(0, -0.15, 3.8, 4.9)
    storey(m, rng, P0, -0.3, 2.5, {0: [("hole", 1.2, 1.0, 1.7, 1.05, {"deep": 0.5}), ("door", 2.95, 0.15, 0.85, 1.85, {})], 2: [("win", 1.8, 1.0, 0.8, 0.8, {})], 3: [("win", 1.3, 1.1, 0.6, 0.7, {})]}, "stone")
    storey(m, rng, P1, 2.5, 4.6, {0: [("win", 1.0, 3.35, 0.75, 0.9, {"shut": (2.8, 2.7), "paint": "#74604e"}), ("win", 2.8, 3.35, 0.75, 0.9, {"shut": (2.8, None), "paint": "#74604e"})], 1: [("win", 2.6, 3.4, 0.7, 0.8, {})], 3: [("win", 2.4, 3.4, 0.7, 0.8, {"boards": 2})]}, joists=(0,), style="bow")
    top, _ = gabled(m, rng, -1.9, 1.9, -2.6, 2.3, 4.6, 8.7, (0.42, 0.4), bell=0.13, sag=0.2, tint=SHINGLE, shift=0.2)
    storey(m, rng, P1, 4.6, 4.61, {0: [("win", 1.9, 5.4, 0.7, 0.9, {"lit": True})]}, tops={0: lambda x: top(x - 1.9), 2: lambda x: top(1.9 - x)}, skip=(1, 3), joists=(), corners=False, floor=False, style="slash", bay=1.2)
    chimney(m, rng, 1.25, 0.8, 5.2, 9.6, 0.75, 0.75, (0.05, -0.02), 2)
    # flap and counter
    bar(m, rng, [(-0.6, -2.28, 2.12), (-0.6, -3.25, 2.42)], 1.85, 0.05, UP, BOARD)
    for x in (-1.4, 0.2):
        pole(m, rng, (x, -2.25, 1.2), (x, -3.05, 2.33), 0.022)
    bar(m, rng, [(-1.65, -2.45, 0.98), (0.45, -2.45, 0.96)], 0.6, 0.07, UP, OLDOAK)
    for x in (-1.5, 0.3):
        bar(m, rng, [(x, -2.2, 0.5), (x, -2.65, 0.92)], 0.09, 0.09, X, TIMBER)
    for k in range(5):
        loaf(m, rng, (-1.4 + k * 0.36, -2.5 + rng.uniform(-0.1, 0.06), 1.0), rng.uniform(0.11, 0.15), "#7c6c5a")
    wax(m, rng, (0.32, -2.55, 1.0), 0.13, 0.03)
    # the oven's back, a round belly under its own little roof
    turned(m, (2.15, 0.7, -0.1), [(1.0, 0), (1.05, 0.5), (1.0, 1.0), (0.8, 1.4), (0.45, 1.7), (0, 1.8)], rockc(rng, "#b0a498", 0.55), "granite", 12, bump=0.08, seed=3)
    for k in range(9):
        a = -1.2 + k * 0.3
        stone(m, rng, V((2.15, 0.7, 0.12 + 0.24 * (k % 3))) + flat(a) * 1.03, (0.09, 0.19, 0.12), RZ(a), rockc(rng), 0.03)
    def plait(s_, o, r, u):
        for sg in (-1, 1):
            relief(s_, o - u * 0.02, r, u, [([(sg * math.sin(k * 0.9) * 0.07 + (k - 4) * 0.05, math.cos(k * 0.45 + 1.4) * -0.12) for k in range(9)], 1.6)], 0.04, C("#9c8460"), "detail")
    bracket_sign(m, rng, (0.95, -2.62, 3.05), -Y, 0.95, (0.6, 0.42), plait)
    warp(m, 0, crooked(-0.018, -0.012, 0.09, 1.8, 0.008))
    bag(m, rng, (1.9, -2.55, 0), 1.2)
    bag(m, rng, (2.2, -2.1, 0), 1.15, True)
    doorstep(m, rng, 1.15, -2.2, 1.1, 1, 0.13)
    climb(m, rng, (-1.9, 0.3, 0), (-2.0, 1.0, 3.8), -X, 18, 0.8)
    foot(m, rng, P0, 12)
    return m


def shop_toys(rng):
    """The doll maker on the corner where two lanes meet: a house like a flat iron. Its dolls sit in the window and wait."""
    m = M()
    T0 = [(-0.75, -2.7), (0.75, -2.7), (2.2, 2.4), (-2.2, 2.4)]
    grow = lambda q, z: [(x + math.copysign(q, x), y + math.copysign(q, y)) for x, y in z]  # noqa: E731
    T1, T2 = grow(0.16, T0), grow(0.32, T0)
    storey(m, rng, T0, -0.3, 2.4, {1: [("hole", 1.6, 0.95, 1.9, 1.05, {"deep": 0.55}), ("door", 3.7, 0.1, 0.9, 1.85, {"ajar": 0.5, "paint": "#5c5458"})], 0: [("win", 0.75, 1.1, 0.7, 0.85, {})], 2: [("win", 2.2, 1.1, 0.8, 0.8, {"boards": 2})], 3: [("win", 2.0, 1.1, 0.8, 0.8, {})]}, "stone")
    storey(m, rng, T1, 2.4, 4.4, {0: [("win", 0.9, 3.15, 0.85, 0.9, {"nx": 3, "lit": True})], 1: [("win", 1.5, 3.2, 0.7, 0.85, {}), ("win", 3.6, 3.2, 0.7, 0.85, {"shut": (2.7, None), "paint": "#5c5458"})], 3: [("win", 1.6, 3.2, 0.7, 0.85, {}), ("win", 3.8, 3.2, 0.7, 0.85, {})], 2: [("win", 2.4, 3.2, 0.7, 0.85, {})]}, joists=(0, 1, 3), style="x")
    storey(m, rng, T2, 4.4, 6.2, {0: [("win", 1.05, 5.05, 0.7, 0.8, {})], 1: [("win", 2.8, 5.05, 0.7, 0.8, {"drop": 0.3, "shut": (None, 2.8), "paint": "#5c5458"})], 3: [("win", 2.8, 5.05, 0.7, 0.8, {})], 2: [("win", 1.4, 5.05, 0.7, 0.8, {}), ("win", 3.6, 5.05, 0.7, 0.8, {})]}, joists=(0, 1, 3), style="slash", bay=1.25)
    T3 = [V((x, y, 6.12)) for x, y in grow(0.36, T2)]
    f, b = V((0, -1.7, 9.7)), V((0, 1.2, 9.3))
    for (i, j), (p, q), n in (((0, 1), (f, f), 3), ((1, 2), (f, b), 9), ((2, 3), (b, b), 7), ((3, 0), (b, f), 9)):
        roof(m, rng, span(T3[i], T3[j], n, 0.06, None, rng, 0.02), span(p, q, n, 0.1 if n == 9 else 0), 0.09, SLATE, fall=0.04)
    ridge_cap(m, rng, span(f + UP * 0.05, b + UP * 0.05, 4, 0.1))
    for i, p in ((0, f), (1, f), (2, b), (3, b)):
        ridge_cap(m, rng, [T3[i].lerp(p, t) + UP * (0.05 - 0.09 * 3.4 * math.sin(math.pi * t)) for t in [k / 6 for k in range(7)]], w=0.13, drop=0.09)
    for p in (f, b):
        line(m, [p, p + UP * 0.45, p + UP * 0.8], [0.06, 0.05, 0.015], IRONC, 5)
        ball(m, p + UP * 0.42, 0.09, C(IRONC), sub=1)
    chimney(m, rng, -1.1, 1.3, 6.6, 10.2, 0.6, 0.6, (0.03, 0.03), 1)
    # the window of dolls, on the lane side
    d = V((1.45, 5.1, 0)).normalized()
    o = V((d.y, -d.x, 0))
    at = lambda x, q, z: V((0.75, -2.7, 0)) + d * x + o * q + UP * z  # noqa: E731
    bar(m, rng, [at(0.5, 0.16, 0.95), at(2.7, 0.16, 0.95)], 0.55, 0.06, UP, OLDOAK)
    bar(m, rng, [at(1.6, 0.05, 2.1), at(1.6, 0.8, 1.98)], 2.1, 0.05, UP, BOARD)
    yw = math.atan2(o.x, -o.y)
    for k, (x, c, h) in enumerate(((0.85, "#6e4c48", 0.42), (1.2, "#5c6468", 0.36), (1.58, "#74705c", 0.5), (1.98, "#6a5a70", 0.34), (2.32, "#5a5c4c", 0.44))):
        puppet(m, rng, at(x, 0.12, 0.98), h * 1.15, c, yw + (0.0 if k != 3 else 0.7))
    puppet(m, rng, at(2.6, 0.5, 0.42), 0.4, "#6e6458", yw - 0.4)
    bar(m, rng, [at(2.4, 0.45, 0.36), at(2.8, 0.45, 0.36)], 0.35, 0.05, UP, OLDOAK)
    for x in (2.45, 2.75):
        bar(m, rng, [at(x, 0.45, 0), at(x, 0.45, 0.35)], 0.3, 0.05, d, OLDOAK, faces="tbs")
    bracket_sign(m, rng, (0, -2.95, 3.0), -Y, 0.7)
    puppet(m, rng, (0, -3.55, 2.35), 0.62, "#6e4c48")
    for x in (-0.07, 0.07):
        line(m, [(x, -3.55, 2.72), (x * 0.6, -3.52, 3.02)], 0.006, HEMP, 3)
    warp(m, 0, crooked(0.02, -0.014, 0.08, 3.6, -0.012))
    foot(m, rng, T0, 14)
    climb(m, rng, (-1.9, 1.2, 0), (-2.2, 1.6, 4.2), V((-1, -0.28, 0)), 16, 0.8)
    return m


def gen_shop(rng, v):
    return fit([shop_baker, shop_toys][v](rng))


# ================================================================ the street and the green

def pentroof(m, rng, c, w, d, rise_=0.45, yaw=0.0, tint=SHINGLE, course=0.24):
    """A small gabled board roof (ridge along X before yaw). c = middle of its eaves' height."""
    s = M()
    for sg in (-1, 1):
        ev = span((-w / 2, sg * d / 2, 0), (w / 2, sg * d / 2, 0), max(3, round(w / 0.4)), 0.02, None, rng, 0.015)
        roof(s, rng, ev, span((-w / 2, 0, rise_), (w / 2, 0, rise_), len(ev) - 1, 0.03), 0.03, tint, None, 0.03, 0.025, True, 0.01, course, 0.6)
    ridge_cap(s, rng, [(-w / 2 - 0.02, 0, rise_), (0, 0, rise_ - 0.03), (w / 2 + 0.02, 0, rise_)], tint, 0.09, 0.07, 0.35)
    into(m, s, c, RZ(yaw))


def gen_stall(rng, v):
    """Market stalls: 1 under a patched awning with turnips and gourds on sale; 2 a pedlar's booth on wheels, broken down, its shelves of candles half burnt."""
    m = M()
    if v == 0:
        for x in (-1.35, 1.35):
            pole(m, rng, (x, 0.55, -0.1), (x * 0.98, 0.6, 2.55), 0.05)
            pole(m, rng, (x, -0.75, -0.1), (x * 1.02, -0.8, 2.05), 0.045)
        pole(m, rng, (-1.55, 0.6, 2.5), (1.55, 0.6, 2.46), 0.04)
        pole(m, rng, (-1.6, -0.8, 2.0), (1.6, -0.8, 1.9), 0.04)
        n, rows = 14, 6
        grid = [[V((-1.55 + 3.1 * i / n, 0.68 - 1.75 * j / rows, 2.56 - 0.55 * (j / rows) - 0.12 * math.sin(math.pi * j / rows) * (0.6 + 0.4 * math.sin(i * 0.9)) - 0.06 * math.sin(math.pi * i / n))) for i in range(n + 1)] for j in range(rows + 1)]
        grid.append([p + V((0.02, -0.03, -0.2 - 0.1 * (i % 2))) for i, p in enumerate(grid[-1])])
        drape(m, rng, grid, "#8c8474", lambda c: UP - Y * 0.3, ("#6e4a48", 2), 0.45)
        quad(m, [(0.4, 0.05, 2.33), (0.85, 0.0, 2.32), (0.8, -0.4, 2.2), (0.42, -0.36, 2.2)], "homespun", C("#66706c"), UP)
        for k in range(4):
            bar(m, rng, [(-1.45, -0.72 + k * 0.27, 0.86 + 0.03 * k), (1.45, -0.72 + k * 0.27, 0.85 + 0.03 * k)], 0.26, 0.04, UP, BOARD)
        for x in (-1.2, 1.2):
            for sg in (-1, 1):
                bar(m, rng, [(x, -0.3 + sg * 0.4, 0), (x, -0.3 - sg * 0.25, 0.84)], 0.09, 0.05, X, OLDOAK)
        crate_(m, rng, (-0.95, -0.35, 0.9), 0.7, 0.55, 0.22, 0.05, fill=("#a89ea0", "#8c7484", "#b0aa98"))
        crate_(m, rng, (-0.15, -0.3, 0.9), 0.65, 0.5, 0.2, -0.08, fill=("#6c8058", "#7c8c5c"))
        for x, y, r in ((0.55, -0.4, 0.17), (0.95, -0.35, 0.2), (0.75, -0.05, 0.14)):
            gourd(m, rng, (x, y, 0.92), r)
        gourd(m, rng, (1.75, -0.7, 0), 0.3, P.PUMPKIN[2])
        bag(m, rng, (-1.75, -0.5, 0), 1.1)
        # scales, hung from the front pole, one pan down
        c = V((0.2, -0.85, 1.93))
        line(m, [c, c - UP * 0.25], 0.008, IRONC, 3)
        line(m, [c + V((-0.25, 0, -0.32)), c - UP * 0.25, c + V((0.25, 0, -0.18))], 0.012, IRONC, 4)
        for sx, dz in ((-1, -0.32), (1, -0.18)):
            p = c + V((sx * 0.25, 0, dz))
            for a in range(3):
                line(m, [p, p + flat(a * TAU / 3) * 0.1 - UP * 0.3], 0.004, HEMP, 3)
            turned(m, p - UP * 0.33, [(0, 0), (0.08, 0.005), (0.11, 0.035), (0.07, 0.015), (0, 0.012)], "#7c7464", n=9)
        foot(m, rng, box(0, 0, 2.6, 1.3), 7)
    else:
        s = M()
        for k in range(5):
            bar(s, rng, [(-1.15, -0.55 + k * 0.26, 0.62), (1.15, -0.55 + k * 0.26, 0.62)], 0.25, 0.05, UP, BOARD)
        for y in (-0.5, 0.5):
            bar(s, rng, [(-1.1, y, 0.54), (2.1, y * 0.8, 0.5)], 0.09, 0.12, UP, OLDOAK)
        for x, y, h in ((-1.1, -0.62, 1.95), (1.1, -0.62, 1.95), (-1.1, 0.58, 2.1), (1.1, 0.58, 2.1)):
            bar(s, rng, [(x, y, 0.55), (x, y, h)], 0.08, 0.08, Y, TIMBER)
        for k in range(9):  # back boards, one gone
            if k != 6:
                bar(s, rng, [(-1.02 + k * 0.255, 0.6, 0.6), (-1.02 + k * 0.255, 0.6, 2.0)], 0.245, 0.03, Y, BOARD)
        for z, y in ((1.0, 0.42), (1.38, 0.45)):
            bar(s, rng, [(-1.05, y, z), (1.05, y, z)], 0.28, 0.035, UP, BOARD)
        bar(s, rng, [(-1.15, -0.72, 0.98), (1.15, -0.72, 0.98)], 0.34, 0.04, UP, BOARD)
        for k in range(9):
            bar(s, rng, [(-1.02 + k * 0.255, -0.64, 0.62), (-1.02 + k * 0.255, -0.64, 0.96)], 0.245, 0.03, Y, "#6c7470", faces="tbs")
        s2 = M()
        pentroof(s2, rng, (0, 0, 2.02), 2.75, 1.85, 0.62, 0, SHINGLE, 0.24)
        into(s, s2)
        for z in (1.02, 1.4):
            x = -0.95
            while x < 0.95:
                h = rng.choice((0.07, 0.12, 0.2, 0.24))
                wax(s, rng, (x, 0.4 + rng.uniform(-0.05, 0.05), z), h, rng.uniform(0.022, 0.035), rng.random() < 0.22)
                x += rng.uniform(0.11, 0.24)
        for x, h, l_ in ((-0.8, 0.16, True), (-0.7, 0.09, False), (0.3, 0.2, True), (0.42, 0.12, False), (0.85, 0.08, True)):
            wax(s, rng, (x, -0.72, 1.0), h, 0.032, l_)
        for k in range(7):  # dips hanging in pairs from the eave
            x = -0.9 + k * 0.3
            line(s, [(x, -0.72, 1.92), (x, -0.72, 1.72)], 0.005, HEMP, 3)
            turned(s, (x, -0.72, 1.48), [(0.02, 0), (0.018, 0.22), (0, 0.24)], "#c0b698", n=5)
        cartwheel(s, rng, (-0.55, -0.72, 0.42), 0.42)
        cartwheel(s, rng, (-0.55, 0.72, 0.42), 0.42)
        into(m, s, (0, 0, -0.02), rot(0.0, 0.13, 0.0))
        cartwheel(m, rng, (1.35, -1.15, 0.06), 0.42, rot(math.pi / 2 - 0.08, 0, 0.5), broken=True)
        stone(m, rng, (1.05, 0.4, 0.12), (0.2, 0.18, 0.16), RZ(0.4))
        foot(m, rng, box(0, 0, 2.2, 1.4), 9)
    return fit(m)


def gen_well(rng, v):
    """The thorpe's well under its own steep hat. Somebody has nailed it shut and laid a millstone on the boards."""
    m = M()
    R0, n = 0.95, 14
    col = rockc(rng, STONE, 0.6)
    for j in range(3):
        for k in range(n):
            a = (k + 0.5 * (j % 2)) * TAU / n
            stone(m, rng, V((math.cos(a) * R0, math.sin(a) * R0, 0.1 + j * 0.27)), (R0 * math.pi / n * 1.02, 0.17, 0.135), RZ(a + math.pi / 2), col, 0.035, 0.02)
    turned(m, (0, 0, 0.3), [(R0, 0), (0, 0.0)], (0.01, 0.012, 0.012), "planks", 12)
    for k in range(7):  # the lid of boards
        y = -0.78 + k * 0.26
        h = math.sqrt(max(0.1, 1.05 - y * y)) + rng.uniform(0.02, 0.14)
        if k != 1:
            bar(m, rng, [(-h, y, 0.81), (h, y, 0.81 + rng.uniform(-0.01, 0.02))], 0.245, 0.04, UP, BOARD)
    for y in (-0.6, 0.55):
        bar(m, rng, [(-0.35 if y < 0 else 0.5, -0.95, 0.86), (-0.3 if y < 0 else 0.45, 0.95, 0.86)], 0.16, 0.04, UP, OLDOAK)
    turned(m, (0.12, 0.05, 0.88), [(0, 0), (0.46, 0.0), (0.48, 0.03), (0.47, 0.15), (0.1, 0.17), (0.09, 0.08), (0, 0.08)], rockc(rng, "#b8b4ac", 0.45, 0), "granite", 16)
    for sx in (-1, 1):
        bar(m, rng, [(sx * 1.18, 0, -0.2), (sx * 1.14, 0.0, 2.45)], 0.2, 0.18, Y, TIMBER, bow=0.05)
        bar(m, rng, [(sx * 1.15, 0, 1.75), (sx * 0.65, 0, 2.35)], 0.11, 0.11, Y, TIMBER)
        for sy in (-1, 1):
            bar(m, rng, [(sx * 1.15, 0, 1.8), (sx * 1.15, sy * 0.75, 2.35)], 0.1, 0.1, X, TIMBER)
        bar(m, rng, [(sx * 1.15, -0.95, 2.42), (sx * 1.15, 0.95, 2.42)], 0.14, 0.14, UP, TIMBER)
    for y in (-0.9, 0.9):
        bar(m, rng, [(-1.3, y, 2.5), (1.3, y, 2.5)], 0.13, 0.13, UP, TIMBER)
    # windlass
    pole(m, rng, (-1.25, 0, 1.45), (1.35, 0, 1.45), 0.085, sides=8, sag=0.0, thin=1.0, caps=("flat", "flat"))
    line(m, [(1.35, 0, 1.45), (1.4, 0.0, 1.45), (1.42, 0.22, 1.2), (1.6, 0.22, 1.2)], 0.02, IRONC, 5)
    for k in range(5):
        turned(m, (-0.25 + k * 0.05, 0, 1.45), [(0.088, -0.025), (0.11, 0), (0.088, 0.025)], HEMP, n=8, axis=X)
    line(m, [(-0.05, -0.1, 1.45), (-0.05, -0.1, 1.2)], 0.018, HEMP, 5)
    s = M()
    cask(s, rng, (0, 0, 0), 0.17, 0.3, lid=False)
    into(m, s, (-1.05, -1.3, 0.16), rot(1.35, 0, 0.5))
    # the hat: four sides, bent
    ov = 0.42
    c4 = [V((sx * (1.2 + ov), sy * (0.95 + ov), 2.32)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    k0 = len(m.verts)
    for k in range(4):
        roof(m, rng, span(c4[k], c4[(k + 1) % 4], 6, 0.05, None, rng, 0.02), [V((0, 0, 5.0))] * 7, 0.13, SHINGLE, None, 0.05, 0.04, True, 0.02, 0.34, 0.65, fall=0.06)
    for k in range(4):
        ridge_cap(m, rng, [c4[k].lerp(V((0, 0, 5.0)), t) + UP * (0.04 - 0.13 * 2.68 * math.sin(math.pi * t)) for t in [i / 6 for i in range(7)]], SHINGLE, 0.1, 0.07, 0.34)
    line(m, [(0, 0, 4.85), (0, 0, 5.2), (0, 0, 5.32)], [0.07, 0.05, 0.02], IRONC, 5)
    sheaf(m, rng, (0, 0, 5.15), 0.5, UP, n=7, tint="#7c7c68")
    warp(m, k0, lambda p: (p.x + 0.42 * max(0, (p.z - 2.4) / 2.6) ** 2, p.y + 0.1 * max(0, (p.z - 2.4) / 2.6) ** 2, p.z))
    warp(m, 0, crooked(0.02, -0.01, 0.03, 1.0, 0, 0.9))
    foot(m, rng, [(math.cos(a) * 1.05, math.sin(a) * 1.05) for a in [k * TAU / 8 for k in range(8)]], 12)
    ivy(m, rng, (0.9, -0.6, 0.6), V((0.8, -0.6, 0)), 6)
    return fit(m)


def wreath(m, rng, c, r, axis=UP, thick=0.07, n=20, tone="barley_pale"):
    """A ring plaited of barley."""
    c, ax = V(c), V(axis).normalized()
    a0 = ax.orthogonal().normalized()
    b0 = ax.cross(a0)
    cc = C("#86866c")
    pts = [c + (a0 * math.cos(k * TAU / n) + b0 * math.sin(k * TAU / n)) * r for k in range(n + 1)]
    tube(m, pts, [thick * (0.85 + 0.3 * (k % 2)) for k in range(n)] + [thick * 0.85], "straw", sides=6, tex_w=9, tex_h=0.4, colfn=lambda f, th, co: mulc(cc, 0.75 + 0.3 * math.sin(f * 60 + th * 2)))
    for k in range(n):
        p = pts[k]
        o = (p - c).normalized()
        d = (o * 0.6 + (pts[k + 1] - p).normalized() * 0.8 + rand_unit(rng) * 0.35).normalized()
        card(m, p, d, rand_unit(rng), thick * 4.5, thick * 4.5, "barley", leafc(tone, rng), normal=o + UP * 0.4, segs=1)


def gen_harvestpole(rng, v):
    """The harvest pole on the green, never taken down: hoops of barley, ribbons for every household, gifts at its foot that nobody collected."""
    m = M()
    pts = [V((0, 0, -0.3)), V((0.03, 0, 2.0)), V((0.14, 0.02, 4.4)), V((0.12, 0, 6.6)), V((0.22, 0.02, 8.2))]
    f = wood(rng, OLDOAK, 0.3)
    tube(m, pts, [0.17, 0.15, 0.13, 0.11, 0.09], "planks", sides=9, tex_w=9, colfn=lambda t, th, co: f(co, V((0, 0, 0))))
    red = C("#6e4440")
    for k in range(26):  # a band of dull red wound round it
        a0, a1 = k * 0.75, (k + 1) * 0.75
        z0, z1 = 0.6 + k * 0.25, 0.6 + (k + 1) * 0.25
        q = []
        for a, z in ((a0, z0), (a1, z1), (a1, z1 + 0.1), (a0, z0 + 0.1)):
            p, _ = point_on(pts, min(1, (z + 0.3) / 8.5))
            q.append(V((p.x, p.y, z)) + flat(a) * (0.175 - 0.009 * z))
        quad(m, q, "homespun", mulc(red, 0.8 + 0.3 * NO(q[0], 2)), flat((a0 + a1) / 2))
    top = pts[-1]
    sheaf(m, rng, top - UP * 0.1, 1.25, UP, n=13, tint="#94937a")
    cols = ("#6e4440", "#7c6c80", "#6a7c88", "#8c8c7c", "#5c6c58")
    for z, r, tilt in ((7.45, 0.72, 0.12), (6.2, 1.1, -0.1)):
        c, _ = point_on(pts, (z + 0.3) / 8.5)
        ax = (UP + X * tilt).normalized()
        wreath(m, rng, c, r, ax, 0.075, 22)
        for k in range(4):
            a = k * math.pi / 2 + 0.4
            d = flat(a) - ax * flat(a).dot(ax)
            line(m, [c + d * r, c + UP * 0.55], 0.012, HEMP, 3)
    c, _ = point_on(pts, 6.5 / 8.5)
    for k in range(10):
        a = k * TAU / 10 + 0.2
        p = c + flat(a) * 1.1 - UP * 0.05
        ln = rng.uniform(1.8, 3.6)
        cc = C(cols[k % 5])
        w = 0.11
        prev = None
        for i in range(8):
            t = i / 7
            q = p + WIND * ln * 0.35 * t ** 1.6 - UP * ln * (t - 0.18 * t * t) + Y * 0.1 * math.sin(t * 6 + k) + X * 0.06 * math.sin(t * 9 + k * 2)
            s = flat(a + 1.2 + math.sin(t * 4 + k) * 0.8)
            row = (q - s * w / 2, q + s * w / 2)
            if prev:
                n_ = (prev[1] - prev[0]).cross(row[0] - prev[0]).normalized()
                for sg in (1, -1):
                    quad(m, [prev[0], prev[1], row[1], row[0]], "homespun", mulc(cc, 0.75 + 0.3 * NO(q, 3)), n_ * sg)
            prev = row
    for k in range(3):  # stay ropes to pegs
        a = k * TAU / 3 + 0.9
        sagline(m, pts[2] + flat(a) * 0.1, flat(a) * 2.5 + UP * 0.1, 0.25, 0.018)
        bar(m, rng, [flat(a) * 2.55 - UP * 0.2, flat(a) * 2.45 + UP * 0.22], 0.08, 0.08, Y, OLDOAK)
    for k in range(9):
        a = k * TAU / 9
        stone(m, rng, flat(a) * 0.75 + UP * 0.08, (0.27, 0.17, 0.17), RZ(a + math.pi / 2), None, 0.05)
    gourd(m, rng, (0.95, -0.85, 0), 0.24, P.PUMPKIN[3])
    gourd(m, rng, (1.3, -0.6, 0), 0.15, P.PUMPKIN[0])
    for x, y, y1 in ((-0.9, -0.95, 0.3), (-1.2, -0.6, 0.8)):
        s = M()
        sheaf(s, rng, (0, 0, 0), 0.7, UP, n=8, tint="#84846c")
        into(m, s, (x, y, 0.1), rot(1.45, 0, y1))
    puppet(m, rng, (0.3, -0.78, 0.27), 0.42, "#6a7c88", 0.1)
    for x, y, h in ((-0.2, -0.95, 0.12), (-0.05, -1.05, 0.07), (0.6, -1.05, 0.1)):
        wax(m, rng, (x, y, 0), h, 0.035, x < 0)
    foot(m, rng, [flat(k * TAU / 8) * 0.95 for k in range(8)], 9)
    return fit(m)


def tablecloth(m, rng, x0, x1, y0, y1, z, tint="#a8a294", hang=0.38, tear=None):
    nx, xs = max(6, round((x1 - x0) / 0.4)), None
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    rows = []
    prof = [(-1, 0.0, 1.0), (-1, 0.0, 0.5), (-1, 0.0, 0.0), (0, 0, 0), (1, 0.0, 0.0), (1, 0.0, 0.5), (1, 0.0, 1.0)]
    for side, _, h in prof:
        row = []
        for i, x in enumerate(xs):
            w = math.sin(i * 1.9) * 0.05 * h + 0.02 * h
            y = (y0 + y1) / 2 if side == 0 else (y0 - 0.015 - w - 0.05 * h if side < 0 else y1 + 0.015 + w + 0.05 * h)
            row.append(V((x + (0.04 * h * math.sin(i * 2.3)), y, z + 0.012 - hang * h * (1 + 0.18 * math.sin(i * 1.1 + side)))))
        rows.append(row)
    mid = V(((x0 + x1) / 2, (y0 + y1) / 2, z - 0.4))
    drape(m, rng, rows, tint, lambda c: (c - mid) * V((0.05, 1, 1)) + UP * 0.05 if False else V((0, (c.y - mid.y), max(0.0, c.z - z + 0.1) * 6)), None, 0.45, tear)


def plate_place(m, rng, x, y, z, side, kind=0):
    dish(m, (x, y, z), 0.13, rng.choice(("#8c8678", "#7c8084", "#94897a")), 10, [None, "#6c5a48", "#74805c", "#8c7c60"][kind % 4])
    cup(m, rng, (x + 0.2 * side, y - 0.1 * side, z), 0.13, 0.04, rng.choice(("#74706a", "#6c5c50")), fallen=rng.random() < 0.12)
    bar(m, rng, [(x - 0.18 * side, y - 0.08, z + 0.008), (x - 0.18 * side, y + 0.1, z + 0.008)], 0.016, 0.008, UP, "#8c8c8c", faces="ts", mat="detail")
    line(m, [(x - 0.06, y - side * 0.0 + 0.16 * (1 if y < 0 else -1) * -1, z + 0.012), (x + 0.1, y + 0.17 * (-1 if y < 0 else 1), z + 0.02)], [0.006, 0.013], "#a09c80", 4)  # an ear of barley at each place


def gen_feast(rng, v):
    """The harvest supper, laid in the street for people who never sat down. 1: the candles still burn, and somebody has set the last sheaf at the
    head of the table and given it a chair. 2: the far end of another table has gone down, the cloth is green, a chair has fallen; one place is still kept clean."""
    m = M()
    if v == 0:
        x0, x1, z = -2.7, 2.7, 0.78
        for k in range(4):
            bar(m, rng, [(x0, -0.39 + k * 0.26, z - 0.03), (x1, -0.39 + k * 0.26, z - 0.03)], 0.255, 0.045, UP, OLDOAK)
        for x in (-2.1, 0.0, 2.1):
            for sg in (-1, 1):
                bar(m, rng, [(x, sg * 0.42, 0), (x, -sg * 0.12, z - 0.06)], 0.1, 0.06, X, OLDOAK, faces="tbs")
            bar(m, rng, [(x, -0.4, z - 0.09), (x, 0.4, z - 0.09)], 0.09, 0.07, UP, OLDOAK)
        bar(m, rng, [(-2.1, 0, 0.3), (2.1, 0, 0.3)], 0.09, 0.06, UP, OLDOAK)
        tablecloth(m, rng, x0 + 0.15, x1 - 0.12, -0.52, 0.52, z)
        zt = z + 0.016
        for k in range(5):
            for sg in (-1, 1):
                plate_place(m, rng, -2.1 + k * 1.02 + rng.uniform(-0.05, 0.05), sg * 0.34, zt, sg, k + (sg > 0))
        for x, n in ((-1.55, 3), (0.0, 3), (1.5, 3)):  # branched candlesticks, burnt low
            turned(m, (x, 0, zt), [(0.09, 0), (0.07, 0.02), (0.02, 0.05), (0.018, 0.22), (0.03, 0.25), (0, 0.25)], "#6c675c", n=8)
            line(m, [(x - 0.17, 0, zt + 0.27), (x - 0.13, 0, zt + 0.18), (x, 0, zt + 0.2), (x + 0.13, 0, zt + 0.18), (x + 0.17, 0, zt + 0.27)], 0.012, "#6c675c", 5)
            for dx, h in ((-0.17, 0.1), (0, 0.13), (0.17, 0.06)):
                wax(m, rng, (x + dx, 0, zt + 0.27), h * rng.uniform(0.8, 1.2), 0.022, True)
        gourd(m, rng, (0.52, 0.02, zt - 0.02), 0.17, P.PUMPKIN[1])
        gourd(m, rng, (0.8, -0.05, zt - 0.02), 0.11, P.PUMPKIN[3])
        loaf(m, rng, (-0.55, 0.0, zt), 0.17)
        loaf(m, rng, (-0.85, 0.05, zt), 0.12)
        jug(m, rng, (-1.05, 0.05, zt), 0.3)
        jug(m, rng, (1.1, 0.05, zt), 0.26, "#6c6458")
        dish(m, (2.05, 0.0, zt), 0.2, "#7c8084", 12, "#6a4c40")
        for sg in (-1, 1):
            bench_(m, rng, (-2.3, sg * 0.95, 0), (-0.15, sg * (0.93), 0))
            bench_(m, rng, (0.15, sg * 0.92, 0), (2.25, sg * 0.98, 0))
        # the head of the table: a high chair, in it the last sheaf, dressed
        s = M()
        for x in (-0.3, 0.3):
            bar(s, rng, [(x, -0.28, 0), (x, -0.28, 0.72)], 0.07, 0.07, Y, OLDOAK)
            bar(s, rng, [(x, 0.28, 0), (x, 0.28, 0.5), (x * 0.95, 0.36, 1.75)], 0.07, 0.07, Y, OLDOAK)
            bar(s, rng, [(x, -0.34, 0.74), (x, 0.32, 0.74)], 0.09, 0.05, UP, OLDOAK)
        bar(s, rng, [(0, -0.32, 0.45), (0, 0.3, 0.45)], 0.62, 0.05, UP, OLDOAK)
        for k in range(4):
            bar(s, rng, [(-0.21 + 0.14 * k, 0.29, 0.5), (-0.2 + 0.133 * k, 0.36, 1.6 + 0.12 * (k in (1, 2)))], 0.13, 0.035, Y, OLDOAK)
        bar(s, rng, [(-0.33, 0.355, 1.62), (0, 0.36, 1.78), (0.33, 0.355, 1.62)], 0.12, 0.06, Y, OLDOAK)
        sheaf(s, rng, (0, 0.05, 0.47), 1.0, V((0, 0.06, 1)), n=15, tint="#98977c", r=0.13)
        # a shawl round it, and a garland where the head would be
        g = [[V((math.sin(a) * r, 0.06 - math.cos(a) * r * 0.8, h)) + V((0, 0, 0.03 * math.sin(a * 5))) for a in [-2.6 + 5.2 * i / 12 for i in range(13)]] for h, r in ((1.12, 0.17), (1.02, 0.25), (0.88, 0.31), (0.72, 0.33))]
        drape(s, rng, g, "#6e5c64", lambda c: V((c.x, c.y - 0.06, 0.2)), None, 0.5)
        wreath(s, rng, (0, 0.05, 1.33), 0.24, UP - Y * 0.25, 0.035, 14)
        into(m, s, (3.3, 0, 0), RZ(-math.pi / 2))
        plate_place(m, rng, 2.42, -0.02, zt, 1, 0)
        chair(m, rng, (-3.25, 0.1, 0), math.pi / 2 + 0.35)
        lamp(m, rng, (-3.0, -1.0, 0.18), 1.0, True)
        P.ribbon(m, rng, (3.55, -0.2, 1.7), 0.5, 0.07, "#6e4440")
        for x, y in ((-2.2, 1.3), (1.0, 1.25), (0.4, -1.3), (2.7, -0.7), (-1.0, -1.25)):
            tuft(m, rng, (x, y, 0), 0.45, 3)
    else:
        s = M()  # the table, tilted: the trestle under its right end has gone
        z = 0.76
        for k in range(4):
            bar(s, rng, [(-1.7, -0.39 + k * 0.26, z - 0.03), (1.9, -0.39 + k * 0.26, z - 0.03)], 0.255, 0.045, UP, OLDOAK)
        k0 = len(s.verts)
        tablecloth(s, rng, -1.6, 1.75, -0.52, 0.52, z, "#82846e", 0.36, lambda i, j: (i, j) in ((0, 3), (0, 6), (5, 2), (1, 6), (4, 7), (5, 7), (5, 8)))
        del k0
        zt = z + 0.016
        for k in range(3):
            plate_place(s, rng, -0.95 + k * 0.55, 0.32, zt, 1, 2 * k)
            plate_place(s, rng, -1.05 + k * 0.6, -0.33, zt, -1, 2)
        turned(s, (-0.35, 0, zt), [(0.09, 0), (0.02, 0.05), (0.018, 0.2), (0.035, 0.23), (0, 0.23)], "#6c675c", n=8)
        wax(s, rng, (-0.35, 0, zt + 0.22), 0.05, 0.024, False)
        loaf(s, rng, (0.2, 0.05, zt), 0.16, "#5c6450")
        for k in range(16):
            x = rng.uniform(-0.2, 1.7)
            card(s, (x, rng.uniform(-0.5, 0.5), zt + 0.02), (flat(rng.uniform(0, 6)) + UP * 0.12).normalized(), rand_unit(rng), 0.6, 0.5, "ivy", mulc(leafc("ivy", rng), 1.2), normal=UP, segs=1, face=UP + rand_unit(rng) * 0.2)
        r = rot(0, math.asin(0.62 / 3.0), 0)
        o = V((-1.2, 0, 0.76))
        into(m, s, o - r @ V((-1.2, 0, 0.76)), r)
        for sg in (-1, 1):
            bar(m, rng, [(-1.2, sg * 0.42, 0), (-1.2, -sg * 0.12, 0.7)], 0.1, 0.06, X, OLDOAK)
        bar(m, rng, [(-1.2, -0.4, 0.67), (-1.2, 0.4, 0.67)], 0.09, 0.07, UP, OLDOAK)
        for a, b in (((1.0, -0.75, 0.04), (1.95, -0.6, 0.06)), ((1.3, -0.95, 0.08), (1.7, -0.2, 0.1))):
            bar(m, rng, [a, b], 0.1, 0.06, UP, OLDOAK)
        bench_(m, rng, (-1.6, 0.95, 0), (0.6, 1.0, 0))
        s = M()
        bench_(s, rng, (-1.0, 0, 0), (1.0, 0, 0))
        into(m, s, (0.3, -1.35, 0.14), rot(1.72, 0, 0.12))
        # the kept place: a chair drawn up, a clean plate, a candle
        chair(m, rng, (-2.25, 0.0, 0), math.pi / 2)
        dish(m, (-1.5, 0.02, 0.855), 0.14, "#b4b2a8", 12)
        wax(m, rng, (-1.42, 0.27, 0.85), 0.1, 0.028, True)
        cup(m, rng, (-1.42, -0.2, 0.85), 0.13, 0.04, "#94928a")
        chair(m, rng, (2.4, 0.6, 0.2), 0, rot(1.5, 0.0, 2.3))
        dish(m, (2.15, -0.3, 0.01), 0.13, "#8c8678")
        cup(m, rng, (2.3, 0.05, 0.0), fallen=True)
        jug(m, rng, (2.0, 0.95, 0), 0.3)
        gourd(m, rng, (1.9, 0.35, -0.02), 0.19, P.PUMPKIN[0], tilt=0.7)
        for x, y in ((1.6, 0.7), (2.0, -0.4), (0.6, 0.75), (1.0, -1.1), (-0.4, -1.0), (-1.4, 1.3), (1.4, -0.4), (0.4, 1.25)):
            tuft(m, rng, (x, y, 0), 0.6, 3)
        tuft(m, rng, (1.55, -0.9, 0), 0.7, 3, "nettle", "nettle", 0.8, 0.1)
    return fit(m)


def gen_lamp(rng, v):
    """1: a lamp post bent like an old man over the lane, burning. 2: a stone pillar with a lamp house and a slate cap, out. 3: a twin arm, one lamp gone, a wreath in its place."""
    m = M()
    if v == 0:
        f = wood(rng, OLDOAK, 0.4)
        pts = [V(p) for p in ((0, 0, -0.3), (0.05, 0, 0.9), (-0.06, 0, 1.9), (0.02, 0, 2.7), (0.3, 0, 3.15), (0.62, 0, 3.2))]
        tube(m, pts, [0.11, 0.095, 0.085, 0.075, 0.06, 0.035], "planks", sides=7, tex_w=9, colfn=lambda t, th, co: f(co, V((0, 0, 0))), cap1="flat", cap_mat="planks")
        bar(m, rng, [(0.0, 0, 2.35), (0.42, 0, 3.05)], 0.06, 0.06, Y, TIMBER, faces="tbs")
        lamp(m, rng, (0.56, 0, 2.62), 1.25, True, 0.22)
        turned(m, (0, 0, 2.05), [(0.09, -0.04), (0.105, 0), (0.09, 0.04)], RUST, n=8)
        for k in range(3):
            a = k * 2.1 + 0.4
            stone(m, rng, flat(a) * 0.2 + UP * 0.05, (0.17, 0.13, 0.14), RZ(a), None, 0.05)
        P.ribbon(m, rng, (0.02, -0.07, 1.7), 0.45, 0.07, "#6e4440")
        foot(m, rng, [flat(k) * 0.2 for k in range(6)], 5)
    elif v == 1:
        c = rockc(rng, STONE, 0.6)
        stone(m, rng, (0, 0, 0.08), (0.42, 0.42, 0.18), RZ(0.05), c, 0.05)
        z = 0.24
        for k, h in enumerate((0.42, 0.36, 0.44)):
            stone(m, rng, (rng.uniform(-0.02, 0.02), 0, z + h / 2), (0.24 - 0.015 * k, 0.24 - 0.015 * k, h / 2), RZ(rng.uniform(-0.06, 0.06)), c, 0.045)
            z += h
        relief(m, (0, -0.245, 0.62), X, UP, sign_sheaf(0.42), 0.035, c)
        stone(m, rng, (0, 0, z + 0.06), (0.32, 0.32, 0.07), ID, c, 0.03)
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            stone(m, rng, (x * 0.22, y * 0.22, z + 0.35), (0.055, 0.055, 0.25), ID, c, 0.02)
        for k, (x, h) in enumerate(((-0.08, 0.07), (0.06, 0.13), (0.02, 0.04))):
            wax(m, rng, (x, -0.05 + 0.08 * (k % 2), z + 0.12), h, 0.04, False)
        c4 = [V((x * 0.42, y * 0.42, z + 0.56)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for k in range(4):
            roof(m, rng, span(c4[k], c4[(k + 1) % 4], 3), [V((0.05, 0, z + 1.45))] * 4, 0.08, SLATE, None, 0.03, 0.025, True, 0.01, 0.24, 0.7)
        line(m, [(0.05, 0, z + 1.36), (0.06, 0, z + 1.62)], [0.05, 0.02], IRONC, 5)
        warp(m, 0, crooked(0.06, -0.02, 0, 0, 0, 0))
        ivy(m, rng, (0.25, 0, 0.7), X, 6, (0.35, 0.6), 0.16)
        ivy(m, rng, (0.1, -0.26, 0.3), -Y, 3, (0.3, 0.45), 0.16)
        foot(m, rng, box(0, 0, 0.8, 0.8), 6)
    else:
        bar(m, rng, [(0, 0, -0.3), (0.02, 0, 3.1)], (0.2, 0.15), (0.2, 0.15), Y, TIMBER, bow=0.05)
        bar(m, rng, [(-0.85, 0, 2.72), (0.85, 0, 2.85)], 0.12, 0.12, UP, TIMBER)
        for sx in (-1, 1):
            bar(m, rng, [(0, 0, 2.2), (sx * 0.5, 0, 2.72)], 0.08, 0.08, Y, TIMBER)
        lamp(m, rng, (-0.75, 0, 2.2), 1.15, True, 0.18)
        line(m, [(0.75, 0, 2.8), (0.75, 0, 2.6)], 0.01, IRONC, 3)
        wreath(m, rng, (0.75, 0, 2.36), 0.23, Y, 0.045, 14)
        P.ribbon(m, rng, (0.75, 0, 2.14), 0.5, 0.06, "#7c6c80")
        pentroof(m, rng, (0.02, 0, 3.08), 0.62, 0.62, 0.34, 0, SHINGLE, 0.2)
        stone(m, rng, (0.22, -0.1, 0.05), (0.18, 0.15, 0.16), RZ(0.5), None, 0.05)
        stone(m, rng, (-0.2, 0.14, 0.03), (0.15, 0.14, 0.13), RZ(0.2), None, 0.05)
        foot(m, rng, box(0, 0, 0.4, 0.4), 5)
    return fit(m)


def gen_sign(rng, v):
    """1: the inn's great sign on its own post. 2: the thorpe's name board; the number of its people struck out, and struck out again.
    3: the guilds' tree: key, shears and boot on one mast."""
    m = M()
    if v == 0:
        bar(m, rng, [(-0.7, 0, -0.3), (-0.66, 0, 3.7)], 0.2, 0.2, Y, TIMBER, bow=0.05)
        bar(m, rng, [(-0.95, 0, 3.4), (1.0, 0, 3.5)], 0.14, 0.16, UP, TIMBER)
        bar(m, rng, [(-0.66, 0, 2.7), (-0.1, 0, 3.42)], 0.11, 0.11, Y, TIMBER)
        pentroof(m, rng, (0.1, 0, 3.58), 2.0, 0.66, 0.32, 0, SHINGLE, 0.22)
        s = M()
        for k in range(4):
            bar(s, rng, [(-0.52, 0, -0.42 + k * 0.28), (0.52, 0, -0.42 + k * 0.28)], 0.275, 0.05, -Y, "#6a5c56")
        for sx in (-1, 1):
            bar(s, rng, [(sx * 0.54, 0, -0.62), (sx * 0.54, 0, 0.62)], 0.08, 0.08, -Y, TIMBER)
        for z in (-0.6, 0.6):
            bar(s, rng, [(-0.6, 0, z), (0.6, 0, z)], 0.08, 0.08, -Y, TIMBER)
        for o, r in ((-0.03, X), (0.03, -X)):
            relief(s, (0, o, -0.44), r, UP, sign_sheaf(0.82, 4), 0.055, C("#a49a76"), "detail")
        for sx in (-0.4, 0.4):
            line(s, [(sx, 0, 0.6), (sx, 0, 0.86)], 0.014, IRONC, 4)
        into(m, s, (0.25, 0, 2.58), rot(0.08, 0.05, 0))
        lamp(m, rng, (-0.62, -0.28, 2.35), 1.0, True, 0.05)
        line(m, [(-0.66, -0.08, 2.72), (-0.62, -0.28, 2.7)], 0.014, IRONC, 4)
        warp(m, 0, crooked(-0.03, 0, 0.0, 0, 0, 0))
        stone(m, rng, (-0.95, -0.05, 0.08), (0.2, 0.18, 0.2), RZ(0.3), None, 0.05)
        stone(m, rng, (-0.42, 0.08, 0.05), (0.18, 0.16, 0.17), RZ(0.1), None, 0.05)
        foot(m, rng, box(-0.7, 0, 0.5, 0.5), 7)
    elif v == 1:
        for x, h in ((-0.85, 1.9), (0.85, 2.0)):
            bar(m, rng, [(x, 0, -0.3), (x * 0.99, 0.02, h)], 0.16, 0.16, Y, TIMBER, bow=0.04)
        for k, w in enumerate((1.0, 1.04, 0.98)):
            bar(m, rng, [(-w, -0.1, 0.95 + k * 0.29), (w, -0.1, 0.96 + k * 0.29 + rng.uniform(-0.03, 0.03))], 0.28, 0.05, -Y, BOARD)
        pentroof(m, rng, (0, -0.02, 1.98), 2.35, 0.8, 0.4, 0, SHINGLE, 0.22)
        dk, pale_ = C("#2c2824"), C("#b0a68c")
        relief(m, (-0.72, -0.13, 1.2), X, UP, sign_sheaf(0.36), 0.035, pale_, "detail")
        x = -0.3  # letters of no alphabet: the name
        for g in range(6):
            a0, a1, r_ = rng.uniform(0, 6), rng.uniform(2.2, 5.2), rng.uniform(0.06, 0.09)
            st = [([(math.cos(a0 + a1 * i / 6) * r_, 0.12 + math.sin(a0 + a1 * i / 6) * r_ * 1.25) for i in range(7)], 1.0), ([(-0.07, 0.0 if g % 2 else 0.24), (0.07, 0.02 if g % 2 else 0.24)], 1.0)]
            relief(m, (x, -0.13, 1.33), X, UP, st, 0.026, dk, "detail", 0.15)
            x += 0.2
        x = -0.5
        for g, n in enumerate((4, 4, 2)):  # tallies, each group struck through
            relief(m, (x, -0.13, 0.9), X, UP, [([(k * 0.055, 0), (k * 0.055 + 0.01, 0.2)], 1) for k in range(n)] + [([(-0.07, 0.03), (n * 0.055 + 0.03, 0.17)], 1.5)], 0.022, C("#5c342e") if g else dk, "detail", 0.15)
            x += 0.42
        s = M()
        sheaf(s, rng, (0, 0, 0), 0.6, UP, n=8, tint="#84846c")
        into(m, s, (0.95, -0.22, 0.0), rot(0.12, -0.2, 0))
        foot(m, rng, box(0, 0, 2.0, 0.3), 9)
        warp(m, 0, crooked(0.02, -0.03, 0, 0, 0, 0))
    else:
        bar(m, rng, [(0, 0, -0.3), (0.05, 0, 4.0)], (0.2, 0.13), (0.2, 0.13), Y, TIMBER, bow=0.06)
        turned(m, (0.05, 0, 3.98), [(0.09, 0), (0.13, 0.06), (0.05, 0.16), (0.02, 0.42), (0, 0.44)], IRONC, n=7)
        ir = C("#6a6662")

        def key(s, o, r, u):
            relief(s, o, r, u, [([(math.cos(a) * 0.09, 0.14 + math.sin(a) * 0.09) for a in [k * TAU / 9 for k in range(10)]], 1.2), ([(0, 0.05), (0, -0.2)], 1.4), ([(0, -0.18), (0.09, -0.18)], 1.4), ([(0, -0.11), (0.07, -0.11)], 1.2)], 0.035, ir, "detail")

        def shears(s, o, r, u):
            for sg in (-1, 1):
                relief(s, o, r, u, [([(sg * 0.09, -0.2), (0, 0.0), (-sg * 0.05, 0.1)], 1.4), ([(-sg * 0.05 + math.cos(a) * 0.05 - sg * 0.02, 0.15 + math.sin(a) * 0.055) for a in [k * TAU / 7 for k in range(8)]], 1.0)], 0.035, ir, "detail")

        def boot(s, o, r, u):
            relief(s, o, r, u, [([(-0.04, 0.2), (-0.05, -0.06)], 3.6), ([(-0.07, -0.13), (0.14, -0.14)], 3.2), ([(-0.09, 0.2), (0.04, 0.2)], 1.4), ([(-0.1, -0.19), (0.18, -0.19)], 1.0)], 0.035, C("#5c4c40"), "detail")
        for z, a, fn, bd in ((3.45, -0.35, key, (0.5, 0.58)), (2.85, 2.6, shears, (0.52, 0.56)), (2.4, -0.2, boot, (0.58, 0.55))):
            bracket_sign(m, rng, (0.02 + flat(a).x * 0.08, flat(a).y * 0.08, z), flat(a), 0.95, bd, fn, tint=rng.choice((BOARD, "#74706a", "#7c6a60")))
        P.ribbon(m, rng, (0.04, 0, 3.85), 0.9, 0.12, "#6e4440")
        stone(m, rng, (0.2, 0.05, 0.05), (0.2, 0.17, 0.16), RZ(0.3), None, 0.05)
        stone(m, rng, (-0.2, 0.0, 0.03), (0.17, 0.19, 0.14), RZ(0.8), None, 0.05)
        foot(m, rng, box(0, 0, 0.4, 0.4), 6)
    return fit(m)


def paper(m, rng, x, z, y=-0.13, w=0.2, h=0.27, curl=0.05, draw=0, tint="#b8b09a"):
    """A sheet nailed by its head, its foot lifted by the wind. draw 1 = a face under a sack, 2 = writing."""
    a = rng.uniform(-0.12, 0.12)
    c = C(tint, rng.uniform(0.85, 1.0))
    P_ = lambda u, t: V((x + (u - 0.5) * w * math.cos(a) + t * h * math.sin(a), y - 0.004 - curl * t ** 2.2 - 0.02 * u * t, z - t * h * math.cos(a) + (u - 0.5) * w * math.sin(a)))  # noqa: E731
    for i in range(3):
        p = [P_(0, i / 3), P_(1, i / 3), P_(1, (i + 1) / 3), P_(0, (i + 1) / 3)]
        quad(m, p, "detail", [mulc(c, 1 - 0.12 * (k > 1)) for k in range(4)], -Y)
        quad(m, p, "detail", mulc(c, 0.5), Y)
    ink = C("#3a332c")

    def stroke(u0, t0, u1, t1, th=0.012):
        p0, p1 = P_(u0, t0) - Y * 0.004, P_(u1, t1) - Y * 0.004
        s_ = (p1 - p0).cross(Y).normalized() * th / 2
        quad(m, [p0 + s_, p1 + s_, p1 - s_, p0 - s_], "detail", ink, -Y)
    if draw == 1:
        q = [(0.5 + 0.26 * math.cos(k * TAU / 8), 0.42 + 0.24 * math.sin(k * TAU / 8)) for k in range(9)]
        for (a0, b0), (a1, b1) in zip(q, q[1:]):
            stroke(a0, b0, a1, b1)
        for u in (0.4, 0.6):
            stroke(u - 0.05, 0.36, u + 0.05, 0.44, 0.02)
        stroke(0.36, 0.7, 0.64, 0.68, 0.02)
        stroke(0.2, 0.88, 0.8, 0.88, 0.014)
    elif draw == 2:
        for k in range(5):
            stroke(0.15, 0.18 + k * 0.15, rng.uniform(0.6, 0.88), 0.18 + k * 0.15, 0.01)
    quad(m, [P_(0.5, 0.03) + V((dx, -0.008, dz)) for dx, dz in ((-0.008, -0.008), (0.008, -0.008), (0.008, 0.008), (-0.008, 0.008))], "detail", C(IRONC), -Y)


def gen_notice(rng, v):
    """The notice board: people looked for, drawn from memory, and every one of the drawings has the same sack for a face."""
    m = M()
    for x in (-0.95, 0.95):
        bar(m, rng, [(x, 0, -0.3), (x, 0, 2.15)], 0.16, 0.15, Y, TIMBER, bow=0.04)
    for k in range(7):
        bar(m, rng, [(-0.78 + k * 0.26, -0.08, 0.82 + rng.uniform(-0.05, 0.03)), (-0.78 + k * 0.26, -0.08, 1.92)], 0.255, 0.04, -Y, BOARD)
    for z in (0.92, 1.86):
        bar(m, rng, [(-1.05, 0.0, z), (1.05, 0.0, z)], 0.12, 0.08, -Y, TIMBER)
    pentroof(m, rng, (0, -0.06, 2.1), 2.5, 0.95, 0.48, 0, SHINGLE, 0.24)
    for x, z, w, h, d in ((-0.7, 1.8, 0.24, 0.32, 1), (-0.36, 1.76, 0.2, 0.27, 1), (-0.02, 1.8, 0.24, 0.31, 1), (0.32, 1.75, 0.22, 0.28, 1), (0.68, 1.79, 0.24, 0.33, 2), (-0.62, 1.36, 0.22, 0.28, 2), (-0.25, 1.38, 0.24, 0.31, 1), (0.2, 1.4, 0.3, 0.2, 2), (0.56, 1.35, 0.22, 0.3, 1), (-0.04, 1.1, 0.18, 0.2, 0)):
        paper(m, rng, x, z, -0.105, w, h, rng.uniform(0.02, 0.1), d)
    lamp(m, rng, (1.12, -0.2, 1.62), 0.95, True, 0.1)
    line(m, [(0.98, -0.02, 2.0), (1.12, -0.2, 1.97)], 0.014, IRONC, 4)
    wax(m, rng, (-0.35, -0.3, 0), 0.08, 0.035, False)
    wax(m, rng, (-0.2, -0.36, 0), 0.05, 0.04, False)
    puppet(m, rng, (0.35, -0.22, 0.12), 0.36, "#5c6468", 0.3)
    stone(m, rng, (0.36, -0.16, 0.04), (0.2, 0.14, 0.08), ID, None, 0.03)
    warp(m, 0, crooked(-0.02, 0.02, 0, 0, 0, 0))
    foot(m, rng, box(0, 0, 2.0, 0.25), 9)
    return fit(m)


def arch_ring(m, rng, c, r, a0, a1, n, depth, half, col, axis=Y, sq=1.0):
    """Arch stones in the XZ plane, `depth` half through along Y."""
    for k in range(n):
        a = a0 + (a1 - a0) * (k + 0.5) / n
        p = V(c) + V((math.cos(a) * r, 0, math.sin(a) * r * sq))
        stone(m, rng, p, (abs(a1 - a0) * r / n / 2 * 1.02, depth * rng.uniform(0.98, 1.04), half * rng.uniform(0.9, 1.1)), Matrix.Rotation(math.pi / 2 - a, 3, "Y"), col, 0.03)


def gen_bridge(rng, v):
    """1: a hump of fieldstone over the mill brook, its parapets lean. 2: a roofed timber bridge, dark as a throat. Both run along X, 8 m; the brook 3-4 m wide."""
    m = M()
    if v == 0:
        col = rockc(rng, STONE, 0.6, 0.5)
        L, W2, r = 4.2, 1.35, 1.75
        crown = lambda x: 0.12 + 1.75 * max(0.0, math.cos(min(1.0, abs(x) / L) * math.pi / 2)) ** 1.25  # noqa: E731
        for sg in (-1, 1):
            y = sg * W2
            s = M()
            low = lambda x: (-0.55 + math.sqrt(max(0, r * r - x * x)) * 1.12) if abs(x) < r else -0.6  # noqa: E731
            n = 22
            for i in range(n):  # the spandrel's skin
                a, b = -L + 2 * L * i / n, -L + 2 * L * (i + 1) / n
                p = [(a, 0, low(a)), (b, 0, low(b)), (b, 0, crown(b)), (a, 0, crown(a))]
                quad(s, p, "granite", [mulc(col(V(q), -Y), 0.6) for q in p], -Y, [(q[0] * 0.8, q[2] * 0.8) for q in p])
            z, j = -0.4, 0
            while z < 1.85:
                x = -L + 0.1 + 0.25 * (j % 2)
                while x < L - 0.2:
                    w = rng.uniform(0.4, 0.8)
                    c = x + w / 2
                    if z + 0.32 < crown(x) + 0.05 and z + 0.32 < crown(x + w) + 0.05 and min(math.hypot(q, (z + dz + 0.55) / 1.12) for q in (x, x + w, c) for dz in (0, 0.33)) > r + 0.28 and rng.random() < 0.8:
                        pillow(s, rng, x, x + w - 0.02, z, z + 0.32, 0, 0.06, col, rng.uniform(0.75, 1.05))
                    x += w
                z += 0.34
                j += 1
            into(m, s, (0, y, 0), ID if sg < 0 else Matrix.Rotation(math.pi, 3, "Z"))
            # parapet with a coping, two stones gone
            n = 13
            for i in range(n):
                x = -L + 0.3 + (2 * L - 0.6) * (i + 0.5) / n
                t = math.atan2(crown(x + 0.1) - crown(x - 0.1), 0.2)
                if sg < 0 and i in (8, 9):
                    continue
                R_ = Matrix.Rotation(-t, 3, "Y")
                stone(m, rng, V((x, sg * (W2 - 0.12) + rng.uniform(-0.03, 0.03), crown(x) + 0.22)), (L / n * 0.98, 0.17, 0.27), R_ @ rot(rng.uniform(-0.05, 0.05), 0, 0), col, 0.04)
                stone(m, rng, V((x, sg * (W2 - 0.1), crown(x) + 0.55)), (L / n * 0.97, 0.23, 0.08), R_ @ rot(rng.uniform(-0.07, 0.07), 0, rng.uniform(-0.04, 0.04)), col, 0.03)
        arch_ring(m, rng, (0, 0, -0.55), r + 0.12, 0.12, math.pi - 0.12, 15, W2 + 0.05, 0.17, col, sq=1.1)
        n = 20
        for i in range(n):  # paving, worn hollow in the middle
            a, b = -L + 2 * L * i / n, -L + 2 * L * (i + 1) / n
            for j in range(4):
                y0, y1 = -W2 + 0.2 + j * (2 * W2 - 0.4) / 4, -W2 + 0.2 + (j + 1) * (2 * W2 - 0.4) / 4
                k = rng.uniform(0.62, 0.95)
                h = rng.uniform(0, 0.035)
                f = lambda x, y: V((x, y, crown(x) + h - 0.05 * (1 - (y / W2) ** 2)))  # noqa: E731,B023
                q = [f(a + 0.015, y0 + 0.015), f(b - 0.01, y0 + 0.015), f(b - 0.01, y1 - 0.01), f(a + 0.015, y1 - 0.01)]
                quad(m, q, "granite", [mulc(col(p, UP), k) for p in q], UP, [(p.x * 0.7 + j * 0.3, p.y * 0.7 + i * 0.37) for p in q])
            q = [V((a, -W2 + 0.1, crown(a) - 0.06)), V((b, -W2 + 0.1, crown(b) - 0.06)), V((b, W2 - 0.1, crown(b) - 0.06)), V((a, W2 - 0.1, crown(a) - 0.06))]
            quad(m, q, "granite", C("#3a3a32"), UP)
        # a pillar at the crown with a niche and a candle for the crossing
        s = M()
        stone(s, rng, (0, 0, 0.45), (0.28, 0.24, 0.5), ID, col, 0.04)
        for x in (-0.21, 0.21):
            stone(s, rng, (x, 0, 1.2), (0.07, 0.2, 0.26), ID, col, 0.02)
        stone(s, rng, (0, 0.14, 1.2), (0.16, 0.06, 0.26), ID, col, 0.02)
        stone(s, rng, (0, 0, 1.52), (0.36, 0.3, 0.07), ID, col, 0.03)
        stone(s, rng, (0, 0, 1.68), (0.2, 0.2, 0.12), ID, col, 0.06)
        wax(s, rng, (0.03, -0.04, 0.95), 0.16, 0.04, True)
        wax(s, rng, (-0.07, 0.0, 0.95), 0.08, 0.035, False)
        into(m, s, (0, W2 + 0.02, 1.8), rot(-0.05, 0.05, 0))
        for x in (-2.6, 1.2, 2.9):
            ivy(m, rng, (x, -W2 - 0.05, crown(x) + 0.2), -Y, 5, (0.5, 0.9), 0.35)
        ivy(m, rng, (-1.6, W2 + 0.05, 1.3), Y, 6, (0.5, 0.9), 0.4)
        for sg in (-1, 1):
            foot(m, rng, box(sg * 3.4, 0, 1.2, 2 * W2), 7)
        pebbles(m, rng, (1.9, -2.0), 4, 0.5, (0.12, 0.26))
    else:
        hx, hy = 4.0, 1.25
        dz = lambda x: 0.75 + 0.22 * math.cos(x / hx * math.pi / 2) - 0.06 * math.sin(x * 1.3)  # noqa: E731
        for sg in (-1, 1):  # stone abutments
            for j in range(3):
                for k in range(3):
                    stone(m, rng, (sg * (3.35 + 0.05 * j), -0.95 + k * 0.95, -0.1 + j * 0.32), (0.42, 0.47, 0.165), RZ(rng.uniform(-0.03, 0.03)), None, 0.05)
            stone(m, rng, (sg * 4.25, 0, 0.36), (0.4, 1.15, 0.13), rot(0, sg * 0.1, 0), None, 0.05)
            stone(m, rng, (sg * 4.75, 0, 0.12), (0.4, 1.1, 0.13), rot(0, sg * 0.1, 0.03), None, 0.05)
        for y in (-hy, hy):
            bar(m, rng, [(x, y, dz(x) - 0.16) for x in (-3.9, -2, 0, 2, 3.9)], 0.22, 0.28, UP, TIMBER)
            bar(m, rng, [(x, y, dz(x) + 2.3) for x in (-4.1, -2, 0, 2, 4.1)], 0.18, 0.2, UP, TIMBER)
            bar(m, rng, [(x, y, dz(x) + 0.95) for x in (-3.9, -2, 0, 2, 3.9)], 0.1, 0.12, UP, OLDOAK)
        for x in (-3.8, -1.9, 0.0, 1.9, 3.8):
            for y in (-hy, hy):
                bar(m, rng, [(x, y, dz(x) - 0.2), (x, y, dz(x) + 2.3)], 0.18, 0.18, Y, TIMBER)
                if x < 3.5:
                    bar(m, rng, [(x + 0.1, y, dz(x) + 0.05), (x + 1.8, y, dz(x + 1.9) + 0.9)], 0.1, 0.1, Y, TIMBER, faces="tbs")
            bar(m, rng, [(x, -hy - 0.1, dz(x) + 2.42), (x, hy + 0.1, dz(x) + 2.42)], 0.16, 0.18, UP, TIMBER)
            for sg in (-1, 1):
                bar(m, rng, [(x, sg * hy, dz(x) + 1.75), (x, sg * (hy - 0.55), dz(x) + 2.35)], 0.1, 0.1, X, TIMBER, faces="tbs")
        n = 26
        for k in range(n):
            x = -3.95 + 7.9 * (k + 0.5) / n
            if k == 17:
                continue
            bar(m, rng, [(x, -hy - 0.12 - rng.uniform(0, 0.08), dz(x) + 0.02 + rng.uniform(-0.015, 0.015)), (x + rng.uniform(-0.03, 0.03), hy + 0.12 + rng.uniform(0, 0.08), dz(x) + 0.02)], 0.285, 0.055, UP, BOARD, faces="tbze")
        for k in range(12):  # boarded breast, some gone
            for y in (-hy - 0.08, hy + 0.08):
                if rng.random() < 0.8:
                    x = -3.6 + k * 0.655
                    bar(m, rng, [(x, y, dz(x)), (x + rng.uniform(-0.02, 0.02), y, dz(x) + 0.98 + rng.uniform(-0.08, 0.05))], 0.3, 0.03, Y, BOARD, faces="tbse")
        gone = lambda u, q: 0.55 < u < 0.7 and 0.15 < q < 0.75  # noqa: E731
        N = 14
        xs = [-4.55 + 9.1 * i / N for i in range(N + 1)]
        rg = [V((x, 0.0, dz(max(-4, min(4, x))) + 4.1 - 0.12 * math.sin((x + 4.5) * 0.35))) for x in xs]
        for sg in (-1, 1):
            ev = [V((x, sg * (hy + 0.55), dz(max(-4, min(4, x))) + 2.12 + rng.uniform(-0.02, 0.02))) for x in xs]
            Q = roof(m, rng, ev, rg, 0.08, SHINGLE, gone if sg < 0 else None, 0.06, 0.05, True, 0.04, 0.48, 0.7, fall=0.07)
            for i in (0, N):
                bar(m, rng, [Q(i, t, 0.0) - UP * 0.06 for t in (-0.02, 0.5, 1.0)], 0.06, 0.2, UP, TIMBER, faces="tbsz")
            if sg < 0:
                for i in (8, 9):
                    bar(m, rng, [Q(i, t, -0.1) for t in (0.0, 0.5, 1.0)], 0.09, 0.1, UP, TIMBER, faces="tbs")
        ridge_cap(m, rng, [p + UP * 0.02 for p in rg], SHINGLE)
        lamp(m, rng, (-3.85, 0, 2.55), 1.1, True, 0.3)
        for x in (3.8,):  # the gable end carries the plough
            relief(m, (3.93, 0.0, dz(3.8) + 2.75), Y, UP, sign_plough(0.8), 0.07, C("#6c665c"), "detail")
            bar(m, rng, [(x, 0, dz(x) + 2.5), (x, 0, dz(x) + 3.95)], 0.16, 0.14, X, TIMBER)
        for x, y in ((-3.6, -1.7), (3.5, -1.7), (3.7, 1.7), (-3.7, 1.7)):
            tuft(m, rng, (x, y, 0), 0.7, 4)
            tuft(m, rng, (x + 0.3, y, 0), 0.6, 2, "nettle", "nettle", 0.8, 0.1)
        ivy(m, rng, (2.6, -hy - 0.12, 1.4), -Y, 7, (0.5, 0.9), 0.4)
    return fit(m)


def gen_steps(rng, v):
    """Steps up a bank between leaning walls (1.9 m high, climbing towards +Y); on every other one a candle end."""
    m = M()
    col = rockc(rng, STONE, 0.6, 0.35)
    n, h, d = 9, 0.21, 0.36
    for k in range(n):
        y, z = -1.6 + k * d, h * (k + 1)
        x, k2 = -1.05, 0
        cuts = sorted(rng.sample([-0.6, -0.25, 0.1, 0.45, 0.7], 2))
        for a, b in zip([-1.05] + cuts, cuts + [1.05]):
            stone(m, rng, ((a + b) / 2 + 0.03 * math.sin(k * 1.7), y + d * 0.1, z - 0.13), ((b - a) / 2 - 0.004, d * 0.62, 0.13), rot(rng.uniform(-0.035, 0.03), rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)), col, 0.03)
    for sg in (-1, 1):
        for j in range(5):
            y0 = -1.75 + j * 0.72
            top = min(2.35, 0.62 + (y0 + 1.75) * 0.6)
            z = -0.1
            while z < top - 0.1:
                hh = rng.uniform(0.28, 0.4)
                stone(m, rng, (sg * 1.28 + rng.uniform(-0.03, 0.03), y0 + 0.36 + rng.uniform(-0.03, 0.03), z + hh / 2), (0.2, 0.37, hh / 2), RZ(rng.uniform(-0.05, 0.05)), col, 0.04)
                z += hh
            stone(m, rng, (sg * 1.28, y0 + 0.36, z + 0.06), (0.27, 0.39, 0.075), rot(rng.uniform(0, 0.16), 0, 0), col, 0.03)
        s = 0.62
        stone(m, rng, (sg * 1.3, -2.0, 0.4), (0.27, 0.27, s), RZ(0.05 * sg), col, 0.05)
        stone(m, rng, (sg * 1.3, -2.0, 1.08), (0.33, 0.33, 0.07), RZ(0.05 * sg), col, 0.03)
    turned(m, (1.3, -2.0, 1.14), [(0.1, 0), (0.09, 0.05), (0.22, 0.2), (0.24, 0.33), (0.17, 0.46), (0, 0.5)], rockc(rng, "#b0aca4", 0.6, 0), "granite", 10)
    lamp(m, rng, (-1.3, -2.0, 1.34), 1.1, True)
    for k in (1, 3, 5, 7):
        sg = -1 if k % 4 == 1 else 1
        for _ in range(2):
            wax(m, rng, (sg * rng.uniform(0.72, 0.95), -1.62 + k * d + rng.uniform(-0.05, 0.05), h * (k + 1)), rng.uniform(0.04, 0.12), 0.034, k in (3, 7))
    for k in range(7):
        y = rng.uniform(-1.4, 1.4)
        tuft(m, rng, (rng.choice((-1, 1)) * rng.uniform(0.85, 1.0), y, h * (round((y + 1.6) / d) + 1) - 0.04), 0.3, 2, "grass_short")
    quad(m, [(-1.3, 1.6, -0.1), (1.3, 1.6, -0.1), (1.3, 1.6, 1.85), (-1.3, 1.6, 1.85)], "granite", C("#4c463c"), Y)
    ivy(m, rng, (-1.5, 0.3, 1.4), -X, 7, (0.5, 0.9), 0.5)
    ivy(m, rng, (1.5, -0.6, 0.9), X, 7, (0.5, 0.8), 0.5)
    ivy(m, rng, (1.05, 0.9, 2.1), -X, 4, (0.4, 0.6), 0.3)
    foot(m, rng, box(0, -0.3, 2.9, 3.6), 12)
    return fit(m)


# ================================================================ figures of stone

def carved(m, rng, sdf, tris, at=(0, 0, 0), r=ID, k=1.0, vox=0.02, col=None, mat="granite", uv=1.6, sharp=50, hollows=0.7):
    """A figure cut as one field, made light. Hollows are dark: the rain leaves its dirt there."""
    pts, q = sdf.mesh(vox)
    ob = S.to_object("carved", pts, q, None)
    n = sum(len(f.vertices) - 2 for f in ob.data.polygons)
    mod = ob.modifiers.new("d", "DECIMATE")
    mod.ratio = min(1.0, tris / n)
    bm = bmesh.new()
    bm.from_mesh(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh())
    bpy.data.objects.remove(ob)
    bm.normal_update()
    np = S.np
    vs = np.array([v.co for v in bm.verts], np.float32)
    ns = np.array([v.normal for v in bm.verts], np.float32)
    occ = np.ones(len(vs), np.float32)
    for h in (0.03, 0.07, 0.14):
        occ -= np.clip(h - sdf.eval(vs + ns * h), 0, h) / h * 0.33
    keep = {tuple(round(c, 4) for c in (V(at) + r @ (v.co * k))): float(o) for v, o in zip(bm.verts, occ)}
    bmesh.ops.transform(bm, matrix=Matrix.Translation(V(at)) @ (r * k).to_4x4(), verts=bm.verts)
    bm.normal_update()
    col = col or rockc(rng, "#bcbab2", 0.35, 0.1)
    m.add_bm(bm, mat, box_uv(uv), lambda co, nn: mulc(col(co, nn), 1 - hollows * (1 - keep.get(tuple(round(c, 4) for c in co), 1.0))), sharp=math.radians(sharp))
    bm.free()


def robe(s, hem=0.4, h=1.3, folds=11, deep=0.018, waist=0.21, lean=0.0):
    """A long gown from the floor to the shoulders, in folds."""
    s.chain([(0, 0.02, 0.0), (0, 0.01, 0.3 * h), (0, lean * 0.5, 0.72 * h), (0, lean, h)], [hem, hem * 0.76, waist, 0.17], k=0.06)
    s.ell((0, lean + 0.01, h * 1.02), (0.25, 0.14, 0.13), k=0.08)
    s.disp(lambda p: S.np.sin(S.np.arctan2(p[..., 0], -p[..., 1]) * folds + S.np.sin(p[..., 2] * 3) * 0.6) * deep * S.smoothstep(h * 0.78, h * 0.3, p[..., 2]))


def gen_statue(rng, v):
    """The Reeve on the green, with the ledger and the plough of his office. The people have tied a sack over his head, and hung their tallies round his neck."""
    m = M()
    col = rockc(rng, STONE, 0.55)
    stone(m, rng, (0, 0, 0.06), (1.35, 1.35, 0.17), RZ(0.02), col, 0.05)
    stone(m, rng, (0.02, 0, 0.32), (1.05, 1.05, 0.13), RZ(-0.02), col, 0.05)
    stone(m, rng, (0, 0, 1.0), (0.72, 0.72, 0.58), ID, col, 0.04)
    stone(m, rng, (0, 0, 1.62), (0.86, 0.86, 0.09), RZ(0.01), col, 0.04)
    relief(m, (0, -0.73, 0.78), X, UP, sign_plough(0.9), 0.07, col)
    relief(m, (0.73, 0, 0.66), Y, UP, sign_sheaf(0.72), 0.06, col)
    relief(m, (-0.73, 0, 0.66), -Y, UP, sign_sheaf(0.72), 0.06, col)
    s = S.Sdf()
    robe(s, 0.36, 1.36, 10, 0.02, 0.22)
    s.chain([(0.2, 0.1, 1.45), (0.34, 0.14, 0.9), (0.4, 0.2, 0.05)], [0.1, 0.13, 0.12], k=0.08, sym=True)  # cloak
    s.cone((0.27, 0, 1.4), (0.34, -0.06, 1.08), 0.1, 0.085, k=0.05)  # right arm, ledger held to the chest
    s.cone((0.34, -0.06, 1.08), (0.12, -0.24, 1.12), 0.085, 0.065, k=0.04)
    s.box((0.03, -0.27, 1.17), (0.14, 0.04, 0.18), S.rot(-8, 0, 12), round=0.012, k=0.01)
    s.ell((0.13, -0.3, 1.1), (0.075, 0.045, 0.045), k=0.015)
    s.cone((-0.27, 0, 1.4), (-0.4, -0.05, 1.1), 0.1, 0.09, k=0.05)  # left arm on the plough's handle
    s.cone((-0.4, -0.05, 1.1), (-0.36, -0.32, 0.98), 0.09, 0.062, k=0.04)
    s.cone((-0.39, -0.16, 1.05), (-0.38, -0.14, 0.86), 0.07, 0.05, k=0.05)  # the wide sleeve
    s.ell((-0.36, -0.38, 0.97), (0.06, 0.07, 0.055), k=0.02)
    s.ell((0, 0.02, 1.36), (0.33, 0.2, 0.17), k=0.03)  # cape and belt
    s.ell((0, 0.0, 0.93), (0.235, 0.2, 0.035), k=0.015)
    s.cone((0, 0, 1.45), (0, -0.01, 1.62), 0.075, 0.07, k=0.04)
    s.disp(lambda p: (S.fbm(p, 9, 3, 4) - 0.5) * 0.022)
    carved(m, rng, s, 4200, (0, 0.05, 1.7), ID, 1.55, 0.02, rockc(rng, "#b8b6ae", 0.4, 0.0))
    pc = rockc(rng, "#b0aea6", 0.45, 0.0)
    pl = lambda x, y, z: V((x, y + 0.05 / 1.55, z)) * 1.55 + UP * 1.7  # noqa: E731
    for q, w in (([(-0.36, -0.42, 0.99), (-0.36, -0.36, 0.7), (-0.3, -0.3, 0.32), (-0.2, -0.36, 0.05)], 0.1), ([(-0.33, -0.31, 0.42), (0.0, -0.44, 0.26), (0.46, -0.42, 0.33)], 0.11), ([(-0.12, -0.36, 0.7), (-0.2, -0.33, 0.4), (-0.26, -0.33, 0.2)], 0.08)):
        bar(m, rng, [pl(*p) for p in q], w, w, X, col=pc, mat="granite")
    bar(m, rng, [pl(-0.34, -0.33, 0.03), pl(-0.05, -0.44, 0.05), pl(0.2, -0.46, 0.0)], (0.3, 0.04), (0.12, 0.05), Y, col=pc, mat="granite")
    # the sack: cloth of its own, tied at the neck
    c, sd = C("#9c8f78"), rng.uniform(0, 9)
    base = V((0, 0.03, 1.7 + 1.55 * 1.5))
    prof = [(0.27, -0.12), (0.22, -0.02), (0.135, 0.05), (0.2, 0.13), (0.27, 0.26), (0.275, 0.42), (0.22, 0.55), (0.12, 0.62), (0.0, 0.63)]
    turned(m, base, prof, lambda co, n: mulc(c, 0.62 + 0.32 * NO((math.atan2(co.y, co.x) * 2.4, co.z * 0.8, 0), 1.6, sd) + 0.3 * max(0, n.z)), "homespun", 18, V((0.05, -0.06, 1)).normalized(), 0.12, 4.0)
    for k in range(3):
        turned(m, base + UP * (0.03 + 0.03 * k), [(0.135, -0.02), (0.165, 0), (0.135, 0.02)], HEMP, "homespun", 12, V((0.05 * (k - 1), -0.06, 1)).normalized())
    line(m, [base + V((0.05, -0.15, 0.05)), base + V((0.1, -0.24, -0.12)), base + V((0.08, -0.27, -0.42))], 0.016, HEMP, 4)
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(m.verts, [f[0] for f in m.faces])
    for sx in (-1, 1):  # two charcoal crosses for eyes: somebody could not help it
        for a in (-0.7, 0.7):
            e = []
            for t in (-1, 1):
                hit = tree.ray_cast(base + V((sx * 0.105 + t * math.sin(a) * 0.055, -2, 0.33 + t * math.cos(a) * 0.055)), Y)[0]
                e.append(hit - Y * 0.008)
            w = V((math.cos(a), 0, -math.sin(a))) * 0.011
            quad(m, [e[0] - w, e[0] + w, e[1] + w, e[1] - w], "homespun", C("#141210"), -Y)
    for k in range(6):  # tally sticks on a string
        a = -0.75 + k * 0.3
        p = V((math.sin(a) * 0.34, -0.36 - 0.1 * math.cos(a), 3.72 - 0.22 * math.cos(a)))
        bar(m, rng, [p, p - UP * rng.uniform(0.2, 0.3) + X * rng.uniform(-0.03, 0.03)], 0.045, 0.025, -Y, BOARD)
    line(m, [(-0.36, -0.2, 3.95), (-0.3, -0.44, 3.72), (0, -0.48, 3.5), (0.3, -0.44, 3.72), (0.36, -0.2, 3.95)], 0.012, HEMP, 4)
    for x, y, h, l_ in ((-0.6, -0.9, 0.12, True), (-0.45, -0.98, 0.07, False), (0.7, -0.88, 0.1, True)):
        wax(m, rng, (x, y, 0.45), h, 0.04, l_)
    gourd(m, rng, (0.95, -1.15, 0.2), 0.2, P.PUMPKIN[2])
    ivy(m, rng, (0.4, 0.74, 1.2), Y, 8, (0.5, 0.9), 0.4)
    ivy(m, rng, (0.74, 0.4, 1.3), X, 5, (0.4, 0.8), 0.3)
    foot(m, rng, box(0, 0, 2.7, 2.7), 12)
    return fit(m)


# ================================================================ the kirk

def pointed(w, spring, n=5):
    """Points (x, z) of a pointed arch over a door or window w wide, from the left spring to the right; 0.74 w high."""
    c, r = 0.3 * w, 0.8 * w
    a1 = math.acos(-c / r)
    q = [(c + r * math.cos(math.pi + (a1 - math.pi) * k / n), spring + r * math.sin(math.pi + (a1 - math.pi) * k / n)) for k in range(n + 1)]
    return q + [(-x, z) for x, z in q[-2::-1]]


def gothic(s, rng, x, z, w, h, col, deep=0.35, kind="win", y=0.0, ring_=0.2, back=None, lit=False, sill=True, tint="#6c6054", n=5, trace=True):
    """A pointed opening h high in a stone wall (its rectangle must be left out of the wall): the corners walled up, the arch
    stones, the reveal and what stands in it. kind: win, door, dark, open (see through: `back` = where the wall's other side is)."""
    sp = z + h - 0.74 * w
    P_ = [(x + a, b) for a, b in pointed(w, sp, n)]
    mid = len(P_) // 2
    fc = lambda p, k=0.62: mulc(col(V(p), -Y), k)  # noqa: E731
    for yy, o in ((y, -Y),) + (((back, Y),) if back is not None else ()):
        for sg, half in ((-1, P_[:mid + 1]), (1, P_[mid:])):
            cr = (x + sg * w / 2, yy, z + h)
            for a, b in zip(half, half[1:]):
                p = [(a[0], yy, a[1]), (b[0], yy, b[1]), cr]
                quad(s, p, "granite", [fc(q) for q in p], o, [(q[0] * 0.7, q[2] * 0.7) for q in p])
    path_ = [(x - w / 2, z)] + P_ + [(x + w / 2, z)]
    d = deep if back is None else back - y
    for a, b in zip(path_, path_[1:] + path_[:1]) if kind != "open" else zip(path_, path_[1:]):
        o = V((x - (a[0] + b[0]) / 2, 0, (z + h * 0.4) - (a[1] + b[1]) / 2))
        p = [(a[0], y, a[1]), (b[0], y, b[1]), (b[0], y + d, b[1]), (a[0], y + d, a[1])]
        quad(s, p, "granite", [mulc(col(V(q), o.normalized()), k) for q, k in zip(p, (0.9, 0.9, 0.45, 0.45))], o, [(q[1] * 0.8, (q[0] + q[2]) * 0.8) for q in p])
    f = lambda p, n_: col(p, n_)  # noqa: E731
    for a, b in zip(P_, P_[1:]):  # arch stones
        a, b = V((a[0], y, a[1])), V((b[0], y, b[1]))
        t = (b - a).normalized()
        o = V((-t.z, 0, t.x))
        stone(s, rng, (a + b) / 2 + o * ring_ * 0.5 + Y * 0.02, ((b - a).length / 2 * 1.12, 0.1, ring_ / 2 * rng.uniform(0.95, 1.1)), Matrix((t, Y, o)).transposed(), f, 0, 0.008)
    for sg in (-1, 1):
        zz = z
        while zz < sp - 0.05:
            hh = min(rng.uniform(0.42, 0.7), sp - zz)
            stone(s, rng, (x + sg * (w / 2 + ring_ * 0.5), y + 0.02, zz + hh / 2), (ring_ / 2 * rng.uniform(0.95, 1.25), 0.1, hh / 2 - 0.008), ID, f, 0, 0.008)
            zz += hh
    if sill and kind != "door":
        stone(s, rng, (x, y - 0.04, z - 0.07), (w / 2 + ring_ * 1.1, 0.14, 0.08), ID, f, 0.02)
    if kind == "open":
        return
    c = V((x, y + deep, z + h * 0.42))
    if kind == "win":
        for a, b in zip(path_ + path_[:1], path_[1:] + path_[:1]):
            pa, pb = V((a[0], y + deep, a[1])), V((b[0], y + deep, b[1]))
            quad(s, [pa, pb, c], "plaster" if lit else "slates", [C("#4c3c2c")] * 2 + [C("#d8a860")] if lit else [C("#20282a")] * 2 + [C("#4c5a5c")], -Y, [(0.5, 0.8)] * 3)
        if lit:
            flame(s, c + V((0.0, -0.05, -0.25)), 0.2, 0.04)
        if trace:
            m0 = y + deep - 0.1
            for q in ([(x, m0, z), (x, m0, sp + 0.1)], [(x, m0, sp - 0.02), (x - w * 0.22, m0, sp + 0.3 * w), (x - w * 0.16, m0, sp + 0.52 * w)], [(x, m0, sp - 0.02), (x + w * 0.22, m0, sp + 0.3 * w), (x + w * 0.16, m0, sp + 0.52 * w)]):
                bar(s, rng, q, 0.07, 0.08, -Y, col=f, faces="ts", mat="granite")
    else:
        quad(s, [(x - w / 2, y + deep, z), (x + w / 2, y + deep, z), (x + w / 2, y + deep, z + h), (x - w / 2, y + deep, z + h)], "planks", PITCH, -Y)
        if kind == "door":
            nb = 6
            for k in range(nb):
                xa, xb = x - w / 2 + w * k / nb, x - w / 2 + w * (k + 1) / nb
                top = lambda q: next((a[1] + (b[1] - a[1]) * (q - a[0]) / max(1e-5, b[0] - a[0]) for a, b in zip(P_, P_[1:]) if a[0] - 1e-6 <= q <= b[0] + 1e-6), sp)  # noqa: E731
                cw = wood(rng, tint, 0.2)
                yd = y + deep - 0.06
                p = [(xa + 0.006, yd, z), (xb - 0.006, yd, z), (xb - 0.006, yd, top(xb)), (xa + 0.006, yd, top(xa))]
                st = rng.randrange(5) * 0.2
                quad(s, p, "planks", [cw(V(q), -Y) for q in p], -Y, [(st + 0.02, p[0][2] / 1.6), (st + 0.18, p[0][2] / 1.6), (st + 0.18, p[2][2] / 1.6), (st + 0.02, p[3][2] / 1.6)])
            for zz in (z + 0.35, sp - 0.1):
                bar(s, rng, [(x - w / 2 + 0.03, y + deep - 0.075, zz), (x + w * 0.3, y + deep - 0.075, zz)], (0.09, 0.03), 0.03, -Y, col=lambda co, nn: C(IRONC), faces="ts")
            line(s, [(x + w * 0.32 + 0.07 * math.cos(t), y + deep - 0.1, z + h * 0.42 + 0.07 * math.sin(t)) for t in [k * TAU / 7 for k in range(8)]], 0.014, IRONC, 4)


def side_of(a, b):
    """Frame of a wall from a to b (its outside to the right): (origin, rotation, length)."""
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    return a, RZ(math.atan2((b - a).y, (b - a).x)), (b - a).length


def kirkwall(m, rng, a, b, z0, top, goth=(), col=None, cover=0.4, course=0.58, wide=(0.7, 1.4), quoins=(True, True), extra=None):
    """An outer wall of the kirk; goth = [(x, z, w, h, options)]."""
    o, r, L = side_of(a, b)
    s = M()
    lc = lambda p, n: col(o + r @ V(p), r @ V(n))  # noqa: E731
    rubblework(s, rng, L, z0, top, [("none", g[0], g[1], g[2], g[3], {}) for g in goth], lc, cover, course, wide, 0.05, quoins)
    for g in goth:
        gothic(s, rng, *g[:4], lc, **(g[4] if len(g) > 4 else {}))
    if extra:
        extra(s, lc)
    into(m, s, o, r)


def buttress(m, rng, x, y, yaw, col, h=2.6, w=0.42, d=0.7, bev=0.04):
    r = RZ(yaw)
    p = V((x, y, 0))
    stone(m, rng, p + r @ V((0, -d * 0.5, h * 0.24)), (w / 2 + 0.05, d / 2 + 0.06, h * 0.27), r, col, bev)
    stone(m, rng, p + r @ V((0, -d * 0.38, h * 0.7)), (w / 2, d * 0.38, h * 0.22), r, col, bev)
    stone(m, rng, p + r @ V((0, -d * 0.3, h * 0.96)), (w / 2 + 0.03, d * 0.44, 0.07), r @ rot(0.55, 0, 0), col, 0, 0.01)
    stone(m, rng, p + r @ V((0, -d * 0.72, h * 0.54)), (w / 2 + 0.03, d * 0.32, 0.07), r @ rot(0.7, 0, 0), col, 0, 0.01)


def gen_church(rng, v):
    """The kirk of the Sheaf: a small stone nave and a tower whose spire has turned and bent, so that from every side of the fields it seems to
    look at you. One window is lit. On its point an iron sheaf."""
    m, col = M(), rockc(rng, STONE, 0.5, 0.45)
    # tower, front at y = -4.6
    B, H, cy = 1.7, 7.9, -2.9
    c4 = [(-B, cy - B), (B, cy - B), (B, cy + B), (-B, cy + B)]
    bel = (B, 5.95, 0.95, 1.5, {"kind": "dark", "deep": 0.3, "n": 3})
    for k in range(4):
        g = [bel]
        if k == 0:
            g += [(B, 0.05, 1.25, 2.55, {"kind": "door", "deep": 0.4, "ring_": 0.24}), (B, 3.55, 0.6, 1.35, {"n": 3, "trace": False})]
        elif k != 2:
            g += [(B, 3.4, 0.42, 1.1, {"kind": "dark", "n": 3, "trace": False})]
        kirkwall(m, rng, c4[k], c4[(k + 1) % 4], -0.3 if k != 2 else 4.0, lambda x: H, g, col, 0.1)
    for z, q in ((3.1, 0.1), (5.6, 0.1), (H, 0.2)):  # string courses
        for k in range(4):
            a, b = V((*c4[k], z)), V((*c4[(k + 1) % 4], z))
            d = (b - a).normalized()
            stone(m, rng, (a + b) / 2, ((b - a).length / 2 + q, 0.1 + q * 0.3, 0.09), Matrix((d, UP.cross(d), UP)).transposed(), col, 0, 0.01)
    for k in range(4):  # louvres
        r = RZ(k * math.pi / 2)
        for j in range(4):
            z = 6.05 + j * 0.28
            p = V((0, cy, 0)) + r @ V((0, -B + 0.12, 0))
            bar(m, rng, [p + r @ X * -0.42 + UP * z, p + r @ X * 0.42 + UP * (z + (0.05 if j == 2 and k == 0 else 0))], 0.2, 0.03, r @ V((0, -0.6, 0.8)), OLDOAK, faces="t")
    for sx, sy, a in ((-1, -1, -0.0), (1, -1, 0.0)):
        buttress(m, rng, sx * (B - 0.12), cy - B, 0, col, 3.2, 0.44, 0.75)
        buttress(m, rng, sx * B, cy - B + 0.3, sx * math.pi / 2, col, 3.2, 0.44, 0.75)
    # the spire: square eaves, eight sides, twisted
    n, hs = 8, 7.4
    k0 = len(m.verts)
    ph = -math.pi / 2 - math.pi / 8
    foot_ = [V((x * (B + 0.36), cy + y * (B + 0.36), H + 0.02)) for x, y in ((-0.42, -1), (0.42, -1), (1, -0.42), (1, 0.42), (0.42, 1), (-0.42, 1), (-1, 0.42), (-1, -0.42))]
    ap = V((0, cy, H + hs))
    foot2 = []
    for a, b in zip(foot_, foot_[1:] + foot_[:1]):
        foot2 += [a, (a + b) / 2]
    foot2.append(foot2[0])
    gone = lambda u, t: 0.3 < u < 0.38 and 0.36 < t < 0.5  # noqa: E731
    roof(m, rng, foot2, [ap] * 17, 0.12, SHINGLE, gone, 0.06, 0.05, True, 0.03, 0.7, 0.62, fall=0.05)
    for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):  # the corners' little brooches
        a = V((x * (B + 0.36), cy + y * (B + 0.36), H + 0.02))
        i = {(-1, -1): (0, 7), (1, -1): (2, 1), (1, 1): (4, 3), (-1, 1): (6, 5)}[(x, y)]
        t = V((x * 0.95, cy + y * 0.95, H + 1.75))
        for j in i:
            p = [a, foot_[j], t]
            quad(m, p, "slates", [mulc(C(SHINGLE), q) for q in (0.8, 0.7, 0.85)], V((x, y, 0.8)), [(q.x * 0.4 + q.y * 0.4, q.z * 0.4) for q in p])
    for k in range(4):  # lucarnes
        r = RZ(k * math.pi / 2)
        if k in (0, 1, 3):
            dormer(m, rng, V((0, cy, H + 1.15)) + r @ V((0, -1.72, 0)), k * math.pi / 2, 0.62, 0.55, 0.75, 0.75, ("hole", 0, H + 1.25, 0.3, 0.42, {}), SHINGLE)

    def bend(p):
        t = max(0.0, (p.z - H) / hs)
        a = 0.95 * t ** 1.1
        x, y = p.x, p.y - cy
        c, s = math.cos(a), math.sin(a)
        return (x * c - y * s + 0.95 * t ** 2.3 - 0.22 * math.sin(t * math.pi), cy + x * s + y * c + 0.35 * t ** 2, p.z)
    warp(m, k0, bend)
    tip = V(bend(ap))
    line(m, [tip - UP * 0.35, tip + UP * 0.2 + X * 0.03, tip + UP * 0.75 + X * 0.1], [0.09, 0.05, 0.03], IRONC, 6)
    ball(m, tip + UP * 0.2 + X * 0.03, 0.11, C(IRONC), sub=1)
    for o, sg in ((-0.02, 1), (0.02, -1)):
        relief(m, tip + V((0.1, o, 0.62)), X * sg, UP, sign_sheaf(0.85, 2), 0.06, C("#7c7468"), "detail")
    # nave
    W2, y0, y1, hw = 2.55, cy + B, 5.6, 3.3
    zr = 7.6
    top, rg = gabled(m, rng, -W2, W2, y0 + 0.35, y1, hw, zr, (0.35, 0.4), bell=0.07, sag=0.22, tint=SLATE, fall=0.05, n=7, skip=(None, None))
    gt = lambda x: top(x - W2) - 0.02  # noqa: E731
    win = lambda x, **k: (x, 1.15, 0.72, 1.75, {"n": 3, "trace": bool(k), **k})  # noqa: E731
    L = y1 - y0
    kirkwall(m, rng, (W2, y0), (W2, y1), -0.3, lambda x: hw + 0.1, [win(2.6), win(4.75), win(6.0) if 0 else (6.4, 1.15, 0.72, 1.75, {"n": 3, "lit": True})], col, 0.1)
    kirkwall(m, rng, (-W2, y1), (-W2, y0), -0.3, lambda x: hw + 0.1, [win(1.0, lit=True), win(3.1), win(5.0)], col, 0.1)
    kirkwall(m, rng, (-W2, y0), (W2, y0), -0.3, gt, [], col, 0.0, quoins=(True, True))
    kirkwall(m, rng, (W2, y1), (-W2, y1), -0.3, gt, [(W2, 4.2, 0.6, 1.0, {"kind": "dark", "n": 3})], col, 0.1)
    for y in (0.5, 2.55, 4.5):
        for sx in (-1, 1):
            if not (sx > 0 and y < 1):
                buttress(m, rng, sx * W2, y, sx * math.pi / 2, col, 2.5, 0.42, 0.62, 0)
    # apse
    ang = [-math.pi / 2 + math.pi * k / 5 + math.pi / 2 for k in range(6)]
    ap_ = [(1.85 * math.cos(a), y1 + 1.85 * math.sin(a)) for a in ang]
    for k in range(5):
        kirkwall(m, rng, ap_[k], ap_[k + 1], -0.3, lambda x: 2.75, [(0.57, 1.05, 0.5, 1.3, {"n": 2, "trace": False, "lit": k == 2})] if k in (1, 2, 3) else [], col, 0.08, quoins=(True, False))
    ev = [V((2.2 * math.cos(a), y1 + 2.2 * math.sin(a), 2.6)) for a in [math.pi * k / 7 for k in range(8)]]
    roof(m, rng, ev, [V((0, y1 - 0.05, 5.6))] * 8, 0.05, SLATE, None, 0.05, 0.05, False, 0.02)
    # porch on the south side, its door ajar
    s = M()
    t2, _ = gabled(s, rng, -0.85, 0.85, -1.5, 0.0, 1.95, 3.3, (0.22, 0.25), bell=0.05, sag=0.05, tint=SHINGLE, n=3)
    for sx in (-1, 1):
        stone(s, rng, (sx * 0.75, -0.75, 0.4), (0.13, 0.72, 0.45), ID, col, 0)
        for y in (-1.4, -0.75, -0.08):
            bar(s, rng, [(sx * 0.75, y, 0.8), (sx * 0.75, y, 2.05)], 0.14, 0.14, Y, TIMBER, faces="tbs")
        bar(s, rng, [(sx * 0.75, -1.4, 1.5), (sx * 0.3, -1.4, 2.1)], 0.1, 0.1, Y, TIMBER, faces="tbs")
    bar(s, rng, [(-0.9, -1.4, 2.05), (0.9, -1.4, 2.05)], 0.16, 0.16, Y, TIMBER)
    into(m, s, (W2, 0.75, 0), RZ(math.pi / 2))
    s = M()
    gothic(s, rng, 0, 0.0, 0.95, 1.95, col, 0.05, "door", -0.02, 0.16, n=3)
    into(m, s, (W2 + 0.05, 0.75, 0), RZ(math.pi / 2))
    doorstep(m, rng, 0, cy - B - 0.05, 1.9, 2, 0.13)
    sheaf(m, rng, (0, cy - B - 0.02, 3.42), 0.6, -UP, n=7)
    climb(m, rng, (-2.6, 3.4, 0), (-2.6, 3.8, 3.1), -X, 16, 0.6)
    climb(m, rng, (1.75, cy - 0.9, 0), (1.75, cy, 5.6), X, 18, 0.7)
    foot(m, rng, [(-2.6, y0), (2.6, y0), (2.6, y1), (0, y1 + 1.9), (-2.6, y1)], 14)
    foot(m, rng, c4, 8)
    warp(m, 0, crooked(0.012, 0.004, 0.0, 0, 0, 1.0))
    return fit(m)


def steps_top(rng, L, lo, hi, step=0.45, f=None):
    """A broken wall's top in steps of one stone: x -> height."""
    n, sd = max(1, round(L / step)), rng.uniform(0, 50)
    hs = []
    for i in range(n):
        x = (i + 0.5) / n
        q = f(x) if f else 0.5 + 0.9 * NO((x * L * 0.55, sd, 0))
        hs.append(lo + (hi - lo) * min(1, max(0, q)) + rng.uniform(-0.12, 0.12))
    return (lambda x: hs[min(n - 1, max(0, int(x / L * n)))]), hs


def ruinwall(m, rng, a, b, lo, hi, thick=0.6, goth=(), col=None, f=None, cover=0.45, ends=True, z0=-0.3, coping=False):
    """A broken wall with both its faces, its core and the loose stones on top. Its outside to the right of a -> b."""
    o, r, L = side_of(a, b)
    col = col or rockc(rng, STONE, 0.55)
    top, hs = steps_top(rng, L, lo, hi, 0.45, f)
    n = len(hs)
    lc = lambda p, nn: col(o + r @ V(p), r @ V(nn))  # noqa: E731
    s = M()
    ops = [("none", g[0], g[1], g[2], g[3], {}) for g in goth]
    rubblework(s, rng, L, z0, top, ops, lc, cover, 0.42, (0.45, 1.0), 0.05, (ends, ends))
    for g in goth:
        gothic(s, rng, *g[:4], lc, kind="open", back=thick, **(g[4] if len(g) > 4 else {}))
    q = M()
    rubblework(q, rng, L, z0, lambda x: top(L - x), [("none", L - g[0], *g[1:4], {}) for g in goth], lambda p, nn: lc(V((L - p[0], thick - p[1], p[2])), -Y), cover * 0.7, 0.42, (0.45, 1.0), 0.05, (ends, ends))
    into(s, q, (L, thick, 0), RZ(math.pi))
    for i, h in enumerate(hs):
        x0, x1 = L * i / n, L * (i + 1) / n
        c = (x0 + x1) / 2
        if any(abs(c - g[0]) < g[2] / 2 and g[1] < h - 0.1 < g[1] + g[3] - 0.25 for g in goth):
            continue
        prev, nxt = hs[i - 1] if i else z0, hs[i + 1] if i < n - 1 else z0
        for j in range(2):  # two loose stones across the wall
            y = thick * (0.27 + 0.46 * j)
            stone(s, rng, (c + rng.uniform(-0.03, 0.03), y, h - 0.1 + rng.uniform(-0.05, 0.05)), ((x1 - x0) / 2 * 1.02, thick * 0.26, 0.17), rot(rng.uniform(-0.08, 0.08), rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1)), lc, 0.045)
        for sg, nb, x in ((-1, prev, x0), (1, nxt, x1)):  # the core where the next stretch is lower
            if h - nb > 0.12:
                p = [(x, 0, nb), (x, thick, nb), (x, thick, h), (x, 0, h)]
                quad(s, p, "granite", [mulc(lc(k_, X * sg), 0.6) for k_ in p], X * sg, [(k_[1] * 0.8, k_[2] * 0.8) for k_ in p])
                zz = nb
                while zz < h - 0.2:
                    stone(s, rng, (x + sg * 0.0, thick * rng.uniform(0.35, 0.65), zz + 0.17), (rng.uniform(0.06, 0.14), thick * 0.42, 0.16), RZ(rng.uniform(-0.1, 0.1)), lc, 0.04)
                    zz += 0.36
    into(m, s, o, r)
    return lambda x: o + r @ V((x, thick / 2, top(x) + 0.05))


def tumble(m, rng, n, at, spread, s=(0.14, 0.34), col=None):
    for _ in range(n):
        k = rng.uniform(*s)
        stone(m, rng, V((at[0] + rng.gauss(0, spread[0] * 0.55), at[1] + rng.gauss(0, spread[1] * 0.55), k * 0.35)), (k * rng.uniform(0.9, 1.3), k * 0.8, k * 0.6), rot(rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(0, 3.1)), col, 0.045)


def bell(m, rng, at, h=0.9, r=ID, tint="#3e3a2e", clapper=True, crack=False):
    s = M()
    c, sd = C(tint), rng.uniform(0, 9)
    f = lambda co, n: mulc(mixc(c, C("#5c6c60"), 0.5 * smooth01(NO(co, 3, sd) * 2)), 0.75 + 0.35 * max(0, n.z) + (0.25 if 0.27 < co.z / h < 0.33 or 0.72 < co.z / h < 0.76 else 0))  # noqa: E731
    turned(s, (0, 0, 0), [(0.5 * h, 0.0), (0.53 * h, 0.04 * h), (0.43 * h, 0.17 * h), (0.375 * h, 0.3 * h), (0.33 * h, 0.6 * h), (0.27 * h, 0.8 * h), (0.14 * h, 0.92 * h), (0, 0.95 * h)], f, "metal_rust", 18)
    turned(s, (0, 0, 0), [(0, 0.8 * h), (0.24 * h, 0.76 * h), (0.31 * h, 0.4 * h), (0.45 * h, 0.02 * h), (0.5 * h, 0.0)], lambda co, n: C("#181614"), "metal_rust", 18)
    if clapper:
        line(s, [(0, 0, 0.75 * h), (0.05, 0, 0.1 * h), (0.055, 0, -0.03 * h)], [0.02, 0.03, 0.08 * h], IRONC, 6, "metal_rust")
    line(s, [V((math.cos(a) * 0.13, 0, 0.93 + math.sin(a) * 0.13)) * h for a in [math.pi * k / 5 for k in range(6)]], 0.035 * h, tint, 5, "metal_rust")
    for sg in (-1, 1):  # the sheaf cast on its shoulder
        relief(s, (0, -sg * 0.352 * h, 0.4 * h), X * sg, V((0, sg * 0.18, 1)), sign_sheaf(0.26 * h, 2), 0.022 * h, mulc(c, 1.5), "metal_rust")
    if crack:
        for a, b in zip([(0.02, 0.0), (0.05, 0.12), (0.0, 0.22), (0.04, 0.36)], [(0.05, 0.12), (0.0, 0.22), (0.04, 0.36), (0.02, 0.5)]):
            f_ = lambda q: V((math.sin(0.6 + q[0]) * 1, -math.cos(0.6 + q[0]), 0)) * h * (0.53 - 0.36 * min(1, q[1] / 0.5) ** 0.6 + 0.02) + UP * q[1] * h  # noqa: E731
            pa, pb = f_(a), f_(b)
            w = V((0.012, 0.008, 0))
            quad(s, [pa - w, pa + w, pb + w, pb - w], "metal_rust", C("#0c0b0a"), V((0.6, -0.8, 0)))
    into(m, s, at, r)


def gen_kirkruin(rng, v):
    """1: an older kirk nobody rebuilt: its west gable with the great window, the stubs of the nave, a tree's shade of rubble where the altar was.
    2: a tower that has laid its spire down beside it, whole, like a sleeper."""
    m, col = M(), rockc(rng, STONE, 0.6, 0.45)
    if v == 0:
        g = lambda x: 1 - abs(x - 0.47) * 1.75 + (0.1 if x < 0.5 else -0.05)  # noqa: E731
        ruinwall(m, rng, (-2.9, -2.6), (2.9, -2.6), 1.0, 6.6, 0.65, [(2.9, 0.0, 1.15, 2.3, {"ring_": 0.22}), (2.9, 3.0, 1.3, 2.3, {"ring_": 0.2, "n": 6})], col, g, 0.4)
        ruinwall(m, rng, (2.9, -1.95), (2.9, 3.4), 0.7, 2.9, 0.6, [(1.7, 1.0, 0.7, 1.5, {"n": 3})], col, lambda x: 0.95 - 1.1 * x + 0.35 * math.sin(x * 14) if x < 0.62 else 0.0, ends=False)
        ruinwall(m, rng, (-2.9, 3.4), (-2.9, -1.95), 0.5, 2.7, 0.6, [], col, lambda x: 0.12 + 0.95 * x ** 2.5 + 0.1 * math.sin(x * 20), ends=False)
        m0 = V((0, -2.3, 0))
        for q in ([(0, 3.05), (0, 4.35)], [(0, 4.3), (-0.3, 4.75), (-0.2, 5.0)]):  # what is left of the tracery
            bar(m, rng, [m0 + V((x, 0, z)) for x, z in q], 0.12, 0.14, -Y, col=col, faces="tbs", mat="granite")
        buttress(m, rng, -2.6, -2.6, 0, col, 2.8, 0.5, 0.8)
        buttress(m, rng, 2.6, -2.6, 0, col, 2.0, 0.5, 0.8)
        for k in range(6):
            stone(m, rng, (rng.uniform(-0.2, 0.2), -1.3 + k * 0.8, 0.0), (0.55, 0.37, 0.06), RZ(rng.uniform(-0.1, 0.1)), col, 0.03)
        stone(m, rng, (0, 3.6, 0.42), (0.75, 0.4, 0.42), RZ(0.06), col, 0.05)
        stone(m, rng, (0.35, 3.35, 0.72), (0.6, 0.5, 0.08), rot(0.1, 0.42, 0.1), col, 0.03)
        wax(m, rng, (-0.4, 3.5, 0.84), 0.13, 0.045, True)
        wax(m, rng, (-0.22, 3.62, 0.84), 0.07, 0.04, False)
        bar(m, rng, [(-2.6, 0.2, 2.3), (1.9, 1.0, 0.05)], 0.2, 0.22, UP, TIMBER)
        bar(m, rng, [(2.5, -1.2, 2.7), (-0.9, 0.4, 0.08)], 0.16, 0.18, UP, TIMBER)
        tumble(m, rng, 12, (1.9, 2.2), (1.1, 1.6), col=col)
        tumble(m, rng, 8, (-2.2, 2.0), (0.9, 1.4), col=col)
        tumble(m, rng, 6, (2.2, -3.5), (1.2, 0.5), col=col)
        climb(m, rng, (-1.9, -2.7, 0), (-1.5, -2.7, 3.6), -Y, 18, 0.7)
        climb(m, rng, (2.95, 0.6, 0), (2.95, 0.2, 2.2), X, 10, 0.6)
        foot(m, rng, box(0, 0.4, 5.8, 6.2), 16, (0.35, 0.75))
        for _ in range(9):
            tuft(m, rng, (rng.uniform(-2, 2), rng.uniform(-1.5, 3), 0), 0.55, 2)
    else:
        B = 1.75
        cs = [(-B, -B), (B, -B), (B, B), (-B, B)]
        fs = [lambda x: 0.8 + 0.2 * math.sin(x * 9), lambda x: 0.72 - 0.6 * x + 0.1 * math.sin(x * 15), lambda x: 0.15 + 0.5 * x, lambda x: 0.68 + 0.3 * x]
        ruinwall(m, rng, cs[0], cs[1], 0.9, 4.9, 0.5, [(B, 0.0, 1.05, 2.2, {"ring_": 0.22}), (B, 2.9, 0.5, 1.2, {"n": 3})], col, fs[0], 0.4)
        for k in (1, 2, 3):
            a, b = V((*cs[k], 0)), V((*cs[(k + 1) % 4], 0))
            d = (b - a).normalized()
            a, b = a + d * 0.5, b - d * (0.5 if k == 3 else 0)
            ruinwall(m, rng, (a.x, a.y), (b.x, b.y), 0.9, 4.9, 0.5, [], col, fs[k], 0.34, ends=False)
        # the spire on its side: made upright, then laid towards +X
        s, n, hs = M(), 8, 5.6
        ev = [flat(k * TAU / 8 + 0.39) * 1.75 for k in range(9)]
        gone = lambda u, t: (0.05 < u < 0.4 and t < 0.32) or (0.1 < u < 0.25 and t < 0.55)  # noqa: E731
        roof(s, rng, ev, [UP * hs] * 9, 0.03, SHINGLE, gone, 0.07, 0.05, True, 0.05, 0.48, 0.75, fall=0.12)
        for k in range(8):
            bar(s, rng, [flat(k * TAU / 8 + 0.39) * 1.66, UP * hs * 0.97], 0.1, 0.1, flat(k * TAU / 8 + 0.39), TIMBER, faces="tbs")
        for z in (0.05, 1.5):
            q = 1.62 * (1 - z / hs)
            for k in range(8):
                bar(s, rng, [flat(k * TAU / 8 + 0.39) * q + UP * z, flat((k + 1) * TAU / 8 + 0.39) * q + UP * z], 0.12, 0.1, UP, TIMBER, faces="tbs")
        line(s, [UP * (hs - 0.2), UP * (hs + 0.4), UP * (hs + 0.75) + X * 0.2], [0.09, 0.05, 0.03], IRONC, 5)
        for sg in (-1, 1):
            relief(s, UP * (hs + 0.55) + X * 0.1 + Y * 0.02 * -sg, X * sg, UP, sign_sheaf(0.7, 2), 0.06, C("#7c7468"), "detail")
        r = rot(0, math.pi / 2 + 0.2, 0)
        r = RZ(-0.28) @ r
        into(m, s, V((2.75, -0.35, 1.42)), r)
        bell(m, rng, (0.5, -3.1, 0.36), 0.95, rot(-1.2, 0.1, 0.5), crack=True)
        tumble(m, rng, 14, (2.3, 1.2), (0.8, 1.0), col=col)
        tumble(m, rng, 8, (0.0, 0.3), (0.8, 0.8), col=col)
        tumble(m, rng, 7, (-1.9, -2.4), (1.0, 0.5), col=col)
        climb(m, rng, (-1.8, 0.9, 0), (-1.85, 0.2, 3.6), -X, 18, 0.7)
        for _ in range(9):
            ivy(m, rng, (rng.uniform(3.4, 6), rng.uniform(-1.6, 0.0), rng.uniform(0.6, 1.4)), -Y + UP, 1, (0.6, 1.0))
        foot(m, rng, box(0, 0, 3.6, 3.6), 9, (0.35, 0.75))
        foot(m, rng, [(2.6, -1.9), (7.6, -2.6), (7.6, -1.4), (3.2, 1.2)], 14, (0.35, 0.7))
    return fit(m)


def gen_kirkwall(rng, v):
    """The kirkyard's wall, 4 m along X. 1: whole, under a coping of slates set on edge. 2: a low wall with an iron rail, a stone head-high pier.
    3: broken by a yew root; a grave stone has been built into it."""
    m, col = M(), rockc(rng, STONE, 0.6, 0.5)
    if v == 0:
        s = M()
        h = lambda x: 1.35 + 0.05 * math.sin(x * 1.7)  # noqa: E731
        for y, r in ((-0.24, 0), (0.24, 1)):
            s = M()
            rubblework(s, rng, 4, -0.2, h, [], rockc(rng, STONE, 0.5), 0.85, 0.27, (0.3, 0.65), 0.06, (False, False))
            into(m, s, (-2 if not r else 2, y, 0), RZ(math.pi * r))
        quad(m, [(2, -0.24, -0.2), (2, 0.24, -0.2), (2, 0.24, 1.35), (2, -0.24, 1.35)], "granite", mulc(C(STONE), 0.5), X)
        quad(m, [(-2, -0.24, -0.2), (-2, 0.24, -0.2), (-2, 0.24, 1.35), (-2, -0.24, 1.35)], "granite", mulc(C(STONE), 0.5), -X)
        for sg in (-1, 1):
            roof(m, rng, span((-2, sg * 0.4, 1.3), (2, sg * 0.4, 1.3), 9, 0, None, rng, 0.025), span((-2, 0, 1.62), (2, 0, 1.62), 9, 0, None, rng, 0.02), 0.0, SLATE, None, 0.05, 0.035, True, 0.02, 0.24, 0.8, fall=0.1)
        ridge_cap(m, rng, [(-2, 0, 1.62), (2, 0, 1.62)], SLATE, 0.13, 0.08, 0.5)
        ivy(m, rng, (0.8, -0.3, 1.2), -Y, 9, (0.4, 0.8), 0.5)
        ivy(m, rng, (-0.8, 0.3, 1.1), Y, 7, (0.4, 0.8), 0.5)
    elif v == 1:
        for y, r in ((-0.22, 0), (0.22, 1)):
            s = M()
            rubblework(s, rng, 3.4, -0.2, lambda x: 0.72, [], rockc(rng, STONE, 0.5), 0.85, 0.27, (0.3, 0.65), 0.06, (False, False))
            into(m, s, (-1.4 if not r else 2, y, 0), RZ(math.pi * r))
        for k in range(5):
            stone(m, rng, (-1.06 + k * 0.68, rng.uniform(-0.02, 0.02), 0.77), (0.335, 0.32, 0.075), rot(rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), rng.uniform(-0.02, 0.02)), col, 0.03)
        railing(m, rng, (-1.35, 0, 0.84), (1.95, 0, 0.84), 0.85, 0.19, gaps=(9, 10), bent=(8, 11, 4))
        z = -0.1
        for k, h in enumerate((0.45, 0.4, 0.42, 0.38, 0.3)):
            stone(m, rng, (-1.7 + rng.uniform(-0.015, 0.015), 0, z + h / 2), (0.33, 0.33, h / 2), RZ(rng.uniform(-0.03, 0.03)), col, 0.045)
            z += h
        stone(m, rng, (-1.7, 0, z + 0.06), (0.42, 0.42, 0.08), RZ(0.03), col, 0.03)
        stone(m, rng, (-1.7, 0, z + 0.2), (0.3, 0.3, 0.09), RZ(0.03), col, 0.05)
        s = M()  # a stone sheaf upon it
        sheafstone(s, rng, 0.62, col)
        into(m, s, (-1.7, 0, z + 0.27))
        relief(m, (-1.7, -0.335, 1.0), X, UP, sign_plough(0.42), 0.035, col)
        ivy(m, rng, (-1.4, -0.36, 0.9), -Y, 6, (0.35, 0.7), 0.3)
    else:
        ruinwall(m, rng, (-2, -0.25), (2, -0.25), 0.3, 1.45, 0.5, [], rockc(rng, STONE, 0.55), lambda x: 1.0 - 1.15 * math.exp(-((x - 0.55) / 0.16) ** 2) + 0.05 * math.sin(x * 30), 0.8, False)
        headstone(m, rng, 0.5, 0.85, 0.12, "round", (-1.05, -0.33, 0.12), rot(-0.04, 0.05, 0), col, "sheaf")
        tumble(m, rng, 9, (0.35, -0.75), (0.6, 0.4), (0.1, 0.22), col)
        tumble(m, rng, 5, (0.3, 0.7), (0.5, 0.3), (0.1, 0.22), col)
        f = bark_col(rng, "#7c6c60", moss=0.5, height=3)
        for q, a in (([(0.55, 1.1, -0.1), (0.4, 0.6, 0.3), (0.2, 0.1, 0.5), (0.35, -0.45, 0.25), (0.75, -0.95, -0.08)], 0.13), ([(0.55, 1.1, -0.1), (0.7, 0.5, 0.25), (0.6, 0.0, 0.42), (0.0, -0.4, 0.2), (-0.35, -0.9, -0.08)], 0.09), ([(0.3, 0.8, -0.1), (0.0, 0.3, 0.52), (-0.1, -0.2, 0.55), (-0.2, -0.45, 0.1)], 0.05)):
            tube(m, [V(p) for p in q], taper(len(q), a, a * 0.45), "planks", sides=7, tex_w=9, colfn=f)
        ivy(m, rng, (1.4, -0.3, 1.2), -Y, 8, (0.4, 0.8), 0.4)
    foot(m, rng, box(0, 0, 4.0, 0.5), 13)
    return fit(m)


def sheafstone(s, rng, h, col, n=9):
    """A sheaf cut in stone, standing on 0: a fluted waist, a rope, and ears that hang over like a crown."""
    prof = [(0.25, 0), (0.22, 0.12), (0.115, 0.44), (0.14, 0.54), (0.2, 0.72), (0.12, 0.84), (0, 0.88)]
    k0 = len(s.verts)
    turned(s, (0, 0, 0), [(a * h, b * h) for a, b in prof], lambda co, nn: mulc(col(co, nn), 0.55 + 0.55 * (math.sin(math.atan2(co.y, co.x) * 7) > -0.2)), "granite", 14)
    for i in range(k0, len(s.verts)):
        p = s.verts[i]
        k = 1 + 0.1 * math.sin(math.atan2(p.y, p.x) * 7)
        s.verts[i] = V((p.x * k, p.y * k, p.z))
    turned(s, (0, 0, 0.45 * h), [(0.13 * h, -0.045 * h), (0.17 * h, 0), (0.13 * h, 0.045 * h)], col, "granite", 10)
    n = 9 if h > 0.5 else 7
    for k in range(n + 3):
        a = k * TAU / n if k < n else (k - n) * TAU / 3 + 0.4
        o, q = flat(a), 1.0 if k < n else 0.45
        pts = [UP * 0.6 * h + o * 0.1 * h * q, UP * (0.88 if q == 1 else 1.0) * h + o * 0.25 * h * q, UP * (0.84 if q == 1 else 1.0) * h + o * 0.4 * h * q, UP * (0.68 if q == 1 else 0.9) * h + o * 0.47 * h * q]
        line(s, pts, [0.04 * h, 0.05 * h, 0.065 * h, 0.012 * h], col(V((k, h, 1)), V((0, 0, 0.3))), 5 if h > 0.5 else 3, "granite")


def railing(m, rng, a, b, h, gap=0.17, gaps=(), bent=(), posts=False, tint=IRONC):
    """Iron railing: two rails, bars with leaf-shaped points."""
    a, b, c = V(a), V(b), C(tint)
    L = (b - a).length
    n = round(L / gap)
    d = (b - a).normalized()
    s = V((-d.y, d.x, 0))
    f = lambda co, nn: mulc(mixc(c, C("#5c3c2c"), 0.55 * smooth01(NO(co, 3.1) * 2)), 0.75 + 0.35 * max(0, nn[2]))  # noqa: E731
    for z in (0.12, h - 0.2):
        bar(m, rng, [a + UP * z, a.lerp(b, 0.5) + UP * (z - 0.015), b + UP * z], 0.035, 0.02, UP, col=f, mat="metal_rust", faces="tbs")
    for k in range(n + 1):
        if k in gaps:
            continue
        p = a + d * L * k / n
        big = k % 5 == 0
        hh = h * (1.06 if big else 0.97)
        e = d * rng.uniform(-0.12, 0.12) + s * rng.uniform(-0.2, 0.2) if k in bent else V()
        r = 0.013 if not big else 0.018
        tube(m, [p, p + UP * h * 0.55 + e * 0.3, p + UP * hh + e], [r] * 3, "metal_rust", sides=4, colfn=lambda t, th, co: f(co, UP * 0.3))
        q = p + UP * hh + e
        w = 0.035 if not big else 0.045
        for o in (s, -s):
            quad(m, [q - UP * 0.02, q + d * w + UP * 0.05, q + UP * 0.15 + e * 0.2, q - d * w + UP * 0.05], "metal_rust", mulc(c, 1.1), o)


OUTLINES = {
    "round": lambda w, h: [(-w / 2, 0), (w / 2, 0)] + [(math.cos(a) * w / 2, h - w / 2 + math.sin(a) * w / 2) for a in [math.pi * k / 8 for k in range(9)]],
    "shoulder": lambda w, h: [(-w / 2, 0), (w / 2, 0), (w / 2, h - w * 0.36), (w * 0.36, h - w * 0.32)] + [(math.cos(a) * w * 0.32, h - w * 0.32 + math.sin(a) * w * 0.32) for a in [math.pi * k / 6 for k in range(7)]] + [(-w * 0.36, h - w * 0.32), (-w / 2, h - w * 0.36)],
    "gable": lambda w, h: [(-w / 2, 0), (w / 2, 0), (w / 2, h * 0.72), (0, h), (-w / 2, h * 0.72)],
    "pointed": lambda w, h: [(-w / 2, 0), (w / 2, 0)] + [(x, z) for x, z in pointed(w, h - 0.74 * w, 5)[::-1]],
    "waist": lambda w, h: [(-w * 0.36, 0), (w * 0.36, 0), (w * 0.3, h * 0.35), (w * 0.44, h * 0.62)] + [(math.cos(a) * w * 0.5, h - w * 0.42 + math.sin(a) * w * 0.42) for a in [0.0 + math.pi * k / 7 for k in range(8)]] + [(-w * 0.44, h * 0.62), (-w * 0.3, h * 0.35)],
    "broken": lambda w, h: [(-w / 2, 0), (w / 2, 0), (w / 2, h * 0.52), (w * 0.22, h * 0.66), (w * 0.1, h * 0.6), (-w * 0.2, h * 0.86), (-w / 2, h * 0.92)],
}


def headstone(m, rng, w, h, t, shape, at=(0, 0, 0), r=ID, col=None, mark=None, lines=0, border=True, sink=0.3, wear=0.012):
    """A slab with the outline `shape`, its front to -Y. mark: sheaf, plough, sickle, candle; lines = rows of worn writing."""
    col = col or rockc(rng, STONE, 0.55, 0.4)
    s = M()
    o = [(x, z) for x, z in OUTLINES[shape](w, h)]
    o = [p for k, p in enumerate(o) if math.hypot(p[0] - o[k - 1][0], p[1] - o[k - 1][1]) > 1e-3]
    o = [(x, z - (sink if z == 0 else 0)) for x, z in o]
    bm = bmesh.new()
    fr = bm.faces.new([bm.verts.new((x, -t / 2, z)) for x, z in o])
    e = bmesh.ops.extrude_face_region(bm, geom=[fr])
    bmesh.ops.translate(bm, vec=(0, t, 0), verts=[q for q in e["geom"] if isinstance(q, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=[k for k in bm.edges if abs(k.verts[0].co.y - k.verts[1].co.y) < 1e-5], offset=min(0.028, t * 0.25), segments=1, affect="EDGES")
    sd = rng.uniform(0, 50)
    for q in bm.verts:
        q.co += V((NO(q.co, 3, sd), NO(q.co, 3, sd + 9) * 0.6, NO(q.co, 3, sd + 20) * (q.co.z > 0.1))) * wear
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.normal_update()
    R4 = lambda p, n: col(V(at) + r @ V(p), r @ V(n))  # noqa: E731
    u = (rng.random(), rng.random())
    s.add_bm(bm, "granite", lambda f, l: (box_uv(0.9)(f, l)[0] + u[0], box_uv(0.9)(f, l)[1] + u[1]), R4, sharp=math.radians(40))
    bm.free()
    y = -t / 2 - 0.002
    f = lambda co, n: R4(co, n)  # noqa: E731
    k = w * 0.62
    zc = h - w * 0.2
    if mark == "sheaf":
        relief(s, (0, y, zc - k * 0.95), X, UP, sign_sheaf(k * 0.85, 2), 0.045 * k / 0.35, f)
    elif mark == "plough":
        relief(s, (0, y, zc - k * 0.6), X, UP, sign_plough(k), 0.045 * k / 0.35, f)
    elif mark == "sickle":
        relief(s, (0, y, zc - k * 0.45), X, UP, [([(math.cos(a) * k * 0.4, math.sin(a) * k * 0.42) for a in [-0.7 + 0.45 * i for i in range(9)]], 1.3), ([(math.cos(-0.7) * k * 0.4, math.sin(-0.7) * k * 0.42), (k * 0.2, -k * 0.55)], 1.7)], 0.045 * k / 0.35, f)
    elif mark == "candle":
        relief(s, (0, y, zc - k * 0.8), X, UP, [([(0, 0), (0, k * 0.5)], 3.0), ([(-k * 0.25, 0), (k * 0.25, 0)], 1.6), ([(0, k * 0.55), (k * 0.06, k * 0.72), (0, k * 0.9)], 1.3)], 0.045 * k / 0.35, f)
    dk = lambda co, n: mulc(R4(co, n), 0.35)  # noqa: E731
    for j in range(lines):
        z = h * 0.42 - j * h * 0.1
        x = -w * 0.33
        while x < w * 0.3:
            ln = rng.uniform(0.04, 0.12) * w / 0.6
            quad(s, [(x, y, z), (x + ln, y, z), (x + ln, y, z + 0.022), (x, y, z + 0.022)], "granite", [dk(V((x, y, z)), -Y)] * 4, -Y)
            x += ln + 0.03
    into(m, s, at, r)


def gen_lychgate(rng, v):
    """The roofed gate where the dead are set down before the last walk; the coffin stone in its middle is worn hollow. One leaf of the gate has swung open."""
    m, col = M(), rockc(rng, STONE, 0.6)
    hx, hy = 1.55, 0.85
    for sx in (-1, 1):
        for j, h in enumerate((0.32, 0.3)):
            for k in range(3):
                stone(m, rng, (sx * hx, -0.7 + k * 0.7, 0.1 + j * 0.31), (0.27, 0.35, 0.16), RZ(rng.uniform(-0.03, 0.03)), col, 0.045)
        bar(m, rng, [(sx * hx, -1.05, 0.62), (sx * hx, 1.05, 0.62)], 0.34, 0.12, UP, TIMBER)
        for y in (-hy, hy):
            bar(m, rng, [(sx * hx, y, 0.6), (sx * (hx - 0.02), y, 2.4)], 0.2, 0.2, Y, TIMBER, bow=0.03)
            bar(m, rng, [(sx * hx, y, 1.65), (sx * (hx - 0.28), y, 2.1), (sx * (hx - 0.75), y, 2.35)], 0.13, 0.14, Y, TIMBER)
            bar(m, rng, [(sx * hx, y, 1.7), (sx * hx, y * 0.3, 2.3)], 0.11, 0.11, X, TIMBER)
        bar(m, rng, [(sx * hx, -1.25, 2.42), (sx * hx, 1.25, 2.42)], 0.18, 0.18, UP, TIMBER)
        bench_(m, rng, (sx * (hx - 0.3), -0.7, 0), (sx * (hx - 0.3), 0.7, 0), 0.42, 0.26)
    for y in (-hy, hy):
        bar(m, rng, [(-2.0, y, 2.5), (0, y, 2.47), (2.0, y, 2.5)], 0.18, 0.2, UP, TIMBER)
    for sx in (-1, 0, 1):
        bar(m, rng, [(sx * hx, -hy - 0.1, 2.58), (sx * hx, hy + 0.1, 2.58)], 0.14, 0.14, UP, TIMBER)
        bar(m, rng, [(sx * hx, 0, 2.6), (sx * hx, 0, 4.05)], 0.13, 0.13, X, TIMBER)
    s = M()  # roof with its ridge along X, half-hipped by two gablets
    top, rg = gabled(s, rng, -1.35, 1.35, -1.9, 1.9, 2.5, 4.35, (0.32, 0.38), bell=0.13, sag=0.14, tint=SHINGLE, moss=0.75, fall=0.08, skip=(None, None))
    into(m, s, (0, 0, 0), RZ(math.pi / 2))
    for sx in (-1, 1):  # boarded gables with the sign
        for k in range(7):
            y = -0.96 + k * 0.32
            zt = top(-y) - 0.05
            if zt > 2.62:
                bar(m, rng, [(sx * 1.86, y, 2.52), (sx * 1.86, y, zt)], 0.31, 0.04, X * sx, BOARD)
        relief(m, (sx * 1.89, 0, 2.75), Y * sx, UP, sign_sheaf(0.75, 2), 0.06, C("#8c8468"), "detail")
    stone(m, rng, (0, 0, 0.18), (0.36, 0.95, 0.2), ID, col, 0.05)
    stone(m, rng, (0, 0, 0.44), (0.44, 1.1, 0.08), rot(0, 0.02, 0.02), col, 0.03)
    sheaf(m, rng, (0.05, -0.4, 0.58), 0.6, V((0.06, 1, 0.05)), n=8)
    wax(m, rng, (0.2, -0.8, 0.52), 0.1, 0.04, True)
    wax(m, rng, (-0.22, 0.75, 0.52), 0.06, 0.04, False)
    for sx, a in ((-1, 0.12), (1, 1.15)):
        q = M()
        for z in (0.35, 1.05):
            bar(q, rng, [(0, 0, z), (1.36, 0, z)], 0.11, 0.05, UP, OLDOAK)
        bar(q, rng, [(0, 0, 0.35), (1.32, 0, 1.05)], 0.09, 0.04, Y, OLDOAK, faces="tbs")
        for k in range(8):
            if not (sx > 0 and k == 5):
                bar(q, rng, [(0.07 + k * 0.175, -0.035, 0.18), (0.07 + k * 0.175, -0.035, 1.22 + 0.16 * math.sin(math.pi * k / 7))], 0.1, 0.03, Y, BOARD)
        r = RZ(-a) if sx < 0 else RZ(math.pi + a)
        into(m, q, (sx * (hx - 0.12), -hy, 0), r)
    lamp(m, rng, (0, -0.6, 2.05), 1.0, True, 0.14)
    warp(m, 0, crooked(0.018, -0.015, 0.03, 1, 0, 0.7))
    foot(m, rng, box(-1.6, 0, 0.6, 2.2), 7)
    foot(m, rng, box(1.6, 0, 0.6, 2.2), 7)
    ivy(m, rng, (1.85, -0.6, 0.9), X, 7, (0.4, 0.8), 0.4)
    return fit(m)


def gen_kirkbell(rng, v):
    """The harvest bell in its cage beside the kirk, since the tower no longer bears it. The rope is new."""
    m, col = M(), rockc(rng, STONE, 0.6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            stone(m, rng, (sx * 1.05, sy * 0.85, 0.08), (0.28, 0.28, 0.17), RZ(0.1 * sx), col, 0.05)
            bar(m, rng, [(sx * 1.05, sy * 0.85, 0.2), (sx * 0.72, sy * 0.6, 2.75)], 0.2, 0.2, Y, TIMBER, bow=0.03)
        bar(m, rng, [(sx * 1.0, -0.8, 0.5), (sx * 0.75, 0.62, 2.5)], 0.12, 0.12, X, TIMBER)
        bar(m, rng, [(sx * 1.02, -0.82, 0.55), (sx * 1.02, 0.82, 0.55)], 0.15, 0.15, UP, TIMBER)
        bar(m, rng, [(sx * 0.74, -0.8, 2.72), (sx * 0.74, 0.8, 2.72)], 0.17, 0.17, UP, TIMBER)
    for y in (-0.82, 0.82):
        bar(m, rng, [(-1.02, y, 0.55), (1.02, y, 0.55)], 0.15, 0.15, UP, TIMBER)
    for y in (-0.6, 0.6):
        bar(m, rng, [(-0.95, y, 2.82), (0.95, y, 2.82)], 0.16, 0.16, UP, TIMBER)
    bar(m, rng, [(-0.85, 0, 2.55), (0.85, 0, 2.55)], 0.24, 0.28, UP, OLDOAK)
    for x in (-0.25, 0.25):
        bar(m, rng, [(x, -0.14, 2.2), (x, -0.14, 2.72)], 0.05, 0.02, Y, col=lambda co, n: C(IRONC), mat="metal_rust")
    bell(m, rng, (0, 0, 1.25), 1.15, rot(0.0, 0.1, 0))
    bar(m, rng, [(0.8, 0, 2.6), (1.35, 0, 2.95)], 0.08, 0.1, Y, OLDOAK)
    line(m, [(1.32, 0, 2.93), (1.36, 0, 1.6), (1.33, 0, 0.75), (1.38, 0.05, 0.4)], [0.018, 0.018, 0.018, 0.018], "#b0a68c", 5)
    turned(m, (1.35, 0, 1.0), [(0.02, 0), (0.045, 0.06), (0.045, 0.3), (0.02, 0.36)], "#7c4c44", n=8)
    c4 = [V((x * 1.35, y * 1.2, 2.72)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    k0 = len(m.verts)
    ap = V((0, 0, 4.7))
    for k in range(4):
        roof(m, rng, span(c4[k], c4[(k + 1) % 4], 5, 0.04, None, rng, 0.02), [ap] * 6, 0.12, SHINGLE, None, 0.05, 0.04, True, 0.02, 0.34, 0.7, fall=0.06)
        ridge_cap(m, rng, [c4[k].lerp(ap, t) + UP * (0.04 - 0.12 * 1.98 * math.sin(math.pi * t)) for t in [i / 5 for i in range(6)]], SHINGLE, 0.1, 0.07, 0.34)
    line(m, [ap - UP * 0.2, ap + UP * 0.35], [0.07, 0.025], IRONC, 5)
    warp(m, k0, lambda p: (p.x - 0.3 * max(0, (p.z - 2.7) / 2) ** 2, p.y, p.z))
    warp(m, 0, crooked(-0.02, 0.01, 0.02, 2, 0, 0.3))
    foot(m, rng, box(0, 0, 2.2, 1.8), 12)
    ivy(m, rng, (-1.1, -0.5, 0.8), -X, 6, (0.4, 0.8), 0.3)
    return fit(m)


def gen_altar(rng, v):
    """The altar: a threshing stone on two carved cheeks, a cloth, the first ploughshare of the Vale standing over it, candles nobody admits to lighting."""
    m, col = M(), rockc(rng, "#c4c0b8", 0.3, 0.3)
    stone(m, rng, (0, 0, 0.05), (1.75, 1.05, 0.12), ID, col, 0.04)
    stone(m, rng, (0, 0.05, 0.24), (1.45, 0.8, 0.1), RZ(0.01), col, 0.04)
    for sx in (-1, 1):
        stone(m, rng, (sx * 0.82, 0.1, 0.72), (0.17, 0.42, 0.42), ID, col, 0.04)
        relief(m, (sx * 0.82, -0.325, 0.42), X, UP, sign_sheaf(0.55, 2), 0.045, col)
    stone(m, rng, (0, 0.2, 0.72), (0.7, 0.28, 0.4), ID, col, 0.03)
    relief(m, (0, -0.085, 0.5), X, UP, sign_plough(0.85), 0.06, col)
    stone(m, rng, (0, 0.08, 1.2), (1.2, 0.55, 0.09), ID, col, 0.035)
    g = [[V((-0.42 + 0.84 * i / 6, y + (-0.02 * math.sin(i * 1.7) if h < 1.25 else 0), h - (0.05 * abs(math.sin(i * 2.1)) if h < 0.9 else 0))) for i in range(7)] for y, h in ((0.62, 1.305), (0.1, 1.305), (-0.48, 1.31), (-0.52, 1.2), (-0.53, 1.0), (-0.52, 0.82))]
    drape(m, rng, g, "#a49c90", lambda c: V((0, -1, 1)))
    for i in range(6):  # a border of dull red
        quad(m, [g[4][i] - Y * 0.008, g[4][i + 1] - Y * 0.008, g[5][i + 1] - Y * 0.008, g[5][i] - Y * 0.008], "homespun", C("#6e4440"), -Y)
    # the share on its stand
    ir = lambda co, n: mulc(C("#6c6864"), 0.7 + 0.35 * NO(co, 3) + 0.2 * max(0, n[2]))  # noqa: E731
    stone(m, rng, (0, 0.42, 1.36), (0.24, 0.14, 0.07), ID, col, 0.02)
    k0 = len(m.verts)
    for sg in (-1, 1):
        pts = [(0, 0.0), (0.13, 0.16), (0.17, 0.42), (0.1, 0.72), (0, 0.98)]
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            for o in (-1, 1):
                quad(m, [(0, o * 0.045, z0), (sg * x0, 0, z0), (sg * x1, 0, z1), (0, o * 0.045, z1)], "metal_rust", [ir(V((x0, 0, z0)), UP)] * 2 + [ir(V((x1, 0, z1)), UP)] * 2, V((sg * 0.4, o, 0)))
    warp(m, k0, lambda p: (p.x, p.y + 0.42, p.z + 1.42))
    wreath(m, rng, (0, 0.36, 1.9), 0.3, Y, 0.035, 14)
    for x, h, l_ in ((-0.98, 0.34, True), (-0.8, 0.2, True), (-1.08, 0.12, False), (0.95, 0.28, True), (0.78, 0.13, False), (1.08, 0.18, True)):
        wax(m, rng, (x, 0.1 + 0.25 * math.sin(x * 9), 1.29), h, 0.042, l_)
    for x, y, z, l_ in ((-1.5, -0.6, 0.17, False), (-1.35, -0.75, 0.17, True), (1.45, -0.7, 0.17, True)):
        wax(m, rng, (x, y, z), rng.uniform(0.06, 0.16), 0.045, l_)
    turned(m, (0.35, -0.2, 1.31), [(0, 0), (0.09, 0.0), (0.13, 0.05), (0.11, 0.055), (0.07, 0.015), (0, 0.012)], "#6c6458", n=10)
    sheaf(m, rng, (-0.62, -0.38, 1.36), 0.55, V((1, 0.12, 0.05)), n=8)
    gourd(m, rng, (1.0, -0.55, 0.33), 0.17, P.PUMPKIN[2])
    for k in range(5):
        loaf(m, rng, (-0.9 + 0.13 * k, -0.6 + 0.05 * math.sin(k * 3), 0.33), 0.06, "#6c5c48")
    foot(m, rng, box(0, 0, 3.5, 2.1), 6, (0.2, 0.4))
    return fit(m)


def gen_pew(rng, v):
    """1: a long pew with sheaf-headed ends, a psalter and a child's mitten left on it. 2: one that has been pulled apart for firewood, a kneeler, candle stumps."""
    m = M()
    L = 2.3

    def end(s, x, tilt=ID, at=(0, 0, 0)):
        q = M()
        for y, w in ((-0.08, 0.2), (0.12, 0.2), (0.3, 0.18)):
            h = [0.62, 0.86, 1.05][[-0.08, 0.12, 0.3].index(y)]
            bar(q, rng, [(0, y, 0), (0, y, h)], w - 0.005, 0.07, X, OLDOAK)
        bar(q, rng, [(0, -0.2, 0.62), (0, 0.05, 0.7), (0, 0.2, 0.92), (0, 0.38, 1.08)], 0.1, 0.05, UP, OLDOAK)
        bar(q, rng, [(0, 0.33, 1.05), (0, 0.33, 1.14)], 0.09, 0.09, Y, OLDOAK)
        turned(q, (0, 0.33, 1.12), [(0.05, 0), (0.028, 0.06), (0.05, 0.13), (0.075, 0.19), (0.04, 0.235), (0, 0.24)], lambda co, n: mulc(C(OLDOAK), 0.7 + 0.4 * (math.sin(math.atan2(co.y - 0.33, co.x) * 6) > 0)), "planks", 12)
        relief(q, (0.037 * x, 0.1, 0.2), Y * x, UP, sign_sheaf(0.42, 2), 0.035, C("#a4988a"), "planks")
        into(s, q, at, tilt)
    if v == 0:
        end(m, -1, at=(-L / 2, 0, 0))
        end(m, 1, at=(L / 2, 0, 0))
        bar(m, rng, [(-L / 2, 0.0, 0.45), (0, 0, 0.44), (L / 2, 0.0, 0.45)], 0.38, 0.05, UP, OLDOAK)
        for k, z in enumerate((0.6, 0.77, 0.94)):
            bar(m, rng, [(-L / 2, 0.24 + 0.04 * k, z), (L / 2, 0.24 + 0.04 * k, z)], 0.165, 0.035, -Y, OLDOAK)
        bar(m, rng, [(-L / 2, 0.32, 1.04), (L / 2, 0.32, 1.04)], 0.1, 0.05, UP, OLDOAK)
        for x in (-0.4, 0.4):
            bar(m, rng, [(x, 0.05, 0), (x, 0.05, 0.43)], 0.3, 0.05, X, OLDOAK, faces="tbs")
        s = M()
        stone(s, rng, (0, 0, 0.03), (0.09, 0.12, 0.028), ID, lambda co, n: C("#5c4840") if abs(n[2]) > 0.5 else C("#a89c80"), 0.006, 0, "detail")
        into(m, s, (0.45, -0.02, 0.475), RZ(0.3))
        turned(m, (-0.5, -0.05, 0.475), [(0, 0), (0.035, 0.0), (0.045, 0.02), (0.02, 0.045), (0, 0.045)], "#6e4a48", n=7, axis=V((0.2, 0.9, 0.3)).normalized())
        wax(m, rng, (0.95, 0.0, 0.475), 0.06, 0.035, False)
    else:
        end(m, -1, at=(-0.9, 0.1, 0))
        end(m, 1, rot(-1.5, 0.05, 0.5), (0.75, -0.55, 0.05))
        bar(m, rng, [(-0.9, 0.1, 0.45), (0.45, 0.05, 0.08)], 0.38, 0.05, UP, OLDOAK)
        for k, z in enumerate((0.6, 0.94)):
            bar(m, rng, [(-0.9, 0.34 + 0.04 * k, z), (0.2 + 0.4 * k, 0.4, 0.05 + 0.03 * k)], 0.16, 0.035, -Y, OLDOAK)
        for a, b in (((0.1, -0.75, 0.03), (1.2, -0.45, 0.04)), ((0.5, 0.65, 0.03), (1.4, 0.25, 0.05)), ((0.9, 0.1, 0.1), (1.35, 0.7, 0.04))):
            bar(m, rng, [a, b], 0.15, 0.035, UP, OLDOAK)
        bench_(m, rng, (-0.85, -0.6, 0), (0.05, -0.68, 0), 0.2, 0.24)
        bar(m, rng, [(-0.82, -0.6, 0.25), (0.02, -0.675, 0.24)], 0.22, 0.06, UP, col=lambda co, n: mulc(C("#6e5458"), 0.8 + 0.3 * NO(co, 5)), mat="homespun")
        for x, y in ((-0.3, -0.62), (-0.2, -0.68)):
            wax(m, rng, (x, y, 0.27), rng.uniform(0.04, 0.09), 0.035, x < -0.25)
        for x, y in ((1.3, 0.5), (0.7, -0.75), (-0.5, 0.4)):
            tuft(m, rng, (x, y, 0), 0.25, 2, "grass_short")
    return fit(m)


def gen_font(rng, v):
    """The font where the newborn were touched with water and barley. The water is black and quite still; its oak lid hangs from a crane."""
    m, col = M(), rockc(rng, "#c4c0b8", 0.4, 0.3)
    n = 8
    sh = lambda co, nn: mulc(col(co, nn), 0.95)  # noqa: E731
    stone(m, rng, (0, 0, 0.05), (0.85, 0.85, 0.12), RZ(0.0), col, 0.05)
    turned(m, (0, 0, 0.15), [(0.68, 0), (0.68, 0.14), (0.62, 0.17), (0, 0.17)], sh, "granite", n)
    turned(m, (0, 0, 0.3), [(0.42, 0), (0.42, 0.06), (0.27, 0.14), (0.25, 0.45), (0.34, 0.55), (0.56, 0.66), (0.6, 0.72), (0.6, 0.98), (0.64, 1.0), (0.64, 1.06), (0.47, 1.06), (0.44, 0.98), (0.3, 0.92)], sh, "granite", n)
    turned(m, (0, 0, 1.27), [(0.46, 0), (0, 0.0)], lambda co, nn: C("#10181a"), "gloss_water", n)
    for k in range(n):
        a = (k + 0.5) * TAU / n
        o = flat(a)
        relief(m, o * 0.6 * math.cos(math.pi / 8) + UP * 1.02, UP.cross(o), UP, sign_sheaf(0.23, 2) if k % 2 else sign_plough(0.32), 0.026, col)
    for k in range(4):
        a = k * TAU / 4 + 0.3
        card(m, flat(a) * 0.17 + UP * 1.285, flat(a + 1), UP, 0.2, 0.2, "barley", mulc(leafc("barley_pale", rng), 0.7), normal=UP, segs=1, face=UP)
    # crane and lid
    bar(m, rng, [(0.95, 0.35, -0.1), (0.95, 0.35, 2.7)], 0.13, 0.13, Y, TIMBER)
    bar(m, rng, [(1.05, 0.39, 2.6), (-0.3, -0.12, 2.65)], 0.1, 0.12, UP, TIMBER)
    bar(m, rng, [(0.95, 0.35, 2.0), (0.4, 0.14, 2.55)], 0.08, 0.08, Y, TIMBER)
    line(m, [(0, 0, 2.62), (0, 0, 2.3)], 0.012, IRONC, 4)
    s = M()
    lid = wood(rng, OLDOAK, 0.1)
    turned(s, (0, 0, 0), [(0, 0), (0.6, 0), (0.62, 0.05), (0.5, 0.1), (0.2, 0.42), (0.1, 0.48), (0.12, 0.55), (0, 0.62)], lambda co, nn: mulc(lid(co + UP * 1.6, nn), 0.8 + 0.25 * (math.sin(math.atan2(co.y, co.x) * 8) > 0)), "planks", 16)
    into(m, s, (0, 0, 1.7), rot(0.05, 0.12, 0))
    wax(m, rng, (0.52, -0.22, 1.36), 0.1, 0.035, True)
    foot(m, rng, box(0, 0, 1.7, 1.7), 5, (0.2, 0.4))
    return fit(m)


# ================================================================ the kirkyard

def gen_gravestone(rng, v):
    """Six stones: a round one with the sheaf, a gabled one split in two, a waisted slate, a little one for a child with a candle, a shouldered double stone, a stump."""
    m = M()
    if v == 0:
        headstone(m, rng, 0.72, 1.15, 0.17, "round", (0, 0, 0), rot(-0.09, 0.05, 0.03), None, "sheaf", 3)
        stone(m, rng, (0, -0.55, 0.02), (0.36, 0.1, 0.09), RZ(0.05), None, 0.03)
        wax(m, rng, (-0.12, -0.3, 0), 0.08, 0.035, False)
    elif v == 1:
        c = rockc(rng, "#aeb0a8", 0.6)
        headstone(m, rng, 0.8, 1.0, 0.2, "broken", (0, 0, 0), rot(0.05, -0.05, 0), c, None, 2)
        headstone(m, rng, 0.6, 0.5, 0.18, "gable", (0.2, -0.95, 0.1), rot(-1.42, 0.0, 0.5), c, "plough", 0, sink=0.02)
        pebbles(m, rng, (0.1, -0.3), 3, 0.3, (0.05, 0.09), c)
    elif v == 2:
        headstone(m, rng, 0.74, 1.45, 0.1, "waist", (0, 0, 0), rot(0.06, 0.11, -0.05), rockc(rng, "#8c949a", 0.45), "sickle", 4)
        gourd(m, rng, (0.42, -0.25, 0), 0.13, P.PUMPKIN[3])
    elif v == 3:
        headstone(m, rng, 0.42, 0.55, 0.12, "round", (0, 0, 0), rot(-0.12, -0.06, 0.06), None, "candle", 0)
        puppet(m, rng, (0.24, -0.16, 0.07), 0.34, "#5c5660", 0.2)
        wax(m, rng, (-0.2, -0.22, 0), 0.07, 0.035, True)
        for k in range(7):
            a = math.pi * 1.0 * k / 6
            stone(m, rng, (math.cos(a) * 0.34, -0.25 - math.sin(a) * 0.65, 0.02), (0.07, 0.06, 0.05), RZ(a), None, 0.02)
    elif v == 4:
        c = rockc(rng, STONE, 0.6)
        stone(m, rng, (0, 0.0, 0.08), (0.78, 0.24, 0.14), RZ(0.02), c, 0.04)
        headstone(m, rng, 0.68, 1.25, 0.15, "shoulder", (-0.37, 0, 0.1), rot(-0.03, -0.04, 0), c, "sheaf", 3)
        headstone(m, rng, 0.68, 1.2, 0.15, "shoulder", (0.38, 0.0, 0.1), rot(-0.05, 0.06, 0), c, "plough", 0)
        ivy(m, rng, (0.45, -0.05, 1.0), -Y, 6, (0.3, 0.6), 0.2)
    else:
        c = rockc(rng, STONE, 0.75)
        headstone(m, rng, 0.62, 1.5, 0.3, "pointed", (0, 0, 0), rot(0.16, 0.13, 0.05), c, "sheaf", 2)
        headstone(m, rng, 0.45, 0.6, 0.14, "gable", (-0.62, 0.12, 0), rot(-0.2, -0.25, 0.3), c, None, 1)
        ivy(m, rng, (-0.1, 0.2, 0.9), Y, 5, (0.35, 0.7), 0.2)
    k = [0.7, 0.9, 0.7, 0.45, 1.5, 1.2][v]
    foot(m, rng, box(0, 0, k, 0.25), 6, (0.22, 0.5))
    return fit(m)


def gen_gravecross(rng, v):
    """What stands on the graves of those who could not pay the mason: 1 a post with a bound sheaf under a little roof, 2 a wrought plough sign,
    3 a scythe, its blade turned down, 4 a cart wheel of stone."""
    m = M()
    if v == 0:
        bar(m, rng, [(0, 0.04, -0.3), (0.05, 0.02, 1.55)], 0.13, 0.11, Y, OLDOAK, bow=0.03)
        for sg in (-1, 1):
            bar(m, rng, [(0.05 + sg * 0.42, -0.02, 1.38), (0.05, -0.02, 1.68)], 0.36, 0.035, V((sg * 0.6, 0, 0.8)), BOARD)
        sheaf(m, rng, (0.03, -0.12, 0.72), 0.68, V((0.03, 0.02, 1)), n=9)
        bar(m, rng, [(-0.28, -0.05, 0.3), (0.3, -0.06, 0.42)], 0.17, 0.03, -Y, BOARD)
        relief(m, (-0.2, -0.078, 0.27), V((1, 0, 0.2)).normalized(), UP, [([(k * 0.06, 0), (k * 0.06 + 0.008, 0.11)], 1) for k in range(7)], 0.014, C("#2a2622"), "detail", 0.2)
    elif v == 1:
        c = rockc(rng, STONE, 0.6)
        stone(m, rng, (0, 0, 0.1), (0.3, 0.24, 0.2), RZ(0.1), c, 0.06)
        k0 = len(m.verts)
        ir = "#54504c"
        line(m, [(0, 0, 0.2), (0, 0, 1.55)], 0.028, ir, 6, "metal_rust")
        for o, r_ in ((-0.03, X), (0.03, -X)):
            relief(m, (0, o, 0.78), r_, UP, sign_plough(1.0), 0.048, mulc(C(ir), 0.55), "metal_rust")
        for a0, x, z, r in ((0, 0.14, 1.36, 0.12), (math.pi, -0.14, 1.36, 0.12)):  # scrolls
            sg = 1 if a0 == 0 else -1
            line(m, [(x + sg * math.cos(math.pi - t) * r * (1 - t / 9), 0, z + math.sin(t) * r * (1 - t / 9)) for t in [k * 0.6 for k in range(9)]], 0.013, ir, 4, "metal_rust")
        sheaf(m, rng, (0, 0, 1.5), 0.32, UP, n=5, tint="#5c564c", ears=True)
        warp(m, k0, lambda p: (p.x + 0.1 * p.z * p.z * 0.6, p.y - 0.05 * p.z, p.z))
        wreath(m, rng, (0.12, -0.06, 0.62), 0.17, V((0, 1, 0.15)), 0.028, 12)
    elif v == 2:
        pts = [V(p) for p in ((0, 0, -0.25), (0.04, 0, 0.5), (-0.03, 0.02, 1.0), (0.06, 0, 1.7))]
        f = wood(rng, OLDOAK, 0.4)
        tube(m, pts, [0.035, 0.034, 0.032, 0.03], "planks", sides=6, tex_w=9, colfn=lambda t, th, co: f(co, V((0, 0, 0))), cap1="flat", cap_mat="planks")
        for z, sg in ((0.75, 1), (1.15, -1)):
            line(m, [(0.0, 0, z), (sg * 0.08, -0.08, z + 0.03), (sg * 0.08, -0.17, z + 0.03)], 0.02, OLDOAK, 5, "planks")
        n = 9  # the blade
        ir = [C("#54504c"), C("#8c8c88")]
        arc = [V((0.08 + 0.85 * math.sin(t * 1.15), 0, 1.68 + 0.1 * math.sin(t * 3) - 0.75 * t ** 2)) for t in [k / n for k in range(n + 1)]]
        for k in range(n):
            w0, w1 = 0.1 * (1 - k / n) ** 0.7 + 0.004, 0.1 * (1 - (k + 1) / n) ** 0.7 + 0.004
            for sg in (-1, 1):
                quad(m, [arc[k], arc[k + 1], arc[k + 1] - UP * w1 - X * w1 * 0.7, arc[k] - UP * w0 - X * w0 * 0.3], "metal_rust", [ir[0], ir[0], ir[1], ir[1]], Y * sg)
        lash_(m, (0.06, 0, 1.62), UP, 0.04)
        P.ribbon(m, rng, (0.05, -0.03, 1.5), 0.5, 0.07, "#6e4440")
        for k in range(8):
            a = k * TAU / 8
            stone(m, rng, (math.cos(a) * 0.24, math.sin(a) * 0.2, 0.04), (0.1, 0.08, 0.08), RZ(a), None, 0.03)
    else:
        c = rockc(rng, STONE, 0.6)
        r_ = rot(0.1, -0.09, 0.05)
        s = M()
        stone(s, rng, (0, 0, 0.35), (0.15, 0.1, 0.62), ID, c, 0.04)
        n = 14
        for k in range(n):
            a = (k + 0.5) * TAU / n
            stone(s, rng, (math.cos(a) * 0.4, 0, 1.3 + math.sin(a) * 0.4), (0.075, 0.1, 0.095), Matrix.Rotation(math.pi / 2 - a, 3, "Y") @ Matrix.Rotation(math.pi / 2, 3, "Y"), c, 0.0, 0.006)
        for k in range(6):
            a = k * TAU / 6 + math.pi / 6
            bar(s, rng, [(0, 0, 1.3), (math.cos(a) * 0.36, 0, 1.3 + math.sin(a) * 0.36)], 0.08, 0.11, Y, col=c, mat="granite", faces="tbs")
        turned(s, (0, -0.1, 1.3), [(0, 0), (0.09, 0.0), (0.11, 0.05), (0.11, 0.15), (0.09, 0.2), (0, 0.2)], c, "granite", 9, axis=Y)
        into(m, s, (0, 0, 0), r_)
        stone(m, rng, (0, 0, 0.05), (0.36, 0.26, 0.14), RZ(0.1), c, 0.05)
        ivy(m, rng, (0, -0.14, 0.8), -Y, 6, (0.3, 0.6), 0.15)
    foot(m, rng, box(0, 0, 0.6, 0.4), 6, (0.22, 0.5))
    return fit(m)


def lash_(m, at, axis, r, turns=3, thick=0.013, col=HEMP):
    ax = V(axis).normalized()
    s, n = ax.orthogonal().normalized(), 7
    line(m, [V(at) + ax * (k / n - turns / 2) * thick * 2 + (Matrix.Rotation(k * TAU / n, 3, ax) @ s) * r for k in range(turns * n + 1)], thick, col, 3)


def mould(m, rng, L=2.1, w=0.95, h=0.4, at=(0, 0), yaw=0.0, grass=0.5, dent=0.0, nx=16, ny=9, tint="#8a8074", seed=None):
    """A long heap of earth (its length along Y), smooth into the ground; dent = sunken in the middle."""
    sd = rng.uniform(0, 50)
    r = RZ(yaw)
    o = V((*at, 0))
    c, g = C(tint), mulc(GREEN("#56703c"), 2.0)

    def H(u, v):
        e = max(0.0, 1 - abs(u) ** 2.6) * max(0.0, 1 - abs(v) ** 3.2)
        q = h * e ** 0.6 * (1 + 0.45 * NO((u * 1.8, v * 2.6, sd), 1)) - dent * math.exp(-(u * 2.2) ** 2 - (v * 1.5) ** 2)
        return q - 0.05
    grid = [[o + r @ V(((i / ny * 2 - 1) * w / 2 * 1.15 * math.sqrt(1 - 0.7 * abs(j / nx * 2 - 1) ** 5), (j / nx * 2 - 1) * L / 2 * 1.08 * math.sqrt(1 - 0.12 * abs(i / ny * 2 - 1) ** 3), H(i / ny * 2 - 1, j / nx * 2 - 1))) for i in range(ny + 1)] for j in range(nx + 1)]

    def col(co, t):
        q = mulc(c, 1.25 + 0.5 * min(1, max(0, co.z / max(0.1, h))) + 0.6 * NO(co, 3.5, sd))
        return mixc(q, g, grass * smooth01(0.35 + NO(co, 1.7, sd + 5) * 2))
    sheet(m, grid, "soil", col, 1.0, outward=lambda q: UP)
    return lambda x, y: H(x / (w / 2 * 1.15), y / (L / 2 * 1.08))


def spade(m, rng, a, b, tint=OLDOAK):
    """Haft from the grip a to the socket b, the blade going on."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    pole(m, rng, a, b, 0.02, tint, 6, 2, 0.01, 1.0)
    s = d.cross(UP if abs(d.z) < 0.9 else Y).normalized()
    pole(m, rng, a - s * 0.08, a + s * 0.08, 0.018, tint, 5, 1, 0, 1, ("flat", "flat"))
    n = s.cross(d).normalized()
    c = C("#5c5854")
    for sg in (-1, 1):
        quad(m, [b - s * 0.1, b + s * 0.1, b + s * 0.085 + d * 0.27, b - s * 0.085 + d * 0.27], "metal_rust", [c, c, mulc(c, 1.5), mulc(c, 1.5)], n * sg)


def gen_mound(rng, v):
    """1: an old grave, stones round it, grass on it. 2: a new one, the spade still in it. 3: one that has sunk in the middle, as if there were nothing under it."""
    m = M()
    if v == 0:
        mould(m, rng, 2.1, 0.95, 0.36, grass=0.85)
        for k in range(15):
            a = k * TAU / 15
            stone(m, rng, (math.cos(a) * 0.58, math.sin(a) * 1.18, 0.04), (0.13, 0.1, 0.1), RZ(a + 1.57 + rng.uniform(-0.2, 0.2)), None, 0.04)
        bar(m, rng, [(0, 1.22, -0.2), (0.03, 1.24, 0.85)], 0.34, 0.045, -Y, OLDOAK)
        relief(m, (0.02, 1.2, 0.42), X, UP, sign_sheaf(0.34, 2), 0.03, C("#a89c88"), "planks")
        for k in range(10):
            tuft(m, rng, (rng.uniform(-0.3, 0.3), rng.uniform(-0.8, 0.8), 0.28), 0.32, 2, "grass_short")
    elif v == 1:
        mould(m, rng, 2.2, 1.05, 0.52, grass=0.0, tint="#9a8c7c")
        spade(m, rng, (0.42, -0.6, 1.25), (0.2, -0.52, 0.52))
        bar(m, rng, [(0.02, 1.3, -0.2), (-0.03, 1.34, 1.05)], 0.09, 0.07, -Y, BOARD)
        sheaf(m, rng, (-0.02, 1.24, 0.42), 0.6, V((-0.04, 0.03, 1)), n=8)
        for k in range(8):
            a = rng.uniform(0, 6)
            ball(m, V((math.cos(a) * rng.uniform(0.6, 0.9), math.sin(a) * rng.uniform(1.0, 1.4), 0.02)), rng.uniform(0.04, 0.08), C("#a89684"), "soil", 0.7, 1)
        s = M()
        cask(s, rng, (0, 0, 0), 0.13, 0.2, lid=False, n=8)
        into(m, s, (-0.75, -0.9, 0))
    else:
        f = mould(m, rng, 2.2, 1.15, 0.4, grass=0.5, dent=0.42)
        headstone(m, rng, 0.6, 0.95, 0.14, "round", (0.02, 1.28, 0), rot(0.32, 0.1, 0.1), None, "plough", 2)
        for k in range(4):
            bar(m, rng, [(-0.3 + 0.1 * k, -0.35 + 0.28 * k, 0.03 + 0.03 * k), (0.32, -0.28 + 0.24 * k, 0.05)], 0.14, 0.03, UP, DARK)
        quad(m, [(-0.24, -0.5, 0.05), (0.24, -0.45, 0.055), (0.22, 0.5, 0.055), (-0.22, 0.45, 0.05)], "soil", C("#1c1814"), UP)
        for k in range(7):
            tuft(m, rng, (rng.choice((-1, 1)) * rng.uniform(0.35, 0.5), rng.uniform(-0.9, 0.9), 0.2), 0.35, 2)
        del f
    foot(m, rng, box(0, 0, 1.1, 2.3), 9, (0.25, 0.5))
    return fit(m)


def coffin(m, rng, at=(0, 0, 0), r=ID, L=1.9, h=0.36, lid=0.0, tint=BOARD, open_=False, mark=True, w=(0.42, 0.66, 0.34)):
    """A six-sided coffin, its head to +Y, on 0. lid = how far it has slid aside; open_ = no lid."""
    s = M()
    o = [(-w[0] / 2, L), (-w[1] / 2, L * 0.7), (-w[2] / 2, 0), (w[2] / 2, 0), (w[1] / 2, L * 0.7), (w[0] / 2, L)]
    f = wood(rng, tint, 0.15)
    for k in range(6):
        a, b = o[k], o[(k + 1) % 6]
        d = V((b[0] - a[0], b[1] - a[1], 0))
        out = V((-d.y, d.x, 0)).normalized()
        if out.dot(V(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - L / 2, 0))) < 0:
            out = -out
        for z in (0, 1):
            bar(s, rng, [V((a[0], a[1], h * (0.25 + 0.5 * z))), V((b[0], b[1], h * (0.25 + 0.5 * z)))], h / 2 - 0.006, 0.03, out, col=f)
    c = V((0, L / 2, 0))
    fan = lambda z, col, up, k=1.0, mat="planks": [quad(s, [V((0, L / 2, z)), V((o[i][0] * k, (o[i][1] - L / 2) * k + L / 2, z)), V((o[(i + 1) % 6][0] * k, (o[(i + 1) % 6][1] - L / 2) * k + L / 2, z))], mat, col, up) for i in range(6)]  # noqa: E731
    fan(0.03, C("#1c1814"), UP)
    if open_:
        for k in range(16):
            bar(s, rng, [(rng.uniform(-0.15, 0.15), rng.uniform(0.1, L - 0.4), 0.06 + 0.004 * k), (rng.uniform(-0.2, 0.2), rng.uniform(0.3, L - 0.1), 0.07 + 0.004 * k)], 0.03, 0.01, UP, "#8c8a70", faces="t")
    else:
        q = M()
        n = 4
        for i in range(n):  # lid of long boards cut to the outline
            x0, x1 = -0.36 + 0.72 * i / n, -0.36 + 0.72 * (i + 1) / n
            c2 = wood(rng, tint, 0.3)
            ys = [k * L / 10 for k in range(11)]
            wd = lambda y: (w[2] / 2 + (w[1] - w[2]) / 2 * y / (L * 0.7) if y < L * 0.7 else w[1] / 2 + (w[0] - w[1]) / 2 * (y - L * 0.7) / (L * 0.3)) + 0.03  # noqa: E731
            for ya, yb in zip([0, L * 0.7], [L * 0.7, L]):
                pa, pb, pc, pd = [(max(-wd(y), min(wd(y), x)), y) for x, y in ((x0, ya), (x1, ya), (x1, yb), (x0, yb))]
                for z, up in ((0.045, UP), (0.0, -UP)):
                    p = [V((*t, z)) for t in (pa, pb, pc, pd)]
                    quad(q, p, "planks", [c2(V(t) + UP * 0.8, up) for t in p], up, [(0.02 + i * 0.2 + 0.16 * (t.x - x0) / (x1 - x0), t.y / 1.6) for t in p])
        for y in [0, L]:
            pass
        for a, b in zip(o, o[1:] + o[:1]):
            a, b = V((a[0] * 1.1, (a[1] - L / 2) * 1.03 + L / 2, 0)), V((b[0] * 1.1, (b[1] - L / 2) * 1.03 + L / 2, 0))
            quad(q, [a, b, b + UP * 0.046, a + UP * 0.046], "planks", [mulc(f(a + UP, UP * 0), 0.8)] * 4, (a + b) / 2 - c, [(0.02, a.y / 1.6), (0.02, b.y / 1.6), (0.05, b.y / 1.6), (0.05, a.y / 1.6)])
        for y in (L * 0.22, L * 0.7):
            bar(q, rng, [(-0.18 if y < 1 else -0.33, y, 0.055), (0.18 if y < 1 else 0.33, y, 0.055)], 0.06, 0.015, UP, col=lambda co, n: C(IRONC), mat="metal_rust", faces="tsze")
        if mark:
            relief(q, (0, L * 0.3, 0.046), X, Y, sign_sheaf(0.55, 2), 0.04, C("#4c443c"), "planks")
        into(s, q, (lid * 0.6, 0, h + 0.004 - abs(lid) * 0.05), rot(0, lid * 0.35, lid))
    into(m, s, at, r)


def gen_open(rng, v):
    """1: dug and waiting, boards along its edges, ropes laid ready. 2: opened from below. The hollow is painted dark, so it also reads on flat ground."""
    m = M()
    dk = C("#0c0a08")
    if v == 0:
        w, L = 0.42, 1.05
        mould(m, rng, 2.5, 1.15, 0.72, (1.2, 0.0), 0.05, 0.0, tint="#8c7e70")
        mould(m, rng, 1.6, 0.6, 0.28, (-0.85, 0.35), -0.1, 0.05, tint="#8c7e70", nx=10, ny=6)
        for sg in (-1, 1):  # the cut edge
            quad(m, [(sg * w, -L, 0.1), (sg * w, L, 0.1), (sg * w * 0.93, L * 0.97, -0.25), (sg * w * 0.93, -L * 0.97, -0.25)], "soil", [C("#6c5e50")] * 2 + [dk] * 2, -X * sg)
            quad(m, [(-w, sg * L, 0.1), (w, sg * L, 0.1), (w * 0.93, sg * L * 0.97, -0.25), (-w * 0.93, sg * L * 0.97, -0.25)], "soil", [C("#6c5e50")] * 2 + [dk] * 2, -Y * sg)
            quad(m, [(sg * w, -L, 0.1), (sg * w, L, 0.1), (sg * (w + 0.35), L + 0.2, -0.05), (sg * (w + 0.35), -L - 0.2, -0.05)], "soil", C("#6c5e50"), UP)
            quad(m, [(-w, sg * L, 0.1), (w, sg * L, 0.1), (w + 0.35, sg * (L + 0.2), -0.05), (-w - 0.35, sg * (L + 0.2), -0.05)], "soil", C("#6c5e50"), UP)
            bar(m, rng, [(sg * (w + 0.1), -L - 0.2, 0.13), (sg * (w + 0.12), L + 0.25, 0.14)], 0.22, 0.045, UP, BOARD)
        quad(m, box3(0, 0, w * 2, L * 2, 0.022), "soil", [mulc(dk, 0.8)] * 4, UP)
        for y in (-0.55, 0.5):
            bar(m, rng, [(-0.8, y, 0.19), (0.75, y + 0.04, 0.2)], 0.1, 0.07, UP, OLDOAK)
            line(m, [(-0.85, y + 0.12, 0.06), (-0.5, y + 0.12, 0.2), (0.0, y + 0.14, 0.12), (0.5, y + 0.12, 0.2), (0.75, y + 0.2, 0.12), (0.68, y + 0.36, 0.14)], 0.018, HEMP, 5)
        spade(m, rng, (1.35, -0.75, 1.55), (1.2, -0.55, 0.72))
        lamp(m, rng, (-0.72, -0.95, 0.18), 1.0, True)
        headstone(m, rng, 0.62, 0.95, 0.14, "shoulder", (0, 1.45, 0), rot(-0.03, 0.03, 0), rockc(rng, "#c0beb6", 0.15), "sheaf", 0)
    else:
        for k in range(12):  # clods thrown outwards round a ragged hole
            a = k * TAU / 12
            o = V((math.cos(a) * 0.72, math.sin(a) * 1.15, 0))
            boulder(m, rng, (0.27, 0.2, 0.2), o + UP * 0.02, 0.0, 1, "soil", "#d8c8b4", 4, 1.2, 40, 0.2, turn=True)
        disc_ = [V((math.cos(k * TAU / 14) * (0.62 + 0.08 * math.sin(k * 5)), math.sin(k * TAU / 14) * (1.05 + 0.1 * math.sin(k * 3)), 0.03)) for k in range(14)]
        for k in range(14):
            quad(m, [disc_[k], disc_[(k + 1) % 14], V((0, 0, 0.025))], "soil", [C("#2a231c")] * 2 + [mulc(dk, 0.6)], UP)
        for a, b in (((-0.5, -0.5, 0.05), (0.35, -0.75, 0.55)), ((0.5, -0.1, 0.05), (-0.3, 0.1, 0.7)), ((-0.45, 0.4, 0.05), (0.55, 0.65, 0.4)), ((0.2, 0.9, 0.05), (0.35, 0.5, 0.75))):
            bar(m, rng, [a, b], 0.17, 0.03, rand_unit(rng), "#6c6258")
        f = lambda t, th, co: C("#5c4c40", 0.8 + 0.3 * NO(co, 4))  # noqa: E731
        for k in range(6):
            a = k * 1.05 + 0.3
            o = V((math.cos(a) * 0.55, math.sin(a) * 0.95, 0))
            tube(m, [o * 0.7 - UP * 0.05, o + UP * 0.25, o * 1.3 + UP * 0.12, o * 1.55 + UP * -0.02], [0.03, 0.028, 0.02, 0.006], "soil", sides=5, colfn=f)
        # a shroud caught on the edge, drawn away over the grass
        g = [[V((0.1 + 0.42 * (i / 4 - 0.5) + 0.12 * math.sin(j * 1.1), -0.3 - j * 0.24, max(0.03, [0.03, 0.12, 0.3, 0.36, 0.22, 0.09, 0.05, 0.04][j] + 0.03 * math.sin(i * 2 + j)))) for i in range(5)] for j in range(8)]
        drape(m, rng, g, "#a09a88", lambda c: UP, None, 0.5, lambda i, j: (i, j) in ((3, 6), (0, 6), (1, 4)))
        headstone(m, rng, 0.66, 1.05, 0.16, "gable", (0.05, 1.55, 0), rot(0.34, -0.14, 0.12), None, "sickle", 2)
        wax(m, rng, (-0.5, 1.5, 0), 0.05, 0.035, False)
    foot(m, rng, box(0.1, 0, 2.0, 2.8), 10, (0.25, 0.5))
    return fit(m)


def wing(m, rng, sg, root, col, k=1.0, droop=0.0, spread=0.35, r=ID, at=(0, 0, 0), broken=0):
    """A folded wing of stone feathers from the shoulder; sg = its side."""
    s = M()
    arc = [V(p) for p in ((0.06, 0.14, 1.32), (0.2, 0.24, 1.56), (0.38, 0.28, 1.68), (0.52, 0.27, 1.6), (0.58, 0.25, 1.42))]
    line(s, arc, [0.05, 0.07, 0.07, 0.06, 0.03], col("x") if False else "#b0aea6", 6, "granite")
    for row, (n, l0, l1, w, dy) in enumerate(((9, 0.75, 1.35, 0.15, 0.03), (8, 0.4, 0.75, 0.14, -0.012), (7, 0.2, 0.36, 0.12, -0.045))):
        for i in range(n):
            t = i / (n - 1)
            if row == 0 and i >= n - broken:
                continue
            p, _ = point_on(arc, 0.12 + 0.86 * t)
            d = V((-0.12 + spread * (t - 0.15), 0.06, -1)).normalized()
            ln = l0 + (l1 - l0) * math.sin(math.pi * (0.25 + 0.55 * t))
            q = p + V((0, dy, 0.02))
            bar(s, rng, [q, q + d * ln * 0.75, q + d * ln], (w, w * 0.45), (0.045, 0.02), -Y, col=col, mat="granite", faces="tbse")
    if droop:
        o = V((0.1, 0.18, 1.4))
        R_ = rot(droop, 0, 0)
        s.verts = [o + R_ @ (v - o) for v in s.verts]
    if sg < 0:
        for i in range(len(s.verts)):
            s.verts[i].x *= -1
        s.faces = [(f[0][::-1], f[1][::-1], f[2][::-1], f[3], tuple(V((-q[0], q[1], q[2])) for q in f[4][::-1])) if f[4] else f for f in s.faces]
    into(m, s, V(at) + r @ V(root) * k, r, k)


def gen_angel(rng, v):
    """1: the Gleaner, winged, a veil before her face, the last sheaf in her arms. 2: one who has laid her head on the tomb and will not look up."""
    m, col = M(), rockc(rng, STONE, 0.5)
    fc = rockc(rng, "#c0beb6", 0.32, 0.05)
    if v == 0:
        stone(m, rng, (0, 0, 0.08), (0.75, 0.7, 0.18), RZ(0.02), col, 0.05)
        stone(m, rng, (0, 0, 0.55), (0.5, 0.46, 0.33), ID, col, 0.04)
        stone(m, rng, (0, 0, 0.93), (0.6, 0.56, 0.08), RZ(-0.02), col, 0.03)
        relief(m, (0, -0.462, 0.36), X, UP, sign_plough(0.62), 0.05, col)
        s = S.Sdf()
        robe(s, 0.33, 1.3, 13, 0.02, 0.17)
        s.cone((0.2, 0.02, 1.32), (0.27, -0.08, 1.02), 0.085, 0.075, k=0.05, sym=True)
        s.cone((0.27, -0.08, 1.02), (0.06, -0.24, 1.06), 0.075, 0.05, k=0.03, sym=True)
        s.cone((0.24, -0.1, 1.0), (0.26, -0.06, 0.72), 0.07, 0.055, k=0.05, sym=True)  # wide sleeves
        s.cone((0, 0, 1.36), (0, -0.01, 1.5), 0.06, 0.06, k=0.04)
        s.ell((0, -0.03, 1.6), (0.098, 0.115, 0.135), k=0.03)  # head, bowed
        s.cone((0, -0.128, 1.605), (0, -0.142, 1.57), 0.008, 0.014, k=0.04)  # what the veil shows of a face
        s.chain([(0, 0.01, 1.66), (0, 0.07, 1.5), (0, 0.13, 1.2), (0, 0.17, 0.85)], [0.115, 0.13, 0.16, 0.14], k=0.05)
        s.chain([(0.09, -0.03, 1.62), (0.13, -0.05, 1.42), (0.17, -0.08, 1.22)], [0.05, 0.05, 0.03], k=0.05, sym=True)
        s.chain([(0, -0.1, 1.5), (0, -0.125, 1.38), (0, -0.14, 1.27)], [0.06, 0.055, 0.03], k=0.06)
        s.disp(lambda p: S.np.sin(p[..., 0] * 70 + p[..., 2] * 9) * 0.0035 * S.smoothstep(1.2, 1.35, p[..., 2]) * S.smoothstep(1.66, 1.55, p[..., 2]))
        s.disp(lambda p: (S.fbm(p, 9, 3, 4) - 0.5) * 0.012)
        k = 1.25
        carved(m, rng, s, 4600, (0, 0, 1.0), rot(0.03, 0, 0), k, 0.016, fc)
        for sg in (-1, 1):
            wing(m, rng, sg, (0, 0.02, 0), fc, k, 0.0, 0.36, ID, (0, 0, 1.0), 2 if sg > 0 else 0)
        q = M()
        sheafstone(q, rng, 0.62, fc)
        into(m, q, (-0.16, -0.36, 1.0 + 0.92 * k), rot(-0.1, 0.42, 0))
        gourd(m, rng, (0.5, -0.62, 0.22), 0.13, P.PUMPKIN[3])
        wax(m, rng, (-0.5, -0.55, 0.25), 0.1, 0.035, True)
        wax(m, rng, (-0.38, -0.6, 0.25), 0.05, 0.035, False)
        ivy(m, rng, (0.45, -0.2, 0.8), X, 6, (0.3, 0.6), 0.25)
        foot(m, rng, box(0, 0, 1.5, 1.4), 8, (0.25, 0.5))
    else:
        # a tomb, she behind it and fallen forward over it, her face in one arm, the other hanging
        stone(m, rng, (0, 0.1, 0.06), (1.25, 1.1, 0.15), RZ(0.01), col, 0.05)
        stone(m, rng, (0, -0.12, 0.55), (0.88, 0.4, 0.38), ID, col, 0.04)
        stone(m, rng, (0, -0.12, 0.98), (1.02, 0.52, 0.075), RZ(-0.01), col, 0.03)
        relief(m, (0.3, -0.525, 0.3), X, UP, sign_sheaf(0.5, 2), 0.045, col)
        s = S.Sdf()
        s.chain([(0, 0.95, 0.05), (0, 0.9, 0.35), (0, 0.72, 0.8), (0, 0.42, 1.1), (0, 0.2, 1.2)], [0.36, 0.3, 0.19, 0.165, 0.16], k=0.07)
        s.ell((0, 0.2, 1.2), (0.25, 0.14, 0.12), k=0.06)
        s.cone((0.21, 0.18, 1.19), (0.4, -0.08, 1.12), 0.08, 0.07, k=0.05)  # the arm she lies on
        s.cone((0.4, -0.08, 1.12), (-0.02, -0.3, 1.1), 0.075, 0.05, k=0.04)
        s.ell((-0.1, -0.32, 1.09), (0.08, 0.045, 0.035), k=0.025)
        s.cone((-0.21, 0.18, 1.19), (-0.36, -0.22, 1.14), 0.08, 0.068, k=0.05)  # the arm let down over the edge
        s.cone((-0.36, -0.22, 1.14), (-0.39, -0.6, 1.1), 0.07, 0.055, k=0.04)
        s.cone((-0.39, -0.6, 1.1), (-0.39, -0.71, 0.86), 0.05, 0.036, k=0.03)
        s.ell((-0.39, -0.71, 0.77), (0.036, 0.028, 0.085), k=0.02)
        s.cone((-0.37, -0.35, 1.1), (-0.4, -0.62, 0.95), 0.08, 0.04, k=0.05)  # her sleeve
        s.ell((0.06, -0.12, 1.27), (0.1, 0.125, 0.115), k=0.03)  # the head, and the hair fallen over it
        s.chain([(0.06, 0.02, 1.33), (0.07, -0.14, 1.35), (0.08, -0.28, 1.25), (0.1, -0.42, 1.1)], [0.08, 0.085, 0.075, 0.04], k=0.04)
        s.chain([(0.13, -0.05, 1.3), (0.2, -0.22, 1.2), (0.24, -0.42, 1.09)], [0.06, 0.055, 0.03], k=0.04)
        s.disp(lambda p: S.np.sin(p[..., 0] * 95 + p[..., 1] * 12) * 0.005 * S.smoothstep(1.15, 1.25, p[..., 2]) * S.smoothstep(0.08, -0.05, p[..., 1]) * S.smoothstep(-0.12, -0.02, p[..., 0]))
        s.disp(lambda p: S.np.sin(S.np.arctan2(p[..., 0], p[..., 1] - 0.75) * 13) * 0.02 * S.smoothstep(0.95, 0.5, p[..., 2]))
        s.disp(lambda p: (S.fbm(p, 9, 3, 4) - 0.5) * 0.012)
        carved(m, rng, s, 4200, (0, 0, 0.02), ID, 1.0, 0.016, fc, sharp=60)
        for sg in (-1, 1):
            wing(m, rng, sg, (0.05 * sg, 0.12, -0.3), fc, 1.15, 0.0, 0.5, rot(0.1, -sg * 0.62, 0), (-sg * 0.75, 0, 0.35), 2 if sg > 0 else 0)
        s = M()
        sheaf(s, rng, (0, 0, 0), 0.55, UP, n=8)
        into(m, s, (0.35, -0.42, 1.1), rot(1.45, 0, 1.75))
        wax(m, rng, (-0.8, -0.3, 1.06), 0.13, 0.04, True)
        wax(m, rng, (-0.68, -0.4, 1.06), 0.06, 0.04, False)
        ivy(m, rng, (0.92, -0.1, 0.8), X, 7, (0.35, 0.7), 0.3)
        foot(m, rng, box(0, 0.2, 2.6, 1.8), 10, (0.25, 0.5))
    return fit(m)


def irongate(s, rng, x0, x1, z0, z1, n=6, ang=0.0, hinge=0):
    """A barred door, hung at x0 (hinge 0) or x1, opened by ang."""
    q, w = M(), x1 - x0
    f = lambda co, nn: mulc(mixc(C(IRONC), C("#5c3c2c"), 0.5 * smooth01(NO(co, 3) * 2)), 0.9)  # noqa: E731
    for z in (z0 + 0.06, (z0 + z1) / 2, z1 - 0.15):
        bar(q, rng, [(0, 0, z), (w, 0, z)], 0.045, 0.025, UP, col=f, mat="metal_rust", faces="tbs")
    for k in range(n + 1):
        x = w * k / n
        tube(q, [V((x, 0, z0)), V((x, 0, z1))], [0.014 if 0 < k < n else 0.022] * 2, "metal_rust", sides=4, colfn=lambda t, th, co: f(co, UP))
        for sg in (-1, 1):
            quad(q, [(x - 0.03, 0, z1 + 0.02), (x, 0, z1 - 0.03), (x + 0.03, 0, z1 + 0.02), (x, 0, z1 + 0.11)], "metal_rust", C(IRONC), Y * sg)
    for sg in (-1, 1):
        relief(q, (w / 2, 0.02 * -sg, (z0 + z1) / 2 + 0.08), X * sg, UP, sign_sheaf(min(w, 0.8) * 0.62, 2), 0.035, C("#6c665c"), "metal_rust")
    into(s, q, (x0, 0, 0) if not hinge else (x1, 0, 0), RZ(-ang) if not hinge else RZ(math.pi + ang))


def gen_crypt(rng, v):
    """1: the Reeves' vault: a steep stone gable with stone slates, the gate chained, one light inside. 2: a family's vault grown into its own mound; its gate stands open."""
    m, col = M(), rockc(rng, STONE, 0.6, 0.45)
    if v == 0:
        W2, D, h = 1.35, 1.7, 2.1
        stone(m, rng, (0, 0, 0.05), (1.75, 2.1, 0.16), ID, col, 0.05)
        s = M()
        top, rg = gabled(s, rng, -W2, W2, -D, D, h, 4.1, (0.12, 0.22), bell=0.0, sag=0.03, tint="#b0b2ac", moss=0.75, verge=False, fall=0.06, k=0.9)
        into(m, s)
        gt = lambda x: top(x - W2)  # noqa: E731
        door = (W2, 0.2, 1.1, 1.95, {"kind": "dark", "deep": 0.55, "ring_": 0.2, "n": 4})
        kirkwall(m, rng, (-W2, -D), (W2, -D), 0.15, gt, [door], col, 0.65, 0.34, (0.35, 0.7))
        kirkwall(m, rng, (W2, -D), (W2, D), 0.15, lambda x: h + 0.1, [(D, 0.9, 0.42, 0.9, {"kind": "dark", "n": 2, "trace": False})], col, 0.6, 0.34, (0.35, 0.7))
        kirkwall(m, rng, (W2, D), (-W2, D), 0.15, gt, [], col, 0.6, 0.34, (0.35, 0.7))
        kirkwall(m, rng, (-W2, D), (-W2, -D), 0.15, lambda x: h + 0.1, [], col, 0.6, 0.34, (0.35, 0.7))
        for sg in (-1, 1):  # stepped gable copings
            for k in range(7):
                t = (k + 0.5) / 7
                for y in (-D - 0.03, D + 0.03):
                    x = sg * (W2 + 0.16) * (1 - t)
                    stone(m, rng, (x, y, gt(W2 + min(W2, abs(x))) + 0.2), (0.14, 0.15, 0.2), ID, col, 0.03)
        for y in (-D, D):
            stone(m, rng, (0, y, 3.72), (0.34, 0.13, 0.36), ID, col, 0.05)
        s = M()
        sheafstone(s, rng, 0.75, col)
        into(m, s, (0, -D, 4.05), rot(0, 0.05, 0))
        relief(m, (0, -D - 0.07, 2.42), X, UP, sign_plough(0.85), 0.07, col)
        s = M()
        irongate(s, rng, -0.52, 0.52, 0.22, 1.72, 7)
        line(s, [(-0.1, -0.03, 1.05), (0.0, -0.07, 0.9), (0.1, -0.03, 1.05)], 0.02, IRONC, 4, "metal_rust")
        stone(s, rng, (0, -0.07, 0.86), (0.05, 0.025, 0.055), ID, lambda co, n: C("#5c5650"), 0.01, 0, "metal_rust")
        into(m, s, (0, -D + 0.12, 0))
        wax(m, rng, (0.12, -D + 0.42, 0.22), 0.3, 0.05, True)
        for sx in (-1, 1):
            stone(m, rng, (sx * 1.0, -D - 0.3, 0.4), (0.2, 0.2, 0.26), RZ(0.04 * sx), col, 0.04)
            turned(m, (sx * 1.0, -D - 0.3, 0.65), [(0.09, 0), (0.07, 0.04), (0.17, 0.2), (0.19, 0.32), (0.13, 0.4), (0.16, 0.44), (0.12, 0.44), (0.1, 0.36), (0, 0.34)], col, "granite", 10)
        doorstep(m, rng, 0, -D - 0.45, 1.2, 1, 0.12)
        climb(m, rng, (1.45, 0.8, 0.1), (1.45, 0.4, 2.2), X, 14, 0.6)
        ivy(m, rng, (-0.9, -D - 0.1, 2.3), -Y, 6, (0.4, 0.7), 0.3)
        warp(m, 0, crooked(0.018, 0.012, 0.0, 0, 0, 0.2))
        foot(m, rng, box(0, 0, 3.5, 4.2), 15)
    else:
        # mound
        ft = lambda x: 1.1 + 2.0 * max(0.0, 1 - abs(x - 1.9) / 1.95) ** 0.7  # noqa: E731
        sd = rng.uniform(0, 50)
        soil, g = C("#7c7264"), GREEN("#56743c")
        cut = -1.0
        f = lambda x, y: 3.2 * max(0.0, 1 - (x / 3.0) ** 2 - ((y - 0.6) / 3.1) ** 2) ** 0.62 + 0.22 * NO((x, y, sd), 0.8)  # noqa: E731
        grid = []
        for j in range(10):
            row, k_ = [], 1 - j / 9
            for i in range(31):
                a = i * TAU / 30
                x, y = math.cos(a) * 3.05 * k_, 0.6 + math.sin(a) * 3.15 * k_
                z = f(x, y) if k_ < 0.99 else -0.12
                if abs(x) < 2.0 and y < -0.9:
                    y = -0.9
                    z = min(z, ft(x + 1.9) - 0.15) if abs(x) < 1.95 else z
                row.append(V((x, y, z)))
            grid.append(row)
        sheet(m, grid, "thatch", lambda co, t: mixc(mulc(g, 1.9 + 0.5 * NO(co, 2, sd)), mulc(soil, 0.9), 0.75 * smooth01(NO(co, 0.9, sd) * 2.2 - 0.1)), 0.8, outward=lambda c: c - V((0, 0.6, -0.5)))
        for k in range(16):  # the back of the front wall
            x0, x1 = -1.9 + 3.8 * k / 16, -1.9 + 3.8 * (k + 1) / 16
            quad(m, [(x0, -0.88, 0.5), (x1, -0.88, 0.5), (x1, -0.88, ft(x1 + 1.9)), (x0, -0.88, ft(x0 + 1.9))], "granite", mulc(C(STONE), 0.55), Y)
        for _ in range(46):
            x, y = rng.uniform(-2.5, 2.5), rng.uniform(cut + 0.3, 3.6)
            z = f(x, y)
            if z > 0.15:
                tuft(m, rng, (x, y, z), rng.uniform(0.3, 0.55), 2, rng.choice(("grass_tall", "grass_short")), lean=0.2)
        # front
        kirkwall(m, rng, (-1.9, -1.15), (1.9, -1.15), -0.2, ft, [(1.9, 0.0, 1.25, 2.1, {"kind": "dark", "deep": 0.22, "ring_": 0.24})], col, 0.7, 0.36, (0.4, 0.8), (False, False))
        for k in range(13):
            x = -1.95 + 3.9 * (k + 0.5) / 13
            z = ft(x + 1.9)
            t = math.atan2(ft(x + 2.0) - ft(x + 1.8), 0.2)
            stone(m, rng, (x, -1.0, z + 0.05), (0.2, 0.32, 0.09), rot(0, -t, 0), col, 0.03)
        for sg in (-1, 1):  # retaining walls
            for j in range(3):
                stone(m, rng, (sg * (1.75 + 0.1 * j), -1.55 - 0.02 * j, 0.1 + 0.33 * j), (0.22, 0.5 - 0.1 * j, 0.17), RZ(-0.25 * sg), col, 0.05)
        stone(m, rng, (0, -0.95, 3.28), (0.32, 0.2, 0.2), ID, col, 0.05)
        for sg in (-1, 1):
            for z, h in ((0.25, 0.4), (0.95, 0.35)):
                stone(m, rng, (sg * 1.88, -0.9, z), (0.16, 0.36, h), ID, col, 0.05)
        s = M()
        irongate(s, rng, -0.6, 0.0, 0.05, 1.55, 4, 0.95, 0)
        irongate(s, rng, 0.0, 0.6, 0.05, 1.55, 4, 0.18, 1)
        into(m, s, (0, -1.08, 0))
        relief(m, (0, -1.22, 2.35), X, UP, sign_sheaf(0.55, 2), 0.055, col)
        stone(m, rng, (0.02, -1.35, 0.0), (0.72, 0.26, 0.07), RZ(0.03), col, 0.03)
        headstone(m, rng, 0.5, 0.8, 0.13, "round", (1.6, -2.1, 0), rot(-0.05, 0.12, -0.1), col, "candle", 1)
        wax(m, rng, (-0.8, -1.45, 0), 0.12, 0.04, True)
        wax(m, rng, (-0.95, -1.4, 0), 0.06, 0.04, False)
        for x in (-1.1, 0.9, 0.2):
            ivy(m, rng, (x, -1.25, ft(x + 1.9) - 0.05), -Y, 6, (0.4, 0.85), 0.3)
        foot(m, rng, [(-1.9, -1.4), (1.9, -1.4), (3.0, 0.8), (-3.0, 0.8)], 13)
    return fit(m)


def gen_gravefence(rng, v):
    """Iron round the better graves: 1 straight, 3 m; 2 a corner with stone posts; 3 torn open, a gap closed with rope and a harrow's tooth."""
    m, col = M(), rockc(rng, STONE, 0.6)

    def post(x, y, h=1.15, r=0.0, urn=True):
        stone(m, rng, (x, y, h / 2 - 0.1), (0.15, 0.15, h / 2 + 0.1), RZ(r), col, 0.04)
        stone(m, rng, (x, y, h + 0.05), (0.2, 0.2, 0.06), RZ(r), col, 0.03)
        if urn:
            s = M()
            sheafstone(s, rng, 0.34, col)
            into(m, s, (x, y, h + 0.1), rot(rng.uniform(-0.08, 0.08), 0, 0))
    if v == 0:
        for k in range(5):
            stone(m, rng, (-1.2 + k * 0.6, 0, 0.0), (0.3, 0.14, 0.1), RZ(rng.uniform(-0.03, 0.03)), col, 0.035)
        railing(m, rng, (-1.5, 0, 0.08), (1.5, 0, 0.08), 1.05, 0.167, (), (5, 12))
        for x in (-0.75, 0.75):
            line(m, [(x, 0.0, 0.8), (x, 0.42, 0.05)], 0.014, IRONC, 4, "metal_rust")
        ivy(m, rng, (0.8, -0.05, 0.6), -Y, 6, (0.35, 0.6), 0.3)
    elif v == 1:
        post(-1.3, -1.3)
        post(1.3, -1.3, r=0.03, urn=False)
        post(-1.3, 1.3, r=-0.04)
        railing(m, rng, (-1.13, -1.3, 0.05), (1.13, -1.3, 0.05), 1.0, 0.165, (6,), (9,))
        railing(m, rng, (-1.3, 1.13, 0.05), (-1.3, -1.13, 0.05), 1.0, 0.165, (), (3, 4))
        wreath(m, rng, (-1.3, -1.5, 0.75), 0.17, Y, 0.028, 12)
        ivy(m, rng, (1.3, -1.47, 0.8), -Y, 5, (0.3, 0.6), 0.15)
    else:
        post(-1.55, 0, 1.1, 0.05)
        railing(m, rng, (-1.38, 0, 0.05), (-0.3, 0.0, 0.05), 1.0, 0.165, (), (4, 5, 6))
        s = M()
        railing(s, rng, (-0.55, 0, 0), (0.6, 0, 0), 1.0, 0.165, (2,), (1, 4, 6))
        into(m, s, (0.45, -0.55, 0.06), rot(1.32, 0.05, 0.25))
        stone(m, rng, (1.5, 0, 0.35), (0.15, 0.15, 0.5), rot(0.1, 0.16, 0.1), col, 0.04)
        for z in (0.75, 0.45):
            sagline(m, (-0.32, 0, z + 0.1), (1.5, 0, z), 0.12, 0.018)
        for k in range(5):
            x = 0.0 + k * 0.28
            line(m, [(x, 0, 0.75 - 0.1 * math.sin(math.pi * (k + 1) / 6)), (x + 0.01, 0, 0.6 - 0.1 * math.sin(math.pi * (k + 1) / 6))], 0.008, HEMP, 3)
            bar(m, rng, [(x, 0, 0.62 - 0.1 * math.sin(math.pi * (k + 1) / 6)), (x + 0.02, 0, 0.35)], 0.04, 0.02, Y, BOARD)
    foot(m, rng, box(0, 0, 3.0, 0.3) if v != 1 else [(-1.3, -1.3), (1.3, -1.3), (-1.3, -1.3), (-1.3, 1.3)], 9, (0.25, 0.5))
    return fit(m)


def gen_gravelantern(rng, v):
    """Lights for the dead: 1 a stone lantern house, 2 an iron crook with two lamps, one of them out."""
    m, col = M(), rockc(rng, STONE, 0.6)
    if v == 0:
        stone(m, rng, (0, 0, 0.06), (0.32, 0.32, 0.14), RZ(0.1), col, 0.05)
        turned(m, (0, 0, 0.16), [(0.17, 0), (0.12, 0.08), (0.11, 0.6), (0.17, 0.7), (0.27, 0.78), (0.27, 0.86), (0, 0.86)], col, "granite", 6)
        for k in range(6):
            a = k * TAU / 6
            stone(m, rng, flat(a) * 0.2 + UP * 1.2, (0.035, 0.035, 0.2), RZ(a), col, 0.0, 0.004)
        turned(m, (0, 0, 1.38), [(0, 0), (0.33, 0.0), (0.34, 0.05), (0.2, 0.2), (0.08, 0.34), (0.1, 0.4), (0.05, 0.5), (0, 0.52)], col, "granite", 6)
        wax(m, rng, (0.02, 0, 1.02), 0.12, 0.055, True)
        wax(m, rng, (-0.09, 0.05, 1.02), 0.05, 0.035, False)
        warp(m, 0, crooked(0.05, 0.02, 0, 0, 0, 0.1))
        ivy(m, rng, (0.1, -0.12, 0.5), -Y, 5, (0.3, 0.5), 0.12)
    else:
        f = [0.024, 0.024, 0.022, 0.02, 0.018, 0.015, 0.012]
        line(m, [(0, 0, -0.2), (0.03, 0, 0.9), (0.0, 0, 1.75), (0.12, 0, 2.05), (0.36, 0, 2.1), (0.5, 0, 1.95), (0.42, 0, 1.86)], f, IRONC, 6, "metal_rust")
        line(m, [(0.0, 0, 1.3), (-0.14, 0, 1.5), (-0.34, 0, 1.52), (-0.42, 0, 1.4)], [0.018, 0.017, 0.015, 0.011], IRONC, 5, "metal_rust")
        lamp(m, rng, (0.46, 0, 1.55), 0.95, True, 0.12)
        lamp(m, rng, (-0.41, 0, 1.03), 0.85, False, 0.12)
        sheaf(m, rng, (0.02, -0.05, 1.05), 0.34, -UP, n=5)
        for k in range(4):
            stone(m, rng, flat(k * 1.6) * 0.13 + UP * 0.03, (0.11, 0.09, 0.09), RZ(k), col, 0.035)
        wax(m, rng, (0.2, -0.2, 0), 0.07, 0.035, False)
    foot(m, rng, box(0, 0, 0.6, 0.6), 5, (0.25, 0.45))
    return fit(m)


def gen_coffin(rng, v):
    """1: closed, on two trestles, the sheaf on its lid; it has been waiting for its bearers a long time. 2: stood against a post, open, nothing in it but straw; the lid lies before it."""
    m = M()
    if v == 0:
        for y in (0.35, 1.45):
            for sx in (-1, 1):
                for d in (-0.13, 0.13):
                    bar(m, rng, [(sx * 0.42, y - 0.95 + d, 0), (sx * 0.3, y - 0.95 + d * 0.3, 0.5)], 0.06, 0.05, X, OLDOAK, faces="tbs")
            bar(m, rng, [(-0.45, y - 0.95, 0.53), (0.45, y - 0.95, 0.53)], 0.1, 0.08, UP, OLDOAK)
        coffin(m, rng, (0, -0.95, 0.57), rot(0, 0.02, 0.02), lid=0.0)
        sheaf(m, rng, (0.05, -0.55, 1.05), 0.75, V((0.08, 1, 0.02)), n=9)
        for x, y, l_ in ((-0.5, -0.85, True), (0.52, -0.9, False), (0.5, 0.95, True)):
            turned(m, (x, y, 0), [(0.09, 0), (0.02, 0.05), (0.018, 0.75), (0.06, 0.8), (0, 0.8)], IRONC, n=7)
            wax(m, rng, (x, y, 0.8), rng.uniform(0.06, 0.18), 0.035, l_)
        ivy(m, rng, (0.36, 0.3, 0.85), X, 4, (0.3, 0.6), 0.3)
        foot(m, rng, box(0, 0, 0.9, 1.9), 7, (0.25, 0.5))
    else:
        bar(m, rng, [(-0.05, 0.62, -0.2), (0, 0.6, 1.62)], 0.16, 0.16, Y, TIMBER, bow=0.03)
        line(m, [(0.0, 0.7, 1.45), (0.12, 0.6, 1.42), (0.36, 0.3, 1.3), (0.3, 0.02, 1.27), (-0.3, 0.02, 1.25), (-0.36, 0.3, 1.3), (-0.1, 0.6, 1.42), (0.0, 0.7, 1.45)], 0.02, HEMP, 5)
        coffin(m, rng, (0.02, 0.02, 0.03), rot(math.pi / 2 - 0.2, 0.05, 0), open_=True, tint="#8c8276")
        s = M()
        coffin(s, rng, (0, 0, -0.36), ID, tint="#8c8276")
        # only the lid of this one is wanted
        s.faces = [f for f in s.faces if min(s.verts[i].z for i in f[0]) > -0.002]
        into(m, s, (0.75, -1.65, 0.06), rot(0.02, 0.05, 0.45))
        for k in range(16):
            a = rng.uniform(0, 6)
            p = V((rng.gauss(0, 0.25), rng.uniform(-0.75, -0.15), 0.015 + 0.001 * k))
            bar(m, rng, [p, p + flat(a) * rng.uniform(0.15, 0.3)], 0.02, 0.008, UP, "#8c8a70", faces="t")
        lamp(m, rng, (-0.55, -0.35, 0.18), 1.0, True)
        foot(m, rng, box(0.2, -0.3, 1.2, 1.6), 9, (0.25, 0.5))
    return fit(m)


# ================================================================ the crossroads

def strawbody(m, rng, at, k=1.0, shirt="#c4b8a0", head="#d0c0a0", yaw=0.0, legs=True, arms=0.15):
    """A shirt stuffed with straw, hanging by its collar from `at`; a tied sack for a head, bowed."""
    s = M()
    c, sd = C(shirt), rng.uniform(0, 9)
    f = lambda co, n: mulc(c, 0.7 + 0.35 * NO(co, 3, sd) + 0.15 * n.z)  # noqa: E731
    turned(s, (0, 0, -1.05), [(0.2, 0), (0.23, 0.12), (0.2, 0.4), (0.22, 0.65), (0.17, 0.8), (0.07, 0.88)], f, "homespun", 11, bump=0.08, seed=2)
    for sg in (-1, 1):
        q = [V((sg * 0.17, 0, -0.3)), V((sg * (0.27 + arms), -0.02, -0.55)), V((sg * (0.25 + arms), -0.05, -0.85))]
        tube(s, q, [0.075, 0.065, 0.07], "homespun", sides=7, colfn=lambda t, th, co: f(co, V((0, 0, 0.2))))
        for j in range(5):
            bar(s, rng, [q[-1], q[-1] + V((sg * rng.uniform(-0.04, 0.08), rng.uniform(-0.06, 0.06), -rng.uniform(0.1, 0.22)))], 0.018, 0.012, Y, "#8c8a70", faces="tbs")
        if legs:
            q = [V((sg * 0.09, 0, -1.0)), V((sg * 0.1, -0.02, -1.4)), V((sg * 0.09, 0.02, -1.75))]
            tube(s, q, [0.085, 0.075, 0.07], "homespun", sides=7, colfn=lambda t, th, co: mulc(C("#98907f"), 0.8 + 0.3 * NO(co, 3)))
            for j in range(5):
                bar(s, rng, [q[-1], q[-1] + V((rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), -rng.uniform(0.1, 0.22)))], 0.018, 0.012, Y, "#8c8a70", faces="tbs")
    hc = C(head)
    ax = V((0.12, -0.35, 1)).normalized()
    turned(s, (0, -0.02, -0.2), [(0.09, -0.06), (0.06, 0.0), (0.12, 0.06), (0.15, 0.17), (0.13, 0.27), (0.06, 0.32), (0, 0.33)], lambda co, n: mulc(hc, 0.7 + 0.3 * NO(co, 5) + 0.2 * n.z), "homespun", 11, ax, 0.08, 3.0)
    turned(s, (0, -0.02, -0.2), [(0.06, -0.02), (0.08, 0), (0.06, 0.02)], HEMP, "homespun", 8, ax)
    for sx in (-1, 1):
        p = V((0.02 + sx * 0.05, -0.215, -0.09))
        quad(s, [p + V((a, 0.0, b)) for a, b in ((-0.018, -0.012), (0.018, -0.014), (0.016, 0.014), (-0.02, 0.012))], "homespun", PITCH, V((0.1, -1, 0.1)))
    into(m, s, at, RZ(yaw) @ rot(0, 0.05, 0), k)


def gen_gallows(rng, v):
    """The gallows at the crossroads, a three-legged tree. They hanged the harvest on it when they had nobody left: a shirt full of straw, and an empty noose that is not weathered at all."""
    m = M()
    cs = [flat(a) * 1.75 for a in (-math.pi / 2, math.pi / 6, 5 * math.pi / 6)]
    tops = [p * 0.97 + UP * (3.9 + 0.12 * k) for k, p in enumerate(cs)]
    for p, t in zip(cs, tops):
        bar(m, rng, [p - UP * 0.3, t], 0.24, 0.24, p, TIMBER, bow=0.07)
        for k in range(4):
            a = k * 1.57 + 0.4
            stone(m, rng, p + flat(a) * 0.24 + UP * 0.05, (0.17, 0.13, 0.13), RZ(a), None, 0.045)
    for k in range(3):
        a, b = tops[k] + UP * 0.05, tops[(k + 1) % 3] + UP * 0.05
        d = (b - a).normalized()
        bar(m, rng, [a - d * 0.4, b + d * 0.35], 0.2, 0.22, UP, TIMBER, bow=0.06)
        for q, e in ((a, d), (b, -d)):
            bar(m, rng, [q - UP * 0.85, q + e * 0.75 - UP * 0.05], 0.12, 0.12, e.cross(UP), TIMBER)
    # the straw man
    p = tops[0].lerp(tops[1], 0.52) + UP * 0.1
    line(m, [p, p - UP * 0.75], 0.02, HEMP, 5)
    lash_(m, p, (tops[1] - tops[0]), 0.15, 3, 0.018)
    strawbody(m, rng, p - UP * 0.72, 1.05, yaw=0.45)
    # the noose
    p = tops[2].lerp(tops[0], 0.48) + UP * 0.1
    lash_(m, p, (tops[0] - tops[2]), 0.15, 3, 0.02, "#b8ac90")
    c = p - UP * 1.45
    line(m, [p, c + UP * 0.22] , 0.02, "#b8ac90", 6)
    for k in range(5):
        turned(m, c + UP * (0.2 + 0.04 * k), [(0.025, -0.02), (0.042, 0), (0.025, 0.02)], "#b8ac90", n=7)
    line(m, [c + V((math.sin(a) * 0.13, 0.03 * math.sin(a), -math.cos(a) * -0.2 - 0.02)) for a in [k * TAU / 12 for k in range(13)]], 0.019, "#b8ac90", 6)
    # ladder left standing
    a0, a1 = V((-0.75, 0.9, 0)), V((-0.35, 0.35, 3.95))
    sd = V((0.8, 0.6, 0)).normalized() * 0.2
    for sg in (-1, 1):
        pole(m, rng, a0 + sd * sg * 1.15, a1 + sd * sg, 0.035)
    for k in range(10):
        if k != 6:
            q = a0.lerp(a1, (k + 0.7) / 10.4)
            pole(m, rng, q - sd * 1.15, q + sd * 1.15, 0.022, sides=5, segs=1)
    bar(m, rng, [cs[0] + V((-0.3, -0.16, 1.5)), cs[0] + V((0.3, -0.16, 1.53))], 0.34, 0.04, -Y, BOARD)
    relief(m, cs[0] + V((-0.2, -0.185, 1.4)), X, UP, [([(k * 0.06, 0), (k * 0.06 + 0.01, 0.2)], 1) for k in range(4)] + [([(-0.04, 0.05), (0.24, 0.16)], 1.2)] + [([(0.33 + math.cos(a) * 0.06, 0.1 + math.sin(a) * 0.08) for a in [i * TAU / 8 for i in range(9)]], 1)], 0.02, C("#2a2420"), "detail", 0.2)
    wax(m, rng, (0.5, -0.5, 0), 0.07, 0.04, False)
    sheaf(m, rng, (0.75, -0.3, 0.05), 0.55, V((0.9, 0.35, 0.12)), n=7)
    foot(m, rng, [(p.x, p.y) for p in cs], 13)
    warp(m, 0, crooked(0.015, 0.02, 0.03, 1, 0, 0.3))
    return fit(m)


def gen_shrine(rng, v):
    """Wayside shrines. 1: the sheaf on its post under a steep roof, a drawer of small gifts below. 2: a stone needle with a niche; the candles in it are of many years."""
    m, col = M(), rockc(rng, STONE, 0.6)
    if v == 0:
        bar(m, rng, [(0, 0.1, -0.3), (0.0, 0.08, 1.5)], 0.22, 0.2, Y, TIMBER, bow=0.03)
        for sg in (-1, 1):
            bar(m, rng, [(0, 0.08, 0.95), (sg * 0.42, 0.0, 1.42)], 0.1, 0.1, Y, TIMBER)
        bar(m, rng, [(-0.52, 0, 1.47), (0.52, 0, 1.47)], 0.62, 0.07, UP, OLDOAK)
        for x in (-0.46, 0.46):
            bar(m, rng, [(x, 0.05, 1.5), (x, 0.05, 2.45)], 0.42, 0.045, X, BOARD)
        for k in range(4):
            bar(m, rng, [(-0.35 + k * 0.232, 0.27, 1.5), (-0.35 + k * 0.232, 0.27, 2.65)], 0.228, 0.035, Y, BOARD)
        top, _ = gabled(m, rng, -0.5, 0.5, -0.3, 0.3, 2.42, 3.55, (0.14, 0.22), bell=0.08, sag=0.03, tint=SHINGLE, moss=0.75, n=4)
        for k in range(5):
            x = -0.4 + k * 0.2
            if top(x) > 2.5:
                bar(m, rng, [(x, -0.27, 2.42), (x, -0.27, top(x) - 0.02)], 0.195, 0.03, -Y, BOARD)
        relief(m, (0, -0.29, 2.58), X, UP, sign_plough(0.34), 0.035, C("#a49878"), "detail")
        sheaf(m, rng, (0, 0.05, 1.52), 0.85, UP, n=12)
        for x, y, h, l_ in ((-0.32, -0.12, 0.14, True), (0.3, -0.15, 0.1, True), (0.36, 0.0, 0.2, False), (-0.2, -0.2, 0.05, False)):
            wax(m, rng, (x, y, 1.51), h, 0.03, l_)
        loaf(m, rng, (0.12, -0.2, 1.51), 0.06, "#6c5c48")
        for k in range(6):  # small things hung from the shelf: keys, a shoe, a doll
            x = -0.42 + k * 0.168
            ln = rng.uniform(0.1, 0.25)
            line(m, [(x, -0.3, 1.45), (x, -0.31, 1.45 - ln)], 0.005, HEMP, 3)
            if k == 2:
                puppet(m, rng, (x, -0.31, 1.45 - ln - 0.17), 0.2, "#6e4c48")
            elif k % 2:
                line(m, [(x + 0.025 * math.sin(a), -0.31, 1.42 - ln + 0.025 * math.cos(a)) for a in [i * TAU / 6 for i in range(7)]] + [(x, -0.31, 1.3 - ln)], 0.006, "#7c7872", 3)
            else:
                bar(m, rng, [(x, -0.31, 1.45 - ln), (x + 0.01, -0.31, 1.33 - ln)], 0.05, 0.015, Y, BOARD)
        for k in range(5):
            a = k * TAU / 5
            stone(m, rng, V((0, 0.08, 0.05)) + flat(a) * 0.27, (0.17, 0.12, 0.14), RZ(a + 1.57), col, 0.05)
        warp(m, 0, crooked(-0.04, -0.02, 0.02, 0, 0, 0.2))
    else:
        stone(m, rng, (0, 0, 0.05), (0.8, 0.75, 0.14), RZ(0.03), col, 0.05)
        stone(m, rng, (0, 0, 0.27), (0.56, 0.52, 0.12), RZ(-0.02), col, 0.05)
        stone(m, rng, (0, 0, 0.7), (0.36, 0.34, 0.33), ID, col, 0.05)
        stone(m, rng, (0, 0, 1.07), (0.44, 0.42, 0.07), ID, col, 0.03)
        for x in (-0.27, 0.27):
            stone(m, rng, (x, 0.0, 1.48), (0.07, 0.3, 0.36), ID, col, 0.025)
        stone(m, rng, (0, 0.24, 1.48), (0.22, 0.07, 0.36), ID, lambda co, n: mulc(col(co, n), 0.45), 0.02)
        arch_ring(m, rng, (0, -0.02, 1.7), 0.24, 0.0, math.pi, 7, 0.29, 0.07, col)
        stone(m, rng, (0, 0, 2.05), (0.36, 0.33, 0.1), ID, col, 0.03)
        turned(m, (0, 0, 2.12), [(0.42, 0.0), (0.4, 0.07), (0.2, 0.55), (0.1, 1.15), (0.07, 1.4), (0, 1.42)], col, "granite", 4 * 2)
        s = M()
        sheafstone(s, rng, 0.36, col)
        into(m, s, (0, 0, 3.46), rot(0, 0.1, 0))
        relief(m, (0, -0.345, 0.45), X, UP, sign_sheaf(0.5, 2), 0.045, col)
        for x, y, h, l_ in ((-0.12, -0.05, 0.16, True), (0.05, 0.05, 0.24, True), (0.14, -0.1, 0.08, False), (-0.02, -0.16, 0.06, False), (-0.16, 0.08, 0.1, False)):
            wax(m, rng, (x, y, 1.13), h, 0.045, l_)
        for x, z in ((-0.15, 1.02), (0.06, 1.0), (0.18, 1.02)):  # old wax run over the sill
            tube(m, [V((x, -0.4, z + 0.13)), V((x, -0.435, z + 0.04)), V((x + 0.01, -0.43, z - 0.12))], [0.03, 0.028, 0.008], "detail", sides=5, colfn=lambda f, th, co: C("#a89e84"))
        for x, y in ((-0.6, -0.55), (-0.45, -0.62), (0.55, -0.5)):
            wax(m, rng, (x, y, 0.19), rng.uniform(0.04, 0.1), 0.045, False)
        gourd(m, rng, (0.62, -0.35, 0.17), 0.12, P.PUMPKIN[2])
        warp(m, 0, crooked(0.05, 0.015, 0.0, 0, 0, 0.2))
        ivy(m, rng, (0.36, 0.1, 1.0), X, 8, (0.35, 0.7), 0.25)
        ivy(m, rng, (0.0, 0.32, 1.6), Y, 6, (0.35, 0.7), 0.25)
    foot(m, rng, box(0, 0, 1.0, 0.9), 9, (0.25, 0.55))
    return fit(m)


def finger(m, rng, at, a, ln=0.85, w=0.2, tint=BOARD, tilt=0.0, marks=3):
    """A pointing board on a post: from `at` in the direction a."""
    d = (flat(a) + UP * tilt).normalized()
    n = d.cross(UP).normalized()
    at = V(at)
    f = wood(rng, tint, 0.35)
    o = [(-0.16, -w / 2), (ln * 0.78, -w / 2), (ln, 0), (ln * 0.78, w / 2), (-0.16, w / 2)]
    up = n.cross(d).normalized()
    up = up if up.z > 0 else -up
    P_ = lambda q, s: at + d * q[0] + up * q[1] + n * s * 0.02  # noqa: E731
    st = rng.randrange(5) * 0.2
    for s in (-1, 1):
        for tri in ((0, 1, 3, 4), (1, 2, 3)):
            p = [P_(o[i], s) for i in tri]
            quad(m, p, "planks", [f(q, n * s) for q in p], n * s, [(st + 0.02 + 0.16 * (o[i][1] / w + 0.5), o[i][0] / 1.6) for i in tri])
        x = 0.1
        for k in range(marks):
            sg = 1 if (d.cross(up)).dot(n * s) < 0 else -1
            rr = [([(math.cos(b) * 0.035, math.sin(b) * 0.05) for b in [rng.uniform(0, 3) + i * 0.7 for i in range(1, 6)]], 1), ([(-0.03, -0.05 if k % 2 else 0.05), (0.035, -0.045 if k % 2 else 0.05)], 1)]
            relief(m, P_((x, 0), s * 1.1), (d if up.cross(n * s).dot(d) > 0 else -d), up, rr, 0.016, C("#2a2622"), "detail", 0.2)
            x += 0.15
    for i in range(5):
        a_, b_ = o[i], o[(i + 1) % 5]
        c = up * ((a_[1] + b_[1]) / 2) + d * ((a_[0] + b_[0]) / 2 - ln / 2) * 0.3
        p = [P_(a_, -1), P_(b_, -1), P_(b_, 1), P_(a_, 1)]
        quad(m, p, "planks", [mulc(f(q, up), 0.75) for q in p], c, [(st + 0.02, 0), (st + 0.02, 0.4), (st + 0.05, 0.4), (st + 0.05, 0)])


def gen_crosssign(rng, v):
    """1: a crooked post with five fingers, a crow's nest of nails and names. 2: every arm points the same way: into the fog. 3: a milestone with a carved hand, and a sheaf laid on it."""
    m, col = M(), rockc(rng, STONE, 0.6)
    if v == 0:
        pts = [V((0, 0, -0.3)), V((0.06, 0, 0.8)), V((-0.05, 0.02, 1.7)), V((0.08, 0, 2.5)), V((0.03, 0, 3.15))]
        f = wood(rng, OLDOAK, 0.4)
        tube(m, pts, [0.12, 0.1, 0.09, 0.075, 0.06], "planks", sides=8, tex_w=9, colfn=lambda t, th, co: f(co, V((0, 0, 0))), cap1="flat", cap_mat="planks")
        for z, a, ln, t, tint in ((2.85, 0.2, 0.95, 0.05, BOARD), (2.55, 2.7, 0.85, -0.12, "#747a74"), (2.25, -1.2, 0.8, 0.04, BOARD), (1.95, 0.6, 0.75, -0.3, "#7c6a60"), (1.68, 3.6, 0.8, 0.08, BOARD)):
            p, _ = point_on(pts, (z + 0.3) / 3.45)
            finger(m, rng, V((p.x, p.y, z)) + flat(a) * 0.08, a, ln, rng.uniform(0.17, 0.23), tint, t, 4)
        turned(m, (0.03, 0, 3.12), [(0.1, 0), (0.12, 0.04), (0.03, 0.2), (0, 0.22)], OLDOAK, "planks", 7)
        lamp(m, rng, (-0.22, -0.18, 1.2), 0.9, False, 0.1)
        line(m, [(0, -0.05, 1.6), (-0.22, -0.18, 1.54)], 0.013, IRONC, 4)
        P.ribbon(m, rng, (0.05, -0.05, 2.7), 0.6, 0.07, "#6e4440")
        P.ribbon(m, rng, (0.05, -0.05, 1.45), 0.4, 0.06, "#7c6c80")
    elif v == 1:
        bar(m, rng, [(0, 0, -0.3), (0.12, 0, 2.7)], (0.2, 0.15), (0.2, 0.15), Y, TIMBER, bow=0.05)
        for k, (z, ln) in enumerate(((2.55, 0.95), (2.28, 1.1), (2.02, 0.85), (1.76, 1.0), (1.5, 0.9))):
            finger(m, rng, (0.1 * z / 2.7 + 0.02, -0.11 - 0.02 * (k % 2), z), -0.12 + 0.05 * math.sin(k * 2.1), ln, 0.21, (BOARD, "#747a74", "#7c6a60")[k % 3], -0.03 * k + 0.04, 0 if k == 3 else 4)
        for k in range(3):  # where the other arms were
            z = 2.4 - k * 0.35
            quad(m, [(0.05 - 0.13 + 0.03 * k, -0.105, z), (0.03 + 0.03 * k, -0.105, z), (0.03 + 0.03 * k, -0.105, z + 0.16), (0.05 - 0.13 + 0.03 * k, -0.105, z + 0.16)], "planks", C("#b0a698"), -Y)
        bar(m, rng, [(-0.75, -0.35, 0.02), (0.05, -0.55, 0.035)], 0.2, 0.035, UP, BOARD)
        bar(m, rng, [(-0.55, -0.75, 0.05), (-0.9, 0.0, 0.05)], 0.19, 0.035, UP, "#747a74")
        lamp(m, rng, (0.78, -0.13, 1.1), 1.0, True, 0.1)
        for k in range(4):
            stone(m, rng, flat(k * 1.57 + 0.5) * 0.2 + UP * 0.05, (0.16, 0.13, 0.15), RZ(k), col, 0.05)
    else:
        headstone(m, rng, 0.72, 1.15, 0.34, "round", (0, 0, 0), rot(0.08, -0.07, 0.04), col, None, 0)
        f = lambda co, n: col(co, n)  # noqa: E731
        s = M()
        relief(s, (-0.02, 0, 0.72), X, UP, [([(-0.24, -0.02), (-0.02, -0.02)], 4.2), ([(-0.02, 0.05), (0.27, 0.05)], 1.5), ([(-0.02, 0.0), (0.1, -0.01)], 1.4), ([(-0.02, -0.05), (0.09, -0.055)], 1.4), ([(-0.03, -0.1), (0.07, -0.1)], 1.3), ([(-0.12, 0.05), (0.0, 0.13)], 1.4)], 0.042, f)
        relief(s, (-0.18, 0, 0.3), X, UP, [([(k * 0.09, 0), (k * 0.09 + 0.01, 0.17)], 1) for k in range(5)], 0.03, f)
        into(m, s, (0, -0.175, 0.0), rot(0.08, -0.07, 0.04))
        s = M()
        sheaf(s, rng, (0, 0, 0), 0.6, UP, n=8)
        into(m, s, (-0.3, -0.38, 0.06), rot(1.4, 0, 1.2))
        stone(m, rng, (0.55, 0.12, 0.06), (0.2, 0.17, 0.15), RZ(0.7), col, 0.05)
        stone(m, rng, (-0.52, 0.2, 0.04), (0.16, 0.14, 0.12), RZ(0.2), col, 0.05)
        wax(m, rng, (0.32, -0.32, 0), 0.08, 0.04, True)
        ivy(m, rng, (0.2, 0.2, 0.8), Y, 7, (0.35, 0.65), 0.2)
    foot(m, rng, box(0, 0, 0.6, 0.5), 8, (0.25, 0.55))
    return fit(m)


def gen_cage(rng, v):
    """The iron cage by the road. Whoever sat in it has gone, but the coat still sits; a wren has built in the hood."""
    m = M()
    bar(m, rng, [(-0.95, 0, -0.35), (-0.88, 0, 4.0)], 0.26, 0.26, Y, TIMBER, bow=0.06)
    bar(m, rng, [(-1.3, 0, 3.72), (0.95, 0, 3.95)], 0.19, 0.22, UP, TIMBER, bow=0.03)
    bar(m, rng, [(-0.9, 0, 2.75), (-0.05, 0, 3.75)], 0.14, 0.14, Y, TIMBER)
    c = V((0.6, 0, 0))
    s = M()
    # chain
    for k in range(5):
        z = 3.78 - k * 0.14
        r_ = RZ(k * math.pi / 2)
        line(s, [V((0, 0, z)) + r_ @ V((math.sin(a) * 0.045, 0, math.cos(a) * 0.085)) for a in [i * TAU / 7 for i in range(8)]], 0.016, IRONC, 4, "metal_rust")
    z0, z1, R_ = 1.15, 2.85, 0.47
    prof = [(0.0, 3.2), (0.18, 3.13), (0.38, 2.98), (R_, 2.75), (R_, 1.4), (0.42, 1.2), (0.0, 1.12)]
    n = 10
    for k in range(n):
        a = k * TAU / n + 0.15
        if k == 2:  # bent open
            line(s, [flat(a) * 0.38 + UP * 2.98, flat(a) * 0.62 + UP * 2.4, flat(a + 0.35) * 0.72 + UP * 2.0], 0.017, IRONC, 4, "metal_rust")
            continue
        line(s, [flat(a) * r + UP * z for r, z in prof], 0.016, IRONC, 4, "metal_rust")
    for z, r in ((2.75, R_), (2.1, R_ + 0.005), (1.4, R_)):
        for k in range(n):
            if k == 1 and z == 2.1 or k == 2 and z == 2.1:
                continue
            a, b = [flat((k + j) * TAU / n + 0.15) * r * 1.02 + UP * z for j in (0, 1)]
            bar(s, rng, [a, b], 0.05, 0.016, (a + b) / 2 - UP * z, col=lambda co, nn: mulc(mixc(C(IRONC), C("#5c3c2c"), 0.5), 0.9), mat="metal_rust", faces="tbs")
    turned(s, (0, 0, 1.17), [(0, 0), (0.4, 0.02), (0.42, 0.05), (0, 0.06)], lambda co, nn: mulc(C(DARK), 0.8 + 0.3 * NO(co, 4)), "planks", 10)
    # the coat, sitting
    cc, sd = C("#8c867a"), 3.1
    f = lambda co, nn: mulc(cc, 0.65 + 0.4 * NO(co, 3, sd) + 0.2 * nn.z)  # noqa: E731
    turned(s, (0, 0.06, 1.24), [(0.3, 0), (0.31, 0.12), (0.2, 0.35), (0.2, 0.62), (0.13, 0.75), (0.08, 0.8), (0.0, 0.76)], f, "homespun", 12, V((0.05, -0.05, 1)).normalized(), 0.12, 1.0)
    for sg in (-1, 1):
        q = [V((sg * 0.15, 0.03, 1.92)), V((sg * 0.26, -0.03, 1.62)), V((sg * 0.12, -0.25, 1.42))]
        tube(s, q, [0.075, 0.07, 0.08], "homespun", sides=7, colfn=lambda t, th, co: f(co, V((0, 0, 0.2))))
    turned(s, (0.01, 0.0, 1.98), [(0.11, -0.04), (0.15, 0.05), (0.16, 0.15), (0.13, 0.25), (0.05, 0.31), (0, 0.315)], f, "homespun", 12, V((0.05, -0.3, 1)).normalized(), 0.08, 2.0)
    turned(s, (0.01, -0.125, 2.09), [(0.09, 0.0), (0.0, -0.01)], PITCH, "homespun", 9, V((0, -1, -0.12)).normalized())
    for k in range(12):  # the nest
        a = k * 0.9
        bar(s, rng, [V((0.01 + math.cos(a) * 0.09, -0.16, 2.06 + math.sin(a) * 0.05)), V((0.01 + math.cos(a + 1.3) * 0.1, -0.175, 2.05 + math.sin(a + 1.3) * 0.055))], 0.014, 0.012, Y, "#8c8468", faces="tbs")
    s2 = M()
    into(s2, s, (0, 0, -3.8))
    into(m, s2, c + UP * 3.82, rot(0.0, -0.06, 0.2))
    bar(m, rng, [(-1.02, -0.17, 1.6), (-0.72, -0.17, 1.63)], 0.3, 0.035, -Y, BOARD)
    relief(m, (-0.88, -0.19, 1.5), X, UP, sign_plough(0.2), 0.018, C("#2a2420"), "detail", 0.2)
    for k in range(5):
        a = k * TAU / 5
        stone(m, rng, V((-0.94, 0, 0.06)) + flat(a) * 0.27, (0.18, 0.14, 0.15), RZ(a + 1.57), None, 0.05)
    wax(m, rng, (0.45, -0.3, 0), 0.06, 0.04, False)
    sheaf(m, rng, (0.55, -0.25, 0.06), 0.45, V((1, -0.3, 0.1)), n=6)
    foot(m, rng, box(-0.9, 0, 0.6, 0.6), 8, (0.3, 0.6))
    warp(m, 0, crooked(-0.02, 0.02, 0.0, 0, 0, 0))
    return fit(m)


SETS = [("thorpe_house", gen_house, 4), ("thorpe_inn", gen_inn, 1), ("thorpe_smithy", gen_smithy, 1), ("thorpe_shop", gen_shop, 2), ("thorpe_stall", gen_stall, 2), ("thorpe_well", gen_well, 1),
        ("thorpe_harvestpole", gen_harvestpole, 1), ("thorpe_feast", gen_feast, 2), ("thorpe_lamp", gen_lamp, 3), ("thorpe_sign", gen_sign, 3), ("thorpe_notice", gen_notice, 1), ("thorpe_bridge", gen_bridge, 2),
        ("thorpe_steps", gen_steps, 1), ("thorpe_statue", gen_statue, 1),
        ("kirk_church", gen_church, 1), ("kirk_ruin", gen_kirkruin, 2), ("kirk_wall", gen_kirkwall, 3), ("kirk_lychgate", gen_lychgate, 1), ("kirk_bell", gen_kirkbell, 1), ("kirk_altar", gen_altar, 1),
        ("kirk_pew", gen_pew, 2), ("kirk_font", gen_font, 1),
        ("grave_stone", gen_gravestone, 6), ("grave_cross", gen_gravecross, 4), ("grave_mound", gen_mound, 3), ("grave_open", gen_open, 2), ("grave_angel", gen_angel, 2), ("grave_crypt", gen_crypt, 2),
        ("grave_fence", gen_gravefence, 3), ("grave_lantern", gen_gravelantern, 2), ("grave_coffin", gen_coffin, 2),
        ("cross_gallows", gen_gallows, 1), ("cross_shrine", gen_shrine, 2), ("cross_sign", gen_crosssign, 3), ("cross_cage", gen_cage, 1)]
if __name__ == "__main__":
    P.run(SETS)

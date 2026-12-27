"""Chests of the Gloamfields (5) and the raw things its fields, beasts and people leave (42). Plain farm country: honest materials, a little dread.
Chests: two nodes, `Body` and `Lid`, the Lid's origin on its hinge, as in treasure3d.py -> assets/source_models/chests/<id>.gltf
Raw things as they lie on the ground -> assets/source_models/items/<id>.gltf. A picture or a model of the forest or the lakes is never written over.

  tools/blender/blend.sh tools/blender/gloam_items.py [only=farm_chest,bog_iron]   (see docs/gloam/GLOAM_PLAN.md)"""
import json
import math
import os
import random
import shutil
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import bpy  # noqa: E402
import items3d as I  # noqa: E402
import stations3d as ST  # noqa: E402
import treasure3d as TR  # noqa: E402
import gloam as P  # noqa: E402
import gloam_fields as F  # noqa: E402
import gloam_gather as GG  # noqa: E402
from gloam import *  # noqa: E402,F401,F403
from gloam import C, GREEN, M, PUMPKIN, UP, W, X, Y, R  # noqa: E402
from gloam_gather import frame, nz, plate, trumpet  # noqa: E402
from items3d import lathe  # noqa: E402
from mathutils import Matrix, Vector, noise  # noqa: E402
from stations3d import beam  # noqa: E402
from treasure3d import arch, arch_band, arch_end, boards, box, merge, normals2, put  # noqa: E402

V = Vector
N = lambda p, k=1.0, s=0.0: noise.noise(V(p) * k + V((s, s * 0.7, s * 0.3)))  # noqa: E731
CORD, RED, BLUE = "#7c7462", GREEN("#6c2c28"), GREEN("#48586a")
SIGN = "OATHLESS gloam_items"  # written into every model made here: only such a one may be written over
W.MATERIALS["fur"] = ("cr_fur", False)
W.MATERIALS["wool"] = ("wool_curl", False)


def settle(m):
    """Bone, horn, hair and cloth in deeper tones (the plain `detail` picture is almost white), sawn ends weathered."""
    m.faces = [(f[0], f[1], tuple(tuple(0.8 * max(0.0, k) ** 1.25 for k in c[:3]) for c in f[2]), f[3], f[4]) if f[3] in ("detail", "fur", "wool") or f[3].startswith("gloss_") else f for f in m.faces]
    m.faces = [(f[0], f[1], tuple((c[0] * 0.42, c[1] * 0.55, c[2] * 0.7) for c in f[2]), f[3], f[4]) if f[3] == "wood_end" else f for f in m.faces]
    P.bake_look(m)
    return m


def quad(m, pts, n, col, mat="detail"):
    n = V(n)
    if (pts[1] - pts[0]).cross(pts[2] - pts[0]).dot(n) < 0:
        pts = pts[::-1]
    m.face([m.v(p) for p in pts], [(0, 0), (0.2, 0), (0.2, 0.2), (0, 0.2)], [C(col) if isinstance(col, str) else col] * 4, mat, [n] * 4)


def line(m, pts, r=0.02, col=CORD, sides=5, smooth=0):
    c = C(col)
    if smooth:
        p = [V(q) for q in pts]
        p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
        pts = [0.5 * (2 * b + (c_ - a) * t + (2 * a - 5 * b + 4 * c_ - d) * t * t + (3 * b - a - 3 * c_ + d) * t ** 3) for a, b, c_, d in zip(p, p[1:], p[2:], p[3:]) for t in [k / smooth for k in range(smooth)]] + [p[-2]]
    tube(m, [V(p) for p in pts], [r] * len(pts), "detail", sides=sides, colfn=lambda f, th, co: mulc(c, 0.8 + 0.25 * math.sin(f * 160 + th * 2)))


def shade(col, k=0.3, f=14, s=0.0):
    c = C(col) if isinstance(col, str) else col
    return lambda co, n: mulc(c, 0.72 + 0.28 * max(0, n.z) + k * N(co, f, s))


def ore(m, rng, tint, stain, make, n=16, size=(0.145, 0.115, 0.1), at=(0, 0, 0), gap=0.034):
    """A lump of mother rock with make(at, normal) set into it."""
    s = rng.uniform(0, 50)
    bm = W.rock_bm(rng, size, cuts=6, roughness=0.05, subdiv=3)
    bmesh.ops.translate(bm, verts=bm.verts, vec=at)
    bm.normal_update()
    a, b = C(tint), C(stain)
    m.add_bm(bm, "greystone", box_uv(0.6), lambda co, n_: mulc(mixc(a, b, smooth01(N(co, 14, s) * 2 + 0.4)), 0.8 + 0.25 * max(0, n_.z)), sharp=0.5)
    faces = [(p.calc_center_median() + UP * 0.07, p.normal.copy(), p.calc_area()) for p in bm.faces]
    bm.free()
    for p, nn, _ in R.seats(rng, faces, n, gap, lambda c, n_: 0.4 + max(0, n_.z)):
        make(p - UP * 0.07, nn)


def stalks(m, rng, n, L_, spread, lift, cols, r=0.0038, waist=0.036, fan=1.0, x0=-0.2):
    """Straws through a waist at x = 0; returns their upper ends with directions."""
    out = []
    for k in range(n):
        a, q = rng.uniform(0, math.tau), math.sqrt(rng.random())
        o = V((0, math.cos(a) * q, math.sin(a) * q))
        e = L_ * rng.uniform(0.85, 1.1)
        pts = [V((x0 + rng.uniform(-0.03, 0.03), 0, lift)) + o * waist * 1.75, V((0, 0, lift)) + o * waist, V((e * 0.55, 0, lift)) + o * (waist + spread * 0.4 * fan), V((e, 0, lift + 0.01)) + o * (waist + spread * fan)]
        for p in pts:
            p.z = max(p.z, 0.006)
        c = mulc(C(rng.choice(cols)), rng.uniform(0.85, 1.1))
        tube(m, pts, [r, r * 0.95, r * 0.8, r * 0.6], "detail", sides=3, colfn=lambda f, th, co: mulc(c, 0.62 + 0.45 * f))
        out.append((pts[-1], (pts[-1] - pts[-2]).normalized(), c))
    return out


def folded(m, rng, col, inner, w=0.34, d=0.24, layers=3, hair=0.028, locks=420, thick=0.016, pattern=None, tie="#8c8878", wide=0.42, fringe=1.0):
    """A skin folded flat, hair outside, and tied."""
    prof = []
    gap = thick * 1.75
    for k in range(layers):
        z = 0.012 + k * gap
        ys = [-d / 2, -d / 6, d / 6, d / 2]
        prof += [(y, z + 0.003 * math.sin(y * 40 + k)) for y in (ys if k % 2 == 0 else ys[::-1])]
        if k < layers - 1:
            prof.append(((d / 2 + 0.014) * (1 if k % 2 == 0 else -1), z + gap / 2))
    TR.ribbon(m, prof, w, thick, "fur", lambda p: mulc(pattern(p.x, p.y) if pattern else col, (0.5 if fringe else 0.72) + 0.2 * N(p, 10)), lambda p: mulc(inner, 0.9 + 0.2 * N(p, 10)), 0.03, 8)
    grey = lambda c: mixc(c, [sum(c[:3]) / 3 * q for q in (0.95, 1.0, 1.06)], 0.8)  # noqa: E731
    m.faces = [(f[0], f[1], tuple(grey(c) for c in f[2]), f[3], f[4]) for f in m.faces]
    top = 0.012 + (layers - 1) * gap + thick * 0.5
    done = 0
    while done < locks:
        x, y = rng.uniform(-w / 2, w / 2), rng.uniform(-d / 2, d / 2 + 0.01)
        edge = max(abs(x) / (w / 2), abs(y) / (d / 2))
        c = pattern(x, y) if pattern else col
        n = (UP + V((x, y, 0)) * 3 * edge ** 6).normalized()
        dd = V((0.25 * x, -1, 0)) + V((rng.gauss(0, 0.25), 0, 0))
        dd = dd - n * dd.dot(n) + n * 0.16
        L_ = hair * rng.uniform(0.75, 1.25)
        c = mulc(c, 0.62 * rng.uniform(0.75, 1.2))
        I.lock(m, V((x, y, top + 0.002)), dd, n, L_, L_ * wide, mulc(c, 0.55), c, mulc(c, 1.35))
        done += 1
    for k in range(int(locks // 4 * fringe)):  # over the folded edges
        x, z = rng.uniform(-w / 2, w / 2), rng.uniform(0.012, top)
        c = mulc(pattern(x, -d / 2) if pattern else col, 0.55 * rng.uniform(0.7, 1.1))
        z = max(z, hair * 0.75)
        I.lock(m, V((x, -d / 2 - 0.008, z)), V((rng.gauss(0, 0.3), -0.06, -1)), -Y, hair * 0.7, hair * 0.4, mulc(c, 0.5), c, mulc(c, 1.3))
    for x in (-w * 0.27, w * 0.27):
        line(m, [(x, -d / 2 - 0.018, 0.004), (x, -d / 2 - 0.02, top - 0.012), (x, -d / 2 + 0.02, top + 0.016), (x, 0, top + 0.012), (x, d / 2 - 0.01, top + 0.016), (x, d / 2 + 0.02, top - 0.015), (x, d / 2 + 0.018, 0.004)], 0.0065, tie, 5)
        R.ball(m, V((x, -0.02, top + 0.02)), 0.012, C(tie), squash=0.7, sub=1)
    return top


def hank(m, rng, n, pts, spread, r, cols, mat="detail", fray=1.0):
    """A thick lock of long hair along points."""
    pts = [V(p) for p in pts]
    k = len(pts) - 1
    for _ in range(n):
        a, q = rng.uniform(0, math.tau), math.sqrt(rng.random())
        c = mulc(C(rng.choice(cols)), rng.uniform(0.75, 1.15))
        w = rng.uniform(0, 6)
        out = []
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, k)] - pts[max(i - 1, 0)]).normalized()
            u = t.cross(UP).normalized()
            s = spread * (0.35 + 0.75 * (i / k) ** 0.8 + (0.35 if i == 0 else 0)) * (1 + (0.7 * fray if i == k else 0))
            o = u * math.cos(a + i * 0.12) * q * s * 1.35 + UP * math.sin(a + i * 0.12) * q * s * 0.6
            z = p + o + u * 0.006 * math.sin(i * 1.4 + w)
            z.z = max(0.004, z.z)
            out.append(z)
        tube(m, out, [r * (0.7 if i == 0 else 1) * (1 - 0.85 * (i / k) ** 3) for i in range(k + 1)], mat, sides=3, colfn=lambda f, th, co: mulc(c, 0.6 + 0.6 * f))


def horn(m, pts, r0, dark, light, rings=0, mat="gloss_horn", flat=1.0, tipfrom=0.55, sides=10, bump=0.16):
    """A horn through points: ringed at the base, polished to the tip."""
    pts = [V(p) for p in pts]
    fine = []
    for a, b, c, d in zip([pts[0] * 2 - pts[1]] + pts, pts, pts[1:], pts[2:] + [pts[-1] * 2 - pts[-2]]):
        for t in (0, 0.25, 0.5, 0.75) if not rings else [i / 6 for i in range(6)]:
            fine.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    fine.append(pts[-1])
    n = len(fine) - 1
    a, b = C(dark), C(light)
    rad = [r0 * (1 - (i / n) ** 1.35 * 0.97) * (1 + (bump if i % 2 else 0) * (1 if i / n < 0.72 and rings else 0)) for i in range(n + 1)]
    tube(m, fine, rad, mat, sides=sides, colfn=lambda f, th, co: mulc(mixc(b, a, smooth01((f - tipfrom) * 3)), 0.82 + 0.3 * N(co, 22) + (0.14 * math.cos(f * n * math.pi) if rings and f < 0.72 else 0)), rfn=lambda i, th: 1 - (1 - flat) * abs(math.sin(th)), cap0="flat", cap_mat="detail")
    return fine


def stud(m, p, d, r=0.012, col="#5c5854", mat="metal_iron"):
    d = V(d).normalized()
    lathe(m, V(p), [(r * 1.15, -0.002), (r, r * 0.35), (r * 0.6, r * 0.75), (0, r * 0.9)], lambda co, n: mulc(C(col), 0.8 + 0.3 * max(0, n.z)), mat, n=8, axis=d)


def lining(m, w, d, z0, z1, col="#1c140e"):
    """Walls seen from inside, dark towards the bottom."""
    c = C(col)
    for (a, b, n) in (((-w, -d), (w, -d), Y), ((w, -d), (w, d), -X), ((w, d), (-w, d), -Y), ((-w, d), (-w, -d), X)):
        q = [V((*a, z0)), V((*b, z0)), V((*b, z1)), V((*a, z1))]
        if (q[1] - q[0]).cross(q[2] - q[0]).dot(n) < 0:
            q = q[::-1]
        m.face([m.v(p) for p in q], [(0, 0), (0.2, 0), (0.2, 0.2), (0, 0.2)], [mulc(c, 0.5 if p.z < (z0 + z1) / 2 else 1.6) for p in q], "detail", [n] * 4)
    quad(m, [V((-w, -d, z0)), V((w, -d, z0)), V((w, d, z0)), V((-w, d, z0))], UP, mulc(c, 0.5))


def bunch(m, rng, n, ln, tones, tie=CORD, spread=0.06, r=0.0045):
    """Cut stems lying together, tied at x = -0.1; returns their upper ends."""
    out = []
    for k in range(n):
        a, q = rng.uniform(0, math.tau), math.sqrt(rng.random())
        o = V((0, math.cos(a) * q, abs(math.sin(a)) * q))
        e = ln * rng.uniform(0.8, 1.08)
        pts = [V((-0.22 + rng.uniform(-0.02, 0.02), o.y * 0.04, 0.012 + o.z * 0.035)), V((-0.1, o.y * 0.018, 0.018 + o.z * 0.022)), V((e * 0.45, o.y * spread * 0.7, 0.03 + o.z * spread * 0.6)), V((e, o.y * spread * 1.5, 0.028 + o.z * spread))]
        c = mulc(C(rng.choice(tones)), rng.uniform(0.85, 1.1))
        tube(m, pts, [r, r, r * 0.8, r * 0.5], "detail", sides=4, colfn=lambda f, th, co: mulc(c, 0.7 + 0.4 * f), cap0="flat", cap_mat="detail")
        out.append(pts)
    I.cord(m, (-0.1, 0, 0.026), X, 0.028, 3, 0.0058, tie)
    return out


def leaves_on(m, rng, pts, n, cell, ln, w, lo, hi, t0=0.35, bend=0.5):
    a, b = V(pts[1]), V(pts[3])
    for k in range(n):
        t = t0 + (1 - t0) * k / n
        p = a.lerp(V(pts[2]), t * 2) if t < 0.5 else V(pts[2]).lerp(b, t * 2 - 1)
        s = 1 if k % 2 else -1
        R.blade(m, p, V((0.8, s * 0.8, rng.uniform(-0.05, 0.6))), UP, ln * (1.1 - 0.5 * t) * rng.uniform(0.8, 1.15), w * (1.1 - 0.4 * t), cell, C(lo), mulc(C(hi), rng.uniform(0.9, 1.1)), bend=bend, segs=2)


def feather_(m, rng, at, yaw, ln, c0, c1):
    """A vane of barbs either side of a bowed quill, with a split or two."""
    r3 = rot(z=yaw)
    q = lambda t, s=0.0, h=0.0: at + r3 @ V((ln * t, s + 0.1 * ln * math.sin(t * 2.2) * 0.4, h + 0.09 * ln * max(0.0, math.sin(math.pi * t)) ** 1.2 * 0.7))  # noqa: E731
    tube(m, [q(t) for t in (0, 0.15, 0.4, 0.7, 0.98)], [0.0042, 0.004, 0.003, 0.002, 0.0008], "gloss_horn", sides=5, colfn=lambda f, th, co: GREEN("#8c8880"))
    n = 30
    for s in (-1, 1):
        wd = 0.135 if s > 0 else 0.085
        for k in range(n):
            t = 0.17 + 0.8 * k / n
            w = ln * wd * math.sin(min(1.0, (t - 0.13) * 3.2) * math.pi / 2) * (1 - max(0, t - 0.72) / 0.3) ** 0.6
            gap = 0.3 if k in ((8, 19) if s > 0 else (14,)) else 1.0
            dt = 0.8 / n
            sw = w / ln * 0.75
            p = [q(t), q(t + dt * (0.45 + 0.5 * gap)), q(t + dt * (0.4 + 0.5 * gap) + sw, s * w, 0.006), q(t + sw, s * w, 0.006)]
            c = mixc(c0, c1, smooth01(1.2 - t * 3.0) * 0.8 + 0.7 * smooth01(t * 9 - 7.4))
            c = mulc(c, 0.9 + 0.16 * (k % 2))
            for sg in (1, -1):
                f, cc = p, [mulc(c, 1.15), mulc(c, 1.15), mulc(c, 0.85), mulc(c, 0.85)]
                nn = (f[1] - f[0]).cross(f[2] - f[0]).normalized()
                if nn.z * sg < 0:
                    f, cc, nn = f[::-1], cc[::-1], -nn
                m.face([m.v(v) for v in f], [(v.x, v.y) for v in f], cc, "detail", [(UP * sg + nn * 0.4).normalized()] * 4)


def handle(m, x, z, half=0.09, out=0.05, drop=0.05, col="#5c5854", mat="metal_iron", r=0.011):
    s = 1 if x > 0 else -1
    tube(m, [V((x + s * out * math.sin(math.pi * k / 7), -half + 2 * half * k / 7, z - drop * math.sin(math.pi * k / 7))) for k in range(8)], [r] * 8, mat, sides=6, colfn=lambda f, th, co: C(col))
    for y in (-half, half):
        stud(m, (x, y, z), X * s, r * 1.5, col, mat)


def metal(col, dark="#4c3428", k=0.7):
    a, b = GREEN(col), GREEN(dark)
    return lambda co, n: mulc(mixc(a, b, k * smooth01(N(co, 10, 3) * 2.0 + 0.2)), 0.72 + 0.38 * max(0, n.z))


# ================================================================ stones and earths

def knob(m, at, r, mat, col, k=0.3, f=1.8, s=0.0, squash=0.8, sub=2, sharp=40, uv=0.4):
    """A lump with a noisy skin, sitting on the ground."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    for p in bm.verts:
        d = p.co.normalized()
        q = r * (1 + k * nz(d, f, s) + k * 0.4 * nz(d, f * 2.7, s))
        p.co = V((at[0] + d.x * q, at[1] + d.y * q, max(at[2] + d.z * q * squash, 0.0)))
    bm.normal_update()
    m.add_bm(bm, mat, box_uv(uv), col, sharp=math.radians(sharp))
    bm.free()


def bog_iron(m, rng):
    """Three knobbly rust lumps out of the peat."""
    a, b, c = GREEN("#5e4035"), GREEN("#2a201d"), GREEN("#745844")
    for at, r, s in (((-0.05, 0.02, 0.08), 0.12, 1), ((0.12, -0.05, 0.05), 0.08, 5), ((0.05, 0.13, 0.045), 0.065, 9), ((-0.13, -0.11, 0.03), 0.045, 3)):
        knob(m, at, r, "gloss_clay", lambda co, n, s=s: mulc(mixc(mixc(a, c, smooth01(n.z)), b, smooth01(0.4 + nz(co, 20, s) * 2)), 0.75 + 0.35 * max(0, n.z)), 0.32, 2.2, s, 0.75, 3 if r > 0.06 else 2, 180)


def lead_ore(m, rng):
    """Grey stone with a nest of dull bright cubes."""
    lo, hi = GREEN("#2c3138"), GREEN("#7c8692")

    def cube(p, n):
        q = frame(n + rand_unit(rng) * 0.3, rng.uniform(0, 1.5))
        s = rng.uniform(0.013, 0.027)
        for o, k in (((0, 0, 0.3), 1), ((0.8, 0.5, 0.6), 0.6)):
            GG.block(m, rng, p + q @ V(o) * s, q, V((s, s, s)) * k, "metal_galena", lambda co, nn: mixc(lo, hi, smooth01(0.35 + 0.65 * nn.z)), 0.04, 0.08)
    ore(m, rng, "#a09c94", "#c4c0b8", cube, 9, (0.17, 0.14, 0.12), gap=0.06)


def slate(m, rng):
    """Split leaves of roof slate in a slipped pile, one leaning on the others."""
    for k in range(6):
        g = rng.uniform(0.8, 1.2)
        plate(m, rng, (0.012 * math.sin(k * 2.2), 0.014 * math.cos(k * 1.7), 0.01 + 0.0175 * k), Matrix.Rotation(k * 0.23 + 0.1, 3, "Z"), 0.19 - 0.014 * k, 0.135 - 0.007 * k, 0.0125, "greystone", lambda co, n, g=g: mulc(GREEN("#6c7e90"), g * (0.7 + 0.35 * max(0, n.z) + 0.2 * nz(co, 9))), 8, 0.5)
    plate(m, rng, (0.17, -0.11, 0.062), frame(V((0.7, -0.6, 0.75))), 0.12, 0.095, 0.011, "greystone", lambda co, n: mulc(GREEN("#8094a4"), 0.95), 7, 0.5)


def chalk(m, rng):
    """Soft white lumps, one with a black flint in it, and its dust."""
    w = GREEN("#c4c4b8")
    for at, r, s in (((-0.06, 0.02, 0.07), 0.115, 2), ((0.11, -0.04, 0.05), 0.08, 6), ((0.02, -0.13, 0.03), 0.05, 4), ((0.12, 0.09, 0.02), 0.035, 7)):
        R.lump(m, rng, V((at[0], at[1], 0)), UP, r, "detail", lambda co, n, s=s: mulc(w, 0.66 + 0.4 * max(0, n.z) + 0.25 * nz(co, 14, s)), cuts=9, sub=2, stretch=(1.2, 1, 0.8), sink=0.05)
    R.lump(m, rng, V((-0.1, -0.075, 0.07)), V((-0.2, -1, 0.5)), 0.036, "gloss_flint", lambda co, n: mulc(GREEN("#34343a"), 0.8 + 0.5 * max(0, n.z)), cuts=6, sub=1, stretch=(1.3, 0.8, 0.8), sink=0.3)


def rock_salt(m, rng):
    """Dull rose-grey cubes grown into one another."""
    a, b = GREEN("#a08a86"), GREEN("#d0c8c2")
    for (x, y, z), s, yaw in (((-0.04, 0.02, 0.075), 0.08, 0.3), ((0.07, -0.03, 0.05), 0.055, 0.5), ((-0.06, -0.08, 0.036), 0.04, 0.1), ((0.0, 0.03, 0.155), 0.042, 0.7), ((0.05, 0.09, 0.035), 0.04, 1.0), ((0.17, -0.1, 0.02), 0.024, 0.2)):
        GG.block(m, rng, (x, y, z), Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(rng.uniform(-0.12, 0.12), 3, "X"), (s, s * 0.95, s * 0.92), "gloss_salt", lambda co, n: mulc(mixc(a, b, smooth01(0.5 + 0.35 * math.sin(co.z * 90) + nz(co, 12) * 0.6)), 0.75 + 0.35 * max(0, n.z)), 0.05, 0.09)


def clay(m, rng):
    """A cut block, wet, and a ball somebody rolled of it."""
    a, b = GREEN("#7c6452"), GREEN("#a48c76")
    col = lambda co, n: mulc(mixc(a, b, smooth01(0.4 + nz(co, 12) + 0.4 * n.z)), 0.8 + 0.25 * max(0, n.z))  # noqa: E731
    GG.block(m, rng, (-0.04, 0.03, 0.075), Matrix.Rotation(0.3, 3, "Z"), (0.15, 0.1, 0.075), "gloss_clay", col, 0.06, 0.25, sharp=50)
    GG.block(m, rng, (-0.03, 0.04, 0.17), Matrix.Rotation(-0.2, 3, "Z"), (0.1, 0.075, 0.03), "gloss_clay", col, 0.1, 0.3, sharp=50)
    knob(m, (0.14, -0.09, 0.055), 0.06, "gloss_clay", col, 0.12, 1.5, 3, 0.9, 2, 80)


def jet(m, rng):
    """Black shards that shine, one still showing the grain of the tree."""
    lo, hi = GREEN("#121216"), GREEN("#4c505a")
    for (x, y), r, st, yaw in (((-0.045, 0.03), 0.105, (1.6, 0.8, 0.8), 0.4), ((0.08, -0.04), 0.075, (1.2, 0.9, 0.9), 0), ((-0.05, -0.085), 0.055, (1.5, 0.8, 0.6), 0), ((0.1, 0.075), 0.045, (1, 1, 0.8), 0)):
        R.lump(m, rng, V((x, y, r * 0.35)), UP, r, "gloss_jet", lambda co, n: mixc(lo, hi, 0.15 + 0.6 * max(0, n.z) + 0.3 * nz(co, 8)), cuts=12, sub=2, stretch=st, sink=0.2)


def peat(m, rng):
    """Three cut turfs with roots hanging out, the top one still green."""
    dark, brown = GREEN("#3c3028"), GREEN("#705846")
    top = None
    for (x, y, z), yaw in (((-0.02, -0.085, 0.045), 0.05), ((0.02, 0.09, 0.045), -0.12), ((0.0, 0.0, 0.135), 0.35)):
        q = Matrix.Rotation(yaw, 3, "Z")
        GG.block(m, rng, (x, y, z), q, (0.17, 0.08, 0.045), "soil", lambda co, n: mulc(mixc(brown, dark, smooth01(0.4 + nz(co, 14) + 0.3 * math.sin(co.z * 160))), 1.9 * (0.8 + 0.3 * max(0, n.z))), 0.05, 0.12, 0.3)
        for k in range(8):
            s = rng.choice((-1, 1))
            p = V((x, y, z)) + q @ V((rng.uniform(-0.16, 0.16), s * 0.078, rng.uniform(-0.03, 0.03)))
            e = p + q @ V((rng.uniform(-0.03, 0.03), s * 0.03, -0.02))
            tube(m, [p, p.lerp(e, 0.5) + UP * 0.006, V((e.x, e.y, max(e.z, 0.005)))], [0.0035, 0.0025, 0.001], "detail", sides=3, colfn=lambda f, th, co: GREEN("#8c745c"))
    for k in range(16):
        p = V((rng.uniform(-0.15, 0.15), rng.uniform(-0.06, 0.06), 0.178))
        p = Matrix.Rotation(0.35, 3, "Z") @ p
        R.blade(m, p, rand_unit(rng) * 0.6 + UP, UP, rng.uniform(0.04, 0.075), 0.014, "strap", GREEN("#3c5434"), GREEN("#7c9464"), 0.5, segs=1)


# ================================================================ smelted, fired, split

def bog_iron_ingot(m, rng):
    """Two rough bars and a bloom, black with rust in the pits."""
    c, ru = GREEN("#3e4044"), GREEN("#4c3830")
    for at, yaw, s in (((0, -0.06, 0), 0.05, 1.0), ((0.01, 0.06, 0), -0.08, 1.0), ((0, 0, 0.0545), 0.6, 0.95)):
        TR.ingot(m, rng, at, yaw, "metal_iron", c, s, mark=False)
    m.faces = [(f[0], f[1], tuple(mixc(cc, ru, 0.7 * smooth01(nz(m.verts[v], 22) * 2.2 - 0.1)) for cc, v in zip(f[2], f[0])), f[3], f[4]) for f in m.faces]


def lead_ingot(m, rng):
    """One fat boat-shaped pig of lead with the lord's sheaf stamped on it, a small one beside."""
    col = lambda co, n: mulc(GREEN("#7c848c"), 0.6 + 0.42 * max(0, n.z) + 0.3 * nz(co, 16))  # noqa: E731
    for at, yaw, s in (((0, 0.02, 0), 0.25, 1.35), ((0.07, -0.13, 0), -0.2, 0.8)):
        ST.loft(m, [(0.1 * s, 0.03 * s, 0, 0), (0.118 * s, 0.045 * s, 0.018 * s, 0), (0.13 * s, 0.056 * s, 0.05 * s, 0), (0.122 * s, 0.049 * s, 0.056 * s, 0)], "metal_galena", col, V(at), yaw, 50)
    r3 = Matrix.Rotation(0.25, 3, "Z")
    for k in range(5):
        a = (k - 2) * 0.32
        tube(m, [V((0, 0.02, 0.077)) + r3 @ V((-0.045, 0, 0)), V((0, 0.02, 0.077)) + r3 @ V((0.05 * math.cos(a), 0.05 * math.sin(a), 0))], [0.0035, 0.0045], "metal_galena", sides=4, colfn=lambda f, th, co: GREEN("#3c4248"))


def brick(m, rng):
    """Four of the kirk's old bricks, mortar still on them."""
    for (x, y, z), yaw, c in (((-0.0, -0.07, 0.033), 0.04, "#8c5c4c"), ((0.01, 0.07, 0.033), -0.06, "#7c5044"), ((0.0, 0.0, 0.099), 0.5, "#946654"), ((0.19, -0.13, 0.033), 1.2, "#74504a")):
        c = GREEN(c)
        GG.block(m, rng, (x, y, z), Matrix.Rotation(yaw, 3, "Z"), (0.12, 0.058, 0.033), "greystone", lambda co, n, c=c: mulc(mixc(c, GREEN("#b4aca0"), 0.8 * smooth01(nz(co, 11, 4) * 3 - 0.7)), 1.25 * (0.75 + 0.3 * max(0, n.z) + 0.25 * nz(co, 30))), 0.035, 0.09, 0.3)


def billet(m, rng, a, b, r, turn, half, bark, bcol, heart, sap):
    """A cleft log: bark on its back, two split faces that show heart and sapwood. turn = where the bark looks, half = half its angle."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    s = d.cross(UP).normalized()
    u = s.cross(d)
    dirs = [s * math.cos(turn + half * t) + u * math.sin(turn + half * t) for t in [-1 + k / 3 for k in range(7)]]
    rows = []
    for i in range(5):
        c = a.lerp(b, i / 4) + (s * nz((i, r * 99, 1), 0.7) + u * nz((i, r * 99, 7), 0.7)) * r * 0.25
        rows.append((c, [c + q * r * (1 + 0.1 * nz((i, k, r * 50), 0.9)) for k, q in enumerate(dirs)]))
    H, S_ = GREEN(heart), GREEN(sap)
    grain = lambda co: 0.85 + 0.35 * nz((co.dot(d) * 2, co.dot(s) * 40, co.dot(u) * 40), 1, 3)  # noqa: E731
    G.sheet(m, [row for _, row in rows], bark, lambda co, t: mulc(bcol(co), 0.8 + 0.5 * nz(co, 12)), 0.35, outward=lambda q: q - (a + d * (q - a).dot(d)))
    for e in (0, 6):
        g = [[c.lerp(row[e], t) for t in (0, 0.55, 0.78, 1)] for c, row in rows]
        k_ = r
        G.sheet(m, g, "timber", lambda co, t: mulc(mixc(H, S_, smooth01(((co - (a + d * (co - a).dot(d))).length / k_ - 0.55) * 5)), grain(co)), 0.6, outward=lambda q, e=e: (lambda n: n if n.dot(dirs[3]) < 0 else -n)(dirs[e].cross(d)))
    for (c, row), sg in ((rows[0], -1), (rows[-1], 1)):
        for t0, t1 in ((0, 0.55), (0.55, 0.78), (0.78, 1)):
            for k in range(6):
                q = [c.lerp(row[k], t0), c.lerp(row[k + 1], t0), c.lerp(row[k + 1], t1), c.lerp(row[k], t1)] if t0 else [c, c.lerp(row[k + 1], t1), c.lerp(row[k], t1)]
                n = d * sg
                if (q[1] - q[0]).cross(q[2] - q[0]).dot(n) < 0:
                    q = q[::-1]
                col = [mulc(mixc(H, S_, smooth01(((p - c).length / r - 0.55) * 5)), 0.8 + 0.12 * math.sin((p - c).length / r * 20)) for p in q]
                m.face([m.v(p) for p in q], [((p - c).dot(s) * 5, (p - c).dot(u) * 5) for p in q], col, "timber", [n] * len(q))


def leaflet(m, rng, p, d, ln, lo="#3c5838", hi="#7c946c", cell="broad", w=0.5):
    R.blade(m, V(p), V(d), UP, ln, ln * w, cell, GREEN(lo), GREEN(hi), 0.5, segs=2)


def hawthorn_wood(m, rng):
    """A tied faggot of crooked grey sticks full of long thorns."""
    for k in range(6):
        y, z = ((-0.05, 0.028), (0.0, 0.026), (0.05, 0.028), (-0.026, 0.07), (0.028, 0.072), (0.0, 0.108))[k]
        a, b = V((-0.22 + rng.uniform(-0.03, 0.03), y * 1.3, z)), V((0.22 + rng.uniform(-0.03, 0.04), y * 1.6 + rng.uniform(-0.02, 0.02), z))
        pts = [a, a.lerp(b, 0.35) + rand_unit(rng) * 0.012, a.lerp(b, 0.68) + rand_unit(rng) * 0.014, b]
        r = rng.uniform(0.019, 0.026)
        tube(m, pts, [r, r, r * 0.95, r * 0.8], "bark_thorn", sides=7, tex_w=0.15, tex_h=0.3, colfn=lambda f, th, co: GREEN("#b0a89c"), cap0="flat", cap1="flat", cap_mat="wood_end")
        for j in range(4):
            p, d = point_on(pts, rng.uniform(0.1, 0.92))
            o = (rand_unit(rng) - d * 0.2 + UP * 0.6).normalized()
            tube(m, [p + o * r * 0.8, p + o * (r + rng.uniform(0.04, 0.065))], [0.0055, 0.0008], "gloss_horn", sides=4, colfn=lambda f, th, co: mixc(GREEN("#7c6c5c"), GREEN("#3c2824"), f))
    I.cord(m, (0, 0, 0.066), X, 0.082, 3, 0.007, CORD)


def yew_wood(m, rng):
    """Cleft yew: the red heart and the pale sapwood a bowyer looks for, a twig with needles."""
    bark = lambda co: GREEN("#a08880")  # noqa: E731
    billet(m, rng, (-0.22, -0.05, 0.085), (0.22, -0.065, 0.085), 0.088, -1.75, 1.15, "bark_pine", bark, "#7c5448", "#aca08c")
    billet(m, rng, (-0.2, 0.09, 0.05), (0.21, 0.07, 0.05), 0.085, 2.6, 1.15, "bark_pine", bark, "#74503f", "#a89c88")
    pts = [V((-0.08, 0.0, 0.12)), V((0.03, -0.03, 0.135)), V((0.14, -0.08, 0.125)), V((0.23, -0.15, 0.08))]
    tube(m, pts, [0.006, 0.005, 0.004, 0.002], "bark_dead", sides=4, colfn=lambda f, th, co: GREEN("#7c6c5c"))
    for k in range(24):
        p, d = point_on(pts, 0.15 + 0.84 * k / 24)
        s = d.cross(UP).normalized() * (1 if k % 2 else -1)
        R.blade(m, p, s + d * 0.5 + UP * 0.15, UP, 0.055, 0.013, "lance", GREEN("#24382c"), GREEN("#4c6850"), 0.3, segs=1)
    R.ball(m, V((0.12, -0.085, 0.15)), 0.013, GREEN("#8c3830"), "gloss_berry", sub=1)


def apple_wood(m, rng):
    """Two short rounds of an old orchard tree, knotty, one with a living twig."""
    for a, b, r in (((-0.2, -0.05, 0.068), (0.17, -0.07, 0.068), 0.066), ((-0.15, 0.09, 0.06), (0.2, 0.08, 0.06), 0.058), ((-0.13, 0.02, 0.165), (0.14, -0.015, 0.165), 0.052)):
        log_between(m, rng, a, b, r, "bark_oak", lambda f, th, co: mulc(GREEN("#a89c90"), 0.8 + 0.5 * nz(co, 9)), segs=4, sag=0.012, sides=10)
    for p, r in (((-0.07, -0.12, 0.09), 0.03), ((0.09, 0.02, 0.21), 0.024)):
        knob(m, p, r, "bark_oak", lambda co, n: mulc(GREEN("#8c8074"), 0.9), 0.3, 2.0, r * 90)
    pts = [V((-0.05, -0.02, 0.21)), V((-0.02, -0.06, 0.26)), V((0.05, -0.1, 0.28))]
    tube(m, pts, [0.01, 0.007, 0.003], "bark_dead", sides=5, colfn=lambda f, th, co: GREEN("#8c7c6c"))
    for k in range(5):
        p, _ = point_on(pts, 0.4 + 0.14 * k)
        leaflet(m, rng, p, rand_unit(rng) + UP * 0.3 + X * 0.3, 0.075)


# ================================================================ fibres, cloth, fat

def hemp(m, rng):
    """A twisted hank of retted hemp, grey-green, tied at the neck."""
    hank(m, rng, 60, [(-0.2, 0.05, 0.03), (-0.12, 0.02, 0.045), (-0.02, -0.03, 0.05), (0.09, -0.02, 0.045), (0.17, 0.04, 0.03), (0.23, 0.12, 0.012)], 0.042, 0.0062, ("#a8a490", "#948f7c", "#b8b4a0", "#8c8c78"))
    I.cord(m, (-0.13, 0.024, 0.045), V((1, -0.35, 0.1)), 0.036, 4, 0.007, "#6c6452")


def flax(m, rng):
    """Pulled flax with its seed heads, bound at the waist."""
    for p, d, c in stalks(m, rng, 46, 0.22, 0.05, 0.062, ("#a4a084", "#b4ae90", "#8c9478")):
        R.ball(m, p, 0.0085, GREEN("#8c785c"), sub=0, top=GREEN("#c0ac88"))
        if rng.random() < 0.25:
            for k in range(5):
                x = d.orthogonal().normalized()
                R.blade(m, p, Matrix.Rotation(k * math.tau / 5, 3, d) @ x + d * 0.5, d, 0.024, 0.02, "petal", GREEN("#4c5c80"), GREEN("#8498b8"), 0.1, segs=1)
    I.cord(m, (0, 0, 0.062), X, 0.043, 4, 0.0068, CORD)


def cloth_fold(m, rng, w, d, layers, col, inner, mat, thick=0.013, at=(0, 0, 0), yaw=0.0):
    prof, gap = [], thick * 1.6
    for k in range(layers):
        z = thick * 0.6 + k * gap
        ys = [-d / 2, -d / 6, d / 6, d / 2]
        prof += [(y, z + 0.003 * math.sin(y * 30 + k)) for y in (ys if k % 2 == 0 else ys[::-1])]
        if k < layers - 1:
            prof.append(((d / 2 + 0.012) * (1 if k % 2 == 0 else -1), z + gap / 2))
    TR.ribbon(m, prof, w, thick, mat, col, inner, 0.02, 6, V(at), yaw)
    return at[2] + thick * 1.1 + (layers - 1) * gap


def burlap(m, rng):
    """Sacking folded in five, a darned patch, frayed threads."""
    sack_ = lambda p: mulc(GREEN("#a8a29a"), 0.75 + 0.25 * nz(p, 9))  # noqa: E731
    z = cloth_fold(m, rng, 0.36, 0.26, 5, sack_, lambda p: mulc(sack_(p), 0.85), "sack", 0.017)
    box(m, (0.07, -0.03, z + 0.002), (0.052, 0.045, 0.002), "homespun", GREEN("#8c7c74"), rot=(0, 0, 0.2), bev=0.001)
    for k in range(10):
        a = k * math.tau / 10
        p = V((0.07 + math.cos(a) * 0.055, -0.03 + math.sin(a) * 0.047, z + 0.005))
        tube(m, [p * 1.0, p + V((math.cos(a) * 0.016, math.sin(a) * 0.016, 0))], [0.0022, 0.0022], "detail", sides=3, colfn=lambda f, th, co: GREEN("#4c4038"))
    for k in range(18):
        x = rng.choice((-1, 1)) * 0.18
        p = V((x, rng.uniform(-0.12, 0.12), rng.uniform(0.02, z)))
        tube(m, [p, V((x * 1.12, p.y + rng.uniform(-0.01, 0.01), max(0.004, p.z - 0.015)))], [0.0024, 0.0012], "detail", sides=3, colfn=lambda f, th, co: GREEN("#a09478"))


def wool(m, rng):
    """A rolled fleece of the grey sheep, tied crosswise."""
    s = 7.0
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
    for v in bm.verts:
        k = 1 + 0.16 * N(v.co, 2.2, s) + 0.05 * N(v.co, 6, s)
        w = 1 - 0.2 * math.exp(-(abs(v.co.x) - 0.42) ** 2 * 60)
        v.co = V((v.co.x * 0.19 * k, v.co.y * 0.125 * k * w, max(v.co.z * 0.11 * k * w + 0.1, 0)))
    bm.normal_update()
    dun = lambda co: mixc(GREEN("#a49c90"), GREEN("#d4cec0"), smooth01(0.5 + 1.2 * N(co, 9, s)))  # noqa: E731
    place(m, bm, "wool", (0, 0, 0), (0, 0, 0.25), lambda co, n: mulc(dun(co), 0.7 + 0.4 * smooth01(co.z * 9)), 0.22, math.pi)
    d = V((math.cos(0.25), math.sin(0.25), 0))
    y = V((-d.y, d.x, 0))
    for sx in (-1, 1):
        line(m, [d * sx * 0.08 + y * math.cos(a) * 0.108 + UP * max(0.006, 0.1 + math.sin(a) * 0.096) for a in [k * math.tau / 12 for k in range(13)]], 0.0062, "#5c5446")


def tallow(m, rng):
    """A round of rendered fat in a cloth, a slice gone from it."""
    cl = lambda p: mulc(GREEN("#9c948c"), 0.8 + 0.3 * nz(p, 8))  # noqa: E731
    g = []
    for j in range(5):
        t = j / 4
        g.append([V((math.cos(a) * r_, math.sin(a) * r_, 0.006 + 0.028 * t ** 3 * (1 + math.sin(a * 5)))) for a in [i * math.tau / 20 for i in range(21)] for r_ in [0.03 + 0.17 * t * (1 + 0.09 * math.sin(a * 4 + 1) + 0.05 * math.sin(a * 9))]])
    G.sheet(m, g, "homespun", lambda co, t: cl(co), 0.4, outward=lambda q: UP, back=GREEN("#6c645c"))
    fat, cut = GREEN("#a89e84"), GREEN("#c4bca4")
    prof = [(0.118, 0.008), (0.126, 0.03), (0.124, 0.085), (0.112, 0.1), (0.03, 0.104)]
    a0, a1, n = -0.95, -1.65 + math.tau, 20
    rows = [[V((math.cos(a) * r, math.sin(a) * r, z)) for r, z in prof] for a in [a0 + (a1 - a0) * i / n for i in range(n + 1)]]
    G.sheet(m, rows, "gloss_salt", lambda co, t: mulc(fat, 0.72 + 0.28 * smooth01(co.z * 9) + 0.12 * nz(co, 20)), 0.3, outward=lambda q: V((q.x, q.y, 0.2 * (q.z > 0.09))))
    for i in range(n):
        q = [V((0, 0, 0.1045)), rows[i][-1], rows[i + 1][-1]]
        m.face([m.v(p) for p in q], [(p.x, p.y) for p in q], [mulc(fat, 0.98)] * 3, "gloss_salt", [UP] * 3)
    for a, sg in ((a0, -1), (a1, 1)):
        o, nn = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0)) * sg
        q = [V((0, 0, 0.008))] + [o * r + UP * z for r, z in prof] + [V((0, 0, 0.1045))]
        if (q[2] - q[0]).cross(q[3] - q[0]).dot(nn) < 0:
            q = q[::-1]
        m.face([m.v(p) for p in q], [(p.x, p.z) for p in q], [cut] * len(q), "gloss_salt", [nn] * len(q))
    GG.block(m, rng, (0.105, -0.13, 0.036), Matrix.Rotation(0.8, 3, "Z"), (0.04, 0.028, 0.028), "gloss_salt", lambda co, n: mulc(cut, 0.85 + 0.15 * n.z), 0.1, 0.12)


# ================================================================ herbs (cut and tied, stems along X)

def henbane(m, rng):
    """Pale funnels with a black throat."""
    for i, pts in enumerate(bunch(m, rng, 6, 0.2, ("#6c7c5c", "#7c8c6c"), r=0.0055)):
        leaves_on(m, rng, pts, 5, "thorny", 0.11, 0.07, "#4c6450", "#94a890", 0.2)
        for k in range(3):
            p = V(pts[2]).lerp(V(pts[3]), 0.5 + 0.25 * k)
            d = V((0.6, 0.7 if (i + k) % 2 else -0.7, 0.75)).normalized()
            r = 0.026
            trumpet(m, p, d, [(r * 0.25, 0), (r * 0.45, r * 0.8), (r * 0.9, r * 1.4), (r * 1.3, r * 1.65)], ("#7c8c68", "#d8ceb0"), ("#1c0c18", "#dcd0b4"), 8)


def wormwood(m, rng):
    """Silver feathery sprigs."""
    for pts in bunch(m, rng, 10, 0.2, ("#8c948c", "#a0a89c")):
        leaves_on(m, rng, pts, 9, "frost", 0.095, 0.034, "#74867e", "#ccd8d0", 0.1, 0.3)
        for k in range(5):
            p = V(pts[2]).lerp(V(pts[3]), 0.4 + 0.15 * k) + rand_unit(rng) * 0.01
            R.ball(m, p, 0.0065, GREEN("#a8a484"), sub=0, top=GREEN("#ccc8a8"))


def yarrow(m, rng):
    """Flat white heads of small flowers."""
    for i, pts in enumerate(bunch(m, rng, 6, 0.18, ("#7c8c70", "#8c9c80"), spread=0.09)):
        leaves_on(m, rng, pts, 4, "frost", 0.1, 0.034, "#4c6c48", "#94ac84", 0.05)
        c0 = GREEN("#a08088") if i == 2 else GREEN("#d0d0c6")
        d = (V(pts[3]) - V(pts[2])).normalized() + UP * 0.9
        d.normalize()
        x = d.orthogonal().normalized()
        y = d.cross(x)
        for k in range(12):
            q = 0.043 * math.sqrt((k + 0.3) / 12)
            p = V(pts[3]) + (x * math.cos(k * 2.4) + y * math.sin(k * 2.4)) * q + d * (0.02 - 4 * q * q)
            R.ball(m, p, 0.0115, mulc(c0, 0.8), squash=0.7, sub=1 if k < 5 else 0, top=mulc(c0, rng.uniform(0.95, 1.1)))
            if k % 4 == 1:
                tube(m, [V(pts[3]) - d * 0.01, p], [0.002, 0.0015], "detail", sides=3, colfn=lambda f, th, co: GREEN("#8c9c80"))


def nettle(m, rng):
    """Dark toothed leaves in pairs on red stems, wrapped in a rag against the sting."""
    for pts in bunch(m, rng, 7, 0.22, ("#6c4844", "#745c4c"), r=0.0055):
        leaves_on(m, rng, pts, 9, "jagged", 0.09, 0.06, "#304c34", "#6c8c60", 0.12)
        for k in range(3):
            p = V(pts[2]).lerp(V(pts[3]), 0.3 + 0.25 * k)
            tube(m, [p, p + V((0.02, 0.015 * (-1) ** k, 0.0)), p + V((0.035, 0.022 * (-1) ** k, -0.012))], [0.003, 0.004, 0.0015], "detail", sides=3, colfn=lambda f, th, co: GREEN("#a0a48c"))
    lathe(m, (-0.17, 0, 0.026), [(0.034, -0.045), (0.031, -0.02), (0.033, 0.02), (0.036, 0.05)], lambda co, n: mulc(GREEN("#8c847c"), 0.8 + 0.4 * nz(co, 20)), "homespun", n=10, axis=X, bump=0.15)


def comfrey(m, rng):
    """Big rough leaves and one curl of mauve bells."""
    for k in range(9):
        a = (k - 4) * 0.13
        ln = rng.uniform(0.27, 0.36)
        d = V((math.cos(a), math.sin(a), 0.12 + 0.06 * (k % 3)))
        R.blade(m, V((-0.12, a * 0.05, 0.02 + 0.006 * (k % 3))), d, UP, ln, ln * 0.36, "broad", GREEN("#304834"), GREEN("#6c8860"), 0.35, segs=3)
        tube(m, [V((-0.21, a * 0.09, 0.012)), V((-0.11, a * 0.05, 0.022 + 0.006 * (k % 3)))], [0.007, 0.006], "detail", sides=4, colfn=lambda f, th, co: GREEN("#7c8c6c"), cap0="flat", cap_mat="detail")
    I.cord(m, (-0.13, 0, 0.024), X, 0.03, 3, 0.006, CORD)
    pts = [V((-0.2, -0.02, 0.03)), V((0.0, -0.05, 0.07)), V((0.12, -0.08, 0.1)), V((0.18, -0.12, 0.1)), V((0.18, -0.16, 0.075))]
    tube(m, pts, [0.007, 0.006, 0.005, 0.004, 0.002], "detail", sides=5, colfn=lambda f, th, co: GREEN("#74846c"))
    for k in range(8):
        p, d = point_on(pts, 0.5 + 0.065 * k)
        o = V((0.6 * (-1) ** k, -0.5, -0.5)).normalized()
        r = 0.013
        trumpet(m, p + o * 0.012, o, [(r * 0.5, 0), (r * 0.75, r), (r * 1.1, r * 2.0), (r * 1.2, r * 2.6)], ("#6c4c64", "#a88ca4"), ("#2c2028", "#6c4c64"), 6)


def mandrake_root(m, rng):
    """A forked root lying on its back like a sleeper, its leaves cut to a tuft."""
    s = 4.0
    skin = lambda co: mulc(mixc(GREEN("#8c7c68"), GREEN("#3c3128"), smooth01(0.3 + 1.2 * nz(co, 18, s) + 0.45 * math.sin(co.x * 190 + 4 * nz(co, 12)))), 0.75 + 0.4 * smooth01(co.z * 9))  # noqa: E731
    t = lambda pts, rad, n=8: tube(m, [V(p) for p in pts], rad, "detail", sides=n, colfn=lambda f, th, co: skin(co), rfn=lambda i, th: 1 + 0.13 * math.sin(th * 3 + i * 1.7))  # noqa: E731
    t([(-0.155, 0, 0.05), (-0.13, 0, 0.05), (-0.09, 0, 0.052), (-0.065, 0, 0.046), (-0.03, 0.0, 0.052), (0.03, 0.002, 0.056), (0.075, 0, 0.048)], [0.02, 0.034, 0.039, 0.034, 0.041, 0.045, 0.036], 10)
    t([(0.06, 0.012, 0.045), (0.12, 0.05, 0.036), (0.18, 0.055, 0.03), (0.23, 0.09, 0.012), (0.27, 0.09, 0.006)], [0.034, 0.026, 0.018, 0.009, 0.002])
    t([(0.06, -0.012, 0.045), (0.12, -0.04, 0.034), (0.17, -0.09, 0.028), (0.2, -0.1, 0.014), (0.25, -0.13, 0.005)], [0.034, 0.027, 0.02, 0.011, 0.002])
    t([(-0.025, 0.03, 0.055), (-0.01, 0.08, 0.05), (0.03, 0.12, 0.022), (0.07, 0.125, 0.006)], [0.024, 0.018, 0.011, 0.002], 6)
    t([(-0.025, -0.03, 0.055), (-0.03, -0.085, 0.045), (0.0, -0.13, 0.015), (0.045, -0.145, 0.005)], [0.024, 0.017, 0.01, 0.002], 6)
    for k in range(16):  # rootlets
        a = k * 2.4
        p = V((-0.03 + 0.006 * k, 0.038 * math.sin(a), 0.03))
        t([p, p + V((0.03, 0.03 * math.sin(a), -0.01)), V((p.x + 0.055, p.y + 0.05 * math.sin(a), 0.004))], [0.004, 0.003, 0.001], 3)
    for x, y, w in ((-0.112, 0.014, 0.0055), (-0.114, -0.012, 0.0045), (-0.086, 0.002, 0.007)):  # three pits
        R.ball(m, V((x, y, 0.0885)), w, GREEN("#1c140e"), squash=0.4, sub=1)
    for k in range(8):
        a = k * 2.4
        R.blade(m, V((-0.15, 0, 0.05)), V((-1, 0.8 * math.sin(a), 0.35 + 0.5 * math.cos(a))), UP, rng.uniform(0.09, 0.14), 0.045, "ragged", GREEN("#34503a"), GREEN("#749068"), 0.5, segs=2)


def ghost_pipe(m, rng):
    """Wax-white pipes with bowed heads."""
    w, g = GREEN("#dcdcd6"), GREEN("#98989a")
    for k in range(9):
        a = (k - 4) * 0.11
        ln = rng.uniform(0.24, 0.34)
        d = V((math.cos(a), math.sin(a), 0))
        z = 0.014 + 0.013 * (k % 3)
        p0 = V((-0.17, a * 0.1, z))
        e = p0 + d * ln + UP * 0.03
        o = V((0.3, 0.9 if a > 0 else -0.9, 0.1)).normalized()
        pts = [p0, p0 + d * ln * 0.4 + UP * 0.018 - o * 0.008, p0 + d * ln * 0.8 + UP * 0.03 - o * 0.006, e + o * 0.006 + UP * 0.004, e + d * 0.016 + o * 0.024, e + d * 0.012 + o * 0.046 - UP * 0.006]
        tube(m, pts, [0.004, 0.0055, 0.0062, 0.007, 0.0075, 0.009], "gloss_salt", sides=6, colfn=lambda f, th, co: mixc(g, w, smooth01(f * 2)))
        r = 0.0185
        trumpet(m, pts[-1] - (pts[-1] - pts[-2]) * 0.2, (o - d * 0.5 - UP * 0.25), [(r * 0.5, 0), (r * 1.0, r * 0.5), (r * 1.05, r * 1.6), (r * 1.35, r * 2.6)], ("#d4d4ce", "#e4e4de"), ("#2c2428", "#a09c9c"), 7, "gloss_salt")
        for j in range(3):
            q, _ = point_on(pts, 0.1 + 0.17 * j)
            R.blade(m, q, d + UP * 0.4 + o * 0.3, UP, 0.03, 0.014, "petal", w, w, 0, segs=1)
    I.cord(m, (-0.1, 0, 0.03), X, 0.034, 2, 0.006, "#5c5446")


def wild_garlic(m, rng):
    """Four white bulbs on their leaves, two heads of stars."""
    for k in range(5):
        a = (k - 2) * 0.2
        d = V((math.cos(a), math.sin(a), 0.1))
        b = V((-0.15 + 0.012 * abs(k - 2), a * 0.17, 0.026))
        lathe(m, b, [(0.004, -0.03), (0.017, -0.022), (0.022, -0.004), (0.015, 0.02), (0.008, 0.04)], lambda co, n: mulc(mixc(GREEN("#d8d4c8"), GREEN("#a08c94"), smooth01(nz(co, 30) * 2)), 0.8 + 0.25 * max(0, n.z)), "detail", n=9, axis=d)
        for j in range(4):
            tube(m, [b - d * 0.026, b - d * 0.05 + rand_unit(rng) * 0.014 - UP * 0.008], [0.0022, 0.001], "detail", sides=3, colfn=lambda f, th, co: GREEN("#a89c8c"))
        for j in range(2):
            ln = rng.uniform(0.26, 0.33)
            R.blade(m, b + d * 0.035, d + V((0, 0.35 * (j - 0.5), 0.1 + 0.12 * j)), UP, ln, ln * 0.26, "broad", GREEN("#345838"), GREEN("#74985f"), 0.35, segs=3)
    for a in (-0.25, 0.22):
        d = V((math.cos(a), math.sin(a), 0.28)).normalized()
        c = V((-0.1, a * 0.1, 0.04)) + d * 0.3
        tube(m, [V((-0.1, a * 0.1, 0.03)), V((-0.1, a * 0.1, 0.05)) + d * 0.15, c], [0.0035, 0.003, 0.003], "detail", sides=4, colfn=lambda f, th, co: GREEN("#7c9468"))
        for j in range(12):
            z = 1 - 1.8 * (j + 0.5) / 12
            e = V((math.cos(j * 2.4) * math.sqrt(1 - z * z), math.sin(j * 2.4) * math.sqrt(1 - z * z), z))
            GG.petal_flower_(m, c + e * 0.026, e, 0.019, "#dcdcd4")
    I.cord(m, (-0.09, 0, 0.03), X, 0.04, 2, 0.006, CORD)


# ================================================================ of the fields

def turnip(m, rng):
    """Two violet-shouldered turnips, one bitten by frost."""
    F.turnip(m, rng, (-0.05, 0.04, 0.085), 0.085, V((-0.8, 0.5, 0.25)), 5)
    F.turnip(m, rng, (0.09, -0.07, 0.066), 0.066, V((-0.5, -0.8, 0.2)), 4)
    lift(m)


def lift(m, z=0.004):
    """What would lie below the ground is pressed flat on it."""
    m.verts = [V((p.x, p.y, max(p.z, z))) for p in m.verts]


def cabbage(m, rng):
    """A cut head in two loose leaves."""
    F.cabbage(m, rng, (0, 0, 0.0), 0.125, "cabbage", 6)
    GG.heart(m, (0, 0, 0.0), 0.125, "#56704e")
    lift(m)


def barley(m, rng):
    """A handful of ears cut with the straw, tied with itself."""
    pale = GREEN("#a4a07c")
    for k in range(13):
        a, q = k * 2.4, math.sqrt((k + 0.5) / 13)
        o = V((0, math.cos(a) * q, abs(math.sin(a)) * q))
        c = mulc(pale, rng.uniform(0.85, 1.1))
        pts = [V((-0.24 + rng.uniform(-0.03, 0.03), o.y * 0.05, 0.012 + o.z * 0.04)), V((-0.08, o.y * 0.022, 0.024 + o.z * 0.024)), V((0.1 + rng.uniform(-0.03, 0.03), o.y * 0.085, 0.05 + o.z * 0.07))]
        tube(m, pts, [0.004, 0.004, 0.0032], "detail", sides=4, colfn=lambda f, th, co, c=c: mulc(c, 0.7 + 0.3 * f))
        GG.ear(m, rng, pts[-1], pts[-1] - pts[-2], 0.115, c)
    I.cord(m, (-0.08, 0, 0.034), X, 0.03, 3, 0.0062, "#8c8468")
    lift(m)


def pumpkin(m, rng):
    """One small sage-green pumpkin with its stalk."""
    F.pumpkin(m, rng, (0, 0, 0), 0.15, PUMPKIN[1], squash=0.72, ribs=9, sides=36, rings=9)
    lift(m, 0.0)


def crab_apple(m, rng):
    """Seven hard little apples, a leaf still on some."""
    for k, (x, y, z) in enumerate(((0, 0, 0.034), (0.074, 0.012, 0.034), (-0.07, 0.03, 0.034), (0.03, -0.07, 0.034), (0.01, 0.075, 0.034), (0.015, 0.012, 0.09), (-0.1, -0.075, 0.034))):
        r = rng.uniform(0.032, 0.038)
        c = GREEN(("#7c3830", "#8c4436", "#7c8450", "#7c3830", "#6c3028", "#8c5040", "#7c8450")[k])
        d = (rand_unit(rng) * 0.7 + UP).normalized()
        lathe(m, (x, y, z), [(0, -r * 0.8), (r * 0.35, -r * 0.92), (r * 0.85, -r * 0.55), (r, 0.05 * r), (r * 0.82, r * 0.6), (r * 0.35, r * 0.88), (0, r * 0.68)], lambda co, n, c=c: mulc(mixc(c, GREEN("#a49c60"), 0.7 * smooth01(nz(co, 16, k) * 2)), 0.7 + 0.4 * max(0, n.z)), "gloss_berry", n=11, axis=d)
        e = V((x, y, z)) + d * r * 0.65
        tube(m, [e, e + d * 0.03 + rand_unit(rng) * 0.008], [0.0028, 0.0022], "detail", sides=4, colfn=lambda f, th, co: GREEN("#5c4c3c"))
        if k in (1, 5, 6):
            leaflet(m, rng, e + d * 0.015, rand_unit(rng) + UP * 0.2, 0.07)
    lift(m, 0.0)


def hops(m, rng):
    """A torn-off end of the bine with its cones."""
    pts = [V((-0.2, 0.06, 0.02)), V((-0.08, 0.0, 0.05)), V((0.05, 0.03, 0.055)), V((0.18, -0.03, 0.02))]
    tube(m, pts, [0.006, 0.0055, 0.005, 0.002], "detail", sides=5, colfn=lambda f, th, co: GREEN("#74805c"))
    for k in range(6):
        p, _ = point_on(pts, 0.08 + 0.16 * k)
        R.blade(m, p, V((0.3, 1 if k % 2 else -1, 0.25)), UP, 0.115, 0.115, "lobed", GREEN("#38583a"), GREEN("#7c9864"), 0.6, segs=2)
    for k in range(13):
        p, _ = point_on(pts, 0.12 + 0.065 * k)
        o = V((rng.uniform(-0.4, 0.6), 1 if k % 2 else -1, 0)).normalized()
        s = rng.uniform(0.055, 0.07)
        n0 = len(m.verts)
        GG.hopcone(m, rng, V((0, 0, 0)), s, mulc(GREEN("#7c8c60"), rng.uniform(0.9, 1.1)))
        q = (-UP).rotation_difference((o - UP * 0.25).normalized())
        for i in range(n0, len(m.verts)):
            m.verts[i] = q @ m.verts[i] + p + o * 0.03 + UP * 0.012
        m.faces = [f if f[4] is None or min(f[0]) < n0 else (f[0], f[1], f[2], f[3], tuple(q @ V(n) for n in f[4])) for f in m.faces]
    lift(m)


# ================================================================ of the beasts

def hog_hide(m, rng):
    """A stiff folded hide, bristles only sparse on it, a dark ridge along the back."""
    pat = lambda x, y: mixc(GREEN("#45413f"), GREEN("#7c746e"), smooth01(abs(x + 0.03) * 11))  # noqa: E731
    folded(m, rng, GREEN("#7c746e"), GREEN("#a48c78"), 0.36, 0.25, 3, 0.034, 260, 0.02, pat, wide=0.13, fringe=0.001)


def hound_pelt(m, rng):
    """Long smoke-grey fur of the gloam hounds, pale at the tips, wet looking."""
    pat = lambda x, y: mixc(GREEN("#34363c"), GREEN("#74787e"), smooth01(abs(x) * 8 + 0.25 * N((x, y, 0), 14)))  # noqa: E731
    folded(m, rng, GREEN("#5c6066"), GREEN("#8c7c70"), 0.34, 0.22, 3, 0.052, 480, 0.017, pat, wide=0.32)


def fallow_antler(m, rng):
    """One shed palm of a fallow buck: a stalk, a broad blade, short fingers."""
    lo, hi = GREEN("#6c5a48"), GREEN("#c8bca4")
    c = lambda co: mulc(mixc(lo, hi, smooth01(0.5 + co.x * 2.5 + nz(co, 14))), 0.9)  # noqa: E731
    t = lambda pts, rad: tube(m, [V(p) for p in pts], rad, "gloss_horn", sides=8, colfn=lambda f, th, co: c(co), cap0="flat", cap_mat="detail")  # noqa: E731
    lathe(m, (-0.23, 0.05, 0.03), [(0.02, -0.012), (0.036, 0.0), (0.034, 0.014), (0.02, 0.022)], lambda co, n: mulc(lo, 0.9 + 0.5 * nz(co, 40)), "detail", n=10, axis=X, bump=0.25)
    t([(-0.23, 0.05, 0.03), (-0.15, 0.03, 0.035), (-0.07, 0.0, 0.045), (0.0, 0.0, 0.05)], [0.02, 0.019, 0.019, 0.022])
    t([(-0.19, 0.045, 0.034), (-0.16, -0.03, 0.05), (-0.09, -0.085, 0.07)], [0.015, 0.011, 0.001])
    ax = [V((-0.02, 0.0, 0.05)), V((0.05, 0.012, 0.055)), V((0.12, 0.035, 0.065)), V((0.18, 0.07, 0.085)), V((0.215, 0.11, 0.11))]  # the palm: a flat closed body along a bent axis
    wd = (0.021, 0.05, 0.08, 0.078, 0.04)
    rows = []
    for i in range(13):
        t_ = i / 12 * 0.999
        p, d = point_on(ax, t_)
        k = min(3, int(t_ * 4))
        w_ = wd[k] + (wd[k + 1] - wd[k]) * (t_ * 4 - k)
        s_ = V((d.y, -d.x, 0)).normalized()
        rows.append((p, s_, w_))
    for sg in (1, -1):
        g = [[p + s_ * w_ * q + UP * (0.03 * q * q + sg * 0.0085 * (1 - abs(q) ** 3)) for q in (-1, -0.6, -0.2, 0.2, 0.6, 1)] for p, s_, w_ in rows]
        G.sheet(m, g, "gloss_horn", lambda co, t: mulc(c(co), 0.85 + 0.3 * nz((co.x * 1, co.y * 5, 0), 12)), 0.3, outward=lambda q, sg=sg: UP * sg)
    for i, ln in ((3, 0.055), (5, 0.085), (7, 0.1), (9, 0.1), (11, 0.085)):  # its fingers
        p, s_, w_ = rows[i]
        d = (s_ + (rows[i][0] - rows[i - 1][0]).normalized() * (0.1 + 0.05 * i)).normalized()
        e = p + s_ * w_ * 0.95 + UP * 0.027
        t([p + s_ * w_ * 0.45 + UP * 0.008, e, e + d * ln * 0.5 + UP * 0.012, e + d * ln + UP * 0.03], [0.006, 0.0125, 0.0095, 0.001])
    p, s_, w_ = rows[-1]
    t([p - (p - rows[-2][0]), p + V((0.02, 0.04, 0.02)), p + V((0.025, 0.09, 0.05))], [0.016, 0.012, 0.001])
    lift(m, 0.0)


def bull_horn(m, rng):
    """A great pale horn, black at the tip, sawn off."""
    pts = horn(m, [(-0.2, -0.05, 0.052), (-0.1, 0.03, 0.055), (0.03, 0.06, 0.05), (0.14, 0.02, 0.055), (0.21, -0.07, 0.085)], 0.052, "#1c1a1a", "#b0a694", tipfrom=0.45, sides=14)
    d = (pts[0] - pts[1]).normalized()
    lathe(m, pts[0], [(0.05, 0.001), (0.036, 0.002), (0.03, -0.03), (0, -0.04)], lambda co, n: GREEN("#4c4038") if (co - pts[0]).length < 0.04 else GREEN("#c8bca4"), "detail", n=14, axis=d)
    for k in range(3):
        q = pts[1 + k]
        e = (pts[2 + k] - pts[1 + k]).normalized()
        s = e.cross(UP).normalized()
        r = 0.0525 - 0.0006 * k
        tube(m, [q + (s * math.cos(a) + s.cross(e) * math.sin(a)) * r for a in [j * math.tau / 14 for j in range(15)]], [0.0035] * 15, "detail", sides=3, colfn=lambda f, th, co: GREEN("#7c7060"))
    lift(m, 0.0)


def raven_feather(m, rng):
    """Three black quills with a cold blue sheen."""
    for x, y, yaw, ln, z in ((-0.21, 0.03, 0.12, 0.44, 0.022), (-0.19, -0.05, -0.16, 0.38, 0.016), (-0.14, 0.09, 0.42, 0.3, 0.012)):
        feather_(m, rng, V((x, y, z)), yaw, ln, GREEN("#24262c"), GREEN("#4c5a70"))
    m.faces = [(f[0], f[1], f[2], "gloss_horn" if f[3] == "detail" else f[3], f[4]) for f in m.faces]
    I.cord(m, (-0.15, 0.022, 0.022), X, 0.018, 3, 0.005, "#6c3430")


# ================================================================ of the Hexed, the witches and the Reeve

def straws(m, rng, c, n, r, ln, tones=("#a09878", "#8c866c", "#b0a888")):
    for k in range(n):
        z = 1 - 2 * (k + 0.5) / n
        o = V((math.cos(k * 2.4) * math.sqrt(1 - z * z), math.sin(k * 2.4) * math.sqrt(1 - z * z), z))
        d = (o + rand_unit(rng) * 0.6).normalized()
        p = V(c) + V((o.x * r[0], o.y * r[1], o.z * r[2])) * 0.85
        q = mulc(GREEN(rng.choice(tones)), rng.uniform(0.8, 1.1))
        tube(m, [p, p + d * ln * rng.uniform(0.5, 1.0)], [0.0035, 0.0022], "detail", sides=3, colfn=lambda f, th, co, q=q: mulc(q, 0.6 + 0.5 * f))


def straw_heart(m, rng):
    """What beat in a scarecrow: a fist of wound straw, red thread round it, a rusty nail through."""
    c = V((0, 0, 0.1))
    knob(m, c, 0.105, "stalks", lambda co, n: mulc(GREEN("#948c70"), 0.5 + 0.4 * max(0, n.z)), 0.15, 1.5, 3, 0.9, 2, 180, 0.25)
    for k in range(26):  # the winding
        ax = V((math.cos(k * 2.4) * 0.8, math.sin(k * 2.4) * 0.8, 0.5 * math.sin(k * 1.3))).normalized()
        x = ax.orthogonal().normalized()
        y = ax.cross(x)
        a0, r = rng.uniform(0, 6), rng.uniform(0.103, 0.116)
        o = ax * rng.uniform(-0.05, 0.05)
        q = mulc(GREEN(rng.choice(("#a89f80", "#8c856a", "#b8b090"))), rng.uniform(0.8, 1.1))
        tube(m, [c + o + V((p.x, p.y, p.z * 0.9)) for p in [(x * math.cos(a0 + j * 0.42) + y * math.sin(a0 + j * 0.42)) * math.sqrt(max(0.001, r * r - o.length_squared)) for j in range(9)]], [0.002] + [0.0065] * 7 + [0.002], "detail", sides=4, colfn=lambda f, th, co, q=q: mulc(q, 0.8 + 0.3 * math.sin(th)))
    for ax in (V((1, 0.25, 0.1)), V((0.2, 1, -0.2)), V((0.7, -0.7, 0.4))):
        ax.normalize()
        x = ax.orthogonal().normalized()
        y = ax.cross(x)
        line(m, [c + V((p.x, p.y, p.z * 0.92)) for p in [(x * math.cos(j * 0.45) + y * math.sin(j * 0.45)) * 0.121 for j in range(15)]], 0.0045, "#8c3430")
    straws(m, rng, c, 34, (0.11, 0.11, 0.1), 0.07)
    d = V((0.55, -0.5, -0.5)).normalized()
    ir = lambda f, th, co: mixc(GREEN("#5c5450"), GREEN("#7c4836"), smooth01(0.4 + nz(co, 30)))  # noqa: E731
    tube(m, [c - d * 0.17, c + d * 0.13], [0.008, 0.004], "metal_rust", sides=5, colfn=ir)
    lathe(m, c - d * 0.17, [(0, -0.008), (0.018, -0.006), (0.018, 0.003), (0, 0.004)], lambda co, n: ir(0, 0, co), "metal_rust", n=7, axis=d)
    lift(m)


def hexed_sack(m, rng):
    """The hood of a Hexed, empty: two holes, a sewn mouth, the rope that shut it."""
    s = 6.0
    col = lambda co: mulc(mixc(GREEN("#a49c94"), GREEN("#5c5650"), smooth01(0.35 + 1.3 * N(co, 7, s))), 0.95)  # noqa: E731
    g = []
    for i in range(12):
        t = i / 11
        x = -0.17 + 0.36 * t
        w = 0.135 * (1 - (1 - t) ** 4 * 0.95) ** 0.5 * (1 - 0.42 * math.exp(-((t - 0.76) / 0.08) ** 2)) * (1 + 0.12 * max(0, t - 0.8) * 5)
        h = 0.056 * (1 - (1 - t) ** 3.5) ** 0.5 * (1 - 0.5 * math.exp(-((t - 0.76) / 0.08) ** 2)) * (1 - 0.45 * max(0, t - 0.8) * 5)
        g.append([V((x + 0.012 * N((a, t, 0), 2, s), math.cos(a) * w * (1 + 0.09 * N((math.cos(a), math.sin(a), t * 3), 2.2, s)), 0.004 + h * (1 + math.sin(a)) * (1 + 0.16 * N((math.cos(a) * 1.5, t * 5, math.sin(a)), 1.6, s)))) for a in [j * math.tau / 18 for j in range(19)]])
    G.sheet(m, g, "sack", lambda co, t: col(co), 0.3, outward=lambda q: V((0, q.y, q.z - 0.07)), back=GREEN("#2c241e"))
    k0 = M()
    k0.verts, k0.faces = list(m.verts), list(m.faces)
    on = lambda x, y, o=0.003: (lambda h: h[0] + UP * o)(P.L.hit(k0, (x, y, 1), -UP))  # noqa: E731
    for sy in (-1, 1):  # the eyes: burnt-edged holes, not quite level
        cx, cy = -0.03 + 0.01 * sy, 0.05 * sy
        r = 0.029 if sy > 0 else 0.024
        rim = [V((cx + math.cos(a) * r * 0.85, cy + math.sin(a) * r * (1 + 0.15 * math.sin(a * 3)), 0)) for a in [j * math.tau / 10 for j in range(10)]]
        mid = on(cx, cy, 0.004)
        for j in range(10):
            a, b = on(rim[j].x, rim[j].y), on(rim[(j + 1) % 10].x, rim[(j + 1) % 10].y)
            quad3 = [mid, a, b]
            m.face([m.v(p) for p in quad3], [(0, 0), (0.1, 0), (0.1, 0.1)], [GREEN("#0c0a08"), GREEN("#1c1612"), GREEN("#1c1612")], "detail", [UP] * 3)
        line(m, [on(p.x, p.y, 0.003) for p in rim + rim[:1]], 0.0032, "#4c4034", 4)
    mouth = [(0.03 + 0.008 * math.sin(j * 1.1), -0.06 + 0.12 * j / 8) for j in range(9)]
    line(m, [on(x, y) for x, y in mouth], 0.003, "#33281f", 4)
    for x, y in mouth[1:-1]:
        line(m, [on(x - 0.016, y + 0.003), on(x, y, 0.006), on(x + 0.016, y - 0.003)], 0.0026, "#5c3430", 4)
    x = 0.105
    loop = [on(x + 0.004 * math.sin(j), -0.082 + 0.164 * j / 9, 0.006) for j in range(10)]
    for o in (0, 0.017):
        line(m, [V((0, 0, 0)) + p + X * o for p in loop], 0.0085, "#8c7c62", 6)
    line(m, [loop[2], loop[2] + V((0.05, -0.02, 0.004)), V((0.17, -0.13, 0.012)), V((0.1, -0.19, 0.01)), V((-0.02, -0.17, 0.01))], 0.0085, "#8c7c62", 6, 4)
    lift(m, 0.0)
    q = Matrix.Rotation(-math.pi / 2, 3, "Z")
    m.verts = [q @ p for p in m.verts]
    m.faces = [f if f[4] is None else (f[0], f[1], f[2], f[3], tuple(q @ V(n) for n in f[4])) for f in m.faces]


def braid(m, rng, pts, r, cols, twist=3.0):
    """Three strands plaited along points."""
    pts = [V(p) for p in pts]
    n = len(pts)
    for k in range(3):
        out = []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            s = d.cross(UP).normalized()
            u = s.cross(d)
            a = i * 0.85 + k * math.tau / 3
            out.append(p + s * math.cos(a) * r * 1.15 + u * math.sin(2 * a) * r * 0.55)
        c = GREEN(cols[k % len(cols)])
        tube(m, out, [r * 0.95] * n, "gloss_horn", sides=6, colfn=lambda f, th, co, c=c: mulc(c, 0.8 + 0.3 * math.sin(f * 200 + th * 3)))


def witch_hair_charm(m, rng):
    """A ring plaited of black and grey hair; from it hang a holed stone, a knucklebone and a feather."""
    ring = [V((math.cos(a) * 0.105 - 0.05, math.sin(a) * 0.095 + 0.03, 0.022)) for a in [j * math.tau / 34 for j in range(35)]]
    braid(m, rng, ring, 0.0125, ("#2c2a2c", "#74706c", "#38302c"))
    for a, e in ((-0.3, (0.17, -0.02)), (-0.95, (0.12, -0.13)), (-1.6, (-0.03, -0.17))):
        p = V((math.cos(a) * 0.11 - 0.05, math.sin(a) * 0.1 + 0.03, 0.03))
        line(m, [p + V((0, 0, 0.008)), p.lerp(V((*e, 0.008)), 0.5) + UP * 0.004, V((*e, 0.012))], 0.0032, "#6c3430", 4)
        lathe(m, p, [(0.0165, -0.012), (0.019, 0), (0.0165, 0.012)], lambda co, n: RED, "detail", n=9, axis=V((-math.sin(a), math.cos(a), 0)))
    c, n = V((0.19, -0.022, 0.016)), 12
    for k in range(n):  # the holed stone
        a, b = k * math.tau / n, (k + 1) * math.tau / n
        o = lambda q, r, z: c + V((math.cos(q) * r * 1.15, math.sin(q) * r, z))  # noqa: E731
        ringp = ((0.011, 0.0), (0.014, 0.012), (0.026, 0.012), (0.034, 0.0), (0.026, -0.012))
        for (r0, z0), (r1, z1) in zip(ringp, ringp[1:]):
            q = [o(a, r0, z0), o(a, r1, z1), o(b, r1, z1), o(b, r0, z0)]
            nn = (q[1] - q[0]).cross(q[2] - q[0]).normalized()
            if nn.z < 0 and z0 >= 0 and r0 < 0.03:
                q, nn = q[::-1], -nn
            m.face([m.v(p) for p in q], [(p.x * 5, p.y * 5) for p in q], [mulc(GREEN("#8c9094"), 0.9 + 0.3 * nz(p, 30)) for p in q], "greystone", [nn] * 4)
    bone_ = lambda f, th, co: mulc(GREEN("#c4b89c"), 0.85 + 0.2 * nz(co, 30))  # noqa: E731
    tube(m, [V((0.1, -0.13, 0.014)), V((0.125, -0.15, 0.014)), V((0.15, -0.17, 0.014))], [0.015, 0.0085, 0.014], "detail", sides=7, colfn=bone_, cap0="round", cap1="round")
    feather_(m, rng, V((-0.03, -0.165, 0.012)), -0.5, 0.17, GREEN("#26282e"), GREEN("#545c68"))
    lift(m)


def last_sheaf(m, rng):
    """THE LAST SHEAF, that the Reeve sold: small, heavy, grey with the years, tied with a blood-red band under his iron seal. The fog still sits in some of its ears."""
    h, lean = 0.36, V((0.08, 0, 1)).normalized()
    pale = GREEN("#b4ae94")
    prof = [(0.125, 0.0), (0.098, 0.08), (0.066, 0.17), (0.07, 0.21), (0.1, 0.3), (0.05, 0.34)]
    tube(m, [lean * z for _, z in prof], [r for r, _ in prof], "stalks", sides=14, tex_w=0.22, tex_h=0.4, colfn=lambda f, th, co: mulc(pale, (0.42 + 0.45 * f) * (0.9 + 0.15 * math.sin(th * 5))), rfn=lambda i, th: 1 + 0.06 * math.sin(th * 5 + i))
    for k in range(52):  # loose straws of the skirt and the crown
        a, q = k * 2.4, 0.6 + 0.4 * math.sqrt(rng.random())
        o = flat(a)
        pts = [o * 0.14 * q + UP * 0.004, o * 0.074 * q + lean * 0.165, o * 0.115 * q + lean * h * rng.uniform(0.85, 1.05)]
        pts[1] = lean * 0.18 + o * 0.071
        c = mulc(pale, rng.uniform(0.65, 1.05))
        tube(m, pts, [0.0045, 0.004, 0.0034], "detail", sides=3, colfn=lambda f, th, co, c=c: mulc(c, 0.6 + 0.4 * f))
    for k in range(24):
        a, q = k * 2.4, math.sqrt((k + 0.5) / 24)
        o = flat(a)
        p = lean * h * (1.02 - 0.12 * q) + o * 0.115 * q
        GG.ear(m, rng, p, UP * (1.1 - 0.5 * q) + o * q, 0.12, mulc(pale, rng.uniform(0.85, 1.15)))
        if k % 5 == 1:
            for j in range(2):
                R.ball(m, p + (UP * (1.1 - 0.5 * q) + o * q) * (0.05 + 0.03 * j) + o * 0.012, 0.0075, GREEN("#c4d4cc"), "glow_wisp", sub=1)
    ringp = [lean * (0.178 + 0.03 * t) for t in (0, 0.33, 0.66, 1)]
    for c in ringp:  # the band
        line(m, [c + flat(j * math.tau / 16) * 0.0785 for j in range(17)], 0.0085, "#7c2c28", 5)
    for sx in (-1, 1):
        prof_ = [V((0.0, -0.085, 0.19)), V((sx * 0.02, -0.1, 0.13)), V((sx * 0.035, -0.105, 0.07)), V((sx * 0.055, -0.13, 0.02))]
        G.sheet(m, [[p - X * 0.014, p + X * 0.014] for p in prof_], "homespun", lambda co, t: mulc(RED, 1.6 - 0.5 * t), 0.3, outward=lambda q: -Y + UP * 0.2, back=mulc(RED, 0.8))
    ir = lambda co, n: mulc(mixc(GREEN("#4c4a4a"), GREEN("#6c4434"), smooth01(nz(co, 34) * 2)), 0.8 + 0.3 * max(0, -n.y))  # noqa: E731
    lathe(m, (0.012, -0.084, 0.192), [(0.0, -0.006), (0.037, -0.006), (0.037, 0.005), (0.03, 0.008), (0.028, 0.004), (0, 0.004)], ir, "metal_iron", n=14, axis=-Y)
    for a in (-0.5, 0, 0.5):  # a sheaf on the seal
        d = V((math.sin(a), 0, math.cos(a)))
        c = V((0.012, -0.0895, 0.184))
        tube(m, [c - d * 0.012, c + d * 0.024], [0.0028, 0.0045], "metal_iron", sides=4, colfn=lambda f, th, co: GREEN("#8c8880"))
    lift(m, 0.0)


# ================================================================ chests: parts

IRONC = metal("#5c5a58", "#5c3c2e", 0.75)
DARKIRON = metal("#454546", "#4c342a", 0.5)
BRASSY = metal("#8c7c58", "#4c4434", 0.7)


def iron_strap(m, pts, x, half=0.022, thick=0.006, col=IRONC, rivets=True, every=0.1, mat="metal_iron", lift_=0.0):
    pts = [V((0, *p)) if len(p) == 2 else V(p) for p in pts]
    arch_band(m, x, half, pts, thick, mat, col, lift_)
    if rivets:
        ns, L_ = normals2(pts), 0.0
        nxt = every / 2
        for a, b, n in zip(pts, pts[1:], ns):
            ln = (b - a).length
            while nxt < L_ + ln:
                p = a.lerp(b, (nxt - L_) / ln)
                n2 = V((0, -(b - a).z, (b - a).y)).normalized()
                stud(m, p + n2 * (thick + lift_) + X * x, n2, half * 0.42, "#6c6862", mat)
                nxt += every
            L_ += ln


def front_strap(m, x, y, z0, z1, **kw):
    iron_strap(m, [(y, z0), (y, z1)], x, **kw)


def padlock(m, at, s=1.0, col=IRONC, mat="metal_iron"):
    at = V(at)
    tube(m, [at + V((math.cos(a) * 0.021 * s, 0, math.sin(a) * 0.026 * s)) for a in [math.pi * k / 7 for k in range(8)]], [0.0055 * s] * 8, mat, sides=5, colfn=lambda f, th, co: GREEN("#74706a"))
    box(m, at - UP * 0.03 * s, (0.034 * s, 0.014 * s, 0.032 * s), mat, col, bev=0.007 * s)
    box(m, at + V((0, -0.0145 * s, -0.034 * s)), (0.004 * s, 0.0012, 0.011 * s), "detail", GREEN("#0c0a08"), bev=0.0005)


def lid_boards(m, rng, w, pts, t, mat_tint, rows=None):
    """A bowed lid of long staves laid over the cross-section pts, dark inside."""
    ns = normals2(pts)
    for a, b in zip(pts, pts[1:]):
        c = (a + b) / 2
        n = V((0, -(b - a).z, (b - a).y)).normalized()
        beam(m, rng, c - X * w / 2 + n * t / 2, c + X * w / 2 + n * t / 2, (b - a).length + 0.006, t, n, mat_tint, bevel=0.005, wear=0.8)
    return ns


def coins_(m, rng, c, reach, n, col="#a8a49c", mat="metal_pewter"):
    TR.hoard(m, rng, c, reach, n, GREEN(col), mat)


def grainheap(m, rng, c, r, h, n=60, col="#a49c80"):
    """A heap of barley corn."""
    c = V(c)
    q = GREEN(col)
    top = lambda x, y: h * max(0.0, 1 - x * x - y * y) ** 0.8  # noqa: E731
    g = [[c + V((x * r[0], y * r[1], top(x * 0.8, y * 0.8) + 0.004 * nz((x, y, 0), 9))) for x in [-1 + k / 5 for k in range(11)]] for y in [-1 + k / 4 for k in range(9)]]
    G.sheet(m, g, "detail", lambda co, t: mulc(q, 0.55 + 0.7 * abs(nz(co, 110))), 0.2, outward=lambda p: UP)
    for _ in range(n):
        x, y = rng.uniform(-0.9, 0.9), rng.uniform(-0.9, 0.9)
        R.ball(m, c + V((x * r[0], y * r[1], top(x * 0.8, y * 0.8))), 0.0085, mulc(q, rng.uniform(0.7, 1.15)), squash=0.6, sub=0)


# ================================================================ chests

def farm_chest(rng):
    """A farmer's dowry chest: blue-grey panels with faded flowers in white and red, a date, turned feet, linen inside that nobody took."""
    b, l = M(), M()
    w, d, h, z0 = 1.02, 0.52, 0.47, 0.075
    oak = "#9c9084"
    boards(b, rng, w - 0.03, d - 0.03, z0, h, 2, 0.026, "#7c8894")
    for sx in (-1, 1):
        for sy in (-1, 1):
            beam(b, rng, (sx * (w / 2 - 0.03), sy * (d / 2 - 0.03), z0 - 0.01), (sx * (w / 2 - 0.03), sy * (d / 2 - 0.03), h), 0.068, 0.068, Y, oak, bevel=0.008)
            lathe(b, (sx * (w / 2 - 0.04), sy * (d / 2 - 0.04), 0), [(0.026, 0), (0.044, 0.018), (0.046, 0.036), (0.03, 0.054), (0.038, 0.07)], lambda co, n: mulc(GREEN("#5c5046"), 0.8 + 0.3 * n.z), "detail", n=10)
    for y in (-d / 2 + 0.006, d / 2 - 0.006):
        for z, hh in ((z0 + 0.024, 0.05), (h - 0.02, 0.04)):
            beam(b, rng, (-w / 2 + 0.06, y, z), (w / 2 - 0.06, y, z), hh, 0.034, Y, oak, bevel=0.007)
        for x in (-0.17, 0.17):
            beam(b, rng, (x, y, z0 + 0.04), (x, y, h - 0.03), 0.048, 0.03, Y, oak, ends=False, bevel=0.006)
    for sx in (-1, 1):
        for z in (z0 + 0.024, h - 0.02):
            beam(b, rng, (sx * (w / 2 - 0.008), -d / 2 + 0.06, z), (sx * (w / 2 - 0.008), d / 2 - 0.06, z), 0.046, 0.03, X, oak, bevel=0.007)
        handle(b, sx * (w / 2 + 0.006), 0.3, 0.08, 0.05, 0.05, "#5c5854", "metal_iron", 0.009)
    y = -d / 2 + 0.0125  # paint lies on the panels
    pale, red, leaf_, blue = GREEN("#c4bcac"), GREEN("#8c4840"), GREEN("#55694f"), GREEN("#384654")

    def petal(c, a, ln, wd, col, k=0.0):
        dd, s = V((math.sin(a), 0, math.cos(a))), V((math.cos(a), 0, -math.sin(a)))
        c = V((c[0], y - 0.0015 - k, c[1]))
        pts = [c, c + dd * ln * 0.4 + s * wd, c + dd * ln * 0.8 + s * wd * 0.7, c + dd * ln, c + dd * ln * 0.8 - s * wd * 0.7, c + dd * ln * 0.4 - s * wd]
        if (pts[1] - pts[0]).cross(pts[2] - pts[0]).dot(Y) > 0:
            pts = pts[::-1]
        b.face([b.v(p) for p in pts], [(p.x * 2, p.z * 2) for p in pts], [mulc(col, 0.8 + 0.7 * nz(p, 30)) for p in pts], "detail", [-Y] * 6)
    for cx in (-0.325, 0.325):
        zb = z0 + 0.06
        for a, ln in ((0, 0.2), (-0.42, 0.17), (0.42, 0.17)):
            tip = (cx + math.sin(a) * ln, zb + math.cos(a) * ln)
            petal((cx, zb), a, ln, 0.004, leaf_)
            for da, col in ((-0.55, red if a == 0 else pale), (0.55, red if a == 0 else pale), (0, pale if a == 0 else red)):
                petal((tip[0], tip[1]), a + da, 0.062, 0.016, col, 0.0008)
        for a in (-1.15, 1.15):
            petal((cx, zb + 0.03), a, 0.1, 0.014, leaf_)
    for k in range(8):  # the wheel in the middle
        petal((0, 0.285), k * math.tau / 8, 0.085, 0.017, pale if k % 2 else red)
    lathe(b, (0, y - 0.001, 0.285), [(0.021, 0), (0, 0.003)], lambda co, n: blue, "detail", n=10, axis=-Y)
    lining(b, w / 2 - 0.045, d / 2 - 0.045, z0 + 0.02, h - 0.004, "#33281f")
    zf = h - 0.13  # what is in it
    box(b, (0, 0, zf - 0.03), (w / 2 - 0.05, d / 2 - 0.05, 0.02), "homespun", GREEN("#8c8478"))
    for x, cols in ((-0.28, ("#c4bcac", "#a89c90", "#c8c4b8")), (0.0, ("#74808c", "#c4bcac"))):
        z = zf - 0.01
        for c in cols:
            z = cloth_fold(b, rng, 0.23, 0.3, 2, lambda p, c=c: mulc(GREEN(c), 0.85 + 0.25 * nz(p, 9)), GREEN(c), "homespun", 0.017, (x, 0.0, z), rng.uniform(-0.05, 0.05))
        line(b, [(x - 0.03, -0.165, z - 0.03), (x - 0.03, -0.15, z + 0.004), (x - 0.03, 0.15, z + 0.004)], 0.005, "#7c3430", 4)
    coins_(b, rng, (0.3, -0.09, zf - 0.008), (0.13, 0.09, 0.05), 26)
    merge(b, wormwood, rng, put((0.31, 0.1, zf), 0.3, 0.55))
    # lid: two broad boards in a frame
    z = h + 0.018
    for k in range(3):
        yy = (-1 + k) * (d + 0.03) / 3
        beam(l, rng, (-w / 2 - 0.02, yy, z), (w / 2 + 0.02, yy, z), (d + 0.03) / 3 - 0.004, 0.034, UP, "#7c8894" if k == 1 else oak, bevel=0.009)
    for x in (-w / 2 + 0.03, w / 2 - 0.03):
        beam(l, rng, (x, -d / 2 - 0.02, z + 0.026), (x, d / 2 + 0.015, z + 0.026), 0.075, 0.026, UP, oak, bevel=0.008)
    for x in (-0.3, 0.3):
        iron_strap(l, [(-d / 2 - 0.018, z - 0.012), (-d / 2 - 0.018, z + 0.0175), (0, z + 0.0175), (d / 2 + 0.018, z + 0.0175), (d / 2 + 0.018, z - 0.012)], x, 0.019, every=0.13)
    box(l, (0, -d / 2 - 0.02, z - 0.03), (0.034, 0.005, 0.055), "metal_iron", IRONC, bev=0.003)
    stud(l, (0, -d / 2 - 0.025, z - 0.05), -Y, 0.014)
    return b, l, V((0, d / 2, h))


def tooth(m, a, d, ln, r=0.013):
    """A square iron tooth of a harrow."""
    a, d = V(a), V(d).normalized()
    tube(m, [a - d * 0.03, a + d * ln * 0.55, a + d * ln], [r * 1.15, r * 0.72, 0.001], "metal_rust", sides=4, colfn=lambda f, th, co: mixc(GREEN("#4c4a4a"), GREEN("#54392f"), smooth01(0.3 + nz(co, 24) * 1.4)), cap0="flat", cap_mat="metal_rust")


def hexed_chest(rng):
    """Nailed together in the dark out of barn boards, sacking and the teeth of a harrow, by somebody with a sack on the head."""
    b, l = M(), M()
    w, d, h = 0.98, 0.56, 0.42
    tints = ("#8c8278", "#74706c", "#9c9080", "#6c645c", "#847c74")
    for sy in (-1, 1):  # upright boards of all lengths
        x = -w / 2
        while x < w / 2 - 0.03:
            bw = min(rng.uniform(0.11, 0.18), w / 2 - x)
            top = h + (rng.uniform(-0.02, 0.0) if sy > 0 else rng.uniform(-0.035, 0.0))
            tl = rng.uniform(-0.018, 0.018)
            beam(b, rng, (x + bw / 2, sy * (d / 2 - 0.013), rng.uniform(-0.005, 0.01)), (x + bw / 2 + tl, sy * (d / 2 - 0.013), top), bw - 0.008, 0.026, Y, rng.choice(tints), bevel=0.006, wear=1.6)
            x += bw
    for sx in (-1, 1):
        for j in range(3):
            beam(b, rng, (sx * (w / 2 - 0.0), -d / 2 - 0.02 + rng.uniform(-0.03, 0.02), 0.075 + j * 0.135), (sx * (w / 2 - 0.0), d / 2 + 0.02 + rng.uniform(-0.02, 0.03), 0.07 + j * 0.135 + rng.uniform(-0.015, 0.02)), 0.12, 0.028, X, rng.choice(tints), bevel=0.006, wear=1.6)
    for z, tl in ((0.1, 0.022), (0.315, -0.018)):  # the harrow's own bars with their teeth
        for sy in (-1, 1):
            y = sy * (d / 2 + 0.022)
            beam(b, rng, (-w / 2 - 0.06, y, z - tl), (w / 2 + 0.05, y, z + tl), 0.062, 0.05, Y, "#5c544c", bevel=0.009, wear=1.5)
            for k in range(6 if sy < 0 else 0):
                x = -w / 2 + 0.05 + k * (w - 0.1) / 5
                if (z > 0.2 and k in (2, 3)) or (z < 0.2 and k == 4):
                    continue
                tooth(b, (x, y - 0.02, z - tl + 2 * tl * (x / w + 0.5)), (rng.uniform(-0.12, 0.12), -1, rng.uniform(-0.1, 0.25)), rng.uniform(0.075, 0.1))
    G.sheet(b, [[V((-0.36 + 0.2 * k / 4 + 0.01 * math.sin(j * 2), -d / 2 - 0.003 - 0.004 * math.sin(k + j), 0.27 - 0.13 * j / 3 + 0.012 * math.sin(k * 2.0) * (j == 3))) for k in range(5)] for j in range(4)], "sack", lambda co, t: mulc(GREEN("#a49c94"), 0.85 + 0.2 * nz(co, 12)), 0.3, outward=lambda q: -Y)
    for x, z in ((-0.35, 0.26), (-0.17, 0.262), (-0.345, 0.15), (-0.175, 0.15)):
        stud(b, (x, -d / 2 - 0.006, z), -Y, 0.01, "#54504c", "metal_rust")
    lining(b, w / 2 - 0.03, d / 2 - 0.032, 0.03, h - 0.03, "#2c241c")
    zf = h - 0.215
    box(b, (0, 0, zf - 0.02), (w / 2 - 0.035, d / 2 - 0.035, 0.015), "stalks", lambda co, n: mulc(GREEN("#8c8468"), 0.7 + 0.3 * nz(co, 12)))
    for k in range(60):  # it is stuffed with straw
        p = V((rng.uniform(-0.42, 0.42), rng.uniform(-0.21, 0.21), zf + rng.uniform(-0.005, 0.03)))
        o = flat(rng.uniform(0, 6.3), rng.uniform(-0.15, 0.3))
        q = mulc(GREEN(rng.choice(("#a09878", "#8c866c"))), rng.uniform(0.7, 1.1))
        e = p + o * 0.09
        tube(b, [p - o * 0.06, V((max(-0.45, min(0.45, e.x)), max(-0.23, min(0.23, e.y)), e.z))], [0.0035, 0.003], "detail", sides=3, colfn=lambda f, th, co, q=q: q)
    merge(b, hexed_sack, rng, put((-0.22, 0.02, zf + 0.015), 0.5, 0.95))
    coins_(b, rng, (0.12, -0.08, zf + 0.0), (0.13, 0.1, 0.06), 28)
    merge(b, straw_heart, rng, put((0.3, 0.06, zf), 0.4, 0.8))
    # lid: four boards of different length, cross battens, teeth upward like a harrow left lying
    z = h + 0.016
    ys = [-d / 2 - 0.03 + (d + 0.06) * (k + 0.5) / 4 for k in range(4)]
    for k, y in enumerate(ys):
        beam(l, rng, (-w / 2 - rng.uniform(0.0, 0.07), y, z + rng.uniform(-0.003, 0.005)), (w / 2 + rng.uniform(0.0, 0.07), y + rng.uniform(-0.01, 0.01), z + rng.uniform(-0.003, 0.005)), (d + 0.06) / 4 - 0.01, 0.03, UP, tints[k], bevel=0.006, wear=1.8)
    for x, s in ((-0.32, 0.03), (0.3, -0.035)):
        beam(l, rng, (x - s, -d / 2 - 0.045, z + 0.034), (x + s, d / 2 + 0.03, z + 0.034), 0.07, 0.042, UP, "#5c544c", bevel=0.009, wear=1.5)
        for k in range(4):
            if (x < 0 and k == 2):
                continue
            q = k / 3
            tooth(l, (x - s + 2 * s * q, -d / 2 + 0.03 + (d - 0.06) * q, z + 0.055), (rng.uniform(-0.2, 0.2), rng.uniform(-0.15, 0.15), 1), rng.uniform(0.08, 0.115))
    rp = [V((0.02, -d / 2 - 0.055, z - 0.12)), V((0.0, -d / 2 - 0.06, z - 0.02)), V((0.0, -d / 2 - 0.04, z + 0.028)), V((0.02, 0, z + 0.03)), V((-0.01, d / 2, z + 0.028))]
    line(l, rp, 0.014, "#8c7c62", 6, 3)  # rope for a latch
    line(l, [p + X * 0.032 for p in rp], 0.014, "#8c7c62", 6, 3)
    R.ball(l, V((0.03, -d / 2 - 0.066, z - 0.135)), 0.03, GREEN("#8c7c62"), sub=1)
    straws(l, rng, (0.03, -d / 2 - 0.066, z - 0.165), 12, (0.012, 0.012, 0.012), 0.07)
    return b, l, V((0, d / 2, h))


def witch_chest(rng):
    """A witch's basket trunk that seems about to walk off on four root feet. A candle burns green on its lid, charms knock on its side."""
    b, l = M(), M()
    a_, c_, z0, h = 0.44, 0.27, 0.17, 0.5
    n = 32
    s = 3.0
    e = lambda t, k, z: V((math.copysign(abs(math.cos(t)) ** 0.72, math.cos(t)) * a_ * k, math.copysign(abs(math.sin(t)) ** 0.72, math.sin(t)) * c_ * k, z))  # noqa: E731
    wick = lambda co, t: mulc(mixc(GREEN("#8c7c68"), GREEN("#5c5244"), smooth01(0.4 + nz(co, 5, s))), 0.75 + 0.3 * smooth01((co.z - z0) * 5))  # noqa: E731
    bul = lambda q: 0.84 + 0.2 * math.sin(math.pi * (0.12 + 0.72 * q))  # noqa: E731
    g = [[e(j * math.tau / n, bul(i / 6), z0 + (h - z0) * i / 6) for j in range(n + 1)] for i in range(7)]
    G.sheet(b, g, "wicker", wick, 0.42, outward=lambda q: V((q.x, q.y * 2, 0)), back=GREEN("#3c3228"))
    G.sheet(b, [[e(j * math.tau / n, k, z0 + 0.01) for j in range(n + 1)] for k in (0.01, bul(0))], "wicker", lambda co, t: GREEN("#4c4034"), 0.4, outward=lambda q: UP, back=GREEN("#4c4034"))
    rod = lambda m, k, z, r, tone="#7c6c58", tw=1.0: [tube(m, [e(j * math.tau / 36, k, z) + V((0, 0, math.sin(j * 1.1 + ph) * r * 0.55 * tw)) + e(j * math.tau / 36, 1, 0).normalized() * math.cos(j * 1.1 + ph) * r * 0.55 * tw for j in range(37)], [r * 0.75] * 37, "bark_dead", sides=4, colfn=lambda f, th, co: mulc(GREEN(tone), 0.85 + 0.3 * math.sin(f * 90))) for ph in (0, math.pi)]  # noqa: E731
    rod(b, bul(1) + 0.01, h, 0.019)
    rod(b, bul(0) + 0.01, z0 + 0.005, 0.02, "#6c5c4a")
    rod(b, bul(0.5) + 0.012, z0 + (h - z0) * 0.55, 0.011, "#5c4c3c")
    for j in range(16):  # stakes
        t = (j + 0.5) * math.tau / 16
        tube(b, [e(t, bul(q) + 0.006, z0 + (h - z0) * q) for q in (0, 0.25, 0.5, 0.75, 1)], [0.0085] * 5, "bark_dead", sides=5, colfn=lambda f, th, co: GREEN("#74654f"))
    root = lambda f, th, co: mulc(mixc(GREEN("#7c6c5c"), GREEN("#3c3028"), smooth01(0.35 + 1.2 * nz(co, 12, s))), 0.9)  # noqa: E731
    for sx in (-1, 1):  # the feet: bent backwards like a hen's, three toes before, one behind
        for sy in (-1, 1):
            p = V((sx * a_ * 0.6, sy * c_ * 0.62, z0 + 0.02))
            fwd = V((sx * 0.35, sy * 0.9 if sy < 0 else 0.55, 0)).normalized()
            knee = p + V((sx * 0.065, 0.045 * sy, 0.035))
            hock = V((p.x + sx * 0.085, p.y + 0.05 * sy, 0.085))
            foot_ = V((p.x + sx * 0.075, p.y + 0.02 * sy, 0.028)) + fwd * 0.015
            tube(b, [p - V((sx * 0.06, 0, -0.03)), p + V((sx * 0.03, 0.02 * sy, 0.03)), knee, hock, foot_], [0.052, 0.05, 0.036, 0.024, 0.026], "bark_dead", sides=8, colfn=root, rfn=lambda i, th: 1 + 0.16 * math.sin(th * 3 + i))
            for q, ln in ((-0.75, 0.13), (0, 0.155), (0.75, 0.13), (math.pi, 0.075)):
                o = Matrix.Rotation(q, 3, "Z") @ fwd
                tube(b, [foot_, foot_ + o * ln * 0.45 + UP * 0.016, foot_ + o * ln * 0.8 - UP * 0.004, foot_ + o * ln * 1.08 - UP * 0.026], [0.02, 0.0165, 0.012, 0.0015], "bark_dead", sides=6, colfn=root)
    for x, kind in ((-0.27, 0), (-0.14, 1), (0.2, 2), (0.31, 0)):  # charms on the front
        y = -c_ * 1.05 - 0.012 * (1 - abs(x))
        ln = 0.1 + 0.05 * (kind == 1)
        t0 = V((x, y - 0.006, h - 0.012))
        line(b, [t0, t0 - UP * ln * 0.5 - Y * 0.003, t0 - UP * ln], 0.003, "#6c3430", 4)
        q = t0 - UP * ln
        if kind == 0:
            tube(b, [q, q - UP * 0.035, q - UP * 0.075], [0.012, 0.0065, 0.0115], "detail", sides=6, colfn=lambda f, th, co: GREEN("#bcb094"), cap0="round", cap1="round")
        elif kind == 1:
            for k in range(7):
                R.blade(b, q + UP * 0.03, V((0.5 * math.sin(k * 2.4), -0.15, -1)), -Y, 0.12, 0.04, "frost", GREEN("#5c6c5c"), GREEN("#98a898"), 0.2, segs=1)
        else:
            lathe(b, q - UP * 0.016, [(0.012, -0.009), (0.024, -0.007), (0.027, 0), (0.024, 0.007), (0.012, 0.009), (0.01, 0), (0.012, -0.009)], lambda co, n_: mulc(GREEN("#8c9094"), 0.9), "greystone", n=11, axis=Y)
    zf = h - 0.13  # inside: jars, herbs, eggs, a skull of a bird
    G.sheet(b, [[e(j * math.tau / n, k, zf + 0.006 * nz((j, k, 0), 1)) for j in range(n + 1)] for k in (0.01, 0.5, 0.95)], "homespun", lambda co, t: mulc(GREEN("#5c5450"), 0.8 + 0.4 * nz(co, 9)), 0.4, outward=lambda q: UP)
    for x, y, r, hh, col, mat in ((-0.24, 0.07, 0.045, 0.1, "#a8c8a4", "glow_witch"), (-0.13, 0.1, 0.036, 0.075, "#4c3c3c", "gloss_glass"), (-0.17, -0.06, 0.04, 0.085, "#5c6c5c", "gloss_glass")):
        c = GREEN(col)
        lathe(b, (x, y, zf), [(0, 0.004), (r * 0.8, 0.004), (r * 0.82, hh * 0.5), (0, hh * 0.52)], lambda co, n_, c=c: c, mat, n=10)
        lathe(b, (x, y, zf), [(r, 0.0), (r * 1.02, hh * 0.65), (r * 0.6, hh * 0.85), (r * 0.62, hh)], lambda co, n_: GREEN("#7c8880"), "gloss_glass", n=10) if mat != "glow_witch" else None
        lathe(b, (x, y, zf), [(r * 0.95, hh * 0.5), (r * 0.6, hh * 0.8), (r * 0.7, hh * 0.84), (r * 0.7, hh), (0, hh * 1.02)], lambda co, n_: mulc(GREEN("#7c6a54"), 0.8 + 0.3 * n_.z), "detail", n=10)
    merge(b, henbane, rng, put((0.12, 0.09, zf), 0.15, 0.62))
    merge(b, witch_hair_charm, rng, put((0.22, -0.08, zf), 0.4, 0.62))
    for k in range(4):
        R.ball(b, V((0.0 + 0.045 * (k % 2), -0.09 - 0.05 * (k // 2), zf)), 0.023, GREEN("#9ca4a0"), "gloss_horn", sub=2, squash=0.85)
    coins_(b, rng, (0.06, -0.02, zf - 0.004), (0.08, 0.05, 0.03), 14)
    # lid: a low woven dome, a crooked root for a handle, the candle in its wax
    kk = bul(1) + 0.03
    dome = lambda q: 0.125 * (1 - q ** 2.2)  # noqa: E731
    g = [[e(j * math.tau / n, max(0.004, q) * kk, h + 0.018 + dome(q)) for j in range(n + 1)] for q in (0, 0.25, 0.5, 0.72, 0.88, 1.0)]
    G.sheet(l, g, "wicker", lambda co, t: mulc(wick(co, t), 1.05), 0.42, outward=lambda q: V((q.x, q.y, 0.35)), back=GREEN("#3c3228"))
    rod(l, kk, h + 0.02, 0.017)
    rod(l, kk * 0.55, h + 0.02 + dome(0.55), 0.01, "#5c4c3c")
    for j in range(12):
        t = (j + 0.5) * math.tau / 12
        tube(l, [e(t, q * kk, h + 0.024 + dome(q)) for q in (0.05, 0.4, 0.75, 1.0)], [0.008] * 4, "bark_dead", sides=5, colfn=lambda f, th, co: GREEN("#74654f"))
    tube(l, [V((-0.17, 0.0, h + 0.1)), V((-0.13, -0.01, h + 0.18)), V((-0.02, 0.01, h + 0.205)), V((0.07, 0.0, h + 0.18)), V((0.11, 0.01, h + 0.11))], [0.024, 0.019, 0.017, 0.018, 0.024], "bark_dead", sides=7, colfn=root, rfn=lambda i, th: 1 + 0.16 * math.sin(th * 3 + i))
    wax = lambda co, n_: mulc(GREEN("#a8aa98"), 0.8 + 0.25 * max(0, n_.z))  # noqa: E731
    at = V((0.235, -0.03, h + 0.124))
    knob(l, at, 0.045, "gloss_salt", wax, 0.25, 2.5, 4, 0.2)
    for x, y, hh in ((0, 0, 0.1), (0.045, 0.035, 0.055)):
        lathe(l, at + V((x, y, 0)), [(0.024, 0), (0.02, 0.03), (0.0205, hh * 0.9), (0.014, hh), (0, hh * 0.96)], wax, "gloss_salt", n=9, bump=0.12, seed=x)
        lathe(l, at + V((x, y, hh + 0.004)), [(0, 0), (0.0068, 0.011), (0.005, 0.024), (0, 0.045)], lambda co, n_: GREEN("#d0ecc8"), "glow_witch", n=6)
    for a, zz in ((0.4, 0.05), (2.2, 0.06), (3.6, 0.045), (5.0, 0.055)):
        o = flat(a)
        line(l, [at + o * 0.021 + UP * 0.07, at + o * 0.024 + UP * 0.035, at + o * 0.04 + UP * 0.008], 0.005, "#b0b2a0", 5)
    line(l, [V((0, -c_ * kk - 0.008, h + 0.03)), V((0.004, -c_ * kk - 0.022, h - 0.02)), V((0.0, -c_ * kk - 0.012, h - 0.075))], 0.007, "#7c3430", 5)  # tied shut with red wool
    R.ball(l, V((0, -c_ * kk - 0.022, h - 0.095)), 0.024, RED, sub=1)
    return b, l, V((0, c_ * bul(1), h))


def kirk_chest(rng):
    """The kirk's alms chest: a trough hewn out of one oak, five iron bands, three locks for three wardens, a slot for coins in the lid worn bright by thumbs."""
    b, l = M(), M()
    w, d, h, z0 = 1.12, 0.5, 0.42, 0.05
    s = rng.uniform(0, 40)
    oak = lambda co, n: mulc(mixc(GREEN("#7c7874"), GREEN("#443f3b"), smooth01(0.4 + nz((co.x * 0.5, co.y * 3, co.z * 3), 4, s))), 1.35 * (0.6 + 0.4 * smooth01(co.z * 4)))  # noqa: E731
    # the hewn trunk: its section a barrel, facets of the adze
    sec = [(-0.42, 0.0), (-0.5, 0.12), (-0.52, 0.3), (-0.5, 0.55), (-0.47, 0.8), (-0.455, 1.0)]
    side = lambda q, sy: V((0, sy * -q[0] * d, z0 + q[1] * (h - z0)))  # noqa: E731
    xs = [-w / 2 + w * k / 14 for k in range(15)]
    adze = lambda p: 0.012 * nz((p.x * 3, p.z * 4, p.y), 2.3, s)  # noqa: E731
    for sy in (-1, 1):
        g = [[(lambda p: p + Y * sy * adze(p))(side(q, sy) + X * x) for q in sec] for x in xs]
        G.sheet(b, g, "timber", lambda co, t: oak(co, UP), 0.7, outward=lambda q, sy=sy: Y * sy)
        inner = [[V((x, sy * (d * 0.455 - 0.075), z)) for z in (z0 + 0.06, h)] for x in (-w / 2 + 0.1, w / 2 - 0.1)]
        G.sheet(b, inner, "timber", lambda co, t: mulc(oak(co, UP), 0.3 + 0.35 * smooth01((co.z - z0) / (h - z0))), 0.7, outward=lambda q, sy=sy: Y * -sy)
        rim = [[V((x, y, h)) for y in (sy * d * 0.455, sy * (d * 0.455 - 0.075))] for x in xs]
        G.sheet(b, rim, "timber", lambda co, t: mulc(oak(co, UP), 1.05), 0.7, outward=lambda q: UP)
    for sx in (-1, 1):
        ring_ = [side(q, -1) for q in sec] + [side(q, 1) for q in sec[::-1]]
        ctr = V((sx * w / 2, 0, h * 0.55))
        for p, q in zip(ring_, ring_[1:] + ring_[:1]):
            tri = [ctr, p + X * sx * w / 2, q + X * sx * w / 2]
            if (tri[1] - tri[0]).cross(tri[2] - tri[0]).x * sx < 0:
                tri = [tri[0], tri[2], tri[1]]
            b.face([b.v(v) for v in tri], [(0.5 + v.y * 1.7, 0.5 + (v.z - 0.23) * 1.9) for v in tri], [mulc(GREEN("#a89880"), 0.8)] * 3, "wood_end", [X * sx] * 3)
        G.sheet(b, [[V((sx * x, y, h)) for y in (-d * 0.455, d * 0.455)] for x in (w / 2 - 0.1, w / 2)], "timber", lambda co, t: oak(co, UP), 0.7, outward=lambda q: UP)
        G.sheet(b, [[V((sx * (w / 2 - 0.1), y, z)) for y in (-d * 0.31, d * 0.31)] for z in (z0 + 0.06, h)], "timber", lambda co, t: mulc(oak(co, UP), 0.3 + 0.35 * t), 0.7, outward=lambda q, sx=sx: X * -sx)
        beam(b, rng, (sx * w * 0.33, -d / 2 - 0.02, 0.03), (sx * w * 0.33, d / 2 + 0.02, 0.03), 0.12, 0.06, UP, "#5c5248", bevel=0.012)
        rr = 0.055
        c = V((sx * (w / 2 + 0.022), 0, 0.3))
        stud(b, c + UP * rr - X * sx * 0.018, X * sx, 0.024)
        tube(b, [c + V((0.01 * sx * math.sin(a), math.sin(a) * rr, math.cos(a) * rr)) for a in [k * math.tau / 14 for k in range(15)]], [0.0095] * 15, "metal_iron", sides=6, colfn=lambda f, th, co: GREEN("#5c5854"))
    quad(b, [V((-w / 2 + 0.1, -d * 0.31, z0 + 0.06)), V((w / 2 - 0.1, -d * 0.31, z0 + 0.06)), V((w / 2 - 0.1, d * 0.31, z0 + 0.06)), V((-w / 2 + 0.1, d * 0.31, z0 + 0.06))], UP, GREEN("#1c1612"))
    BX = (-0.46, -0.24, 0.0, 0.24, 0.46)
    for x in BX:
        for sy in (-1, 1):
            pts = [side(q, sy) + Y * sy * 0.008 for q in sec]
            iron_strap(b, [(p.y, p.z) for p in (pts[::-1] if sy < 0 else pts)][::(-1 if sy > 0 else 1)][::-1], x, 0.026, 0.007, DARKIRON, sy < 0, 0.115)
    zf = h - 0.13
    box(b, (0, 0, zf - 0.02), (w / 2 - 0.105, d * 0.31 - 0.003, 0.015), "homespun", lambda co, n: mulc(GREEN("#5c3434"), 0.8 + 0.5 * nz(co, 9)))
    coins_(b, rng, (0.16, 0, zf - 0.004), (0.24, 0.14, 0.085), 60)
    lathe(b, (-0.1, 0.05, zf), [(0.04, 0), (0.038, 0.006), (0.01, 0.018), (0.01, 0.05), (0.03, 0.07), (0.045, 0.1), (0.046, 0.13), (0.041, 0.128), (0.036, 0.1), (0, 0.075)], metal("#a8a8a4", "#5c5c58", 0.6), "metal_pewter", n=14)
    for k in range(6):
        y = -0.1 + 0.032 * k
        tube(b, [V((-0.42, y, zf + 0.014)), V((-0.21, y + rng.uniform(-0.01, 0.01), zf + 0.014))], [0.0135, 0.0135], "gloss_salt", sides=8, colfn=lambda f, th, co: GREEN("#bcb49c"), cap0="flat", cap1="flat", cap_mat="gloss_salt")
    # lid: half a trunk again
    H = h + 0.006
    n_ = 9
    pts = [V((0, p.y, p.z)) for p in arch(d * 0.93, 0.105, H, n_)]
    g = [[(lambda q: q + UP * adze(q) * 0.8)(p + X * x * (w + 0.02) / w) for p in pts] for x in xs]
    G.sheet(l, g, "timber", lambda co, t: mulc(oak(co, UP), 1.1), 0.7, outward=lambda q: V((0, q.y, q.z - H + 0.03)))
    G.sheet(l, [[V((x, y, H)) for y in (-d * 0.465, d * 0.465)] for x in (-w / 2 - 0.01, w / 2 + 0.01)], "timber", lambda co, t: mulc(oak(co, UP), 0.6), 0.7, outward=lambda q: -UP)
    for sx in (-1, 1):
        arch_end(l, sx * (w / 2 + 0.006), pts, 0.012, "wood_end", GREEN("#8c7e6a"))
    ns = normals2(pts)
    for x in BX:
        q = [V((0, pts[0].y - 0.012, H - 0.006))] + [p + n * 0.007 for p, n in zip(pts, ns)] + [V((0, pts[-1].y + 0.012, H - 0.006))]
        iron_strap(l, [(p.y, p.z) for p in q], x, 0.026, 0.007, DARKIRON, True, 0.1)
    for x in (-0.24, 0.0, 0.24):  # three hasps, three locks
        yy = pts[0].y - 0.026
        box(l, (x, yy, H - 0.03), (0.02, 0.005, 0.05), "metal_iron", DARKIRON, bev=0.003)
        padlock(l, (x, yy - 0.018, H - 0.085), 1.15 if x == 0 else 0.95, BRASSY if x == 0 else IRONC, "metal_iron")
    top = max(p.z for p in pts)
    box(l, (0.12, 0, top + 0.004), (0.07, 0.034, 0.008), "metal_iron", metal("#8c8882", "#5c4438", 0.4), bev=0.004)
    box(l, (0.12, 0, top + 0.0125), (0.042, 0.0065, 0.0015), "detail", GREEN("#060504"), bev=0.0005)
    for k, (x, y) in enumerate(((-0.12, 0.02), (-0.155, -0.02), (-0.36, 0.0))):  # burnt-down candles of those who came to ask
        hh = (0.045, 0.026, 0.06)[k]
        lathe(l, (x, y, top - 0.006), [(0.034, 0), (0.024, 0.008), (0.0185, 0.014), (0.018, hh), (0.012, hh + 0.004), (0, hh - 0.003)], lambda co, n: mulc(GREEN("#b8b09a"), 0.85 + 0.2 * n.z), "gloss_salt", n=9, bump=0.12, seed=k)
        tube(l, [V((x, y, top + hh - 0.01)), V((x + 0.003, y, top + hh + 0.01))], [0.002, 0.0015], "detail", sides=3, colfn=lambda f, th, co: GREEN("#16120e"))
    return b, l, V((0, d * 0.455, h))


def reeve_chest(rng):
    """The Reeve's tithe chest, a granary in little: slated hip roof for a lid, posts carved as sheaves, black iron and tarnished brass, the scales over the lock and the count of every harvest cut into its rails."""
    b, l = M(), M()
    w, d, h, z0 = 1.2, 0.66, 0.56, 0.1
    dark = "#5c5450"
    boards(b, rng, w - 0.06, d - 0.06, z0 + 0.03, h, 3, 0.032, "#6c6058")
    for sy in (-1, 1):
        beam(b, rng, (-w / 2, sy * (d / 2 - 0.02), z0 + 0.03), (w / 2, sy * (d / 2 - 0.02), z0 + 0.03), 0.085, 0.075, Y, dark, bevel=0.012)
        beam(b, rng, (-w / 2, sy * (d / 2 - 0.02), h - 0.028), (w / 2, sy * (d / 2 - 0.02), h - 0.028), 0.058, 0.07, Y, dark, bevel=0.01)
    for sx in (-1, 1):
        for z, hh in ((z0 + 0.03, 0.085), (h - 0.028, 0.058)):
            beam(b, rng, (sx * (w / 2 - 0.02), -d / 2 + 0.03, z), (sx * (w / 2 - 0.02), d / 2 - 0.03, z), hh, 0.07, X, dark, bevel=0.01)
    corn, shade_ = GREEN("#a8a090"), GREEN("#443a30")
    for sx in (-1, 1):  # posts: bound sheaves
        for sy in (-1, 1):
            at = V((sx * (w / 2 - 0.015), sy * (d / 2 - 0.015), 0))
            col = lambda f, th, co: mulc(mixc(shade_, corn, smooth01(0.55 + 0.5 * math.sin(th * 9))), 0.75 + 0.45 * f)  # noqa: E731
            prof = [(0.03, 0.062), (0.12, 0.066), (0.24, 0.046), (0.29, 0.042), (0.36, 0.054), (0.46, 0.068), (0.53, 0.06), (h, 0.045)]
            tube(b, [at + UP * z for z, _ in prof], [r for _, r in prof], "stalks", sides=18, tex_w=0.3, tex_h=0.5, colfn=col, rfn=lambda i, th: 1 + 0.07 * math.sin(th * 9), cap1="flat")
            for z in (0.255, 0.28):
                line(b, [at + flat(j * math.tau / 14) * 0.05 + UP * z for j in range(15)], 0.0085, "#4c4440", 5)
            for k in range(8):  # carved ears hanging out at the top
                o = flat(k * math.tau / 8 + 0.2)
                if o.x * sx < -0.6 or o.y * sy < -0.6:
                    continue
                p = at + o * 0.058 + UP * 0.47
                tube(b, [p, p + o * 0.022 - UP * 0.015, p + o * 0.028 - UP * 0.07], [0.012, 0.0145, 0.002], "detail", sides=5, colfn=lambda f, th, co: mulc(corn, 1.1 - 0.4 * f))
            lathe(b, at, [(0.045, 0), (0.07, 0.012), (0.074, 0.03), (0.06, 0.046)], DARKIRON, "metal_iron", n=10)
    y = -d / 2 + 0.014
    for x in (-0.36, 0.36):  # panels: black iron grilles like a sluice
        box(b, (x, y + 0.004, 0.325), (0.145, 0.006, 0.135), "metal_iron", DARKIRON, bev=0.003)
        for k in range(4):
            xx = x - 0.105 + 0.07 * k
            tube(b, [V((xx, y - 0.008, 0.2)), V((xx, y - 0.014, 0.33)), V((xx, y - 0.008, 0.45))], [0.0085] * 3, "metal_iron", sides=5, colfn=lambda f, th, co: GREEN("#6c6862"))
        for z in (0.2, 0.45):
            for sx in (-1, 1):
                stud(b, (x + sx * 0.128, y - 0.002, z), -Y, 0.011, "#7c7468")
        c = V((x, y - 0.022, 0.325))  # a sickle on each
        sg = 1 if x > 0 else -1
        tube(b, [c + V((sg * math.cos(a) * 0.075, 0, math.sin(a) * 0.075 + 0.015)) for a in [(-0.35 + 0.42 * k) for k in range(9)]], [0.007, 0.0105, 0.012, 0.012, 0.0115, 0.0105, 0.009, 0.006, 0.001], "metal_iron", sides=4, colfn=lambda f, th, co: mixc(GREEN("#8c8880"), GREEN("#6c4c3c"), smooth01(nz(co, 30) * 2)))
        tube(b, [c + V((sg * 0.07, 0, -0.01)), c + V((sg * 0.06, 0, -0.1))], [0.011, 0.013], "bark_dead", sides=6, colfn=lambda f, th, co: GREEN("#6c5a4a"), cap0="flat", cap1="flat")
    # lock plate with the scales
    box(b, (0, y - 0.002, 0.36), (0.115, 0.007, 0.135), "metal_brass", BRASSY, bev=0.006)
    br = lambda f, th, co: GREEN("#b0a078")  # noqa: E731
    f_ = y - 0.014
    tube(b, [V((0, f_, 0.33)), V((0, f_, 0.468))], [0.0055, 0.0045], "metal_brass", sides=5, colfn=br)
    tube(b, [V((-0.078, f_, 0.442)), V((0, f_ - 0.002, 0.456)), V((0.078, f_, 0.45))], [0.003, 0.006, 0.003], "metal_brass", sides=5, colfn=br)
    for sx, zz in ((-1, 0.442), (1, 0.45)):
        for q in (-1, 1):
            tube(b, [V((sx * 0.076, f_, zz)), V((sx * 0.076 + q * 0.024, f_, zz - 0.055))], [0.0018, 0.0018], "metal_brass", sides=3, colfn=br)
        lathe(b, (sx * 0.076, f_, zz - 0.066), [(0, -0.008), (0.02, -0.002), (0.029, 0.011), (0, 0.007)], metal("#b0a078", "#4c4434", 0.5), "metal_brass", n=9)
    lathe(b, (0, y - 0.009, 0.285), [(0.026, 0), (0.024, 0.006), (0.012, 0.007), (0.011, 0.002)], BRASSY, "metal_brass", n=12, axis=-Y)
    box(b, (0, y - 0.0105, 0.278), (0.0045, 0.002, 0.014), "detail", GREEN("#060504"), bev=0.0005)
    for k in range(38):  # the count
        x = -w / 2 + 0.1 + k * (w - 0.2) / 37
        z = z0 + 0.03
        if k % 5 == 4:
            a, c = V((x - 0.115, 0, z - 0.02)), V((x - 0.01, 0, z + 0.022))
        else:
            a, c = V((x, 0, z - 0.024)), V((x + 0.002, 0, z + 0.024))
        yy = -d / 2 - 0.0185
        tube(b, [V((a.x, yy, a.z)), V((c.x, yy, c.z))], [0.0028, 0.0022], "detail", sides=3, colfn=lambda f, th, co: GREEN("#c0b498"))
    for sx in (-1, 1):
        handle(b, sx * (w / 2 + 0.018), 0.38, 0.11, 0.065, 0.065, "#5c5854", "metal_iron", 0.0125)
    lining(b, w / 2 - 0.065, d / 2 - 0.065, z0 + 0.05, h - 0.004, "#2c221a")
    zf = h - 0.16
    box(b, (0, 0, zf - 0.02), (w / 2 - 0.07, d / 2 - 0.07, 0.015), "homespun", GREEN("#4c3c36"))
    grainheap(b, rng, (-0.33, 0, zf), (0.18, 0.23), 0.1, 26)
    coins_(b, rng, (0.06, 0.03, zf), (0.2, 0.2, 0.1), 40)
    coins_(b, rng, (0.38, -0.1, zf), (0.13, 0.12, 0.05), 24, "#a08c5c", "metal_brass")
    box(b, (0.36, 0.12, zf + 0.022), (0.105, 0.075, 0.022), "suede", GREEN("#5c3a32"), rot=(0, 0, 0.25), bev=0.005)  # the ledger
    box(b, (0.36, 0.12, zf + 0.022), (0.101, 0.078, 0.017), "detail", GREEN("#b8ac94"), rot=(0, 0, 0.25), bev=0.002)
    for k in range(3):
        lathe(b, (-0.12 + 0.05 * k, -0.2, zf), [(0, 0), (0.024 - 0.004 * k, 0), (0.026 - 0.004 * k, 0.03 - 0.006 * k), (0.012, 0.034 - 0.006 * k), (0.012, 0.044 - 0.006 * k), (0, 0.046 - 0.006 * k)], BRASSY, "metal_brass", n=10)
    # the lid: a hipped roof of small slates on a black sill, a sheaf at either end of the ridge
    H = h + 0.004
    ew, ed, rz, rx = w / 2 + 0.055, d / 2 + 0.05, 0.25, w / 2 - 0.2
    for sy in (-1, 1):
        beam(l, rng, (-w / 2 - 0.02, sy * (d / 2 - 0.02), H + 0.022), (w / 2 + 0.02, sy * (d / 2 - 0.02), H + 0.022), 0.075, 0.044, UP, dark, bevel=0.009)
    for sx in (-1, 1):
        beam(l, rng, (sx * (w / 2 - 0.02), -d / 2 + 0.01, H + 0.022), (sx * (w / 2 - 0.02), d / 2 - 0.01, H + 0.022), 0.075, 0.044, UP, dark, bevel=0.009)
    ez = H + 0.04
    A = {(sx, sy): V((sx * ew, sy * ed, ez)) for sx in (-1, 1) for sy in (-1, 1)}
    B_ = {sx: V((sx * rx, 0, H + rz)) for sx in (-1, 1)}
    faces = [(A[(-1, -1)], A[(1, -1)], B_[1], B_[-1]), (A[(1, 1)], A[(-1, 1)], B_[-1], B_[1]), (A[(1, -1)], A[(1, 1)], B_[1], B_[1]), (A[(-1, 1)], A[(-1, -1)], B_[-1], B_[-1])]
    for p0, p1, q1, q0 in faces:
        n = (p1 - p0).cross((q0 + q1) / 2 - p0).normalized()
        u = (p1 - p0).normalized()
        up = n.cross(u)
        rows = 5
        for j in range(rows):
            a0, a1 = p0.lerp(q0, j / rows), p1.lerp(q1, j / rows)
            c0, c1 = p0.lerp(q0, (j + 1.25) / rows if j < rows - 1 else 1), p1.lerp(q1, (j + 1.25) / rows if j < rows - 1 else 1)
            cnt = max(1, round((a1 - a0).length / 0.11))
            off = 0.5 if j % 2 else 0
            ks = [0] + [k + off for k in range(1 if off == 0 else 0, cnt)] + [cnt]
            ks = sorted(set(ks))
            for k0, k1 in zip(ks, ks[1:]):
                lo0, lo1 = a0.lerp(a1, k0 / cnt), a0.lerp(a1, k1 / cnt)
                hi0, hi1 = c0.lerp(c1, k0 / cnt), c0.lerp(c1, k1 / cnt)
                g_ = 0.003
                e_ = rng.uniform(0.0, 0.012)
                q = [lo0 + u * g_ + n * 0.019 + up * e_, lo1 - u * g_ + n * 0.019 + up * e_, hi1 - u * g_ + n * 0.006, hi0 + u * g_ + n * 0.006]
                c = mulc(mixc(GREEN("#5c666c"), GREEN("#7c8488"), rng.random()), rng.uniform(0.8, 1.1))
                mc = lambda p: mixc(c, GREEN("#5c7048"), 0.6 * smooth01(nz(p, 6, s_) * 2.4 - 0.2))  # noqa: E731
                s_ = 11
                l.face([l.v(p) for p in q], [((p.x + p.y) * 1.6, p.z * 2.4) for p in q], [mulc(mc(p), 0.8 if i < 2 else 1.0) for i, p in enumerate(q)], "greystone", [n] * 4)
                f = [q[0] - n * 0.015, q[1] - n * 0.015, q[1], q[0]]
                l.face([l.v(p) for p in f], [(0, 0), (0.1, 0), (0.1, 0.02), (0, 0.02)], [mulc(c, 0.55)] * 4, "greystone", [-up] * 4)
        quad_ = [p0 + n * 0.002, p1 + n * 0.002, q1 + n * 0.002] + ([q0 + n * 0.002] if (q0 - q1).length > 1e-6 else [])
        l.face([l.v(p) for p in quad_], [(p.x, p.y) for p in quad_], [GREEN("#24221f")] * len(quad_), "greystone", [n] * len(quad_))
        l.face([l.v(p - n * 0.01) for p in quad_[::-1]], [(p.x * 2, p.y * 2) for p in quad_], [GREEN("#4c4038")] * len(quad_), "planks", [-n] * len(quad_))
    lead = lambda f, th, co: mulc(GREEN("#6c7074"), 0.85 + 0.4 * nz(co, 14))  # noqa: E731
    tube(l, [B_[-1] - X * 0.02 + UP * 0.014, B_[1] + X * 0.02 + UP * 0.014], [0.021, 0.021], "metal_pewter", sides=8, colfn=lead, cap0="round", cap1="round")
    for (sx, sy), p in A.items():
        tube(l, [p + UP * 0.016, p.lerp(B_[sx], 0.5) + UP * 0.022, B_[sx] + UP * 0.016], [0.014, 0.014, 0.016], "metal_pewter", sides=6, colfn=lead, cap0="round")
    for sx in (-1, 1):  # finials
        at = B_[sx] + UP * 0.02
        prof = [(0, 0.022), (0.025, 0.026), (0.05, 0.0155), (0.075, 0.026), (0.1, 0.03), (0.112, 0.012)]
        tube(l, [at + UP * z for z, _ in prof], [r for _, r in prof], "metal_brass", sides=10, colfn=lambda f, th, co: mulc(GREEN("#8c7c58"), 0.8 + 0.3 * math.sin(th * 5)), cap1="flat", cap_mat="metal_brass")
        for k in range(6):
            o = flat(k * math.tau / 6)
            p = at + UP * 0.1 + o * 0.02
            tube(l, [p, p + o * 0.022 + UP * 0.018, p + o * 0.044 + UP * 0.002], [0.007, 0.0085, 0.001], "metal_brass", sides=5, colfn=lambda f, th, co: GREEN("#a09068"))
    for x in (-0.36, 0.36):  # iron over the eaves
        p, n = V((0, -ed, ez)), V((0, -(rz - 0.036), ed)).normalized()
        q = [(-ed - 0.012, H - 0.012), (-ed - 0.012, ez + 0.01), (-ed * 0.5, ez + (rz - 0.036) * 0.5 + 0.024), (0, H + rz + 0.034), (ed * 0.5, ez + (rz - 0.036) * 0.5 + 0.024), (ed + 0.012, ez + 0.01)]
        iron_strap(l, q, x, 0.024, 0.007, DARKIRON, True, 0.12)
    box(l, (0, -ed - 0.004, H - 0.022), (0.03, 0.007, 0.06), "metal_brass", BRASSY, bev=0.004)  # hasp
    tube(l, [V((-0.024, -ed - 0.012, H - 0.055)), V((0, -ed - 0.03, H - 0.062)), V((0.024, -ed - 0.012, H - 0.055))], [0.006] * 3, "metal_brass", sides=5, colfn=br)
    return b, l, V((0, d / 2, h))


CHESTS = [farm_chest, hexed_chest, witch_chest, kirk_chest, reeve_chest]
ITEMS = [bog_iron, lead_ore, slate, chalk, rock_salt, clay, jet, peat, bog_iron_ingot, lead_ingot, brick, hawthorn_wood, yew_wood, apple_wood, hemp, flax, burlap, wool, tallow,
         henbane, wormwood, yarrow, nettle, comfrey, mandrake_root, ghost_pipe, wild_garlic, turnip, cabbage, barley, pumpkin, crab_apple, hops,
         hog_hide, hound_pelt, fallow_antler, bull_horn, raven_feather, straw_heart, hexed_sack, witch_hair_charm, last_sheaf]


def land(tmp, name, out):
    """Moves a finished model from its own folder to `out`; a picture that is already there stays as it is, so does any model not made here."""
    old = os.path.join(out, name + ".gltf")
    if os.path.exists(old) and SIGN not in open(old).read():
        raise RuntimeError("there is another " + name + " already")
    new = os.path.join(tmp, name + ".gltf")
    data = json.load(open(new))
    data["asset"]["extras"] = {"made_by": SIGN}
    json.dump(data, open(new, "w"), separators=(",", ":"))
    os.makedirs(os.path.join(out, "textures"), exist_ok=True)
    pics = os.path.join(tmp, "textures")
    for f in os.listdir(pics) if os.path.isdir(pics) else []:
        if not os.path.exists(os.path.join(out, "textures", f)):
            print("  new picture:", os.path.join(out, "textures", f))
            os.replace(os.path.join(pics, f), os.path.join(out, "textures", f))
    for ext in (".bin", ".gltf"):
        os.replace(os.path.join(tmp, name + ext), os.path.join(out, name + ext))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), None)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    chests, items = TR.CHEST_OUT, I.OUT
    tmp = os.path.join(items, ".tmp_gloam_%d" % os.getpid())
    bad = []
    for fn in CHESTS + ITEMS:
        name = fn.__name__
        if only and name not in only:
            continue
        rng = random.Random(zlib.crc32(("gloam-" + name).encode()))
        shutil.rmtree(tmp, ignore_errors=True)  # no picture of the model before may stray into this one's folder
        os.makedirs(tmp, exist_ok=True)
        try:
            if fn in CHESTS:
                b, l, hinge = fn(rng)
                fs, zs = b.faces + l.faces, [p.z for p in b.verts]
                TR.CHEST_OUT = tmp
                TR.export_chest(name, settle(b), settle(l), hinge)
                land(tmp, name, chests)
                print("CHEST %-18s %6d tris  mats %s z %.3f" % (name, sum(len(f[0]) - 2 for f in fs), sorted({f[3] for f in fs}), min(zs)), flush=True)
            else:
                m = M()
                fn(m, rng)
                settle(m)
                ob = m.object(name, bpy.context.scene.collection)
                bpy.ops.object.select_all(action="DESELECT")
                ob.select_set(True)
                bpy.context.view_layer.objects.active = ob
                bpy.ops.export_scene.gltf(filepath=os.path.join(tmp, name + ".gltf"), export_format="GLTF_SEPARATE", export_texture_dir="textures", use_selection=True, export_apply=True,
                                          export_vertex_color="MATERIAL", export_normals=True, export_yup=True, export_extras=False, export_cameras=False, export_lights=False)
                land(tmp, name, items)
                print("ITEM  %-18s %6d tris  %d mats" % (name, sum(len(f[0]) - 2 for f in m.faces), len(ob.data.materials)), [round(x, 2) for x in ob.dimensions], "z %.3f" % min(p.z for p in m.verts), flush=True)
                bpy.data.objects.remove(ob)
                bpy.context.view_layer.update()
        except Exception:  # one broken model must not stop the others
            import traceback
            traceback.print_exc()
            bad.append(name)
        R.refresh(name)
    shutil.rmtree(tmp, ignore_errors=True)
    print("ITEMS done", "FAILED: " + ", ".join(bad) if bad else "")


if __name__ == "__main__":
    main()

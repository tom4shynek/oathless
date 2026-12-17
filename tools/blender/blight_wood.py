"""What grows in the corrupted forest before the Guardian, for the wildwood kit (Blender, headless):

  blightwood    giants the blight has taken: black bark, green fire in the cracks, rags of dark leaves and hanging moss
  blight_snag   dead trees, hollow, still burning inside
  bramble       thickets of thorn roots
  blight_caps   pale mushrooms that glow green
  hollow_giant  the greatest tree of the old wood, broken off and burnt out; one can stand between its roots

  Blender -b --factory-startup --python tools/blender/blight_wood.py -- [only=blightwood,bramble]   (then bake_footprints.gd and --import)"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guardian_arena as A  # noqa: E402  (the green of the blight)
import locations as L  # noqa: E402
import resources3d as R  # noqa: E402
import wildwood as W  # noqa: E402
from wildwood import C, M, UP, mixc, mulc, rand_unit, tube  # noqa: E402

BARK = ("#4a4138", "#433d38", "#51463a", "#3f3a36")


def veins(m, rng, pts, radii, count, width, start=1, stop=None):
    """Green fire running up a trunk, in the hollows of its bark."""
    fr = W.frames(pts)
    n = (stop or len(pts) - 2)
    for j in range(count):
        a0 = j * math.tau / count + rng.uniform(-0.4, 0.4)
        off = []
        for i in range(len(pts)):
            a = a0 + i * 0.2 + 0.35 * math.sin(i * 1.4 + j)
            off.append((fr[i][1] * math.cos(a) + fr[i][2] * math.sin(a)) * radii[i] * 1.0)
        L.creep(m, rng, pts[start:n], width, off[start:n])


def rags(m, rng, p, l):
    """Grey moss hanging from a branch."""
    for _ in range(2):
        W.card(m, p, (rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), -1), rand_unit(rng), l * rng.uniform(0.7, 1.2), l * 0.5, "ivy", mulc(C("#8c9478"), rng.uniform(0.6, 0.9)), normal=(UP * 0.5 + rand_unit(rng)).normalized(), segs=2, face=W.facing(UP, rng))


def gen_blightwood(rng, v):
    m = M()
    h, r0 = rng.uniform(11.5, 14.5), rng.uniform(0.62, 0.85)
    tint = BARK[v % 4]
    split = h * rng.uniform(0.42, 0.52)
    pts = W.trunk_path(rng, split, lean=rng.uniform(0.08, 0.2), segs=11, sink=0.3)
    ph = rng.uniform(0, 6)
    radii = W.taper(len(pts), r0, r0 * 0.6)
    flute = lambda i, th: (1 + 0.16 * math.sin(th * 5 + ph + i * 0.3) + 0.08 * math.sin(th * 9 - i * 0.4)) * (1 + 0.8 * math.exp(-i * 0.8) * (0.6 + 0.4 * math.sin(th * 5 + ph)))  # noqa: E731
    tube(m, pts, radii, "bark_dead", sides=18, colfn=W.bark_col(rng, tint, moss=0.3, base_dark=0.4, height=h), rfn=flute, tex_w=1.1)
    veins(m, rng, pts, [r * (1.04 + 0.6 * math.exp(-i * 0.8)) for i, r in enumerate(radii)], 3, 0.05)
    for j in range(7):  # roots on stilts
        a = ph + j * math.tau / 7 + rng.uniform(-0.25, 0.25)
        d, n = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        l = r0 * rng.uniform(2.2, 4.2)
        q = [d * (r0 * 0.5 + l * t) + n * math.sin(t * 5 + j) * r0 * 0.5 + UP * (r0 * 1.9 * (1 - t) ** 1.8 - 0.14 * t) for t in [i / 8 for i in range(9)]]
        L.gnarl(m, rng, q, r0 * 0.34, r0 * 0.05, tint, 7, 0.4, 0.14)
    ends = []

    def grow(start, d, length, r, depth):
        bp = W.path(start, d, length, 6, rng, wobble=0.3, up=0.05)
        tube(m, bp, W.taper(len(bp), r, r * 0.45 if depth else 0.012), "bark_dead", sides=max(5, 4 + depth * 2), colfn=W.bark_col(rng, tint, moss=0.2, height=h))
        ends.append((bp[3], bp[-1], depth))
        if depth:
            for _ in range(rng.randint(2, 3)):
                p, dd = W.point_on(bp, rng.uniform(0.4, 0.98))
                grow(p, (W.rotate_towards(dd, None, rng.uniform(0.5, 1.0), rng) + UP * 0.15).normalized(), length * rng.uniform(0.55, 0.75), r * 0.52, depth - 1)
    for k in range(4):
        az = ph + k * math.tau / 4 + rng.uniform(-0.4, 0.4)
        grow(pts[-1] - UP * 0.3, Vector((math.cos(az), math.sin(az), rng.uniform(0.35, 0.9))).normalized(), h * rng.uniform(0.2, 0.28), r0 * 0.45, 2)
    tips = [e for _, e, d in ends if d == 0]
    c = sum(tips, Vector()) / len(tips)
    cr = max((p - c).length for p in tips)
    for a, e, d in ends:
        if d < 2 and rng.random() < 0.55:
            rags(m, rng, a, rng.uniform(1.0, 2.2))
        if d == 0 and rng.random() < (0.75, 0.5, 0.9, 0.3)[v % 4]:  # what leaves are left
            for _ in range(4):
                p = e + rand_unit(rng) * rng.uniform(0.1, 0.8)
                out = W.foliage_normal(p, c, squash=0.8)
                z = rng.uniform(1.2, 1.8)
                W.card(m, p - out * z * 0.3, (out * 0.5 + UP * 0.2 + rand_unit(rng) * 0.6).normalized(), rand_unit(rng), z, z, "broadleaf", mulc(mixc(C("#3c4a22"), C("#5c5a24"), rng.random()), rng.uniform(0.6, 0.95) * W.crown_ao(p, c, cr, 0.6)), normal=out, segs=1, face=W.facing(out, rng))
    for k in range(rng.randint(2, 4)):  # boils
        i = rng.randint(2, 7)
        a = rng.uniform(0, 6.28)
        fr = W.frames(pts)[i]
        R.ball(m, pts[i] + (fr[1] * math.cos(a) + fr[2] * math.sin(a)) * radii[i] * 1.05, rng.uniform(0.09, 0.2), C("#2f9a1c"), "glow_blight", 1.0, 2, C("#8cff50"))
    return A.greened(m)


def gen_blight_snag(rng, v):
    m = M()
    h, r0 = (6.5, 8.2, 4.6)[v], (0.5, 0.42, 0.62)[v]
    tint = BARK[(v + 1) % 4]
    pts = W.trunk_path(rng, h, lean=0.16, segs=12, sink=0.25)
    radii = W.taper(len(pts), r0, r0 * (0.35 if v < 2 else 0.6))
    ph = rng.uniform(0, 6)
    tube(m, pts, radii, "bark_dead", sides=14, colfn=W.bark_col(rng, tint, moss=0.25, base_dark=0.4, height=h), rfn=lambda i, th: (1 + 0.18 * math.sin(th * 4 + ph + i * 0.35)) * (1 + 0.9 * math.exp(-i * 0.9)), tex_w=1.0)
    veins(m, rng, pts, [r * (1.05 + 0.7 * math.exp(-i * 0.9)) for i, r in enumerate(radii)], 2, 0.05, 1, 10)
    top = pts[-1]
    for k in range(7):  # splinters of the break, a light in the middle
        a = k * math.tau / 7
        o = Vector((math.cos(a), math.sin(a), 0)) * radii[-1] * 0.85
        tube(m, [top + o - UP * 0.3, top + o * 1.05 + UP * rng.uniform(0.15, 0.3), top + o * 1.2 + UP * rng.uniform(0.4, 1.2)], [radii[-1] * 0.42, radii[-1] * 0.26, 0.008], "bark_dead", sides=5, colfn=lambda f, th, co: mixc(C(tint), C("#9c8868"), f))
    R.ball(m, top + UP * 0.02, radii[-1] * 0.75, C("#2f9a1c"), "glow_blight", 0.5, 2, C("#8cff50"))
    for k in range((4, 6, 3)[v]):
        p, dd = W.point_on(pts, rng.uniform(0.35, 0.92))
        a = k * 2.4 + ph
        bp = W.path(p, (math.cos(a), math.sin(a), 0.35), rng.uniform(1.2, 2.8), 6, rng, wobble=0.35, up=0.05)
        tube(m, bp, W.taper(7, r0 * 0.28, 0.01), "bark_dead", sides=6, colfn=W.bark_col(rng, tint, moss=0.1, height=h))
        for i in (3, 5):
            b2 = W.path(bp[i], (rand_unit(rng) + UP * 0.4).normalized(), rng.uniform(0.4, 1.0), 4, rng, wobble=0.4)
            tube(m, b2, W.taper(5, r0 * 0.1, 0.006), "bark_dead", sides=4, colfn=W.bark_col(rng, tint, moss=0, height=h))
        if rng.random() < 0.6:
            rags(m, rng, bp[4], rng.uniform(0.8, 1.6))
    for j in range(6):
        a = ph + j * math.tau / 6
        d = Vector((math.cos(a), math.sin(a), 0))
        q = [d * (r0 * 0.6 + r0 * 3.0 * t) + UP * (r0 * 1.1 * (1 - t) ** 2 - 0.1 * t) for t in [i / 6 for i in range(7)]]
        L.gnarl(m, rng, q, r0 * 0.3, 0.03, tint, 6, 0.3, 0.12)
    return A.greened(m)


def gen_bramble(rng, v):
    """Roots full of thorns, thrown one over the other."""
    m = M()
    w = (1.6, 2.1, 1.3)[v]
    for k in range(6 + v % 2):
        a = k * 2.4 + rng.uniform(-0.4, 0.4)
        s = Vector((math.cos(a + 2.6), math.sin(a + 2.6), 0)) * w * rng.uniform(0.6, 1.0)
        L.thorn_root(m, rng, s, a, w * rng.uniform(1.3, 2.1), rng.uniform(0.6, 1.5), rng.uniform(0.07, 0.13), vein=k % 3 == 0, thorns=7)
    for k in range(5):  # shoots
        a = rng.uniform(0, 6.28)
        p = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0, w * 0.6)
        bp = W.path(p, (rand_unit(rng) * 0.5 + UP).normalized(), rng.uniform(0.9, 1.9), 6, rng, wobble=0.3)
        tube(m, bp, W.taper(7, 0.045, 0.005), "bark_dead", sides=5, colfn=W.bark_col(rng, BARK[0], moss=0, height=3))
        A.thorns(m, rng, bp, 0.045, 0.01, 4, 0.4)
    for k in range(6):
        a = rng.uniform(0, 6.28)
        R.ball(m, Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.3, w) + UP * 0.05, rng.uniform(0.05, 0.11), C("#2f9a1c"), "glow_blight", 0.9, 1, C("#8cff50"))
    L.greens(m, rng, [(w * 0.6, -w * 0.5, 0)])
    return A.greened(m)


def gen_blight_caps(rng, v):
    m = M()
    for k in range(5 + v * 2):
        a = k * 2.4 + v
        r = 0.09 * k ** 0.62
        o = Vector((math.cos(a) * r, math.sin(a) * r, 0))
        s = rng.uniform(0.5, 1.15) * (1.25 - 0.06 * k)
        e = o * 1.5 + UP * 0.34 * s
        tube(m, [o - UP * 0.03, o * 1.2 + UP * 0.16 * s, e], [0.024 * s, 0.017 * s, 0.015 * s], "detail", sides=6, colfn=lambda f, th, co: mixc(C("#6c7058"), C("#c0cca0"), f))
        out = [Vector((math.cos(j * math.tau / 10), math.sin(j * math.tau / 10), 0)) for j in range(10)]
        prof = ((0.015, 0.12, "#e4f4b8"), (0.06, 0.1, "#b0d878"), (0.1, 0.055, "#78b044"), (0.118, 0.0, "#3c7c24"), (0.085, 0.012, "#50e028"), (0.012, 0.03, "#8cff50"))
        rings = [[m.v(e + q * r_ * s + UP * z * s) for q in out] for r_, z, _ in prof]
        for i in range(len(prof) - 1):
            for j in range(10):
                n = (j + 1) % 10
                c0, c1 = C(prof[i][2]), C(prof[i + 1][2])
                m.face([rings[i][j], rings[i + 1][j], rings[i + 1][n], rings[i][n]], [(0, 0)] * 4, [c0, c1, c1, c0], "glow_blight" if i >= 3 else "detail", None)
    return m


def gen_hollow_giant(rng, v):
    """Seven metres round at the roots, broken off twenty metres up."""
    m = M()
    tint = "#4a4036"
    pts = A.fine([(0, 0.6, -0.8), (0.1, 0.7, 2.5), (-0.4, 0.9, 6.0), (0.3, 1.2, 10.0), (0.9, 1.3, 14.0), (0.6, 1.6, 17.0)], 4)
    n = len(pts)
    prof = [max(1.15, 3.1 * (1 - i / n) ** 0.55 + 1.2 * math.exp(-i * 0.5)) for i in range(n)]
    tube(m, pts, prof, "bark_dead", sides=36, colfn=W.bark_col(rng, tint, moss=0.6, base_dark=0.5, height=24), rfn=lambda i, th: 1 + 0.12 * math.sin(th * 7 + i * 0.25) + 0.07 * math.sin(th * 13 - i * 0.4), tex_w=1.3)
    top = pts[-1]
    for k in range(13):  # the break
        a = k * math.tau / 13
        o = Vector((math.cos(a), math.sin(a), 0)) * prof[-1] * 0.92
        tube(m, [top + o - UP * 0.8, top + o * 1.08 + UP * rng.uniform(0.4, 1.0), top + o * 1.3 + UP * rng.uniform(1.2, 4.2)], [0.46, 0.32, 0.02], "bark_dead", sides=6, colfn=lambda f, th, co: mixc(C(tint), C("#a08c68"), f))
    R.ball(m, top, prof[-1] * 0.8, C("#2f9a1c"), "glow_blight", 0.35, 3, C("#8cff50"))
    # The hollow: a tall mouth of green fire between two lips of wood, facing the front.
    y = -prof[4] * 0.98 + 0.7
    mouth = [(0, 0.1, 0.5), (0.1, -0.15, 1.5), (-0.1, 0.1, 3.0), (0.1, 0.4, 4.4), (0.0, 0.8, 5.6)]
    wide = (0.95, 1.1, 0.9, 0.55, 0.06)
    core = []
    for (x, dy, z), w in zip(mouth, wide):
        core.append((m.v((x - w, y + dy + 0.02, z - 0.5)), m.v((x, y + dy - 0.1, z - 0.5)), m.v((x + w, y + dy + 0.02, z - 0.5))))
    for (a0, b0, c0), (a1, b1, c1) in zip(core, core[1:]):
        lo, hi = C("#0a2a0a"), C("#46c828")
        m.face([a0, b0, b1, a1], [(0, 0)] * 4, [lo, hi, hi, lo], "glow_blight", None)
        m.face([b0, c0, c1, b1], [(0, 0)] * 4, [hi, lo, lo, hi], "glow_blight", None)
    for sx in (-1, 1):
        q = A.fine([(sx * (w + 0.18) + x, y + dy - 0.12, z - 0.6) for (x, dy, z), w in zip(mouth, wide)] + [(0, y + 1.1, 6.6)], 3)
        A.braid(m, rng, q, 0.42, 0.16, 3, 2.0, 0.4, 8, tint)
    veins(m, rng, pts, [r * 1.05 for r in prof], 6, 0.11, 2, n - 2)
    for j in range(13):  # roots one walks between
        a = j * math.tau / 13 + 0.1
        d = Vector((math.cos(a), math.sin(a), 0))
        l = rng.uniform(4.0, 8.0)
        if abs(a - 1.5 * math.pi) < 0.35:
            continue
        s = Vector((-d.y, d.x, 0))
        q = [Vector((0, 0.6, 0)) + d * (2.9 + l * t) + s * math.sin(t * 4 + j) * 0.9 + UP * (2.6 * (1 - t) ** 2.1 - 0.2 - 0.2 * t) for t in [i / 9 for i in range(10)]]
        L.gnarl(m, rng, q, 0.85, 0.08, tint, 11, 0.6, 0.15)
        if j % 3 == 0:
            L.creep(m, rng, q, 0.07, [UP * 0.6 * (1 - i / 10) for i in range(10)])
    for k, (z, a, l, r) in enumerate(((12.5, 0.4, 6.0, 0.62), (11.0, 2.8, 5.2, 0.55), (14.6, 4.2, 4.6, 0.5), (15.6, 1.6, 4.2, 0.45), (8.6, 5.6, 3.6, 0.4))):  # dead limbs
        p, _ = W.point_on(pts, (z + 0.8) / 17.8)
        bp = W.path(p, (math.cos(a), math.sin(a), 0.45), l, 8, rng, wobble=0.26, up=0.06)
        L.gnarl(m, rng, bp, r, 0.06, tint, 9, 0.3, 0.12)
        for i in (3, 4, 5, 6, 7):
            b2 = W.path(bp[i], (rand_unit(rng) + UP * 0.5).normalized(), rng.uniform(1.0, 2.6), 5, rng, wobble=0.35)
            tube(m, b2, W.taper(6, r * 0.3, 0.015), "bark_dead", sides=5, colfn=W.bark_col(rng, tint, moss=0, height=20))
            rags(m, rng, bp[i], rng.uniform(1.6, 3.4))
    for k in range(16):  # shelves of fungus and boils
        i = rng.randint(3, 13)
        a = rng.uniform(0, 6.28)
        o = Vector((math.cos(a), math.sin(a), 0))
        R.ball(m, pts[i] + o * prof[i] * 1.02, rng.uniform(0.14, 0.4), C("#2f9a1c"), "glow_blight", 1.0, 2, C("#8cff50"))
    L.greens(m, rng, [(4.0, -2.4, 0), (-4.2, -2.0, 0), (-5.4, 1.0, 0), (5.2, 2.0, 0)])
    return A.greened(m)


KIT = [("blightwood", "tree", gen_blightwood, 4), ("blight_snag", "tree", gen_blight_snag, 3), ("bramble", "structure", gen_bramble, 3), ("blight_caps", "undergrowth", gen_blight_caps, 2), ("hollow_giant", "structure", gen_hollow_giant, 1)]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), None)
    sets = [s for s in KIT if only is None or s[0] in only]
    W.catalogue = lambda: [("%s_%02d" % (n, v + 1), cat, f, v) for n, cat, f, c in sets for v in range(c)]
    W.build([s[0] + "_" for s in sets])
    for n, _, _, c in sets:
        for v in range(c):
            R.refresh("%s_%02d" % (n, v + 1))


if __name__ == "__main__":
    main()

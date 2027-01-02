"""The arena of the Hollow Reeve: the threshing floor where his own people nailed him to the sail of the mill, and all that he has counted and hoarded since.
Everything here was once a tool of the farm: ploughs, yokes, scythes, millstones, sacks, tally sticks.
  tools/blender/blend.sh tools/blender/gloam_threshing.py [only=reeve_mill,reeve_floor]
-> assets/source_models/gloam (see gloam.py, docs/gloam/GLOAM_PLAN.md)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gloam as P  # noqa: E402
import gloam_lairs as LA  # noqa: E402
from gloam_lairs import *  # noqa: E402,F403
from gloam_lairs import C, FF, G, GF, GREEN, GW, I, L, R, W, WIND, X, Y, V  # noqa: E402,F401

BLADE, SACKING, INK = "#69645a", "#857f70", "#2c2620"

# ================================================================ parts


def blade(m, pts, wide, n, col=BLADE, mat="metal_rust"):
    """A flat curved blade along pts; wide = its breadth at each point, towards the inner side; n = the way its face looks."""
    n = V(n).normalized()
    c, sd = C(col), rng_(pts)
    pts = [V(p) for p in pts]
    inner = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        inner.append(p + n.cross(d) * wide[i])
    for i in range(len(pts) - 1):
        for sg in (1, -1):
            q = [pts[i] + n * 0.012 * sg, pts[i + 1] + n * 0.012 * sg, inner[i + 1], inner[i]]
            quad(m, q, n * sg, lambda p, _n: mulc(mixc(c, C("#4c382c"), 0.75 * smooth01(nz(p, 7, sd) * 2.5 + 0.15)), 0.85 + 0.3 * nz(p, 3, sd)), mat)


def rng_(pts):
    return V(pts[0]).x * 7.3 + V(pts[0]).z * 3.1


def scythe(m, rng, at, r=ID, k=1.0, ln=0.95, tint=OLD):
    """A scythe standing on the butt of its handle, the blade at the top reaching to -X and down."""
    s = M()
    c = C(tint, rng.uniform(0.85, 1.05))
    tube(s, [(0, 0, 0), (0.05, 0, 0.45), (0.0, 0, 0.95), (-0.03, 0, 1.4), (0.02, 0, 1.75)], [0.024, 0.022, 0.021, 0.021, 0.02], "bark_dead", sides=5, colfn=lambda f, th, co: mulc(c, 0.75 + 0.3 * f), cap0="flat", cap1="flat")
    for z in (0.55, 1.0):
        tube(s, [(0.03, 0, z), (0.03, -0.12, z + 0.02)], [0.014, 0.015], "bark_dead", sides=4, colfn=plain(c), cap1="flat")
    n = 8
    pts = [V((0.03 - ln * math.sin(t * 1.15) * 1.05, 0, 1.76 + 0.1 * math.sin(t * 2.6) - ln * 0.55 * t ** 2)) for t in [i / n for i in range(n + 1)]]
    blade(s, pts, [0.05 + 0.07 * math.sin(math.pi * min(1, 0.25 + 0.75 * i / n)) if i < n else 0.002 for i in range(n + 1)], Y)
    lash(s, (0.015, 0, 1.68), UP, 0.024, 2, 0.012, IRON)
    into(m, s, at, r, k)


def sickle(m, rng, at, r=ID, k=1.0, handle=True):
    """A sickle: handle at the origin along -Z, the crescent above it."""
    s = M()
    if handle:
        tube(s, [(0, 0, -0.13), (0, 0, 0)], [0.017, 0.014], "bark_dead", sides=5, colfn=plain(OLD), cap0="flat")
    pts = [V((0.17 - 0.17 * math.cos(t) - 0.02, 0, 0.17 * math.sin(t) + 0.05 * t)) for t in np.linspace(0, 2.75, 9)]
    blade(s, pts, [-0.028 - 0.02 * math.sin(math.pi * i / 8) if i < 8 else -0.002 for i in range(9)], -Y)
    into(m, s, at, r, k)


def plough(m, rng, at, r=ID, k=1.0, handles=True, share=True):
    """A swing plough along -Y (its beam's nose), the share at the origin."""
    s = M()
    beam_ = [V((0, 0.55, 0.42)), V((0, 0.1, 0.62)), V((0, -0.5, 0.7)), V((0, -1.1, 0.6)), V((0, -1.5, 0.52))]
    tube(s, beam_, [0.07, 0.075, 0.068, 0.055, 0.045], "planks", sides=6, colfn=lambda f, th, co: mulc(C(OLD), 0.8 + 0.25 * nz(co, 4)), cap0="flat", cap1="flat", cap_mat="planks")
    tube(s, [(0, -1.5, 0.52), (0, -1.6, 0.58), (0, -1.66, 0.5), (0, -1.6, 0.44)], [0.018] * 4, "metal_rust", sides=4, colfn=plain(IRON))
    if handles:
        for sx in (-1, 1):
            tube(s, [(0, 0.5, 0.35), (sx * 0.12, 0.85, 0.6), (sx * 0.25, 1.3, 0.92), (sx * 0.28, 1.55, 0.98)], [0.04, 0.036, 0.03, 0.026], "planks", sides=5, colfn=plain(OLD), cap1="flat", cap_mat="planks")
    board(s, rng, (0, 0.18, 0.02), (0, 0.12, 0.62), 0.12, 0.06, X, BLACK)
    board(s, rng, (0, -0.3, 0.03), (0, 0.55, 0.05), 0.09, 0.08, UP, BLACK)
    if share:
        n, h = 7, 4  # the mouldboard, a twisted sheet of iron
        g = [[V((0.02 + 0.32 * (i / n) ** 1.5 * (0.5 + 0.8 * j / h), -0.48 + 0.95 * i / n, 0.02 + 0.36 * j / h * (0.35 + 0.65 * math.sin(math.pi * (0.15 + 0.5 * i / n))))) for i in range(n + 1)] for j in range(h + 1)]
        c = C(BLADE)
        sheet(s, g, "metal_rust", lambda co, t: mixc(c, C("#4c382c"), 0.8 * smooth01(nz(co, 5, 3) * 2.5 + 0.3)), 0.8, outward=lambda c_: V((1, -0.6, 0.3)), back=C("#54443a"))
        blade(s, [(0.0, -0.75, 0.02), (0.0, -0.6, 0.09), (0.02, -0.42, 0.13)], [0.0, 0.09, 0.13], X)
        blade(s, [(0, -0.62, 0.72), (0, -0.66, 0.4), (0, -0.72, 0.08)], [0.07, 0.06, 0.01], X)
    into(m, s, at, r, k)


def yoke(m, rng, at, r=ID, w=1.5, bows=(1, 1), tint=OLD):
    """An ox yoke along X, the bows hanging below."""
    s = M()
    n = 12
    c, sd = C(tint, rng.uniform(0.85, 1.05)), rng.uniform(0, 50)
    pts = [V(((i / n - 0.5) * w, 0, 0.07 * math.cos((i / n - 0.5) * math.tau * 2) - 0.02 * abs(i / n - 0.5))) for i in range(n + 1)]
    tube(s, pts, [0.05 + 0.03 * (math.cos((i / n - 0.5) * math.tau * 2) > -0.3) for i in range(n + 1)], "planks", sides=7, colfn=lambda f, th, co: mulc(c, 0.8 + 0.35 * nz(co, 5, sd)), cap0="flat", cap1="flat", cap_mat="planks")
    for sx, on in zip((-1, 1), bows):
        if on:
            x = sx * w * 0.25
            tube(s, [(x - 0.15, 0, 0.1), (x - 0.16, 0, -0.2), (x - 0.1, 0, -0.4), (x, 0, -0.46), (x + 0.1, 0, -0.4), (x + 0.16, 0, -0.2), (x + 0.15, 0, 0.1)], [0.017] * 7, "planks", sides=5, colfn=plain(mulc(c, 0.85)))
    tube(s, [(0.05 * math.cos(t), 0, -0.1 + 0.06 * math.sin(t)) for t in np.linspace(0, math.tau, 8)], [0.012] * 8, "metal_rust", sides=4, colfn=plain(IRON))
    into(m, s, at, r)


def tally(m, rng, a, b, r=0.018, n=None, tint="#b0a084"):
    """A tally stick: squared hazel with notches cut along it."""
    a, b = V(a), V(b)
    d = b - a
    ln = d.length
    d.normalize()
    s = d.cross(Y)
    s = (s if s.length > 0.1 else d.cross(X)).normalized()
    c = C(tint, rng.uniform(0.7, 1.1))
    board(m, rng, a, b, r * 2, r * 1.6, d.cross(s), col=lambda p, nn: mulc(c, 0.8 + 0.3 * nz(p, 6)), mat="planks", jag=0.02)
    k0 = n or max(3, int(ln / 0.055))
    for k in range(k0):
        p = a + d * ln * (0.95 - 0.7 * k / k0)
        for sg in (1, -1):
            nn = d.cross(s).normalized() * sg
            quad(m, [p - s * r * 1.02 + nn * r * 0.84, p + s * r * 1.02 * (0.2 if k % 5 else 1) + nn * r * 0.84, p + s * r * 1.02 * (0.2 if k % 5 else 1) + nn * r * 0.84 + d * 0.012, p - s * r * 1.02 + nn * r * 0.84 + d * 0.012], nn, INK, "planks")


def book(m, rng, at, r=ID, w=0.3, h=0.4, t=0.07, tint="#5c4438"):
    """A ledger lying shut."""
    s = M()
    c = C(tint, rng.uniform(0.8, 1.1))
    p = lambda x0, x1, y0, y1, z0, z1, col: [quad(s, q, n, col, "detail") for q, n in (([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], UP), ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], -Y), ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], Y), ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], -X), ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], X))]  # noqa: E731
    p(-w / 2, w / 2, -h / 2, h / 2, 0, t * 0.16, c)
    p(-w / 2 + 0.01, w / 2 - 0.015, -h / 2 + 0.012, h / 2 - 0.012, t * 0.16, t * 0.84, C("#b4aa90"))
    p(-w / 2, w / 2, -h / 2, h / 2, t * 0.84, t, c)
    p(-w / 2 - 0.006, -w / 2 + 0.004, -h / 2, h / 2, 0, t, mulc(c, 0.8))
    into(m, s, at, r)


def openbook(m, rng, at, r=ID, w=0.62, h=0.45):
    """The great ledger, open: five strokes, five strokes, five strokes."""
    s = M()
    tr = lambda x, y: V((x, y, 0.02 + 0.05 * math.sin(min(1, abs(x) / (w / 2)) * math.pi) ** 0.7 + 0.015 * (1 - abs(x) / (w / 2))))  # noqa: E731
    for sx in (-1, 1):
        for i in range(5):
            x0, x1 = sx * w / 2 * i / 5, sx * w / 2 * (i + 1) / 5
            quad(s, [tr(x0, -h / 2), tr(x1, -h / 2), tr(x1, h / 2), tr(x0, h / 2)], UP - X * sx * (i / 5 - 0.4), "#c4bca0")
        for j in range(6):
            for k in range(3):
                x = sx * w * (0.1 + 0.115 * k)
                y = h * (0.36 - 0.14 * j)
                if rng.random() < 0.9:
                    for q in range(4):
                        p = tr(x + q * 0.013, y) + UP * 0.004
                        quad(s, [p, p + X * 0.004, p + X * 0.004 + Y * 0.035, p + Y * 0.035], UP, INK)
                    p = tr(x - 0.005, y) + UP * 0.006
                    quad(s, [p, p + V((0.052, 0.03, 0)), p + V((0.052, 0.035, 0)), p + V((0, 0.005, 0))], UP, INK)
    board(s, rng, (0, -h / 2 - 0.01, 0.0), (0, h / 2 + 0.01, 0.0), w + 0.03, 0.02, UP, "#5c4438", mat="detail", moss=0)
    into(m, s, at, r)


def ears(m, rng, at, d, n=4, s=0.5, tone="barley_pale", spread=0.4):
    for _ in range(n):
        q = (V(d).normalized() + rand_unit(rng) * spread).normalized()
        k = s * rng.uniform(0.75, 1.15)
        card(m, at, q, rand_unit(rng), k, k * 0.8, "barley", mulc(leafc(tone, rng), rng.uniform(0.8, 1.0)), normal=UP * 0.6 + q * 0.4, segs=2, sag=-UP * 0.3 + V((q.x, q.y, 0)) * 0.2)


def strawrope(m, rng, pts, r=0.05, r1=None, tint="#a8a888", twist=3.0, sides=6):
    """A thick rope twisted of straw."""
    c = C(tint)
    n = len(pts)
    tube(m, pts, [r + ((r1 or r) - r) * i / (n - 1) for i in range(n)], "stalks", sides=sides, tex_w=0.35, tex_h=0.35, colfn=lambda f, th, co: mulc(c, 0.75 + 0.3 * math.sin(th * 2 + f * twist * n)), rfn=lambda i, th: 1 + 0.16 * math.sin(th * 2 + i * twist))


def strokes(m, spots, w=0.018, col="#c4c0ae", mat="detail"):
    """Counting marks: (foot, up, right, normal, height)."""
    c = C(col)
    for p, u, s, n, h in spots:
        quad(m, [p - s * w / 2, p + s * w / 2, p + s * w * 0.4 + u * h, p - s * w * 0.4 + u * h], n, c, mat)


def fives(m, rng, at, u, s, n, h=0.16, count=5, w=0.018, col="#c4c0ae"):
    """A bundle of five: four strokes and one across."""
    at, u, s, n = V(at), V(u), V(s), V(n)
    g = h * 0.27
    strokes(m, [(at + s * (k * g + rng.uniform(-0.1, 0.1) * g) + u * rng.uniform(-0.06, 0.06) * h, u, s, n, h * rng.uniform(0.9, 1.1)) for k in range(min(4, count))], w, col)
    if count > 4:
        a, b = at - s * g * 0.6 + u * h * 0.2, at + s * g * 3.6 + u * h * 0.8
        quad(m, [a, a + u * w, b + u * w, b], n, C(col), "detail")


def sackhead(m, rng, at, r=ID, k=1.0, tint=SACKING, mouth=False):
    """A sack drawn over a head: two burnt eye holes, tied at the neck. Face to -Y of r, neck at the origin."""
    s = M()
    c, sd = C(tint), rng.uniform(0, 50)
    I.lathe(s, (0, 0, 0), [(0.13, -0.07), (0.075, 0.0), (0.125, 0.07), (0.15, 0.18), (0.135, 0.28), (0.09, 0.35), (0.0, 0.37)], lambda co, n: mulc(c, 0.75 + 0.2 * n.z + 0.35 * nz(co, 7, sd)), "canvas", n=12, bump=0.06, seed=sd)
    loosen(s, 0)
    for i in range(6):  # a seam sewn up the middle of the face
        z = 0.225 + 0.022 * i
        y = -0.156 + 0.9 * max(0, z - 0.24) ** 1.5
        line(s, [(-0.012, y, z), (0.012, y, z + 0.006)], 0.0028, INK, 3)
    line(s, [V((math.cos(t) * 0.085, math.sin(t) * 0.085, 0.0)) for t in np.linspace(0, math.tau, 9)], 0.014, HEMP, 4)
    for sx in (-1, 1):
        from_ = V((sx * 0.055, -0.152, 0.2))
        out = V((sx * 0.35, -1, 0.05)).normalized()
        u = V((0.95, 0.3 * sx, 0))
        for q, col, z in ((1.2, "#3c3024", 0.004), (0.78, "#100c09", 0.008)):
            quad(s, [from_ + out * z + u * math.cos(t) * 0.03 * q + UP * math.sin(t) * 0.037 * q * (1 + 0.15 * math.sin(3 * t)) for t in [i * math.tau / 8 for i in range(8)]], out, col, "detail")
    if mouth:
        for q in range(5):
            x = (q - 2) * 0.024
            y = -0.156 + 0.9 * x * x
            line(s, [(x - 0.004, y, 0.09), (x + 0.004, y - 0.002, 0.125)], 0.004, INK, 3)
        line(s, [(x, -0.158 + 0.9 * x * x, 0.107) for x in (-0.06, -0.03, 0, 0.03, 0.06)], 0.003, INK, 3)
    into(m, s, at, r, k)


def straws(m, rng, at, d, n=8, ln=0.3, spread=0.45, tint="#a8a688"):
    for _ in range(n):
        q = (V(d).normalized() + rand_unit(rng) * spread).normalized()
        k = ln * rng.uniform(0.6, 1.2)
        twig(m, rng, at, V(at) + q * k, 0.008, tint)


def sleeve(m, rng, pts, r0, r1, tint, straw=7, mat="homespun"):
    c, sd = C(tint), rng.uniform(0, 50)
    n = len(pts)
    tube(m, pts, [r0 + (r1 - r0) * i / (n - 1) for i in range(n)], mat, sides=9, colfn=lambda f, th, co: mulc(c, (0.65 + 0.35 * min(1, max(0, co.z / 0.4))) * (0.95 + 0.4 * nz(co, 5, sd))), rfn=lambda i, th: 1 + 0.12 * math.sin(th * 3 + i * 1.7 + sd))
    pts = [V(p) for p in pts]
    d = (pts[-1] - pts[-2]).normalized()
    tube(m, [pts[-1] - d * 0.02, pts[-1] - d * 0.01], [r1 * 0.95, 0.005], "detail", sides=8, colfn=plain("#4c4838"))
    if straw:
        straws(m, rng, pts[-1] - d * 0.05, d, straw, 0.26)


def spill(m, rng, at, sx, sy, h, tint="#4e4e3c"):
    """Grain that has run out of a sack."""
    dome(m, rng, at, (sx, sy, h), lambda co, n, c=C(tint): mulc(c, 0.7 + 0.35 * n.z + 0.3 * nz(co, 12)), "detail", 0.12, 2)


# ================================================================ the floor


def flag(m, rng, r0, r1, a0, a1, z, tint=STONE, gap=0.022, seg=None, moss=0.4, ch=0.035):
    """A paving stone of the round floor."""
    seg = seg or max(1, round((a1 - a0) * r1 / 0.8))
    g0, g1 = gap / max(0.5, r0), gap / r1
    tl = [rng.uniform(-0.012, 0.012) for _ in range(2)]
    c, sd = C(tint, rng.uniform(0.68, 1.05)), rng.uniform(0, 50)
    moss_ = C(MOSS)
    am = (a0 + a1) / 2
    top, low = [], []
    n_ = seg + 1
    for r, g, sg in ((r0 + gap, g0, 1), (r1 - gap, g1, -1)):
        ks = range(n_) if sg > 0 else range(n_ - 1, -1, -1)
        for k in ks:
            t = k / seg
            a = a0 + g + (a1 - a0 - 2 * g) * t
            j = rng.uniform(-0.02, 0.02)
            low.append(flat(a) * (r + j) + UP * (z - 0.09))
            ci = ch / r
            b = a0 + g + ci + (a1 - a0 - 2 * g - 2 * ci) * t
            top.append(flat(b) * (r + j + ch * sg) + UP * (z + tl[0] * sg + tl[1] * (t - 0.5) * 2))
    col = lambda p, n: mixc(mulc(c, 0.9 + 0.4 * nz(p, 1.6, sd) + 0.12 * nz(p, 7, sd)), moss_, moss * smooth01(nz(p, 1.1, sd) * 2.4 - 0.1))  # noqa: E731
    for k in range(seg):
        quad(m, [top[k], top[k + 1], top[2 * n_ - 2 - k], top[2 * n_ - 1 - k]], UP, col, "granite", 0.5)
    n = len(top)
    ce = flat(am) * (r0 + r1) / 2
    for k in range(n):
        j = (k + 1) % n
        o = ((top[k] + top[j]) / 2 - ce)
        o.z = 0
        quad(m, [top[k], top[j], low[j], low[k]], o.normalized() + UP * 0.6, lambda p, nn: mulc(col(p, nn), 0.55), "granite", 0.5)


def gen_reeve_floor(rng, v):
    """Eighteen metres of flags round a great millstone. A ring is worn hollow by those who tread the corn, every night, round and round; and he counts them, stroke by stroke, on the stones."""
    m = M()
    patch(m, rng, (0, 0, 0), 9.75, 9.75, "#77684f", 0.015, 0.02, 48)
    millstone(m, rng, (0, 0, -0.03), ID, 1.3, 0.13, furrows=14)
    for k in range(4):  # an iron cross in its eye
        quad(m, [flat(k * math.pi / 2 - 0.35) * 0.06 + UP * 0.108, flat(k * math.pi / 2 - 0.06) * 0.62 + UP * 0.108, flat(k * math.pi / 2 + 0.06) * 0.62 + UP * 0.108, flat(k * math.pi / 2 + 0.35) * 0.06 + UP * 0.108], UP, "#6c5448", "metal_rust")
    I.lathe(m, (0, 0, 0.0), [(0.21, 0.09), (0.2, 0.125), (0, 0.135)], lambda co, n: mulc(C("#6c5448"), 0.8 + 0.4 * nz(co, 9)), "metal_rust", n=12)
    holes = []
    for r0, r1, n, z in ((1.36, 2.75, 11, 0.07), (2.75, 4.3, 17, 0.065), (4.3, 5.9, 23, 0.07), (7.35, 8.4, 34, 0.07)):
        cuts = [k * math.tau / n + rng.uniform(-0.22, 0.22) * math.tau / n for k in range(n)]
        for k in range(n):
            a0, a1 = cuts[k], cuts[(k + 1) % n] + (math.tau if k == n - 1 else 0)
            if rng.random() < 0.07 and r0 > 2:
                holes.append(flat((a0 + a1) / 2) * (r0 + r1) / 2)
                continue
            if rng.random() < 0.3 and r1 - r0 > 1.3:
                rm = r0 + (r1 - r0) * rng.uniform(0.4, 0.6)
                flag(m, rng, r0, rm, a0, a1, z + rng.uniform(-0.02, 0.015))
                flag(m, rng, rm, r1, a0, a1, z + rng.uniform(-0.02, 0.015))
            else:
                flag(m, rng, r0, r1, a0, a1, z + rng.uniform(-0.02, 0.015))
    n = 42  # the kerb
    for k in range(n):
        a0, a1 = k * math.tau / n, (k + 1) * math.tau / n
        if k in (13, 14, 27, 36):
            continue
        flag(m, rng, 8.42, 8.95, a0, a1, rng.uniform(0.15, 0.22), "#c0bcb0", seg=1, moss=0.6, ch=0.05)
    seg, c = 60, C("#6c5c48")  # the trodden ring: earth, chaff pressed into it
    st = C("#a4a284")
    sd = rng.uniform(0, 50)
    for k in range(seg):
        a, b = k * math.tau / seg, (k + 1) * math.tau / seg
        for q0, q1 in ((5.9, 6.35), (6.35, 6.9), (6.9, 7.36)):
            z = lambda q: 0.05 if q in (5.9, 7.36) else 0.022  # noqa: E731
            quad(m, [flat(a) * q0 + UP * z(q0), flat(b) * q0 + UP * z(q0), flat(b) * q1 + UP * z(q1), flat(a) * q1 + UP * z(q1)], UP, lambda p, nn: mulc(mixc(c, st, 0.75 * smooth01(nz(p, 0.8, sd) * 2.5 + 0.1)), (0.75 if 6 < V((p.x, p.y, 0)).length < 7.2 else 1) * (0.9 + 0.5 * nz(p, 2.4, sd))), "soil", 0.6)
    for k in range(26):  # footprints, all the same way
        a = k * math.tau / 26 + rng.uniform(-0.03, 0.03)
        r = 6.63 + 0.16 * (-1) ** k + rng.uniform(-0.05, 0.05)
        LA.mark(m, LA.oval_(math.cos(a) * r, math.sin(a) * r, 0.055, 0.14, 7, a), 0.03, "#2c241c")
    for r, w0, w1 in ((5.35, 0.0, math.tau), (3.75, 0.3, 4.4), (2.3, 1.0, 2.9)):  # the count
        n = int((w1 - w0) * r / 0.42)
        for k in range(n):
            a = w0 + (w1 - w0) * k / n
            if rng.random() < 0.12:
                continue
            o, t = flat(a), flat(a + math.pi / 2)
            fives(m, rng, o * r + UP * 0.096, o, t, UP, 0.24, w=0.022, col="#38342c")
    for a, r, s in ((0.7, 7.9, 1.0), (2.6, 8.0, 1.3), (4.0, 5.0, 0.8), (5.6, 8.1, 1.1), (1.7, 4.6, 0.6)):  # drifts of chaff
        p = flat(a) * r
        LA.dome(m, rng, (p.x, p.y, 0.03), (s, s * 0.55, 0.13), lambda co, n: mulc(C("#a4a284"), 0.75 + 0.3 * nz(co, 5)), "straw", 0.3, 2, r=rot(z=a + 1.57))
    for p in holes:
        grasses(m, rng, [p + rand_unit(rng) * 0.3 for _ in range(3)], (0.2, 0.4), 2)
    grasses(m, rng, rim(rng, 46, 9.25, jit=0.02), (0.3, 0.6))
    for k in range(4):
        sheaf(m, rng, flat(0.9 + k * 1.7) * 8.0 + UP * 0.17, flat(2.0 + k * 2.2, 0.04), 1.0, 0.13, 4)
    return m


# ================================================================ the mill


def gen_reeve_mill(rng, v):
    """The tower mill. Three sails left; the fourth, the lowest, was torn off with him nailed to it: ropes and nails are on the stump. He has whitewashed his count on the wall ever since, and filled the tower with sacks until its side burst."""
    m = M()
    H, z0 = 8.4, -0.3
    lean = lambda z: V((0.035 * z, 0.018 * z, 0))  # noqa: E731
    rad = lambda z: 3.05 - 0.115 * z + 0.25 * max(0, 1 - z / 1.2) ** 2  # noqa: E731
    on = lambda a, z, q=0.0: lean(z) + flat(a) * (rad(z) + q) + UP * z  # noqa: E731
    dist = lambda a, b: abs((a - b + math.pi) % math.tau - math.pi)  # noqa: E731
    BR = -0.42  # the breach looks to the right and forward
    sd = rng.uniform(0, 50)

    def gone(a, z):
        if (z > 7.4 and dist(a, 1.9) < 0.5 + (z - 7.4) * 0.5):
            return True
        w = 0.62 * max(0.0, 1 - (abs(z - 4.2) / 2.7) ** 2.2) + 0.12 * nz((a * 4, z * 1.3, 0), 1, sd)
        return dist(a, BR) < w and 1.3 < z < 7.1

    def opening(a, z):
        return (dist(a, -math.pi / 2) < 0.21 and z < 2.2) or any(dist(a, wa) < 0.115 and abs(z - wz) < 0.45 for wa, wz in WIN)
    WIN = ((-math.pi / 2 - 0.55, 4.3), (-math.pi / 2 - 0.05, 6.7), (0.9, 5.2), (2.6, 3.4))
    z, j = z0, 0
    base, g = C("#bab6aa"), C(MOSS)
    while z < H:  # the masonry: only the faces of the stones
        ch = rng.uniform(0.38, 0.47)
        z1 = min(H, z + ch)
        zm = (z + z1) / 2
        n = max(12, round(math.tau * rad(zm) / 0.86))
        off = rng.uniform(0, 1)
        cuts = [(k + off + rng.uniform(-0.12, 0.12)) * math.tau / n for k in range(n)]
        for k in range(n):
            a0, a1 = cuts[k], cuts[(k + 1) % n] + (math.tau if k == n - 1 else 0)
            am = (a0 + a1) / 2
            if gone(am, zm) or opening(am, zm):
                if gone(am, zm) and not all(gone(am + da, zm + dz) for da, dz in ((0.17, 0), (-0.17, 0), (0, 0.4), (0, -0.4))):  # broken teeth of the wall
                    if rng.random() < 0.6:
                        stone(m, rng, on(am, zm, -0.32), (0.32, 0.3, ch * 0.5), am + math.pi / 2, moss=0.3)
                continue
            tone = rng.uniform(0.68, 1.04)
            pr = rng.uniform(0.0, 0.05)
            g_ = 0.016 / rad(zm)
            e = 0.05
            o_ = [on(a, zz, -0.03) for a, zz in ((a0, z), (a1, z), (a1, z1), (a0, z1))]
            i_ = [on(a, zz, 0.03 + pr) for a, zz in ((a0 + g_ + e / 3, z + e), (a1 - g_ - e / 3, z + e), (a1 - g_ - e / 3, z1 - e), (a0 + g_ + e / 3, z1 - e))]

            def cc(p, nn, k=1.0):
                q = mulc(base, k * tone * (0.62 + 0.38 * min(1, max(0, p.z / 1.4))) * (0.92 + 0.4 * nz(p, 1.0, sd)))
                q = mixc(q, C("#4c4a42"), 0.45 * smooth01(nz((p.x * 2.5, p.y * 2.5, p.z * 0.35), 1, sd) * 2.2 - 0.2))  # rain streaks
                return mixc(q, g, 0.6 * smooth01(0.8 - p.z * 0.6 + nz(p, 1.4, sd) * 1.5))
            nn = flat(am)
            uv = 0.55
            for q, kk in ((i_, 1.0),) + tuple(([o_[t], o_[(t + 1) % 4], i_[(t + 1) % 4], i_[t]], 0.55) for t in range(4)):
                q_ = q
                if (q_[1] - q_[0]).cross(q_[2] - q_[0]).dot(nn) < 0:
                    q_ = q_[::-1]
                m.face([m.v(p) for p in q_], [(am * rad(zm) * uv + (p - on(am, zm)).dot(flat(am + math.pi / 2)) * uv, p.z * uv) for p in q_], [cc(p, nn, kk) for p in q_], "granite", [nn] * 4)
        z = z1
        j += 1
    na, nzz = 24, 10  # the inside
    dk = C("#6c675c")
    for i in range(nzz):
        for k in range(na):
            a0, a1, za, zb = k * math.tau / na, (k + 1) * math.tau / na, z0 + (H - z0) * i / nzz, z0 + (H - z0) * (i + 1) / nzz
            am, zm = (a0 + a1) / 2, (za + zb) / 2
            if gone(am, zm):
                continue
            quad(m, [on(a0, za, -0.5), on(a1, za, -0.5), on(a1, zb, -0.5), on(a0, zb, -0.5)], -flat(am), lambda p, nn: mulc(dk, 0.35 + 0.35 * smooth01(1.6 - dist(math.atan2(p.y - lean(p.z).y, p.x - lean(p.z).x), BR + math.pi) * 0.8)), "granite", 0.5)
    for wa, wz in WIN + ((-math.pi / 2, 1.0),):
        door = wz == 1.0
        w, h = (0.62, 1.15) if door else (0.27, 0.42)
        r = rot(z=wa + math.pi / 2)
        c = on(wa, wz)
        quad(m, [c + r @ V((x, 0.3, z_)) for x, z_ in ((-w - 0.15, -h), (w + 0.15, -h), (w + 0.15, h), (-w - 0.15, h))], r @ -Y, "#0f0c0a", "granite")
        board(m, rng, c + r @ V((-w - 0.18, -0.08, h + 0.05)), c + r @ V((w + 0.18, -0.08, h + 0.05)), 0.24, 0.3, UP, BLACK)
        for sx in (-1, 1):
            board(m, rng, c + r @ V((sx * w, -0.02, -h)), c + r @ V((sx * w, -0.02, h)), 0.1, 0.22, r @ -Y, BLACK)
        if not door:
            board(m, rng, c + r @ V((-w - 0.1, -0.12, -h - 0.02)), c + r @ V((w + 0.1, -0.12, -h - 0.02)), 0.26, 0.07, UP, OLD)
            board(m, rng, c + r @ V((0, 0.0, -h)), c + r @ V((0, 0.0, h)), 0.04, 0.04, Y, BLACK)
    c = on(WIN[1][0], WIN[1][1])  # a candle in the highest window: he is counting
    wax(m, rng, c + V((0.12, 0.05, -0.4)), 0.16, 0.035)
    quad(m, [c + V((x, 0.22, z_)) for x, z_ in ((-0.16, -0.32), (0.2, -0.32), (0.15, 0.08), (-0.1, 0.12))], -Y, "#e09c50", "glow_candle")
    r = rot(z=1.15)  # the door, open, a plank gone
    hg = on(-math.pi / 2 - 0.2, 0.0)
    for k in range(5):
        if k != 3:
            p = hg + r @ V((0.12 + k * 0.22, -0.1, 0.05))
            board(m, rng, p, p + UP * rng.uniform(1.95, 2.1), 0.2, 0.045, r @ Y, OLD, jag=0.05)
    for zz in (0.45, 1.6):
        board(m, rng, hg + r @ V((0.02, -0.15, zz)), hg + r @ V((1.15, -0.15, zz)), 0.14, 0.04, r @ Y, BLACK)

    # the count on the wall
    for row in range(11):
        zz = 0.75 + row * 0.42
        n = rng.randint(9, 13)
        for k in range(n):
            a = -math.pi / 2 - 1.35 + (k + rng.uniform(-0.1, 0.1)) * 2.35 / 12 * (3.0 / rad(zz)) ** 0.5
            if rng.random() < 0.07 * row or any(opening(a + da, zz + dz) or gone(a + da, zz + dz) for da in (-0.08, 0.05, 0.16) for dz in (-0.12, 0.35)):
                continue
            o = flat(a)
            fives(m, rng, on(a, zz + rng.uniform(-0.03, 0.03), 0.1), UP - o * 0.115, flat(a + math.pi / 2), o, 0.27 if row < 9 else 0.22, 5, 0.032, "#8e8a7a" if row % 4 else "#7c786a")

    # what was behind the wall: a floor, the great spur wheel, sacks to the top
    f = lean(4.0)
    for k in range(9):
        y = -2.0 + k * 0.5
        w = math.sqrt(max(0.1, 2.15 ** 2 - y * y))
        board(m, rng, f + V((-w * 0.2, y, 4.0)), f + V((w * rng.uniform(0.8, 1.12), y, 3.98 - 0.12 * (k % 3))), 0.44, 0.06, UP, BLACK, jag=0.4, moss=0)
    ax = f + V((0.15, 0, 0))
    tube(m, [ax + UP * 3.2, ax + UP * 8.6], [0.17, 0.17], "planks", sides=8, colfn=plain("#6c6258"))
    into_ = M()
    wheel(into_, rng, (0, 0, 0), rot(x=math.pi / 2), 1.25, 20, 8, tint=OLD)
    for k in range(28):
        a = k * math.tau / 28
        board(into_, rng, flat(a) * 1.2, flat(a) * 1.4, 0.07, 0.06, UP, "#b0a48c", moss=0)
    into(m, into_, ax + UP * 6.0, rot(0.07, 0.12, 0))
    bags = []
    for zz, n, r_ in ((1.3, 5, 2.35), (1.95, 5, 2.3), (4.05, 5, 1.9), (4.6, 4, 1.85), (2.6, 3, 2.2)):
        for k in range(n):
            a = BR + (k - (n - 1) / 2) * 0.27
            p = lean(zz) + flat(a) * r_ * rng.uniform(0.93, 1.05) + UP * zz
            bag(m, rng, p, rng.uniform(1.25, 1.5), lie=zz not in (4.05, 1.3))
    o = flat(BR)
    p0 = o * 3.6
    dome(m, rng, (p0.x, p0.y, -0.1), (1.9, 1.7, 1.15), lambda co, n: mulc(C("#4e4e3c"), 0.65 + 0.35 * n.z + 0.35 * nz(co, 3)), "detail", 0.14, 3)
    for k in range(9):
        a, q = BR + rng.uniform(-0.55, 0.55), rng.uniform(4.0, 5.7)
        p = flat(a) * q
        bag(m, rng, V((p.x, p.y, max(0, 0.75 - (q - 4.0) * 0.5))), rng.uniform(1.2, 1.5), lie=k % 3 != 0)
    for k in range(20):
        a, q = BR + rng.uniform(-0.85, 0.85), rng.uniform(3.6, 6.1)
        p = flat(a) * q
        s_ = rng.uniform(0.18, 0.36)
        stone(m, rng, (p.x, p.y, s_ * 0.3), (s_ * 1.2, s_, s_ * 0.7), rng.uniform(0, 3), rot(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 3)))

    # the cap: a boat of slates, half its ribs bare
    top = lean(H) + UP * H
    r = rot(z=0.1) @ rot(x=0.05, y=0.07)
    prof = [(2.5, -0.12), (2.42, 0.35), (2.2, 0.95), (1.8, 1.5), (1.2, 1.95), (0.55, 2.3), (0.14, 2.62)]
    n = 20
    tr = lambda k, i: top + r @ V((math.cos(k * math.tau / n) * prof[i][0], math.sin(k * math.tau / n) * prof[i][0] * 1.1, prof[i][1] + (0.05 * math.sin(k * 2.7) if i == 0 else 0)))  # noqa: E731
    lost = {(k % n, i) for k, i in ((17, 1), (18, 1), (17, 2), (18, 2), (19, 2), (18, 3), (17, 3), (19, 3), (0, 3), (18, 4), (19, 4), (8, 2), (8, 3), (9, 3), (12, 0), (4, 1), (5, 1))}
    for i in range(6):
        for k in range(n):
            am = (k + 0.5) * math.tau / n
            nn = r @ (flat(am) * (0.95 - 0.13 * i) + UP * (0.2 + 0.16 * i))
            q = [tr(k, i), tr(k + 1, i), tr(k + 1, i + 1), tr(k, i + 1)]
            if (k, i) in lost:
                continue
            tone = rng.uniform(0.8, 1.05)
            slip = r @ (flat(am) * 0.05)  # every course lies over the one below
            q_ = [q[0] + slip, q[1] + slip, q[2], q[3]]
            quad(m, q_, nn, lambda p, _n: mixc(mulc(C("#a4a8a6"), tone * (0.9 + 0.4 * nz(p, 1.2, sd))), g, 0.6 * smooth01(nz(p, 0.9, sd) * 2.4 + 0.1)), "slates", 0.5)
            quad(m, [x - nn.normalized() * 0.06 for x in q], -nn, "#2e2a26", "planks", 0.5)
    for k in range(0, n, 2):  # ribs
        tube(m, [tr(k, i) - r @ flat(k * math.tau / n) * 0.09 for i in range(7)], [0.05] * 7, "planks", sides=4, colfn=plain("#6c6258"))
    for k in range(n):
        board(m, rng, tr(k, 0) - UP * 0.05, tr(k + 1, 0) - UP * 0.05, 0.16, 0.14, UP, BLACK)
    tube(m, [tr(0, 6) + V((-0.12, 0, -0.1)), tr(0, 6) + V((-0.13, 0, 0.55))], [0.05, 0.03], "planks", sides=6, colfn=plain(OLD))
    c = tr(0, 6) + V((-0.13, 0, 0.55))
    sickle(m, rng, c, rot(z=0.5), 2.2, handle=False)

    # windshaft and sails
    hub = top + r @ V((0.05, -3.15, 0.95))
    fw = (r @ V((0, -1, 0.12))).normalized()
    tube(m, [top + r @ V((0.02, -0.6, 0.7)), hub - fw * 0.1, hub + fw * 0.45], [0.28, 0.25, 0.22], "planks", sides=9, colfn=lambda f, th, co: mulc(C(BLACK), 0.9 + 0.3 * nz(co, 3)), cap1="flat", cap_mat="planks")
    sx_, up_ = fw.cross(UP).normalized() * -1, None
    up_ = sx_.cross(fw).normalized()
    if up_.z < 0:
        up_ = -up_
    for t0, ln, state in ((math.radians(99), 6.1, 0), (math.radians(189), 6.1, 1), (math.radians(9), 6.0, 2), (math.radians(279), 1.75, 3)):
        d = sx_ * math.cos(t0) + up_ * math.sin(t0)
        s = fw.cross(d).normalized()
        a = hub + fw * 0.2 + fw * (0.12 if state in (0, 3) else 0)
        board(m, rng, a - d * 0.25, a + d * ln, 0.2, 0.17, fw, BLACK if state != 3 else OLD, segs=3, thin=0.6, jag=0.0 if state != 3 else 0.7, moss=0.1)
        if state == 3:
            # the stump: spikes, rope ends, a rag of his sleeve
            for k, (x, q) in enumerate(((-0.02, 0.85), (0.05, 1.15), (-0.05, 1.4))):
                p = a + d * q + s * x + fw * 0.08
                tube(m, [p, p + fw * 0.2 + UP * 0.02], [0.022, 0.018], "metal_rust", sides=4, colfn=plain("#6c4438"), cap1="flat", cap_mat="metal_rust")
            for x, l_ in ((-0.1, 1.6), (0.08, 0.95), (0.0, 2.2)):
                p = a + d * 1.25 + s * x + fw * 0.11
                line(m, [p, p - UP * l_ * 0.5 + V((0.05, -0.03, 0)), p - UP * l_ + V((0.12, 0, 0))], 0.022, HEMP, 4)
            lash(m, a + d * 1.2, d, 0.13, 3, 0.024)
            quad(m, [a + d * q + s * x + fw * 0.088 for q, x in ((0.7, -0.07), (0.75, 0.07), (1.55, 0.05), (1.45, -0.06))], fw, "#43251f", "planks")
            ribbon(m, rng, a + d * 0.95 + fw * 0.12, 1.1, 0.24, "#7c7464", 1.8)
            continue
        w0, w1 = -0.28, 1.35
        n = 11
        for k in range(n):
            q = 1.15 + (ln - 1.25) * k / (n - 1)
            if (state, k) in ((1, 9), (1, 10), (2, 4), (0, 8)):
                continue
            e = w1 * (rng.uniform(0.35, 0.8) if (state, k) in ((1, 7), (1, 8), (2, 5), (0, 9)) else 1)
            tw = fw * 0.22 * (1 - k / n)
            board(m, rng, a + d * q + s * w0, a + d * q + s * e + tw, 0.055, 0.04, fw, OLD, moss=0, jag=0.1 if e < w1 else 0)
        for x, e0, e1 in ((w1, 1.15, ln if state == 0 else (ln * 0.72 if state == 1 else ln * 0.55)), (w1 * 0.5, 1.15, ln * 0.95 if state != 1 else ln * 0.7), (w0, 1.15, ln)):
            tw = lambda q: fw * 0.22 * (1 - (q - 1.15) / (ln - 1.15)) * max(0, x / w1)  # noqa: E731,B023
            board(m, rng, a + d * e0 + s * x + tw(e0), a + d * e1 + s * x + tw(e1), 0.06, 0.04, fw, OLD, segs=2, moss=0, jag=0.15)
        # what is left of the cloth
        rows, cols = 11, 5
        gr = [[a + d * (1.2 + (ln - 1.4) * i / rows) + s * (w0 + (w1 - w0) * jx / cols) + fw * (0.05 + 0.2 * (1 - i / rows) * jx / cols + 0.1 * math.sin(i * 1.3 + jx) * (jx / cols)) + UP * (-0.12 * jx / cols if abs(d.z) < 0.5 else 0) for jx in range(cols + 1)] for i in range(rows + 1)]
        tint = C("#78766c")
        cut = {0: lambda i, jx: i > 7 or (i > 4 and jx > 2) or (i, jx) in ((2, 3), (3, 3), (2, 4)), 1: lambda i, jx: i > 4 or (i > 2 and jx < 2) or (i, jx) == (1, 4), 2: lambda i, jx: i < 3 or i > 8 or (jx > 2 and i < 6) or (i, jx) in ((7, 1), (5, 2))}[state]
        sheet(m, gr, "canvas", lambda co, t: mulc(tint, 0.75 + 0.5 * nz(co, 0.9, sd)), 1.1, outward=lambda c_: fw, back=mulc(tint, 0.5), skip=lambda jx, i: cut(i, jx))
        for i, jx in ((8, 1), (5, 4), (3, 5)):
            ribbon(m, rng, gr[min(rows, i)][jx], rng.uniform(0.7, 1.2), 0.17, "#6e6c62", 1.7, "canvas")
    # below the stump: candles, the first ledger, sheaves; nobody walks there
    for k in range(7):
        p = V((-0.05 + 0.05 * k, -4.6, 0)) + flat(k * 2.4) * (0.25 + 0.07 * k)
        wax(m, rng, (p.x, p.y, 0), rng.uniform(0.08, 0.2), 0.032, lit=k % 2 == 0)
    for x, y, d in ((-1.5, -3.6, (0.1, 0.35, 1)), (-1.85, -3.35, (0.15, 0.3, 1)), (1.3, -3.75, (-0.05, 0.35, 1)), (-1.65, -4.0, (0.2, 0.5, 1))):
        sheaf(m, rng, (x, y, -0.02), d, 1.15, 0.16)
    millstone(m, rng, (-2.95, -2.35, 0.55), rot(z=-0.9) @ rot(x=1.2), 0.75, 0.22, chip=2.0)
    return m


# ================================================================ gate, throne, walls


def gen_reeve_gate(rng, v):
    """Two ploughs reared up on trunks, a harrow hung between them with its teeth down, a fan of scythes above: who comes to him comes under the tools."""
    m = M()
    for sx in (-1, 1):
        b = V((sx * 2.55, 0, 0))
        for dx, dy in ((0.55, 0.45), (0.5, -0.5), (-0.12, 0.0)):
            pole(m, rng, b + V((sx * dx, dy, -0.4)), b + V((-sx * 0.12, dy * 0.12, 4.85 + 0.3 * (dy == 0))), 0.17 if dy == 0 else 0.13, BLACK, 8, 4, 0.08)
        for z in (1.5, 3.2, 4.3):
            q = 1 - z / 5.2
            strawrope(m, rng, [b + V((sx * (0.17 * q + 0.02) + math.cos(t) * (0.27 + 0.3 * q), math.sin(t) * (0.2 + 0.42 * q), z + 0.02 * k)) for k, t in enumerate(np.linspace(0, math.tau * 1.5, 16))], 0.055)
        plough(m, rng, b + V((sx * 0.02, -0.5, 3.05)), rot(z=sx * 0.12) @ rot(x=-0.75), 1.35, handles=True)
        for k in range(5):
            a = -0.6 + k * 1.05
            sheaf(m, rng, b + V((sx * 0.2 + math.cos(a) * 0.72, math.sin(a) * 0.7, -0.03)), V((-math.cos(a) * 0.4, -math.sin(a) * 0.4, 1)), rng.uniform(1.05, 1.25), 0.16, 4)
        sackhead(m, rng, b + V((-sx * 0.08, -0.3, 2.1)), rot(z=-sx * 0.35) @ rot(x=0.35), 1.15)
        line(m, [b + V((-sx * 0.08, -0.25, 2.5)), b + V((-sx * 0.08, -0.12, 2.95))], 0.016)
        for k in range(4):
            tally(m, rng, b + V((sx * (0.05 + 0.1 * k), -0.62, 1.35 - 0.05 * (k % 2))), b + V((sx * (0.05 + 0.1 * k), -0.6, 0.85)), 0.02)
        L.lantern(m, rng, b + V((-sx * 0.62, -0.2, 3.35)), 1.5, "glow_candle", "#ffc070")
        line(m, [b + V((-sx * 0.62, -0.2, 3.72)), b + V((-sx * 0.5, -0.05, 4.8))], 0.013, IRON, 4, "metal_rust")
    pole(m, rng, (-3.3, 0, 4.72), (3.35, 0.05, 4.86), 0.16, BLACK, 8, 5, 0.1)
    pole(m, rng, (-2.7, 0.05, 5.3), (2.75, 0, 5.22), 0.1, OLD, 7, 4, 0.08)
    s = M()
    LA.harrow(s, rng, (0, 0, 0), ID, 3.3, 1.35, tint=OLD)
    into(m, s, (0, -0.1, 4.05), rot(y=0.03) @ rot(x=math.pi / 2) @ rot(y=0))
    for x in (-1.3, 1.3):
        chain(m, rng, [(x, -0.08, 4.62), (x * 0.95, -0.1, 4.8)], 0.07)
    for k in range(9):  # teeth of the harrow, long as fingers, over one's head
        x = -1.4 + k * 0.35
        tube(m, [(x, -0.1, 3.42), (x, -0.12, 3.2), (x + 0.02, -0.16, 2.98)], [0.026, 0.022, 0.003], "metal_rust", sides=4, colfn=plain("#6c5a50"))
    for k in range(7):  # the fan
        t = (k - 3) / 3
        n = 7
        a = math.pi / 2 - t * 1.05
        d, o = V((math.cos(a), 0, math.sin(a))), V((math.sin(a), 0, -math.cos(a)))
        base = V((t * 0.75, 0.0, 5.2))
        sg = 1 if t >= 0 else -1
        ln = 1.55 - 0.4 * abs(t)
        pts = [base + d * ln * q + o * sg * 0.5 * q * q * (0.4 + abs(t)) for q in [i / n for i in range(n + 1)]]
        blade(m, pts, [sg * -1 * (0.1 + 0.05 * math.sin(math.pi * i / n)) if i < n else 0.002 for i in range(n + 1)], Y)
        lash(m, base + d * 0.06, d, 0.05, 2, 0.02)
    yoke(m, rng, (0, -0.2, 5.12), ID, 2.0, (0, 0))
    headbone(m, rng, (0, -0.28, 5.0), rot(x=0.75), 1.35, "bull", 0.3)
    for x, c in ((-1.95, "#6e3a34"), (1.75, "#7c7464"), (0.85, "#6e3a34")):
        ribbon(m, rng, (x, -0.1, 4.65), 1.3, 0.13, c, 1.9)
    grasses(m, rng, rim(rng, 7, 1.0, c=(-2.7, 0)) + rim(rng, 7, 1.0, c=(2.7, 0)), (0.35, 0.65))
    return m


def gen_reeve_throne(rng, v):
    """His seat of judgement: ploughs for arms, ox yokes for a back, a cart wheel behind his head, sickles for a crown. Everybody's tools, handed over for a debt of one sheaf."""
    m = M()
    millstone(m, rng, (0, 0, -0.03), ID, 1.95, 0.3, chip=4.2, hole=False, furrows=0)
    for sx, w in ((-1, 0.85), (1, 0.85)):
        stone(m, rng, (sx * 0.5, -1.75, 0.08), (0.55, 0.35, 0.12), jit=0.06)
    # the seat: two iron-bound bushels and a barn door
    for sx in (-1, 1):
        c = wood(rng, OLD, 0.1)
        I.lathe(m, (sx * 0.55, 0.05, 0.25), [(0.42, 0), (0.46, 0.4), (0.42, 0.8), (0, 0.8)], lambda co, n: mulc(c(co, n), 0.8 + 0.25 * (math.sin(math.atan2(co.y - 0.05, co.x - sx * 0.55) * 13) > -0.7)), "planks", n=13)
        for z in (0.4, 0.88):
            I.lathe(m, (sx * 0.55, 0.05, z), [(0.45, -0.035), (0.475, -0.035), (0.475, 0.035), (0.45, 0.035)], lambda co, n: mulc(C(RUST), 0.9 + 0.4 * nz(co, 6)), "metal_rust", n=13)
    for k in range(5):
        board(m, rng, (-1.05, -0.48 + k * 0.26, 1.1), (1.05, -0.48 + k * 0.26, 1.1), 0.25, 0.08, UP, OLD, moss=0.1, jag=0.06)
    g = [[V((-0.62 + 1.24 * i / 7, -0.62 + 0.02 * math.sin(i * 2.1) - (0.05 if j > 4 else 0) + (0 if j > 3 else 0.33 * (4 - j)), 1.17 + 0.03 * math.sin(i * 1.7 + j) - max(0, j - 4) * 0.2 - (0.06 * math.sin(i * 2.4) if j == 7 else 0))) for i in range(8)] for j in range(8)]
    LA.drape(m, rng, g, "#8c8270", "canvas", out=lambda c: UP * 0.7 - Y, skip=lambda i, j: j == 6 and i in (2, 5))
    # the back
    for sx in (-1, 1):
        pole(m, rng, (sx * 0.95, 0.72, -0.1), (sx * 0.62, 1.02, 4.0), 0.12, BLACK, 8, 4, 0.06, caps=("flat", "point"))
        pole(m, rng, (sx * 1.3, 0.75, -0.1), (-sx * 0.75, 1.0, 3.0), 0.085, BLACK, 7, 3, 0.05)
    for k in range(6):
        x = -0.6 + k * 0.24
        board(m, rng, (x, 0.72, 1.1), (x * 0.95, 0.92, 2.75 + 0.3 * math.sin(k * math.pi / 5)), 0.21, 0.05, Y, OLD, jag=0.25)
    for z, w in ((1.75, 2.2), (2.45, 2.35), (3.1, 2.1)):
        yoke(m, rng, (0, 0.62 + 0.09 * z, z + 0.12), rot(x=-0.1, y=rng.uniform(-0.04, 0.04)), w, (1, 1) if z > 2 else (0, 0))
    wheel(m, rng, (0, 1.13, 3.5), rot(0.1, 0.2, 0), 1.0, 20, 10, lost=(7,), tint=OLD)
    for k in range(9):  # crown of sickles round the wheel
        a = math.pi / 2 + (k - 4) * 0.34
        d = V((math.cos(a), 0, math.sin(a)))
        r = rot(y=math.pi / 2 - a)
        p = V((0, 1.1, 3.5)) + d * 0.98
        s = M()
        sickle(s, rng, (0, 0, 0), ID, 2.3 if k % 2 == 0 else 1.8)
        if k < 4:
            s.verts = [V((-q.x, -q.y, q.z)) for q in s.verts]
            s.faces = [(f[0], f[1], f[2], f[3], tuple(V((-n[0], -n[1], n[2])) for n in f[4]) if f[4] else None) for f in s.faces]
        into(m, s, p, r)
    # arms: ploughs, their shares forward like claws
    for sx in (-1, 1):
        s = M()
        plough(s, rng, (0, 0, 0), ID, 1.0, handles=True)
        if sx < 0:
            s.verts = [V((-q.x, q.y, q.z)) for q in s.verts]
            s.faces = [(f[0][::-1], f[1][::-1], f[2][::-1], f[3], tuple(V((-n[0], n[1], n[2])) for n in f[4][::-1]) if f[4] else None) for f in s.faces]
        into(m, s, (sx * 1.12, -0.35, 1.02), rot(z=-sx * 0.06) @ rot(x=0.1), 1.05)
        pole(m, rng, (sx * 1.15, -0.55, 0.2), (sx * 1.12, -0.45, 1.15), 0.09, BLACK, 7, 2)
    openbook(m, rng, (0.05, -0.12, 1.2), rot(z=0.2))
    line(m, [(0.35, -0.1, 1.2), (0.7, -0.45, 1.2), (0.72, -0.62, 0.95), (0.7, -0.6, 0.4)], 0.012, IRON, 4, "metal_rust")
    for k in range(9):
        x = -0.95 + k * 0.23
        z = 2.4 + 0.06 * math.sin(k * 3)
        if abs(x) > 0.3:
            line(m, [(x, 0.74, z), (x, 0.7, z - 0.2)], 0.006)
            tally(m, rng, (x, 0.7, z - 0.2), (x + 0.02, 0.69, z - 0.62), 0.017)
    for x, a, k in ((-1.45, 0.45, "bull"), (1.5, -0.4, "bull")):
        headbone(m, rng, (x, -1.35, 0.0), rot(0, 0, a), 1.2, k, 0.35, (1, 1) if x < 0 else (1, 0.5))
    for k in range(4):
        bag(m, rng, ((-1.65, -1.95, 1.7, 1.95)[k], (0.35, 0.75, 0.3, 0.75)[k], 0), 1.5)
    for x, y, li in ((-0.75, -1.65, True), (-0.55, -1.85, False), (0.65, -1.8, True), (0.85, -1.6, False), (-0.95, -1.5, True)):
        wax(m, rng, (x, y, 0.2), rng.uniform(0.08, 0.2), 0.035, lit=li)
    grasses(m, rng, rim(rng, 13, 2.2, a0=0, a1=math.pi), (0.3, 0.6))
    return m


def gen_reeve_wall(rng, v):
    """The ring round his floor, four metres a piece. 1 sacks he has filled and never opened, pitchforks between; 2 barn doors and harrows lashed to stakes; 3 the place where it has burst."""
    m = M()
    if v == 0:
        rows = ((0, 7, 1.35), (0.42, 7, 1.35), (0.82, 6, 1.3), (1.18, 5, 1.25))
        for j, (z, n, k) in enumerate(rows):
            for i in range(n):
                x = -1.75 + 3.5 * (i + 0.5 * (j % 2) * (n < 7)) / 6 + rng.uniform(-0.05, 0.05)
                if j == 3 and i in (0, 3):
                    continue
                r = rot(z=rng.uniform(-0.3, 0.3)) @ rot(x=(1.45 if i % 2 else -1.45))
                bag(m, rng, (x, (0.36 if i % 2 else -0.36), z + 0.27), k, r=r)
        for x, z, t in ((-1.6, 2.35, 0.12), (-0.55, 2.6, -0.08), (0.62, 2.3, 0.14), (1.7, 2.55, -0.05)):
            fork(m, rng, (x, 0.12, -0.2), (x + t, -0.25, z), 0.024)
        for x in (-1.95, 1.95):
            pole(m, rng, (x, 0, -0.35), (x + 0.02, 0, 1.9), 0.09, BLACK, 7, 3, caps=("flat", "point"))
        strawrope(m, rng, [V((-1.95 + 3.9 * t, -0.45 + 0.25 * abs(2 * t - 1) ** 3, 1.0 - 0.25 * math.sin(math.pi * t * 2) ** 2)) for t in np.linspace(0, 1, 16)], 0.045)
        spill(m, rng, (0.35, -0.75, -0.02), 0.6, 0.42, 0.22)
        for k, (x, z) in enumerate(((-1.45, 0.35), (-0.3, 0.75), (0.95, 0.38), (1.45, 0.8), (-0.85, 1.12))):  # numbers on the sacks
            p, n = L.hit(m, (x, -3, z), Y)
            if n.y < -0.5:
                s = n.cross(UP).normalized() * -1
                fives(m, rng, p + n * 0.012 - s * 0.05, s.cross(n) * (1 if s.cross(n).z > 0 else -1), s, n, 0.13, 5 - k % 3, 0.014, INK)
    elif v == 1:
        for x in (-1.95, -0.65, 0.7, 1.95):
            pole(m, rng, (x, 0.12, -0.4), (x + rng.uniform(-0.08, 0.08), 0.12, rng.uniform(2.1, 2.6)), 0.1, BLACK, 8, 3, caps=("flat", "point"))
        for x0, n, z1, t in ((-1.9, 6, 2.0, 0.03), (0.78, 5, 1.85, -0.04)):  # doors
            for k in range(n):
                x = x0 + k * 0.22
                board(m, rng, (x, -0.05, 0.02), (x + t, -0.05, z1 + rng.uniform(-0.05, 0.05)), 0.21, 0.04, Y, OLD if x0 < 0 else "#8a948c", jag=0.1)
            for z in (0.35, 1.0, 1.65):
                board(m, rng, (x0 - 0.1, -0.1, z), (x0 + n * 0.22 - 0.1, -0.1, z + t), 0.14, 0.04, Y, BLACK)
            board(m, rng, (x0 - 0.05, -0.11, 0.4), (x0 + n * 0.22 - 0.15, -0.11, 1.6), 0.12, 0.04, Y, BLACK)
        harrow(m, rng, (0.05, -0.18, 1.0), rot(z=0.02) @ rot(x=math.pi / 2 + 0.06), 1.25, 1.7)
        for x, r_ in ((-1.3, 0.1), (1.32, -0.2)):
            sickle(m, rng, (x, -0.17, 1.35), rot(y=r_), 1.8)
        wheel(m, rng, (1.1, 0.35, 1.5), rot(0.05, 0.3, 0.05), 0.75, 18, 8, lost=(2,))
        strawrope(m, rng, [V((-2.0 + 4.0 * t, -0.17, 1.78 - 0.16 * abs(math.sin(math.pi * 3 * t)))) for t in np.linspace(0, 1, 18)], 0.045)
        for k in range(8):
            fives(m, rng, (-1.72 + (k % 4) * 0.28, -0.075, 1.32 - 0.36 * (k // 4) * 1.9), UP, X, -Y, 0.2, 5 if k != 7 else 3, 0.02)
        for x in (-0.65, 0.7):
            lash(m, (x, 0.05, 1.78), UP, 0.13, 3, 0.022)
        ribbon(m, rng, (0.7, 0.05, 2.1), 0.8, 0.1, "#6e3a34", 1.7)
    else:
        drywall(m, rng, [(-2.0, 0.05), (2.0, 0.05)], lambda d: 1.15 - 0.95 * math.exp(-((d - 2.35) / 0.8) ** 4), 0.28, 0.21)
        scatter(m, rng, 12, 0.4, -0.6, 0.9, 0.5, 0.17)
        for x, y, l_ in ((0.2, -0.35, True), (0.75, -0.55, True), (0.45, 0.35, True), (-0.35, -0.8, False)):
            bag(m, rng, (x, y, 0.05), 1.35, lie=l_)
        for x, y, z in ((-1.55, 0.05, 1.12), (-1.0, 0.05, 1.08), (1.6, 0.05, 1.1)):
            bag(m, rng, (x, y, z), 1.3, lie=True)
        spill(m, rng, (0.95, -0.95, -0.02), 0.7, 0.5, 0.2)
        wheel(m, rng, (-0.95, -0.55, 0.52), rot(-0.35, 0, 0.15), 0.62, 16, 8, gap=(3, 6), lost=(1, 2))
        for a, b in (((-1.9, 0.5, -0.3), (-1.75, 0.35, 2.0)), ((1.85, 0.5, -0.3), (1.95, 0.35, 1.8))):
            pole(m, rng, a, b, 0.085, BLACK, 7, 3, caps=("flat", "point"))
        pole(m, rng, (0.35, 0.5, -0.3), (0.85, 0.75, 0.75), 0.085, BLACK, 7, 2, caps=("flat", "broken"))
        pole(m, rng, (0.2, -1.35, 0.06), (1.85, -1.0, 0.08), 0.08, BLACK, 7, 3, caps=("broken", "point"))
        scythe(m, rng, (1.5, -0.45, 0.0), rot(0.1, 0.15, 0.4), 1.0)
        ears(m, rng, (0.5, 0.1, 0.0), UP, 5, 0.6)
    grasses(m, rng, [(x, s * rng.uniform(0.45, 0.6)) for x in np.linspace(-1.9, 1.9, 9) for s in (-1, 1)], (0.3, 0.55))
    return m


def fork(m, rng, a, b, r=0.022, tines=3):
    """A pitchfork, its tines at b."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    s = d.cross(Y).normalized()
    pole(m, rng, a, b - d * 0.28, r, OLD, 5, 2, 0.02)
    for k in range(tines):
        x = (k - (tines - 1) / 2) * 0.11
        tube(m, [b - d * 0.32, b - d * 0.24 + s * x, b - d * 0.1 + s * x * 1.05 - Y * 0.02, b + d * 0.08 + s * x - Y * 0.0], [0.012, 0.011, 0.009, 0.002], "metal_rust", sides=4, colfn=plain(BLADE))


# ================================================================ pillars, effigies, scythes


def gen_reeve_pillar(rng, v):
    """Sheaves bound on posts, storey on storey, one for each hungry year. 1 whole, a harvest crown on top; 2 with somebody bound among the straw; 3 broken, what fell has taken root."""
    m = M()
    h = (4.6, 4.3, 2.3)[v]
    pole(m, rng, (0, 0, -0.5), (0.06, 0.04, h), 0.15, BLACK, 9, 5, 0.06, caps=("flat", "broken" if v == 2 else "point"))
    storeys = ((0.05, 0.42, 8), (1.05, 0.36, 7), (2.0, 0.31, 6), (2.9, 0.26, 5)) if v < 2 else ((0.05, 0.42, 7), (1.0, 0.34, 5))
    for j, (z, r, n) in enumerate(storeys):
        for k in range(n):
            a = k * math.tau / n + j * 0.4 + rng.uniform(-0.06, 0.06)
            if v == 1 and j == 1 and dist_(a, -math.pi / 2) < 0.75:
                continue
            if v == 1 and j == 2 and dist_(a, -math.pi / 2) < 0.5:
                continue
            o = flat(a)
            sheaf(m, rng, o * r + UP * z, UP + o * rng.uniform(0.08, 0.2) if j else UP - o * 0.03, rng.uniform(1.05, 1.2), 0.155 - 0.012 * j, 3)
        strawrope(m, rng, [flat(t) * (r + 0.15 - 0.01 * j) + UP * (z + 0.5 + 0.03 * i / 5) for i, t in enumerate(np.linspace(0, math.tau * 1.04, 15))], 0.045, tint="#b4b094")
    if v == 0:
        c = V((0.05, 0.03, 4.45))  # the crown: three hoops crossed
        strawrope(m, rng, [c + flat(t) * 0.55 for t in np.linspace(0, math.tau, 19)], 0.055, tint="#b4b094")
        for q in range(2):
            strawrope(m, rng, [c + flat(q * math.pi / 2 + 0.4) * 0.55 * math.cos(t) + UP * 0.6 * math.sin(t) for t in np.linspace(0, math.pi, 11)], 0.045, tint="#b4b094")
        for k in range(12):
            ears(m, rng, c + flat(k * math.tau / 12) * 0.55, flat(k * math.tau / 12) + UP * 0.3, 1, 0.42)
        for k in range(5):
            ribbon(m, rng, c + flat(k * 1.26 + 0.3) * 0.55, rng.uniform(0.9, 1.4), 0.08, ("#6e3a34", "#7c7464")[k % 2], 2.0)
        for k in range(6):
            sickle(m, rng, V((0, 0, 1.45)) + flat(-0.4 - k * 0.45) * 0.56, rot(z=-0.4 - k * 0.45 + math.pi / 2) @ rot(y=0.3), 1.3)
    elif v == 1:
        s = V((0, -0.5, 1.12))
        sleeve(m, rng, [s, s + UP * 0.35 - Y * 0.03, s + UP * 0.8, s + UP * 1.02], 0.24, 0.17, "#7a766c", 0)
        for sx in (-1, 1):
            sleeve(m, rng, [s + V((sx * 0.17, 0, 0.92)), s + V((sx * 0.4, -0.06, 0.66)), s + V((sx * 0.3, -0.16, 0.42))], 0.1, 0.075, "#7a766c", 5)
        for z in (0.3, 0.66):
            strawrope(m, rng, [V((math.cos(t) * 0.58, -0.14 + math.sin(t) * 0.66, 1.12 + z + 0.02 * math.sin(t * 3))) for t in np.linspace(0, math.tau, 19)], 0.04, tint="#8c8468")
        sackhead(m, rng, s + V((0, -0.03, 1.02)), rot(0.32, 0.12, 0.1), 1.05, mouth=True)
        c = V((0.05, 0.03, 4.2))
        yoke(m, rng, c + UP * 0.02, rot(z=0.12), 1.9, (1, 1))
        for sx in (-1, 1):  # a scale: grain on one side, a stone on the other, and it does not hold level
            e = c + V((sx * 0.85, 0, -0.02))
            q = e - UP * (0.75 if sx < 0 else 0.55)
            for t in (0.3, 2.4, 4.5):
                line(m, [e, q + flat(t) * 0.24], 0.007)
            I.lathe(m, q, [(0, -0.06), (0.18, -0.03), (0.26, 0.03), (0.23, 0.02), (0, -0.03)], lambda co, n: mulc(C(RUST), 0.8 + 0.4 * n.z), "metal_rust", n=11)
            if sx < 0:
                boulder(m, rng, (0.14, 0.12, 0.12), q, 0.2, 1, tint=STONE)
            else:
                spill(m, rng, q - UP * 0.03, 0.17, 0.17, 0.1)
    else:
        for k, (a, d) in enumerate(((0.3, 0.9), (1.4, -0.6), (3.5, 0.4), (4.6, 1.2), (5.5, -0.4))):
            p = flat(a) * 1.05 + UP * 0.12
            sheaf(m, rng, p, flat(a + d, 0.03), 1.1, 0.15, 3)
            for q in range(3):
                e = p + flat(a + d) * rng.uniform(0.0, 0.3)
                limb(m, rng, [e, e + flat(rng.uniform(0, 6)) * 0.25 + UP * 0.03, e + flat(rng.uniform(0, 6)) * 0.55 - UP * 0.12], 0.018, 0.006, "bark_dead", "#b0a68c", 4)
        pole(m, rng, (0.75, -0.55, 0.12), (2.6, -1.35, 0.14), 0.14, BLACK, 8, 3, caps=("broken", "point"))
        ears(m, rng, (0.06, 0.04, 2.0), UP, 5, 0.6, spread=0.6)
        ribbon(m, rng, (0.1, -0.1, 2.2), 1.0, 0.09, "#6e3a34", 1.6)
    grasses(m, rng, rim(rng, 10, 0.75), (0.3, 0.55))
    return m


def dist_(a, b):
    return abs((a - b + math.pi) % math.tau - math.pi)


def gen_reeve_effigy(rng, v):
    """Straw men that he set up to be paid by. 1 kneels and holds out a sheaf; 2 stands with its arms on a flail, a tally stick for each finger; 3 a corn dolly taller than a man, hung in a frame, turning."""
    m = M()
    if v == 0:
        t = "#807a6e"
        sleeve(m, rng, [(0, 0.35, 0.42), (0, 0.18, 0.75), (0, -0.08, 1.05), (0, -0.25, 1.2)], 0.24, 0.19, t, 0)
        for sx in (-1, 1):
            sleeve(m, rng, [(sx * 0.15, 0.33, 0.5), (sx * 0.2, -0.12, 0.5), (sx * 0.21, -0.38, 0.32)], 0.15, 0.13, "#6c6a64", 0)
            sleeve(m, rng, [(sx * 0.21, -0.38, 0.3), (sx * 0.2, 0.0, 0.14), (sx * 0.2, 0.42, 0.12)], 0.13, 0.09, "#6c6a64", 8)
            sleeve(m, rng, [(sx * 0.17, -0.2, 1.12), (sx * 0.3, -0.45, 0.98), (sx * 0.2, -0.78, 1.0)], 0.1, 0.08, t, 6)
        sheaf(m, rng, (-0.55, -0.85, 1.05), (1, -0.08, 0.05), 1.05, 0.13)
        sackhead(m, rng, (0, -0.32, 1.22), rot(0.42, 0, 0.12), 1.1, mouth=True)
        line(m, [V((math.cos(a) * 0.235, 0.2 + math.sin(a) * 0.2, 0.7 - 0.15 * math.sin(a))) for a in np.linspace(0, math.tau, 11)], 0.02)
        for k in range(3):
            tally(m, rng, (0.12 + 0.05 * k, 0.05, 0.68), (0.16 + 0.07 * k, -0.02, 0.35), 0.015)
        straws(m, rng, (0, 0.38, 0.45), (0, 1, 0.2), 10, 0.3)
        patch(m, rng, (0, -0.1, 0), 0.8, 0.9, LA.MUD, 0.015)
        wax(m, rng, (-0.45, -0.95, 0.01), 0.1)
        wax(m, rng, (0.4, -1.0, 0.01), 0.06, lit=False)
        pole(m, rng, (0.03, 0.42, -0.2), (0.0, -0.1, 1.3), 0.03, BLACK, 5, 1)
    elif v == 1:
        pole(m, rng, (0, 0.06, -0.4), (0.04, 0.04, 2.3), 0.065, BLACK, 7, 3)
        pole(m, rng, (-1.15, 0.03, 1.75), (0.95, 0.03, 1.88), 0.042, OLD, 6, 2)
        e = V((0.97, 0.03, 1.88))  # the flail's swingle hangs from its end
        chain(m, rng, [e, e + V((0.05, -0.02, -0.14))], 0.04)
        pole(m, rng, e + V((0.05, -0.02, -0.14)), e + V((0.12, -0.06, -0.85)), 0.045, OLD, 7, 2)
        n = 15
        rows = []
        for z, a, b in ((2.02, 0.13, 0.1), (1.86, 0.36, 0.19), (1.45, 0.31, 0.23), (1.1, 0.3, 0.22), (0.7, 0.43, 0.32), (0.25, 0.56, 0.44)):
            rows.append([V((0.02 + math.cos(t) * a * (1 + 0.1 * math.sin(t * 6 + z * 3)), 0.04 + math.sin(t) * b * (1 + 0.1 * math.sin(t * 6 + z * 3)), z + (0.13 * math.sin(t * 4 + 1) if z < 0.5 else 0))) for t in np.linspace(0, math.tau, n + 1)])
        LA.drape(m, rng, rows, "#6e6a62", out=lambda c: V((c.x, c.y - 0.04, 0)), skip=lambda i, j: j == 4 and i in (3, 4, 9, 12))
        for sx, x in ((-1, -0.95), (1, 0.8)):
            sleeve(m, rng, [(sx * 0.2, 0.03, 1.82), (sx * 0.55, 0.03, 1.79 + 0.03 * sx), (x, 0.03, 1.77 + 0.05 * (sx > 0))], 0.13, 0.16, "#6e6a62", 0)
            for k in range(6):
                tally(m, rng, (x + sx * 0.02, 0.03 + (k - 2.5) * 0.035, 1.74 + 0.05 * (sx > 0)), (x + sx * rng.uniform(0.12, 0.25), 0.03 + (k - 2.5) * 0.07, 1.3 + 0.08 * (k % 2)), 0.014)
        sackhead(m, rng, (0.03, 0.02, 2.03), rot(0.15, 0.25, -0.1), 1.2, mouth=True)
        I.lathe(m, (0.11, 0.02, 2.4), [(0.44, -0.03), (0.3, 0.0), (0.2, 0.04), (0.19, 0.2), (0.14, 0.26), (0, 0.25)], lambda co, nn: mulc(C("#66645a"), 0.75 + 0.5 * nz(co, 6)), "straw", n=15, bump=0.07, axis=(0.25, -0.15, 1))
        for k in range(3):
            p, _ = L.hit(m, (-0.03, -3, 1.56 - 0.17 * k), Y)
            fives(m, rng, p + V((-0.05, -0.014, -0.06)), UP, X, -Y, 0.12, 5, 0.013, "#847e6c")
        strawrope(m, rng, [V((0.02 + math.cos(t) * 0.33, 0.04 + math.sin(t) * 0.25, 1.15)) for t in np.linspace(0, math.tau, 13)], 0.032)
        straws(m, rng, (0.02, 0.0, 0.35), -UP, 14, 0.35, 0.7)
        for x in (-0.42, 0.45):
            straws(m, rng, (x * 0.3, -0.05, 2.05), (x, -0.3, 0.1), 5, 0.25)
    else:
        for k in range(3):
            a = -math.pi / 2 + math.pi / 3 + k * math.tau / 3
            pole(m, rng, flat(a) * 1.25 - UP * 0.25, flat(a + math.pi) * 0.12 + UP * 3.75, 0.065, BLACK, 7, 4, 0.06)
        lash(m, (0, 0, 3.48), UP, 0.17, 3, 0.025)
        line(m, [(0, 0, 3.45), (0, 0, 2.95)], 0.02, HEMP, 5)
        prof = lambda t: 0.06 + 0.44 * math.sin(math.pi * min(1, t * 1.06)) ** 1.3  # noqa: E731  # the plaited drop
        turns, n = 10, 130
        strawrope(m, rng, [V((math.cos(t * turns * math.tau) * prof(t), math.sin(t * turns * math.tau) * prof(t), 2.95 - 1.75 * t)) for t in [i / n for i in range(n + 1)]], 0.05, tint="#b0ae90", twist=2.0, sides=5)
        core = C("#4c4836")
        tube(m, [(0, 0, 2.95 - 1.75 * t) for t in (0.05, 0.2, 0.35, 0.5, 0.65, 0.8, 0.95)], [prof(t) * 0.86 for t in (0.05, 0.2, 0.35, 0.5, 0.65, 0.8, 0.95)], "stalks", sides=9, colfn=plain(core))
        for k in range(16):
            o = flat(k * 2.4)
            ears(m, rng, V((0, 0, 1.24)) + o * 0.05, -UP + o * 0.35, 1, 0.75, spread=0.12)
        for sx in (-1, 1):  # arms: two plaits, holding themselves
            strawrope(m, rng, [(sx * 0.1, -0.05, 2.75), (sx * 0.5, -0.1, 2.6), (sx * 0.68, -0.25, 2.25), (sx * 0.45, -0.45, 1.98), (sx * 0.08, -0.5, 1.95)], 0.06, 0.045, tint="#b0ae90")
        strawrope(m, rng, [V((math.cos(t) * 0.17, 0.0, 3.08 + math.sin(t) * 0.17)) for t in np.linspace(0, math.tau, 14)], 0.05, tint="#b0ae90")
        for k in range(4):
            ribbon(m, rng, (0.06 * (k - 1.5), -0.5, 1.92), rng.uniform(0.6, 1.0), 0.07, ("#6e3a34", "#7c7464")[k % 2], 2.2)
        patch(m, rng, (0, 0, 0), 0.85, 0.8, "#64645a", 0.015, 0.2, 20, "straw")
        for k in range(5):
            wax(m, rng, flat(k * 1.26 + 0.2) * 0.62 + UP * 0.01, rng.uniform(0.05, 0.16), lit=k % 2 == 0)
    grasses(m, rng, rim(rng, 9, 1.0 if v < 2 else 1.35), (0.25, 0.5))
    return m


def gen_reeve_scythes(rng, v):
    """1 a fence of scythes, each with its owner's mark, no owner; 2 blades set round a hub like the rays of a sun that does not rise."""
    m = M()
    if v == 0:
        for k in range(8):
            x = -1.75 + k * 0.5
            scythe(m, rng, (x, 0.05 * (-1) ** k, -0.12), rot(rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.12), rng.uniform(-0.35, 0.35) + (math.pi if k % 3 == 1 else 0)), rng.uniform(1.1, 1.35))
        pole(m, rng, (-2.0, -0.05, 0.85), (2.0, -0.02, 0.95), 0.05, BLACK, 7, 4)
        for x in (-1.95, 1.95):
            pole(m, rng, (x, -0.02, -0.35), (x, 0, 1.25), 0.07, BLACK, 7, 2)
        for k in range(8):
            lash(m, (-1.75 + k * 0.5 + 0.03, 0.0, 0.88 + 0.012 * k), UP, 0.055, 2, 0.013)
        for x, c in ((-1.25, "#6e3a34"), (0.3, "#7c7464"), (1.3, "#6c7880")):
            ribbon(m, rng, (x, -0.06, 0.92), 0.5, 0.06, c, 1.9)
        bag(m, rng, (-0.3, -0.5, 0), 1.2)
        boot(m, rng, (0.7, -0.45, 0.0), 0.3, 1.1)
        boot(m, rng, (0.88, -0.42, 0.0), 0.1, 1.1)
        grasses(m, rng, [(x, rng.uniform(-0.35, 0.35)) for x in np.linspace(-1.9, 1.9, 11)], (0.3, 0.55))
    else:
        pole(m, rng, (0, 0.12, -0.5), (0.04, 0.1, 2.55), 0.13, BLACK, 8, 4)
        for sx in (-1, 1):
            pole(m, rng, (sx * 0.75, 0.35, -0.2), (0.0, 0.14, 1.35), 0.07, BLACK, 7, 2)
        c = V((0.03, -0.08, 2.35))
        r = rot(0.05, 0.1, 0)
        wheel(m, rng, c, r, 0.55, 16, 8, tint=OLD)
        for k in range(12):
            a = k * math.tau / 12 + 0.1
            d, o = r @ V((math.cos(a), 0, math.sin(a))), r @ V((-math.sin(a), 0, math.cos(a)))
            if k == 8:  # one is missing
                continue
            n, ln = 7, 1.05 if k % 2 else 0.85
            pts = [c - Y * 0.03 + d * (0.42 + ln * t) + o * 0.38 * t * t for t in [i / n for i in range(n + 1)]]
            blade(m, pts, [0.1 + 0.05 * math.sin(math.pi * i / n) if i < n else 0.002 for i in range(n + 1)], Y)
        sackhead(m, rng, c + V((0, -0.2, -0.25)), rot(0.1, 0.08, 0.05), 1.3, tint="#a09478", mouth=True)
        straws(m, rng, c + V((0, -0.12, -0.25)), (0, -0.3, -1), 10, 0.32, 0.5)
        for k in range(5):
            sheaf(m, rng, flat(k * 1.26 + 0.5) * 0.42 - UP * 0.03 + Y * 0.1, UP - flat(k * 1.26 + 0.5) * 0.3, 1.05, 0.14, 3)
        fallen = [V((0.95 + 0.95 * t, -0.75 + 0.3 * t * t, 0.04)) for t in [i / 7 for i in range(8)]]
        blade(m, fallen, [0.1 + 0.05 * math.sin(math.pi * i / 7) if i < 7 else 0.002 for i in range(8)], UP)
        grasses(m, rng, rim(rng, 10, 0.95), (0.3, 0.55))
    return m


# ================================================================ the last sheaf


def last_sheaf(m, rng, at, h=1.5, r=0.24, ribbons=3):
    """The last sheaf of the hungry year: larger than others, still alive; candle light deep between its stalks."""
    at = V(at)
    lo, hi = C("#8a8c6c"), C("#c0c49c")
    prof = ((1.45, 0), (1.05, 0.2), (0.72, 0.42), (0.78, 0.5), (1.05, 0.66), (0.8, 0.76))
    n = 20
    tube(m, [at + UP * h * z for _, z in prof], [r * k for k, _ in prof], "stalks", sides=n, tex_w=0.5, tex_h=0.6, colfn=lambda f, th, co: mulc(mixc(lo, hi, f), 0.55 if round(th / math.tau * n) % 5 == 0 else 1.0), rfn=lambda i, th: 0.84 if round(th / math.tau * n) % 5 == 0 and i != 3 else 1.04)
    for k in range(4):  # light in the furrows between the stalks
        a = (k * 5) * math.tau / n
        for t0, t1, rr in ((0.52, 0.66, 0.92), (0.24, 0.4, 0.95)):
            # frames(): theta runs in the tube's own frame, so ask the skin itself
            o = flat(a)
            p, nn = L.hit(m, at + UP * h * (t0 + t1) / 2 + o * 2, -o)
            s = UP.cross(o)
            q = p + o * 0.012
            quad(m, [q - UP * h * (t1 - t0) * 0.5, q + s * 0.012, q + UP * h * (t1 - t0) * 0.5, q - s * 0.012], o, "#ffc884", "glow_candle")
    for t in np.linspace(0.62, 0.7, 2):
        for k in range(3):
            a = k * 2.1 + t * 20
            R.ball(m, at + UP * h * (t + 0.12) + flat(a) * r * 0.5, 0.022, C("#ffc884"), "glow_candle", 1.6, 1)
    strawrope(m, rng, [at + UP * h * 0.45 + flat(t) * r * 0.8 + UP * 0.02 * math.sin(t * 2) for t in np.linspace(0, math.tau, 13)], r * 0.13, tint="#6e3a34")
    for k in range(ribbons):
        ribbon(m, rng, at + UP * h * 0.45 + flat(-1.6 + k * 0.5) * r * 0.85, h * rng.uniform(0.35, 0.55), 0.06, "#6e3a34", 1.9)
    for k in range(26):
        o = flat(k * 2.4)
        q = (k / 26) ** 0.6
        s = h * rng.uniform(0.46, 0.6)
        card(m, at + UP * h * 0.6 + o * r * 0.4 * q, UP + o * (0.12 + 0.62 * q), UP.cross(o), s, s * 0.8, "barley", mulc(leafc("barley_pale", rng), rng.uniform(0.9, 1.12)), normal=(o * 0.5 + UP * 0.8), segs=2, sag=(o * 0.35 - UP * 0.3) * q)


def gen_reeve_sheaf(rng, v):
    """1 on a bushel upon a millstone, everybody's candles round it; 2 under lock: barrel hoops and chain round it, hung from a yoke, so that nobody gives it back."""
    m = M()
    if v == 0:
        millstone(m, rng, (0, 0, -0.03), ID, 0.95, 0.24, chip=0.8, hole=False, furrows=12)
        c = wood(rng, OLD, 0.1)
        I.lathe(m, (0, 0, 0.21), [(0.36, 0), (0.4, 0.2), (0.41, 0.42), (0.37, 0.42), (0.35, 0.3), (0, 0.3)], lambda co, n: mulc(c(co + UP * 0.5, n), 0.8 + 0.25 * (math.sin(math.atan2(co.y, co.x) * 13) > -0.7)), "planks", n=15)
        for z in (0.29, 0.56):
            I.lathe(m, (0, 0, z), [(0.4, -0.025), (0.425, -0.025), (0.425, 0.025), (0.4, 0.025)], lambda co, n: mulc(C(RUST), 0.9 + 0.4 * nz(co, 6)), "metal_rust", n=15)
        spill(m, rng, (0, 0, 0.5), 0.35, 0.35, 0.09)
        last_sheaf(m, rng, (0, 0, 0.5), 1.55, 0.24)
        for k in range(9):
            a = -math.pi / 2 + (k - 4) * 0.42
            wax(m, rng, flat(a) * rng.uniform(0.62, 0.8) + UP * 0.21, rng.uniform(0.05, 0.2), 0.03, lit=k % 2 == 0)
        for a in (0.3, 2.8):
            openbook(m, rng, flat(a) * 1.25 + UP * 0.02, rot(z=a - 1.2), 0.5, 0.36) if a < 1 else book(m, rng, flat(a) * 1.2, rot(z=a))
        cornfolk(m, rng, (0.62, -0.45, 0.21), rot(z=0.4), 0.3)
    else:
        for sx in (-1, 1):
            for sy in (-1, 1):
                pole(m, rng, (sx * 0.95, sy * 0.5, -0.3), (sx * 0.8, -sy * 0.06, 2.85), 0.08, BLACK, 7, 3)
            lash(m, (sx * 0.81, 0, 2.62), UP, 0.13, 3, 0.022)
        yoke(m, rng, (0, 0, 2.75), ID, 2.2, (0, 0))
        base = V((0, 0, 0.75))
        last_sheaf(m, rng, base, 1.3, 0.21, 2)
        for z, r in ((0.02, 0.4), (0.55, 0.44), (1.1, 0.42)):
            I.lathe(m, base + UP * z, [(r, -0.03), (r + 0.02, -0.03), (r + 0.02, 0.03), (r, 0.03)], lambda co, n: mulc(C(RUST), 0.9 + 0.4 * nz(co, 6)), "metal_rust", n=16)
        for k in range(6):
            o = flat(k * math.tau / 6 + 0.3)
            tube(m, [base + o * 0.41 + UP * 0.0, base + o * 0.46 + UP * 0.55, base + o * 0.43 + UP * 1.1, base + o * 0.22 + UP * 1.5, base + UP * 1.62], [0.014] * 5, "metal_rust", sides=4, colfn=plain(IRON))
        board(m, rng, base + V((-0.42, 0, -0.02)), base + V((0.42, 0, -0.02)), 0.5, 0.04, UP, BLACK)
        chain(m, rng, [base + UP * 1.62, (0, 0, 2.7)], 0.05)
        for sx in (-1, 1):
            chain(m, rng, [base + V((sx * 0.4, 0, 0.02)), (sx * 0.72, 0.1, 0.35), (sx * 0.98, 0.3, 0.03)], 0.05)
        I.lathe(m, base + V((0, -0.5, 0.5)), [(0, -0.03), (0.07, -0.03), (0.07, 0.03), (0, 0.03)], lambda co, n: C(RUST), "metal_rust", n=10, axis=-Y)
        quad(m, [base + V((x, -0.533, z)) for x, z in ((-0.012, 0.47), (0.012, 0.47), (0.012, 0.52), (-0.012, 0.52))], -Y, "#100c0a")
        for k in range(8):
            q = flat(rng.uniform(0, 6.28)) * rng.uniform(0.2, 0.7)
            ears(m, rng, q + UP * 0.03, flat(rng.uniform(0, 6.28), 0.1), 1, 0.35, spread=0.1)
        for x in (-0.55, 0.5, 0.75):
            wax(m, rng, (x, -0.7 - 0.1 * abs(x), 0), 0.1, lit=x < 0.6)
    if v == 1:
        grasses(m, rng, rim(rng, 11, 1.15), (0.25, 0.5))
    return m


# ================================================================ lanterns, roots, skulls, tallies, the bell


def gen_reeve_lantern(rng, v):
    """1 a corn measure of wicker on a scythe's handle, a candle in it; 2 a cart wheel laid on a post, a candle on each spoke for each house that owes."""
    m = M()
    if v == 0:
        pts = [V(p) for p in ((0, 0, -0.4), (0.05, 0, 0.8), (-0.04, 0, 1.7), (0.05, 0, 2.5), (0.35, 0, 2.95), (0.72, 0, 2.9))]
        tube(m, pts, [0.06, 0.055, 0.05, 0.045, 0.036, 0.026], "bark_dead", sides=7, colfn=lambda f, th, co: mulc(C(OLD), 0.7 + 0.3 * f), cap1="flat")
        blade(m, [V((0.05 - 0.95 * math.sin(t * 1.2), 0, 2.52 + 0.28 * math.sin(t * 2.4) - 0.45 * t * t)) for t in [i / 8 for i in range(9)]], [0.05 + 0.08 * math.sin(math.pi * min(1, 0.25 + 0.75 * i / 8)) if i < 8 else 0.002 for i in range(9)], Y)
        c = V((0.72, 0, 2.25))
        chain(m, rng, [(0.72, 0, 2.88), c + UP * 0.3], 0.035)
        n = 12
        for k in range(n):
            a = k * math.tau / n
            o = flat(a)
            twig(m, rng, c + o * 0.16 - UP * 0.24, c + o * 0.21 + UP * 0.16, 0.012, "#a89c84", 4)
        for z, r, h in ((-0.23, 0.175, 0.05), (-0.03, 0.2, 0.035), (0.16, 0.22, 0.05)):
            I.lathe(m, c + UP * z, [(r - 0.02, -h), (r + 0.012, -h), (r + 0.016, h), (r - 0.015, h)], lambda co, nn: mulc(C("#a89c84"), 0.75 + 0.3 * math.sin(math.atan2(co.y, co.x - c.x) * 12)), "planks", n=12)
        I.lathe(m, c - UP * 0.26, [(0, 0), (0.17, 0), (0.17, 0.03), (0, 0.03)], lambda co, nn: C(BLACK), "planks", n=10)
        for t in (0.5, 2.6, 4.7):
            line(m, [c + flat(t) * 0.21 + UP * 0.18, c + UP * 0.36], 0.007, IRON, 3, "metal_rust")
        wax(m, rng, c - UP * 0.24, 0.12, 0.045, lit=False)
        R.ball(m, c - UP * 0.055, 0.05, C("#ffc070"), "glow_candle", 1.8, 2)
        for k in range(4):
            tally(m, rng, (0.06 + 0.03 * k, -0.06, 1.45), (0.09 + 0.05 * k, -0.08, 1.05 - 0.04 * k), 0.015)
        lash(m, (-0.02, 0, 1.48), UP, 0.055, 2)
        for k in range(4):
            stone(m, rng, flat(k * 1.6) * 0.2 + UP * 0.08, (0.17, 0.13, 0.13), k * 1.6)
        sheaf(m, rng, (-0.2, -0.22, 0.1), (0.15, 0.2, 1), 0.85, 0.11, 4)
    else:
        pole(m, rng, (0, 0, -0.4), (0.05, 0.02, 1.85), 0.11, BLACK, 8, 3)
        for k in range(3):
            pole(m, rng, flat(k * 2.1 + 0.3) * 0.55 - UP * 0.1, flat(k * 2.1 + 0.3) * 0.08 + UP * 0.85, 0.05, BLACK, 6, 2)
        c = V((0.05, 0.02, 1.92))
        r = rot(0.06, 0.05, 0)
        wheel(m, rng, c, r @ rot(x=math.pi / 2), 0.78, 18, 9, tint=OLD, gap=(11, 13))
        for k in range(9):
            a = (k + 0.4) * math.tau / 9
            q = c + r @ (flat(-a) * 0.71 + UP * 0.04)
            if k == 6:
                continue
            h = (0.18, 0.1, 0.05, 0.22, 0.13, 0.08, 0.1, 0.2, 0.04)[k]
            wax(m, rng, q, h, 0.036, lit=h > 0.07)
            for t in range(2):  # drips over the rim
                e = q + r @ (flat(-a + 0.05 * t - 0.02) * 0.09)
                line(m, [e, e - UP * 0.05, e - UP * rng.uniform(0.09, 0.24)], 0.011, "#b8ae94", 4)
        wax(m, rng, c + UP * 0.12, 0.26, 0.05)
        for k in range(5):
            a = k * 1.26 + 0.2
            e = c + flat(a) * 0.6 - UP * 0.05
            line(m, [e, e - UP * 0.25], 0.006)
            tally(m, rng, e - UP * 0.25, e - UP * rng.uniform(0.55, 0.7), 0.016)
        millstone(m, rng, (0.7, -0.35, 0.02), rot(0.05, -0.12, 0), 0.42, 0.14)
    grasses(m, rng, rim(rng, 8, 0.6), (0.25, 0.5))
    return m


def rootling(m, rng, pts, r0, r1, hairs=6, sprout=True, tint="#a4987e"):
    """A thick pale root of the barley, twisted like rope, with hair roots, putting up green ears where it can."""
    pts = [V(p) for p in pts]
    fine = GW.smooth_(pts) if hasattr(GW, "smooth_") else [q for a, b, c, d in zip([pts[0]] + pts, pts, pts[1:], pts[2:] + [pts[-1]]) for q in [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (0, 0.33, 0.66)]] + [pts[-1]]
    n = len(fine) - 1
    c, sd = C(tint), rng.uniform(0, 50)
    tube(m, fine, [r0 + (r1 - r0) * i / n for i in range(n + 1)], "bark_dead", sides=9, rfn=lambda i, th: 1 + 0.2 * math.sin(th * 3 + i * 0.7), colfn=lambda f, th, co: mixc(mulc(c, (0.55 + 0.45 * min(1, max(0, co.z / 0.5))) * (0.85 + 0.25 * math.sin(th * 3 + f * n * 0.7) + 0.3 * nz(co, 3, sd))), C(MOSS), 0.35 * smooth01(nz(co, 1.6, sd) * 2)))
    for k in range(hairs):
        p, d = point_on(fine, rng.uniform(0.1, 0.95))
        o = (rand_unit(rng) - UP * 0.7).normalized()
        limb(m, rng, [p, p + o * r0 * 2.2 + d * 0.1, V((p.x, p.y, max(-0.05, p.z - 0.5))) + o * r0 * 3 + d * 0.15], r0 * 0.16, 0.004, "bark_dead", tint, 4)
    if sprout:
        for k in range(hairs // 2 + 1):
            p, d = point_on(fine, rng.uniform(0.2, 0.8))
            ears(m, rng, p + UP * r0 * 0.7, UP + d * 0.3, 2, rng.uniform(0.4, 0.65), "barley", 0.35)
    return fine


def crack(m, rng, at, r=0.5):
    """Flags lifted and earth thrown up where a root breaks through."""
    at = V(at)
    dome(m, rng, at - UP * 0.04, (r, r * 0.85, 0.2), earthy(rng), sub=2, wob=0.25)
    for k in range(4):
        a = k * 1.57 + rng.uniform(-0.4, 0.4)
        o = flat(a)
        stone(m, rng, at + o * r * 0.85 + UP * 0.12, (rng.uniform(0.22, 0.34), rng.uniform(0.16, 0.26), 0.07), a, rot(z=a) @ rot(y=-rng.uniform(0.35, 0.75)) @ rot(z=1.57))


def gen_reeve_roots(rng, v):
    """The barley he would not give back has gone looking for the land. 1 an arch over the floor, 2 a coil pulling a plough under, 3 five fingers round a millstone."""
    m = M()
    if v == 0:
        rootling(m, rng, ((-1.9, 0.1, -0.3), (-1.6, 0.0, 0.8), (-0.6, -0.1, 1.55), (0.7, 0.1, 1.35), (1.65, 0.0, 0.5), (1.95, 0.05, -0.3)), 0.24, 0.15, 11)
        rootling(m, rng, ((-1.7, 0.45, -0.3), (-1.3, 0.35, 0.5), (-0.4, 0.2, 1.05), (0.4, 0.55, 0.75), (1.0, 0.9, -0.2)), 0.13, 0.07, 6)
        rootling(m, rng, ((-1.55, -0.35, -0.2), (-1.1, -0.6, 0.35), (-0.4, -0.9, 0.2), (0.1, -1.2, -0.12)), 0.1, 0.05, 4)
        crack(m, rng, (-1.75, 0.1, 0), 0.65)
        crack(m, rng, (1.85, 0.05, 0), 0.5)
        sickle(m, rng, (-0.1, -0.13, 1.35), rot(0, 2.8, 0.2), 1.5)
    elif v == 1:
        plough(m, rng, (0.1, 0.2, 0.05), rot(0, 0.35, 0.5) @ rot(x=0.45), 1.15)
        rootling(m, rng, [V((0.15 + math.cos(t) * (0.75 - 0.07 * t), 0.0 + math.sin(t) * (0.62 - 0.05 * t), -0.25 + 0.2 * t + 0.1 * math.sin(t * 2))) for t in np.linspace(0, 8.3, 14)], 0.19, 0.06, 10)
        rootling(m, rng, ((1.5, 0.6, -0.2), (1.1, 0.35, 0.45), (0.4, 0.3, 0.95), (-0.2, 0.5, 0.75)), 0.12, 0.05, 5)
        rootling(m, rng, ((-1.5, -0.3, -0.2), (-1.0, -0.4, 0.35), (-0.35, -0.7, 0.45), (0.1, -1.1, 0.15), (0.3, -1.4, -0.1)), 0.13, 0.06, 5)
        crack(m, rng, (0.7, 0.1, 0), 0.7)
        crack(m, rng, (-1.45, -0.3, 0), 0.4)
    else:
        millstone(m, rng, (0.0, 0.0, 0.62), rot(0.35, -0.3, 0.2), 0.72, 0.24, chip=0.9)
        dome(m, rng, (0, 0.1, -0.05), (1.0, 0.9, 0.5), earthy(rng), sub=3, wob=0.2)
        for k in range(5):
            a = -0.5 + k * 1.15
            o, s = flat(a), flat(a + 1.57)
            h = (1.75, 1.55, 1.9, 1.35, 1.6)[k]
            rootling(m, rng, (o * 1.3 - UP * 0.3, o * 1.45 + UP * h * 0.45 + s * 0.1, o * 1.0 + UP * h * 0.9, o * 0.5 + UP * h * 1.0 - s * 0.08, o * 0.12 + UP * (h * 0.72)), 0.17, 0.045, 4, sprout=k % 2 == 0)
            stone(m, rng, o * 1.6 + UP * 0.12, (0.3, 0.2, 0.07), a, rot(z=a) @ rot(y=-0.6) @ rot(z=1.57))
    grasses(m, rng, rim(rng, 9, 1.7, 0.7), (0.25, 0.5))
    return m


def gen_reeve_skulls(rng, v):
    """1 the team he drove to death, still under the yoke; 2 a heap of heads, each paid for, counted and marked."""
    m = M()
    if v == 0:
        for sx in (-1, 1):
            pole(m, rng, (sx * 0.62, 0.12, -0.35), (sx * 0.6, 0.1, 1.45), 0.09, BLACK, 7, 3)
            headbone(m, rng, (sx * 0.62, -0.02, 1.12), rot(0.55, 0, -sx * 0.1), 1.45, "bull", 0.3, (1, 1) if sx < 0 else (0.6, 1))
            p, n = L.hit(m, (sx * 0.62, -2, 1.42), Y)
            for q in range(3):
                fives(m, rng, V((sx * 0.62 - 0.05, p.y, 1.5 - 0.11 * q)) - Y * 0.03, UP, X, V((0, -0.8, 0.6)), 0.075, 5, 0.01, INK) if q < 0 else None
        yoke(m, rng, (0, 0.1, 1.62), rot(y=0.03), 2.5, (1, 1))
        chain(m, rng, [(0, 0.05, 1.5), (0.02, -0.1, 0.9), (0.05, -0.3, 0.3), (0.1, -0.8, 0.06), (0.05, -1.3, 0.06)], 0.07)
        strawrope(m, rng, [V((-0.95 + 1.9 * t, 0.05, 1.75 - 0.3 * math.sin(math.pi * t))) for t in np.linspace(0, 1, 11)], 0.04)
        for x in (-0.62, 0.62):
            sheaf(m, rng, (x, -0.35, -0.02), (0.05, 0.2, 1), 0.8, 0.12, 4)
        for k in range(4):
            tally(m, rng, (-0.15 + 0.1 * k, 0.02, 1.45), (-0.17 + 0.11 * k, 0.0, 1.05 - 0.05 * (k % 2)), 0.016)
        ribbon(m, rng, (1.2, 0.1, 1.6), 0.8, 0.08, "#6e3a34", 1.8)
        wax(m, rng, (-0.25, -0.5, 0), 0.12)
        wax(m, rng, (0.3, -0.62, 0), 0.07, lit=False)
        bones(m, rng, 5, 0, -0.6, 0.8, 0.25)
        grasses(m, rng, rim(rng, 11, 1.05, 0.6), (0.3, 0.55))
    else:
        dome(m, rng, (0, 0.1, -0.05), (0.95, 0.85, 0.75), earthy(rng, k=1.1), sub=3)
        spots = [(-0.85, 0.0, 5.0), (-0.45, 0.02, 4.55), (0.35, 0.0, 4.9), (0.85, 0.02, 5.45), (-1.1, 0.02, 3.6), (1.15, 0.0, 6.1)]
        ks = ["bull", "horse", "sheep", "bull", "horse", "sheep", "hound", "bull", "sheep", "horse", "sheep", "bull"]
        i = 0
        for n, r, z, tilt in ((6, 0.95, 0.0, 0.0), (4, 0.62, 0.38, 0.2), (2, 0.25, 0.7, 0.25)):
            for k in range(n):
                a = -math.pi / 2 + (k - (n - 1) / 2) * (0.75 if n > 4 else 0.85)
                kd = ks[i % 12]
                headbone(m, rng, flat(a) * r * 0.75 + UP * z + Y * 0.12, rot(z=a + math.pi / 2 + rng.uniform(-0.2, 0.2)) @ rot(tilt, rng.uniform(-0.25, 0.25), 0), {"bull": 1.05, "horse": 1.0, "sheep": 1.35, "hound": 1.35}[kd], kd, 0.35, curl=1.0)
                i += 1
        headbone(m, rng, (0.02, 0.15, 0.98), rot(0.12, 0, 0.1), 1.35, "bull", 0.25)
        fork(m, rng, (0.55, 0.6, 0), (0.7, 0.75, 2.2), 0.024)
        for x, z, t in ((0.35, 1.0, 0.0), (-0.5, 0.62, 0.3), (0.75, 0.5, -0.2)):  # tags
            p = V((x, -0.55 if z < 0.9 else -0.2, z))
            line(m, [p + UP * 0.12 + Y * 0.12, p], 0.005)
            tally(m, rng, p, p - UP * 0.22 + X * 0.03, 0.017)
        wax(m, rng, (-0.35, -1.25, 0), 0.1)
        wax(m, rng, (0.1, -1.35, 0), 0.05, lit=False)
        grasses(m, rng, rim(rng, 11, 1.2), (0.25, 0.5))
    return m


def gen_reeve_tally(rng, v):
    """1 tally sticks planted like a crop, one for everyone who ever owed; 2 his desk: the great ledger on a plough, the older ones in stacks, the split sticks on strings."""
    m = M()
    if v == 0:
        z = lambda x, y: 0.16 * math.exp(-(x * x + y * y) / 1.1)  # noqa: E731
        LA.land(m, rng, z, 1.5, 6, 24, lambda x, y: 1.0, mat="soil")
        for k in range(46):
            a, q = k * 2.4, 0.2 + 1.05 * math.sqrt(k / 46)
            p = flat(a) * q
            h = (1.75 - 0.75 * q) * rng.uniform(0.75, 1.15)
            d = (UP + flat(a) * 0.12 * q + rand_unit(rng) * 0.1).normalized()
            tally(m, rng, p + UP * (z(p.x, p.y) - 0.1), p + UP * z(p.x, p.y) + d * h, rng.uniform(0.02, 0.034), n=max(4, int(h / 0.13)), tint="#bcac90" if k % 4 else "#8a7c68")
        tally(m, rng, (0, 0, 0), (0.05, 0.02, 2.35), 0.055, n=24, tint="#9a8c74")
        c = V((0.05, 0.02, 2.15))
        ribbon(m, rng, c, 0.8, 0.08, "#6e3a34", 1.8)
        for t in (0.0, 1.9, 4.0):
            e = flat(t) * 0.75 + UP * 1.1
            sagline(m, c - UP * 0.1, e, 0.12, 0.007)
        for k in range(5):  # broken ones: paid, or dead
            p = flat(rng.uniform(3.4, 6.0)) * rng.uniform(1.3, 1.7) + UP * 0.04
            tally(m, rng, p, p + flat(rng.uniform(0, 6.28)) * 0.4, 0.022, n=4)
        book(m, rng, (-0.55, -1.35, 0.03), rot(z=0.4), 0.36, 0.48, 0.1)
    else:
        plough(m, rng, (0.0, 0.35, 0.02), rot(z=0.0) @ rot(x=-0.32), 1.0, handles=False)
        pole(m, rng, (0.0, -0.62, -0.1), (0, -0.55, 1.15), 0.055, BLACK, 7, 2)
        board(m, rng, (-0.48, -0.62, 1.18), (0.48, -0.62, 1.18), 0.62, 0.05, V((0, -0.45, 1)), OLD, moss=0)
        board(m, rng, (-0.48, -0.92, 1.05), (0.48, -0.92, 1.05), 0.06, 0.05, UP, BLACK)
        openbook(m, rng, (0, -0.64, 1.21), rot(x=0.42), 0.8, 0.56)
        chain(m, rng, [(0.42, -0.6, 1.2), (0.6, -0.5, 0.8), (0.35, -0.3, 0.55)], 0.035)
        I.lathe(m, (0.4, -0.44, 1.29), [(0, 0), (0.04, 0), (0.045, 0.05), (0.022, 0.07), (0, 0.06)], lambda co, n: C("#2c2a28"), "detail", n=8)
        LA.feather(m, rng, (0.4, -0.44, 1.34), (0.35, 0.15, 1), 0.42, "#5c5a5c", face=-Y)
        wax(m, rng, (-0.42, -0.42, 1.29), 0.14, 0.03)
        for x, y, n in ((-0.95, -0.15, 7), (-0.85, 0.42, 4), (0.95, 0.1, 5), (0.55, 0.75, 9)):
            zz = 0.0
            for k in range(n):
                t = rng.uniform(0.07, 0.12)
                book(m, rng, (x + rng.uniform(-0.05, 0.05), y + rng.uniform(-0.05, 0.05), zz), rot(z=rng.uniform(-0.5, 0.5)), rng.uniform(0.32, 0.4), rng.uniform(0.42, 0.52), t, rng.choice(("#5c4438", "#4a4c48", "#6c5c48", "#5a3430")))
                zz += t
        for sx in (-1, 1):  # the frame behind with the sticks
            pole(m, rng, (sx * 1.25, 0.95, -0.3), (sx * 1.2, 0.9, 2.15), 0.065, BLACK, 7, 3)
        pole(m, rng, (-1.4, 0.92, 2.02), (1.4, 0.9, 1.95), 0.05, OLD, 6, 3)
        for k in range(17):
            x = -1.1 + k * 0.137
            ln = 0.18 + 0.12 * math.sin(k * 1.9) ** 2
            line(m, [(x, 0.88, 1.96), (x, 0.86, 1.96 - ln)], 0.005)
            tally(m, rng, (x, 0.86, 1.96 - ln), (x + rng.uniform(-0.03, 0.03), 0.86, 1.96 - ln - rng.uniform(0.35, 0.6)), 0.02, n=6, tint="#bcac90" if k % 3 else "#8a7c68")
        for k in range(6):
            LA.paper(m, (rng.uniform(-0.9, 0.9), rng.uniform(-1.5, -0.9), 0.03 + 0.005 * k), rng.uniform(0, 6), 0.2, 0.28)
    grasses(m, rng, rim(rng, 11, 1.55), (0.25, 0.5))
    return m


def gen_reeve_bell(rng, v):
    """The harvest bell, that called them to the field and to the floor. It hangs in two ploughs' beams under a yoke; a sheaf is tied to its rope, and the wind rings it."""
    m = M()
    for sx in (-1, 1):
        for sy in (-1, 1):
            pole(m, rng, (sx * 1.35, sy * 0.95, -0.35), (sx * 1.02, -sy * 0.1, 3.35), 0.125, BLACK, 8, 4, 0.05)
        board(m, rng, (sx * 1.24, -0.72, 0.95), (sx * 1.24, 0.72, 0.95), 0.13, 0.1, UP, BLACK)
        strawrope(m, rng, [V((sx * 1.05, 0, 3.02)) + V((math.cos(t) * 0.2, math.sin(t) * 0.24, 0.015 * i)) for i, t in enumerate(np.linspace(0, math.tau * 1.5, 15))], 0.045)
    pole(m, rng, (-1.6, 0, 3.12), (1.6, 0, 3.17), 0.13, BLACK, 8, 3)
    yoke(m, rng, (0, 0, 2.98), ID, 1.5, (0, 0))
    c = V((0, 0, 2.8))
    rr = 0.56
    prof = [(0.0, 0.0), (0.3, -0.02), (0.46, -0.12), (0.55, -0.42), (0.62, -0.85), (0.74, -1.25), (0.92, -1.55), (1.0, -1.66), (0.92, -1.7), (0.8, -1.5), (0.6, -1.0), (0.45, -0.3), (0, -0.25)]
    sd = rng.uniform(0, 50)
    ax = V((0.12, 0.05, 1)).normalized()
    I.lathe(m, c, [(a * rr, z * rr) for a, z in prof], lambda co, n: mulc(mixc(C("#584c38"), C("#3e5046"), 0.6 * smooth01(nz(co, 2.6, sd) * 2.4 + 0.2)), (0.25 if (co - c).dot(ax) > -1.62 * rr and n.dot(co - c - ax * (co - c).dot(ax)) < 0 else 1.0) * (0.85 + 0.35 * nz(co, 4, sd)) * (0.7 if 1.18 < -(co - c).dot(ax) / rr < 1.3 else 1)), "metal_brass", n=20, axis=ax)
    tube(m, [c + UP * 0.2, c - ax * 0.02], [0.07, 0.1], "metal_rust", sides=7, colfn=plain(IRON))
    e = c - ax * rr * 1.75
    tube(m, [c - ax * 0.3, e], [0.02, 0.022], "metal_rust", sides=5, colfn=plain(IRON))
    R.ball(m, e, 0.085, C("#6c5a50"), "metal_rust", 1.1, 2)
    p = [e - UP * 0.05, e + V((0.05, -0.05, -0.45)), e + V((0.12, -0.1, -0.8))]
    line(m, p, 0.018, HEMP, 5)
    sheaf(m, rng, p[-1] + V((0.02, 0, 0.12)), (0.08, 0, -1), 0.75, 0.11, 5)
    for k in range(7):  # marks round its mouth, one for each year
        a = -math.pi / 2 + (k - 3) * 0.17
        q, n = L.hit(m, c - ax * rr * 0.75 + flat(a) * 2, -flat(a))
        s = n.cross(UP).normalized()
        quad(m, [q + n * 0.008 - s * 0.012 - UP * 0.08, q + n * 0.008 + s * 0.012 - UP * 0.08, q + n * 0.008 + s * 0.01 + UP * 0.08, q + n * 0.008 - s * 0.01 + UP * 0.08], n, INK)
    for k in range(5):
        sickle(m, rng, (-0.9 + k * 0.45, -0.1, 3.27), rot(z=0.1) @ rot(y=(-0.35 + 0.17 * k)), 1.45, handle=False)
    for x, cc in ((-1.45, "#6e3a34"), (1.5, "#7c7464")):
        ribbon(m, rng, (x, 0, 3.05), 1.0, 0.11, cc, 1.9)
    patch(m, rng, (0, 0, 0), 1.0, 0.8, "#94866c", 0.015, 0.2, 20)
    for x, y in ((-1.3, 0.0), (1.35, -0.05)):
        bag(m, rng, (x, y, 0), 1.3)
    grasses(m, rng, rim(rng, 14, 1.65, 0.75), (0.3, 0.55))
    return m


SETS = [("reeve_floor", gen_reeve_floor, 1), ("reeve_gate", gen_reeve_gate, 1), ("reeve_mill", gen_reeve_mill, 1), ("reeve_throne", gen_reeve_throne, 1), ("reeve_pillar", gen_reeve_pillar, 3), ("reeve_effigy", gen_reeve_effigy, 3),
        ("reeve_scythes", gen_reeve_scythes, 2), ("reeve_sheaf", gen_reeve_sheaf, 2), ("reeve_wall", gen_reeve_wall, 3), ("reeve_lantern", gen_reeve_lantern, 2), ("reeve_roots", gen_reeve_roots, 3), ("reeve_skulls", gen_reeve_skulls, 2),
        ("reeve_tally", gen_reeve_tally, 2), ("reeve_bell", gen_reeve_bell, 1)]

if __name__ == "__main__":
    P.run(fitted(SETS))

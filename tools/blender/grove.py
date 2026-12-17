"""What grows far out and behind the Guardian's gate: the old ironwood trees (Hardwood), the elder trees of the Ancient Grove
(Ancient Bark), the plants Mooncap and Forest Bloom -> the wildwood kit; and what the Guardian leaves behind (Forest Heart,
Guardian Seed, trophy) -> assets/source_models/items. Run headless, then bake_footprints.gd / item_icons.gd and --import:
  Blender -b --factory-startup --python tools/blender/grove.py -- [only=ironwood,forest_heart]"""
import math
import os
import random
import sys
import zlib

from mathutils import Matrix, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import items_gear as IG  # noqa: E402
import items3d as I  # noqa: E402
import locations as L  # noqa: E402
import wildwood as W  # noqa: E402
from items3d import R, M, C, UP, mixc, mulc, tube, smooth01, lathe, ball, blade, around  # noqa: E402

R.OWN.update({
    "glow_elder": ("detail", False, 0.0, 0.45, "#f0b040", 0.9),
    "glow_forest": ("detail", False, 0.0, 0.35, "#3c9c18", 0.4),
})


# ---------------------------------------------------------------- trees

def giant(rng, h, r0, bark, tint, tone, limbs, moss, glow=None, leaf=1.0):
    """A very old tree: a fluted trunk on high roots, a few mighty limbs, a wide crown in clouds."""
    m = M()
    split = h * rng.uniform(0.36, 0.44)
    pts = W.trunk_path(rng, split, lean=0.05, segs=10, sink=0.3)
    ph = rng.uniform(0, 6)
    flute = lambda i, th: (1 + 0.1 * math.sin(th * 6 + ph + i * 0.12) + 0.05 * math.sin(th * 11 - i * 0.3)) * (1 + 0.75 * math.exp(-i * 0.75) * (0.6 + 0.4 * math.sin(th * 5 + ph)))  # noqa: E731
    col = W.bark_col(rng, tint, moss=moss, base_dark=0.5, height=h * 0.7)
    tube(m, pts, W.taper(len(pts), r0, r0 * 0.72), bark, sides=22, colfn=col, rfn=flute, tex_w=1.1)
    for j in range(7):  # roots
        a = ph + j * math.tau / 7 + rng.uniform(-0.25, 0.25)
        d, n = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        l = r0 * rng.uniform(1.6, 3.0)
        q = [d * (r0 * 0.75 + l * t) + n * math.sin(t * 4 + j) * r0 * 0.3 + UP * (r0 * 1.1 * (1 - t) ** 2.4 - 0.12 * t) for t in [i / 7 for i in range(8)]]
        L.gnarl(m, rng, q, r0 * 0.36, r0 * 0.05, tint, 7, moss, 0.12)
    clusters = []

    def grow(start, d, length, r, depth):
        bp = W.path(start, d, length, 5, rng, wobble=0.17, up=0.1, gravity=0.04 * (3 - depth))
        tube(m, bp, W.taper(len(bp), r, r * 0.55), bark, sides=max(5, 4 + depth * 2), colfn=W.bark_col(rng, tint, moss=moss * 0.5, height=h))
        if depth == 0:
            clusters.extend([bp[-1], bp[3]])
            return
        for k in range(rng.randint(2, 3)):
            p, dd = W.point_on(bp, rng.uniform(0.55, 0.99))
            out = Vector((p.x, p.y, 0)).normalized()
            grow(p, (W.rotate_towards(dd, None, rng.uniform(0.4, 0.8), rng) + out * 0.3 + UP * 0.2).normalized(), length * rng.uniform(0.6, 0.75), r * 0.58, depth - 1)
    for k in range(limbs):
        az = ph + k * math.tau / limbs + rng.uniform(-0.3, 0.3)
        grow(pts[-1] - UP * 0.2 * r0, Vector((math.cos(az) * 0.75, math.sin(az) * 0.75, 0.8)).normalized(), h * rng.uniform(0.2, 0.27), r0 * 0.5, 2)
    c = sum(clusters, Vector()) / len(clusters)
    cr = max((p - c).length for p in clusters)
    for q in clusters + [c + Vector((rng.gauss(0, 0.4), rng.gauss(0, 0.4), rng.gauss(0, 0.2))) * cr for _ in range(len(clusters) // 2)]:
        for _ in range(rng.randint(6, 8)):
            p = q + W.rand_unit(rng) * rng.uniform(0.2, 1.1)
            out = W.foliage_normal(p, c, squash=0.8)
            size = rng.uniform(1.5, 2.2) * leaf
            base = tone(rng, p)
            W.card(m, p - out * size * 0.3, (out * 0.6 + UP * 0.45 + W.rand_unit(rng) * 0.5).normalized(), W.rand_unit(rng), size, size, "broadleaf",
                   mulc(base, W.crown_ao(p, c, cr, 0.5)), normal=out, segs=1, face=W.facing(out, rng))
    if glow:
        glow(m, rng, pts, r0, clusters)
    return m


def gen_ironwood(rng, v):
    """Hardwood: older, darker and twice as thick as any oak of the near woods."""
    return giant(rng, rng.uniform(12.0, 14.5), rng.uniform(0.72, 0.85), "bark_oak", ["#7c6c60", "#6c6460", "#80705c"][v % 3],
                 lambda r, p: mulc(W.leafc("deep", r), r.uniform(0.75, 0.95)), 4, 0.7)


def gen_elder(rng, v):
    """A magic tree of the Ancient Grove: pale bark with veins of golden light, a crown between green and gold."""
    def glow(m, rng, pts, r0, clusters):
        for j in range(5):  # light runs up the trunk
            a0, q = rng.uniform(0, 6.28), []
            for i, p in enumerate(W.frames(pts)):
                a = a0 + i * 0.22 + 0.2 * math.sin(i * 1.3 + j)
                q.append(pts[i] + (p[1] * math.cos(a) + p[2] * math.sin(a)) * r0 * (1.0 - 0.03 * i) * (1.06 + 0.5 * math.exp(-i * 0.8)))
            tube(m, q[1:], [0.05 * (1 - 0.7 * i / len(q)) for i in range(len(q) - 1)], "glow_elder", sides=5, colfn=lambda f, th, co: mixc(C("#ffd070"), C("#e08820"), f))
        for p in clusters[::3]:  # lanterns of fruit
            e = p - UP * rng.uniform(0.7, 1.5)
            tube(m, [p, p.lerp(e, 0.5) + W.rand_unit(rng) * 0.06, e], [0.014, 0.01, 0.008], "detail", sides=4, colfn=lambda f, th, co: C("#7c6c48"))
            ball(m, e - UP * 0.1, rng.uniform(0.1, 0.15), C("#ffd888"), "glow_elder", 1.3, 2)
    gold, green = C("#c8a040"), C("#7c9838")
    return giant(rng, rng.uniform(9.5, 11.0), rng.uniform(0.62, 0.72), "bark_dead", "#c0b498",
                 lambda r, p: mulc(mixc(green, gold, r.random() * 0.8), r.uniform(0.8, 1.1)), 4, 0.35, glow, 0.95)


# ---------------------------------------------------------------- plants

def taken(m, part, at, k, yaw=0.0):
    """Adds a copy of another model's faces, turned, sized and moved."""
    base, T = len(m.verts), Matrix.Rotation(yaw, 3, "Z") * k
    m.verts.extend(Vector(at) + T @ p for p in part.verts)
    for idx, uv, col, mat, nrm in part.faces:
        m.faces.append((tuple(i + base for i in idx), uv, col, mat, None if nrm is None else tuple(T @ Vector(n) for n in nrm)))


def gen_mooncap(rng, v):
    """Mooncaps in a ring of moss, the tallest in the middle."""
    m = M()
    one = M()
    IG.mooncap(one, rng)
    taken(m, one, (0, 0, 0), 2.1, rng.uniform(0, 6))
    for k in range(2 + v % 2):
        a = k * 2.3 + v
        two = M()
        IG.mooncap(two, rng)
        taken(m, two, (math.cos(a) * 0.33, math.sin(a) * 0.33, -0.01), rng.uniform(0.9, 1.35), rng.uniform(0, 6))
    for k in range(9):
        R.ring(m, rng, around(rng, 1, 0) * rng.uniform(0.1, 0.42), UP, 5, 0.12, 0.05, 0.5, "lance", C("#324a2c"), C("#5c7a42"), segs=1, start=k)
    return m


def gen_forest_bloom(rng, v):
    """One to three great amber blossoms on woody stems over a rosette of old leaves."""
    m = M()
    for k in range(6):
        R.ring(m, rng, (0, 0, 0.02 + 0.02 * k), UP, 3, 0.42 - 0.03 * k, 0.2, 0.25 + 0.12 * k, "broad", C("#33481f"), C("#6c8a3a"), bend=0.6, segs=4, start=k * 1.1 + v)
    for k in range(1 + v % 3):
        a = 1.2 + k * 2.2 + v
        o = Vector((math.cos(a), math.sin(a), 0)) * (0.0 if k == 0 else 0.16)
        h = 0.62 - 0.17 * k
        p = W.path(o * 0.5 - UP * 0.03, (o * 1.4 + UP).normalized(), h, 6, rng, wobble=0.1, up=0.8)
        tube(m, p, [0.022 - 0.0015 * i for i in range(7)], "bark_oak", sides=7, tex_w=0.12, tex_h=0.3, colfn=lambda f, th, co: mixc(C("#7c6a48"), C("#8a9a58"), f))
        for j in (2, 4):
            blade(m, p[j], around(rng, 1, 0.4), UP, 0.2, 0.11, "broad", C("#42602c"), C("#7c9c48"), bend=0.6, fold=0.3, segs=3)
        one = M()
        IG.forest_bloom(one, rng)
        # only the blossom: what is above the cut stem's end
        keep = [f for f in one.faces if all(one.verts[i].z > 0.034 and one.verts[i].length < 0.5 for i in f[0]) and f[3] != "bark_oak"]
        one.faces = keep
        taken(m, one, p[-1] - UP * 0.1, 1.45 - 0.25 * k, 0.0)
    return m


# ---------------------------------------------------------------- what the Guardian leaves

def forest_heart(m, rng):
    """The living heart of the forest: a knot of green fire held in a cage of old roots, still beating."""
    c = Vector((0, 0, 0.2))
    lathe(m, c, [(0, -0.15), (0.06, -0.125), (0.115, -0.05), (0.135, 0.02), (0.125, 0.075), (0.08, 0.115), (0.03, 0.125), (0, 0.12)],
          lambda co, n: mixc(C("#8cc83c"), C("#0e3a0c"), smooth01(0.45 + 0.9 * noise.noise(co * 14))), "glow_forest", n=26, bump=0.16, seed=3)
    for s in (-1, 1):  # two lobes
        ball(m, c + Vector((s * 0.06, -0.02, 0.085)), 0.075, C("#3c7c1c"), "glow_forest", 1.1, 3)
    for k in range(9):
        a0, pts = k * math.tau / 9, []
        for i in range(13):
            t = i / 12
            a = a0 + (1.5 if k % 2 else -1.5) * t + 0.2 * math.sin(t * 9 + k)
            r = 0.035 + 0.135 * math.sin(math.pi * (0.08 + 0.84 * t))
            pts.append(Vector((math.cos(a) * r, math.sin(a) * r, 0.03 + 0.33 * t)))
        tube(m, pts, [0.018 * (1 - 0.55 * i / 12) for i in range(13)], "bark_oak", sides=7, colfn=lambda f, th, co: mixc(C("#5c4c38"), C("#a89468"), f))
    for k in range(5):  # roots below, shoots above
        a = k * math.tau / 5 + 0.3
        d = Vector((math.cos(a), math.sin(a), 0))
        tube(m, [Vector((0, 0, 0.06)), d * 0.09 + UP * 0.03, d * 0.2 + UP * 0.006], [0.022, 0.016, 0.004], "bark_oak", sides=6, colfn=lambda f, th, co: C("#6c5a42"))
        blade(m, Vector((0, 0, 0.35)) + d * 0.02, d * 0.7 + UP, UP, 0.13, 0.07, "broad", C("#3c6c20"), C("#a0d850"), bend=0.5, segs=3)


def guardian_seed(m, rng):
    """A seed as big as a fist: ribbed husk, split on one side, green light and the first leaf inside."""
    c = Vector((0, 0, 0.12))
    lathe(m, c, [(0, -0.115), (0.05, -0.1), (0.088, -0.045), (0.094, 0.01), (0.074, 0.065), (0.036, 0.112), (0.01, 0.15), (0, 0.165)],
          lambda co, n: mixc(mulc(C("#4c3826"), 0.75 + 0.45 * math.sin(math.atan2(co.y, co.x) * 12)), C("#688c30"), smooth01(1.2 - 45 * abs(co.x - 0.006 * math.sin(co.z * 40))) if co.y < -0.02 else 0),
          "detail", n=40, bump=0.1, seed=9)
    tube(m, [c + Vector((0.006 * math.sin(i * 1.4), -(0.1 - 0.0011 * (i - 4) ** 2 * 3), -0.07 + i * 0.018)) for i in range(9)], [0.004, 0.009, 0.012, 0.014, 0.014, 0.012, 0.01, 0.007, 0.003], "glow_forest", sides=7, colfn=lambda f, th, co: C("#b0f050"))
    for k in range(6):
        a = k * math.tau / 6
        d = Vector((math.cos(a), math.sin(a), 0))
        blade(m, c - UP * 0.09 + d * 0.03, d + UP * 0.5, UP, 0.12, 0.07, "broad", C("#4c4020"), C("#8c8040"), bend=-0.7, fold=0.3, segs=3)
    for s in (-1, 1):
        blade(m, c + UP * 0.15, Vector((s, -0.3, 0.8)), UP, 0.09, 0.05, "broad", C("#4c8028"), C("#b0e060"), bend=0.6, segs=3)


def forest_guardian_trophy(m, rng):
    """The Guardian's brow on a shield of wood: antlers of root, two eyes that have gone out but for an ember."""
    lathe(m, Vector((0, 0.03, 0.26)), [(0.0, 0.035), (0.13, 0.03), (0.165, 0.012), (0.17, -0.01), (0.15, -0.025), (0, -0.025)], lambda co, n: mulc(C("#6c4a30"), 0.8 + 0.35 * noise.noise(co * 22)), "detail", n=28, axis=Vector((0, -1, 0)))
    skull = lambda co, n: mixc(C("#3c3024"), C("#8c7a58"), smooth01(0.5 + co.z * 2 - 0.5 + 0.5 * noise.noise(co * 18)))  # noqa: E731
    lathe(m, Vector((0, -0.05, 0.27)), [(0, -0.17), (0.035, -0.15), (0.055, -0.08), (0.088, 0.0), (0.095, 0.05), (0.07, 0.1), (0, 0.115)], skull, "bark_oak", n=24, bump=0.2, seed=4)
    for s in (-1, 1):
        ball(m, Vector((s * 0.045, -0.125, 0.29)), 0.017, C("#d8ff60"), "glow_forest", 0.8, 2)
        tube(m, [Vector((s * 0.09, -0.12, 0.335)), Vector((s * 0.05, -0.145, 0.318)), Vector((s * 0.012, -0.135, 0.3))], [0.01, 0.02, 0.012], "bark_oak", sides=7, colfn=lambda f, th, co: C("#4c3c2a"))
        main = [Vector((s * 0.06, -0.05, 0.36)), Vector((s * 0.14, -0.04, 0.43)), Vector((s * 0.2, -0.05, 0.53)), Vector((s * 0.19, -0.07, 0.64)), Vector((s * 0.235, -0.08, 0.74))]
        tube(m, main, [0.026, 0.023, 0.019, 0.014, 0.004], "bark_oak", sides=8, colfn=lambda f, th, co: mixc(C("#5c4a34"), C("#b09c70"), f))
        for i, d, l in ((1, (0.9, -0.2, 0.5), 0.17), (2, (-0.5, -0.2, 0.9), 0.15), (2, (1, -0.1, 0.6), 0.16), (3, (-0.7, -0.1, 0.8), 0.11), (3, (0.9, 0, 0.6), 0.1)):
            e = Vector((d[0] * s, d[1], d[2])).normalized()
            tube(m, [main[i], main[i] + e * l * 0.5 + UP * 0.012, main[i] + e * l + UP * 0.03], [0.015, 0.011, 0.003], "bark_oak", sides=6, colfn=lambda f, th, co: mixc(C("#6c583e"), C("#b8a478"), f))
        for k in range(4):
            blade(m, main[1 + k % 3] + Vector((0, -0.01, 0)), around(rng, 1, 0.2), UP, 0.07, 0.045, "broad", C("#3c5426"), C("#7c9844"), bend=0.5, segs=2)
    for k in range(9):  # beard of moss and roots
        x = (k - 4) * 0.017
        tube(m, [Vector((x, -0.08, 0.15 + abs(x))), Vector((x * 1.3, -0.1, 0.09)), Vector((x * 1.5 + rng.uniform(-0.01, 0.01), -0.085, 0.015 + abs(x) * 0.6))], [0.009, 0.007, 0.002], "detail", sides=5, colfn=lambda f, th, co: mixc(C("#5c4a30"), C("#5c7430"), f))


KIT = [("ironwood", "tree", gen_ironwood, 4), ("elder", "tree", gen_elder, 3), ("mooncap", "herb", gen_mooncap, 3), ("forest_bloom", "herb", gen_forest_bloom, 3)]
ITEMS = [(f.__name__, R.drop(f)) for f in (forest_heart, guardian_seed, forest_guardian_trophy)]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), None)
    kit_out = W.OUT
    sets = [s for s in KIT if only is None or s[0] in only]
    if sets:
        W.catalogue = lambda: [("%s_%02d" % (n, v + 1), cat, f, v) for n, cat, f, c in sets for v in range(c)]
        W.build([s[0] + "_" for s in sets])
        for n, _, _, c in sets:
            for v in range(c):
                R.refresh("%s_%02d" % (n, v + 1))
    W.OUT = kit_out
    I.ITEMS = ITEMS
    if only is None or any(n in only for n, _ in ITEMS):
        W._mats.clear()  # the kit's scene is gone
        I.main()


if __name__ == "__main__":
    main()
